"""Catalog records, inline product images and stock-bearing variants."""

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver

from apps.accounts.models import new_id


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_column="createdAt")
    updated_at = models.DateTimeField(auto_now=True, db_column="updatedAt")

    class Meta:
        abstract = True


class CatalogEntry(Timestamped):
    """Use a private key while preserving potentially overlapping external IDs."""

    kind = models.CharField(
        max_length=10, choices=[("category", "Category"), ("merchant", "Merchant")]
    )
    source_id = models.CharField(max_length=191, db_column="sourceId", default=new_id)
    name = models.CharField(max_length=191)
    category_name = models.CharField(
        max_length=191, unique=True, null=True, db_column="categoryName"
    )
    description = models.CharField(max_length=191, null=True)
    email = models.CharField(max_length=191, null=True)
    phone = models.CharField(max_length=191, null=True)
    address = models.CharField(max_length=191, null=True)
    status = models.CharField(max_length=191, default="ACTIVE")

    def save(self, *args, **kwargs) -> None:
        self.category_name = self.name if self.kind == "category" else None
        super().save(*args, **kwargs)

    class Meta:
        db_table = "CatalogEntry"
        constraints = [
            models.UniqueConstraint(fields=["kind", "source_id"], name="entry_source")
        ]


class Product(Timestamped):
    id = models.CharField(max_length=191, primary_key=True, default=new_id)
    category = models.ForeignKey(
        CatalogEntry,
        on_delete=models.PROTECT,
        related_name="category_products",
        db_column="categoryId",
    )
    merchant = models.ForeignKey(
        CatalogEntry,
        on_delete=models.PROTECT,
        related_name="products",
        db_column="merchantId",
    )
    slug = models.CharField(max_length=191, unique=True)
    title = models.CharField(max_length=191)
    main_image = models.CharField(max_length=191, default="", db_column="mainImage")
    images = models.JSONField(default=list)
    price = models.PositiveIntegerField(default=0)
    rating = models.IntegerField(default=0)
    description = models.TextField(default="")
    manufacturer = models.CharField(max_length=191, default="Handmade")
    in_stock = models.IntegerField(default=0, db_column="inStock")
    is_customizable = models.BooleanField(default=True, db_column="isCustomizable")
    max_custom_text_length = models.PositiveIntegerField(
        default=30, db_column="maxCustomTextLength"
    )
    allow_custom_qr = models.BooleanField(default=True, db_column="allowCustomQr")
    allow_custom_image = models.BooleanField(
        default=False, db_column="allowCustomImage"
    )
    custom_font_options = models.JSONField(null=True, db_column="customFontOptions")
    estimated_days = models.PositiveIntegerField(default=2, db_column="estimatedDays")
    is_active = models.BooleanField(default=True, db_index=True, db_column="isActive")
    ar_enabled = models.BooleanField(default=False, db_column="arEnabled")
    glb_url = models.TextField(null=True, db_column="glbUrl")
    usdz_url = models.TextField(null=True, db_column="usdzUrl")
    shopee_url = models.CharField(max_length=500, null=True, db_column="shopeeUrl")
    tiktok_url = models.CharField(max_length=500, null=True, db_column="tiktokUrl")

    def save(self, *args, **kwargs) -> None:
        if self.category.kind != "category" or self.merchant.kind != "merchant":
            raise ValidationError("Loại danh mục hoặc nhà bán hàng không hợp lệ.")
        super().save(*args, **kwargs)

    class Meta:
        db_table = "Product"


class ProductVariant(Timestamped):
    id = models.CharField(max_length=191, primary_key=True, default=new_id)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        db_column="productId",
        related_name="variants",
    )
    variant_key = models.CharField(max_length=191, db_column="variantKey")
    size_label = models.CharField(max_length=191, db_column="sizeLabel")
    color = models.CharField(max_length=191, null=True)
    material = models.CharField(max_length=191, null=True)
    sku = models.CharField(max_length=191, unique=True)
    price = models.PositiveIntegerField()
    cost_price = models.PositiveIntegerField(null=True, db_column="costPrice")
    is_cost_audited = models.BooleanField(default=False, db_column="isCostAudited")
    stock = models.PositiveIntegerField(default=0)
    is_stock_audited = models.BooleanField(default=False, db_column="isStockAudited")
    allow_preorder = models.BooleanField(default=False, db_column="allowPreorder")
    is_active = models.BooleanField(default=True, db_column="isActive")

    class Meta:
        db_table = "ProductVariant"
        constraints = [
            models.UniqueConstraint(
                fields=["product", "variant_key"], name="product_variant_key_unique"
            )
        ]
        indexes = [models.Index(fields=["product", "size_label"])]
        ordering = ["price"]


@receiver(pre_delete, sender=ProductVariant)
def unlink_variant(sender: type, instance: ProductVariant, **kwargs) -> None:
    """Apply the former SET NULL rule even on queryset deletes."""
    product = Product.objects.select_for_update().get(pk=instance.product_id)
    if any(image.get("variantId") == instance.id for image in product.images):
        for image in product.images:
            if image.get("variantId") == instance.id:
                image["variantId"] = None
        Product.objects.filter(pk=product.pk).update(images=product.images)
