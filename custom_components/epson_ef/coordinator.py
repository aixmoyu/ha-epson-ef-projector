"""Poll the projector and own shared, copy-on-write device state snapshots."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta, timezone
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import EpsonApi, EpsonApiCommandFailed, EpsonApiUnavailable, SlowRead
from .const import (
    DIAGNOSTIC_BATCH_TIMEOUT,
    DIAGNOSTIC_EVERY_N_POLLS,
    DIAGNOSTIC_READ_PAUSE,
    DIAGNOSTIC_REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)
_SECTIONS = ("settings", "diag")


class Ef50Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """The sole publisher of readable device state.

    Entity writes commit only after command success. Polls preserve any field
    committed after that poll started, and failed reads carry old values forward.
    Write-only values belong to their RestoreEntity, since polling cannot verify
    them. Published dictionaries are never modified in place by this integration.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        api: EpsonApi,
        poll_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="epson_ef",
            update_interval=timedelta(seconds=poll_interval),
        )
        self.api = api
        self._poll_count = 0
        self._revision = 0
        self._field_revisions: dict[tuple[str, ...], int] = {}
        self._color_gain_lock = asyncio.Lock()
        self._diagnostic_task: asyncio.Task[None] | None = None
        self._diagnostic_tasks: set[asyncio.Task[None]] = set()
        self._diagnostic_generation = 0
        self._diagnostic_cursor = 0
        self._diagnostic_remaining = 0
        self._diagnostics_due = True
        self._observed_state: str | None = None
        self._stopping = False

    def _merge_snapshot(
        self, patch: dict[str, Any], *, poll_revision: int | None = None
    ) -> dict[str, Any]:
        """Copy the latest snapshot, applying only non-superseded poll values."""
        result = dict(self.data or {})
        for section in _SECTIONS:
            if section in result:
                result[section] = dict(result[section])
        for key, value in patch.items():
            if key in _SECTIONS:
                target = result.setdefault(key, {})
                for field, item in value.items():
                    if (
                        poll_revision is None
                        or self._field_revisions.get((key, field), 0) <= poll_revision
                    ):
                        target[field] = item
            elif (
                poll_revision is None
                or self._field_revisions.get((key,), 0) <= poll_revision
            ):
                result[key] = value
        return result

    @callback
    def async_commit_state(
        self,
        *,
        settings: dict[str, str] | None = None,
        diag: dict[str, str] | None = None,
        **values: Any,
    ) -> None:
        """Publish a successful write to every listener without marking online.

        Unlike async_set_updated_data, a local write must not reset polling or
        change last_update_success: those remain owned by the polling lifecycle.
        This callback has no await, so versioning, publication and notification
        form one synchronous event-loop operation.
        """
        patch = dict(values)
        if settings is not None:
            patch["settings"] = settings
        if diag is not None:
            patch["diag"] = diag
        if settings or diag:
            self._diagnostics_due = True
        self._revision += 1
        for key, value in patch.items():
            if key in _SECTIONS:
                for field in value:
                    self._field_revisions[(key, field)] = self._revision
            else:
                self._field_revisions[(key,)] = self._revision
        self.data = self._merge_snapshot(patch)
        self.async_update_listeners()

    @callback
    def async_restore_setting(self, key: str, value: str) -> None:
        """Seed a missing value from HA restore state, never replace a reading."""
        if key not in ((self.data or {}).get("settings") or {}):
            self.async_commit_state(settings={key: value})

    @property
    def color_gain(self) -> tuple[int, int, int] | None:
        """Return the shared RGB reading used by all three channel entities."""
        raw = ((self.data or {}).get("diag") or {}).get("color_gain")
        parts = raw.split() if raw else []
        if len(parts) != 3:
            return None
        try:
            return int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            return None

    async def async_set_color_gain_channel(self, channel: int, value: int) -> None:
        """Serialize the shared read/modify/write and publish the complete RGB."""
        async with self._color_gain_lock:
            current = self.color_gain
            if current is None:
                raise EpsonApiCommandFailed(
                    "无法读取当前色彩增益(投影仪需处于唤醒状态并完成一次诊断轮询)"
                )
            rgb = list(current)
            rgb[channel] = value
            await self.api.set_color_gain(*rgb)
            self.async_commit_state(diag={"color_gain": " ".join(map(str, rgb))})

    async def _async_update_data(self) -> dict[str, Any]:
        poll_revision = self._revision
        self._poll_count += 1
        data: dict[str, Any] = {}
        try:
            state, light = await self.api.probe_state()
        except EpsonApiUnavailable as err:
            self._invalidate_diagnostics()
            raise UpdateFailed(f"projector unreachable: {err}") from err
        except EpsonApiCommandFailed as err:
            _LOGGER.debug("probe failed (%s), assuming standby", err)
            state, light = "off", None

        data["state"] = state
        if light:
            data["light_hours"], data["light_extra"] = light
            data["light_measured_at"] = dt_util.now(timezone.utc).isoformat()

        # Track observed power separately from optimistic UI writes. An off->on
        # transition and reconnect must not wait until the twelfth poll.
        if state != self._observed_state or not self.last_update_success:
            self._invalidate_diagnostics()
            self._observed_state = state
        if self._poll_count % DIAGNOSTIC_EVERY_N_POLLS == 0:
            self._diagnostics_due = True
        if (
            not self._stopping
            and self._diagnostics_due
            and self._diagnostic_task is None
        ):
            self._start_diagnostics(state)

        # Merge against the latest committed snapshot, not the poll's old one.
        # No await after merging: HA publishes this result before another write.
        return self._merge_snapshot(data, poll_revision=poll_revision)

    def _invalidate_diagnostics(self) -> None:
        """Discard a previous power/session's pending results without blocking."""
        self._diagnostic_generation += 1
        if self._diagnostic_task is not None:
            self._diagnostic_task.cancel()
            self._diagnostic_task = None
        self._diagnostic_cursor = self._diagnostic_remaining = 0
        self._diagnostics_due = True
        self._observed_state = None

    def _start_diagnostics(self, state: str) -> None:
        reads = self.api.slow_read_plan(awake=state == "on")
        if not reads:
            self._diagnostics_due = False
            return
        if not self._diagnostic_remaining:
            self._diagnostic_remaining = len(reads)
        self._diagnostics_due = False
        task = asyncio.create_task(
            self._run_diagnostics(reads, self._diagnostic_generation, self._revision),
            name="epson_ef diagnostics",
        )
        self._diagnostic_task = task
        self._diagnostic_tasks.add(task)
        task.add_done_callback(self._diagnostic_tasks.discard)

    async def _run_diagnostics(
        self, reads: tuple[SlowRead, ...], generation: int, revision: int
    ) -> None:
        """Publish partial optional readings within a bounded, resumable batch."""
        try:
            async with asyncio.timeout(DIAGNOSTIC_BATCH_TIMEOUT):
                while self._diagnostic_remaining:
                    index = self._diagnostic_cursor
                    # Advance before awaiting: a timed-out command cannot keep
                    # starving all commands that follow it on the next batch.
                    self._diagnostic_cursor = (index + 1) % len(reads)
                    self._diagnostic_remaining -= 1
                    patch = await self.api.read_slow_state(
                        reads[index], timeout=DIAGNOSTIC_REQUEST_TIMEOUT
                    )
                    # Do not queue the rest of the batch behind a Binder call
                    # that may still own the projector's global command lock.
                    # A later successful fast probe reopens optional reads.
                    if getattr(self.api, "slow_read_blocked", False):
                        return
                    if generation != self._diagnostic_generation or self._stopping:
                        return
                    if patch:
                        self.data = self._merge_snapshot(patch, poll_revision=revision)
                        self.async_update_listeners()
                    await asyncio.sleep(DIAGNOSTIC_READ_PAUSE)
        except TimeoutError:
            _LOGGER.debug(
                "Optional diagnostics reached batch budget; resuming next poll"
            )
        except Exception:
            _LOGGER.exception("Optional diagnostic batch failed")
        finally:
            if generation == self._diagnostic_generation:
                self._diagnostics_due |= self._diagnostic_remaining > 0
            if self._diagnostic_task is asyncio.current_task():
                self._diagnostic_task = None

    async def async_shutdown(self) -> None:
        """Cancel and join owned diagnostics before the API session is closed."""
        self._stopping = True
        self._invalidate_diagnostics()
        tasks = tuple(self._diagnostic_tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await super().async_shutdown()
