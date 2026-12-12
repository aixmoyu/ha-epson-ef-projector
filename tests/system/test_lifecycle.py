"""System acceptance through actual HA setup, state machine and services."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import entity_registry as er

from tests.system.helpers import MockConfigEntry
from tests.support.projector import Fault, PjctlServer, Projector

pytestmark = pytest.mark.asyncio


def registry_entities(hass, entry):
    return er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)


def entity_id(hass, entry, suffix):
    return next(
        e.entity_id
        for e in registry_entities(hass, entry)
        if e.unique_id.endswith(suffix)
    )


async def test_full_setup_35_entities_and_unload(hass, loaded):
    entry = loaded
    entities = registry_entities(hass, entry)
    assert len(entities) == 35
    assert len({e.unique_id for e in entities}) == 35
    assert all(hass.states.get(e.entity_id) is not None for e in entities)
    assert entry.state == ConfigEntryState.LOADED
    assert hass.services.has_service("epson_ef", "send_key")
    data = hass.data["epson_ef"][entry.entry_id]
    session = data["api"]._session
    assert data["coordinator"].data["settings"]["light_output"] == "100"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert session.closed
    assert data["coordinator"]._stopping
    assert not data["coordinator"]._diagnostic_tasks
    assert not hass.services.has_service("epson_ef", "send_key")
    assert "epson_ef" not in hass.data


async def test_entity_services_execute_real_protocol(hass, loaded, projector):
    entry = loaded
    light = entity_id(hass, entry, "number-light_output")
    switch = entity_id(hass, entry, "setting-vmute")
    projection = entity_id(hass, entry, "setting-projection")
    await hass.services.async_call(
        "number", "set_value", {"entity_id": light, "value": 55}, blocking=True
    )
    assert projector.model.light_output == 55
    assert float(hass.states.get(light).state) == 55
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": switch}, blocking=True
    )
    assert projector.model.settings["vmute"] == "1"
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": projection, "option": "吊装"},
        blocking=True,
    )
    assert projector.model.settings["projection"] == "1"
    projector.faults.append(Fault("CONFIG_SET_LIGHT_OUTPUT", code=1))
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "number", "set_value", {"entity_id": light, "value": 60}, blocking=True
        )
    assert projector.model.light_output == 55
    assert float(hass.states.get(light).state) == 55


async def test_admin_service_permissions_targets_and_response_event(
    hass, loaded, projector, hass_admin_user, hass_read_only_user
):
    media = entity_id(hass, loaded, projector.model.serial)
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            "epson_ef",
            "send_key",
            {"key": "HOME", "entity_id": media},
            blocking=True,
            context=Context(user_id=hass_read_only_user.id),
        )
    assert 3 not in projector.model.keys
    await hass.services.async_call(
        "epson_ef",
        "send_key",
        {"key": "HOME", "entity_id": media},
        blocking=True,
        context=Context(user_id=hass_admin_user.id),
    )
    assert projector.model.keys[-1] == 3
    events = []
    unsub = hass.bus.async_listen("epson_ef_response", events.append)
    try:
        await hass.services.async_call(
            "epson_ef",
            "raw_request",
            {"id": "CONFIG_GET_PRODUCT_NAME", "entity_id": media},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert events[-1].data["response"]["response"] == "HB71"
        await hass.services.async_call(
            "epson_ef", "raw_request", {"id": "INVALID"}, blocking=True
        )
        await hass.async_block_till_done()
        assert "error" in events[-1].data["response"]
    finally:
        unsub()
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "epson_ef", "send_key", {"key": "invalid"}, blocking=True
        )
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "epson_ef",
            "send_key",
            {"key": "HOME", "entity_id": "media_player.missing"},
            blocking=True,
        )


async def test_diagnostics_executes_redaction(hass, loaded, projector):
    from custom_components.epson_ef.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    result = await async_get_config_entry_diagnostics(hass, loaded)
    assert result["entry"]["data"]["host"] == "**REDACTED**"
    assert result["identity"]["base_id"] == "**REDACTED**"
    assert result["api"]["host"] == "**REDACTED**"
    assert result["api"]["digest_nonce_cached"]
    assert projector.model.serial not in str(result)
    assert "qYT_" not in str(result)


async def test_reload_keeps_identity_and_write_only_restore(hass, loaded, projector):
    entry = loaded
    ambient = entity_id(hass, entry, "setting-ambient_light")
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": ambient}, blocking=True
    )
    assert hass.states.get(ambient).state == "on"
    before = {e.unique_id: e.entity_id for e in registry_entities(hass, entry)}
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert {e.unique_id: e.entity_id for e in registry_entities(hass, entry)} == before
    assert hass.states.get(ambient).state == "on"
    assert hass.states.get(ambient).attributes["assumed_state"]


async def test_setup_forward_failure_releases_owned_resources(
    hass, config_entry, projector
):
    from custom_components.epson_ef.api import EpsonApi

    created = []
    real_init = EpsonApi.__init__

    def track(self, *args, **kwargs):
        real_init(self, *args, **kwargs)
        created.append(self)

    with (
        patch.object(EpsonApi, "__init__", track),
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            side_effect=RuntimeError("forward failed"),
        ),
    ):
        assert not await hass.config_entries.async_setup(config_entry.entry_id)
    assert not hass.data.get("epson_ef")
    assert created and created[0]._session is None
    assert not hass.services.has_service("epson_ef", "send_key")


async def test_multi_entry_unload_keeps_other_services_and_target_routing(
    hass, loaded, projector, socket_enabled
):
    async with PjctlServer(Projector(serial="SECOND")) as second:
        entry = MockConfigEntry(
            domain="epson_ef",
            version=2,
            title="Second",
            unique_id="SECOND",
            data={"host": "127.0.0.1", "port": second.port, "poll_interval": 300},
        )
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        target = entity_id(hass, entry, "SECOND")
        await hass.services.async_call(
            "epson_ef", "send_key", {"key": "4", "entity_id": target}, blocking=True
        )
        assert second.model.keys == [4]
        assert not projector.model.keys
        assert await hass.config_entries.async_unload(loaded.entry_id)
        assert hass.services.has_service("epson_ef", "raw_request")
        await hass.services.async_call(
            "epson_ef", "send_key", {"key": "HOME"}, blocking=True
        )
        assert second.model.keys[-1] == 3
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_offline_then_reconnect_recovers_real_ha_entities(
    hass, loaded, projector
):
    coordinator = hass.data["epson_ef"][loaded.entry_id]["coordinator"]
    projector.faults.append(Fault("CONFIG_GET_PRODUCT_NAME", drop_after_apply=True))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not coordinator.last_update_success
    connectivity = entity_id(hass, loaded, "-connectivity")
    assert hass.states.get(connectivity).state == "off"
    assert (
        hass.states.get(entity_id(hass, loaded, "number-light_output")).state
        == "unavailable"
    )
    await coordinator.async_refresh()
    if coordinator._diagnostic_task:
        await coordinator._diagnostic_task
    await hass.async_block_till_done()
    assert coordinator.last_update_success
    assert hass.states.get(connectivity).state == "on"


async def test_all_entities_work_through_ha_services(hass, loaded, projector):
    """Every writable entity goes through HA validation/state serialization."""
    from tests.support.projector import CONTRACT

    entry = loaded
    for key in CONTRACT["settings"]:
        suffix = "setting-" + key
        target = entity_id(hass, entry, suffix)
        domain = target.split(".")[0]
        if domain == "switch":
            await hass.services.async_call(
                domain, "turn_on", {"entity_id": target}, blocking=True
            )
            assert projector.model.settings[key] == "1"
            await hass.services.async_call(
                domain, "turn_off", {"entity_id": target}, blocking=True
            )
            assert projector.model.settings[key] == "0"
        else:
            options = hass.states.get(target).attributes["options"]
            for option, raw in zip(options, CONTRACT["settings"][key][2]):
                await hass.services.async_call(
                    domain,
                    "select_option",
                    {"entity_id": target, "option": option},
                    blocking=True,
                )
                assert projector.model.settings[key] == raw
    for key in ("ambient_light", "welcome_light", "touch_sensor_light", "test_pattern"):
        target = entity_id(hass, entry, "setting-" + key)
        for action in ("turn_on", "turn_off"):
            await hass.services.async_call(
                "switch", action, {"entity_id": target}, blocking=True
            )
            assert hass.states.get(target).state == (
                "on" if action == "turn_on" else "off"
            )
    values = {
        "light_output": 60,
        "refresh_timer": 12,
        "focus_position": 100,
        "ambient_brightness": 78,
        "color_gain_red": 120,
        "color_gain_green": 130,
        "color_gain_blue": 140,
    }
    for key, value in values.items():
        target = entity_id(hass, entry, "number-" + key)
        await hass.services.async_call(
            "number", "set_value", {"entity_id": target, "value": value}, blocking=True
        )
        assert abs(float(hass.states.get(target).state) - value) <= 3
    assert projector.model.rgb == [120, 130, 140]
    mode = entity_id(hass, entry, "select-ambient_mode")
    await hass.services.async_call(
        "select", "select_option", {"entity_id": mode, "option": "模式3"}, blocking=True
    )
    assert projector.model.ambient[1] == 5
    for key, (command, params) in CONTRACT["buttons"].items():
        target = entity_id(hass, entry, "button-" + key)
        start = len(projector.requests)
        await hass.services.async_call(
            "button", "press", {"entity_id": target}, blocking=True
        )
        assert any(
            request[::2] == (command, params) for request in projector.requests[start:]
        )
    media = entity_id(hass, entry, projector.model.serial)
    for service in ("turn_off", "turn_on", "turn_on"):
        await hass.services.async_call(
            "media_player", service, {"entity_id": media}, blocking=True
        )
    projector.model.advance()
    assert projector.model.awake
    assert projector.model.keys.count(26) == 2
    for service in (
        "volume_up",
        "volume_down",
        "media_play",
        "media_pause",
        "media_previous_track",
        "media_next_track",
    ):
        await hass.services.async_call(
            "media_player", service, {"entity_id": media}, blocking=True
        )
    await hass.services.async_call(
        "media_player",
        "volume_mute",
        {"entity_id": media, "is_volume_muted": True},
        blocking=True,
    )
    assert projector.model.muted
    for suffix in ("light_hours", "distance", "connectivity"):
        assert hass.states.get(entity_id(hass, entry, suffix)).state not in (
            "unknown",
            "unavailable",
        )


async def test_first_refresh_failure_and_setup_cancellation_close_api(
    hass, config_entry, projector
):
    import asyncio
    from custom_components.epson_ef import async_setup_entry
    from custom_components.epson_ef.api import EpsonApi

    created = []
    real_init = EpsonApi.__init__

    def track(self, *args, **kwargs):
        real_init(self, *args, **kwargs)
        created.append(self)

    with (
        patch.object(EpsonApi, "__init__", track),
        patch(
            "custom_components.epson_ef.coordinator.Ef50Coordinator.async_config_entry_first_refresh",
            side_effect=HomeAssistantError("refresh failed"),
        ),
    ):
        with pytest.raises(HomeAssistantError):
            await async_setup_entry(hass, config_entry)
    assert created[-1]._session is None
    assert not hass.data.get("epson_ef")
    entered, release = asyncio.Event(), asyncio.Event()

    async def blocked(self):
        await self._ensure_session()
        entered.set()
        await release.wait()

    with (
        patch.object(EpsonApi, "__init__", track),
        patch.object(EpsonApi, "get_product_name", blocked),
    ):
        task = asyncio.create_task(async_setup_entry(hass, config_entry))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert created[-1]._session is None


async def test_unload_failure_does_not_close_live_client(hass, loaded):
    data = hass.data["epson_ef"][loaded.entry_id]
    from custom_components.epson_ef import async_unload_entry

    with patch.object(
        hass.config_entries, "async_unload_platforms", return_value=False
    ):
        assert not await async_unload_entry(hass, loaded)
    assert hass.data["epson_ef"][loaded.entry_id] is data
    assert not data["api"]._session.closed
    assert not data["coordinator"]._stopping


async def test_service_resolution_rejects_unloaded_and_missing_targets(hass, loaded):
    from custom_components.epson_ef.services import _resolve_api

    target = entity_id(hass, loaded, "number-light_output")
    store = hass.data["epson_ef"]
    original = store.pop(loaded.entry_id)
    try:
        with pytest.raises(HomeAssistantError):
            _resolve_api(hass, None)
        store["metadata"] = {"unused": True}
        with pytest.raises(HomeAssistantError):
            _resolve_api(hass, None)
        with pytest.raises(HomeAssistantError):
            _resolve_api(hass, target)
    finally:
        store.pop("metadata", None)
        store[loaded.entry_id] = original


async def test_diagnostics_redacts_nested_new_fields_and_handles_unloaded_entry(
    hass, loaded
):
    from custom_components.epson_ef.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    coordinator = hass.data["epson_ef"][loaded.entry_id]["coordinator"]
    coordinator.async_commit_state(
        diag={"nested": {"host": "private-address", "serial": "private-serial"}}
    )
    result = await async_get_config_entry_diagnostics(hass, loaded)
    assert "private-address" not in str(result)
    assert "private-serial" not in str(result)
    assert await hass.config_entries.async_unload(loaded.entry_id)
    result = await async_get_config_entry_diagnostics(hass, loaded)
    assert result["coordinator"]["data"] == {}


async def test_restore_from_serialized_storage_with_empty_memory_cache(
    hass, loaded, hass_storage
):
    """RestoreEntity must deserialize persisted data, not reuse entity instances."""
    from homeassistant.helpers import restore_state as rs
    from homeassistant.helpers.storage import Store

    ambient = entity_id(hass, loaded, "setting-ambient_light")
    brightness = entity_id(hass, loaded, "number-ambient_brightness")
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": ambient}, blocking=True
    )
    await hass.services.async_call(
        "number", "set_value", {"entity_id": brightness, "value": 78}, blocking=True
    )
    cache = rs.async_get(hass)
    # HA's test fixture intentionally disables restore-store persistence.
    # Use the real Store (JSON serialization over the fixture's storage I/O).
    cache.store = Store(
        hass, rs.STORAGE_VERSION, rs.STORAGE_KEY, encoder=rs.JSONEncoder
    )
    await cache.async_dump_states()
    assert rs.STORAGE_KEY in hass_storage
    assert await hass.config_entries.async_unload(loaded.entry_id)
    restored = rs.RestoreStateData(hass)
    restored.store = Store(
        hass, rs.STORAGE_VERSION, rs.STORAGE_KEY, encoder=rs.JSONEncoder
    )
    hass.data[rs.DATA_RESTORE_STATE] = restored
    await restored.async_load()
    assert restored is not cache
    assert await hass.config_entries.async_setup(loaded.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(ambient).state == "on"
    assert float(hass.states.get(brightness).state) == 78
    assert hass.states.get(ambient).attributes["assumed_state"]
