from datetime import UTC, datetime
from math import sqrt
from pathlib import Path
from time import perf_counter
from typing import Any

import yaml

from ..rag.embeddings import EmbeddingProvider, EmbeddingProviderUnavailable, get_embedding_provider
from .reports import build_run_id

DEFAULT_TOP_K = 3
DEFAULT_OUTPUT_DIR = Path("evaluation/embedding_benchmarks")


def _load_yaml_list(path: str, key: str | None = None) -> list[dict[str, Any]]:
    loaded = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if key:
        values = loaded.get(key, [])
    else:
        values = loaded
    return [item for item in values if isinstance(item, dict)]


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right, strict=False))
    left_norm = sqrt(sum(value * value for value in left)) or 1.0
    right_norm = sqrt(sum(value * value for value in right)) or 1.0
    return dot / (left_norm * right_norm)


def _provider_specs(include_optional_sentence_transformers: bool) -> list[dict[str, Any]]:
    specs = [
        {"id": "deterministic-hash", "dimensions": 64},
        {"id": "semantic-hash", "dimensions": 64},
    ]
    if include_optional_sentence_transformers:
        specs.append(
            {
                "id": "sentence-transformers",
                "dimensions": 384,
                "model_name": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            }
        )
    return specs


def _build_provider(spec: dict[str, Any]) -> EmbeddingProvider:
    return get_embedding_provider(
        str(spec["id"]),
        dimensions=int(spec["dimensions"]),
        model_name=spec.get("model_name"),
        allow_fallback=False,
    )


def _rank_sources(provider: EmbeddingProvider, question: str, sources: list[dict[str, Any]]) -> list[dict]:
    query_vector = provider.embed(question)
    ranked = []
    for source in sources:
        source_vector = provider.embed(str(source["text"]))
        ranked.append(
            {
                "source_id": source["source_id"],
                "document_title": source.get("document_title"),
                "score": round(_cosine_similarity(query_vector, source_vector), 6),
            }
        )
    return sorted(ranked, key=lambda item: item["score"], reverse=True)


def _score_case(expected_source_ids: set[str], ranked_source_ids: list[str], top_k: int) -> dict:
    top_source_ids = ranked_source_ids[:top_k]
    hits = [source_id for source_id in top_source_ids if source_id in expected_source_ids]
    first_rank = next(
        (
            index
            for index, source_id in enumerate(ranked_source_ids, start=1)
            if source_id in expected_source_ids
        ),
        None,
    )
    return {
        "recall_at_k": round(len(expected_source_ids & set(top_source_ids)) / len(expected_source_ids), 3)
        if expected_source_ids
        else 0.0,
        "precision_at_k": round(len(hits) / top_k, 3) if top_k else 0.0,
        "mrr": round(1 / first_rank, 3) if first_rank else 0.0,
        "first_relevant_rank": first_rank,
        "top_source_ids": top_source_ids,
    }


def _run_provider_benchmark(
    provider: EmbeddingProvider,
    goldens: list[dict[str, Any]],
    sources: list[dict[str, Any]],
    top_k: int,
) -> dict:
    started = perf_counter()
    cases = []
    for golden in goldens:
        expected_source_ids = set(golden.get("expected_source_ids", []))
        ranked = _rank_sources(provider, str(golden["question"]), sources)
        ranked_source_ids = [item["source_id"] for item in ranked]
        scores = _score_case(expected_source_ids, ranked_source_ids, top_k)
        cases.append(
            {
                "id": golden.get("id"),
                "question": golden.get("question"),
                "expected_source_ids": sorted(expected_source_ids),
                "scores": scores,
                "top_matches": ranked[:top_k],
            }
        )

    elapsed_ms = round((perf_counter() - started) * 1000, 3)
    avg_recall = sum(case["scores"]["recall_at_k"] for case in cases) / len(cases)
    avg_precision = sum(case["scores"]["precision_at_k"] for case in cases) / len(cases)
    avg_mrr = sum(case["scores"]["mrr"] for case in cases) / len(cases)
    return {
        "status": "completed",
        "provider_id": provider.name,
        "provider_version": provider.version,
        "dimensions": provider.dimensions,
        "top_k": top_k,
        "latency_ms": elapsed_ms,
        "avg_latency_ms_per_case": round(elapsed_ms / len(cases), 3),
        "scores": {
            "recall_at_k": round(avg_recall, 3),
            "precision_at_k": round(avg_precision, 3),
            "mrr": round(avg_mrr, 3),
        },
        "cases": cases,
    }


