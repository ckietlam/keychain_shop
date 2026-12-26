# Craft3D — Test-02 và luồng đặt hàng

Ngày 25/12/2026. [README](../../README.md) hướng dẫn cài mới và chạy dịch vụ. Tài liệu này tách bằng chứng người dùng đã thử trên máy khỏi kết quả chạy tự động với dữ liệu riêng.

## 1. Luồng từ khách tới quản trị viên

~~~mermaid
flowchart TD
  A[Khách xem sản phẩm] --> B[Giỏ hàng]
  B --> C{Có phiên web?}
  C -->|Chưa| D[Đăng ký hoặc đăng nhập NextAuth]
  D --> E[Checkout]
  C -->|Có| E
  E --> F[Next.js chuyển ID đã xác thực sang Django]
  F --> G[Kiểm tra tồn kho và tính lại giá]
  G --> H{Phương thức}
  H -->|COD| I[Admin xác nhận, chế tác, giao hàng]
  H -->|VietQR| J[SePay Sandbox]
  J --> K[IPN qua ngrok vào Django]
  K --> L[Đối chiếu đơn và số tiền]
  L --> M[Đã thanh toán]
  I --> N[(Message)]
  M --> N
  N --> O[Worker gửi qua SMTP]
~~~

- **Đăng ký và đăng nhập.** Web dùng Prisma và NextAuth trên cùng bảng User với Django. Email Google đã xác minh và đã có trong cửa hàng sẽ gặp câu hỏi xác nhận khi đăng ký. Chọn Không để bỏ yêu cầu. Chọn Có để tạo phiên. Yêu cầu hết hạn sau ba phút. Nút đăng nhập thông thường vẫn hoạt động riêng.
- **Giỏ và đơn.** Zustand tách giỏ theo ID. Chỉ chuyển giỏ khách khi đi từ thanh toán sang đăng nhập cùng tab trong 30 phút. Next.js chuyển danh tính qua API nội bộ. Django khóa tồn kho, tính tổng và lưu đơn, thanh toán, thông báo trong cùng giao dịch. Gửi lại cùng yêu cầu với cùng khóa không tạo thêm đơn.
- **COD.** Xác nhận → chế tác → đang giao → đã giao. Khi giao xong mới đánh dấu đã thu tiền. **VietQR.** Django ký biểu mẫu, trình duyệt mở SePay. Trang quay về đọc trạng thái từ máy chủ. IPN xác thực đúng khóa và khớp giao dịch mới cập nhật tiền. Gói kiểm tra của trình hướng dẫn Sandbox được xác nhận riêng, không ghi nhận thanh toán.
- **Đổi và hủy.** Chủ đơn chưa thanh toán và còn chờ có thể chuyển QR sang COD hoặc hủy. Đóng trang QR vẫn giữ đơn. Hủy hoàn lại tồn đã trừ. Tiền đến sau khi hủy cần đối soát, không tự hoàn qua ngân hàng. Worker bỏ qua hướng dẫn chuyển khoản đã hết hiệu lực.
- **Quản trị.** Next.js kiểm tra phiên và vai trò trước khi chuyển yêu cầu đến Django. Mở Người dùng, Đơn hàng, chi tiết đơn, lịch sử thư và trạng thái xử lý. Chỉ yêu cầu gửi lại khi đã kiểm tra thư cũ.

## 2. Kết quả và giới hạn

| Nguồn | Kết quả |
|---|---|
| Người dùng và ảnh Test-02 | Google, COD và thanh toán QR Sandbox thành công. Email tự động đến Gmail, liên kết Xem đơn hàng mở đúng localhost. Một số thư vào Thư rác. |
| Django, Python 3.13 và MySQL 8.4 tạm | 58/58 bài đạt. Có kiểm tra đặt đồng thời, hoàn tác, phân quyền, gửi lại IPN, số tiền sai, khóa sai, retry email và chuyển trạng thái quản trị. |
| Ca mới trong `tests/django/test_checkout.py` | Khi chưa cấu hình QR, trả 503 và giữ tồn. Tài khoản khác không được đổi hay hủy đơn. Thử cả hai nhánh với IPN muộn, không cấp lại QR cũ. |
| Edge với tài khoản thử, MySQL tạm và hai phiên riêng | Đạt. Khách được chuyển tới đăng nhập, đăng ký thành công, user bị từ chối API quản trị với 403. Mỗi đơn COD và QR có tổng 75.000 đồng. Cả hai xuất hiện trong lịch sử. Admin đăng nhập, xem người dùng và đơn, xác nhận COD. Khách đọc lại trạng thái CONFIRMED. |
| Mô phỏng cổng và hộp thư | Đạt. Biểu mẫu Sandbox có mã đơn, số tiền và chữ ký. Gửi IPN hai lần vẫn chỉ có một thư báo thanh toán và trạng thái PAID. Kiểm tra đủ 5 thư cục bộ, đúng người nhận và liên kết tra cứu theo mã đơn. |
| Kiểm tra mã | TypeScript, Ruff cho bộ test và trình chạy, cú pháp Node và git diff --check đều đạt. |

