"""Tray UI – chạy trong phiên người dùng (quyền thường). Biểu tượng LUÔN hiển thị (NT1); báo idle/khóa cho service; hiện lý do chặn (NT4)."""
from __future__ import annotations
import ctypes, json, os, threading, time, urllib.request, webbrowser
from ctypes import wintypes
from . import config as C


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds() -> float:
    li = LASTINPUTINFO(); li.cbSize = ctypes.sizeof(li)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return (ctypes.windll.kernel32.GetTickCount() - li.dwTime) / 1000.0


def workstation_locked() -> bool:
    h = ctypes.windll.user32.OpenInputDesktop(0, False, 0x0100)   # DESKTOP_SWITCHDESKTOP
    if not h:
        return True
    ctypes.windll.user32.CloseDesktop(h)
    return False


def single_instance() -> bool:
    """Mỗi phiên đăng nhập chỉ một Tray (service có thể dựng lại Tray ngay khi khởi động, Run key cũng chạy Tray lúc đăng nhập => tránh hai biểu tượng)."""
    try:
        h = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\OpenGuardKidsTray")
        _MUTEX.append(h)
        return ctypes.windll.kernel32.GetLastError() != 183          # ERROR_ALREADY_EXISTS
    except Exception:
        return True


_MUTEX: list = []


