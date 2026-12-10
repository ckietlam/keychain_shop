"""Reconcile pending COD edits under the same order lock as cancellation."""

from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.catalog.models import Product, ProductVariant
from apps.core.authentication import Principal

from .checkout import StockService
from .models import Order, OrderItem
from .pricing import history


def editable(order: Order) -> None:
    if (order.payment_method, order.status, order.payment_status) != (
        "COD",
        "PENDING",
        "PENDING",
    ):
        raise ValidationError("Chỉ được chỉnh sửa đơn COD đang chờ.")


def recalculate(order: Order, actor: Principal, note: str) -> None:
    """Preserve price snapshots, including the shipping threshold."""
    order.subtotal = sum(
        (line.unit_price + line.customization_fee) * line.quantity
        for line in order.products.all()
    )
    order.shipping_fee = 30000 if 0 < order.subtotal < 300000 else 0
    order.total = order.shipping_fee + order.subtotal
    if order.total > 2147483647:
        raise ValidationError("Tổng tiền vượt giới hạn.")
    history(order, actor.email or "ADMIN", note, order.status)
    order.save()
    order.payments.filter(provider="COD", status="PENDING").update(amount=order.total)


@transaction.atomic
def edit(uid: str, actor: Principal, data: dict | None) -> OrderItem | None:
    """None removes just this line. Existing order and product IDs are immutable."""
    order_id = get_object_or_404(OrderItem, pk=uid).customer_order_id
    order = get_object_or_404(Order.objects.select_for_update(), pk=order_id)
    editable(order)
    line = get_object_or_404(
        OrderItem.objects.select_for_update(), pk=uid, customer_order=order
    )
    quantity = 0
    if data is not None:
        if any(
            data.get(key, value) != value
            for key, value in (
                ("customerOrderId", order.id),
                ("productId", line.product_id),
                ("variantId", line.variant_id),
            )
        ):
            raise ValidationError(
                "Không thể chuyển dòng hàng sang đơn hoặc sản phẩm khác."
            )
        quantity = serializers.IntegerField(
            min_value=1, max_value=2147483647
        ).run_validation(data.get("quantity", line.quantity))
    if line.variant_id and line.snapshot_source != "CHECKOUT_PREORDER":
        Product.objects.select_for_update().get(pk=line.product_id)
        delta = quantity - line.quantity
        if not ProductVariant.objects.filter(
            pk=line.variant_id, stock__gte=max(delta, 0)
        ).update(stock=F("stock") - delta):
            raise ValidationError("Insufficient stock")
        StockService.sync({line.product_id})
    if data is None:
        line.delete()
    else:
        line.quantity = quantity
        line.save(update_fields=["quantity"])
    recalculate(order, actor, f"Dòng {uid} · số lượng {quantity}")
    return line if data is not None else None
