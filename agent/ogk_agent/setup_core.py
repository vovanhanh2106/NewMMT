"""Lõi cài đặt/gỡ cài đặt cho máy của trẻ – dùng chung cho cửa sổ OGKSetup.exe, dòng lệnh không giao diện và máy chủ gỡ từ xa.

Mọi lệnh hệ thống đi qua `Runner` để có thể kiểm thử trên Linux (FakeRunner ghi lại lệnh thay vì chạy). Chỉ chạy thật trên Windows.

Bố cục sau khi cài (thư mục dữ liệu %ProgramData%\\OpenGuardKids):
    app\\          bản sao chương trình (OGKSetup.exe + thư viện). SYSTEM/Admin ghi, Users chỉ đọc+chạy => trẻ không sửa được mã
    public\\       local_token, tray.json (Tray đọc được)
    config.json, secrets.bin, agent.db, agent.log   chỉ SYSTEM/Administrators (trẻ không đọc được khoá HMAC/token)
"""
from __future__ import annotations
import getpass, hashlib, http.client, json, logging, os, shutil, socket, subprocess, sys, time
from pathlib import Path
from typing import Callable

from . import config as C
from ogk_common.policy import HEALTH_HOST

log = logging.getLogger("ogk.setup")
SERVICE = "OpenGuardKids"
RUN_KEY = r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "OpenGuardKidsTray"
UNINSTALL_KEY = r"HKLM\Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenGuardKids"
FW_RULE = "OGK-Block-DNS"
EXE_NAME = "OGKSetup.exe"
SID_SYSTEM, SID_ADMINS, SID_USERS = "*S-1-5-18", "*S-1-5-32-544", "*S-1-5-32-545"
SHORTCUT_NAME = "Hôm nay em đã dùng gì.lnk"
CODE_ALPHABET = set("ABCDEFGHJKLMNPQRSTUVWXYZ23456789")


class SetupError(Exception):
    """Lỗi có thông điệp tiếng Việt hiển thị thẳng cho phụ huynh."""


class ServerUnreachable(SetupError):
    """Máy chủ không phản hồi khi gỡ cài đặt => giao diện đề nghị gỡ bằng quyền quản trị Windows (cleanup_machine)."""


class Runner:
    def run(self, args: list[str], check: bool = True) -> subprocess.CompletedProcess:
        r = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=120,
                           creationflags=0x08000000 if os.name == "nt" else 0)          # CREATE_NO_WINDOW
        if check and r.returncode != 0:
            raise SetupError(f"Lệnh thất bại ({r.returncode}): {' '.join(args[:3])}… {r.stderr.strip() or r.stdout.strip()}")
        return r


def is_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def app_dir() -> Path: return C.home() / "app"


def installed_exe() -> Path: return app_dir() / EXE_NAME


def is_installed() -> bool:
    cfg = C.load_config()
    return bool(cfg.get("device_id")) and not cfg.get("released")


def read_server_json(folder: Path | None = None) -> dict:
    """ogk-server.json nằm cạnh OGKSetup.exe (do máy chủ nhét vào zip khi phụ huynh tải về)."""
    folder = folder or Path(sys.executable if C.frozen() else __file__).parent
    f = folder / "ogk-server.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def normalize_code(code: str) -> str:
    c = code.strip().upper().replace("-", "").replace(" ", "")
    if len(c) != 8 or not set(c) <= CODE_ALPHABET:
        raise SetupError("Mã ghép gồm 8 ký tự (chữ và số), lấy ở trang quản lý → Thiết bị → Thêm thiết bị.")
    return c


def fingerprint() -> str:
    return hashlib.sha256(f"{socket.gethostname()}|{os.environ.get('PROCESSOR_IDENTIFIER', '')}|{os.environ.get('COMPUTERNAME', '')}".encode()).hexdigest()[:32]


