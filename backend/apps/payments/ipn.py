"""SePay gateway callbacks, independent of browser authentication."""

import hmac
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import IntegrityError, transaction
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.outbox import EmailOutboxService
from apps.orders.models import Order, Payment
from apps.orders.pricing import history


def verified(request: Request) -> bool:
    """Gateway IPN uses a shared header secret, distinct from checkout signing."""
    expected = settings.SEPAY_SECRET_KEY.encode()
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        auth = auth[7:]
    return bool(expected) and any(
        hmac.compare_digest(value.encode(), expected)
        for value in (
            request.headers.get("X-Secret-Key", ""),
            request.headers.get("X-Sepay-Signature", ""),
            auth.strip(),
        )
    )


class PaymentService:
    @staticmethod
    @transaction.atomic
    def apply(payload: dict) -> tuple[int, dict]:
        """Exactly one state transition even for simultaneous deliveries."""
        if not isinstance(payload, dict):
            return 400, {"error": "Invalid payload"}
        gateway = payload.get("order") or {}
        txn = payload.get("transaction") or {}
        if not isinstance(gateway, dict) or not isinstance(txn, dict):
            return 400, {"error": "Invalid payload"}
        code = (
            gateway.get("order_invoice_number")
            or payload.get("order_invoice_number")
            or payload.get("orderCode")
        )
        if not isinstance(code, str) or not code:
            return 400, {"error": "Missing order_invoice_number"}
        order = Order.objects.select_for_update().filter(order_code=code).first()
        if not order:
            return 404, {"error": "Order not found", "orderCode": code}
        event = payload.get("notification_type") or payload.get("type")
        status = (
            gateway.get("order_status")
            or payload.get("order_status")
            or payload.get("status")
        )
        if event != "ORDER_PAID" and status != "CAPTURED":
            return 200, {
                "success": True,
                "message": f"Notification {event} acknowledged",
            }
        amounts = [
            v
            for v in (
                gateway.get("order_amount"),
                txn.get("amount"),
                txn.get("transaction_amount"),
                payload.get("amount"),
                payload.get("order_amount"),
            )
            if v is not None
        ]
        try:
            valid = bool(amounts) and all(
                Decimal(str(v)) == order.total for v in amounts
            )
        except InvalidOperation:
            valid = False
        if not valid:
            return 400, {
                "error": "Amount mismatch",
                "expected": order.total,
                "received": amounts[0] if amounts else None,
            }
        if order.payment_method not in ("SEPAY", "SEPAY_QR"):
            return 400, {"error": "Invalid payment method"}
        if order.payment_status in ("PAID", "REFUND_PENDING"):
            return 200, {
                "success": True,
                "message": f"Order already marked as {order.payment_status} (Idempotent replay)",
            }
        reference = str(
            txn.get("id") or gateway.get("id") or payload.get("id") or f"TXN-{code}"
        )
        bank = txn.get("bank_code") or gateway.get("payment_method") or "VIETQR"
        if len(reference) > 191 or not isinstance(bank, str) or len(bank) > 191:
            return 400, {"error": "Invalid transaction"}
        previous = order.status
        cancelled = previous == "CANCELLED"
        order.payment_status = "REFUND_PENDING" if cancelled else "PAID"
        if previous in ("PENDING", "PENDING_PAYMENT"):
            order.status = "CONFIRMED"
        payment = order.payments.filter(
            provider="SEPAY", status="PENDING"
        ).first() or Payment(order=order, provider="SEPAY")
        payment.amount = order.total
        payment.txn_ref = reference
        payment.status = "REFUND_PENDING" if cancelled else "SUCCESS"
        payment.bank_code = bank
        payment.raw_response = payload
        payment.save()
        note = (
            "Cần hoàn tiền thủ công cho đơn đã hủy"
            if cancelled
            else "Đã nhận thanh toán SePay"
        ) + f" · {reference}"
        history(order, "GATEWAY_WEBHOOK", note, previous)
        order.save()
        result = {
            "success": True,
            "orderCode": order.order_code,
            "message": "IPN processed successfully",
        }
        if cancelled:
            result.update(
                warning="ORDER_ALREADY_CANCELLED",
                message="Đơn đã hủy, cần hoàn tiền thủ công.",
            )
        else:
            EmailOutboxService.enqueue(order, "PAYMENT_SUCCESS")
        return 200, result


class IPN(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        if not verified(request):
            return Response({"error": "Unauthorized"}, status=401)
        try:
            status, body = PaymentService.apply(request.data)
        except IntegrityError as exc:
            if exc.args[0] != 1062:
                raise
            return Response({"error": "Transaction conflict"}, status=409)
        return Response(body, status=status)
