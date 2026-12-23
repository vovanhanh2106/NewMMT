param([Parameter(Mandatory)][string]$Server, [Parameter(Mandatory)][string]$Pin, [Parameter(Mandatory)][string]$Code)
$ErrorActionPreference = "Stop"
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) {
    throw "Cần quyền Administrator"
}

$svcName = "OpenGuardKids"
$data = Join-Path $env:ProgramData "OpenGuardKids"
New-Item -ItemType Directory -Force $data | Out-Null

# Dừng và gỡ bản cũ (cả Scheduled Task cũ lẫn Windows Service cũ)
foreach ($oldTask in @("OpenGuardKidsCore", "OpenGuardKids")) {
    $oldEap = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    schtasks.exe /End /TN $oldTask 2>$null | Out-Null
    schtasks.exe /Delete /TN $oldTask /F 2>$null | Out-Null
    $ErrorActionPreference = $oldEap
    $LASTEXITCODE = 0
}
sc.exe stop $svcName 2>$null | Out-Null
Start-Sleep -Seconds 2
sc.exe delete $svcName 2>$null | Out-Null
Start-Sleep -Seconds 1

# ACL thư mục dữ liệu (dùng SID để không phụ thuộc ngôn ngữ Windows)
icacls $data /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX" | Out-Null

$candidates = @()
$candidates += Get-ChildItem `
    "C:\Python3*\python.exe",
    "C:\Program Files\Python3*\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe",
    "C:\Users\*\AppData\Local\Programs\Python\Python3*\python.exe" `
    -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName

$oldEap = $ErrorActionPreference
$ErrorActionPreference = "SilentlyContinue"
if (Get-Command py -ErrorAction SilentlyContinue) {
    $pyFromLauncher = (& py -3 -c "import sys; print(sys.executable)" 2>$null)
    if ($LASTEXITCODE -eq 0 -and $pyFromLauncher) {
        $candidates += "$pyFromLauncher".Trim()
    }
}
$candidates += Get-Command python -All -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source

$sysPy = $null
foreach ($cand in ($candidates | Where-Object { $_ -and $_ -notmatch "msys|mingw|WindowsApps" } | Select-Object -Unique)) {
    $ver = (& $cand -c "import sys; print(str(sys.version_info[0]) + '.' + str(sys.version_info[1]))" 2>$null)
    if ($LASTEXITCODE -eq 0 -and "$ver".Trim() -match "^3\.(\d+)$" -and [int]$Matches[1] -ge 10) {
        $sysPy = $cand
        break
    }
}
$ErrorActionPreference = $oldEap
$LASTEXITCODE = 0

if (-not $sysPy) {
    throw "Không tìm thấy Python 3.10+ chuẩn Windows trên máy. Hãy cài Python 3.11+ từ python.org."
}
Write-Host "Đang dùng Python: $sysPy" -ForegroundColor Cyan

# Nếu Python nằm trong C:\Users\..., copy sang C:\Python3xx để SYSTEM và tài khoản trẻ đều chạy được
$realPyBase = (& $sysPy -c "import sys; print(sys.base_prefix)")
if ($LASTEXITCODE -ne 0 -or -not $realPyBase) {
    throw "Không lấy được sys.base_prefix từ $sysPy"
}
$realPyBase = "$realPyBase".Trim()
if ($realPyBase -like "C:\Users\*") {
    $folderName = Split-Path $realPyBase -Leaf
    $sharedPy = "C:\$folderName"
    if (-not (Test-Path "$sharedPy\python.exe")) {
        robocopy $realPyBase $sharedPy /E /NFL /NDL /NJH /NJS /NC /NS | Out-Null
    }
    icacls $sharedPy /grant "*S-1-5-32-545:(OI)(CI)RX" /T /Q | Out-Null
    $sysPy = "$sharedPy\python.exe"
}

$basePyPrefix = (& $sysPy -c "import sys; print(sys.base_prefix)").Trim()
if (-not (Test-Path "$basePyPrefix\Lib\encodings")) {
    throw "Không tìm thấy thư viện chuẩn Python tại $basePyPrefix\Lib\encodings"
}

if (Test-Path "$data\venv") { Remove-Item "$data\venv" -Recurse -Force }
& $sysPy -m venv "$data\venv"
if ($LASTEXITCODE -ne 0) { throw "Tạo venv thất bại" }

$pip = "$data\venv\Scripts\pip.exe"
$py  = "$data\venv\Scripts\python.exe"
$sitePackages = "$data\venv\Lib\site-packages"
$win32Dir = "$sitePackages\win32"
$pywin32Sys32 = "$sitePackages\pywin32_system32"

$reqTmp = Join-Path $env:TEMP "ogk_agent_req.txt"
Get-Content "$PSScriptRoot\requirements.txt" | Where-Object { $_ -notmatch "common" } | Set-Content $reqTmp -Encoding ASCII
& $pip install -r $reqTmp
if ($LASTEXITCODE -ne 0) {
    Remove-Item $reqTmp -Force -ErrorAction SilentlyContinue
    throw "Cài đặt requirements.txt thất bại"
}
Remove-Item $reqTmp -Force -ErrorAction SilentlyContinue

