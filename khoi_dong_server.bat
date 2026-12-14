@echo off
title OpenGuard Kids - May chu Phu huynh (HTTPS :8443)

cd /d "%~dp0"

echo ========================================================
echo      OPENGUARD KIDS - KHOI DONG SERVER PHU HUYNH
echo ========================================================
echo.

for /f "delims=" %%i in ('powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notmatch 'Loopback|vEthernet|VirtualBox' -and $_.IPAddress -notlike '169.254.*' -and $_.IPAddress -notlike '192.168.56.*' } | Select-Object -First 1).IPAddress"') do set "LAN_IP=%%i"
if "%LAN_IP%"=="" set "LAN_IP=127.0.0.1"

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Lan dau khoi chay - Dang tao moi truong ao va cai thu vien...
    python -m venv .venv
    ".venv\Scripts\pip.exe" install -r requirements.txt
    if exist "server\requirements.txt" ".venv\Scripts\pip.exe" install -r server\requirements.txt
    if exist "common\pyproject.toml" ".venv\Scripts\pip.exe" install -e common
    if exist "ogk_common\pyproject.toml" ".venv\Scripts\pip.exe" install -e ogk_common
) else (
    echo [1/4] Moi truong Python .venv da san sang.
)

cd /d "%~dp0server"

if not exist "data\server.crt" (
    echo [2/4] Dang tao chung chi bao mat HTTPS cho localhost va IP %LAN_IP%...
    "..\.venv\Scripts\python.exe" gen_cert.py --ip %LAN_IP% 2>nul || "..\.venv\Scripts\python.exe" gen_cert.py
) else (
    echo [2/4] Da co chung chi HTTPS trong server\data\.
)

if not exist "data\ogk.db" (
    echo [3/4] Dang khoi tao co so du lieu va tai khoan phu huynh mau...
    "..\.venv\Scripts\python.exe" seed.py
) else (
    echo [3/4] Co so du lieu ogk.db da ton tai.
)

echo [4/4] Dang khoi dong Server HTTPS va mo Dashboard phu huynh...
start "" /b cmd /c "timeout /t 2 /nobreak >nul && start https://localhost:8443"

echo.
echo ========================================================
echo   DASHBOARD PHU HUYNH: https://localhost:8443
echo   DIA CHI CHO MAY TRE: https://%LAN_IP%:8443
echo   Nhan Ctrl + C hoac dong cua so nay de tat Server.
echo ========================================================
echo.

"..\.venv\Scripts\uvicorn.exe" ogk_server.main:app --host 0.0.0.0 --port 8443 --ssl-keyfile data\server.key --ssl-certfile data\server.crt
pause