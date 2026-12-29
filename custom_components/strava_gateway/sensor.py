"""Sensors: the latest activity, the latest of each sport, and totals."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength, UnitOfPower, UnitOfSpeed, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import GatewayConfigEntry, GatewayCoordinator


@dataclass(frozen=True, kw_only=True)
class ActivitySensorDescription(SensorEntityDescription):
    """One value of the latest activity."""

    value: Callable[[dict[str, Any]], StateType | datetime]


def _field(key: str) -> Callable[[dict[str, Any]], StateType]:
    return lambda activity: activity.get(key)


LATEST: tuple[ActivitySensorDescription, ...] = (
    ActivitySensorDescription(
        key="start",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda activity: dt_util.parse_datetime(activity["start_date"]),
    ),
    ActivitySensorDescription(
        key="distance",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=2,
        value=_field("distance"),
    ),
    ActivitySensorDescription(
        key="moving_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        value=_field("moving_time"),
    ),
    ActivitySensorDescription(
        key="elevation_gain",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=0,
        value=_field("total_elevation_gain"),
    ),
    ActivitySensorDescription(
        key="average_speed",
        device_class=SensorDeviceClass.SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        suggested_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        suggested_display_precision=1,
        value=_field("average_speed"),
    ),
    ActivitySensorDescription(
        key="average_heartrate",
        native_unit_of_measurement="bpm",
        suggested_display_precision=0,
        value=_field("average_heartrate"),
    ),
    ActivitySensorDescription(
        key="max_heartrate",
        native_unit_of_measurement="bpm",
        suggested_display_precision=0,
        value=_field("max_heartrate"),
    ),
    ActivitySensorDescription(
        key="average_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value=_field("average_watts"),
    ),
    ActivitySensorDescription(key="kudos", value=_field("kudos_count")),
)


@dataclass(frozen=True, kw_only=True)
class TotalSensorDescription(SensorEntityDescription):
    """One total of one sport over one period."""

    group: str
    field: str


_METRICS: tuple[tuple[str, str, dict[str, Any]], ...] = (
    ("activities", "count", {}),
    (
        "distance",
        "distance",
        {
            "device_class": SensorDeviceClass.DISTANCE,
            "native_unit_of_measurement": UnitOfLength.METERS,
            "suggested_unit_of_measurement": UnitOfLength.KILOMETERS,
            "suggested_display_precision": 1,
        },
    ),
    (
        "moving_time",
        "moving_time",
        {
            "device_class": SensorDeviceClass.DURATION,
            "native_unit_of_measurement": UnitOfTime.SECONDS,
            "suggested_unit_of_measurement": UnitOfTime.HOURS,
            "suggested_display_precision": 1,
            "entity_registry_enabled_default": False,
        },
    ),
    (
        "elevation_gain",
        "elevation_gain",
        {
            "device_class": SensorDeviceClass.DISTANCE,
            "native_unit_of_measurement": UnitOfLength.METERS,
            "suggested_display_precision": 0,
            "entity_registry_enabled_default": False,
        },
    ),
)

TOTALS: tuple[TotalSensorDescription, ...] = tuple(
    TotalSensorDescription(
        key=f"{period}_{sport}_{metric}",
        translation_key=f"{period}_{sport}_{metric}",
        group=f"{period}_{sport}_totals",
        field=name,
        # A total may shrink: the recent window moves and the year starts over.
        state_class=SensorStateClass.TOTAL,
        **options,
    )
    for period in ("recent", "ytd", "all")
    for sport in ("ride", "run", "swim")
    for metric, name, options in _METRICS
)


def _summary(activity: dict[str, Any]) -> dict[str, Any]:
    """The attributes that describe an activity."""
    keys = ("id", "sport_type", "start_date_local", "distance", "moving_time", "total_elevation_gain", "gear_id")
    attributes = {key: activity.get(key) for key in keys}
    attributes["url"] = f"https://www.strava.com/activities/{activity['id']}"
    return attributes


async def async_setup_entry(
    hass: HomeAssistant, entry: GatewayConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors; sports get theirs when they first appear."""
    coordinator = entry.runtime_data
    async_add_entities(
        [LatestActivitySensor(coordinator)]
        + [LatestValueSensor(coordinator, description) for description in LATEST]
        + [TotalSensor(coordinator, description) for description in TOTALS]
    )
    known: set[str] = set()

    @callback
    def add_sports() -> None:
        new = set(coordinator.data.by_sport) - known
        known.update(new)
        async_add_entities(SportSensor(coordinator, sport) for sport in sorted(new))

    entry.async_on_unload(coordinator.async_add_listener(add_sports))
    add_sports()


class GatewaySensor(CoordinatorEntity[GatewayCoordinator], SensorEntity):
    """A sensor of one gateway."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: GatewayCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Strava",
            manufacturer="strava-gateway",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.client.url,
        )


class LatestActivitySensor(GatewaySensor):
    """The name of the newest activity, with the rest as attributes."""

    _attr_translation_key = "latest_activity"
    # The description is free text; the recorder need not keep its history.
    _unrecorded_attributes = frozenset({"description"})

    def __init__(self, coordinator: GatewayCoordinator) -> None:
        super().__init__(coordinator, "latest_activity")

    @property
    def native_value(self) -> str | None:
        activity = self.coordinator.data.latest
        return activity["name"][:255] if activity else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        activity = self.coordinator.data.latest
        if not activity:
            return None
        return _summary(activity) | {"description": activity.get("description")}


class LatestValueSensor(GatewaySensor):
    """One value of the newest activity."""

    entity_description: ActivitySensorDescription

    def __init__(self, coordinator: GatewayCoordinator, description: ActivitySensorDescription) -> None:
        super().__init__(coordinator, f"latest_{description.key}")
        self.entity_description = description
        self._attr_translation_key = f"latest_{description.key}"

    @property
    def native_value(self) -> StateType | datetime:
        activity = self.coordinator.data.latest
        return self.entity_description.value(activity) if activity else None


class SportSensor(GatewaySensor):
    """The newest activity of one sport type."""

    _attr_translation_key = "latest_sport"

    def __init__(self, coordinator: GatewayCoordinator, sport: str) -> None:
        super().__init__(coordinator, f"sport_{sport}")
        self._sport = sport
        self._attr_translation_placeholders = {"sport": sport}

    @property
    def native_value(self) -> str | None:
        activity = self.coordinator.data.by_sport.get(self._sport)
        return activity["name"][:255] if activity else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        activity = self.coordinator.data.by_sport.get(self._sport)
        return _summary(activity) if activity else None


class TotalSensor(GatewaySensor):
    """A total from the athlete statistics."""

    entity_description: TotalSensorDescription

    def __init__(self, coordinator: GatewayCoordinator, description: TotalSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType:
        stats = self.coordinator.data.stats
        if not stats:
            return None
        return stats.get(self.entity_description.group, {}).get(self.entity_description.field)
