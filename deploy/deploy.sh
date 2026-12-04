#!/usr/bin/env bash
# 彩排版：前端 + FastAPI/SQLite，一起发布到 18082/18083。
# 不覆盖 /opt/mvp，也不动 8000/18081。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="${HOST:-root@<SERVER_IP>}"
KEY="${KEY:-$HOME/.ssh/draw_deploy}"
REMOTE="/opt/contest-vue"
RELEASE="$(date +%Y%m%d-%H%M%S)"
TARBALL="/tmp/contest-vue-$RELEASE.tgz"

cd "$ROOT"
VITE_DATA_MODE=api npm run build

COPYFILE_DISABLE=1 tar --no-xattrs \
  --exclude='backend/.venv' \
  --exclude='backend/data' \
  --exclude='backend/__pycache__' \
  --exclude='backend/**/__pycache__' \
  -czf "$TARBALL" dist backend

ssh -i "$KEY" -o BatchMode=yes "$HOST" "mkdir -p $REMOTE/releases/$RELEASE $REMOTE/data $REMOTE/backups $REMOTE/config /etc/contest-vue"
scp -i "$KEY" -o BatchMode=yes "$TARBALL" "$HOST:/tmp/contest-vue-$RELEASE.tgz"
scp -i "$KEY" -o BatchMode=yes "$ROOT/deploy/nginx.conf" "$HOST:$REMOTE/config/nginx.conf"
scp -i "$KEY" -o BatchMode=yes "$ROOT/deploy/contest-vue-api.service" "$HOST:/etc/systemd/system/contest-vue-api.service"

ssh -i "$KEY" -o BatchMode=yes "$HOST" "bash -s -- '$RELEASE' '$REMOTE'" <<'REMOTE_SCRIPT'
set -euo pipefail
RELEASE="$1"
REMOTE="$2"
if ! command -v nginx >/dev/null 2>&1; then
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y nginx
fi
mkdir -p $REMOTE/releases/$RELEASE $REMOTE/data $REMOTE/backups $REMOTE/config /etc/contest-vue
if [ -f $REMOTE/data/contest.db ]; then
  cp $REMOTE/data/contest.db $REMOTE/backups/contest-$(date +%Y%m%d-%H%M%S).db || true
fi
tar xzf /tmp/contest-vue-$RELEASE.tgz -C $REMOTE/releases/$RELEASE
ln -sfn $REMOTE/releases/$RELEASE $REMOTE/current

if [ ! -x $REMOTE/venv/bin/uvicorn ]; then
  if ! python3 -m venv $REMOTE/venv; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv python3-pip
    python3 -m venv $REMOTE/venv
  fi
fi
$REMOTE/venv/bin/pip install -q -r $REMOTE/current/backend/requirements.txt

if [ ! -f /etc/contest-vue/env ]; then
  printf 'CONTEST_JWT_SECRET=%s\nCONTEST_ALLOW_DEMO=1\n' "$(openssl rand -hex 32)" > /etc/contest-vue/env
  chmod 600 /etc/contest-vue/env
fi

install -m 644 $REMOTE/config/nginx.conf /etc/nginx/sites-available/contest-vue
ln -sfn /etc/nginx/sites-available/contest-vue /etc/nginx/sites-enabled/contest-vue
systemctl daemon-reload
systemctl enable contest-vue-api >/dev/null
systemctl restart contest-vue-api
nginx -t
systemctl enable --now nginx >/dev/null
systemctl reload nginx
echo "deployed $RELEASE"
curl -s -o /dev/null -w 'frontend %{http_code}\n' http://127.0.0.1:18082/
API_CODE=000
for i in $(seq 1 20); do
  API_CODE=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:18082/api/health || true)
  [ "$API_CODE" = "200" ] && break
  sleep 1
done
echo "api ${API_CODE}"
curl -s -o /dev/null -w 'deep-link %{http_code}\n' http://127.0.0.1:18082/admin/control
rm -f /tmp/contest-vue-$RELEASE.tgz
REMOTE_SCRIPT

rm -f "$TARBALL"
echo "URL: http://<SERVER_IP>:18082"
