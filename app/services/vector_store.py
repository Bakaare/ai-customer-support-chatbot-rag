from dataclasses import dataclass
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings


@dataclass
class SearchResult:
    chunk_id: str
    text: str
    metadata: dict[str, Any]
    distance: float
    relevance_score: float


class VectorStoreService:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = chromadb.PersistentClient(
            path=str(settings.vector_store_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_document_chunks(
        self,
        document_id: int,
        filename: str,
        chunks: list[str],
        embeddings: list[list[float]],
    ) -> list[str]:
        ids = [f"doc-{document_id}-chunk-{index}" for index in range(len(chunks))]
        metadatas = [
            {"document_id": document_id, "filename": filename, "chunk_index": index}
            for index in range(len(chunks))
        ]
        if ids:
            self.collection.add(
                ids=ids,
                documents=chunks,
                embeddings=embeddings,
                metadatas=metadatas,
            )
        return ids

    def search(self, query_embedding: list[float], limit: int) -> list[SearchResult]:
        vector_count = self.count()
        if vector_count == 0:
            return []

        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(limit, vector_count),
            include=["documents", "metadatas", "distances"],
        )
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        results: list[SearchResult] = []
        for chunk_id, text, metadata, distance in zip(ids, documents, metadatas, distances):
            score = max(0.0, min(1.0, 1.0 - float(distance)))
            results.append(
                SearchResult(
                    chunk_id=chunk_id,
                    text=text,
                    metadata=dict(metadata or {}),
                    distance=float(distance),
                    relevance_score=score,
                )
            )
        return results

    def delete_document(self, document_id: int) -> int:
        existing = self.collection.get(where={"document_id": document_id}, include=[])
        ids = existing.get("ids", [])
        if ids:
            self.collection.delete(ids=ids)
        return len(ids)

    def count(self) -> int:
        return int(self.collection.count())
