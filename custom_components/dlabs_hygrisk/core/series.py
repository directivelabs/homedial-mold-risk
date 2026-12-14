"""The three index series per space (spec Math §M.7, D-03; canonical §B, §E).

- L (room air) and E (best estimate) step from one surface temperature and the hourly
  air vapor pressure with ``vtt.step_from_e``.
- C (cautious envelope) takes, each hour, the largest one-hour growth over candidate
  surface temperatures in [T_cold, T_warm]: a uniform grid of ``C_GRID_POINTS`` points plus
  the air dew point clipped into the band. If no candidate is favorable, C declines on its
  own timer. C is a cautious envelope, not a proven upper bound: M_L can exceed M_C (V46).
- A favorable C hour with ΔM = 0 still resets τ_C (O-28, ASHRAE single-surface semantics).
- ``advance_hour`` is the core API (Math §M.7): one call per closed UTC hour, in order.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, replace
from statistics import fmean

from . import advice as _advice
from . import const as c
from . import diagnostics as _diag
from . import flags as _flags
from . import solver as _solver
from . import surface as _surface
from . import verdict as _verdict
from .psychro import dew_point, dew_point_raw, e_w, in_magnus_range, is_finite_number, surface_rh
from .state import SERIES_KEYS, CoreSpaceState, SiteState, history_short
from .vtt import (
    SensitivityClass,
    SeriesState,
    StepOutcome,
    decline_step,
    growth_increment,
    is_favorable,
    step_from_e,
)

E_METHODS = ("measured", "calibrated", "design", "room_air")


@dataclass(frozen=True)
class EnvelopeResult:
    outcome: StepOutcome
    ts: float | None = None  # chosen candidate on growth hours
    rhs: float | None = None
    dm: float | None = None
    favorable: bool = False  # any candidate favorable (the ring's c_fav bit)


def envelope_candidates(t_lo: float, t_hi: float, e_hpa: float, n: int) -> list[float]:
    """n uniform points on [t_lo, t_hi] plus the air dew point clipped into the band."""
    cands = [t_lo + (t_hi - t_lo) * i / (n - 1) for i in range(n)]
    td = dew_point_raw(e_hpa)
    if td is not None:
        cands.append(min(max(td, t_lo), t_hi))
    return cands


def envelope_step(
    s: SeriesState,
    t_cold: float,
    t_warm: float,
    e_hpa: float | None,
    cls: SensitivityClass,
    k3: float,
    n: int = c.C_GRID_POINTS.value,
) -> EnvelopeResult:
    """Advance series C by one closed hour (Math §M.7 C envelope step, canonical §E)."""
    lo, hi = min(t_cold, t_warm), max(t_cold, t_warm)
    if lo > c.HOLD_ABOVE_TS_C.value:
        s.held_hours += 1
        return EnvelopeResult(StepOutcome.HELD_HOT)
    if hi <= c.GROWTH_MIN_TS_C.value:
        return EnvelopeResult(decline_step(s, k3))
    if e_hpa is None:
        s.held_hours += 1
        return EnvelopeResult(StepOutcome.HELD_AIR_OUT_OF_RANGE)
    best: tuple[float, float, float] | None = None
    for tc in envelope_candidates(lo, hi, e_hpa, n):
        if not c.GROWTH_MIN_TS_C.value < tc <= c.HOLD_ABOVE_TS_C.value:
            continue
        rhs, _ = surface_rh(e_hpa, tc)
        if is_favorable(tc, rhs, cls):
            dm = growth_increment(s.m, tc, rhs, cls)
            if best is None or dm > best[0]:
                best = (dm, tc, rhs)
    if best is not None:
        s.valid_hours += 1
        s.growth_hours += 1
        s.m = min(s.m + best[0], c.M_SCALE_MAX.value)
        s.tau = 0
        return EnvelopeResult(StepOutcome.GROWTH, ts=best[1], rhs=best[2], dm=best[0], favorable=True)
    return EnvelopeResult(decline_step(s, k3))


def step_estimate(
    s: SeriesState,
    ts_c: float | None,
    e_hpa: float | None,
    method: str | None,
    cls: SensitivityClass,
    k3: float,
    air_valid: bool = True,
) -> StepOutcome:
    """Step series E with this hour's method; counts hours by method (canonical §H).

    No valid method this hour (method None or Ts None) pauses E: M and τ unchanged.
    """
    if method is None or ts_c is None:
        s.paused_hours += 1
        return StepOutcome.PAUSED_GAP
    if method not in E_METHODS:
        raise ValueError(f"unknown E method {method!r}")
    outcome = step_from_e(s, ts_c, e_hpa, cls, k3, air_valid)
    if outcome is not StepOutcome.PAUSED_GAP:
        s.hours_by_method[method] = s.hours_by_method.get(method, 0) + 1
    return outcome


# =============================================================================================
# Hour engine: advance_hour(space_state, hour_inputs, params) -> HourResult (Math §M.7 core API)
# =============================================================================================
# The glue builds HourInputs from one closed UTC hour (aggregate.py, freshness.py) and calls
# advance_hour once per hour, in strict hour order. Everything below is pure: no clock, no HA.

ROLES = ("air_t", "air_rh", "probe", "outdoor_t", "outdoor_rh")


@dataclass(frozen=True)
class SpaceParams:
    """Configuration of one space, as effective values in internal units."""

    cfg: _surface.SpaceConfig
    cls: SensitivityClass
    k3: float = c.K3_DEFAULT.value
    design_f: float | None = None  # spot preset f (exterior-surface rooms only)
    joist_offset_k: float = c.JOIST_OFFSET_K.value
    shifted_bands: bool = False
    crawl_type: str | None = None
    wall_covering: str | None = None
    near_equipment: bool = False
    equipment_entity_linked: bool = False
    air_rating: tuple[float, float] | None = None
    probe_configured: bool = False
    outdoor_configured: bool = False
    outdoor_is_weather: bool = False
    outdoor_rh_configured: bool = False
    calibration_night_only: bool = True
    tol_t_k: float = c.TOLERANCE_T_K.value  # attributes only, never M (SO-8 (b))
    tol_rh_pct: float = c.TOLERANCE_RH_PCT.value


@dataclass(frozen=True)
class HourInputs:
    """One closed UTC hour, after freshness, plausibility and unit conversion (glue)."""

    hour: int  # UTC hour index
    air_valid: bool
    ti: float | None = None  # hourly mean air T (°C)
    e: float | None = None  # hourly mean vapor pressure (hPa); None when air left Magnus range
    probe_ts: float | None = None  # fresh, unfrozen, plausible hourly mean probe T, else None
    to: float | None = None  # valid hourly mean outdoor T, else None
    to24: float | None = None  # trailing 24-h mean To (≥ 18 valid hours), else None
    tg: float | None = None  # entered or learned ground reference
    ti_above: float | None = None  # linked room-above air T this hour (crawl only)
    outdoor_td: float | None = None  # outdoor dew point (needs outdoor RH), else None
    sun_below_horizon: bool | None = None  # for calibration sampling; None if no sun entity
    stale_roles: frozenset[str] = field(default_factory=frozenset)
    frozen_roles: frozenset[str] = field(default_factory=frozenset)
    invalid_roles: frozenset[str] = field(default_factory=frozenset)
    missing_entity_roles: frozenset[str] = field(default_factory=frozenset)
    equipment_entity_running: bool | None = False
    near_grade_colder_on: bool = False  # site-level persisted state (surface.persisted_flag)
    warmup_skipped: bool = False
    approximate: bool = False  # long-term-statistics warm-up hour


@dataclass(frozen=True)
class HourResult:
    hour: int
    outcomes: dict[str, StepOutcome | None]
    m_l: float | None  # this hour's L for the verdict (None when air invalid)
    m_e: float | None  # this hour's E, or None (glue contract)
    m_c: float | None  # this hour's C if full and not collapsed, else None
    c_status: str
    index: float | None  # mold_index state
    index_series: str | None  # estimate / room_air
    index_room_air: float | None
    index_cautious: float | None  # shown for full, partial and collapsed hours
    verdict: _verdict.Verdict
    confidence: str
    flags: frozenset[str]
    result_limited: _flags.ResultLimited
    data_problem: _flags.DataProblem
    advice: tuple[str, ...]
    surface_ts: float | None
    surface_method: str | None  # measured / calibrated / design / room_air / bounded
    surface_rhs: float | None
    dew_point: float | None
    dew_point_margin_k: float | None
    condensation: _surface.Condensation | None  # None = entity unavailable this hour
    condensation_possible: _surface.Condensation | None
    risk_elevated: bool | None
    risk_possible: bool | None
    critical_ts: _solver.SolverResult | None
    cold_bound: _surface.ColdBound | None
    partial: bool
    collapsed: bool
    facts: _flags.HourFacts
    advice_facts: _advice.AdviceFacts
    equipment_driven: bool
    rh_air: float | None  # hourly equivalent air RH, 100·ē / e_w(T̄)
    outdoor_td: float | None
    dew_point_band: _solver.ToleranceBand | None
    surface_rh_band: _solver.ToleranceBand | None
    critical_band: _solver.ToleranceBand | None
    vent_adding_moisture: bool | None  # crawl diagnostic; None when outdoor Td unknown
    outdoor_air_drier: bool | None


def _pause_all(st: CoreSpaceState, hour: int) -> None:
    for key in ("L", "E", "C"):
        s = st.get_series(key)
        s.paused_hours += 1
        st.put_series(key, s)
    st.append_ring({"hour": hour, "valid_bits": 0})
    st.last_processed_hour = hour


def _calibration(st: CoreSpaceState, inp: HourInputs, p: SpaceParams) -> float | None:
    """Sample probe hours in exterior-surface rooms and update the persisted calibrated f."""
    rec = st.calibrated_f_record
    if p.cfg.is_exterior_surface_room and inp.probe_ts is not None and inp.to is not None and inp.ti is not None:
        day = inp.hour // c.HOURS_PER_DAY.value  # UTC day index; no calendar
        st.calibration_samples.append([day, inp.ti, inp.to, inp.probe_ts, inp.sun_below_horizon])
        oldest = day - c.CALIB_BUFFER_DAYS.value
        st.calibration_samples = [s_ for s_ in st.calibration_samples if s_[0] > oldest][-c.CALIB_SAMPLES_MAX.value :]
        res = _surface.calibration_update(
            rec.get("f"), [tuple(s_) for s_ in st.calibration_samples], night_only=p.calibration_night_only
        )
        if res.status == "rejected_implausible":
            st.flag_state["calibration_implausible"] = True  # Repairs warning; f not used
        if res.status == "updated":
            st.flag_state.pop("calibration_implausible", None)
            st.calibrated_f_record = {
                "f": res.f,
                "date": res.from_day,
                "n_hours": res.n_hours,
                "n_days": res.qualifying_days,
                "route": "probe",
            }
    return st.calibrated_f_record.get("f")


def advance_hour(st: CoreSpaceState, inp: HourInputs, p: SpaceParams, calibrate: bool = True) -> HourResult | None:
    """Advance every series of one space by one closed UTC hour.

    Returns None for an hour already processed (never re-run; clock going backwards).
    Hours skipped forward are paused first (no fresh coverage), then this hour is processed.
    ``calibrate`` is False only in ``recompute``, which replays with the current f.
    """
    last = st.last_processed_hour
    if last is not None and inp.hour <= last:
        return None
    if last is not None:
        for skipped in range(last + 1, inp.hour):
            _pause_all(st, skipped)
    if st.first_hour is None:
        st.first_hour = inp.hour

    air_ok = inp.air_valid and is_finite_number(inp.ti)
    ti = inp.ti if air_ok else None
    e = inp.e if air_ok else None
    s_l, s_e, s_c = st.get_series("L"), st.get_series("E"), st.get_series("C")
    cls, k3, cfg = p.cls, p.k3, p.cfg

    # L: room air.
    o_l = step_from_e(s_l, ti, e, cls, k3, air_valid=air_ok)

    # E: best estimate this hour (probe > calibrated f > design preset > room air).
    cal_f = _calibration(st, inp, p) if air_ok and calibrate else st.calibrated_f_record.get("f")
    est = (
        _surface.select_estimate(cfg, ti, inp.probe_ts, inp.to, cal_f, p.design_f)
        if air_ok
        else _surface.Estimate(None, None)
    )
    o_e = step_estimate(s_e, est.ts, e, est.method, cls, k3, air_valid=air_ok)
    e_method = est.method if o_e is not StepOutcome.PAUSED_GAP else None

    # C: cautious envelope.
    kind = cfg.cold_bound_kind
    cb: _surface.ColdBound | None = None
    env: EnvelopeResult | None = None
    if kind is None:
        c_status = "unavailable"
        o_c = None
    elif not air_ok:
        c_status = "paused"
        s_c.paused_hours += 1
        o_c = StepOutcome.PAUSED_GAP
    else:
        cb = _surface.cold_bound(kind, ti, inp.tg, inp.to, inp.to24, inp.ti_above, joist_offset_k=p.joist_offset_k)
        if cb.t_cold is None:
            c_status = "unavailable"
            s_c.paused_hours += 1
            o_c = StepOutcome.PAUSED_GAP
        else:
            env = envelope_step(s_c, cb.t_cold, ti, e, cls, k3)
            o_c = env.outcome
            c_status = "collapsed" if cb.collapsed else ("partial" if cb.partial else "full")
    if inp.approximate and air_ok:  # long-term-statistics warm-up hour (canonical §H)
        for s_, o_ in ((s_l, o_l), (s_e, o_e), (s_c, o_c)):
            if o_ is not None and o_ is not StepOutcome.PAUSED_GAP:
                s_.approximate_hours += 1
    st.put_series("L", s_l)
    st.put_series("E", s_e)
    st.put_series("C", s_c)

    # Verdict (canonical §B glue contract).
    m_l = s_l.m if air_ok else None
    m_e, m_c = _verdict.glue_verdict_inputs(s_e.m, e_method, s_c.m, c_status)
    kind_v = _verdict.space_kind(cfg)
    probe_valid = inp.probe_ts is not None and air_ok
    v = _verdict.verdict(m_l, m_e, m_c, probe_valid, e_method, kind_v, p.shifted_bands, cfg.is_interior_room)
    index = (m_e if m_e is not None else m_l) if air_ok else None
    index_series = None if index is None else ("estimate" if m_e is not None else "room_air")
    c_computed = cb is not None and cb.t_cold is not None
    index_cautious = s_c.m if c_computed else None

    # Surface entities and condensation (canonical §L).
    probe_only_space = not (cfg.is_interior_room or cfg.is_exterior_surface_room)
    if e_method is not None:
        surf_ts, surf_method = est.ts, e_method
    elif probe_only_space and c_computed:
        surf_ts, surf_method = cb.t_cold, "bounded"
    else:
        surf_ts, surf_method = None, None
    surf_rhs = None
    td = dew_point(e) if e is not None else None
    if surf_ts is not None and e is not None and in_magnus_range(surf_ts):
        surf_rhs = surface_rh(e, surf_ts)[0]
    margin = surf_ts - td if surf_ts is not None and td is not None else None
    cond = _surface.condensation(e, surf_ts) if e_method is not None and e is not None else None
    cond_possible = _surface.condensation(e, cb.t_cold) if c_computed and e is not None else None
    if not air_ok:
        critical = None  # entity unavailable when the air inputs are invalid
    elif e is None:
        critical = _solver.SolverResult(None, _solver.SolverReason.OUT_OF_RANGE)  # air outside Magnus (§E)
    else:
        critical = _solver.critical_surface_temp(e, cls)

    # Ring row, history and gap log.
    approx = inp.approximate and air_ok
    st.append_ring(
        {
            "hour": inp.hour,
            "ti": ti,
            "e": e,
            "to": inp.to,
            "to24": inp.to24,
            "ts_probe": inp.probe_ts,
            "ts_e": est.ts,
            "method_e": e_method,
            "t_cold": cb.t_cold if cb else None,
            "tg_used": inp.tg,
            "c_fav": env.favorable if env else None,
            "ts_c": env.ts if env else None,
            "valid_bits": int(air_ok),
            "approx_bit": approx,
        }
    )
    st.last_processed_hour = inp.hour
    elapsed = inp.hour - st.first_hour + 1
    ring_valid = [bool(r["valid_bits"]) for r in st.ring][-elapsed:]
    gaps = _diag.gap_log(ring_valid)
    st.gap_log = {"coverage_pct": gaps.coverage_pct, "longest_gap_h": gaps.longest_gap_h}

    # Flags, result_limited, data problem.
    facts = _flags.HourFacts(
        cfg=cfg,
        crawl_type=p.crawl_type,
        wall_covering=p.wall_covering,
        probe_fresh=probe_valid,
        e_method=e_method,
        e_ts=est.ts if e_method is not None else None,
        ti=ti,
        to=inp.to,
        outdoor_is_weather=p.outdoor_is_weather,
        outdoor_used=e_method in ("calibrated", "design")
        or (c_computed and any(k in cb.parts for k in ("T_f", "To_cold"))),
        tg_available=is_finite_number(inp.tg),
        near_grade_colder_on=inp.near_grade_colder_on,
        outdoor_rh_available=p.outdoor_rh_configured and inp.outdoor_td is not None,
        outdoor_td=inp.outdoor_td,
        c_t_cold=cb.t_cold if c_computed else None,
        c_computed=c_computed,
        near_equipment=p.near_equipment,
        equipment_entity_running=inp.equipment_entity_running,
        equipment_entity_linked=p.equipment_entity_linked,
        stale_roles=inp.stale_roles,
        frozen_roles=inp.frozen_roles,
        invalid_roles=inp.invalid_roles | inp.missing_entity_roles,
        rh_air=(100 * e / e_w(ti)) if e is not None and ti is not None else None,
        air_t=ti,
        air_rating=p.air_rating,
        history_short=history_short(inp.hour, st.first_hour),
        data_gaps=gaps.data_gaps,
        history_broken=gaps.history_broken or bool(st.flag_state.get("history_broken_restart")),
        out_of_range_air=air_ok and e is None,
        out_of_range_hot=any(o is StepOutcome.HELD_HOT for o in (o_l, o_e, o_c)),
        params_changed=bool(st.flag_state.get("params_changed")),
        approx_in_ring=any(r.get("approx_bit") for r in st.ring),
        warmup_skipped=inp.warmup_skipped,
        index_m=index,
        shifted_bands=p.shifted_bands,
    )
    active = frozenset(_flags.active_flags(facts))
    rl = _flags.result_limited(active, _flags.equipment_entity_driven(facts))
    dp = _flags.data_problem(facts, inp.missing_entity_roles)

    preferred_problem = bool({"probe", "outdoor_t"} & (inp.stale_roles | inp.frozen_roles | inp.invalid_roles))
    fallback = preferred_problem and v.band_source != "measured"
    conf = _verdict.confidence(
        air_ok,
        v.band_source,
        est.outdoor_not_colder,
        elapsed - 1,
        gaps.coverage_pct,
        active,
        fallback,
    )

    problems = inp.stale_roles | inp.frozen_roles | inp.invalid_roles | inp.missing_entity_roles
    advice_facts = _advice.AdviceFacts(
        cfg=cfg,
        verdict=v.state,
        air_problem=bool({"air_t", "air_rh"} & problems),
        outdoor_problem=p.outdoor_configured and "outdoor_t" in problems,
        probe_problem=p.probe_configured and "probe" in problems,
        outdoor_missing=cfg.needs_outdoor and not p.outdoor_configured,
        ground_ref_missing="GROUND_REF_MISSING" in active,
        condensation_now=bool(cond and cond.on),
        condensation_possible=bool(cond_possible and cond_possible.on),
        vent_adding_moisture="VENT_ADDING_MOISTURE" in active,
        outdoor_drier=(inp.outdoor_td < td) if (inp.outdoor_td is not None and td is not None) else None,
    )
    adv = _advice.select(advice_facts)
    rh_air = facts.rh_air
    bands = _tolerance_bands(p, ti, rh_air, e_method, surf_method, est, inp, cal_f, cb, critical)
    vent = None
    if inp.outdoor_td is not None and ti is not None:
        vent = inp.outdoor_td > ti or (c_computed and inp.outdoor_td > cb.t_cold)

    high_bands = ("elevated", "high")
    return HourResult(
        hour=inp.hour,
        outcomes={"L": o_l, "E": o_e, "C": o_c},
        m_l=m_l,
        m_e=m_e,
        m_c=m_c,
        c_status=c_status,
        index=index,
        index_series=index_series,
        index_room_air=m_l,
        index_cautious=index_cautious,
        verdict=v,
        confidence=conf,
        flags=active,
        result_limited=rl,
        data_problem=dp,
        advice=tuple(adv),
        surface_ts=surf_ts,
        surface_method=surf_method,
        surface_rhs=surf_rhs,
        dew_point=td,
        dew_point_margin_k=margin,
        condensation=cond,
        condensation_possible=cond_possible,
        risk_elevated=None if v.state == "unavailable" else v.state in high_bands,
        risk_possible=None if index_cautious is None else _verdict.band(index_cautious, p.shifted_bands) in high_bands,
        critical_ts=critical,
        cold_bound=cb,
        partial=bool(cb and cb.partial),
        collapsed=bool(cb and cb.collapsed),
        facts=facts,
        advice_facts=advice_facts,
        equipment_driven=_flags.equipment_entity_driven(facts),
        rh_air=rh_air,
        outdoor_td=inp.outdoor_td,
        dew_point_band=bands[0],
        surface_rh_band=bands[1],
        critical_band=bands[2],
        vent_adding_moisture=vent if cfg.space_type == "crawl_space" else None,
        outdoor_air_drier=advice_facts.outdoor_drier,
    )


def _tolerance_bands(
    p: SpaceParams,
    ti: float | None,
    rh_air: float | None,
    e_method: str | None,
    surf_method: str | None,
    est: _surface.Estimate,
    inp: HourInputs,
    cal_f: float | None,
    cb: _surface.ColdBound | None,
    critical: _solver.SolverResult | None,
) -> tuple[_solver.ToleranceBand | None, ...]:
    """Corner bounds of sensor tolerance (Surface §5.9; attributes only, never M)."""
    if ti is None or rh_air is None:
        return (None, None, None)
    tol_t, tol_rh = p.tol_t_k, p.tol_rh_pct
    dew = _solver.dew_point_band(ti, rh_air, tol_t, tol_rh)
    crit = None
    if critical is not None and critical.value is not None:
        crit = _solver.tolerance_band(ti, rh_air, p.cls, tol_t, tol_rh)

    def ts_at(d_air: float, d_out: float, d_probe: float) -> float | None:
        if surf_method == "measured":
            # V22 (W1) holds the probe exact: "sensor tolerance only" is the air sensor's.
            # Surface §5.9 text also lists "probe ±"; the conflict is logged for the owner.
            return inp.probe_ts
        if surf_method == "room_air":
            return ti + d_air
        if surf_method in ("calibrated", "design"):
            f = cal_f if surf_method == "calibrated" else p.design_f
            return _surface.t_f(ti + d_air, inp.to + d_out, f)
        if surf_method == "bounded":
            to = inp.to + d_out if inp.to is not None else None
            to24 = inp.to24 + d_out if inp.to24 is not None else None
            above = inp.ti_above + d_air if inp.ti_above is not None else None
            bound = _surface.cold_bound(
                p.cfg.cold_bound_kind, ti + d_air, inp.tg, to, to24, above, joist_offset_k=p.joist_offset_k
            )
            return bound.t_cold
        return None

    surf = _solver.surface_rh_band(ti, rh_air, ts_at, tol_t, tol_rh) if surf_method is not None else None
    return (dew, surf, crit)


# --- Heartbeat status between hour closes (HA §7.11 "Update rhythm", §7.13) ------------------

INPUT_CODES = frozenset({"INPUT_STALE", "INPUT_FROZEN", "INPUT_INVALID"})


@dataclass(frozen=True)
class LiveStatus:
    air_ok: bool
    flags: frozenset[str]
    result_limited: _flags.ResultLimited
    data_problem: _flags.DataProblem
    advice: tuple[str, ...]


def live_status(
    p: SpaceParams,
    base_flags: frozenset[str] | None,
    advice_facts: _advice.AdviceFacts | None,
    equipment_driven: bool,
    stale: frozenset[str],
    frozen: frozenset[str],
    invalid: frozenset[str],
    missing: frozenset[str],
) -> LiveStatus:
    """Availability, data_problem, result_limited and advice with this heartbeat's input
    status on top of the last closed hour's flags. The index itself changes only hourly."""
    problems = stale | frozen | invalid | missing
    air_ok = not ({"air_t", "air_rh"} & problems)
    codes = {
        code
        for code, roles in (("INPUT_STALE", stale), ("INPUT_FROZEN", frozen), ("INPUT_INVALID", invalid | missing))
        if roles
    }
    flags = (frozenset(base_flags or ()) - INPUT_CODES) | codes
    rl = _flags.result_limited(flags, equipment_driven)
    dp = _flags.data_problem(
        _flags.HourFacts(cfg=p.cfg, stale_roles=stale, frozen_roles=frozen, invalid_roles=invalid), missing
    )
    af = advice_facts or _advice.AdviceFacts(
        cfg=p.cfg,
        verdict="unavailable",
        outdoor_missing=p.cfg.needs_outdoor and not p.outdoor_configured,
        ground_ref_missing="GROUND_REF_MISSING" in flags,
    )
    af = replace(
        af,
        verdict=af.verdict if air_ok else "unavailable",
        air_problem=not air_ok,
        outdoor_problem=p.outdoor_configured and "outdoor_t" in problems,
        probe_problem=p.probe_configured and "probe" in problems,
    )
    return LiveStatus(air_ok, flags, rl, dp, tuple(_advice.select(af)))


