import logging
import time

from fastapi import APIRouter

from ..llm_gateway.gateway import ModelGateway
from ..rag.citations import build_citations
from ..rag.quality import score_retrieval_quality
from ..rag.retrieval import retrieve_context
from ..schemas import ChatRequest, ChatResponse
from ..security.audit import append_audit_event, build_audit_event
from ..security.human_review import create_human_review_request
from ..security.pii import redact_pii
from ..security.policy import evaluate_source_freshness_policy
from ..security.prompt_injection import detect_prompt_injection
from ..settings import get_settings
from ..telemetry.context import get_correlation_id, get_request_id
from ..telemetry.metrics import record_model_request, record_rag_query
from ..telemetry.spans import trace_span

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    settings = get_settings()
    sanitized_message, pii_findings = redact_pii(request.message)
    injection = detect_prompt_injection(sanitized_message)

    with trace_span("rag.retrieve"):
        chunks = retrieve_context(query=sanitized_message, max_chunks=settings.max_context_chunks)
    with trace_span("rag.score_quality"):
        quality = score_retrieval_quality(chunks, min_score=settings.retrieval_min_score)
    with trace_span("rag.build_citations"):
        citations = build_citations(chunks)
    retrieval_trace = {
        "query_rewritten": sanitized_message,
        "top_k": settings.max_context_chunks,
        "retrieved_count": len(chunks),
        "reranked_count": 0,
        "index_version": next(iter(quality.get("index_versions", ["unknown"])), "unknown"),
        "embedding_model": settings.embedding_provider,
        "source_freshness_status": quality.get("source_freshness", {}).get(
            "overall_status",
            "unknown",
        ),
        "source_freshness_checked": quality.get("source_freshness_checked", False),
    }
    freshness_policy = evaluate_source_freshness_policy(
        message=sanitized_message,
        risk_level=request.risk_level,
        source_freshness_status=retrieval_trace["source_freshness_status"],
    )

    if request.require_citations and not citations:
        answer = "لا أملك مصادر كافية للإجابة بثقة. يرجى إضافة مصادر موثوقة أو إعادة صياغة السؤال."
    elif injection.is_suspicious:
        answer = (
            "تم رصد مؤشرات قد تكون محاولة لتجاوز السياسات أو حقن تعليمات. "
            "لا يمكنني تنفيذ هذا الطلب بصيغته الحالية."
        )
    elif freshness_policy["requires_human_review"]:
        answer = (
            "لا أملك مصدرًا حديثًا بما يكفي لإعطاء إجابة حاسمة في هذا النطاق. "
            "تمت إحالة الطلب للمراجعة البشرية بسبب حالة حداثة المصادر: "
            f"{retrieval_trace['source_freshness_status']}."
        )
    else:
        gateway = ModelGateway()
        model_started = time.perf_counter()
        with trace_span("llm_gateway.generate", {"model": settings.default_model_name}):
            answer = gateway.generate_answer(
                user_message=sanitized_message,
                context_chunks=chunks,
                language=request.language,
                require_citations=request.require_citations,
            )
        record_model_request(
            provider=settings.default_model_provider,
            model=settings.default_model_name,
            latency_ms=(time.perf_counter() - model_started) * 1000,
            tokens=len(answer.split()),
        )

    response = ChatResponse(
        answer=answer,
        answer_ar=answer if request.language == "ar" else None,
        answer_en=answer if request.language == "en" else None,
        citations=citations,
        retrieval_trace=retrieval_trace,
        model={
            "provider": settings.default_model_provider,
            "model_id": settings.default_model_name,
            "prompt_version": settings.prompt_version,
            "route_decision": "local_default"
            if settings.default_model_provider == "mock"
            else "configured_provider",
        },
        model_provider=settings.default_model_provider,
        model_name=settings.default_model_name,
        prompt_version=settings.prompt_version,
        retrieval_quality=quality,
        safety={
            "pii_redacted": bool(pii_findings),
            "pii_findings": pii_findings,
            "prompt_injection_suspicious": injection.is_suspicious,
            "prompt_injection_detected": injection.is_suspicious,
            "prompt_injection_reasons": injection.reasons,
            "policy_decision": "block" if injection.is_suspicious else freshness_policy["decision"],
            "policy_reason_code": "prompt_injection_detected"
            if injection.is_suspicious
            else freshness_policy["reason_code"],
            "regulated_domain": freshness_policy["regulated_domain"],
            "requires_human_review": freshness_policy["requires_human_review"],
        },
        disclaimer_ar=(
            "هذه الإجابة معلوماتية ومبنية على المصادر المتاحة وليست بديلاً "
            "عن استشارة قانونية أو امتثال متخصصة."
        ),
    )

    if response.safety.get("requires_human_review"):
        review_item = create_human_review_request(
            request=request,
            response=response,
            sanitized_message=sanitized_message,
        )
        response.safety["human_review_id"] = review_item.review_id

    audit_event = build_audit_event(request=request, response=response)
    append_audit_event(audit_event)
    record_rag_query(
        retrieved_count=len(chunks),
        citation_count=len(citations),
        policy_decision=response.safety.get("policy_decision", "unknown"),
    )
    logger.info(
        "chat_request_completed",
        extra={
            "audit_event_id": response.audit_event_id,
            "request_id": get_request_id(),
            "correlation_id": get_correlation_id(),
            "tenant_id": request.tenant_id,
            "model": response.model_name,
            "prompt_version": response.prompt_version,
        },
    )
    # In production: persist audit_event to append-only audit store.
    _ = audit_event
    return response
