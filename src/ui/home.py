import flet as ft

import theme
from services.reminders import NullScheduler, sync_note
from ui.components import note_card, note_row, tag_chip


def _label(text: str) -> ft.Text:
    return ft.Text(text.upper(), size=13, weight=ft.FontWeight.W_600, color=theme.MUTED)


class HomeView:
    """Home screen: search, tag chips, pinned notes, recent notes, capture buttons."""

    def __init__(self, page, repo, on_open_note, on_new_note, on_voice, on_settings,
                 scheduler=None):
        self.page = page
        self.repo = repo
        self.scheduler = scheduler or NullScheduler()
        self.on_open_note = on_open_note
        self.on_new_note = on_new_note
        self.on_voice = on_voice
        self.on_settings = on_settings
        self.query = ""
        self.tag: str | None = None
        self.mounted = False  # set True after the view is added to the page

        self.search = ft.TextField(
            hint_text="Search notes and tags",
            prefix_icon=ft.Icons.SEARCH,
            filled=True,
            bgcolor=theme.CARD,
            border_color=theme.BORDER,
            border_radius=24,
            content_padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            on_change=self._on_search,
        )
        self.chips = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
        self.pinned_label = _label("Pinned")
        self.pinned_row = ft.Row(spacing=12, scroll=ft.ScrollMode.AUTO)
        self.recent_label = _label("Recent")
        self.recent_col = ft.Column(spacing=8)
        self.empty = ft.Text("", size=15, color=theme.MUTED, text_align=ft.TextAlign.CENTER)

        content = ft.Column(
            expand=True,
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                self.pinned_label, self.pinned_row,
                self.recent_label, self.recent_col,
                self.empty,
                ft.Container(height=110),  # room under the floating buttons
            ],
        )
        header = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text("Notes", size=30, weight=ft.FontWeight.BOLD, color=theme.INK),
                ft.IconButton(ft.Icons.TUNE, tooltip="Settings", bgcolor=theme.CARD,
                              icon_color=theme.INK, on_click=lambda e: self.on_settings()),
            ],
        )
        body = ft.Container(
            expand=True,
            padding=ft.Padding.only(left=20, right=20, top=12),
            content=ft.Column(expand=True, spacing=16,
                              controls=[header, self.search, self.chips, content]),
        )
        self.root = ft.Stack(
            expand=True,
            controls=[
                body,
                ft.Container(
                    right=28, bottom=108, width=48, height=48, border_radius=24,
                    bgcolor=theme.CARD, border=ft.Border.all(1, theme.BORDER),
                    alignment=ft.Alignment.CENTER, tooltip="New note",
                    on_click=lambda e: self.on_new_note(),
                    content=ft.Icon(ft.Icons.ADD, color=theme.INK),
                ),
                ft.Container(
                    right=20, bottom=32, width=64, height=64, border_radius=32,
                    bgcolor=theme.ACCENT, alignment=ft.Alignment.CENTER,
                    tooltip="Record voice note",
                    on_click=lambda e: self.on_voice(),
                    content=ft.Icon(ft.Icons.MIC, color=theme.ON_ACCENT, size=28),
                ),
            ],
        )

    # ---------- behaviour ----------
    def _on_search(self, e) -> None:
        self.query = (e.control.value or "").strip()
        self.refresh()

    def _select_tag(self, tag: str | None) -> None:
        self.tag = tag
        self.refresh()

    def _show_actions(self, note) -> None:
        sheet = ft.BottomSheet(
            content=ft.Column(
                tight=True,
                controls=[
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.PUSH_PIN_OUTLINED),
                        title=ft.Text("Unpin" if note.pinned else "Pin to top"),
                        on_click=lambda e: self._toggle_pin(note),
                    ),
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.DELETE_OUTLINE),
                        title=ft.Text("Move to trash"),
                        on_click=lambda e: self._trash(note),
                    ),
                ],
            ),
        )
        self.page.show_dialog(sheet)

    def _toggle_pin(self, note) -> None:
        self.page.pop_dialog()
        self.repo.update_note(note.id, pinned=not note.pinned)
        self.refresh()

    def _trash(self, note) -> None:
        self.page.pop_dialog()
        self.repo.trash_note(note.id)
        self.scheduler.cancel(note.id)
        self.refresh()
        self.page.show_dialog(ft.SnackBar(
            content=ft.Text("Moved to trash"),
            action=ft.SnackBarAction(label="Undo", on_click=lambda e: self._undo(note.id)),
        ))

    def _undo(self, note_id: int) -> None:
        self.repo.restore_note(note_id)
        sync_note(self.scheduler, self.repo.get_note(note_id))
        self.refresh()

    # ---------- rendering ----------
    def refresh(self) -> None:
        tags = self.repo.list_tags()
        if self.tag not in tags:
            self.tag = None
        notes = self.repo.list_notes(query=self.query or None, tag=self.tag)
        pinned = [n for n in notes if n.pinned]
        recent = [n for n in notes if not n.pinned]

        self.chips.controls = [tag_chip("All", self.tag is None, lambda e: self._select_tag(None))]
        self.chips.controls += [
            tag_chip(t, t == self.tag, lambda e, t=t: self._select_tag(t)) for t in tags
        ]
        self.pinned_row.controls = [
            note_card(n, lambda e, n=n: self.on_open_note(n),
                      lambda e, n=n: self._show_actions(n)) for n in pinned
        ]
        self.recent_col.controls = [
            note_row(n, lambda e, n=n: self.on_open_note(n),
                     lambda e, n=n: self._show_actions(n)) for n in recent
        ]
        self.pinned_label.visible = self.pinned_row.visible = bool(pinned)
        self.recent_label.visible = bool(recent) and bool(pinned)
        self.recent_col.visible = bool(recent)
        if notes:
            self.empty.value = ""
            self.empty.visible = False
        else:
            self.empty.visible = True
            self.empty.value = (
                "No notes match your search." if self.query or self.tag
                else "No notes yet.\nTap + to write one or the mic to speak."
            )
        if self.mounted:
            self.root.update()