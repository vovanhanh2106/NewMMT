# Kịch bản video demo 5–7 phút (có thuyết minh tiếng Việt)

1. (0:00) **Điện thoại** mở link dashboard (từ `run_server.sh`), đăng nhập phụ huynh → tạo hồ sơ "Bé An" → *Thiết bị → Thêm thiết bị*: tải bộ cài `.zip`, tạo mã ghép 8 ký tự. **Trên máy Windows sạch**: giải nén, bấm đúp `OGKSetup.exe`, nhập mã, tích đồng ý → tự cài; biểu tượng OGK + thông báo khởi động + lối tắt "Hôm nay em đã dùng gì" (NT1, NT2).
1b. Vai trò: trên dashboard tạo tài khoản cho con (`be.an`); đăng nhập bằng tài khoản đó trên một trình duyệt khác → tự chuyển sang **trang của em** (chỉ xem; thử gọi chức năng phụ huynh bị từ chối). Bấm biểu tượng OGK trên máy trẻ để xem cùng nội dung.
2. **D1 – Thời gian:** đặt quota 3 phút → cảnh báo 10/5/1 phút, ân hạn 60 s, máy khóa đúng hạn. Lịch tuần: đặt ô hiện tại là "khóa" → máy khóa trong 5 s.
3. Đổi tên `notepad.exe` thành `game.exe`, luật chặn theo SHA-256 → tiến trình bị đóng + cửa sổ giải thích lý do và người đặt luật (NT4).
4. **DNS:** mở `facebook.com` (NXDOMAIN + lý do), `vietjack.com` (mở được); `nslookup www.google.com` thấy forcesafesearch; Wireshark minh họa (M1).
5. Đổi DNS sang 8.8.8.8 (cài ở chế độ `-DnsMode doh` để firewall chặn cổng 53) / bật DoH trong Chrome → nêu kết quả và cách xử lý (M3).
6. Lùi đồng hồ 3 giờ → quota không tăng, sự kiện `clock_changed` hiện trên dashboard.
7. Tray: "Xin thêm giờ", "Em nghĩ trang này bị chặn nhầm" → phụ huynh duyệt trên điện thoại → hiệu lực ≤ 60 s; lệnh khóa ngay < 5 s.
8. Màn hình trẻ: "Ứng dụng này ghi nhận gì về em", "Hôm nay em đã dùng gì", "Ai đã đổi luật". Nút "Xóa toàn bộ dữ liệu của con tôi".
9. Ngắt mạng/tắt server → agent vẫn đếm giờ; bật lại → đồng bộ không trùng sự kiện.
10. **Gỡ máy từ xa**: dashboard → *Gỡ máy này* → máy trẻ hiện thông báo, DNS/tường lửa trở lại bình thường, biểu tượng khay biến mất trong vài giây. *Xóa hồ sơ* (nhập lại mật khẩu) → tài khoản của con không đăng nhập được nữa.

> **Lưu ý khi quay video:** các cảnh khóa máy/hạn mức/chặn ứng dụng phải quay trên **tài khoản Windows thường**. Tài khoản quản trị được miễn (tránh tự khóa mình). Chuẩn bị sẵn Safe Mode (`docs/huong-dan/05_GO_KHAN_CAP.md`) khi quay trên máy thật.
