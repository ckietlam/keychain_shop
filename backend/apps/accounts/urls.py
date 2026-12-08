"""Legacy paths."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.Users.as_view()),
    path("/forgot-password", views.Forgot.as_view()),
    path("/reset-password", views.Reset.as_view()),
    path("/email/<str:email>", views.Lookup.as_view()),
    path("/<str:id>", views.UserDetail.as_view()),
]
