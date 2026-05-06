from collections import defaultdict
from threading import Lock

_lock = Lock()
_counters: dict[tuple[str, tuple[tuple[str, str], ...]], float] = defaultdict(float)
_histograms: dict[tuple[str, tuple[tuple[str, str], ...]], list[float]] = defaultdict(list)


def _labels_key(labels: dict[str, str] | None = None) -> tuple[tuple[str, str], ...]:
    return tuple(sorted((labels or {}).items()))


def _format_labels(labels: tuple[tuple[str, str], ...]) -> str:
    if not labels:
        return ""
    formatted = ",".join(f'{key}="{value}"' for key, value in labels)
    return f"{{{formatted}}}"


def increment_counter(name: str, labels: dict[str, str] | None = None, amount: float = 1.0) -> None:
    with _lock:
        _counters[(name, _labels_key(labels))] += amount


def observe_histogram(name: str, value: float, labels: dict[str, str] | None = None) -> None:
    with _lock:
        _histograms[(name, _labels_key(labels))].append(value)


def record_http_request(method: str, path: str, status_code: int, duration_seconds: float) -> None:
    labels = {"method": method, "path": path, "status": str(status_code)}
    increment_counter("http_requests_total", labels)
    observe_histogram("http_request_duration_seconds", duration_seconds, labels)


def record_rag_query(retrieved_count: int, citation_count: int, policy_decision: str) -> None:
    increment_counter("rag_queries_total", {"policy_decision": policy_decision})
    observe_histogram("rag_retrieved_chunks", float(retrieved_count))
    observe_histogram("rag_citation_count", float(citation_count))


def record_model_request(provider: str, model: str, latency_ms: float, tokens: int | None = None) -> dict:
    labels = {"provider": provider, "model": model}
    increment_counter("llm_requests_total", labels)
    observe_histogram("llm_request_duration_seconds", latency_ms / 1000, labels)
    if tokens is not None:
        increment_counter("llm_tokens_output_total", labels, float(tokens))
    return {"provider": provider, "model": model, "latency_ms": latency_ms, "tokens": tokens}


def render_prometheus_metrics() -> str:
    lines = [
        "# HELP http_requests_total Total HTTP requests by method, path, and status.",
        "# TYPE http_requests_total counter",
        "# HELP http_request_duration_seconds Observed HTTP request duration samples.",
        "# TYPE http_request_duration_seconds summary",
        "# HELP rag_queries_total Total RAG queries by policy decision.",
        "# TYPE rag_queries_total counter",
        "# HELP llm_requests_total Total LLM gateway requests by provider and model.",
        "# TYPE llm_requests_total counter",
        "# HELP trace_span_duration_seconds Observed internal trace span duration samples.",
        "# TYPE trace_span_duration_seconds summary",
    ]
    with _lock:
        for (name, labels), value in sorted(_counters.items()):
            lines.append(f"{name}{_format_labels(labels)} {value:g}")
        for (name, labels), values in sorted(_histograms.items()):
            metric_labels = _format_labels(labels)
            count = len(values)
            total = sum(values)
            lines.append(f"{name}_count{metric_labels} {count:g}")
            lines.append(f"{name}_sum{metric_labels} {total:g}")
    return "\n".join(lines) + "\n"


def reset_metrics() -> None:
    with _lock:
        _counters.clear()
        _histograms.clear()
