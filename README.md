# Homedial Mold Risk

> **Status: pre-release.** Not yet published through HACS. Surface estimates
> are unvalidated: version 1 had no field validation run.

A free, open-source [Home Assistant](https://www.home-assistant.io/) custom integration. It
estimates **surface** mold-growth risk over time, per space, from ordinary temperature and
humidity sensors. It advises only.

Six space types: above-grade room, bathroom, basement / below-grade / slab room, crawl space,
attic and garage. Built for any climate, country, hemisphere and unit system; nothing
depends on the calendar.

This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. A professional inspection is the reliable check.

![How Homedial Mold Risk works: sensors, hourly means, three series (room air, best estimate, cautious range), then the mold risk and the other entities. An illustration, not a screenshot.](docs/images/how-it-works.png)

## Contents

1. [What it is](#1-what-it-is)
2. [What it is not](#2-what-it-is-not)
3. [How it works](#3-how-it-works)
4. [Setup by space type](#4-setup-by-space-type)
5. [Units, stale data, gaps and restarts](#5-units-stale-data-gaps-and-restarts)
6. [Climate evidence map](#6-climate-evidence-map)
7. [Sources](#7-sources)
8. [Health context](#8-health-context)
9. [Comparison with other tools](#9-comparison-with-other-tools)
10. [Worked example](#10-worked-example)
11. [Legal](#11-legal)
12. [Help us validate it](#12-help-us-validate-it)
13. [Install and development](#13-install-and-development)

## 1. What it is

- A **time-integrated** risk estimate. The mold index accumulates hour by hour: once it
  rises, it falls slowly by design. It describes conditions over time, not the air right now.
- **Surface-based.** Mold grows on surfaces, and a cold surface is damper than the room air.
  The index runs on surface temperature and surface relative humidity, estimated per space.
- **Per space**, with a plain-English reason, a confidence level, validity flags and at most
  three advice items, always followed by the footer above.
- **Advice only.** It controls no device and runs no automation.

## 2. What it is not

**If you can already see mold, this estimate does not matter. Sampling is usually
unnecessary when growth is visible [R6a-38]. Find and fix the moisture source.**

The integration must not claim any of the following (decision D-18, verbatim; claim IDs
resolve in [`docs/EVIDENCE_LOG.md`](docs/EVIDENCE_LOG.md)):

- **Detection:** that it detects mould or spores [R8b-04, R8b-07], or that "low" or M < 3 means no mould [R2a-13, R2a-31].
- **Health:** any safe or unsafe level for people [R1-41, R1-45, R1-46, R1-50]. The README may quote WHO verbatim only [R1-42, R6a-14].
- **Compliance:** ASHRAE 160, ISO 13788, DIN 4108 or any code [R2a-25, R2b-35, R4a product].
- **Air RH:** that air RH equals surface RH, or that low air RH means low risk [R8b-14].
- **Wall values:** that any f is a "typical" wall value [spot-check R2b-33].
- **Crawls:** that a closed crawl is risk-free [R4a-21].
- **Time-to-growth:** predictions from one reading [R8a-24].
- **Fix effects:** that a fix reduces risk by a stated amount.
- **Accuracy:** any accuracy figure.
- **Guarantees:** any guarantee, or replacement of a professional inspection.

There is no health-based threshold for mold exposure: the World Health Organization
recommends none [R1-41]. Nothing here is a level that is fine for people.

## 3. How it works

### Surface RH, not air RH

- Air relative humidity (RH) describes the room air. Surface RH is the humidity right at a
  surface, and it rises as the surface gets colder than the air.
- The integration computes surface RH from the room air's vapor pressure and the surface
  temperature, assuming the surface sees the same vapor pressure as the room air. That
  assumption fails near local moisture sources and in corners [R9a-27].
- The two are kept apart in every entity name, attribute and text.

### The model

- The VTT mold index in the form of ANSI/ASHRAE Addendum e to Standard 160-2009 (2016),
  run once per closed UTC hour. The equations are cited by claim ID (ASH-E-01 to ASH-E-13)
  in [`docs/EVIDENCE_LOG.md`](docs/EVIDENCE_LOG.md); the standard itself is not included.
- Four material sensitivity classes (very sensitive, sensitive, medium resistant,
  resistant). The default is shown in the Mold index details (`material_assumed` flag).
- Hourly means use time-weighted temperature and vapor pressure, never a mean of RH.
- Hourly means smooth out swings shorter than an hour. In one lab study, mold hyphae showed
  no substantial regrowth when humidity swung faster than about 4 hours [R1-28], so
  sub-hour detail adds little.

### Three series per space

| Series | Surface temperature it uses | What it is |
|---|---|---|
| **L** (room air) | room air temperature | Surfaces near room air temperature exist in every space (interior walls, furniture), so L describes real surfaces. It does **not** bound the coldest surface: below the dew point, or at or below freezing, a colder surface can grow more slowly or decline. |
| **E** (best estimate) | probe > calibrated factor > design preset > room air, by space type | The `mold_index` entity shows E when E exists this hour, else L (`series` attribute). |
| **C** (cautious envelope) | the worst case over a range of possible surface temperatures | Cautious, **not a proven upper bound**: a surface inside C's range can end above M_C, and M_L can exceed M_C. |

How far C can be exceeded is measured, not asserted, by the P-M7 and P-M8 reports (test
plan; the nightly workflow uploads them). On one seeded run of 1,000 synthetic ten-day
cases per report (random conditions, not field data):
- M_L ended above M_C in 3.8 % of cases, by at most 0.013 index;
- a random surface inside C's range ended above M_C in 0.9 % of hours, by at most 0.027
  index.

### Bands

| Index M | Band | Meaning in the model |
|---|---|---|
| ≤ 1 | low | only a negligible risk of invisible starting growth [R2a-42] |
| 1 to 2 | watch | early growth, not visible [R2a-42] |
| 2 to 3 | elevated | growth that may be approaching visible [R2a-42] |
| > 3 | high | in lab tests, growth visible to the eye [R2a-02, R2a-42] |

- M ≤ 3.00 is the Addendum e design criterion [R2a-18]. Here it is a reference only,
  never a claim of compliance.
- Crawl spaces, attics and garages can opt into a shifted band scheme (2 / 3 / 4).
- No hysteresis: the band follows the index.

### Model uncertainty

The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field
accuracy is unknown, and field studies show the index is sensitive to its inputs and
parameters [R2a-31, R7-37].

### Verdict, confidence and surface methods

- **Mold risk** (`mold_risk`): `low`, `watch`, `elevated`, `high` or `uncertain`, with a
  `reason`, a `qualifier` (`at_least` or `bounded`) and the `band_source`.
- Rules that hold in every hour:
  - never `low` from room air alone in a space that touches the ground;
  - never `low` in an attic without a valid probe;
  - never `low` for a room with a surface facing outdoors when there is no outdoor source and
    no valid probe;
  - a valid probe overrides these and gives the measured band.
- **Confidence** (`confidence`): `high` (measured surface, at least 30 days of history and
  90 % data coverage), `medium`, `low`, or `none` (air data not valid). Data-quality flags
  lower it one step. Sensor tolerance never changes the index or the confidence.
- **Surface method** (`surface_method`): `measured` (probe), `calibrated` (a factor learned
  from your spot readings), `design` (a preset), `room_air`, or `bounded` (the coldest surface
  the range allows; not an estimate).

### Which surface temperature the surface entities use

| Situation this hour | `surface_temperature`, `surface_humidity`, `dew_point_margin` | `condensation` | `condensation_possible` |
|---|---|---|---|
| A best estimate exists (probe, calibrated, design, or room air where it applies) | the estimate's temperature; `method` names it | on when the surface is at or below the dew point (above freezing) or the frost point (at or below freezing) | on C's coldest temperature where C is computed, else unavailable |
| A space that needs a probe (ground-touching, crawl, attic, garage), no fresh probe, and C computed | C's coldest temperature; `method` = `bounded` | unavailable (no best estimate exists) | on when C's coldest temperature reaches the dew or frost point |
| Neither available | unavailable | unavailable | unavailable |

- **Condensation vs condensation possible:** `condensation` uses the best estimate and
  means water or frost can form there now. `condensation_possible` uses the coldest surface
  the range allows: water *may* be forming; a probe would confirm it.
- **Dew vs frost:** the `kind` attribute is `dew` above freezing and `frost` at or below.
- With `method` = `bounded`, a negative dew-point margin means condensation is possible, not
  confirmed.

### Range handling

- A surface at or below 0 °C is a decline hour (no growth below freezing).
- A surface above 50 °C is held: no growth and no decline.
- The Magnus formulas used for vapor pressure cover −45 °C to +60 °C, applied only to the
  values passed to them. When the air is outside that range, humidity values are not shown
  for the hour; the hour counts as a decline hour only if every surface considered is at or
  below freezing, otherwise it is held.

### Validity flags (full catalogue)

Flags appear in the `flags` and `limiting_flags` attributes of **Result limited**, in
`reason_codes` on **Mold risk**, and in `codes` on **Data problem**. The texts are static;
details are in attributes.

<details>
<summary>All flags and their texts</summary>

| Flag | Text |
|---|---|
| `surface_estimated` | Surface temperature is estimated, not measured. A probe on the coldest spot would replace this estimate. Windows and window frames are not covered, so condensation on them is not counted. |
| `air_only` | Nothing in this room faces outdoors or an unheated space, so room air stands in for the surface. Corners and spots behind furniture can be colder and damper. Windows and window frames are not covered. |
| `outdoor_not_colder` | It is not colder outdoors than in here right now, so the cold-wall estimate does not apply and room air is used. Surfaces cooled by air conditioning or by the ground are not covered; check them with a probe. |
| `no_outdoor_source` | No working outdoor temperature. Surfaces that face outdoors cannot be estimated, so this space may show 'uncertain'. Add any outdoor temperature sensor or weather entity. |
| `ground_coupled_no_probe` | Walls or floors here touch the ground and have no surface probe, so their temperature can only be bounded. In many climates the bound cannot rule out risk. A probe on the coldest ground-touching surface would settle it. |
| `ground_ref_missing` | Ground temperature reference not set or not yet learned (needs a full year of outdoor data). This space cannot show 'low' until it is. You can enter your area's long-term annual average air temperature. |
| `near_grade_colder` | The last 30 days outdoors averaged colder than the ground reference. Walls and floors near ground level may be colder than the cautious estimate assumes, so it may understate risk there. |
| `hidden_interface` | Surfaces hidden behind insulation, plastic sheeting or wall finishes can be much wetter than the air here. These sensors cannot see them. |
| `hidden_interface_cooled_wall` | In cooled homes, moisture can collect behind vinyl wallcovering, foil or plastic sheeting on the inside of outside walls. These sensors cannot see it. |
| `vent_adding_moisture` | Outdoor air is now more humid than surfaces here can take: its dew point is above the temperature here. Outside air coming in is adding moisture. |
| `night_sky` | On clear nights roof sheathing can cool below the outdoor air temperature. The cautious estimate uses outdoor air and may not be cold enough. Only a probe on the sheathing can show 'low'. |
| `rim_estimate` | Edge framing (rim and sill) and joist temperatures are rough estimates; no measured values exist to check them. Wood can differ from crawl air by several degrees. |
| `equipment_heat` | A sensor here is near equipment that gives off heat. It may read warmer and drier than the surfaces at risk, so room air is not a reliable floor. Move it away from the equipment if you can. |
| `input_stale` | A sensor for this space has stopped reporting, so it is ignored until it reports again. The Data problem sensor names it. If it reports only every few hours when steady, raise the stale limit in the options. |
| `input_frozen` | A sensor for this space has not changed for a long time while conditions around it did, so it may be stuck. It is ignored until it changes. The Data problem sensor names it. |
| `input_invalid` | A sensor for this space is unavailable, not a number, implausible or in an unsupported unit, so it is ignored. The Data problem sensor names it. |
| `sensor_range` | A reading here is outside the range where the sensor is most accurate (humidity above 80 %, or a temperature outside the rating you entered). It may drift. A salt check can show this, but field salt checks need careful equilibration. |
| `history_short` | Less than 30 days of history. The index started from zero, which assumes surfaces were clean and dry at that time. |
| `data_gaps` | Less than 90 % of the last 30 days has usable data. Missing hours are paused, not counted as dry or damp. See the Data coverage sensor. |
| `history_broken` | There was a gap of more than 72 hours in the data. The index was paused and does not know what happened then. |
| `below_freezing` | The surface is at or below freezing. The model assumes no mold growth below freezing. Frost can form when the surface is below the frost point. |
| `out_of_range_air` | Air here is outside the range the humidity formulas cover, so humidity values are not shown this hour. It counts as a decline hour only if every surface considered is at or below freezing; otherwise it is held. |
| `out_of_range_hot` | A surface here is above the temperature range where mold growth is modeled. That hour is held: no growth and no decline. |
| `material_assumed` | The surface material class is a default (shown in the Mold index details). Real materials vary, and their class is hard to know without testing. |
| `liquid_water` | Humidity sensors cannot see splashes, leaks or wet floors. Wet materials that are dried within 24 to 48 hours usually do not grow mold. |
| `no_space_data` | No field measurements for this kind of space were found. Results here rest on general models only. |
| `params_changed` | Settings changed. The index was kept, not recalculated. 'Recompute from history' re-applies model settings to stored data; sensor, offset and freshness changes apply only to new hours. |
| `near_boundary` | The index is within half an index step of a band edge. The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown. The band could be one higher or lower. |
| `history_approximate` | Some hours in the last 30 days were filled in from hourly statistics at first setup. Averaging humidity that way adds an error of unknown size, so those hours are approximate. |
| `warmup_skipped` | Long-term statistics could not be used for warm-up (none recorded, or in an unusable unit). The index starts from zero. |
| `outdoor_weather_service` | Outdoor temperature comes from a weather service and may differ from your site. A shaded outdoor sensor on site is better if you have one. |

</details>

### Validation status

- Surface estimates (calibrated, design and bracketed) are **unvalidated**: version 1 had no
  field validation run.
- The core is checked against the ASHRAE Addendum e equations (evidence-gate tests), an
  independent reference implementation, property tests and Home Assistant tests.

## 4. Setup by space type

Each space is a sub-entry of the site. Areas are assigned on the device page.

| Space type | Inputs | Where a surface probe helps most |
|---|---|---|
| Above-grade room / bathroom | air T and RH; "Does a wall, ceiling or floor face outdoors or an unheated space?" | the coldest wall spot: behind furniture, or an outside corner |
| Basement / below grade / slab | air T and RH; the ground reference | the below-ground wall or floor slab |
| Crawl space | air T and RH; crawl type; optional link to the room above | the rim (band) joist or sill |
| Attic | air T and RH; outdoor temperature | underside of the roof sheathing, on the least sunny slope near the ridge |
| Garage | air T and RH; outdoor temperature | the slab or walls |

- **The exterior-surface question** (rooms and bathrooms): "yes" if any wall, ceiling or
  floor faces outdoors or an unheated space. A room with "no" and no ground contact is an
  interior room: room air stands in for the surface.
- **Ground contact** (rooms and bathrooms; required): none / below grade / slab / not sure.
  **Not sure is treated as below grade** (the cautious choice). A room that touches the
  ground needs a probe for a measured result; calibration and presets do not apply to it.
- **Raised floors, pier and skirted homes** (including manufactured homes) with an enclosed
  or skirted space under the floor: set it up as a **crawl space of type "vented"**, with the
  optional room-above link. An open-pier home has nothing to set up there; its rooms answer
  "yes" to the exterior-surface question.
- **Ground reference** (T_g): enter your area's long-term annual average air temperature, or
  let the integration learn it from at least 365 valid days of outdoor data. Until then,
  spaces that touch the ground cannot show `low`.
- **Outdoor temperature:** any outdoor sensor or a weather entity. A shaded sensor on site is
  better than a weather service.

## 5. Units, stale data, gaps and restarts

- **Units:** every temperature input is converted from its own unit (°C, °F, K or a mix).
  Outputs are °C with the temperature class, so Home Assistant shows them in your unit.
  Temperature-valued attributes (`low`, `high`, …) are converted to the entity's display unit
  and carry a `unit` attribute. Temperature differences (dew-point margin and rise) use the
  temperature-difference class: they start in your unit system's unit, keep it if the unit
  system changes later, and you can pick another unit in the entity settings. Home Assistant
  converts them ×1.8 with no offset: a 1 °C margin is 1.8 °F, never 33.8 °F.
- **Unavailable, never 0.** A stale, stuck, missing, non-numeric or implausible input never
  becomes zero. If air temperature or humidity is not valid for an hour, the risk and index
  entities go unavailable. The **Data problem** binary sensor stays available and turns on,
  so you can alert on it.
- **Freshness is tracked by the integration itself.** A sensor is stale after 2 hours
  without a report (3 hours for outdoor and weather sources) and stuck after 24 hours without
  a change while conditions around it moved. All limits are options.
  - Residual limitation: a source that rewrites its cached value after Home Assistant has
    started counts as one report. It does not reset the stuck timer unless the value differs.
- **Gaps pause the model.** An hour without valid data has no growth and no decline; the
  index is held. A gap of more than 72 hours raises `history_broken`.
- **Restarts:** missed hours are filled in from the recorder's raw states with the same code
  as live operation. Hours when Home Assistant was down stay paused. The recorder keeps
  10 days by default ([recorder docs](https://www.home-assistant.io/integrations/recorder/));
  older gaps stay paused, and excluded entities cannot be backfilled.
  - Residual limitation: a weather source that keeps refreshing other attributes while its
    temperature feed is dead looks fresh. The stuck limit catches it after 24 hours.
  - Residual limitation: a sensor that is silent for longer than the stale limit and then
    reports the same value again looks fresh for that whole span in backfill. Live tracking
    marks those hours stale; backfill cannot see the silence.
- **History is stored** in Home Assistant's storage. A store that cannot be read is never
  overwritten: Repairs asks before starting again from zero.
- **Spot readings** (`record_surface_reading`): infrared thermometers depend on emissivity;
  in one lab study, using measured instead of reference emissivity shifted readings by
  2.1 °C on average and up to 7.0 °C [R3-27]. Contact probes avoid this. Field salt checks of
  humidity sensors need careful equilibration [R7-15].
- The local brand icon shows on Home Assistant 2026.3 or later (cosmetic).

## 6. Climate evidence map

Where the evidence is thin (decision D-21). These are research gaps, stated, not blocking:

- No mold-model validation in dry or tropical climates.
- No VTT field validation in crawl spaces, basements or mixed-humid climates.
- Below-grade field data are cold-climate only [R4a-41, R4a-44].
- US crawl data come mostly from the Southeast [R4a-01 to R4a-08].
- The vented-vs-closed crawl comparison covers one humid summer, 2003 [R4a-06, spot-check].
- Calibration of the surface factor needs hours when it is much colder outdoors than
  indoors, so it may never finish in mild climates.

## 7. Sources

[`docs/sources.md`](docs/sources.md) is generated from
[`core/const.py`](custom_components/dlabs_hygrisk/core/const.py) by
`script/gen_sources.py`. It lists every constant with its source, edition, locator, claim
IDs and label, every design parameter with its reason, and the reference sources (ASHRAE,
VTT, WMO, the humidity-reference agencies with their jurisdictions). Full claim texts are in
[`docs/EVIDENCE_LOG.md`](docs/EVIDENCE_LOG.md).

## 8. Health context

The only health wording in this project is the World Health Organization's, quoted
verbatim. This integration makes no health claim.

> **Verbatim quotation, WHO Guidelines for Indoor Air Quality: Dampness and Mould (2009),
> executive summary [R1-42]:**
> "Sufficient epidemiological evidence is available ... to show that the occupants of damp
> or mouldy buildings, both houses and public buildings, are at increased risk of
> respiratory symptoms, respiratory infections and exacerbation of asthma."
>
> **Verbatim quotation, same source, guidelines [R6a-14]:**
> "Persistent dampness and microbial growth on interior surfaces and in building structures
> should be avoided or minimized, as they may lead to adverse health effects."

## 9. Comparison with other tools

- **Home Assistant's core Mold Indicator** estimates the RH at one cold spot from a
  calibration factor cf; its temperature factor is f = 1/cf [R3-09]. The example in its
  documentation, cf 2.0, is f 0.50 [R3-09, R8a-11]. It misses cold surfaces when it is warmer
  outdoors than indoors [R8a-15]. Homedial Mold Risk adds the time-integrated index, per-space-type
  surface logic and the cautious envelope.
- **Field studies of room-air mold indices:** the one peer-reviewed field test of a room-air
  mold index (219 UK homes) reported modest agreement with occupant-reported mold. It used
  parameters tuned in-sample against self-reports, not this product's parameters, and it is
  not a measure of this product's accuracy [R2a-44, R2a-45, R8b-12, R8b-13].

## 10. Worked example

See [`docs/examples/`](docs/examples/). It is labelled as an example: nothing in it is a
default, a test value or generic advice.

## 11. Legal

- License: [Apache-2.0](LICENSE). See also [`NOTICE`](NOTICE). The license grants no rights
  to the "Directive Labs" name or any logo.
- Directive Labs Terms of Service apply: <https://directivelabs.app/terms>. They
  cannot add use restrictions that conflict with the open-source license.
- **No warranty.** The software is provided "AS IS", without warranties or conditions of any
  kind (Apache-2.0, section 7). It gives advice only and controls no device.

## 12. Help us validate it

We are looking for sites in dry, cold or very cold, marine, hot-humid and tropical
climates, and in the southern hemisphere; and in slab-on-grade, masonry, timber-frame and
manufactured homes, and apartments with no outdoor sensor. Fill in
[`docs/validation_template.md`](docs/validation_template.md) (it asks for no address or
personal data) and open an issue. Results will be published per climate group, including
how often results were not valid. No accuracy claim will be made until independent
validation exists.

## 13. Install and development

Installation through HACS as a custom repository will be described here at the first
pre-release.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
python script/gen_translations.py && python script/gen_sources.py
pytest tests/core -q
ruff check . && ruff format --check .
python scripts/check_guards.py
```

- Home Assistant tests: `pip install -r requirements_test_ha.txt`, then `pytest tests/ha -q`.
- Replay recorded history through the core (read-only):
  `python tools/replay.py --input recorder_copy.db --config space.yaml --out results.csv`.
- Design documents: [`SPEC_v0.2.md`](SPEC_v0.2.md),
  [`docs/DECISION_RECORD.md`](docs/DECISION_RECORD.md), [`CLAUDE.md`](CLAUDE.md).

---

This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. A professional inspection is the reliable check.
