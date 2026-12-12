"""The live acceptance command must fail honestly and restore initial state."""

from __future__ import annotations

import contextlib
import io
import json
import types
import unittest
from unittest.mock import AsyncMock, patch

from tests.unit.test_api import EpsonApiError, EpsonApi
from tests.support.projector import PjctlServer, Fault
from tools import verify_full


class VerificationToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_exhausted_probe_propagates_unknown_not_off(self):
        api = types.SimpleNamespace(
            probe_state=AsyncMock(side_effect=EpsonApiError("offline"))
        )
        with patch.object(verify_full.asyncio, "sleep", new=AsyncMock()):
            with self.assertRaises(EpsonApiError):
                await verify_full.safe_probe(api)
        self.assertEqual(api.probe_state.await_count, 3)

    async def test_unreachable_device_does_not_receive_blind_toggle(self):
        api = types.SimpleNamespace(
            probe_state=AsyncMock(side_effect=EpsonApiError("offline")),
            send_keyevent=AsyncMock(),
            close=AsyncMock(),
        )
        with patch.object(verify_full.asyncio, "sleep", new=AsyncMock()):
            report = await verify_full.verify(api, standby_wait=0)
        self.assertFalse(report["passed"])
        api.send_keyevent.assert_not_awaited()
        api.close.assert_awaited_once()

    async def test_successful_smoke_restores_original_power_and_mode(self):
        for awake in (True, False):
            with self.subTest(awake=awake):
                async with PjctlServer() as server:
                    server.model.awake = awake
                    server.model.interactive = awake
                    api = EpsonApi("127.0.0.1", server.port)
                    report = await verify_full.verify(api, standby_wait=0)
                    self.assertTrue(report["passed"], report)
                    server.model.advance()
                    self.assertEqual(server.model.awake, awake)
                    self.assertEqual(server.model.standby_mode, "0")
                    self.assertIsNone(api._session)

    async def test_failed_read_does_not_invent_mode_and_report_fails(self):
        async with PjctlServer() as server:
            server.faults.append(Fault("CONFIG_GET_PJ_STANDBY_MODE", code=1))
            api = EpsonApi("127.0.0.1", server.port)
            report = await verify_full.verify(api, standby_wait=0)
            self.assertFalse(report["passed"])
            self.assertFalse(
                any(
                    cmd == "CONFIG_SET_PJ_STANDBY_MODE" for cmd, _, _ in server.requests
                )
            )
            server.model.advance()
            self.assertTrue(server.model.awake)

    async def test_command_exit_code_and_structured_json_follow_report(self):
        args = types.SimpleNamespace(
            host="unused", port=8080, standby_wait=0, power_timeout=45
        )
        for success in (False, True):
            with self.subTest(success=success):
                output = io.StringIO()
                report = {
                    "passed": success,
                    "checks": [{"name": "injected", "passed": success}],
                }
                with (
                    patch.object(
                        verify_full, "verify", new=AsyncMock(return_value=report)
                    ),
                    contextlib.redirect_stdout(output),
                ):
                    code = await verify_full.async_main(args)
                self.assertEqual(code, 0 if success else 1)
                self.assertEqual(json.loads(output.getvalue()), report)

    async def test_failed_power_transition_restores_and_closes(self):
        async with PjctlServer() as server:
            server.model.awake = False
            server.model.interactive = False
            api = EpsonApi("127.0.0.1", server.port)
            original = api.wait_for_state
            calls = 0

            async def confirm(target, timeout_s):
                nonlocal calls
                calls += 1
                if calls == 2:
                    return False
                return await original(target, timeout_s)

            with patch.object(api, "wait_for_state", side_effect=confirm):
                report = await verify_full.verify(api, standby_wait=0)
            self.assertFalse(report["passed"])
            server.model.advance()
            self.assertFalse(server.model.awake)
            self.assertIsNone(api._session)


class DiagnosticToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_diagnostics_do_not_toggle_power_and_report_timeout(self):
        from tools import diagnose_state

        async with PjctlServer() as server:
            args = types.SimpleNamespace(
                host="127.0.0.1", port=server.port, toggle_power=False
            )
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(await diagnose_state.async_main(args), 0)
            self.assertEqual(server.model.keys, [])
            api = EpsonApi("127.0.0.1", server.port)
            try:
                for error, expected in (
                    (verify_full.load_api().EpsonApiTimeout("timeout"), "timeout"),
                    (
                        verify_full.load_api().EpsonApiUnavailable("offline"),
                        "unavailable",
                    ),
                ):
                    with patch.object(api, "request", new=AsyncMock(side_effect=error)):
                        self.assertEqual(
                            (await diagnose_state.attempt(api, "X"))["status"], expected
                        )
            finally:
                await api.close()


if __name__ == "__main__":
    unittest.main()
