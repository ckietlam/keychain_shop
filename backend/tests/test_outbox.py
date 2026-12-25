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
        payment_method="SEPAY",
        payment_status="PENDING",
        full_name="<script>Test</script>",
        email="private@example.invalid",
    )


def test_templates(order, mailoutbox):
    cod = Order.objects.create(
        order_code="MK-261219-COD1",
        total=order.total,
        payment_method="COD",
        payment_status="PENDING",
        full_name=order.full_name,
        email=order.email,
    )
    for event in TEMPLATES:
        item = EmailOutboxService.enqueue(cod if event == "ORDER_COD" else order, event)
        assert "<script>" not in item.message and "&lt;script&gt;" in item.message
        assert "65.000 VND" in item.message
    assert OutboxWorker().process() == len(TEMPLATES) and len(mailoutbox) == len(
        TEMPLATES
    )
    assert Message.objects.filter(status="SENT").count() == len(TEMPLATES)


def test_email_lookup_link_contains_only_encoded_order_code(order, settings):
    settings.FRONTEND_URL = "http://localhost:3000/"
    order.order_code = "MK-261219-A&B+?"
    item = EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
    assert (
        'href="http://localhost:3000/order-lookup?code=MK-261219-A%26B%2B%3F"'
        in item.message
    )
    assert order.email not in item.message


def test_lease(order, mailoutbox):
    EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
    instant = now()
    old = OutboxWorker.claim(instant)
    assert not OutboxWorker.claim(instant + timedelta(minutes=5))
    new = OutboxWorker.claim(instant + timedelta(seconds=301))
    assert new.lease != old.lease and not OutboxWorker.dispatch(old)
    assert OutboxWorker.dispatch(new) and len(mailoutbox) == 1


def test_worker_from_now_preserves_backlog(order, mailoutbox):
    previous = EmailOutboxService.enqueue(order, "ORDER_CONFIRMATION")
    start = now()
    current = EmailOutboxService.enqueue(order, "ORDER_CONFIRMED")
    assert OutboxWorker().process(since=start) == 1
    previous.refresh_from_db()
    current.refresh_from_db()
    assert previous.status == "PENDING" and current.status == "SENT"
    assert len(mailoutbox) == 1 and mailoutbox[0].subject == current.title


def test_check_smtp_does_not_process_mail(settings):
    from django.core.management import call_command

    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST = "smtp.example.invalid"
    module = "apps.notifications.management.commands.processoutbox"
    with (
        patch(module + ".get_connection") as connect,
        patch(module + ".OutboxWorker") as worker,
    ):
        call_command("processoutbox", "--check-smtp")
        connect.return_value.__enter__.assert_called_once()
        worker.assert_not_called()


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
