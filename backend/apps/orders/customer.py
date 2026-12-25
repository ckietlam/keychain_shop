"""Changes initiated by the owner while an order awaits approval or payment."""

from django.db import transaction
from django.http import Http404
from rest_framework.exceptions import ValidationError

from apps.notifications.models import Message
from apps.notifications.outbox import EmailOutboxService

from .administration import transition
from .models import Payment
from .pricing import history
from .queries import find


@transaction.atomic
def change_order(code: str, user_id: str, action: str):
    order = find(code, True)
    if not user_id or order.user_id != user_id:
        raise Http404
    if (
        order.status not in ("PENDING", "PENDING_PAYMENT")
        or order.payment_status != "PENDING"
    ):
        raise ValidationError(
            "Đơn đã thay đổi. Vui lòng tải lại để xem trạng thái mới."
        )
    if action == "cancel":
        return transition(
            order.id,
            {"status": "CANCELLED", "reason": "Khách hàng yêu cầu hủy"},
            user_id,
        )
    if action != "cod" or order.payment_method not in ("SEPAY", "SEPAY_QR"):
        raise ValidationError("Không thể đổi phương thức thanh toán của đơn này.")

    previous = order.status
    order.payments.filter(provider="SEPAY", status="PENDING").update(status="CANCELLED")
    Payment.objects.create(
        order=order,
        provider="COD",
        amount=order.total,
        txn_ref=f"COD-{order.order_code}",
    )
    order.payment_method = "COD"
    order.status = "PENDING"
    history(
        order, user_id, "Khách chuyển từ SePay sang thanh toán khi nhận hàng", previous
    )
    order.save()
    EmailOutboxService.enqueue(order, "ORDER_COD")
    Message.objects.create(
        channel="notification",
        user_id=user_id,
        type="ORDER_UPDATE",
        title="Đã chuyển sang COD",
        message=f"{order.order_code} · Thanh toán khi nhận hàng",
        metadata={"orderId": order.id},
    )
    return order
