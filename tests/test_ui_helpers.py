import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ui.components import fmt_time, fmt_when, preview


def _ms(dt):
    return int(dt.timestamp() * 1000)


def test_fmt_time():
    now = datetime(2026, 12, 20, 15, 0)
    assert fmt_time(_ms(datetime(2026, 12, 20, 9, 40)), now) == "Today, 9:40 AM"
    assert fmt_time(_ms(datetime(2026, 12, 19, 22, 0)), now) == "Yesterday"
    assert fmt_time(_ms(datetime(2026, 12, 5, 8, 0)), now) == "5 Dec"


def test_preview_skips_blank_lines():
    assert preview("\n\n  hello\nworld") == "hello"
    assert preview("") == ""


def test_fmt_when():
    now = datetime(2026, 12, 20, 15, 0)
    assert fmt_when(_ms(datetime(2026, 12, 20, 18, 0)), now) == "Today, 6:00 PM"
    assert fmt_when(_ms(datetime(2026, 12, 21, 9, 5)), now) == "Tomorrow, 9:05 AM"
    assert fmt_when(_ms(datetime(2026, 12, 25, 7, 30)), now) == "25 Dec, 7:30 AM"
