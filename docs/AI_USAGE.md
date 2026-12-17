# AI_USAGE.md – Khai báo sử dụng công cụ AI

> Tệp này phải được nhóm rà soát và chỉnh sửa cho đúng với thực tế làm bài. Dưới đây là bản nháp **trung thực về nguồn gốc mã ban đầu**.

| Phần | Công cụ AI | Mức độ | Đã kiểm chứng ra sao |
|---|---|---|---|
| Bộ khung toàn dự án (agent, server, dashboard, tài liệu mẫu) | Claude (Anthropic) | Sinh bản nháp đầu tiên theo đề bài | Xem cột bên dưới |
| Logic lõi: `ogk_common/*`, `timeeval`, `timeguard`, `enforcer`, `app_control`, `dns*`, `store`, `security`, `netenforce.complement_ranges` | Claude | Sinh mã + bộ test | **Đã chạy**: 48 test (nay là 83, xem bản 1.1) (unit + 7 kịch bản tích hợp agent, gồm DNS proxy qua UDP loopback thật) đạt trong môi trường kiểm thử của công cụ |
| Server FastAPI/SQLAlchemy (`app.py`, `db.py`), `test_server_api.py` | Claude | Sinh mã | **Chưa chạy được trong môi trường của công cụ** (thiếu thư viện). Nhóm phải chạy `pytest tests` và sửa lỗi nếu có |
| Windows: `winplatform`, `tray`, `service`, `netenforce` (PowerShell/WTS/registry), `install_windows.ps1` | Claude | Sinh mã | **Chưa chạy trên Windows**. Nhóm phải thử trên máy Windows 10/11 sạch |
| Số liệu M1, M3–M6, ảnh chụp, video, báo cáo chính | — | Không do AI tạo | Nhóm tự đo/tự viết |

Nhóm cần bổ sung: những chỗ đã đọc hiểu và sửa, lỗi AI gây ra đã phát hiện, và phần nào nhóm tự viết. Mỗi thành viên phải giải thích được mọi dòng mã khi vấn đáp.

## Bản 1.1 (rà soát, vá lỗi, bổ sung tài liệu)

> Mục này do **nhóm xác nhận lại trước khi nộp** – hãy sửa cho đúng với phần thực tế mỗi bạn đã làm và đã hiểu.

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Rà soát đối chiếu đề bài, `docs/nop-bai/DANH_GIA_DO_AN.md` | Claude | Đọc đề + mã, lập ma trận đáp ứng, liệt kê lỗi | Chạy lại toàn bộ test |
| **Bản 1.4**: sửa lỗi lọc web (kiểm tra sức khỏe không còn gọi `example.com`, thêm lắng nghe IPv6), Cloudflare (http2), gỡ máy xóa sạch, biểu tượng khay, giao diện điện thoại, bộ cài `.exe` commit vào repo; viết lại README | Claude | Sinh mã + test (`test_v14_fixes.py`); chụp màn hình Playwright 390×844 | **Đã chạy trên Linux** (183 test). **CHƯA chạy trên Windows**: sửa IPv6, khay, dọn `ProgramData`, `tunnel.ps1` – nhóm thử lại theo `04_KIEM_THU_WINDOWS.md` |
| Vá: ACL/thư mục `public`, pin tùy chọn, DoH giữ kết nối + firewall chế độ DoH, watchdog DNS, tạm nghỉ dừng lọc DNS, kiểm tra chính sách, migration, TOTP UI, script cài/gỡ | Claude | Sinh mã + test (`test_hardening.py`, `test_e2e_live.py`) | **Đã chạy trên Linux**: nay là 183 test (xem bản 1.2), gồm e2e thật (HTTPS ghim chứng chỉ + agent + WebSocket + DNS UDP). **CHƯA chạy trên Windows**: `install_windows.ps1`, dịch vụ, Tray, firewall, `netenforce` – xem `docs/huong-dan/04_KIEM_THU_WINDOWS.md` |
| README, hướng dẫn cài đặt, Codespaces/VS Code | Claude | Soạn tài liệu | Nhóm làm theo từng bước trên máy thật |

## Bản 1.2 (tài khoản trẻ, xóa hồ sơ/thiết bị, bộ cài `.exe`, link điện thoại)

> Nhóm đọc lại, thử trên máy thật và sửa mục này cho đúng thực tế trước khi nộp.

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Server: `ChildAccount/ChildSession`, vai trò, `/api/kid/*`, xóa hồ sơ, gỡ thiết bị (410 + `released`), `installer_pack.py`, migration 003 | Claude | Thiết kế + sinh mã + `test_accounts.py` (13 test) | Chạy trên Linux; test e2e `test_11` (agent tự nhả) |
| Dashboard: đăng nhập nhận vai trò, trang `/kid`, thêm/xóa, tài khoản của con, khung link điện thoại | Claude | Sinh mã JS/HTML/CSS | `tests/ui/ui_smoke.js` (jsdom) – **chưa bấm thử trên điện thoại thật** |
| Agent: `setup_core`, `installer_gui`, `launcher`, tự nhả, build PyInstaller, workflow GitHub Actions | Claude | Sinh mã + `test_setup_core.py` (FakeRunner) | Logic chạy được trên Linux; **`.exe`, dịch vụ, UAC, tkinter chưa chạy trên Windows** |
| Tài liệu | Claude | Viết lại README, hướng dẫn, đánh giá, threat model, privacy | Nhóm làm theo từng bước |

