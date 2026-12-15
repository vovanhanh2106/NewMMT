"""Đóng gói bộ cài đặt cho máy của trẻ: server trả về MỘT file zip, giải nén rồi bấm OGKSetup.exe (hoặc CAI_DAT.bat).

Hai chế độ:
  exe     có sẵn `installer/dist/OGKSetup-win64.zip` (do GitHub Actions hoặc agent\\installer\\build_exe.bat dựng trên Windows)
          -> chép nguyên zip đó rồi thêm `ogk-server.json` cạnh OGKSetup.exe (không nén lại nên nhanh).
  source  chưa có bản .exe -> gói mã nguồn agent + common + CAI_DAT.bat (cần Python 3.11+ trên máy trẻ; Python cài theo người dùng cũng được, script tự sao chép).

ogk-server.json chỉ chứa địa chỉ máy chủ và mã ghim chứng chỉ (nếu có) – KHÔNG chứa bí mật. Mã ghép 8 ký tự do phụ huynh nhập vào cửa sổ cài đặt."""
from __future__ import annotations
import io, json, re, zipfile
from pathlib import Path

PREBUILT = "OGKSetup-win64.zip"
URL_RE = re.compile(r"^https?://[A-Za-z0-9.\-]+(:\d{1,5})?$")
PIN_RE = re.compile(r"^[0-9a-f]{64}$")
SKIP_PARTS = {"__pycache__", "tests", "build", "dist", "installer", ".pytest_cache"}


def installer_info(installer_dir: Path) -> dict:
    f = installer_dir / PREBUILT
    return {"mode": "exe" if f.is_file() else "source", "exe_ready": f.is_file(),
            "exe_size": f.stat().st_size if f.is_file() else 0}


def _check(url: str, pin: str) -> None:
    if not URL_RE.match(url):
        raise ValueError("Địa chỉ máy chủ không hợp lệ")
    if pin and not PIN_RE.match(pin):
        raise ValueError("Mã ghim không hợp lệ")


def _iter_files(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_PARTS) and not p.name.endswith((".pyc", ".egg-info")) and ".egg-info" not in str(p):
            yield p


CLEANUP_BAT = r"""@echo off
rem GO SACH OpenGuard Kids: dung khi may chu khong con, da xoa tay, hoac may bi mat mang. Tu xin quyen quan tri.
net session >nul 2>&1
if errorlevel 1 goto elevate
goto run
:elevate
echo Dang xin quyen quan tri...
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
exit /b
:run
echo === 1/4 Tra DNS, tuong lua va chinh sach trinh duyet ===
powershell -NoProfile -Command "Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses -ErrorAction SilentlyContinue }"
powershell -NoProfile -Command "Remove-NetFirewallRule -DisplayName 'OGK-Block-DNS' -ErrorAction SilentlyContinue"
netsh advfirewall firewall delete rule name="OGK-Block-DNS" >nul 2>&1
reg delete "HKLM\Software\Policies\Google\Chrome" /v DnsOverHttpsMode /f >nul 2>&1
reg delete "HKLM\Software\Policies\Microsoft\Edge" /v DnsOverHttpsMode /f >nul 2>&1
echo === 2/4 Go dich vu va ket thuc tien trinh ===
sc stop OpenGuardKids >nul 2>&1
sc delete OpenGuardKids >nul 2>&1
taskkill /F /IM OGKSetup.exe >nul 2>&1
echo === 3/4 Go muc tu khoi dong, muc go cai dat, loi tat ===
reg delete "HKLM\Software\Microsoft\Windows\CurrentVersion\Run" /v OpenGuardKidsTray /f >nul 2>&1
reg delete "HKLM\Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenGuardKids" /f >nul 2>&1
powershell -NoProfile -Command "Get-ChildItem 'C:\Users\Public\Desktop' -Filter '*nay em*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue"
rmdir /s /q "C:\ProgramData\Microsoft\Windows\Start Menu\Programs\OpenGuard Kids" >nul 2>&1
echo === 4/4 Xoa bo nho dem DNS va du lieu ===
ipconfig /flushdns >nul 2>&1
rmdir /s /q "C:\ProgramData\OpenGuardKids" >nul 2>&1
echo.
echo === XONG. Neu van mat mang: khoi dong lai may. Kiem tra DNS: ipconfig /all ===
pause
"""


