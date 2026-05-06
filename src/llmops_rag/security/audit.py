import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from ..schemas import ChatRequest, ChatResponse
from ..settings import get_settings

PRODUCTION_AUDIT_STORE_MODES = {"object-lock", "append-only-db", "managed-audit-log", "siem-archive"}
LOCAL_TAMPER_EVIDENT_STORE_MODES = {"hash-chain-jsonl"}
GENESIS_HASH = "0" * 64


def validate_audit_retention_config() -> dict:
    settings = get_settings()
    findings: list[str] = []

    if settings.audit_retention_days < settings.audit_min_retention_days:
        findings.append("audit_retention_days_below_minimum")

    if (
        settings.audit_require_production_store
        and settings.audit_store_mode not in PRODUCTION_AUDIT_STORE_MODES
    ):
        findings.append("production_audit_store_required")

    if settings.audit_immutable_required and settings.audit_store_mode not in PRODUCTION_AUDIT_STORE_MODES:
        findings.append("immutable_audit_store_required")

    return {
        "status": "ok" if not findings else "misconfigured",
        "store_mode": settings.audit_store_mode,
        "tamper_evident": settings.audit_store_mode in LOCAL_TAMPER_EVIDENT_STORE_MODES
        or settings.audit_store_mode in PRODUCTION_AUDIT_STORE_MODES,
        "retention_days": settings.audit_retention_days,
        "min_retention_days": settings.audit_min_retention_days,
        "immutable_required": settings.audit_immutable_required,
        "production_store_required": settings.audit_require_production_store,
        "findings": findings,
    }


def build_audit_event(request: ChatRequest, response: ChatResponse) -> dict:
    return {
        "audit_event_id": response.audit_event_id,
        "timestamp": datetime.now(UTC).isoformat(),
        "tenant_id": request.tenant_id,
        "user_id": request.user_id,
        "risk_level": request.risk_level,
        "model_provider": response.model_provider,
        "model_name": response.model_name,
        "prompt_version": response.prompt_version,
        "citation_count": len(response.citations),
        "retrieval_trace": response.retrieval_trace,
        "retrieval_quality": response.retrieval_quality,
        "safety": response.safety,
    }


