"""Tháo agent khỏi máy trẻ khi hồ sơ bị phụ huynh xóa: xóa luật đã lưu, bí mật, cấu hình ghép đôi; trả DNS/firewall/chính sách trình duyệt;
gỡ khởi động cùng máy. Ghi tệp 'released' để Tray biết mà báo cho con và tự thoát."""
from __future__ import annotations
import json, logging, os, time
from . import config as C, netenforce as N

log = logging.getLogger("ogk.release")
RESTORE_NETWORK = os.name == "nt"          # các lệnh mạng chỉ có trên Windows


def release_machine(store) -> list[str]:
    """Trả về danh sách bước không làm được (rỗng = thành công hoàn toàn). Không bao giờ ném lỗi."""
    problems: list[str] = []
    try: store.wipe_all()
    except Exception as e: problems.append(f"xóa kho cục bộ: {e}")
    try: (C.home() / "secrets.bin").unlink()
    except FileNotFoundError: pass
    except OSError as e: problems.append(f"xóa bí mật: {e}")
    try:
        cfg = C.load_config(); cfg.update(server_url="", pin_sha256="", device_id=0, child_id=0); C.save_config(cfg)
    except Exception as e: problems.append(f"đặt lại cấu hình: {e}")
    if RESTORE_NETWORK:
        for fn in (N.restore_dns, N.remove_dns_firewall, N.remove_browser_doh_policies, N.remove_autostart):
            try: fn()
            except Exception as e:
                problems.append(f"{fn.__name__}: {e}"); log.warning("release: %s lỗi: %s", fn.__name__, e)
    try: (C.home() / "released").write_text(json.dumps({"ts": int(time.time())}), encoding="utf-8")
    except OSError as e: problems.append(f"ghi dấu: {e}")
    return problems
