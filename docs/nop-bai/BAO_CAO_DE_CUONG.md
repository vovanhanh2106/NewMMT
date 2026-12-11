# Đề cương gợi ý cho `BaoCao.docx` (20–30 trang)

Báo cáo là sản phẩm của nhóm; đây chỉ là khung và chỗ lấy tư liệu từ kho mã. Phần "tự đánh giá/đóng góp %" phải do từng thành viên tự viết.

| Chương | Nội dung | Lấy từ đâu | Trang |
|---|---|---|---|
| 1. Mở đầu | Bài toán, phạm vi, nguyên tắc minh bạch – tôn trọng trẻ | Đề bài; `PRIVACY.md` | 2 |
| 2. Phân tích yêu cầu | Bảng F1–F5, NT1–NT6, giả định | `docs/nop-bai/DANH_GIA_DO_AN.md` mục 2 | 3 |
| 3. Kiến trúc | Sơ đồ agent–server–dashboard; luồng chính sách ký HMAC; WebSocket + nhịp tim | `README.md` mục "Kiến trúc"; vẽ lại sơ đồ | 4 |
| 4. Thiết kế & hiện thực | Bộ lập lịch/hạn mức, chống chỉnh đồng hồ, DNS proxy, phân loại, kiểm soát ứng dụng | `common/`, `agent/` | 6 |
| 5. Bảo mật | STRIDE, kẻ tấn công là trẻ, stalkerware, ACL/`public\`, ghim chứng chỉ | `THREATMODEL.md` | 4 |
| 6. Kỹ thuật mạng | M1–M6 có số liệu đo | `BaoCaoKyThuatMang.md` | 4 |
| 7. Kiểm thử | 112 test, e2e, ảnh chụp, bảng 50+20 tên miền, kết quả `docs/huong-dan/04_KIEM_THU_WINDOWS.md` | `tests/`, `docs/evidence/` | 3 |
| 8. Pháp lý – đạo đức | Nghị định 13/2023/NĐ-CP, minh bạch với trẻ, giới hạn | `PRIVACY*.md` | 2 |
| 9. Hạn chế & hướng phát triển | Mục 4 của `docs/nop-bai/DANH_GIA_DO_AN.md` | | 1 |
| 10. Phân công & % đóng góp, khai báo AI | Tự viết; `AI_USAGE.md` | | 1 |

**Ghi chú cho chương 7 (Kiểm thử):** Máy chủ dùng FastAPI (xây trên thư viện Starlette); bộ kiểm thử dùng `TestClient` của Starlette để gọi API không cần mở cổng mạng. Cảnh báo `StarletteDeprecationWarning` khi chạy test đến từ thư viện này, không phải từ mã của nhóm, nên đã được ẩn trong `pytest.ini`.
