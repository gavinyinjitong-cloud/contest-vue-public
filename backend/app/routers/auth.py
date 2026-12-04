from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import User
from ..security import make_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginBody(BaseModel):
    username: str
    password: str


def user_info(user: User):
    return {
        "id": user.id, "username": user.username, "role": user.role,
        "name": user.display_name, "teamId": user.team_id or "",
        "judgeId": f"judge{user.judge_no}" if user.judge_no else "",
        "judgeNo": user.judge_no, "org": user.org,
    }


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username.strip()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    return {"token": make_token(user), "user": user_info(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": user_info(user)}
