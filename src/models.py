from dataclasses import dataclass, field


@dataclass
class ChecklistItem:
    text: str
    done: bool = False
    id: int | None = None


@dataclass
class Note:
    id: int
    title: str = ""
    body: str = ""
    color: str = "default"
    pinned: bool = False
    created_at: int = 0      # epoch milliseconds
    updated_at: int = 0
    deleted_at: int | None = None   # set = in trash
    remind_at: int | None = None    # epoch ms of the reminder
    tags: list[str] = field(default_factory=list)
    items: list[ChecklistItem] = field(default_factory=list)