"""Qdrant-backed store. Same interface as InMemoryStore."""
import uuid

from app.retrieval.base import Chunk, Hit

_NS = uuid.UUID("6f1c2b0e-9d34-4a43-8a53-0c1e2f4b7a10")


class QdrantStore:
    def __init__(
        self,
        dim: int,
        collection: str = "golden_minutes_guidance",
        url: str | None = None,
        api_key: str | None = None,
        client=None,
        recreate: bool = False,
    ):
        from qdrant_client import QdrantClient, models

        self._m = models
        self.dim = dim
        self.collection = collection
        # No URL means an embedded, in-process Qdrant (used by tests).
        self.client = client or (
            QdrantClient(url=url, api_key=api_key) if url else QdrantClient(":memory:")
        )

        if recreate and self.client.collection_exists(collection):
            self.client.delete_collection(collection)

        if not self.client.collection_exists(collection):
            self.client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE),
            )
            try:  # speeds up category filtering on a real server; not needed locally
                self.client.create_payload_index(
                    collection, field_name="category",
                    field_schema=models.PayloadSchemaType.KEYWORD,
                )
            except Exception:
                pass

    @staticmethod
    def _point_id(chunk_id: str) -> str:
        # Stable IDs make re-indexing idempotent: the same chunk overwrites itself.
        return str(uuid.uuid5(_NS, chunk_id))

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        points = [
            self._m.PointStruct(
                id=self._point_id(c.id),
                vector=vec,
                payload={
                    "chunk_id": c.id, "text": c.text, "title": c.title,
                    "category": c.category, "source": c.source,
                    "reviewed": c.reviewed, "keywords": c.keywords,
                },
            )
            for c, vec in zip(chunks, vectors, strict=True)
        ]
        self.client.upsert(collection_name=self.collection, points=points, wait=True)

    def count(self) -> int:
        return self.client.count(collection_name=self.collection, exact=True).count

    def query(
        self,
        vector: list[float],
        k: int = 3,
        category: str | None = None,
        min_score: float = 0.0,
    ) -> list[Hit]:
        flt = None
        if category:
            flt = self._m.Filter(must=[
                self._m.FieldCondition(key="category", match=self._m.MatchValue(value=category))
            ])

        points = self.client.query_points(
            collection_name=self.collection,
            query=vector,
            limit=k,
            query_filter=flt,
            with_payload=True,
            score_threshold=min_score if min_score > 0 else None,
        ).points

        hits = []
        for p in points:
            pl = p.payload or {}
            chunk = Chunk(
                id=pl.get("chunk_id", ""), text=pl.get("text", ""), title=pl.get("title", ""),
                category=pl.get("category", ""), source=pl.get("source", ""),
                reviewed=pl.get("reviewed", ""), keywords=pl.get("keywords", ""),
            )
            hits.append(Hit(chunk, float(p.score)))
        return hits
