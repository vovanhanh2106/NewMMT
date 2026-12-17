# Thử chức năng chặn web an toàn (kể cả ban đêm, không sợ bị khóa máy)

Mục tiêu: kiểm tra **chặn tên miền (DNS)** hoạt động thật mà **không** làm máy bị khóa/đẩy ra màn hình đăng nhập như sự cố đã gặp.

## Vì sao sự cố cũ không lặp lại
| Nguyên nhân sự cố | Biện pháp hiện có |
|---|---|
| Ngoài khung giờ (mặc định 06:00–21:00) agent khóa tài khoản liên tục | **Tài khoản quản trị được miễn** khóa (từ v1.2.6). Và ô **“Chỉ quan sát”** tắt hẳn việc khóa/đóng ứng dụng |
| Không có lối thoát | Tệp `STOP`, Safe Mode (`05_GO_KHAN_CAP.md`) |
| Cài đặt treo ở 8/8, lọc web không bật | Dịch vụ tự bật lọc web ở nền, có kiểm tra từng bước (từ v1.2.7) |

> **Chọn đúng ô khi cài:** *Chỉ quan sát* = **tích** (không khóa máy) · *Không bật lọc web* = **KHÔNG tích** (nếu tích thì sẽ không chặn gì). Lọc web (DNS) luôn áp dụng cho **cả máy**, kể cả ở chế độ chỉ quan sát.

---

## Cách 1 — Không cài gì cả (10 phút, an toàn nhất)
*Chưa có `agent_dev.bat` (bản trước v1.2.8)? Dùng lệnh tương đương trong PowerShell ở thư mục dự án (cần v1.2.6 trở lên):*
```
.\.venv\Scripts\activate
$env:PYTHONPATH = "$PWD\common;$PWD\agent"; $env:OGK_HOME = "$env:USERPROFILE\ogk-test"
python -m ogk_agent enroll --server http://127.0.0.1:8000 --code <MÃ-GHÉP>
python -m ogk_agent config set dns_port 5353; python -m ogk_agent config set observe_only true; python -m ogk_agent config set local_port 47601
python -m ogk_agent run
```
*và hỏi bộ lọc bằng* `nslookup -port=5353 facebook.com 127.0.0.1` *(chặn → “Non-existent domain”). Mỗi cửa sổ PowerShell mới phải đặt lại hai biến `$env:` ở dòng thứ hai.*

Chạy agent **từ mã nguồn** ngay trong VS Code. **Không đổi DNS của máy, không tường lửa, không dịch vụ, không khóa gì.** Phần chặn được kiểm tra bằng cách hỏi trực tiếp bộ lọc ở cổng 5353.

1. Máy chủ đang chạy (`scripts\run_server.bat`), đăng nhập dashboard.
2. Dashboard → hồ sơ → **Thiết bị** → **Tạo mã** (nhớ mã 8 ký tự; còn 10 phút).
3. Mở **cửa sổ lệnh mới** ở thư mục dự án:
   ```
   scripts\agent_dev.bat enroll <MÃ-GHÉP>
   scripts\agent_dev.bat run
   ```
   Giữ cửa sổ `run` mở. (Dòng `Da ghep doi o che do AN TOAN…` xác nhận cấu hình an toàn. Cổng DNS 5353 và cổng cục bộ 47601 được chọn để **không đụng** bản cài thật nếu máy còn dịch vụ cũ.)
4. Dashboard → **Lọc web** → *Luật tên miền riêng*: thêm **`facebook.com` → Chặn** (và `vietjack.com` → Chặn nếu muốn), bấm lưu. Luật tới máy trong vài giây.
5. Mở **cửa sổ lệnh thứ ba** và hỏi bộ lọc:
   ```
   scripts\agent_dev.bat dns facebook.com
   scripts\agent_dev.bat dns vietjack.com
   scripts\agent_dev.bat dns example.com
   ```
   Kết quả đúng: `facebook.com -> BI CHAN (NXDOMAIN)`, `vietjack.com -> BI CHAN`, `example.com -> CHO PHEP`.
6. Đổi luật `vietjack.com` thành **Cho phép** (hoặc xóa luật) → chạy lại lệnh `dns vietjack.com` → `CHO PHEP`.
7. Xong: `Ctrl + C` ở cửa sổ `run`. Xóa dữ liệu thử: `scripts\agent_dev.bat reset`.

