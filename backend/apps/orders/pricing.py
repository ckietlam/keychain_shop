"""Price and snapshot lines from the database only."""

import secrets

from django.db import IntegrityError, transaction
from django.utils.timezone import localdate, now
from rest_framework.exceptions import ValidationError

from apps.accounts.models import new_id
from apps.catalog.models import Product, ProductVariant
from apps.core.authentication import Principal
from apps.core.storage import private_key, storage

from .models import Order, OrderItem


def generate_code() -> str:
    suffix = "".join(
        secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(4)
    )
    return f"MK-{localdate():%y%m%d}-{suffix}"


def history(order: Order, actor: str, note: str, previous: str | None = None) -> None:
    """Append an audit event while holding the order lock."""
    order.history.append(
        {
            "id": new_id(),
            "orderId": order.id,
            "fromStatus": previous,
            "toStatus": order.status,
            "note": note,
            "changedBy": actor,
            "createdAt": now()
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
        }
    )


def snapshot(
    product: Product,
    variant: ProductVariant | None,
    item: dict,
    actor: Principal | None,
) -> OrderItem:
    """Validate customization and persist the exact purchased attributes."""
    text = item.get("customText") or ""
    if text and (
        not product.is_customizable or len(text) > product.max_custom_text_length
    ):
        raise ValidationError("Nội dung khắc không hợp lệ.")
    if item.get("customQrUrl") and not product.allow_custom_qr:
        raise ValidationError("Sản phẩm không hỗ trợ mã QR.")
    if item.get("customImageUrl"):
        key, owner = private_key(item["customImageUrl"])
        if (
            not product.allow_custom_image
            or not actor
            or (not actor.is_admin and actor.id != owner)
            or not storage().exists(key)
        ):
            raise ValidationError("Ảnh tùy chỉnh không hợp lệ.")
    price = variant.price if variant else product.price
    if price <= 0:
        raise ValidationError("Invalid price")
    return OrderItem(
        product=product,
        variant=variant,
        quantity=item["quantity"],
        unit_price=price,
        product_title=product.title,
        size_label=variant.size_label if variant else None,
        sku=variant.sku if variant else None,
        material=variant.material if variant else None,
        color=variant.color if variant else None,
        custom_text=text or None,
        custom_font=item.get("customFont") or None,
        custom_color=item.get("customColor") or None,
        clasp_type=item.get("claspType") or None,
        custom_qr_url=item.get("customQrUrl") or None,
        custom_image_url=item.get("customImageUrl") or None,
        customization_fee=0,
    )


def create_order(data: dict, lines: list[OrderItem], actor: Principal | None) -> Order:
    """Keep shipping and all monetary amounts in integer VND."""
    subtotal = sum(
        (item.unit_price + item.customization_fee) * item.quantity for item in lines
    )
    shipping = 0 if subtotal >= 300000 else 30000
    if subtotal + shipping > 2147483647:
        raise ValidationError("Tổng tiền vượt giới hạn.")
    values = {
        f.name: data[f.column]
        for f in Order._meta.fields
        if f.column in data and data[f.column] is not None
    }
    values.update(
        user_id=actor.id if actor else None,
        subtotal=subtotal,
        shipping_fee=shipping,
        total=subtotal + shipping,
        payment_status="PENDING",
        status="PENDING" if data["paymentMethod"] == "COD" else "PENDING_PAYMENT",
    )
    for attempt in range(5):
        order = Order(order_code=generate_code(), **values)
        history(
            order,
            (actor.id or "ADMIN") if actor else "CUSTOMER",
            "Đơn hàng được khởi tạo thành công",
        )
        try:
            with transaction.atomic():
                order.save(force_insert=True)
            return order
        except IntegrityError as exc:
            if exc.args[0] != 1062 or attempt == 4:
                raise
    raise RuntimeError("Order code generation failed")
