# Contributing

## 范围

- 只修改 `contest-vue` 仓库。
- 不修改 `contest-mvp`、原型源码仓库或线上 8000/18081 服务。
- 不在仓库写密码、token、服务器私钥。

## 分支

- `main`：最新可交付版本。
- 功能分支：`feature/<short-name>`，完成后合并到 `main`。
- 不强制推送历史；发布前跑测试。

## 提交前

```bash
cd backend && .venv/bin/python test_flow.py
VITE_DATA_MODE=api npm run build
```

## 约定

- 页面/业务规则以 `docs/架构与API.md` 和现有代码为准。
- 写操作必须在服务端做角色/状态/幂等校验。
- 截止时间保存服务端绝对时间；前端只显示。
- 选手/大屏不提前展示参考答案；裁判端可看答案。
- 业务规则变更必须同步更新需求规格书和 README/API 文档。

## 提交信息

使用简洁前缀，例如：

```text
feat: ...
fix: ...
docs: ...
test: ...
deploy: ...
```
