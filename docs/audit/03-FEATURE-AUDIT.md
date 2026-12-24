# 03 · Kiểm toán tính năng và bằng chứng chạy mới

Mốc `4e7f051`. Chạy trong bản sao ngoài repo, MySQL riêng. **D** = Documentation (README, tài liệu bàn giao, migration, diagrams). **S** = Static source. **T** = Automated runtime test (CLI, ORM, HTTP, SMTP). **B** = Browser E2E (Edge headless). Mỗi kết luận chỉ bao phủ tình huống được ghi. Các script bổ sung do audit tạo ở bản sao tạm, không thuộc test suite của repo.

## Tài khoản, session và quyền

|Flow|Tuyến và dữ liệu|Kết quả mới|
|---|---|---|
|Đăng ký web|`frontend/app/register/page.tsx:113–136` → POST cùng origin `/api/register` → `app/api/register/route.ts:19–63` validate JSON, Zod, email chuẩn hóa, bcryptjs cost 14, nanoid, Prisma User role user → userId, điều hướng login|**VERIFIED PASS** B form A 200, gửi lại cùng dữ liệu qua request trong browser context 400. Logic này ở Node|
|Login web|`app/login/page.tsx:64–77` signIn credentials → NextAuth callback → `utils/authOptions.ts:15–47` Prisma findFirst, bcrypt.compare → callbacks jwt/session (103–171) → cookie và useSession|**VERIFIED PASS** B password sai 401, đúng 200 role user, reload vẫn thấy A, Header logout rồi session rỗng, B login, logout và A login lại|
|Auth API độc lập|`backend/config/urls.py:16–20` → `accounts/auth_views.py:32–71` AccountInput, Credentials, PublicUser → `services.save_account`, `passwords.py` bcrypt → User → `tokens.issue` HS256 900 giây|**VERIFIED PASS** T tạo B 201, A web đăng nhập Django 200, B Django đăng nhập Credentials 200. A/B me 200, admin/users 403. pytest kiểm sai password, role không tự nâng, hết hạn và thay role|
|Admin web|`middleware.ts:4–27`, `app/(dashboard)/layout.tsx:8–11` → requireAdmin → `api/admin/[...slug]/route.ts` → DRF HeaderAuthentication + IsAdminKey → Users.get hoặc ListOrders/Stats|**VERIFIED PASS** B guest /admin/orders về /login. A gọi proxy admin/users 403. Admin tạo qua save_account login 200, users có A, orders có mã COD. Thẻ số **MOCK / UI ONLY**|
|Đơn cá nhân|`app/orders/page.tsx` → `/api/my-orders` → getServerSession → x-internal-secret + x-user-id → `/api/orders/my-orders` → MyOrders.get → Order.filter theo chủ|**PARTIALLY WORKING** B guest checkout về login. Web đã login vẫn ghi đơn guest. T JWT A đọc đơn A 200, B 403 không kèm thông tin tra cứu. B lịch sử 0. Guest history 401|

**S**. NextAuth strategy jwt, maxAge 15 phút. `hooks/useSessionTimeout.ts:17–38` cũng gọi signOut khi không hoạt động. Không bấm refresh để tạo login event. Chưa chờ đủ timeout trình duyệt. Logout NextAuth xóa session web, không thu hồi JWT Django độc lập. Login web không gọi `/api/auth/login` của DRF. Cùng path prefix auth nhưng khác cổng. Django không đọc cookie NextAuth. HeaderAuthentication kiểm key server, lookup User khi có ID/email. JwtAuthentication đọc Bearer rồi tra role DB. Principal cung cấp is_admin. Khóa admin đứng riêng có thể đại diện dịch vụ, proxy web còn kiểm role session.

**Ảnh hưởng học thuật**. Không cần rewrite auth. Mở hai call site và một test liên thông. Chứng minh Python thực hiện API độc lập, phân quyền dữ liệu, checkout và DB. Trình bày rõ NextAuth vẫn kiểm password web.

## Catalog, giỏ, checkout và mail

