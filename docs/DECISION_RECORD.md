<!--
REDACTED PUBLIC COPY of the v1 decision record (CLAUDE.md §2.7; spec HA §7.20; ledger C-13).
- Personal names are replaced by "the owner".
- D-21's first-site list reads "the first site's calibration factor, climate zone, dew-point band and setpoints".
- The D-05 context row reads "HA cf example 2.0 = f 0.50 [R3-09, R8a-11]".
- Claim IDs resolve in docs/EVIDENCE_LOG.md.

Binding as annotated (CLAUDE.md precedence). Read with SPEC_v0.2.md §0.1–§0.3 and Part H:
- D-02 is CLOSED by the primary source (ASH-E-01 to ASH-E-13). All four classes ship; the VS-only contingency,
  MATERIAL_CLASS_SUBSTITUTED and the D-07 / D-17 "W/SQ unconfirmed" rows are obsolete.
- The owner approved SO-1 to SO-8 as recommended on 2026-10-05; the decisions they change (D-02, D-03 rationale, D-04,
  D-05, D-07, D-08, D-11, D-12, D-13, D-14, D-15, D-17, D-19, D-21) are read as amended by the spec.
- D-20 is decided: Apache-2.0. Repository: AxiomDev135/mold-watch (private working repository; the public repository will be AxiomDev135/hygrisk after the D-19 rename). Minimum Home Assistant: 2025.11.0.
- The open questions at the end were answered by the owner decisions of 2026-10-04 and are kept for the record.
-->

# Hygrisk Phase 2: decision record (judge, 2026-10-04)

Binding v1 design decisions written by the Phase 2 judge after scoring 3 independent proposals (`claude/product/mold/PHASE2_PROPOSALS_2026-10-04.md`). The spec sections (`SPEC_v0.1.md`) are built from this. Status: DRAFT until the owner approves the spec.

## Proposal scores (1–5)

| Angle | Evidence | Robustness | Usability | Notes |
|---|---|---|---|---|
| Evidence-first | 5 | 4 | 3 | Strongest on evidence. Citations checked against R2/R3/R7/R8 hold up. It labels PROVEN/INFERRED/NIR carefully and has a correct build-blocker list, and it alone sees that ASHRAE sets W=1 for the S/MR/R classes, so only VS is fully computable today (R2a-21, R2a-05). Its three-series architecture (lower bound, estimate, worst plausible) and its 'never low from air alone' rule are adopted. Flaws: (1) Its test vectors copy R2a-04's rounded values (80.0 at 15 and 20 °C). The formula gives 80.04, and 79.91 at 17 °C, so exact asserts would fail or hide a sign error. (2) The garage worst case uses f = 0 (outdoor air), which no source supports. (3) Its worst-plausible series takes the coldest surface, which under-states growth when the cold bound is below the air dew point: at 100 % surface RH, growth speeds up as temperature rises, through the -0.68 ln T term (R2a-06). (4) On a parameter change it recomputes from only 30 days, which throws away earlier accumulated index. (5) It gives no output that is valid everywhere, so many spaces sit at 'uncertain'. (6) It allows 'low (room air only)' for exterior rooms with no outdoor sensor, which is false reassurance (R2a-45, R9a-06). |
| Robustness-first | 4 | 5 | 2 | Best at operations: clock hours in UTC; processed hours never re-run; a site-level 365-day ground reference; per-input freshness with a joint T+RH frozen test; a thermal-inertia cold bound; and NEAR_GRADE_COLDER, RIM_ESTIMATE and HIDDEN_INTERFACE flags. Repairs issues and the exact flag-text table are adopted. Its insight that the coldest point is not always the worst (VTT gives no growth at or below 0 °C) is right and is grafted in as the per-hour growth-maximizing cautious series. Flaws: (1) It treats the f band [0.50, 0.77] as the estimate. 0.77 is a 1930s uninsulated wall at standard Rsi (R3-16), not a warm bound, and the band would put most exterior rooms at 'uncertain' every winter. (2) It feeds a +/-5 %RH / +/-0.6 °C worst-case corner into the time-integrated index every hour. That tolerance was measured only at 30 % and 70 % RH (R8b-10), so this double-counts a systematic worst case and guarantees alarm fatigue. (3) A 0.5-index hysteresis uses model error (R2a-13) as a noise band and delays category changes by weeks. (4) It backfills by default from long-term-statistics means of RH, an averaging error that is not in the research. (5) Its many design parameters are honestly labelled but add complexity. |
| User/HA-first | 4 | 3 | 5 | Best product thinking. The always-valid critical surface temperature (the surface temperature at which this material reaches RHcrit at the current air dew point, needing only air T and RH) is adopted as a primary entity. Also adopted: the two binaries 'elevated' (certain) and 'possible' (cautious); a maximum of 3 translatable advice keys; ventilation advice that depends on the outdoor dew point (R6a-18 to R6a-20); hemisphere-neutral wording ('least sunny roof slope'); the record-surface-reading action; and the sensor tolerance shown as instantaneous bands instead of being pushed into the index. Flaws: (1) Its bracket reports 'uncertain' whenever the bounds differ, which loses the honest 'at least elevated' answer. (2) The attic cold bound min(attic air, outdoor) can yield 'low', even though night-sky cooling below outdoor air is documented (R4b-30). (3) One config entry per space duplicates the outdoor and ground settings. (4) It allows a stale limit of 3 h for indoor sensors. (5) Its preset ranges (0.65-0.82) mix critical design criteria (R2b-38, R3-11) with wall performance. (6) It treats a single paired reading as calibration, although transients swing the factor widely (R8a-17). |

