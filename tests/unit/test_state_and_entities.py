"""Exercise real coordinator/entity code with offline HA lifecycle stand-ins.

Only HA imports are substituted. Production classes, constructors, setup paths,
properties and write methods execute unchanged; no HA package is imported.
"""

from __future__ import annotations

import ast
import asyncio
from datetime import datetime
from enum import IntFlag
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock

_ROOT = Path(__file__).resolve().parents[2] / "custom_components" / "epson_ef"
if "epson_ef" not in sys.modules:
    pkg = types.ModuleType("epson_ef")
    pkg.__path__ = [str(_ROOT)]
    sys.modules["epson_ef"] = pkg

from epson_ef.api import EpsonApiCommandFailed  # noqa: E402


class _Entity:
    def __init__(self):
        self.state_writes = 0
        self.restored_state = None

    async def async_added_to_hass(self):
        pass

    async def async_get_last_state(self):
        return self.restored_state

    def async_write_ha_state(self):
        self.state_writes += 1

    @property
    def available(self):
        return True

    @property
    def native_value(self):
        return self._attr_native_value

    @property
    def is_on(self):
        return self._attr_is_on

    @property
    def current_option(self):
        return self._attr_current_option


class _CoordinatorEntity(_Entity):
    def __class_getitem__(cls, _):
        return cls

    def __init__(self, coordinator):
        super().__init__()
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success and super().available

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.coordinator.listeners.append(self.async_write_ha_state)


class _Coordinator:
    def __class_getitem__(cls, _):
        return cls

    def __init__(self, *args, **kwargs):
        self.data = None
        self.last_update_success = True
        self.listeners = []
        self.refresh_requests = 0

    def async_update_listeners(self):
        for listener in self.listeners:
            listener()

    async def async_shutdown(self):
        pass

    async def async_request_refresh(self):
        self.refresh_requests += 1


class _Features(IntFlag):
    TURN_ON = 1
    TURN_OFF = 2
    VOLUME_STEP = 4
    VOLUME_MUTE = 8
    PLAY = 16
    PAUSE = 32
    PREVIOUS_TRACK = 64
    NEXT_TRACK = 128


class _HomeAssistantError(Exception):
    pass


def _load(filename, **symbols):
    """Load a full production module, substituting only its HA dependencies."""
    tree = ast.parse((_ROOT / filename).read_text())
    tree.body = [
        node
        for node in tree.body
        if not (
            isinstance(node, ast.ImportFrom)
            and (
                (node.module or "").startswith("homeassistant")
                or (node.level == 1 and node.module in ("coordinator", "entity"))
            )
        )
    ]
    namespace = {
        "__name__": f"epson_ef.offline_{filename[:-3]}",
        "__package__": "epson_ef",
        "HomeAssistantError": _HomeAssistantError,
        **symbols,
    }
    exec(compile(tree, str(_ROOT / filename), "exec"), namespace)
    return types.SimpleNamespace(**namespace)


_coordinator = _load(
    "coordinator.py",
    DataUpdateCoordinator=_Coordinator,
    UpdateFailed=_HomeAssistantError,
    callback=lambda fn: fn,
    dt_util=types.SimpleNamespace(now=lambda tz: datetime.now(tz)),
)
_entity = _load(
    "entity.py",
    CoordinatorEntity=_CoordinatorEntity,
    DeviceInfo=dict,
    Ef50Coordinator=_coordinator.Ef50Coordinator,
)
_symbols = {
    "EpsonEntity": _entity.EpsonEntity,
    "RestoreEntity": type("RestoreEntity", (_Entity,), {}),
    "NumberMode": types.SimpleNamespace(BOX="box", SLIDER="slider"),
    "EntityCategory": types.SimpleNamespace(CONFIG="config", DIAGNOSTIC="diagnostic"),
    "UnitOfLength": types.SimpleNamespace(METERS="m"),
    "MediaPlayerEntityFeature": _Features,
    "MediaPlayerState": types.SimpleNamespace(ON="on", OFF="off"),
    "SensorDeviceClass": types.SimpleNamespace(
        DURATION="duration", DISTANCE="distance"
    ),
    "SensorStateClass": types.SimpleNamespace(
        TOTAL_INCREASING="total_increasing", MEASUREMENT="measurement"
    ),
    "BinarySensorDeviceClass": types.SimpleNamespace(CONNECTIVITY="connectivity"),
}
for _name in (
    "NumberEntity",
    "SwitchEntity",
    "SelectEntity",
    "SensorEntity",
    "BinarySensorEntity",
    "ButtonEntity",
    "MediaPlayerEntity",
):
    _symbols[_name] = type(_name, (_Entity,), {})
