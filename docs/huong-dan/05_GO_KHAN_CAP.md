# Gỡ khẩn cấp: máy bị khóa, quay về màn hình đăng nhập liên tục

Dùng khi sau khi cài OpenGuard Kids, tài khoản Windows của bạn **vừa đăng nhập đã bị đưa về màn hình đăng nhập/khóa**, lặp đi lặp lại và không dùng được máy.

## Chuyện gì đang xảy ra?
Chương trình đang ở trạng thái **“hết giờ / ngoài khung giờ”** (ví dụ cài buổi tối, sau 21:00, trong khi luật mặc định cho phép dùng máy 06:00–21:00) và **khóa tài khoản đang đăng nhập**, cứ vài giây khóa lại một lần. Với bản **trước v1.2.6** điều này xảy ra cả với **tài khoản quản trị**, nên người cài đặt tự khóa mình.

*(Mã chương trình không có lệnh tắt hay khởi động lại máy. Nếu máy **thật sự khởi động lại** – thấy logo Windows xuất hiện lại – hãy làm các bước dưới đây rồi gửi cho người hỗ trợ tệp `C:\ProgramData\OpenGuardKids\agent.log` và nhật ký **Event Viewer → Windows Logs → System**.)*

## Cách gỡ chắc chắn nhất: vào Safe Mode
Trong Safe Mode, dịch vụ của chương trình **không chạy**, nên bạn dùng được máy bình thường để gỡ.

**1. Vào Safe Mode**
1. Ở **màn hình đăng nhập**, bấm biểu tượng **nguồn** (góc dưới bên phải).
2. **Giữ phím Shift** và bấm **Restart**.
3. Màn hình xanh hiện ra: **Troubleshoot** → **Advanced options** → **Startup Settings** → **Restart**.
4. Khi máy khởi động lại, nhấn phím **4** (hoặc **F4**) để vào **Safe Mode**.
5. Đăng nhập bằng tài khoản quản trị.

**2. Tắt và gỡ chương trình**
Bấm **Start**, gõ `cmd`, **chuột phải** vào *Command Prompt* → **Run as administrator**. Dán từng dòng:

```
sc config OpenGuardKids start= disabled
sc stop OpenGuardKids
powershell -NoProfile -Command "Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }"
powershell -NoProfile -Command "Remove-NetFirewallRule -DisplayName OGK-Block-DNS -ErrorAction SilentlyContinue"
reg delete HKLM\Software\Microsoft\Windows\CurrentVersion\Run /v OpenGuardKidsTray /f
```

Ý nghĩa: tắt dịch vụ không cho tự chạy; trả DNS và tường lửa về mặc định (nếu bỏ bước này, máy có thể mất Internet vì DNS vẫn trỏ về 127.0.0.1); bỏ biểu tượng khay tự chạy.

**3. Khởi động lại bình thường**: Start → Power → **Restart** (hoặc gõ `shutdown /r /t 0`). Máy vào Windows như cũ.

## Gỡ hẳn sau khi vào lại được
- Đã cài bằng **OGKSetup.exe**: mở cmd quản trị, chạy
  `C:\ProgramData\OpenGuardKids\app\OGKSetup.exe uninstall --force`
  (kết quả ghi ở `%TEMP%\ogk-install.log`).
- Đã cài bằng **script**: PowerShell quản trị, chạy `.\agent\uninstall_windows.ps1 -Force` trong thư mục bộ cài.
- Hoặc gỡ qua trang quản lý: **Thiết bị → Gỡ máy này**.

## Lối thoát khẩn cấp có sẵn (từ v1.2.6)
Nếu còn vào được cmd quản trị dù chỉ vài giây (hoặc đang ở Safe Mode), tạo tệp **`STOP`** để chương trình tự nhả mọi cưỡng chế khi chạy lại:
```
echo x > C:\ProgramData\OpenGuardKids\STOP
```
Chỉ tài khoản **quản trị** tạo được tệp này (tài khoản thường của trẻ không ghi được vào thư mục đó).

## Tránh lặp lại
| Việc nên làm | Vì sao |
|---|---|
| Cho con dùng **tài khoản Windows thường** (không phải quản trị) | Từ v1.2.6 tài khoản **quản trị được miễn** khóa máy/đóng ứng dụng, để bố mẹ không tự khóa mình. Tài khoản thường mới bị áp dụng luật |
| Lần đầu cài với ô **Chỉ quan sát** (và xem `06_THU_LOC_WEB_AN_TOAN.md`) | Chỉ quan sát: **không khóa máy, không đóng ứng dụng**; web vẫn được chặn nếu không tích *Không bật lọc web* |
| Thử trên **máy ảo** hoặc máy phụ trước | Máy chính không bị ảnh hưởng nếu có lỗi |
| Khi thử khóa/hạn mức, đăng nhập bằng **tài khoản thường** | Tài khoản quản trị sẽ **không** bị khóa (đúng thiết kế) nên không thấy hiệu ứng |
| Muốn thử khóa ngay trên tài khoản quản trị (chỉ để kiểm tra) | `OGKSetup.exe` không có tùy chọn này trên giao diện; dùng `python -m ogk_agent config set enforce_admins true` **và hiểu rủi ro tự khóa** (hãy mở sẵn cách vào Safe Mode) |
