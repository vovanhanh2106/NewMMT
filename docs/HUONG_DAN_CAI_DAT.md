# Hướng dẫn cài đặt & chạy (từng bước)

Có **hai máy khác nhau** nên có hai cách làm việc:

- **Codespaces (Linux, trên web)**: chạy được máy chủ, dashboard, test, và agent ở chế độ thử. **Không** có Tray, khóa máy, dịch vụ Windows, firewall.
- **Máy Windows**: nơi duy nhất chạy được agent đầy đủ.

Hai bạn dùng chung **một kho GitHub** (xem mục E về cách phối hợp).

---

## A. GitHub Codespaces

### A1. Mở môi trường
1. Vào kho trên GitHub → **Code** → tab **Codespaces** → **Create codespace on main**.
2. Chờ vài phút: tệp `.devcontainer/devcontainer.json` tự chạy `scripts/setup.sh` (tạo `.venv`, cài thư viện).
3. Nếu thấy lỗi "No module named …" sau này, chạy lại tay: `bash scripts/setup.sh`.

### A2. Chạy máy chủ + dashboard
```bash
bash scripts/run_server.sh
```
Terminal in ra: tài khoản demo và **MÃ GHÉP** (8 ký tự, hết hạn sau 10 phút – chạy lại `python server/seed.py` để lấy mã mới).

Mở dashboard: tab **PORTS** (cạnh Terminal) → dòng cổng **8000** → bấm biểu tượng quả địa cầu. Đăng nhập `phuhuynh@demo.vn` / `MatKhauDemo2026`.

> Trình duyệt chạy qua địa chỉ HTTPS `https://<tên-codespace>-8000.app.github.dev` nên cookie bảo mật hoạt động bình thường. **Đừng** đặt `OGK_DEV=1` trong Codespaces.

### A3. Chạy kiểm thử
```bash
bash scripts/run_tests.sh      # 83 test; kết quả lưu ở docs/evidence/ket_qua_test.txt (chụp màn hình nộp bài)
```
Test `test_e2e_live.py` tự dựng cả máy chủ HTTPS lẫn agent nên mất ~10 giây và in ra số đo (thời gian áp dụng chính sách, thời gian khóa khẩn).

### A4. Chạy thử agent trong Codespaces (không cần Windows)
Mở **terminal thứ hai** (dấu `+`), rồi:
```bash
bash scripts/agent_dev.sh enroll <MÃ GHÉP>        # ghép đôi với máy chủ ở http://127.0.0.1:8000
bash scripts/agent_dev.sh run                      # giữ terminal này mở
```
Terminal thứ ba:
```bash
bash scripts/agent_dev.sh dns facebook.com         # BỊ CHẶN (NXDOMAIN) – nhóm mạng xã hội bị chặn với trẻ 6–11
bash scripts/agent_dev.sh dns vietjack.com         # CHO PHÉP
bash scripts/agent_dev.sh status                   # trạng thái agent
```
Trên dashboard: thay đổi chính sách, bấm **Khóa ngay**… rồi chạy lại `status` để thấy agent phản ứng. (Trên Linux việc "khóa màn hình" thật không có; trạng thái `locked` vẫn hiện.) Nếu trạng thái là `locked / schedule` ngay từ đầu thì do giờ hiện tại nằm ngoài khung giờ mặc định 06:00–21:00 (giờ máy Codespaces thường là UTC) – sửa khung giờ trong dashboard.

