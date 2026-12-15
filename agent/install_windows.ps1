# OpenGuard Kids - cai dat agent tren may Windows cua tre (BAN DUNG SCRIPT - khong can OGKSetup.exe).
# Chay bang PowerShell "Run as Administrator" (hoac bam dup CAI_DAT.bat trong bo cai tai tu trang quan ly):
#   .\agent\install_windows.ps1 -Server https://192.168.1.25:8443 -Pin <MA GHIM> -Code <MA GHEP>
#   (may chu co chung chi CA that, vi du Codespaces: bo -Pin)
# Dieu kien: Windows 10/11 x64; Python 3.11+ tu python.org (tick "Add python.exe to PATH"); tai khoan cua tre KHONG thuoc nhom Administrators.
# Python cai "chi cho toi" (thu muc nguoi dung) la binh thuong: script tu sao chep Python sang thu muc duoc bao ve.
# LUU Y: file nay chi dung ky tu ASCII (khong dau) vi console Windows (cmd, font raster) hien thi tieng Viet co dau bi vo.
param(
  [Parameter(Mandatory)][string]$Server,
  [Parameter(Mandatory)][string]$Code,
  [string]$Pin = "",
  [ValidateSet("auto", "doh", "udp")][string]$DnsMode = "auto",   # auto: thu DoH, tu lui ve DNS goc cua may (khuyen nghi) | doh: chi DoH | udp: DNS thuong
  [switch]$Firewall,                                      # NANG CAO: them luat tuong lua chan DNS ngoai (mac dinh TAT vi co the gay loi mang)
  [switch]$ObserveOnly,                                   # KHONG khoa may / KHONG dong ung dung nhung VAN loc web (che do an toan de thu ban dem)
  [switch]$SkipNetwork                                    # CHE DO THU: chi cai dich vu + Tray; KHONG doi DNS/tuong lua, KHONG khoa may, KHONG dong ung dung
)
$ErrorActionPreference = "Stop"
function Step($m) { Write-Host "`n==> $m" -ForegroundColor Cyan }
function Run($exe, $argList) { & $exe @argList; if ($LASTEXITCODE -ne 0) { throw "Lenh that bai (ma $LASTEXITCODE): $exe $($argList -join ' ')" } }

