"""Prisma-compatible local and OAuth users."""

from uuid import uuid4

from django.db import models


def new_id() -> str:
    """Generate the UUID string used by the legacy API."""
    return str(uuid4())


class User(models.Model):
    """Preserve all eight columns selected by NextAuth."""

    id = models.CharField(primary_key=True, max_length=191, default=new_id)
    email = models.CharField(unique=True, max_length=191)
    password = models.CharField(null=True, max_length=191)
    role = models.CharField(null=True, default="user", max_length=191)
    name = models.CharField(null=True, max_length=191)
    lastname = models.CharField(null=True, max_length=191)
    phone = models.CharField(null=True, max_length=191)
    address = models.CharField(null=True, max_length=191)

    class Meta:
        db_table = "User"
