"""The rating (its name, with everything about it as attributes), its level as a number, and the common danger
level (low to extreme) for automations that work in any community."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import FireRatingConfigEntry
from .api import rgb
from .const import GENERIC_LEVELS
from .entity import FireRatingEntity

STATUS_WORDS = {"OFF_SEASON": "Off season", "NOT_YET_SET": "No rating yet"}


async def async_setup_entry(hass: HomeAssistant, entry: FireRatingConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    add([RatingSensor(coordinator, "rating"), LevelSensor(coordinator, "level"), DangerSensor(coordinator, "danger")])


class RatingSensor(FireRatingEntity, SensorEntity):
    """The level's name ("High early shift"); "Off season" or "No rating yet" when there's none."""

    _attr_icon = "mdi:fire-alert"

    @property
    def native_value(self) -> str:
        return self.rating.get("label") or STATUS_WORDS.get(self.status, "No rating")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        r = self.rating
        community = (self.coordinator.data or {}).get("community") or {}
        return {
            "status": self.status.lower(),
            "color": r.get("color"),
            "rgb_color": rgb(r.get("color")),
            "text_color": r.get("textColor"),
            "position": r.get("position"),
            "level_count": r.get("levelCount"),
            "generic_level": (r.get("genericLevel") or "").lower() or None,
            "since": r.get("effectiveAt"),
            "summary": r.get("summary"),
            "note": r.get("note"),
            "not_allowed": r.get("notAllowed") or [],
            "allowed": r.get("allowed") or [],
            "footer": r.get("footer"),
            "details_url": r.get("detailsUrl"),
            "issued_by": community.get("issuingBody"),
            "live": self.coordinator.connected,
        }


class LevelSensor(FireRatingEntity, SensorEntity):
    """The level as a number (1 is the lowest), for "at or above" automations."""

    _attr_icon = "mdi:stairs-up"

    @property
    def native_value(self) -> int | None:
        return self.rating.get("position")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"level_count": self.rating.get("levelCount")}


class DangerSensor(FireRatingEntity, SensorEntity):
    """Low, moderate, high or extreme: the same four words in every community, whatever its own scale."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = GENERIC_LEVELS
    _attr_icon = "mdi:fire"

    @property
    def native_value(self) -> str | None:
        level = (self.rating.get("genericLevel") or "").lower()
        return level if level in GENERIC_LEVELS else None
