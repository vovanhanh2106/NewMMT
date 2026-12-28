
| Thuộc tính | Nội dung |
|---|---|
| Hệ thống | OpenGuard Kids 1.0.0 |
| Phiên bản tài liệu | 1.2 |
| Ngày cập nhật | 28/12/2026 |
| Phương pháp | STRIDE; OWASP ASVS (rút gọn, tự đánh giá) |

## 1. Phạm vi và ranh giới tin cậy

| Ranh giới | Vùng | Mức tin cậy |
|---|---|---|
| 1 | Máy của trẻ: agent (SYSTEM), tray (người dùng), tài khoản trẻ | Tài khoản trẻ **không tin cậy** |
| 2 | Mạng giữa agent, trình duyệt và máy chủ | Không tin cậy |
| 3 | Máy chủ | Tin cậy, do phụ huynh quản lý |
| 4 | Trình duyệt phụ huynh | Tin cậy sau xác thực |

**Giả định:** tài khoản trẻ không thuộc nhóm Administrators; người quản trị máy chủ trung thực.

**Ký hiệu STRIDE:** S giả mạo, T sửa đổi, R chối bỏ, I lộ thông tin, D từ chối dịch vụ, E nâng quyền.

## 2. Bảng mối đe dọa

| # | Loại | Mối đe dọa | Mức độ | Tác nhân | Biện pháp trong mã | Rủi ro còn lại |
|---|---|---|---|---|---|---|
| T1 | Spoofing | Giả mạo OGK-Server (sửa hosts/DNS/ARP) để phát chính sách không giới hạn. | Cao | Trẻ, mạng LAN | TLS 1.2+ kèm Certificate Pinning; chính sách ký HMAC-SHA256 gắn device_id. | Lộ khóa HMAC làm mất lớp bảo vệ này (xem R2) |
| T2 | Spoofing | Đánh cắp hoặc dùng lại token thiết bị. | Cao | Trẻ, mã độc | Access token 15 phút; refresh token xoay vòng, lưu dạng băm, thu hồi khi gỡ; bí mật bảo vệ bằng DPAPI và ACL. | Quản trị viên cục bộ đọc được |
| T3 | Tampering | Trẻ sửa chính sách hoặc cơ sở dữ liệu cục bộ để nới giới hạn. | Cao | Trẻ | Chỉ SYSTEM/Administrators được ghi (ACL NTFS); từ chối chính sách sai chữ ký hoặc phiên bản thấp hơn. | Vô hiệu nếu trẻ có quyền quản trị |
| T4 | Tampering | Chỉnh đồng hồ Windows để kéo dài giờ sử dụng hoặc né khung giờ khóa. | Trung bình | Trẻ | Đồng hồ đơn điệu, neo giờ server_time ở mỗi heartbeat, ghi cảnh báo clock_changed. | Chỉnh giờ khi ngoại tuyến rồi khởi động lại có thể làm sang ngày sớm; được sửa ở lần đồng bộ kế tiếp (xem M6) |
| T5 | Repudiation | Phụ huynh hoặc trẻ phủ nhận việc thay đổi luật. | Trung bình | Phụ huynh, trẻ | Audit log ghi ai, lúc nào, IP, giá trị cũ/mới; trẻ xem tóm tắt tại trang “Ai đã đổi luật?”. | Người quản trị CSDL sửa được nhật ký |
| T6 | Info Disclosure | IDOR: phụ huynh này đọc hoặc sửa dữ liệu trẻ của phụ huynh khác. | Cao | Phụ huynh xấu | Kiểm tra quyền sở hữu ở tầng truy vấn (own_child, own_device), trả 404; có kiểm thử tự động. | Tài khoản `admin` (đăng ký đầu tiên) xem được mọi hồ sơ theo thiết kế |
| T7 | Info Disclosure | Lộ cơ sở dữ liệu làm lộ hoạt động của trẻ. | Cao | Kẻ tấn công máy chủ | Tối thiểu dữ liệu, AES-GCM cho tên trẻ và khóa, băm mật khẩu scrypt, tự xóa sau 90 ngày. | Tên miền và thời điểm vẫn nhạy cảm; khóa mặc định nằm cạnh CSDL |
| T8 | Info Disclosure | Chiếm phiên hoặc tấn công CSRF trên Web Dashboard. | Cao | Kẻ tấn công web | Cookie HttpOnly/Secure/SameSite, phiên 12 giờ, CSRF token cho thao tác ghi, CSP. | `style-src` cho phép `unsafe-inline` |
| T9 | Denial of Service | Trẻ tìm cách kết thúc tiến trình hoặc dịch vụ OGK-Agent. | Cao | Trẻ (Standard) | Dịch vụ LocalSystem, SCM Recovery, tự mở lại System Tray. | Xem R3; quản trị viên dừng được |
| T10 | Denial of Service | Làm ngập máy chủ hoặc dò mật khẩu tự động. | Trung bình | Bất kỳ | Giới hạn tần suất, khóa 15 phút sau 5 lần sai, lô sự kiện tối đa 1000. | Cần reverse proxy/WAF cho DoS tầng mạng; kẻ xấu có thể cố ý làm khóa tài khoản |
| T11 | Elevation of Privilege | Nâng quyền qua DLL hijacking hoặc ghi vào thư mục của Agent. | Cao | Trẻ | ACL chỉ cho SYSTEM/Administrators ghi; môi trường Python riêng trong ProgramData. | Bản Python dùng chung sao ra `C:\Python3xx` cần được kiểm tra quyền ghi |
| T12 | Tổng hợp | Chính trẻ là tác nhân vượt rào (đổi DNS, DoH, VPN, Safe Mode…). | Cao | Trẻ | Tài khoản Standard User, watchdog khôi phục DNS; phân tích tại M3, kết hợp thỏa thuận gia đình. | Không có biện pháp tuyệt đối; kết hợp giáo dục và thỏa thuận |
| T13 | Tổng hợp | Sản phẩm bị biến tướng thành stalkerware theo dõi người lớn. | Rất cao | Người dùng xấu | Không có chế độ ẩn, biểu tượng khay bắt buộc, không thu thập nội dung và vị trí; ghi sự kiện agent_stopped. | Chỉ giảm, không chặn tuyệt đối. **Cấm cài trên máy người lớn khi họ không biết.** Phạm vi hợp pháp: con chưa thành niên, phụ huynh đồng ý, trẻ biết |

