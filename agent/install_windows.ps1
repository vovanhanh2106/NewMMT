param([Parameter(Mandatory)][string]$Server, [Parameter(Mandatory)][string]$Pin, [Parameter(Mandatory)][string]$Code)
$ErrorActionPreference = "Stop"
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Cần quyền Administrator" }

$data = Join-Path $env:ProgramData "OpenGuardKids"
New-Item -ItemType Directory -Force $data | Out-Null
# ACL: chỉ SYSTEM + Administrators được ghi; Users chỉ đọc (Tray cần đọc local_token)
icacls $data /inheritance:r /grant:r "SYSTEM:(OI)(CI)F" "Administrators:(OI)(CI)F" "Users:(OI)(CI)RX" | Out-Null

# Tìm Python hệ thống (ưu tiên Python đã cài dùng chung ngoài C:\)
$sysPy = Get-ChildItem "C:\Python*\python.exe", "C:\Program Files\Python*\python.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
if (-not $sysPy) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { $sysPy = $cmd.Source }
}
if (-not $sysPy) { throw "Không tìm thấy Python trên máy. Hãy cài Python 3.10+ trước." }

# Nếu Python nằm trong thư mục cá nhân C:\Users\..., copy sang thư mục dùng chung ngoài C:\ để mọi tài khoản (Admin & Bé) đều chạy được
$realPyBase = (& $sysPy -c "import sys; print(sys.base_prefix)")
if ($realPyBase -like "C:\Users\*") {
    $folderName = Split-Path $realPyBase -Leaf
    $sharedPy = "C:\$folderName"
    if (-not (Test-Path "$sharedPy\python.exe")) {
        robocopy $realPyBase $sharedPy /E /NFL /NDL /NJH /NJS /NC /NS | Out-Null
    }
    icacls $sharedPy /grant "BUILTIN\Users:(OI)(CI)RX" /T /Q | Out-Null
    $sysPy = "$sharedPy\python.exe"
}

# Tạo mới venv từ bộ Python dùng chung ở trên
if (Test-Path "$data\venv") { Remove-Item "$data\venv" -Recurse -Force }
& $sysPy -m venv "$data\venv"
icacls "$data\venv" /grant "BUILTIN\Users:(OI)(CI)RX" /T /Q | Out-Null

$pip = "$data\venv\Scripts\pip.exe"
$py  = "$data\venv\Scripts\python.exe"
$sitePackages = "$data\venv\Lib\site-packages"

# 1. Cài các thư viện bên thứ 3 (lọc bỏ dòng đường dẫn cục bộ ../common nếu có)
$reqTmp = Join-Path $env:TEMP "ogk_agent_req.txt"
Get-Content "$PSScriptRoot\requirements.txt" | Where-Object { $_ -notmatch "common" } | Set-Content $reqTmp -Encoding ASCII
& $pip install -r $reqTmp
Remove-Item $reqTmp -Force -ErrorAction SilentlyContinue

# 2. Copy trực tiếp mã nguồn ogk_agent và ogk_common vào site-packages của venv
Copy-Item "$PSScriptRoot\ogk_agent" -Destination $sitePackages -Recurse -Force
$rootDir = Split-Path $PSScriptRoot -Parent
if (Test-Path "$rootDir\common\ogk_common") {
    Copy-Item "$rootDir\common\ogk_common" -Destination $sitePackages -Recurse -Force
} elseif (Test-Path "$rootDir\ogk_common") {
    Copy-Item "$rootDir\ogk_common" -Destination $sitePackages -Recurse -Force
} elseif (Test-Path "$rootDir\common") {
    Copy-Item "$rootDir\common" -Destination "$sitePackages\ogk_common" -Recurse -Force
}

# 3. Ghép nối, đăng ký Service và Tray
& $py -m ogk_agent enroll --server $Server --pin $Pin --code $Code
& $py "$data\venv\Scripts\pywin32_postinstall.py" -install | Out-Null
$vbsContent = 'CreateObject("WScript.Shell").Run """C:\ProgramData\OpenGuardKids\venv\Scripts\pythonw.exe"" -m ogk_agent tray", 0, False'
Set-Content -Path "$data\launch_tray.vbs" -Value $vbsContent -Encoding ASCII
$taskXml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers><BootTrigger><Enabled>true</Enabled></BootTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>S-1-5-18</UserId><RunLevel>HighestAvailable</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <RestartOnFailure><Interval>PT1M</Interval><Count>999</Count></RestartOnFailure>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>$data\venv\Scripts\pythonw.exe</Command>
      <Arguments>-c "from ogk_agent.runtime import AgentRuntime; AgentRuntime().run()"</Arguments>
      <WorkingDirectory>$data</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"@
$xmlPath = "$env:TEMP\ogk_core.xml"
[System.IO.File]::WriteAllText($xmlPath, $taskXml, [System.Text.Encoding]::Unicode)
schtasks.exe /Create /TN "OpenGuardKidsCore" /XML "$xmlPath" /F | Out-Null
Remove-Item $xmlPath -Force
schtasks.exe /Run /TN "OpenGuardKidsCore" | Out-Null
Start-Sleep -Seconds 2
Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" -Name "OpenGuardKidsTray" -Value "`"$data\venv\Scripts\pythonw.exe`" -m ogk_agent tray"

# Tự động ép DNS về 127.0.0.1, tắt DoH/QUIC và xóa cache ngay sau khi cài đặt
& $py -c "from ogk_agent import netenforce; netenforce.set_dns_to_loopback(); netenforce.set_browser_doh_policies()"
ipconfig /flushdns | Out-Null