"""Tests for the Acmeda custom component helpers."""

from unittest.mock import MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from custom_components.acmeda.const import DOMAIN
from custom_components.acmeda.helpers import update_devices


def _register_roller_device(
    hass: HomeAssistant, config_entry: MagicMock, roller: MagicMock
) -> None:
    """Register a roller device the way AcmedaEntity.device_info does."""
    registry = dr.async_get(hass)
    registry.async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={(DOMAIN, str(roller.id))},
        manufacturer="Rollease Acmeda",
        name=roller.name,
    )


@pytest.mark.asyncio
async def test_update_devices_renames_device(
    hass: HomeAssistant,
    mock_config_entry: MagicMock,
    mock_roller: MagicMock,
) -> None:
    """Test a roller rename is propagated to the device registry."""
    _register_roller_device(hass, mock_config_entry, mock_roller)

    mock_roller.name = "Living room blind"
    await update_devices(hass, mock_config_entry, {mock_roller.id: mock_roller})

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, str(mock_roller.id)), mock_config_entry.entry_id
    )
    assert device is not None
    assert device.name == "Living room blind"


@pytest.mark.asyncio
async def test_update_devices_renames_device_without_deprecated_lookup(
    hass: HomeAssistant,
    mock_config_entry: MagicMock,
    mock_roller: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test renames still work once async_get_device is removed in Home Assistant 2027.8.0."""

    def _removed(self: dr.DeviceRegistry, *args: object, **kwargs: object) -> None:
        raise AssertionError(
            "DeviceRegistry.async_get_device is deprecated and will be removed "
            "in Home Assistant 2027.8.0; use async_get_device_by_identifier"
        )

    monkeypatch.setattr(dr.DeviceRegistry, "async_get_device", _removed)
    _register_roller_device(hass, mock_config_entry, mock_roller)

    mock_roller.name = "Living room blind"
    await update_devices(hass, mock_config_entry, {mock_roller.id: mock_roller})

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, str(mock_roller.id)), mock_config_entry.entry_id
    )
    assert device is not None
    assert device.name == "Living room blind"
