import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..security import decode_token
from ..service import CompetitionService

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.connections: list[WebSocket] = []
        self.lock = asyncio.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        async with self.lock:
            self.connections.append(ws)

    async def disconnect(self, ws: WebSocket):
        async with self.lock:
            if ws in self.connections:
                self.connections.remove(ws)

    async def broadcast(self, payload: dict):
        message = json.dumps({"type": "state.snapshot", "version": payload.get("rev", 0), "payload": payload}, ensure_ascii=False)
        dead = []
        async with self.lock:
            for ws in list(self.connections):
                try:
                    await ws.send_text(message)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                if ws in self.connections:
                    self.connections.remove(ws)


manager = ConnectionManager()


def _snapshot() -> dict:
    db: Session = SessionLocal()
    try:
        return CompetitionService(db).snapshot()
    finally:
        db.close()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, token: str | None = None):
    if token:
        data = decode_token(token)
        if not data:
            await ws.close(code=4401)
            return
    await manager.connect(ws)
    try:
        snap = _snapshot()
        await ws.send_text(json.dumps({"type": "state.snapshot", "version": snap.get("rev", 0), "payload": snap}, ensure_ascii=False))
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=30)
            except asyncio.TimeoutError:
                await ws.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(ws)


async def broadcast_current():
    snap = _snapshot()
    await manager.broadcast(snap)
