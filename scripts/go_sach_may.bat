@echo off
rem GO SACH OpenGuard Kids: dung khi may chu khong con, da xoa tay, hoac may bi mat mang. Tu xin quyen quan tri.
net session >nul 2>&1
if errorlevel 1 goto elevate
goto run
:elevate
echo Dang xin quyen quan tri...
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
exit /b
:run
echo === 1/4 Tra DNS, tuong lua va chinh sach trinh duyet ===
powershell -NoProfile -Command "Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses -ErrorAction SilentlyContinue }"
powershell -NoProfile -Command "Remove-NetFirewallRule -DisplayName 'OGK-Block-DNS' -ErrorAction SilentlyContinue"
netsh advfirewall firewall delete rule name="OGK-Block-DNS" >nul 2>&1
reg delete "HKLM\Software\Policies\Google\Chrome" /v DnsOverHttpsMode /f >nul 2>&1
reg delete "HKLM\Software\Policies\Microsoft\Edge" /v DnsOverHttpsMode /f >nul 2>&1
echo === 2/4 Go dich vu va ket thuc tien trinh ===
sc stop OpenGuardKids >nul 2>&1
sc delete OpenGuardKids >nul 2>&1
taskkill /F /IM OGKSetup.exe >nul 2>&1
echo === 3/4 Go muc tu khoi dong, muc go cai dat, loi tat ===
reg delete "HKLM\Software\Microsoft\Windows\CurrentVersion\Run" /v OpenGuardKidsTray /f >nul 2>&1
reg delete "HKLM\Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenGuardKids" /f >nul 2>&1
powershell -NoProfile -Command "Get-ChildItem 'C:\Users\Public\Desktop' -Filter '*nay em*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue"
rmdir /s /q "C:\ProgramData\Microsoft\Windows\Start Menu\Programs\OpenGuard Kids" >nul 2>&1
echo === 4/4 Xoa bo nho dem DNS va du lieu ===
ipconfig /flushdns >nul 2>&1
rmdir /s /q "C:\ProgramData\OpenGuardKids" >nul 2>&1
echo.
echo === XONG. Neu van mat mang: khoi dong lai may. Kiem tra DNS: ipconfig /all ===
pause
