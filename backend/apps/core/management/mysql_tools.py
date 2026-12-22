"""Run MySQL tools with credentials in a temporary option file."""

import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from django.core.management.base import CommandError


@contextmanager
def credentials(config):
    with tempfile.TemporaryDirectory(prefix="craft3d-db-") as folder:
        path = Path(folder) / "client.cnf"
        values = {
            "host": config["HOST"],
            "port": config["PORT"] or "3306",
            "user": config["USER"],
            "password": config["PASSWORD"],
            "default-character-set": "utf8mb4",
        }
        with open(path, "x", encoding="utf8", opener=_private_open) as stream:
            stream.write("[client]\n")
            for key, value in values.items():
                escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
                if "\n" in escaped or "\r" in escaped:
                    raise CommandError("Unsupported newline in MySQL options")
                stream.write(f'{key}="{escaped}"\n')
            if config["HOST"] in ("db", "restoredb"):
                stream.write("ssl-verify-server-cert=0\n")
        yield f"--defaults-file={path}"


def _private_open(path, flags):
    import os

    return os.open(path, flags, 0o600)


def run_mysql(command, config, flags, **streams):
    with credentials(config) as option:
        try:
            return subprocess.run(
                [command, option, *flags, config["NAME"]],
                check=True,
                stderr=subprocess.PIPE,
                **streams,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise CommandError(f"{command} failed for {config['NAME']}") from exc
