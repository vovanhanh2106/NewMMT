# Kiểm thử giao diện nhanh (không cần trình duyệt)

`ui_smoke.js` mở các trang của dashboard bằng **jsdom** (DOM giả trong Node), kết nối máy chủ thật, đăng nhập bằng tài khoản phụ huynh và trẻ demo,
rồi kiểm tra: không có lỗi JavaScript, đúng vai trò (trẻ ↔ /kid), có các khối giao diện mới (link điện thoại, thêm thiết bị, xóa hồ sơ, tài khoản của con).

```bash
bash scripts/ui_smoke.sh        # cần Node 18+ (Codespaces có sẵn); tự cài jsdom vào thư mục tạm
```
Đây là kiểm thử khói, không thay thế việc bấm thử bằng mắt trên điện thoại.
