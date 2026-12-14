"""Validity flags: codes, kind, confidence and result-limited membership, raise rules.

The single catalogue is Surface §5.11 (canonical §A as ratified by ledger C-47). Texts live
in ``strings.json``, never here. Code = UPPER_SNAKE; translation key = lower_snake.

- Kind: D = data quality, M = model limit, I = information.
- Confidence drop: CR-1 (SO-8 approved; see ``verdict.confidence``).
- RL = drives ``result_limited`` (canonical §D; SO-1 approved). EQUIPMENT_HEAT is RL only when
  driven by a linked equipment entity (running or unavailable), not by the checkbox alone.
- MATERIAL_CLASS_SUBSTITUTED is reserved and not shipped in v1: it has no code here.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

from . import const as c
from .surface import SpaceConfig
from .verdict import near_boundary


class Kind(StrEnum):
    DATA = "D"
    MODEL = "M"
    INFO = "I"


@dataclass(frozen=True)
class FlagDef:
    code: str
    kind: Kind
    rl: bool

    @property
    def key(self) -> str:
        """Translation key and attribute value (lower_snake)."""
        return self.code.lower()


_D, _M, _I = Kind.DATA, Kind.MODEL, Kind.INFO

CATALOGUE: tuple[FlagDef, ...] = (
    FlagDef("SURFACE_ESTIMATED", _M, False),
    FlagDef("AIR_ONLY", _M, False),
    FlagDef("OUTDOOR_NOT_COLDER", _M, False),
    FlagDef("NO_OUTDOOR_SOURCE", _M, True),
    FlagDef("GROUND_COUPLED_NO_PROBE", _M, False),
    FlagDef("GROUND_REF_MISSING", _M, True),
    FlagDef("NEAR_GRADE_COLDER", _M, False),
    FlagDef("HIDDEN_INTERFACE", _M, False),
    FlagDef("HIDDEN_INTERFACE_COOLED_WALL", _M, False),
    FlagDef("VENT_ADDING_MOISTURE", _M, False),
    FlagDef("NIGHT_SKY", _M, False),
    FlagDef("RIM_ESTIMATE", _M, False),
    FlagDef("EQUIPMENT_HEAT", _M, True),  # RL only when entity-driven (see result_limited)
    FlagDef("INPUT_STALE", _D, True),
    FlagDef("INPUT_FROZEN", _D, True),
    FlagDef("INPUT_INVALID", _D, True),
    FlagDef("SENSOR_RANGE", _D, False),
    FlagDef("HISTORY_SHORT", _D, False),
    FlagDef("DATA_GAPS", _D, True),
    FlagDef("HISTORY_BROKEN", _D, True),
    FlagDef("BELOW_FREEZING", _I, False),
    FlagDef("OUT_OF_RANGE_AIR", _I, False),
    FlagDef("OUT_OF_RANGE_HOT", _I, False),
    FlagDef("MATERIAL_ASSUMED", _I, False),
    FlagDef("LIQUID_WATER", _I, False),
    FlagDef("NO_SPACE_DATA", _I, False),
    FlagDef("PARAMS_CHANGED", _I, False),
    FlagDef("NEAR_BOUNDARY", _I, False),  # never RL, never confidence
    FlagDef("HISTORY_APPROXIMATE", _I, False),
    FlagDef("WARMUP_SKIPPED", _I, False),
    FlagDef("OUTDOOR_WEATHER_SERVICE", _I, False),
)
BY_CODE = {f.code: f for f in CATALOGUE}
INPUT_PROBLEM_CODES = ("INPUT_STALE", "INPUT_FROZEN", "INPUT_INVALID")


@dataclass(frozen=True)
class HourFacts:
    """Everything the raise rules need for one space and one closed hour."""

    cfg: SpaceConfig
    crawl_type: str | None = None  # sealed / vented / hybrid / unknown
    wall_covering: str | None = None  # bare / covered / not_sure (below-grade walls)
    probe_fresh: bool = False  # fresh, unfrozen, plausible probe this hour
    e_method: str | None = None
    e_ts: float | None = None  # E's Ts this hour (L's when E = L)
    ti: float | None = None
    to: float | None = None  # valid hourly To this hour, else None
    outdoor_is_weather: bool = False
    outdoor_used: bool = False  # this hour's E (calibrated/design) or C used outdoor T
    tg_available: bool = False
    near_grade_colder_on: bool = False  # persisted state (surface.persisted_flag)
    outdoor_rh_available: bool = False
    outdoor_td: float | None = None
    c_t_cold: float | None = None
    c_computed: bool = False  # full or partial bound this hour
    near_equipment: bool = False
    equipment_entity_running: bool | None = None  # True running, None unavailable, False off
    equipment_entity_linked: bool = False
    stale_roles: frozenset[str] = field(default_factory=frozenset)
    frozen_roles: frozenset[str] = field(default_factory=frozenset)
    invalid_roles: frozenset[str] = field(default_factory=frozenset)
    rh_air: float | None = None
    air_t: float | None = None
    air_rating: tuple[float, float] | None = None  # user-entered sensor rating, if any
    history_short: bool = False
    data_gaps: bool = False
    history_broken: bool = False
    out_of_range_air: bool = False
    out_of_range_hot: bool = False
    params_changed: bool = False
    approx_in_ring: bool = False
    warmup_skipped: bool = False
    index_m: float | None = None  # the mold_index value shown this hour
    shifted_bands: bool = False


def equipment_entity_driven(f: HourFacts) -> bool:
    """EQUIPMENT_HEAT counts toward result_limited only when a linked entity is running or unavailable."""
    return f.equipment_entity_linked and f.equipment_entity_running is not False


def active_flags(f: HourFacts) -> set[str]:
    """Codes raised this hour (raise conditions of Surface §5.11 / canonical §A, C-47)."""
    cfg = f.cfg
    out: set[str] = {"MATERIAL_ASSUMED"}
    no_probe = not f.probe_fresh
    to_ge_ti = f.to is not None and f.ti is not None and f.to >= f.ti

    if f.e_method in ("calibrated", "design"):
        out.add("SURFACE_ESTIMATED")
    if cfg.is_interior_room and no_probe:
        out.add("AIR_ONLY")
    if cfg.is_exterior_surface_room and no_probe and to_ge_ti:
        out.add("OUTDOOR_NOT_COLDER")
    if cfg.needs_outdoor and f.to is None:
        out.add("NO_OUTDOOR_SOURCE")
    if cfg.is_ground_coupled:
        if no_probe:
            out.add("GROUND_COUPLED_NO_PROBE")
        if not f.tg_available:
            out.add("GROUND_REF_MISSING")
        elif f.near_grade_colder_on:
            out.add("NEAR_GRADE_COLDER")
    below_grade_room = cfg.is_room_like and cfg.ground_contact in ("below_grade", "not_sure")
    if (cfg.space_type == "below_grade" or below_grade_room) and f.wall_covering != "bare":
        out.add("HIDDEN_INTERFACE")
    if cfg.space_type == "crawl_space" and f.crawl_type in ("sealed", "hybrid", "unknown"):
        out.add("HIDDEN_INTERFACE")
    if cfg.is_room_like and cfg.exterior_surface != "no" and to_ge_ti:
        out.add("HIDDEN_INTERFACE_COOLED_WALL")
    if (
        cfg.space_type == "crawl_space"
        and f.crawl_type in ("vented", "hybrid", "unknown")
        and f.outdoor_rh_available
        and f.outdoor_td is not None
        and ((f.ti is not None and f.outdoor_td > f.ti) or (f.c_t_cold is not None and f.outdoor_td > f.c_t_cold))
    ):
        out.add("VENT_ADDING_MOISTURE")
    if cfg.space_type == "attic" and no_probe:
        out.add("NIGHT_SKY")
    if cfg.space_type == "crawl_space" and no_probe and f.c_computed:
        out.add("RIM_ESTIMATE")
    if f.near_equipment or (f.equipment_entity_linked and f.equipment_entity_running is not False):
        out.add("EQUIPMENT_HEAT")
    if f.stale_roles:
        out.add("INPUT_STALE")
    if f.frozen_roles:
        out.add("INPUT_FROZEN")
    if f.invalid_roles:
        out.add("INPUT_INVALID")
    if sensor_range_reason(f) is not None:
        out.add("SENSOR_RANGE")
    if f.history_short:
        out.add("HISTORY_SHORT")
    if f.data_gaps:
        out.add("DATA_GAPS")
    if f.history_broken:
        out.add("HISTORY_BROKEN")
    if f.e_ts is not None and f.e_ts <= c.GROWTH_MIN_TS_C.value:
        out.add("BELOW_FREEZING")
    if f.out_of_range_air:
        out.add("OUT_OF_RANGE_AIR")
    if f.out_of_range_hot:
        out.add("OUT_OF_RANGE_HOT")
    if cfg.space_type in ("bathroom", "garage"):
        out.add("LIQUID_WATER")
    if cfg.space_type == "garage":
        out.add("NO_SPACE_DATA")
    if f.params_changed:
        out.add("PARAMS_CHANGED")
    if near_boundary(f.index_m, f.shifted_bands):
        out.add("NEAR_BOUNDARY")
    if f.approx_in_ring:
        out.add("HISTORY_APPROXIMATE")
    if f.warmup_skipped:
        out.add("WARMUP_SKIPPED")
    if f.outdoor_is_weather and f.outdoor_used:
        out.add("OUTDOOR_WEATHER_SERVICE")
    return out


def sensor_range_reason(f: HourFacts) -> str | None:
    """``sensor_range_reason``: humidity above 80 % (80.0 → off) or air T outside the rating."""
    if f.rh_air is not None and f.rh_air > c.SENSOR_RANGE_RH_PCT.value:
        return "humidity_above_80"
    if f.air_rating is not None and f.air_t is not None and not f.air_rating[0] <= f.air_t <= f.air_rating[1]:
        return "temperature_outside_rating"
    return None


@dataclass(frozen=True)
class ResultLimited:
    on: bool
    flags: tuple[str, ...]  # every active key
    limiting_flags: tuple[str, ...]  # active RL keys


def result_limited(active: Iterable[str], equipment_entity: bool) -> ResultLimited:
    """Canonical §D: on when any active code is in RL; never counts NEAR_BOUNDARY."""
    codes = sorted(set(active))
    limiting = [code for code in codes if BY_CODE[code].rl and (code != "EQUIPMENT_HEAT" or equipment_entity)]
    return ResultLimited(
        bool(limiting),
        tuple(code.lower() for code in codes),
        tuple(code.lower() for code in limiting),
    )


@dataclass(frozen=True)
class DataProblem:
    on: bool
    inputs: tuple[str, ...]  # role keys
    codes: tuple[str, ...]  # input_stale / input_frozen / input_invalid


def data_problem(f: HourFacts, missing_entity_roles: Iterable[str] = ()) -> DataProblem:
    """On when any configured input role is stale, frozen or invalid, or a linked entity is
    missing (its state is unusable, so it counts as INPUT_INVALID). Never on for OUT_OF_RANGE
    or SENSOR_RANGE. The entity stays available so users can alert on it."""
    invalid = f.invalid_roles | frozenset(missing_entity_roles)
    roles = f.stale_roles | f.frozen_roles | invalid
    codes = tuple(
        code.lower()
        for code, roles_ in (
            ("INPUT_STALE", f.stale_roles),
            ("INPUT_FROZEN", f.frozen_roles),
            ("INPUT_INVALID", invalid),
        )
        if roles_
    )
    return DataProblem(bool(roles), tuple(sorted(roles)), codes)
