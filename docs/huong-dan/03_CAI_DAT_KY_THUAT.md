# Cài đặt kỹ thuật chi tiết

> **Mới bắt đầu?** Đọc [`02_LAY_LINK.md`](02_LAY_LINK.md) (bật máy chủ, lấy link) và [`01_PHU_HUYNH.md`](01_PHU_HUYNH.md) (dành cho phụ huynh) trước. Tài liệu này là phần kỹ thuật bổ sung: bộ cài `.exe`, GitHub Actions, PowerShell, phối hợp nhóm, sự cố.

## 0. Bức tranh tổng thể

```
 ① Chạy máy chủ (Codespaces)  ──►  ② Mở LINK trên điện thoại, đăng nhập phụ huynh
                                        │  Thêm hồ sơ trẻ  →  Thiết bị → Thêm thiết bị
                                        │  [Tải bộ cài .zip]   [Tạo mã ghép 8 ký tự]
                                        ▼
 ③ Máy Windows của trẻ: giải nén .zip → bấm đúp OGKSetup.exe → nhập MÃ GHÉP → Cài đặt (tự chạy)
                                        ▼
 ④ Biểu tượng OGK ở khay hệ thống + lối tắt "Hôm nay em đã dùng gì" trên màn hình (trẻ bấm để xem)
    hoặc trẻ đăng nhập link ở bước ② bằng TÀI KHOẢN CỦA TRẺ trên điện thoại/máy khác
```

**Tài khoản demo** (do `seed.py` tạo, cùng một trang đăng nhập – hệ thống tự nhận ra vai trò):

| Vai trò | Đăng nhập | Mật khẩu | Thấy gì |
|---|---|---|---|
| Phụ huynh (quản trị) | `phuhuynh@demo.vn` | `MatKhauDemo2026` | Toàn bộ bảng điều khiển |
| Trẻ (chỉ xem) | `be.an` | `BeAn2026Demo` | Trang của em: giờ dùng, luật, xin thêm giờ, ai đổi luật |

> Chỉ dùng demo trong lab. Khi mở máy chủ ra Internet hãy đổi mật khẩu (`OGK_SEED_PASSWORD`, `OGK_SEED_KID_PASSWORD` trước lần chạy seed đầu) hoặc tạo tài khoản thật trên dashboard.

Hai bạn dùng chung **một kho GitHub**. **Codespaces** (Linux) chạy máy chủ, dashboard, test và agent thử. **Máy Windows** là nơi duy nhất cài agent thật (chương trình khóa máy, lọc DNS, khay hệ thống).

---

## A. GitHub Codespaces

### A1. Mở môi trường
1. Vào kho trên GitHub → **Code** → **Codespaces** → **Create codespace on …**.
2. Chờ vài phút: `.devcontainer/devcontainer.json` tự chạy `scripts/setup.sh` (tạo `.venv`, cài thư viện). Nếu sau này báo "No module named …": `bash scripts/setup.sh`.

### A2. Chạy máy chủ và lấy LINK dashboard
```bash
bash scripts/run_server.sh
```
Terminal in ra khung như sau (đường link là của riêng bạn):
```
 LINK DASHBOARD (mở bằng điện thoại / máy khác):
   https://<tên-codespace>-8000.app.github.dev
 Cổng 8000 đã ở chế độ PUBLIC.            (hoặc hướng dẫn đặt tay – xem A3)
 Bộ cài .exe cho máy trẻ: CHƯA có .exe -> xem mục A4
```
Giữ terminal này mở (máy chủ đang chạy). Mở **terminal mới** (dấu `+`) cho các lệnh khác.

### A3. Dùng bằng điện thoại
1. Mở đường link ở trên bằng trình duyệt điện thoại. Nếu trình duyệt đòi **đăng nhập GitHub** nghĩa là cổng chưa Public: trong Codespaces mở tab **PORTS** → chuột phải cổng 8000 → **Port Visibility → Public**.
2. Đăng nhập `phuhuynh@demo.vn` / `MatKhauDemo2026`. Trang chủ có khung **"Mở bảng điều khiển trên điện thoại"** (nút Sao chép) để gửi link cho thiết bị khác.
3. Cho con thử: mở link trên một thiết bị khác và đăng nhập `be.an` / `BeAn2026Demo` → tự chuyển tới **trang của em** (nhãn "Tài khoản của em" ở góc trên).

