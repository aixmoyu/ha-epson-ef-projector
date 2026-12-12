"""The Epson EF Projector (native pjctl API) integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from .api import EpsonApi
from .const import (
    CONF_POLL_INTERVAL,
    CONF_PORT,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_PORT,
    DOMAIN,
)
from .coordinator import Ef50Coordinator
from .services import async_register_services, async_unregister_services

PLATFORMS = [
    "media_player",
    "sensor",
    "select",
    "binary_sensor",
    "button",
    "switch",
    "number",
]
_LOGGER = logging.getLogger(__name__)


async def _async_get_stored_identity(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, str]:
    """Read identity metadata without changing the config entry or its address."""
    return (
        await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.identity").async_load() or {}
    )


async def _async_find_entry_by_identity(
    hass: HomeAssistant,
    serial: str | None,
    host: str,
    port: int,
    *,
    exclude_entry_id: str | None = None,
) -> ConfigEntry | None:
    """Find legacy/address-based entries as well as current serial-based ones."""
    for candidate in hass.config_entries.async_entries(DOMAIN):
        if candidate.entry_id == exclude_entry_id or candidate.source == SOURCE_IGNORE:
            continue
        if (
            candidate.data.get("host") == host
            and candidate.data.get(CONF_PORT, DEFAULT_PORT) == port
        ):
            return candidate
        if serial:
            stored = await _async_get_stored_identity(hass, candidate)
            if candidate.unique_id == serial or stored.get("serial") == serial:
                return candidate
    return None


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate v1 (ADB-based) entries to the v2 native-API format."""
    if entry.version == 1:
        data = {**entry.data}
        data[CONF_PORT] = 8080  # native API port
        data.pop("enable_camera", None)
        hass.config_entries.async_update_entry(entry, data=data, version=2)
        _LOGGER.info("Migrated epson_ef entry %s to v2", entry.entry_id)
    return True


