# 06 · COD, Email Outbox và Admin

## Một đơn web, đối chiếu qua ba lớp

Edge dùng tài khoản A đã login. Các số bên dưới chụp **trước** các bài API bổ sung. Đã thử địa chỉ trống, UI ngăn submit. Khi nhập đủ, `POST http://localhost:3001/api/orders` có Idempotency-Key, trả 201. Đơn `MK-261224-P8WM` hiện trên confirmation và Admin.

|Dữ liệu MySQL|Trước|Sau checkout|Sau worker SMTP|
|---|---|---|---|
|ProductVariant 6 / 8 / 10 cm|20 / 10 / 0|19 / 10 / 0|19 / 10 / 0|
|Customer_order|0|1 COD, status PENDING, paymentStatus PENDING, userId NULL|Giữ nguyên|
|customer_order_product|0|1 × 6 cm, unitPrice 45.000, CHECKOUT|Giữ nguyên|
|Payment|0|1 COD 75.000, PENDING|PENDING|
|Message kênh email|0|1 ORDER_CONFIRMATION PENDING|FAILED lần đầu → SENT, retryCount 1|
|Giỏ, lịch sử A|1 dòng, 0 đơn|Giỏ trống, my-orders 200 nhưng 0 đơn|Không tự gắn chủ|

### Đường đi và điểm kiểm soát

- `frontend/app/checkout/page.tsx:35–41,65–95,137–219` buộc login, tính tạm, sinh key khi mount, gom items, gọi `services/apiService.ts:75–94`. `lib/api.ts:19–59` chọn base URL Django, không có proxy cho POST orders. `backend/config/urls.py` → `apps/orders/urls.py:15` → `views.Checkout.post:30–47` chuyển request.user vào service. `OptionalAuth` chấp nhận guest. Key hoặc email trong body không chứng minh danh tính.
- `backend/apps/orders/checkout.py:103–192` bọc `transaction.atomic`. `serializers.py:12–70` loại giá do client cung cấp, kiểm tên, email, số lượng, payment method. `Operation` có unique (kind,key), khóa bản ghi và so fingerprint actor + body. Cùng key/body phát lại 201 và header replay trong 24 giờ, thay body 422. Không key dùng email + phone trong 30 giây, có thể trả 409. Reload checkout sinh key khác. Không bảo đảm chống trùng qua reload.
- `StockService.reserve:36–76` khóa sản phẩm và variant active theo id bằng `select_for_update`. Kiểm variant thuộc sản phẩm, cập nhật có điều kiện `stock__gte` và `F("stock") - line.quantity`, sau đó đồng bộ inStock. Nếu thiếu và cho phép preorder, đánh dấu toàn dòng CHECKOUT_PREORDER, không trừ một phần. `restore:79–92` bỏ dòng đó khi hủy.
- `pricing.py:41–121` kiểm tùy biến, snapshot title, SKU, size, giá DB, phí tùy biến hiện bằng 0. Tính subtotal và phí 30.000 dưới 300.000, từ ngưỡng miễn phí. Mã MK + ngày địa phương + 4 ký tự, thử lại va chạm trong savepoint. `user_id=actor.id if actor else None` giải thích lỗi web. Không khắc phục bằng việc tin email hay userId từ body.
- Ghi Order, bulk_create OrderItem, Payment, email và Operation trong cùng transaction. Nếu có owner, thêm Message kênh notification. `payments/providers.py:62–66` chọn CodProvider, checkoutSession rỗng. `PaymentService.apply` dành cho IPN. `orders/administration.py:105–163` chỉ chuyển COD sang PAID và Payment SUCCESS khi DELIVERED. Hủy hợp lệ hoàn kho. Không chạy SePay thật.
- `clearCart` rồi `sessionStorage.last_order_email` → `/order-confirmation/{orderCode}` gọi GET kèm email. `orders/queries.py:31–41` kiểm owner/admin hoặc liên hệ đối chiếu. `/orders` lại dùng `/api/my-orders` và lọc đúng user_id. Sửa ở ranh giới xác thực trước checkout, giữ nguyên điều kiện đọc.

### Đối chứng bằng API và pytest

A tạo trên web, B tạo qua DRF. Cả hai login Django và đọc me 200. Với JWT của A, dòng 8 cm gửi price=1 vẫn cho 55.000 + 30.000 = 85.000. Replay 201 cùng JSON, header true, đổi phone cùng key 422. A đọc chi tiết 200, lịch sử 1. B đọc 403, lịch sử 0. Guest 403 và lịch sử 401. Thiếu body, quantity=0, 11 khi stock=10, thiếu variant, sai product/variant đều 400. API **chấp nhận thiếu toàn bộ địa chỉ** với 201. Sáu chiếc 8 cm có subtotal 330.000, phí 0. Sau tất cả ca này có 4 đơn, 4 dòng, 4 payment, tồn 19/2/0, 4 email và 3 notification. Thử thêm sản phẩm không variant xem [tracker](04-ISSUE-TRACKER.md).

