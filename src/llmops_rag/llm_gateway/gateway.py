from ..schemas import RetrievalChunk
from ..settings import get_settings
from .providers import MockArabicRagProvider, ModelRequest
from .router import ModelRouter


class ModelGateway:
    """Central gateway for all LLM calls.

    Production responsibilities:
    - provider routing
    - fallback
    - quota/cost budgets
    - policy enforcement
    - rate limits
    - audit metadata
    - model/prompt versioning
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.router = ModelRouter()
        self.providers = {"mock": MockArabicRagProvider()}

    def generate_answer(
        self,
        user_message: str,
        context_chunks: list[RetrievalChunk],
        language: str,
        require_citations: bool,
    ) -> str:
        decision = self.router.decide()
        provider = self.providers.get(decision.provider, self.providers["mock"])
        result = provider.generate(
            ModelRequest(
                user_message=user_message,
                context_chunks=context_chunks,
                language=language,
                require_citations=require_citations,
                prompt_version=self.settings.prompt_version,
            )
        )
        return result.answer
