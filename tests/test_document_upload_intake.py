from fastapi.testclient import TestClient

from llmops_rag.api import ingest
from llmops_rag.main import app
from llmops_rag.rag.parsers import DocumentParseError, parse_document_bytes

ADMIN_HEADERS = {"X-Admin-API-Key": "replace-with-demo-admin-key"}


def test_parse_markdown_document_bytes_extracts_utf8_text():
    markdown = "# سياسة الموارد البشرية\n\nيجب حفظ مصادر المعرفة ببصمة تحقق."
    parsed = parse_document_bytes("policy.md", markdown.encode())

    assert parsed.text.startswith("# سياسة الموارد البشرية")
    assert parsed.parser_name == "builtin-utf8-text"
    assert parsed.source_format == "md"
    assert parsed.evidence()["characters_extracted"] == len(parsed.text)


def test_parse_document_rejects_unsupported_extension():
    try:
        parse_document_bytes("policy.exe", b"not allowed")
    except DocumentParseError as exc:
        assert "unsupported document extension" in str(exc)
    else:
        raise AssertionError("unsupported document extension was accepted")


def test_admin_document_upload_indexes_parsed_markdown(monkeypatch):
    captured: dict = {}

    def fake_index_document(**kwargs):
        captured.update(kwargs)
        return {
            "status": "indexed",
            "source_id": kwargs["source_id"],
            "title": kwargs["title"],
            "characters": len(kwargs["text"]),
            "chunk_count": 1,
            "indexed_count": 1,
            "checksum": "demo-checksum",
            "classification": kwargs["classification"],
            "source_version": kwargs["source_version"],
        }

    monkeypatch.setattr(ingest, "index_document", fake_index_document)
    client = TestClient(app)
    response = client.post(
        "/v1/admin/documents/upload",
        headers=ADMIN_HEADERS,
        data={
            "source_id": "upload-policy-001",
            "title": "Upload Policy",
            "retrieved_at": "2026-05-06",
            "classification": "synthetic_demo",
            "retention_policy": "demo_only",
        },
        files={"file": ("policy.md", b"# Upload Policy\n\nArabic RAG intake source.", "text/markdown")},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "indexed"
    assert body["requested_by"] == "demo-admin"
    assert body["uploaded_filename"] == "policy.md"
    assert body["parser"]["parser_name"] == "builtin-utf8-text"
    assert captured["source_id"] == "upload-policy-001"
    assert captured["text"].startswith("# Upload Policy")


def test_admin_document_upload_rejects_unsupported_file():
    client = TestClient(app)
    response = client.post(
        "/v1/admin/documents/upload",
        headers=ADMIN_HEADERS,
        data={"source_id": "bad-upload", "title": "Bad Upload", "retrieved_at": "2026-05-06"},
        files={"file": ("malware.exe", b"nope", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "unsupported document extension" in response.json()["detail"]