Lần chạy tự động không dùng tài khoản cá nhân trong Test-02, không gửi thư ra Internet, không gọi SePay thật và không thực hiện lại OAuth với Google. Kết quả Google, Gmail và SePay Sandbox trên máy người dùng thuộc lần thử thủ công. Bài Edge không bao phủ mọi màn hình quản trị, thao tác gửi tay hay việc Gmail xếp loại thư.

**Thư rác.** SENT cho biết máy chủ gửi đã nhận thư. Ảnh Gmail không đủ để kết luận chính xác bộ lọc đã xét tiêu chí nào. Tìm mã đơn, kiểm tra đúng người gửi rồi chọn [Không phải thư rác](https://support.google.com/mail/answer/1366858?hl=vi). Lời nhắc xuất hiện ở checkout, trang xác nhận và lịch sử có đơn. Liên kết localhost chỉ phục vụ máy demo.

## 3. Chạy lại kiểm thử

Từ gốc repo trên Windows, cài phụ thuộc theo README, có Edge và MySQL Server 8.4. Nếu mysqld.exe nằm nơi khác, đặt biến MYSQLD_EXE bằng đường dẫn tuyệt đối của file. Tránh chạy đồng thời với Next dev trong cùng thư mục frontend.

~~~powershell
npm.cmd ci --prefix tests/api
.\backend\.venv\Scripts\python.exe tests/api/test02_lab.py
~~~

Trình chạy tạo MySQL mới ở cổng ngẫu nhiên, kiểm tra thư mục dữ liệu trước khi tạo schema, tạo tài khoản quản trị tạm và khởi động hai máy chủ trên loopback. `test02-store.cjs` dùng Edge với hai phiên riêng, chặn truy cập cổng thanh toán bên ngoài, giả lập IPN và lưu email vào file tạm. Kết thúc sẽ đóng các dịch vụ tạm. Không nhập tài khoản thật vào test.

Để chạy pytest riêng, dùng máy chủ MySQL thử nghiệm có quyền tạo và xóa DB test, đặt DB_HOST, DB_PORT, DB_NAME, DB_USER và DB_PASSWORD trong Terminal đó. Từ backend, chạy `.\.venv\Scripts\python.exe -m pytest -q`. Không trỏ vào dữ liệu cửa hàng. Trên Windows, pytest điều chỉnh cách so tên bảng khi MySQL lưu tên chữ thường để Django dọn đủ bảng giữa các ca.

## 4. Phạm vi thay đổi và commit đề xuất

- Bổ sung xác nhận Google, tách giỏ, API khách hàng theo chủ đơn, đổi COD, hủy và xử lý IPN muộn.
- Sửa xác thực khi kiểm tra thanh toán, cấu hình VietQR, email trạng thái, hiển thị lịch sử, nhắc Thư rác và cách cô lập ca kiểm thử.
- Bỏ bước tra ID bằng email ở chuông thông báo, loại khai báo kiểu JWT trùng và ngừng tự đăng nhập email Google đã tồn tại khi chọn đăng ký. Không xóa tính năng bán hàng hay bảng dữ liệu.
- Giữ file môi trường cục bộ. Loại toàn bộ `.env*`, kể cả ví dụ, `docs/env-old/` và `special/` khỏi commit. Không dùng `git add .`. Kiểm tra `git diff --cached --name-only` trước khi commit.

~~~text
feat(checkout): isolate customer carts and verify COD, SePay and order emails

Confirm existing Google registrations before creating a session.
Forward authenticated customer requests and guard order changes.
Handle sandbox IPNs, late payments and stale email instructions.
Show delivery hints and document Windows setup and isolated tests.
~~~
