"""Snapshot pricing and collision retry."""

from unittest.mock import patch

import pytest

from apps.orders.models import OrderItem
from apps.orders.pricing import create_order
from apps.orders.serializers import OrderInput


@pytest.mark.django_db
def test_collision():
    body = OrderInput(
        data={
            "fullName": "Nguyễn Minh An",
            "email": "an@example.invalid",
            "phone": "0900000000",
            "items": [{"productId": "p", "quantity": 1}],
            "total": 1,
            "status": "PAID",
        }
    )
    body.is_valid(raise_exception=True)
    line = OrderItem(quantity=1, unit_price=300000)
    with patch(
        "apps.orders.pricing.generate_code",
        side_effect=["MK-261219-ABCD", "MK-261219-ABCD", "MK-261219-ABCE"],
    ):
        first = create_order(body.validated_data, [line], None)
        assert (
            first.total == 300000
            and first.shipping_fee == 0
            and first.status == "PENDING"
        )
        line.unit_price = 35000
        second = create_order(body.validated_data, [line], None)
        assert second.order_code.endswith("ABCE") and second.total == 65000
