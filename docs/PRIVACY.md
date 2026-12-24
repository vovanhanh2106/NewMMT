# Chính sách dữ liệu và quyền riêng tư

| Thuộc tính | Nội dung |
|---|---|
| Hệ thống | OpenGuard Kids 1.0.0 |
| Phiên bản tài liệu | 1.1 |
| Ngày cập nhật | 24/12/2026 |
| Đối tượng đọc | Phụ huynh, người vận hành, người đánh giá |

## 1. Nguyên tắc và căn cứ

**Tối thiểu dữ liệu (NT2):** trường nào không giải thích được mục đích thì không đưa vào lược đồ sự kiện.

**Căn cứ tham chiếu:** Nghị định 13/2023/NĐ-CP (bảo vệ dữ liệu cá nhân; dữ liệu của trẻ em cần sự đồng ý của cha mẹ hoặc người giám hộ) và Luật Trẻ em 2016. Người triển khai cần đối chiếu văn bản pháp luật đang có hiệu lực tại thời điểm sử dụng.

**Ghi nhận đồng ý:** tại bước **ghép đôi** (mã 8 ký tự, hiệu lực 10 phút, dùng một lần), nhật ký kiểm toán ghi sự kiện `device_enrolled`.

## 2. Sự kiện hoạt động (bảng `events`)

Lược đồ gồm đúng 7 trường.

| Trường | Mục đích | Thời hạn | Người xem |
|---|---|---|---|
| `ts` | Biểu đồ theo ngày/tuần, sắp xếp sự kiện | 90 ngày | Phụ huynh sở hữu hồ sơ; trẻ (qua báo cáo tổng hợp) |
| `device_id` | Biết sự kiện đến từ máy nào | 90 ngày | Phụ huynh; không hiển thị cho trẻ |
| `child_id` | Gom báo cáo theo trẻ | 90 ngày | Phụ huynh |
| `type` | Phân loại báo cáo, đếm số lần chặn | 90 ngày | Phụ huynh; trẻ |
| `subject` | Top ứng dụng và tên miền; giải thích lý do chặn | 90 ngày | Phụ huynh; trẻ |
| `duration_sec` | Thời lượng dùng ứng dụng | 90 ngày | Phụ huynh; trẻ |
| `policy_id` | Truy vết luật áp dụng khi chặn (NT4) | 90 ngày | Phụ huynh; trẻ |

**Giá trị `type`:** `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request`, `override_granted`.

**Giá trị `subject`:** tên tệp ứng dụng, tên miền **cấp hai** (ví dụ `youtube.com`) hoặc mã hệ thống cố định (`warn_5m`, `clock_changed`…). Máy chủ từ chối URL đầy đủ.

## 3. Dữ liệu vận hành

| Dữ liệu | Mục đích | Thời hạn | Người xem |
|---|---|---|---|
| `daily_usage` (thiết bị, ngày, số giây, giây được cộng) | Biểu đồ, đối chiếu hạn mức | 90 ngày | Phụ huynh; trẻ |
| Tên trẻ (mã hóa AES-GCM) | Hiển thị trên Dashboard | Đến khi xóa hồ sơ | Phụ huynh |
| Độ tuổi (6–11, 12–14, 15–17) | Chọn luật mặc định | Đến khi xóa hồ sơ | Phụ huynh |
| Email, tên hiển thị, băm mật khẩu (scrypt), bí mật TOTP (mã hóa) | Đăng nhập | Chưa có chức năng xóa tài khoản | Chủ tài khoản (mật khẩu không đọc lại được) |
| Băm vân tay thiết bị (SHA-256 của MachineGuid và hostname) | Nhận diện thiết bị, không lưu GUID thô | Đến khi xóa hồ sơ | Hệ thống |
| Tên máy (hostname) | Phân biệt thiết bị | Đến khi xóa hồ sơ | Phụ huynh |
| Khóa HMAC chính sách (mã hóa) | Ký chính sách | Đến khi xóa hồ sơ | Chỉ máy chủ và agent |
| Luật (mọi phiên bản) | Áp dụng và truy vết | Đến khi xóa hồ sơ | Phụ huynh |
| Nhật ký kiểm toán (ai, lúc nào, IP, giá trị cũ/mới) | Giải trình | Mục gắn hồ sơ: đến khi xóa hồ sơ. Mục tài khoản (đăng nhập, IP): không tự xóa | Phụ huynh (đầy đủ); trẻ (tóm tắt, không có IP) |
| Yêu cầu của trẻ, **lời nhắn tự do** (tối đa 300 ký tự) và phản hồi | Trẻ có tiếng nói (NT3) | 90 ngày | Phụ huynh; trẻ |
| Phiên đăng nhập (băm token) | Duy trì phiên 12 giờ | Xóa sau khi hết hạn | Hệ thống |
| Dấu vết thiết bị đã xóa hồ sơ | Để agent ngoại tuyến tự gỡ | 90 ngày | Hệ thống |

