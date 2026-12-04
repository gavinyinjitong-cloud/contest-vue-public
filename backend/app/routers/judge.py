from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_role
from ..models import User
from ..service import CompetitionError, CompetitionService
from .ws import broadcast_current

router = APIRouter(prefix="/api/judge", tags=["judge"])


class ScoreBody(BaseModel):
    stageId: str
    teamId: str
    dims: list[int]


@router.post("/score")
async def score(body: ScoreBody, user: User = Depends(require_role("judge")), db: Session = Depends(get_db)):
    if not user.judge_no:
        raise HTTPException(status_code=403, detail="不是裁判账号")
    service = CompetitionService(db)
    try:
        service.set_judge_score(body.stageId, body.teamId, f"judge{user.judge_no}", body.dims, user.username)
    except CompetitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    await broadcast_current()
    return service.snapshot()
