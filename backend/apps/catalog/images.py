"""Image metadata transactions and public/private HTTP endpoints."""

from urllib.parse import urlsplit

from django.db import transaction
from django.db.models import Q
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import new_id
from apps.core.permissions import IsAdminKey, IsInternalUser
from apps.core.storage import PUBLIC, TYPES, private_key, storage, upload

from .models import Product, ProductVariant
from .views import CatalogView


def single_file(request: Request):
    files = request.FILES.getlist("uploadedFile")
    if len(files) != 1:
        raise ValidationError("Exactly one file in field 'uploadedFile' is required")
    return files[0]


class MainImage(APIView):
    permission_classes = [IsAdminKey]

    def post(self, request: Request) -> Response:
        return Response(upload(single_file(request)))


class CustomerImage(APIView):
    permission_classes = [IsInternalUser]

    def post(self, request: Request) -> Response:
        if not request.data.get("productId"):
            raise ValidationError("productId is required")
        product = get_object_or_404(
            Product, id=request.data["productId"], is_active=True
        )
        if not product.allow_custom_image:
            raise PermissionDenied("Sản phẩm không hỗ trợ ảnh tùy chỉnh.")
        return Response(upload(single_file(request), request.user.id), status=201)


class CustomerStream(APIView):
    permission_classes = [IsInternalUser]

    def get(self, request: Request) -> StreamingHttpResponse:
        key, owner = private_key(
            request.query_params.get("key") or request.query_params.get("reference")
        )
        if owner != request.user.id and not request.user.is_admin:
            raise PermissionDenied("Bạn không có quyền truy cập ảnh tùy chỉnh này")
        return StreamingHttpResponse(
            storage().stream(key),
            content_type=TYPES[key.rsplit(".", 1)[1]],
            headers={"Cache-Control": "private, no-store"},
        )


class Metadata(serializers.Serializer):
    productID = serializers.CharField()
    image = serializers.CharField(max_length=191)
    alt = serializers.CharField(allow_blank=True, allow_null=True, required=False)
    sortOrder = serializers.IntegerField(min_value=0, default=0)
    variantId = serializers.CharField(allow_blank=True, allow_null=True, required=False)


def cleanup(reference: str) -> None:
    """Only remove recognized assets with no surviving references."""
    adapter = storage()
    key = reference
    if adapter.driver == "local" and reference.startswith("/uploads/"):
        key = "public/" + reference[9:]
    elif adapter.driver == "azure" and reference.startswith("https://"):
        key = urlsplit(reference).path.lstrip("/").split("/", 1)[-1]
        if (
            not PUBLIC.fullmatch(key)
            or adapter.blob(key).url.split("?")[0] != reference
        ):
            return
    if not PUBLIC.fullmatch(key):
        return
    urls = {reference, key}
    if adapter.driver == "local":
        urls.add("/uploads/" + key[7:])
    else:
        urls.add(adapter.blob(key).url.split("?")[0])
    query = Q(main_image__in=urls)
    for url in urls:
        query |= Q(images__contains=[{"image": url}])
    if not Product.objects.filter(query).exists():
        adapter.delete(key)


@transaction.atomic
def mutate(
    body: dict, image_id: str | None = None, delete: bool = False
) -> dict | None:
    """Serialize writes to a product's embedded image list."""
    serializer = Metadata(data=body, partial=bool(image_id))
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    rows = Product.objects.select_for_update()
    if image_id:
        product = get_object_or_404(rows, images__contains=[{"imageID": image_id}])
        image = next(i for i in product.images if i["imageID"] == image_id)
        previous = image["image"]
    else:
        product = get_object_or_404(rows, pk=data["productID"])
        image = {"imageID": new_id(), "alt": None, "variantId": None}
        previous = None
        product.images.append(image)
    if delete:
        product.images.remove(image)
    else:
        if data.get("productID", product.pk) != product.pk:
            raise ValidationError("Cannot reassign image to a different product")
        if data.get("variantId"):
            variant = get_object_or_404(ProductVariant, pk=data["variantId"])
            if variant.product_id != product.id:
                raise ValidationError(
                    "Variant does not belong to the specified product"
                )
        image.update(data)
        image["alt"] = (image["alt"] or "")[:255] or None
        image["variantId"] = image["variantId"] or None
    Product.objects.filter(pk=product.id).update(images=product.images)
    if previous and (delete or previous != image["image"]):
        transaction.on_commit(lambda: cleanup(previous), robust=True)
    return None if delete else image


class ImageCreate(CatalogView):
    def post(self, request: Request) -> Response:
        return Response(mutate(request.data), status=201)


class ImageDetail(CatalogView):
    def get(self, request: Request, id: str) -> Response:
        images = (
            Product.objects.filter(
                pk=id,
                **(
                    {}
                    if request.user and request.user.is_admin
                    else {"is_active": True}
                ),
            )
            .values_list("images", flat=True)
            .first()
            or []
        )
        return Response(sorted(images, key=lambda i: (i["sortOrder"], i["imageID"])))

    def put(self, request: Request, id: str) -> Response:
        return Response(mutate(request.data, id))

    def delete(self, request: Request, id: str) -> Response:
        mutate({}, id, True)
        return Response(status=204)
