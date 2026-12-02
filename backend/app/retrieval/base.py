from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    """One retrievable passage of curated guidance."""

    id: str
    text: str
    title: str
    category: str
    source: str
    reviewed: str = ""
    keywords: str = ""

    def index_text(self) -> str:
        """What gets embedded: title and keywords help short, spoken-style queries match."""
        return f"{self.title}. {self.keywords}. {self.text}"


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
