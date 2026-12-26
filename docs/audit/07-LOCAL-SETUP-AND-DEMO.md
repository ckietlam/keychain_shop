# 07 · Chạy Craft3D trên Windows và VS Code

**Chọn native trên máy này.** Đã thử Python 3.13.17, Node 26.13.0, npm 11.20.0, MySQL Community 8.0.46 ZIP x64, PowerShell và Edge. Bàn giao nhắm Python 3.12 và Node 22/npm 10. Docker chưa sẵn dùng. Các server audit là tạm, đã dừng sau kiểm tra.

**Phân biệt bằng chứng**. Đã chạy các công cụ, tham số chính và bài test ghi rõ bên dưới trong bản sao. Bố trí `E:\CraftLab`, file lab.json và lệnh dựng lại là **đề xuất** có đổi đường dẫn, chưa chạy nguyên khối. Dùng PowerShell 7. Không chạy trên DB đã có dữ liệu. Nếu đã chuẩn bị xong xem mục 6.

## 0. Mở lại đúng bản sao audit nếu thư mục tạm còn trên máy

Tùy chọn ngắn để xem bản đã kiểm. Các tiến trình đã dừng. Bản sao cố định tại commit audit, không đồng bộ thay đổi sau này của repo. Chỉ có dữ liệu giả và các đơn audit, không phù hợp đo baseline sạch. Không nộp hoặc chia sẻ thư mục lab vì chứa cấu hình và khóa test. Có thể bị hệ thống dọn nên vẫn cần mục 1–6 cho môi trường riêng. Các khối dưới ghép lại các lệnh đã chạy, chưa chạy lại nguyên chuỗi sau khi dừng.

Trong **mỗi terminal** chạy trước

```powershell
$w = Join-Path $HOME '.codex\visualizations\2026\12\23\01a2a3d7-6453-7c23-9799-fb4475e1941b'
Set-Location -LiteralPath $w -ErrorAction Stop
if (!(Test-Path .\cfg.json)) { throw 'Không còn lab, xem mục 1' }
$cfg = Get-Content .\cfg.json -Raw | ConvertFrom-Json -AsHashtable
foreach ($k in $cfg.Keys) { [Environment]::SetEnvironmentVariable($k,$cfg[$k],'Process') }
$py = "$w\v\Scripts\python.exe"
$env:PYTHONUTF8 = '1'
```

Chỉ chạy khi 33306, 3001, 3000, 1025 và 8025 chưa dùng. Mỗi nhóm ở một terminal sau khối trên. Chờ mỗi server ready rồi mở nhóm kế tiếp.

```powershell
# 1. MySQL audit cũ riêng, mode 1, không init
$d = (New-Object -ComObject Scripting.FileSystemObject).GetFolder("$w\mysql-8.0.46-winx64").ShortPath
if (!(Test-Path "$d\auditdb\auto.cnf")) { throw 'Thiếu data audit' }
& "$d\bin\mysqld.exe" --no-defaults --no-monitor "--basedir=$d" "--tmpdir=$d\temp" "--datadir=$d\auditdb" --console --port=33306 --bind-address=127.0.0.1 --mysqlx=OFF --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
```

```powershell
# 2. API
Set-Location backend
& $py manage.py runserver 127.0.0.1:3001 --noreload
```

```powershell
# 3. Web đã build
Set-Location frontend
npm.cmd run start -- --hostname 127.0.0.1 --port 3000
```

```powershell
# 4. SMTP local. Chỉ dùng khi cert còn hạn, không có cấu hình relay
if (Get-ChildItem Env:MP_*) { throw 'Kiểm tra cấu hình Mailpit trước' }
.\capture\mailpit.exe --disable-version-check --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 --smtp-tls-cert local.crt --smtp-tls-key local.key --smtp-require-starttls --smtp-disable-rdns
```

```powershell
# 5. Worker. Dùng đường dẫn một cấp do lab không có src
Set-Location backend
$env:MOCK_EMAIL='false'
$env:MAIL_HOST='127.0.0.1'
$env:MAIL_PORT='1025'
$env:MAIL_USERNAME=''
$env:MAIL_PASSWORD=''
$env:MAIL_FROM_ADDRESS='shop@example.invalid'
$env:SSL_CERT_FILE='..\local.crt'
& $py manage.py processoutbox
```

