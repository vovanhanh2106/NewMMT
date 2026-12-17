# Lấy đường link trang quản lý (từ con số 0)

Trang quản lý (dashboard) chỉ mở được khi **máy chủ đang chạy**. Tài liệu này hướng dẫn bật máy chủ và lấy **đường link** trong hai tình huống:

- **A. GitHub Codespaces mới** – link dùng được từ mọi nơi (điện thoại 4G, máy của con ở nhà khác).
- **B. VS Code trên Windows vừa clone repo** – link dùng trên máy đó, hoặc cho thiết bị **cùng Wi‑Fi**.

| | A. Codespaces | B. VS Code (Windows) |
|---|---|---|
| Ai mở được link | Bất kỳ ai có link, ở bất kỳ đâu (HTTPS) | Chỉ máy đó, hoặc máy **cùng Wi‑Fi** (HTTP) |
| Cần cài gì | Chỉ trình duyệt + tài khoản GitHub | Python 3.11+, Git, VS Code |
| Máy chủ tắt khi nào | Tự dừng sau ~30 phút không dùng | Khi tắt máy hoặc đóng cửa sổ lệnh |
| Phù hợp | Demo, nộp bài, phụ huynh dùng từ xa | Thử nhanh ở nhà, không cần Internet |

---

## A. GitHub Codespaces mới

**A1. Tạo Codespace** (chỉ lần đầu)
1. Mở kho mã trên GitHub (trang của repo).
2. Bấm nút xanh **Code** → tab **Codespaces** → **Create codespace on main** (hoặc chọn nhánh của bạn).
3. Đợi **3–6 phút**: cửa sổ VS Code mở ngay trên trình duyệt; phần cuối bên dưới tự cài thư viện.

**A2. Mở cửa sổ lệnh**: menu ☰ (góc trên trái) → **Terminal** → **New Terminal**. Hoặc nhấn **Ctrl + `**.

**A3. Bật máy chủ** – gõ lệnh sau rồi Enter:
```bash
bash scripts/run_server.sh
```
Lần đầu mất 1–2 phút (cài thư viện). Khi xong, terminal in khung như sau:
```
===========================================================
 LINK DASHBOARD (mở bằng điện thoại / máy khác):
   https://<tên-codespace>-8000.app.github.dev
 Cổng 8000 đã ở chế độ PUBLIC.
 Bộ cài .exe cho máy trẻ: CHƯA có .exe -> xem A7 ...
