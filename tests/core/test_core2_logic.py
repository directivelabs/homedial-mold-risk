"""Unit tests for surface selection, flags, confidence, advice, state and freshness.

Spec: Surface §5.3.1 (cold_bound_source), §5.7 room terms, §5.10 / canonical §C (confidence,
SO-8 approved), §5.11 / canonical §A (flags, C-47), canonical §D (result_limited, SO-1),
§J (reason keys), HA §7.17 (advice, H-22), Math §M.13 / canonical §H, §N (state), D-10 /
canonical §F (freshness).
"""

from __future__ import annotations

import pytest

from custom_components.dlabs_hygrisk.core import (
    advice,
    const,
    diagnostics,
    flags,
    freshness,
    psychro,
    state,
    surface,
    verdict,
    vtt,
)
from custom_components.dlabs_hygrisk.core.surface import ColdBoundKind as K
from custom_components.dlabs_hygrisk.core.surface import ColdBoundSource as Src
from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

H = 3600.0
INTERIOR = SpaceConfig("room", "none", "no")
EXTERIOR = SpaceConfig("room", "none", "yes")
SLAB_YES = SpaceConfig("room", "slab", "yes")
SLAB_NO = SpaceConfig("room", "slab", "no")
NOT_SURE = SpaceConfig("bathroom", "not_sure", "not_sure")
CRAWL = SpaceConfig("crawl_space")
ATTIC = SpaceConfig("attic")
GARAGE = SpaceConfig("garage")
BELOW = SpaceConfig("below_grade")


# --- Room terms and kinds ------------------------------------------------------------------


def test_room_terms() -> None:
    assert INTERIOR.is_interior_room and not INTERIOR.is_exterior_surface_room
    assert EXTERIOR.is_exterior_surface_room and not EXTERIOR.is_ground_coupled
    assert SpaceConfig("room", "none", "not_sure").is_exterior_surface_room  # not_sure = yes
    for cfg in (SLAB_YES, SLAB_NO, NOT_SURE, CRAWL, GARAGE, BELOW):
        assert cfg.is_ground_coupled
        assert not cfg.is_interior_room and not cfg.is_exterior_surface_room
    assert not ATTIC.is_ground_coupled
    assert INTERIOR.cold_bound_kind is None
    assert (SLAB_YES.cold_bound_kind, SLAB_NO.cold_bound_kind) == (K.SLAB_EXT, K.SLAB_INT)
    assert NOT_SURE.cold_bound_kind is K.BELOW_GRADE
    assert not SLAB_NO.needs_outdoor and SLAB_YES.needs_outdoor and not INTERIOR.needs_outdoor
    for bad in (("cellar",), ("room", "maybe"), ("room", "none", "perhaps")):
        with pytest.raises(ValueError):
            SpaceConfig(*bad)


def test_space_kind_table() -> None:
    k = verdict.space_kind
    assert k(INTERIOR) == verdict.SpaceKind("room", False, False)
    assert k(NOT_SURE) == verdict.SpaceKind("bracket", False, True)
    assert k(ATTIC) == verdict.SpaceKind("bracket", True, False)
    assert k(GARAGE) == verdict.SpaceKind("bracket", False, True)


# --- E ladder -------------------------------------------------------------------------------


def test_select_estimate_ladder() -> None:
    sel = surface.select_estimate
    assert sel(CRAWL, 20.0, 15.0, 0.0, None, None) == surface.Estimate(15.0, "measured")
    assert sel(CRAWL, 20.0, None, 0.0, None, None) == surface.Estimate(None, None)
    assert sel(SLAB_YES, 20.0, None, 0.0, 0.8, 0.7).method is None  # ground-coupled: probe only
    assert sel(INTERIOR, 20.0, None, None, None, None) == surface.Estimate(20.0, "room_air")
    no_out = sel(EXTERIOR, 20.0, None, None, 0.8, 0.7)
    assert no_out.method is None and no_out.no_outdoor_source
    warm = sel(EXTERIOR, 20.0, None, 25.0, 0.8, 0.7)
    assert warm == surface.Estimate(20.0, "room_air", outdoor_not_colder=True)
    equal = sel(EXTERIOR, 20.0, None, 20.0, 0.8, 0.7)
    assert equal.outdoor_not_colder  # To ≥ Ti
    cal = sel(EXTERIOR, 20.0, None, 0.0, 0.8, 0.7)
    assert cal.method == "calibrated" and cal.ts == pytest.approx(16.0)
    des = sel(EXTERIOR, 20.0, None, 0.0, None, 0.7)
    assert des.method == "design" and des.ts == pytest.approx(14.0)
    assert sel(EXTERIOR, 20.0, None, 0.0, 1.5, 0.7).method == "design"  # implausible f ignored
    with pytest.raises(ValueError):
        sel(EXTERIOR, 20.0, None, 0.0, None, None)


