# Kiểm thử hồi quy sản phẩm và ướm thử

Hero dùng URL sản phẩm cũ. Nếu Django trả 404 cho slug đó, trang chi tiết chuyển sang sản phẩm demo hiện có. Các slug khác giữ 404. Lỗi kết nối hoặc 500 tiếp tục đi qua xử lý lỗi thay vì hiện thông báo sai rằng sản phẩm đã biến mất.

Django chỉ cấp cấu hình tryOn cho sản phẩm có ảnh keychain-the-bai-3d-render.jpg. Canvas lấy mặt trước từ ảnh ba góc này, cắt theo đường viền và tính riêng chiều dài thân thẻ. Mẫu ảnh khác cần có mặt nạ tương ứng.

MediaPipe chạy trên thiết bị, dùng khoảng cách cổ tay đến đầu ngón giữa. Camera và ảnh nền không gửi về Django. Mô hình [Hand Landmarker float16 v1](https://storage.googleapis.com/mediapipe-models/hand_landmarker/float16/1/hand_landmarker.task) nằm trong frontend/public/vision. npm run dev và npm run build chép WASM từ gói npm. Khi không tìm được tay hoặc chọn vật khác, căn vật theo 65% chiều cao ảnh hoặc chỉnh tay. Tỷ lệ 1:1 so sánh theo vật mẫu, không hiệu chuẩn kích thước vật lý màn hình. Chưa có WebXR trong popup.

| Ca kiểm thử | Cách chạy | Kỳ vọng |
|---|---|---|
| Liên kết cũ | Script Edge mở Hero | Hiện sản phẩm thay thế khi slug cũ không có |
| Slug không tồn tại | Script Edge mở slug ngẫu nhiên cố định | Hiện giao diện không tìm thấy |
| Camera | Script Edge từ chối quyền rồi bật và tắt camera giả | Có nút chọn ảnh khi từ chối, có thể bật lại |
| Vật tham chiếu | Đổi chiều cao, chọn năm vật mẫu, ẩn hiện thước | Nhãn và kích thước thay đổi |
| Ảnh nền | Script Edge thử tệp văn bản rồi chọn ảnh local | Báo lỗi ở tệp văn bản, dùng ảnh hợp lệ và xuất PNG |
| Kích thước | Script Edge chọn 10 cm | Đóng hộp thoại và hiện giá của biến thể được chọn |
| Phân quyền | pytest, test_role_boundaries.py | Guest bị 401, User bị 403 khi truy cập quản trị hoặc hồ sơ khác, Admin truy cập được |
| Nghiệp vụ backend | Toàn bộ pytest MySQL | Kiểm catalog, đặt đơn, kho, thanh toán, email, upload và quyền sở hữu |

Cài công cụ bằng `npm ci --prefix tests/api`, sau đó chạy Edge bằng `node tests/api/catalog-try-on.cjs` từ gốc repo khi frontend và Django demo đã chạy. Chạy backend qua `make test` với DB testdb cô lập. Phạm vi lượt này là chức năng và phân quyền. Camera thật, SePay sandbox thực và hiệu suất nằm ngoài kết quả tự động.

MySQL testdb đạt 52 test. Newman đạt 210 assertion trên 105 tuyến với fixture demo, gồm các yêu cầu đọc và ca ghi kiểm tra đầu vào. Các test nghiệp vụ pytest kiểm tra thêm nhiều ca ghi thành công. Hai bộ kiểm tra dùng phạm vi khác nhau.
