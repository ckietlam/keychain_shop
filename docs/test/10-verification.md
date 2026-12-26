# Đối chiếu API Express và Django

## Kết quả

| Kiểm tra | Kết quả |
|---|---|
| Ruff và Django check | Qua |
| pytest trên MySQL tạm riêng | 50 qua, gồm kho đồng thời, trùng mã, replay đơn, IPN và lease |
| Newman | 105 request và 210 assertion qua, chia 26 Guest, 13 User và 66 Admin |
| Express và Django | 102 probe dùng hai DB cùng fixture. 92 mã HTTP trùng, 33 trường hợp trùng cả mã và JSON sau bỏ requestId/timestamp |
| So sánh GET riêng | 31/42 trùng cả mã và JSON |
| Edge headless | Trang shop hiển thị sản phẩm seed. Khách vào admin được chuyển tới login. API Next.js đăng ký 200, NextAuth Credentials tạo session và proxy my-orders trả 200 |

Newman kiểm tra đọc với fixture và ghi với đầu vào thiếu hoặc ID không tồn tại. Các ca ghi hợp lệ cho đơn hàng, thanh toán, người dùng, ảnh, CSV và thông báo được kiểm bằng pytest. Chưa đối chiếu mọi ca ghi thành công trên hai backend. Kết quả ghi chi tiết từng tuyến, vai trò, mã HTTP và đường dẫn trường JSON khác trong [parity-probes.json](parity-probes.json). [Kết quả GET](parity-results.json) là lượt đọc riêng. GET theo ID của order-product yêu cầu ID đơn, trong khi PUT và DELETE dùng ID dòng. Probe GET theo ID dòng kiểm 404.

## Khác biệt giữa hai phiên bản

- Các thay đổi gồm giấu giá vốn, quyền Notifications và Users, ghi chú nội bộ, điều kiện sở hữu đơn, hạn mức được công bố và sửa dòng hàng. Xem [divergences.md](../migration/divergences.md).
- Sau khi đối chiếu, renderer Django đã được sửa về ISO UTC chính xác đến millisecond như Prisma. Log email admin trả đúng các trường nghiệp vụ và loại các trường lưu kênh, lease. Kiểm lại bằng pytest và bộ probe.
- Chênh mã còn 10 probe. PUT Users 404 → 403 do kiểm quyền trước khi tìm. PUT Category 400 → 404 với cả hai tiền tố do kiểm tồn tại trước body. Merchant thiếu body 500 → 400, ID không tồn tại 500 → 404 ở hai tiền tố. POST order-product thiếu ID đơn 400 → 404. Ngoài mã HTTP, một số lỗi dùng error/details của DRF và khác thông điệp cũ. Đề xuất giữ thứ tự kiểm quyền của Users, giữ lỗi 4xx Merchant, rồi chốt mã cho dữ liệu thiếu trước khi dọn dẹp.
- So sánh hợp đồng chạy với bản Express giữ nguyên. Do Express dựa vào express-rate-limit từ cấp trên trước khi di chuyển, phiên đối chiếu dùng NODE_PATH trỏ frontend/node_modules. SePay chạy với merchant và khóa giả. Lượt đầu bị 429 do gọi lại trên cùng tiến trình, lượt cuối dùng tiến trình Express mới và không còn 429.
- Chưa xác minh giỏ hàng và hoàn tất COD bằng trình duyệt, đăng nhập quản trị và thao tác đơn trên giao diện hay VietQR bằng SePay sandbox thật. Các kiểm tra browser đăng ký và login dùng giao diện HTTP của Next.js trong phiên Edge. Chưa xác minh Google OAuth, Azure hoặc SMTP thật.
- Rà soát hiện có gồm quyền, giới hạn, kiểm MIME, so khóa timing-safe và log ứng dụng. Chưa có bằng chứng tương đương bảo mật cho mọi endpoint hoặc log của hạ tầng proxy. Checkout trạng thái và notifications từ frontend vẫn cần kiểm tra hợp đồng xác thực đầu cuối.

## Cách chạy lại

Kết quả trên thuộc đợt đối chiếu trước khi bỏ mã Express khỏi cây hiện tại. Để tái lập, lấy bản Express từ lịch sử Git vào một thư mục riêng, chuẩn bị Prisma Client của bản đó và đặt `PARITY_EXPRESS_DIR` trỏ tới đường dẫn tuyệt đối của thư mục Express. Dùng DB Express cổng 33307 và bản Django parity tại cổng 3003 với cùng snapshot giả. Django demo tại cổng 3001. Chỉ đọc khóa local vào biến môi trường của tiến trình. Dùng `node tests/api/seed-legacy.cjs`, `python manage.py import_legacy`, `node tests/api/run-collection.cjs` và `node tests/api/compare-probes.cjs`. Đặt `PARITY_EXPRESS_URL` nếu Express không ở cổng 3002. `node tests/api/frontend-smoke.cjs` cần Edge, Next.js ở cổng 3000 và tạo tài khoản giả trong DB demo.

Kết quả JSON lưu ở trên là mốc đối chiếu trước chỉnh sửa cuối. Xem [bàn giao](../migration/12-handoff.md) để biết các mã đã chốt.
