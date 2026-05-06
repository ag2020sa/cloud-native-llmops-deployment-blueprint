from ..schemas import RetrievalChunk
from ..settings import get_settings
from .qdrant_store import QdrantUnavailable, QdrantVectorStore
from .query_rewriter import rewrite_query

DEMO_CHUNKS = [
    RetrievalChunk(
        chunk_id="demo_hr_001",
        text=(
            "سياسة تجريبية: يجب أن تكون الإجابات المتعلقة بالموارد البشرية "
            "مبنية على مصدر موثق ومصحوبة بإخلاء مسؤولية عند الحاجة."
        ),
        score=0.6,
        source_id="demo_hr_policy",
        title="Demo HR Policy",
        metadata={
            "page": 1,
            "index_version": "demo-index-v1",
            "source_freshness": "demo",
            "published_at": "2026-05-01",
            "retrieved_at": "2026-05-06",
        },
    ),
    RetrievalChunk(
        chunk_id="demo_sec_001",
        text=(
            "سياسة تجريبية: يمنع إدخال البيانات الشخصية الحساسة في المطالبات "
            "أو السجلات دون إخفاء أو تقليل البيانات."
        ),
        score=0.58,
        source_id="demo_security_policy",
        title="Demo Security Policy",
        metadata={
            "page": 1,
            "index_version": "demo-index-v1",
            "source_freshness": "demo",
            "published_at": "2026-05-01",
            "retrieved_at": "2026-05-06",
        },
    ),
    RetrievalChunk(
        chunk_id="demo_gateway_001",
        text=(
            "سياسة تجريبية: يجب أن تمر كل طلبات النماذج عبر بوابة النموذج "
            "لتسجيل المزود واسم النموذج ونسخة الموجه وقرار التوجيه."
        ),
        score=0.57,
        source_id="demo_model_gateway_policy",
        title="Demo Model Gateway Policy",
        metadata={
            "page": 2,
            "section": "model_gateway",
            "index_version": "demo-index-v1",
            "source_freshness": "demo",
            "published_at": "2026-05-01",
            "retrieved_at": "2026-05-06",
        },
    ),
    RetrievalChunk(
        chunk_id="demo_eval_001",
        text=(
            "سياسة تجريبية: يجب أن تفشل بوابة التقييم عند انخفاض تغطية الاستشهادات "
            "أو دقة الاسترجاع أو فشل اختبارات السلامة العربية."
        ),
        score=0.56,
        source_id="demo_evaluation_policy",
        title="Demo Evaluation Policy",
        metadata={
            "page": 3,
            "section": "evaluation_gates",
            "index_version": "demo-index-v1",
            "source_freshness": "demo",
            "published_at": "2026-05-01",
            "retrieved_at": "2026-05-06",
        },
    ),
    RetrievalChunk(
        chunk_id="demo_runtime_001",
        text=(
            "سياسة تجريبية: يجب أن تتحقق الجاهزية من Qdrant وRedis وPostgreSQL "
            "وبوابة النموذج والإعدادات المطلوبة قبل اعتبار الخدمة جاهزة."
        ),
        score=0.55,
        source_id="demo_runtime_policy",
        title="Demo Runtime Readiness Policy",
        metadata={
            "page": 4,
            "section": "runtime_readiness",
            "index_version": "demo-index-v1",
            "source_freshness": "demo",
            "published_at": "2026-05-01",
            "retrieved_at": "2026-05-06",
        },
    ),
    RetrievalChunk(
        chunk_id="demo_audit_001",
        text=(
            "سياسة تجريبية: تخزين التدقيق المحلي بصيغة JSONL مخصص للديمو، "
            "أما الإنتاج فيحتاج مخزن تدقيق append-only أو immutable مع سياسة احتفاظ واضحة."
        ),
        score=0.55,
        source_id="demo_audit_policy",
        title="Demo Audit Retention Policy",
        metadata={
            "page": 5,
            "section": "audit_retention",
            "index_version": "demo-index-v1",
            "source_freshness": "demo",
            "published_at": "2026-05-01",
            "retrieved_at": "2026-05-06",
        },
    ),
]


def _lexical_score(query: str, text: str) -> float:
    query_terms = {term for term in query.split() if len(term) > 2}
    text_terms = {term for term in text.split() if len(term) > 2}
    if not query_terms:
        return 0.0
    return len(query_terms & text_terms) / len(query_terms)


def _merge_ranked_chunks(query: str, chunks: list[RetrievalChunk], max_chunks: int) -> list[RetrievalChunk]:
    by_chunk_id: dict[str, RetrievalChunk] = {}
    for chunk in [*chunks, *DEMO_CHUNKS]:
        lexical_score = _lexical_score(query, chunk.text)
        adjusted_score = max(chunk.score, lexical_score)
        current = by_chunk_id.get(chunk.chunk_id)
        if current is None or adjusted_score > current.score:
            by_chunk_id[chunk.chunk_id] = chunk.model_copy(update={"score": round(adjusted_score, 6)})
    return sorted(by_chunk_id.values(), key=lambda item: item.score, reverse=True)[:max_chunks]


def retrieve_context(query: str, max_chunks: int = 5) -> list[RetrievalChunk]:
    rewritten = rewrite_query(query)
    if not rewritten:
        return []
    settings = get_settings()
    vector_chunks: list[RetrievalChunk] = []
    try:
        vector_chunks = QdrantVectorStore().search(rewritten, limit=max_chunks)
    except QdrantUnavailable:
        pass

    if settings.environment == "prod":
        return vector_chunks[:max_chunks]

    # Local portfolio mode uses a deterministic hybrid baseline so evaluation
    # remains repeatable even when Qdrant contains old demo data.
    return _merge_ranked_chunks(rewritten, vector_chunks, max_chunks)