Đăng ký khách mới trên web. Để thử Admin, dùng terminal khác đã nạp biến, chạy `Set-Location backend` rồi `& $py manage.py createadmin viva@example.invalid` một lần và tự nhập mật khẩu riêng. Không dùng tài khoản thật. Cert audit có hạn 3 ngày từ lúc tạo. Nếu hết hạn dùng cặp mới theo mục 5 trong môi trường mới.

**Dừng riêng bản audit ở mục 0**. Ctrl+C trong các terminal worker, Mailpit, web, API. Từ terminal khác sau khi nạp khối đầu mục 0, dừng DB đúng datadir như đã làm cuối audit. Không áp dụng đoạn này cho instance mới ở mục 1.

```powershell
@'
import pathlib, MySQLdb
key = pathlib.Path("root.tmp").read_text()
c = MySQLdb.connect(host="127.0.0.1",port=33306,user="root",passwd=key)
q = c.cursor()
q.execute("SELECT @@datadir")
if not pathlib.Path(q.fetchone()[0]).samefile("mysql-8.0.46-winx64/auditdb"):
    raise SystemExit("Unexpected instance")
q.execute("SHUTDOWN")
'@ | & $py -
```

## 1. Dựng bản sao một lần

Mở VS Code tại repo. Nếu có thay đổi chưa commit cần bảo vệ thì lưu bản sao riêng vì git archive chỉ lấy HEAD. Kiểm tra không có tiến trình khác dùng các cổng. Nếu thư mục lab đã tồn tại, chọn đường dẫn mới ở mọi terminal.

```powershell
Set-Location 'E:\Test\Test Game\keychain_shop'
git status --short --branch
Get-Command python,node,npm.cmd
Get-NetTCPConnection -State Listen | Where-Object LocalPort -In 3000,3001,33306,1025,8025
$lab = 'E:\CraftLab'
if (Test-Path $lab) { throw 'Chọn thư mục mới' }
New-Item -ItemType Directory -Path $lab
git archive --format=zip --output="$lab\code.zip" HEAD
Expand-Archive "$lab\code.zip" "$lab\src"
Set-Location $lab
python -m venv v
.\v\Scripts\python.exe -m pip install --only-binary=:all: -c src/backend/requirements/dev.lock -r src/backend/requirements/dev.txt
.\v\Scripts\python.exe -m pip check
```

Đã thử venv và pip với constraints. Giải nén MySQL ZIP chính thức để có `E:\CraftLab\mysql\bin\mysqld.exe`, kiểm chữ ký Oracle. Đặt Mailpit portable tại `E:\CraftLab\mailpit.exe`. Cách tạo chứng chỉ ở mục 5 dùng Git for Windows có OpenSSL. Cần mạng khi cài.

## 2. Terminal DB

Đã thử MySQL portable trên loopback. Web dùng mode 1, pytest xanh toàn bộ trên instance riêng mode 2. Khuyến nghị mode 2 ngay khi init DB Windows **mới** để giữ tên mixed case. Không đổi mode của datadir cũ.

```powershell
Set-Location E:\CraftLab
$d = "$PWD\mysql"
if (Test-Path "$d\labdata") { throw 'Đã có data, bỏ qua init' }
New-Item -ItemType Directory "$d\labtmp"
& "$d\bin\mysqld.exe" --no-defaults "--basedir=$d" "--datadir=$d\labdata" "--tmpdir=$d\labtmp" --lower-case-table-names=2 --initialize-insecure --console
if ($LASTEXITCODE -ne 0) { throw 'Init lỗi' }
```

**Chạy mỗi lần**. Giữ mở. Khi khởi tạo mới, sang bước 3 ngay sau ready for connections để đặt mật khẩu root. Chỉ áp dụng trong lab cá nhân.

```powershell
Set-Location E:\CraftLab
$d = "$PWD\mysql"
& "$d\bin\mysqld.exe" --no-defaults --no-monitor "--basedir=$d" "--datadir=$d\labdata" "--tmpdir=$d\labtmp" --lower-case-table-names=2 --port=33306 --bind-address=127.0.0.1 --mysqlx=OFF --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci --console
```

