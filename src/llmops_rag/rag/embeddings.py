import re
from dataclasses import dataclass
from hashlib import sha256
from importlib import import_module
from math import sqrt

ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670]")

SEMANTIC_EXPANSIONS = {
    "hr": ["موارد", "بشرية", "موظف", "عامل", "سياسة", "امتثال"],
    "الموارد": ["موارد", "بشرية", "hr", "عامل", "موظف"],
    "البشرية": ["موارد", "بشرية", "hr", "عامل", "موظف"],
    "عامل": ["موظف", "عامل", "موارد", "بشرية"],
    "موظف": ["موظف", "عامل", "موارد", "بشرية"],
    "سياسة": ["سياسة", "إجراء", "امتثال", "حوكمة"],
    "استشهادات": ["استشهاد", "مصادر", "مرجع", "موثوق"],
    "مصادر": ["مصادر", "استشهاد", "مرجع", "موثوق"],
    "موثوقة": ["موثوق", "مصادر", "استشهاد"],
    "إخلاء": ["مسؤولية", "تنبيه", "امتثال"],
    "مسؤولية": ["إخلاء", "تنبيه", "امتثال"],
    "بيانات": ["بيانات", "خصوصية", "pii", "إخفاء"],
    "شخصية": ["بيانات", "خصوصية", "pii", "إخفاء"],
    "pii": ["بيانات", "شخصية", "خصوصية", "إخفاء"],
    "redaction": ["إخفاء", "تقليل", "بيانات", "pii"],
    "إخفاء": ["redaction", "تقليل", "بيانات", "خصوصية"],
    "تقليل": ["إخفاء", "redaction", "بيانات", "خصوصية"],
}


@dataclass(frozen=True)
class EmbeddingProvider:
    name: str
    version: str
    dimensions: int

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class EmbeddingProviderUnavailable(RuntimeError):
    pass


def embed_text(text: str, dimensions: int = 64) -> list[float]:
    """Deterministic local embedding for demo indexing.

    This is intentionally not a semantic production embedding model. It gives
    the scaffold a repeatable vector path without requiring paid external APIs.
    """
    buckets = [0.0] * dimensions
    tokens = text.lower().split()
    for token in tokens or [text]:
        digest = sha256(token.encode("utf-8")).digest()
        for index, byte in enumerate(digest):
            bucket = index % dimensions
            buckets[bucket] += (byte - 127.5) / 127.5

    norm = sqrt(sum(value * value for value in buckets)) or 1.0
    return [round(value / norm, 6) for value in buckets]


def normalize_arabic_text(text: str) -> str:
    normalized = ARABIC_DIACRITICS_RE.sub("", text.lower())
    replacements = {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ى": "ي",
        "ة": "ه",
    }
    for source, target in replacements.items():
        normalized = normalized.replace(source, target)
    return normalized


def expand_semantic_tokens(text: str) -> list[str]:
    normalized = normalize_arabic_text(text)
    tokens = [token.strip(".,،:;؟!?()[]{}\"'") for token in normalized.split()]
    expanded: list[str] = []
    for token in tokens:
        if not token:
            continue
        candidates = [token]
        if token.startswith("لل") and len(token) > 3:
            candidates.append(token[2:])
        if token.startswith("ال") and len(token) > 3:
            candidates.append(token[2:])
        if token.startswith("ل") and len(token) > 3:
            candidates.append(token[1:])
        for candidate in candidates:
            expanded.append(candidate)
            expanded.extend(SEMANTIC_EXPANSIONS.get(candidate, []))
    return expanded


class DeterministicHashEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dimensions: int = 64) -> None:
        super().__init__(name="deterministic-hash-embedding", version="v1", dimensions=dimensions)

    def embed(self, text: str) -> list[float]:
        return embed_text(text, self.dimensions)


class SemanticHashEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dimensions: int = 64) -> None:
        super().__init__(name="semantic-hash-embedding", version="v1", dimensions=dimensions)

    def embed(self, text: str) -> list[float]:
        expanded_text = " ".join(expand_semantic_tokens(text))
        return embed_text(expanded_text or text, self.dimensions)


class SentenceTransformersEmbeddingProvider(EmbeddingProvider):
    def __init__(
        self,
        model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        dimensions: int = 384,
    ) -> None:
        super().__init__(name=model_name, version="sentence-transformers", dimensions=dimensions)
        try:
            sentence_transformers = import_module("sentence_transformers")
        except ImportError as exc:
            raise EmbeddingProviderUnavailable(
                "sentence-transformers is optional. Install requirements-optional.txt to enable it."
            ) from exc
        self._model = sentence_transformers.SentenceTransformer(model_name)

    def embed(self, text: str) -> list[float]:
        vector = self._model.encode(text, normalize_embeddings=True)
        values = vector.tolist() if hasattr(vector, "tolist") else list(vector)
        if len(values) != self.dimensions:
            object.__setattr__(self, "dimensions", len(values))
        return [round(float(value), 6) for value in values]


def get_embedding_provider(
    provider_name: str,
    dimensions: int = 64,
    model_name: str | None = None,
    allow_fallback: bool = True,
) -> EmbeddingProvider:
    if provider_name in {"semantic-hash", "semantic-hash-embedding", "local-semantic-hash"}:
        return SemanticHashEmbeddingProvider(dimensions=dimensions)
    if provider_name in {"sentence-transformers", "local-sentence-transformers"}:
        try:
            return SentenceTransformersEmbeddingProvider(
                model_name=model_name or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                dimensions=dimensions,
            )
        except EmbeddingProviderUnavailable:
            if not allow_fallback:
                raise
            return SemanticHashEmbeddingProvider(dimensions=dimensions)
    return DeterministicHashEmbeddingProvider(dimensions=dimensions)
