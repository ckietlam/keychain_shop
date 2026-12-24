# 00 · Craft3D có thể chạy localhost, chưa đủ điều kiện chốt bài

**Quyết định đề nghị**. Giữ Django + Next.js. Chốt môi trường demo, sau đó làm thống kê người dùng thật và nối danh tính vào checkout. Không cần rewrite auth, giỏ hoặc Virtual Try On. Phạm vi kiểm toán ngày 23–24/12/2026 theo máy Windows, commit `4e7f051` trên main.

## Đã chứng minh được gì?

Bản sao riêng đã chạy Django 5.2.20, DRF 3.18.3, MySQL 8.0.46, Python 3.13.17, Next 15.5.3, Node 26.13.0. Đã kiểm cả dev và bản build local. **Repo vừa pull chưa sẵn để bấm chạy** do thiếu môi trường, secrets và DB local đã cấu hình. Không có Docker CLI. Đã dừng toàn bộ server thử nghiệm. [Hướng dẫn Windows](07-LOCAL-SETUP-AND-DEMO.md).

|Tính năng|Trạng thái|Bằng chứng mới|
|---|---|---|
|Django và DB|VERIFIED PASS|check, migrate 5/5, dry run sạch, seed 2 lần, 9 bảng nghiệp vụ|
|Đăng ký, login, logout, login lại và quyền|VERIFIED PASS|Edge và API, bcrypt dùng chéo hai chiều, guest/customer/admin|
|Virtual Try On|VERIFIED PASS|[Móc khóa tên của bạn](http://localhost:3000/product/moc-khoa-ten-cua-ban), ảnh và camera giả, export PNG và chọn size vào giỏ|
|Cart|PARTIALLY WORKING|Giá và số lượng đúng, duy trì sau refresh, bị dùng chung khi đổi tài khoản|
|COD → DB → confirmation|VERIFIED PASS cho flow chuẩn|Hai lần 201. Đơn 6 cm 45.000 + 30.000, trừ kho, Payment PENDING, giỏ trống, Admin thấy|
|Lịch sử đơn web|VERIFIED FAIL|Cả hai đơn web đều userId NULL. Ba đơn JWT có chủ. Tra cứu bằng mã + liên hệ chạy được|
|Email xác nhận|VERIFIED PASS với Mailpit|Hai thư đúng mã và tổng, đã thử lỗi TLS và retry. Link mở tab mới 403. Không gửi ra ngoài|
|Admin users và orders|VERIFIED PASS cho danh sách và thống kê đơn|Có dữ liệu thật, không tính COD chưa thu vào doanh thu|
|Dashboard và login metrics|MOCK / UI ONLY và NOT IMPLEMENTED|318 là hằng số. Không có ngày tạo User, last login hay event để đếm|

**Kết quả test có điều kiện**. Pytest trên MySQL Windows mode 1 đạt 44 pass, 1 fail và 7 errors do fixture. Instance mới mode 2 đạt 52/52. Newman chỉ seed_demo đạt 189/210 assertions, có fixture đúng ID đạt 210/210 cho 105 request. Ruff, TypeScript, build và hai script Edge qua. Không dùng con số lịch sử thay bằng chứng mới. [Chi tiết test](03-FEATURE-AUDIT.md).

## Bảo vệ môn Python

Có đủ ví dụ OOP. Chỉ ra `PaymentProvider.checkout` và hai override, `StorageBackend`, `Product.save`, `Principal` và quan hệ Order/OrderItem. Nói rõ OrderService là lớp gom logic static. Python xử lý schema, ORM, catalog, auth API độc lập, phân quyền, tính giá, giữ kho, giao dịch, payment, quản trị và outbox. NextAuth/Prisma xử lý login web. MediaPipe chạy trong trình duyệt. [Kiến trúc](01-BACKEND-ARCHITECTURE.md) · [OOP](02-OOP-AND-PYTHON-REVIEW.md) · [Ôn bảo vệ](09-PYTHON-VIVA-STUDY-GUIDE.md).

## Thứ tự xử lý

1. **P0 bắt buộc ADM-01**. Thêm timestamp tương thích Prisma, event login thành công ở hai flow và API thống kê có quyền Admin. Kiểm riêng baseline Admin và delta +2 tài khoản, +4 lượt, +2 unique. Chưa có cách chạy ca này ở source hiện tại.
2. **P0 cấu hình ENV-01 và MAIL-01**. Hai mục này đã vượt qua trong lab. Phải chuẩn bị lại hoặc dùng đúng môi trường đã thử. Chốt DB, key và worker Mailpit STARTTLS trước buổi diễn tập.
3. **P1 ORD-01, MAIL-02**. Proxy POST orders với danh tính thật và key ổn định. Đưa link thư về trang xác minh mã. **P1 INV-01, VAL-01, CART-01**. Chặn sản phẩm đơn hết hàng, thiếu địa chỉ và lẫn giỏ giữa phiên.
4. **P2/P3**. Hoãn notifications/CSV, wishlist và điều tra React #418 nếu không ảnh hưởng demo. Không có bằng chứng cần sửa camera hay dựng lại frontend.

Quyết định cần chốt là đếm khách riêng với Admin, giữ hay xóa giỏ guest khi đổi phiên và chấp nhận Mailpit làm minh chứng local. Chưa thử SMTP ngoài, inbox, camera vật lý, Docker, mất mạng khi khởi động nguội, SePay thật, Google hoặc Azure. [Issue tracker](04-ISSUE-TRACKER.md) · [Try On](05-VIRTUAL-TRY-ON.md) · [COD, mail, Admin](06-CHECKOUT-EMAIL-ADMIN.md) · [Kế hoạch 36 giờ](08-36H-RECOVERY-PLAN.md).

**Phạm vi thay đổi**. Chỉ thêm 10 Markdown trong docs/audit. Không sửa source, migration cũ hay env. Không commit/push. Chỉ chạy DB mới được xác định bằng datadir riêng, không truy cập dữ liệu sản xuất.
