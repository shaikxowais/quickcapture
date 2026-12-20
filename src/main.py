import os

import flet as ft

import theme
from db import NoteRepo
from services.reminders import NullScheduler, sync_note
from ui.editor import EditorView
from ui.home import HomeView
from ui.settings import SettingsView
from ui.trash import RETENTION_DAYS, TrashView


def seed_samples(repo: NoteRepo) -> None:
    """Dev only: run with QC_SEED=1 to fill an empty database."""
    a = repo.create_note("Weekend plan", "Groceries, call Amma, book train tickets",
                         color="yellow", tags=["Personal"])
    b = repo.create_note("App ideas", "Voice diary, bill splitter, habit streaks",
                         color="lavender", tags=["Ideas"])
    repo.update_note(a.id, pinned=True)
    repo.update_note(b.id, pinned=True)
    repo.create_note("Sprint review notes", "Demo on Friday", tags=["Work"])
    repo.create_note("Recipe: lemon rice", "Rice, lemon, curry leaves, peanuts")


def main(page: ft.Page):
    page.title = "QuickCapture"
    page.padding = 0

    repo = NoteRepo()
    repo.purge_trash(RETENTION_DAYS)
    scheduler = NullScheduler()  # Phase 5b swaps in the Android notification scheduler
    if os.getenv("QC_SEED") and not repo.list_notes():
        seed_samples(repo)

    # ---------- theme ----------
    def is_dark() -> bool:
        mode = repo.get_setting("theme", "system")
        if mode == "system":
            return page.platform_brightness == ft.Brightness.DARK
        return mode == "dark"

    def apply_theme() -> None:
        dark = is_dark()
        theme.apply(dark)
        page.theme = theme.app_theme()
        page.dark_theme = theme.app_theme()
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        page.bgcolor = theme.BG

    def change_theme(mode: str) -> None:
        repo.set_setting("theme", mode)
        apply_theme()
        show_settings()

    def on_system_theme_change(e) -> None:
        if repo.get_setting("theme", "system") == "system":
            apply_theme()
            show_home()

    page.on_platform_brightness_change = on_system_theme_change
    apply_theme()

    # ---------- navigation ----------
    def toast(message: str, undo_id: int | None = None) -> None:
        action = None
        if undo_id is not None:
            def undo(e):
                repo.restore_note(undo_id)
                sync_note(scheduler, repo.get_note(undo_id))
                show_home()
            action = ft.SnackBarAction(label="Undo", on_click=undo)
        page.show_dialog(ft.SnackBar(content=ft.Text(message), action=action))

    def show(view) -> None:
        page.bgcolor = theme.BG
        page.clean()
        page.add(ft.SafeArea(expand=True, content=view.root))
        view.mounted = True

    def show_home() -> None:
        home = HomeView(
            page, repo,
            on_open_note=lambda note: open_editor(note.id),
            on_new_note=new_note,
            on_voice=lambda: toast("Voice capture arrives in Phase 7"),
            on_settings=show_settings,
            scheduler=scheduler,
        )
        home.refresh()
        show(home)

    def show_settings() -> None:
        show(SettingsView(page, repo, on_back=show_home, on_open_trash=show_trash,
                          on_theme_change=change_theme))

    def show_trash() -> None:
        show(TrashView(page, repo, on_back=show_settings, scheduler=scheduler))

    def open_editor(note_id: int) -> None:
        show(EditorView(page, repo, note_id, on_back=show_home, on_deleted=deleted,
                        scheduler=scheduler))

    def deleted(note_id: int) -> None:
        show_home()
        toast("Moved to trash", undo_id=note_id)

    def new_note() -> None:
        open_editor(repo.create_note().id)

    show_home()


if __name__ == "__main__":
    ft.run(main)