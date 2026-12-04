"""把官方/审核题库导入系统，并生成 43 题彩排卷 + 1 道实操题。

- 题库 JSON 不随公开仓库提供，请用 --bank 指定内部题库文件。
- 活跃题：必答 12、抢答一 10、抢答二 10、案例 8、实践 3。
- 实操保留当前 practical1 样题（题库文档不含实操题）。
- 导入后重置比赛状态和赛程选题；不删除队伍、用户。

用法：
  cd backend
  CONTEST_DATA_DIR=/path/to/data .venv/bin/python import_official_bank.py --dry-run
  CONTEST_DATA_DIR=/path/to/data .venv/bin/python import_official_bank.py --bank /path/to/bank.json
"""
import argparse
import json
from pathlib import Path

from sqlalchemy import delete

from app.config import BASE_DIR
from app.db import Base, SessionLocal, engine
from app.models import BuzzWinner, Draw, EventState, JudgeScore, Question
from app.seed import load_seed, seed_database
from app.service import CompetitionService

BANK_FILE = BASE_DIR / "official_bank.json"
MANIFEST_FILE = BASE_DIR / "official_bank_manifest.json"

COURSE_ORDER = [f"{i:02d}" for i in range(1, 12)]


def choose_active(data: dict) -> dict[str, list[dict]]:
    questions = data["questions"]
    preset = data.get("activePreset")
    if preset:
        by_id = {q["id"]: q for q in questions}
        selected = {}
        for pool in ("must", "rush1", "rush2", "case", "practice"):
            rows = []
            for qid in preset.get(pool, []):
                q = by_id.get(qid)
                if not q:
                    raise SystemExit(f"activePreset 中的题目不存在：{qid}")
                rows.append(q)
            selected[pool] = rows
        expected = {"must": 12, "rush1": 10, "rush2": 10, "case": 8, "practice": 3}
        for pool, n in expected.items():
            if len(selected[pool]) != n:
                raise SystemExit(f"{pool} 需要 {n} 题，activePreset 提供 {len(selected[pool])} 题")
        seen = [q["id"] for rows in selected.values() for q in rows]
        if len(seen) != len(set(seen)) != 43:
            raise SystemExit("activePreset 有重复题目")
        return selected
    by_course_type: dict[tuple[str, str], list[dict]] = {}
    for q in questions:
        by_course_type.setdefault((q["courseNo"], q["type"]), []).append(q)
    for rows in by_course_type.values():
        rows.sort(key=lambda q: q["no"])

    selected: dict[str, list[dict]] = {k: [] for k in ("must", "rush1", "rush2", "case", "practice")}

    def pick(course: str, qtype: str, index: int) -> dict:
        rows = by_course_type.get((course, qtype), [])
        if index >= len(rows):
            raise SystemExit(f"课程 {course} {qtype} 题量不足（需要第 {index + 1} 题）")
        return rows[index]

    # 必答 12：课程 01-06 选择题 + 07-11 判断题 + 01 额外一题
    for course in COURSE_ORDER[:6]:
        selected["must"].append(pick(course, "choice", 0))
    for course in COURSE_ORDER[6:]:
        selected["must"].append(pick(course, "judge", 0))
    selected["must"].append(pick("01", "choice", 1))

    # 抢答一 10：01-05 选择题 + 06-10 判断题
    for course in COURSE_ORDER[:5]:
        selected["rush1"].append(pick(course, "choice", 2))
    for course in COURSE_ORDER[5:10]:
        selected["rush1"].append(pick(course, "judge", 1))

    # 抢答二 10：02-06 选择题 + 07-11 判断题
    for course in COURSE_ORDER[1:6]:
        selected["rush2"].append(pick(course, "choice", 3))
    for course in COURSE_ORDER[6:11]:
        selected["rush2"].append(pick(course, "judge", 2))

    # 案例 8：01-08 的案例研判简答
    for course in COURSE_ORDER[:8]:
        row = next((q for q in questions if q["courseNo"] == course and q["type"] == "short"
                    and q.get("category") == "案例研判"), None)
        if not row:
            raise SystemExit(f"课程 {course} 缺少案例研判简答题")
        selected["case"].append(row)

    # 实践 3：09-11 的实践检验简答
    for course in COURSE_ORDER[8:]:
        row = next((q for q in questions if q["courseNo"] == course and q["type"] == "short"
                    and q.get("category") == "实践检验"), None)
        if not row:
            raise SystemExit(f"课程 {course} 缺少实践检验简答题")
        selected["practice"].append(row)

    assert len(selected["must"]) == 12
    assert len(selected["rush1"]) == 10
    assert len(selected["rush2"]) == 10
    assert len(selected["case"]) == 8
    assert len(selected["practice"]) == 3
    seen = [q["id"] for rows in selected.values() for q in rows]
    assert len(seen) == len(set(seen)) == 43
    return selected


