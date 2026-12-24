# 09 · Ôn bảo vệ Python theo source hiện tại

Mốc `4e7f051`. Học bằng cách mở file trong VS Code, Ctrl+P và thêm `:số_dòng`. Sau phase sửa phải cập nhật call site, schema và kết quả thực tế. Không trình bày đề xuất LoginHistory như tính năng đã có.

## Bài nói mở đầu 45 giây

Craft3D bán móc khóa có kích thước và nội dung tùy chỉnh. Trình duyệt chạy giao diện Next.js, giỏ Zustand và phần ướm ảnh. NextAuth xử lý phiên website, Prisma truy cập bảng User chung. Python dùng Django REST Framework và Django ORM trên MySQL. Em sẽ minh họa bằng cách chọn một variant, gửi số lượng, xem Python kiểm tra, lấy giá từ DB, khóa kho, tạo đơn COD và xếp thư xác nhận trong một transaction. Sau đó em chạy worker để xem thư trong Mailpit và đối chiếu mã đơn ở trang Admin.

## Lộ trình mở file

|Thứ tự|File, tính từ backend|Câu cần tự trả lời trước khi đi tiếp|
|---|---|---|
|1|manage.py, config/settings/base.py, config/urls.py|Ai chọn settings? API ở đâu? Có những app nào?|
|2|apps/accounts/models.py, catalog/models.py, orders/models.py|User khác Principal thế nào? FK, price, stock, orderCode ở đâu?|
|3|apps/catalog/urls.py:9, views.py:150, queries.py:54|Vì sao đúng ảnh mới có tryOn?|
|4|apps/core/authentication.py:12–94, permissions.py, accounts/auth_views.py:32–71, tokens.py:31–75|DRF biết người gọi bằng gì?|
|5|apps/orders/urls.py:15, views.py:22–58, serializers.py:12–69|API nhận gì, từ chối gì, lấy key ở đâu?|
|6|apps/orders/checkout.py:24–92 và 103–192|Ai giữ transaction? Khi nào trừ kho? Replay đi nhánh nào?|
|7|apps/orders/pricing.py:17–121, core/models.py|Giá cuối và mã đơn sinh thế nào? Operation lưu gì?|
|8|apps/payments/providers.py:11–66, orders/administration.py:105–197|Đa hình ở đâu? Lúc nào COD mới tính doanh thu?|
|9|apps/notifications/models.py, outbox.py, templates.py, worker.py, management/commands/processoutbox.py|Khi nào email được ghi và khi nào được gửi?|
|10|tests/test_checkout.py, test_tokens.py, test_role_boundaries.py, test_outbox.py|Nếu bị hỏi “làm sao biết”, mở test nào?|

Mở thêm phía frontend đúng lúc cần nối luồng. `app/api/register/route.ts` và `utils/authOptions.ts` cho login. `services/apiService.ts`, `lib/api.ts` và `app/api/my-orders/route.ts` cho chỗ đứt identity. `components/KeychainTryOn.tsx` cho camera. `app/(dashboard)/admin/page.tsx` cho thẻ tĩnh.

## Lần theo hai request

**Đọc sản phẩm.** Chọn `/product/moc-khoa-ten-cua-ban`. Next gọi GET `/api/slugs/moc-khoa-ten-cua-ban`. URLconf đưa slug vào Slug.get. `products()` dựng QuerySet. `get_object_or_404` thực thi tìm bản ghi. `product_data` tải category, ảnh và variants, đóng gói dict. Slug.get bổ sung cấu hình nếu ảnh đúng. DRF render JSON. React đọc tryOn để hiện nút, MediaPipe xử lý tay tại máy.

**Đặt một chiếc 6 cm.** Xem network POST orders. Browser gửi productId, variantId, quantity và liên hệ. DRF chạy authentication trước permission, rồi Checkout.post. OrderService.checkout tạo OrderInput, lấy validated_data. Operation đứng trước reserve để chặn replay. StockService khóa, snapshot đọc 45.000 từ DB. create_order cộng 30.000. Ghi Order và OrderItem, Payment PENDING, Message và kết quả Operation. Thoát atomic thành công rồi response 201. UI xóa giỏ, lưu email tab hiện tại, chuyển confirmation. Worker lấy email sau commit. Đơn web hiện có userId NULL. Hãy biết giải thích nguyên nhân này.

## 20 câu có thể được hỏi

