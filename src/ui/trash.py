import flet as ft

import theme
from services.reminders import NullScheduler, sync_note
from ui.components import fmt_time, preview
from ui.settings import header

RETENTION_DAYS = 30


class TrashView:
    def __init__(self, page, repo, on_back, scheduler=None):
        self.page = page
        self.repo = repo
        self.scheduler = scheduler or NullScheduler()
        self.mounted = False
        self.list_col = ft.Column(spacing=8)
        self.info = ft.Text("", size=14, color=theme.MUTED)
        self.empty_btn = ft.TextButton("Empty trash", on_click=lambda e: self._confirm(
            "Empty trash?", "All notes in the trash will be deleted forever.", self.empty_trash))
        self.root = ft.Container(
            expand=True, bgcolor=theme.BG,
            padding=ft.Padding.only(left=12, right=20, top=4),
            content=ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO, controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                       controls=[header("Trash", on_back), self.empty_btn]),
                ft.Container(padding=ft.Padding.only(left=8), content=self.info),
                ft.Container(padding=ft.Padding.only(left=8), content=self.list_col),
            ]),
        )
        self.refresh()

    # ---------- actions ----------
    def restore(self, note_id: int) -> None:
        self.repo.restore_note(note_id)
        sync_note(self.scheduler, self.repo.get_note(note_id))
        self.refresh()

    def delete_forever(self, note_id: int) -> None:
        self.repo.delete_forever(note_id)
        self.scheduler.cancel(note_id)
        self.refresh()

    def empty_trash(self) -> None:
        for note in self.repo.list_notes(trash=True):
            self.scheduler.cancel(note.id)
        self.repo.empty_trash()
        self.refresh()

    def _confirm(self, title: str, text: str, action) -> None:
        def yes(e):
            self.page.pop_dialog()
            action()
        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text(title), content=ft.Text(text),
            actions=[ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                     ft.TextButton("Delete", on_click=yes)],
        ))

    # ---------- rendering ----------
    def refresh(self) -> None:
        notes = self.repo.list_notes(trash=True)
        self.empty_btn.visible = bool(notes)
        self.info.value = (
            f"Notes in the trash are deleted after {RETENTION_DAYS} days."
            if notes else "The trash is empty."
        )
        self.list_col.controls = [self._row(n) for n in notes]
        if self.mounted:
            self.root.update()

    def _row(self, note) -> ft.Container:
        return ft.Container(
            padding=ft.Padding.only(left=14, right=4, top=6, bottom=6), border_radius=16,
            bgcolor=theme.CARD, border=ft.Border.all(1, theme.BORDER),
            content=ft.Row(controls=[
                ft.Column(expand=True, spacing=2, controls=[
                    ft.Text(note.title or preview(note.body) or "Untitled", size=15,
                            weight=ft.FontWeight.W_600, color=theme.INK, max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(f"Deleted {fmt_time(note.deleted_at)}", size=13, color=theme.MUTED),
                ]),
                ft.IconButton(ft.Icons.RESTORE_FROM_TRASH, tooltip="Restore", icon_color=theme.ACCENT,
                              on_click=lambda e, n=note: self.restore(n.id)),
                ft.IconButton(ft.Icons.DELETE_FOREVER, tooltip="Delete forever", icon_color=theme.MUTED,
                              on_click=lambda e, n=note: self._confirm(
                                  "Delete forever?", "This note can't be recovered.",
                                  lambda: self.delete_forever(n.id))),
            ]),
        )