"""Authorization policy without a database."""

import pytest
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.test import APIRequestFactory

from apps.core import authentication as auth
from apps.core.permissions import IsAdminKey, IsInternalUser, OptionalAuth

KEY = "admin-test-123456789"
INTERNAL = "internal-test-123456789"


@pytest.fixture(autouse=True)
def keys(settings):
    settings.ADMIN_API_KEY = KEY
    settings.INTERNAL_API_SECRET = INTERNAL
    settings.NEXTAUTH_SECRET = "session-test-123456789"


def resolve(**headers):
    request = APIRequestFactory().get("/", headers=headers)
    request.user, request.auth = auth.HeaderAuthentication().authenticate(request) or (
        None,
        None,
    )
    return request


@pytest.mark.parametrize(
    "key", ["", "short", "thuongmaidientu2026", "session-test-123456789"]
)
def test_blocked(key):
    assert not auth.matches(key, key)


@pytest.mark.parametrize("name", ["x-admin-key", "x-admin-token", "authorization"])
def test_admin(name):
    request = resolve(**{name: ("Bearer " if name == "authorization" else "") + KEY})
    assert IsAdminKey().has_permission(request, None)
    assert not IsInternalUser().has_permission(request, None)


def test_untrusted():
    req = resolve(**{"x-user-id": "1", "x-user-email": "admin@example.invalid"})
    assert OptionalAuth().has_permission(req, None)
    assert not IsAdminKey().has_permission(req, None)
    assert not IsInternalUser().has_permission(req, None)


@pytest.mark.parametrize(
    "values",
    [
        {"x-internal-secret": INTERNAL},
        {"x-admin-key": INTERNAL},
        {"x-admin-token": "incorrect"},
        {"x-internal-secret": "wrong", "x-user-id": "1"},
        {"x-admin-key": KEY, "authorization": "Bearer invalid"},
    ],
)
def test_invalid(values):
    with pytest.raises(AuthenticationFailed):
        resolve(**values)


def test_no_config(settings):
    settings.ADMIN_API_KEY = ""
    with pytest.raises(AuthenticationFailed):
        resolve(**{"x-admin-key": KEY})


def test_internal(monkeypatch):
    monkeypatch.setattr(
        auth, "lookup", lambda uid, email: auth.Principal(uid, email, "user")
    )
    req = resolve(**{"x-internal-secret": INTERNAL, "x-user-id": "abc"})
    assert IsInternalUser().has_permission(req, None)
    assert not IsAdminKey().has_permission(req, None)
