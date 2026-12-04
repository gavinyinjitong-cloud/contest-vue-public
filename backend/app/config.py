import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("CONTEST_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_URL = os.getenv("CONTEST_DB_URL", f"sqlite:///{DATA_DIR / 'contest.db'}")
JWT_SECRET = os.getenv("CONTEST_JWT_SECRET", "demo-rehearsal-secret-change-before-production")
JWT_TTL_HOURS = int(os.getenv("CONTEST_JWT_TTL_HOURS", "12"))
ALLOW_DEMO = os.getenv("CONTEST_ALLOW_DEMO", "1") == "1"