> **An toàn khi để cổng Public**: script tự **tắt đăng ký tài khoản mới** (`OGK_ALLOW_REGISTRATION=0`) để người lạ không tự tạo tài khoản; chỉ để Public khi demo rồi đặt lại **Private**. Đổi mật khẩu demo nếu để lâu. Codespaces tự dừng sau ~30 phút không dùng → link ngừng hoạt động; agent chạy offline theo luật đã lưu rồi nối lại khi bạn bật lại (đúng thiết kế).

### A4. Có bộ cài `.exe` trong repo (người dựng làm một lần)
Codespaces là Linux nên **không dựng được `.exe`**. GitHub Actions dựng giúp trên máy Windows của GitHub, rồi bạn **lưu kết quả vào repo** để ai clone cũng dùng được:
1. Đẩy mã lên GitHub (`git push`): workflow **build-installer** tự chạy khi thư mục `agent/` hoặc `common/` đổi. Xem tại tab **Actions** (đợi dấu ✓ xanh, ~5–10 phút). Nếu đỏ: bấm vào bước lỗi, chép nhật ký gửi người hỗ trợ.
   *(Nút "Run workflow" thủ công chỉ xuất hiện sau khi workflow có trên nhánh mặc định, tức sau khi merge vào `main`.)*
2. Chạy **một lệnh**: `bash scripts/luu_bo_cai_vao_repo.sh` (Windows: `scripts\luu_bo_cai_vao_repo.bat`). Lệnh tải `installer/dist/OGKSetup-win64.zip` rồi `git add/commit/push` tệp đó. Không cần khởi động lại máy chủ.
   *(Chỉ muốn tải về mà chưa commit: `scripts/fetch_installer.sh` / `.bat`.)*
3. Vào dashboard → **Thiết bị**: dòng ghi chú đổi thành *"Bản .exe, không cần cài Python"*.

Chưa có `.exe`? Dashboard vẫn cho tải **bản dùng script** (`CAI_DAT.bat`, cần Python 3.11+ trên máy trẻ; Python cài theo người dùng cũng được) – xem mục C2.

### A5. Chạy kiểm thử
```bash
bash scripts/run_tests.sh      # 183 test; lưu docs/evidence/ket_qua_test.txt (chụp màn hình nộp bài)
bash scripts/ui_smoke.sh       # kiểm tra giao diện bằng jsdom (không cần trình duyệt)
```

### A6. Chạy thử agent ngay trong Codespaces (không cần Windows)
Terminal mới: `bash scripts/agent_dev.sh enroll <MÃ GHÉP>` (mã lấy ở dashboard → Thiết bị → *Tạo mã*) rồi `bash scripts/agent_dev.sh run` (giữ mở).
Terminal khác: `bash scripts/agent_dev.sh dns facebook.com` (BỊ CHẶN) · `… dns vietjack.com` (CHO PHÉP) · `… status`.
Trên dashboard thử: đổi luật, **Khóa ngay**, **Tạm nghỉ**, và **Gỡ máy này** (agent hiện `released` rồi tự dừng). Trên Linux không có khóa màn hình/Tray thật.

---

## B. VS Code trên Windows (máy của cộng sự)

Cần Python 3.11+ (python.org, tick **Add to PATH**), Git, VS Code.
1. `git clone <địa chỉ kho>`, mở thư mục bằng VS Code.
2. Terminal tại **thư mục gốc**: `scripts\setup.bat` rồi `scripts\run_server.bat` (HTTP, `127.0.0.1:8000`, chỉ để phát triển). `scripts\run_tests.bat` chạy test.
3. F5 trong VS Code: `.vscode/launch.json` có sẵn "Server" và "Agent (cổng 5353)".
4. Máy chủ HTTPS tự ký trong mạng nhà (thay cho Codespaces): `scripts\run_server_lan.bat 192.168.1.25` (thay bằng IP LAN). Bộ cài tải từ dashboard sẽ tự mang theo địa chỉ + mã ghim.

---

## C. Cài agent lên máy Windows của trẻ

### C1. Bằng `OGKSetup.exe` (khuyến nghị, không cần Python trên máy trẻ)
1. **Trên điện thoại hoặc máy của phụ huynh**: dashboard → chọn hồ sơ → **Thiết bị**.
   - Bước 1 *Tải bộ cài (.zip)* (tải trực tiếp trên máy của trẻ nếu mở dashboard ở đó).
   - Bước 2 *Tạo mã (hiệu lực 10 phút)* → ghi lại mã 8 ký tự.
