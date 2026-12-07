"""Account writes and single-use reset links."""

import base64
import hmac
import json
import time

from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from .models import User
from .passwords import hash_password, verify_password


class DuplicateEmail(APIException):
    status_code = 409
    default_detail = "Email đã tồn tại."


def save_account(data: dict, admin: bool = False, user: User | None = None) -> User:
    """Limit privilege and credential changes independently."""
    values = data.copy()
    current = values.pop("currentPassword", "")
    if not admin:
        if user and "role" in values:
            raise PermissionDenied("Chỉ quản trị viên được thay đổi vai trò.")
        values.pop("role", None)
        if user and (
            "password" in values or values.get("email", user.email) != user.email
        ):
            if not verify_password(current, user.password):
                raise PermissionDenied("Cần xác minh mật khẩu hiện tại.")
    if "password" in values:
        values["password"] = hash_password(values["password"])
    try:
        with transaction.atomic():
            if user is None:
                return User.objects.create(**values)
            for field, value in values.items():
                setattr(user, field, value)
            user.save(update_fields=list(values))
            return user
    except IntegrityError as exc:
        if exc.args[0] != 1062:
            raise
        raise DuplicateEmail() from exc


def encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def signature(payload: str, user: User) -> str:
    """Bind the signature to the password, as in Express."""
    secret = settings.NEXTAUTH_SECRET or settings.ADMIN_API_KEY
    if len(secret) < 16:
        raise APIException("Chưa cấu hình khóa đặt lại mật khẩu.")
    key = f"{secret}:{user.password or 'OAUTH'}".encode()
    return encode(hmac.digest(key, payload.encode(), "sha256"))


def send_reset(email: str) -> None:
    """Send the reset token exclusively to the account mailbox."""
    user = User.objects.filter(email=email).first()
    if user is None:
        return
    payload = encode(
        json.dumps(
            {"uid": user.id, "exp": int(time.time() * 1000) + 900000},
            separators=(",", ":"),
        ).encode()
    )
    token = payload + "." + signature(payload, user)
    link = settings.FRONTEND_URL.rstrip("/") + "/reset-password?token=" + token
    send_mail(
        "Đặt lại mật khẩu Craft3D",
        f"Liên kết có hiệu lực 15 phút: {link}",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=True,
    )


@transaction.atomic
def reset_password(token: str, raw: str) -> None:
    """Lock the user row so concurrent replays cannot both succeed."""
    error = ValidationError("Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn")
    try:
        payload, sig = token.split(".")
        data = json.loads(base64.urlsafe_b64decode(payload + "==="))
        uid = data["uid"]
        if (
            not isinstance(uid, str)
            or not isinstance(data["exp"], int)
            or data["exp"] <= time.time() * 1000
        ):
            raise error
    except (ValueError, TypeError, KeyError, UnicodeError) as exc:
        raise error from exc
    user = User.objects.select_for_update().filter(id=uid).first()
    if (
        not user
        or user.id != uid
        or not hmac.compare_digest(sig.encode(), signature(payload, user).encode())
    ):
        raise error
    user.password = hash_password(raw)
    user.save(update_fields=["password"])
