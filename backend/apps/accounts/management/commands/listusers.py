"""List accounts without password hashes."""

from django.core.management.base import BaseCommand

from apps.accounts.models import User


class Command(BaseCommand):
    help = "List account IDs, roles and email addresses"

    def handle(self, *args, **options) -> None:
        for uid, role, email in (
            User.objects.order_by("email").values_list("id", "role", "email").iterator()
        ):
            self.stdout.write(f"{uid}\t{role}\t{email}")
