"""A small client for Fire Rating's public API: the community list, a community's rating, and its live
connection (server-sent events). No account or key: these are the same free public addresses the app reads."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import quote

import aiohttp

TIMEOUT = aiohttp.ClientTimeout(total=20)


class FireRatingError(Exception):
    """Fire Rating couldn't be reached, or answered with an error."""


class FireRatingApi:
    """Reads one Fire Rating server (production or staging)."""

    def __init__(self, session: aiohttp.ClientSession, base: str) -> None:
        self._session = session
        self.base = base.rstrip("/")

    async def communities(self, region: str) -> list[dict[str, Any]]:
        """The live communities in a province, by name (at most 100)."""
        data = await self._get(f"/v1/communities?region={quote(region)}&limit=100")
        return sorted(data.get("items", []), key=lambda c: c.get("name", "").lower())

    async def rating(self, slug: str, language: str | None) -> dict[str, Any]:
        """The community's current rating, in a language when given (the API falls back to the community's own)."""
        lang = f"?lang={quote(language)}" if language else ""
        return await self._get(f"/v1/communities/{quote(slug)}/rating{lang}")

    async def live_rating(self, slug: str, change_id: str, language: str | None) -> dict[str, Any] | None:
        """The rating at an announced change's own address, which no cache holds before the publish (so it's
        fresh at once, unlike /rating while the CDN purge spreads). None when a newer change has replaced it."""
        lang = f"?lang={quote(language)}" if language else ""
        try:
            return await self._get(f"/v1/communities/{quote(slug)}/rating/live/{quote(change_id)}{lang}")
        except FireRatingError as err:
            if "answered 404" in str(err):
                return None
            raise

    def picture_url(self, slug: str, style: str, language: str | None, change_id: str | None = None) -> str:
        """The rating picture (PNG) as the website and signs show it. With a change id, at that change's own
        address, which no cache holds before the publish, so a new rating's picture is fresh at once."""
        lang = f"&lang={quote(language)}" if language else ""
        path = f"rating/live/{quote(change_id)}.png" if change_id else "rating.png"
        return f"{self.base}/v1/communities/{quote(slug)}/{path}?style={quote(style)}{lang}"

    async def events(self, slug: str) -> AsyncIterator[str]:
        """The community's live announcements: yields "" once connected, then each new change's id as it's
        published. Ends when the
        server closes the connection (every few minutes; reconnect) and raises FireRatingError when it can't
        connect (for example when the server is busy: then check the rating now and then instead)."""
        url = f"{self.base}/v1/communities/{quote(slug)}/events"
        try:
            async with self._session.get(
                url,
                headers={"Accept": "text/event-stream"},
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=20, sock_read=90),
            ) as response:
                if response.status != 200:
                    raise FireRatingError(f"live connection refused ({response.status})")
                yield ""   # connected: the server sends only keep-alives until a change
                async for change in parse_events(response.content):
                    yield change
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise FireRatingError(str(err)) from err

    async def _get(self, path: str) -> dict[str, Any]:
        try:
            async with self._session.get(
                self.base + path, headers={"Accept": "application/json"}, timeout=TIMEOUT
            ) as response:
                if response.status != 200:
                    raise FireRatingError(f"{path} answered {response.status}")
                return await response.json()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise FireRatingError(str(err)) from err


async def parse_events(lines: aiohttp.StreamReader | Any) -> AsyncIterator[str]:
    """Server-sent events, reduced to what Fire Rating sends: a "rating" event whose data is a change id.
    Comments (keep-alives) and other events are skipped."""
    event = None
    data: list[str] = []
    async for raw in lines:
        line = raw.decode("utf-8").rstrip("\r\n") if isinstance(raw, bytes) else str(raw).rstrip("\r\n")
        if line == "":
            if event == "rating" and data:
                yield "\n".join(data).strip()
            event, data = None, []
        elif line.startswith(":"):
            continue
        elif line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:].strip())


def rgb(color: str | None) -> list[int] | None:
    """A #RRGGBB colour as [r, g, b] for lights; None when it isn't one."""
    if not color or len(color) != 7 or not color.startswith("#"):
        return None
    try:
        return [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    except ValueError:
        return None
