import logging
import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import Request, Response

from .context import correlation_id_var, request_id_var
from .metrics import record_http_request

logger = logging.getLogger(__name__)


async def observability_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = request.headers.get("X-Request-ID") or f"req_{uuid4().hex}"
    correlation_id = request.headers.get("X-Correlation-ID") or request_id
    request_token = request_id_var.set(request_id)
    correlation_token = correlation_id_var.set(correlation_id)
    started = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration_seconds = time.perf_counter() - started
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        record_http_request(request.method, path, status_code, duration_seconds)
        logger.info(
            "http_request_completed",
            extra={
                "request_id": request_id,
                "correlation_id": correlation_id,
                "method": request.method,
                "path": path,
                "status_code": status_code,
                "latency_ms": round(duration_seconds * 1000, 2),
            },
        )
        if "response" in locals():
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Correlation-ID"] = correlation_id
        request_id_var.reset(request_token)
        correlation_id_var.reset(correlation_token)
