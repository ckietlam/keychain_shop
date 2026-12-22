"""Input validation for the legacy camelCase catalog."""

from rest_framework import serializers

from .models import CatalogEntry, Product


class EntryInput(serializers.ModelSerializer):
    class Meta:
        model = CatalogEntry
        fields = ("name", "description", "email", "phone", "address", "status")
        extra_kwargs = {
            key: {"allow_blank": True}
            for key in ("description", "email", "phone", "address")
        }


class ProductInput(serializers.ModelSerializer):
    categoryId = serializers.SlugRelatedField(
        source="category",
        slug_field="source_id",
        queryset=CatalogEntry.objects.filter(kind="category"),
    )
    merchantId = serializers.SlugRelatedField(
        source="merchant",
        slug_field="source_id",
        queryset=CatalogEntry.objects.filter(kind="merchant"),
    )
    price = serializers.IntegerField(min_value=0, max_value=2147483647)

    class Meta:
        model = Product
        exclude = ("category", "merchant", "images", "created_at", "updated_at", "id")
        extra_kwargs = {
            "description": {"allow_blank": True},
            "main_image": {"allow_blank": True},
        }

    def to_internal_value(self, data: dict) -> dict:
        """Only accept API field names, never arbitrary database lookups."""
        if not isinstance(data, dict):
            raise serializers.ValidationError("Dữ liệu sản phẩm không hợp lệ.")
        values = {
            field.name: data[field.column]
            for field in Product._meta.fields
            if field.column in data and not field.is_relation
        }
        for key in ("categoryId", "merchantId"):
            if key in data:
                values[key] = data[key]
        for key in ("allow_custom_qr", "allow_custom_image"):
            if key in values and not isinstance(values[key], bool):
                raise serializers.ValidationError(f"{key} must be a boolean")
        if "estimated_days" in values and (
            type(values["estimated_days"]) is not int or values["estimated_days"] < 1
        ):
            raise serializers.ValidationError("estimatedDays must be an integer >= 1")
        return super().to_internal_value(values)

    def validate_custom_font_options(self, fonts: list | None) -> list | None:
        if fonts is None:
            return None
        seen = set()
        if not isinstance(fonts, list):
            raise serializers.ValidationError(
                "customFontOptions must be an array or null"
            )
        result = []
        for font in fonts:
            if (
                not isinstance(font, dict)
                or set(font) != {"name", "id", "enabled"}
                or not isinstance(font["enabled"], bool)
                or not all(
                    isinstance(font[k], str) and font[k].strip() for k in ("name", "id")
                )
            ):
                raise serializers.ValidationError("Invalid font option")
            key = font["id"].strip()
            if key in seen:
                raise serializers.ValidationError("Duplicate font id")
            seen.add(key)
            result.append(
                {"id": key, "name": font["name"].strip(), "enabled": font["enabled"]}
            )
        return result
