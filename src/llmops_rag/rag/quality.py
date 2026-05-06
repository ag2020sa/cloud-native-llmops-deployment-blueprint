from ..schemas import RetrievalChunk
from .freshness import summarize_source_freshness


def score_retrieval_quality(chunks: list[RetrievalChunk], min_score: float = 0.55) -> dict:
    if not chunks:
        return {
            "status": "fail",
            "reason": "no_chunks",
            "avg_score": 0.0,
            "citation_accuracy_expected": False,
            "source_freshness": summarize_source_freshness(chunks),
            "hallucination_risk": "high",
        }
    avg_score = sum(c.score for c in chunks) / len(chunks)
    status = "pass" if avg_score >= min_score else "warn"
    source_freshness = summarize_source_freshness(chunks)
    hallucination_risk = "low" if status == "pass" else "medium"
    if source_freshness["overall_status"] in {"stale", "unknown"}:
        hallucination_risk = "medium" if status == "pass" else "high"
    return {
        "status": status,
        "avg_score": round(avg_score, 3),
        "chunk_count": len(chunks),
        "min_score_threshold": min_score,
        "citation_accuracy_expected": True,
        "source_freshness_checked": source_freshness["checked"],
        "source_freshness": source_freshness,
        "index_versions": sorted({str(c.metadata.get("index_version", "unknown")) for c in chunks}),
        "hallucination_risk": hallucination_risk,
    }
