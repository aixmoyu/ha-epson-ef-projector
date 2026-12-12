"""Behavior regressions for all ten review findings (no HA imports).

Install offline-test dependencies with: pip install -r requirements-dev.txt
"""

from __future__ import annotations

import ast
import asyncio
import json
import logging
from pathlib import Path
import types
import unittest
from unittest.mock import AsyncMock, patch

import voluptuous as vol

from tests.unit.test_state_and_entities import _make_coordinator, _platforms
from epson_ef.api import EpsonApi, EpsonApiCommandFailed, EpsonApiTimeout
from epson_ef import const

_ROOT = Path(__file__).resolve().parents[2]
_PACKAGE = _ROOT / "custom_components/epson_ef"


class FocusSafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_lost_start_ack_still_sends_off_and_preserves_original_error(self):
        api = EpsonApi("192.0.2.1", 8080)
        commands = []

        async def request(command, params=None, **kwargs):
            commands.append(params)
            if params == "MAX":
                raise EpsonApiTimeout("lost start acknowledgement")
            return {"resultCode": 0}

        with (
            patch.object(api, "request", side_effect=request),
            patch.object(api, "get_focus_position", new=AsyncMock(return_value=100)),
        ):
            with self.assertRaisesRegex(EpsonApiTimeout, "lost start"):
                await api.goto_focus(200)
        self.assertEqual(commands, ["MAX", "OFF"])

    async def test_repeated_cancellation_cannot_interrupt_motor_stop(self):
        api = EpsonApi("192.0.2.1", 8080)
        started, stopping, release = asyncio.Event(), asyncio.Event(), asyncio.Event()
        stop_cancelled = []

        async def request(command, params=None, **kwargs):
            if params == "MAX":
                started.set()
                await asyncio.Event().wait()
            if params == "OFF":
                stopping.set()
                try:
                    await release.wait()
                except asyncio.CancelledError:
                    stop_cancelled.append(True)
                    raise
            return {"resultCode": 0}

        with (
            patch.object(api, "request", side_effect=request),
            patch.object(api, "get_focus_position", new=AsyncMock(return_value=100)),
        ):
            task = asyncio.create_task(api.goto_focus(200))
            await asyncio.wait_for(started.wait(), 1)
            task.cancel()
            await asyncio.wait_for(stopping.wait(), 1)
            task.cancel()
            await asyncio.sleep(0)
            self.assertFalse(task.done())
            self.assertFalse(stop_cancelled)
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertFalse(api._focus_lock.locked())

    async def test_concurrent_targets_do_not_interleave_start_stop_sequences(self):
        api = EpsonApi("192.0.2.1", 8080)
        position, direction = 100, None
        commands = []
        real_sleep = asyncio.sleep

        async def request(command, params=None, **kwargs):
            nonlocal position, direction
            commands.append(params)
            if params in ("MAX", "MIN"):
                direction = params
            elif params == "OFF":
                position = 200 if direction == "MAX" else 20
            return {"resultCode": 0}

        async def fast_sleep(_seconds):
            await real_sleep(0)

        async def read_position():
            return position

        with (
            patch.object(api, "request", side_effect=request),
            patch.object(api, "get_focus_position", side_effect=read_position),
            patch("asyncio.sleep", side_effect=fast_sleep),
        ):
            result = await asyncio.gather(api.goto_focus(200), api.goto_focus(20))
        self.assertEqual(result, [200, 20])
        self.assertEqual(commands, ["MAX", "OFF", "MIN", "OFF"])

    async def test_stop_failure_prevents_starting_another_pulse(self):
        api = EpsonApi("192.0.2.1", 8080)
        commands = []

        async def request(command, params=None, **kwargs):
            commands.append(params)
            if params == "OFF":
                raise EpsonApiCommandFailed("OFF rejected")
            return {"resultCode": 0}

        with (
            patch.object(api, "request", side_effect=request),
            patch.object(api, "get_focus_position", new=AsyncMock(return_value=100)),
            patch("asyncio.sleep", new=AsyncMock()),
            self.assertLogs("epson_ef.api", level="WARNING"),
        ):
            with self.assertRaisesRegex(
                EpsonApiCommandFailed, "confirm focus motor stop"
            ):
                await api.goto_focus(200)
        self.assertEqual(commands, ["MAX", "OFF"])


