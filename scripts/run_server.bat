@echo off
set PYTHONUTF8=1
chcp 65001 >nul
rem Chay may chu thu tren Windows.
rem   scripts\run_server.bat          -> chi may nay mo duoc: http://127.0.0.1:8000
rem   scripts\run_server.bat lan      -> dien thoai CUNG Wi-Fi mo duoc: http://<IP-may-nay>:8000 (in ra ben duoi)
rem   scripts\run_server.bat tunnel   -> LINK HTTPS CONG KHAI qua Cloudflare (mien phi, khong can tai khoan, khong can cung Wi-Fi)
cd /d "%~dp0.."
if not exist .venv call scripts\setup.bat
call .venv\Scripts\activate
python server\seed.py
set HOSTBIND=127.0.0.1
set LINK=http://127.0.0.1:8000
set UVOPTS=
if /i "%~1"=="lan" goto lan
if /i "%~1"=="tunnel" goto tunnel
set OGK_DEV=1
goto run

:lan
set OGK_DEV=1
set HOSTBIND=0.0.0.0
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169\.254)' -and $_.InterfaceAlias -notmatch 'vEthernet|Loopback|VMware|VirtualBox|WSL' } | Select-Object -First 1).IPAddress"`) do set LANIP=%%i
if defined LANIP set LINK=http://%LANIP%:8000
if defined LANIP set OGK_PUBLIC_URL=http://%LANIP%:8000
if not defined LANIP echo [!] Khong tu tim duoc dia chi IP. Go "ipconfig", lay "IPv4 Address" (vi du 192.168.1.25) roi dung http://192.168.1.25:8000
netsh advfirewall firewall show rule name="OGK Dashboard 8000" >nul 2>&1
if errorlevel 1 echo [!] Windows Firewall co the chan dien thoai. Chay MOT LAN: scripts\mo_cong_8000.bat (tu xin quyen quan tri)
goto run

:tunnel
set CF=tools\bin\cloudflared.exe
where cloudflared >nul 2>&1
if not errorlevel 1 set CF=cloudflared
if /i "%CF%"=="cloudflared" goto havecf
if exist "%CF%" goto havecf
if not exist tools\bin mkdir tools\bin
echo Dang tai cloudflared tu GitHub (mien phi, khoang 30 MB)...
powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile 'tools\bin\cloudflared.exe'"
if errorlevel 1 goto cffail
:havecf
del "%TEMP%\ogk-tunnel.log" >nul 2>&1
powershell -NoProfile -Command "Start-Process -FilePath '%CF%' -ArgumentList 'tunnel','--no-autoupdate','--url','http://127.0.0.1:8000','--logfile','%TEMP%\ogk-tunnel.log' -WindowStyle Hidden"
echo Dang tao link Cloudflare, doi toi da 40 giay...
set TUNNELURL=
for /f "usebackq delims=" %%u in (`powershell -NoProfile -Command "$u=''; for($i=0;$i -lt 40 -and -not $u;$i++){Start-Sleep 1; if(Test-Path $env:TEMP\ogk-tunnel.log){$m=[regex]::Match((Get-Content $env:TEMP\ogk-tunnel.log -Raw),'https://[a-z0-9-]+\.trycloudflare\.com'); if($m.Success){$u=$m.Value}}}; $u"`) do set TUNNELURL=%%u
if not defined TUNNELURL goto cfnourl
set LINK=%TUNNELURL%
set OGK_PUBLIC_URL=%TUNNELURL%
set OGK_ALLOW_REGISTRATION=0
set UVOPTS=--proxy-headers --forwarded-allow-ips=*
goto run

:cffail
echo [LOI] Khong tai duoc cloudflared. Tai tay: https://github.com/cloudflare/cloudflared/releases (cloudflared-windows-amd64.exe), doi ten thanh cloudflared.exe va dat vao thu muc tools\bin\
pause
exit /b 1
:cfnourl
echo [LOI] Khong lay duoc link Cloudflare sau 40 giay. Xem file %TEMP%\ogk-tunnel.log (co the mang chan Cloudflare).
pause
exit /b 1

:run
echo ===========================================================
echo  LINK DASHBOARD: %LINK%
if /i "%~1"=="lan" echo  Dien thoai phai cung Wi-Fi (khong dung 4G, khong dung Wi-Fi khach). Thu mo link tren CHINH may nay truoc.
if /i "%~1"=="lan" echo  Khong vao duoc tu dien thoai: xem docs\huong-dan\02_LAY_LINK.md muc 'Dien thoai khong mo duoc link'
if /i "%~1"=="tunnel" echo  Link CONG KHAI qua Cloudflare: ai co link cung mo duoc trang dang nhap. Hay DOI MAT KHAU demo.
if /i "%~1"=="tunnel" echo  Duong ham Cloudflare chay ngam (khong co cua so) va TU TAT khi ban dong may chu nay.
echo  Link DOI moi lan chay: sau khi doi, tai lai bo cai; may tre da cai bang link cu se khong dong bo duoc.
echo  Tai khoan demo: xem phan dau cua terminal (phu huynh va tre)
if exist installer\dist\OGKSetup-win64.zip (echo  Bo cai cho may tre: ban .exe - OGKSetup.exe) else (echo  Bo cai cho may tre: ban script - CAI_DAT.bat. Muon ban .exe: scripts\fetch_installer.bat)
echo ===========================================================
if /i "%~1"=="tunnel" (start "" %LINK%/login) else (start "" http://127.0.0.1:8000/login)
uvicorn ogk_server.main:app --app-dir server --host %HOSTBIND% --port 8000 %UVOPTS%
if /i "%~1"=="tunnel" taskkill /F /IM cloudflared.exe >nul 2>&1
pause
