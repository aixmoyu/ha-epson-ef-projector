"""Identity migration and collision handling with actual HA registry semantics."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import device_registry as dr, entity_registry as er

from tests.system.helpers import MockConfigEntry

pytestmark = pytest.mark.asyncio


async def test_address_identity_migrates_real_registries_and_storage(
    hass, config_entry, projector, hass_storage
):
    from custom_components.epson_ef import (
        _async_get_base_id,
        _async_get_stored_identity,
    )
    from custom_components.epson_ef.api import EpsonApi

    old = "192.0.2.10:8080"
    hass.config_entries.async_update_entry(config_entry, unique_id=old)
    hass_storage[f"epson_ef.{config_entry.entry_id}.identity"] = {
        "version": 1,
        "minor_version": 1,
        "data": {"identity": old},
    }
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        "switch", "epson_ef", old + "-setting-vmute", config_entry=config_entry
    )
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={("epson_ef", old)}
    )
    api = EpsonApi("127.0.0.1", projector.port)
    try:
        base, serial = await _async_get_base_id(
            hass, config_entry, api, "127.0.0.1", projector.port
        )
        assert base == serial == projector.model.serial
        assert (
            registry.async_get(entity.entity_id).unique_id == serial + "-setting-vmute"
        )
        assert dr.async_get(hass).async_get(device.id).identifiers == {
            ("epson_ef", serial)
        }
        assert (await _async_get_stored_identity(hass, config_entry))[
            "identity"
        ] == serial
    finally:
        await api.close()


async def test_identity_collision_does_not_commit_new_prefix(
    hass, config_entry, projector, hass_storage
):
    from custom_components.epson_ef import (
        _async_get_base_id,
        _async_get_stored_identity,
    )
    from custom_components.epson_ef.api import EpsonApi

    old = "192.0.2.10:8080"
    hass.config_entries.async_update_entry(config_entry, unique_id=old)
    hass_storage[f"epson_ef.{config_entry.entry_id}.identity"] = {
        "version": 1,
        "minor_version": 1,
        "data": {"identity": old},
    }
    registry = er.async_get(hass)
    original = registry.async_get_or_create(
        "switch", "epson_ef", old + "-setting-vmute", config_entry=config_entry
    )
    conflict = registry.async_get_or_create(
        "switch",
        "epson_ef",
        projector.model.serial + "-setting-vmute",
        config_entry=config_entry,
    )
    api = EpsonApi("127.0.0.1", projector.port)
    try:
        with pytest.raises(ConfigEntryError):
            await _async_get_base_id(
                hass, config_entry, api, "127.0.0.1", projector.port
            )
        assert (await _async_get_stored_identity(hass, config_entry))["identity"] == old
        assert config_entry.unique_id == old
        registry.async_remove(conflict.entity_id)
        await _async_get_base_id(hass, config_entry, api, "127.0.0.1", projector.port)
        assert (
            registry.async_get(original.entity_id).unique_id
            == projector.model.serial + "-setting-vmute"
        )
    finally:
        await api.close()


async def test_no_serial_pins_original_address_across_reconfigure(
    hass, config_entry, projector
):
    from custom_components.epson_ef import _async_get_base_id
    from custom_components.epson_ef.api import EpsonApi

    projector.model.serial = ""
    hass.config_entries.async_update_entry(config_entry, unique_id=None)
    api = EpsonApi("127.0.0.1", projector.port)
    try:
        first = await _async_get_base_id(hass, config_entry, api, "192.0.2.1", 8080)
        second = await _async_get_base_id(hass, config_entry, api, "192.0.2.2", 8080)
        assert first == second == ("192.0.2.1:8080", None)
    finally:
        await api.close()


async def test_setup_wrong_device_duplicate_and_legacy_cleanup(
    hass, config_entry, projector
):
    from custom_components.epson_ef import _async_remove_legacy_entities

    registry = er.async_get(hass)
    legacy = registry.async_get_or_create(
        "switch",
        "epson_ef",
        projector.model.serial + "-setting-auto_contrast",
        config_entry=config_entry,
    )
    current = registry.async_get_or_create(
        "switch",
        "epson_ef",
        projector.model.serial + "-setting-vmute",
        config_entry=config_entry,
    )
    _async_remove_legacy_entities(
        hass, config_entry, projector.model.serial, "127.0.0.1", projector.port
    )
    assert registry.async_get(legacy.entity_id) is None
    assert registry.async_get(current.entity_id) is not None
    projector.model.serial = "DIFFERENT"
    assert not await hass.config_entries.async_setup(config_entry.entry_id)
    assert not hass.data.get("epson_ef")
    projector.model.serial = config_entry.unique_id
    other = MockConfigEntry(
        domain="epson_ef",
        version=2,
        unique_id=config_entry.unique_id,
        data={"host": "192.0.2.20", "port": 8080},
    )
    other.add_to_hass(hass)
    assert not await hass.config_entries.async_reload(config_entry.entry_id)
