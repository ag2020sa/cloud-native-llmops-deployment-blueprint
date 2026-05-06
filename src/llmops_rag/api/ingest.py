from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from ..rag.indexer import index_document
from ..rag.parsers import DocumentParseError, parse_document_bytes
from ..security.auth import Principal, require_admin_api_key

router = APIRouter()
ADMIN_AUTH = Depends(require_admin_api_key)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class IngestRequest(BaseModel):
    source_id: str
    title: str
    text: str
    language: str = "ar"
    source_version: str = "v1"
    document_type: str = "policy"
    jurisdiction: str = "SA"
    published_at: str | None = "2026-05-01"
    retrieved_at: str = "2026-05-06"
    source_url: str | None = None
    checksum: str | None = None
    classification: str = "synthetic_demo"
    retention_policy: str = "demo_only"
    source_freshness: str | None = "demo"


@router.post("")
def ingest_document(
    request: IngestRequest,
    principal: Principal = ADMIN_AUTH,
) -> dict:
    result = index_document(
        source_id=request.source_id,
        title=request.title,
        text=request.text,
        language=request.language,
        source_version=request.source_version,
        document_type=request.document_type,
        jurisdiction=request.jurisdiction,
        published_at=request.published_at,
        retrieved_at=request.retrieved_at,
        source_url=request.source_url,
        checksum=request.checksum,
        classification=request.classification,
        retention_policy=request.retention_policy,
        source_freshness=request.source_freshness,
    )
    result["requested_by"] = principal.user_id
    result["next_steps"] = ["retrieve", "evaluate_source_readiness", "run_evals"]
    return result


@router.post("/index/build")
def build_index(
    request: IngestRequest,
    principal: Principal = ADMIN_AUTH,
) -> dict:
    return ingest_document(request, principal)


@router.post("/documents/upload")
async def upload_document_for_indexing(
    file: Annotated[UploadFile, File()],
    source_id: Annotated[str, Form()],
    title: Annotated[str, Form()],
    language: Annotated[str, Form()] = "ar",
    source_version: Annotated[str, Form()] = "v1",
    document_type: Annotated[str, Form()] = "policy",
    jurisdiction: Annotated[str, Form()] = "SA",
    published_at: Annotated[str | None, Form()] = None,
    retrieved_at: Annotated[str, Form()] = "2026-05-06",
    source_url: Annotated[str | None, Form()] = None,
    checksum: Annotated[str | None, Form()] = None,
    classification: Annotated[str, Form()] = "synthetic_demo",
    retention_policy: Annotated[str, Form()] = "demo_only",
    source_freshness: Annotated[str | None, Form()] = "demo",
    principal: Principal = ADMIN_AUTH,
) -> dict:
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Document upload exceeds the 10 MiB demo intake limit.",
        )

    try:
        parsed = parse_document_bytes(file.filename or "uploaded-document", data)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    result = index_document(
        source_id=source_id,
        title=title,
        text=parsed.text,
        language=language,
        source_version=source_version,
        document_type=document_type,
        jurisdiction=jurisdiction,
        published_at=published_at,
        retrieved_at=retrieved_at,
        source_url=source_url,
        checksum=checksum,
        classification=classification,
        retention_policy=retention_policy,
        source_freshness=source_freshness,
    )
    result["requested_by"] = principal.user_id
    result["uploaded_filename"] = file.filename
    result["parser"] = parsed.evidence()
    result["next_steps"] = ["retrieve", "evaluate_source_readiness", "run_evals"]
    return result


@router.get("/index/status")
def index_status(principal: Principal = ADMIN_AUTH) -> dict:
    return {
        "status": "scaffold_only",
        "index_version": "demo-index-v1",
        "requested_by": principal.user_id,
        "message": "Real index state is not implemented yet.",
    }
