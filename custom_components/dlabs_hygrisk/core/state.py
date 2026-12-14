"""Serializable per-space state (spec Math §M.13; canonical §H, §N; D-11).

One HA Store per site entry holds one section per space, keyed by subentry_id. Each
section is a ``CoreSpaceState`` serialized with ``json.dumps(sort_keys=True,
allow_nan=False)``. An unreadable or newer-schema section raises ``StoreUnreadable``: the
glue never overwrites the file and raises the ``store_unreadable_<entry_id>`` Repairs issue.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any

from . import const as c
from .aggregate import HourAccumulator
from .vtt import SeriesState

STATE_SCHEMA_VERSION = 1
MODEL_VERSION = "vtt-ashrae160e-1.0"  # bump when any equation or constant changes
SERIES_KEYS = ("L", "E", "C")

# Ring columns (canonical §H). Floats are rounded to RING_DECIMALS for Store size.
RING_COLUMNS = (
    "hour",
    "ti",
    "e",
    "to",
    "to24",
    "ts_probe",
    "ts_e",
    "method_e",
    "t_cold",
    "t_cold_excl_tg",
    "tg_used",
    "c_fav",
    "ts_c",
    "valid_bits",
    "flags_bitmask",
    "approx_bit",
)


class StoreUnreadable(ValueError):
    """Unreadable or newer-schema Store section; the core refuses to load it."""


def _round(v: Any) -> Any:
    if isinstance(v, float):
        return round(v, c.RING_DECIMALS.value)
    return v


@dataclass
class CoreSpaceState:
    """One space's section of the site Store (field names follow canonical §H)."""

    schema_version: int = STATE_SCHEMA_VERSION
    model_version: str = MODEL_VERSION
    param_hash: str = ""
    first_hour: int | None = None
    last_processed_hour: int | None = None
    last_stop_ts: float | None = None
    series: dict[str, dict[str, Any]] = field(default_factory=lambda: {k: asdict(SeriesState()) for k in SERIES_KEYS})
    accumulator: dict[str, Any] = field(default_factory=dict)
    ring: list[dict[str, Any]] = field(default_factory=list)
    calibration_samples: list[list[Any]] = field(default_factory=list)
    calibrated_f_record: dict[str, Any] = field(default_factory=dict)  # {f, date, n_hours, route}
    spot_readings: list[list[Any]] = field(default_factory=list)
    gap_log: dict[str, Any] = field(default_factory=dict)
    input_trackers: dict[str, dict[str, Any]] = field(default_factory=dict)
    flag_state: dict[str, Any] = field(default_factory=dict)
    extra_accumulators: dict[str, dict[str, Any]] = field(default_factory=dict)  # probe, duct probe
    outputs: dict[str, Any] = field(default_factory=dict)  # Store-seeded index-type outputs (§H)

    # --- series and accumulator helpers -------------------------------------------------
    def get_series(self, key: str) -> SeriesState:
        return SeriesState(**self.series[key])

    def put_series(self, key: str, s: SeriesState) -> None:
        if key not in SERIES_KEYS:
            raise ValueError(f"unknown series {key!r}")
        self.series[key] = asdict(s)

    def get_accumulator(self) -> HourAccumulator | None:
        return HourAccumulator.from_dict(self.accumulator) if self.accumulator else None

    def put_accumulator(self, acc: HourAccumulator) -> None:
        self.accumulator = acc.to_dict()

    def append_ring(self, row: dict[str, Any]) -> None:
        """Add one closed hour (unknown columns are refused); keep the last RING_HOURS rows."""
        unknown = set(row) - set(RING_COLUMNS)
        if unknown:
            raise ValueError(f"unknown ring columns {sorted(unknown)}")
        self.ring.append({k: _round(row.get(k)) for k in RING_COLUMNS})
        del self.ring[: max(0, len(self.ring) - c.RING_HOURS.value)]

    def reset_all_series(self, current_hour: int) -> None:
        """Reset (with confirmation upstream): every series to M = 0, τ = 0; HISTORY_SHORT set;
        PARAMS_CHANGED cleared (Math §M.13, canonical §I). There is no per-series reset."""
        self.series = {k: asdict(SeriesState()) for k in SERIES_KEYS}
        self.first_hour = current_hour
        self.flag_state.pop("params_changed", None)

    # --- persistence --------------------------------------------------------------------
    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, allow_nan=False)

    def to_dict(self) -> dict[str, Any]:
        return json.loads(self.to_json())

    @classmethod
    def from_json(cls, blob: str) -> CoreSpaceState:
        try:
            d = json.loads(blob)
        except (TypeError, ValueError) as exc:
            raise StoreUnreadable("unreadable") from exc
        return cls.from_dict(d)

    @classmethod
    def from_dict(cls, d: Any) -> CoreSpaceState:
        if not isinstance(d, dict) or d.get("schema_version") != STATE_SCHEMA_VERSION:
            # Older versions are migrated by the glue before this call; newer or unknown: refuse.
            raise StoreUnreadable("unknown or newer schema version")
        try:
            return cls(**d)
        except TypeError as exc:
            raise StoreUnreadable("unexpected fields") from exc