def enroll_device(server: str, pin: str, code: str) -> dict:
    """Ghép đôi với máy chủ bằng mã của phụ huynh và lưu cấu hình + bí mật. Việc ghép đôi = ghi nhận phụ huynh đồng ý."""
    from .sync import ApiClient, ApiError
    try:
        res = ApiClient(server, pin, {}).enroll(normalize_code(code), fingerprint(), socket.gethostname())
    except ApiError as e:
        raise SetupError("Mã ghép không đúng, đã hết hạn (10 phút) hoặc đã được dùng. Hãy tạo mã mới trên trang quản lý." if e.status in (400, 404, 410, 422) else f"Máy chủ từ chối: {e}")
    except Exception as e:
        raise SetupError(f"Không kết nối được tới máy chủ {server}: {e}")
    cfg = C.load_config(); cfg.update(server_url=server, pin_sha256=pin, device_id=res["device_id"], child_id=res["child_id"], released=False)
    C.save_config(cfg)
    C.save_secrets({"access_token": res["access_token"], "refresh_token": res["refresh_token"], "policy_key": res["policy_key"]})
    return res


def wait_dns_ready(port: int = 53, timeout: float = 25.0, attempt: float = 2.0) -> bool:
    """Chỉ đổi DNS của máy khi DNS proxy đã trả lời (tránh làm trẻ mất mạng)."""
    from . import dnspacket as P
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(attempt); s.sendto(P.build_query(4242, HEALTH_HOST, P.A), ("127.0.0.1", port))
                data, _ = s.recvfrom(4096)
                if (data[3] & 0x0F) in (0, 3): return True
        except OSError:
            pass
        time.sleep(1)
    return False


def _acl(r: Runner, data: Path) -> None:
    # SID để đúng trên Windows mọi ngôn ngữ. 'Users:RX' không kèm (OI)(CI) chỉ áp dụng cho chính thư mục gốc, KHÔNG lan xuống tệp (secrets.bin…).
    r.run(["icacls", str(data), "/inheritance:r", "/grant:r", f"{SID_SYSTEM}:(OI)(CI)F", f"{SID_ADMINS}:(OI)(CI)F", f"{SID_USERS}:RX"])
    r.run(["icacls", str(data / "public"), "/inheritance:r", "/grant:r", f"{SID_SYSTEM}:(OI)(CI)F", f"{SID_ADMINS}:(OI)(CI)F", f"{SID_USERS}:(OI)(CI)RX"])


def _shortcuts(r: Runner, exe: Path) -> None:
    """Biểu tượng cho trẻ bấm mở trang 'Hôm nay em đã dùng gì' (màn hình Desktop + Start Menu). Ghim lên thanh tác vụ: chuột phải → Pin to taskbar."""
    for folder in (r"C:\Users\Public\Desktop", r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\OpenGuard Kids"):
        ps = (f"New-Item -ItemType Directory -Force -Path '{folder}' | Out-Null; "
              f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{folder}\\{SHORTCUT_NAME}'); "
              f"$s.TargetPath='{exe}'; $s.Arguments='open'; $s.IconLocation='{exe},0'; $s.Description='Xem OpenGuard Kids ghi nhận gì về em'; $s.Save()")
        r.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], check=False)


