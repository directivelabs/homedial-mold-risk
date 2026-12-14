# CLAUDE.md: Homedial Mold Risk (hidden code name and domain `dlabs_hygrisk`)

Read this file in full before any change. Then read `docs/DECISION_RECORD.md` and `SPEC_v0.2.md`.

**Precedence**
1. §0 Owner decisions (below).
2. The ASHRAE 160 Addendum e source note (claims ASH-E-01 to ASH-E-13, in `docs/EVIDENCE_LOG.md`). It closes the D-02 equation gate.
3. The decision record (D-01 to D-21) is binding, as annotated.
4. The spec implements it. Where the spec changes a decision, it lists the change as a sign-off item (SO-1 to SO-8) in the open-items register (spec §0.3, O-01 onward). Build the spec's interim behavior for a sign-off item, unless the register marks the item as blocking that work; then wait for the owner.
5. The spec beats code comments.

If the spec and the decision record conflict without a listed sign-off item, stop and open an issue. Until it is resolved, the decision record wins. If the spec is silent, stop and open an issue. Do not guess.


## 0. Owner decisions (binding, the owner, 2026-10-04; updated 2026-11-05)
- **Status: restarted (the owner, 2026-12-01, company decision row 327).** VM kit smoke test passed 2026-12-03 (company feedback log DL-030). The shown name is Homedial Mold Risk since 2026-12-13 (renamed before release; the name history is in `_private/DECISION_RECORD_INTERNAL.md`). The CI schedules are nightly again since 2026-12-08 (the owner's yes). Next: FinLegal's final read of the public words and the Terms section (O-17), then going public, on the owner's yes.
- Repo: `github.com/directivelabs/mold-watch` (private working repository). The public repository will be `directivelabs/homedial-mold-risk` (company decision row 327, name updated 2026-12-13; `docs/maintainers/going_public.md`, Option A). Domain `dlabs_hygrisk` stays unchanged.
- Public name: **Homedial Mold Risk** (the owner, 2026-12-10). Never "Mold Risk" alone as a name. The hidden code name and domain `dlabs_hygrisk` stay unchanged. Earlier names and the reasons: `_private/DECISION_RECORD_INTERNAL.md` only; keep trademark-search notes out of every public file.
- Before going public: the name checks (O-15, O-16) are redone for "Homedial Mold Risk" by FinLegal, and the Terms section (O-17) is live. The name shown in Home Assistant and HACS comes from `hacs.json` and `manifest.json` (also `const.py`, `entity.py` `SITE_MODEL`, `strings.json` and guard G-8); all say Homedial Mold Risk and link to `directivelabs/homedial-mold-risk` (`tests/test_public_name.py`).
- License: Apache-2.0. Minimum Home Assistant: 2025.11.0.
- v1: all six space types; advise only (no device control); free and open source; HACS custom repository first.
- Community scope: built for any climate, country and hemisphere. The first test site is an example only. Nothing from it goes into code, defaults or advice.
- No field validation in v1. Validation = evidence-gate tests against ASHRAE 160 Addendum e, core and HA tests, CI, the VM test kit, and a short install smoke test on the owner's HA (with the owner's OK). Surface estimates are labelled unvalidated.
- Never commit the ASHRAE PDF or images of it. Cite it by ASH-E claim ID; copy the source note (from the DLabs project, `claude/mold/research/SOURCE_NOTE_ASHRAE160_ADDENDUM_E.md`) into `docs/EVIDENCE_LOG.md` (text only).

## 1. What this is

A free, open-source Home Assistant custom integration, installed through HACS as a custom repository. It estimates **surface** mold-growth risk over time from ordinary temperature and humidity sensors in six space types:
- above-grade room;
- bathroom;
- basement / below-grade / slab room;
- crawl space;
- attic;
- garage.

**What it does**
- Creates sensors, binary sensors, validity flags with plain-English reasons, a confidence level, and advice keys.
- Runs the VTT mold index in the ASHRAE 160-2009 Addendum e form, hourly, on surface temperature and surface RH.
  - The equations were confirmed from the primary source as claims ASH-E-01 to ASH-E-13 (`docs/EVIDENCE_LOG.md`). The D-02 gate is closed and all four material classes ship.
  - **Never commit the ASHRAE PDF or images of it.** It is copyrighted for personal use only.
- Every space has three series:
  - **L:** room air.
  - **E:** best estimate.
  - **C:** cautious envelope. It is not a proven upper bound; M_L can exceed M_C.