2. **Trên máy của trẻ**: chuột phải file zip → *Extract All* (đừng chạy trong zip) → mở thư mục `OGKSetup` → **bấm đúp `OGKSetup.exe`** → bấm *Yes* khi Windows hỏi quyền quản trị.
3. Trong cửa sổ: nhập **mã ghép** → tích *"Tôi là phụ huynh… đồng ý"* → **Cài đặt**. Thanh tiến trình chạy 8 bước (quyền thư mục, ghép đôi, chép chương trình, dịch vụ, biểu tượng, bộ lọc DNS…). Xong có hộp thoại thông báo.
   - Hai ô **độc lập**: *Chỉ quan sát* (`observe_only=true`: không khóa máy, không đóng ứng dụng) và *Không bật lọc web* (`enforce_network=false`: không đổi DNS/tường lửa). Thử chặn web an toàn = tích *Chỉ quan sát*, không tích *Không bật lọc web* (xem `06_THU_LOC_WEB_AN_TOAN.md`). CLI: `OGKSetup.exe install --observe-only [--skip-network]`; script: `-ObserveOnly` / `-SkipNetwork`.
   - **Tài khoản quản trị được miễn** khóa/đóng ứng dụng (cấu hình `enforce_admins=false`). Cho con dùng tài khoản thường. Bị kẹt: xem `docs/huong-dan/05_GO_KHAN_CAP.md`.
4. ~1 phút sau: biểu tượng **OGK** hiện ở khay hệ thống; lối tắt **"Hôm nay em đã dùng gì"** trên màn hình và Start Menu. Dashboard thấy thiết bị "trực tuyến".

Lưu ý Windows: bản `.exe` chưa **ký số** nên SmartScreen có thể hiện "Windows protected your PC" → *More info* → *Run anyway*; một số phần mềm diệt virus có thể cảnh báo nhầm với chương trình đóng gói PyInstaller (chuyển bản dựng vào danh sách tin cậy khi chạy lab). Muốn **ghim biểu tượng lên thanh tác vụ**: chuột phải lối tắt "Hôm nay em đã dùng gì" → *Pin to taskbar* (Windows không cho chương trình tự ghim).

### C2. Bằng script (khi chưa có `.exe`)
Cần **Python 3.11+** trong PATH (python.org, tick *Add python.exe to PATH*). Python cài **“chỉ cho tôi”** (thư mục `C:\Users\<tên>\AppData\Local\Programs\Python\…`, mặc định của python.org) **dùng được**: script tự **sao chép Python sang `C:\ProgramData\OpenGuardKids\python`** (thư mục được bảo vệ) để dịch vụ SYSTEM và tài khoản của trẻ chạy được. Python từ **Microsoft Store** không dùng được (script báo lỗi rõ ràng).

Giải nén zip → bấm đúp **`CAI_DAT.bat`** → nhập mã ghép. Cửa sổ lệnh hiển thị **tiếng Việt không dấu** (console Windows không hiển thị ổn định chữ có dấu) và kết thúc bằng **“CAI DAT XONG”** hoặc **“LOI: …”**. Tương đương: PowerShell *Run as Administrator* chạy `.\agent\install_windows.ps1 -Server <địa chỉ> [-Pin <ghim>] -Code <mã> [-SkipNetwork]`.

### C2b. Cài trên máy đang chạy máy chủ (thử nghiệm một máy)
Chạy được, với các lưu ý:
- **Tài khoản quản trị được miễn khóa/đóng ứng dụng** (xem `05_GO_KHAN_CAP.md`), nhưng **lọc web (DNS) áp dụng cho cả máy**, nên chặn `facebook.com` vẫn thấy hiệu lực trên tài khoản quản trị.
- Máy chủ và agent cùng máy: agent nối về `http://<IP-LAN>:8000` hoặc `http://127.0.0.1:8000`; dashboard vẫn vào được vì `127.0.0.1` không đi qua DNS.
- Sau khi bật lọc web, DNS của máy là `127.0.0.1` (dịch vụ OGK). Nếu dịch vụ dừng, máy **mất DNS** cho tới khi gỡ/nhả (xem `05_GO_KHAN_CAP.md`).

