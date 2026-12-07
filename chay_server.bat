@echo off
cd /d "%~dp0server"
call ..\.venv\Scripts\activate
set OGK_DEV=1
start "" http://127.0.0.1:8000/login
uvicorn ogk_server.main:app --port 8000
pause