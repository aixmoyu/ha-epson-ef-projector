"""Shared identity and device metadata for the projector's entity platforms."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_NAME, DOMAIN
from .coordinator import Ef50Coordinator


class EpsonEntity(CoordinatorEntity[Ef50Coordinator]):
    """A projector entity; default availability follows coordinator health.

    Platforms retain their own state properties and RestoreEntity behavior.
    Buttons and connectivity deliberately override availability.
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: Ef50Coordinator,
        base_id: str,
        *,
        suffix: str | None = None,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._base_id = base_id
        self._attr_unique_id = base_id if suffix is None else f"{base_id}-{suffix}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._base_id)},
            name=self._entry.data.get("name", DEFAULT_NAME),
            manufacturer="EPSON",
            model=(self.coordinator.data or {}).get("product") or DEFAULT_NAME,
        )
