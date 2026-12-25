"""Short database leases, network I/O after commit and bounded retry."""

import logging
from datetime import datetime, timedelta

from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.db.models import F, Q
from django.utils.html import format_html, strip_tags
from django.utils.timezone import now

from apps.accounts.models import new_id
from apps.orders.models import Order

from .models import Message

log = logging.getLogger("craft3d.mail")


class OutboxWorker:
    @staticmethod
    @transaction.atomic
    def claim(instant: datetime, *, since: datetime | None = None) -> Message | None:
        """Each worker holds one message at a time, never a lock during SMTP."""
        ready = (
            Q(status="PENDING")
            | Q(status="PROCESSING", updated_at__lt=instant - timedelta(minutes=5))
            | Q(
                status="FAILED",
                retry_count=1,
                updated_at__lte=instant - timedelta(minutes=1),
            )
            | Q(
                status="FAILED",
                retry_count__gte=2,
                updated_at__lte=instant - timedelta(minutes=5),
            )
        )
        queue = Message.objects.select_for_update(skip_locked=True).filter(
            ready, channel="email", retry_count__lt=F("max_retries")
        )
        if since is not None:
            queue = queue.filter(created_at__gte=since)
        row = queue.order_by("created_at", "id").first()
        if not row:
            return None
        row.status = "PROCESSING"
        row.lease = new_id()
        Message.objects.filter(pk=row.pk).update(
            status=row.status, lease=row.lease, updated_at=instant
        )
        return row

    @staticmethod
    def dispatch(row: Message) -> bool:
        """Only the latest lease may finalize the record."""
        current = Message.objects.filter(
            pk=row.pk, channel="email", lease=row.lease, status="PROCESSING"
        )
        if not row.lease or not current.exists():
            return False
        if row.type in ("PAYMENT_INSTRUCTIONS", "ORDER_COD"):
            methods = ("COD",) if row.type == "ORDER_COD" else ("SEPAY", "SEPAY_QR")
            if (
                not Order.objects.filter(
                    pk=row.order_id,
                    payment_status="PENDING",
                    payment_method__in=methods,
                )
                .exclude(status="CANCELLED")
                .exists()
            ):
                current.update(status="SKIPPED", lease=None, updated_at=now())
                return False
        try:
            html = row.message
            meta = row.metadata or {}
            if row.type == "ORDER_SHIPPED" and meta.get("trackingCode"):
                html += str(
                    format_html(
                        "<p>Vận chuyển: {} · Mã vận đơn: {}</p>",
                        meta.get("carrier", ""),
                        meta["trackingCode"],
                    )
                )
            if row.type == "ORDER_CANCELLED" and meta.get("reason"):
                html += str(format_html("<p>Lý do: {}</p>", meta["reason"]))
            mail = EmailMultiAlternatives(
                row.title, strip_tags(html), to=[row.recipient]
            )
            mail.attach_alternative(html, "text/html")
            if mail.send() != 1:
                raise RuntimeError("SMTP delivery not accepted")
        except Exception as exc:
            attempts = row.retry_count + 1
            state = "EXHAUSTED" if attempts >= row.max_retries else "FAILED"
            current.update(
                status=state,
                lease=None,
                updated_at=now(),
                last_error=type(exc).__name__,
                retry_count=attempts,
            )
            log.warning("Outbox %s %s attempt=%d", row.id, state, attempts)
            return False
        return bool(
            current.update(
                status="SENT",
                sent_at=now(),
                lease=None,
                updated_at=now(),
                last_error=None,
            )
        )

    def process(self, limit: int = 20, *, since: datetime | None = None) -> int:
        sent = 0
        for _ in range(limit):
            row = self.claim(now(), since=since)
            if not row:
                break
            sent += int(self.dispatch(row))
        return sent
