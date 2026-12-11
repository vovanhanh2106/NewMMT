#!/usr/bin/env bash
# Tải bản OGKSetup-win64.zip do GitHub Actions dựng (workflow build-installer) về installer/dist/ để dashboard cho phụ huynh tải.
# Cần: đã chạy workflow ít nhất 1 lần (tab Actions -> build-installer -> Run workflow) và gh đã đăng nhập (mặc định có trong Codespaces).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p installer/dist
gh release download installer-latest -p OGKSetup-win64.zip -D installer/dist --clobber
ls -lh installer/dist/OGKSetup-win64.zip
echo "Xong. Không cần khởi động lại máy chủ; trang Thiết bị sẽ báo 'Bản .exe, không cần cài Python'."
echo "Nếu chưa có bản phát hành: Actions -> build-installer -> Run workflow, đợi xanh rồi chạy lại lệnh này."
