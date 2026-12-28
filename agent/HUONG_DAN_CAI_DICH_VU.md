# Hướng dẫn cài dịch vụ OGK-Agent

## Cài đặt trên máy của trẻ

**Điều kiện bắt buộc**

- Trẻ đã được giải thích và đồng ý (đọc cùng con [docs/PRIVACY_TRE_EM.md](../docs/PRIVACY_TRE_EM.md)).
- Tài khoản Windows của trẻ là tài khoản **Standard**, không thuộc nhóm Administrators.
- Chỉ cài trên máy của con bạn. Không cài trên máy người khác khi họ không biết.
- Nên thử trên máy phụ hoặc máy ảo trước, vì bộ cài thay đổi DNS và tường lửa.

**Bước 1.** Cài Python (mục 2.2 của [README](../README.md)) và chép **toàn bộ thư mục dự án** sang máy trẻ (bộ cài cần cả `agent` và `common`).

**Bước 2.** Trên Dashboard: hồ sơ của con → **Thiết bị** → **Tạo mã ghép**.

**Bước 3.** Mở PowerShell **Run as Administrator**, trong vòng 10 phút kể từ khi tạo mã:

```powershell
cd C:\OGK\agent
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1 -Server https://192.168.1.25:8443 -Pin <MÃ_GHIM> -Code <MÃ_GHÉP>
```

Bộ cài tự thực hiện:

1. Gỡ bản cài cũ (nếu có), tạo `C:\ProgramData\OpenGuardKids` và phân quyền.
2. Tạo môi trường Python riêng và cài thư viện.
3. Ghép đôi với máy chủ (ghi nhận sự đồng ý của phụ huynh).
4. Đăng ký dịch vụ Windows `OpenGuardKids`, tự khởi động lại khi lỗi.
5. Cho biểu tượng khay tự chạy khi đăng nhập.
6. Trỏ DNS về `127.0.0.1`, chặn cổng 53 ra ngoài, tắt DNS mã hóa (DoH) của Chrome và Edge.

**Bước 4. Khởi động lại máy hoặc đăng xuất rồi đăng nhập bằng tài khoản của trẻ.**

**Bước 5. Kiểm tra:**

| Kiểm tra | Cách làm | Kết quả đúng |
|---|---|---|
| Dịch vụ | `Get-Service OpenGuardKids` | `Running` |
| Lọc web | `nslookup facebook.com` (hồ sơ 6–11) | `Non-existent domain` |
| Internet | Mở một trang học tập | Tải bình thường |
| Biểu tượng | Nhìn khay hệ thống | Có biểu tượng OGK |
| Dashboard | Trang chủ | Thấy tên máy vừa ghép |

## Gỡ cài đặt

**Cách 1 – Trên máy trẻ** (PowerShell *Run as Administrator*, máy chủ đang chạy):

```powershell
cd C:\OGK\agent
powershell -ExecutionPolicy Bypass -File .\uninstall_windows.ps1
```

Nhập email và mật khẩu phụ huynh. Bộ gỡ khôi phục DNS, tường lửa, chính sách trình duyệt và xóa dịch vụ. Sau đó có thể xóa `C:\ProgramData\OpenGuardKids`.

**Cách 2 – Từ Dashboard:** bấm **Xóa hồ sơ**. Agent tự tháo khỏi máy trẻ (ngay khi trực tuyến, hoặc ở lần kết nối sau). Dữ liệu của hồ sơ bị xóa vĩnh viễn.

> Nút **Thu hồi thiết bị** chỉ cắt máy khỏi tài khoản, **không** gỡ chương trình. Hãy gỡ agent trước khi thu hồi.

## Xử lý sự cố

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `common is not a valid editable requirement` | Chạy `pip` trong thư mục `server` | Về thư mục gốc rồi chạy lại |
| `running scripts is disabled` | PowerShell chặn script | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| Không tìm thấy Python | Chưa thêm vào PATH, hoặc dùng bản Store | Cài lại từ python.org |
| Tệp `.bat` báo không tìm thấy nhãn (*label*) | Tệp dùng ký tự xuống dòng kiểu Unix | Mở bằng Notepad++, đổi sang *Windows (CR LF)*, lưu lại |
| Ghép đôi thất bại | Mã hết hạn hoặc đã dùng, sai mã ghim | Tạo mã mới; kiểm tra mã ghim và địa chỉ |
| Máy khác không mở được Dashboard | Thiếu `--host 0.0.0.0`, tường lửa chặn, khác mạng | Kiểm tra bước 4 và 5 của Phần 1 |
| Đăng nhập được nhưng không giữ phiên (HTTP) | Chưa đặt `OGK_DEV=1` | Đặt biến rồi chạy lại máy chủ |
| Tài khoản bị khóa | Sai mật khẩu 5 lần | Đợi 15 phút |
| Máy trẻ mất Internet | Dịch vụ OGK không chạy trong khi DNS vẫn là `127.0.0.1` | `Start-Service OpenGuardKids`, hoặc khôi phục mạng (bên dưới) |
| Dịch vụ không khởi động | Cổng 53 bị chiếm, thiếu thư viện | Xem `C:\ProgramData\OpenGuardKids\agent.log`; `Get-NetUDPEndpoint -LocalPort 53` |

**Khôi phục mạng khẩn cấp** (người quản trị máy, PowerShell Administrator):

```powershell
Stop-Service OpenGuardKids -ErrorAction SilentlyContinue
Remove-NetFirewallRule -DisplayName "OGK-Block-DNS" -ErrorAction SilentlyContinue
Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }
ipconfig /flushdns
```

Dịch vụ sẽ áp dụng lại cấu hình khi khởi động. Muốn gỡ hẳn khi không còn máy chủ, chạy thêm `sc.exe delete OpenGuardKids`.
