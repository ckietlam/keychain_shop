"""Account API checks against MySQL."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.passwords import verify_password

pytestmark = pytest.mark.django_db


@pytest.fixture
def api(settings):
    settings.BCRYPT_ROUNDS = 4
    settings.ADMIN_API_KEY = "fake-admin-key-for-tests"
    settings.INTERNAL_API_SECRET = "internal-secret-for-tests"
    settings.NEXTAUTH_SECRET = "fake-session-secret-for-tests"
    return APIClient()


def test_users(api, settings):
    data = {"email": "an@example.invalid", "password": "Test1234!", "role": "admin"}
    created = api.post("/api/users", data, format="json")
    assert created.status_code == 201
    assert created.data["role"] == "user" and "password" not in created.data
    assert api.post("/api/users", data, format="json").status_code == 409
    url = "/api/users/" + created.data["id"]
    assert api.get(url).status_code == 401
    assert api.get("/api/admin/users").status_code == 401
    assert api.post("/api/admin/users", data, format="json").status_code == 401
    api.credentials(
        HTTP_X_INTERNAL_SECRET=settings.INTERNAL_API_SECRET,
        HTTP_X_USER_ID=created.data["id"],
    )
    assert api.get(url).status_code == 200
    assert api.get("/api/users/email/an@example.invalid").status_code == 200
    assert api.get("/api/users/email/other@example.invalid").status_code == 403
    assert api.put(url, {"role": "admin"}, format="json").status_code == 403
    assert api.put(url, {"password": "notallowed"}, format="json").status_code == 403
    assert api.put(url, {"name": "An"}, format="json").data["name"] == "An"
    assert api.delete(url).status_code == 403
    api.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)
    assert api.get("/api/admin/users").status_code == 200
    assert api.delete(url).status_code == 204


def test_reset(api, mailoutbox):
    email = "thu@example.invalid"
    user = User.objects.create(email=email)
    url = "/api/users/forgot-password"
    assert (
        api.post(url, {"email": email}).data
        == api.post(url, {"email": "none@example.invalid"}).data
    )
    assert len(mailoutbox) == 1
    token = mailoutbox[0].body.split("?token=")[1]
    data = {"token": token, "newPassword": "MatKhau!123"}
    assert api.post("/api/users/reset-password", data).status_code == 200
    assert api.post("/api/users/reset-password", data).status_code == 400
    user.refresh_from_db()
    assert verify_password(data["newPassword"], user.password)
