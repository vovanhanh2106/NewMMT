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
    ap = argparse.ArgumentParser(prog="ogk_agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enroll", help="ghép đôi với máy chủ bằng mã 8 ký tự của phụ huynh")
    e.add_argument("--server", required=True, help="vd. https://192.168.1.25:8443  hoặc  https://xxxx-8000.app.github.dev")
    e.add_argument("--pin", default="", help="SHA-256 chứng chỉ tự ký của máy chủ (do gen_cert.py in ra). BỎ TRỐNG nếu máy chủ có chứng chỉ CA thật (Codespaces, Cloudflare Tunnel…)")
    e.add_argument("--code", required=True, help="mã ghép 8 ký tự (hiệu lực 10 phút)")
    c = sub.add_parser("config", help="xem/đặt cấu hình: config show | config set <khóa> <giá trị>")
    c.add_argument("action", choices=["show", "set"]); c.add_argument("key", nargs="?"); c.add_argument("value", nargs="?")
    for n in ("run", "tray", "status", "uninstall"): sub.add_parser(n)
    s = sub.add_parser("service"); s.add_argument("action", choices=["install", "start", "stop", "remove", "restart"])
    a = ap.parse_args()

    if a.cmd == "enroll":
        from .sync import ApiClient
        cl = ApiClient(a.server, a.pin, {})
        res = cl.enroll(a.code.strip().upper(), fingerprint(), socket.gethostname())
        cfg = C.load_config(); cfg.update(server_url=a.server, pin_sha256=a.pin, device_id=res["device_id"], child_id=res["child_id"])
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")      # để dựng lại Tray không có cửa sổ console
        if os.path.exists(pyw): cfg["pythonw"] = pyw
        C.save_config(cfg)
        C.save_secrets({"access_token": res["access_token"], "refresh_token": res["refresh_token"], "policy_key": res["policy_key"]})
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
        from .sync import ApiClient
        cfg, sec = C.load_config(), C.load_secrets()
        cl = ApiClient(cfg["server_url"], cfg["pin_sha256"], sec)
        cl.uninstall_auth(input("Email phụ huynh: "), getpass.getpass("Mật khẩu phụ huynh: "))
        from . import netenforce as N
        N.restore_dns(); N.remove_dns_firewall(); N.restore_browser_doh_policies()
        print("Đã xác thực. Sự kiện gỡ cài đặt đã được ghi lại. Chạy 'python -m ogk_agent service remove' để gỡ dịch vụ.")


if __name__ == "__main__":
    main()
