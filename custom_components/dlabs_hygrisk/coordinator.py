"""Coordinator: Home Assistant I/O around the pure core (spec HA §7.13-§7.15; D-09, D-10, D-11).

- One listener per site entry for every linked entity. The ``@callback`` does no I/O: it
  converts the value, updates the input tracker and reports into the open-hour accumulator.
- A 60 s heartbeat (core DP) advances ``last_report_seen`` from ``State.last_reported``
  (rule 2), re-checks freshness and availability, and closes every completed UTC hour.
- Hour close runs the site step, then each space's ``advance_hour`` (core/series.py), under
  one ``asyncio.Lock`` per entry. A processed hour is never re-run.
- One HA Store per site entry. A Store that cannot be read, or one from a newer version, is
  never written: the risk and index entities go unavailable and a Repairs issue asks first.
  HA itself renames a corrupt JSON file and returns nothing (O-48), so the coordinator checks
  that the file exists before it loads it.
- The core never reads the clock: every timestamp is passed in from here.
"""

from __future__ import annotations

import asyncio
import logging
import math
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.logbook import async_log_entry
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import (
    ATTR_TEMPERATURE,
    ATTR_UNIT_OF_MEASUREMENT,
    EVENT_HOMEASSISTANT_STARTED,
    PERCENTAGE,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import CALLBACK_TYPE, CoreState, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from . import history
from .const import (
    CONF_AIR_HUMIDITY,
    CONF_AIR_RATING_MAX,
    CONF_AIR_RATING_MIN,
    CONF_AIR_TEMPERATURE,
    CONF_BAND_SCHEME,
    CONF_CALIBRATED_F,
    CONF_CALIBRATION_NIGHT_ONLY,
    CONF_CLEAR_CALIBRATION,
    CONF_CRAWL_TYPE,
    CONF_DECLINE_COEFFICIENT,
    CONF_DUCT_PROBE,
    CONF_EQUIPMENT_ENTITY,
    CONF_EXTERIOR_SURFACE,
    CONF_FROZEN_OVERRIDE,
    CONF_GROUND_CONTACT,
    CONF_GROUND_REFERENCE,
    CONF_JOIST_OFFSET,
    CONF_MATERIAL_CLASS,
    CONF_NEAR_EQUIPMENT,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PROBE,
    CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE,
    CONF_REFERENCE_SPACE,
    CONF_RH_OFFSET,
    CONF_ROOM_ABOVE,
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
    DECLINE_COEFFICIENT_OPTIONS,
    DOMAIN,
    OPT_FROZEN,
    OPT_PROBE_FROZEN_MOVEMENT,
    OPT_STALE_OUTDOOR,
    OPT_STALE_SENSOR,
    OPT_WARMUP,
    ROOM_TYPES,
    SUBENTRY_SPACE,
)
from .core import const as c
from .core import freshness as fr
from .core import series
from .core.aggregate import AirHour, HourAccumulator, ScalarAccumulator, ScalarHour, hour_index, hour_start
from .core.psychro import dew_point
from .core.state import CoreSpaceState, SiteState, StoreUnreadable, history_short, param_hash
from .core.surface import SpaceConfig, t_ref
from .core.vtt import CLASSES

_LOGGER = logging.getLogger(__name__)

STORE_KEY = f"{DOMAIN}.{{entry_id}}"
ISSUE_STORE_UNREADABLE = "store_unreadable_{entry_id}"
DATA_STARTED_AT = "started_at"
RECOMPUTE_TEXT = (
    "Recompute starts from zero and replays at most the last 30 days of stored data. Index accumulated "
    "before that is discarded, so the result can understate risk."
)

# Role keys (core/series.ROLES plus diagnostic inputs).
AIR_T, AIR_RH, PROBE, OUTDOOR_T, OUTDOOR_RH = series.ROLES
DUCT_PROBE, WOOD_MC, EQUIPMENT = "duct_probe", "wood_mc", "equipment"

_K3 = dict(zip(DECLINE_COEFFICIENT_OPTIONS, (p.value for p in c.K3_CHOICES), strict=True))
_PRESET_F = {
    "open_exterior_wall": c.DESIGN_PRESET_OPEN_WALL_F.value,
    "hidden_spot": c.DESIGN_PRESET_HIDDEN_SPOT_F.value,
}
_SOILED_MAP = {"medium_resistant": "sensitive"}  # D-07: the soiled toggle maps MR to S [R5-34, R1-33]


class StoreFromNewerVersion(Exception):
    """The Store was written by a newer version: never downgrade or overwrite it."""


try:  # HA 2026.x refuses a newer major Store version itself, before any migration
    from homeassistant.exceptions import UnsupportedStorageVersionError as _HaNewerStore
except ImportError:  # HA 2025.11: our migrate function refuses it (StoreFromNewerVersion)
    _HaNewerStore = StoreFromNewerVersion


class HygriskStore(Store[dict[str, Any]]):
    """Site Store. Older versions would be migrated here; a newer one is refused (§7.15)."""

    async def _async_migrate_func(
        self, old_major_version: int, old_minor_version: int, old_data: dict[str, Any]
    ) -> dict[str, Any]:
        raise StoreFromNewerVersion(f"{old_major_version}.{old_minor_version}")


# --- Reading and converting inputs (HA §7.12, §7.13) --------------------------------------------


def _finite(raw: Any) -> float | None:
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def read_temperature(state: State | None, role: fr.Role) -> float | None:
    """A temperature in °C converted from the state's own unit, if plausible for its role."""
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    if state.entity_id.startswith("weather."):  # also works for recorder LazyState rows
        raw, unit = state.attributes.get(ATTR_TEMPERATURE), state.attributes.get("temperature_unit")
    else:
        raw, unit = state.state, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if unit not in TemperatureConverter.VALID_UNITS:
        return None  # wrong or missing unit: never read a number without its unit
    v = _finite(raw)
    if v is None:
        return None
    return fr.plausible(TemperatureConverter.convert(v, unit, UnitOfTemperature.CELSIUS), role)


def read_percentage(state: State | None, offset: float = 0.0) -> float | None:
    """A relative humidity (or moisture content) in %, 0-100, with an optional RH offset
    applied after the plausibility check and clamped to 0-100 (O-29)."""
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    if state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) != PERCENTAGE:
        return None
    v = fr.plausible(_finite(state.state), fr.Role.RH)
    if v is None:
        return None
    lo, hi = c.RH_PLAUSIBLE_PCT.value
    return min(max(v + offset, lo), hi)


