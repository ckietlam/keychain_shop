"""Administrator-only order queries and transitions."""

from datetime import date, timedelta
from math import ceil

from django.conf import settings
from django.db import transaction
from django.db.models import Q, QuerySet, Sum
from django.shortcuts import get_object_or_404
from django.utils.timezone import localdate, now
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import new_id
from apps.catalog.queries import number
from apps.core.permissions import IsAdminKey
from apps.notifications.models import Message
from apps.notifications.outbox import EmailOutboxService
from apps.notifications.templates import TEMPLATES

from .checkout import StockService
from .models import Order
from .pricing import history
from .queries import fields, find, orders, render

NEXT = {
    "PENDING": {"CONFIRMED", "CANCELLED"},
    "PENDING_PAYMENT": {"CONFIRMED", "CANCELLED"},
    "CONFIRMED": {"PROCESSING", "CANCELLED"},
    "PROCESSING": {"SHIPPED", "CANCELLED"},
    "SHIPPED": {"DELIVERED", "CANCELLED"},
    "DELIVERED": set(),
    "CANCELLED": set(),
}
EVENTS = frozenset(TEMPLATES)


def dated(params: dict) -> QuerySet:
    rows = orders()
    if params.get("startDate") or params.get("endDate"):
        for name, op in (("startDate", "gte"), ("endDate", "lte")):
            if params.get(name):
                try:
                    rows = rows.filter(
                        **{
                            "created_at__date__" + op: date.fromisoformat(
                                params[name][:10]
                            )
                        }
                    )
                except ValueError as exc:
                    raise ValidationError("Invalid date") from exc
    elif params.get("dateRange") == "today":
        rows = rows.filter(created_at__date=localdate())
    elif params.get("dateRange") in ("7d", "30d"):
        rows = rows.filter(
            created_at__gte=now() - timedelta(days=int(params["dateRange"][:-1]))
        )
    return rows


