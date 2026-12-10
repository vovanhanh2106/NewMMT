# OpenGuard Kids – Quản lý máy tính trẻ em (đồ án Mạng máy tính)

Phần mềm **minh bạch, có sự đồng ý của phụ huynh**, giúp phụ huynh đặt giờ dùng máy, lọc web theo độ tuổi, kiểm soát ứng dụng và xem báo cáo cho máy Windows của con. Không ẩn mình, không ghi bàn phím/màn hình/nội dung: trẻ luôn thấy biểu tượng ở khay hệ thống và xem được phần mềm ghi nhận gì.

> **Trạng thái (bản 1.1):** 83 test tự động đạt trên Linux, kể cả một kịch bản end-to-end thật (HTTPS ghim chứng chỉ ⇄ agent ⇄ WebSocket ⇄ DNS qua UDP). Các phần chỉ có trên Windows (dịch vụ, Tray, khóa máy, firewall, đổi DNS) **chưa được chạy thử** – xem [`docs/KIEM_THU_WINDOWS.md`](docs/KIEM_THU_WINDOWS.md). Đánh giá chi tiết so với đề: [`docs/DANH_GIA_DO_AN.md`](docs/DANH_GIA_DO_AN.md).

## 1. Bắt đầu nhanh (chọn đúng môi trường của bạn)

| Bạn dùng | Làm gì | Đọc |
|---|---|---|
| **GitHub Codespaces** (Linux, trên web) | Chạy máy chủ + dashboard + test + agent thử (không Tray/khóa máy) | [Hướng dẫn mục A](docs/HUONG_DAN_CAI_DAT.md#a-github-codespaces) |
| **VS Code trên Windows** | Chạy máy chủ thử, test; **cài agent thật** lên máy Windows | [mục B](docs/HUONG_DAN_CAI_DAT.md#b-vs-code-trên-windows-máy-của-cộng-sự) và [mục C](docs/HUONG_DAN_CAI_DAT.md#c-cài-agent-thật-lên-máy-windows-của-trẻ) |

Cách nhanh nhất để thấy hệ thống chạy (Codespaces hoặc Linux/macOS):

```bash
bash scripts/setup.sh          # cài thư viện (1 lần)
bash scripts/run_server.sh     # tạo tài khoản demo + chạy máy chủ, in ra MÃ GHÉP
bash scripts/run_tests.sh      # (terminal khác) chạy 83 test, lưu minh chứng vào docs/evidence/
```
Windows (VS Code): `scripts\setup.bat`, rồi `scripts\run_server.bat`, `scripts\run_tests.bat`.

Tài khoản demo: `phuhuynh@demo.vn` / `MatKhauDemo2026` (đổi ngay nếu máy chủ mở ra Internet).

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
└───────────────────────────────────────┘
```
Điểm then chốt: chính sách do máy chủ **ký HMAC** gắn với từng thiết bị; agent từ chối chính sách sai chữ ký/sai định dạng/phiên bản cũ; mất mạng vẫn cưỡng chế theo chính sách đã lưu; đồng hồ hệ thống bị chỉnh được phát hiện (mốc đơn điệu).

## 3. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `common/` | Gói `ogk_common` dùng chung: lập lịch/hạn mức (`timeeval`), chính sách + chữ ký, phân loại tên miền (`data/classification.csv`, 216 mục), sự kiện |
| `agent/` | Agent Windows: `enforcer`, `dnsproxy/dnsfilter`, `upstream` (UDP/DoH), `app_control`, `netenforce`, `tray`, `service`, `install_windows.ps1`, `uninstall_windows.ps1` |
| `server/` | FastAPI: `app.py`, `db.py`, `migrations.py`, `security.py`, `reports.py`; `seed.py`, `migrate.py`, `gen_cert.py` |
| `dashboard/` | Giao diện phụ huynh (HTML/JS thuần, CSP chặt) |
| `tests/` | 83 test: đơn vị, tích hợp, `test_e2e_live.py` (hệ thống thật) |
| `tools/` | Đo độ trễ DNS, đo CPU/RAM agent, nhập danh sách chặn |
| `scripts/` | `setup`, `run_server`, `run_tests`, `agent_dev` cho Linux (`.sh`) và Windows (`.bat`) |
| `docs/` | Đánh giá, hướng dẫn, mô hình đe dọa, quyền riêng tư, báo cáo mạng, checklist nộp bài |

## 4. Cấu hình máy chủ (biến môi trường)

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `OGK_DEV=1` | Chạy HTTP thuần để thử (cookie không đặt cờ Secure, bật `/api/docs`). **Không dùng khi triển khai** | tắt |
| `OGK_ALLOW_REGISTRATION=0` | Tắt đăng ký tài khoản mới (**bật khi mở cổng ra Internet/Codespaces public**) | bật |
| `OGK_DATA_DIR` | Nơi lưu CSDL và khóa | `server/data` |
| `OGK_SECRET`, `OGK_DATA_KEY` | Khóa ký phiên / khóa AES-GCM (nếu không đặt sẽ tự sinh vào `OGK_DATA_DIR`) | tự sinh |
| `OGK_DB_URL` | Chuỗi kết nối CSDL | SQLite trong `OGK_DATA_DIR` |

Agent: `python -m ogk_agent config show` / `config set <khóa> <giá trị>` (vd. `upstream_mode doh`, `dns_port 5353`).

## 5. Lệnh hay dùng

```bash
python server/seed.py          # tạo/tái sử dụng tài khoản demo + hồ sơ "Bé An" + MÃ GHÉP mới (10 phút)
python server/migrate.py       # in/áp dụng phiên bản CSDL
python -m pytest tests -v      # toàn bộ test (cần đã cài: pip install -r requirements.txt)
python tools/measure_dns_latency.py --proxy 127.0.0.1 --proxy-port 5353   # số liệu M4
```

## 6. Pháp lý & đạo đức
Ghép đôi = ghi nhận phụ huynh đồng ý (Nghị định 13/2023/NĐ-CP). Dữ liệu tối thiểu, lưu 90 ngày, xóa được. Xem [`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/PRIVACY_TRE_EM.md`](docs/PRIVACY_TRE_EM.md), [`docs/THREATMODEL.md`](docs/THREATMODEL.md). Khai báo AI: [`docs/AI_USAGE.md`](docs/AI_USAGE.md). Đường dây bảo vệ trẻ em: **111**.
