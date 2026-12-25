"""Transactional checkout, conditional inventory and request replay."""

import hashlib
import json
from datetime import timedelta

from django.db import transaction
from django.db.models import F, Q
from django.utils.timezone import now
from rest_framework.exceptions import ValidationError

from apps.catalog.models import Product, ProductVariant
from apps.core.authentication import Principal
from apps.core.models import Operation
from apps.notifications.models import Message
from apps.notifications.outbox import EmailOutboxService
from apps.payments.providers import SepayProvider, SepayUnavailable, checkout_session

from .models import Order, OrderItem, Payment
from .pricing import create_order, snapshot
from .serializers import OrderInput


class StockService:
    @staticmethod
    def sync(product_ids: set[str]) -> None:
        for pid in sorted(product_ids):
            available = (
                ProductVariant.objects.filter(product_id=pid, is_active=True)
                .filter(Q(stock__gt=0) | Q(allow_preorder=True))
                .exists()
            )
            Product.objects.filter(id=pid).update(in_stock=int(available))

    @classmethod
    def reserve(cls, items: list[dict], actor: Principal | None) -> list[OrderItem]:
        """Lock parents and variants in stable order, including repeated cart lines."""
        ids = sorted({item["productId"] for item in items})
        products = {
            p.id: p
            for p in Product.objects.select_for_update()
            .filter(id__in=ids, is_active=True)
            .order_by("id")
        }
        variants = {}
        for v in (
            ProductVariant.objects.select_for_update()
            .filter(product_id__in=ids, is_active=True)
            .order_by("id")
        ):
            variants.setdefault(v.product_id, {})[v.id] = v
        lines = []
        for item in items:
            product = products.get(item["productId"])
            if not product:
                raise ValidationError("Product not found or inactive")
            options = variants.get(product.id, {})
            variant = options.get(item.get("variantId"))
            if not variant and (options or item.get("variantId")):
                raise ValidationError(
                    "Variant required"
                    if not item.get("variantId")
                    else "Variant unavailable"
                )
            line = snapshot(product, variant, item, actor)
            if variant:
                changed = ProductVariant.objects.filter(
                    pk=variant.id, stock__gte=line.quantity
                ).update(stock=F("stock") - line.quantity)
                if not changed:
                    if not variant.allow_preorder:
                        raise ValidationError("Insufficient stock")
                    line.snapshot_source = "CHECKOUT_PREORDER"
            lines.append(line)
        cls.sync(set(variants))
        return lines

    @classmethod
    def restore(cls, order: Order) -> None:
        """Called exactly once while transitioning a locked order to cancelled."""
        lines = list(
            order.products.exclude(snapshot_source="CHECKOUT_PREORDER")
            .exclude(variant_id=None)
            .order_by("variant_id")
        )
        ids = {line.product_id for line in lines}
        list(Product.objects.select_for_update().filter(id__in=ids).order_by("id"))
        for line in lines:
            ProductVariant.objects.filter(id=line.variant_id).update(
                stock=F("stock") + line.quantity
            )
        cls.sync(ids)


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()


class OrderService:
    @staticmethod
    @transaction.atomic
    def checkout(
        body: dict, key: str, actor: Principal | None
    ) -> tuple[int, dict, bool]:
        """Serialize duplicates on a unique operation row in the same transaction."""
        form = OrderInput(data=body)
        if not form.is_valid():
            return 400, {"error": "Validation failed", "details": form.errors}, False
        data = form.validated_data
        if len(key) > 191:
            raise ValidationError("Invalid Idempotency-Key")
        fingerprint = digest([actor.id if actor else None, body])
        instant = now()
        kind = "checkout" if key else "duplicate"
        identity = key or digest([data["email"], data["phone"]])
        op, created = Operation.objects.select_for_update().get_or_create(
            kind=kind,
            key=identity,
            defaults={"status": "PROCESSING", "locked_at": instant},
        )
        if not created and (not op.expires_at or op.expires_at > instant):
            if not key:
                return (
                    409,
                    {
                        "error": "Duplicate order detected",
                        "details": "Đơn hàng tương tự vừa được tạo. Vui lòng sử dụng Idempotency-Key hoặc chờ giây lát.",
                    },
                    False,
                )
            if op.payload_hash != fingerprint:
                return 422, {"error": "Idempotency key payload mismatch"}, False
            if op.status == "COMPLETED":
                # Never reopen a cached payment form after payment, cancellation or a switch to COD.
                if op.data.get("checkoutSession"):
                    current = Order.objects.select_for_update().get(pk=op.order_id)
                    if (
                        current.status == "CANCELLED"
                        or current.payment_method == "COD"
                        or current.payment_status != "PENDING"
                        or not SepayProvider.configured()
                    ):
                        return (
                            op.status_code,
                            {
                                **op.data,
                                "status": current.status,
                                "paymentMethod": current.payment_method,
                                "paymentStatus": current.payment_status,
                                "checkoutSession": None,
                            },
                            True,
                        )
                return op.status_code, op.data, True
            if (
                op.status == "PROCESSING"
                and op.locked_at
                and op.locked_at > instant - timedelta(seconds=30)
            ):
                return 409, {"error": "Order processing in progress"}, False
        if data["paymentMethod"] != "COD" and not SepayProvider.configured():
            raise SepayUnavailable()
        lines = StockService.reserve(data["items"], actor)
        order = create_order(data, lines, actor)
        for line in lines:
            line.customer_order = order
        OrderItem.objects.bulk_create(lines)
        provider = "COD" if order.payment_method == "COD" else "SEPAY"
        Payment.objects.create(
            order=order,
            provider=provider,
            amount=order.total,
            txn_ref=f"{provider}-{order.order_code}",
        )
        EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
        if provider == "SEPAY":
            EmailOutboxService.enqueue(order, "PAYMENT_INSTRUCTIONS")
        if order.user_id:
            Message.objects.create(
                channel="notification",
                user_id=order.user_id,
                type="ORDER_UPDATE",
                title="Đặt hàng thành công",
                message=f"Đã nhận đơn {order.order_code}",
                metadata={"orderId": order.id},
            )
        result = {
            "id": order.id,
            "orderCode": order.order_code,
            "subtotal": order.subtotal,
            "shippingFee": order.shipping_fee,
            "total": order.total,
            "status": order.status,
            "paymentMethod": order.payment_method,
            "paymentStatus": order.payment_status,
            "checkoutSession": checkout_session(order),
            "message": "Order created successfully",
        }
        op.status = "COMPLETED"
        op.payload_hash = fingerprint
        op.order_id = order.id
        op.data = result
        op.status_code = 201
        op.locked_at = instant
        op.completed_at = now()
        op.expires_at = instant + (
            timedelta(hours=24) if key else timedelta(seconds=30)
        )
        op.save()
        return 201, result, False
