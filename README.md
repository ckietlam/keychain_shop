# Craft3D

Cửa hàng móc khóa in 3D. Next.js và NextAuth phục vụ website ở cổng 3000. Django REST Framework xử lý sản phẩm, đơn hàng, SePay và thông báo ở cổng 3001. Cả hai dùng cùng MySQL. Django quản lý cấu trúc bảng. Prisma chỉ tạo client cho phần tài khoản web.

Xem [nhật ký Test-02 và sơ đồ luồng](docs/test/DOCUMENTATION.md), [tài liệu backend](docs/BACKEND_DOCUMENTATION.md) và [bàn giao migration](docs/migration/12-handoff.md). Mã máy chủ Express cũ được lưu trong lịch sử Git.

## 1. Lấy mã nguồn trên Windows

Cài Git, Python 3.13, Node.js 22 với npm và MySQL Server 8.4. Dùng PowerShell. Nếu đã có repo và hai file cấu hình, giữ nguyên chúng, kiểm tra bước 3 rồi chuyển tới bước 5.

~~~powershell
git clone https://github.com/ckietlam/keychain_shop.git
cd keychain_shop
py -3.13 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements\dev.lock
if (!(Test-Path backend\.env.local)) { Copy-Item backend\.env.example backend\.env.local }
if (!(Test-Path frontend\.env.local)) { Copy-Item frontend\.env.example frontend\.env.local }
~~~

Mọi khối PowerShell bên dưới bắt đầu từ thư mục gốc repo, trừ khi có ghi khác. Chỉ sửa bản `.env.local`. Không stage file môi trường, kể cả bản ví dụ, bản cũ hay thư mục `special/`.

## 2. Tạo DB local một lần

Mở MySQL Workbench và kết nối với MySQL Server bằng tài khoản có quyền tạo DB. Chỉ dùng các lệnh này cho máy mới. Thay phần trong dấu ngoặc nhọn bằng mật khẩu riêng trước khi chạy. Với DB có sẵn, dùng lại tài khoản và kiểm tra đúng schema.

~~~sql
CREATE DATABASE craft3d CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'craft3d_user'@'127.0.0.1' IDENTIFIED BY '<mat_khau_rieng>';
GRANT ALL PRIVILEGES ON craft3d.* TO 'craft3d_user'@'127.0.0.1';
~~~

MySQL Server phải chạy trong Windows Services. Đóng Workbench không làm dừng dịch vụ. Dùng cổng 3306 cho hướng dẫn này. Cổng 33306 trong cấu hình Docker là lựa chọn khác ở cuối trang.

## 3. Nối hai ứng dụng

Tạo từng khóa riêng bằng lệnh sau, chạy lại cho mỗi giá trị. Không chia sẻ kết quả. Hai bản của cùng biến dùng chung phải giống nhau.

~~~powershell
.\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
~~~

Trong **backend/.env.local**, thay giá trị các dòng tương ứng, tránh khai báo một biến hai lần.

~~~dotenv
DJANGO_SETTINGS_MODULE=config.settings.dev
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=craft3d
DB_USER=craft3d_user
DB_PASSWORD=<mat_khau_rieng>
FRONTEND_URL=http://localhost:3000
DJANGO_SECRET_KEY=<khoa_django>
JWT_SECRET=<khoa_jwt>
ADMIN_API_KEY=<khoa_admin>
INTERNAL_API_SECRET=<khoa_noi_bo>
NEXTAUTH_SECRET=<khoa_phien_web>
MOCK_EMAIL=true
SEPAY_ENV=sandbox
~~~

Trong **frontend/.env.local**, mã hóa theo URL phần mật khẩu của DATABASE_URL nếu có ký tự đặc biệt, ví dụ `@` thành `%40`. DB_PASSWORD của Django dùng mật khẩu gốc. Không thêm tiền tố NEXT_PUBLIC_ cho bất kỳ khóa bí mật nào.

~~~dotenv
DATABASE_URL=mysql://craft3d_user:<mat_khau_da_ma_hoa_URL>@127.0.0.1:3306/craft3d
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:3001
INTERNAL_API_BASE_URL=http://127.0.0.1:3001
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<khoa_phien_web>
ADMIN_API_KEY=<khoa_admin>
INTERNAL_API_SECRET=<khoa_noi_bo>
~~~

Để trống các biến Google và SePay chưa cấu hình. Có thể thử đăng nhập mật khẩu và COD trước. Biến đã đặt trong PowerShell có thể ghi đè file. Sau khi chỉnh cấu hình, mở Terminal mới và khởi động lại dịch vụ liên quan.

## 4. Tạo bảng, sản phẩm và tài khoản quản trị

~~~powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py migrate
python manage.py seed_demo
python manage.py createadmin admin@example.test
cd ..\frontend
npm.cmd ci
npx.cmd prisma generate
~~~

