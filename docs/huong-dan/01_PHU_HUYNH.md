# Hướng dẫn dành cho phụ huynh

*Không cần biết lập trình. Chỉ cần dùng được điện thoại hoặc máy tính và đọc theo từng bước.*

## Phần mềm này làm gì?

**OpenGuard Kids** giúp bố mẹ và con **cùng thống nhất** về việc dùng máy tính Windows:

- Đặt **giờ được dùng máy** và **số phút tối đa mỗi ngày**.
- **Chặn các loại trang web** không phù hợp với tuổi của con (mạng xã hội, trò chơi… do bố mẹ chọn).
- Cho bố mẹ xem **báo cáo**: con dùng máy bao lâu, hay vào trang nào.
- Cho con **xin thêm giờ** hoặc **báo trang bị chặn nhầm**, để bố mẹ duyệt.

Phần mềm **không** đọc tin nhắn, **không** chụp màn hình, **không** ghi lại phím con gõ và **không ẩn mình**: con luôn thấy biểu tượng của chương trình trên máy và xem được chương trình ghi nhận gì.

> **Trước khi cài, hãy nói chuyện với con.** Giải thích vì sao bố mẹ dùng phần mềm này, con xem được những gì, và luật sẽ nới dần khi con lớn. Cài đặt có bước tích “tôi đã báo cho con và đồng ý” – đó là cam kết của bố mẹ.

---

## Bạn cần chuẩn bị

Người dựng hệ thống (bạn, hoặc người hỗ trợ kỹ thuật) sẽ đưa cho bạn **ba thứ**:

1. **Đường link** của trang quản lý, ví dụ `https://abc-8000.app.github.dev`
2. **Email và mật khẩu** của phụ huynh
3. (Nếu muốn) **tên đăng nhập và mật khẩu của con**, để con tự xem trên điện thoại

Máy tính của con cần: **Windows 10 hoặc 11**, có Internet, và tài khoản Windows của con là **tài khoản thường** (không phải quản trị viên). Bạn cần biết mật khẩu **quản trị** của máy để cài.

---

## Bước 1. Mở trang quản lý

1. Mở trình duyệt (Chrome, Safari, Edge…) trên điện thoại hoặc máy tính.
2. Gõ hoặc dán **đường link** vào thanh địa chỉ.
3. Bạn sẽ thấy trang **Đăng nhập** của OpenGuard Kids.

*Mẹo trên điện thoại:* mở link xong, chọn menu của trình duyệt → **Thêm vào màn hình chính** để lần sau bấm một cái là vào.

Nếu trình duyệt đòi **đăng nhập GitHub** hoặc báo lỗi: link chưa được mở công khai hoặc máy chủ đang tắt – xem mục *Gặp sự cố* ở cuối.

## Bước 2. Đăng nhập

1. Ô **Email hoặc tên đăng nhập**: gõ email của bạn.
2. Ô **Mật khẩu**: gõ mật khẩu.
3. Bấm **Đăng nhập**.

Đăng nhập đúng, góc trên màn hình hiện nhãn **Phụ huynh** và tên của bạn. Nếu bạn đã bật *xác thực 2 lớp*, nhập thêm mã 6 số từ ứng dụng Authenticator.

> Nhập sai mật khẩu 5 lần, tài khoản bị khóa **15 phút** để bảo vệ bạn. Quên mật khẩu: nhờ người quản trị kỹ thuật đặt lại (hiện chưa có nút “Quên mật khẩu”).

## Bước 3. Tạo hồ sơ cho con

1. Ở trang chủ, khung **Thêm hồ sơ cho con**: gõ **tên** con và chọn **độ tuổi** (6–11, 12–14 hoặc 15–17).
2. Bấm **Thêm hồ sơ**.

Hệ thống tự đặt sẵn một bộ luật **phù hợp với độ tuổi**. Bạn chỉnh lại sau cũng được.

## Bước 4. Tải bộ cài đặt

1. Bấm vào hồ sơ của con → **Thiết bị**.
2. Ở khung **Thêm thiết bị**, bước 1: bấm **⬇ Tải bộ cài (.zip)**. Một tệp `OpenGuardKids-Setup.zip` được tải về.
3. Bước 2: bấm **Tạo mã** → hiện một **mã gồm 8 ký tự** (ví dụ `K7M3XQ9P`). Mã chỉ dùng **một lần** và hết hạn sau **10 phút**.

*Nên mở trang quản lý ngay trên máy của con để tải trực tiếp.* Nếu tải ở điện thoại, hãy chuyển tệp sang máy của con bằng USB, Zalo, Google Drive…

## Bước 5. Cài đặt trên máy của con

Làm **trên máy Windows của con**:

1. Tìm tệp `OpenGuardKids-Setup.zip` → **chuột phải** → **Extract All…** (Giải nén tất cả) → **Extract**.
   *Quan trọng: phải giải nén ra, không bấm chạy từ bên trong tệp zip.*