def run_embedding_benchmark(
    *,
    golden_path: str = "data/golden_sets/rag_goldens.yaml",
    source_manifest_path: str = "data/evaluation_sources/arabic_demo_policy_sources.yaml",
    include_optional_sentence_transformers: bool = False,
    top_k: int = DEFAULT_TOP_K,
    write_report: bool = False,
) -> dict:
    run_id = f"embedding_benchmark_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    goldens = _load_yaml_list(golden_path)
    sources = _load_yaml_list(source_manifest_path, key="sources")
    providers = []
    for spec in _provider_specs(include_optional_sentence_transformers):
        provider_started = perf_counter()
        try:
            provider = _build_provider(spec)
        except EmbeddingProviderUnavailable as exc:
            providers.append(
                {
                    "status": "skipped",
                    "provider_id": spec["id"],
                    "reason": "provider_unavailable",
                    "detail": str(exc),
                    "latency_ms": round((perf_counter() - provider_started) * 1000, 3),
                }
            )
            continue
        providers.append(_run_provider_benchmark(provider, goldens, sources, top_k))

    result = {
        "run_id": run_id or build_run_id(),
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": {
            "golden_path": golden_path,
            "source_manifest_path": source_manifest_path,
            "goldens_loaded": len(goldens),
            "sources_loaded": len(sources),
            "top_k": top_k,
        },
        "claim_boundary": (
            "Local embedding benchmark over synthetic demo sources only. "
            "Do not describe this as production retrieval quality validation."
        ),
        "providers": providers,
    }
    if write_report:
        result["reports"] = write_embedding_benchmark_report(result)
    return result


def write_embedding_benchmark_report(result: dict, output_dir: Path | None = None) -> dict:
    report_dir = output_dir or DEFAULT_OUTPUT_DIR
    report_dir.mkdir(parents=True, exist_ok=True)
    run_id = str(result["run_id"])
    json_path = report_dir / f"{run_id}.json"
    markdown_path = report_dir / f"{run_id}.md"
    import json

    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_render_markdown(result), encoding="utf-8")
    return {"json_report_path": str(json_path), "markdown_report_path": str(markdown_path)}


def _render_markdown(result: dict) -> str:
    lines = [
        "# Embedding Benchmark Report",
        "",
        result["claim_boundary"],
        "",
        f"- Run ID: `{result['run_id']}`",
        f"- Generated At: `{result['generated_at']}`",
        f"- Goldens Loaded: `{result['dataset']['goldens_loaded']}`",
        f"- Sources Loaded: `{result['dataset']['sources_loaded']}`",
        f"- Top K: `{result['dataset']['top_k']}`",
        "",
        "## Provider Summary",
        "",
        "| Provider | Status | Recall@K | Precision@K | MRR | Avg Latency/Case ms |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for provider in result["providers"]:
        scores = provider.get("scores", {})
        lines.append(
            "| {provider} | {status} | {recall} | {precision} | {mrr} | {latency} |".format(
                provider=provider.get("provider_id"),
                status=provider.get("status"),
                recall=scores.get("recall_at_k", ""),
                precision=scores.get("precision_at_k", ""),
                mrr=scores.get("mrr", ""),
                latency=provider.get("avg_latency_ms_per_case", ""),
            )
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Skipped providers are optional and not installed in the current environment.",
        ]
    )
    return "\n".join(lines) + "\n"
