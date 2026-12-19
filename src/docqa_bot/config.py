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
        )
