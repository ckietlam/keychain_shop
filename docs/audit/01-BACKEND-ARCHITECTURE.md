# 01 · Kiến trúc thực tế của Craft3D

**Mốc** `main` · `4e7f0512817bfcebc2c89bbffb23c858caa9a415`. Workspace `E:\Test\Test Game\keychain_shop`. Không tìm thấy AGENTS.md. Lúc bắt đầu không có diff staged/unstaged hoặc untracked. Kiểm kê 447 file tracked, gồm backend 115, frontend 193, legacy 105, docs 27 và 7 file khác. Có .git, .github, frontend/public và lockfiles. Không có node_modules, .venv, .next, build/dist hay env thật ở hai app lúc nhận repo. Không đọc từng dependency.

## Bản đồ runtime

Trạng thái gắn với khả năng ghi trong từng dòng. Các route phụ có ngoại lệ ở [03](03-FEATURE-AUDIT.md).

|Module|Technology|Responsibility|Entry Point|Runtime Dependency|Python Ownership|Status|
|---|---|---|---|---|---|---|
|Storefront|Next 15.5.3, React 18|SSR, UI, session, proxy|frontend/app/layout.tsx, page.tsx|Node, API, Prisma|Không|VERIFIED PASS|
|Website account|NextAuth Credentials, bcryptjs, Prisma 6.16.1|Tạo User, kiểm mật khẩu, session|app/api/register/route.ts, app/api/auth/[...nextauth]/route.ts, utils/authOptions.ts|Node, MySQL|Chia sẻ bảng|VERIFIED PASS|
|Giỏ|Zustand persist|Dòng hàng, tùy chỉnh và tổng tạm|frontend/app/_zustand/store.ts|Browser localStorage|Chỉ kiểm lại lúc checkout|PARTIALLY WORKING|
|Try On|Canvas, MediaPipe, WASM|Ghép ảnh và export|components/ProductDetailClient.tsx|Browser, assets local|Cấu hình từ slug|VERIFIED PASS|
|Django API|Django 5.2.20, DRF 3.18.3|Điều phối và schema|backend/manage.py, config/urls.py, config/wsgi.py, asgi.py|Python, mysqlclient|Toàn bộ API cổng 3001|VERIFIED PASS|
|core|Middleware, DRF, storage|Headers, permission, lỗi JSON, upload, seed, Operation|apps/core/middleware.py, authentication.py, storage.py|Cache process, FS, DB|Có|VERIFIED PASS local|
|accounts|DRF, PyJWT, bcrypt|API register/login/me, quản lý user và reset|accounts/auth_views.py, views.py|User, secret, mail|Có trên API độc lập|VERIFIED PASS cho auth|
|catalog|ORM, serializers, queries|Product, category/merchant, variant, giá và ảnh JSON, CSV|catalog/urls.py, views.py, images.py, bulk.py|DB, storage|Có|VERIFIED PASS catalog, CSV UI lỗi|
|orders|ORM, atomic|COD, giá, kho, tra cứu, Admin, sửa dòng|orders/views.py, checkout.py, pricing.py, administration.py, line_edits.py|DB|Có|PARTIALLY WORKING|
|payments|ABC, provider, IPN|Tạo checkoutSession, xử lý sự kiện|payments/providers.py, views.py, ipn.py|COD local, SePay tùy chọn|Có, Payment nằm ở orders|VERIFIED PASS COD, ngoài chưa thử|
|notifications|Worker, SMTP|Thông báo và outbox|notifications/views.py, outbox.py, worker.py, processoutbox|DB, process riêng, SMTP|Có|VERIFIED PASS mail local, UI thông báo lỗi|
|Dashboard|Next.js + proxy|Users, đơn, thẻ tổng quan|app/(dashboard)/admin/page.tsx|Session Admin|API danh sách và thống kê đơn|MOCK / UI ONLY cho thẻ|
|DB|MySQL 8.0.46, utf8mb4|9 bảng ứng dụng, 1 bảng migrations|backend/apps/*/migrations/0001_initial.py|MySQL native hoặc container|Django sở hữu DDL|VERIFIED PASS native|
|Express cũ|Node/Express, Prisma|Đối chiếu lịch sử|legacy/express-server/app.js|Môi trường riêng|Không|IMPLEMENTED BUT UNVERIFIED|

## Sơ đồ triển khai logic

```mermaid
flowchart LR
  B[Browser] --> N[Next.js 3000]
  B --> C[Zustand và localStorage]
  B --> V[Canvas và MediaPipe local]
  N --> A[NextAuth và register]
  A --> P[Prisma User]
  P --> D[(MySQL 33306)]
  N -->|SSR slug| R[DRF 3001]
  N -->|Proxy admin và my-orders| H[HeaderAuthentication]
  H --> R
  B -->|POST orders trực tiếp| R
  T[API client] -->|Bearer| J[JwtAuthentication]
  J --> R
  R --> S[Services và query functions]
  S --> D
  S --> F[LocalStorage hoặc Azure tùy chọn]
  W[processoutbox] --> D
  W --> M[Mailpit hoặc SMTP]
  G[SePay tùy chọn] -->|IPN| R
```

`manage.py` mặc định dev, `base.py:12–52,99–125` khai báo sáu app, MySQL read committed, timezone Asia/Ho_Chi_Minh, USE_TZ, renderer và authentication. `http_policy` kiểm giới hạn theo IP và request ID. DRF chọn authentication, permission, APIView và validation theo route. `core/renderers.py:9–21` dùng PrismaJSONRenderer để tương thích định dạng, không gọi Prisma từ Python. Không có Django Admin site hoặc template HTML cho storefront.

## ERD logic

```mermaid
erDiagram
  User |o--o{ Customer_order : owns
  User |o--o{ Message : receives
  CatalogEntry ||--o{ Product : category
  CatalogEntry ||--o{ Product : merchant
  Product ||--o{ ProductVariant : variants
  Product ||--o{ customer_order_product : purchased
  ProductVariant |o--o{ customer_order_product : selected
  Customer_order ||--o{ customer_order_product : lines
  Customer_order ||--o{ Payment : payments
  Customer_order |o..o{ Message : orderId_logical
  Customer_order |o..o{ Operation : orderId_logical
  User {
    string id PK
    string email UK
    string role
  }
  Product {
    string id PK
    string slug UK
    json images
    int price
  }
  ProductVariant {
    string id PK
    string sku UK
    int stock
    int price
  }
  Customer_order {
    string id PK
    string orderCode UK
    string userId FK
    int total
    json history
  }
  Operation {
    string id PK
    string kind
    string key
    json data
  }
  Message {
    string id PK
    string channel
    string idempotencyKey UK
    string status
  }
```

Nét đứt biểu thị liên kết bằng chuỗi, không có FK DB. `User` xóa → order.user hoặc message.user có thể NULL. `OrderItem` có FK tới Order CASCADE, Product PROTECT, ProductVariant SET_NULL. Snapshot vẫn giữ giá và thuộc tính lúc mua. `CatalogEntry` có khóa nội bộ và unique (kind, source_id), cho phép ID ngoài trùng giữa hai loại. `Operation` unique (kind,key) dùng cho batch và replay. Ảnh, lịch sử, batch items là JSON. Không có Cart, LoginHistory, bảng Image, Event hay EmailOutbox độc lập ở schema Django. Tên vật lý có thể viết thường trên Windows.

## Class và dependency

```mermaid
classDiagram
  BaseAuthentication <|-- HeaderAuthentication
  BaseAuthentication <|-- JwtAuthentication
  HeaderAuthentication ..> Principal
  JwtAuthentication ..> Principal
  APIView <|-- Checkout
  Checkout ..> OrderService
  OrderService ..> OrderInput
  OrderService ..> StockService
  OrderService ..> EmailOutboxService
  OrderService ..> PaymentProvider : checkout_session
  PaymentProvider <|-- CodProvider
  PaymentProvider <|-- SepayProvider
  StorageBackend <|-- LocalStorage
  StorageBackend <|-- AzureBlobStorage
  PaymentService ..> EmailOutboxService
  EmailOutboxService ..> Message
  OutboxWorker ..> Message
  Order "1" *-- "0..*" OrderItem
```

## Ranh giới cần giải thích

- `frontend/utils/db.ts` khởi tạo PrismaClient. Tìm call site thực tế thấy `prisma.user` trong register và authOptions (kể cả nhánh OAuth tùy chọn). Login web và register web không đi qua Django. `frontend/middleware.ts` chỉ match admin. `app/api/admin/[...slug]/route.ts` kiểm session, role và origin khi ghi rồi chuyển x-admin-key cùng ID/email. `app/api/my-orders/route.ts` dùng internal secret + ID. Luồng checkout trực tiếp là lỗ hổng tích hợp ORD-01.
- `app/api/admin/main-image` và `app/api/customer-images` có proxy riêng. `app/actions/index.ts:6–10` có server action wishlist cũ. Không có bằng chứng tính lại giá hoặc trừ kho bằng Prisma. Prisma schema còn nhiều model Express. Chỉ generate client, không sync DDL ngược từ file này.
- `backend/requirements/{base.txt,dev.txt,dev.lock,prod.txt}` thay cho requirements.txt ở root. Có pytest.ini, ruff.toml, không có pyproject.toml. Dockerfile build wheel Python 3.12, Makefile chỉ là lối gọi Compose. Default Compose `craft3d-migration` gồm db và backend, volume craft_data, bind backend và frontend/public/uploads, không khai báo container_name, frontend hay worker. Các profile parity, restore, test có DB riêng. Không khởi động Compose.
- Commands gồm createadmin/listusers/makeadmin, seed_demo/import_legacy, backup_database/restore_database và processoutbox. `backup_database` cần mariadb-dump, restore có guard riêng. Native MySQL portable không tự kèm công cụ MariaDB. Không chạy import, backup hoặc restore vào dữ liệu gốc.

## Đối chiếu tài liệu

|Nguồn|Kết luận đối chiếu|
|---|---|
|README, BACKEND_DOCUMENTATION, 12-handoff, diagrams/architecture, flows, data-dictionary|Đúng vai trò hai runtime và 9+1 bảng. Chưa phải hướng dẫn đủ cho SMTP và proxy trên máy mới. Tài liệu nói Node 22, Python 3.12. Phiên này thử Node 26 và Python 3.13|
|00-discovery, 01-plan|102 phương thức Express cũ và thêm 3 auth Django. Mapping là kế hoạch. Ví dụ core/idempotency.py và tests/legacy không tồn tại như bảng, code hiện ở orders/checkout.py và backend/tests|
|09-data|ID snapshot cũ khác seed. Event, Wishlist và audit log archive theo import_legacy.py:226. Không tái chứng thực restore|
|10-verification, 13-feature-regression|Các số 50 rồi 52, 210 assertions là lịch sử. Xem [bảng chạy mới](03-FEATURE-AUDIT.md)|
|divergences D01–D13|Giữ thay đổi giới hạn, phân quyền, lọc giá vốn, guest checkout, owner, sửa dòng, IPN, outbox. D08 giải thích API bỏ userId tự khai. UI chưa cung cấp identity đúng là vấn đề riêng|
|docs/api/openapi.yaml và Postman|OpenAPI 3.1 dạng JSON hợp lệ, đếm 105 method/path. Collection 26 Guest, 13 User, 66 Admin. Phần lớn ca ghi dùng input thiếu. Không phải bằng chứng mọi tính năng chạy qua UI|