The decision record follows. It is written for Phase 3 and gives the reasoning and citations for each binding v1 decision.

# Directive Labs Hygrisk: v1 Decision Record (Phase 2, binding)

- **Date:** 2026-10-04.
- **Status:** awaiting the owner's approval of the spec.
- **Domain:** `dlabs_hygrisk`.
- **Scope:**
  - Advises only. It never controls a device.
  - Covers all six spaces.
  - Free and open source; installed as a HACS custom repository.

**Labels**
- **PROVEN:** taken directly from the cited claim.
- **INFERRED:** reasoned from the cited claims; the reasoning is given.
- **UNMEASURED:** not known.
- **NIR:** "NOT IN RESEARCH. Must be verified from the primary source before build."
- **DP:** design parameter. This is an engineering choice, not evidence. It is user-adjustable where stated, shown with its reasoning, and tuned during validation.

**Abbreviations used below**
- **EF** = the Evidence-first proposal.
- **ROB** = the Robustness-first proposal.
- **UH** = the User/HA-first proposal.
- **f** = temperature factor (f_Rsi). **T_g** = ground reference (annual mean outdoor air temperature). **Td** = air dew point.
- **Ts** = surface temperature. **RHs** = surface relative humidity. **To** = outdoor air temperature.
- **Ti** = indoor air temperature. **M** = mould index.
- **VS / S / MR / R** = the four material sensitivity classes: very sensitive, sensitive, medium resistant, resistant.

**Community-scope rule (applies to every decision)**
- Nothing in product behaviour, defaults or advice assumes a climate zone, region, altitude, country, building code, hemisphere or unit system.
- The test house appears only in `docs/examples/` and in the validation report.
- CI greps the source for house-specific strings (see the test brief).

---

## D-01 Verdict model: VTT mould index in the ASHRAE 160-2009 Addendum e form, for every space

**Decision**
- One time-integrated model judges every space: the VTT mould index.
- It steps hourly on surface temperature and surface RH, and starts from M = 0.
- The sensitivity class sets the parameters k1, A, B, C and RHmin.
- The decline coefficient k3 defaults to 0.1.

**Why**
- It is the only time-integrated model with published parameters and published decline [R2a-10, R2a-11, R2a-12].
- A current standard adopted it, and the 2021 edition still requires mould-index reporting [R2a-18, R2a-19, R9b-02, R2a-27].
- In field comparisons it matched observed mould better than the old 30-day 80 % rule [R2a-29, R2a-30].
- It is the only candidate whose equations are in the research set [R2a-03 to R2a-12].

**Label**
- The model and its parameters: PROVEN, though some parts are secondary citations [R2a-06, R2a-07].
- Live monitoring with it is off-label, because ASHRAE 160 is a design-analysis standard [R2a-25]: INFERRED.

**Alternatives rejected (all three proposals agreed)**

| Option | Outcome | Reason |
|---|---|---|
| Sedlbauer isopleths / WUFI-Bio | Rejected | The limit-curve values exist only as graphs [R2b-01; R2 not-found]. Some parameters were assumed [R2b-09]. No decline [R2b-12]. |
| MRD dose model | Rejected | Equations not accessed [R2a-39]. The field check could not validate it [R2a-40]. |
| Menneer air-tuned parameters | README context only | Tuned in-sample against occupant self-reports [R2a-44, R2a-45, R8b-13]. |
| 30-day mean surface RH vs 80 % | Disabled-by-default diagnostic only | Superseded; it was criterion (a) of three in 160-2009 (spot-check R8b-17) [R2a-16]. It over-flags [R2a-17, R2a-30]. |
| Zeng/Sautour isoline | Rejected | Agar medium, Shanghai species [R9a-32]. |

---

## D-02 Equation-fidelity gate: hard blockers before code

**What is unproven today**
- The RHcrit cubic signs are INFERRED [R2a-04].
- The minus sign of the C term in Mmax is INFERRED [R2a-09].
- The W and SQ terms of the growth equation could not be read cleanly [R2a-05].
- ASHRAE sets W = 1 for S, MR and R [R2a-21], so the S, MR and R classes depend on that unread term.

**Decision**
- Phase 3 starts with an evidence-gate task. It must open a cleanly typeset primary source for each of:
  - ASHRAE 160 Addendum e Eq. 6-2 to 6-7, or the 160-2021 equivalent;
  - Ojanen 2010 Eq. 1, 2 and 8.
- Each confirmed value is logged as a new claim ID, for example R2a-04b.
- If W and SQ cannot be confirmed:
  - v1 ships the VS class only;
  - every S default becomes VS (the more conservative choice), with flag `MATERIAL_CLASS_SUBSTITUTED`;
  - MR and R are hidden.
