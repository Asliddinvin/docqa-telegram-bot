import asyncio
from types import SimpleNamespace

from conftest import make_document_update

from docqa_bot.bot import ADMINS_ONLY, build_application, receive_document


def context_for(service, bot, docs_dir, admins=frozenset({1})):
    bot_data = {"service": service, "admin_user_ids": admins, "docs_dir": docs_dir}
    return SimpleNamespace(application=SimpleNamespace(bot_data=bot_data), bot=bot)


def last_reply(update):
    return update.effective_message.reply_text.await_args.args[0]


def test_admin_upload_is_saved_and_searchable(service, tmp_path):
    update, bot = make_document_update("canteen.md", b"The canteen serves plov on Thursdays.")
    asyncio.run(receive_document(update, context_for(service, bot, tmp_path / "docs")))
    assert (tmp_path / "docs" / "canteen.md").read_bytes().startswith(b"The canteen")
    assert last_reply(update).startswith("Added canteen.md: 1 chunk(s)")
    assert service.ask("What does the canteen serve?").hits[0].source.endswith("canteen.md")


def test_non_admin_cannot_upload(service, tmp_path):
    update, bot = make_document_update("x.md", b"text", user_id=2)
    asyncio.run(receive_document(update, context_for(service, bot, tmp_path)))
    update.effective_message.reply_text.assert_awaited_once_with(ADMINS_ONLY)
    bot.get_file.assert_not_awaited()


def test_unsupported_type_is_refused(service, tmp_path):
    update, bot = make_document_update("photo.jpg", b"\xff\xd8")
    asyncio.run(receive_document(update, context_for(service, bot, tmp_path)))
    assert "only index these file types" in last_reply(update)
    bot.get_file.assert_not_awaited()


def test_too_large_file_is_refused(service, tmp_path):
    update, bot = make_document_update("big.md", b"x", size=25 * 1024 * 1024)
    asyncio.run(receive_document(update, context_for(service, bot, tmp_path)))
    assert "over 20 MB" in last_reply(update)


def test_path_in_file_name_is_stripped(service, tmp_path):
    update, bot = make_document_update("../../evil.md", b"Harmless text about parking fines.")
    asyncio.run(receive_document(update, context_for(service, bot, tmp_path / "docs")))
    assert (tmp_path / "docs" / "evil.md").exists()
    assert not (tmp_path / "evil.md").exists()


def test_empty_file_reports_nothing_indexed(service, tmp_path):
    update, bot = make_document_update("blank.txt", b"   ")
    asyncio.run(receive_document(update, context_for(service, bot, tmp_path)))
    assert "no text" in last_reply(update)


def test_admins_are_added_to_allow_list(service):
    app = build_application(
        "1:A", service, allowed_user_ids=frozenset({5}), admin_user_ids=frozenset({9})
    )
    assert app.bot_data["allowed_user_ids"] == frozenset({5, 9})
    open_app = build_application("1:A", service, admin_user_ids=frozenset({9}))
    assert open_app.bot_data["allowed_user_ids"] == frozenset()
