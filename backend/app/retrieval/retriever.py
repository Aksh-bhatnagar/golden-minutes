from app.retrieval.base import Chunk, Hit


class Retriever:
    """Embedder + vector store behind one small interface."""

    def __init__(self, embedder, store, min_score: float = 0.0):
        self.embedder = embedder
        self.store = store
        self.min_score = min_score

    def index(self, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        vectors = self.embedder.embed([c.index_text() for c in chunks])
        self.store.upsert(chunks, vectors)
        return len(chunks)

    def search(
        self,
        query: str,
        k: int = 3,
        category: str | None = None,
        min_score: float | None = None,
    ) -> list[Hit]:
        query = query.strip()
        if not query:
            return []
        vector = self.embedder.embed([query])[0]
        threshold = self.min_score if min_score is None else min_score
        return self.store.query(vector, k=k, category=category, min_score=threshold)
