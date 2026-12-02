"""Embedders. All expose `dim` and `embed(texts) -> list[list[float]]`."""
import math
import os
import re
import zlib

_SPLIT = re.compile(r"[\s,.;:!?।\-\"'()/]+")

# Tiny English/Hindi/Hinglish stopword list so filler words do not dominate similarity.
_STOP = {
    "the", "a", "an", "is", "are", "was", "to", "of", "in", "and", "or", "i", "my", "me",
    "you", "it", "for", "on", "do", "does", "will", "can", "what", "how", "kya", "hai",
    "ka", "ki", "ke", "mera", "meri", "mai", "main", "ko", "se", "me", "ye", "yeh",
    "है", "का", "की", "के", "में", "से", "को", "और", "मैं", "मेरा", "मेरी", "क्या", "यह",
}


def _tokens(text: str) -> list[str]:
    return [t for t in _SPLIT.split(text.lower()) if t and t not in _STOP]


class HashingEmbedder:
    """Deterministic, dependency-free embedder: hashed words plus character trigrams.

    Weaker than a neural model but needs no download, so it keeps unit tests and CI
    fast and offline. Production uses FastEmbedder.
    """

    def __init__(self, dim: int = 1024):
        self.dim = dim

    def _add(self, vec: list[float], key: str, weight: float) -> None:
        vec[zlib.crc32(key.encode("utf-8")) % self.dim] += weight

    def _one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for tok in _tokens(text):
            self._add(vec, "w:" + tok, 1.0)
            padded = f"^{tok}$"
            for i in range(len(padded) - 2):
                self._add(vec, "c:" + padded[i:i + 3], 0.3)
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(t) for t in texts]


class FastEmbedder:
    """Multilingual neural embeddings via fastembed (ONNX, no PyTorch needed)."""

    DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    def __init__(self, model_name: str | None = None):
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name=model_name or self.DEFAULT_MODEL)
        self.dim = len(next(iter(self._model.embed(["probe"]))))

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[float(x) for x in v] for v in self._model.embed(texts)]


def make_embedder(name: str | None = None):
    name = (name or os.getenv("EMBEDDER", "hashing")).lower()
    if name == "fastembed":
        return FastEmbedder(os.getenv("EMBED_MODEL") or None)
    if name == "hashing":
        return HashingEmbedder()
    raise ValueError(f"Unknown EMBEDDER: {name!r}")
