# 02 · Có thể bảo vệ theo hướng OOP

**Đủ bằng chứng trong source và runtime.** Chọn OOP làm trục chính. Hai ví dụ dễ trình diễn là đa hình PaymentProvider và override Product.save. Dùng OrderService để giải thích transaction. Không cần đổi kiến trúc trước khi nộp. Đây là nhận định kỹ thuật, điểm còn phụ thuộc khả năng tự giải thích.

## MTV, MVC và phân lớp

Django REST Framework dùng URLconf, APIView, serializer, ORM và JSON renderer. Model gần với Model của MVC. APIView và điều phối service gần phần Controller. Phần hiển thị cuối do React/Next.js đảm nhiệm, serializer/renderer chỉ tạo biểu diễn dữ liệu. Không có template Django cho giao diện shop. Có thể mô tả là API phân lớp dùng thành phần của Django MTV và frontend tách riêng. Không nên tuyên bố backend tự triển khai đủ MVC cổ điển chỉ vì dùng Django.

`apps/catalog/queries.py` và `apps/orders/queries.py` gom truy vấn, tải quan hệ và dựng dict theo đối tượng đọc. Không có interface Repository độc lập. Một số view truy vấn ORM trực tiếp, ví dụ `accounts/auth_views.py:48` và `orders/administration.py:175–197`. `serializers.Serializer` kiểm đầu vào, `PublicUser` dùng ModelSerializer cho đầu ra. Quy tắc nghiệp vụ nằm cả trong model, hàm module và service class.

## Bằng chứng OOP theo call site

Đường dẫn dưới `backend/apps/` trừ khi ghi khác. Mỗi dòng có trích đoạn ngắn để tìm bằng Ctrl+F trong VS Code.

|Nguyên lý và tác giả|Class, method, dòng, trích đoạn|Dùng thật và lợi ích|Câu hỏi bảo vệ|
|---|---|---|---|
|Đóng gói, developer|`catalog/models.py:87–90 Product.save`, `if self.category.kind != "category" or self.merchant.kind != "merchant":`|`core/management/commands/seed_demo.py:27–40,63–74` gọi qua get_or_create/save. Giữ kiểm tra loại FK gần dữ liệu. QuerySet.update không gọi save|Nếu dùng bulk update thì điều gì bị bỏ qua?|
|Đóng gói danh tính|`core/authentication.py:12–23 Principal`, `@dataclass(frozen=True)` và `@property def is_admin(self)`|`lookup:36–52` tạo object, `core/permissions.py:12–13` đọc request.user.is_admin. Tách danh tính khỏi mật khẩu, gom quy tắc role|frozen ngăn gì, có tự xác thực không?|
|Trừu tượng hóa, developer|`payments/providers.py:11–13 PaymentProvider(ABC)`, `@abstractmethod def checkout(self, order)`|`checkout_session:62–66` cần hợp đồng chung. Không thể khởi tạo subclass thiếu method trừu tượng|Vì sao cho phép trả None?|
|Kế thừa và overriding|`payments/providers.py:16–18,21–54`, `class CodProvider(PaymentProvider)` và `SepayProvider.checkout`|COD trả None, SePay dựng form nếu đủ cấu hình. `tests/test_payments.py:18–27` gọi cả hai|Tên hàm giống nhau đã đủ chứng minh đa hình chưa?|
|Đa hình, developer|`providers.py:63–66`, `return provider.checkout(order)`|`orders/checkout.py:178` gọi checkout_session. Cùng call site chọn implementation theo instance. Vẫn có if để chọn class và kiểm configured|Muốn thêm provider phải sửa factory và chỗ nào nữa?|
|Abstraction và thay adapter|`core/storage.py:62–74 StorageBackend` khai báo `save`, `stream`, `exists`, `delete`. `LocalStorage:77–115` và `AzureBlobStorage:118–165` override|`storage:168–173` chọn cấu hình, `upload:182–183` gọi `adapter.save(key, data, TYPES[ext])`. `catalog/images.py:61` đọc stream. Test local thật, Azure chỉ mock|Tại sao caller không biết đường dẫn FS hay blob?|
|Constructor và composition|`core/storage.py:121–133 AzureBlobStorage.__init__`, `self.client = BlobServiceClient.from_connection_string(...)`|`storage():170` tạo adapter, `blob:134–139` dùng client được giữ trong instance. Có quan hệ “có một client”, phụ thuộc settings và SDK. `tests/test_images.py:82–94` thay client bằng mock|Đây có phải constructor injection không?|
|Composition nghiệp vụ và association|`orders/models.py:58–72 OrderItem`, `Order, models.CASCADE, related_name="products"`, Product PROTECT, variant SET_NULL|`orders/checkout.py:145–149` gắn line với order rồi bulk_create. Dòng phụ thuộc vòng đời đơn, sản phẩm tồn tại riêng. `notifications/templates.py:56` duyệt order.products.all()|Vì sao không xóa Product theo đơn?|
|Kế thừa model framework|`catalog/models.py:11–19,36–38,47,96`, `class Timestamped(models.Model)`, `abstract = True`, `super().save(*args, **kwargs)`|CatalogEntry, Product, ProductVariant và Message nhận timestamp chung. CatalogEntry.save điền category_name. User không kế thừa lớp này|Có bảng Timestamped không?|
|Override trong DRF|`core/authentication.py:55–61 HeaderAuthentication` và `accounts/tokens.py:46–49 JwtAuthentication` cùng override `authenticate` của BaseAuthentication|`backend/config/settings/base.py:101–123` đăng ký theo thứ tự. DRF gọi tự động trước permissions. Proxy và JWT đều trả Principal|Trả None khác raise AuthenticationFailed thế nào?|
|Class method và static method|`orders/checkout.py:24–36,75–92 StockService`, `def reserve(cls, items, actor)` và `cls.sync(...)`|OrderService gọi reserve ở dòng 145, `orders/administration.py:130–131` gọi restore. sync là static, reserve/restore nhận class, không có instance state|Vì sao dùng cls thay vì self?|
|Instance method, static helpers|`notifications/worker.py:19–22,54,102–109 OutboxWorker`, `row = self.claim(now())`|`notifications/management/commands/processoutbox.py:20–25` tạo worker rồi gọi process. claim và dispatch static. Tách khóa DB khỏi gửi SMTP|Worker có giữ khóa trong lúc gửi không?|