**What it never does**
- Control a device.
- Detect mold or spores.
- Make health claims.
- Give guarantees.
- Claim compliance with any code or standard.
- Replace a professional inspection.

**Audience:** the worldwide Home Assistant community. Not one house, one climate, one country or one unit system.

## 2. Non-negotiables

1. **Cite every number.**
   - Every constant lives in `core/const.py` as a `Param`, with these fields:
     - `value` and `unit`;
     - `claims`: research claim IDs, e.g. `("ASH-E-06",)`;
     - `source`, `edition` (year) and `locator` (table, equation or page);
     - `label`: one of `PROVEN`, `INFERRED`, `UNMEASURED`, `NIR` or `DP`;
     - `why`: one sentence, shown in "Why this default?".
     - DPs also carry an allowed range and a decision ID.
   - There is no `params.py` and no `dp.py`. Flow validators and help text read from `core/const.py`.
   - This applies to the **whole integration**, not only `core/`. Glue code (stale and frozen limits, the heartbeat, the advice length limit, the ×1.8 delta factor, calibration counts) imports its numbers from `core/const.py`.
   - No numeric literal anywhere else under `custom_components/dlabs_hygrisk/` except 0, 1, 100 and indices. CI enforces this (G-6).
   - No remembered numbers. If a value is not in the cited research, stop and open an issue labelled `evidence-needed`.
   - `NIR` and `UNMEASURED` may exist during development. **Any `NIR` label fails the release build.** O-30 (over-ice prefactor and range) is closed: verified from WMO-No. 8 Annex 4.B [WMO8-01, WMO8-02]; no `NIR` label is left.
   - O-57 is closed: the owner set the allowed ranges for `joist_offset` (0–10 K) and `probe_frozen_movement` (0.5–5 K) on 2026-10-05 (spec header). For any future DP without a chosen range, list it under O-57, keep G-6 red for it and open an issue; never invent a range and do not silence the guard.
