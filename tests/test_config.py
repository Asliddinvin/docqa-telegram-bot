from pathlib import Path

import pytest

from docqa_bot.config import Settings


def test_defaults():
    s = Settings.from_env({"TELEGRAM_BOT_TOKEN": "123:ABC"})
    assert s == Settings(token="123:ABC", index=Path(".docqa"), embedder="fastembed", llm="claude")


def test_overrides():
    s = Settings.from_env(
        {
            "TELEGRAM_BOT_TOKEN": "t",
            "DOCQA_INDEX": "/data/idx",
            "DOCQA_EMBEDDER": "hashing",
            "DOCQA_LLM": "none",
            "DOCQA_TOP_K": "6",
        }
    )
    assert (s.index, s.embedder, s.llm, s.top_k) == (Path("/data/idx"), "hashing", "none", 6)


def test_missing_token_is_a_clear_error():
    with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
        Settings.from_env({})


def test_bad_llm_value():
    with pytest.raises(ValueError, match="DOCQA_LLM"):
        Settings.from_env({"TELEGRAM_BOT_TOKEN": "t", "DOCQA_LLM": "gpt"})


def test_allowed_user_ids_parsing():
    env = {"TELEGRAM_BOT_TOKEN": "t", "ALLOWED_USER_IDS": "111, 222 333"}
    assert Settings.from_env(env).allowed_user_ids == frozenset({111, 222, 333})
    assert Settings.from_env({"TELEGRAM_BOT_TOKEN": "t"}).allowed_user_ids == frozenset()


def test_bad_user_id_is_a_clear_error():
    with pytest.raises(ValueError, match="ALLOWED_USER_IDS"):
        Settings.from_env({"TELEGRAM_BOT_TOKEN": "t", "ALLOWED_USER_IDS": "111,abc"})


def test_admin_ids_and_docs_dir():
    env = {"TELEGRAM_BOT_TOKEN": "t", "ADMIN_USER_IDS": "7", "DOCQA_DOCS_DIR": "/srv/docs"}
    s = Settings.from_env(env)
    assert s.admin_user_ids == frozenset({7})
    assert s.docs_dir == Path("/srv/docs")
