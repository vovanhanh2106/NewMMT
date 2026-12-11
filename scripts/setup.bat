@echo off
set PYTHONUTF8=1
chcp 65001 >nul
rem Cai moi truong tren Windows (chay trong thu muc goc du an, vi du bang Terminal cua VS Code)
cd /d "%~dp0.."
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Xong. Chay may chu:  scripts\run_server.bat
pause
