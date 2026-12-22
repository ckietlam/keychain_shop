"""Create a new admin without passing passwords in process arguments."""

from argparse import ArgumentParser
from getpass import getpass

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.serializers import AccountInput
from apps.accounts.services import DuplicateEmail, save_account


class Command(BaseCommand):
    help = "Create an admin with an interactive password prompt"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("email")

    def handle(self, *args, **options) -> None:
        raw = getpass("Password: ")
        if raw != getpass("Confirm password: "):
            raise CommandError("Passwords do not match")
        body = AccountInput(
            data={"email": options["email"], "password": raw, "role": "admin"}
        )
        if not body.is_valid():
            raise CommandError(
                "Invalid email or password shorter than eight characters"
            )
        try:
            user = save_account(body.validated_data, True)
        except DuplicateEmail as exc:
            raise CommandError("Email already exists") from exc
        self.stdout.write(f"Created admin {user.id}")
