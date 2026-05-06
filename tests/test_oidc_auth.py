import json
from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from llmops_rag.main import app
from llmops_rag.security.audit import unwrap_audit_entry
from llmops_rag.settings import get_settings


def _set_oidc_env(monkeypatch, tmp_path=None):
    monkeypatch.setenv("LLMOPS_AUTH_MODE", "oidc")
    monkeypatch.setenv("LLMOPS_OIDC_ISSUER", "https://issuer.example.test")
    monkeypatch.setenv("LLMOPS_OIDC_AUDIENCE", "llmops-api")
    monkeypatch.setenv("LLMOPS_OIDC_ALLOWED_ALGORITHMS", "HS256")
    monkeypatch.setenv("LLMOPS_OIDC_DEMO_HS256_SECRET", "test-only-secret-with-at-least-32-bytes")
    if tmp_path:
        monkeypatch.setenv("LLMOPS_AUDIT_STORE_MODE", "hash-chain-jsonl")
        monkeypatch.setenv("LLMOPS_AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    get_settings.cache_clear()


def _token(roles: list[str], jti: str = "token-123") -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "iss": "https://issuer.example.test",
            "aud": "llmops-api",
            "sub": "user-123",
            "tid": "tenant-001",
            "roles": roles,
            "jti": jti,
            "iat": now,
            "exp": now + timedelta(minutes=10),
        },
        "test-only-secret-with-at-least-32-bytes",
        algorithm="HS256",
    )


def _audit_events(tmp_path):
    path = tmp_path / "audit.jsonl"
    return [unwrap_audit_entry(json.loads(line)) for line in path.read_text().splitlines()]


def test_oidc_session_returns_principal(monkeypatch):
    _set_oidc_env(monkeypatch)
    client = TestClient(app)
    response = client.get("/v1/auth/session", headers={"Authorization": f"Bearer {_token(['admin'])}"})

    assert response.status_code == 200
    body = response.json()
    assert body["auth_mode"] == "oidc"
    assert body["user_id"] == "user-123"
    assert body["tenant_id"] == "tenant-001"
    assert body["is_admin"] is True


def test_oidc_admin_route_rejects_non_admin(monkeypatch):
    _set_oidc_env(monkeypatch)
    client = TestClient(app)
    response = client.get("/v1/admin/index/status", headers={"Authorization": f"Bearer {_token(['viewer'])}"})

    assert response.status_code == 403


def test_oidc_admin_route_accepts_admin(monkeypatch):
    _set_oidc_env(monkeypatch)
    client = TestClient(app)
    response = client.get("/v1/admin/index/status", headers={"Authorization": f"Bearer {_token(['admin'])}"})

    assert response.status_code == 200
    assert response.json()["requested_by"] == "user-123"


def test_demo_api_key_mode_still_works(monkeypatch):
    monkeypatch.setenv("LLMOPS_AUTH_MODE", "demo-api-key")
    get_settings.cache_clear()
    client = TestClient(app)
    response = client.get(
        "/v1/admin/index/status",
        headers={"X-Admin-API-Key": "replace-with-demo-admin-key"},
    )

    assert response.status_code == 200
    assert response.json()["requested_by"] == "demo-admin"


def test_oidc_admin_denial_writes_sanitized_auth_decision(monkeypatch, tmp_path):
    _set_oidc_env(monkeypatch, tmp_path)
    token = _token(["viewer"], jti="sensitive-jti")
    client = TestClient(app)
    response = client.get("/v1/admin/index/status", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403
    event = _audit_events(tmp_path)[-1]
    assert event["event_type"] == "auth_decision"
    assert event["decision"] == "deny"
    assert event["reason_code"] == "required_role_missing"
    assert event["route"] == "/v1/admin/index/status"
    assert event["required_role"] == "admin"
    assert event["granted_roles"] == ["viewer"]
    assert event["user_id_hash"]
    assert event["token_jti_hash"]
    serialized = json.dumps(event)
    assert token not in serialized
    assert "sensitive-jti" not in serialized
    get_settings.cache_clear()


def test_demo_admin_allow_writes_sanitized_auth_decision(monkeypatch, tmp_path):
    monkeypatch.setenv("LLMOPS_AUTH_MODE", "demo-api-key")
    monkeypatch.setenv("LLMOPS_AUDIT_STORE_MODE", "hash-chain-jsonl")
    monkeypatch.setenv("LLMOPS_AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    get_settings.cache_clear()
    client = TestClient(app)
    response = client.get(
        "/v1/admin/index/status",
        headers={"X-Admin-API-Key": "replace-with-demo-admin-key"},
    )

    assert response.status_code == 200
    event = _audit_events(tmp_path)[-1]
    assert event["event_type"] == "auth_decision"
    assert event["decision"] == "allow"
    assert event["reason_code"] == "required_role_present"
    assert event["user_id_hash"]
    assert "user_id" not in event
    assert "replace-with-demo-admin-key" not in json.dumps(event)
    get_settings.cache_clear()
