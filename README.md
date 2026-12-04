# 设备技能 AI 挑战赛系统

面向现场竞赛的 B/S 多端实时协同系统：主控端、选手端、裁判端、现场大屏端统一由服务端状态驱动。

> 这是公开代码镜像，仅用于代码交流与学习。仓库中**不包含**生产数据库、审核题库、服务器地址、部署密钥或生产配置。

## 功能

- 赛事准备：队伍、裁判、环节、题库、赛程配置
- 比赛流程：必答 → 抢答 → 案例研判 → 中场 → 实践检验 → 抢答竞速 → 实操组装
- 主控端：推题、叫号、计时、结算、推送下一环节
- 选手端：必答提交、抢答、盲盒抽取、口头作答确认、实操计时
- 裁判端：案例/实践/实操三维评分，结算前可修改
- 现场大屏：免登录只读展示，实时跟随比赛状态
- 服务端权威状态 + WebSocket 广播，抢答结果数据库唯一约束裁决

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3 + Vite + Pinia + Vue Router |
| 后端 | FastAPI + SQLAlchemy + SQLite WAL + PyJWT |
| 实时 | WebSocket 全量快照 |
| 部署 | Nginx + systemd，单 worker |

## 目录

```text
src/                 Vue 前端源码
backend/app/         FastAPI 应用
backend/test_flow.py 后端全流程测试
deploy/              Nginx/systemd/发布脚本参考
docs/                开发、架构、测试、部署文档
scripts/             单文件原型构建脚本
```

## 本地启动

### 后端

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 18083 --workers 1
```

首次启动会自动建表并播种本地演示数据。

### 前端

```bash
npm install
npm run dev
```

默认本地 mock 模式，不连接后端。需要联调 API 时：

```bash
VITE_DATA_MODE=api npm run dev -- --port 5174
```

### 测试与构建

```bash
cd backend && .venv/bin/python test_flow.py
cd .. && VITE_DATA_MODE=api npm run build
```

## 演示账号

本地演示账号由 `backend/app/seed.py` 和 `src/data/accounts.js` 生成，仅用于本地 mock/彩排。生产环境必须通过环境变量或初始化脚本修改密码。

## 文档

- [文档索引](docs/README.md)
- [开发指南](docs/开发指南.md)
- [架构与 API](docs/架构与API.md)
- [测试与验收](docs/测试与验收.md)
- [部署参考](docs/部署运维.md)

## 数据说明

公开仓库不包含审核题库 JSON、比赛数据库、现场截图和线上部署信息。需要接入题库时，将内部题库 JSON 放到 `backend/` 后运行导入脚本；导入脚本会重置比赛状态，使用前请备份数据库。

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。
