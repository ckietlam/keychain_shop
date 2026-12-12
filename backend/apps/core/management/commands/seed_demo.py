"""Populate a repeatable Vietnamese storefront fixture."""

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import CatalogEntry, Product, ProductVariant

DEMO_IMAGES = (
    "keychain-the-bai-3d-render.jpg",
    "keychain-the-bai-front-back.jpg",
    "keychain-the-bai-detail.jpg",
)
DEMO_SIZES = ((6, 45000, 20), (8, 55000, 10), (10, 65000, 0))


class Command(BaseCommand):
    help = "Create Vietnamese catalog fixtures priced in VND"

    @transaction.atomic
    def handle(self, *args, **options):
        category, _ = CatalogEntry.objects.get_or_create(
            kind="category",
            source_id="seed-moc-khoa",
            defaults={"name": "Móc khóa in 3D"},
        )
        merchant, _ = CatalogEntry.objects.get_or_create(
            kind="merchant", source_id="seed-xuong-may", defaults={"name": "Xưởng Mây"}
        )
        product, _ = Product.objects.get_or_create(
            slug="moc-khoa-ten-cua-ban",
            defaults={
                "title": "Móc khóa tên của bạn",
                "description": "Móc khóa in 3D, khắc tên theo yêu cầu.",
                "category": category,
                "merchant": merchant,
                "manufacturer": merchant.name,
                "price": 45000,
                "in_stock": 1,
            },
        )
        if product.category_id == category.pk and product.merchant_id == merchant.pk:
            repair_images(product, "seed-name")
            for size, price, stock in DEMO_SIZES:
                ProductVariant.objects.get_or_create(
                    product=product,
                    variant_key=f"size:{size}cm",
                    defaults={
                        "sku": f"DEMO-MK-TEN-{size}",
                        "size_label": f"{size} cm",
                        "price": price,
                        "stock": stock,
                        "allow_preorder": size == 10,
                    },
                )
        legacy = Product.objects.filter(
            pk="demo-product", slug="moc-khoa-khac-ten"
        ).first()
        if legacy:
            repair_images(legacy, "seed-legacy")
        self.stdout.write("Đã kiểm tra dữ liệu demo móc khóa.")


def repair_images(product: Product, prefix: str) -> None:
    """Repair known fixture paths for callers that prefix a slash."""
    replacements = {f"/{image}": image for image in DEMO_IMAGES}
    replacements.update({"/demo.png": DEMO_IMAGES[0], "demo.png": DEMO_IMAGES[0]})
    product.main_image = (
        replacements.get(product.main_image, product.main_image) or DEMO_IMAGES[0]
    )
    product.images = product.images or gallery(product.pk, prefix)
    for image in product.images:
        if image.get("image") in replacements:
            image["image"] = replacements[image["image"]]
    product.save(update_fields=["main_image", "images"])


def gallery(product_id: str, prefix: str) -> list[dict]:
    """Reference the keychain renders already shipped with Next.js."""
    return [
        {
            "imageID": f"{prefix}-{index}",
            "productID": product_id,
            "variantId": None,
            "image": url,
            "alt": f"Hình minh họa móc khóa thẻ bài {index + 1}",
            "sortOrder": index,
        }
        for index, url in enumerate(DEMO_IMAGES)
    ]
