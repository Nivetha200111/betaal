"""Optional accounts, so a reader's shelf follows them from one device to the next. Google says who they are.

Nothing Google knows about them is kept: no name, no email, no picture. Only a scrambled number that means "the same reader".
"""

import asyncio
import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path

import jwt

KEYS = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ["accounts.google.com", "https://accounts.google.com"]
STAYS = 90 * 24 * 3600  # Seconds a device stays signed in.
MOST_BYTES = 5_000_000  # About as much as a browser will keep.


class AccountError(Exception):
    """Something the reader can fix. The message is safe to show."""

    def __init__(self, message: str, status: int = 401):
        super().__init__(message)
        self.status = status


class Google:
    """Checks that a sign-in really came from Google, and was meant for this app."""

    def __init__(self, client_id: str, keys=None):
        self.client_id = client_id
        self._keys = keys or jwt.PyJWKClient(KEYS, timeout=10)

    async def who(self, credential: str) -> str:
        return await asyncio.to_thread(self._who, credential)

    def _who(self, credential: str) -> str:
        try:
            key = self._keys.get_signing_key_from_jwt(credential).key
            claims = jwt.decode(
                credential, key, algorithms=["RS256"], audience=self.client_id, issuer=ISSUERS, leeway=30,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
        except jwt.PyJWKClientConnectionError:
            raise AccountError("I couldn't reach Google. Try again.", 502) from None
        except jwt.PyJWTError:
            raise AccountError("Google didn't recognise that sign-in. Try again.") from None
        return hashlib.sha256(f"betaal:{claims['sub']}".encode()).hexdigest()


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Accounts:
    def __init__(self, path: str | Path = ":memory:"):
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS shelves (who TEXT PRIMARY KEY, shelf TEXT NOT NULL, rev INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS devices (token TEXT PRIMARY KEY, who TEXT NOT NULL, until REAL NOT NULL);
            """
        )

    def close(self) -> None:
        self._db.close()

    def sign_in(self, who: str) -> str:
        """A token for this device. Only its hash is kept, so a copy of the database can't sign anyone in."""
        token = secrets.token_urlsafe(32)
        with self._db:
            self._db.execute("DELETE FROM devices WHERE until < ?", (time.time(),))
            self._db.execute("INSERT INTO devices VALUES (?, ?, ?)", (_hash(token), who, time.time() + STAYS))
        return token

    def reader(self, token: str) -> str:
        row = self._db.execute("SELECT who FROM devices WHERE token = ? AND until > ?", (_hash(token), time.time())).fetchone()
        if not row:
            raise AccountError("You've been signed out. Sign in again.")
        return row[0]

    def sign_out(self, token: str) -> None:
        with self._db:
            self._db.execute("DELETE FROM devices WHERE token = ?", (_hash(token),))

    def shelf(self, who: str) -> dict:
        row = self._db.execute("SELECT shelf, rev FROM shelves WHERE who = ?", (who,)).fetchone()
        return {"who": who, "shelf": json.loads(row[0]) if row else None, "rev": row[1] if row else 0}

    def save(self, who: str, shelf: dict, rev: int) -> int | None:
        """The new version number, or nothing if another device saved first."""
        text = json.dumps(shelf, ensure_ascii=False, separators=(",", ":"))
        if len(text.encode()) > MOST_BYTES:
            raise AccountError("Your shelf is too full to save", 413)
        with self._db:
            if rev == 0:
                done = self._db.execute("INSERT OR IGNORE INTO shelves VALUES (?, ?, 1)", (who, text))
            else:
                done = self._db.execute("UPDATE shelves SET shelf = ?, rev = rev + 1 WHERE who = ? AND rev = ?", (text, who, rev))
        return rev + 1 if done.rowcount else None

    def forget(self, who: str) -> None:
        with self._db:
            self._db.execute("DELETE FROM shelves WHERE who = ?", (who,))
            self._db.execute("DELETE FROM devices WHERE who = ?", (who,))
