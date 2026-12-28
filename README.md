# OpenGuard Kids

**Công cụ đồng hành quản lý thời gian dùng máy, không phải phần mềm theo dõi lén.**

OpenGuard Kids giúp phụ huynh và trẻ cùng thống nhất thời gian dùng máy Windows 10/11. Trẻ luôn thấy chương trình đang chạy, biết vì sao bị chặn và có thể gửi yêu cầu lại cho phụ huynh.

## Mục lục

1. [Hệ thống gồm những gì](#1-hệ-thống-gồm-những-gì)
2. [Chuẩn bị](#2-chuẩn-bị)
3. [Cách A – Chạy thử trên một máy](#3-cách-a--chạy-thử-trên-một-máy)
4. [Cách B – Cài đặt thật trên hai máy](#4-cách-b--cài-đặt-thật-trên-hai-máy)
5. [Cài nhanh bằng tệp .bat](#5-cài-nhanh-bằng-tệp-bat)
6. [Sử dụng cơ bản](#6-sử-dụng-cơ-bản)
7. [Gỡ cài đặt](#7-gỡ-cài-đặt)
8. [Xử lý sự cố](#8-xử-lý-sự-cố)
9. [Cấu hình](#9-cấu-hình)
10. [Cấu trúc mã nguồn, kiểm thử và giới hạn](#10-cấu-trúc-mã-nguồn-kiểm-thử-và-giới-hạn)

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

> **Nên chọn cách nào?**
> - Muốn xem thử, chấm bài, phát triển: **Cách A** (một máy).
> - Muốn dùng thật hoặc demo đúng thực tế: **Cách B** (hai máy).

## 2. Chuẩn bị

### 2.1. Yêu cầu

| Máy | Yêu cầu |
|---|---|
| Máy chủ | Windows hoặc Linux, Python 3.11 trở lên, có Internet khi cài thư viện |
| Máy của trẻ | Windows 10/11 x64, Python 3.11 trở lên, có Internet khi cài, quyền Administrator để cài |
| Mạng (Cách B) | Hai máy cùng mạng LAN/Wi-Fi, hoặc máy trẻ truy cập được địa chỉ máy chủ |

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

## 3. Cách A – Chạy thử trên một máy

Cách này dùng HTTP ở địa chỉ nội bộ `127.0.0.1`, không cài dịch vụ Windows. Cần ba cửa sổ PowerShell **thường** (không *Run as Administrator*).

> ⚠️ Chế độ chạy thử vẫn **áp dụng luật thật**: có thể khóa màn hình và đóng ứng dụng theo luật bạn đặt. Hãy lưu công việc trước.

### Bước 1. Cài thư viện (cửa sổ 1)

```powershell
cd C:\OGK
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Đầu dòng lệnh hiện `(.venv)` là môi trường đã bật. Trên Linux (chỉ chạy máy chủ): `source .venv/bin/activate`, rồi `pip install -r server/requirements.txt`.

> Luôn chạy `pip install` **từ thư mục gốc**. Nếu chạy trong thư mục `server`, pip báo lỗi `common is not a valid editable requirement`.

### Bước 2. Tạo dữ liệu mẫu và chạy máy chủ (cửa sổ 1)

```powershell
python server/seed.py
cd server
$env:OGK_DEV = "1"
uvicorn ogk_server.main:app --port 8000
```

`seed.py` tạo tài khoản mẫu, hồ sơ trẻ "Bé An" (6–11 tuổi) và in ra một mã ghép. Giữ cửa sổ này mở.

### Bước 3. Đăng nhập Dashboard

Mở <http://127.0.0.1:8000/login>:

| Email | Mật khẩu |
|---|---|
| `phuhuynh@demo.vn` | `MatKhauDemo2026` |

Vào hồ sơ **Bé An** → **Thiết bị** → **Tạo mã ghép**. Mã gồm 8 ký tự, dùng một lần, hết hạn sau 10 phút.

### Bước 4. Chạy agent (cửa sổ 2)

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

### Bước 5. Mở biểu tượng của trẻ (cửa sổ 3)

```powershell
cd C:\OGK
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
cd agent
$env:OGK_HOME = "$env:USERPROFILE\ogk-test"
python -m ogk_agent tray
```

Biểu tượng tròn màu xanh xuất hiện cạnh đồng hồ (có thể nằm trong mũi tên `^`). Bấm vào để mở trang của trẻ. Hãy chạy bước này ngay sau bước 4: nếu không có biểu tượng, agent sẽ tự dừng sau vài phút.

### Bước 6. Kiểm tra lọc web

```powershell
nslookup -port=5353 facebook.com 127.0.0.1
nslookup -port=5353 vnexpress.net 127.0.0.1
```

Với hồ sơ 6–11 tuổi, `facebook.com` phải bị từ chối (`Non-existent domain`), `vnexpress.net` phải trả về địa chỉ IP. Ở chế độ này trình duyệt **không** bị lọc vì DNS của máy chưa đổi.

### Dừng và dọn dẹp

Nhấn `Ctrl + C` ở cửa sổ agent và máy chủ, thoát cửa sổ tray. Xóa dữ liệu thử:

```powershell
Remove-Item -Recurse -Force "$env:USERPROFILE\ogk-test"
```

## 4. Cách B – Cài đặt thật trên hai máy

### Phần 1 – Máy chủ

**Bước 1. Xác định địa chỉ IP.** Chạy `ipconfig`, ghi lại dòng *IPv4 Address*, ví dụ `192.168.1.25`. Nên đặt IP cố định cho máy chủ trong bộ định tuyến, vì IP đổi thì phải ghép đôi lại.

**Bước 2. Cài thư viện** (tại thư mục gốc):

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
pip install -r server/requirements.txt
```

**Bước 3. Tạo chứng chỉ HTTPS:**

```powershell
cd server
python gen_cert.py 192.168.1.25
```

Lệnh in ra **mã ghim SHA-256** (64 ký tự). Hãy lưu lại để cài máy trẻ. Chứng chỉ và khóa nằm trong `server\data\`.

**Bước 4. Mở tường lửa** (PowerShell *Run as Administrator*):

```powershell
New-NetFirewallRule -DisplayName "OGK server" -Direction Inbound -Protocol TCP -LocalPort 8443 -Action Allow -Profile Private
```

Nếu mạng đang ở chế độ *Public*, nên chuyển mạng nhà sang *Private* trong phần cài đặt Windows.

**Bước 5. Chạy máy chủ** (trong thư mục `server`):

```powershell
uvicorn ogk_server.main:app --host 0.0.0.0 --port 8443 --ssl-keyfile data/server.key --ssl-certfile data/server.crt
```

Không đặt `OGK_DEV` ở chế độ này. Cửa sổ phải luôn mở trong lúc sử dụng.

**Bước 6. Tạo tài khoản phụ huynh.** Mở `https://192.168.1.25:8443/login`. Trình duyệt cảnh báo vì chứng chỉ tự ký: chọn *Nâng cao → Tiếp tục*.

1. Nhập email và mật khẩu (tối thiểu 10 ký tự, có chữ hoa, chữ thường và số).
2. Bấm **Tạo tài khoản**, nhập **Tên hiển thị**, bấm **Tạo tài khoản** lần nữa.
3. Đăng nhập.

> ⚠️ Tài khoản **đầu tiên** có quyền quản trị (xem được mọi hồ sơ). Với hệ thống dùng thật, **không chạy `seed.py`** vì mật khẩu mẫu được công bố công khai. Nếu đã lỡ chạy, hãy dừng máy chủ, xóa `server\data\ogk.db` rồi làm lại.

Sau khi tạo đủ tài khoản, có thể đóng đăng ký bằng cách đặt `$env:OGK_ALLOW_REGISTRATION = "0"` trước khi chạy `uvicorn`.

**Bước 7. Tạo hồ sơ trẻ.** Trang chủ → **Thêm hồ sơ cho con** → nhập tên, chọn độ tuổi.

### Phần 2 – Máy của trẻ

**Điều kiện bắt buộc**

- Trẻ đã được giải thích và đồng ý (đọc cùng con [docs/PRIVACY_TRE_EM.md](docs/PRIVACY_TRE_EM.md)).
- Tài khoản Windows của trẻ là tài khoản **Standard**, không thuộc nhóm Administrators.
- Chỉ cài trên máy của con bạn. Không cài trên máy người khác khi họ không biết.
- Nên thử trên máy phụ hoặc máy ảo trước, vì bộ cài thay đổi DNS và tường lửa.

**Bước 1.** Cài Python (mục 2.2) và chép **toàn bộ thư mục dự án** sang máy trẻ (bộ cài cần cả `agent` và `common`).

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

## 5. Cài nhanh bằng tệp .bat

Hai tệp ở thư mục gốc tiện cho demo. Hãy đọc lưu ý trước khi chạy.

### 5.1. `khoi_dong_server.bat` (máy chủ)

Nhấp chuột phải → **Run as administrator** (để mở được tường lửa). Tệp tự tạo `.venv`, cài thư viện, tạo chứng chỉ, tạo dữ liệu mẫu (lần đầu) và chạy máy chủ tại `https://localhost:8443`.

> ⚠️ Lưu ý:
> - Lần chạy đầu tạo tài khoản quản trị mẫu với **mật khẩu công khai**. Chỉ dùng để demo.
> - Nếu máy có cài `cloudflared`, tệp sẽ **mở máy chủ ra Internet** qua đường hầm. Cùng với tài khoản mẫu, người lạ có thể đăng nhập.
> - Chứng chỉ tạo tự động ghi tên `localhost`. Máy trẻ vẫn kết nối được vì so khớp bằng mã ghim.

### 5.2. `cai_dat_nhanh.bat` (máy của trẻ)

Nhấp đúp, chấp nhận quyền Administrator, nhập địa chỉ máy chủ (ví dụ `https://192.168.1.25:8443`) và mã ghép. Luôn nhập địa chỉ của bạn, vì giá trị mặc định trong tệp chỉ đúng với mạng của người viết.

> ⚠️ Tệp này dọn dẹp rất mạnh trước khi cài:
> - Xóa toàn bộ `C:\ProgramData\OpenGuardKids`.
> - Xóa **mọi luật tường lửa có tên chứa `OGK`, `OpenGuard` hoặc `DNS`**, kể cả luật DNS có sẵn của Windows hay phần mềm khác.
> - Đưa DNS của mọi card mạng về tự động (mất DNS tĩnh đã đặt).
> - Đóng mọi tiến trình `pythonw.exe`.
> - Tự lấy mã ghim từ máy chủ đang kết nối, không đối chiếu. Chỉ dùng trong mạng tin cậy.
>
> Máy đang dùng cho công việc khác nên cài theo **Cách B**.

## 6. Sử dụng cơ bản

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

## 7. Gỡ cài đặt

**Cách 1 – Trên máy trẻ** (PowerShell *Run as Administrator*, máy chủ đang chạy):

```powershell
cd C:\OGK\agent
powershell -ExecutionPolicy Bypass -File .\uninstall_windows.ps1
```

Nhập email và mật khẩu phụ huynh. Bộ gỡ khôi phục DNS, tường lửa, chính sách trình duyệt và xóa dịch vụ. Sau đó có thể xóa `C:\ProgramData\OpenGuardKids`.

**Cách 2 – Từ Dashboard:** bấm **Xóa hồ sơ**. Agent tự tháo khỏi máy trẻ (ngay khi trực tuyến, hoặc ở lần kết nối sau). Dữ liệu của hồ sơ bị xóa vĩnh viễn.

> Nút **Thu hồi thiết bị** chỉ cắt máy khỏi tài khoản, **không** gỡ chương trình. Hãy gỡ agent trước khi thu hồi.

## 8. Xử lý sự cố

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

## 9. Cấu hình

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

## 10. Cấu trúc mã nguồn, kiểm thử và giới hạn

```
common/     Mã dùng chung: chính sách và chữ ký, sự kiện, bảng phân loại (216 tên miền)
agent/      Agent Windows: thời gian, DNS proxy, chặn ứng dụng, tray, dịch vụ, script cài đặt
server/     FastAPI + SQLAlchemy + SQLite, WebSocket, báo cáo, nhật ký kiểm toán
dashboard/  Giao diện phụ huynh (Jinja2 + JavaScript)
tests/      Kiểm thử đơn vị và tích hợp
tools/      Đo hiệu năng, nhập danh sách chặn
docs/       Tài liệu kỹ thuật
demo/       Kịch bản video và video demo (video.mp4: đã có)
```

### Chạy kiểm thử (tại thư mục gốc, đã bật `.venv`)

```powershell
python -m pytest tests
```

### Trạng thái kiểm chứng (ngày 24/12/2026)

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
| [Khai báo sử dụng AI](docs/AI_USAGE.md) | Phạm vi công cụ AI đã tham gia |
| [Kịch bản demo](demo/KICH_BAN_DEMO.md) | Trình tự quay video |
| Video demo (`demo/video.mp4`) | Đã có |
| [Báo cáo chính](docs/BaoCao.docx) | Báo cáo đồ án, phân công và tỷ lệ đóng góp |
| [Hướng dẫn cài dịch vụ](agent/HUONG_DAN_CAI_DICH_VU.md) | Cài và gỡ dịch vụ trên máy của trẻ |
| [Ảnh kết quả kiểm thử](tests/ANH_KET_QUA_KIEM_THU.md) | Ảnh chụp kết quả chạy `pytest` (đã có) |
