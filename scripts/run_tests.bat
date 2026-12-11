@echo off
set PYTHONUTF8=1
chcp 65001 >nul
cd /d "%~dp0.."
call .venv\Scripts\activate
if not exist docs\evidence mkdir docs\evidence
python -m pytest tests -v -s > docs\evidence\ket_qua_test.txt 2>&1
type docs\evidence\ket_qua_test.txt
pause
