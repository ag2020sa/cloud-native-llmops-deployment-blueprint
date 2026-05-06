from fastapi import APIRouter

from ..security.audit import find_audit_event, verify_audit_log

router = APIRouter()


@router.get("/verify")
def verify_audit_events() -> dict:
    return verify_audit_log()


@router.get("/{audit_event_id}")
def get_audit_event(audit_event_id: str) -> dict:
    event = find_audit_event(audit_event_id)
    if event:
        return event
    return {"audit_event_id": audit_event_id, "status": "not_found"}