Cách này chứng minh *luật từ dashboard → agent → quyết định chặn* hoạt động, nhưng **chưa** chứng minh trình duyệt bị chặn (vì DNS của máy chưa đổi). Muốn thử trình duyệt: Cách 2.

Chẩn đoán nếu lệnh `dns` báo “KHONG TRA LOI”: cửa sổ `run` đã chạy chưa? `scripts\agent_dev.bat diag` cho biết DNS proxy có lắng nghe cổng 5353 không.

---

## Cách 2 — Cài thật bằng `OGKSetup.exe` nhưng **không khóa máy** (thử trình duyệt)
Cần bản `.exe` **mới** (v1.2.8 trở lên): đẩy mã lên GitHub → đợi workflow `build-installer` xanh → `scripts\luu_bo_cai_vao_repo.bat` (commit `.exe` vào repo) → **tải lại bộ cài** từ dashboard.

1. **Gỡ bản cài cũ** nếu còn (`services.msc` có *OpenGuard Kids Agent*): mở `OGKSetup.exe` → Gỡ cài đặt, hoặc `05_GO_KHAN_CAP.md`.
2. Giải nén bộ cài, bấm đúp `OGKSetup.exe`. Nhập mã, tích đồng ý, rồi:
   - ☑ **Chỉ quan sát: KHÔNG khóa máy, KHÔNG đóng ứng dụng**
   - ☐ **Không bật lọc web** (để trống!)
3. Bấm **Cài đặt**. Bước 8/8 hiện các dòng tiến trình (“Đang bật DNS và tường lửa…”) và kết thúc trong ≤ ~2 phút với **“Đã bật lọc web”**. Nếu hiện **“Lọc web CHƯA bật xong: …”**: mở lại `OGKSetup.exe` → **Kiểm tra bộ lọc web**.
4. Kiểm tra (cửa sổ lệnh thường):
   ```
   nslookup facebook.com 127.0.0.1
   nslookup example.com 127.0.0.1
   ```
   `facebook.com` → *Non-existent domain*; `example.com` → có địa chỉ.
5. **Đóng hẳn trình duyệt** (kể cả tiến trình nền), chạy `ipconfig /flushdns`, mở lại và vào `facebook.com` → bị chặn. Thử thêm cửa sổ ẩn danh.
6. Nếu vẫn vào được: `OGKSetup.exe` → **Kiểm tra bộ lọc web**; dòng **LOI** nói rõ tầng nào hỏng (cổng 53 bị chiếm, DNS chưa đổi, tường lửa…). Chụp màn hình gửi người hỗ trợ.

**Trong lúc thử:** máy **không bị khóa** dù đang ngoài giờ (ô *Chỉ quan sát* + tài khoản quản trị được miễn). Trạng thái hiện `observe`/`exempt`.

---

## Chạy `ipconfig /flushdns` ở đâu?
Lệnh này xóa bộ nhớ đệm DNS của Windows (để tên miền cũ không còn được nhớ).
1. Bấm nút **Start**, gõ **`cmd`**.
2. **Chuột phải** vào **Command Prompt** → **Run as administrator** → bấm **Yes**. *(Cần quyền quản trị, nếu không sẽ báo “Access is denied”.)*
3. Trong cửa sổ đen vừa mở gõ `ipconfig /flushdns` rồi Enter. Kết quả đúng: **“Successfully flushed the DNS Resolver Cache.”**

Không dùng được terminal của VS Code trừ khi bạn mở VS Code bằng quyền quản trị. Sau đó **đóng hẳn trình duyệt** (Chrome/Edge: thoát cả các tiến trình nền trong khay hệ thống) rồi mở lại.

## Nếu “Kiểm tra bộ lọc web” báo “DNS proxy không trả lời… / lỗi upstream (SERVFAIL)”
Nghĩa là bộ lọc **không phân giải được tên miền nào** nên dịch vụ **cố ý chưa đổi DNS của máy** (để bạn không mất Internet) và web chưa bị chặn. Nguyên nhân gặp thực tế: bản v1.2.8 trở xuống mặc định hỏi DNS qua **DoH tới 1.1.1.1** và **không có đường lùi** nên thất bại trên một số mạng (router/nhà mạng chặn hoặc can thiệp 1.1.1.1:443).