def install(server: str, pin: str, code: str, *, dns_mode: str = "auto", skip_network: bool = False, observe_only: bool | None = None, firewall: bool = False, runner: Runner | None = None,
            progress: Callable[[str], None] = lambda m: None, src_dir: Path | None = None, enroll: Callable = None) -> None:
    """Cài đặt đầy đủ. Ném SetupError (thông điệp tiếng Việt) nếu có bước thất bại."""
    r = runner or Runner(); enroll = enroll or enroll_device
    if os.name == "nt" and not is_admin():
        raise SetupError("Cần quyền quản trị: bấm chuột phải OGKSetup.exe → Run as administrator.")
    if not server.startswith(("http://", "https://")):
        raise SetupError("Thiếu địa chỉ máy chủ (tệp ogk-server.json cạnh OGKSetup.exe). Hãy tải lại bộ cài từ trang quản lý.")
    code = normalize_code(code)
    data = C.home(); (data / "public").mkdir(parents=True, exist_ok=True)
    try: (data / "STOP").unlink()                      # tệp STOP của lần gỡ khẩn cấp trước (nếu có) sẽ làm agent mới nhả ngay
    except OSError: pass

    progress("1/8 Thiết lập quyền thư mục dữ liệu…"); _acl(r, data)
    progress("2/8 Dừng bản cũ (nếu có)…")
    r.run(["sc.exe", "stop", SERVICE], check=False); r.run(["taskkill", "/F", "/FI", f"PID ne {os.getpid()}", "/IM", EXE_NAME], check=False)
    time.sleep(1) if os.name == "nt" else None
    progress("3/8 Ghép đôi với máy chủ bằng mã của phụ huynh…")
    enroll(server, pin, code)

    progress("4/8 Chép chương trình vào thư mục được bảo vệ…")
    src = src_dir or Path(sys.executable).parent
    if not (src / EXE_NAME).exists():
        raise SetupError(f"Không thấy {EXE_NAME} trong {src}. Hãy chạy từ thư mục đã giải nén (không chạy trực tiếp trong file zip).")
    shutil.copytree(src, app_dir(), dirs_exist_ok=True, ignore=shutil.ignore_patterns("ogk-server.json"))
    r.run(["icacls", str(app_dir()), "/grant", f"{SID_USERS}:(OI)(CI)RX"], check=False)       # Tray (người dùng) chạy được, KHÔNG sửa được
    exe = installed_exe()
    cfg = C.load_config(); cfg["upstream_mode"] = dns_mode; cfg["enforce_network"] = not skip_network
    cfg["enforce_firewall"] = bool(firewall) and not skip_network      # nâng cao, mặc định TẮT (xem THREATMODEL T21)
    # Hai lựa chọn ĐỘC LẬP: observe_only = không khóa máy/không đóng ứng dụng; skip_network = không bật lọc web (DNS/tường lửa).
    # observe_only=None (mặc định, tương thích cũ): theo skip_network. Tổ hợp an toàn để thử lọc web ban đêm: observe_only=True, skip_network=False.
    cfg["observe_only"] = skip_network if observe_only is None else bool(observe_only)
    C.save_config(cfg)

    progress("5/8 Tạo dịch vụ Windows (hiện trong services.msc, không ẩn)…")
    r.run(["sc.exe", "delete", SERVICE], check=False)
    r.run(["sc.exe", "create", SERVICE, "binPath=", f'"{exe}" service-run', "start=", "auto", "DisplayName=", "OpenGuard Kids Agent"])
    r.run(["sc.exe", "description", SERVICE, "Công cụ đồng hành giúp phụ huynh và trẻ thống nhất thời gian dùng máy. Biểu tượng khay hệ thống luôn hiển thị."], check=False)
    r.run(["sc.exe", "failure", SERVICE, "reset=", "86400", "actions=", "restart/5000/restart/5000/restart/30000"], check=False)   # tự dựng lại khi bị tắt
    progress("6/8 Đăng ký biểu tượng khay + lối tắt cho con…")
    r.run(["reg.exe", "add", RUN_KEY, "/v", RUN_VALUE, "/t", "REG_SZ", "/d", f'"{exe}" tray', "/f"])
    register_uninstall_entry(r, exe)                      # hiện trong Settings > Apps > Installed apps, gỡ được bằng trình gỡ của Windows
    _shortcuts(r, exe)
    progress("7/8 Khởi động dịch vụ…")
    r.run(["sc.exe", "start", SERVICE])

    if skip_network:
        progress("8/8 Chế độ thử: KHÔNG đổi DNS/tường lửa" + (" và KHÔNG khóa máy/đóng ứng dụng." if C.load_config().get("observe_only") else ".") + " (lọc web TẮT)")
        return {"network": None}
    progress("8/8 Bật lọc web (đổi DNS + tường lửa): dịch vụ làm ở chế độ nền, có thể mất 1–2 phút…")
    return {"network": wait_network(progress)}


def local_status(timeout: float = 3.0) -> dict | None:
    """Trạng thái agent qua API cục bộ (cùng cách Tray dùng: token ở public\\). None nếu dịch vụ chưa phản hồi."""
    try:
        tok = (C.public_dir() / "local_token").read_text().strip()
        c = http.client.HTTPConnection("127.0.0.1", int(C.load_config().get("local_port", 47600)), timeout=timeout)
        c.request("GET", "/api/status", headers={"X-OGK-Token": tok}); r = c.getresponse(); body = r.read()
        return json.loads(body) if r.status == 200 else None
    except (OSError, ValueError):
        return None


