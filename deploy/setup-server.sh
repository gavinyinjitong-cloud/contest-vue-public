#!/usr/bin/env bash
# 服务器一次性初始化：安装 nginx、放置站点配置、启动服务。
# 用法（在项目根目录）：
#   scp -i ~/.ssh/draw_deploy deploy/nginx.conf root@<SERVER_IP>:/tmp/contest-vue-nginx.conf
#   ssh -i ~/.ssh/draw_deploy root@<SERVER_IP> 'bash -s' < deploy/setup-server.sh
set -euo pipefail

CONFIG="${CONFIG:-/tmp/contest-vue-nginx.conf}"

if ! command -v nginx >/dev/null 2>&1; then
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y nginx
fi

install -d -m 755 /opt/contest-vue /opt/contest-vue/releases
install -m 644 "$CONFIG" /etc/nginx/sites-available/contest-vue
ln -sfn /etc/nginx/sites-available/contest-vue /etc/nginx/sites-enabled/contest-vue

nginx -t
systemctl enable nginx
systemctl restart nginx
echo "nginx ready: http://127.0.0.1:18082"
