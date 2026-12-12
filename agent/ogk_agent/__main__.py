"""CLI: python -m ogk_agent <enroll|run|tray|service|status|config|uninstall>"""
import argparse, getpass, hashlib, json, logging, os, socket, sys, uuid
from . import config as C


def fingerprint() -> str:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as k:
            guid = winreg.QueryValueEx(k, "MachineGuid")[0]
    except Exception:
        guid = str(uuid.getnode())
    return hashlib.sha256((guid + socket.gethostname()).encode()).hexdigest()     # chỉ lưu băm, không lưu GUID thô


def main():
    for _s in (sys.stdout, sys.stderr):                  # console Windows cp1252/cp437: in tiếng Việt không được làm sập lệnh
        try: _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    ap = argparse.ArgumentParser(prog="ogk_agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enroll", help="ghép đôi với máy chủ bằng mã 8 ký tự của phụ huynh")
    e.add_argument("--server", required=True, help="vd. https://192.168.1.25:8443  hoặc  https://xxxx-8000.app.github.dev")
    e.add_argument("--pin", default="", help="SHA-256 chứng chỉ tự ký của máy chủ (do gen_cert.py in ra). BỎ TRỐNG nếu máy chủ có chứng chỉ CA thật (Codespaces, Cloudflare Tunnel…)")
    e.add_argument("--code", required=True, help="mã ghép 8 ký tự (hiệu lực 10 phút)")
    c = sub.add_parser("config", help="xem/đặt cấu hình: config show | config set <khóa> <giá trị>")
    c.add_argument("action", choices=["show", "set"]); c.add_argument("key", nargs="?"); c.add_argument("value", nargs="?")
    for n in ("run", "tray", "status", "uninstall", "open", "diag"): sub.add_parser(n)
    s = sub.add_parser("service"); s.add_argument("action", choices=["install", "start", "stop", "remove", "restart"])
    a = ap.parse_args()

    if a.cmd == "enroll":
        from . import setup_core
        try: res = setup_core.enroll_device(a.server, a.pin, a.code)
        except setup_core.SetupError as e: raise SystemExit(str(e))
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")      # để dựng lại Tray không có cửa sổ console
        if os.path.exists(pyw): cfg = C.load_config(); cfg["pythonw"] = pyw; C.save_config(cfg)
        print(f"Đã ghép đôi thành công (device_id={res['device_id']}). Việc ghép đôi là sự đồng ý của phụ huynh theo Nghị định 13/2023/NĐ-CP.")
    elif a.cmd == "run":
        logging.basicConfig(level=logging.INFO)
        from .runtime import AgentRuntime
        AgentRuntime().run()
    elif a.cmd == "tray":
        from .tray import main as tray_main; tray_main()
    elif a.cmd == "service":
        from .service import main as svc_main; svc_main([sys.argv[0], a.action])
    elif a.cmd == "status":
        cfg = C.load_config(); print({k: cfg[k] for k in ("server_url", "device_id", "child_id", "upstream_mode", "dns_port")})
    elif a.cmd == "config":
        cfg = C.load_config()
        if a.action == "show":
            print(json.dumps({k: v for k, v in cfg.items()}, indent=2, ensure_ascii=False))
        else:
            if not a.key or a.value is None or a.key not in C.DEFAULTS:
                raise SystemExit("Khóa hợp lệ: " + ", ".join(C.DEFAULTS))
            try: cfg[a.key] = json.loads(a.value)      # 5353 -> số; '["1.1.1.1"]' -> danh sách; chuỗi thường giữ nguyên
            except ValueError: cfg[a.key] = a.value
            C.save_config(cfg); print("Đã đặt", a.key, "=", cfg[a.key])
    elif a.cmd == "uninstall":   # quy trình gỡ cài đặt hợp pháp: phụ huynh nhập mật khẩu trên máy trẻ
        from . import setup_core
        try: setup_core.uninstall(input("Email phụ huynh: "), getpass.getpass("Mật khẩu phụ huynh: "), progress=print)
        except setup_core.SetupError as e: raise SystemExit(str(e))
        print("Đã gỡ cài đặt. Sự kiện gỡ đã được ghi lại trên máy chủ.")
    elif a.cmd == "diag":        # chẩn đoán bộ lọc web (dịch vụ, DNS proxy, DNS máy, tường lửa, truy vấn thử)
        from . import setup_core
        print(setup_core.format_diag(setup_core.diagnose()))
    elif a.cmd == "open":
        from . import setup_core
        raise SystemExit(0 if setup_core.open_child_page() else "Agent chưa chạy.")


if __name__ == "__main__":
    main()
