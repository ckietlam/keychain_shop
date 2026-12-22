"""Restore a trusted backup into the isolated Compose restore database."""

import hashlib
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from ..mysql_tools import run_mysql


class Command(BaseCommand):
    help = "Restore a verified SQL backup into the empty restoredb service"

    def add_arguments(self, parser):
        parser.add_argument("input", type=Path)
        parser.add_argument("--sha256", required=True)

    def handle(self, *args, **options):
        config = connections["default"].settings_dict
        if (config["HOST"], config["NAME"]) != ("restoredb", "craft3d_restore"):
            raise CommandError("Set DB_HOST=restoredb and DB_NAME=craft3d_restore")
        with connections["default"].cursor() as cursor:
            cursor.execute("SHOW TABLES")
            if cursor.fetchone():
                raise CommandError("Restore database must be empty")
        with options["input"].open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != options["sha256"]:
                raise CommandError("Backup checksum mismatch")
            stream.seek(0)
            run_mysql("mariadb", config, [], stdin=stream)
        self.stdout.write("Restored into craft3d_restore")
