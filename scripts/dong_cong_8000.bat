@echo off
rem Dong lai cong 8000 (go luat tuong lua da mo bang mo_cong_8000.bat).
net session >nul 2>&1
if errorlevel 1 goto elevate
goto run
:elevate
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
exit /b
:run
netsh advfirewall firewall delete rule name="OGK Dashboard 8000"
echo === Da dong cong 8000. ===
pause
