"""Separate public assets and owner-only uploads."""

import re
from abc import ABC, abstractmethod
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit
from uuid import uuid4

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from rest_framework.exceptions import APIException, NotFound, ValidationError

TYPES = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "png": "image/png",
}
PRIVATE = re.compile(
    r"private/customer-custom/([a-zA-Z0-9_-]+)/[a-fA-F0-9-]+\.(jpg|jpeg|png|webp)"
)
PUBLIC = re.compile(r"public/products/[a-fA-F0-9-]+\.(jpg|jpeg|png|webp)")


def private_key(value: str) -> tuple[str, str]:
    """Validate the exact key after decoding a Next proxy reference."""
    if not isinstance(value, str):
        raise ValidationError("Invalid private image key")
    if value.startswith("/api/customer-images?"):
        value = parse_qs(urlsplit(value).query).get("key", [""])[0]
    match = PRIVATE.fullmatch(value)
    if not match:
        raise ValidationError("Invalid private image key")
    return value, match[1]


def validate_image(file: UploadedFile) -> tuple[bytes, str]:
    """Match file extension, MIME and image signature within five MiB."""
    if not file or not 0 < file.size <= 5 * 1024 * 1024:
        raise ValidationError("Invalid file size")
    ext = Path(file.name).suffix.lower().lstrip(".")
    data = file.read()
    detected = None
    if data.startswith(b"\xff\xd8\xff"):
        detected = "jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        detected = "png"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        detected = "webp"
    if ext == "jpeg":
        ext = "jpg"
    if (
        not detected
        or ext != detected
        or (file.content_type and file.content_type.split(";")[0].lower() != TYPES[ext])
    ):
        raise ValidationError("Invalid image format or MIME type")
    return data, ext


class StorageBackend(ABC):
    """Server-generated keys only."""

    driver: str

    @abstractmethod
    def save(self, key: str, data: bytes, mime: str) -> str | None: ...
    @abstractmethod
    def stream(self, key: str) -> Iterator[bytes]: ...
    @abstractmethod
    def exists(self, key: str) -> bool: ...
    @abstractmethod
    def delete(self, key: str) -> None: ...


class LocalStorage(StorageBackend):
    driver = "local"

    def location(self, key: str) -> Path:
        if PUBLIC.fullmatch(key):
            base = Path(settings.PUBLIC_UPLOADS).resolve()
            relative = key.removeprefix("public/")
        else:
            private_key(key)
            base = Path(settings.PRIVATE_UPLOADS).resolve()
            relative = key
        target = (base / relative).resolve()
        if not target.is_relative_to(base):
            raise ValidationError("Invalid storage key")
        return target

    def save(self, key: str, data: bytes, mime: str) -> str | None:
        path = self.location(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as dest:
            dest.write(data)
        return "/uploads/" + key[7:] if PUBLIC.fullmatch(key) else None

    def stream(self, key: str) -> Iterator[bytes]:
        path = self.location(key)
        if not path.is_file():
            raise NotFound()
        return self.chunks(path)

    @staticmethod
    def chunks(path: Path) -> Iterator[bytes]:
        with path.open("rb") as source:
            yield from iter(lambda: source.read(65536), b"")

    def exists(self, key: str) -> bool:
        return self.location(key).is_file()

    def delete(self, key: str) -> None:
        self.location(key).unlink(missing_ok=True)


class AzureBlobStorage(StorageBackend):
    driver = "azure"

    def __init__(self) -> None:
        from azure.storage.blob import BlobServiceClient

        if (
            not settings.AZURE_CONNECTION
            or not all(settings.AZURE_CONTAINERS.values())
            or len(set(settings.AZURE_CONTAINERS.values())) != 2
        ):
            raise APIException("Azure storage configuration incomplete")
        self.client = BlobServiceClient.from_connection_string(
            settings.AZURE_CONNECTION
        )

    def blob(self, key: str):
        if not PUBLIC.fullmatch(key):
            private_key(key)
        return self.client.get_blob_client(
            container=settings.AZURE_CONTAINERS[key.split("/")[0]], blob=key
        )

    def save(self, key: str, data: bytes, mime: str) -> str | None:
        from azure.storage.blob import ContentSettings

        blob = self.blob(key)
        blob.upload_blob(data, content_settings=ContentSettings(content_type=mime))
        return blob.url.split("?")[0] if PUBLIC.fullmatch(key) else None

    def stream(self, key: str) -> Iterator[bytes]:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            return self.blob(key).download_blob().chunks()
        except ResourceNotFoundError as exc:
            raise NotFound() from exc

    def exists(self, key: str) -> bool:
        return self.blob(key).exists()

    def delete(self, key: str) -> None:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            self.blob(key).delete_blob()
        except ResourceNotFoundError:
            pass


def storage() -> StorageBackend:
    if settings.STORAGE_PROVIDER == "azure":
        return AzureBlobStorage()
    if settings.STORAGE_PROVIDER != "local":
        raise APIException("Unsupported storage provider")
    return LocalStorage()


def upload(file: UploadedFile, owner: str | None = None) -> dict:
    """Public uploads return URLs, private uploads expose only a proxy reference."""
    data, ext = validate_image(file)
    if owner is not None and not re.fullmatch("[a-zA-Z0-9_-]+", owner):
        raise ValidationError("Invalid owner")
    folder = f"private/customer-custom/{owner}" if owner else "public/products"
    key = f"{folder}/{uuid4()}.{ext}"
    adapter = storage()
    url = adapter.save(key, data, TYPES[ext])
    result = {
        "key": key,
        "storageDriver": adapter.driver,
        "visibility": key.split("/")[0],
        "mimeType": TYPES[ext],
        "size": len(data),
    }
    if owner:
        return {
            **result,
            "message": "Tải ảnh tùy chỉnh thành công",
            "reference": "/api/customer-images?key=" + quote(key, safe=""),
        }
    return {**result, "message": "Upload ảnh thành công", "url": url}
