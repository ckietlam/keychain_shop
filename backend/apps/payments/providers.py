"""Payment form generation compatible with sepay-pg-node 1.0.0."""

import base64
import hmac
from abc import ABC, abstractmethod

from django.conf import settings
from rest_framework.exceptions import APIException


class PaymentProvider(ABC):
    @abstractmethod
    def checkout(self, order) -> dict | None: ...


class CodProvider(PaymentProvider):
    def checkout(self, order) -> None:
        return None


class SepayProvider(PaymentProvider):
    @staticmethod
    def configured() -> bool:
        return bool(
            settings.SEPAY_MERCHANT_ID
            and settings.SEPAY_SECRET_KEY
            and settings.SEPAY_ENV in ("sandbox", "production")
        )

    def checkout(self, order) -> dict:
        """Field insertion order is part of the checkout signature."""
        if not self.configured():
            raise APIException("SePay chưa được cấu hình.")
        base = (
            settings.FRONTEND_URL.rstrip("/")
            + f"/order-confirmation/{order.order_code}?payment_status="
        )
        fields = {
            "operation": "PURCHASE",
            "payment_method": "BANK_TRANSFER",
            "order_invoice_number": order.order_code,
            "order_amount": order.total,
            "currency": "VND",
            "order_description": f"Thanh toan don hang {order.order_code}",
            "success_url": base + "success",
            "cancel_url": base + "cancelled",
            "merchant": settings.SEPAY_MERCHANT_ID,
        }
        signed = ",".join(f"{k}={v}" for k, v in fields.items())
        fields["signature"] = base64.b64encode(
            hmac.digest(settings.SEPAY_SECRET_KEY.encode(), signed.encode(), "sha256")
        ).decode()
        host = "pay-sandbox" if settings.SEPAY_ENV == "sandbox" else "pay"
        return {
            "checkoutUrl": f"https://{host}.sepay.vn/v1/checkout/init",
            "fields": fields,
            "orderCode": order.order_code,
            "amount": order.total,
        }


def checkout_session(order) -> dict | None:
    provider = CodProvider() if order.payment_method == "COD" else SepayProvider()
    if isinstance(provider, SepayProvider) and not provider.configured():
        return None
    return provider.checkout(order)
