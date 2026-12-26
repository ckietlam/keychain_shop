# 11 · Kết quả Batch 01

**Đã qua ENV-01, MAIL-01, ORD-01 và MAIL-02 trong môi trường demo localhost cô lập.** Bản chạy lấy từ source tại repo `E:\Test\Test Game\keychain_shop`, nền `4e7f0512817bfcebc2c89bbffb23c858caa9a415`. Đồng bộ 326 file backend, frontend và tests/api gồm file chưa commit và xác minh SHA-256 trước build. Dùng MySQL 8.0.46 với schema `craft3d_batch01`, datadir mới, đúng 10 bảng. MySQL, Django, Next.js, Mailpit và worker đã qua stop/start. Lệnh và đường dẫn ở [hướng dẫn restart](10-LOCAL-RESTART.md).

## File thay đổi

|File|Thay đổi|
|---|---|
|[frontend/lib/api.ts](../../frontend/lib/api.ts)|POST `/api/orders` từ browser dùng cùng origin với NextAuth. Các đường đọc và API server giữ cách định tuyến hiện tại|
|[frontend/app/api/orders/route.ts](../../frontend/app/api/orders/route.ts)|Proxy chuyển body, content type và hai dạng idempotency header. Lấy user ID qua `getServerSession(authOptions)`, dựng header nội bộ với khóa Django từ biến server. Chuyển status, body, replay header và Retry-After|
|[backend/apps/notifications/templates.py](../../backend/apps/notifications/templates.py)|Dùng `urlencode` để đưa mã đơn vào `/order-lookup?code=...`. Link chỉ mang mã, lookup yêu cầu thông tin xác minh|
|[tests/django/test_outbox.py](../../tests/django/test_outbox.py)|Regression test cho mã có ký tự đặc biệt và URL không mang email|
|[tests/api/checkout-account.cjs](../../tests/api/checkout-account.cjs)|Regression Edge cho Try On JPEG → COD → lịch sử A/B → replay → thư và tra cứu → guest COD|
|[10-LOCAL-RESTART.md](10-LOCAL-RESTART.md) và tài liệu này|Hướng dẫn vận hành, bằng chứng và kịch bản tự kiểm|

Runner và log nằm ngoài repo. Dùng lại executable MySQL đã kiểm chữ ký Oracle, venv và npm dependencies đúng lockfile của audit. Lần đầu provisioning gặp lỗi tham số chuỗi rỗng của mysqlclient, đã kiểm xác nhận đúng datadir mới và tiếp tục provisioning. Build ban đầu phát hiện kiểu session của NextAuth bị suy ra quá hẹp. Sau sửa kiểu đã chạy TypeScript và build thành công.

## Luồng trước và sau

- **Trước**. Browser gọi cổng Django trực tiếp. Cookie NextAuth chỉ thuộc website. `Checkout.post` nhận actor rỗng, `create_order` ghi `userId=NULL`. Confirmation tức thì vẫn hoạt động qua dữ liệu của tab. Email mở ở tab sạch đi thẳng confirmation và gặp 403.
- **Sau**. Browser → Next `POST /api/orders` → session đã xác thực → header server-to-server → `HeaderAuthentication.lookup` → `Checkout.post` → `OrderService.checkout` → ORM. Proxy chỉ sao chép content type và idempotency headers tới Django. Client gửi danh tính trong body không thể quyết định chủ đơn. Nếu request có Origin, proxy kiểm cùng origin. Authenticated checkout cần `INTERNAL_API_SECRET` riêng và guest checkout tiếp tục với actor rỗng. `MyOrders` đọc theo user_id đã lưu. Link thư mở trang lookup với mã và cần email hoặc điện thoại khớp đơn. Các thư đã enqueue trước khi đổi template giữ nội dung đã lưu.
- Giá, trừ kho, transaction, payment, replay và ghi outbox tiếp tục do Django xử lý. Guest API và kiểm quyền đọc giữ hợp đồng. SePay vẫn dùng response `checkoutSession` và đoạn điều hướng cũ. Batch chỉ kiểm SePay qua pytest với fixture giả. Các đơn guest trước đây vẫn giữ chủ rỗng.

## Bằng chứng chạy mới

