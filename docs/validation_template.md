# Community validation report (template)

Thank you for helping test Directive Labs Hygrisk in a climate or building we have not
covered. Copy this file, fill it in, and attach it to a GitHub issue.

**Do not include personal data.** No address, town, postcode, coordinates, names, photos
of people, or entity IDs that contain a name or place. Describe the site by climate group
and building features only. Rename entity IDs in exports if they contain such details.

This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls.
A professional inspection is the reliable check.

## 1. Site

| Item | Your answer |
|---|---|
| Climate group (dry; cold or very cold; marine; mixed-humid; hot-humid; tropical; other) | |
| Hemisphere (northern / southern) | |
| Building type (slab-on-grade, masonry, timber frame, manufactured home, apartment, other) | |
| Approximate building age (decade) | |
| Heating and cooling (type only; no brands needed) | |
| Hygrisk version | |
| Home Assistant version | |

## 2. Spaces

One row per space you set up.

| Space label (generic, e.g. "space 1") | Space type (room, bathroom, basement / below grade / slab, crawl space, attic, garage) | Exterior surface (yes / no / not sure) | Ground contact (none / below grade / slab / not sure) | Crawl type, if any | Probe fitted (yes / no) |
|---|---|---|---|---|---|
| | | | | | |

## 3. Sensors

One row per sensor. The steady-state report interval is how often the sensor reports when
the value is not changing. Find it in the sensor's history: the typical gap between rows
during a quiet period. It decides whether the default stale limit fits your sensors.

| Role (air temperature, air humidity, probe, outdoor temperature, outdoor humidity) | Sensor model | Connection (Zigbee, Z-Wave, Wi-Fi, Bluetooth, Thread, weather service, other) | Steady-state report interval | Unit reported (°C, °F, K, %) |
|---|---|---|---|---|
| | | | | |

## 4. Replay export

Run the replay tool on a **copy** of your recorder database (preferred), or on a history CSV
export. The tool only reads its input and writes a new CSV, one row per UTC hour.

```bash
python tools/replay.py --input recorder_copy.db --config space.yaml --out results.csv
```

- Use a copy of the database, never the live file.
- A CSV export has no units and no "last reported" times: every hour is marked ambiguous,
  and the config must list each entity's unit.
- Before sharing, check that `space.yaml` and `results.csv` hold no names, places or
  personal entity IDs.

| Item | Your answer |
|---|---|
| Input type (database copy / CSV export) | |
| Number of hours replayed | |
| Ambiguous hours (from the tool's summary line) | |
| Stale-ambiguous hours (CSV only) | |

## 5. What the integration showed

| Item | Your answer |
|---|---|
| Share of hours where the risk entities were unavailable (not valid) | |
| Share of hours with the verdict `uncertain` | |
| Ground-coupled spaces without a probe: how often the verdict was `uncertain` or "at least" | |
| Data problem flags seen, and why (from the flag reasons) | |

## 6. Optional: probe data and observations

- Probe placement (for example: coldest corner of an exterior wall, on the rim joist, under
  the roof deck). No photos with people or identifying details.
- Spot surface readings you recorded with `record_surface_reading` (method: contact or
  infrared), if any.
- What you observed at the surfaces during the period (for example: no visible change,
  staining, condensation). An observation is not a lab result; describe what you saw.

## 7. Anything else

Problems during setup, confusing text, or behavior that surprised you.
