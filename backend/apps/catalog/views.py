"""Controller layer for catalog, search and variants."""

from math import ceil

from django.shortcuts import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminKey, OptionalAuth

from . import queries as q
from . import services
from .models import CatalogEntry, Product, ProductVariant


def staff(request: Request) -> bool:
    return bool(request.user and request.user.is_admin)


class CatalogView(APIView):
    permission_classes = [OptionalAuth]

    def get_permissions(self):
        if self.request.method not in (
            "GET",
            "HEAD",
            "OPTIONS",
        ) or self.request.path.startswith("/api/admin/"):
            return [IsAdminKey()]
        return super().get_permissions()


class Products(CatalogView):
    def get(self, request: Request) -> Response:
        admin = request.query_params.get("mode") == "admin" or request.path.startswith(
            "/api/admin/"
        )
        if admin and not IsAdminKey().has_permission(request, self):
            return Response(
                {"error": "Unauthorized", "details": "Yêu cầu quyền quản trị viên."},
                status=401,
            )
        rows = q.products(True) if admin else q.filtered(request.query_params)
        return Response([q.product_data(p, admin) for p in rows])

    def post(self, request: Request) -> Response:
        return Response(
            q.product_data(services.write_product(request.data), related=False),
            status=201,
        )


class ProductDetail(CatalogView):
    def get(self, request: Request, id: str) -> Response:
        admin = bool(
            (
                request.query_params.get("mode") == "admin"
                or request.path.startswith("/api/admin/")
            )
            and request.user
            and request.user.is_admin
        )
        return Response(
            q.product_data(get_object_or_404(q.products(admin), pk=id), admin)
        )

    def put(self, request: Request, id: str) -> Response:
        return Response(
            q.product_data(services.write_product(request.data, id), related=False)
        )

    def delete(self, request: Request, id: str) -> Response:
        services.remove(get_object_or_404(Product, pk=id))
        return Response(status=204)


class Entries(CatalogView):
    kind = "category"

    def get(self, request: Request) -> Response:
        return Response(
            [
                q.entry_data(e, admin=staff(request))
                for e in CatalogEntry.objects.filter(kind=self.kind)
            ]
        )

    def post(self, request: Request) -> Response:
        return Response(
            q.entry_data(services.write_entry(self.kind, request.data), False),
            status=201,
        )


class EntryDetail(CatalogView):
    kind = "category"

    def get(self, request: Request, id: str) -> Response:
        return Response(
            q.entry_data(
                get_object_or_404(CatalogEntry, kind=self.kind, source_id=id),
                admin=staff(request),
            )
        )

    def put(self, request: Request, id: str) -> Response:
        return Response(
            q.entry_data(services.write_entry(self.kind, request.data, id), False)
        )

    def delete(self, request: Request, id: str) -> Response:
        services.remove(get_object_or_404(CatalogEntry, kind=self.kind, source_id=id))
        return Response(status=204)


class Search(CatalogView):
    def get(self, request: Request) -> Response:
        params = request.query_params
        if not params.get("query"):
            return Response({"error": "Query parameter is required"}, status=400)
        rows = q.search(params["query"])
        page, limit = q.number(params.get("page"), 1), q.number(params.get("limit"), 12)
        total = rows.count()
        pages = ceil(total / limit)
        data = [q.product_data(p) for p in rows[(page - 1) * limit : page * limit]]
        body = (
            {
                "products": data,
                "pagination": {
                    "page": page,
                    "limit": limit,
                    "total": total,
                    "totalPages": pages,
                },
            }
            if params.get("format") == "paginated"
            else data
        )
        return Response(
            body,
            headers={
                "X-Total-Count": str(total),
                "X-Total-Pages": str(pages),
                "X-Page": str(page),
            },
        )


class Slug(CatalogView):
    def get(self, request: Request, slug: str) -> Response:
        data = q.product_data(get_object_or_404(q.products(), slug=slug))
        # Only this three-view render has a known front-face mask.
        render = "keychain-the-bai-3d-render.jpg"
        images = [data.get("mainImage"), *(i["image"] for i in data.get("images") or [])]
        for image in images:
            if image and image.lstrip("/") in (render, f"images/products/{render}"):
                data["tryOn"] = {
                    "source": "/" + image.lstrip("/"),
                    "sizes": [
                        {"length": 6, "width": 2},
                        {"length": 8, "width": 2.6},
                        {"length": 10, "width": 3.2},
                    ],
                }
                break
        return Response(data)


class ProductVariants(CatalogView):
    def get(self, request: Request, productId: str) -> Response:
        product = get_object_or_404(Product, pk=productId, is_active=True)
        return Response(
            [
                q.variant_data(v, staff(request))
                for v in product.variants.filter(is_active=True)
            ]
        )


class VariantDetail(CatalogView):
    def get(self, request: Request, id: str) -> Response:
        variant = get_object_or_404(
            ProductVariant.objects.select_related("product"),
            pk=id,
            is_active=True,
            product__is_active=True,
        )
        product = q.columns(variant.product)
        return Response(
            {
                **q.variant_data(variant, staff(request)),
                "product": {
                    k: product[k]
                    for k in (
                        "id",
                        "title",
                        "slug",
                        "mainImage",
                        "isActive",
                        "isCustomizable",
                        "maxCustomTextLength",
                        "arEnabled",
                        "glbUrl",
                        "usdzUrl",
                    )
                },
            }
        )


class Availability(APIView):
    permission_classes = [OptionalAuth]

    def post(self, request: Request) -> Response:
        return Response(services.stock_check(request.data))
