"""Writable projector settings exposed as selects."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .api import EpsonApiError
from .const import (
    AMBIENT_MODE_OPTIONS,
    DOMAIN,
    WRITABLE_SELECTS,
    SettingDefinition,
)
from .coordinator import Ef50Coordinator
from .entity import EpsonEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            Ef50ConfigSelect(entry, data["coordinator"], data["base_id"], definition)
            for definition in WRITABLE_SELECTS
        ]
    )
    async_add_entities(
        [Ef50AmbientModeSelect(entry, data["coordinator"], data["base_id"])]
    )


class Ef50ConfigSelect(EpsonEntity, SelectEntity):
    """通用固件设置选择器。

    有标签映射时选项显示语义名(如 正投/吊装),原始 API 值保留在
    extra_state_attributes.raw_value;无映射时选项即原始值。
    """

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: Ef50Coordinator,
        base_id: str,
        definition: SettingDefinition,
    ) -> None:
        super().__init__(
            entry, coordinator, base_id, suffix=f"setting-{definition.key}"
        )
        self._definition = definition
        self._suffix = definition.key
        self._attr_translation_key = definition.key
        self._attr_options = [option.label for option in definition.options]
        self._raw_to_option = {
            option.value: option.label for option in definition.options
        }
        self._option_to_raw = {
            option.label: option.value for option in definition.options
        }

    @property
    def current_option(self) -> str | None:
        raw = ((self.coordinator.data or {}).get("settings") or {}).get(self._suffix)
        if raw is None:
            return None
        return self._raw_to_option.get(raw, raw)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        raw = ((self.coordinator.data or {}).get("settings") or {}).get(self._suffix)
        return {"raw_value": raw}

    async def async_select_option(self, option: str) -> None:
        if option not in self._option_to_raw:
            raise HomeAssistantError(f"未知的 {self._suffix} 选项: {option}")
        raw = self._option_to_raw.get(option, option)
        try:
            await self.coordinator.api.set_setting(self._definition, raw)
        except EpsonApiError as err:
            raise HomeAssistantError(f"写入 {self._suffix} 失败: {err}") from err
        self.coordinator.async_commit_state(settings={self._suffix: raw})
        await self.coordinator.async_request_refresh()


class Ef50AmbientModeSelect(EpsonEntity, SelectEntity, RestoreEntity):
    """氛围灯光效模式(CONFIG_SET_AMBIENT_LIGHT "1 <mode> 48")。

    MODE1..4 = 固件光效槽 3..6(槽 11 是小程序的临时预览配置,故意不暴露)。
    无读通路,实体为乐观状态。
    """

    _attr_translation_key = "ambient_mode"
    _attr_icon = "mdi:wall-sconce-round"
    _attr_options = [definition.label for definition in AMBIENT_MODE_OPTIONS]

    def __init__(
        self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str
    ) -> None:
        super().__init__(entry, coordinator, base_id, suffix="select-ambient_mode")
        self._option_to_mode = {
            definition.label: definition.mode for definition in AMBIENT_MODE_OPTIONS
        }
        self._attr_current_option: str | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in self._attr_options:
            self._attr_current_option = last_state.state

    @property
    def assumed_state(self) -> bool:
        # 状态不可读,明确标记为假设状态
        return True

    async def async_select_option(self, option: str) -> None:
        mode = self._option_to_mode.get(option)
        if mode is None:
            raise HomeAssistantError(f"未知的氛围灯模式选项: {option}")
        try:
            await self.coordinator.api.set_ambient_mode(mode)
        except EpsonApiError as err:
            raise HomeAssistantError(
                f"设置氛围灯模式失败(投影仪需处于唤醒状态): {err}"
            ) from err
        self._attr_current_option = option
        self.async_write_ha_state()
