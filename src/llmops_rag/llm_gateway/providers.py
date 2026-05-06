from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..schemas import RetrievalChunk


@dataclass
class ModelRequest:
    user_message: str
    context_chunks: list[RetrievalChunk]
    language: str
    require_citations: bool
    prompt_version: str


@dataclass
class ModelResult:
    answer: str
    provider: str
    model_name: str
    token_usage: dict | None = None


class ModelProvider(ABC):
    provider_name: str

    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelResult:
        raise NotImplementedError


class MockArabicRagProvider(ModelProvider):
    provider_name = "mock"

    def generate(self, request: ModelRequest) -> ModelResult:
        if not request.context_chunks:
            answer = "لا أملك مصادر كافية للإجابة بثقة."
        else:
            titles = "، ".join(sorted({chunk.title for chunk in request.context_chunks}))
            answer = (
                "هذه إجابة تجريبية مبنية على مصادر مسترجعة. "
                f"تم استخدام المصادر التالية: {titles}. "
                "في النسخة الإنتاجية يجب توليد الإجابة عبر نموذج فعلي مع الاستشهادات والتحقق من السياسات."
            )
        return ModelResult(answer=answer, provider=self.provider_name, model_name="mock-arabic-rag-model")
