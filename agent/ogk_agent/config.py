"""Cấu hình & bí mật của agent.
Thư mục dữ liệu: %ProgramData%\\OpenGuardKids  (ACL: chỉ SYSTEM/Administrators được đọc/ghi – trẻ KHÔNG đọc được secrets.bin, agent.db).
Thư mục con `public\\`: chỉ chứa thứ Tray (quyền người dùng) cần đọc: local_token và tray.json (cổng API cục bộ). Nhóm Users chỉ được đọc thư mục này."""
from __future__ import annotations
import base64, json, os
from pathlib import Path


def home() -> Path:
    p = Path(os.environ.get("OGK_HOME") or (Path(os.environ.get("ProgramData", "C:\\ProgramData")) / "OpenGuardKids"))
    p.mkdir(parents=True, exist_ok=True)
    return p


# upstream_mode: "udp" = hỏi DNS thường tới các máy chủ trong `upstream` (mặc định, chạy được mọi nơi, kể cả Codespaces/Linux);
#                "doh" = agent tự hỏi qua DNS-over-HTTPS tới `doh_url` => firewall có thể chặn MỌI cổng 53 ra ngoài (khuyến nghị khi cài thật).
DEFAULTS = {"server_url": "", "pin_sha256": "", "device_id": 0, "child_id": 0, "upstream": ["1.1.1.1", "8.8.8.8"],
            "upstream_mode": "udp", "doh_url": "https://1.1.1.1/dns-query",
            "dns_port": 53, "local_port": 47600, "heartbeat_sec": 60, "pythonw": "",
            "enforce_network": False, "released": False,
            "system_dns": [],         # DNS gốc của máy (router/DHCP) đọc trước khi đổi DNS; dùng làm upstream dự phòng (chế độ auto)
            "enforce_firewall": False,   # nâng cao: luật tường lửa chặn DNS ngoài (mặc định TẮT: chưa kiểm chứng đủ, từng gây mất Internet)
            "observe_only": False,    # chế độ thử: không khóa máy, không đóng ứng dụng (do bộ cài đặt khi chọn "Chế độ thử")
            "enforce_admins": False}  # True (chỉ để thử): áp dụng luật cả với tài khoản quản trị – mặc định miễn trừ để không tự khóa mình   # True do install_windows.ps1 đặt: bật watchdog giữ DNS = 127.0.0.1


def public_dir() -> Path:
    """Thư mục Tray được đọc (xem docstring đầu tệp)."""
    p = home() / "public"
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_config() -> dict:
    f = home() / "config.json"
    cfg = dict(DEFAULTS)
    if f.exists():
        cfg.update(json.loads(f.read_text(encoding="utf-8-sig")))      # chịu được BOM (Windows PowerShell 5.1 ghi UTF-8 có BOM khi sửa tay)
    return cfg


def save_config(cfg: dict) -> None:
    (home() / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    try:   # Tray chỉ cần biết cổng API cục bộ; không cho nó đọc config.json (có địa chỉ máy chủ, mã ghim…)
        (public_dir() / "tray.json").write_text(json.dumps({"local_port": cfg.get("local_port", 47600)}), encoding="utf-8")
    except OSError:
        pass


def tray_port() -> int:
    """Dành cho Tray (không đọc được config.json): lấy cổng từ public/tray.json, mặc định 47600."""
    try:
        return int(json.loads((public_dir() / "tray.json").read_text(encoding="utf-8"))["local_port"])
    except Exception:
        return int(DEFAULTS["local_port"])


def frozen() -> bool:
    import sys
    return bool(getattr(sys, "frozen", False))


def tray_command() -> str:
    """Dòng lệnh dựng lại Tray trong phiên người dùng. Bản .exe: OGKSetup.exe tray. Bản script: pythonw -m ogk_agent tray."""
    import sys
    if frozen():
        return f'"{sys.executable}" tray'
    return f'"{pythonw_path()}" -m ogk_agent tray'


def pythonw_path() -> str:
    """Python không có cửa sổ console (pythonw.exe) trong venv của agent – dùng để dựng lại Tray trong phiên người dùng.
    Trong tiến trình dịch vụ, sys.executable là pythonservice.exe nên KHÔNG dùng được."""
    cfg = load_config()
    if cfg.get("pythonw") and os.path.exists(cfg["pythonw"]):
        return cfg["pythonw"]
    import sys
    cand = Path(sys.prefix) / "Scripts" / "pythonw.exe"
    return str(cand) if cand.exists() else sys.executable.replace("python.exe", "pythonw.exe")


def _protect(b: bytes) -> bytes:
    try:
        import win32crypt   # DPAPI, phạm vi máy: tài khoản trẻ không đọc được vì tệp có ACL
        return win32crypt.CryptProtectData(b, "ogk", None, None, None, 4)   # CRYPTPROTECT_LOCAL_MACHINE
    except Exception:
        return b


def _unprotect(b: bytes) -> bytes:
    try:
        import win32crypt
        return win32crypt.CryptUnprotectData(b, None, None, None, 4)[1]
    except Exception:
        return b


def save_secrets(sec: dict) -> None:
    f = home() / "secrets.bin"
    f.write_bytes(_protect(json.dumps(sec).encode()))
    try: os.chmod(f, 0o600)
    except OSError: pass


def load_secrets() -> dict:
    f = home() / "secrets.bin"
    return json.loads(_unprotect(f.read_bytes())) if f.exists() else {}


def policy_key(sec: dict) -> bytes:
    return base64.b64decode(sec.get("policy_key", ""))
