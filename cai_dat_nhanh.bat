@echo off
title OpenGuard Kids - Cai dat tu dong 1-Click

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Dang yeu cau quyen Administrator...
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo ========================================================
echo      OPENGUARD KIDS - CAI DAT VA KET NOI TU DONG
echo ========================================================
echo.

set "DEFAULT_SRV=https://10.115.201.146:8443"
set /p "SERVER=Nhap dia chi Server [Mac dinh: %DEFAULT_SRV%]: "
if "%SERVER%"=="" set "SERVER=%DEFAULT_SRV%"

:ASK_CODE
set "CODE="
set /p "CODE=Nhap MA GHEP NOI (8 ky tu tren Dashboard phu huynh): "
if "%CODE%"=="" goto ASK_CODE

echo.
echo [1/4] Dang ket noi Server de tu dong lay ma chung chi SHA-256...
for /f "delims=" %%i in ('powershell -NoProfile -Command "$u=[uri]'%SERVER%'; $c=New-Object Net.Sockets.TcpClient($u.Host, $u.Port); $s=New-Object Net.Security.SslStream($c.GetStream(),$false,{$true}); $s.AuthenticateAsClient($u.Host); $h=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($s.RemoteCertificate.GetRawCertData())).Replace('-','').ToLower(); $s.Close(); $c.Close(); Write-Output $h"') do set "PIN=%%i"

if "%PIN%"=="" (
    echo [LOI] Khong ket noi duoc toi Server %SERVER%! Vui long kiem tra mang hoac IP Server.
    pause
    exit /b 1
)
echo       Da lay duoc PIN SHA-256: %PIN%

echo.
echo [2/4] Dang don sach du lieu cu, khoi phuc DNS va cai dat...
schtasks.exe /End /TN OpenGuardKidsCore >nul 2>&1
schtasks.exe /Delete /TN OpenGuardKidsCore /F >nul 2>&1
schtasks.exe /End /TN OpenGuardKids >nul 2>&1
schtasks.exe /Delete /TN OpenGuardKids /F >nul 2>&1
sc.exe stop OpenGuardKids >nul 2>&1
timeout /t 2 /nobreak >nul
sc.exe delete OpenGuardKids >nul 2>&1
taskkill /F /IM pythonw.exe /T >nul 2>&1
timeout /t 2 /nobreak >nul
rmdir /s /q "C:\ProgramData\OpenGuardKids" >nul 2>&1
powershell -NoProfile -Command "Get-NetFirewallRule | Where-Object { $_.DisplayName -match 'OGK|OpenGuard|DNS' } | Remove-NetFirewallRule -ErrorAction SilentlyContinue; Get-NetAdapter | Set-DnsClientServerAddress -ResetServerAddresses -ErrorAction SilentlyContinue; ipconfig /flushdns | Out-Null"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0agent\install_windows.ps1" -Server "%SERVER%" -Pin "%PIN%" -Code "%CODE%"
if %errorLevel% neq 0 (
    echo [LOI] Qua trinh cai dat gap su co! Vui long kiem tra lai ma ghep noi.
    pause
    exit /b 1
)

echo.
echo [3/4] Dam bao quyen doc local_token cho tai khoan nguoi dung...
icacls "C:\ProgramData\OpenGuardKids\local_token" /grant "*S-1-5-32-545:R" >nul 2>&1

echo.
echo [4/4] Dang khoi chay bieu tuong OpenGuard Kids o khay he thong...
start "" "C:\ProgramData\OpenGuardKids\venv\Scripts\pythonw.exe" -m ogk_agent tray

echo.
echo ========================================================
echo   HOAN TAT! Thiet bi da ket noi voi Dashboard phu huynh
echo   va bieu tuong OGK da hien o goc duoi ben phai man hinh.
echo ========================================================
pause