"""Short-lived access tokens for clients outside NextAuth."""

from datetime import timedelta

import jwt
from django.conf import settings
from django.utils.timezone import now
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework.request import Request

from apps.core.authentication import Principal, lookup

ISSUER = "craft3d"
AUDIENCE = "craft3d-api"


def signing_key() -> str:
    """Never use the shared service keys as the JWT signing key."""
    secret = settings.JWT_SECRET
    if len(secret.encode()) < 32 or secret in (
        settings.NEXTAUTH_SECRET,
        settings.ADMIN_API_KEY,
        settings.INTERNAL_API_SECRET,
        settings.SECRET_KEY,
    ):
        raise APIException("Chưa cấu hình khóa JWT độc lập.")
    return secret


def issue(uid: str) -> str:
    instant = now()
    return jwt.encode(
        {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": uid,
            "iat": instant,
            "exp": instant + timedelta(minutes=15),
        },
        signing_key(),
        algorithm="HS256",
    )


class JwtAuthentication(BaseAuthentication):
    """Resolve the current database role on every request."""

    def authenticate(self, request: Request) -> tuple[Principal, str] | None:
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        if not header.startswith("Bearer "):
            raise AuthenticationFailed("Thông tin xác thực không hợp lệ.")
        try:
            claims = jwt.decode(
                header[7:].strip(),
                signing_key(),
                algorithms=["HS256"],
                issuer=ISSUER,
                audience=AUDIENCE,
                options={"require": ["iat", "exp", "sub", "iss", "aud"]},
            )
        except jwt.InvalidTokenError as exc:
            raise AuthenticationFailed("Token không hợp lệ hoặc đã hết hạn.") from exc
        actor = lookup(claims["sub"], "")
        if (
            request.headers.get("x-user-id", actor.id) != actor.id
            or request.headers.get("x-user-email", actor.email) != actor.email
        ):
            raise AuthenticationFailed("Thông tin xác thực mâu thuẫn.")
        return actor, "jwt"
