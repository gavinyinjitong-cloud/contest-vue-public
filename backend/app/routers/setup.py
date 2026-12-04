from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import Question, Stage, Team, User
from ..service import CompetitionService
from .ws import broadcast_current

router = APIRouter(prefix="/api/setup", tags=["setup"])


class TeamBody(BaseModel):
    captain: str | None = None


class JudgeBody(BaseModel):
    name: str | None = None


class StageBody(BaseModel):
    duration: int | None = None
    questionCount: int | None = None


class LockBody(BaseModel):
    locked: bool


class QuestionBody(BaseModel):
    id: str | None = None
    title: str
    type: str = "choice"
    category: str = ""
    options: dict = {}
    answer: str = ""
    explain: str = ""
    aiAnswer: str = ""
    answerPoints: list[str] = []
    assistHint: str = ""
    boxNo: int | None = None
    text: str = ""


class QuestionLockBody(BaseModel):
    ids: list[str]
    locked: bool


class ScheduleBody(BaseModel):
    schedule: dict


class QuestionImportBody(BaseModel):
    questions: list[dict]


@router.get("")
def get_setup(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    p = service.payload
    questions = db.query(Question).order_by(Question.pool, Question.box_no, Question.id).all()
    return {
        "teams": p["teams"],
        "judges": p["judges"],
        "stages": p["stages"],
        "questions": [{
            "id": q.id, "pool": q.pool, "type": q.type, "typeLabel": q.type_label,
            "title": q.title, "text": q.text, "options": q.options, "answer": q.answer,
            "explain": q.explain, "aiAnswer": q.ai_answer, "answerPoints": q.answer_points,
            "assistHint": q.assist_hint, "category": q.category, "boxNo": q.box_no,
            "locked": q.locked, "reviewed": q.reviewed,
        } for q in questions],
        "schedule": p.get("setupSchedule") or {},
        "rosterLocked": bool(p.get("rosterLocked")),
    }


@router.put("/teams/{team_id}")
async def update_team(team_id: str, body: TeamBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="队伍不存在")
    if body.captain is not None:
        team.captain = body.captain
    service = CompetitionService(db)
    for t in service.payload["teams"]:
        if t["id"] == team_id:
            t["captain"] = team.captain
    service.save("setup.team", user.username)
    await broadcast_current()
    return {"ok": True}


@router.put("/judges/{judge_id}")
async def update_judge(judge_id: str, body: JudgeBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    user_row = db.query(User).filter(User.username == judge_id, User.role == "judge").first()
    if not user_row:
        raise HTTPException(status_code=404, detail="裁判不存在")
    if body.name is not None:
        user_row.display_name = body.name
    service = CompetitionService(db)
    for j in service.payload["judges"]:
        if j["id"] == judge_id:
            j["name"] = user_row.display_name
    service.save("setup.judge", user.username)
    await broadcast_current()
    return {"ok": True}


@router.put("/stages/{stage_id}")
async def update_stage(stage_id: str, body: StageBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    stage = db.get(Stage, stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="环节不存在")
    if body.duration is not None:
        stage.duration = max(1, int(body.duration))
    if body.questionCount is not None:
        stage.question_count = max(0, int(body.questionCount))
    service = CompetitionService(db)
    for s in service.payload["stages"]:
        if s["key"] == stage_id:
            s["duration"] = stage.duration
            s["questionCount"] = stage.question_count
    service.save("setup.stage", user.username)
    await broadcast_current()
    return {"ok": True}


@router.post("/roster-lock")
async def lock_roster(body: LockBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    service.payload["rosterLocked"] = body.locked
    service.save("setup.roster-lock", user.username)
    await broadcast_current()
    return service.snapshot()


@router.post("/questions")
async def create_question(body: QuestionBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    qid = body.id or f"custom-{int(__import__('time').time() * 1000)}"
    pool = "must" if body.type in ("choice", "judge", "short") else body.type
    labels = {"choice": "选择题", "judge": "判断题", "short": "简答题", "case": "案例题", "practice": "实践题", "practical": "实操题"}
    if body.type == "choice":
        if not all(str(body.options.get(k, "")).strip() for k in ("A", "B", "C", "D")):
            raise HTTPException(status_code=400, detail="选择题需要填写 A–D 四个选项")
        if body.answer not in ("A", "B", "C", "D"):
            raise HTTPException(status_code=400, detail="选择题答案必须是 A–D")
    if body.type == "judge" and body.answer not in ("A", "B"):
        raise HTTPException(status_code=400, detail="判断题答案必须是 A/B")
    q = Question(id=qid, pool=pool, type=body.type, type_label=labels.get(body.type, body.type), title=body.title,
                 text=body.text, options=body.options or {}, answer=body.answer, explain=body.explain, ai_answer=body.aiAnswer,
                 answer_points=body.answerPoints, assist_hint=body.assistHint,
                 category=body.category, box_no=body.boxNo, locked=True, reviewed=True)
    db.add(q)
    db.commit()
    await broadcast_current()
    return {"id": qid}


@router.put("/questions/{question_id}")
async def update_question(question_id: str, body: QuestionBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    if body.type == "choice":
        if not all(str(body.options.get(k, "")).strip() for k in ("A", "B", "C", "D")):
            raise HTTPException(status_code=400, detail="选择题需要填写 A–D 四个选项")
        if body.answer not in ("A", "B", "C", "D"):
            raise HTTPException(status_code=400, detail="选择题答案必须是 A–D")
    if body.type == "judge" and body.answer not in ("A", "B"):
        raise HTTPException(status_code=400, detail="判断题答案必须是 A/B")
    q.pool = "must" if body.type in ("choice", "judge", "short") else body.type
    q.type = body.type
    q.type_label = {"choice": "选择题", "judge": "判断题", "short": "简答题", "case": "案例题", "practice": "实践题", "practical": "实操题"}.get(body.type, body.type)
    q.title = body.title
    q.text = body.text
    q.options = body.options or {}
    q.answer = body.answer
    q.explain = body.explain
    q.ai_answer = body.aiAnswer
    q.answer_points = body.answerPoints
    q.assist_hint = body.assistHint
    q.category = body.category
    q.box_no = body.boxNo
    db.commit()
    await broadcast_current()
    return {"ok": True}


@router.delete("/questions/{question_id}")
async def delete_question(question_id: str, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    q = db.get(Question, question_id)
    if q:
        db.delete(q)
        db.commit()
    await broadcast_current()
    return {"ok": True}


@router.post("/questions/lock")
async def lock_questions(body: QuestionLockBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    for q in db.query(Question).filter(Question.id.in_(body.ids)).all():
        q.locked = body.locked
    db.commit()
    await broadcast_current()
    return {"ok": True}


@router.get("/questions/export")
def export_questions(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    questions = db.query(Question).order_by(Question.pool, Question.box_no, Question.id).all()
    return {"questions": [{
        "id": q.id, "pool": q.pool, "type": q.type, "typeLabel": q.type_label,
        "title": q.title, "text": q.text, "options": q.options, "answer": q.answer,
        "explain": q.explain, "aiAnswer": q.ai_answer, "answerPoints": q.answer_points,
        "assistHint": q.assist_hint, "category": q.category, "boxNo": q.box_no,
        "locked": q.locked,
    } for q in questions]}


@router.post("/questions/import")
async def import_questions(body: QuestionImportBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    imported = skipped = 0
    errors = []
    existing = {(q.title.strip(), q.category.strip()) for q in db.query(Question).all()}
    for index, item in enumerate(body.questions or []):
        title = str(item.get("title") or "").strip()
        if not title:
            errors.append({"row": index + 1, "reason": "缺少题干"})
            continue
        category = str(item.get("category") or "").strip()
        if (title, category) in existing:
            skipped += 1
            continue
        qtype = str(item.get("type") or "choice")
        if qtype not in ("choice", "judge", "short", "case", "practice", "practical"):
            qtype = "choice"
        pool = "must" if qtype in ("choice", "judge", "short") else qtype
        qid = str(item.get("id") or f"import-{int(__import__('time').time() * 1000)}-{index}")
        if db.get(Question, qid):
            qid = f"{qid}-{index}"
        labels = {"choice": "选择题", "judge": "判断题", "short": "简答题", "case": "案例题", "practice": "实践题", "practical": "实操题"}
        db.add(Question(
            id=qid, pool=pool, type=qtype, type_label=labels[qtype], title=title,
            text=str(item.get("text") or ""), options=item.get("options") or {},
            answer=str(item.get("answer") or ""), explain=str(item.get("explain") or ""),
            ai_answer=str(item.get("aiAnswer") or ""), answer_points=item.get("answerPoints") or [],
            assist_hint=str(item.get("assistHint") or ""), category=category,
            box_no=item.get("boxNo"), locked=bool(item.get("locked", True)), reviewed=True,
        ))
        existing.add((title, category))
        imported += 1
    db.commit()
    await broadcast_current()
    return {"imported": imported, "skipped": skipped, "errors": errors}


@router.put("/schedule")
async def save_schedule(body: ScheduleBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    if service.payload.get("event", {}).get("started"):
        raise HTTPException(status_code=409, detail="比赛进行中不能修改赛程，请先重制比赛")
    allowed = {
        "must": {"choice", "judge", "short"},
        "rush1": {"choice"},
        "rush2": {"choice"},
        "case": {"case"},
        "practice": {"practice"},
        "practical": {"practical"},
    }
    schedule = {}
    selected_all = set()
    for stage_key, ids in (body.schedule or {}).items():
        if stage_key not in allowed or not isinstance(ids, list):
            continue
        clean = [str(x) for x in ids if str(x)]
        questions = db.query(Question).filter(Question.id.in_(clean)).all() if clean else []
        by_id = {q.id: q for q in questions}
        ordered = [by_id[x] for x in clean if x in by_id and by_id[x].type in allowed[stage_key]]
        if not ordered:
            continue
        schedule[stage_key] = [q.id for q in ordered]
        selected_all.update(q.id for q in ordered)
        for i, q in enumerate(ordered, 1):
            q.pool = stage_key
            q.box_no = i
    # 只处理本次提交的环节：未进入该环节新赛程的题目退回 bank
    present_stages = set(schedule.keys())
    for stage_key in present_stages:
        for q in db.query(Question).filter(Question.pool == stage_key).all():
            if q.id not in selected_all:
                q.pool = "bank"
                q.box_no = None
    service.payload["setupSchedule"] = schedule
    service.save("setup.schedule", user.username)
    await broadcast_current()
    return service.snapshot()