### A5. Cho máy Windows của cộng sự nối vào máy chủ Codespaces
1. Tab **PORTS** → chuột phải cổng 8000 → **Port Visibility → Public**. *(Công khai nghĩa là ai có đường dẫn cũng thấy trang đăng nhập. Chỉ để khi demo, xong thì đặt lại **Private**.)*
2. Trước khi công khai: `export OGK_ALLOW_REGISTRATION=0` rồi chạy lại `run_server.sh`, để người lạ không tự tạo tài khoản; và **đổi mật khẩu demo** (đặt `OGK_SEED_PASSWORD` trước khi chạy seed lần đầu).
3. Địa chỉ máy chủ để đưa cho agent: `https://<tên-codespace>-8000.app.github.dev` (**không cần `-Pin`**, vì chứng chỉ do GitHub cấp là chứng chỉ thật).
4. Codespaces tự dừng sau một thời gian không dùng (mặc định 30 phút) → máy chủ tắt; agent sẽ chạy offline theo chính sách đã lưu (đúng thiết kế) và nối lại khi bạn bật lại.

---

## B. VS Code trên Windows (máy của cộng sự)

Cần: Python 3.11+ (python.org, tick **Add to PATH**), Git, VS Code.

1. Tải kho: `git clone <địa chỉ kho>` rồi mở thư mục bằng VS Code.
2. Terminal của VS Code (PowerShell hoặc cmd) tại **thư mục gốc**:
   ```
   scripts\setup.bat
   scripts\run_server.bat
   ```
   `run_server.bat` tạo tài khoản demo, mở trang đăng nhập và chạy máy chủ HTTP tại `127.0.0.1:8000` (chỉ để phát triển, `OGK_DEV=1`).
3. Chạy test: `scripts\run_tests.bat` (kết quả ở `docs\evidence\ket_qua_test.txt`).
4. Gỡ lỗi bằng F5: `.vscode/launch.json` có sẵn "Server" và "Agent (cổng 5353)".
5. Nếu PowerShell chặn script: `Set-ExecutionPolicy -Scope Process Bypass`.

### Máy chủ dùng chung trong mạng nhà (HTTPS tự ký, thay cho Codespaces)
```
python server\gen_cert.py 192.168.1.25            # thay bằng IP LAN của máy chủ; in ra MÃ GHIM sha256
uvicorn ogk_server.main:app --app-dir server --host 0.0.0.0 --port 8443 --ssl-keyfile server\data\server.key --ssl-certfile server\data\server.crt
```
(Không đặt `OGK_DEV`.) Cho phép cổng 8443 trong Windows Firewall nếu thiết bị khác không vào được. Điện thoại truy cập `https://192.168.1.25:8443` (trình duyệt sẽ cảnh báo chứng chỉ tự ký – chấp nhận trong lab).

---

## C. Cài agent thật lên máy Windows của trẻ

**Chuẩn bị (một lần):**
- Dùng **máy thử/máy ảo** trước. Tài khoản của trẻ phải là **tài khoản thường** (không thuộc Administrators); cài đặt do tài khoản quản trị thực hiện.
- Cài Python 3.11+ từ python.org và chọn **Install for all users** (cài kiểu "chỉ cho tôi" khiến dịch vụ không chạy – script sẽ báo lỗi rõ ràng).
- Có máy chủ đang chạy (mục A5 hoặc B) và một **mã ghép mới** (`python server/seed.py`, hoặc dashboard → thêm thiết bị).
- Nói cho trẻ biết trước (phần mềm sẽ hiện biểu tượng và thông báo).

**Cài đặt** – PowerShell mở bằng **Run as Administrator**:
```powershell
# thử nhẹ trước (không đổi DNS/firewall):
.\agent\install_windows.ps1 -SkipNetwork -Server https://192.168.1.25:8443 -Pin <MÃ GHIM> -Code <MÃ GHÉP>

# cài đầy đủ (lọc web, khóa DNS ngoài). Máy chủ Codespaces: bỏ -Pin.
.\agent\install_windows.ps1 -Server https://<tên-codespace>-8000.app.github.dev -Code <MÃ GHÉP>
```
Script tự: tạo `C:\ProgramData\OpenGuardKids`, đặt quyền, tạo môi trường Python riêng, cài mã (bản sao, trẻ không sửa được), ghép đôi, cài dịch vụ **OpenGuardKids** (tự khởi động, tự dựng lại khi bị tắt), đăng ký Tray, rồi **chờ DNS proxy chạy** mới chuyển DNS máy về 127.0.0.1 và bật luật firewall.