def describe_network(st: dict | None) -> str:
    if st is None: return "Đang chờ dịch vụ khởi động…"
    px, net = st.get("dns_proxy") or {}, st.get("network") or {}
    if not px.get("listening"): return "DNS proxy chưa chạy: " + (px.get("error") or "đang khởi động…")
    if net.get("phase") == "degraded": return "⚠ " + (net.get("error") or "Bộ lọc web tạm tắt để giữ Internet.")
    if net.get("error"): return "Chưa bật xong: " + net["error"] + " (dịch vụ sẽ tự thử lại)"
    todo = [n for n, k in (("DNS máy", "dns"), ("tường lửa", "firewall")) if not net.get(k) and (k == "dns" or st.get("enforce_firewall"))]
    return "Đang bật " + " và ".join(todo) + "…" if todo else "Đang kiểm tra…"


def wait_network(progress: Callable[[str], None] = lambda m: None, timeout: float = 120.0, poll: float = 2.0, status_fn: Callable = None,
                 sleep: Callable = time.sleep, clock: Callable = time.monotonic) -> dict:
    """Theo dõi (KHÔNG tự thực hiện) việc dịch vụ bật lọc web. Không bao giờ ném lỗi/treo quá `timeout`: kết thúc với {'ok': bool, 'error': ...}.
    Trước đây bộ cài tự chạy các lệnh PowerShell nặng trong cửa sổ giao diện nên đứng ở bước 8/8."""
    status_fn = status_fn or local_status
    deadline, last = clock() + timeout, ""
    while True:
        st = status_fn(); net = (st or {}).get("network") or {}
        if net.get("phase") == "ok":
            progress("   ✓ Lọc web đã bật: DNS của máy = 127.0.0.1" + (" và tường lửa đã chặn DNS ngoài." if net.get("firewall") else "."))
            return {"ok": True, "error": ""}
        msg = describe_network(st)
        if msg != last: progress("   " + msg); last = msg
        if clock() >= deadline: break
        sleep(poll)
    return {"ok": False, "error": last or "hết thời gian chờ"}


