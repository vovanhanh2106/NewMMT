# Kiểm thử thủ công trên Windows (việc của người dùng máy Windows)

Các mục dưới đây **chưa từng được chạy** vì môi trường phát triển/kiểm tra là Linux (Codespaces). Hãy chạy theo thứ tự trên **một máy ảo/máy thử** (không dùng máy chính) có một tài khoản quản trị và một tài khoản thường dành cho "trẻ". Điền cột *Kết quả*; mục lỗi hãy gửi lại nội dung `C:\ProgramData\OpenGuardKids\agent.log` (và `%TEMP%\ogk-install.log`) để chỉnh mã.

Chuẩn bị: Windows 10/11 x64; máy chủ đang chạy (xem `docs/huong-dan/03_CAI_DAT_KY_THUAT.md`); `OGKSetup-win64.zip` đã có trong repo/máy chủ (`installer/dist/`, mục A4) – hoặc dùng `CAI_DAT.bat` ở phần C.

## A. Bộ cài `OGKSetup.exe`

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| E1 | Actions: workflow **build-installer** | Job `build` xanh, selftest `ok`; job `smoke-install` xanh (hoặc ghi lại lý do đỏ) | [ĐIỀN] |
| E2 | Dashboard → Thiết bị: tải zip, giải nén, bấm đúp `OGKSetup.exe` | Hộp thoại UAC; cửa sổ hiện địa chỉ máy chủ; nút *Cài đặt* **tắt** cho tới khi nhập đủ 8 ký tự + tích đồng ý | [ĐIỀN] |
| E3 | Nhập mã sai → Cài đặt | Hộp thoại lỗi tiếng Việt ("Mã ghép không đúng…"), chưa thay đổi gì trên máy | [ĐIỀN] |
| E4 | Tích **cả hai** ô (*Chỉ quan sát* và *Không bật lọc web*), nhập mã đúng → Cài đặt | 8 bước chạy xong, hộp thoại "Cài đặt xong"; **DNS máy không đổi**; `services.msc` có **OpenGuard Kids Agent** (Running, Automatic) với đường dẫn `…\ProgramData\OpenGuardKids\app\OGKSetup.exe service-run` | [ĐIỀN] |
| E5 | Đợi ≤ 1 phút với tài khoản thường đang đăng nhập | Biểu tượng OGK ở khay; **bấm trái** mở trang của trẻ; lối tắt "Hôm nay em đã dùng gì" trên Desktop và Start Menu mở được trang; **không có cửa sổ console** | [ĐIỀN] |
| E6 | Tài khoản thường: mở `C:\ProgramData\OpenGuardKids\secrets.bin`; thử sửa/xóa `…\app\OGKSetup.exe` | Cả hai **bị từ chối** (còn `public\local_token` đọc được) | [ĐIỀN] |
| E7 | Chạy lại `OGKSetup.exe` khi đã cài | Hiện màn hình quản lý ("đã được cài"), không cài đè | [ĐIỀN] |
| E8 | Gỡ cài đặt trong cửa sổ: mật khẩu phụ huynh **sai** rồi **đúng** | Sai: từ chối, chưa gỡ gì. Đúng: dịch vụ mất, DNS/tường lửa/Chrome policy về cũ, biểu tượng tắt; dashboard có sự kiện gỡ | [ĐIỀN] |
| E9 | Cài lại bằng mã mới sau khi gỡ | Thành công (dịch vụ tạo lại, thiết bị mới trên dashboard) | [ĐIỀN] |

## A2. Bản script (`CAI_DAT.bat`) và mã ghép

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| S1 | Máy dùng Python cài **“chỉ cho tôi”**. Tải bộ cài khi máy chủ chưa có `.exe`, bấm đúp `CAI_DAT.bat`, nhập mã | Dòng vàng "Python dang cai theo nguoi dung… SAO CHEP"; cài xong báo **“CAI DAT XONG”**; dịch vụ chạy; `C:\ProgramData\OpenGuardKids\python` tồn tại | [ĐIỀN] |
| S2 | Cùng bộ cài nhưng nhập **mã sai** | Báo **“LOI: …”** màu đỏ + “CAI DAT CHUA THANH CONG” (không đóng cửa sổ im lặng) | [ĐIỀN] |
| S3 | Máy **không có Python** | “LOI: Khong chay duoc lenh python…” kèm gợi ý dùng bản .exe | [ĐIỀN] |
| S4 | Chữ trong cửa sổ cmd | Toàn bộ không dấu, **không bị ký tự `?`** | [ĐIỀN] |
| M1 | Dashboard → Thiết bị → **Tạo mã** | Hiện mã + đếm ngược 10:00 (vàng < 3 phút, đỏ < 1 phút) | [ĐIỀN] |
| M2 | Để quá 10 phút không dùng | Báo **“Mã … đã hết hạn mà chưa được dùng”** + nút **Tạo mã mới** | [ĐIỀN] |
| M3 | Ghép máy bằng mã đang đếm ngược | Hộp mã tự đổi thành **“✅ Đã ghép đôi: <tên máy>”** trong ≤ ~5 giây | [ĐIỀN] |