## 3. Terminal API

**Provisioning đề xuất, chỉ một lần**. Tạo cấu hình lab ngoài src, không in giá trị. Tệp plaintext chứa khóa lab và mật khẩu quản trị lab, chỉ cho tài khoản chủ máy đọc. Không đưa file vào repo hoặc gói nộp. Đã kiểm cách xác minh @@datadir và tạo schema qua mysqlclient trên instance riêng.

```powershell
Set-Location E:\CraftLab
@'
from pathlib import Path
import json, secrets, MySQLdb
if Path("lab.json").exists(): raise SystemExit("Đã cấu hình")
c = MySQLdb.connect(host="127.0.0.1",port=33306,user="root")
q = c.cursor()
q.execute("SELECT @@datadir")
if not Path(q.fetchone()[0]).samefile("mysql/labdata"): raise SystemExit("Sai DB")
cfg = {k:secrets.token_hex(32) for k in
       "DB_PASSWORD DJANGO_SECRET_KEY NEXTAUTH_SECRET JWT_SECRET ADMIN_API_KEY INTERNAL_API_SECRET".split()}
cfg.update(DB_NAME="craftaudit",DB_USER="lab",DB_HOST="127.0.0.1",DB_PORT="33306",
           MOCK_EMAIL="true",NEXTAUTH_URL="http://localhost:3000",FRONTEND_URL="http://localhost:3000",
           INTERNAL_API_BASE_URL="http://127.0.0.1:3001",
           NEXT_PUBLIC_API_BASE_URL="http://localhost:3001",
           DATABASE_URL="mysql://lab:"+cfg["DB_PASSWORD"]+"@127.0.0.1:33306/craftaudit")
root = secrets.token_hex(32)
with open("lab.json","x") as f:
    json.dump(dict(env=cfg,root=root),f)
q.execute("ALTER USER 'root'@'localhost' IDENTIFIED BY %s",(root,))
q.execute("CREATE DATABASE craftaudit")
q.execute("CREATE USER 'lab'@'localhost' IDENTIFIED BY %s",(cfg["DB_PASSWORD"],))
for db in ["craftaudit","test_craftaudit"]:
    q.execute(f"GRANT ALL ON {db}.* TO 'lab'@'localhost'")
'@ | .\v\Scripts\python.exe -
```

**Nạp biến ở đầu mỗi terminal API, web, worker và test**. Django native đọc biến process. Backend và Prisma cần chung schema, ADMIN_API_KEY và INTERNAL_API_SECRET khớp hai phía nhưng tách biệt, đủ 16 ký tự trở lên, khác NEXTAUTH_SECRET. JWT_SECRET độc lập tối thiểu 32 byte. Không đưa secret vào NEXT_PUBLIC_*. Không sửa .env đang dùng. Mẫu nạp biến đề xuất

```powershell
$lab = 'E:\CraftLab'
Set-Location "$lab\src"
$py = "$lab\v\Scripts\python.exe"
$cfg = (Get-Content "$lab\lab.json" -Raw | ConvertFrom-Json -AsHashtable).env
foreach ($k in $cfg.Keys) { [Environment]::SetEnvironmentVariable($k,$cfg[$k],'Process') }
$env:DJANGO_SETTINGS_MODULE = 'config.settings.dev'
$env:PYTHONUTF8 = '1'
$env:NEXT_TELEMETRY_DISABLED = '1'
$env:PUBLIC_UPLOADS = "$lab\src\frontend\public\uploads"
```

**Sau nạp biến**. Đã chạy các lệnh Django dưới đây trừ createadmin tương tác. Audit tạo Admin qua save_account, pytest kiểm commands. createadmin đề xuất dùng prompt ẩn. Chỉ tạo Admin một lần.

```powershell
Set-Location backend
& $py manage.py check
& $py manage.py migrate
& $py manage.py showmigrations
& $py manage.py makemigrations --check --dry-run
& $py manage.py seed_demo
& $py manage.py createadmin staff@example.invalid
& $py manage.py runserver 127.0.0.1:3001 --noreload
```

