"""Exercise every entity's write/error paths against an independent device.

Only HA interfaces use the existing offline stand-ins; protocol and device state
are real HTTP plus the App-derived reference model. Real HA tests live separately.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import types
import unittest
from unittest.mock import AsyncMock, patch

from tests.unit.test_api import EpsonApi
from tests.unit.test_state_and_entities import _make_coordinator, _platforms, _HomeAssistantError
from tests.support.projector import CONTRACT, Fault, PjctlServer, VirtualClock


class EntityBehaviorTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = await PjctlServer().__aenter__()
        self.api = EpsonApi("127.0.0.1", self.server.port)
        self.c = _make_coordinator()
        self.c.api = self.api
        self.entry = types.SimpleNamespace(entry_id="entry", data={"name": "Projector"})
        self.entities = {}
        hass = types.SimpleNamespace(
            data={"epson_ef": {"entry": {"coordinator": self.c, "base_id": "SERIAL"}}}
        )
        for name, module in _platforms.items():
            items = []
            await module.async_setup_entry(hass, self.entry, items.extend)
            self.entities[name] = items
        self.by_key = {
            entity._attr_unique_id.removeprefix("SERIAL-"): entity
            for items in self.entities.values()
            for entity in items
        }
        with patch.dict(
            type(self.c)._run_diagnostics.__globals__, DIAGNOSTIC_READ_PAUSE=0
        ):
            self.c.data = await self.c._async_update_data()
            await self.c._diagnostic_task

    async def asyncTearDown(self):
        await self.c.async_shutdown()
        await self.api.close()
        await self.server.__aexit__()

    async def _assert_failed_write_preserves(self, entity, command, write, state):
        before, snapshot = state(), self.c.data
        writes = entity.state_writes
        self.server.faults.append(Fault(command, code=1))
        with self.assertRaises(_HomeAssistantError):
            await write()
        self.assertEqual(state(), before)
        self.assertIs(self.c.data, snapshot)
        self.assertEqual(entity.state_writes, writes)

    async def test_config_switch_round_trip(self):
        for key in CONTRACT["settings"]:
            if key not in ("dynamic_contrast", "projection", "picture_preference"):
                with self.subTest(setting=key):
                    entity = self.by_key["setting-" + key]
                    await entity.async_turn_on()
                    self.assertTrue(entity.is_on)
                    self.assertEqual(self.server.model.settings[key], "1")
                    await entity.async_turn_off()
                    self.assertFalse(entity.is_on)
                    self.assertEqual(self.server.model.settings[key], "0")

    async def test_config_switch_failure_does_not_publish(self):
        for key in CONTRACT["settings"]:
            if key not in ("dynamic_contrast", "projection", "picture_preference"):
                with self.subTest(setting=key):
                    entity = self.by_key["setting-" + key]
                    await self._assert_failed_write_preserves(
                        entity,
                        CONTRACT["settings"][key][1],
                        entity.async_turn_on,
                        lambda: entity.is_on,
                    )

    async def test_ambient_switch_round_trip(self):
        for key, kind in (
            ("ambient_light", 3),
            ("welcome_light", 4),
            ("touch_sensor_light", 5),
        ):
            with self.subTest(setting=key):
                entity = self.by_key["setting-" + key]
                await entity.async_turn_on()
                self.assertTrue(entity.is_on)
                self.assertEqual(self.server.model.ambient[kind], 1)
                await entity.async_turn_off()
                self.assertFalse(entity.is_on)
                self.assertEqual(self.server.model.ambient[kind], 0)

    async def test_ambient_switch_failure_does_not_publish(self):
        for key in ("ambient_light", "welcome_light", "touch_sensor_light"):
            with self.subTest(setting=key):
                entity = self.by_key["setting-" + key]
                await self._assert_failed_write_preserves(
                    entity,
                    "CONFIG_SET_AMBIENT_LIGHT",
                    entity.async_turn_on,
                    lambda: entity.is_on,
                )

    async def test_test_pattern_round_trip(self):
        entity = self.by_key["setting-test_pattern"]
        await entity.async_turn_on()
        self.assertTrue(entity.is_on)
        self.assertTrue(self.server.model.pattern)
        await entity.async_turn_off()
        self.assertFalse(entity.is_on)
        self.assertFalse(self.server.model.pattern)

    async def test_test_pattern_failure_does_not_publish(self):
        entity = self.by_key["setting-test_pattern"]
        await self._assert_failed_write_preserves(
            entity, "CONFIG_GET_ESCVP", entity.async_turn_on, lambda: entity.is_on
        )

    async def test_mapped_select_round_trip(self):
        for key in ("dynamic_contrast", "projection", "picture_preference"):
            entity = self.by_key["setting-" + key]
            for option, raw in zip(entity._attr_options, CONTRACT["settings"][key][2]):
                with self.subTest(setting=key, option=option):
                    await entity.async_select_option(option)
                    self.assertEqual(entity.current_option, option)
                    self.assertEqual(self.server.model.settings[key], raw)
                    self.assertEqual(entity.extra_state_attributes, {"raw_value": raw})

    async def test_mapped_select_failure_does_not_publish(self):
        for key in ("dynamic_contrast", "projection", "picture_preference"):
            with self.subTest(setting=key):
                entity = self.by_key["setting-" + key]
                await self._assert_failed_write_preserves(
                    entity,
                    CONTRACT["settings"][key][1],
                    lambda: entity.async_select_option(entity._attr_options[-1]),
                    lambda: entity.current_option,
                )

    async def test_mapped_select_invalid_label_never_reaches_device(self):
        for key in ("dynamic_contrast", "projection", "picture_preference"):
            with self.subTest(setting=key):
                entity = self.by_key["setting-" + key]
                count = len(self.server.requests)
                with self.assertRaises(_HomeAssistantError):
                    await entity.async_select_option("nonexistent")
                self.assertEqual(len(self.server.requests), count)

    async def test_ambient_mode_round_trip(self):
        entity = self.by_key["select-ambient_mode"]
        for option, slot in (("模式1", 3), ("模式2", 4), ("模式3", 5), ("模式4", 6)):
            with self.subTest(option=option):
                await entity.async_select_option(option)
                self.assertEqual(entity.current_option, option)
                self.assertEqual(self.server.model.ambient[1], slot)

    async def test_ambient_mode_failure_does_not_publish(self):
        entity = self.by_key["select-ambient_mode"]
        await self._assert_failed_write_preserves(
            entity,
            "CONFIG_SET_AMBIENT_LIGHT",
            lambda: entity.async_select_option("模式2"),
            lambda: entity.current_option,
        )

    async def test_ambient_mode_invalid_label_never_reaches_device(self):
        entity = self.by_key["select-ambient_mode"]
        count = len(self.server.requests)
        with self.assertRaises(_HomeAssistantError):
            await entity.async_select_option("nonexistent")
        self.assertEqual(len(self.server.requests), count)

    async def test_light_output_write_publishes_measured_value(self):
        entity = self.by_key["number-light_output"]
        await entity.async_set_native_value(55)
        self.assertEqual(entity.native_value, 55)
        self.assertEqual(self.server.model.light_output, 55)
        self.assertEqual(entity.extra_state_attributes, {"raw_value": "55"})

    async def test_light_output_failure_does_not_publish(self):
        entity = self.by_key["number-light_output"]
        await self._assert_failed_write_preserves(
            entity,
            "CONFIG_SET_LIGHT_OUTPUT",
            lambda: entity.async_set_native_value(55),
            lambda: entity.native_value,
        )

    async def test_refresh_timer_write_publishes_hours(self):
        entity = self.by_key["number-refresh_timer"]
        await entity.async_set_native_value(12)
        self.assertEqual(entity.native_value, 12)
        self.assertEqual(self.server.model.refresh_timer, 12)
        self.assertEqual(entity.extra_state_attributes, {"raw_value": "12"})

    async def test_refresh_timer_failure_does_not_publish(self):
        entity = self.by_key["number-refresh_timer"]
        await self._assert_failed_write_preserves(
            entity,
            "CONFIG_SET_REFRESH",
            lambda: entity.async_set_native_value(12),
            lambda: entity.native_value,
        )

    async def test_focus_write_publishes_actual_readback(self):
        clock = VirtualClock()
        self.server.model.clock, self.server.model.focus_updated = clock.now, 0
        entity = self.by_key["number-focus_position"]
        with patch("epson_ef.api.asyncio.sleep", clock.sleep):
            await entity.async_set_native_value(150)
        self.assertLessEqual(abs(entity.native_value - 150), 3)
        self.assertEqual(entity.native_value, round(self.server.model.focus_position))
        self.assertEqual(self.server.model.focus_direction, 0)

    async def test_focus_unreadable_position_does_not_publish(self):
        entity = self.by_key["number-focus_position"]
        await self._assert_failed_write_preserves(
            entity,
            "CONFIG_GET_FOCUS",
            lambda: entity.async_set_native_value(150),
            lambda: entity.native_value,
        )

    async def test_focus_motor_error_does_not_publish(self):
        entity = self.by_key["number-focus_position"]
        await self._assert_failed_write_preserves(
            entity,
            "CONFIG_SET_FOCUS",
            lambda: entity.async_set_native_value(150),
            lambda: entity.native_value,
        )
        self.assertEqual(self.server.model.focus_direction, 0)

    async def test_ambient_brightness_write_publishes_assumed_value(self):
        entity = self.by_key["number-ambient_brightness"]
        await entity.async_set_native_value(78)
        self.assertEqual(entity.native_value, 78)
        self.assertEqual(self.server.model.ambient[9], 199)
        self.assertTrue(entity.assumed_state)

    async def test_ambient_brightness_failure_does_not_publish(self):
        entity = self.by_key["number-ambient_brightness"]
        await self._assert_failed_write_preserves(
            entity,
            "CONFIG_SET_AMBIENT_LIGHT",
            lambda: entity.async_set_native_value(78),
            lambda: entity.native_value,
        )

    async def test_color_gain_channel_write_preserves_other_channels(self):
        for key, channel, value in (
            ("red", 0, 120),
            ("green", 1, 130),
            ("blue", 2, 140),
        ):
            with self.subTest(channel=key):
                self.server.model.rgb = [81, 90, 100]
                self.c.async_commit_state(diag={"color_gain": "81 90 100"})
                entity = self.by_key["number-color_gain_" + key]
                await entity.async_set_native_value(value)
                expected = [81, 90, 100]
                expected[channel] = value
                self.assertEqual(self.server.model.rgb, expected)
                self.assertEqual(entity.native_value, value)
                self.assertEqual(
                    entity.extra_state_attributes,
                    {"raw_value": " ".join(map(str, expected))},
                )

    async def test_color_gain_channel_failure_does_not_publish(self):
        for key in ("red", "green", "blue"):
            with self.subTest(channel=key):
                entity = self.by_key["number-color_gain_" + key]
                await self._assert_failed_write_preserves(
                    entity,
                    "CONFIG_SET_COLOR_GAIN",
                    lambda: entity.async_set_native_value(120),
                    lambda: entity.native_value,
                )

    async def test_buttons_execute_golden_wire_actions(self):
        for entity in self.entities["button"]:
            with self.subTest(entity=entity._attr_unique_id):
                await entity.async_press()
                command, params = CONTRACT["buttons"][entity._definition.key]
                self.assertEqual(self.server.requests[-1][::2], (command, params))

    async def test_button_error_is_reported_as_home_assistant_error(self):
        for entity in self.entities["button"]:
            with self.subTest(entity=entity._attr_unique_id):
                command, _ = CONTRACT["buttons"][entity._definition.key]
                self.server.faults.append(Fault(command, status=500))
                with self.assertRaises(_HomeAssistantError):
                    await entity.async_press()

    async def test_media_transport_keys(self):
        player = self.entities["media_player"][0]
        for method, code in (
            ("async_volume_up", 24),
            ("async_volume_down", 25),
            ("async_media_play", 126),
            ("async_media_pause", 127),
            ("async_media_previous_track", 88),
            ("async_media_next_track", 87),
        ):
            with self.subTest(action=method):
                await getattr(player, method)()
                self.assertEqual(self.server.model.keys[-1], code)

    async def test_repeated_mute_sends_one_toggle(self):
        player = self.entities["media_player"][0]
        await player.async_mute_volume(True)
        await player.async_mute_volume(True)
        self.assertEqual(self.server.model.keys, [164])
        self.assertTrue(player._attr_is_volume_muted)
        self.assertTrue(self.server.model.muted)

    async def test_failed_unmute_preserves_assumed_mute(self):
        player = self.entities["media_player"][0]
        await player.async_mute_volume(True)
        self.server.faults.append(Fault("NOTIFY_KEYEVENT", status=500))
        with self.assertRaises(_HomeAssistantError):
            await player.async_mute_volume(False)
        self.assertTrue(player._attr_is_volume_muted)
        self.assertTrue(self.server.model.muted)

    async def test_media_key_errors_are_wrapped(self):
        player = self.entities["media_player"][0]
        for fault in (
            Fault("NOTIFY_KEYEVENT", code=1),
            Fault("NOTIFY_KEYEVENT", status=500),
            Fault("NOTIFY_KEYEVENT", drop_after_apply=True),
        ):
            with self.subTest(fault=fault):
                self.server.faults.append(fault)
                with self.assertRaises(_HomeAssistantError):
                    await player.async_volume_up()

    def _set_initial_power(self, awake):
        self.server.model.awake = self.server.model.interactive = awake
        self.c.async_commit_state(state="on" if awake else "off")

    async def test_turn_on_when_off_sends_one_toggle_and_confirms(self):
        self._set_initial_power(False)
        await self.entities["media_player"][0].async_turn_on()
        self.server.model.advance()
        self.assertTrue(self.server.model.awake)
        self.assertEqual(self.server.model.keys, [26])
        self.assertEqual(self.c.data["state"], "on")

    async def test_turn_on_when_already_on_does_not_toggle(self):
        await self.entities["media_player"][0].async_turn_on()
        self.assertEqual(self.server.model.keys, [])

    async def test_turn_off_when_on_sends_one_toggle_and_confirms(self):
        await self.entities["media_player"][0].async_turn_off()
        self.server.model.advance()
        self.assertFalse(self.server.model.awake)
        self.assertEqual(self.server.model.keys, [26])
        self.assertEqual(self.c.data["state"], "off")

    async def test_turn_off_when_already_off_does_not_toggle(self):
        self._set_initial_power(False)
        await self.entities["media_player"][0].async_turn_off()
        self.assertEqual(self.server.model.keys, [])

    async def test_concurrent_turn_off_requests_send_one_toggle(self):
        player = self.entities["media_player"][0]
        await asyncio.gather(player.async_turn_off(), player.async_turn_off())
        self.server.model.advance()
        self.assertFalse(self.server.model.awake)
        self.assertEqual(self.server.model.keys, [26])

    async def test_concurrent_opposite_power_actions_serialize(self):
        self._set_initial_power(False)
        player = self.entities["media_player"][0]
        await asyncio.gather(player.async_turn_on(), player.async_turn_off())
        self.server.model.advance()
        self.assertFalse(self.server.model.awake)
        self.assertEqual(self.server.model.keys, [26, 26])

    async def test_failed_power_probe_does_not_send_blind_toggle(self):
        self.server.faults.append(Fault("CONFIG_GET_PRODUCT_NAME", status=500))
        with self.assertRaises(_HomeAssistantError):
            await self.entities["media_player"][0].async_turn_off()
        self.assertEqual(self.server.model.keys, [])

    async def test_empirical_wake_delay_is_confirmed_without_second_power_toggle(self):
        import json
        from pathlib import Path

        capture = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "fixtures/hb71_wake_timing.json"
            ).read_text()
        )
        delay = next(
            sample["elapsed_s"]
            for sample in capture["samples"]
            if sample["api_state"] == "on"
        )
        clock = VirtualClock()
        model = self.server.model
        model.clock, model.focus_updated = clock.now, 0
        model.awake = model.interactive = False
        model.power_delay = delay
        player = self.entities["media_player"][0]

        async def confirm(target, timeout_s):
            # Independent virtual backend clock tests the caller's budget;
            # actual HTTP wait/deadline semantics have separate transport UT.
            deadline = clock.now() + timeout_s
            while clock.now() < deadline:
                if (await self.api.probe_state(verify=False))[0] == target:
                    return True
                await clock.sleep(1)
            return False

        with patch.object(self.api, "wait_for_state", side_effect=confirm):
            await asyncio.gather(player.async_turn_on(), player.async_turn_on())
        self.assertTrue(model.awake)
        self.assertTrue(model.interactive)
        self.assertEqual(model.keys.count(26), 1)

    async def test_failed_confirmation_refreshes_instead_of_claiming_verified_effect(
        self,
    ):
        player = self.entities["media_player"][0]
        with (
            patch.object(self.api, "wait_for_state", new=AsyncMock(return_value=False)),
            self.assertLogs("epson_ef.offline_media_player", level="WARNING"),
            self.assertRaises(_HomeAssistantError),
        ):
            await player._wait_and_reconcile("off")
        self.assertEqual(self.c.refresh_requests, 1)

    async def test_light_hours_value_including_zero(self):
        entity = self.by_key["light_hours"]
        self.assertEqual(entity.native_value, 191)
        self.c.async_commit_state(light_hours=0)
        self.assertEqual(entity.native_value, 0)
        self.c.data = {}
        self.assertIsNone(entity.native_value)

    async def test_light_hours_staleness_and_measurement_time(self):
        entity = self.by_key["light_hours"]
        measured = datetime(2026, 12, 12, tzinfo=timezone.utc)
        self.c.async_commit_state(state="off", light_measured_at=measured)
        self.assertEqual(
            entity.extra_state_attributes,
            {"raw_extra": 2971, "stale": True, "measured_at": measured.isoformat()},
        )
        self.c.async_commit_state(state="on", light_measured_at="sample-time")
        self.assertFalse(entity.extra_state_attributes["stale"])
        self.assertEqual(entity.extra_state_attributes["measured_at"], "sample-time")

    async def test_distance_converts_millimetres_to_metres(self):
        entity = self.by_key["distance"]
        for raw, expected in (("3558.5", 3.558), ("0", 0.0)):
            with self.subTest(raw=raw):
                self.c.async_commit_state(diag={"distance_mm": raw})
                self.assertEqual(entity.native_value, expected)
                self.assertEqual(entity.extra_state_attributes["distance_mm"], raw)

    async def test_distance_invalid_or_missing_is_unknown(self):
        entity = self.by_key["distance"]
        self.c.async_commit_state(diag={"distance_mm": "bad"})
        self.assertIsNone(entity.native_value)
        self.c.data = {}
        self.assertIsNone(entity.native_value)
        self.assertEqual(entity.extra_state_attributes, {"stale": True})

    async def test_distance_is_stale_only_while_not_awake(self):
        entity = self.by_key["distance"]
        self.assertNotIn("stale", entity.extra_state_attributes)
        self.c.async_commit_state(state="off")
        self.assertTrue(entity.extra_state_attributes["stale"])

    async def test_connectivity_reports_failure_without_becoming_unavailable(self):
        entity = self.by_key["connectivity"]
        for healthy in (True, False):
            with self.subTest(healthy=healthy):
                self.c.last_update_success = healthy
                self.assertEqual(entity.is_on, healthy)
                self.assertTrue(entity.available)

    async def test_media_player_unknown_state_remains_unknown(self):
        self.c.async_commit_state(state="unexpected")
        self.assertIsNone(self.entities["media_player"][0].state)

    async def test_number_invalid_readbacks_are_unknown(self):
        for key in ("light_output", "refresh_timer", "focus_position"):
            with self.subTest(setting=key):
                self.c.async_commit_state(settings={key: "bad"})
                self.assertIsNone(self.by_key["number-" + key].native_value)
                self.c.data = {
                    **self.c.data,
                    "settings": {
                        k: v for k, v in self.c.data["settings"].items() if k != key
                    },
                }
                self.assertIsNone(self.by_key["number-" + key].native_value)

    async def test_readable_numbers_restore_only_when_live_value_missing(self):
        for key, restored, live in (
            ("light_output", "55", 100),
            ("refresh_timer", "12", 4),
        ):
            with self.subTest(setting=key):
                entity = self.by_key["number-" + key]
                entity.restored_state = types.SimpleNamespace(state=restored)
                await entity.async_added_to_hass()
                self.assertEqual(entity.native_value, live)
                self.c.data = {
                    **self.c.data,
                    "settings": {
                        k: v for k, v in self.c.data["settings"].items() if k != key
                    },
                }
                await entity.async_added_to_hass()
                self.assertEqual(entity.native_value, float(restored))

    async def test_readable_numbers_ignore_invalid_restore(self):
        for key in ("light_output", "refresh_timer"):
            for state in ("unknown", "unavailable", "bad"):
                with self.subTest(setting=key, state=state):
                    entity = self.by_key["number-" + key]
                    self.c.data = {**self.c.data, "settings": {}}
                    entity.restored_state = types.SimpleNamespace(state=state)
                    await entity.async_added_to_hass()
                    self.assertIsNone(entity.native_value)

    async def test_write_only_switches_restore_on_and_off(self):
        for key in (
            "ambient_light",
            "welcome_light",
            "touch_sensor_light",
            "test_pattern",
        ):
            entity = self.by_key["setting-" + key]
            for state in ("on", "off"):
                with self.subTest(setting=key, state=state):
                    entity.restored_state = types.SimpleNamespace(state=state)
                    await entity.async_added_to_hass()
                    self.assertEqual(entity.is_on, state == "on")
                    self.assertTrue(entity.assumed_state)

    async def test_write_only_switches_ignore_invalid_restore(self):
        for key in (
            "ambient_light",
            "welcome_light",
            "touch_sensor_light",
            "test_pattern",
        ):
            entity = self.by_key["setting-" + key]
            for state in ("unknown", "unavailable", "bad"):
                with self.subTest(setting=key, state=state):
                    entity._attr_is_on = None
                    entity.restored_state = types.SimpleNamespace(state=state)
                    await entity.async_added_to_hass()
                    self.assertIsNone(entity.is_on)

    async def test_ambient_brightness_restore_valid_value_and_ignore_bad_state(self):
        entity = self.by_key["number-ambient_brightness"]
        entity.restored_state = types.SimpleNamespace(state="78")
        await entity.async_added_to_hass()
        self.assertEqual(entity.native_value, 78)
        for state in ("unknown", "unavailable", "bad"):
            with self.subTest(state=state):
                entity.restored_state = types.SimpleNamespace(state=state)
                await entity.async_added_to_hass()
                self.assertEqual(entity.native_value, 78)

    async def test_ambient_mode_restore_accepts_only_declared_options(self):
        entity = self.by_key["select-ambient_mode"]
        entity.restored_state = types.SimpleNamespace(state="模式3")
        await entity.async_added_to_hass()
        self.assertEqual(entity.current_option, "模式3")
        for state in ("unknown", "unavailable", "nonexistent"):
            with self.subTest(state=state):
                entity.restored_state = types.SimpleNamespace(state=state)
                await entity.async_added_to_hass()
                self.assertEqual(entity.current_option, "模式3")

    async def test_media_mute_restore_requires_boolean(self):
        entity = self.entities["media_player"][0]
        for restored, expected in ((True, True), (False, False), ("bad", False)):
            with self.subTest(restored=restored):
                entity.restored_state = types.SimpleNamespace(
                    attributes={"is_volume_muted": restored}
                )
                await entity.async_added_to_hass()
                self.assertEqual(entity._attr_is_volume_muted, expected)


if __name__ == "__main__":
    unittest.main()
