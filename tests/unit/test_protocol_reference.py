"""Independent App-derived contracts through actual HTTP, not canned success."""

from __future__ import annotations

import asyncio
import json
import unittest
from unittest.mock import patch

from tests.unit.test_api import (
    EpsonApi,
    EpsonApiCommandFailed,
    EpsonApiError,
)
from epson_ef.api import EpsonApiTimeout
from epson_ef import const
from tests.unit.test_state_and_entities import _coordinator
from tests.support.projector import CONTRACT, Fault, PjctlServer, Projector, VirtualClock


class ContractTests(unittest.TestCase):
    def test_reference_model_matches_actual_readonly_device_capture(self):
        from pathlib import Path

        capture = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "fixtures/hb71_readonly_capture.json"
            ).read_text()
        )
        model = Projector(**capture["scenario"])
        for sample in capture["requests"]:
            with self.subTest(command=sample["command"]):
                self.assertEqual(sample["http_status"], 200)
                self.assertEqual(
                    model.execute(sample["command"], 0, None), sample["body"]
                )

    def test_settings_match_independent_verified_wire_baseline(self):
        definitions = {
            d.key: d for d in (*const.WRITABLE_SWITCHES, *const.WRITABLE_SELECTS)
        }
        self.assertEqual(set(definitions), set(CONTRACT["settings"]))
        for key, (get, set_, values, _) in CONTRACT["settings"].items():
            with self.subTest(key=key):
                actual = definitions[key]
                self.assertEqual((actual.get_command, actual.set_command), (get, set_))
                self.assertEqual(
                    [o.value for o in actual.options] or ["0", "1"], values
                )

    def test_buttons_match_independent_app_call_sites(self):
        self.assertEqual({d.key for d in const.BUTTON_DEFS}, set(CONTRACT["buttons"]))


class ReferenceHttpTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = await PjctlServer().__aenter__()
        self.api = EpsonApi("127.0.0.1", self.server.port)

    async def asyncTearDown(self):
        await self.api.close()
        await self.server.__aexit__()

    async def test_actual_digest_path_and_nonce_cache(self):
        self.assertEqual(await self.api.get_product_name(), "HB71")
        self.assertEqual(await self.api.get_product_name(), "HB71")
        self.assertEqual(self.server.unauthorized, 1)
        self.assertEqual(
            self.server.requests, [("CONFIG_GET_PRODUCT_NAME", 0, None)] * 2
        )

    async def test_invalid_digest_is_rejected_by_independent_server(self):
        with patch("epson_ef.api.DIGEST_PASSWORD", "incorrect"):
            with self.assertRaises(EpsonApiError):
                await self.api.request("CONFIG_GET_PRODUCT_NAME")
        self.assertEqual(self.server.requests, [])
        self.assertEqual(self.server.unauthorized, 2)

    async def test_invalid_path_is_rejected(self):
        self.api._url += "-broken"
        with self.assertRaises(EpsonApiError):
            await self.api.request("CONFIG_GET_PRODUCT_NAME")
        self.assertFalse(self.server.requests)

    async def test_all_settings_round_trip_and_invalid_write_retains_state(self):
        definitions = {
            d.key: d for d in (*const.WRITABLE_SWITCHES, *const.WRITABLE_SELECTS)
        }
        for key, (_, _, values, _) in CONTRACT["settings"].items():
            with self.subTest(key=key):
                for value in values:
                    await self.api.set_setting(definitions[key], value)
                    self.assertEqual(
                        await self.api.get_setting(definitions[key]), value
                    )
                    self.assertEqual(self.server.model.settings[key], value)
                with self.assertRaises(ValueError):
                    await self.api.set_setting(definitions[key], "255")
                self.assertEqual(self.server.model.settings[key], values[-1])

    async def test_all_buttons_match_golden_payloads(self):
        for definition in const.BUTTON_DEFS:
            with self.subTest(key=definition.key):
                await self.api.press_button(definition)
                command, params = CONTRACT["buttons"][definition.key]
                self.assertEqual(
                    self.server.requests[-1],
                    (command, 0 if params is None else len(params.split(" ")), params),
                )
        self.assertEqual(self.server.model.zoom, 0)
        self.assertEqual(self.server.model.shift, [0, 0])

    async def test_wrong_size_and_unknown_command_are_rejected(self):
        await self.api.get_product_name()
        async with self.api._session.post(
            self.api._url,
            json={"id": "CONFIG_SET_LIGHT_OUTPUT", "size": 2, "params": "55"},
            headers={"Authorization": self.api._digest_header("POST", "/api/pjctl")},
        ) as response:
            self.assertEqual((await response.json())["resultCode"], 1)
        self.assertEqual(self.server.model.light_output, 100)
        with self.assertRaisesRegex(EpsonApiError, "HTTP 400"):
            await self.api.request("CONFIG_SET_AUTO_CORRECTION_TYPO", "1")

    async def test_firmware_fail_and_timeout_are_not_success(self):
        for code in (1, 2):
            with self.subTest(code=code):
                self.server.faults.append(Fault("CONFIG_SET_LIGHT_OUTPUT", code=code))
                with self.assertRaises(EpsonApiCommandFailed):
                    await self.api.set_light_output(55)
                self.assertEqual(self.server.model.light_output, 100)

    async def test_slow_plan_reads_all_27_commands(self):
        snapshot = {}
        for read in self.api.slow_read_plan():
            for section, value in (
                await self.api.read_slow_state(read, timeout=1)
            ).items():
                if isinstance(value, dict):
                    snapshot.setdefault(section, {}).update(value)
                else:
                    snapshot[section] = value
        self.assertEqual(len(self.server.requests), 27)
        self.assertEqual(
            set(snapshot["settings"]),
            set(CONTRACT["settings"])
            | {"light_output", "focus_position", "refresh_timer"},
        )
        self.assertEqual(snapshot["diag"]["focus_range"], "0 264")

    async def test_notify_success_does_not_prove_physical_effect(self):
        self.server.model.notify_effects = False
        await self.api.send_keyevent(26)
        self.assertEqual(await self.api.probe_state(verify=False), ("on", (191, 2971)))
        self.assertFalse(await self.api.wait_for_state("off", timeout_s=0.02))

    async def test_timeout_does_not_release_server_lock_or_keep_queuing_diagnostics(
        self,
    ):
        release = asyncio.Event()
        fault = Fault("CONFIG_GET_MEASURE_DISTANCE", block=release)
        self.server.faults.append(fault)
        try:
            reads = self.api.slow_read_plan()
            c = _coordinator.Ef50Coordinator(None, self.api, 15)
            c._diagnostic_remaining = len(reads)
            with patch.dict(
                type(c)._run_diagnostics.__globals__, DIAGNOSTIC_REQUEST_TIMEOUT=0.02
            ):
                await c._run_diagnostics(reads, c._diagnostic_generation, c._revision)
            self.assertTrue(fault.entered.is_set())
            self.assertTrue(self.api.slow_read_blocked)
            self.assertTrue(self.server.lock.locked())
            self.assertEqual(len(self.server.requests), 1)
            self.assertTrue(c._diagnostics_due)
            with self.assertRaises(EpsonApiTimeout):
                await self.api.request("CONFIG_GET_PRODUCT_NAME", timeout=0.02)
        finally:
            release.set()
        self.assertEqual((await self.api.probe_state(verify=False))[0], "on")
        self.assertFalse(self.api.slow_read_blocked)

    async def test_malformed_http_responses_degrade_reads_and_raise_on_writes(self):
        for raw in (
            "not json",
            "[]",
            "null",
            '{"resultCode":null}',
            '{"resultCode":"bad"}',
            '{"resultCode":0,"response":42}',
        ):
            with self.subTest(raw=raw):
                self.server.faults.append(
                    Fault("CONFIG_GET_PRODUCT_NAME", raw_body=raw)
                )
                self.assertIsNone(await self.api.get_product_name())
                self.server.faults.append(
                    Fault("CONFIG_SET_LIGHT_OUTPUT", raw_body=raw)
                )
                with self.assertRaises(EpsonApiError):
                    await self.api.set_light_output(55)

    async def test_optional_decode_failures_are_omitted_without_fake_zeros(self):
        for command, raw in (
            ("CONFIG_GET_REFRESH", "bad"),
            ("CONFIG_GET_FOCUS", "0"),
            ("CONFIG_GET_FOCUS", ""),
        ):
            with self.subTest(command=command, raw=raw):
                params = "RANGE" if command == "CONFIG_GET_FOCUS" else None
                read = next(
                    r
                    for r in self.api.slow_read_plan()
                    if r.command == command and r.params == params
                )
                self.server.faults.append(
                    Fault(
                        command,
                        raw_body=json.dumps(self.server.model.result(response=raw)),
                    )
                )
                self.assertEqual(await self.api.read_slow_state(read, timeout=1), {})
        read = self.api.slow_read_plan()[0]
        self.server.faults.append(Fault(read.command, code=1))
        self.assertEqual(await self.api.read_slow_state(read, timeout=1), {})
        self.assertFalse(self.api.slow_read_blocked)

    async def test_external_remote_changes_are_observed_on_next_poll(self):
        self.assertEqual(await self.api.get_color_gain(), (81, 90, 100))
        self.server.model.rgb = [100, 110, 120]
        self.server.model.settings["vmute"] = "1"
        self.assertEqual(await self.api.get_color_gain(), (100, 110, 120))
        self.assertEqual(
            await self.api.get_setting(
                next(d for d in const.WRITABLE_SWITCHES if d.key == "vmute")
            ),
            "1",
        )

    async def test_actual_session_ownership(self):
        await self.api.get_product_name()
        session = self.api._session
        guest = EpsonApi("127.0.0.1", self.server.port, session=session)
        await guest.close()
        self.assertFalse(session.closed)
        await self.api.close()
        self.assertTrue(session.closed)

    async def test_lost_ack_does_not_mean_write_was_not_applied(self):
        self.server.faults.append(
            Fault("CONFIG_SET_LIGHT_OUTPUT", drop_after_apply=True)
        )
        with self.assertRaises(EpsonApiError):
            await self.api.set_light_output(55)
        self.assertEqual(self.server.model.light_output, 55)
        self.assertEqual(await self.api.get_light_output(), 55)

    async def test_power_deadline_includes_blocked_http(self):
        event = asyncio.Event()
        self.server.faults.append(Fault("CONFIG_GET_PRODUCT_NAME", block=event))
        start = asyncio.get_running_loop().time()
        try:
            self.assertFalse(await self.api.wait_for_state("off", timeout_s=0.03))
            self.assertLess(asyncio.get_running_loop().time() - start, 0.5)
        finally:
            event.set()


