import numpy as np

from app.retrieval.base import Chunk, Hit


class InMemoryStore:
    """Exact cosine search over a dict of vectors. Fine for a few hundred passages."""

    def __init__(self, dim: int):
        self.dim = dim
        self._items: dict[str, tuple[Chunk, np.ndarray]] = {}

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        for chunk, vec in zip(chunks, vectors, strict=True):
            self._items[chunk.id] = (chunk, np.asarray(vec, dtype=float))

    def count(self) -> int:
        return len(self._items)

    def query(
        self,
        vector: list[float],
        k: int = 3,
        category: str | None = None,
        min_score: float = 0.0,
    ) -> list[Hit]:
        q = np.asarray(vector, dtype=float)
        qn = np.linalg.norm(q) or 1.0
        hits = []

        for chunk, vec in self._items.values():
            if category and chunk.category != category:
                continue
            score = float(q @ vec / (qn * (np.linalg.norm(vec) or 1.0)))
            if score >= min_score:
                hits.append(Hit(chunk, score))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:k]
