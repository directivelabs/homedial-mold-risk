"""Config flows for Homedial Mold Risk (spec HA §7.5-§7.8; D-14; SO-3).

- One site config entry (outdoor source, optional ground reference, default tolerances).
- One ``space`` subentry per space: type → sensors → details → surface → material.
- Site options (freshness, warm-up, reference, diagnostics, tolerances) use a plain
  ``OptionsFlow``; site and space reconfigure finish with ``async_update_and_abort``. The
  entry's update listener reloads it, so no reload variant of these helpers is used.
- Every number (ranges, steps, defaults) comes from ``core/const.py``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter, TemperatureDeltaConverter

from .const import (
    AGENCY_REFERENCES,
    ATTIC_TYPE_OPTIONS,
    BAND_SCHEME_OPTIONS,
    CALIBRATION_MODE_OPTIONS,
    CONF_AIR_HUMIDITY,
    CONF_AIR_RATING_MAX,
    CONF_AIR_RATING_MIN,
    CONF_AIR_TEMPERATURE,
    CONF_ATTIC_TYPE,
    CONF_BAND_SCHEME,
    CONF_CALIBRATED_F,
    CONF_CALIBRATION_MODE,
    CONF_CALIBRATION_NIGHT_ONLY,
    CONF_CALIBRATION_VALUE,
    CONF_CLEAR_CALIBRATION,
    CONF_CRAWL_TYPE,
    CONF_DECLINE_COEFFICIENT,
    CONF_DUCT_PROBE,
    CONF_EQUIPMENT_ENTITY,
    CONF_EXTERIOR_SURFACE,
    CONF_FROZEN_OVERRIDE,
    CONF_GROUND_CONTACT,
    CONF_GROUND_REFERENCE,
    CONF_GROUND_REFERENCE_UNIT,
    CONF_JOIST_OFFSET,
    CONF_MATERIAL_CLASS,
    CONF_NAME,
    CONF_NEAR_EQUIPMENT,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PROBE,
    CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE,
    CONF_REFERENCE_SPACE,
    CONF_RH_OFFSET,
    CONF_ROOM_ABOVE,
    CONF_SALT_CHECK_DATE,
    CONF_SOILED,
    CONF_SPACE_TYPE,
    CONF_SPOT_PRESET,
    CONF_STALE_OUTDOOR_OVERRIDE,
    CONF_STALE_SENSOR_OVERRIDE,
    CONF_TOLERANCE_RH,
    CONF_TOLERANCE_RH_OVERRIDE,
    CONF_TOLERANCE_T,
    CONF_TOLERANCE_T_OVERRIDE,
    CONF_WALL_COVERING,
    CONF_WOOD_MC,
    CRAWL_TYPE_OPTIONS,
    DECLINE_COEFFICIENT_OPTIONS,
    DOMAIN,
    EQUIPMENT_DOMAINS,
    EXTERIOR_SURFACE_OPTIONS,
    GROUND_CONTACT_OPTIONS,
    MATERIAL_CLASS_OPTIONS,
    OPT_AGENCY_REFERENCE,
    OPT_DETAILED_DIAGNOSTICS,
    OPT_FROZEN,
    OPT_PROBE_FROZEN_MOVEMENT,
    OPT_STALE_OUTDOOR,
    OPT_STALE_SENSOR,
    OPT_WARMUP,
    README_URL,
    ROOM_TYPES,
    SPACE_TYPES,
    SPOT_PRESET_OPTIONS,
    SUBENTRY_SPACE,
    TEMPERATURE_UNIT_OPTIONS,
    TERMS_URL,
    VERY_SENSITIVE_DEFAULT_TYPES,
    WALL_COVERING_OPTIONS,
)
from .core import const as c

UNIT_KEYS = dict(
    zip(
        TEMPERATURE_UNIT_OPTIONS,
        (UnitOfTemperature.CELSIUS, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.KELVIN),
        strict=True,
    )
)
CELSIUS = UnitOfTemperature.CELSIUS
KELVIN = UnitOfTemperature.KELVIN


# --- Unit helpers (HA §7.12) ---------------------------------------------------------------------


def display_temp_unit(hass: HomeAssistant) -> str:
    return hass.config.units.temperature_unit


def unit_key_for(hass: HomeAssistant) -> str:
    unit = display_temp_unit(hass)
    return next(k for k, v in UNIT_KEYS.items() if v == unit)


def delta_to_display(hass: HomeAssistant, kelvin: float) -> float:
    """A stored temperature difference (K) in the HA unit system (×1.8 for °F, no offset)."""
    return TemperatureDeltaConverter.convert(kelvin, KELVIN, display_temp_unit(hass))


def delta_from_display(hass: HomeAssistant, value: float) -> float:
    return TemperatureDeltaConverter.convert(value, display_temp_unit(hass), KELVIN)


def _delta_selector(hass: HomeAssistant, allowed: tuple[float, float]) -> selector.NumberSelector:
    lo, hi = (delta_to_display(hass, v) for v in allowed)
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=lo,
            max=hi,
            step="any",
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement=display_temp_unit(hass),
        )
    )


def _hours_selector(allowed_s: tuple[float, float]) -> selector.NumberSelector:
    lo, hi = (v / c.HOUR_S.value for v in allowed_s)
    return selector.NumberSelector(
        selector.NumberSelectorConfig(min=lo, max=hi, step="any", mode=selector.NumberSelectorMode.BOX)
    )


def _number(allowed: tuple[float, float], unit: str | None = None) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=allowed[0],
            max=allowed[1],
            step="any",
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement=unit,
        )
    )


def _select(options: tuple[str, ...], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=list(options), translation_key=key, mode=selector.SelectSelectorMode.DROPDOWN
        )
    )


def _entity(domain: str | list[str], device_class: str | None = None) -> selector.EntitySelector:
    cfg: dict[str, Any] = {"domain": domain}
    if device_class is not None:
        cfg["device_class"] = device_class
    return selector.EntitySelector(selector.EntitySelectorConfig(**cfg))


def _unit_of(hass: HomeAssistant, entity_id: str) -> tuple[bool, str | None]:
    """(known, unit) from the state, else from the entity registry (HA §7.6)."""
    state = hass.states.get(entity_id)
    if state is not None and state.state not in ("unavailable", "unknown"):
        return True, state.attributes.get("unit_of_measurement")
    reg = er.async_get(hass).async_get(entity_id)
    if reg is not None and reg.unit_of_measurement is not None:
        return True, reg.unit_of_measurement
    return False, None


def validate_temperature_entity(hass: HomeAssistant, entity_id: str, allow_weather: bool = False) -> bool:
    """Reject a known wrong unit; accept an unknown one (runtime validation handles it)."""
    if allow_weather and entity_id.startswith("weather."):
        state = hass.states.get(entity_id)
        if state is None:
            return True
        unit = state.attributes.get("temperature_unit")
        return state.attributes.get("temperature") is not None and unit in TemperatureConverter.VALID_UNITS
    known, unit = _unit_of(hass, entity_id)
    return not known or unit in TemperatureConverter.VALID_UNITS


def validate_humidity_entity(hass: HomeAssistant, entity_id: str) -> bool:
    known, unit = _unit_of(hass, entity_id)
    return not known or unit == PERCENTAGE


def _in_range(value: float, rng: tuple[float, float]) -> bool:
    return rng[0] <= value <= rng[1]


def _name_ok(name: str) -> bool:
    lo, hi = c.NAME_LENGTH.value
    return lo <= len(name.strip()) <= hi


# --- Site config flow ------------------------------------------------------------------------------


def _site_schema(hass: HomeAssistant, reconfigure: bool) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if not reconfigure:
        fields[vol.Required(CONF_NAME)] = selector.TextSelector()
    fields[vol.Optional(CONF_OUTDOOR_TEMPERATURE)] = selector.EntitySelector(
        selector.EntitySelectorConfig(
            filter=[
                selector.EntityFilterSelectorConfig(domain="sensor", device_class="temperature"),
                selector.EntityFilterSelectorConfig(domain="weather"),
            ]
        )
    )
    fields[vol.Optional(CONF_OUTDOOR_HUMIDITY)] = _entity("sensor", "humidity")
    fields[vol.Optional(CONF_GROUND_REFERENCE)] = selector.NumberSelector(
        selector.NumberSelectorConfig(step=c.TG_ENTRY_STEP.value, mode=selector.NumberSelectorMode.BOX)
    )
    fields[vol.Optional(CONF_GROUND_REFERENCE_UNIT, default=unit_key_for(hass))] = _select(
        TEMPERATURE_UNIT_OPTIONS, "temperature_unit"
    )
    if not reconfigure:
        fields[vol.Optional(CONF_TOLERANCE_RH, default=c.TOLERANCE_RH_PCT.value)] = _number(
            c.TOLERANCE_RH_PCT.allowed, PERCENTAGE
        )
        fields[vol.Optional(CONF_TOLERANCE_T, default=delta_to_display(hass, c.TOLERANCE_T_K.value))] = _delta_selector(
            hass, c.TOLERANCE_T_K.allowed
        )
    return vol.Schema(fields)


def _validate_site(hass: HomeAssistant, user_input: dict[str, Any]) -> tuple[dict[str, str], dict[str, Any]]:
    """Validate and normalise site fields to internal units. Returns (errors, data)."""
    errors: dict[str, str] = {}
    data: dict[str, Any] = {}
    if CONF_NAME in user_input:
        if not _name_ok(user_input[CONF_NAME]):
            errors[CONF_NAME] = "name_length"
        data[CONF_NAME] = user_input[CONF_NAME].strip()
    outdoor = user_input.get(CONF_OUTDOOR_TEMPERATURE)
    if outdoor:
        if not validate_temperature_entity(hass, outdoor, allow_weather=True):
            errors[CONF_OUTDOOR_TEMPERATURE] = "invalid_temperature_source"
        data[CONF_OUTDOOR_TEMPERATURE] = outdoor
    else:
        data[CONF_OUTDOOR_TEMPERATURE] = None
    humidity = user_input.get(CONF_OUTDOOR_HUMIDITY)
    if humidity:
        if not validate_humidity_entity(hass, humidity):
            errors[CONF_OUTDOOR_HUMIDITY] = "invalid_humidity_source"
        data[CONF_OUTDOOR_HUMIDITY] = humidity
    else:
        data[CONF_OUTDOOR_HUMIDITY] = None
    tg = user_input.get(CONF_GROUND_REFERENCE)
    if tg is not None:
        unit = UNIT_KEYS[user_input.get(CONF_GROUND_REFERENCE_UNIT, unit_key_for(hass))]
        tg_c = TemperatureConverter.convert(float(tg), unit, CELSIUS)
        if not _in_range(tg_c, c.OUTDOOR_PLAUSIBLE_C.value):
            errors[CONF_GROUND_REFERENCE] = "ground_reference_out_of_range"
        data[CONF_GROUND_REFERENCE] = tg_c
    else:
        data[CONF_GROUND_REFERENCE] = None
    if CONF_TOLERANCE_RH in user_input:
        data[CONF_TOLERANCE_RH] = float(user_input[CONF_TOLERANCE_RH])
    if CONF_TOLERANCE_T in user_input:
        data[CONF_TOLERANCE_T] = delta_from_display(hass, float(user_input[CONF_TOLERANCE_T]))
    return errors, data


class HygriskConfigFlow(ConfigFlow, domain=DOMAIN):
    """Site config flow."""

    VERSION = 1
    MINOR_VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data = _validate_site(self.hass, user_input)
            if not errors:
                return self.async_create_entry(title=data[CONF_NAME], data=data)
        schema = _site_schema(self.hass, reconfigure=False)
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={"readme_url": README_URL, "terms_url": TERMS_URL},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data = _validate_site(self.hass, user_input)
            if not errors:
                return self.async_update_and_abort(entry, data_updates=data)
        schema = self.add_suggested_values_to_schema(
            _site_schema(self.hass, reconfigure=True), user_input or dict(entry.data)
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HygriskOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_SPACE: SpaceSubentryFlow}


# --- Site options (HA §7.8) ------------------------------------------------------------------------


class HygriskOptionsFlow(OptionsFlow):
    """Freshness, warm-up, reference, diagnostics and default tolerances (plain OptionsFlow)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        hass = self.hass
        if user_input is not None:
            options = {
                OPT_STALE_SENSOR: float(user_input[OPT_STALE_SENSOR]) * c.HOUR_S.value,
                OPT_STALE_OUTDOOR: float(user_input[OPT_STALE_OUTDOOR]) * c.HOUR_S.value,
                OPT_FROZEN: float(user_input[OPT_FROZEN]) * c.HOUR_S.value,
                OPT_PROBE_FROZEN_MOVEMENT: delta_from_display(hass, float(user_input[OPT_PROBE_FROZEN_MOVEMENT])),
                OPT_WARMUP: bool(user_input[OPT_WARMUP]),
                OPT_AGENCY_REFERENCE: user_input[OPT_AGENCY_REFERENCE],
                OPT_DETAILED_DIAGNOSTICS: bool(user_input[OPT_DETAILED_DIAGNOSTICS]),
                CONF_TOLERANCE_RH: float(user_input[CONF_TOLERANCE_RH]),
                CONF_TOLERANCE_T: delta_from_display(hass, float(user_input[CONF_TOLERANCE_T])),
            }
            return self.async_create_entry(data=options)
        opts = effective_site_options(self.config_entry)
        schema = vol.Schema(
            {
                vol.Required(OPT_STALE_SENSOR): _hours_selector(c.STALE_SENSOR_S.allowed),
                vol.Required(OPT_STALE_OUTDOOR): _hours_selector(c.STALE_OUTDOOR_S.allowed),
                vol.Required(OPT_FROZEN): _hours_selector(c.FROZEN_LIMIT_S.allowed),
                vol.Required(OPT_PROBE_FROZEN_MOVEMENT): _delta_selector(hass, c.PROBE_FROZEN_MOVEMENT_K.allowed),
                vol.Required(OPT_WARMUP): selector.BooleanSelector(),
                vol.Required(OPT_AGENCY_REFERENCE): _select(AGENCY_REFERENCES, "agency_reference"),
                vol.Required(OPT_DETAILED_DIAGNOSTICS): selector.BooleanSelector(),
                vol.Required(CONF_TOLERANCE_RH): _number(c.TOLERANCE_RH_PCT.allowed, PERCENTAGE),
                vol.Required(CONF_TOLERANCE_T): _delta_selector(hass, c.TOLERANCE_T_K.allowed),
            }
        )
        suggested = {
            OPT_STALE_SENSOR: opts[OPT_STALE_SENSOR] / c.HOUR_S.value,
            OPT_STALE_OUTDOOR: opts[OPT_STALE_OUTDOOR] / c.HOUR_S.value,
            OPT_FROZEN: opts[OPT_FROZEN] / c.HOUR_S.value,
            OPT_PROBE_FROZEN_MOVEMENT: delta_to_display(hass, opts[OPT_PROBE_FROZEN_MOVEMENT]),
            OPT_WARMUP: opts[OPT_WARMUP],
            OPT_AGENCY_REFERENCE: opts[OPT_AGENCY_REFERENCE],
            OPT_DETAILED_DIAGNOSTICS: opts[OPT_DETAILED_DIAGNOSTICS],
            CONF_TOLERANCE_RH: opts[CONF_TOLERANCE_RH],
            CONF_TOLERANCE_T: delta_to_display(hass, opts[CONF_TOLERANCE_T]),
        }
        return self.async_show_form(step_id="init", data_schema=self.add_suggested_values_to_schema(schema, suggested))


