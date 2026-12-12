"""Named declaration contracts, independent of Home Assistant.

Previously, extending positional rows broke consumer unpacking and disabled all
entities. Definitions now use frozen keyword-only dataclasses; checks protect
entity keys, option mappings and their translation contract instead of row width.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, is_dataclass
import json
import pathlib
import sys
import types
import unittest

_PKG_DIR = (
    pathlib.Path(__file__).resolve().parents[2] / "custom_components" / "epson_ef"
)
if "epson_ef" not in sys.modules:
    _pkg = types.ModuleType("epson_ef")
    _pkg.__path__ = [str(_PKG_DIR)]
    sys.modules["epson_ef"] = _pkg

from epson_ef import const  # noqa: E402

TABLE_SOURCES = {
    "WRITABLE_SWITCHES": "const.py",
    "WRITABLE_SELECTS": "const.py",
    "AMBIENT_LIGHT_SWITCHES": "const.py",
    "BUTTON_DEFS": "const.py",
    "COLOR_GAIN_CHANNELS": "const.py",
}


class ConstContractTests(unittest.TestCase):
    def test_declarations_have_unique_keys(self):
        for name in TABLE_SOURCES:
            rows = getattr(const, name)
            with self.subTest(table=name):
                self.assertTrue(rows)
                self.assertEqual(len(rows), len({row.key for row in rows}))

    def test_declarations_are_immutable(self):
        for name in TABLE_SOURCES:
            for row in getattr(const, name):
                with self.subTest(table=name, key=row.key):
                    self.assertTrue(is_dataclass(row))
                    with self.assertRaises(FrozenInstanceError):
                        row.key = "changed"

    def test_declarations_require_named_fields(self):
        for name in TABLE_SOURCES:
            for row in getattr(const, name):
                with self.subTest(table=name, key=row.key):
                    with self.assertRaises(TypeError):
                        type(row)(row.key)

    def test_declared_entities_have_all_translations(self):
        platforms = {
            "switch": (*const.WRITABLE_SWITCHES, *const.AMBIENT_LIGHT_SWITCHES),
            "select": const.WRITABLE_SELECTS,
            "button": const.BUTTON_DEFS,
            "number": const.COLOR_GAIN_CHANNELS,
        }
        for filename in (
            "strings.json",
            "translations/en.json",
            "translations/zh-Hans.json",
        ):
            strings = json.loads((_PKG_DIR / filename).read_text())
            for platform, definitions in platforms.items():
                for definition in definitions:
                    with self.subTest(file=filename, key=definition.key):
                        self.assertIn(definition.key, strings["entity"][platform])

    def test_select_mappings_are_unambiguous_and_keep_existing_values(self):
        expected = {
            "dynamic_contrast": {"0": "关", "1": "正常", "2": "高速"},
            "projection": {"0": "正投", "1": "吊装", "2": "背投", "3": "吊装/背投"},
            "picture_preference": {"35": "色彩", "6": "明亮"},
        }
        for definition in const.WRITABLE_SELECTS:
            with self.subTest(key=definition.key):
                actual = {option.value: option.label for option in definition.options}
                self.assertEqual(actual, expected[definition.key])
                self.assertEqual(len(actual), len(definition.options))
                self.assertEqual(len(set(actual.values())), len(actual))


if __name__ == "__main__":
    unittest.main()
