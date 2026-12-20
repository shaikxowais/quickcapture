"""Reminder scheduling interface.

The app only talks to this interface. NullScheduler does nothing, so reminders
are saved and shown in the UI on every platform. Phase 5b adds an Android
implementation that fires real notifications.
"""
import time
from typing import Protocol


class ReminderScheduler(Protocol):
    def schedule(self, note_id: int, title: str, body: str, when_ms: int) -> None: ...
    def cancel(self, note_id: int) -> None: ...


class NullScheduler:
    def schedule(self, note_id: int, title: str, body: str, when_ms: int) -> None:
        pass

    def cancel(self, note_id: int) -> None:
        pass


def sync_note(scheduler: ReminderScheduler, note) -> None:
    """Make the scheduler match a note: schedule a future reminder, otherwise cancel."""
    if note is not None and note.deleted_at is None and note.remind_at \
            and note.remind_at > int(time.time() * 1000):
        scheduler.schedule(note.id, note.title or "Reminder", note.body, note.remind_at)
    elif note is not None:
        scheduler.cancel(note.id)