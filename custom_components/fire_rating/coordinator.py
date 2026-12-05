"""Keeps one community's rating current: a live connection to Fire Rating (a change arrives within a second or
two), and a quiet check every few minutes in case it drops, as the website's widgets do. Fires an event on Home
Assistant's bus when the rating changes, for device triggers and automations."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FireRatingApi, FireRatingError
from .const import (
    CHECK_CONNECTED,
    CHECK_DISCONNECTED,
    CONF_COMMUNITY,
    CONF_LANGUAGE,
    DOMAIN,
    EVENT_RATING_CHANGED,
    RECONNECT_FIRST,
    RECONNECT_MAX,
)

_LOGGER = logging.getLogger(__name__)


class FireRatingCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """The rating of the community a config entry follows."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: FireRatingApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_COMMUNITY]}",
            update_interval=timedelta(seconds=CHECK_DISCONNECTED),
        )
        self.api = api
        self.slug: str = entry.data[CONF_COMMUNITY]
        self.connected = False

    @property
    def language(self) -> str | None:
        chosen = self.config_entry.options.get(CONF_LANGUAGE, "auto")
        if chosen == "auto":
            return (self.hass.config.language or "en").split("-")[0]
        return chosen

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await self.api.rating(self.slug, self.language)
        except FireRatingError as err:
            raise UpdateFailed(f"Fire Rating can't be reached: {err}") from err
        self._announce(self.data, data)
        return data

    def _announce(self, before: dict[str, Any] | None, after: dict[str, Any]) -> None:
        """Fires fire_rating_rating_changed with what kind of change it was (not on the first read)."""
        if before is None:
            return
        old, new = before.get("rating") or {}, after.get("rating") or {}
        was_on, is_on = before.get("status") == "ACTIVE", after.get("status") == "ACTIVE"
        kinds: list[str] = []
        if old.get("changeId") != new.get("changeId") and new:
            kinds.append("changed")
            if old and new.get("position", 0) > old.get("position", 0):
                kinds.append("went_up")
            elif old and new.get("position", 0) < old.get("position", 0):
                kinds.append("went_down")
        if is_on and not was_on:
            kinds.append("season_started")
        if was_on and not is_on and after.get("status") == "OFF_SEASON":
            kinds.append("season_ended")
        if not kinds:
            return
        # The entry's own device (one per entry): no lookup by identifier, which Home Assistant is deprecating.
        devices = dr.async_entries_for_config_entry(dr.async_get(self.hass), self.config_entry.entry_id)
        device = devices[0] if devices else None
        for kind in kinds:
            self.hass.bus.async_fire(
                EVENT_RATING_CHANGED,
                {
                    "device_id": device.id if device else None,
                    "community": self.slug,
                    "type": kind,
                    "label": new.get("label"),
                    "position": new.get("position"),
                    "generic_level": (new.get("genericLevel") or "").lower() or None,
                    "color": new.get("color"),
                    "previous_label": old.get("label"),
                },
            )

    async def listen(self) -> None:
        """The live connection, for as long as the entry is loaded: each announcement triggers a read of the rating.
        The server ends a connection every few minutes (reconnect at once) and may refuse when busy (wait, doubling)."""
        wait = RECONNECT_FIRST
        while True:
            try:
                async for change in self.api.events(self.slug):
                    if not self.connected:
                        self._set_connected(True)
                        wait = RECONNECT_FIRST
                        self.async_update_listeners()   # "live" shows at once
                    if change:
                        await self._read_change(change)
                # The server closed it (its time limit): reconnect straight away, and catch anything missed.
                self._set_connected(False)
                await self.async_refresh()
                await asyncio.sleep(1)
            except FireRatingError as err:
                self._set_connected(False)
                _LOGGER.debug("Fire Rating live connection for %s: %s; retrying in %s s", self.slug, err, wait)
                await asyncio.sleep(wait)
                wait = min(wait * 2, RECONNECT_MAX)

    async def _read_change(self, change_id: str) -> None:
        """An announced change, read at its own address so the CDN's copy of /rating (up to a minute old after a
        publish) can't hide it. Replaced already, or unreadable: read /rating as usual."""
        try:
            data = await self.api.live_rating(self.slug, change_id, self.language)
        except FireRatingError as err:
            _LOGGER.debug("Fire Rating change %s for %s: %s", change_id, self.slug, err)
            data = None
        if data is None:
            await self.async_refresh()
            return
        self._announce(self.data, data)
        self.async_set_updated_data(data)

    def _set_connected(self, connected: bool) -> None:
        self.connected = connected
        self.update_interval = timedelta(seconds=CHECK_CONNECTED if connected else CHECK_DISCONNECTED)
