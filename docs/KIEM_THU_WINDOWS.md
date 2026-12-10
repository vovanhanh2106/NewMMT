# Kiểm thử thủ công trên Windows (việc của người dùng máy Windows)

Các mục dưới đây **chưa từng được chạy** vì môi trường phát triển/kiểm tra là Linux. Hãy chạy theo thứ tự trên **một máy ảo/máy thử** (không dùng máy chính) có tài khoản quản trị riêng và một tài khoản thường dành cho "trẻ". Điền cột Kết quả; mục lỗi hãy gửi lại nội dung `C:\ProgramData\OpenGuardKids\agent.log` để chỉnh mã.

Chuẩn bị: Windows 10/11 x64, Python 3.11+ **cài cho tất cả người dùng** (python.org → "Install for all users"), đã chạy máy chủ (xem `HUONG_DAN_CAI_DAT.md`) và có **mã ghép** mới.

| # | Việc làm | Kỳ vọng | Kết quả |
|---|---|---|---|
| W1 | PowerShell (Admin): `.\agent\install_windows.ps1 -SkipNetwork -Server ... -Code ...` | Cài xong không lỗi; `services.msc` có dịch vụ **OpenGuardKids** (Running, Automatic) | [ĐIỀN] |
| W2 | Đăng nhập tài khoản thường | Biểu tượng OGK hiện ở khay; bấm mở được trang "Hôm nay em đã dùng gì" | [ĐIỀN] |
| W3 | Dashboard → Điều khiển từ xa → Khóa ngay | Máy khóa trong < 5 s (đo bằng đồng hồ bấm giờ) | [ĐIỀN] giây |
| W4 | Với tài khoản thường, mở `C:\ProgramData\OpenGuardKids\secrets.bin` | **Bị từ chối truy cập** (còn `public\local_token` thì đọc được) | [ĐIỀN] |
| W5 | Gỡ (`uninstall`), cài lại **không** `-SkipNetwork` | DNS card mạng = 127.0.0.1; `Get-NetFirewallRule -DisplayName OGK-Block-DNS` có 4 luật; duyệt web bình thường. **Nếu `New-NetFirewallRule` báo lỗi địa chỉ**: ghi lại thông báo lỗi | [ĐIỀN] |
| W6 | `nslookup facebook.com 8.8.8.8` | Hết thời gian chờ (bị firewall chặn) | [ĐIỀN] |
| W7 | Đổi DNS card mạng thành 8.8.8.8 (Admin) rồi chờ ≤ 60 s | Watchdog đặt lại 127.0.0.1; có sự kiện `dns_changed` | [ĐIỀN] |
| W8 | Chrome: bật "Use secure DNS" | `chrome://policy` có `DnsOverHttpsMode=off`, mục bị khóa; ghi lại hành vi | [ĐIỀN] |
| W9 | Thêm quy tắc chặn `notepad.exe` trên dashboard | Mở Notepad → bị đóng + cửa sổ giải thích lý do | [ĐIỀN] |
| W10 | Tài khoản thường: Task Manager kết thúc tiến trình Tray | Tray được dựng lại ≤ ~1 phút, không hiện cửa sổ console | [ĐIỀN] |
| W11 | Tài khoản thường: `sc stop OpenGuardKids` | Bị từ chối | [ĐIỀN] |
| W12 | Đặt lùi đồng hồ 3 giờ (Admin) | Giờ dùng không bị "lấy lại"; có sự kiện `clock_changed` | [ĐIỀN] |
| W13 | Rút mạng 10 phút rồi cắm lại | Vẫn cưỡng chế theo chính sách đã lưu; đồng bộ lại không mất sự kiện | [ĐIỀN] |
| W14 | `uninstall_windows.ps1` (nhập mật khẩu phụ huynh) | DNS về tự động, luật firewall mất, dịch vụ mất, Chrome policy mất | [ĐIỀN] |

Số liệu M4 (độ trễ DNS, CPU/RAM): `python tools\measure_dns_latency.py --proxy 127.0.0.1`, `tools\measure_agent_resources.py`.
Ghi chú: nếu `pywin32` báo "service did not respond", chạy `python -m pywin32_postinstall -install` bằng python trong `C:\ProgramData\OpenGuardKids\venv`.
