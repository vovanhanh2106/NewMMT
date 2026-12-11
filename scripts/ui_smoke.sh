#!/usr/bin/env bash
# Kiểm thử giao diện nhanh bằng jsdom: dựng máy chủ tạm (cổng 18080), chạy tests/ui/ui_smoke.js, rồi dọn.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || bash scripts/setup.sh
. .venv/bin/activate
W="$(mktemp -d)"; export OGK_DATA_DIR="$W/data" OGK_DEV=1
python server/seed.py >/dev/null
uvicorn ogk_server.main:app --app-dir server --port 18080 >"$W/server.log" 2>&1 &
PID=$!; trap 'kill $PID 2>/dev/null || true; rm -rf "$W"' EXIT
(cd "$W" && npm init -y >/dev/null 2>&1 && npm install jsdom >/dev/null 2>&1)
sleep 3
cp tests/ui/ui_smoke.js "$W/ui.js"
(cd "$W" && BASE=http://127.0.0.1:18080 node ui.js)
