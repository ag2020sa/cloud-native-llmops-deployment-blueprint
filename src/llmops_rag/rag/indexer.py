from .chunking import chunk_text
from .intake import SourceDocumentMetadata, validate_source_document
from .qdrant_store import QdrantUnavailable, QdrantVectorStore


def index_document(
    source_id: str,
    title: str,
    text: str,
    *,
    language: str = "ar",
    source_version: str = "v1",
    document_type: str = "policy",
    jurisdiction: str = "SA",
    published_at: str | None = "2026-05-01",
    retrieved_at: str = "2026-05-06",
    source_url: str | None = None,
    checksum: str | None = None,
    classification: str = "synthetic_demo",
    retention_policy: str = "demo_only",
    source_freshness: str | None = "demo",
) -> dict:
    """Index a document through the demo Qdrant vector path."""
    source = validate_source_document(
        {
            "source_id": source_id,
            "document_title": title,
            "document_type": document_type,
            "jurisdiction": jurisdiction,
            "language": language,
            "published_at": published_at,
            "retrieved_at": retrieved_at,
            "source_url": source_url,
            "source_version": source_version,
            "checksum": checksum,
            "classification": classification,
            "retention_policy": retention_policy,
            "source_freshness": source_freshness,
            "text": text,
        }
    )
    return index_source_document(source)


def index_source_document(source: SourceDocumentMetadata) -> dict:
    """Index a validated source document with complete intake metadata."""
    metadata = source.model_dump(exclude={"text", "document_title"})
    chunks = chunk_text(
        source_id=source.source_id,
        title=source.document_title,
        text=source.text,
        source_version=source.source_version,
        language=source.language,
        source_metadata=metadata,
    )
    store = QdrantVectorStore()
    try:
        indexed_count = store.upsert_chunks(chunks)
    except QdrantUnavailable as exc:
        return {
            "status": "qdrant_unavailable",
            "source_id": source.source_id,
            "title": source.document_title,
            "characters": len(source.text),
            "chunk_count": len(chunks),
            "checksum": source.checksum,
            "classification": source.classification,
            "detail": str(exc),
        }

    return {
        "status": "indexed",
        "source_id": source.source_id,
        "title": source.document_title,
        "characters": len(source.text),
        "chunk_count": len(chunks),
        "indexed_count": indexed_count,
        "checksum": source.checksum,
        "classification": source.classification,
        "source_version": source.source_version,
    }