Trạng thái thu hồi thiết bị không xóa bản ghi thiết bị; muốn xóa hẳn phải xóa hồ sơ.

## 4. Dữ liệu lưu trên máy của trẻ

Thư mục `C:\ProgramData\OpenGuardKids`:

| Tệp | Nội dung | Ghi chú |
|---|---|---|
| `agent.db` | Chính sách, thời gian đã dùng, sự kiện chờ gửi | Sự kiện bị xóa sau khi gửi thành công |
| `secrets.bin` | Token và khóa chính sách (DPAPI) | Chỉ SYSTEM và Administrators đọc được |
| `agent.log` | Nhật ký chạy, **có thể chứa tên miền và ứng dụng bị chặn** | Không tự xoay vòng, không tự xóa |

Người dùng khác trên cùng máy có quyền đọc thư mục này (trừ `secrets.bin`).

## 5. Chia sẻ với bên thứ ba

Hệ thống không gửi báo cáo hay sự kiện cho bên thứ ba. Tuy nhiên, để phân giải tên miền, **mọi truy vấn DNS được cho phép của máy trẻ được gửi tới Cloudflare (`1.1.1.1`) qua DoH**. Cloudflare nhận được tên miền đầy đủ được truy vấn và địa chỉ IP công cộng của gia đình, theo chính sách riêng tư của họ.

Nếu chạy đường hầm `cloudflared` (tùy chọn trong `khoi_dong_server.bat`), lưu lượng Dashboard cũng đi qua hạ tầng Cloudflare.

## 6. Dữ liệu không thu thập

- Phím gõ; nội dung tin nhắn, email, tài liệu.
- Ảnh chụp màn hình; tiêu đề cửa sổ.
- URL đầy đủ, đường dẫn, tham số truy vấn; nội dung tìm kiếm.
- Vị trí, camera, micro.

## 7. Quyền của chủ thể dữ liệu

| Quyền | Cách thực hiện |
|---|---|
| Xem | Dashboard và màn hình của trẻ dùng **cùng một hàm báo cáo**; màn hình trẻ hiển thị dữ liệu trong ngày |
| Xóa dữ liệu sử dụng | Nút **Xóa toàn bộ dữ liệu của con tôi**: xóa sự kiện, thời gian dùng, yêu cầu trên máy chủ và gửi lệnh `purge_data` tới agent |
| Xóa toàn bộ hồ sơ | **Xóa hồ sơ**: xóa mọi dữ liệu gắn với trẻ, agent tự gỡ |
| Rút lại đồng ý | Gỡ cài đặt bằng mật khẩu phụ huynh (có ghi sự kiện), thu hồi thiết bị hoặc xóa hồ sơ |
| Tự động xóa | Tác vụ nền chạy mỗi giờ, xóa dữ liệu quá 90 ngày |

**Giới hạn cần biết:**

- Lệnh `purge_data` chỉ còn hiệu lực trong 1 giờ. Máy trẻ ngoại tuyến lâu hơn sẽ không xóa bộ đệm.
- Lệnh này không xóa `agent.log`.
