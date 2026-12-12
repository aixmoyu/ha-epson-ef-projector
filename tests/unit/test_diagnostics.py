"""Diagnostic export owns assembly/delegation; HA redaction itself has real ST."""

from datetime import timedelta
import types
import unittest
from unittest.mock import Mock

from tests.unit.test_state_and_entities import _load


class DiagnosticsExportTests(unittest.IsolatedAsyncioTestCase):
    async def test_export_delegates_each_sensitive_section_without_exposing_auth(self):
        redacted = [
            {"section": section} for section in ("entry", "identity", "state", "api")
        ]
        redact = Mock(side_effect=redacted)
        module = _load("diagnostics.py", CONF_HOST="host", async_redact_data=redact)
        entry = types.SimpleNamespace(
            entry_id="entry",
            version=2,
            data={"host": "private"},
            options={"poll_interval": 30},
        )
        state = {"settings": {"vmute": "1"}}
        hass = types.SimpleNamespace(
            data={
                "epson_ef": {
                    "entry": {
                        "base_id": "PRIVATE-SERIAL",
                        "product": "HB71",
                        "coordinator": types.SimpleNamespace(
                            data=state,
                            last_update_success=False,
                            update_interval=timedelta(seconds=15),
                        ),
                        "api": types.SimpleNamespace(
                            _host="private",
                            _port=8080,
                            _auth=("private-nonce", "realm", "auth"),
                        ),
                    }
                }
            }
        )
        result = await module.async_get_config_entry_diagnostics(hass, entry)
        self.assertIs(result["entry"], redacted[0])
        self.assertIs(result["identity"], redacted[1])
        self.assertIs(result["coordinator"]["data"], redacted[2])
        self.assertIs(result["api"], redacted[3])
        self.assertFalse(result["coordinator"]["last_update_success"])
        self.assertEqual(result["coordinator"]["update_interval"], "0:00:15")
        sections = [call.args[0] for call in redact.call_args_list]
        self.assertEqual(
            sections[0], {"version": 2, "data": entry.data, "options": entry.options}
        )
        self.assertEqual(sections[1], {"base_id": "PRIVATE-SERIAL", "product": "HB71"})
        self.assertEqual(sections[2], state)
        self.assertEqual(
            sections[3], {"host": "private", "port": 8080, "digest_nonce_cached": True}
        )
        for call in redact.call_args_list:
            self.assertEqual(call.args[1], {"host", "base_id", "serial"})
        self.assertNotIn("private-nonce", str(sections))

    async def test_unloaded_entry_exports_empty_state_and_no_cached_nonce(self):
        module = _load(
            "diagnostics.py",
            CONF_HOST="host",
            async_redact_data=lambda data, keys: data,
        )
        hass = types.SimpleNamespace(data={})
        entry = types.SimpleNamespace(
            entry_id="missing", version=2, data={}, options={}
        )
        result = await module.async_get_config_entry_diagnostics(hass, entry)
        self.assertEqual(result["coordinator"]["data"], {})
        self.assertIsNone(result["coordinator"]["last_update_success"])
        self.assertFalse(result["api"]["digest_nonce_cached"])


if __name__ == "__main__":
    unittest.main()
