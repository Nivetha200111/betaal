"""Fetch a public article for a reader, and nothing on a private network."""

import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

MAX_BYTES = 2_000_000
MAX_HOPS = 3
# Sites such as Wikipedia turn away apps that don't say who they are.
WHO = "BetaalReader/0.1 (+https://betaal-production.up.railway.app)"


class LinkError(Exception):
    """The link could not be read. The message is safe to show."""


async def _pin(url: str) -> tuple[str, str]:
    """The same link aimed at an address that was checked, so it can't change to a private one in between."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise LinkError("That isn't a web link")
    try:
        port = parts.port
    except ValueError as error:
        raise LinkError("That isn't a web link") from error
    if port not in (None, 80, 443):
        raise LinkError("That link can't be opened")
    try:
        found = await asyncio.get_running_loop().getaddrinfo(parts.hostname, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError) as error:
        raise LinkError("That site couldn't be found") from error
    addresses = [ipaddress.ip_address(entry[4][0]) for entry in found]
    for address in addresses:
        real = getattr(address, "ipv4_mapped", None) or address
        if not real.is_global or real.is_multicast:
            raise LinkError("That link can't be opened")
    # IPv4 first: some hosts have no IPv6 route.
    address = min(addresses, key=lambda address: address.version)
    host = f"[{address}]" if address.version == 6 else str(address)
    return urlunsplit((parts.scheme, f"{host}:{port}" if port else host, parts.path or "/", parts.query, "")), parts.hostname


async def fetch(url: str) -> str:
    """The page's HTML. Each hop is checked, so a redirect can't reach a private address."""
    async with httpx.AsyncClient(timeout=httpx.Timeout(10, connect=5), follow_redirects=False, trust_env=False) as http:
        for _ in range(MAX_HOPS + 1):
            pinned, host = await _pin(url)
            try:
                async with http.stream(
                    "GET",
                    pinned,
                    headers={"Host": host, "User-Agent": WHO},
                    extensions={"sni_hostname": host},
                ) as response:
                    if response.status_code in (301, 302, 303, 307, 308) and "location" in response.headers:
                        url = urljoin(url, response.headers["location"])
                        continue
                    if response.status_code != 200:
                        raise LinkError("That site wouldn't share the page. Paste the text instead.")
                    if "html" not in response.headers.get("content-type", ""):
                        raise LinkError("That link isn't an article page")
                    body = b""
                    async for chunk in response.aiter_bytes():
                        body += chunk
                        if len(body) > MAX_BYTES:
                            break
                    return body.decode(response.encoding or "utf-8", "replace")
            except httpx.HTTPError as error:
                raise LinkError("That site didn't answer. Paste the text instead.") from error
    raise LinkError("That link redirects too many times")
