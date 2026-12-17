#!/usr/bin/env bash
# Dành cho NGƯỜI DỰNG BỘ CÀI (làm khi đổi mã agent): tải OGKSetup-win64.zip mới nhất từ GitHub Actions rồi đưa vào repo để ai clone cũng dùng được ngay.
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/fetch_installer.sh
[ -f installer/dist/OGKSetup-win64.zip ] || { echo "Chưa có installer/dist/OGKSetup-win64.zip"; exit 1; }
git add installer/dist/OGKSetup-win64.zip
git commit -m "Cập nhật bộ cài OGKSetup-win64.zip"
git push
echo "XONG: bộ cài đã nằm trong repo."
