"""Owner-checked payment endpoints."""

from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import OptionalAuth
from apps.orders.queries import authorized, fields, find, select

from .providers import SepayProvider


class Availability(APIView):
    permission_classes = [OptionalAuth]

    def get(self, request: Request) -> Response:
        return Response(
            {
                "available": SepayProvider.configured(),
                "sandbox": settings.SEPAY_ENV == "sandbox",
            },
            headers={"Cache-Control": "no-store"},
        )


class CheckoutSession(APIView):
    permission_classes = [OptionalAuth]

    @transaction.atomic
    def post(self, request: Request) -> Response:
        code = request.data.get("orderCode")
        if not isinstance(code, str) or not code.strip():
            return Response(
                {
                    "error": "Missing orderCode",
                    "details": "Vui lòng cung cấp mã đơn hàng",
                },
                status=400,
            )
        order = find(code.strip(), True)
        if not (
            authorized(order, request.user, request.data)
            or authorized(order, request.user, request.query_params)
        ):
            raise PermissionDenied()
        if order.payment_status == "PAID":
            return Response(
                {
                    "status": "ALREADY_PAID",
                    "orderCode": order.order_code,
                    "message": "Đơn hàng đã được thanh toán thành công trước đó.",
                }
            )
        if (
            order.status == "CANCELLED"
            or order.payment_status != "PENDING"
            or order.payment_method
            not in (
                "SEPAY",
                "SEPAY_QR",
            )
        ):
            raise ValidationError("Đơn hàng không thể thanh toán qua SePay.")
        result = SepayProvider().checkout(order)
        order.payments.get_or_create(
            provider="SEPAY",
            defaults={"amount": order.total, "txn_ref": "SEPAY-" + order.order_code},
        )
        return Response(result)


class PaymentStatus(APIView):
    permission_classes = [OptionalAuth]

    def post(self, request: Request, orderCode: str) -> Response:
        return self._status(request, orderCode, request.data)

    def get(self, request: Request, orderCode: str) -> Response:
        return self._status(request, orderCode, request.query_params)

    def _status(self, request: Request, orderCode: str, contact: dict) -> Response:
        order = find(orderCode)
        if not isinstance(contact, dict) or not authorized(
            order, request.user, contact
        ):
            raise PermissionDenied()
        return Response(
            select(
                fields(order),
                "id orderCode total status paymentStatus paymentMethod updatedAt",
            )
        )
