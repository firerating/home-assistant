"""The rating as a picture, the same one the website and signs show: the dial (on), the scale and the card (off
until enabled). Home Assistant fetches it again when the rating changes."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import FireRatingConfigEntry
from .coordinator import FireRatingCoordinator
from .entity import FireRatingEntity


async def async_setup_entry(hass: HomeAssistant, entry: FireRatingConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    add([RatingPicture(hass, coordinator, style, enabled) for style, enabled in
         (("dial", True), ("scale", False), ("card", False))])


class RatingPicture(FireRatingEntity, ImageEntity):
    """One style of the rating picture (PNG)."""

    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, coordinator: FireRatingCoordinator, style: str, enabled: bool) -> None:
        FireRatingEntity.__init__(self, coordinator, f"picture_{style}")
        ImageEntity.__init__(self, hass)
        self._style = style
        self._attr_entity_registry_enabled_default = enabled
        self._shown: tuple[str | None, str] | None = None
        self._update_picture()

    def _update_picture(self) -> None:
        shown = (self.rating.get("changeId"), self.status)
        if shown != self._shown:
            self._shown = shown
            # In season, the change's own address: fresh the moment it's published, not after the CDN purge.
            live = self.rating.get("changeId") if self.status == "ACTIVE" else None
            self._attr_image_url = self.coordinator.api.picture_url(
                self.coordinator.slug, self._style, self.coordinator.language, live
            )
            self._attr_image_last_updated = dt_util.utcnow()
            self._cached_image = None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_picture()
        super()._handle_coordinator_update()

    @property
    def image_last_updated(self) -> datetime | None:
        return self._attr_image_last_updated