def test_design_presets_are_cited_minimums() -> None:
    assert const.DESIGN_PRESET_OPEN_WALL_F.value == 0.70
    assert const.DESIGN_PRESET_HIDDEN_SPOT_F.value == 0.50
    assert "typical" not in const.DESIGN_PRESET_OPEN_WALL_F.why.replace("not a typical", "")


# --- Cold bound and its source (Surface §5.3.1) -------------------------------------------------


def test_cold_bound_source_each_value() -> None:
    cb = surface.cold_bound
    assert cb(K.ROOM_EXT, 20.0, None, 0.0).source is Src.OUTDOOR
    inertia = cb(K.ROOM_EXT, 20.0, None, 0.0, to24_c=-2.0)
    assert inertia.source is Src.OUTDOOR_INERTIA and inertia.t_cold == pytest.approx(9.0)
    assert cb(K.ROOM_EXT, 20.0, None, 0.0, to24_c=0.0).source is Src.OUTDOOR  # equal → outdoor
    assert cb(K.BELOW_GRADE, 20.0, 8.0, 25.0).source is Src.GROUND_REFERENCE
    assert cb(K.CRAWL, 24.0, 22.0, 30.0).source is Src.JOIST_OFFSET
    assert cb(K.CRAWL, 24.0, 22.0, 30.0, ti_above=18.0).source is Src.ROOM_ABOVE
    collapsed = cb(K.ROOM_EXT, 20.0, None, 25.0)
    assert collapsed.collapsed and collapsed.source is Src.ROOM_AIR and not collapsed.available
    attic = cb(K.ATTIC, 30.0, None, 10.0)
    assert attic.t_cold == 10.0 and attic.source is Src.OUTDOOR and attic.available


def test_cold_bound_unavailable_partial_and_slab() -> None:
    cb = surface.cold_bound
    assert cb(K.ROOM_EXT, 20.0, None, None).t_cold is None
    assert cb(K.ATTIC, 20.0, None, None).t_cold is None
    assert cb(K.GARAGE, 20.0, None, 0.0).t_cold is None  # T_g missing (D-06)
    part = cb(K.CRAWL, 20.0, 10.0, None)
    assert part.partial and not part.available and part.computed
    assert part.source in (Src.GROUND_REFERENCE, Src.JOIST_OFFSET)
    slab_int = cb(K.SLAB_INT, 20.0, 12.0, None)
    assert not slab_int.partial and slab_int.available and "T_f" not in slab_int.parts
    slab_ext = cb(K.SLAB_EXT, 20.0, 12.0, -10.0)
    assert slab_ext.t_cold == pytest.approx(5.0) and slab_ext.source is Src.OUTDOOR
    assert cb(K.ROOM_EXT, 20.0, None, 0.0, f_c=0.5).t_cold <= 20.0  # clipped to ≤ Ti


def test_joist_offset_is_user_setting() -> None:
    assert surface.cold_bound(K.CRAWL, 24.0, 30.0, None, joist_offset_k=2.0).t_cold == pytest.approx(22.0)


# --- Thermal regime, condensation -------------------------------------------------------------


def test_regime_from_data() -> None:
    R = surface.Regime
    assert surface.regime(None, 20.0) is R.UNKNOWN
    assert surface.regime(18.5, 20.0) is R.SIMILAR
    assert surface.regime(18.0, 20.0) is R.OUTDOOR_COLDER  # d = −2 K exactly → colder
    assert surface.regime(22.0, 20.0) is R.OUTDOOR_WARMER
    assert surface.trailing_mean([1.0] * 17) is None
    assert surface.trailing_mean([None] * 10 + [2.0] * 18) == 2.0
    assert surface.t_ref([20.0, None, 22.0, 30.0]) == 22.0
    assert surface.t_ref([None]) is None


