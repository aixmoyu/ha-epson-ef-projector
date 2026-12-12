"""Connectivity sensor for automations (offline detection)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import Ef50Coordinator
from .entity import EpsonEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [Ef50ConnectivitySensor(entry, data["coordinator"], data["base_id"])]
    )


class Ef50ConnectivitySensor(EpsonEntity, BinarySensorEntity):
    """On while the projector's HTTP API answers."""

    _attr_translation_key = "connectivity"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(
        self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str
    ) -> None:
        super().__init__(entry, coordinator, base_id, suffix="connectivity")

    @property
    def available(self) -> bool:
        # A connectivity sensor must stay available so it can report "off".
        return True

    @property
    def is_on(self) -> bool:
        return self.coordinator.last_update_success