## A3. An toàn: miễn trừ quản trị, chế độ thử, lối thoát khẩn cấp (v1.2.6)

> Làm trên **máy ảo/máy thử** có **một tài khoản quản trị và một tài khoản thường**. Đặt khung giờ hôm nay thành **không được dùng** (dashboard → Ứng dụng & Khung giờ → bỏ chọn hết) để máy luôn ở trạng thái “hết giờ”.

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| X1 | Cài **không** ở chế độ thử; đăng nhập **tài khoản quản trị** | **Không bị khóa**; biểu tượng OGK báo “Tài khoản quản trị – không bị khóa”; dashboard trạng thái `exempt` | [ĐIỀN] |
| X2 | Chuyển sang đăng nhập **tài khoản thường** | Bị khóa trong vài giây (đúng thiết kế) | [ĐIỀN] giây |
| X3 | Cài lại với ô **Chỉ quan sát** (không tích ô còn lại), tài khoản thường | **Không khóa**, không đóng Notepad dù có luật chặn; trạng thái `observe` | [ĐIỀN] |
| X4 | Tài khoản thường đang bị khóa: vào **Safe Mode** làm theo `05_GO_KHAN_CAP.md` | Gỡ được, khởi động lại bình thường, Internet vẫn dùng được | [ĐIỀN] |
| X5 | Tạo tệp `C:\ProgramData\OpenGuardKids\STOP` bằng cmd quản trị (dịch vụ đang chạy) | Trong ~1 giây dịch vụ nhả: thông báo, DNS/tường lửa về cũ, dịch vụ Disabled | [ĐIỀN] |
| X6 | Tài khoản thường thử tạo tệp `C:\ProgramData\OpenGuardKids\STOP` | **Bị từ chối** (thư mục gốc chỉ SYSTEM/Administrators ghi) | [ĐIỀN] |

## A4. Lọc web ở tầng mạng và bộ cài không treo (v1.2.7)

> Cài **không** ở chế độ thử, **trên máy chạy cả máy chủ** (như nhóm đã làm) và trên máy riêng. Dashboard → Lọc web: thêm luật **chặn** `facebook.com` và `vietjack.com`.

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| N1 | Bấm **Cài đặt** và đo thời gian tới khi hiện hộp thoại cuối | **Không treo**; hiện kết quả trong ≤ ~2 phút; dòng tiến trình ở 8/8 cập nhật (“Đang bật DNS và tường lửa…” → “✓ Lọc web đã bật”) | [ĐIỀN] giây |
| N2 | `Get-NetFirewallRule -DisplayName OGK-Block-DNS` | Có **4** luật; tạo xong nhanh (xem agent.log dòng “tường lửa: 4 luật, 4 dải địa chỉ (x.xs)”) | [ĐIỀN] |
| N3 | **Đóng hẳn** trình duyệt, mở lại, vào `facebook.com` và `vietjack.com` | Cả hai **bị chặn** (không tải được, thấy thông báo của chương trình) | [ĐIỀN] |
| N4 | `nslookup facebook.com 127.0.0.1` và `nslookup example.com 127.0.0.1` | facebook: *Non-existent domain*; example: có địa chỉ | [ĐIỀN] |
| N5 | `OGKSetup.exe` → **Kiểm tra bộ lọc web** | Mọi dòng **OK**; dòng cuối cho biết tiến trình đang giữ cổng 53 | [ĐIỀN] |
| N6 | Giả lập lỗi: khởi chạy một chương trình chiếm UDP 53 **trước khi** bật dịch vụ (vd. `python -c "import socket;s=socket.socket(2,2);s.bind(('127.0.0.1',53));input()"`) | Diag báo **LOI** “DNS proxy… cổng 53 bị chiếm”; máy **không bị đổi DNS**, không mất mạng; tắt chương trình đó → ≤ 1 phút tự bật lọc web | [ĐIỀN] |
| N7 | Đặt DNS card mạng thành 8.8.8.8 (Admin), đợi ≤ 60 s | Tự đặt lại `127.0.0.1` | [ĐIỀN] |
| N8 | Điện thoại cùng Wi‑Fi mở link `http://<IP>:8000` sau `scripts\mo_cong_8000.bat` | Mở được trang đăng nhập; sau `dong_cong_8000.bat` thì không | [ĐIỀN] |

