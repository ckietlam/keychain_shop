"""Owner-scoped inbox. Never exposes email outbox rows."""

from math import ceil

from django.db import transaction
from django.db.models import Case, Q, QuerySet, When
from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.catalog.queries import number
from apps.core.permissions import IsAdminKey
from apps.orders.queries import fields, select

from .models import Message

PRIORITIES = ("LOW", "NORMAL", "HIGH", "URGENT")


class AlertInput(serializers.Serializer):
    userId = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source="user"
    )
    title = serializers.CharField(max_length=191)
    message = serializers.CharField()
    type = serializers.ChoiceField(
        choices=("ORDER_UPDATE", "PAYMENT_STATUS", "PROMOTION", "SYSTEM_ALERT")
    )
    priority = serializers.ChoiceField(choices=PRIORITIES, default="NORMAL")
    metadata = serializers.JSONField(required=False, allow_null=True)


def present(row: Message) -> dict:
    return select(
        fields(row),
        "id userId title message type priority isRead metadata createdAt updatedAt",
    )


def scoped(request: Request, uid: str | None = None) -> QuerySet:
    rows = Message.objects.filter(channel="notification")
    if not request.user.is_admin:
        if not request.user.id or (uid and uid != request.user.id):
            raise PermissionDenied()
        rows = rows.filter(user_id=request.user.id)
    return rows.filter(user_id=uid) if uid else rows


class Create(APIView):
    permission_classes = [IsAdminKey]

    def post(self, request: Request) -> Response:
        body = AlertInput(data=request.data)
        body.is_valid(raise_exception=True)
        return Response(
            present(
                Message.objects.create(channel="notification", **body.validated_data)
            ),
            status=201,
        )


class Unread(APIView):
    def get(self, request: Request, userId: str) -> Response:
        return Response(
            {"unreadCount": scoped(request, userId).filter(is_read=False).count()}
        )


class Inbox(APIView):
    def get(self, request: Request, userId: str) -> Response:
        args = request.query_params
        rows = scoped(request, userId)
        unread = rows.filter(is_read=False).count()
        if args.get("type"):
            rows = rows.filter(type=args["type"])
        if "isRead" in args:
            rows = rows.filter(is_read=args["isRead"] == "true")
        if args.get("search"):
            rows = rows.filter(
                Q(title__icontains=args["search"])
                | Q(message__icontains=args["search"])
            )
        page, limit = number(args.get("page"), 1), number(args.get("limit"), 10)
        direction = "" if args.get("sortOrder") == "asc" else "-"
        field = {
            "priority": "rank",
            "createdAt": "created_at",
            "updatedAt": "updated_at",
            "title": "title",
            "isRead": "is_read",
            "type": "type",
        }.get(args.get("sortBy"), "created_at")
        if field == "rank":
            rows = rows.annotate(
                rank=Case(
                    *(When(priority=p, then=i) for i, p in enumerate(PRIORITIES)),
                    default=0,
                )
            )
        total = rows.count()
        rows = rows.order_by(direction + field, "-created_at")[
            (page - 1) * limit : page * limit
        ]
        return Response(
            {
                "notifications": [present(row) for row in rows],
                "total": total,
                "page": page,
                "totalPages": ceil(total / limit),
                "unreadCount": unread,
            }
        )


class Item(APIView):
    def put(self, request: Request, userId: str) -> Response:
        read = request.data.get("isRead")
        if not isinstance(read, bool):
            raise ValidationError("isRead must be a boolean value")
        row = get_object_or_404(scoped(request), pk=userId)
        row.is_read = read
        row.save(update_fields=["is_read", "updated_at"])
        return Response(present(row))

    def delete(self, request: Request, userId: str) -> Response:
        get_object_or_404(
            scoped(request, request.data.get("userId")), pk=userId
        ).delete()
        return Response({"message": "Notification deleted successfully"})


class InboxOrItem(Inbox, Item):
    """GET uses a user ID, while PUT and DELETE use a notification ID."""


@transaction.atomic
def modify(request: Request, delete: bool) -> Response:
    uid = request.data.get("userId")
    ids = serializers.ListField(
        child=serializers.CharField(), allow_empty=False
    ).run_validation(request.data.get("notificationIds"))
    if not uid:
        raise ValidationError("userId is required")
    rows = scoped(request, uid).filter(id__in=ids)
    if set(rows.select_for_update().values_list("id", flat=True)) != set(ids):
        raise PermissionDenied()
    if delete:
        count = rows.delete()[0]
        return Response(
            {"message": f"{count} notifications deleted", "deletedCount": count}
        )
    count = rows.update(is_read=True, updated_at=now())
    return Response(
        {"message": f"{count} notifications marked as read", "updatedCount": count}
    )


class Mark(APIView):
    def post(self, request: Request) -> Response:
        return modify(request, False)


class Bulk(APIView):
    def delete(self, request: Request) -> Response:
        return modify(request, True)
