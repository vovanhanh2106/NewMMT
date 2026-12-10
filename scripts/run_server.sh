#!/usr/bin/env bash
# Chạy máy chủ + tạo tài khoản demo nếu chưa có. Trong Codespaces: cổng 8000 tự được chuyển tiếp (tab PORTS).
#   bash scripts/run_server.sh            -> chạy HTTP cổng 8000 phía sau proxy HTTPS của Codespaces (cookie Secure hoạt động)
#   OGK_LOCAL=1 bash scripts/run_server.sh -> chạy thử cục bộ không HTTPS (đặt OGK_DEV=1)
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || bash scripts/setup.sh
. .venv/bin/activate
[ "${OGK_LOCAL:-0}" = "1" ] && export OGK_DEV=1
python server/seed.py
echo "-----------------------------------------------------------"
echo "Máy chủ chạy tại cổng 8000. Mở tab PORTS -> bấm biểu tượng quả địa cầu ở cổng 8000."
echo "-----------------------------------------------------------"
# --proxy-headers: để nhật ký kiểm toán ghi IP thật của người dùng thay vì IP của proxy Codespaces
exec uvicorn ogk_server.main:app --app-dir server --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'
