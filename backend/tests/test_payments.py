"""Provider fixtures using synthetic credentials and SePay form signing order."""

from types import SimpleNamespace

import pytest

from apps.payments.providers import CodProvider, SepayProvider


@pytest.fixture(autouse=True)
def provider(settings):
    settings.SEPAY_IPN_SECRET = ""
    settings.SEPAY_MERCHANT_ID = "DEMO"
    settings.SEPAY_SECRET_KEY = "only-for-test-gateway"
    settings.SEPAY_ENV = "sandbox"
    settings.FRONTEND_URL = "http://localhost:3000"


def test_form():
    order = SimpleNamespace(order_code="MK-261219-ABCD", total=65000)
    assert CodProvider().checkout(order) is None
    session = SepayProvider().checkout(order)
    assert session["checkoutUrl"] == "https://pay-sandbox.sepay.vn/v1/checkout/init"
    assert (
        session["fields"]["signature"] == "T9RvpR3g2jt1Fg19tJZs5vmI3ONGNsQE338y2pwNIB8="
    )


@pytest.mark.django_db
def test_wizard_probe_is_authenticated_and_never_pays_an_order(settings):
    from rest_framework.test import APIClient

    from apps.notifications.models import Message
    from apps.orders.models import Order, Payment

    settings.SEPAY_IPN_SECRET = "test-only-ipn"
    api = APIClient()
    url = "/api/payments/sepay/ipn"
    order = Order.objects.create(
        order_code="MK-TEST",
        payment_method="SEPAY",
        total=50000,
        payment_status="PENDING",
    )
    body = {
        "notification_type": "PAYMENT_SUCCESS",
        "order": {
            "order_id": "TEST_ORDER_123",
            "order_invoice_number": "INV-TEST",
            "order_status": "CAPTURED",
            "order_amount": 50000,
            "custom_data": {"test_mode": True, "webhook_test": True},
        },
        "transaction": {"transaction_amount": 50000},
    }
    assert api.post(url, body, format="json").status_code == 401
    api.credentials(HTTP_X_SECRET_KEY=settings.SEPAY_SECRET_KEY)
    assert api.post(url, body, format="json").status_code == 401
    api.credentials(HTTP_X_SECRET_KEY=settings.SEPAY_IPN_SECRET)
    assert api.post(url, body, format="json").status_code == 200
    body["order"]["order_invoice_number"] = order.order_code
    assert api.post(url, body, format="json").status_code == 200
    order.refresh_from_db()
    assert order.payment_status == "PENDING"
    assert not Payment.objects.exists() and not Message.objects.exists()
    body["order"]["order_invoice_number"] = "INV-UNKNOWN"
    settings.SEPAY_ENV = "production"
    assert api.post(url, body, format="json").status_code == 404
    settings.SEPAY_ENV = "sandbox"
    body["order"]["custom_data"] = []
    assert api.post(url, body, format="json").status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize("cancel", [False, True])
def test_ipn(settings, cancel):
    from rest_framework.test import APIClient

    from apps.notifications.models import Message
    from apps.orders.models import Order, Payment

    order = Order.objects.create(
        order_code="MK-261219-ABCD",
        payment_method="SEPAY_QR",
        status="CANCELLED" if cancel else "PENDING_PAYMENT",
        total=65000,
        payment_status="PENDING",
        email="test@example.invalid",
        phone="0900000000",
    )
    api = APIClient(enforce_csrf_checks=True)
    url = "/api/payments/sepay/ipn"
    body = {
        "notification_type": "ORDER_PAID",
        "order": {"order_invoice_number": order.order_code, "order_amount": "65000.00"},
        "transaction": {"id": "demo_txn", "amount": 65000},
    }
    assert api.post(url, body, format="json").status_code == 401
    api.credentials(HTTP_X_SEPAY_SIGNATURE="wrong")
    assert api.post(url, body, format="json").status_code == 401
    api.credentials(HTTP_X_SECRET_KEY=settings.SEPAY_SECRET_KEY)
    assert api.post(url, {**body, "amount": 64000}, format="json").status_code == 400
    assert not Payment.objects.exists()
    assert api.post(url, body, format="json").status_code == 200
    api.credentials(HTTP_AUTHORIZATION="Bearer " + settings.SEPAY_SECRET_KEY)
    assert api.post(url, body, format="json").status_code == 200
    order.refresh_from_db()
    assert len(order.history) == 1 and Payment.objects.count() == 1
    assert order.status == ("CANCELLED" if cancel else "CONFIRMED")
    assert order.payment_status == ("REFUND_PENDING" if cancel else "PAID")
    assert Message.objects.count() == int(not cancel)


@pytest.mark.django_db(transaction=True)
def test_parallel_ipn(settings):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections
    from rest_framework.test import APIClient

    from apps.notifications.models import Message
    from apps.orders.models import Order, Payment
    from apps.payments.ipn import PaymentService

    order = Order.objects.create(
        order_code="MK-261219-EFGH",
        payment_method="SEPAY",
        status="PENDING_PAYMENT",
        total=65000,
        payment_status="PENDING",
        email="test@example.invalid",
        phone="0900000000",
    )
    api = APIClient()
    base = "/api/payments/sepay/"
    assert api.get(base + "status/" + order.order_code).status_code == 403
    assert (
        api.get(base + "status/" + order.order_code, {"phone": order.phone}).status_code
        == 200
    )
    assert (
        api.post(
            base + "checkout-session",
            {"orderCode": order.order_code, "phone": order.phone},
        ).data["fields"]["order_amount"]
        == 65000
    )
    barrier = Barrier(2)

    def deliver(i):
        try:
            barrier.wait(timeout=10)
            return PaymentService.apply(
                {
                    "orderCode": order.order_code,
                    "status": "CAPTURED",
                    "amount": 65000,
                    "id": "txn-parallel",
                }
            )[0]
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(deliver, range(2))) == [200, 200]
    assert Payment.objects.get().status == "SUCCESS"
    assert Message.objects.filter(type="PAYMENT_SUCCESS").count() == 1
    assert len(Order.objects.get().history) == 1
    settings.SEPAY_SECRET_KEY = ""
    assert api.post(base + "ipn", {}).status_code == 401