2. **Pure core.** `custom_components/dlabs_hygrisk/core/` has zero `homeassistant` imports, imports only the standard library, and never reads the clock. All physics, time handling, freshness, surface logic, flags and verdict logic live there.
3. **Never zero on bad input.**
   - Stale, frozen, unknown, unavailable, non-numeric, NaN, ±inf, wrong-unit or implausible input (outside its role's plausibility range, spec canonical §E) becomes `None` (INPUT_INVALID, INPUT_STALE or INPUT_FROZEN).
   - If the **air T or RH** input is invalid for the hour, the risk and index entities become unavailable (canonical §B: M_L None).
   - Probe, outdoor and T_g faults never make `mold_risk`, `mold_index` or `index_room_air` unavailable. The space falls back per the spec, with the matching flag: probe → next method down the ladder (canonical §F); outdoor → M_E None, C partial or unavailable, and `mold_index` shows L with `series` = `room_air` (canonical §B, §L). Only `index_cautious` and the surface entities can go unavailable in those hours (C paused, or E and C both unavailable; canonical §B, §L).
   - **Exception:** the **Data problem** binary sensor stays available and turns on, so users can alert on it. It never turns on for OUT_OF_RANGE or SENSOR_RANGE.
   - Very cold and very hot hours are **not** bad input: a surface at or below 0 °C is a decline hour, a surface above 50 °C is a held hour, and the Magnus range is applied only to values passed to e_w() (spec canonical §E; SO-2).
   - Never `0.0`. No `int()` truncation. No truthiness tests on floats: `if x:` is banned for numbers; use `is None`.
   - Freshness checks apply to **measurement reads only**. Configuration reads (options, T_g, presets, calibrated f, tolerance) are never freshness-checked.
4. **Keep quantities separate.**
   - **Air RH vs surface RH.**
   - **Instantaneous vs time-integrated.**
   - Both stay separate in variable names, entity names, attributes and text.
5. **Units.**
   - Convert every temperature input from its own unit with HA's `TemperatureConverter`, so any mix of °C, °F and K works.
   - Outputs are native °C with the temperature device_class.
   - Temperature **differences** never get the temperature device_class. They are native °C with device_class TEMPERATURE_DELTA and the unit system's unit suggested at first registration; HA converts them ×1.8 with no offset (O-14, adopted by the owner, 2026-10-07; HA §7.12).
   - No pressure or altitude input. Never output humidity ratio or enthalpy.
6. **Community scope.**
   - Nothing may assume a calendar month, season, hemisphere, climate zone, country, building code, altitude or unit system.
   - The thermal regime comes from data (outdoor vs indoor temperature).
   - The ground reference T_g is entered by the user, or learned from at least 365 valid daily means. A valid day has at least 90 % of its hours valid, and the 365 days must fall within at most 405 elapsed days. Learning uses no calendar dates.
7. **No site data in the product.**
   - No entity ID, room name, town, address, coordinate, person or site-measured value anywhere outside `docs/examples/`. This includes a calibration factor, climate zone, dew-point band or dehumidifier setpoint.
   - `docs/examples/` describes the first validation site by climate group and building features only.
   - Tests use the entity prefix `mw_test_` and generic synthetic values.
   - **Committed design documents follow the same rule** (HA §7.20). `SPEC_v0.2.md`, this file and `docs/DECISION_RECORD.md` are redacted copies of the project documents:
     - every personal name becomes "the owner" (the repository account handle `AxiomDev135` is allowed);
     - D-21's list of first-site values becomes "the first site's calibration factor, climate zone, dew-point band and setpoints";
     - the D-05 context row reads "HA cf example 2.0 = f 0.50 [R3-09, R8a-11]";
     - the site worked examples EX01 to EX03 are cited by ID only; their values live in `docs/examples/example_vectors.json`.
   - CI enforces this with a secret banned-strings list (G-1), which also covers the owner's personal name and runs over `SPEC_v0.2.md`, `CLAUDE.md` and `docs/DECISION_RECORD.md` with no exception. On failure it prints the file and line only, never the term.
8. **Gaps pause the model.**
   - An invalid hour means no growth, no decline, and frozen timers.
   - Processed hours are never re-run.
   - The HA Store is the only persisted source; no RestoreSensor. Index entities are seeded from the Store at startup; instantaneous entities stay unavailable until the first valid hour closes (spec canonical §H; SO-7).
   - A Store that cannot be read (or is from a newer schema) is never overwritten. Index and risk entities go unavailable and a Repairs issue asks before starting again from zero.
9. **The VTT equations are pinned.**
   - Do not change `core/vtt.py` without updating, in the same PR, `docs/EVIDENCE_LOG.md`, the EG-1 pins and the reference vectors.
   - There are no gate switch constants and no VS-only contingency path. MATERIAL_CLASS_SUBSTITUTED is reserved and not built.
   - Compute the growth denominator in log form in float64. Never evaluate `exp(-66.02)` on its own.
   - RHcrit steps down where the cubic meets the plateau (20 °C for VS/S, 7 °C for MR/R). The critical-surface-temperature solver returns the **warmest** root.
10. **Verdict guarantees.**
    - Never `low` from room air alone in a ground-coupled space.
    - Never `low` in an attic without a valid probe.
    - **Never `low` for an exterior-surface room with no outdoor source and no valid probe.** It is `uncertain`, or "at least <band>" when the room-air band is watch or higher. A valid probe overrides this guarantee and the attic and ground-coupled ones (band(E), `measured`).
    - The verdict only receives this hour's E and C: a stored M from earlier hours is never passed, and a partial or collapsed C is passed as None (spec canonical §B).
    - No hysteresis.
    - **Room terms** (used identically in flags, confidence and tests):
      - *interior room* = room or bathroom with `exterior_surface` = no AND ground contact = none (E = L, AIR_ONLY, medium cap);
      - *exterior-surface room* = room or bathroom with `exterior_surface` ≠ no AND ground contact = none.
      - A room or bathroom with ground contact below_grade, slab or not_sure is ground-coupled (bracket path): E is probe only. Calibrated f, design presets, `spot_preset`, the calibration options and `calibrated_factor` never apply to it (D-05).
      - One exception: `hidden_interface_cooled_wall` is raised for any room or bathroom with `exterior_surface` ≠ no, whatever its ground contact, in hours with To ≥ Ti (canonical §A as amended in repair round 2, pending arbiter: Surface §5.11 `hidden_interface_cooled_wall` row; Test §T3.5).
    - Sensor tolerance feeds only the tolerance attributes: never M and never confidence. This is SO-8 (b) (O-01), approved by the owner: D-12/D-03 "tolerance feeds confidence" is not implemented. Confidence uses the CR-1 data-quality drop set (SO-8 (a), `CONFIDENCE_DROP_SET`).
11. **Text rules.**
    - `strings.json` is the source. `translations/en.json` is generated from it by `script/gen_translations.py`, and a test checks they are equal. HA PLATFORM: confirm hassfest behavior for a custom integration (O-36).
    - Flag, reason and state texts take no placeholders. Variable details go in attributes.
    - en strings use US spelling ("mold"). `translations/en-GB.json` may say "mould", with the same keys.
    - Advice is region-neutral: no brands, and no agency presented as universal.
    - **Health wording only as verbatim WHO quotes [R1-42, R6a-14], and only in the README** (D-18).
    - The advice footer is always present.
    - Banned in `strings.json` and `translations/`: hard-coded °C/°F numbers (G-4) and season words (G-3b). The README, NOTICE and docs may state temperatures (for example the 50 °C hold and the salt values).
    - Banned in shipped text (`strings.json`, translations, README, NOTICE, `info.md`, `docs/` except `docs/examples/`): safe, unsafe, healthy, toxic, detect(s), guarantee, compliant (G-5). Reviewed exceptions go in `.ci/text_allowlist.txt` with file, line and reason.
    - Never quote an accuracy figure. The ±0.5 index figure appears only as the attributed statement "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown."

## 3. Architecture

```
HA state events ──► coordinator.py (one asyncio.Lock per config entry)
   + 60 s heartbeat     │  reads inputs, converts units, feeds the core's freshness
                        │  trackers (last_reported / last_value_change), builds per-hour
                        │  time-weighted means of T and vapor pressure (never mean RH);
                        │  cuts holds at HA stop times; Store read/write
                        ▼
                  core/ (pure Python, standard library only, no clock)
   const.py       every number as a labelled Param (the only place numbers live)
   psychro.py     Magnus (6.112 / 17.62 / 243.12), dew point, surface RH, ice form for display
   vtt.py         RHcrit (cubic + plateau), Mmax, k1/k2, log-form growth, decline (k3)
   series.py      L / E / C series, C candidate envelope, timers, gap pause, 50 °C hold
   aggregate.py   hourly zero-order-hold integrator
   freshness.py   stale / frozen rules (air pair, probe, weather)
   surface.py     probe > calibrated f > design preset > room air; regime gate; C bounds; T_g
   verdict.py     bands (1 / 2 / 3), verdict rules, qualifiers, near-boundary, confidence
   flags.py       flag codes, kind, confidence and result-limited membership (no text)
   advice.py      priority-ordered advice keys (≤ 3) + evidence grade
   solver.py      critical surface temperature (warmest root)
   diagnostics.py hours above RHcrit, 30-day mean RHs, wood EMC, calibrated f
   state.py       serializable state, versioned; ring buffers; parameter hash
                        ▼
   entity.py / sensor.py / binary_sensor.py / button.py  ◄── entities read coordinator snapshots
   config_flow.py (site entry + one subentry per space; options; reconfigure)
   repairs.py (missing entity, wrong unit, confirm_reset_<subentry_id>, store_unreadable_<entry_id>)
   diagnostics.py (HA config-entry diagnostics)
   services.yaml (record_surface_reading, recompute_from_history, reset_index[confirm: true; all series])
```

**Time**
- Hours are UTC clock hours.
- An hour is valid when every required input was fresh for at least 30 min of it.
- After a restart, missed hours are backfilled from recorder raw states using exactly the live code path. Each sensor row is a report at `last_reported_ts`, or `last_updated` when that column is NULL; a recorded value is fresh until the next row, its report time plus the stale limit, or the next HA stop, whichever is first. There is no backfill-only hold. Hours with HA down stay paused (spec canonical §H).
- Backfill equals live except on **ambiguous hours**, which are counted and reported, never compared (Math §M.13 restart guarantee; Test §T4):
  - hours that depend on a last row before an HA stop whose `last_reported` is unknown (O-32);
  - every hour of a CSV replay;
  - hours inside a recorder row whose `last_reported_ts` − `last_updated` exceeds the stale limit (a sensor silent longer than the stale limit that then re-reports the same value was stale live but looks fresh in backfill; README residual limitation).
- `recompute_from_history` restarts every series at M = 0 and replays at most the last 720 hours with the current parameters. Never run it automatically.

**Reset**
- A button press alone never resets anything. It opens a Repairs confirmation (`confirm_reset_<subentry_id>`).
- The `reset_index` action requires `confirm: true` and always resets all series.

## 4. File layout

```
custom_components/dlabs_hygrisk/
  __init__.py  manifest.json  const.py (HA keys only; no numbers)  coordinator.py  config_flow.py
  entity.py  sensor.py  binary_sensor.py  button.py  repairs.py  diagnostics.py  services.yaml
  icons.json  strings.json  translations/en.json (generated)  brand/icon.png
  (translations/en-GB.json may say "mould"; same keys)
  core/  __init__.py  const.py  psychro.py  vtt.py  series.py  aggregate.py  freshness.py
         surface.py  verdict.py (bands, verdict, confidence)  flags.py (codes, kind, conf, RL; no text)
         advice.py  solver.py  diagnostics.py  state.py
script/gen_translations.py (strings.json → en.json; injects DP `why`)
script/gen_sources.py      (core/const.py → docs/sources.md)
tests/
  core/  reference_impl.py (mpmath, independent)  test_const_pins.py  test_evidence_gate.py
         test_vectors.py  test_properties_*.py  verdict_cases.csv  test_fail_directions.py
  ha/    conftest.py  test_config_flow.py  test_inputs.py  test_restart_backfill.py
         test_store_migration.py  test_translations.py  test_entities.py  test_actions.py
  fixtures/ store_v1.json
tools/replay.py            (recorder DB copy or CSV → core; read-only validation)
scripts/check_guards.py    (G-2..G-8; G-1 needs the BANNED_STRINGS secret)
docs/  DECISION_RECORD.md (redacted copy; §2.7)  EVIDENCE_LOG.md (claim log, incl. the text-only ASH-E and TW08 source notes)
       sources.md (generated)  examples/ (the only place a real site may appear; example_vectors.json = EX01–EX03)
       validation_template.md
.github/workflows/ validate.yml tests.yml guards-private.yml nightly.yml release.yml
SPEC_v0.2.md (redacted copy; §2.7)  CLAUDE.md  README.md (with at least one image)  CHANGELOG.md  LICENSE  NOTICE  hacs.json
requirements_test.txt  pyproject.toml (ruff, pytest, coverage config)
```

The integration-root `const.py` (outside `core/`) holds HA-facing names only: the domain, platform names and config keys. It contains no numbers. Every number lives in `core/const.py`.

## 5. Commands

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
python script/gen_translations.py && python script/gen_sources.py
pytest tests/core -q
pytest tests/ha -q
pytest tests/core --cov=custom_components/dlabs_hygrisk/core --cov-branch --cov-fail-under=90
ruff check . && ruff format --check .
python scripts/check_guards.py
python tools/replay.py --input recorder_copy.db --config space.yaml --out results.csv
python tools/replay.py --input export.csv --config space.yaml --out results.csv   # CSV: every hour ambiguous; report also marks stale-ambiguous hours
```

## 6. Test rules

- **Tests first** for any behavior change. Order: `tests/core`, then `tests/ha`.
- **Reference vectors**
  - They use the spec's IDs (V01 to V50, plus TV- for test-only vectors).
  - They are recomputed by `tests/core/reference_impl.py`. Never paste rounded values from research files as exact expectations.
  - A rounded value's tolerance equals its printed precision.
- **Hypothesis**
  - The CI profile is derandomized; the nightly profile is random.
  - Every shrunk counterexample becomes an `@example`.
  - Generators exclude inputs within 1e-9 of these branch edges:
    - RHs = RHcrit;
    - Ts = 0 °C and Ts = 50 °C;
    - To = Ti;
    - the RHcrit joins at 20 °C (VS/S) and 7 °C (MR/R);
    - M = 1 (the k1 switch);
    - M = Mmax;
    - the band edges M = 1, 2, 3 (2, 3, 4 with the shifted option);
    - \|M − edge\| = 0.5.
  - Each edge has a dedicated vector instead.
- **Required suites:**
  - evidence gate: EG-1 constant pins, EG-2 (V20), EG-3 (V44);
  - reference vectors;
  - unit identity (°C / °F / K / mixed, ≤ 1e-9);
  - delta conversion;
  - range handling (decline below 0 °C, hold above 50 °C, plausibility ranges);
  - hemisphere shift (4,392 h);
  - time zone / DST;
  - clock jump;
  - gap pause;
  - restart round trip;
  - C-envelope candidate rule (≥ 99.9 % within 2 % of the grid);
  - M_L vs M_C and in-band exceedance **reports** (not assertions);
  - generated verdict truth table plus the hand-reviewed CSV, including the glue contract (stored M never passed);
  - one test per fail-direction row;
  - stale and frozen boundaries, including a slow-reporting sensor and a steady probe that must not be frozen;
  - never-zero;
  - backfill equals live on unambiguous hours;
  - Store migration and unreadable Store;
  - reset confirmation;
  - translations completeness (`strings.json` = generated `en.json`);
  - guards.
- **Coverage:** ≥ 90 % branch coverage on `core/`.
- **Never loosen a tolerance to make a test pass.** A real counterexample to an asserted property is a spec finding. Write it up in the PR and stop. Properties the spec labels "reported" are measured, not asserted.
- **Time in HA tests**
  - Use the `freezer` fixture and the `async_fire_time_changed` helper from `pytest_homeassistant_custom_component.common`.
  - Use the `recorder_mock` fixture, requested before `hass`.
  - No real sleeps.
  - HA PLATFORM: verify these names against the pinned package (O-37). CI runs on HA 2025.11.0 and on the latest release.

## 7. Definition of done (every PR)

- [ ] The spec section and decision ID (or SO / O number) are named in the PR description.
- [ ] Tests added or updated first; `pytest`, `ruff` and `check_guards.py` pass locally and in CI.
- [ ] Every new number is a `Param` in `core/const.py` with claim IDs, source, edition, locator, label and `why`, even if glue code uses it. A DP also has an allowed range and a decision ID; if no range is chosen, the DP is listed under O-57 and G-6 stays red for it (never invent a range).
- [ ] Every new flag, advice key, enum or action field has a string in `strings.json` (and so in the generated `translations/en.json`), and in `en-GB.json` if present.
- [ ] Every new output has a plain-English reason, and its fail direction is documented and tested.
- [ ] No site data, entity IDs, calendar logic or region-specific wording.
- [ ] Store schema change: version bumped, migration written, fixture test added.
- [ ] CHANGELOG updated. Small PRs, one concern each.

**Release adds**
- EG-1 to EG-3 pass and no `NIR` label in `core/const.py`.
- hassfest and the HACS action are green with no ignored checks.
- The repository has a description, topics and issues enabled. `brand/icon.png` is present.
- Manifest version = tag. `domain`, `name`, `version`, `documentation`, `issue_tracker` and `codeowners` are present. `hacs.json` declares `homeassistant: "2025.11.0"`.
- The README sources list and the climate evidence map are current.
- Before the first public release: the name and trademark checks (D-19; O-15, O-16) are done, the Apache-2.0 LICENSE and NOTICE are committed (D-20, decided), and the Terms link is live (O-17).

## 8. Never do

- Never add device control, services that change other entities, or automations.
- Never output 0 or `low` because an input is missing.
- Never present a default from one house (a calibration factor, climate zone, dew-point band, dehumidifier setpoint, room name) as generic, and never use one as a test value.
- Never call any f value a "typical" wall value.
- Never claim accuracy, detection, safety levels, compliance or time-to-growth from one reading.
- Never average RH across temperatures. Average vapor pressure.
- Never re-run a processed hour. Never invent data across a gap.
- Never auto-recompute history on a parameter change. Keep M, raise PARAMS_CHANGED, and offer `recompute_from_history`. PARAMS_CHANGED is raised only when a `param_hash` member changes; the member list is defined once, in Math §M.13 (Test H-4 tests it). Tolerance, outdoor RH, band scheme and automatic calibration updates are not members.
- Never reset the index without an explicit confirmation step.
- Never overwrite a Store file that could not be read.
- Never edit `.storage` by hand in tests. Use `hass_storage`.
- Never commit secrets, real entity IDs, exported house data or copyrighted standards. Validation exports stay outside the repo.
- Never print a banned string in CI logs.
- Never bypass a blocked website or paywall to get an equation. Log it as `evidence-needed`.

## 9. Disclaimers and license

- Use is subject to the Directive Labs Terms of Service (https://directivelabs.app/terms), linked from the README and NOTICE. They cannot add use restrictions that conflict with the open-source license.
- License: **Apache-2.0** (decided by the owner, 2026-10-04). LICENSE and NOTICE (naming Directive Labs) are committed before the first public pre-release.
- The README and the advice footer end with: "This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. A professional inspection is the reliable check." (`en-GB.json` may say "mould".)
