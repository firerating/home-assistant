"""Fire Rating: your community's fire danger rating in Home Assistant, the moment the fire department changes it."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FireRatingApi
from .const import CONF_SERVER, DEFAULT_SERVER, SERVERS
from .coordinator import FireRatingCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.IMAGE]

type FireRatingConfigEntry = ConfigEntry[FireRatingCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: FireRatingConfigEntry) -> bool:
    api = FireRatingApi(async_get_clientsession(hass), SERVERS[entry.data.get(CONF_SERVER, DEFAULT_SERVER)])
    coordinator = FireRatingCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # The live connection runs until the entry is unloaded (Home Assistant cancels the task then).
    entry.async_create_background_task(hass, coordinator.listen(), f"fire_rating live {coordinator.slug}")
    entry.async_on_unload(entry.add_update_listener(_options_changed))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FireRatingConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _options_changed(hass: HomeAssistant, entry: FireRatingConfigEntry) -> None:
    """A different language: read the rating again in it."""
    await hass.config_entries.async_reload(entry.entry_id)
