# Mô hình đe dọa (STRIDE) và danh sách kiểm tra ASVS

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
| T1 | S | Giả mạo máy chủ (sửa hosts/DNS/ARP) để phát chính sách không giới hạn | Cao | Trẻ, mạng LAN | TLS 1.2+, ghim chứng chỉ SHA-256 (`sync.PinnedHTTPSConnection`), chính sách ký HMAC gắn `device_id` | Lộ khóa HMAC làm mất lớp bảo vệ này (xem R2) |
| T2 | S | Đánh cắp hoặc dùng lại token thiết bị | Cao | Trẻ, mã độc | Access token 15 phút; refresh token xoay vòng, lưu băm, thu hồi khi gỡ; bí mật bảo vệ bằng DPAPI và ACL | Quản trị viên cục bộ đọc được |
| T3 | T | Trẻ sửa chính sách hoặc CSDL cục bộ | Cao | Trẻ | Chỉ SYSTEM/Administrators được ghi; từ chối chính sách sai chữ ký hoặc phiên bản thấp hơn | Vô hiệu nếu trẻ có quyền quản trị |
| T4 | T | Chỉnh đồng hồ để kéo dài giờ | Trung bình | Trẻ | `TimeGuard`: đồng hồ đơn điệu, neo giờ máy chủ, ghi `clock_changed` | Chỉnh tiến khi ngoại tuyến lâu (xem M6) |
| T5 | R | Chối bỏ việc thay đổi luật | Trung bình | Phụ huynh, trẻ | Nhật ký kiểm toán: ai, lúc nào, IP, giá trị cũ/mới; trẻ xem tóm tắt | Người quản trị CSDL sửa được nhật ký |
| T6 | I | IDOR: phụ huynh A đọc hoặc sửa trẻ của B | Cao | Phụ huynh xấu | Kiểm tra sở hữu ở tầng truy vấn (`own_child`, `own_device`), trả 404; có kiểm thử | Tài khoản `admin` (đăng ký đầu tiên) xem được mọi hồ sơ theo thiết kế |
| T7 | I | Lộ CSDL làm lộ hoạt động của trẻ | Cao | Kẻ tấn công máy chủ | Tối thiểu dữ liệu, AES-GCM cho tên trẻ và khóa, băm scrypt, xóa sau 90 ngày | Tên miền và thời điểm vẫn nhạy cảm; khóa mặc định nằm cạnh CSDL |
| T8 | I | Chiếm phiên hoặc CSRF trên Dashboard | Cao | Kẻ tấn công web | Cookie HttpOnly, Secure, SameSite=Lax; phiên 12 giờ hủy phía máy chủ; CSRF token cho thao tác ghi; CSP `default-src 'self'`; JS dùng `textContent` | `style-src` cho phép `unsafe-inline` |
| T9 | D | Trẻ kết thúc agent hoặc dịch vụ | Cao | Trẻ (Standard) | Dịch vụ LocalSystem; Service Recovery; chạy lại tray | Xem R3; quản trị viên dừng được |
| T10 | D | Làm ngập máy chủ, dò mật khẩu | Trung bình | Bất kỳ | Giới hạn tần suất theo IP/thiết bị; khóa 15 phút sau 5 lần sai; lô tối đa 1000 sự kiện | Cần reverse proxy/WAF cho DoS tầng mạng; kẻ xấu có thể cố ý làm khóa tài khoản |
| T11 | E | Nâng quyền qua DLL hijacking hoặc ghi vào thư mục agent | Cao | Trẻ | ACL chỉ SYSTEM/Administrators ghi; venv trong ProgramData | Bản Python dùng chung sao ra `C:\Python3xx` cần được kiểm tra quyền ghi |
| T12 | — | Chính trẻ là tác nhân tấn công (DNS, VPN, Safe Mode…) | Cao | Trẻ | Phân tích 9 kỹ thuật ở mục M3 của báo cáo kỹ thuật | Không có biện pháp tuyệt đối; kết hợp giáo dục và thỏa thuận |
| T13 | — | Lạm dụng làm phần mềm theo dõi người lớn (stalkerware) | Rất cao | Người dùng xấu | Không có chế độ ẩn; biểu tượng khay và thông báo khi khởi động; agent tự dừng nếu không hiển thị được (`runtime._tray_watchdog`); không thu nội dung và vị trí; ghi `agent_stopped` | Chỉ giảm, không chặn tuyệt đối. **Cấm cài trên máy người lớn khi họ không biết.** Phạm vi hợp pháp: con chưa thành niên, phụ huynh đồng ý, trẻ biết |
| T14 | S | Giả mạo gói cập nhật/script cài đặt từ máy chủ trung gian | Cao | Mạng LAN, Kẻ tấn công MITM | Xác thực chữ ký/hash bản phát hành; kiểm tra SHA-256 trước khi chạy | Phụ thuộc nguồn phân phối nếu người dùng bỏ qua cảnh báo |
| T15 | S | Giả mạo danh tính thiết bị bằng `device_id` trùng lặp | Trung bình | Thiết bị nội bộ | Cấp khóa riêng và chứng chỉ/token gắn chặt với từng thiết bị | Thiết bị bị sao chép ảnh đĩa (clone) cần thu hồi thủ công |
| T16 | S | Giả mạo phản hồi DNS nội bộ (DNS spoofing) để vượt lọc tên miền | Cao | Trẻ, mạng LAN | Chuyển hướng DNS qua proxy/DoH có kiểm soát; ghi nhật ký bất thường | Chưa có DNSSEC xác thực đầy đủ ở mọi mạng |
| T17 | S | Giả mạo yêu cầu gia hạn/mở khóa từ phía máy trạm | Trung bình | Trẻ | Yêu cầu xác thực phiên phụ huynh trên Dashboard trước khi đổi luật | Lộ thiết bị phụ huynh đang mở phiên |
| T18 | S | Giả mạo tiêu đề nguồn gốc hoặc header chuyển tiếp tới API | Trung bình | Kẻ tấn công web | Không tin header tự khai; kiểm tra auth/CSRF và cấu hình CORS/proxy | Cấu hình sai reverse proxy làm lộ thông tin gốc |
| T19 | S | Giả mạo thông báo hệ thống / cảnh báo của OGK-Agent | Thấp | Trẻ, mã độc cục bộ | Hiển thị trạng thái qua khay hệ thống chuẩn và đồng bộ từ máy chủ | Trẻ dễ nhầm lẫn nếu có thông báo giả mạo |
| T20 | T | Sửa đổi tệp cấu hình cục bộ (`config.py`/JSON) để tắt kiểm soát | Cao | Trẻ, mã độc | Bảo vệ thư mục bằng ACL, kiểm tra tính toàn vẹn khi khởi động | Quyền ghi bị mở sai nếu cài đặt thủ công |
| T21 | T | Sửa đổi danh sách phân loại tên miền (`classification.csv`) | Trung bình | Trẻ, người dùng cục bộ | Ưu tiên chính sách ký từ máy chủ; phát hiện sai lệch khi đồng bộ | Chưa khóa băm riêng cho từng tệp dữ liệu tĩnh |
| T22 | T | Can thiệp gói tin đồng bộ giữa agent và server | Cao | Mạng LAN | Mã hóa TLS 1.2+, kiểm tra HMAC/chữ ký chính sách | Lộ khóa ký phía máy chủ |
| T23 | T | Sửa đổi tham số truy vấn/payload trên Dashboard (tampering) | Trung bình | Trình duyệt bị can thiệp | Kiểm tra schema Pydantic, giới hạn phạm vi giá trị phía máy chủ | Lỗi logic nghiệp vụ nếu thiếu kiểm tra biên |
| T24 | T | Chèn mã giao diện hoặc thay đổi hành vi JS phía trình duyệt | Cao | Kẻ tấn công XSS/MITM | CSP `default-src 'self'`, dùng `textContent`, bật HTTPS | `style-src` còn cho phép `unsafe-inline` |
| T25 | T | Sửa đổi bản ghi sự kiện trước khi gửi lô (`events`) | Trung bình | Trẻ, tiến trình cục bộ | Xác thực định dạng, gắn dấu thời gian và kiểm tra giới hạn lô | Chưa ký số từng sự kiện từ phía agent |
| T26 | R | Chối bỏ việc tắt/bỏ qua cảnh báo trên khay hệ thống | Trung bình | Trẻ | Ghi sự kiện `agent_stopped` và đồng bộ trạng thái về máy chủ | Mất kết nối kéo dài làm trễ đồng bộ nhật ký |
| T27 | R | Chối bỏ thao tác khóa/mở khóa máy từ xa của phụ huynh | Trung bình | Phụ huynh | Lưu nhật ký thao tác kèm tài khoản, thời điểm và địa chỉ IP | Thiếu chữ ký số chống chối bỏ ở cấp ứng dụng |
| T28 | R | Chối bỏ việc xuất hoặc xóa dữ liệu (`purge_data`) | Trung bình | Quản trị viên | Ghi nhận bản ghi kiểm toán trước/sau khi xóa dữ liệu | Quản trị viên có quyền xóa trực tiếp CSDL |
| T29 | R | Chối bỏ việc gửi yêu cầu xin thêm giờ/mở ứng dụng | Thấp | Trẻ | Lưu lịch sử yêu cầu và trạng thái duyệt trên máy chủ | Không có xác thực sinh trắc học của người gửi |
| T30 | R | Chối bỏ nguồn gốc sự kiện chặn DNS/ứng dụng | Trung bình | Trẻ, máy trạm | Gắn `device_id`, phiên làm việc và bộ đếm thứ tự sự kiện | Đồng hồ lệch có thể làm khó đối chiếu mốc thời gian |
| T31 | R | Xóa hoặc làm mất dấu vết nhật ký cục bộ (`agent.log`) | Trung bình | Trẻ, mã độc | Chuyển tiếp sự kiện định kỳ lên máy chủ; hạn chế quyền xóa | Không có SIEM/syslog tập trung ngoài máy chủ |
| T32 | R | Chối bỏ việc thay đổi cấu hình chứng chỉ/TLS khi triển khai | Trung bình | Kỹ thuật viên | Ghi chú phiên bản cấu hình và đối chiếu mã băm SHA-256 | Triển khai thủ công thiếu quy trình phê duyệt |
| T33 | I | Lộ thông tin qua nhật ký lỗi hoặc stack trace API | Trung bình | Người dùng ngoài | Tắt chế độ debug chi tiết; trả thông điệp lỗi chuẩn hóa | Lộ chi tiết hạ tầng nếu cấu hình sai máy chủ |
| T34 | I | Lộ token/bí mật qua bộ nhớ đệm trình duyệt hoặc lịch sử | Trung bình | Thiết bị dùng chung | Dùng cookie `HttpOnly`, `Secure`, `SameSite=Lax`, `no-store` | Trình duyệt cũ hoặc tiện ích mở rộng độc hại |
| T35 | I | Suy luận thói quen của trẻ qua metadata lưu lượng/kích thước gói | Trung bình | Mạng LAN, ISP | Dùng TLS cho kênh điều khiển và DoH cho truy vấn hỗ trợ | Metadata thời gian vẫn có thể bị quan sát |
| T36 | I | Lộ khóa mã hóa AES-GCM hoặc khóa HMAC đặt cạnh dữ liệu | Cao | Kẻ tấn công máy chủ | Tách biến môi trường/DPAPI; hạn chế quyền đọc thư mục dữ liệu | Rủi ro cấu hình mặc định khi chạy demo |
| T37 | I | Lộ danh sách ứng dụng/tên miền qua phản hồi lỗi hoặc autocomplete | Thấp | Người dùng cục bộ | Phân quyền truy cập theo hồ sơ; giới hạn dữ liệu trả về | Trẻ vẫn thấy ứng dụng đang chạy trên máy của mình |
| T38 | I | Lộ thông tin tài khoản quản trị qua thông báo đăng ký/đăng nhập | Trung bình | Kẻ dò quét | Thông điệp lỗi chung, giới hạn tần suất và khóa tạm thời | Lộ email/tên đăng nhập nếu dùng lại ở dịch vụ khác |
| T39 | D | Làm cạn kiệt dung lượng đĩa do ghi log hoặc sự kiện liên tục | Trung bình | Trẻ, máy chủ | Giới hạn kích thước lô (1000 sự kiện), chính sách lưu 90 ngày | Chưa cấu hình xoay vòng tự động cho mọi tệp log |
| T40 | D | Chặn tiến trình đồng bộ (`sync.py`) gây trễ cập nhật chính sách | Trung bình | Mạng nội bộ, trẻ | Cơ chế thử lại (backoff) và lưu chính sách dự phòng cục bộ | Mất kết nối dài làm chính sách không cập nhật kịp |
| T41 | D | Gửi gói DNS dị dạng làm treo hoặc sập `dnsproxy` | Cao | Mạng cục bộ | Bắt ngoại lệ khi phân tích gói tin; rơi về cấu hình an toàn | Cần kiểm thử fuzzing bổ sung cho mọi loại bản tin |
| T42 | D | Làm ngập hàng đợi yêu cầu xin thêm giờ từ máy trạm | Thấp | Trẻ | Giới hạn tần suất gửi yêu cầu và gom nhóm trên Dashboard | Phụ huynh có thể bị làm phiền nếu không tắt thông báo |
| T43 | D | Cấu hình sai DNS loopback khiến toàn bộ máy mất mạng sau dừng agent | Cao | Cấu hình/sự cố | Khôi phục DNS khi dừng chuẩn; hướng dẫn đặt lại trong tài liệu | Chưa tự khôi phục hoàn toàn nếu dịch vụ bị kill đột ngột |
| T44 | D | Khóa tài khoản phụ huynh hàng loạt do cố tình nhập sai mật khẩu | Trung bình | Bất kỳ | Giới hạn theo IP kết hợp khóa tạm thời 15 phút | Kẻ tấn công phân tán vẫn có thể gây gián đoạn tạm thời |
| T45 | E | Lợi dụng quyền `SYSTEM` của dịch vụ để ghi đè tệp ngoài phạm vi | Cao | Mã độc/lỗi mã | Cô lập đường dẫn làm việc, kiểm tra quyền trước khi ghi | Rủi ro nếu có lỗ hổng path traversal chưa phát hiện |
| T46 | E | Lợi dụng tiến trình khay hệ thống (tray) để tiêm mã vào tiến trình khác | Cao | Trẻ, mã độc | Giảm đặc quyền tray; không nhúng quyền quản trị vào giao diện | Phụ thuộc bản vá bảo mật của hệ điều hành |
| T47 | E | Vượt kiểm soát phân quyền qua thay đổi vai trò trong CSDL/API | Cao | Người dùng đặc quyền | Kiểm tra vai trò ở mọi endpoint; không tin dữ liệu từ client | Lỗi cấu hình phân quyền khi nâng cấp phiên bản |
| T48 | E | Lợi dụng script cài đặt/gỡ cài đặt (`.ps1`, `.bat`) chạy với quyền cao | Cao | Môi trường cài đặt | Kiểm tra đường dẫn tuyệt đối, tránh thực thi chuỗi chưa kiểm chứng | Cần ký mã (code signing) khi phân phối chính thức |
| T49 | E | Tấn công chuỗi cung ứng qua gói phụ thuộc (`requirements.txt`) | Cao | Chuỗi cung ứng | Cố định phiên bản/hash gói; kiểm tra trước khi cài trên máy sạch | Phụ thuộc kho gói bên ngoài khi thiếu mirror nội bộ |
| T50 | E | Leo thang từ tài khoản trẻ thông qua dịch vụ cục bộ mở cổng | Cao | Trẻ | Ràng buộc `local_api` chặt chẽ; xác thực nguồn gọi | Cần siết quyền đọc token cục bộ cho nhóm Users |
| T51 | E | Lợi dụng cơ chế khôi phục dịch vụ để chạy nhị phân thay thế | Trung bình | Kẻ có quyền ghi | Khóa ACL thư mục cài đặt chỉ cho `SYSTEM` và `Administrators` | Cần kiểm tra quyền thư mục cha/venv khi triển khai |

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