def listing(params: dict) -> dict:
    rows = dated(params)
    for key, field in [
        ("status", "status"),
        ("paymentMethod", "payment_method"),
        ("paymentStatus", "payment_status"),
    ]:
        if params.get(key) and params[key].upper() != "ALL":
            rows = rows.filter(**{field: params[key].upper()})
    query = (params.get("q") or params.get("query") or "").strip()
    if query:
        rows = rows.filter(
            Q(order_code__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(name__icontains=query)
            | Q(lastname__icontains=query)
            | Q(full_name__icontains=query)
        )
    page, limit = (
        number(params.get("page"), 1),
        min(number(params.get("limit"), 20), 100),
    )
    total = rows.count()
    return {
        "orders": [render(o, "list") for o in rows[(page - 1) * limit : page * limit]],
        "pagination": {
            "total": total,
            "limit": limit,
            "page": page,
            "totalPages": ceil(total / limit),
        },
    }


@transaction.atomic
def transition(uid: str, data: dict, actor: str) -> Order:
    """Guard status, stock and payment changes with the order row lock."""
    order = find(uid, True)
    old = order.status
    status = str(data.get("status", old)).upper()
    if status != old and status not in NEXT.get(old, set()):
        raise ValidationError(
            {
                "error": "Invalid status transition",
                "details": f"Không thể chuyển trạng thái từ {old} sang {status}.",
            }
        )
    if old == status == "CANCELLED":
        raise ValidationError(
            {"error": "Cannot cancel order", "details": "Đơn hàng đã bị hủy."}
        )
    if "orderNotice" in data:
        order.order_notice = data["orderNotice"]
    if status != old:
        note = (
            data.get("reason")
            or data.get("note")
            or f"Cập nhật trạng thái sang {status}"
        )
        if status == "CANCELLED":
            StockService.restore(order)
            order.payments.filter(status="PENDING").update(status="CANCELLED")
            if order.payment_status == "PAID":
                order.payment_status = "REFUND_PENDING"
                note += " [HOÀN TIỀN THỦ CÔNG]"
        if status == "DELIVERED" and order.payment_method == "COD":
            order.payment_status = "PAID"
            order.payments.filter(provider="COD", status="PENDING").update(
                status="SUCCESS"
            )
        order.status = status
        history(order, actor, note, old)
        event = "ORDER_" + status
        if event in EVENTS:
            mail = EmailOutboxService.enqueue(order, event)
            mail.metadata.update(
                {
                    key: data[key]
                    for key in ("trackingCode", "carrier", "reason", "note")
                    if key in data
                }
            )
            mail.save()
        if order.user_id:
            Message.objects.create(
                channel="notification",
                user_id=order.user_id,
                title="Cập nhật đơn hàng",
                message=f"{order.order_code} · {status}",
                type="ORDER_UPDATE",
                metadata={"orderId": order.id},
            )
    order.save()
    return order


class Staff(APIView):
    permission_classes = [IsAdminKey]


class ListOrders(Staff):
    def get(self, request: Request) -> Response:
        return Response(listing(request.query_params))


class Stats(Staff):
    def get(self, request: Request) -> Response:
        rows = dated(request.query_params)
        counts = {
            ("pendingPayment" if s == "PENDING_PAYMENT" else s.lower()): rows.filter(
                status=s
            ).count()
            for s in NEXT
        }
        revenue = (
            rows.filter(
                Q(payment_status="PAID") | Q(status="DELIVERED", payment_method="COD")
            ).aggregate(total=Sum("total"))["total"]
            or 0
        )
        return Response(
            {
                **counts,
                "paid": rows.filter(payment_status="PAID").count(),
                "total": rows.count(),
                "totalRevenue": revenue,
            }
        )


class Detail(Staff):
    def get(self, request: Request, id: str) -> Response:
        order = find(id)
        logs = []
        for m in Message.objects.filter(channel="email", order_id=order.id).order_by(
            "-created_at"
        ):
            data = fields(m)
            names = (
                "id",
                "orderId",
                "orderCode",
                "recipient",
                "status",
                "retryCount",
                "maxRetries",
                "lastError",
                "sentAt",
                "idempotencyKey",
                "createdAt",
                "updatedAt",
            )
            logs.append(
                {
                    **{name: data[name] for name in names},
                    "eventType": m.type,
                    "htmlContent": m.message,
                    "subject": m.title,
                    "textContent": (m.metadata or {}).get("textContent"),
                }
            )
        return Response(
            {
                **render(order, "admin"),
                "emailLogs": logs,
                "emailMode": "preview"
                if "locmem" in settings.EMAIL_BACKEND
                else "smtp",
            }
        )


class Status(Staff):
    def patch(self, request: Request, id: str) -> Response:
        if not request.data.get("status"):
            raise ValidationError("Missing status")
        order = transition(id, request.data, request.user.email or "ADMIN")
        message = (
            "Order cancelled successfully and stock restored"
            if order.status == "CANCELLED"
            else f"Order status updated to {order.status}"
        )
        return Response(
            {"success": True, "message": message, "order": render(order, "admin")}
        )


class Notes(Staff):
    @transaction.atomic
    def post(self, request: Request, id: str) -> Response:
        order = find(id, True)
        note = request.data.get("internalNotes", request.data.get("note", ""))
        if not isinstance(note, str):
            raise ValidationError("Invalid note")
        order.internal_notes = note.strip()
        if order.internal_notes:
            history(
                order,
                request.user.email or "ADMIN",
                "[GHI CHÚ NỘI BỘ] " + order.internal_notes,
                order.status,
            )
        order.save()
        return Response(
            {
                "success": True,
                "message": "Internal note saved successfully",
                "internalNotes": order.internal_notes,
            }
        )


class Resend(Staff):
    @transaction.atomic
    def post(self, request: Request, id: str) -> Response:
        order = find(id, True)
        outbox = request.data.get("outboxId")
        event = request.data.get("eventType") or "ORDER_CONFIRMATION"
        if outbox:
            event = get_object_or_404(
                Message, pk=outbox, order_id=order.id, channel="email"
            ).type
        if not isinstance(event, str) or event.upper() not in EVENTS:
            raise ValidationError("Invalid eventType")
        if event.upper() == "PAYMENT_INSTRUCTIONS" and (
            order.payment_method == "COD"
            or order.payment_status != "PENDING"
            or order.status == "CANCELLED"
        ):
            raise ValidationError("Đơn này không còn chờ chuyển khoản.")
        if event.upper() == "ORDER_COD" and order.payment_method != "COD":
            raise ValidationError("Đơn này không dùng COD.")
        mail = EmailOutboxService.enqueue(order, event.upper(), new_id())
        history(
            order, request.user.email or "ADMIN", f"Gửi lại email {event}", order.status
        )
        order.save()
        return Response(
            {
                "success": True,
                "message": f"Email [{event}] queued for sending to {order.email}",
                ("result" if outbox else "queueResult"): {
                    "id": mail.id,
                    "status": mail.status,
                },
            }
        )
