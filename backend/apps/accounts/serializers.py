"""Explicitly allowlisted account fields."""

from rest_framework import serializers

from .models import User


class PublicUser(serializers.ModelSerializer):
    """Never expose credentials."""

    class Meta:
        model = User
        fields = ("id", "email", "role", "name", "lastname", "phone", "address")


class EmailInput(serializers.Serializer):
    email = serializers.EmailField(max_length=191)

    def validate_email(self, value: str) -> str:
        return value.strip().lower()


class AccountInput(EmailInput):
    password = serializers.CharField(min_length=8, trim_whitespace=False)
    currentPassword = serializers.CharField(required=False, trim_whitespace=False)
    role = serializers.ChoiceField(choices=["user", "admin"], required=False)
    name = serializers.CharField(required=False, max_length=191, allow_blank=True)
    lastname = serializers.CharField(required=False, max_length=191, allow_blank=True)
    phone = serializers.CharField(required=False, max_length=191, allow_blank=True)
    address = serializers.CharField(required=False, max_length=191, allow_blank=True)


class ResetInput(serializers.Serializer):
    token = serializers.CharField(max_length=1024)
    newPassword = serializers.RegexField(
        r"^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).{8,}$",
        trim_whitespace=False,
    )