def log_error(msg: str) -> None:
    """Bản .exe không có console: ghi lỗi Tray vào %TEMP%\\ogk-tray.log để chẩn đoán 'không thấy biểu tượng'."""
    try:
        import tempfile
        with open(os.path.join(tempfile.gettempdir(), "ogk-tray.log"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%F %T ") + msg + "\n")
    except OSError:
        pass


def promote_icon(exe_hint: str = "", tries: int = 20) -> None:
    """Windows 11 mặc định GIẤU biểu tượng khay mới trong mũi tên ^ (vùng tràn). Đặt IsPromoted=1 cho mục của chương trình này
    (HKCU\\Control Panel\\NotifyIconSettings\\<id>, khóa chỉ xuất hiện sau khi biểu tượng đầu tiên hiện ra) để nó nằm ngay trên thanh tác vụ. Làm tối đa vài lần, không bao giờ ném lỗi."""
    try:
        import sys, winreg
        me = os.path.normcase(exe_hint or sys.executable)
        for _ in range(tries):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\NotifyIconSettings", 0, winreg.KEY_READ) as root:
                    i = 0
                    while True:
                        try: name = winreg.EnumKey(root, i)
                        except OSError: break
                        i += 1
                        with winreg.OpenKey(root, name, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
                            try: path = os.path.normcase(winreg.QueryValueEx(k, "ExecutablePath")[0])
                            except OSError: continue
                            if path == me or path.endswith("ogksetup.exe") or path.endswith("pythonw.exe"):
                                winreg.SetValueEx(k, "IsPromoted", 0, winreg.REG_DWORD, 1)
                                return
            except OSError:
                pass
            time.sleep(1.5)
    except Exception as e:
        log_error(f"promote_icon: {e!r}")


class Tray:
    def __init__(self):
        self.base = f"http://127.0.0.1:{C.tray_port()}"
        self.token = ""
        self.notices: list[dict] = []
        self.status: dict = {}
        self.lock = threading.Lock()

    def _call(self, method, path, body=None):
        if not self.token:
            self.token = (C.public_dir() / "local_token").read_text().strip()
        req = urllib.request.Request(self.base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"X-OGK-Token": self.token, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read() or b"{}")

    def open_page(self, page=""):
        webbrowser.open(f"{self.base}/{page}?t={self.token}")

    def poll(self):
        while True:
            try:
                out = self._call("POST", "/api/tray/ping", {"idle": idle_seconds(), "locked": workstation_locked()})
                if "lock" in out.get("commands", []):
                    ctypes.windll.user32.LockWorkStation()
                with self.lock: self.notices += out.get("notices", [])
                self.status = self._call("GET", "/api/status")
                if self.status.get("state") == "released":      # máy đã được gỡ khỏi quản lý: để thông báo hiện vài giây rồi thoát
                    time.sleep(8); os._exit(0)
            except Exception:
                self.token = ""
            time.sleep(2)

    def run(self):
        import tkinter as tk
        import pystray
        from PIL import Image, ImageDraw
        root = tk.Tk(); root.withdraw()

        def icon_image(color="#2b8a3e"):
            im = Image.new("RGB", (64, 64), "white"); d = ImageDraw.Draw(im)
            d.ellipse((4, 4, 60, 60), fill=color); d.text((22, 22), "OGK", fill="white"); return im

        def title():
            s = self.status; r = s.get("remaining_sec")
            return "OpenGuard Kids – " + ("không giới hạn" if r is None else f"còn {int(r // 60)} phút") + (" (tạm nghỉ)" if s.get("paused") else "")

        menu = pystray.Menu(
            pystray.MenuItem(lambda i: title(), lambda: self.open_page(""), default=True),
            pystray.MenuItem("⏰ Xin thêm giờ / 🙋 Báo chặn nhầm", lambda: self.open_page("")),
            pystray.MenuItem("🔍 Ứng dụng này ghi nhận gì về em?", lambda: self.open_page("what")),
            pystray.MenuItem("📊 Hôm nay em đã dùng gì?", lambda: self.open_page("today")),
            pystray.MenuItem("📜 Ai đã đổi luật?", lambda: self.open_page("rules")))
        icon = pystray.Icon("ogk", icon_image(), "OpenGuard Kids", menu)
        icon.run_detached()
        threading.Thread(target=self.poll, daemon=True).start()
        threading.Thread(target=promote_icon, daemon=True, name="ogk-promote").start()

        def hello():                                                    # bóng thông báo: cho con/phụ huynh biết biểu tượng đang ở đâu (kể cả khi nằm trong mũi tên ^)
            time.sleep(3)
            try: icon.notify("Biểu tượng OGK nằm ở góc phải thanh tác vụ (bấm mũi tên ^ nếu chưa thấy). Bấm vào đó để xem chương trình ghi nhận gì.", "OpenGuard Kids đang chạy")
            except Exception as e: log_error(f"notify: {e!r}")
        threading.Thread(target=hello, daemon=True).start()

        def pump():
            with self.lock:
                items, self.notices = self.notices, []
            for n in items:
                self.popup(root, n)
            try: icon.title = title()
            except Exception: pass
            root.after(1000, pump)
        root.after(1000, pump); root.mainloop()

    def popup(self, root, n):
        import tkinter as tk
        w = tk.Toplevel(root); w.title(n["title"]); w.attributes("-topmost", True); w.geometry("460x220+80+80")
        color = {"blocked": "#fff3bf", "warn": "#ffe3e3", "grace": "#ffc9c9"}.get(n.get("kind"), "#e7f5ff"); w.configure(bg=color)
        tk.Label(w, text=n["title"], font=("Segoe UI", 16, "bold"), bg=color, wraplength=420).pack(pady=(14, 6))
        tk.Label(w, text=n["text"], font=("Segoe UI", 13), bg=color, wraplength=420, justify="left").pack(padx=14)
        tk.Button(w, text="Em hiểu rồi", font=("Segoe UI", 13), command=w.destroy).pack(pady=12)
        if n.get("kind") == "blocked":
            tk.Button(w, text="Em nghĩ bị chặn nhầm", command=lambda: (self.open_page(""), w.destroy())).pack()
        w.after(20000, lambda: w.winfo_exists() and w.destroy())


def main():
    if not single_instance():
        return
    try:
        Tray().run()
    except Exception as e:
        import traceback
        log_error("Tray lỗi: " + traceback.format_exc())
        raise
