# OpenGuard Kids – Quản lý máy tính trẻ em (đồ án Mạng máy tính)

Phần mềm **minh bạch, có sự đồng ý của phụ huynh**, giúp bố mẹ đặt giờ dùng máy, lọc web theo độ tuổi, kiểm soát ứng dụng và xem báo cáo cho máy Windows của con. Không ẩn mình, không ghi bàn phím/màn hình/nội dung: trẻ luôn thấy biểu tượng ở khay hệ thống và xem được phần mềm ghi nhận gì.

> **Trạng thái (bản 1.2):** 180 test tự động đạt trên Linux, gồm kịch bản end-to-end thật (HTTPS ghim chứng chỉ ⇄ agent ⇄ WebSocket ⇄ DNS qua UDP ⇄ gỡ máy từ xa) và kiểm thử giao diện bằng jsdom. Phần chỉ chạy trên Windows (dịch vụ, Tray, khóa máy, tường lửa, đổi DNS, bộ cài `.exe`) **chưa được chạy thử đầy đủ trên Windows thật** – xem [Giới hạn đã biết](#9-giới-hạn-đã-biết) và [`docs/huong-dan/04_KIEM_THU_WINDOWS.md`](docs/huong-dan/04_KIEM_THU_WINDOWS.md).

**Mục lục:** [1. Cài đặt trong 15 phút](#1-cài-đặt-trong-15-phút) · [2. Tài khoản demo](#2-tài-khoản-demo) · [3. Kiểm tra nhanh](#3-kiểm-tra-nhanh-các-yêu-cầu-chính) · [4. Chạy kiểm thử](#4-chạy-kiểm-thử) · [5. Kiến trúc](#5-kiến-trúc) · [6. Cấu trúc thư mục](#6-cấu-trúc-thư-mục) · [7. Cấu hình & lệnh](#7-cấu-hình-và-lệnh-hay-dùng) · [8. Sản phẩm nộp](#8-sản-phẩm-nộp-đối-chiếu-đề-bài) · [9. Giới hạn](#9-giới-hạn-đã-biết) · [10. Pháp lý](#10-pháp-lý-và-đạo-đức) · [Tài liệu](docs/README.md)

---

## 1. Cài đặt trong 15 phút

Hệ thống gồm **hai phần**: **máy chủ + dashboard** (chạy ở đâu cũng được) và **agent trên máy Windows của trẻ**. Làm theo thứ tự; chọn **một** trong hai cách ở Bước 2.

### Bước 1. Lấy mã nguồn
```bash
git clone <địa chỉ kho> NewMMT && cd NewMMT      # hoặc giải nén NewMMT-main.zip

# lấy file hỗ trợ cài đặt từ github
scripts\fetch_installer.bat # Windows
bash scripts/fetch_installer.sh # Codespaces
```

### Bước 2. Chạy máy chủ và lấy đường link dashboard

| Cách | Khi nào dùng | Lệnh |
|---|---|---|
| **A. GitHub Codespaces** (không cần cài gì, ~8 phút) | Có tài khoản GitHub; muốn link dùng được từ điện thoại/Internet | Tạo Codespace từ kho (nút **Code → Codespaces → Create**), mở Terminal rồi: `bash scripts/run_server.sh` |
| **B. Windows + VS Code** (~12 phút) | Máy Windows có Python 3.11+ (tick *Add to PATH*) và Git | `scripts\setup.bat` rồi `scripts\run_server.bat` (thêm `lan` để điện thoại cùng Wi‑Fi mở được; thêm `tunnel` để có **link HTTPS công khai qua Cloudflare**, miễn phí, không cần cùng Wi‑Fi; đường hầm chạy ngầm và tự tắt) |
| Linux / macOS | | `bash scripts/setup.sh` rồi `OGK_LOCAL=1 bash scripts/run_server.sh` (`OGK_TUNNEL=1` cho link Cloudflare) |

Terminal in ra **khung `LINK DASHBOARD`** với đường link (Codespaces: `https://<tên>-8000.app.github.dev`; Windows: `http://127.0.0.1:8000`) và tạo sẵn tài khoản demo (mục 2). **Giữ terminal mở.** Chi tiết, cách lấy lại link, mở cổng công khai, xử lý lỗi: [`docs/huong-dan/02_LAY_LINK.md`](docs/huong-dan/02_LAY_LINK.md).

### Bước 3. Đăng nhập dashboard
Mở đường link (trên máy tính hoặc điện thoại), đăng nhập bằng tài khoản **phụ huynh** ở mục 2 → trang chủ có hồ sơ **Bé An** đã tạo sẵn.

### Bước 4. Cài agent lên máy Windows của trẻ
1. Dashboard → hồ sơ → **Thiết bị** → bấm **⬇ Tải bộ cài (.zip)** và **Tạo mã** (8 ký tự, **có đồng hồ đếm ngược 10 phút**, hết hạn thì báo và mời tạo mã mới).
2. Trên máy Windows: **giải nén zip** rồi bấm đúp tệp cài đặt. Tên tệp phụ thuộc loại bộ cài máy chủ trao:

   | Thấy sau khi giải nén | Bản | Tệp bấm đúp | Cần Python trên máy trẻ |
   |---|---|---|---|
   | `OGKSetup\OGKSetup.exe` | **Bản .exe** (khuyến nghị) | `OGKSetup.exe` | Không |
   | `OpenGuardKids-Setup\CAI_DAT.bat` | **Bản script** (khi máy chủ chưa có `.exe`) | `CAI_DAT.bat` | Có (3.11+; cài “chỉ cho tôi” cũng được) |

   Nhập mã ghép → (bản .exe: tích đồng ý) → **Cài đặt** (~2 phút).
3. ~1 phút sau biểu tượng **OGK** hiện ở khay hệ thống; dashboard thấy máy "trực tuyến" và hộp mã tự báo **“Đã ghép đôi”**.

Máy chủ có bản `.exe` hay chưa: `scripts\run_server.bat` / `run_server.sh` in dòng **“Bộ cài cho máy trẻ”**. Muốn có `.exe`: `scripts\fetch_installer.bat` (Windows) hoặc `bash scripts/fetch_installer.sh` (Codespaces) – bản `.exe` do GitHub Actions dựng – rồi **tải lại bộ cài**. Lần đầu nên tích ô **Chỉ quan sát** (không khóa máy, không đóng ứng dụng). Thử chặn web an toàn kể cả ban đêm: [`docs/huong-dan/06_THU_LOC_WEB_AN_TOAN.md`](docs/huong-dan/06_THU_LOC_WEB_AN_TOAN.md). Từng bước chi tiết: [`docs/huong-dan/01_PHU_HUYNH.md`](docs/huong-dan/01_PHU_HUYNH.md). Cài bằng PowerShell, gỡ cài đặt, sự cố: [`docs/huong-dan/03_CAI_DAT_KY_THUAT.md`](docs/huong-dan/03_CAI_DAT_KY_THUAT.md).

> Muốn thử **chặn web mà không cài gì** (kể cả ban đêm)? Windows: `scripts\agent_dev.bat enroll <MÃ>` + `run` + `dns facebook.com` — xem [`06_THU_LOC_WEB_AN_TOAN.md`](docs/huong-dan/06_THU_LOC_WEB_AN_TOAN.md).
>
> Chỉ muốn xem hệ thống phản ứng mà **chưa có máy Windows**? Trong Codespaces: `bash scripts/agent_dev.sh enroll <MÃ>` rồi `bash scripts/agent_dev.sh run` (agent thử, không có Tray/khóa màn hình thật).

---

## 2. Tài khoản demo

Do `server/seed.py` tạo (tự chạy trong `run_server.*`; chạy lại bao nhiêu lần cũng được, mỗi lần in **mã ghép mới**):

| Vai trò | Đăng nhập | Mật khẩu | Thấy gì |
|---|---|---|---|
| Phụ huynh (quản trị) | `phuhuynh@demo.vn` | `MatKhauDemo2026` | Toàn bộ bảng điều khiển |
| Trẻ (chỉ xem) | `be.an` | `BeAn2026Demo` | Trang riêng của em (`/kid`): giờ dùng, luật, xin thêm giờ |

Cùng một trang đăng nhập; hệ thống tự nhận vai trò. **Đổi mật khẩu demo** nếu mở máy chủ ra Internet. Quên mật khẩu: `python server/reset_password.py <email>` (hoặc `--kid <tên>`).

---

## 3. Kiểm tra nhanh các yêu cầu chính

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

## 4. Chạy kiểm thử

```bash
bash scripts/run_tests.sh          # Linux/Codespaces — hoặc scripts\run_tests.bat (Windows)
```
Chạy toàn bộ **180 test** (đề yêu cầu ≥ 15 đơn vị + ≥ 5 tích hợp) và lưu kết quả vào `docs/evidence/ket_qua_test.txt` (chụp màn hình nộp kèm). Nhóm test: đơn vị (`test_unit.py`, `test_hardening.py`), tích hợp agent (`test_integration_agent.py`), API máy chủ (`test_server_*.py`, `test_accounts.py`), cài đặt (`test_setup_core.py`) và **hệ thống thật** `test_e2e_live.py` (tự dựng máy chủ HTTPS + agent, in số đo trễ). Giao diện: `bash scripts/ui_smoke.sh` (jsdom, không cần trình duyệt). Dữ liệu kiểm thử tên miền: 50 miền chặn + 20 miền học tập **công khai, an toàn** (`test_acceptance_block_50_allow_20`).

Máy chủ dùng FastAPI (xây trên thư viện Starlette); bộ kiểm thử dùng `TestClient` của Starlette để gọi API không cần mở cổng mạng. Cảnh báo `StarletteDeprecationWarning` khi chạy test đến từ thư viện này, không phải từ mã của nhóm, nên đã được ẩn trong `pytest.ini`.

---

## 5. Kiến trúc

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

## 6. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `agent/` | Agent Windows: `enforcer`, `dnsproxy`/`dnsfilter`, `upstream` (UDP/DoH), `app_control`, `netenforce`, `tray`, `service`; bộ cài: `setup_core`, `installer_gui`, `launcher`, `installer/build_exe.*`; script thay thế `install_windows.ps1`, `uninstall_windows.ps1` |
| `common/` | Gói `ogk_common` dùng chung: lập lịch/hạn mức, chính sách + chữ ký, phân loại tên miền (`data/classification.csv`, 216 mục, 6 nhóm), sự kiện |
| `server/` | FastAPI: `app.py`, `db.py`, `migrations.py` (3 phiên bản), `security.py`, `reports.py`, `installer_pack.py`; `seed.py`, `migrate.py`, `reset_password.py`, `gen_cert.py` |
| `dashboard/` | Giao diện phụ huynh + trang của trẻ `/kid` (HTML/JS thuần, CSP chặt) |
| `tests/` | 180 test (xem mục 4); `tests/ui/` kiểm thử giao diện |
| `tools/` | Đo độ trễ DNS, đo CPU/RAM agent, nhập danh sách chặn |
| `scripts/` | `setup`, `run_server` (in link), `run_server_lan`, `fetch_installer` (`.sh` và `.bat`), `go_sach_may.bat` (dọn sạch máy khi bị kẹt/mất mạng), `mo_cong_8000.bat`/`dong_cong_8000.bat` (tường lửa cho điện thoại; `run_server.* tunnel` = link Cloudflare), `agent_dev.bat` (thử agent không cài), `run_tests`, `ui_smoke`, `agent_dev` cho Linux (`.sh`) và Windows (`.bat`) |
| `installer/dist/` | Nơi đặt `OGKSetup-win64.zip` (không nằm trong git) |
| `.github/workflows/` | `build-installer.yml`: dựng + kiểm tra + cài thử `.exe` trên Windows |
| `docs/` | Tài liệu (xem [`docs/README.md`](docs/README.md)) |
| `demo/` | Kịch bản quay video demo |

---

## 7. Cấu hình và lệnh hay dùng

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
bash scripts/fetch_installer.sh        # (Windows: scripts\\fetch_installer.bat) tải OGKSetup.exe do GitHub Actions dựng về máy chủ
python tools/measure_dns_latency.py --proxy 127.0.0.1 --proxy-port 5353    # số liệu M4
```

---

## 8. Sản phẩm nộp (đối chiếu đề bài)

| Sản phẩm (đề mục 8) | Đường dẫn | Tình trạng |
|---|---|---|
| Mã agent | `/agent` | ✅ (cần chạy `docs/huong-dan/04_KIEM_THU_WINDOWS.md`) |
| Mã máy chủ, migration, seed + tài khoản demo | `/server`, mục 2 README | ✅ |
| Dashboard | `/dashboard` | ✅ |
| Kiểm thử tự động + ảnh chụp kết quả | `/tests`, `docs/evidence/` | ✅ 180 test; ⬜ nhóm chụp ảnh (`scripts/run_tests.*`) |
| Báo cáo chính 20–30 trang | `docs/BaoCao.docx` | ⬜ nhóm viết – khung gợi ý: [`docs/nop-bai/BAO_CAO_DE_CUONG.md`](docs/nop-bai/BAO_CAO_DE_CUONG.md) |
| Phụ lục kỹ thuật mạng M1–M6 | `docs/BaoCaoKyThuatMang.pdf` | ⬜ điền số đo vào [`docs/BaoCaoKyThuatMang.md`](docs/BaoCaoKyThuatMang.md) rồi xuất PDF |
| Dữ liệu – mục đích – thời hạn – người xem (+ bản cho trẻ) | [`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/PRIVACY_TRE_EM.md`](docs/PRIVACY_TRE_EM.md) | ✅ |
| Mô hình đe dọa STRIDE (≥ 8) + ASVS | [`docs/THREATMODEL.md`](docs/THREATMODEL.md) | ✅ 22 mối đe dọa |
| Khai báo dùng AI | [`docs/AI_USAGE.md`](docs/AI_USAGE.md) | ✅ nhóm rà lại cho đúng thực tế |
| Video demo | `demo/video.mp4` | ⬜ nhóm quay theo [`demo/KICH_BAN_DEMO.md`](demo/KICH_BAN_DEMO.md) |
| README cài đặt được trong 15 phút | `README.md` (tệp này) | ✅ |

Đánh giá độ hoàn thiện so với đề và danh sách việc còn lại: [`docs/nop-bai/DANH_GIA_DO_AN.md`](docs/nop-bai/DANH_GIA_DO_AN.md), [`docs/nop-bai/CHECKLIST_NOP_BAI.md`](docs/nop-bai/CHECKLIST_NOP_BAI.md).

---

## 9. Giới hạn đã biết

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

## 10. Pháp lý và đạo đức

Ghép đôi (nhập mã + tích đồng ý trong cửa sổ cài đặt) là ghi nhận phụ huynh đồng ý theo Nghị định 13/2023/NĐ-CP. Dữ liệu tối thiểu, lưu 90 ngày, xóa được; trẻ xem được đúng dữ liệu phụ huynh xem. Đường dây bảo vệ trẻ em: **111**. Xem [`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/PRIVACY_TRE_EM.md`](docs/PRIVACY_TRE_EM.md), [`docs/THREATMODEL.md`](docs/THREATMODEL.md).
