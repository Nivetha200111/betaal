"""What Betaal remembers about one reader. It lives on their own phone and comes along with a page, so nothing about them is kept here."""

import json
import re
from dataclasses import dataclass, field

KINDS = ("who", "why", "where", "when", "how", "what")


def kind_of(ask: str) -> str:
    """The kind of thing a question is about, from the question word it uses first."""
    found = re.search(r"\b(who|whom|whose|why|where|when|how|what|which)\b", ask.lower())
    word = found.group(1) if found else "what"
    return {"whom": "who", "whose": "who", "which": "what"}.get(word, word)


def _plain(value, most: int) -> str:
    """One short line of text from the phone, with nothing that could pass for markup."""
    return re.sub(r"[<>{}\s]+", " ", value).strip()[:most] if isinstance(value, str) else ""


def _lines(value, count: int, most: int) -> list[str]:
    return [line for item in value[:count] if (line := _plain(item, most))] if isinstance(value, list) else []


@dataclass
class Reader:
    name: str = ""
    misses: list[str] = field(default_factory=list)  # Kinds of things they tend to skip, worst first.
    knows: list[str] = field(default_factory=list)  # Hard words he has explained to them before.
    views: list[str] = field(default_factory=list)  # What they said when he asked for their opinion.
    simple: bool = False  # They ask about a lot of lines, so he explains more simply.

    @property
    def king(self) -> str:
        return self.name or "O king"


def read(mind: str) -> Reader:
    """A reader from what their phone sent. Anything odd is left out, never trusted."""
    try:
        value = json.loads(mind)
    except (ValueError, RecursionError):
        return Reader()
    if not isinstance(value, dict):
        return Reader()
    name = " ".join(re.findall(r"[^\W\d_][\w'’.\-\u0900-\u0DFF]*", _plain(value.get("name"), 20)))
    return Reader(
        name,
        [kind for kind in _lines(value.get("misses"), 3, 8) if kind in KINDS],
        _lines(value.get("knows"), 20, 40),
        _lines(value.get("views"), 4, 90),
        value.get("simple") is True,
    )