## A5. Thử nhanh không cài (agent_dev.bat) – xem `06_THU_LOC_WEB_AN_TOAN.md`

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| D1 | `scripts\agent_dev.bat enroll <MÃ>` rồi `run` (ban đêm, tài khoản bất kỳ) | Ghép đôi báo AN TOAN; **không khóa máy**, không đổi DNS (`Get-DnsClientServerAddress` không đổi) | [ĐIỀN] |
| D2 | Thêm luật chặn `facebook.com`; `scripts\agent_dev.bat dns facebook.com` | `BI CHAN (NXDOMAIN)` sau ≤ 60 s (thường vài giây) | [ĐIỀN] |
| D3 | Xóa luật; chạy lại | `CHO PHEP` | [ĐIỀN] |

## B. Gỡ từ xa & xóa hồ sơ (tự nhả)

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| R1 | Cài đầy đủ (không tích ô nào). Dashboard → *Gỡ máy này* | Trong vài giây: thông báo cho con, DNS về tự động (`Get-DnsClientServerAddress`), luật `OGK-Block-DNS` mất, dịch vụ **Disabled**, biểu tượng khay biến mất, mạng bình thường | [ĐIỀN] giây |
| R2 | Tắt mạng máy trẻ → gỡ máy trên dashboard → bật mạng lại | Máy nhả khi kết nối lại (≤ 1–2 phút) | [ĐIỀN] |
| R3 | Khởi động lại máy sau R1 | Không còn lọc/khóa; không biểu tượng khay | [ĐIỀN] |
| R4 | Dashboard → *Xóa hồ sơ* (nhập mật khẩu) với hồ sơ đang có máy | Giống R1; tài khoản trẻ đăng nhập thất bại | [ĐIỀN] |

## C. Chức năng của agent (sau khi cài bằng bất kỳ cách nào)

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| W3 | Dashboard → Điều khiển từ xa → Khóa ngay | Máy khóa trong < 5 s (đo bằng đồng hồ bấm giờ) | [ĐIỀN] giây |
| W5 | Cài đầy đủ: `Get-NetFirewallRule -DisplayName OGK-Block-DNS` | Có 4 luật (UDP/TCP 53, TCP/UDP 853); duyệt web bình thường. **Nếu `New-NetFirewallRule` báo lỗi địa chỉ**: ghi lại nguyên văn | [ĐIỀN] |
| W6 | `nslookup facebook.com 8.8.8.8` | Hết thời gian chờ (bị firewall chặn) | [ĐIỀN] |
| W7 | Đổi DNS card mạng thành 8.8.8.8 (Admin) rồi chờ ≤ 60 s | Watchdog đặt lại 127.0.0.1; có sự kiện `dns_changed` | [ĐIỀN] |
| W8 | Chrome: bật "Use secure DNS" | `chrome://policy` có `DnsOverHttpsMode=off`, mục bị khóa | [ĐIỀN] |
| W9 | Thêm quy tắc chặn `notepad.exe` trên dashboard | Mở Notepad → bị đóng + cửa sổ giải thích lý do | [ĐIỀN] |
| W10 | Tài khoản thường: kết thúc tiến trình Tray trong Task Manager | Tray được dựng lại ≤ ~1 phút, không hiện cửa sổ console | [ĐIỀN] |
| W11 | Tài khoản thường: `sc stop OpenGuardKids` | Bị từ chối | [ĐIỀN] |
| W12 | Đặt lùi đồng hồ 3 giờ (Admin) | Giờ dùng không bị "lấy lại"; có sự kiện `clock_changed` | [ĐIỀN] |
| W13 | Rút mạng 10 phút rồi cắm lại | Vẫn cưỡng chế theo chính sách đã lưu; đồng bộ lại không mất sự kiện | [ĐIỀN] |

Số liệu M4 (độ trễ DNS, CPU/RAM): `python tools\measure_dns_latency.py --proxy 127.0.0.1`, `tools\measure_agent_resources.py`.
Ghi chú: nếu cài bằng script mà `pywin32` báo "service did not respond", chạy `python -m pywin32_postinstall -install` bằng python trong `C:\ProgramData\OpenGuardKids\venv`.
