# Craft3D

Cửa hàng móc khóa và phụ kiện in 3D cá nhân hóa. Xem [tài liệu backend Django](docs/BACKEND_DOCUMENTATION.md) và [kết quả bàn giao](docs/migration/12-handoff.md).

|Thư mục|Nội dung|
|---|---|
|frontend/|Next.js, NextAuth, Prisma Client và tài nguyên giao diện|
|backend/|Django, cấu hình, dependency và test|
|legacy/express-server/|Express cũ để đối chiếu trong môi trường cô lập|
|docs/|Kế hoạch, báo cáo, hướng dẫn cũ và tài liệu API|

## Môi trường phát triển

Docker Desktop với Linux containers và Docker Compose hỗ trợ env_file.required. Từ thư mục gốc chạy lần lượt các lệnh sau để chuẩn bị môi trường.

~~~sh
docker compose config --quiet
docker compose build backend
docker compose up -d --wait db
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py seed_demo
docker compose up -d backend
curl http://localhost:3001/health
~~~

MySQL 8 dùng volume riêng, chỉ mở 127.0.0.1:33306. Giá trị demo dành cho máy cá nhân. Không dùng khóa thật hoặc DB khách hàng. Cổng API dự kiến 127.0.0.1:3001. Sao chép backend/.env.example thành backend/.env để tùy chỉnh. Compose đặt DB_HOST=db và dùng cổng nội bộ 3306. Dùng docker compose down để dừng và giữ dữ liệu. Xem Makefile cho các lệnh tiện ích.

## Frontend

Dữ liệu `seed_demo` dùng hình minh họa móc khóa từ `frontend/public`. Sản phẩm **Móc khóa tên của bạn** có size 6, 8 và 10 cm với giá 45.000, 55.000 và 65.000 VND. Size 10 cm dùng để thử đặt trước. Chạy lại seed bổ sung biến thể thiếu và giữ giá, tồn kho của biến thể đã có. Sản phẩm dùng ảnh ba góc có thể [ướm thử qua camera hoặc ảnh nền](docs/migration/13-feature-regression.md).

Dùng Node.js 22 và npm 10, chạy trong frontend/. Tạo .env.local theo .env.example và đặt thêm INTERNAL_API_BASE_URL=http://localhost:3001. Đặt NEXT_PUBLIC_API_BASE_URL=http://localhost:3001 và DATABASE_URL=mysql://demo:demo@127.0.0.1:33306/craft3d khi dùng DB demo sau khi đã tạo bảng User. ADMIN_API_KEY và INTERNAL_API_SECRET chỉ dùng phía server và phải khớp backend.

~~~sh
npm ci
npm run build
npx tsc --noEmit
npm run dev
~~~

**Django sở hữu schema mới.** Prisma phía frontend chỉ dùng prisma generate. Cấm prisma db push, npm run db:push, prisma migrate và các script đồng bộ schema cũ trên DB mới. Không dùng chung DB ghi giữa Express và Django.

## Kiểm thử

`make check` chạy Django check. `make test` dùng MySQL tạm. Dành DB đó cho pytest và dùng DB riêng cho đối chiếu có seed. Xem lệnh Newman, fixture và giới hạn kiểm chứng trong [báo cáo đối chiếu API](docs/migration/10-verification.md).