===========================================================
```
**Đường link ở dòng thứ ba chính là link trang quản lý.** *Giữ terminal này mở*: đóng nó là máy chủ tắt.

**A4. Nếu lỡ cuộn mất khung đó**, lấy lại link theo một trong hai cách:
- Mở tab **PORTS** (cạnh tab Terminal) → dòng cổng **8000** → cột **Forwarded Address** → bấm biểu tượng sao chép.
- Mở terminal **mới** (dấu **+**) và gõ:
  ```bash
  echo "https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
  ```

**A5. Mở cổng công khai** (để điện thoại và máy của con mở được):
- Dòng *“Cổng 8000 đã ở chế độ PUBLIC”* nghĩa là xong.
- Nếu thấy *“CHƯA public”*: tab **PORTS** → **chuột phải** vào cổng 8000 → **Port Visibility** → **Public**.
- **Kiểm tra:** mở link trong cửa sổ ẩn danh hoặc trên điện thoại. Thấy trang **đăng nhập OpenGuard Kids** là đúng. Thấy trang đăng nhập **GitHub** nghĩa là cổng vẫn đang Private.

**A6. Đăng nhập thử** bằng tài khoản demo (xem bảng ở cuối tài liệu).

**A7. Bộ cài `.exe` cho máy của con.** Nếu repo đã có `installer/dist/OGKSetup-win64.zip` thì **không cần làm gì**. Nếu chưa (người dựng làm một lần, sau khi workflow `build-installer` xanh):
```bash
bash scripts/luu_bo_cai_vao_repo.sh
```
Lệnh tải bộ cài rồi commit/push vào repo. Dòng *“Bộ cài .exe”* trong khung link đổi thành **CÓ** ở lần chạy máy chủ kế tiếp; trang **Thiết bị** báo *“Bản .exe, không cần cài Python”*. Nếu lệnh báo lỗi, xem `docs/huong-dan/03_CAI_DAT_KY_THUAT.md` (mục A4) để tải tay.

**Mở lại Codespace sau khi nó tự dừng**
1. GitHub → avatar → **Your codespaces** (hoặc github.com/codespaces) → mở Codespace cũ.
2. Terminal: `cd /workspaces/<tên-repo> && git pull && bash scripts/run_server.sh`
3. **Link giữ nguyên** nếu vẫn là Codespace cũ. Link chỉ đổi khi bạn **tạo Codespace mới** – khi đó phải **tải lại bộ cài** (địa chỉ máy chủ nằm sẵn trong tệp zip).

**An toàn khi để cổng Public:** script tự tắt việc đăng ký tài khoản mới. Xong buổi demo hãy đặt cổng về **Private** (PORTS → chuột phải → Port Visibility → Private) và đổi mật khẩu demo nếu dùng lâu.

---

## B. VS Code trên Windows vừa clone repo

**B1. Cài trước** (một lần): **Python 3.11 trở lên** từ python.org (**nhớ tích “Add python.exe to PATH”**), **Git**, và **Visual Studio Code**.

**B2. Clone kho mã**
1. Mở VS Code → nhấn **Ctrl + Shift + P** → gõ **Git: Clone** → Enter.
2. Dán địa chỉ kho (nút **Code** trên GitHub → copy địa chỉ HTTPS) → chọn thư mục lưu → **Open** khi hỏi mở thư mục.
   *(Hoặc dùng terminal: `git clone <địa chỉ kho>` rồi `code <tên-thư-mục>`.)*

**B3. Mở cửa sổ lệnh** trong VS Code: menu **Terminal → New Terminal**. Kiểm tra Python:
```
python --version
```
Phải hiện `Python 3.11` trở lên. Không nhận lệnh = chưa tích “Add to PATH” khi cài Python → cài lại.

**B4. Cài thư viện** (một lần, ~2 phút):
```
scripts\setup.bat
```

**B5. Bật máy chủ – chọn một trong hai:**

*Chỉ dùng trên chính máy này:*
```
scripts\run_server.bat
```
Trình duyệt tự mở trang đăng nhập. **Link: `http://127.0.0.1:8000`** (hoặc `http://localhost:8000`). Chỉ máy này mở được.

*Cho điện thoại / máy của con **cùng Wi‑Fi** mở:*
```
scripts\run_server.bat lan
```
Terminal in ra khung `LINK DASHBOARD: http://192.168.x.x:8000` – **đó là link** để gõ trên điện thoại/máy khác (cùng Wi‑Fi). **Chạy MỘT LẦN `scripts\mo_cong_8000.bat`** (tự xin quyền quản trị) để Windows Firewall cho phép điện thoại vào cổng 8000 — nhiều mạng Wi‑Fi nhà bị Windows gán nhãn **Public** nên hộp thoại “Allow access” hay không đủ. Muốn đóng lại: `scripts\dong_cong_8000.bat`. Không tự tìm được địa chỉ? Mở cmd gõ `ipconfig`, lấy dòng **IPv4 Address** (ví dụ `192.168.1.25`) rồi dùng `http://192.168.1.25:8000`.

*Giữ cửa sổ lệnh mở* trong lúc dùng; đóng cửa sổ là máy chủ tắt.