**Kiểm tra:** `services.msc` → OpenGuardKids đang *Running*; đăng nhập tài khoản trẻ thấy biểu tượng ở khay; dashboard thấy thiết bị "trực tuyến". Sau đó làm theo [`KIEM_THU_WINDOWS.md`](KIEM_THU_WINDOWS.md).

**Gỡ cài đặt:** PowerShell Admin: `.\agent\uninstall_windows.ps1` (hỏi email + mật khẩu phụ huynh; tự trả DNS, firewall, chính sách trình duyệt). Máy chủ đã mất? dùng `-Force`. Thêm `-RemoveData` để xóa cả dữ liệu.

**Phòng khi mất mạng sau cài đặt:** DNS về tay: `Get-NetAdapter | % { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }` và `Remove-NetFirewallRule -DisplayName OGK-Block-DNS`.

---

## D. Xử lý sự cố

| Triệu chứng | Nguyên nhân / cách xử lý |
|---|---|
| `pip install -r requirements.txt` báo "not a valid editable requirement" | Đang đứng sai thư mục: phải ở **thư mục gốc** dự án |
| Đăng nhập dashboard không giữ được (quay lại trang login) | Máy chủ chạy HTTP mà không đặt `OGK_DEV=1` (cookie Secure bị trình duyệt bỏ). Dùng `OGK_LOCAL=1 bash scripts/run_server.sh`, hoặc HTTPS |
| `enroll` báo "ghim"/SSL | Sai mã ghim, hoặc máy chủ có chứng chỉ CA thật mà bạn vẫn truyền `--pin` – bỏ `--pin` |
| `enroll` báo mã hết hạn/đã dùng | Mã sống 10 phút, dùng một lần: lấy mã mới |
| Agent Linux: `dns` hết thời gian chờ | Agent chưa chạy, hoặc không ra Internet (upstream 1.1.1.1:53 bị chặn): `python -m ogk_agent config set upstream '["<DNS của mạng>"]'` |
| Windows: "service did not respond in a timely fashion" | `python -m pywin32_postinstall -install` bằng python của `...\OpenGuardKids\venv`, rồi `Start-Service OpenGuardKids`; xem `agent.log` |
| Windows: cài báo Python trong thư mục `\Users\` | Gỡ Python, cài lại "Install for all users" |
| Chữ tiếng Việt trong PowerShell bị vỡ | Tệp `.ps1` phải lưu **UTF-8 with BOM** (VS Code: góc dưới phải → Save with Encoding) |
| Xem trang của trẻ trong Codespaces: lỗi 403 | Bảo vệ DNS-rebinding. Đặt `OGK_LOCAL_HOSTS=<tên-codespace>-47600.app.github.dev` trước khi chạy agent (chỉ để thử) |

---

## E. Phối hợp hai người (Codespaces ⇄ VS Code Windows)

- Mỗi người làm trên **nhánh riêng**, `git pull` trước khi bắt đầu và `git push` khi xong. Việc thử trên Windows xong thì ghi kết quả vào `docs/KIEM_THU_WINDOWS.md` rồi commit.
- Tệp `.gitattributes` giữ đúng ký tự xuống dòng cho `.sh` (LF) và `.ps1/.bat` (CRLF) khi đi qua lại hai hệ điều hành. **Không commit** `server/data/`, `.venv/`, `docs/evidence` có thông tin thật nhạy cảm.
- Bản `.ps1` có BOM: đừng dùng trình soạn thảo lưu lại thành "không BOM".
- Windows chỉ cần tải kho (`git pull`) rồi chạy lại script cài; Codespaces dùng lại cùng mã. Đổi mã agent → trên Windows phải cài lại (`install_windows.ps1`) vì agent chạy từ bản sao trong `ProgramData`.
