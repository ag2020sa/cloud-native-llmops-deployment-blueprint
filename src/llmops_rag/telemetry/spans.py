import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

from .context import get_correlation_id, get_request_id
from .metrics import observe_histogram

logger = logging.getLogger(__name__)


@contextmanager
def trace_span(name: str, attributes: dict[str, str] | None = None) -> Iterator[None]:
    started = time.perf_counter()
    status = "ok"
    try:
        yield
    except Exception:
        status = "error"
        raise
    finally:
        duration_seconds = time.perf_counter() - started
        labels = {"span": name, "status": status}
        observe_histogram("trace_span_duration_seconds", duration_seconds, labels)
        logger.info(
            "trace_span_completed",
            extra={
                "request_id": get_request_id(),
                "correlation_id": get_correlation_id(),
                "span": name,
                "span_status": status,
                "latency_ms": round(duration_seconds * 1000, 2),
                **(attributes or {}),
            },
        )
