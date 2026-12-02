import unittest

from app.retrieval.base import Chunk
from app.retrieval.embedders import HashingEmbedder, make_embedder
from app.retrieval.ingest import chunk_document, load_chunks, parse_front_matter
from app.retrieval.retriever import Retriever
from app.retrieval.service import KNOWLEDGE_DIR
from app.retrieval.stores import InMemoryStore


def make_retriever(min_score=0.0):
    emb = HashingEmbedder()
    r = Retriever(emb, InMemoryStore(emb.dim), min_score=min_score)
    r.index(load_chunks(KNOWLEDGE_DIR))
    return r


class Embedder(unittest.TestCase):
    def test_deterministic_and_normalised(self):
        e = HashingEmbedder(dim=128)
        a, b = e.embed(["refund kab milega"]), e.embed(["refund kab milega"])
        self.assertEqual(a, b)
        self.assertAlmostEqual(sum(x * x for x in a[0]), 1.0, places=6)

    def test_unknown_embedder_rejected(self):
        with self.assertRaises(ValueError):
            make_embedder("nope")


class Ingest(unittest.TestCase):
    def test_front_matter(self):
        meta, body = parse_front_matter("---\ntitle: T\ncategory: c\n---\nBody here")
        self.assertEqual(meta, {"title": "T", "category": "c"})
        self.assertEqual(body, "Body here")

    def test_headings_split_chunks(self):
        chunks = chunk_document("doc", {"title": "T"}, "## A\nfirst\n\n## B\nsecond")
        self.assertEqual([c.id for c in chunks], ["doc#0", "doc#1"])
        self.assertEqual(chunks[1].text, "second")

    def test_every_knowledge_file_has_source_review_date_and_category(self):
        chunks = load_chunks(KNOWLEDGE_DIR)
        self.assertGreaterEqual(len(chunks), 10)
        for c in chunks:
            with self.subTest(c.id):
                self.assertTrue(c.source and c.reviewed and c.category and c.title)


class Search(unittest.TestCase):
    def test_right_passage_comes_first(self):
        r = make_retriever()
        cases = {
            "Which number should I call to report online fraud?": "helpline-1930",
            "will I get my money back": "recovery-not-guaranteed",
            "how do I block my card": "block-card-upi",
        }
        for question, stem in cases.items():
            with self.subTest(question):
                self.assertEqual(r.search(question, k=1)[0].chunk.id.split("#")[0], stem)

    def test_category_filter(self):
        r = make_retriever()
        hits = r.search("what should I do", k=10, category="safety")
        self.assertTrue(hits)
        self.assertTrue(all(h.chunk.category == "safety" for h in hits))

    def test_threshold_and_empty_query(self):
        r = make_retriever(min_score=0.99)
        self.assertEqual(r.search("completely unrelated cricket score"), [])
        self.assertEqual(make_retriever().search("   "), [])

    def test_reindexing_does_not_duplicate(self):
        emb = HashingEmbedder()
        store = InMemoryStore(emb.dim)
        r = Retriever(emb, store)
        chunks = [Chunk("x#0", "text", "t", "c", "s")]
        r.index(chunks)
        r.index(chunks)
        self.assertEqual(store.count(), 1)


if __name__ == "__main__":
    unittest.main()
