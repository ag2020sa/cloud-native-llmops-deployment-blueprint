import json

import pytest

from llmops_rag.security.audit import append_audit_event, find_audit_event, verify_audit_log
from llmops_rag.settings import get_settings


def _configure_hash_chain(monkeypatch, tmp_path):
    monkeypatch.setenv("LLMOPS_AUDIT_STORE_MODE", "hash-chain-jsonl")
    monkeypatch.setenv("LLMOPS_AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    get_settings.cache_clear()


def test_hash_chain_audit_log_appends_and_verifies(monkeypatch, tmp_path):
    _configure_hash_chain(monkeypatch, tmp_path)
    append_audit_event({"audit_event_id": "audit_001", "tenant_id": "demo", "policy_decision": "allow"})
    append_audit_event({"audit_event_id": "audit_002", "tenant_id": "demo", "policy_decision": "allow"})

    verification = verify_audit_log()

    assert verification["status"] == "ok"
    assert verification["record_count"] == 2
    assert find_audit_event("audit_002")["tenant_id"] == "demo"
    get_settings.cache_clear()


def test_hash_chain_audit_log_detects_tampering(monkeypatch, tmp_path):
    _configure_hash_chain(monkeypatch, tmp_path)
    settings = get_settings()
    append_audit_event({"audit_event_id": "audit_001", "tenant_id": "demo", "policy_decision": "allow"})

    path = tmp_path / "audit.jsonl"
    entry = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    entry["event"]["policy_decision"] = "deny"
    path.write_text(json.dumps(entry, ensure_ascii=False) + "\n", encoding="utf-8")

    verification = verify_audit_log()

    assert settings.audit_store_mode == "hash-chain-jsonl"
    assert verification["status"] == "tampered"
    assert verification["findings"][0]["reason"] == "event_hash_mismatch"
    get_settings.cache_clear()


def test_hash_chain_refuses_to_append_after_tampering(monkeypatch, tmp_path):
    _configure_hash_chain(monkeypatch, tmp_path)
    path = tmp_path / "audit.jsonl"
    append_audit_event({"audit_event_id": "audit_001", "tenant_id": "demo", "policy_decision": "allow"})
    path.write_text(path.read_text(encoding="utf-8").replace("audit_001", "audit_BAD"), encoding="utf-8")

    with pytest.raises(RuntimeError, match="tampered audit log"):
        append_audit_event({"audit_event_id": "audit_002", "tenant_id": "demo", "policy_decision": "allow"})

    get_settings.cache_clear()
