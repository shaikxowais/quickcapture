from datetime import datetime, time as dtime

import flet as ft

import theme
from models import ChecklistItem
from services.reminders import NullScheduler, sync_note
from ui.components import fmt_time, fmt_when


class EditorView:
    """Note editor: title, tags, checklist, body. Saves on every change."""

    def __init__(self, page, repo, note_id: int, on_back, on_deleted=None, scheduler=None):
        self.page = page
        self.repo = repo
        self.note = repo.get_note(note_id)
        self.on_back = on_back
        self.scheduler = scheduler or NullScheduler()
        self.on_deleted = on_deleted or on_back
        self.items: list[ChecklistItem] = list(self.note.items)
        self.tags: list[str] = list(self.note.tags)
        self.mounted = False

        self.title = ft.TextField(
            value=self.note.title, hint_text="Title", border=ft.NoInputBorder(),
            text_style=ft.TextStyle(size=26, weight=ft.FontWeight.BOLD),
            capitalization=ft.TextCapitalization.SENTENCES,
            on_change=lambda e: self._save(title=e.control.value),
        )
        self.meta = ft.Text("", size=13, color=theme.MUTED)
        self.tags_row = ft.Row(spacing=8, wrap=True, run_spacing=8)
        self.items_col = ft.Column(spacing=0)
        self.body = ft.TextField(
            value=self.note.body, hint_text="Write something…", multiline=True,
            min_lines=8, border=ft.NoInputBorder(), text_size=16,
            capitalization=ft.TextCapitalization.SENTENCES,
            on_change=lambda e: self._save(body=e.control.value),
        )
        self.pin_btn = ft.IconButton(on_click=lambda e: self._toggle_pin(), tooltip="Pin")

        header = ft.Row(
            controls=[
                ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", icon_color=theme.INK,
                              on_click=lambda e: self.close()),
                ft.Container(expand=True),
                self.pin_btn,
                ft.IconButton(ft.Icons.NOTIFICATIONS_NONE, tooltip="Remind me",
                              icon_color=theme.INK, on_click=lambda e: self._pick_reminder()),
                ft.IconButton(ft.Icons.PALETTE_OUTLINED, tooltip="Color",
                              icon_color=theme.INK, on_click=lambda e: self._pick_color()),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Move to trash",
                              icon_color=theme.INK, on_click=lambda e: self._trash()),
            ]
        )
        self.root = ft.Container(
            expand=True,
            bgcolor=self._bg(),
            padding=ft.Padding.only(left=12, right=12, top=4),
            content=ft.Column(
                expand=True, spacing=8, scroll=ft.ScrollMode.AUTO,
                controls=[
                    header, self.title, self.meta, self.tags_row, self.items_col,
                    ft.TextButton("Add list item", icon=ft.Icons.ADD,
                                  on_click=lambda e: self._add_item()),
                    self.body,
                    ft.Container(height=40),
                ],
            ),
        )
        self._render_meta()
        self._render_pin()
        self._render_tags()
        self._render_items()

    # ---------- saving ----------
    def _save(self, **fields) -> None:
        self.note = self.repo.update_note(self.note.id, **fields)
        self._render_meta()

    def _bg(self) -> str:
        return theme.BG if self.note.color == "default" else theme.note_bg(self.note.color)

    def _refresh(self) -> None:
        if self.mounted:
            self.root.update()

    def _render_meta(self) -> None:
        self.meta.value = f"Edited {fmt_time(self.note.updated_at)}"
        if self.mounted:
            self.meta.update()

    # ---------- pin / color / trash ----------
    def _render_pin(self) -> None:
        pinned = self.note.pinned
        self.pin_btn.icon = ft.Icons.PUSH_PIN if pinned else ft.Icons.PUSH_PIN_OUTLINED
        self.pin_btn.icon_color = theme.ACCENT if pinned else theme.INK
        self.pin_btn.tooltip = "Unpin" if pinned else "Pin"

    def _toggle_pin(self) -> None:
        self._save(pinned=not self.note.pinned)
        self._render_pin()
        self._refresh()

    def _pick_color(self) -> None:
        def choose(name):
            self.page.pop_dialog()
            self._save(color=name)
            self.root.bgcolor = self._bg()
            self._refresh()

        swatches = [
            ft.Container(
                width=44, height=44, border_radius=22, bgcolor=theme.note_bg(name),
                border=ft.Border.all(3 if name == self.note.color else 1,
                                     theme.ACCENT if name == self.note.color else theme.BORDER),
                tooltip=name.capitalize(), on_click=lambda e, name=name: choose(name),
            )
            for name in theme.NOTE_COLORS
        ]
        self.page.show_dialog(ft.BottomSheet(
            content=ft.Container(padding=24, content=ft.Row(swatches, spacing=14,
                                 alignment=ft.MainAxisAlignment.CENTER)),
        ))

    def _trash(self) -> None:
        self.repo.trash_note(self.note.id)
        self.scheduler.cancel(self.note.id)
        self.on_deleted(self.note.id)

    # ---------- tags ----------
    def _render_tags(self) -> None:
        chips = [
            ft.Container(
                padding=ft.Padding.only(left=12, right=6, top=4, bottom=4), border_radius=16,
                bgcolor=theme.CARD, border=ft.Border.all(1, theme.BORDER),
                tooltip="Remove tag", on_click=lambda e, t=t: self._remove_tag(t),
                content=ft.Row(tight=True, spacing=4, controls=[
                    ft.Text(t, size=13, color=theme.INK),
                    ft.Icon(ft.Icons.CLOSE, size=16, color=theme.MUTED),
                ]),
            )
            for t in self.tags
        ]
        if self.note.remind_at:
            chips.insert(0, ft.Container(
                padding=ft.Padding.only(left=12, right=6, top=4, bottom=4), border_radius=16,
                bgcolor=theme.ACCENT_SOFT, tooltip="Remove reminder",
                on_click=lambda e: self._clear_reminder(),
                content=ft.Row(tight=True, spacing=4, controls=[
                    ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE, size=16, color=theme.ACCENT),
                    ft.Text(fmt_when(self.note.remind_at), size=13, color=theme.INK),
                    ft.Icon(ft.Icons.CLOSE, size=16, color=theme.MUTED),
                ]),
            ))
        chips.append(ft.TextButton("Add tag", icon=ft.Icons.LABEL_OUTLINE,
                                   on_click=lambda e: self._ask_tag()))
        self.tags_row.controls = chips

    def _ask_tag(self) -> None:
        field = ft.TextField(hint_text="e.g. Work", autofocus=True,
                             on_submit=lambda e: add())

        def add():
            name = (field.value or "").strip()
            self.page.pop_dialog()
            if name and name.lower() not in {t.lower() for t in self.tags}:
                self.tags.append(name)
                self._save(tags=self.tags)
                self._render_tags()
                self._refresh()

        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Add tag"), content=field,
            actions=[ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                     ft.TextButton("Add", on_click=lambda e: add())],
        ))

    def _remove_tag(self, tag: str) -> None:
        self.tags = [t for t in self.tags if t != tag]
        self._save(tags=self.tags)
        self._render_tags()
        self._refresh()

    # ---------- reminder ----------
    def _pick_reminder(self) -> None:
        today = datetime.now()

        def on_date(e):
            day = e.control.value
            self.page.show_dialog(ft.TimePicker(
                value=dtime(18, 0), help_text="Remind me at",
                on_change=lambda ev: self.set_reminder(day, ev.control.value),
            ))

        self.page.show_dialog(ft.DatePicker(
            value=today, first_date=today, last_date=today.replace(year=today.year + 2),
            help_text="Remind me on", on_change=on_date,
        ))

    def set_reminder(self, day, at: dtime) -> bool:
        when = datetime(day.year, day.month, day.day, at.hour, at.minute)
        when_ms = int(when.timestamp() * 1000)
        if when <= datetime.now():
            self.page.show_dialog(ft.SnackBar(content=ft.Text("Pick a time in the future")))
            return False
        self.note = self.repo.set_reminder(self.note.id, when_ms)
        sync_note(self.scheduler, self.note)
        self._render_tags()
        self._refresh()
        return True

    def _clear_reminder(self) -> None:
        self.note = self.repo.set_reminder(self.note.id, None)
        self.scheduler.cancel(self.note.id)
        self._render_tags()
        self._refresh()

    # ---------- checklist ----------
    def _index(self, item: ChecklistItem) -> int:
        return next(i for i, x in enumerate(self.items) if x is item)

    def _save_items(self) -> None:
        self._save(items=[ChecklistItem(i.text, i.done) for i in self.items])

    def _add_item(self, after: ChecklistItem | None = None) -> None:
        new = ChecklistItem("")
        pos = self._index(after) + 1 if after is not None else len(self.items)
        self.items.insert(pos, new)
        self._render_items(focus=new)
        self._refresh()

    def _toggle(self, item: ChecklistItem, done: bool) -> None:
        item.done = bool(done)
        self._save_items()
        self._render_items()
        self._refresh()

    def _item_text(self, item: ChecklistItem, text: str) -> None:
        item.text = text
        self._save_items()

    def _remove_item(self, item: ChecklistItem) -> None:
        self.items.pop(self._index(item))
        self._save_items()
        self._render_items()
        self._refresh()

    def _render_items(self, focus: ChecklistItem | None = None) -> None:
        rows = []
        for it in self.items:
            style = ft.TextStyle(
                decoration=ft.TextDecoration.LINE_THROUGH if it.done else ft.TextDecoration.NONE
            )
            rows.append(ft.Row(spacing=0, controls=[
                ft.Checkbox(value=it.done, active_color=theme.ACCENT,
                            on_change=lambda e, it=it: self._toggle(it, e.control.value)),
                ft.TextField(
                    value=it.text, hint_text="List item", border=ft.NoInputBorder(),
                    dense=True, expand=True, text_size=16, autofocus=it is focus,
                    text_style=style, color=theme.MUTED if it.done else theme.INK,
                    on_change=lambda e, it=it: self._item_text(it, e.control.value),
                    on_submit=lambda e, it=it: self._add_item(after=it),
                ),
                ft.IconButton(ft.Icons.CLOSE, icon_size=18, icon_color=theme.MUTED,
                              tooltip="Remove", on_click=lambda e, it=it: self._remove_item(it)),
            ]))
        self.items_col.controls = rows

    # ---------- leaving ----------
    def is_empty(self) -> bool:
        return not (self.title.value or "").strip() and not (self.body.value or "").strip() \
            and not self.tags and not any(i.text.strip() for i in self.items) \
            and self.note.remind_at is None

    def close(self) -> None:
        """Back button: drop blank list items, discard a completely empty note, then leave."""
        if self.is_empty():
            self.repo.delete_forever(self.note.id)
            self.scheduler.cancel(self.note.id)
        else:
            if any(not i.text.strip() for i in self.items):
                self.items = [i for i in self.items if i.text.strip()]
                self._save_items()
        self.on_back()