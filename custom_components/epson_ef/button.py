"""快捷按钮(NOTIFY / CONFIG_SET 通路:按键注入 + 功能触发 + 几何调整)。"""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import EpsonApiError
from .const import BUTTON_DEFS, DOMAIN, ButtonDefinition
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
            Ef50Button(entry, data["coordinator"], data["base_id"], definition)
            for definition in BUTTON_DEFS
        ]
    )


class Ef50Button(EpsonEntity, ButtonEntity):
    """发送一条 NOTIFY 命令(按键注入或功能触发)。"""

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: Ef50Coordinator,
        base_id: str,
        definition: ButtonDefinition,
    ) -> None:
        super().__init__(entry, coordinator, base_id, suffix=f"button-{definition.key}")
        self._definition = definition
        self._attr_translation_key = definition.key
        self._attr_icon = definition.icon

    @property
    def available(self) -> bool:
        # 离线时保留按钮,按下会得到明确错误而不是被禁用
        return True

    async def async_press(self) -> None:
        try:
            await self.coordinator.api.press_button(self._definition)
        except EpsonApiError as err:
            raise HomeAssistantError(
                f"按钮 {self._attr_translation_key} 执行失败: {err}"
            ) from err
