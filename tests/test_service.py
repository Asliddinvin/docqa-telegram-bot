from docqa.pipeline import Answer
from docqa.store import Hit

from docqa_bot.service import format_answer, format_stats, split_message


def test_service_finds_the_right_document(service):
    answer = service.ask("When is the office open on Saturday?")
    assert answer.hits[0].source.endswith("office-hours.md")
    assert "10:00" in answer.text


def test_empty_service_reports_empty(empty_service, service):
    assert empty_service.is_empty()
    assert not service.is_empty()


def test_format_answer_lists_each_file_once():
    hits = [
        Hit(source="/data/docs/parking.md", index=0, text="a", score=0.9),
        Hit(source="/data/docs/parking.md", index=1, text="b", score=0.8),
        Hit(source="/data/docs/office-hours.md", index=0, text="c", score=0.5),
    ]
    text = format_answer(Answer(text="Visitors can park for two hours.", hits=hits))
    assert text == (
        "Visitors can park for two hours.\n\nSources:\n[1] parking.md\n[2] office-hours.md"
    )


def test_format_answer_without_text_or_hits():
    assert format_answer(Answer(text="  ", hits=[])) == (
        "I could not find an answer in the documents."
    )


def test_short_message_is_one_piece():
    assert split_message("Hello") == ["Hello"]


def test_split_prefers_paragraph_breaks():
    text = "a" * 30 + "\n\n" + "b" * 30
    assert split_message(text, limit=40) == ["a" * 30, "b" * 30]


def test_split_falls_back_to_spaces_then_hard_cut():
    words = "word " * 20
    pieces = split_message(words, limit=12)
    assert all(len(p) <= 12 for p in pieces)
    assert " ".join(pieces).split() == words.split()
    assert split_message("x" * 25, limit=10) == ["x" * 10, "x" * 10, "x" * 5]


def test_split_respects_telegram_limit():
    text = "\n".join(f"line {i} " + "z" * 90 for i in range(200))
    pieces = split_message(text)
    assert len(pieces) > 1
    assert all(len(p) <= 4096 for p in pieces)


def test_stats_lists_indexed_files(service):
    chunks, sources = service.stats()
    assert chunks >= 2
    assert [s.rsplit("/", 1)[-1] for s in sources] == ["office-hours.md", "parking.md"]


def test_format_stats_caps_long_lists():
    text = format_stats(50, [f"/d/file{i}.md" for i in range(5)], max_files=3)
    assert text.splitlines() == [
        "Indexed files: 5",
        "Chunks: 50",
        "",
        "- file0.md",
        "- file1.md",
        "- file2.md",
        "...and 2 more",
    ]
    assert format_stats(0, []) == "No documents are indexed yet."
