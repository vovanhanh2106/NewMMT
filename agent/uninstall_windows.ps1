# OpenGuard Kids - gỡ cài đặt hợp pháp. Chạy bằng PowerShell "Run as Administrator".
# Mặc định yêu cầu email + mật khẩu PHỤ HUYNH (xác thực với máy chủ, có ghi sự kiện gỡ) rồi hoàn tác DNS, firewall, chính sách trình duyệt, dịch vụ.
# -Force: dùng khi máy chủ không còn; chỉ người có quyền Administrator trên máy mới chạy được. Việc này được ghi vào agent.log.
param([switch]$Force, [switch]$RemoveData)
$ErrorActionPreference = "Stop"
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Cần chạy PowerShell bằng 'Run as Administrator'." }
$data = Join-Path $env:ProgramData "OpenGuardKids"; $py = "$data\venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Không thấy cài đặt tại $data" }
Push-Location $data
try {
  if ($Force) {
    Add-Content "$data\agent.log" ("{0} gỡ cài đặt cưỡng bức bởi {1}" -f (Get-Date -Format s), $env:USERNAME)
    & $py -c "from ogk_agent import netenforce as N; N.restore_dns(); N.remove_dns_firewall(); N.restore_browser_doh_policies()"
  } else {
    & $py -m ogk_agent uninstall
    if ($LASTEXITCODE -ne 0) { throw "Xác thực phụ huynh thất bại - không gỡ." }
  }
  Stop-Service OpenGuardKids -ErrorAction SilentlyContinue
  & $py -m ogk_agent service remove
  Remove-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -ErrorAction SilentlyContinue
} finally { Pop-Location }
Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$data\*" } | Stop-Process -Force -ErrorAction SilentlyContinue
if ($RemoveData) { Remove-Item -Recurse -Force $data; Write-Host "Đã gỡ và xóa $data." } else { Write-Host "Đã gỡ. Dữ liệu còn ở $data (xóa tay hoặc chạy lại với -RemoveData)." }
