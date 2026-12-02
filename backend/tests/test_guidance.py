import importlib.util
import unittest

HAVE = importlib.util.find_spec("groq") is not None
if HAVE:
    from app.agent.guidance import FALLBACK, answer_guidance
from app.retrieval.embedders import HashingEmbedder
from app.retrieval.ingest import load_chunks
from app.retrieval.retriever import Retriever
from app.retrieval.service import KNOWLEDGE_DIR
from app.retrieval.stores import InMemoryStore


def retriever(min_score=0.0):
    emb = HashingEmbedder()
    r = Retriever(emb, InMemoryStore(emb.dim), min_score=min_score)
    r.index(load_chunks(KNOWLEDGE_DIR))
    return r


@unittest.skipUnless(HAVE, "groq not installed")
class Guidance(unittest.IsolatedAsyncioTestCase):
    async def test_answer_uses_retrieved_passages_and_cites_sources(self):
        seen = {}

        async def fake(question, language, chunks):
            seen["titles"] = [c.title for c in chunks]
            return "  Nobody can promise that, but reporting fast helps.  "

        ans = await answer_guidance("will I get my money back", "en", retriever(), generate=fake)
        self.assertTrue(ans.grounded)
        self.assertEqual(ans.text, "Nobody can promise that, but reporting fast helps.")
        self.assertIn("Can the money be recovered", seen["titles"])
        self.assertTrue(all(s["source"] for s in ans.sources))

    async def test_nothing_relevant_gives_fallback_without_calling_the_model(self):
        async def boom(*a):
            raise AssertionError("model must not be called")

        ans = await answer_guidance("cricket score", "en", retriever(min_score=0.99), generate=boom)
        self.assertFalse(ans.grounded)
        self.assertEqual(ans.text, FALLBACK["en"])
        self.assertEqual(ans.sources, [])

    async def test_model_failure_gives_fallback_in_the_callers_language(self):
        async def fail(*a):
            raise RuntimeError("rate limited")

        ans = await answer_guidance("kya paisa wapas milega", "hinglish", retriever(), generate=fail)
        self.assertFalse(ans.grounded)
        self.assertEqual(ans.text, FALLBACK["hinglish"])

    async def test_vector_store_failure_gives_fallback(self):
        class Broken:
            def search(self, *a, **k):
                raise ConnectionError("qdrant unreachable")

        ans = await answer_guidance("will I get my money back", "en", Broken())
        self.assertFalse(ans.grounded)
        self.assertEqual(ans.text, FALLBACK["en"])

    async def test_secrets_in_model_output_are_redacted(self):
        async def leaky(question, language, chunks):
            return "Your otp is 482913, keep it safe."

        ans = await answer_guidance("will I get my money back", "en", retriever(), generate=leaky)
        self.assertNotIn("482913", ans.text)


if __name__ == "__main__":
    unittest.main()