`backend/tests/test_checkout.py:43–97` cho 2 yêu cầu tranh 1 chiếc, key khác cho 201 và 400, cùng key chỉ ghi 1 bộ. Giả lập lỗi enqueue → rollback, kho còn 1, không Order/Payment. Kết quả test phải đọc kèm [điều kiện chạy tách](03-FEATURE-AUDIT.md).

## Email xác nhận

|Biến|Workspace gốc, môi trường kiểm được|Template backend|Worker Mailpit test|
|---|---|---|---|
|MOCK_EMAIL|MISSING → MOCK ENABLED|MOCK ENABLED|PRESENT|
|MAIL_HOST|MISSING|PRESENT|PRESENT|
|MAIL_PORT|MISSING|PRESENT|PRESENT|
|MAIL_USERNAME|MISSING|MISSING|MISSING|
|MAIL_PASSWORD|MISSING|MISSING|MISSING|
|MAIL_FROM_ADDRESS|MISSING|PRESENT|PRESENT|

`config/settings/base.py` đọc biến process. Native không tự nạp .env. Mặc định locmem. SMTP dùng SSL nếu 465, mọi cổng khác dùng STARTTLS, kể cả 1025. Mailpit mặc định không có TLS sẽ không đủ. [Quy trình đã thử](07-LOCAL-SETUP-AND-DEMO.md) dùng chứng chỉ riêng và đường dẫn tương đối trong worker.

1. Ngay khi đặt, `EmailOutboxService.enqueue` (`notifications/outbox.py:7–24`) dựng subject và HTML từ `templates.py:7–11,43–69`, gửi tới order.email bằng bản ghi Message. Khóa event + order.id + suffix chống chèn lặp. ORDER_CONFIRMED là sự kiện khác khi Admin xác nhận.
2. `processoutbox.py:15–28` tạo OutboxWorker. Không có service worker trong Compose. Có thể chạy riêng liên tục, mặc định đợt 20, nghỉ 5 giây, hoặc `--once` cho một đợt. Phải chạy lại sau khi restart.
3. `worker.py:19–109` claim trong transaction ngắn với skip_locked, tạo lease, gửi text và HTML sau khi nhả khóa. FAILED thử lại sau 1 rồi 5 phút, lần lỗi thứ ba EXHAUSTED. PROCESSING quá 5 phút được lấy lại. Lease cũ không được cập nhật kết quả. Vẫn có thể gửi trùng nếu SMTP nhận xong nhưng tiến trình chết trước SENT hoặc resend chủ động. Không cam kết exactly-once.
4. Trên máy này đường dẫn chứng chỉ tuyệt đối chứa dấu gây SSLCertVerificationError, worker xử lý thành FAILED. Đơn còn nguyên. Thử STARTTLS độc lập với cùng chứng chỉ qua đường dẫn tương đối được 220. Sau hơn 60 giây chạy lại `--once`, Mailpit có đúng 1 thư, To khớp A, subject và HTML có mã, tên hàng, 6 cm, 45.000, 30.000 và 75.000 VND. Không thay đổi trust store máy.

|Mức bằng chứng|Kết quả|
|---|---|
|DB enqueue|VERIFIED PASS|
|Mock locmem|VERIFIED PASS, 3 email API sau đó được xử lý, đợt kế 0. pytest kiểm 7 templates, retry và lease|
|SMTP local|VERIFIED PASS, thư web nhận ở Mailpit có STARTTLS|
|SMTP ngoài và inbox thật|IMPLEMENTED BUT UNVERIFIED, không phát sinh kết nối gửi ra ngoài. SENT trong DB không tự chứng minh inbox|

**Phương án A, chỉ sau audit và có chủ máy cho phép.** Dùng DB mới chỉ chứa đơn thử gửi đến chính chủ. Kiểm toàn bộ hàng đợi trước khi chạy. Đặt trong process worker `MOCK_EMAIL=false`, `MAIL_HOST=<SMTP_HOST>`, `MAIL_PORT=587` cho STARTTLS hoặc 465 cho SSL, `MAIL_USERNAME=<ACCOUNT>`, `MAIL_PASSWORD=<APP_PASSWORD>`, `MAIL_FROM_ADDRESS=<VERIFIED_SENDER>` theo nhà cung cấp. Không chiếu terminal chứa giá trị. Chạy một đợt giới hạn 1, kiểm trạng thái và mở inbox/spam xác nhận. Cần Internet, quyền gửi, có thể bị trì hoãn.