def test_condensation_kinds() -> None:
    e = psychro.vapor_pressure(20.0, 50.0)
    assert surface.condensation(e, 5.0) == surface.Condensation(True, "dew", pytest.approx(9.26, abs=0.01))
    assert surface.condensation(e, 15.0).on is False
    assert surface.condensation(0.0, 5.0) is None


def test_near_grade_colder_day_test() -> None:
    assert surface.near_grade_colder_today(5.0, 10.0) is True
    assert surface.near_grade_colder_today(None, 10.0) is None


# --- Flags (canonical §A, C-47) ------------------------------------------------------------------


def _flags(cfg, **kw):
    return flags.active_flags(flags.HourFacts(cfg=cfg, **kw))


def test_flag_catalogue_shape() -> None:
    keys = [f.key for f in flags.CATALOGUE]
    assert len(keys) == len(set(keys))
    assert "material_class_substituted" not in keys  # reserved, not shipped (SO-6)
    rl = {f.code for f in flags.CATALOGUE if f.rl}
    assert rl == {
        "NO_OUTDOOR_SOURCE",
        "GROUND_REF_MISSING",
        "EQUIPMENT_HEAT",
        "INPUT_STALE",
        "INPUT_FROZEN",
        "INPUT_INVALID",
        "DATA_GAPS",
        "HISTORY_BROKEN",
    }
    assert {"hidden_interface_cooled_wall", "out_of_range_air", "out_of_range_hot"} <= set(keys)


def test_flag_room_rules() -> None:
    assert "AIR_ONLY" in _flags(INTERIOR)
    assert "AIR_ONLY" not in _flags(INTERIOR, probe_fresh=True)
    assert "AIR_ONLY" not in _flags(SLAB_NO)  # ground-coupled room: never AIR_ONLY
    assert "GROUND_COUPLED_NO_PROBE" in _flags(SLAB_NO)
    warm = _flags(EXTERIOR, to=25.0, ti=20.0)
    assert {"OUTDOOR_NOT_COLDER", "HIDDEN_INTERFACE_COOLED_WALL"} <= warm
    slab_warm = _flags(SLAB_YES, to=25.0, ti=20.0)
    assert "OUTDOOR_NOT_COLDER" not in slab_warm and "HIDDEN_INTERFACE_COOLED_WALL" in slab_warm
    assert "HIDDEN_INTERFACE_COOLED_WALL" not in _flags(SLAB_NO, to=25.0, ti=20.0)
    assert "SURFACE_ESTIMATED" in _flags(EXTERIOR, e_method="design", to=0.0, ti=20.0)
    assert "SURFACE_ESTIMATED" not in _flags(EXTERIOR, e_method="room_air", to=25.0, ti=20.0)
    assert "NO_OUTDOOR_SOURCE" in _flags(EXTERIOR)
    assert "NO_OUTDOOR_SOURCE" not in _flags(INTERIOR)
    assert "NO_OUTDOOR_SOURCE" not in _flags(SLAB_NO)
    assert "LIQUID_WATER" in _flags(SpaceConfig("bathroom"))


def test_flag_space_rules() -> None:
    attic = _flags(ATTIC, to=0.0, ti=10.0)
    assert "NIGHT_SKY" in attic and "NIGHT_SKY" not in _flags(ATTIC, probe_fresh=True)
    assert {"NO_SPACE_DATA", "LIQUID_WATER", "GROUND_COUPLED_NO_PROBE"} <= _flags(GARAGE)
    assert "RIM_ESTIMATE" in _flags(CRAWL, c_computed=True)
    assert "RIM_ESTIMATE" not in _flags(CRAWL, c_computed=False)
    hybrid = _flags(CRAWL, crawl_type="hybrid", outdoor_rh_available=True, outdoor_td=22.0, ti=20.0, to=25.0)
    assert {"HIDDEN_INTERFACE", "VENT_ADDING_MOISTURE"} <= hybrid  # both flag sets
    assert "HIDDEN_INTERFACE" not in _flags(CRAWL, crawl_type="vented")
    assert "VENT_ADDING_MOISTURE" not in _flags(
        CRAWL, crawl_type="sealed", outdoor_rh_available=True, outdoor_td=30.0, ti=20.0
    )
    assert "HIDDEN_INTERFACE" in _flags(BELOW, wall_covering="not_sure")
    assert "HIDDEN_INTERFACE" not in _flags(BELOW, wall_covering="bare")
    assert "GROUND_REF_MISSING" in _flags(BELOW)
    with_tg = _flags(BELOW, tg_available=True, near_grade_colder_on=True)
    assert "GROUND_REF_MISSING" not in with_tg and "NEAR_GRADE_COLDER" in with_tg


