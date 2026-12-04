import copy
import time
from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from .models import AuditLog, BuzzWinner, Draw, EventState, JudgeScore, Question, Stage, Team, User
from .seed import build_initial_payload, create_oral_payload, create_practical_payload, create_rush_payload

AI_DISCOUNT = 0.9
SCORE_MAX = [40, 35, 25]
OPTION_STREAM_MS = 2000
CHAR_STREAM_MS = 240
STREAM_LEAD_MS = 500


def now_ms() -> int:
    return int(time.time() * 1000)


def round1(value) -> float:
    return round(float(value or 0) * 10) / 10


class CompetitionError(Exception):
    pass


class CompetitionService:
    def __init__(self, db: Session):
        self.db = db
        self.state = db.get(EventState, 1)
        if self.state is None:
            self.state = EventState(id=1, version=1, payload=build_initial_payload(db))
            db.add(self.state)
            db.commit()

    @property
    def payload(self) -> dict:
        return self.state.payload

    def save(self, action: str, actor: str = "") -> dict:
        p = self.payload
        p["rev"] = int(p.get("rev") or 0) + 1
        self.state.version = p["rev"]
        self.state.payload = copy.deepcopy(p)
        flag_modified(self.state, "payload")
        self.db.add(AuditLog(actor=actor, action=action, payload={"rev": p["rev"]}))
        self.db.commit()
        self.db.refresh(self.state)
        return p

    def questions_payload(self) -> dict:
        qs = self.db.query(Question).all()

        def order(q):
            import re
            m = re.search(r"(\d+)$", q.id)
            return (q.box_no if q.box_no is not None else 9999, int(m.group(1)) if m else 0)

        def item(q):
            return {
                "id": q.id, "type": q.type, "category": q.category,
                "title": q.title, "text": q.text, "options": q.options or {},
                "answer": q.answer, "explain": q.explain, "aiAnswer": q.ai_answer,
                "answerPoints": q.answer_points or [], "assistHint": q.assist_hint,
                "boxNo": q.box_no, "pool": q.pool,
            }

        must = [item(q) for q in sorted([x for x in qs if x.pool == "must"], key=order)]
        for i, q in enumerate(must, 1):
            q["no"] = i
        case = [item(q) for q in sorted([x for x in qs if x.pool == "case"], key=order)]
        practice = [item(q) for q in sorted([x for x in qs if x.pool == "practice"], key=order)]
        rush1 = [item(q) for q in sorted([x for x in qs if x.pool == "rush1"], key=order)]
        rush2 = [item(q) for q in sorted([x for x in qs if x.pool == "rush2"], key=order)]
        for stage, rows in (("rush1", rush1), ("rush2", rush2)):
            for q in rows:
                q["stage"] = stage
        practical = [item(q) for q in qs if q.pool == "practical"]
        return {"must": must, "rush": rush1 + rush2, "case": case, "practice": practice, "practical": practical}

    def snapshot(self) -> dict:
        p = copy.deepcopy(self.payload)
        p["serverNow"] = now_ms()
        p["questions"] = self.questions_payload()
        # 流式位置按服务端时间计算，客户端只负责渲染
        if p.get("rush", {}).get("pushed") and not p["rush"].get("confirmed"):
            q = self.rush_question(p)
            if q:
                elapsed = max(0, now_ms() - int(p["rush"].get("streamStartedAt") or now_ms()))
                p["rush"]["streamPos"] = min(len(q.title), elapsed // CHAR_STREAM_MS)
                if p["rush"]["streamPos"] >= len(q.title):
                    opt_elapsed = elapsed - len(q.title) * CHAR_STREAM_MS - STREAM_LEAD_MS
                    p["rush"]["optionCount"] = 0 if opt_elapsed < 0 else min(len(q.options),
                                                                          opt_elapsed // OPTION_STREAM_MS + 1)
        return p

    def stage(self, p=None) -> Stage:
        payload = p or self.payload
        stages = self.db.query(Stage).order_by(Stage.seq).all()
        idx = int(payload.get("stageIndex") or 0)
        return stages[min(max(idx, 0), len(stages) - 1)]

    def get_team(self, team_id: str) -> Team | None:
        return self.db.get(Team, team_id)

    def active_teams(self) -> list[Team]:
        return self.db.query(Team).filter(Team.no > 0).order_by(Team.no).all() if False else [
            self.db.get(Team, t["id"]) for t in self.payload["teams"] if not t.get("out")
        ]

    def team_payload(self, team_id: str) -> dict | None:
        return next((t for t in self.payload["teams"] if t["id"] == team_id), None)

    def judge_complete(self, stage_key: str, team_id: str) -> bool:
        scores = self.payload.get("judgeScores", {})
        judges = self.payload.get("judges", [])
        return bool(judges) and all(isinstance(scores.get(f"{stage_key}:{team_id}:{j['id']}"), list) for j in judges)

    def judge_count(self, stage_key: str, team_id: str) -> int:
        scores = self.payload.get("judgeScores", {})
        return sum(1 for j in self.payload.get("judges", []) if isinstance(scores.get(f"{stage_key}:{team_id}:{j['id']}"), list))

    def judge_avg(self, stage_key: str, team_id: str):
        """五名裁判的加权总分平均；每位裁判个人得分 = 40/35/25 三维之和。"""
        vals = []
        for j in self.payload.get("judges", []):
            dims = self.payload.get("judgeScores", {}).get(f"{stage_key}:{team_id}:{j['id']}")
            if isinstance(dims, list) and len(dims) >= 3:
                vals.append(sum(dims[:3]))
        return sum(vals) / len(vals) if vals else None

    def stage_score(self, stage_key: str, team: dict) -> float:
        if stage_key == "must":
            return round1(team.get("scores", {}).get("must") or 0)
        if stage_key in ("rush1", "rush2"):
            return round1(team.get("scores", {}).get(stage_key) or 0)
        if stage_key in ("case", "practice", "practical"):
            if not self.judge_complete(stage_key, team["id"]):
                return 0
            avg = self.judge_avg(stage_key, team["id"]) or 0
            used = self.payload.get(stage_key, {}).get("assist", {}).get(team["id"])
            return round1(avg * (AI_DISCOUNT if stage_key != "practical" and used else 1))
        return 0

    def total_for(self, team: dict) -> float:
        p = self.payload
        if int(p.get("stageIndex") or 0) >= 5 or p.get("event", {}).get("finished"):
            return round1(self.stage_score("rush2", team) + self.stage_score("practical", team))
        return round1(self.stage_score("must", team) + self.stage_score("rush1", team) +
                      self.stage_score("case", team) + self.stage_score("practice", team))

    def ranking(self) -> list[dict]:
        rows = []
        for team in self.payload["teams"]:
            if team.get("out"):
                continue
            rows.append({
                "team": team, "total": self.total_for(team),
                "first": round1(self.stage_score("must", team) + self.stage_score("rush1", team)),
            })
        rows.sort(key=lambda r: (-r["total"], -r["first"], r["team"]["no"]))
        return [{**r, "rank": i + 1} for i, r in enumerate(rows)]

    def rush_questions(self, p=None) -> list[Question]:
        payload = p or self.payload
        key = self.stage(payload).id
        if key not in ("rush1", "rush2"):
            return []
        qs = self.db.query(Question).filter(Question.pool == key).all()
        def order(q):
            import re
            m = re.search(r"(\d+)$", q.id)
            return (q.box_no if q.box_no is not None else 9999, int(m.group(1)) if m else 0)
        return sorted(qs, key=order)

    def rush_question(self, p=None) -> Question | None:
        payload = p or self.payload
        idx = int(payload.get("rush", {}).get("index") or 0)
        qs = self.rush_questions(payload)
        return qs[idx] if 0 <= idx < len(qs) else None

    def oral_questions(self, key: str) -> list[Question]:
        return self.db.query(Question).filter(Question.pool == key).order_by(Question.box_no).all()

    def oral_question(self, key: str, question_id: str | None) -> Question | None:
        return self.db.get(Question, question_id) if question_id else None

    def can_settle(self) -> bool:
        p = self.payload
        stage = self.stage()
        if not stage.checkpoint or p.get("settlement") or p.get("event", {}).get("finished"):
            return False
        if stage.id == "rush1":
            return bool(p["rush"].get("complete"))
        if stage.id == "case":
            return bool(p["case"].get("complete"))
        if stage.id == "practice":
            return bool(p["practice"].get("complete"))
        if stage.id == "practical":
            return bool(p["practical"].get("complete"))
        return False

    # ---------- lifecycle ----------
    def start_event(self, actor="") -> dict:
        p = self.payload
        if p["event"].get("started"):
            return p
        p["event"]["started"] = True
        p["event"]["finished"] = False
        p["event"]["published"] = False
        p["settledStages"] = []
        p["finalRows"] = None
        self._enter_stage(0)
        return self.save("event.start", actor)

    def reset_event(self, actor="") -> dict:
        self.db.execute(delete(BuzzWinner))
        self.db.execute(delete(Draw))
        self.db.execute(delete(JudgeScore))
        for team in self.db.query(Team).all():
            team_out = False
        schedule = copy.deepcopy(self.payload.get("setupSchedule") or {})
        fresh = build_initial_payload(self.db)
        fresh["setupSchedule"] = schedule
        fresh["rev"] = int(self.payload.get("rev") or 1) + 1
        self.state.payload = fresh
        self.state.version = fresh["rev"]
        self.db.add(AuditLog(actor=actor, action="event.reset", payload={}))
        self.db.commit()
        return self.snapshot()

    def _enter_stage(self, index: int) -> None:
        p = self.payload
        stages = p["stages"]
        index = max(0, min(int(index), len(stages) - 1))
        stage = stages[index]
        p["stageIndex"] = index
        p["stageEndsAt"] = now_ms() + int(stage["duration"]) * 1000
        p["stagePausedRemaining"] = None
        p["timerRunning"] = True
        p["settlement"] = None
        if stage["kind"] == "rush":
            p["rush"] = create_rush_payload()
            for t in p["teams"]:
                if not t.get("out"):
                    t.setdefault("scores", {})[stage["key"]] = 0
        if stage["key"] == "case":
            p["case"] = create_oral_payload("case", [t["id"] for t in p["teams"] if not t.get("out")])
        if stage["key"] == "practice":
            p["practice"] = create_oral_payload("practice", [t["id"] for t in p["teams"] if not t.get("out")])
        if stage["key"] in ("case", "practice", "practical"):
            prefix = f"{stage['key']}:"
            for key in list(p.get("judgeScores", {}).keys()):
                if key.startswith(prefix):
                    del p["judgeScores"][key]
            self.db.query(JudgeScore).filter(JudgeScore.stage_id == stage["key"]).delete()
        if stage["key"] == "practical":
            p["practical"] = create_practical_payload([t["id"] for t in p["teams"] if not t.get("out")])
            for t in p["teams"]:
                if not t.get("out"):
                    t.setdefault("scores", {})["practical"] = 0

    def enter_stage(self, index: int, actor="") -> dict:
        self._enter_stage(int(index))
        return self.save("stage.enter", actor)

    def pause_timer(self, actor="") -> dict:
        p = self.payload
        if not p.get("timerRunning") or not p.get("stageEndsAt"):
            raise CompetitionError("当前计时不可暂停")
        p["stagePausedRemaining"] = max(0, int((p["stageEndsAt"] - now_ms()) / 1000))
        p["stageEndsAt"] = None
        p["timerRunning"] = False
        return self.save("timer.pause", actor)

    def resume_timer(self, actor="") -> dict:
        p = self.payload
        if p.get("timerRunning"):
            return p
        remaining = int(p.get("stagePausedRemaining") or 0)
        p["stageEndsAt"] = now_ms() + max(0, remaining) * 1000
        p["stagePausedRemaining"] = None
        p["timerRunning"] = True
        return self.save("timer.resume", actor)

    def reset_timer(self, actor="") -> dict:
        p = self.payload
        p["stageEndsAt"] = now_ms() + int(self.stage(p).duration) * 1000
        p["stagePausedRemaining"] = None
        p["timerRunning"] = True
        return self.save("timer.reset", actor)

    def import_midgame(self, data: dict, actor="") -> dict:
        p = self.payload
        p["midgame"] = data or {}
        return self.save("midgame.import", actor)

    def publish_awards(self, awards: dict, actor="") -> dict:
        p = self.payload
        p["awards"] = {
            "org": awards.get("org") or [],
            "model": awards.get("model") or "",
            "teacher": awards.get("teacher") or "",
        }
        p["event"]["published"] = True
        return self.save("awards.publish", actor)

    def advance_stage(self, actor="") -> dict:
        p = self.payload
        if p.get("settlement") or p["event"].get("finished"):
            raise CompetitionError("当前不能推进")
        stage = self.stage()
        if stage.checkpoint and stage.id not in p.get("settledStages", []):
            raise CompetitionError("请先结算本环节")
        if stage.id == "must" and not self.all_must_submitted():
            raise CompetitionError("必答尚未全部提交")
        if stage.kind == "rush" and not p["rush"].get("complete"):
            raise CompetitionError("抢答尚未完成")
        if p["stageIndex"] >= len(p["stages"]) - 1:
            raise CompetitionError("已经是最后环节")
        self._enter_stage(p["stageIndex"] + 1)
        return self.save("stage.advance", actor)

    def push_after_settlement(self, actor="") -> dict:
        p = self.payload
        s = p.get("settlement")
        if not s:
            raise CompetitionError("没有待推进的结算")
        if not s.get("applied"):
            raise CompetitionError("结算尚未进入过渡状态")
        if s["final"]:
            p["event"]["finished"] = True
            p["timerRunning"] = False
            p["stageEndsAt"] = None
            p["finalRows"] = s["rows"]
            p["settlement"] = None
        else:
            self._enter_stage(p["stageIndex"] + 1)
        return self.save("settlement.push", actor)

    def reveal_settlement(self, actor="") -> dict:
        s = self.payload.get("settlement")
        if not s:
            raise CompetitionError("没有结算")
        s["applied"] = True
        return self.save("settlement.reveal", actor)

    # ---------- must ----------
    def all_must_submitted(self) -> bool:
        p = self.payload
        return all(p["must"]["submitted"].get(t["id"]) for t in p["teams"] if not t.get("out"))

    def submit_must(self, team_id: str, answers: dict, actor="") -> dict:
        p = self.payload
        if self.stage().id != "must":
            raise CompetitionError("当前不是必答环节")
        team = self.team_payload(team_id)
        if not team or team.get("out"):
            raise CompetitionError("队伍无效")
        if p["must"]["submitted"].get(team_id):
            raise CompetitionError("本队已提交")
        qs = self.db.query(Question).filter(Question.pool == "must").all()
        correct = 0
        normalized = {}
        for q in qs:
            value = (answers or {}).get(q.id, "")
            if value:
                normalized[q.id] = value
            if value == q.answer:
                correct += 1
        p["must"]["answers"][team_id] = normalized
        p["must"]["submitted"][team_id] = True
        team["scores"]["must"] = round1(correct * 5)
        return self.save("must.submit", actor)

    def simulate_must(self, actor="") -> dict:
        qs = self.db.query(Question).filter(Question.pool == "must").all()
        for t in self.payload["teams"]:
            if t.get("out") or self.payload["must"]["submitted"].get(t["id"]):
                continue
            answers = {}
            for i, q in enumerate(qs):
                wrong = (t["no"] + i) % 5 == 0
                keys = list((q.options or {}).keys())
                answers[q.id] = next((k for k in keys if k != q.answer), q.answer) if wrong else q.answer
            self.submit_must(t["id"], answers, actor)
        return self.snapshot()

    # ---------- rush ----------
    def rush_base(self) -> int:
        return int(self.stage().question_count or 5)

    def rush_max(self) -> int:
        return len(self.rush_questions())

    def rush_cutoff_tie(self, p=None) -> bool:
        payload = p or self.payload
        stage = self.stage(payload)
        if stage.id != "rush1" or int(payload["rush"].get("index") or 0) < self.rush_base() - 1:
            return False
        eliminate = int(stage.eliminate or 0)
        if not eliminate:
            return False
        teams = [t for t in payload["teams"] if not t.get("out")]
        teams.sort(key=lambda t: (-(t.get("scores", {}).get("rush1") or 0), t["no"]))
        boundary = len(teams) - eliminate - 1
        if boundary < 0 or boundary + 1 >= len(teams):
            return False
        a = teams[boundary].get("scores", {}).get("rush1") or 0
        b = teams[boundary + 1].get("scores", {}).get("rush1") or 0
        return a == b

    def rush_push(self, actor="") -> dict:
        p = self.payload
        if self.stage().kind != "rush":
            raise CompetitionError("当前不是抢答环节")
        r = p["rush"]
        count = self.rush_max()
        if not count:
            raise CompetitionError("没有抢答题")
        if r.get("confirmed"):
            if int(r.get("index") or 0) >= count - 1:
                raise CompetitionError("题目已全部推完")
            if int(r.get("index") or 0) >= self.rush_base() - 1 and not self.rush_cutoff_tie():
                raise CompetitionError("当前不需要加赛")
            r["index"] = int(r.get("index") or 0) + 1
        elif r.get("pushed"):
            raise CompetitionError("本题尚未结束")
        r.update({
            "pushed": True, "buzzed": None, "revealed": False, "result": None,
            "confirmed": False, "complete": False, "streamPos": 0, "optionCount": 0,
            "streamStartedAt": now_ms(), "buzzOpenAt": None,
        })
        q = self.rush_question()
        if q:
            r["buzzOpenAt"] = now_ms() + len(q.title) * CHAR_STREAM_MS + STREAM_LEAD_MS + len(q.options or {}) * OPTION_STREAM_MS
        return self.save("rush.push", actor)

    def rush_buzz(self, team_id: str, request_id: str = "", actor="") -> dict:
        p = self.payload
        r = p["rush"]
        if self.stage().kind != "rush":
            raise CompetitionError("当前不是抢答环节")
        if not r.get("pushed") or r.get("buzzed") or r.get("confirmed"):
            raise CompetitionError("当前不能抢答")
        if r.get("buzzOpenAt") and now_ms() < r["buzzOpenAt"]:
            raise CompetitionError("选项尚未出完")
        team = self.team_payload(team_id)
        if not team or team.get("out"):
            raise CompetitionError("队伍无效")
        seq = int(r.get("index") or 0) + 1
        winner = BuzzWinner(stage_id=self.stage().id, question_seq=seq, team_id=team_id, request_id=request_id)
        self.db.add(winner)
        try:
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(BuzzWinner).filter(
                BuzzWinner.stage_id == self.stage().id, BuzzWinner.question_seq == seq
            ).first()
            raise CompetitionError(f"手慢了，{existing.team_id if existing else '其他队伍'} 已抢到")
        r["buzzed"] = team_id
        return self.save("rush.buzz", actor)

    def rush_open_now(self, actor="") -> dict:
        p = self.payload
        r = p["rush"]
        q = self.rush_question()
        if not r.get("pushed") or not q:
            raise CompetitionError("当前没有已推送题目")
        r["streamPos"] = len(q.title)
        r["optionCount"] = len(q.options or {})
        r["buzzOpenAt"] = now_ms()
        return self.save("rush.open-now", actor)

    def rush_reveal(self, actor="") -> dict:
        p = self.payload
        r = p["rush"]
        if not r.get("buzzed"):
            raise CompetitionError("还没有队伍抢答")
        r["revealed"] = True
        q = self.rush_question()
        if q:
            r["streamPos"] = len(q.title)
            r["optionCount"] = len(q.options or {})
        return self.save("rush.reveal", actor)

    def _rush_complete(self):
        p = self.payload
        r = p["rush"]
        if int(r.get("index") or 0) < self.rush_base() - 1:
            r["complete"] = False
            return
        r["complete"] = True
        r["overtime"] = int(r.get("index") or 0) >= self.rush_base()
        r["maxed"] = bool(self.rush_cutoff_tie() and int(r.get("index") or 0) >= self.rush_max() - 1)

    def rush_confirm(self, ok: bool, actor="") -> dict:
        p = self.payload
        r = p["rush"]
        if not r.get("buzzed") or not r.get("revealed") or r.get("confirmed"):
            raise CompetitionError("当前不能判定")
        team = self.team_payload(r["buzzed"])
        stage = self.stage()
        delta = int(stage.score_right if ok else stage.score_wrong or 0)
        team.setdefault("scores", {})[stage.id] = round1((team["scores"].get(stage.id) or 0) + delta)
        r["result"] = "correct" if ok else "wrong"
        r["confirmed"] = True
        r["history"].append({
            "index": int(r.get("index") or 0) + 1, "teamId": team["id"], "teamName": team["name"],
            "delta": delta, "result": r["result"],
        })
        self._rush_complete()
        return self.save("rush.confirm", actor)

    def rush_skip(self, actor="") -> dict:
        p = self.payload
        r = p["rush"]
        if not r.get("pushed") or r.get("buzzed") or r.get("confirmed"):
            raise CompetitionError("当前不能跳过")
        r["history"].append({"index": int(r.get("index") or 0) + 1, "teamId": None, "teamName": "无人抢答", "delta": 0, "result": "none"})
        r["result"] = "none"
        r["confirmed"] = True
        self._rush_complete()
        return self.save("rush.skip", actor)

    # ---------- case / practice oral ----------
    def _oral(self, kind: str):
        if kind not in ("case", "practice"):
            raise CompetitionError("环节类型错误")
        if self.stage().id != kind:
            raise CompetitionError("当前不是该环节")
        return self.payload[kind]

    def oral_call(self, kind: str, team_id: str, actor="") -> dict:
        oral = self._oral(kind)
        if oral.get("judging") or oral.get("current"):
            raise CompetitionError("请先完成当前队伍")
        team = self.team_payload(team_id)
        if not team or team.get("out") or oral["finished"].get(team_id):
            raise CompetitionError("队伍无效")
        oral.update({
            "current": team_id, "called": True, "phase": "idle",
            "thinkEndsAt": None, "answerEndsAt": None, "timeUp": False, "opening": None,
            "index": max(0, oral["queue"].index(team_id)) if team_id in oral["queue"] else 0,
        })
        return self.save(f"{kind}.call", actor)

    def oral_draw(self, kind: str, team_id: str, box_no: int | None = None, actor="") -> dict:
        oral = self._oral(kind)
        if oral.get("current") != team_id or not oral.get("called") or oral.get("judging"):
            raise CompetitionError("当前不能抽题")
        if oral["draw"].get(team_id) or oral.get("phase") != "idle":
            raise CompetitionError("本队已抽取盲盒")
        used = set(oral["draw"].values())
        qs = [q for q in self.oral_questions(kind) if q.id not in used]
        if box_no is not None:
            q = next((x for x in qs if int(x.box_no or 0) == int(box_no) + 1), None)
        else:
            q = qs[0] if qs else None
        if not q:
            raise CompetitionError("没有可选盲盒")
        draw = Draw(stage_id=kind, team_id=team_id, question_id=q.id, box_no=int(q.box_no or 0) - 1)
        self.db.add(draw)
        try:
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            raise CompetitionError("该盲盒已被选择")
        oral["draw"][team_id] = q.id
        oral["boxIndex"][team_id] = int(q.box_no or 1) - 1
        oral["phase"] = "thinking"
        oral["thinkEndsAt"] = now_ms() + 60_000
        oral["answerEndsAt"] = None
        return self.save(f"{kind}.draw", actor)

    def oral_start(self, kind: str, team_id: str, actor="") -> dict:
        oral = self._oral(kind)
        if oral.get("current") != team_id or oral.get("phase") != "thinking":
            raise CompetitionError("当前不在思考阶段")
        oral["phase"] = "answering"
        oral["thinkEndsAt"] = None
        oral["answerEndsAt"] = now_ms() + 300_000
        return self.save(f"{kind}.start", actor)

    def oral_submit(self, kind: str, team_id: str, actor="") -> dict:
        oral = self._oral(kind)
        if oral.get("current") != team_id or not oral["draw"].get(team_id):
            raise CompetitionError("当前不能提交")
        if oral["submitted"].get(team_id):
            raise CompetitionError("本队已提交")
        oral["answers"][team_id] = "（现场口头作答）"
        oral["submitted"][team_id] = True
        oral["phase"] = "done"
        oral["judging"] = True
        oral["thinkEndsAt"] = None
        oral["answerEndsAt"] = None
        return self.save(f"{kind}.submit", actor)

    def oral_assist(self, kind: str, team_id: str, actor="") -> dict:
        oral = self._oral(kind)
        if not oral["draw"].get(team_id):
            raise CompetitionError("尚未抽题")
        if oral["submitted"].get(team_id):
            raise CompetitionError("已提交作答")
        if oral["assist"].get(team_id):
            raise CompetitionError("本队已使用 AI 辅助")
        oral["assist"][team_id] = True
        return self.save(f"{kind}.assist", actor)

    def oral_next(self, kind: str, actor="") -> dict:
        oral = self._oral(kind)
        tid = oral.get("current")
        if not tid or not oral["submitted"].get(tid):
            raise CompetitionError("当前队伍尚未提交")
        if not self.judge_complete(kind, tid):
            raise CompetitionError("5 名裁判尚未全部提交")
        oral["finished"][tid] = True
        pending = [x for x in oral["queue"] if not oral["finished"].get(x)]
        oral["complete"] = not pending
        oral["current"] = None
        oral["called"] = False
        oral["phase"] = "idle"
        oral["judging"] = False
        oral["thinkEndsAt"] = None
        oral["answerEndsAt"] = None
        oral["index"] = oral["queue"].index(pending[0]) if pending else len(oral["queue"]) - 1
        return self.save(f"{kind}.next", actor)

    def simulate_oral_remaining(self, actor="") -> dict:
        for kind in ("case", "practice"):
            if self.stage().id != kind:
                continue
            oral = self.payload[kind]
            guard = 0
            while any(not oral["finished"].get(t) for t in oral["queue"]) and guard < 20:
                guard += 1
                if not oral.get("current"):
                    nxt = next(t for t in oral["queue"] if not oral["finished"].get(t))
                    self.oral_call(kind, nxt, actor)
                    oral = self.payload[kind]
                tid = oral["current"]
                if not oral["draw"].get(tid):
                    self.oral_draw(kind, tid, None, actor)
                    oral = self.payload[kind]
                if oral["phase"] == "thinking":
                    self.oral_start(kind, tid, actor)
                self.oral_submit(kind, tid, actor)
                self.simulate_judges(kind, tid, actor)
                self.oral_next(kind, actor)
                oral = self.payload[kind]
        return self.snapshot()

    # ---------- judge ----------
    def judge_target(self) -> str | None:
        p = self.payload
        stage = self.stage()
        if stage.kind == "rush" and p["rush"].get("pushed") and not p["rush"].get("confirmed"):
            q = self.rush_question()
            if q:
                elapsed = max(0, now - int(p["rush"].get("streamStartedAt") or now))
                pos = min(len(q.title), elapsed // CHAR_STREAM_MS)
                if pos != p["rush"].get("streamPos"):
                    p["rush"]["streamPos"] = pos
                    changed = True
                if pos >= len(q.title):
                    opt_elapsed = elapsed - len(q.title) * CHAR_STREAM_MS - STREAM_LEAD_MS
                    count = 0 if opt_elapsed < 0 else min(len(q.options or {}), opt_elapsed // OPTION_STREAM_MS + 1)
                    if count != p["rush"].get("optionCount"):
                        p["rush"]["optionCount"] = count
                        changed = True
        if stage.id in ("case", "practice"):
            oral = p[stage.id]
            return oral.get("current") if oral.get("judging") else None
        if stage.id == "practical":
            return p["practical"].get("current") if p["practical"].get("judging") else None
        return None

    def set_judge_score(self, stage_key: str, team_id: str, judge_id: str, dims: list, actor="") -> dict:
        if self.stage().id != stage_key:
            raise CompetitionError("当前不是该环节")
        if self.payload.get("event", {}).get("finished"):
            raise CompetitionError("比赛已结束，不能修改评分")
        if stage_key in self.payload.get("settledStages", []) or self.payload.get("settlement"):
            raise CompetitionError("本环节已结算，不能修改评分")
        target = self.judge_target()
        key = f"{stage_key}:{team_id}:{judge_id}"
        existing = self.payload.get("judgeScores", {}).get(key)
        if isinstance(existing, list):
            raise CompetitionError("该队评分已提交，不能修改")
        if target != team_id:
            raise CompetitionError("当前不是该队评分")
        if len(dims) < 3:
            raise CompetitionError("需要三个维度")
        values = []
        for i, x in enumerate(dims[:3]):
            value = int(round(float(x)))
            if value < 0 or value > SCORE_MAX[i]:
                raise CompetitionError(f"第 {i + 1} 个维度分值范围是 0–{SCORE_MAX[i]}")
            values.append(value)
        self.payload["judgeScores"][f"{stage_key}:{team_id}:{judge_id}"] = values
        row = self.db.query(JudgeScore).filter(
            JudgeScore.stage_id == stage_key, JudgeScore.team_id == team_id, JudgeScore.judge_id == judge_id
        ).first()
        if row:
            row.dims = values
        else:
            self.db.add(JudgeScore(stage_id=stage_key, team_id=team_id, judge_id=judge_id, dims=values))
        return self.save(f"{stage_key}.score", actor)

    def simulate_judges(self, stage_key: str, team_id: str, actor="") -> dict:
        for j in self.payload["judges"]:
            key = f"{stage_key}:{team_id}:{j['id']}"
            if self.payload["judgeScores"].get(key):
                continue
            seed = j.get("no", 1) * 7 + self.get_team(team_id).no * 3
            dims = [min(SCORE_MAX[i], int(SCORE_MAX[i] * 0.8) + (seed + i * 3) % 6) for i in range(3)]
            self.payload["judgeScores"][key] = dims
            self.db.add(JudgeScore(stage_id=stage_key, team_id=team_id, judge_id=j["id"], dims=dims))
        return self.save(f"{stage_key}.simulate", actor)

    # ---------- practical ----------
    def practical_push(self, team_id: str, actor="") -> dict:
        p = self.payload
        practical = p["practical"]
        if self.stage().id != "practical" or practical.get("current"):
            raise CompetitionError("当前不能推送")
        team = self.team_payload(team_id)
        if not team or team.get("out") or practical["finished"].get(team_id):
            raise CompetitionError("队伍无效")
        practical.update({
            "current": team_id, "startedAt": None, "endsAt": None,
            "confirmedAt": None, "usedSeconds": None, "timeUp": False, "judging": False,
            "index": max(0, practical["queue"].index(team_id)) if team_id in practical["queue"] else 0,
        })
        return self.save("practical.push", actor)

    def practical_start(self, team_id: str, actor="") -> dict:
        practical = self.payload["practical"]
        if practical.get("current") != team_id or practical.get("startedAt") or practical.get("confirmedAt"):
            raise CompetitionError("当前不能开始")
        practical["startedAt"] = now_ms()
        practical["endsAt"] = now_ms() + int(practical.get("timeLimit") or 180) * 1000
        practical["timeUp"] = False
        return self.save("practical.start", actor)

    def practical_confirm(self, team_id: str, actor="") -> dict:
        practical = self.payload["practical"]
        if practical.get("current") != team_id or not practical.get("startedAt") or practical.get("confirmedAt"):
            raise CompetitionError("当前不能确认")
        practical["usedSeconds"] = min(int(practical.get("timeLimit") or 180),
                                      max(0, int((now_ms() - practical["startedAt"]) / 1000)))
        practical["confirmedAt"] = now_ms()
        practical["judging"] = True
        return self.save("practical.confirm", actor)

    def simulate_practical_remaining(self, actor="") -> dict:
        """演示用：由主控一键补齐实操剩余队伍的上场、开始、确认和裁判评分。"""
        if self.stage().id != "practical":
            raise CompetitionError("当前不是实操环节")
        guard = 0
        while guard < 10:
            guard += 1
            practical = self.payload["practical"]
            pending = [x for x in practical["queue"] if not practical["finished"].get(x)]
            if not pending:
                break
            if not practical.get("current"):
                self.practical_push(pending[0], actor)
            tid = self.payload["practical"].get("current")
            if not tid:
                break
            if not self.payload["practical"].get("startedAt"):
                self.practical_start(tid, actor)
            if not self.payload["practical"].get("confirmedAt"):
                self.practical_confirm(tid, actor)
            self.simulate_judges("practical", tid, actor)
            self.practical_next(actor)
        return self.snapshot()

    def practical_next(self, actor="") -> dict:
        practical = self.payload["practical"]
        tid = practical.get("current")
        if not tid or not practical.get("confirmedAt"):
            raise CompetitionError("当前队伍尚未确认")
        if not self.judge_complete("practical", tid):
            raise CompetitionError("5 名裁判尚未全部提交")
        practical["finished"][tid] = True
        pending = [x for x in practical["queue"] if not practical["finished"].get(x)]
        practical["complete"] = not pending
        practical["current"] = None
        practical["judging"] = False
        practical["startedAt"] = None
        practical["endsAt"] = None
        practical["confirmedAt"] = None
        practical["timeUp"] = False
        practical["index"] = practical["queue"].index(pending[0]) if pending else len(practical["queue"]) - 1
        return self.save("practical.next", actor)

    # ---------- settlement ----------
    def settle_stage(self, actor="") -> dict:
        p = self.payload
        if not self.can_settle():
            raise CompetitionError("暂不满足结算条件")
        stage = self.stage()
        rows = []
        for r in self.ranking():
            rows.append({
                "teamId": r["team"]["id"], "name": r["team"]["name"], "total": r["total"],
                "rank": r["rank"], "out": False, "award": "",
            })
        final = False
        if stage.id == "rush1":
            for row in rows[-3:]:
                row["out"] = True
                row["award"] = "铜奖"
        elif stage.id == "case":
            for row in rows[-2:]:
                row["out"] = True
                row["award"] = "铜奖"
        elif stage.id == "practice":
            if rows:
                rows[-1]["out"] = True
                rows[-1]["award"] = "银奖"
        elif stage.id == "practical":
            final = True
            if rows:
                rows[0]["award"] = "金奖"
                rows[0]["out"] = True
            if len(rows) > 1:
                rows[1]["award"] = "银奖"
                rows[1]["out"] = True
            # 决赛最终成绩要包含此前已淘汰队伍，而不是只显示最后两队
            active_ids = {r["teamId"] for r in rows}
            for team in p["teams"]:
                if team["id"] in active_ids:
                    continue
                rows.append({
                    "teamId": team["id"], "name": team["name"], "total": None,
                    "rank": 0, "out": True, "award": team.get("award") or "铜奖",
                })
            order = {"金奖": 0, "银奖": 1, "铜奖": 2}
            rows.sort(key=lambda r: (order.get(r["award"], 9), -1 if r["total"] is None else -r["total"], r["name"]))
            for i, row in enumerate(rows, 1):
                row["rank"] = i
        awarded = {r["teamId"]: r for r in rows}
        for t in p["teams"]:
            r = awarded.get(t["id"])
            if r:
                t["out"] = bool(r["out"])
                t["award"] = r["award"]
        next_stage = p["stages"][p["stageIndex"] + 1] if p["stageIndex"] + 1 < len(p["stages"]) else None
        p["settledStages"].append(stage.id)
        p["settlement"] = {
            "stageKey": stage.id, "stageName": stage.name, "final": final, "rows": rows,
            "nextName": "最终成绩" if final else (next_stage["short"] if next_stage else "比赛结束"),
            "endsAt": now_ms() + 8000, "applied": False,
        }
        p["timerRunning"] = False
        p["stageEndsAt"] = None
        if final:
            p["finalRows"] = rows
        self.db.query(JudgeScore).filter(JudgeScore.stage_id == stage.id).delete()
        return self.save("stage.settle", actor)

    # ---------- tick ----------
    def tick(self) -> bool:
        p = self.payload
        changed = False
        now = now_ms()
        if p.get("settlement") and not p["settlement"].get("applied") and now >= int(p["settlement"]["endsAt"]):
            p["settlement"]["applied"] = True
            changed = True
        stage = self.stage()
        if stage.kind == "rush" and p["rush"].get("pushed") and not p["rush"].get("confirmed"):
            q = self.rush_question()
            if q:
                elapsed = max(0, now - int(p["rush"].get("streamStartedAt") or now))
                pos = min(len(q.title), elapsed // CHAR_STREAM_MS)
                if pos != p["rush"].get("streamPos"):
                    p["rush"]["streamPos"] = pos
                    changed = True
                if pos >= len(q.title):
                    opt_elapsed = elapsed - len(q.title) * CHAR_STREAM_MS - STREAM_LEAD_MS
                    count = 0 if opt_elapsed < 0 else min(len(q.options or {}), opt_elapsed // OPTION_STREAM_MS + 1)
                    if count != p["rush"].get("optionCount"):
                        p["rush"]["optionCount"] = count
                        changed = True
        if stage.id in ("case", "practice"):
            oral = p[stage.id]
            if oral.get("current"):
                if oral.get("phase") == "thinking" and oral.get("thinkEndsAt") and now >= oral["thinkEndsAt"]:
                    oral["phase"] = "answering"
                    oral["thinkEndsAt"] = None
                    oral["answerEndsAt"] = now + 300_000
                    changed = True
                if oral.get("phase") == "answering" and oral.get("answerEndsAt") and now >= oral["answerEndsAt"]:
                    oral["answerEndsAt"] = None
                    oral["timeUp"] = True
                    changed = True
        if stage.id == "practical":
            practical = p["practical"]
            if practical.get("startedAt") and not practical.get("confirmedAt") and practical.get("endsAt") and now >= practical["endsAt"]:
                practical["timeUp"] = True
                changed = True
        if changed:
            self.rev_only()
        return changed

    def rev_only(self):
        p = self.payload
        p["rev"] = int(p.get("rev") or 0) + 1
        self.state.version = p["rev"]
        self.state.payload = copy.deepcopy(p)
        flag_modified(self.state, "payload")
        self.db.commit()
