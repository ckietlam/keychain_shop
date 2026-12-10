"""User alerts and transactional email in separate channels."""

from django.db import models

from apps.accounts.models import User, new_id
from apps.catalog.models import Timestamped


class Message(Timestamped):
    id = models.CharField(max_length=191, primary_key=True, default=new_id)
    channel = models.CharField(max_length=16, db_index=True)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, db_column="userId"
    )
    title = models.CharField(max_length=191, default="")
    message = models.TextField(default="")
    type = models.CharField(max_length=64)
    priority = models.CharField(max_length=16, default="NORMAL")
    is_read = models.BooleanField(default=False, db_column="isRead")
    metadata = models.JSONField(null=True)
    recipient = models.CharField(max_length=191, null=True)
    order_id = models.CharField(
        max_length=191, null=True, db_index=True, db_column="orderId"
    )
    order_code = models.CharField(max_length=191, null=True, db_column="orderCode")
    idempotency_key = models.CharField(
        max_length=191, unique=True, null=True, db_column="idempotencyKey"
    )
    status = models.CharField(max_length=24, default="PENDING")
    retry_count = models.IntegerField(default=0, db_column="retryCount")
    max_retries = models.IntegerField(default=3, db_column="maxRetries")
    last_error = models.TextField(null=True, db_column="lastError")
    sent_at = models.DateTimeField(null=True, db_column="sentAt")
    lease = models.CharField(max_length=64, null=True)

    class Meta:
        db_table = "Message"
        indexes = [
            models.Index(fields=["channel", "status", "updated_at"]),
            models.Index(fields=["user", "is_read"]),
        ]
