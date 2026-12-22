"""Only mirror admin aliases present in Express."""

from django.urls import path

from . import bulk, images, views

urlpatterns = [
    path("search", views.Search.as_view()),
    path("slugs/<str:slug>", views.Slug.as_view()),
    path("variants/product/<str:productId>", views.ProductVariants.as_view()),
    path("variants/check-stock", views.Availability.as_view()),
    path("variants/<str:id>", views.VariantDetail.as_view()),
]
for prefix in ("", "admin/"):
    urlpatterns.extend(
        [
            path(prefix + "products", views.Products.as_view()),
            path(prefix + "products/<str:id>", views.ProductDetail.as_view()),
        ]
    )
    for endpoint, kind in [("categories", "category"), ("merchants", "merchant")]:
        urlpatterns.extend(
            [
                path(prefix + endpoint, views.Entries.as_view(kind=kind)),
                path(
                    prefix + endpoint + "/<str:id>",
                    views.EntryDetail.as_view(kind=kind),
                ),
            ]
        )
urlpatterns.extend(
    [
        path("main-image", images.MainImage.as_view()),
        path("customer-images", images.CustomerImage.as_view()),
        path("customer-images/stream", images.CustomerStream.as_view()),
    ]
)
for prefix in ("", "admin/"):
    urlpatterns.extend(
        [
            path(prefix + "images", images.ImageCreate.as_view()),
            path(prefix + "images/<str:id>", images.ImageDetail.as_view()),
        ]
    )
for prefix in ("", "admin/"):
    urlpatterns.extend(
        [
            path(prefix + "bulk-upload", bulk.Batches.as_view()),
            path(prefix + "bulk-upload/<str:batchId>", bulk.BatchDetail.as_view()),
        ]
    )