**Bộ cài cho máy của con:** khung in ra có dòng **“Bo cai cho may tre”**. Nếu ghi *ban script – CAI_DAT.bat*, repo chưa có bản `.exe`; mở cửa sổ lệnh **mới** và chạy `scripts\luu_bo_cai_vao_repo.bat` (tự tải về `installer\dist\` và commit vào repo; nếu kho riêng tư sẽ hướng dẫn tải tay từ GitHub Actions). Sau đó **tải lại bộ cài** từ trang Thiết bị: sẽ thấy `OGKSetup.exe` thay vì `CAI_DAT.bat`.

**B6. Lần sau:** chỉ cần mở thư mục dự án bằng VS Code và chạy lại `scripts\run_server.bat` (hoặc `... lan`).

**Lưu ý quan trọng của cách B**
- Link kiểu `http://192.168.x.x:8000` **đổi nếu router cấp địa chỉ khác** → khi đó hãy **tải lại bộ cài**.
- Đây là kết nối **HTTP không mã hóa**, chỉ dùng trong **mạng ở nhà/lab**, không mở ra Internet.
- Muốn link **ra Internet** từ VS Code: nên dùng **Codespaces (mục A)**. VS Code có tính năng *Forward a Port* (Dev Tunnels) nhưng **chưa được kiểm chứng** với agent và bộ cài của dự án nên đừng dùng cho buổi demo chính.
- Máy chủ HTTPS có mã ghim chứng chỉ trong mạng nhà: `scripts\run_server_lan.bat 192.168.1.25` (xem `docs/huong-dan/03_CAI_DAT_KY_THUAT.md`).
- Linux/macOS: `bash scripts/setup.sh` rồi `OGK_LOCAL=1 bash scripts/run_server.sh`.

---

## C. Link HTTPS công khai qua Cloudflare (miễn phí, không cần tài khoản, không cần cùng Wi‑Fi)

Dùng khi điện thoại không vào được link mạng nội bộ (tường lửa, router cô lập thiết bị, khác mạng) mà bạn không dùng Codespaces.

```
scripts\run_server.bat tunnel          (Linux/macOS: OGK_TUNNEL=1 bash scripts/run_server.sh)
```
Lần đầu script **tự tải `cloudflared`** (~30 MB, vào `tools\bin\`) rồi chạy đường hầm **ngầm, không có cửa sổ** (tự tắt khi bạn đóng cửa sổ máy chủ; nếu cần tắt tay: `taskkill /F /IM cloudflared.exe`). Sau tối đa ~60 giây (script đợi đường hầm đăng ký xong, dùng giao thức http2/IPv4 cho ổn định) terminal in **`LINK DASHBOARD: https://<ba-từ-ngẫu-nhiên>.trycloudflare.com`** — mở link đó trên **bất kỳ thiết bị nào** (kể cả 4G).

| Lưu ý | Chi tiết |
|---|---|
| **Công khai** | Ai có link đều thấy trang đăng nhập. Script tự **tắt đăng ký tài khoản mới** và dùng cookie HTTPS an toàn. Hãy **đổi mật khẩu demo** (đặt `OGK_SEED_PASSWORD`, `OGK_SEED_KID_PASSWORD` trước lần chạy seed đầu) |
| **Link đổi mỗi lần chạy** | Đóng cửa sổ máy chủ là link hết hạn; lần sau là link khác. **Tải lại bộ cài** từ dashboard; máy trẻ đã cài bằng link cũ sẽ **không đồng bộ được** nữa (vẫn tuân theo luật đã lưu, xem ngoại tuyến). Phù hợp để **thử/demo**, không phải để dùng lâu dài |
| Bộ cài dùng link nào | Bộ cài tải về chứa đúng link Cloudflare đang chạy (`OGK_PUBLIC_URL`), nên máy trẻ ở mạng khác vẫn ghép được; không cần ghim chứng chỉ vì chứng chỉ HTTPS là thật |
| Không lấy được link | Mạng chặn Cloudflare → xem `%TEMP%\ogk-tunnel.log`; hoặc tải `cloudflared-windows-amd64.exe` thủ công từ trang phát hành của Cloudflare, đổi tên thành `cloudflared.exe` và đặt vào `tools\bin\` |
| Muốn link cố định | Cần tài khoản Cloudflare + tên miền (named tunnel): ngoài phạm vi tài liệu này |

## Điện thoại không mở được link (cách B)

Thử **theo thứ tự**, dừng ở bước nào làm được:

| # | Kiểm tra | Cách làm / kết quả |
|---|---|---|
| 0 | **Đừng gõ `127.0.0.1` trên điện thoại** | `127.0.0.1` (hay `localhost`) luôn nghĩa là **chính thiết bị đang gõ**, nên trên điện thoại nó trỏ vào điện thoại, không phải máy tính. Trên điện thoại phải dùng **địa chỉ LAN** của máy tính, ví dụ `http://192.168.123.4:8000` (in ra khi chạy `run_server.bat lan`, và cũng hiện trong cửa sổ OGKSetup.exe ở dòng *Máy chủ*). Hoặc dùng link Cloudflare ở mục C bên dưới |
| 1 | Chính **máy chủ** mở được bằng **địa chỉ LAN** không? | Trên PC, mở trình duyệt gõ `http://192.168.x.x:8000` (đúng địa chỉ in ra, **không** phải `127.0.0.1`). Không vào được → bạn chưa chạy `scripts\run_server.bat lan` (thiếu chữ `lan`) hoặc địa chỉ sai. Xem máy chủ có lắng nghe mọi địa chỉ: `netstat -ano \| findstr :8000` phải có dòng **`0.0.0.0:8000 ... LISTENING`** (nếu là `127.0.0.1:8000` thì mới chỉ nghe nội bộ) |
| 2 | Điện thoại **cùng Wi‑Fi** với PC? | Tắt **4G/5G**; không dùng Wi‑Fi **khách (Guest)**; một số router bật “AP/Client Isolation” (cô lập thiết bị) làm điện thoại không thấy PC → tắt tính năng đó hoặc dùng Codespaces |
| 3 | Địa chỉ IP đúng card mạng? | Mở cmd gõ `ipconfig`, lấy **IPv4 Address** của card **Wi‑Fi hoặc Ethernet đang dùng** (script có thể chọn nhầm card ảo như VPN/VMware). Dùng `http://<IPv4>:8000` |
| 4 | **Windows Firewall** | Chạy **`scripts\mo_cong_8000.bat`** một lần (mở cổng 8000 cho mọi mạng, kể cả nhãn *Public*). Rồi thử lại bước 1 từ điện thoại |
| 5 | Gõ đúng | Phải là **`http://`** (không `https://`) và có **`:8000`** ở cuối |
| 6 | Vẫn không được | Dùng **Codespaces** (mục A): link HTTPS dùng được từ mạng bất kỳ, không phụ thuộc router/tường lửa |

*Mẹo:* PC bật máy chủ phải **không ngủ/sleep**; đóng cửa sổ lệnh là máy chủ tắt. Cài **OpenGuard Kids lên chính PC đang chạy máy chủ** vẫn được, nhưng xem *03_CAI_DAT_KY_THUAT.md* mục “Cài trên máy đang chạy máy chủ”.

## Tài khoản demo (do `seed.py` tạo mỗi lần chạy máy chủ)

| Vai trò | Đăng nhập | Mật khẩu |
|---|---|---|
| Phụ huynh (quản trị) | `phuhuynh@demo.vn` | `MatKhauDemo2026` |
| Trẻ (chỉ xem) | `be.an` | `BeAn2026Demo` |

Mỗi lần bật máy chủ, `seed.py` cũng in **mã ghép 8 ký tự** mới ở đầu terminal (hiệu lực 10 phút) – dùng được ngay cho bộ cài.

## Khi link không mở được

| Triệu chứng | Nguyên nhân thường gặp |
|---|---|
| Trình duyệt báo không truy cập được | Máy chủ đã tắt (đóng terminal, Codespace tự dừng) → chạy lại lệnh bật máy chủ |
| Đòi đăng nhập **GitHub** | Cổng chưa **Public** (A5) |
| Điện thoại không vào được link `192.168…` | Khác Wi‑Fi; hoặc chưa chạy `run_server.bat lan`; hoặc tường lửa Windows đang chặn (cho phép Python/uvicorn ở mạng Private) |
| Đăng nhập xong lại quay về trang đăng nhập | Đang mở bằng `http://` ở máy chủ không đặt `OGK_DEV=1` – dùng đúng lệnh của tài liệu này |
| Báo “Đăng ký bị tắt” | Bình thường khi cổng Public; dùng tài khoản demo hoặc `OGK_ALLOW_REGISTRATION=1 bash scripts/run_server.sh` |
| **Quên mật khẩu** | Trên máy chủ: `python server/reset_password.py <email>` (hoặc `--kid <tên-đăng-nhập>`; thêm `--disable-2fa` nếu mất điện thoại Authenticator) |
