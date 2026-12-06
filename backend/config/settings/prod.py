"""Production settings require explicit secrets and hosts."""

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import SECRET_KEY

if len(SECRET_KEY) < 50 or not os.getenv("ALLOWED_HOSTS"):
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY and ALLOWED_HOSTS")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
