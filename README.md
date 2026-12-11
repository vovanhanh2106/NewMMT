# OpenGuard Kids – Quản lý máy tính trẻ em (đồ án Mạng máy tính)

Phần mềm **minh bạch, có sự đồng ý của phụ huynh**, giúp phụ huynh đặt giờ dùng máy, lọc web theo độ tuổi, kiểm soát ứng dụng và xem báo cáo cho máy Windows của con. Không ẩn mình, không ghi bàn phím/màn hình/nội dung: trẻ luôn thấy biểu tượng ở khay hệ thống và xem được phần mềm ghi nhận gì.

> **Trạng thái (bản 1.2):** 108 test tự động đạt trên Linux, kể cả kịch bản end-to-end thật (HTTPS ghim chứng chỉ ⇄ agent ⇄ WebSocket ⇄ DNS qua UDP ⇄ gỡ máy từ xa) và kiểm thử giao diện bằng jsdom. Các phần chỉ có trên Windows (dịch vụ, Tray, khóa máy, tường lửa, đổi DNS, **bộ cài `.exe`**) **chưa được chạy thử trên Windows thật** – xem [`docs/KIEM_THU_WINDOWS.md`](docs/KIEM_THU_WINDOWS.md); workflow GitHub Actions `build-installer` dựng và cài thử `.exe` trên máy Windows của GitHub. Đánh giá so với đề: [`docs/DANH_GIA_DO_AN.md`](docs/DANH_GIA_DO_AN.md).

## 1. Bắt đầu nhanh

```bash
bash scripts/setup.sh          # cài thư viện (1 lần)
bash scripts/run_server.sh     # chạy máy chủ + tạo tài khoản demo; IN RA LINK dashboard mở được bằng điện thoại
bash scripts/run_tests.sh      # 108 test, lưu minh chứng vào docs/evidence/
```
Windows (VS Code): `scripts\setup.bat`, `scripts\run_server.bat`, `scripts\run_tests.bat`. Hướng dẫn từng bước đầy đủ: **[`docs/HUONG_DAN_CAI_DAT.md`](docs/HUONG_DAN_CAI_DAT.md)**.

**Luồng sử dụng:** chạy máy chủ → mở link trên điện thoại, đăng nhập phụ huynh → *Thêm hồ sơ trẻ* → *Thiết bị → Thêm thiết bị* (tải `.zip` + tạo mã 8 ký tự) → trên máy của trẻ giải nén, bấm đúp `OGKSetup.exe`, nhập mã → tự cài và chạy. Trẻ xem phần của mình bằng biểu tượng OGK ở khay hệ thống / lối tắt trên màn hình, hoặc đăng nhập link bằng tài khoản của trẻ.

| Vai trò | Đăng nhập demo | Mật khẩu |
|---|---|---|
| Phụ huynh (quản trị) | `phuhuynh@demo.vn` | `MatKhauDemo2026` |
| Trẻ (chỉ xem) | `be.an` | `BeAn2026Demo` |

Đổi mật khẩu demo nếu mở máy chủ ra Internet. Đường dây bảo vệ trẻ em: **111**.

## 2. Kiến trúc

