#!/usr/bin/env python3
"""Require behavioral regressions to detect protocol and state-decision faults.

Each mutation runs in a disposable copy; source checkout and device are untouched.
This is a targeted sentinel set, not a full mutation coverage score.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MUTATIONS = {
    "digest_hash": (
        "api.py",
        'response = _md5(f"{ha1}:{nonce}:{nc}:{cnonce}:{qop}:{ha2}")',
        'response = "0" * 32',
        "test_protocol_reference.py",
    ),
    "api_path": (
        "const.py",
        'API_PATH = "/api/pjctl"',
        'API_PATH = "/api/pjctl-broken"',
        "test_protocol_reference.py",
    ),
    "setting_command": (
        "const.py",
        'set_command="CONFIG_SET_AUTO_CORRECTION"',
        'set_command="CONFIG_SET_AUTO_CORRECTION_TYPO"',
        "test_protocol_reference.py",
    ),
    "turn_on_noop": (
        "media_player.py",
        "async def async_turn_on(self) -> None:\n",
        "async def async_turn_on(self) -> None:\n        return\n",
        "test_entity_behaviors.py",
    ),
    "token_size_control": (
        "api.py",
        'len(params.split(" "))',
        "len(params)",
        "test_protocol_reference.py",
    ),
    "focus_tolerance_off_by_one": (
        "api.py",
        "if abs(remaining) <= tol:",
        "if abs(remaining) < tol:",
        "test_api.py",
    ),
    "duplicate_diagnostic_worker": (
        "coordinator.py",
        "and self._diagnostic_task is None",
        "and True",
        "test_review_fixes.py",
    ),
    "ignore_diag_only_commit": (
        "coordinator.py",
        "if settings or diag:",
        "if settings:",
        "test_coordinator_conditions.py",
    ),
    "ignore_stopping_worker": (
        "coordinator.py",
        "if generation != self._diagnostic_generation or self._stopping:",
        "if generation != self._diagnostic_generation:",
        "test_coordinator_conditions.py",
    ),
}


def check(python=sys.executable, *, timeout=60):
    root = Path(__file__).resolve().parents[1]
    results = []
    environment = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    environment.pop("PYTHONPATH", None)
    with tempfile.TemporaryDirectory(prefix="epson-mutations-") as name:
        destination = Path(name)
        for directory in ("custom_components", "tests", "tools"):
            shutil.copytree(
                root / directory,
                destination / directory,
                ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"),
            )
        shutil.copy2(root / "hacs.json", destination / "hacs.json")
        for label, (filename, original, replacement, test_file) in MUTATIONS.items():
            target = destination / "custom_components" / "epson_ef" / filename
            source = target.read_text()
            if source.count(original) != 1:
                raise RuntimeError(f"Mutation {label} no longer matches exactly once")
            target.write_text(source.replace(original, replacement))
            try:
                run = subprocess.run(
                    [
                        python,
                        "-m",
                        "unittest",
                        "discover",
                        "-s",
                        "tests/unit",
                        "-t",
                        ".",
                        "-p",
                        test_file,
                        "-v",
                    ],
                    cwd=destination,
                    env=environment,
                    text=True,
                    capture_output=True,
                    timeout=timeout,
                )
                # Import errors, infrastructure failures, and hangs are not
                # evidence that a behavioral assertion killed the mutation.
                detected = (
                    run.returncode == 1
                    and "FAIL:" in run.stderr
                    and "Ran " in run.stderr
                )
                results.append(
                    {
                        "mutation": label,
                        "detected": detected,
                        "output": run.stderr[-5000:]
                        if not detected
                        else "behavioral assertion failed as expected",
                    }
                )
            except subprocess.TimeoutExpired:
                results.append(
                    {"mutation": label, "detected": False, "output": "timed out"}
                )
            finally:
                target.write_text(source)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()
    results = check(args.python)
    print(json.dumps(results, indent=2))
    return 0 if all(result["detected"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