- If the RHcrit or Mmax signs cannot be confirmed, the build stops.
- Whether 160-2021 keeps M ≤ 3 is reference text only and does not block [R2a-28].

**Implementation rules**
- Compute in the log form, f = 168·exp(−0.68 ln T − 13.9 ln RH + 66.02), in float64.
- Never evaluate exp(−66.02) on its own, because of a known rounding hazard [R7-37].

**Pitfall: test vectors**
- Test vectors are recomputed from the formula, not copied from R2a-04's rounded list.
- Under the INFERRED signs: RHcrit(20) = 80.04, (17) = 79.91, (15) = 80.04, (10) = 82.03, (7) = 85.01, (5) = 88.02, (0) = 100.00.

**Label:** PROVEN (gap list from the R2 not-found section). **Winner:** EF, including its VS-only contingency.

---

## D-03 Three index series per space

Every space carries up to three series. Each series has its own M and its own hours-since-favourable timer.

**The three series**
- **L: room-air series.** Ts = air temperature. Always computed when the air inputs are valid.
- **E: best-estimate series.** Uses the best valid surface method for that hour (D-05). Unavailable where no valid estimate exists.
- **C: cautious envelope.** Each hour it takes the largest one-hour growth over candidate surface temperatures in [T_cold, T_warm], where T_warm = air temperature.
  - The candidates are a uniform grid of at least 201 points (DP) plus the air dew point clipped into the band.
  - If no candidate grows, C declines using its own timer.

**Why L is a floor**
- At the same vapour pressure, a colder surface has a higher RH [R3-32, R7-41]. So the room-air series is the floor for the coldest surface (INFERRED).
- The exception is surfaces near heat sources. They are flagged (EQUIPMENT_HEAT).

**Why C maximizes growth instead of using the coldest point**
- The coldest point is not always the worst. VTT allows no growth at or below 0 °C [R2a-19].
- At 100 % surface RH, growth gets faster as temperature rises, through the −0.68·ln T term [R2a-06]. So when the cold bound is below the air dew point, the worst surface is the one at the dew point (INFERRED).

**Own check of the candidate rule (INFERRED; depends on the INFERRED signs)**
- 9,697 random growing cases were tested.
- The candidate set came within 2 % of a 2,001-point grid maximum in 9,693 of them.

**C is labelled "cautious envelope", not a proven upper bound**
- Decline is not monotone in the timer: −0.00133/h in the first 6 h is faster than −0.000667/h after 24 h [R2a-11].
- So a real trajectory can, in principle, exceed C. Property-based tests measure how often and by how much.

**Sensor tolerance is NOT injected into any index series**
- The +/-5 %RH / +/-0.6 °C figure comes from one chamber test at 30 % and 70 % RH only [R8b-10].
- The sign of field error is unknown: creep reads high [R7-04, R7-11], contamination reads low [R7-12].
- Feeding a worst-case corner into the index every hour double-counts. Tolerance goes into instantaneous bands and confidence instead (D-12).

**Winner**
- EF's architecture, with ROB's per-hour maximization grafted into C.
- Rejected: ROB's sensor-error corners inside the index (above).
- Rejected: UH's bracket used only for ground-coupled spaces.

---

## D-04 Bands, verdict logic and no hysteresis

**Bands on the index scale (interior scale for all spaces)**
- low: M ≤ 1.
- watch: 1 < M ≤ 2.
- elevated: 2 < M ≤ 3.
- high: M > 3.

**Where the bands come from**
- The 1 and 2 edges are the Viitanen 2015 interior traffic light [R2a-42, R2b-17]. PROVEN.
- Splitting red at 3 is INFERRED. Index 3 is defined as "visual findings" [R2a-02], and M ≤ 3 is the ASHRAE design reference [R2a-18]. It is never shown as compliance.
- WHO calls M = 1 the relevant design choice in most cases [R1-38].
- Applying the non-interior +1 shift to crawl, attic or garage is not in the research. It is an option, off by default [R2a-42].

**Verdict (enum: low / watch / elevated / high / uncertain; unavailable when not valid)**
1. **Probe present:** band of the measured E series.
2. **Above-grade room with a valid E:** band of E. Confidence comes from the method (D-12).
3. **Spaces bracketed by L and C** (ground-coupled, crawl, attic, garage, and exterior rooms with no outdoor data):
   - if band(L) = band(C), report that band;
   - else if band(L) is watch or higher, report band(L) with the qualifier "at least";
   - else if band(C) is low and the space is not an attic, report low with the qualifier "bounded";
   - else report **uncertain**.
4. **Attic without a probe:** never "low". Night-sky cooling can take sheathing below outdoor air [R4b-30], and the size of that drop is NIR.
5. **Any ground-coupled space:** never "low" from L alone [R4a product rule; R2a-45].

**Near a band edge**
- If the index is within 0.5 of a band edge, the reason text says "near a boundary; model error is about +/-0.5" [R2a-13].
- There is no hysteresis. M already integrates over time. A 0.5 dead band would delay alerts by weeks, and +/-0.5 is model error, not noise.

