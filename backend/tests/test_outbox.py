"""Outbox leasing, retry, escaping and separation."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils.timezone import now

from apps.notifications.models import Message
from apps.notifications.outbox import EmailOutboxService
from apps.notifications.templates import TEMPLATES
from apps.notifications.worker import OutboxWorker
from apps.orders.models import Order


@pytest.fixture
def order(db):
    return Order.objects.create(
        order_code="MK-261219-ABCD",
        total=65000,
        full_name="<script>Test</script>",
        email="private@example.invalid",
    )


def test_templates(order, mailoutbox):
    for event in TEMPLATES:
        item = EmailOutboxService.enqueue(order, event)
        assert "<script>" not in item.message and "&lt;script&gt;" in item.message
        assert "65.000 VND" in item.message
    assert OutboxWorker().process() == 7 and len(mailoutbox) == 7
    assert Message.objects.filter(status="SENT").count() == 7


def test_email_lookup_link_contains_only_encoded_order_code(order, settings):
    settings.FRONTEND_URL = "http://localhost:3000/"
    order.order_code = "MK-261219-A&B+?"
    item = EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
    assert 'href="http://localhost:3000/order-lookup?code=MK-261219-A%26B%2B%3F"' in item.message
    assert order.email not in item.message


def test_lease(order, mailoutbox):
    EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
    instant = now()
    old = OutboxWorker.claim(instant)
    assert not OutboxWorker.claim(instant + timedelta(minutes=5))
    new = OutboxWorker.claim(instant + timedelta(seconds=301))
    assert new.lease != old.lease and not OutboxWorker.dispatch(old)
    assert OutboxWorker.dispatch(new) and len(mailoutbox) == 1


def test_retry(order, caplog):
    item = EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
    with patch(
        "apps.notifications.worker.EmailMultiAlternatives.send",
        side_effect=OSError(order.email),
    ):
        for i, delay in enumerate((0, 60, 300)):
            item.refresh_from_db()
            t = item.updated_at + timedelta(seconds=delay)
            if delay:
                assert not OutboxWorker.claim(t - timedelta(seconds=1))
            assert not OutboxWorker.dispatch(OutboxWorker.claim(t))
            item.refresh_from_db()
            assert item.retry_count == i + 1 and item.last_error == "OSError"
    assert item.status == "EXHAUSTED" and not OutboxWorker.claim(
        now() + timedelta(days=1)
    )
    assert order.email not in caplog.text
