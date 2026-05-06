import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from ..schemas import ChatRequest, ChatResponse, HumanReviewItem
from ..settings import get_settings
from .audit import append_audit_event, hash_audit_identifier

VALID_TABLE_NAME_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")


def _queue_path() -> Path:
    return Path(get_settings().human_review_queue_path)


def _table_name() -> str:
    table = get_settings().human_review_table_name
    if not table or any(char not in VALID_TABLE_NAME_CHARS for char in table):
        raise ValueError("Human review table name must contain only letters, numbers, and underscores.")
    return table


def _read_queue(path: Path | None = None) -> list[dict]:
    queue_path = path or _queue_path()
    if not queue_path.exists():
        return []
    return json.loads(queue_path.read_text(encoding="utf-8") or "[]")


def _write_queue(items: list[dict], path: Path | None = None) -> None:
    queue_path = path or _queue_path()
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(json.dumps(items, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _postgres_enabled() -> bool:
    return get_settings().human_review_store_mode in {"auto", "postgres"}


def _postgres_required() -> bool:
    return get_settings().human_review_store_mode == "postgres"


def _connect_postgres() -> Any:
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:
        raise RuntimeError("psycopg is not installed.") from exc
    return psycopg.connect(get_settings().postgres_dsn, row_factory=dict_row, connect_timeout=1)


def _sql() -> Any:
    try:
        from psycopg import sql
    except ImportError as exc:
        raise RuntimeError("psycopg is not installed.") from exc
    return sql


def _ensure_postgres_schema(connection: Any) -> None:
    table = _table_name()
    sql = _sql()
    with connection.cursor() as cursor:
        cursor.execute(
            sql.SQL(
                """
            CREATE TABLE IF NOT EXISTS {} (
                review_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                audit_event_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                user_id_hash TEXT,
                risk_level TEXT NOT NULL,
                reason_code TEXT NOT NULL,
                policy_decision TEXT NOT NULL,
                source_freshness_status TEXT NOT NULL,
                query_preview TEXT NOT NULL,
                citation_count INTEGER NOT NULL,
                source_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
                reviewer_id TEXT,
                reviewer_note TEXT
            )
            """
            ).format(sql.Identifier(table))
        )
        cursor.execute(
            sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (status)").format(
                sql.Identifier(f"{table}_status_idx"),
                sql.Identifier(table),
            )
        )
        cursor.execute(
            sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (created_at)").format(
                sql.Identifier(f"{table}_created_at_idx"),
                sql.Identifier(table),
            )
        )
    connection.commit()


def _postgres_available() -> bool:
    if not _postgres_enabled():
        return False
    try:
        with _connect_postgres() as connection:
            _ensure_postgres_schema(connection)
        return True
    except Exception:
        if _postgres_required():
            raise
        return False


def get_human_review_store_status() -> dict:
    settings = get_settings()
    if settings.human_review_store_mode == "json":
        return {"status": "ok", "backend": "json", "detail": str(_queue_path())}
    try:
        if _postgres_available():
            return {"status": "ok", "backend": "postgres", "detail": settings.human_review_table_name}
    except Exception as exc:
        return {"status": "unavailable", "backend": "postgres", "detail": exc.__class__.__name__}
    if settings.human_review_store_mode == "auto":
        return {"status": "ok", "backend": "json-fallback", "detail": str(_queue_path())}
    return {
        "status": "unavailable",
        "backend": settings.human_review_store_mode,
        "detail": "unsupported_mode",
    }


def _insert_postgres_review(item: HumanReviewItem) -> None:
    table = _table_name()
    sql = _sql()
    with _connect_postgres() as connection:
        _ensure_postgres_schema(connection)
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL(
                    """
                INSERT INTO {} (
                    review_id, status, created_at, updated_at, audit_event_id, tenant_id,
                    user_id_hash, risk_level, reason_code, policy_decision, source_freshness_status,
                    query_preview, citation_count, source_ids, reviewer_id, reviewer_note
                )
                VALUES (
                    %(review_id)s, %(status)s, %(created_at)s, %(updated_at)s, %(audit_event_id)s,
                    %(tenant_id)s, %(user_id_hash)s, %(risk_level)s, %(reason_code)s,
                    %(policy_decision)s, %(source_freshness_status)s, %(query_preview)s,
                    %(citation_count)s, %(source_ids)s::jsonb, %(reviewer_id)s, %(reviewer_note)s
                )
                """
                ).format(sql.Identifier(table)),
                {
                    **item.model_dump(mode="python"),
                    "source_ids": json.dumps(item.source_ids, ensure_ascii=False),
                },
            )
        connection.commit()


def _row_to_item(row: dict) -> HumanReviewItem:
    data = dict(row)
    if isinstance(data.get("source_ids"), str):
        data["source_ids"] = json.loads(data["source_ids"])
    return HumanReviewItem.model_validate(data)


def _list_postgres_reviews(status: str | None = None) -> list[HumanReviewItem]:
    table = _table_name()
    sql = _sql()
    with _connect_postgres() as connection:
        _ensure_postgres_schema(connection)
        with connection.cursor() as cursor:
            if status:
                cursor.execute(
                    sql.SQL("SELECT * FROM {} WHERE status = %s ORDER BY created_at DESC").format(
                        sql.Identifier(table)
                    ),
                    (status,),
                )
            else:
                cursor.execute(
                    sql.SQL("SELECT * FROM {} ORDER BY created_at DESC").format(sql.Identifier(table))
                )
            return [_row_to_item(row) for row in cursor.fetchall()]


