# Báo cáo kỹ thuật hệ thống và mạng (Phụ lục M1–M6)

| Thuộc tính | Nội dung |
|---|---|
| Hệ thống | OpenGuard Kids 1.0.0 |
| Loại tài liệu | Báo cáo thiết kế và đánh giá kỹ thuật |
| Phiên bản tài liệu | 1.1 |
| Ngày cập nhật | 24/12/2026 |
| Trạng thái | Phần thiết kế đã đối chiếu mã nguồn; kết quả đo trên Windows chưa hoàn thành |

> **Quy ước:** ô **[ĐIỀN]** dành cho kết quả đo/thử thực tế trên máy Windows. Không điền số liệu chưa đo. Khi hoàn tất, xuất tài liệu thành `BaoCaoKyThuatMang.pdf`.

## Mục lục

- [1. Giới thiệu](#1-giới-thiệu)
- [2. Kiến trúc hệ thống](#2-kiến-trúc-hệ-thống)
- [M1. Luồng gói tin khi truy cập trang bị chặn](#m1-luồng-gói-tin-khi-truy-cập-trang-bị-chặn)
- [M2. So sánh phương án chặn](#m2-so-sánh-phương-án-chặn)
- [M3. Phân tích đường vòng](#m3-phân-tích-đường-vòng)
- [M4. Đo hiệu năng](#m4-đo-hiệu-năng)
- [M5. Khả năng chịu lỗi](#m5-khả-năng-chịu-lỗi)
- [M6. Đồng bộ thời gian](#m6-đồng-bộ-thời-gian)

## 1. Giới thiệu

### 1.1. Mục đích và phạm vi

Tài liệu mô tả cơ chế mạng của OpenGuard Kids, lý do lựa chọn thiết kế, giới hạn và phương pháp đánh giá. Phạm vi: agent trên Windows 10/11, máy chủ FastAPI và kênh giữa hai thành phần.

### 1.2. Thuật ngữ

| Thuật ngữ | Giải nghĩa |
|---|---|
| Agent | Phần mềm chạy trên máy trẻ (dịch vụ quyền SYSTEM và ứng dụng khay) |
| Upstream | Máy chủ phân giải DNS phía trên |
| DoH / DoT | DNS qua HTTPS / DNS qua TLS |
| NXDOMAIN | Mã phản hồi DNS "tên miền không tồn tại" (RCODE 3) |
| Heartbeat | Nhịp liên lạc định kỳ giữa agent và máy chủ |
| NT1–NT6 | Nguyên tắc thiết kế: minh bạch, tối thiểu dữ liệu, tiếng nói của trẻ, giải thích lý do, cùng xem báo cáo, luôn cho phép kênh học tập và hỗ trợ |

## 2. Kiến trúc hệ thống

| Kênh | Giao thức | Ghi chú |
|---|---|---|
| Ứng dụng → DNS proxy | UDP `127.0.0.1:53` | Lọc theo tên miền |
| DNS proxy → upstream | HTTPS (DoH) `1.1.1.1:443` | Có bộ đệm 60 giây; chưa xác minh chứng chỉ (xem THREATMODEL) |
| Agent → Server | HTTPS, TLS 1.2+ | Ghim chứng chỉ SHA-256 |
| Server → Agent | WebSocket `/ws/device` | Lệnh khẩn và báo đổi chính sách |
| Tray → dịch vụ | HTTP `127.0.0.1:47600` | Token cục bộ, kiểm tra header `Host` |

## M1. Luồng gói tin khi truy cập trang bị chặn

### M1.1. Sơ đồ

```
 Trình duyệt ─(1) getaddrinfo("m.facebook.com")─▶ Stub resolver (Dnscache)
                                                      │
                                          (2) UDP/53 → 127.0.0.1
                                                      ▼
                                           DNS proxy (dnsproxy.py)
                                          (3) parse_question()
                                                      ▼
                                             DnsFilter.decide()
                        ┌─────────────────────────────┼─────────────────────────────┐
                      block                        forward                       rewrite
                        ▼                             ▼                             ▼
              (4a) NXDOMAIN (RCODE 3)     (4b) DoH → 1.1.1.1:443      (4c) phân giải tên đích an toàn
              (5a) sự kiện blocked_domain (5b) trả lời nguyên văn     (5c) CNAME + A/AAAA của đích
                   và cửa sổ thông báo
```

Ví dụ thông báo (NT4): trang `facebook.com` bị chặn, thuộc nhóm Mạng xã hội, luật do phụ huynh đặt.

### M1.2. Thứ tự quyết định

| Ưu tiên | Quy tắc | Kết quả |
|---|---|---|
| 1 | Miễn chặn: `edu.vn`, `moet.gov.vn`, `tongdai111.vn`, miền kiểm tra kết nối của Windows, tên máy chủ OGK | Chuyển tiếp |
| 2 | Đang tạm nghỉ kiểm soát theo chính sách | Chuyển tiếp |
| 3 | Điểm cuối DoH và tên miền canary | Chặn |
| 4 | Luật tên miền của phụ huynh (khớp dài nhất thắng) | Chặn hoặc cho phép |
| 5 | SafeSearch (Google, Bing, YouTube, DuckDuckGo) | Viết lại |
| 6 | Nhóm phân loại: `allow`, `block` hoặc `budget:<nhóm>` | Theo cấu hình; hết ngân sách thì chặn |

### M1.3. Bằng chứng cần nộp

| Mã | Nội dung | Kết quả |
|---|---|---|
| a | Truy vấn A của `facebook.com` tới `127.0.0.1` và phản hồi RCODE 3 (lọc `udp.port == 53`) | **[ĐIỀN ảnh #1]** |
| b | Truy vấn trang được phép đi tiếp: thấy kết nối TLS tới `1.1.1.1:443` trên card mạng (lọc `tcp.port == 443 && ip.addr == 1.1.1.1`; nội dung đã mã hóa) | **[ĐIỀN ảnh #2]** |
| c | `nslookup www.google.com 127.0.0.1` cho thấy `forcesafesearch.google.com` | **[ĐIỀN ảnh #3]** |

Lệnh gợi ý (chọn đúng giao diện loopback, thường là *Adapter for loopback traffic capture* của Npcap; kiểm tra bằng `tshark -D`):

```
tshark -i <loopback> -f "udp port 53" -Y dns -T fields -e frame.time_relative -e dns.qry.name -e dns.flags.rcode
```

## M2. So sánh phương án chặn

| Tiêu chí | Tệp `hosts` | **DNS proxy cục bộ (chọn)** | Proxy HTTP(S) | Bộ lọc WFP |
|---|---|---|---|---|
| Độ chính xác | Thấp: khớp từng tên đầy đủ, không hỗ trợ ký tự đại diện | **Cao**: khớp tên miền và mọi tên miền con; 6 nhóm phân loại; luật dài nhất thắng | Rất cao (thấy cả đường dẫn nếu giải mã) | Trung bình: lọc theo IP/cổng; IP của CDN dùng chung |
| Chặn HTTPS | Có (ở bước phân giải) | **Có, không cần giải mã TLS** | Chỉ theo tên miền (CONNECT), trừ khi cài CA riêng, xâm phạm riêng tư (trái NT2) | Theo IP, không thấy tên miền |
| Chi phí hiện thực | Rất thấp | **Thấp đến vừa** (khoảng 300 dòng, thư viện chuẩn) | Vừa đến cao (HTTP/1.1, HTTP/2, WebSocket, chứng chỉ) | Cao (API C, driver/callout, ký mã) |
| Khả năng bị vượt | Cao (sửa hosts, DoH, IP trực tiếp) | Trung bình: DoH, đổi DNS, VPN (xem M3) | Trung bình: ứng dụng bỏ qua proxy hệ thống | Thấp hơn (tầng nhân) nhưng vẫn vượt được bằng VPN |
| Ảnh hưởng hiệu năng | Không | **Dự kiến rất thấp** (đo ở M4: [ĐIỀN]) | Cao hơn (mọi byte đi qua proxy) | Thấp |

**Kết luận:** chọn DNS proxy cục bộ vì cân bằng giữa độ chính xác và chi phí trong thời gian 6 tuần, chặn được HTTPS mà không giải mã nội dung (phù hợp NT2 và danh mục cấm), và hỗ trợ SafeSearch bằng CNAME.

**Giới hạn:** không lọc được theo đường dẫn URL (thuộc hạng mục mở rộng).

## M3. Phân tích đường vòng

Mỗi kỹ thuật phải có kết quả thử thật.

| # | Kỹ thuật | Hành vi theo thiết kế | Kết quả thực tế | Đối phó / rủi ro chấp nhận |
|---|---|---|---|---|
| 1 | Đổi DNS thủ công (8.8.8.8) | Tài khoản Standard không có quyền đổi. Nếu bị đổi, watchdog (10 giây) khôi phục; luật `OGK-Block-DNS` chặn UDP/TCP 53 ra mọi địa chỉ ngoài loopback | **[ĐIỀN]** | Quyền chuẩn, watchdog, tường lửa. Quản trị viên cục bộ vượt được |
| 2 | DoH trong trình duyệt | Chrome/Edge: `DnsOverHttpsMode=off`, tắt QUIC. Firefox: NXDOMAIN cho `use-application-dns.net`. Chặn tên miền điểm cuối DoH | **[ĐIỀN: bật DoH trong Chrome, nêu kết quả]** | DoH tới IP cố định (ví dụ 1.1.1.1:443) không qua DNS; cần luật chặn theo IP hoặc proxy |
| 3 | DNS-over-TLS (cổng 853) | Chưa có luật chặn | **[ĐIỀN]** | Đề xuất bổ sung luật tường lửa |
| 4 | VPN hoặc web proxy | Cài VPN cần quyền quản trị; web proxy chỉ bị chặn nếu tên miền có trong danh sách | **[ĐIỀN]** | Chấp nhận rủi ro; kết hợp thỏa thuận gia đình. Lưu ý một số VPN dạng tiện ích trình duyệt không cần quyền quản trị |
| 5 | Truy cập bằng địa chỉ IP | DNS proxy không thấy nên **không chặn được** | **[ĐIỀN]** | Chấp nhận; đề xuất WFP hoặc proxy HTTP(S) |
| 6 | Safe Mode | Dịch vụ không chạy trong Safe Mode | **[ĐIỀN]** | Mật khẩu BIOS, BitLocker, tài khoản chuẩn |
| 7 | Khởi động từ USB | Phần mềm không chặn được | **[ĐIỀN: ghi "không áp dụng" nếu không thử]** | Mật khẩu BIOS/UEFI, Secure Boot, BitLocker |
| 8 | Tài khoản Windows khác | DNS và dịch vụ áp dụng toàn máy; hạn mức tính theo máy | **[ĐIỀN]** | Tắt tài khoản Khách; không chia sẻ mật khẩu quản trị |
| 9 | Kết thúc tiến trình | Trẻ không dừng được dịch vụ SYSTEM nhưng tắt được tray. Service chạy lại tray; sau 3 lần không thấy tray, **agent chủ động dừng** và ghi `agent_stopped` | **[ĐIỀN]** | Đánh đổi có chủ đích giữa "không ẩn" và "chống gỡ". Khi agent dừng, việc áp luật ngừng và DNS vẫn trỏ `127.0.0.1` (máy không phân giải được tên miền) đến khi dịch vụ chạy lại |

## M4. Đo hiệu năng

### M4.1. Phương pháp

| Mục | Nội dung |
|---|---|
| Cấu hình máy thử | [ĐIỀN] |
| CPU/RAM | `python tools/measure_agent_resources.py --n 60 --interval 2` (chạy quyền quản trị để thấy tiến trình SYSTEM) |
| Độ trễ DNS | `python tools/measure_dns_latency.py --n 50` |
| Trạng thái "rảnh" | Không thao tác 5 phút |
| Trạng thái "cao điểm" | Mở 10 tab, chạy bộ 50 tên miền, đang cấu hình trên Dashboard |
| Cỡ mẫu tối thiểu | 30 cho mỗi phép đo |

Lưu ý khi đo DNS:

- Đo đường "trực tiếp upstream" **trước khi cài agent**, vì luật tường lửa chặn cổng 53 sau khi cài.
- Đường trực tiếp dùng UDP/53, còn proxy dùng DoH và có bộ đệm 60 giây; cần nêu khác biệt này khi diễn giải số liệu.

### M4.2. Kết quả

| Phép đo | Rảnh | Cao điểm |
|---|---|---|
| CPU agent trung bình (%) | [ĐIỀN] | [ĐIỀN] |
| RAM agent (MB) | [ĐIỀN] | [ĐIỀN] |

| Độ trễ DNS | p50 (ms) | p95 (ms) |
|---|---|---|
| Không có agent (trực tiếp upstream) | [ĐIỀN] | [ĐIỀN] |
| Có agent (qua proxy 127.0.0.1) | [ĐIỀN] | [ĐIỀN] |

| Độ trễ điều khiển (≥ 30 lần) | Yêu cầu | p50 (s) | p95 (s) |
|---|---|---|---|
| Đổi luật trên Dashboard đến khi agent đổi hành vi (WebSocket `policy_changed` hoặc heartbeat) | ≤ 60 s | [ĐIỀN] | [ĐIỀN] |
| Lệnh khẩn (khóa ngay) | < 5 s | [ĐIỀN] | [ĐIỀN] |

## M5. Khả năng chịu lỗi

### M5.1. Kịch bản

| Kịch bản | Hành vi theo mã | Hành vi thực tế | Thời gian phục hồi |
|---|---|---|---|
| Mất mạng | Tiếp tục đếm giờ, áp chính sách đã lưu (đã xác minh chữ ký), đệm sự kiện trong SQLite; gửi lại theo lô với `batch_id` cố định nên không bị đếm hai lần. Quá `offline_max_days` thì theo `fail_mode` | [ĐIỀN] | [ĐIỀN] |
| Máy chủ ngừng | Như trên; WebSocket tự kết nối lại (chờ tăng dần từ 2 đến 60 s); lệnh chưa xác nhận được gửi lại nếu còn trong **1 giờ** | [ĐIỀN] | [ĐIỀN] |
| Dịch vụ agent bị kết thúc bất thường | Service Recovery chạy lại sau 5, 10, 30 s; nạp lại `force_lock`, `override_until`, thời gian đã dùng từ SQLite | [ĐIỀN] | [ĐIỀN] |
| Tray bị tắt | Service chạy lại tray trong khoảng 1 phút | [ĐIỀN] | [ĐIỀN] |

### M5.2. Quyết định thiết kế: mặc định *fail-open*

Sản phẩm chạy trên máy gia đình; máy chủ có thể hỏng nhiều ngày và không được làm trẻ mất khả năng học bài. Rủi ro (trẻ cắt kết nối máy chủ để chính sách hết hạn) được giảm bởi:

- Không có Internet thì cũng không giải trí trực tuyến được.
- Dashboard cho thấy máy mất liên lạc.
- Chỉ nới lỏng sau N ngày (mặc định 7).
- Chính sách hỗ trợ *fail-closed* cho từng trẻ.

Khi *fail-open* đã kích hoạt, agent ngừng tính giờ và chặn ứng dụng; bộ lọc DNS vẫn dùng chính sách đã lưu.

## M6. Đồng bộ thời gian

### M6.1. Cơ chế (`agent/ogk_agent/timeguard.py`)

```
thời_gian_tin_cậy = mốc_neo + (mono_hiện_tại − mono_tại_mốc_neo)
```

- Mốc neo là **giờ máy chủ** ở mỗi heartbeat (60 s). Khi chưa liên lạc được, dùng giờ máy lúc khởi động nhưng không lùi so với `last_trusted` đã lưu quá ngưỡng.
- Lệch quá 120 s thì ghi sự kiện `quota_warning/clock_changed`.
- Hạn mức và ngày tính theo thời gian tin cậy, nên **lùi 3 giờ không làm tăng hạn mức** (kiểm thử `S5_ClockTamper`).

### M6.2. Giới hạn

- Chỉnh giờ **tiến** khi ngoại tuyến rồi khởi động lại có thể làm sang ngày sớm; được sửa ở lần đồng bộ kế tiếp.
- Đồng hồ đơn điệu có thể không tăng khi máy ngủ; được neo lại theo máy chủ khi có mạng.

### M6.3. Kết quả thử

| Thử nghiệm | Kết quả |
|---|---|
| Lùi giờ 3 giờ trên máy thật | **[ĐIỀN ảnh/nhật ký]** |
