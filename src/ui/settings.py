import flet as ft

import theme
from appinfo import APP_NAME, APP_VERSION
from ui.components import tag_chip

THEME_CHOICES = [("system", "System"), ("light", "Light"), ("dark", "Dark")]


def _label(text: str) -> ft.Text:
    return ft.Text(text.upper(), size=13, weight=ft.FontWeight.W_600, color=theme.MUTED)


def header(title: str, on_back) -> ft.Row:
    return ft.Row(controls=[
        ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", icon_color=theme.INK,
                      on_click=lambda e: on_back()),
        ft.Text(title, size=24, weight=ft.FontWeight.BOLD, color=theme.INK),
    ])


class SettingsView:
    def __init__(self, page, repo, on_back, on_open_trash, on_theme_change):
        self.page = page
        self.repo = repo
        self.on_theme_change = on_theme_change
        self.mounted = False
        current = repo.get_setting("theme", "system")
        chips = ft.Row(spacing=8, controls=[
            tag_chip(label, key == current, lambda e, key=key: self.on_theme_change(key))
            for key, label in THEME_CHOICES
        ])
        trash_count = repo.trash_count()
        trash_row = ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=14), border_radius=16,
            bgcolor=theme.CARD, border=ft.Border.all(1, theme.BORDER),
            on_click=lambda e: on_open_trash(),
            content=ft.Row(controls=[
                ft.Icon(ft.Icons.DELETE_OUTLINE, color=theme.INK),
                ft.Column(expand=True, spacing=0, controls=[
                    ft.Text("Trash", size=16, color=theme.INK),
                    ft.Text(f"{trash_count} note{'s' if trash_count != 1 else ''}",
                            size=13, color=theme.MUTED),
                ]),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=theme.MUTED),
            ]),
        )
        about = ft.Text(
            f"{APP_NAME} v{APP_VERSION}\nYour notes are stored on this device only.",
            size=13, color=theme.MUTED,
        )
        self.root = ft.Container(
            expand=True, bgcolor=theme.BG,
            padding=ft.Padding.only(left=12, right=20, top=4),
            content=ft.Column(expand=True, spacing=14, scroll=ft.ScrollMode.AUTO, controls=[
                header("Settings", on_back),
                ft.Container(padding=ft.Padding.only(left=8), content=_label("Appearance")),
                ft.Container(padding=ft.Padding.only(left=8), content=chips),
                ft.Container(padding=ft.Padding.only(left=8), content=_label("Notes")),
                ft.Container(padding=ft.Padding.only(left=8), content=trash_row),
                ft.Container(padding=ft.Padding.only(left=8, top=12), content=about),
            ]),
        )