# --- Outputs seeded from the Store at startup (canonical §H; HA §7.15) -------------------------


def seed_outputs(r: HourResult) -> dict[str, object]:
    """The index-type outputs kept in the Store so they show at startup (no RestoreSensor).
    Instantaneous outputs are never stored: they stay unavailable until an hour closes."""
    v = r.verdict
    af = asdict(r.advice_facts)
    af.pop("cfg")
    return {
        "hour": r.hour,
        "index": r.index,
        "index_series": r.index_series,
        "index_room_air": r.index_room_air,
        "index_cautious": r.index_cautious,
        "verdict": {"state": v.state, "qualifier": v.qualifier, "band_source": v.band_source, "reason": str(v.reason)},
        "confidence": r.confidence,
        "risk_elevated": r.risk_elevated,
        "risk_possible": r.risk_possible,
        "partial": r.partial,
        "collapsed": r.collapsed,
        "cold_bound_source": str(r.cold_bound.source) if r.cold_bound and r.cold_bound.source else None,
        "surface_method": r.surface_method,
        "flags": sorted(r.flags),
        "equipment_driven": r.equipment_driven,
        "advice_facts": af,
    }


def seeded_advice_facts(p: SpaceParams, outputs: dict[str, object]) -> _advice.AdviceFacts | None:
    af = outputs.get("advice_facts")
    if not isinstance(af, dict):
        return None
    try:
        return _advice.AdviceFacts(cfg=p.cfg, **af)
    except TypeError:
        return None


