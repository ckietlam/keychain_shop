# Tài liệu bàn giao backend Craft3D

## 1. Tổng quan

Craft3D quản lý sản phẩm cá nhân hóa, đặt hàng COD và VietQR, theo dõi đơn, quản trị và thông báo. Django REST Framework chạy trên Python 3.12, dùng MySQL 8 và Docker Compose. Next.js tiếp tục phục vụ giao diện và NextAuth. Xem [lệnh chạy nhanh](../README.md).

## 2. Hệ thống và vận hành

Xem [kiến trúc](diagrams/architecture.md). `backend/config/` đặt cấu hình, URLs và ASGI/WSGI. `backend/apps/` chia nghiệp vụ theo accounts, catalog, orders, payments, notifications và core. Docker nối Django với MySQL qua mạng nội bộ. Trình duyệt dùng cổng 3000 cho Next.js và 3001 cho API. MySQL demo chỉ xuất cổng 33306 trên máy local.

| Biến | Mục đích | Ví dụ local |
|---|---|---|
| DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD | Kết nối MySQL | db, 3306, craft3d, demo, demo |
| DJANGO_SETTINGS_MODULE, DJANGO_SECRET_KEY | Chọn môi trường và khóa Django | config.settings.dev, giá trị ngẫu nhiên local |
| ADMIN_API_KEY, INTERNAL_API_SECRET, NEXTAUTH_SECRET, JWT_SECRET | Khóa quản trị, proxy, session/reset và JWT độc lập | Sinh riêng từng khóa |
| FRONTEND_URL, NEXTAUTH_URL, ALLOWED_HOSTS, TRUSTED_PROXIES | Origin, URL trả về và proxy tin cậy | http://localhost:3000, localhost |
| NEXT_PUBLIC_API_BASE_URL, INTERNAL_API_BASE_URL, DATABASE_URL | Next.js gọi API, Prisma đọc User | http://localhost:3001, MySQL cổng 33306 |
| SEPAY_ENV, SEPAY_MERCHANT_ID, SEPAY_SECRET_KEY | VietQR và IPN | sandbox, để trống khi mô phỏng |
| MOCK_EMAIL, MAIL_HOST, MAIL_PORT, MAIL_USERNAME, MAIL_PASSWORD, MAIL_FROM_ADDRESS | SMTP và người gửi | true, cổng 587 khi cấu hình SMTP |
| STORAGE_PROVIDER, AZURE_STORAGE_CONNECTION_STRING, AZURE_STORAGE_CONTAINER_PUBLIC, AZURE_STORAGE_CONTAINER_PRIVATE | Lưu ảnh | local |
| DEFAULT_MERCHANT_ID | Merchant mặc định cho CSV | ID merchant đã tồn tại |

`core/middleware.py` đặt request ID, giới hạn theo IP, áp dụng các giới hạn chồng nhau và chỉ tin IP từ proxy đã khai báo. Django thiết lập CORS, response headers và bộ xử lý lỗi JSON. Log ứng dụng giữ mẫu URL thay vì thông tin người mua. Bộ đếm hiện dùng cache cục bộ theo tiến trình. [Sao lưu, checksum và khôi phục](migration/09-data.md).

## 3. Luồng nghiệp vụ

[Chín sơ đồ tuần tự và điểm vào mã nguồn](diagrams/flows.md). Khi checkout, Django kiểm tra tồn kho và lấy giá từ DB, ghi đơn, Payment và email chung transaction. Admin thay đổi trạng thái qua `transition`, ghi lịch sử và hoàn kho đúng một lần khi hủy. IPN đến sau hủy chuyển thanh toán sang `REFUND_PENDING` để quản trị xử lý thủ công. `processoutbox` lấy lease riêng và thử lại khi gửi lỗi.

## 4. Vai trò và phân quyền

Guest có thể xem catalog, tạo đơn và tra cứu bằng mã và liên hệ. User có thể truy cập hồ sơ, đơn và thông báo của mình. Admin dùng khóa quản trị hoặc tài khoản đã xác minh có role admin. NextAuth proxy chuyển header nội bộ và Django tra User theo ID. JWT HS256 có hạn 15 phút và role được tra lại qua DB. `HeaderAuthentication` kiểm tra khóa bằng `hmac.compare_digest`, từ chối khóa trống, yếu hoặc bị cấm. `IsAdminKey` và `IsInternalUser` áp dụng trong view. `notifications/views.py::scoped` kiểm chủ và kênh. `payments/ipn.py::verified` chỉ dùng khóa SePay.

