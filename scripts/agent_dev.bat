@echo off
rem Chay AGENT thu tren Windows KHONG cai dich vu: khong doi DNS may, khong tuong lua, khong khoa may (observe_only). Dung duoc ca ban dem.
rem   scripts\agent_dev.bat enroll <MA GHEP> [url-may-chu]     (mac dinh http://127.0.0.1:8000)
rem   scripts\agent_dev.bat run                                 (giu cua so nay mo)
rem   scripts\agent_dev.bat dns facebook.com                    (BI CHAN / CHO PHEP)
rem   scripts\agent_dev.bat diag | reset
set PYTHONUTF8=1
cd /d "%~dp0.."
if not exist .venv call scripts\setup.bat
call .venv\Scripts\activate
set PYTHONPATH=%CD%\common;%CD%\agent
if "%OGK_HOME%"=="" set OGK_HOME=%USERPROFILE%\ogk-test
if /i "%~1"=="enroll" goto enroll
if /i "%~1"=="run" goto run
if /i "%~1"=="dns" goto dns
if /i "%~1"=="diag" goto diag
if /i "%~1"=="reset" goto reset
goto usage
:enroll
if "%~2"=="" goto usage
set SRV=%~3
if "%SRV%"=="" set SRV=http://127.0.0.1:8000
python -m ogk_agent enroll --server %SRV% --code %~2
if errorlevel 1 exit /b 1
python -m ogk_agent config set dns_port 5353
python -m ogk_agent config set observe_only true
python -m ogk_agent config set local_port 47601
echo.
echo === Da ghep doi o che do AN TOAN: khong khoa may, khong doi DNS may. Tiep theo: scripts\agent_dev.bat run ===
exit /b 0
:run
python -m ogk_agent run
exit /b
:dns
if "%~2"=="" goto usage
python tools\dns_query.py %~2 --port 5353
exit /b
:diag
python -m ogk_agent diag
exit /b
:reset
rmdir /s /q "%OGK_HOME%" 2>nul
echo Da xoa %OGK_HOME%. Tao ma ghep moi roi enroll lai.
exit /b
:usage
echo Dung: scripts\agent_dev.bat enroll ^<MA-GHEP^> [url] ^| run ^| dns ^<ten-mien^> ^| diag ^| reset
exit /b 1
