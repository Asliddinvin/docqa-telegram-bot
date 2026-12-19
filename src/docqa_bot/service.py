"""The question answering part, kept free of Telegram so it is easy to test."""

from __future__ import annotations

from pathlib import Path

from docqa.embeddings import Embedder, get_embedder
from docqa.llm import Answerer, get_answerer
from docqa.pipeline import Answer, ask
from docqa.store import VectorStore


class QAService:
    """Holds one open index and answers questions against it."""

    def __init__(
        self, store: VectorStore, embedder: Embedder, answerer: Answerer, top_k: int = 4
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.answerer = answerer
        self.top_k = top_k

    @classmethod
    def open(cls, index: Path, embedder: str, llm: str, top_k: int = 4) -> QAService:
        emb = get_embedder(embedder)
        store = VectorStore(index, emb.name, emb.dim)
        return cls(store, emb, get_answerer(llm), top_k=top_k)

    def is_empty(self) -> bool:
        return self.store.count() == 0

    def ask(self, question: str) -> Answer:
        return ask(question, self.store, self.embedder, self.answerer, top_k=self.top_k)

    def close(self) -> None:
        self.store.close()


def format_answer(answer: Answer) -> str:
    """Answer text followed by a numbered list of the source files it drew on."""
    lines = [answer.text.strip() or "I could not find an answer in the documents."]
    sources: list[str] = []
    for hit in answer.hits:
        name = Path(hit.source).name
        if name not in sources:
            sources.append(name)
    if sources:
        lines.append("")
        lines.append("Sources:")
        lines.extend(f"[{i}] {name}" for i, name in enumerate(sources, start=1))
    return "\n".join(lines)
