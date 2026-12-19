"""Telegram handlers."""

from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .service import QAService, format_answer, format_stats, split_message

log = logging.getLogger(__name__)

WELCOME = (
    "Hi! Ask me a question about the documents I have indexed, "
    "and I will answer with the files I used. Send /stats to see which files I know.\n\n"
    "Salom! Hujjatlar bo'yicha savol bering, men manbalari bilan javob beraman."
)
NOT_ALLOWED = (
    "Sorry, this bot is private. Your Telegram id is {user_id}; "
    "send it to the bot's admin to get access."
)
EMPTY_INDEX = "No documents are indexed yet. Run `docqa ingest <folder>` on the server first."


def _service(context: ContextTypes.DEFAULT_TYPE) -> QAService:
    return context.application.bot_data["service"]


async def _allowed(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """True if the sender may use the bot. An empty allow list means everyone may."""
    allowed: frozenset[int] = context.application.bot_data.get("allowed_user_ids", frozenset())
    user = update.effective_user
    if not allowed or (user is not None and user.id in allowed):
        return True
    user_id = user.id if user is not None else "unknown"
    log.info("Refused message from user %s", user_id)
    await update.effective_message.reply_text(NOT_ALLOWED.format(user_id=user_id))
    return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _allowed(update, context):
        return
    await update.effective_message.reply_text(WELCOME)


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _allowed(update, context):
        return
    chunks, sources = await asyncio.to_thread(_service(context).stats)
    for piece in split_message(format_stats(chunks, sources)):
        await update.effective_message.reply_text(piece)


async def answer_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    question = (message.text or "").strip()
    if not question:
        return
    if not await _allowed(update, context):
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


def build_application(
    token: str, service: QAService, allowed_user_ids: frozenset[int] = frozenset()
) -> Application:
    app = Application.builder().token(token).build()
    app.bot_data["service"] = service
    app.bot_data["allowed_user_ids"] = allowed_user_ids
    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_question))
    return app
