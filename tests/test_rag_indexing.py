import sys
from types import SimpleNamespace

from llmops_rag.rag.embeddings import embed_text, expand_semantic_tokens, get_embedding_provider
from llmops_rag.rag.indexer import index_document


def test_deterministic_embedding_shape_and_repeatability():
    first = embed_text("سياسة الموارد البشرية", dimensions=16)
    second = embed_text("سياسة الموارد البشرية", dimensions=16)
    assert len(first) == 16
    assert first == second
    assert any(value != 0 for value in first)


def test_semantic_hash_embedding_provider_is_repeatable():
    provider = get_embedding_provider("semantic-hash", dimensions=16)
    first = provider.embed("سياسة الموارد البشرية")
    second = provider.embed("سياسة الموارد البشرية")
    assert provider.name == "semantic-hash-embedding"
    assert len(first) == 16
    assert first == second


def test_semantic_token_expansion_adds_domain_terms():
    tokens = expand_semantic_tokens("بيانات شخصية للموظف")
    assert "pii" in tokens
    assert "خصوصية" in tokens
    assert "موارد" in tokens


def test_sentence_transformers_provider_falls_back_when_optional_dependency_missing():
    provider = get_embedding_provider("sentence-transformers", dimensions=16, allow_fallback=True)
    assert provider.name == "semantic-hash-embedding"
    assert len(provider.embed("اختبار")) == 16


def test_sentence_transformers_provider_uses_optional_dependency_when_available(monkeypatch):
    class FakeVector:
        def tolist(self):
            return [0.1, 0.2, 0.3]

    class FakeSentenceTransformer:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        def encode(self, text: str, normalize_embeddings: bool = True):
            assert text
            assert normalize_embeddings is True
            return FakeVector()

    fake_module = SimpleNamespace(SentenceTransformer=FakeSentenceTransformer)
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_module)

    provider = get_embedding_provider(
        "sentence-transformers",
        dimensions=3,
        model_name="fake-local-model",
        allow_fallback=False,
    )

    assert provider.name == "fake-local-model"
    assert provider.version == "sentence-transformers"
    assert provider.embed("نص عربي") == [0.1, 0.2, 0.3]


def test_index_document_reports_qdrant_unavailable_without_crashing():
    result = index_document(
        source_id="test_doc",
        title="Test Document",
        text="هذا نص تجريبي للفهرسة.",
    )
    assert result["status"] in {"indexed", "qdrant_unavailable"}
    assert result["chunk_count"] == 1
