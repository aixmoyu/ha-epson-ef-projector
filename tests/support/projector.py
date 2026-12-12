"""Reference pjctl server based on independently frozen App/device evidence.

Never imports the integration: bugs in its constants must fail against this
oracle. HTTP serialization/authentication follow WebServer, MCU state and motor
motion are scenario models, with provenance/limits in pjctl_contract.json.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import time

from aiohttp import web

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
CONTRACT = json.loads((FIXTURES_DIR / "pjctl_contract.json").read_text())
_REAL_SLEEP = asyncio.sleep


def md5(value: str) -> str:
    return hashlib.md5(value.encode()).hexdigest()


class VirtualClock:
    """Advance model time on sleep; yield without waiting for physical motion."""

    def __init__(self):
        self.value = 0.0

    def now(self):
        return self.value

    async def sleep(self, seconds):
        self.value += seconds
        await _REAL_SLEEP(0)


@dataclass
class Fault:
    command: str
    code: int | None = None
    status: int = 200
    raw_body: str | None = None
    block: asyncio.Event | None = None
    entered: asyncio.Event = field(default_factory=asyncio.Event)
    drop_after_apply: bool = False


class Projector:
    """Stateful backend: effects advance independently of HTTP acknowledgement."""

    def __init__(self, *, clock=None, serial="AUDIT-SERIAL", awake=True):
        self.clock = clock or time.monotonic
        self.serial = serial
        self.awake = awake
        self.interactive = awake
        self.product = "HB71"
        self.settings = {key: row[3] for key, row in CONTRACT["settings"].items()}
        self.light_output = 100
        self.refresh_timer = 4
        self.standby_mode = "0"
        self.rgb = [81, 90, 100]
        self.ambient = {3: False, 4: False, 5: False, 9: 0, 1: 3}
        self.pattern = False
        self.muted = False
        self.keys = []
        self.zoom = 0
        self.shift = [0, 0]
        self.focus_position = 100.0
        self.focus_direction = 0
        self.last_step_direction = 0
        self.focus_speed = 65.0
        self.focus_updated = self.clock()
        self.notify_effects = True
        self.power_off_delay = 0.0
        self.power_delay = 0.0
        self.pending_power = None
        self.auto_focus_delay = 0.0
        self.pending_focus = None

    def advance(self):
        now = self.clock()
        if self.pending_power and now >= self.pending_power[1]:
            self.awake = self.pending_power[0]
            self.pending_power = None
        if self.pending_focus and self.awake and now >= self.pending_focus[1]:
            self.focus_position = self.pending_focus[0]
            self.pending_focus = None
        if self.awake:
            self.focus_position = max(
                0,
                min(
                    264,
                    self.focus_position
                    + self.focus_direction
                    * self.focus_speed
                    * (now - self.focus_updated),
                ),
            )
        self.focus_updated = now

    def result(self, code=0, response=""):
        return {
            "resultCode": code,
            "configResultCode": {0: "SUCCESS", 1: "FAIL", 2: "TIMEOUT"}[code],
            "response": response,
        }

    def execute(self, command, size, params):
        self.advance()
        # WebServer forwards size verbatim. The model MCU checks the token
        # contract recorded in App calls and live regressions, not byte length.
        if size != (0 if params is None else len(params.split(" "))):
            return self.result(1)
        if command == "CONFIG_GET_PRODUCT_NAME":
            return self.result(response=self.product)
        if command == "CONFIG_GET_PJ_SNO":
            return self.result(response=self.serial if params == "1" else "")
        if command == "CONFIG_GET_PJ_STANDBY_MODE":
            # Read-only HB71 capture, 2026-12-12: product succeeds while both
            # LIGHT_TIME and STANDBY_MODE return firmware FAIL (HTTP 200).
            return (
                self.result(response=self.standby_mode)
                if self.awake
                else self.result(1)
            )
        if command == "CONFIG_SET_PJ_STANDBY_MODE":
            if params not in ("0", "1"):
                return self.result(1)
            self.standby_mode = params
            return self.result()
        if command.startswith("NOTIFY_"):
            if command not in ("NOTIFY_KEYEVENT", "NOTIFY_AUTO_FOCUS"):
                raise KeyError(command)
            if self.notify_effects:
                if command == "NOTIFY_KEYEVENT":
                    key = int(params)
                    self.keys.append(key)
                    if key == 26:
                        self.interactive = not self.interactive
                        self.pending_power = (
                            self.interactive,
                            self.clock()
                            + (
                                self.power_delay
                                if self.interactive
                                else self.power_off_delay
                            ),
                        )
                    elif key == 164:
                        self.muted = not self.muted
                elif self.awake:
                    self.pending_focus = (196, self.clock() + self.auto_focus_delay)
            # WebServer manufactures SUCCESS for NOTIFY even without a
            # successful Binder action; this must not imply physical completion.
            return self.result()
        known = set(CONTRACT["reads"]) | {
            "CONFIG_GET_LIGHT_TIME",
            "CONFIG_GET_LIGHT_OUTPUT",
            "CONFIG_SET_LIGHT_OUTPUT",
            "CONFIG_GET_REFRESH",
            "CONFIG_SET_REFRESH",
            "CONFIG_GET_COLOR_GAIN",
            "CONFIG_SET_COLOR_GAIN",
            "CONFIG_GET_FOCUS",
            "CONFIG_SET_FOCUS",
            "CONFIG_GET_AUTO_FOCUS",
            "CONFIG_SET_QC",
            "CONFIG_SET_AMBIENT_LIGHT",
            "CONFIG_GET_ESCVP",
            "CONFIG_SET_AUTO_CONTRAST",
        }
        known.update(
            command for row in CONTRACT["settings"].values() for command in row[:2]
        )
        if command not in known:
            raise KeyError(command)
        if not self.awake:
            return self.result(1)
        for key, (get, set_, allowed, _) in CONTRACT["settings"].items():
            if command == get:
                return (
                    self.result(response=self.settings[key])
                    if params is None
                    else self.result(1)
                )
            if command == set_:
                if params not in allowed:
                    return self.result(1)
                self.settings[key] = params
                return self.result()
        if command in CONTRACT["reads"]:
            expected, value = CONTRACT["reads"][command]
            return self.result(response=value) if params == expected else self.result(1)
        if command == "CONFIG_GET_LIGHT_TIME":
            return self.result(response="191 2971")
        if command == "CONFIG_GET_LIGHT_OUTPUT":
            return (
                self.result(response=str(self.light_output))
                if params == "0"
                else self.result(1)
            )
        if command == "CONFIG_SET_LIGHT_OUTPUT":
            value = int(params)
            if not 50 <= value <= 100:
                return self.result(1)
            self.light_output = value
        elif command == "CONFIG_GET_REFRESH":
            return self.result(response=str(self.refresh_timer))
        elif command == "CONFIG_SET_REFRESH":
            prefix, value = params.split()
            if prefix != "0" or not 1 <= int(value) <= 24:
                return self.result(1)
            self.refresh_timer = int(value)
        elif command == "CONFIG_GET_COLOR_GAIN":
            return (
                self.result(response=" ".join(map(str, self.rgb)))
                if params == "0"
                else self.result(1)
            )
        elif command == "CONFIG_SET_COLOR_GAIN":
            values = list(map(int, params.split()))
            if len(values) != 3 or not all(0 <= v <= 255 for v in values):
                return self.result(1)
            self.rgb = values
        elif command == "CONFIG_GET_FOCUS":
            if params == "RANGE":
                return self.result(response="0 264")
            if params != "POS":
                return self.result(1)
            return self.result(response=str(round(self.focus_position)))
        elif command == "CONFIG_SET_FOCUS":
            if params in ("MAX", "MIN", "OFF"):
                self.focus_direction = {"MAX": 1, "MIN": -1, "OFF": 0}[params]
            elif params in ("INC", "DEC"):
                direction = 1 if params == "INC" else -1
                self.focus_position = max(
                    0,
                    min(
                        264,
                        self.focus_position
                        + direction
                        * (1 if direction == self.last_step_direction else 10),
                    ),
                )
                self.last_step_direction = direction
            else:
                return self.result(1)
        elif command == "CONFIG_GET_AUTO_FOCUS":
            return (
                self.result(response={"0": "1", "1": "196"}.get(params, ""))
                if params in ("0", "1")
                else self.result(1)
            )
        elif command == "CONFIG_SET_AMBIENT_LIGHT":
            tokens = list(map(int, params.split()))
            kind, value = tokens[:2]
            if (kind in (1, 3, 9) and tokens[-1] != 48) or kind not in self.ambient:
                return self.result(1)
            if kind == 1 and value not in (3, 4, 5, 6):
                return self.result(1)
            self.ambient[kind] = value
        elif command == "CONFIG_GET_ESCVP":
            if params not in ("2 AGPATTERN 01", "2 AGPATTERN 00"):
                return self.result(1)
            self.pattern = params.endswith("01")
        elif command == "CONFIG_SET_QC":
            tokens = list(map(int, params.split()))
            if tokens[0] == 1 and len(tokens) == 2:
                self.zoom += tokens[1]
            elif tokens[0] == 2 and len(tokens) == 3:
                self.shift = [a + b for a, b in zip(self.shift, tokens[1:])]
            elif tokens == [5]:
                self.zoom, self.shift = 0, [0, 0]
            else:
                return self.result(1)
        elif command == "CONFIG_SET_AUTO_CONTRAST":
            if params not in ("0", "1"):
                return self.result(1)
        return self.result()


class PjctlServer:
    """Actual loopback HTTP, one shared command lock, explicit fault injection."""

    def __init__(self, model=None):
        self.model = model or Projector()
        self.lock = asyncio.Lock()
        self.requests = []
        self.faults = []
        self.nonce = "audit-nonce"
        self.unauthorized = 0
        self.runner = None

    def authorized(self, request):
        parts = {}
        for match in re.finditer(
            r'(\w+)=(?:"([^"]*)"|([^,\s]+))', request.headers.get("Authorization", "")
        ):
            parts[match[1]] = match[2] if match[2] is not None else match[3]
        if not all(
            key in parts for key in ("nonce", "nc", "cnonce", "qop", "response")
        ):
            return False
        auth = CONTRACT["auth"]
        ha1 = md5(f"{auth['username']}:{auth['realm']}:{auth['password']}")
        expected = md5(
            f"{ha1}:{parts['nonce']}:{parts['nc']}:{parts['cnonce']}:{parts['qop']}:{md5(request.method + ':' + request.path)}"
        )
        # Match actual WebServer.endsWith (no invented nonce-expiry policy).
        return expected.endswith(parts["response"])

    async def handle(self, request):
        if request.method != "POST" or request.path != CONTRACT["path"]:
            return web.Response(status=400, text="Unknown uri")
        if not self.authorized(request):
            self.unauthorized += 1
            return web.Response(
                status=401,
                headers={
                    "WWW-Authenticate": f'Digest realm="Secret Zone", nonce="{self.nonce}", algorithm="MD5", qop="auth"'
                },
            )
        async with self.lock:
            try:
                body = await request.json()
                command, size = body["id"], body["size"]
                params = body["params"] if size > 0 else None
                if not isinstance(command, str) or not isinstance(size, int):
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                return web.Response(status=400, text="invalid JSON data")
            self.requests.append((command, size, params))
            fault = next((f for f in self.faults if f.command == command), None)
            if fault:
                self.faults.remove(fault)
                fault.entered.set()
                if fault.block:
                    await fault.block.wait()
                if fault.raw_body is not None or fault.status != 200:
                    return web.Response(
                        status=fault.status, text=fault.raw_body or "fault"
                    )
                if fault.code is not None:
                    return web.json_response(self.model.result(fault.code))
            try:
                result = self.model.execute(command, size, params)
            except KeyError:
                return web.Response(status=400, text="UnKnown request id")
            except (ValueError, TypeError):
                result = self.model.result(1)
            if fault and fault.drop_after_apply:
                request.transport.close()
            return web.json_response(result)

    async def __aenter__(self):
        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", self.handle)
        self.runner = web.AppRunner(
            app, handler_cancellation=False, shutdown_timeout=0.1
        )
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await self.site.start()
        self.port = self.site._server.sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *args):
        if self.runner:
            await self.runner.cleanup()