class SlowPollingTests(unittest.IsolatedAsyncioTestCase):
    async def test_optional_worker_is_not_awaited_or_duplicated_when_more_reads_due(
        self,
    ):
        c = _make_coordinator()
        reached = asyncio.Event()

        async def blocked():
            reached.set()
            await asyncio.Event().wait()

        c.api.get_diagnostics.side_effect = blocked
        c.data = await asyncio.wait_for(c._async_update_data(), 1)
        task = c._diagnostic_task
        self.assertEqual(c.data["state"], "on")
        await asyncio.wait_for(reached.wait(), 1)
        # A write may request fresh diagnostics while the old worker is still
        # blocked. This condition must be True to exercise the worker guard.
        c._diagnostics_due = True
        c.data = await asyncio.wait_for(c._async_update_data(), 1)
        self.assertIs(c._diagnostic_task, task)
        self.assertEqual(c.api.get_diagnostics.await_count, 1)
        await c.async_shutdown()
        self.assertTrue(task.cancelled())
        self.assertFalse(c._diagnostic_tasks)

    async def test_budget_expiry_resumes_after_slow_command_and_keeps_partial_values(
        self,
    ):
        c = _make_coordinator()
        c.api.get_diagnostics.side_effect = lambda: None
        reached = asyncio.Event()

        async def read(read, *, timeout):
            if read == "diag":
                reached.set()
                await asyncio.Event().wait()
            return {"settings": {"refresh_timer": "4"}}

        c.api.read_slow_state.side_effect = read
        globals_ = type(c)._run_diagnostics.__globals__
        with patch.dict(
            globals_, DIAGNOSTIC_BATCH_TIMEOUT=0.02, DIAGNOSTIC_READ_PAUSE=0
        ):
            c.data = await c._async_update_data()
            await c._diagnostic_task
            self.assertTrue(reached.is_set())
            self.assertTrue(c._diagnostics_due)
            c.data = await c._async_update_data()
            await c._diagnostic_task
        self.assertEqual(c.api.read_slow_state.await_args_list[1].args[0], "settings")
        self.assertEqual(c.data["settings"]["refresh_timer"], "4")
        self.assertFalse(c._diagnostics_due)
        await c.async_shutdown()

    async def test_wake_and_reconnect_refresh_settings_before_twelfth_poll(self):
        c = _make_coordinator()
        globals_ = type(c)._run_diagnostics.__globals__
        with patch.dict(globals_, DIAGNOSTIC_READ_PAUSE=0):
            c.api.probe_state.return_value = ("off", None)
            c.data = await c._async_update_data()
            await c._diagnostic_task
            c.api.get_settings.assert_not_awaited()
            c.api.get_settings.return_value = {"light_output": "55"}
            c.api.probe_state.return_value = ("on", (10, 20))
            c.data = await c._async_update_data()
            await c._diagnostic_task
            self.assertEqual(c._poll_count, 2)
            self.assertEqual(c.data["settings"]["light_output"], "55")
            c.last_update_success = False
            c.api.get_settings.return_value = {"light_output": "60"}
            c.data = await c._async_update_data()
            await c._diagnostic_task
            self.assertEqual(c.data["settings"]["light_output"], "60")
        await c.async_shutdown()

    async def test_cancelled_old_power_session_cannot_publish_late_diagnostics(self):
        c = _make_coordinator()
        reached, release = asyncio.Event(), asyncio.Event()

        async def stubborn_read():
            reached.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                await release.wait()
            return {"distance_mm": "stale reading"}

        c.api.get_diagnostics.side_effect = stubborn_read
        c.data = await c._async_update_data()
        old_task = c._diagnostic_task
        await asyncio.wait_for(reached.wait(), 1)
        c.api.probe_state.return_value = ("off", None)
        c.data = await c._async_update_data()
        release.set()
        await old_task
        self.assertNotIn("distance_mm", c.data["diag"])
        self.assertEqual(c.data["state"], "off")
        await c.async_shutdown()

    async def test_read_plan_deduplicates_only_identical_command_and_params(self):
        api = EpsonApi("192.0.2.1", 8080)
        plan = api.slow_read_plan()
        keys = [(read.command, read.params) for read in plan]
        self.assertEqual(len(plan), 27)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn(("CONFIG_GET_FOCUS", "RANGE"), keys)
        self.assertIn(("CONFIG_GET_FOCUS", "POS"), keys)
        read = next(item for item in plan if item.command == "CONFIG_GET_VMUTE")
        with patch.object(
            api,
            "request",
            new=AsyncMock(return_value={"resultCode": 0, "response": "1"}),
        ) as request:
            result = await api.read_slow_state(read, timeout=2)
        self.assertEqual(result, {"diag": {"vmute": "1"}, "settings": {"vmute": "1"}})
        self.assertEqual(request.await_args.kwargs["timeout"], 2)
        self.assertEqual(len(api.slow_read_plan(awake=False)), 1)

    async def test_successful_setting_write_marks_diagnostics_due_for_next_fast_poll(
        self,
    ):
        c = _make_coordinator()
        c._observed_state = "on"
        c._diagnostics_due = False
        c._poll_count = 2
        c.async_commit_state(settings={"light_output": "55"})
        self.assertTrue(c._diagnostics_due)
        globals_ = type(c)._run_diagnostics.__globals__
        with patch.dict(globals_, DIAGNOSTIC_READ_PAUSE=0):
            c.data = await c._async_update_data()
            await c._diagnostic_task
        c.api.get_settings.assert_awaited_once()
        await c.async_shutdown()


