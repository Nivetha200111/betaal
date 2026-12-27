"""One passage, told back to Betaal. Each part becomes a panel on the next page of that book's comic."""

import re
import secrets
import time
from dataclasses import dataclass, field

from .passage import fit
from .reader import Reader, kind_of

PART_POINTS = 10
FIX_POINTS = 5
RECAP_POINTS = 10
WIN_POINTS = 10
DRAW_POINTS = 5
SURE = 0.62
# A retelling is judged with the page beside it, which makes the judge readier to say yes, so it has to be surer.
TOLD = 0.74


@dataclass
class Part:
    """One moment in the passage, and how to draw it."""

    text: str
    scene: dict
    ask: str
    told: bool = False
    fixed: bool = False
    # What Betaal made up in its place, if the reader skipped it.
    wrong: dict | None = None
    # The same point with no details, so a loose retelling still counts.
    gist: str = ""

    @property
    def drawn(self) -> bool:
        return self.told or self.fixed


@dataclass
class Quarrel:
    """How Betaal ends a page. He disagrees with non-fiction, and asks a riddle about a story, as he did with the king."""

    point: str  # What the writer says, and Betaal won't accept.
    lines: list[str]  # What Betaal has said so far, oldest first.
    tries: int = 0
    ended: str = ""  # "won" or "draw" or "lost", from the reader's side.
    scene: dict | None = None  # The last panel of the page: how it ended.
    riddle: bool = False

    def end(self, how: str, line: str, scene: dict) -> None:
        self.ended, self.scene = how, scene
        self.lines.append(line)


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
    # Non-fiction is told as ideas instead of events.
    ideas: bool = False
    # Real suffering, medical advice, politics and religion: Betaal draws these straight, with no jokes.
    gentle: bool = False
    quarrel: Quarrel | None = None
    # The blank diagram, when that suits the piece better than a comic. See charts.py.
    chart: dict | None = None
    heard: list[str] = field(default_factory=list)
    explained: dict = field(default_factory=dict)
    reader: Reader = field(default_factory=Reader)

    @property
    def telling(self) -> str:
        return " ".join(self.heard)

    @property
    def missing(self) -> dict[int, Part]:
        return {i: part for i, part in enumerate(self.parts) if not part.drawn}

    def gaps(self, most: int) -> list[int]:
        """Which skipped parts to ask about: first the kinds of things this reader tends to skip, then in story order."""
        weak = {kind: i for i, kind in enumerate(self.reader.misses)}
        ranked = sorted(self.missing, key=lambda i: (weak.get(kind_of(self.parts[i].ask), len(weak)), i))
        return sorted(ranked[:most])

    def tell(self, chances: dict[int, float]) -> list[int]:
        """Mark the parts the judge is sure about. Returns the new ones."""
        new = [i for i, chance in chances.items() if chance >= TOLD and not self.parts[i].drawn]
        for i in new:
            self.parts[i].told = True
        return new

    @property
    def points(self) -> int:
        ended = self.quarrel.ended if self.quarrel else ""
        argued = {"won": WIN_POINTS, "draw": DRAW_POINTS}.get(ended, 0)
        return argued + sum(PART_POINTS * part.told + FIX_POINTS * part.fixed for part in self.parts)

    @property
    def argues(self) -> bool:
        return not self.gentle

    def disputed(self) -> Part:
        """The part Betaal is asking about: the one whose own words, not the ones every part shares, are in his question."""
        split = lambda text: {word[:6] for word in re.findall(r"\w{4,}", text.lower())}  # noqa: E731
        asked = split(self.quarrel.point)
        told = [split(part.text) for part in self.parts]
        rare = lambda word: len(word) / sum(word in one for one in told)  # noqa: E731
        return self.parts[max(range(len(told)), key=lambda i: sum(rare(word) for word in told[i] & asked))]

    def result(self) -> dict:
        """The finished comic page. Betaal has filled in whatever the reader left out, so there are no gaps."""
        panels = [part.scene for part in self.parts]
        ended = self.quarrel.ended if self.quarrel else ""
        if ended:
            panels.append(self.quarrel.scene)
        parts = [{"text": part.text, "ask": part.ask, "kind": kind_of(part.ask), "kept": part.told} for part in self.parts]
        view = f"{self.quarrel.point} {panels[-1]['cap']}" if ended == "won" and self.quarrel.riddle else ""
        return {"title": self.title, "panels": panels, "points": self.points, "said": self.telling, "ended": ended,
                "riddle": bool(ended) and self.quarrel.riddle, "chart": self.chart, "parts": parts, "view": view,
                "recap": fit([part.text for part in self.parts], 500)}  # fmt: skip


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
