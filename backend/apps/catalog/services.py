"""Catalog mutations and stock availability checks."""

from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError

from .models import CatalogEntry, Product, ProductVariant
from .serializers import EntryInput, ProductInput


@transaction.atomic
def write_entry(kind: str, body: dict, uid: str | None = None) -> CatalogEntry:
    current = (
        get_object_or_404(
            CatalogEntry.objects.select_for_update(), source_id=uid, kind=kind
        )
        if uid
        else None
    )
    if kind == "category" and isinstance(body, dict):
        body = {"name": body.get("name")}
    serializer = EntryInput(current, data=body, partial=bool(uid))
    serializer.is_valid(raise_exception=True)
    try:
        return serializer.save(kind=kind)
    except IntegrityError as exc:
        raise ValidationError("Tên danh mục đã tồn tại.") from exc


@transaction.atomic
def write_product(body: dict, uid: str | None = None) -> Product:
    current = (
        get_object_or_404(Product.objects.select_for_update(), pk=uid) if uid else None
    )
    serializer = ProductInput(current, data=body, partial=bool(uid))
    serializer.is_valid(raise_exception=True)
    return serializer.save(**({} if uid else {"rating": 5}))


@transaction.atomic
def remove(instance: Product | CatalogEntry) -> None:
    try:
        instance.delete()
    except ProtectedError as exc:
        raise ValidationError("Không thể xóa dữ liệu đang được sử dụng.") from exc


def stock_check(data: dict) -> dict:
    """Read-only estimate. Orders must still reserve inventory atomically."""
    items = data.get("items") or ([data] if data.get("variantId") else [])
    if (
        not isinstance(items, list)
        or not items
        or not all(isinstance(item, dict) for item in items)
    ):
        raise ValidationError("variantId or items array is required")
    variants = (
        ProductVariant.objects.filter(product__is_active=True, is_active=True)
        .select_related("product")
        .in_bulk([str(i["variantId"]) for i in items if i.get("variantId")])
    )
    results = []
    for item in items:
        key = item.get("variantId")
        try:
            qty = int(item.get("quantity", 1))
        except (TypeError, ValueError):
            qty = 0
        if qty < 1:
            raise ValidationError("Invalid quantity")
        variant = variants.get(str(key))
        if not variant:
            results.append(
                {
                    "variantId": key,
                    "available": False,
                    "reason": "Variant not found or inactive"
                    if key
                    else "Missing variantId",
                }
            )
            continue
        available = variant.allow_preorder or variant.stock >= qty
        results.append(
            {
                "variantId": variant.id,
                "productId": variant.product_id,
                "productTitle": variant.product.title,
                "sizeLabel": variant.size_label,
                "price": variant.price,
                "stock": variant.stock,
                "allowPreorder": variant.allow_preorder,
                "requestedQuantity": qty,
                "available": available,
                "reason": "In stock"
                if available
                else f"Only {variant.stock} available in stock",
            }
        )
    return {"available": all(r["available"] for r in results), "items": results}
