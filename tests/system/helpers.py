"""Select fixtures matching the installed Home Assistant test runtime."""

import importlib.util

if importlib.util.find_spec("pytest_homeassistant"):
    from pytest_homeassistant.common import MockConfigEntry
else:
    from pytest_homeassistant_custom_component.common import MockConfigEntry

__all__ = ["MockConfigEntry"]
