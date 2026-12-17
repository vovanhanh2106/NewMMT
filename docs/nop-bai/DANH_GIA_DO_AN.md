# Đánh giá mức độ hoàn thiện so với đề bài "Quản lý máy tính trẻ em"

*Cập nhật bản 1.2 (tài khoản trẻ, xóa hồ sơ/thiết bị, bộ cài `.exe`, link cho điện thoại). Đối chiếu đề (file `QuanLyMayTinhTreEm.docx`) với mã nguồn bản gốc `NewMMT-main` và bản 1.1 này. Phương pháp: đọc toàn bộ mã, chạy bộ test (bản gốc 61 test đạt), viết thêm test và một kịch bản end-to-end thật (HTTPS ghim chứng chỉ + agent + WebSocket + DNS UDP) trên Linux.*

## 1. Kết luận ngắn

- **Phần mã: hoàn thiện ở mức cao.** Mọi yêu cầu **PHẢI CÓ** (F1–F5, NT1–NT6) đều đã có mã tương ứng và có test; bản gốc còn một số lỗi thật (mục 3) đã được vá ở bản 1.1.
- **Phần chưa xong là các sản phẩm bắt buộc phải do nhóm làm bằng tay**: báo cáo `BaoCao.docx` 20–30 trang, video demo, số liệu đo M1–M6 trên Windows, ảnh chụp kết quả test, tự đánh giá phần trăm đóng góp.
- **Điểm rủi ro lớn nhất**: toàn bộ phần chạy trên Windows (cài đặt, dịch vụ, Tray, khóa máy, firewall, đổi DNS) **chưa ai chạy thử** (cả bản gốc lẫn bản 1.1 – môi trường kiểm tra là Linux). Cần chạy theo `docs/huong-dan/04_KIEM_THU_WINDOWS.md` trên máy Windows của cộng sự.

## 2. Ma trận đáp ứng