**Phương án B, nên dùng để bảo vệ.** Mailpit trên loopback, không relay. Chứng minh đủ worker → SMTP → nội dung bằng UI cục bộ, hoạt động sau chuẩn bị offline. Không chứng minh gửi qua nhà cung cấp. Nếu chỉ có mock hãy trình bày đúng giới hạn.

**Lặp lại trên bản build**. Đơn web thứ hai MK-261224-8YVK cũng 201, tổng 75.000, PENDING, confirmation có mã và giỏ trống. Mailpit tăng từ 1 lên 2, kiểm lại đúng người nhận, mã và các khoản tiền. Đợt worker sau bằng 0. Lịch sử A có ba đơn API, thiếu cả hai đơn web. Lúc dừng MySQL ghi nhận 5 đơn, tổng giá trị đơn 650.000 VND, 2 userId NULL. Admin vẫn trả paid=0 và totalRevenue=0.

## Dashboard và năm metric

Admin login qua Credentials 200, `/admin/users` hiển thị A. `accounts/views.py:28–37` trả danh sách PublicUser thật. Tại thời điểm 4 User gồm smoke, A, B, Admin và 1 đơn, `/admin` vẫn hiện **42 / 24 / 76 / 318** (`frontend/app/(dashboard)/admin/page.tsx:27–51`). `AdminOrders.tsx:139,168` lấy dữ liệu khác từ proxy → `orders/administration.py:175–197`. API trả total=1, pending=1, paid=0, totalRevenue=0. Doanh thu chỉ tính PAID hoặc COD đã giao.

|Metric|Tình trạng và cách tính đề xuất|
|---|---|
|Total registered users|Có thể đếm User, dashboard MOCK / UI ONLY. Nêu rõ toàn bộ tài khoản hay chỉ khách, tách Admin. Không dùng số phiên|
|New registered users today|NOT IMPLEMENTED. Thêm created_at nullable map createdAt, lọc khoảng ngày|
|Total successful login events|NOT IMPLEMENTED. Count bản ghi thành công mọi ngày|
|Unique users logged in today|NOT IMPLEMENTED. Lọc ngày rồi Count user_id distinct|
|Last login per user|NOT IMPLEMENTED. Max occurred_at theo user, không suy tổng lượt từ lần cuối|

Đã đối chiếu `accounts/models.py:13–26`, `accounts/migrations/0001_initial.py:13–34`, `frontend/prisma/schema.prisma:272–286` và SHOW COLUMNS. User chỉ có id, email, password, role, name, lastname, phone, address. Không cài django.contrib.auth để tự lưu last_login. Event Prisma cũ chỉ lưu archive khi import (`core/management/commands/import_legacy.py:226`). Không thấy LoginHistory, timestamp đăng ký hay log đăng nhập bền vững. Session iat không thay thế.

### Đề xuất tối thiểu cho phase sau

- Django migration additive. User.created_at nullable, không backfill thời điểm migration. Tài khoản cũ hiển thị “không rõ”, vẫn tính tổng, loại khỏi số mới. Đặt default cho INSERT mới ở DB hoặc ghi rõ cả hai nơi tạo user, kể cả Prisma. Đồng bộ mapping và generate client. Không dùng Prisma db push.
- LoginHistory gồm FK User, occurred_at, source, event_id unique, index theo thời gian và user. Một lần xác thực thành công sinh một ID, dùng lại khi retry. Credentials ghi ở một điểm duy nhất sau verify thành công, ưu tiên callback signIn hoặc event signIn có user.id, không ghi trong jwt/session/refresh. Có thể dùng Prisma ghi cùng bảng hoặc server Next gọi endpoint Django nội bộ xác minh service và uid. Django Login.post ghi sau khi cấp token thành công. Nếu sau này Credentials gọi Django login trực tiếp thì chỉ một nơi sở hữu event.
- Đề xuất `GET /api/admin/users/stats` có IsAdminKey, đăng ký trước route động, dùng proxy Admin có sẵn. Thời gian aware theo Asia/Ho_Chi_Minh, từ 00:00 hôm nay đến trước 00:00 mai, chuyển UTC trước khi lọc. Đưa số thật vào thẻ, bỏ số % chưa tính. Sai API hiện trạng thái lỗi.
- **Acceptance chưa thể chạy**. Login Admin trước, chốt baseline, tách role và traffic nền. Tạo A/B mới, A đăng nhập 3 lần có logout giữa lần, B 1 lần, thêm 1 sai, refresh và replay cùng event_id. Kỳ vọng tổng +2, mới hôm nay +2, thành công +4, unique hôm nay +2, last mỗi người đúng lần cuối. Kiểm 23:59/00:00, tài khoản cũ, Guest 401, customer 403, Admin 200. Không dùng dữ liệu smoke làm baseline.
