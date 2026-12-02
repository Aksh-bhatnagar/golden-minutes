"""Index app/knowledge/*.md into the configured vector store (idempotent).

    python -m scripts.ingest_knowledge            # uses VECTOR_BACKEND / QDRANT_URL
    QDRANT_RECREATE=1 python -m scripts.ingest_knowledge   # after changing the embedding model
"""
from app.retrieval.service import KNOWLEDGE_DIR, build_retriever


def main() -> None:
    retriever = build_retriever(index=True)
    print(f"Indexed {retriever.store.count()} chunks from {KNOWLEDGE_DIR}")


if __name__ == "__main__":
    main()
