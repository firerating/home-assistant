"""Setup: choose a province, then a community from Fire Rating's list. No account or key. With Home Assistant's
"Advanced" section, the server too (staging, for testing). Options: the language of the rating's words."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import SelectOptionDict, SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .api import FireRatingApi, FireRatingError
from .const import (
    CONF_COMMUNITY,
    CONF_LANGUAGE,
    CONF_REGION,
    CONF_SERVER,
    DEFAULT_SERVER,
    DOMAIN,
    LANGUAGES,
    REGIONS,
    SERVERS,
)


def _choice(options: dict[str, str]) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=k, label=v) for k, v in options.items()],
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


class FireRatingConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adds one community; add the integration again for another (home and the cabin)."""

    VERSION = 1

    def __init__(self) -> None:
        self._server = DEFAULT_SERVER
        self._communities: list[dict[str, Any]] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._server = (user_input.get("advanced") or {}).get(CONF_SERVER, DEFAULT_SERVER)
            return await self._load(user_input[CONF_REGION])
        fields: dict[Any, Any] = {
            vol.Required(CONF_REGION, default="CA-BC"): _choice(REGIONS),
            vol.Required("advanced"): section(
                vol.Schema(
                    {vol.Required(CONF_SERVER, default=DEFAULT_SERVER): _choice({k: k.title() for k in SERVERS})}
                ),
                {"collapsed": True},
            ),
        }
        return self.async_show_form(step_id="user", data_schema=vol.Schema(fields))

    async def _load(self, region: str) -> ConfigFlowResult:
        api = FireRatingApi(async_get_clientsession(self.hass), SERVERS[self._server])
        try:
            self._communities = await api.communities(region)
        except FireRatingError:
            return self.async_abort(reason="cannot_connect")
        if not self._communities:
            return self.async_abort(reason="no_communities")
        return await self.async_step_community()

    async def async_step_community(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            slug = user_input[CONF_COMMUNITY]
            await self.async_set_unique_id(f"{self._server}:{slug}")
            self._abort_if_unique_id_configured()
            chosen = next(c for c in self._communities if c["slug"] == slug)
            return self.async_create_entry(
                title=chosen["name"], data={CONF_SERVER: self._server, CONF_COMMUNITY: slug}
            )
        names = {c["slug"]: f'{c["name"]} ({c.get("issuingBody") or ""})'.replace(" ()", "") for c in self._communities}
        return self.async_show_form(
            step_id="community", data_schema=vol.Schema({vol.Required(CONF_COMMUNITY): _choice(names)})
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return FireRatingOptionsFlow()


class FireRatingOptionsFlow(OptionsFlow):
    """The rating's words in English or French (or Home Assistant's own language)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_LANGUAGE, "auto")
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(CONF_LANGUAGE, default=current): _choice(LANGUAGES)}),
        )
