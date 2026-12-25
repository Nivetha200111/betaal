"""Keeps a public link from spending every Sarvam credit. One credit is one rupee."""

import ipaddress
import sqlite3
import time
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from pathlib import Path

INDIA = timezone(timedelta(hours=5, minutes=30))

# Who the current request is from. Every Sarvam call it makes is charged to them.
visitor: ContextVar[str] = ContextVar("visitor", default="")


def visitor_from(address: str) -> str:
    """One name per connection. A home's IPv6 addresses change, but the first half stays the same."""
    try:
        found = ipaddress.ip_address(address.strip())
    except ValueError:
        return "unknown"
    if found.version == 6 and not found.ipv4_mapped:
        return str(ipaddress.ip_network((found, 64), strict=False))
    return str(getattr(found, "ipv4_mapped", None) or found)


class SpentError(Exception):
    """Today's credits are gone. The message is safe to show."""


class Budget:
    def __init__(self, path: str | Path = ":memory:", daily: float = 80, each: float = 30):
        self.daily, self.each = daily, each
        self._db = sqlite3.connect(path, check_same_thread=False)
        # The day's total outlives a restart. Visitors are only ever kept in memory.
        self._db.execute("CREATE TABLE IF NOT EXISTS spending (day TEXT PRIMARY KEY, credits REAL NOT NULL)")
        self._day = ""
        self._visitors: dict[str, float] = {}

    def close(self) -> None:
        self._db.close()

    def _today(self) -> str:
        day = datetime.fromtimestamp(time.time(), INDIA).strftime("%Y-%m-%d")
        if day != self._day:
            self._day, self._visitors = day, {}
        return day

    @property
    def used(self) -> float:
        row = self._db.execute("SELECT credits FROM spending WHERE day = ?", (self._today(),)).fetchone()
        return row[0] if row else 0.0

    def check(self) -> None:
        """Called before anything that costs credits."""
        if self.used >= self.daily:
            raise SpentError("Retold has used up its credits for today. Come back tomorrow.")
        if self._visitors.get(visitor.get(), 0) >= self.each:
            raise SpentError("That's a lot of reading for one day! Come back tomorrow.")

    def spend(self, credits: float) -> None:
        """Called with the price of each Sarvam call that went through."""
        day, who = self._today(), visitor.get()
        self._visitors[who] = self._visitors.get(who, 0) + credits
        with self._db:
            self._db.execute(
                "INSERT INTO spending VALUES (?, ?) ON CONFLICT (day) DO UPDATE SET credits = credits + excluded.credits",
                (day, credits),
            )
