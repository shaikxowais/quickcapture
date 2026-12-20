"""SQLite storage for QuickCapture. Plain sqlite3, no UI dependencies."""
import os
import sqlite3
import time
from pathlib import Path

from models import ChecklistItem, Note

SCHEMA_VERSION = 3
SEP = "\x1f"  # separator for group_concat of tag names


def default_db_path() -> Path:
    # On Android, Flet exposes a private app data folder via this variable.
    base = os.getenv("FLET_APP_STORAGE_DATA") or str(Path.home() / ".quickcapture")
    folder = Path(base)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "notes.db"


def _now() -> int:
    return int(time.time() * 1000)


class NoteRepo:
    def __init__(self, path: str | Path | None = None):
        self.conn = sqlite3.connect(str(path or default_db_path()))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    # ---------- schema ----------
    def _migrate(self) -> None:
        version = self.conn.execute("PRAGMA user_version").fetchone()[0]
        if version < 1:
            self.conn.executescript(
                """
                CREATE TABLE notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL DEFAULT '',
                    body TEXT NOT NULL DEFAULT '',
                    color TEXT NOT NULL DEFAULT 'default',
                    pinned INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    deleted_at INTEGER
                );
                CREATE TABLE tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE
                );
                CREATE TABLE note_tags (
                    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
                    PRIMARY KEY (note_id, tag_id)
                );
                CREATE TABLE items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                    text TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0,
                    position INTEGER NOT NULL
                );
                CREATE INDEX idx_notes_updated ON notes(updated_at DESC);
                CREATE INDEX idx_items_note ON items(note_id, position);
                PRAGMA user_version = 1;
                """
            )
            self.conn.commit()
        if version < 2:
            self.conn.executescript(
                "ALTER TABLE notes ADD COLUMN remind_at INTEGER; PRAGMA user_version = 2;"
            )
            self.conn.commit()
        if version < 3:
            self.conn.executescript(
                "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
                "PRAGMA user_version = 3;"
            )
            self.conn.commit()

    # ---------- settings ----------
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        self.conn.commit()

    # ---------- create / read ----------
    def create_note(self, title="", body="", color="default", tags=None) -> Note:
        now = _now()
        cur = self.conn.execute(
            "INSERT INTO notes (title, body, color, created_at, updated_at) VALUES (?,?,?,?,?)",
            (title, body, color, now, now),
        )
        note_id = cur.lastrowid
        if tags:
            self._set_tags(note_id, tags)
        self.conn.commit()
        return self.get_note(note_id)

    def get_note(self, note_id: int) -> Note | None:
        row = self.conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        if row is None:
            return None
        note = self._row_to_note(row, self._tags_for(note_id))
        note.items = [
            ChecklistItem(r["text"], bool(r["done"]), r["id"])
            for r in self.conn.execute(
                "SELECT * FROM items WHERE note_id=? ORDER BY position", (note_id,)
            )
        ]
        return note

    def list_notes(self, query: str | None = None, tag: str | None = None,
                   trash: bool = False) -> list[Note]:
        sql = (
            "SELECT n.*, (SELECT group_concat(t.name, char(31)) FROM note_tags nt "
            "JOIN tags t ON t.id = nt.tag_id WHERE nt.note_id = n.id) AS tag_names "
            "FROM notes n WHERE n.deleted_at IS " + ("NOT NULL" if trash else "NULL")
        )
        args: list = []
        if query:
            like = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            sql += (
                " AND (n.title LIKE ? ESCAPE '\\' OR n.body LIKE ? ESCAPE '\\'"
                " OR EXISTS (SELECT 1 FROM items i WHERE i.note_id = n.id AND i.text LIKE ? ESCAPE '\\'))"
            )
            args += [like, like, like]
        if tag:
            sql += (
                " AND EXISTS (SELECT 1 FROM note_tags nt JOIN tags t ON t.id = nt.tag_id"
                " WHERE nt.note_id = n.id AND t.name = ?)"
            )
            args.append(tag)
        sql += " ORDER BY n.pinned DESC, n.updated_at DESC"
        notes = []
        for r in self.conn.execute(sql, args):
            names = r["tag_names"].split(SEP) if r["tag_names"] else []
            notes.append(self._row_to_note(r, names))
        return notes

    def list_tags(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT t.name FROM tags t JOIN note_tags nt ON nt.tag_id = t.id "
            "JOIN notes n ON n.id = nt.note_id WHERE n.deleted_at IS NULL ORDER BY t.name"
        )
        return [r["name"] for r in rows]

    # ---------- update ----------
    def update_note(self, note_id: int, *, title=None, body=None, color=None,
                    pinned=None, tags=None, items=None) -> Note | None:
        sets, args = [], []
        for col, val in (("title", title), ("body", body), ("color", color)):
            if val is not None:
                sets.append(f"{col}=?")
                args.append(val)
        if pinned is not None:
            sets.append("pinned=?")
            args.append(int(pinned))
        sets.append("updated_at=?")
        args += [_now(), note_id]
        self.conn.execute(f"UPDATE notes SET {', '.join(sets)} WHERE id=?", args)
        if tags is not None:
            self._set_tags(note_id, tags)
        if items is not None:
            self.conn.execute("DELETE FROM items WHERE note_id=?", (note_id,))
            self.conn.executemany(
                "INSERT INTO items (note_id, text, done, position) VALUES (?,?,?,?)",
                [(note_id, it.text, int(it.done), pos) for pos, it in enumerate(items)],
            )
        self.conn.commit()
        return self.get_note(note_id)

    def set_reminder(self, note_id: int, when_ms: int | None) -> Note | None:
        self.conn.execute("UPDATE notes SET remind_at=? WHERE id=?", (when_ms, note_id))
        self.conn.commit()
        return self.get_note(note_id)

    # ---------- trash ----------
    def trash_note(self, note_id: int) -> None:
        self.conn.execute("UPDATE notes SET deleted_at=? WHERE id=?", (_now(), note_id))
        self.conn.commit()

    def restore_note(self, note_id: int) -> None:
        self.conn.execute("UPDATE notes SET deleted_at=NULL WHERE id=?", (note_id,))
        self.conn.commit()

    def delete_forever(self, note_id: int) -> None:
        self.conn.execute("DELETE FROM notes WHERE id=?", (note_id,))
        self.conn.commit()

    def purge_trash(self, older_than_days: int = 30) -> int:
        """Permanently delete notes that have been in the trash for too long."""
        cutoff = _now() - older_than_days * 86_400_000
        cur = self.conn.execute(
            "DELETE FROM notes WHERE deleted_at IS NOT NULL AND deleted_at < ?", (cutoff,))
        self.conn.commit()
        return cur.rowcount

    def trash_count(self) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) FROM notes WHERE deleted_at IS NOT NULL").fetchone()[0]

    def empty_trash(self) -> None:
        self.conn.execute("DELETE FROM notes WHERE deleted_at IS NOT NULL")
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ---------- helpers ----------
    def _set_tags(self, note_id: int, tags: list[str]) -> None:
        self.conn.execute("DELETE FROM note_tags WHERE note_id=?", (note_id,))
        unique = {}
        for t in tags:
            if t.strip():
                unique.setdefault(t.strip().lower(), t.strip())
        for name in unique.values():
            self.conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
            tag_id = self.conn.execute(
                "SELECT id FROM tags WHERE name=?", (name,)
            ).fetchone()["id"]
            self.conn.execute(
                "INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?,?)",
                (note_id, tag_id),
            )

    def _tags_for(self, note_id: int) -> list[str]:
        rows = self.conn.execute(
            "SELECT t.name FROM tags t JOIN note_tags nt ON nt.tag_id = t.id "
            "WHERE nt.note_id=? ORDER BY t.name",
            (note_id,),
        )
        return [r["name"] for r in rows]

    @staticmethod
    def _row_to_note(row, tags: list[str]) -> Note:
        return Note(
            id=row["id"], title=row["title"], body=row["body"], color=row["color"],
            pinned=bool(row["pinned"]), created_at=row["created_at"],
            updated_at=row["updated_at"], deleted_at=row["deleted_at"],
            remind_at=row["remind_at"], tags=sorted(tags),
        )