"""Relational and JSON integrity checks."""

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.catalog.models import CatalogEntry, Product, ProductVariant


@pytest.fixture
def product(db):
    category = CatalogEntry.objects.create(
        kind="category", source_id="same", name="Móc khóa"
    )
    merchant = CatalogEntry.objects.create(
        kind="merchant", source_id="same", name="Thủ công"
    )
    return Product.objects.create(
        category=category,
        merchant=merchant,
        slug="moc-khoa",
        title="Móc khóa",
        price=35000,
    )


def test_integrity(product):
    with pytest.raises(ValidationError):
        Product.objects.create(
            category=product.merchant,
            merchant=product.category,
            title="Sai",
            slug="sai",
        )
    data = dict(
        product=product, variant_key="s", size_label="6cm", price=35000, sku="SK"
    )
    variant = ProductVariant.objects.create(**data)
    for changes in ({"slug": product.slug}, {"variant_key": "m"}, {"sku": "other"}):
        with pytest.raises(IntegrityError), transaction.atomic():
            if "slug" in changes:
                Product.objects.create(
                    category=product.category,
                    merchant=product.merchant,
                    title="Trùng",
                    **changes,
                )
            else:
                ProductVariant.objects.create(**{**data, **changes})
    product.images = [{"imageID": "a", "variantId": variant.id}]
    product.save()
    variant.delete()
    product.refresh_from_db()
    assert product.images[0]["variantId"] is None


def test_catalog_api(product, settings):
    from rest_framework.test import APIClient

    client = APIClient()
    settings.ADMIN_API_KEY = "test-catalog-only-12345"
    assert client.get("/api/products").data[0]["categoryId"] == "same"
    assert client.get("/api/products", {"filters[price][$gt]": "35000"}).data == []
    assert client.get("/api/admin/categories").status_code == 401
    assert client.get("/api/products?mode=admin").status_code == 401
    assert client.get("/api/slugs/moc-khoa").data["id"] == product.id
    search = client.get("/api/search", {"query": "Móc", "format": "paginated"})
    assert search["X-Total-Count"] == "1" and search.data["pagination"]["total"] == 1
    variant = ProductVariant.objects.create(
        product=product,
        variant_key="m",
        size_label="8cm",
        price=45000,
        sku="S",
        stock=1,
    )
    assert client.get("/api/variants/" + variant.id).data["productId"] == product.id
    assert not client.post(
        "/api/variants/check-stock",
        {"variantId": variant.id, "quantity": 2},
        format="json",
    ).data["available"]
    client.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    for prefix in ("/api", "/api/admin"):
        assert (
            client.put(f"{prefix}/categories/same", {}, format="json").status_code
            == 400
        )
        assert (
            client.put(
                f"{prefix}/categories/missing", {"name": "New"}, format="json"
            ).status_code
            == 404
        )
        assert client.post(f"{prefix}/merchants", {}, format="json").status_code == 400
        assert (
            client.put(
                f"{prefix}/merchants/missing", {"name": "New"}, format="json"
            ).status_code
            == 404
        )
        assert client.delete(f"{prefix}/merchants/missing").status_code == 404
    body = {
        "title": "Bảng tên",
        "categoryId": "same",
        "merchantId": "same",
        "slug": "bang-ten",
        "price": 40000,
    }
    res = client.post("/api/admin/products", body, format="json")
    assert res.status_code == 201, res.data
    url = "/api/products/" + res.data["id"]
    assert (
        client.put(url, {"customFontOptions": [{}]}, format="json").status_code == 400
    )
    assert client.put(url, {"isActive": False}, format="json").status_code == 200
    assert client.get(url).status_code == 404
    assert client.delete("/api/categories/same").status_code == 400
    assert client.delete(url).status_code == 204


def test_bulk(product, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from rest_framework.test import APIClient

    settings.ADMIN_API_KEY = "fake-key-csv-test1234"
    client = APIClient()
    client.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    raw = "title,slug,price,categoryId,merchantId\nDemo,demo,30000,same,same\nBad,bad,-1,same,same\n"
    res = client.post(
        "/api/admin/bulk-upload",
        {"file": SimpleUploadedFile("sample.csv", raw.encode())},
    )
    assert res.status_code == 201 and res.data["status"] == "PARTIAL", res.data
    url = "/api/bulk-upload/" + res.data["batchId"]
    first = client.get(url).data["items"][0]
    assert first["product"]["price"] == 30000
    res = client.put(
        url,
        {"items": [{"itemId": first["id"], "price": 35000, "inStock": 1}]},
        format="json",
    )
    assert res.data["updatedCount"] == 1
    assert Product.objects.get(slug="demo").price == 35000
    assert client.delete(url + "?deleteProducts=true").status_code == 200
    assert not Product.objects.filter(slug="demo").exists()


def test_visibility_and_csv_default(product, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from rest_framework.test import APIClient

    api = APIClient()
    settings.ADMIN_API_KEY = "catalog-visibility-demo"
    v = ProductVariant.objects.create(
        product=product,
        variant_key="m",
        size_label="7cm",
        price=35000,
        sku="TEST",
        cost_price=10000,
    )
    assert "costPrice" not in api.get("/api/products").data[0]["variants"][0]
    assert "costPrice" not in api.get("/api/variants/" + v.id).data
    product.is_active = False
    product.save()
    assert api.get("/api/merchants/same").data["products"] == []
    api.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    assert api.get("/api/admin/merchants").data[0]["products"][0]["id"] == product.id
    assert api.get("/api/admin/products").data[0]["variants"][0]["costPrice"] == 10000
    raw = b"title,slug,price,categoryId\nProduct,csv-new,30000,same\n"
    for default, status in [("", "FAILED"), ("same", "COMPLETED")]:
        settings.DEFAULT_MERCHANT_ID = default
        result = api.post(
            "/api/bulk-upload", {"file": SimpleUploadedFile("demo.csv", raw)}
        )
        assert result.data["status"] == status
