import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "generate_portfolio_evidence_pack.py"
SPEC = importlib.util.spec_from_file_location("generate_portfolio_evidence_pack", SCRIPT_PATH)
assert SPEC and SPEC.loader
evidence_pack = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence_pack)


def test_portfolio_evidence_pack_markdown_renders_claim_boundary():
    markdown = evidence_pack._render_markdown(
        {
            "claim_boundary": "Local evidence only.",
            "generated_at": "2026-05-06T00:00:00Z",
            "base_url": "http://127.0.0.1:18081",
            "runtime_proof_status": "runtime_queried",
            "source_intake_evidence": {
                "status": "ok",
                "sources_loaded": 6,
                "parser_evidence": {"parser_name": "builtin-utf8-text"},
            },
            "cluster_context": "kind-llmops-blueprint",
            "http_checks": {
                "health": {"status": "ok", "code": 200},
                "ready": {"status": "ok", "code": 200},
                "auth_session": {"status": "ok", "code": 200},
                "audit_verify": {"status": "ok", "code": 200},
                "human_review": {"status": "ok", "code": 200, "body": []},
                "ui": {"status": "ok", "code": 200, "bytes": 100},
                "rag_query": {"status": "ok", "citation_count": 3, "source_freshness_status": "demo"},
            },
            "ui_screenshot": {"status": "captured", "path": "portfolio/evidence_pack/admin_ui_k8s.png"},
            "k8s_pods": "api 1/1 Running",
            "k8s_services": "api ClusterIP",
            "api_readiness": '{"status": "ready"}',
            "recommended_portfolio_claim": "Built a secure Arabic RAG/LLMOps blueprint.",
        }
    )

    assert "Local evidence only." in markdown
    assert "runtime_queried" in markdown
    assert "Source Intake Evidence: `ok` sources `6`" in markdown
    assert "Source Parser: `builtin-utf8-text`" in markdown
    assert "api 1/1 Running" in markdown
    assert "freshness `demo`" in markdown