def test_flag_data_and_info_rules() -> None:
    f = _flags(
        INTERIOR,
        stale_roles=frozenset({"air_t"}),
        rh_air=80.1,
        e_ts=0.0,
        history_short=True,
        index_m=1.6,
        out_of_range_air=True,
    )
    assert {"INPUT_STALE", "SENSOR_RANGE", "BELOW_FREEZING", "HISTORY_SHORT", "NEAR_BOUNDARY", "OUT_OF_RANGE_AIR"} <= f
    assert "SENSOR_RANGE" not in _flags(INTERIOR, rh_air=80.0)  # exactly 80 → off
    rating = flags.HourFacts(cfg=INTERIOR, air_t=40.0, air_rating=(0.0, 35.0))
    assert flags.sensor_range_reason(rating) == "temperature_outside_rating"
    assert "MATERIAL_ASSUMED" in _flags(INTERIOR)
    assert "OUTDOOR_WEATHER_SERVICE" in _flags(EXTERIOR, outdoor_is_weather=True, outdoor_used=True, to=0.0, ti=20.0)
    assert "OUTDOOR_WEATHER_SERVICE" not in _flags(EXTERIOR, outdoor_is_weather=True, outdoor_used=False)


def test_result_limited_and_data_problem() -> None:
    rl = flags.result_limited({"MATERIAL_ASSUMED", "NEAR_BOUNDARY", "AIR_ONLY", "SENSOR_RANGE"}, False)
    assert not rl.on and rl.limiting_flags == ()
    checkbox = flags.result_limited({"EQUIPMENT_HEAT"}, equipment_entity=False)
    entity = flags.result_limited({"EQUIPMENT_HEAT"}, equipment_entity=True)
    assert not checkbox.on and entity.on and entity.limiting_flags == ("equipment_heat",)
    gaps = flags.result_limited({"DATA_GAPS", "MATERIAL_ASSUMED"}, False)
    assert gaps.on and gaps.flags == ("data_gaps", "material_assumed")
    facts = flags.HourFacts(cfg=INTERIOR, rh_air=90.0, out_of_range_air=True)
    assert not flags.data_problem(facts).on  # never on for SENSOR_RANGE or OUT_OF_RANGE
    dp = flags.data_problem(flags.HourFacts(cfg=INTERIOR, frozen_roles=frozenset({"probe"})), ["outdoor_t"])
    assert dp.on and dp.inputs == ("outdoor_t", "probe") and dp.codes == ("input_frozen", "input_invalid")
    entity_off = flags.HourFacts(cfg=INTERIOR, equipment_entity_linked=True, equipment_entity_running=False)
    assert not flags.equipment_entity_driven(entity_off)
    assert "EQUIPMENT_HEAT" not in flags.active_flags(entity_off)
    unavailable = flags.HourFacts(cfg=INTERIOR, equipment_entity_linked=True, equipment_entity_running=None)
    assert flags.equipment_entity_driven(unavailable)  # unavailable = possibly running (O-38)


# --- Verdict reasons and confidence ------------------------------------------------------------


def test_reason_keys() -> None:
    R = verdict.Reason
    room = verdict.space_kind(EXTERIOR)
    assert verdict.verdict(0.5, 0.5, None, True, "measured", room).reason is R.MEASURED_SURFACE
    assert verdict.verdict(0.5, 0.5, None, False, "design", room).reason is R.DESIGN_ESTIMATE
    assert verdict.verdict(0.5, 0.5, None, False, "room_air", room).reason is R.OUTDOOR_NOT_COLDER_ROOM_AIR
    crawl = verdict.space_kind(CRAWL)
    assert verdict.verdict(0.5, None, 0.8, False, None, crawl).reason is R.BRACKET_BOUNDED
    assert verdict.verdict(2.5, None, 2.6, False, None, crawl).reason is R.BRACKET_AGREE
    attic = verdict.space_kind(ATTIC)
    assert verdict.verdict(0.5, None, 0.8, False, None, attic).reason is R.ATTIC_NEEDS_PROBE
    assert verdict.verdict(None, None, None, False, None, crawl).reason is R.NOT_VALID
    with pytest.raises(ValueError):
        verdict.glue_verdict_inputs(1.0, "room_air", 1.0, "half")