class MuteTests(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_mute_requests_send_one_toggle(self):
        c = _make_coordinator()
        physical_muted = False

        async def send(code):
            nonlocal physical_muted
            self.assertEqual(code, 164)
            physical_muted = not physical_muted
            await asyncio.sleep(0)

        c.api.send_keyevent = AsyncMock(side_effect=send)
        entry = types.SimpleNamespace(data={"name": "Projector"})
        player = _platforms["media_player"].Ef50MediaPlayer(entry, c, "SERIAL")
        await asyncio.gather(
            player.async_mute_volume(True), player.async_mute_volume(True)
        )
        c.api.send_keyevent.assert_awaited_once_with(164)
        self.assertTrue(physical_muted)
        self.assertTrue(player._attr_is_volume_muted)

    async def test_confirmed_power_transition_requests_immediate_coordinator_refresh(
        self,
    ):
        c = _make_coordinator()
        c.api.wait_for_state = AsyncMock(return_value=True)
        entry = types.SimpleNamespace(data={"name": "Projector"})
        player = _platforms["media_player"].Ef50MediaPlayer(entry, c, "SERIAL")
        await player._wait_and_reconcile("on")
        self.assertEqual(c.refresh_requests, 1)


class _EntryError(Exception):
    pass


def _identity_functions(hass, storage, entities=(), devices=(), fail_migration=False):
    class Store:
        def __class_getitem__(cls, _):
            return cls

        def __init__(self, hass, version, key):
            self.key = key

        async def async_load(self):
            return dict(storage.get(self.key, {}))

        async def async_save(self, value):
            storage[self.key] = dict(value)

    def update_entity(entity_id, *, new_unique_id):
        if fail_migration:
            raise ValueError("collision")
        next(
            entity for entity in entities if entity.entity_id == entity_id
        ).unique_id = new_unique_id

    def update_device(device_id, *, new_identifiers):
        next(
            device for device in devices if device.id == device_id
        ).identifiers = new_identifiers

    er = types.SimpleNamespace(
        async_get=lambda _: types.SimpleNamespace(async_update_entity=update_entity),
        async_entries_for_config_entry=lambda registry, entry_id: [
            e for e in entities if e.config_entry_id == entry_id
        ],
    )
    dr = types.SimpleNamespace(
        async_get=lambda _: types.SimpleNamespace(async_update_device=update_device),
        async_entries_for_config_entry=lambda registry, entry_id: [
            d for d in devices if d.config_entry_id == entry_id
        ],
    )
    names = {
        "_async_get_stored_identity",
        "_async_find_entry_by_identity",
        "_async_get_base_id",
        "_async_migrate_identity",
    }
    tree = ast.parse((_PACKAGE / "__init__.py").read_text())
    module = ast.parse("from __future__ import annotations\n")
    module.body.extend(
        node for node in tree.body if getattr(node, "name", None) in names
    )
    ns = {
        **vars(const),
        "Store": Store,
        "er": er,
        "dr": dr,
        "_LOGGER": logging.getLogger("identity-test"),
        "ConfigEntryError": _EntryError,
        "SOURCE_IGNORE": "ignore",
    }
    exec(compile(module, str(_PACKAGE / "__init__.py"), "exec"), ns)
    return ns


def _entry(entry_id="entry", host="192.0.2.1", unique_id="SERIAL", listeners=()):
    return types.SimpleNamespace(
        entry_id=entry_id,
        source="user",
        unique_id=unique_id,
        update_listeners=list(listeners),
        data={"host": host, "port": 8080, "poll_interval": 15},
        options={},
    )


def _manager(entries):
    def update(entry, **values):
        changed = any(getattr(entry, key) != value for key, value in values.items())
        for key, value in values.items():
            setattr(entry, key, value)
        return changed

    return types.SimpleNamespace(
        async_entries=lambda domain: entries,
        async_update_entry=update,
        async_reload=AsyncMock(),
        async_get_known_entry=lambda key: next(e for e in entries if e.entry_id == key),
    )


class IdentityTests(unittest.IsolatedAsyncioTestCase):
    async def test_original_pinned_address_is_migrated_after_ip_change_and_serial_discovery(
        self,
    ):
        entry = _entry(host="192.0.2.2", unique_id="192.0.2.1:8080")
        hass = types.SimpleNamespace(config_entries=_manager([entry]))
        storage = {"epson_ef.entry.identity": {"identity": "192.0.2.1:8080"}}
        entity = types.SimpleNamespace(
            entity_id="switch.existing_history",
            unique_id="192.0.2.1:8080-setting-vmute",
            config_entry_id="entry",
        )
        device = types.SimpleNamespace(
            id="device",
            identifiers={("epson_ef", "192.0.2.1:8080")},
            config_entry_id="entry",
        )
        ns = _identity_functions(hass, storage, [entity], [device])
        api = types.SimpleNamespace(get_serial_number=AsyncMock(return_value="SERIAL"))
        result = await ns["_async_get_base_id"](hass, entry, api, "192.0.2.2", 8080)
        self.assertEqual(result, ("SERIAL", "SERIAL"))
        self.assertEqual(entity.entity_id, "switch.existing_history")
        self.assertEqual(entity.unique_id, "SERIAL-setting-vmute")
        self.assertEqual(device.identifiers, {("epson_ef", "SERIAL")})
        self.assertEqual(entry.unique_id, "SERIAL")
        self.assertEqual(storage["epson_ef.entry.identity"]["identity"], "SERIAL")

    async def test_failed_registry_migration_does_not_commit_new_identity(self):
        entry = _entry(host="192.0.2.2", unique_id="192.0.2.1:8080")
        hass = types.SimpleNamespace(config_entries=_manager([entry]))
        storage = {"epson_ef.entry.identity": {"identity": "192.0.2.1:8080"}}
        entity = types.SimpleNamespace(
            entity_id="switch.history",
            unique_id="192.0.2.1:8080-setting-vmute",
            config_entry_id="entry",
        )
        ns = _identity_functions(hass, storage, [entity], fail_migration=True)
        api = types.SimpleNamespace(get_serial_number=AsyncMock(return_value="SERIAL"))
        with (
            self.assertLogs("identity-test", level="WARNING"),
            self.assertRaises(_EntryError),
        ):
            await ns["_async_get_base_id"](hass, entry, api, "192.0.2.2", 8080)
        self.assertEqual(
            storage["epson_ef.entry.identity"], {"identity": "192.0.2.1:8080"}
        )
        self.assertEqual(entry.unique_id, "192.0.2.1:8080")

    async def test_legacy_address_entry_is_found_by_cached_serial(self):
        entry = _entry(unique_id="192.0.2.1:8080")
        hass = types.SimpleNamespace(config_entries=_manager([entry]))
        storage = {"epson_ef.entry.identity": {"serial": "SERIAL"}}
        ns = _identity_functions(hass, storage)
        result = await ns["_async_find_entry_by_identity"](
            hass, "SERIAL", "192.0.2.2", 8080
        )
        self.assertIs(result, entry)

    async def test_configured_serial_survives_temporary_serial_query_failure(self):
        entry = _entry()
        hass = types.SimpleNamespace(config_entries=_manager([entry]))
        storage = {}
        ns = _identity_functions(hass, storage)
        api = types.SimpleNamespace(get_serial_number=AsyncMock(return_value=None))
        result = await ns["_async_get_base_id"](hass, entry, api, "192.0.2.1", 8080)
        self.assertEqual(result, ("SERIAL", "SERIAL"))
        self.assertEqual(storage["epson_ef.entry.identity"]["identity"], "SERIAL")

    async def test_setup_rejects_a_different_projector_at_the_cached_address(self):
        entry = _entry()
        hass = types.SimpleNamespace(config_entries=_manager([entry]))
        storage = {
            "epson_ef.entry.identity": {"serial": "SERIAL", "identity": "SERIAL"}
        }
        ns = _identity_functions(hass, storage)
        api = types.SimpleNamespace(get_serial_number=AsyncMock(return_value="OTHER"))
        with self.assertRaisesRegex(_EntryError, "different projector"):
            await ns["_async_get_base_id"](hass, entry, api, "192.0.2.1", 8080)
        self.assertEqual(storage["epson_ef.entry.identity"]["serial"], "SERIAL")

    async def test_setup_rejects_an_existing_entry_with_the_same_serial(self):
        entry = _entry(unique_id="192.0.2.1:8080")
        other = _entry("other", host="192.0.2.2", unique_id="SERIAL")
        hass = types.SimpleNamespace(config_entries=_manager([entry, other]))
        ns = _identity_functions(hass, {})
        api = types.SimpleNamespace(get_serial_number=AsyncMock(return_value="SERIAL"))
        with self.assertRaisesRegex(_EntryError, "already configured"):
            await ns["_async_get_base_id"](hass, entry, api, "192.0.2.1", 8080)

    async def test_ignored_discovery_does_not_prevent_manual_configuration(self):
        entry = _entry()
        entry.source = "ignore"
        hass = types.SimpleNamespace(config_entries=_manager([entry]))
        ns = _identity_functions(hass, {})
        result = await ns["_async_find_entry_by_identity"](
            hass, "SERIAL", "192.0.2.1", 8080
        )
        self.assertIsNone(result)


class _Flow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    async def async_set_unique_id(self, unique_id):
        self.unique_id = unique_id

    def _abort_if_unique_id_configured(self):
        pass  # The real helper also checks concurrent flows; identity checks below are real.

    def _get_reconfigure_entry(self):
        return self.entry

    def async_abort(self, *, reason):
        return {"type": "abort", "reason": reason}

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}


