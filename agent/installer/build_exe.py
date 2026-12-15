"""Dựng OGKSetup.exe (thư mục, không phải one-file) bằng PyInstaller và đóng gói installer/dist/OGKSetup-win64.zip.
CHỈ chạy trên Windows (PyInstaller không biên dịch chéo). Dùng: python agent/installer/build_exe.py   (hoặc agent\\installer\\build_exe.bat)

Vì sao thư mục (onedir) mà không phải one-file: one-file giải nén vào %TEMP% ở MỖI lần chạy (dịch vụ khởi động chậm, hay bị phần mềm diệt virus báo nhầm).
Vì sao KHÔNG dùng --uac-admin: cùng file .exe chạy chế độ 'tray' cho tài khoản thường của trẻ; cửa sổ cài đặt tự xin quyền admin (installer_gui._elevate_and_exit)."""
import json, os, shutil, subprocess, sys, zipfile
from pathlib import Path

def _utf8_console() -> None:
    """Console Windows mặc định là cp1252/cp437 nên print() tiếng Việt ném UnicodeEncodeError. Ép UTF-8 (thay ký tự lỗi thay vì dừng)."""
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "installer" / "dist"
HIDDEN = ["win32timezone", "servicemanager", "win32serviceutil", "win32service", "win32event", "win32ts", "win32process", "win32profile", "win32con",
          "win32api", "win32net", "win32netcon", "win32security", "pystray._win32", "PIL._tkinter_finder", "websockets.sync.client", "ogk_agent.installer_gui", "ogk_agent.service"]


def main() -> int:
    _utf8_console()
    if os.name != "nt":
        print("Lỗi: build .exe phải chạy trên Windows (dùng GitHub Actions: .github/workflows/build-installer.yml)."); return 2
    import PyInstaller.__main__ as PI
    work = ROOT / "build" / "pyinstaller"; shutil.rmtree(work, ignore_errors=True)
    args = ["--noconfirm", "--clean", "--onedir", "--windowed", "--name", "OGKSetup", "--icon", str(ROOT / "agent" / "installer" / "ogk.ico"),
            "--paths", str(ROOT / "agent"), "--paths", str(ROOT / "common"), "--collect-data", "ogk_common", "--collect-data", "certifi", "--collect-submodules", "ogk_agent",
            "--distpath", str(work / "dist"), "--workpath", str(work / "tmp"), "--specpath", str(work)]
    for h in HIDDEN: args += ["--hidden-import", h]
    PI.run(args + [str(ROOT / "agent" / "installer" / "ogk_launcher.py")])
    app = work / "dist" / "OGKSetup"
    exe = app / "OGKSetup.exe"
    if not exe.exists(): print("Build thất bại: không thấy OGKSetup.exe"); return 1

    st = Path(os.environ.get("TEMP", ".")) / "ogk-selftest.json"; st.unlink(missing_ok=True)
    rc = subprocess.run([str(exe), "selftest"], timeout=120).returncode              # bản .exe không có console: kết quả ghi ra file
    print("selftest exit:", rc); print(st.read_text(encoding="utf-8") if st.exists() else "(không có file kết quả)")
    if rc != 0: return 1

    OUT.mkdir(parents=True, exist_ok=True); zp = OUT / "OGKSetup-win64.zip"; zp.unlink(missing_ok=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(app.rglob("*")):
            if f.is_file(): z.write(f, "OGKSetup/" + f.relative_to(app).as_posix())
    print(f"Đã tạo {zp} ({zp.stat().st_size / 1e6:.1f} MB). Chép vào máy chủ: thư mục installer/dist/ (hoặc OGK_INSTALLER_DIR).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