### C2c. Lọc web không hoạt động / cài đặt “treo ở 8/8”
**Cầu dao an toàn (v1.3.0):** dịch vụ chỉ đổi DNS máy khi proxy phân giải được; sau khi đổi, kiểm tra ra Internet (3 lần, cách 1,5 s); khi DNS máy đã trỏ vào proxy thì cứ 15 s kiểm sức khỏe, hỏng 2 lần liên tiếp ⇒ **trả DNS về như cũ** và tạm tắt lọc web (nghỉ 5 phút, gấp đôi mỗi lần, tối đa 30 phút), sự kiện `filter_degraded`. **Tường lửa chặn DNS ngoài là tùy chọn nâng cao, mặc định TẮT** (`enforce_firewall`; cài với ô *Nâng cao* hoặc `-Firewall`), vì chưa kiểm chứng trên Windows và từng gây mất Internet. TLS dùng kho chứng chỉ Windows **và certifi** (đóng gói trong `.exe`).

**Kiến trúc từ v1.2.7:** bộ cài chỉ đặt cấu hình rồi **theo dõi**; chính **dịch vụ (SYSTEM)** bật lọc web ở nền theo từng bước có kiểm tra: ① DNS proxy mở được `127.0.0.1:53` → ② truy vấn thử qua proxy thành công → ③ chính sách trình duyệt tắt DoH → ④ DNS của card mạng = `127.0.0.1` rồi xóa cache DNS → ⑤ kiểm tra ra Internet (nếu không: **cầu dao**) → ⑥ (chỉ khi bật tùy chọn nâng cao) 4 luật tường lửa, kiểm lại, luật làm hỏng proxy thì **tự gỡ**. Lỗi ở bước nào được ghi vào trạng thái và thử lại mỗi 10 giây; xong thì kiểm lại mỗi 60 giây (DHCP/mạng mới đổi DNS thì đặt lại).

**Chẩn đoán:** mở `OGKSetup.exe` → **Kiểm tra bộ lọc web** (hoặc `python -m ogk_agent diag`, hoặc `OGKSetup.exe diag` ghi `%TEMP%\ogk-diag.txt`). Các dòng và ý nghĩa:

| Dòng báo LOI | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Chế độ: Chế độ thử (chỉ quan sát) | `observe_only=true`: **không khóa/đóng ứng dụng** (vẫn lọc web nếu `enforce_network`). Nếu thấy dòng *Máy đã chuyển DNS* là LOI mà không có lỗi khác: có thể bạn đã tích *Không bật lọc web* | Cài lại không tích ô đó |
| Dịch vụ đang chạy | Dịch vụ chưa chạy/đã dừng | `services.msc` → OpenGuard Kids Agent → Start; xem `C:\ProgramData\OpenGuardKids\agent.log` |
| DNS proxy lắng nghe 127.0.0.1:53 | **Cổng 53 bị chương trình khác chiếm** (Docker Desktop, WSL, Internet Connection Sharing, phần mềm DNS khác). Dòng “Ai đang giữ cổng 53” cho biết PID | Tắt chương trình đó (`tasklist /FI "PID eq <PID>"`) rồi dịch vụ tự thử lại sau ≤ 5 giây |
| Upstream DNS đang dùng | **DoH tới 1.1.1.1 bị chặn** và/hoặc DNS gốc của máy không trả lời. Dòng kèm lý do (`DoH: …`, `UDP: …`) và danh sách *DNS gốc của máy* | Chế độ `auto` (mặc định từ v1.2.9) tự lùi về UDP; nếu cả hai hỏng thì kiểm tra Internet/router. Bản cũ: xem mục “Sửa tạm” trong `06_THU_LOC_WEB_AN_TOAN.md` |
| Máy đã chuyển DNS sang 127.0.0.1 | Chưa kịp, hoặc proxy không ra được Internet (upstream) | Đợi 1–2 phút; kiểm tra mạng; xem lỗi kèm theo |
| Tường lửa chặn DNS ngoài (4 luật) | `New-NetFirewallRule` lỗi (thông điệp lỗi hiện kèm) | DNS vẫn lọc qua proxy nhưng ứng dụng tự đặt DNS riêng (vd. 8.8.8.8) vẫn lọt; gửi thông điệp lỗi cho người hỗ trợ |
| facebook.com → CHO PHÉP | Luật chặn chưa được áp dụng cho hồ sơ này (xem **Lọc web** trên dashboard), hoặc đã tích *Không bật lọc web* | Kiểm tra luật; bấm *Thử một tên miền* trên dashboard |