def effective_site_options(entry: ConfigEntry) -> dict[str, Any]:
    """Site options with defaults from core/const.py; tolerances fall back to the entry data."""
    o: Mapping[str, Any] = entry.options
    return {
        OPT_STALE_SENSOR: o.get(OPT_STALE_SENSOR, c.STALE_SENSOR_S.value),
        OPT_STALE_OUTDOOR: o.get(OPT_STALE_OUTDOOR, c.STALE_OUTDOOR_S.value),
        OPT_FROZEN: o.get(OPT_FROZEN, c.FROZEN_LIMIT_S.value),
        OPT_PROBE_FROZEN_MOVEMENT: o.get(OPT_PROBE_FROZEN_MOVEMENT, c.PROBE_FROZEN_MOVEMENT_K.value),
        OPT_WARMUP: o.get(OPT_WARMUP, False),
        OPT_AGENCY_REFERENCE: o.get(OPT_AGENCY_REFERENCE, AGENCY_REFERENCES[0]),
        OPT_DETAILED_DIAGNOSTICS: o.get(OPT_DETAILED_DIAGNOSTICS, False),
        CONF_TOLERANCE_RH: o.get(CONF_TOLERANCE_RH, entry.data.get(CONF_TOLERANCE_RH, c.TOLERANCE_RH_PCT.value)),
        CONF_TOLERANCE_T: o.get(CONF_TOLERANCE_T, entry.data.get(CONF_TOLERANCE_T, c.TOLERANCE_T_K.value)),
    }


