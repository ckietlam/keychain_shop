"""Separate customer and administrator projections."""

from django.db.models import Model, Q, QuerySet
from django.shortcuts import get_object_or_404

from apps.catalog.queries import columns, variant_data
from apps.core.authentication import Principal

from .models import Order, OrderItem


def fields(row: Model) -> dict:
    return {f.column: getattr(row, f.attname) for f in row._meta.fields}


def select(data: dict, keys: str) -> dict:
    return {key: data[key] for key in keys.split()}


def orders() -> QuerySet:
    return Order.objects.prefetch_related(
        "products__product", "products__variant", "payments"
    ).order_by("-created_at")


def find(code: str, lock: bool = False) -> Order:
    rows = Order.objects.select_for_update() if lock else orders()
    return get_object_or_404(rows, Q(pk=code) | Q(order_code=code))


def authorized(order: Order, actor: Principal | None, data: dict) -> bool:
    """An unverified header never grants access to a guest order."""
    if actor and (actor.is_admin or (actor.id and actor.id == order.user_id)):
        return True
    return bool(
        (
            isinstance(data.get("email"), str)
            and data["email"].strip().lower() == order.email.lower()
        )
        or (isinstance(data.get("phone"), str) and data["phone"].strip() == order.phone)
    )


def line_data(line: OrderItem, mode: str) -> dict:
    data = fields(line)
    keys = "id title slug mainImage"
    if mode in ("detail", "admin"):
        keys += " arEnabled glbUrl usdzUrl"
    if mode == "admin":
        keys += " price"
    data["product"] = select(columns(line.product), keys)
    if mode != "mine":
        variant = variant_data(line.variant, mode == "admin") if line.variant else None
        if variant and mode == "list":
            variant = select(variant, "id sizeLabel sku price")
        elif variant and mode != "admin":
            variant.pop("costPrice", None)
        data["variant"] = variant
    return data


def render(order: Order, mode: str = "detail") -> dict:
    """Keep staff notes, mail logs and raw gateway data internal."""
    data = fields(order)
    events = data.pop("history")
    if mode not in ("list", "admin"):
        data.pop("internalNotes", None)
        events = [
            {**event, "changedBy": None, "note": None}
            for event in events
            if event["fromStatus"] != event["toStatus"]
        ]
    data["products"] = [line_data(item, mode) for item in order.products.all()]
    payments = sorted(order.payments.all(), key=lambda p: p.created_at, reverse=True)
    if mode != "mine":
        data["statusHistory"] = events[-1:] if mode == "list" else events
    data["payments"] = [
        fields(p)
        if mode in ("admin", "list")
        else select(
            fields(p),
            "id orderId provider txnRef amount status createdAt"
            + (" bankCode" if mode == "detail" else ""),
        )
        for p in (payments[:1] if mode == "list" else payments)
    ]
    return data