**Winner**
- EF's verdict logic, plus UH's "high" band and its two binaries (D-13).
- Rejected: ROB's hysteresis.
- Rejected: UH's rule that reports "uncertain" whenever the bounds differ (it loses the "at least elevated" answer).

---

## D-05 Surface-temperature method per space

**Shared rules**
- **Order of preference:** measured probe > calibrated f > design preset > room air.
- **Regime gate for any outdoor-air f model:** used only when To < Ti in that hour, worked out from data, never from the calendar [R8a-15]. When To ≥ Ti:
  - E = L for that hour;
  - flag OUTDOOR_NOT_COLDER, with text saying surfaces cooled by air conditioning or by the ground are not covered [R4b-23].
- **The f model:** Ts = To + f·(Ti − To) [R3-04].
  - The research definition uses operative temperature [R2b-28]; the product uses air temperature (INFERRED approximation).
  - It is steady-state only [R3-05].
- **C's outdoor cold side uses thermal inertia:** min(hourly To, 24-h mean To). The 24-h window is a DP (ROB graft) [R8a-17].

**Per-space methods**

| Space | E (estimate) | C cold bound | Default f and notes |
|---|---|---|---|
| Above-grade room, exterior wall | Probe > calibrated f > design preset, while To < Ti | f = 0.50 | Preset preselected: "open exterior wall" f = 0.70, a design MINIMUM, not a typical value. The Belgian derivation gave ≥ 0.82 [R3-11, R2b-33, spot-check]. Alternative preset: "hidden spot (behind furniture, closet, corner)" f = 0.50, the lowest value in one building at Rsi 1.0 [R3-16, R3-17], low confidence. Context only, never defaults: 0.75 UK dwellings, secondary citation [R3-18]; 0.65 / 0.80 Estonia [R2b-38]; HA cf example 2.0 = f 0.50 [R3-09, R8a-11]. |
| Above-grade room, no exterior wall | E = L, medium confidence | n/a | Corner air can differ from mid-room air [R9a-27]. INFERRED. |
| Exterior room, no outdoor source | Unavailable | Unavailable | Verdict is "uncertain" unless L is watch or higher. Advice: add any outdoor temperature source. Rejects EF's "low (room air only)" [R2a-45, R9a-06]. ROB wins. |
| Bathroom | As for a room (exterior or interior) | As for a room | Plus the LIQUID_WATER flag. |
| Basement / below-grade / slab room | Probe only (mid-height on the below-grade wall, or the slab) | min(air, T_g, f 0.50 part for the above-grade portion while To < air) | The outdoor-air f model is disabled for the ground-coupled surface [R8a-16, R3-09]. The main problem is summer, when walls sit below the room-air dew point [R4a-38]. |
| Crawl space (sealed / vented / hybrid / unknown) | Probe only (rim joist or sill recommended [R4a-27]) | min(crawl air, T_g, f 0.50 rim estimate between crawl air and outdoor) | Flag RIM_ESTIMATE: no rim f data exist [R3 not-found]. Crawl air is not wood temperature: about 5 °C difference measured [R3-43]. |
| Attic (vented / unvented / unknown) | Probe only (sheathing on the least sunny slope, near the ridge [R4b-27, R4b-30]) | min(attic air, To) | C is shown as a diagnostic and drives the "possible" binary. The verdict is never low without a probe (D-04). NIGHT_SKY flag. |
| Garage | Probe only | min(air, T_g for the slab, f 0.50 for walls and door) | NO_SPACE_DATA flag. Confidence capped at low without a probe. ROB wins over EF's unsourced f = 0. |

**Calibrated f**
- Formula: f = (Ts − To)/(Ti − To) [R3-01, R3-09]. A user-entered HA cf converts as f = 1/cf.
- From a probe: median of hours with Ti − To ≥ 10 K over at least 7 days (DPs; EF).
- From the `record_surface_reading` action (UH):
  - one reading is a spot check only;
  - it becomes the calibrated f only after at least 3 qualifying readings on different days (DP).
- Reason: the factor swings widely under transients [R8a-17].

**Rejected**
- ROB's [0.50, 0.77] band as the estimate. 0.77 is an uninsulated 1930s wall at Rsi 0.13 [R3-16], not a warm bound.
- U-value input. It is 1-D only, and thermal bridges dominate [R3-05]. Deferred to v1.1.

---

## D-06 Ground reference T_g (hemisphere-neutral)

**Decision**
- T_g = annual mean outdoor air temperature, with no +1 °C added [R3-33].
  - The soil rule adds about 1 °C, with +0.9 to +1.4 °C measured [R3-36].
  - Using the colder value is the conservative side (INFERRED).
- **Sources, in priority order:**
  1. A user-entered value in any unit. Help text: "your national weather service's climate normal for the nearest station". No agency is named in the UI.
  2. Learned from at least 365 daily outdoor means with at least 90 % day coverage (DPs).
- **No seasonal (Kusuda) damping in v1.** It would need soil diffusivity and depth, which users cannot supply [R3-34, R3-39].
- Building heat is ignored, which makes the bound conservative in summer [R3-33].
- **Flag NEAR_GRADE_COLDER** when the 30-day outdoor mean is below T_g (ROB graft).
  - Shallow soil follows the air: the amplitude is 54-67 % at 1.2 m, lagging 24-36 days [R3-39].
