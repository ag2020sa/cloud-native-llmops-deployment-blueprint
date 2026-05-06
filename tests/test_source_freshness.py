from datetime import UTC, datetime

from llmops_rag.rag.freshness import evaluate_chunk_freshness, summarize_source_freshness
from llmops_rag.schemas import RetrievalChunk


def _chunk(metadata: dict) -> RetrievalChunk:
    return RetrievalChunk(
        chunk_id="chunk-001",
        text="demo",
        score=0.9,
        source_id="source-001",
        title="Demo Source",
        metadata=metadata,
    )


def test_source_freshness_marks_recent_sources_fresh():
    result = evaluate_chunk_freshness(
        _chunk({"retrieved_at": "2026-05-01"}),
        now=datetime(2026, 5, 6, tzinfo=UTC),
    )

    assert result["status"] == "fresh"
    assert result["age_days"] == 5


def test_source_freshness_marks_old_sources_stale():
    result = evaluate_chunk_freshness(
        _chunk({"published_at": "2023-01-01"}),
        now=datetime(2026, 5, 6, tzinfo=UTC),
    )

    assert result["status"] == "stale"
    assert result["reason"] == "age_threshold"


def test_source_freshness_preserves_demo_boundary():
    summary = summarize_source_freshness(
        [_chunk({"source_freshness": "demo", "retrieved_at": "2026-05-06"})],
        now=datetime(2026, 5, 6, tzinfo=UTC),
    )

    assert summary["overall_status"] == "demo"
    assert summary["status_counts"] == {"demo": 1}
