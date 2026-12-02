"""Builds the shared retriever from environment settings and indexes the knowledge base."""
import os
from functools import lru_cache
from pathlib import Path

from app.retrieval.embedders import make_embedder
from app.retrieval.ingest import load_chunks
from app.retrieval.retriever import Retriever
from app.retrieval.stores import InMemoryStore

KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"


def build_retriever(index: bool = True) -> Retriever:
    embedder = make_embedder()
    backend = os.getenv("VECTOR_BACKEND", "memory").lower()

    if backend == "qdrant":
        from app.retrieval.qdrant_store import QdrantStore

        store = QdrantStore(
            dim=embedder.dim,
            collection=os.getenv("QDRANT_COLLECTION", "golden_minutes_guidance"),
            url=os.getenv("QDRANT_URL"),
            api_key=os.getenv("QDRANT_API_KEY"),
            recreate=os.getenv("QDRANT_RECREATE") == "1",
        )
    elif backend == "memory":
        store = InMemoryStore(embedder.dim)
    else:
        raise ValueError(f"Unknown VECTOR_BACKEND: {backend!r}")

    # Similarity scales differ by embedder. Measured on this knowledge base with the hashing
    # embedder: relevant questions score 0.20-0.55, unrelated speech 0.06-0.19. The neural
    # default (0.35) is a starting guess: check it with `python -m evals.eval_retrieval`.
    default_threshold = "0.2" if os.getenv("EMBEDDER", "hashing").lower() == "hashing" else "0.35"
    retriever = Retriever(
        embedder, store, min_score=float(os.getenv("GUIDANCE_MIN_SCORE", default_threshold))
    )
    if index:
        retriever.index(load_chunks(KNOWLEDGE_DIR))
    return retriever


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return build_retriever()