## Phân biệt abstraction và lớp gom hàm

- `OrderService.checkout` (`orders/checkout.py:103–192`) là static method có `@transaction.atomic`. `orders/views.py:42` sử dụng trực tiếp. Nó điều phối StockService, pricing, EmailOutboxService và provider. Đây là dependency giữa module/class, không có thuộc tính self.stock hay injection container.
- `EmailOutboxService.enqueue` (`notifications/outbox.py:7–24`) và `PaymentService.apply` (`payments/ipn.py:34–135`) đều static. Một được gọi lúc đặt và chuyển trạng thái, một ở `IPN.post:142–146` hoặc test. Không nói PaymentService chạy khi tạo COD. Dùng hàm module cũng có thể đáp ứng các vai trò này.
- Các lớp yêu cầu kiểm đều có call site hoặc đăng ký framework. Không thấy class mục tiêu chỉ để trưng bày. Azure và SePay có nhánh chạy theo cấu hình nhưng chưa kết nối ngoài. Không thấy Protocol hay DI container cần học thêm. `Principal` là value object, không phải User model. Encapsulation ở đây chủ yếu là gom quy tắc và giới hạn mutation, Python không bắt buộc private fields.

## Kỹ thuật Python nên trình diễn

```python
# orders/checkout.py, trong reserve
changed = ProductVariant.objects.filter(
    pk=variant.id, stock__gte=line.quantity
).update(stock=F("stock") - line.quantity)
```

`changed` là số dòng cập nhật. Điều kiện và phép trừ chạy trong DB, nên kiểm ngay `if not changed`. Trước đó code khóa hàng trong transaction. Nếu ném ValidationError, atomic bao ngoài rollback cả các dòng đã reserve.

```python
# orders/pricing.py, trong create_order
with transaction.atomic():
    order.save(force_insert=True)
```

Block con là savepoint khi đã ở trong checkout. Bắt IntegrityError bên ngoài block con, chỉ thử lại khi mã lỗi trùng và chưa hết số lần. Đây là ví dụ context manager dễ giải thích hơn việc học thuộc mô tả ACID.

|Kỹ thuật|Địa chỉ và điều nên giải thích|
|---|---|
|Khởi tạo và type hints|`orders/pricing.py:67–84,108–117` tạo instance OrderItem và Order trước khi ghi. `Principal \| None` cho phép khách. Type hint không thay validation|
|Comprehensions và generator|`orders/checkout.py:38–44` set loại trùng ID, dict tra nhanh. `pricing.py:89–99` sum generator tính tiền và dict chọn cột|
|Decorator|`accounts/auth_views.py:22` lru_cache cho dummy digest. `catalog/models.py:128–136` receiver pre_delete bỏ liên kết variant trong ảnh JSON|
|Exception|`accounts/passwords.py:14–21` xử lý bcrypt digest không hợp lệ. `notifications/worker.py:81–95` catch rộng nhưng lưu loại lỗi và lần thử. `core/exceptions.py:10–28` chuẩn hóa phản hồi|
|ORM|`catalog/queries.py:71–75` select_related FK bằng join, prefetch_related cho variants bằng query riêng. `orders/administration.py:175–197` Q, Sum, count|
|Validation|`orders/serializers.py:12–69` kiểm trường và toàn object. `accounts/serializers.py:8–19` allowlist đầu ra và chuẩn hóa email|
|Tổ chức module|Đọc urls → views → serializers → checkout/pricing → models → tests. Biết đâu là hàm tự viết và đâu là hook DRF|

**Chuẩn bị oral**. Ưu tiên provider, FK, reserve, transaction, worker và lỗi identity. Phần dễ nói sai là lease, concurrency, callback NextAuth, alias Prisma và IPN. Chỉ cần giải thích đầu vào, đầu ra, invariant và một ca lỗi. Không nhận là tự viết thuật toán MediaPipe, bcrypt hay cơ chế transaction của Django.
