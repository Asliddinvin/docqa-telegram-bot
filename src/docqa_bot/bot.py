"""Telegram handlers."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from docqa.loaders import supported_suffixes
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
ADMINS_ONLY = "Only the bot's admins can add documents."
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # Telegram bots can download files up to 20 MB.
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


async def receive_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Save a document sent by an admin and index it straight away."""
    message = update.effective_message
    admins: frozenset[int] = context.application.bot_data.get("admin_user_ids", frozenset())
    user = update.effective_user
    if user is None or user.id not in admins:
        await message.reply_text(ADMINS_ONLY)
        return
    document = message.document
    name = Path(document.file_name or "").name
    suffix = Path(name).suffix.lower()
    if not name or suffix not in supported_suffixes():
        kinds = ", ".join(sorted(supported_suffixes()))
        await message.reply_text(f"I can only index these file types: {kinds}")
        return
    if document.file_size and document.file_size > MAX_UPLOAD_BYTES:
        await message.reply_text("That file is over 20 MB, which Telegram won't let bots download.")
        return
    docs_dir: Path = context.application.bot_data["docs_dir"]
    docs_dir.mkdir(parents=True, exist_ok=True)
    target = docs_dir / name
    try:
        telegram_file = await context.bot.get_file(document.file_id)
        await telegram_file.download_to_drive(target)
        report = await asyncio.to_thread(_service(context).add_file, target)
    except Exception:
        log.exception("Failed to add %s", name)
        await message.reply_text(f"Sorry, I couldn't add {name}.")
        return
    if report.files:
        await message.reply_text(f"Added {name}: {report.chunks} chunk(s) indexed.")
    else:
        await message.reply_text(f"{name} has no text I can read, so nothing was indexed.")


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
    token: str,
    service: QAService,
    allowed_user_ids: frozenset[int] = frozenset(),
    admin_user_ids: frozenset[int] = frozenset(),
    docs_dir: Path = Path("documents"),
) -> Application:
    app = Application.builder().token(token).build()
    app.bot_data["service"] = service
    # Admins can always ask questions, even when an allow list is set.
    app.bot_data["allowed_user_ids"] = (
        allowed_user_ids | admin_user_ids if allowed_user_ids else allowed_user_ids
    )
    app.bot_data["admin_user_ids"] = admin_user_ids
    app.bot_data["docs_dir"] = docs_dir
    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(MessageHandler(filters.Document.ALL, receive_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_question))
    return app