class _OptionsFlow(_Flow):
    @property
    def config_entry(self):
        return self.hass.config_entries.async_get_known_entry(self.handler)


def _flow_module(ns, api):
    tree = ast.parse((_PACKAGE / "config_flow.py").read_text())
    tree.body = [
        node
        for node in tree.body
        if not (
            isinstance(node, ast.ImportFrom)
            and (
                (node.module or "").startswith("homeassistant")
                or (node.level and node.module is None)
            )
        )
    ]
    ns = {
        **ns,
        "__name__": "epson_ef.offline_flow",
        "__package__": "epson_ef",
        "config_entries": types.SimpleNamespace(
            ConfigFlow=_Flow, OptionsFlow=_OptionsFlow
        ),
        "callback": lambda fn: fn,
        "CONF_HOST": "host",
        "CONF_NAME": "name",
    }
    exec(compile(tree, str(_PACKAGE / "config_flow.py"), "exec"), ns)
    ns["EpsonApi"] = lambda host, port: api
    return ns


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
    def make_flow(self, entry=None, entries=None, serial="SERIAL", storage=None):
        entry = entry or _entry()
        hass = types.SimpleNamespace(config_entries=_manager(entries or [entry]))
        ns = _identity_functions(hass, storage or {})
        api = types.SimpleNamespace(
            get_product_name=AsyncMock(return_value="HB71"),
            get_serial_number=AsyncMock(return_value=serial),
            close=AsyncMock(),
        )
        module = _flow_module(ns, api)
        flow = module["Ef50ConfigFlow"]()
        flow.hass, flow.entry = hass, entry
        return flow, api, module

    async def test_new_entry_uses_serial_instead_of_address(self):
        flow, api, _ = self.make_flow(entries=[_entry("other", unique_id="OTHER")])
        result = await flow.async_step_user({"host": "192.0.2.2", "port": 8080})
        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(flow.unique_id, "SERIAL")
        api.close.assert_awaited_once()

    async def test_readding_legacy_device_at_new_address_is_rejected(self):
        old = _entry(unique_id="192.0.2.1:8080")
        flow, _, _ = self.make_flow(
            entry=old, storage={"epson_ef.entry.identity": {"serial": "SERIAL"}}
        )
        result = await flow.async_step_user({"host": "192.0.2.2", "port": 8080})
        self.assertEqual(result, {"type": "abort", "reason": "already_configured"})

    async def test_reconfigure_rejects_wrong_device_and_missing_serial(self):
        for serial, error in (("OTHER", "wrong_device"), (None, "cannot_identify")):
            with self.subTest(serial=serial):
                flow, api, _ = self.make_flow(serial=serial)
                result = await flow.async_step_reconfigure(
                    {"host": "192.0.2.2", "port": 8080}
                )
                self.assertEqual(result["errors"], {"base": error})
                self.assertEqual(flow.entry.data["host"], "192.0.2.1")
                api.close.assert_awaited_once()

    async def test_reconfigure_uses_stable_manager_api_and_reloads_unloaded_entry(self):
        flow, _, _ = self.make_flow()
        result = await flow.async_step_reconfigure({"host": "192.0.2.2", "port": 8080})
        self.assertEqual(result["reason"], "reconfigure_successful")
        self.assertEqual(flow.entry.unique_id, "SERIAL")
        self.assertEqual(flow.entry.data["host"], "192.0.2.2")
        flow.hass.config_entries.async_reload.assert_awaited_once_with("entry")

    async def test_reconfigure_leaves_loaded_entry_reload_to_existing_listener(self):
        flow, _, _ = self.make_flow(entry=_entry(listeners=[object()]))
        await flow.async_step_reconfigure({"host": "192.0.2.2", "port": 8080})
        flow.hass.config_entries.async_reload.assert_not_awaited()

    async def test_options_uses_context_entry_and_effective_interval(self):
        flow, _, module = self.make_flow()
        flow.entry.options = {"poll_interval": 30}
        options = module["Ef50ConfigFlow"].async_get_options_flow(flow.entry)
        options.hass, options.handler = flow.hass, flow.entry.entry_id
        result = await options.async_step_init()
        self.assertEqual(result["data_schema"]({}), {"poll_interval": 30})
        with self.assertRaises(vol.Invalid):
            result["data_schema"]({"poll_interval": 0})

    async def test_minimum_version_and_translation_contract_match_used_flow_features(
        self,
    ):
        self.assertEqual(
            json.loads((_ROOT / "hacs.json").read_text())["homeassistant"], "2024.12.0"
        )
        for path in (
            "strings.json",
            "translations/en.json",
            "translations/zh-Hans.json",
        ):
            translations = json.loads((_PACKAGE / path).read_text())["config"]
            self.assertIn("wrong_device", translations["error"])
            self.assertIn("cannot_identify", translations["error"])
            self.assertIn("reconfigure_successful", translations["abort"])


if __name__ == "__main__":
    unittest.main()
