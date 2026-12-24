"""Django management entry point."""

import os
import sys
from pathlib import Path

from django.core.management import execute_from_command_line


def load_local_environment() -> None:
    """Load backend/.env.local, keeping explicit shell variables authoritative."""
    env_path = Path(__file__).with_name(".env.local")
    try:
        lines = env_path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if name.startswith("export "):
            name = name[7:].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'"):
            value = value[1:-1]
        if name and name.replace("_", "").isalnum():
            os.environ.setdefault(name, value)


if __name__ == "__main__":
    load_local_environment()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    execute_from_command_line(sys.argv)
