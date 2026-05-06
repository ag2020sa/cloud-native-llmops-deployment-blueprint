from ..schemas import Citation, RetrievalChunk


def build_citations(chunks: list[RetrievalChunk]) -> list[Citation]:
    citations: list[Citation] = []
    for chunk in chunks:
        page = chunk.metadata.get("page")
        page_number = int(page) if isinstance(page, int | str) and str(page).isdigit() else None
        citations.append(
            Citation(
                source_id=chunk.source_id,
                document_title=chunk.title,
                chunk_id=chunk.chunk_id,
                page=page_number,
                section=str(chunk.metadata.get("section", "unknown")),
                quote_preview=chunk.text[:180],
                source_version=str(chunk.metadata.get("source_version", "v1")),
                confidence=chunk.score,
                title=chunk.title,
                location=f"page={chunk.metadata.get('page', 'unknown')}; chunk={chunk.chunk_id}",
                quote=chunk.text[:180],
                score=chunk.score,
            )
        )
    return citations
