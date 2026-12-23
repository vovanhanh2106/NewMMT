"""Dịch vụ Windows chạy bằng pywin32 (LocalSystem, Session 0).

Cài đặt:  python -m ogk_agent service install
Quản lý:  python -m ogk_agent service <start|stop|restart|remove|debug>
KHÔNG ẩn dịch vụ: hiển thị bình thường trong services.msc với tên OpenGuardKids.
"""
from __future__ import annotations
import os
import site
import sys
from pathlib import Path

_site_packages = Path(__file__).resolve().parents[1]
if _site_packages.name.lower() == "site-packages":
    site.addsitedir(str(_site_packages))
    for _sub in ("win32", r"win32\lib", "Pythonwin"):
        _p = str(_site_packages / _sub)
        if os.path.isdir(_p) and _p not in sys.path:
            sys.path.insert(0, _p)
    _pywin32_sys32 = _site_packages / "pywin32_system32"
    if _pywin32_sys32.is_dir() and hasattr(os, "add_dll_directory"):
        os.add_dll_directory(str(_pywin32_sys32))
import logging


import threading
import traceback


import servicemanager
import win32event
import win32service
import win32serviceutil

SVC_NAME = "OpenGuardKids"
SVC_DISPLAY_NAME = "OpenGuard Kids - ho tro quan ly thoi gian dung may"
SVC_DESCRIPTION = (
    "Cong cu dong hanh giup phu huynh va tre thong nhat thoi gian dung may. "
    "Bieu tuong khay he thong luon hien thi."
)
SVC_CLASS = "ogk_agent.service.OGKService"
SVC_DEPS = ["Tcpip", "Dnscache"]
ERROR_SERVICE_SPECIFIC_ERROR = 1066


def _base_dir() -> Path:
    p = Path(
        os.environ.get("OGK_HOME")
        or (Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "OpenGuardKids")
    )
    p.mkdir(parents=True, exist_ok=True)
    return p


def _venv_site_packages(base_dir: Path) -> Path:
    return base_dir / "venv" / "Lib" / "site-packages"


def _pythonservice_exe(base_dir: Path) -> str:
    candidates = [
        _venv_site_packages(base_dir) / "win32" / "pythonservice.exe",
        Path(sys.prefix) / "Lib" / "site-packages" / "win32" / "pythonservice.exe",
        Path(sys.base_prefix) / "Lib" / "site-packages" / "win32" / "pythonservice.exe",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError(
        "Khong tim thay pythonservice.exe trong win32. Hay kiem tra da cai pywin32 trong venv chua."
    )


def _prepare_runtime_env(base_dir: Path) -> Path:
    """Chuan bi CWD, sys.path, thu muc DLL va log trong Session 0 truoc khi import AgentRuntime."""
    os.environ.setdefault("OGK_HOME", str(base_dir))
    os.chdir(str(base_dir))

    site_pkg = _venv_site_packages(base_dir)
    if site_pkg.exists() and str(site_pkg) not in sys.path:
        sys.path.insert(0, str(site_pkg))

    if hasattr(os, "add_dll_directory"):
        for d in (
            site_pkg / "win32",
            site_pkg / "pywin32_system32",
            Path(sys.base_prefix) / "DLLs",
            Path(sys.base_prefix),
        ):
            if d.exists():
                try:
                    os.add_dll_directory(str(d))
                except OSError:
                    pass

    log_path = base_dir / "agent.log"
    root_log = logging.getLogger()
    if not any(isinstance(h, logging.FileHandler) for h in root_log.handlers):
        fh = logging.FileHandler(str(log_path), encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
        root_log.addHandler(fh)
    root_log.setLevel(logging.INFO)
    return log_path


def _flush_logs() -> None:
    for h in logging.getLogger().handlers:
        try:
            h.flush()
        except Exception:
            pass


def _log_event_error(msg: str) -> None:
    try:
        servicemanager.LogErrorMsg(f"[{SVC_NAME}] {msg}")
    except Exception:
        pass


class OGKService(win32serviceutil.ServiceFramework):
    _svc_name_ = SVC_NAME
    _svc_display_name_ = SVC_DISPLAY_NAME
    _svc_description_ = SVC_DESCRIPTION
    _svc_deps_ = SVC_DEPS

    def __init__(self, args):
        super().__init__(args)
        self.hStop = win32event.CreateEvent(None, 0, 0, None)
        self.rt = None
        self._stopping = False
        self._worker_failed = False
        self._worker_error: BaseException | None = None
        self._ready = threading.Event()
        self._done = threading.Event()
        self._worker: threading.Thread | None = None

    def GetAcceptedControls(self):
        return win32service.SERVICE_ACCEPT_STOP | win32service.SERVICE_ACCEPT_SHUTDOWN

    def SvcStop(self):
        self._stopping = True
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING, waitHint=15000)
        if self.rt is not None:
            try:
                self.rt.stop.set()
            except Exception:
                pass
        win32event.SetEvent(self.hStop)

    def SvcShutdown(self):
        logging.getLogger("ogk.service").info("Windows dang tat/khoi dong lai - dung service sach se")
        self.SvcStop()

    def _run_agent(self):
        log = logging.getLogger("ogk.service")
        try:
            from ogk_agent.runtime import AgentRuntime

            log.info("Dang khoi tao AgentRuntime (PID=%s, CWD=%s)...", os.getpid(), os.getcwd())
            self.rt = AgentRuntime()
            if self._stopping:
                self.rt.stop.set()
            self.rt.run(on_ready=self._ready.set)
            if not self._stopping and not self.rt.stop.is_set():
                raise RuntimeError("AgentRuntime thoat bat thuong khi chua nhan lenh dung")
        except BaseException as ex:
            self._worker_failed = True
            self._worker_error = ex
            tb = traceback.format_exc()
            log.error("Loi nghiem trong trong OpenGuardKids service:\n%s", tb)
            _log_event_error(f"Service gap loi: {ex}\n{tb[-2500:]}")
        finally:
            self._ready.set()
            self._done.set()
            win32event.SetEvent(self.hStop)
            _flush_logs()

    def SvcDoRun(self):
        self.ReportServiceStatus(win32service.SERVICE_START_PENDING, waitHint=30000)
        try:
            base_dir = _base_dir()
            _prepare_runtime_env(base_dir)
        except BaseException as ex:
            tb = traceback.format_exc()
            _log_event_error(f"Khong chuan bi duoc moi truong chay: {ex}\n{tb[-2000:]}")
            self.ReportServiceStatus(
                win32service.SERVICE_STOPPED,
                waitHint=0,
                win32ExitCode=ERROR_SERVICE_SPECIFIC_ERROR,
                svcExitCode=1,
            )
            os._exit(1)

        log = logging.getLogger("ogk.service")
        log.info("=== Khoi dong Windows Service %s ===", self._svc_name_)
        try:
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STARTED,
                (self._svc_name_, ""),
            )
        except Exception:
            pass

        self._worker = threading.Thread(target=self._run_agent, name="ogk-svc-worker", daemon=True)
        self._worker.start()

        # Chờ API cục bộ (47600) và DNS proxy (53) bind xong, làm mới START_PENDING để tránh lỗi 1053
        waited = 0.0
        while not self._ready.wait(0.25):
            waited += 0.25
            self.ReportServiceStatus(win32service.SERVICE_START_PENDING, waitHint=30000)
            if waited >= 25.0:
                log.warning("Khoi tao AgentRuntime cham (>25s), bao SERVICE_RUNNING va tiep tuc cho...")
                break

        if self._worker_failed:
            log.error("Service khong khoi dong thanh cong: %s", self._worker_error)
            _flush_logs()
            self.ReportServiceStatus(
                win32service.SERVICE_STOPPED,
                waitHint=0,
                win32ExitCode=ERROR_SERVICE_SPECIFIC_ERROR,
                svcExitCode=1,
            )
            os._exit(1)

        self.ReportServiceStatus(win32service.SERVICE_RUNNING)
        log.info("Service %s da vao trang thai RUNNING", self._svc_name_)
        _flush_logs()

        while not self._done.is_set():
            rc = win32event.WaitForSingleObject(self.hStop, 1000)
            if rc == win32event.WAIT_OBJECT_0:
                break

        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=10.0)

        if self._worker_failed and not self._stopping:
            log.error("Service bi loi khi dang chay -> thoat ma 1 de SCM tu khoi dong lai")
            _flush_logs()
            self.ReportServiceStatus(
                win32service.SERVICE_STOPPED,
                waitHint=0,
                win32ExitCode=ERROR_SERVICE_SPECIFIC_ERROR,
                svcExitCode=1,
            )
            os._exit(1)

        log.info("Service %s da dung sach se", self._svc_name_)
        try:
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STOPPED,
                (self._svc_name_, ""),
            )
        except Exception:
            pass
        _flush_logs()