|Kiểm tra|Kết quả|
|---|---|
|Django / MySQL / Prisma|check qua, 5 migrations áp dụng trên schema mới, dry run không sinh migration, seed thành công. Đã đối chiếu host, port, tên schema và datadir thực qua mysqlclient với bộ biến DB của Django và qua kết nối Prisma. SHOW TABLES có 10|
|pytest, Ruff, TypeScript và build|**53 pytest qua**, gồm test link mới, checkout, quyền, outbox, concurrency và payment. Ruff qua, tsc exit 0, npm run build exit 0. Build còn cảnh báo hook đã có|
|Edge smoke cũ, catalog-try-on|Đều qua trên Next start. Smoke auth và my-orders 200. Cờ hasSeedProduct của smoke vẫn dò tên fixture cũ. Kiểm trực tiếp trả slug có tryOn và dùng JPEG để chọn 6 cm|
|Browser COD theo tài khoản|A tạo đơn `MK-261224-WFAB` trước restart và `MK-261224-EKWU` sau restart. Cả hai 201, ORM thấy đúng userId của A. Refresh `/orders` hiện mã đúng. B ở profile riêng thấy trang trống|
|Giá, tồn và replay|6 cm giá DB 45.000, ship 30.000, tổng 75.000 VND. Gửi lại cùng key/body/actor trả 201 với `X-Idempotent-Replay: true` và JSON giống lần đầu. Thay body hoặc actor với cùng key trả 422. Tồn giảm đúng 1 cho đơn A. Mỗi đơn chỉ có một Operation, một OrderItem và một Payment PENDING|
|Guest|Proxy trả 201 cho `MK-261224-ECHE` và `MK-261224-T5YV` bằng alias X-Idempotency-Key. ORM thấy userId NULL dù body chứa id tài khoản B. Giá client 1 VND bị bỏ qua. Guest đọc my-orders 401. Tồn sau hai lượt A + guest lần lượt 20 → 18 → 16|
|Mailpit và link|Mỗi mã xuất hiện đúng một thư trong SMTP capture. Hai đơn A có một Message email SENT và một Message notification theo chủ. Các đơn guest có một email SENT, không có notification. Thư A đến đúng địa chỉ giả và có mã, 75.000 VND. Tab sạch có mã điền sẵn, ô liên hệ trống. Liên hệ sai trả 404, đúng trả 200 và hiện đơn|
|Restart|Dừng các service, mở lại đúng datadir và build. Hai đơn và hai thư cũ vẫn còn. Lượt COD và SMTP thứ hai qua. Đã dừng lại và xác nhận các cổng Batch 01 được giải phóng|

Phạm vi bằng chứng là localhost, JPEG và camera giả của test catalog, SMTP STARTTLS tới Mailpit, SePay fixture trong pytest. Batch không thử camera vật lý, SMTP ngoài, SePay gateway hoặc production. Hai lần Edge dùng account test mới. Các mã đơn trên chỉ thuộc DB lab.

## Ba breakpoint Python

Mở bản sao `batch-01/src/backend` trong VS Code nếu attach vào tiến trình của lab. Django phục vụ hai điểm đầu và worker chạy điểm cuối. `lab.py status` cho PID, còn các dòng dưới trỏ về source tương ứng trong repo. Quan sát các biến dưới đây trong lab, tránh in header xác thực và dữ liệu khách lên màn hình.

1. [orders/views.py, dòng 42](../../backend/apps/orders/views.py#L42), trước khi gọi service. Xem `request.user.id`, `request.auth`, `key` và `data["items"]`. Đơn A có danh tính nội bộ. Guest có actor rỗng.
2. [orders/checkout.py, dòng 145](../../backend/apps/orders/checkout.py#L145), trước `StockService.reserve`. Xem `actor`, `op.status`, `created`, `data["items"]`. Step over rồi xem `lines[0].unit_price` và `lines[0].quantity`. Khi gửi cùng key lần hai, đặt breakpoint ở nhánh replay phía trên để thấy hàm trả kết quả trước khi đến reserve.
3. [notifications/worker.py, dòng 75](../../backend/apps/notifications/worker.py#L75), khi dựng thư. Xem `row.order_code`, `row.channel`, `row.retry_count` và phần path của link trong `html`. Step qua `mail.send()` rồi đối chiếu trạng thái `SENT` và thư trong Mailpit.

## Tự kiểm khoảng 10 phút

1. **Phút 0–2**. Chạy bản build có sẵn bằng `lab.py start` trong [10](10-LOCAL-RESTART.md). Terminal khác dùng `status`. Kiểm [Django health](http://localhost:3001/health), [JSON slug](http://localhost:3001/api/slugs/moc-khoa-ten-cua-ban) và [Mailpit](http://127.0.0.1:8025).
2. **Phút 2–6**. Đăng ký hai tài khoản thử với email mới dạng `@example.invalid` ở hai profile. Đăng nhập A. Mở [Móc khóa tên của bạn](http://localhost:3000/product/moc-khoa-ten-cua-ban), chọn **Ướm thử Camera → Tải ảnh nền** và dùng `frontend/public/keychain-the-bai-front-back.jpg`. Chọn 6 cm, thêm một chiếc, tiến hành COD, ghi lại mã và tổng 75.000. Refresh [Đơn hàng của tôi](http://localhost:3000/orders) của A, rồi mở cùng trang từ profile B.
3. **Phút 6–8**. Mở thư đúng mã tại Mailpit, kiểm tổng tiền. Mở link trong cửa sổ riêng, kiểm mã tự điền, thử một liên hệ sai rồi dùng chính email đã nhập lúc đặt đơn.
4. **Phút 8–10**. Có thể chạy `& $batchPython .\run_browser.py` trong terminal lab để tự kiểm lại replay, stock, DB và SMTP bằng tài khoản mới. Script tạo thêm hai đơn ở lab. Xem kết quả, rồi dừng bằng `lab.py stop`.

## Git cuối batch

`main`, HEAD `4e7f0512817bfcebc2c89bbffb23c858caa9a415`, tracking `origin/main`. Ba file tracked được sửa, hai file mới cho proxy và test trình duyệt, hai báo cáo mới. Mười Markdown audit 00–09 vẫn là untracked từ phiên trước. `git diff --check` qua, vùng staged trống. Chỉ dữ liệu demo mới được tạo trong lab. Không có file .env thật, khóa, dump hoặc log mới trong Git.
