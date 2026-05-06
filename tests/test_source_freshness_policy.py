from fastapi.testclient import TestClient

from llmops_rag.api import chat as chat_api
from llmops_rag.main import app
from llmops_rag.schemas import RetrievalChunk
from llmops_rag.security.policy import evaluate_source_freshness_policy


def test_source_freshness_policy_escalates_regulated_stale_sources():
    decision = evaluate_source_freshness_policy(
        message="ما سياسة الموارد البشرية بخصوص الإجازة؟",
        risk_level="medium",
        source_freshness_status="stale",
    )

    assert decision["decision"] == "human_review"
    assert decision["requires_human_review"] is True
    assert decision["reason_code"] == "regulated_domain_stale_sources"


def test_source_freshness_policy_allows_non_regulated_unknown_sources():
    decision = evaluate_source_freshness_policy(
        message="اشرح بنية النظام العامة",
        risk_level="medium",
        source_freshness_status="unknown",
    )

    assert decision["decision"] == "allow"
    assert decision["requires_human_review"] is False


def test_rag_query_escalates_stale_hr_sources(monkeypatch):
    def stale_context(query: str, max_chunks: int) -> list[RetrievalChunk]:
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

    monkeypatch.setattr(chat_api, "retrieve_context", stale_context)

    client = TestClient(app)
    response = client.post(
        "/v1/rag/query",
        json={"question_ar": "ما سياسة الموارد البشرية بخصوص الإجازة؟"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["retrieval_trace"]["source_freshness_status"] == "stale"
    assert body["safety"]["policy_decision"] == "human_review"
    assert body["safety"]["policy_reason_code"] == "regulated_domain_stale_sources"
    assert body["safety"]["requires_human_review"] is True
    assert "للمراجعة البشرية" in body["answer_ar"]
