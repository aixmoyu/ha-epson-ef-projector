"""Actual flow manager and registries; protocol I/O goes to the reference server."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigEntryState

from tests.system.helpers import MockConfigEntry
from tests.support.projector import Fault, PjctlServer, Projector

pytestmark = pytest.mark.asyncio


async def test_user_form_connection_failure_and_success(hass, projector):
    result = await hass.config_entries.flow.async_init(
        "epson_ef", context={"source": "user"}
    )
    assert result["type"] == "form"
    data = {
        "host": "127.0.0.1",
        "port": projector.port,
        "name": "Living room",
        "poll_interval": 30,
    }
    projector.faults.append(Fault("CONFIG_GET_PRODUCT_NAME", status=500))
    failed = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert failed["errors"] == {"base": "cannot_connect"}
    created = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert created["type"] == "create_entry"
    assert created["result"].unique_id == projector.model.serial
    await hass.async_block_till_done()


async def test_duplicate_serial_uses_real_flow_abort(hass, loaded, projector):
    result = await hass.config_entries.flow.async_init(
        "epson_ef",
        context={"source": "user"},
        data={"host": "127.0.0.1", "port": projector.port},
    )
    assert result["type"] == "abort"
    assert result["reason"] == "already_configured"


async def test_reconfigure_checks_identity_and_reloads_same_projector(
    hass, loaded, socket_enabled
):
    context = {"source": "reconfigure", "entry_id": loaded.entry_id}
    async with PjctlServer(Projector(serial="WRONG")) as wrong:
        result = await hass.config_entries.flow.async_init(
            "epson_ef", context=context, data={"host": "127.0.0.1", "port": wrong.port}
        )
        assert result["errors"] == {"base": "wrong_device"}
        assert loaded.data["port"] != wrong.port
        wrong.model.serial = ""
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "127.0.0.1", "port": wrong.port}
        )
        assert result["errors"] == {"base": "cannot_identify"}
        wrong.model.serial = loaded.unique_id
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "127.0.0.1", "port": wrong.port}
        )
        assert result["type"] == "abort"
        assert result["reason"] == "reconfigure_successful"
        await hass.async_block_till_done()
        assert loaded.data["port"] == wrong.port
        assert loaded.state == ConfigEntryState.LOADED
        assert await hass.config_entries.async_unload(loaded.entry_id)


async def test_options_reload_uses_effective_interval(hass, loaded):
    result = await hass.config_entries.options.async_init(loaded.entry_id)
    assert result["type"] == "form"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"poll_interval": 30}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert loaded.options == {"poll_interval": 30}
    coordinator = hass.data["epson_ef"][loaded.entry_id]["coordinator"]
    assert coordinator.update_interval == timedelta(seconds=30)


async def test_version_one_migration_preserves_settings(hass):
    from custom_components.epson_ef import async_migrate_entry

    entry = MockConfigEntry(
        domain="epson_ef",
        version=1,
        data={
            "host": "example",
            "port": 5555,
            "enable_camera": True,
            "poll_interval": 30,
        },
    )
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry)
    assert entry.version == 2
    assert entry.data == {"host": "example", "port": 8080, "poll_interval": 30}
    assert await async_migrate_entry(hass, entry)