def test_confidence_canonical_c() -> None:
    conf = verdict.confidence
    full = {"hours_since_first": 720, "coverage_pct": 90.0, "active_codes": (), "preferred_input_fallback": False}
    assert conf(False, "measured", False, **full) == "none"
    assert conf(True, "measured", False, **full) == "high"
    assert conf(True, "measured", False, **{**full, "hours_since_first": 719}) == "medium"
    assert conf(True, "measured", False, **{**full, "coverage_pct": 89.9}) == "medium"
    assert conf(True, "calibrated", False, **full) == "medium"
    assert conf(True, "room_air", False, **full) == "medium"  # interior room
    assert conf(True, "room_air", True, **full) == "low"  # exterior room, To ≥ Ti
    assert conf(True, "design", False, **full) == "low"
    assert conf(True, "bracket", False, **full) == "low"
    # CR-1 (SO-8 approved): HISTORY_SHORT and DATA_GAPS never drop; drop once, never below low.
    assert conf(True, "measured", False, **{**full, "active_codes": ("HISTORY_SHORT", "DATA_GAPS")}) == "high"
    assert conf(True, "measured", False, **{**full, "active_codes": ("SENSOR_RANGE", "HISTORY_BROKEN")}) == "medium"
    assert conf(True, "bracket", False, **{**full, "active_codes": ("EQUIPMENT_HEAT",)}) == "low"
    assert conf(True, "calibrated", False, **{**full, "active_codes": ("INPUT_STALE",)}) == "medium"
    assert conf(True, "calibrated", False, **{**full, "preferred_input_fallback": True}) == "low"


# --- Advice (HA §7.17, H-22) ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("cfg", "key"),
    [
        (EXTERIOR, "measure_cold_wall"),
        (SpaceConfig("bathroom", "none", "not_sure"), "measure_cold_wall"),
        (BELOW, "measure_ground_surface"),
        (SLAB_YES, "measure_ground_surface"),
        (CRAWL, "measure_rim"),
        (ATTIC, "measure_roof_sheathing"),
        (GARAGE, "measure_garage_surface"),
    ],
)
def test_uncertain_yields_one_measure_key(cfg, key) -> None:
    keys = advice.select(advice.AdviceFacts(cfg=cfg, verdict="uncertain"))
    assert keys == [key, "footer_disclaimer"]


def test_advice_priority_cap_and_footer() -> None:
    f = advice.AdviceFacts(
        cfg=EXTERIOR,
        verdict="high",
        air_problem=False,
        outdoor_problem=True,
        condensation_now=True,
        condensation_possible=True,
        vent_adding_moisture=True,
        outdoor_drier=True,
    )
    assert advice.select(f) == ["fix_outdoor_source", "condensation_now", "inspect_high", "footer_disclaimer"]
    low = advice.select(advice.AdviceFacts(cfg=INTERIOR, verdict="low", outdoor_drier=False))
    assert low == ["outdoor_air_not_drier", "low_keep_monitoring", "footer_disclaimer"]
    assert advice.select(advice.AdviceFacts(cfg=INTERIOR, verdict="watch")) == ["watch_trend", "footer_disclaimer"]
    assert advice.evidence_grade("footer_disclaimer") is None
    assert advice.evidence_grade("inspect_high") == "lab"
    assert {g for _, g in advice.CATALOG.values()} <= set(advice.EVIDENCE_GRADES)
    assert "outdoor_air_drier" not in advice.select(advice.AdviceFacts(cfg=INTERIOR, verdict="low"))


# --- State (Math §M.13; canonical §H, §N) ------------------------------------------------------


def test_state_round_trip_and_refusals() -> None:
    st = state.CoreSpaceState(first_hour=10, last_processed_hour=20)
    s = vtt.SeriesState(m=1.25, tau=3)
    st.put_series("E", s)
    back = state.CoreSpaceState.from_json(st.to_json())
    assert back.get_series("E") == s and back.first_hour == 10
    for bad in ("{not json", '{"schema_version": 2}', "[]", '{"schema_version": 1, "surprise": 1}'):
        with pytest.raises(state.StoreUnreadable):
            state.CoreSpaceState.from_json(bad)
    with pytest.raises(ValueError):
        st.put_series("X", s)


