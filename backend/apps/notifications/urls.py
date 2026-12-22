"""Notification routes."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.Create.as_view()),
    path("/mark-read", views.Mark.as_view()),
    path("/bulk", views.Bulk.as_view()),
    path("/<str:userId>/unread-count", views.Unread.as_view()),
    path("/<str:userId>", views.InboxOrItem.as_view()),
]
