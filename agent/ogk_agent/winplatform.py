"""Tích hợp Windows: phiên đăng nhập, trạng thái khóa/rảnh, khởi chạy Tray (NT1)."""
import ctypes, logging, sys, time
from .app_control import ProcInfo
import psutil
import threading

log = logging.getLogger("ogk.win")


class TrayBridge:
    def __init__(self):
        self.idle = 0.0
        self.locked = False
        self._last = 0.0
        self.notifications = []
        self.commands = []
        self.state = "active"
        self._lock = threading.Lock()

    def ping(self, idle: float, locked: bool) -> dict:
        with self._lock:
            self.idle = float(idle)
            self.locked = bool(locked)
            self._last = time.monotonic()
            cmds = list(self.commands)
            self.commands.clear()
            nots = list(self.notifications)
            self.notifications.clear()
        return {"commands": cmds, "notices": nots}
    def update(self, idle: float, locked: bool):
        self.ping(idle, locked)

    def alive(self, sec: float = 15.0) -> bool:
        return (time.monotonic() - self._last) < sec

    def push_notification(self, title: str, body: str, level: str = "info", kind: str = "info"):
        with self._lock:
            self.notifications.append({
                "title": title,
                "text": body,
                "body": body,
                "kind": kind or level,
                "level": level,
                "ts": time.time(),
            })

    def push_command(self, cmd: str):
        with self._lock:
            if cmd not in self.commands:
                self.commands.append(cmd)

    def remove_command(self, cmd: str):
        with self._lock:
            self.commands = [c for c in self.commands if c != cmd]


class ServicePlatform:
    def list_processes(self) -> list[ProcInfo]:
        out: list[ProcInfo] = []
        for proc in psutil.process_iter(["pid", "name", "exe"]):
            try:
                info = proc.info
                if info.get("pid") and info.get("name"):
                    out.append(
                        ProcInfo(
                            pid=int(info["pid"]),
                            name=info["name"],
                            exe=info.get("exe") or "",
                        )
                    )
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        return out

    def kill(self, pid: int) -> bool:
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            try:
                proc.wait(timeout=2.0)
            except psutil.TimeoutExpired:
                proc.kill()
            return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
            log.warning("Không thể tắt PID %s: %s", pid, e)
            return False
        
    def __init__(self, bridge: TrayBridge):
        self.bridge = bridge

    def idle_seconds(self) -> float:
        return self.bridge.idle if self.bridge.alive() else 0.0

    def session_locked(self) -> bool:
        return self.bridge.locked if self.bridge.alive() else False

    def notify(self, title: str, body: str, level: str = "info", kind: str = "info"):
        log.info("Notify [%s]: %s - %s", level, title, body)
        self.bridge.push_notification(title, body, level, kind)

    def lock(self):
        self.lock_screen()

    def lock_screen(self):
        log.info("Yeu cau khoa man hinh")
        self.bridge.push_command("lock")
        try:
            ctypes.windll.user32.LockWorkStation()
        except Exception:
            pass

    def set_state(self, state: str):
        self.bridge.state = state

    def __getattr__(self, name):
        def _noop(*args, **kwargs):
            log.debug("ServicePlatform.%s called", name)
            return None
        return _noop


def has_interactive_user() -> bool:
    try:
        import psutil
        return bool(psutil.users())
    except Exception:
        return True


def spawn_tray() -> bool:
    """Chạy lại Tray trong phiên của người dùng đang đăng nhập (NT1 - biểu tượng phải luôn hiện)."""
    token = None
    h_proc = None
    h_thread = None
    try:
        import win32con, win32process, win32profile, win32ts
        from . import config as C

        sid = win32ts.WTSGetActiveConsoleSessionId()
        try:
            token = win32ts.WTSQueryUserToken(sid)
        except Exception:
            token = None
            for s in win32ts.WTSEnumerateSessions(win32ts.WTS_CURRENT_SERVER_HANDLE):
                if s["State"] == win32ts.WTSActive and s["SessionId"] > 0:
                    token = win32ts.WTSQueryUserToken(s["SessionId"])
                    break
            if token is None:
                raise RuntimeError("Khong tim thay token phien nguoi dung")

        env = win32profile.CreateEnvironmentBlock(token, False)
        si = win32process.STARTUPINFO()
        si.lpDesktop = "winsta0\\default"
        base_dir = C.home()
        pythonw = base_dir / "venv" / "Scripts" / "pythonw.exe"
        h_proc, h_thread, _, _ = win32process.CreateProcessAsUser(
            token,
            None,
            f'"{pythonw}" -m ogk_agent tray',
            None,
            None,
            False,
            win32con.NORMAL_PRIORITY_CLASS | 0x400,
            env,
            str(base_dir),
            si,
        )
        return True
    except Exception as e:
        log.warning("spawn_tray thất bại: %s", e)
        return False
    finally:
        for h in (h_thread, h_proc, token):
            if h is not None:
                try:
                    import win32api
                    win32api.CloseHandle(h)
                except Exception:
                    pass