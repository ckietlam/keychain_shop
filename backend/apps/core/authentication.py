"""Trusted Next.js service headers."""

import hmac
from dataclasses import dataclass

from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request


@dataclass(frozen=True)
class Principal:
    """Verified identity without credentials."""

    id: str | None
    email: str
    role: str
    is_authenticated: bool = True

    @property
    def is_admin(self) -> bool:
        return self.role in ("admin", "ADMIN")


def matches(value: str, expected: str) -> bool:
    """Reject weak or forbidden values before comparing bytes."""
    if not value or not expected or min(len(value.strip()), len(expected.strip())) < 16:
        return False
    return value not in (
        "thuongmaidientu2026",
        settings.NEXTAUTH_SECRET,
    ) and hmac.compare_digest(value.encode(), expected.encode())


def lookup(user_id: str, email: str) -> Principal:
    """All supplied claims must belong to the same user."""
    from apps.accounts.models import User

    query = {}
    if user_id:
        query["id"] = user_id
    if email:
        query["email"] = email
    user = (
        User.objects.filter(**query).only("id", "email", "role").first()
        if query
        else None
    )
    if not user or (user_id and user.id != user_id):
        raise AuthenticationFailed("Tài khoản người dùng không tồn tại.")
    return Principal(user.id, user.email, user.role or "user")


class HeaderAuthentication(BaseAuthentication):
    """Separate admin keys from dedicated internal proxy secrets."""

    def authenticate_header(self, request: Request) -> str:
        return "Bearer"

    def authenticate(self, request: Request) -> tuple[Principal, str] | None:
        headers = request.headers
        admin = headers.get("x-admin-key") or headers.get("x-admin-token", "")
        internal = headers.get("x-internal-secret", "")
        bearer = headers.get("authorization", "")
        uid = headers.get("x-user-id", "").strip()
        email = headers.get("x-user-email", "").strip()
        if bearer.startswith("Bearer "):
            token = bearer[7:].strip()
            if matches(token, settings.ADMIN_API_KEY):
                admin = token
            elif admin or internal:
                raise AuthenticationFailed("Thông tin xác thực mâu thuẫn.")
            else:
                return None
        if not admin and not internal:
            return None
        if admin and not matches(admin, settings.ADMIN_API_KEY):
            raise AuthenticationFailed("Khóa quản trị không hợp lệ.")
        if internal and not any(
            matches(internal, key)
            for key in (settings.INTERNAL_API_SECRET, settings.ADMIN_API_KEY)
        ):
            raise AuthenticationFailed("Yêu cầu xác thực nội bộ hợp lệ.")
        if not (uid or email):
            if admin:
                return Principal(None, "", "admin"), "admin"
            raise AuthenticationFailed("Vui lòng đăng nhập để thực hiện thao tác này.")
        actor = lookup(uid, email)
        if admin and not actor.is_admin and not uid:
            raise AuthenticationFailed("Thông tin xác thực mâu thuẫn.")
        if not uid and not actor.is_admin:
            raise AuthenticationFailed("Thiếu mã người dùng.")
        return actor, "internal" if uid else "email"
