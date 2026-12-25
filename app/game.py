"""One passage, told back to a friend. Each part the reader remembers becomes a comic panel."""

import secrets
import time
from dataclasses import dataclass, field

PART_POINTS = 10
FIX_POINTS = 5
RECAP_POINTS = 10
SURE = 0.62


@dataclass
class Part:
    """One thing the reader should remember, and how to draw it."""

    text: str
    scene: dict
    ask: str
    told: bool = False
    fixed: bool = False
    # What the friend made up in its place, if the reader forgot it.
    wrong: dict | None = None
    # The same point with no details, so a loose retelling still counts.
    gist: str = ""

    @property
    def drawn(self) -> bool:
        return self.told or self.fixed


@dataclass
class Item:
    """Something kept in memory for a while, by an id nobody can guess."""

    id: str = field(default_factory=lambda: secrets.token_urlsafe(12), kw_only=True)
    touched: float = field(default_factory=time.monotonic, kw_only=True)
    shared: bool = field(default=False, kw_only=True)


@dataclass
class Game(Item):
    title: str
    lines: list[str]
    parts: list[Part]
    trimmed: bool = False
    why: str = "self"
    heard: list[str] = field(default_factory=list)
    explained: dict = field(default_factory=dict)

    @property
    def telling(self) -> str:
        return " ".join(self.heard)

    @property
    def missing(self) -> dict[int, Part]:
        return {i: part for i, part in enumerate(self.parts) if not part.drawn}

    def tell(self, chances: dict[int, float]) -> list[int]:
        """Mark the parts the judge is sure about. Returns the new ones."""
        new = [i for i, chance in chances.items() if chance >= SURE and not self.parts[i].drawn]
        for i in new:
            self.parts[i].told = True
        return new

    @property
    def points(self) -> int:
        return sum(PART_POINTS * part.told + FIX_POINTS * part.fixed for part in self.parts)

    def result(self) -> dict:
        """The finished comic page, and what to ask about tomorrow."""
        return {
            "title": self.title,
            "panels": [part.scene if part.drawn else None for part in self.parts],
            "told": sum(part.told for part in self.parts),
            "total": len(self.parts),
            "points": self.points,
            "said": self.telling,
            "forgot": [
                {"ask": part.ask, "text": part.text, "scene": part.scene} for part in self.parts if not part.told
            ],
        }


@dataclass
class Recap(Item):
    """The reader's one minute about their day."""

    said: str
    strip: list[dict]


class Shelf:
    """Things in progress. A passage lives only here, in memory, and is dropped when it goes quiet."""

    def __init__(self, quiet_seconds: float = 3600, most: int = 500):
        self._items: dict[str, Item] = {}
        self._quiet = quiet_seconds
        self._most = most

    def add(self, item):
        self._sweep()
        while len(self._items) >= self._most:
            del self._items[min(self._items, key=lambda key: self._items[key].touched)]
        self._items[item.id] = item
        return item

    def get(self, item_id: str):
        self._sweep()
        item = self._items.get(item_id)
        if item:
            item.touched = time.monotonic()
        return item

    def _sweep(self) -> None:
        now = time.monotonic()
        for key in [key for key, item in self._items.items() if now - item.touched > self._quiet]:
            del self._items[key]
