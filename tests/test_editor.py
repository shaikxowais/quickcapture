import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from db import NoteRepo
from ui.editor import EditorView


@pytest.fixture
def setup(tmp_path):
    repo = NoteRepo(tmp_path / "t.db")
    page, back = MagicMock(), MagicMock()
    note = repo.create_note()
    ed = EditorView(page, repo, note.id, on_back=back)
    yield repo, ed, back
    repo.close()


def test_title_body_autosave(setup):
    repo, ed, _ = setup
    ed._save(title="Hello", body="World")
    n = repo.get_note(ed.note.id)
    assert (n.title, n.body) == ("Hello", "World")


def test_checklist_add_toggle_remove(setup):
    repo, ed, _ = setup
    ed._add_item()
    ed.items[0].text = "milk"
    ed._add_item(after=ed.items[0])
    ed.items[1].text = "eggs"
    ed._save_items()
    ed._toggle(ed.items[0], True)
    saved = repo.get_note(ed.note.id).items
    assert [(i.text, i.done) for i in saved] == [("milk", True), ("eggs", False)]
    ed._remove_item(ed.items[0])
    assert [i.text for i in repo.get_note(ed.note.id).items] == ["eggs"]


def test_tags_pin_color(setup):
    repo, ed, _ = setup
    ed.tags.append("Work")
    ed._save(tags=ed.tags)
    ed._toggle_pin()
    ed._save(color="mint")
    n = repo.get_note(ed.note.id)
    assert n.tags == ["Work"] and n.pinned and n.color == "mint"
    ed._remove_tag("Work")
    assert repo.get_note(ed.note.id).tags == []


def test_empty_note_discarded_on_close(setup):
    repo, ed, back = setup
    ed.close()
    assert repo.get_note(ed.note.id) is None
    back.assert_called_once()


def test_close_keeps_note_and_drops_blank_items(setup):
    repo, ed, back = setup
    ed.title.value = "Keep me"
    ed._save(title="Keep me")
    ed._add_item()          # blank item
    ed.close()
    n = repo.get_note(ed.note.id)
    assert n.title == "Keep me" and n.items == []


def test_reminder_flow_and_scheduler(tmp_path):
    from datetime import date, time, timedelta, datetime
    repo = NoteRepo(tmp_path / "r.db")
    sched = MagicMock()
    page = MagicMock()
    note = repo.create_note("Pay bill")
    ed = EditorView(page, repo, note.id, on_back=MagicMock(), scheduler=sched)
    tomorrow = date.today() + timedelta(days=1)
    assert ed.set_reminder(tomorrow, time(9, 0)) is True
    got = repo.get_note(note.id)
    assert got.remind_at == int(datetime(tomorrow.year, tomorrow.month, tomorrow.day, 9, 0).timestamp() * 1000)
    sched.schedule.assert_called_once()
    # past time rejected
    yesterday = date.today() - timedelta(days=1)
    assert ed.set_reminder(yesterday, time(9, 0)) is False
    assert repo.get_note(note.id).remind_at == got.remind_at
    # clearing cancels
    ed._clear_reminder()
    assert repo.get_note(note.id).remind_at is None
    sched.cancel.assert_called_with(note.id)
    # trash cancels, and a reminder-only note is not treated as empty
    ed.set_reminder(tomorrow, time(9, 0))
    assert ed.is_empty() is False
    repo.close()