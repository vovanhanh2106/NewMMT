#!/usr/bin/env bash
# Chạy toàn bộ kiểm thử và lưu kết quả làm minh chứng nộp bài: docs/evidence/ket_qua_test.txt
set -uo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || bash scripts/setup.sh      # tự cài môi trường nếu chưa có
. .venv/bin/activate
mkdir -p docs/evidence
{ echo "Chạy lúc: $(date '+%F %T')  |  $(python --version)  |  $(uname -sr)"; python -m pytest tests -v -s 2>&1; } | tee docs/evidence/ket_qua_test.txt
exit "${PIPESTATUS[1]}"
