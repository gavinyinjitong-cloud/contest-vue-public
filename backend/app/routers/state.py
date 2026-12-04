from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..service import CompetitionService

router = APIRouter(prefix="/api", tags=["state"])


@router.get("/state")
def state(user=Depends(get_current_user), db: Session = Depends(get_db)):
    service = CompetitionService(db)
    snap = service.snapshot()
    snap["user"] = {
        "username": user.username, "role": user.role, "name": user.display_name,
        "teamId": user.team_id or "", "judgeId": f"judge{user.judge_no}" if user.judge_no else "",
    }
    return snap


@router.get("/screen")
def screen(db: Session = Depends(get_db)):
    return CompetitionService(db).snapshot()
