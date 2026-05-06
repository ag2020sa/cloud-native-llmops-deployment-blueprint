from fastapi.testclient import TestClient

from llmops_rag.main import app


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_redirects_to_admin_ui():
    client = TestClient(app)
    response = client.get("/", follow_redirects=False)
    assert response.status_code in {307, 308}
    assert response.headers["location"] == "/ui/"


def test_admin_ui_is_served():
    client = TestClient(app)
    response = client.get("/ui/")
    assert response.status_code == 200
    assert "LLMOps Console" in response.text
    assert "/architecture-assets/cloud_native_llmops_deployment_blueprint_v2.png" in response.text


def test_architecture_asset_is_served_for_ui():
    client = TestClient(app)
    response = client.get("/architecture-assets/cloud_native_llmops_deployment_blueprint_v2.png")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")


def test_ready_endpoint_reports_dependencies():
    client = TestClient(app)
    response = client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ready", "degraded"}
    assert "qdrant" in body["dependencies"]
    assert "redis" in body["dependencies"]
    assert "postgres" in body["dependencies"]
    assert "model_gateway" in body["dependencies"]
    assert "required_config" in body["dependencies"]
    assert "audit_store" in body["dependencies"]["required_config"]["detail"]


def test_version_endpoint():
    client = TestClient(app)
    response = client.get("/version")
    assert response.status_code == 200
    body = response.json()
    assert body["app_version"]
    assert body["git_commit"]


def test_v1_chat_endpoint():
    client = TestClient(app)
    response = client.post("/v1/chat", json={"message": "ما المطلوب عند سؤال موارد بشرية؟"})
    assert response.status_code == 200
    assert response.json()["audit_event_id"]


def test_v1_rag_query_endpoint():
    client = TestClient(app)
    response = client.post("/v1/rag/query", json={"message": "ما المطلوب عند سؤال موارد بشرية؟"})
    assert response.status_code == 200
    body = response.json()
    assert body["citations"]
    assert body["answer_ar"]
    assert body["retrieval_trace"]["retrieved_count"] > 0
    assert body["retrieval_trace"]["source_freshness_status"] in {
        "demo",
        "fresh",
        "mixed",
        "unknown",
        "stale",
    }
    assert body["retrieval_quality"]["source_freshness"]["checked"] is True
    assert body["model"]["provider"]
    assert body["disclaimer_ar"]
    citation = body["citations"][0]
    assert citation["document_title"]
    assert citation["chunk_id"]
    assert "source_version" in citation


def test_v1_rag_query_accepts_question_ar_contract_alias():
    client = TestClient(app)
    response = client.post("/v1/rag/query", json={"question_ar": "ما المطلوب عند سؤال موارد بشرية؟"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer_ar"]
    assert body["retrieval_trace"]["query_rewritten"] == "ما المطلوب عند سؤال موارد بشرية؟"


def test_v1_evals_run_endpoint():
    client = TestClient(app)
    response = client.post("/v1/evals/run")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"pass", "fail"}
    assert body["goldens_loaded"] >= 1
    assert "citation_accuracy" in body["gates"]


def test_v1_audit_event_endpoint():
    client = TestClient(app)
    chat_response = client.post("/v1/chat", json={"message": "اختبار سجل التدقيق"})
    audit_event_id = chat_response.json()["audit_event_id"]
    response = client.get(f"/v1/audit/events/{audit_event_id}")
    assert response.status_code == 200
    assert response.json()["audit_event_id"] == audit_event_id
    assert response.json()["citation_count"] > 0


def test_v1_audit_verify_endpoint():
    client = TestClient(app)
    client.post("/v1/chat", json={"message": "اختبار تحقق سلسلة التدقيق"})
    response = client.get("/v1/audit/events/verify")
    assert response.status_code == 200
    assert response.json()["status"] in {"ok", "tampered"}
    assert "record_count" in response.json()


def test_v1_admin_index_status_requires_admin_key():
    client = TestClient(app)
    response = client.get("/v1/admin/index/status")
    assert response.status_code == 403


def test_v1_admin_index_status_accepts_admin_key():
    client = TestClient(app)
    response = client.get(
        "/v1/admin/index/status",
        headers={"X-Admin-API-Key": "replace-with-demo-admin-key"},
    )
    assert response.status_code == 200
    assert response.json()["requested_by"] == "demo-admin"


def test_observability_headers_and_metrics_endpoint():
    client = TestClient(app)
    response = client.post(
        "/v1/chat",
        json={"message": "ما المطلوب عند سؤال موارد بشرية؟"},
        headers={"X-Correlation-ID": "corr-test-001"},
    )
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "corr-test-001"
    assert response.headers["X-Request-ID"]

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    body = metrics.text
    assert "http_requests_total" in body
    assert "rag_queries_total" in body
    assert "llm_requests_total" in body
    assert 'trace_span_duration_seconds_count{span="rag.retrieve",status="ok"}' in body
