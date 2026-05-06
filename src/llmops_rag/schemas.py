from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import AliasChoices, BaseModel, Field
from pydantic.config import ConfigDict


class Citation(BaseModel):
    source_id: str
    document_title: str
    chunk_id: str
    page: int | None = None
    section: str | None = None
    quote_preview: str | None = None
    source_version: str = "v1"
    confidence: float | None = None

    # Legacy compatibility fields used by the first scaffold.
    title: str
    location: str | None = None
    quote: str | None = None
    score: float | None = None


class RetrievalChunk(BaseModel):
    chunk_id: str
    text: str
    score: float
    source_id: str
    title: str
    metadata: dict = Field(default_factory=dict)


class ChatRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    message: str = Field(validation_alias=AliasChoices("message", "question_ar"))
    language: Literal["ar", "en"] = "ar"
    tenant_id: str = "demo"
    user_id: str = "anonymous"
    require_citations: bool = True
    risk_level: Literal["low", "medium", "high"] = "medium"


class ChatResponse(BaseModel):
    answer: str
    answer_ar: str | None = None
    answer_en: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    retrieval_trace: dict = Field(default_factory=dict)
    audit_event_id: str = Field(default_factory=lambda: f"audit_{uuid4().hex[:12]}")
    model: dict = Field(default_factory=dict)
    model_provider: str = "mock"
    model_name: str = "mock"
    prompt_version: str = "prompt-v1"
    retrieval_quality: dict = Field(default_factory=dict)
    safety: dict = Field(default_factory=dict)
    disclaimer_ar: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str
    environment: str
    version: str


class DependencyStatus(BaseModel):
    status: Literal["ok", "unavailable", "not_configured", "misconfigured"]
    detail: str | None = None


class ReadyResponse(BaseModel):
    status: Literal["ready", "degraded"]
    service: str
    environment: str
    dependencies: dict[str, DependencyStatus]


class VersionResponse(BaseModel):
    app_version: str
    git_commit: str
    build_timestamp: str
    deployment_release_id: str


class AuthSessionResponse(BaseModel):
    auth_mode: str
    user_id: str
    tenant_id: str
    roles: list[str]
    is_admin: bool


class HumanReviewItem(BaseModel):
    review_id: str
    status: Literal["pending", "approved", "rejected", "resolved"] = "pending"
    created_at: datetime
    updated_at: datetime
    audit_event_id: str
    tenant_id: str
    user_id_hash: str | None = None
    risk_level: Literal["low", "medium", "high"]
    reason_code: str
    policy_decision: str
    source_freshness_status: str
    query_preview: str
    citation_count: int
    source_ids: list[str] = Field(default_factory=list)
    reviewer_id: str | None = None
    reviewer_note: str | None = None


class HumanReviewUpdate(BaseModel):
    status: Literal["approved", "rejected", "resolved"]
    reviewer_note: str | None = None
