"""Actions (spec HA §7.16). Each targets one space device; none controls a device.

- ``reset_index``: ``confirm`` must be true (schema error otherwise); resets every series.
- ``recompute_from_history``: ``confirm`` true; replays the stored ring with the current
  parameters. Never run automatically.
- ``record_surface_reading``: a contact or infrared surface reading; a spot check, and a
  calibration sample only where calibration applies (canonical §P).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import (
    ATTR_CONFIRM,
    DOMAIN,
    READING_SOURCE_OPTIONS,
    SERVICE_RECOMPUTE,
    SERVICE_RECORD_SURFACE_READING,
    SERVICE_RESET_INDEX,
    TEMPERATURE_UNIT_OPTIONS,
)
from .core import freshness as fr

if TYPE_CHECKING:
    from .coordinator import HygriskCoordinator

ATTR_DEVICE_ID = "device_id"
ATTR_TEMPERATURE = "temperature"
ATTR_UNIT = "unit"
ATTR_TIME = "time"
ATTR_SOURCE = "source"
RESET_BY_ACTION = "Mold index reset by action"
_UNITS = dict(
    zip(
        TEMPERATURE_UNIT_OPTIONS,
        (UnitOfTemperature.CELSIUS, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.KELVIN),
        strict=True,
    )
)

_CONFIRMED = vol.All(cv.boolean, vol.IsTrue())
RESET_SCHEMA = vol.Schema({vol.Required(ATTR_DEVICE_ID): cv.string, vol.Required(ATTR_CONFIRM): _CONFIRMED})
RECOMPUTE_SCHEMA = RESET_SCHEMA
READING_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Required(ATTR_TEMPERATURE): vol.Coerce(float),
        vol.Optional(ATTR_UNIT): vol.In(TEMPERATURE_UNIT_OPTIONS),
        vol.Optional(ATTR_TIME): cv.datetime,
        vol.Required(ATTR_SOURCE): vol.In(READING_SOURCE_OPTIONS),
    }
)


def _error(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders or None
    )


def _space(hass: HomeAssistant, device_id: str) -> tuple[HygriskCoordinator, str]:
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        raise _error("device_not_found")
    ids = {ident for domain, ident in device.identifiers if domain == DOMAIN}
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        coord = entry.runtime_data.coordinator
        for sid in ids & set(coord.spaces):
            return coord, sid
    raise _error("not_a_space")


def async_register_services(hass: HomeAssistant) -> None:
    async def reset(call: ServiceCall) -> None:
        coord, sid = _space(hass, call.data[ATTR_DEVICE_ID])
        await coord.async_reset(sid, RESET_BY_ACTION)

    async def recompute(call: ServiceCall) -> ServiceResponse:
        coord, sid = _space(hass, call.data[ATTR_DEVICE_ID])
        if coord.store_unreadable is not None:
            raise _error("store_unreadable")
        res = await coord.async_recompute(sid)
        return {"before": res.before, "after": res.after, "hours_replayed": res.hours_replayed}

    async def record(call: ServiceCall) -> ServiceResponse:
        coord, sid = _space(hass, call.data[ATTR_DEVICE_ID])
        unit = _UNITS[call.data[ATTR_UNIT]] if ATTR_UNIT in call.data else hass.config.units.temperature_unit
        ts_c = fr.plausible(
            TemperatureConverter.convert(call.data[ATTR_TEMPERATURE], unit, UnitOfTemperature.CELSIUS),
            fr.Role.PROBE_T,
        )
        if ts_c is None:
            raise _error("reading_out_of_range")
        when = call.data.get(ATTR_TIME) or dt_util.utcnow()
        if when.tzinfo is None:
            when = dt_util.as_utc(when.replace(tzinfo=dt_util.get_default_time_zone()))
        res = await coord.async_record_reading(sid, ts_c, when.timestamp(), call.data[ATTR_SOURCE])
        if res.status == "not_in_ring":
            raise _error("time_outside_history")
        if res.status == "no_air":
            raise _error("no_air_data")
        band = res.band
        out: dict[str, Any] = {
            "surface_humidity": res.surface_rh,
            "surface_humidity_low": band.low if band else None,
            "surface_humidity_high": band.high if band else None,
            "qualified": res.qualified,
            "qualifying_count": res.qualifying_count,
            "calibrated_factor": res.f,
        }
        return out

    hass.services.async_register(DOMAIN, SERVICE_RESET_INDEX, reset, schema=RESET_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_RECOMPUTE, recompute, schema=RECOMPUTE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RECORD_SURFACE_READING,
        record,
        schema=READING_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
