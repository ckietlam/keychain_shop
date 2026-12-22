"""Shape product data for the original clients."""

import re

from django.db.models import Q, QuerySet

from .models import CatalogEntry, Product, ProductVariant


def columns(obj: Product | ProductVariant | CatalogEntry) -> dict:
    """Use the legacy column names for scalar fields."""
    return {
        f.column: getattr(obj, f.name) for f in obj._meta.fields if not f.is_relation
    }


def variant_data(variant: ProductVariant, admin: bool = False) -> dict:
    data = {**columns(variant), "productId": variant.product_id}
    if not admin:
        data.pop("costPrice", None)
        data.pop("isCostAudited", None)
    return data


def entry_data(
    entry: CatalogEntry, include_products: bool = True, admin: bool = False
) -> dict:
    data = {"id": entry.source_id, "name": entry.name}
    if entry.kind == "merchant":
        fields = columns(entry)
        data.update(
            {
                k: fields[k]
                for k in (
                    "description",
                    "email",
                    "phone",
                    "address",
                    "status",
                    "createdAt",
                    "updatedAt",
                )
            }
        )
        if include_products:
            data["products"] = [
                product_data(p, related=False)
                for p in entry.products.select_related("category", "merchant")
                if admin or p.is_active
            ]
    return data


def product_data(product: Product, admin: bool = False, related: bool = True) -> dict:
    data = columns(product)
    images = data.pop("images")
    data.update(
        categoryId=product.category.source_id, merchantId=product.merchant.source_id
    )
    if related:
        data["category"] = entry_data(product.category)
        data["images"] = sorted(images, key=lambda i: (i["sortOrder"], i["imageID"]))
        data["variants"] = [
            variant_data(v, admin)
            for v in product.variants.all()
            if admin or v.is_active
        ]
    return data


def products(admin: bool = False) -> QuerySet:
    rows = Product.objects.select_related("category", "merchant").prefetch_related(
        "variants"
    )
    return rows.order_by("-created_at") if admin else rows.filter(is_active=True)


def number(value: str, default: int) -> int:
    try:
        return min(max(int(value), 1), 1000000)
    except (TypeError, ValueError):
        return default


def filtered(params: dict) -> QuerySet:
    """Allowlist all field names, sort keys and comparison operators."""
    rows = products()
    for key, value in params.items():
        match = re.fullmatch(
            r"filters\[(category|price|rating|inStock|outOfStock)\]\[\$(gte|lte|gt|lt|equals|contains)\]",
            key,
        )
        if not match:
            continue
        name, op = match.groups()
        field = {
            "category": "category__name",
            "inStock": "in_stock",
            "outOfStock": "in_stock",
        }.get(name, name)
        if name != "category":
            if op == "contains" or not value.isdecimal():
                continue
            value = 0 if name == "outOfStock" else int(value)
        lookup = {"equals": "exact", "contains": "icontains"}.get(op, op)
        rows = rows.filter(**{f"{field}__{lookup}": value})
    sort = {
        "titleAsc": "title",
        "titleDesc": "-title",
        "lowPrice": "price",
        "highPrice": "-price",
    }.get(params.get("sort"))
    start = (number(params.get("page"), 1) - 1) * 10
    return (rows.order_by(sort) if sort else rows)[start : start + 12]


def search(text: str) -> QuerySet:
    return (
        products()
        .filter(Q(title__icontains=text) | Q(description__icontains=text))
        .order_by("-created_at")
    )
