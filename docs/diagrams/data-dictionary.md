# Từ điển cột Django

Sinh từ metadata model. Xem model để tra mặc định và chỉ mục ghép.

## CatalogEntry

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| id | BigAutoField | Bắt buộc, PK | Định danh bản ghi |
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |
| kind | CharField(10) | Bắt buộc | Loại bản ghi dùng chung |
| sourceId | CharField(191) | Bắt buộc | Mã danh mục hoặc merchant ở Express |
| name | CharField(191) | Bắt buộc | Tên |
| categoryName | CharField(191) | NULL, Unique | category name |
| description | CharField(191) | NULL | description |
| email | CharField(191) | NULL | Địa chỉ email |
| phone | CharField(191) | NULL | Số điện thoại |
| address | CharField(191) | NULL | Địa chỉ |
| status | CharField(191) | Bắt buộc | Trạng thái |

## Customer_order

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| orderCode | CharField(191) | Bắt buộc, Unique | order code |
| userId | CharField(191) | NULL, FK User | Tài khoản liên quan |
| name | CharField(191) | Bắt buộc | Tên |
| lastname | CharField(191) | Bắt buộc | Họ và tên đệm |
| fullName | CharField(191) | NULL | full name |
| phone | CharField(191) | Bắt buộc | Số điện thoại |
| email | CharField(191) | Bắt buộc | Địa chỉ email |
| province | CharField(191) | NULL | province |
| district | CharField(191) | NULL | district |
| ward | CharField(191) | NULL | ward |
| addressDetail | CharField(191) | NULL | address detail |
| company | CharField(191) | Bắt buộc | company |
| adress | CharField(191) | Bắt buộc | adress |
| apartment | CharField(191) | Bắt buộc | apartment |
| postalCode | CharField(191) | Bắt buộc | postal code |
| city | CharField(191) | Bắt buộc | city |
| country | CharField(191) | Bắt buộc | country |
| subtotal | IntegerField | Bắt buộc | Tiền hàng VND |
| shippingFee | IntegerField | Bắt buộc | Phí giao hàng VND |
| total | IntegerField | Bắt buộc | Tổng tiền VND |
| paymentMethod | CharField(191) | Bắt buộc | payment method |
| paymentStatus | CharField(191) | Bắt buộc | payment status |
| status | CharField(191) | Bắt buộc | Trạng thái |
| orderNotice | TextField | NULL | order notice |
| internalNotes | TextField | NULL | internal notes |
| dateTime | DateTimeField | NULL | date time |
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |
| history | JSONField | Bắt buộc | Lịch sử chuyển trạng thái |

## Message

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| channel | CharField(16) | Bắt buộc | Kênh thông báo hoặc email |
| userId | CharField(191) | NULL, FK User | Tài khoản liên quan |
| title | CharField(191) | Bắt buộc | title |
| message | TextField | Bắt buộc | message |
| type | CharField(64) | Bắt buộc | type |
| priority | CharField(16) | Bắt buộc | priority |
| isRead | BooleanField | Bắt buộc | is read |
| metadata | JSONField | NULL | metadata |
| recipient | CharField(191) | NULL | recipient |
| orderId | CharField(191) | NULL | order id |
| orderCode | CharField(191) | NULL | order code |
| idempotencyKey | CharField(191) | NULL, Unique | idempotency key |
| status | CharField(24) | Bắt buộc | Trạng thái |
| retryCount | IntegerField | Bắt buộc | retry count |
| maxRetries | IntegerField | Bắt buộc | max retries |
| lastError | TextField | NULL | last error |
| sentAt | DateTimeField | NULL | sent at |
| lease | CharField(64) | NULL | Mã giữ quyền xử lý email |

## Operation

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| kind | CharField(24) | Bắt buộc | Loại bản ghi dùng chung |
| key | CharField(191) | NULL | Khóa idempotency |
| status | CharField(24) | Bắt buộc | Trạng thái |
| data | JSONField | Bắt buộc | Dữ liệu batch hoặc kết quả idempotency |
| payloadHash | CharField(64) | NULL | payload hash |
| statusCode | IntegerField | NULL | status code |
| orderId | CharField(191) | NULL | order id |
| lockedAt | DateTimeField | NULL | locked at |
| completedAt | DateTimeField | NULL | completed at |
| expiresAt | DateTimeField | NULL | expires at |
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |

## Payment

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| orderId | CharField(191) | Bắt buộc, FK Customer_order | order |
| provider | CharField(191) | Bắt buộc | provider |
| txnRef | CharField(191) | Bắt buộc, Unique | txn ref |
| amount | IntegerField | Bắt buộc | Số tiền VND |
| status | CharField(191) | Bắt buộc | Trạng thái |
| bankCode | CharField(191) | NULL | bank code |
| rawResponse | JSONField | NULL | raw response |
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |

