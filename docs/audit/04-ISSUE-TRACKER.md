# 04 · Issue tracker cho phase sau

Ưu tiên theo buổi bảo vệ localhost. Mỗi mục ghi riêng loại bằng chứng. Ước lượng tính cả test tập trung, chưa cộng buổi tổng duyệt. Đường dẫn `apps/` dưới `backend/`, `app/` và `components/` dưới `frontend/`. Mọi cách sửa bên dưới đều là đề xuất.

## P0 · Thiếu yêu cầu bắt buộc

### ADM-01 · Dashboard, thống kê đăng ký và đăng nhập — NOT IMPLEMENTED / MOCK / UI ONLY

- **Tái hiện và bằng chứng**. Login Admin, mở `/admin` và `/admin/users`. Edge hiện 42 đơn mới và 318 khách, MySQL có 1 đơn và 4 tài khoản kể cả Admin. `app/(dashboard)/admin/page.tsx:27–51` còn ghi cứng 24, 76 và phần trăm. `apps/accounts/models.py:13–26`, migration `0001_initial.py:13–34`, `frontend/prisma/schema.prisma:272–286` và SHOW COLUMNS đều thiếu thời điểm tạo và event. Danh sách thật và API thống kê đơn vẫn chạy.
- **Kỳ vọng và nguyên nhân**. Đếm chính xác tổng, mới hôm nay, lượt login thành công, số người hôm nay và lần cuối. Chưa có dữ liệu nguồn hoặc pipeline từ Credentials và Django. Không thể suy từ số tài khoản.
- **Sửa tối thiểu**. Đọc [thiết kế và baseline](06-CHECKOUT-EMAIL-ADMIN.md). Thêm migration additive, đồng bộ Prisma, ghi login ở đúng một điểm mỗi flow, API aggregate có quyền Admin và thay thẻ tĩnh. Phạm vi gồm model trên, `apps/accounts/{auth_views,views,urls}.py`, `frontend/utils/authOptions.ts`, `app/api/register/route.ts`, dashboard và tests.
- **Phụ thuộc, công và rủi ro**. DB mới có backup, thống nhất phạm vi Admin, timezone, hai đường ghi User. 7–9 giờ. Rủi ro gán ngày giả cho tài khoản cũ, ghi trùng refresh, lệch Prisma, hỏng login nếu lỗi ghi event.
- **Nghiệm thu**. Baseline sau Admin. A/B mới, 3+1 thành công, 1 sai, refresh và retry → +2 tài khoản, +2 mới, +4 lượt, +2 unique, last đúng. Guest 401, khách 403, Admin 200. Không còn thẻ số giả.

## P0 · Cấu hình trên máy sạch

### ENV-01 · Chưa thể demo ngay từ checkout — BLOCKED trên bản gốc, VERIFIED PASS trong bản sao

- **Tái hiện**. Kiểm `Get-Command docker,mysqld` và file local. Thiếu Docker CLI, MySQL trên PATH, venv, node_modules và file env app. `frontend/utils/db.ts:5–11` yêu cầu DATABASE_URL. `app/api/admin/[...slug]/route.ts:39–45` và `app/api/my-orders/route.ts:19–24` cần secret. Template frontend không liệt kê đủ cấu hình proxy. Không chạy app vào DB chưa xác định.
- **Mong đợi → thực tế**. Có thể reboot rồi mở đủ dịch vụ. Repo nguyên trạng thiếu môi trường. Native đã chạy với MySQL portable + venv + npm riêng. Đây là công chuẩn bị máy, không phải lỗi Django.
- **Cách xử lý**. [Runbook 07](07-LOCAL-SETUP-AND-DEMO.md), dùng schema mới, cấu hình server-side tách khóa, Prisma generate, migrate/seed. Tác động cấu hình riêng và tài liệu, không sửa source. Phụ thuộc mạng lúc cài, cổng trống. 1–2 giờ. Rủi ro trỏ nhầm DB hoặc chiếu secret.
- **Nghiệm thu**. Khởi động lại đúng datadir, health 200, đăng ký, login, Admin users và my-orders hoạt động. Không dùng db push.

### MAIL-01 · Email chỉ ở DB hoặc mock nếu bỏ qua startup — PARTIALLY WORKING