def equipment_running(state: State | None) -> bool | None:
    """True running, False off, None unknown (EQUIPMENT_HEAT; unknown counts as running)."""
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    if state.domain == "climate":
        action = state.attributes.get("hvac_action")
        if action is not None:
            return action not in ("off", "idle")
        return state.state != "off"
    return state.state == STATE_ON


# --- Sources ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Source:
    """One linked entity in one role."""

    role: str
    entity_id: str
    space_id: str | None  # None: site source (outdoor)


@dataclass
class SpaceRuntime:
    """One space: configuration, persisted state and this session's results."""

    subentry: ConfigSubentry
    params: series.SpaceParams
    state: CoreSpaceState
    sources: dict[str, str]  # role → entity_id
    rh_offset: float
    stale_s: float
    frozen_s: float
    probe_movement_k: float
    air: HourAccumulator | None = None
    extras: dict[str, ScalarAccumulator] = field(default_factory=dict)
    trackers: dict[str, fr.InputTracker] = field(default_factory=dict)
    pending_air: dict[int, AirHour] = field(default_factory=dict)
    pending_extra: dict[str, dict[int, ScalarHour]] = field(default_factory=dict)
    result: series.HourResult | None = None  # last hour closed in this session
    live: series.LiveStatus | None = None
    statuses: dict[str, fr.Status] = field(default_factory=dict)
    duct_condensation: bool | None = None
    dew_point_rise_k: float | None = None
    room_above_id: str | None = None
    reference_space_id: str | None = None

    @property
    def subentry_id(self) -> str:
        return self.subentry.subentry_id

    @property
    def cfg(self) -> SpaceConfig:
        return self.params.cfg


def _effective(data: dict[str, Any], override: str, options: dict[str, Any], key: str, default: float) -> float:
    v = data.get(override)
    if v is not None:
        return float(v)
    return float(options.get(key, default))


def build_params(entry: ConfigEntry, data: dict[str, Any]) -> series.SpaceParams:
    """Effective SpaceParams for one space (internal units)."""
    t = data[CONF_SPACE_TYPE]
    room = t in ROOM_TYPES
    cfg = SpaceConfig(
        t,
        ground_contact=data.get(CONF_GROUND_CONTACT, "none") if room else "none",
        exterior_surface=data.get(CONF_EXTERIOR_SURFACE, "not_sure") if room else "no",
    )
    material = data.get(CONF_MATERIAL_CLASS, "sensitive")
    if data.get(CONF_SOILED):
        material = _SOILED_MAP.get(material, material)
    rating = None
    lo, hi = data.get(CONF_AIR_RATING_MIN), data.get(CONF_AIR_RATING_MAX)
    if lo is not None and hi is not None:
        rating = (float(lo), float(hi))
    site = entry.data
    opts = entry.options
    outdoor = site.get(CONF_OUTDOOR_TEMPERATURE)
    return series.SpaceParams(
        cfg=cfg,
        cls=CLASSES[material],
        k3=_K3[data.get(CONF_DECLINE_COEFFICIENT, DECLINE_COEFFICIENT_OPTIONS[0])],
        # The flow's default preset applies when a reconfigure made the room exterior-surface.
        design_f=_PRESET_F[data.get(CONF_SPOT_PRESET) or "open_exterior_wall"]
        if cfg.is_exterior_surface_room
        else None,
        joist_offset_k=float(data.get(CONF_JOIST_OFFSET, c.JOIST_OFFSET_K.value)),
        shifted_bands=data.get(CONF_BAND_SCHEME) == "shifted",
        crawl_type=data.get(CONF_CRAWL_TYPE),
        wall_covering=data.get(CONF_WALL_COVERING),
        near_equipment=bool(data.get(CONF_NEAR_EQUIPMENT, False)),
        equipment_entity_linked=data.get(CONF_EQUIPMENT_ENTITY) is not None,
        air_rating=rating,
        probe_configured=data.get(CONF_PROBE) is not None,
        outdoor_configured=outdoor is not None,
        outdoor_is_weather=outdoor is not None and outdoor.startswith("weather."),
        outdoor_rh_configured=site.get(CONF_OUTDOOR_HUMIDITY) is not None,
        calibration_night_only=bool(data.get(CONF_CALIBRATION_NIGHT_ONLY, True)),
        tol_t_k=float(
            _effective(data, CONF_TOLERANCE_T_OVERRIDE, {**site, **opts}, CONF_TOLERANCE_T, c.TOLERANCE_T_K.value)
        ),
        tol_rh_pct=float(
            _effective(data, CONF_TOLERANCE_RH_OVERRIDE, {**site, **opts}, CONF_TOLERANCE_RH, c.TOLERANCE_RH_PCT.value)
        ),
    )


def hash_members(entry: ConfigEntry, data: dict[str, Any], p: series.SpaceParams, rt: SpaceRuntime) -> dict[str, Any]:
    """The param_hash member list (Math §M.13), each as its effective value in internal units;
    a field that does not apply to the space is None."""
    cfg = p.cfg
    room = cfg.is_room_like
    uses_tg = cfg.is_ground_coupled
    return {
        "material_class": p.cls.key,
        "k3": p.k3,
        "spot_preset": data.get(CONF_SPOT_PRESET) if cfg.is_exterior_surface_room else None,
        "calibrated_f": data.get(CONF_CALIBRATED_F) if cfg.is_exterior_surface_room else None,
        "tg_entered": entry.data.get(CONF_GROUND_REFERENCE) if uses_tg else None,
        "exterior_surface": cfg.exterior_surface if room else None,
        "ground_contact": cfg.ground_contact if room else None,
        "joist_offset": p.joist_offset_k if cfg.space_type == "crawl_space" else None,
        "room_above": data.get(CONF_ROOM_ABOVE) if cfg.space_type == "crawl_space" else None,
        "rh_offset": rt.rh_offset,
        "air_temperature": data.get(CONF_AIR_TEMPERATURE),
        "air_humidity": data.get(CONF_AIR_HUMIDITY),
        "probe": data.get(CONF_PROBE),
        "outdoor_temperature": entry.data.get(CONF_OUTDOOR_TEMPERATURE) if cfg.needs_outdoor else None,
        "stale_sensor_s": rt.stale_s,
        "stale_outdoor_s": _effective(
            data, CONF_STALE_OUTDOOR_OVERRIDE, dict(entry.options), OPT_STALE_OUTDOOR, c.STALE_OUTDOOR_S.value
        ),
        "frozen_s": rt.frozen_s,
        "probe_frozen_movement_k": rt.probe_movement_k,
    }


