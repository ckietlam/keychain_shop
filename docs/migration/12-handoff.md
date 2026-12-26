# Vận hành Craft3D

Django quản lý dữ liệu trong MySQL. Next.js phục vụ giao diện và đăng nhập. Bản Express từng dùng để đối chiếu API có trong lịch sử Git.

| Hạng mục | Bằng chứng |
|---|---|
| Cấu hình và khởi động | [README](../../README.md) |
| Thiết kế, mô hình và luồng | [Tài liệu backend](../BACKEND_DOCUMENTATION.md) |
| Danh mục HTTP | [OpenAPI](../openapi.yaml) và [Postman](../../tests/api/craft3d.postman_collection.json) |
| Nhập dữ liệu hai lần và restore | [Báo cáo dữ liệu](09-data.md) |
| Kiểm thử và chênh lệch | [Đối chiếu API](../test/10-verification.md) |
| Kiểm thử giao diện | [Trang sản phẩm và camera](../test/13-feature-regression.md) |

## Mã lỗi

API trả 403 khi tài khoản thiếu quyền sửa, 400 khi dữ liệu thiếu hoặc sai và 404 khi tài nguyên không tồn tại. Category và Merchant kiểm tra ID trước khi xác thực tên mới. API dòng hàng kiểm tra ID đơn bắt buộc trước khi truy vấn.

## Phạm vi kiểm thử

Các bài kiểm thử tự động dùng cơ sở dữ liệu riêng và dịch vụ giả lập. SePay sandbox, Google OAuth, Azure Blob, SMTP và camera thật cần kiểm thử với môi trường tương ứng.