```
 Máy Windows của trẻ                                   Máy chủ (FastAPI)              Phụ huynh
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
Vai trò (đề mục F5): **parent / admin** (dashboard đầy đủ) và **child** (tài khoản của trẻ: chỉ xem phần của mình + gửi yêu cầu; hai bảng phiên tách biệt). Điểm then chốt: chính sách do máy chủ **ký HMAC** gắn với từng thiết bị; agent từ chối chính sách sai chữ ký/sai định dạng/phiên bản cũ; khi phụ huynh gỡ máy hoặc xóa hồ sơ, máy **tự nhả** luật (khôi phục DNS/tường lửa) thay vì bị kẹt; mất mạng vẫn cưỡng chế theo chính sách đã lưu; đồng hồ hệ thống bị chỉnh được phát hiện (mốc đơn điệu).

## 3. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `common/` | Gói `ogk_common` dùng chung: lập lịch/hạn mức (`timeeval`), chính sách + chữ ký, phân loại tên miền (`data/classification.csv`, 216 mục), sự kiện |
| `agent/` | Agent Windows: `enforcer`, `dnsproxy/dnsfilter`, `upstream` (UDP/DoH), `app_control`, `netenforce`, `tray`, `service`; **bộ cài**: `setup_core`, `installer_gui`, `launcher`, `installer/build_exe.*`; script thay thế `install_windows.ps1`, `uninstall_windows.ps1` |
| `server/` | FastAPI: `app.py`, `db.py`, `migrations.py` (3 phiên bản), `security.py`, `reports.py`, `installer_pack.py` (tạo zip bộ cài); `seed.py`, `migrate.py`, `gen_cert.py` |
| `dashboard/` | Giao diện phụ huynh + trang của trẻ `/kid` (HTML/JS thuần, CSP chặt) |
| `installer/dist/` | Nơi đặt `OGKSetup-win64.zip` (không nằm trong git) |
| `.github/workflows/` | `build-installer.yml`: dựng + kiểm tra + cài thử `.exe` trên Windows |
| `tests/` | 108 test: đơn vị, tích hợp, `test_e2e_live.py` (hệ thống thật), `test_accounts.py`, `test_setup_core.py`; `tests/ui/` kiểm thử giao diện |
| `tools/` | Đo độ trễ DNS, đo CPU/RAM agent, nhập danh sách chặn |
| `scripts/` | `setup`, `run_server` (in link), `run_server_lan`, `fetch_installer`, `run_tests`, `ui_smoke`, `agent_dev` cho Linux (`.sh`) và Windows (`.bat`) |
| `docs/` | Đánh giá, hướng dẫn, mô hình đe dọa, quyền riêng tư, báo cáo mạng, checklist nộp bài |

## 4. Cấu hình máy chủ (biến môi trường)

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `OGK_DEV=1` | Chạy HTTP thuần để thử (cookie không đặt cờ Secure, bật `/api/docs`). **Không dùng khi triển khai** | tắt |
| `OGK_ALLOW_REGISTRATION=0` | Tắt đăng ký tài khoản mới (**bật khi mở cổng ra Internet/Codespaces public**) | bật |
| `OGK_DATA_DIR` | Nơi lưu CSDL và khóa | `server/data` |
| `OGK_PUBLIC_URL` | Địa chỉ công khai của máy chủ, nhúng vào bộ cài (`run_server.sh` tự đặt trong Codespaces) | suy ra từ trình duyệt phụ huynh |
| `OGK_PIN` | SHA-256 chứng chỉ tự ký, nhúng vào bộ cài (`run_server_lan.*` đặt); bỏ trống khi dùng chứng chỉ CA thật | rỗng |
| `OGK_INSTALLER_DIR` | Thư mục chứa `OGKSetup-win64.zip` | `installer/dist` |
| `OGK_SECRET`, `OGK_DATA_KEY` | Khóa ký phiên / khóa AES-GCM (nếu không đặt sẽ tự sinh vào `OGK_DATA_DIR`) | tự sinh |
| `OGK_DB_URL` | Chuỗi kết nối CSDL | SQLite trong `OGK_DATA_DIR` |

Agent: `python -m ogk_agent config show` / `config set <khóa> <giá trị>` (vd. `upstream_mode doh`, `dns_port 5353`).

## 5. Lệnh hay dùng

```bash
python server/seed.py          # tạo/tái sử dụng tài khoản demo + hồ sơ "Bé An" + MÃ GHÉP mới (10 phút)
python server/migrate.py       # in/áp dụng phiên bản CSDL
python -m pytest tests -v      # toàn bộ test (cần đã cài: pip install -r requirements.txt)
bash scripts/fetch_installer.sh   # tải OGKSetup.exe do GitHub Actions dựng về máy chủ
python tools/measure_dns_latency.py --proxy 127.0.0.1 --proxy-port 5353   # số liệu M4
```

## 6. Pháp lý & đạo đức
Ghép đôi (nhập mã + tích đồng ý trong cửa sổ cài đặt) = ghi nhận phụ huynh đồng ý (Nghị định 13/2023/NĐ-CP). Dữ liệu tối thiểu, lưu 90 ngày, xóa được. Xem [`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/PRIVACY_TRE_EM.md`](docs/PRIVACY_TRE_EM.md), [`docs/THREATMODEL.md`](docs/THREATMODEL.md). Khai báo AI: [`docs/AI_USAGE.md`](docs/AI_USAGE.md). Đường dây bảo vệ trẻ em: **111**.