def diagnose(runner: Runner | None = None) -> list[dict]:
    """Chẩn đoán bộ lọc web: trả về danh sách {name, ok, detail}. Dùng cho nút 'Kiểm tra bộ lọc web' và lệnh `diag`."""
    r = runner or Runner(); out: list[dict] = []
    def add(name, ok, detail=""): out.append({"name": name, "ok": ok, "detail": detail})
    cfg = C.load_config()
    add("Đã ghép đôi với máy chủ", bool(cfg.get("device_id")), cfg.get("server_url", ""))
    add("Chế độ cưỡng chế", True, ("Chỉ quan sát: KHÔNG khóa máy/đóng ứng dụng" if cfg.get("observe_only") else "Đầy đủ (có khóa máy/đóng ứng dụng với tài khoản thường)") + (" · lọc web BẬT" if cfg.get("enforce_network") else " · lọc web TẮT (đã chọn 'Không bật lọc web')"))
    if os.name == "nt":
        q = r.run(["sc.exe", "query", SERVICE], check=False)
        add("Dịch vụ OpenGuardKids đang chạy", "RUNNING" in (q.stdout or ""), (q.stdout or "").strip().splitlines()[-1] if q.stdout else "không thấy dịch vụ")
    st = local_status()
    add("Agent phản hồi (API cục bộ)", st is not None, "" if st else "dịch vụ chưa chạy hoặc chưa tạo token")
    if st:
        px, net = st.get("dns_proxy") or {}, st.get("network") or {}
        add(f"DNS proxy lắng nghe 127.0.0.1:{px.get('port', 53)}", bool(px.get("listening")), px.get("error", ""))
        add("Máy đã chuyển DNS sang 127.0.0.1", bool(net.get("dns")), net.get("error", "") if not net.get("dns") else "")
        if cfg.get("enforce_firewall"):
            add("Tường lửa chặn DNS ngoài (4 luật, tùy chọn nâng cao)", bool(net.get("firewall")), "" if net.get("firewall") else net.get("error", ""))
        else:
            add("Tường lửa chặn DNS ngoài (tùy chọn nâng cao)", True, "ĐANG TẮT (mặc định, để không có nguy cơ làm mất Internet)")
        if net.get("phase") == "degraded":
            add("Cầu dao an toàn", False, net.get("error", ""))
        add("Chính sách trình duyệt (tắt DNS-over-HTTPS)", bool(net.get("browser")), "Đóng và mở lại trình duyệt để có hiệu lực")
        up = st.get("upstream") or {}
        if up:
            e = up.get("errors") or {}
            add(f"Upstream DNS đang dùng: {up.get('active') or 'CHƯA có đường nào hoạt động'} (chế độ {up.get('mode')})", bool(up.get("active")),
                " | ".join(x for x in (("DoH: " + e["doh"]) if e.get("doh") else "", ("UDP: " + e["udp"]) if e.get("udp") else "", "DNS gốc của máy: " + ", ".join(up.get("system_servers") or ["(chưa đọc được)"])) if x))
        port = int(px.get("port", 53))
        fb, ok_host = _probe("facebook.com", port), _probe(HEALTH_HOST, port)
        add("Lọc web theo luật hiện tại: facebook.com", "lỗi" not in fb and "không trả lời" not in fb, fb)
        add(f"Phân giải DNS thông thường: {HEALTH_HOST}", "CHO PHÉP" in ok_host, ok_host)
        add("DNS proxy cũng nghe ở IPv6 [::1]", True, "CÓ" if px.get("listening6") else "KHÔNG (máy tắt IPv6 hoặc cổng bị chiếm) – chỉ lọc được DNS IPv4")
        # Phép thử THẬT qua hệ điều hành (đúng đường đi của trình duyệt). Nếu proxy báo BỊ CHẶN mà Windows vẫn trả địa chỉ => Windows đang bỏ qua bộ lọc
        # (DNS IPv6 do router cấp, cache DNS, card mạng chưa đổi DNS…). Đây là phép thử mà trước đây thiếu: proxy tự trả lời đúng nhưng trình duyệt không đi qua proxy.
        if "BỊ CHẶN" in fb:
            ips = _os_resolve("facebook.com")
            add("Windows có tôn trọng bộ lọc không (facebook.com phải KHÔNG phân giải được)", not ips,
                "đúng: Windows không phân giải được" if not ips else "SAI: Windows vẫn phân giải ra " + ", ".join(ips[:3]) + " => bộ lọc bị bỏ qua. Chạy ipconfig /flushdns, đóng mở lại trình duyệt, kiểm tra mục 'DNS của từng card mạng' bên dưới (phải chỉ có 127.0.0.1 / ::1).")
        if os.name == "nt":
            try:
                from . import netenforce as N
                add("DNS của từng card mạng (phải là 127.0.0.1 và ::1)", True, " | ".join(N.list_dns_servers()) or "(không đọc được)")
            except Exception as e:
                add("DNS của từng card mạng", True, f"không đọc được: {e}")
        add("Trạng thái cưỡng chế", True, f"{st.get('state')} (tài khoản quản trị đang đăng nhập => 'exempt': không khóa máy nhưng VẪN lọc web)")
    if os.name == "nt":
        n = r.run(["netstat", "-ano", "-p", "UDP"], check=False)
        lines = [l.strip() for l in (n.stdout or "").splitlines() if ":53 " in l]
        add("Ai đang giữ cổng 53/UDP", True, " | ".join(lines[:4]) or "(không thấy)")
    return out


def _os_resolve(name: str) -> list[str]:
    """Hỏi hệ điều hành (cùng đường đi với trình duyệt) tên miền `name`. Trả [] nếu không phân giải được."""
    try:
        return sorted({a[4][0] for a in socket.getaddrinfo(name, 443, type=socket.SOCK_STREAM)})
    except OSError:
        return []


def _probe(name: str, port: int) -> str:
    from . import dnspacket as P
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(3); s.sendto(P.build_query(777, name, P.A), ("127.0.0.1", port)); d, _ = s.recvfrom(4096)
        return {0: f"{name} -> CHO PHÉP (có trả lời)", 3: f"{name} -> BỊ CHẶN (NXDOMAIN)", 2: f"{name} -> lỗi upstream (SERVFAIL)"}.get(d[3] & 15, f"{name} -> rcode {d[3] & 15}")
    except OSError as e:
        return f"{name} -> không trả lời ({e})"


def format_diag(items: list[dict]) -> str:
    return "\n".join(f"[{'OK ' if i['ok'] else 'LOI'}] {i['name']}" + (f"\n        {i['detail']}" if i["detail"] else "") for i in items)


