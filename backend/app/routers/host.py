from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import User
from ..service import CompetitionError, CompetitionService
from .ws import broadcast_current

router = APIRouter(prefix="/api/host", tags=["host"])


class TeamBody(BaseModel):
    teamId: str


class ConfirmBody(BaseModel):
    result: str


class PracticalBody(BaseModel):
    teamId: str


class StageBody(BaseModel):
    index: int


class AwardsBody(BaseModel):
    org: list[str] = []
    model: str = ""
    teacher: str = ""


async def _run(fn):
    try:
        result = fn()
    except CompetitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    await broadcast_current()
    return result.snapshot() if hasattr(result, "snapshot") else result


@router.post("/start")
async def start(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.start_event(user.username))


@router.post("/stage/enter")
async def enter_stage(body: StageBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.enter_stage(body.index, user.username))


@router.post("/timer/pause")
async def pause_timer(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.pause_timer(user.username))


@router.post("/timer/resume")
async def resume_timer(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.resume_timer(user.username))


@router.post("/timer/reset")
async def reset_timer(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.reset_timer(user.username))


@router.post("/midgame/import")
async def import_midgame(body: dict, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.import_midgame(body, user.username))


@router.post("/awards")
async def awards(body: AwardsBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.publish_awards(body.model_dump(), user.username))


@router.post("/advance")
async def advance(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.advance_stage(user.username))


@router.post("/must/simulate")
async def simulate_must(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.simulate_must(user.username))


@router.post("/rush/push")
async def rush_push(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.rush_push(user.username))


@router.post("/rush/open-now")
async def rush_open_now(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.rush_open_now(user.username))


@router.post("/rush/reveal")
async def rush_reveal(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.rush_reveal(user.username))


@router.post("/rush/confirm")
async def rush_confirm(body: ConfirmBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.rush_confirm(body.result == "correct", user.username))


@router.post("/rush/skip")
async def rush_skip(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.rush_skip(user.username))


@router.post("/{kind}/call")
async def oral_call(kind: str, body: TeamBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.oral_call(kind, body.teamId, user.username))


@router.post("/{kind}/force-submit")
async def force_submit(kind: str, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    if kind not in ("case", "practice"):
        raise HTTPException(status_code=404, detail="环节不存在")
    oral = service.payload[kind]
    tid = oral.get("current")
    if not tid:
        raise HTTPException(status_code=409, detail="当前没有队伍")
    return await _run(lambda: service.oral_submit(kind, tid, user.username))


@router.post("/practical/push")
async def practical_push(body: PracticalBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.practical_push(body.teamId, user.username))


@router.post("/practical/next")
async def practical_next(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.practical_next(user.username))



@router.post("/practical/simulate")
async def practical_simulate(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.simulate_practical_remaining(user.username))


@router.post("/{kind}/next")
async def oral_next(kind: str, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.oral_next(kind, user.username))


@router.post("/{kind}/simulate")
async def oral_simulate(kind: str, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    if kind not in ("case", "practice"):
        raise HTTPException(status_code=404, detail="环节不存在")
    service = CompetitionService(db)
    return await _run(lambda: service.simulate_oral_remaining(user.username))


@router.post("/{kind}/simulate-judges")
async def simulate_judges(kind: str, body: TeamBody, user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.simulate_judges(kind, body.teamId, user.username))


@router.post("/settle")
async def settle(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.settle_stage(user.username))


@router.post("/settlement/reveal")
async def settlement_reveal(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.reveal_settlement(user.username))


@router.post("/settlement/push")
async def settlement_push(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.push_after_settlement(user.username))


@router.post("/reset")
async def reset(user: User = Depends(require_role("host")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.reset_event(user.username))
