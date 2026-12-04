from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import User
from ..service import CompetitionError, CompetitionService
from .ws import broadcast_current

router = APIRouter(prefix="/api/team", tags=["team"])


class MustBody(BaseModel):
    answers: dict


class DrawBody(BaseModel):
    boxNo: int | None = None


class BuzzBody(BaseModel):
    requestId: str = ""


async def _run(fn):
    try:
        result = fn()
    except CompetitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    await broadcast_current()
    return result.snapshot() if hasattr(result, "snapshot") else result


def _team(user: User) -> str:
    if not user.team_id:
        raise HTTPException(status_code=403, detail="不是队伍账号")
    return user.team_id


@router.post("/must/submit")
async def must_submit(body: MustBody, user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.submit_must(_team(user), body.answers, user.username))


@router.post("/rush/buzz")
async def rush_buzz(body: BuzzBody, user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.rush_buzz(_team(user), body.requestId, user.username))


@router.post("/practical/start")
async def practical_start(user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.practical_start(_team(user), user.username))


@router.post("/practical/confirm")
async def practical_confirm(user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.practical_confirm(_team(user), user.username))


@router.post("/{kind}/draw")
async def draw(kind: str, body: DrawBody, user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.oral_draw(kind, _team(user), body.boxNo, user.username))


@router.post("/{kind}/start")
async def start(kind: str, user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.oral_start(kind, _team(user), user.username))


@router.post("/{kind}/confirm")
async def confirm(kind: str, user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.oral_submit(kind, _team(user), user.username))


@router.post("/{kind}/assist")
async def assist(kind: str, user: User = Depends(require_role("team")), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    return await _run(lambda: service.oral_assist(kind, _team(user), user.username))