def hash_audit_identifier(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def build_auth_decision_event(
    *,
    decision: str,
    reason_code: str,
    route: str,
    method: str,
    auth_mode: str,
    required_role: str | None = None,
    granted_roles: list[str] | None = None,
    user_id: str | None = None,
    tenant_id: str | None = None,
    issuer: str | None = None,
    token_jti: str | None = None,
) -> dict:
    return {
        "audit_event_id": f"authz_{uuid4().hex[:12]}",
        "timestamp": datetime.now(UTC).isoformat(),
        "event_type": "auth_decision",
        "decision": decision,
        "reason_code": reason_code,
        "route": route,
        "method": method,
        "auth_mode": auth_mode,
        "required_role": required_role,
        "granted_roles": sorted(granted_roles or []),
        "user_id_hash": hash_audit_identifier(user_id),
        "tenant_id": tenant_id,
        "issuer": issuer,
        "token_jti_hash": hash_audit_identifier(token_jti),
    }


def append_auth_decision_event(**kwargs: Any) -> dict:
    event = build_auth_decision_event(**kwargs)
    append_audit_event(event)
    return event


def append_audit_event(event: dict) -> None:
    settings = get_settings()
    path = Path(settings.audit_log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if settings.audit_store_mode == "hash-chain-jsonl":
        entry = build_hash_chain_entry(event, path)
        with path.open("a", encoding="utf-8") as audit_log:
            audit_log.write(json.dumps(entry, ensure_ascii=False, default=str, sort_keys=True) + "\n")
        return

    with path.open("a", encoding="utf-8") as audit_log:
        audit_log.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")


def find_audit_event(audit_event_id: str) -> dict | None:
    settings = get_settings()
    path = Path(settings.audit_log_path)
    if not path.exists():
        return None

    with path.open("r", encoding="utf-8") as audit_log:
        for line in audit_log:
            if not line.strip():
                continue
            event = unwrap_audit_entry(json.loads(line))
            if event.get("audit_event_id") == audit_event_id:
                return event
    return None


def canonical_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def unwrap_audit_entry(entry: dict) -> dict:
    event = entry.get("event")
    return event if isinstance(event, dict) else entry


def calculate_event_hash(sequence: int, previous_hash: str, event: dict) -> str:
    payload = {
        "sequence": sequence,
        "previous_hash": previous_hash,
        "event": event,
    }
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _iter_audit_entries(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    with path.open("r", encoding="utf-8") as audit_log:
        for line_number, line in enumerate(audit_log, start=1):
            if not line.strip():
                continue
            entry = json.loads(line)
            entry["_line_number"] = line_number
            entries.append(entry)
    return entries


def build_hash_chain_entry(event: dict, path: Path) -> dict:
    verification = verify_audit_log(path)
    if verification["status"] == "tampered":
        raise RuntimeError("Refusing to append to a tampered audit log.")

    last_hash = verification["last_hash"]
    sequence = verification["record_count"] + 1
    event_hash = calculate_event_hash(sequence=sequence, previous_hash=last_hash, event=event)
    return {
        "audit_record_version": "hash-chain-v1",
        "sequence": sequence,
        "previous_hash": last_hash,
        "event_hash": event_hash,
        "event": event,
    }


def verify_audit_log(path: Path | None = None) -> dict:
    settings = get_settings()
    audit_path = path or Path(settings.audit_log_path)
    findings: list[dict] = []
    warnings: list[dict] = []
    previous_hash = GENESIS_HASH
    record_count = 0

    try:
        entries = _iter_audit_entries(audit_path)
    except json.JSONDecodeError as exc:
        return {
            "status": "tampered",
            "record_count": 0,
            "last_hash": previous_hash,
            "audit_log_path": str(audit_path),
            "findings": [{"reason": "invalid_json", "detail": str(exc)}],
            "warnings": warnings,
        }

    for expected_sequence, entry in enumerate(entries, start=1):
        line_number = entry.pop("_line_number")
        if entry.get("audit_record_version") != "hash-chain-v1":
            warnings.append({"line": line_number, "reason": "legacy_or_unwrapped_record"})
            legacy_payload = canonical_json(unwrap_audit_entry(entry)).encode("utf-8")
            previous_hash = hashlib.sha256(legacy_payload).hexdigest()
            record_count += 1
            continue

        event = entry.get("event")
        sequence = entry.get("sequence")
        if sequence != expected_sequence:
            findings.append(
                {
                    "line": line_number,
                    "reason": "sequence_mismatch",
                    "expected": expected_sequence,
                    "actual": sequence,
                }
            )

        if entry.get("previous_hash") != previous_hash:
            findings.append(
                {
                    "line": line_number,
                    "reason": "previous_hash_mismatch",
                    "expected": previous_hash,
                    "actual": entry.get("previous_hash"),
                }
            )

        expected_hash = calculate_event_hash(
            sequence=int(sequence or expected_sequence),
            previous_hash=str(entry.get("previous_hash") or ""),
            event=event if isinstance(event, dict) else {},
        )
        if entry.get("event_hash") != expected_hash:
            findings.append(
                {
                    "line": line_number,
                    "reason": "event_hash_mismatch",
                    "expected": expected_hash,
                    "actual": entry.get("event_hash"),
                }
            )

        previous_hash = str(entry.get("event_hash") or expected_hash)
        record_count += 1

    return {
        "status": "ok" if not findings else "tampered",
        "record_count": record_count,
        "last_hash": previous_hash,
        "audit_log_path": str(audit_path),
        "findings": findings,
        "warnings": warnings,
    }