**1. Vì sao đây là đồ án Python dù giao diện Next.js?**

Python giữ schema, viết truy vấn, kiểm đơn, giá, tồn kho, transaction, thanh toán, thông báo, quyền API và worker. Đăng nhập Credentials trên web vẫn là Node. Mở `OrderService.checkout` và test rollback làm bằng chứng.

**2. Đây có phải MVC không?**

Có thể ánh xạ Model vào ORM, điều phối vào URLconf, APIView và service, hiển thị vào React. Django thường được gọi là MTV. Ở đây Django trả JSON, UI nằm ngoài Django. Em chọn bảo vệ theo OOP.

**3. Đóng gói nằm ở đâu?**

`Product.save` kiểm category và merchant trước khi lưu. `Principal.is_admin` gom kiểm tra role. Điều này tránh chép cùng điều kiện ở caller. Không nói mọi cách ghi đều qua save, vì update trực tiếp có thể bỏ qua.

**4. Tính trừu tượng khác kế thừa thế nào?**

`PaymentProvider(ABC)` định nghĩa trách nhiệm checkout. CodProvider và SepayProvider kế thừa để cung cấp hành vi cụ thể. Nếu thiếu implementation abstract method thì Python không cho khởi tạo lớp còn trừu tượng.

**5. Chỉ ra đa hình ở một dòng.**

Mở `payments/providers.py:66`, `return provider.checkout(order)`. Biến provider có thể trỏ hai đối tượng. COD trả None. SePay tạo thông tin gửi gateway khi cấu hình hợp lệ. Đây là gọi cùng method trên hai kiểu đối tượng.

**6. self, cls và staticmethod khác nhau ra sao?**

`OutboxWorker.process(self)` chạy trên instance. `StockService.reserve(cls, ...)` nhận class và gọi cls.sync. `OrderService.checkout` static không tự nhận self hay cls. Class này chủ yếu nhóm nghiệp vụ, không nên dùng làm ví dụ chính cho đa hình.

**7. Có ví dụ composition không?**

AzureBlobStorage tạo và giữ client SDK trong constructor. Trong dữ liệu, Order có các OrderItem phụ thuộc đơn. OrderService gọi StockService trực tiếp, không sở hữu một instance được inject. Phân biệt ba quan hệ này.

**8. ORM chuyển truy vấn ra sao?**

`Product.objects.filter(is_active=True)` mô tả điều kiện. QuerySet thường lazy, đến lúc duyệt hoặc get thì Django mới tạo SQL tương ứng và chuyển tham số qua driver. `select_related` dùng join cho FK đơn, `prefetch_related` lấy tập liên quan bằng query khác để giảm N+1.

**9. Vì sao tách Product và ProductVariant?**

Một mẫu có nhiều kích thước. Mỗi variant có giá, SKU, tồn và preorder riêng. OrderItem giữ snapshot để đơn cũ không đổi tiền khi giá hiện tại đổi. Variant bị xóa có thể SET_NULL nhưng unitPrice vẫn còn.

**10. Có thể sửa giá ở client để trả ít hơn không?**

OrderInput và LineInput chỉ nhận trường cho phép. snapshot lấy giá variant hoặc product trong DB. Audit gửi price=1 cho 8 cm nhưng server tính 55.000 + 30.000. Chưa nên tuyên bố validation hoàn hảo, API còn nhận thiếu địa chỉ.

**11. Tại sao cần transaction?**

Nếu trừ kho thành công rồi ghi email lỗi, cần trả kho và hủy các bản ghi liên quan. `@transaction.atomic` làm cả khối commit hoặc rollback khi exception thoát ra. `test_rollback` giả lập lỗi enqueue và kiểm kho, Order, Payment.

**12. Hai người mua chiếc cuối cùng thì sao?**

Khóa sản phẩm và variants theo thứ tự ổn định. Điều kiện stock đủ nằm trong câu update với F. Với hai key khác nhau, hàng không preorder và tồn 1, test_race cho một 201 và một 400. Nếu cho phép preorder thì có nhánh nhận đặt trước.

**13. Double click có ghi hai đơn không?**

Cùng key và payload hợp lệ có thể replay kết quả cũ trong 24 giờ. Đổi body với key cũ trả 422. Không key có cơ chế chặn ngắn theo liên hệ. Refresh sinh key mới, không hứa chống trùng mọi trường hợp.

**14. Khi nào COD đã thanh toán?**

