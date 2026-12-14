"""Hourly aggregation of irregular Home Assistant reports (spec Math §M.8, §M.13; D-09, D-11).

- Hour k is [k·HOUR_S, (k+1)·HOUR_S) in UTC epoch seconds. The core never reads the clock:
  every function takes timestamps from the caller.
- Zero-order hold: a report holds its value from its timestamp until the earliest of the
  next report, its time plus the stale limit, and the next HA stop. A hold never crosses an
  HA stop, so downtime is never filled with carried-forward values [R7-30].
- Air means are time-weighted over sub-intervals where both T and RH are fresh and valid:
  mean T and mean vapor pressure e. RH is never averaged (V16).
- Plausible air outside the Magnus range keeps the hour valid with e = None (canonical §E).
- An hour is valid with at least HOUR_MIN_COVERAGE_S of joint fresh coverage.
- Backfill uses the recorder's rows through the same hold rule (canonical §H); hours the
  backfill cannot reproduce are reported as ambiguous, never compared (§M.13).
"""

from __future__ import annotations

import bisect
import itertools
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from . import const as c
from .psychro import e_w, in_magnus_range, is_finite_number, vapor_pressure

Segment = tuple[float, float, float]  # (start, end, value): a fresh valid piece


def hour_index(ts: float) -> int:
    """UTC hour index of an epoch timestamp (floor, never int() truncation)."""
    return math.floor(ts / c.HOUR_S.value)


def hour_start(index: int) -> float:
    return float(index * c.HOUR_S.value)


def _air_ok(t: float, rh: float) -> bool:
    lo_t, hi_t = c.AIR_PLAUSIBLE_C.value
    lo_rh, hi_rh = c.RH_PLAUSIBLE_PCT.value
    return lo_t <= t <= hi_t and lo_rh <= rh <= hi_rh


def _next_stop(stops: Sequence[float], t: float) -> float:
    j = bisect.bisect_right(stops, t)
    return stops[j] if j < len(stops) else math.inf


def hold_segments(
    samples: Iterable[tuple[float, Any]],
    start: float,
    end: float,
    stale_s: float,
    stops: Iterable[float] = (),
) -> list[Segment]:
    """Fresh valid pieces of (report_ts, value) samples inside [start, end).

    A value of None (unknown, unavailable, bad unit, implausible) holds as invalid.
    """
    out: list[Segment] = []
    samples = sorted(samples, key=lambda x: x[0])
    stops = sorted(stops)
    for i, (t, v) in enumerate(samples):
        nxt = samples[i + 1][0] if i + 1 < len(samples) else math.inf
        a = max(t, start)
        b = min(nxt, t + stale_s, end, _next_stop(stops, t))
        if is_finite_number(v) and b > a:
            out.append((a, b, v))
    return out


@dataclass(frozen=True)
class AirHour:
    """One closed hour of air inputs."""

    hour_start: float
    valid: bool
    coverage_s: float
    t_mean: float | None = None
    e_mean: float | None = None  # None when air T left the Magnus range (§E) or invalid
    out_of_magnus: bool = False

    @property
    def rh_equiv(self) -> float | None:
        """Equivalent hourly air RH = 100·ē / e_w(T̄) (never a mean of RH)."""
        if self.t_mean is None or self.e_mean is None:
            return None
        return 100 * self.e_mean / e_w(self.t_mean)


def aggregate_hour(
    t_samples: Iterable[tuple[float, Any]],
    rh_samples: Iterable[tuple[float, Any]],
    start: float,
    stale_s: float = c.STALE_SENSOR_S.value,
    stops: Iterable[float] = (),
) -> AirHour:
    """Batch form: time-weighted hourly means of air T and vapor pressure."""
    end = start + c.HOUR_S.value
    stops = list(stops)
    ts = hold_segments(t_samples, start, end, stale_s, stops)
    rs = hold_segments(rh_samples, start, end, stale_s, stops)
    cuts = sorted({start, end} | {p for seg in ts + rs for p in seg[:2]})

    def value_at(segs: list[Segment], x: float) -> float | None:
        for a, b, v in segs:
            if a <= x < b:
                return v
        return None

    cov = sw_t = sw_e = 0.0
    out_of_magnus = False
    for a, b in itertools.pairwise(cuts):
        # Held values are constant on [a, b): every endpoint of every piece is a cut.
        tv, rv = value_at(ts, a), value_at(rs, a)
        if tv is None or rv is None or not _air_ok(tv, rv):
            continue
        w = b - a
        cov += w
        sw_t += w * tv
        if in_magnus_range(tv):
            sw_e += w * vapor_pressure(tv, rv)
        else:
            out_of_magnus = True
    return _close(start, cov, sw_t, sw_e, out_of_magnus)


