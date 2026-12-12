#!/usr/bin/env python3
"""Live smoke verification with machine-readable failures and state restoration.

This is a hardware smoke test, not HA ST. It changes power state and sends HOME.
The initial power state is restored in finally. A successful NOTIFY only proves
request acceptance; visible UI and physical effects need a separate observer.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import os
from pathlib import Path
import sys
import types


def load_api():
    """Load the HA-free production protocol layer without executing HA setup."""
    root = Path(__file__).resolve().parents[1] / "custom_components" / "epson_ef"
    if "epson_ef" not in sys.modules:
        pkg = types.ModuleType("epson_ef")
        pkg.__path__ = [str(root)]
        sys.modules["epson_ef"] = pkg
    return importlib.import_module("epson_ef.api")


async def safe_probe(api, *, attempts=3, delay=1):
    """Return an observed state; exhausted errors must never become 'off'."""
    mod = load_api()
    for attempt in range(attempts):
        try:
            return await api.probe_state(verify=False)
        except mod.EpsonApiError:
            if attempt + 1 == attempts:
                raise
            await asyncio.sleep(delay)
    raise ValueError("attempts must be positive")


async def ensure_state(api, target, *, timeout=45):
    """Toggle only after a successful state observation; require confirmation."""
    state, _ = await safe_probe(api)
    if state not in ("on", "off"):
        raise RuntimeError(f"Unknown power state: {state}")
    if state != target:
        await api.send_keyevent(26)
    if not await api.wait_for_state(target, timeout):
        raise RuntimeError(f"Power {target} was not confirmed")


async def verify(api, *, standby_wait=15, power_timeout=45):
    """Run checks and restore initial power even after failed transitions."""
    checks = []
    original_state = None

    def record(name, passed, detail=""):
        checks.append({"name": name, "passed": bool(passed), "detail": str(detail)})

    try:
        original_state, _ = await safe_probe(api)
        await ensure_state(api, "on", timeout=power_timeout)
        product = await api.get_product_name()
        record("product", product is not None, product)
        try:
            light = await api.get_light_time()
            record("light_time", True, light)
        except Exception as err:
            record("light_time", False, err)
        mode = await api.get_standby_mode()
        record("standby_mode_read", mode in ("0", "1"), mode)
        serial = await api.get_serial_number()
        record("serial", bool(serial), "present" if serial else "missing")
        await api.send_keyevent(3)
        record(
            "home_request_accepted",
            True,
            "NOTIFY acknowledgement; UI effect unverified",
        )
        if mode in ("0", "1"):
            try:
                await api.set_standby_mode(mode)
                readback = await api.get_standby_mode()
                record("standby_mode_same_value_write", readback == mode)
            finally:
                # Never invent a fallback mode when the original read failed.
                if await api.get_standby_mode() != mode:
                    await api.set_standby_mode(mode)
        else:
            record(
                "standby_mode_same_value_write", False, "skipped: original mode unknown"
            )
        await ensure_state(api, "off", timeout=power_timeout)
        record("power_off", True)
        await asyncio.sleep(standby_wait)
        # Waiting alone does not prove the firmware entered deep standby.
        await ensure_state(api, "on", timeout=power_timeout)
        record(
            "wake_from_observed_standby",
            True,
            "deep standby not independently confirmed",
        )
    except Exception as err:
        record("execution", False, err)
    finally:
        try:
            if original_state in ("on", "off"):
                try:
                    await ensure_state(api, original_state, timeout=power_timeout)
                    record("restore_initial_power", True)
                except Exception as err:
                    record("restore_initial_power", False, err)
        finally:
            await api.close()
    return {
        "passed": bool(checks) and all(c["passed"] for c in checks),
        "checks": checks,
    }


async def async_main(args):
    api = load_api().EpsonApi(args.host, args.port)
    report = await verify(
        api, standby_wait=args.standby_wait, power_timeout=args.power_timeout
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", nargs="?", default=os.environ.get("EPSON_HOST"))
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--standby-wait", type=float, default=15)
    parser.add_argument("--power-timeout", type=float, default=45)
    args = parser.parse_args()
    if not args.host:
        parser.error("provide host or EPSON_HOST")
    if args.power_timeout <= 0:
        parser.error("power-timeout must be positive")
    if args.standby_wait < 0:
        parser.error("standby-wait must be nonnegative")
    return asyncio.run(async_main(args))


if __name__ == "__main__":
    raise SystemExit(main())
