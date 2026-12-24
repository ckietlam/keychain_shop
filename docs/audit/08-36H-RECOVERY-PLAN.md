# 08 · Kế hoạch phục hồi trong cửa sổ 36 giờ

Người dùng ước tính còn khoảng 36 giờ lúc giao việc, chưa có giờ đóng cổng chính xác. Audit diễn ra khoảng nửa giờ trên máy. Lấy **34 giờ kể từ khi bắt đầu sửa** làm ngân sách thận trọng, không suy ra thời điểm nộp. Kiểm tra lại giờ đóng cổng trước khi bắt đầu. Đây là kế hoạch đề xuất, chưa thực hiện batch sửa nào.

**Quyết định đầu tiên**. Giữ NextAuth, Prisma chỉ ở vùng User, Django làm chủ migrations, MySQL riêng, Try On hiện có, giỏ Zustand và Mailpit. Không làm lại website. Batch code đầu tiên là ADM-01 vì không có cách trình diễn trung thực các metric còn thiếu.

## Lịch theo thứ tự

Các đường dẫn apps dưới backend và app dưới frontend. Cột giờ tách phần thực hiện và phần test. Khi thiếu thời gian hãy cắt từ mục tùy chọn trong từng hàng.

|Mốc tính từ lúc bắt đầu|Mục tiêu và ID|File liên quan|Phụ thuộc|Làm + test|Điều kiện qua|Rủi ro và phần có thể bỏ|
|---|---|---|---|---|---|---|
|0–2h|A. Dựng lại demo, chốt baseline ENV-01, MAIL-01, QA-01|07, backend/config/settings/base.py, requirements/dev.lock, frontend/package-lock.json, config ngoài repo|DB lab mới, dependencies, cert|1,25 + 0,75h|Health, seed, 1 khách, 1 Admin, Try On ảnh, COD đến Mailpit|Sai schema, TLS. Bỏ Docker và SMTP ngoài|
|2–6h|B1. Lưu dữ liệu thật ADM-01|apps/accounts/models.py, migration mới, services.py, auth_views.py, frontend/prisma/schema.prisma, utils/authOptions.ts, app/api/register/route.ts|A, chọn user scope và nguồn event|3 + 1h|Hai nguồn tạo User có timestamp, login thành công ghi đúng 1, dữ liệu cũ nullable|Double count và lệch Prisma. Hoãn OAuth, không backfill giả|
|6–10h|B2. API và dashboard ADM-01|accounts/urls.py, views.py, tests, app/(dashboard)/admin/page.tsx, components/StatsElement.tsx|B1, proxy admin|2,5 + 1,5h|5 metric khớp DB, ca +2/+4/+2, sai quyền bị chặn, không còn số mẫu|Sai ranh giới ngày hoặc nuốt lỗi. Bỏ biểu đồ và %|
|10–12,5h|C. Gắn chủ checkout ORD-01|app/api/my-orders/route.ts làm mẫu, proxy POST mới, lib/api.ts, services/apiService.ts, tests/test_checkout.py|A, session A/B|1,5 + 1h|A thấy đúng đơn web, B không thấy, replay và guest đúng, một email|Mất key hoặc nhầm actor. Hoãn xử lý đơn guest cũ|
|12,5–13,5h|D. Link thư MAIL-02|notifications/templates.py, tests/test_outbox.py, app/order-lookup/page.tsx|A, C, Mailpit|0,5 + 0,5h|Tab mới đi đến tra cứu có mã, kiểm liên hệ, thư có đủ số tiền|Không đưa email lên URL. Bỏ redesign mail|
|13,5–16,5h|E. Kiểm kho và địa chỉ INV-01, VAL-01|orders/checkout.py, serializers.py, tests/test_checkout.py, test_pricing.py, app/checkout/page.tsx|Chốt đơn simple, alias địa chỉ|1,75 + 1,25h|Hết hàng/địa chỉ thiếu không ghi đơn, 6/8 cm đúng kho, 10 cm vẫn preorder, concurrent pass|Có ca test cũ thiếu địa chỉ. Nếu trễ ưu tiên kho, không bỏ validation trên UI|
|16,5–18h|F. Cách ly giỏ CART-01|app/_zustand/store.ts, Header.tsx, HeaderTop.tsx, useSessionTimeout.ts|Quyết định giữ hay xóa giỏ guest|1 + 0,5h|Logout không đưa giỏ A cho B, refresh đúng chủ, mua xong clear|Mất giỏ lúc login. Hoãn đồng bộ đa thiết bị|
|18–25h|G. Dự phòng và nghỉ|Tracker, log đã loại dữ liệu riêng tư|Kết quả A–F|Tối đa 1 + 0,5h xử lý phát sinh, giữ 5,5h nghỉ|Baseline mandatory ổn định|Không nhận feature mới. Chỉ xem UI-02 nếu gây crash|
|25–29,5h|H. Học và diễn tập|01, 02, 06, 09, phiên bản code sau sửa|Đóng phạm vi code|3 + 1,5h|Tự giải thích 2 call stack, 4 nguyên lý, race, số liệu thật, làm 2 bài tập|Đọc thuộc nhưng không tìm được dòng. Không cắt dưới 4h|
|29,5–34h|I. Integration, backup, đóng gói và nộp|backend/tests, docs/api, migrations, lockfiles, hướng dẫn nộp|Bản chốt, 2 profile browser|2h backup/đóng gói/nộp + 2,5h test|Chạy từ bản sạch, mở lại gói, xác nhận nộp thành công|Quên migration/asset, lẫn secret. Không cắt dưới 4h|

## Tiêu chí chuyển batch

1. Trước B1, sao lưu bản đang chạy, ghi commit và kết quả test. Chỉ thử migration additive trên DB mới. Prisma generate sau thay schema. Xem [06](06-CHECKOUT-EMAIL-ADMIN.md) để thiết kế event_id và ngày Việt Nam.
2. Trước C, ghi số nền sau login Admin. Dùng 2 khách mới, login 3+1, sai 1 lần, refresh và retry. So số trên API, UI và MySQL. Nếu chỉ tổng tài khoản đúng thì chưa đạt ADM-01.
3. Trước H, dừng thêm tính năng. Nếu chậm trên 3 giờ, bỏ INT-01, UI-01, UI-02 không chặn demo, LEG-01, fixture Newman tự động, SePay, Azure và SMTP ngoài. Các mục này vốn ngoài ngân sách bắt buộc. Tiếp theo cắt phần nâng cao của F và dùng hai profile riêng. Không gọi kịch bản thay thế là đã sửa.
4. Đợt I chạy check, dry-run, Ruff, pytest case mode phù hợp, build, Edge, flow A/B. Đối chiếu kho trước/sau, email và link mới. Chụp bằng chứng với tài khoản giả. Kiểm Git, giải nén gói ở chỗ khác, xác nhận ảnh, model .task, script WASM, requirements, lockfile, migration và hướng dẫn đều có. Loại env, khóa, log, dump thật, node_modules, venv, .next. Backup DB lab tách khỏi bài nộp. Đặt mục tiêu nộp sớm, giữ biên nhận.

Nếu quỹ thực tế còn dưới 20 giờ, giữ tối thiểu 8 giờ H/I, dành phần còn lại cho A, B và C theo thứ tự. Báo rõ phần chưa đạt nếu không đủ thời gian, không dùng số liệu giả hoặc tuyên bố đã test ngoài phạm vi.