[Ma trận phương thức, tuyến và vai trò](migration/01-plan.md) và [các khác biệt đã chốt](migration/divergences.md). Một số lệnh gọi trực tiếp từ trình duyệt cần kiểm thêm thông tin xác thực, đặc biệt ở Notifications và bulk upload.

## 5. Dữ liệu

Chín bảng nghiệp vụ gồm `User`, `CatalogEntry`, `Product`, `ProductVariant`, `Customer_order`, `customer_order_product`, `Payment`, `Message` và `Operation`. Django thêm `django_migrations`. MySQL đã xác nhận tổng 10 bảng. Ảnh nằm trong JSON sản phẩm, lịch sử trong JSON đơn, các dòng CSV trong JSON của Operation. Message tách kênh email và thông báo. Giá dùng số nguyên VND. User giữ đủ tám cột cho Prisma và bcrypt tương thích hai chiều với bcryptjs. [ERD](diagrams/architecture.md), [từ điển cột](diagrams/data-dictionary.md) và [nhập dữ liệu, seed, backup và restore](migration/09-data.md).

## 6. API và Postman

[OpenAPI 105 phương thức và tuyến](openapi.yaml) là danh mục URL, biến đường dẫn và vai trò. [Postman collection](../tests/api/craft3d.postman_collection.json) chứa request mẫu đọc hoặc ghi với dữ liệu thiếu. [Environment local](../tests/api/local.postman_environment.json) để trống khóa. [Khảo sát từng endpoint Express và tham số](migration/00-discovery.md) dùng cùng [ma trận quyền](migration/01-plan.md) để tra hợp đồng chi tiết. Với payload tạo hoặc cập nhật thành công, xem serializer và test tương ứng trong `tests/django/`.

| Nhóm | Thao tác mẫu | Kỳ vọng |
|---|---|---|
| Catalog | GET /api/search?query=Móc&format=paginated | 200, products và pagination |
| Auth | POST /api/auth/login với email và password | 200, access, tokenType, expiresIn và user |
| Đơn | POST /api/orders với fullName, email, phone, items và Idempotency-Key | 201, mã đơn và tổng tiền |
| Tra cứu | POST /api/orders/lookup với orderCode và phone | 200 hoặc 404 |
| Quản trị | PATCH /api/admin/orders/{id}/status với status | 200 hoặc 400 nếu chuyển sai |
| IPN | POST /api/payments/sepay/ipn với khóa cổng và dữ liệu giao dịch | 200 nếu hợp lệ hoặc replay, 400 nếu sai số tiền |
| CSV | POST /api/admin/bulk-upload multipart field file | 201, batchId và lỗi từng dòng |

Các mã chính gồm 400 cho dữ liệu thiếu hoặc sai, 401 cho thiếu xác thực, 403 cho thiếu quyền, 404 cho bản ghi không tồn tại, 409 cho xung đột và 429 cho quá giới hạn. Một số route cũ giữ mã riêng. Lỗi JSON thường có error và details. Xem hạn mức thực tại `GET /rate-limit-info`. Chạy Newman theo [báo cáo kiểm thử](test/10-verification.md).

## 7. Thiết kế hướng đối tượng

Model và service giữ nghiệp vụ, `APIView` điều phối và serializer hoặc hàm render xây dựng JSON. `OrderService` dùng `StockService` để xử lý kho trong cùng transaction. `PaymentProvider` và `StorageBackend` định nghĩa trách nhiệm chung cho các adapter. Worker tách claim khỏi gửi SMTP để giữ khóa ngắn. [Sơ đồ lớp](diagrams/architecture.md).

## 8. Kiểm thử

Xem [báo cáo](test/10-verification.md) và [kết quả từng probe](test/parity-probes.json). Newman qua 210 assertion cho 105 yêu cầu. Đối chiếu trước chuẩn hóa cuối ghi nhận 92/102 mã HTTP và 33/102 cả mã lẫn JSON trùng. Edge kiểm shop, đăng ký, Credentials và proxy đơn cá nhân. Các thao tác giỏ hàng, COD và quản trị qua UI, SePay sandbox thật, Google, Azure và SMTP thật cần thêm xác minh.

## 9. Phụ lục

[Ánh xạ Express → Django](migration/01-plan.md), [khác biệt hành vi](migration/divergences.md) và [kết quả bàn giao](migration/12-handoff.md). IPN là thông báo từ cổng thanh toán. Idempotency cho phép lặp yêu cầu mà không ghi thêm đơn. Lease cho phép worker giữ quyền xử lý tạm và thu hồi sau lỗi.
