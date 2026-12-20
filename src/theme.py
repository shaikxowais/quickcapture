import flet as ft

ACCENT = "#0F766E"
ACCENT_SOFT = "#DDF1EE"
BG = "#F7F6F3"
INK = "#1F2328"
MUTED = "#5B6370"
BORDER = "#E4E2DC"
CARD = "#FFFFFF"

NOTE_COLORS = {
    "default": "#FFFFFF",
    "yellow": "#FFF3C4",
    "mint": "#DDF1EE",
    "lavender": "#E7E5FF",
    "rose": "#FFE1DA",
}


def note_bg(name: str) -> str:
    return NOTE_COLORS.get(name, NOTE_COLORS["default"])


def app_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=ACCENT)