def label_for(pool: str, q: dict) -> str:
    if q["type"] == "choice":
        return "选择题"
    if q["type"] == "judge":
        return "判断题"
    if pool == "case":
        return "案例题"
    if pool == "practice":
        return "实践题"
    return "简答题"


def question_kwargs(q: dict, pool: str, box_no: int | None) -> dict:
    points = q.get("answerPoints") or []
    hint = ""
    if q["type"] == "short" and points:
        hint = "按评分要点组织答案：" + "、".join(points)
    return {
        "id": q["id"], "pool": pool, "type": q["type"], "type_label": label_for(pool, q),
        "title": q["title"], "text": q.get("text", ""),
        "options": q.get("options") or {}, "answer": q.get("answer", ""),
        "explain": q.get("explain", "") or (
            "评分要点：" + "；".join(q.get("scoringPoints") or []) if q.get("scoringPoints") else ""
        ),
        "ai_answer": q.get("aiAnswer", ""), "answer_points": points,
        "assist_hint": hint, "category": q.get("course", ""), "box_no": box_no,
        "locked": True, "reviewed": True,
    }


def practical_kwargs(db) -> dict:
    row = db.get(Question, "practical1")
    if row:
        return {
            "id": row.id, "pool": "practical", "type": row.type, "type_label": row.type_label,
            "title": row.title, "text": row.text, "options": row.options or {},
            "answer": row.answer, "explain": row.explain, "ai_answer": row.ai_answer,
            "answer_points": row.answer_points or [], "assist_hint": row.assist_hint,
            "category": row.category, "box_no": 1, "locked": True, "reviewed": True,
        }
    task = load_seed()["practical"]
    return {
        "id": "practical1", "pool": "practical", "type": "practical", "type_label": "实操题",
        "title": task["title"], "text": task.get("text", ""), "options": {},
        "answer": task.get("answer", ""), "explain": task.get("explain", ""),
        "ai_answer": task.get("aiAnswer", ""), "answer_points": task.get("answerPoints") or [],
        "assist_hint": task.get("assistHint", ""), "category": task.get("category", "实操组装"),
        "box_no": 1, "locked": True, "reviewed": True,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--bank", default=str(BANK_FILE), help="题库 JSON 路径")
    args = parser.parse_args()

    data = json.loads(Path(args.bank).read_text())
    selected = choose_active(data)
    active_ids = {q["id"]: pool for pool, rows in selected.items() for q in rows}
    manifest = {
        "source": data.get("source"), "total": data["total"],
        "active": {pool: [{"id": q["id"], "title": q["title"], "course": q["course"]}
                          for q in rows] for pool, rows in selected.items()},
        "activeOfficialCount": len(active_ids), "bankCount": data["total"] - len(active_ids),
    }
    print("active:", {k: len(v) for k, v in selected.items()}, "bank:", manifest["bankCount"])
    if args.dry_run:
        for pool, rows in selected.items():
            print(f"\n[{pool}]")
            for q in rows:
                print(" ", q["id"], q["course"], q["title"][:50])
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        practical = practical_kwargs(db)
        # 清空旧题、抽签和评分记录；保留实战/赛程配置
        db.execute(delete(BuzzWinner))
        db.execute(delete(Draw))
        db.execute(delete(JudgeScore))
        db.execute(delete(Question))
        db.flush()

        box_by_id = {q["id"]: i for pool in selected.values() for i, q in enumerate(pool, 1)}
        for q in data["questions"]:
            pool = active_ids.get(q["id"], "bank")
            db.add(Question(**question_kwargs(q, pool, box_by_id.get(q["id"]))))
        db.add(Question(**practical))
        db.commit()

        service = CompetitionService(db)
        service.reset_event("official-bank-import")
        service.payload["setupSchedule"] = {}
        service.save("official-bank-import.schedule", "official-bank-import")
        MANIFEST_FILE.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        print(f"imported {len(data['questions'])} official + 1 practical; manifest -> {MANIFEST_FILE}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