2. Mở thư mục vừa giải nén (tên `OGKSetup`), **bấm đúp** vào **`OGKSetup`** (biểu tượng khiên xanh).
3. Nếu Windows hiện **“Windows protected your PC”** (màu xanh): bấm **More info** → **Run anyway**. (Chương trình chưa có chữ ký số nên Windows cảnh báo, đây là bình thường với bản thử nghiệm.)
4. Windows hỏi **“Do you want to allow this app to make changes?”**: bấm **Yes** và nhập mật khẩu quản trị nếu được hỏi.
5. Trong cửa sổ **“Cài OpenGuard Kids lên máy này”**:
   - Gõ **mã 8 ký tự** ở bước 4.
   - Tích ô **“Tôi là phụ huynh/người giám hộ, đã báo cho con biết và đồng ý”**.
   - Bấm **Cài đặt**.
6. Đợi thanh tiến trình chạy khoảng **1–2 phút**. Khi hiện **“Cài đặt xong”**, bấm **OK**.

**Chỉ muốn thử trước?** Tích thêm ô **“Chế độ thử”**: chương trình cài nhưng **chưa chặn web** (chưa đổi cài đặt mạng). Khi hài lòng, cài lại không tích ô này.

**Kiểm tra đã cài thành công:**
- Khoảng 1 phút sau, ở góc phải thanh tác vụ (gần đồng hồ) có **biểu tượng OGK**. Nếu không thấy, bấm mũi tên ^ để mở thêm biểu tượng ẩn.
- Trên màn hình có lối tắt **“Hôm nay em đã dùng gì”**.
- Trên trang quản lý, mục **Thiết bị** hiện tên máy của con với chấm **xanh** (đang trực tuyến).

## Bước 6. Thiết lập luật cho con

Mở hồ sơ của con. Thanh menu có các mục sau:

| Mục | Dùng để |
|---|---|
| **Tổng quan** | Xem nhanh hôm nay con đã dùng bao lâu, máy đang bật hay khóa |
| **Ứng dụng & Khung giờ** | Đặt **số phút mỗi ngày** (ngày thường / cuối tuần), **giờ được dùng máy**, giới hạn riêng cho trò chơi… |
| **Lọc web** | Chọn **loại trang** cho vào hay chặn; thêm trang cụ thể |
| **Báo cáo** | Xem con dùng gì; **Xuất CSV** hoặc **In / lưu PDF** |
| **Yêu cầu từ con** | Duyệt hoặc từ chối khi con xin thêm giờ / báo chặn nhầm |
| **Điều khiển từ xa** | Khóa ngay, mở khóa, cộng giờ, cho nghỉ |
| **Thiết bị** | Thêm / gỡ máy, xóa dữ liệu, xóa hồ sơ |
| **Nhật ký** | Ai đã đổi luật, lúc nào |
| **Hồ sơ & Quy tắc theo độ tuổi** | Áp dụng bộ luật mẫu theo tuổi, tạo tài khoản cho con, bật xác thực 2 lớp |

**Gợi ý thiết lập đơn giản (làm theo thứ tự):**

1. **Hồ sơ & Quy tắc theo độ tuổi** → chọn đúng độ tuổi (ví dụ 6–11 tuổi = mức “Chặt chẽ”) → bấm **Áp dụng mức …**. Xong là có luật hợp lý ngay.
2. **Ứng dụng & Khung giờ**:
   - *Hạn mức mỗi ngày*: nhập số phút cho ngày thường và cuối tuần (ví dụ 90 và 150).
   - *Thời khóa biểu*: bấm hoặc kéo các ô để chọn giờ **được** dùng máy (mỗi ô 30 phút). Nút **Giờ học 6:00–21:00** chọn nhanh cả khung ban ngày.
   - *Ngân sách theo nhóm*: ví dụ trò chơi tối đa 45 phút/ngày.
3. **Lọc web**: mỗi nhóm (học tập, giải trí, mạng xã hội, trò chơi…) chọn **cho phép**, **chặn** hoặc **giới hạn thời gian**. Ô **Thử một tên miền** giúp kiểm tra một trang cụ thể sẽ bị chặn hay không.

Luật có hiệu lực trên máy con trong **vòng 1 phút**.

Khi sắp hết giờ, máy của con báo trước (còn 10, 5, 1 phút) và cho khoảng **60 giây** để lưu bài trước khi khóa.

## Bước 7. Dùng hằng ngày

- **Xem báo cáo:** mục **Báo cáo** → chọn khoảng ngày.
- **Duyệt yêu cầu của con:** mục **Yêu cầu từ con** → **Duyệt** hoặc **Từ chối**, có thể ghi lời nhắn cho con. Đây là cuộc trao đổi, không phải mệnh lệnh.
- **Điều khiển từ xa** (con luôn thấy thông báo, không có điều khiển lén):
  - **Khóa ngay** – khóa máy trong vài giây (ví dụ đến giờ ăn cơm).
  - **Mở khóa** – cho dùng tiếp.
  - **Cộng thêm giờ hôm nay** – thêm 15 phút hoặc nhiều hơn cho riêng hôm nay.
  - **Tạm nghỉ kiểm soát** – tạm dừng mọi luật 15 phút đến 2 giờ (ngày lễ, làm bài cần nhiều trang web).
