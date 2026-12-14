"""Input validity per role: plausibility (canonical §E), stale and frozen (D-10, canonical §F).

A plausibility range rejects sensor faults only. It is not the Magnus range, which
applies only to values passed to e_w() (core/psychro.py). A value outside its role's
range, a non-number, NaN or ±inf becomes None (INPUT_INVALID), never 0.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any

from . import const as c
from .const import AIR_PLAUSIBLE_C, OUTDOOR_PLAUSIBLE_C, PROBE_PLAUSIBLE_C, RH_PLAUSIBLE_PCT
from .psychro import is_finite_number


class Role(StrEnum):
    """Input roles with a plausibility range (canonical §E)."""

    AIR_T = "air_t"  # also air sensor rating entries
    OUTDOOR_T = "outdoor_t"  # also the T_g entry
    PROBE_T = "probe_t"  # also the duct probe and record_surface_reading
    RH = "rh"  # every relative humidity input


_RANGES = {
    Role.AIR_T: AIR_PLAUSIBLE_C,
    Role.OUTDOOR_T: OUTDOOR_PLAUSIBLE_C,
    Role.PROBE_T: PROBE_PLAUSIBLE_C,
    Role.RH: RH_PLAUSIBLE_PCT,
}


def plausible(value: object, role: Role) -> float | None:
    """Return the value when it is a finite number inside the role's range, else None."""
    if not is_finite_number(value):
        return None
    lo, hi = _RANGES[role].value
    if not lo <= value <= hi:
        return None
    return float(value)


# --- Stale and frozen rules (D-10; canonical §F) ------------------------------------------
# Times are UTC epoch seconds passed in by the caller; the core never reads the clock.
# Freshness applies to measurement reads only, never to configuration (T_g, presets, f).


def is_stale(now: float, last_report_seen: float | None, limit_s: float) -> bool:
    """INPUT_STALE when now − last_report_seen > the role's stale limit (strict ">")."""
    if last_report_seen is None:
        return True
    return now - last_report_seen > limit_s


def air_pair_frozen(
    now: float,
    t_last_change: float | None,
    rh_last_change: float | None,
    limit_s: float = c.FROZEN_LIMIT_S.value,
) -> bool:
    """Air T/RH pair: frozen only when BOTH are unchanged for longer than the limit (D-10)."""
    if t_last_change is None or rh_last_change is None:
        return False
    return now - t_last_change > limit_s and now - rh_last_change > limit_s


def weather_frozen(now: float, temp_last_change: float | None, limit_s: float = c.FROZEN_LIMIT_S.value) -> bool:
    """A weather source is frozen when its converted temperature is unchanged > limit."""
    return temp_last_change is not None and now - temp_last_change > limit_s


def probe_frozen(
    now: float,
    probe_last_change: float | None,
    air_t_range_k: float | None,
    to_range_k: float | None,
    limit_s: float = c.FROZEN_LIMIT_S.value,
    movement_k: float = c.PROBE_FROZEN_MOVEMENT_K.value,
) -> bool:
    """Canonical §F: a probe is frozen when its last value change is older than the limit AND,
    over that window, the hourly mean space air T or the hourly To moved by more than
    ``movement_k`` (max − min). If neither range is known, it is not frozen. A steady space
    with a steady probe is therefore not frozen."""
    if probe_last_change is None or now - probe_last_change <= limit_s:
        return False
    return any(is_finite_number(r) and r > movement_k for r in (air_t_range_k, to_range_k))


def air_frozen_from(t_last_change: float | None, rh_last_change: float | None, limit_s: float) -> float | None:
    """The time the air pair becomes frozen (both unchanged > limit), or None if unknown."""
    if t_last_change is None or rh_last_change is None:
        return None
    return max(t_last_change, rh_last_change) + limit_s


def single_frozen_from(last_change: float | None, limit_s: float) -> float | None:
    """The time a single input (weather temperature, or a probe whose surroundings moved,
    canonical §F) becomes frozen, or None if unknown."""
    return None if last_change is None else last_change + limit_s


# --- Input tracker (spec HA §7.13; persisted in the Store) --------------------------------


class Status(StrEnum):
    """Freshness status of one input role at a given time."""

    OK = "ok"
    INVALID = "invalid"
    STALE = "stale"
    FROZEN = "frozen"


@dataclass
class InputTracker:
    """Freshness evidence the integration keeps itself (HA §7.13), so a restart never makes
    a dead sensor look fresh. Times are UTC epoch seconds passed in by the glue."""

    last_value: float | None = None
    last_value_change: float | None = None
    last_report_seen: float | None = None

    def on_report(self, ts: float, value: float | None) -> bool:
        """Rule 1, a state_changed event after HA started. Returns True if the value changed.

        Any event is a report; only a different converted value is a value change. An
        invalid value (None) is a report but never changes ``last_value``.
        """
        if self.last_report_seen is None or ts > self.last_report_seen:
            self.last_report_seen = ts
        return self._accept(ts, value)

    def on_unchanged_report(self, last_reported: float, started_at: float) -> bool:
        """Rule 2, at each heartbeat: advance last_report_seen from State.last_reported when
        that is at or after HA started and newer than what was seen. Returns True if it moved."""
        if last_reported >= started_at and (self.last_report_seen is None or last_reported > self.last_report_seen):
            self.last_report_seen = last_reported
            return True
        return False

    def on_startup_read(self, ts: float, value: float | None) -> bool:
        """Rule 3, before HA started: compare the value only; State timestamps are ignored and
        the stored times are kept. An equal value never resets last_value_change."""
        return self._accept(ts, value)

    def seed(self, value: float | None, last_change: float | None) -> None:
        """Rule 4, first setup (no Store): last_value_change from the recorder or the State."""
        if value is not None:
            self.last_value = value
            self.last_value_change = last_change

    def _accept(self, ts: float, value: float | None) -> bool:
        if value is None or value == self.last_value:
            return False
        self.last_value = value
        self.last_value_change = ts
        return True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> InputTracker:
        return cls(**d) if d else cls()


def status(now: float, tracker: InputTracker, value_valid: bool, stale_s: float, frozen_from: float | None) -> Status:
    """Status of one role now: invalid (current state unusable) > stale > frozen > ok."""
    if not value_valid:
        return Status.INVALID
    if is_stale(now, tracker.last_report_seen, stale_s):
        return Status.STALE
    if frozen_from is not None and now > frozen_from:
        return Status.FROZEN
    return Status.OK
