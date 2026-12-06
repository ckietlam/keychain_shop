"""Translate API failures to JSON without exposing internal errors."""

import logging

from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception(exc: Exception, context: dict) -> Response:
    """Keep explicit errors and wrap DRF validation details."""
    response = exception_handler(exc, context)
    if response is None:
        logging.getLogger("craft3d.http").error(
            "API failure %s %s", context["request"].request_id, type(exc).__name__
        )
        return Response({"error": "Internal server error"}, status=500)
    if not isinstance(response.data, dict) or "error" not in response.data:
        response.data = {
            "error": response.status_text,
            "details": response.data.get("detail", response.data)
            if isinstance(response.data, dict)
            else response.data,
        }
    return response


def server_error(request) -> JsonResponse:
    """Handle exceptions outside REST framework."""
    return JsonResponse({"error": "Internal server error"}, status=500)
