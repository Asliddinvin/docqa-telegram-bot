"""Telegram handlers."""

from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .service import QAService, format_answer, split_message

log = logging.getLogger(__name__)

WELCOME = (
    "Hi! Ask me a question about the documents I have indexed, "
    "and I will answer with the files I used.\n\n"
    "Salom! Hujjatlar bo'yicha savol bering, men manbalari bilan javob beraman."
)
EMPTY_INDEX = "No documents are indexed yet. Run `docqa ingest <folder>` on the server first."


def _service(context: ContextTypes.DEFAULT_TYPE) -> QAService:
    return context.application.bot_data["service"]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(WELCOME)


async def answer_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    question = (message.text or "").strip()
    if not question:
        return
    service = _service(context)
    if service.is_empty():
        await message.reply_text(EMPTY_INDEX)
        return
    try:
        # Embedding and the LLM call are blocking, so keep them off the event loop.
        answer = await asyncio.to_thread(service.ask, question)
    except Exception:
        log.exception("Failed to answer %r", question)
        await message.reply_text("Sorry, something went wrong while answering. Try again later.")
        return
    for piece in split_message(format_answer(answer)):
        await message.reply_text(piece)


def build_application(token: str, service: QAService) -> Application:
    app = Application.builder().token(token).build()
    app.bot_data["service"] = service
    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_question))
    return app
