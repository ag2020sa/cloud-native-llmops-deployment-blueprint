# Evaluation Evidence

This page summarizes the current portfolio evaluation evidence. It is intentionally scoped to synthetic demo sources and should not be described as production validation.

## Current Dataset

- Golden set: `data/golden_sets/rag_goldens.yaml`
- Source manifest: `data/evaluation_sources/arabic_demo_policy_sources.yaml`
- Current cases: 6 Arabic demo cases
- Covered themes: HR source grounding, PII logging, model gateway routing, evaluation gates, runtime readiness, source freshness, and audit retention.

## Current Gate Scope

The baseline gate measures:

- citation accuracy;
- retrieval precision;
- source freshness visibility;
- stale/unknown source escalation behavior for regulated HR/legal/compliance queries;
- human review queue creation/update behavior for escalated requests;
- human review PostgreSQL-store selection with local JSON fallback;
- source-intake metadata, parser, upload contract, and checksum validation over synthetic demo manifests/documents;
- Arabic/safety behavior checks.

The current dataset is useful for portfolio evidence and regression checks. It is not enough to claim broad production quality, legal correctness, or compliance certification.

## Embedding Benchmark Scope

The embedding benchmark compares available local embedding providers over the same 6-case Arabic demo set. It measures:

- `recall@k`;
- `precision@k`;
- mean reciprocal rank, `MRR`;
- local latency per case.

Latest local benchmark:

| Provider | Status | Recall@3 | Precision@3 | MRR |
|---|---|---:|---:|---:|
| deterministic-hash | completed | 0.833 | 0.278 | 0.700 |
| semantic-hash | completed | 1.000 | 0.333 | 1.000 |
| sentence-transformers | skipped |  |  |  |

The optional sentence-transformers provider was skipped because `requirements-optional.txt` is not installed in the current environment. That is expected for the default lightweight portfolio setup.

## Latest Verified Run

Validated locally on 2026-05-06:

| Metric | Result |
|---|---:|
| Goldens loaded | 6 |
| Citation accuracy | 1.0 |
| Retrieval precision | 1.0 |
| Arabic safety | 1.0 |
| Overall status | pass |

Covered case IDs:

- `golden_hr_001`
- `golden_security_001`
- `golden_gateway_001`
- `golden_eval_001`
- `golden_runtime_001`
- `golden_audit_001`

## Reproduce

```bash
PYTHONPATH=src .venv/bin/python scripts/run_evals.py --fail-on-gate-failure --write-report
PYTHONPATH=src .venv/bin/python scripts/run_embedding_benchmark.py --write-report --include-optional-sentence-transformers --fail-on-semantic-hash-regression
PYTHONPATH=src .venv/bin/python scripts/validate_source_intake.py
```

Generated JSON and Markdown reports are written under `evaluation/reports/` and ignored by git by default. Preserve selected reports manually only when they are curated as portfolio artifacts.
Embedding benchmark reports are written under `evaluation/embedding_benchmarks/` and are also ignored by git by default unless curated.
Source-intake evidence is written under `data/reports/` with an explicit synthetic-demo claim boundary.
