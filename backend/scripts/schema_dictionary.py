"""Generate the field inventory through Django's registered model metadata."""

import django
from django.apps import apps
from django.db import models

MEANINGS = {
    "id": "Định danh bản ghi",
    "created_at": "Thời điểm tạo",
    "updated_at": "Lần cập nhật",
    "status": "Trạng thái",
    "user": "Tài khoản liên quan",
    "email": "Địa chỉ email",
    "password": "Hash bcrypt hoặc NULL cho OAuth",
    "name": "Tên",
    "lastname": "Họ và tên đệm",
    "role": "Vai trò tài khoản",
    "phone": "Số điện thoại",
    "address": "Địa chỉ",
    "images": "Danh sách ảnh và liên kết biến thể",
    "history": "Lịch sử chuyển trạng thái",
    "data": "Dữ liệu batch hoặc kết quả idempotency",
    "lease": "Mã giữ quyền xử lý email",
    "price": "Giá bán VND",
    "cost_price": "Giá vốn VND",
    "unit_price": "Đơn giá snapshot VND",
    "stock": "Số lượng tồn",
    "amount": "Số tiền VND",
    "total": "Tổng tiền VND",
    "subtotal": "Tiền hàng VND",
    "shipping_fee": "Phí giao hàng VND",
    "kind": "Loại bản ghi dùng chung",
    "key": "Khóa idempotency",
    "channel": "Kênh thông báo hoặc email",
    "quantity": "Số lượng mua",
    "source_id": "Mã danh mục hoặc merchant ở Express",
}

django.setup()
print("# Từ điển cột Django")
print("\nSinh từ metadata model. Xem model để tra mặc định và chỉ mục ghép.")
for model in sorted(apps.get_models(), key=lambda model: model._meta.db_table):
    print(f"\n## {model._meta.db_table}\n")
    print("| Cột | Kiểu | Ràng buộc | Ý nghĩa |\n|---|---|---|---|")
    for field in model._meta.local_fields:
        source = field.target_field if isinstance(field, models.ForeignKey) else field
        size = f"({source.max_length})" if getattr(source, "max_length", None) else ""
        constraints = ["NULL" if field.null else "Bắt buộc"]
        if field.primary_key:
            constraints.append("PK")
        elif field.unique:
            constraints.append("Unique")
        if field.is_relation:
            constraints.append(f"FK {field.related_model._meta.db_table}")
        meaning = MEANINGS.get(field.name, field.verbose_name)
        print(
            f"| {field.column} | {source.get_internal_type()}{size} | {', '.join(constraints)} | {meaning} |"
        )
print(
    "\n## django_migrations\n\nDjango ghi id, app, name và applied để theo dõi migration đã áp dụng."
)
