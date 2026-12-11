@echo off
rem Lay OGKSetup-win64.zip (do GitHub Actions dung) ve installer\dist\ de dashboard cho phu huynh tai (ban .exe, khong can Python tren may tre).
rem Thu lan luot: gh (neu da cai) -> tai thang tu ban phat hanh (kho cong khai) -> huong dan tai tay.
cd /d "%~dp0.."
if not exist installer\dist mkdir installer\dist
set DEST=installer\dist\OGKSetup-win64.zip

where gh >nul 2>&1
if errorlevel 1 goto curl
echo Thu bang gh...
gh release download installer-latest -p OGKSetup-win64.zip -D installer\dist --clobber
if not errorlevel 1 goto check

:curl
echo Thu tai thang tu ban phat hanh GitHub...
powershell -NoProfile -Command "$u = (git config --get remote.origin.url); $r = $u -replace '^(git@github.com:|https://github.com/)','' -replace '\.git$',''; $url = 'https://github.com/' + $r + '/releases/download/installer-latest/OGKSetup-win64.zip'; Write-Host $url; try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile '%DEST%' } catch { Write-Host ('Khong tai duoc: ' + $_.Exception.Message); exit 1 }"
if errorlevel 1 goto manual

:check
if not exist %DEST% goto manual
for %%A in (%DEST%) do if %%~zA LSS 1000000 goto manual
echo.
echo === XONG: da co %DEST% ===
echo Khong can khoi dong lai may chu. Tai lai bo cai tu trang Thiet bi: se thay OGKSetup.exe thay vi CAI_DAT.bat.
goto end

:manual
if exist %DEST% del %DEST%
echo.
echo === KHONG TU TAI DUOC. Tai tay (1 phut): ===
echo  1. GitHub - tab Actions - mo lan chay build-installer moi nhat da xanh - keo xuong muc Artifacts - tai OGKSetup-win64.
echo  2. Giai nen ra file OGKSetup-win64.zip va dat vao thu muc installer\dist\ cua du an nay.
:end
pause
