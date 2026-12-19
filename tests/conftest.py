from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from docqa.embeddings import HashingEmbedder
from docqa.llm import ExtractiveAnswerer
from docqa.pipeline import ingest
from docqa.store import VectorStore

from docqa_bot.service import QAService

DOCS = Path(__file__).parent / "docs"


@pytest.fixture()
def service():
    emb = HashingEmbedder()
    store = VectorStore(None, emb.name, emb.dim)
    ingest(DOCS, store, emb)
    svc = QAService(store, emb, ExtractiveAnswerer())
    yield svc
    svc.close()


@pytest.fixture()
def empty_service():
    emb = HashingEmbedder()
    svc = QAService(VectorStore(None, emb.name, emb.dim), emb, ExtractiveAnswerer())
    yield svc
    svc.close()


def make_update(text: str, user_id: int = 1):
    message = SimpleNamespace(text=text, reply_text=AsyncMock())
    user = SimpleNamespace(id=user_id)
    return SimpleNamespace(effective_message=message, effective_user=user)


def make_context(service, **bot_data):
    return SimpleNamespace(application=SimpleNamespace(bot_data={"service": service, **bot_data}))