- **Tái hiện**. Chạy COD theo startup mặc định, truy vấn Message. `docker-compose.yml:1–43` không có worker, `backend/config/settings/base.py:108–120` mặc định locmem. Không worker → PENDING. Chạy mock → SENT trong DB, Mailpit không có thư mới. SMTP 1025 cũng đòi STARTTLS.
- **Kỳ vọng → thực tế**. Cần xem được nội dung gửi. Đã nhận 1 thư ở Mailpit sau retry khi đặt đúng cert tương đối. Trước đó FAILED với SSLCertVerificationError do đường dẫn tuyệt đối trong môi trường này. Đơn vẫn còn.
- **Xử lý và file**. Terminal riêng `apps/notifications/management/commands/processoutbox.py:15–28`, biến process và Mailpit TLS theo 07. Không cần sửa app để demo. Phụ thuộc ENV-01, chứng chỉ local. 30–60 phút. Tránh gửi nhầm hàng đợi cũ, không bật relay, không tắt xác thực TLS.
- **Nghiệm thu**. Một checkout mới → 1 Message đúng mã → SENT và thấy đúng 1 thư ở UI 8025. Đợt tiếp theo xử lý 0. Tách mock khỏi SMTP.

## P1 · Lỗi đã xác nhận

### ORD-01 · Đơn của khách đã login bị lưu guest — VERIFIED FAIL

- **Tái hiện**. Login A, chọn 6 cm, COD, mở `/orders`. Đơn MK-261224-P8WM trả 201 và Admin có đơn, `Customer_order.userId=NULL`, `/api/my-orders` 200 với 0 đơn. A phải thấy đơn của mình. Đơn tạo riêng bằng JWT A hiện đúng, B không thấy.
- **Nguyên nhân**. `app/checkout/page.tsx:162–193` → `frontend/services/apiService.ts:88–93` → `frontend/lib/api.ts:19–59` đi thẳng cổng 3001. `apps/orders/views.py:30–58` nhận actor rỗng, `pricing.py:101` gán NULL theo D08. Đồng thời không có notification theo chủ.
- **Sửa tối thiểu**. Proxy POST cùng origin qua Next server như `app/api/my-orders/route.ts:8–39`, lấy uid từ getServerSession, giữ key, status và replay header, chỉ gửi internal secret server-side. Chỉnh client gọi đúng proxy. Giữ guest API theo hợp đồng, không ghép đơn cũ bằng email.
- **Phụ thuộc và rủi ro**. ENV-01, 2–3 giờ. Mất idempotency hoặc để client chọn uid, thay đổi nhánh SePay. **Nghiệm thu**. A tạo 1 đơn có FK và 1 mail, refresh còn đơn, B không thấy, replay không trừ thêm kho, guest API không tin userId.

### INV-01 · Sản phẩm không có variant hết hàng vẫn được nhận — VERIFIED FAIL

- **Tái hiện**. Tạo fixture active, giá 10.000, inStock=0, không variant. Gọi `OrderService.checkout` quantity=1 trong transaction test rồi rollback. Nhận 201 tổng 40.000 thay vì từ chối. Đây là test service, UI có chặn. Không ảnh hưởng SKU seed có variant.
- **Nguyên nhân và sửa**. `apps/orders/checkout.py:53–76` chỉ đưa kiểm tồn vào nhánh variant, `pricing.py:64–66` lấy giá Product. Khi không có variant bán được, kiểm in_stock và phân biệt sản phẩm đơn với sản phẩm có mọi variant inactive. Không coi cờ inStock là số lượng.
- **Phạm vi**. checkout.py và `backend/tests/test_checkout.py`. Phụ thuộc quy ước sản phẩm đơn. 1–1,5 giờ. Rủi ro chặn preorder 10 cm. **Nghiệm thu**. Simple hết hàng trả 400, không tạo bản ghi, simple còn hàng được mua, inactive không lách yêu cầu variant, race và preorder vẫn qua.

### VAL-01 · COD thiếu địa chỉ vẫn tạo đơn qua API — VERIFIED FAIL theo nghiệp vụ giao hàng

