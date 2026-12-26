"""Ownership, storage isolation and metadata CRUD."""

from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import CatalogEntry, Product
from apps.core.storage import private_key, upload

PNG = b"\x89PNG\r\n\x1a\n" + bytes(20)


def picture():
    return SimpleUploadedFile("demo.png", PNG, content_type="image/png")


@pytest.mark.parametrize(
    "name, mime, content",
    [
        ("demo.png", "image/png", PNG),
        ("demo.JPG", "image/jpeg", b"\xff\xd8\xff\xe0test"),
    ],
)
def test_public_image_round_trip(tmp_path, settings, client, name, mime, content):
    settings.PUBLIC_UPLOADS = tmp_path / "public"
    settings.STORAGE_PROVIDER = "local"
    result = upload(SimpleUploadedFile(name, content, content_type=mime))
    url = result["url"]
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Type"] == mime
    assert response["X-Content-Type-Options"] == "nosniff"
    assert b"".join(response.streaming_content) == content
    assert client.head(url).status_code == 200
    assert client.post(url).status_code == 405

    settings.STORAGE_PROVIDER = "azure"
    assert client.get(url).status_code == 404


def test_public_image_path_is_restricted(tmp_path, settings, client):
    settings.STORAGE_PROVIDER = "local"
    settings.PUBLIC_UPLOADS = tmp_path / "public"
    settings.PRIVATE_UPLOADS = tmp_path
    private = upload(picture(), "owner")
    filename = private["key"].split("/")[-1]
    for path in (
        f"/uploads/{private['key']}",
        f"/uploads/products/{filename}",
        "/uploads/products/demo.html",
        "/uploads/products/",
    ):
        assert client.get(path).status_code == 404


@pytest.mark.django_db
def test_uploads(tmp_path, settings):
    settings.PUBLIC_UPLOADS = tmp_path / "public"
    settings.PRIVATE_UPLOADS = tmp_path / "private"
    settings.ADMIN_API_KEY = "admin-upload-demo-only"
    settings.INTERNAL_API_SECRET = "user-upload-demo-only"
    client = APIClient()
    client.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    product = Product.objects.create(
        slug="test",
        title="Test",
        allow_custom_image=True,
        category=CatalogEntry.objects.create(kind="category", name="Test"),
        merchant=CatalogEntry.objects.create(kind="merchant", name="Test"),
    )
    main = client.post("/api/main-image", {"uploadedFile": picture()})
    assert main.status_code == 200 and main.data["url"].startswith("/uploads/products/")
    image = client.post(
        "/api/images",
        {"productID": product.id, "image": main.data["url"]},
        format="json",
    )
    assert image.status_code == 201, image.data
    url = "/api/images/" + image.data["imageID"]
    assert client.put(url, {"sortOrder": 2}, format="json").data["sortOrder"] == 2
    assert client.get("/api/images/" + product.id).data[0]["image"] == main.data["url"]
    assert client.delete(url).status_code == 204
    owner = User.objects.create(email="owner@example.invalid")
    client.credentials(
        HTTP_X_INTERNAL_SECRET=settings.INTERNAL_API_SECRET, HTTP_X_USER_ID=owner.id
    )
    result = client.post(
        "/api/customer-images", {"uploadedFile": picture(), "productId": product.id}
    )
    assert result.status_code == 201, result.data
    params = {"reference": result.data["reference"]}
    stream = client.get("/api/customer-images/stream", params)
    assert (
        b"".join(stream.streaming_content) == PNG
        and stream["Cache-Control"] == "private, no-store"
    )
    other = User.objects.create(email="other@example.invalid")
    client.credentials(
        HTTP_X_INTERNAL_SECRET=settings.INTERNAL_API_SECRET, HTTP_X_USER_ID=other.id
    )
    assert client.get("/api/customer-images/stream", params).status_code == 403


def test_reject():
    with pytest.raises(ValidationError):
        private_key("private/customer-custom/../a.png")
    for name, content, mime in [
        ("a.png", b"<html>", "image/png"),
        ("a.jpg", PNG, "image/jpeg"),
        ("a.png", PNG, "image/webp"),
        ("a.png", PNG + bytes(5242880), "image/png"),
    ]:
        with pytest.raises(ValidationError):
            upload(SimpleUploadedFile(name, content, content_type=mime))


def test_azure(settings):
    settings.STORAGE_PROVIDER = "azure"
    settings.AZURE_CONNECTION = "mock"
    settings.AZURE_CONTAINERS = {"public": "catalog", "private": "personal"}
    with patch("azure.storage.blob.BlobServiceClient.from_connection_string") as mock:
        result = upload(picture(), "owner")
        assert "url" not in result
        mock.return_value.get_blob_client.assert_called_once_with(
            container="personal", blob=result["key"]
        )
