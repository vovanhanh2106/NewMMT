# Checklist nộp bài (đối chiếu mục 8 của đề)

| Sản phẩm | Đường dẫn | Tình trạng | Ai làm |
|---|---|---|---|
| Mã agent + bộ cài `.exe` (nguồn + workflow dựng) | `/agent`, `.github/workflows` | ✅ có (cần chạy `docs/huong-dan/04_KIEM_THU_WINDOWS.md` mục A–C) | — |
| Tệp `OGKSetup-win64.zip` | Actions → release `installer-latest` | ⬜ chạy workflow, chụp màn hình job xanh | nhóm |
| Máy chủ + migration (3 phiên bản) + seed (có tài khoản trẻ demo) | `/server` | ✅ | — |
| Dashboard | `/dashboard` | ✅ | — |
| Hướng dẫn cho phụ huynh / lấy link | `docs/huong-dan/01_PHU_HUYNH.md`, `02_LAY_LINK.md` | ✅ nhóm đọc thử theo từng bước trên máy thật | nhóm |
| Test (≥15 đơn vị, ≥5 tích hợp) | `/tests` | ✅ 126 test + kiểm thử giao diện | — |
| Ảnh chụp kết quả test | `docs/evidence/` | ⬜ chạy `scripts/run_tests.sh` (hoặc `.bat`) rồi chụp màn hình | nhóm |
| Báo cáo 20–30 trang | `docs/BaoCao.docx` | ⬜ theo `docs/nop-bai/BAO_CAO_DE_CUONG.md` | nhóm |
| Báo cáo kỹ thuật mạng PDF | `docs/BaoCaoKyThuatMang.pdf` | ⬜ điền [ĐIỀN] từ số đo rồi xuất PDF | người dùng Windows |
| Mô hình đe dọa | `docs/THREATMODEL.md` | ✅ | — |
| Quyền riêng tư (phụ huynh + trẻ) | `docs/PRIVACY*.md` | ✅ | — |
| Khai báo dùng AI | `docs/AI_USAGE.md` | ✅ nhóm rà lại mục 1.1 | nhóm |
| Video ≤ 10 phút | `demo/video.mp4` | ⬜ theo `demo/KICH_BAN_DEMO.md` | nhóm |
| Bảng phân công + % đóng góp | trong báo cáo | ⬜ | nhóm |
| Danh sách 50+20 tên miền kiểm thử | trong báo cáo | ✅ dữ liệu trong test `test_acceptance_*` | — |

**Trước khi nộp**: `git status` sạch; không có `server/data/`, `.venv/`, khóa/mật khẩu thật trong kho; không dùng nội dung nhạy cảm làm tên miền thử (đề bị trừ 10 điểm).
