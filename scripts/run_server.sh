#!/usr/bin/env bash
# Chạy máy chủ + dashboard, tạo tài khoản demo (phụ huynh + trẻ) nếu chưa có, và IN RA ĐƯỜNG LINK để mở trên điện thoại.
#   bash scripts/run_server.sh              Codespaces: cổng 8000 chuyển tiếp qua HTTPS của GitHub (cookie Secure hoạt động)
#   OGK_LOCAL=1 bash scripts/run_server.sh  thử cục bộ không HTTPS (OGK_DEV=1)
#   OGK_ALLOW_REGISTRATION=1 bash ...       cho phép tạo thêm tài khoản phụ huynh (mặc định TẮT khi chạy trong Codespaces)
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || bash scripts/setup.sh
. .venv/bin/activate
[ "${OGK_LOCAL:-0}" = "1" ] && export OGK_DEV=1
python server/seed.py                      # seed cần đăng ký tài khoản => chạy TRƯỚC khi tắt đăng ký

TPID=""
if [ "${OGK_TUNNEL:-0}" = "1" ] && [ -z "${CODESPACE_NAME:-}" ]; then
  # Link HTTPS công khai qua Cloudflare (miễn phí, không cần tài khoản). Link ĐỔI mỗi lần chạy.
  CF="$(command -v cloudflared || true)"
  if [ -z "$CF" ]; then
    mkdir -p tools/bin; CF=tools/bin/cloudflared
    if [ ! -x "$CF" ]; then case "$(uname -m)" in aarch64|arm64) A=arm64;; *) A=amd64;; esac
      curl -fsSL -o "$CF" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$A" && chmod +x "$CF" || { echo "Không tải được cloudflared"; exit 1; }; fi
  fi
  # HTTP/2 (TCP 443) thay vì QUIC (UDP 7844, hay bị chặn) + IPv4; chỉ coi là xong khi có "Registered tunnel connection"
  "$CF" tunnel --no-autoupdate --protocol http2 --edge-ip-version 4 --url http://127.0.0.1:8000 > /tmp/ogk-tunnel.log 2>&1 & TPID=$!
  URL=""; for i in $(seq 1 60); do URL="$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' /tmp/ogk-tunnel.log 2>/dev/null | head -1 || true)"; if [ -n "$URL" ] && grep -q 'Registered tunnel connection' /tmp/ogk-tunnel.log 2>/dev/null; then break; fi; sleep 1; done
  [ -n "$URL" ] || { echo "Không lấy được link Cloudflare (xem /tmp/ogk-tunnel.log)"; kill $TPID 2>/dev/null; exit 1; }
  VIS="Link CÔNG KHAI qua Cloudflare (ai có link cũng mở được trang đăng nhập – hãy đổi mật khẩu demo). Link đổi mỗi lần chạy: tải lại bộ cài."
  export OGK_ALLOW_REGISTRATION="${OGK_ALLOW_REGISTRATION:-0}" OGK_PUBLIC_URL="$URL"; unset OGK_DEV
elif [ -n "${CODESPACE_NAME:-}" ] && [ "${OGK_LOCAL:-0}" != "1" ]; then
  URL="https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  # Điện thoại/máy trẻ không đăng nhập GitHub => cần cổng ở chế độ Public. Thử tự đặt; nếu token không đủ quyền thì hướng dẫn đặt tay.
  if gh codespace ports visibility 8000:public -c "$CODESPACE_NAME" >/dev/null 2>&1; then VIS="Cổng 8000 đã ở chế độ PUBLIC."
  else VIS="CHƯA public: tab PORTS → chuột phải cổng 8000 → Port Visibility → Public (nếu không điện thoại sẽ đòi đăng nhập GitHub)."; fi
  export OGK_ALLOW_REGISTRATION="${OGK_ALLOW_REGISTRATION:-0}"       # cổng public: không cho người lạ tự tạo tài khoản
  export OGK_PUBLIC_URL="$URL"                                       # địa chỉ nhúng vào bộ cài cho máy của trẻ
else
  IP="$(hostname -I 2>/dev/null | awk '{print $1}')"; URL="http://${IP:-127.0.0.1}:8000"; VIS="(chạy cục bộ, không có HTTPS)"
fi
[ -f installer/dist/OGKSetup-win64.zip ] && EXE="CÓ (bản .exe)" || EXE="CHƯA có .exe -> bash scripts/luu_bo_cai_vao_repo.sh (xem README mục 7)"
echo "==========================================================="
echo " LINK DASHBOARD (mở bằng điện thoại / máy khác):"
echo "   $URL"
echo " $VIS"
echo " Bộ cài .exe cho máy trẻ: $EXE"
echo "==========================================================="
# --proxy-headers: nhật ký kiểm toán ghi IP thật của người dùng thay vì IP của proxy Codespaces
if [ -n "$TPID" ]; then trap 'kill $TPID 2>/dev/null' EXIT; fi
uvicorn ogk_server.main:app --app-dir server --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'
