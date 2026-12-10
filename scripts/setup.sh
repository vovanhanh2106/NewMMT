#!/usr/bin/env bash
# Cài môi trường (Codespaces/Linux/macOS). Chạy từ bất kỳ đâu: bash scripts/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "OK. Kích hoạt môi trường:  source .venv/bin/activate"
echo "Tiếp theo:  bash scripts/run_server.sh   (và mở tab terminal mới)"
