"""Legacy user routes and protected aliases."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminKey, OptionalAuth

from .models import User
from .serializers import AccountInput, EmailInput, PublicUser, ResetInput
from .services import reset_password, save_account, send_reset


class LegacyView(APIView):
    """Require admin on every admin alias."""

    permission_classes = [OptionalAuth]

    def get_permissions(self):
        if self.request.path.startswith("/api/admin/"):
            return [IsAdminKey()]
        return super().get_permissions()


class Users(LegacyView):
    def get_permissions(self):
        return (
            [IsAdminKey()]
            if self.request.method in ("GET", "HEAD")
            else super().get_permissions()
        )

    def get(self, request: Request) -> Response:
        return Response(PublicUser(User.objects.all(), many=True).data)

    def post(self, request: Request) -> Response:
        body = AccountInput(data=request.data)
        body.is_valid(raise_exception=True)
        user = save_account(
            body.validated_data, bool(request.user and request.user.is_admin)
        )
        return Response(PublicUser(user).data, status=201)


class UserDetail(LegacyView):
    def resolve(self, request: Request, fields: dict, lock: bool = False) -> User:
        """Scope the lookup before fetching private fields."""
        actor = request.user
        query = User.objects.select_for_update() if lock else User.objects.all()
        if not actor:
            self.permission_denied(request)
        if not actor.is_admin:
            if (
                not actor.id
                or fields.get("id", actor.id) != actor.id
                or fields.get("email", actor.email).lower() != actor.email.lower()
            ):
                raise PermissionDenied()
            query = query.filter(id=actor.id)
        return get_object_or_404(query, **fields)

    def get(self, request: Request, **fields: str) -> Response:
        return Response(PublicUser(self.resolve(request, fields)).data)

    @transaction.atomic
    def put(self, request: Request, id: str) -> Response:
        user = self.resolve(request, {"id": id}, True)
        body = AccountInput(data=request.data, partial=True)
        body.is_valid(raise_exception=True)
        return Response(
            PublicUser(
                save_account(body.validated_data, request.user.is_admin, user)
            ).data
        )

    def delete(self, request: Request, id: str) -> Response:
        if not IsAdminKey().has_permission(request, self):
            self.permission_denied(request)
        self.resolve(request, {"id": id}).delete()
        return Response(status=204)


class Lookup(UserDetail):
    http_method_names = ["get", "head", "options"]


class Forgot(LegacyView):
    def post(self, request: Request) -> Response:
        body = EmailInput(data=request.data)
        body.is_valid(raise_exception=True)
        send_reset(body.validated_data["email"])
        return Response(
            {
                "message": "Nếu email tồn tại trong hệ thống, hướng dẫn đặt lại mật khẩu đã được gửi đến hộp thư của bạn."
            }
        )


class Reset(LegacyView):
    def post(self, request: Request) -> Response:
        body = ResetInput(data=request.data)
        body.is_valid(raise_exception=True)
        reset_password(body.validated_data["token"], body.validated_data["newPassword"])
        return Response(
            {
                "message": "Đặt lại mật khẩu thành công. Bạn có thể đăng nhập bằng mật khẩu mới."
            }
        )
