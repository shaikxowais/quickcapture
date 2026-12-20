"""Colors for light and dark mode.

Screens read colors as `theme.INK`, `theme.CARD`, ... at build time. Calling
`apply(dark)` switches those values, and screens pick them up when rebuilt.
"""
import flet as ft

LIGHT = {
    "ACCENT": "#0F766E", "ON_ACCENT": "#FFFFFF", "ACCENT_SOFT": "#DDF1EE",
    "BG": "#F7F6F3", "INK": "#1F2328", "MUTED": "#5B6370", "BORDER": "#E4E2DC",
    "CARD": "#FFFFFF", "NOTE_TEXT": "#3A404A",
}
DARK = {
    "ACCENT": "#2DD4BF", "ON_ACCENT": "#04201D", "ACCENT_SOFT": "#17403B",
    "BG": "#121614", "INK": "#ECEFF1", "MUTED": "#A3ABB5", "BORDER": "#2D3633",
    "CARD": "#1C2220", "NOTE_TEXT": "#D5DADF",
}
NOTE_LIGHT = {
    "default": "#FFFFFF", "yellow": "#FFF3C4", "mint": "#DDF1EE",
    "lavender": "#E7E5FF", "rose": "#FFE1DA",
}
NOTE_DARK = {
    "default": "#1C2220", "yellow": "#4A4020", "mint": "#17403B",
    "lavender": "#34315A", "rose": "#4D2B26",
}

# Current values (filled in by apply)
ACCENT = ON_ACCENT = ACCENT_SOFT = BG = INK = MUTED = BORDER = CARD = NOTE_TEXT = ""
NOTE_COLORS: dict[str, str] = {}
DARK_MODE = False


def apply(dark: bool) -> None:
    global DARK_MODE
    DARK_MODE = dark
    globals().update(DARK if dark else LIGHT)
    NOTE_COLORS.clear()
    NOTE_COLORS.update(NOTE_DARK if dark else NOTE_LIGHT)


def note_bg(name: str) -> str:
    return NOTE_COLORS.get(name, NOTE_COLORS["default"])


def app_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=ACCENT)


apply(False)