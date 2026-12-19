"""The question answering part, kept free of Telegram so it is easy to test."""

from __future__ import annotations

import threading
from pathlib import Path

from docqa.embeddings import Embedder, get_embedder
from docqa.llm import Answerer, get_answerer
from docqa.pipeline import Answer, IngestReport, ask, ingest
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
        # Questions run in worker threads while an upload may be indexing.
        self._lock = threading.Lock()

    @classmethod
    def open(cls, index: Path, embedder: str, llm: str, top_k: int = 4) -> QAService:
        emb = get_embedder(embedder)
        store = VectorStore(index, emb.name, emb.dim)
        return cls(store, emb, get_answerer(llm), top_k=top_k)

    def is_empty(self) -> bool:
        with self._lock:
            return self.store.count() == 0

    def stats(self) -> tuple[int, list[str]]:
        """Number of indexed chunks and the sorted list of indexed files."""
        with self._lock:
            return self.store.count(), self.store.sources()

    def ask(self, question: str) -> Answer:
        with self._lock:
            return ask(question, self.store, self.embedder, self.answerer, top_k=self.top_k)

    def add_file(self, path: Path) -> IngestReport:
        """Index one file, replacing any earlier version of it."""
        with self._lock:
            return ingest(path, self.store, self.embedder, force=True)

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


def format_stats(chunks: int, sources: list[str], max_files: int = 30) -> str:
    if not sources:
        return "No documents are indexed yet."
    lines = [f"Indexed files: {len(sources)}", f"Chunks: {chunks}", ""]
    lines.extend(f"- {Path(source).name}" for source in sources[:max_files])
    if len(sources) > max_files:
        lines.append(f"...and {len(sources) - max_files} more")
    return "\n".join(lines)


TELEGRAM_LIMIT = 4096


def split_message(text: str, limit: int = TELEGRAM_LIMIT) -> list[str]:
    """Split ``text`` into pieces Telegram accepts, breaking at paragraphs, then lines,
    then spaces, and only cutting a word when nothing else fits."""
    if limit < 1:
        raise ValueError("limit must be positive")
    pieces: list[str] = []
    rest = text.strip()
    while len(rest) > limit:
        window = rest[: limit + 1]
        cut = -1
        for sep in ("\n\n", "\n", " "):
            cut = window.rfind(sep)
            if cut > 0:
                break
        if cut <= 0:
            cut = limit
        pieces.append(rest[:cut].rstrip())
        rest = rest[cut:].lstrip()
    if rest:
        pieces.append(rest)
    return pieces
