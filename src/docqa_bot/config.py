"""Settings read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    token: str
    index: Path = Path(".docqa")
    embedder: str = "fastembed"
    llm: str = "claude"
    top_k: int = 4
    allowed_user_ids: frozenset[int] = frozenset()
    admin_user_ids: frozenset[int] = frozenset()
    docs_dir: Path = Path("documents")

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        env = dict(os.environ if env is None else env)
        token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            raise ValueError("Set TELEGRAM_BOT_TOKEN (get one from @BotFather).")
        llm = env.get("DOCQA_LLM", "claude")
        if llm not in {"claude", "none"}:
            raise ValueError("DOCQA_LLM must be 'claude' or 'none'.")
        return cls(
            token=token,
            index=Path(env.get("DOCQA_INDEX", ".docqa")),
            embedder=env.get("DOCQA_EMBEDDER", "fastembed"),
            llm=llm,
            top_k=int(env.get("DOCQA_TOP_K", "4")),
            allowed_user_ids=parse_ids(env.get("ALLOWED_USER_IDS", ""), "ALLOWED_USER_IDS"),
            admin_user_ids=parse_ids(env.get("ADMIN_USER_IDS", ""), "ADMIN_USER_IDS"),
            docs_dir=Path(env.get("DOCQA_DOCS_DIR", "documents")),
        )


def parse_ids(value: str, name: str) -> frozenset[int]:
    """Parse a comma or space separated list of Telegram user ids."""
    ids = set()
    for part in value.replace(",", " ").split():
        try:
            ids.add(int(part))
        except ValueError:
            raise ValueError(f"{name} must be numeric Telegram user ids, got {part!r}.") from None
    return frozenset(ids)