# --- 30-day diagnostics from the ring (Math §M.12; HA §7.11.2) ----------------------------------


@dataclass(frozen=True)
class RingDiagnostics:
    hours_above_critical_estimate: int
    hours_above_critical_cautious: int
    mean_surface_rh: _diag.MeanSurfaceRh | None
    coverage_pct: float | None
    hours_by_method: dict[str, int]
    approximate_hours: int


def ring_diagnostics(st: CoreSpaceState, cls: SensitivityClass) -> RingDiagnostics:
    rows_e: list[tuple[float, float] | None] = []
    for r in st.ring:
        ts, e = r.get("ts_e"), r.get("e")
        if r.get("method_e") is None or ts is None or e is None or not in_magnus_range(ts):
            rows_e.append(None)
        else:
            rows_e.append((ts, surface_rh(e, ts)[0]))
    s_e = st.get_series("E")
    return RingDiagnostics(
        hours_above_critical_estimate=_diag.hours_above_rhcrit(rows_e, cls),
        hours_above_critical_cautious=_diag.hours_c_favorable([r.get("c_fav") for r in st.ring]),
        mean_surface_rh=_diag.mean_surface_rh_30d(rows_e),
        coverage_pct=st.gap_log.get("coverage_pct"),
        hours_by_method=dict(s_e.hours_by_method),
        approximate_hours=s_e.approximate_hours,
    )