def install_service() -> None:
    base_dir = _base_dir()
    exe_name = _pythonservice_exe(base_dir)
    try:
        win32serviceutil.StopService(SVC_NAME)
    except Exception:
        pass
    try:
        win32serviceutil.RemoveService(SVC_NAME)
    except Exception:
        pass

    win32serviceutil.InstallService(
        pythonClassString=SVC_CLASS,
        serviceName=SVC_NAME,
        displayName=SVC_DISPLAY_NAME,
        startType=win32service.SERVICE_AUTO_START,
        errorControl=win32service.SERVICE_ERROR_NORMAL,
        serviceDeps=SVC_DEPS,
        exeName=exe_name,
        description=SVC_DESCRIPTION,
    )
    print(f"Da dang ky Windows Service '{SVC_NAME}' -> {exe_name} ({SVC_CLASS})")


def main(argv):
    if len(argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(OGKService)
        servicemanager.StartServiceCtrlDispatcher()
        return

    action = argv[1].lower()
    if action == "install":
        install_service()
    elif action == "remove":
        try:
            win32serviceutil.StopService(SVC_NAME)
        except Exception:
            pass
        win32serviceutil.RemoveService(SVC_NAME)
        print(f"Da go Windows Service '{SVC_NAME}'")
    elif action == "start":
        win32serviceutil.StartService(SVC_NAME)
        print(f"Da khoi dong Windows Service '{SVC_NAME}'")
    elif action == "stop":
        win32serviceutil.StopService(SVC_NAME)
        print(f"Da dung Windows Service '{SVC_NAME}'")
    elif action == "restart":
        win32serviceutil.RestartService(SVC_NAME)
        print(f"Da khoi dong lai Windows Service '{SVC_NAME}'")
    elif action == "debug":
        _prepare_runtime_env(_base_dir())
        win32serviceutil.HandleCommandLine(OGKService, argv=["ogk", "debug"])
    else:
        win32serviceutil.HandleCommandLine(OGKService, argv=["ogk"] + argv[1:])


if __name__ == "__main__":
    main(sys.argv)