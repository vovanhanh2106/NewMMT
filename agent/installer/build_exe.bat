@echo off
set PYTHONUTF8=1
chcp 65001 >nul
rem Dung OGKSetup.exe tren Windows. Chay trong thu muc goc du an: agent\installer\build_exe.bat
cd /d "%~dp0\..\.."
if not exist .venv-build python -m venv .venv-build
call .venv-build\Scripts\activate
python -m pip install --upgrade pip
pip install -r agent\requirements.txt pyinstaller ./common
python agent\installer\build_exe.py
pause
