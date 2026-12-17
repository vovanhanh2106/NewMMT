# installer/dist

Nơi đặt `OGKSetup-win64.zip` (bộ cài .exe cho máy của trẻ). Tệp này **được commit vào repo** (ngoại lệ trong `.gitignore`) để clone về là có bộ cài; nó là nhị phân do máy Windows dựng nên chỉ cập nhật khi mã `agent/`/`common/` đổi.
Máy chủ đọc thư mục này (đổi bằng biến `OGK_INSTALLER_DIR`) và, khi phụ huynh bấm "Tải bộ cài", nhét thêm `ogk-server.json` (địa chỉ máy chủ) cạnh `OGKSetup.exe`.

Cập nhật tệp bằng một trong hai cách:
1. GitHub Actions (khuyến nghị): tab Actions -> build-installer (xanh); xong chạy `scripts\luu_bo_cai_vao_repo.bat` (hoặc `bash scripts/luu_bo_cai_vao_repo.sh`): tải về, commit và push.
2. Tự dựng trên Windows: `agent\installer\build_exe.bat` -> ra `installer\dist\OGKSetup-win64.zip`.

Không có tệp này, dashboard vẫn cho tải "bản dùng script" (CAI_DAT.bat, cần Python 3.11+ cài cho mọi người dùng).
