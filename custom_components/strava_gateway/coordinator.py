"""Fetches everything the sensors show in one pass."""

import logging
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import GatewayAuthError, GatewayClient, GatewayError
from .const import DOMAIN, RECENT_ACTIVITIES, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type GatewayConfigEntry = ConfigEntry[GatewayCoordinator]


@dataclass
class GatewayData:
    """One reading of the gateway."""

    # The newest activity of all, with details.
    latest: dict[str, Any] | None = None
    # The newest activity of each sport type, as listed.
    by_sport: dict[str, dict[str, Any]] = field(default_factory=dict)
    stats: dict[str, Any] | None = None


class GatewayCoordinator(DataUpdateCoordinator[GatewayData]):
    """Polls one gateway."""

    config_entry: GatewayConfigEntry

    def __init__(self, hass: HomeAssistant, entry: GatewayConfigEntry, client: GatewayClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.client = client

    async def _async_update_data(self) -> GatewayData:
        try:
            activities = await self.client.activities(RECENT_ACTIVITIES)
            data = GatewayData()
            for activity in activities:
                data.by_sport.setdefault(activity["sport_type"], activity)
            if activities:
                data.latest = await self.client.activity(activities[0]["id"]) or activities[0]
            if athlete := await self.client.athlete():
                data.stats = await self.client.stats(athlete["id"])
            return data
        except GatewayAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GatewayError as err:
            raise UpdateFailed(str(err)) from err
