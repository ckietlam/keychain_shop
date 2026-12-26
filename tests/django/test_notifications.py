"""Inbox ownership and channel separation."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.notifications.models import Message


@pytest.mark.django_db
def test_inbox(settings):
    settings.ADMIN_API_KEY = "only-for-inbox-admin"
    settings.INTERNAL_API_SECRET = "only-for-inbox-user"
    actor = User.objects.create(email="an@example.invalid")
    other = User.objects.create(email="chi@example.invalid")
    mail = Message.objects.create(channel="email", user=actor, type="PAYMENT_SUCCESS")
    api = APIClient()
    base = "/api/notifications"
    url = base + "/" + actor.id
    assert api.get(url).status_code == 401
    api.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    data = {
        "userId": actor.id,
        "title": "Đã giao hàng",
        "message": "Đặt hàng",
        "type": "ORDER_UPDATE",
        "priority": "HIGH",
    }
    one = api.post(base, data, format="json").data["id"]
    second = api.post(base, {**data, "userId": other.id}, format="json").data["id"]
    api.credentials(
        HTTP_X_INTERNAL_SECRET=settings.INTERNAL_API_SECRET, HTTP_X_USER_ID=actor.id
    )
    assert api.post(base, data, format="json").status_code == 403
    assert api.get(url + "?sortBy=priority").data["total"] == 1
    assert api.get(base + "/" + other.id).status_code == 403
    assert api.get(url + "/unread-count").data["unreadCount"] == 1
    assert (
        api.put(base + "/" + mail.id, {"isRead": True}, format="json").status_code
        == 404
    )
    batch = {"notificationIds": [one, second], "userId": actor.id}
    assert api.post(base + "/mark-read", batch, format="json").status_code == 403
    assert not Message.objects.get(id=one).is_read
    batch["notificationIds"] = [one]
    assert api.post(base + "/mark-read", batch, format="json").data["updatedCount"] == 1
    assert api.delete(base + "/bulk", batch, format="json").data["deletedCount"] == 1
    assert Message.objects.count() == 2