## Bản 1.2.3 (tài liệu cho phụ huynh, lấy link, bố cục `docs/`, đặt lại mật khẩu)

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| `docs/huong-dan/01_PHU_HUYNH.md`, `02_LAY_LINK.md`, `docs/README.md`, README | Claude | Soạn tài liệu; đối chiếu tên nút/mục với giao diện trong mã | Nhóm làm theo từng bước trên máy thật và sửa chỗ lệch |
| `server/reset_password.py`, `scripts/run_server.bat lan` | Claude | Sinh mã; `TestResetPassword` | Test chạy trên Linux; **`run_server.bat lan` chưa chạy trên Windows** |

## Bản 1.2.5 (sửa lỗi sau khi thử cài trên Windows thật)

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Script cài/gỡ ASCII, tự sao chép Python cài theo người dùng, `CAI_DAT.bat`, `fetch_installer.bat` | Claude | Viết lại theo lỗi nhóm gặp (ảnh chụp cmd) | Chỉ kiểm tra cú pháp/ASCII và test sinh zip; **`install_windows.ps1` bản mới và `fetch_installer.bat` chưa chạy trên Windows – nhóm thử lại** |
| Bộ đếm mã ghép trên dashboard + `expires_at` | Claude | Sinh mã JS/Python + test | `tests/ui/ui_smoke.js` (đếm ngược, hết hạn, tự phát hiện ghép xong) và `TestPairingCodeExpiry` |

## Bản 1.2.6 (sự cố tự khóa trên tài khoản quản trị)

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Miễn trừ quản trị, chế độ thử chỉ quan sát, tệp STOP, `05_GO_KHAN_CAP.md` | Claude | Tìm nguyên nhân gốc trong mã (lỗi thiết kế do chính AI/nhóm viết ở bản trước), sửa, viết `test_safety.py` | Logic kiểm bằng test trên Linux (module pywin32 giả); **việc nhận diện quản trị thật bằng `NetUserGetInfo` chưa chạy trên Windows – cần thử theo mục A3 của `04_KIEM_THU_WINDOWS.md`** |

## Bản 1.2.7 (bộ cài treo ở 8/8, lọc web không chặn, link điện thoại)

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Chuyển việc bật DNS/tường lửa sang dịch vụ (`_net_guard_step`), `wait_network`, `diagnose`/`diag`, firewall dải ngắn, DNS proxy báo lỗi bind | Claude | Tìm nguyên nhân trong mã, thiết kế lại, viết `test_netguard.py` và test liên quan | Logic kiểm bằng test + mock trên Linux; **cú pháp `New-NetFirewallRule -RemoteAddress a-b` (dải) và hành vi thật trên Windows chưa kiểm chứng – mục A4 của `04_KIEM_THU_WINDOWS.md`** |
| `mo_cong_8000.bat`, `dong_cong_8000.bat`, bảng xử lý link điện thoại | Claude | Viết script + tài liệu | **Chưa chạy trên Windows** |

## Bản 1.2.8 (tách “chỉ quan sát” khỏi “không lọc web”, thử chặn web an toàn)

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Hai ô độc lập khi cài, `agent_dev.bat`, `tools/dns_query.py`, `06_THU_LOC_WEB_AN_TOAN.md` | Claude | Thiết kế + viết mã + test | Test trên Linux (kể cả e2e); **`agent_dev.bat` và giao diện hai ô chưa chạy trên Windows** |

## Bản 1.2.9 (upstream tự lùi, link Cloudflare)

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| `AutoUpstream` (DoH → DNS gốc → công cộng), chọn luật tường lửa theo đường upstream, đọc DNS gốc, chẩn đoán chi tiết | Claude | Đọc ảnh chẩn đoán của nhóm, tìm nguyên nhân, thiết kế + viết mã + test (`TestAutoUpstream`, `TestNetGuardAutoUpstream`) | Logic kiểm bằng test + mock trên Linux; **chưa chạy trên Windows thật** (nhất là việc DoH tới 1.1.1.1 thất bại ở mạng của nhóm do nguyên nhân gì) |
| `run_server.bat tunnel` / `OGK_TUNNEL=1` (Cloudflare Quick Tunnel) | Claude | Viết script, tài liệu; phát hiện và sửa lỗi `pipefail` bằng `cloudflared` giả | **Chưa chạy với `cloudflared` thật** |

## Bản 1.3.0 (cầu dao lọc web, gỡ cài đặt không cần máy chủ, danh sách theo nhóm)

> Sự cố mất Internet ở v1.2.9 do **thiết kế của AI/nhóm** (không có cầu dao, hỏi DNS tuần tự, tường lửa chưa kiểm chứng). Nhóm đã tự phát hiện và báo lỗi qua ảnh chẩn đoán.

| Phần | Công cụ | Việc AI làm | Kiểm chứng |
|---|---|---|---|
| Cầu dao, upstream song song, certifi, tường lửa tùy chọn | Claude | Phân tích kết quả chẩn đoán của nhóm, thiết kế, viết mã + test | Test + mock trên Linux, UDP song song kiểm bằng ổ cắm thật cục bộ; **chưa chạy trên Windows thật** (cần mục A4/A6 của `04_KIEM_THU_WINDOWS.md`) |
| Mục Uninstall của Windows, `cleanup_machine`, `GO_SACH_MAY.bat`, tunnel ẩn | Claude | Viết mã/script/tài liệu | Test FakeRunner; **chưa chạy trên Windows** |
| Danh sách theo nhóm (dashboard + policy + DnsFilter + API) | Claude | Thiết kế, mã JS/Python, test | Test + jsdom (`tests/ui/ui_smoke.js`); chưa bấm trên điện thoại thật |
