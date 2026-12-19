@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
title OpenGuard Kids - May chu Phu huynh (HTTPS :8443)

cd /d "%~dp0"

netsh advfirewall firewall show rule name="OpenGuardKids Server 8443" >nul 2>&1
if %errorlevel% neq 0 (
    netsh advfirewall firewall add rule name="OpenGuardKids Server 8443" dir=in action=allow protocol=TCP localport=8443 >nul 2>&1
)

echo ========================================================
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4" ^| findstr /v "127.0.0.1" ^| findstr /v "192.168.56."') do (
    for /f "tokens=* delims= " %%b in ("%%a") do (
        echo   [Link cho dien thoai Wi-Fi]: https://%%b:8443
    )
)
echo ========================================================

where cloudflared >nul 2>&1
if %errorlevel% equ 0 (
    start "OpenGuard Tunnel (4G/5G)" cmd /k "cloudflared tunnel --url https://localhost:8443 --no-tls-verify"
)

echo ========================================================
echo      OPENGUARD KIDS - KHOI DONG SERVER PHU HUYNH
echo ========================================================
echo.

set "LAN_IP="
for /f "delims=" %%i in ('powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notmatch 'Loopback|vEthernet|VirtualBox' -and $_.IPAddress -notlike '169.254.*' -and $_.IPAddress -notlike '192.168.56.*' } | Select-Object -First 1).IPAddress"') do set "LAN_IP=%%i"
if not defined LAN_IP set "LAN_IP=127.0.0.1"
set "LAN_IP=%LAN_IP: =%"

REM [1/4] Tao .venv va cai du thu vien cho Server
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Lan dau khoi chay - Dang tao moi truong ao Python...
    python -m venv .venv
    if errorlevel 1 (
        echo [LOI] Khong tao duoc .venv. Hay kiem tra Python da cai va co trong PATH chua!
        pause
        exit /b 1
    )
)

if not exist ".venv\Scripts\uvicorn.exe" goto INSTALL_DEPS
if not exist ".venv\.ogk_server_ok" goto INSTALL_DEPS
echo [1/4] Moi truong Python .venv da san sang.
goto DEPS_DONE

:INSTALL_DEPS
echo [1/4] Dang cai dat thu vien cho Server...
if exist "common\pyproject.toml" (
    ".venv\Scripts\pip.exe" install -e common
    if errorlevel 1 goto INSTALL_FAIL
)
if exist "ogk_common\pyproject.toml" (
    ".venv\Scripts\pip.exe" install -e ogk_common
    if errorlevel 1 goto INSTALL_FAIL
)
if exist "server\requirements.txt" (
    ".venv\Scripts\pip.exe" install -r server\requirements.txt
    if errorlevel 1 goto INSTALL_FAIL
)
echo ok>".venv\.ogk_server_ok"
goto DEPS_DONE

:INSTALL_FAIL
echo [LOI] Cai dat thu vien that bai! Xem dong bao loi o tren.
pause
exit /b 1

:DEPS_DONE
cd /d "%~dp0server"

REM [2/4] Tu dong tao chung chi HTTPS neu thieu server.crt hoac server.key
if not exist "data" mkdir "data"
if not exist "data\server.crt" goto GEN_CERT
if not exist "data\server.key" goto GEN_CERT
echo [2/4] Da co chung chi HTTPS trong server\data\.
goto CERT_DONE

:GEN_CERT
echo [2/4] Dang tao chung chi bao mat HTTPS...
"..\.venv\Scripts\python.exe" gen_cert.py
if errorlevel 1 goto CERT_FAIL
if not exist "data\server.crt" goto CERT_FAIL
if not exist "data\server.key" goto CERT_FAIL
goto CERT_DONE

:CERT_FAIL
echo [LOI] Khong tao duoc data\server.crt hoac data\server.key. Xem loi o tren!
pause
exit /b 1

:CERT_DONE
REM [3/4] Tao database mau neu chua co
if exist "data\ogk.db" (
    echo [3/4] Co so du lieu ogk.db da ton tai.
    goto DB_DONE
)
echo [3/4] Dang khoi tao co so du lieu va tai khoan phu huynh mau...
"..\.venv\Scripts\python.exe" seed.py
if errorlevel 1 (
    echo [LOI] Khong khoi tao duoc database bang seed.py. Xem loi o tren!
    pause
    exit /b 1
)

:DB_DONE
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