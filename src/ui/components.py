from datetime import datetime

import flet as ft

import theme


def fmt_time(ms: int, now: datetime | None = None) -> str:
    now = now or datetime.now()
    t = datetime.fromtimestamp(ms / 1000)
    days = (now.date() - t.date()).days
    clock = t.strftime("%I:%M %p").lstrip("0")
    if days == 0:
        return f"Today, {clock}"
    if days == 1:
        return "Yesterday"
    return t.strftime("%d %b").lstrip("0")


def fmt_when(ms: int, now: datetime | None = None) -> str:
    """Date and time for a reminder, e.g. 'Today, 6:00 PM' or '21 Dec, 6:00 PM'."""
    now = now or datetime.now()
    t = datetime.fromtimestamp(ms / 1000)
    clock = t.strftime("%I:%M %p").lstrip("0")
    days = (t.date() - now.date()).days
    if days == 0:
        return f"Today, {clock}"
    if days == 1:
        return f"Tomorrow, {clock}"
    return f"{t.strftime('%d %b').lstrip('0')}, {clock}"


def preview(body: str) -> str:
    for line in body.splitlines():
        if line.strip():
            return line.strip()
    return ""


def tag_chip(label: str, selected: bool, on_click) -> ft.Container:
    return ft.Container(
        content=ft.Text(label, size=14, color=theme.ON_ACCENT if selected else theme.INK),
        height=40,
        padding=ft.Padding.symmetric(horizontal=16),
        alignment=ft.Alignment.CENTER,
        border_radius=20,
        bgcolor=theme.ACCENT if selected else theme.CARD,
        border=None if selected else ft.Border.all(1, theme.BORDER),
        on_click=on_click,
    )


def note_card(note, on_click, on_long_press) -> ft.Container:
    return ft.Container(
        width=160,
        height=120,
        padding=14,
        border_radius=18,
        bgcolor=theme.note_bg(note.color),
        border=ft.Border.all(1, theme.BORDER),
        on_click=on_click,
        on_long_press=on_long_press,
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Text(note.title or "Untitled", size=15, weight=ft.FontWeight.BOLD,
                        color=theme.INK, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(preview(note.body), size=13, color=theme.NOTE_TEXT, max_lines=3,
                        overflow=ft.TextOverflow.ELLIPSIS),
            ],
        ),
    )


def note_row(note, on_click, on_long_press) -> ft.Container:
    meta = fmt_time(note.updated_at)
    if note.tags:
        meta += " · " + ", ".join(note.tags)
    if note.remind_at:
        meta += " · Reminder " + fmt_when(note.remind_at)
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        border_radius=16,
        bgcolor=theme.note_bg(note.color),
        border=ft.Border.all(1, theme.BORDER),
        on_click=on_click,
        on_long_press=on_long_press,
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Container(
                    width=36, height=36, border_radius=18, bgcolor=theme.ACCENT_SOFT,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(ft.Icons.STICKY_NOTE_2_OUTLINED, size=20, color=theme.ACCENT),
                ),
                ft.Column(
                    expand=True,
                    spacing=2,
                    controls=[
                        ft.Text(note.title or "Untitled", size=15, weight=ft.FontWeight.W_600,
                                color=theme.INK, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(meta, size=13, color=theme.MUTED, max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS),
                    ],
                ),
            ],
        ),
    )