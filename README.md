# OpenGuard Kids – Quản lý máy tính trẻ em (đồ án Mạng máy tính)

Phần mềm **minh bạch, có sự đồng ý của phụ huynh**: bố mẹ đặt giờ dùng máy, lọc web theo độ tuổi, kiểm soát ứng dụng và xem báo cáo cho máy Windows của con. Không ẩn mình, không ghi bàn phím/màn hình/nội dung; trẻ luôn thấy biểu tượng ở khay hệ thống và xem được phần mềm ghi nhận gì.

> **Bản 1.4** – thay đổi: [`CHANGELOG.md`](CHANGELOG.md). Phần chạy trên Windows (dịch vụ, Tray, đổi DNS, bộ cài `.exe`) **chưa được chạy thử đầy đủ trên Windows thật**: xem [Giới hạn](#16-giới-hạn-đã-biết) và [`docs/huong-dan/04_KIEM_THU_WINDOWS.md`](docs/huong-dan/04_KIEM_THU_WINDOWS.md).

**Mục lục:** [1. Cần chuẩn bị](#1-cần-chuẩn-bị) · [2. Tải mã nguồn](#2-tải-mã-nguồn) · [3. Chạy máy chủ](#3-chạy-máy-chủ-và-lấy-link) · [4. Đăng nhập](#4-đăng-nhập-dashboard) · [5. Cài lên máy của trẻ](#5-cài-lên-máy-của-trẻ) · [6. Kiểm tra](#6-kiểm-tra-đã-hoạt-động) · [7. Bộ cài .exe](#7-bộ-cài-exe-người-dựng-làm-một-lần) · [8. Sự cố](#8-sự-cố-thường-gặp) · [9. Gỡ cài đặt](#9-gỡ-cài-đặt) · [Tham khảo cho người đánh giá](#10-kiểm-tra-nhanh-các-yêu-cầu-chính)

> **Mô hình:** *máy chủ* (dashboard, chạy ở bất kỳ máy nào, kể cả máy bạn) + *agent* trên máy Windows của trẻ. Làm lần lượt các mục 1 → 6 là chạy được.

---

## 1. Cần chuẩn bị

| Việc | Máy nào | Ghi chú |
|---|---|---|
| Cài **Python 3.11+** (tick **Add python.exe to PATH**) | Máy chạy máy chủ | https://www.python.org/downloads/ |
| Windows 10/11 | Máy của trẻ | Trẻ dùng **tài khoản thường**; bạn biết mật khẩu **quản trị** để cài |
| Cùng Wi‑Fi, hoặc dùng link Cloudflare | Điện thoại + máy chủ | Xem mục 3 |

Máy chủ và máy của trẻ **có thể là cùng một máy** (để thử). Git là tùy chọn (tải zip cũng được).

## 2. Tải mã nguồn

Cách dễ nhất, không cần Git: trên trang GitHub của repo bấm **Code → Download ZIP**, giải nén. Hoặc:
```bash
git clone <địa chỉ repo> NewMMT && cd NewMMT
```
Bộ cài cho máy trẻ (`installer/dist/OGKSetup-win64.zip`) **đã nằm sẵn trong repo** nếu người dựng đã làm mục 7. Nếu chưa, hệ thống vẫn chạy bằng *bản script* (cần Python trên máy trẻ).

## 3. Chạy máy chủ và lấy link

Mở **Terminal/PowerShell** trong thư mục dự án và làm **một lần**:
```bat
scripts\setup.bat
```
Sau đó chọn **một** cách chạy (giữ cửa sổ mở; đóng là máy chủ tắt):

| Bạn muốn | Lệnh | Link nhận được |
|---|---|---|
| Chỉ thử trên chính máy này | `scripts\run_server.bat` | `http://127.0.0.1:8000` |
| Dùng thêm **điện thoại cùng Wi‑Fi** (khuyến nghị) | `scripts\mo_cong_8000.bat` (một lần, tự xin quyền quản trị) rồi `scripts\run_server.bat lan` | `http://192.168.x.x:8000` |
| Dùng từ **bất kỳ đâu** (4G, nhà khác) | `scripts\run_server.bat tunnel` | `https://….trycloudflare.com` (đổi mỗi lần chạy) |

Khung **LINK DASHBOARD** in ra link. Với `tunnel`, trình duyệt chỉ tự mở khi link đã thật sự vào được (có thể mất ~1 phút). Link đổi mỗi lần chạy ⇒ **tải lại bộ cài từ dashboard** sau mỗi lần đổi link (máy trẻ cài bằng link cũ sẽ không đồng bộ được). Chi tiết, Linux/Codespaces, link không mở được: [`docs/huong-dan/02_LAY_LINK.md`](docs/huong-dan/02_LAY_LINK.md).

## 4. Đăng nhập dashboard

Mở link bằng máy tính **hoặc điện thoại** (giao diện tự chuyển sang dạng điện thoại; nút 📱/🖥 trên đầu trang để đổi thủ công).

| Vai trò | Đăng nhập | Mật khẩu |
|---|---|---|
| Phụ huynh | `phuhuynh@demo.vn` | `MatKhauDemo2026` |
| Trẻ (chỉ xem) | `be.an` | `BeAn2026Demo` |

Hồ sơ **Bé An** đã tạo sẵn. **Đổi mật khẩu demo** nếu mở ra Internet (`python server/reset_password.py <email>`).

## 5. Cài lên máy của trẻ

1. Dashboard → bấm hồ sơ **Bé An** → **Thiết bị** → **⬇ Tải bộ cài (.zip)** → **Tạo mã** (8 ký tự, hiệu lực 10 phút, có đồng hồ đếm ngược).
2. Chép zip sang máy của trẻ (mở dashboard ngay trên máy đó thì tải trực tiếp) và **giải nén** (không chạy trong zip).
3. Bấm đúp tệp cài đặt:

| Thấy sau khi giải nén | Bấm đúp | Cần Python? |
|---|---|---|
| `OGKSetup\OGKSetup.exe` (**khuyến nghị**) | `OGKSetup.exe` | Không |
| `OpenGuardKids-Setup\CAI_DAT.bat` (khi repo chưa có `.exe`) | `CAI_DAT.bat` | Có, 3.11+ |

4. Windows hỏi quyền: **More info → Run anyway** (nếu có cảnh báo xanh), rồi **Yes**.
5. Nhập **mã ghép**, tích ô đồng ý, **lần đầu nên tích “Chỉ quan sát”** (không khóa máy), **không** tích “Không bật lọc web” → **Cài đặt** (1–3 phút).
6. Khi hộp thoại báo **“Đã bật lọc web”**: **đóng hẳn và mở lại trình duyệt**.

Chi tiết từng màn hình: [`docs/huong-dan/01_PHU_HUYNH.md`](docs/huong-dan/01_PHU_HUYNH.md). Thử chặn web an toàn kể cả ban đêm: [`06_THU_LOC_WEB_AN_TOAN.md`](docs/huong-dan/06_THU_LOC_WEB_AN_TOAN.md).

> Làm thử khóa/chặn bằng **tài khoản Windows thường**: tài khoản quản trị được miễn khóa (để không tự khóa mình). Bị khóa không vào được máy: [`05_GO_KHAN_CAP.md`](docs/huong-dan/05_GO_KHAN_CAP.md).

## 6. Kiểm tra đã hoạt động

Trong vòng ~1 phút sau khi cài:
- Dashboard → **Thiết bị**: tên máy có chấm **xanh** và hộp mã báo **“Đã ghép đôi”**.
- Góc phải thanh tác vụ có biểu tượng **OGK** (bấm mũi tên **^** nếu chưa thấy). Muốn ghim: chuột phải lối tắt “Hôm nay em đã dùng gì” trên màn hình → *Pin to taskbar*.
- Dashboard → **Lọc web** → thêm luật chặn `example.com` → **Lưu**; sau ≤ 60 giây mở `example.com` trên máy trẻ phải bị chặn, `vietjack.com` vẫn vào được.
- Không chắc? Máy trẻ: mở `OGKSetup.exe` → **Kiểm tra bộ lọc web**: dòng nào **LOI** là chỗ cần sửa (có phép thử thật qua Windows).

## 7. Bộ cài `.exe` (người dựng làm một lần)

`OGKSetup.exe` chỉ dựng được trên Windows nên do **GitHub Actions** dựng. Làm **một lần**, và lặp lại **mỗi khi sửa mã trong `agent/` hoặc `common/`**:

1. Đẩy mã lên GitHub (`git push`). Tab **Actions → build-installer** tự chạy (hoặc bấm *Run workflow*); đợi **xanh** (vài phút).
2. Trên máy của bạn chạy **một lệnh**: `scripts\luu_bo_cai_vao_repo.bat` (Linux/Codespaces: `bash scripts/luu_bo_cai_vao_repo.sh`). Lệnh tải `OGKSetup-win64.zip` về `installer/dist/`, rồi `git add/commit/push` tệp đó vào repo.
3. Xong: **ai clone/pull repo đều có bộ cài `.exe`**, không cần Actions hay tài khoản GitHub riêng. Khởi động lại máy chủ không cần thiết; tải lại bộ cài từ dashboard.

Không tải tự động được (repo riêng tư, Actions lỗi): GitHub → Actions → lần chạy xanh → **Artifacts → OGKSetup-win64**, giải nén ra `OGKSetup-win64.zip`, đặt vào `installer/dist/` rồi `git add installer/dist/OGKSetup-win64.zip && git commit && git push`. Chi tiết: [`docs/huong-dan/03_CAI_DAT_KY_THUAT.md`](docs/huong-dan/03_CAI_DAT_KY_THUAT.md).

> **Bản agent mới chỉ tới máy trẻ khi dựng lại `.exe`, gỡ bản cũ và cài lại.** Máy chủ/dashboard cập nhật ngay khi chạy lại.

## 8. Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Điện thoại không mở được link | Cùng Wi‑Fi (không Wi‑Fi khách/4G); chạy `scripts\mo_cong_8000.bat` một lần; hoặc dùng `tunnel` |
| Link Cloudflare không mở được | Đợi script báo `[OK]`; thử `ipconfig /flushdns`; hoặc mở bằng điện thoại 4G; mạng chặn thì dùng `lan` |
| Chỉ thấy `CAI_DAT.bat`, không thấy `OGKSetup.exe` | Repo chưa có `installer/dist/OGKSetup-win64.zip` ⇒ làm mục 7 rồi **tải lại bộ cài** |
| Bộ cài báo “Không kết nối được tới máy chủ” | Link đã đổi ⇒ **tải lại bộ cài** từ dashboard |
| Đã chặn trang nhưng vẫn vào được | Đóng hẳn trình duyệt, thử ẩn danh, `ipconfig /flushdns` (cmd quản trị); chạy **Kiểm tra bộ lọc web**; đừng tích “Không bật lọc web” |
| Không thấy biểu tượng OGK | Đợi 1 phút, bấm mũi tên **^**; xem `%TEMP%\ogk-tray.log` |
| Mã ghép sai/hết hạn | Bấm **Tạo mã mới** (mã sống 10 phút, dùng một lần) |
| Máy bị khóa / mất Internet | [`05_GO_KHAN_CAP.md`](docs/huong-dan/05_GO_KHAN_CAP.md) hoặc `scripts\go_sach_may.bat` (chạy bằng quyền quản trị) |

## 9. Gỡ cài đặt

| Cách | Kết quả |
|---|---|
| Dashboard → **Thiết bị → Gỡ máy này** | Máy trẻ tự trả DNS/tường lửa và **xóa hẳn chương trình + dữ liệu** trong vài giây (nếu đang bật và có mạng; nếu tắt thì làm khi mở máy) |
| Máy trẻ: `OGKSetup.exe` → nhập email + mật khẩu phụ huynh → **Gỡ cài đặt** | Gỡ ngay tại máy |
| Máy chủ không còn | `OGKSetup.exe` → *Dọn máy bằng quyền quản trị Windows*, hoặc `scripts\go_sach_may.bat` |

---

# Tham khảo (cho nhóm làm đồ án / người đánh giá)

## 10. Kiểm tra nhanh các yêu cầu chính

Sau khi cài xong agent (**không** tích *Không bật lọc web*), đối chiếu đề bài (kịch bản quay video đầy đủ: [`demo/KICH_BAN_DEMO.md`](demo/KICH_BAN_DEMO.md)).

> **Làm các thử nghiệm khóa/chặn bằng TÀI KHOẢN WINDOWS THƯỜNG.** Tài khoản quản trị được miễn (để không tự khóa mình) và ô *Chỉ quan sát* tắt hẳn việc khóa. Bị khóa không vào được máy: [`docs/huong-dan/05_GO_KHAN_CAP.md`](docs/huong-dan/05_GO_KHAN_CAP.md).

| Yêu cầu của đề | Cách thử (~1 phút mỗi mục) | Kết quả mong đợi |
|---|---|---|
| F1 Hạn mức theo ngày | Dashboard → *Ứng dụng & Khung giờ* → đặt hạn mức 3 phút | Máy cảnh báo rồi khóa đúng hạn (có 60 s ân hạn) |
| F1 Khóa khẩn < 5 s | *Điều khiển từ xa* → **Khóa ngay** | Máy khóa trong vài giây (đo thực tế e2e ≈ 0,7 s) |
| F4 Chính sách ≤ 60 s | Đổi một luật bất kỳ | Có hiệu lực trên máy trong ≤ 60 s (đo e2e ≈ 0,1 s) |
| F2 Lọc web theo nhóm | Máy trẻ mở `facebook.com` (trẻ 6–11) và `vietjack.com` | Facebook bị chặn có giải thích; trang học được vào |
| F2 Đổi DNS thủ công | Cài đầy đủ (không tích *Không bật lọc web*), đặt DNS 8.8.8.8 | Bị tường lửa chặn / watchdog đặt lại (xem giới hạn) |
| F2 Chặn ứng dụng | Thêm luật chặn `notepad.exe` | Notepad bị đóng + cửa sổ giải thích lý do |
| F3 Báo cáo, xóa dữ liệu | *Báo cáo*; *Thiết bị → Xóa toàn bộ dữ liệu* | Có biểu đồ, xuất CSV/PDF; xóa cả máy chủ và bộ đệm agent |
| F4 Ngoại tuyến | Tắt mạng máy trẻ 10 phút | Vẫn cưỡng chế luật đã lưu; đồng bộ lại không mất sự kiện |
| F5 Vai trò & bảo mật | Đăng nhập `be.an`; thử mật khẩu sai 5 lần | Trẻ chỉ xem; tài khoản bị khóa 15 phút |
| F2 Danh sách theo nhóm | Dashboard → Lọc web → **Danh sách trang theo nhóm**: chuyển `facebook.com` sang nhóm khác, thêm `zing.vn` vào *Trò chơi*, lưu | Máy con áp dụng nhóm mới trong ≤ 60 s |
| F2 Lọc web hoạt động | Máy trẻ mở `OGKSetup.exe` → **Kiểm tra bộ lọc web** | Mọi dòng OK; chặn có hiệu lực sau khi mở lại trình duyệt |
| NT4 Gỡ hợp pháp | *Gỡ máy này* hoặc `OGKSetup.exe` → gỡ cài đặt | Máy trả về bình thường, có nhật ký |

Danh sách đo trên Windows điền kết quả: [`docs/huong-dan/04_KIEM_THU_WINDOWS.md`](docs/huong-dan/04_KIEM_THU_WINDOWS.md).

---

## 11. Chạy kiểm thử

```bash
bash scripts/run_tests.sh          # Linux/Codespaces — hoặc scripts\run_tests.bat (Windows)
```
Chạy toàn bộ **183 test** (đề yêu cầu ≥ 15 đơn vị + ≥ 5 tích hợp) và lưu kết quả vào `docs/evidence/ket_qua_test.txt` (chụp màn hình nộp kèm). Nhóm test: đơn vị (`test_unit.py`, `test_hardening.py`), tích hợp agent (`test_integration_agent.py`), API máy chủ (`test_server_*.py`, `test_accounts.py`), cài đặt (`test_setup_core.py`) và **hệ thống thật** `test_e2e_live.py` (tự dựng máy chủ HTTPS + agent, in số đo trễ). Giao diện: `bash scripts/ui_smoke.sh` (jsdom, không cần trình duyệt). Dữ liệu kiểm thử tên miền: 50 miền chặn + 20 miền học tập **công khai, an toàn** (`test_acceptance_block_50_allow_20`).

Máy chủ dùng FastAPI (xây trên thư viện Starlette); bộ kiểm thử dùng `TestClient` của Starlette để gọi API không cần mở cổng mạng. Cảnh báo `StarletteDeprecationWarning` khi chạy test đến từ thư viện này, không phải từ mã của nhóm, nên đã được ẩn trong `pytest.ini`.

---

## 12. Kiến trúc

```
 Máy Windows của trẻ                                   Máy chủ (FastAPI)              Phụ huynh / trẻ
┌───────────────────────────────────────┐   HTTPS/TLS1.2+   ┌──────────────────┐   ┌───────────────┐
│ Dịch vụ OGK (SYSTEM, tự khởi động lại) │ ── nhịp tim 60 s ─►│ API + SQLite     │◄──│ Dashboard web │
│  • Enforcer: giờ, hạn mức, ứng dụng    │ ◄─ WebSocket ──────│ chính sách ký    │   │ (điện thoại/PC)│
│  • DNS proxy 127.0.0.1:53 + bộ lọc     │  (lệnh khẩn <5 s)  │ HMAC, kiểm toán  │   └───────────────┘
│  • DoH upstream, watchdog DNS          │                    └──────────────────┘
│ Tray (quyền người dùng): biểu tượng,   │
│  thông báo, trang "Hôm nay em đã dùng" │
│ OGKSetup.exe: cài/gỡ bằng mã ghép      │
└───────────────────────────────────────┘
```
- **Vai trò (đề F5):** `parent`/`admin` (dashboard đầy đủ) và `child` (tài khoản của trẻ: chỉ xem phần của mình + gửi yêu cầu; hai bảng phiên tách biệt, chống leo thang đặc quyền và IDOR).
- **Chính sách** do máy chủ **ký HMAC** gắn với từng thiết bị; agent từ chối chính sách sai chữ ký, sai định dạng hoặc phiên bản cũ.
- **Giao thức:** nhịp tim 60 s (agent gửi trạng thái, nhận phiên bản chính sách + lệnh chờ); WebSocket cho lệnh khẩn; token truy cập 15 phút + refresh token; TLS ≥ 1.2 và ghim chứng chỉ (hoặc chứng chỉ CA thật).
- **Bền vững:** mất mạng vẫn cưỡng chế theo chính sách đã lưu; đồng hồ hệ thống bị chỉnh được phát hiện (mốc đơn điệu); khi phụ huynh gỡ máy/xóa hồ sơ, máy **tự nhả** luật (khôi phục DNS/tường lửa) thay vì bị kẹt.

---

## 13. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `agent/` | Agent Windows: `enforcer`, `dnsproxy`/`dnsfilter`, `upstream` (UDP/DoH), `app_control`, `netenforce`, `tray`, `service`; bộ cài: `setup_core`, `installer_gui`, `launcher`, `installer/build_exe.*`; script thay thế `install_windows.ps1`, `uninstall_windows.ps1` |
| `common/` | Gói `ogk_common` dùng chung: lập lịch/hạn mức, chính sách + chữ ký, phân loại tên miền (`data/classification.csv`, 216 mục, 6 nhóm), sự kiện |
| `server/` | FastAPI: `app.py`, `db.py`, `migrations.py` (3 phiên bản), `security.py`, `reports.py`, `installer_pack.py`; `seed.py`, `migrate.py`, `reset_password.py`, `gen_cert.py` |
| `dashboard/` | Giao diện phụ huynh + trang của trẻ `/kid` (HTML/JS thuần, CSP chặt) |
| `tests/` | 183 test (xem mục 11); `tests/ui/` kiểm thử giao diện |
| `tools/` | Đo độ trễ DNS, đo CPU/RAM agent, nhập danh sách chặn |
| `scripts/` | `setup`, `run_server` (in link), `run_server_lan`, `fetch_installer` (`.sh` và `.bat`), `go_sach_may.bat` (dọn sạch máy khi bị kẹt/mất mạng), `mo_cong_8000.bat`/`dong_cong_8000.bat` (tường lửa cho điện thoại; `run_server.* tunnel` = link Cloudflare), `agent_dev.bat` (thử agent không cài), `run_tests`, `ui_smoke`, `agent_dev` cho Linux (`.sh`) và Windows (`.bat`) |
| `installer/dist/` | Nơi đặt `OGKSetup-win64.zip` (**được commit vào repo**, xem mục 7) |
| `.github/workflows/` | `build-installer.yml`: dựng + kiểm tra + cài thử `.exe` trên Windows |
| `docs/` | Tài liệu (xem [`docs/README.md`](docs/README.md)) |
| `demo/` | Kịch bản quay video demo |

---

## 14. Cấu hình và lệnh hay dùng

**Máy chủ** (biến môi trường):

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `OGK_DEV=1` | HTTP thuần để thử (cookie không Secure, bật `/api/docs`). **Không dùng khi triển khai** | tắt |
| `OGK_ALLOW_REGISTRATION=0` | Tắt đăng ký phụ huynh mới (bật khi mở cổng ra Internet) | bật |
| `OGK_DATA_DIR` | Nơi lưu CSDL và khóa | `server/data` |
| `OGK_SECRET`, `OGK_DATA_KEY` | Khóa ký phiên / khóa AES-GCM (không đặt = tự sinh vào `OGK_DATA_DIR`) | tự sinh |
| `OGK_DB_URL` | Chuỗi kết nối CSDL | SQLite trong `OGK_DATA_DIR` |
| `OGK_PUBLIC_URL` | Địa chỉ công khai nhúng vào bộ cài (`run_server.*` tự đặt) | suy ra từ trình duyệt |
| `OGK_PIN` | SHA-256 chứng chỉ tự ký nhúng vào bộ cài (`run_server_lan.*` đặt) | rỗng |
| `OGK_INSTALLER_DIR` | Thư mục chứa `OGKSetup-win64.zip` | `installer/dist` |

**Agent:** `python -m ogk_agent config show` / `config set <khóa> <giá trị>` (ví dụ `upstream_mode doh`, `dns_port 5353`).

**Lệnh:**
```bash
python server/seed.py                  # tạo/tái sử dụng tài khoản demo + hồ sơ "Bé An" + MÃ GHÉP mới
python server/migrate.py               # in/áp dụng phiên bản CSDL (máy chủ cũng tự chạy khi khởi động)
python server/reset_password.py <email>   # đặt lại mật khẩu (--kid <tên>; --disable-2fa)
bash scripts/fetch_installer.sh        # (Windows: scripts\fetch_installer.bat) tải OGKSetup.exe do GitHub Actions dựng về máy chủ
python tools/measure_dns_latency.py --proxy 127.0.0.1 --proxy-port 5353    # số liệu M4
```

---

## 15. Sản phẩm nộp (đối chiếu đề bài)

| Sản phẩm (đề mục 8) | Đường dẫn | Tình trạng |
|---|---|---|
| Mã agent | `/agent` | ✅ (cần chạy `docs/huong-dan/04_KIEM_THU_WINDOWS.md`) |
| Mã máy chủ, migration, seed + tài khoản demo | `/server`, mục 4 README | ✅ |
| Dashboard | `/dashboard` | ✅ |
| Kiểm thử tự động + ảnh chụp kết quả | `/tests`, `docs/evidence/` | ✅ 183 test; ⬜ nhóm chụp ảnh (`scripts/run_tests.*`) |
| Báo cáo chính 20–30 trang | `docs/BaoCao.docx` | ⬜ nhóm viết – khung gợi ý: [`docs/nop-bai/BAO_CAO_DE_CUONG.md`](docs/nop-bai/BAO_CAO_DE_CUONG.md) |
| Phụ lục kỹ thuật mạng M1–M6 | `docs/BaoCaoKyThuatMang.pdf` | ⬜ điền số đo vào [`docs/BaoCaoKyThuatMang.md`](docs/BaoCaoKyThuatMang.md) rồi xuất PDF |
| Dữ liệu – mục đích – thời hạn – người xem (+ bản cho trẻ) | [`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/PRIVACY_TRE_EM.md`](docs/PRIVACY_TRE_EM.md) | ✅ |
| Mô hình đe dọa STRIDE (≥ 8) + ASVS | [`docs/THREATMODEL.md`](docs/THREATMODEL.md) | ✅ 22 mối đe dọa |
| Khai báo dùng AI | [`docs/AI_USAGE.md`](docs/AI_USAGE.md) | ✅ nhóm rà lại cho đúng thực tế |
| Video demo | `demo/video.mp4` | ⬜ nhóm quay theo [`demo/KICH_BAN_DEMO.md`](demo/KICH_BAN_DEMO.md) |
| README cài đặt được trong 15 phút | `README.md` (tệp này) | ✅ |

Đánh giá độ hoàn thiện so với đề và danh sách việc còn lại: [`docs/nop-bai/DANH_GIA_DO_AN.md`](docs/nop-bai/DANH_GIA_DO_AN.md), [`docs/nop-bai/CHECKLIST_NOP_BAI.md`](docs/nop-bai/CHECKLIST_NOP_BAI.md).

---

## 16. Giới hạn đã biết

Nêu trung thực theo đề (LO3: phân tích đường vòng và giới hạn). Chi tiết: [`docs/THREATMODEL.md`](docs/THREATMODEL.md), [`docs/BaoCaoKyThuatMang.md`](docs/BaoCaoKyThuatMang.md).

- Không chặn được: truy cập thẳng bằng địa chỉ IP, VPN/Tor, trẻ có quyền Administrator, khởi động từ USB. **Tài khoản quản trị được miễn khóa/chặn ứng dụng** (có chủ đích, tránh tự khóa); trẻ phải dùng tài khoản thường.
- Chế độ DNS `udp` (dùng khi thử) chừa máy chủ upstream nên đặt DNS 8.8.8.8 vẫn lọt; chế độ `doh` (mặc định khi cài đủ) chặn mọi cổng 53/853.
- `OGKSetup.exe`: dựng và cài thử tự động trên Windows bằng GitHub Actions nhưng **chưa được người chạy thử trọn vẹn** (UAC, SmartScreen, khóa máy thật, luật tường lửa). Bản chưa ký số nên Windows/diệt virus có thể cảnh báo.
- **Lọc web luôn ưu tiên giữ Internet cho trẻ**: có cầu dao tự động trả DNS về như cũ khi bộ lọc hỏng; tường lửa chặn DNS ngoài là tùy chọn nâng cao mặc định TẮT (nên ứng dụng tự đặt DNS riêng, ví dụ 8.8.8.8, có thể lọt – nêu rõ trong báo cáo kỹ thuật mạng).
- Chế độ upstream `auto` thử DoH rồi lùi về DNS gốc của máy; khi phải lùi về UDP thì tường lửa chỉ ở mức vừa (xem `docs/huong-dan/03_CAI_DAT_KY_THUAT.md`).
- Lọc web (DNS) áp dụng cho **cả máy**, mọi tài khoản; riêng khóa máy/đóng ứng dụng thì tài khoản quản trị được miễn. Cổng 53 bị chương trình khác chiếm (Docker, WSL, ICS…) làm lọc web không bật được – công cụ **Kiểm tra bộ lọc web** chỉ ra.
- Mật khẩu trẻ ≥ 8 ký tự (phụ huynh ≥ 10), không có 2FA cho trẻ; chưa có nút "quên mật khẩu" trên web (dùng `reset_password.py`).
- Agent không tự cập nhật: đổi mã phải cài lại bằng bộ cài mới. Địa chỉ máy chủ nằm trong bộ cài nên đổi địa chỉ phải tải lại bộ cài.
- Số đo hiệu năng (M4) phải đo trên Windows; số trong test e2e (Linux) chỉ là ví dụ.

## 17. Pháp lý và đạo đức

Ghép đôi (nhập mã + tích đồng ý trong cửa sổ cài đặt) là ghi nhận phụ huynh đồng ý theo Nghị định 13/2023/NĐ-CP. Dữ liệu tối thiểu, lưu 90 ngày, xóa được; trẻ xem được đúng dữ liệu phụ huynh xem. Đường dây bảo vệ trẻ em: **111**. Xem [`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/PRIVACY_TRE_EM.md`](docs/PRIVACY_TRE_EM.md), [`docs/THREATMODEL.md`](docs/THREATMODEL.md).
