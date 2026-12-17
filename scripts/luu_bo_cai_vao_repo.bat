@echo off
chcp 65001 >nul
rem Danh cho NGUOI DUNG BO CAI (lam khi doi ma agent): tai OGKSetup-win64.zip moi nhat tu GitHub Actions, roi dua vao repo de ai clone cung dung duoc ngay.
cd /d "%~dp0.."
call scripts\fetch_installer.bat
if not exist installer\dist\OGKSetup-win64.zip (
  echo [LOI] Chua co installer\dist\OGKSetup-win64.zip. Xem huong dan tai tay o tren.
  exit /b 1
)
git add installer/dist/OGKSetup-win64.zip
git commit -m "Cap nhat bo cai OGKSetup-win64.zip"
git push
echo.
echo === XONG: bo cai da nam trong repo. Nguoi khac chi can clone/pull la co. ===
pause