- **Catalog VERIFIED PASS**. S/T/B `/shop` và Hero → productService.getBySlug → DRF Slug.get → Product/variants từ MySQL → tryOn và gallery. [05](05-VIRTUAL-TRY-ON.md) có ID, điều kiện, ảnh PNG và ca camera giả.
- **Cart PARTIALLY WORKING**. `SingleProductDynamicFields.tsx:176–228` → `frontend/types/cart.ts` tạo định danh từ product, variant, text, font, QR, image → `app/_zustand/store.ts:51–142,165–193,279–281` persist vào `keychain-cart-storage`. `components/modules/cart/index.tsx:17–35,118–122,224–230` và `QuantityInputCart.tsx:15–27` đọc, sửa và chuyển route checkout. Không có Cart ORM hay Django API lưu giỏ. Tạm tính lại từ price × amount, cộng ship giống ngưỡng backend.
- **COD PARTIALLY WORKING**. B đặt hai đơn web thật trong DB test, thành công phần mua. S/T đối chiếu giá, kho, payment, message, idempotency và rollback. Lỗi FK web, thiếu kiểm địa chỉ API và hết hàng không variant. [06](06-CHECKOUT-EMAIL-ADMIN.md) chứa số liệu trước/sau và đường gọi chi tiết.
- **Mail VERIFIED PASS** đến SMTP nội bộ. T xác minh nội dung hai thư qua Mailpit. **VERIFIED FAIL** cho link mở ở context mới, thiếu liên hệ. B nhập mã và email qua order-lookup thấy đơn. Không thử SMTP ngoài.
- **Admin statistics NOT IMPLEMENTED** đối với tracking. B và T đã kiểm Admin orders, thống kê đơn, users. Không thể chạy bài delta login trên implementation hiện tại.

### Nhật ký cart trên Edge

|Thao tác|Mong đợi và thực tế|
|---|---|
|Chọn 8 cm từ Try On, thêm hai lần|1 × 55.000 rồi 2 × 55.000, gộp thành 1 dòng|
|Thêm 6 cm và reload|2 dòng, 3 chiếc, subtotal 155.000, giữ nguyên sau reload|
|Tăng và giảm dòng 8 cm|210.000 rồi 155.000|
|Xóa 6 cm, xóa nốt dòng cuối|110.000 rồi 0, danh sách rỗng|
|A thêm 6 cm rồi logout, B login cùng profile, A login lại|Cả ba trạng thái còn giỏ 45.000. Không tách chủ, CART-01|
|Tiến hành đặt hàng|Giữ dòng 6 cm, server trả 45.000 + 30.000, UI clearCart sau 201|
|Thử bổ sung sau các đơn API|8 cm chỉ còn stock 2. Tăng 3 lần ở trang chi tiết rồi thêm, nhận 2 chiếc trị giá 110.000. Thêm sản phẩm giả thứ hai giá 10.000 được 2 dòng 120.000. Chỉ tạo fixture trong DB test|
|Kho ở server|Quantity 0 và vượt kho variant 400. Sản phẩm simple inStock=0 lại 201 ở service trong test có rollback, INV-01|

UI chặn giảm dưới 1, xóa bằng nút riêng. Store có `stock || Infinity` nên không lấy store làm nguồn quyết định cuối. Không có bằng chứng lỗi cho variant seed trong ca kiểm. Chuyển giỏ lên Django cần schema, endpoints, guest merge, ownership, sửa UI và test khoảng 8–14 giờ theo ước lượng audit. Giữ Zustand và xử lý đổi phiên trước.

## Đối chiếu kiểm thử