- **If T_g is missing:** C is unavailable in ground-coupled spaces, so they can never show "low".

**Label:** INFERRED. **Winner:** ROB/UH learned-or-entered approach; explicit entry takes precedence because it is configuration.

---

## D-07 Material defaults and decline

**Default classes**
- **Crawl and attic: VS.** Untreated framing [R2a-22]. Pine sapwood was tested as VS [R5-24].
- **Room, bathroom, below-grade and garage: S.** Paper-faced board and wood-based boards [R2a-22].
  - Interior drywall was never tested [R5-19].
  - Soiled materials go down to 75-80 % [R1-12].
- **MR is user-selectable** for clean bare concrete or tile [R2a-22].
  - A "dusty or soiled surfaces" option maps MR to S: dusty concrete grows from about 78-80 % [R5-34], and soiling forms a nutrient layer [R1-33]. INFERRED; UH graft.
- **If D-02 fails, S becomes VS.**

**Decline**
- k3 = 0.1 everywhere. It is ASHRAE's value when no test data exist, and Ojanen's "almost no decline" [R2a-23, R2a-12].
- Selectable: 0.25, 0.5 and 1.0 [R2a-12], and 0.3 (taken from spruce) [R2a-33], each shown with its source.

**Flag MATERIAL_ASSUMED** is always on. VTT's authors say a material's class is hard to estimate without testing [R5-27, R8b-27].

**Label:** PROVEN class definitions; INFERRED mapping of each space to a class. **Winner:** unanimous, plus EF's contingency.

---

## D-08 Psychrometrics, units and altitude

**Formulas**
- Saturation pressure: e_w = 6.112·exp(17.62t/(243.12+t)) hPa, valid −45 to +60 °C, uncertainty ≤ 0.6 % [R3-30, R7-18]. These are the same constants as HA core [R8a-01].
- Over ice: 22.46 / 272.62, used for the frost display only (noted in R3-30).
- Air dew point: Magnus inversion [R7-40].
- Surface RH: RHs = 100·e/e_w(Ts) [R3-32, R7-41].
  - If RHs > 100: clamp to 100 and raise the condensation flag.
  - This assumes the surface vapour pressure equals the room air's. That is stated, and it fails near local moisture sources and in corners [R9a-27].

**Units**
- Every temperature input is converted live from its own unit with HA's TemperatureConverter, so any mix of °C, °F and K works [R8a-05].
- Humidity must be in % and within 0-100, otherwise the input is invalid [R8a-05].
- Outputs are native °C with device_class temperature, so HA displays them in the user's unit system.
- Temperature differences (margins) carry no temperature device_class. The integration converts them itself (×1.8, no offset). *Amended by O-14 (adopted by the owner, 2026-10-07): differences are native °C with device_class TEMPERATURE_DELTA and the unit system's unit suggested at first registration; HA converts them (×1.8, no offset). Never the temperature device_class.*

**Code rules**
- No int() truncation [R8a-04].
- No truthiness test on 0.0 [R8a-09].
- NaN and infinity are rejected (DLabs Thermostat precedent).

**Altitude and pressure**
- No input. RH ratios and Magnus dew point do not use pressure, and the enhancement factor cancels [R7-18].
- The product must not output humidity ratio or enthalpy, the quantities that need pressure [R8a-31]. INFERRED.

**Out-of-range hours**
- Any input or Ts outside −45 to +60 °C makes that hour invalid (OUT_OF_RANGE).
- Hours with Ts > 50 °C are held: no growth, no decline. This is a DP. Fungi grow at 0-50 °C [R1-17, R2b-06], and no upper limit for VTT was found [R2 not-found].

**Winner:** unanimous.

---

## D-09 Hourly aggregation, scheduling and serialization

**Decision**
- **Clock hours in UTC**, so daylight-saving changes play no part (ROB).
- Hourly inputs are time-weighted means of air temperature and **vapour pressure**, never of RH, because RH is nonlinear in temperature (INFERRED).
- Outdoor temperature and probe values are also time-weighted.
- **An hour is valid** if every required input had a fresh value for at least 30 min of it (DP).
- **Scheduling:** event-driven sampling, plus a 60 s heartbeat that closes hours even when sensors are quiet.
- **Serialization:** one asyncio lock per config entry.
- A processed hour is never re-run, which also guards against clock jumps.

**Basis:** a 1-hour step correlated best [R7-31], and the standard accumulates hourly [R2a-18, R7-29].

**Known limitation (stated):** hourly means smooth out short peaks. Lab work shows no substantial regrowth for fluctuations faster than about 4 h [R1-28], so this is acceptable for the index (INFERRED).

---

## D-10 Freshness: stale and frozen inputs

**Stale (`last_reported` too old)**
- More than 2 h for sensors; more than 3 h for weather or outdoor entities. These are DPs.
- Reason: some sensors report only once an hour when values are steady [R7-07].

**Frozen (`last_changed` too old)**
- Neither temperature nor RH has changed for more than 24 h. A joint test cuts false alarms in stable spaces. DP.

