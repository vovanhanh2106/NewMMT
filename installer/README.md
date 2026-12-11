# installer/dist

Nơi đặt `OGKSetup-win64.zip` (bộ cài .exe cho máy của trẻ). Tệp này KHÔNG nằm trong git (đã bỏ qua) vì là nhị phân do máy Windows dựng.
Máy chủ đọc thư mục này (đổi bằng biến `OGK_INSTALLER_DIR`) và, khi phụ huynh bấm "Tải bộ cài", nhét thêm `ogk-server.json` (địa chỉ máy chủ) cạnh `OGKSetup.exe`.

Lấy tệp bằng một trong hai cách:
1. GitHub Actions (khuyến nghị): tab Actions -> build-installer -> Run workflow; xong chạy `bash scripts/fetch_installer.sh`.
2. Tự dựng trên Windows: `agent\installer\build_exe.bat` -> ra `installer\dist\OGKSetup-win64.zip`.

Không có tệp này, dashboard vẫn cho tải "bản dùng script" (CAI_DAT.bat, cần Python 3.11+ cài cho mọi người dùng).
