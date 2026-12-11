@echo off
set PYTHONUTF8=1
chcp 65001 >nul
rem May chu HTTPS tu ky cho mang nha/lab. Dung: scripts\run_server_lan.bat 192.168.1.25
cd /d "%~dp0.."
if "%~1"=="" (echo Thieu dia chi IP, vi du: scripts\run_server_lan.bat 192.168.1.25 & exit /b 1)
if not exist .venv call scripts\setup.bat
call .venv\Scripts\activate
python server\gen_cert.py %1
set /p OGK_PIN=<server\data\server.pin
set OGK_PUBLIC_URL=https://%1:8443
set OGK_DEV=1
python server\seed.py
set OGK_DEV=
echo Dashboard: %OGK_PUBLIC_URL%  (trinh duyet canh bao chung chi tu ky: chon tiep tuc)
uvicorn ogk_server.main:app --app-dir server --host 0.0.0.0 --port 8443 --ssl-keyfile server\data\server.key --ssl-certfile server\data\server.crt
pause