| Mục đề bài | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|
| F1 Khung giờ + hạn mức/ngày, nhóm ứng dụng, cảnh báo 10/5/1 phút, ân hạn 60 s | ✅ | `common/timeeval.py`, `agent/enforcer.py`; test `TestTimeEval*`, `TestEnforcer*` |
| F1 Chống lùi đồng hồ, offline tối đa N ngày, khóa khi mất kết nối quá hạn | ✅ | `timeguard.py` (mốc đơn điệu), sự kiện `clock_changed`; test đồng hồ |
| F1 Khóa khẩn cấp < 5 s, mở khóa, cộng thêm giờ | ✅ **đã đo** | e2e: lệnh khóa → agent khóa sau **~0,7 s** (WebSocket) |
| F1 Tạm nghỉ phụ huynh (15 phút – 2 giờ) | ✅ (1.1: thêm lựa chọn 2 giờ; **sửa lỗi**: tạm nghỉ nay dừng cả lọc DNS) | test `TestParentPause`, e2e #10 |
| F2 Phân loại ≥ 200 tên miền, 6 nhóm, SafeSearch, chặn DoH, bộ lọc theo độ tuổi | ✅ | `classification.csv` (216 mục), `dnsfilter.py`; e2e #02–#05 |
| F2 Chặn/cho phép ứng dụng theo tên + SHA-256, cửa sổ giải thích lý do | ✅ (Windows chưa chạy thử) | `app_control.py`, `tray.py`, `kidpages.py` |
| F2 "Đổi DNS sang 8.8.8.8 vẫn bị chặn" | ⚠️→✅ **đã sửa** | Bản gốc: firewall chừa 8.8.8.8 nên **lọt**. 1.1: chế độ `doh` chặn mọi cổng 53/853 (IPv4+IPv6) |
| F3 Sự kiện tối thiểu, báo cáo ngày/tuần, biểu đồ, xuất CSV/in PDF, xóa dữ liệu, lưu 90 ngày | ✅ | `reports.py`, `dashboard/`; test báo cáo/retention |
| F3 Trang "Hôm nay em đã dùng gì" cho trẻ | ✅ | `kidpages.py` |
| F4 1 phụ huynh – n trẻ – m thiết bị; chính sách ký HMAC, hiệu lực ≤ 60 s | ✅ **đã đo** | e2e: chính sách có hiệu lực sau **~0,1 s** |
| F4 Nhật ký kiểm toán (ai, khi nào, IP), gỡ cài đặt cần mật khẩu phụ huynh | ✅ | `AuditLog`, `uninstall_windows.ps1` (+ `-Force` khi máy chủ không còn) |
| F5 Mật khẩu scrypt, khóa 15 phút sau 5 lần sai, rate-limit, cookie HttpOnly/Secure/SameSite, CSRF, IDOR | ✅ | `security.py`, `test_server.py` |
| F5 TOTP 2FA (điểm cộng) | ✅ (1.1: có giao diện bật; **sửa**: không thể đặt lại khóa nếu thiếu mã hiện tại) | `TestTotpFlow` |
| F5 TLS 1.2+ & ghim chứng chỉ, AES-GCM, DPAPI | ✅ + 1.1: ghim **tùy chọn** (dùng được với chứng chỉ CA thật như Codespaces) | e2e: đúng pin → ghép được; sai pin → từ chối |
| F5 Bí mật cục bộ không đọc được bởi trẻ | ⚠️→✅ **đã sửa** | Bản gốc: nhóm Users đọc được `secrets.bin` (DPAPI phạm vi máy ⇒ giải mã được khoá HMAC). 1.1: ACL chỉ SYSTEM/Admin; Tray chỉ đọc `public\` |
| F5 **3 vai trò: phụ huynh, trẻ (chỉ xem), quản trị** | ⚠️→✅ **đã bổ sung (v1.2)** | Bản 1.1 chỉ có phụ huynh/admin; 1.2 thêm tài khoản trẻ `child-view`, `/kid`, `/api/kid/*`, kiểm tra IDOR/leo thang đặc quyền |
| F4 Quản lý hồ sơ/thiết bị đầy đủ (thêm/xóa hồ sơ, thêm/gỡ thiết bị) | ⚠️→✅ **đã bổ sung (v1.2)** | Xóa hồ sơ (nhập lại mật khẩu), gỡ máy từ xa kèm cơ chế **máy tự nhả** (HTTP 410 + WebSocket `released`) |
| Cài đặt "trong 15 phút trên máy sạch" | ⚠️→✅ **đơn giản hóa (v1.2)** | Zip do máy chủ trả về + `OGKSetup.exe` có ô nhập mã ghép; không cần Python trên máy trẻ. *Bản dựng `.exe` do GitHub Actions thực hiện – chưa chạy thử trên Windows* |
| NT1–NT6 Minh bạch, ghép đôi có đồng ý, không ẩn, tắt/gỡ hợp pháp, quyền riêng tư, đường dây 111 | ✅ | `PRIVACY.md`, `PRIVACY_TRE_EM.md`, Tray luôn hiển thị |
| Migration + seed | ⚠️→✅ **đã bổ sung** | Bản gốc chỉ `create_all`. 1.1: `migrations.py`, `migrate.py`, `seed.py` chạy lặp lại được |
| ≥ 15 test đơn vị, ≥ 5 tích hợp | ✅ vượt | **183 test** (bản gốc 61) + kiểm thử giao diện jsdom |
| Mô hình đe dọa ≥ 8 dòng, có kẻ tấn công là trẻ + stalkerware | ✅ | `THREATMODEL.md` (13 dòng) |
| Báo cáo kỹ thuật mạng (M1–M6) | ⚠️ khung + phân tích có sẵn, **số liệu [ĐIỀN] do nhóm đo** | `BaoCaoKyThuatMang.md`, `tools/`, `docs/huong-dan/04_KIEM_THU_WINDOWS.md` |
| `BaoCao.docx` 20–30 trang, video ≤ 10 phút, ảnh chụp test, bảng đóng góp | ❌ **chưa có – việc của nhóm** | Khung gợi ý: `docs/nop-bai/BAO_CAO_DE_CUONG.md` |

## 3. Lỗi/thiếu thật tìm thấy ở bản gốc và cách xử lý

| # | Vấn đề (đã xác minh) | Mức | Xử lý ở 1.1 |
|---|---|---|---|
| 1 | `pip install -r requirements.txt` từ thư mục gốc **lỗi** (`-e ../common` tính theo thư mục đang đứng) | Cao (cản cài đặt) | Sửa requirements; mọi lệnh pip chạy từ thư mục gốc |
| 2 | `install_windows.ps1` cài `-e` từ thư mục người dùng (trẻ sửa được mã agent chạy bằng SYSTEM); Python cài theo người dùng làm dịch vụ không chạy; Tray đăng ký bằng `python.exe` (hiện cửa sổ console); `spawn_tray` dùng `pythonservice.exe` | Cao | Cài bản sao vào venv ProgramData, kiểm tra Python "all users", dùng `pythonw.exe` lưu ở config |
| 3 | ACL cho Users đọc cả `secrets.bin` | Cao (an ninh) | Tách thư mục `public\` |
| 4 | Firewall chừa 1.1.1.1/8.8.8.8 ⇒ đặt DNS 8.8.8.8 lọt; DoH có sẵn nhưng không dùng | Cao (tiêu chí M3) | `upstream_mode=doh` + chặn 53/853 |
| 5 | Tài liệu nói có watchdog khôi phục DNS nhưng **không có mã gọi** | Trung bình (tài liệu sai) | Hiện thực `_net_watchdog` |
| 6 | Lệnh "tạm nghỉ" vẫn chặn web | Trung bình | `Enforcer.policy_for_dns()` |
| 7 | Chính sách ký đúng nhưng sai kiểu dữ liệu làm vòng cưỡng chế lỗi mỗi giây (mất cưỡng chế) | Trung bình | Kiểm tra ở server **và** agent |
| 8 | Không dùng được với máy chủ có chứng chỉ thật (bắt buộc ghim) ⇒ không nối được Codespaces | Cao với nhóm dùng Codespaces | `--pin` tùy chọn |
| 9 | Chưa có giao diện 2FA; `totp/setup` có thể tắt 2FA đang bật | Thấp | UI + yêu cầu mã hiện tại |
| 10 | Gỡ cài đặt không hoàn tác chính sách DoH của trình duyệt; Firefox chưa được xử lý dù tài liệu nêu | Thấp | `restore_browser_doh_policies`, `policies.json` |
| 11 | README sai thứ tự mục, ghi "server chưa chạy" (thực tế test đạt), lẫn lệnh PowerShell/bash; không có hướng dẫn Codespaces | Trung bình | Viết lại toàn bộ |
| 12 | Script `.ps1` lưu UTF-8 không BOM: Windows PowerShell 5.1 đọc sai tiếng Việt, có thể vỡ chuỗi | Trung bình | Lưu UTF-8 BOM + `.gitattributes` |

## 3a. Cập nhật tài liệu và công cụ vận hành (v1.2.3)

| Hạng mục | Thay đổi |
|---|---|
| Hướng dẫn cho phụ huynh | `docs/huong-dan/01_PHU_HUYNH.md`: ngôn ngữ đời thường, từng bước từ vào web → đăng nhập → tải/cài bộ cài → thiết lập → dùng hằng ngày → gỡ máy → sự cố |
| Lấy link | `docs/huong-dan/02_LAY_LINK.md`: Codespaces mới và VS Code (Windows) vừa clone; `scripts\run_server.bat lan` in link cho điện thoại cùng Wi‑Fi |
| Quên mật khẩu | **Thiếu ở bản trước** → thêm `server/reset_password.py` (phụ huynh/trẻ, tắt 2FA, xóa phiên, ghi kiểm toán) + test; THREATMODEL T19 |
| Bố cục tài liệu | Tệp đề bài yêu cầu giữ nguyên ở `docs/`; còn lại chia `docs/huong-dan/` (đọc theo thứ tự 01–04) và `docs/nop-bai/`; thêm `docs/README.md` làm mục lục |
| README | Viết lại theo mục 8 của đề: cài đặt trong 15 phút, tài khoản demo, bảng kiểm tra nhanh, chạy test, cấu hình, bảng sản phẩm nộp, giới hạn |

## 3a-bis. Lỗi phát hiện khi thử trên Windows thật (v1.2.5)

| # | Phát hiện | Xử lý |
|---|---|---|
| 1 | Server chạy trên Windows chưa có `.exe` nên trao bản `CAI_DAT.bat`, trong khi tài liệu chỉ nói `OGKSetup.exe` (tên tệp lệch) | Tài liệu và README mô tả **cả hai dạng bộ cài** kèm bảng nhận biết; thêm `scripts\fetch_installer.bat`; `run_server.*` in rõ đang trao bản nào; ghi chú trên trang Thiết bị |
| 2 | **Chữ tiếng Việt vỡ** trong cmd (“thu m?c ngu?i dùng”) do font/bảng mã console | Mọi script console (`.bat`, `.ps1`) chuyển sang **ASCII không dấu**; test `TestScriptsAreConsoleSafe` chặn tái phát. GUI `.exe` vẫn tiếng Việt |
| 3 | Script bản **Python cài theo người dùng** (mặc định python.org) bị từ chối | Script tự **sao chép Python** sang `ProgramData\OpenGuardKids\python` (có ACL); Python Microsoft Store báo lỗi rõ; mọi lỗi in “LOI:” + hướng dẫn, `CAI_DAT.bat` báo “XONG / CHUA THANH CONG” thay vì đóng im lặng |
| 4 | Dashboard **không có bộ đếm** hiệu lực của mã ghép | Đếm ngược 10 phút (đổi màu), báo hết hạn + nút “Tạo mã mới”, tự phát hiện máy đã ghép; server trả thêm `expires_at` |

## 3a-ter. Sự cố nghiêm trọng khi thử trên Windows thật (v1.2.6)

| Phát hiện | Nguyên nhân gốc | Xử lý |
|---|---|---|
| Sau khi cài `OGKSetup.exe` trên **cùng máy với máy chủ** (tài khoản quản trị), máy “khởi động lại liên tục không vào được” | Lỗi **thiết kế của chúng tôi**: khi hết hạn mức/ngoài khung giờ (mặc định 06:00–21:00) agent gọi `WTSDisconnectSession` rồi **lặp lại mỗi 3 giây** trên mọi tài khoản, kể cả quản trị; không có lối thoát. (Mã không có lệnh khởi động lại máy; hiện tượng là phiên đăng nhập bị ngắt liên tục) | (1) **Miễn trừ tài khoản quản trị** mặc định; (2) **Chế độ thử** thật sự chỉ quan sát (không khóa/đóng ứng dụng); (3) tệp **`STOP`** để nhả khẩn cấp; (4) `docs/huong-dan/05_GO_KHAN_CAP.md` (Safe Mode); (5) hộp thoại cuối cài đặt cảnh báo dùng tài khoản thường; (6) 15 test mới `test_safety.py` |
| Bài học | Tính năng cưỡng chế phải có **lối thoát cho người vận hành** và không được áp dụng lên chính tài khoản quản trị | Ghi thành THREATMODEL T20 và mục “Giới hạn” của README |

## 3a-quater. Lỗi phát hiện khi thử trên máy chạy cả máy chủ (v1.2.7)

| Triệu chứng | Nguyên nhân (đã xác minh trong mã) | Xử lý |
|---|---|---|
| `OGKSetup.exe` **treo ở 8/8** dù dashboard thấy máy đã kết nối | Bộ cài tự chạy các lệnh DNS/tường lửa trong tiến trình giao diện; luật firewall liệt kê **136 dải CIDR × 4 luật** (PowerShell chạy hàng phút), kết quả lệnh **không được kiểm tra** | Việc bật lọc web **chuyển sang dịch vụ** (nền, từng bước có kiểm tra, tự thử lại); bộ cài chỉ **theo dõi tiến độ có thời hạn** và không bao giờ ném lỗi/treo; luật firewall dùng **dải ngắn** (4 mục thay vì 136); lệnh PowerShell dùng `$ErrorActionPreference='Stop'` và kiểm số luật |
| **Chặn facebook.com/vietjack.com không có tác dụng** | Lọc web chỉ hoạt động khi DNS của máy trỏ vào proxy; bước đó nằm sau chỗ treo. Ngoài ra luồng DNS proxy **chết im lặng** nếu không bind được cổng 53 (bị chương trình khác chiếm) | DNS proxy **báo lỗi bind rõ ràng và tự thử lại**; không bao giờ đổi DNS máy khi proxy chưa trả lời; thêm nút **Kiểm tra bộ lọc web** / `diag` chỉ ra từng tầng |
| Điện thoại không mở được `http://<IP>:8000` | Tường lửa Windows chặn cổng 8000 vào (mạng nhà hay bị gán nhãn Public nên hộp thoại “Allow” không đủ); hoặc cùng Wi‑Fi/AP isolation/IP card ảo | `scripts\mo_cong_8000.bat` / `dong_cong_8000.bat`; `run_server.bat lan` kiểm tra luật và nhắc; bảng xử lý 6 bước trong `02_LAY_LINK.md` |

## 3a-quinquies. Kết quả thử thật của nhóm với v1.2.8 (lọc web vẫn không chặn)

| Quan sát (ảnh “Kiểm tra bộ lọc web”) | Nguyên nhân | Xử lý (v1.2.9) |
|---|---|---|
| DNS proxy chạy nhưng `example.com -> SERVFAIL`; dịch vụ **không đổi DNS** nên facebook.com/vietjack.com vẫn vào được | Upstream mặc định là **DoH tới 1.1.1.1**, chưa từng được kiểm thử với Internet thật (môi trường phát triển không có mạng) và **không có đường lùi**; trên mạng của nhóm nó thất bại. Cơ chế an toàn (không đổi DNS khi proxy không phân giải được) đã hoạt động đúng nên không mất mạng | Chế độ **`auto`**: DoH → DNS gốc của máy (đọc trước khi đổi) → DNS công cộng, có ngắt mạch 60 s; tường lửa chọn mức **chặt/vừa** theo đường đang chạy và tự nới/nâng; chẩn đoán hiện **lý do** DoH hỏng; sửa tạm cho bản cũ bằng 5 dòng PowerShell |
| Chẩn đoán gắn nhãn “LỖI” cho chế độ chỉ quan sát và đánh dấu OK cho `SERVFAIL` | Nhãn/logic hiển thị chưa chính xác | Viết lại: chế độ hiển thị trung tính; truy vấn thử chỉ OK khi thật sự phân giải được |
| Điện thoại gõ `http://127.0.0.1:8000` | Nhầm địa chỉ: `127.0.0.1` là chính thiết bị | Hướng dẫn bổ sung (hàng 0 bảng xử lý link) + **link HTTPS công khai qua Cloudflare** (`run_server.* tunnel`) |
| Hỏi “chạy `ipconfig /flushdns` ở đâu” | Thiếu hướng dẫn cho người không chuyên | Mục riêng trong `06_THU_LOC_WEB_AN_TOAN.md` |

## 3a-sexies. Sự cố mất Internet khi thử v1.2.9 (v1.3.0)

| Triệu chứng (nhóm báo) | Nguyên nhân | Xử lý |
|---|---|---|
| Sau khi bật lọc web **không vào được web nào** (Windows báo “tường lửa”); phải kết thúc tiến trình và xóa tay | (1) DoH hỏng vì `unable to get local issuer certificate` (thiếu chứng chỉ gốc); (2) UDP upstream hỏi **tuần tự**, mỗi DNS 2 s ⇒ mọi tra cứu quá hạn; (3) **không có cầu dao**: DNS máy đã trỏ vào proxy hỏng thì mất mạng; (4) tường lửa chặn DNS chưa kiểm chứng. **Đây là lỗi thiết kế của chúng tôi, không phải thao tác của nhóm** | certifi đóng gói; hỏi UDP **song song**; **cầu dao tự động** trả DNS về như cũ; tường lửa thành **tùy chọn nâng cao mặc định TẮT**; sau khi đổi DNS có xả cache + kiểm ra Internet; test `test_netguard.py` (20), `TestHedgedUdp` |
| **Không gỡ được** khi đóng máy chủ; không có trong gỡ cài đặt của Windows | Gỡ bắt buộc xác thực với máy chủ; chưa đăng ký mục Uninstall | Đăng ký mục **Uninstall** trong Windows; khi máy chủ không phản hồi đề nghị **gỡ bằng quyền quản trị Windows**; `GO_SACH_MAY.bat`; `OGKSetup.exe cleanup` |
| Cửa sổ cmd đen “OGK tunnel” | `start /min` cho cloudflared | Chạy ẩn và tự tắt khi đóng máy chủ |
| Dashboard thiếu chỗ xem/chỉnh **danh sách theo nhóm** | Chỉ có chế độ cho/chặn theo nhóm, không thấy thành viên | Thẻ **Danh sách trang theo nhóm** (xem, tìm, chuyển nhóm, thêm trang; lưu `category_overrides`, kiểm tra hợp lệ ở server và agent) + `GET /api/classification` |
| (phát hiện thêm) | Trang Thiết bị tự làm mới 2,5 s sau khi ghép xong dù đã chuyển trang | Chỉ làm mới khi còn ở trang Thiết bị |

Bài học: **một bộ lọc không bao giờ được làm mất kết nối của người dùng**; phải có cầu dao và đường gỡ không phụ thuộc máy chủ.

## 3b. Lựa chọn thiết kế cho đợt nâng cấp 1.2 (đối chiếu với đề)

| Yêu cầu của nhóm | Cách làm | Vì sao phù hợp với đề |
|---|---|---|
| Một link dashboard mở bằng điện thoại | `run_server.sh` in link (Codespaces `https://<tên>-8000.app.github.dev`), thử tự đặt cổng Public; dashboard có khung "Mở trên điện thoại" + nút sao chép; giao diện vốn đã responsive | Đề yêu cầu dashboard dùng được trên điện thoại; HTTPS do Codespaces đảm bảo (F5: TLS, cookie Secure) |
| Tài khoản cho trẻ, nhận diện vai trò khi đăng nhập | Cùng trang đăng nhập: có `@` = phụ huynh, không có = tên đăng nhập của trẻ; `/api/me` trả `role`; giao diện tự chuyển `/kid` ↔ `/` | Đề yêu cầu 3 vai trò (parent, child-view, admin) và NT5 "trẻ xem được đúng dữ liệu phụ huynh xem" |
| Tài khoản trẻ để test | `seed.py` tạo `be.an / BeAn2026Demo` | Đề yêu cầu README có tài khoản demo |
| Xóa/thêm hồ sơ, thêm/gỡ thiết bị | Nút trên trang chủ và trang Thiết bị; xóa cần nhập lại mật khẩu; xóa hồ sơ xóa mọi dữ liệu (NT5, Nghị định 13) | Đề: quyền xóa dữ liệu; gỡ cài đặt phải hợp pháp, không để máy kẹt luật |
| Server trả zip, giải nén, bấm `.exe`, nhập mã | `GET /api/installer/download` nhét `ogk-server.json` (địa chỉ + ghim) cạnh `OGKSetup.exe`; cửa sổ nhập mã + tích đồng ý | Ghép đôi bằng mã một lần vẫn là bước ghi nhận sự đồng ý (NT2); không ẩn mình (NT1) |
| Biểu tượng cho trẻ bấm xem | Giữ **biểu tượng khay hệ thống** (luôn hiện – NT1) + thêm **lối tắt Desktop/Start Menu** "Hôm nay em đã dùng gì"; hướng dẫn ghim lên thanh tác vụ | Windows không cho chương trình tự ghim lên thanh tác vụ; khay hệ thống là nơi chuẩn cho chương trình nền và là yêu cầu NT1 của đề |
| Cài/chạy tự động | Dịch vụ Windows tự khởi động + tự dựng lại khi bị tắt; bộ cài chờ DNS proxy sẵn sàng mới đổi DNS | Đề: bền vững, không làm trẻ mất mạng |

Quyết định cố ý **không** làm: chế độ ẩn/không biểu tượng; ký số giả; tự cập nhật agent (phải cài lại bằng bộ cài mới); `--uac-admin` trong `.exe` (sẽ làm Tray của tài khoản thường bị hỏi UAC mỗi lần đăng nhập).

## 4. Những giới hạn còn lại (hãy nêu trung thực trong báo cáo)

- Truy cập thẳng bằng địa chỉ IP, VPN/Tor, trẻ có quyền Administrator, khởi động từ USB: **không chặn được** (đã nêu trong M3/THREATMODEL).
- Windows Firewall dùng khoảng địa chỉ dạng CIDR cho luật chặn: cú pháp chưa kiểm chứng trên Windows thật (xem `docs/huong-dan/04_KIEM_THU_WINDOWS.md`, mục W5).
- Chế độ `udp` chừa máy chủ upstream; chỉ nên dùng để thử.
- `OGKSetup.exe` (PyInstaller + pywin32 + tkinter) **chưa từng được dựng/chạy trên Windows** khi viết; rủi ro cụ thể: dịch vụ chạy từ file đóng gói (`servicemanager` trong exe), cú pháp `sc.exe create`, SmartScreen/diệt virus cảnh báo vì chưa ký số. Workflow `build-installer` + `docs/huong-dan/04_KIEM_THU_WINDOWS.md` mục A–B là cách kiểm chứng.
- Mật khẩu trẻ chỉ cần ≥ 8 ký tự (khác phụ huynh ≥ 10) và không có 2FA – bù bằng quyền chỉ-xem, khóa 15 phút sau 5 lần sai.
- Hiệu năng (M4) phải đo trên Windows; số trong e2e chỉ là phép thử trên Linux.
