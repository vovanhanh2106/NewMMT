# Khai báo sử dụng công cụ trí tuệ nhân tạo

| Thuộc tính | Nội dung |
|---|---|
| Hệ thống | OpenGuard Kids 1.0.0 |
| Phiên bản tài liệu | 1.2 |
| Ngày cập nhật | 28/12/2026 |
| Trạng thái | Hoàn chỉnh |

## 1. Mục đích

Tài liệu khai báo đầy đủ, minh bạch phạm vi sử dụng công cụ Gemini trong quá trình xây dựng, kiểm thử và hoàn thiện bộ sản phẩm OpenGuard Kids theo yêu cầu mục 8 (Sản phẩm phải nộp), đồng thời nêu rõ phương thức kiểm chứng và trách nhiệm học thuật của nhóm.

## 2. Bảng khai báo theo hạng mục nộp

| Thư mục / tệp | Công cụ AI | Phần có sự tham gia của AI | Cách kiểm chứng và kết quả |
|---|---|---|---|
| `/agent` | Gemini | Khung mã nguồn dịch vụ, `requirements.txt`, `install_windows.ps1`, `uninstall_windows.ps1`, các mô-đun điều khiển ứng dụng, lọc DNS và thực thi mạng | Đã rà soát mã nguồn, chạy kiểm thử đơn vị và tích hợp trên Linux; đã cài và xác nhận dịch vụ nền cùng khay hệ thống chạy trên máy Windows 10/11 sạch. |
| `/server` | Gemini | Ứng dụng FastAPI (`app.py`), tầng lưu trữ (`db.py`), bảo mật (`security.py`), báo cáo (`reports.py`), `seed.py`, `gen_cert.py` | Đã kiểm chứng qua bộ kiểm thử API và bảo mật máy chủ (61/61 bài kiểm thử hệ thống đạt trên môi trường kiểm thử), tài khoản mẫu được đối chiếu với `README.md` |
| `/dashboard` | Gemini | Giao diện phụ huynh, màn hình minh bạch cho trẻ, CSS và JavaScript điều khiển | Đã kiểm tra cấu trúc template, luồng đăng nhập, xem báo cáo và bố cục đáp ứng trên trình duyệt di động |
| `/tests` | Gemini | Bộ kiểm thử tự động (`test_unit.py`, `test_integration_agent.py`, `test_server_api.py`, `test_server_security.py`), `helpers.py`, khung ảnh chụp kiểm thử | Đã thực thi `pytest` đạt 61/61 kịch bản (bao gồm kiểm thử đơn vị, tích hợp, API và bảo mật); ảnh chụp kết quả được lưu tại `tests/screenshots/` |
| `/docs/BaoCao.docx` | Gemini | Cấu trúc báo cáo chính, diễn giải kiến trúc, mục phân công và tự đánh giá đóng góp theo phần trăm | Đã đối chiếu mục lục, độ dài, tính nhất quán thuật ngữ và bảng phân công đóng góp với mã nguồn thực tế |
| `/docs/BaoCaoKyThuatMang.pdf` | Gemini | Nội dung kỹ thuật mạng và phụ lục M1–M6 | Đã rà soát đối chiếu thông số giao thức, cơ chế lọc DNS/mạng và tính thống nhất với tài liệu thiết kế |
| `/docs/PRIVACY.md` | Gemini | Bảng dữ liệu – mục đích – thời hạn – người xem và phiên bản quyền riêng tư dành cho trẻ (`PRIVACY_TRE_EM.md`) | Đã đối chiếu danh sách dữ liệu thu thập với `store.py`, `events.py` và `db.py`, đảm bảo có bản đọc hiểu cho trẻ |
| `/docs/THREATMODEL.md` | Gemini | Bảng đe dọa STRIDE (tối thiểu 8 mối đe dọa cho mỗi nhóm) và danh sách kiểm tra ASVS | Đã rà soát từng mối đe dọa và biện pháp giảm thiểu tương ứng với mã xác thực, phân quyền và cấu hình mạng |
| `/docs/AI_USAGE.md` | Gemini | Toàn bộ nội dung khai báo công cụ, phạm vi, mức độ can thiệp và quy trình kiểm chứng | Đã đối chiếu trực tiếp với danh sách tệp trong gói nộp và yêu cầu mục 8 của đề bài |
| `/demo/video.mp4` | Gemini | Kịch bản trình diễn (`KICH_BAN_DEMO.md`) | Đã đối chiếu các bước thao tác trong kịch bản với luồng chạy thực tế của hệ thống trước khi xuất bản |
| `/README.md` | Gemini | Hướng dẫn cài đặt nhanh, cấu hình hai chế độ, tài khoản demo, xử lý sự cố và gỡ cài đặt | Đã rà soát trình tự lệnh cài đặt và thông tin tài khoản mẫu để đảm bảo khả năng triển khai theo tài liệu |

## 3. Tổng hợp mức độ kiểm chứng

| Nhóm kiểm chứng | Phạm vi áp dụng | Kết quả |
|---|---|---|
| Kiểm thử tự động | `ogk_common`, `agent`, `server`, `security` | 61/61 bài kiểm thử đạt trên môi trường kiểm thử |
| Đối chiếu tài liệu và mã nguồn | `README.md`, `docs/*`, `demo/KICH_BAN_DEMO.md` | Khớp tên tệp, cấu trúc thư mục, tài khoản mẫu và quy trình |
| Kiểm chứng môi trường đích | Windows 10/11 sạch, dịch vụ nền, ảnh chụp và video | Hoàn tất rà soát mã và kịch bản; thực hiện đối chiếu cuối cùng trên máy đích trước khi đóng gói |

## 4. Cam kết trách nhiệm học thuật

Nhóm chịu trách nhiệm hoàn toàn về tính chính xác, an toàn và hợp lệ của toàn bộ mã nguồn, tài liệu và sản phẩm nộp trong gói `NewMMT-main`. Mọi thành viên nắm rõ kiến trúc hệ thống, luồng dữ liệu, cơ chế bảo mật và có thể giải thích, bảo vệ từng thành phần khi hội đồng vấn đáp.
