from pathlib import Path

from llmops_rag.security.audit import validate_audit_retention_config
from llmops_rag.settings import get_settings


def test_production_auth_upgrade_doc_tracks_claim_boundary():
    doc = Path("security/production_auth_oidc_rbac.md").read_text(encoding="utf-8")
    assert "not a claim that production SSO is implemented" in doc
    assert "Required Token Validations" in doc
    assert "Acceptance Criteria Before Production Claim" in doc
    assert "LLMOPS_OIDC_ISSUER" in doc


def test_production_audit_doc_tracks_claim_boundary():
    doc = Path("security/production_audit_store_retention.md").read_text(encoding="utf-8")
    assert "not a claim that immutable production audit storage is implemented" in doc
    assert "Retention Policy" in doc
    assert "Acceptance Criteria Before Production Claim" in doc
    assert "LLMOPS_AUDIT_RETENTION_DAYS" in doc


def test_audit_retention_config_detects_invalid_retention(monkeypatch):
    monkeypatch.setenv("LLMOPS_AUDIT_RETENTION_DAYS", "7")
    monkeypatch.setenv("LLMOPS_AUDIT_MIN_RETENTION_DAYS", "30")
    get_settings.cache_clear()
    result = validate_audit_retention_config()
    assert result["status"] == "misconfigured"
    assert "audit_retention_days_below_minimum" in result["findings"]
    get_settings.cache_clear()


def test_audit_retention_config_detects_required_production_store(monkeypatch):
    monkeypatch.setenv("LLMOPS_AUDIT_REQUIRE_PRODUCTION_STORE", "true")
    monkeypatch.setenv("LLMOPS_AUDIT_STORE_MODE", "local-jsonl")
    get_settings.cache_clear()
    result = validate_audit_retention_config()
    assert result["status"] == "misconfigured"
    assert "production_audit_store_required" in result["findings"]
    get_settings.cache_clear()
