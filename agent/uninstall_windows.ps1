$ErrorActionPreference = "Continue"
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) {
    throw "Cần quyền Administrator để gỡ dịch vụ OpenGuardKids."
}

$svcName = "OpenGuardKids"
$data = Join-Path $env:ProgramData "OpenGuardKids"
$py = "$data\venv\Scripts\python.exe"

& $py -m ogk_agent uninstall
if ($LASTEXITCODE -eq 0) {
    Stop-Service -Name $svcName -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    & $py -m ogk_agent service remove
    sc.exe delete $svcName 2>$null | Out-Null
    foreach ($oldTask in @("OpenGuardKidsCore", "OpenGuardKids")) {
        schtasks.exe /End /TN $oldTask 2>$null | Out-Null
        schtasks.exe /Delete /TN $oldTask /F 2>$null | Out-Null
    }
    Remove-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -ErrorAction SilentlyContinue
    & $py -c "from ogk_agent import netenforce; netenforce.restore_dns(); netenforce.remove_dns_firewall(); netenforce.remove_browser_doh_policies()" 2>$null | Out-Null
    ipconfig /flushdns | Out-Null
    Write-Host "Đã gỡ dịch vụ OpenGuardKids. Dữ liệu còn lại ở $data (có thể xóa)." -ForegroundColor Green
}