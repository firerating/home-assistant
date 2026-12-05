"""What every Fire Rating entity shares: the community as a device, and the coordinator's data."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FireRatingCoordinator


class FireRatingEntity(CoordinatorEntity[FireRatingCoordinator]):
    """One part of a community's rating."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FireRatingCoordinator, key: str) -> None:
        super().__init__(coordinator)
        community = (coordinator.data or {}).get("community") or {}
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}:{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.slug)},
            name=community.get("name", coordinator.slug),
            manufacturer=community.get("issuingBody") or "Fire Rating",
            model="Fire danger rating",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://firerating.ca",
        )

    @property
    def rating(self) -> dict[str, Any]:
        """The current rating's details; empty off season (when hidden) or before the first one."""
        return (self.coordinator.data or {}).get("rating") or {}

    @property
    def status(self) -> str:
        """ACTIVE, OFF_SEASON or NOT_YET_SET."""
        return (self.coordinator.data or {}).get("status") or "NOT_YET_SET"
