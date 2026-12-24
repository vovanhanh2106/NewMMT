# Khai báo sử dụng công cụ trí tuệ nhân tạo

| Thuộc tính | Nội dung |
|---|---|
| Hệ thống | OpenGuard Kids 1.0.0 |
| Phiên bản tài liệu | 1.1 |
| Ngày cập nhật | 24/12/2026 |
| Trạng thái | Bản nháp, nhóm phải rà soát và chỉnh cho đúng thực tế làm bài |

## 1. Mục đích

Khai báo trung thực nguồn gốc mã nguồn và tài liệu có sự tham gia của công cụ AI, cùng mức độ kiểm chứng.

## 2. Phạm vi sử dụng

| Phần | Công cụ | Mức độ | Kiểm chứng khi tạo bản nháp đầu |
|---|---|---|---|
| Bộ khung dự án (agent, server, dashboard, tài liệu mẫu) | Claude (Anthropic) | Sinh bản nháp đầu theo đề bài | Theo các dòng dưới |
| Logic lõi: `ogk_common/*`, `timeeval`, `timeguard`, `enforcer`, `app_control`, `dns*`, `store`, `security`, `netenforce.complement_ranges` | Claude | Sinh mã và kiểm thử | 48 kiểm thử đạt trong môi trường của công cụ (gồm 7 kịch bản tích hợp agent, có DNS proxy qua UDP loopback) |
| Server (`app.py`, `db.py`), `test_server_api.py` | Claude | Sinh mã | Chưa chạy được (thiếu thư viện) |
| Windows: `winplatform`, `tray`, `service`, `netenforce`, `install_windows.ps1` | Claude | Sinh mã | Chưa chạy trên Windows |
| Số liệu M1, M3–M6, ảnh chụp, video, báo cáo chính | — | Không do AI tạo | Nhóm tự đo và tự viết |

## 3. Đợt rà soát ngày 24/12/2026

| Công việc | Công cụ | Kết quả |
|---|---|---|
| Viết lại `README.md` và các tài liệu trong `docs/`, đối chiếu mã nguồn; không sửa mã | Claude | Cần nhóm đọc và xác nhận |
| Chạy lại kiểm thử trên Linux, Python 3.12 | Claude | 61/61 đạt, gồm kiểm thử API máy chủ |
| Dịch vụ Windows và script cài đặt | — | Chỉ đọc mã, **chưa chạy trên Windows** |

## 4. Nội dung nhóm cần bổ sung

| Mục | Nội dung |
|---|---|
| Phần mã đã đọc hiểu và sửa | [ĐIỀN] |
| Lỗi do AI gây ra đã phát hiện | [ĐIỀN] |
| Phần nhóm tự viết | [ĐIỀN] |
| Kết quả thử trên Windows 10/11 sạch | [ĐIỀN] |

## 5. Cam kết

Mỗi thành viên phải giải thích được mọi dòng mã khi vấn đáp.