## Product

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| categoryId | BigAutoField | Bắt buộc, FK CatalogEntry | category |
| merchantId | BigAutoField | Bắt buộc, FK CatalogEntry | merchant |
| slug | CharField(191) | Bắt buộc, Unique | slug |
| title | CharField(191) | Bắt buộc | title |
| mainImage | CharField(191) | Bắt buộc | main image |
| images | JSONField | Bắt buộc | Danh sách ảnh và liên kết biến thể |
| price | PositiveIntegerField | Bắt buộc | Giá bán VND |
| rating | IntegerField | Bắt buộc | rating |
| description | TextField | Bắt buộc | description |
| manufacturer | CharField(191) | Bắt buộc | manufacturer |
| inStock | IntegerField | Bắt buộc | in stock |
| isCustomizable | BooleanField | Bắt buộc | is customizable |
| maxCustomTextLength | PositiveIntegerField | Bắt buộc | max custom text length |
| allowCustomQr | BooleanField | Bắt buộc | allow custom qr |
| allowCustomImage | BooleanField | Bắt buộc | allow custom image |
| customFontOptions | JSONField | NULL | custom font options |
| estimatedDays | PositiveIntegerField | Bắt buộc | estimated days |
| isActive | BooleanField | Bắt buộc | is active |
| arEnabled | BooleanField | Bắt buộc | ar enabled |
| glbUrl | TextField | NULL | glb url |
| usdzUrl | TextField | NULL | usdz url |
| shopeeUrl | CharField(500) | NULL | shopee url |
| tiktokUrl | CharField(500) | NULL | tiktok url |

## ProductVariant

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| createdAt | DateTimeField | Bắt buộc | Thời điểm tạo |
| updatedAt | DateTimeField | Bắt buộc | Lần cập nhật |
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| productId | CharField(191) | Bắt buộc, FK Product | product |
| variantKey | CharField(191) | Bắt buộc | variant key |
| sizeLabel | CharField(191) | Bắt buộc | size label |
| color | CharField(191) | NULL | color |
| material | CharField(191) | NULL | material |
| sku | CharField(191) | Bắt buộc, Unique | sku |
| price | PositiveIntegerField | Bắt buộc | Giá bán VND |
| costPrice | PositiveIntegerField | NULL | Giá vốn VND |
| isCostAudited | BooleanField | Bắt buộc | is cost audited |
| stock | PositiveIntegerField | Bắt buộc | Số lượng tồn |
| isStockAudited | BooleanField | Bắt buộc | is stock audited |
| allowPreorder | BooleanField | Bắt buộc | allow preorder |
| isActive | BooleanField | Bắt buộc | is active |

## User

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| email | CharField(191) | Bắt buộc, Unique | Địa chỉ email |
| password | CharField(191) | NULL | Hash bcrypt hoặc NULL cho OAuth |
| role | CharField(191) | NULL | Vai trò tài khoản |
| name | CharField(191) | NULL | Tên |
| lastname | CharField(191) | NULL | Họ và tên đệm |
| phone | CharField(191) | NULL | Số điện thoại |
| address | CharField(191) | NULL | Địa chỉ |

## customer_order_product

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| id | CharField(191) | Bắt buộc, PK | Định danh bản ghi |
| customerOrderId | CharField(191) | Bắt buộc, FK Customer_order | customer order |
| productId | CharField(191) | Bắt buộc, FK Product | product |
| variantId | CharField(191) | NULL, FK ProductVariant | variant |
| quantity | IntegerField | Bắt buộc | Số lượng mua |
| unitPrice | IntegerField | Bắt buộc | Đơn giá snapshot VND |
| productTitle | CharField(191) | Bắt buộc | product title |
| sizeLabel | CharField(191) | NULL | size label |
| sku | CharField(191) | NULL | sku |
| color | CharField(191) | NULL | color |
| material | CharField(191) | NULL | material |
| isEstimatedSnapshot | BooleanField | Bắt buộc | is estimated snapshot |
| snapshotSource | CharField(191) | Bắt buộc | snapshot source |
| customText | CharField(255) | NULL | custom text |
| customFont | CharField(100) | NULL | custom font |
| customColor | CharField(50) | NULL | custom color |
| claspType | CharField(50) | NULL | clasp type |
| customQrUrl | TextField | NULL | custom qr url |
| customImageUrl | TextField | NULL | custom image url |
| customizationFee | IntegerField | Bắt buộc | customization fee |

## django_migrations

Django ghi id, app, name và applied để theo dõi migration đã áp dụng.
