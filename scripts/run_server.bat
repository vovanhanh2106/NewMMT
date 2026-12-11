@echo off
set PYTHONUTF8=1
chcp 65001 >nul
rem Chay may chu thu tren Windows (HTTP, chi dung de phat trien). Mo cong cho dien thoai: dat OGK_HOST=0.0.0.0 truoc khi chay.
cd /d "%~dp0.."
if not exist .venv call scripts\setup.bat
call .venv\Scripts\activate
set OGK_DEV=1
python server\seed.py
if "%OGK_HOST%"=="" set OGK_HOST=127.0.0.1
start "" http://127.0.0.1:8000/login
uvicorn ogk_server.main:app --app-dir server --host %OGK_HOST% --port 8000
pause
