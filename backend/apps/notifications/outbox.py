"""Write email events in the caller's database transaction."""

from .models import Message
from .templates import render


class EmailOutboxService:
    @staticmethod
    def enqueue(order, event: str, suffix: str = "") -> Message:
        """Keep a stable deduplication key across HTTP retries."""
        title, html = render(order, event)
        message, _ = Message.objects.get_or_create(
            channel="email",
            idempotency_key=f"{event}:{order.id}:{suffix}",
            defaults={
                "type": event,
                "recipient": order.email,
                "order_id": order.id,
                "order_code": order.order_code,
                "title": title,
                "message": html,
                "metadata": {"status": order.status, "total": order.total},
            },
        )
        return message
