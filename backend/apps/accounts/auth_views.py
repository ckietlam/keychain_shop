"""Standalone sign-up, sign-in and current user API."""

import secrets
from functools import lru_cache

from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsInternalUser, OptionalAuth

from .models import User
from .passwords import hash_password, verify_password
from .serializers import AccountInput, EmailInput, PublicUser
from .services import save_account
from .tokens import issue


@lru_cache(maxsize=1)
def dummy_digest() -> str:
    """Perform comparable bcrypt work for unknown accounts."""
    return hash_password(secrets.token_urlsafe(32))


class Credentials(EmailInput):
    password = serializers.CharField(trim_whitespace=False)


class Register(APIView):
    permission_classes = [OptionalAuth]

    def post(self, request: Request) -> Response:
        body = AccountInput(data=request.data)
        body.is_valid(raise_exception=True)
        user = save_account(body.validated_data)
        return Response(PublicUser(user).data, status=201)


class Login(APIView):
    permission_classes = [OptionalAuth]

    def post(self, request: Request) -> Response:
        body = Credentials(data=request.data)
        body.is_valid(raise_exception=True)
        user = User.objects.filter(email=body.validated_data["email"]).first()
        digest = user.password if user else None
        if (
            not verify_password(
                body.validated_data["password"], digest or dummy_digest()
            )
            or not digest
        ):
            raise AuthenticationFailed("Email hoặc mật khẩu không đúng.")
        return Response(
            {
                "access": issue(user.id),
                "tokenType": "Bearer",
                "expiresIn": 900,
                "user": PublicUser(user).data,
            }
        )


class Me(APIView):
    permission_classes = [IsInternalUser]

    def get(self, request: Request) -> Response:
        return Response(PublicUser(get_object_or_404(User, id=request.user.id)).data)