Lệnh createadmin hỏi mật khẩu hai lần. Bỏ qua nếu đã có quản trị viên. Không dùng `prisma db push`, `npm run db:push` hoặc `prisma migrate` trên schema Django. Dữ liệu demo gồm [Móc khóa tên của bạn](http://localhost:3000/product/moc-khoa-ten-cua-ban) với ba kích thước. Mẫu 10 cm cho phép đặt trước.

## 5. Khởi động mỗi lần demo

Mở từng Terminal tại gốc repo và giữ chúng chạy. Chỉ cần hai Terminal đầu cho COD và chế độ xem trước thư.

**Terminal 1 — Django**

~~~powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:3001
~~~

Mở [health](http://127.0.0.1:3001/health) để kiểm tra. Nếu PowerShell chặn Activate.ps1, thay `python` bằng `.\.venv\Scripts\python.exe` trong thư mục backend.

**Terminal 2 — Next.js**

~~~powershell
cd frontend
npm.cmd run dev
~~~

Mở [cửa hàng](http://localhost:3000), [đăng ký](http://localhost:3000/register) hoặc [quản trị](http://localhost:3000/admin). Giữ nguyên localhost cho website để cookie và callback Google cùng địa chỉ.

**Terminal 3 — Thư cập nhật đơn hàng**

Nếu chỉ xem trước, giữ `MOCK_EMAIL=true` và mở Admin → Đơn hàng → Chi tiết → Xem trước thư. Muốn gửi thật, bật xác minh hai bước của Gmail và tạo [mật khẩu ứng dụng](https://myaccount.google.com/apppasswords). Đặt trong backend/.env.local rồi khởi động lại Django.

~~~dotenv
MOCK_EMAIL=false
MAIL_HOST=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=<gmail_cua_cua_hang>
MAIL_PASSWORD=<mat_khau_ung_dung>
MAIL_FROM_ADDRESS=<gmail_cua_cua_hang>
MAIL_FROM_NAME=Craft3D
~~~

~~~powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py processoutbox --check-smtp
python manage.py processoutbox --interval 2 --from-now
~~~

Lệnh đầu kiểm tra kết nối và đăng nhập SMTP. Lệnh sau gửi các thư tạo từ lúc Worker khởi động. Đặt đơn mới sau khi Worker chạy. Nếu khởi động lại với `--from-now`, thư chờ trước thời điểm đó sẽ bị bỏ qua. Muốn xử lý cả thư cũ, kiểm tra người nhận trước rồi chạy không kèm `--from-now`. Nếu thư đã gửi nhưng chưa thấy, tìm mã đơn trong Thư rác.

**Terminal 4 — ngrok cho SePay Sandbox**

Tại [SePay Sandbox](https://developer.sepay.vn/vi/cong-thanh-toan/sandbox), tạo đơn vị thử nghiệm. Điền mã đơn vị và khóa ký vào backend/.env.local. Tạo thêm một khóa riêng cho IPN bằng lệnh ở bước 3. Khởi động lại Django.

~~~dotenv
SEPAY_ENV=sandbox
SEPAY_MERCHANT_ID=<ma_don_vi_thu_nghiem>
SEPAY_SECRET_KEY=<khoa_ky_thanh_toan>
SEPAY_IPN_SECRET=<khoa_nhan_thong_bao>
~~~

Cài [ngrok](https://dashboard.ngrok.com/get-started/setup/windows) và cấu hình authtoken theo tài khoản của bạn. Đảm bảo Django chạy trước khi mở đường hầm.

~~~powershell
cd backend
ngrok http http://127.0.0.1:3001 --traffic-policy-file ngrok-ipn.yml
~~~

Trong [cấu hình IPN của SePay](https://developer.sepay.vn/vi/cong-thanh-toan/IPN), ghép địa chỉ HTTPS ở dòng Forwarding với `/api/payments/sepay/ipn`, không thêm dấu / cuối. Chọn SECRET_KEY và nhập đúng SEPAY_IPN_SECRET. Gửi thử, kiểm tra HTTP 200. Khi tên miền đổi, cập nhật lại URL. [Trạng thái VietQR](http://127.0.0.1:3001/api/payments/sepay/availability) chỉ cho biết đã điền cấu hình. Chỉ IPN khớp đơn và số tiền mới xác nhận thanh toán.

## 6. Google OAuth cho web

Trong [Google Auth Platform](https://console.cloud.google.com/auth/overview), chọn project → Branding → Audience → Clients. Chọn ứng dụng web, thêm người dùng thử nếu cần. Origin là `http://localhost:3000`. Redirect URI là `http://localhost:3000/api/auth/callback/google`. Điền GOOGLE_CLIENT_ID và GOOGLE_CLIENT_SECRET vào frontend/.env.local, khởi động lại Next.js và kiểm tra [providers](http://localhost:3000/api/auth/providers). Khi đăng ký bằng email Google đã có, website hỏi trước khi đăng nhập.

## 7. Kiểm thử và lựa chọn Docker

Bộ kiểm thử tập trung tại `tests/`. `tests/django/` chứa pytest và fixture. `tests/api/` chứa Postman, Newman và kiểm thử Edge. Xem [cách chạy Test-02](docs/test/DOCUMENTATION.md) để dùng DB riêng, thư giả lập và trình duyệt Edge. Các hướng dẫn [Newman và đối chiếu API](docs/test/10-verification.md) thuộc giai đoạn migration.

Nếu dùng Docker Desktop với Linux containers thay cho bước cài backend local, chạy từ gốc repo.

~~~sh
docker compose config --quiet
docker compose build backend
docker compose up -d --wait db
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py seed_demo
docker compose up -d backend
~~~

Compose dùng MySQL trong mạng Docker ở db:3306 và công bố cho máy chủ qua 127.0.0.1:33306. Chọn đúng DB cho DATABASE_URL, đồng bộ các khóa của container với Next.js và không chạy hai backend cùng cổng. Dùng `docker compose down` để dừng và giữ volume.
