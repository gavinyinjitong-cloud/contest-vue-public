from sqlalchemy.orm.attributes import flag_modified

from .models import EventState, JudgeScore

OLD_WEIGHTS = [40, 35, 25]


def migrate_score_scale(db) -> int:
    """把旧版 0–100 三维评分转换为 40/35/25 加权分；只执行一次。"""
    state = db.get(EventState, 1)
    if not state:
        return 0
    p = state.payload or {}
    if p.get("scoreScale") == "weighted":
        return 0
    changed = 0
    scores = p.get("judgeScores") or {}
    for key, dims in list(scores.items()):
        if not isinstance(dims, list) or len(dims) < 3:
            continue
        # 全部落在新维度上限内：视为新口径，保留原值；只有超过上限才按旧 0–100 比例折算
        if all(int(dims[i]) <= OLD_WEIGHTS[i] for i in range(3)):
            continue
        new_dims = [min(OLD_WEIGHTS[i], max(0, int(round(float(dims[i]) * OLD_WEIGHTS[i] / 100)))) for i in range(3)]
        if new_dims != dims:
            scores[key] = new_dims
            changed += 1
            parts = key.split(":")
            if len(parts) == 3:
                row = db.query(JudgeScore).filter(
                    JudgeScore.stage_id == parts[0],
                    JudgeScore.team_id == parts[1],
                    JudgeScore.judge_id == parts[2],
                ).first()
                if row:
                    row.dims = new_dims
    p["judgeScores"] = scores
    p["scoreScale"] = "weighted"
    state.payload = p
    flag_modified(state, "payload")
    db.commit()
    return changed