- **Tái hiện**. Bỏ province và mọi trường địa chỉ khỏi POST COD có tên, phone, email và variant hợp lệ. API 201. Web từ chối ô trống. Cần đủ dữ liệu giao hàng. `apps/orders/serializers.py:31–68` cho optional và ghép chuỗi rỗng. `app/checkout/page.tsx:97–123` kiểm khác.
- **Sửa tối thiểu**. Thống nhất địa chỉ giao hàng tối thiểu, giữ alias `adress` cũ, kiểm phone theo số chữ số. Cập nhật serializer và fixtures checkout. 1–2 giờ. Phụ thuộc chốt hợp đồng vì test hiện dùng đơn thiếu địa chỉ, rủi ro phá test cũ.
- **Nghiệm thu**. Dữ liệu thiếu trả 400 trước reserve, không đổi kho. Địa chỉ hợp lệ từ web và alias hợp lệ vẫn 201.

### MAIL-02 · Link xem đơn từ hộp thư mới báo lỗi — VERIFIED FAIL

- **Tái hiện**. Mở URL trong email ở context sạch. `GET /api/orders/MK-261224-P8WM` trả 403, UI báo không tìm thấy. Vào `/order-lookup` nhập mã và email thì thấy đơn. Mong đợi có bước xác minh liên hệ ngay từ link.
- **Nguyên nhân và sửa**. `apps/notifications/templates.py:59` trỏ confirmation không kèm liên hệ. `app/order-confirmation/[orderCode]/page.tsx:59–67,153–166` dựa sessionStorage. `apps/orders/views.py:103–107` kiểm quyền đúng. Đổi đích email sang `/order-lookup?code=...`, đã hỗ trợ ở `app/order-lookup/page.tsx:45–49`. Không nhúng email vào URL.
- **Phụ thuộc và rủi ro**. URL frontend đúng, 0,5–1 giờ. Không hạ điều kiện đọc đơn. **Nghiệm thu**. Tab mới thấy mã đã điền, nhập đúng liên hệ xem được, sai bị từ chối, confirmation sau COD vẫn chạy.

### CART-01 · Giỏ dùng chung khi đổi tài khoản — VERIFIED FAIL về tách dữ liệu

- **Tái hiện**. A thêm 6 cm, logout, B login trên cùng profile. Guest và B đều còn dòng 45.000, A login lại cũng thấy. Kỳ vọng khách sau không nhận hàng và nội dung tùy chỉnh của khách trước.
- **Nguyên nhân và sửa**. `app/_zustand/store.ts:51–60,279–281` có một khóa persisted, `components/Header.tsx:22–24` và `HeaderTop.tsx:12–14` chỉ signOut. Chốt quy tắc guest, xóa giỏ khi kết thúc phiên hoặc phân vùng theo uid, bao gồm timeout. Không cần Cart table.
- **Phụ thuộc và rủi ro**. NextAuth, 1–2 giờ. Dễ mất giỏ guest lúc login. **Nghiệm thu**. Giỏ guest sang checkout được giữ theo quy ước, refresh cùng chủ ổn định, đổi A/B không lẫn, COD chỉ xóa giỏ đang dùng.

## P2 · Ngoài đường demo chính và sai lệch kiểm thử

### INT-01 · Notifications và lịch sử CSV đi thẳng API — VERIFIED FAIL cho GET, POST CSV chưa kiểm

- Admin mở dashboard/users/orders, Edge ghi 401 `/api/users/email/…`. Mở `/admin/bulk-upload` ghi 401 `/api/bulk-upload`. Kỳ vọng tải đúng dữ liệu theo quyền. Danh sách users và đơn qua proxy vẫn 200.
- `frontend/hooks/useNotifications.ts:38,216`, `frontend/lib/notification-api.ts:26–44`, `components/BulkUploadHistory.tsx:54,84`, `app/(dashboard)/admin/bulk-upload/page.tsx:98` thiếu chuyển danh tính. `apps/catalog/bulk.py:195,207` kiểm IsAdminKey. Proxy chung `app/api/admin/[...slug]/route.ts:75–106` đọc JSON, không chuyển multipart nguyên dạng.
- Tách proxy theo scope, dùng session ID, giữ multipart cho upload. Sau ORD-01, 2–4 giờ. Rủi ro lẫn chủ và mất file. **Nghiệm thu**. Admin đọc batch 200, upload fixture có quyền thành công, khách bị chặn, thông báo chỉ hiện của mình. Hoãn nếu không trình bày.

### QA-01 · pytest native và fixture Newman — VERIFIED FAIL ở cấu hình ban đầu, VERIFIED PASS khi tách đúng

