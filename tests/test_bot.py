import asyncio

from conftest import make_context, make_update
from docqa.pipeline import Answer

from docqa_bot.bot import (
    EMPTY_INDEX,
    NOT_ALLOWED,
    WELCOME,
    answer_question,
    build_application,
    start,
    stats,
)


def run(coro):
    return asyncio.run(coro)


def test_start_sends_welcome(service):
    update = make_update("/start")
    run(start(update, make_context(service)))
    update.effective_message.reply_text.assert_awaited_once_with(WELCOME)


def test_question_gets_answer_with_sources(service):
    update = make_update("Where do visitors park?")
    run(answer_question(update, make_context(service)))
    reply = update.effective_message.reply_text.await_args.args[0]
    assert "two hours" in reply
    assert "[1] parking.md" in reply


def test_empty_index_is_explained(empty_service):
    update = make_update("Anything?")
    run(answer_question(update, make_context(empty_service)))
    update.effective_message.reply_text.assert_awaited_once_with(EMPTY_INDEX)


def test_blank_message_is_ignored(service):
    update = make_update("   ")
    run(answer_question(update, make_context(service)))
    update.effective_message.reply_text.assert_not_awaited()


def test_errors_get_a_friendly_reply(service, monkeypatch):
    def boom(question):
        raise RuntimeError("network down")

    monkeypatch.setattr(service, "ask", boom)
    update = make_update("Where do visitors park?")
    run(answer_question(update, make_context(service)))
    assert "went wrong" in update.effective_message.reply_text.await_args.args[0]


def test_build_application_registers_handlers(service):
    app = build_application("123:ABC", service)
    assert app.bot_data["service"] is service
    assert len(app.handlers[0]) == 3


def test_long_answer_is_sent_in_pieces(service, monkeypatch):
    monkeypatch.setattr(service, "ask", lambda q: Answer(text="para. " * 1500, hits=[]))
    update = make_update("Tell me everything")
    run(answer_question(update, make_context(service)))
    calls = update.effective_message.reply_text.await_args_list
    assert len(calls) > 1
    assert all(len(c.args[0]) <= 4096 for c in calls)


def test_allowed_user_gets_an_answer(service):
    update = make_update("Where do visitors park?", user_id=111)
    run(answer_question(update, make_context(service, allowed_user_ids=frozenset({111}))))
    assert "two hours" in update.effective_message.reply_text.await_args.args[0]


def test_other_users_are_refused_with_their_id(service, monkeypatch):
    monkeypatch.setattr(service, "ask", lambda q: (_ for _ in ()).throw(AssertionError))
    update = make_update("Where do visitors park?", user_id=999)
    run(answer_question(update, make_context(service, allowed_user_ids=frozenset({111}))))
    update.effective_message.reply_text.assert_awaited_once_with(NOT_ALLOWED.format(user_id=999))


def test_start_is_also_restricted(service):
    update = make_update("/start", user_id=999)
    run(start(update, make_context(service, allowed_user_ids=frozenset({111}))))
    assert "private" in update.effective_message.reply_text.await_args.args[0]


def test_stats_command_lists_files(service):
    update = make_update("/stats")
    run(stats(update, make_context(service)))
    reply = update.effective_message.reply_text.await_args.args[0]
    assert "Indexed files: 2" in reply
    assert "- parking.md" in reply