**Other bad inputs**
- unknown, unavailable, non-numeric, NaN, wrong unit or out of range all become None.

**Rules**
- Never 0.0.
- Configuration reads (material, T_g, presets) are not freshness-checked.
- Core mold_indicator has no age check at all [R8a-07, R7-20].

**Winner:** ROB. UH's 3 h limit for indoor sensors is rejected as looser than needed.

---

## D-11 Gaps, persistence and restarts

**Gaps**
- A missing or invalid hour pauses every series: no growth, no decline, and the timers do not advance.
- Counting gaps as dry would invent decline. Carrying values forward would invent growth [R7-30]. No published gap guidance exists [R7 not-found].
- The index entities go unavailable while required inputs are invalid.

**Store** (HA Store, versioned with migrations, written at each hour close and at shutdown)
- Per space:
  - M and the timer for each series;
  - the open-hour accumulator;
  - the last processed hour;
  - a 30-day hourly ring buffer of Ti, e, To, Ts per series, method and validity bit;
  - calibration samples;
  - a parameter hash;
  - the model version.
- Per site: about 400 daily outdoor means, and a 24-h outdoor buffer.
- Sensor entities use RestoreSensor for display only. The Store is the source of truth.

**Restart**
- Missed hours are backfilled in order from the recorder's raw states, using exactly the live method.
- Hours while HA itself was down have no data anywhere, so they stay paused. (HA PLATFORM fact, to verify in Phase 3.)
- Backfill from long-term statistics (hourly mean T and mean RH) is opt-in and used only for warm-up at first setup. It is labelled "approximate": averaging RH introduces an error whose size is NIR (EF wins over ROB).

**Parameter changes**
- M is kept and PARAMS_CHANGED is raised (ROB).
- The `recompute_from_history` action re-runs the stored history on request.
- EF's automatic recompute from 30 days is rejected: it throws away earlier accumulated index, which under-states risk.

**History flags**
- HISTORY_SHORT for the first 30 days, because M0 = 0 is an assumption [R2a-33].
- DATA_GAPS when coverage over 30 days is below 90 %; HISTORY_BROKEN after a gap of more than 72 h. DPs.
- Reset action (with confirmation) restarts the index from 0.

---

## D-12 Confidence, method, validity and sensor tolerance

**Confidence enum: high / medium / low / none**
- **high:** fresh probe, at least 30 days of history, coverage of 90 % or more.
- **medium:** calibrated f; a probe with short history; an interior room.
- **low:** design preset, bracket, or room air only.
- **none:** not valid.
- Any active data-quality flag drops confidence one level (ROB).
- The 30 days and 90 % are DPs. The monthly basis is INFERRED from [R2b-27, R2b-32].

