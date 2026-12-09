"""CSV batches backed by a single locked JSON document."""

import csv
from io import StringIO

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import new_id
from apps.core.models import Operation
from apps.core.permissions import IsAdminKey

from .models import CatalogEntry, Product
from .queries import product_data
from .services import write_product


def batches():
    return Operation.objects.filter(kind="batch")


def parse(file) -> list[dict]:
    """Read UTF-8 CSV and discard completely empty lines."""
    if not file or file.size > 5 * 1024 * 1024:
        raise ValidationError("CSV file is required (field name: 'file'), max 5 MiB")
    try:
        rows = list(
            csv.DictReader(
                StringIO(file.read().decode("utf-8-sig"), newline=""), strict=True
            )
        )
    except (UnicodeError, csv.Error) as exc:
        raise ValidationError("Invalid UTF-8 CSV") from exc
    if not rows:
        raise ValidationError("CSV has no rows")
    return rows


@transaction.atomic
def create_batch(file) -> dict:
    rows = parse(file)
    batch = Operation.objects.create(kind="batch", status="PENDING")
    categories = CatalogEntry.objects.filter(kind="category")
    ids = {entry.name.casefold(): entry.source_id for entry in categories}
    ids.update({entry.source_id.casefold(): entry.source_id for entry in categories})
    items = []
    errors = []
    for index, row in enumerate(rows, 1):
        fields = (
            "title",
            "slug",
            "price",
            "categoryId",
            "inStock",
            "manufacturer",
            "description",
            "mainImage",
        )
        values = {k: (row.get(k) or "").strip() for k in fields}
        values["inStock"] = values["inStock"] or "0"
        values["categoryId"] = ids.get(
            values["categoryId"].casefold(), values["categoryId"]
        )
        item = {
            "id": new_id(),
            "batchId": batch.id,
            "productId": None,
            "status": "ERROR",
            "error": None,
            **values,
        }
        try:
            for k in ("price", "inStock"):
                if not values[k].isdecimal() or len(values[k]) > 10:
                    raise ValidationError(f"{k} must be a non-negative integer")
                item[k] = int(values[k])
            merchant = (
                row.get("merchantId") or ""
            ).strip() or settings.DEFAULT_MERCHANT_ID
            if not merchant:
                raise ValidationError("merchantId is required")
            values["manufacturer"] = values["manufacturer"] or "Handmade"
            product = write_product({**values, "merchantId": merchant})
            item.update(productId=product.id, status="CREATED")
        except (ValidationError, IntegrityError) as exc:
            error = (
                str(exc.detail)
                if isinstance(exc, ValidationError)
                else "Duplicate product"
            )
            item.update(error=f"Row {index}: {error}", price=0, inStock=0)
            errors.append({"index": index, "error": error})
        items.append(item)
    failed = len(errors)
    created = len(items) - failed
    batch.status = "COMPLETED" if not failed else ("PARTIAL" if created else "FAILED")
    batch.data = {
        "fileName": file.name,
        "userId": None,
        "items": items,
        "itemCount": len(items),
        "errorCount": failed,
    }
    batch.save()
    return {
        "batchId": batch.id,
        "status": batch.status,
        "total": len(items),
        "errors": failed,
        "created": created,
        "updated": 0,
        "validationErrors": errors,
    }


def summary(batch: Operation) -> dict:
    items = batch.data["items"]
    errors = [i["error"] for i in items if i["error"]]
    return {
        "id": batch.id,
        "fileName": batch.data["fileName"] or f"batch-{batch.id[:8]}.csv",
        "uploadedBy": "Admin",
        "uploadedAt": batch.created_at,
        "status": batch.status,
        "totalRecords": len(items),
        "successfulRecords": sum(
            1 for i in items if i["status"] == "CREATED" and i["productId"]
        ),
        "failedRecords": len(errors),
        **({"errors": errors} if errors else {}),
    }


class Update(serializers.Serializer):
    itemId = serializers.CharField()
    price = serializers.IntegerField(min_value=0, max_value=2147483647)
    inStock = serializers.IntegerField(min_value=0, max_value=1)


@transaction.atomic
def change_items(uid: str, updates: list) -> dict:
    serializer = Update(data=updates, many=True, allow_empty=False)
    serializer.is_valid(raise_exception=True)
    batch = get_object_or_404(batches().select_for_update(), id=uid)
    by_id = {item["id"]: item for item in batch.data["items"]}
    result = []
    for update in serializer.validated_data:
        item = by_id.get(update["itemId"])
        if not item:
            continue
        if item["productId"]:
            write_product(
                {"price": update["price"], "inStock": update["inStock"]},
                item["productId"],
            )
        item.update(
            price=update["price"],
            inStock=update["inStock"],
            status="UPDATED",
            error=None,
        )
        result.append(item)
    batch.save()
    return {"updatedCount": len(result), "items": result}


@transaction.atomic
def delete_batch(uid: str, delete_products: bool) -> dict:
    batch = get_object_or_404(batches().select_for_update(), id=uid)
    if delete_products:
        try:
            Product.objects.filter(
                id__in=[i["productId"] for i in batch.data["items"] if i["productId"]]
            ).delete()
        except ProtectedError as exc:
            raise ValidationError("Cannot delete products in orders") from exc
    batch.delete()
    return {
        "success": True,
        "deletedProducts": delete_products,
        "message": "Batch and products deleted successfully"
        if delete_products
        else "Batch deleted successfully (products kept)",
    }


class Batches(APIView):
    permission_classes = [IsAdminKey]

    def post(self, request: Request) -> Response:
        return Response(create_batch(request.FILES.get("file")), status=201)

    def get(self, request: Request) -> Response:
        return Response(
            {"batches": [summary(b) for b in batches().order_by("-created_at")]}
        )


class BatchDetail(APIView):
    permission_classes = [IsAdminKey]

    def get(self, request: Request, batchId: str) -> Response:
        batch = get_object_or_404(batches(), id=batchId)
        data = batch.data.copy()
        items = data.pop("items")
        products = Product.objects.select_related("category", "merchant").in_bulk(
            [i["productId"] for i in items if i["productId"]]
        )
        for item in items:
            p = products.get(item["productId"])
            item["product"] = product_data(p, related=False) if p else None
        return Response(
            {
                "batch": {
                    "id": batch.id,
                    "status": batch.status,
                    "createdAt": batch.created_at,
                    **data,
                },
                "items": items,
            }
        )

    def put(self, request: Request, batchId: str) -> Response:
        return Response(change_items(batchId, request.data.get("items")))

    def delete(self, request: Request, batchId: str) -> Response:
        return Response(
            delete_batch(batchId, request.query_params.get("deleteProducts") == "true")
        )
