import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import Base, SessionLocal, engine
from .routers import auth, host, judge, setup, state, team, ws
from .migrations import migrate_score_scale
from .seed import seed_database
from .service import CompetitionService


async def tick_loop():
    while True:
        await asyncio.sleep(0.25)
        db = SessionLocal()
        try:
            service = CompetitionService(db)
            if service.tick():
                await ws.broadcast_current()
        except Exception as exc:
            print("[tick]", exc)
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        migrate_score_scale(db)
    finally:
        db.close()
    task = asyncio.create_task(tick_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="设备技能 AI 挑战赛 彩排版", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(state.router)
app.include_router(host.router)
app.include_router(team.router)
app.include_router(judge.router)
app.include_router(setup.router)
app.include_router(ws.router)


@app.get("/api/health")
def health():
    return {"ok": True}
