from dataclasses import dataclass
from hashlib import sha256


@dataclass
class Chunk:
    chunk_id: str
    text: str
    source_id: str
    title: str
    metadata: dict


def chunk_text(
    source_id: str,
    title: str,
    text: str,
    max_chars: int = 900,
    *,
    source_version: str = "v1",
    language: str = "ar",
    source_metadata: dict | None = None,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    normalized = " ".join(text.split())
    source_metadata = source_metadata or {}
    for i in range(0, len(normalized), max_chars):
        part = normalized[i : i + max_chars]
        chunk_number = len(chunks) + 1
        chunks.append(
            Chunk(
                chunk_id=f"{source_id}_chunk_{chunk_number}",
                text=part,
                source_id=source_id,
                title=title,
                metadata={
                    **source_metadata,
                    "page": chunk_number,
                    "section": f"chunk-{chunk_number}",
                    "char_start": i,
                    "char_end": i + len(part),
                    "chunk_text_hash": sha256(part.encode("utf-8")).hexdigest(),
                    "chunk_version": "v1",
                    "source_version": source_metadata.get("source_version", source_version),
                    "language": source_metadata.get("language", language),
                    "source_freshness": source_metadata.get("source_freshness", "demo"),
                    "published_at": source_metadata.get("published_at", "2026-05-01"),
                    "retrieved_at": source_metadata.get("retrieved_at", "2026-05-06"),
                },
            )
        )
    return chunks
