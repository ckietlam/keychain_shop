# Luồng Craft3D

### Duyệt và tìm kiếm

catalog/views.py · Products, Search xử lý bước nghiệp vụ. catalog/queries.py lọc, phân trang và ẩn giá vốn.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: GET /api/products hoặc /api/search
  A->>D: catalog/queries.py lọc, phân trang và ẩn giá vốn
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Đăng ký và đăng nhập

frontend/utils/authOptions.ts và accounts/auth_views.py xử lý bước nghiệp vụ. Bảng User, bcrypt và phiên NextAuth hoặc JWT.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: Next.js /api/register, NextAuth hoặc Django /api/auth
  A->>D: Bảng User, bcrypt và phiên NextAuth hoặc JWT
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Khách đặt COD

orders/checkout.py · OrderService.checkout xử lý bước nghiệp vụ. Khóa kho, ghi đơn, Payment và Message cùng giao dịch.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: POST /api/orders với Idempotency-Key
  A->>D: Khóa kho, ghi đơn, Payment và Message cùng giao dịch
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Thanh toán VietQR

payments/providers.py · SepayProvider, payments/ipn.py · PaymentService xử lý bước nghiệp vụ. Kiểm khóa, số tiền và giao dịch lặp, ghi PAID và email.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: POST checkout-session và IPN SePay
  A->>D: Kiểm khóa, số tiền và giao dịch lặp, ghi PAID và email
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Chuyển khoản sau hủy

payments/ipn.py · PaymentService.apply xử lý bước nghiệp vụ. Giữ CANCELLED, ghi REFUND_PENDING để đối soát.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: SePay gửi IPN cho đơn CANCELLED
  A->>D: Giữ CANCELLED, ghi REFUND_PENDING để đối soát
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Tra cứu đơn

orders/views.py · Lookup xử lý bước nghiệp vụ. Kiểm email hoặc điện thoại, bỏ ghi chú quản trị.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: POST /api/orders/lookup với mã và liên hệ
  A->>D: Kiểm email hoặc điện thoại, bỏ ghi chú quản trị
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Quản trị đơn

orders/administration.py · transition xử lý bước nghiệp vụ. Khóa đơn, kiểm trạng thái, hoàn kho nếu hủy, ghi lịch sử.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: PATCH /api/admin/orders/{id}/status
  A->>D: Khóa đơn, kiểm trạng thái, hoàn kho nếu hủy, ghi lịch sử
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### Email Outbox

notifications/worker.py · OutboxWorker xử lý bước nghiệp vụ. Nhận lease, SMTP, đánh dấu SENT hoặc lên lịch thử lại.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: processoutbox nhận mail đã commit
  A->>D: Nhận lease, SMTP, đánh dấu SENT hoặc lên lịch thử lại
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~

### CSV hàng loạt

catalog/bulk.py · create_batch xử lý bước nghiệp vụ. Kiểm giá nguyên và merchant, ghi lỗi từng dòng trong Operation.

~~~mermaid
sequenceDiagram
  participant C as Tác nhân
  participant A as API hoặc worker
  participant D as MySQL
  C->>A: POST /api/admin/bulk-upload
  A->>D: Kiểm giá nguyên và merchant, ghi lỗi từng dòng trong Operation
  D-->>A: Kết quả
  A-->>C: Phản hồi hoặc trạng thái
~~~
