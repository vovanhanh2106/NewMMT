# OpenGuard Kids

**Công cụ đồng hành quản lý thời gian dùng máy, không phải phần mềm theo dõi lén.**

OpenGuard Kids giúp phụ huynh và trẻ cùng thống nhất thời gian dùng máy Windows 10/11. Trẻ luôn thấy chương trình đang chạy, biết vì sao bị chặn và có thể gửi yêu cầu lại cho phụ huynh.

## Mục lục

1. [Hệ thống gồm những gì](#1-hệ-thống-gồm-những-gì)
2. [Chuẩn bị](#2-chuẩn-bị)
3. [Chạy thử trên một máy](#3-chạy-thử-trên-một-máy)
4. [Cài nhanh bằng tệp .bat](#4-cài-nhanh-bằng-tệp-bat)
5. [Sử dụng cơ bản](#5-sử-dụng-cơ-bản)
6. [Gỡ cài đặt](#6-gỡ-cài-đặt)
7. [Xử lý sự cố](#7-xử-lý-sự-cố)
8. [Cấu hình](#8-cấu-hình)
9. [Cấu trúc mã nguồn, kiểm thử và giới hạn](#9-cấu-trúc-mã-nguồn-kiểm-thử-và-giới-hạn)

---

## 1. Hệ thống gồm những gì

| Thành phần | Chạy ở đâu | Nhiệm vụ |
|---|---|---|
| **OGK-Server** | Máy phụ huynh hoặc máy chủ trong nhà (Windows/Linux) | Lưu tài khoản, luật, báo cáo; cung cấp API |
| **Dashboard** | Trình duyệt của phụ huynh (máy tính, điện thoại) | Đặt luật, xem báo cáo, khóa máy, duyệt yêu cầu |
| **OGK-Agent** | Máy của trẻ (chỉ Windows 10/11) | Áp dụng luật, lọc web, chặn ứng dụng, hiện biểu tượng ở khay hệ thống |

```
  Điện thoại / máy phụ huynh              Máy chủ                    Máy của trẻ
      [ Dashboard ]  ── HTTPS :8443 ──▶ [ OGK-Server ] ◀── HTTPS ── [ OGK-Agent ]
```


## 2. Chuẩn bị

### 2.1. Yêu cầu

| Máy | Yêu cầu |
|---|---|
| Máy chủ | Windows hoặc Linux, Python 3.11 trở lên, có Internet khi cài thư viện |
| Máy của trẻ | Windows 10/11 x64, Python 3.11 trở lên, có Internet khi cài, quyền Administrator để cài |
| Mạng | Hai máy cùng mạng LAN/Wi-Fi, hoặc máy trẻ truy cập được địa chỉ máy chủ |

### 2.2. Cài Python

1. Tải Python từ [python.org](https://www.python.org/downloads/). Không dùng bản từ Microsoft Store, MSYS2 hay MinGW.
2. Khi cài, tích **Add python.exe to PATH**. Trên máy của trẻ nên chọn cài cho mọi người dùng (*Install for all users*).
3. Mở PowerShell mới và kiểm tra:

```powershell
python --version
```

Kết quả phải là `Python 3.11.x` hoặc cao hơn.

### 2.3. Tải mã nguồn

Tải tệp ZIP của dự án, giải nén vào thư mục đường dẫn ngắn, ví dụ `C:\OGK`. Mở thư mục đó, bạn phải thấy `server`, `agent`, `common`, `dashboard` và tệp `README.md`. Trong tài liệu này, đó là **thư mục gốc**.

## 3. Chạy thử trên một máy

### Bước 1. Xác định địa chỉ IP

Mở PowerShell hoặc Command Prompt và chạy:

```powershell
ipconfig
```

Tìm dòng **IPv4 Address** của card mạng đang sử dụng và ghi lại địa chỉ, ví dụ `192.168.1.25`. Nếu dự định dùng máy này làm máy chủ trong mạng nội bộ, nên đặt địa chỉ IP cố định (DHCP reservation) cho máy chủ trong bộ định tuyến. Nếu IP máy chủ thay đổi, các máy khách có thể phải cấu hình lại địa chỉ máy chủ và ghép đôi lại.

> Máy chủ và agent giao tiếp qua `127.0.0.1`, nên địa chỉ IPv4 vừa ghi lại không được dùng trong các lệnh chạy thử bên dưới. Bước này giúp xác định thông tin mạng của máy và chuẩn bị cho việc kiểm thử trên nhiều thiết bị.


Cách này dùng HTTP ở địa chỉ nội bộ `127.0.0.1`, không cài dịch vụ Windows. Cần ba cửa sổ PowerShell **thường** (không *Run as Administrator*).

> ⚠️ Chế độ chạy thử vẫn **áp dụng luật thật**: có thể khóa màn hình và đóng ứng dụng theo luật bạn đặt. Hãy lưu công việc trước.

### Bước 2. Cài thư viện (cửa sổ 1)

```powershell
cd C:\OGK
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Đầu dòng lệnh hiện `(.venv)` là môi trường đã bật. Trên Linux (chỉ chạy máy chủ): `source .venv/bin/activate`, rồi `pip install -r server/requirements.txt`.

> Luôn chạy `pip install` **từ thư mục gốc**. Nếu chạy trong thư mục `server`, pip báo lỗi `common is not a valid editable requirement`.

### Bước 3. Tạo dữ liệu mẫu và chạy máy chủ (cửa sổ 1)

```powershell
python server/seed.py
cd server
$env:OGK_DEV = "1"
uvicorn ogk_server.main:app --port 8000
```

`seed.py` tạo tài khoản mẫu, hồ sơ trẻ "Bé An" (6–11 tuổi) và in ra một mã ghép. Giữ cửa sổ này mở.

### Bước 4. Đăng nhập Dashboard

Mở <http://127.0.0.1:8000/login>:

| Email | Mật khẩu |
|---|---|
| `phuhuynh@demo.vn` | `MatKhauDemo2026` |

Vào hồ sơ **Bé An** → **Thiết bị** → **Tạo mã ghép**. Mã gồm 8 ký tự, dùng một lần, hết hạn sau 10 phút.

### Bước 5. Chạy agent (cửa sổ 2)

Thay `<MÃ_GHÉP>` bằng mã vừa tạo (bỏ cả dấu `< >`).

```powershell
cd C:\OGK
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
cd agent
$env:OGK_HOME = "$env:USERPROFILE\ogk-test"
python -m ogk_agent enroll --server http://127.0.0.1:8000 --pin dev --code <MÃ_GHÉP>

# Đổi cổng DNS sang 5353 để không đụng vào DNS của máy
$f = "$env:OGK_HOME\config.json"
(Get-Content $f) -replace '"dns_port": 53\b','"dns_port": 5353' | Set-Content $f

python -m ogk_agent run
```

> **Nếu gặp lỗi cổng đang được sử dụng:** kiểm tra tiến trình hoặc dịch vụ đang chiếm cổng DNS. Có thể đổi `dns_port` trong `config.json` sang một cổng UDP còn trống, rồi dùng đúng cổng đó khi kiểm tra bằng `nslookup -port=<cổng>`. Không chọn cổng đang được một dịch vụ khác sử dụng.

### Bước 6. Mở biểu tượng của trẻ (cửa sổ 3)

```powershell
cd C:\OGK
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
cd agent
$env:OGK_HOME = "$env:USERPROFILE\ogk-test"
python -m ogk_agent tray
```

Biểu tượng tròn màu xanh xuất hiện cạnh đồng hồ (có thể nằm trong mũi tên `^`). Bấm vào để mở trang của trẻ. Hãy chạy bước này ngay sau bước 5: nếu không có biểu tượng, agent sẽ tự dừng sau vài phút.

### Bước 7. Kiểm tra lọc web

```powershell
nslookup -port=5353 facebook.com 127.0.0.1
nslookup -port=5353 vnexpress.net 127.0.0.1
```

Với hồ sơ 6–11 tuổi, `facebook.com` phải bị từ chối (`Non-existent domain`), `vnexpress.net` phải trả về địa chỉ IP. Ở chế độ này trình duyệt **không** bị lọc vì DNS của máy chưa đổi.

> **Lưu ý khi chạy:** Không nên kết luận DNS proxy bị lỗi chỉ vì `nslookup` báo `No response from server` khi truy vấn cổng tùy chỉnh. Script kiểm tra đơn giản có thể chỉ gửi một truy vấn UDP loại bản ghi A đến `127.0.0.1` tại cổng đã cấu hình; trong khi `nslookup` của Windows có thể gửi thêm truy vấn PTR cho `127.0.0.1`, truy vấn AAAA hoặc các loại bản ghi khác, đồng thời có thời gian chờ ngắn. Vì vậy, thông báo không phản hồi có thể xuất hiện dù proxy vẫn đang chạy. Hãy đối chiếu bằng truy vấn phù hợp và nhật ký của agent.
>
> Việc mở được `facebook.com` trên Chrome của máy chính cũng không chứng minh bộ lọc đang hoạt động sai: `dns_port` được đổi sang `5353` để tránh can thiệp DNS mặc định của máy. Chrome/Windows vẫn có thể gửi truy vấn DNS qua cổng 53, không tự chuyển sang cổng thử nghiệm `5353`. Muốn kiểm tra việc chặn ngay trong trình duyệt hoặc bắt gói DNS mặc định trên cổng 53, hãy thực hiện trên máy ảo hoặc máy thử riêng, không thay đổi DNS của máy đang dùng hằng ngày.

> **Kiểm thử toàn vẹn:** Nếu muốn kiểm tra đầy đủ luồng giao tiếp giữa máy chủ và máy trẻ, nên sử dụng hai máy riêng biệt hoặc một máy thật kết hợp máy ảo. Chạy tất cả thành phần trên cùng một máy có thể gây xung đột cổng và các lỗi ngoài dự kiến, đồng thời không mô phỏng đầy đủ môi trường triển khai thực tế.

### Dừng và dọn dẹp

Nhấn `Ctrl + C` ở cửa sổ agent và máy chủ, thoát cửa sổ tray. Xóa dữ liệu thử:

```powershell
Remove-Item -Recurse -Force "$env:USERPROFILE\ogk-test"
```

### Để mở trong điện thoại

Lấy địa chỉ IP: chạy `ipconfig` và ghi lại dòng IPv4 Address, ví dụ `192.168.1.25`.

Mở cổng cho máy khác vào. Trong PowerShell mở bằng Run as Administrator:

```powershell
New-NetFirewallRule -DisplayName "OGK server" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
```

Nếu mạng của bạn đang là "Public", đổi `-Profile Private` thành `-Profile Any`.

Chạy server nhận kết nối từ ngoài. Trong thư mục `server`, với `(.venv)` bật:

```powershell
$env:OGK_DEV = "1"
uvicorn ogk_server.main:app --host 0.0.0.0 --port 8000
```

Chữ `--host 0.0.0.0` là bắt buộc, nếu thiếu thì máy 2 không vào được.

Ở trên điện thoại: Điện thoại cùng Wi-Fi với máy 1, mở trình duyệt vào `http://<IP máy 1>:8000/login` (ví dụ `http://192.168.1.25:8000/login`).

Trong khi chạy `khoi_dong_server.bat` nó sẽ cho link để điện thoại mở vào.

## 4. Cài nhanh bằng tệp .bat

Hai tệp ở thư mục gốc tiện cho demo. Hãy đọc lưu ý trước khi chạy.

### 4.1. `khoi_dong_server.bat` (máy chủ)

Nhấp chuột phải → **Run as administrator** (để mở được tường lửa). Tệp tự tạo `.venv`, cài thư viện, tạo chứng chỉ, tạo dữ liệu mẫu (lần đầu) và chạy máy chủ tại `https://localhost:8443`.

> ⚠️ Lưu ý:
> - Lần chạy đầu tạo tài khoản quản trị mẫu với **mật khẩu công khai**. Chỉ dùng để demo.
> - Nếu máy có cài `cloudflared`, tệp sẽ **mở máy chủ ra Internet** qua đường hầm. Cùng với tài khoản mẫu, người lạ có thể đăng nhập.
> - Chứng chỉ tạo tự động ghi tên `localhost`. Máy trẻ vẫn kết nối được vì so khớp bằng mã ghim.

### 4.2. `cai_dat_nhanh.bat` (máy của trẻ)

Nhấp đúp, chấp nhận quyền Administrator, nhập địa chỉ máy chủ (ví dụ `https://192.168.1.25:8443`) và mã ghép. Luôn nhập địa chỉ của bạn, vì giá trị mặc định trong tệp chỉ đúng với mạng của người viết.

> ⚠️ Tệp này dọn dẹp rất mạnh trước khi cài:
> - Xóa toàn bộ `C:\ProgramData\OpenGuardKids`.
> - Xóa **mọi luật tường lửa có tên chứa `OGK`, `OpenGuard` hoặc `DNS`**, kể cả luật DNS có sẵn của Windows hay phần mềm khác.
> - Đưa DNS của mọi card mạng về tự động (mất DNS tĩnh đã đặt).
> - Đóng mọi tiến trình `pythonw.exe`.
> - Tự lấy mã ghim từ máy chủ đang kết nối, không đối chiếu. Chỉ dùng trong mạng tin cậy.
>
> Không chạy tệp này trên máy đang dùng cho công việc khác. Tệp thực hiện các thay đổi hệ thống được liệt kê ở trên.

## 5. Sử dụng cơ bản

### Phụ huynh

| Mục trên Dashboard | Dùng để |
|---|---|
| Tổng quan | Xem thời gian đã dùng, còn lại, cộng thêm 15 phút |
| Ứng dụng & Khung giờ | Đặt hạn mức ngày, lịch tuần, chặn hoặc cho phép ứng dụng |
| Lọc web | Chọn cách xử lý từng nhóm trang, thêm tên miền riêng |
| Báo cáo | Biểu đồ thời gian, ứng dụng và trang dùng nhiều |
| Yêu cầu | Đồng ý hoặc từ chối yêu cầu của con |
| Điều khiển từ xa | Khóa, mở khóa, cộng giờ, tạm nghỉ kiểm soát |
| Thiết bị | Tạo mã ghép, thu hồi máy, xóa dữ liệu |
| Nhật ký | Xem ai đổi luật, lúc nào |
| Hồ sơ & Độ tuổi | Thông tin hồ sơ, luật mặc định theo tuổi |

> Chế độ **Chỉ cho phép theo danh sách** chặn mọi ứng dụng ngoài thư mục hệ thống chưa được cho phép, kể cả trình duyệt và `python.exe`/`pythonw.exe` mà agent dùng. Hãy thêm đủ các tệp này vào danh sách cho phép trước khi bật.

### Trẻ

Bấm biểu tượng OGK để: xem còn bao nhiêu phút, xin thêm giờ, báo trang bị chặn nhầm, xem máy ghi nhận gì và ai đã đổi luật.

## 6. Gỡ cài đặt

**Gỡ từ Dashboard:** bấm **Xóa hồ sơ**. Agent tự tháo khỏi máy trẻ (ngay khi trực tuyến, hoặc ở lần kết nối sau). Dữ liệu của hồ sơ bị xóa vĩnh viễn.

> Nút **Thu hồi thiết bị** chỉ cắt máy khỏi tài khoản, **không** gỡ chương trình. Hãy gỡ agent trước khi thu hồi.

## 7. Xử lý sự cố

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `common is not a valid editable requirement` | Chạy `pip` trong thư mục `server` | Về thư mục gốc rồi chạy lại |
| `running scripts is disabled` | PowerShell chặn script | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| Không tìm thấy Python | Chưa thêm vào PATH, hoặc dùng bản Store | Cài lại từ python.org |
| Tệp `.bat` báo không tìm thấy nhãn (*label*) | Tệp dùng ký tự xuống dòng kiểu Unix | Mở bằng Notepad++, đổi sang *Windows (CR LF)*, lưu lại |
| Ghép đôi thất bại | Mã hết hạn hoặc đã dùng, sai mã ghim | Tạo mã mới; kiểm tra mã ghim và địa chỉ |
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

## 8. Cấu hình

### Biến môi trường máy chủ

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OGK_DEV` | tắt | `1`: cho phép HTTP, bật `/api/docs`. Chỉ dùng khi phát triển |
| `OGK_SECRET` | tự tạo trong `data/.secret` | Khóa ký token (base64, 32 byte) |
| `OGK_DATA_KEY` | tự tạo trong `data/.datakey` | Khóa mã hóa dữ liệu (base64, 32 byte). Mất hoặc đổi khóa thì không giải mã được dữ liệu cũ |
| `OGK_ALLOW_REGISTRATION` | `1` | `0`: đóng đăng ký |
| `OGK_DATA_DIR` | `server/data` | Thư mục dữ liệu |
| `OGK_DB_URL` | SQLite `ogk.db` | Chuỗi kết nối cơ sở dữ liệu |

Hãy sao lưu cả `server/data/`.

### Tệp `config.json` của agent

| Khóa | Mặc định | Ý nghĩa |
|---|---|---|
| `dns_port` | `53` | Cổng DNS proxy |
| `local_port` | `47600` | Cổng trang của trẻ |
| `heartbeat_sec` | `60` | Chu kỳ đồng bộ (giây) |

Thư mục dữ liệu agent đổi được bằng biến `OGK_HOME`. Khóa `upstream` có trong tệp nhưng DNS proxy hiện luôn dùng DoH tới `1.1.1.1`.

## 9. Cấu trúc mã nguồn, kiểm thử và giới hạn

```
common/     Mã dùng chung: chính sách và chữ ký, sự kiện, bảng phân loại (216 tên miền)
agent/      Agent Windows: thời gian, DNS proxy, chặn ứng dụng, tray, dịch vụ, script cài đặt
server/     FastAPI + SQLAlchemy + SQLite, WebSocket, báo cáo, nhật ký kiểm toán
dashboard/  Giao diện phụ huynh (Jinja2 + JavaScript)
tests/      Kiểm thử đơn vị và tích hợp
tools/      Đo hiệu năng, nhập danh sách chặn
docs/       Tài liệu kỹ thuật
demo/       Video demo (video.mp4: đã có)
```

### Chạy kiểm thử (tại thư mục gốc, đã bật `.venv`)

```powershell
python -m pytest tests
```

### Trạng thái kiểm chứng

| Hạng mục | Trạng thái |
|---|---|
| 61 kiểm thử tự động (logic lõi, DNS proxy, API máy chủ, bảo mật) | Đạt, chạy trên Linux với Python 3.12 |
| Máy chủ khởi động bằng HTTPS, trang đăng nhập phản hồi | Đã kiểm tra trên Linux |
| Dịch vụ Windows, tray, tường lửa | Đã kiểm chứng thành công trên Windows; xem kết quả M3–M6 trong [báo cáo kỹ thuật](docs/BaoCaoKyThuatMang.pdf) |
| Script PowerShell và `.bat` | Đã kiểm chứng thành công trên Windows |
| Số đo hiệu năng và thử đường vòng (M1, M3–M6) | Xem [báo cáo kỹ thuật](docs/BaoCaoKyThuatMang.pdf) |

### Giới hạn chính

- Không lọc theo đường dẫn URL; không chặn được truy cập bằng IP trực tiếp, DNS-over-TLS (cổng 853), VPN bật từ trước hay người có quyền quản trị.
- DoH tới IP cố định không đi qua DNS proxy; dịch vụ không chạy trong Safe Mode.
- Kết nối DoH tới upstream chưa xác minh chứng chỉ; kênh WebSocket gửi header `Authorization` trước khi kiểm tra mã ghim.
- DNS proxy chỉ lắng nghe IPv4, không hỗ trợ DNS-over-TCP.
- Danh sách 216 tên miền chỉ là khởi đầu. Bổ sung bằng `python tools/import_blocklist.py <tệp>`.

Danh sách rủi ro đầy đủ: [docs/THREATMODEL.md](docs/THREATMODEL.md).

### Tài liệu liên quan

| Tài liệu | Nội dung |
|---|---|
| [Báo cáo kỹ thuật mạng](docs/BaoCaoKyThuatMang.pdf) | Thiết kế và đánh giá M1–M6 |
| [Quyền riêng tư](docs/PRIVACY.md) | Dữ liệu thu thập, thời hạn, quyền truy cập |
| [Quyền riêng tư cho trẻ](docs/PRIVACY_TRE_EM.md) | Bản dễ hiểu để đọc cùng con |
| [Mô hình đe dọa](docs/THREATMODEL.md) | 13 mối đe dọa STRIDE, danh sách kiểm tra ASVS |
| [Bảng phân loại tên miền](common/ogk_common/data/classification.csv) | Dữ liệu 216 tên miền dùng để phân loại nội dung |
| [Khai báo sử dụng AI](docs/AI_USAGE.md) | Phạm vi công cụ AI đã tham gia |
| Video demo | Đã có |
| [Báo cáo chính](docs/BaoCao.docx) | Báo cáo đồ án, phân công và tỷ lệ đóng góp |
