"""Local development with synthetic data only."""

from .base import *  # noqa: F403
from .base import SECRET_KEY

SECRET_KEY = SECRET_KEY or "local-only-insecure-development-key"
DEBUG = True
CORS_ALLOWED_ORIGIN_REGEXES = [r"^http://localhost:\d+$"]