# =============================================================================================
# Site hour (canonical §G, §H "Per site"; Surface §5.1, §5.4). One outdoor source per site.
# The glue calls site_close_hour once per closed UTC hour, before the spaces' advance_hour
# for that hour, with the hourly mean To (or None) and T_ref (median Ti of qualifying spaces).


@dataclass(frozen=True)
class SiteHour:
    hour: int
    to: float | None
    to24: float | None
    tref24: float | None
    regime: _surface.Regime
    tg: float | None  # the T_g in use: entered, else learned, else None
    tg_source: str  # entered / learned / none
    near_grade_colder_on: bool


def tg_in_use(site: SiteState, tg_entered: float | None) -> tuple[float | None, str]:
    """An entered T_g wins over a learned one (D-06). Configuration: never freshness-checked."""
    if is_finite_number(tg_entered):
        return tg_entered, "entered"
    if is_finite_number(site.tg_learned):
        return site.tg_learned, "learned"
    return None, "none"


def _ring_push(ring: list[list[float | int | None]], hour: int, value: float | None, keep: int) -> None:
    ring.append([hour, value])
    del ring[: max(0, len(ring) - keep)]


def _close_day(site: SiteState, tg_entered: float | None) -> None:
    day, n, total = site.day_acc
    site.daily.append([day, n, total / n if n > 0 else None])
    del site.daily[: max(0, len(site.daily) - c.TG_WINDOW_DAYS.value)]
    lt = _surface.learned_tg([tuple(r) for r in site.daily])
    site.tg_learned = lt.value
    site.tg_days = sum(1 for _, vh, m in site.daily if m is not None and vh >= c.TG_DAY_MIN_VALID_H.value)
    site.valid_days_in_window = lt.valid_days if lt.value is not None else site.tg_days
    # NEAR_GRADE_COLDER: once per UTC day, trailing 30-day mean of hourly To vs T_g in use.
    window = [v for _, v in site.to_ring[-c.NEAR_GRADE_WINDOW_D.value * c.HOURS_PER_DAY.value :] if v is not None]
    mean_30d = fmean(window) if window else None
    today = _surface.near_grade_colder_today(mean_30d, tg_in_use(site, tg_entered)[0])
    if today is not None:  # an unknown day leaves the history and the flag unchanged
        site.near_grade_history = [*site.near_grade_history, today][-c.NEAR_GRADE_PERSIST_DAYS.value :]
        site.near_grade_on = _surface.persisted_flag(site.near_grade_on, site.near_grade_history)