def _get_postgres_review(review_id: str) -> HumanReviewItem | None:
    table = _table_name()
    sql = _sql()
    with _connect_postgres() as connection:
        _ensure_postgres_schema(connection)
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL("SELECT * FROM {} WHERE review_id = %s").format(sql.Identifier(table)),
                (review_id,),
            )
            row = cursor.fetchone()
            return _row_to_item(row) if row else None


def _update_postgres_review(
    *,
    review_id: str,
    status: Literal["approved", "rejected", "resolved"],
    reviewer_id: str,
    reviewer_note: str | None,
    updated_at: datetime,
) -> HumanReviewItem | None:
    table = _table_name()
    sql = _sql()
    with _connect_postgres() as connection:
        _ensure_postgres_schema(connection)
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL(
                    """
                UPDATE {}
                SET status = %s, updated_at = %s, reviewer_id = %s, reviewer_note = %s
                WHERE review_id = %s
                RETURNING *
                """
                ).format(sql.Identifier(table)),
                (status, updated_at, reviewer_id, reviewer_note, review_id),
            )
            row = cursor.fetchone()
        connection.commit()
    return _row_to_item(row) if row else None


def _query_preview(message: str, max_length: int = 240) -> str:
    compact = " ".join(message.split())
    if len(compact) <= max_length:
        return compact
    return f"{compact[: max_length - 3]}..."


def create_human_review_request(
    *,
    request: ChatRequest,
    response: ChatResponse,
    sanitized_message: str,
) -> HumanReviewItem:
    now = datetime.now(UTC)
    safety = response.safety or {}
    retrieval_trace = response.retrieval_trace or {}
    item = HumanReviewItem(
        review_id=f"hrv_{uuid4().hex[:12]}",
        status="pending",
        created_at=now,
        updated_at=now,
        audit_event_id=response.audit_event_id,
        tenant_id=request.tenant_id,
        user_id_hash=hash_audit_identifier(request.user_id),
        risk_level=request.risk_level,
        reason_code=str(safety.get("policy_reason_code") or "human_review_required"),
        policy_decision=str(safety.get("policy_decision") or "human_review"),
        source_freshness_status=str(retrieval_trace.get("source_freshness_status") or "unknown"),
        query_preview=_query_preview(sanitized_message),
        citation_count=len(response.citations),
        source_ids=sorted({citation.source_id for citation in response.citations}),
    )
    if _postgres_available():
        _insert_postgres_review(item)
    else:
        items = _read_queue()
        items.append(item.model_dump(mode="json"))
        _write_queue(items)
    append_audit_event(
        {
            "audit_event_id": f"{item.review_id}_created",
            "event_type": "human_review_created",
            "timestamp": now.isoformat(),
            "review_id": item.review_id,
            "source_audit_event_id": response.audit_event_id,
            "tenant_id": item.tenant_id,
            "reason_code": item.reason_code,
            "source_freshness_status": item.source_freshness_status,
            "status": item.status,
        }
    )
    return item


def list_human_review_requests(status: str | None = None) -> list[HumanReviewItem]:
    if _postgres_available():
        return _list_postgres_reviews(status)
    items = [HumanReviewItem.model_validate(item) for item in _read_queue()]
    if status:
        items = [item for item in items if item.status == status]
    return sorted(items, key=lambda item: item.created_at, reverse=True)


def get_human_review_request(review_id: str) -> HumanReviewItem | None:
    if _postgres_available():
        return _get_postgres_review(review_id)
    for item in list_human_review_requests():
        if item.review_id == review_id:
            return item
    return None


def update_human_review_request(
    *,
    review_id: str,
    status: Literal["approved", "rejected", "resolved"],
    reviewer_id: str,
    reviewer_note: str | None = None,
) -> HumanReviewItem | None:
    now = datetime.now(UTC)
    if _postgres_available():
        updated_item = _update_postgres_review(
            review_id=review_id,
            status=status,
            reviewer_id=reviewer_id,
            reviewer_note=reviewer_note,
            updated_at=now,
        )
        if not updated_item:
            return None
        append_audit_event(
            {
                "audit_event_id": f"{review_id}_{status}_{uuid4().hex[:8]}",
                "event_type": "human_review_updated",
                "timestamp": now.isoformat(),
                "review_id": review_id,
                "source_audit_event_id": updated_item.audit_event_id,
                "tenant_id": updated_item.tenant_id,
                "status": status,
                "reviewer_id_hash": hash_audit_identifier(reviewer_id),
            }
        )
        return updated_item

    items = _read_queue()
    updated_item: HumanReviewItem | None = None
    for index, raw_item in enumerate(items):
        item = HumanReviewItem.model_validate(raw_item)
        if item.review_id != review_id:
            continue
        item.status = status
        item.updated_at = now
        item.reviewer_id = reviewer_id
        item.reviewer_note = reviewer_note
        items[index] = item.model_dump(mode="json")
        updated_item = item
        break

    if not updated_item:
        return None

    _write_queue(items)
    append_audit_event(
        {
            "audit_event_id": f"{review_id}_{status}_{uuid4().hex[:8]}",
            "event_type": "human_review_updated",
            "timestamp": now.isoformat(),
            "review_id": review_id,
            "source_audit_event_id": updated_item.audit_event_id,
            "tenant_id": updated_item.tenant_id,
            "status": status,
            "reviewer_id_hash": hash_audit_identifier(reviewer_id),
        }
    )
    return updated_item
