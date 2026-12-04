#!/usr/bin/env bash
# 部署后自检：服务器本机 / 公网 / 深链接 / 静态资源
set -euo pipefail

HOST="${HOST:-<SERVER_IP>}"
PORT="${PORT:-18082}"
KEY="${KEY:-$HOME/.ssh/draw_deploy}"
SSH_USER="${SSH_USER:-root}"

echo "== 服务器本机（nginx）"
ssh -i "$KEY" -o BatchMode=yes "${SSH_USER}@${HOST}" \
  "for p in /login / /admin/control /screen /api/health; do curl -s -o /dev/null -w \"local \$p %{http_code}\\n\" http://127.0.0.1:${PORT}\$p; done"

echo "== 公网"
for p in /login / /admin/control /screen /api/health; do
  code=$(curl -m 10 -sS -o /dev/null -w '%{http_code}' "http://${HOST}:${PORT}${p}" || true)
  echo "public $p ${code:-000}"
done

echo "== 现有服务"
curl -m 8 -sS -o /dev/null -w 'mvp 8000 %{http_code}\n' "http://${HOST}:8000/" || true
curl -m 8 -sS -o /dev/null -w 'draw 18081 %{http_code}\n' "http://${HOST}:18081/" || true
