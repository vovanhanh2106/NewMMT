"""Điểm vào duy nhất của OGKSetup.exe (PyInstaller). Cùng một file .exe làm 4 việc tùy tham số:

    (không tham số)  cửa sổ cài đặt / quản lý (nhập mã ghép của phụ huynh)
    service-run      chạy như dịch vụ Windows (do Service Control Manager gọi)
    tray             biểu tượng khay hệ thống cho trẻ (chạy trong phiên người dùng)
    open             mở trang 'Hôm nay em đã dùng gì' (lối tắt trên Desktop/Start Menu)
    install | uninstall | cleanup | selftest | diag   dòng lệnh không giao diện (CI, kiểm thử, cài hàng loạt)
    <khác>           chuyển sang CLI của ogk_agent (run, enroll, config, status…)
"""
from __future__ import annotations
import argparse, json, os, sys, tempfile, traceback
from pathlib import Path


def _fix_stdio() -> None:
    """Bản .exe không có console: sys.stdout/stderr là None làm print() và argparse bị lỗi."""
    for name in ("stdout", "stderr"):
        s = getattr(sys, name)
        if s is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
        else:
            try: s.reconfigure(encoding="utf-8", errors="replace")       # console Windows cp1252: không để print() tiếng Việt làm sập chương trình
            except Exception: pass


def selftest(out: Path | None = None) -> int:
    """Kiểm tra bản build có đủ thư viện/dữ liệu. Ghi kết quả JSON (bản .exe không có console). Mã thoát 0 = đạt."""
    res: dict = {"frozen": bool(getattr(sys, "frozen", False)), "python": sys.version.split()[0], "checks": {}}
    def check(name, fn):
        try: res["checks"][name] = fn() or "ok"
        except Exception as e: res["checks"][name] = "FAIL: " + repr(e)
    def mods(*names):
        import importlib
        for n in names: importlib.import_module(n)
    from . import __version__
    res["version"] = __version__
    check("core", lambda: mods("ogk_common.policy", "ogk_agent.runtime", "ogk_agent.setup_core", "ogk_agent.installer_gui", "ogk_agent.tray"))
    check("libs", lambda: mods("psutil", "websockets", "PIL", "pystray", "tkinter"))
    if os.name == "nt":
        check("pywin32", lambda: mods("win32api", "win32con", "win32net", "win32netcon", "win32process", "win32profile", "win32ts", "win32service", "win32serviceutil", "servicemanager", "win32event"))
    def classification():
        from ogk_common.classify import load_classification
        n = len(load_classification()); assert n >= 200, f"chỉ có {n} mục (thiếu dữ liệu đóng gói?)"
        return "ok"
    check("classification_data", classification)
    def dns_roundtrip():
        from ogk_agent import dnspacket as P
        assert P.parse_question(P.build_query(1, "example.com", P.A)).name == "example.com"
    check("dns_packet", dns_roundtrip)
    res["ok"] = all(v == "ok" or not str(v).startswith("FAIL") for v in res["checks"].values())
    path = out or Path(tempfile.gettempdir()) / "ogk-selftest.json"
    path.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if res["ok"] else 1


def _headless(argv: list[str]) -> int:
    from . import setup_core as SC
    ap = argparse.ArgumentParser(prog="OGKSetup")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("install"); i.add_argument("--code", required=True); i.add_argument("--server"); i.add_argument("--pin"); i.add_argument("--dns-mode", default="auto", choices=["auto", "doh", "udp"]); i.add_argument("--skip-network", action="store_true", help="không bật lọc web (DNS/tường lửa); kéo theo --observe-only nếu không nói khác"); i.add_argument("--firewall", action="store_true", help="nâng cao: thêm luật tường lửa chặn DNS ngoài (mặc định TẮT)"); i.add_argument("--observe-only", action="store_true", help="không khóa máy/không đóng ứng dụng (vẫn lọc web nếu không có --skip-network)")
    sub.add_parser("cleanup")
    u = sub.add_parser("uninstall"); u.add_argument("--force", action="store_true"); u.add_argument("--email", default=""); u.add_argument("--password", default=""); u.add_argument("--remove-data", action="store_true")
    a = ap.parse_args(argv)
    log = Path(tempfile.gettempdir()) / "ogk-install.log"; lines: list[str] = []
    def progress(m): lines.append(m); log.write_text("\n".join(lines), encoding="utf-8")
    try:
        if a.cmd == "cleanup":
            SC.cleanup_machine(progress=progress)
        elif a.cmd == "install":
            srv = SC.read_server_json()
            res = SC.install(a.server or srv.get("server_url", ""), a.pin if a.pin is not None else srv.get("pin", ""), a.code, dns_mode=a.dns_mode, skip_network=a.skip_network, observe_only=True if a.observe_only else None, firewall=a.firewall, progress=progress) or {}
            net = res.get("network")
            if net is not None and not net.get("ok"): progress("CẢNH BÁO: lọc web chưa bật xong: " + str(net.get("error")))
        else:
            SC.uninstall(a.email, a.password, force=a.force, remove_data=a.remove_data, progress=progress)
        progress("XONG"); return 0
    except SC.SetupError as e:
        progress("LỖI: " + str(e)); return 2
    except Exception:
        progress("LỖI KHÔNG RÕ:\n" + traceback.format_exc()); return 3


def main(argv: list[str] | None = None) -> int:
    _fix_stdio()
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "setup"
    if cmd == "service-run":
        from .service import main as svc
        svc([sys.argv[0]]); return 0                       # len(argv)==1 => Service Control Manager dispatcher
    if cmd == "tray":
        from .tray import main as tray_main; tray_main(); return 0
    if cmd == "open":
        from .setup_core import open_child_page; return 0 if open_child_page() else 1
    if cmd == "diag":                                       # bản .exe không có console: ghi ra tệp rồi mở
        from . import setup_core as SC
        p = Path(tempfile.gettempdir()) / "ogk-diag.txt"; p.write_text(SC.format_diag(SC.diagnose()), encoding="utf-8")
        try: os.startfile(str(p))
        except Exception: pass
        return 0
    if cmd == "selftest":
        return selftest(Path(argv[1]) if len(argv) > 1 else None)
    if cmd in ("install", "uninstall", "cleanup"):
        return _headless(argv)
    if cmd == "setup":
        from .installer_gui import main as gui; return gui()
    from .__main__ import main as cli
    sys.argv = [sys.argv[0]] + argv; cli(); return 0


if __name__ == "__main__":
    sys.exit(main())
