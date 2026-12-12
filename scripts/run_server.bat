@echo off
set PYTHONUTF8=1
chcp 65001 >nul
rem Chay may chu thu tren Windows (HTTP, chi dung o nha/lab).
rem   scripts\run_server.bat       -> chi may nay mo duoc: http://127.0.0.1:8000
rem   scripts\run_server.bat lan   -> dien thoai/may khac CUNG Wi-Fi mo duoc: http://<IP-may-nay>:8000 (in ra ben duoi)
cd /d "%~dp0.."
if not exist .venv call scripts\setup.bat
call .venv\Scripts\activate
set OGK_DEV=1
python server\seed.py
set HOSTBIND=127.0.0.1
set LINK=http://127.0.0.1:8000
if /i "%~1"=="lan" goto lan
goto run
:lan
set HOSTBIND=0.0.0.0
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169\.254)' -and $_.InterfaceAlias -notmatch 'vEthernet|Loopback|VMware|VirtualBox|WSL' } | Select-Object -First 1).IPAddress"`) do set LANIP=%%i
if defined LANIP set LINK=http://%LANIP%:8000
if defined LANIP set OGK_PUBLIC_URL=http://%LANIP%:8000
if not defined LANIP echo [!] Khong tu tim duoc dia chi IP. Go "ipconfig", lay "IPv4 Address" (vi du 192.168.1.25) roi dung http://192.168.1.25:8000
netsh advfirewall firewall show rule name="OGK Dashboard 8000" >nul 2>&1
if errorlevel 1 echo [!] Windows Firewall co the chan dien thoai. Chay MOT LAN: scripts\mo_cong_8000.bat (tu xin quyen quan tri)
:run
echo ===========================================================
echo  LINK DASHBOARD: %LINK%
if /i "%~1"=="lan" echo  Dien thoai phai cung Wi-Fi (khong dung 4G, khong dung Wi-Fi khach). Thu mo link tren CHINH may nay truoc.
if /i "%~1"=="lan" echo  Khong vao duoc tu dien thoai: xem docs\huong-dan\02_LAY_LINK.md muc 'Dien thoai khong mo duoc link'
echo  Tai khoan demo: xem phan dau cua terminal (phu huynh va tre)
if exist installer\dist\OGKSetup-win64.zip (echo  Bo cai cho may tre: ban .exe - OGKSetup.exe) else (echo  Bo cai cho may tre: ban script - CAI_DAT.bat. Muon ban .exe: scripts\fetch_installer.bat)
echo ===========================================================
start "" http://127.0.0.1:8000/login
uvicorn ogk_server.main:app --app-dir server --host %HOSTBIND% --port 8000
pause
