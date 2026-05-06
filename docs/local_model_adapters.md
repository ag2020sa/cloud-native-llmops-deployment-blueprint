# Local Model Adapters

This document describes the current local model and embedding adapter boundary.

## Default Portfolio Mode

The default embedding provider is `semantic-hash`. It is deterministic, lightweight, and suitable for local smoke tests and portfolio demos. It is not a deep semantic embedding model and should not be described as production-grade retrieval quality.

## Optional Sentence Transformers Embeddings

An optional local embedding adapter is available through `sentence-transformers`.

Install optional dependencies:

```bash
pip install -r requirements-optional.txt
```

Enable the adapter:

```bash
LLMOPS_EMBEDDING_PROVIDER=sentence-transformers
LLMOPS_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
LLMOPS_EMBEDDING_DIMENSIONS=384
```

Behavior:

- If the dependency is installed, Qdrant indexing/search uses the configured sentence-transformers model.
- If the dependency is missing in local/demo mode, the provider factory can fall back to `semantic-hash`.
- Production use should pin model version, capture model checksum or artifact digest, and validate retrieval quality on approved datasets.

Benchmark local retrieval behavior:

```bash
PYTHONPATH=src .venv/bin/python scripts/run_embedding_benchmark.py --write-report --include-optional-sentence-transformers
```

The benchmark records completed local providers and marks optional providers as `skipped` when dependencies are unavailable. This keeps the default environment lightweight while still making the stronger adapter path measurable.

Evidence:

- `src/llmops_rag/rag/embeddings.py`
- `src/llmops_rag/evals/embedding_benchmark.py`
- `scripts/run_embedding_benchmark.py`
- `configs/model_registry.yaml`
- `tests/test_rag_indexing.py`
