"""Permissions shared by Django REST views."""

from rest_framework.permissions import BasePermission
from rest_framework.request import Request


class IsAdminKey(BasePermission):
    """Require a verified administrator."""

    message = "Yêu cầu quyền quản trị viên (Admin) để thực hiện thao tác này."

    def has_permission(self, request: Request, view: object) -> bool:
        return bool(request.user and request.user.is_admin)


class IsInternalUser(BasePermission):
    """Require an account resolved by ID."""

    message = "Yêu cầu xác thực nội bộ hợp lệ."

    def has_permission(self, request: Request, view: object) -> bool:
        return bool(
            request.user and request.user.id and request.auth in ("internal", "jwt")
        )


class OptionalAuth(BasePermission):
    """Permit anonymous requests after rejecting invalid credentials."""

    def has_permission(self, request: Request, view: object) -> bool:
        return True
