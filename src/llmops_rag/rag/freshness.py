from datetime import UTC, datetime

from ..schemas import RetrievalChunk

FRESHNESS_FRESH_DAYS = 365
FRESHNESS_STALE_DAYS = 730
EXPLICIT_STATUSES = {"fresh", "stale", "unknown", "demo"}


def _parse_datetime(value: object) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=UTC)
        except ValueError:
            return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def evaluate_chunk_freshness(
    chunk: RetrievalChunk,
    *,
    now: datetime | None = None,
    fresh_days: int = FRESHNESS_FRESH_DAYS,
    stale_days: int = FRESHNESS_STALE_DAYS,
) -> dict:
    metadata = chunk.metadata or {}
    explicit = str(metadata.get("source_freshness", "")).lower()
    if explicit in EXPLICIT_STATUSES:
        return {
            "chunk_id": chunk.chunk_id,
            "source_id": chunk.source_id,
            "status": explicit,
            "reason": "explicit_metadata",
            "checked_at": (now or datetime.now(UTC)).isoformat(),
            "reference_date": metadata.get("retrieved_at") or metadata.get("published_at"),
        }

    reference_date = _parse_datetime(metadata.get("retrieved_at")) or _parse_datetime(
        metadata.get("published_at")
    )
    checked_at = now or datetime.now(UTC)
    if not reference_date:
        return {
            "chunk_id": chunk.chunk_id,
            "source_id": chunk.source_id,
            "status": "unknown",
            "reason": "missing_reference_date",
            "checked_at": checked_at.isoformat(),
            "reference_date": None,
        }

    age_days = (checked_at - reference_date).days
    if age_days <= fresh_days:
        status = "fresh"
    elif age_days >= stale_days:
        status = "stale"
    else:
        status = "unknown"
    return {
        "chunk_id": chunk.chunk_id,
        "source_id": chunk.source_id,
        "status": status,
        "reason": "age_threshold",
        "checked_at": checked_at.isoformat(),
        "reference_date": reference_date.date().isoformat(),
        "age_days": age_days,
        "fresh_days": fresh_days,
        "stale_days": stale_days,
    }


def summarize_source_freshness(chunks: list[RetrievalChunk], *, now: datetime | None = None) -> dict:
    if not chunks:
        return {
            "overall_status": "unknown",
            "checked": False,
            "reason": "no_chunks",
            "chunks": [],
            "status_counts": {},
        }
    chunk_results = [evaluate_chunk_freshness(chunk, now=now) for chunk in chunks]
    statuses = [result["status"] for result in chunk_results]
    status_counts = {status: statuses.count(status) for status in sorted(set(statuses))}
    if "stale" in status_counts:
        overall_status = "stale"
    elif set(statuses) == {"fresh"}:
        overall_status = "fresh"
    elif set(statuses) == {"demo"}:
        overall_status = "demo"
    elif set(statuses) == {"unknown"}:
        overall_status = "unknown"
    else:
        overall_status = "mixed"
    return {
        "overall_status": overall_status,
        "checked": True,
        "chunks": chunk_results,
        "status_counts": status_counts,
    }
