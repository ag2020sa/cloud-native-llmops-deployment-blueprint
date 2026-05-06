import json
from datetime import UTC, datetime
from pathlib import Path

from llmops_rag.rag.chunking import chunk_text
from llmops_rag.rag.intake import load_source_manifest
from llmops_rag.rag.parsers import SUPPORTED_EXTENSIONS, parse_document_bytes

DEFAULT_MANIFEST = Path("data/source_manifests/demo_sources.yaml")
DEFAULT_SAMPLE_DOCUMENT = Path("data/sample_docs/saudi_hr_policy_sample.md")
REPORT_DIR = Path("data/reports")
REPORT_JSON = REPORT_DIR / "source_intake_evidence.json"
REPORT_MD = REPORT_DIR / "source_intake_evidence.md"


def build_source_intake_evidence(
    manifest_path: Path = DEFAULT_MANIFEST,
    sample_document_path: Path = DEFAULT_SAMPLE_DOCUMENT,
) -> dict:
    sources = load_source_manifest(manifest_path)
    parsed_sample = parse_document_bytes(sample_document_path.name, sample_document_path.read_bytes())
    source_reports = []
    for source in sources:
        chunks = chunk_text(
            source_id=source.source_id,
            title=source.document_title,
            text=source.text,
            source_version=source.source_version,
            language=source.language,
            source_metadata=source.model_dump(exclude={"text", "document_title"}),
        )
        source_reports.append(
            {
                "source_id": source.source_id,
                "document_title": source.document_title,
                "classification": source.classification,
                "source_version": source.source_version,
                "checksum": source.checksum,
                "retrieved_at": source.retrieved_at,
                "source_freshness": source.source_freshness,
                "chunk_count": len(chunks),
                "chunk_hashes": [chunk.metadata["chunk_text_hash"] for chunk in chunks],
            }
        )

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "claim_boundary": "Synthetic demo source-intake evidence; not official legal source validation.",
        "manifest_path": str(manifest_path),
        "parser_evidence": {
            "sample_document": str(sample_document_path),
            "supported_extensions": sorted(SUPPORTED_EXTENSIONS),
            **parsed_sample.evidence(),
        },
        "sources_loaded": len(sources),
        "sources": source_reports,
    }


def write_reports(evidence: dict) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# Source Intake Evidence",
        "",
        evidence["claim_boundary"],
        "",
        f"- Generated At: `{evidence['generated_at']}`",
        f"- Manifest: `{evidence['manifest_path']}`",
        f"- Sources Loaded: `{evidence['sources_loaded']}`",
        f"- Parser: `{evidence['parser_evidence']['parser_name']}`",
        f"- Parser Sample: `{evidence['parser_evidence']['sample_document']}`",
        f"- Supported Extensions: `{', '.join(evidence['parser_evidence']['supported_extensions'])}`",
        "",
        "## Sources",
        "",
    ]
    for source in evidence["sources"]:
        lines.extend(
            [
                f"### {source['source_id']}",
                "",
                f"- Title: `{source['document_title']}`",
                f"- Classification: `{source['classification']}`",
                f"- Version: `{source['source_version']}`",
                f"- Retrieved At: `{source['retrieved_at']}`",
                f"- Freshness: `{source['source_freshness']}`",
                f"- Checksum: `{source['checksum']}`",
                f"- Chunks: `{source['chunk_count']}`",
                "",
            ]
        )
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    evidence = build_source_intake_evidence()
    write_reports(evidence)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
