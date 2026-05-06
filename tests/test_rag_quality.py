from llmops_rag.rag.quality import score_retrieval_quality
from llmops_rag.rag.retrieval import retrieve_context


def test_retrieval_quality_returns_chunks_for_available_backend():
    chunks = retrieve_context("سياسة الموارد البشرية")
    quality = score_retrieval_quality(chunks)
    assert quality["status"] in {"pass", "warn"}
    assert quality["chunk_count"] > 0
    assert quality["source_freshness_checked"] is True
    assert quality["source_freshness"]["overall_status"] in {"demo", "fresh", "mixed", "unknown", "stale"}
