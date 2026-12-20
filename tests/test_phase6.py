import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
import theme
from db import NoteRepo, _now
from ui.settings import SettingsView
from ui.trash import TrashView


@pytest.fixture
def repo(tmp_path):
    r = NoteRepo(tmp_path / "t.db")
    yield r
    r.close()


def test_settings_roundtrip_and_overwrite(repo):
    assert repo.get_setting("theme", "system") == "system"
    repo.set_setting("theme", "dark")
    repo.set_setting("theme", "light")
    assert repo.get_setting("theme") == "light"


def test_purge_only_old_trash(repo):
    old = repo.create_note("old")
    recent = repo.create_note("recent")
    keep = repo.create_note("keep")
    repo.trash_note(old.id)
    repo.trash_note(recent.id)
    repo.conn.execute("UPDATE notes SET deleted_at=? WHERE id=?",
                      (_now() - 31 * 86_400_000, old.id))
    repo.conn.commit()
    assert repo.purge_trash(30) == 1
    assert repo.get_note(old.id) is None
    assert repo.get_note(recent.id) is not None and repo.get_note(keep.id) is not None
    assert repo.trash_count() == 1


def test_theme_apply_switches_palette():
    theme.apply(True)
    assert theme.DARK_MODE and theme.BG == "#121614" and theme.note_bg("yellow") == "#4A4020"
    theme.apply(False)
    assert not theme.DARK_MODE and theme.BG == "#F7F6F3" and theme.note_bg("yellow") == "#FFF3C4"
    assert theme.note_bg("unknown") == theme.note_bg("default")


def test_settings_view_theme_choice_and_trash_count(repo):
    n = repo.create_note("x")
    repo.trash_note(n.id)
    chosen = []
    view = SettingsView(MagicMock(), repo, on_back=MagicMock(), on_open_trash=MagicMock(),
                        on_theme_change=chosen.append)
    chips = view.root.content.controls[2].content.controls
    assert len(chips) == 3
    chips[2].on_click(None)          # Dark
    assert chosen == ["dark"]


def test_trash_restore_delete_empty(repo):
    sched = MagicMock()
    a, b, c = (repo.create_note(t) for t in "abc")
    for n in (a, b, c):
        repo.trash_note(n.id)
    view = TrashView(MagicMock(), repo, on_back=MagicMock(), scheduler=sched)
    assert len(view.list_col.controls) == 3
    view.restore(a.id)
    assert repo.get_note(a.id).deleted_at is None and len(view.list_col.controls) == 2
    view.delete_forever(b.id)
    assert repo.get_note(b.id) is None
    view.empty_trash()
    assert repo.get_note(c.id) is None and view.info.value == "The trash is empty."
    assert view.empty_btn.visible is False