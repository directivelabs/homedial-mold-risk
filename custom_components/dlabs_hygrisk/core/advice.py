"""Advice keys (spec HA §7.17 advice catalog; D-15; ledger C-51). No text here.

- At most 3 keys per space, in D-15 priority order 1-7, then the footer, which is always
  present and carries no evidence grade.
- An ``uncertain`` verdict yields exactly one ``measure_*`` key chosen by space type (H-22).
- "Bring in or exchange outdoor air" appears only in ``outdoor_air_drier``, shown only when
  outdoor Td < indoor Td (D-15).
- ``evidence_grade`` ∈ {field, lab, modeled, guidance, vendor} (C-51, US spelling).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import const as c
from .surface import SpaceConfig

FOOTER = "footer_disclaimer"

# D-15 priority groups, highest first (slots 1-7 of the HA §7.17 catalog). key -> grade.
PRIORITY_GROUPS: tuple[dict[str, str], ...] = (
    {
        "fix_air_sensor": "guidance",
        "fix_outdoor_source": "guidance",
        "fix_probe": "guidance",
        "add_outdoor_source": "modeled",
        "add_ground_reference": "modeled",
    },
    {"condensation_now": "modeled", "condensation_possible": "modeled"},
    {"inspect_high": "lab", "inspect_elevated": "lab"},
    {"watch_trend": "lab"},
    {"outdoor_air_adding_moisture": "field", "outdoor_air_drier": "modeled", "outdoor_air_not_drier": "modeled"},
    {
        "measure_cold_wall": "modeled",
        "measure_ground_surface": "field",
        "measure_rim": "guidance",
        "measure_roof_sheathing": "field",
        "measure_garage_surface": "modeled",
    },
    {"low_keep_monitoring": "lab"},
)
CATALOG: dict[str, tuple[int, str]] = {
    key: (slot, grade) for slot, group in enumerate(PRIORITY_GROUPS, start=1) for key, grade in group.items()
}
EVIDENCE_GRADES = ("field", "lab", "modeled", "guidance", "vendor")


@dataclass(frozen=True)
class AdviceFacts:
    cfg: SpaceConfig
    verdict: str  # low / watch / elevated / high / uncertain / unavailable
    air_problem: bool = False  # air T or RH stale, frozen or invalid
    outdoor_problem: bool = False  # configured outdoor source stale, frozen or invalid
    probe_problem: bool = False  # configured probe stale, frozen or invalid
    outdoor_missing: bool = False  # space needs outdoor T and none is configured
    ground_ref_missing: bool = False
    condensation_now: bool = False
    condensation_possible: bool = False
    vent_adding_moisture: bool = False
    outdoor_drier: bool | None = None  # None: no outdoor RH configured or not known this hour


def measure_key(cfg: SpaceConfig) -> str:
    """The one priority-6 key for an ``uncertain`` verdict (binding; H-22)."""
    if cfg.space_type == "crawl_space":
        return "measure_rim"
    if cfg.space_type == "attic":
        return "measure_roof_sheathing"
    if cfg.space_type == "garage":
        return "measure_garage_surface"
    if cfg.space_type == "below_grade" or cfg.is_ground_coupled:
        return "measure_ground_surface"
    return "measure_cold_wall"


def select(f: AdviceFacts) -> list[str]:
    """Advice keys in priority order (≤ ADVICE_MAX_KEYS), followed by the footer."""
    keys: list[str] = []
    if f.air_problem:
        keys.append("fix_air_sensor")
    if f.outdoor_problem:
        keys.append("fix_outdoor_source")
    if f.probe_problem:
        keys.append("fix_probe")
    if f.outdoor_missing:
        keys.append("add_outdoor_source")
    if f.ground_ref_missing:
        keys.append("add_ground_reference")
    if f.condensation_now:
        keys.append("condensation_now")
    elif f.condensation_possible:
        keys.append("condensation_possible")
    if f.verdict == "high":
        keys.append("inspect_high")
    elif f.verdict == "elevated":
        keys.append("inspect_elevated")
    elif f.verdict == "watch":
        keys.append("watch_trend")
    if f.vent_adding_moisture:
        keys.append("outdoor_air_adding_moisture")
    if f.outdoor_drier is True:
        keys.append("outdoor_air_drier")
    elif f.outdoor_drier is False:
        keys.append("outdoor_air_not_drier")
    if f.verdict == "uncertain":
        keys.append(measure_key(f.cfg))
    if f.verdict == "low":
        keys.append("low_keep_monitoring")
    keys.sort(key=lambda k: CATALOG[k][0])  # stable: keeps the order above within a priority
    return [*keys[: c.ADVICE_MAX_KEYS.value], FOOTER]


def evidence_grade(key: str) -> str | None:
    """Evidence grade of an advice key; the footer carries none (C-51)."""
    if key == FOOTER:
        return None
    return CATALOG[key][1]