HUONG_DAN = """OpenGuard Kids - cai dat tren may cua tre
==========================================
1. Giai nen file zip nay (chuot phai > Extract All).
2. Bam dup {launcher}  (chon Yes khi Windows hoi quyen quan tri).
3. Nhap MA GHEP 8 ky tu lay tu trang quan ly (muc Thiet bi > Them thiet bi), tich dong y, bam Cai dat.
4. Doi khoang 1 phut: bieu tuong OGK hien o khay he thong (goc phai thanh tac vu).

Quan trong: chi cai khi con ban biet va dong y. Phan mem khong an minh, khong doc tin nhan, khong chup man hinh.
Go cai dat: Settings > Apps > OpenGuard Kids > Uninstall, hoac mo lai chuong trinh va nhap mat khau phu huynh.
May chu khong con / bi ket mang: bam dup GO_SACH_MAY.bat (can quyen quan tri Windows).
"""


def build_zip(installer_dir: Path, repo_root: Path, server_url: str, pin: str, version: str = "1.2.0") -> tuple[bytes, str]:
    """Trả về (nội dung zip, chế độ). Ném ValueError nếu địa chỉ/pin không hợp lệ."""
    _check(server_url, pin)
    cfg = json.dumps({"server_url": server_url, "pin": pin, "version": version}, indent=2)
    pre = installer_dir / PREBUILT
    if pre.is_file():
        buf = io.BytesIO(pre.read_bytes())
        with zipfile.ZipFile(buf) as z:
            exe = next((n for n in z.namelist() if n.endswith("OGKSetup.exe")), None)
        folder = exe[: -len("OGKSetup.exe")] if exe else "OGKSetup/"
        with zipfile.ZipFile(buf, "a", zipfile.ZIP_DEFLATED) as z:
            z.writestr(folder + "ogk-server.json", cfg)
            z.writestr(folder + "HUONG_DAN.txt", HUONG_DAN.format(launcher="OGKSetup.exe"))
            z.writestr(folder + "GO_SACH_MAY.bat", CLEANUP_BAT.replace("\n", "\r\n"))
        return buf.getvalue(), "exe"

    top = "OpenGuardKids-Setup/"
    # CHI DUNG ASCII trong .bat: console cmd (font raster) hien thi tieng Viet co dau bi vo.
    bat = (
        "@echo off\r\ncd /d \"%~dp0\"\r\n"
        "net session >nul 2>&1\r\nif errorlevel 1 goto elevate\r\ngoto run\r\n"
        ":elevate\r\necho Dang xin quyen quan tri...\r\n"
        "powershell -NoProfile -Command \"Start-Process -FilePath '%~f0' -Verb RunAs\"\r\nexit /b\r\n"
        ":run\r\necho === OpenGuard Kids - cai dat ===\r\n"
        "set /p CODE=Nhap MA GHEP 8 ky tu lay tu trang quan ly: \r\n"
        f"powershell -NoProfile -ExecutionPolicy Bypass -File \"%~dp0agent\\install_windows.ps1\" -Server {server_url} "
        + (f"-Pin {pin} " if pin else "") + "-Code %CODE%\r\n"
        "if errorlevel 1 goto fail\r\n"
        "echo.\r\necho === CAI DAT XONG. Doi khoang 1 phut de thay bieu tuong OGK o goc phai thanh tac vu. ===\r\ngoto end\r\n"
        ":fail\r\necho.\r\necho === CAI DAT CHUA THANH CONG. Doc dong LOI mau do o tren. ===\r\n"
        "echo Neu loi lien quan Python: dung ban OGKSetup.exe (khong can Python) - xem trang Thiet bi tren trang quan ly.\r\n"
        ":end\r\npause\r\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for sub in ("agent", "common"):
            for f in _iter_files(repo_root / sub):
                z.write(f, top + f.relative_to(repo_root).as_posix())
        z.writestr(top + "ogk-server.json", cfg)
        z.writestr(top + "CAI_DAT.bat", bat)
        z.writestr(top + "GO_SACH_MAY.bat", CLEANUP_BAT.replace("\n", "\r\n"))
        z.writestr(top + "HUONG_DAN.txt", HUONG_DAN.format(launcher="CAI_DAT.bat") +
                   "\nBan nay can Python 3.11+ (python.org, tick 'Add python.exe to PATH'). Python cai 'chi cho toi' cung duoc: script tu sao chep sang thu muc duoc bao ve.\n"
                   "Khong co Python? Dung ban OGKSetup.exe (khong can Python): xem trang Thiet bi tren trang quan ly.\n")
    return buf.getvalue(), "source"
