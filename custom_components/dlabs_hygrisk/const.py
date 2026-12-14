"""Home Assistant-facing names for Homedial Mold Risk.

Names only (domain, platforms, config keys, option keys). No numbers: every number lives in
core/const.py (CLAUDE.md §2.1, §4).
"""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "dlabs_hygrisk"
SUBENTRY_SPACE: Final = "space"
MANUFACTURER: Final = "Directive Labs"
README_URL: Final = "https://github.com/directivelabs/homedial-mold-risk#readme"
TERMS_URL: Final = "https://directivelabs.app/terms"
PLATFORMS: Final = ("sensor", "binary_sensor", "button")

# --- Site entry data (site config flow, HA §7.6) --------------------------------------------
CONF_NAME: Final = "name"
CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_OUTDOOR_HUMIDITY: Final = "outdoor_humidity"
CONF_GROUND_REFERENCE: Final = "ground_reference"  # stored in °C
CONF_GROUND_REFERENCE_UNIT: Final = "ground_reference_unit"  # flow-only field
CONF_TOLERANCE_RH: Final = "tolerance_rh"  # %RH
CONF_TOLERANCE_T: Final = "tolerance_t"  # stored in K (a temperature difference)

# --- Site options (HA §7.8) ------------------------------------------------------------------
OPT_STALE_SENSOR: Final = "stale_sensor"  # stored in s, shown in h
OPT_STALE_OUTDOOR: Final = "stale_outdoor"
OPT_FROZEN: Final = "frozen_limit"
OPT_PROBE_FROZEN_MOVEMENT: Final = "probe_frozen_movement"  # stored in K
OPT_WARMUP: Final = "warmup_from_statistics"
OPT_AGENCY_REFERENCE: Final = "agency_reference"
OPT_DETAILED_DIAGNOSTICS: Final = "detailed_diagnostics"
AGENCY_REFERENCES: Final = ("none", "us_epa", "us_cdc", "nyc", "ashrae_pd")

# --- Space subentry data (HA §7.7, §7.8) -------------------------------------------------------
CONF_SPACE_TYPE: Final = "space_type"
CONF_AIR_TEMPERATURE: Final = "air_temperature"
CONF_AIR_HUMIDITY: Final = "air_humidity"
CONF_EXTERIOR_SURFACE: Final = "exterior_surface"
CONF_GROUND_CONTACT: Final = "ground_contact"
CONF_WALL_COVERING: Final = "wall_covering"
CONF_CRAWL_TYPE: Final = "crawl_type"
CONF_ROOM_ABOVE: Final = "room_above"
CONF_ATTIC_TYPE: Final = "attic_type"
CONF_SPOT_PRESET: Final = "spot_preset"
CONF_PROBE: Final = "probe"
CONF_DUCT_PROBE: Final = "duct_probe"
CONF_WOOD_MC: Final = "wood_mc"
CONF_EQUIPMENT_ENTITY: Final = "equipment_entity"
CONF_NEAR_EQUIPMENT: Final = "near_equipment"
CONF_REFERENCE_SPACE: Final = "reference_space"
CONF_MATERIAL_CLASS: Final = "material_class"
CONF_SOILED: Final = "soiled"
CONF_JOIST_OFFSET: Final = "joist_offset"  # stored in K
CONF_DECLINE_COEFFICIENT: Final = "decline_coefficient"
CONF_BAND_SCHEME: Final = "band_scheme"
CONF_CALIBRATION_MODE: Final = "calibration_mode"  # none / f / cf
CONF_CALIBRATION_VALUE: Final = "calibration_value"
CONF_CALIBRATED_F: Final = "calibrated_f"  # the user-entered f (param_hash member)
CONF_CALIBRATION_NIGHT_ONLY: Final = "calibration_night_only"
CONF_CLEAR_CALIBRATION: Final = "clear_calibration"  # one-time request marker (UTC ISO time)
CONF_TOLERANCE_RH_OVERRIDE: Final = "tolerance_rh_override"
CONF_TOLERANCE_T_OVERRIDE: Final = "tolerance_t_override"
CONF_RH_OFFSET: Final = "rh_offset"
CONF_SALT_CHECK_DATE: Final = "salt_check_date"
CONF_AIR_RATING_MIN: Final = "air_sensor_rating_min"  # stored in °C
CONF_AIR_RATING_MAX: Final = "air_sensor_rating_max"
CONF_STALE_SENSOR_OVERRIDE: Final = "stale_sensor_override"
CONF_STALE_OUTDOOR_OVERRIDE: Final = "stale_outdoor_override"
CONF_FROZEN_OVERRIDE: Final = "frozen_limit_override"
CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE: Final = "probe_frozen_movement_override"
CONF_TEMPERATURE_UNIT: Final = "temperature_unit"  # flow-only unit select

SPACE_TYPES: Final = ("room", "bathroom", "below_grade", "crawl_space", "attic", "garage")
EXTERIOR_SURFACE_OPTIONS: Final = ("yes", "no", "not_sure")
GROUND_CONTACT_OPTIONS: Final = ("none", "below_grade", "slab", "not_sure")
WALL_COVERING_OPTIONS: Final = ("bare", "covered", "not_sure")
CRAWL_TYPE_OPTIONS: Final = ("sealed", "vented", "hybrid", "unknown")
ATTIC_TYPE_OPTIONS: Final = ("vented", "unvented", "unknown")
SPOT_PRESET_OPTIONS: Final = ("open_exterior_wall", "hidden_spot")
MATERIAL_CLASS_OPTIONS: Final = ("very_sensitive", "sensitive", "medium_resistant", "resistant")
DECLINE_COEFFICIENT_OPTIONS: Final = ("ashrae_default", "relatively_low", "spruce", "significant", "pine_original")
BAND_SCHEME_OPTIONS: Final = ("interior", "shifted")
CALIBRATION_MODE_OPTIONS: Final = ("none", "f", "cf")
TEMPERATURE_UNIT_OPTIONS: Final = ("celsius", "fahrenheit", "kelvin")
READING_SOURCE_OPTIONS: Final = ("contact", "infrared")
EQUIPMENT_DOMAINS: Final = ("binary_sensor", "switch", "fan", "input_boolean", "humidifier", "climate")

# Spaces that use calibrated or design f: room or bathroom, exterior_surface ≠ no, ground contact none.
ROOM_TYPES: Final = ("room", "bathroom")
VERY_SENSITIVE_DEFAULT_TYPES: Final = ("crawl_space", "attic")

# --- Actions ---------------------------------------------------------------------------------
SERVICE_RESET_INDEX: Final = "reset_index"
SERVICE_RECOMPUTE: Final = "recompute_from_history"
SERVICE_RECORD_SURFACE_READING: Final = "record_surface_reading"
ATTR_CONFIRM: Final = "confirm"
