# 10 · Khởi động lại Craft3D Batch 01 trên Windows

Bản chạy sử dụng Python 3.13.17, MySQL Community 8.0.46, Node.js 26.13.0, npm 11.20.0, Edge và Mailpit 1.35.1. Mở VS Code ở repo `E:\Test\Test Game\keychain_shop`. Dùng PowerShell trong các terminal bên dưới.

## Môi trường trên máy này

|Thành phần|Đường dẫn hoặc địa chỉ đã dùng|
|---|---|
|Thư mục Batch 01|`%USERPROFILE%\.codex\visualizations\2026\12\23\01a2a3d7-6453-7c23-9799-fb4475e1941b\batch-01`|
|Source chạy và build|`batch-01\src\backend` và `batch-01\src\frontend`|
|Datadir mới|`batch-01\b01data`, khởi tạo với `lower_case_table_names=2`|
|Python venv và MySQL/Mailpit portable|`v\Scripts\python.exe`, `mysql-8.0.46-winx64\bin\mysqld.exe`, `capture\mailpit.exe` dưới thư mục cha của Batch 01|
|Cấu hình và chứng chỉ|`batch-01\settings.json`, `smtp.crt` và `smtp.key`, ngoài Git|
|DB demo|`127.0.0.1:33306` / `craft3d_batch01`, 10 bảng kể cả `django_migrations`|
|pytest|Cùng instance cô lập, schema `test_craft3d_batch01`, tài khoản riêng chỉ có quyền trên schema này|
|Django API|[Health](http://localhost:3001/health) và [JSON sản phẩm](http://localhost:3001/api/slugs/moc-khoa-ten-cua-ban)|
|Next.js|[Storefront](http://localhost:3000)|
|Mailpit|SMTP STARTTLS `127.0.0.1:1025` và [hộp thư](http://127.0.0.1:8025)|
|Worker|`python manage.py processoutbox --interval 2`, log `batch-01\worker.log`|

Runner xác minh `DB_HOST`, port, schema, datadir và case mode. Prisma kiểm chính kết quả truy vấn của kết nối trong `DATABASE_URL` và chỉ ra cùng host, port, schema và datadir. Lần đầu chạy `check`, `migrate --noinput`, `makemigrations --check --dry-run`, `seed_demo`. Khi khởi động lại, runner mở đúng datadir và kiểm số bảng. Giữ bộ dependencies đã kiểm tra bằng lockfile. Thư mục sha256 ghi nội dung trước build, bao gồm thay đổi ứng dụng chưa commit.

Django và worker dùng `MOCK_EMAIL=false` với SMTP cục bộ. Mailpit yêu cầu STARTTLS, chỉ nhận địa chỉ `@example.invalid`, lưu thư vào `smtp.db`, chạy với các biến MP_* được loại khỏi môi trường, không có relay/forward. Worker dùng chứng chỉ Batch 01 qua `SSL_CERT_FILE=../../smtp.crt` từ thư mục backend. Không cài chứng chỉ vào Windows. Giữ kín `settings.json` và `smtp.key`.

## Khởi động bản đã kiểm

Trong **mỗi terminal** khai báo

```powershell
$batchRoot = Join-Path $HOME '.codex\visualizations\2026\12\23\01a2a3d7-6453-7c23-9799-fb4475e1941b\batch-01'
Set-Location -LiteralPath $batchRoot
$batchPython = Join-Path (Split-Path $batchRoot -Parent) 'v\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
```

**Terminal 1**. Chạy và giữ mở đến khi thấy `READY Batch 01`. Runner lần lượt mở MySQL, Mailpit, Django, Next.js và processoutbox. Nó kiểm cổng trước khi mở tiến trình.

```powershell
& $batchPython .\lab.py start
```

**Terminal 2**. Kiểm tra service và chạy lại test tùy nhu cầu. `status` đọc đúng schema và health. `run_browser.py` mặc định tạo hai tài khoản và hai đơn COD trong lab, sau đó đối chiếu ORM. Để demo tay thì bỏ qua lệnh này và theo [báo cáo Batch 01](11-BATCH-01.md).

```powershell
& $batchPython .\lab.py status
& $batchPython .\lab.py test
& $batchPython .\run_browser.py
```

Khi đã đặt một đơn, đối chiếu log worker có `Processed successfully: 1`, sau đó mở Mailpit và tìm đúng mã đơn. Kiểm tra browser qua địa chỉ `localhost` trên cổng 3000 để cùng origin với phiên NextAuth.

## Dừng đúng instance và build lại khi source đổi

**Restart đã kiểm**. Dừng bằng `lab.py stop`, kiểm năm cổng đã giải phóng, sau đó dùng `lab.py start` với build có sẵn. MySQL, Django, Next.js, SMTP và worker đều lên lại. Hai đơn và hai thư thử đầu tiên vẫn còn. Một lượt checkout mới sau restart tiếp tục lưu đơn và nhận thư qua Mailpit. Sau kiểm thử cuối, đã dừng các tiến trình Batch 01.

Từ Terminal 2, yêu cầu runner dừng các process con nó tạo. MySQL chỉ nhận SQL `SHUTDOWN` sau khi datadir được đối chiếu. Dữ liệu lab và thư Mailpit được giữ để mở lại.

```powershell
& $batchPython .\lab.py stop
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object LocalPort -In 3000,3001,33306,1025,8025
```

Nếu vừa chỉnh repo, dừng runner trước, sau đó đồng bộ và build lại. `sync.py` dùng file tracked và untracked hiện diện trong backend, frontend và docs/api, bỏ qua .env thực tế. Thư mục src là bản chạy, sửa bài nộp trong repo. Nếu lockfile đổi, script báo sai lệch để cài lại đúng dependencies trong bản sao. Không dùng Prisma db push. Bản build đã chuẩn bị dùng `start`, không cần chạy npm install mỗi lần mở.

```powershell
& $batchPython .\sync.py
if ($LASTEXITCODE -ne 0) { throw 'Đồng bộ thất bại' }
& $batchPython .\lab.py start --build
```

Nếu runner báo cổng bận, kiểm PID bằng `Get-NetTCPConnection` và xử lý service đó ở terminal của nó. Nếu lỗi MySQL, đọc `mysql.log`. Nếu SMTP không nhận thư, kiểm `mailpit.log`, `worker.log` và đường dẫn relative tới cert. Kiểm build bằng `build.log`. PowerShell runner bao quanh các executable Windows đã có trong máy. Khi chuyển sang máy khác, cần tạo lab và khóa mới, dùng hướng dẫn môi trường trong [07](07-LOCAL-SETUP-AND-DEMO.md). Bố trí dưới `.codex\visualizations` có thể bị dọn khi hệ thống dọn dữ liệu phiên. Cert có hạn 365 ngày từ lần tạo. Chỉ thay chứng chỉ khi lab đã dừng và dùng cặp dành riêng cho môi trường này.
