#!/usr/bin/env python3
"""Read-only pjctl diagnostics; --toggle-power explicitly enables a blind key.

A failed read is reported as failed/timeout/unavailable, never as proof of off.
Only the dedicated product+light probe interprets observed power state.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os

try:
    from .verify_full import load_api
except ImportError:  # Direct CLI invocation.
    from verify_full import load_api


async def attempt(api, command, params=None, *, timeout=6):
    mod = load_api()
    try:
        data = await api.request(command, params=params, timeout=timeout)
        return {
            "command": command,
            "status": "success",
            "response": data.get("response"),
        }
    except mod.EpsonApiTimeout:
        return {"command": command, "status": "timeout"}
    except mod.EpsonApiUnavailable as err:
        return {"command": command, "status": "unavailable", "error": str(err)}
    except mod.EpsonApiCommandFailed as err:
        return {"command": command, "status": "command_failed", "error": str(err)}
    except mod.EpsonApiError as err:
        return {"command": command, "status": "error", "error": str(err)}


async def async_main(args):
    api = load_api().EpsonApi(args.host, args.port)
    try:
        commands = [
            ("CONFIG_GET_PRODUCT_NAME", None),
            ("CONFIG_GET_LIGHT_TIME", None),
            ("CONFIG_GET_SALES_AREA", None),
            ("CONFIG_GET_PJ_STANDBY_MODE", None),
        ]
        if args.toggle_power:
            commands.append(("NOTIFY_KEYEVENT", "26"))
        results = []
        for command, params in commands:
            results.append(await attempt(api, command, params))
            # A timeout may leave Binder holding the global cmdlock. Stop
            # optional work instead of repeatedly queueing behind it.
            if results[-1]["status"] in ("timeout", "unavailable"):
                break
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0 if all(r["status"] == "success" for r in results) else 1
    finally:
        await api.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", nargs="?", default=os.environ.get("EPSON_HOST"))
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--toggle-power", action="store_true")
    args = parser.parse_args()
    if not args.host:
        parser.error("provide host or EPSON_HOST")
    return asyncio.run(async_main(args))


if __name__ == "__main__":
    raise SystemExit(main())