_platforms = {
    name: _load(name + ".py", **_symbols)
    for name in (
        "number",
        "switch",
        "select",
        "sensor",
        "binary_sensor",
        "button",
        "media_player",
    )
}


def _make_coordinator():
    api = types.SimpleNamespace(
        probe_state=AsyncMock(return_value=("on", (10, 20))),
        get_diagnostics=AsyncMock(return_value={"color_gain": "81 90 100"}),
        get_settings=AsyncMock(return_value={"light_output": "100"}),
        get_product_name=AsyncMock(return_value="HB71"),
        get_standby_mode=AsyncMock(return_value="0"),
        set_color_gain=AsyncMock(),
        set_light_output=AsyncMock(),
        set_setting=AsyncMock(),
        set_ambient_light=AsyncMock(),
        set_test_pattern=AsyncMock(),
        set_ambient_brightness=AsyncMock(),
        set_ambient_mode=AsyncMock(),
        press_button=AsyncMock(),
    )
    api.slow_read_plan = lambda awake=True: (
        ("diag", "settings", "product", "standby_mode") if awake else ("standby_mode",)
    )

    async def read_slow_state(read, *, timeout):
        methods = {
            "diag": api.get_diagnostics,
            "settings": api.get_settings,
            "product": api.get_product_name,
            "standby_mode": api.get_standby_mode,
        }
        return {read: await methods[read]()}

    api.read_slow_state = AsyncMock(side_effect=read_slow_state)
    coordinator = _coordinator.Ef50Coordinator(None, api, 15)
    coordinator.data = {
        "state": "on",
        "settings": {"light_output": "100"},
        "diag": {"color_gain": "81 90 100"},
    }
    return coordinator


class SnapshotTests(unittest.IsolatedAsyncioTestCase):
    async def test_commit_copies_snapshot_and_notifies_every_listener_without_marking_online(
        self,
    ):
        c = _make_coordinator()
        c.last_update_success = False
        old = c.data
        seen = []
        c.listeners.extend([lambda: seen.append(c.data), lambda: seen.append(c.data)])
        patch = {"light_output": "55"}
        c.async_commit_state(settings=patch)
        patch["light_output"] = "changed outside"
        self.assertEqual(old["settings"]["light_output"], "100")
        self.assertEqual(c.data["settings"]["light_output"], "55")
        self.assertIsNot(c.data["diag"], old["diag"])
        self.assertEqual(len(seen), 2)
        self.assertTrue(all(snapshot is c.data for snapshot in seen))
        self.assertFalse(c.last_update_success)
        self.assertEqual(c.refresh_requests, 0)

    async def test_inflight_poll_preserves_new_writes_but_accepts_unrelated_readings(
        self,
    ):
        c = _make_coordinator()
        reached, resume = asyncio.Event(), asyncio.Event()

        async def read_settings():
            reached.set()
            await resume.wait()
            return {"light_output": "100", "refresh_timer": "4"}

        c.api.get_settings.side_effect = read_settings
        c.data = await c._async_update_data()
        diagnostics = c._diagnostic_task
        await asyncio.wait_for(reached.wait(), 1)
        c.async_commit_state(
            settings={"light_output": "55"},
            diag={"color_gain": "120 130 100"},
            state="off",
        )
        resume.set()
        await diagnostics
        result = c.data
        self.assertEqual(
            result["settings"], {"light_output": "55", "refresh_timer": "4"}
        )
        self.assertEqual(result["diag"]["color_gain"], "120 130 100")
        self.assertEqual(result["state"], "off")
        self.assertEqual(result["product"], "HB71")
        # A later poll is allowed to reconcile with an actually newer reading.
        c.api.get_settings.side_effect = None
        c.api.get_settings.return_value = {"light_output": "60"}
        c.data = result
        c._poll_count = 11
        c.data = await c._async_update_data()
        await c._diagnostic_task
        self.assertEqual(c.data["settings"]["light_output"], "60")

    async def test_fast_poll_carries_forward_failed_or_unqueried_readings_without_aliasing(
        self,
    ):
        c = _make_coordinator()
        c._poll_count = 1
        c.api.probe_state.return_value = ("off", None)
        before = c.data
        result = await c._async_update_data()
        self.assertEqual(result["settings"], before["settings"])
        self.assertIsNot(result["settings"], before["settings"])
        self.assertIsNot(result["diag"], before["diag"])
        c.api.get_diagnostics.assert_not_awaited()

    async def test_concurrent_rgb_writes_keep_both_changes(self):
        c = _make_coordinator()
        calls = []

        async def write(*rgb):
            await asyncio.sleep(0)
            calls.append(rgb)

        c.api.set_color_gain.side_effect = write
        await asyncio.gather(
            c.async_set_color_gain_channel(0, 120),
            c.async_set_color_gain_channel(1, 130),
        )
        self.assertEqual(calls, [(120, 90, 100), (120, 130, 100)])
        self.assertEqual(c.color_gain, (120, 130, 100))

    async def test_failed_rgb_write_has_no_state_or_notification_side_effect(self):
        c = _make_coordinator()
        old = c.data
        notified = []
        c.listeners.append(lambda: notified.append(True))
        c.api.set_color_gain.side_effect = EpsonApiCommandFailed("FAIL")
        with self.assertRaises(EpsonApiCommandFailed):
            await c.async_set_color_gain_channel(0, 120)
        self.assertIs(c.data, old)
        self.assertEqual(notified, [])


class EntityAssemblyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.c = _make_coordinator()
        self.entry = types.SimpleNamespace(
            entry_id="entry", data={"name": "Living room"}
        )
        self.by_platform = {}
        hass = types.SimpleNamespace(
            data={
                "epson_ef": {
                    "entry": {
                        "coordinator": self.c,
                        "base_id": "SERIAL",
                    }
                }
            }
        )
        for name, module in _platforms.items():
            entities = []
            await module.async_setup_entry(hass, self.entry, entities.extend)
            self.by_platform[name] = entities

    async def test_all_35_entities_keep_their_unique_ids(self):
        expected = {
            "media_player": {"SERIAL"},
            "sensor": {"SERIAL-light_hours", "SERIAL-distance"},
            "binary_sensor": {"SERIAL-connectivity"},
            "number": {
                "SERIAL-number-" + key
                for key in (
                    "light_output",
                    "refresh_timer",
                    "focus_position",
                    "ambient_brightness",
                    "color_gain_red",
                    "color_gain_green",
                    "color_gain_blue",
                )
            },
            "switch": {
                "SERIAL-setting-" + key
                for key in (
                    "auto_correction",
                    "auto_fit_wall_color",
                    "movement_sensor",
                    "smart_eye_protection",
                    "startup_correction",
                    "vmute",
                    "ambient_light",
                    "welcome_light",
                    "touch_sensor_light",
                    "test_pattern",
                )
            },
            "select": {
                "SERIAL-setting-" + key
                for key in ("dynamic_contrast", "projection", "picture_preference")
            }
            | {"SERIAL-select-ambient_mode"},
            "button": {
                "SERIAL-button-" + key
                for key in (
                    "home",
                    "back",
                    "menu",
                    "auto_focus",
                    "zoom_in",
                    "zoom_out",
                    "shift_up",
                    "shift_down",
                    "shift_left",
                    "shift_right",
                )
            },
        }
        self.assertEqual(sum(map(len, self.by_platform.values())), 35)
        for name, entities in self.by_platform.items():
            with self.subTest(platform=name):
                self.assertEqual(
                    {entity._attr_unique_id for entity in entities}, expected[name]
                )

    async def test_shared_metadata_updates_and_offline_exceptions_are_preserved(self):
        self.c.last_update_success = False
        self.c.async_commit_state(product="New model")
        for name, entities in self.by_platform.items():
            for entity in entities:
                with self.subTest(entity=entity._attr_unique_id):
                    self.assertEqual(
                        entity.device_info,
                        {
                            "identifiers": {("epson_ef", "SERIAL")},
                            "name": "Living room",
                            "manufacturer": "EPSON",
                            "model": "New model",
                        },
                    )
                    self.assertEqual(
                        entity.available, name in ("button", "binary_sensor")
                    )

    async def test_write_notifies_sibling_entities_and_failure_does_not_publish(self):
        numbers = self.by_platform["number"]
        player = self.by_platform["media_player"][0]
        light = numbers[0]
        for entity in (light, player):
            await entity.async_added_to_hass()
        await light.async_set_native_value(55)
        self.assertEqual(light.native_value, 55)
        self.assertEqual(player.extra_state_attributes["light_output"], "55")
        self.assertEqual((light.state_writes, player.state_writes), (1, 1))
        self.c.api.set_light_output.side_effect = EpsonApiCommandFailed("FAIL")
        with self.assertRaises(_HomeAssistantError):
            await light.async_set_native_value(60)
        self.assertEqual(light.native_value, 55)
        self.assertEqual((light.state_writes, player.state_writes), (1, 1))


if __name__ == "__main__":
    unittest.main()
