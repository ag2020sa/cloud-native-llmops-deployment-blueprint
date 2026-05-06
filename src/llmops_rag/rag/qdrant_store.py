from uuid import NAMESPACE_URL, uuid5

import httpx

from ..schemas import RetrievalChunk
from ..settings import get_settings
from .chunking import Chunk
from .embeddings import get_embedding_provider


class QdrantUnavailable(RuntimeError):
    pass


class QdrantVectorStore:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.qdrant_url.rstrip("/")
        self.collection = self.settings.qdrant_collection
        self.timeout = 2.0
        self.embedding_provider = get_embedding_provider(
            self.settings.embedding_provider,
            self.settings.embedding_dimensions,
            self.settings.embedding_model,
        )

    def ensure_collection(self) -> None:
        payload = {
            "vectors": {
                "size": self.settings.embedding_dimensions,
                "distance": "Cosine",
            }
        }
        try:
            response = httpx.put(
                f"{self.base_url}/collections/{self.collection}",
                json=payload,
                timeout=self.timeout,
            )
            if response.status_code == 409:
                return
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise QdrantUnavailable(str(exc)) from exc

    def upsert_chunks(self, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        self.ensure_collection()
        points = []
        for chunk in chunks:
            payload = {
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "source_id": chunk.source_id,
                "title": chunk.title,
                "metadata": {
                    **chunk.metadata,
                    "embedding_provider_requested": self.settings.embedding_provider,
                    "embedding_provider": self.embedding_provider.name,
                    "embedding_model": self.embedding_provider.name,
                    "embedding_version": self.embedding_provider.version,
                    "index_version": self.settings.index_version,
                },
            }
            points.append(
                {
                    "id": str(uuid5(NAMESPACE_URL, chunk.chunk_id)),
                    "vector": self.embedding_provider.embed(chunk.text),
                    "payload": payload,
                }
            )

        try:
            response = httpx.put(
                f"{self.base_url}/collections/{self.collection}/points",
                json={"points": points},
                params={"wait": "true"},
                timeout=self.timeout,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise QdrantUnavailable(str(exc)) from exc
        return len(points)

    def search(self, query: str, limit: int = 5) -> list[RetrievalChunk]:
        try:
            response = httpx.post(
                f"{self.base_url}/collections/{self.collection}/points/search",
                json={
                    "vector": self.embedding_provider.embed(query),
                    "limit": limit,
                    "with_payload": True,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return []
            raise QdrantUnavailable(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise QdrantUnavailable(str(exc)) from exc

        points = response.json().get("result", [])
        chunks: list[RetrievalChunk] = []
        for point in points:
            payload = point.get("payload") or {}
            metadata = payload.get("metadata") or {}
            chunks.append(
                RetrievalChunk(
                    chunk_id=str(payload.get("chunk_id", point.get("id"))),
                    text=str(payload.get("text", "")),
                    score=float(point.get("score", 0.0)),
                    source_id=str(payload.get("source_id", "unknown")),
                    title=str(payload.get("title", "Untitled")),
                    metadata=metadata,
                )
            )
        return chunks
