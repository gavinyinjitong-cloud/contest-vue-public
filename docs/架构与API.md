# 架构与 API

## 1. 总体架构

```text
选手平板 / 裁判平板 / 主控 / 大屏
            │ HTTP / WebSocket
            ▼
        Nginx :18082
        ├── /          → dist/ 静态 SPA
        ├── /api       → FastAPI 127.0.0.1:18083
        └── /ws        → WebSocket
                        │
                        ▼
              FastAPI 单 worker
                        │
                        ▼
              SQLite WAL（/opt/contest-vue/data/contest.db）
```

- 前端：Vue 3 + Vite + Pinia + Vue Router；手写设计系统。
- 后端：FastAPI + SQLAlchemy + PyJWT。
- 实时：WebSocket 服务端推送全量状态快照。
- 数据库：SQLite WAL；正式多 worker/多场地需换 PostgreSQL + Redis 广播。
- 写操作走 HTTP；WebSocket 只做服务端推送，不接收客户端业务请求。

## 2. 角色与路由

| 路由 | 角色 | 页面 |
|---|---|---|
| `/login` | 全部 | 登录 |
| `/admin/setup` | host | 赛事准备 |
| `/admin/control` | host | 赛事总控 |
| `/judge` | judge | 裁判端 |
| `/player/tasks` | team | 我的任务 |
| `/screen` | 公开 | 现场大屏 |
| `/403` | 已登录 | 越权提示 |

JWT 放在 `Authorization: Bearer <token>`；前端 token 存 `sessionStorage`，每个标签页独立。大屏免登录只读。

## 3. 状态机

`event_state` 单行保存：

- `version`：每次写操作 +1。
- `payload`：完整业务快照。
- `phase`：`idle / live / judging / settled / transition / finished`。

流程：

```text
idle
 └─开始比赛→ live（必答）
   → live（抢答）→ settled（抢答结算）→ transition → live（案例）
   → settled（案例）→ transition → live（中场）
   → live（实践）→ settled（实践）→ transition（巅峰过渡）
   → live（抢答竞速）→ live（实操）→ settled（决赛）
   → transition → finished（最终成绩）
```

关键约束：

- 所有截止时间保存为服务端绝对毫秒时间。
- 结算展示 8 秒后只进入 `transition`，必须由主控 `POST /settlement/push` 才进入下一环节。
- 抢答唯一赢家由数据库唯一约束保证。
- 前端不按客户端时间排序抢答。

## 4. 赛制与题池

| 环节 | 在赛队伍 | active 题池 | 计分 |
|---|---:|---|---|
| 必答 | 8 | `must` 12 题 | 每题 5 分，系统判分 |
| 第一轮抢答 | 8 | `rush1` 10 题（正式 5） | 答对 +20 / 答错 -10 |
| 案例研判 | 5 | `case` 8 题 | 5 裁判三维评分，AI 辅助 0.9 |
| 中场 | 5 | — | 无 |
| 实践检验 | 3 | `practice` 3 题 | 5 裁判三维评分，AI 辅助 0.9 |
| 抢答竞速 | 2 | `rush2` 10 题（正式 5） | 答对 +10 / 答错 -5 |
| 实操组装 | 2 | `practical` 1 题 | 5 裁判三维评分 |

前几轮总分 = 必答 + 第一轮抢答 + 案例 + 实践；决赛总分 = 抢答竞速 + 实操。淘汰/晋级见需求规格书第 5 章。

## 5. HTTP API

所有写接口返回 `state.snapshot`（含 `serverNow`、`questions`）。业务错误用 409 + `detail`。

### 5.1 认证 / 公共

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/login` | `{username,password}` → `{token,user}` |
| GET | `/api/auth/me` | 当前用户 |
| GET | `/api/state` | 登录后完整状态 |
| GET | `/api/screen` | 大屏公开状态 |
| GET | `/api/health` | `{"ok":true}` |

### 5.2 主控

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/host/start` | 开始比赛，进入必答 |
| POST | `/api/host/advance` | 非结算节点推进 |
| POST | `/api/host/stage/enter` | `{index}` 时间线跳转 |
| POST | `/api/host/timer/pause` / `resume` / `reset` | 环节计时 |
| POST | `/api/host/must/simulate` | 模拟未提交必答队伍 |
| POST | `/api/host/rush/push` | 推抢答题 |
| POST | `/api/host/rush/open-now` | 跳过流式（测试/演示） |
| POST | `/api/host/rush/reveal` | 公布答案 |
| POST | `/api/host/rush/confirm` | `{result:"correct"\|"wrong"}` |
| POST | `/api/host/rush/skip` | 无人抢答跳过 |
| POST | `/api/host/{kind}/call` | 案例/实践叫号，`{teamId}` |
| POST | `/api/host/{kind}/next` | 完成本队 |
| POST | `/api/host/{kind}/force-submit` | 结束当前队作答 |
| POST | `/api/host/{kind}/simulate` | 一键模拟剩余队伍（案例/实践） |
| POST | `/api/host/{kind}/simulate-judges` | 模拟 5 裁判 |
| POST | `/api/host/practical/push` | 实操推送上场 |
| POST | `/api/host/practical/next` | 完成本队 |
| POST | `/api/host/practical/simulate` | 一键模拟剩余实操队伍 |
| POST | `/api/host/settle` | 结算当前 checkpoint |
| POST | `/api/host/settlement/reveal` | 提前进入过渡 |
| POST | `/api/host/settlement/push` | 推送下一环节/最终成绩 |
| POST | `/api/host/midgame/import` | 导入中场分析 |
| POST | `/api/host/reset` | 重制比赛 |
| POST | `/api/host/awards` | 旧综合奖项接口；当前 UI 不使用，保留兼容 |

