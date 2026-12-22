"""Public diagnostic endpoints."""

from django.http import HttpRequest, JsonResponse
from django.utils.timezone import now
from django.views.decorators.http import require_safe

from .middleware import LIMITS


@require_safe
def health(request: HttpRequest) -> JsonResponse:
    """Return process liveness."""
    return JsonResponse(
        {
            "status": "OK",
            "timestamp": now()
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "rateLimiting": "enabled",
            "requestId": request.request_id,
        }
    )


@require_safe
def limits(request: HttpRequest) -> JsonResponse:
    """Expose the configured limits rather than stale legacy constants."""
    rates = {
        key: f"{amount} requests per {seconds // 60} min"
        for key, (amount, seconds, _) in LIMITS.items()
    }
    return JsonResponse({**rates, "requestId": request.request_id})