# --- The coordinator ----------------------------------------------------------------------------


class HygriskCoordinator:
    """Runs one site entry: its spaces, Store, listeners and heartbeat."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.store = HygriskStore(
            hass, 1, STORE_KEY.format(entry_id=entry.entry_id), minor_version=1, atomic_writes=True
        )
        self.lock = asyncio.Lock()
        self.store_unreadable: str | None = None  # None, "unreadable" or "newer"
        self.site = SiteState()
        self.spaces: dict[str, SpaceRuntime] = {}
        self.site_hour: series.SiteHour | None = None
        self.site_trackers: dict[str, fr.InputTracker] = {}
        self.out_t: ScalarAccumulator | None = None
        self.out_pair: HourAccumulator | None = None
        self.pending_out_t: dict[int, ScalarHour] = {}
        self.pending_out_pair: dict[int, AirHour] = {}
        self.outdoor_status: fr.Status | None = None
        opts = entry.options
        self.stale_outdoor_s = float(opts.get(OPT_STALE_OUTDOOR, c.STALE_OUTDOOR_S.value))
        self.frozen_s = float(opts.get(OPT_FROZEN, c.FROZEN_LIMIT_S.value))
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._by_entity: dict[str, list[Source]] = {}
        self._loaded_spaces: dict[str, CoreSpaceState] = {}
        self._fault_since: dict[str, float] = {}
        self.restart_stop: float | None = None  # last HA stop when this setup follows a restart
        self.backfilling = False
        self._buffered: list[Event[EventStateChangedData]] = []
        self._new_spaces: list[str] = []
        self.backfill_report: Any = None
        self._outdoor_td: float | None = None
        self._outdoor_to: float | None = None

    # --- setup and teardown --------------------------------------------------------------
    @property
    def tg_entered(self) -> float | None:
        v = self.entry.data.get(CONF_GROUND_REFERENCE)
        return None if v is None else float(v)

    @property
    def outdoor_entity(self) -> str | None:
        return self.entry.data.get(CONF_OUTDOOR_TEMPERATURE)

    @property
    def outdoor_humidity_entity(self) -> str | None:
        return self.entry.data.get(CONF_OUTDOOR_HUMIDITY)

    def started_at(self, now: float) -> float:
        """When HA started this run (rule 2). Set by the started event; if the entry is set up
        while HA is already running and the event was not seen, ``now`` (fail-safe)."""
        data = self.hass.data.setdefault(DOMAIN, {})
        if DATA_STARTED_AT not in data and self.hass.state is CoreState.running:
            data[DATA_STARTED_AT] = now
        return data.get(DATA_STARTED_AT, math.inf)

    async def async_setup(self) -> None:
        now = dt_util.utcnow().timestamp()
        await self._async_load_store()
        for sub in self.entry.subentries.values():
            if sub.subentry_type == SUBENTRY_SPACE:
                self.spaces[sub.subentry_id] = self._build_space(sub, now)
        titles = {s.subentry.title: sid for sid, s in self.spaces.items()}
        for rt in self.spaces.values():
            rt.room_above_id = self._resolve_space(rt.subentry.data.get(CONF_ROOM_ABOVE), titles)
            rt.reference_space_id = self._resolve_space(rt.subentry.data.get(CONF_REFERENCE_SPACE), titles)
        self._setup_site_inputs(now)
        restarted = self.hass.state is not CoreState.running
        if restarted and self.store_unreadable is None:
            # A fresh HA run: cut every hold at the last stop (O-33 interim: else the last save).
            self.restart_stop = self.site.saved_at
            if self.restart_stop is not None:
                self._stop_all(self.restart_stop)
        self._index_sources()
        if self.store_unreadable is None and history.recorder_loaded(self.hass):
            # The replay feeds the accumulators from the recorder up to now; until it is done,
            # startup reads update trackers only and live events are buffered (HA §7.15 step 4).
            self.backfilling = True
        elif not restarted and self.store_unreadable is None and self.site.saved_at is not None:
            # Reloaded without a recorder: reports missed while unloaded cannot be replayed, so
            # the unload is a stop (D-11: never carry values forward). A value whose state has
            # not changed since then still holds through its current report (startup read).
            self._stop_all(self.site.saved_at)
        self._startup_read(now)
        self._unsubs.append(
            async_track_state_change_event(self.hass, list(self._by_entity), self._async_on_state_event)
        )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._async_heartbeat, timedelta(seconds=c.HEARTBEAT_S.value))
        )
        if self.hass.state is not CoreState.running:
            self._unsubs.append(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._async_on_started))
        elif self.backfilling:
            self.entry.async_create_background_task(self.hass, self._async_run_history(), "hygrisk_history")
        self._refresh_live(now)

    @staticmethod
    def _resolve_space(value: str | None, titles: dict[str, str]) -> str | None:
        if value is None:
            return None
        return titles.get(value, value)

    async def async_shutdown(self, stopping: bool) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self.store_unreadable is not None:
            return  # never write a Store that could not be read
        async with self.lock:
            now = dt_util.utcnow().timestamp()
            self._close_hours(now)
            if stopping:
                self._stop_all(now)
                for rt in self.spaces.values():
                    rt.state.last_stop_ts = now
            await self._async_save(now)

    async def _async_on_started(self, _event: Event) -> None:
        self.hass.data.setdefault(DOMAIN, {})[DATA_STARTED_AT] = dt_util.utcnow().timestamp()
        if self.backfilling:
            self.entry.async_create_background_task(self.hass, self._async_run_history(), "hygrisk_history")

    async def _async_run_history(self) -> None:
        """Warm-up (opt-in, new spaces) then backfill, under the lock; then go live."""
        async with self.lock:
            now = dt_util.utcnow().timestamp()
            try:
                if self.entry.options.get(OPT_WARMUP) and self._new_spaces:
                    await history.async_warmup(self, self._new_spaces, now)
                self.backfill_report = await history.async_backfill(self, now)
            except Exception:  # never block live processing on a recorder problem
                _LOGGER.exception("Homedial Mold Risk history replay failed for %s", self.entry.title)
            finally:
                self.backfilling = False
                buffered, self._buffered = self._buffered, []
                for event in buffered:
                    self._apply_event(event)
                self._close_hours(now)
                self._refresh_live(now)
                await self._async_save(now)
        self._notify()

    # --- Store ----------------------------------------------------------------------------
    async def _async_load_store(self) -> None:
        exists = await self.hass.async_add_executor_job(os.path.exists, self.store.path)
        try:
            raw = await self.store.async_load()
        except (StoreFromNewerVersion, _HaNewerStore):
            self._mark_unreadable("newer")
            return
        except Exception:  # any read failure: never overwrite (canonical §H)
            _LOGGER.exception("Homedial Mold Risk Store for %s could not be read", self.entry.title)
            self._mark_unreadable("unreadable")
            return
        if raw is None:
            if exists:
                self._mark_unreadable("unreadable")  # HA renamed a corrupt file (O-48)
            return
        try:
            self.site = SiteState.from_dict(raw.get("site"))
            self._loaded_spaces = {sid: CoreSpaceState.from_dict(d) for sid, d in (raw.get("spaces") or {}).items()}
        except (StoreUnreadable, AttributeError) as err:
            newer = isinstance(raw.get("site"), dict) and raw["site"].get("schema_version", 0) > 1
            _LOGGER.error("Homedial Mold Risk Store for %s refused: %s", self.entry.title, err)
            self._mark_unreadable("newer" if newer else "unreadable")

    def _mark_unreadable(self, kind: str) -> None:
        self.store_unreadable = kind
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_STORE_UNREADABLE.format(entry_id=self.entry.entry_id),
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="store_unreadable_newer" if kind == "newer" else "store_unreadable",
            translation_placeholders={"site": self.entry.title},
            data={"entry_id": self.entry.entry_id},
        )

    async def async_start_from_zero(self) -> None:
        """Repairs fix for an unreadable Store: start every series again from zero. The old
        file stays untouched on disk (HA renamed a corrupt one; a newer one is replaced only
        now, after the user confirmed)."""
        async with self.lock:
            now = dt_util.utcnow().timestamp()
            self.store_unreadable = None
            self.site = SiteState()
            current = hour_index(now)
            for sid, rt in list(self.spaces.items()):
                st = CoreSpaceState(first_hour=current)
                st.flag_state["history_broken_restart"] = True
                rt.state = st
                rt.air = None
                rt.extras = {}
                rt.result = None
                self._init_space_accumulators(rt, now)
                self.spaces[sid] = rt
            self._setup_site_inputs(now)
            self._startup_read(now)
            await self._async_save(now)
        ir.async_delete_issue(self.hass, DOMAIN, ISSUE_STORE_UNREADABLE.format(entry_id=self.entry.entry_id))
        self._refresh_live(now)
        self._notify()

    async def _async_save(self, now: float) -> None:
        if self.store_unreadable is not None:
            return
        self.site.saved_at = now
        if self.out_t is not None:
            self.site.accumulators["outdoor_t"] = self.out_t.to_dict()
        if self.out_pair is not None:
            self.site.accumulators["outdoor_pair"] = self.out_pair.to_dict()
        self.site.input_trackers = {k: t.to_dict() for k, t in self.site_trackers.items()}
        spaces: dict[str, Any] = {}
        for sid, rt in self.spaces.items():
            st = rt.state
            if rt.air is not None:
                st.put_accumulator(rt.air)
            st.extra_accumulators = {k: a.to_dict() for k, a in rt.extras.items()}
            st.input_trackers = {k: t.to_dict() for k, t in rt.trackers.items()}
            spaces[sid] = st.to_dict()
        await self.store.async_save({"site": self.site.to_dict(), "spaces": spaces})

    # --- building the runtime ---------------------------------------------------------------
    def _build_space(self, sub: ConfigSubentry, now: float) -> SpaceRuntime:
        data = dict(sub.data)
        opts = dict(self.entry.options)
        st = self._loaded_spaces.get(sub.subentry_id)
        if st is None:
            st = CoreSpaceState()
            self._new_spaces.append(sub.subentry_id)  # first setup of this space (warm-up)
        sources = {
            AIR_T: data[CONF_AIR_TEMPERATURE],
            AIR_RH: data[CONF_AIR_HUMIDITY],
        }
        for role, key in ((PROBE, CONF_PROBE), (DUCT_PROBE, CONF_DUCT_PROBE), (WOOD_MC, CONF_WOOD_MC)):
            if data.get(key):
                sources[role] = data[key]
        if data.get(CONF_EQUIPMENT_ENTITY):
            sources[EQUIPMENT] = data[CONF_EQUIPMENT_ENTITY]
        params = build_params(self.entry, data)
        rt = SpaceRuntime(
            subentry=sub,
            params=params,
            state=st,
            sources=sources,
            rh_offset=float(data.get(CONF_RH_OFFSET, c.RH_OFFSET_PCT.value)),
            stale_s=_effective(data, CONF_STALE_SENSOR_OVERRIDE, opts, OPT_STALE_SENSOR, c.STALE_SENSOR_S.value),
            frozen_s=_effective(data, CONF_FROZEN_OVERRIDE, opts, OPT_FROZEN, c.FROZEN_LIMIT_S.value),
            probe_movement_k=_effective(
                data,
                CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE,
                opts,
                OPT_PROBE_FROZEN_MOVEMENT,
                c.PROBE_FROZEN_MOVEMENT_K.value,
            ),
        )
        rt.trackers = {role: fr.InputTracker.from_dict(st.input_trackers.get(role)) for role in sources}
        self._init_space_accumulators(rt, now)
        if self.store_unreadable is None:
            self._apply_calibration_option(rt, data, now)
            new_hash = param_hash(hash_members(self.entry, data, params, rt))
            if st.param_hash and st.param_hash != new_hash:
                st.flag_state["params_changed"] = True  # keep M (D-11)
            st.param_hash = new_hash
        return rt

    def _apply_calibration_option(self, rt: SpaceRuntime, data: dict[str, Any], now: float) -> None:
        """A user-entered f replaces the persisted record; clear_calibration removes it (§P)."""
        st = rt.state
        if not rt.cfg.is_exterior_surface_room:
            return
        request = data.get(CONF_CLEAR_CALIBRATION)
        if isinstance(request, str) and st.flag_state.get("clear_applied") != request:
            st.calibrated_f_record = {}
            st.flag_state.pop("user_f", None)
            st.flag_state["clear_applied"] = request
        user_f = data.get(CONF_CALIBRATED_F)
        if user_f is not None and st.flag_state.get("user_f") != user_f:
            st.calibrated_f_record = {
                "f": float(user_f),
                "date": hour_index(now) // c.HOURS_PER_DAY.value,
                "n_hours": None,
                "route": "user",
            }
            st.flag_state["user_f"] = user_f

    def _init_space_accumulators(self, rt: SpaceRuntime, now: float) -> None:
        start = hour_start(hour_index(now))
        st = rt.state
        acc = st.get_accumulator()
        rt.air = acc if acc is not None else HourAccumulator(hour_start=start, stale_s=rt.stale_s)
        rt.air.stale_s = rt.stale_s
        for role in (PROBE, DUCT_PROBE):
            if role in rt.sources:
                saved = st.extra_accumulators.get(role)
                acc_x = ScalarAccumulator.from_dict(saved) if saved else ScalarAccumulator(start, rt.stale_s)
                acc_x.stale_s = rt.stale_s
                rt.extras[role] = acc_x
                rt.pending_extra.setdefault(role, {})
        rt.trackers = rt.trackers or {
            role: fr.InputTracker.from_dict(st.input_trackers.get(role)) for role in rt.sources
        }

    def _setup_site_inputs(self, now: float) -> None:
        start = hour_start(hour_index(now))
        accs = self.site.accumulators
        if self.outdoor_entity is not None:
            saved = accs.get("outdoor_t")
            self.out_t = ScalarAccumulator.from_dict(saved) if saved else ScalarAccumulator(start, self.stale_outdoor_s)
            self.out_t.stale_s = self.stale_outdoor_s
            self.site_trackers[OUTDOOR_T] = fr.InputTracker.from_dict(self.site.input_trackers.get(OUTDOOR_T))
            if self.outdoor_humidity_entity is not None:
                saved = accs.get("outdoor_pair")
                self.out_pair = (
                    HourAccumulator.from_dict(saved) if saved else HourAccumulator(start, self.stale_outdoor_s)
                )
                self.out_pair.stale_s = self.stale_outdoor_s
                self.site_trackers[OUTDOOR_RH] = fr.InputTracker.from_dict(self.site.input_trackers.get(OUTDOOR_RH))

    def _index_sources(self) -> None:
        self._by_entity.clear()
        for sid, rt in self.spaces.items():
            for role, entity_id in rt.sources.items():
                self._by_entity.setdefault(entity_id, []).append(Source(role, entity_id, sid))
        if self.outdoor_entity is not None:
            self._by_entity.setdefault(self.outdoor_entity, []).append(Source(OUTDOOR_T, self.outdoor_entity, None))
        if self.outdoor_humidity_entity is not None:
            ent = self.outdoor_humidity_entity
            self._by_entity.setdefault(ent, []).append(Source(OUTDOOR_RH, ent, None))

    def _stop_all(self, ts: float) -> None:
        """HA stop: integrate to the stop time, then drop every held value (Math §M.8)."""
        for rt in self.spaces.values():
            if rt.air is not None:
                self._collect_air(rt, rt.air.stop(ts))
            for role, acc in rt.extras.items():
                self._collect_extra(rt, role, acc.stop(ts))
        if self.out_t is not None:
            self._collect_out_t(self.out_t.stop(ts))
        if self.out_pair is not None:
            self._collect_out_pair(self.out_pair.stop(ts))

    # --- reading a source --------------------------------------------------------------------
    def _convert(self, src: Source, state: State | None) -> float | None:
        role = src.role
        if role == OUTDOOR_T:
            return read_temperature(state, fr.Role.OUTDOOR_T)
        if role == OUTDOOR_RH:
            return read_percentage(state)
        rt = self.spaces[src.space_id]
        if role == AIR_T:
            return read_temperature(state, fr.Role.AIR_T)
        if role == AIR_RH:
            return read_percentage(state, rt.rh_offset)
        if role in (PROBE, DUCT_PROBE):
            return read_temperature(state, fr.Role.PROBE_T)
        if role == WOOD_MC:
            return read_percentage(state)
        return None

    def _tracker(self, src: Source) -> fr.InputTracker | None:
        if src.space_id is None:
            return self.site_trackers.get(src.role)
        return self.spaces[src.space_id].trackers.get(src.role)

    def _report(self, src: Source, ts: float, value: float | None) -> None:
        """Feed one report into the accumulator that uses this role."""
        if src.space_id is None:
            if src.role == OUTDOOR_T and self.out_t is not None:
                self._collect_out_t(self.out_t.report(ts, value))
                if self.out_pair is not None:
                    self._collect_out_pair(self.out_pair.report("T", ts, value))
            elif src.role == OUTDOOR_RH and self.out_pair is not None:
                self._collect_out_pair(self.out_pair.report("RH", ts, value))
            return
        rt = self.spaces[src.space_id]
        if src.role == AIR_T and rt.air is not None:
            self._collect_air(rt, rt.air.report("T", ts, value))
        elif src.role == AIR_RH and rt.air is not None:
            self._collect_air(rt, rt.air.report("RH", ts, value))
        elif src.role in rt.extras:
            self._collect_extra(rt, src.role, rt.extras[src.role].report(ts, value))

    def _update_frozen(self, src: Source, now: float) -> None:
        """Set the frozen onset of the accumulator fed by this role (D-10; canonical §F)."""
        if src.space_id is None:
            t = self.site_trackers.get(OUTDOOR_T)
            if src.role == OUTDOOR_T and self.out_t is not None and t is not None and self._outdoor_is_weather:
                until = fr.single_frozen_from(t.last_value_change, self.frozen_s)
                self._collect_out_t(self.out_t.set_until(now, until))
            return
        rt = self.spaces[src.space_id]
        if src.role in (AIR_T, AIR_RH) and rt.air is not None:
            until = fr.air_frozen_from(
                rt.trackers[AIR_T].last_value_change, rt.trackers[AIR_RH].last_value_change, rt.frozen_s
            )
            self._collect_air(rt, rt.air.set_until(now, until))

    @property
    def _outdoor_is_weather(self) -> bool:
        return self.outdoor_entity is not None and self.outdoor_entity.startswith("weather.")

    @callback
    def _async_on_state_event(self, event: Event[EventStateChangedData]) -> None:
        """Rule 1 (after HA started) or rule 3 (during startup). No I/O."""
        if self.store_unreadable is not None:
            return
        if self.backfilling:
            self._buffered.append(event)
            return
        self._apply_event(event)

    def _apply_event(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        new_state = event.data["new_state"]
        ts = event.time_fired_timestamp
        started = ts >= self.started_at(ts)
        for src in self._by_entity.get(entity_id, ()):
            if src.role == EQUIPMENT:
                continue
            value = self._convert(src, new_state)
            tracker = self._tracker(src)
            if tracker is None:
                continue
            if not started:
                tracker.on_startup_read(ts, value)
                continue
            tracker.on_report(ts, value)  # any update is a report; only a new value is a change
            self._report(src, ts, value)
            self._update_frozen(src, ts)

    def _startup_read(self, now: float) -> None:
        """Read every source once at setup: rule 3 during startup, rule 2 when HA is running."""
        started_at = self.started_at(now)
        for entity_id, sources in self._by_entity.items():
            state = self.hass.states.get(entity_id)
            for src in sources:
                if src.role == EQUIPMENT:
                    continue
                tracker = self._tracker(src)
                if tracker is None or state is None:
                    continue
                value = self._convert(src, state)
                if tracker.last_value is None and tracker.last_value_change is None and value is not None:
                    tracker.seed(value, state.last_changed_timestamp)  # rule 4: first setup
                elif self.hass.state is CoreState.running and state.last_changed_timestamp >= started_at:
                    tracker.on_startup_read(state.last_changed_timestamp, value)
                else:
                    tracker.on_startup_read(now, value)
                if self.backfilling:
                    continue  # the recorder replay reports these values at their own times
                if self.hass.state is CoreState.running and tracker.on_unchanged_report(
                    state.last_reported_timestamp, started_at
                ):
                    self._report(src, state.last_reported_timestamp, value)
                self._update_frozen(src, now)

    # --- heartbeat and hour close ------------------------------------------------------------
    async def _async_heartbeat(self, now_dt: datetime) -> None:
        if self.store_unreadable is not None:
            return
        if self.backfilling:
            self._refresh_live(now_dt.timestamp())
            self._notify()
            return
        async with self.lock:
            now = now_dt.timestamp()
            self._heartbeat_reports(now)
            closed_any = self._close_hours(now)
            self._refresh_live(now)
            self._sync_input_issues(now)
            for rt in self.spaces.values():
                self._sync_calibration_issue(rt)
            if closed_any:
                await self._async_save(now)
        self._notify()

    def _heartbeat_reports(self, now: float) -> None:
        """Rule 2: unchanged reports seen through State.last_reported (no state_reported)."""
        started_at = self.started_at(now)
        for entity_id, sources in self._by_entity.items():
            state = self.hass.states.get(entity_id)
            if state is None:
                continue
            for src in sources:
                tracker = self._tracker(src)
                if tracker is None:
                    continue
                if tracker.on_unchanged_report(state.last_reported_timestamp, started_at):
                    self._report(src, state.last_reported_timestamp, self._convert(src, state))

    def _collect_air(self, rt: SpaceRuntime, hours: list[AirHour]) -> None:
        for h in hours:
            rt.pending_air[hour_index(h.hour_start)] = h

    def _collect_extra(self, rt: SpaceRuntime, role: str, hours: list[ScalarHour]) -> None:
        for h in hours:
            rt.pending_extra.setdefault(role, {})[hour_index(h.hour_start)] = h

    def _collect_out_t(self, hours: list[ScalarHour]) -> None:
        for h in hours:
            self.pending_out_t[hour_index(h.hour_start)] = h

    def _collect_out_pair(self, hours: list[AirHour]) -> None:
        for h in hours:
            self.pending_out_pair[hour_index(h.hour_start)] = h

    def _advance_all(self, now: float) -> None:
        for rt in self.spaces.values():
            if rt.air is not None:
                self._collect_air(rt, rt.air.advance(now))
            for role, acc in rt.extras.items():
                self._collect_extra(rt, role, acc.advance(now))
        if self.out_t is not None:
            self._collect_out_t(self.out_t.advance(now))
        if self.out_pair is not None:
            self._collect_out_pair(self.out_pair.advance(now))

    def _close_hours(self, now: float) -> bool:
        """Close every completed UTC hour: site first, then each space (room above first)."""
        self._advance_all(now)
        hours = set(self.pending_out_t) | set(self.pending_out_pair)
        for rt in self.spaces.values():
            hours |= set(rt.pending_air)
        if not hours:
            return False
        statuses = self._statuses(now)
        sun_below = self._sun_below_horizon()
        for h in sorted(hours):
            self._close_site_hour(h)
            order = sorted(self.spaces.values(), key=lambda r: r.cfg.space_type == "crawl_space")
            for rt in order:
                self._close_space_hour(rt, h, statuses[rt.subentry_id], sun_below)
        return True

    def _close_site_hour(self, h: int) -> None:
        out_t = self.pending_out_t.pop(h, None)
        to = out_t.mean if out_t is not None and out_t.valid else None
        qualifying = [rt for rt in self.spaces.values() if rt.cfg.is_room_like and rt.cfg.ground_contact == "none"]
        pool = qualifying or list(self.spaces.values())
        tis = [a.t_mean for rt in pool if (a := rt.pending_air.get(h)) is not None and a.valid]
        res = series.site_close_hour(self.site, h, to, t_ref(tis), self.tg_entered)
        if res is not None:
            self.site_hour = res
        pair = self.pending_out_pair.pop(h, None)
        ok = pair is not None and pair.valid and pair.e_mean is not None
        self._outdoor_td = dew_point(pair.e_mean) if ok else None
        self._outdoor_to = to

    def _close_space_hour(
        self, rt: SpaceRuntime, h: int, roles: dict[str, frozenset[str]], sun_below: bool | None
    ) -> None:
        if self.store_unreadable is not None:
            return
        air = rt.pending_air.pop(h, None)
        probe = rt.pending_extra.get(PROBE, {}).pop(h, None)
        duct = rt.pending_extra.get(DUCT_PROBE, {}).pop(h, None)
        sh = self.site_hour if self.site_hour is not None and self.site_hour.hour == h else None
        above = None
        if rt.room_above_id is not None and rt.room_above_id in self.spaces:
            ring = self.spaces[rt.room_above_id].state.ring
            if ring and ring[-1]["hour"] == h and ring[-1]["valid_bits"]:
                above = ring[-1]["ti"]
        equipment = None
        if EQUIPMENT in rt.sources:
            equipment = equipment_running(self.hass.states.get(rt.sources[EQUIPMENT]))
        valid = air is not None and air.valid
        inp = series.HourInputs(
            hour=h,
            air_valid=valid,
            ti=air.t_mean if valid else None,
            e=air.e_mean if valid else None,
            probe_ts=probe.mean if probe is not None and probe.valid else None,
            to=self._outdoor_to if sh is not None else None,
            to24=sh.to24 if sh is not None else None,
            tg=sh.tg if sh is not None else series.tg_in_use(self.site, self.tg_entered)[0],
            ti_above=above,
            outdoor_td=self._outdoor_td if sh is not None else None,
            sun_below_horizon=sun_below,
            stale_roles=roles["stale"],
            frozen_roles=roles["frozen"],
            invalid_roles=roles["invalid"],
            missing_entity_roles=roles["missing"],
            equipment_entity_running=equipment,
            near_grade_colder_on=sh.near_grade_colder_on if sh is not None else self.site.near_grade_on,
            warmup_skipped=bool(rt.state.flag_state.get("warmup_skipped"))
            and history_short(h, rt.state.first_hour if rt.state.first_hour is not None else h),
        )
        res = series.advance_hour(rt.state, inp, rt.params)
        if res is None:
            return
        rt.result = res
        rt.state.outputs = series.seed_outputs(res)
        rt.duct_condensation = None
        if duct is not None and duct.valid and res.dew_point is not None:
            rt.duct_condensation = duct.mean <= res.dew_point
        self._update_probe_frozen(rt, h)

    def _update_probe_frozen(self, rt: SpaceRuntime, h: int) -> None:
        """Canonical §F at each hour close: a non-changing probe is frozen only when the space
        air T or To moved by more than ``probe_frozen_movement`` over the frozen window."""
        window = max(1, math.ceil(rt.frozen_s / c.HOUR_S.value))
        air_range = series.window_range([r.get("ti") for r in rt.state.ring[-window:]])
        to_range = series.window_range([v for _, v in self.site.to_ring[-window:]])
        moved = any(r is not None and r > rt.probe_movement_k for r in (air_range, to_range))
        now = hour_start(h + 1)
        for role in (PROBE, DUCT_PROBE):
            tracker, acc = rt.trackers.get(role), rt.extras.get(role)
            if tracker is None or acc is None:
                continue
            until = fr.single_frozen_from(tracker.last_value_change, rt.frozen_s) if moved else None
            self._collect_extra(rt, role, acc.set_until(max(now, acc.cursor), until))
        rt.state.flag_state["probe_moved"] = moved

    def _sun_below_horizon(self) -> bool | None:
        """HA's sun entity, found by domain (no entity_id is built); None when absent."""
        suns = self.hass.states.async_all("sun")
        if not suns:
            return None
        return suns[0].state == "below_horizon"

    # --- freshness status now -------------------------------------------------------------------
    def _role_status(
        self, tracker: fr.InputTracker | None, entity_id: str, now: float, stale_s: float, frozen_from: float | None
    ) -> fr.Status | None:
        state = self.hass.states.get(entity_id)
        if state is None:
            return None  # missing entity (Repairs; counts as invalid for data_problem)
        if tracker is None:
            return fr.Status.INVALID
        return fr.status(now, tracker, self._current_valid(entity_id), stale_s, frozen_from)

    def _current_valid(self, entity_id: str) -> bool:
        state = self.hass.states.get(entity_id)
        return any(self._convert(src, state) is not None for src in self._by_entity.get(entity_id, ()))

    def _statuses(self, now: float) -> dict[str, dict[str, frozenset[str]]]:
        out: dict[str, dict[str, frozenset[str]]] = {}
        outdoor: dict[str, fr.Status | None] = {}
        if self.outdoor_entity is not None:
            t = self.site_trackers.get(OUTDOOR_T)
            frozen = (
                fr.single_frozen_from(t.last_value_change, self.frozen_s)
                if t is not None and self._outdoor_is_weather
                else None
            )
            outdoor[OUTDOOR_T] = self._role_status(t, self.outdoor_entity, now, self.stale_outdoor_s, frozen)
        if self.outdoor_humidity_entity is not None:
            outdoor[OUTDOOR_RH] = self._role_status(
                self.site_trackers.get(OUTDOOR_RH), self.outdoor_humidity_entity, now, self.stale_outdoor_s, None
            )
        self.outdoor_status = outdoor.get(OUTDOOR_T)
        for sid, rt in self.spaces.items():
            st: dict[str, fr.Status | None] = {}
            air_frozen = fr.air_frozen_from(
                rt.trackers[AIR_T].last_value_change, rt.trackers[AIR_RH].last_value_change, rt.frozen_s
            )
            for role in (AIR_T, AIR_RH):
                st[role] = self._role_status(rt.trackers[role], rt.sources[role], now, rt.stale_s, air_frozen)
            if PROBE in rt.sources:
                t = rt.trackers[PROBE]
                frozen = (
                    fr.single_frozen_from(t.last_value_change, rt.frozen_s)
                    if rt.state.flag_state.get("probe_moved")
                    else None
                )
                st[PROBE] = self._role_status(t, rt.sources[PROBE], now, rt.stale_s, frozen)
            if rt.cfg.needs_outdoor:
                st.update(outdoor)
            rt.statuses = {k: v for k, v in st.items() if v is not None}
            out[sid] = {
                "stale": frozenset(k for k, v in st.items() if v is fr.Status.STALE),
                "frozen": frozenset(k for k, v in st.items() if v is fr.Status.FROZEN),
                "invalid": frozenset(k for k, v in st.items() if v is fr.Status.INVALID),
                "missing": frozenset(k for k, v in st.items() if v is None),
            }
        return out

    def _refresh_live(self, now: float) -> None:
        if self.store_unreadable is not None:
            return
        statuses = self._statuses(now)
        for sid, rt in self.spaces.items():
            roles = statuses[sid]
            if rt.result is not None:
                base, af, eq = rt.result.flags, rt.result.advice_facts, rt.result.equipment_driven
            else:
                out = rt.state.outputs
                base = frozenset(out.get("flags") or ())
                af = series.seeded_advice_facts(rt.params, out)
                eq = bool(out.get("equipment_driven"))
            rt.live = series.live_status(
                rt.params, base, af, eq, roles["stale"], roles["frozen"], roles["invalid"], roles["missing"]
            )
            self._dew_point_rise(rt)

    def _dew_point_rise(self, rt: SpaceRuntime) -> None:
        rt.dew_point_rise_k = None
        ref = self.spaces.get(rt.reference_space_id) if rt.reference_space_id else None
        if ref is None or rt.result is None or ref.result is None or rt.result.hour != ref.result.hour:
            return
        if rt.result.dew_point is not None and ref.result.dew_point is not None:
            rt.dew_point_rise_k = rt.result.dew_point - ref.result.dew_point

    # --- listeners for entities ------------------------------------------------------------------
    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        @callback
        def remove() -> None:
            if update in self._listeners:
                self._listeners.remove(update)

        return remove

    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    # --- reset (canonical §I; confirmation happens upstream) -------------------------------------
    async def async_reset(self, subentry_id: str, message: str) -> None:
        """Reset every series of one space to M = 0, τ = 0 (no per-series reset)."""
        rt = self.spaces[subentry_id]
        async with self.lock:
            now = dt_util.utcnow().timestamp()
            rt.state.reset_all_series(hour_index(now))
            rt.result = None
            m0 = c.M_INITIAL.value
            rt.state.outputs = {"index": m0, "index_series": None, "index_room_air": m0, "index_cautious": m0}
            await self._async_save(now)
            self._refresh_live(now)
        async_log_entry(self.hass, rt.subentry.title, message, DOMAIN)
        self._notify()

    # --- actions (HA §7.16) ------------------------------------------------------------------------
    async def async_recompute(self, subentry_id: str) -> series.RecomputeResult:
        """Replay the stored ring with the current parameters. Never run automatically."""
        rt = self.spaces[subentry_id]
        async with self.lock:
            now = dt_util.utcnow().timestamp()
            above = None
            if rt.room_above_id is not None and rt.room_above_id in self.spaces:
                ring = self.spaces[rt.room_above_id].state.ring
                above = {r["hour"]: r["ti"] for r in ring if r["valid_bits"] and r["ti"] is not None}
            tg = series.tg_in_use(self.site, self.tg_entered)[0]
            res = series.recompute(rt.state, rt.params, tg, above, hour_index(now))
            if res.last is not None:
                rt.result = res.last
                rt.state.outputs = series.seed_outputs(res.last)
            await self._async_save(now)
            self._refresh_live(now)
        async_log_entry(self.hass, rt.subentry.title, RECOMPUTE_TEXT, DOMAIN)
        self._notify()
        return res

    async def async_record_reading(self, subentry_id: str, ts_c: float, at_ts: float, source: str) -> series.SpotResult:
        rt = self.spaces[subentry_id]
        async with self.lock:
            now = dt_util.utcnow().timestamp()
            res = series.record_spot_reading(rt.state, rt.params, ts_c, at_ts, source)
            if res.status == "ok":
                self._sync_calibration_issue(rt)
                await self._async_save(now)
        self._notify()
        return res

    # --- Repairs for inputs (HA §7.9) ------------------------------------------------------------
    def _sync_calibration_issue(self, rt: SpaceRuntime) -> None:
        issue_id = f"calibration_implausible_{rt.subentry_id}"
        if rt.state.flag_state.get("calibration_implausible"):
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="calibration_implausible",
                translation_placeholders={"space": rt.subentry.title},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _input_fault(self, src: Source) -> str | None:
        """'missing' (no state and no registry entry) or 'invalid_unit', else None."""
        state = self.hass.states.get(src.entity_id)
        if state is None:
            return "missing" if er.async_get(self.hass).async_get(src.entity_id) is None else None
        if state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return None
        if src.role in (AIR_RH, OUTDOOR_RH, WOOD_MC):
            ok = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) == PERCENTAGE
        elif src.role == EQUIPMENT:
            ok = True
        elif state.domain == "weather":
            ok = state.attributes.get("temperature_unit") in TemperatureConverter.VALID_UNITS
        else:
            ok = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) in TemperatureConverter.VALID_UNITS
        return None if ok else "invalid_unit"

    def _sync_input_issues(self, now: float) -> None:
        """Raise an issue when a fault lasts longer than the stale limit after HA started;
        delete it when the fault clears. data_problem reports the fault at once (HA §7.9)."""
        if now < self.started_at(now):
            return
        for entity_id, sources in self._by_entity.items():
            for src in sources:
                if src.space_id is None and src.role != OUTDOOR_T:
                    continue  # the site issues cover the outdoor temperature source (HA §7.9)
                fault = self._input_fault(src)
                if src.space_id is None:
                    prefix, limit = "outdoor_", self.stale_outdoor_s
                    suffix = self.entry.entry_id
                    placeholders = {"site": self.entry.title, "entity": entity_id}
                    data = {"entry_id": self.entry.entry_id, "role": src.role}
                else:
                    rt = self.spaces[src.space_id]
                    prefix, limit = "", rt.stale_s
                    suffix = f"{src.space_id}_{src.role}"
                    placeholders = {"space": rt.subentry.title, "entity": entity_id}
                    data = {"entry_id": self.entry.entry_id, "subentry_id": src.space_id, "role": src.role}
                for kind, key in (
                    ("missing", "entity_missing" if prefix == "" else "missing"),
                    ("invalid_unit", "invalid_unit"),
                ):
                    issue_id = f"{prefix}{key}_{suffix}"
                    if fault != kind:
                        if self._fault_since.pop(issue_id, None) is not None:
                            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
                        continue
                    since = self._fault_since.setdefault(issue_id, now)
                    if now - since > limit:
                        ir.async_create_issue(
                            self.hass,
                            DOMAIN,
                            issue_id,
                            is_fixable=True,
                            severity=ir.IssueSeverity.ERROR,
                            translation_key=f"{prefix}{key}",
                            translation_placeholders=placeholders,
                            data=data,
                        )