Tạo đơn thì order.status, order.payment_status và Payment.status đều PENDING. Khi Admin đưa đơn qua đúng các trạng thái đến DELIVERED, transition ghi PAID và Payment SUCCESS. Không cộng đơn mới vào doanh thu đã thu.

**15. SMTP lỗi thì đơn mất không?**

Nếu lỗi ghi Message bên trong checkout, atomic rollback. Nếu đã commit rồi mới lỗi gửi SMTP thì đơn vẫn còn. Worker đánh FAILED, chờ 1 và 5 phút, sau 3 lần lỗi EXHAUSTED. Audit có lần lỗi TLS rồi retry thành công.

**16. Nếu hai worker chạy đồng thời?**

claim dùng select_for_update(skip_locked=True) và cấp lease. dispatch kiểm lease trước khi lưu kết quả. Lease cũ hết hiệu lực khi được lấy lại. Nếu mail đã đi nhưng worker chết trước SENT thì vẫn có nguy cơ trùng.

**17. NextAuth khác JWT Django thế nào?**

NextAuth dùng Credentials và Prisma kiểm bcryptjs rồi tạo session cho web. Django Login dùng bcrypt và PyJWT, client gửi Bearer. Hai bên dùng cùng bảng User. Proxy có thể chuyển danh tính server-side. Cookie NextAuth không tự trở thành Bearer. Logout web không tự thu hồi token API.

**18. Vì sao trang xác nhận thấy đơn mà lịch sử trống?**

Confirmation gửi email đối chiếu từ sessionStorage. MyOrders chỉ lọc user_id. Web POST đi thẳng Django thiếu actor nên lưu guest. API có JWT tạo đơn đúng owner. Cách sửa đề xuất là chuyển danh tính qua proxy như my-orders, không tin email tự khai để gắn chủ.

**19. Thêm phương thức thanh toán mới ở đâu?**

Cần một subclass thực thi checkout, thêm lựa chọn trong checkout_session, validation OrderInput, mapping provider và trạng thái ở OrderService/pricing. Nếu có callback thì cần quy tắc xác thực và idempotency, test payment, sau đó mới nối UI. Chỉ tạo class mới chưa đủ.

**20. Đếm login và người login hôm nay có giống nhau không?**

Không. Một người vào ba lần là ba event nhưng một user. Hiện thiếu timestamp đăng ký và login events, thẻ 318 là hằng số. Đề xuất ghi một event tại mỗi lần xác thực thành công ở cả hai flow, COUNT event và COUNT DISTINCT user theo ngày Việt Nam, MAX theo người. Refresh không tính.

## Bài tập sửa nhỏ cho buổi luyện sau audit

Làm trên bản sao, mỗi bài đọc test trước, nói dự đoán rồi kiểm lại. Chưa thực hiện các sửa đổi này.

1. **Thay ngưỡng miễn phí giao hàng.** Tìm `pricing.create_order`, đổi một ngưỡng giả định, kiểm ba giá trị dưới/bằng/trên. Tìm hai nơi UI tính tương tự và giải thích vì sao phải đồng bộ.
2. **Chặn quantity vượt giới hạn theo dòng.** Thử giới hạn 5 ở LineInput. Viết case 5 và 6, kiểm không trừ kho khi bị từ chối. Phân biệt giới hạn mỗi dòng với tổng nhiều dòng.
3. **Sửa tiêu đề mail xác nhận.** Tìm TEMPLATES, giữ placeholder mã đơn, thử test_templates và xem Mailpit. Giải thích vì sao thư đã enqueue vẫn giữ nội dung cũ.
4. **Thêm số đơn COD đang chờ.** Dùng `Stats.get` lọc payment_method và status rồi count. Kiểm đơn đã giao không bị tính và khách bị 403. Không gọi đây là số khách đăng nhập.
5. **Thêm test hết hàng sản phẩm đơn.** Tạo Product active không variant với in_stock=0. Viết kỳ vọng bị từ chối trước reserve, quan sát test đỏ của bản hiện tại. Giải thích cách giữ preorder của variant 10 cm.

**Câu chốt khi demo Try On**. Python trả JSON kích thước, ảnh và variants. JS cắt mặt trước, MediaPipe tìm điểm tay, Canvas ghép và xuất. Đã thử ảnh thật của fixture và camera giả. Không cam kết độ chính xác đo, camera vật lý hay thư đã tới Gmail.