try {
  if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Can chay PowerShell bang 'Run as Administrator'." }
  $repo = Split-Path -Parent $PSScriptRoot
  if (-not (Test-Path "$repo\common\pyproject.toml") -or -not (Test-Path "$PSScriptRoot\pyproject.toml")) { throw "Khong thay thu muc common\ hoac agent\ canh script. Hay giai nen DAY DU file zip roi chay lai (khong chay trong file zip)." }

  Step "Kiem tra Python"
  $ver = $null
  try { $ver = (& python -c "import sys; print('%d.%d' % sys.version_info[:2])") 2>$null } catch { }
  if (-not $ver) { throw "Khong chay duoc lenh 'python'. Cai Python 3.11+ tu python.org (tick 'Add python.exe to PATH'), mo lai cua so lenh roi chay lai. HOAC dung ban OGKSetup.exe (khong can Python)." }
  if ([version]$ver -lt [version]"3.11") { throw "Python $ver qua cu, can 3.11 tro len. Tai ban moi tai python.org. HOAC dung ban OGKSetup.exe (khong can Python)." }
  $base = (& python -c "import sys; print(sys.base_prefix)")
  if ($base -match "\\WindowsApps\\") { throw "Python tu Microsoft Store khong dung duoc cho dich vu he thong. Cai Python tu python.org. HOAC dung ban OGKSetup.exe (khong can Python)." }
  $copyPython = $false
  if ($base -match "\\Users\\") {
    $copyPython = $true
    Write-Host "Python dang cai theo nguoi dung ($base)." -ForegroundColor Yellow
    Write-Host "Dich vu he thong (SYSTEM) va tai khoan cua tre khong chay duoc Python o do, nen script se SAO CHEP Python sang thu muc duoc bao ve (mat khoang 1-2 phut)." -ForegroundColor Yellow
  }

  Step "Tao thu muc du lieu + phan quyen (ACL)"
  $data = Join-Path $env:ProgramData "OpenGuardKids"
  New-Item -ItemType Directory -Force "$data", "$data\public" | Out-Null
  # SID de dung tren Windows moi ngon ngu: S-1-5-18 = SYSTEM, S-1-5-32-544 = Administrators, S-1-5-32-545 = Users.
  # Goc: chi SYSTEM + Administrators doc/ghi => tre KHONG doc duoc secrets.bin (khoa HMAC chinh sach, token) va agent.db.
  # 'Users:RX' khong kem (OI)(CI) chi ap dung cho chinh thu muc goc, KHONG lan xuong tep ben trong.
  icacls $data /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-32-545:RX" | Out-Null
  # public\: Tray (quyen nguoi dung) chi doc duoc local_token va tray.json
  icacls "$data\public" /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX" | Out-Null

  Step "Tao moi truong Python rieng va cai ma (ban sao KHONG sua duoc boi tai khoan cua tre)"
  $pyExe = "python"
  if ($copyPython) {
    $pyCopy = Join-Path $data "python"
    if (Test-Path $pyCopy) { Remove-Item -Recurse -Force $pyCopy }
    robocopy $base $pyCopy /E /NFL /NDL /NJH /NJS /NP /XD __pycache__ | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Khong sao chep duoc Python (robocopy ma $LASTEXITCODE)." }
    icacls $pyCopy /grant "*S-1-5-32-545:(OI)(CI)RX" | Out-Null     # Tray chay bang pythonw trong venv => Users can quyen doc + thuc thi
    $pyExe = "$pyCopy\python.exe"
    if (-not (Test-Path $pyExe)) { throw "Sao chep Python that bai: khong thay $pyExe" }
  }
  Run $pyExe @("-m", "venv", "$data\venv")
  icacls "$data\venv" /grant "*S-1-5-32-545:(OI)(CI)RX" | Out-Null   # Users chi doc + thuc thi, KHONG co quyen ghi
  $py = "$data\venv\Scripts\python.exe"; $pyw = "$data\venv\Scripts\pythonw.exe"
  Run $py @("-m", "pip", "install", "--quiet", "--upgrade", "pip")
  Run $py @("-m", "pip", "install", "--quiet", "$repo\common")
  Run $py @("-m", "pip", "install", "--quiet", "$PSScriptRoot")
  try { & $py "$data\venv\Scripts\pywin32_postinstall.py" -install | Out-Null } catch { Write-Warning "pywin32_postinstall: $_ (bo qua neu dich vu khoi dong binh thuong)" }

  Step "Ghep doi voi may chu bang ma cua phu huynh (ghi nhan su dong y - Nghi dinh 13/2023/ND-CP)"
  Push-Location $data      # tranh nap nham ma nguon tu thu muc dang dung
  try {
    $enroll = @("-m", "ogk_agent", "enroll", "--server", $Server, "--code", $Code); if ($Pin) { $enroll += @("--pin", $Pin) }
    Run $py $enroll
    Run $py @("-m", "ogk_agent", "config", "set", "upstream_mode", $DnsMode)
    if (-not $SkipNetwork) { Run $py @("-m", "ogk_agent", "config", "set", "enforce_network", "true") }
    if ($Firewall -and -not $SkipNetwork) { Run $py @("-m", "ogk_agent", "config", "set", "enforce_firewall", "true") }
    if ($SkipNetwork -or $ObserveOnly) { Run $py @("-m", "ogk_agent", "config", "set", "observe_only", "true") }      # che do thu: khong khoa may, khong dong ung dung
  } finally { Pop-Location }

  Step "Cai dich vu Windows (hien trong services.msc, KHONG an)"
  Push-Location $data
  try { Run $py @("-m", "ogk_agent", "service", "install") } finally { Pop-Location }
  sc.exe config OpenGuardKids start= auto | Out-Null
  sc.exe failure OpenGuardKids reset= 86400 actions= restart/5000/restart/5000/restart/30000 | Out-Null    # tu khoi dong lai khi bi ket thuc
  Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -Value "`"$pyw`" -m ogk_agent tray"   # Tray hien ro khi tre dang nhap
  Start-Service OpenGuardKids

  if ($SkipNetwork) {
    Write-Host "`nDa cai dich vu + Tray o CHE DO THU (-SkipNetwork): chua loc web, chua khoa may, chua dong ung dung." -ForegroundColor Yellow
  } else {
    Step "Bat loc web (DNS + tuong lua): dich vu lam o che do nen, co the mat 1-2 phut"
    $ok = $false
    for ($i = 0; $i -lt 60 -and -not $ok; $i++) {
      Start-Sleep -Seconds 2
      $dnsOk = [bool](Get-DnsClientServerAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.ServerAddresses -contains "127.0.0.1" })
      $fwOk = (-not $Firewall) -or (@(Get-NetFirewallRule -DisplayName "OGK-Block-DNS" -ErrorAction SilentlyContinue).Count -ge 4)
      if ($dnsOk -and $fwOk) { $ok = $true }
    }
    if ($ok) { Write-Host "Da bat loc web: DNS cua may = 127.0.0.1. Hay DONG va MO LAI trinh duyet (va chay ipconfig /flushdns bang quyen quan tri)."  -ForegroundColor Green }
    else { Write-Warning ("Loc web chua bat xong sau 2 phut. Dich vu se tu thu lai. Chay lenh nay de xem nguyen nhan: " + $py + " -m ogk_agent diag") }
  }
  Write-Host "`nDA CAI DAT XONG." -ForegroundColor Green
  Write-Host "Hay bao cho con biet: bieu tuong OGK o khay he thong (goc phai thanh tac vu) cho em xem chuong trinh ghi nhan gi. Doi toi da ~1 phut hoac dang xuat/dang nhap lai tai khoan cua tre de bieu tuong hien."
  Write-Host "Go cai dat: .\agent\uninstall_windows.ps1   (can mat khau phu huynh)"
} catch {
  Write-Host "`nLOI: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Chua cai xong. Doc dong LOI o tren; xem huong dan: docs/huong-dan/01_PHU_HUYNH.md (muc 'Gap su co')." -ForegroundColor Red
  exit 1
}