class MotorModelTests(unittest.IsolatedAsyncioTestCase):
    async def test_focus_converges_using_time_not_preselected_target_readings(self):
        for speed in (45, 65, 90):
            for initial, target in (
                (100, 200),
                (200, 20),
                (0, 264),
                (264, 0),
                (100, 101),
            ):
                with self.subTest(speed=speed, initial=initial, target=target):
                    clock = VirtualClock()
                    model = Projector(clock=clock.now)
                    model.focus_speed, model.focus_position = speed, initial
                    api = EpsonApi("unused", 8080)
                    commands = []

                    async def request(command, params=None, **kwargs):
                        commands.append((command, params))
                        return model.execute(
                            command,
                            0 if params is None else len(params.split(" ")),
                            params,
                        )

                    with (
                        patch.object(api, "request", side_effect=request),
                        patch("epson_ef.api.asyncio.sleep", clock.sleep),
                    ):
                        try:
                            final = await api.goto_focus(target)
                        except EpsonApiCommandFailed as err:
                            # A faster synthetic motor may exceed the fixed
                            # pulse budget. It may also converge if the control
                            # algorithm improves: require truthful reporting,
                            # not a particular target's forced failure.
                            self.assertEqual(speed, 90)
                            self.assertIn("did not converge", str(err))
                            self.assertGreater(
                                abs(round(model.focus_position) - target),
                                const.FOCUS_TOLERANCE,
                            )
                        else:
                            self.assertLessEqual(
                                abs(final - target), const.FOCUS_TOLERANCE
                            )
                    self.assertEqual(model.focus_direction, 0)
                    self.assertGreaterEqual(model.focus_position, 0)
                    self.assertLessEqual(model.focus_position, 264)

    async def test_stalled_motor_exhausts_budget_and_reports_failure(self):
        clock = VirtualClock()
        model = Projector(clock=clock.now)
        model.focus_speed = 0
        api = EpsonApi("unused", 8080)

        async def request(command, params=None, **kwargs):
            return model.execute(
                command, 0 if params is None else len(params.split(" ")), params
            )

        with (
            patch.object(api, "request", side_effect=request),
            patch("epson_ef.api.asyncio.sleep", clock.sleep),
        ):
            with self.assertRaisesRegex(EpsonApiCommandFailed, "did not converge"):
                await api.goto_focus(200)
        self.assertEqual(model.focus_position, 100)
        self.assertEqual(model.focus_direction, 0)

    async def test_step_direction_reversal_and_hard_limits(self):
        model = Projector(clock=lambda: 0)

        def step(params):
            return model.execute("CONFIG_SET_FOCUS", 1, params)

        step("INC")
        self.assertEqual(model.focus_position, 110)
        step("INC")
        self.assertEqual(model.focus_position, 111)
        step("DEC")
        self.assertEqual(model.focus_position, 101)
        model.focus_position = 0
        step("DEC")
        self.assertEqual(model.focus_position, 0)
        model.focus_position = 264
        step("INC")
        self.assertEqual(model.focus_position, 264)


class ModelTransitionTests(unittest.IsolatedAsyncioTestCase):
    async def test_power_and_auto_focus_ack_precede_delayed_effects(self):
        clock = VirtualClock()
        model = Projector(clock=clock.now, awake=False)
        model.power_delay = 2
        self.assertEqual(model.execute("NOTIFY_KEYEVENT", 1, "26")["resultCode"], 0)
        self.assertFalse(model.awake)
        await clock.sleep(1)
        model.advance()
        self.assertFalse(model.awake)
        await clock.sleep(1)
        model.advance()
        self.assertTrue(model.awake)
        model.auto_focus_delay = 1
        model.execute("NOTIFY_AUTO_FOCUS", 0, None)
        self.assertEqual(model.focus_position, 100)
        await clock.sleep(1)
        model.advance()
        self.assertEqual(model.focus_position, 196)

    async def test_lost_focus_start_ack_still_stops_reference_motor(self):
        clock = VirtualClock()
        model = Projector(clock=clock.now)
        api = EpsonApi("unused", 8080)

        async def request(command, params=None, **kwargs):
            response = model.execute(
                command, 0 if params is None else len(params.split(" ")), params
            )
            if params == "MAX":
                raise EpsonApiTimeout("lost ack after the motor started")
            return response

        with patch.object(api, "request", side_effect=request):
            with self.assertRaises(EpsonApiTimeout):
                await api.goto_focus(200)
        self.assertEqual(model.focus_direction, 0)


if __name__ == "__main__":
    unittest.main()
