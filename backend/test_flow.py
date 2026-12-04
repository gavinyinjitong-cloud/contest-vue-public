"""后端全流程冒烟测试：8→5→3→2，不依赖浏览器和网络。

运行：cd backend && .venv/bin/python test_flow.py
"""
import os
import tempfile
import unittest
from pathlib import Path

DB_FILE = Path(tempfile.gettempdir()) / "contest-vue-flow-test.db"
if DB_FILE.exists():
    DB_FILE.unlink()
os.environ["CONTEST_DB_URL"] = f"sqlite:///{DB_FILE}"

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.seed import seed_database  # noqa: E402
from app.service import CompetitionError, CompetitionService  # noqa: E402


class FullFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(engine)
        db = SessionLocal()
        seed_database(db)
        cls.service = CompetitionService(db)

    def _active(self):
        return [t for t in self.service.payload["teams"] if not t["out"]]

    def _rush_round(self, count):
        s = self.service
        for i in range(count):
            s.rush_push()
            s.payload["rush"]["buzzOpenAt"] = 0
            s.save("test.open")
            active = self._active()
            s.rush_buzz(active[i % len(active)]["id"])
            s.rush_reveal()
            s.rush_confirm(True)

    def test_full_flow(self):
        s = self.service
        s.start_event()
        s.simulate_must()
        self.assertTrue(s.all_must_submitted())
        s.advance_stage()
        self.assertEqual(s.stage().id, "rush1")

        self._rush_round(5)
        self.assertTrue(s.payload["rush"]["complete"])
        self.assertTrue(s.can_settle())
        s.settle_stage()
        self.assertFalse(s.payload["settlement"]["applied"])
        s.reveal_settlement()
        s.push_after_settlement()
        self.assertEqual(s.stage().id, "case")
        self.assertEqual(len(self._active()), 5)

        while not s.payload["case"]["complete"]:
            pending = [x for x in s.payload["case"]["queue"] if not s.payload["case"]["finished"].get(x)]
            tid = pending[0]
            s.oral_call("case", tid)
            s.oral_draw("case", tid, None)
            s.oral_start("case", tid)
            s.oral_submit("case", tid)
            s.set_judge_score("case", tid, "judge1", [30, 25, 20])
            with self.assertRaises(CompetitionError):
                s.set_judge_score("case", tid, "judge1", [31, 25, 20])
            s.simulate_judges("case", tid)
            s.oral_next("case")
        self.assertTrue(s.can_settle())
        s.settle_stage()
        s.reveal_settlement()
        s.push_after_settlement()
        self.assertEqual(s.stage().id, "break")
        s.advance_stage()
        self.assertEqual(s.stage().id, "practice")
        self.assertEqual(len(self._active()), 3)

        while not s.payload["practice"]["complete"]:
            pending = [x for x in s.payload["practice"]["queue"] if not s.payload["practice"]["finished"].get(x)]
            tid = pending[0]
            s.oral_call("practice", tid)
            s.oral_draw("practice", tid, None)
            s.oral_start("practice", tid)
            s.oral_submit("practice", tid)
            s.simulate_judges("practice", tid)
            s.oral_next("practice")
        s.settle_stage()
        s.reveal_settlement()
        s.push_after_settlement()
        self.assertEqual(s.stage().id, "rush2")
        self.assertEqual(len(self._active()), 2)

        self._rush_round(5)
        # 抢答竞速不是结算点，完成后由主控直接推进到实操
        s.advance_stage()
        self.assertEqual(s.stage().id, "practical")
        for tid in [t["id"] for t in self._active()]:
            s.practical_push(tid)
            s.practical_start(tid)
            s.practical_confirm(tid)
            s.simulate_judges("practical", tid)
            s.practical_next()
        self.assertTrue(s.payload["practical"]["complete"])
        s.settle_stage()
        rows = s.payload["settlement"]["rows"]
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0]["award"], "金奖")
        self.assertEqual(rows[1]["award"], "银奖")
        s.reveal_settlement()
        s.push_after_settlement()
        self.assertTrue(s.payload["event"]["finished"])

        s.reset_event()
        self.assertEqual(s.payload["judgeScores"], {})
        self.assertTrue(all(v is None for t in s.payload["teams"] for v in t["scores"].values()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
