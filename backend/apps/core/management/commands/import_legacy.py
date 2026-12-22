"""Read a consistent snapshot from a separate Express schema."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import MySQLdb
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models, transaction
from MySQLdb.cursors import DictCursor

from apps.accounts.models import User
from apps.catalog.models import CatalogEntry, Product, ProductVariant
from apps.core.models import Operation
from apps.notifications.models import Message
from apps.orders.models import Order, OrderItem, Payment

TABLES = (
    "User",
    "Category",
    "Merchant",
    "Product",
    "ProductVariant",
    "Image",
    "Customer_order",
    "customer_order_product",
    "OrderStatusHistory",
    "Payment",
    "Notification",
    "email_outbox",
    "bulk_upload_batch",
    "bulk_upload_item",
    "idempotency_records",
    "Event",
    "Wishlist",
    "_migration_audit_log",
)


def snapshot() -> dict:
    """Use a read-only connection. No schema operations on the source."""
    db = MySQLdb.connect(
        host=os.getenv("LEGACY_HOST", "legacydb"),
        db=os.getenv("LEGACY_DB", "craft3d_legacy"),
        user=os.getenv("LEGACY_USER", "demo"),
        passwd=os.getenv("LEGACY_PASSWORD", "demo"),
        charset="utf8mb4",
        cursorclass=DictCursor,
    )
    try:
        with db.cursor() as cursor:
            cursor.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY")
            data = {}
            for name in TABLES:
                cursor.execute(f"SELECT * FROM `{name}` ORDER BY 1")
                rows = list(cursor.fetchall())
                for row in rows:
                    for key, value in row.items():
                        if isinstance(value, datetime):
                            row[key] = value.replace(tzinfo=timezone.utc)
                        if key in (
                            "metadata",
                            "customFontOptions",
                            "rawResponse",
                            "responseBody",
                        ) and isinstance(value, str):
                            row[key] = json.loads(value)
                data[name] = rows
            return data
    finally:
        db.close()


def upsert(model: type[models.Model], row: dict, **extra) -> None:
    """Keep existing primary keys and timestamps."""
    attrs = {
        f.attname: row[f.column]
        for f in model._meta.fields
        if f.column in row and not f.primary_key
    }
    attrs.update(extra)
    obj, _ = model.objects.update_or_create(pk=row["id"], defaults=attrs)
    model.objects.filter(pk=obj.pk).update(
        **{k: v for k, v in attrs.items() if k in ("created_at", "updated_at")}
    )


def json_safe(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))


@transaction.atomic
def transfer(data: dict) -> dict:
    for row in data["User"]:
        upsert(User, row)
    index = {}
    for name in ("Category", "Merchant"):
        for row in data[name]:
            attrs = {
                k: v
                for k, v in row.items()
                if k not in ("id", "createdAt", "updatedAt")
            }
            obj, _ = CatalogEntry.objects.update_or_create(
                kind=name.lower(), source_id=row["id"], defaults=attrs
            )
            if name == "Merchant":
                CatalogEntry.objects.filter(pk=obj.pk).update(
                    created_at=row["createdAt"], updated_at=row["updatedAt"]
                )
            index[name, row["id"]] = obj.pk
    images = {}
    variants = {v["id"]: v["productId"] for v in data["ProductVariant"]}
    for image in data["Image"]:
        if (
            image["variantId"]
            and variants.get(image["variantId"]) != image["productID"]
        ):
            raise CommandError("Image variant mismatch")
        images.setdefault(image["productID"], []).append(image)
    for row in data["Product"]:
        upsert(
            Product,
            row,
            category_id=index["Category", row["categoryId"]],
            merchant_id=index["Merchant", row["merchantId"]],
            images=images.get(row["id"], []),
        )
    for row in data["ProductVariant"]:
        upsert(ProductVariant, row)
    history = {}
    for event in sorted(data["OrderStatusHistory"], key=lambda h: h["createdAt"]):
        event_data = json_safe(event)
        event_data["createdAt"] = (
            event["createdAt"].isoformat(timespec="milliseconds").replace("+00:00", "Z")
        )
        history.setdefault(event["orderId"], []).append(event_data)
    for row in data["Customer_order"]:
        upsert(Order, row, history=history.get(row["id"], []))
    for model, name in ((OrderItem, "customer_order_product"), (Payment, "Payment")):
        for row in data[name]:
            upsert(model, row)
    for row in data["Notification"]:
        if (
            Message.objects.filter(pk=row["id"])
            .exclude(channel="notification")
            .exists()
        ):
            raise CommandError("Notification ID collision")
        upsert(Message, row, channel="notification")
    for row in data["email_outbox"]:
        if Message.objects.filter(pk=row["id"]).exclude(channel="email").exists():
            raise CommandError("Outbox ID collision")
        upsert(
            Message,
            row,
            channel="email",
            type=row["eventType"],
            title=row["subject"],
            message=row["htmlContent"],
            metadata={"textContent": row["textContent"]},
        )
    items = {}
    for row in data["bulk_upload_item"]:
        items.setdefault(row["batchId"], []).append(row)
    for row in data["bulk_upload_batch"]:
        if Operation.objects.filter(pk=row["id"]).exclude(kind="batch").exists():
            raise CommandError("Batch ID collision")
        fields = {
            k: v for k, v in row.items() if k not in ("id", "createdAt", "status")
        }
        upsert(
            Operation,
            row,
            kind="batch",
            data={**fields, "items": items.get(row["id"], [])},
        )
    for row in data["idempotency_records"]:
        if Operation.objects.filter(pk=row["id"]).exclude(kind="checkout").exists():
            raise CommandError("Operation ID collision")
        upsert(Operation, row, kind="checkout", data=row["responseBody"] or {})
    counts = {name: len(rows) for name, rows in data.items()}
    for model, name in (
        (User, "User"),
        (Product, "Product"),
        (ProductVariant, "ProductVariant"),
        (Order, "Customer_order"),
        (OrderItem, "customer_order_product"),
        (Payment, "Payment"),
        (Message, "Notification"),
        (Message, "email_outbox"),
        (Operation, "bulk_upload_batch"),
        (Operation, "idempotency_records"),
    ):
        rows = model.objects.filter(pk__in=[r["id"] for r in data[name]])
        if rows.count() != counts[name]:
            raise CommandError("Count mismatch: " + name)
        if model == Order and sum(rows.values_list("total", flat=True)) != sum(
            r["total"] for r in data[name]
        ):
            raise CommandError("Order amount mismatch")
    for model, name, field, child in [
        (Order, "Customer_order", "history", "OrderStatusHistory"),
        (Product, "Product", "images", "Image"),
        (Operation, "bulk_upload_batch", "data", "bulk_upload_item"),
    ]:
        payloads = model.objects.filter(
            pk__in=[r["id"] for r in data[name]]
        ).values_list(field, flat=True)
        if (
            sum(len(v["items"] if field == "data" else v) for v in payloads)
            != counts[child]
        ):
            raise CommandError("Embedded count mismatch: " + child)
    return counts


class Command(BaseCommand):
    help = "Import a demo snapshot into a dedicated Django migration database"

    def handle(self, *args, **options) -> None:
        data = snapshot()
        archived = {k: data[k] for k in ("Event", "Wishlist", "_migration_audit_log")}
        raw = json.dumps(archived, cls=DjangoJSONEncoder, ensure_ascii=False).encode()
        checksum = hashlib.sha256(raw).hexdigest()
        folder = Path("backups")
        folder.mkdir(exist_ok=True)
        target = folder / f"archive-{checksum}.json"
        if not target.exists():
            target.write_bytes(raw)
        if hashlib.sha256(target.read_bytes()).hexdigest() != checksum:
            raise CommandError("Archive mismatch")
        self.stdout.write(json.dumps(transfer(data), sort_keys=True))
        self.stdout.write("Archive SHA256 " + checksum)