Copy-Item "$PSScriptRoot\ogk_agent" -Destination $sitePackages -Recurse -Force
$rootDir = Split-Path $PSScriptRoot -Parent
if (Test-Path "$rootDir\common\ogk_common") {
    Copy-Item "$rootDir\common\ogk_common" -Destination $sitePackages -Recurse -Force
} elseif (Test-Path "$rootDir\ogk_common") {
    Copy-Item "$rootDir\ogk_common" -Destination $sitePackages -Recurse -Force
} elseif (Test-Path "$rootDir\common") {
    Copy-Item "$rootDir\common" -Destination "$sitePackages\ogk_common" -Recurse -Force
}

if (-not (Test-Path "$win32Dir\pythonservice.exe")) {
    throw "Không tìm thấy pythonservice.exe tại $win32Dir."
}

& $py -m ogk_agent enroll --server $Server --pin $Pin --code $Code
if ($LASTEXITCODE -ne 0) { throw "Ghép nối thất bại. Kiểm tra lại Server, PIN và mã ghép đôi." }

if (Test-Path "$data\secrets.bin") {
    icacls "$data\secrets.bin" /inheritance:r /grant:r "*S-1-5-18:F" "*S-1-5-32-544:F" | Out-Null
}

# Post-install pywin32 và copy DLL cạnh pythonservice.exe để chạy ổn định trong Session 0
$postInstall = "$data\venv\Scripts\pywin32_postinstall.py"
if (Test-Path $postInstall) {
    & $py $postInstall -install | Out-Null
}
if (Test-Path $pywin32Sys32) {
    Copy-Item "$pywin32Sys32\*.dll" -Destination $win32Dir -Force -ErrorAction SilentlyContinue
}
Copy-Item "$basePyPrefix\python3*.dll" -Destination $win32Dir -Force -ErrorAction SilentlyContinue
Copy-Item "$basePyPrefix\vcruntime140*.dll" -Destination $win32Dir -Force -ErrorAction SilentlyContinue
Copy-Item "$data\venv\Scripts\python3*.dll" -Destination $win32Dir -Force -ErrorAction SilentlyContinue
Copy-Item "$data\venv\Scripts\vcruntime140*.dll" -Destination $win32Dir -Force -ErrorAction SilentlyContinue

# Đăng ký Windows Service thật (OpenGuardKids)
& $py -m ogk_agent service install
if ($LASTEXITCODE -ne 0) { throw "Đăng ký Windows Service thất bại." }

# Ghi biến môi trường riêng cho service để pythonservice.exe thấy cả stdlib lẫn venv site-packages
$svcRegPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$svcName"
$svcPathEnv = "$data\venv\Scripts;$win32Dir;$pywin32Sys32;$basePyPrefix;$basePyPrefix\DLLs;$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\WindowsPowerShell\v1.0"
[string[]]$svcEnv = @(
    "PYTHONHOME=$basePyPrefix",
    "PYTHONPATH=$sitePackages",
    "PATH=$svcPathEnv",
    "OGK_HOME=$data",
    "PYTHONUNBUFFERED=1"
)
New-ItemProperty -Path $svcRegPath -Name "Environment" -PropertyType MultiString -Value $svcEnv -Force | Out-Null

sc.exe config $svcName start= auto obj= LocalSystem | Out-Null
sc.exe failure $svcName reset= 86400 actions= restart/5000/restart/10000/restart/30000 | Out-Null
sc.exe failureflag $svcName 1 | Out-Null

icacls "$data\venv" /grant "*S-1-5-32-545:(OI)(CI)RX" /T /Q | Out-Null

$vbsContent = 'CreateObject("WScript.Shell").Run """C:\ProgramData\OpenGuardKids\venv\Scripts\pythonw.exe"" -m ogk_agent tray", 0, False'
Set-Content -Path "$data\launch_tray.vbs" -Value $vbsContent -Encoding ASCII
Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -Value "`"$data\venv\Scripts\pythonw.exe`" -m ogk_agent tray"

try {
    Start-Service -Name $svcName -ErrorAction Stop
    (Get-Service -Name $svcName).WaitForStatus('Running', [TimeSpan]::FromSeconds(25))
} catch {
    Write-Host "[LOI] Khong khoi dong duoc Windows Service $svcName!" -ForegroundColor Red
    if (Test-Path "$data\agent.log") {
        Write-Host "--- 40 dong cuoi agent.log ---" -ForegroundColor Yellow
        Get-Content "$data\agent.log" -Tail 40
    }
    Get-EventLog -LogName Application -Newest 15 -ErrorAction SilentlyContinue |
        Where-Object { $_.Source -match "OpenGuardKids|Python Service" -or $_.Message -match "OpenGuardKids" } |
        Select-Object TimeGenerated, EntryType, Source, Message | Format-List
    throw
}

Write-Host "Service $svcName dang chay (RUNNING)!" -ForegroundColor Green
sc.exe query $svcName
sc.exe qfailure $svcName

if (Test-Path "$data\local_token") {
    icacls "$data\local_token" /grant "*S-1-5-32-545:R" | Out-Null
}

# Chỉ sau khi service đã bind xong cổng 53 mới đổi DNS về 127.0.0.1 và chặn cổng 53 ra ngoài
Start-Sleep -Seconds 2
& $py -c "from ogk_agent import netenforce; netenforce.set_dns_to_loopback(); netenforce.install_dns_firewall([]); netenforce.set_browser_doh_policies()"
if ($LASTEXITCODE -ne 0) {
    throw "Thiết lập DNS/Firewall (netenforce) thất bại."
}
ipconfig /flushdns | Out-Null