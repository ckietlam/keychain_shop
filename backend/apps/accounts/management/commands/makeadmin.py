"""Promote an existing account by exact email."""

from argparse import ArgumentParser

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User


class Command(BaseCommand):
    help = "Promote an existing account to admin"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("email")

    def handle(self, *args, **options) -> None:
        if not User.objects.filter(email=options["email"].strip().lower()).update(
            role="admin"
        ):
            raise CommandError("User not found")
        self.stdout.write("Admin role confirmed")
