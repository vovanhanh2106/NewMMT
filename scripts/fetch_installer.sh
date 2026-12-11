#!/usr/bin/env bash
# Lấy OGKSetup-win64.zip (do GitHub Actions dựng) về installer/dist/ để dashboard cho phụ huynh tải.
# Thử lần lượt: (1) gh + bản phát hành  (2) gh + artifact lần chạy gần nhất  (3) curl + bản phát hành (kho công khai hoặc có GITHUB_TOKEN)  (4) hướng dẫn tải tay.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p installer/dist
DEST=installer/dist/OGKSetup-win64.zip; ERR=/tmp/ogk_fetch.err
ok() { [ -s "$DEST" ] && unzip -tq "$DEST" >/dev/null 2>&1; }
done_msg() { ls -lh "$DEST"; echo "Xong ($1). Không cần khởi động lại máy chủ; trang Thiết bị sẽ báo 'Bản .exe, không cần cài Python'."; exit 0; }

if command -v gh >/dev/null 2>&1; then
  gh release download installer-latest -p OGKSetup-win64.zip -D installer/dist --clobber 2>"$ERR" && ok && done_msg "gh release"
  echo "gh release: $(head -c 200 "$ERR")"
  RUN="$(gh run list --workflow build-installer.yml --status success --limit 1 --json databaseId -q '.[0].databaseId' 2>"$ERR")"
  if [ -n "${RUN:-}" ]; then
    rm -rf /tmp/ogk_art; gh run download "$RUN" -n OGKSetup-win64 -D /tmp/ogk_art 2>"$ERR" && cp /tmp/ogk_art/OGKSetup-win64.zip "$DEST" && ok && done_msg "gh artifact $RUN"
    echo "gh artifact: $(head -c 200 "$ERR")"
  fi
else
  echo "Chưa có công cụ gh (cài bằng: sudo apt-get update && sudo apt-get install -y gh, hoặc Rebuild Container)."
fi

# curl: địa chỉ kho lấy từ git remote
REPO="$(git config --get remote.origin.url 2>/dev/null | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')"
if [ -n "$REPO" ]; then
  URL="https://github.com/$REPO/releases/download/installer-latest/OGKSetup-win64.zip"
  AUTH=(); [ -n "${GITHUB_TOKEN:-}" ] && AUTH=(-H "Authorization: Bearer $GITHUB_TOKEN")
  echo "Thử curl: $URL"
  curl -fsSL "${AUTH[@]}" -o "$DEST" "$URL" 2>"$ERR" && ok && done_msg "curl"
  echo "curl: $(head -c 200 "$ERR") (kho riêng tư cần gh hoặc tải tay)"
fi
rm -f "$DEST"
cat <<MSG
KHÔNG tự tải được. Tải tay (1 phút):
  1. GitHub -> tab Actions -> mở lần chạy 'build-installer' mới nhất đã xanh -> kéo xuống mục Artifacts -> tải 'OGKSetup-win64'.
  2. Giải nén ra file OGKSetup-win64.zip.
  3. Kéo file đó vào thư mục installer/dist/ trong khung Explorer của Codespaces.
MSG
exit 1