### 5.3 选手

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/team/must/submit` | `{answers:{qid:option}}` |
| POST | `/api/team/rush/buzz` | `{requestId}` 原子抢答 |
| POST | `/api/team/{case\|practice}/draw` | `{boxNo}` 抽盲盒 |
| POST | `/api/team/{kind}/start` | 开始作答 |
| POST | `/api/team/{kind}/confirm` | 确认口头作答 |
| POST | `/api/team/{kind}/assist` | 使用 AI 辅助 |
| POST | `/api/team/practical/start` | 实操开始 |
| POST | `/api/team/practical/confirm` | 实操确认 |

### 5.4 裁判

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/judge/score` | `{stageId,teamId,dims:[d1,d2,d3]}`；只能评当前队伍 |

### 5.5 赛前配置

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/setup` | 队伍、裁判、环节、题库、赛程、锁定状态 |
| PUT | `/api/setup/teams/{id}` | 修改参赛人 |
| PUT | `/api/setup/judges/{id}` | 修改裁判姓名 |
| PUT | `/api/setup/stages/{id}` | 修改时长/题量 |
| POST | `/api/setup/roster-lock` | 锁定/解锁名单 |
| POST/PUT/DELETE | `/api/setup/questions...` | 题目增删改 |
| POST | `/api/setup/questions/lock` | 锁定/解锁题目 |
| GET | `/api/setup/questions/export` | 导出题库 JSON |
| POST | `/api/setup/questions/import` | 导入题库 JSON |
| PUT | `/api/setup/schedule` | 保存赛程分配 |

## 6. WebSocket

- 连接：`/ws?token=<JWT>`；大屏可无 token。
- 首帧：`{type:"state.snapshot",version,payload}`。
- 服务端在写操作、tick 状态变化时广播全量快照。
- 客户端按 `version` 丢弃旧快照；断线指数退避重连。
- 服务端每 30 秒发 `ping`。

## 7. 数据库表

| 表 | 关键字段 / 约束 |
|---|---|
| `users` | username 唯一、password_hash、role、team_id、judge_no |
| `teams` | id、no、name、unit、captain、members |
| `stages` | id、seq、kind、duration、question_count、checkpoint、eliminate |
| `questions` | id、pool、type、title、text、options、answer、ai_answer、answer_points、box_no、category |
| `event_state` | 单行 id=1、version、payload JSON |
| `buzz_winners` | 唯一 `(stage_id,question_seq)`；抢答赢家 |
| `draws` | 唯一 `(stage_id,team_id)`、`(stage_id,question_id)`；盲盒 |
| `judge_scores` | 唯一 `(stage_id,team_id,judge_id)`；三维数组 |
| `audit_log` | actor/action/payload/created_at |

`event_state.payload` 保存：event、teams、judges、stages、stageIndex、deadlines、must、rush、case、practice、practical、judgeScores、settlement、finalRows、midgame、setupSchedule 等。

## 8. 幂等与错误

- 必答：每队只能提交一次。
- 抢答：`buzz_winners` 唯一约束；重复请求 409。
- 抽盲盒：`draws` 双重唯一约束。
- 裁判评分：唯一行，重复提交更新当前裁判分数。
- 结算/推送：状态校验，重复点击不重复生成。
- 401 未登录/过期；403 角色不符；409 业务状态不满足；404 资源不存在。

## 9. 前端数据模式

| 模式 | 入口 | 状态来源 |
|---|---|---|
| API | `VITE_DATA_MODE=api` | `/api/state` + `/ws` |
| mock | 默认 | `src/stores/competition.js` + localStorage |

API 模式下 `serverAdapter.js` 覆写 store actions，`serverSync.js` 负责 bootstrap/WS；页面代码基本不变。

## 10. 已知实现差异

- 三维评分已按 40/35/25 计分：每位裁判个人得分 = 三维之和，5 名裁判取平均；AI 辅助后案例/实践 ×0.9。
- 题库导入/导出仅 JSON；Excel/Markdown 未实现。
- 当前 SQLite + 单 worker；多 worker 需 PostgreSQL/Redis。
- 综合奖项名单接口保留但 UI 已移除。
