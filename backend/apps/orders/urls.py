"""Literal routes precede dynamic order codes."""

from django.urls import path

from . import administration as admin
from . import views

urlpatterns = [
    path("admin/orders", admin.ListOrders.as_view()),
    path("admin/orders/stats", admin.Stats.as_view()),
    path("admin/orders/<str:id>", admin.Detail.as_view()),
    path("admin/orders/<str:id>/status", admin.Status.as_view()),
    path("admin/orders/<str:id>/notes", admin.Notes.as_view()),
    path("admin/orders/<str:id>/resend-email", admin.Resend.as_view()),
    path("orders", views.Checkout.as_view()),
    path("orders/my-orders", views.MyOrders.as_view()),
    path("orders/lookup", views.Lookup.as_view()),
    path("orders/<str:id>/customer-action", views.CustomerAction.as_view()),
    path("orders/<str:id>", views.OrderDetail.as_view()),
    path("order-product", views.OrderProducts.as_view()),
    path("order-product/<str:id>", views.OrderProductDetail.as_view()),
]
