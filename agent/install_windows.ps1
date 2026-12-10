# OpenGuard Kids - cài đặt agent trên máy Windows của trẻ.
# Chạy bằng PowerShell "Run as Administrator", đứng ở bất kỳ thư mục nào:
#   .\agent\install_windows.ps1 -Server https://192.168.1.25:8443 -Pin <MÃ GHIM> -Code <MÃ GHÉP>
#   (máy chủ có chứng chỉ CA thật, ví dụ Codespaces: bỏ -Pin)
# Điều kiện: Windows 10/11 x64; Python 3.11+ cài cho TẤT CẢ người dùng; tài khoản của trẻ KHÔNG thuộc nhóm Administrators;
#            trẻ đã được thông báo và đồng ý đồng hành (việc ghép đôi = ghi nhận sự đồng ý của phụ huynh).
param(
  [Parameter(Mandatory)][string]$Server,
  [Parameter(Mandatory)][string]$Code,
  [string]$Pin = "",
  [ValidateSet("doh", "udp")][string]$DnsMode = "doh",   # doh: chặn MỌI cổng 53 ra ngoài (khuyến nghị) | udp: chừa máy chủ upstream
  [switch]$SkipNetwork                                    # chỉ cài dịch vụ + Tray, KHÔNG đổi DNS/firewall (để thử nhẹ)
)
$ErrorActionPreference = "Stop"
function Step($m) { Write-Host "`n==> $m" -ForegroundColor Cyan }
function Run($exe, $argList) { & $exe @argList; if ($LASTEXITCODE -ne 0) { throw "Lệnh thất bại ($LASTEXITCODE): $exe $($argList -join ' ')" } }

if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Cần chạy PowerShell bằng 'Run as Administrator'." }
$repo = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$repo\common\pyproject.toml") -or -not (Test-Path "$PSScriptRoot\pyproject.toml")) { throw "Không thấy thư mục common/ hoặc agent/ cạnh script. Hãy chạy script trong bản sao đầy đủ của dự án." }

Step "Kiểm tra Python"
$ver = (& python -c "import sys; print('%d.%d' % sys.version_info[:2])") 2>$null
if (-not $ver -or [version]$ver -lt [version]"3.11") { throw "Cần Python 3.11 trở lên trong PATH (python --version). Tải tại python.org, chọn 'Install for all users'." }
$base = (& python -c "import sys; print(sys.base_prefix)")
if ($base -match "\\Users\\") { throw "Python đang cài trong thư mục người dùng ($base). Dịch vụ (SYSTEM) và tài khoản của trẻ sẽ không chạy được. Gỡ rồi cài lại với tùy chọn 'Install for all users'." }

Step "Tạo thư mục dữ liệu + phân quyền (ACL)"
$data = Join-Path $env:ProgramData "OpenGuardKids"
New-Item -ItemType Directory -Force "$data", "$data\public" | Out-Null
# (dùng SID để đúng trên Windows mọi ngôn ngữ: S-1-5-18=SYSTEM, S-1-5-32-544=Administrators, S-1-5-32-545=Users)
# Gốc: chỉ SYSTEM + Administrators đọc/ghi => trẻ KHÔNG đọc được secrets.bin (khoá HMAC chính sách, token) và agent.db.
# 'Users:RX' không kèm (OI)(CI) chỉ áp dụng cho chính thư mục gốc, KHÔNG lan xuống tệp bên trong.
icacls $data /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-32-545:RX" | Out-Null
# public\: Tray (quyền người dùng) chỉ đọc được local_token và tray.json
icacls "$data\public" /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX" | Out-Null

Step "Tạo môi trường Python riêng và cài mã (bản sao KHÔNG sửa được bởi tài khoản của trẻ)"
Run "python" @("-m", "venv", "$data\venv")
icacls "$data\venv" /grant "*S-1-5-32-545:(OI)(CI)RX" | Out-Null      # Tray chạy bằng pythonw trong venv => Users cần quyền đọc+thực thi (không có quyền ghi)
$py = "$data\venv\Scripts\python.exe"; $pyw = "$data\venv\Scripts\pythonw.exe"
Run $py @("-m", "pip", "install", "--quiet", "--upgrade", "pip")
Run $py @("-m", "pip", "install", "--quiet", "$repo\common")
Run $py @("-m", "pip", "install", "--quiet", "$PSScriptRoot")
try { & $py "$data\venv\Scripts\pywin32_postinstall.py" -install | Out-Null } catch { Write-Warning "pywin32_postinstall: $_ (bỏ qua nếu dịch vụ khởi động bình thường)" }

Step "Ghép đôi với máy chủ (ghi nhận sự đồng ý của phụ huynh - Nghị định 13/2023/NĐ-CP)"
Push-Location $data      # tránh nạp nhầm mã nguồn từ thư mục đang đứng
try {
  $enroll = @("-m", "ogk_agent", "enroll", "--server", $Server, "--code", $Code); if ($Pin) { $enroll += @("--pin", $Pin) }
  Run $py $enroll
  if ($DnsMode -eq "doh") { Run $py @("-m", "ogk_agent", "config", "set", "upstream_mode", "doh") }
  if (-not $SkipNetwork) { Run $py @("-m", "ogk_agent", "config", "set", "enforce_network", "true") }
} finally { Pop-Location }

Step "Cài dịch vụ Windows (hiển thị bình thường trong services.msc, KHÔNG ẩn)"
Push-Location $data
try { Run $py @("-m", "ogk_agent", "service", "install") } finally { Pop-Location }
sc.exe config OpenGuardKids start= auto | Out-Null
sc.exe failure OpenGuardKids reset= 86400 actions= restart/5000/restart/5000/restart/30000 | Out-Null    # tự khởi động lại khi bị kết thúc
Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -Value "`"$pyw`" -m ogk_agent tray"   # Tray hiện rõ khi trẻ đăng nhập
Start-Service OpenGuardKids

if ($SkipNetwork) {
  Write-Host "`nĐã cài dịch vụ + Tray (bỏ qua DNS/firewall do -SkipNetwork). Máy vẫn dùng DNS cũ nên chưa lọc web." -ForegroundColor Yellow
} else {
  Step "Chờ DNS proxy sẵn sàng rồi mới chuyển DNS của máy về 127.0.0.1 (tránh mất mạng)"
  $ok = $false
  for ($i = 0; $i -lt 20 -and -not $ok; $i++) {
    Start-Sleep -Seconds 1
    try { Resolve-DnsName -Name "example.com" -Server 127.0.0.1 -DnsOnly -ErrorAction Stop | Out-Null; $ok = $true } catch { }
  }
  if (-not $ok) { throw "DNS proxy 127.0.0.1:53 chưa trả lời sau 20 giây. Xem $data\agent.log. Chưa đổi DNS của máy." }
  Push-Location $data
  try { Run $py @("-c", "from ogk_agent import netenforce as N, config as C; c = C.load_config(); N.set_browser_doh_policies(); N.set_dns_to_loopback(); N.install_dns_firewall(c['upstream'], c['upstream_mode'])") } finally { Pop-Location }
}
Write-Host "`nĐã cài đặt xong." -ForegroundColor Green
Write-Host "Hãy báo cho con biết: biểu tượng OGK ở khay hệ thống cho em xem chương trình ghi nhận gì. Đăng xuất/đăng nhập lại tài khoản của trẻ để biểu tượng hiện (hoặc đợi tối đa ~1 phút)."
Write-Host "Gỡ cài đặt: .\agent\uninstall_windows.ps1   (cần mật khẩu phụ huynh)"
