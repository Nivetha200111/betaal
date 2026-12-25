"""Reading clubs make a comic issue together. Tellings are shared, a book's text never is."""

import json
import secrets
import sqlite3
import time
from pathlib import Path

PAGES_EACH = 4  # An issue is done when the club has told this many pages for each member.
MOST_MEMBERS = 12
WEEK = 7 * 24 * 3600


class ClubError(Exception):
    """Something the reader can fix. The message is safe to show."""


class Clubs:
    def __init__(self, path: str | Path = ":memory:"):
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS clubs (code TEXT PRIMARY KEY, name TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS members (
                token TEXT PRIMARY KEY, code TEXT NOT NULL REFERENCES clubs, name TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY, token TEXT NOT NULL REFERENCES members, at REAL NOT NULL,
                kind TEXT NOT NULL, title TEXT NOT NULL, points INTEGER NOT NULL, said TEXT NOT NULL, scene TEXT NOT NULL);
            """
        )

    def close(self) -> None:
        self._db.close()

    def create(self, club: str, name: str) -> tuple[str, str]:
        code = "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(8))
        with self._db:
            self._db.execute("INSERT INTO clubs VALUES (?, ?)", (code, club.strip()[:40] or "Our club"))
        return code, self.join(code, name)

    def join(self, code: str, name: str) -> str:
        name = name.strip()[:20]
        if not name:
            raise ClubError("Add your name first")
        if not self._db.execute("SELECT 1 FROM clubs WHERE code = ?", (code,)).fetchone():
            raise ClubError("That club doesn't exist")
        names = [row["name"].lower() for row in self._db.execute("SELECT name FROM members WHERE code = ?", (code,))]
        if len(names) >= MOST_MEMBERS:
            raise ClubError("This club is full")
        if name.lower() in names:
            raise ClubError("Someone here already has that name")
        token = secrets.token_urlsafe(16)
        with self._db:
            self._db.execute("INSERT INTO members VALUES (?, ?, ?)", (token, code, name))
        return token

    def member(self, token: str) -> sqlite3.Row | None:
        return self._db.execute("SELECT * FROM members WHERE token = ?", (token,)).fetchone()

    def post(self, token: str, kind: str, title: str, points: int, said: str, scene: dict) -> None:
        if kind == "recap" and self._db.execute(
            "SELECT 1 FROM posts WHERE token = ? AND kind = 'recap' AND at > ?", (token, time.time() - 20 * 3600)
        ).fetchone():
            raise ClubError("Your club already has today's strip")
        with self._db:
            self._db.execute(
                "INSERT INTO posts (token, at, kind, title, points, said, scene) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (token, time.time(), kind, title[:60], points, said[:1500], json.dumps(scene)),
            )

    def view(self, token: str) -> dict:
        me = self.member(token)
        if not me:
            raise ClubError("Join the club first")
        club = self._db.execute("SELECT * FROM clubs WHERE code = ?", (me["code"],)).fetchone()
        rows = self._db.execute(
            """SELECT p.*, m.name FROM posts p JOIN members m ON m.token = p.token
               WHERE m.code = ? AND p.at > ? ORDER BY p.at DESC, p.id DESC""",
            (me["code"], time.time() - WEEK),
        ).fetchall()
        told = {
            row["title"].lower()
            for row in self._db.execute("SELECT title FROM posts WHERE token = ? AND kind = 'telling'", (token,))
        }

        def page(row) -> dict:
            # No spoilers: a friend's page opens once you've told that passage too.
            locked = row["token"] != token and row["kind"] == "telling" and row["title"].lower() not in told
            return {
                "name": row["name"],
                "title": row["title"],
                "locked": locked,
                "said": "" if locked else row["said"],
                "scene": None if locked else json.loads(row["scene"]),
            }

        members = []
        for member in self._db.execute("SELECT * FROM members WHERE code = ?", (me["code"],)):
            theirs = [row for row in rows if row["token"] == member["token"]]
            members.append(
                {
                    "name": member["name"],
                    "me": member["token"] == token,
                    "points": sum(row["points"] for row in theirs),
                    "latest": page(theirs[0]) if theirs else None,
                }
            )
        members.sort(key=lambda member: -member["points"])
        goal = PAGES_EACH * len(members)
        return {
            "name": club["name"],
            "code": club["code"],
            "pages": len(rows),
            "goal": goal,
            "points": sum(member["points"] for member in members),
            "members": members,
            # The issue opens for everyone when it is full.
            "issue": [page(row) for row in reversed(rows)] if len(rows) >= goal else None,
        }