|Test|Previous Result (D)|Current Result|Evidence|Failure Reason|Impact|Required Fix|
|---|---|---|---|---|---|---|
|pip check, Ruff, Django check|Ruff/check qua|VERIFIED PASS|T không dependency lỗi, no issues|—|Native dùng được|Giữ lock|
|migrate, showmigrations, dry run, seed ×2|MySQL 8.0.43|VERIFIED PASS|T 8.0.46, 5 X, no changes, 10 bảng, 1 seed Product 3 variants|—|Schema chạy mới|Không tạo migration audit|
|pytest chung lần 1|50 ở 10-verification, 52 ở 13-feature-regression|VERIFIED FAIL|T 44 pass, 1 fail, 7 errors trong 3,91 s|Mode 1, tên bảng viết thường|Fixture lẫn nhau|QA-01|
|pytest từng ca bị ảnh hưởng|Không ghi|VERIFIED PASS|T 8/8 riêng DB sạch|Loại bỏ tồn dư|Không chứng minh suite chung|Chạy lại cùng suite|
|pytest chung lần 2|52|VERIFIED PASS|T 52 passed in 3.01s, MySQL 8.0.46 datadir mới mode 2|—|Gồm race, rollback, IPN giả, outbox, roles|Giữ mode từ init|
|TypeScript và build|README hướng dẫn|VERIFIED PASS|T tsc --noEmit exit 0, npm run build exit 0|Có cảnh báo hooks, localStorage Node|Không chặn build|Kiểm lại sau sửa|
|frontend-smoke.cjs|Edge session và proxy 200|VERIFIED PASS cho auth|B dev và build. /, /shop, register, login 200, guest admin về login. Next register 200, session đúng, proxy 200|hasSeedProduct false vì tên cũ, chỉ log|Không dùng cờ để đánh giá sản phẩm|QA-01|
|catalog-try-on.cjs|D mô tả PASS|VERIFIED PASS|B dev và build đều báo PASS, PNG kiểm trực quan riêng|Không webcam thật|Có fallback|Giữ assets|
|Bổ sung E2E COD|D chưa thử|PARTIALLY WORKING|B dev và build 201 + clear + confirmation, Admin thấy, history thiếu|Thiếu identity|P1|ORD-01|
|SMTP và retry|D chưa thử SMTP|VERIFIED PASS local|T FAILED rồi SENT, 2 thư web, không gửi ra ngoài|Đường dẫn cert tuyệt đối lỗi ở lần đầu|Cần worker và cert|MAIL-01|
|Newman với seed_demo|105/210 có fixture|VERIFIED FAIL|T 105 request, 189/210 assertions qua|ID cũ chưa nhập, 401/404|Không kết luận regression|Tách fixture|
|Newman cùng ID|105/210|VERIFIED PASS|T 105 request, 210/210, pending 0, failed 0|—|Kiểm status và JSON|Không coi là CRUD E2E|
|Express parity|92/102 mã, 33/102 mã + JSON|IMPLEMENTED BUT UNVERIFIED|D chỉ có kết quả cũ, không dựng legacy|Không cần cho COD|Không suy tương đương|Để sau nếu có dấu hiệu cụ thể|
|Docker Compose|D có hướng dẫn|BLOCKED|T CLI không tìm thấy|Máy thiếu công cụ|Native đã thay thế|Không bắt buộc Docker|

**Chi tiết chẩn đoán**. `@@lower_case_table_names=1`, introspection hiện đủ 10 bảng chữ thường nhưng `django_table_names(only_existing=True)` chỉ nhận customer_order_product. Trong transactional pytest, từ test_race[False] trở đi fixture trùng Móc khóa, test_parallel_ipn thấy hai Payment. Tách riêng từng case và chạy lại mode 2 xác nhận vấn đề dọn fixture, không suy rằng IPN tạo trùng tiền.

**Newman**. Lần hai dùng schema collectionaudit + Django 3003. Tạo tối thiểu demo-category, demo-merchant, demo-product slug moc-khoa-khac-ten, demo-variant, demo-user, demo-order mã MK-260120-ABCD và demo-batch theo URL Postman. Chỉ thay baseUrl trong memory, giữ nguyên assertions. Không import dữ liệu thật. `test_checkout_http` là hàm trong `backend/tests/test_checkout.py:100`. `test_role_boundaries.py`, `test_tokens.py`, `test_payments.py`, `test_outbox.py` nằm trong 52 test.

## Phần còn lại và giới hạn

- T có kiểm ảnh local, reset mock, CSV, tìm kiếm, thông báo, quyền và alias qua pytest. Azure SDK được mock. S `catalog/bulk.py` lưu batch bằng Operation, `notifications/views.py:45–54` scope owner/channel. B có 401 đường notifications lookup và lịch sử CSV khi mở Admin. Chưa submit CSV qua UI. Server actions và link wishlist còn sót, direct /wishlist trả 404.
- B dev có ERR_ABORTED hot-update khi chuyển trang, sai login 401 có chủ đích, INFO XNNPACK. B build có React #418 ở Admin, prefetch wishlist 404 và một số image bị hủy lúc navigation. Lượt automation build đầu dừng ở bước tăng số lượng khi 8 cm đã chạm tồn 2. Đã thử lại với 6 cm, xác nhận sau reload và COD. Không quy mọi aborted request thành lỗi nghiệp vụ.
- Không phát hiện broken import chặn startup trong checks/build/test. Không có file env thật, dump hay key riêng tracked theo rà soát tên và mẫu cơ bản. Không phải kiểm toán bảo mật đầy đủ. Kiểm riêng template cũ, khóa giả test, backup, uploads, screenshot, debug logs và cấu hình lab khi đóng gói. Không in env hay session. Không kiểm webcam thật, inbox ngoài, SePay thực, Google, Azure thực, restore hay cold start không mạng.
