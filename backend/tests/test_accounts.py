"""MySQL and bcryptjs compatibility fixtures."""

import pytest
from rest_framework.exceptions import AuthenticationFailed

from apps.accounts.models import User
from apps.accounts.passwords import hash_password, verify_password
from apps.core.authentication import lookup


def test_bcryptjs(settings):
    settings.BCRYPT_ROUNDS = 4
    assert verify_password(
        "ĐăngNhập!1", "$2a$04$hbpRoyRy690n5BfeVg116OxQywqdsb2tj1g.wsZc.A7z8ly9OmwI2"
    )
    assert verify_password(
        "á" * 38, "$2a$04$rFGGez2TDhl2pjZUiGR15eP6YliZQ5GWlY/i1KZrhtvNYruHW.lL2"
    )
    hashed = hash_password("á" * 36)
    assert hashed.startswith("$2b$")
    assert verify_password("á" * 36, hashed)
    assert not verify_password("wrong", hashed)
    assert not verify_password("anything", None)


@pytest.mark.django_db
def test_identity():
    user = User.objects.create(
        id="test-nanoid", name="Thủy", email="test@example.invalid"
    )
    assert lookup(user.id, user.email).id == user.id
    with pytest.raises(AuthenticationFailed):
        lookup(user.id, "other@example.invalid")
