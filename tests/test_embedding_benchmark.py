from llmops_rag.evals.embedding_benchmark import run_embedding_benchmark


def test_embedding_benchmark_runs_default_providers():
    result = run_embedding_benchmark()

    assert result["dataset"]["goldens_loaded"] == 6
    assert result["dataset"]["sources_loaded"] == 6
    completed = [provider for provider in result["providers"] if provider["status"] == "completed"]
    assert [provider["provider_id"] for provider in completed] == [
        "deterministic-hash-embedding",
        "semantic-hash-embedding",
    ]
    assert all(provider["scores"]["recall_at_k"] >= 0 for provider in completed)


def test_embedding_benchmark_marks_missing_optional_provider_as_skipped(monkeypatch):
    from llmops_rag.evals import embedding_benchmark
    from llmops_rag.rag.embeddings import EmbeddingProviderUnavailable

    original_build_provider = embedding_benchmark._build_provider

    def fake_build_provider(spec):
        if spec["id"] == "sentence-transformers":
            raise EmbeddingProviderUnavailable("optional provider unavailable in test")
        return original_build_provider(spec)

    monkeypatch.setattr(embedding_benchmark, "_build_provider", fake_build_provider)
    result = run_embedding_benchmark(include_optional_sentence_transformers=True)

    optional_provider = result["providers"][-1]
    assert optional_provider["provider_id"] == "sentence-transformers"
    assert optional_provider["status"] == "skipped"


def test_embedding_benchmark_writes_reports(tmp_path, monkeypatch):
    from llmops_rag.evals import embedding_benchmark

    monkeypatch.setattr(embedding_benchmark, "DEFAULT_OUTPUT_DIR", tmp_path)
    result = run_embedding_benchmark(write_report=True)

    assert result["reports"]["json_report_path"].endswith(".json")
    assert result["reports"]["markdown_report_path"].endswith(".md")
