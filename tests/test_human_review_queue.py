import json

from fastapi.testclient import TestClient

from llmops_rag.api import chat as chat_api
from llmops_rag.main import app
from llmops_rag.schemas import ChatRequest, ChatResponse, RetrievalChunk
from llmops_rag.security import human_review
from llmops_rag.settings import get_settings


def _configure_review_queue(monkeypatch, tmp_path):
    monkeypatch.setenv("LLMOPS_AUTH_MODE", "demo-api-key")
    monkeypatch.setenv("LLMOPS_AUDIT_STORE_MODE", "hash-chain-jsonl")
    monkeypatch.setenv("LLMOPS_AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    monkeypatch.setenv("LLMOPS_HUMAN_REVIEW_QUEUE_PATH", str(tmp_path / "human_review.json"))
    get_settings.cache_clear()


def _stale_hr_context(query: str, max_chunks: int) -> list[RetrievalChunk]:
    return [
        RetrievalChunk(
            chunk_id="stale-hr-001",
            text="سياسة قديمة عن الإجازات السنوية.",
            score=0.9,
            source_id="hr-policy-old",
            title="Old HR Policy",
            metadata={
                "page": 7,
                "section": "leave",
                "source_version": "v1",
                "published_at": "2022-01-01",
                "index_version": "idx-old",
            },
        )
    ]


def test_human_review_queue_captures_and_updates_escalated_rag_request(
    monkeypatch,
    tmp_path,
):
    _configure_review_queue(monkeypatch, tmp_path)
    monkeypatch.setattr(chat_api, "retrieve_context", _stale_hr_context)

    client = TestClient(app)
    rag_response = client.post(
        "/v1/rag/query",
        json={
            "question_ar": "ما سياسة الموارد البشرية بخصوص الإجازة؟",
            "user_id": "employee-123",
        },
    )

    assert rag_response.status_code == 200
    rag_body = rag_response.json()
    review_id = rag_body["safety"]["human_review_id"]
    assert rag_body["safety"]["requires_human_review"] is True

    queue_path = tmp_path / "human_review.json"
    queue_items = json.loads(queue_path.read_text(encoding="utf-8"))
    assert queue_items[0]["review_id"] == review_id
    assert queue_items[0]["status"] == "pending"
    assert queue_items[0]["user_id_hash"] != "employee-123"

    denied = client.get("/v1/human-review")
    assert denied.status_code == 403

    headers = {"X-Admin-API-Key": "replace-with-demo-admin-key"}
    listed = client.get("/v1/human-review?status=pending", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[0]["review_id"] == review_id

    updated = client.patch(
        f"/v1/human-review/{review_id}",
        headers=headers,
        json={"status": "resolved", "reviewer_note": "Reviewed in test."},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "resolved"
    assert updated.json()["reviewer_id"] == "demo-admin"

    get_settings.cache_clear()


def test_admin_ui_contains_human_review_queue_controls():
    client = TestClient(app)
    response = client.get("/ui/")

    assert response.status_code == 200
    assert "طلبات المراجعة" in response.text
    assert "adminApiKey" in response.text


def test_human_review_store_status_uses_json_fallback_when_postgres_unavailable(monkeypatch, tmp_path):
    monkeypatch.setenv("LLMOPS_HUMAN_REVIEW_STORE_MODE", "auto")
    monkeypatch.setenv("LLMOPS_POSTGRES_DSN", "postgresql://invalid:invalid@127.0.0.1:1/invalid")
    monkeypatch.setenv("LLMOPS_HUMAN_REVIEW_QUEUE_PATH", str(tmp_path / "human_review.json"))
    get_settings.cache_clear()

    status = human_review.get_human_review_store_status()

    assert status["status"] == "ok"
    assert status["backend"] == "json-fallback"
    get_settings.cache_clear()


def test_human_review_create_dispatches_to_postgres_when_available(monkeypatch, tmp_path):
    monkeypatch.setenv("LLMOPS_HUMAN_REVIEW_STORE_MODE", "postgres")
    monkeypatch.setenv("LLMOPS_AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    get_settings.cache_clear()
    inserted = []

    monkeypatch.setattr(human_review, "_postgres_available", lambda: True)
    monkeypatch.setattr(human_review, "_insert_postgres_review", lambda item: inserted.append(item))

    response = ChatResponse(
        answer="review required",
        citations=[],
        retrieval_trace={"source_freshness_status": "stale"},
        safety={"policy_decision": "human_review", "policy_reason_code": "regulated_domain_stale_sources"},
    )
    item = human_review.create_human_review_request(
        request=ChatRequest(message="ما سياسة الموارد البشرية؟", user_id="employee-123"),
        response=response,
        sanitized_message="ما سياسة الموارد البشرية؟",
    )

    assert inserted == [item]
    assert not (tmp_path / "human_review.json").exists()
    get_settings.cache_clear()
