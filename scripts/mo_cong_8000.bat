@echo off
rem Mo cong 8000 trong Windows Firewall de DIEN THOAI / may khac cung Wi-Fi vao duoc trang quan ly. Chay MOT LAN (tu xin quyen quan tri).
net session >nul 2>&1
if errorlevel 1 goto elevate
goto run
:elevate
echo Dang xin quyen quan tri de mo cong 8000...
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
exit /b
:run
netsh advfirewall firewall delete rule name="OGK Dashboard 8000" >nul 2>&1
netsh advfirewall firewall add rule name="OGK Dashboard 8000" dir=in action=allow protocol=TCP localport=8000 profile=any
if errorlevel 1 goto fail
echo.
echo === DA MO CONG 8000 cho moi mang: Private, Public, Domain. ===
echo Chi nen mo khi dang demo o nha/lab. Dong lai bang: scripts\dong_cong_8000.bat
goto end
:fail
echo === LOI: khong tao duoc luat tuong lua. Hay chay file nay bang Run as administrator. ===
:end
pause
