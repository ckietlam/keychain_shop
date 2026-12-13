"""Access checks across guest, customer and administrator entry points."""
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User


@pytest.mark.django_db
def test_role_boundaries(settings):
    settings.ADMIN_API_KEY = "admin-role-matrix-test-only"
    settings.INTERNAL_API_SECRET = "internal-role-matrix-test-only"
    owner = User.objects.create(email="role-owner@example.invalid")
    other = User.objects.create(email="role-other@example.invalid")
    guest = APIClient()
    customer = APIClient()
    customer.credentials(
        HTTP_X_INTERNAL_SECRET=settings.INTERNAL_API_SECRET,
        HTTP_X_USER_ID=owner.id,
    )
    admin = APIClient()
    admin.credentials(HTTP_X_ADMIN_KEY=settings.ADMIN_API_KEY)

    for path in ("/api/admin/orders", "/api/admin/users", "/api/admin/products"):
        assert guest.get(path).status_code == 401
        assert customer.get(path).status_code == 403
        assert admin.get(path).status_code == 200

    owner_path = f"/api/users/{owner.id}"
    other_path = f"/api/users/{other.id}"
    assert guest.get(owner_path).status_code == 401
    assert customer.get(owner_path).status_code == 200
    assert customer.get(other_path).status_code == 403
    assert customer.put(other_path, {"name": "Wrong owner"}, format="json").status_code == 403
    assert admin.get(other_path).status_code == 200
    assert customer.get(f"/api/notifications/{other.id}").status_code == 403
    assert customer.get("/api/orders/my-orders").status_code == 200
