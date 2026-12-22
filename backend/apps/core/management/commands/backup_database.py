"""Export a consistent InnoDB snapshot."""

import hashlib
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from ..mysql_tools import run_mysql


class Command(BaseCommand):
    help = "Create a SQL backup and print its SHA-256"

    def add_arguments(self, parser):
        parser.add_argument("output", type=Path)

    def handle(self, *args, **options):
        path = options["output"]
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("xb") as stream:
                try:
                    run_mysql(
                        "mariadb-dump",
                        connections["default"].settings_dict,
                        [
                            "--single-transaction",
                            "--skip-lock-tables",
                            "--no-tablespaces",
                        ],
                        stdout=stream,
                    )
                except CommandError:
                    stream.close()
                    path.unlink()
                    raise
        except FileExistsError as exc:
            raise CommandError("Backup path already exists") from exc
        with path.open("rb") as stream:
            self.stdout.write(hashlib.file_digest(stream, "sha256").hexdigest())
