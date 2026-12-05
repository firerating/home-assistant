"""Whether the community is in fire season (a rating is published and current)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import FireRatingConfigEntry
from .entity import FireRatingEntity


async def async_setup_entry(hass: HomeAssistant, entry: FireRatingConfigEntry, add: AddEntitiesCallback) -> None:
    add([InSeasonSensor(entry.runtime_data, "in_season")])


class InSeasonSensor(FireRatingEntity, BinarySensorEntity):
    """On in fire season; off in the off season or before the first rating."""

    _attr_icon = "mdi:calendar-range"

    @property
    def is_on(self) -> bool:
        return self.status == "ACTIVE"
