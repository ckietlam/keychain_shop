"""Management command lifecycle."""

from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from apps.accounts.models import User


@pytest.mark.django_db
def test_commands(settings, monkeypatch):
    settings.BCRYPT_ROUNDS = 4
    monkeypatch.setattr(
        "apps.accounts.management.commands.createadmin.getpass",
        lambda prompt: "localTest!123",
    )
    email = "admin@example.invalid"
    call_command("createadmin", email)
    with pytest.raises(CommandError):
        call_command("createadmin", email)
    user = User.objects.create(email="new@example.invalid")
    for _ in range(2):
        call_command("makeadmin", user.email)
    assert User.objects.filter(role="admin").count() == 2
    result = StringIO()
    call_command("listusers", stdout=result)
    assert email in result.getvalue() and "$2" not in result.getvalue()