def _site_hour_append(
    site: SiteState, hour: int, to: float | None, tref: float | None, tg_entered: float | None
) -> None:
    _ring_push(site.to_ring, hour, to, c.RING_HOURS.value)
    _ring_push(site.tref_ring, hour, tref, c.TO24_WINDOW_H.value)
    day = hour // c.HOURS_PER_DAY.value  # fixed 24-hour UTC block, no calendar (HA §7.14)
    if site.day_acc is None:
        site.day_acc = [day, 0, 0.0]
    while site.day_acc[0] < day:
        _close_day(site, tg_entered)
        site.day_acc = [site.day_acc[0] + 1, 0, 0.0]
    if to is not None:
        site.day_acc[1] += 1
        site.day_acc[2] += to


def site_close_hour(
    site: SiteState, hour: int, to: float | None, tref: float | None, tg_entered: float | None
) -> SiteHour | None:
    """Advance the site by one closed UTC hour. Returns None for an hour already processed;
    skipped hours are recorded as hours with no data."""
    last = site.last_processed_hour
    if last is not None and hour <= last:
        return None
    if last is not None:
        for skipped in range(last + 1, hour):
            _site_hour_append(site, skipped, None, None, tg_entered)
    _site_hour_append(site, hour, to if is_finite_number(to) else None, tref, tg_entered)
    site.last_processed_hour = hour
    to24 = _surface.trailing_mean([v for _, v in site.to_ring])
    tref24 = _surface.trailing_mean([v for _, v in site.tref_ring])
    tg, source = tg_in_use(site, tg_entered)
    return SiteHour(
        hour=hour,
        to=site.to_ring[-1][1],
        to24=to24,
        tref24=tref24,
        regime=_surface.regime(to24, tref24),
        tg=tg,
        tg_source=source,
        near_grade_colder_on=site.near_grade_on,
    )


