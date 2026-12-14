# VM test kit (spec Test T7)

Runs Directive Labs Hygrisk on a **throwaway Home Assistant VM** with fake sensors, before
any real house. It is one of the Gate 1 requirements (VM-1 to VM-14 pass; VM-15 is
reported only).

- **Never install `mw_test_fake` on a real Home Assistant.** It exists only to drive tests.
- Nothing here is shipped: HACS installs only `custom_components/dlabs_hygrisk`.
- Hours are real UTC clock hours, so a full run takes about **2 days**. Long-horizon behavior
  (ground-reference learning, the 30-day flags) is covered by the core tests and the replay
  tool, not here.

## 1. Set up the VM

1. Create a disposable Home Assistant VM (Home Assistant OS or Container), version
   **2025.11.0 or later**. Use the metric unit system to start.
2. Copy two folders into the VM's `config/custom_components/`:
   - `custom_components/dlabs_hygrisk` (the integration under test);
   - `vm_kit/custom_components/mw_test_fake` (the fake sensors).
3. Append [`configuration.yaml`](configuration.yaml) from this folder to the VM's
   `configuration.yaml`, then restart Home Assistant.
4. Check **Developer tools → States**: the `sensor.mw_test_*` and `weather.mw_test_*`
   entities exist, each in its own unit.

## 2. The fake sensors

Each fake keeps its own unit (°C, °F, K or %) whatever the unit system. Drive them from
**Developer tools → Actions**:

| Action | Fields | Effect |
|---|---|---|
| `mw_test_fake.set_value` | `entity_id`, `value`, optional `unit` | Publish a value (and change the unit, for the wrong-unit test) |
| `mw_test_fake.set_physical` | `entity_id` (several), `celsius` | Twins: one physical temperature, converted to each entity's own unit |
| `mw_test_fake.set_unavailable` | `entity_id` | State becomes `unavailable` until the next `set_value` |
| `mw_test_fake.set_interval` | `entity_id`, `seconds` | Re-write the unchanged state every N seconds (moves `last_reported`). **0 = silent**: no writes at all |
| `mw_test_fake.set_rounded` | `entity_id`, `rounded` | Publish at 0.1 precision (report-only scenario) |

Precision: Home Assistant writes a float sensor state with 15 significant digits (relative
error below 1e-14). The weather platform rounds its temperature to 0.1, so exact twin
comparisons use sensors, not the weather entity.

"Freeze at a value" means: keep the value and keep reporting (the default). The integration
must mark the input stuck once the frozen limit passes while conditions around it moved.

## 3. Spaces to create

Add one site entry (outdoor temperature `sensor.mw_test_outdoor_t`, outdoor humidity
`sensor.mw_test_outdoor_rh`), then one space per row. Variant A uses only the required fields;
variant B adds the outdoor source, outdoor RH and an entered ground reference.

| Space | Type | Air T | Air RH | Other |
|---|---|---|---|---|
| Room ext | Above-grade room, exterior surface yes, ground contact none | `sensor.mw_test_room_t` (°F) | `sensor.mw_test_room_rh` | — |
| Room twin | Same settings as Room ext | `sensor.mw_test_twin_t` (°C) | `sensor.mw_test_twin_rh` | twin of Room ext |
| Bathroom | Bathroom, exterior surface no, ground contact none | `sensor.mw_test_bath_t` | `sensor.mw_test_bath_rh` | — |
| Basement | Basement / below grade | `sensor.mw_test_base_t` | `sensor.mw_test_base_rh` | — |
| Crawl | Crawl space, type vented | `sensor.mw_test_crawl_t` (°C) | `sensor.mw_test_crawl_rh` | room above: Room ext |
| Attic | Attic | `sensor.mw_test_attic_t` (K) | `sensor.mw_test_attic_rh` | — |
| Garage | Garage | `sensor.mw_test_garage_t` | `sensor.mw_test_garage_rh` | — |
| Slow | Above-grade room, exterior surface no | `sensor.mw_test_slow_t` | `sensor.mw_test_slow_rh` | reports every 3.5 h (VM-13) |

## 4. Scenarios

Record each result in the table in section 5. "Hour close" means the first heartbeat after
the UTC hour boundary.

### VM-1 All six space types
- **Steps:** create the spaces in variant A; check entities and flags. Then reconfigure to
  variant B.
- **Pass (A):** entities exist for every space. Flags: `night_sky` (attic),
  `no_space_data` (garage), `no_outdoor_source`, `ground_ref_missing` (ground-coupled spaces).
  `rim_estimate` is **not** present (crawl C is unavailable).
- **Pass (B):** as A, plus `rim_estimate` (crawl), and ground-coupled C available.