- **Con bị chặn nhầm trang học?** Vào **Lọc web → Luật tên miền riêng**, gõ tên trang (ví dụ `vietjack.com`) và chọn **Cho phép**.

## Tạo tài khoản để con tự xem

Con có thể xem phần của mình bằng **điện thoại hoặc máy khác**, không cần máy của bố mẹ:

1. Hồ sơ của con → **Hồ sơ & Quy tắc theo độ tuổi** → khung **Tài khoản đăng nhập của con**.
2. Đặt **tên đăng nhập** (chữ thường, số, dấu chấm; ví dụ `be.an`) và **mật khẩu** (ít nhất 8 ký tự, có cả chữ và số) → **Tạo tài khoản cho con**.
3. Con mở **cùng đường link**, gõ tên đăng nhập và mật khẩu → tự vào trang **“Chào <tên con>!”**. Con chỉ **xem** được (giờ còn lại, luật, ai đã đổi luật) và **gửi yêu cầu** cho bố mẹ. Con **không sửa được** luật.

Ngay trên máy của con, con cũng bấm **biểu tượng OGK** ở góc phải thanh tác vụ (hoặc lối tắt “Hôm nay em đã dùng gì”) để xem cùng nội dung. Muốn **ghim lên thanh tác vụ**: chuột phải vào lối tắt → **Pin to taskbar**.

## Gỡ máy, xóa dữ liệu, xóa hồ sơ

| Muốn | Làm |
|---|---|
| **Gỡ một máy** (con không còn dùng máy đó) | Hồ sơ → **Thiết bị** → **Gỡ máy này**. Máy của con tự trả về bình thường trong vài giây nếu đang bật và có mạng; nếu đang tắt thì làm ngay khi mở máy. |
| **Xóa dữ liệu sử dụng** của con (giữ hồ sơ, luật) | **Thiết bị** → **Xóa toàn bộ dữ liệu của con tôi** |
| **Xóa hẳn hồ sơ** của con | **Thiết bị** → **Xóa hồ sơ này** → xác nhận → nhập lại mật khẩu. Xóa vĩnh viễn, không khôi phục được. Các máy của hồ sơ đó tự được gỡ. |
| **Gỡ ngay tại máy của con** | Bấm đúp `OGKSetup` → nhập **email và mật khẩu phụ huynh** → **Gỡ cài đặt** |

Dữ liệu sử dụng tự xóa sau **90 ngày**.

## An toàn cho tài khoản của bạn

- **Đừng chia sẻ** đường link kèm mật khẩu cho người lạ. Con có tài khoản riêng, không cần dùng mật khẩu của bố mẹ.
- Bật **xác thực 2 lớp** (Hồ sơ & Quy tắc theo độ tuổi → **Bảo mật tài khoản**): cần cài ứng dụng Google Authenticator hoặc Microsoft Authenticator trên điện thoại.
- Đăng xuất khi dùng máy chung.

---

## Gặp sự cố?

| Tình huống | Cách xử lý |
|---|---|
| **Link không mở được / đòi đăng nhập GitHub** | Máy chủ đang tắt hoặc chưa mở công khai. Nhờ người quản trị kỹ thuật bật lại và gửi link mới. |
| **Quên mật khẩu** | Nhờ người quản trị kỹ thuật chạy lệnh đặt lại mật khẩu (có trong tài liệu kỹ thuật). |
| **Mã ghép báo sai / hết hạn** | Mã chỉ sống 10 phút và dùng một lần. Vào **Thiết bị** → **Tạo mã** để lấy mã mới. |
| **Bộ cài báo “Không kết nối được tới máy chủ”** | Link máy chủ đã đổi (ví dụ máy chủ được bật lại). **Tải lại bộ cài** từ trang quản lý, vì địa chỉ nằm sẵn trong tệp. |
| **Cài xong nhưng không thấy biểu tượng OGK** | Đợi 1–2 phút; bấm mũi tên ^ ở góc phải thanh tác vụ; hoặc đăng xuất rồi đăng nhập lại Windows. |
| **Tên máy hiện chấm xám trên trang quản lý** | Máy đang tắt hoặc mất mạng. Máy vẫn tuân theo luật đã lưu và sẽ cập nhật khi có mạng. |
| **Con bị chặn nhầm trang học** | Xem mục *Dùng hằng ngày* (Luật tên miền riêng) hoặc duyệt yêu cầu của con. |
| **Mất mạng trên máy con sau khi cài** | Gỡ máy trên trang quản lý, hoặc gỡ cài đặt ngay tại máy (mục trên). Cần hỗ trợ: gửi cho người quản trị tệp `C:\ProgramData\OpenGuardKids\agent.log`. |

**Cần nói chuyện với ai đó về việc con dùng mạng?** Tổng đài quốc gia bảo vệ trẻ em: **111** (miễn phí, 24/7).
