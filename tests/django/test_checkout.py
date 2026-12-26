"""Concurrent checkout on separate MySQL connections."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connections
from rest_framework.exceptions import ValidationError

from apps.catalog.models import CatalogEntry, Product, ProductVariant
from apps.notifications.models import Message
from apps.orders.checkout import OrderService
from apps.orders.models import Order, Payment


@pytest.fixture
def cart(transactional_db):
    category = CatalogEntry.objects.create(kind="category", name="Móc khóa")
    merchant = CatalogEntry.objects.create(kind="merchant", name="Thủ công")
    product = Product.objects.create(
        category=category, merchant=merchant, title="Móc khóa", slug="test"
    )
    v = ProductVariant.objects.create(
        product=product,
        variant_key="s",
        sku="s",
        size_label="6cm",
        price=35000,
        stock=1,
    )
    return v, {
        "fullName": "Nguyễn An",
        "phone": "0900000000",
        "email": "test@example.invalid",
        "items": [
            {"productId": product.id, "variantId": v.id, "quantity": 1, "price": 1}
        ],
    }


@pytest.mark.parametrize("same", [True, False])
def test_race(cart, same):
    variant, body = cart
    start = Barrier(2)

    def worker(key):
        try:
            start.wait(timeout=10)
            return OrderService.checkout(body, key, None)
        except ValidationError:
            return 400, {}, False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, ["one", "one" if same else "two"]))
    assert sorted(r[0] for r in results) == ([201, 201] if same else [201, 400])
    assert sum(r[2] for r in results) == int(same)
    variant.refresh_from_db()
    assert variant.stock == 0
    assert (
        Order.objects.count() == Payment.objects.count() == Message.objects.count() == 1
    )
    assert Order.objects.get().total == 65000
    if same:
        assert results[0][1] == results[1][1]
        assert (
            OrderService.checkout({**body, "phone": "0911111111"}, "one", None)[0]
            == 422
        )


def test_rollback(cart):
    variant, body = cart
    with (
        patch(
            "apps.orders.checkout.EmailOutboxService.enqueue", side_effect=RuntimeError
        ),
        pytest.raises(RuntimeError),
    ):
        OrderService.checkout(body, "rollback", None)
    variant.refresh_from_db()
    assert (
        variant.stock == 1
        and not Order.objects.exists()
        and not Payment.objects.exists()
    )
    variant.allow_preorder = True
    variant.save()
    body["items"][0]["quantity"] = 3
    assert OrderService.checkout(body, "rollback", None)[0] == 201
    variant.refresh_from_db()
    assert (
        variant.stock == 1
        and Order.objects.get().products.get().snapshot_source == "CHECKOUT_PREORDER"
    )


@pytest.mark.parametrize("action", ["cod", "cancel"])
def test_owner_changes_pending_qr(cart, settings, action, mailoutbox):
    from rest_framework.test import APIClient

    from apps.accounts.models import User
    from apps.notifications.worker import OutboxWorker
    from apps.payments.ipn import PaymentService

    variant, body = cart
    body["paymentMethod"] = "SEPAY"
    owner = User.objects.create(email=body["email"])
    other = User.objects.create(email="other@example.invalid")
    settings.INTERNAL_API_SECRET = "internal-only-test02"
    settings.SEPAY_ENV = "sandbox"
    settings.SEPAY_MERCHANT_ID = "TEST02"
    settings.SEPAY_SECRET_KEY = ""
    api = APIClient()
    headers = {"HTTP_X_INTERNAL_SECRET": settings.INTERNAL_API_SECRET}
    api.credentials(**headers, HTTP_X_USER_ID=owner.id, HTTP_IDEMPOTENCY_KEY="owner")
    assert api.post("/api/orders", body, format="json").status_code == 503
    variant.refresh_from_db()
    assert variant.stock == 1 and not Order.objects.exists()
    settings.SEPAY_SECRET_KEY = "checkout-test-only"
    created = api.post("/api/orders", body, format="json")
    assert created.status_code == 201 and created.data["checkoutSession"]
    code = created.data["orderCode"]
    url = f"/api/orders/{code}/customer-action"
    api.credentials(**headers, HTTP_X_USER_ID=other.id)
    assert api.post(url, {"action": action}, format="json").status_code == 404
    api.credentials(**headers, HTTP_X_USER_ID=owner.id, HTTP_IDEMPOTENCY_KEY="owner")
    assert api.post(url, {"action": action}, format="json").status_code == 200
    assert api.post(url, {"action": action}, format="json").status_code == 400
    replay = api.post("/api/orders", body, format="json")
    assert replay.status_code == 201 and replay.data["checkoutSession"] is None
    variant.refresh_from_db()
    assert variant.stock == int(action == "cancel")
    OutboxWorker().process()
    assert Message.objects.get(type="PAYMENT_INSTRUCTIONS").status == "SKIPPED"
    assert len(mailoutbox) == 2
    late = {"orderCode": code, "status": "CAPTURED", "amount": created.data["total"]}
    assert PaymentService.apply(late)[0] == 200
    order = Order.objects.get()
    if action == "cancel":
        assert (order.status, order.payment_status) == ("CANCELLED", "REFUND_PENDING")
    else:
        assert (order.payment_method, order.payment_status) == ("SEPAY", "PAID")
        assert order.payments.get(provider="COD").status == "CANCELLED"


def test_checkout_http(cart, settings):
    from rest_framework.test import APIClient

    from apps.accounts.models import User

    variant, data = cart
    user = User.objects.create(email=data["email"])
    api = APIClient()
    api.credentials(HTTP_IDEMPOTENCY_KEY="cart-http")
    res = api.post("/api/orders", {**data, "userId": user.id}, format="json")
    assert res.status_code == 201, res.data
    assert (
        api.post("/api/orders", {**data, "userId": user.id}, format="json")[
            "X-Idempotent-Replay"
        ]
        == "true"
    )
    code = res.data["orderCode"]
    assert Order.objects.get().user_id is None
    assert api.get("/api/orders/" + code).status_code == 403
    assert api.delete("/api/orders/" + code).status_code == 400
    assert (
        api.post("/api/orders/lookup", {"orderCode": code, "phone": "bad"}).status_code
        == 404
    )
    detail = api.post("/api/orders/lookup", {"orderCode": code, "phone": data["phone"]})
    assert detail.status_code == 200 and "internalNotes" not in detail.data
    assert api.get("/api/orders/my-orders").status_code == 401
    settings.INTERNAL_API_SECRET = "demo-for-internal-test"
    api.credentials(
        HTTP_X_INTERNAL_SECRET=settings.INTERNAL_API_SECRET, HTTP_X_USER_ID=user.id
    )
    assert api.get("/api/orders/my-orders").data["orders"] == []


@pytest.mark.parametrize("cancel", [True, False])
def test_admin_orders(cart, settings, cancel):
    from rest_framework.test import APIClient

    variant, data = cart
    _, res, _ = OrderService.checkout(data, "order-admin", None)
    url = "/api/admin/orders/" + res["orderCode"]
    settings.ADMIN_API_KEY = "only-for-order-admin-tests"
    api = APIClient()
    assert api.get(url).status_code == 401
    api.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    assert api.get("/api/admin/orders").data["pagination"]["total"] == 1
    assert api.post(url + "/notes", {"internalNotes": "private"}).status_code == 200
    assert api.get(url).data["internalNotes"] == "private"
    assert (
        api.post(url + "/resend-email", {"eventType": "ORDER_CONFIRMATION"}).status_code
        == 200
    )
    assert api.patch(url + "/status", {"status": "DELIVERED"}).status_code == 400
    if cancel:
        assert api.patch(url + "/status", {"status": "CANCELLED"}).status_code == 200
        assert api.patch(url + "/status", {"status": "CANCELLED"}).status_code == 400
        variant.refresh_from_db()
        assert variant.stock == 1
    else:
        for state in ("CONFIRMED", "PROCESSING", "SHIPPED", "DELIVERED"):
            assert api.patch(url + "/status", {"status": state}).status_code == 200
        assert api.get("/api/admin/orders/stats").data["totalRevenue"] == 65000
        assert Payment.objects.get().status == "SUCCESS"


def test_order_product_errors(cart, settings):
    from rest_framework.test import APIClient

    settings.ADMIN_API_KEY = "admin-order-lines-123"
    api = APIClient()
    api.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    endpoint = "/api/order-product"
    assert api.post(endpoint, {}, format="json").status_code == 400
    assert (
        api.post(endpoint, {"customerOrderId": "missing"}, format="json").status_code
        == 404
    )


def test_line_edit(cart, settings):
    from rest_framework.test import APIClient

    variant, data = cart
    variant.stock = 12
    variant.save()
    data["items"] *= 2
    OrderService.checkout(data, "edit", None)
    order = Order.objects.get()
    first, second = order.products.all()
    api = APIClient()
    settings.ADMIN_API_KEY = "admin-order-lines-123"
    api.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    url = "/api/order-product/" + first.id
    assert api.put(url, {"quantity": 10}, format="json").status_code == 200
    assert Payment.objects.get().amount == 385000
    assert api.put(url, {"quantity": 13}, format="json").status_code == 400
    assert api.delete(url).status_code == 204
    order.refresh_from_db()
    variant.refresh_from_db()
    assert order.products.get().id == second.id and variant.stock == 11
    assert order.total == Payment.objects.get().amount == 65000
    order.status = "CONFIRMED"
    order.save()
    assert api.delete("/api/order-product/" + second.id).status_code == 400
