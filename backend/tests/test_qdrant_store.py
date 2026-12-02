import importlib.util
import unittest

from app.retrieval.embedders import HashingEmbedder
from app.retrieval.ingest import load_chunks
from app.retrieval.retriever import Retriever
from app.retrieval.service import KNOWLEDGE_DIR


@unittest.skipUnless(importlib.util.find_spec("qdrant_client"), "qdrant-client not installed")
class QdrantStoreTests(unittest.TestCase):
    def setUp(self):
        from qdrant_client import QdrantClient

        from app.retrieval.qdrant_store import QdrantStore

        emb = HashingEmbedder()
        self.store = QdrantStore(dim=emb.dim, collection="test", client=QdrantClient(":memory:"))
        self.retriever = Retriever(emb, self.store)
        self.retriever.index(load_chunks(KNOWLEDGE_DIR))

    def test_search_and_idempotent_indexing(self):
        count = self.store.count()
        self.retriever.index(load_chunks(KNOWLEDGE_DIR))  # same IDs -> overwritten
        self.assertEqual(self.store.count(), count)

        hit = self.retriever.search("which number do I call for cyber fraud", k=1)[0]
        self.assertEqual(hit.chunk.id.split("#")[0], "helpline-1930")
        self.assertTrue(hit.chunk.source)

    def test_category_filter(self):
        hits = self.retriever.search("what should I do", k=10, category="safety")
        self.assertTrue(hits and all(h.chunk.category == "safety" for h in hits))


if __name__ == "__main__":
    unittest.main()
