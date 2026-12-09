"""Validate customer input without accepting prices or order state."""

from rest_framework import serializers


def optional(size: int = 191) -> serializers.CharField:
    return serializers.CharField(
        max_length=size, required=False, allow_blank=True, allow_null=True
    )


class LineInput(serializers.Serializer):
    productId = serializers.CharField(max_length=191)
    variantId = optional()
    quantity = serializers.IntegerField(min_value=1, max_value=2147483647)
    customText = optional(255)
    customFont = optional(100)
    customColor = optional(50)
    claspType = optional(50)
    customQrUrl = serializers.URLField(
        max_length=500, required=False, allow_blank=True, allow_null=True
    )
    customImageUrl = optional(2000)

    def validate_customQrUrl(self, value: str | None) -> str | None:
        if value and not value.lower().startswith(("http://", "https://")):
            raise serializers.ValidationError("Mã QR phải là URL HTTP hoặc HTTPS.")
        return value


class OrderInput(serializers.Serializer):
    name = optional()
    lastname = optional()
    fullName = optional()
    phone = serializers.RegexField(r"^[0-9+\-()\s]{10,20}$")
    email = serializers.EmailField(max_length=191)
    province = optional()
    district = optional()
    ward = optional()
    addressDetail = optional()
    company = optional()
    adress = optional()
    apartment = optional()
    postalCode = optional()
    city = optional()
    country = optional()
    paymentMethod = serializers.CharField(default="COD")
    orderNotice = optional(2000)
    items = LineInput(many=True, allow_empty=False)

    def validate(self, data: dict) -> dict:
        full = data.get("fullName") or " ".join(
            filter(None, (data.get("lastname"), data.get("name")))
        )
        if not full or len(full) > 191:
            raise serializers.ValidationError("Vui lòng nhập họ tên.")
        parts = full.split()
        data["fullName"] = full
        data["name"] = data.get("name") or parts[-1]
        data["lastname"] = data.get("lastname") or " ".join(parts[:-1]) or data["name"]
        data["email"] = data["email"].lower()
        data["adress"] = data.get("adress") or ", ".join(
            data[k]
            for k in ("addressDetail", "ward", "district", "province")
            if data.get(k)
        )
        if len(data["adress"]) > 191:
            raise serializers.ValidationError("Địa chỉ quá dài.")
        data["city"] = data.get("city") or data.get("province") or ""
        data["paymentMethod"] = data["paymentMethod"].upper()
        if data["paymentMethod"] not in ("COD", "SEPAY", "SEPAY_QR"):
            raise serializers.ValidationError("Phương thức thanh toán không hợp lệ.")
        return data
