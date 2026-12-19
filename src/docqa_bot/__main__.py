"""Run the bot: ``docqa-bot`` or ``python -m docqa_bot``."""

from __future__ import annotations

import logging

from .bot import build_application
from .config import Settings
from .service import QAService


def main() -> None:
    logging.basicConfig(
        format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
    )
    settings = Settings.from_env()
    service = QAService.open(settings.index, settings.embedder, settings.llm, settings.top_k)
    try:
        build_application(settings.token, service, settings.allowed_user_ids).run_polling()
    finally:
        service.close()


if __name__ == "__main__":
    main()
