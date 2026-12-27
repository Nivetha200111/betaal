"""A live chat with Betaal about the page just read, run by Sarvam Voice Agents.

The browser never sees the key. It gets one address that opens one chat, and what Betaal needs to know about the page.
"""

import os
from dataclasses import dataclass

import httpx

from .sarvam import SarvamError

BASE = "https://apps.sarvam.ai/api/app-runtime/"
MINUTES = 3  # The agent is set to hang up after this long.
PRICE = 3.5 * MINUTES  # Credits. Each chat is counted at its longest, since only the browser knows when it ended.
MOST_WORDS = 400


def cut(text: str, words: int = MOST_WORDS) -> str:
    return " ".join(text.split()[:words])


@dataclass
class Live:
    key: str
    org: str
    workspace: str
    agent: str
    http: httpx.AsyncClient

    @classmethod
    def from_env(cls) -> "Live | None":
        """Nothing at all unless every setting is there, and then the app simply doesn't offer it."""
        found = [os.getenv(f"SARVAM_AGENT_{name}", "").strip() for name in ("KEY", "ORG", "WORKSPACE", "ID")]
        return cls(*found, httpx.AsyncClient(timeout=20)) if all(found) else None

    async def door(self) -> dict:
        """The one-time address for one chat."""
        path = f"{BASE}orgs/{self.org}/workspaces/{self.workspace}/apps/{self.agent}/url"
        try:
            reply = await self.http.get(path, headers={"X-API-Key": self.key})
        except httpx.HTTPError as error:
            raise SarvamError("live", type(error).__name__) from None
        if reply.status_code != 200:
            raise SarvamError("live", str(reply.status_code))
        found = reply.json()
        if not str(found.get("url", "")).startswith("wss://"):
            raise SarvamError("live", "no address")
        return {"url": found["url"], "reference_id": found.get("reference_id", "")}

    async def close(self) -> None:
        await self.http.aclose()
