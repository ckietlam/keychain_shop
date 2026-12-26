"""Public diagnostics and product images."""

from django.conf import settings
from django.http import FileResponse, Http404, HttpRequest, JsonResponse
from django.utils.timezone import now
from django.views.decorators.http import require_safe

from .middleware import LIMITS
from .storage import PUBLIC, TYPES, LocalStorage


@require_safe
def product_image(request: HttpRequest, filename: str) -> FileResponse:
    """Serve only generated public product keys, never private customer uploads."""
    key = f"public/products/{filename}"
    match = PUBLIC.fullmatch(key)
    if not match or settings.STORAGE_PROVIDER != "local":
        raise Http404
    path = LocalStorage().location(key)
    try:
        source = path.open("rb")
    except (FileNotFoundError, IsADirectoryError) as exc:
        raise Http404 from exc
    response = FileResponse(source, content_type=TYPES[match[1]])
    response["X-Content-Type-Options"] = "nosniff"
    return response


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