### VM-2 Unit mix
- **Steps:** keep Room ext (°F) and Room twin (°C) on `set_physical` with the same values for
  each change (air T and RH). Run at least 6 hours. Switch the unit system to US customary
  and back during the run.
- **Pass:** `mold_index`, `index_room_air` and `index_cautious` of the twins agree within
  1e-9. Absolute temperatures follow the unit system. Temperature differences
  (`dew_point_margin`) keep the unit they were registered with after a unit-system switch;
  changing their unit in the entity settings converts ×1.8 with no offset.
- **Report only:** repeat with `set_rounded` on; report the differences.

### VM-3 Pulled sensor
- **Steps:** `set_unavailable` on `sensor.mw_test_room_rh`.
- **Pass:** at the next heartbeat the risk and index entities of Room ext are unavailable;
  **Data problem** is on and available; no entity shows 0.

### VM-4 Silent sensor
- **Steps:** `set_interval` 0 on `sensor.mw_test_bath_t` (no change of state).
- **Pass:** the input becomes stale after the stale limit (2 h by default), within one
  heartbeat, not before.

### VM-5 Frozen sensor
- **Steps:** set the frozen-limit option to 1 h (the minimum). Keep `sensor.mw_test_base_t`
  and `sensor.mw_test_base_rh` constant while reporting; move the outdoor temperature.
- **Pass:** `input_frozen` once the limit passes; risk and index entities unavailable.

### VM-6 Restart mid-hour
- **Steps:** restart Home Assistant at about :30 past the hour.
- **Pass:** the accumulator is restored; that hour is valid only with at least 30 min of
  coverage; index entities show the stored values at once; instantaneous entities stay
  unavailable until the first valid hour closes.

### VM-7 Unload 3 h
- **Steps:** add a **second site entry** (the control) with the same spaces and sensors.
  Disable the test entry for 3 h, then enable it.
- **Pass:** after backfill the test entry equals the control on unambiguous hours (index
  values within 1e-12). The number of ambiguous hours is reported in diagnostics.

### VM-8 Weather outage
- **Steps:** switch the site's outdoor source to `weather.mw_test_weather`, then
  `set_unavailable` on it for 4 h.
- **Pass:** `no_outdoor_source` on; an exterior-surface room without a valid probe shows
  `uncertain` unless its room-air band is watch or higher; it recovers when the weather
  returns.

### VM-9 Regime flip
- **Steps:** `set_physical` the outdoor temperature well above the indoor temperatures.
- **Pass:** `outdoor_not_colder` on; E equals L; the site `thermal_regime` moves to
  `outdoor_warmer` once the 24-hour means differ by at least the regime band.

### VM-10 Ground reference entered vs learning
- **Steps:** enter the ground reference in °F on the site used by space A (Basement);
  leave a second site learning.
- **Pass:** A: ground-coupled C available. B: `ground_ref_missing`, the learning count shown
  from `valid_days_in_window`, and the verdict never `low`.

### VM-11 Repairs
- **Steps:** delete the fake entity used by one space (remove it from `configuration.yaml`
  and restart).
- **Pass:** a Repairs issue appears after the grace period; **Data problem** on.

### VM-12 Text
- **Steps:** read every advice and reason text shown on screen.
- **Pass:** plain English; no hard-coded units; no agency presented as universal. Signed off
  by the owner or a reviewer.

### VM-13 Slow reporter
- **Steps:** `set_interval` 12600 (3.5 h) on the Slow space's sensors.
- **Pass:** with the default stale limit the inputs go stale between reports and
  `input_stale` names them; raising the stale limit above 3.5 h clears it (Test H-24).

### VM-14 Reset
- **Steps:** press **Reset mold index** on Room ext; cancel in Repairs; press again; confirm.
- **Pass:** M unchanged after cancel; 0 after confirm.

### VM-15 Store size (report only)
- **Steps:** run ten spaces of mixed types for the kit duration.
- **Report:** the Store file size per space and per site
  (`config/.storage/dlabs_hygrisk.<entry_id>`). The 80-120 KB per space estimate is
  unmeasured (O-47).

## 5. Results

| Scenario | Date (UTC) | HA version | Pass / report | Notes |
|---|---|---|---|---|
| VM-1 A | | | | |
| VM-1 B | | | | |
| VM-2 | | | | |
| VM-3 | | | | |
| VM-4 | | | | |
| VM-5 | | | | |
| VM-6 | | | | |
| VM-7 | | | | |
| VM-8 | | | | |
| VM-9 | | | | |
| VM-10 | | | | |
| VM-11 | | | | |
| VM-12 | | | | |
| VM-13 | | | | |
| VM-14 | | | | |
| VM-15 (report) | | | | |

Do not paste real house data, entity IDs or addresses into this file; the kit uses
`mw_test_` entities only.