def _close(start: float, cov: float, sw_t: float, sw_e: float, out_of_magnus: bool) -> AirHour:
    if cov < c.HOUR_MIN_COVERAGE_S.value:
        return AirHour(start, False, cov)
    return AirHour(
        start,
        True,
        cov,
        t_mean=sw_t / cov,
        e_mean=None if out_of_magnus else sw_e / cov,
        out_of_magnus=out_of_magnus,
    )


@dataclass
class HourAccumulator:
    """O(1) open-hour accumulator for one space's air T and RH (Math §M.8). Persistable.

    Each input holds (last_reported_ts, value). Between events the held values are
    constant, so integrating [cursor, now) is exact. ``stop()`` cuts every hold at an HA
    stop. ``advance()`` returns closed hours in order; a processed hour is never re-run.
    ``until`` is an extra expiry for the pair: the joint frozen onset (D-10), set by the
    glue from the input trackers with ``set_until``. Nothing integrates at or after it.
    """

    hour_start: float
    stale_s: float = c.STALE_SENSOR_S.value
    cursor: float | None = None
    last: dict[str, list[Any] | None] = field(default_factory=lambda: {"T": None, "RH": None})
    cov: float = 0.0
    sw_t: float = 0.0
    sw_e: float = 0.0
    out_of_magnus: bool = False
    until: float | None = None

    def __post_init__(self) -> None:
        if self.cursor is None:
            self.cursor = self.hour_start

    def to_dict(self) -> dict[str, Any]:
        return {
            "hour_start": self.hour_start,
            "stale_s": self.stale_s,
            "cursor": self.cursor,
            "last": {k: (list(v) if v is not None else None) for k, v in self.last.items()},
            "cov": self.cov,
            "sw_t": self.sw_t,
            "sw_e": self.sw_e,
            "out_of_magnus": self.out_of_magnus,
            "until": self.until,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> HourAccumulator:
        return cls(**{**d, "last": {k: (list(v) if v is not None else None) for k, v in d["last"].items()}})

    def _integrate(self, until: float) -> None:
        if until <= self.cursor:
            return
        lt, lr = self.last["T"], self.last["RH"]
        if lt is not None and lr is not None and is_finite_number(lt[1]) and is_finite_number(lr[1]):
            end = min(until, lt[0] + self.stale_s, lr[0] + self.stale_s, _expiry(self.until))
            tv, rv = lt[1], lr[1]
            if end > self.cursor and _air_ok(tv, rv):
                w = end - self.cursor
                self.cov += w
                self.sw_t += w * tv
                if in_magnus_range(tv):
                    self.sw_e += w * vapor_pressure(tv, rv)
                else:
                    self.out_of_magnus = True
        self.cursor = until

    def advance(self, now: float) -> list[AirHour]:
        """Integrate up to now; return the hours that closed, in order."""
        closed: list[AirHour] = []
        while now >= self.hour_start + c.HOUR_S.value:
            end = self.hour_start + c.HOUR_S.value
            self._integrate(end)
            closed.append(_close(self.hour_start, self.cov, self.sw_t, self.sw_e, self.out_of_magnus))
            self.hour_start = end
            self.cov = self.sw_t = self.sw_e = 0.0
            self.out_of_magnus = False
        self._integrate(now)
        return closed

    def report(self, key: str, ts: float, value: Any) -> list[AirHour]:
        """A report (state change or same-value refresh) of input ``key`` ('T' or 'RH')."""
        if key not in self.last:
            raise ValueError(f"unknown input {key!r}")
        closed = self.advance(ts)
        self.last[key] = [ts, value]
        return closed

    def stop(self, ts: float) -> list[AirHour]:
        """HA stop: integrate to the stop time, then clear every held value."""
        closed = self.advance(ts)
        self.last = {"T": None, "RH": None}
        return closed

    def set_until(self, now: float, until: float | None) -> list[AirHour]:
        """Integrate to now under the old expiry, then set the new one (None = none)."""
        closed = self.advance(now)
        self.until = until
        return closed


def _expiry(until: float | None) -> float:
    return math.inf if until is None else until


@dataclass(frozen=True)
class ScalarHour:
    """One closed hour of a single input (probe, duct probe, outdoor T)."""

    hour_start: float
    valid: bool
    coverage_s: float
    mean: float | None = None


@dataclass
class ScalarAccumulator:
    """O(1) open-hour accumulator for one extra input (Math §M.8 "other means").

    Same hold rule as the air pair: a report holds until the next report, its time plus
    the stale limit, the next HA stop, and ``until`` (frozen onset), whichever is first.
    The hour is valid with at least HOUR_MIN_COVERAGE_S of fresh valid coverage.
    """

    hour_start: float
    stale_s: float = c.STALE_SENSOR_S.value
    cursor: float | None = None
    last: list[Any] | None = None
    until: float | None = None
    cov: float = 0.0
    sw: float = 0.0

    def __post_init__(self) -> None:
        if self.cursor is None:
            self.cursor = self.hour_start

    def to_dict(self) -> dict[str, Any]:
        return {
            "hour_start": self.hour_start,
            "stale_s": self.stale_s,
            "cursor": self.cursor,
            "last": list(self.last) if self.last is not None else None,
            "until": self.until,
            "cov": self.cov,
            "sw": self.sw,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ScalarAccumulator:
        return cls(**{**d, "last": list(d["last"]) if d.get("last") is not None else None})

    def _integrate(self, until: float) -> None:
        if until <= self.cursor:
            return
        if self.last is not None and is_finite_number(self.last[1]):
            end = min(until, self.last[0] + self.stale_s, _expiry(self.until))
            if end > self.cursor:
                w = end - self.cursor
                self.cov += w
                self.sw += w * self.last[1]
        self.cursor = until

    def advance(self, now: float) -> list[ScalarHour]:
        closed: list[ScalarHour] = []
        while now >= self.hour_start + c.HOUR_S.value:
            end = self.hour_start + c.HOUR_S.value
            self._integrate(end)
            ok = self.cov >= c.HOUR_MIN_COVERAGE_S.value
            closed.append(ScalarHour(self.hour_start, ok, self.cov, self.sw / self.cov if ok else None))
            self.hour_start = end
            self.cov = self.sw = 0.0
        self._integrate(now)
        return closed

    def report(self, ts: float, value: Any) -> list[ScalarHour]:
        closed = self.advance(ts)
        self.last = [ts, value]
        return closed

    def stop(self, ts: float) -> list[ScalarHour]:
        closed = self.advance(ts)
        self.last = None
        return closed

    def set_until(self, now: float, until: float | None) -> list[ScalarHour]:
        closed = self.advance(now)
        self.until = until
        return closed


# --- Recorder backfill (canonical §H; Math §M.13) -------------------------------------------

RecorderRow = tuple[float, float | None, Any]  # (last_updated, last_reported_ts or None, value)


def backfill_segments(
    rows: Iterable[RecorderRow],
    start: float,
    end: float,
    stale_s: float,
    stops: Iterable[float] = (),
) -> list[Segment]:
    """Fresh pieces from recorder rows. The report time is last_reported_ts, or last_updated
    when that column is NULL. A value is fresh from last_updated until the earliest of the
    next row, report time + stale limit, and the next HA stop. No backfill-only hold."""
    out: list[Segment] = []
    rows = sorted(rows, key=lambda r: r[0])
    stops = sorted(stops)
    for i, (lu, lr, v) in enumerate(rows):
        rep = lr if lr is not None else lu
        nxt = rows[i + 1][0] if i + 1 < len(rows) else math.inf
        a = max(lu, start)
        b = min(nxt, rep + stale_s, end, _next_stop(stops, lu))
        if is_finite_number(v) and b > a:
            out.append((a, b, v))
    return out


def backfill_ambiguous_spans(rows: Iterable[RecorderRow], stale_s: float) -> list[tuple[float, float]]:
    """Spans where backfill cannot reproduce live freshness: inside a row whose
    last_reported_ts − last_updated exceeds the stale limit (ambiguous category 3)."""
    return [(lu + stale_s, lr) for lu, lr, _ in rows if lr is not None and lr - lu > stale_s]


def hour_is_ambiguous(spans: Iterable[tuple[float, float]], start: float, end: float) -> bool:
    return any(min(b, end) > max(a, start) for a, b in spans)


def joint_coverage(t_segs: list[Segment], rh_segs: list[Segment]) -> float:
    """Seconds where both air T and air RH pieces are fresh."""
    return sum(max(0.0, min(b, d) - max(a, cc)) for a, b, _ in t_segs for cc, d, _ in rh_segs)