## 3. Rủi ro phát hiện khi rà soát mã (chưa được xử lý)

| # | Loại | Rủi ro | Vị trí | Khuyến nghị | Ưu tiên |
|---|---|---|---|---|---|
| R1 | S, T | Kết nối DoH tới upstream **không xác minh chứng chỉ**, có thể bị giả phản hồi DNS | `upstream.DohUpstream` | Bật xác minh chứng chỉ mặc định | Cao |
| R2 | S, I | WebSocket gửi header `Authorization` **trước khi** kiểm tra mã ghim | `sync.ws_loop` | Kiểm tra ghim trong lúc bắt tay TLS, trước khi gửi token | Cao |
| R3 | D | Tray thiếu liên tiếp làm agent dừng hẳn đến khi dịch vụ được chạy lại, DNS vẫn trỏ loopback | `runtime._tray_watchdog` | Khôi phục DNS khi dừng có chủ đích; cảnh báo phụ huynh | Cao |
| R4 | T | Token API cục bộ cho nhóm Users đọc được; tiến trình của trẻ có thể gửi trạng thái rảnh/khóa giả làm sai việc tính giờ | `local_api`, `runtime.run` | Xác thực tiến trình tray; không tin giá trị client gửi | Cao |
| R5 | T | DNS IPv6 được đặt `::1` nhưng proxy chỉ lắng nghe IPv4 | `netenforce`, `dnsproxy` | Lắng nghe thêm `::1` | Trung bình |
| R6 | I | `agent.log` chứa tên miền bị chặn, mọi người dùng trên máy đọc được, không xoay vòng | `winplatform.notify`, ACL | Bỏ tên miền khỏi log, giới hạn quyền, xoay vòng | Trung bình |
| R7 | D | Lệnh chưa nhận quá 1 giờ bị bỏ qua, gồm cả `purge_data` | `app.heartbeat` | Không áp hạn cho lệnh xóa dữ liệu | Trung bình |
| R8 | S | `cai_dat_nhanh.bat` tin mã ghim lấy trực tiếp từ kết nối đầu tiên | Script cài nhanh | Nhập mã ghim do máy chủ in ra | Trung bình |
| R9 | S | `khoi_dong_server.bat` tạo tài khoản quản trị mật khẩu công khai, có thể mở ra Internet | Script khởi động | Không tạo dữ liệu mẫu khi dùng thật | Cao |
| R10 | S | TOTP có API nhưng Dashboard chưa có giao diện bật | `app`, `dashboard` | Bổ sung màn hình cài đặt 2FA | Thấp |

## 4. Danh sách kiểm tra ASVS (rút gọn)

"Đạt" nghĩa là kiểm thử liên quan đã chạy đạt ngày 24/12/2026 (Linux, Python 3.12; 61/61). Đây là tự đánh giá, không phải chứng nhận.

| ASVS | Yêu cầu | Hiện thực | Kiểm thử | Kết quả |
|---|---|---|---|---|
| V2.1 | Mật khẩu ≥ 10 ký tự, băm bằng hàm chậm | scrypt N=2^14, kiểm tra độ phức tạp | `test_server_security`, `test_01` | Đạt |
| V2.2 | Chống dò mật khẩu | Khóa 15 phút sau 5 lần sai, giới hạn theo IP | `test_01` | Đạt |
| V2.8 | TOTP | RFC 6238 | `test_totp_rfc6238_vector` | Đạt (thuật toán) |
| V3.2–3.4 | Quản lý phiên | Token ngẫu nhiên, lưu băm, cookie an toàn, hủy khi đăng xuất | `test_02` (CSRF) | Đạt phần được kiểm thử; cờ cookie cần kiểm tra thủ công |
| V4.1–4.2 | Kiểm soát truy cập, chống IDOR | `own_child`, `own_device` | `test_03` | Đạt |
| V5.1 | Kiểm tra đầu vào | Pydantic, `validate_event`, `validate_policy` | `test_05`, `test_unit` | Đạt |
| V6.2 | Mã hóa dữ liệu nhạy cảm | AES-GCM; khóa từ biến môi trường hoặc tệp trong thư mục dữ liệu | `test_aes_gcm_*` | Đạt |
| V8.3 | Tối thiểu hóa và hết hạn dữ liệu | Lược đồ 7 trường, 90 ngày, nút xóa | `test_09`, `TestEvents` | Đạt |
| V9.1 | TLS | TLS 1.2+, ghim chứng chỉ | `TestPinning` | Đạt phần so khớp ghim; xem R1, R2 |
| V13 | API | JSON, CSRF, giới hạn tần suất, header bảo mật | `test_02` | Đạt phần được kiểm thử |
| V14.4 | Header HTTP | CSP, nosniff, X-Frame-Options, no-store | Kiểm tra thủ công bằng DevTools | Đạt |
