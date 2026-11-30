"""Services of the deep sleep cube integration."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.const import ATTR_DEVICE_ID, CONF_ADDRESS
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr

from .const import (
    ATTR_INTENSITY,
    ATTR_PROGRAM,
    ATTR_WAKE_TIME,
    DOMAIN,
    SERVICE_START_PROGRAM,
    SERVICE_STOP_PROGRAM,
)
from .coordinator import DeepCubeCoordinator
from .protocol import Intensity, Program

_START_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Optional(ATTR_PROGRAM): vol.Coerce(Program),
        vol.Optional(ATTR_INTENSITY): vol.Coerce(Intensity),
        vol.Optional(ATTR_WAKE_TIME): cv.time,
    }
)
_STOP_SCHEMA = vol.Schema({vol.Required(ATTR_DEVICE_ID): cv.string})


def _coordinator(call: ServiceCall) -> DeepCubeCoordinator:
    """Find the coordinator of the cube a service call targets.

    The device is matched to its config entry by the cube address stored in
    the device identifiers, not through the device's list of config entries:
    that list is deprecated in Home Assistant 2026.11 and its replacement is
    missing from the oldest supported version.
    """
    device = dr.async_get(call.hass).async_get(call.data[ATTR_DEVICE_ID])
    if device is not None:
        addresses = {
            address for domain, address in device.identifiers if domain == DOMAIN
        }
        for entry in call.hass.config_entries.async_loaded_entries(DOMAIN):
            if entry.data[CONF_ADDRESS] in addresses:
                return entry.runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="device_not_found"
    )


async def _async_start_program(call: ServiceCall) -> None:
    """Start a program on a cube."""
    await _coordinator(call).async_start_program(
        call.data.get(ATTR_PROGRAM),
        call.data.get(ATTR_INTENSITY),
        call.data.get(ATTR_WAKE_TIME),
    )


async def _async_stop_program(call: ServiceCall) -> None:
    """Stop the program running on a cube."""
    await _coordinator(call).async_stop_program()


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the services of the integration."""
    hass.services.async_register(
        DOMAIN, SERVICE_START_PROGRAM, _async_start_program, schema=_START_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_STOP_PROGRAM, _async_stop_program, schema=_STOP_SCHEMA
    )
