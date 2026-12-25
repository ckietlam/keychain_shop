"""Order API for checkout, lookup and authenticated history."""

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.queries import columns, product_data
from apps.core.permissions import IsAdminKey, IsInternalUser, OptionalAuth

from .administration import listing, transition
from .checkout import OrderService, StockService
from .customer import change_order
from .line_edits import edit, editable, recalculate
from .models import Order, OrderItem
from .queries import authorized, fields, find, orders, render, select
from .serializers import LineInput


class Checkout(APIView):
    def get(self, request: Request) -> Response:
        if not IsAdminKey().has_permission(request, self):
            self.permission_denied(request)
        return Response(listing(request.query_params))

    permission_classes = [OptionalAuth]

    def post(self, request: Request) -> Response:
        data = request.data
        if not isinstance(data, dict):
            return Response({"error": "Validation failed"}, status=400)
        key = (
            request.headers.get("Idempotency-Key")
            or request.headers.get("X-Idempotency-Key")
            or data.get("idempotencyKey")
            or ""
        )
        if not isinstance(key, str):
            return Response({"error": "Invalid Idempotency-Key"}, status=400)
        code, result, replay = OrderService.checkout(data, key.strip(), request.user)
        return Response(
            result,
            status=code,
            headers={"X-Idempotent-Replay": "true"} if replay else {},
        )


class MyOrders(APIView):
    permission_classes = [IsInternalUser]

    def get(self, request: Request) -> Response:
        return Response(
            {
                "orders": [
                    render(order, "mine")
                    for order in orders().filter(user_id=request.user.id)
                ]
            }
        )


class CustomerAction(APIView):
    permission_classes = [IsInternalUser]

    def post(self, request: Request, id: str) -> Response:
        action = request.data.get("action") if isinstance(request.data, dict) else None
        order = change_order(id, request.user.id, action)
        return Response(render(order))


class Lookup(APIView):
    permission_classes = [OptionalAuth]

    def post(self, request: Request) -> Response:
        data = request.data
        code = data.get("orderCode")
        if (
            not isinstance(code, str)
            or not code.strip()
            or not (data.get("email") or data.get("phone"))
        ):
            return Response(
                {"error": "Missing orderCode or contact information"}, status=400
            )
        try:
            order = find(code.strip())
        except Http404:
            order = None
        if not order or not authorized(order, None, data):
            return Response(
                {
                    "error": "Order not found",
                    "details": "Không tìm thấy đơn hàng hoặc thông tin xác thực (email / số điện thoại) không khớp.",
                },
                status=404,
            )
        return Response(render(order))


class OrderDetail(APIView):
    def put(self, request: Request, id: str) -> Response:
        if not IsAdminKey().has_permission(request, self):
            self.permission_denied(request)
        return Response(
            render(transition(id, request.data, request.user.email or "ADMIN"), "admin")
        )

    permission_classes = [OptionalAuth]

    def get(self, request: Request, id: str) -> Response:
        order = find(id)
        if not authorized(order, request.user, request.query_params):
            raise PermissionDenied()
        return Response(
            render(
                order, "admin" if request.user and request.user.is_admin else "detail"
            )
        )

    def delete(self, request: Request, id: str) -> Response:
        return Response(
            {
                "error": "Order deletion is disabled",
                "details": "Để bảo toàn đối soát tài chính và lịch sử đơn hàng, không được phép xóa cứng đơn hàng. Vui lòng chuyển trạng thái đơn hàng sang 'CANCELLED' để hủy đơn.",
            },
            status=400,
        )


class OrderProducts(APIView):
    permission_classes = [IsAdminKey]

    def get(self, request: Request) -> Response:
        grouped = {}
        for item in OrderItem.objects.select_related("customer_order", "product"):
            entry = grouped.setdefault(
                item.customer_order_id,
                {
                    "customerOrderId": item.customer_order_id,
                    "customerOrder": select(
                        fields(item.customer_order),
                        "name lastname phone email company adress apartment postalCode dateTime status total",
                    ),
                    "products": [],
                },
            )
            entry["products"].append(
                {
                    **select(columns(item.product), "id title mainImage price slug"),
                    "quantity": item.quantity,
                }
            )
        return Response(list(grouped.values()))

    @transaction.atomic
    def post(self, request: Request) -> Response:
        order_id = (
            request.data.get("customerOrderId")
            if isinstance(request.data, dict)
            else None
        )
        if not isinstance(order_id, str) or not order_id.strip():
            raise ValidationError("Customer order ID is required")
        order = get_object_or_404(
            Order.objects.select_for_update(), id=order_id.strip()
        )
        editable(order)
        form = LineInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        if not data.get("variantId"):
            from apps.catalog.models import ProductVariant

            data["variantId"] = (
                ProductVariant.objects.filter(
                    product_id=data["productId"], is_active=True
                )
                .values_list("id", flat=True)
                .first()
            )
        item = StockService.reserve([data], request.user)[0]
        item.customer_order = order
        item.save()
        recalculate(order, request.user, f"Thêm dòng {item.id}")
        return Response(fields(item), status=201)


class OrderProductDetail(APIView):
    def put(self, request: Request, id: str) -> Response:
        return Response(fields(edit(id, request.user, request.data)))

    def delete(self, request: Request, id: str) -> Response:
        edit(id, request.user, None)
        return Response(status=204)

    permission_classes = [IsAdminKey]

    def get(self, request: Request, id: str) -> Response:
        items = OrderItem.objects.filter(customer_order_id=id).select_related(
            "product__category", "product__merchant"
        )
        if not items:
            raise NotFound("Order not found")
        return Response(
            [
                {**fields(i), "product": product_data(i.product, related=False)}
                for i in items
            ]
        )
