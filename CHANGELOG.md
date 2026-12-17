# Thay đổi bản 1.4

**Lưu ý:** các sửa ở `agent/` chỉ tới máy của trẻ khi dựng lại `OGKSetup.exe` (push → GitHub Actions → `scripts\fetch_installer.bat`), rồi gỡ bản cũ và cài lại. Các sửa ở `server/`, `dashboard/`, `scripts/` có hiệu lực ngay khi chạy lại máy chủ.

## Lỗi đã sửa
1. **Chặn example.com báo 5 lần dù chỉ vào 2 lần.** Agent tự kiểm tra sức khỏe mỗi 15 giây bằng `example.com`; khi phụ huynh chặn tên miền đó, mỗi lần tự kiểm tra bị đếm là "bị chặn" và hiện thông báo. Nay dùng `www.msftconnecttest.com` (`HEALTH_HOST`, luôn được miễn chặn, không ghi sự kiện).
2. **Không chặn được Facebook/example.com trên trình duyệt.** Bằng chứng: thông báo chặn chỉ do bộ tự kiểm tra tạo ra, trình duyệt không đi qua bộ lọc. Nguyên nhân nghi ngờ nhất: Windows ưu tiên DNS IPv6 do router cấp. Nay DNS proxy nghe thêm `[::1]` và agent đặt DNS IPv6 = `::1`. Công cụ chẩn đoán (nút *Kiểm tra bộ lọc web*) thêm phép thử thật qua Windows và liệt kê DNS từng card mạng. **Chưa chạy thử trên Windows thật.**
3. **Gỡ chặn xong "Luật tên miền riêng" vẫn hiện Chặn.** Dashboard dùng chính sách cũ đã tải; nay tải lại mỗi lần mở trang (cũng tránh việc bấm Lưu ghi đè luật vừa duyệt).
4. **Sau khi gỡ máy, chương trình vẫn nằm trong C:\ProgramData.** Nay gỡ hẳn dịch vụ, xóa chương trình + dữ liệu (tệp .cmd chạy ngầm, thử lại tới khi xóa được), xóa lối tắt và thư mục Start Menu.
5. **Không thấy biểu tượng sau khi cài.** Tray dựng sau ~10 giây (trước 45 giây), một Tray mỗi phiên, tự đưa biểu tượng ra thanh tác vụ (Windows 11), hiện bóng thông báo, ghi lỗi vào `%TEMP%\ogk-tray.log`.
6. **Link Cloudflare không dùng được.** Dùng HTTP/2 + IPv4 (QUIC hay bị chặn), chỉ báo xong khi đường hầm đã nối, chỉ mở trình duyệt khi link thật sự vào được (`scripts/tunnel.ps1`).

## Mới
- **Giao diện điện thoại** (`html[data-ui=mobile]`): tự bật khi màn hình hẹp/cảm ứng, hoặc ép bằng nút 📱/🖥 trên đầu trang. Thanh tab đáy, thanh Lưu dính nằm trên thanh tab, lịch tuần chạm từng khung 30 phút, bảng thành thẻ, hộp thoại trượt từ đáy, nút ≥ 44 px.
