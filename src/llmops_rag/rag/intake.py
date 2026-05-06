from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SourceDocumentMetadata(BaseModel):
    source_id: str
    document_title: str
    document_type: str = "policy"
    jurisdiction: str = "SA"
    language: str = "ar"
    published_at: str | None = None
    retrieved_at: str
    source_url: str | None = None
    source_version: str = "v1"
    checksum: str | None = None
    classification: str = "synthetic_demo"
    retention_policy: str = "demo_only"
    source_freshness: str | None = None
    text: str = Field(repr=False)


def calculate_source_checksum(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def validate_source_document(raw_source: dict[str, Any]) -> SourceDocumentMetadata:
    source = SourceDocumentMetadata.model_validate(raw_source)
    expected_checksum = calculate_source_checksum(source.text)
    if source.checksum and source.checksum != expected_checksum:
        raise ValueError(f"checksum mismatch for source_id={source.source_id}")
    return source.model_copy(update={"checksum": expected_checksum})


def load_source_manifest(path: str | Path) -> list[SourceDocumentMetadata]:
    manifest_path = Path(path)
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    sources = data.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("source manifest must contain a list under `sources`")
    return [validate_source_document(source) for source in sources]
