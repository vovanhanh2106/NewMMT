# OpenGuard Kids - go cai dat hop phap. Chay bang PowerShell "Run as Administrator".
# Mac dinh yeu cau email + mat khau PHU HUYNH (xac thuc voi may chu, co ghi su kien go) roi hoan tac DNS, tuong lua, chinh sach trinh duyet, dich vu.
# -Force: dung khi may chu khong con; chi nguoi co quyen Administrator tren may moi chay duoc. Viec nay duoc ghi vao agent.log.
# LUU Y: chi dung ky tu ASCII (console Windows hien thi tieng Viet co dau bi vo).
param([switch]$Force, [switch]$RemoveData)
$ErrorActionPreference = "Stop"
try {
  if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Can chay PowerShell bang 'Run as Administrator'." }
  $data = Join-Path $env:ProgramData "OpenGuardKids"; $py = "$data\venv\Scripts\python.exe"
  if (-not (Test-Path $py)) { throw "Khong thay cai dat tai $data (neu da cai bang OGKSetup.exe, hay go bang chinh OGKSetup.exe)." }
  Push-Location $data
  try {
    if ($Force) {
      Add-Content "$data\agent.log" ("{0} go cai dat cuong buc boi {1}" -f (Get-Date -Format s), $env:USERNAME)
      & $py -c "from ogk_agent import netenforce as N; N.restore_dns(); N.remove_dns_firewall(); N.restore_browser_doh_policies()"
    } else {
      & $py -m ogk_agent uninstall
      if ($LASTEXITCODE -ne 0) { throw "Xac thuc phu huynh that bai - khong go." }
    }
    Stop-Service OpenGuardKids -ErrorAction SilentlyContinue
    & $py -m ogk_agent service remove
    Remove-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -ErrorAction SilentlyContinue
  } finally { Pop-Location }
  Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$data\*" } | Stop-Process -Force -ErrorAction SilentlyContinue
  if ($RemoveData) { Remove-Item -Recurse -Force $data; Write-Host "Da go va xoa $data." } else { Write-Host "Da go. Du lieu con o $data (xoa tay hoac chay lai voi -RemoveData)." }
} catch {
  Write-Host "`nLOI: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
