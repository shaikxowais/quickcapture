import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from db import NoteRepo
from models import ChecklistItem


@pytest.fixture
def repo(tmp_path):
    r = NoteRepo(tmp_path / "test.db")
    yield r
    r.close()


def test_create_and_get(repo):
    n = repo.create_note("Weekend plan", "Groceries", tags=["Personal"])
    got = repo.get_note(n.id)
    assert got.title == "Weekend plan" and got.tags == ["Personal"]


def test_pinned_sorts_first(repo):
    a = repo.create_note("A")
    b = repo.create_note("B")
    repo.update_note(a.id, pinned=True)
    assert [n.title for n in repo.list_notes()] == ["A", "B"]


def test_search_title_body_items_and_wildcards(repo):
    n = repo.create_note("Shop", "milk")
    repo.update_note(n.id, items=[ChecklistItem("eggs")])
    repo.create_note("100% done")
    assert len(repo.list_notes(query="milk")) == 1
    assert len(repo.list_notes(query="eggs")) == 1
    assert [x.title for x in repo.list_notes(query="%")] == ["100% done"]


def test_tag_filter_and_list(repo):
    repo.create_note("A", tags=["Work", "work"])
    repo.create_note("B", tags=["Ideas"])
    assert repo.list_tags() == ["Ideas", "Work"]
    assert [n.title for n in repo.list_notes(tag="Work")] == ["A"]


def test_items_roundtrip_and_order(repo):
    n = repo.create_note("List")
    repo.update_note(n.id, items=[ChecklistItem("one", True), ChecklistItem("two")])
    items = repo.get_note(n.id).items
    assert [(i.text, i.done) for i in items] == [("one", True), ("two", False)]


def test_trash_restore_delete(repo):
    n = repo.create_note("X")
    repo.trash_note(n.id)
    assert repo.list_notes() == [] and len(repo.list_notes(trash=True)) == 1
    repo.restore_note(n.id)
    assert len(repo.list_notes()) == 1
    repo.trash_note(n.id)
    repo.empty_trash()
    assert repo.get_note(n.id) is None


def test_reminder_set_and_clear(repo):
    n = repo.create_note("Call")
    assert repo.set_reminder(n.id, 1_900_000_000_000).remind_at == 1_900_000_000_000
    assert repo.set_reminder(n.id, None).remind_at is None


def test_migration_v1_to_v2(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(
        "CREATE TABLE notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL DEFAULT '',"
        " body TEXT NOT NULL DEFAULT '', color TEXT NOT NULL DEFAULT 'default', pinned INTEGER NOT NULL DEFAULT 0,"
        " created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, deleted_at INTEGER);"
        "CREATE TABLE tags (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE COLLATE NOCASE);"
        "CREATE TABLE note_tags (note_id INTEGER NOT NULL, tag_id INTEGER NOT NULL, PRIMARY KEY (note_id, tag_id));"
        "CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, note_id INTEGER NOT NULL, text TEXT NOT NULL,"
        " done INTEGER NOT NULL DEFAULT 0, position INTEGER NOT NULL);"
        "INSERT INTO notes (title, created_at, updated_at) VALUES ('old note', 1, 1);"
        "PRAGMA user_version = 1;"
    )
    conn.commit()
    conn.close()
    r = NoteRepo(path)
    note = r.list_notes()[0]
    assert note.title == "old note" and note.remind_at is None
    r.close()