def window_range(values: list[float | None]) -> float | None:
    """max − min of the known values (probe-frozen movement test, canonical §F), or None."""
    known = [v for v in values if is_finite_number(v)]
    return max(known) - min(known) if known else None


# --- recompute_from_history (Math §M.13; HA §7.16) ----------------------------------------------


@dataclass(frozen=True)
class RecomputeResult:
    before: dict[str, float]
    after: dict[str, float]
    hours_replayed: int
    last: HourResult | None


def recompute(
    st: CoreSpaceState,
    p: SpaceParams,
    tg: float | None,
    ti_above: dict[int, float] | None,
    current_hour: int,
) -> RecomputeResult:
    """Restart every series at M = 0, τ = 0 and replay the stored ring with the current
    parameters. E is rebuilt from ti, to and ts_probe with the current f, preset and ladder;
    C with ``cold_bound()`` from ti, to, to24, the current T_g and joist offset, and the
    room-above ring (members 1 to 4). Members 5 to 7 cannot be re-applied: the stored hourly
    means and validity bits are replayed as stored. Clears PARAMS_CHANGED; ``first_hour`` is
    the first replayed hour. Approximate: inputs are rounded to RING_DECIMALS."""
    before = {k: st.get_series(k).m for k in SERIES_KEYS}
    rows = list(st.ring)
    tmp = CoreSpaceState(param_hash=st.param_hash, calibrated_f_record=dict(st.calibrated_f_record))
    last: HourResult | None = None
    above = ti_above or {}
    for r in rows:
        inp = HourInputs(
            hour=r["hour"],
            air_valid=bool(r["valid_bits"]),
            ti=r["ti"],
            e=r["e"],
            probe_ts=r["ts_probe"],
            to=r["to"],
            to24=r["to24"],
            tg=tg,
            ti_above=above.get(r["hour"]),
            approximate=bool(r["approx_bit"]),
        )
        res = advance_hour(tmp, inp, p, calibrate=False)
        if res is not None:
            last = res
    st.series = tmp.series
    st.ring = tmp.ring
    st.gap_log = tmp.gap_log
    st.first_hour = rows[0]["hour"] if rows else current_hour
    st.flag_state.pop("params_changed", None)
    st.flag_state.pop("history_broken_restart", None)
    after = {k: st.get_series(k).m for k in SERIES_KEYS}
    return RecomputeResult(before, after, len(rows), last)