def test_state_ring_cap_rounding_and_reset() -> None:
    st = state.CoreSpaceState()
    for h in range(const.RING_HOURS.value + 5):
        st.append_ring({"hour": h, "ti": 20.123456789})
    assert len(st.ring) == const.RING_HOURS.value
    assert st.ring[0]["hour"] == 5 and st.ring[-1]["ti"] == 20.1235
    with pytest.raises(ValueError):
        st.append_ring({"rh": 50.0})
    st.put_series("C", vtt.SeriesState(m=3.0))
    st.flag_state["params_changed"] = True
    st.reset_all_series(current_hour=99)
    assert all(st.get_series(k).m == 0.0 for k in state.SERIES_KEYS)
    assert st.first_hour == 99 and "params_changed" not in st.flag_state


def test_history_short_and_param_hash() -> None:
    assert state.history_short(719, 0) and not state.history_short(720, 0)
    a = state.param_hash({"material_class": "sensitive", "k3": 0.1, "joist_offset": None})
    b = state.param_hash({"joist_offset": None, "k3": 0.1, "material_class": "sensitive"})
    c = state.param_hash({"material_class": "sensitive", "k3": 0.25, "joist_offset": None})
    assert a == b != c and len(a) == const.PARAM_HASH_HEX_LEN.value


def test_accumulator_round_trip_and_bad_key() -> None:
    from custom_components.dlabs_hygrisk.core import aggregate

    acc = aggregate.HourAccumulator(0.0)
    acc.report("T", 10.0, 20.0)
    st = state.CoreSpaceState()
    st.put_accumulator(acc)
    assert state.CoreSpaceState.from_json(st.to_json()).get_accumulator() == acc
    assert state.CoreSpaceState().get_accumulator() is None
    with pytest.raises(ValueError):
        acc.report("RHX", 11.0, 50.0)
    assert aggregate.hour_index(-1.0) == -1 and aggregate.hour_start(2) == 7200.0


# --- Freshness boundaries (P-S1, P-S2) -----------------------------------------------------------


def test_stale_boundary_strict() -> None:
    limit = const.STALE_SENSOR_S.value
    assert not freshness.is_stale(limit - 1, 0.0, limit)
    assert not freshness.is_stale(limit, 0.0, limit)
    assert freshness.is_stale(limit + 1, 0.0, limit)
    assert freshness.is_stale(0.0, None, limit)


def test_frozen_rules() -> None:
    lim = const.FROZEN_LIMIT_S.value
    now = 10 * lim
    assert freshness.air_pair_frozen(now, now - lim - 1, now - lim - 1)
    assert not freshness.air_pair_frozen(now, now - lim - 1, now - 10)  # only one unchanged
    assert not freshness.air_pair_frozen(now, None, now - lim - 1)
    assert freshness.weather_frozen(now, now - lim - 1) and not freshness.weather_frozen(now, now - lim)
    # A steady probe in a steady space is not frozen (H-32 core rule).
    assert not freshness.probe_frozen(now, now - 2 * lim, 0.2, 0.3)
    assert freshness.probe_frozen(now, now - 2 * lim, 0.2, 1.5)
    assert not freshness.probe_frozen(now, now - 2 * lim, 1.5, None, movement_k=2.0)


# --- Diagnostics -----------------------------------------------------------------------------------


def test_hours_above_rhcrit_and_mean_rhs() -> None:
    rows = [(20.0, 85.0), (20.0, 75.0), None, (-1.0, 100.0), (25.0, 81.0)]
    assert diagnostics.hours_above_rhcrit(rows, vtt.VERY_SENSITIVE) == 2
    assert diagnostics.hours_c_favorable([True, None, False, True]) == 2
    m = diagnostics.mean_surface_rh_30d([(20.0, 80.0), None, (22.0, 70.0)])
    assert m.mean_rhs == 75.0 and m.applies
    assert not diagnostics.mean_surface_rh_30d([(45.0, 50.0)]).applies
    assert diagnostics.mean_surface_rh_30d([None]) is None


def test_gap_log_edges() -> None:
    g = diagnostics.gap_log([True] * 90 + [False] * 10)
    assert g.coverage_pct == 90.0 and not g.data_gaps  # exactly 90 % → off
    assert diagnostics.gap_log([True] * 89 + [False] * 11).data_gaps
    assert not diagnostics.gap_log([True] + [False] * 72 + [True]).history_broken  # 72 h → off
    assert diagnostics.gap_log([True] + [False] * 73 + [True]).history_broken
    assert diagnostics.gap_log([]).coverage_pct == 0.0
