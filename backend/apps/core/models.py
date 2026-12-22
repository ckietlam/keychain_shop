"""Durable operations partitioned by their use case."""

from django.db import models

from apps.accounts.models import new_id


class Operation(models.Model):
    """CSV batches and idempotent requests share storage, not key space."""

    id = models.CharField(primary_key=True, default=new_id, max_length=191)
    kind = models.CharField(max_length=24, db_index=True)
    key = models.CharField(max_length=191, null=True, db_collation="utf8mb4_bin")
    status = models.CharField(max_length=24)
    data = models.JSONField(default=dict)
    payload_hash = models.CharField(max_length=64, null=True, db_column="payloadHash")
    status_code = models.IntegerField(null=True, db_column="statusCode")
    order_id = models.CharField(max_length=191, null=True, db_column="orderId")
    locked_at = models.DateTimeField(null=True, db_column="lockedAt")
    completed_at = models.DateTimeField(null=True, db_column="completedAt")
    expires_at = models.DateTimeField(null=True, db_column="expiresAt")
    created_at = models.DateTimeField(auto_now_add=True, db_column="createdAt")
    updated_at = models.DateTimeField(auto_now=True, db_column="updatedAt")

    class Meta:
        db_table = "Operation"
        constraints = [
            models.UniqueConstraint(fields=("kind", "key"), name="operation_key")
        ]
        indexes = [models.Index(fields=["status", "expires_at"])]