@dataclass
class SiteState:
    """The site section of the Store (canonical §H "Per site"; HA §7.15).

    - ``to_ring``: [hour, To or None] for the last RING_HOURS hours (To_24, the 30-day mean,
      the probe-frozen movement test).
    - ``tref_ring``: [hour, T_ref or None] for the last TO24_WINDOW_H hours (thermal regime).
    - ``daily``: [utc_day, valid_hours, mean or None] for the last TG_WINDOW_DAYS days,
      consecutive; ``day_acc`` is the open day [utc_day, valid_hours, sum of To].
    - ``near_grade_history``: the last NEAR_GRADE_PERSIST_DAYS daily test results.
    - ``accumulators`` and ``input_trackers``: the outdoor source (glue-managed, persisted).
    """

    schema_version: int = STATE_SCHEMA_VERSION
    last_processed_hour: int | None = None
    to_ring: list[list[Any]] = field(default_factory=list)
    tref_ring: list[list[Any]] = field(default_factory=list)
    daily: list[list[Any]] = field(default_factory=list)
    day_acc: list[Any] | None = None
    tg_learned: float | None = None
    tg_days: int = 0
    valid_days_in_window: int = 0
    near_grade_history: list[bool] = field(default_factory=list)
    near_grade_on: bool = False
    accumulators: dict[str, Any] = field(default_factory=dict)
    input_trackers: dict[str, dict[str, Any]] = field(default_factory=dict)
    saved_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["to_ring"] = [[h, _round(v)] for h, v in self.to_ring]
        d["tref_ring"] = [[h, _round(v)] for h, v in self.tref_ring]
        return d

    @classmethod
    def from_dict(cls, d: Any) -> SiteState:
        if not isinstance(d, dict) or d.get("schema_version") != STATE_SCHEMA_VERSION:
            raise StoreUnreadable("unknown or newer schema version")
        try:
            return cls(**d)
        except TypeError as exc:
            raise StoreUnreadable("unexpected fields") from exc


def history_short(hour_index: int, first_hour: int) -> bool:
    """HISTORY_SHORT (canonical §N): elapsed hours since first_hour < 720 (not valid hours)."""
    return hour_index - first_hour < c.HISTORY_SHORT_H.value


def param_hash(members: dict[str, Any]) -> str:
    """sha256 over the canonical member list (Math §M.13), truncated to PARAM_HASH_HEX_LEN.

    ``members`` holds the effective value of every member for this space in internal units
    (None where a field does not apply). ``model_version`` is always included.
    """
    payload = json.dumps({**members, "model_version": MODEL_VERSION}, sort_keys=True, allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()[: c.PARAM_HASH_HEX_LEN.value]