**Surface method enum:** measured / calibrated / design / room_air / bounded (EF's labels).

**Sensor tolerance (UH)**
- Default +/-5 %RH and +/-0.6 °C, from the independent chamber test [R8b-10]. User-editable.
- Shown as low/high attributes on surface RH, dew point and critical surface temperature, using corner propagation [R7-42].
- It feeds confidence only, not the index (D-03).
- SENSOR_RANGE flag when RH > 80 %. Specs often stop at 80 %, and readings creep upward above it [R7-04, R7-08].
- An RH offset and the date of the last salt check can be stored per sensor.
  - Salt references [R7-21, R7-22]: NaCl 75.47 / 75.29 % and MgCl2 33.07 / 32.78 % at 20 / 25 °C.
  - KCl only at 20 °C (85.11 %); its 25 °C value is unconfirmed (spot-check R7-23).
  - Shown with WMO's caution about field salt checks [R7-15].

**Validity flags**
- Each is a translatable code with plain-English text.
- The set is ROB's table plus EF's cold-wall wording and UH's wet-room text:
  - SURFACE_ESTIMATED, AIR_ONLY, OUTDOOR_NOT_COLDER, NO_OUTDOOR_SOURCE;
  - GROUND_COUPLED_NO_PROBE, GROUND_REF_MISSING, NEAR_GRADE_COLDER, HIDDEN_INTERFACE;
  - VENT_ADDING_MOISTURE, NIGHT_SKY, RIM_ESTIMATE, EQUIPMENT_HEAT;
  - INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, SENSOR_RANGE;
  - HISTORY_SHORT, DATA_GAPS, HISTORY_BROKEN, BELOW_FREEZING, OUT_OF_RANGE;
  - MATERIAL_ASSUMED, MATERIAL_CLASS_SUBSTITUTED, LIQUID_WATER, NO_SPACE_DATA, PARAMS_CHANGED, NEAR_BOUNDARY.

---

## D-13 Entities (one HA device per space, plus one site device)

**General rules**
- Names come from the user's space name.
- Entities use has_entity_name and translation keys.
- unique_id is built from the config entry or subentry ID plus a key.
- No entity_id is hardcoded anywhere.

**Primary entities (enabled by default)**
- **Mold risk** (enum). Attributes: reason codes, qualifier (at_least / bounded), the band source.
- **Mold index** (0-6, 2 decimals, state_class measurement). The best available series. Attributes: series used, +/-0.5, class, k3, hours by method.
- **Mold index, room-air bound** (L).
- **Mold index, cautious** (C), where it applies.
- **Critical surface temperature** (UH).
  - The surface temperature at which this material's RHcrit is reached at the current air dew point, solved iteratively because RHcrit depends on temperature [R2a-04, R2a-20].
  - Valid in every space and climate from air T and RH alone. Attribute: tolerance band.
- **Surface relative humidity** (best available, instantaneous hourly). The name says "surface".
- **Surface temperature used** (attribute: method).
- **Air dew point.**
- **Dew-point margin** (surface minus dew point, as a temperature difference; device_class TEMPERATURE_DELTA per O-14, adopted 2026-10-07).
- **Condensation** (binary, moisture). On best-available Ts ≤ Td.
- **Mold risk elevated** (binary, problem). On when the verdict is elevated or high (UH's "certain" alarm).
- **Mold risk possible** (binary, problem). On when C is elevated or high (UH's cautious alarm).
- **Confidence** (enum).
- **Data problem** (binary, problem). Stays available while risk entities are unavailable, so users can alert on it.
- **Result limited** (binary, problem). On when any validity flag is active; flags listed in an attribute.
- **Advice** (enum key; ≤ 255 characters; full text comes from translations).

**Diagnostic entities**
- Surface method.
- Condensation possible (on C).
- Hours above RHcrit in the last 30 days, for C and E [R2b-25].
- 30-day mean surface RH (disabled by default; labelled "superseded design criterion") [R2a-16].
- Data coverage over 30 days.
- Input ages (disabled by default).
- Wood EMC estimate for crawl and attic (disabled by default) [R5-02, R5-06].
- Ventilation adding moisture (crawl) [R4a-09].
- Outdoor air drier (needs outdoor RH) [R6a-19, R6a-20].
- Bathroom dew-point rise vs a reference room (EF; no threshold) [R4b-10 weak].
- Duct condensation, if a duct probe is configured [R4b-23].
- Calibrated f and the equivalent HA calibration factor [R3-09].
- Model version.
- Reset index button.

**Site device**
- Ground reference (attributes: source and days of data).
- Thermal regime: outdoor colder / similar / outdoor warmer / unknown. Worked out from data.
- Outdoor data status.

---

## D-14 Config flow

**Structure: one site config entry plus one subentry per space (ROB)**
- The site entry holds:
  - optional outdoor temperature (sensor or weather entity) and optional outdoor RH;
  - optional T_g, with unit;
  - default sensor tolerance.
- **HA PLATFORM:** config subentries must be verified in Phase 3, and the minimum HA version declared in hacs.json.
- **Fallback:** one entry per space, with an optional shared site entry.

**Each space**
- **Required:** space type (6), name, air temperature, air RH.
- **Space details:**
  - Room / bathroom: exterior wall (yes / no / not sure, where not sure = yes); ground contact (no / below-grade / slab); spot preset; probe.
  - Crawl: sealed / vented / hybrid / unknown.
  - Attic: vented / unvented / unknown.
  - Optional for any space: probe, duct probe, wood MC sensor, equipment entity or a "near equipment" checkbox, bathroom reference room.

**Options**
- Material, with "Why this default?" text and its citation.
- Soiled toggle, k3, band scheme.
- Stale and frozen limits.
- Tolerance, RH offset and salt-check date.
- Calibrated f or HA cf.

**Other rules**
- Every omitted field degrades to the documented fail direction (D-17).
- A Repairs issue is raised when a linked entity disappears or changes to an invalid unit.

---

## D-15 Advice

**Format**
- Translatable keys only. At most 3 per space, in priority order:
  1. data problem or not valid;
  2. condensation now;
  3. high or elevated;
  4. watch;
  5. ventilation adding moisture;
  6. uncertain, naming the one measurement that would settle it;
  7. low.
- Each key carries an evidence grade: field / lab / modelled / guidance / vendor [R6b product].

**Content rules**
- "Ventilate" appears only when the outdoor dew point is below the indoor dew point [R6a-18 to R6a-20].
- Region-neutral wording: "least sunny roof slope", "your national weather service". No brands. No agency presented as universal.
- Liquid water: "dry within 24-48 hours". The source, US EPA [R4b-09], is named only in the README.
- Agency air-humidity figures appear only as an optional reference attribute (default: none), each labelled as air RH with its jurisdiction:
  - US EPA < 60 %, ideally 30-50 % [R6a-01];
  - US CDC ≤ 50 % [R6a-03];
  - NYC < 65 % [R6a-05];
  - ASHRAE position document 15 °C / 60 °F dew point [R6a-06, R9b-08].
  - Equivalents in other countries were not researched.
- Every advice set ends with the footer: "This is a moisture-risk estimate from sensors, not a mould test. It cannot see inside walls. A professional inspection is the reliable check."

---

## D-16 Space-specific extras

**Bathroom**
- Index as for a room.
- LIQUID_WATER flag [R5-09, R4b-09].
- Dew-point rise vs a reference room (no threshold).
- The 50 / 20 cfm exhaust rates appear only in the README, labelled as US code (ASHRAE 62.2-2022) and not as mould outcomes [R4b-01, R4b-02].

**Crawl**
- VENT_ADDING_MOISTURE: outdoor dew point above crawl air temperature or above C's Ts [R4a-09, R4a-18].
- HIDDEN_INTERFACE for sealed and unknown crawls [R4a-21].
- EQUIPMENT_HEAT, qualitative only; the size of the bias is NIR [R7-17].
- A hybrid crawl gets both the ventilated and the sealed flags [R6b-44].
- Optional measured wood MC, shown against labelled reference lines with no single verdict:
  - mould above 15-18 % [R5-14];
  - BSC 16 / 19 % [R4a-24];
  - IBACOS 17 % [R4a-28];
  - 19 % [R4a-17];
  - ≤ 20 % decay margin [R5-08].
  - Meter caveats [R5-39, R7-27].

**Attic**
- NIGHT_SKY flag.
- Duct-probe condensation.

**Basement**
- HIDDEN_INTERFACE flag for poly-faced or insulated walls [R4a-41, R6b-20].

**Garage**
- NO_SPACE_DATA and LIQUID_WATER flags.

---

## D-17 Fail directions (binding)

| Input or condition | Behaviour | Direction |
|---|---|---|
| Air T or RH invalid | Risk and index entities unavailable; series paused; reason shown | Never 0, never "low" |
| Outdoor missing | E and C (outdoor parts) off. Exterior-wall rooms show "uncertain" unless L ≥ watch. | Cannot under-state the floor |
| Outdoor ≥ indoor | E = L for that hour, with flag | Labelled. AC-cooled surfaces need a probe. |
| T_g missing | Ground-coupled C unavailable | Verdict cannot be "low" |
| Probe stale | Falls back to the next method, with flag | Labelled |
| Gap | Paused | Neutral |
| RH > 80 % | Flag only | Sign of the sensor error is unknown [R7-04, R7-12] |
| Ts > 50 °C | Hour held | Neutral |
| W/SQ unconfirmed | VS substituted | Conservative |

---

## D-18 Must not claim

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

---

## D-19 Naming, domain and conflict check

**Decision**
- Name: "Directive Labs Hygrisk" (the name at the time of this record). Name checks: kept in the private record.
- Domain: `dlabs_hygrisk` (was `dlabs_mold_watch` until the 2026-10-07 rename), matching `dlabs_thermostat`.
- US spelling in the domain and in en strings. An en-GB translation may say "mould".

Name checks: kept in the private record.

---

## D-20 License (recommendation; the owner decides)

**Recommendation: Apache-2.0.**
- Explicit patent grant.
- Section 6 grants no trademark rights, which protects "Directive Labs".
- A NOTICE file can carry the disclaimer and the source list.
- HA core uses Apache-2.0.

**Alternative:** MIT, which matches the DLabs Thermostat source README.

**Directive Labs Terms and Conditions**
- Linked from the README and NOTICE.
- They can restate no-warranty terms and govern the brand and support, but they cannot add use restrictions that conflict with the open-source license.
- INFERRED; not legal advice. Counsel review is recommended.

---

## D-21 Community-scope enforcement

- No calendar months anywhere. Regime and T_g come from data.
- Coverage is honest across six climate groups: hot-humid, mixed-humid, marine, cold / very cold, dry, and tropical / southern-hemisphere.
- The README has a climate evidence map listing the thin spots:
  - no mould-model validation in dry or tropical climates;
  - no VTT field validation in crawls, basements or mixed-humid climates [R2 not-found];
  - below-grade field data are cold-climate only [R4a-41, R4a-44];
  - US crawl data come mostly from the Southeast [R4a-01 to R4a-08];
  - the NC vented-vs-closed figures cover one summer (2003) only [R4a-06, spot-check].
- Codes and agencies are cited as references, each with its jurisdiction. Equivalents in other countries are "not researched".
- None of these may become a default:
  - the first site's calibration factor, climate zone, dew-point band and setpoints;
  - any room name.


## Open questions for the owner

1. Equation blocker: the VTT signs and the W/SQ terms can only be confirmed from a clean copy of the standard. Will you buy ASHRAE 160-2021 (or the 160-2009 Addendum e) so Phase 3 can confirm them? If not, v1 ships with only the 'very sensitive' material class for every space. That is more cautious, and the screens will say so.
2. License: Apache-2.0 (recommended: it includes a patent grant and gives no rights to the Directive Labs name) or MIT (matches DLabs Thermostat)? Also, where is the official text or link for the Directive Labs Terms and Conditions? Are you OK with a lawyer checking that it fits an open-source license?
3. GitHub: which owner or organization, and which repo name, should Hygrisk live under? It cannot be submitted as a HACS custom repository until this exists.
4. Minimum Home Assistant version: is it OK to require a recent HA release so each space can be a sub-entry under one 'site' setup (outdoor sensor and ground temperature entered once)? The alternative is one separate setup per space, which works on older HA.
5. First test site, Phase 4: can we tape 2-3 inexpensive contact temperature probes temporarily (crawl rim joist or sill, one below-grade wall, one exterior corner) for the 2-4 week side-by-side run? Without them we can confirm only that the software behaves correctly, not that its surface estimates are right.