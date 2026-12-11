#!/usr/bin/env bash
# Chạy AGENT ở chế độ thử trên Linux/Codespaces (không có Tray/khóa máy/dịch vụ - những phần đó chỉ có trên Windows).
# Dùng để thấy toàn bộ luồng: ghép đôi -> chính sách -> DNS proxy -> lệnh khẩn -> sự kiện về dashboard.
#   bash scripts/agent_dev.sh enroll <MÃ GHÉP> [URL_MÁY_CHỦ]    (mặc định http://127.0.0.1:8000; OGK_DEV=1 trên máy chủ nếu dùng http)
#   bash scripts/agent_dev.sh run                                (giữ terminal này mở)
#   bash scripts/agent_dev.sh dns facebook.com                   (hỏi DNS proxy: NXDOMAIN = bị chặn)
#   bash scripts/agent_dev.sh status                             (trạng thái agent qua API cục bộ)
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || bash scripts/setup.sh      # tự cài môi trường nếu chưa có
. .venv/bin/activate
export OGK_HOME="${OGK_HOME:-$HOME/ogk-test}" PYTHONPATH="$PWD/common:$PWD/agent"
cmd="${1:-}"; shift || true
case "$cmd" in
  enroll)
    code="${1:?Thiếu mã ghép}"; url="${2:-http://127.0.0.1:8000}"
    python -m ogk_agent enroll --server "$url" --code "$code"
    python -m ogk_agent config set dns_port 5353 ;;
  run)    exec python -m ogk_agent run ;;
  dns)    python - "$@" <<'PY'
import sys, socket, random
from ogk_agent import dnspacket as P
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3)
s.sendto(P.build_query(random.randint(1, 65535), sys.argv[1], 1), ("127.0.0.1", 5353))
d, _ = s.recvfrom(4096); rc = d[3] & 15
print(sys.argv[1], "->", {0: "CHO PHÉP (có trả lời)", 3: "BỊ CHẶN (NXDOMAIN)", 2: "SERVFAIL (upstream lỗi)"}.get(rc, rc), [a[0] for a in P.parse_answers(d)[1]])
PY
    ;;
  status) tok=$(cat "$OGK_HOME/public/local_token"); curl -s -H "X-OGK-Token: $tok" http://127.0.0.1:47600/api/status; echo ;;
  *) sed -n 2,9p "$0"; exit 1 ;;
esac
