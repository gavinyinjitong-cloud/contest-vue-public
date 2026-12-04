import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import BASE_DIR
from .models import EventState, JudgeScore, Question, Stage, Team, User
from .security import hash_password

SEED_FILE = BASE_DIR / "seed_data.json"
STAGE_FIELDS = {
    "key", "index", "name", "short", "kind", "duration", "questionCount",
    "rule", "hint", "checkpoint", "final", "eliminate", "scoreRight", "scoreWrong", "silverForLast",
}


def load_seed():
    return json.loads(SEED_FILE.read_text())


def _question_type(pool, item):
    if item.get("type"):
        return item["type"]
    return {"case": "case", "practice": "practice", "practical": "practical"}.get(pool, "choice")


def seed_database(db: Session) -> None:
    data = load_seed()

    for team in data["teams"]:
        if not db.get(Team, team["id"]):
            db.add(Team(id=team["id"], no=team["no"], name=team["name"], unit=team.get("unit", ""),
                        captain=team.get("captain", ""), members=team.get("members", 4)))

    for stage in data["stages"]:
        if not db.get(Stage, stage["key"]):
            db.add(Stage(
                id=stage["key"], seq=stage["index"], name=stage["name"], short=stage["short"],
                kind=stage["kind"], duration=stage["duration"], question_count=stage["questionCount"],
                rule=stage.get("rule", ""), hint=stage.get("hint", ""),
                checkpoint=bool(stage.get("checkpoint")), final=bool(stage.get("final")),
                eliminate=int(stage.get("eliminate", 0)),
                score_right=stage.get("scoreRight"), score_wrong=stage.get("scoreWrong"),
            ))

    # 官方题库导入后不再补回示例题；只有空库（首次启动）才播种示例题。
    if db.query(Question).count() == 0:
        pools = [("must", data["must"]), ("case", data["case"]), ("practice", data["practice"])]
        pools += [("rush1", [q for q in data["rush"] if q["stage"] == "rush1"]),
                  ("rush2", [q for q in data["rush"] if q["stage"] == "rush2"])]
        pools.append(("practical", [data["practical"]]))

        for pool, items in pools:
            for item in items:
                if db.get(Question, item["id"]):
                    continue
                qtype = _question_type(pool, item)
                labels = {"choice": "选择题", "judge": "判断题", "case": "案例题", "practice": "实践题", "practical": "实操题"}
                db.add(Question(
                    id=item["id"], pool=pool, type=qtype, type_label=labels.get(qtype, qtype),
                    title=item.get("title", ""), text=item.get("text", ""),
                    options=item.get("options") or {}, answer=item.get("answer", ""),
                    explain=item.get("explain", ""), ai_answer=item.get("aiAnswer", ""),
                    answer_points=item.get("answerPoints") or [], assist_hint=item.get("assistHint", ""),
                    category=item.get("category", ""), box_no=item.get("boxNo"),
                    locked=True, reviewed=True,
                ))

    accounts = [("host", "demo123", "host", "刘成杰", None, None, "")]
    for j in data["judges"]:
        accounts.append((j["account"], "demo123", "judge", j["name"], None, int(j["no"]), j.get("org", "")))
    for t in data["teams"]:
        accounts.append((t["id"], "demo123", "team", t["name"], t["id"], None, t.get("unit", "")))
    for username, password, role, name, team_id, judge_no, org in accounts:
        if not db.query(User).filter(User.username == username).first():
            db.add(User(username=username, password_hash=hash_password(password), role=role,
                        display_name=name, team_id=team_id, judge_no=judge_no, org=org))
    db.commit()

    if not db.get(EventState, 1):
        db.add(EventState(id=1, version=1, payload=build_initial_payload(db)))
        db.commit()


def build_initial_payload(db: Session) -> dict:
    teams = db.query(Team).order_by(Team.no).all()
    stages = db.query(Stage).order_by(Stage.seq).all()
    judges = db.query(User).filter(User.role == "judge").order_by(User.judge_no).all()
    return {
        "rev": 1,
        "event": {
            "name": "设备技能 AI 挑战赛", "slogan": "四时有序 · 成长有节",
            "edition": "2026 · 现场版", "started": False, "finished": False, "published": False,
        },
        "teams": [{
            "id": t.id, "no": t.no, "name": t.name, "short": t.name, "captain": t.captain,
            "members": t.members, "unit": t.unit, "out": False, "award": "",
            "scores": {"must": None, "rush1": None, "rush2": None, "practical": None},
        } for t in teams],
        "judges": [{
            "id": u.username, "no": u.judge_no, "name": u.display_name,
            "account": u.username, "org": u.org,
        } for u in judges],
        "stages": [{
            "key": s.id, "index": s.seq, "name": s.name, "short": s.short, "kind": s.kind,
            "duration": s.duration, "questionCount": s.question_count, "rule": s.rule,
            "hint": s.hint, "checkpoint": bool(s.checkpoint), "final": bool(s.final),
            "eliminate": s.eliminate, "scoreRight": s.score_right, "scoreWrong": s.score_wrong,
        } for s in stages],
        "stageIndex": 0,
        "stageEndsAt": None,
        "stagePausedRemaining": None,
        "timerRunning": False,
        "settledStages": [],
        "must": {"submitted": {}, "answers": {}},
        "rush": create_rush_payload(),
        "case": create_oral_payload("case", [t.id for t in teams]),
        "practice": create_oral_payload("practice", [t.id for t in teams]),
        "practical": create_practical_payload([t.id for t in teams]),
        "judgeScores": {},
        "settlement": None,
        "finalRows": None,
        "midgame": None,
        "awards": {"org": [], "model": "", "teacher": ""},
        "rosterLocked": False,
        "scoreScale": "weighted",
        "setupTab": "teams",
        "setupSchedule": {},
    }


def create_rush_payload() -> dict:
    return {
        "index": 0, "pushed": False, "buzzed": None, "revealed": False,
        "result": None, "confirmed": False, "complete": False, "overtime": False,
        "maxed": False, "streamPos": 0, "optionCount": 0, "streamStartedAt": None,
        "buzzOpenAt": None, "history": [],
    }


def create_oral_payload(kind: str, queue: list[str]) -> dict:
    return {
        "queue": queue, "index": 0, "current": None, "called": False, "phase": "idle",
        "draw": {}, "boxIndex": {}, "answers": {}, "submitted": {}, "assist": {},
        "finished": {}, "judging": False, "complete": False, "timeUp": False,
        "thinkEndsAt": None, "answerEndsAt": None, "opening": None,
    }


def create_practical_payload(queue: list[str]) -> dict:
    return {
        "queue": queue, "index": 0, "current": None, "time": {}, "result": {},
        "finished": {}, "judging": False, "complete": False, "startedAt": None,
        "endsAt": None, "confirmedAt": None, "usedSeconds": None, "timeUp": False,
        "timeLimit": 180,
    }
