"""Load curated Markdown guidance into chunks.

Each file starts with a small front-matter block:

    ---
    title: ...
    category: helpline | process | refund | safety | bank | about
    source: https://official-source
    reviewed: 2026-11-30
    keywords: extra words callers might use, including Hindi and Hinglish
    ---
    Body text. Optional "## " headings split it into separate chunks.
"""
import re
from pathlib import Path

from app.retrieval.base import Chunk


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text

    meta: dict[str, str] = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip().lower()] = value.strip()
    return meta, text[end + 4:].strip()


def chunk_document(stem: str, meta: dict[str, str], body: str) -> list[Chunk]:
    parts = [p.strip() for p in re.split(r"^## .*$", body, flags=re.MULTILINE) if p.strip()]
    common = dict(
        title=meta.get("title", stem),
        category=meta.get("category", "general"),
        source=meta.get("source", ""),
        reviewed=meta.get("reviewed", ""),
        keywords=meta.get("keywords", ""),
    )
    return [Chunk(id=f"{stem}#{i}", text=part, **common) for i, part in enumerate(parts)]


def load_chunks(directory: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(directory).glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        chunks += chunk_document(path.stem, meta, body)
    return chunks