**Chế độ upstream (`upstream_mode`)**: `auto` (mặc định khi cài) = DoH trước, tự lùi về DNS gốc của máy rồi 1.1.1.1/8.8.8.8; `doh` = chỉ DoH; `udp` = DNS thường (danh sách `upstream`). Tường lửa ở chế độ `auto`: **mức chặt** (chặn cổng 53/853 tới mọi địa chỉ) chỉ khi DoH đang chạy; nếu DoH hỏng thì **mức vừa** (chừa các DNS đang dùng – ứng dụng đặt DNS riêng trùng các địa chỉ đó vẫn lọt) và tự nâng lên chặt khi DoH hoạt động lại; DoH chết giữa chừng thì tự nới để trẻ không mất mạng.

Kiểm tay: `nslookup facebook.com 127.0.0.1` → với tên bị chặn phải ra **Non-existent domain**. Sau đó **đóng hẳn trình duyệt**, chạy `ipconfig /flushdns`, thử cửa sổ ẩn danh. Chrome/Edge bật “Use secure DNS” sẽ bỏ qua DNS máy: dịch vụ đặt chính sách tắt tính năng này, cần mở lại trình duyệt.

### C3. Gỡ cài đặt
- **Từ dashboard (khuyến nghị)**: **Thiết bị → Gỡ máy này** (hoặc nút *Gỡ* ở trang chủ). Máy đang bật và có mạng sẽ **tự nhả trong vài giây**: hiện thông báo cho con, trả DNS/tường lửa/chính sách trình duyệt, tắt tự khởi động, biểu tượng khay biến mất. Máy đang tắt/ngoại tuyến sẽ nhả ngay khi kết nối lại.
- **Xóa hồ sơ của con** (cần nhập lại mật khẩu) cũng làm các máy của hồ sơ đó tự nhả.
- **Tại máy**: bấm đúp `OGKSetup.exe` (khi đã cài sẽ hiện màn hình quản lý) → nhập email + mật khẩu **phụ huynh** → *Gỡ cài đặt*. Máy chủ không còn: PowerShell Admin `.\agent\uninstall_windows.ps1 -Force`.
- **Cứu hộ tay** (mất mạng sau cài): `Get-NetAdapter | % { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }` và `Remove-NetFirewallRule -DisplayName OGK-Block-DNS`.

---

## D. Dùng dashboard

**Phụ huynh**
- **Thêm hồ sơ trẻ**: trang chủ → *Thêm hồ sơ* (tên + độ tuổi → luật mặc định theo tuổi).
- **Thêm thiết bị**: hồ sơ → **Thiết bị** (3 bước ở mục C1). Mỗi hồ sơ nhiều máy được.
- **Gỡ thiết bị / Xóa hồ sơ**: nút *Gỡ máy này* · *Xóa hồ sơ này* (hộp thoại cảnh báo → nhập lại mật khẩu). Xóa hồ sơ là **xóa hẳn** dữ liệu, tên và tài khoản của con; chỉ nhật ký kiểm toán được giữ.
- **Tài khoản cho con**: hồ sơ → **Hồ sơ & Độ tuổi** → *Tài khoản đăng nhập của con* (tên đăng nhập + mật khẩu ≥ 8 ký tự có chữ và số; đặt lại bất kỳ lúc nào, phiên cũ bị đăng xuất).
- **Bảo mật**: cùng trang đó có nút **bật xác thực 2 lớp (TOTP)**.

**Trẻ** (hai cách, cùng dữ liệu phụ huynh thấy – tính minh bạch NT5):
1. Trên máy của con: bấm **biểu tượng OGK** ở khay (hoặc lối tắt trên màn hình) – xem giờ còn lại, ghi nhận gì, ai đổi luật, *Xin thêm giờ / Báo chặn nhầm*.
2. Từ điện thoại/máy khác: mở link dashboard → đăng nhập tài khoản của con → trang **"Chào <tên>!"** (chỉ xem + gửi yêu cầu cho bố mẹ).

---

## E. Xử lý sự cố

