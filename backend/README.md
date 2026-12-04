# Contest Vue 后端

FastAPI + SQLite WAL，单 worker。前端通过 `/api` 和 `/ws` 访问。

## 本地启动

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 18083 --workers 1
```

首次启动自动建表并写入本地演示数据。

## 环境变量

见 `.env.example`。生产环境必须修改 `CONTEST_JWT_SECRET`，不要使用默认值。

## 数据

- 默认数据库：`backend/data/contest.db`
- 演示数据：`seed_data.json`
- 审核题库 JSON 不随公开仓库提供，需要从内部获取后导入

## 测试

```bash
.venv/bin/python test_flow.py
```
