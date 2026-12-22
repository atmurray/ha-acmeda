"""Shared fixtures for Acmeda tests."""

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_asyncio
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from custom_components.acmeda.const import DOMAIN


@pytest.fixture
def mock_config_entry() -> MagicMock:
    """Return a mocked config entry."""
    config_entry = MagicMock()
    config_entry.entry_id = "mock-config-entry-id"
    config_entry.domain = DOMAIN
    config_entry.subentries = {}
    config_entry.options = {}
    return config_entry


@pytest.fixture
def mock_roller() -> MagicMock:
    """Return a mocked Acmeda roller."""
    roller = MagicMock()
    roller.id = 1234567890123
    roller.name = "Roller"
    roller.battery = 50
    roller.battery_voltage = 11.2
    return roller


@pytest_asyncio.fixture
async def hass(tmp_path: Path, mock_config_entry: MagicMock) -> HomeAssistant:
    """Return a HomeAssistant instance with a real device registry."""
    hass = HomeAssistant(str(tmp_path))
    registry = dr.DeviceRegistry(hass)
    await registry.async_load(load_empty=True)
    hass.data[dr.DATA_REGISTRY] = registry

    hass.config_entries = MagicMock()
    hass.config_entries.async_get_entry = lambda entry_id: mock_config_entry

    yield hass
