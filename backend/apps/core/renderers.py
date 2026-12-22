"""Preserve Prisma's millisecond timestamps in JSON responses."""

from datetime import datetime, timezone

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder


class PrismaJSONEncoder(JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime) and obj.utcoffset() is not None:
            return (
                obj.astimezone(timezone.utc)
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z")
            )
        return super().default(obj)


class PrismaJSONRenderer(JSONRenderer):
    encoder_class = PrismaJSONEncoder
