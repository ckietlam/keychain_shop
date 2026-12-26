"""Token authentication across API boundaries."""

import jwt
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User


@pytest.mark.django_db
def test_auth(settings):
    settings.JWT_SECRET = "only-for-test-accounts-and-not-production"
    settings.BCRYPT_ROUNDS = 4
    api = APIClient()
    data = {"email": "binh@example.invalid", "password": "KiemThu@123"}
    created = api.post("/api/auth/register", {**data, "role": "admin"}, format="json")
    assert created.status_code == 201 and created.data["role"] == "user"
    assert api.post("/api/auth/login", {**data, "password": "bad"}).status_code == 401
    login = api.post("/api/auth/login", data)
    assert login.status_code == 200
    token = login.data["access"]
    api.credentials(HTTP_AUTHORIZATION="Bearer " + token)
    assert api.get("/api/auth/me").data == created.data
    assert api.get("/api/admin/users").status_code == 403
    User.objects.filter(pk=created.data["id"]).update(role="admin")
    assert api.get("/api/admin/users").status_code == 200
    payload = jwt.decode(
        token, settings.JWT_SECRET, algorithms=["HS256"], audience="craft3d-api"
    )
    payload["exp"] = 1
    for invalid in (
        token + "x",
        jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256"),
    ):
        api.credentials(HTTP_AUTHORIZATION="Bearer " + invalid)
        assert api.get("/api/auth/me").status_code == 401