- MySQL Windows case mode 1 → pytest 44 pass, 7 lỗi trùng categoryName và 1 Payment.MultipleObjectsReturned. `backend/tests/test_checkout.py:18–46`, `test_payments.py:69–115` dùng transactional DB, `apps/catalog/models.py:40–44` và `orders/models.py:116–117` dùng tên mixed case. Introspection chỉ nhận 1 bảng để flush. Datadir test mới mode 2 → **52/52**. Không đổi mode trên DB cũ.
- `docs/api/run-collection.cjs:1–12` với seed_demo đơn thuần → 21/210 assertion fail. Collection yêu cầu demo-user, demo-order, demo-product, demo-batch cùng ID cũ. Tạo fixture riêng và chạy cùng collection → 210/210. `docs/api/frontend-smoke.cjs:8–10` còn tìm “Móc khóa khắc tên”, cờ false dù trang chuẩn hoạt động.
- Sửa hướng dẫn, thêm fixture test độc lập, assert theo slug hiện tại. Xem `apps/core/management/commands/seed_demo.py:19–56`. 1–2 giờ, phụ thuộc instance mới. Rủi ro ghi nhầm DB demo. **Nghiệm thu**. Hai lượt suite độc lập xanh và smoke kiểm được sản phẩm thật.

### UI-01 · Liên kết wishlist và prefetch — VERIFIED FAIL

- Trên bản build, mở shop và đi theo liên kết trái tim. Edge báo nhiều lần 404 /wishlist khi prefetch, điều hướng trực tiếp cũng 404. Mong đợi trang có nội dung hoặc bỏ liên kết. `components/HeartElement.tsx:11` có href nhưng thiếu app/wishlist/page.tsx.
- Ẩn liên kết nếu chưa hỗ trợ, không tạo API trong đợt gấp. Phụ thuộc LEG-01, 15–30 phút. Rủi ro thay đổi đường vào wishlist cũ. Nghiệm thu không còn link chết hoặc prefetch 404.

### UI-02 · React #418 khi mở Admin ở bản build — PARTIALLY WORKING

- Login Admin qua Next start rồi điều hướng /admin → /admin/users → /admin/orders. Edge phát pageerror React #418 tại /admin. Kỳ vọng không có lỗi. Danh sách và API vẫn hiển thị. Chưa xác định component gây sai khác HTML. Điểm kiểm tra là `app/layout.tsx:23–35`, `app/(dashboard)/admin/page.tsx:8–52` và `components/Header.tsx:78–119`.
- So sánh HTML server và lần render client đầu với cùng session trong dev. Chỉ xử lý nơi gây lệch sau khi tái hiện, tránh tắt cảnh báo toàn cục. 0,5–1 giờ chẩn đoán, chưa ước lượng sửa sâu. Phụ thuộc build và account admin. Rủi ro đổi logic session. Nghiệm thu 3 lượt không còn #418, proxy vẫn 200 đúng quyền.

## P3 · Rủi ro chưa xác minh

### LEG-01 · Wishlist và đường dẫn cũ — IMPLEMENTED BUT UNVERIFIED phía gọi, NOT IMPLEMENTED phía route Django

- `frontend/app/actions/index.ts:6–10`, `components/modules/wishlist/index.tsx:18,42` còn gọi wishlist. `backend/config/urls.py:10–26` không include. `apps/core/management/commands/import_legacy.py:226` chỉ archive. Dự kiến 404 nếu nhánh đó được kích hoạt. Chưa tái hiện thao tác trực tiếp. `00-discovery.md` đã loại wishlist.
- Sau deadline xác nhận có cần wishlist server bằng cách theo dõi Network khi bấm yêu thích. Nếu chỉ lưu local thì bỏ lời gọi thừa, nếu cần đồng bộ thì thiết kế riêng. Ước 0,5–1 giờ để phân loại và xử lý caller cũ, chưa bao gồm API mới. Phụ thuộc quyết định phạm vi. Rủi ro mất danh sách local. **Nghiệm thu**. Không gọi route không tồn tại và không ảnh hưởng giỏ.

Camera vật lý, SMTP ngoài, Docker, OAuth, Azure và thanh toán thật chưa kiểm. Không xếp thành bug. Không cần đổi framework hay đưa MediaPipe vào Python.