# --- record_surface_reading (Surface §5.5.2; canonical §E, §P; HA §7.16) ------------------------


@dataclass(frozen=True)
class SpotResult:
    status: str  # ok / not_in_ring / no_air
    hour: int
    surface_rh: float | None = None
    band: _solver.ToleranceBand | None = None
    qualified: bool = False
    qualifying_count: int = 0
    f: float | None = None


def record_spot_reading(st: CoreSpaceState, p: SpaceParams, ts_c: float, at_ts: float, source: str) -> SpotResult:
    """Store one surface reading (already converted to °C and plausibility-checked).

    The spot-check surface RH uses the stored Ti and e of that hour. A reading qualifies for
    calibration only in an exterior-surface room with Ti − To ≥ CALIB_MIN_DT_K; f becomes
    calibrated after qualifying readings on ≥ CALIB_MIN_SPOT_READINGS different UTC days
    (median; only if 0 < f ≤ 1). One reading changes nothing."""
    hour = hour_of(at_ts)
    row = next((r for r in st.ring if r["hour"] == hour), None)
    if row is None:
        return SpotResult("not_in_ring", hour)
    ti, e, to = row["ti"], row["e"], row["to"]
    if not row["valid_bits"] or ti is None:
        return SpotResult("no_air", hour)
    rhs = surface_rh(e, ts_c)[0] if e is not None and in_magnus_range(ts_c) else None
    band = None
    if e is not None and in_magnus_range(ti):
        rh_air = 100 * e / e_w(ti)
        band = _solver.surface_rh_band(ti, rh_air, lambda _a, _o, _p: ts_c, p.tol_t_k, p.tol_rh_pct)
    qualified = p.cfg.is_exterior_surface_room and to is not None and ti - to >= c.CALIB_MIN_DT_K.value
    st.spot_readings.append([at_ts, ts_c, ti, to, source, qualified])
    readings = [(hour_of(r[0]) // c.HOURS_PER_DAY.value, r[1], r[2], r[3]) for r in st.spot_readings if r[5]]
    days = len({d for d, *_ in readings})
    if qualified:
        f = _surface.spot_calibration(readings)
        if f is not None:
            st.flag_state.pop("calibration_implausible", None)
            st.calibrated_f_record = {
                "f": f,
                "date": hour // c.HOURS_PER_DAY.value,
                "n_hours": None,
                "n_days": days,
                "route": "spot",
            }
        elif days >= c.CALIB_MIN_SPOT_READINGS.value:
            st.flag_state["calibration_implausible"] = True
    return SpotResult("ok", hour, rhs, band, qualified, days, st.calibrated_f_record.get("f"))


def hour_of(ts: float) -> int:
    return math.floor(ts / c.HOUR_S.value)
