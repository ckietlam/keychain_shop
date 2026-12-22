# Nhập, sao lưu và khôi phục dữ liệu

- `seed_demo` chạy hai lần trên MySQL 8.0.43. Mẫu danh mục có tiếng Việt và giá nguyên 45.000 VND. Mã SKU cố định giúp không chèn thêm khi chạy lại.
- `import_legacy` đọc snapshot Express riêng. Fixture đủ 18 bảng nguồn đã được nhập hai lần, số dòng trên mỗi bảng là 1 ở cả hai lần. Các dòng Event, Wishlist và MigrationAuditLog được xuất thành tệp JSON có SHA-256. Tổng tiền, ID và số phần tử JSON được đối soát.
- `backup_database` dùng `mariadb-dump --single-transaction` và xác thực qua tệp cấu hình tạm. `restore_database` kiểm SHA-256 và chỉ chạy trên `restoredb/craft3d_restore` khi trống.
- Cả DB gốc và DB khôi phục có 10 bảng, 2 sản phẩm, 1 đơn và tổng 65.000 VND. Đã sửa lỗi tham số mở file cấu hình và cấu hình xác minh TLS cho hai dịch vụ Docker demo dùng chứng chỉ tự ký.

```sh
docker compose build backend
docker compose up -d --wait db
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py seed_demo
docker compose run --rm backend python manage.py backup_database backups/demo.sql
docker compose --profile restore up -d --wait restoredb
docker compose run --rm --no-deps -e DB_HOST=restoredb -e DB_NAME=craft3d_restore -e DB_PASSWORD=demo backend python manage.py restore_database backups/demo.sql --sha256 SHA256_TU_BACKUP
```

Dùng bản backup tin cậy vì tệp SQL được thực thi khi khôi phục. Backup và archive nằm trong thư mục Git bỏ qua. Chỉ dùng dữ liệu giả cho các bước đối chiếu. DB chạy pytest cần tách khỏi DB đã nhập fixture đối chiếu. Dùng riêng cùng DB từng gây trùng dữ liệu ở lần chạy lại.