| Triệu chứng | Nguyên nhân / cách xử lý |
|---|---|
| `pip install -r requirements.txt` báo "not a valid editable requirement" | Đang đứng sai thư mục: phải ở **thư mục gốc** dự án |
| Điện thoại mở link bị đòi đăng nhập GitHub / lỗi 404 | Cổng 8000 chưa **Public** (A3), hoặc Codespace đã tự dừng – mở lại Codespace và chạy `run_server.sh` |
| Đăng nhập dashboard không giữ được (quay lại trang login) | Máy chủ chạy HTTP mà không đặt `OGK_DEV=1` (cookie Secure bị bỏ). Dùng link **https** của Codespaces, hoặc `OGK_LOCAL=1 bash scripts/run_server.sh` khi thử cục bộ |
| "Đăng ký bị tắt" | Cổng public tắt đăng ký theo thiết kế. Cần thêm phụ huynh: `OGK_ALLOW_REGISTRATION=1 bash scripts/run_server.sh` |
| Bộ cài báo *"Mã ghép không đúng/hết hạn"* | Mã sống 10 phút, dùng một lần – tạo mã mới ở trang Thiết bị |
| Bộ cài báo *"Không kết nối được tới máy chủ"* | Codespace đang dừng / link đổi (Codespace mới có địa chỉ mới – **tải lại bộ cài** vì địa chỉ nằm trong zip) / máy trẻ không ra Internet |
| Bộ cài: *"Bộ lọc DNS chưa trả lời… CHƯA đổi DNS"* | Cố ý để không mất mạng của trẻ. Xem `C:\ProgramData\OpenGuardKids\agent.log`; có thể cài lại ở *Chế độ thử* |
| Bộ cài chạy từ trong file zip báo thiếu `OGKSetup.exe`/thư viện | Phải **giải nén** trước rồi mới chạy |
| Chỉ thấy `CAI_DAT.bat`, không thấy `OGKSetup.exe` | Repo chưa có `installer/dist/OGKSetup-win64.zip` nên máy chủ trao bản script. Làm mục A4 (`scripts\luu_bo_cai_vao_repo.bat`) rồi tải lại bộ cài |
| `CAI_DAT.bat`: “LOI: Khong chay duoc lenh python” | Chưa có Python trong PATH → cài từ python.org (tick *Add to PATH*), mở lại cửa sổ lệnh |
| `fetch_installer.sh` / `luu_bo_cai_vao_repo.sh` báo "release not found" | Workflow build chưa chạy xong/chưa xanh – xem tab Actions (A4) |
| Trình duyệt máy trẻ chặn tải `.zip`/`.exe` | Tải bằng trình duyệt khác hoặc chép bằng USB từ máy phụ huynh |
| Chữ tiếng Việt trong cmd/PowerShell bị vỡ (“thu m?c ngu?i dùng”) | Do font/bảng mã của console. Các script console (`.bat`, `.ps1`) **chỉ dùng ASCII không dấu** (có test `TestScriptsAreConsoleSafe` giữ điều này). Cửa sổ `OGKSetup.exe` vẫn tiếng Việt đầy đủ |
| Agent Linux: `dns` hết thời gian chờ | Agent chưa chạy hoặc không ra Internet: `python -m ogk_agent config set upstream '["<DNS của mạng>"]'` |
| Xem trang của trẻ trong Codespaces: lỗi 403 | Chống DNS-rebinding. Đặt `OGK_LOCAL_HOSTS=<tên-codespace>-47600.app.github.dev` trước khi chạy agent (chỉ để thử) |

---

## F. Phối hợp hai người (Codespaces ⇄ VS Code Windows)
- Mỗi người một **nhánh**, `git pull` trước khi làm, `git push` khi xong. Kết quả thử trên Windows ghi vào `docs/huong-dan/04_KIEM_THU_WINDOWS.md` rồi commit.
- `.gitattributes` giữ đúng ký tự xuống dòng (`.sh` = LF, `.ps1/.bat` = CRLF). **Không commit** `server/data/`, `.venv/`. Riêng `installer/dist/OGKSetup-win64.zip` **được commit** (ngoại lệ trong `.gitignore`) để clone về là có bộ cài.
- `.ps1` có BOM: đừng lưu lại thành "không BOM".
- Đổi mã agent → `git push` → Actions dựng lại `OGKSetup.exe` → `bash scripts/luu_bo_cai_vao_repo.sh` (commit bản `.exe` mới) → phụ huynh tải lại bộ cài. (Agent đã cài sẽ không tự cập nhật; cài lại bằng bộ cài mới.)

## G. Tự dựng `OGKSetup.exe` trên Windows (không dùng Actions)
`agent\installer\build_exe.bat` (cần Python 3.11+). Kết quả `installer\dist\OGKSetup-win64.zip`; chép vào thư mục `installer/dist/` của máy chủ. Kiểm tra bản dựng: `OGKSetup.exe selftest` rồi mở `%TEMP%\ogk-selftest.json` (mọi mục phải `ok`). Lệnh không giao diện (cho CI): `OGKSetup.exe install --server <url> --code <mã> --skip-network` (nhật ký ở `%TEMP%\ogk-install.log`).
