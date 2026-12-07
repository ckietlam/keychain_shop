"""Shared HTTP policy, including requests rejected before routing."""

import logging
import secrets
import time
from collections.abc import Callable
from ipaddress import ip_address

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse, JsonResponse

log = logging.getLogger("craft3d.http")
LIMITS = {
    "general": (300, 900, "requests from this IP"),
    "users": (300, 900, "user management requests"),
    "auth": (300, 900, "authentication attempts"),
    "register": (20, 3600, "registration attempts"),
    "upload": (300, 900, "file uploads"),
    "orders": (300, 900, "order operations"),
    "search": (300, 60, "search requests"),
    "lookup": (30, 900, ""),
}


def scopes(path: str, method: str) -> list[str]:
    """Apply all matching Express prefixes including nested limiters."""
    result = ["general"]
    path = path.rstrip("/")
    if path.startswith("/api/"):
        group = path.split("/")[2]
        if group in ("users", "search", "orders"):
            result.append(group)
        if group == "order-product":
            result.append("orders")
        if group in ("images", "main-image", "bulk-upload") or (
            path == "/api/customer-images" and method == "POST"
        ):
            result.append("upload")
        if path == "/api/orders/lookup":
            result.insert(1, "lookup")
        if path.startswith("/api/users/email/") or path in (
            "/api/auth/login",
            "/api/users/forgot-password",
            "/api/users/reset-password",
            "/api/admin/users/forgot-password",
            "/api/admin/users/reset-password",
        ):
            result.append("auth")
        if path == "/api/auth/register":
            result.append("register")
    return result


def client_ip(request: HttpRequest) -> str:
    """Only accept a forwarded address from a configured trusted proxy."""
    addr = request.META.get("REMOTE_ADDR", "")
    if addr in settings.TRUSTED_PROXIES:
        addr = request.headers.get("X-Forwarded-For", addr).split(",")[-1].strip()
    try:
        return str(ip_address(addr))
    except ValueError:
        return "unknown"


def limited(scope: str, seconds: int, description: str) -> JsonResponse:
    """Preserve legacy throttle errors."""
    detail = f"Too many {description}, please try again later."
    if scope == "lookup":
        detail = (
            "Quá nhiều lần tra cứu đơn hàng từ IP này, vui lòng thử lại sau 15 phút."
        )
    return JsonResponse(
        {
            "error": detail,
            "retryAfter": {60: "1 minute", 900: "15 minutes", 3600: "1 hour"}[seconds],
        },
        status=429,
    )


def http_policy(get_response: Callable) -> Callable:
    """Set request identity and log route patterns without credentials or PII."""

    def handle(request: HttpRequest) -> HttpResponse:
        request.request_id = secrets.token_urlsafe(6)
        ip = client_ip(request)
        auth_key = None
        for scope in scopes(request.path, request.method):
            maximum, seconds, description = LIMITS[scope]
            now = int(time.time())
            window = now // seconds
            key = f"limit:{scope}:{ip}:{window}"
            cache.add(key, 0, seconds + 1)
            count = cache.incr(key)
            if count > maximum:
                response = limited(scope, seconds, description)
                response["Retry-After"] = str(seconds - now % seconds)
                break
            if scope == "auth":
                auth_key = key
        else:
            response = get_response(request)
            if auth_key and response.status_code < 400:
                try:
                    cache.decr(auth_key)
                except ValueError:
                    pass
        response["X-Request-ID"] = request.request_id
        response["X-Frame-Options"] = "DENY"
        response["X-XSS-Protection"] = "1; mode=block"
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response["RateLimit-Limit"] = str(maximum)
        response["RateLimit-Remaining"] = str(max(0, maximum - count))
        response["RateLimit-Reset"] = str(seconds - now % seconds)
        if response.status_code == 404 and "application/json" not in response.get(
            "Content-Type", ""
        ):
            response.content = JsonResponse(
                {"error": "Route not found", "requestId": request.request_id}
            ).content
            response["Content-Type"] = "application/json"
        log.log(
            logging.WARNING if response.status_code >= 400 else logging.INFO,
            "%s %s %s %d",
            request.request_id,
            request.method,
            getattr(request.resolver_match, "route", "unmatched"),
            response.status_code,
        )
        return response

    return handle