- **Từ v1.2.9:** chế độ `auto` — thử DoH trước, nếu hỏng thì **tự lùi về DNS gốc của máy** (do router cấp, đọc trước khi đổi) rồi DNS công cộng. Kết quả chẩn đoán có dòng **“Upstream DNS đang dùng: doh/udp”** kèm **lý do** DoH thất bại. Tường lửa chặn cổng 53 **chỉ ở mức chặt (mọi địa chỉ)** khi DoH thật sự chạy; nếu không thì chừa các DNS đang dùng.
- **Sửa tạm ngay cho bản đang cài (không cần cài lại):** mở **PowerShell bằng quyền quản trị** (Start → gõ `powershell` → chuột phải → *Run as administrator*) và dán:
  ```powershell
  $p = "C:\ProgramData\OpenGuardKids\config.json"
  $dns = @(Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object { $_.ServerAddresses -and $_.ServerAddresses[0] -ne "127.0.0.1" } | ForEach-Object { $_.ServerAddresses } | Select-Object -Unique)
  $c = Get-Content $p -Raw | ConvertFrom-Json
  $c.upstream_mode = "udp"; $c.upstream = @($dns + "8.8.8.8")
  [IO.File]::WriteAllText($p, ($c | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding $false))
  Restart-Service OpenGuardKids
  ```
  (Dòng 2 lấy DNS router đang dùng; dòng 4 đặt chế độ `udp` với DNS đó + 8.8.8.8; dòng 5 ghi file **không BOM**.) Đợi ~30 giây rồi mở lại `OGKSetup.exe` → **Kiểm tra bộ lọc web**: các dòng DNS/tường lửa phải chuyển sang **OK**. Rồi `ipconfig /flushdns`, đóng/mở lại trình duyệt.

## Hoàn nguyên nhanh (nếu mất mạng hoặc muốn dừng thử)
Mở cmd **với quyền quản trị**:
```
powershell -NoProfile -Command "Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }"
powershell -NoProfile -Command "Remove-NetFirewallRule -DisplayName OGK-Block-DNS -ErrorAction SilentlyContinue"
echo x > C:\ProgramData\OpenGuardKids\STOP
```
Hai dòng đầu trả DNS và tường lửa về mặc định ngay lập tức; dòng cuối làm dịch vụ tự nhả. Gỡ hẳn: `C:\ProgramData\OpenGuardKids\app\OGKSetup.exe uninstall --force`.

## Vì sao v1.3.0 không còn làm mất Internet
Sự cố đã gặp (không vào được bất kỳ web nào sau khi bật lọc web) có ba nguyên nhân, đều đã xử lý:
| Nguyên nhân | Xử lý |
|---|---|
| DoH hỏng vì thiếu chứng chỉ gốc (`unable to get local issuer certificate`) | Đóng gói bộ chứng chỉ **certifi** cùng chương trình (cộng với kho của Windows) |
| Hỏi DNS **tuần tự**, mỗi máy chủ chờ 2 giây ⇒ một DNS chậm làm mọi tra cứu quá hạn | Hỏi **song song** (gửi trễ dần 0,4 s), lấy đáp án đến trước, nhớ máy chủ nhanh nhất |
| Không có đường lùi khi bộ lọc hỏng | **Cầu dao tự động**: sau khi đổi DNS, nếu không ra Internet được hoặc proxy hỏng 2 lần liên tiếp ⇒ **trả DNS về như cũ**, tạm tắt lọc web, thử lại sau 5→10→20→30 phút và ghi sự kiện `filter_degraded` |
| Tường lửa chặn DNS ngoài (chưa kiểm chứng trên Windows) | Chuyển thành **tùy chọn nâng cao, mặc định TẮT** (ô “Nâng cao: thêm tường lửa…” / `-Firewall`) |

Nghĩa là: **khi có sự cố, ưu tiên giữ Internet cho trẻ hơn là lọc web** (lọc web tạm dừng và báo trong **Kiểm tra bộ lọc web**: dòng *Cầu dao an toàn*).

## Bảng chọn nhanh
| Muốn thử | Chọn |
|---|---|
| Chỉ xem luật → quyết định chặn (an toàn tuyệt đối) | **Cách 1** (`agent_dev.bat`) |
| Chặn thật trên trình duyệt, không bị khóa | **Cách 2**: tích *Chỉ quan sát*, **không** tích *Không bật lọc web* |
| Khóa máy theo giờ/hạn mức thật | Cài **đầy đủ** (không tích gì) rồi đăng nhập bằng **tài khoản Windows thường**, trên máy ảo/máy phụ |
| Chỉ kiểm tra bộ cài/ghép đôi, không đổi gì | Tích **cả hai** ô |
