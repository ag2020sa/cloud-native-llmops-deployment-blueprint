import importlib.util
from pathlib import Path

import pytest

from llmops_rag.rag.chunking import chunk_text
from llmops_rag.rag.indexer import index_document
from llmops_rag.rag.intake import calculate_source_checksum, load_source_manifest, validate_source_document

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_source_intake.py"
SPEC = importlib.util.spec_from_file_location("validate_source_intake", SCRIPT_PATH)
assert SPEC and SPEC.loader
validate_source_intake = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_source_intake)


def test_source_manifest_loads_with_checksums():
    sources = load_source_manifest("data/source_manifests/demo_sources.yaml")

    assert len(sources) == 6
    assert sources[0].checksum == calculate_source_checksum(sources[0].text)
    assert sources[0].classification == "synthetic_demo"


def test_source_intake_rejects_checksum_mismatch():
    with pytest.raises(ValueError, match="checksum mismatch"):
        validate_source_document(
            {
                "source_id": "bad-source",
                "document_title": "Bad Source",
                "retrieved_at": "2026-05-06",
                "checksum": "not-the-real-checksum",
                "text": "trusted text",
            }
        )


def test_chunk_metadata_carries_source_intake_fields():
    source = load_source_manifest("data/source_manifests/demo_sources.yaml")[0]
    chunks = chunk_text(
        source_id=source.source_id,
        title=source.document_title,
        text=source.text,
        source_metadata=source.model_dump(exclude={"text", "document_title"}),
    )

    metadata = chunks[0].metadata
    assert metadata["checksum"] == source.checksum
    assert metadata["classification"] == "synthetic_demo"
    assert metadata["retention_policy"] == "demo_only"
    assert metadata["retrieved_at"] == "2026-05-06"


def test_index_document_returns_intake_metadata_when_qdrant_unavailable():
    result = index_document(
        source_id="intake_test",
        title="Intake Test",
        text="هذا نص تجريبي موثق.",
        retrieved_at="2026-05-06",
        classification="synthetic_demo",
    )

    assert result["status"] in {"indexed", "qdrant_unavailable"}
    assert result["checksum"] == calculate_source_checksum("هذا نص تجريبي موثق.")
    assert result["classification"] == "synthetic_demo"


def test_source_intake_evidence_report_is_claim_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr(validate_source_intake, "REPORT_DIR", tmp_path)
    monkeypatch.setattr(validate_source_intake, "REPORT_JSON", tmp_path / "source_intake_evidence.json")
    monkeypatch.setattr(validate_source_intake, "REPORT_MD", tmp_path / "source_intake_evidence.md")

    evidence = validate_source_intake.build_source_intake_evidence()
    validate_source_intake.write_reports(evidence)

    assert evidence["sources_loaded"] == 6
    assert evidence["parser_evidence"]["parser_name"] == "builtin-utf8-text"
    assert ".md" in evidence["parser_evidence"]["supported_extensions"]
    assert "Synthetic demo" in evidence["claim_boundary"]
    assert (tmp_path / "source_intake_evidence.json").exists()
