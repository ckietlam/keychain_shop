# Khác biệt giữa Express và Django

|ID|Phạm vi|Express|Django|Lý do và kiểm tra|
|---|---|---|---|---|
|D01|GET /rate-limit-info|Hằng số cũ|Đọc hạn mức đang dùng|Tránh công bố sai, test_http.py|
|D02|Header quản trị|Khóa nội bộ có thể dùng làm admin|Chỉ ADMIN_API_KEY cấp quyền admin trực tiếp, nội bộ cần tra danh tính|Ngăn cấp nhầm quyền, test_headers.py. Next dùng ADMIN_API_KEY dự phòng trên x-internal-secret vẫn được hỗ trợ.|
|D03|IP proxy|Tin một hop|Chỉ tin IP khai báo TRUSTED_PROXIES|Không tin IP tự khai. Cần cấu hình khi đứng sau proxy.|
|D04|Users và alias admin|Có thể đọc, sửa ngoài tài khoản|Chủ hoặc admin, xác minh mật khẩu hiện tại nếu chủ đổi email hoặc mật khẩu. Alias chỉ admin.|Giảm lộ thông tin, test_users.py.|
|D05|POST register, login và GET me dưới /api/auth|Chưa có|PyJWT 15 phút và User dùng chung|Bổ sung cho Postman, test_tokens.py.|
|D06|Catalog và merchant|Giá vốn và sản phẩm ẩn xuất hiện công khai|Ẩn giá vốn, trạng thái kiểm toán giá vốn và sản phẩm ẩn ngoài quyền admin|test_visibility_and_csv_default.|
|D07|CSV|Service tạo Product thiếu merchantId|Ưu tiên merchantId trên dòng rồi DEFAULT_MERCHANT_ID, thiếu cả hai báo lỗi|chỉ nhận VND nguyên.|
|D08|POST orders và my-orders|Xác định đăng ký theo email|Cho guest, chỉ liên kết ID đã xác thực và không tìm đơn tài khoản theo email trần|test_checkout_http|
|D09|PUT/DELETE order-product|Sai khóa xóa, không điều chỉnh kho|Dùng ID dòng, kiểm đơn COD chờ, đồng bộ kho và tiền, không đổi sản phẩm của dòng|test_line_edit|
|D10|Tra cứu đơn|Có thể trả ghi chú nội bộ|Ẩn ghi chú, tên nhân viên và dữ liệu gateway khỏi khách|test_checkout_http|
|D11|SePay|Status công khai, fallback khóa và ưu tiên một trường tiền|Đòi đối chiếu liên hệ, từ chối khi thiếu khóa, kiểm các trường tiền nhất quán, không tạo checkout cho COD hay đơn hủy|test_payments.py|
|D12|Notifications|7 tuyến mở|Chỉ chủ sở hữu hoặc admin, chỉ admin tạo, không cho batch lẫn chủ|test_notifications.py|
|D13|Outbox|FAILED sau lần thử cuối|EXHAUSTED sau 3 lần lỗi, 7 mẫu viết lại bằng tiếng Việt|test_outbox.py|