def register_uninstall_entry(r: Runner, exe: Path) -> None:
    """Đăng ký 'OpenGuard Kids' trong danh sách ứng dụng đã cài của Windows. Nút Uninstall chạy OGKSetup.exe: màn hình quản lý (có gỡ bằng mật khẩu phụ huynh,
    hoặc bằng quyền quản trị Windows khi máy chủ không còn). Trước đây không có mục này nên người dùng phải kết thúc tiến trình và xóa tay."""
    from . import __version__
    for name, typ, val in (("DisplayName", "REG_SZ", "OpenGuard Kids"), ("Publisher", "REG_SZ", "OpenGuard Kids (đồ án Mạng máy tính)"), ("DisplayVersion", "REG_SZ", __version__),
                           ("InstallLocation", "REG_SZ", str(exe.parent)), ("DisplayIcon", "REG_SZ", f"{exe},0"), ("UninstallString", "REG_SZ", f'"{exe}"'),
                           ("NoModify", "REG_DWORD", "1"), ("NoRepair", "REG_DWORD", "1")):
        r.run(["reg.exe", "add", UNINSTALL_KEY, "/v", name, "/t", typ, "/d", val, "/f"], check=False)


def release_system(runner: Runner | None = None) -> None:
    """Trả máy về bình thường: DNS, tường lửa, chính sách trình duyệt, tự khởi động, lối tắt. Dùng khi gỡ cài đặt và khi bị gỡ từ xa."""
    if os.name != "nt" and runner is None:
        return                                                     # Linux/Codespaces (chế độ thử): không có gì để trả lại
    r = runner or Runner()
    try:
        from . import netenforce as N
        N.restore_dns(); N.remove_dns_firewall(); N.restore_browser_doh_policies()
    except Exception as e:
        log.warning("khôi phục mạng: %s", e)
    r.run(["reg.exe", "delete", RUN_KEY, "/v", RUN_VALUE, "/f"], check=False)
    r.run(["reg.exe", "delete", UNINSTALL_KEY, "/f"], check=False)
    r.run(["sc.exe", "config", SERVICE, "start=", "disabled"], check=False)
    for f in (rf"C:\Users\Public\Desktop\{SHORTCUT_NAME}", rf"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\OpenGuard Kids\{SHORTCUT_NAME}"):
        try: os.remove(f)
        except OSError: pass
    try: os.rmdir(r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\OpenGuard Kids")      # thư mục Start Menu còn trống: xóa luôn, không để lại mục rỗng
    except OSError: pass


def uninstall(email: str, password: str, *, force: bool = False, remove_data: bool = False, runner: Runner | None = None,
              progress: Callable[[str], None] = lambda m: None) -> None:
    """Gỡ cài đặt hợp pháp: phụ huynh nhập email + mật khẩu (xác thực với máy chủ, có ghi sự kiện). -force chỉ khi máy chủ không còn."""
    r = runner or Runner()
    if os.name == "nt" and not is_admin():
        raise SetupError("Cần quyền quản trị để gỡ cài đặt.")
    if not force:
        from .sync import ApiClient, ApiError
        cfg, sec = C.load_config(), C.load_secrets()
        progress("Xác thực phụ huynh với máy chủ…")
        try: ApiClient(cfg["server_url"], cfg["pin_sha256"], sec).uninstall_auth(email, password)
        except ApiError as e: raise SetupError("Email hoặc mật khẩu phụ huynh không đúng." if e.status in (401, 403) else f"Máy chủ từ chối: {e}")
        except Exception as e: raise ServerUnreachable(f"Không kết nối được máy chủ ({e}). Nếu máy chủ không còn, có thể gỡ bằng quyền quản trị Windows.")
    else:
        with open(C.home() / "agent.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%F %T')} gỡ cài đặt cưỡng bức bởi {getpass.getuser()}\n")
    progress("Trả DNS, tường lửa và chính sách trình duyệt về như cũ…")
    release_system(r)
    progress("Gỡ dịch vụ…")
    r.run(["sc.exe", "stop", SERVICE], check=False); r.run(["sc.exe", "delete", SERVICE], check=False)
    r.run(["taskkill", "/F", "/FI", f"PID ne {os.getpid()}", "/IM", EXE_NAME], check=False)
    cfg = C.load_config(); cfg.update(released=True, enforce_network=False, device_id=0); C.save_config(cfg)
    if remove_data:
        _remove_data_dir(r)


def _remove_data_dir(r: Runner, immediate: bool = True, kill_tray: bool = False) -> None:
    """Xóa C:\\ProgramData\\OpenGuardKids. Tệp đang chạy (OGKSetup.exe trong app\\) không tự xóa được: xóa phần còn lại ngay, rồi để một tệp .cmd chạy ngầm
    THỬ LẠI (tối đa ~2 phút) cho tới khi xóa hết sau khi chương trình thoát. Bản cũ chỉ thử MỘT lần sau 3 giây nên thường còn sót tệp."""
    data = C.home()
    if immediate: shutil.rmtree(data, ignore_errors=True)         # khi agent còn chạy (immediate=False) không xóa ngay: các luồng còn lại sẽ tạo lại thư mục
    if (not immediate or data.exists()) and os.name == "nt":
        script = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Temp" / "ogk-cleanup.cmd"
        script.write_text("\r\n".join([
            "@echo off", "set N=0", ":loop", *(["taskkill /F /IM " + EXE_NAME + " >nul 2>&1"] if kill_tray else []), f'rmdir /s /q "{data}" >nul 2>&1', f'if not exist "{data}" goto done', "set /a N+=1", "if %N% geq 40 goto done",
            "ping -n 4 127.0.0.1 >nul", "goto loop", ":done", f"sc.exe delete {SERVICE} >nul 2>&1", 'del "%~f0" >nul 2>&1', ""]), encoding="ascii", errors="replace")
        subprocess.Popen(["cmd", "/c", str(script)], creationflags=0x08000008, close_fds=True)   # DETACHED_PROCESS | CREATE_NO_WINDOW


def remove_after_release() -> None:
    """Sau khi phụ huynh gỡ máy trên dashboard: ngoài việc trả DNS/tường lửa (release_system), GỠ HẲN dịch vụ và xóa chương trình + dữ liệu trong ProgramData
    (bản cũ chỉ tắt dịch vụ và để lại cả thư mục, người dùng phải xóa tay, lối tắt trên màn hình báo 'không tìm thấy' và hỏi xóa)."""
    if os.name != "nt": return
    r = Runner()
    r.run(["sc.exe", "delete", SERVICE], check=False)               # đánh dấu xóa; hoàn tất khi dịch vụ dừng (ngay sau khi agent thoát)
    _remove_data_dir(r, immediate=False, kill_tray=True)           # tệp .cmd chạy ngầm: diệt Tray còn sót rồi xóa thư mục khi dịch vụ đã dừng


def cleanup_machine(runner: Runner | None = None, progress: Callable[[str], None] = lambda m: None) -> None:
    """DỌN SẠCH MÁY khi máy chủ không còn hoặc đã xóa tay: chỉ cần quyền quản trị Windows (KHÔNG cần mật khẩu phụ huynh; trẻ dùng tài khoản thường không làm được).
    Trả DNS/tường lửa/chính sách trình duyệt, gỡ dịch vụ + mục Run + mục gỡ cài đặt + lối tắt, kết thúc tiến trình, xóa dữ liệu."""
    r = runner or Runner()
    if os.name == "nt" and not is_admin():
        raise SetupError("Cần quyền quản trị Windows để dọn máy.")
    progress("Trả DNS, tường lửa và chính sách trình duyệt…")
    release_system(r)
    r.run(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={FW_RULE}"], check=False)
    progress("Gỡ dịch vụ và kết thúc tiến trình…")
    r.run(["sc.exe", "stop", SERVICE], check=False); r.run(["sc.exe", "delete", SERVICE], check=False)
    r.run(["taskkill", "/F", "/FI", f"PID ne {os.getpid()}", "/IM", EXE_NAME], check=False)
    try:
        with open(C.home() / "agent.log", "a", encoding="utf-8") as f: f.write(f"{time.strftime('%F %T')} dọn máy bởi {getpass.getuser()}\n")
    except OSError: pass
    progress("Xóa dữ liệu…")
    _remove_data_dir(r)


def open_child_page(page: str = "") -> bool:
    """Mở trang của trẻ trong trình duyệt (dùng cho lối tắt trên Desktop/Start Menu và biểu tượng khay)."""
    import webbrowser
    try:
        tok = (C.public_dir() / "local_token").read_text().strip()
    except OSError:
        return False
    webbrowser.open(f"http://127.0.0.1:{C.tray_port()}/{page}?t={tok}")
    return True
