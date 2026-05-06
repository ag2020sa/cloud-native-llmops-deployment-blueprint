from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

SUPPORTED_EXTENSIONS = {".md", ".markdown", ".txt", ".text", ".pdf", ".docx"}
TEXT_EXTENSIONS = {".md", ".markdown", ".txt", ".text"}


@dataclass(frozen=True)
class ParsedDocument:
    text: str
    parser_name: str
    parser_version: str
    source_format: str
    page_count: int | None = None
    paragraph_count: int | None = None

    def evidence(self) -> dict:
        return {
            "parser_name": self.parser_name,
            "parser_version": self.parser_version,
            "source_format": self.source_format,
            "page_count": self.page_count,
            "paragraph_count": self.paragraph_count,
            "characters_extracted": len(self.text),
        }


class DocumentParseError(ValueError):
    """Raised when a source document cannot be parsed safely."""


def _normalise_extension(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if not suffix:
        raise DocumentParseError("document filename must include a supported extension")
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise DocumentParseError(f"unsupported document extension {suffix}; supported: {supported}")
    return suffix


def _decode_text(data: bytes, *, extension: str) -> ParsedDocument:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DocumentParseError("text documents must be UTF-8 encoded") from exc
    text = text.strip()
    if not text:
        raise DocumentParseError("document text is empty after parsing")
    return ParsedDocument(
        text=text,
        parser_name="builtin-utf8-text",
        parser_version="v1",
        source_format=extension.lstrip("."),
    )


def _parse_pdf(data: bytes) -> ParsedDocument:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise DocumentParseError("PDF parsing requires optional dependency `pypdf`") from exc

    reader = PdfReader(BytesIO(data))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    text = "\n\n".join(page_text for page_text in pages if page_text)
    if not text.strip():
        raise DocumentParseError("PDF text extraction returned no usable text")
    return ParsedDocument(
        text=text.strip(),
        parser_name="pypdf",
        parser_version="v1",
        source_format="pdf",
        page_count=len(reader.pages),
    )


def _parse_docx(data: bytes) -> ParsedDocument:
    try:
        from docx import Document
    except ImportError as exc:
        raise DocumentParseError("DOCX parsing requires optional dependency `python-docx`") from exc

    document = Document(BytesIO(data))
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    text = "\n\n".join(paragraphs)
    if not text.strip():
        raise DocumentParseError("DOCX text extraction returned no usable text")
    return ParsedDocument(
        text=text.strip(),
        parser_name="python-docx",
        parser_version="v1",
        source_format="docx",
        paragraph_count=len(paragraphs),
    )


def parse_document_bytes(filename: str, data: bytes) -> ParsedDocument:
    """Parse a trusted admin-supplied source document into plain text.

    The parser intentionally extracts text only. Formatting, macros, embedded
    files, and active content are ignored so indexing receives inert content.
    """
    if not data:
        raise DocumentParseError("document upload is empty")

    extension = _normalise_extension(filename)
    if extension in TEXT_EXTENSIONS:
        return _decode_text(data, extension=extension)
    if extension == ".pdf":
        return _parse_pdf(data)
    if extension == ".docx":
        return _parse_docx(data)
    raise DocumentParseError(f"unsupported document extension {extension}")
