"""SePay endpoints."""

from django.urls import path

from . import views
from .ipn import IPN

urlpatterns = [
    path("availability", views.Availability.as_view()),
    path("ipn", IPN.as_view()),
    path("checkout-session", views.CheckoutSession.as_view()),
    path("status/<str:orderCode>", views.PaymentStatus.as_view()),
]
