"""Decision boundaries in shared state and worker lifecycle.

These truth cases target individual operands of compound decisions. Python's
branch coverage alone does not establish condition coverage or formal MC/DC.
"""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import patch

from tests.unit.test_api import EpsonApiCommandFailed, EpsonApiUnavailable
from tests.unit.test_state_and_entities import _make_coordinator, _HomeAssistantError


class StateCommitConditions(unittest.IsolatedAsyncioTestCase):
    async def test_only_nonempty_settings_or_diagnostics_schedule_optional_reads(self):
        for settings, diag, expected in (
            (None, None, False),
            ({}, {}, False),
            ({"vmute": "1"}, None, True),
            (None, {"color_gain": "0 0 0"}, True),
        ):
            with self.subTest(settings=settings, diag=diag):
                c = _make_coordinator()
                c._diagnostics_due = False
                c.async_commit_state(settings=settings, diag=diag)
                self.assertEqual(c._diagnostics_due, expected)

    async def test_new_poll_accepts_fields_written_at_its_start_revision(self):
        c = _make_coordinator()
        c.async_commit_state(settings={"light_output": "55"}, state="off")
        merged = c._merge_snapshot(
            {"settings": {"light_output": "60"}, "state": "on"},
            poll_revision=c._revision,
        )
        self.assertEqual(merged["settings"]["light_output"], "60")
        self.assertEqual(merged["state"], "on")
        self.assertEqual(c.data["settings"]["light_output"], "55")

    async def test_color_gain_zero_channels_are_valid(self):
        c = _make_coordinator()
        c.async_commit_state(diag={"color_gain": "0 0 0"})
        self.assertEqual(c.color_gain, (0, 0, 0))

    async def test_color_gain_malformed_numbers_cannot_be_written(self):
        c = _make_coordinator()
        c.async_commit_state(diag={"color_gain": "bad bad bad"})
        self.assertIsNone(c.color_gain)
        snapshot = c.data
        with self.assertRaises(EpsonApiCommandFailed):
            await c.async_set_color_gain_channel(0, 120)
        self.assertIs(c.data, snapshot)
        c.api.set_color_gain.assert_not_awaited()


class WorkerConditions(unittest.IsolatedAsyncioTestCase):
    async def test_stopping_worker_cannot_publish_even_when_generation_matches(self):
        c = _make_coordinator()
        reached, release = asyncio.Event(), asyncio.Event()
        seen = []
        c.listeners.append(lambda: seen.append(c.data))

        async def read(*args, **kwargs):
            reached.set()
            await release.wait()
            return {"settings": {"light_output": "55"}}

        c.api.read_slow_state.side_effect = read
        before = c.data
        c._diagnostic_remaining = 1
        task = asyncio.create_task(
            c._run_diagnostics(("diag",), c._diagnostic_generation, c._revision)
        )
        c._diagnostic_task = task
        try:
            await asyncio.wait_for(reached.wait(), 1)
            c._stopping = True  # Keep the generation equal to isolate this operand.
            release.set()
            await task
            self.assertIs(c.data, before)
            self.assertEqual(seen, [])
            self.assertIsNone(c._diagnostic_task)
        finally:
            release.set()
            await c.async_shutdown()

    async def test_unreachable_probe_invalidates_previous_session(self):
        c = _make_coordinator()
        c._poll_count = 1
        c.api.probe_state.side_effect = EpsonApiUnavailable("network down")
        before = c.data
        generation = c._diagnostic_generation
        with self.assertRaises(_HomeAssistantError):
            await c._async_update_data()
        self.assertIs(c.data, before)
        self.assertGreater(c._diagnostic_generation, generation)
        self.assertTrue(c._diagnostics_due)
        self.assertIsNone(c._observed_state)

    async def test_optional_worker_error_keeps_snapshot_and_resumes_remaining_reads(
        self,
    ):
        c = _make_coordinator()
        before = c.data
        c.api.read_slow_state.side_effect = RuntimeError("optional decoder failed")
        globals_ = type(c)._run_diagnostics.__globals__
        with (
            patch.dict(globals_, DIAGNOSTIC_READ_PAUSE=0),
            self.assertLogs("epson_ef.offline_coordinator", level="ERROR"),
        ):
            c.data = await c._async_update_data()
            await c._diagnostic_task
        self.assertEqual(c.data["settings"], before["settings"])
        self.assertTrue(c._diagnostics_due)
        self.assertIsNone(c._diagnostic_task)
        self.assertEqual(c.api.read_slow_state.await_args.args, ("diag",))
        c.api.read_slow_state.side_effect = None
        c.api.read_slow_state.return_value = {"settings": {"refresh_timer": "12"}}
        with patch.dict(globals_, DIAGNOSTIC_READ_PAUSE=0):
            c.data = await c._async_update_data()
            await c._diagnostic_task
        self.assertEqual(c.api.read_slow_state.await_args_list[1].args, ("settings",))
        self.assertEqual(c.data["settings"]["refresh_timer"], "12")
        self.assertFalse(c._diagnostics_due)
        await c.async_shutdown()


if __name__ == "__main__":
    unittest.main()
