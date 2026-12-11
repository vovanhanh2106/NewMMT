#!/usr/bin/env bash
# Máy chủ HTTPS tự ký cho mạng nhà/lab (thay cho Codespaces). Máy trẻ GHIM chứng chỉ nên không cần CA.
#   bash scripts/run_server_lan.sh 192.168.1.25     (IP LAN của máy chạy máy chủ)
set -euo pipefail
cd "$(dirname "$0")/.."
HOST="${1:?Thiếu địa chỉ IP/tên máy, ví dụ 192.168.1.25}"
[ -d .venv ] || bash scripts/setup.sh
. .venv/bin/activate
python server/gen_cert.py "$HOST"
export OGK_PIN="$(cat server/data/server.pin)" OGK_PUBLIC_URL="https://$HOST:8443"
python server/seed.py
echo "Dashboard: $OGK_PUBLIC_URL   (trình duyệt cảnh báo chứng chỉ tự ký: chọn tiếp tục)"
exec uvicorn ogk_server.main:app --app-dir server --host 0.0.0.0 --port 8443 --ssl-keyfile server/data/server.key --ssl-certfile server/data/server.crt