# --- Space subentry flow (HA §7.7, §7.8) -------------------------------------------------------------


def is_calibration_space(data: Mapping[str, Any]) -> bool:
    """Room or bathroom with exterior_surface ≠ no and ground contact = none (D-05)."""
    return (
        data.get(CONF_SPACE_TYPE) in ROOM_TYPES
        and data.get(CONF_EXTERIOR_SURFACE, "not_sure") != "no"
        and data.get(CONF_GROUND_CONTACT) == "none"
    )


def default_material(space_type: str) -> str:
    """D-07: crawl and attic very sensitive; all others sensitive."""
    return "very_sensitive" if space_type in VERY_SENSITIVE_DEFAULT_TYPES else "sensitive"


class SpaceSubentryFlow(ConfigSubentryFlow):
    """Add or reconfigure one space."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    # --- helpers ---------------------------------------------------------------------------
    def _other_spaces(self, types: tuple[str, ...], exclude: str | None = None) -> list[selector.SelectOptionDict]:
        entry = self._get_entry()
        return [
            selector.SelectOptionDict(value=sid, label=sub.title)
            for sid, sub in entry.subentries.items()
            if sub.subentry_type == SUBENTRY_SPACE and sub.data.get(CONF_SPACE_TYPE) in types and sid != exclude
        ]

    def _name_in_use(self, name: str, exclude: str | None) -> bool:
        entry = self._get_entry()
        return any(
            sub.title.strip().casefold() == name.strip().casefold()
            for sid, sub in entry.subentries.items()
            if sid != exclude
        )

    def _reconfiguring(self) -> bool:
        return self.source == SOURCE_RECONFIGURE

    def _current(self) -> dict[str, Any]:
        return dict(self._get_reconfigure_subentry().data) if self._reconfiguring() else self._data

    async def _finish_reconfigure(self, updates: dict[str, Any], title: str | None = None) -> SubentryFlowResult:
        sub = self._get_reconfigure_subentry()
        kwargs: dict[str, Any] = {"data_updates": updates}
        if title is not None:
            kwargs["title"] = title
        return self.async_update_and_abort(self._get_entry(), sub, **kwargs)

    # --- step 1: type ------------------------------------------------------------------------
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if user_input is not None:
            self._data[CONF_SPACE_TYPE] = user_input[CONF_SPACE_TYPE]
            return await self.async_step_sensors()
        schema = vol.Schema({vol.Required(CONF_SPACE_TYPE): _select(SPACE_TYPES, "space_type")})
        return self.async_show_form(step_id="user", data_schema=schema)

    # --- step 2: sensors -----------------------------------------------------------------------
    async def async_step_sensors(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        exclude = self._reconfigure_subentry_id if self._reconfiguring() else None
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not _name_ok(name):
                errors[CONF_NAME] = "name_length"
            elif self._name_in_use(name, exclude):
                errors[CONF_NAME] = "name_in_use"
            if not validate_temperature_entity(self.hass, user_input[CONF_AIR_TEMPERATURE]):
                errors[CONF_AIR_TEMPERATURE] = "invalid_temperature_source"
            if not validate_humidity_entity(self.hass, user_input[CONF_AIR_HUMIDITY]):
                errors[CONF_AIR_HUMIDITY] = "invalid_humidity_source"
            if not errors:
                fields = {
                    CONF_AIR_TEMPERATURE: user_input[CONF_AIR_TEMPERATURE],
                    CONF_AIR_HUMIDITY: user_input[CONF_AIR_HUMIDITY],
                }
                if self._reconfiguring():
                    return await self._finish_reconfigure(fields, title=name)
                self._data.update(fields)
                self._data["title"] = name
                return await self.async_step_details()
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): selector.TextSelector(),
                vol.Required(CONF_AIR_TEMPERATURE): _entity("sensor", "temperature"),
                vol.Required(CONF_AIR_HUMIDITY): _entity("sensor", "humidity"),
            }
        )
        suggested = user_input or (
            {**self._current(), CONF_NAME: self._get_reconfigure_subentry().title} if self._reconfiguring() else {}
        )
        return self.async_show_form(
            step_id="sensors", data_schema=self.add_suggested_values_to_schema(schema, suggested), errors=errors
        )

    # --- step 3: details -----------------------------------------------------------------------
    def _details_schema(self, data: Mapping[str, Any]) -> vol.Schema:
        t = data[CONF_SPACE_TYPE]
        fields: dict[Any, Any] = {}
        if t in ROOM_TYPES:
            fields[vol.Optional(CONF_EXTERIOR_SURFACE, default="not_sure")] = _select(
                EXTERIOR_SURFACE_OPTIONS, "exterior_surface"
            )
            fields[vol.Required(CONF_GROUND_CONTACT)] = _select(GROUND_CONTACT_OPTIONS, "ground_contact")
            fields[vol.Optional(CONF_WALL_COVERING, default="not_sure")] = _select(
                WALL_COVERING_OPTIONS, "wall_covering"
            )
        elif t == "below_grade":
            fields[vol.Optional(CONF_WALL_COVERING, default="not_sure")] = _select(
                WALL_COVERING_OPTIONS, "wall_covering"
            )
        elif t == "crawl_space":
            fields[vol.Optional(CONF_CRAWL_TYPE, default="unknown")] = _select(CRAWL_TYPE_OPTIONS, "crawl_type")
            rooms = self._other_spaces(ROOM_TYPES)
            if rooms:
                fields[vol.Optional(CONF_ROOM_ABOVE)] = selector.SelectSelector(
                    selector.SelectSelectorConfig(options=rooms, mode=selector.SelectSelectorMode.DROPDOWN)
                )
            if self._reconfiguring():
                fields[vol.Optional(CONF_JOIST_OFFSET, default=delta_to_display(self.hass, c.JOIST_OFFSET_K.value))] = (
                    _delta_selector(self.hass, c.JOIST_OFFSET_K.allowed)
                )
        elif t == "attic":
            fields[vol.Optional(CONF_ATTIC_TYPE, default="unknown")] = _select(ATTIC_TYPE_OPTIONS, "attic_type")
        return vol.Schema(fields)

    async def async_step_details(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        data = self._current()
        if user_input is not None or not self._details_schema(data).schema:
            fields = dict(user_input or {})
            if CONF_JOIST_OFFSET in fields:
                fields[CONF_JOIST_OFFSET] = delta_from_display(self.hass, float(fields[CONF_JOIST_OFFSET]))
            if data[CONF_SPACE_TYPE] in ROOM_TYPES and fields.get(CONF_GROUND_CONTACT) not in (
                "below_grade",
                "not_sure",
            ):
                fields.pop(CONF_WALL_COVERING, None)
            if self._reconfiguring():
                return await self._finish_reconfigure(fields)
            self._data.update(fields)
            return await self.async_step_surface()
        suggested = dict(data)
        if CONF_JOIST_OFFSET in suggested:
            suggested[CONF_JOIST_OFFSET] = delta_to_display(self.hass, suggested[CONF_JOIST_OFFSET])
        schema = self.add_suggested_values_to_schema(self._details_schema(data), suggested)
        return self.async_show_form(step_id="details", data_schema=schema)

    # --- step 4: surface and probes -----------------------------------------------------------
    def _surface_schema(self, data: Mapping[str, Any]) -> vol.Schema:
        fields: dict[Any, Any] = {}
        if is_calibration_space(data):
            fields[vol.Optional(CONF_SPOT_PRESET, default="open_exterior_wall")] = _select(
                SPOT_PRESET_OPTIONS, "spot_preset"
            )
        fields[vol.Optional(CONF_PROBE)] = _entity("sensor", "temperature")
        fields[vol.Optional(CONF_DUCT_PROBE)] = _entity("sensor", "temperature")
        fields[vol.Optional(CONF_WOOD_MC)] = _entity("sensor")
        fields[vol.Optional(CONF_EQUIPMENT_ENTITY)] = _entity(list(EQUIPMENT_DOMAINS))
        fields[vol.Optional(CONF_NEAR_EQUIPMENT, default=False)] = selector.BooleanSelector()
        if data[CONF_SPACE_TYPE] == "bathroom":
            rooms = self._other_spaces(("room",))
            if rooms:
                fields[vol.Optional(CONF_REFERENCE_SPACE)] = selector.SelectSelector(
                    selector.SelectSelectorConfig(options=rooms, mode=selector.SelectSelectorMode.DROPDOWN)
                )
        return vol.Schema(fields)

    async def async_step_surface(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        data = self._current()
        errors: dict[str, str] = {}
        if user_input is not None:
            for key in (CONF_PROBE, CONF_DUCT_PROBE):
                if user_input.get(key) and not validate_temperature_entity(self.hass, user_input[key]):
                    errors[key] = "invalid_temperature_source"
            if user_input.get(CONF_WOOD_MC) and not validate_humidity_entity(self.hass, user_input[CONF_WOOD_MC]):
                errors[CONF_WOOD_MC] = "invalid_percentage_source"
            if not errors:
                fields = {
                    k: user_input.get(k)
                    for k in (CONF_PROBE, CONF_DUCT_PROBE, CONF_WOOD_MC, CONF_EQUIPMENT_ENTITY, CONF_REFERENCE_SPACE)
                }
                fields[CONF_NEAR_EQUIPMENT] = bool(user_input.get(CONF_NEAR_EQUIPMENT, False))
                if is_calibration_space(data):
                    fields[CONF_SPOT_PRESET] = user_input.get(CONF_SPOT_PRESET, "open_exterior_wall")
                if self._reconfiguring():
                    return await self._finish_reconfigure(fields)
                self._data.update(fields)
                return await self.async_step_material()
        schema = self.add_suggested_values_to_schema(self._surface_schema(data), user_input or data)
        return self.async_show_form(step_id="surface", data_schema=schema, errors=errors)

    # --- step 5: material and decline ------------------------------------------------------------
    async def async_step_material(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        data = self._current()
        if user_input is not None:
            fields = {
                CONF_MATERIAL_CLASS: user_input[CONF_MATERIAL_CLASS],
                CONF_SOILED: bool(user_input.get(CONF_SOILED, False)),
                CONF_DECLINE_COEFFICIENT: user_input.get(CONF_DECLINE_COEFFICIENT, DECLINE_COEFFICIENT_OPTIONS[0]),
            }
            if self._reconfiguring():
                return await self._finish_reconfigure(fields)
            self._data.update(fields)
            title = self._data.pop("title")
            return self.async_create_entry(title=title, data=self._data)
        schema = vol.Schema(
            {
                vol.Required(CONF_MATERIAL_CLASS, default=default_material(data[CONF_SPACE_TYPE])): _select(
                    MATERIAL_CLASS_OPTIONS, "material_class"
                ),
                vol.Optional(CONF_SOILED, default=False): selector.BooleanSelector(),
                vol.Optional(CONF_DECLINE_COEFFICIENT, default=DECLINE_COEFFICIENT_OPTIONS[0]): _select(
                    DECLINE_COEFFICIENT_OPTIONS, "decline_coefficient"
                ),
            }
        )
        return self.async_show_form(
            step_id="material",
            data_schema=self.add_suggested_values_to_schema(schema, data if self._reconfiguring() else {}),
        )

    # --- reconfigure menu (HA §7.8) ----------------------------------------------------------------
    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        data = self._current()
        menu = ["sensors", "details", "surface", "material"]
        if data[CONF_SPACE_TYPE] in ("crawl_space", "attic", "garage"):
            menu.append("band_scheme")
        if is_calibration_space(data):
            menu.append("calibration")
        menu += ["sensor_accuracy", "freshness"]
        return self.async_show_menu(step_id="reconfigure", menu_options=menu)

    async def async_step_band_scheme(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if user_input is not None:
            return await self._finish_reconfigure({CONF_BAND_SCHEME: user_input[CONF_BAND_SCHEME]})
        schema = vol.Schema(
            {vol.Required(CONF_BAND_SCHEME, default="interior"): _select(BAND_SCHEME_OPTIONS, "band_scheme")}
        )
        return self.async_show_form(
            step_id="band_scheme", data_schema=self.add_suggested_values_to_schema(schema, self._current())
        )

    async def async_step_calibration(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            mode = user_input.get(CONF_CALIBRATION_MODE, "none")
            value = user_input.get(CONF_CALIBRATION_VALUE)
            f_user: float | None = None
            if mode == "f" and value is not None:
                f_user = float(value)
            elif mode == "cf" and value is not None:
                f_user = 1 / float(value) if float(value) >= 1 else None
                if f_user is None:
                    errors[CONF_CALIBRATION_VALUE] = "calibration_out_of_range"
            if f_user is not None and not (c.F_RANGE.value[0] < f_user <= c.F_RANGE.value[1]):
                errors[CONF_CALIBRATION_VALUE] = "calibration_out_of_range"
            if mode != "none" and value is None:
                errors[CONF_CALIBRATION_VALUE] = "calibration_out_of_range"
            if not errors:
                updates: dict[str, Any] = {
                    CONF_CALIBRATION_NIGHT_ONLY: bool(user_input.get(CONF_CALIBRATION_NIGHT_ONLY, True)),
                }
                if user_input.get(CONF_CLEAR_CALIBRATION):
                    # A one-time request: a new marker each time, applied once by the coordinator.
                    updates[CONF_CLEAR_CALIBRATION] = dt_util.utcnow().isoformat()
                    updates[CONF_CALIBRATED_F] = None
                elif mode != "none":
                    updates[CONF_CALIBRATED_F] = f_user
                return await self._finish_reconfigure(updates)
        schema = vol.Schema(
            {
                vol.Optional(CONF_CALIBRATION_MODE, default="none"): _select(
                    CALIBRATION_MODE_OPTIONS, "calibration_mode"
                ),
                vol.Optional(CONF_CALIBRATION_VALUE): selector.NumberSelector(
                    selector.NumberSelectorConfig(mode=selector.NumberSelectorMode.BOX, step="any")
                ),
                vol.Optional(CONF_CALIBRATION_NIGHT_ONLY, default=True): selector.BooleanSelector(),
                vol.Optional(CONF_CLEAR_CALIBRATION, default=False): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="calibration", data_schema=schema, errors=errors)

    async def async_step_sensor_accuracy(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        hass = self.hass
        errors: dict[str, str] = {}
        if user_input is not None:
            unit = display_temp_unit(hass)
            updates: dict[str, Any] = {
                CONF_TOLERANCE_RH_OVERRIDE: user_input.get(CONF_TOLERANCE_RH_OVERRIDE),
                CONF_TOLERANCE_T_OVERRIDE: (
                    delta_from_display(hass, float(user_input[CONF_TOLERANCE_T_OVERRIDE]))
                    if user_input.get(CONF_TOLERANCE_T_OVERRIDE) is not None
                    else None
                ),
                CONF_RH_OFFSET: float(user_input.get(CONF_RH_OFFSET, c.RH_OFFSET_PCT.value)),
                CONF_SALT_CHECK_DATE: user_input.get(CONF_SALT_CHECK_DATE),
            }
            for key in (CONF_AIR_RATING_MIN, CONF_AIR_RATING_MAX):
                raw = user_input.get(key)
                if raw is None:
                    updates[key] = None
                    continue
                v = TemperatureConverter.convert(float(raw), unit, CELSIUS)
                if not _in_range(v, c.AIR_PLAUSIBLE_C.value):
                    errors[key] = "rating_out_of_range"
                updates[key] = v
            lo, hi = updates[CONF_AIR_RATING_MIN], updates[CONF_AIR_RATING_MAX]
            if lo is not None and hi is not None and lo >= hi:
                errors[CONF_AIR_RATING_MAX] = "rating_out_of_range"
            if not errors:
                return await self._finish_reconfigure(updates)
        air_lo, air_hi = (
            TemperatureConverter.convert(v, CELSIUS, display_temp_unit(hass)) for v in c.AIR_PLAUSIBLE_C.value
        )
        schema = vol.Schema(
            {
                vol.Optional(CONF_TOLERANCE_RH_OVERRIDE): _number(c.TOLERANCE_RH_PCT.allowed, PERCENTAGE),
                vol.Optional(CONF_TOLERANCE_T_OVERRIDE): _delta_selector(hass, c.TOLERANCE_T_K.allowed),
                vol.Optional(CONF_RH_OFFSET, default=c.RH_OFFSET_PCT.value): _number(
                    c.RH_OFFSET_PCT.allowed, PERCENTAGE
                ),
                vol.Optional(CONF_SALT_CHECK_DATE): selector.DateSelector(),
                vol.Optional(CONF_AIR_RATING_MIN): _number((air_lo, air_hi), display_temp_unit(hass)),
                vol.Optional(CONF_AIR_RATING_MAX): _number((air_lo, air_hi), display_temp_unit(hass)),
            }
        )
        return self.async_show_form(step_id="sensor_accuracy", data_schema=schema, errors=errors)

    async def async_step_freshness(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        hass = self.hass
        if user_input is not None:

            def hours(key: str) -> float | None:
                v = user_input.get(key)
                return None if v is None else float(v) * c.HOUR_S.value

            pfm = user_input.get(CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE)
            return await self._finish_reconfigure(
                {
                    CONF_STALE_SENSOR_OVERRIDE: hours(CONF_STALE_SENSOR_OVERRIDE),
                    CONF_STALE_OUTDOOR_OVERRIDE: hours(CONF_STALE_OUTDOOR_OVERRIDE),
                    CONF_FROZEN_OVERRIDE: hours(CONF_FROZEN_OVERRIDE),
                    CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE: None if pfm is None else delta_from_display(hass, float(pfm)),
                }
            )
        schema = vol.Schema(
            {
                vol.Optional(CONF_STALE_SENSOR_OVERRIDE): _hours_selector(c.STALE_SENSOR_S.allowed),
                vol.Optional(CONF_STALE_OUTDOOR_OVERRIDE): _hours_selector(c.STALE_OUTDOOR_S.allowed),
                vol.Optional(CONF_FROZEN_OVERRIDE): _hours_selector(c.FROZEN_LIMIT_S.allowed),
                vol.Optional(CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE): _delta_selector(
                    hass, c.PROBE_FROZEN_MOVEMENT_K.allowed
                ),
            }
        )
        return self.async_show_form(step_id="freshness", data_schema=schema)
