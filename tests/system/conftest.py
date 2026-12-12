"""Real HA runtime, real HTTP client, independent App/device server.

Run separately from tests/unit/: offline HA stand-ins must never enter this process.
Use the official plugin for current HA, the matched community plugin for 2024.12.
"""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.system.helpers import MockConfigEntry

from tests.support.projector import PjctlServer


@pytest.fixture(autouse=True)
def custom_integrations(enable_custom_integrations, monkeypatch):
    """Point HA at this checkout, including the old plugin's fixture namespace."""
    import custom_components

    monkeypatch.setattr(
        custom_components, "__path__", [str(ROOT / "custom_components")]
    )
    monkeypatch.setattr(
        "custom_components.epson_ef.coordinator.DIAGNOSTIC_READ_PAUSE", 0
    )


@pytest.fixture
def expected_lingering_tasks():
    """No projector-owned background task may survive test teardown."""
    return False


@pytest.fixture
async def projector(socket_enabled):
    async with PjctlServer() as server:
        yield server


@pytest.fixture
async def config_entry(hass, projector):
    entry = MockConfigEntry(
        domain="epson_ef",
        version=2,
        title="Projector",
        unique_id=projector.model.serial,
        data={
            "host": "127.0.0.1",
            "port": projector.port,
            "name": "Projector",
            "poll_interval": 300,
        },
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded(hass, config_entry, projector):
    from homeassistant import loader
    import custom_components

    discovered = await loader.async_get_custom_components(hass)
    assert "epson_ef" in discovered, (
        list(custom_components.__path__),
        list(discovered),
        hass.config.safe_mode,
        hass.config.recovery_mode,
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = hass.data["epson_ef"][config_entry.entry_id]["coordinator"]
    if coordinator._diagnostic_task:
        await coordinator._diagnostic_task
    await hass.async_block_till_done()
    return config_entry
