from docqa.pipeline import Answer
from docqa.store import Hit

from docqa_bot.service import format_answer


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
