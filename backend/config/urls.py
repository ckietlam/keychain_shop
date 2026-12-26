"""API root."""

from django.urls import include, path

from apps.accounts.auth_views import Login, Me, Register
from apps.core.views import health, limits, product_image

handler500 = "apps.core.exceptions.server_error"
urlpatterns = [
    path("health", health),
    path("rate-limit-info", limits),
    path("uploads/products/<str:filename>", product_image),
]


urlpatterns += [
    path(prefix, include("apps.accounts.urls"))
    for prefix in ("api/users", "api/admin/users")
]
urlpatterns += [
    path("api/auth/register", Register.as_view()),
    path("api/auth/login", Login.as_view()),
    path("api/auth/me", Me.as_view()),
]
urlpatterns.append(path("api/", include("apps.catalog.urls")))
urlpatterns.append(path("api/", include("apps.orders.urls")))
urlpatterns.append(path("api/payments/sepay/", include("apps.payments.urls")))
urlpatterns.append(path("api/notifications", include("apps.notifications.urls")))