async def _async_get_base_id(
    hass: HomeAssistant, entry: ConfigEntry, api: EpsonApi, host: str, port: int
) -> tuple[str, str | None]:
    """Return a stable identity for devices/entities, cached in HA storage.

    The projector's DHCP address can change over time, so the identity is
    normally the serial number. It is persisted in HA storage (not the config
    entry, because that would trigger a reload). When the firmware does not
    expose a serial, the first host:port is pinned instead so a later
    reconfigure to a new address keeps the same identity.
    """
    store: Store[dict[str, str]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.identity")
    stored = await store.async_load() or {}
    entry_serial = (
        entry.unique_id if entry.unique_id and ":" not in entry.unique_id else None
    )
    expected = stored.get("serial") or entry_serial
    discovered = await api.get_serial_number()
    if expected and discovered and expected != discovered:
        raise ConfigEntryError("This address belongs to a different projector")
    serial = discovered or expected
    pinned = stored.get("identity") or f"{host}:{port}"
    if serial:
        duplicate = await _async_find_entry_by_identity(
            hass, serial, host, port, exclude_entry_id=entry.entry_id
        )
        if duplicate is not None:
            raise ConfigEntryError("This projector is already configured")
        # Use the persisted original prefix, which may predate several IP changes.
        # Save the new identity only after registry migration has succeeded.
        if not _async_migrate_identity(hass, entry, pinned, serial):
            raise ConfigEntryError("Could not migrate projector entity identity")
        stored.update(serial=serial, identity=serial)
        await store.async_save(stored)
        if entry.unique_id != serial:
            hass.config_entries.async_update_entry(entry, unique_id=serial)
        return serial, serial

    if stored.get("identity"):
        return pinned, None

    identity = f"{host}:{port}"
    stored["identity"] = identity
    await store.async_save(dict(stored))
    _LOGGER.debug("No serial available; pinning identity to %s", identity)
    return identity, None


def _async_migrate_identity(
    hass: HomeAssistant, entry: ConfigEntry, old_id: str, new_id: str
) -> bool:
    """Rename registry entries from a host:port identity to the stable one."""
    if old_id == new_id:
        return True

    success = True
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        uid = entity.unique_id
        if uid == old_id:
            target = new_id
        elif uid.startswith(f"{old_id}-"):
            target = f"{new_id}{uid[len(old_id) :]}"
        else:
            continue
        try:
            registry.async_update_entity(entity.entity_id, new_unique_id=target)
        except ValueError:
            success = False
            _LOGGER.warning(
                "Could not migrate entity %s unique_id %s -> %s",
                entity.entity_id,
                uid,
                target,
            )

    device_registry = dr.async_get(hass)
    # Iterate the entry's own devices rather than using the deprecated
    # `async_get_device(identifiers=...)` (deprecated in HA 2026.x, removed
    # in 2027.8.0). `async_entries_for_config_entry` is a stable API and
    # needs no identifier-signature assumptions.
    for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
        if (DOMAIN, old_id) not in device.identifiers:
            continue
        try:
            device_registry.async_update_device(
                device.id,
                new_identifiers=(device.identifiers - {(DOMAIN, old_id)})
                | {(DOMAIN, new_id)},
            )
        except ValueError:
            success = False
            _LOGGER.warning(
                "Could not migrate device identity %s -> %s", old_id, new_id
            )
    return success


def _async_remove_legacy_entities(
    hass: HomeAssistant, entry: ConfigEntry, base_id: str, host: str, port: int
) -> None:
    """Drop entities that were removed or replaced by newer platforms.

    Users upgrading in place keep every registry entry from the previous
    version, so anything this version no longer creates has to be deleted
    explicitly — otherwise it lingers forever as an `unavailable` orphan.

    Superseded / removed so far:
    - ``standby_mode`` was a read-only sensor, now a writable select.
    - ``serial`` was a diagnostic sensor, removed.
    - ``light_output`` was a diagnostic sensor, now a number entity.
    - ``setting-refresh`` was the refresh switch, removed when
      GET_REFRESH turned out to be an hour count; replaced by the
      ``refresh_timer`` number entity.
    - ``button-engine_refresh`` was removed: the NOTIFY command
      only marks the refresh-confirmation app's startup and does nothing
      on its own.
    - ``button-{input_source,patternless_auto_focus,manual_zoom,
      camera_calibration,depth_gsensor_calibration,framefit,
      generate_camera_pattern,smart_eye_protect_run}`` were removed: their
      effects (and, for the two calibration triggers, their side effects on
      the projector's calibration state) are not verified on a device.
    - ``setting-color_temp`` was removed: the pjctl values 0/1/2 have no
      confirmed mapping to the projector menu's colour-temperature options.
    - ``standby_mode`` was a writable select with "energy saving / fast
      start" labels; the 0/1 → label mapping is unverified, so the entity was
      dropped. The raw value stays available as the media_player attribute
      ``standby_mode``.
    - the remaining firmware-panel and one-shot calibration buttons
      (``manual_focus``, ``manual_qc``, ``manual_shift``, ``panel_alignment``,
      ``screen_fit``, ``btspk_mode``, ``floating_settings``, ``error_warning``,
      ``wall_color_fit``, ``auto_correction_run``, ``obstacle_avoidance_run``,
      ``geometry_reset``) were removed as well: their own comments only
      described what they were supposed to do, never what a device actually
      did, and several of them rewrite calibration or geometry state.
    - ``setting-auto_contrast`` was removed: write acknowledgement was
      verified, but its visible effect was not, and there is no read-back.
    """
    registry = er.async_get(hass)
    # unique_id 后缀 → 该后缀所属的平台。suffix 拼在 base_id 后面组成完整
    # unique_id;历史上还存在 host:port 形式的老 identity,两种都清。
    legacy: dict[str, tuple[str, ...]] = {
        "sensor": ("standby_mode", "serial", "light_output"),
        "switch": ("setting-refresh", "setting-auto_contrast"),
        "select": (
            "standby_mode",
            "setting-color_temp",
        ),
        "button": (
            "button-engine_refresh",
            "button-input_source",
            "button-patternless_auto_focus",
            "button-manual_zoom",
            "button-camera_calibration",
            "button-depth_gsensor_calibration",
            "button-framefit",
            "button-generate_camera_pattern",
            "button-smart_eye_protect_run",
            "button-manual_focus",
            "button-manual_qc",
            "button-manual_shift",
            "button-panel_alignment",
            "button-screen_fit",
            "button-btspk_mode",
            "button-floating_settings",
            "button-error_warning",
            "button-wall_color_fit",
            "button-auto_correction_run",
            "button-obstacle_avoidance_run",
            "button-geometry_reset",
        ),
    }
    wanted: set[tuple[str, str]] = set()
    for platform, suffixes in legacy.items():
        for suffix in suffixes:
            wanted.add((platform, f"{base_id}-{suffix}"))
            wanted.add((platform, f"{host}:{port}-{suffix}"))

    # 遍历本条目自己的实体,而不是用 registry.async_get_entity_id(...) ——
    # 后者签名是 (domain, platform, unique_id)。此前注释把 (platform,
    # DOMAIN) 描述为传反；核对 HA 2024.12/2026.12 后更正：domain 是实体
    # 域（如 switch），platform 才是集成域 epson_ef，不能凭变量名判顺序。
    # 当前按条目遍历，避免逐条构造查找键，并确保不清理其它配置项的实体。
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if (entity.domain, entity.unique_id) in wanted:
            registry.async_remove(entity.entity_id)
            _LOGGER.info("Removed legacy entity %s (superseded)", entity.entity_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up from a config entry."""
    host = entry.data["host"]
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)
    api = EpsonApi(host, port)

    try:
        product = await api.get_product_name()
        if product is None:
            raise ConfigEntryNotReady(f"Cannot reach {host}:{port}")
        base_id, serial = await _async_get_base_id(hass, entry, api, host, port)
    except BaseException:
        await api.close()
        raise
    # Options take precedence over the value captured when the entry was added.
    poll_interval = entry.options.get(
        CONF_POLL_INTERVAL,
        entry.data.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
    )
    coordinator = Ef50Coordinator(hass, api, poll_interval)
    try:
        _async_remove_legacy_entities(hass, entry, base_id, host, port)
        coordinator.async_commit_state(product=product)
        await coordinator.async_config_entry_first_refresh()
        hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
            "api": api,
            "coordinator": coordinator,
            "product": product,
            "base_id": base_id,
            "serial": serial,
        }

        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        async_register_services(hass)
        entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    except BaseException:
        # First refresh can already own background diagnostics. Clean them up
        # on exceptions AND cancellation, before closing their HTTP session.
        try:
            if entry.entry_id in hass.data.get(DOMAIN, {}):
                await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        finally:
            try:
                await coordinator.async_shutdown()
            finally:
                await api.close()
                store = hass.data.get(DOMAIN, {})
                store.pop(entry.entry_id, None)
                if not store:
                    hass.data.pop(DOMAIN, None)
                    async_unregister_services(hass)
        raise
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id)
        await data["coordinator"].async_shutdown()
        await data["api"].close()
        if not hass.data[DOMAIN]:
            hass.data.pop(DOMAIN, None)
            async_unregister_services(hass)
    return unload_ok