Giữ mở. Chờ [health](http://localhost:3001/health) trả OK. seed_demo không phục hồi kho đã dùng. Nếu đã có tài khoản giả, có thể dùng makeadmin rồi logout và login lại.

## 4. Terminal web

Nạp biến mục 3 rồi chạy. Đã thử npm ci tắt lifecycle scripts và generate Prisma rõ ràng. `npm.cmd` tránh lỗi npm.ps1. Không dùng db push, db:push hoặc prisma migrate.

```powershell
Set-Location frontend
npm.cmd ci --ignore-scripts --no-audit --no-fund
npm.cmd run db:generate
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Giữ mở. Có thể dừng dev bằng Ctrl+C, chạy `npm.cmd run build` rồi `npm.cmd run start -- --hostname 127.0.0.1 --port 3000`. Đã thử build và Next start. Tránh build khi dev đang dùng .next. Dùng localhost trong trình duyệt để cùng origin, cookie và localStorage. Thay NEXT_PUBLIC_API_BASE_URL thì cần build lại.

## 5. Terminal Mailpit và terminal worker

Đã thử Mailpit loopback có STARTTLS. `base.py:117–118` buộc TLS với cổng khác 465. Mailpit trần trên 1025 không đủ. Chỉ dùng lab sạch, không cấu hình MP_* relay hay forward. Tạo cert tạm một lần, không cài vào Windows. Đổi cặp mới khi hết hạn và kiểm lại trước demo.

```powershell
Set-Location E:\CraftLab
if ((Test-Path local.key) -or (Test-Path local.crt)) { throw 'Đã có cert, bỏ qua tạo mới' }
& 'C:\Program Files\Git\usr\bin\openssl.exe' req -config /dev/null -x509 -newkey rsa:2048 -nodes -keyout local.key -out local.crt -days 3 -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,digitalSignature,keyEncipherment' -addext 'subjectKeyIdentifier=hash'
```

```powershell
Set-Location E:\CraftLab
.\mailpit.exe --disable-version-check --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 --smtp-tls-cert local.crt --smtp-tls-key local.key --smtp-require-starttls --smtp-disable-rdns
```

**Worker**. Nạp biến mục 3. Đường dẫn tương đối tính từ backend. Audit có backend ngay dưới lab nên dùng `..\local.crt`. Mẫu dưới có thêm thư mục src. Dùng `--once` **sau khi đặt hàng**, đã thử. Muốn polling liên tục thì bỏ `--once` và giữ terminal mở, mặc định nghỉ 5 giây. Django web có thể giữ mock vì chỉ enqueue. Không chạy worker mock song song trên cùng hàng đợi.

```powershell
Set-Location backend
$env:MOCK_EMAIL = 'false'
$env:MAIL_HOST = '127.0.0.1'
$env:MAIL_PORT = '1025'
$env:MAIL_USERNAME = ''
$env:MAIL_PASSWORD = ''
$env:MAIL_FROM_ADDRESS = 'shop@example.invalid'
$env:SSL_CERT_FILE = '..\..\local.crt'
if (!(Test-Path $env:SSL_CERT_FILE)) { throw 'Sai đường dẫn cert' }
& $py manage.py processoutbox --once
```

Mở [Mailpit](http://127.0.0.1:8025). Nếu kết quả 0, kiểm tra PENDING, FAILED chưa đến giờ, EXHAUSTED hoặc SENT do mock. Xem [SMTP ngoài và retry](06-CHECKOUT-EMAIL-ADMIN.md).

## 6. Sau restart và demo

1. Chạy lệnh DB mỗi lần → nạp biến API, cd backend, runserver → nạp biến web, cd frontend, dev hoặc start → Mailpit với cert còn hạn → worker. Không init, migrate, seed, tạo Admin hay npm ci lại nếu source và môi trường không đổi. Ba process cho shop, thêm hai process cho mail liên tục.
2. Kiểm [health](http://localhost:3001/health), [JSON sản phẩm](http://localhost:3001/api/slugs/moc-khoa-ten-cua-ban) và [shop](http://localhost:3000/shop). Dùng profile riêng cho khách và Admin, login sát giờ do session 15 phút.
3. [Đăng ký](http://localhost:3000/register) tài khoản giả → [login](http://localhost:3000/login) → [sản phẩm](http://localhost:3000/product/moc-khoa-ten-cua-ban) → [ướm ảnh và export](05-VIRTUAL-TRY-ON.md). Chọn 6 cm, [giỏ](http://localhost:3000/cart), [checkout](http://localhost:3000/checkout), COD, kiểm 75.000 và mã đơn.
4. Mở Mailpit, [tra cứu](http://localhost:3000/order-lookup) bằng mã + liên hệ. Trước khi sửa MAIL-02 và ORD-01 đừng dựa vào link mở tab mới hoặc [lịch sử](http://localhost:3000/orders).
5. [Admin users](http://localhost:3000/admin/users), [Admin orders](http://localhost:3000/admin/orders). Chỉ rõ tiền chưa thu. [Dashboard](http://localhost:3000/admin) hiện số tĩnh. Giải thích checkout.py và worker.py trong VS Code.
6. Dừng worker, Mailpit, Next, Django bằng Ctrl+C trong terminal tương ứng. Dừng MySQL lab bằng client quản trị đúng instance sau khi kiểm tra port/datadir. Giữ bản backup riêng. Không nộp lab.json, cert/key, dump, email, uploads, logs hoặc dependency folders.

## 7. Test và xử lý lỗi

Nạp biến ở terminal riêng. Chỉ chạy pytest khi đã xác nhận DB test riêng. Smoke tạo user giả.

```powershell
Push-Location backend
& "$lab\v\Scripts\ruff.exe" check .
& $py -m pytest -q
Pop-Location
npm.cmd ci --prefix tests/api --ignore-scripts --no-audit --no-fund
node tests/api/catalog-try-on.cjs
node tests/api/frontend-smoke.cjs
```

- DB lỗi → kiểm PID, port, DB_NAME và DATABASE_URL. Không migrate để thử. Đường dẫn có dấu làm mysqld lỗi trên máy này, dùng đường dẫn ASCII hoặc ShortPath. PowerShell dùng `--host=127.0.0.1`.
- Lỗi proxy → so hiện diện và khớp secret, không log giá trị. CORS dev chấp nhận localhost. Không trộn 127.0.0.1 với localhost trên browser.
- Offline → giữ npm packages, Prisma engines, ảnh, model, WASM, DB và .next build sẵn. Inter có thể cần mạng khi build. Không cần OAuth, Azure, SePay hoặc SMTP ngoài. Chưa thử reboot mất mạng hoàn toàn.
- Newman cần fixture theo ID, xem [03](03-FEATURE-AUDIT.md). backup_database gọi mariadb-dump, không giả định đã có trên Windows.

## 8. Docker Compose, đề xuất chưa chạy

Cần Docker Desktop Linux containers và Compose hỗ trợ env_file.required. Dùng bản sao riêng. Kiểm project, volume, bind mount, env, port trước. Chọn tên khác nếu đã tồn tại. Không chạy cùng native trên cùng cổng. Không in compose config chứa khóa. Đặt các khóa server trong backend/.env mới của bản sao. DB_PASSWORD cho Compose phải đặt ở shell, đồng bộ Prisma. Compose override DB_* thành db:3306, DB craft3d, user demo. Prisma host dùng 127.0.0.1:33306 cùng DB đó. Không dùng nguyên DATABASE_URL native.

```powershell
Set-Location E:\CraftLab\src
$env:COMPOSE_PROJECT_NAME = 'craft3d_course_new'
docker compose version
docker compose ls
docker volume ls
docker compose config --quiet
docker compose config --services
docker compose config --volumes
# Sau khi kiểm riêng cấu hình và volume mới
docker compose build backend
docker compose up -d --wait db
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py seed_demo
docker compose run --rm backend python manage.py createadmin staff@example.invalid
docker compose up -d backend
docker compose ps
```

Frontend vẫn chạy trên host. Compose không có worker. `docker compose exec backend python manage.py processoutbox --once` chỉ chứng minh mock khi chưa cấu hình SMTP. Loopback trong container không trỏ Mailpit host. Có thể chạy worker native theo mục 5 với DB của Compose. Dừng đúng project bằng `docker compose stop`, sau reboot nạp đúng project/env và dùng `docker compose start`. Không xóa volume.
