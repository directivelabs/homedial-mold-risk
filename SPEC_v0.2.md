<!--
REDACTED PUBLIC COPY (CLAUDE.md §2.7; spec HA §7.20; ledger C-13).
- Personal names are replaced by "the owner" (the repository account handle is kept).
- D-21's first-site list reads "the first site's calibration factor, climate zone, dew-point band and setpoints".
- The D-05 context row reads "HA cf example 2.0 = f 0.50 [R3-09, R8a-11]".
- The site worked examples EX01 to EX03 are cited by ID only; their values live in docs/examples/example_vectors.json.
- Internal working paths are shortened to file names. The reference implementation (vtt_reference.py) is not committed
  (ledger C-50); tests/core/reference_impl.py is the committed, site-free port and tests/core/vectors.json the generic vectors.
- Claim IDs (R1…R9, ASH-E, TW08) resolve in docs/EVIDENCE_LOG.md.
Approval: the owner approved this spec for Phase 3 on 2026-10-05, including SO-1 to SO-8 as recommended and the O-57 ranges
(JOIST_OFFSET_K default 5, allowed 0–10 K; PROBE_FROZEN_MOVEMENT_K default 1, allowed 0.5–5 K). O-57 is CLOSED.
-->

# Directive Labs Hygrisk — Design Spec v0.2 (RECONCILED DRAFT)

- **Date:** 2026-10-04/05. **Status: APPROVED for Phase 3 (build), 2026-10-05.** The owner approved SO-1 to SO-8 (§0.3) as recommended, plus the O-57 ranges: `JOIST_OFFSET_K` default 5, allowed 0–10 K; `PROBE_FROZEN_MOVEMENT_K` default 1, allowed 0.5–5 K (DP; basis R3-43, R8b-10). O-57 is CLOSED.
- **Domain:** `dlabs_hygrisk` (renamed from `dlabs_mold_watch`, 2026-10-07, D-19) · **Repo:** `github.com/AxiomDev135/mold-watch` (private; public: `AxiomDev135/hygrisk`) · **License:** Apache-2.0 · **Minimum HA:** 2025.11.0.
- **What changed since v0.1:** an arbiter ruled on all 29 critic findings plus 17 more mismatches (46 rulings, Part H). Each section was re-edited, adversarially reviewed and fixed. A cross-section critic then checked them together (§0.4).
- **Evidence:** claim IDs (R1…R9, ASH-E, TW08) point to `claude/mold/research/`. Labels: PROVEN, INFERRED, UNMEASURED, NIR, DP.

## 0.1 Owner decisions (the owner, 2026-10-04) — these override anything below that conflicts

| Topic | Decision |
|---|---|
| Scope | All six spaces: room, bathroom, basement/below-grade/slab, crawl space (sealed/vented/hybrid), attic, garage |
| Control | Advise only. No device control in v1 |
| Release | Free, open source, HACS custom repository first |
| Name | Directive Labs Hygrisk (the name at the time of this spec). Name checks: kept in the private record. |
| Repo / license / HA floor | AxiomDev135/mold-watch · Apache-2.0 · 2025.11.0 |
| Community scope | Any climate, country and hemisphere. The test house is an example and the first install site only |
| Validation | No field run or probes in v1. Evidence-gate tests, core and HA tests, CI, the VM test kit, and a short install smoke test (with the owner's OK). Surface estimates are labelled unvalidated |
| ASHRAE source | Addendum e PDF read 2026-10-04 (ASH-E-01…13). Never commit the PDF or images of it |

## 0.2 Changes since the decision record (Part A)

- **D-02 equation gate: CLOSED.** The RHcrit signs, the Mmax C sign and the +0.14·W term are confirmed. The ASHRAE form has no SQ term. All four material classes ship. The VS-only contingency and MATERIAL_CLASS_SUBSTITUTED are not built [ASH-E-03…ASH-E-11]. Independent check: Part B's `vtt_reference.py` matches a separate implementation to 1e-15 over 120 random 60-day runs.
- **D-20 license:** Apache-2.0 (decided). **D-19 repo:** AxiomDev135/mold-watch. **HA floor:** 2025.11.0 (decided).
- **Test plan L6/L7:** the 2–4 week side-by-side run and the probes are replaced by an install smoke test (Part E).
- **New optional source:** TenWolde 2008 (TW08-01) gives the draft-160P 7-day < 98 % and 24-h < 100 % criteria. Candidates for a disabled-by-default legacy check.

## 0.3 Needs the owner's sign-off (changes to binding decisions)

| ID | What changes (plain English) | Recommendation |
|---|---|---|
| SO-1 | The 'Result limited' alarm should turn on only for problems you can fix or that are temporary (missing outdoor data, no ground reference, stuck or silent sensors, data gaps, equipment running). Today's rule turns it on for every space all the time, which makes it useless. Changes D-13. | Approve (CR-2). Phase 3 work on this entity waits for your answer. |
| SO-2 | Very cold and very hot hours stay valid instead of becoming data gaps. Frozen surfaces count as 'no growth, slow decline'. Surfaces above 50 °C are 'held'. Outdoor temperature is checked only for obvious sensor faults. Today's D-08 rule would throw away cold-climate winters and hot-attic afternoons. Changes D-08. | Approve (CR-5). The reference code and vectors V12/V25 already implement it. |
| SO-3 | The setup asks 'does any wall, ceiling or floor face outdoors or an unheated space' instead of 'exterior wall'. Crawl spaces get two extra cold-side checks (joists about 5 K below crawl air, and an optional link to the room above). Rooms must answer the ground-contact question, though 'not sure' stays allowed and treated cautiously. Changes D-05 and D-14. | Approve all three (CR-3, CR-4, ground contact Required with not_sure kept). |
| SO-4 | Verdict wording. When the room-air index and the cautious index are both low, the result reads 'low (bounded)'. One D-04 rule that can never fire is deleted. The 'model error ±0.5' text becomes 'the model's authors estimate about ±0.5 in lab tests; field accuracy is unknown', so it does not break the no-accuracy-claims rule. Changes D-04 (consistent with D-18). | Approve. |
| SO-5 | In crawl spaces, attics, garages and ground-touching rooms without a surface probe, the main 'Condensation' sensor shows unavailable rather than a guess from room air. The 'Condensation possible' sensor, using the coldest surface the range allows, is the alert there. When outdoor data drop out, the cautious index keeps running on a partial range marked 'partial'. Changes D-13. | Approve. Room air would otherwise say 'no condensation' while a rim joist or slab is wet. |
| SO-6 | Decision-record housekeeping, no behaviour change beyond the listed codes. Add three information-only flags (approximate warm-up hours, warm-up skipped, outdoor temperature from a weather service). Retire the never-used 'material class substituted' flag and the D-02, D-07 and D-17 contingency text, since the ASHRAE equations are confirmed. Replace the 1.3 calibration-factor example in D-05 with HA's docs example 2.0. Fix the D-15 footer to US spelling 'mold'. Record the 'Mold Watch LLC' trademark finding in D-19. Changes D-02, D-05, D-07, D-12, D-15, D-17 and D-19 (text). Also covered by this bundle: D-03's 'why the room-air index is a floor' rationale is corrected (it is not a floor below the dew point or at or below 0 °C), and D-21's committed public copies are redacted (no owner name or test-house values). | Approve as one bundle. Also confirm that D-02 is closed. |
| SO-7 | Saving and resetting. No 'restore last value' mechanism: saved index values reload from the integration's own store, and live readings stay blank until a fresh hour completes. If the saved file is corrupt, the index shows unavailable and a repair prompt asks before starting again from zero. The reset button asks for confirmation through a repair prompt and always resets the whole space. Changes D-11 (mechanism only). | Approve. If HA does not allow repair prompts for custom integrations, fall back to an action-only reset and drop the button. |
| SO-8 | Confidence. Today any data-quality flag drops confidence one level, including 'history under 30 days' and 'data gaps'. Those are already counted once, so every new space shows 'low' for its first month. The proposal counts them only once. Changes D-12. ALSO (b): the decision record says sensor tolerance should feed confidence (D-12 / D-03). The reconciled spec does NOT do that; tolerance is shown only as its own attribute, to avoid double-counting. This needs your sign-off too. | Approve CR-1, but it is not blocking. v1 ships the literal D-12 rule until you decide; the switch is a one-constant change. |

## 0.4 Cross-section check result

- Round 1: 8 blocker/major, 12 minor. Repairs applied to: sec_ha.md, sec_test.md ; CLAUDE_draft.md, sec_surface.md, sec_math.md.
- Round 2: 5 blocker/major, 14 minor. Repairs applied to: sec_math.md, spec_v02/, sec_ha.md.
- Round 3: 5 blocker/major, 16 minor. Repairs applied to: sec_ha.md, sec_test.md; CLAUDE_draft.md, sec_math.md, sec_surface.md.
- Round 4: 5 blocker/major, 10 minor.
- **After round 4:** its 5 serious findings are closed by binding amendments C-47 to C-51 (Part H, Part 3). Two were applied directly in the text (the PARAMS_CHANGED wording and the evidence-grade spelling). The other three are rulings Phase 3 applies before coding. The 10 minor findings from round 4 are listed in Part G for Phase 3.
- **Trend:** serious cross-section findings per round were 8 → 5 → 5 → 5, and they got narrower each round. The v0.1 reviews had found 112 issues, 9 of them blockers.

## Contents

- Part A — Decision record (D-01…D-21; superseded where §0.1–0.3 or Part H say so)
- Part B — Model core
- Part C — Surface temperature, validity and confidence
- Part D — Home Assistant integration
- Part E — Test and validation plan
- Part F — Open-items register
- Part G — Remaining cross-section findings
- Part H — Reconciliation ledger (46 rulings)
- Separate files: `CLAUDE_md_DRAFT.md` (v0.2), `vtt_reference.py`, `vtt_reference_vectors.json`, `docs/examples/example_vectors.json` (test-site example only)

---

# Part A — Decision record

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
- Temperature differences (margins) carry no temperature device_class. The integration converts them itself (×1.8, no offset).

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
- Name: "Directive Labs Hygrisk".
- Domain: `dlabs_hygrisk`, matching `dlabs_thermostat`.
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


---

# Part B — Model core

## Model core: equations, state and reference test vectors

**What this section covers.** It specifies the pure-logic core of `dlabs_hygrisk`:
- psychrometrics;
- the VTT mold index in its ASHRAE 160-2009 Addendum e form;
- the three index series (L, E, C);
- hourly resampling of irregular Home Assistant data, freshness, gaps, holds, HA downtime and edge cases;
- band and verdict logic, including the verdict glue contract;
- the critical-surface-temperature solver and the diagnostics;
- the persisted state (Store layout, backfill, restart);
- reference test vectors.

It covers the math in decisions D-01 to D-04, D-07 to D-11 and D-13, as amended by OWNER_DECISIONS, the ASHRAE source note (ASH-E-01 to ASH-E-13) and the v0.2 reconciliation ledger. It assumes nothing about climate, region, hemisphere, altitude, calendar, building type or unit system (see M.2).

**Precedence used in this section:** OWNER_DECISIONS > ASH-E-01 to ASH-E-13 > D-01 to D-21 > the v0.2 ledger (Part 2 canonical definitions, copied verbatim below where this section uses them) > section text.

**Reference implementation.** `vtt_reference.py` (revision 0.6) is a spec artifact, not product code.
- Standard library only, float64 throughout, no Home Assistant imports.
- `python3 vtt_reference.py` prints the normative vectors; `--json` prints them as JSON, saved to `vtt_reference_vectors.json` (**41 normative vectors**). `--examples` prints EX01–EX03 only, each with `"scope": "docs_examples_only"`, saved separately to `docs/examples/example_vectors.json` (**3 docs/examples vectors**; never consumed by product tests).
- The file is shared with other sections:
  - V21–V29 belong to the Surface section. They are unchanged by this revision (re-run and compared).
  - V46–V50 belong to the test-plan section, including the warmest-root solver rule (M.11). Unchanged.
  - EX01–EX03 are **docs/examples only** (see M.14). They are not in the normative vectors JSON.
- Phase 3 rewrites it as `custom_components/dlabs_hygrisk/core/` with identical behaviour.

**Labels used here**
- **PROVEN:** taken directly from the cited claim. "(primary)" means the primary source was read.
- **INFERRED:** reasoned from cited claims; the reasoning is given.
- **UNMEASURED:** not known.
- **NIR:** not in research; must be verified from the primary source before build. Any `NIR` label in `core/const.py` fails the release (§K, G-6).
- **DP:** design parameter; a `Param` with label `DP`, an allowed range, a decision ID and `why` (§K).
- **HA PLATFORM:** a Home Assistant behaviour to verify in Phase 3.

**Cross-references.** Open items use the consolidated register in spec v0.2 §0.3 (O-01 onward). Items for the owner's sign-off are SO-1 to SO-8. Flag codes and texts are the single catalogue in Surface §5.11 (= ledger Part 2 §A); this section names codes but never restates their texts.

**Evidence status: the D-02 equation gate is CLOSED (OWNER_DECISIONS; ASH-E-03 to ASH-E-11).**
- The primary source, ANSI/ASHRAE Addendum e to Standard 160-2009 (approved 2016-11-30), was uploaded by the owner on 2026-10-04 and logged as claims ASH-E-01 to ASH-E-13 (project: `research_extra/SOURCE_NOTE_ASHRAE160_ADDENDUM_E.md`; repo: `docs/EVIDENCE_LOG.md`, text-only).
- The equations were re-read directly from the rendered page images (pp. 1–3). They match the source note.
- Confirmed (PROVEN, primary):
  - RHcrit cubic signs (−, +, −) [ASH-E-03]; MR/R branch [ASH-E-05];
  - growth equation 6-4a with b0–b3 and **+0.14·W inside the exponent; there is no SQ term** [ASH-E-06];
  - k2 [ASH-E-07]; minus sign on C in Mmax [ASH-E-08];
  - decline 6-7 [ASH-E-09]; k3 = 0.1 [ASH-E-10]; class table with W [ASH-E-11]; class descriptions [ASH-E-12].
- Consequences:
  - All four classes ship with the published form. There are no gate switches and no VS-only path.
  - MATERIAL_CLASS_SUBSTITUTED is **RESERVED, not shipped in v1**: no enum value, no translation, no test (OWNER_DECISIONS; SO-6).
  - S, MR and R growth includes the W = 1 term (V09).
- The PDF is "for personal use only" (copyright notice on every page). The repo cites it and implements the equations. It never commits the PDF or images of it.
- Ojanen 2010 Eq. 1, 2 and 8 are still unread in a clean copy. Because D-01 adopts the ASHRAE form, they are a non-blocking cross-check (M.5; O-31).

---

### M.1 Module layout and code rules

**Canonical layout (ledger Part 2 §K, verbatim)**

```
custom_components/dlabs_hygrisk/
  __init__.py manifest.json const.py (HA keys only; no numbers) coordinator.py config_flow.py
  entity.py sensor.py binary_sensor.py button.py repairs.py diagnostics.py services.yaml
  icons.json strings.json translations/en.json (generated) brand/icon.png
  core/ __init__.py const.py psychro.py vtt.py series.py aggregate.py freshness.py surface.py
        verdict.py (bands, verdict, confidence) flags.py (codes, kind, conf, RL; no text)
        advice.py solver.py diagnostics.py state.py
script/gen_translations.py (strings.json → en.json; injects DP `why`)  script/gen_sources.py (core/const.py → docs/sources.md)
tools/replay.py   scripts/check_guards.py
docs/ DECISION_RECORD.md EVIDENCE_LOG.md sources.md (generated) examples/ validation_template.md
```
- `core/const.py`: every number as a `Param` (value, unit, claims, source, edition, locator, label ∈ {PROVEN, INFERRED, UNMEASURED, NIR, DP}, why). DPs also carry an allowed range and a decision ID.
- Flow validators and help text read from it.
- **G-6:** no numeric literal anywhere under `custom_components/dlabs_hygrisk/` outside `core/const.py`, except 0, 1, 100 and indices.
- Any `NIR` label fails the release.
- Known G-6 blockers: O-30 (NIR, P2) and O-57 (allowed ranges of `joist_offset` and `probe_frozen_movement` not chosen; owner sets them, never invented). See the DP register below.
- Core imports only the standard library and never reads the clock.

**What each core module holds**

| Module | Contents |
|---|---|
| `core/const.py` | Every number in this section and in Surface §5, as a labelled `Param`. There is no `params.py` and no `dp.py`. |
| `core/psychro.py` | Saturation pressure (water; ice for the frost test), vapor pressure, dew and frost point, surface RH |
| `core/vtt.py` | RHcrit, f (with W), Mmax, k1, k2, growth and decline step, class table |
| `core/series.py` | L/E/C stepping (`step_from_e`, `envelope_step`) |
| `core/aggregate.py` | Hourly zero-order-hold accumulator, including the HA-stop cut; recorder backfill segments (M.13) |
| `core/freshness.py` | Stale and frozen rules per input role, including the probe-frozen rule (M.8, §F) |
| `core/surface.py` | Surface-method ladder, cold bound for C, T_g learning, calibrated f (Surface §5; M.12, §P) |
| `core/verdict.py` | Band rank, bands, space-kind mapping, verdict glue contract, verdict function, confidence (Surface §5.10) |
| `core/flags.py` | Flag codes (UPPER_SNAKE), kind, Conf. and RL membership; no text (Surface §5.11) |
| `core/advice.py` | Advice key selection (HA §7.17); no text |
| `core/solver.py` | Critical surface temperature |
| `core/diagnostics.py` | Hours above RHcrit, 30-day mean surface RH, wood EMC |
| `core/state.py` | Serializable dataclasses, schema version, parameter hash, Store section layout (M.13, §H) |

**Rules**
- Core imports only the standard library (currently `math`, `dataclasses`, `json`, `hashlib`, `typing`, `bisect`). G-7 fails CI if `homeassistant` is imported anywhere under `core/`.
- The core never reads the clock. Every function takes UTC epoch seconds or an hour index, so the same inputs always give bit-identical outputs.
- No `int()` truncation [R8a-04]. No truthiness tests on numbers; use `is None` [R8a-09]. NaN and ±inf are rejected as invalid input. `json.dumps(..., allow_nan=False)` is used for persistence.
- Band names are **never compared as strings**. Comparisons use `BAND_RANK = {low: 0, watch: 1, elevated: 2, high: 3}`. In Python, `"elevated" >= "watch"` is False (V40).
- **EG-1 constant pins:** `tests/core/test_const_pins.py` asserts that every VTT constant in `core/const.py` equals its ASH-E value and carries that claim ID (list in M.5).
- Pseudo-code in this section shows values inline for reading. Product code uses the named `Param`s (G-6).
- `Param` example (illustrative layout; field names per §K):
  ```python
  VTT_B1 = Param(-0.68, unit="1", claims=("ASH-E-06", "R2a-06"),
                 source="ANSI/ASHRAE Addendum e to Standard 160-2009", edition="2016",
                 locator="Eq. 6-4a, p. 2", label="PROVEN", why="growth exponent on ln Ts")
  HOUR_MIN_COVERAGE_S = Param(1800, unit="s", claims=(), label="DP", decision="D-09",
                              allowed=..., why="a required input needs >= 30 min of fresh value")
  ```
  The allowed range and decision ID of each DP are in the DP register below.

**DP register (single list; spec §0.4 is this table; repair round 1)**

Every DP in the spec, with value, unit, allowed range, decision ID and `why`. `core/const.py` implements this table, and G-6 checks each `Param` against it. Surface §5 and HA §7.3 / §7.6 / §7.8 point here and keep no range lists of their own. Where an earlier section draft proposed a range (HA §7.6 / §7.8), it is adopted here unchanged.
- **Allowed-range kinds:**
  - **fixed** = not user-settable. The allowed range is the value itself (`allowed=(v, v)`). Changing it is a decision-record change, not a build choice.
  - a numeric range = user-settable within it; flow validators read it from `core/const.py`.
  - **O-57** = user-settable, range not yet chosen. G-6 fails for that `Param` until the owner sets it (register §0.3 O-57: owner: the owner; DP allowed ranges for `JOIST_OFFSET_K` and `PROBE_FROZEN_MOVEMENT_K` not chosen; blocks G-6 and Gate 1). Phase 3 never invents a range (CLAUDE.md §2.1: stop and open an issue).
  - **Known G-6 blockers (repair round 2):** O-30 (NIR over-ice prefactor and range, P2) and O-57 (allowed ranges of `joist_offset` / `JOIST_OFFSET_K` and `probe_frozen_movement` / `PROBE_FROZEN_MOVEMENT_K`). G-6 runs on every push and PR, so CI cannot be green, and Gate 1 ("CI green", Test T9) cannot pass, until the owner sets both O-57 ranges. O-57 is therefore a Gate 1 precondition; O-30 blocks the release (and the frost path) as stated in M.5. No range is proposed here: choosing one is the owner's call.
- Temperature differences are stored in K and shown ×1.8 for °F. Durations are stored in seconds; hours are shown here for reading.
- Values that are claims (PROVEN or INFERRED with a claim ID) are not DPs and are not listed, for example the VTT constants (M.5), the 80 % SENSOR_RANGE limit [R7-04, R7-08], the design presets 0.70 / 0.50 [R3-11, R3-16], the 5–40 °C applicability of the 30-day mean RH [R2a-16], the 95 % wood-EMC limit [R5-03], the k3 choices [ASH-E-10, R2a-12, R2a-33] and the user-entered f range 0 < f ≤ 1 (INFERRED [R3-04]).

| `Param` (proposed name) | Value | Unit | Allowed range | Decision | Why (short; the full `why` string lives in `core/const.py`) |
|---|---|---|---|---|---|
| `HOUR_MIN_COVERAGE_S` | 1800 | s | fixed | D-09 | A required input needs ≥ 30 min of fresh value for the hour to be valid (M.8) |
| `HEARTBEAT_S` | 60 | s | fixed | D-09 | Closes hours even when sensors are quiet (M.8; HA §7.13) |
| `STALE_SENSOR_S` | 7200 (2 h) | s | 0.25–24 h | D-10 | Some sensors report only about once an hour when steady [R7-07]; 2 h allows one missed report |
| `STALE_OUTDOOR_S` | 10800 (3 h) | s | 0.25–24 h | D-10 | Weather sources often refresh hourly or more slowly (INFERRED) |
| `FROZEN_LIMIT_S` | 86400 (24 h) | s | 1–168 h | D-10 | Joint no-change test; long enough to avoid false alarms in stable spaces |
| `PROBE_FROZEN_MOVEMENT_K` | 1 | K | **O-57** | D-10 (ledger C-10, §F) | The surroundings must have moved by more than this for a non-changing probe to count as frozen |
| `AIR_PLAUSIBLE_C` | −90 to +90 | °C | fixed | D-10 (§E; SO-2) | Rejects sensor faults only; hot attics can exceed +60 °C |
| `OUTDOOR_PLAUSIBLE_C` | −90 to +60 | °C | fixed | D-10 (§E; SO-2) | Rejects sensor faults only; also bounds the T_g entry |
| `PROBE_PLAUSIBLE_C` | −90 to +100 | °C | fixed | D-10 (§E; SO-2) | Rejects sensor faults only; sheathing peaks are NIR; also bounds `record_surface_reading` |
| `HOLD_ABOVE_TS_C` | 50 | °C | fixed | D-08 | Fungi grow at 0–50 °C [R1-17, R2b-06]; no VTT upper limit found [R2 not-found] |
| `TOLERANCE_RH_PCT` (default) | 5 | %RH | 0–20 %RH | D-12 | Default from one chamber test [R8b-10]; feeds only the tolerance attributes (M.7) |
| `TOLERANCE_T_K` (default) | 0.6 | K | 0–5 K | D-12 | As above [R8b-10]; also the default probe tolerance (Surface §5.6) |
| `RH_OFFSET_PCT` (default) | 0 | %RH | −20 to +20 %RH | D-12 (O-29) | Per-sensor correction after a salt check; applied before vapor pressure, clamped 0–100 |
| `C_GRID_POINTS` | 201 | 1 | fixed (D-03 minimum 201) | D-03 | Uniform candidates for C plus Td clipped into the band (M.7) |
| `F_C` | 0.50 | 1 | fixed | D-05 | Lowest steady-state dwelling wall factor in the research [R3-16]; not shown to be a lower limit (Surface §5.3.1) |
| `TO24_WINDOW_H` | 24 | h | fixed | D-05 | Thermal-inertia cold side; field factors swing under transients [R8a-17] |
| `TO24_MIN_VALID_H` | 18 | h | fixed | D-05 | To_24 and Tref_24 need ≥ 18 valid hours, else None (Surface §5.1; §G) |
| `JOIST_OFFSET_K` | 5 | K | **O-57** | D-05 (SO-3, legacy CR-3) | Centre joists about 5 °C cooler than crawl air in one vented crawl [R3-43] |
| `REGIME_SIMILAR_K` | 2 | K | fixed | D-05 (§G) | Display-only regime band; gates nothing |
| `TG_MIN_VALID_DAYS` | 365 | d | fixed | D-06 | A full year of valid daily outdoor means |
| `TG_WINDOW_DAYS` | 405 | d | fixed | D-06 (O-49) | ≥ 90 % of the window's days valid (Surface §5.4) |
| `TG_DAY_MIN_VALID_H` | 22 | h | fixed | D-06 | A day is valid with ≥ 22 of 24 valid hourly To (≥ 90 %) |
| `NEAR_GRADE_WINDOW_D` | 30 | d | fixed | D-06 | Trailing mean To vs T_g; shallow soil follows the air with lag [R3-39] |
| `NEAR_GRADE_PERSIST_DAYS` | 3 | d | fixed | D-06 | Raise after 3 true UTC days; clear after 3 false days |
| `CALIB_MIN_DT_K` | 10 | K | fixed | D-05 (§P) | δf = δTs/(Ti − To): a 1 K reading error moves f by 0.10 at 10 K (Surface §5.5.2) |
| `CALIB_MIN_HOURS` | 48 | h | fixed | D-05 (§P; ledger C-27, C-33) | Enough qualifying hours for a stable median |
| `CALIB_MIN_DAYS` | 7 | d | fixed | D-05 (§P) | Qualifying hours on ≥ 7 distinct UTC days |
| `CALIB_MIN_SPOT_READINGS` | 3 | 1 | fixed | D-05 (§P) | ≥ 3 qualifying readings on different UTC days; one reading is a spot check only |
| `CALIB_BUFFER_DAYS` | 30 | d | fixed | D-05 (§P) | Window of the median; the accepted f persists beyond it |
| `CALIB_SAMPLES_MAX` | 2000 | rows | fixed | D-05 | Bounds the Store size of `calibration_samples` |
| `RING_HOURS` | 720 | h | fixed | D-11 | 30-day hourly ring; also the window of the hours-above-RHcrit and 30-day diagnostics |
| `RING_DECIMALS` | 4 | 1 | fixed | D-11 | Ring floats rounded for Store size; recompute is approximate at about 1e-4 (M.13) |
| `HISTORY_SHORT_H` | 720 | h | fixed | D-11 (§N) | M0 = 0 is an assumption for the first 30 days [R2a-33] |
| `COVERAGE_MIN_PCT` | 90 | % | fixed | D-11, D-12 | DATA_GAPS below it (exactly 90 → off); also the step-2 confidence rule (§C) |
| `HIGH_CONF_MIN_H` | 720 | h | fixed | D-12 | `high` needs ≥ 30 days since `first_hour`; monthly basis INFERRED [R2b-27, R2b-32] |
| `HISTORY_BROKEN_GAP_H` | 72 | h | fixed | D-11 | A longer gap means the index does not know what happened (72 h → off) |
| `CONFIDENCE_DROP_SET` | literal D-12 set (§C) | codes | fixed: literal D-12 set; the CR-1 set only if SO-8 is approved | D-12 (SO-8) | Data-quality codes that drop confidence one level (§C step 3) |
| `NEAR_BOUNDARY_BAND` | 0.5 | index | fixed | D-04 (SO-4) | The authors' lab estimate of about ±0.5 index [R2a-13] |
| `RHCRIT_DIV_GUARD` | 1e-12 | %RH | fixed | D-01 | Division guard in V3 (M.4) |
| `SOLVER_TS_FLOOR_C` | 1e-9 | °C | fixed | D-13 | Lower bracket above 0 °C (M.11) |
| `SOLVER_TOL_K` | 1e-10 | K | fixed | D-13 | Bisection stop (M.11) |
| `SOLVER_MAX_ITER` | 200 | 1 | fixed | D-13 | Bisection cap (M.11) |
| `NAME_LENGTH` | 1–50 | characters | 1–50 | D-14 | Fits HA device-name display (HA §7.6) |
| `DIAG_MAX_LIST_LEN` | 31 | values | fixed | D-21 (HA §7.18) | A daily 30-day summary fits; an hourly series, which could locate a site, fails the export test |

The `calibration_night_only` default (on) and the band-scheme default (interior) are booleans or enums, not numbers; they are listed in HA §7.8.

---

### M.2 Units inside the core (and why not kelvin)

| Quantity | Internal unit | Basis |
|---|---|---|
| Temperature (air, outdoor, surface, T_g) | °C | Eq. 6-2a and 6-4a take Ts in °C [ASH-E-03, ASH-E-06]. Magnus is in °C [R3-30]. Converting to K would change every fitted constant, so °C is required (INFERRED). |
| Temperature difference (margin, tolerance, Ti − To, offsets) | K (numerically equal to a °C difference) | The glue converts a difference to °F as ×1.8 with no offset (D-08) |
| Vapor pressure | hPa | Magnus is native in hPa [R3-30] |
| RH (air and surface) | % on 0–100 | Eq. 6-4a takes RHs in % [ASH-E-06]. Variables are always named `rh_air` or `rhs` (surface), never plain `rh`. |
| Time | UTC epoch seconds (float). Model step = 1 h. Hour index = floor(t / 3600). | Hourly accumulation [ASH-E-01, R2a-18]; 1-hour step [R7-29, R7-31] |
| Mold index M | dimensionless, 0–6 | [R2a-02] |

**Community-scope consequences (INFERRED)**
- The core only ever sees °C. The glue converts each input with HA's TemperatureConverter [R8a-05], so °C, °F and K inputs can be mixed freely.
- The ASHRAE °F forms (Eq. 6-2b, 6-3b, 6-4b [ASH-E-04]) are **not** implemented, so there is only one code path. The °F RHcrit form is used only as a test (V20, EG-2).
- The core never reads a date, month or timezone. Daylight saving, hemisphere and calendar cannot affect it. The per-hour regime is decided from data (To vs Ti, D-05).
- There is no pressure or altitude input. Every quantity used is a vapor-pressure ratio or a Magnus dew point, so the enhancement factor cancels [R7-18]. The core must not compute humidity ratio or enthalpy, which need pressure [R8a-31].

---

### M.3 Psychrometrics (D-08)

| ID | Equation | Source | Label |
|---|---|---|---|
| P1 | e_w(t) = 6.112 · exp(17.62·t / (243.12 + t)) hPa, valid −45 to +60 °C, uncertainty ≤ 0.6 % (k = 2) | [R3-30, R7-18] WMO-No. 8 (2023) Annex 4.B via WMO ETRP training unit. Same constants as HA core [R8a-01]. | PROVEN (secondary) |
| P2 | e_i(t) = 6.112 · exp(22.46·t / (272.62 + t)) hPa, used only for the frost point when Ts ≤ 0 °C (Condensation attribute `kind` = `frost`, M.12). Never feeds the index. | Constants 22.46 / 272.62: [R3-30] caveat column. **The 6.112 prefactor over ice and the over-ice validity range are NIR** (R3-30 gives only the two constants). | Constants PROVEN (secondary); prefactor and range NIR. **O-30, release-blocking** (M.5). |
| P3 | e = (RH_air / 100) · e_w(T_air) | RH defined over water, as used in [R7-40, R7-42] | INFERRED |
| P4 | Td = 243.12 · g / (17.62 − g), where g = ln(e / 6.112). **e ≤ 0 (for example RH_air = 0) → Td unavailable (None).** Td outside the Magnus range (−45 to +60 °C) → Td display unavailable (None). The HA core convention Td = −50 for RH 0 [R8a-02] is **not** copied. | [R7-40] | INFERRED (algebraic inverse of P1) |
| P5 | RHs_raw = 100 · e / e_w(Ts). If RHs_raw ≥ 100, then RHs = 100 and the surface is at or below the dew point (Ts ≤ Td). Otherwise RHs = RHs_raw. | [R3-32, R7-41] (both INFERRED in the research files) | INFERRED (definition of RH applied at Ts); the clamp is INFERRED |

**P5 assumption (stated in code and README):** the surface vapor pressure equals the room air's. This fails near local moisture sources and in corners [R9a-27].

**Range handling (ledger Part 2 §E, CR-5, verbatim; pending SO-2, which changes D-08's "out-of-range hours" rule)**

**Plausibility ranges (DPs; reject sensor faults only; outside → INPUT_INVALID, hour paused for the series that needs that input)**

| Role | Range |
|---|---|
| Air T | −90 to +90 °C |
| Outdoor T | −90 to +60 °C |
| Probe and duct probe | −90 to +100 °C |
| T_g entry | −90 to +60 °C (outdoor range) |
| `record_surface_reading` | probe range |
| Air sensor rating entries | air range |
| All RH | 0–100 % |

**Magnus range [R3-30], −45 to +60 °C:** applied only to values passed to e_w(). Those are air T when computing e, Ts when computing RHs, and Td / frost point for display. It is never applied to To or T_g.

| Case | Outcome |
|---|---|
| Ts ≤ 0 °C (any value, including < −45 °C) | Valid decline hour; no e_w or ln call; BELOW_FREEZING [ASH-E-09] |
| Ts > 50 °C (including > +60 °C) | Valid held hour (no growth, no decline, τ frozen, counted as covered); `out_of_range_hot` (DP) |
| Air T valid but outside the Magnus range | e = None. L: Ti ≤ 0 → decline; else held. E (probe in (0, 50]) and C: held, unless the whole C band is ≤ 0 → decline. Td, RHs and critical temperature: unavailable or unknown with reason `out_of_range`. Flag `out_of_range_air`. |
| To at any plausible value | Used as is (V25) |

- OUT_OF_RANGE is kind I and never sets `data_problem`.
- Vectors: V12, V25.

**Notes on range handling (this section)**
- Real temperature extremes are NIR; the plausibility ranges reject sensor faults only.
- **Outdoor temperature never meets the Magnus range.** It enters only Ts = To + f·(Ti − To) and T_cold. So a −50 °C outdoor hour is valid (V25).
- The glue never checks the Magnus range; it applies only the plausibility ranges above. Magnus handling lives in the core (`core/psychro.py`, `core/series.py`).
- Result: cold snaps and hot afternoons in any climate give honest decline or held hours. They are not DATA_GAPS.

---

### M.4 VTT mold index (D-01)

#### Equations

| ID | Equation | Source | Label |
|---|---|---|---|
| V1 | **RHcrit(Ts)**, % surface RH, only for Ts > 0 °C. VS and S: −0.00267·Ts³ + 0.160·Ts² − 3.13·Ts + 100 for Ts ≤ 20 °C; 80 above. MR and R: the same cubic for Ts ≤ 7 °C; 85 above. | [ASH-E-03] Eq. 6-2a, [ASH-E-05] Eq. 6-3a, p. 1. Earlier: magnitudes [R2a-03], signs INFERRED [R2a-04]. | **PROVEN (primary)** |
| V2 | **ln f(Ts, RHs, W) = ln 168 − 0.68·ln Ts − 13.9·ln RHs + 0.14·W + 66.02**, f in hours. W from Table 6.1.2: VS 0; S, MR, R 1. Always computed as ln f; never exp(±66.02) on its own [R7-37]. | [ASH-E-06] Eq. 6-4a p. 2; [ASH-E-11]. b0–b3 also in [R2a-06] (secondary). | **PROVEN (primary).** No SQ term exists in the ASHRAE form. |
| V3 | **Mmax = A + B·x − C·x²**, where x = (RHcrit − RHs) / (RHcrit − 100) | [ASH-E-08] Eq. 6-6 p. 2; [R2a-08] | **PROVEN (primary)** |
| V4 | **k1** = class value for M < 1, and class value for M ≥ 1, "according to … current value of M" | [ASH-E-06] (definitions under 6-4a), [ASH-E-11] Table 6.1.2 | PROVEN (primary) |
| V5 | **k2 = max(1 − exp(2.3·(M − Mmax)), 0)** | [ASH-E-07] Eq. 6-5 p. 2; [R2a-07] | **PROVEN (primary)** |
| V6 | **Growth hour:** ΔM = k1 · k2 / f(Ts, RHs, W); M_t = M_(t−1) + ΔM | [ASH-E-01] Eq. 6-1 (hourly accumulation), [ASH-E-06] | PROVEN (primary). Using M_(t−1) inside k1 and k2 ("current value of M") is INFERRED: it is the only value known before ΔM. |
| V7 | **Decline hour:** ΔM = k3 · r(τ), where τ is the 1-based count of consecutive **valid** unfavorable hours including this one. r = −0.00133 for τ ≤ 6; 0 for 7 ≤ τ ≤ 24; −0.000667 for τ ≥ 25. | [ASH-E-09] Eq. 6-7: −0.00133·k3 for t_decl ≤ 6; 0 for 6 < t_decl ≤ 24; −0.000667·k3 for t_decl > 24; t_decl = hours since conditions turned unfavorable. Same rates as [R2a-11, R7-30]. k3: [ASH-E-10, R2a-12, R2a-23]. | Rates PROVEN (primary). The τ mapping is the exact hourly integral of the Eq. 6-7 rate (hour τ spans t_decl ∈ (τ−1, τ]); INFERRED arithmetic. Ojanen's overlap at exactly 6 h [R2a-11] has no effect, and the ASHRAE form has none. **τ counts valid unfavorable hours only: gaps and held hours do not advance it.** That departs from elapsed time and is INFERRED / D-11 design. |
| V8 | **Branch gate:** growth if and only if Ts > 0 °C **and** RHs > RHcrit(Ts). Otherwise decline (including RHs = RHcrit exactly). | [ASH-E-03, ASH-E-09]; [R2a-19] | PROVEN (primary) |
| V9 | M(0) = 0. Floor M ≥ 0. Ceiling M ≤ 6. | M0 and floor: [ASH-E-01], PROVEN (primary). Scale 0–6: [R2a-02]. | The ceiling is INFERRED from the scale. |

**Branch difference to note.** ASHRAE (adopted, D-01) uses the cubic up to 7 °C for MR/R, then 85 [ASH-E-05]. Ojanen Eq. 1 as recorded in [R2a-03] uses the cubic up to 20 °C, then RHmin. Between 7 and 20 °C the two differ for MR/R. The product implements ASHRAE. This is a cross-check item, not a blocker (M.5).

#### Class parameters (`core/const.py`)

| Class | k1 (M < 1) | k1 (M ≥ 1) | A | B | C | W | RHcrit plateau | Cubic applies up to | Mmax at RHs = 100 |
|---|---|---|---|---|---|---|---|---|---|
| Very sensitive (VS) | 1 | 2 | 1 | 7 | 2 | 0 | 80 % | 20 °C | 6.0 |
| Sensitive (S) | 0.578 | 0.386 | 0.3 | 6 | 1 | 1 | 80 % | 20 °C | 5.3 |
| Medium resistant (MR) | 0.072 | 0.097 | 0 | 5 | 1.5 | 1 | 85 % | 7 °C | 3.5 |
| Resistant (R) | 0.033 | 0.014 | 0 | 3 | 1 | 1 | 85 % | 7 °C | 2.0 |

Sources and labels:
- k1, W, A, B, C: [ASH-E-11] Table 6.1.2 p. 3, PROVEN (primary). The same k1/A/B/C appear in Ojanen Table 4 [R2a-10]; "matches Ojanen" for the full table stays INFERRED (spot-check R2a-21).
- Plateaus and branch limits: [ASH-E-03, ASH-E-05], PROVEN (primary).
- Mmax at RHs = 100 = A + B − C: arithmetic from [ASH-E-08, ASH-E-11], INFERRED arithmetic (V05).
- W = 1 makes f larger by exp(0.14) = 1.15027, so growth is about 13 % slower at the same conditions (V06).

**k3 (decline coefficient)**
- Default 0.1 [ASH-E-10, R2a-23], which is Ojanen's "almost no decline" [R2a-12].
- Selectable, each shown with its source: 0.25 and 0.5 [R2a-12]; 0.3, OSB value taken from spruce [R2a-33]; 1.0, pine in the original model, short periods [R2a-12].
- ASHRAE requires the decline coefficient and its rationale to be reported [ASH-E-10, ASH-E-13]. The Mold index entity's attributes show k3 and its source.

#### Hourly step (normative pseudo-code)

```python
def step_from_e(series, Ts, e, cls, k3, air_valid):   # L and E; one closed UTC hour
    if not air_valid or Ts is None:  return PAUSED            # gap: M, tau unchanged (D-11)
    if Ts > 50.0:                    return HELD              # DESIGN PARAMETER [R1-17, R2b-06]; out_of_range_hot
    if Ts <= 0.0:                    return decline(series)   # [ASH-E-09]; no e_w(), no ln(); BELOW_FREEZING
    if e is None:                    return HELD              # air T outside Magnus range [R3-30]; out_of_range_air
    RHs = min(100.0 * e / e_w(Ts), 100.0)                     # P5
    if RHs > rh_crit(Ts, cls):                                # [ASH-E-03, ASH-E-09]
        mm = m_max(Ts, RHs, cls)                              # [ASH-E-08]
        kk = k1(series.M, cls) * k2(series.M, mm)             # [ASH-E-06, ASH-E-07]
        if kk > 0.0:
            series.M = min(series.M + exp(log(kk) - log_f(Ts, RHs, cls.W)), 6.0)
        series.tau = 0
        return GROWTH
    return decline(series)

def decline(series):
    series.tau += 1
    series.M = max(series.M + k3 * r(series.tau), 0.0)       # [ASH-E-09], floor [ASH-E-01]
    return DECLINE
```

**Notes, each labelled**
- **Integration scheme:** explicit hourly accumulation, M_t = M_(t−1) + ΔM [ASH-E-01], PROVEN (primary). k1 and k2 at M_(t−1): INFERRED (above).
- **Inputs are hourly means** (M.8). ASHRAE applies the model to hourly simulation output; applying it to measured hourly means is INFERRED (D-01 off-label note).
- **M can sit above Mmax.** Two cases:
  - Growing toward Mmax at constant conditions, M can overshoot it by less than one hourly increment. The largest possible increment is k1 = 2 over f(50 °C, 100 %, W = 0) = **87.5 h**, which is 0.023 per hour (INFERRED arithmetic, V06). Near Mmax, k2 makes it much smaller.
  - **When conditions change to a lower Mmax while the hour stays favorable, M stays where it is, by any amount and for as long as the hours stay favorable.** k2 = 0 gives no growth, and Eq. 6-7 applies only to unfavorable hours. This is PROVEN by the published equation set [ASH-E-06, ASH-E-07, ASH-E-09]. No ASHRAE branch moves M down toward Mmax.
  - V41: 2,000 h at 20 °C / 97 % gives M = 5.504. A further 2,000 h at 20 °C / 85 % (Mmax 2.616, still favorable) leaves M at 5.504. Then 720 dry hours at 20 °C / 70 % bring it only to 5.457 (still "high").
  - With k3 = 0.1, a long dry period lowers M by about 1 index unit per 15,000 h (1 / (0.1 × 0.000667); INFERRED arithmetic).
  - **README and advice text must say:** the index is accumulated risk, not current conditions. Once it rises it falls very slowly by design. Current conditions are shown by surface RH, dew-point margin and condensation. The reset (with confirmation, D-11; §I in HA §7.16) exists for after a remediation.
- **M is not clipped to Mmax**, because the source has no such clip.
- **Ts ≤ 0 °C** is a **decline** hour, not a pause [ASH-E-09]. ln Ts is never evaluated. BELOW_FREEZING is raised (D-12).

#### Numeric rules
- **float64 and log form only.** The increment is exp(ln(k1·k2) − ln f), which cannot overflow. As Ts → 0+, ln f → +∞ and the increment underflows harmlessly to 0.
- **Division guard in V3.** If RHcrit − 100 > −1e-12 (only for Ts below about 3e-13 °C), set x = 1. Growth there is effectively 0. The 1e-12 guard is a DP numerical tolerance (D-01).
- **At RHs = 100, x = 1.**
- **RHcrit is implemented literally**, as published [ASH-E-03, ASH-E-05]. Its shape includes two small effects (also visible in ASHRAE Figure 6.1):
  - a dip below 80 % between **15.32 and 19.39 °C**, minimum **79.912 % at 17.10 °C** (V04);
  - small steps at the plateau joins: 80.040 → 80 at 20 °C (VS/S), and 85.014 → 85 at 7 °C (MR/R).
- **Do not "fix" either effect.** Their influence on the critical surface temperature (INFERRED, from V45):
  - dip: up to about **0.017 K** (0.0173 K at the V13 vapor pressure; worst case in a Td scan of 0.01–35 °C is near Td 13.6 °C);
  - plateau steps: up to **0.008 K** (VS/S, 20 °C) and **0.002 K** (MR/R, 7 °C).
- **Above 20 °C**, RHcrit is a constant 80 for VS/S, but Mmax still depends on RHs through x.

---

### M.5 Evidence gate D-02: CLOSED

**Status.** D-02 is CLOSED per OWNER_DECISIONS and ASH-E-03 to ASH-E-11. No switch constants exist. There is no VS-only path. The D-17 row "W/SQ unconfirmed" and the D-07 line "If D-02 fails, S becomes VS" are obsolete (decision-record annotation).

| Item (D-02 list and reviewer additions) | Status 2026-10-04 | Effect |
|---|---|---|
| RHcrit cubic signs, Eq. 6-2a/6-3a | **Confirmed** [ASH-E-03, ASH-E-05] | V04 kept. V20 checks consistency between two published forms (EG-2). |
| °F forms Eq. 6-2b/6-3b | Confirmed [ASH-E-04] | Test only (V20) |
| b0–b3 and units (hours), Eq. 6-4a/6-4b | **Confirmed** [ASH-E-06]: 168, −0.68, −13.9, 66.02; Ts °C, RHs %, hourly | V06 kept |
| W / SQ arrangement | **Confirmed:** +0.14·W inside the exponent; **no SQ term** in the ASHRAE form [ASH-E-06] | W implemented. S/MR/R ship. V09. |
| Mmax sign of C, Eq. 6-6 | **Confirmed** [ASH-E-08] | V05 kept |
| k2 form, Eq. 6-5 | **Confirmed** [ASH-E-07] | – |
| k1 selection (Eq. 6-4 definitions, Table 6.1.2) | Confirmed [ASH-E-06, ASH-E-11] | – |
| Decline, Eq. 6-7, and k3 | **Confirmed** [ASH-E-09, ASH-E-10] | V11 kept |
| Integration, Eq. 6-1 | **Confirmed**: hourly accumulation, floor 0 [ASH-E-01] | – |
| Behaviour of M above Mmax in favorable hours | **Resolved by the equations:** held, no decline (M.4) | V41 |
| Ojanen 2010 Eq. 1, 2, 8 (clean copy) | **Open, non-blocking** (O-31). The product implements the ASHRAE form (D-01). Use: cross-check, plus the MR/R branch difference (M.4). | – |
| Over-ice Magnus prefactor and range (P2) | **NIR. O-30, release-blocking** | Phase 3 must verify P2 from WMO-No. 8 Annex 4.B. Until verified, the frost path (Condensation `kind` = `frost`) cannot ship, because any `NIR` label in `core/const.py` fails the release (§K, G-6). It ships with a non-NIR label only once verified. The constants 22.46 / 272.62 stay PROVEN (secondary). |
| 160-2021 keeps M ≤ 3 | Reference text only [R2a-28] | Does not block (D-02) |

**Evidence-gate tests (Test T1; canonical set)**
- **EG-1, constant pins.** `tests/core/test_const_pins.py` asserts that every VTT constant in `core/const.py` equals its ASH-E value and carries that claim ID. The constants are:
  - RHcrit cubic coefficients, plateaus (80 / 85) and branch limits (20 °C / 7 °C) per class [ASH-E-03, ASH-E-05];
  - 168, −0.68, −13.9, 66.02 and the +0.14·W term, with no SQ term [ASH-E-06];
  - W, k1 (M < 1 and M ≥ 1), A, B and C per class [ASH-E-11];
  - 2.3 in k2 [ASH-E-07]; the sign of C [ASH-E-08];
  - decline −0.00133 / 0 / −0.000667 with the 6 h and 24 h edges [ASH-E-09];
  - k3 default 0.1 [ASH-E-10];
  - M0 = 0 and the floor at 0 [ASH-E-01].
- **EG-2:** V20, the two published RHcrit forms agree [ASH-E-03, ASH-E-04].
- **EG-3:** V44, the independent implementation agrees.
- **EG-4:** deleted (no contingency path exists).
- **EG-5:** external trajectory: NIR, record "none found", not blocking (M.15).

**Independent second implementation.** `spec_work/ashrae160e_check.py` was written from the source note and is independent of the reference. V44 shows the two agree: 12 weeks at 25 °C / 95 % gives 5.125 / 2.685 / 0.439 / 0.195 for VS / S / MR / R. OWNER_DECISIONS records agreement to 1e-15 over 120 random 60-day runs. This is a self-consistency check, not an external published value.

---

### M.6 Material class mapping (D-07)

| Space type | Default class | Basis | Label |
|---|---|---|---|
| Crawl space | VS | Untreated wood [ASH-E-12, R2a-22]; pine sapwood tested as VS [R5-24] | Class definition PROVEN (primary); mapping INFERRED |
| Attic | VS | Same as crawl [ASH-E-12, R5-24] | INFERRED |
| Room, bathroom, below-grade, garage | S | Planed wood, paper-coated products, wood-based boards [ASH-E-12, R2a-22]. Interior drywall never tested [R5-19]. | INFERRED |
| User option: MR | MR | Cement- or plastic-based materials, mineral fibers [ASH-E-12]; clean bare concrete or tile [R2a-22] | INFERRED mapping |
| User option: "dusty or soiled surfaces" | Maps MR → S | Dusty concrete from about 78–80 % [R5-34]; soiling forms a nutrient layer [R1-33] | INFERRED |

**Other mapping rules**
- R is in the core for completeness and tests ("glass and metal products, materials with efficient protective compound treatments" [ASH-E-12]). D-07 names only MR as user-selectable, so R is not a default anywhere.
- MATERIAL_ASSUMED is always on [R5-27, R8b-27, ASH-E-13]. ASHRAE requires the class and its rationale to be reported [ASH-E-13]; the "Why this default?" text and the `material_class` attribute on `mold_index` satisfy that.
- The D-07 contingency "If D-02 fails, S becomes VS" is obsolete (M.5). MATERIAL_CLASS_SUBSTITUTED is reserved and never raised in v1.
- No mapping depends on climate, region or building code.

**Stated limitation (README and the Material option help text).** No VTT class has an RHcrit below about 79.9 % (V04). The research documents growth between about 75 and 80 % surface RH:
- soiled or contaminated materials 75–80 % [R1-12];
- pine sapwood and plywood at 22 °C, 75 < RHcrit ≤ 80 % [R2b-22];
- dusty concrete about 78–80 % [R5-34].

So the model may under-warn for soiled surfaces and some wood in that band. Text: "The VTT classes cannot represent growth reported between about 75 and 80 % surface humidity on soiled surfaces and some wood [R1-12, R2b-22]; the index may under-warn there." R1-12 is cited as this limitation, **not** as the basis for S.

---

### M.7 The three series in the core (D-03)

**Core API:** `advance_hour(space_state, hour_inputs, params) -> HourResult`.
- The glue builds `hour_inputs` per D-05, D-17 and Surface §5, then calls this once per closed hour, in strict hour order.
- `hour_inputs` carries: air validity, T̄i, ē (or None when air T is outside the Magnus range), `probe_valid`, E's Ts and method (or None), C's (T_cold, T_warm) and C status ∈ {full, partial, collapsed, paused, unavailable} (the reference's `C_STATUS`).

**Room terms (one definition: Surface §5.7 room terms = Test T3.5; used with exactly these meanings here, in the canonical §A raise conditions, §C step 1 and §L)**
- **Interior room:** a room or bathroom with `exterior_surface` = no **and** ground contact = none. E = L (method room_air), AIR_ONLY, cap medium.
- **Exterior-surface room:** a room or bathroom with `exterior_surface` ≠ no (yes or not_sure) **and** ground contact = none. Only these use calibrated or design f; only they raise SURFACE_ESTIMATED and OUTDOOR_NOT_COLDER.
- **Ground-contact room** (Test T3.5: "ground-coupled room"): a room or bathroom with ground contact below_grade, slab or not_sure, whatever its `exterior_surface` answer. Bracket path (§B kind table); E only from a probe (D-05). Never AIR_ONLY, SURFACE_ESTIMATED or OUTDOOR_NOT_COLDER; cap low without a probe. Its `exterior_surface` answer still sets the T_f term of C for slab rooms (Surface §5.3.1; reference `cold_bound_space()`) and `hidden_interface_cooled_wall`, which is raised for any room or bathroom with `exterior_surface` ≠ no, whatever its ground contact, in hours with To ≥ Ti (Surface §5.11; Test T3.5 exception).

| Series | Ts used | RHs used | When paused / held |
|---|---|---|---|
| **L** (room air) | T̄i, the hourly mean air temperature | 100·ē / e_w(T̄i) | Paused when air T or RH is invalid for the hour. Held/decline per M.3 (§E) when T̄i is outside the Magnus range. |
| **E** (best estimate) | Method chosen by the glue, in order probe > calibrated f > design preset > room air:<br>- probe: hourly mean Ts;<br>- f methods (exterior-surface rooms only): Ts = T̄o + f·(T̄i − T̄o) [R3-04], only when T̄o < T̄i [R8a-15];<br>- when a valid T̄o ≥ T̄i, in an exterior-surface room, Ts = T̄i with OUTDOOR_NOT_COLDER;<br>- interior room: Ts = T̄i (E = L, AIR_ONLY).<br>`e_method` ∈ {measured, calibrated, design, room_air}. Room terms below. | P5, clamped | No valid method this hour. Exterior-surface room without a valid outdoor reading this hour: E is None (NO_OUTDOOR_SOURCE; §B, §L). In ground-contact rooms, the below-grade type, crawls, attics and garages without a fresh probe, E is None by design (D-05). |
| **C** (cautious envelope) | Per-hour maximizer over candidates (below) | P5 per candidate | Paused when air is invalid or the cold bound is unavailable (for example T_g missing, D-06). A **partial** bound (outdoor missing, T_g present) and a **collapsed** hour (T_cold ≥ Ti, C = L) still step series C (Surface §5.3.1). The verdict never uses them (glue contract below). |

**C envelope step (normative)**
1. Candidates: N = 201 uniform points on [T_cold, T_warm] (DP, minimum 201), plus Td clipped into the band. T_warm = T̄i. T_cold comes from the glue (D-05, Surface §5.3.1).
2. If the whole band is above 50 °C → **held**. If the whole band is ≤ 0 °C → **decline** (no e needed). If ē is None (air outside the Magnus range) → **held**.
3. For each candidate in (0, 50] °C that is favorable (V8), compute ΔM using C's own M. Take the largest.
4. If any candidate grew, add that ΔM to M, set τ_C = 0 and record the chosen Ts. Otherwise apply the V7 decline on τ_C and record "no favorable candidate".

**Why the dew point is a candidate (INFERRED)**
- At RHs = 100, growth speeds up as temperature rises, through the −0.68·ln Ts term [ASH-E-06].
- The coldest point is not always the worst, because nothing grows at or below 0 °C [ASH-E-09].
- V15 shows the dew-point candidate winning: ΔM 0.0043281 vs 0.0023871 at the cold bound.
- C is a "cautious envelope", not a proven upper bound, because decline is not monotone in τ (D-03). M_L > M_C is possible (V46).

**Verdict glue contract (ledger Part 2 §B, verbatim; clarifies D-04 and D-17, no decision change)**

**Inputs to `verdict()` each closed hour**
- **M_L:** L's M if air was valid this hour; else None → `unavailable`.
- **M_E:** E's M only if E had a valid method this hour (it stepped growth, decline or held under measured / calibrated / design / room_air). Otherwise **None**. A stored M from earlier hours is never passed.
- **probe_valid:** a fresh, unfrozen, plausible probe this hour.
- **M_C:** C's M only if C was computed this hour from a FULL cold bound and was not collapsed. Otherwise **None**. That covers unavailable, partial or `collapsed_to_L`, in every space kind.
- **e_method:** E's method this hour.

**`mold_index` state**
- E's M when M_E is not None; attribute `series` = `estimate`.
- Otherwise L's M; attribute `series` = `room_air`.
- Unavailable when air is invalid.
- `index_room_air` = L.
- `index_cautious` = C (shown for full, partial and collapsed hours, with attributes `partial` and `collapsed`). It is unavailable in hours when C is paused.

Reference: `glue_verdict_inputs()` in the reference implementation; V40 glue-contract rows.

**Other series rules**
- Sensor tolerance is never injected into any series (D-03). It feeds only the tolerance attributes (M.11), never M and never confidence (canonical §C has no tolerance input; Surface §5.10, Test P-M9). D-12 and D-03 say tolerance feeds confidence; not implementing that is sign-off item SO-8 (b) (O-01 (b)). **SO-8 (b) approved by the owner:** D-12 / D-03 "tolerance feeds confidence" is not implemented.** Interim behaviour is this rule (Surface §5.9 / §5.10, HA §7.26, Test P-M9 and T12).
- Each series keeps its own M, τ and counters (valid, growth, held, paused and approximate hours). E also counts hours by method (`hours_by_method` keys: measured, calibrated, design, room_air). Warm-up hours are counted separately in `approximate_hours` (M.13).

---

### M.8 Resampling irregular HA sampling into hours (D-09, D-10)

**The hour.** Hour k is [k·3600, (k+1)·3600) in UTC epoch seconds.

**Zero-order hold**
- Each report (a state change, or a `last_reported` refresh with an unchanged value) holds its value from its timestamp until the **earliest** of:
  - the next report;
  - the timestamp plus the stale limit: 2 h for sensors, 3 h for weather/outdoor sources (DPs, D-10);
  - **the next HA stop time.** A hold never crosses an HA stop. After a restart, an input counts again only from its first new report.
- Basis: HA reports on change, and some sensors only about once an hour when steady [R7-07], INFERRED. Carrying values through downtime would invent growth or decline [R7-30, D-11].
- unknown, unavailable, non-numeric, NaN, wrong unit and implausible values (outside the §E plausibility range for the role) all hold as **invalid** segments (INPUT_INVALID).
- **HA stop time (HA PLATFORM, verify in Phase 3; O-33):** the timestamp written at a clean shutdown; after a crash, the last timestamp the integration persisted before the restart.

**Freshness: stale and frozen (`core/freshness.py`; D-10)**
- Stale: now − `last_report_seen` > the role's stale limit → INPUT_STALE; the input is ignored until it reports again.
- Frozen (ledger Part 2 §F, verbatim):
  - A probe (or duct probe) is FROZEN when **both** hold:
    1. its `last_value_change` is older than the frozen limit (default 24 h, DP);
    2. over that same window, (max − min of hourly mean space air T) > `probe_frozen_movement` **or** (max − min of hourly To) > `probe_frozen_movement` (default 1 K, DP, a temperature difference).
  - If neither range is known, the probe is not frozen.
  - The air T/RH pair keeps D-10's joint rule: both unchanged for longer than the limit.
  - A weather source is frozen when its converted temperature attribute is unchanged for longer than the limit.
  - A frozen probe falls back down the ladder with INPUT_FROZEN.
  - Tests: V29, S-22, and the new HA steady-slab test.
- Stale, frozen and invalid inputs reach the core as invalid segments; the core never sees a stale or frozen value as valid.

**Joint means (air)**
- Over the sub-intervals where **both** air T and air RH are fresh and valid:
  - T̄ = Σ w·T / Σ w
  - ē = Σ w·(RH/100)·e_w(T) / Σ w
  - w = sub-interval length in seconds.
- If any covered sub-interval has air T inside the plausibility range but outside the Magnus range, the hour stays valid with ē = None (§E).
- **RH is never averaged.** It is nonlinear in T (INFERRED). V16: naive mean RH 65.000 %, against an equivalent 64.581 %.
- The hourly equivalent air RH is 100·ē / e_w(T̄).

**Other means.** Outdoor T and probe Ts each get their own time-weighted mean, with their own coverage.

**Valid hour.** An hour is valid if each required input has at least 1800 s of fresh valid coverage (DP). For air, the coverage counted is the joint T-and-RH coverage.

**Accumulator (O(1) state, persisted)**
- Per input: `(last_reported_ts, value_or_None)`.
- Per space: `hour_start`, `cursor_ts`, `cov_s`, `sum_wT`, `sum_we`, an out-of-Magnus bit; per extra input: `cov_s` and `sum_w·value`.
- Between events the held values are constant, so integrating [cursor, now) is exact: w = min(now, each input's expiry) − cursor.
- On every event and every 60 s heartbeat (DP, D-09), integrate [cursor, now), then advance the cursor. At an hour boundary, close the hour and call `advance_hour`.
- At HA stop: integrate to the stop time, then clear every held value (`stop()`).
- A processed hour index is never re-run. If the clock goes backwards, hours ≤ `last_processed_hour` are ignored. If it jumps forwards, the skipped hours get no fresh coverage and are paused.
- V16 shows the accumulator equals the batch aggregator, including an out-of-Magnus air hour (65 °C attic air: valid, ē None). V18b shows a mid-hour round-trip is identical. V42 shows the stop cut.

**Known limitation (stated in README).** Hourly means smooth out short peaks. Lab work shows no substantial regrowth for fluctuations faster than about 4 h [R1-28], and a 1-hour step correlated best [R7-31]. So this is acceptable for the index (INFERRED).

---

### M.9 Gaps, holds and numeric edge cases

| Condition | Core behaviour | Basis / label | Vector |
|---|---|---|---|
| Air T or RH invalid for the hour (INPUT_INVALID, INPUT_STALE or INPUT_FROZEN) | All series **paused**: M and τ unchanged. Risk and index entities unavailable (glue). | Counting gaps as dry would invent decline; carrying values forward would invent growth [R7-30]. No published guidance [R7 not-found]. INFERRED. | V12 |
| Ts ≤ 0 °C (including exactly 0, and below −45 °C) | **Decline**; no e_w() or ln call; BELOW_FREEZING | [ASH-E-09] PROVEN (primary) | V12, V25 |
| 0 < Ts < 1e-9 °C, RHs 100 | Growth branch, ΔM ≈ 0, τ = 0 | V8; INFERRED | V12 |
| RHs = 100 exactly | x = 1 | V3 | V05 |
| Raw surface RH > 100 | Clamp to 100; condensation | P5 | V12 |
| RHcrit − 100 ≥ −1e-12 | x = 1 (division guard) | INFERRED | V12 |
| Ts > 50 °C (including above +60 °C) | **Held**: no growth, no decline, τ frozen; counts as covered; `out_of_range_hot` | DP; [R1-17, R2b-06]; no VTT upper limit found [R2 not-found] | V12, V25 |
| Air T valid but outside −45 to +60 °C | ē unavailable. L declines (Ti ≤ 0 °C) or is held. E/C held where they would need RHs (C declines if the whole band is ≤ 0). Counts as covered; `out_of_range_air` | §E; [R3-30] | V12, V25 |
| Outdoor T at any plausible value | Used as is; no Magnus check | §E | V25 |
| Value outside the role's plausibility range (§E), NaN or ±inf | Invalid (INPUT_INVALID), so paused for the series that need it | DP; DLabs Thermostat precedent | V12 |
| M = 0 in a decline hour | Stays 0 | [ASH-E-01] | V12 |
| Favorable hour with M ≥ Mmax | M unchanged, τ = 0, any amount above Mmax | [ASH-E-06, ASH-E-07, ASH-E-09] | V12, V41 |
| HA down | Paused; no hold crosses the stop | D-11; M.8; HA PLATFORM (stop timestamp) | V42 |
| Restart | Backfill missed hours in order from recorder states with the live aggregator and step (normative rule in M.13, §H), then continue the open hour from the Store | D-11 | V18, V18b, V43 |

---

### M.10 Bands and verdict function (D-04)

**Band function**

```python
BAND_RANK = {"low": 0, "watch": 1, "elevated": 2, "high": 3}   # never compare band strings

def band(M, shifted=False):          # interior scale for all spaces by default
    if M is None: return None          # verdict() passes M_C = None (glue contract, M.7)
    d = 1.0 if shifted else 0.0
    if M <= 1.0 + d: return "low"      # [R2a-42] "green up to 1"; M = 1 -> low is an INFERRED convention ([R2b-17] words it "MI < 1")
    if M <= 2.0 + d: return "watch"    # [R2a-42, R2b-17] PROVEN edge
    if M <= 3.0 + d: return "elevated" # split at 3 INFERRED: index 3 = visual findings [R2a-02]; ASHRAE criterion M <= 3.00 [ASH-E-02]
    return "high"
```

**Option (off by default): non-interior shift.**
- The published non-interior scheme [R2a-42, R2b-17] moves the green and yellow edges to 2 and 3, with red above 3.
- The product's shifted "high" edge of 4 is INFERRED: it extends the D-04 split by the same +1. It is not in the research.
- Applying the shift to crawls, attics or garages is not in the research either (D-04).

**Space kinds (ledger Part 2 §B, verbatim)**

| D-14 type | Ground contact | path | attic | ground_coupled |
|---|---|---|---|---|
| room, bathroom | none | room | no | no |
| room, bathroom | below_grade, slab, **not_sure** | bracket | no | yes |
| below_grade | – | bracket | no | yes |
| crawl_space | – | bracket | no | yes |
| garage | – | bracket | no | yes |
| attic | – | bracket | yes | no |

- Ground contact is Required for rooms and bathrooms, with no preselected value; not_sure maps to below_grade (ground-coupled, conservative). This changes D-14 (SO-3).
- Exterior-surface rooms (M.7 room terms: `exterior_surface` ≠ no and ground contact = none) without valid outdoor data reach the bracket rule because their M_E is None this hour (glue contract, M.7). They need no special kind.
- An interior room (`exterior_surface` = no and ground contact = none) has E = L (method room_air, D-05), so it takes rule 2 and can be "low".
- A ground-contact room is on the bracket path whatever its `exterior_surface` answer (kind table above). With `exterior_surface` = no it has no E without a probe, so it never takes rule 2 and never raises AIR_ONLY (Test S-26).

**Verdict function (normative; ledger Part 2 §B: Math §M.10 code with the unreachable branch removed, C-36)**

```python
def verdict(M_L, M_E, M_C, probe_valid, e_method, kind, shifted=False):
    # M_E and M_C follow the glue contract (M.7): None unless valid this hour;
    # M_C is None when C is unavailable, paused, partial or collapsed.
    if M_L is None:                               return ("unavailable", None, None)   # D-17
    if probe_valid and M_E is not None:           return (band(M_E), None, "measured") # rule 1
    if kind.path == "room" and M_E is not None:   return (band(M_E), None, e_method)   # rule 2
    bL, bC = band(M_L), band(M_C)                                                      # rule 3
    if bC is None:
        v, q = (bL, "at_least") if BAND_RANK[bL] >= BAND_RANK["watch"] else ("uncertain", None)
    elif bL == bC:
        v, q = bL, ("bounded" if bL == "low" else None)
    elif BAND_RANK[bL] >= BAND_RANK["watch"]:
        v, q = bL, "at_least"
    else:
        v, q = "uncertain", None
    if kind.attic and not probe_valid and v == "low":                     v, q = "uncertain", None  # rule 4 [R4b-30]
    if kind.ground_coupled and not probe_valid and bC is None and v == "low": v, q = "uncertain", None  # rule 5 [R2a-45], defensive
    return (v, q, "bracket")
```

**D-04 rule 3 as reworded (SO-4):** "if band(L) = band(C), report that band, with qualifier `bounded` when that band is low; else if band(L) ≥ watch, report band(L) with `at_least`; else `uncertain`."
- The former third bullet ("bands differ, band(C) low → low, bounded") can never be reached: when the bands differ and band(L) < watch, band(L) is low, so band(C) low would make them equal. V40 asserts 0 reachable band pairs (documentation) and runs an exhaustive check over `verdict()` itself (0 violations). Test V-3 becomes "no third branch exists".
- This answers the probe-less-crawl question (SO-4, O-07): a probe-less crawl can show `low, bounded` only when C (with the CR-3 candidates) is itself low.
- Rules 4 and 5 are unchanged. Rule 5 is defensive: with the glue contract, bC None and bL low already give `uncertain` in rule 3.

**`band_source` (= the third element returned):** `measured` / `calibrated` / `design` / `room_air` / `bracket`. `e_method` ∈ {measured, calibrated, design, room_air} is E's method this hour. This is distinct from `surface_method` (the D-12 enum measured / calibrated / design / room_air / bounded).

**`mold_risk` attributes and reason keys (ledger Part 2 §J)**
- **Attributes of `mold_risk`:** `qualifier` (`at_least` / `bounded` / none), `band_source`, `reason`, `reason_codes`.
- **`mold_risk.reason` keys:**
  - `measured_surface` (rule 1);
  - `calibrated_estimate`, `design_estimate`, `interior_room_air`, `outdoor_not_colder_room_air` (rule 2);
  - `bracket_agree`, `bracket_bounded`, `bracket_at_least`, `bracket_uncertain` (rule 3);
  - `attic_needs_probe` (rule 4);
  - `ground_needs_probe` (rule 5);
  - `not_valid` (air invalid).
- Mapping used by `core/verdict.py`: the key is that of the rule that set the final verdict. Rule 2 with `room_air` gives `interior_room_air` in an interior room and `outdoor_not_colder_room_air` in an exterior-surface room with To ≥ Ti (M.7 room terms; rule 2 is reached only on the room path, ground contact = none). Rule 3 gives `bracket_bounded` for equal low bands, `bracket_agree` for other equal bands, `bracket_at_least` and `bracket_uncertain` otherwise. Because rule 5 is defensive (above), `ground_needs_probe` is not emitted by the current rule set.
- `mold_risk.reason_codes` = the keys of all active codes (Surface §5.11).

V40 covers every branch, including the cases that the old string comparison got wrong, the glue-contract cases and the not_sure kind (see M.14).

**Near a boundary (qualifier only; D-04 reason-text change → SO-4)**
- NEAR_BOUNDARY is raised when |M − edge| < 0.5 for an active-scheme edge (interior {1, 2, 3}; shifted {2, 3, 4}); strict: M 1.5 off, 1.6 on (V40). Kind I.
- Its exact en text is in Surface §5.11 (ledger Part 2 §A); this section does not restate it. Basis [R2a-13].
- **`mold_index.model_uncertainty`:** a single key, `authors_lab_estimate`. Text: "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown."
- The bare `model_error` attribute is deleted from `mold_risk` and `mold_index`.
- **README item 3:** "The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field accuracy is unknown, and field studies show the index is sensitive to its inputs and parameters [R2a-31, R7-37]."
- **NEAR_BOUNDARY never counts toward `result_limited` and never drops confidence.** It is true across most of the watch and elevated ranges (V40: M 1.6 → true; M 1.5 → false), so counting it would keep those signals on permanently. `result_limited` follows the RL set (Surface §5.11 / ledger Part 2 §D, CR-2, pending SO-1); confidence follows Surface §5.10 (ledger Part 2 §C).
- Basis for the wording change: D-04's "model error is about ±0.5" conflicts with D-18 ("no accuracy figure"). [R2a-13] is a lab estimate and not field-validated, and [R7-37, R2a-31] show larger sensitivity.
- There is **no hysteresis**: M already integrates over time (D-04).

---

### M.11 Critical surface temperature solver (D-13)

**Problem.** Given the air vapor pressure e and the class, find Ts* such that g(Ts) = 100·e / e_w(Ts) − RHcrit(Ts, class) = 0. RHcrit depends on Ts, so this needs iteration [ASH-E-03, ASH-E-05].

**Method**
1. If e is invalid or e ≤ 0 → None, reason INPUT_INVALID.
2. Compute Td from P4. If Td is outside −45 to +60 °C → None, OUT_OF_RANGE.
3. Set lo = max(Td, 1e-9) (the 1e-9 °C floor is a DP numerical guard, D-13) and hi = 60 °C (the Magnus upper limit [R3-30]). Above 0 °C, RHs at Td is 100 and RHcrit is below 100, so g(lo) ≥ 0 whenever Td > 0.
4. **No root:** if g(lo) < 0, return **None** with reason **NO_GROWTH_TEMPERATURE**.
   - This happens when Td ≤ 0 °C. V13 confirms there is no root for any Td in [−20, 0] °C, any class.
   - It is routine in cold and very cold climates when the air is dry (for example air 20 °C / 20 % → no root, V13).
   - The entity shows unknown with that reason. **The dew point is never reported under this name.** The dew point has its own entity (D-13).
5. If g(hi) ≥ 0 → None, OUT_OF_RANGE.
6. **Plateau join:** if the bracket contains the class's join temperature (20 °C VS/S; 7 °C MR/R), narrow it to the side that holds the **warmest** root: if RHs at the join is above the plateau value, set lo = join; otherwise set hi = join.
7. Bisect until hi − lo < 1e-10 K (at most 200 iterations). Both are DP numerical tolerances (D-13).

**Reason codes and the entity (ledger Part 2 §A2).** The core returns UPPER_SNAKE solver codes; the glue writes their lower_snake key to the `reason` attribute of `critical_surface_temperature`. These are entity reasons, not validity flags. The entity is available, with state unknown (None) when the solver returns None; it is unavailable only when the air inputs are invalid.
- **`critical_surface_temperature.reason`:**
  - `no_growth_temperature`: "No surface above freezing can reach the growth threshold at the current moisture level. The air dew point has its own sensor."
  - `out_of_range`: "Air here is outside the range the humidity formulas cover, so this value cannot be calculated this hour."
  - `input_invalid`: "Air humidity is zero or not usable, so this value cannot be calculated."

**Uniqueness and the warmest root (INFERRED; the warmest-root choice is a DP)**
- Within one branch g is strictly decreasing. V13 scans Td from 0.25 to 49.75 °C, all four classes, on a 0.01 K grid, and finds no case with more than one sign change at that resolution.
- Across the plateau join, RHcrit steps down (0.04 %RH at 20 °C for VS/S; 0.014 %RH at 7 °C for MR/R) [ASH-E-03, ASH-E-05]. g can then change sign three times within less than 0.01 K (V47).
- The solver returns the **warmest** root. That is the conservative choice: every surface warmer than it is unfavorable. The effect is at most about 0.008 K (V45).

**Tolerance band attribute**
- Corner propagation [R7-42] over air T ± δT and RH ± δRH. Defaults ±0.6 °C and ±5 %RH [R8b-10] (D-12; DPs in `core/const.py`; the HA help text does not print the value, it shows in the field).
- Report the min and max of the four corner solutions. If any corner has no root, the low end is reported as "no growth temperature".
- Example (V13, generic 23.0 °C / 55 %): **14.873 to 18.912 °C** around **16.964 °C**.

**Output:** native °C; the glue converts.

---

### M.12 Secondary criteria and diagnostics

These are diagnostics only. None of them feeds the verdict.

| Diagnostic | Definition | Basis / label |
|---|---|---|
| Hours above RHcrit, last 720 clock hours (30 days), for E and C | E: count of ring rows with Ts > 0 and RHs > RHcrit(Ts). C: count of rows whose `c_fav` bit is set (any candidate favorable). Invalid rows count as not above, and the data-coverage entity is shown alongside. No threshold, because none is in the research. | Cumulative time above a critical level [R2b-25], combined with the VTT/ASHRAE RHcrit [ASH-E-03]: **INFERRED** (Johansson used his own material RHcrit) |
| 30-day mean surface RH (**disabled by default**; labelled "superseded design criterion") | Mean of hourly RHs (best available series) over valid rows in the 720-h ring. Shown "applicable" only when the 30-day mean Ts is between 5 and 40 °C. | [R2a-16]; replaced by the mold index in Addendum e [ASH-E-02]. It was criterion (a) of three in 160-2009 (spot-check R8b-17). It over-flags [R2a-17, R2a-30]. Mean of hourly values: INFERRED. |
| Condensation and condensation possible | Ts > 0 °C: raw RHs ≥ 100, equivalent to Ts ≤ Td (over water), attribute `kind` = `dew`. **Ts ≤ 0 °C: Ts ≤ frost point (P2), attribute `kind` = `frost`.** Which Ts each entity uses, and when each is unavailable, follows the table below (ledger Part 2 §L). | P5, P4, P2. The frost point is warmer than the water dew point below 0 °C, so a dew-only test under-states (Surface V27). The frost physics is INFERRED; surface frost risk is not in the research. The frost path ships only once P2 is verified (O-30). |
| Dew-point margin | Ts − Td, in K | P4 |
| Wood EMC, % MC (**disabled by default**; crawl and attic) | EMC = (1800/W)·[Kh/(1−Kh) + (K1Kh + 2K1K2K²h²)/(1 + K1Kh + K1K2K²h²)] with h = RH/100 and T in °C:<br>W = 349 + 1.29T + 0.0135T²<br>K = 0.805 + 0.000736T − 0.00000273T²<br>K1 = 6.27 − 0.00938T − 0.000303T²<br>K2 = 1.91 + 0.0407T − 0.000293T²<br>**Input: a probe (E with method "measured") at the probe's temperature; otherwise air RH and air T, labelled "air". Never the C series.** h > 0.95 → unavailable, "outside the Table 4-2 range" (V17). | [R5-02] FPL-GTR-282 (2021) Eq. 4-5. Coefficients PROVEN; fraction layout INFERRED by recomputation. Table 4-2 tops out at 95 % RH [R5-03]. The data are "not reliable for scientific purposes", and species differ a lot at high RH [R5-06]. Hysteresis [R5-05]. The temperature validity range of the fit is NIR. |
| Calibrated f | Median of hourly (Ts − To)/(Ti − To) over hours with Ti − To ≥ 10 K on at least 7 distinct UTC days **and ≥ 48 qualifying hours; night hours only by default (Surface §5.5.2)** (DPs). Equivalent HA cf = 1/f. Spot readings become calibrated f only after at least 3 readings on distinct days (DP). Full rule below (§P). One function in the reference: `calibration_update()`. | [R3-01, R3-04, R3-09]. The factor swings under transients [R8a-17]. |

**Which Ts the surface entities use; condensation availability (ledger Part 2 §L, verbatim)**

| Situation this hour | Ts for `surface_temperature`, `surface_humidity`, `dew_point_margin` | `method` | `condensation` (primary) | `condensation_possible` |
|---|---|---|---|---|
| E available (probe; calibrated; design; room_air in an interior room or an exterior-surface room with To ≥ Ti) | E's Ts | measured / calibrated / design / room_air | On when Ts ≤ Td (Ts > 0 °C) or Ts ≤ frost point (Ts ≤ 0 °C); `kind` dew/frost | On C's T_cold where C is computed; otherwise unavailable |
| Probe-only space (ground-coupled, crawl, attic, garage) without a fresh probe, and C computed (full or partial) | C's T_cold | bounded; attribute `partial` | **Unavailable** (no best estimate exists) | On T_cold ≤ Td (or frost point); attribute `partial` |
| E and C both unavailable (exterior-surface room without valid outdoor; probe-only space with T_g missing, or attic without outdoor, and no probe) | none | — | Unavailable | Unavailable |

- `risk_possible`: on when band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed). Attribute `partial`. Unavailable when C is paused.
- The verdict ignores partial and collapsed C (§B).
- V24 is the partial (outdoor-missing) case.

The "unavailable where no best estimate exists" rule for `condensation` changes D-13 (SO-5).

**Calibrated f (ledger Part 2 §P, verbatim)**
- **From a probe:**
  - qualifying hour: valid, Ti − To ≥ 10 K (DP), night only by default (sun below the horizon; all hours if no sun entity);
  - the new f = the median over the 30-day buffer once qualifying hours cover ≥ 7 distinct UTC days AND number ≥ 48 (DPs).
- **Spot readings:** ≥ 3 qualifying readings on different UTC days.
- **Plausibility:** 0 < f ≤ 1. cf ≥ 1 maps to f = 1/cf.
- The persisted f never expires with the buffer. It is replaced by a newer qualifying calibration, a user entry, or `clear_calibration`.

---

### M.13 State variables and persistence (D-11)

**One Store per site entry.** Each space's `SpaceState` is a section of the site's Store, keyed by `subentry_id`, serialized with `json.dumps(sort_keys=True, allow_nan=False)` and versioned with migrations. The Store is the only persisted source.

**Store layout (ledger Part 2 §H, verbatim)**
- One HA Store per site entry: `Store(hass, 1, f"{DOMAIN}.{entry_id}", minor_version=1, atomic_writes=True)`, with per-space sections keyed by `subentry_id`.
- Written at every hour close and at unload or shutdown.
- **Per space:**
  - `schema_version`, `model_version`, `param_hash`, `first_hour`, `last_processed_hour`, `last_stop_ts`;
  - series L, E and C, each {m, tau, valid_hours, growth_hours, held_hours, paused_hours, hours_by_method (E only), approximate_hours};
  - the open-hour accumulator;
  - the 720-row ring: hour, ti, e, to, to24, ts_probe, ts_e, method_e, t_cold, t_cold_excl_tg, tg_used, c_fav, ts_c, valid_bits, flags_bitmask, approx_bit;
  - calibration_samples: (utc_day, ti, to, ts, sun_below_horizon), ≤ 2,000;
  - the persisted calibrated-f record {f, date, n_hours, route}, kept separately from the buffer;
  - spot_readings;
  - gap_log;
  - an input tracker per role {last_value, last_value_change, last_report_seen};
  - flag persistence state (NEAR_GRADE_COLDER day history, PARAMS_CHANGED).
- **Per site:**
  - daily_outdoor_means (≤ 405 rows);
  - outdoor_24h;
  - tg_learned, tg_days, valid_days_in_window;
  - the outdoor input tracker.

**Field notes (this section)**

| Field | Type | Notes |
|---|---|---|
| `schema_version` | int | 1. A Store migration function handles upgrades. Unknown or newer version → **refuse; the glue raises `store_unreadable`** (below). |
| `model_version` | str | e.g. `vtt-ashrae160e-1.0`. Bump it when any equation or constant changes. |
| `param_hash` | str | sha256 (16 hex characters) of `json.dumps(members, sort_keys=True)` over the member list below (reference `param_hash()`). A mismatch on load or after a saved option change → keep M and raise PARAMS_CHANGED (D-11). |
| `first_hour`, `last_processed_hour` | int (UTC hour index) | `first_hour` drives HISTORY_SHORT (§N below); `last_processed_hour` drives the backfill range and the never-re-run rule (M.8) |
| `last_stop_ts` | float | HA stop time (M.8). Holds are cut here. |
| series L/E/C | as listed | m and tau at full float precision. `hours_by_method` keys: measured, calibrated, design, room_air. `approximate_hours` counts long-term-statistics warm-up hours. The reference's `SeriesState.hours_unfav` is tau. |
| accumulator | per input `(last_reported_ts, value)`; `hour_start`, `cursor_ts`, `cov_s`, sums, out-of-Magnus bit | Lets the open hour survive a restart (V18b) |
| ring | columnar arrays of up to 720 rows (DP `RING_HOURS`, D-11) | `valid_bits` = air, outdoor, probe, E, C. `ts_c` is the chosen candidate on C growth hours and null otherwise. `approx_bit` marks warm-up hours. Floats rounded to 4 decimals (DP, for size; estimate about 80–120 KB per space, UNMEASURED). RHs and RHcrit are recomputed, not stored. |
| calibration_samples / calibrated-f record | as listed; `calibration_samples` holds up to 2,000 rows (DP, D-05) | §P (M.12) |
| spot_readings | `(utc_ts, ts, ti, to)` | From the `record_surface_reading` action |
| gap_log | Longest gap in hours; coverage over 720 h | DATA_GAPS (coverage < 90 %; exactly 90 % → off) and HISTORY_BROKEN (gap > 72 h; 72 h → off); DPs |

**`param_hash` members (one definition; HA §7.8 and Test H-4, H-24 and Q-4 point here; register §0.3 O-58, RESOLVED-v0.2)**

A saved change raises PARAMS_CHANGED and keeps M (D-11) exactly when it changes `param_hash`. Members are the **user settings that change a series' M for the same recorded inputs**. Each is hashed as its effective value for this space (a per-space override, else the site default), in internal units; a field that does not apply to the space type is hashed as None.
1. Material class and the soiled toggle; k3; `model_version`.
2. `spot_preset`; the user-entered calibrated f or cf, as saved in the Calibration option (None when absent).
   - `clear_calibration` changes the hash only when it removes a user-entered value.
   - An automatic calibration (probe or spot readings) never writes the option, so it never changes the hash, even when it replaces the persisted f record (§P).
3. The entered ground reference T_g (site, in °C), or None while the learned T_g is used. Switching between entered and learned changes it. Hashed only in spaces that use T_g (ground-coupled kinds, §B).
4. `exterior_surface`, `ground_contact`, `joist_offset`, `room_above` (the linked subentry, or None).
5. The RH offset of each linked humidity sensor (O-29).
6. The linked input entities that feed a series: air temperature, air humidity, probe, and the site outdoor temperature source. The outdoor source is hashed only in spaces whose E or C can use outdoor T (Surface §5.3.1; the NO_OUTDOOR_SOURCE condition of canonical §A).
7. Freshness: the stale limits, the frozen limit and `probe_frozen_movement`.

**Not members** (no PARAMS_CHANGED):
- Automatic calibration updates of f, and learned-T_g updates. They are calibration or learning results, not settings; the ring records `method_e` and `tg_used` per hour.
- Tolerance (feeds only the tolerance attributes, M.7) and the outdoor humidity entity (flags and diagnostics only).
- Band scheme. It does not change M; bands are recomputed from M every hour, so the change applies at once and a recompute would change nothing.
- Name; `wall_covering`, `crawl_type`, `attic_type` (flags only); `calibration_night_only` (affects only future calibrations); `air_sensor_rating_min` / `air_sensor_rating_max`.
- `near_equipment` / `equipment_entity`, `duct_probe`, `wood_mc`, `reference_space` (flags and diagnostics only); the warm-up, air-humidity reference and detailed-diagnostics options.

The reference `param_hash(cls_key, k3, extra)` hashes the class, k3 and model version plus an `extra` dict; the glue passes members 2 to 7 in `extra`. Which members `recompute_from_history` can re-apply to stored hours is stated under recompute below.

**HISTORY_SHORT (ledger Part 2 §N, verbatim)**
- On while (current hour index − `first_hour`) < 720.
- `first_hour` = the first processed hour, reset by reset or Store restart. After recompute it is the first replayed hour.
- It counts elapsed hours, not valid hours. DATA_GAPS covers validity.

**SiteState (per site, in the same Store)**
- `daily_outdoor_means`: up to 405 rows of `(day_index, valid_hours, mean)` for T_g learning.
  - Method per Surface §5.4: the most recent window of at most 405 days that holds at least 365 valid days (a day needs at least 22 valid hours: DP, D-06 "90 % coverage", Surface §5.4), fitted with a one-harmonic annual curve whose mean term is T_g.
  - The 405-day cap allows at most 40 missing days in total. The harmonic fit removes the bias a plain mean gets when missing days cluster in one part of the year. In V26, a 36-day gap at the coldest point biases a plain mean by +0.5 to +2.1 K, while the fit's bias is 0.000.
  - The fit's residual bias for real, non-sinusoidal years is UNMEASURED.
  - UTC day indices are timezone- and hemisphere-neutral (V26 north/south twins give the same T_g).
- `outdoor_24h`: the last 24 hourly To values, for C's thermal-inertia cold side (D-05).
- `tg_learned`, `tg_days`, `valid_days_in_window`: these feed the site `ground_reference` entity attributes `days_of_data` and `valid_days_in_window` (HA §7.11).

**No RestoreSensor (ledger Part 2 §H, verbatim; changes D-11's mechanism → SO-7)**

Sensor entities do not use RestoreSensor. Index entities are seeded from the Store; instantaneous entities stay unavailable until the first valid hour closes (HA §7.15).
- **Seeded from the Store at startup:** `mold_index`, `index_room_air`, `index_cautious`, `mold_risk`, `risk_elevated`, `risk_possible`, `confidence`, `hours_above_critical_*`, `data_coverage`, `calibrated_factor`, `ground_reference`. They are subject to the availability check at the first heartbeat.
- **Unavailable until the first valid hour closes after startup:** every instantaneous output (surface T and RH, dew point, margin, critical temperature, condensation, condensation possible, duct condensation, ventilation adding moisture, outdoor air drier, dew-point rise, wood EMC).

**Backfill (ledger Part 2 §H, normative; replaces the v0.1 V43 hold)**
- **Sensors:** `state_changes_during_period`. Each row is a report at `last_reported_ts`, or `last_updated` when that column is NULL (NULL means equal [SRC-REC]). A value change is a change in the converted value.
- **Weather:** `get_significant_states(..., significant_changes_only=False)`. Each row is a report at `last_updated`. A value change happens only when the converted temperature attribute changes (identical to the live tracker).
- A recorded value is fresh until the earliest of:
  - the next row;
  - its report time + the stale limit;
  - the next HA stop.
- The last row before an HA stop whose `last_reported` is unknown (VERIFY-HA, O-32) gets no extension beyond its stale limit.
- **No backfill-only hold.** No approximate label for recorder backfill.
- Replay goes through the live accumulator and tracker code. Hours with no fresh data stay paused.
- **Long-term statistics warm-up** (opt-in, first setup only):
  - every warm-up hour sets `approx_bit` and counts in `approximate_hours`;
  - HISTORY_APPROXIMATE is raised while such hours are in the ring;
  - unusable statistics → WARMUP_SKIPPED.

Notes (this section):
- Reference: `backfill_segments()`; V43 shows the §H rule recovers all 6 live-valid hours of a steady sensor. Four of them are ambiguous under the restart guarantee below, because the same recorder row could also come from a sensor that fell silent (V43 silent-then-re-report row). V43's "hold to 24 h" output is a documentation vector of the change-only hazard and is **not product behaviour**.
- Residual limitations (README):
  - a weather source that refreshes other attributes while its temperature feed is dead looks fresh. The frozen limit catches it after 24 h (§F);
  - a sensor that is silent for longer than the stale limit and then re-reports the same value looks fresh in backfill for that whole span, although it was INPUT_STALE live (ambiguous category 3 of the restart guarantee below; V43 silent-then-re-report: live 4 valid hours, backfill 6). Whether the recorder stores a row per report is the O-32 platform check.
- The canonical §H sentence "exactly the live method" holds for the code path. Outputs can differ from a live run only on the three ambiguous categories below.
- In the live tracker any weather update is a report, and only a change in the converted temperature is a value change. `last_updated` is unusable for the frozen test, not for freshness.

**Unreadable or newer-version Store (ledger Part 2 §H, verbatim)**
- Never overwrite the file.
- Risk and index entities are unavailable, and the series are paused (no stepping).
- Raise the fixable Repairs issue `store_unreadable_<entry_id>` (ERROR).
- **Fix "Start again from zero"** (exact en): "Saved mold index history could not be read. Start again from zero? Hours still in the recorder are replayed; earlier conditions are not counted."
  - On confirm: M = 0 and τ = 0 for all series, `first_hour` = now, backfill from recorder retention, HISTORY_SHORT and HISTORY_BROKEN set.
- For a newer schema, the fix text adds: "Saved history from a newer version will be discarded."
- "Recompute from history" is not offered here, because the ring buffer lives in the unreadable Store. Reference: `CoreSpaceState.from_json()` raises `StoreUnreadable`.

**`recompute_from_history` (D-11)**
- `recompute_from_history` restarts every series at M = 0, τ = 0 and replays the ≤ 720-hour ring with the current parameters.
- E is rebuilt from `ti`, `to`, `ts_probe` and the current method settings (`param_hash` members 1 to 4).
- C is rebuilt with the same `cold_bound()` function as a live hour (Surface §5.3.1; reference `cold_bound_space()` for the type, ground contact and `exterior_surface` mapping), from the ring's `ti`, `to` and `to24`, the current T_g and the current `joist_offset`. Ti_above comes from the linked room-above space's ring row for the same hour; if that row is missing or invalid, the candidate is absent, as in a live hour. So members 1 to 4 (class, k3, f, preset, T_g, `exterior_surface`, `ground_contact`, `joist_offset`, `room_above`) are all re-applied. With unchanged settings the rebuilt T_cold equals the stored `t_cold` to the 4-decimal rounding level; `t_cold` and `t_cold_excl_tg` stay in the ring for display and as that cross-check.
- Members 5 to 7 (RH offset, linked input entities, stale and frozen limits, `probe_frozen_movement`) **cannot** be re-applied: the ring stores hourly means and validity bits built with the settings in force at the time. Recompute replays those hours as stored; the new settings act on hours closed after the change. The README states this.
- It clears PARAMS_CHANGED. It sets `first_hour` to the first replayed hour, so HISTORY_SHORT follows §N.
- It is approximate: the stored inputs are rounded to 4 decimals and the ring holds only 30 days. So the result matches a live run only to about the 1e-4 input level, and history older than 30 days cannot be re-run.
- **Its result text (exact en):** "Recompute starts from zero and replays at most the last 30 days of stored data. Index accumulated before that is discarded, so the result can understate risk."

**Reset (D-11, "with confirmation")**
- Reset is all-series only: every series is reset (M = 0, τ = 0), `first_hour` = the current hour (so HISTORY_SHORT is set), and PARAMS_CHANGED is cleared. There is no per-series reset; the `series` field is deleted from `reset_index`.
- The confirmation mechanism (Repairs fix flow for the button; `confirm: true` for the action) is specified in HA §7.16 (ledger Part 2 §I).

**Restart guarantee**
- **Store round-trip without missed hours** gives bit-identical M, τ and closed-hour means compared with an uninterrupted run:
  - at an hour boundary (V18);
  - mid-hour with a non-empty accumulator (V18b).
- **Backfill** follows the §H rule above through the live code path. Ambiguous hours are counted and reported, never compared. This is the one definition: Test T4 (parity rule, H-15, VM-7, C10), the Test §H addendum and HA §7.15 "Backfill: HA mechanics" use exactly these three categories:
  - hours whose freshness depends on a last-row-before-stop with unknown `last_reported` (O-32);
  - hours that come from a CSV replay;
  - hours that overlap (`last_updated` + stale limit, `last_reported_ts`) of a row whose `last_reported_ts` − `last_updated` exceeds the stale limit. The recorder keeps one row per value change and fills `last_reported_ts` with the latest same-value report (HA §7.15 backfill mechanics [SRC-REC]), so same-value reports in between are not stored. A sensor that went silent for longer than the stale limit and then re-reported the same value was INPUT_STALE live, but looks continuously fresh in backfill. Reference: `backfill_ambiguous_spans()`; V43 silent-then-re-report row (documentation). Whether the recorder writes a row per report or updates `last_reported_ts` in place is part of the O-32 platform check (INFERRED from HA §7.15 until verified).
- Every other hour is identical to the live run (V43: 0 mismatched hours outside the ambiguous set).
- Hours while HA was down stay paused (V42).

---

### M.14 Reference test vectors

**Rules for these vectors**
- All values come from `vtt_reference.py` (revision 0.6). Tests assert to ±0.0005 at 3 decimals, or exactly where marked.
- **Tests chain unrounded values.** Where an input is the output of another vector (for example e in V02 and V13), the test calls the function; it never types the rounded number.
- Every VTT vector uses the published ASHRAE form [ASH-E-01 to ASH-E-11]. None is provisional.
- k3 = 0.1 unless stated.
- **Shipped tests use generic inputs only.** Cross-checks against the first validation site's reading (EX01–EX03) live in `docs/examples/` or the validation report and are never part of the product test suite. The CI string grep (G-1) cannot catch bare numbers, so this placement rule is what keeps them out. The reference enforces it in its output: `--json` emits only the 41 normative vectors, and `--examples` emits EX01–EX03 to a separate file, each record labelled `"scope": "docs_examples_only"`.
- New or changed expected values come only from re-running the reference (O-45).
- "Cross-check" column types:
  - **external** = a value published in a primary source;
  - **self** = self-consistency with the research team's own arithmetic, with algebra, or with an independent implementation (INFERRED);
  - **none**.

| ID | What | Inputs | Expected output | Parameters / source | Cross-check |
|---|---|---|---|---|---|
| V01 | Vapor pressure and dew point | T 23.0 °C, RH 55.0 % | e = **15.414** hPa (full 15.413810405368805); Td = **13.470** °C | P1, P3, P4 [R3-30, R7-18] | none (self) |
| V02 | Surface RH | e = `vapour_pressure(23.0, 55.0)`, unrounded; Ts 21, 20, 19, 18, 17, 16, 15 °C | **62.130, 66.080, 70.315, 74.856, 79.729, 84.961, 90.580** % | P5 | none (self) |
| V03 | DIN boundary case | Ti 20 °C, RHi 50 %, Te −5 °C, RHs target 80 % | θsi,min = **12.617** °C; f_Rsi = **0.705** | P1, P5 [R2b-36] | self: R2b-37 12.62 / 0.705 (INFERRED arithmetic). external, partly: f_Rsi ≥ 0.70 is the DIN condition [R2b-36]. |
| V04 | RHcrit | Ts 0, 1, 5, 7, 10, 13, 15, 17, 20, 25 | VS/S **100.000, 97.027, 88.016, 85.014, 82.030, 80.484, 80.039, 79.912, 80.040, 80.000**. MR/R: the same to 7 °C, then **85.000**. Dip below 80 from **15.324** to **19.386** °C, minimum **79.912** at **17.104** °C. | V1 [ASH-E-03, ASH-E-05] | self: R2a-04 rounded values. Do NOT assert 80.0 at 15 °C. Shape matches ASHRAE Figure 6.1 (visual). |
| V05 | Mmax | 20 °C at RHs 100 / 90; 5 °C at RHs 90 | VS **6.000 / 3.995 / 2.104**; S **5.300 / 3.045 / 1.266**; MR **3.500 / 1.500 / 0.787**; R **2.000 / 0.889 / 0.469** | V3 [ASH-E-08, ASH-E-11] | self: R2a-09 (INFERRED arithmetic) |
| V06 | Growth denominator f | (23.0, 85), (20, 97), (14.0, 97), (20, 100), (5, 100), (1, 100), W = 0; (20, 97) W = 1; (50, 100) | **1420.800, 249.232, 317.641, 163.204, 418.920, 1251.500** h; W = 1: **286.685** h (×**1.15027**); f(50, 100) = **87.525** h → max VS increment **0.02285**/h | V2 [ASH-E-06] | none |
| V07 | Constant run, VS | Ts 20 °C, RHs 97 %, 8,760 h | First hour with M ≥ 1 = **250**; M ≥ 2 = **375**; M ≥ 3 = **500**. M(24 h) **0.096**, M(168) **0.674**, M(720) **4.701**, M(2160) **5.504** = Mmax **5.504** | V1–V9 | self: closed form f/k1 = 249.232 h, within 0.3 % |
| V08 | Constant run, VS | Ts 23.0 °C, RHs 85 % | M ≥ 1 at **1435** h (**59.792** d). M(720) **0.504**, M(2160) **1.933**, M(8760) **2.625** = Mmax | V1–V9 | none |
| V09 | Class comparison (W per class) | Ts 22 °C, RHs 90 %, 8,760 h | VS: M ≥ 1 at **662** h, M ≥ 3 at **1339** h, M(720) **1.175**, M(2160) **3.987**, plateau **4.000**.<br>S: **1322** h, **7159** h, M(720) **0.546**, M(2160) **1.419**, M(4320) **2.411**, M(8760) **3.042**, Mmax **3.050**.<br>MR: never reaches 1; M(720) **0.066**, M(8760) **0.756**, Mmax **1.500**.<br>R: M(8760) **0.308**, Mmax **0.889**. | [ASH-E-06, ASH-E-11] | none |
| V10 | Wet/dry cycle, VS | Repeating 24 h: 16 h at 25 °C / 98 % then 8 h at 15 °C / 73 %; 150 days | k3 0.1: M ≥ 1 at day **11.500**, M ≥ 3 at day **23.292**, M(day 150) **5.678**.<br>k3 1.0: **12.500**, **24.625**, **5.655**. | Cycle from [R9a-07] | external observation [R9a-07]: microscopic about day 76, visible about day 90. Model ahead by **6.6×** (M 1 vs microscopic) and **3.9×** (M 3 vs visible) at k3 0.1. See M.15. |
| V11 | Decline from M = 2.000 just after a growth hour | Ts 20 °C, RHs 50 %, 48 h | k3 0.1: hours 1–6 each **−0.000133** (M **1.999202** at h6); hours 7–24 **0** (M **1.999202** at h24); h25 **1.9991353**; h48 **1.9976012**.<br>k3 1.0: h6 **1.99202**, h24 **1.99202**, h25 **1.991353**, h48 **1.976012**. | V7 [ASH-E-09] | none (rates PROVEN) |
| V12 | Edge cases (start M = 1.5 unless noted) | See right | Ts 0.0 / RHs 100 → decline, **1.499867**.<br>Ts −5 → decline, **1.499867**.<br>Ts −46 → **decline**, **1.499867**.<br>Ts 1e-9 / RHs 100 → growth, **1.500000**.<br>Gap (None) → paused, **1.5**, τ 3 → 3.<br>Air invalid → paused, **1.5**, τ 3 → 3.<br>Ts 50.5 → held, **1.5**.<br>L with air 65 °C (ē None) → held, **1.5**, held_hours 1.<br>L with air −50 °C (ē None) → decline, **1.499867**.<br>E probe 40 °C with ē None → held, **1.5**.<br>NaN → paused.<br>M 0 decline → **0.0**.<br>M 5.999 at 20 / 100 → **5.9990282**.<br>M 5.4 at 20 / 90 (Mmax 3.995) → **5.4**, τ = 0.<br>Air 20 °C / 50 % on a 5 °C surface → RHs **100.000**, condensation True.<br>Ts 1e-13 / RHs 100 → Mmax guard **6.000**. | V8, P5, §E, DPs | none |
| V13 | Critical surface temperature | e = `vapour_pressure(23.0, 55.0)` (Td 13.470) | VS/S **16.964** °C; MR/R **15.993** °C.<br>Tolerance band (VS, ±0.6 °C / ±5 %RH): **14.873 to 18.912**.<br>Air 20 °C / 50 %: VS **12.491**, MR **11.695**.<br>Td −3 °C → **None, NO_GROWTH_TEMPERATURE** (`reason` `no_growth_temperature`).<br>Air 20 °C / 20 % → **None, NO_GROWTH_TEMPERATURE**.<br>RH 0 (e = 0) → **None, INPUT_INVALID** (`input_invalid`).<br>Td −46 °C → **None, OUT_OF_RANGE** (`out_of_range`).<br>No root for any Td in [−20, 0] °C, all classes: **True**.<br>Uniqueness scan: **0** multi-root cases. | M.11 | none (EX03 holds the site cross-check) |
| V14 | f-model room example | Air 20 °C / 50 %, To 0 °C | f 0.50 → Ts **10.000**, RHs **95.128**; f 0.70 → **14.000**, **73.108**; f 0.80 → **16.000**, **64.286** | [R3-04], P5 | self: cf 2.0 → f **0.500** [R3-09, R8a-11]. V14 shares V48's cf 2.0 / 1.25 points. Regenerated per O-46. |
| V15 | C envelope chooses the dew point | Band 5–20 °C; air 20 °C / 60 %; M = 0; VS | Td **11.995**; chosen Ts **11.995**; ΔM **0.0043281**. ΔM at the 5 °C cold bound: **0.0023871**. | M.7 | none (supports D-03's own check) |
| V16 | Hourly aggregation | T: 18 °C from −600 s, 22 °C from +1200 s, 20 °C from +2700 s. RH: 80 % from −900 s, 50 % from +1800 s. | T̄ **20.167**; ē **15.220** hPa; equivalent RH **64.581** %. O(1) accumulator equals the batch result: **True**.<br>Forbidden naive mean RH **65.000** gives e **15.319**.<br>Only 1500 s of coverage → **invalid**.<br>Samples more than 2 h old at hour start → **invalid**.<br>Air 65 °C / 20 % all hour: accumulator and batch both valid with ē None: **True**. | M.8, §E | none |
| V17 | Wood EMC | 21.1 °C at 80 / 85 / 50 %; 26.7 °C at 80 / 95 %; 21.1 °C at 96 % through the checked input | **15.990, 17.952, 9.243, 15.723, 23.603**; 96 % → **None** (outside Table 4-2) | [R5-02] | **external**: Wood Handbook Table 4-2 (FPL-GTR-282, 2021, p. 4-3): 16.0, 17.9, 9.2, 15.7, 23.6 [R5-03, R5-04]. Within 0.1 % MC, as recomputed in [R5-02]; FPL itself states no fit tolerance. |
| V18 | Store round-trip at an hour boundary | V10 cycle with a gap every 97 h; JSON round-trip at hour 1000 of 2000 | M uninterrupted = M restored = **5.678020178046319**; identical **True** (exact) | M.13 | none |
| V18b | Mid-hour restart | Seeded random T/RH events over 6 h; accumulator and series serialized at hour 2 + 1234.5 s; restored; remaining events fed | Hours closed **6**, valid **6**; closed-hour means identical **True**; M identical **True** (exact) | M.8, M.13 | none |
| V19 | Calibrated f (`calibration_update`, §P) | 48 qualifying night hours on 7 UTC days (days 0–5 × 7 h, day 6 × 6 h; Ti 20, To 0, Ts 14.0 / 14.1 / 14.2 by day) plus **9 hours with Ti − To = 5 K at f 0.5** | f = **0.705**, status `updated`; qualifying hours **48**, days **7** (exact). If the Ti − To filter is skipped: **0.700** (so the test detects it). 47 qualifying hours on 7 days → **None** (status `none`). 48 qualifying hours on only 6 days → **None** (status `none`). | §P DPs; regenerated per O-45 | none |
| V20 | Published °C and °F RHcrit forms agree (EG-2) | All 64 sign patterns (constant term fixed positive, so 2³ × 2³) of Eq. 6-2a [ASH-E-03] vs 6-2b [ASH-E-04] | Best pattern (−, +, −) in both. Max difference **0.02705** %RH on both grids. Second best: **30.620** on a 0.5 °C grid (41 points, 0–20 °C); **30.635** on a 0.01 °C grid (2001 points). °F form at 68 °F → **80.013**; at 44.6 °F → **84.996**. | Test only | **external**: two published forms agree |
| V40 | Verdict function and glue contract | See right | Room, exterior, E 1.5 calibrated → **watch** (calibrated).<br>Interior room L = E = 0.8 → **low** (room_air).<br>Interior bathroom L = E = 0.5 → **low** (room_air).<br>Exterior bathroom, no outdoor, L 0.5 → **uncertain**; L 2.5 → **elevated, at_least**.<br>Crawl L 2.5 / C None → **elevated, at_least**; L 3.5 / C None → **high, at_least**; L 2.5 / C 3.5 → **elevated, at_least**; L 1.5 / C 2.5 → **watch, at_least**; L 0.5 / C 0.8 → **low, bounded**; L 0.5 / C 1.5 → **uncertain**; L 3.2 / C 3.6 → **high**.<br>Attic L 0.5 / C 0.8, no probe → **uncertain**; attic probe E 0.5 → **low** (measured).<br>Below-grade L 0.5 / C None → **uncertain**.<br>Room on slab L 0.5 / C 0.7 → **low, bounded**.<br>L None → **unavailable**.<br>**Glue contract:** exterior room, outdoor lost for 4 h after valid E (stored M_E 0.4): L 0.5 → **uncertain**; L 2.5 → **elevated, at_least**. Crawl with a stale probe (stored M_E 3.5), L 0.5, C unavailable → **uncertain**. Crawl L 0.5, partial C 0.5 → **uncertain**. Below-grade L 0.5, collapsed C 0.5 → **uncertain**.<br>**Ground contact not_sure:** kind = bracket, ground-coupled; L 0.5 / C None → **uncertain**; L 0.5 / C 0.7 → **low, bounded**.<br>Deleted rule-3 branch: reachable band pairs **0** (documentation; 0 by construction).<br>**Exhaustive check over `verdict()`:** every bracket kind, both band schemes, a 14-point M_L grid × (14-point M_C grid + None): **2,940** cases, **270** `low, bounded` outputs, **0** violations (`low, bounded` only when band(L) = band(C) = low; every non-attic L = C = low case returns it).<br>band(1.0) = low; band(3.0) = elevated; shifted band(3.5) = elevated. NEAR_BOUNDARY: M 1.6 true, M 1.5 false.<br>`"elevated" >= "watch"` → **False** (the pitfall). | M.7, M.10 (§B) | none |
| V41 | M above Mmax under favorable conditions | 2,000 h at 20 °C / 97 %, then 2,000 h at 20 °C / 85 %, then 720 h at 20 °C / 70 %; VS | After wet: **5.504**. Mmax at 85 % **2.616** (RHcrit 80.04, still favorable). M at moderate h1 / h720 / h2000: **5.5039177** each. Band **high**. After 720 dry hours: **5.457**, still **high**. | [ASH-E-06, ASH-E-07, ASH-E-09] | none |
| V42 | HA stop cuts holds | Last T/RH sample 10:50; HA down 11:00–12:20; first new report 12:20 | Hour 11 without the cut: valid (**wrong**). With the cut: **invalid**, coverage **0** s. Hour 12: valid, **2400** s. Hour 10: valid. | M.8 | none |
| V43 | Backfill of a steady sensor | Steady sensor refreshes every 50 min with an unchanged value, 6 h; one recorder row | Live: **6** valid hours. §H backfill with `last_reported_ts` (normative): **6**. Row with `last_reported` NULL (no later report): **2**. Hold to 24 h: **6** — documentation only, **not product behaviour**. Ambiguous hours of the steady row (span longer than the stale limit): **4**.<br>**Silent-then-re-report (documentation):** reports at 0 and 50 min, silence, the same value again at 5 h 00 and 5 h 50; one recorder row. Live valid **4**; backfill valid **6**; ambiguous **4**; mismatched hours outside the ambiguous set **0**. | M.13 (§H) | none |
| V44 | Independent implementation (EG-3) | 12 weeks constant 25 °C / 95 %, all classes | VS **5.125**, S **2.685**, MR **0.439**, R **0.195** | [ASH-E-01 to ASH-E-11] | self: matches `ashrae160e_check.py` and the ASH-E source note |
| V45 | RHcrit dip and plateau-step influence | VS: literal RHcrit vs dip filled to 80, Td 0.01–35 °C; plateau joins | At the V13 vapor pressure: **16.964** vs flat-80 **16.946** (0.0173 K). Max dip effect **0.017** K near Td **13.62** °C. Plateau step effect: VS **0.0081** K, MR/R **0.0024** K. | M.4 | none |

**Docs/examples only (not shipped as tests; cited by ID only):** EX01 (site psychrometrics vs R7-40 / R7-41), EX02 (site growth time scale vs R2 house §4) and EX03 (site critical surface temperature vs R7-42). All are self-consistency checks against research arithmetic (INFERRED). Their inputs and results appear only in `docs/examples/example_vectors.json` (`"scope": "docs_examples_only"`), the only place a real site may appear; this section and the committed `SPEC_v0.2.md` never print them (HA §7.20, Test T5 G-1 note, CLAUDE §2.7).

---

### M.15 Published values: what exists and what was reproduced

**No published VTT index trajectory exists in the research files or in Addendum e.** No source gives an input series together with its resulting M values. So **no external check of the index trajectory exists** (EG-5: NIR, record "none found", not blocking).
- Glass et al.'s paint-wall peak of M = 3.4 [R2a-29] needs the measured sheathing series, which is not in the research, so it cannot be reproduced.
- The Ojanen 2010 lab conditions were excluded from the research as non-verbatim [R2 not-found].
- Addendum e gives equations and tables, not a worked example [ASH-E-01 to ASH-E-13].

**Reproduced external published values**
- Wood Handbook Table 4-2: V17 [R5-03, R5-04].
- The two published ASHRAE RHcrit forms (°C and °F) agree to 0.027 %RH: V20 [ASH-E-03, ASH-E-04].
- Partly: the DIN f_Rsi ≥ 0.70 condition is consistent with V03 [R2b-36].

**Self-consistency only (INFERRED; not reproduction of published examples)**
- V03 vs R2b-37; V04 vs R2a-04; V05 vs R2a-09; V14 vs the HA docs example cf 2.0 = f 0.50 [R3-09, R8a-11].
- V44 vs the independent `ashrae160e_check.py`.
- EX01–EX03 vs the research team's site arithmetic (R7-40, R7-41, R2 house §4, R7-42); docs/examples only.

**Model vs observation (INFERRED; both directions must appear in the README)**
- In the one cycling lab test in the research, VS reached M 1 about 6.6× sooner and M 3 about 3.9× sooner than first microscopic and first visible mold were observed on inoculated pine sapwood (V10; [R9a-07]). A 2026 review says VTT "often overestimate[s] mould growth in fluctuating climates" [R9a-10] (quoted verbatim).
- **Field cases also show the index can under-predict** when its inputs are air readings or depend on the sensor used:
  - in Glass et al.'s Chicago Roof 4, the RH-sensor-based index stayed below 0.4 although mold was visible [R2a-31];
  - air RH readings have underestimated risk [R2a-45].
- The model's own lower threshold also cannot represent growth reported at 75–80 % on soiled surfaces and some wood (M.6).
- **Required action:**
  - The README and the advice "why" text must state both directions: the index can run ahead of real growth when humidity cycles, and it can miss growth when the surface is wetter or dirtier than the inputs show.
  - Validation must not tune either direction away without new evidence.

---

### M.16 What the core must not do (checked in code review)
- Average RH.
- Compare band names as strings.
- Advance τ, or apply decline, during a gap or a held hour.
- Carry a held value across an HA stop.
- Evaluate ln T for T ≤ 0, or e_w() outside −45 to +60 °C.
- Apply the Magnus range to outdoor temperature or T_g, or treat an out-of-Magnus hour as a gap.
- Evaluate exp(±66.02) on its own.
- Output 0 for a missing value (None only), or report the dew point as the critical surface temperature.
- Read a calendar date or the clock.
- Take a pressure or altitude input.
- Hold any site-, climate-, region- or code-specific constant, or ship site readings as test inputs.
- Hold a numeric literal outside `core/const.py` (G-6), or carry an `NIR` label into a release.
- Clip M to Mmax, or decline M in a favorable hour.
- Add hysteresis.
- Inject sensor tolerance into M or into confidence.
- Feed the C series into the wood-EMC diagnostic.
- Pass a stored M_E or M_C from an earlier hour, or a partial or collapsed C, to the verdict.
- Count NEAR_BOUNDARY toward `result_limited` or confidence.
- Raise MATERIAL_CLASS_SUBSTITUTED (reserved, not shipped in v1).
- Overwrite an unreadable or newer-version Store.
- Commit the ASHRAE PDF or page images of it.

---

### M.17 Revision log (this section)

**v0.2 reconciliation (2026-10-04; ledger IDs)**
- C-01: D-02 gate CLOSED per OWNER_DECISIONS; EG-1 to EG-3 listed in M.5, EG-4 deleted; MATERIAL_CLASS_SUBSTITUTED reserved; "the owner to confirm D-02 closed" removed (decided).
- C-02 / C-24: solver reasons are entity `reason` attributes (`no_growth_temperature`, `out_of_range`, `input_invalid`) with §A2 texts; FROST is the Condensation attribute `kind` = `frost`; BACKFILL_APPROXIMATE is not created.
- C-03 / §E: range handling copied verbatim (pending SO-2).
- C-04: §B kind table with ground contact not_sure; `exterior_surface` wording; V40 not_sure rows (SO-3).
- C-05 / C-17: verdict glue contract and `mold_index` series rule in M.7; §L table in M.12; V40 glue rows; `glue_verdict_inputs()` in the reference.
- C-07 / C-14: NEAR_BOUNDARY uses the §A text; `model_uncertainty` replaces `model_error`; `band_source` enum and `mold_risk` reason keys (SO-1, SO-4).
- C-08: no RestoreSensor; Store-seeded and unavailable-until-first-hour lists (SO-7).
- C-12: §K layout; constants are labelled `Param`s in `core/const.py`; M.1 table adds freshness.py, surface.py, flags.py, advice.py.
- C-13: V14's site-derived row replaced by f 0.80 (same point as V48 cf 1.25); cross-check is the HA docs example cf 2.0 → f 0.50 [R3-09, R8a-11]. No test-site value remains in this section (EX01–EX03 are cited by ID only; repair round 2).
- C-15: open items cite the §0.3 register; sign-off items cite SO-1 to SO-8.
- C-16: backfill rewritten to §H; V43 relabelled (24 h hold = documentation only); `backfill_segments()` in the reference.
- C-20: unreadable or newer Store → refuse, `store_unreadable` Repairs issue, never overwrite.
- C-26: recompute restarts from M = 0 with the exact result text; reset is all-series only.
- C-27 / C-33 / §P: calibrated f needs ≥ 48 qualifying hours, night only by default; one reference function; V19 regenerated (O-45).
- C-36: dead rule-3 branch deleted from the verdict; D-04 rule 3 reworded (SO-4); V40 proves 0 reachable pairs.
- C-37 / §N: HISTORY_SHORT counts elapsed hours.
- C-39 / §H: one Store per site entry; union of fields; per-site T_g fields.
- C-40: `hours_by_method` keys fixed; `approximate_hours` separate.
- C-42: doc paths (`docs/EVIDENCE_LOG.md`, `docs/examples/`).
- C-44: P2 over-ice prefactor and range NIR → O-30, release-blocking.
- §E (reference fix): the O(1) accumulator now treats plausible out-of-Magnus air as a valid hour with ē None, matching the batch aggregator; V16 parity row added.
- Spelling: US spelling in prose ("mold", "vapor", "favorable"); code identifiers such as `vapour_pressure` are unchanged. The v0.1 log below is kept as written, with only this spelling change.

**v0.2 verifier fixes (2026-10-04; reference revision 0.6)**
- M.7 E ladder: room_air with OUTDOOR_NOT_COLDER only when a valid T̄o ≥ T̄i; an exterior-surface room or bathroom without valid outdoor data has E = None (§B, §L). C status enum adds `paused` (matches the reference `C_STATUS`).
- Open items cited by number: O-31 (Ojanen), O-33 (HA stop time), O-07 (probe-less crawl), O-46 (V14).
- Community scope: `--json` emits only the 41 normative vectors; EX01–EX03 go to `docs/examples/example_vectors.json` with `"scope": "docs_examples_only"`.
- M.13 restart guarantee and V43: hours inside a recorder row whose `last_reported_ts` − `last_updated` exceeds the stale limit are ambiguous; `backfill_ambiguous_spans()` and a silent-then-re-report documentation row added (O-32).
- Labels: DP restored on the 2,000-row calibration_samples cap; solver tolerances, the 1e-12 guard, the ring size, the 60 s heartbeat and the 22-hour T_g day labelled.
- M.10: `band(None)` returns None in the pseudo-code; NEAR_BOUNDARY text no longer restated (points to §A); V40 adds an exhaustive check over `verdict()` (0 violations in 2,940 cases).
- Reference only (no vector changes): `SeriesState` gains `paused_hours`, `hours_by_method`, `approximate_hours`; `cold_bound_space()` maps the canonical D-14 type, ground contact and `exterior_surface` to the internal `cold_bound()` keys.

**v0.2 repair round 1 (2026-10-05; cross-section; reference unchanged at revision 0.6, vectors re-run and identical)**
- Backfill ambiguous hours: M.13's three categories are the one definition (Test T4, H-15, VM-7, C10; HA §7.15). README residual limitation added for a silent sensor that re-reports the same value. O-32 stays the platform check.
- `param_hash`: one member list in M.13 (HA §7.8 and Test H-4 point here). Band scheme dropped. Added: the user-entered f or cf only (not automatic calibration), the T_g entry, `exterior_surface`, `ground_contact`, `joist_offset`, `room_above`, RH offset, linked series inputs, and the stale and frozen limits including `probe_frozen_movement`. Recompute re-applies members 1 to 4 by rebuilding T_cold with `cold_bound()` from the ring; members 5 to 7 act only on new hours.
- Room terms (interior, exterior-surface, ground-contact) defined in M.7, identical to Surface §5.7 and Test T3.5; the E ladder and M.10 use them.
- Tolerance: feeds only the tolerance attributes, never confidence (canonical §C). Not implementing D-12 / D-03 "tolerance feeds confidence" is SO-8 (b), approved by the owner. M.16 updated.
- DP register added to M.1 (spec §0.4 is that table). Every DP has a value, unit, allowed range, decision ID and `why`. Non-settable DPs are fixed. `joist_offset` and `probe_frozen_movement` ranges are O-57 (register §0.3), which blocks G-6 for them.

**v0.2 repair round 2 (2026-10-05; cross-section; reference unchanged at revision 0.6, vectors re-run and identical)**
- O-57 named as a known G-6 blocker next to O-30 (DP register and §K summary in M.1). Because G-6 runs on every push and PR, O-57 is a Gate 1 precondition ("CI green"). No range is proposed; the owner sets both.
- M.14: EX01–EX03 are cited by ID and purpose only. The site readings and results were removed from this section; they appear only in `docs/examples/example_vectors.json` (HA §7.20, Test T5, CLAUDE §2.7). C-13 log line updated to match.

**v0.2 repair round 3 (2026-10-05; cross-section; reference unchanged at revision 0.6, no behaviour change, vectors not affected)**
- O-57 and O-58 cited as entries of the spec §0.3 register (O-57: owner: the owner, DP allowed ranges for `JOIST_OFFSET_K` and `PROBE_FROZEN_MOVEMENT_K`, blocks G-6 and Gate 1; O-58: one `param_hash` member list, RESOLVED-v0.2). "Proposed" removed from M.1, M.13 and this log.
- M.7 tolerance rule: SO-8 is split as in the register (O-01): (a) the CR-1 scoped confidence drop; (b) **Approved by the owner (SO-8):** D-12 / D-03 "tolerance feeds confidence" is not implemented. Same wording as Surface §5.14, HA §7.26 and Test T12.

**v0.1 (2026-10-04)**
- D-02 gate closed for the ASHRAE form using the primary source [ASH-E-01 to ASH-E-13]. W term implemented; S/MR/R no longer provisional; V09 re-derived; V44 added.
- Verdict: ordinal band rank; space-kind mapping (bathrooms take the room path); `e_method` defined; V40 added.
- Range handling aligned with Surface §5.1: Ts ≤ 0 always decline, Ts > 50 held, no Magnus check on To, out-of-Magnus air held.
- M above Mmax: corrected (held for as long as hours stay favorable); V41 added.
- Critical temperature: no-root → None (NO_GROWTH_TEMPERATURE); e ≤ 0 and Td out of range handled; RHcrit dip and plateau effects quantified (V45). Warmest root at the plateau join, per the test-plan revision of the reference (V47).
- HA stop cuts holds (V42). Restart guarantee narrowed; mid-hour round-trip (V18b); backfill hazard and platform check (V43).
- Ring stores T_cold, T_g used, `c_fav` and the probe value; recompute declared approximate.
- T_g learning follows Surface §5.4 (harmonic fit, ≤ 405-day window).
- Wood EMC: never from C; above 95 % unavailable.
- NEAR_BOUNDARY is a qualifier only, with attributed ±0.5 wording.
- Labels corrected (P5, hours above RHcrit, τ convention, non-interior high edge, M = 1 convention); P2 prefactor and range NIR.
- Shipped vectors use generic inputs; site cross-checks moved to EX01–EX03 (docs/examples).
- Cross-check column renamed; M.15 lists only V17 and V20 (and V03 partly) as external reproductions; model-vs-observation stated in both directions.
- Fixed numbers: f(50, 100) = 87.5 h; V19 now detects a missing filter; V20 grid stated.


---

# Part C — Surface temperature, validity and confidence

## 5. Surface temperature, validity and confidence (SURFACE)

This section covers four things:
- how the integration gets a surface temperature (Ts) for each space and hour;
- when that number may be used;
- how sure the product is about it;
- the exact text the user sees when it is not sure.

The model math (VTT growth and decline, bands, verdict) is in the MODEL and VERDICT sections (Math §M). This section only feeds them.

**Revision 3 (v0.2 reconciliation, 2026-10-04).** Revised to the binding reconciliation ledger. Precedence: OWNER_DECISIONS, then the ASHRAE source note (ASH-E-01 to ASH-E-13), then the decision record D-01 to D-21, then the ledger, then section text. Blocks marked **(canonical §X)** are copied verbatim from the ledger's Part 2 and are identical in every section that uses them. Changes to binding decisions are listed for the owner's sign-off as SO-1 to SO-8 (§5.14); the former CR-1 to CR-5 tags are legacy IDs and are mapped there. Open items use the spec-wide register in spec §0.3 (O-01 onward). The reference implementation is `vtt_reference.py` (model version 0.2). Its vectors V21-V29 back the numbers in this section. Repair round 3 (cross-section): O-57 is a register item (no longer "proposed") and O-58 is cited as resolved (§5.14); SO-6 lists the same changed decisions as HA §7.26 and Test T12, and SO-8 (b) is marked SIGN-OFF NEEDED; §5.11 is labelled "canonical §A as amended (repair round 2), pending arbiter" and lists the five amended rows; `result_limited` hosts `sensor_range_reason` and `equipment_source` (§5.11 section notes).

**Validation status (OWNER_DECISIONS).** v1 has no field run and no probes at the test site. Every surface estimate in this section (calibrated, design, bracket) is **unvalidated** and is labelled so in the README (O-55).

**Labels used here**
- **PROVEN:** taken directly from the cited claim.
- **INFERRED:** reasoned from the cited claims; the reasoning is given.
- **UNMEASURED:** nobody has measured it.
- **NIR:** "NOT IN RESEARCH. Must be verified from the primary source before build."
- **DP:** design parameter. This is an engineering choice, not evidence. It is shown to the user with its reasoning, can be changed by the user where stated, and may be tuned by later validation (v1 has no field run).
- **HA PLATFORM:** a Home Assistant behaviour to confirm in Phase 3.

**Where numbers live.** Every number in this section is a `Param` in `core/const.py` with its label (PROVEN, INFERRED, UNMEASURED, NIR or DP) and claim IDs; DPs also carry an allowed range, a decision ID and `why` (canonical §K, §5.13). Every DP, with its value, unit, allowed range, decision ID and `why`, is listed once in the **DP register (spec §0.4)**; `core/const.py` implements that register, and this section keeps no range list of its own. The DPs this section introduces or uses are: the plausibility ranges (§5.1), the To_24 18-hour minimum, the regime 2 K band, f_C 0.50, N = 201 C candidates, `joist_offset`, the 405 / 365-day and 22-of-24-hour T_g rules, the NEAR_GRADE_COLDER 30-day window and 3-day persistence, the 50 °C hold, the calibration rules (10 K, 48 hours / 7 UTC days, 3 readings, 30-day buffer, night-only default), the probe stale and frozen limits, `probe_frozen_movement`, the site temperature tolerance, the 720 h / 90 % history rules, the 72 h break, the 0.5 near-boundary band and `CONFIDENCE_DROP_SET`. A DP whose allowed range is not yet chosen is listed in the register under **O-57** (spec §0.3; owner: the owner; DP allowed ranges for `JOIST_OFFSET_K` / `joist_offset` and `PROBE_FROZEN_MOVEMENT_K` / `probe_frozen_movement` not chosen), which blocks G-6 for that `Param` and therefore Gate 1 ("CI green", Test T9); Phase 3 never invents a range (CLAUDE.md §2.1: stop and open an issue). There is no `params.py` and no `dp.py`.

**Evidence-scope wording.** This section and the README use three distinct phrases:
- **"found"**: the research holds a claim for it.
- **"not found (searched)"**: Phase 1 looked and found no primary source. The claim ID is that file's not-found list.
- **"not searched in Phase 1"**: nobody looked.

Several Phase 1 searches (below-grade wall temperatures, rim joists, attic night-sky cooling, VTT field validation) were aimed at one US climate (mixed-humid) [R2, R3 and R4 not-found lists]. A "not found" there says nothing about other climates. Those climates are "not searched".

**Community-scope rule for this section**
- Nothing here depends on a climate zone, country, hemisphere, altitude, code or unit system.
- There are no calendar months anywhere. Regime, ground reference and calibration come from the user's own data.
- Test-site values (its calibration factor, its climate zone, its local annual mean, its room names and its sensor readings) appear only in `docs/examples/` (labelled as an example) and in the validation report. They are never defaults, advice, shipped text or normative test vectors.

---

### 5.1 Hourly quantities, ranges and units

Every quantity is an hourly value built per D-09:
- UTC clock hours;
- time-weighted means of air temperature and **vapour pressure**, never of RH;
- outdoor temperature and probe values also time-weighted.

| Symbol | Meaning | How it is computed | Label / source |
|---|---|---|---|
| Ti | Air temperature of the space (°C) | Hourly time-weighted mean. Converted from any unit with HA's TemperatureConverter [R8a-05]. Plausibility range −90 to +90 °C (DP; rejects faults only; §E below) | PROVEN unit handling; range DP |
| e | Air vapour pressure (hPa) | e = RH/100 · e_w(T) for each sample, then time-weighted. Computed only for samples with T inside the Magnus range; otherwise e = None for the hour (see "Range handling" below) | INFERRED (e is averaged, not RH, because RH is nonlinear in T) |
| e_w(t) | Saturation vapour pressure over water | 6.112·exp(17.62t/(243.12+t)) hPa, valid −45 to +60 °C, uncertainty ≤ 0.6 % (k=2) [R3-30, R7-18]. Same constants as HA core [R8a-01] | PROVEN (secondary citation of WMO-No. 8) |
| e_i(t) | Saturation vapour pressure over ice (P2) | 6.112·exp(22.46t/(272.62+t)) hPa [R3-30]. Used only for the frost point | 22.46 / 272.62 PROVEN (secondary). The over-ice prefactor and the valid range are **NIR**. Open item O-30, **release-blocking**: Phase 3 must verify P2 from WMO-No. 8 Annex 4.B; any `NIR` label in `core/const.py` fails the release (§K) |
| Td | Air dew point | Magnus inversion: g = ln(e/6.112); Td = 243.12·g/(17.62 − g) [R7-40] | INFERRED arithmetic from R7-18 |
| T_frost | Air frost point | Same inversion with 22.46 / 272.62. Used when Ts ≤ 0 °C | INFERRED arithmetic from R3-30; inherits O-30 |
| To | Outdoor air temperature this hour | Time-weighted mean of the site's outdoor source: a sensor, or a weather entity's temperature attribute converted from its own unit. Plausibility range −90 to +60 °C (DP). **No Magnus check** on To itself (see the note under "Range handling") | HA PLATFORM: weather attribute and its unit |
| To_24 | Trailing 24-h mean of To | Mean of the last 24 valid hourly To. Needs ≥ 18 valid hours (DP); otherwise None | DP (thermal-inertia graft, D-05) [R8a-17] |
| To_cold | Outdoor cold side for the cautious series C | min(To, To_24); To alone if To_24 is None | DP [R8a-17] |
| T_g | Ground reference | §5.4 | INFERRED [R3-33] |
| Ts_E, Ts_L, Ts_C | Surface temperature used by series E, L and C this hour | §5.3 | see §5.3 |
| RHs | Surface RH | RHs = 100·e / e_w(Ts) [R3-32, R7-41]. Above 100: clamp to 100; condensation is decided by §5.3.2 | INFERRED. Assumes the vapour pressure at the surface equals the room air's. This fails near local moisture sources and in corners [R9a-27] |

**Range handling (canonical §E; pending SO-2, legacy CR-5, which revises D-08's "any input")**

**Plausibility ranges (DPs; reject sensor faults only; outside → INPUT_INVALID, hour paused for the series that needs that input)**

| Role | Range |
|---|---|
| Air T | −90 to +90 °C |
| Outdoor T | −90 to +60 °C |
| Probe and duct probe | −90 to +100 °C |
| T_g entry | −90 to +60 °C (outdoor range) |
| `record_surface_reading` | probe range |
| Air sensor rating entries | air range |
| All RH | 0–100 % |

**Magnus range [R3-30], −45 to +60 °C:** applied only to values passed to e_w(). Those are air T when computing e, Ts when computing RHs, and Td / frost point for display. It is never applied to To or T_g.

| Case | Outcome |
|---|---|
| Ts ≤ 0 °C (any value, including < −45 °C) | Valid decline hour; no e_w or ln call; BELOW_FREEZING [ASH-E-09] |
| Ts > 50 °C (including > +60 °C) | Valid held hour (no growth, no decline, τ frozen, counted as covered); `out_of_range_hot` (DP) |
| Air T valid but outside the Magnus range | e = None. L: Ti ≤ 0 → decline; else held. E (probe in (0, 50]) and C: held, unless the whole C band is ≤ 0 → decline. Td, RHs and critical temperature: unavailable or unknown with reason `out_of_range`. Flag `out_of_range_air`. |
| To at any plausible value | Used as is (V25) |

- OUT_OF_RANGE is kind I and never sets `data_problem`.
- Vectors: V12, V25.

*Section notes on range handling (not part of the canonical block)*
- **Why these outcomes.** VTT allows no growth at or below 0 °C [R2a-19; ASH-E-03, ASH-E-09]: PROVEN rule, handling INFERRED. The 50 °C hold is a DP: fungi grow at 0-50 °C [R1-17, R2b-06]; no VTT upper limit was found [R2 not-found]. Air outside the Magnus range: e cannot be computed with the validated formula [R3-30] (INFERRED).
- **Worked example (V25).** To −50 °C, Ti 20 °C, f 0.70 gives Ts −1.0 °C, which is a valid decline hour, not a gap.
- **Outdoor dew point.** The f model uses To affinely, so To as an input to E, C, the regime gate and T_g learning is never range-checked against Magnus (canonical §E). The outdoor dew point (VENT_ADDING_MOISTURE, "Outdoor air drier"; needs outdoor RH) is a separate display quantity: outdoor e = RH_o/100 · e_w(To), and e_w() has a validated value only from −45 to +60 °C [R3-30]. Outside that range the outdoor dew point has no validated value, so it and the two diagnostics that use it are unknown for the hour; To itself stays valid and is used as is. *Arbiter to confirm:* canonical §E's first sentence ("applied only to values passed to e_w()") and its last ("never applied to To") read differently for this one case; a clarifying clause in §E ("except To passed to e_w() for the outdoor dew point") would remove the ambiguity. This note does not change §E.
- How often these temperatures occur in any climate: NIR. Roof-sheathing peak temperatures: NIR.

**Condensation and frost** (physics; which Ts each entity uses and when Condensation is available is fixed in §5.3.2)
- Ts > 0 °C: dew test, on when Ts ≤ Td (over water).
- Ts ≤ 0 °C: frost test, on when Ts ≤ T_frost (over ice, P2) [R3-30, secondary citation; O-30].
- Below 0 °C the frost point is warmer than the dew point. Example: air 5 °C / 60 % gives Td −2.13 °C and T_frost −1.88 °C, so a −2.0 °C surface frosts while a dew-only test would say no (V27).
- The attribute `kind` ∈ {`dew`, `frost`} on `condensation` and `condensation_possible` says which test applied (§5.11.1). FROST is an attribute value, not a validity flag.

**Altitude and pressure**
- RHs and Td use only vapour-pressure ratios and the Magnus formula. Neither uses pressure, and the enhancement factor cancels in RH ratios [R7-18]. So there is no altitude or pressure input (INFERRED).
- The product never outputs humidity ratio or enthalpy, which do need pressure [R8a-31].
- Altitude matters in another way: a weather entity's temperature can come from a different elevation (§5.2, "Outdoor source").

**Units: absolute temperatures and temperature differences**
- f is dimensionless and the f model is affine, so it gives the same Ts in °F or °C [R3-09].
- The code converts every absolute temperature to °C first [R8a-05] and computes in float64.
- Absolute outputs are native °C with device_class temperature, so HA shows the user's unit.
- **Every temperature difference** (setting or output) is stored internally in kelvin. It is entered and displayed in the HA unit system as a difference: ×1.8 with no offset for °F. It never carries a temperature device_class. This covers:

| Setting or output | Key | Stored default | Shown to a °F user |
|---|---|---|---|
| Sensor and probe temperature tolerance | (site tolerance) | ±0.6 K | ±1.08 °F |
| Calibration threshold Ti − To | — | 10 K | 18 °F |
| Regime "similar" band (§5.2) | — | 2 K | 3.6 °F |
| Crawl joist offset (§5.3.1) | `joist_offset` | 5 K | 9 °F |
| Probe-frozen movement threshold (§5.6) | `probe_frozen_movement` | 1 K | 1.8 °F |
| Dew-point margin output | — | — | ×1.8 |

- Air sensor rating entries (`air_sensor_rating_min` / `air_sensor_rating_max`, §5.6) are **absolute** temperatures in the user's unit, not differences.
- HA PLATFORM (O-40): number selectors label the unit from `hass.config.units`, and a unit-system change after setup still shows stored kelvin values correctly.

---

### 5.2 Thermal regime: worked out from data, never from the calendar

**Per-space, per-hour gate (drives E)**
- **Outdoor colder:** To < Ti in that hour. The outdoor-air f model may run.
- **Outdoor not colder:** To ≥ Ti. The f model is not used. E = L for that hour and OUTDOOR_NOT_COLDER is raised.
- **Why:** with 0 ≤ f ≤ 1 and To ≥ Ti, the f model puts the surface at or above room air. It then reports surface RH at or below room RH, so it cannot show a cold surface. INFERRED (algebra from R8a-15 and R3-02; R8a-15 is itself INFERRED).
- **No jump at the gate:** as To approaches Ti, To + f·(Ti − To) approaches Ti = Ts_L. So switching E to L at the gate is continuous (INFERRED from the formula).
- The gate is per space, because each space has its own Ti.

**Per-space, per-hour gate for C (cautious series)**
- C uses To_cold instead of To. So C keeps an outdoor-cooled cold bound on a warm afternoon after a cold night (To ≥ Ti but To_24 < Ti).
- This is more cautious than the E gate (INFERRED: min(To, To_24) ≤ To).
- The 24-h window is a DP. Its basis is the transient swings seen in field calibration of the factor [R8a-17].

**Site entity "Thermal regime" (canonical §G; display only; gates nothing)**
- **T_ref(h):** median of the hourly mean Ti of the qualifying spaces with a valid air hour at h.
  - Qualifying = room or bathroom with ground contact = none.
  - If the site has no such space configured, all spaces qualify.
- **Tref_24:** mean of T_ref over the last 24 hours. It needs ≥ 18 hours with a value (reuses the To_24 DP), else None.
- **To_24:** as in Surface §5.1 (≥ 18 valid hours, else None).
- **d = To_24 − Tref_24:**
  - |d| < 2 K → `similar`;
  - d ≤ −2 K → `outdoor_colder`;
  - d ≥ +2 K → `outdoor_warmer`;
  - either one None → `unknown`.
- The 2 K is a DP stored in K and shown ×1.8 for °F.
- The engine gate stays per space and per hour (To < Ti).

**Outdoor source** (site entity "Outdoor data status", `outdoor_status`)
- Attributes:
  - `source_kind` ∈ {`sensor`, `weather`};
  - `unit`: the source's unit;
  - `last_report_seen`: the timestamp of the last report (a timestamp, not an age).
- How well a weather-service temperature represents a given site (elevation, valley, coast, urban heat, distance to the station or grid cell) is **NIR** (O-53).
- E, C, the regime gate, VENT_ADDING_MOISTURE and a learned T_g all inherit any bias in To.
- When `source_kind` is `weather` and this hour's E (calibrated or design) or C uses outdoor T, the kind-I flag **OUTDOOR_WEATHER_SERVICE** is raised (§5.11). Its text carries the weather-service caution; no sentence is appended to any other text (static translations cannot append).
- No confidence cap is applied (DP; open item O-21).
- Help text and README: "A shaded outdoor sensor on site is better than a weather service if you have one."

**Climates where outdoors is warmer than indoors for long periods.** Nothing above refers to dates. In cooled homes, E = L most of the time. That is honest, because the outdoor-air model has no cold wall to estimate there [R8a-15]. The warm-season risks are covered in §5.8, but they are **only flagged; there is no model for them**:
- surfaces cooled by air conditioning;
- ground-coupled walls;
- crawl inflow;
- subfloors over crawls;
- moisture behind interior vapour-tight finishes.

---

### 5.3 The method ladder and the three series

**Ladder for the best-estimate series E** (D-05, binding):

1. **measured:** a fresh surface probe.
2. **calibrated:** a calibrated temperature factor f (§5.5), only while To < Ti, and only in exterior-surface rooms (`exterior_surface` ≠ no and ground contact = none; §5.7 room terms).
3. **design:** a design preset f (§5.5), only while To < Ti, and only for above-grade exterior surfaces (exterior-surface rooms, as for rung 2).
4. **room_air:** Ts = Ti.

**How the task's ladder maps onto this.** The task's ladder is probe > ground/structure-coupled estimate > f estimate > air. In v1 the ground- or structure-coupled estimate is **only a bound (series C), never a best estimate (series E)**.
- **Why:** no ground-coupled surface model in the research can be fed by home users:
  - Kusuda damping needs soil diffusivity and depth [R3-34, R3-39].
  - Kusuda describes undisturbed ground away from buildings [R3-33].
  - Measured below-grade wall surface temperatures were found only for cold climates [R4a-41, R4a-44]. For one other climate they were "not found (searched)" [R3 not-found; R4 not-found]. Every other climate was "not searched in Phase 1".
- So ground-coupled, crawl, attic and garage spaces have E only from a probe. Without one, the verdict comes from the L/C bracket (D-04 rule 3). INFERRED; binding per D-05.

**The three series** (D-03, binding)

| Series | Ts used each hour | Available when | Label |
|---|---|---|---|
| L (room-air bound) | Ts_L = Ti | Air T and RH valid | See "What L is a floor for" below |
| E (best estimate) | Highest available rung of the ladder | Depends on the space (§5.7) | Method recorded per hour in the `hours_by_method` attribute, keys {measured, calibrated, design, room_air}. Long-term-statistics warm-up hours are counted separately in `approximate_hours` |
| C (cautious envelope) | The candidate Ts in [T_cold, T_warm = Ti] that gives the largest one-hour growth. Candidates: a uniform grid of ≥ 201 points (DP) plus Td clipped into the band (D-03). Candidates ≤ 0 °C cannot grow [R2a-19]; candidates above 50 °C are held | T_cold is available (§5.3.1) | A "cautious envelope", not a proven upper bound. Decline is not monotone in the timer [R2a-11] |

**What L is a floor for (INFERRED; corrected)**
- At equal vapour pressure, a colder surface has a higher RH [R3-32, R7-41].
- VTT growth rises as the surface cools **only while the surface is between max(Td, about 1 °C) and the air temperature**.
  - A scan of 3,000 random air states on that interval found no case where a colder surface grew more slowly (V21).
  - This depends on the RHcrit signs, now PROVEN [ASH-E-03, ASH-E-05] (previously INFERRED [R2a-04]).
- Outside that interval L is **not** a floor:
  - **Below the dew point** RHs is fixed at 100 % and growth slows as T falls (the T^0.68 dependence through −0.68·ln T [R2a-06, ASH-E-06]). For example, air at 22 °C / 95 % against a 2 °C surface at 100 % gives a growth-rate ratio of 0.40, so the cold surface grows 2.5× slower than L (V21).
  - **At or below 0 °C** VTT allows no growth [R2a-19, ASH-E-09]. For example, air at 20 °C / 90 % grows while a −2 °C surface declines.
- **Why L still supports the "at least" verdict:** every space has surfaces close to air temperature (partitions, furniture, contents). So L describes surfaces that really exist. The "at least" reading rests on that, not on L bounding the coldest surface. INFERRED.
- **This corrects D-03's "Why L is a floor" rationale** (decision-record annotation; editorial, SO-6 bundle, §5.14). Shipped text follows this subsection and never says colder surfaces are always worse:
  - the `bracket_at_least` reason text (HA §7.17) says room air alone already shows the level and surfaces near room air exist in every space;
  - README item 3 covers "what L is and is not a floor for" (HA §7.19).
- C is unaffected, because its candidate band always includes Ti, so C's one-hour growth is never below L's.
- L is not representative next to heat sources (EQUIPMENT_HEAT).

#### 5.3.1 Cold-bound construction for C, per space

**f_C = 0.50 (DP).** This is the lowest steady-state temperature factor reported for a dwelling wall surface in the research. It comes from one 1930s clinker-concrete building, modelled at Rsi 1.0 m²K/W [R3-16]; that building's measurements matched models at Rsi 0.5-1.0 best [R3-17].
- Other values are not dwelling wall surfaces: transient field values (an anecdote) [R8a-17], critical design factors of 0.30 and 0.50 for other building uses [R3-18], and a tested window-frame cold point equivalent to about f 0.56 [R4b-40].
- INFERRED choice; not shown to be a lower limit for all buildings.
- Window frames and glazing are not covered.

**The outdoor-coupled part**, used only while To_cold < the inside temperature named:

`T_f(T_inside) = To_cold + f_C · (T_inside − To_cold)`

**Crawl candidates (pending SO-3, legacy CR-3)** (they can only lower T_cold, which is the cautious direction)
- **Joist candidate:** `T_joist = T_crawl − joist_offset` (default 5 K), used in hours when To_cold is None or To_cold ≥ T_crawl.
  - Basis: in one vented crawl, centre joists ran about 5 °C cooler than crawl air in summer and warmer in winter [R3-43]. PROVEN observation; using it as a bound everywhere is INFERRED.
  - `joist_offset` is a DP and is user-adjustable (a temperature difference; Space reconfigure → Space details).
- **Room-above candidate:** `Ti_above`, the air temperature of the linked room above (`room_above`, optional; a room or bathroom space of this site), used when it is below T_crawl.
  - Basis: subfloors under cooled houses reached 70-90 % surface RH [R4a-20], and raised-floor subfloors exceeded 20 % MC with low cooling-season indoor temperatures [R5-15]. The subfloor lies between crawl air and the room above (INFERRED).
  - The link is an optional field (SO-3, legacy CR-4).

| Space | T_cold (C cold bound) | Unavailable when | Under-warning directions that can only be flagged |
|---|---|---|---|
| Exterior-surface room: room or bathroom with `exterior_surface` = yes or not_sure and ground contact = none (§5.7 room terms) | T_f(Ti) while To_cold < Ti; otherwise Ti (C = L, collapsed) | No valid outdoor (C unavailable) | Surfaces colder than f 0.50 (bad thermal bridges) cannot be ruled out [R3-16]. **Windows and window frames are not covered:** no rating converts to an RH limit [R4b-37 to R4b-40], and one tested frame cold point was about f 0.56 [R4b-40]. Cooled-wall interfaces behind vapour-tight interior finishes (`hidden_interface_cooled_wall`) [R6b-19, R9a-03] |
| Interior room: room or bathroom with `exterior_surface` = no and ground contact = none | No C (E = L) | — | Corner air differs from mid-room air [R9a-27] (AIR_ONLY text) |
| `below_grade` type; room or bathroom with ground contact below_grade, slab or not_sure | min(Ti, T_g, T_f(Ti) while To_cold < Ti). The T_f term applies to the `below_grade` type and to below_grade or not_sure ground contact always (it assumes some above-grade wall, the cautious choice), and to slab rooms only if `exterior_surface` ≠ no | T_g missing: C unavailable (D-06). Outdoor missing: C is computed without T_f as a **partial bound** (see "Partial C" below) | Near-grade wall portions follow shallow soil, which can be colder than T_g in the cold part of the year [R3-39] (NEAR_GRADE_COLDER) |
| Crawl space (all types, including raised floors and skirted under-floor spaces mapped to "vented") | min(T_crawl, T_g, T_f(T_crawl) while To_cold < T_crawl, T_joist when To_cold is None or ≥ T_crawl, Ti_above if linked and < T_crawl) | Same as below-grade | No rim or sill temperature data exist [R3 not-found] (RIM_ESTIMATE). The joist offset comes from one vented crawl [R3-43] |
| Attic (all three types) | min(T_attic, To_cold) | No valid outdoor (C unavailable) | Night-sky radiation can cool sheathing below outdoor air and even below the outdoor dew point [R4b-30]. The size of that drop is NIR (NIGHT_SKY) |
| Garage | min(T_garage, T_g, T_f(T_garage) while To_cold < T_garage) (slab plus walls and door) | Same as below-grade | No garage field data [R4 not-found] (NO_SPACE_DATA) |

**Rules for every row**
- T_cold is clipped to ≤ Ti, so the band is never inverted.
- **Collapse:** if T_cold ≥ Ti, C = L for that hour and the hour is marked `collapsed_to_L` (attribute `collapsed` on `index_cautious`).
  - A collapsed C is passed to the verdict as None (§5.3.3). So in a ground-coupled space a collapsed C can never produce "low"; the verdict is "at least <band of L>" when L ≥ watch, otherwise "uncertain" (D-04 rules 3 and 5).
  - This resolves the case T_g ≥ Ti (warm climates with cooled rooms). The behaviour is fixed by canonical §B (O-07; D-04 wording pending SO-4).
- **Partial C:** a C computed without its outdoor term (outdoor missing, T_g present) is marked `partial`. A partial C advances series C, is shown on `index_cautious`, and drives `risk_possible` and `condensation_possible`, each with attribute `partial: true` (§5.3.2). The verdict treats a partial C as None (§5.3.3) (INFERRED: a partial bound could claim "bounded low" in cold weather).
- A C series pauses (no growth, no decline, timer frozen) in hours when it is unavailable. The other series continue if their own inputs are valid. INFERRED extension of D-11 to optional inputs.

**`cold_bound_source` (attribute of `index_cautious`; display only; DP mapping)**
- Each hour C is computed, the attribute names the candidate that set T_cold:

| Candidate that gives T_cold | `cold_bound_source` |
|---|---|
| T_f(·) (any space) or the attic To_cold term, with To_cold = To (To ≤ To_24, or To_24 is None) | `outdoor` |
| T_f(·) or the attic To_cold term, with To_cold = To_24 (To_24 < To) | `outdoor_inertia` |
| T_g | `ground_reference` |
| T_joist = T_crawl − `joist_offset` | `joist_offset` |
| Ti_above (linked `room_above`) | `room_above` |
| The space's own air (Ti, T_crawl, T_attic or T_garage), including every collapsed hour | `room_air` |

- **Collapse first:** a collapsed hour (`collapsed_to_L`) always reports `room_air`.
- **Tie-break** (several candidates equal the minimum, not collapsed): the first in the order `outdoor` / `outdoor_inertia`, `ground_reference`, `joist_offset`, `room_above`, `room_air`. Inside To_cold, To = To_24 reports `outdoor`.
- A partial C has no outdoor term, so it never reports `outdoor` or `outdoor_inertia`.
- Unavailable (no value) in hours when C is paused.
- Tests: §5.13 "cold_bound_source", one case per value.

Vector V28 (crawl at 24 °C, To_cold 30 °C):
- T_g 15 °C gives T_cold 15 °C.
- T_g 22 °C gives T_cold 19 °C, from the joist candidate. Without the joist candidate it would be 22 °C.
- Cold side: T_crawl 12 °C, T_g 15 °C, To 0 °C gives T_cold 6 °C, from T_f.

#### 5.3.2 Which Ts the surface entities use; condensation availability (canonical §L; replaces HA §7.11.0)

| Situation this hour | Ts for `surface_temperature`, `surface_humidity`, `dew_point_margin` | `method` | `condensation` (primary) | `condensation_possible` |
|---|---|---|---|---|
| E available (probe; calibrated; design; room_air in an interior room or an exterior-surface room with To ≥ Ti) | E's Ts | measured / calibrated / design / room_air | On when Ts ≤ Td (Ts > 0 °C) or Ts ≤ frost point (Ts ≤ 0 °C); `kind` dew/frost | On C's T_cold where C is computed; otherwise unavailable |
| Probe-only space (ground-coupled, crawl, attic, garage) without a fresh probe, and C computed (full or partial) | C's T_cold | bounded; attribute `partial` | **Unavailable** (no best estimate exists) | On T_cold ≤ Td (or frost point); attribute `partial` |
| E and C both unavailable (exterior-surface room without valid outdoor; probe-only space with T_g missing, or attic without outdoor, and no probe) | none | — | Unavailable | Unavailable |

- `risk_possible`: on when band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed). Attribute `partial`. Unavailable when C is paused.
- The verdict ignores partial and collapsed C (§B).
- V24 is the partial (outdoor-missing) case.

*Section note:* the primary Condensation binary being unavailable where no best estimate exists departs from D-13's "Condensation on best-available Ts ≤ Td"; it is sign-off item SO-5 (§5.14). Instantaneous surface entities are unavailable after startup until the first valid hour closes (no RestoreSensor; canonical §H, SO-7).

#### 5.3.3 Interface to the verdict (canonical §B; Math §M.7 / §M.10; HA §7.11.1)

**Inputs to `verdict()` each closed hour**
- **M_L:** L's M if air was valid this hour; else None → `unavailable`.
- **M_E:** E's M only if E had a valid method this hour (it stepped growth, decline or held under measured / calibrated / design / room_air). Otherwise **None**. A stored M from earlier hours is never passed.
- **probe_valid:** a fresh, unfrozen, plausible probe this hour.
- **M_C:** C's M only if C was computed this hour from a FULL cold bound and was not collapsed. Otherwise **None**. That covers unavailable, partial or `collapsed_to_L`, in every space kind.
- **e_method:** E's method this hour.

**Space kinds**

| D-14 type | Ground contact | path | attic | ground_coupled |
|---|---|---|---|---|
| room, bathroom | none | room | no | no |
| room, bathroom | below_grade, slab, **not_sure** | bracket | no | yes |
| below_grade | – | bracket | no | yes |
| crawl_space | – | bracket | no | yes |
| garage | – | bracket | no | yes |
| attic | – | bracket | yes | no |

**Verdict:** Math §M.10 code with the unreachable `elif bC == "low" and not kind.attic` branch removed (C-36). Rules 4 and 5 are unchanged.

**`mold_index` state**
- E's M when M_E is not None; attribute `series` = `estimate`.
- Otherwise L's M; attribute `series` = `room_air`.
- Unavailable when air is invalid.
- `index_room_air` = L.
- `index_cautious` = C (shown for full, partial and collapsed hours, with attributes `partial` and `collapsed`). It is unavailable in hours when C is paused.

**`band_source`:** `measured` / `calibrated` / `design` / `room_air` / `bracket`.

*Section notes (not part of the canonical block)*
- D-04 rule 3 is reworded to: "if band(L) = band(C), report that band, with qualifier `bounded` when that band is low; else if band(L) ≥ watch, report band(L) with `at_least`; else `uncertain`." Pending SO-4.
- O-07 (probe-less crawl question) is answered in behaviour: a probe-less crawl can show `low, bounded` only when C (with the joist and room-above candidates) is itself low and is full and not collapsed this hour.
- Ground contact `not_sure` maps to below_grade (ground-coupled, conservative). Ground contact is Required for rooms and bathrooms, with no preselected value (SO-3).

---

### 5.4 Ground reference T_g (D-06, binding)

| Item | Rule | Label |
|---|---|---|
| Definition | T_g = annual mean outdoor air temperature, with **no** +1 °C | INFERRED |
| Why the annual mean | The annual average earth temperature is practically invariant with depth and close to the annual mean air temperature [R3-33] | PROVEN (undisturbed ground) |
| Why no +1 | The soil rule adds about 1 °C; measured +0.9 / +1.4 °C [R3-36]. The colder value is the cautious side | INFERRED |
| Source 1 (takes precedence) | User entry in any unit, stored with its unit. The unit select uses `selector.temperature_unit` (celsius / fahrenheit / kelvin), the same key as `record_surface_reading`, defaulting to the HA unit system. After conversion the value must lie inside the outdoor plausibility range (§5.1, DP); otherwise error `ground_reference_out_of_range`. Help text: "Your area's long-term annual average air temperature. Your national weather service publishes climate normals for nearby stations." No agency is named in the UI | DP |
| Source 2 | Learned. Needs **≥ 365 valid daily outdoor means** (D-06). A day is valid with ≥ 22 of 24 valid hourly To (≥ 90 %). All of them must lie within the latest **405 days**, so ≥ 90 % of the window's days are valid. This satisfies both readings of D-06's "90 % day coverage" (open item O-49). T_g = the mean term a of a least-squares fit a + b·cos(ωd) + c·sin(ωd) to the daily means, with d = elapsed day number and ω = 2π/365.25 d. No dates are used, so it is hemisphere-neutral | DP; fit INFERRED from the sinusoidal annual model [R3-33] |
| Why a fit, not a plain mean | Missing days that cluster in one season bias a plain mean. With 36 missing days around the coldest part of a sinusoidal year, a plain mean of the latest 365 days runs warm by 0.54 / 1.07 / 1.61 / 2.14 K for annual amplitudes of 5 / 10 / 15 / 20 K. The fit removes this for a pure sinusoid (V26). With a 15 % second harmonic and 4 K daily noise, 50 synthetic years gave a residual of at most 0.9 K (INFERRED, synthetic; real station data not checked, O-49). A warm T_g is the non-cautious direction, and in continental climates this bias exceeds the ~1 K "no +1" margin [R3-36] | INFERRED |
| Learned T_g and the outdoor source | A learned T_g inherits any bias of the outdoor source (§5.2) | INFERRED |
| Building heat | Ignored. Under and beside a heated building the ground is warmer [R3-33]. This makes T_g a cold-side bound in the warm part of the year | INFERRED |
| Seasonal damping | None in v1. It would need soil diffusivity (0.015-0.035 ft²/h, about 0.0014-0.0033 m²/h) [R3-34] and depth. At 1.2 m (4 ft) the annual swing is 54-67 % of the surface swing, lagging 24-36 days [R3-39] | INFERRED |
| NEAR_GRADE_COLDER | Evaluated once per UTC day: is the trailing 30-day mean of hourly To below T_g? Raised after 3 consecutive true days and cleared after 3 consecutive false days. Display only: it changes no series and no confidence. Shallow soil follows the air with damping and lag [R3-39], so near-grade surfaces can be colder than T_g | INFERRED; 30-day window and 3-day persistence are DPs |
| Missing | No entry and not yet learned: GROUND_REF_MISSING. Ground-coupled C is unavailable, so the verdict can never be "low" | binding |

**Site entity `ground_reference`**
- Always available.
- State: the T_g in use, or unknown (None) while `source` = `none`.
- Attributes:
  - `source` ∈ {`entered`, `learned`, `none`};
  - `days_of_data` (valid daily means held);
  - `valid_days_in_window` (valid days in the latest 405-day window).
- There is no `coverage` attribute.

**How ground-coupled results depend on T_g (no probe; expected behaviour by data relationship)**

These rules describe how T_g relates to the space's own air, not climate labels. Which climates fall in which row is INFERRED and descriptive only.

| Relationship | What C does | Expected verdict without a probe | Typical where (descriptive, INFERRED) |
|---|---|---|---|
| T_g below the space's air dew point Td (including T_g < 0 °C) | The Td candidate lies inside [T_cold, Ti], so C sees 100 % surface RH at Td and grows near its maximum rate. Example (V24, an **outdoor-missing, partial** case): space 21 °C / 50 % (Td 10.18 °C), T_g −3 or 8 °C: partial C reaches M 4.55 in 30 days, and "Mold risk possible" is on with `partial: true` (§5.3.2). In this case T_g's exact value does not matter | "at least <band of L>" when L ≥ watch, otherwise "uncertain". **A probe is in practice required for a usable ground-coupled verdict** | Cold and very cold climates all year. In other climates, whenever indoor air is humid relative to the annual mean |
| Td < T_g < Ti | RHs at T_g decides. Example (W4): space 24 °C / 60 %: T_g 16 °C gives 98.4 %, T_g 20 °C gives 76.6 % | `low, bounded` only if C is full, not collapsed and itself low (§5.3.3) | Milder climates, drier indoor air |
| T_g ≥ Ti (cooled rooms in warm climates) | C collapses to L (V24, T_g 27 °C) | **Cannot be "low"** (collapse rule, §5.3.1). "uncertain" unless L ≥ watch | Hot climates with air-conditioned below-grade or slab rooms |

Building heat is ignored [R3-33], so the first row over-warns in the cold part of the year for heated basements. That is the stated cautious direction. Users are told this in the README and in the GROUND_COUPLED_NO_PROBE text.

---

### 5.5 The temperature-factor (f) model

**Equation:** Ts = To + f·(Ti − To) [R3-04], with f = (θsi − θe)/(θi − θe).

**Definition caveat (INFERRED approximation)**
- ISO 13788:2012 defines θi as internal **operative** temperature [R2b-28]. The 2001 edition used air temperature [R2b-29].
- The product uses **air** temperature, because users do not have operative temperature.
- The model is steady-state only [R3-04, R3-05].
- f = 1 − U·Rsi holds only for 1-D walls, not for thermal bridges [R3-05]. That is why v1 has no U-value input.

**Validity**
- Only while To < Ti in the hour (§5.2).
- Only for above-grade surfaces facing outdoors or an unheated space.
- Never for ground-coupled surfaces. HA core's model has no ground input [R8a-16], and the 1/f mapping breaks when the exterior boundary is ground [R3-09].
- Calibrated f, the design presets (`spot_preset`), the Calibration options (`calibration_night_only`, `clear_calibration`) and `calibrated_factor` apply only to exterior-surface rooms: room and bathroom spaces with `exterior_surface` ≠ no **and ground contact = none** (§5.7 room terms). A ground-coupled room (ground contact below_grade, slab or not_sure) with `exterior_surface` = yes has no calibrated or design E; without a probe its E is unavailable in every hour (D-05; §5.7.4). HA §7.7, §7.8, §7.11.2 and Test H-36 / S-26 use the same rule.

**Ceilings and floors (SO-3, legacy CR-4).** A room whose only exterior surface is a ceiling under an unheated attic, or a floor over a crawl, garage or open air, uses the same f model with outdoor air as the cold side. INFERRED: the attic or under-floor air lies between outdoor and room air in the cold part of the year. Status of the evidence:
- Ceiling surface temperatures under attics: not searched in Phase 1.
- Floor surfaces: only warm-season subfloor evidence was found [R4a-20, R5-15].

**Where the presets come from.** Both presets come from European masonry dwellings: Belgian social dwellings [R3-11, R2b-33] and one Dublin clinker-concrete building [R3-16, R3-17]. No timber-frame or manufactured-home f data were searched in Phase 1. The README and the preset help say so.

#### 5.5.1 Design presets (used only when there is no probe and no calibrated f)

| Preset | f | Preselected | Text shown in the UI (exact, en) | Sources | Confidence |
|---|---|---|---|---|---|
| Open exterior wall | 0.70 | Yes, for an exterior-surface room (`exterior_surface` ≠ no and ground contact = none; never offered in ground-coupled rooms) | "Design minimum, not a typical wall. A Belgian analysis behind it gave 0.82 or higher; 0.70 was a compromise minimum. Well-insulated walls are warmer. Older walls can be colder: in one 1930s concrete building, models gave 0.68 at the usual mold-assessment setting, and the measurements matched models giving 0.50 to 0.60. Both values come from European masonry homes." | [R3-11, R2b-33, R3-16, R3-17] | low |
| Hidden spot (behind furniture, in a closet, in a corner) | 0.50 | No | "Lowest wall value found in the research, from one concrete building with built-in furniture. Furniture and corners slow the air at the wall, so the wall runs colder. Low confidence." | [R3-16, R3-17] | low |

**Help text for both presets** (exact, en): "Air moves less behind furniture and in corners, so those surfaces run colder than open wall. Design guides assume about a quarter of the normal heat transfer behind furniture and about half at corners. If you can, measure the coldest spot with a probe."
- Basis [R3-14, R3-15]: Annex XIV uses 2 W/m²K behind furniture and 4 W/m²K at upper corners, against a standard 8 W/m²K. Both are reduced values.
- The W/m²K figures appear only in the README, not in the UI.

**Context only.** These are never defaults, never presets, and never called wall values:
- UK BRE 0.75 for dwellings is a *critical design criterion* (secondary citation) [R3-18].
- Estonian 0.65 (normal) and 0.80 (high humidity) are *critical design criteria* [R2b-38].
- An HA mold_indicator calibration factor cf converts as f = 1/cf; the HA docs example cf 2.0 is f 0.50 [R3-09, R8a-11]. It is not a wall value.

Pitfall: these are not presets because each is a minimum a design must meet, not a measured wall [spot-check R2b-33]. The word "uninsulated" is not used anywhere for the Dublin wall. R3-16 does not say it; whether it holds is NIR.

#### 5.5.2 Calibrated f

**Rule summary (canonical §P; one function in the reference, `calibration_update`)**
- **From a probe:**
  - qualifying hour: valid, Ti − To ≥ 10 K (DP), night only by default (sun below the horizon; all hours if no sun entity);
  - the new f = the median over the 30-day buffer once qualifying hours cover ≥ 7 distinct UTC days AND number ≥ 48 (DPs).
- **Spot readings:** ≥ 3 qualifying readings on different UTC days.
- **Plausibility:** 0 < f ≤ 1. cf ≥ 1 maps to f = 1/cf.
- The persisted f never expires with the buffer. It is replaced by a newer qualifying calibration, a user entry, or `clear_calibration`.

**Detail**

| Route | Rule | Label |
|---|---|---|
| From a probe | Each valid hour with Ti − To ≥ 10 K (DP; a temperature difference) gives f_h = (Ts − To)/(Ti − To) [R3-01, R3-04]. **Night hours only by default** (`calibration_night_only`, default on; sun below the horizon from HA's sun entity; all hours if that entity is absent). A new calibrated f = the median of f_h over the 30-day buffer, once the qualifying hours cover ≥ 7 distinct UTC days and number ≥ 48 (DPs). Fewer than 48 qualifying hours (for example 47) returns None | DP. Median because the field factor swings widely under transients: one user saw 2 to over 15 over several days [R8a-17] (anecdotal). Night-only is INFERRED (below) |
| From the `record_surface_reading` action | Fields: surface temperature with unit (`selector.temperature_unit`), time (default now), source = contact or infrared. The reading must lie inside the probe plausibility range (§5.1); outside it is an error. Ti and To come from that hour's stored values. A reading qualifies if Ti − To ≥ 10 K and the space is an exterior-surface room (§5.7 room terms); in every other space it is a spot check only. **One reading is a spot check only:** it returns f and RHs for that hour and changes nothing. A new calibrated f = the median of ≥ 3 qualifying readings on different UTC days (DP). A reading above 50 °C is accepted (held, §5.1) | DP; [R8a-17] |
| **Persistence** | The last accepted calibrated f is stored in the Store as a record {f, date, n_hours, route}, **separately from the 30-day buffer** (canonical §H). It does not expire when the buffer rolls over. It is replaced only by a newer qualifying calibration, by a user-entered value, or by `clear_calibration` (Space reconfigure → Calibration) | DP. Without this, f would lapse about 30 days after the last cold spell in every climate |
| User-entered HA calibration factor (cf) | f = 1/cf [R3-09]. Accepted when **cf ≥ 1**, which is the same as 0 < f ≤ 1. The diagnostic "Equivalent HA calibration factor" shows 1/f | INFERRED algebra |
| Plausibility | A derived f must satisfy **0 < f ≤ 1**, the same boundary as the cf row. f = 1 means the surface equals room air, which is plausible for a well-insulated or interior surface. f > 1 means the "surface" is warmer than room air (a heat source, or a probe not on the envelope). f ≤ 0 means colder than outdoors (a sensor or placement fault). Values outside the range are not used, and a Repairs issue is raised. Tests cover f = 1 (accepted), cf = 1 (accepted) and cf = 0.99 (rejected) | INFERRED from the definition [R3-04] |
| Progress | Attributes on the "Calibrated f" diagnostic: `qualifying_hours`, `qualifying_days`, `last_calibrated`, `route`, `night_only` | DP |

**Why ΔT ≥ 10 K** (INFERRED arithmetic): δf = δTs/(Ti − To).
- A 1 °C error in the surface reading shifts f by 0.20 at ΔT 5 K, 0.10 at 10 K and 0.05 at 20 K.
- Corner bounds for a true f of 0.70 (V27):

| ΔT | Tolerances included | Reads as |
|---|---|---|
| 10 K | ±0.6 °C on Ti and To only (perfect probe) | 0.64-0.76 |
| 10 K | ±0.6 °C on Ti, To **and** the probe (§5.6 default) | 0.58-0.82 |
| 20 K | Ti and To only | 0.67-0.73 |
| 20 K | Ti, To and probe | 0.64-0.76 |

- The HA docs also say calibration needs a significant indoor-outdoor difference [R3-01].
- **IR readings:** an emissivity error of 2.1 °C (the mean shift in one lab study [R3-27]) moves f by 0.21 at ΔT 10 K. The action stores `source`, and the UI warns that infrared readings make poor calibration points.

**Solar bias (INFERRED; size NIR).** Sun on an exterior wall warms its inside surface. That raises f_h and pushes the median toward under-warning. Night-only hours remove direct solar gain. This is data-derived (sun elevation), not calendar-based, so it works in both hemispheres. The size of the bias is open item O-54. Where nights are short or absent for part of the year, fewer hours qualify. The user can switch to all hours (`calibration_night_only` off; DP).

**Mild climates.** Calibration needs hours with Ti − To ≥ 10 K. In marine, subtropical, tropical and other mild climates such hours may be rare or absent, so calibration may never finish. How often such hours occur is NIR (O-54).
- Help text (exact, en): "Calibration needs cold weather: outdoors at least {threshold} colder than indoors. In mild climates it may never finish; the design setting or a probe is then used."
  - `{threshold}` is a config-flow description placeholder filled from `core/const.py` in the user's unit (×1.8 for °F). Description placeholders are a config-flow feature (HA PLATFORM, verify in Phase 3; O-36 covers whether `data_description` supports them). State and attribute translations, including every §5.11 text, take no placeholders.
- The README climate map lists this.

---

### 5.6 Probe guidance (setup help text and README)

| Topic | Guidance | Label |
|---|---|---|
| Type | Use a contact temperature probe on the surface for continuous readings. Their error sizes are NIR: only an abstract was found, saying contact vs non-contact can change results significantly [R3-29]. Mounting method and its error are NIR | PROVEN [abstract only] / NIR |
| Infrared | Spot readings only (through `record_surface_reading`), never as a continuous probe. Using measured instead of literature emissivity changed IR readings by 2.1 °C on average and up to 7.0 °C [R3-27]. Shiny metal (stainless steel, emissivity 0.06-0.16) gives unreliable IR readings [R3-26]. Dry wood is about 0.84-0.85 and gypsum 0.79-0.82 [R3-26]. A tape patch on shiny surfaces is a vendor suggestion [R3-28, vendor claim] | PROVEN |
| Below-grade room / basement | A below-grade wall at mid-height, or the floor slab. The mechanism is summer surfaces below the room-air dew point [R4a-38], and a Class I vapour retarder can leave the foundation wall very wet [R4a-42]. "Mid-height" is a product choice from the R4 product section, not a measured best spot | INFERRED |
| Crawl space | Rim joist or sill: "cold not only during the summer but also during the winter" [R4a-27] | PROVEN guidance |
| Attic | Roof sheathing on the least sunny slope, near the ridge. The ridge finding comes from two **unvented** roofs with air-permeable insulation in a hot-humid climate (CZ 2A), where the highest sheathing moisture was at or near the ridge [R4b-27]. Heavy growth was on the slope facing away from the sun (north in that northern-hemisphere study) in vented roofs [R4b-30]. The text says "least sunny slope" so it works in both hemispheres | INFERRED for vented attics and for other climates |
| Above-grade room | An outside corner, or the outside wall behind furniture or inside a closet [R3-14, R3-17] | PROVEN guidance (design coefficients and one building) |
| Garage | Floor slab [R4 product section] | INFERRED |
| Ducts (optional duct probe, any space) | Duct jacket surface temperature compared with the dew point of the air around it [R4b-23] | PROVEN mechanism |

**Probe validity** (per D-10)
- **Fresh:** now − `last_report_seen` ≤ the probe stale limit (default 2 h, DP). `last_report_seen` is taken from HA's `last_reported` (input tracker, canonical §H).
- **Not frozen:** the probe-frozen rule below (canonical §F).
- **Plausible:** numeric, convertible unit, and within the probe plausibility range −90 to +100 °C (DP; §5.1).
  - Probe values above 50 °C give held hours.
  - Values at or below 0 °C give decline hours (§5.1).
  - The probe is **not** rejected for being outside −45 to +60 °C.
- A stale or frozen probe falls back down the ladder and raises INPUT_STALE or INPUT_FROZEN; the probe's role is named in `data_problem.inputs`.
- **A probe works in every regime.** No gate applies, because it measures the surface directly.
- **Probe tolerance:** the default is the site temperature tolerance, ±0.6 °C [R8b-10]. This reuses the air-sensor figure as a DP, because contact-probe error is NIR [R3-29]. It is a temperature difference.

**Probe-frozen rule (canonical §F; Surface §5.6; logic in `core/freshness.py`)**
- A probe (or duct probe) is FROZEN when **both** hold:
  1. its `last_value_change` is older than the frozen limit (default 24 h, DP);
  2. over that same window, (max − min of hourly mean space air T) > `probe_frozen_movement` **or** (max − min of hourly To) > `probe_frozen_movement` (default 1 K, DP, a temperature difference).
- If neither range is known, the probe is not frozen.
- The air T/RH pair keeps D-10's joint rule: both unchanged for longer than the limit.
- A weather source is frozen when its converted temperature attribute is unchanged for longer than the limit.
- A frozen probe falls back down the ladder with INPUT_FROZEN.
- Tests: V29, S-22, and the new HA steady-slab test.

*Why:* a probe that keeps sending the same value while its surroundings change is caught; a probe in a truly steady space (for example a slab or below-grade wall) is not. `probe_frozen_movement` is set in Site options → Freshness.

**Sensor operating range (optional, DP).** Each linked air sensor may have a user-entered rated temperature range, `air_sensor_rating_min` / `air_sensor_rating_max` (absolute temperatures in the user's unit; Space reconfigure → Sensor accuracy; entries must lie inside the air plausibility range, §5.1).
- Outside that range, SENSOR_RANGE is raised with attribute `sensor_range_reason` = `temperature_outside_rating` on `result_limited` (§5.11).
- Example basis: one consumer sensor is rated from −10 °C [R7-07]; one chip's normal range starts at 5 °C [R7-04].
- The README notes that cold attics, garages and vented crawls can run sensors below their rated range.
- No range is assumed when none is entered.

---

### 5.7 Per-space method tables

Column meanings:
- **Conf. cap:** the highest confidence before the history and data-quality rules (§5.10).
- **Flags:** codes whose exact text is in §5.11. The Flags columns are illustrative; the raise conditions are exactly those in §5.11 (for example, `hidden_interface_cooled_wall` in every To ≥ Ti hour of any room or bathroom with `exterior_surface` ≠ no, including ground-coupled rooms, and OUTDOOR_WEATHER_SERVICE in any hour E or C uses outdoor T from a weather entity).
- **Fail direction:** what happens when this row's inputs are missing.

**Fields available for every space type (D-14).** Probe, duct probe, wood MC sensor (with `wood_mc_measured` reference lines wherever `wood_mc` is configured), and `equipment_entity` / `near_equipment` (EQUIPMENT_HEAT) are offered for every space type. `reference_space` is offered for bathrooms only. The wood EMC estimate from air stays crawl and attic only (D-13).

**Exterior-surface question (`exterior_surface`; replaces D-14's "exterior wall"; SO-3, legacy CR-4)**
- Exact en text: "Does any wall, ceiling or floor of this room face outdoors or an unheated space (attic, crawl space, garage, open area under the floor)?"
- Answers: yes / no / not_sure. not_sure = yes.
- Only a true "no", with ground contact = none (an interior room, below), gives AIR_ONLY with medium confidence.
- INFERRED mapping: a ceiling under an unheated attic or a floor over unheated space is a cold surface in the cold part of the year.
- A single-storey home will usually answer "yes" for every room.
- Apartments: a room whose surfaces all face other heated units answers "no".

**Ground contact (`ground_contact`; rooms and bathrooms; SO-3).** Required, with no preselected value. Choices: none / below_grade / slab / not_sure. not_sure maps to below_grade (ground-coupled, conservative; §5.3.3).

**Room terms (normative; used with exactly these meanings in this section, the flag catalogue §5.11, confidence §5.10 and canonical §C / §L)**
- **Interior room:** a room or bathroom with `exterior_surface` = no **and** ground contact = none. E = L (method room_air), AIR_ONLY, cap medium (§5.7.2).
- **Exterior-surface room:** a room or bathroom with `exterior_surface` ≠ no (yes or not_sure) **and** ground contact = none. Only these spaces use calibrated or design f, `spot_preset`, the Calibration options and `calibrated_factor` (§5.5), and only they raise OUTDOOR_NOT_COLDER (§5.7.1).
- **Ground-coupled room:** a room or bathroom with ground contact below_grade, slab or not_sure, whatever its `exterior_surface` answer (`ground_coupled` = yes in the canonical §B kind table). It is on the bracket path and has E only from a probe (D-05; §5.7.4). It is neither an interior room nor an exterior-surface room: no AIR_ONLY, no SURFACE_ESTIMATED, no OUTDOOR_NOT_COLDER, no calibrated or design f, cap low without a probe ("any bracket verdict", §C step 1). Its `exterior_surface` answer still decides the T_f term of C for slab rooms (§5.3.1) and `hidden_interface_cooled_wall` (§5.11; decided: raised for ground-coupled rooms too, because the mechanism sits behind an above-grade outside wall, which slab rooms also have [R6b-19, R9a-03]; INFERRED; kind M, gates nothing).
- These three terms have exactly the meanings of Test §T3.5 "Room terms". The phrase "below_grade / not_sure ground-contact rooms" in the HIDDEN_INTERFACE rule (canonical §A) names the ground-coupled rooms with those two ground-contact answers.

#### 5.7.1 Above-grade room or bathroom with an exterior surface

Configuration: `exterior_surface` = yes or not_sure; ground contact = none.

| Method (priority) | Inputs | Equation | Valid when | Flags | Fail direction | Conf. cap | Climate evidence / thin spots |
|---|---|---|---|---|---|---|---|
| 1 measured | Probe (corner / behind furniture) | Ts = probe | Probe fresh, unfrozen and plausible | MATERIAL_ASSUMED; BELOW_FREEZING if Ts ≤ 0 °C [R2a-19, ASH-E-09]; `hidden_interface_cooled_wall` in hours with To ≥ Ti | Stale or frozen → rung 2 or 3 + INPUT_STALE / INPUT_FROZEN | high | Mold-index field validation found: one marine-climate wall (CZ 4C) [R2a-29]; UK homes with air input only [R2a-44] |
| 2 calibrated | Ti, To, calibrated f | Ts = To + f(Ti − To) | To < Ti | SURFACE_ESTIMATED; OUTDOOR_WEATHER_SERVICE if the outdoor source is a weather entity | To ≥ Ti → E = L + OUTDOOR_NOT_COLDER. Outdoor invalid → E unavailable + NO_OUTDOOR_SOURCE | medium | Steady-state only [R3-05]; swings under transients [R8a-17]; may never complete in mild climates (§5.5.2) |
| 3 design | Ti, To, preset f (0.70 preselected, or 0.50) | as above | To < Ti | SURFACE_ESTIMATED; OUTDOOR_WEATHER_SERVICE as above | as above | low | Presets from European masonry dwellings [R3-11, R3-16]; timber-frame and manufactured homes not searched |
| 4 room_air | Ti | Ts = Ti | Only for hours when To ≥ Ti | OUTDOOR_NOT_COLDER; `hidden_interface_cooled_wall` | — | low | Room air under-drives the model [R9a-06, R2a-45] |
| C bound | Ti, To_cold | T_cold = T_f(Ti) | To_cold < Ti, outdoor valid | (diagnostic); OUTDOOR_WEATHER_SERVICE if the outdoor source is a weather entity | Outdoor invalid → C unavailable | — | §5.3.1; windows not covered |

**No outdoor source** (apartments, condos, homes with no outdoor sensor): E and C are unavailable (M_E and M_C are None, §5.3.3).
- The verdict is "uncertain" unless L ≥ watch (D-04, D-17), with NO_OUTDOOR_SOURCE.
- Setup help points to any outdoor temperature sensor or weather entity without naming a provider. Whether HA onboarding adds one by default is HA PLATFORM (verify; O-41).

#### 5.7.2 Above-grade room with no exterior surface

| Method | Inputs | Equation | Valid when | Flags | Fail direction | Conf. cap | Climate evidence |
|---|---|---|---|---|---|---|---|
| 1 measured | Probe | Ts = probe | fresh | MATERIAL_ASSUMED | Stale → rung 4 | high | as 5.7.1 |
| 4 room_air (E = L) | Ti | Ts = Ti | Air valid | AIR_ONLY | Air invalid → unavailable | medium (D-05) | Corner and mid-room air differ [R9a-27] (abstract only, Polish dwellings) |

#### 5.7.3 Bathroom

As 5.7.1 or 5.7.2, according to the `exterior_surface` answer (or 5.7.4 if ground contact ≠ none), plus:
- LIQUID_WATER is always on. Splashes and condensate wet surfaces directly [R5-09, R4b-09].
- An optional dew-point rise against a reference room (`reference_space`; diagnostic, no threshold; weak evidence [R4b-10]).

Thin spot: how long bathroom surfaces take to dry after a shower is "not found (searched)" [R4 not-found].

#### 5.7.4 Basement, below-grade room, slab-on-grade room

Configuration: space type `below_grade`, or a room or bathroom with ground contact = below_grade, slab or not_sure (not_sure is treated as below_grade).

| Method | Inputs | Equation | Valid when | Flags | Fail direction | Conf. cap | Climate evidence / thin spots |
|---|---|---|---|---|---|---|---|
| 1 measured | Probe (below-grade wall at mid-height, or slab) | Ts = probe | fresh | MATERIAL_ASSUMED; HIDDEN_INTERFACE per `wall_covering` (rule below) | Stale → bracket + INPUT_STALE | high | Below-grade field data found only for cold climates (Kitchener ON, Cloquet MN) [R4a-41, R4a-44]. Summer below-grade wall temperatures in a mixed-humid climate: not found (searched) [R4 not-found; R3 not-found]. All other climates: not searched. Slab or basement floor surface temperatures against indoor dew point: not found (searched) [R4 not-found] |
| E without probe | — | **unavailable** | — | GROUND_COUPLED_NO_PROBE; HIDDEN_INTERFACE per `wall_covering`; `hidden_interface_cooled_wall` in hours with To ≥ Ti for ground-coupled rooms with `exterior_surface` ≠ no. Never SURFACE_ESTIMATED, OUTDOOR_NOT_COLDER or AIR_ONLY (§5.7 room terms) | Verdict from the L/C bracket; never "low" from L alone, including a collapsed or partial C (§5.3.3) [R4 product rule; R2a-45] | low | Outdoor-air model not valid for soil-coupled surfaces [R8a-16, R3-09] |
| L | Ti | Ts = Ti | Air valid | — | — | — | — |
| C | Ti, T_g, To_cold | min(Ti, T_g, T_f(Ti) while To_cold < Ti) | T_g present | GROUND_REF_MISSING, NEAR_GRADE_COLDER, NO_OUTDOOR_SOURCE (partial C) | T_g missing → C unavailable. Outdoor missing → partial C (§5.3.1, §5.3.2), which the verdict treats as None | — | T_g ignores building heat [R3-33]; dependence on T_g in §5.4 |

**HIDDEN_INTERFACE rule here** [D-16, R4a-41, R6b-20]: raised for the `below_grade` type and for rooms or bathrooms with ground contact below_grade or not_sure when `wall_covering` ≠ bare (`wall_covering` not_sure counts as covered). It is not raised for slab rooms (covered slabs: NIR).

- **Warm-season mechanism (PROVEN):** "The main problem with below grade walls comes during the summer", when walls sit below the room-air dew point [R4a-38]. In data terms: below-grade risk is highest when the indoor dew point approaches or exceeds the ground-coupled surface temperature (bounded by T_g), whatever the outdoor regime (INFERRED). This includes marine and cool-summer climates where To rarely exceeds Ti.
- **Plastic sheeting:** in one cold-climate basement, interior assemblies with polyethylene condensed in summer, in the above-grade portions of the wall [R6b-20, R4a-41]. HIDDEN_INTERFACE text is unchanged.
- **Slab rooms** with `exterior_surface` = no use min(Ti, T_g) only.
- **Whole-house slab-on-grade homes (usability risk, stated in advance):** every ground-floor room is bracket-only without probes. It will often show "uncertain", or "possible" on, depending on the T_g relationship (§5.4). Building heat is ignored [R3-33], and slab surface data were not found [R4 not-found]. This is in the README building-type map and is a known usability limit; v1 has no field run to measure how often it happens (OWNER_DECISIONS); measuring it is open item O-50. D-05 is not reopened.

#### 5.7.5 Crawl space: sealed / vented / hybrid / unknown

The same surface method applies to all four types; only the flags differ.

**Raised floors and skirted under-floor spaces.** Raised-floor and pier homes with an enclosed or skirted under-floor space (including manufactured homes) are set up as a crawl space of type **vented**, with the optional `room_above` link. Setup help says so.
- INFERRED mapping. The only raised-floor evidence is R5-15 (12 raised-floor houses, hot-humid Louisiana).
- An open-pier home with no enclosed under-floor space has nothing to configure there. Its rooms answer "yes" to the exterior-surface question (floor over open area).
- The crawl-side subfloor failure mode of R5-15 is then not covered. The README says so.

| Method | Inputs | Equation | Valid when | Flags | Fail direction | Conf. cap | Climate evidence / thin spots |
|---|---|---|---|---|---|---|---|
| 1 measured | Probe (rim joist or sill [R4a-27]) | Ts = probe | fresh | MATERIAL_ASSUMED (default class VS [R2a-22, R5-24]) | Stale → bracket + INPUT_STALE | high | **No field validation of the VTT model in any crawl space was found [R2 not-found].** Swedish crawls and attics validated a different method (cumulative time above a critical RH) [R2b-24, R2b-25]. US crawl field data: US Southeast (NC; climate class not given in research) [R4a-01 to R4a-09, R3-42 to R3-45]; Tennessee, one side-by-side pair (mixed-humid per the source) [R4a-20 to R4a-23]; cold-climate sealed crawls, Ithaca NY [R6b-44]; Nordic [R4a-45]. NC vented-vs-closed figures cover one summer (2003) [R4a-06, spot-check] |
| E without probe | — | **unavailable** | — | GROUND_COUPLED_NO_PROBE; RIM_ESTIMATE while C (full or partial) is computed this hour | Bracket | low | No rim f data [R3 not-found]. Joist vs crawl air ≈ 5 °C [R3-43] |
| L | T_crawl | Ts = T_crawl | Air valid | — | — | — | Crawl air ≠ wood temperature [R3-43] |
| C | T_crawl, T_g, To_cold, optional Ti_above | min(T_crawl, T_g, T_f(T_crawl) while To_cold < T_crawl, T_crawl − `joist_offset` when To_cold is None or ≥ T_crawl, Ti_above if < T_crawl) (SO-3) | as 5.7.4 | GROUND_REF_MISSING, NEAR_GRADE_COLDER | as 5.7.4 | — | A vented NC crawl block wall fell to about 3 °C in winter vs ≥ 15 °C sealed [R3-42] |

Whether a probe-less crawl may show `low, bounded` is settled (§5.3.3): only when C, with the joist and room-above candidates, is full, not collapsed and itself low (pending SO-4 for the D-04 rule 3 wording).

Type-specific flags (D-16):

| Type | HIDDEN_INTERFACE | VENT_ADDING_MOISTURE raised as a flag | Basis |
|---|---|---|---|
| sealed | yes | no (diagnostic still computed) | The sealed crawl's block/foam interface was near 100 % RH all December [R4a-21]. "Sealed" crawls drew 30-50 % of exhaust air from outdoors [R6b-44] |
| vented (incl. raised floor / skirted) | no | yes | Outdoor dew points frequently exceeded crawl temperature in summer [R4a-09, R4a-18] |
| hybrid | yes | yes | Gets both [R6b-44] |
| unknown | yes | yes | Cautious (INFERRED) |

VENT_ADDING_MOISTURE needs outdoor RH:
- Raised when outdoor Td > T_crawl, or outdoor Td > C's T_cold this hour [R4a-09, R4a-18]. The outdoor dew point is shown as attribute `outdoor_dew_point` (display unit) on the `ventilation_adding_moisture` diagnostic, not in the flag text.
- When outdoor RH is missing (or To is outside the Magnus range, §5.1), the flag is not raised and the diagnostic's state is unknown.

EQUIPMENT_HEAT (`near_equipment` checked, or `equipment_entity` running per HA §7.7): the sensor may read warm and dry. The size of the bias is NIR [R7-17]. Available for every space type (§5.7 intro).

#### 5.7.6 Attic: vented / unvented / unknown

| Method | Inputs | Equation | Valid when | Flags | Fail direction | Conf. cap | Climate evidence / thin spots |
|---|---|---|---|---|---|---|---|
| 1 measured | Sheathing probe (least sunny slope, near the ridge) | Ts = probe; held above 50 °C | fresh | MATERIAL_ASSUMED (VS) | Stale → bracket + INPUT_STALE | high | Found: hot-humid FL attics (CZ 2A) [R4b-25]; hot-humid unvented roofs [R4b-27]; marine Pacific Northwest vented roofs [R4b-30]; cold-climate unvented roofs [R4b-29]. **No field validation of the VTT model in any attic was found [R2 not-found].** Swedish attics validated a different method [R2b-24, R2b-25]. Mixed-humid night-sky data: not found (searched) [R4 not-found]. Dry, tropical and southern-hemisphere attics: not searched |
| E without probe | — | **unavailable** | — | NIGHT_SKY | Never "low" without a probe (D-04 rule 4) | low | — |
| L | T_attic | Ts = T_attic; held above 50 °C; e = None above 60 °C (§5.1) | Air valid | — | — | — | — |
| C | T_attic, To_cold | min(T_attic, To_cold) | outdoor valid | NIGHT_SKY (no fresh probe) | Outdoor missing → C unavailable + NO_OUTDOOR_SOURCE | — | Sheathing can go below outdoor air [R4b-30]; size NIR. T_cold below −45 °C is valid (candidates ≤ 0 °C decline) |

NIGHT_SKY is raised for every attic type while there is no fresh probe. INFERRED: the sheathing faces the sky in each, though the mechanism source is vented roofs [R4b-30]. A fresh sheathing probe measures the sheathing directly, so the flag is not raised then.

An optional duct probe gives "Duct condensation" when the duct surface is at or below the attic air dew point [R4b-23].

#### 5.7.7 Garage

| Method | Inputs | Equation | Valid when | Flags | Fail direction | Conf. cap | Climate evidence / thin spots |
|---|---|---|---|---|---|---|---|
| 1 measured | Slab probe | Ts = probe | fresh | MATERIAL_ASSUMED, LIQUID_WATER, NO_SPACE_DATA | Stale → bracket | high | Garage field data: not found (searched) [R4 not-found] |
| E without probe | — | **unavailable** | — | NO_SPACE_DATA, GROUND_COUPLED_NO_PROBE, LIQUID_WATER | Bracket | **low (hard cap without probe)** | — |
| C | T_garage, T_g, To_cold | min(T_garage, T_g, T_f(T_garage) while To_cold < T_garage) | as 5.7.4 | as 5.7.4 | as 5.7.4 | — | — |

---

### 5.8 Seasonal behaviour, worked out from data

Every cell uses the §5.3.1 construction. "T_f(x)" means To_cold + 0.50·(x − To_cold) and applies only while To_cold < x.

| Regime (per hour, per space) | Exterior-surface room / bathroom (§5.7 room terms) | Interior room / bathroom (§5.7 room terms) | Below-grade type / ground-coupled room (no probe) | Crawl | Attic | Garage |
|---|---|---|---|---|---|---|
| Outdoor colder (To < Ti) | E from probe, calibrated f or preset. C = T_f(Ti) | E = L | C = min(Ti, T_g, T_f(Ti)) | C = min(T_crawl, T_g, T_f(T_crawl), Ti_above if linked) | C = min(T_attic, To_cold) | C = min(T_garage, T_g, T_f(T_garage)) |
| Outdoor not colder (To ≥ Ti) | E = L, OUTDOOR_NOT_COLDER, `hidden_interface_cooled_wall`. C = T_f(Ti) while To_cold < Ti (a cold night keeps To_24 low); otherwise C = L (collapsed) | E = L | C = min(Ti, T_g, T_f(Ti) while To_cold < Ti). Collapsed when T_g ≥ Ti | C = min(T_crawl, T_g, T_f(T_crawl) while To_cold < T_crawl, T_crawl − `joist_offset` when To_cold ≥ T_crawl, Ti_above if linked). VENT_ADDING_MOISTURE when outdoor Td > crawl temperature [R4a-09] | C = min(T_attic, To_cold). NIGHT_SKY still applies without a fresh probe | C = min(T_garage, T_g, T_f(T_garage) while To_cold < T_garage) |

**What the "outdoor not colder" state cannot see. These are flagged only; v1 has no model for them:**
- **Air-conditioned surfaces** (supply registers, ducts, air-handler cabinets) can sit below the air dew point [R4b-23]. No outdoor-temperature model captures them (INFERRED from R4b-23).
  - OUTDOOR_NOT_COLDER says so and names a probe as the fix.
  - The optional duct probe and the "Critical surface temperature" entity let users check any surface themselves. That entity (D-13) is the Ts at which this material's RHcrit is reached at the current air dew point. It needs only air T and RH, so it works in every space and climate. When no surface above freezing can reach RHcrit, its state is unknown with reason `no_growth_temperature` (§5.11.1).
- **Interfaces behind vapour-tight interior finishes in cooled homes:**
  - Polyethylene, foil-faced batts and vinyl wallcoverings on the interior of air-conditioned assemblies have been linked with moldy buildings [R6b-19].
  - Inward vapour drive toward a cooled interior increases risk (simulation) [R9a-03].
  - `hidden_interface_cooled_wall` is raised for every room and bathroom with `exterior_surface` ≠ no (exterior-surface rooms, and ground-coupled rooms with an above-grade outside wall, such as slab rooms) in hours with To ≥ Ti.
- **Subfloors over crawls and raised floors under a cooled house** [R4a-20, R5-15]:
  - covered in C only if `room_above` is linked, or through the joist candidate (SO-3);
  - otherwise only flagged, through RIM_ESTIMATE (while C is computed and there is no fresh probe) and, for sealed, hybrid and unknown crawls, HIDDEN_INTERFACE.
- **Below-grade walls:**
  - The ground bound T_g is a cold side because building heat is ignored [R3-33]. It is the only bound available.
  - Below-grade surface data were found only for cold climates [R4a-41, R4a-44]. They were not found (searched) for a mixed-humid climate [R4 not-found; R3 not-found], and not searched elsewhere.
  - The product says this through GROUND_COUPLED_NO_PROBE (confidence low, verdict from the bracket) and the README climate map.
- **Cold part of the year near grade:** NEAR_GRADE_COLDER warns that the ground bound may not be cold enough [R3-39].

---

### 5.9 How errors propagate to surface RH (worked examples)

All examples use generic states in °C. None uses a test-site reading.

**Rule of thumb (INFERRED; corrected)** [R3-32, R7-41, R7-13]
- Near 80 % surface RH, each 1 °C of surface-temperature error moves surface RH by about 4-5 points:
  - 4.3-5.3 points per °C between 16 and 20 °C at one vapour pressure, 15.5 hPa [R7-41];
  - about 5.2 per °C in [R3-32].
- WMO puts it as 0.1 °C ≈ 0.6 % of the RH value near 20 °C [R7-13].
- At the default tolerances, a ±5 %RH air-sensor error (about ±7 points of surface RH in W1) is comparable to a ±1.5 °C surface error.
- **Estimate error** (which f applies) is usually several °C (W2). It is the larger term for estimated surfaces, but not for measured ones.

**How the product carries error** (D-03, D-12)
- Sensor tolerance (default ±5 %RH, ±0.6 °C [R8b-10]) gives `low` / `high` attributes on surface RH, air dew point and critical surface temperature.
  - They come from corner propagation: every combination of Ti ±, RH ±, To ± and probe ± is evaluated, and the min and max are taken [R7-42].
  - These are corner bounds, not statistical intervals [R7-42].
- Tolerance never enters any index series. The sign of field error is unknown: creep reads high [R7-04, R7-11], and contamination reads low [R7-12].
- Tolerance never changes confidence either: canonical §C (§5.10) has no tolerance input. It feeds only the tolerance attributes. D-12 and D-03 say tolerance feeds confidence; not implementing that is sign-off item SO-8 (b) (O-01 (b); §5.14). **SO-8 (b) approved by the owner:** D-12 / D-03 "tolerance feeds confidence" is not implemented.** Math §M.7, Test P-M9 and HA §7.26 use the same rule.
- Estimate error is carried by the C series, the method and the confidence. It is not added to the tolerance band.
- Which Ts each surface entity shows is fixed by §5.3.2. There is no `at_cautious_bound` attribute; C's surface view is `condensation_possible`, `risk_possible` and `index_cautious`.

**W1. Measured surface, sensor tolerance only.** Generic state: air 23.0 °C / 55 %, so e = 15.41 hPa and Td = 13.47 °C; surface measured at 18 °C (V22). Method as in R7-42, recomputed (INFERRED).

| Case | Surface RH | Ts where RHs = 80 % | Air Td |
|---|---|---|---|
| Nominal | 74.9 % | 16.95 °C | 13.47 °C |
| Vendor-class tolerance ±2 %RH, ±0.2 °C | 71.3-78.5 % | 16.17-17.70 °C | 12.72-14.21 °C |
| Default tolerance ±5 %RH, ±0.6 °C | 65.6-84.7 % | 14.88-18.91 °C | 11.46-15.38 °C |
| RH error ±5 %RH only | 68.1-81.7 % | — | — |
| Surface-temperature error ±1 / ±1.5 / ±3 °C (air sensor exact) | 70.3-79.7 % / 68.2-82.3 % / 62.1-90.6 % | — | — |

**W2. Estimated exterior wall, cold weather.** Generic: room 21 °C / 50 %, so Td = 10.18 °C, and RHs reaches 80 % at Ts = 13.56 °C. INFERRED arithmetic with [R3-30, R3-04] (V23).

| To | f | Ts | RHs | RHs with ±5 %RH and ±0.6 °C on Ti, RH and To |
|---|---|---|---|---|
| −5 °C | 0.82: illustrative well-insulated wall (0.82 is the Belgian-derived requirement [R3-11], not a measured wall) | 16.3 °C | 67.0 % | 59.5-74.6 % |
| −5 °C | 0.70 (preset) | 13.2 °C | 81.9 % | 72.2-92.0 % |
| −5 °C | 0.50 (C bound) | 8.0 °C | 100 % (Ts < Td: condensation possible) | 100 % at every corner |
| +5 °C | 0.82 (illustrative, as above) | 18.1 °C | 59.8 % | 53.1-66.6 % |
| +5 °C | 0.70 | 16.2 °C | 67.5 % | 59.5-75.9 % |
| +5 °C | 0.50 | 13.0 °C | 83.0 % | 72.0-94.7 % |

Reading:
- Between f 0.82 and 0.50, RHs moves by 23 points (To +5 °C) to more than 33 points (To −5 °C).
- That is why a design preset is capped at low confidence, and why C, not tolerance, carries estimate error.

**W3. Infrared spot reading.** Room 21 °C / 50 %; true surface 15 °C gives 72.9 %.
- An emissivity error of ±2.1 °C (the mean in [R3-27]) gives 63.8-83.5 %.
- ±7.0 °C (the maximum in [R3-27]) gives 47.0 % up to condensation.
- INFERRED arithmetic.

**W4. Ground bound.** Room 24 °C / 60 %, so Td = 15.75 °C, and 80 % is reached at Ts = 19.29 °C. T_g decides the outcome, and T_g depends wholly on the user's climate (§5.4). INFERRED arithmetic.

| T_g | RHs at T_g | What C does |
|---|---|---|
| 8 °C | 100 % (below Td) | C takes the Td candidate (worst growth at the dew point, D-03). Condensation possible = on |
| 12 °C | 100 % (below Td) | same |
| 16 °C | 98.4 % | grows fast |
| 20 °C | 76.6 % | below RHcrit for VS and S at ≥ 15 °C (RHcrit 80 % above 20 °C and about 80 % between 15 and 20 °C [ASH-E-03]) |
| 27 °C | — (T_g ≥ Ti) | C collapses to L. The verdict cannot be "low" (§5.3.1) |

**W5. Thermal-inertia cold side** (room 20 °C, f_C 0.50; DP [R8a-17]):
- Cold night: To 2 °C, To_24 6 °C, so To_cold = 2 and T_cold = 11 °C.
- Warm afternoon after a cold spell: To 12 °C, To_24 4 °C, so To_cold = 4 and T_cold = 12 °C. Hourly To alone would give 16 °C.

---

### 5.10 Confidence and method mapping (D-12; this subsection is the single definition)

HA §7.11.1 and the test plan (Q-2) point here.

**Confidence (canonical §C)**

**Step 1: method cap**

| Situation | Cap |
|---|---|
| Fresh probe | high |
| Calibrated f, or an interior room (E = L) | medium |
| Design preset; exterior-surface room in a To ≥ Ti hour; any bracket verdict | low |
| Garage without a probe | low (hard cap) |
| Air invalid | none |

**Step 2: history.** high also needs ≥ 720 h since `first_hour` and coverage ≥ 90 % over 720 h; otherwise the cap is medium. Held hours count as covered.

**Step 3: data quality (interim = literal D-12).**
- Drop one level, once, never below low, if any of these is active: **INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, SENSOR_RANGE, HISTORY_SHORT, DATA_GAPS, HISTORY_BROKEN**.
- Codes added in v0.2 are kind I and are not in this set.
- Stored as one DP tuple `CONFIDENCE_DROP_SET` in `core/const.py`.

**CR-1 alternative (only if SO-8 is approved):** drop for SENSOR_RANGE, HISTORY_BROKEN and EQUIPMENT_HEAT, and for INPUT_STALE / INPUT_FROZEN / INPUT_INVALID only when on the preferred surface input (probe or outdoor) and causing a fallback. Never drop for HISTORY_SHORT or DATA_GAPS.

**Confidence `none`:** only when the risk entities are unavailable.

*Section notes (not part of the canonical block)*
- **Room terms in step 1.** "Interior room" and "exterior-surface room" have the §5.7 room-term meanings (both need ground contact = none). A ground-coupled room is neither: with a fresh probe it is "Fresh probe" (high); without one its verdict comes from the bracket, so it is "any bracket verdict" (low). A slab room with `exterior_surface` = no therefore gets cap low and no AIR_ONLY, not medium.
- The 720 h and 90 % are DPs; the monthly basis is INFERRED from [R2b-27, R2b-32].
- The product ships the literal step-3 set until SO-8 is decided. Q-2 tests both sets, which proves the CR-1 alternative is a one-constant change. PARAMS_CHANGED is not in either set (kind I).
- Sensor tolerance is not a confidence input in any step (D-12 / D-03 "feeds confidence" not implemented; SO-8 (b) approved by the owner; §5.9). Changing the tolerance setting changes only the tolerance attributes (Test P-M9).
- The "Confidence" entity is the value after step 3.

**Surface-method mapping** (the D-12 `surface_method` enum; consistent with step 1)

| Situation | `surface_method` |
|---|---|
| Fresh probe | measured |
| Calibrated f, To < Ti | calibrated |
| Interior room (E = L; `exterior_surface` = no and ground contact = none, §5.7 room terms) | room_air |
| Design preset, To < Ti | design |
| Exterior-surface room (`exterior_surface` ≠ no and ground contact = none), hour with To ≥ Ti (E = L) | room_air |
| Probe-only space without a fresh probe, C computed (§5.3.2); this includes every ground-coupled room, whatever its `exterior_surface` answer | bounded |
| E and C both unavailable (§5.3.2 row 3: exterior-surface room without valid outdoor; probe-only space with T_g missing, or attic without outdoor, and no probe) | (unavailable) |
| Required air input invalid | (unavailable) |

- **Exterior-surface room without valid outdoor data** (no probe): M_E and M_C are None (§5.3.3), so the verdict comes from rule 3 of Math §M.10 with no C. `band_source` = `bracket`; `reason` = `bracket_at_least` when band(L) ≥ watch, else `bracket_uncertain`; confidence cap low ("any bracket verdict", step 1); `surface_method` unavailable. This follows directly from the canonical verdict code and step 1; no new rule.

- `surface_method` (measured / calibrated / design / room_air / bounded) is a different concept from `band_source` (measured / calibrated / design / room_air / bracket; §5.3.3, §5.11.3). `surface_method` says which Ts the surface entities use; `band_source` says which series the verdict band came from.

**HISTORY_SHORT (canonical §N)**
- On while (current hour index − `first_hour`) < 720.
- `first_hour` = the first processed hour, reset by reset or Store restart. After recompute it is the first replayed hour.
- It counts elapsed hours, not valid hours. DATA_GAPS covers validity.

---

### 5.11 Flag catalogue (normative; canonical §A as amended (repair round 2), pending arbiter)

**Amendment status (pending arbiter).** This table is ledger Part 2 §A verbatim except for the "Raised when" cell of five rows, which repair round 2 amended. Until the arbiter ratifies or rejects the amendment, these five cells are the test oracle (Test T3.5 and T14 §A note; CLAUDE.md §2.10 cites this list); every other cell is ledger text and the ledger wins on any difference.
- SURFACE_ESTIMATED: adds "possible only in an exterior-surface room, §5.7 room terms" (ground contact = none).
- AIR_ONLY: "`exterior_surface` = no" becomes "interior room or bathroom (`exterior_surface` = no and ground contact = none)".
- OUTDOOR_NOT_COLDER: "exterior-surface room or bathroom" gains "(`exterior_surface` ≠ no and ground contact = none)".
- NO_OUTDOOR_SOURCE: "below-grade T_f term" becomes "the T_f term of the below_grade type or of a ground-coupled room, §5.3.1".
- `hidden_interface_cooled_wall`: "exterior-surface room or bathroom" becomes "room or bathroom with `exterior_surface` ≠ no, any ground contact". Under the §5.7 room terms the ledger wording (C-23) would exclude ground-coupled rooms; the amendment keeps them, because the mechanism sits behind the above-grade outside wall [R6b-19, R9a-03] (INFERRED; kind M, gates nothing).

HA §7.17 "Validity flags" points to this subsection. Codes live in `core/flags.py` (codes, kind, conf, RL; no text); the text lives in `strings.json` (source) and the generated `translations/en.json`.

**Rules**
- Code = UPPER_SNAKE in `core/flags.py`. Key = lower_snake (translation key, and the value in the `flags`, `limiting_flags` and `reason_codes` attributes).
- Text: en, US spelling, ≤ 255 characters, no placeholders, no temperatures with units, no season words, no agencies or brands.
- Variable details go in the named attributes.
- Kind: D = data quality, M = model limit, I = information.
- Conf. = drops confidence under the literal D-12 rule (§C).
- RL = drives `result_limited` (§D, CR-2).

| Code / key | Kind | Conf. | RL | Raised when | Exact en text | Detail attributes | Basis |
|---|---|---|---|---|---|---|---|
| SURFACE_ESTIMATED / surface_estimated | M | no | no | E method is calibrated or design this hour (possible only in an exterior-surface room, §5.7 room terms) | Surface temperature is estimated, not measured. A probe on the coldest spot would replace this estimate. Windows and window frames are not covered, so condensation on them is not counted. | `surface_method` | [R3-04, R3-05, R4b-37 to R4b-40] |
| AIR_ONLY / air_only | M | no | no | Interior room or bathroom (`exterior_surface` = no and ground contact = none; §5.7 room terms) without a fresh probe (E = L) | Nothing in this room faces outdoors or an unheated space, so room air stands in for the surface. Corners and spots behind furniture can be colder and damper. Windows and window frames are not covered. | — | [R9a-27, R4b-37 to R4b-40] |
| OUTDOOR_NOT_COLDER / outdoor_not_colder | M | no | no | Exterior-surface room or bathroom (`exterior_surface` ≠ no and ground contact = none; §5.7 room terms) without a fresh probe, hour with To ≥ Ti | It is not colder outdoors than in here right now, so the cold-wall estimate does not apply and room air is used. Surfaces cooled by air conditioning or by the ground are not covered; check them with a probe. | — | [R8a-15, R4b-23] |
| NO_OUTDOOR_SOURCE / no_outdoor_source | M | no | **yes** | The space needs outdoor T (exterior-surface room; the T_f term of the below_grade type or of a ground-coupled room, §5.3.1; crawl; attic; garage) and none is configured or valid this hour | No working outdoor temperature. Surfaces that face outdoors cannot be estimated, so this space may show 'uncertain'. Add any outdoor temperature sensor or weather entity. | — | [R2a-45, R9a-06] |
| GROUND_COUPLED_NO_PROBE / ground_coupled_no_probe | M | no | no | Ground-coupled space (§B kind table) or garage without a fresh probe | Walls or floors here touch the ground and have no surface probe, so their temperature can only be bounded. In many climates the bound cannot rule out risk. A probe on the coldest ground-touching surface would settle it. | — | [R8a-16, R3-09, R4a-38, R3-33] |
| GROUND_REF_MISSING / ground_ref_missing | M | no | **yes** | Ground-coupled space and no T_g (not entered, not yet learned) | Ground temperature reference not set or not yet learned (needs a full year of outdoor data). This space cannot show 'low' until it is. You can enter your area's long-term annual average air temperature. | site `ground_reference` attrs | [R3-33] |
| NEAR_GRADE_COLDER / near_grade_colder | M | no | no | Ground-coupled space with T_g; trailing 30-day mean To < T_g on 3 consecutive UTC days (clears after 3 false days) | The last 30 days outdoors averaged colder than the ground reference. Walls and floors near ground level may be colder than the cautious estimate assumes, so it may understate risk there. | — | [R3-39] |
| HIDDEN_INTERFACE / hidden_interface | M | no | no | Below-grade type and below_grade / not_sure ground-contact rooms with `wall_covering` ≠ bare (not_sure = covered); sealed, hybrid and unknown crawls | Surfaces hidden behind insulation, plastic sheeting or wall finishes can be much wetter than the air here. These sensors cannot see them. | — | [R4a-21, R4a-41, R6b-20] |
| (variant) hidden_interface_cooled_wall | M | no | no | Room or bathroom with `exterior_surface` ≠ no, any ground contact (exterior-surface rooms and ground-coupled rooms that answered yes or not_sure), hour with To ≥ Ti | In cooled homes, moisture can collect behind vinyl wallcovering, foil or plastic sheeting on the inside of outside walls. These sensors cannot see it. | — | [R6b-19, R9a-03] |
| VENT_ADDING_MOISTURE / vent_adding_moisture | M | no | no | Vented, hybrid or unknown crawl with outdoor RH available; outdoor Td > crawl air T, or > C's T_cold this hour | Outdoor air is now more humid than surfaces here can take: its dew point is above the temperature here. Outside air coming in is adding moisture. | `outdoor_dew_point` on the `ventilation_adding_moisture` diagnostic (display unit) | [R4a-09, R4a-18] |
| NIGHT_SKY / night_sky | M | no | no | Attic without a fresh probe | On clear nights roof sheathing can cool below the outdoor air temperature. The cautious estimate uses outdoor air and may not be cold enough. Only a probe on the sheathing can show 'low'. | — | [R4b-30] |
| RIM_ESTIMATE / rim_estimate | M | no | no | Crawl without a fresh probe while C (full or partial) is computed this hour | Edge framing (rim and sill) and joist temperatures are rough estimates; no measured values exist to check them. Wood can differ from crawl air by several degrees. | — | [R3 not-found, R3-43] |
| EQUIPMENT_HEAT / equipment_heat | M | no (CR-1: yes) | **yes** when the linked equipment entity is running or unavailable; **no** for the checkbox alone | `near_equipment` checked, or `equipment_entity` running (HA §7.7 rules) | A sensor here is near equipment that gives off heat. It may read warmer and drier than the surfaces at risk, so room air is not a reliable floor. Move it away from the equipment if you can. | `equipment_source` ∈ {checkbox, entity} | [R7-17] |
| INPUT_STALE / input_stale | D | yes | **yes** | Any configured input with now − `last_report_seen` > its stale limit | A sensor for this space has stopped reporting, so it is ignored until it reports again. The Data problem sensor names it. If it reports only every few hours when steady, raise the stale limit in the options. | `data_problem.inputs` | D-10 [R7-07] |
| INPUT_FROZEN / input_frozen | D | yes | **yes** | Air pair: joint no-change > frozen limit. Probe: §F. Weather: temperature attribute unchanged > limit | A sensor for this space has not changed for a long time while conditions around it did, so it may be stuck. It is ignored until it changes. The Data problem sensor names it. | `data_problem.inputs` | D-10 |
| INPUT_INVALID / input_invalid | D | yes | **yes** | unknown, unavailable, non-numeric, NaN, ±inf, wrong or missing unit, RH outside 0–100, or a temperature outside its role's plausibility range (§E) | A sensor for this space is unavailable, not a number, implausible or in an unsupported unit, so it is ignored. The Data problem sensor names it. | `data_problem.inputs` | [R8a-05] |
| SENSOR_RANGE / sensor_range | D | yes | no | Air RH > 80 % (80.0 → off), or air T outside a user-entered rating | A reading here is outside the range where the sensor is most accurate (humidity above 80 %, or a temperature outside the rating you entered). It may drift. A salt check can show this, but field salt checks need careful equilibration. | `sensor_range_reason` ∈ {humidity_above_80, temperature_outside_rating} | [R7-04, R7-07, R7-08, R7-11, R7-12, R7-15] |
| HISTORY_SHORT / history_short | D | yes | no | §N | Less than 30 days of history. The index started from zero, which assumes surfaces were clean and dry at that time. | `history_start` (timestamp) on `mold_index` | [R2a-33] |
| DATA_GAPS / data_gaps | D | yes | **yes** | Coverage over the last 720 h < 90 % (exactly 90 % → off) | Less than 90 % of the last 30 days has usable data. Missing hours are paused, not counted as dry or damp. See the Data coverage sensor. | `data_coverage` entity | [R7-30] |
| HISTORY_BROKEN / history_broken | D | yes | **yes** | A gap > 72 h within the last 720 h (72 h → off); also set by Store restart (§H) | There was a gap of more than 72 hours in the data. The index was paused and does not know what happened then. | — | [R7-30] |
| BELOW_FREEZING / below_freezing | I | no | no | The Ts of E (or of L when E = L) ≤ 0 °C this hour | The surface is at or below freezing. The model assumes no mold growth below freezing. Frost can form when the surface is below the frost point. | — | [ASH-E-09, R2a-19, R3-30] |
| OUT_OF_RANGE (variant) out_of_range_air | I | no | no | Air T valid but outside the Magnus range [R3-30] this hour (e = None) | Air here is outside the range the humidity formulas cover, so humidity values are not shown this hour. It counts as a decline hour only if every surface considered is at or below freezing; otherwise it is held. | — | [R3-30] |
| OUT_OF_RANGE (variant) out_of_range_hot | I | no | no | A series' Ts (or every C candidate) > 50 °C this hour (held) | A surface here is above the temperature range where mold growth is modeled. That hour is held: no growth and no decline. | — | DP [R1-17, R2b-06]; [R2 not-found] |
| MATERIAL_ASSUMED / material_assumed | I | no | no | Always | The surface material class is a default (shown in the Mold index details). Real materials vary, and their class is hard to know without testing. | `material_class` on `mold_index` | [R5-27, R8b-27, ASH-E-13] |
| LIQUID_WATER / liquid_water | I | no | no | Bathroom and garage, always | Humidity sensors cannot see splashes, leaks or wet floors. Wet materials that are dried within 24 to 48 hours usually do not grow mold. | — | [R4b-09, R5-09] |
| NO_SPACE_DATA / no_space_data | I | no | no | Garage, always | No field measurements for this kind of space were found. Results here rest on general models only. | — | [R4 not-found] |
| PARAMS_CHANGED / params_changed | I | no | no | `param_hash` changed; cleared by recompute or reset | Settings changed. The index was kept, not recalculated. 'Recompute from history' re-applies model settings to stored data; sensor, offset and freshness changes apply only to new hours. | — | D-11 |
| NEAR_BOUNDARY / near_boundary | I | **never** | **never** | \|M − edge\| < 0.5 for an active-scheme edge (strict: M 1.5 off, 1.6 on) | The index is within half an index step of a band edge. The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown. The band could be one higher or lower. | — | [R2a-13] (SO-4) |
| HISTORY_APPROXIMATE / history_approximate (new) | I | no | no | The 720-h ring holds any long-term-statistics warm-up hour | Some hours in the last 30 days were filled in from hourly statistics at first setup. Averaging humidity that way adds an error of unknown size, so those hours are approximate. | `approximate_hours` on `mold_index` | D-11 (error size NIR) |
| WARMUP_SKIPPED / warmup_skipped (new) | I | no | no | Warm-up opted in but unusable for this space; cleared when HISTORY_SHORT clears | Long-term statistics could not be used for warm-up (none recorded, or in an unusable unit). The index starts from zero. | — | HA §7.15 |
| OUTDOOR_WEATHER_SERVICE / outdoor_weather_service (new) | I | no | no | Site outdoor source is a weather entity, and this hour's E (calibrated or design) or C uses outdoor T | Outdoor temperature comes from a weather service and may differ from your site. A shaded outdoor sensor on site is better if you have one. | `outdoor_status.source_kind` | Surface §5.2 (representativeness NIR) |
| MATERIAL_CLASS_SUBSTITUTED | — | — | — | **RESERVED, not shipped in v1** (D-02 closed by ASH-E-03 to ASH-E-11; OWNER_DECISIONS) | — | — | — |

**Notes**
- The 50 °C hold and the −45 / +60 °C Magnus limits appear in the README, not in translations.
- `mold_risk.reason_codes` = the keys of all active codes.

*Section notes (not part of the canonical block)*
- **Host of the SENSOR_RANGE and EQUIPMENT_HEAT detail attributes.** `sensor_range_reason` / `equipment_source` are on `result_limited`, their single host entity (HA §7.11.1; Test Q-7, H-26). Each is present whenever its code is active, even while `result_limited` is off (SENSOR_RANGE and checkbox-only EQUIPMENT_HEAT are not RL codes), and absent otherwise. Canonical §A names the attributes but no host; this note fills that gap and changes no raise rule.
- **Spelling.** en strings use US spelling ("mold"). An `en-GB` translation file may carry "mould". CI (G-5) fails if `translations/en.json` contains "mould".
- **No placeholders.** Values that earlier drafts put into flag texts (input name, limits, dew point, start date, coverage, range) are now attributes: `data_problem.inputs` and `data_problem.codes`, `outdoor_dew_point`, `history_start`, the `data_coverage` entity and `sensor_range_reason`.
- **Not validity flags.** FROST is the Condensation attribute `kind` = `frost`. NO_GROWTH_TEMPERATURE, OUT_OF_RANGE and INPUT_INVALID as solver results are the `reason` attribute of `critical_surface_temperature` (§5.11.1). There is no BACKFILL_APPROXIMATE code.
- **OUT_OF_RANGE moved from kind D to kind I**, because those hours are now valid (SO-2). It never sets `data_problem`.
- **`data_problem`** is on when any configured input role is INPUT_STALE, INPUT_FROZEN or INPUT_INVALID, or a linked entity is missing (Repairs). It is never on for OUT_OF_RANGE or SENSOR_RANGE. Attributes: `inputs` (role keys) and `codes`.
- **LIQUID_WATER** paraphrases US EPA's 24-48 h statement [R4b-09]. The agency is named only in the README (D-15).
- **New codes** HISTORY_APPROXIMATE, WARMUP_SKIPPED and OUTDOOR_WEATHER_SERVICE are D-12 additions (SO-6). They are kind I, so the literal D-12 confidence set (§5.10) is unchanged.
- **MATERIAL_CLASS_SUBSTITUTED** is listed only as reserved: no enum value, no translation, no test in v1 (SO-6).

#### 5.11.1 Entity reasons and attributes that are not flags (canonical §A2; exact en, under `state_attributes`)
- **`critical_surface_temperature.reason`:**
  - `no_growth_temperature`: "No surface above freezing can reach the growth threshold at the current moisture level. The air dew point has its own sensor."
  - `out_of_range`: "Air here is outside the range the humidity formulas cover, so this value cannot be calculated this hour."
  - `input_invalid`: "Air humidity is zero or not usable, so this value cannot be calculated."
- **`condensation.kind` / `condensation_possible.kind`:** `dew` (Ts > 0 °C, test Ts ≤ Td) or `frost` (Ts ≤ 0 °C, test Ts ≤ frost point, P2).
- **`mold_index.model_uncertainty`:** a single key, `authors_lab_estimate`. Text: "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown."

*Section note:* `critical_surface_temperature` stays available when the solver returns None; its state is then unknown with the `reason` above (V13: air 20 °C / 20 % → `no_growth_temperature`). It is unavailable only when the air inputs are invalid.

#### 5.11.2 result_limited rule (canonical §D; CR-2; pending SO-1)
- `result_limited` is ON when any active code is in **RL = {NO_OUTDOOR_SOURCE, GROUND_REF_MISSING, EQUIPMENT_HEAT (entity-driven only), INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, DATA_GAPS, HISTORY_BROKEN}**.
- Attributes:
  - `flags`: every active code;
  - `limiting_flags`: active RL codes.
- NEAR_BOUNDARY never counts.
- The entity is never unavailable.
- **If SO-1 is rejected:** the fallback is "ON when any active code except NEAR_BOUNDARY". That too needs a D-13 note.

*Section note:* literal D-13 ("any validity flag") is not used as the interim rule. It is a correctness defect: MATERIAL_ASSUMED is always on, and LIQUID_WATER, NO_SPACE_DATA and NIGHT_SKY are always on for their space types, so the binary would be permanently on, and how often it fires would depend on climate. Phase 3 entity work on `result_limited` waits for SO-1.

#### 5.11.3 Model-error wording, band_source, reason keys (canonical §J)
- **NEAR_BOUNDARY text and `mold_index.model_uncertainty`:** see §A / §A2. The bare `model_error` attribute is deleted.
- **README item 3:** "The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field accuracy is unknown, and field studies show the index is sensitive to its inputs and parameters [R2a-31, R7-37]."
- **`mold_risk.reason` keys:**
  - `measured_surface` (rule 1);
  - `calibrated_estimate`, `design_estimate`, `interior_room_air`, `outdoor_not_colder_room_air` (rule 2);
  - `bracket_agree`, `bracket_bounded`, `bracket_at_least`, `bracket_uncertain` (rule 3);
  - `attic_needs_probe` (rule 4);
  - `ground_needs_probe` (rule 5);
  - `not_valid` (air invalid).
- **Attributes of `mold_risk`:** `qualifier` (`at_least` / `bounded` / none), `band_source`, `reason`, `reason_codes`.

*Section note:* replacing D-04's "model error is about +/-0.5" reason text with the attributed wording keeps D-04 consistent with D-18 (no accuracy figure); sign-off SO-4.

---

### 5.12 Evidence gaps and how the product states them

Gaps below that are not tracked under another register ID are grouped under open item O-56 (research gaps stated in the README, not blocking).

| Gap (wording per §5 header) | Where the product says it |
|---|---|
| Surface estimates (calibrated, design, bracket) are unvalidated in v1: no field run, no probes (OWNER_DECISIONS; O-55) | README; validation report |
| Below-grade wall surface temperatures: found only for cold climates [R4a-41, R4a-44]; summer values not found (searched) for a mixed-humid climate [R4 not-found; R3 not-found]; other climates not searched | GROUND_COUPLED_NO_PROBE; README climate map; confidence low |
| Slab-on-grade or basement floor surface temperatures against indoor dew point: not found (searched) [R4 not-found] | README building-type map; slab rooms bracket-only |
| Rim or sill temperatures or f values: not found (searched) [R3 not-found]; joist offset from one crawl [R3-43] | RIM_ESTIMATE |
| Garage field data: not found (searched) [R4 not-found] | NO_SPACE_DATA; garage capped at low |
| Night-sky drop: size NIR; mixed-humid attic data not found (searched) [R4 not-found; R4b-30] | NIGHT_SKY; attic never "low" without a probe |
| Surface drop behind furniture, in closets and at corners: only Annex 14 coefficients and one Dublin building [R4 not-found; R3-14, R3-16, R3-17] | Preset texts; "hidden spot" is low confidence |
| Window glass and frames: no rating converts to an RH limit [R4b-37 to R4b-40] | SURFACE_ESTIMATED and AIR_ONLY texts; README |
| Contact-probe error sizes [R3-29] | Probe help text; probe tolerance reuses the air figure as a DP |
| **VTT field validation: none found in any crawl space, attic, basement or mixed-humid climate [R2 not-found].** Swedish attics and crawls validated a different method (cumulative time above a critical RH) [R2b-24, R2b-25]. Dry, tropical and southern-hemisphere validation: not searched | README climate map |
| Timber-frame and manufactured-home f values; ceiling surfaces under attics: not searched | Preset texts; README |
| Representativeness of weather-service outdoor temperatures: NIR (O-53) | OUTDOOR_WEATHER_SERVICE; Outdoor data status (`source_kind`); README |
| Over-ice saturation prefactor and valid range (P2): NIR (O-30, release-blocking) | Not shipped with an NIR label; verified before release |
| Frequency of To below −45 °C or surfaces above 60 °C: NIR (O-56) | README note (handled by §5.1 range handling) |
| Operative vs air temperature in f [R2b-28] | README method note |

**README climate evidence map** (binding content; wording per D-21 and the §5 header)

Preamble (exact): "Climate groups below are descriptive. A mapping to other national or Köppen climate classes was not researched. Several searches were aimed at one US climate (mixed-humid); 'not searched' means nobody looked, not that nothing exists."

- **Hot-humid**
  - Found: FL attics and ducts (CZ 2A) [R4b-23, R4b-25]; hot-humid unvented roofs [R4b-27]; Florida lab and simulation AC-humidity work [R4b-16 to R4b-19]; Louisiana raised floors [R5-15]; interior vapour barriers in AC assemblies [R6b-19]; inward vapour drive (simulation) [R9a-03].
  - Thin spots (flagged only): cooled-wall interfaces; subfloors under cooled houses; AC-cooled surfaces; T_g ≥ indoor temperature makes ground-coupled bounds collapse.
  - Mold-model field validation: not searched.
- **US Southeast (NC; climate class not given in research)**
  - Found: crawl field studies [R4a-01 to R4a-09, R3-42 to R3-45]. The vented-vs-closed figures cover one summer (2003) [R4a-06, spot-check].
- **Mixed-humid**
  - Found: Tennessee crawls, one side-by-side pair [R4a-20 to R4a-23].
  - Not found (searched): below-grade wall temperatures; rim temperatures; attic night-sky data; VTT field validation [R2, R3 and R4 not-found].
- **Marine**
  - Found: one wall in a CZ 4C marine climate [R2a-29]; Pacific Northwest vented roofs [R4b-30]; UK homes, air input only [R2a-44]; one Dublin building [R3-16, R3-17]; Belgian dwelling data behind the 0.70 preset [R3-11].
  - Thin spots: calibration may never finish (§5.5.2).
- **Cold / very cold**
  - Found: Swedish attics and crawls, a different method [R2b-24, R2b-25]; Nordic crawl [R4a-45]; Ontario and Minnesota basements [R4a-41, R4a-44, R6b-20]; Ithaca NY sealed crawls [R6b-44]; cold-climate unvented roofs [R4b-29]; Estonian criteria [R2b-38].
  - Expected behaviour: probe-less ground-coupled spaces often show "possible" (§5.4).
  - Very cold sites specifically: not searched. Hours with outdoor air below −45 °C stay valid (§5.1).
  - Note: sensors may run below their rated temperature (§5.6).
- **Dry**
  - Found: hot-dry AC sizing only [R4b-21].
  - Mold data: not searched.
- **Tropical, and any southern-hemisphere site**
  - Not searched in Phase 1. Behaviour is data-derived and hemisphere-neutral by design (§5.2, §5.4).
- **Building types**
  - **Slab-on-grade:** ground-coupled room. INFERRED; slab surface data not found (searched). A whole-house slab home will often show "uncertain" without probes.
  - **Masonry:** presets come from European masonry dwellings.
  - **Timber-frame and manufactured homes:** f data not searched; presets plus a probe.
  - **Raised floor, pier or skirted manufactured home:** crawl type "vented" plus the `room_above` link. INFERRED; R5-15 only. Open pier with nothing enclosed: subfloor underside not covered.
  - **Apartments without an outdoor source:** "uncertain" for exterior-surface rooms unless L ≥ watch.
  - **All homes:** windows and window frames are not covered.

The README is not scanned by G-4 (units) or the season-word check G-3b; it is scanned by G-5 (claims) with the reviewed allowlist (canonical §M). So the 50 °C hold, "one summer (2003)" and similar wording are allowed here.

---

### 5.13 Tests this section requires (pure core)

Every DP used by these tests takes its value, unit, allowed range, decision ID and `why` from the DP register (spec §0.4), through `core/const.py`. The DP values written below are the register defaults; this subsection sets no value or range of its own. A DP still under O-57 (range not chosen; `joist_offset` and `probe_frozen_movement`) fails G-6 until the owner sets its range, so Gate 1 waits for O-57.

**Gates, bracket and units**
- **Gate continuity:** as To approaches Ti from below, |Ts_E − Ti| → 0.
- **E = L** whenever To ≥ Ti and there is no probe.
- **Unit symmetry, absolute:** the same physical inputs in °F, °C, K or a mix give identical Ts, RHs and flags. A T_g entered in °F or K is converted correctly.
- **Unit symmetry, differences:** tolerance, calibration ΔT, regime band, `joist_offset` and `probe_frozen_movement` entered as 1.08 / 18 / 3.6 / 9 / 1.8 °F store as 0.6 / 10 / 2 / 5 / 1 K and display back identically. No offset is applied.
- **Bracket order:** T_cold ≤ Ti always. C is unavailable exactly per §5.3.1. A partial C and a collapsed C are passed to the verdict as None (§5.3.3) and never yield "bounded low".
- **Collapse:** a ground-coupled space with T_g ≥ Ti gives C = L, `collapsed_to_L` (attribute `collapsed`), and a verdict that is never "low".
- **Ground contact not_sure:** a room with ground contact not_sure behaves exactly as below_grade (bracket path, ground-coupled, T_f term always applied).
- **Exterior surface:** `exterior_surface` = not_sure behaves exactly as yes; only no, with ground contact = none (an interior room, §5.7 room terms), gives AIR_ONLY and the medium cap.
- **Ground-coupled rooms (§5.7 room terms; Test S-26, H-36, T3.5):**
  - a slab room (and a below_grade or not_sure room) with `exterior_surface` = yes and no probe has no E in every hour, To < Ti and To ≥ Ti alike: M_E is None, method `bounded` (or unavailable when C is), `band_source` = `bracket`, cap low; no SURFACE_ESTIMATED, no OUTDOOR_NOT_COLDER;
  - in that room, three qualifying `record_surface_reading` calls on different UTC days stay spot checks and create no calibrated f; `spot_preset`, the Calibration options and `calibrated_factor` are not offered;
  - a slab room with `exterior_surface` = no and no probe: bracket path, cap low, no AIR_ONLY;
  - `hidden_interface_cooled_wall` is still raised in To ≥ Ti hours for the slab room with `exterior_surface` = yes (flags below).

**Range handling (V12, V25)**
- To = −50 °C, Ti 20 °C, f 0.70: Ts −1.0 °C; E declines, the hour is not a gap, no INPUT_INVALID.
- Probe = 70 °C: held hour, M unchanged, coverage counted, `out_of_range_hot`.
- Attic air 65 °C: e = None; L and C held; `out_of_range_air`; `data_problem` off.
- Attic air −50 °C: every series declines.
- Ts = −46 °C: decline (V12 changes from paused).
- Outdoor 61 °C or air 91 °C (outside plausibility): INPUT_INVALID, hour paused for the series that need that input.

**Ground reference T_g (V24, V26)**
- Fixed state 21 °C / 50 %, no probe, outdoor missing (partial C), T_g = −3, 8 and 27 °C:
  - −3 and 8: partial C reaches M 4.55 in 30 days; `risk_possible` on with `partial: true`; M_C passed as None; verdict "uncertain".
  - 27: collapse; `risk_possible` off; verdict "uncertain".
- **T_g learning:**
  - 364 valid days gives no T_g.
  - 36 missing days at the trough gives harmonic bias 0.00 K, where the plain mean is biased +0.54 to +2.14 K.
  - A 50-day gap inside 405 days gives no T_g.
  - A southern-hemisphere synthetic year gives the same T_g as its time-shifted northern twin (10.00 °C both).
- **`ground_reference` entity:** state unknown and `source` = `none` before entry or learning; attributes `days_of_data` and `valid_days_in_window` present.
- **NEAR_GRADE_COLDER persistence:** a T/F/T/F daily sequence never raises; T/T/T raises; it stays on through T/T/F (V29).

**Thermal regime (S-21; §5.2)**
- One test per state: `outdoor_colder` (d ≤ −2 K), `similar` (|d| < 2 K), `outdoor_warmer` (d ≥ +2 K), `unknown` (To_24 or Tref_24 None).
- Tref_24 with 17 hours of T_ref → None → `unknown`; with 18 hours → a value.
- Qualifying spaces: only rooms and bathrooms with ground contact = none when any exist; all spaces otherwise.

**Surface method**
- **L-floor scope (V21):**
  - air 20 °C / 90 % against a −2 °C surface: L grows, the surface declines;
  - air 22 °C / 95 % against a 2 °C surface: growth ratio 0.40;
  - zero monotonicity violations on [max(Td, 1 °C), Ti].
- **Crawl C (V28):**
  - joist candidate active only when To_cold is None or ≥ T_crawl;
  - room-above candidate used only when it is below T_crawl;
  - T_crawl 24 °C, T_g 22 °C, To_cold 30 °C gives T_cold 19 °C.
- **`cold_bound_source` (§5.3.1), one case per value** (generic states):
  - exterior room, Ti 20 °C, To 0 °C, To_24 5 °C → `outdoor`;
  - same with To 8 °C, To_24 4 °C → `outdoor_inertia`;
  - below-grade room, Ti 20 °C, T_g 10 °C, To 15 °C, To_24 15 °C → `ground_reference` (T_f 17.5 °C);
  - crawl, T_crawl 24 °C, T_g 22 °C, To_cold 30 °C → `joist_offset` (V28);
  - crawl, T_crawl 24 °C, T_g 22 °C, To_cold 30 °C, Ti_above 18 °C → `room_above`;
  - below-grade room, Ti 20 °C, T_g 27 °C, To_cold ≥ Ti → `room_air` (collapsed);
  - tie: below-grade room, Ti 20 °C, T_g 10 °C, To 0 °C, To_24 0 °C (T_f 10 °C) → `outdoor`.
- **Which Ts the surface entities use (§5.3.2):** probe-only space without a probe and with C computed → surface entities show C's T_cold with method `bounded`; primary `condensation` unavailable; `condensation_possible` follows T_cold with `partial` when C is partial.

**Flags (§5.11)**
- HIDDEN_INTERFACE: raised for `below_grade` type and below_grade / not_sure ground-contact rooms only when `wall_covering` ≠ bare (not_sure counts as covered); never for slab rooms; always for sealed, hybrid and unknown crawls; never for vented crawls.
- `hidden_interface_cooled_wall`: any room or bathroom with `exterior_surface` ≠ no, only in hours with To ≥ Ti; raised also for a slab room with `exterior_surface` = yes (To ≥ Ti), never for a room with `exterior_surface` = no.
- AIR_ONLY: interior room without a fresh probe; never for a ground-coupled room with `exterior_surface` = no.
- OUTDOOR_NOT_COLDER: exterior-surface room without a fresh probe in a To ≥ Ti hour; never for a ground-coupled room with `exterior_surface` = yes.
- SURFACE_ESTIMATED: only when E's method is calibrated or design, so only in an exterior-surface room; never in a ground-coupled room.
- RIM_ESTIMATE: crawl without a fresh probe, only in hours when C (full or partial) is computed.
- NIGHT_SKY: attic without a fresh probe; off with a fresh sheathing probe.
- OUTDOOR_WEATHER_SERVICE: outdoor source is a weather entity and E (calibrated or design) or C used outdoor T this hour; off with a sensor source.
- Every §5.11 en text: ≤ 255 characters, no `{` or `}`, no digit followed by °C or °F.

**Calibration (V19, V27; §5.5.2)**
- One qualifying reading never changes the method; three on different UTC days do.
- Probe route (V19, regenerated from the reference `calibration_update()` in v0.2; O-45):
  - 48 qualifying hours on 7 distinct UTC days → f 0.705, status `updated`;
  - 47 qualifying hours on 7 days → None (status `none`);
  - 48 qualifying hours on only 6 days → None (status `none`);
  - the 9 hours with Ti − To = 5 K must be excluded: skipping that filter gives 0.700, so the test detects it.
  - Expected values come only from re-running the reference.
- Hours with Ti − To < 10 K are excluded. Daytime hours are excluded when `calibration_night_only` is on.
- f outside (0, 1] is rejected with a Repairs issue. f = 1 and cf = 1 are accepted; cf 0.99 is rejected.
- **Persistence:** after a month with no qualifying hours, the stored f is kept (status "kept"). `clear_calibration` removes it.
- Error ranges: 0.64-0.76 / 0.58-0.82 at ΔT 10 K.

**Probe, condensation and fallbacks**
- **Probe frozen (V29, §5.6):** stuck for 30 h while air cycles 3 K → INPUT_FROZEN and fallback. Steady space (air range ≤ 1 K, To absent or steady) → not frozen. Under 24 h → not frozen.
- **Frost:** air 5 °C / 60 %, Ts −2.0 °C → Condensation on with `kind` = `frost`. A dew-only test would be off.
- **Stale probe** falls back with INPUT_STALE and a one-level drop (literal step 3, §5.10). Never 0.0 anywhere.

**Confidence (§5.10)**
- Step 3 parametrized over both `CONFIDENCE_DROP_SET` (literal D-12) and the CR-1 alternative set (Q-2).
- HISTORY_SHORT on at 719 elapsed hours since `first_hour`, off at 720, whatever the number of valid hours.

**Golden values and lint**
- **Golden values:** W1-W5 above (tolerance 0.05 %RH / 0.01 °C), from V21-V28. None are test-site readings.
- **Source checks** use the single CI guard spec (Test T5, canonical §M): G-1 (secret banned-strings list for test-site values; the values are never written in the spec or the repo), G-3 (no month or date-of-year logic in code, D-21), G-3b (no season words in `strings.json` / `translations/`), G-3c (no climate-zone strings in code or translations), G-4 (no digit followed by °C or °F in `strings.json` / `translations/`), G-5 (claim words, and no "mould" in `translations/en.json`), G-6 (no numeric literal outside `core/const.py`).

---

### 5.14 Sign-off items and open items raised by this section

Changes to binding decisions need the owner's sign-off. The ledger's SO numbers are used; the former CR tags are listed as legacy IDs only.

| SO | Register | Legacy | Decision changed | Plain-English reason | Interim in this spec |
|---|---|---|---|---|---|
| SO-1 | O-02 | CR-2 | D-13 "Result limited" | Under "any flag", the binary is on all the time for everyone, and how often it fires depends on climate | RL rule (§5.11.2) |
| SO-2 | O-05 | CR-5 | D-08 out-of-range hours | Very cold and hot-attic climates would lose valid hours every season | §5.1 range handling |
| SO-3 | O-03, O-04, O-06 | CR-3, CR-4 | D-05 crawl C candidates; D-14 `exterior_surface`, `room_above`, `joist_offset`, ground contact Required; raised-floor and skirted under-floor spaces set up as crawl type "vented" (§5.7.5) | Warm-season joists and subfloors sat outside C, and rooms with cold ceilings or floors were treated as interior | Adopted (§5.3.1, §5.7). **If rejected:** the joist and room-above candidates are removed and a probe-less crawl never shows `low, bounded` |
| SO-4 | O-07, O-08 | — | D-04 rule 3 wording and the "±0.5" reason text | Rule 3's third branch can never be reached; a bare accuracy figure conflicts with D-18 | §5.3.3, §5.11.3 |
| SO-5 | O-09 | — | D-13 Condensation on best-available Ts | Probe-only spaces without a probe have no best estimate to test | §5.3.2 |
| SO-6 | O-10 | — | Flag-list and decision-record bundle. Decisions changed: D-02, D-03 (rationale corrected), D-05, D-07, D-12, D-15, D-17, D-19, D-21 (committed-copy redaction) — the same list as HA §7.26 and Test T12 | Adds HISTORY_APPROXIMATE, WARMUP_SKIPPED and OUTDOOR_WEATHER_SERVICE; MATERIAL_CLASS_SUBSTITUTED reserved; D-02 closed and contingency text removed; D-05 context row now cites the HA docs example cf 2.0 = f 0.50 [R3-09, R8a-11]; footer spelling; D-03 "Why L is a floor" rationale corrected: L is not a floor below the dew point or at or below 0 °C, and "at least" rests on surfaces near room air existing (V21); redacted committed D-05 / D-21 rows (HA §7.20) | §5.11, §5.5.1, §5.3 |
| SO-7 | O-11, O-12, O-13 | — | D-11 RestoreSensor (mechanism only) | Instantaneous values must not be restored; the Store is the only persisted source | §5.3.2 note |
| SO-8 | O-01 | CR-1 | (a) D-12 step 3 scoped confidence drop (CR-1). (b) **Approved by the owner (SO-8):** D-12 / D-03 "tolerance feeds confidence" is not implemented (O-01 (b)) | (a) The scoped drop avoids counting history twice. (b) Canonical §C has no rule for how tolerance would lower confidence, inventing one would add an unsourced number, and tolerance already shows as the `low` / `high` attributes (§5.9) | (a) Literal D-12 step 3 (§5.10). (b) Tolerance never changes confidence (§5.9, §5.10). If (b) is rejected, a tolerance rule with its own DP is added to §C (Test T12) |

**Open items cited by this section** (spec §0.3 register; this section cites only register IDs and legacy IDs)

| Register | Legacy | Item | Status |
|---|---|---|---|
| O-07 | Surface O-2 | VERDICT interface for collapsed and partial C; probe-less crawl "bounded low" | OPEN (O-07): behaviour fixed by canonical §B / C-36; D-04 rule 3 wording pending SO-4 |
| O-49 | Surface O-3 | D-06 "90 % day coverage" wording; harmonic fit checked on synthetic years only | OPEN |
| O-21 | Surface O-6 | Confidence cap for a weather-service outdoor source | OPEN; no cap in v1 (DP); OUTDOOR_WEATHER_SERVICE raised instead |
| O-30 | — | P2 over-ice prefactor and range NIR | CLOSED 2026-10-07: WMO-No. 8 (2023) Annex 4.B [WMO8-01, WMO8-02]; labels PROVEN; no NIR left |
| O-36 | — | Whether `data_description` supports the `{threshold}` placeholder (§5.5.2) | CLOSED 2026-10-07: hassfest green; no placeholder used in data_description (docs/maintainers/ha_platform_checks.md) |
| O-40 | — | Number selectors label difference units; stored kelvin shown correctly after a unit-system change (§5.1) | VERIFIED 2026-10-07 by tests (docs/maintainers/ha_platform_checks.md) |
| O-41 | — | Weather entity attribute names and units; whether onboarding adds a weather entity (§5.7.1) | VERIFIED 2026-10-07: `temperature` / `temperature_unit`; onboarding sets up `met` (docs/maintainers/ha_platform_checks.md) |
| O-45 | — | V19 regeneration to the ≥ 48-hour rule | Done in v0.2: the reference keeps only `calibration_update`, and V19 is regenerated (Math V19; `vtt_reference_vectors.json`). The register row still reads OPEN and should be updated to match |
| O-50 | Surface open 12 | How often slab-on-grade homes and probe-less ground-coupled spaces show "uncertain" or "possible" (§5.7.4) | OPEN (validation) |
| O-53 | Surface open 11 | Representativeness of weather-service To (§5.2) | OPEN (NIR) |
| O-54 | Surface open 11 | Mild-climate calibration frequency; size of solar bias on calibrated f (§5.5.2) | OPEN (NIR) |
| O-55 | — | Surface-estimate accuracy is UNMEASURED; no field run in v1 (section header, §5.12) | OPEN (README states it) |
| O-56 | Surface open 11 | Research gaps stated in the README (§5.12) | OPEN, not blocking |
| O-57 | — | Owner: the owner. DP allowed ranges for `JOIST_OFFSET_K` (`joist_offset`) and `PROBE_FROZEN_MOVEMENT_K` (`probe_frozen_movement`) not chosen. Every DP is listed once in the DP register (spec §0.4) with value, unit, allowed range, decision ID and `why`; a DP with no chosen range stays here (header "Where numbers live") | OPEN; blocks G-6 for both `Param`s and therefore Gate 1 ("CI green", Test T9) |
| O-58 | — | One `param_hash` member list (Math §M.13; HA §7.8; Test H-4); PARAMS_CHANGED (§5.11) is raised when that hash changes | RESOLVED-v0.2 |


---

# Part D — Home Assistant integration

## 7. Home Assistant integration: glue, UX and packaging

This section tells the Phase 3 developer exactly how the pure-Python engine (the sections on D-01 to D-12) is wired into Home Assistant (HA), configured, shown, stored, documented and shipped. It adds no physics. Every number here does one of three things:
- cites a research claim ID;
- cites an HA or HACS documentation page or an HA source file;
- is a design parameter (DP) whose reason is given and whose home is `core/const.py` as a DP-labelled `Param` (7.3, canonical §K).

**Revision 3 (v0.2 reconciliation, 2026-10-04).** Revised to the binding reconciliation ledger. Precedence: OWNER_DECISIONS, then the ASHRAE source note (ASH-E-01 to ASH-E-13), then the decision record D-01 to D-21, then the ledger, then section text. Blocks marked **(canonical §X)** are copied verbatim from the ledger's Part 2 and are identical in every section that uses them. Where this section uses the flag catalogue (canonical §A), it points to Surface §5.11 instead of repeating it. Changes to binding decisions are listed for the owner's sign-off as SO-1 to SO-8 (7.26). Open items use the spec-wide register in spec §0.3 (O-01 onward); legacy wording such as "see the open items" is replaced by those IDs.

**Earlier revision (v0.1, after review).** HA source was re-read at `dev` on 2026-10-04 to check the reviewers' findings. Changes made then, and still in force:
- Absolute-temperature attributes are converted to the entity's display unit.
- hassfest-conformant subentry translations, manifest key order and `CONFIG_SCHEMA`.
- Update-listener and reconfigure helpers made compatible.
- The area field was removed.
- Freshness is tracked by the integration itself, so it survives restarts.
- No restored instantaneous values.
- Diagnostics are summary-only by default.
- Each surface entity's Ts is defined per space.
- Ground-contact mapping defined.
- Statistics warm-up is unit-safe.
- Advice grading corrected.

**Validation status (OWNER_DECISIONS).** v1 has no field run and no probes. Validation is the evidence-gate tests, core and HA tests, CI, the VM test kit and a short install smoke test with the owner's OK. Surface estimates are labelled unvalidated in the README (7.19).

**Labels used in this section**
- **PROVEN**: taken directly from a cited research claim, or from a cited HA/HACS document or HA source file read on 2026-10-04.
- **INFERRED**: reasoned from cited material; the reasoning is given.
- **UNMEASURED**: not known.
- **NIR**: "NOT IN RESEARCH. Must be verified from the primary source before build."
- **DP**: design parameter. An engineering choice, not evidence. It lives in `core/const.py` as a `Param` labelled DP, with an allowed range, a decision ID and a `why` string. It is shown to users with that reason, is user-adjustable where stated, and may be tuned by later validation.
- **VERIFY-HA**: an HA platform behaviour this spec relies on that neither a doc page nor a source read proved. Phase 3 confirms it with a test before relying on it. Each one is registered in spec §0.3 (O-32 to O-44 and O-48).

**HA documentation pages and source files used (read 2026-10-04)**

| Ref | Page or file |
|---|---|
| [HA-CF] | Config flow handler, incl. subentry flows and reconfigure: https://developers.home-assistant.io/docs/config_entries_config_flow_handler |
| [HA-OF] | Options flow: https://developers.home-assistant.io/docs/config_entries_options_flow_handler |
| [HA-ENT] | Entity (naming, unique_id, registry properties, attributes): https://developers.home-assistant.io/docs/core/entity |
| [HA-SEN] | Sensor entity (ENUM, TEMPERATURE_DELTA, TIMESTAMP, DURATION, unit conversion, suggested unit): https://developers.home-assistant.io/docs/core/entity/sensor |
| [HA-BIN] | Binary sensor entity: https://developers.home-assistant.io/docs/core/entity/binary-sensor |
| [HA-BTN] | Button entity: https://developers.home-assistant.io/docs/core/entity/button |
| [HA-DEV] | Device registry: https://developers.home-assistant.io/docs/device_registry_index |
| [HA-I18N] | Backend localization: https://developers.home-assistant.io/docs/internationalization/core |
| [HA-REP] | Repairs: https://developers.home-assistant.io/docs/core/platform/repairs |
| [HA-DIAG] | Diagnostics: https://developers.home-assistant.io/docs/core/integration_diagnostics and https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/diagnostics |
| [HA-SVC] | Service actions: https://developers.home-assistant.io/docs/dev_101_services and https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/action-setup |
| [HA-MAN] | Manifest: https://developers.home-assistant.io/docs/creating_integration_manifest |
| [HA-BRAND] | Brand images (local `brand/` from 2026.3): https://developers.home-assistant.io/docs/core/integration/brand_images |
| [HA-REPORTED] | `last_reported` and `state_reported`: https://developers.home-assistant.io/blog/2024/03/20/state_reported_timestamp |
| [HA-QS] | Quality-scale rules used as a checklist (has-entity-name, entity-translations, entity-unique-id, entity-disabled-by-default, reconfiguration-flow, repair-issues, diagnostics, runtime-data, action-setup, exception-translations, icon-translations) |
| [HA-REC] | Recorder user docs (`purge_keep_days` default 10): https://www.home-assistant.io/integrations/recorder |
| [HA-TPL] | Template functions `state_translated` and `state_attr_translated` |
| [HACS-PUB] | HACS publishing and hacs.json keys: https://hacs.xyz/docs/publish/start/ |
| [HACS-INT] | HACS integration repository rules: https://hacs.xyz/docs/publish/integration/ |
| [HA-SRC] | HA core source, raw GitHub (release tags for 7.2; `dev` for the files below) |
| [SRC-CE] | `homeassistant/config_entries.py` (dev): `_async_update_entry` → `_async_save_and_notify` (fires update listeners); `async_add_subentry`, `async_update_subentry`, `async_remove_subentry` (all go through `_async_update_entry`); `async_remove_subentry` → `dev_reg.async_clear_config_subentry` / `ent_reg.async_clear_config_subentry`; `ConfigFlow.async_update_reload_and_abort` logs "has an update listener and should use it for scheduling a reload" (breaks_in_ha_version 2026.12.0); `ConfigSubentryFlow.async_update_reload_and_abort` raises `ValueError("Cannot update and reload entry with update listeners")`; `OptionsFlowWithReload` raises `ValueError` when update listeners exist; `async_update_and_abort` on both flow types |
| [SRC-HF] | `script/hassfest/` (dev): `translations.py` (subentry schema: `entry_type` and `initiate_flow.user` required, `title` removed); `manifest.py` `sort_manifest` ("domain, name, then alphabetical order"); `config_schema.py` (`async_setup` requires `CONFIG_SCHEMA`, `PLATFORM_SCHEMA` or `PLATFORM_SCHEMA_BASE`); `services.py` (a select `translation_key` needs `selector.<key>` in strings); `__main__.py` (these plugins are in `INTEGRATION_PLUGINS`) |
| [SRC-DR] | `homeassistant/helpers/device_registry.py` (dev): `suggested_area` is treated as an area NAME (`area_registry.async_get_or_create(suggested_area)`), applied only when the device is created; `DeviceEntry.suggested_area` deprecated (breaks 2026.9) |
| [SRC-SEN] | `homeassistant/components/sensor/__init__.py` (dev): `unit_of_measurement` (final property). Priority: user-set registry option, then suggested unit (unregistered only), then the legacy conversion of `TEMPERATURE` to the HA unit system. Only the state is converted, not attributes |
| [SRC-REC] | `components/recorder/db_schema.py` (`States.last_reported_ts`; stored as NULL when it equals `last_updated`); `components/recorder/core.py` (when the next state change is written, the previous row's `last_reported_ts` is updated to the old state's `last_reported`); `components/recorder/history/__init__.py` (`state_changes_during_period` selects `last_reported_ts` but returns only rows where the state value changed; `get_significant_states(..., significant_changes_only=False)` returns attribute-only changes too); `components/recorder/statistics.py` (`statistics_during_period(..., units, types)`, `get_metadata` with `statistics_unit_of_measurement`) |
| [SRC-HUM] | `components/humidifier/const.py` (dev): `HumidifierAction` = humidifying / drying / idle / off; `ATTR_ACTION = "action"` |

---

### 7.1 Name, domain and conflict check

**Decision (D-19, binding; OWNER_DECISIONS)**
- Display name: **Directive Labs Hygrisk** (the name at the time of this spec). Name checks: kept in the private record.
- Domain: **`dlabs_hygrisk`**, which matches the shipped `dlabs_thermostat`.
- Repository: **AxiomDev135/mold-watch** (owner decision, O-27 CLOSED); the public repository will be **AxiomDev135/hygrisk** after the D-19 rename.
- US spelling in the domain and in `en` strings. An optional `en-GB` translation may say "mould".

Name checks: kept in the private record.

---

### 7.2 Minimum HA version and the platform features it rests on

| Feature this spec uses | First tag where present | Last tag checked without it | Reference |
|---|---|---|---|
| `State.last_reported` | 2024.4.0 | 2024.3.0 | [HA-REPORTED], core.py |
| Config subentries (`async_get_supported_subentry_types`, `ConfigSubentryFlow`, `_get_reconfigure_subentry`, `async_add_entities(..., config_subentry_id=...)`) | 2025.3.0 | 2025.2.0 | [HA-CF], config_entries.py, entity_platform.py |
| `SensorDeviceClass.TEMPERATURE_DELTA` + `TemperatureDeltaConverter` | 2025.11.0 | 2025.10.0 | [HA-SEN], sensor/const.py, util/unit_conversion.py |
| Local `brand/` images | 2026.3 | earlier versions need the brands repository | [HA-BRAND] |

**Decision (owner, 2026-10-04; O-26 CLOSED): `hacs.json` declares `homeassistant: "2025.11.0"`.**
- The declared minimum is 2025.11.0 (owner decision); it covers subentries (2025.3.0) and TEMPERATURE_DELTA (2025.11.0).
- 2025.3.0 is the hard floor for subentries (D-14). TEMPERATURE_DELTA is what the O-14 amendment would need (7.12).
- `brand/icon.png` is required in the repository (HACS check, G-8). Local brand display is cosmetic below 2026.3, and the README says so (O-44).
- CI runs the HA tests on 2025.11.0 and on the latest release, with matching `pytest-homeassistant-custom-component` pins (Test §T6). If a test cannot run on the minimum, the owner decides whether to raise it.

**Subentry behaviour PROVEN from source [SRC-CE]**
- Adding, updating or removing a subentry fires the entry's update listeners: `async_add_subentry`, `async_update_subentry` and `async_remove_subentry` all call `_async_update_entry`, which calls `_async_save_and_notify`.
- Removing a subentry clears its devices and entities through `dev_reg.async_clear_config_subentry` and `ent_reg.async_clear_config_subentry`.
- Phase 3 still confirms reload, removal and translation behaviour with tests (O-35).

**Fallback structure if subentries fail the Phase 3 tests (D-14; O-35)**
- One config entry per space, plus an optional "site" entry, picked with a config-entry selector.
- Entities and keys stay the same; unique IDs use the space entry ID.

---

### 7.3 Repository layout

**Module layout and where constants live (canonical §K)**
```
custom_components/dlabs_hygrisk/
  __init__.py manifest.json const.py (HA keys only; no numbers) coordinator.py config_flow.py
  entity.py sensor.py binary_sensor.py button.py repairs.py diagnostics.py services.yaml
  icons.json strings.json translations/en.json (generated) brand/icon.png
  core/ __init__.py const.py psychro.py vtt.py series.py aggregate.py freshness.py surface.py
        verdict.py (bands, verdict, confidence) flags.py (codes, kind, conf, RL; no text)
        advice.py solver.py diagnostics.py state.py
script/gen_translations.py (strings.json → en.json; injects DP `why`)  script/gen_sources.py (core/const.py → docs/sources.md)
tools/replay.py   scripts/check_guards.py
docs/ DECISION_RECORD.md EVIDENCE_LOG.md sources.md (generated) examples/ validation_template.md
```
- `core/const.py`: every number as a `Param` (value, unit, claims, source, edition, locator, label ∈ {PROVEN, INFERRED, UNMEASURED, NIR, DP}, why). DPs also carry an allowed range and a decision ID.
- Flow validators and help text read from it.
- **G-6:** no numeric literal anywhere under `custom_components/dlabs_hygrisk/` outside `core/const.py`, except 0, 1, 100 and indices.
- Any `NIR` label fails the release.
- Core imports only the standard library and never reads the clock.

**Glue module roles (this section)**
- `__init__.py`: `CONFIG_SCHEMA`; `async_setup` registers actions; `async_setup_entry` / unload / `async_remove_entry`; migrate.
- `config_flow.py`: site flow, space subentry flow, site options flow, reconfigure.
- `const.py` (integration level): HA keys only (DOMAIN, CONF_* names, platform list); no numbers.
- `coordinator.py`: per-site runner: listeners, input tracker, heartbeat, lock, hour close, Store I/O, backfill.
- `entity.py`: base entity: has_entity_name, device_info, unique_id helper, display-unit conversion of absolute-temperature attributes.
- `repairs.py`: Repairs fix flows (`store_unreadable`, `confirm_reset`, entity pickers).
- `core/freshness.py`: input-tracker logic (last value change, last report seen; D-10) and the probe-frozen rule (canonical §F).
- `core/flags.py`: codes, kind, confidence membership and RL membership only; all text lives in `strings.json`.

**Repository files outside §K**
- Root: `hacs.json`, `README.md`, `CHANGELOG.md`, `LICENSE` (Apache-2.0), `NOTICE` (7.22), `CLAUDE.md`, `SPEC_v0.2.md` (the committed, redacted copy of this spec; 7.20), `pyproject.toml` (pytest + ruff config; no runtime dependencies), `.ci/text_allowlist.txt` (G-5 reviewed exceptions).
- `tests/core/`, `tests/ha/`.
- `docs/`:
  - `DECISION_RECORD.md`;
  - `EVIDENCE_LOG.md`: the claim log, including the text-only ASH-E and TW08 source notes. The ASHRAE PDF and images of it are never committed (OWNER_DECISIONS);
  - `sources.md`: generated from `core/const.py`;
  - `examples/`: the ONLY place a real site may appear (7.20);
  - `validation_template.md`.
- `.github/workflows/`: as Test §T6 defines them (`validate.yml` with hassfest and the HACS action, `tests.yml`, `guards-private.yml`, `nightly.yml`, `release.yml`). The static guards are the single guard spec in Test §T5 (canonical §M); this section has no separate guard workflow.

**Rules**
- **Pure core.** G-7 fails CI if any file under `core/` imports `homeassistant`.
- **Integration-level `const.py`** holds HA keys only.
- **`core/const.py` (DP-labelled Params)** holds every number, physics constant or engineering choice. Every DP, with its value, unit, allowed range, decision ID and `why`, is listed once in the **DP register (spec §0.4)**; `core/const.py` implements that register, and this section does not keep its own list.
  - DPs this section uses (names only; values, ranges and decision IDs in the register): name length; stale limits; frozen limit; `probe_frozen_movement`; tolerance; RH offset; the 30-min hour validity; the 60 s heartbeat; the calibration rules (canonical §P); T_g learning (365 / 405 days, 22-hour day); `joist_offset`; the regime "similar" band; the plausibility ranges (canonical §E); `CONFIDENCE_DROP_SET` (canonical §C); the 31-value diagnostics limit (7.18).
  - The ranges stated in 7.6 and 7.8 (name length 1-50; stale limits 0.25-24 h; frozen limit 1-168 h; tolerance 0-20 %RH / 0-5 K; RH offset ±20 %RH) are this section's proposed register entries. The register is authoritative where they differ.
  - A DP whose allowed range is not yet chosen is listed in the register under **O-57** (owner: the owner; DP allowed ranges for `JOIST_OFFSET_K` / `joist_offset` and `PROBE_FROZEN_MOVEMENT_K` / `probe_frozen_movement` not chosen), which blocks G-6 for that `Param` and therefore Gate 1 ("CI green", Test T9). Phase 3 never invents a range (CLAUDE.md §2.1: stop and open an issue).
  - Flow validators read their ranges from `core/const.py`.
  - `script/gen_translations.py` copies each DP's `why` into the matching `data_description` help text.
  - A test checks that the help text and `core/const.py` agree, so every default shows its reasoning (guardrail; INFERRED design).
- **Translation files (`strings.json` is the source; C-32)**
  - `strings.json` is the single hand-edited source. `translations/en.json` is generated from it by `script/gen_translations.py`.
  - Neither file contains **`[%key:...%]` references**. HA loads `translations/en.json` directly for custom integrations, and only core's build resolves references (INFERRED).
  - A test checks that `en.json` equals the expanded `strings.json`.
  - hassfest behaviour with this pair on a custom integration, and whether `data_description` supports placeholders, are O-36.

---

### 7.4 `manifest.json` and `hacs.json`

**`custom_components/dlabs_hygrisk/manifest.json`**

Key order: domain, name, then alphabetical. hassfest `sort_manifest` errors otherwise [SRC-HF].

```json
{
  "domain": "dlabs_hygrisk",
  "name": "Directive Labs Hygrisk",
  "after_dependencies": ["recorder"],
  "codeowners": ["@<codeowners-handle>"],
  "config_flow": true,
  "dependencies": [],
  "documentation": "https://github.com/AxiomDev135/hygrisk#readme",
  "integration_type": "service",
  "iot_class": "calculated",
  "issue_tracker": "https://github.com/AxiomDev135/hygrisk/issues",
  "requirements": [],
  "version": "0.1.0"
}
```

| Field | Value and reason | Label |
|---|---|---|
| Key order | domain, name, then alphabetical [SRC-HF manifest.py] | PROVEN |
| `version` | Required for custom integrations; SemVer [HA-MAN] | PROVEN |
| `domain`, `name`, `documentation`, `issue_tracker`, `codeowners`, `version` | Required by HACS [HACS-INT] | PROVEN |
| `documentation`, `issue_tracker` | The owner-decided repository AxiomDev135/mold-watch (O-27 CLOSED) | Owner decision |
| `integration_type: service` | One site entry provides one calculation service; per-space devices are logical. Core `mold_indicator` uses `helper` (single-entity helpers) [HA-MAN] | INFERRED |
| `iot_class: calculated` | [HA-MAN] | PROVEN |
| `after_dependencies: ["recorder"]` | Orders setup after the recorder **if** it is configured, but does not guarantee it is loaded [HA-MAN]. **All recorder use is guarded by `"recorder" in hass.config.components`.** When the recorder is absent, backfill and warm-up are skipped and the missed hours stay paused; DATA_GAPS / HISTORY_BROKEN apply per D-11. | PROVEN (mechanism) / INFERRED (guard) |
| `requirements: []` | `math` only | INFERRED |
| `codeowners` | The owner supplies it (**O-18**). Recommended value: the repository account handle (`@AxiomDev135`), not a personal name (7.20). | Owner value |
| `quality_scale` | Omitted (core-only); rules used as a checklist | INFERRED |

**`hacs.json`**

```json
{
  "name": "Directive Labs Hygrisk",
  "homeassistant": "2025.11.0"
}
```

- **HACS keys:** `name`, `content_in_root`, `zip_release`, `filename`, `hide_default_branch`, `country`, `homeassistant`, `hacs`, `persistent_directory` [HACS-PUB].
- **`render_readme` is dropped**, because it is not in the current list. PROVEN that it is absent.
- **`country` must not be set**, because of community scope (D-21).
- **Also required by HACS:** a repository description, topics, a README, and `brand/icon.png` [HACS-PUB, HACS-INT]. G-8 checks them (Test §T5).
- **Releases:** GitHub releases with SemVer tags [HACS-INT].
- **Topics:** `home-assistant`, `hacs`, `homeassistant-integration`, `mold`, `mould`, `humidity`, `dew-point`. No region terms.

---

### 7.5 Configuration structure

- **One site config entry (D-14).** It holds:
  - the optional outdoor temperature source and optional outdoor RH;
  - the optional T_g, with its unit;
  - the default tolerance;
  - the default freshness limits, including `probe_frozen_movement`.
- **One subentry per space** (type `space`) [HA-CF]. Each space subentry owns one HA device.
- **Multiple site entries are allowed.** They have no config-entry `unique_id`. INFERRED.
- **Versions:** `VERSION = 1`, `MINOR_VERSION = 1`, with `async_migrate_entry` for breaking changes [HA-CF].
- **Runtime objects:** `entry.runtime_data` (typed `HygriskConfigEntry`) [HA-QS runtime-data].
- **`CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)`** in `__init__.py`. It is required because `async_setup` exists (actions are registered there). hassfest `config_schema.py` errors without it [SRC-HF]. PROVEN.

**Reload mechanism (PROVEN from [SRC-CE])**
- **One update listener** (`entry.async_on_unload(entry.add_update_listener(...))`) reloads the entry. Before unloading it flushes the Store.
  - The listener fires for site data and options changes, and for subentry add, update and remove, because all of these go through `_async_update_entry` → `_async_save_and_notify`.
- **Because a listener exists, the reload variants of the flow helpers are forbidden:**
  - Site reconfigure uses `ConfigFlow.async_update_and_abort`. The reload variant logs a deprecation that breaks in 2026.12.0.
  - Space reconfigure uses `ConfigSubentryFlow.async_update_and_abort`. The reload variant raises `ValueError("Cannot update and reload entry with update listeners")`.
  - Options use a plain `OptionsFlow`. `OptionsFlowWithReload` raises `ValueError` when listeners exist.
  - A test asserts that none of these three reload helpers appears in the source.
- **The coordinator never writes entry data, options or subentries at runtime.** Each write would trigger a reload. Learned values (T_g, calibrations, input-tracker times) live in the Store. INFERRED.
- **Subentries have no options flow; they have reconfigure** [HA-CF]. The per-space "options" of D-14 are edited through the space's Reconfigure menu (7.8).

---

### 7.6 Site config flow (first screen)

**Step `user` (single screen).**
- The description shows what the product is and is not (the footer sentence, 7.17), the sentence "If you can already see mold, this estimate does not matter; see the README", the README link and the Terms link (7.21).
- There is no acknowledgement checkbox.

| Field (key) | Selector | Required? | Default and reason | Validation |
|---|---|---|---|---|
| Site name (`name`) | text | Required | Translated default "Hygrisk". It becomes the site device name and entry title. No location words are suggested. | Length range from `core/const.py` (1-50, DP: fits HA device-name display) |
| Outdoor temperature source (`outdoor_temperature`) | entity: `sensor` (device_class `temperature`) or `weather` | Optional | None. Help: "Any outdoor temperature sensor or any weather integration. Needed for cold-surface estimates in rooms with a wall, ceiling or floor facing outdoors or an unheated space. A shaded outdoor sensor on site is better than a weather service if you have one." Without it, exterior-surface rooms with no valid probe show "uncertain" unless band(L) ≥ watch, which gives `at_least` (D-05, D-17; Test V-7). A valid probe overrides this: the verdict is band(E), `measured`, and `low` is possible (Math §M.10 rule 1; Test V-11). | Sensor: unit accepted by `TemperatureConverter` (°C, °F, K) [R8a-05]. Weather: `temperature` and `temperature_unit` attributes present [HA-SRC weather/const.py; O-41]. Error `invalid_temperature_source`. |
| Outdoor humidity (`outdoor_humidity`) | entity: `sensor` device_class `humidity` | Optional | None. If a weather entity is chosen and this is empty, the weather `humidity` attribute is used. Needed only for "outdoor air drier" and "ventilation adding moisture" (D-13, D-16). | Unit `%` [R8a-05]. Error `invalid_humidity_source`. |
| Ground reference (`ground_reference`) + unit (`ground_reference_unit`) | number (step 0.1) + select with `translation_key: temperature_unit` (`celsius` / `fahrenheit` / `kelvin`), the same key as `record_surface_reading` | Optional | Empty. Help: "Your area's long-term annual average air temperature. Your national weather service publishes climate normals for nearby stations. Leave empty to learn it from a year of outdoor data." The unit defaults to the HA unit system (D-06 "any unit"). | Converted to °C; must lie inside the outdoor plausibility range (canonical §E, DP). Error `ground_reference_out_of_range`. |
| Humidity tolerance (`tolerance_rh`) | number, %RH | Optional (prefilled) | ±5 %RH [R8b-10]. Help names the test and its limits (30 % and 70 % RH only). | Range from `core/const.py` (0-20 %RH) |
| Temperature tolerance (`tolerance_t`) | number, shown as a difference in the HA unit system | Optional (prefilled) | ±0.6 °C (±1.08 °F) [R8b-10]. The value shows in the field; the help text does not print it with a unit (G-4). | Range from `core/const.py` (0-5 K); stored in K |

**Entity-field validation in every flow**
- Read the unit from the state's `unit_of_measurement`. If the entity is unavailable, read it from the entity registry.
- If neither is known, accept the entity and let runtime validation and Repairs handle it. INFERRED.
- Reject a known wrong unit. Never coerce.

---

### 7.7 Space subentry flow (one per space)

Opened from the site entry's "Add space" button [HA-CF]. The steps are:

**Step 1 `type` (required, no default)**
- `room`: "Living space: bedroom, living room, office, hallway."
- `bathroom`: "Room with a shower or bath."
- `below_grade`: "Basement or any room with walls partly below ground level."
- `crawl_space`: "The low space under a raised floor. Also use this for a raised-floor or pier home with an enclosed or skirted space under the floor (choose crawl type 'vented')."
- `attic`: "Roof space above the top ceiling."
- `garage`: "Garage or similar unconditioned room attached to or near the home."

There is no default, because a wrong preselection would silently change the model. INFERRED. Raised floors and skirted under-floor spaces map to crawl type vented with the optional `room_above` link (Surface §5.7.5; SO-3, O-04).

**Step 2 `sensors` (all types)**

| Field | Selector | Required? | Notes |
|---|---|---|---|
| Space name (`name`) | text | Required | Used for the device name and the subentry title. Unique within the site (`name_in_use`). |
| Air temperature (`air_temperature`) | entity: `sensor`, device_class `temperature` | Required | Unit check as in 7.6 |
| Air humidity (`air_humidity`) | entity: `sensor`, device_class `humidity` | Required | Unit `%` [R8a-05] |

There is no area field (O-23).
- A device's `suggested_area` is treated as an area **name**, and it applies only when the device is first created [SRC-DR]. An area-selector ID would create a junk area, and later changes would do nothing.
- `DeviceEntry.suggested_area` is deprecated.
- Users assign the area on HA's device page. The README says so.

**Step 3 `details` (per type)** (pending SO-3: legacy CR-3 / CR-4 and ground contact Required; O-03, O-04, O-06)

| Type | Field | Choices | Required? | Default and reason |
|---|---|---|---|---|
| room, bathroom | Exterior surface (`exterior_surface`) | yes / no / not_sure | Optional | `not_sure`, treated as **yes** (D-14). This can only add the cold-surface check. INFERRED. Exact en question: "Does any wall, ceiling or floor of this room face outdoors or an unheated space (attic, crawl space, garage, open area under the floor)?" |
| room, bathroom | Ground contact (`ground_contact`) | none / below_grade / slab / not_sure | **Required, with no preselected value** | `not_sure` is allowed and maps to `below_grade` (ground-coupled, the conservative direction: the space cannot show "low" from room air alone, D-04 rule 5). A preselected value would silently decide the model for every room that skips the field. |
| below_grade; room or bathroom with ground contact `below_grade` or `not_sure` | Wall covering (`wall_covering`) | bare / insulated, paneled or plastic-covered / not_sure | Optional | `not_sure`, treated as covered, so HIDDEN_INTERFACE is on (D-16) [R4a-41, R6b-20] |
| crawl_space | Crawl type (`crawl_type`) | sealed / vented / hybrid / unknown (en label "Not sure") | Optional | `unknown` (D-14). The option key is `unknown`; there is no `not_sure` key for this field. Help: raised-floor, pier or skirted under-floor spaces choose `vented`. Sealed, hybrid and unknown get HIDDEN_INTERFACE [R4a-21, R6b-44]; vented, hybrid and unknown can get VENT_ADDING_MOISTURE (Surface §5.11) |
| crawl_space | Room above (`room_above`) | select from this site's `room` and `bathroom` spaces | Optional | None. Adds the room-above candidate to C's cold bound (Surface §5.3.1; SO-3) |
| attic | Attic type (`attic_type`) | vented / unvented / unknown (en label "Not sure") | Optional | `unknown` (D-14). The option key is `unknown`; there is no `not_sure` key for this field. |
| garage | none | | | |

`joist_offset` (crawl_space; a temperature difference; default 5 K [R3-43, DP]) is not asked at creation. It is edited in Space reconfigure → Space details (7.8).

**Ground-contact mapping to the engine (binding; space kinds from canonical §B)**

| D-14 type | Ground contact | path | attic | ground_coupled |
|---|---|---|---|---|
| room, bathroom | none | room | no | no |
| room, bathroom | below_grade, slab, **not_sure** | bracket | no | yes |
| below_grade | – | bracket | no | yes |
| crawl_space | – | bracket | no | yes |
| garage | – | bracket | no | yes |
| attic | – | bracket | yes | no |

- E for every bracket-path space comes from a probe only (D-05). C's cold bound per configuration is Surface §5.3.1. For slab rooms the outdoor-coupled term applies only if `exterior_surface` ≠ no.
- Flags per configuration follow the catalogue (Surface §5.11): GROUND_COUPLED_NO_PROBE without a fresh probe; HIDDEN_INTERFACE for the below_grade type and for below_grade / not_sure ground-contact rooms when `wall_covering` ≠ bare. Slab rooms get no HIDDEN_INTERFACE: covered slabs were not researched (NIR).
- A ground-coupled bathroom keeps the bathroom extras (D-16).

**Step 4 `surface` (when it applies)** (field availability per D-14: optional for any space)

| Applies to | Field | Selector | Required? | Default and reason |
|---|---|---|---|---|
| room, bathroom with `exterior_surface` yes / not_sure **and ground contact = none** (ground-coupled rooms have E from a probe only, D-05; Surface §5.5) | Spot to watch (`spot_preset`) | "Open exterior wall" (f = 0.70) / "Hidden spot (behind furniture, in a closet, in a corner)" (f = 0.50) | Optional | "Open exterior wall" preselected (D-05). Option labels and help: the exact en texts in Surface §5.5.1 [R3-11, R2b-33, R3-16, R3-17]. |
| all types | Surface temperature probe (`probe`) | entity: `sensor`, temperature | Optional | Recommended spots per type: Surface §5.6. Room: coldest exterior-wall spot. Below-grade or slab: mid-height on the below-grade wall, or on the slab. Crawl: rim (band) joist or sill [R4a-27]. Attic: underside of the roof sheathing, least sunny slope, near the ridge [R4b-27, R4b-30]. Garage: slab or coldest wall. |
| all types | Duct surface probe (`duct_probe`) | entity: `sensor`, temperature | Optional | Duct condensation diagnostic [R4b-23] |
| all types | Wood moisture sensor (`wood_mc`) | entity: `sensor`, unit `%` | Optional | Reference lines only (D-16). Enables `wood_mc_measured` (7.11.2) |
| all types | Equipment entity (`equipment_entity`), or the checkbox "sensor is near heat-producing equipment" (`near_equipment`) | entity: `binary_sensor`, `switch`, `fan`, `input_boolean`, `humidifier`, `climate` / checkbox | Optional | Enables EQUIPMENT_HEAT (qualitative [R7-17]; size of bias NIR). "Running" is defined below. |
| bathroom only | Reference room (`reference_space`) | select from this site's above-grade `room` spaces | Optional | Dew-point rise vs reference (no threshold) [R4b-10 weak] |

**When equipment counts as "running" (INFERRED; per-domain behaviour VERIFY-HA, O-38)**
- `binary_sensor`, `switch`, `fan`, `input_boolean`: state `on`.
- `humidifier` (HA's domain for dehumidifiers): the `action` attribute is `drying` or `humidifying` [SRC-HUM]. If the attribute is absent, state `on`.
- `climate`: `hvac_action` is present and not `off` or `idle`. If it is absent, the state is not `off`.
- An equipment entity that is unavailable counts as "possibly running", so the flag stays on (the conservative direction).
- EQUIPMENT_HEAT drives `result_limited` only when raised by the linked entity (running or unavailable), not for the checkbox alone (canonical §D).

**Step 5 `material`**

| Field | Choices | Default and "Why this default?" text |
|---|---|---|
| Surface material class (`material_class`; selector option keys `very_sensitive` / `sensitive` / `medium_resistant` / `resistant`) | Very sensitive: "untreated wood" / Sensitive: "planed wood, paper-coated products, wood-based boards" / Medium resistant: "cement- or plastic-based materials, mineral fibers" / Resistant: "glass and metal products, materials with efficient protective compound treatments" [R2a-22, ASH-E-12] | crawl_space and attic: **Very sensitive**, "untreated framing [R2a-22]; pine sapwood tested as very sensitive [R5-24]". All others: **Sensitive**, "paper-faced and wood-based boards [R2a-22]; interior drywall itself was never tested [R5-19]". The Medium resistant help says: "Use for clean, bare concrete. Tile is placed here by inference (D-07), not by the standard's table." (tile INFERRED). Resistant is user-selectable; it is never a default (D-07 defaults unchanged). All four classes ship: the D-02 equation gate is closed [ASH-E-03 to ASH-E-11] (OWNER_DECISIONS). |
| Dusty or soiled surfaces (`soiled`) | checkbox | Off. When on, MR is treated as S [R5-34, R1-33] (D-07, INFERRED) |

**Completion**
- `async_create_entry(title=name, data=...)` [HA-CF].
- No subentry `unique_id`; name uniqueness is checked in the form.

---

### 7.8 Site options flow and space reconfigure

**Site: Options** (plain `OptionsFlow`, step `init`, `add_suggested_values_to_schema`) [HA-OF]. Saving fires the update listener, which reloads the entry (7.5).

| Option | Default | Range / choices | Source |
|---|---|---|---|
| Stale limit, indoor sensors and probes (Freshness) | 2 h | from `core/const.py` (0.25-24 h) | DP (D-10). "Some sensors report only once an hour when values are steady [R7-07]; 2 h allows one missed report." The stale reason text points to this option (O-22). |
| Stale limit, outdoor and weather (Freshness) | 3 h | from `core/const.py` (0.25-24 h) | DP (D-10). Weather sources often refresh hourly or more slowly (INFERRED) |
| Frozen limit (Freshness) | 24 h | from `core/const.py` (1-168 h) | DP (D-10) |
| Probe-frozen movement (`probe_frozen_movement`) (Freshness) | 1 K (1.8 °F), a temperature difference | from `core/const.py` (range in the DP register, spec §0.4; O-57 until chosen) | DP. The surroundings must have moved by more than this for a non-changing probe to count as frozen (canonical §F; Surface §5.6) |
| Warm-up from long-term statistics at first setup | Off | on / off | D-11. "Approximate. Averaging humidity from hourly statistics introduces an error whose size is not known." (NIR). Warm-up hours raise HISTORY_APPROXIMATE (7.15) |
| Air-humidity reference shown as an attribute | None | none / four references (labels below) | D-15 |
| Detailed diagnostics | Off | on / off | 7.18 (warning text there) |
| Default tolerances | as 7.6 | as 7.6 | [R8b-10] |

**Reference labels** (in `selector.agency_reference.options`; each names its jurisdiction, D-15; agency names are allowed only under these keys, G-5; the `ashrae_pd` label is on the G-4 allowlist)
- `us_epa`: "US EPA (United States federal guidance): indoor air RH below 60 %, ideally 30-50 %" [R6a-01]
- `us_cdc`: "US CDC (United States federal guidance): indoor air RH 50 % or lower" [R6a-03]
- `nyc`: "New York City (municipal guidance): indoor air RH below 65 %" [R6a-05]
- `ashrae_pd`: "ASHRAE position document (US-based professional body): indoor dew point 15 °C / 60 °F" [R6a-06, R9b-08]

The help text adds: "These are AIR humidity guidance values, not surface or mold thresholds. Equivalents in other countries were not researched."

**Site: Reconfigure** (`async_step_reconfigure`, finishing with `async_update_and_abort`) [HA-CF, SRC-CE]
- Changes the outdoor source, the outdoor humidity and the ground reference (with its unit; validation as 7.6).
- The update listener reloads the entry. A change of the outdoor temperature source or of the entered ground reference changes `param_hash` for every space that uses it, and PARAMS_CHANGED is raised there (D-11). A change of outdoor humidity alone does not (it is not a `param_hash` member; list below).

**Space: Reconfigure** (subentry `async_step_reconfigure`, `_get_reconfigure_subentry()`, finishing with `ConfigSubentryFlow.async_update_and_abort`) [HA-CF, SRC-CE]. It opens this menu:

| Menu item | Fields |
|---|---|
| Sensors | Air temperature, air humidity, name. A name change updates the subentry title and the device name. Entity IDs do not change. |
| Space details | The step 3 fields (`exterior_surface`, `ground_contact`, `wall_covering`, `crawl_type`, `room_above`, `attic_type`). For crawl_space also **`joist_offset`** (a temperature difference; default 5 K [R3-43, DP]; ×1.8 for °F; Surface §5.3.1). The space type cannot be changed (delete and re-add). |
| Surface and probes | The step 4 fields |
| Material and decline | Class and the soiled toggle. k3: 0.1 by default [ASH-E-10, R2a-23, R2a-12]; also 0.25, 0.5, 1.0 [R2a-12] and 0.3 "taken from spruce" [R2a-33]. Each label shows its source as a description that names no agency or author (G-5), for example 0.1: "standard default when no test data exist"; 0.3: "taken from spruce". |
| Band scheme | Interior scheme (default), or the non-interior +1 shift for crawl_space, attic and garage only. Off by default; labelled "not in research for these spaces" [R2a-42]. |
| Calibration | User-entered calibrated f (0 < f ≤ 1), or HA mold_indicator cf (≥ 1), converted as f = 1/cf [R3-09]. Outside the range, error `calibration_out_of_range` [R3-04] (INFERRED). **`calibration_night_only`** (default on; sun below the horizon from HA's sun entity; all hours if that entity is absent). **`clear_calibration`** removes the persisted calibrated f and reverts to automatic calibration (D-05). Rules: canonical §P below. Applies to room and bathroom spaces with `exterior_surface` ≠ no **and ground contact = none**; never to ground-coupled surfaces (D-05: E = probe only; Surface §5.5). |
| Sensor accuracy | Tolerance override; RH offset per sensor (range from `core/const.py`, ±20 %RH; applied to readings and clamped 0-100, O-29); last salt-check date; **`air_sensor_rating_min` / `air_sensor_rating_max`** (optional; absolute temperatures in the user's unit; must lie inside the air plausibility range, canonical §E; outside the rating → SENSOR_RANGE with `sensor_range_reason` = `temperature_outside_rating`, Surface §5.6). Salt-check help, under the exact key `config_subentries.space.step.sensor_accuracy.data_description.salt_check_date` (the reconfigure menu item "Sensor accuracy" is subentry step `sensor_accuracy`; field `salt_check_date`; step and field names INFERRED, fixed here so G-4 can allowlist one exact path): NaCl 75.47 % (20 °C) / 75.29 % (25 °C) [R7-22]; MgCl2 33.07 % / 32.78 % [R7-21]; KCl 85.11 % at 20 °C only (the 25 °C value is unconfirmed) [R7-23, spot-check]; "field salt checks need careful equilibration" [R7-15]. The help names no agency (G-5); the source is cited in the README. |
| Freshness | Per-space stale and frozen overrides; empty means the site default |

**`param_hash` members (one definition; Math §M.13 `param_hash` holds it; Test H-4, H-24 and Q-4 test it).** A saved change raises PARAMS_CHANGED and keeps M (D-11) exactly when it changes `param_hash`. Members are the user settings that change a series' M for the same recorded inputs:
- material class and the soiled toggle; k3; model version;
- `spot_preset`; the user-entered calibrated f or cf, including its removal by `clear_calibration`;
- the entered ground reference T_g (site; for every space that uses T_g);
- `exterior_surface`, `ground_contact`, `joist_offset`, `room_above`;
- RH offset per sensor (O-29);
- the linked input entities that feed a series: air temperature, air humidity, probe, and the site outdoor temperature source;
- freshness settings: stale limits, frozen limit and `probe_frozen_movement` (site defaults and per-space overrides).

**Not members** (no PARAMS_CHANGED): an automatic calibration update of f; the learned T_g; tolerance; outdoor humidity; band scheme (it does not change M, and bands are recomputed from M every hour, so the change applies at once and recompute has nothing to apply); name; `wall_covering`, `crawl_type`, `attic_type` (flags only); `calibration_night_only` (affects only future calibrations); `air_sensor_rating_min` / `air_sensor_rating_max`; equipment, duct probe, wood MC and reference-room links (flags and diagnostics only); the warm-up, air-humidity reference and detailed-diagnostics options.

*Section note:* this list is a summary of the single `param_hash` member list in Math §M.13, which is authoritative where wording differs; Test H-4 tests that list (O-58, RESOLVED-v0.2). It replaced the two earlier differing lists (band scheme dropped; T_g entry, `joist_offset`, `room_above`, `exterior_surface`, `ground_contact` and `probe_frozen_movement` added). Which members `recompute_from_history` can re-apply to stored hours is stated under recompute in Math §M.13 (the ring stores `t_cold` and `t_cold_excl_tg`, not each candidate).

**Calibrated f (canonical §P; Surface §5.5.2; one function in the reference)**
- **From a probe:**
  - qualifying hour: valid, Ti − To ≥ 10 K (DP), night only by default (sun below the horizon; all hours if no sun entity);
  - the new f = the median over the 30-day buffer once qualifying hours cover ≥ 7 distinct UTC days AND number ≥ 48 (DPs).
- **Spot readings:** ≥ 3 qualifying readings on different UTC days.
- **Plausibility:** 0 < f ≤ 1. cf ≥ 1 maps to f = 1/cf.
- The persisted f never expires with the buffer. It is replaced by a newer qualifying calibration, a user entry, or `clear_calibration`.

---

### 7.9 Repairs issues

- Created with `ir.async_create_issue`, translated under `issues.<translation_key>`, with `translation_placeholders` [HA-REP].
- Used only for actionable problems [HA-REP].
- Fix flows use `RepairsFlow` from `repairs.py`. Support for fix flows in custom integrations is VERIFY-HA (**O-34**).

| issue_id | When | Severity | Fixable | Fix flow |
|---|---|---|---|---|
| `entity_missing_<subentry_id>_<role>` | A linked entity has no state and no registry entry for longer than the stale limit, after HA has started | ERROR | Yes | Replacement entity picker; `async_update_subentry` (the listener then reloads) |
| `invalid_unit_<subentry_id>_<role>` | A linked entity's unit has been unusable for longer than the stale limit | ERROR | Yes | Same picker. "Humidity must be in %; temperature must be °C, °F or K." |
| `outdoor_missing_<entry_id>` / `outdoor_invalid_unit_<entry_id>` | Same, for the site outdoor source | ERROR | Yes | Picker, or "remove outdoor source" |
| `calibration_implausible_<subentry_id>` | A derived calibrated f falls outside 0 < f ≤ 1 and is not used (Surface §5.5.2) | WARNING | No | Cleared by the next accepted calibration, a user entry or `clear_calibration` |
| `store_unreadable_<entry_id>` | The Store could not be loaded or migrated, or is from a newer schema version (7.15, canonical §H) | ERROR | Yes | "Start again from zero" (exact text in 7.15). The file is kept until the user confirms; nothing steps meanwhile |
| `confirm_reset_<subentry_id>` | The space's Reset index button was pressed (7.16, canonical §I) | WARNING | Yes | "Reset the mold index for this space to zero? Accumulated risk is discarded." Resets only on confirm |

- Issues are deleted when the condition clears, when their fix flow completes, and when the entry is removed.
- The stale limit is the grace period for the entity and unit issues. `data_problem` reports the fault immediately. INFERRED.

---

### 7.10 Devices and unique IDs

**Devices** [HA-DEV]
- **Site device**
  - identifiers `{(DOMAIN, entry_id)}`; name = site name;
  - `entry_type = DeviceEntryType.SERVICE`; manufacturer "Directive Labs"; model "Hygrisk site";
  - `sw_version` = integration version.
- **Space device per subentry**
  - identifiers `{(DOMAIN, subentry_id)}`; name = space name;
  - `entry_type SERVICE`; manufacturer "Directive Labs";
  - `model` = English type label; `model_id` = type key;
  - `sw_version`; `via_device` = site device.
  - **No `suggested_area`** (7.7).
  - Entities are added with `async_add_entities(..., config_subentry_id=subentry_id)`.
- **Subentry removal** clears its devices and entities (PROVEN [SRC-CE]). The coordinator drops that space's Store section on the reload that follows. A crawl whose `room_above` pointed at the removed space loses the link (the room-above candidate is simply absent).

**Unique IDs** [HA-ENT]
- Space entities use `f"{subentry_id}_{key}"`. Site entities use `f"{entry_id}_{key}"`.
- Keys never change. Renaming one needs an entity-registry migration.
- No entity_id is ever built, guessed or stored.

**Naming** [HA-ENT, HA-I18N]
- `_attr_has_entity_name = True` and `translation_key = key`. Names live under `entity.<platform>.<key>.name`.
- The friendly name is "<space name> <entity name>".
- Icons are set per key and enum state in `icons.json`.

---

### 7.11 Entity model

**Notation**
- **Applies:** R = room, B = bathroom, G = below_grade, CS = crawl_space, A = attic, GA = garage.
- **GC** = any ground-coupled space: G, and R or B with ground contact below_grade, slab or not_sure (canonical §B kind table).
- **Probe-only spaces** = GC, CS, A and GA (D-05: E is "probe only").
- **C-capable spaces** = every space except an R or B with `exterior_surface` = no and ground contact none (there E = L and no C exists).
- **Enum sensors** have device_class ENUM, `options`, and no state class or unit [HA-SEN]. All enum states and attribute values are snake_case keys.

**Update rhythm**
- Model outputs update once per closed UTC hour (D-09).
- Availability, `data_problem`, `result_limited` and `advice` also update at the 60 s heartbeat. INFERRED.

#### 7.11.0 Which Ts the surface entities use; condensation availability (canonical §L; replaces the v0.1 table)

| Situation this hour | Ts for `surface_temperature`, `surface_humidity`, `dew_point_margin` | `method` | `condensation` (primary) | `condensation_possible` |
|---|---|---|---|---|
| E available (probe; calibrated; design; room_air in an interior room or an exterior-surface room with To ≥ Ti) | E's Ts | measured / calibrated / design / room_air | On when Ts ≤ Td (Ts > 0 °C) or Ts ≤ frost point (Ts ≤ 0 °C); `kind` dew/frost | On C's T_cold where C is computed; otherwise unavailable |
| Probe-only space (ground-coupled, crawl, attic, garage) without a fresh probe, and C computed (full or partial) | C's T_cold | bounded; attribute `partial` | **Unavailable** (no best estimate exists) | On T_cold ≤ Td (or frost point); attribute `partial` |
| E and C both unavailable (exterior-surface room without valid outdoor; probe-only space with T_g missing, or attic without outdoor, and no probe) | none | — | Unavailable | Unavailable |

- `risk_possible`: on when band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed). Attribute `partial`. Unavailable when C is paused.
- The verdict ignores partial and collapsed C (§B).
- V24 is the partial (outdoor-missing) case.

*Section notes (not part of the canonical block)*
- **Why (INFERRED).** A room-air Ts in a probe-only space would show "no condensation" and a positive margin while the rim, slab or sheathing is at or below the dew point. That would understate risk, against D-04 rules 4 and 5. With `bounded`, a negative margin reads as "possible", not "happening"; the `method` = `bounded` attribute text says so (7.17). Showing T_cold, not C's growth-maximising candidate, is a display choice: the coldest surface is where condensation would form first.
- The primary Condensation binary being unavailable where no best estimate exists departs from D-13's "Condensation on best-available Ts ≤ Td": sign-off item **SO-5** (O-09).
- The frost test uses the over-ice formula P2, whose prefactor and valid range are NIR. **O-30 is release-blocking**: any `NIR` label in `core/const.py` fails the release, so P2 must be verified from WMO-No. 8 Annex 4.B before release (Surface §5.1).

#### 7.11.1 Primary entities (per space, enabled, no entity category unless stated)

| Key | Platform | Name (en) | Class / unit / state class | Applies | State and attributes | Unavailable when |
|---|---|---|---|---|---|---|
| `mold_risk` | sensor | Mold risk | ENUM `low`, `watch`, `elevated`, `high`, `uncertain` | all | Verdict (D-04; canonical §B, §J). Attributes: `qualifier` (`at_least` / `bounded` / none); `band_source` (`measured` / `calibrated` / `design` / `room_air` / `bracket`); `reason` (§J keys); `reason_codes` (keys of all active codes). No `model_error` attribute. | Air T or RH invalid for the current hour (D-17) or the Store is unreadable / newer-version (7.15, canonical §H) |
| `mold_index` | sensor | Mold index | no class / no unit / MEASUREMENT; precision 2 | all | Series rule of canonical §B: E's M when M_E is not None (`series` = `estimate`), otherwise L's M (`series` = `room_air`). Attributes: `series`, `model_uncertainty` (`authors_lab_estimate`, §A2), `material_class`, `decline_coefficient`, `hours_by_method` (keys {measured, calibrated, design, room_air}), `approximate_hours` (warm-up hours, counted separately), `history_start` (timestamp; HISTORY_SHORT detail) | Air invalid (D-11) or the Store is unreadable / newer-version (7.15, canonical §H) |
| `index_room_air` | sensor | Mold index, room-air bound | as above | all | Series L | Air inputs invalid or the Store is unreadable / newer-version (7.15, canonical §H) |
| `index_cautious` | sensor | Mold index, cautious | as above | C-capable spaces; **EntityCategory.DIAGNOSTIC for attics** (D-05: attic C "is shown as a diagnostic"; O-24) | Series C, shown for full, partial and collapsed hours. Attributes: `cold_bound_source` ∈ {`outdoor`, `outdoor_inertia`, `ground_reference`, `joist_offset`, `room_above`, `room_air`}; `partial`; `collapsed`. The crawl outdoor-coupled term reports `outdoor` / `outdoor_inertia` | In hours when C is paused or the Store is unreadable / newer-version (7.15, canonical §H) |
| `critical_surface_temperature` | sensor | Critical surface temperature | TEMPERATURE / native °C / MEASUREMENT | all | The surface temperature at which this material's RHcrit is reached at the current air dew point, solved iteratively [R2a-04, R2a-20]. Attributes `low`, `high` (tolerance band by corner propagation [R7-42]) **and `unit`**, in the entity's display unit (7.12). **State unknown (None) when the solver returns None**, with attribute `reason` ∈ {`no_growth_temperature`, `out_of_range`, `input_invalid`} (texts §A2; routine in cold weather, V13) | Air inputs invalid only |
| `surface_humidity` | sensor | Surface relative humidity | **no device_class** / `%` / MEASUREMENT | all | Per 7.11.0. Attributes `low`, `high` (%), `method`, `partial`. No humidity class keeps surface RH apart from air RH [R8b-14] (INFERRED). | No Ts per 7.11.0 |
| `surface_temperature` | sensor | Surface temperature used | TEMPERATURE / °C / MEASUREMENT | all | Per 7.11.0. Attributes `method`, `partial` | No Ts per 7.11.0 |
| `dew_point` | sensor | Air dew point | TEMPERATURE / °C / MEASUREMENT | all | Hourly, from time-weighted vapour pressure (D-09). Attributes `low`, `high`, `unit` in the display unit (7.12). State unknown in `out_of_range_air` hours (canonical §E) | Air inputs invalid |
| `dew_point_margin` | sensor | Dew-point margin | temperature difference (7.12) / MEASUREMENT | all | Ts per 7.11.0 minus Td. Attributes `method`, `partial`. With `method` `bounded`, a negative value means "possible". | No Ts per 7.11.0 |
| `condensation` | binary_sensor | Condensation | MOISTURE | all | Per 7.11.0. Attribute `kind` ∈ {`dew`, `frost`} | Per 7.11.0 |
| `risk_elevated` | binary_sensor | Mold risk elevated | PROBLEM | all | On when the verdict is `elevated` or `high` | as `mold_risk` (air invalid or the Store is unreadable / newer-version (7.15, canonical §H)) |
| `risk_possible` | binary_sensor | Mold risk possible | PROBLEM | C-capable spaces | Per 7.11.0: on when band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed). Attribute `partial` | When C is paused or the Store is unreadable / newer-version (7.15, canonical §H) |
| `confidence` | sensor | Confidence | ENUM `high`, `medium`, `low`, `none` | all | Surface §5.10 is the single definition (canonical §C; interim step 3 = the literal D-12 set; SO-8, O-01). Attribute `reason` | Never (`none` only when the risk entities are unavailable) |
| `data_problem` | binary_sensor | Data problem | PROBLEM | all | On when any configured input role is INPUT_STALE, INPUT_FROZEN or INPUT_INVALID, or a linked entity is missing (Repairs). **Never on for OUT_OF_RANGE or SENSOR_RANGE.** Attributes `inputs` (role keys) and `codes` | Never |
| `result_limited` | binary_sensor | Result limited | PROBLEM | all | Canonical §D below (pending SO-1). Attributes `flags`, `limiting_flags`; flag detail attributes `sensor_range_reason` (SENSOR_RANGE) and `equipment_source` (EQUIPMENT_HEAT) while those codes are active, absent otherwise. `result_limited` is the single host entity for both (Surface §5.11 "Detail attributes"; Test Q-7, H-26) | Never |
| `advice` | sensor | Advice | ENUM (7.17 keys) | all | Top key. Attributes `advice_2`, `advice_3`, `footer` (`footer_disclaimer`), `evidence_grade` | Never |

**Verdict glue contract (canonical §B; Math §M.7 / §M.10; Surface §5.3.3)**

**Inputs to `verdict()` each closed hour**
- **M_L:** L's M if air was valid this hour; else None → `unavailable`.
- **M_E:** E's M only if E had a valid method this hour (it stepped growth, decline or held under measured / calibrated / design / room_air). Otherwise **None**. A stored M from earlier hours is never passed.
- **probe_valid:** a fresh, unfrozen, plausible probe this hour.
- **M_C:** C's M only if C was computed this hour from a FULL cold bound and was not collapsed. Otherwise **None**. That covers unavailable, partial or `collapsed_to_L`, in every space kind.
- **e_method:** E's method this hour.

**Space kinds**

| D-14 type | Ground contact | path | attic | ground_coupled |
|---|---|---|---|---|
| room, bathroom | none | room | no | no |
| room, bathroom | below_grade, slab, **not_sure** | bracket | no | yes |
| below_grade | – | bracket | no | yes |
| crawl_space | – | bracket | no | yes |
| garage | – | bracket | no | yes |
| attic | – | bracket | yes | no |

**Verdict:** Math §M.10 code with the unreachable `elif bC == "low" and not kind.attic` branch removed (C-36). Rules 4 and 5 are unchanged.

**`mold_index` state**
- E's M when M_E is not None; attribute `series` = `estimate`.
- Otherwise L's M; attribute `series` = `room_air`.
- Unavailable when air is invalid.
- `index_room_air` = L.
- `index_cautious` = C (shown for full, partial and collapsed hours, with attributes `partial` and `collapsed`). It is unavailable in hours when C is paused.

**`band_source`:** `measured` / `calibrated` / `design` / `room_air` / `bracket`.

*Section notes (not part of the canonical block)*
- D-04 rule 3 is reworded (pending **SO-4**, O-07): "if band(L) = band(C), report that band, with qualifier `bounded` when that band is low; else if band(L) ≥ watch, report band(L) with `at_least`; else `uncertain`."
- `band_source` (which series the band came from) and `surface_method` (which Ts the surface entities use: measured / calibrated / design / room_air / bounded, D-12) are different concepts.
- Effect during an outdoor outage in an exterior-surface room with no valid probe: M_E is None, so the verdict is "uncertain" unless band(L) ≥ watch (D-17; Test V-7). With a valid probe the verdict is band(E), `measured` (Math §M.10 rule 1; Test V-11). Without a probe this holds even though E's stored M is kept and shown nowhere as current.

**result_limited rule (canonical §D; CR-2; pending SO-1)**
- `result_limited` is ON when any active code is in **RL = {NO_OUTDOOR_SOURCE, GROUND_REF_MISSING, EQUIPMENT_HEAT (entity-driven only), INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, DATA_GAPS, HISTORY_BROKEN}**.
- Attributes:
  - `flags`: every active code;
  - `limiting_flags`: active RL codes.
- NEAR_BOUNDARY never counts.
- The entity is never unavailable.
- **If SO-1 is rejected:** the fallback is "ON when any active code except NEAR_BOUNDARY". That too needs a D-13 note.

*Section note:* the literal D-13 rule ("any validity flag") is not the interim rule, because MATERIAL_ASSUMED is always on, which would keep the binary on permanently. Phase 3 entity work on `result_limited` waits for SO-1 (O-02). WARMUP_SKIPPED and the other kind-I codes are listed in `flags` but do not turn the binary on.

#### 7.11.2 Diagnostic entities (per space, `EntityCategory.DIAGNOSTIC`)

| Key | Platform | Name (en) | Class / unit / state class | Applies | Enabled | Source |
|---|---|---|---|---|---|---|
| `surface_method` | sensor | Surface method | ENUM `measured`, `calibrated`, `design`, `room_air`, `bounded` | all | yes | D-12; mapping in Surface §5.10 |
| `condensation_possible` | binary_sensor | Condensation possible | MOISTURE | C-capable spaces | yes | Per 7.11.0: on C's T_cold ≤ Td (or frost point). Attributes `kind` ∈ {`dew`, `frost`}, `partial`. The condensation alert for probe-only spaces |
| `hours_above_critical_cautious` | sensor | Hours above critical, cautious, 30 days | DURATION / h / MEASUREMENT | C-capable spaces | yes | [R2b-25]. Changes only at hour close, when data change |
| `hours_above_critical_estimate` | sensor | Hours above critical, estimate, 30 days | DURATION / h / MEASUREMENT | where E exists | yes | [R2b-25] |
| `mean_surface_humidity_30d` | sensor | 30-day mean surface humidity (superseded design criterion) | none / % / MEASUREMENT | all | **no** | [R2a-16]; criterion (a) of three (spot-check R8b-17) |
| `data_coverage` | sensor | Data coverage, 30 days | none / % / MEASUREMENT | all | yes | D-11. Held hours count as covered (canonical §E) |
| `oldest_input_reported` | sensor | Oldest input last reported | **TIMESTAMP** | all | **no** | The earliest `last_report_seen` among this space's inputs (7.13). It changes only when inputs report. A DURATION that updates with the clock alone would break HA's sensor guidance [HA-SEN, reviewer-cited; the page could not be re-fetched in this session; O-43]. |
| `wood_emc` | sensor | Wood moisture estimate (from air) | MOISTURE / % / MEASUREMENT | CS, A | **no** | [R5-02, R5-06]; FPL caveat attribute (D-13: crawl and attic only) |
| `wood_mc_measured` | sensor | Wood moisture (measured) | MOISTURE / % / MEASUREMENT | any space with `wood_mc` | yes | Reference lines (crawl-study labels kept): 15-18 % [R5-14]; 16 / 19 % [R4a-24]; 17 % [R4a-28]; 19 % [R4a-17]; ≤ 20 % decay margin [R5-08]; meter caveats [R5-39, R7-27]. No verdict. |
| `ventilation_adding_moisture` | binary_sensor | Outdoor air adding moisture | none | CS (every crawl type), with outdoor RH | yes | Outdoor Td above crawl air T or above C's T_cold [R4a-09, R4a-18]. The binary evaluates in every crawl type, sealed included; the VENT_ADDING_MOISTURE flag is raised only for vented, hybrid and unknown crawls (Surface §5.7.5: sealed = "no (diagnostic still computed)"). State unknown when outdoor RH is missing or To is outside the Magnus range. Attribute `outdoor_dew_point` in the display unit with `unit` (7.12) |
| `outdoor_air_drier` | binary_sensor | Outdoor air drier | none | all, with outdoor RH | yes | Outdoor Td below indoor Td. A dew-point comparison (INFERRED, psychrometric); the sign of ventilation's effect depends on outdoor moisture [R6a-19] |
| `dew_point_rise` | sensor | Dew-point rise vs reference room | temperature difference (7.12) / MEASUREMENT | B with a reference | yes | No threshold [R4b-10 weak] |
| `duct_condensation` | binary_sensor | Duct condensation | MOISTURE | with a duct probe | yes | Duct probe ≤ Td [R4b-23]. The duct probe follows the probe-frozen rule (canonical §F) |
| `calibrated_factor` | sensor | Calibrated temperature factor | none / MEASUREMENT, 2 decimals | R, B with `exterior_surface` ≠ no and ground contact = none (not GC; D-05) | yes | f = (Ts − To)/(Ti − To) [R3-01, R3-09]. Attributes `ha_calibration_factor` = 1/f, `qualifying_hours`, `qualifying_days`, `last_calibrated`, `route`, `night_only` (Surface §5.5.2) |
| `model_version` | sensor | Model version | none | all | **no** | Attribute `parameter_hash` |
| `reset_index` | button | Reset mold index | none; **EntityCategory.CONFIG** | all | **no** | D-13. Pressing it raises the `confirm_reset` Repairs issue; the index resets all series only on confirm (7.16, canonical §I) |

#### 7.11.3 Site device entities

| Key | Platform | Name | Class | Category | Notes |
|---|---|---|---|---|---|
| `ground_reference` | sensor | Ground reference temperature | TEMPERATURE / °C / MEASUREMENT | Diag | **Always available.** State: the T_g in use, or unknown (None) while `source` = `none`. Attributes: `source` ∈ {`entered`, `learned`, `none`}; `days_of_data` (valid daily means held); `valid_days_in_window` (valid days in the latest 405-day window). Learning: ≥ 365 valid daily means within the latest 405 days (D-06; DPs; Surface §5.4). There is no `coverage` attribute. |
| `thermal_regime` | sensor | Thermal regime | ENUM `outdoor_colder`, `similar`, `outdoor_warmer`, `unknown` | none | Canonical §G below. Display only; gates nothing. |
| `outdoor_status` | sensor | Outdoor data status | ENUM `ok`, `stale`, `frozen`, `invalid`, `not_configured` | Diag | Never unavailable. Attributes: `source_kind` ∈ {`sensor`, `weather`}; `unit` (the source's unit); `last_report_seen` (a timestamp, not an age) |

**Thermal regime (canonical §G; site entity; display only; gates nothing)**
- **T_ref(h):** median of the hourly mean Ti of the qualifying spaces with a valid air hour at h.
  - Qualifying = room or bathroom with ground contact = none.
  - If the site has no such space configured, all spaces qualify.
- **Tref_24:** mean of T_ref over the last 24 hours. It needs ≥ 18 hours with a value (reuses the To_24 DP), else None.
- **To_24:** as in Surface §5.1 (≥ 18 valid hours, else None).
- **d = To_24 − Tref_24:**
  - |d| < 2 K → `similar`;
  - d ≤ −2 K → `outdoor_colder`;
  - d ≥ +2 K → `outdoor_warmer`;
  - either one None → `unknown`.
- The 2 K is a DP stored in K and shown ×1.8 for °F.
- The engine gate stays per space and per hour (To < Ti).

#### 7.11.4 Rules for every entity

- **Never 0 for missing data.** Missing means `None` or `available = False`.
- **No truthiness tests** (`if value is None`) [R8a-09].
- **No `int()` truncation** [R8a-04].
- **Attributes are never the only observable.** They hold static or hourly context only [HA-ENT].
- **Absolute-temperature attributes are written in the display unit with a `unit` attribute** (7.12).
- **State classes:** MEASUREMENT for numeric sensors; none for enum or timestamp sensors.
- **State length:** every state is ≤ 255 characters [HA-SRC const.py].
- **Startup:** index-type entities are seeded from the Store; instantaneous entities stay unavailable until the first valid hour closes (7.15, canonical §H).

---

### 7.12 Units

| Rule | How | Label |
|---|---|---|
| Every temperature input is converted on every read, from its own unit | `TemperatureConverter.convert(value, unit, °C)`. The unit comes from the state's `unit_of_measurement`, or from the weather `temperature_unit` attribute [R8a-05]. | PROVEN (method) |
| Never `float(state.state)` without its unit | [R8a-22] | PROVEN |
| Humidity must be `%` and within 0-100 | [R8a-05] | PROVEN |
| NaN, ±inf and non-numeric values are invalid | D-08 | DP |
| Absolute temperatures out (state) | Native °C with `device_class TEMPERATURE`. HA converts the **state only** [SRC-SEN]. | PROVEN |
| **Absolute-temperature attributes** (`low`, `high` on `critical_surface_temperature` and `dew_point`; `outdoor_dew_point`; any other °C-valued attribute) | HA does not convert attributes [SRC-SEN]. At every state write, the base entity converts each one with `TemperatureConverter.convert(v, °C, self.unit_of_measurement)`. That is an absolute conversion, not the ×1.8 delta rule. `self.unit_of_measurement` is HA's final property: it already reflects the user's per-entity unit override, else the unit system [SRC-SEN]. The entity also writes `unit` = that unit. For entities without a temperature state (`ventilation_adding_moisture`), the HA unit system's temperature unit is used. On `async_registry_entry_updated` (the user changed the display unit) and on the core config-update event (the unit system changed), the entity rewrites its state. **Test: under US customary, a state of 50 °F has `low`/`high` in °F and `unit` "°F"; with a per-entity override to K, the attributes are in K.** | PROVEN (HA behaviour) / INFERRED (fix) |
| Temperature differences out (`dew_point_margin`, `dew_point_rise`) | **Superseded by the O-14 amendment (adopted by the owner, 2026-10-07; row below).** Former baseline (D-08): no device_class. The value is reported in the HA unit system's temperature unit: ×1.8 for °F, no offset, read from `hass.config.units.temperature_unit` at each write. **Test: 1 °C margin → 1.8 °F, never 33.8 °F.** | PROVEN (arithmetic) |
| Note on the baseline | If the user changes unit systems, this sensor's native unit changes and the recorder flags a statistics unit change. VERIFY-HA (O-39). | INFERRED |
| **Adopted amendment (O-14**, the owner, 2026-10-07; available at the 2025.11.0 floor) | Native °C with `device_class TEMPERATURE_DELTA` and `suggested_unit_of_measurement = hass.config.units.temperature_unit` at first registration [HA-SEN; HA-SRC]. The same test applies. | INFERRED |
| Difference settings in flows (tolerance, `joist_offset`, `probe_frozen_movement`; the calibration ΔT and the regime band are shown in help) | A difference: ×1.8 for °F, stored in K. Defaults 0.6 / 5 / 1 K show as 1.08 / 9 / 1.8 °F. How number selectors label the unit after a unit-system change is VERIFY-HA (O-40) | PROVEN (arithmetic) |
| Absolute settings in flows (T_g entry, `air_sensor_rating_min` / `air_sensor_rating_max`, `record_surface_reading`) | Entered in the user's unit (T_g and the action with an explicit `temperature_unit` select), converted to °C with `TemperatureConverter`, then checked against the role's plausibility range (canonical §E) | PROVEN (method) |
| Long-term statistics warm-up | See 7.15: `units={"temperature": "°C"}` plus a metadata unit check | PROVEN (API) |
| Altitude / pressure | No input. No humidity ratio or enthalpy outputs (D-08) [R7-18, R8a-31] | INFERRED |

---

### 7.13 Freshness, validity and availability

**Why the integration tracks freshness itself (INFERRED; behaviour of individual source integrations VERIFY-HA)**
- `State.last_reported` and `State.last_changed` are reset when HA restarts and the source integration writes its restored or cached state again.
- If those timestamps were trusted, a sensor dead for hours would look fresh after every restart. A restart less than 24 h after the previous one would also defeat the 24 h frozen test.
- A weather entity's `last_updated` moves when any attribute changes (wind, pressure). So it cannot show that the temperature value is stuck. (It still shows that the source is reporting; see rule 1.)

**Input tracker (one per configured input role; logic in `core/freshness.py`)**

| Field | Meaning | Persisted |
|---|---|---|
| `last_value` | The last accepted converted value: °C for temperatures, % for RH; for weather, the converted `temperature` attribute | Yes (Store) |
| `last_value_change` | UTC time `last_value` last changed | Yes |
| `last_report_seen` | UTC time of the latest report accepted as real | Yes |

**Update rules**
1. **On a `state_changed` event** after `EVENT_HOMEASSISTANT_STARTED`:
   - set `last_report_seen` = the event time;
   - if the converted value differs from `last_value`, set `last_value` and `last_value_change`.
   - For weather, only a change in the converted `temperature` attribute counts as a value change. Any update of the weather entity counts as a report.
2. **At each heartbeat:** if `state.last_reported` ≥ the HA-started time and > `last_report_seen`, advance `last_report_seen`. This catches unchanged reports without subscribing to `state_reported`, which is high-volume [HA-REPORTED].
3. **During startup** (before `EVENT_HOMEASSISTANT_STARTED`):
   - state values are read and compared with `last_value`;
   - State timestamps are ignored;
   - the tracker keeps its stored times;
   - a value equal to the stored `last_value` does not reset `last_value_change`.
4. **First setup (no Store)**
   - Seed `last_value_change` from the recorder's last state change for that entity when the recorder is loaded (7.15 guard).
   - Otherwise seed from `State.last_changed`. HISTORY_SHORT is already on at first setup (canonical §N).
5. **Residual limitation (stated in the README):** a source that rewrites its cached value after HA has started will count as one report. It does not reset the frozen timer unless the value differs.

**Per-read rules (measurement reads only)** (D-10)

| Check | Rule | Default | Source |
|---|---|---|---|
| Missing | `None`, `unknown`, `unavailable` → None; INPUT_INVALID | n/a | [R8a-06] |
| Invalid | Non-numeric, NaN, ±inf, wrong or missing unit, RH outside 0–100, or temperature outside its role's plausibility range (canonical §E) → None + INPUT_INVALID. **The Magnus range is never checked in the glue**; core applies it only to e_w() arguments | n/a | [R8a-05]; §E (DP) |
| Stale (indoor sensors, probes) | now − `last_report_seen` > limit → None; INPUT_STALE | 2 h, DP | [R7-07]; D-10 |
| Stale (outdoor sensor or weather) | as above | 3 h, DP | D-10 |
| Frozen (temperature/RH pair) | Both `last_value_change` older than the limit → both None; INPUT_FROZEN | 24 h, DP | D-10 |
| Frozen (weather) | The converted temperature attribute unchanged for longer than the limit → None; INPUT_FROZEN | 24 h, DP | INFERRED |
| Frozen (probe and duct probe) | Canonical §F below. A frozen probe falls back down the ladder with INPUT_FROZEN (D-17) | 24 h and 1 K, DPs | Surface §5.6 |
| Sensor rating (air T) | Outside a user-entered `air_sensor_rating_min` / `air_sensor_rating_max` → value kept; SENSOR_RANGE (`sensor_range_reason` = `temperature_outside_rating`) | none entered | Surface §5.6 |
| Configuration reads | Never freshness-checked | n/a | DLabs convention |

**Range handling (canonical §E; CR-5; pending SO-2)**

**Plausibility ranges (DPs; reject sensor faults only; outside → INPUT_INVALID, hour paused for the series that needs that input)**

| Role | Range |
|---|---|
| Air T | −90 to +90 °C |
| Outdoor T | −90 to +60 °C |
| Probe and duct probe | −90 to +100 °C |
| T_g entry | −90 to +60 °C (outdoor range) |
| `record_surface_reading` | probe range |
| Air sensor rating entries | air range |
| All RH | 0–100 % |

**Magnus range [R3-30], −45 to +60 °C:** applied only to values passed to e_w(). Those are air T when computing e, Ts when computing RHs, and Td / frost point for display. It is never applied to To or T_g.

| Case | Outcome |
|---|---|
| Ts ≤ 0 °C (any value, including < −45 °C) | Valid decline hour; no e_w or ln call; BELOW_FREEZING [ASH-E-09] |
| Ts > 50 °C (including > +60 °C) | Valid held hour (no growth, no decline, τ frozen, counted as covered); `out_of_range_hot` (DP) |
| Air T valid but outside the Magnus range | e = None. L: Ti ≤ 0 → decline; else held. E (probe in (0, 50]) and C: held, unless the whole C band is ≤ 0 → decline. Td, RHs and critical temperature: unavailable or unknown with reason `out_of_range`. Flag `out_of_range_air`. |
| To at any plausible value | Used as is (V25) |

- OUT_OF_RANGE is kind I and never sets `data_problem`.
- Vectors: V12, V25.

*Section note:* this replaces v0.1's "T outside −45 to +60 °C → None", which would have paused very-cold-climate hours and hot-attic hours as gaps (a climate-dependent loss of coverage). It revises D-08 (SO-2, O-05).

**Probe-frozen rule (canonical §F; Surface §5.6; logic in `core/freshness.py`)**
- A probe (or duct probe) is FROZEN when **both** hold:
  1. its `last_value_change` is older than the frozen limit (default 24 h, DP);
  2. over that same window, (max − min of hourly mean space air T) > `probe_frozen_movement` **or** (max − min of hourly To) > `probe_frozen_movement` (default 1 K, DP, a temperature difference).
- If neither range is known, the probe is not frozen.
- The air T/RH pair keeps D-10's joint rule: both unchanged for longer than the limit.
- A weather source is frozen when its converted temperature attribute is unchanged for longer than the limit.
- A frozen probe falls back down the ladder with INPUT_FROZEN.
- Tests: V29, S-22, and the new HA steady-slab test.

**After downtime**
- `last_report_seen` comes from the Store. A healthy sensor can show INPUT_STALE briefly after a long HA outage, until its next report.
- This fails toward "unavailable", never toward a fresh-looking dead value. INFERRED; accepted.

**Availability mapping** (D-11, D-17; verdict inputs per canonical §B)

| Condition | Index and risk entities | Surface entities | `data_problem` | `advice` |
|---|---|---|---|---|
| Air T or RH invalid now | Unavailable within one heartbeat | Unavailable | On | `fix_air_sensor` |
| Outdoor configured but stale, frozen or invalid (any space that uses outdoor T) | M_E = None unless a valid probe supplies E. Above-grade room: C unavailable (paused). Ground-coupled spaces, crawl and garage with T_g: C partial (Surface §5.3.1). With no valid probe the verdict is "uncertain" unless band(L) ≥ watch (Test V-5, V-7); a valid probe gives band(E), `measured` (Math §M.10 rule 1; Test V-11) | Per 7.11.0 | On (outdoor role) | `fix_outdoor_source` |
| No outdoor source configured (exterior-surface room) | As above; NO_OUTDOOR_SOURCE | Per 7.11.0 | Off (configuration) | `add_outdoor_source` |
| T_g missing (GC space) | C unavailable; the verdict is never `low` | Unavailable unless a probe is present (7.11.0) | Off (configuration; GROUND_REF_MISSING) | `add_ground_reference` |
| Probe stale, frozen or invalid | Falls back, with a flag | `bounded` in probe-only spaces (7.11.0) | On (probe role) | `fix_probe` |
| Out of range (canonical §E) | Valid decline or held hours; counted as covered | Per §E (some values unknown with reason `out_of_range`) | Off | none from this condition |
| Sensor outside its accuracy range (SENSOR_RANGE) | Unchanged; confidence per Surface §5.10 | Unchanged | Off | none from this condition |

---

### 7.14 Scheduling, aggregation and serialisation (D-09)

- **Listeners**
  - One `async_track_state_change_event` per site entry covers every configured entity [HA-SRC helpers/event.py].
  - The `@callback` does no I/O. It updates the input tracker (7.13) and appends `(utc_time, role, converted value or None)` to each affected space's open-hour accumulator.
- **Heartbeat:** `async_track_time_interval` every 60 s (DP, in `core/const.py`). It:
  1. advances `last_report_seen` and re-checks freshness, availability, `data_problem` and `advice`;
  2. closes every completed UTC hour.
- **Hours:** UTC clock hours (`dt_util.utcnow()`, floored). No local time, no daylight saving, no calendar months (D-09, D-21).
- **Time-weighting**
  - Piecewise-constant between samples.
  - Air T and vapour pressure are averaged, never RH.
  - A value counts only while it is fresh.
  - An hour is valid if every required input was fresh for ≥ 30 min (DP).
- **Lock:** one `asyncio.Lock` per site entry for hour close, backfill, actions and Store writes. Listeners only append.
- **No re-runs:** `last_processed_hour` per space. Clock jumps backwards run nothing.
- **Rolling windows:**
  - The 24-h outdoor mean, the 24-h regime reference (Tref_24) and the 30-day mean are rolling windows of hours.
  - A T_g "day" is a fixed 24-hour UTC block (INFERRED: annual means do not depend on the time zone).
- **Known limitation:** hourly means smooth out short peaks. Fluctuations faster than about 4 h showed no substantial regrowth [R1-28] (INFERRED acceptable).

---

### 7.15 Persistence and restarts (D-11)

**Persistence, backfill, Store, RestoreSensor (canonical §H)**

**Store**
- One HA Store per site entry: `Store(hass, 1, f"{DOMAIN}.{entry_id}", minor_version=1, atomic_writes=True)`, with per-space sections keyed by `subentry_id`.
- Written at every hour close and at unload or shutdown.
- **Per space:**
  - `schema_version`, `model_version`, `param_hash`, `first_hour`, `last_processed_hour`, `last_stop_ts`;
  - series L, E and C, each {m, tau, valid_hours, growth_hours, held_hours, paused_hours, hours_by_method (E only), approximate_hours};
  - the open-hour accumulator;
  - the 720-row ring: hour, ti, e, to, to24, ts_probe, ts_e, method_e, t_cold, t_cold_excl_tg, tg_used, c_fav, ts_c, valid_bits, flags_bitmask, approx_bit;
  - calibration_samples: (utc_day, ti, to, ts, sun_below_horizon), ≤ 2,000;
  - the persisted calibrated-f record {f, date, n_hours, route}, kept separately from the buffer;
  - spot_readings;
  - gap_log;
  - an input tracker per role {last_value, last_value_change, last_report_seen};
  - flag persistence state (NEAR_GRADE_COLDER day history, PARAMS_CHANGED).
- **Per site:**
  - daily_outdoor_means (≤ 405 rows);
  - outdoor_24h;
  - tg_learned, tg_days, valid_days_in_window;
  - the outdoor input tracker.

**No RestoreSensor**
- **Seeded from the Store at startup:** `mold_index`, `index_room_air`, `index_cautious`, `mold_risk`, `risk_elevated`, `risk_possible`, `confidence`, `hours_above_critical_*`, `data_coverage`, `calibrated_factor`, `ground_reference`. They are subject to the availability check at the first heartbeat.
- **Unavailable until the first valid hour closes after startup:** every instantaneous output (surface T and RH, dew point, margin, critical temperature, condensation, condensation possible, duct condensation, ventilation adding moisture, outdoor air drier, dew-point rise, wood EMC).

**Backfill (normative; replaces Math V43 hold)**
- **Sensors:** `state_changes_during_period`. Each row is a report at `last_reported_ts`, or `last_updated` when that column is NULL (NULL means equal [SRC-REC]). A value change is a change in the converted value.
- **Weather:** `get_significant_states(..., significant_changes_only=False)`. Each row is a report at `last_updated`. A value change happens only when the converted temperature attribute changes (identical to the live tracker).
- A recorded value is fresh until the earliest of:
  - the next row;
  - its report time + the stale limit;
  - the next HA stop.
- The last row before an HA stop whose `last_reported` is unknown (VERIFY-HA, O-32) gets no extension beyond its stale limit.
- **No backfill-only hold.** No approximate label for recorder backfill.
- Replay goes through the live accumulator and tracker code. Hours with no fresh data stay paused.
- **Long-term statistics warm-up** (opt-in, first setup only):
  - every warm-up hour sets `approx_bit` and counts in `approximate_hours`;
  - HISTORY_APPROXIMATE is raised while such hours are in the ring;
  - unusable statistics → WARMUP_SKIPPED.

**Unreadable or newer-version Store**
- Never overwrite the file.
- Risk and index entities are unavailable, and the series are paused (no stepping).
- Raise the fixable Repairs issue `store_unreadable_<entry_id>` (ERROR).
- **Fix "Start again from zero"** (exact en): "Saved mold index history could not be read. Start again from zero? Hours still in the recorder are replayed; earlier conditions are not counted."
  - On confirm: M = 0 and τ = 0 for all series, `first_hour` = now, backfill from recorder retention, HISTORY_SHORT and HISTORY_BROKEN set.
- For a newer schema, the fix text adds: "Saved history from a newer version will be discarded."

*Section notes on persistence (not part of the canonical block)*
- The Store is subclassed with `_async_migrate_func` (`helpers/storage.py` [HA-SRC]). A crash loses at most the open hour and the input-tracker updates since the last write. The Store file is removed in `async_remove_entry`.
- "Recompute from history" is not offered as a `store_unreadable` fix, because the ring buffer lives in the unreadable Store. Whether HA itself renames a corrupt JSON file is O-48; the integration never overwrites it either way.
- Size: about 720 rows per space, stored as column arrays. About 80-120 KB per space and about 1 MB for 10 spaces, written hourly, are UNMEASURED estimates (O-47; measure in the VM kit).
- Sensor entities do not use RestoreSensor. This changes D-11's mechanism only (SO-7, O-11).

**Startup sequence**
1. **`async_setup_entry` loads the Store.**
   - On failure, or on a Store from a newer schema version: handle it as "Unreadable or newer-version Store" above (issue raised, file kept, risk and index entities unavailable, series paused until the fix is confirmed).
   - Drop sections for removed subentries.
2. **Create engine objects and add entities.**
   - Index-type entities are seeded from the Store (list above). They are still subject to the live availability check at the first heartbeat, using the Store-seeded input trackers (7.13).
   - Instantaneous entities stay unavailable until the first valid hour closes after startup. No restored or stored value is ever shown for them. (Kickoff guardrail: stale → unavailable; INFERRED.)
3. **Start listeners and the heartbeat.**
4. **After `EVENT_HOMEASSISTANT_STARTED`,** if `"recorder" in hass.config.components`, run backfill as a background task under the lock. Otherwise skip it, leave the missed hours paused and log once.

**Backfill: HA mechanics (complements canonical §H)**
- **Which hours:** every space with `last_processed_hour` < current hour − 1.
- **Sensors:** `state_changes_during_period` runs in the recorder executor. It returns `last_reported_ts`, but only rows where the state value changed [SRC-REC]. The recorder fills a row's `last_reported_ts` when the next state change is written (PROVEN [SRC-REC] recorder/core.py), so for every row except the last before a stop, the latest unchanged report before the next change is known.
- **Weather entities:** `state_changes_during_period` drops attribute-only rows [SRC-REC], and a weather temperature change is attribute-only, so weather uses `get_significant_states(..., significant_changes_only=False)`. PROVEN (API) / INFERRED (use). Any weather update counts as a report, exactly as in the live tracker (7.13 rule 1); only a change in the converted temperature is a value change. `last_updated` cannot show the temperature is stuck (that is the frozen test's job), but it does show that the source is reporting.
- **HA stop time:** the stop timestamp after a clean shutdown and after a crash is O-33 (interim: the last persisted timestamp).
- **Recorder horizon:** the default retention is 10 days [HA-REC; O-42], and entities may be excluded. Gaps beyond the horizon stay paused. A gap over 72 h sets HISTORY_BROKEN (DP). The README states this.
- **Residual limitation (README):** a weather source that refreshes other attributes while its temperature feed is dead looks fresh. The frozen limit catches it after 24 h.
- **Ambiguous hours (one definition: Math §M.13 restart guarantee; Test §T4 parity rule, H-15, VM-7 and C10 use the same three categories).** Backfill follows the canonical §H rule through the live code path. Hours in these three categories are counted and reported, never compared with a live run; every other hour must match it:
  1. hours whose freshness depends on the last row before an HA stop whose `last_reported` is unknown (O-32);
  2. hours that come from a CSV replay;
  3. hours inside (`last_updated` + stale limit, `last_reported_ts`) of a row whose `last_reported_ts` − `last_updated` exceeds the stale limit. The recorder keeps one row per value change and fills `last_reported_ts` with the latest same-value report, so same-value reports in between are not stored [SRC-REC]. A sensor that fell silent for longer than the stale limit and then re-reported the same value was INPUT_STALE live, but looks fresh throughout in backfill (Math V43 silent-then-re-report row: live 4 valid hours, backfill 6). Whether the recorder writes a row per report or updates `last_reported_ts` in place is part of the O-32 platform check.
- **Residual limitation (README):** a sensor that is silent for longer than the stale limit and then reports the same value again looks fresh for that whole span in backfill (category 3 above). Live tracking marks those hours stale; backfill cannot see the silence.

**Long-term statistics warm-up: HA mechanics** (opt-in, first setup only)
- Guarded by the recorder check.
- **Units**
  - For each input, read `get_metadata` and its `statistics_unit_of_measurement` [SRC-REC].
  - Temperature: request `statistics_during_period(..., period="hour", units={"temperature": "°C"}, types={"mean"})`. Then confirm the metadata unit is one `TemperatureConverter` accepts. If it is not, skip that input.
  - Humidity: accept only if the metadata unit is `%`.
- **No usable statistics** (the sensor has no `state_class`, none were recorded, or the unit is unusable): skip warm-up for that space and raise WARMUP_SKIPPED (kind I; listed in `result_limited.flags` but does not turn the binary on; cleared when HISTORY_SHORT clears).
- The size of the error from averaging RH is NIR (D-11).
- **Test:** a °F statistics fixture gives the same warm-up index as its °C equivalent.

---

### 7.16 Actions (services)

**Registration and targeting**
- Registered in `async_setup` (hence `CONFIG_SCHEMA`, 7.5) [HA-SVC, HA-QS action-setup].
- `ServiceValidationError` with translated `exceptions` [HA-QS exception-translations].
- Every action targets one space device (`device_id`, required). No action controls a device.

| Action | Fields | Behaviour | Response |
|---|---|---|---|
| `dlabs_hygrisk.reset_index` | `device_id` (required); `confirm` (boolean; must be true, or it is a schema error). No `series` field. | Canonical §I below: resets every series. Logbook entry "Mold index reset by action" (`logbook.async_log_entry`). | none |
| `dlabs_hygrisk.recompute_from_history` | `device_id`; `confirm` (true) | Restarts every series at M = 0, τ = 0 and replays the ≤ 720-hour ring with the current parameters. Clears PARAMS_CHANGED. Sets `first_hour` to the first replayed hour, so HISTORY_SHORT follows canonical §N. | OPTIONAL: M before and after per series; hours replayed |
| `dlabs_hygrisk.record_surface_reading` | `device_id`; `temperature`; `unit` (select, `translation_key: temperature_unit`: `celsius` / `fahrenheit` / `kelvin`, default = HA unit system); `time` (optional, default now; must fall inside the stored ring); `source` (select, `translation_key: reading_source`: `contact` / `infrared`; the same field name as Surface §5.5.2, kept apart from the surface entities' `method` attribute) | See below | OPTIONAL: surface RH (low/high), qualified or not, qualifying count, current f |

**`recompute_from_history` text (exact en):** "Recompute starts from zero and replays at most the last 30 days of stored data. Index accumulated before that is discarded, so the result can understate risk." It is the action's description under `services` and is written to the logbook when the action runs (placement INFERRED).

**`record_surface_reading` behaviour** (Surface §5.5.2; canonical §E, §P)
1. Convert to °C. A value outside the probe plausibility range (canonical §E) is an error. A reading above 50 °C is accepted (held).
2. Compute the spot-check surface RH for that hour from the stored Ti and e.
3. If Ti − To ≥ 10 K (DP) and the space is one where calibration applies (room or bathroom with `exterior_surface` ≠ no and ground contact = none, 7.8), store the reading as a qualifying calibration sample. In every other space the reading is a spot check only.
4. One reading is a spot check only; it changes nothing. f becomes calibrated after ≥ 3 qualifying readings on different UTC days, using the median (DP, D-05), and only if 0 < f ≤ 1 (canonical §P).
5. The action stores `source` (Surface §5.5.2). The infrared help (static text, no figures, G-4) warns:
   - shiny metal reads wrong [R3-26];
   - the emissivity setting can shift readings by several degrees, so infrared readings make poor calibration points [R3-27] (the measured 2.1 °C mean / 7.0 °C maximum shift is stated in the README, not in strings);
   - the "tape" tip is a vendor claim [R3-28].

**Reset confirmation (canonical §I)**
- **Button `reset_index`** (EntityCategory.CONFIG, disabled by default):
  - Pressing it creates the fixable Repairs issue `confirm_reset_<subentry_id>` (WARNING). Pressing again does not duplicate it.
  - Its fix flow confirms "Reset the mold index for this space to zero? Accumulated risk is discarded."
  - On confirm, every series is reset (M = 0, τ = 0), `first_hour` = the current hour (so HISTORY_SHORT is set), PARAMS_CHANGED is cleared, and the logbook gets "Mold index reset by button". The issue is then deleted.
  - Cancelling or ignoring changes nothing.
- **Action `dlabs_hygrisk.reset_index`:**
  - fields `device_id` (required) and `confirm` (boolean; must be true, or it is a schema error);
  - no `series` field; it resets all series;
  - logbook "Mold index reset by action".
- **Fallback if RepairsFlow is unavailable to custom integrations (O-34):** the button is removed and the reset is action-only. That needs a D-13 note from the owner.

*Section note:* this keeps D-11's "(with confirmation)" intact. Reset is all-series only (D-11 "restarts the index from 0"), so L, E and C never have mismatched ages (SO-7, O-12).

**`services.yaml`, strings and icons**
- A device selector filtered to `integration: dlabs_hygrisk`.
- Each select field has a `translation_key` with matching `selector.<key>.options` in strings.json. hassfest `services.py` checks this [SRC-HF].
- Field names and descriptions live under `services`.
- Service icons go under `services` in `icons.json`.

---

### 7.17 Text: reasons, flags, advice, translations

**Translation constraints** [HA-I18N]
- State and state-attribute translations take no placeholders. So flag, reason and advice texts are static, and variable details go into attributes and Repairs placeholders [HA-REP].
- No digit followed by °C or °F in `strings.json` or `translations/`, except under the G-4 allowlist keys (`selector.agency_reference.options.ashrae_pd` and the salt-check help key `config_subentries.space.step.sensor_accuracy.data_description.salt_check_date`, 7.8). The tolerance help text does not print "±0.6 °C"; the value shows in the field.
- No season words (summer, winter, spring, autumn) in `strings.json` or `translations/` (G-3b).
- `state_translated()` and `state_attr_translated()` show full text in automations [HA-TPL].

**Validity flags**
- The single normative catalogue is **Surface §5.11 (canonical §A)**: codes, kinds, confidence and RL membership, raise conditions, exact en texts, detail attributes and basis. This section does not repeat it.
- Codes are UPPER_SNAKE in `core/flags.py`. Translation keys, and the values in the `flags`, `limiting_flags`, `reason_codes` and `data_problem.codes` attributes, are the lower_snake of the code.
- Context variants are separate lower_snake keys: `hidden_interface_cooled_wall`, `out_of_range_air`, `out_of_range_hot`. Dotted keys are not valid HA translation keys.
- Codes added in v0.2 (kind I, SO-6): `history_approximate`, `warmup_skipped`, `outdoor_weather_service`. `material_class_substituted` is RESERVED and not shipped in v1: no enum value, no translation, no test.
- Not validity flags: frost is the `kind` attribute value `frost` on `condensation` and `condensation_possible`; the no-root, out-of-range and invalid-input solver results are the `reason` attribute of `critical_surface_temperature` (§A2 below).
- `gen_translations.py` writes each flag text from one block in `strings.json` to every attribute path that carries flag keys (`result_limited` `flags` and `limiting_flags`, `mold_risk` `reason_codes`, `data_problem` `codes`), so the copies cannot drift. H-21 checks completeness against the canonical §A list for every one of these paths, `data_problem.codes` included.

**Entity reasons and attributes that are not flags (canonical §A2; exact en, under `state_attributes`)**
- **`critical_surface_temperature.reason`:**
  - `no_growth_temperature`: "No surface above freezing can reach the growth threshold at the current moisture level. The air dew point has its own sensor."
  - `out_of_range`: "Air here is outside the range the humidity formulas cover, so this value cannot be calculated this hour."
  - `input_invalid`: "Air humidity is zero or not usable, so this value cannot be calculated."
- **`condensation.kind` / `condensation_possible.kind`:** `dew` (Ts > 0 °C, test Ts ≤ Td) or `frost` (Ts ≤ 0 °C, test Ts ≤ frost point, P2).
- **`mold_index.model_uncertainty`:** a single key, `authors_lab_estimate`. Text: "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown."

**Model-error wording, band_source, reason keys (canonical §J)**
- **NEAR_BOUNDARY text and `mold_index.model_uncertainty`:** see §A / §A2. The bare `model_error` attribute is deleted.
- **README item 3:** "The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field accuracy is unknown, and field studies show the index is sensitive to its inputs and parameters [R2a-31, R7-37]."
- **`mold_risk.reason` keys:**
  - `measured_surface` (rule 1);
  - `calibrated_estimate`, `design_estimate`, `interior_room_air`, `outdoor_not_colder_room_air` (rule 2);
  - `bracket_agree`, `bracket_bounded`, `bracket_at_least`, `bracket_uncertain` (rule 3);
  - `attic_needs_probe` (rule 4);
  - `ground_needs_probe` (rule 5);
  - `not_valid` (air invalid).
- **Attributes of `mold_risk`:** `qualifier` (`at_least` / `bounded` / none), `band_source`, `reason`, `reason_codes`.

*Section notes (not part of the canonical block)*
- In this section §A is Surface §5.11 and §A2 is the block above. The attributed ±0.5 wording changes D-04's reason text to stay consistent with D-18 (SO-4, O-08).
- Example reason text, `bracket_at_least`: "Room air alone already shows this level, and every space has surfaces close to room air temperature, such as interior walls and furniture. Colder surfaces may differ in either direction, so the band is given as 'at least'." (under 255 characters, no placeholders) Basis: Surface §5.3 "What L is a floor for" (INFERRED; V21). The text does not say colder surfaces are always worse: below the dew point or at or below freezing a colder surface can grow more slowly than L (Surface §5.3, V21). This corrects D-03's "Why L is a floor" rationale; the decision-record annotation is editorial (SO-6 bundle).
- Text for the `method` attribute value `bounded` (on `surface_temperature`, `surface_humidity`, `dew_point_margin`): "This is the coldest surface the range allows, not an estimate. A negative dew-point margin here means condensation is possible, not confirmed."
- The remaining reason texts are written in Phase 3 under the D-18 rules below, each ≤ 255 characters, with no placeholders.

**Advice catalog**
- These keys are the `advice` enum options. At most 3 per space, in D-15 order 1-7.
- Every key has a numbered slot.
- Former "any"-priority notes (O-25):
  - liquid water is now inside the `liquid_water` flag text;
  - hidden surfaces is covered by `hidden_interface`;
  - "seen mold" is in the README and the site setup description.

| Priority | Key | English text | Grade | Basis |
|---|---|---|---|---|
| 1 | `fix_air_sensor` | An air sensor for this space has stopped reporting, looks stuck, or reports an unusable unit. Results are paused, not set to zero. Check the sensor's battery, connection and unit. | guidance | D-10 |
| 1 | `fix_outdoor_source` | The outdoor temperature source has stopped reporting, looks stuck or reports an unusable value. Estimates for surfaces facing outdoors are paused or limited. | guidance | D-10 |
| 1 | `fix_probe` | The surface probe has stopped reporting, looks stuck or reports an unusable value. The result has fallen back to an estimate or a range. | guidance | D-17 |
| 1 | `add_outdoor_source` | This space has a surface facing outdoors or an unheated space, but no outdoor temperature is set. Add any outdoor temperature sensor or a weather integration to the site. | modeled | D-05 |
| 1 | `add_ground_reference` | This space touches the ground and no ground reference is set. Enter your area's average yearly outdoor temperature (your national weather service publishes climate normals), or wait for a year of outdoor data. | modeled | D-06 |
| 2 | `condensation_now` | The surface temperature used here is at or below the air's dew point (or frost point, below freezing). Water or frost can form on that surface now. Look for damp spots and the moisture source. | modeled | [R3-32, R7-41] |
| 2 | `condensation_possible` | The coldest surface this space could have is at or below the air's dew point (or frost point, below freezing). Water may be forming there. A surface probe would confirm it. | modeled | [R3-32, R7-41]; 7.11.0 |
| 3 | `inspect_high` | The mold index for this space is in its top band. In the model, this range corresponds to growth visible to the eye in lab tests. Check the coldest surfaces for stains, and look for moisture sources. | lab | [R2a-02, R2a-42] |
| 3 | `inspect_elevated` | The mold index is elevated. In the model, this range means growth that may be approaching visible. Check cold surfaces, corners and hidden spots, and look for moisture sources. | lab | [R2a-42] |
| 4 | `watch_trend` | Surface conditions have allowed early, invisible growth in the model. Keep surfaces dry and watch the trend. | lab | [R2a-42, R1-38] |
| 5 | `outdoor_air_adding_moisture` | Outdoor air is currently more humid than this space's coldest surface can hold. Air coming in from outside can add moisture here right now. | field | [R4a-09, R4a-18] |
| 5 | `outdoor_air_drier` | Outdoor air currently holds less moisture (lower dew point) than the air here. Exchanging air would tend to lower moisture here, though it can also cool surfaces. | modeled (INFERRED: dew-point comparison) | Condition basis [R6a-19]; context: ventilation raised indoor RH in hot-humid homes [R6a-18, R6a-20] |
| 5 | `outdoor_air_not_drier` | Outdoor air currently holds as much or more moisture than the air here. Exchanging air would not tend to lower moisture right now. | modeled (INFERRED) | [R6a-19]; [R6a-18, R6a-20] |
| 6 | `measure_cold_wall` | The result depends on how cold the coldest wall spot is. A temperature probe there, for example behind furniture or in an outside corner, would settle it. | modeled | [R3-16, R3-17] |
| 6 | `measure_ground_surface` | The result depends on how cold the below-ground wall or floor slab is. A temperature probe on it would settle it. | field | [R4a-38] |
| 6 | `measure_rim` | The result depends on how cold the rim (band) joist or sill is. A temperature probe there would settle it. | guidance | [R4a-27, R3-43] |
| 6 | `measure_roof_sheathing` | The result depends on how cold the roof sheathing gets, especially on clear nights. A temperature probe on its underside, on the least sunny slope near the ridge, would settle it. | field | [R4b-27, R4b-30] |
| 6 | `measure_garage_surface` | The result depends on how cold the garage slab or walls get. A temperature probe there would settle it. | modeled | D-05 |
| 7 | `low_keep_monitoring` | Conditions at the surfaces this integration can estimate have not allowed meaningful growth in the model. | lab | [R2a-42] |
| footer | `footer_disclaimer` | This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. A professional inspection is the reliable check. | n/a | D-15 (US spelling, SO-6) |

**Priority 6 selection (binding; H-22).** An `uncertain` verdict yields exactly one `measure_*` key, chosen by space type: exterior-surface room or bathroom → `measure_cold_wall`; below_grade type and ground-coupled rooms or bathrooms → `measure_ground_surface`; crawl_space → `measure_rim`; attic → `measure_roof_sheathing`; garage → `measure_garage_surface`. There is no location placeholder.

**Seen-mold text** (README and site setup description only)
- "If you can already see mold, this estimate does not matter. Sampling is usually unnecessary when growth is visible [R6a-38]. Find and fix the moisture source."
- The last sentence is INFERRED from the general guidance [R6a-42].
- "Smell" and "large areas" wording was removed: it is not in R6a-38.

**Rules for advice text (binding)**
- "Bring in or exchange outdoor air" appears only in `outdoor_air_drier`, shown only when outdoor Td < indoor Td (D-15).
- No advice or flag text names a brand, product, agency, code or country. Agencies appear in the README and in the reference select labels and attribute, each with its jurisdiction (D-15, 7.8).
- No health statement, no "safe", no "compliant", no time-to-growth, no risk-reduction figure, no accuracy figure (D-18). The only ±0.5 wording is the attributed text in §A2 / §J.

**Translation files** (validated by hassfest [SRC-HF]; `strings.json` is the source, 7.3)
- `config`: steps, errors, aborts. No `title`; hassfest removed it.
- `config_subentries.space`:
  - `entry_type` ("Space");
  - `initiate_flow` with `user` ("Add space") and `reconfigure` ("Reconfigure space");
  - `step`, `error`, `abort`;
  - **no `title`**.
- `options`: step, error.
- `entity.sensor.*`, `entity.binary_sensor.*`, `entity.button.*`: name, `state`, `state_attributes`.
- `issues` (including the fix-flow steps of `store_unreadable` and `confirm_reset`), `services`, `exceptions`.
- `selector`:
  - `agency_reference`, `temperature_unit`, `reading_source` (`contact` / `infrared`);
  - `space_type`, `exterior_surface`, `ground_contact`, `wall_covering`, `crawl_type` and `attic_type` (option key `unknown`, en label "Not sure"; no `not_sure` key), `spot_preset`, `material_class` (`very_sensitive` / `sensitive` / `medium_resistant` / `resistant`), `decline_coefficient`, `band_scheme`.
- `translations/en.json`:
  - generated by `script/gen_translations.py`;
  - fully expanded, with no `[%key:...%]`;
  - a test checks that it equals strings.json.
- `en-GB.json` ("mould") is optional.
- Community translations: a test checks key coverage, with fallback to en.
- **CI:** the hassfest step of `validate.yml` runs on every PR and push (Test §T6). A dedicated test asserts that `config_subentries.space` has `entry_type` and `initiate_flow.user` and no `title`.

---

### 7.18 Diagnostics download and redaction

- Implemented with `async_get_config_entry_diagnostics` and `async_get_device_diagnostics` [HA-DIAG]. Redaction uses `async_redact_data`.
- Diagnostics are often posted publicly, so they must not reveal the house: not by names, and not by data patterns.
- An hourly outdoor series with timestamps can be matched against public station records to locate the site. Indoor series show occupancy patterns. INFERRED.

**Default export (summary only)**

| Included | Excluded |
|---|---|
| HA, integration and model version; parameter hash; unit system; minimum-version check | Every entity ID (replaced by role keys) |
| Space type, crawl/attic type, exterior surface, ground contact, wall covering, `room_above` linked (yes/no), `joist_offset`, preset, material class, k3, band scheme, tolerances, freshness limits, `calibration_night_only` | Site, space, subentry, device and area names; free text |
| Engine state: M and timer per series, flags, confidence, verdict, method | Any hourly or timestamped measurement series |
| Per series over 30 days: valid-hour count, coverage %, min / max / mean of Ti, surface RH and Ts; hours by method; approximate hours | Absolute outdoor temperatures, and T_g (an annual mean narrows the location when combined with other data; INFERRED, excluded) |
| Input health per role: unit seen, ages of `last_report_seen` and `last_value_change` (as durations), validity | Latitude and longitude (listed in TO_REDACT anyway [HA-DIAG]); logbook text |

**Opt-in detailed export** (the site option "Detailed diagnostics", off by default, 7.8)
- Enabling it shows: "Detailed diagnostics include hourly data that can reveal your approximate location and when the home is occupied. Only enable this to share with a maintainer you trust."
- Rows contain:
  - `hours_before_export` (relative, not absolute times);
  - Ti − To;
  - f_used = (Ts − To)/(Ti − To) where defined;
  - air RH and surface RH;
  - method, validity and flags.
- **No absolute Ti, To or Ts.** Ti together with Ti − To would reveal To.
- Residual risk: Ti − To still follows the outdoor weather pattern. That is stated in the warning (INFERRED).

**Tests**
- No string matches the G-2 entity-ID pattern (Test §T5).
- None of the configured names appears.
- The default export contains no numeric list longer than one value per day of the 30-day summary window plus one (31; DP, a `Param` in `core/const.py`; why: a daily summary fits, while any hourly series, which could locate the site, fails the test).
- The opt-in export contains no absolute temperature key.

---

### 7.19 README contents (and docs/sources.md)

1. **What it is:** a time-integrated, surface-based mold-risk estimate per space. It advises only.
2. **What it is not:** the D-18 list verbatim; the "no safe level" item cites [R1-41] (cited, not quoted). Also the seen-mold text (7.17).
3. **How it works:**
   - surface vs air RH;
   - the three series, and what L is and is not a floor for (Surface §5.3): surfaces near room air temperature exist in every space, so L describes real surfaces; it does not bound the coldest surface, because below the dew point or at or below freezing a colder surface can grow more slowly or decline (V21);
   - the bands ≤ 1 / 1-2 / 2-3 / > 3 [R2a-42, R2a-02, R2a-18], with M ≤ 3 as a design reference, not compliance;
   - model uncertainty (canonical §J, exact): "The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field accuracy is unknown, and field studies show the index is sensitive to its inputs and parameters [R2a-31, R7-37]."
   - confidence, methods and flags (the full flag catalogue);
   - which Ts each surface entity uses (7.11.0);
   - condensation vs condensation possible, dew vs frost;
   - range handling: the 50 °C hold and the −45 / +60 °C Magnus limits (these appear here, not in translations);
   - **validation status:** surface estimates (calibrated, design, bracket) are unvalidated; v1 had no field run (OWNER_DECISIONS; O-55).
4. **Setup by space type:** probe spots; the exterior-surface question; the ground-contact mapping (not sure = below grade); raised floors, pier and skirted spaces as crawl type "vented" with the room-above link; areas are assigned on the device page.
5. **Units, stale data, gaps and restarts:**
   - display-unit attributes;
   - "unavailable, never 0";
   - integration-tracked freshness and its residual limitation (7.13);
   - the two backfill residual limitations (7.15): a weather source with a dead temperature feed, and a sensor silent beyond the stale limit that re-reports the same value;
   - pauses;
   - the 10-day recorder default [HA-REC];
   - the ~4 h smoothing [R1-28];
   - spot readings: infrared emissivity shifted readings by 2.1 °C on average and up to 7.0 °C in one lab study [R3-27]; field salt checks need careful equilibration [R7-15] (these figures and sources appear here, not in translations);
   - local brand icon display needs HA 2026.3 or later (cosmetic).
6. **Climate evidence map (D-21):**
   - no mold-model validation in dry or tropical climates;
   - no VTT field validation in crawls, basements or mixed-humid climates;
   - below-grade field data are cold-climate only [R4a-41, R4a-44];
   - US crawl data come mostly from the Southeast [R4a-01 to R4a-08];
   - the vented-vs-closed comparison covers one humid summer, 2003 [R4a-06, spot-check];
   - calibration may never finish in mild climates (Surface §5.5.2);
   - research gaps stated, not blocking (O-56).
7. **Sources:** `docs/sources.md`, generated from `core/const.py` by `script/gen_sources.py`. It includes:
   - ASHRAE 160 Addendum e (2016) and the 160-2021 status [R2a-25]; the text-only source note is in `docs/EVIDENCE_LOG.md` (the PDF and images of it are never committed);
   - Ojanen et al. 2010; the Viitanen 2015 traffic light;
   - WMO-No. 8 (2023) Annex 4.B [R7-18]; Greenspan 1977 [R7-21, R7-22];
   - the chamber test [R8b-10];
   - ASHRAE 62.2-2022 exhaust rates, as US code context only [R4b-01, R4b-02];
   - US EPA 24-48 h drying [R4b-09, R1-44, R6a-42];
   - the four air-RH references, each with its jurisdiction [R6a-01, R6a-03, R6a-05, R6a-06, R9b-08], noting that equivalents elsewhere were not researched.
   - Every design parameter is listed with its reason.
8. **Health context:** WHO verbatim only, exactly the claims D-18 names [R1-42, R6a-14], inside a marked verbatim block (the only G-5 health-wording exception).
9. **Comparison with other tools:** core Mold Indicator (f = 1/cf [R3-09]; the HA docs example cf 2.0 is f 0.50 [R3-09, R8a-11]; misses cold surfaces when outdoors is warmer [R8a-15]); Menneer, as context only [R2a-44, R2a-45].
10. **Worked example:** a link to `docs/examples/` only.
11. **Legal:** license (Apache-2.0), NOTICE, Terms link (O-17), no-warranty statement.

The README, NOTICE and docs are checked by G-5 (claim words, with the `.ci/text_allowlist.txt` allowlist), not by G-4 or the season-word check (C-46). They may state units and the D-21 "one summer (2003)" wording.

---

### 7.20 Sanitisation rules and CI enforcement

**Rules (community scope; any breach is MAJOR)**
- No real entity ID, room name, person name, city, region, weather-station code, utility, climate zone, altitude, house measurement or test-house parameter (including its calibration factor) anywhere except `docs/examples/`, which is labelled as an example.
- Test fixtures use the `mw_test_` prefix (e.g. `sensor.mw_test_air_temperature`).
- No calendar-month logic in `core/` or the glue (D-21).
- **Agencies in UI strings:** allowed only under the keys `selector.agency_reference.options.*`, and each label must name its jurisdiction (7.8). Everywhere else in strings and translations they are banned.
- **`docs/examples/` privacy rule (O-19; the recommended rule, accepted by the owner 2026-10-07):** describe the site by climate type and approximate elevation, not by town.
- **Committed design documents follow the same rule.** `SPEC_v0.2.md`, `CLAUDE.md` and `docs/DECISION_RECORD.md` are committed outside `docs/examples/`, so G-1 scans them like every other file. Before they are committed:
  - **Owner's name:** every personal name is replaced by "the owner" (the sign-off list becomes "Needs the owner's sign-off"). The repository account handle `AxiomDev135` is allowed; it is the repository name, not a person name (7.4).
  - **D-21:** its list of first-site values is replaced by "the first site's calibration factor, climate zone, dew-point band and setpoints".
  - **D-05 context row:** "HA cf example 2.0 = f 0.50 [R3-09, R8a-11]" (ledger C-13).
  - **Site worked examples EX01 to EX03:** cited by ID only in the spec; their readings, calibration factor and results live in `docs/examples/` (labelled as an example).
  - The working copies (outside the repository) may keep the owner's name. The redaction is a commit step, checked by G-1 (Test §T5 runs G-1 over these three files with no exception).

**CI enforcement:** the single guard spec is Test §T5 (canonical §M), guards G-1 to G-8: site strings (secret list), entity IDs, calendar logic, season words, climate zones, units in text, claim words, numbers, core purity, manifest/HACS. It replaces v0.1's `banned_strings.yml`. Scopes that matter for this section:
- G-1 (secret `BANNED_STRINGS`) scans everything except `docs/examples/`, including `SPEC_v0.2.md`, `CLAUDE.md` and `docs/DECISION_RECORD.md` (rules above).
- G-4 (units in text) and G-3b (season words) scan `strings.json` and `translations/` only. G-4 allowlists `selector.agency_reference.options.ashrae_pd` and the salt-check help key `config_subentries.space.step.sensor_accuracy.data_description.salt_check_date` (7.8).
- G-5 (claim words, agency names, health wording, "mould" in `translations/en.json`) scans strings, translations, README, NOTICE, `info.md` and `docs/` minus `docs/examples/`.
- G-6 enforces the canonical §K number rule.

---

### 7.21 Disclaimers and Directive Labs Terms and Conditions

- **UI:** the `footer_disclaimer` ends every advice set. The site setup description repeats it, with the seen-mold sentence and links to the README and the Terms.
- **README and NOTICE:**
  - the no-warranty statement;
  - the must-not-claim list;
  - the WHO verbatim lines [R1-42, R6a-14];
  - "Directive Labs Terms and Conditions apply: <URL>". The URL is https://directivelabs.app/terms.html (**O-17**, closed 2026-10-07: owner confirmed it is live).
- **Limits of the Terms:** they cannot add use restrictions that conflict with the open-source license (D-20, INFERRED; not legal advice).
- **Brand:** the license does not cover "Directive Labs" or any logo (Apache-2.0 §6).

---

### 7.22 License (D-20)

**Decision: Apache-2.0 (the owner, 2026-10-04).** O-27 CLOSED.
- Patent grant (§3) and a patent-retaliation clause.
- §6 grants no trademark rights.
- A NOTICE file carries the disclaimer, the Terms link and a pointer to the sources.
- HA core uses Apache-2.0.

**Files** (Gate 2: "LICENSE (Apache-2.0) and NOTICE committed")
- `LICENSE`: Apache-2.0.
- `NOTICE`: product name, "Directive Labs, LLC", the footer disclaimer, the Terms URL, and "Model constants and their sources: see docs/sources.md".

---

### 7.23 Non-goals (v1)

- No device control of any kind.
- No mold detection, spore counting or air-quality scoring.
- No health, safety or exposure statements.
- No compliance statements.
- No time-to-growth, no accuracy figures, no promised risk reduction.
- No replacement for a professional inspection.
- No cloud service, telemetry or external API calls.
- No humidity-ratio or enthalpy outputs (D-08).
- No U-value input (v1.1).
- No region-, code- or country-specific behaviour.
- No TenWolde draft-160P legacy check in v1 (O-20; recommended for v1.1).

---

### 7.24 Pitfalls checklist (each has a test)

| Pitfall | Guard |
|---|---|
| `device_class temperature` on a delta | Test: US customary, 1 °C margin → 1.8 °F, not 33.8 °F |
| Absolute-temperature attributes left in °C | Test: US customary → `low`/`high` in °F with `unit` "°F"; a per-entity unit override → attributes follow it; changing the unit system rewrites them |
| `float(state)` without its unit [R8a-22] | Test: °F and K inputs give the same index as °C |
| °F long-term statistics read as °C | Test: a °F statistics fixture gives the same warm-up as °C; a non-% humidity statistic is rejected; no statistics → WARMUP_SKIPPED (kind I; `result_limited` stays off for it) |
| `int()` truncation [R8a-04] | Grep test plus a value test (79.9 stays 79.9) |
| Truthiness on 0.0 [R8a-09] | Test: a 0.0 °C dew point and a 0.0 margin are reported |
| Dead sensor shown as 0 | Test: unavailable input → index unavailable, `data_problem` on |
| Magnus range applied in the glue (C-03) | Tests: outdoor −50 °C gives valid decline hours, not INPUT_INVALID; attic air 65 °C gives held hours and OUT_OF_RANGE (`out_of_range_air`), with `data_problem` off; a `record_surface_reading` of 70 °C is accepted (held) |
| Steady probe dropped as frozen (C-10) | Test: a slab probe steady for 48 h while the space air range is ≤ 1 K and To is absent or steady → not frozen; the same probe with air moving > 1 K → INPUT_FROZEN |
| Critical temperature unexplained in cold air (C-24) | Test: air 20 °C / 20 % → state unknown, `reason` `no_growth_temperature`, entity available (V13) |
| Restart resets freshness | Test: a restart where the source rewrites an unchanged cached value last changed 30 h ago gives INPUT_FROZEN; a sensor with no reports since before a 5 h outage gives INPUT_STALE after restart |
| Weather frozen check fooled by other attributes | Test: wind and pressure change, temperature constant for 25 h → INPUT_FROZEN; the temperature changes while the condition text is constant → not frozen |
| Weather backfill misses attribute-only rows | Test: weather backfill uses rows from `get_significant_states(significant_changes_only=False)`; every row counts as a report, only temperature changes as value changes |
| Restored instantaneous values shown as current | Test: after restart, surface/dew-point/condensation entities are unavailable until the first valid hour closes; index entities show the Store values; no RestoreSensor |
| Stored M_E passed to the verdict during an outage (C-05) | Test: exterior-surface room, outdoor drops after valid E hours, M_L in band low → `mold_risk` `uncertain` (V40 verdict rows) |
| Calibrated or design E in a ground-coupled room | Test: a slab room with `exterior_surface` = yes and no probe → no `spot_preset` or Calibration fields, no `calibrated_factor` entity, M_E None, `surface_temperature` method `bounded` (7.11.0 row 2) |
| Room-air condensation in probe-only spaces | Test: crawl without a probe, C's T_cold below Td → `condensation` unavailable, `condensation_possible` on, `surface_temperature` method `bounded`, margin negative |
| Partial C used by the verdict (C-17) | Test: outdoor missing, T_g present → `index_cautious` advances with `partial: true`, `risk_possible` / `condensation_possible` carry `partial: true`, and the verdict treats C as None |
| `result_limited` permanently on | Test: a healthy space with only kind-I and always-on model flags (MATERIAL_ASSUMED, NEAR_BOUNDARY) → off; each RL code alone → on; `limiting_flags` lists exactly the active RL codes |
| `data_problem` on for valid hours | Test: OUT_OF_RANGE and SENSOR_RANGE alone → `data_problem` off |
| One-press reset | Test: pressing the button raises `confirm_reset_<subentry_id>` and changes nothing; confirm resets all series; cancel leaves M unchanged; the action without `confirm: true` is a schema error |
| Corrupt Store overwritten or restarted silently | Test: an unreadable Store → file kept, index and risk entities unavailable, series paused, `store_unreadable` raised; confirm → all series 0, HISTORY_SHORT and HISTORY_BROKEN set; a newer-schema Store shows the extra warning |
| Update listener plus reload helpers | Test (grep): no `async_update_reload_and_abort` and no `OptionsFlowWithReload` in the source; subentry add/remove reloads the entry |
| Missing `CONFIG_SCHEMA` | hassfest in CI |
| Unsorted manifest | hassfest in CI |
| Subentry translations with `title` / missing `entry_type` | hassfest in CI, plus a dedicated strings test |
| Select fields without selector translations | hassfest in CI |
| `[%key:%]` references in en.json | Test: none present; en.json equals expanded strings.json |
| Recorder not loaded | Test: without the recorder component, setup succeeds, backfill is skipped and nothing raises |
| `suggested_area` with an area ID | Review rule: no `suggested_area` anywhere (grep) |
| Backfill carries a value across downtime | Test: the last row precedes a 5 h stop; those hours stay paused beyond the row's stale limit |
| Recorder purge horizon | Test: a gap older than the data stays paused, HISTORY_BROKEN |
| Diagnostics leak location | Test: the default export has no hourly series, no absolute To, no T_g; the opt-in export has no absolute temperatures |
| Attributes as the only observable | Review rule |
| Banned claim words, units or season words in the UI | CI guards G-3b, G-4, G-5 (Test §T5) |
| Hard-coded entity IDs or house strings | CI guards G-1, G-2 (Test §T5) |
| Number outside `core/const.py`, or a DP without a reason | G-6; test: every DP `Param` has a non-empty `why`, an allowed range and a decision ID, and the flow help text matches it |
| Advice text too long | Test: every enum option ≤ 255 characters |
| An hour processed twice | Test: clock moved back an hour → no double growth |
| Hemisphere or calendar logic | Test: the same synthetic year shifted by six months gives identical indexes |

---

### 7.25 What the HA tests must cover (summary for the test brief)

- **Config flow:**
  - a site with and without an outdoor source;
  - all six space types;
  - `exterior_surface` yes / no / not_sure;
  - ground contact Required with no preselected value; the mapping none / below_grade / slab / not_sure;
  - crawl `room_above` linked or not; `joist_offset`; `air_sensor_rating_min` / `air_sensor_rating_max`; `calibration_night_only` and `clear_calibration`; `probe_frozen_movement` (H-2 covers every new field);
  - `spot_preset`, the Calibration menu and `calibrated_factor` exist only for rooms and bathrooms with `exterior_surface` ≠ no and ground contact = none; a slab room with `exterior_surface` = yes and no probe has no E (H-36; T3.5 / S-26 case);
  - equipment, wood MC, probe and duct-probe fields offered for every space type; reference room for bathrooms only;
  - T_g unit select in celsius / fahrenheit / kelvin;
  - every error key;
  - site and space reconfigure through `async_update_and_abort` and the listener reload;
  - options save and reload.
- **Entity creation:**
  - names via translation keys and unique IDs;
  - the disabled-by-default set, including the reset button;
  - attic `index_cautious` as a diagnostic;
  - enum options complete (including `band_source` `calibrated`, `design` and `bracket`);
  - attributes per 7.11 (no `model_error`; `flags` / `limiting_flags`; `kind`; `partial` / `collapsed`; `ground_reference` `source`, `days_of_data`, `valid_days_in_window` (H-28));
  - a device per space plus the site device, with no area set;
  - subentry removal clears its device.
- **Units:**
  - mixed °C/°F/K inputs; both unit systems;
  - delta conversion, including the difference settings;
  - display-unit attributes;
  - °F statistics.
- **Freshness and ranges:**
  - stale (2 h / 3 h) and frozen (24 h joint);
  - the probe-frozen rule including the steady-slab case;
  - restart seeding from the Store;
  - weather temperature-value tracking;
  - invalid unit, NaN, plausibility ranges; Magnus-range cases as valid held or decline hours.
- **Surface entities:** the 7.11.0 table for each space type, with and without a probe and outdoor data, including partial C.
- **Verdict glue:** the canonical §B contract (stored M never passed); `mold_index` `series` switching.
- **Binaries:** `result_limited` per canonical §D; `data_problem` per 7.11.1; `risk_possible` and `condensation_possible` with `partial`.
- **Scheduling:** hour close while sensors are quiet; vapour-pressure weighting; the 30-minute rule.
- **PARAMS_CHANGED:** raised exactly for the `param_hash` members of 7.8 and for none of the listed non-members (H-4).
- **Persistence:**
  - Store round-trip, including the input trackers and the calibrated-f record;
  - migration from a v1 fixture;
  - unreadable and newer-version Store (H-18);
  - backfill (sensor and weather paths; the last row before a stop; the three ambiguous-hour categories of 7.15 counted and reported, parity asserted on every other hour);
  - recorder absent;
  - a crash mid-hour;
  - instantaneous entities unavailable after restart; index entities seeded from the Store (H-14).
- **Actions:** validation, effects, logbook entries, response data, and select translation keys; reset all-series only; recompute from zero with its text.
- **Repairs:** missing entity, invalid unit, implausible calibration, unreadable Store (fix flow), reset confirmation (fix flow; H-25).
- **Advice:** priority order, ≤ 3, footer; an `uncertain` verdict yields exactly one `measure_*` key matching the space type (H-22).
- **Diagnostics:** the default and opt-in redaction tests (7.18).

---

### 7.26 Sign-off items and open items referenced by this section

**Needs the owner's sign-off (spec-wide list; the HA content that depends on each)**

| ID | Changes | HA content that depends on it | Interim in this section |
|---|---|---|---|
| SO-1 | D-13 (`result_limited` rule, CR-2) | 7.11.1 `result_limited` | RL rule (canonical §D); Phase 3 entity work waits |
| SO-2 | D-08 (range handling, CR-5) | 7.13 per-read rules, 7.6 T_g validation, 7.16 `record_surface_reading` | Canonical §E |
| SO-3 | D-05, D-14 (CR-3, CR-4; ground contact Required) | 7.7 steps 1 and 3, 7.8 Space details | Adopted |
| SO-4 | D-04 (rule 3 wording; ±0.5 attributed wording) | 7.11.1 verdict notes, 7.17 §A2 / §J, 7.19 item 3 | Adopted |
| SO-5 | D-13 (Condensation unavailable where no best estimate exists; partial C) | 7.11.0 | Canonical §L |
| SO-6 (O-10) | D-02, D-05, D-07, D-12, D-15, D-17, D-19 (text); D-03 (rationale corrected); D-21 (committed-copy redaction) | New kind-I codes; MATERIAL_CLASS_SUBSTITUTED reserved; contingency text removed from 7.7; footer spelling; trademark record in 7.1; D-03 "Why L is a floor" rationale corrected to Surface §5.3 (`bracket_at_least` text and README item 3, 7.17 / 7.19); redacted committed D-05 / D-21 rows (7.20) | Adopted |
| SO-7 | D-11 (mechanism only) | 7.15 (no RestoreSensor; unreadable Store), 7.16 (reset confirmation, all-series reset) | Canonical §H, §I |
| SO-8 (O-01) | (a) D-12 scoped confidence drop (CR-1); (b) approved by the owner (SO-8): D-12 / D-03 tolerance feeds confidence is not implemented | 7.11.1 `confidence`, 7.6/7.8 tolerance fields | Literal D-12 set (Surface §5.10); tolerance feeds only the tolerance attributes (Surface §5.9) |

**Open items cited in this section (register in spec §0.3)**
- The owner: O-01, O-02, O-03, O-04, O-05, O-06, O-07, O-08, O-09, O-10, O-11, O-12, O-13, O-14 (TEMPERATURE_DELTA), O-15 (trademark; Gate 2), O-16 (GitHub and app-store searches; Gate 2), O-17 (Terms URL; Gate 2), O-18 (codeowners), O-19 (`docs/examples/` privacy rule), O-20, O-22, O-23 (area at device creation), O-24 (CLOSED), O-25, O-26 (CLOSED), O-27 (CLOSED), O-29.
- Phase 3 build: O-30 (P2, release-blocking), O-32 (last row before a stop), O-33 (HA stop time), O-34 (RepairsFlow for custom integrations), O-35 (subentries), O-36 (hassfest with strings.json), O-38 (equipment "running" rules), O-39 (delta-sensor statistics), O-40 (difference units in selectors), O-41 (weather attributes), O-42 (recorder retention), O-43 (TIMESTAMP guidance), O-44 (local brand images), O-47 (Store size), O-48 (corrupt-file handling).
- Validation: O-55 (surface estimates unvalidated), O-56 (research gaps in the README).
- Gate 1 precondition: **O-57** (owner: the owner; DP allowed ranges for `JOIST_OFFSET_K` and `PROBE_FROZEN_MOVEMENT_K` not chosen; DP register, spec §0.4; blocks G-6 for both `Param`s and therefore Gate 1; 7.3).
- Resolved: **O-58** (RESOLVED-v0.2; one `param_hash` member list in Math §M.13, summarized in 7.8 and tested by Test H-4; band scheme dropped; T_g entry, `joist_offset`, `room_above`, `exterior_surface`, `ground_contact`, `probe_frozen_movement` added; recompute re-apply rules in Math §M.13).


---

# Part E — Test and validation plan

## Test and validation plan

This section says how Phase 3 proves that Directive Labs Hygrisk (`dlabs_hygrisk`) does what the owner decisions, the ASHRAE source note, the decision record (D-01 to D-21) and the model-core (math) section say. It covers the order of the work, the exact checks, and how the owner decides go or no-go.

**Revision 3 (v0.2 reconciliation, 2026-10-04).** Revised to the binding v0.2 reconciliation ledger. Main changes:
- The D-02 equation gate is CLOSED. The evidence gate is EG-1 (constant pins), EG-2 (V20), EG-3 (V44) and EG-5 (external trajectory, not blocking). EG-4, F-9 and the gate switch constants are deleted. MATERIAL_CLASS_SUBSTITUTED is reserved and has no behavior test; the H-21 completeness check (no unused keys) also confirms that no key exists for it.
- T8 and T9 are rewritten to the owner decision: a short install smoke test (hours, not weeks) replaces the 2–4 week side-by-side run. T10 is outside v1.
- Q-2 (confidence) and S-21 (thermal regime) are unblocked. Q-6 (HISTORY_SHORT) counts elapsed hours.
- New tests for range handling in the glue (H-31), the steady-probe case (H-32), the critical-temperature no-root state (H-33), the verdict glue contract (V-12, H-34), the `mold_risk` attributes (H-35), the calibration options (H-36), flag raise rules (S-23 to S-26) and Store size (VM-15).
- One guard spec (T5, canonical §M). One backfill rule (canonical §H). Open items use the spec-wide register (spec §0.3, O-01 onward); sign-off items are SO-1 to SO-8.
- Repair round 1 (cross-section): committed design documents are redacted and scanned by G-1 (T5); three ambiguous-hour kinds for backfill parity (T4, V43); one `param_hash` member list (H-4, pointing to Math §M.13); calibrated and design f only in exterior-surface rooms with ground contact none (H-2, H-36, S-4, S-26); room terms defined once (T3.5); tolerance never feeds confidence, folded into SO-8 (P-M9, T12).
- Repair round 3 (cross-section): a valid probe overrides the no-outdoor-source guarantee (V-7, V-11, F-2, VM-8); O-57 is a register item (no longer "proposed") and O-58 is cited as resolved; SO-6 lists the same changed decisions as HA §7.26 (adds D-03 rationale and D-21 redaction) and SO-8 (b) is marked SIGN-OFF NEEDED; the five Surface §5.11 raise-condition amendments are cited as "canonical §A as amended, pending arbiter" (T3.5, T14); `result_limited` hosts `sensor_range_reason` and `equipment_source` (Q-7, H-26).
- The earlier review round (P-M7 reported, warmest-root rule V47, generic vectors V01/V14/V48, traceability matrix T13) is kept.

**Every number in this section** cites one of:
- a research claim ID;
- a reference vector ID (V01 to V50, computed by `vtt_reference.py` rev 0.5; vectors V01–V20 and V40–V45 are the math section's, V21–V29 the surface section's, V46–V50 this section's);
- **DP** (product design parameter, stored in `core/const.py` as a DP-labelled `Param`);
- **TP** (test parameter).

**Labels used here**
- **PROVEN:** taken directly from a cited claim.
- **INFERRED:** reasoned from cited claims. The reasoning is given.
- **UNMEASURED:** not known.
- **NIR:** NOT IN RESEARCH. Must be verified from the primary source before build. Any `NIR` label in `core/const.py` fails the release.
- **DP:** a product design parameter. An engineering choice shown with its reasoning, not evidence.
- **TP:** a test parameter. An engineering choice about the test harness, such as a sample count, a tolerance or an outage length. It does not change product behavior and is not evidence.
- **HA PLATFORM:** a Home Assistant behavior that must be checked against the pinned HA version in Phase 3. It is not research evidence. Each one is an O-number in the register.

**Evidence-gate status: CLOSED.** The primary source for D-02 has been read. ANSI/ASHRAE Addendum e to 160-2009 (approved 2016-11-30) is logged as claims ASH-E-01 to ASH-E-13 (the text-only source note goes into `docs/EVIDENCE_LOG.md`). It confirms:
- the RHcrit signs [ASH-E-03, ASH-E-05];
- the minus sign on C in Mmax [ASH-E-08];
- the W term as +0.14·W, with no SQ term in the ASHRAE form [ASH-E-06];
- the decline rates and the non-overlapping 6 h / 24 h edges [ASH-E-09];
- the class table [ASH-E-11].

All four material classes ship. There are no gate switch constants and no VS-only contingency path (OWNER_DECISIONS §0.2). The gate tests below run on every build as regression guards. **The PDF is copyrighted ("for personal use only"). It and any page images must never be committed** to the repository or to the project.

**Precedence for this section**
1. OWNER_DECISIONS.
2. The ASHRAE source note (ASH-E-01 to ASH-E-13).
3. The decision record D-01 to D-21.
4. The v0.2 reconciliation ledger, including its canonical definitions (Part 2 §A to §Q). Where this section uses a canonical definition, it is copied verbatim (inline, or in T14) and labelled "(canonical §X)".
5. Section text.

The math section and its reference implementation win on vector names and values. Where the spec changes a decision-record clause, the change is a sign-off item (SO-1 to SO-8); the tests assert the spec's interim behavior and T12 says which tests change if the owner rejects an item.

**ID schemes.** This section's own IDs keep their names: C1 to C11 are site comparisons (T8), S-1 to S-26 are surface tests (T3.7), H-1 to H-36 are HA tests, VM-1 to VM-15 are VM scenarios. They are not the ledger's C-01 to C-46.

**Community-scope rule for tests**
- Test fixtures, vectors and scenarios are generic. They use synthetic climates, synthetic rooms and the fake entity prefix `mw_test_`.
- The first test site appears only in `docs/examples/validation/` and in the validation report.
- Site-measured values never appear in `tests/`. This includes the site's calibration factor, its climate zone and its readings. Site cross-checks live in `example_site_crosschecks()` (EX01 to EX03), which is never shipped as a product test.
- The committed `SPEC_v0.2.md`, `CLAUDE.md` and `docs/DECISION_RECORD.md` are redacted copies (HA §7.20): personal names become "the owner", D-21's first-site list and the D-05 context row are replaced, and EX01 to EX03 are cited by ID only (values in `docs/examples/example_vectors.json`). G-1 checks all three with no exception (T5). Where this section says "the owner", the committed copy says "the owner".

---

### T0. What each test layer can and cannot prove

| Layer | Where | Proves | Cannot prove |
|---|---|---|---|
| L1 Evidence gate | `tests/core/test_const_pins.py`, `tests/core/test_evidence_gate.py` + CI | The constants and equations in code match the confirmed primary source (D-02; ASH-E-01 to ASH-E-13), and an independent implementation agrees | Whether the model predicts real mold |
| L2 Core unit and property tests | `tests/core/` (no HA imports) | The math, units, time handling, gaps, verdict logic and fail directions behave as specified | Real sensors, real HA timing |
| L3 HA integration tests | `tests/ha/` (pytest-homeassistant-custom-component) | Config flow, entities, freshness, restart, recorder backfill, Store, translations, actions, Repairs | Long real-world runs |
| L4 Static guards | CI scripts (T5, canonical §M) | No site strings, no entity IDs, no calendar logic, no uncited numbers anywhere in the integration, no banned claims in any shipped text | Behavior |
| L5 VM test kit | Throwaway HA VM with fake sensors | End-to-end plumbing on real HA, including restarts, outages and a slow-reporting sensor | Physics against reality |
| L6 Install smoke test (replaces the 2–4 week side-by-side; owner decision 2026-10-04) | First test site, installed only after the owner approves; hours, not weeks (T8, canonical §O) | It installs and loads on a real HA, real units and entities appear, nothing reports 0 on stale input, and the result agrees exactly with HA core `mold_indicator` where the math should agree | Surface-temperature accuracy, model accuracy, whether mold is present, long-run behavior |
| L7 Ground truth | **Dropped for v1** (owner decision 2026-10-04: no probes, no field run) | — | Surface estimates ship unvalidated against measurements; README and confidence flags say so (O-55) |
| L8 Community validation | Other users' sites | Behavior across climates and building types | Accuracy, until independent validation exists [R8b-12] |

**Why the smoke test cannot judge the index itself**
- With the very-sensitive class at a constant 20 °C surface, starting from M = 0, the exact model (V50, which includes k2 and Mmax) needs these hours to reach M = 1:
  - 1,578 h (about 66 days) at 85 % surface RH;
  - 707 h (about 29 days) at 90 %;
  - 333 h (about 14 days) at 95 %;
  - 164 h (about 7 days) at 100 %.
- These follow from [ASH-E-06, ASH-E-07, ASH-E-08, ASH-E-11] (INFERRED arithmetic).
- So in a smoke test that lasts hours, M stays at its starting value of 0 in every space. All series start at M = 0 [ASH-E-01]; treating that as the house's real starting state is an assumption [R2a-33]. HISTORY_SHORT stays on until 720 hours have elapsed since `first_hour` (canonical §N).
- The smoke test therefore checks plumbing and the instantaneous quantities. It does not check whether the index judges risk correctly.

---

### T1. Evidence gate (runs first, blocks the build) (D-02, closed)

**Canonical evidence-gate set (ledger C-01).** The gate is CLOSED per OWNER_DECISIONS and ASH-E-03 to ASH-E-11. No switch constants exist.

| ID | Check | Pass | Status 2026-10-04 | Fail action |
|---|---|---|---|---|
| EG-1 Constant pins | `tests/core/test_const_pins.py` asserts that every VTT constant in `core/const.py` equals its ASH-E value and carries that claim ID. The constants are: RHcrit cubic coefficients, plateaus (80 / 85) and branch limits (20 °C / 7 °C) per class [ASH-E-03, ASH-E-05]; 168, −0.68, −13.9, 66.02 and the +0.14·W term, with no SQ term [ASH-E-06]; W, k1 (M < 1 and M ≥ 1), A, B and C per class [ASH-E-11]; 2.3 in k2 [ASH-E-07]; the sign of C [ASH-E-08]; decline −0.00133 / 0 / −0.000667 with the 6 h and 24 h edges [ASH-E-09]; k3 default 0.1 [ASH-E-10]; M0 = 0 and the floor at 0 [ASH-E-01] | Every pin equal (exact) and each `Param` carries its ASH-E claim ID, source, edition and locator | **Passes** on ASH-E-01 to ASH-E-11 | **Build stops.** The release workflow refuses to tag. |
| EG-2 Published forms agree | V20: the two published RHcrit forms (°C Eq. 6-2a and °F Eq. 6-2b) agree [ASH-E-03, ASH-E-04] | Best sign pattern (−, +, −) in both; max difference 0.02705 %RH; °F form at 68 °F → 80.013, at 44.6 °F → 84.996 (V20) | **Passes** | **Build stops** |
| EG-3 Independent implementation | V44: the independent implementation agrees | VS 5.125, S 2.685, MR 0.439, R 0.195 after 12 weeks at 25 °C / 95 % (V44; matches `ashrae160e_check.py` and the ASH-E source note) | **Passes** | **Build stops** |
| EG-4 | **DELETED** (ledger C-01). There is no contingency path to test. | — | — | — |
| EG-5 External trajectory | A *published* numeric M(t) for a stated hourly input | Core reproduces it within the source's printed precision | **NIR.** No published numeric trajectory is in the research set or in Addendum e. V44 is an internal cross-check, not a published vector. | Record "none found"; not blocking |

- **MATERIAL_CLASS_SUBSTITUTED is RESERVED, not shipped in v1:** no enum value, no translation, no behavior test (OWNER_DECISIONS; SO-6). The H-21 completeness check (no unused keys) also confirms that no translation key exists for it.
- Ojanen 2010 Eq. 1, 2 and 8 remain unread in clean form (O-31). They are a cross-check only, because the product implements the ASHRAE form (D-01).
- Ojanen's recorded form applies the cubic up to 20 °C for every class. For MR/R between 7 and 20 °C it differs from ASHRAE Eq. 6-3a [R2a-03 vs ASH-E-05]. **The tests pin the ASHRAE branch** (EG-1, V04).
- Any change to `core/vtt.py` updates, in the same PR, `docs/EVIDENCE_LOG.md`, the EG-1 pins and the reference vectors.

---

### T2. Core unit tests: reference vectors (pure core, pytest)

**Rules for all vectors**
- Every vector is recomputed by an independent, deliberately plain implementation: `tests/core/reference_impl.py`, using `mpmath` at 50 digits. It is written from the equations, not copied from `core/`.
- Never copy vectors from the rounded lists in the research files (D-02 pitfall).
- Where a value below is rounded, its printed precision is the tolerance.
- Tests chain unrounded values: where an input is another vector's output (for example e in V02 and V13), the test calls the function and never types the rounded number.
- **IDs are the reference implementation's.** V01–V20 and V40–V45 are the math section's; V21–V29 the surface section's; V46–V50 this section's. Test-only vectors that the reference does not have use the prefix TV-.
- Expected values come only from re-running the reference. Where a vector was regenerated in v0.2 (V19 per O-45; V14 per O-46), the test uses the regenerated values below.

| Vector | What it checks | Values (inputs → expected) | Tolerance | Source / label |
|---|---|---|---|---|
| V01 Air psychrometrics | e = RH/100·e_w(T); Magnus dew point | 23.0 °C, 55 % → e 15.414 hPa, Td 13.47 °C (generic point) | 0.0005 hPa / 0.005 K | [R3-30, R7-18] PROVEN (secondary); inversion INFERRED (algebra) |
| TV-PSY-1 Saturation pressure | e_w(t) = 6.112·exp(17.62t/(243.12+t)) hPa over −45 to +60 °C | e_w(0) = 6.112 exactly; random t against mpmath | 1e-12 relative (TP) | [R3-30, R7-18] PROVEN (secondary) |
| TV-PSY-2 Dew-point round trip | Td(e_w(t)) = t | t from −45 to +60 °C | 1e-9 K (TP) | [R3-30, R7-18]; inversion INFERRED (algebra) |
| TV-PSY-4 Frost display | Frost point uses 22.46 / 272.62 (V27 frost rows) | V27: air 5 °C / 60 % → Td −2.13, frost point −1.878 | 0.0005 K | Constants 22.46 / 272.62 [R3-30] PROVEN (secondary). **The 6.112 prefactor over ice (P2) and the valid range over ice are NIR. O-30 is release-blocking:** Phase 3 must verify P2 from WMO-No. 8 Annex 4.B, or the frost path ships with a non-NIR label only once it has been verified |
| V02 Surface RH | RHs = 100·e/e_w(Ts) | e from V01: Ts 21 → 62.13; 17 → 79.729; 15 → 90.58 | 0.0005 %RH | [R3-32, R7-41] INFERRED |
| V03 DIN boundary case | θsi,min for RHs 80 % at 20 °C / 50 %, Te −5 °C | θsi 12.617 °C, f 0.705 | printed | [R2b-36, R2b-37] INFERRED arithmetic |
| V04 RHcrit | Cubic −0.00267T³ + 0.160T² − 3.13T + 100. VS/S: T ≤ 20 °C, 80 above. MR/R: T ≤ 7 °C, 85 above | VS/S: 0 → 100; 5 → 88.016; 7 → 85.014; 10 → 82.03; 15 → 80.039; 17 → 79.912; 20 → 80.04; 25 → 80. MR/R: 7 → 85.014; 10 → 85 | 0.0005 %RH | [ASH-E-03, ASH-E-05] PROVEN (primary) |
| V47 RHcrit join step | RHcrit is discontinuous where the cubic meets the plateau | Step 0.04 %RH at 20 °C (VS/S); 0.01419 %RH at 7 °C (MR/R). At RHs(20 °C) = 80.02 %, RHs − RHcrit changes sign at 19.996, 20.000 and 20.004 °C; critical temperature = **20.004** (warmest). MR at RHs(7 °C) = 85.007 %: sign changes at 6.9984, 7.0 and 7.0012; result 7.001 | 0.0005 K | Step PROVEN from [ASH-E-03, ASH-E-05]; warmest-root rule INFERRED/DP (conservative: every surface warmer than it is unfavorable) |
| V05 Mmax | Mmax = A + Bx − Cx², x = (RHcrit − RHs)/(RHcrit − 100) | At RHs 100 (x = 1): VS 6.0, S 5.3, MR 3.5, R 2.0. At 20 °C / 90 %: VS 3.995, S 3.045, MR 1.5, R 0.889 | 0.0005 | [ASH-E-08, ASH-E-11] PROVEN |
| V06 Growth denominator | f(T,RHs) = 168·exp(−0.68 ln T − 13.9 ln RHs + 0.14W + 66.02) h, in log form, float64 | W = 0: (20, 100) 163.204 h; (20, 97) 249.232 h; (23, 85) 1420.8 h. W = 1: (20, 97) 286.685 h (×1.15027) | 1e-10 relative vs mpmath | [ASH-E-06] PROVEN; log form required [R7-37] |
| V09 / V44 W = 1 classes | Growth trajectories for S, MR, R with W = 1 | V09 at 22 °C / 90 %: hours to M = 1 are VS 662 and S 1,322; MR and R never reach 1. V44 at 25 °C / 95 % after 12 weeks: 5.125 / 2.685 / 0.439 / 0.195 | 0.0005 | [ASH-E-06, ASH-E-11] PROVEN equations; INFERRED arithmetic |
| TV-GROWTH-K | k1 by class and M < 1 or ≥ 1; k2 = max{1 − exp[2.3(M − Mmax)], 0} | k1: VS 1 / 2; S 0.578 / 0.386; MR 0.072 / 0.097; R 0.033 / 0.014. k2(M = Mmax) = 0 | exact / 1e-12 | [ASH-E-07, ASH-E-11] PROVEN |
| V11 Decline | Per-hour decline by τ (1-based count of unfavorable hours): −0.00133·k3 for τ ≤ 6; 0 for 7 ≤ τ ≤ 24; −0.000667·k3 for τ ≥ 25 | From M = 2, 48 dry hours: k3 0.1 → 1.9976012; k3 1.0 → 1.976012 | 1e-9 (TP) | Rates and non-overlapping edges [ASH-E-09] PROVEN. The hourly τ mapping is INFERRED (exact hourly integral of Eq. 6-7) |
| V12 Edge cases | Ts ≤ 0 declines with no ln call (including Ts −46 °C → decline); Ts > 50 °C held; L with air outside the Magnus range: held (Ti > 0) or decline (Ti ≤ 0); gap paused; NaN paused; clamp at 100 with condensation; RHcrit − 100 guard; M ≥ Mmax favorable: no growth but τ resets | As V12 (math section table) | exact | [ASH-E-09, R2a-19]; 50 °C hold DP [R1-17, R2b-06]; range handling canonical §E (SO-2) |
| V13 Critical surface temperature | Solves RHs(T) = RHcrit(T) at the air dew point; warmest root (V47); no-root reasons | e from V01: VS/S 16.964, MR/R 15.993. 20 °C / 50 %: VS 12.491, MR 11.695. Td −3 °C → None, `no_growth_temperature`. Air 20 °C / 20 % → None, `no_growth_temperature`. RH 0 (e = 0) → None, `input_invalid`. Td −46 °C (reference key `VS_Td_below_-45`, input e = e_w(−46.0)) → None, `out_of_range`. Tolerance band at ±0.6 K / ±5 %RH: 14.873 to 18.912 | 0.0005 K | [ASH-E-03, ASH-E-05, R3-32] INFERRED |
| V14 f model | Ts = To + f·(Ti − To) | 20 °C / 50 %, To 0: f 0.5 → Ts 10.0, RHs 95.128; f 0.7 → 14.0, 73.108; f 0.8 → 16.000, 64.286. Cross-check: cf 2.0 → f 0.500 [R3-09, R8a-11] | 0.0005 | [R3-04, R3-32] INFERRED arithmetic |
| V48 Neutral cf and mold_indicator parity | f = 1/cf; a test-only copy of the HA core mold_indicator math agrees before `int()` | Same inputs as V14. cf 2.0 (the HA docs example [R8a-11]) → f 0.5, RHs 95.128, MI state 95. cf 1.25 → f 0.8, Ts 16.0, RHs 64.286, MI state 64. 20,000 random cases (seeded): max \|Δ\| 7.1e-14 %RH | 1e-9 %RH (TP) | [R8a-02, R8a-03, R8a-04, R8a-11] PROVEN equations. **No site factor is used.** |
| V49 Dew point vs a °F attribute | mold_indicator's dewpoint attribute, converted to °F then `round(·, 2)` in a non-metric HA [R8a-05, R8a-09], converted back to °C, agrees with the core Td | 20,000 random °F inputs: max \|Δ\| 0.002778 K | 0.005/1.8 K + 1e-9 | [R8a-01, R8a-05] PROVEN; INFERRED arithmetic |
| V15 C envelope | The dew-point candidate beats the cold bound | Band 5 to 20 °C, air 20 °C / 60 %: chosen Ts = Td 11.995, ΔM 0.0043281 vs 0.0023871 at 5 °C | 1e-9 | D-03 INFERRED |
| TV-CENV | Candidate rule (≥ 201 grid points + clipped dew point) gets within 2 % of a 2,001-point grid maximum | ≥ 99.9 % of 10,000 seeded random growing cases (TP) | as stated | D-03 INFERRED (own check: 9,693 of 9,697) |
| V46 L above C | Documents that M_L > M_C is possible; basis of P-M7 | (a) VS, k3 0.1, both at M = 2, τ = 10. One hour at air 22 °C / 79.9 % (L unfavorable; a C candidate at 21.9 °C is just above RHcrit with k2 = 0, so ΔM = 0 but τ_C resets), then 6 dry hours: M_L − M_C = 0.000798 = 6 × 0.00133 × k3. (b) S class at the k1 switch, 50 °C / 100 %: M_L 0.999 → 1.0047407; M_C 1.0 → 1.0038338; difference 0.000907 | 1e-7 | [ASH-E-07, ASH-E-09, ASH-E-11] INFERRED |
| V16 Hourly aggregation | Time-weighted T and e, never mean RH | t_mean 20.167, e_mean 15.22, equivalent RH 64.581 (naive mean RH 65.0 is forbidden); 1,500 s coverage → invalid; air 65 °C / 20 % all hour → batch and accumulator both valid with ē None (reference key `accumulator_matches_out_of_magnus_air_65C` = true; the test asserts validity and ē None directly) | 0.0005 | D-09 INFERRED; §E |
| V17 Wood EMC | Hailwood-Horrobin diagnostic; None above 95 % | 21.1 °C / 80 % → 15.99; 26.7 / 95 → 23.603; 96 % → None | 0.005 | [R5-02, R5-03] |
| V19 Calibrated f (`calibration_update`, canonical §P) | Median over qualifying hours (Ti − To ≥ 10 K, night only by default) once they number ≥ 48 on ≥ 7 distinct UTC days. **Regenerated in v0.2 (O-45)** | 48 qualifying night hours on 7 UTC days plus 9 hours with Ti − To = 5 K at f 0.5 → f **0.705**, status `updated`, 48 hours, 7 days. If the Ti − To filter is skipped: 0.700 (so the test detects it). 47 qualifying hours on 7 days → **None** (status `none`). 48 qualifying hours on only 6 days → **None** | exact | §P DPs; D-05 [R3-01, R3-09] |
| V20 Published RHcrit forms (EG-2) | °C Eq. 6-2a vs °F Eq. 6-2b over all 64 sign patterns | Best pattern (−, +, −) in both; max difference 0.02705 %RH; second best 30.620 (0.5 °C grid) / 30.635 (0.01 °C grid); °F at 68 °F → 80.013, at 44.6 °F → 84.996 | printed | [ASH-E-03, ASH-E-04] PROVEN (primary) |
| V27 Calibration persistence; frost | Calibrated f kept through a month with no qualifying hours (status `kept`); error ranges 0.64–0.76 / 0.58–0.82 at ΔT 10 K; frost point vs dew point | As V27 | exact / printed | D-05 DPs; [R3-30] |
| V24 Ground-coupled C vs T_g (**outdoor-missing, partial** case) | Partial and collapsed C | Room 21 °C / 50 % (Td 10.18), outdoor missing. T_g −3 or 8 °C → C **partial**: M_C 4.554 after 30 days, M_L 0.0, `risk_possible` on with `partial: true`, M_C passed to the verdict as None → `uncertain`. T_g 27 °C → **collapsed** to L, `risk_possible` off, verdict `uncertain` | exact (printed) | D-05, D-06; canonical §B, §L (SO-5) |
| V28 Crawl cold bound | t_cold = min(air, T_g, T_f, joist candidate, room-above candidate) | Crawl 24 °C, To_cold 30 °C: T_g 15 → 15; T_g 22 → 19 (joist candidate); T_g 22 with room above 20 → 19. Crawl 12 °C, T_g 15, To 0 → 6 (T_f) | exact | D-05 (SO-3); joist candidate [R3-43] INFERRED, offset DP |
| V25 Range handling | Canonical §E | To −50, Ti 20, f 0.70 → Ts −1.0 → decline (M 0.999867 from 1.0); probe 70 °C → held (M 1.0, held_hours 1); attic air 65 °C → C held (e None); attic air −50 °C → decline; Ts −50 → decline | exact | Canonical §E (SO-2, O-05) |
| V26 Learned T_g | One-harmonic fit; ≥ 365 valid days; no calendar | 36-day gap at the trough: harmonic bias 0.0 K (a plain mean would be biased 0.535 to 2.141 K); 364 days → None; north and south twins both 10.0 | 1e-9 | D-06; [R3-33] INFERRED |
| V29 Probe frozen; flag persistence | Canonical §F; NEAR_GRADE_COLDER 3-day persistence | Stuck probe while air cycles 3 K → frozen; steady space (all still) → **not** frozen; under 24 h → not frozen. Flag: T/F/T/F never raises; T/T/T raises; holds through T/T/F | exact | DPs; canonical §F |
| V40 Verdict function and glue contract | D-04 as implemented by the math section (§M.10 with the dead branch removed), plus the canonical §B glue contract | All V40 rows, including: crawl L 0.5 / C 0.8 → low, `bounded`; attic L 0.5 / C 0.8 no probe → `uncertain`; room on slab L 0.5 / C 0.7 → low, `bounded`. **Glue contract:** exterior room, outdoor lost for 4 h after valid E (stored M_E 0.4): L 0.5 → `uncertain`; L 2.5 → `elevated`, `at_least`. Crawl with a stale probe (stored M_E 3.5), L 0.5, C unavailable → `uncertain`. Crawl L 0.5, partial C 0.5 → `uncertain`. Below-grade L 0.5, collapsed C 0.5 → `uncertain`. **Ground contact not_sure:** L 0.5 / C None → `uncertain`; L 0.5 / C 0.7 → low, `bounded`. Deleted rule-3 branch: reachable band pairs **0** | exact | D-04 (SO-4); canonical §B; see T3.5 |
| V42, V43 Downtime and backfill | HA stop cuts every hold; canonical §H backfill | V42: hour 11 invalid with the cut. V43 (steady sensor, refresh every 50 min, unchanged value, 6 h, one recorder row): live **6** valid hours; §H backfill with `last_reported_ts` (normative) **6**; row with `last_reported` NULL and no later report **2**; "hold to 24 h" **6** is a documentation vector of the change-only hazard and is **not product behavior**; ambiguous hours of the steady row (kind 3, T4) **4**. Silent-then-re-report (documentation): reports at 0 and 50 min, silence, the same value at 5 h 00 and 5 h 50, one recorder row → live valid **4**, backfill valid **6**, ambiguous **4**, mismatched hours outside the ambiguous set **0** | exact | D-11; canonical §H; Math §M.13 restart guarantee; see T4 H-15 |
| V18, V18b Store round trip | Hour-boundary and mid-hour restart | Identical M (string compare) | bitwise | D-11 |
| TV-SALT | Stored reference constants: NaCl 75.47 / 75.29 % and MgCl2 33.07 / 32.78 % at 20 / 25 °C; KCl at 20 °C only (85.11 %) | exact match; no KCl 25 °C value present | exact | [R7-21, R7-22] PROVEN; KCl at 25 °C absent (spot-check R7-23) |

- V14 shares V48's cf 2.0 / 1.25 points.

---

### T3. Core property tests (pytest + hypothesis)

**Hypothesis settings**
- CI profile: `derandomize=True`, with fixed example counts, so runs are reproducible.
- A nightly workflow runs a random-seed profile with 10× more examples (TP).
- Every shrunk counterexample is committed as an `@example`.

**Generator exclusions.** Inputs within 1e-9 (TP) of any branch edge are excluded:
- RHs = RHcrit;
- Ts = 0 °C;
- Ts = 50 °C;
- To = Ti;
- the RHcrit joins at Ts = 20 °C (VS/S) and 7 °C (MR/R) [ASH-E-03, ASH-E-05];
- the k1 switch at M = 1 [ASH-E-11];
- k2 = 0 at M = Mmax;
- the band edges M = 1, 2, 3 (2, 3, 4 with the shifted option);
- the near-boundary edges |M − edge| = 0.5.

Reason: float rounding at an edge can legitimately flip a branch. Each edge has its own dedicated vector instead: V04, V47, TV-GROWTH-K, V12, V40 and V-8.

#### T3.1 Units and conversion

| ID | Property | Assertion | Source / label |
|---|---|---|---|
| P-U1 | Unit identity | The same physical series fed in °C, °F, K, or a random mix per input gives identical M, RHs, Ts, Td and verdict | \|ΔM\| ≤ 1e-9; temperatures ≤ 1e-9 relative (TP). D-08, [R8a-05] |
| P-U2 | Delta conversion | A margin in °F = 1.8 × the margin in °C, with no +32 offset, for all values including negatives and 0. The same holds for every temperature-difference setting (tolerance, calibration ΔT, regime band, `joist_offset`, `probe_frozen_movement`) | 1e-12 (TP). D-08 INFERRED |
| P-U3 | Bad values | NaN, ±inf, non-numeric, RH < 0 or > 100, RH unit not %, or a temperature outside its role's plausibility range (canonical §E) → input None (INPUT_INVALID), never 0.0. A value inside the plausibility range but outside the Magnus range is **not** invalid (P-U7) | Always. D-08 (SO-2), D-10, [R8a-05] |
| P-U4 | Zero is a value | Inputs of exactly 0.0 °C, 0.0 °F and a 0.0 margin are kept, not treated as missing | Always. [R8a-09] (the core bug this avoids) |
| P-U5 | No truncation | No output is integer-truncated; surface RH keeps ≥ 2 decimals internally | Always. [R8a-04] |
| P-U6 | No pressure input | Core signatures have no pressure or elevation parameter; no output is a humidity ratio or enthalpy | Static + runtime. D-08, [R7-18, R8a-31] INFERRED |
| P-U7 | Magnus range only on e_w arguments | Over random inputs, e_w() is never called with an argument outside −45 to +60 °C; To and T_g are never Magnus-checked; Ts ≤ 0 °C never calls e_w or ln | Always. Canonical §E [R3-30, ASH-E-09] |

#### T3.2 Monotonicity and bounds

| ID | Property | Source / label |
|---|---|---|
| P-M1 | At fixed vapor pressure, RHs falls strictly as Ts rises | [R3-32, R7-41] INFERRED |
| P-M2 | At fixed T > 0 °C, with RHs above RHcrit and M below Mmax, the hourly growth increment rises with RHs | [ASH-E-06, ASH-E-08] INFERRED: the −13.9 ln RHs term, and dMmax/dx = B − 2Cx > 0 for all four classes at x ≤ 1 [ASH-E-11] |
| P-M3 | 0 ≤ M ≤ 6 for every series, every hour | Floor [ASH-E-01] PROVEN; ceiling from the 0-6 scale [R2a-02] INFERRED |
| P-M4 | In an unfavorable or held hour, M never rises | [ASH-E-09] PROVEN; hold DP |
| P-M5 | With f in [0, 1], the estimated Ts lies between To and Ti | [R3-04] INFERRED |
| P-M6 | Critical surface temperature: (a) **at least one** root exists in [max(Td, 0), 60 °C] whenever Td > 0 and the function returns a value; (b) the returned value is the **warmest** sign change (checked against a 1e-5 K scan near the joins, TP); (c) within one RHcrit branch the root is unique; (d) the value rises with air dew point at a fixed class, except within 0.01 K of a join | (a, b) V47; INFERRED/DP. (c) V13 scan; INFERRED. (d) INFERRED. Multiple roots exist only across the join step [ASH-E-03, ASH-E-05]; V45 bounds the effect at 0.0081 K (VS) and 0.0024 K (MR) |
| P-M7 | **Reported, not asserted.** Over random paired runs where L's Ts lies in C's band, report: how often M_L > M_C; the maximum M_L − M_C; and the excess counted per τ_C-reset event, compared with 6 × 0.00133 × k3 = 0.00798·k3 per reset [ASH-E-09] | D-03. V46 shows two mechanisms: (a) a favorable C candidate with ΔM = 0 resets τ_C while L sits in its zero-decline window [ASH-E-07, ASH-E-09]; (b) the k1 drop at M = 1 for S, MR and R [ASH-E-11]. Both follow from D-03's own statement that decline is not monotone in the timer. **Resolved (O-28):** a "favorable" C hour with ΔM = 0 keeps resetting τ_C, matching ASHRAE's single-surface definition [ASH-E-09]; M_L > M_C is reported |
| P-M8 | Random in-band surface trajectories against M_C: **report** the exceedance rate and the maximum exceedance; do not assert | D-03. C is a "cautious envelope", not a proven bound [ASH-E-09, R2a-11] |
| P-M9 | Changing the sensor-tolerance setting changes only the tolerance attributes, never M in any series and never confidence | D-03, D-12; canonical §C has no tolerance input, so the D-12 / D-03 clause "tolerance feeds confidence" is not implemented. **SO-8 (b) approved by the owner** (O-01; T12); Math §M.7 reads "feeds only the tolerance attributes" |

The P-M7 and P-M8 reports are uploaded by the nightly workflow. The README limitation text quotes their maxima ("C can be exceeded by up to …") (O-51).

#### T3.3 Freshness, staleness and gaps

| ID | Property | Assertion | Source / label |
|---|---|---|---|
| P-S1 | Stale boundary | Sensor `last_reported` age of 2 h − 1 s → valid; 2 h + 1 s → None. Weather/outdoor: 3 h ± 1 s. Strict ">". The limit is read from options, so a user-set limit moves the boundary | D-10 DPs. Basis: one vendor's sensor reports at least once an hour when steady [R7-07, a **single-vendor example**, not a property of all sensors]; 2 h allows one missed report (INFERRED). Slow reporters: see H-24 and VM-13; default under review (O-22) |
| P-S2 | Frozen boundary | Air pair: T and RH both unchanged for > 24 h → None; only one unchanged → valid. Probe and duct probe: canonical §F (S-22). Weather: converted temperature attribute unchanged for > 24 h → None | D-10 DP (the joint test reduces false alarms in stable spaces); canonical §F |
| P-S3 | Never zero | Over random event streams with random dropouts, no output is ever 0.0 where any required input was invalid. Outputs are None | D-10, D-17 |
| P-S4 | No freshness check on configuration reads | Material, T_g, presets, calibrated f and tolerance never go stale | D-10 |
| P-S5 | Hour validity | An hour with < 30 min of fresh coverage of any required input is invalid; exactly 30 min is valid (V16: 1,500 s → invalid) | D-09 DP |
| P-S6 | Gap pause | Across an invalid hour, M is unchanged in all series (no growth, no decline), and the hours-since-favorable timers do not advance | D-11. Neither direction is evidenced: carrying values forward invents growth, counting gaps as dry invents decline [R7-30]; no published guidance [R7 not-found] |
| P-S7 | Time-weighted means | Hourly vapor pressure is the time-weighted mean of e, not computed from mean RH. A two-state hour where the two methods differ by more than 1e-6 hPa (TP) | D-09 INFERRED; V16 |
| P-S8 | Probe fallback | When the probe goes stale or frozen, the surface method falls back to the next one in order and the flag (INPUT_STALE or INPUT_FROZEN) is set | D-05, D-17 |
| P-S9 | HA stop cuts holds | A held value never crosses an HA stop time | D-11; V42 |
| P-S10 | Held hours are covered | An out-of-range hot or out-of-range-air held hour counts as covered for DATA_GAPS and confidence step 2, and never sets `data_problem` | Canonical §E, §C |

#### T3.4 Time, hemisphere and restart

| ID | Property | Assertion | Label |
|---|---|---|---|
| P-T1 | Hemisphere / calendar independence | Take a 2-year synthetic series (TP): sinusoidal outdoor temperature, and indoor from a simple heating/cooling model. Run A starts at 2025-01-01T00:00Z. Run B uses identical sample values with every timestamp shifted by **4,392 h** (183 × 24, a whole number of UTC days so daily-mean bins align; TP). Run B's cold season therefore falls mid-year. Every output indexed by hours-since-start is identical (bitwise expected; assert ≤ 1e-12, TP). This includes T_g after the warm-up (≥ 365 valid days, each with ≥ 22 valid hours, within ≤ 405 days; V26) | D-06, D-21 |
| P-T2 | Time-zone and DST independence | The same UTC series with the HA time zone set to (a) a zone with DST, (b) a southern-hemisphere DST zone, (c) a half-hour offset, (d) a 45-minute offset gives identical outputs | D-09 |
| P-T3 | Clock jump | The clock jumps backward 3 h and forward 5 h (TP). No processed hour is re-run; skipped hours are gaps (P-S6) | D-09, D-11 |
| P-T4 | Serialize round trip | Serialize the full core state at a random hour and mid-hour, restore and continue. Every later output is identical to an uninterrupted run (≤ 1e-12, TP; V18, V18b). The serialized state covers every core-held field of the canonical §H Store layout (T14) | D-11; canonical §H |
| P-T5 | Thermal regime from data | The site regime follows canonical §G only (To_24 vs Tref_24), and the per-space engine gate follows To < Ti per hour. No code path reads the month, day-of-year or season | D-05, D-21; canonical §G |

#### T3.5 Verdict truth table (exhaustive and generated, not sampled)

**Inputs to `verdict()` (canonical §B glue contract, verbatim in T14).** M_E is E's M only if E had a valid method this hour; M_C is C's M only if C was computed this hour from a FULL cold bound and was not collapsed. A stored M from earlier hours is never passed. The tests generate these inputs through the glue function (`glue_verdict_inputs()` in the reference), not by hand.

**Room terms (one definition, used identically in canonical §A raise conditions as amended in repair round 2 (pending arbiter; see T14 §A note), §C step 1, §L and every test here)**
- **Interior room:** room or bathroom with `exterior_surface` = no AND ground contact = none. E = L (method `room_air`), AIR_ONLY, cap medium.
- **Exterior-surface room:** room or bathroom with `exterior_surface` ≠ no (yes or not_sure) AND ground contact = none. E by probe > calibrated f > design preset while To < Ti; E = L with OUTDOOR_NOT_COLDER when To ≥ Ti; E None without a valid outdoor source.
- **Ground-coupled room:** room or bathroom with ground contact below_grade, slab or not_sure, whatever `exterior_surface` says. Bracket path; E is probe only (D-05). Never AIR_ONLY, OUTDOOR_NOT_COLDER or SURFACE_ESTIMATED.
- **Exception (canonical §A as amended in repair round 2, pending arbiter; Surface §5.11 `hidden_interface_cooled_wall` row):** `hidden_interface_cooled_wall` is raised for **any** room or bathroom with `exterior_surface` ≠ no, including ground-coupled rooms, in hours with To ≥ Ti. This widens ledger §A / C-23 ("exterior-surface room or bathroom") under the room terms above. Reason: its mechanism sits behind the above-grade outside wall [R6b-19, R9a-03], which slab-on-grade rooms also have; the flag is kind M and gates nothing (INFERRED).

**Rule precedence**, as implemented by the math section's `verdict()` (§M.10 with the unreachable `elif bC == "low" and not kind.attic` branch removed; V40). Space kinds follow the canonical §B kind table. It is tested in this order:
1. **Air invalid** (M_L None) → `unavailable`. (D-17)
2. **Valid probe** and M_E available → band(E), `band_source` `measured`. A valid probe overrides rules 6 and 7 and the no-outdoor-source guarantee (V-7).
3. **Room path** (room or bathroom with ground contact none) with M_E available → band(E), `band_source` = E's method (`calibrated`, `design` or `room_air`).
   - An exterior-surface room with no valid outdoor source and no valid probe has no E this hour (D-05), so M_E is None and it falls through to rule 4, even if a stored M_E exists (V40 glue rows). With a valid probe it already took rule 2.
4. **M_C None** (C unavailable, partial or collapsed) → band(L) with `at_least` if band(L) ≥ watch; otherwise `uncertain`. `band_source` `bracket`.
5. **M_C available** (D-04 rule 3 as reworded, pending SO-4):
   - (a) band(L) = band(C) → that band. The qualifier is `bounded` when that band is low.
   - (b) Otherwise, band(L) ≥ watch → band(L) with `at_least`.
   - (c) Otherwise → `uncertain`.
6. **Override:** attic without a valid probe → never `low` (becomes `uncertain`). [R4b-30]
7. **Override:** ground-coupled, no valid probe, M_C None → never `low`. This is defensive. [R2a-45]

**Deleted branch (ledger C-36; SO-4, O-07).** The former rule "bands differ and band(C) = low, not attic → low with `bounded`" could never be reached: C ≥ low always, so "bands differ and band(C) = low" means band(L) ≥ watch, which (b) has already caught. This holds whatever the order of M_L and M_C (V46 shows M_L > M_C is possible). The branch is removed from the verdict function and from D-04's wording. `bounded` arises only through 5(a). A probe-less crawl can show `low, bounded` only when C (with the SO-3 candidates) is itself low.

**Dimensions enumerated**
- band(L): 4 values.
- band(E): 4 values, or unavailable this hour (including "stored M_E exists but E had no valid method this hour").
- C state this hour: full (4 band values), partial (outdoor missing with T_g present), collapsed (T_cold ≥ Ti), or unavailable.
- Space configuration:
  - room or bathroom × `exterior_surface` (yes / no / not_sure) × ground contact (none / below_grade / slab / not_sure);
  - crawl × (sealed / vented / hybrid / unknown) × `room_above` (linked / not linked);
  - attic × (vented / unvented / unknown);
  - below-grade;
  - garage.
- Probe: absent, valid, stale or frozen (stale and frozen = absent for the verdict, plus INPUT_STALE or INPUT_FROZEN).
- T_g: present / absent.
- Outdoor: present / absent / not colder.
- Air: valid / invalid.

**How the table is built and checked**
- An independent `availability()` function in `tests/core/reference_impl.py`, written from D-05, D-06, D-17 and canonical §B / §L, marks which series exist for each configuration. Combinations it rules out are skipped and counted, not tested. Examples:
  - E present for a crawl without a probe;
  - C present for a ground-coupled space without T_g;
  - E ≠ L for a room with ground contact none and `exterior_surface` = no;
  - E present without a fresh probe for a room or bathroom with ground contact ≠ none, whatever `exterior_surface` says.
- Expected verdicts come from an independent implementation of the precedence list above.
- A hand-written, human-reviewed `tests/core/verdict_cases.csv` (about 70 rows, TP, including every V40 row and the glue-contract and not_sure rows) pins the important cases. Both sources must agree with `core/verdict.py`.
- Flags are checked in the same pass (raise rules from the Surface §5.11 catalogue, canonical §A as amended in repair round 2, pending arbiter; T14 §A note):
  - crawl hybrid → both the ventilated and the sealed flag sets;
  - sealed, hybrid and unknown crawl → HIDDEN_INTERFACE;
  - attic without a fresh probe → NIGHT_SKY;
  - garage → NO_SPACE_DATA and LIQUID_WATER;
  - bathroom → LIQUID_WATER (always);
  - E method calibrated or design this hour → SURFACE_ESTIMATED (off for measured and room_air hours);
  - ground-coupled space (canonical §B kind table) or garage without a fresh probe → GROUND_COUPLED_NO_PROBE (off with a fresh probe);
  - crawl without a fresh probe while C (full or partial) is computed → RIM_ESTIMATE;
  - interior room without a fresh probe → AIR_ONLY; never for a ground-coupled room (slab, below_grade or not_sure ground contact with `exterior_surface` = no → no AIR_ONLY, GROUND_COUPLED_NO_PROBE on);
  - exterior-surface room without a fresh probe in a To ≥ Ti hour → OUTDOOR_NOT_COLDER; a ground-coupled room with `exterior_surface` = yes in the same hour → no OUTDOOR_NOT_COLDER, no E;
  - SURFACE_ESTIMATED only in exterior-surface rooms (the only spaces with a calibrated or design method); never in a ground-coupled room with `exterior_surface` = yes;
  - `hidden_interface_cooled_wall` in To ≥ Ti hours for every room or bathroom with `exterior_surface` ≠ no (any ground contact); off when `exterior_surface` = no.

| ID | Rule under test | Source |
|---|---|---|
| V-1 | band(L) = band(C) → that band; `bounded` if low | D-04 (SO-4, O-07); V40 crawl L 0.5 / C 0.8 |
| V-2 | band(L) ≥ watch and bands differ → band(L) with `at_least` | D-04 |
| V-3 | **No third branch exists.** The verdict function has no "bands differ, band(C) low" branch, and V40 finds 0 reachable band pairs for it | D-04 rule 3 as reworded (SO-4, O-07); ledger C-36 |
| V-4 | Otherwise → `uncertain` | D-04 |
| V-5 | Ground-coupled space: never `low` from L alone. With M_C None (no T_g; no outdoor source, so C is partial (V24); or C collapsed), never `low` | D-04 rule 5, D-06, [R2a-45]; canonical §B |
| V-6 | Attic without a valid probe: never `low` under any input, including L = C = low | D-04 rule 4, [R4b-30] |
| V-7 | Exterior-surface room without an outdoor source and no valid probe: never `low`. It is `uncertain` unless band(L) ≥ watch, which gives `at_least`. With a valid probe, rule 1 applies (band(E), `measured`) and `low` is possible (V-11) | D-05, D-17; V40 exterior bathroom rows |
| V-8 | Band edges: M = 1.00 → low; 1.0001 → watch; 2.00 → watch; 3.00 → elevated; 3.0001 → high | [R2a-42, R2b-17] edges PROVEN; low at exactly 1.00 is an INFERRED convention; the split at 3 is INFERRED [R2a-02, ASH-E-02] |
| V-9 | \|M − edge\| < 0.5 → NEAR_BOUNDARY with the attributed wording: "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown." (canonical §A / §A2, §J). Strict: M 1.5 → off, 1.6 → on (V40). No hysteresis: crossing an edge back and forth changes the verdict each time. NEAR_BOUNDARY never counts toward Result limited or confidence. No bare `model_error` attribute exists | D-04, [R2a-13]; SO-4 (O-08) |
| V-10 | Non-interior band shift: off by default. When on, the edges move to 2 / 3 for crawl, attic and garage only [R2a-42]. The third edge at 4 is **INFERRED** (it extends D-04's split at 3; R2a-42 has a three-level scheme only) | D-04 |
| V-11 | Valid probe overrides rules 6 and 7 and guarantee V-7 (V40 attic probe E 0.5 → low / measured; an exterior-surface room with a valid probe and no outdoor source takes precedence item 2 → band(E), `measured`, so `low` is possible) | D-04 |
| V-12 | Glue contract: a stored M_E or M_C from earlier hours is never passed to the verdict. Exterior room with outdoor lost for 4 h after a valid E (stored M_E 0.4): L 0.5 → `uncertain`, L 2.5 → `elevated, at_least`. Crawl with a stale probe (stored M_E 3.5), L 0.5, C unavailable → `uncertain`. Partial or collapsed C with L 0.5 → `uncertain` | Canonical §B; V40 glue rows; D-04, D-17 |
| V-13 | Ground contact not_sure: kind = bracket, ground-coupled. L 0.5 / C None → `uncertain`; L 0.5 / C 0.7 → `low, bounded` | Canonical §B kind table (SO-3, O-06); V40 |

#### T3.6 Fail-direction table (D-17): one test per row

| Test | Condition | Assertion |
|---|---|---|
| F-1 | Air T or RH invalid | Risk and index None (unavailable); series paused; reason INPUT_*; never 0, never `low` |
| F-2 | Outdoor missing | E and C outdoor parts off; exterior-surface room without a valid probe `uncertain` unless band(L) ≥ watch (stored M_E not passed, V-12); NO_OUTDOOR_SOURCE; ground-coupled C partial: advances series C, drives `risk_possible` with `partial: true`, passed to the verdict as None (V24) |
| F-3 | To ≥ Ti in an hour, exterior-surface room (T3.5 terms) without a fresh probe | E = L that hour; OUTDOOR_NOT_COLDER set (never in a ground-coupled room, which has no E without a probe); its text says surfaces cooled by air conditioning or by the ground are not covered [R8a-15, R4b-23]; confidence capped at low that hour (canonical §C) |
| F-4 | T_g missing | Ground-coupled C unavailable; GROUND_REF_MISSING; verdict not `low` |
| F-5 | Probe stale | Falls back to the next method; INPUT_STALE on the probe; the method attribute changes |
| F-6 | Gap | Paused (P-S6) |
| F-7 | RH > 80 % | SENSOR_RANGE flag only; no index value changes [R7-04, R7-08, R7-12] |
| F-8 | Ts > 50 °C | Hour held: M and timer unchanged; counted as covered; `out_of_range_hot` (D-08 DP; fungi grow at 0-50 °C [R1-17, R2b-06]; no VTT upper limit found [R2 not-found]) |
| F-9 | **Deleted in v0.2** (ledger C-01: the D-02 contingency path does not exist). The ID is not reused | — |
| F-10 | Ts ≤ 0 °C | Decline only, never growth and never a hold [ASH-E-09, R2a-19]. BELOW_FREEZING |
| F-11 | Range handling (canonical §E; V12, V25) | Ts ≤ 0 °C, including below −45 °C → decline. Ts > 50 °C, including above +60 °C → held. Air T valid but outside the Magnus range [R3-30] → e = None: L declines if Ti ≤ 0, else held; E and C held, unless the whole C band is ≤ 0 °C → decline; Td, RHs and critical temperature unavailable or unknown with reason `out_of_range`; flag `out_of_range_air`. To at any plausible value is used as is. Values outside the plausibility ranges (DP) → INPUT_INVALID → paused for the series that need that input. OUT_OF_RANGE is kind I and never sets `data_problem`. **This changes D-08 ("outside −45 to +60 → invalid") and needs the owner's sign-off (SO-2, O-05).** |

#### T3.7 Surface, space and diagnostics (core)

| ID | Property | Source / label |
|---|---|---|
| S-1 | C's outdoor cold side = min(hourly To, trailing 24-h mean To). The 24-h mean needs ≥ 18 valid hours (DP); otherwise the hourly To is used | D-05 DP [R8a-17] |
| S-2 | Per-space C cold bounds match the Surface §5.3.1 table: exterior-surface room or bathroom T_f(Ti) (f_C 0.50) while To_cold < Ti; below-grade type and below_grade / slab / not_sure ground-contact rooms min(Ti, T_g, T_f(Ti)) (T_f for slab rooms only if `exterior_surface` ≠ no); crawl min(T_crawl, T_g, T_f, joist candidate, room-above candidate); attic min(T_attic, To_cold); garage min(T_garage, T_g, T_f). Rooms and bathrooms with ground contact none and `exterior_surface` = no have no C (E = L). T_cold is clipped to ≤ Ti; T_cold ≥ Ti → collapsed to L | D-05 (SO-3); V24, V28 |
| S-3 | f models are used only when To < Ti (regime gate); the warm side is F-3 | D-05 [R8a-15] |
| S-4 | Calibrated f applies only in exterior-surface rooms (room or bathroom, `exterior_surface` ≠ no, ground contact = none). From a probe: median over the 30-day buffer of qualifying hours (valid, Ti − To ≥ 10 K, night only by default; all hours if no sun entity), once they cover ≥ 7 distinct UTC days AND number ≥ 48 (DP; Surface §5.5.2). 47 hours → None. Kept when a later window does not qualify; replaced only by a newer qualifying calibration, a user entry or `clear_calibration`. f outside (0, 1] is rejected | D-05; canonical §P; V19 (regenerated, O-45), V27 |
| S-5 | `record_surface_reading`: one reading is a spot check only. Calibration happens only after ≥ 3 **qualifying readings on different UTC days** (DP). Readings with Ti − To < 10 K do not qualify. In any other space (ground-coupled rooms included) readings are spot checks only and never set f | D-05; canonical §P |
| S-6 | cf ↔ f: f = 1/cf on input; the diagnostic "equivalent HA calibration factor" = 1/f; cf = 0 rejected; cf ≥ 1 maps to f = 1/cf | D-05 [R3-09, R8a-08]; V48 |
| S-7 | Raw RHs > 100 → 100, with the condensation flag | D-08 [R3-32, R7-41]; V12 |
| S-8 | Which Ts the surface entities use and condensation availability follow canonical §L (verbatim in T14). Where E is available: `condensation` on when Ts ≤ Td (Ts > 0 °C) or Ts ≤ frost point (Ts ≤ 0 °C), `kind` dew/frost (V27). Probe-only space without a fresh probe and C computed: surface entities show C's T_cold with method `bounded`, `condensation` **unavailable**, `condensation_possible` on T_cold ≤ Td (or frost point) with `partial`. E and C both unavailable: both unavailable | D-13 as changed by SO-5 (O-09); canonical §L; V27 |
| S-9 | T_g: an entered value (any unit) takes precedence over a learned one. Learned T_g needs ≥ 365 valid days, each with ≥ 22 of 24 h valid (≥ 90 %), within ≤ 405 days (DPs). No +1 °C. Missing → ground-coupled C unavailable | D-06 [R3-33, R3-36]; V26 |
| S-10 | NEAR_GRADE_COLDER when the trailing 30-day mean To < T_g on 3 consecutive UTC days; clears after 3 false days (DP) | D-06 [R3-39]; V29 |
| S-11 | VENT_ADDING_MOISTURE (vented, hybrid or unknown crawl): outdoor dew point > crawl air T, or > C's T_cold this hour. It needs outdoor RH; without it the diagnostic is unavailable, never "off" | D-16 [R4a-09, R4a-18] |
| S-12 | Outdoor air drier: outdoor Td < indoor Td; unavailable without outdoor RH. Gates the "ventilate" advice (H-22) | D-13, D-15 [R6a-18 to R6a-20] |
| S-13 | Bathroom dew-point rise = Td(bath) − Td(reference room); no threshold; unavailable without a reference room | D-16 [R4b-10] |
| S-14 | Duct condensation: duct probe T ≤ the space's air Td | D-13 [R4b-23] |
| S-15 | Wood EMC: from probe surface RH, or from air RH labelled "air"; never from the C series; RH > 95 % → None. Estimate from air is offered for crawl and attic only | D-13 [R5-02, R5-03]; V17 |
| S-16 | Hours above RHcrit over the last 720 clock hours, for C and E; invalid hours excluded | D-13 [R2b-25] INFERRED combination |
| S-17 | 30-day mean surface RH: disabled by default; "applies" only when the 30-day mean Ts is 5-40 °C | D-13 [R2a-16, ASH-E-02] |
| S-18 | Material defaults: crawl and attic VS; room, bathroom, below-grade and garage S. The soiled toggle maps MR to S. k3 options are exactly {0.1, 0.25, 0.3, 0.5, 1.0}, each with its source string. MATERIAL_ASSUMED is always on. All four classes are offered | D-07 [R2a-12, R2a-22, R2a-23, R2a-33, R5-34, R1-33, ASH-E-10, ASH-E-11] |
| S-19 | Attic: NIGHT_SKY on for an attic without a fresh probe, off with a fresh sheathing probe; C shown and driving `risk_possible` | D-05, D-16 [R4b-30]; ledger C-45 |
| S-20 | Garage: NO_SPACE_DATA and LIQUID_WATER always; confidence capped at low (hard cap) without a probe | D-05; canonical §C |
| S-21 | Site thermal regime per canonical §G (verbatim in T14). One test per state: `outdoor_colder` (d ≤ −2 K), `similar` (\|d\| < 2 K), `outdoor_warmer` (d ≥ +2 K), `unknown` (To_24 or Tref_24 None). Tref_24 with 17 hours of T_ref → None → `unknown`; with 18 hours → a value. Qualifying spaces: rooms and bathrooms with ground contact = none when any exist; all spaces otherwise. The 2 K displays as 3.6 °F. The regime gates nothing | D-13; canonical §G (DP) |
| S-22 | Probe frozen per canonical §F: `last_value_change` older than the frozen limit (24 h, DP) AND, over that window, the space air T range or the To range > `probe_frozen_movement` (1 K, DP) → INPUT_FROZEN and fallback. Steady space (air range ≤ 1 K, To absent or steady) → not frozen. Under 24 h → not frozen | D-10 (DPs); canonical §F; V29 |
| S-23 | HIDDEN_INTERFACE raised for the below-grade type and below_grade / not_sure ground-contact rooms or bathrooms only when `wall_covering` ≠ bare (not_sure counts as covered); never for slab rooms; always for sealed, hybrid and unknown crawls; never for vented crawls. `hidden_interface_cooled_wall`: any room or bathroom with `exterior_surface` ≠ no, whatever its ground contact (T3.5 room terms), only in hours with To ≥ Ti | D-16 [R4a-21, R4a-41, R6b-20, R6b-19, R9a-03]; ledger C-23 |
| S-24 | RIM_ESTIMATE raised for a crawl without a fresh probe only in hours when C (full or partial) is computed | Ledger C-34 [R3 not-found, R3-43] |
| S-25 | OUTDOOR_WEATHER_SERVICE raised when the site outdoor source is a weather entity and this hour's E (calibrated or design) or C uses outdoor T; off with a sensor source and in hours that use no outdoor T. Kind I: no confidence drop, not in RL | Canonical §A (SO-6); Surface §5.2 (representativeness NIR, O-53) |
| S-26 | Crawl candidates: joist candidate T_crawl − `joist_offset` (default 5 K [R3-43, DP]) used only when To_cold is None or ≥ T_crawl; room-above candidate used only when linked and below T_crawl. Exterior surface: `exterior_surface` = not_sure behaves exactly as yes; only no, with ground contact none (an interior room, T3.5 terms), gives AIR_ONLY and the medium cap (a ground-coupled room with `exterior_surface` = no is on the bracket path: cap low, no AIR_ONLY). **A slab, below_grade or not_sure room with `exterior_surface` = yes has no E without a probe** in every hour (To < Ti or To ≥ Ti): no calibrated or design method, no SURFACE_ESTIMATED, no OUTDOOR_NOT_COLDER, `mold_index` `series` = `room_air`, surface entities per canonical §L row 2 or 3, cap low; its C includes the T_f term | D-05, D-14 (SO-3); [R3-43, DP]; V28; canonical §B, §C, §L |

The surface section's own test list (Surface §5.13) is part of `tests/core`; where it and this table cover the same property, they are one test.

#### T3.8 Confidence, tolerance and history flags (core)

| ID | Property | Source / label |
|---|---|---|
| Q-1 | Confidence follows canonical §C (Surface §5.10 is the single definition; verbatim in T14). Step 1 method cap (interior room and exterior-surface room as defined in T3.5; a ground-coupled room is always a bracket verdict without a probe): fresh probe → high; calibrated f, or an interior room (E = L) → medium; design preset, exterior-surface room in a To ≥ Ti hour, or any bracket verdict → low; garage without a probe → low (hard cap); air invalid → none. Step 2: high also needs ≥ 720 h since `first_hour` and coverage ≥ 90 % over 720 h, otherwise the cap is medium; held hours count as covered. `none` only when the risk entities are unavailable | D-12 DPs [R2b-27, R2b-32]; canonical §C |
| Q-2 | **Unblocked.** Step 3: drop one level, once, never below low, if any code in `CONFIDENCE_DROP_SET` is active. The set is one DP tuple in `core/const.py`. The test is parametrized over **both** the literal D-12 set {INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, SENSOR_RANGE, HISTORY_SHORT, DATA_GAPS, HISTORY_BROKEN} and the CR-1 alternative (canonical §C), which proves CR-1 is a one-constant change. The product ships the literal set until SO-8 (O-01). Kind-I codes (including PARAMS_CHANGED, NEAR_BOUNDARY, HISTORY_APPROXIMATE, WARMUP_SKIPPED and OUTDOOR_WEATHER_SERVICE) never drop confidence | D-12; canonical §C; SO-8 |
| Q-3 | Tolerance attributes (low/high) on surface RH, dew point and critical surface temperature, by corner propagation. Default ±5 %RH / ±0.6 °C, editable. V13: 14.873 to 18.912 °C | D-12 [R7-42 method, R8b-10 values] |
| Q-4 | RH offset: stored per sensor and applied to the reading before vapor pressure, clamped to 0-100; a change raises PARAMS_CHANGED (RH offset is a `param_hash` member, H-4) | D-12 (clarification, resolved O-29; INFERRED) |
| Q-5 | Salt-check date stored and shown, with the WMO caution text [R7-15]; constants per TV-SALT | D-12 [R7-21, R7-22] |
| Q-6 | HISTORY_SHORT per canonical §N: on while (current hour index − `first_hour`) < 720; on at 719 elapsed hours, off at 720, whatever the number of valid hours. `first_hour` is reset by reset or Store restart; after recompute it is the first replayed hour. DATA_GAPS when 720-h coverage < 90 % (exactly 90 % → off). HISTORY_BROKEN after a gap > 72 h within the last 720 h (72 h → off, 72 h + 1 h → on); also set by Store restart | D-11 DPs [R2a-33, R7-30]; canonical §N |
| Q-7 | SENSOR_RANGE when air RH > 80 % (80.0 → off), or air T outside a user-entered rating (`air_sensor_rating_min` / `air_sensor_rating_max`); attribute `sensor_range_reason` ∈ {humidity_above_80, temperature_outside_rating} on `result_limited` (its host entity, HA §7.11.1; H-26), present only while SENSOR_RANGE is active | D-12 [R7-04, R7-08]; SO-3 (fields) |

---

### T4. HA integration tests (pytest-homeassistant-custom-component)

**Harness**
- Fixtures:
  - `hass`;
  - `enable_custom_integrations`;
  - `hass_storage`;
  - `freezer`;
  - `recorder_mock`, which must be requested **before** `hass` in the test signature.
- Helpers from `pytest_homeassistant_custom_component.common`: `MockConfigEntry` and `async_fire_time_changed`.
- HA PLATFORM (O-37): fixture and helper names, the subentry API (O-35) and the order rule must be verified against the pinned package version. CI runs the suite on the declared minimum (2025.11.0) and on the latest release (T6).
- All entity IDs in tests use the `mw_test_` prefix (G-2).

| ID | Area | Test | Pass |
|---|---|---|---|
| H-1 | Config flow, minimum | Site entry with no fields; one space with only the required fields (type, name, air T, air RH; plus ground contact for room and bathroom, which has no preselected value) | Entry loads; entities created; every omitted optional input shows its documented fail direction (D-14, D-17). A room or bathroom form submitted without ground contact is a form error |
| H-2 | Config flow per space type | Room/bathroom: `exterior_surface` yes / no / not_sure (not_sure behaves as yes) with the exact question text "Does any wall, ceiling or floor of this room face outdoors or an unheated space (attic, crawl space, garage, open area under the floor)?"; ground contact none / below_grade / slab / not_sure (Required, no preselected value; not_sure maps to below_grade); `wall_covering`; probe. Exterior-surface rooms only (`exterior_surface` ≠ no AND ground contact = none): `spot_preset`, and `calibration_night_only` (default on) and `clear_calibration` in Space reconfigure → Calibration; a room or bathroom with ground contact ≠ none is never offered them (D-05: E is probe only). Crawl: `crawl_type` option keys sealed / vented / hybrid / unknown (default `unknown`, en label "Not sure"; no `not_sure` key, D-14), and the help text tells raised-floor, pier or skirted under-floor spaces to choose `vented` (O-04); optional `room_above` (select from this site's room and bathroom spaces); `joist_offset` (temperature difference, default 5 K [R3-43, DP]) in Space reconfigure → Space details. Attic: vented / unvented / unknown. Garage; below-grade. Every type: `air_sensor_rating_min` / `air_sensor_rating_max` (optional, absolute, user's unit) in Space reconfigure → Sensor accuracy; `equipment_entity` / `near_equipment`, `wood_mc` (with `wood_mc_measured`), `probe` and `duct_probe`. Bathroom only: `reference_space`. Site options → Freshness: `probe_frozen_movement` (temperature difference, default 1 K, DP) | Each type asks exactly its questions; stored values match; delta fields store K and display ×1.8 in °F (D-14 as changed by SO-3, O-04, O-06) |
| H-3 | Validation | Wrong unit (RH not %, temperature not a temperature unit), non-existent entity, same entity for T and RH, cf = 0; T_g outside the outdoor plausibility range after conversion (error `ground_reference_out_of_range`); air sensor rating outside the air plausibility range | Form errors with translated keys |
| H-4 | Options and reconfigure | Change, one at a time, every member and every listed non-member below (one case each; model version via a fixture Store with an older `model_version`) | PARAMS_CHANGED is raised exactly when `param_hash` changes (canonical §A). **The member list is defined once, in Math §M.13 (`param_hash`); HA §7.8 and this test point to it.** Members = user settings that change a series' M for the same recorded inputs: material class (including the soiled toggle), k3, model version, a **user-entered** f or cf, `spot_preset`, the site T_g entry (an entered value, or switching between entered and learned; affects every ground-coupled space), `joist_offset`, `room_above`, `exterior_surface`, ground contact, RH offset, the linked series inputs (air T, air RH, probe, the site outdoor temperature source), and the stale and frozen limits including `probe_frozen_movement`. For each member: M kept; PARAMS_CHANGED raised; hash updated (D-11). `clear_calibration` has two cases (Math §M.13 member 2): `clear_calibration` that removes a user-entered f or cf → PARAMS_CHANGED; `clear_calibration` that only drops an automatic calibration record → no PARAMS_CHANGED. **Non-members** (hash unchanged, **no** PARAMS_CHANGED): tolerance (P-M9); the outdoor RH entity; band scheme (it changes only the verdict bands, which apply at once, so a recompute would change nothing); `wall_covering`, `crawl_type` and `attic_type` (flags only); air sensor rating; `near_equipment` / `equipment_entity`; `reference_space`; `duct_probe`; `wood_mc`; `calibration_night_only`; automatic calibration updates (probe or spot readings) and learned-T_g updates (automatic or calibration-record changes, not settings; the ring records `method_e` and `tg_used` per hour) |
| H-5 | Repairs | Linked entity removed; linked entity changes to an invalid unit | Repairs issue raised; risk unavailable; Data problem on |
| H-6 | Bad inputs | Input set to `unknown`, `unavailable`, `"nan"`, `"abc"`; a temperature outside its role's plausibility range; stale (freezer advances past the limit with no report); frozen (24 h unchanged) | Risk/index entities unavailable; INPUT_INVALID / INPUT_STALE / INPUT_FROZEN; no entity state ever "0" or "0.0" from a bad input |
| H-7 | Data problem binary | During H-6, H-5 and H-31 | Stays available. On when any configured input role is INPUT_STALE, INPUT_FROZEN or INPUT_INVALID, or a linked entity is missing (Repairs); attributes `inputs` (role keys) and `codes`. **Never on** for OUT_OF_RANGE or SENSOR_RANGE (ledger C-35) |
| H-8 | last_reported | A sensor re-reports the same value every 50 min (TP) | Stays fresh. HA PLATFORM: `last_reported` semantics |
| H-9 | Mixed units and unit-system switch | One input in °F, one in °C, outdoor in K; then switch `hass.config.units` between metric and US customary | Temperatures display in the system unit via device_class; the margin entity has device_class TEMPERATURE_DELTA, keeps its registered unit and value across the switch, and converts ×1.8 with no offset when its display unit is changed (O-14, adopted); core values unchanged |
| H-10 | Elevation independence | Change `hass.config.elevation` | All outputs identical (D-08) |
| H-11 | Weather entity as outdoor source | Read temperature in the entity's own temperature unit; weather entity unavailable; weather temperature attribute unchanged > frozen limit while other attributes update | Correct value; `outdoor_status.source_kind` = `weather`; OUTDOOR_WEATHER_SERVICE raised in hours that use outdoor T (S-25); outage → F-2 behavior; unchanged temperature → INPUT_FROZEN (canonical §F). HA PLATFORM: weather attribute names (O-41) |
| H-12 | Hour close | Quiet sensors, heartbeat only | Hour closes within 60 s of the UTC hour boundary (D-09) |
| H-13 | Serialization | 1,000 state events (TP) plus heartbeats fired concurrently around an hour boundary | Exactly one close per hour per space; no exception |
| H-14 | Restart | Stop and start HA mid-hour with `hass_storage` | M, timers, accumulator, input trackers and last processed hour restored exactly; no RestoreSensor; index entities show Store values; instantaneous entities unavailable until the first valid hour. Store layout per canonical §H (verbatim in T14): exactly one Store per site entry (key `dlabs_hygrisk.<entry_id>`) with per-space sections keyed by `subentry_id`, and every listed per-space and per-site field round-trips unchanged, including the 720-row ring, calibration_samples, the persisted calibrated-f record, spot_readings, gap_log, flag persistence state (NEAR_GRADE_COLDER day history, PARAMS_CHANGED), daily_outdoor_means, outdoor_24h, tg_learned, tg_days, valid_days_in_window and the outdoor input tracker (canonical §H; SO-7, O-11) |
| H-15 | Recorder backfill | Unload the integration for 3 h (TP) while the recorder keeps recording, then reload. A control config entry fed by the same states stays loaded. Inputs include a steady sensor and one silent-then-re-report sensor (V43) | Every unambiguous hour (three ambiguous kinds, defined below) is identical to the control (≤ 1e-12, TP). Ambiguous hours are counted and reported, not compared; the silent sensor's live-stale hours are all inside the ambiguous set |
| H-16 | HA down | No recorder data for 3 h (HA stopped) | Those hours paused (gap), not backfilled; holds cut at the stop (V42). HA PLATFORM: stop timestamp after clean shutdown and crash (O-33) |
| H-16b | Outage longer than recorder retention | Unload for longer than `purge_keep_days` | Hours older than the retained history are paused; HISTORY_BROKEN when > 72 h. HA PLATFORM: default retention, believed to be 10 days (O-42) |
| H-17 | LTS warm-up | Opt-in warm-up from long-term statistics at first setup; then a source with no statistics or an unusable unit | Off by default; never used after first setup (D-11). Every warm-up hour sets `approx_bit` and counts in `approximate_hours`; HISTORY_APPROXIMATE raised while such hours are in the 720-h ring. Unusable statistics → WARMUP_SKIPPED, cleared when HISTORY_SHORT clears. Neither code drops confidence or drives Result limited |
| H-18 | Store migration and unreadable Store | (a) Load a committed v1 Store fixture with v2 code. (b) Corrupt the Store JSON. (c) A Store from a newer schema version | (a) M and timers preserved; new fields defaulted; version bumped. (b, c) Per canonical §H: the file is never overwritten; index and risk entities unavailable and the series paused; fixable Repairs issue `store_unreadable_<entry_id>` (ERROR) with one fix, "Start again from zero" (exact en text per §H; the newer-schema case adds "Saved history from a newer version will be discarded."). On confirm: M = 0 and τ = 0 for all series, `first_hour` = now, backfill from recorder retention, HISTORY_SHORT and HISTORY_BROKEN set. "Recompute from history" is not offered (SO-7 visibility, O-13; HA PLATFORM O-34, O-48) |
| H-19 | Actions | `record_surface_reading` (S-5): a reading outside the probe plausibility range is an error; a 70 °C reading is accepted (held). `recompute_from_history`: restarts every series at M = 0, τ = 0 and replays the ≤ 720-hour ring with the current parameters; clears PARAMS_CHANGED; sets `first_hour` to the first replayed hour; its result text is exactly "Recompute starts from zero and replays at most the last 30 days of stored data. Index accumulated before that is discarded, so the result can understate risk." Reset: see H-25 | As specified in D-05, D-11 and canonical §N, §P |
| H-20 | Entities | unique_id = entry/subentry ID + key; has_entity_name; translation keys; Advice state ≤ 255 characters (HA PLATFORM state-length limit); diagnostics disabled by default where D-13 says so | All hold |
| H-21 | Translations completeness | `translations/en.json` is generated from `strings.json` (`script/gen_translations.py`) and equal to it. Every flag code in the Surface §5.11 catalogue (canonical §A), including the variant keys `hidden_interface_cooled_wall`, `out_of_range_air` and `out_of_range_hot` and the v0.2 codes HISTORY_APPROXIMATE, WARMUP_SKIPPED and OUTDOOR_WEATHER_SERVICE, has its exact en text; every §A2 attribute reason (under `state_attributes`); every advice key (D-15), enum state, config step, error, action field and Repairs issue has a string. **No key exists for the reserved MATERIAL_CLASS_SUBSTITUTED.** Every flag text is ≤ 255 characters with no placeholders; `en-GB.json`, if present, has the same key set | No missing or unused keys (SO-6, O-10; HA PLATFORM O-36) |
| H-22 | Advice | Priority order (D-15); at most 3; footer always present with the exact en text "This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. A professional inspection is the reliable check."; "ventilate" key only when outdoor Td < indoor Td [R6a-18, R6a-19, R6a-20]; `add_outdoor_source` has the exact en text "This space has a surface facing outdoors or an unheated space, but no outdoor temperature is set. Add any outdoor temperature sensor or a weather integration to the site." (ledger C-04); every advice key carries one evidence grade from {field, lab, modeled, guidance, vendor} (US spelling; footer rows carry no grade); an `uncertain` verdict yields exactly one `measure_*` advice key, and it matches the space type (HA §7.17 priority 6) | All hold (ledger C-43, C-38) |
| H-23 | Unload / remove | Unload and remove entries | No leaked listeners or timers; Store file removed only on entry removal |
| H-24 | Slow-reporting sensor | A sensor that reports every 3.5 h (TP) while steady, with the default 2 h stale limit; then the stale-limit option raised to 5 h | First: INPUT_STALE, with reason text pointing to the stale-limit option, plus DATA_GAPS. After the change: valid; PARAMS_CHANGED (the stale limit is a `param_hash` member, H-4) (O-22) |
| H-25 | Reset with confirmation | (a) Pressing the **Reset index** button (EntityCategory.CONFIG, disabled by default) creates the fixable Repairs issue `confirm_reset_<subentry_id>` (WARNING) and changes nothing; pressing again does not duplicate it. Its fix flow resets only on confirm; a cancelled or ignored flow leaves M unchanged. On confirm: every series reset (M = 0, τ = 0), `first_hour` = current hour (HISTORY_SHORT set), PARAMS_CHANGED cleared, logbook "Mold index reset by button", issue deleted. (b) The `dlabs_hygrisk.reset_index` action requires `confirm: true`; missing or false is a schema error; it has no `series` field and resets all series; logbook "Mold index reset by action" | M changes only after confirmation (canonical §I). HA PLATFORM: button entities have no backend confirmation, so the confirmation lives in Repairs or the action schema; RepairsFlow support for custom integrations is O-34 (fallback: action-only reset, needs a D-13 note) |
| H-26 | Binaries | `condensation` and `condensation_possible` per canonical §L, with `kind` dew/frost and `partial` (S-8). `risk_elevated`: verdict ∈ {elevated, high}. `risk_possible`: band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed), attribute `partial`, unavailable when C is paused (§L). `result_limited` per canonical §D: on when any active code is in the RL set; attributes `flags` (every active code) and `limiting_flags` (active RL codes); flag detail attributes on `result_limited` (its single host entity, HA §7.11.1): `sensor_range_reason` while SENSOR_RANGE is active and `equipment_source` ∈ {checkbox, entity} while EQUIPMENT_HEAT is active, present whenever the code is active, even when `result_limited` is off (SENSOR_RANGE and checkbox-only EQUIPMENT_HEAT are not RL codes), absent otherwise; EQUIPMENT_HEAT counts only when entity-driven; NEAR_BOUNDARY never counts; never unavailable. `data_problem` per H-7 | Each turns on and off exactly at its rule. `result_limited` follows the CR-2 RL rule pending SO-1 (O-02); if SO-1 is rejected the test switches to the §D fallback |
| H-27 | Diagnostics | Every D-13 diagnostic entity exists with its default enabled state; all are unavailable (never 0) when their inputs are missing | All hold |
| H-28 | Site device | `ground_reference`: always available; state = T_g in use, or unknown while `source` = `none`; attributes `source` ∈ {entered, learned, none}, `days_of_data`, `valid_days_in_window`; no `coverage` attribute; T_g unit select uses `selector.temperature_unit` (celsius / fahrenheit / kelvin), defaulting to the HA unit system. `thermal_regime` per canonical §G (S-21). `outdoor_status`: attributes `source_kind` ∈ {sensor, weather}, `unit`, `last_report_seen` (a timestamp) | Values follow S-9, S-21 and ledger C-21, C-40 |
| H-29 | Freshness applies to measurements only | Configuration reads (options, T_g, presets) never raise INPUT_STALE | D-10 |
| H-30 | Hybrid crawl | Hybrid crawl configured | Both the ventilated (VENT_ADDING_MOISTURE eligible) and the sealed (HIDDEN_INTERFACE) flag sets are present [R6b-44] |
| H-31 | Range handling in the glue | (a) Outdoor −50 °C with a room at 20 °C; (b) attic air 65 °C; (c) a spot reading of 70 °C through `record_surface_reading`; (d) outdoor 61 °C and air 91 °C | (a) Valid hours, not INPUT_INVALID: an exterior-surface room at f 0.70 gets Ts −1.0 °C and E declines (V25). (b) Held hours, `out_of_range_air`, Td and RHs unavailable this hour, `data_problem` off. (c) Accepted (held). (d) INPUT_INVALID, hour paused for the series that need that input, `data_problem` on. The Magnus range is never checked in the glue (canonical §E; SO-2, O-05) |
| H-32 | Steady probe is not frozen | A slab probe steady for 48 h (TP) while the space air range is ≤ 1 K and To is absent or steady | Not frozen; method stays `measured`; no INPUT_FROZEN (canonical §F; ledger C-10) |
| H-33 | Critical surface temperature with no root | Air 20 °C / 20 % | `critical_surface_temperature` available; state unknown; attribute `reason` = `no_growth_temperature` with its §A2 text (V13). Unavailable only when the air inputs are invalid (ledger C-24) |
| H-34 | `mold_index` series rule and glue contract | Exterior room: valid E, then outdoor drops for 4 h. Crawl: stale probe; then partial C; then collapsed C | `mold_index` shows E's M with `series` = `estimate` while M_E is not None, otherwise L's M with `series` = `room_air`; `mold_risk` follows V-12; `index_cautious` shows C for full, partial and collapsed hours with attributes `partial`, `collapsed` and `cold_bound_source` ∈ {outdoor, outdoor_inertia, ground_reference, joist_offset, room_above, room_air} (the crawl T_f term reports `outdoor` / `outdoor_inertia`; no `rim_estimate` value; ledger C-40), and is unavailable while C is paused; `index_room_air` = L (canonical §B) |
| H-35 | `mold_risk` attributes | Drive each verdict rule once | Attributes `qualifier` (`at_least` / `bounded` / none), `band_source` ∈ {measured, calibrated, design, room_air, bracket}, `reason` (one of the 12 canonical §J keys, verbatim in T14), `reason_codes` (keys of all active codes). `mold_index` has `model_uncertainty` = `authors_lab_estimate` and no `model_error` attribute. `hours_by_method` keys are {measured, calibrated, design, room_air}; warm-up hours count only in `approximate_hours` (ledger C-14, C-40; SO-4) |
| H-36 | Calibration options | Exterior-surface room: `calibration_night_only` on, with a sun entity; then off; then `clear_calibration`. Then a slab room and a below_grade room, each with `exterior_surface` = yes, no probe, and three qualifying `record_surface_reading` calls | Daytime hours excluded only while on; `clear_calibration` removes the persisted f and the method falls back; `calibrated_factor`, the calibration options and `spot_preset` exist only for exterior-surface rooms: room and bathroom spaces with `exterior_surface` ≠ no **and ground contact = none**. A slab, below_grade or not_sure room with `exterior_surface` = yes has none of them, and `record_surface_reading` there is a spot check that never calibrates f (canonical §P; D-05; SO-3) |

**Replay and backfill parity (H-15, VM-7, C10)**
- The stale check uses `last_reported` (D-10). A same-value re-report updates `last_reported` without a state change.
- Backfill follows canonical §H (verbatim in T14):
  - **Sensors:** each recorder row is a report at `last_reported_ts`, or `last_updated` when that column is NULL. The recorder stores NULL exactly when the two are equal [SRC-REC]. A value change is a change in the converted value.
  - **Weather:** each row is a report at `last_updated`; a value change happens only when the converted temperature attribute changes (identical to the live tracker).
  - A recorded value is fresh until the earliest of: the next row; its report time + the stale limit; the next HA stop.
  - There is no backfill-only hold and no approximate label for recorder backfill. Replay goes through the live accumulator and tracker code.
- **Ambiguous hours** (one definition: Math §M.13 restart guarantee; also used by HA §7.15 and T14's §H addendum) are exactly these three kinds:
  1. hours whose freshness depends on a last-row-before-stop whose `last_reported` is unknown (VERIFY-HA, O-32);
  2. hours that come from a CSV replay;
  3. hours that overlap (`last_updated` + stale limit, `last_reported_ts`) of a recorder row whose `last_reported_ts` − `last_updated` exceeds the stale limit. The recorder keeps one row per value change, so same-value reports in between are not stored: a sensor that fell silent for longer than the stale limit and then re-reported the same value was INPUT_STALE live but looks fresh in backfill (V43 silent-then-re-report row; reference `backfill_ambiguous_spans()`; whether the recorder stores a row per report is part of O-32).
- Parity is asserted on every other hour (V43: 0 mismatched hours outside the ambiguous set). Ambiguous hours are counted and reported, never compared.
- Kind 3 arises wherever a recorded value stays unchanged for longer than the stale limit, even for a sensor that kept reporting (V43 steady row: 4 ambiguous hours). H-15 and VM-7 therefore also include one silent-then-re-report input and assert that its live-stale hours fall inside the reported ambiguous set.
- The HA history CSV export carries only state and `last_changed`. `tools/replay.py` reads a read-only copy of the recorder database when available, so that `last_reported_ts` can be used. It falls back to CSV only when no database copy exists. Every hour of a CSV replay is ambiguous under the rule above (ledger C-16) and is excluded from parity assertions. For the report only, the tool also marks the stale-ambiguous CSV hours (an hour is stale-ambiguous when the gap since an input's last recorded row exceeds the stale limit inside that hour); this marking does not narrow the ambiguous set.
- Residual limitations (README):
  - a weather source that refreshes other attributes while its temperature feed is dead looks fresh. The frozen limit catches it after 24 h;
  - a sensor that is silent for longer than the stale limit and then re-reports the same value looks fresh in backfill, although it was stale live (ambiguous kind 3).
- Replay and backfill depth are capped by recorder retention (HA PLATFORM: `purge_keep_days`, O-42).

---

### T5. Static guards (CI-enforced) (canonical §M; HA §7.20 points here)

| Guard | Scope | Rule | Runs |
|---|---|---|---|
| G-1 Site strings | Everything except `docs/examples/` | Secret `BANNED_STRINGS` (distinctive strings only); whole-token, case-sensitive; print the file and line only | Push to the default branch, `merge_group`, release tags |
| G-2 Entity IDs | `custom_components/`, `tests/`, `strings.json`, `translations/`, README | Regex `["'](sensor\|binary_sensor\|weather\|climate\|humidifier\|switch\|fan\|input_boolean\|input_number)\.[a-z0-9_]+["']`. Allowlist: the `mw_test_` prefix and the `dlabs_hygrisk.` service prefix | Every push and PR, forks included |
| G-3 Calendar | `.py` under `custom_components/` | `.month`, `tm_mon`, `isocalendar`, strftime/strptime with %m/%b/%B, full month names in string literals | Every push and PR |
| G-3b Season words | `strings.json`, `translations/` | summer, winter, spring, autumn (whole word) | Every push and PR |
| G-3c Climate zones | Code and `strings.json` / `translations/` | `\b[1-8][ABC]\b` within 20 characters of "zone" | Every push and PR |
| G-4 Units in text | `strings.json`, `translations/` | A digit followed by °C or °F. Allowlist keys: `selector.agency_reference.options.ashrae_pd` and the salt-check help key | Every push and PR |
| G-5 Claims | `strings.json`, `translations/`, README, NOTICE, `info.md`, `docs/` minus `docs/examples/` | safe, unsafe, healthy, toxic, detect(s), guarantee, compliant. Agency names outside the `agency_reference` keys in strings and translations. Health wording outside a marked verbatim WHO block [R1-42, R6a-14]. "mould" in `translations/en.json`. Reviewed exceptions go in `.ci/text_allowlist.txt` (file + line + reason) | Every push and PR |
| G-6 Numbers | `custom_components/dlabs_hygrisk/` (AST) | §K rule; each `Param` complete; NIR fails release | Every push and PR; release |
| G-7 Core purity | `core/` | No `homeassistant` import | Every push and PR |
| G-8 Manifest / HACS | Repository | HACS keys; `config_flow`, `iot_class`; version = tag; `hacs.json` name + homeassistant "2025.11.0"; `brand/icon.png`; README image | Every push and PR; release |

**Notes on the guards** (details that do not change the table)
- **G-1:** list only distinctive strings (town, street, unusual room names, site IDs, the owner's personal name); generic words that are also product vocabulary are never listed, because G-2 and review cover them. Never print the matched term. Fork PRs cannot read the secret, so they are caught at the merge queue, before merge.
- **G-1 also runs over `SPEC_v0.2.md`, `CLAUDE.md` and `docs/DECISION_RECORD.md`, with no exception.** These are committed outside `docs/examples/`, so they are redacted copies (HA §7.20): personal names → "the owner" (the account handle `AxiomDev135` is allowed); D-21's first-site list → "the first site's calibration factor, climate zone, dew-point band and setpoints"; D-05 context row → "HA cf example 2.0 = f 0.50 [R3-09, R8a-11]" (ledger C-13); EX01 to EX03 cited by ID only, values in `docs/examples/`. A guard self-test runs `check_guards.py` G-1 with a test-only banned list (synthetic strings, TP) over a sample file named `SPEC_v0.2.md` and asserts it fails, so these files cannot drop out of G-1's scope silently.
- **G-4 and G-3b scan `strings.json` and `translations/` only.** The README, NOTICE and docs may contain the 50 °C hold, the −45 / +60 °C Magnus limits, the salt values, "15 °C / 60 °F" and D-21's "one summer (2003)"; those files get G-5 claim words with the allowlist (ledger C-46). The tolerance help text must not print "±0.6 °C"; the value shows in the field.
- **G-5:** the EQUIPMENT_HEAT text reads "not a reliable floor". The verbatim-quote exception covers exactly [R1-42, R6a-14]; R1-41 may be cited, not quoted, as the basis for "no safe level" in the must-not-claim list. Reviewed exceptions (for example "not a guarantee", the README's sources list) go in `.ci/text_allowlist.txt`.
- **G-6 (canonical §K rule):** no numeric literal anywhere under `custom_components/dlabs_hygrisk/` outside `core/const.py`, except 0, 1, 100 and indices. This covers glue values such as the stale and frozen limits, the 60 s heartbeat, the 255-character advice limit, the ×1.8 delta factor and the 3-reading rule: they are imported from `core/const.py`. Each `Param` carries value, unit, claims, source, edition, locator, label ∈ {PROVEN, INFERRED, UNMEASURED, NIR, DP} and `why`; DPs also carry an allowed range and a decision ID. Any `NIR` label fails the release. Known G-6 failures: O-30 (NIR over-ice prefactor P2 and range; release-blocking); O-57 (the allowed ranges for `joist_offset` and `probe_frozen_movement` are not chosen, Math §M.1 DP register). G-6 fails for those two `Param`s on every push and PR until the owner sets the ranges; Phase 3 never invents one (CLAUDE.md §2.1).
- **G-7:** enforced by an import-linter contract or an AST test.
- **G-8:** HACS-required manifest keys are `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners`. `documentation` = `https://github.com/AxiomDev135/hygrisk#readme`; `issue_tracker` = `https://github.com/AxiomDev135/hygrisk/issues`; `codeowners` is an owner-supplied handle (O-18; the repository account handle is recommended, not a personal name). `config_flow: true` and `iot_class` are checked by hassfest. `custom_components/dlabs_hygrisk/brand/icon.png` is required; local brand display is cosmetic below 2026.3 (O-44). `README.md` needs at least one image (HACS `images` check).

---

### T6. CI (GitHub Actions)

| Workflow | Trigger | Jobs | Blocking |
|---|---|---|---|
| `validate.yml` | push, PR, nightly | hassfest (`home-assistant/actions/hassfest`); HACS validation (`hacs/action`, `category: integration`), with **no ignored checks**. The HACS action runs archived, brands, description, hacsjson, images, information, issues and topics | Yes |
| `tests.yml` | push, PR | ruff check + ruff format --check; `pytest tests/core` with branch coverage ≥ 90 % on `core/` (DP: high because the core is pure logic and small; tune later); `pytest tests/ha` on a matrix of HA 2025.11.0 (the declared minimum) and the latest release; guards G-2 to G-8 (including G-3b and G-3c) | Yes |
| `guards-private.yml` | push to the default branch, `merge_group`, release tags | G-1 using the secret list | Yes for merge queue and release |
| `nightly.yml` | schedule | Hypothesis random-seed profile; P-M7 and P-M8 reports uploaded as artifacts (O-51) | Reports only. A failure opens an issue |
| `release.yml` | tag `v*` | Re-run everything; assert EG-1 to EG-3 pass and no `NIR` label in `core/const.py`; assert the CHANGELOG has an entry for the tag; manifest version = tag; create the GitHub release that HACS picks up | Yes |

- Actions are pinned to a commit SHA, with Dependabot updates. The HACS docs show `@main`; pinning is allowed.
- The declared minimum is 2025.11.0 (owner decision); it covers subentries (2025.3.0) and TEMPERATURE_DELTA (2025.11.0). Python and HA versions in CI follow it.
- **Repository settings** are needed for the HACS checks and appear in the Gate 1 checklist: a repository description, topics (for example `home-assistant`, `hacs`, `integration`) and issues enabled.

---

### T7. VM test kit (before any real house)

**Setup**
- A throwaway HA VM.
- Fake sensors come from a small test-only helper integration (the pattern of the DLabs Thermostat VM kit's fake device). They must be able to:
  - report in °F, °C or K;
  - go unavailable;
  - stop reporting;
  - freeze at a value;
  - report on a set interval while steady.
- **States are published at full float precision** (`repr`), and every twin's value is computed from the same float. The fake also supports a rounded mode (0.1 precision) for a report-only scenario.
- One fake weather entity, and one fake outdoor RH sensor.
- Hours run in real time, so the kit runs about 2 days. Long-horizon behavior (T_g learning, the 30-day flags) is tested in T3 and with the replay harness, not in the VM.

| Scenario | Steps | Expected | Pass |
|---|---|---|---|
| VM-1 All six space types | One space of each type. Variant A: minimum fields. Variant B: plus outdoor source, outdoor RH and an entered T_g | A: entities created; flags NIGHT_SKY (attic), NO_SPACE_DATA (garage), NO_OUTDOOR_SOURCE, GROUND_REF_MISSING (ground-coupled spaces); RIM_ESTIMATE **not** expected, because crawl C is unavailable. B: as A, plus RIM_ESTIMATE (crawl), with ground-coupled C available | All present as listed |
| VM-2 Unit mix | Room T in °F, crawl T in °C, outdoor in K; switch the HA unit system | Same core values as an all-°C twin space fed the same physical values (≤ 1e-9, TP, with unrounded fake states). Rounded mode: differences reported, bounded by the propagated state precision | Yes |
| VM-3 Pulled sensor | Make RH unavailable | Risk/index unavailable at once; Data problem on and available; no "0" anywhere | Yes |
| VM-4 Silent sensor | Stop reports without changing state | Unavailable after the 2 h stale limit (D-10), not before | Within one heartbeat of the limit |
| VM-5 Frozen sensor | Hold T and RH constant > 24 h (use a shortened frozen-limit option to save time) | INPUT_FROZEN; unavailable | Yes |
| VM-6 Restart mid-hour | Restart HA at :30 | Accumulator restored; that hour is valid only with ≥ 30 min coverage; index entities show Store values at once; instantaneous entities unavailable until the first valid hour closes (canonical §H) | Yes |
| VM-7 Unload 3 h | Disable the test config entry for 3 h (TP). The **control is a separate config entry** fed by the same fake sensors; if the site entry is a singleton, use a second VM | Backfill = control on unambiguous hours (T4 rule); ambiguous hours counted | ≤ 1e-12 (TP) |
| VM-8 Weather outage | Weather entity unavailable for 4 h (TP) | NO_OUTDOOR_SOURCE; exterior-surface rooms without a valid probe `uncertain` unless L ≥ watch (stored M_E not passed, V-12); recovers when it returns | Yes |
| VM-9 Regime flip | Set fake outdoor above indoor | OUTDOOR_NOT_COLDER; E = L; site `thermal_regime` moves to `outdoor_warmer` once To_24 − Tref_24 ≥ 2 K (canonical §G) | Yes |
| VM-10 T_g entered vs learning | Space A with T_g entered in °F; space B learning | A: ground-coupled C available. B: GROUND_REF_MISSING, "learning n of 365 days" read from `valid_days_in_window`, verdict never `low` | Yes |
| VM-11 Repairs | Delete a linked entity | Repairs issue; Data problem on | Yes |
| VM-12 Text | Read every advice and reason string on screen | Plain English; no units hard-coded; no agency presented as universal | The owner or a reviewer signs off |
| VM-13 Slow reporter | A fake that reports every 3.5 h while steady (TP) | As H-24 on real HA | Yes |
| VM-14 Reset | Press Reset index; cancel; press again; confirm | M unchanged after cancel; 0 after confirm | Yes |
| VM-15 Store size | Ten spaces (TP) of mixed types run for the kit duration | Store file size per space and per site reported (the 80–120 KB per space estimate is UNMEASURED, O-47) | Reported, not judged |

---

### T8. Install smoke test at the first test site (canonical §O; replaces the 2–4 week side-by-side run)

**Canonical validation plan (ledger Part 2 §O, verbatim)**

- **Gate 1 (install on the owner's HA, only with the owner's OK):**
  - EG-1 to EG-3 pass;
  - CI green (core branch coverage ≥ 90 %, DP; `validate.yml` with no ignored checks);
  - repository description, topics and issues set;
  - `brand/icon.png` present;
  - VM-1 to VM-14 pass.
  - Stage A replay is optional (the owner's OK) and is not a gate.
- **Install smoke test (hours, not weeks):**
  - installs from the HACS custom repository;
  - the spaces the owner chooses are configured;
  - entities and names appear;
  - C8 display units;
  - C6 pulled or disabled sensor → unavailable, Data problem on, no 0;
  - C7: one restart;
  - C1 and C2 on live snapshots against the existing mold_indicator (cf_site recorded only in the validation report);
  - P1 holds over the window;
  - zero ERROR log lines from `dlabs_hygrisk`;
  - The owner reads every advice text.
- **Gate 2 (public pre-release):**
  - smoke test passed;
  - G-1 and G-5 pass;
  - README sources list and climate map present;
  - D-19 name checks done (O-15, O-16);
  - Apache-2.0 LICENSE and NOTICE committed;
  - Terms link live (O-17).
- **Removed:**
  - T8.5;
  - the 14-day minimum;
  - the 7-day re-run;
  - C3, C4, C9, C10 and C11 as gate items. They may be reported if the smoke window happens to exercise them.
- T10 is outside v1.

#### T8.1 Ground rules
- **Only with the owner's OK.** Nothing is installed or changed on the site HA before Gate 1 passes and the owner approves.
- **Stage A (optional, not a gate):** replay recorder history through the pure core using `tools/replay.py`, from a read-only copy of the recorder database or a CSV export, under the T4 parity rule. Replay depth is limited by the site's recorder retention (O-42).
- **Comparison target.**
  - The existing HA core `mold_indicator` sensors are kept unchanged.
  - Their configured factor is written as cf_site. It is recorded only in the validation report, and it is never a product default or a test value.
  - They are a comparison, not ground truth: an instantaneous estimate with an unmeasured factor [R8a-03, R8a-08, R8a-17].
- **Site description** lives only in `docs/examples/validation/`, by climate group and building features, not by town or room names (O-19).
- **Recorded expectations.** Before install, the expectations below are written into the validation report, with the date. They may not be edited after the smoke test starts; changes go in a dated addendum. This is a record, not a gate.
- **T_g.** Learning needs ≥ 365 valid days (D-06), so ground-coupled spaces correctly show GROUND_REF_MISSING (V-5) unless a T_g is entered. If the owner wants ground-coupled C during the smoke test, the owner enters a value (for example a long-term annual mean air temperature for the area); it is recorded in the validation report only.
- **Unit system.**
  - Record the HA unit system that was in force when each `mold_indicator` entity was set up. Its attributes are converted to that system at setup time (`is_metric` captured at entity creation; HA core `mold_indicator/sensor.py`, fetched 2026-10-04; R8a-05).
  - C1 needs this.

#### T8.2 Recorded expectations

**Primary prediction (pass/fail; falsifiable; "P1 holds over the window")**
- **P1.** In every crawl and below-grade space, with T_g entered and outdoor data valid:
  - the verdict is never plain `low`; `low` appears only with the `bounded` qualifier;
  - the verdict is never `low` in any hour while M_C is None (C unavailable, partial or collapsed);
  - `at_least` appears only when band(L) ≥ watch.
- If no T_g is entered, P1 reduces to: the verdict is never `low` in any ground-coupled space.
- **Falsifiers:** any hour that breaks one of these statements.
- Label: INFERRED from D-04, canonical §B and V40. This is a test of the verdict logic on real data. It is not a test of physics (T0).

**Secondary expectations (recorded; not pass/fail)**
1. **Hygrisk will differ from mold_indicator in exterior-surface rooms whenever 1/cf_site ≠ 0.70.**
   - The default preset f = 0.70 is a design minimum [R3-11, R2b-33, spot-check].
   - Whenever To < Ti, Hygrisk's Ts is lower by (1/cf_site − 0.70)·(Ti − To) when 1/cf_site > 0.70, so its surface RH is higher.
   - Worked numbers stay in `docs/examples/validation/`.
   - INFERRED arithmetic [R3-04, R8a-03]. Neither value is shown to be right without a probe.
2. **mold_indicator cannot exceed the room's own air RH when To ≥ Ti and cf ≥ 1; Hygrisk flags these hours.**
   - **INFERRED**: algebra from R8a-03 and R8a-04, recorded as R8a-15 (itself labelled INFERRED).
   - Hygrisk sets OUTDOOR_NOT_COLDER and uses E = L.
3. **Ground-coupled spaces: which branch of P1 occurs.**
   - P1 is either `low (bounded)` or `uncertain` / `at_least`.
   - The report records M_C vs M_L and whether the air dew point sat above the entered T_g. That condition makes C grow while L does not (INFERRED from V24).
   - Every series stays at M ≈ 0 in a window of hours (T0), so the likely outcome is `low (bounded)` with HISTORY_SHORT where C is full and low. The report must say this reflects the M0 = 0 start-up assumption [ASH-E-01, R2a-33], not evidence of low risk.
4. **No entity reads 0 on a pulled sensor** (pass/fail as C6).
5. **Index values stay at 0 in every space for the whole window** (T0, V50). HISTORY_SHORT stays on throughout (canonical §N).
6. **Confidence follows canonical §C.** With no probes, no space is above `medium`. Interior rooms are `medium` before the literal D-12 step-3 drop; HISTORY_SHORT is in the literal drop set, so during the smoke test interior rooms show `low` and bracketed spaces show `low` (SO-8 would change the first of these).
7. **Probe-only spaces show `condensation` unavailable and `condensation_possible` on C's T_cold** (canonical §L; SO-5).

#### T8.3 Exact comparisons

C1, C2, C6, C7 and C8 are smoke-test checklist items (canonical §O). C5 is how P1 is checked. C3, C4, C9, C10 and C11 are **not gate items**; they are reported if the smoke window happens to exercise them.

| ID | Comparison | Method | Pass | Fail means |
|---|---|---|---|---|
| C1 Dew point | Hygrisk core Td vs the mold_indicator `dewpoint` attribute, on the same input-state snapshot | Replay each mold_indicator update's input states through the core's psychro function. **Convert the attribute to °C from the unit system recorded at that entity's setup** (T8.1) | \|Δ\| ≤ 0.005 K + 1e-9 for metric-system entities; ≤ 0.005/1.8 K + 1e-9 for US-customary entities (V49), in 100 % of snapshots. Excluded: attribute None, which happens when the value is exactly 0.0 **in its own display unit** [R8a-09]; and indoor RH = 0 (mold_indicator's −50 sentinel [R8a-02]) | A psychro or unit bug |
| C2 Surface RH parity | Core at f = 1/cf_site vs the mold_indicator state, same snapshot | As C1 (V48 method) | 0 ≤ (core − MI) < 1 + 1e-9 %RH in 100 % of non-clamped snapshots (int truncation [R8a-04]); both 100 when clamped | A unit, formula or f-conversion bug |
| C3 Estimate direction (report only) | Hygrisk hourly E surface RH (f 0.70) vs mold_indicator recomputed on the same hourly means | Hours with To < Ti, exterior-surface rooms | If 1/cf_site > 0.70: Hygrisk ≥ mold_indicator in 100 % of those hours. The magnitude is **reported, not judged**. If 1/cf_site ≤ 0.70, the direction is reversed and is reported that way | A regime or f bug |
| C4 Warm regime (report only) | Hours with To ≥ Ti (from data) | Check both tools | mold_indicator ≤ air RH (sanity check of R8a-15); Hygrisk has OUTDOOR_NOT_COLDER set in 100 % of those hours, with E = L. If no such hour occurs, C4 is "not exercised" and rests on VM-9 and the property tests | A regime-gate bug |
| C5 Ground-coupled verdicts (P1) | Crawl and below-grade spaces | Verdict history over the window | P1 holds in 100 % of hours; the advice names the probe location (rim/sill [R4a-27] or the below-grade wall) | A verdict bug (major) |
| C6 Dead input | Pull one room sensor for ≥ 3 h (TP; the owner does this physically, or disables the entity) | Entity history | Hygrisk risk/index unavailable, Data problem on, no "0". Recorded for context: mold_indicator holds its last value while the source keeps an old valid state [R8a-07] | A fail-direction bug (major) |
| C7 Restart | One HA restart in the window | Store vs history | Paused hours = hours HA was down (± 1 partial hour); M continuous otherwise; index entities show Store values at once and instantaneous entities return after the first valid hour | A persistence bug |
| C8 Display units | The site's sensors report in a non-metric unit | Spot-check 3 temperature entities and 1 margin entity by hand | Shown in the HA unit system; margin = 1.8 × the °C delta | A unit bug |
| C9 Verdict-change log (report only) | Every change of Mold risk, with reason codes (from recorder history of the entity and its attributes) | Manual review | 100 % of changes explainable from the inputs and the D-04 rules | A logic or explanation bug |
| C10 Replay = live (report only; needs Stage A) | Stage A replay output vs live output for the same hours | Hour by hour, **unambiguous hours only** (T4 rule); ambiguous hours counted | ≤ 1e-9 (TP) on M; identical verdicts | A live/backfill divergence |
| C11 Coverage (report only) | Data coverage entity | Over the window | Reported per space | A sensor or network problem, not necessarily a product bug |

#### T8.4 What can and cannot be validated without surface probes

| Can be validated | Cannot be validated (UNMEASURED) |
|---|---|
| Unit handling across °F/°C/K and the unit-system display | Whether any estimated surface temperature is right at this site (f 0.70, f 0.50, the rim estimate, the T_g bound) (O-55) |
| Psychrometric parity with HA core (C1, C2) | Whether C actually bounded the coldest real surface (ground truth dropped for v1; O-55) |
| Data-derived regime gating (C4, if exercised; otherwise VM-9) | Whether a verdict matches mold actually present; the model's accuracy [R2a-45, R8b-12, R7-38] (O-52) |
| Freshness, restart, Repairs; backfill if Stage A runs | The material class at the site [R5-27, R8b-27] |
| Verdict logic and its never-`low` guarantees (P1) | Behavior under conditions the window does not cover. The below-grade condensation mechanism with high indoor dew points [R4a-38] needs To > Ti periods. Optional: replay any retained warm-period history, labelled "approximate" if it comes from long-term statistics (D-11) |
| Advice wording, translations, plain-English reasons | Other climates, building types and hemispheres (L8) |
| Instantaneous quantities on real inputs | Index trajectories over months (M does not move in a window of hours) |

---

### T9. Go / no-go gates for the owner

| Gate | Decision | All of these must hold | No-go action |
|---|---|---|---|
| Gate 1: install at the site | Install as a HACS custom repository on the owner's HA, only with the owner's OK | Canonical §O Gate 1 (T8): EG-1 to EG-3 pass; CI green (core branch coverage ≥ 90 %, DP; `validate.yml` with no ignored checks); repository description, topics and issues set; `brand/icon.png` present; VM-1 to VM-14 pass. Stage A replay is optional and is not a gate. Precondition: O-57 closed, because "CI green" includes G-6, which fails until the owner sets the allowed ranges for `joist_offset` and `probe_frozen_movement` (Math §M.1 DP register) | Fix, then re-run the failed layer |
| Smoke test | Run the install smoke test (hours, not weeks) | Canonical §O checklist (T8): installs from the HACS custom repository; chosen spaces configured; entities and names appear; C8; C6; C7 (one restart); C1 and C2 at 100 %; P1 holds; zero ERROR log lines from `dlabs_hygrisk` (warnings reviewed); the owner reads every advice text and confirms it is plain English | List each failing check with a fix; re-run the failed layer and repeat the smoke test |
| Gate 2: public pre-release (v0.1.0-beta) | Make the repository public, tag a pre-release, and put the README community validation call live | Canonical §O Gate 2: smoke test passed; G-1 and G-5 pass; README sources list and climate evidence map present (D-21); D-19 name checks done (O-15: trademark searches by a person, USPTO, CIPO, EUIPO and UKIPO; O-16: GitHub-wide repository and code search, app stores); LICENSE (Apache-2.0) and NOTICE committed; Terms link live (O-17) | List each failing check with a fix; re-run the failed check |
| Gate 3: stable v1.0 and HACS default-store submission | Later; out of scope here | At least one community site outside the first site's climate group with a completed run; counsel review of the Terms text (D-20); HACS default-store requirements re-checked at submission time | Stay on beta |

- Every release tag, including the Gate 2 pre-release, also needs `release.yml` green: EG-1 to EG-3 pass and no `NIR` label in `core/const.py` (O-30 is release-blocking).

**Not part of any gate, by design**
- Agreement with mold_indicator on the risk level. The two are meant to differ (secondary expectations 1 and 2).
- Any accuracy figure. No accuracy may be claimed until independent validation exists [R8b-12; D-18].
- C3, C4, C9, C10 and C11 (reported only).

---

### T10. Optional ground truth (outside v1; owner decision: no probes)

Kept only as a note for a future version. Not required for any gate.

**Contact probes**
- Temporary probes on the crawl rim joist or sill [R4a-27], and at mid-height on one below-grade wall.
- At least 7 days, using the hours where Ti − To ≥ 10 K for f calibration (canonical §P DPs).
- **Measures:**
  - the share of hours the probe Ts lies inside C's [T_cold, T_warm], reported, not asserted, as in P-M8;
  - the calibrated f and its spread. Wide spreads are expected under transients [R8a-17].
- Probe attachment error is NIR: the ISO 9869 and ASTM attachment methods were not opened [R7 not-found].

**IR spot readings**
- Only with the emissivity caveat. Changing from literature to measured emissivity moved IR temperatures by 2.1 °C on average and by up to 7.0 °C [R3-27].
- IR readings are spot checks only, entered through `record_surface_reading`. They calibrate f only after **≥ 3 qualifying readings on different UTC days** (canonical §P; S-5).

**Optional sensor salt check**
- NaCl 75.47 % at 20 °C and 75.29 % at 25 °C [R7-22], shown with WMO's caution on field salt checks [R7-15].
- Equilibration time is NIR [R7 not-found].

---

### T11. Community validation (README call)

- Ask for sites in these climates:
  - dry;
  - cold / very cold;
  - marine;
  - hot-humid;
  - tropical;
  - southern hemisphere.
- And in these building types:
  - slab-on-grade;
  - masonry;
  - timber frame;
  - manufactured homes;
  - apartments with no outdoor sensor.
- Provide `docs/validation_template.md`. It covers:
  - climate group;
  - building type;
  - space types;
  - sensor models and their steady-state report interval (see H-24);
  - the replay-harness export;
  - optional probe data.
- It must not ask for any address or personal data.
- Publish results per climate group, including "not valid" rates and how often probe-less ground-coupled spaces show `uncertain` or `possible` (O-50). Say plainly where the evidence is thin (D-21):
  - no mold-model validation in dry or tropical climates;
  - below-grade field data are cold-climate only [R4a-41, R4a-44];
  - US crawl data come mostly from the Southeast [R4a-01 to R4a-08].
- No accuracy claim until independent validation exists [R8b-12].
- The README may say: "The one peer-reviewed field test of a room-air mold index (219 UK homes) reported modest agreement with occupant-reported mold. It used parameters tuned in-sample against self-reports, not this product's parameters, and it is not a measure of this product's accuracy" [R2a-44, R2a-45, R8b-12, R8b-13]. The 0.634 figure is not quoted in the README.

---

### T12. Status of items in this section: DP, TP, NIR, UNMEASURED, HA PLATFORM, sign-off and open items

| Item | Status |
|---|---|
| Warmest-root rule for the critical surface temperature | DP/INFERRED; implemented in the reference (V47) |
| Coverage ≥ 90 % on core | DP |
| Sample counts, tolerances, outage lengths, the 4,392 h shift, the 2-year series, the smoke-test pull length | TP |
| A published numeric VTT trajectory for an external test vector (EG-5) | NIR; not blocking |
| The over-ice prefactor P2 and valid range | NIR; **release-blocking** (O-30) |
| Allowed ranges for the `joist_offset` and `probe_frozen_movement` DPs (Math §M.1 DP register) | Not chosen; owner sets them; G-6 fails for both until then, so **Gate 1 is blocked** (O-57) |
| Salt equilibration time; probe attachment error | NIR [R7 not-found] (O-56) |
| Surface-temperature accuracy at the site; C-envelope validity on real surfaces | UNMEASURED; ground truth dropped for v1 (O-55) |
| Model accuracy anywhere | UNMEASURED; not claimed (D-18) (O-52) |
| Store size per space | UNMEASURED; measured in VM-15 (O-47) |
| Recorder storage of `last_reported` for the last row before a stop; HA stop timestamp; retention | HA PLATFORM (O-32, O-33, O-42) |
| RepairsFlow for custom integrations (reset confirmation, `store_unreadable`) | HA PLATFORM (O-34) |
| Config subentries; hassfest with `strings.json` + generated `en.json`; fixture names; local brand images | HA PLATFORM (O-35, O-36, O-37, O-44) |
| Weather attribute names; equipment "running" rules | HA PLATFORM (O-41, O-38) |
| Previously blocked: the confidence drop set (Q-2), the `similar` regime threshold (S-21), the RH offset (Q-4), the normative backfill rule | **Resolved in v0.2:** canonical §C (literal D-12 set, CR-1 pending SO-8), §G, O-29, §H |

**Sign-off items and the tests they affect.** The tests assert the spec's interim behavior. If the owner rejects an item, the named tests change.

| SO | What changes | Tests affected | If rejected |
|---|---|---|---|
| SO-1 | D-13 Result limited → RL set (CR-2, O-02) | H-26 | Switch H-26 to the §D fallback: ON when any active code except NEAR_BOUNDARY |
| SO-2 | D-08 range handling (CR-5, O-05) | F-11, P-U3, P-U7, P-S10, H-31, V12, V25 | Out-of-range hours become INPUT_INVALID gaps; V12 and V25 regenerate |
| SO-3 | D-05 crawl candidates; D-14 `exterior_surface`, `room_above`, `joist_offset`, ground contact Required (O-03, O-04, O-06) | H-1, H-2, H-3, H-36, Q-7, S-2, S-26, T3.5 dimensions, V-13, V28 | Remove the new fields and candidates; regenerate V28 |
| SO-4 | D-04 rule 3 wording (bounded on L = C = low; dead branch deleted); ±0.5 attributed wording (O-07, O-08) | V-1, V-3, V-9, H-35, V40 | Re-specify the qualifier for L = C = low and the NEAR_BOUNDARY text |
| SO-5 | D-13 Condensation in probe-only spaces; partial-C semantics (O-09) | S-8, H-26, H-34, V24, T8.2 expectation 7 | Condensation tests revert to best-available Ts ≤ Td |
| SO-6 | Flag-list and decision-record bundle (O-10). Decisions changed: D-02, D-03 (rationale corrected), D-05, D-07, D-12, D-15, D-17, D-19, D-21 (committed-copy redaction). Content: three new kind-I codes; MATERIAL_CLASS_SUBSTITUTED reserved; D-02 closed and contingency text removed; D-05 cf example; footer spelling; D-03 "Why L is a floor" rationale corrected (L is not a floor below the dew point or at or below 0 °C; `bracket_at_least` text, V21); redacted committed D-05 / D-21 rows (HA §7.20) | H-17, H-21, H-22, S-25, T1 note; G-1 over the committed copies (T5) | Remove the new codes from H-21 and S-25; if the D-03 correction or the D-21 redaction is rejected, re-specify the `bracket_at_least` text (H-21) or the G-1 scope over the committed copies (T5) per the owner's choice |
| SO-7 | D-11 mechanism: no RestoreSensor; unreadable Store; reset confirmation and all-series reset (O-11, O-12, O-13) | H-14, H-18, H-19, H-25, VM-6, VM-14, C7 | Re-specify per the owner's choice |
| SO-8 | (a) D-12 scoped confidence drop (CR-1, O-01). (b) **Approved by the owner (SO-8):** D-12 / D-03 "tolerance feeds confidence" is not implemented (O-01 (b)). Reason, in plain English: canonical §C has no rule for how tolerance would lower confidence, and inventing one would add an unsourced number | Q-2 (already parametrized), T8.2 expectation 6, P-M9 | Not blocking: the product ships the literal set and no tolerance input until decided. If (b) is rejected, a tolerance rule is added to §C (with its own DP) and P-M9 drops "never confidence" |

**Open items cited by this section** (spec §0.3 register): O-01, O-02, O-03, O-04, O-05, O-06, O-07, O-08, O-09, O-10, O-11, O-12, O-13, O-14, O-15, O-16, O-17, O-18, O-19, O-22, O-28 (resolved), O-29 (resolved), O-30, O-31, O-32, O-33, O-34, O-35, O-36, O-37, O-38, O-41, O-42, O-44, O-45, O-46 (resolved, applied in T2), O-47, O-48, O-50, O-51, O-52, O-53, O-55, O-56, O-57; O-58 (resolved v0.2, `param_hash` single member list, H-4).

---

### T13. Traceability matrix (decision clause → tests)

| Decision | Clause | Tests |
|---|---|---|
| D-01 | VTT in the ASHRAE 160 Add. e form; M0 = 0; k3 default 0.1 | V04 to V12, V44, TV-GROWTH-K, P-M3, P-M4, S-18, EG-1 |
| D-02 | Evidence gate (CLOSED); log form; vectors recomputed | EG-1, EG-2 (V20), EG-3 (V44), EG-5, V06, `reference_impl.py` rule |
| D-03 | L, E, C series; C candidates; no tolerance in the index | V15, TV-CENV, V46, P-M7, P-M8, P-M9 |
| D-04 | Bands, verdict rules (rule 3 as reworded, SO-4), near-boundary, no hysteresis, shift option | T3.5 (V-1 to V-13), V40, H-34, H-35 |
| D-05 | Method order; regime gate; per-space E and C (with SO-3 candidates); calibrated f; presets | S-1 to S-6, S-19, S-20, S-22, S-26, F-3, F-5, P-S8, V14, V19, V24, V27, V28, V48, H-36 |
| D-06 | T_g entered or learned; no +1; NEAR_GRADE_COLDER; missing → no low | S-9, S-10, V26, V29, F-4, V-5, P-T1, VM-10, H-28 |
| D-07 | Material defaults, soiled mapping, k3 options, MATERIAL_ASSUMED, all four classes | S-18, EG-1 |
| D-08 | Magnus, surface RH, clamp, units, no pressure, range handling (SO-2) | V01, V02, V12, V25, TV-PSY-1, TV-PSY-2, TV-PSY-4, S-7, P-U1 to P-U7, P-S10, F-8, F-11, H-9, H-10, H-31 |
| D-09 | UTC hours, time-weighted T and e, 30-min validity, heartbeat, lock | V16, P-S5, P-S7, P-T2, P-T3, H-12, H-13 |
| D-10 | Stale / frozen; configuration reads exempt; never 0 | P-S1 to P-S4, S-22, H-6, H-8, H-11, H-24, H-29, H-32, VM-4, VM-5, VM-13 |
| D-11 | Gaps pause; Store; backfill; restart; params changed; history flags; recompute; reset (SO-7) | P-S6, P-S9, P-T4, V18, V18b, V42, V43, Q-6, H-4, H-14 to H-19, H-25, VM-6, VM-7, VM-14, VM-15, C7, C10 |
| D-12 | Confidence (§C; SO-8), method enum, tolerance, SENSOR_RANGE, salt, flag list (SO-6) | Q-1 to Q-7, TV-SALT, H-21, S-25 |
| D-13 | Entities, binaries (SO-1, SO-5), diagnostics, site device | H-7, H-20, H-26 to H-28, H-33 to H-35, S-8, S-12 to S-17, S-21, V13, V17, V48 |
| D-14 | Config flow, subentries, options (SO-3), Repairs | H-1 to H-5, H-30, H-36 |
| D-15 | Advice priority, ≤ 3, evidence grade, ventilate gate, footer, region-neutral | H-22, G-4, G-5, VM-12 |
| D-16 | Bathroom, crawl, attic, basement, garage extras | S-11, S-13, S-14, S-19, S-20, S-23, S-24, H-30, T3.5 flag checks |
| D-17 | Fail directions | F-1 to F-11 (F-9 deleted), P-S3, V-12 |
| D-18 | Must not claim | G-5, V-9, T11 wording, gate rules |
| D-19 | Name and conflict checks | Gate 2 (O-15, O-16) |
| D-20 | License (Apache-2.0, decided) and Terms | Gate 2 (LICENSE, NOTICE, Terms link), Gate 3 (counsel review) |
| D-21 | Community scope; no calendar; thin-evidence map | G-1, G-3, G-3b, G-3c, P-T1, P-T5, S-21, T11, Gate 2 README check |

---

### T14. Canonical definitions used as test oracles (ledger Part 2, verbatim)

These blocks are copied verbatim from the ledger. Where this section's text and a block disagree, the block wins. Notes and addenda marked "repair round 1; not ledger text" are this section's cross-section fixes; they narrow terms or add cases and do not change a block's rule. The flag catalogue (§A) is Surface §5.11 and is not repeated here. **§A note (repair round 2; pending arbiter):** Surface §5.11 amends five ledger §A raise conditions — SURFACE_ESTIMATED, AIR_ONLY, OUTDOOR_NOT_COLDER and NO_OUTDOOR_SOURCE (room terms requiring ground contact = none, T3.5; T_f term of ground-coupled rooms) and `hidden_interface_cooled_wall` (any room or bathroom with `exterior_surface` ≠ no, any ground contact; widens C-23). For these five rows the Surface §5.11 text is the test oracle until the arbiter ratifies or rejects the amendment; this is the one exception to "the block wins". §M is T5 and §O is T8. §A2 and §J are the oracles for H-21, H-33 and H-35.

#### §A2 Entity reasons and attributes that are not flags (exact en, under `state_attributes`)
- **`critical_surface_temperature.reason`:**
  - `no_growth_temperature`: "No surface above freezing can reach the growth threshold at the current moisture level. The air dew point has its own sensor."
  - `out_of_range`: "Air here is outside the range the humidity formulas cover, so this value cannot be calculated this hour."
  - `input_invalid`: "Air humidity is zero or not usable, so this value cannot be calculated."
- **`condensation.kind` / `condensation_possible.kind`:** `dew` (Ts > 0 °C, test Ts ≤ Td) or `frost` (Ts ≤ 0 °C, test Ts ≤ frost point, P2).
- **`mold_index.model_uncertainty`:** a single key, `authors_lab_estimate`. Text: "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown."

#### §B Verdict glue contract, space kinds and the mold_index series rule (Math §M.7 / §M.10; HA §7.11.1)

**Inputs to `verdict()` each closed hour**
- **M_L:** L's M if air was valid this hour; else None → `unavailable`.
- **M_E:** E's M only if E had a valid method this hour (it stepped growth, decline or held under measured / calibrated / design / room_air). Otherwise **None**. A stored M from earlier hours is never passed.
- **probe_valid:** a fresh, unfrozen, plausible probe this hour.
- **M_C:** C's M only if C was computed this hour from a FULL cold bound and was not collapsed. Otherwise **None**. That covers unavailable, partial or `collapsed_to_L`, in every space kind.
- **e_method:** E's method this hour.

**Space kinds**

| D-14 type | Ground contact | path | attic | ground_coupled |
|---|---|---|---|---|
| room, bathroom | none | room | no | no |
| room, bathroom | below_grade, slab, **not_sure** | bracket | no | yes |
| below_grade | – | bracket | no | yes |
| crawl_space | – | bracket | no | yes |
| garage | – | bracket | no | yes |
| attic | – | bracket | yes | no |

**Verdict:** Math §M.10 code with the unreachable `elif bC == "low" and not kind.attic` branch removed (C-36). Rules 4 and 5 are unchanged.

**`mold_index` state**
- E's M when M_E is not None; attribute `series` = `estimate`.
- Otherwise L's M; attribute `series` = `room_air`.
- Unavailable when air is invalid.
- `index_room_air` = L.
- `index_cautious` = C (shown for full, partial and collapsed hours, with attributes `partial` and `collapsed`). It is unavailable in hours when C is paused.

**`band_source`:** `measured` / `calibrated` / `design` / `room_air` / `bracket`.

#### §C Confidence (Surface §5.10 is the single definition)

**Step 1: method cap**

| Situation | Cap |
|---|---|
| Fresh probe | high |
| Calibrated f, or an interior room (E = L) | medium |
| Design preset; exterior-surface room in a To ≥ Ti hour; any bracket verdict | low |
| Garage without a probe | low (hard cap) |
| Air invalid | none |

**Step 2: history.** high also needs ≥ 720 h since `first_hour` and coverage ≥ 90 % over 720 h; otherwise the cap is medium. Held hours count as covered.

**Step 3: data quality (interim = literal D-12).**
- Drop one level, once, never below low, if any of these is active: **INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, SENSOR_RANGE, HISTORY_SHORT, DATA_GAPS, HISTORY_BROKEN**.
- Codes added in v0.2 are kind I and are not in this set.
- Stored as one DP tuple `CONFIDENCE_DROP_SET` in `core/const.py`.

**CR-1 alternative (only if SO-8 is approved):** drop for SENSOR_RANGE, HISTORY_BROKEN and EQUIPMENT_HEAT, and for INPUT_STALE / INPUT_FROZEN / INPUT_INVALID only when on the preferred surface input (probe or outdoor) and causing a fallback. Never drop for HISTORY_SHORT or DATA_GAPS.

**Confidence `none`:** only when the risk entities are unavailable.

**Note (repair round 1; not ledger text).** In §C, §L and the §A raise conditions, "interior room" and "exterior-surface room" have the T3.5 meanings: both require ground contact = none. Sensor tolerance is not an input to §C (P-M9; SO-8 (b)).

#### §D result_limited rule (CR-2; pending SO-1)
- `result_limited` is ON when any active code is in **RL = {NO_OUTDOOR_SOURCE, GROUND_REF_MISSING, EQUIPMENT_HEAT (entity-driven only), INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, DATA_GAPS, HISTORY_BROKEN}**.
- Attributes:
  - `flags`: every active code;
  - `limiting_flags`: active RL codes.
- NEAR_BOUNDARY never counts.
- The entity is never unavailable.
- **If SO-1 is rejected:** the fallback is "ON when any active code except NEAR_BOUNDARY". That too needs a D-13 note.

#### §E Range handling (CR-5; pending SO-2)

**Plausibility ranges (DPs; reject sensor faults only; outside → INPUT_INVALID, hour paused for the series that needs that input)**

| Role | Range |
|---|---|
| Air T | −90 to +90 °C |
| Outdoor T | −90 to +60 °C |
| Probe and duct probe | −90 to +100 °C |
| T_g entry | −90 to +60 °C (outdoor range) |
| `record_surface_reading` | probe range |
| Air sensor rating entries | air range |
| All RH | 0–100 % |

**Magnus range [R3-30], −45 to +60 °C:** applied only to values passed to e_w(). Those are air T when computing e, Ts when computing RHs, and Td / frost point for display. It is never applied to To or T_g.

| Case | Outcome |
|---|---|
| Ts ≤ 0 °C (any value, including < −45 °C) | Valid decline hour; no e_w or ln call; BELOW_FREEZING [ASH-E-09] |
| Ts > 50 °C (including > +60 °C) | Valid held hour (no growth, no decline, τ frozen, counted as covered); `out_of_range_hot` (DP) |
| Air T valid but outside the Magnus range | e = None. L: Ti ≤ 0 → decline; else held. E (probe in (0, 50]) and C: held, unless the whole C band is ≤ 0 → decline. Td, RHs and critical temperature: unavailable or unknown with reason `out_of_range`. Flag `out_of_range_air`. |
| To at any plausible value | Used as is (V25) |

- OUT_OF_RANGE is kind I and never sets `data_problem`.
- Vectors: V12, V25.

#### §F Probe-frozen rule (Surface §5.6; logic in `core/freshness.py`)
- A probe (or duct probe) is FROZEN when **both** hold:
  1. its `last_value_change` is older than the frozen limit (default 24 h, DP);
  2. over that same window, (max − min of hourly mean space air T) > `probe_frozen_movement` **or** (max − min of hourly To) > `probe_frozen_movement` (default 1 K, DP, a temperature difference).
- If neither range is known, the probe is not frozen.
- The air T/RH pair keeps D-10's joint rule: both unchanged for longer than the limit.
- A weather source is frozen when its converted temperature attribute is unchanged for longer than the limit.
- A frozen probe falls back down the ladder with INPUT_FROZEN.
- Tests: V29, S-22, and the new HA steady-slab test.

#### §G Thermal regime (site entity; display only; gates nothing)
- **T_ref(h):** median of the hourly mean Ti of the qualifying spaces with a valid air hour at h.
  - Qualifying = room or bathroom with ground contact = none.
  - If the site has no such space configured, all spaces qualify.
- **Tref_24:** mean of T_ref over the last 24 hours. It needs ≥ 18 hours with a value (reuses the To_24 DP), else None.
- **To_24:** as in Surface §5.1 (≥ 18 valid hours, else None).
- **d = To_24 − Tref_24:**
  - |d| < 2 K → `similar`;
  - d ≤ −2 K → `outdoor_colder`;
  - d ≥ +2 K → `outdoor_warmer`;
  - either one None → `unknown`.
- The 2 K is a DP stored in K and shown ×1.8 for °F.
- The engine gate stays per space and per hour (To < Ti).

#### §H Persistence, backfill, Store, RestoreSensor

**Store**
- One HA Store per site entry: `Store(hass, 1, f"{DOMAIN}.{entry_id}", minor_version=1, atomic_writes=True)`, with per-space sections keyed by `subentry_id`.
- Written at every hour close and at unload or shutdown.
- **Per space:**
  - `schema_version`, `model_version`, `param_hash`, `first_hour`, `last_processed_hour`, `last_stop_ts`;
  - series L, E and C, each {m, tau, valid_hours, growth_hours, held_hours, paused_hours, hours_by_method (E only), approximate_hours};
  - the open-hour accumulator;
  - the 720-row ring: hour, ti, e, to, to24, ts_probe, ts_e, method_e, t_cold, t_cold_excl_tg, tg_used, c_fav, ts_c, valid_bits, flags_bitmask, approx_bit;
  - calibration_samples: (utc_day, ti, to, ts, sun_below_horizon), ≤ 2,000;
  - the persisted calibrated-f record {f, date, n_hours, route}, kept separately from the buffer;
  - spot_readings;
  - gap_log;
  - an input tracker per role {last_value, last_value_change, last_report_seen};
  - flag persistence state (NEAR_GRADE_COLDER day history, PARAMS_CHANGED).
- **Per site:**
  - daily_outdoor_means (≤ 405 rows);
  - outdoor_24h;
  - tg_learned, tg_days, valid_days_in_window;
  - the outdoor input tracker.

**No RestoreSensor**
- **Seeded from the Store at startup:** `mold_index`, `index_room_air`, `index_cautious`, `mold_risk`, `risk_elevated`, `risk_possible`, `confidence`, `hours_above_critical_*`, `data_coverage`, `calibrated_factor`, `ground_reference`. They are subject to the availability check at the first heartbeat.
- **Unavailable until the first valid hour closes after startup:** every instantaneous output (surface T and RH, dew point, margin, critical temperature, condensation, condensation possible, duct condensation, ventilation adding moisture, outdoor air drier, dew-point rise, wood EMC).

**Backfill (normative; replaces Math V43 hold)**
- **Sensors:** `state_changes_during_period`. Each row is a report at `last_reported_ts`, or `last_updated` when that column is NULL (NULL means equal [SRC-REC]). A value change is a change in the converted value.
- **Weather:** `get_significant_states(..., significant_changes_only=False)`. Each row is a report at `last_updated`. A value change happens only when the converted temperature attribute changes (identical to the live tracker).
- A recorded value is fresh until the earliest of:
  - the next row;
  - its report time + the stale limit;
  - the next HA stop.
- The last row before an HA stop whose `last_reported` is unknown (VERIFY-HA, O-32) gets no extension beyond its stale limit.
- **No backfill-only hold.** No approximate label for recorder backfill.
- Replay goes through the live accumulator and tracker code. Hours with no fresh data stay paused.
- **Long-term statistics warm-up** (opt-in, first setup only):
  - every warm-up hour sets `approx_bit` and counts in `approximate_hours`;
  - HISTORY_APPROXIMATE is raised while such hours are in the ring;
  - unusable statistics → WARMUP_SKIPPED.

**Unreadable or newer-version Store**
- Never overwrite the file.
- Risk and index entities are unavailable, and the series are paused (no stepping).
- Raise the fixable Repairs issue `store_unreadable_<entry_id>` (ERROR).
- **Fix "Start again from zero"** (exact en): "Saved mold index history could not be read. Start again from zero? Hours still in the recorder are replayed; earlier conditions are not counted."
  - On confirm: M = 0 and τ = 0 for all series, `first_hour` = now, backfill from recorder retention, HISTORY_SHORT and HISTORY_BROKEN set.
- For a newer schema, the fix text adds: "Saved history from a newer version will be discarded."

**Addendum to §H (repair round 1; not ledger text; source Math §M.13 restart guarantee).** Backfill equals live on every hour except the ambiguous hours, which are exactly: (1) hours that depend on a last-row-before-stop with unknown `last_reported` (O-32); (2) hours from a CSV replay; (3) hours that overlap (`last_updated` + stale limit, `last_reported_ts`) of a row whose `last_reported_ts` − `last_updated` exceeds the stale limit. The ledger's "exactly the live method" holds for the code path; outputs may differ only on these hours (V43). README residual limitation: a sensor silent for longer than the stale limit that re-reports the same value looks fresh in backfill.

#### §I Reset confirmation
- **Button `reset_index`** (EntityCategory.CONFIG, disabled by default):
  - Pressing it creates the fixable Repairs issue `confirm_reset_<subentry_id>` (WARNING). Pressing again does not duplicate it.
  - Its fix flow confirms "Reset the mold index for this space to zero? Accumulated risk is discarded."
  - On confirm, every series is reset (M = 0, τ = 0), `first_hour` = the current hour (so HISTORY_SHORT is set), PARAMS_CHANGED is cleared, and the logbook gets "Mold index reset by button". The issue is then deleted.
  - Cancelling or ignoring changes nothing.
- **Action `dlabs_hygrisk.reset_index`:**
  - fields `device_id` (required) and `confirm` (boolean; must be true, or it is a schema error);
  - no `series` field; it resets all series;
  - logbook "Mold index reset by action".
- **Fallback if RepairsFlow is unavailable to custom integrations (O-34):** the button is removed and the reset is action-only. That needs a D-13 note from the owner.

#### §J Model-error wording, band_source, reason keys
- **NEAR_BOUNDARY text and `mold_index.model_uncertainty`:** see §A / §A2. The bare `model_error` attribute is deleted.
- **README item 3:** "The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field accuracy is unknown, and field studies show the index is sensitive to its inputs and parameters [R2a-31, R7-37]."
- **`mold_risk.reason` keys:**
  - `measured_surface` (rule 1);
  - `calibrated_estimate`, `design_estimate`, `interior_room_air`, `outdoor_not_colder_room_air` (rule 2);
  - `bracket_agree`, `bracket_bounded`, `bracket_at_least`, `bracket_uncertain` (rule 3);
  - `attic_needs_probe` (rule 4);
  - `ground_needs_probe` (rule 5);
  - `not_valid` (air invalid).
- **Attributes of `mold_risk`:** `qualifier` (`at_least` / `bounded` / none), `band_source`, `reason`, `reason_codes`.

#### §L Which Ts the surface entities use; condensation availability (replaces HA §7.11.0)

| Situation this hour | Ts for `surface_temperature`, `surface_humidity`, `dew_point_margin` | `method` | `condensation` (primary) | `condensation_possible` |
|---|---|---|---|---|
| E available (probe; calibrated; design; room_air in an interior room or an exterior-surface room with To ≥ Ti) | E's Ts | measured / calibrated / design / room_air | On when Ts ≤ Td (Ts > 0 °C) or Ts ≤ frost point (Ts ≤ 0 °C); `kind` dew/frost | On C's T_cold where C is computed; otherwise unavailable |
| Probe-only space (ground-coupled, crawl, attic, garage) without a fresh probe, and C computed (full or partial) | C's T_cold | bounded; attribute `partial` | **Unavailable** (no best estimate exists) | On T_cold ≤ Td (or frost point); attribute `partial` |
| E and C both unavailable (exterior-surface room without valid outdoor; probe-only space with T_g missing, or attic without outdoor, and no probe) | none | — | Unavailable | Unavailable |

- `risk_possible`: on when band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed). Attribute `partial`. Unavailable when C is paused.
- The verdict ignores partial and collapsed C (§B).
- V24 is the partial (outdoor-missing) case.

#### §N HISTORY_SHORT
- On while (current hour index − `first_hour`) < 720.
- `first_hour` = the first processed hour, reset by reset or Store restart. After recompute it is the first replayed hour.
- It counts elapsed hours, not valid hours. DATA_GAPS covers validity.

#### §P Calibrated f (Surface §5.5.2; one function in the reference)
- **From a probe:**
  - qualifying hour: valid, Ti − To ≥ 10 K (DP), night only by default (sun below the horizon; all hours if no sun entity);
  - the new f = the median over the 30-day buffer once qualifying hours cover ≥ 7 distinct UTC days AND number ≥ 48 (DPs).
- **Spot readings:** ≥ 3 qualifying readings on different UTC days.
- **Plausibility:** 0 < f ≤ 1. cf ≥ 1 maps to f = 1/cf.
- The persisted f never expires with the buffer. It is replaced by a newer qualifying calibration, a user entry, or `clear_calibration`.


---

# Part F — Open-items register


# Consolidated open-items register (spec v0.2 §0.3)

**How to read it**
- **Owner:** The owner, Phase 3 build, or validation.
- **Status:** OPEN; RESOLVED-v0.2 (decided in this reconciliation; editors apply it); CLOSED (owner decision already made).
- **Blocking** names what it blocks.
- O-1, O-4 and O-5 (cited as Surface "O-n") were never defined in any section. They are retired, with no content to recover.

### A. The owner: decisions and sign-offs

| ID | Item | Legacy | Changes | Interim behaviour | Blocking | Status |
|---|---|---|---|---|---|---|
| O-01 | CR-1: scoped confidence drop (SO-8) | CR-1; critic C-06; test Q-2 | D-12 | Literal D-12 set (ledger §C) | No | CLOSED: SO-8 approved by the owner (2026-10-05, confirmed 2026-10-07); (a) CR-1 set built (`CONFIDENCE_DROP_SET`); (b) tolerance never feeds confidence |
| O-02 | CR-2: Result limited driven by the RL set only (SO-1) | CR-2; critic C-07; Surface open 5 | D-13 | RL rule as written (ledger §D) | Phase 3 entity work on `result_limited` | OPEN |
| O-03 | CR-3: crawl C joist (−5 K) and room-above candidates (SO-3) | CR-3; Surface open 6 | D-05 | Adopted | Phase 3 surface.py | OPEN |
| O-04 | CR-4: exterior-surface question; room-above link; raised floors and skirted spaces → crawl "vented" (SO-3) | CR-4; critic C-04 | D-14 | Adopted | Phase 3 config flow | OPEN |
| O-05 | CR-5: range handling (SO-2) | CR-5; test open 3(2); F-11 | D-08 | Adopted (ledger §E) | Phase 3 core | OPEN |
| O-06 | Ground contact Required with no default; not_sure → below_grade (SO-3) | HA open 6; critic C-04 | D-14 | Required | Phase 3 config flow | OPEN |
| O-07 | Verdict: `bounded` on L = C = low; delete the unreachable D-04 bullet (SO-4) | test open 1, 3(1); Surface O-2(b); V-3 | D-04 | V40 behaviour | No (behaviour fixed) | OPEN |
| O-08 | ±0.5 attributed wording replaces "model error is about ±0.5" (SO-4) | math open 5; critic C-14 | D-04 / D-18 | Attributed wording | Translations | OPEN |
| O-09 | Condensation unavailable in probe-only spaces; partial-C semantics (SO-5) | critic C-17 | D-13 | Ledger §L | Phase 3 entities | OPEN |
| O-10 | Flag-list changes and decision-record housekeeping, including confirming that D-02 is closed (SO-6) | math open 1, 6; HA open 10; critic C-02, C-13, C-38, C-41 | D-02, D-05, D-07, D-12, D-15, D-17, D-19 (text) | Ledger §A catalogue | Translations | OPEN |
| O-11 | No RestoreSensor (SO-7) | critic C-08 | D-11 | Store seeding | No | OPEN |
| O-12 | Reset: button → Repairs confirmation; action resets all series only (SO-7) | HA open 1; test open 3(4); critic C-09, C-26 | D-11 / D-13 (keeps confirmation) | Ledger §I | Depends on O-34 | OPEN |
| O-13 | Unreadable Store → unavailable + Repairs "start again" (SO-7) | critic C-20; H-18 | none (D-11 silent) | Ledger §H | No | RESOLVED-v0.2 (confirm) |
| O-14 | TEMPERATURE_DELTA device class for margins and dew-point rise | HA open 12; HA §7.12 | D-08 | Baseline: no device_class, ×1.8 (binding) | No | CLOSED 2026-10-07: adopted by the owner (native °C, TEMPERATURE_DELTA, suggested unit at first registration; HA §7.12) |
| O-15 | Name checks: kept in the private record. | HA open 14; D-19; critic C-29 | D-19 (record) | — | **Gate 2** | CLOSED 2026-10-07 |
| O-16 | Name checks: kept in the private record. | D-19; HA §7.1 | — | — | **Gate 2** | CLOSED 2026-10-07 |
| O-17 | Directive Labs Terms and Conditions URL | HA open 15; HA §7.21 | — | Placeholder | **Gate 2** | CLOSED 2026-10-07: owner confirmed https://directivelabs.app/terms.html is live; linked from README and NOTICE |
| O-18 | `codeowners` handle (repo account recommended, not a personal name) | HA open 15 | — | Placeholder | Manifest / Gate 1 | OPEN |
| O-19 | `docs/examples/` privacy rule (climate type and approximate elevation, not town) | HA open 15; HA §7.20 | — | Recommended rule applies | Gate 2 | CLOSED 2026-10-07: owner accepted the recommended rule (climate type and approximate elevation; never a town, address or coordinates) |
| O-20 | TenWolde draft-160P checks (7-day < 98 %, 24-h < 100 % surface RH) as a disabled-by-default legacy diagnostic [TW08-01] | math open 11; OWNER §0.2 | D-13 (addition) | Not built | No | OPEN (recommend defer to v1.1) |
| O-21 | Confidence cap when outdoor data come from a weather service | Surface O-6; Surface open 9 | — | No cap; OUTDOOR_WEATHER_SERVICE flag | No | OPEN (the owner or validation) |
| O-22 | 2 h stale default vs slow-reporting sensors (rests on one vendor [R7-07]) | test open 9 | D-10 | 2 h; reason text points to the option (H-24) | No | OPEN |
| O-23 | Area assignment at device creation (alternative to the device page) | HA open 7 | — | No area field | No | OPEN |
| O-24 | Attic `index_cautious` as a diagnostic entity | HA open 8 | — | Per D-05 | No | CLOSED (follows D-05) |
| O-25 | Advice enum change (`condensation_possible` key; "any"-priority keys removed) | HA open 9 | — | As HA §7.17 | No | RESOLVED-v0.2 (confirm) |
| O-26 | Minimum HA 2025.11.0 | HA open 13; critic C-18 | — | — | — | CLOSED (owner) |
| O-27 | License Apache-2.0; repo AxiomDev135/mold-watch | HA open 15; D-19 / D-20; C-31 | — | — | — | CLOSED (owner) |
| O-28 | τ_C reset on a "favourable" C hour with ΔM = 0 | test open 2; P-M7 | — | Keep the reset (ASHRAE single-surface semantics [ASH-E-09]); M_L > M_C reported | No | RESOLVED-v0.2 |
| O-29 | RH offset applied to readings (not only stored), clamped 0–100, raises PARAMS_CHANGED | test open 8c; Q-4 | D-12 (clarification) | Applied (INFERRED) | No | RESOLVED-v0.2 |

### B. Phase 3 build: verify or implement

| ID | Item | Legacy | Interim | Blocking | Status |
|---|---|---|---|---|---|
| O-30 | P2 over-ice prefactor 6.112 and the over-ice valid range are NIR. Verify from WMO-No. 8 (2023) Annex 4.B. | math open 4; M.5; TV-PSY-4; C-44 | Frost path built; label NIR | **Release** (NIR fails the release) | CLOSED 2026-10-07: WMO-No. 8 (2023) Annex 4.B [WMO8-01, WMO8-02]; labels PROVEN; no NIR left |
| O-31 | Ojanen 2010 Eq. 1, 2 and 8 from a clean copy (cross-check, including the MR/R branch 7–20 °C) | math open 1; M.5 | ASHRAE form implemented | No | OPEN |
| O-32 | Does the recorder write `last_reported_ts` for the last open row at shutdown? (VERIFY-HA) | HA open 4; math open 8 | That row fresh only for the stale limit | No | VERIFIED 2026-10-07 (HA 2025.11.0): not written; interim correct (docs/maintainers/ha_platform_checks.md) |
| O-33 | HA stop timestamp after a clean shutdown and after a crash | math open 8; M.8 | Last persisted timestamp | Phase 3 aggregate | VERIFIED 2026-10-07: crash → end = restart time, closed_incorrect; replay uses the last recorded row (docs/maintainers/ha_platform_checks.md) |
| O-34 | RepairsFlow (fix flows) for custom integrations: reset confirmation and `store_unreadable` | test open 10; H-25 | Ledger §I / §H | Reset design (fallback: action-only reset, needs a D-13 note) | VERIFIED 2026-10-07 by tests (docs/maintainers/ha_platform_checks.md) |
| O-35 | Config subentries: reload, removal and translation behaviour per [SRC-CE]; fallback to one entry per space | D-14; HA §7.2 | Subentries | Phase 3 config flow | VERIFIED 2026-10-07 by tests (docs/maintainers/ha_platform_checks.md) |
| O-36 | hassfest with `strings.json` + generated `en.json` for a custom integration; whether `data_description` supports placeholders | test open 10; C-32 | strings.json is the source | CI | CLOSED 2026-10-07: hassfest green; no placeholder used in data_description (docs/maintainers/ha_platform_checks.md) |
| O-37 | Test fixture and helper names (`recorder_mock` before `hass`; `async_fire_time_changed`) against the pinned package | test open 10 | — | tests/ha | VERIFIED 2026-10-07 by tests (docs/maintainers/ha_platform_checks.md) |
| O-38 | Equipment "running" rules per domain (humidifier `action`, climate `hvac_action`) | HA open 16 | Unavailable = possibly running | No | OPEN |
| O-39 | Statistics behaviour of delta sensors when the unit system changes | HA §7.12 | Baseline | No (see O-14) | CLOSED 2026-10-07: with O-14 the native unit never changes, so a unit-system change is no statistics unit change |
| O-40 | Number selectors label difference units from `hass.config.units`; stored-kelvin values display correctly after a unit-system change | Surface §5.1 HA PLATFORM | ×1.8 conversion in flows | No | VERIFIED 2026-10-07 by tests (docs/maintainers/ha_platform_checks.md) |
| O-41 | Weather entity attribute names and units; whether HA onboarding adds a weather entity by default | Surface §5.7.1; H-11 | Validate in the flow | No | VERIFIED 2026-10-07: `temperature` / `temperature_unit`; onboarding sets up `met` (docs/maintainers/ha_platform_checks.md) |
| O-42 | Recorder default `purge_keep_days` (believed to be 10) | test open 10; H-16b | 10 | No | VERIFIED 2026-10-07: default 10 (docs/maintainers/ha_platform_checks.md) |
| O-43 | TIMESTAMP vs DURATION guidance for `oldest_input_reported` (HA docs page not re-fetched) | HA open 5 | TIMESTAMP | No | CLOSED 2026-10-07: TIMESTAMP kept; `oldest_input_reported` is a point in time (HA `SensorDeviceClass.TIMESTAMP`; DURATION is a fixed duration with time units) (docs/maintainers/ha_platform_checks.md) |
| O-44 | Local `brand/` images from 2026.3 (cosmetic below that) | test open 10; HA §7.2 | Icon in repo | No | CLOSED 2026-10-07: HA 2026.3 serves a custom integration's local `brand/` images (HA developer blog 2026-02-24); `brand/icon.png` and `icon@2x.png` ship |
| O-45 | Merge `calibrated_f` into `calibration_update` in the reference; regenerate V19 (≥ 48 h, ≥ 7 days, plus a 47 h → None row) | C-33; C-27 | — | Vectors | OPEN |
| O-46 | Spec edits: V14 f 0.80 row (from V48); remove the site calibration-factor check; regenerate the vectors JSON | C-13; test open 5 | — | Vectors | RESOLVED-v0.2 (apply) |
| O-47 | Ring buffer and Store size (about 80–120 KB per space; about 1 MB per 10 spaces, written hourly) are UNMEASURED estimates. Measure in the VM kit | math open 9; HA §7.15 | — | No | OPEN |
| O-48 | HA HISTORY / store corrupt-file handling (does HA rename corrupt JSON?) for the "keep the file" rule | C-20 | Integration never overwrites | No | VERIFIED 2026-10-07: HA renames to .corrupt.<time> and returns None; handled (docs/maintainers/ha_platform_checks.md) |

### C. Validation (smoke test, CI reports, community)

| ID | Item | Legacy | Owner | Blocking | Status |
|---|---|---|---|---|---|
| O-49 | Learned-T_g harmonic fit: residual bias on real station data (synthetic ≤ 0.9 K, INFERRED) | Surface O-3; Surface open 8 | Validation | No | OPEN |
| O-50 | Usability: slab-on-grade homes and probe-less ground-coupled spaces showing "uncertain" or "possible": measure the frequency | Surface open 12 | Validation (smoke test, community beta) | No | OPEN |
| O-51 | P-M7 / P-M8 reports (how often and by how much M_L > M_C; C exceedance), quoted in the README | test P-M7 / P-M8; V46 | Phase 3 nightly CI | README text | OPEN |
| O-52 | Model vs observation in both directions (runs ahead in cycling lab tests [R9a-07, R9a-10]; misses growth on air inputs [R2a-31, R2a-45]); no tuning without new evidence | math M.15 | Validation | No | OPEN |
| O-53 | Representativeness of weather-service To (NIR) | Surface open 11; §5.2 | Validation / community | No | OPEN |
| O-54 | Mild-climate calibration frequency (NIR); size of solar bias on calibrated f (NIR) | Surface open 11; §5.5.2 | Validation | No | OPEN |
| O-55 | Surface-estimate accuracy (f 0.70 / 0.50, rim, T_g bound) is UNMEASURED; L7 dropped for v1 | test T8.4; OWNER validation | Validation (v1.1 or community) | No (README states it) | OPEN |
| O-56 | Research gaps stated in the README, not blocking. Each is NIR or not searched: frequency of To < −45 °C and of surfaces > 60 °C; roof-sheathing peaks; timber-frame and manufactured-home f; ceiling temperatures under attics; contact-probe error [R3-29]; salt equilibration time; KCl at 25 °C; covered slabs | Surface open 11; test T12 | Validation / community | No | OPEN |

### D. Legacy ID map
- **Surface:**
  - O-2 → O-07 and ledger §B (collapse rule) / C-36;
  - O-3 → O-49;
  - O-6 → O-21;
  - O-1, O-4, O-5 → retired (never defined).
- **CR-1 to CR-5** → O-01 to O-05.
- **Critic C-15 list** → mapped above:
  - V40 bounded → O-07;
  - D-08 range → O-05;
  - NEAR_BOUNDARY wording → O-08;
  - dead rule 5(c) → O-07;
  - τ_C → O-28;
  - ground_contact → O-06;
  - TEMPERATURE_DELTA → O-14;
  - RestoreSensor → O-11;
  - reset → O-12;
  - condensation → O-09;
  - V43 backfill → RESOLVED-v0.2 (ledger §H, C-16);
  - Store unreadable → O-13;
  - trademark → O-15;
  - Terms URL → O-17;
  - codeowners → O-18;
  - P2 → O-30.


- **O-57** — Owner: the owner. Choose the allowed ranges for two user-adjustable design settings: `joist_offset` (default 5 K) and `probe_frozen_movement` (default 1 K). Status: OPEN; blocks CI guard G-6 and therefore Gate 1. Never invented by the build.
- **O-58** — The single member list for `param_hash` (which setting changes reset or re-tag the index). Status: RESOLVED in v0.2 (Math §M.13 is canonical; Test H-4 and HA §7.8 point to it).


---

# Part G — Remaining cross-section findings (round 4; serious ones closed by C-47…C-51)

| # | Severity | Sections | Where | Problem | Fix |
|---|---|---|---|---|---|
| 1 | major | surface, test, claude, math, ha | Surface §5.11 header 'canonical §A as amended (repair round 2), pending arbiter' and the 5 amended rows; Test T3.5 room terms/exception and T14 §A note; CLAUDE §2.10 last room-term bullet; Math M.7 room terms; Test T14 '§H addendum' and Math M.13 / HA §7.15 third ambiguous-hour category; Surface §5.1 'Arbiter to confirm' note on the outdoor dew point | Three changes to binding ledger text are still marked 'pending arbiter' or 'not ledger text' in the final stage. (1) A script diff shows Surface §5.11 differs from ledger §A only in the 'Raised when' cell of 5 rows: SURFACE_ESTIMATED, AIR_ONLY, OUTDOOR_NOT_COLDER, NO_OUTDOOR_SOURCE and hidden_interface_cooled_wall. The last one widens C-23 to ground-coupled rooms. (2) Ledger C-16 says ambiguous backfill hours are 'only' the last-row-before-stop and CSV cases. Math, HA, Test and CLAUDE all use a third category (row span longer than the stale limit). (3) Canonical §E says the Magnus range is 'never applied to To', yet HA §7.11.2 makes ventilation_adding_moisture unknown when To is outside the Magnus range. Test P-U7 asserts To is never Magnus-checked. The ledger says 'Part 2 wins on any difference', while Surface, Test T14 and CLAUDE (a committed file) say the amended Surface text is the test oracle. So the precedence is contradictory, and the build has two possible oracles. | The arbiter ratifies or rejects each of the three changes and records it as a ledger amendment, for example C-47 (§A five rows), C-48 (§H third ambiguous category, replacing C-16's 'only') and C-49 (a §E clause: 'except To passed to e_w() for the outdoor dew point; that display is unknown outside the range'). Then remove every 'pending arbiter' and 'not ledger text' qualifier from Surface §5.11, Test T3.5/T14, CLAUDE §2.10 and Math M.7, and adjust P-U7 to match. If an amendment is rejected, revert the section text to the ledger wording, and S-23 / S-26 / H-15 / VM-7 with it. |
| 2 | major | math, test, claude | vtt_reference.py example_site_crosschecks() (lines ~2089-2110: the first site's reading as literals); Math intro/M.14; Test T0 community-scope bullet and T2; CLAUDE §4 file layout | Guardrail gap. The reference implementation, which Test and CLAUDE treat as the source of the normative vectors, holds the first site's sensor reading as literals. No section says where vtt_reference.py and vtt_reference_vectors.json live in the repo, or whether they are committed. If Phase 3 commits the reference anywhere outside docs/examples/ (tools/, tests/, docs/), a test-site value ships outside docs/examples/. G-1 cannot catch bare numbers, as Math M.14 itself notes. Math also cites the reference by an absolute working path (vtt_reference.py) that would land in the committed SPEC_v0.2.md. | State one placement rule in Math (intro and M.14), Test T2 and CLAUDE §4. For example: the normative vectors JSON is committed as tests/core/vectors.json (generic only). vtt_reference.py is either not committed, or committed (for example tools/vtt_reference.py) only with example_site_crosschecks() moved to docs/examples/site_crosschecks.py. Replace the absolute paths in Math with repo-relative paths. Add a guard self-test asserting that no file outside docs/examples/ defines EX01–EX03. |
| 3 | major | math, surface, ha | Canonical §A PARAMS_CHANGED text ('Use 'Recompute from history' to apply the new settings to stored data') vs Math M.13 recompute ('Members 5 to 7 … cannot be re-applied'; recompute still clears PARAMS_CHANGED); HA §7.16 recompute row | The shipped flag text promises that recompute applies the new settings to stored data. Math M.13 says recompute cannot re-apply members 5–7 (RH offset, linked input entities, stale and frozen limits, probe_frozen_movement). It replays those hours as stored, yet still clears PARAMS_CHANGED. So after one of those changes the UI tells the user something false, and the flag is cleared without the change ever being applied to history. | Choose one. (a) Arbiter amends the §A PARAMS_CHANGED text, for example: '…Recompute from history re-applies model settings to stored data; sensor, offset and freshness changes apply only to new hours.' (b) Recompute keeps PARAMS_CHANGED when only members 5–7 changed. Add one HA test (H-19) per member group. Mirror the rule in HA §7.16 and the README. |
| 4 | major | ha, test | HA §7.17 advice catalog 'Grade' column ('modeled') vs Test H-22 ('one evidence grade from {field, lab, modelled, guidance, vendor}') and D-15 ('modelled') | The evidence_grade values disagree. HA uses `modeled` for 8 advice keys (and the grade cell for outdoor_air_drier also carries a parenthetical). H-22 and D-15 require `modelled`. A correct build of the HA catalog fails H-22. The footer row's grade is 'n/a', which is not in H-22's set either. | Fix one enum: {field, lab, modeled, guidance, vendor}, US spelling per D-19, recorded as an editorial D-15 change in the SO-6 bundle; or `modelled` everywhere. Use it in HA §7.17 and H-22. Move the parenthetical out of the grade cell. State that `footer_disclaimer` carries no grade, or exempt it in H-22. |
| 5 | major | test, ha, surface | Test S-11 ('without it the diagnostic is unavailable, never off') and S-12 ('unavailable without outdoor RH') vs HA §7.11.2 ventilation_adding_moisture ('State unknown when outdoor RH is missing or To is outside the Magnus range') and Surface §5.7.5 ('the diagnostic's state is unknown') | Two sections specify state unknown (available entity, None state). The test asserts unavailable. For outdoor_air_drier, HA lists it as 'all, with outdoor RH' (created only when outdoor RH is configured) and gives no state for a missing hour. The test oracle and the entity spec disagree. | Pick one behaviour for both binaries. Recommended: unknown (available, state None) when outdoor RH is configured but missing or invalid this hour, or To is outside the Magnus range; and not created when no outdoor RH source is configured. Write it into HA §7.11.2 and Surface §5.7.5, and change S-11 / S-12 to match. |
| 6 | minor | ha, claude | HA §7.21 ('README and NOTICE: … the WHO verbatim lines [R1-42, R6a-14]') vs HA §7.22 NOTICE contents (no WHO lines), CLAUDE §2.11 ('only in the README') and D-18 ('The README may quote WHO verbatim only') | HA §7.21 puts the WHO quotes in NOTICE. D-18, CLAUDE §2.11 and HA §7.22's own NOTICE list keep them in the README only. | Remove 'the WHO verbatim lines' from the HA §7.21 NOTICE bullet, so they appear in the README only. |
| 7 | minor | claude | CLAUDE §2.3 ('Only index_cautious and the surface entities can go unavailable in those hours'); CLAUDE §3 diagram ('diagnostics.py … calibrated f') | (1) HA §7.11.1 and canonical §L also make risk_possible and condensation_possible unavailable when C is paused, so the CLAUDE statement is too narrow. (2) Math M.1 puts calibrated f in core/surface.py, not core/diagnostics.py. | (1) Change it to 'only index_cautious, risk_possible, condensation_possible and the surface entities (canonical §B, §L)'. (2) Move 'calibrated f' from the diagnostics.py line to the surface.py line. |
| 8 | minor | test, surface, math | Test header line 17 ('vtt_reference.py rev 0.5'); Surface header ('vtt_reference.py (model version 0.2)'); Math intro (revision 0.6) and source-note path 'research_extra/SOURCE_NOTE_ASHRAE160_ADDENDUM_E.md' vs CLAUDE §0 'claude/mold/research/SOURCE_NOTE_ASHRAE160_ADDENDUM_E.md' | Three different revision labels are given for the one reference file that supplies the vectors. The project path of the ASHRAE source note also differs between Math and CLAUDE. | Cite 'vtt_reference.py revision 0.6' in Test and Surface. Use the project path claude/mold/research/SOURCE_NOTE_ASHRAE160_ADDENDUM_E.md in Math. |
| 9 | minor | math | Math M.7 room terms ('Ground-contact room (Test T3.5: "ground-coupled room")') and M.10 notes | Surface §5.7, Test T3.5 and CLAUDE §2.10 define the term once as 'ground-coupled room'. Math names the same term 'ground-contact room'. That breaks the 'one canonical definition used identically everywhere' rule. | Rename it to 'Ground-coupled room' throughout Math M.7 and M.10. Keep the definition text unchanged. |
| 10 | minor | test, math | Test H-35 ('Drive each verdict rule once'; 'reason (one of the 12 canonical §J keys)') vs Math M.10 ('ground_needs_probe is not emitted by the current rule set'; rule 5 defensive) and mold_risk unavailable when air is invalid | H-35 cannot drive rule 5, because Math proves it unreachable. not_valid can never be observed, because mold_risk is unavailable whenever air is invalid. As written, the test cannot pass. | In H-35, drive rules 1–4 and both rule-2 room_air variants. Assert that the enum and translations contain ground_needs_probe and not_valid, but do not require them to be emitted. Add a note in Math M.10 that not_valid exists for the translation set only. |
| 11 | minor | ha | HA §7.11.1 confidence row ('Attribute `reason`'); mold_index attributes ('decline_coefficient') vs Math M.4 ('The Mold index entity's attributes show k3 and its source') and ASH-E-10 / ASH-E-13 | (1) The confidence `reason` attribute has no defined key set or text anywhere, yet H-21 requires every attribute value to have a translation. (2) ASH-E-10 / ASH-E-13 require the decline coefficient and its rationale to be reported, and Math says the entity shows k3 and its source. HA lists only `decline_coefficient`. | Define the confidence.reason keys in HA §7.11.1, for example {probe, calibrated, interior_room_air, design, bracket, garage_cap, history_short_cap, data_quality_drop}, or delete the attribute. Add a `decline_coefficient_source` attribute to mold_index (key from the k3 option, for example ashrae_default / ojanen / spruce). |
| 12 | minor | ha | HA §7.13 availability mapping, row 'Outdoor configured but stale, frozen or invalid' | The row lists data_problem On and fix_outdoor_source but not NO_OUTDOOR_SOURCE. Canonical §A raises NO_OUTDOOR_SOURCE when outdoor T is 'not configured or valid this hour', and VM-8 and F-2 expect it during an outage. Only the 'not configured' row names the flag. | Add 'NO_OUTDOOR_SOURCE (plus INPUT_STALE / INPUT_FROZEN / INPUT_INVALID on the outdoor role)' to the stale/frozen/invalid row. |
| 13 | minor | ha, surface | HA §7.20 rule ('No … city, region, … climate zone … anywhere except docs/examples/') vs Surface §5.12 README climate evidence map (Kitchener ON, Cloquet MN, Ithaca NY, Tennessee, Louisiana, FL, 'US Southeast (NC …)', CZ 2A, CZ 4C) and D-21 | As written, the HA sanitisation rule bans every city, region and climate zone in all committed files. The binding README map (D-21) has to name the research-study locations and climate zones, so the README would violate HA §7.20. | Narrow HA §7.20 to 'of the test site' (its town, region, climate zone, readings, room names), and state that research-study locations and climate zones cited with claim IDs are allowed in the README and docs. |
| 14 | minor | math, ha, test | Math M.1 DP register ('Every DP in the spec') vs HA §7.11.1 'precision 2' / calibrated_factor '2 decimals', HA §7.6 T_g 'step 0.1', Math M.13 param_hash 'sha256 (16 hex characters)', Test T6 / Gate 1 'core branch coverage ≥ 90 %, DP' | Guardrail gap. These numbers live in glue or core code or are called DPs, but the register has no Param for them. G-6 ('no numeric literal outside core/const.py except 0, 1, 100') would fail on display precision 2, selector step 0.1 and the hash length 16. The coverage DP has no register entry, range or decision ID. | Add register rows, for example DISPLAY_PRECISION_INDEX = 2 (fixed, D-13), TG_ENTRY_STEP = 0.1 (fixed, D-06), PARAM_HASH_HEX_LEN = 16 (fixed, D-11). Either list CI_CORE_BRANCH_COVERAGE_PCT = 90 as a CI DP or relabel it TP in Test T6/T9. |
| 15 | minor | surface, ha, test | Spec §0.3 open-items register (arbiter output) rows O-01, O-10, O-45, as cited by Surface §5.14, HA §7.26, Test T12 | The sections and the register disagree. (1) The sections cite 'O-01 (b)' for SO-8 (b), tolerance-to-confidence SIGN-OFF NEEDED, but register O-01 covers only CR-1. (2) Sections give the SO-6 / O-10 decision list as D-02, D-03, D-05, D-07, D-12, D-15, D-17, D-19, D-21; register O-10 omits D-03 and D-21. (3) O-45 is done (V19 regenerated; Surface flags it), but the register still says OPEN, and Test T12 lists it without a status. | Register: add part (b) to O-01; add D-03 (rationale) and D-21 (committed-copy redaction) to O-10's Changes; set O-45 to RESOLVED-v0.2. Test T12: mark 'O-45 (resolved)'. |

---

# Part H — Reconciliation ledger


# Hygrisk spec v0.2: reconciliation ledger (binding)

- **Arbiter:** chief arbiter. **Date:** 2026-10-04.
- **Scope:** design spec only. No Home Assistant changes and no code.
- **Precedence used:**
  1. OWNER_DECISIONS.
  2. The ASHRAE source note (ASH-E-01 to ASH-E-13).
  3. The decision record D-01 to D-21.
  4. This ledger.
  5. Section text.
- **ID schemes:**
  - **C-01 to C-29:** critic findings, in critic.json order.
  - **C-30 to C-46:** contradictions the critic missed.
  - **SO-1 to SO-8:** items for the owner's sign-off.
  - **O-01 onward:** the consolidated open-items register.
  - Do not confuse these with the test plan's own IDs. The test plan's C1 to C11 are site comparisons and its S-1 to S-22 are surface tests. Those keep their names.
- **Editors:** copy the CANONICAL DEFINITIONS block (Part 2) verbatim into the named sections. Where a section's text disagrees with Part 2, Part 2 wins.

**Verification summary**
- I checked all 29 critic findings against the section text, the decision record, the research claim files and `vtt_reference.py` / `vtt_reference_vectors.json`.
- 27 are correct as stated.
- **C-13** is correct, but one of its locations is wrong: HA §7.19 item 9 contains no site calibration factor.
- **C-16** is correct on the contradiction, but its weather fix is partly wrong (see C-16).
- No finding resolves as "no change" in full.

---

## Part 1: Resolutions, one per finding

### C-01 (major): D-02 gate switches and the VS-only contingency
- **Verified.** The following still use the gate switches or the contingency:
  - Test T1 (EG-1 to EG-4), F-9, T6 `release.yml` and Gate 1;
  - HA §7.7 Step 5 ("If the D-02 gate fails…");
  - Surface §5.11 (the MATERIAL_CLASS_SUBSTITUTED row);
  - CLAUDE.md §2.9 and §7 (release adds).
- Math §M.5 removed the switches.
- **Binding:** option (a). The gate is CLOSED per OWNER_DECISIONS and ASH-E-03 to ASH-E-11. No switch constants exist.
- **Canonical evidence-gate set (Test T1):**
  - **EG-1, constant pins.** `tests/core/test_const_pins.py` asserts that every VTT constant in `core/const.py` equals its ASH-E value and carries that claim ID. The constants are:
    - RHcrit cubic coefficients, plateaus (80 / 85) and branch limits (20 °C / 7 °C) per class [ASH-E-03, ASH-E-05];
    - 168, −0.68, −13.9, 66.02 and the +0.14·W term, with no SQ term [ASH-E-06];
    - W, k1 (M < 1 and M ≥ 1), A, B and C per class [ASH-E-11];
    - 2.3 in k2 [ASH-E-07]; the sign of C [ASH-E-08];
    - decline −0.00133 / 0 / −0.000667 with the 6 h and 24 h edges [ASH-E-09];
    - k3 default 0.1 [ASH-E-10];
    - M0 = 0 and the floor at 0 [ASH-E-01].
  - **EG-2:** V20, the two published RHcrit forms agree [ASH-E-03, ASH-E-04].
  - **EG-3:** V44, the independent implementation agrees.
  - **EG-4:** DELETED.
  - **EG-5:** unchanged (external trajectory: NIR, record "none found", not blocking).
- **Delete:**
  - F-9;
  - the EG-4 contingency;
  - the `release.yml` assertion on the switches. It becomes "EG-1 to EG-3 pass and no `NIR` label in `core/const.py`";
  - the Gate 1 clause "EG-1, EG-2 and EG-4 pass (EG-3 True)". It becomes "EG-1 to EG-3 pass";
  - the HA §7.7 Step 5 contingency sentence;
  - the CLAUDE.md §2.9 gate-flag and VS-only bullets. They become: "Do not change `core/vtt.py` without updating, in the same PR, `docs/EVIDENCE_LOG.md`, the EG-1 pins and the reference vectors";
  - the D-17 row "W/SQ unconfirmed".
- **MATERIAL_CLASS_SUBSTITUTED:** RESERVED. It is not shipped in v1: no enum value, no translation, no test. It is listed in the catalogue only as reserved. This is covered by OWNER_DECISIONS ("not built") and logged in SO-6.
- **D-07:** the line "If D-02 fails, S becomes VS" is marked obsolete.
- **Sections:** test, ha, surface, claude, plus a decision-record annotation of D-02 / D-07 / D-17.

### C-02 (major): two flag catalogues
- **Verified.** Surface §5.11 uses runtime placeholders. HA §7.17 forbids them: state and attribute translations take no placeholders [HA-I18N]. The texts and semantics differ (out_of_range "skipped", params_changed, near_boundary, liquid_water). New codes are scattered across sections.
- **Binding:**
  - There is ONE normative catalogue: Part 2 §A. It is placeholder-free and has no temperatures with units.
  - Surface §5.11 is replaced by Part 2 §A.
  - HA §7.17 "Validity flags" is replaced by a pointer to Surface §5.11.
  - Variable details move to attributes (listed in §A).
  - Codes are UPPER_SNAKE in core (`core/flags.py`). Translation keys and attribute values are the lower_snake of the code.
  - Context variants are separate lower_snake keys: `hidden_interface_cooled_wall`, `out_of_range_air`, `out_of_range_hot`. Dotted keys such as `HIDDEN_INTERFACE.cooled_wall` are not valid HA translation keys.
  - OUT_OF_RANGE uses the held/decline semantics, kind I.
- **Added codes:** HISTORY_APPROXIMATE, WARMUP_SKIPPED and OUTDOOR_WEATHER_SERVICE. These are D-12 additions (SO-6).
- **Not validity flags; they are entity attributes:**
  - FROST becomes the Condensation attribute `kind` = `frost`;
  - NO_GROWTH_TEMPERATURE, OUT_OF_RANGE and INPUT_INVALID as solver results become the `reason` attribute of `critical_surface_temperature`.
- **BACKFILL_APPROXIMATE is not created** (see C-16).
- **Sections:** surface, ha, math (M.11 / M.12 reason names), test (H-21 uses the §A list).

### C-03 (major): range handling in the HA glue
- **Verified.** HA §7.13 says "T outside −45 to +60 °C → None". HA §7.16 `record_surface_reading` rejects values outside −45 to +60. HA §7.6 validates T_g against −45 to +60.
- **Binding:** Part 2 §E (CR-5 as written in Surface §5.1 and Math §M.3).
- **HA §7.13 Invalid row:** non-numeric, NaN, ±inf, wrong or missing unit, RH outside 0–100, or temperature outside its role's plausibility range (Part 2 §E) → None + INPUT_INVALID. The Magnus range is never checked in the glue.
- **HA §7.16 step 1:** a reading outside the probe plausibility range is an error.
- **HA §7.6:** T_g must be inside the outdoor plausibility range (DP) after conversion. Error `ground_reference_out_of_range`.
- **New HA tests:**
  - outdoor −50 °C gives valid decline hours, not INPUT_INVALID;
  - attic air 65 °C gives held hours and OUT_OF_RANGE (`out_of_range_air`), with no data_problem;
  - a spot reading of 70 °C is accepted (held).
- `data_problem` never turns on for OUT_OF_RANGE (C-35).
- **Changes D-08** (CR-5) → SO-2.
- **Sections:** ha, test.

### C-04 (major): CR-3 and CR-4 fields missing from the HA flow; ground_contact default
- **Verified.**
- **Binding:**
  1. **`exterior_surface` replaces `exterior_wall`** (room and bathroom; yes / no / not_sure, where not_sure = yes).
     - Exact en question: "Does any wall, ceiling or floor of this room face outdoors or an unheated space (attic, crawl space, garage, open area under the floor)?"
  2. **`room_above`** (crawl_space only; optional): select from this site's room and bathroom spaces.
  3. **`joist_offset`** (crawl_space; a temperature difference; default 5 K [R3-43, DP]; in Space reconfigure → Space details).
  4. **`air_sensor_rating_min` / `air_sensor_rating_max`** (optional, absolute temperatures in the user's unit; Space reconfigure → Sensor accuracy). Outside the rating → SENSOR_RANGE.
  5. **`calibration_night_only`** (default on) and **`clear_calibration`** (Space reconfigure → Calibration).
  6. **`probe_frozen_movement`** (a temperature difference, default 1 K, DP; Site options → Freshness).
- **Ground contact (room and bathroom):**
  - **Required, with no preselected value.**
  - Choices: none / below_grade / slab / not_sure. not_sure maps to below_grade (ground-coupled, conservative).
  - Add a not_sure row to the Math §M.10 kind table: path bracket, ground_coupled yes.
  - Extend T3.5 with not_sure. Extend H-2 with every new field.
- **Advice `add_outdoor_source` text:** "This space has a surface facing outdoors or an unheated space, but no outdoor temperature is set. Add any outdoor temperature sensor or a weather integration to the site."
- `calibrated_factor` applies to room and bathroom spaces with `exterior_surface` ≠ no.
- **Changes D-05 (CR-3) and D-14 (CR-4, ground contact Required)** → SO-3.
- **Sections:** ha, math, test.

### C-05 (major): verdict glue contract when E or C is unavailable this hour
- **Verified.** Neither Math nor HA defines whether the stored M or None is passed.
- **Binding:** Part 2 §B (glue contract and `mold_index` series rule). Add it to Math §M.7.
- Add these V40 rows (verdict-level; no new numbers):
  - exterior room, outdoor drops for 4 h after valid E (stored M_E 0.4): M_L 0.5 → `uncertain`;
  - same with M_L 2.5 → `elevated`, `at_least`;
  - crawl with a stale probe (stored M_E 3.5), M_L 0.5, C unavailable → `uncertain`.
- No decision change. This clarifies D-04 and D-17.
- **Sections:** math, ha, test.

### C-06 (major): confidence-drop set
- **Verified** (Surface §5.10 vs Test Q-2 and T8.2 expectation 6).
- **Binding:**
  - Surface §5.10 is the single definition. The interim set is the literal D-12 set (Part 2 §C).
  - Q-2 is unblocked. Core holds the set as one DP tuple in `core/const.py`. Q-2 is parametrized over both the literal set and the CR-1 set, which proves CR-1 is a one-constant change. The product ships the literal set until SO-8.
  - PARAMS_CHANGED is dropped from the Test proposal. It stays kind I.
  - T8.2 expectation 6 → "Confidence follows Part 2 §C".
- New codes (HISTORY_APPROXIMATE, WARMUP_SKIPPED, OUTDOOR_WEATHER_SERVICE) are kind I and do not drop confidence, so D-12's literal set is unchanged.
- **Sections:** test, surface (mark as single source), ha (point to it).

### C-07 (major): Result limited
- **Verified.** Literal D-13 keeps the binary permanently on. Math and H-26 exclude NEAR_BOUNDARY. HA routes `warmup_skipped` into it.
- **Binding:** one rule everywhere, the CR-2 RL column (Part 2 §D). NEAR_BOUNDARY is excluded as part of CR-2.
- Two attributes:
  - `flags`: all active codes;
  - `limiting_flags`: the RL subset.
- Literal D-13 is rejected as the interim rule because it is a correctness defect: the binary is always on, and how often it fires depends on climate. It also cannot be implemented consistently with Math §M.16.
- **Changes D-13** → SO-1. Phase 3 entity work on `result_limited` waits for SO-1.
- **Sections:** surface, ha, math, test (H-26).

### C-08 (major): RestoreSensor
- **Verified.**
- **Binding:** HA §7.15 wins. There is no RestoreSensor. The Store is the only persisted source. Index-type entities are seeded from the Store at startup. Instantaneous entities stay unavailable until the first valid hour closes after startup (Part 2 §H).
- **Edits:**
  - Math §M.13 "Write points" sentence → "Sensor entities do not use RestoreSensor. Index entities are seeded from the Store; instantaneous entities stay unavailable until the first valid hour closes (HA §7.15)."
  - H-14 pass → "M, timers, accumulator, input trackers and last processed hour restored exactly; no RestoreSensor; index entities show Store values; instantaneous entities unavailable until the first valid hour."
  - CLAUDE.md §2.8 → "The HA Store is the only persisted source; no RestoreSensor."
- **Changes D-11** (mechanism only) → SO-7.
- **Sections:** math, test, claude.

### C-09 (major): reset confirmation
- **Verified.**
- **Binding:** option (a), which keeps D-11's "(with confirmation)" intact (Part 2 §I).
  - Pressing the button creates a fixable Repairs issue. The index resets only on confirm.
  - The action requires `confirm: true`.
  - Delete from HA §7.9 the sentence "There is no reset-confirmation issue". Add `confirm_reset_<subentry_id>` to its table.
  - HA §7.16 "Reset button" is rewritten per §I.
- H-25, VM-14 and CLAUDE.md stand as written.
- **HA PLATFORM:** RepairsFlow support for custom integrations (O-34).
- **Sections:** ha.

### C-10 (major): probe-frozen rule
- **Verified.**
- **Binding:** Surface §5.6 / V29 / S-22 (Part 2 §F).
- The HA §7.13 row "Frozen (single probe)" is replaced by §F.
- **New HA test:** a slab probe steady for 48 h while the space air range is ≤ 1 K and To is absent or steady → not frozen.
- **Sections:** ha, test.

### C-11 (major): thermal-regime entity
- **Verified.**
- **Binding:** Surface §5.2, made precise in Part 2 §G.
  - HA §7.11.3 `thermal_regime` notes are replaced by §G.
  - S-21 is unblocked, with tests for each state.
- **Sections:** ha, test, surface (adds the 18-hour reference requirement in §G).

### C-12 (major): module layout and where constants live
- **Verified.**
- **Binding:** Part 2 §K.
  - Every number lives in `core/const.py` as a `Param` with label ∈ {PROVEN, INFERRED, UNMEASURED, NIR, DP}. DPs also carry an allowed range, a decision ID and `why`.
  - There is no `params.py` and no `dp.py`. HA §7.3, §7.6, §7.8, §7.19 and §7.24 replace "`core/dp.py`" / "`core/params.py`" with "`core/const.py` (DP-labelled Params)".
  - `script/gen_translations.py` and `script/gen_sources.py` read `core/const.py`.
  - G-6 allows numeric literals only in `core/const.py` (plus 0, 1, 100 and indices).
- **Why this option:** three of the four documents (Math, Test, CLAUDE.md) already use it, and one labelled `Param` type covers both evidence and DPs. That means the fewest edits.
- **Sections:** ha, math (M.1 table gets freshness.py, surface.py, flags.py, advice.py), test (G-6 unchanged), claude (§3, §4).

### C-13 (major): test-site calibration factor
- **Verified.** The value is in Surface §5.5.1 (the first site's calibration factor and its f equivalent) and Math V14 (the site-derived f row and the site calibration-factor check).
- The critic's location "HA §7.19 item 9" is wrong: that item has only f = 1/cf.
- **Binding:**
  - **Surface §5.5.1, third "Context only" bullet** → "An HA mold_indicator calibration factor cf converts as f = 1/cf; the HA docs example cf 2.0 is f 0.50 [R3-09, R8a-11]. It is not a wall value."
    - The Dublin Rsi 0.13 sentence moves to the research notes only. It is not product text.
  - **Math V14:** replace the site-derived f row with f 0.80 → Ts 16.000, RHs 64.286 (identical inputs; values from V48 in the reference).
    - Replace the cross-check with "self: cf 2.0 → f 0.500 [R3-09, R8a-11]".
    - Regenerate the vectors JSON. EX01 to EX03 keep site cross-checks (docs/examples only).
  - **Test T2:** delete the two bullets about V14's `check` field. Add "V14 shares V48's cf 2.0 / 1.25 points".
  - **Decision record D-05 context row:** "<the first site's calibration factor and its f equivalent> [R3-09]" → "HA cf example 2.0 = f 0.50 [R3-09, R8a-11]". This is editorial (SO-6 bundle).
- **Sections:** surface, math, test.

### C-14 (major): bare ±0.5 model error and the band_source enum
- **Verified.**
- **Binding:**
  - The Part 2 §J wording is used everywhere (NEAR_BOUNDARY text, the `mold_index` attribute and README item 3).
  - The bare `model_error` attribute is deleted from `mold_risk` and `mold_index`.
  - `band_source` enum: `measured` / `calibrated` / `design` / `room_air` / `bracket`. This equals the Math verdict return (`e_method` or `bracket`).
  - `surface_method` stays the D-12 enum: measured / calibrated / design / room_air / bounded. That is a different concept.
  - The `mold_risk` `reason` key set is in §J.
  - Test V-9 text → the attributed wording.
- **Changes D-04's reason text** (to stay consistent with D-18) → SO-4.
- **Sections:** ha, surface, test, math (V-9 wording ref).

### C-15 (major): no consolidated open-items register
- **Verified.** O-1, O-4 and O-5 are cited nowhere and defined nowhere; only O-2, O-3 and O-6 appear (Surface).
- **Binding:**
  - The register in `open_items_register_md` is the single list (O-01 onward). Legacy IDs are mapped in its "Legacy" column. O-1, O-4 and O-5 are retired as never defined.
  - Every section replaces "open item", "see the open items" and "O-n" references with the new O-number.
  - Spec v0.2 gets a section "§0.3 Open items and change requests" that contains the register.
- **Sections:** math, surface, ha, test, claude.

### C-16 (major): backfill rule
- **Verified on the contradiction.**
- **Partly rejected fix.** The critic says HA's weather backfill (each row's `last_updated` as a report) contradicts HA §7.13. It does not. In the live tracker (§7.13 rule 1), any weather update is a report, and only a change in the converted temperature is a value change. `last_updated` is unusable for the frozen test, not for freshness. Making backfill count only temperature changes as reports would make backfill diverge from live and break the "exactly the live method" rule (D-11).
- **Binding:** Part 2 §H (backfill).
  - The report time is `last_reported_ts`, or `last_updated` when the column is NULL. The recorder stores NULL exactly when the two are equal [SRC-REC].
  - The only ambiguous row is the last row before an HA stop. It is fresh only for the stale limit and is cut at the stop.
  - There is no backfill-only 24 h hold and no BACKFILL_APPROXIMATE.
- **Edits:**
  - **Math §M.13:** rewrite the "Backfill … NOT guaranteed identical" bullets to §H. V43 stays as a documentation vector of the change-only hazard; its "hold to 24 h" output is labelled "not product behaviour".
  - **Test T4 parity rule:** the "open item" sentence becomes the §H rule. Ambiguous hours are only those that depend on a last-row-before-stop with unknown `last_reported`, or come from a CSV replay.
- **Residual limitation** (README): a weather source that refreshes other attributes while its temperature feed is dead looks fresh. The frozen limit catches it after 24 h.
- **Sections:** math, test, ha (adds the last-row wording only).

### C-17 (major): Condensation in probe-only spaces; partial C
- **Verified.** The garbled 7.11.0 row is confirmed. V24 drives `possible_binary` from a partial C. The vectors JSON confirms M_C 4.554 with `partial: true`.
- **Binding:** Part 2 §L.
  - The corrected 7.11.0 table replaces HA's.
  - A partial C advances series C, is shown on `index_cautious`, and drives `risk_possible` and `condensation_possible`, each with attribute `partial: true`.
  - The verdict treats a partial or collapsed C as None (C-05).
- **Test updates:**
  - S-8 and H-26 → §L;
  - the Surface §5.4 row-1 text and the T3.3 V24 bullet state that V24 is an outdoor-missing (partial) case.
- **Changes D-13** ("Condensation on best-available Ts ≤ Td" → unavailable where no best estimate exists) → SO-5.
- **Sections:** ha, surface, test.

### C-18 (minor): minimum HA version
- **Verified.**
- **Binding** (OWNER_DECISIONS): `hacs.json` `homeassistant: "2025.11.0"`.
  - `brand/icon.png` is required in the repo (HACS check, G-8). Local brand display is cosmetic below 2026.3, and the README says so.
  - CI tests on 2025.11.0 and on the latest release.
  - The T6 sentence "it must be at least the version that supports config subentries and local `brand/` images" → "the declared minimum is 2025.11.0 (owner decision); it covers subentries (2025.3.0) and TEMPERATURE_DELTA (2025.11.0)".
- **Sections:** test.

### C-19 (minor): CI guard definitions
- **Verified.**
- **Binding:**
  - One guard spec: Part 2 §M. It replaces both T5 and HA §7.20's "CI banned_strings.yml". HA §7.20 keeps the rules and points to T5.
  - EQUIPMENT_HEAT text: "not a reliable floor".
  - G-4 allowlist keys: `selector.agency_reference.options.ashrae_pd` and the salt-check help key.
  - The tolerance help text must not print "±0.6 °C"; the value shows in the field.
- **Sections:** test, ha, surface.

### C-20 (minor): unreadable Store
- **Verified.**
- **Binding:** the critic's recommendation, made precise in Part 2 §H.
  - The file is kept (never overwritten).
  - Index and risk entities are unavailable and the series are paused.
  - A fixable Repairs issue `store_unreadable_<entry_id>` offers one fix, "Start again from zero". It resets every series, backfills what the recorder still holds, and sets HISTORY_SHORT and HISTORY_BROKEN.
  - "Recompute from history" is not offered, because the ring buffer lives in the unreadable Store.
  - A Store from a newer schema version is handled the same way. Its fix warns that the newer saved history will be discarded.
- **Edits:**
  - HA §7.9 row and §7.15 startup step 1 are rewritten to this.
  - H-18 pass → this behaviour.
  - Math §M.13 `schema_version` note → "refuse; glue raises `store_unreadable`".
- D-11 does not cover this case, so no decision changes. It is listed in SO-7 for visibility.
- **Sections:** ha, test, math.

### C-21 (minor): ground reference attributes and unit
- **Verified.**
- **Binding:**
  - The site entity `ground_reference` is always available.
  - Its state is the T_g in use, or unknown (None) while `source` = `none`.
  - Attributes:
    - `source` ∈ {`entered`, `learned`, `none`};
    - `days_of_data` (valid daily means held);
    - `valid_days_in_window` (valid days in the latest 405-day window).
  - HA's `coverage` attribute is deleted.
  - The T_g unit select uses `selector.temperature_unit` (celsius / fahrenheit / kelvin), the same key as `record_surface_reading`, defaulting to the HA unit system (D-06 "any unit").
  - VM-10's "learning n of 365 days" reads `valid_days_in_window`.
  - H-28 adds these attributes.
- **Sections:** ha, test.

### C-22 (minor): fields narrowed in the HA flow
- **Verified.**
- **Binding:** D-14 as written.
  - `equipment_entity` / `near_equipment`, `wood_mc`, `probe` and `duct_probe` are offered for every space type.
  - `reference_space` is offered for bathrooms only.
  - `wood_mc_measured` exists wherever `wood_mc` is configured. Its reference lines keep their crawl-study labels.
  - `wood_emc` (estimate from air) stays crawl and attic only (D-13).
- **Sections:** ha.

### C-23 (minor): when HIDDEN_INTERFACE is raised
- **Verified.**
- **Binding:**
  - Raised for:
    - the below_grade type, and rooms or bathrooms with ground contact below_grade or not_sure, when `wall_covering` ≠ bare (not_sure counts as covered) [D-16, R4a-41, R6b-20];
    - sealed, hybrid and unknown crawls [R4a-21, R6b-44].
  - Not raised for slab rooms (covered slabs NIR).
  - The `hidden_interface_cooled_wall` variant: exterior-surface room or bathroom, in hours with To ≥ Ti.
- Surface §5.11 "Raised when" → this. Surface §5.7.4 method-1 flags drop the unconditional HIDDEN_INTERFACE.
- **Sections:** surface.

### C-24 (minor): critical surface temperature with no root
- **Verified.**
- **Binding:**
  - The entity row in HA §7.11.1: available; state unknown (None) when the solver returns None.
  - Attribute `reason` ∈ {`no_growth_temperature`, `out_of_range`, `input_invalid`}, translated under `state_attributes` (Part 2 §A2).
  - Unavailable only when the air inputs are invalid.
- **New HA test:** air 20 °C / 20 % → state unknown, reason `no_growth_temperature`, entity available (V13).
- **Sections:** ha, test.

### C-25 (minor): liquid_water text
- **Verified.** The HA text edges toward a fix-effect claim (D-18).
- **Binding:** the Surface wording, basis [R4b-09, R5-09] (Part 2 §A). HA's extra basis IDs [R1-44, R6a-42] are dropped from the flag.
- **Sections:** ha.

### C-26 (minor): recompute start; per-series reset
- **Verified.**
- **Binding:**
  - **Math §M.13 adds:** "`recompute_from_history` restarts every series at M = 0, τ = 0 and replays the ≤ 720-hour ring with the current parameters."
  - **Its result text (exact en):** "Recompute starts from zero and replays at most the last 30 days of stored data. Index accumulated before that is discarded, so the result can understate risk."
  - Recompute clears PARAMS_CHANGED. It sets `first_hour` to the first replayed hour, so HISTORY_SHORT follows Part 2 §N.
  - **Reset is all-series only.** The `series` field is deleted from `reset_index` (D-11 "restarts the index from 0"; avoids L/E/C ages that do not match).
- **Sections:** math, ha.

### C-27 (minor): citation for the ≥ 48 h rule; T3.5 dimensions
- **Verified.**
- **Binding:**
  - S-4 citation → "(DP; Surface §5.5.2)".
  - Math §M.12 calibrated-f row adds "and ≥ 48 qualifying hours; night hours only by default (Surface §5.5.2)".
  - T3.5 dimensions add:
    - `exterior_surface` (yes / no / not_sure);
    - ground contact not_sure;
    - crawl `room_above` linked or not;
    - partial C (outdoor missing with T_g present);
    - collapsed C.
- See C-33 (V19 must be regenerated).
- **Sections:** test, math.

### C-28 (minor): WHO claim IDs
- **Verified.**
  - R1-42 and R6a-14 are WHO health-effects / avoidance quotes.
  - R1-41 and R2b-39 are the same WHO "no quantitative thresholds" quote.
- **Binding:**
  - README item 8 quotes verbatim only the claims D-18 names: [R1-42, R6a-14].
  - R1-41 may be cited (not quoted) in the must-not-claim list as the basis for "no safe level".
  - G-5's verbatim-quote exception covers exactly [R1-42, R6a-14].
- **Sections:** ha (§7.19 item 8).

### C-29 (minor)
- Name checks: kept in the private record.
- **Sections:** ha (reference only), decision record annotation.

---

### Contradictions the critic missed (C-30 onward)

#### C-30 (MAJOR): Test T8 still plans a 2–4 week field run
- T8 heading, T8.1 Stage B, T8.5 ("Minimum 14 days"), Gate 1 ("Stage A replay ran with C1 and C2 at 100 %") and Gate 2 ("re-run at least 7 days") contradict OWNER_DECISIONS. Those replace L6/L7 with a short install smoke test: hours, not weeks, with the owner's OK. T0 L6 already says this.
- **Binding:** Part 2 §O rewrites T8 and T9.
- T10 is marked "outside v1 (owner decision: no probes)". It is kept only as a future note.

#### C-31: owner-decided repo, license and codeowners still shown as open
- **Where:** HA §7.4 (`<org>/<repo>`, `@<org-or-maintainer-handle>`), HA §7.22 ("Recommendation; the owner decides", MIT alternative), Test Gate 2 ("D-20 license chosen"), D-20 heading.
- **Binding:**
  - `documentation` = `https://github.com/AxiomDev135/hygrisk#readme`;
  - `issue_tracker` = `https://github.com/AxiomDev135/hygrisk/issues`;
  - License Apache-2.0 (decided). HA §7.22 → "Decision: Apache-2.0 (the owner, 2026-10-04)". The MIT alternative is deleted.
  - Gate 2 → "LICENSE (Apache-2.0) and NOTICE committed".
  - `codeowners` stays an owner-supplied value (O-18). The recommended value is the repository account handle, not a personal name.

#### C-32: strings.json source
- CLAUDE.md §2.11 says "There is no strings.json; translations/en.json is the single source". HA §7.3 / §7.17 makes `strings.json` the source, generates `translations/en.json`, and tests that they are equal.
- **Binding:** HA's scheme. CLAUDE.md §2.11 and §4 are changed.
- HA PLATFORM (hassfest behaviour on custom integrations) is O-36.

#### C-33: V19 vs the ≥ 48-hour calibration rule
- V19 (21 qualifying hours → f 0.705) is produced by `calibrated_f()`, which has no hour minimum.
- Surface §5.5.2 and the reference's `calibration_update()` require ≥ 48 hours. Under the canonical rule, V19's input returns None.
- **Binding:**
  - The reference keeps one calibration function (`calibration_update`, Part 2 §P).
  - V19 is regenerated with ≥ 48 qualifying hours on ≥ 7 UTC days, plus a "47 hours → None" row.
  - New expected values come only from re-running the reference (O-45).
  - S-4 and the Math V19 row are updated after regeneration.

#### C-34: when RIM_ESTIMATE is raised
- Surface §5.11 raises it for any "crawl without probe". VM-1 expects it only when crawl C is available.
- **Binding:** raised when a crawl has no fresh probe AND C (full or partial) is computed this hour. The flag describes an estimate in use. Surface §5.11 changes; VM-1 stands.

#### C-35: data_problem triggers
- HA §7.11.1 turns `data_problem` on for "out of range". Under CR-5, out-of-range hours are valid (kind I).
- **Binding:** `data_problem` is on when any configured input role is INPUT_STALE, INPUT_FROZEN or INPUT_INVALID, or a linked entity is missing (Repairs). It is never on for OUT_OF_RANGE or SENSOR_RANGE.
- Attributes: `inputs` (role keys) and `codes`.

#### C-36: D-04 rule 3 vs the verdict function (needs sign-off)
- Math V40 returns `low` + `bounded` when L = C = low. D-04 says only "that band".
- D-04's third bullet ("bands differ, band(C) low → low, bounded") can never be reached, as Test §T3.5 proved: C ≥ L in band terms whenever the bands differ with C low is impossible.
- **Binding:**
  - The verdict function is Math §M.10 with the dead `elif bC == "low" and not kind.attic` branch deleted.
  - D-04 rule 3 is reworded: "if band(L) = band(C), report that band, with qualifier `bounded` when that band is low; else if band(L) ≥ watch, report band(L) with `at_least`; else `uncertain`."
  - V-3 becomes "no third branch exists".
  - O-2(b) is answered: a probe-less crawl can show `low, bounded` only when C (with the CR-3 candidates) is itself low.
- → SO-4.

#### C-37: HISTORY_SHORT basis
- Test Q-6 says "first 30 days of valid history". Math §M.13 uses elapsed hours since `first_hour`.
- **Binding:** Part 2 §N (elapsed). Q-6 changes.

#### C-38: footer spelling
- D-15's footer text and CLAUDE.md §9 say "mould test". D-19 requires US spelling in en strings, and HA §7.17 uses "mold".
- **Binding:**
  - en footer: "This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. A professional inspection is the reliable check."
  - en-GB may say "mould".
  - The README (en) uses "mold".
  - D-15 is an editorial fix (SO-6 bundle).

#### C-39: Store layout split
- Math §M.13 says "one HA Store per space" and lacks input trackers, the flags bitmask, the approximate bit and the persisted calibration record.
- HA §7.15 uses one Store per site entry, with per-space sections.
- **Binding:** Part 2 §H (Store layout). One Store per site entry; the union of the fields. Math §M.13 is rewritten.

#### C-40: entity attributes out of step
- **Binding:**
  - `condensation` and `condensation_possible` carry `kind` ∈ {`dew`, `frost`}.
  - `outdoor_status` carries `source_kind` ∈ {`sensor`, `weather`}, `unit` and `last_report_seen` (a timestamp, not an age).
  - `result_limited` carries `flags` and `limiting_flags`.
  - `index_cautious` carries:
    - `cold_bound_source` ∈ {`outdoor`, `outdoor_inertia`, `ground_reference`, `joist_offset`, `room_above`, `room_air`};
    - `partial`;
    - `collapsed`.
    - HA's `rim_estimate` value is deleted; the crawl T_f term reports `outdoor` / `outdoor_inertia`.
  - `hours_by_method` keys are {measured, calibrated, design, room_air}. Warm-up hours are counted in a separate attribute, `approximate_hours`.
  - Surface §5.9 `at_cautious_bound` is deleted. Which Ts each surface entity uses is fixed by Part 2 §L.

#### C-41: weather-source sentence
- Surface §5.2 appends a sentence to the E/C reason text when outdoor data come from a weather entity. Static translations cannot append text.
- **Binding:** a new kind-I code, OUTDOOR_WEATHER_SERVICE (Part 2 §A) → SO-6.

#### C-42: doc paths
- CLAUDE.md names `docs/sources/`, `docs/EVIDENCE_LOG.md` and `SPEC_v0.1.md`. HA names `docs/sources.md`.
- **Binding:**
  - `docs/sources.md`: generated from `core/const.py`.
  - `docs/EVIDENCE_LOG.md`: the claim log, including the text-only ASH-E and TW08 source notes.
  - `docs/DECISION_RECORD.md`.
  - `docs/examples/`: the only place a real site may appear.
  - CLAUDE.md reads `SPEC_v0.2.md`.

#### C-43: H-22 "one location placeholder"
- This contradicts the no-placeholder rule.
- **Binding:** H-22 asserts that an `uncertain` verdict yields exactly one `measure_*` advice key that matches the space type (HA §7.17 priority 6).

#### C-44: P2 over-ice prefactor is NIR, and an NIR label fails the release
- CLAUDE.md §2.1 and G-6 make any NIR label in `core/const.py` fail the release. The P2 prefactor and over-ice range are NIR.
- **Binding:** O-30 is release-blocking. Phase 3 must verify P2 from WMO-No. 8 Annex 4.B, or the frost path ships with a non-NIR label only once it has been verified.
- The constants 22.46 / 272.62 stay PROVEN (secondary).

#### C-45: NIGHT_SKY raise condition
- Surface §5.11 says "Every attic". S-19 says "always on without a probe".
- **Binding:** attic without a fresh probe. The text says only a probe can show "low", and a probe measures the sheathing directly.

#### C-46: G-4 and season-word checks vs README content
- CLAUDE.md §2.11 extends the "hard-coded °C/°F numbers and season words" ban to the README, NOTICE and docs. The README must contain:
  - the 50 °C hold;
  - the salt values;
  - "15 °C / 60 °F";
  - D-21's "one summer (2003)".
- **Binding:** G-4 (units) and the season-word check scan `translations/` and `strings.json` only. The README, NOTICE and docs get G-5 claim words, with the allowlist (Part 2 §M). CLAUDE.md §2.11 changes.

---

## Part 2: CANONICAL DEFINITIONS (copy verbatim)

### §A Flag catalogue (normative; Surface §5.11 is replaced by this; HA §7.17 points here)

**Rules**
- Code = UPPER_SNAKE in `core/flags.py`. Key = lower_snake (translation key, and the value in the `flags`, `limiting_flags` and `reason_codes` attributes).
- Text: en, US spelling, ≤ 255 characters, no placeholders, no temperatures with units, no season words, no agencies or brands.
- Variable details go in the named attributes.
- Kind: D = data quality, M = model limit, I = information.
- Conf. = drops confidence under the literal D-12 rule (§C).
- RL = drives `result_limited` (§D, CR-2).

| Code / key | Kind | Conf. | RL | Raised when | Exact en text | Detail attributes | Basis |
|---|---|---|---|---|---|---|---|
| SURFACE_ESTIMATED / surface_estimated | M | no | no | E method is calibrated or design this hour | Surface temperature is estimated, not measured. A probe on the coldest spot would replace this estimate. Windows and window frames are not covered, so condensation on them is not counted. | `surface_method` | [R3-04, R3-05, R4b-37 to R4b-40] |
| AIR_ONLY / air_only | M | no | no | Room or bathroom with `exterior_surface` = no and no fresh probe (E = L) | Nothing in this room faces outdoors or an unheated space, so room air stands in for the surface. Corners and spots behind furniture can be colder and damper. Windows and window frames are not covered. | — | [R9a-27, R4b-37 to R4b-40] |
| OUTDOOR_NOT_COLDER / outdoor_not_colder | M | no | no | Exterior-surface room or bathroom without a fresh probe, hour with To ≥ Ti | It is not colder outdoors than in here right now, so the cold-wall estimate does not apply and room air is used. Surfaces cooled by air conditioning or by the ground are not covered; check them with a probe. | — | [R8a-15, R4b-23] |
| NO_OUTDOOR_SOURCE / no_outdoor_source | M | no | **yes** | The space needs outdoor T (exterior-surface room, below-grade T_f term, crawl, attic, garage) and none is configured or valid this hour | No working outdoor temperature. Surfaces that face outdoors cannot be estimated, so this space may show 'uncertain'. Add any outdoor temperature sensor or weather entity. | — | [R2a-45, R9a-06] |
| GROUND_COUPLED_NO_PROBE / ground_coupled_no_probe | M | no | no | Ground-coupled space (§B kind table) or garage without a fresh probe | Walls or floors here touch the ground and have no surface probe, so their temperature can only be bounded. In many climates the bound cannot rule out risk. A probe on the coldest ground-touching surface would settle it. | — | [R8a-16, R3-09, R4a-38, R3-33] |
| GROUND_REF_MISSING / ground_ref_missing | M | no | **yes** | Ground-coupled space and no T_g (not entered, not yet learned) | Ground temperature reference not set or not yet learned (needs a full year of outdoor data). This space cannot show 'low' until it is. You can enter your area's long-term annual average air temperature. | site `ground_reference` attrs | [R3-33] |
| NEAR_GRADE_COLDER / near_grade_colder | M | no | no | Ground-coupled space with T_g; trailing 30-day mean To < T_g on 3 consecutive UTC days (clears after 3 false days) | The last 30 days outdoors averaged colder than the ground reference. Walls and floors near ground level may be colder than the cautious estimate assumes, so it may understate risk there. | — | [R3-39] |
| HIDDEN_INTERFACE / hidden_interface | M | no | no | Below-grade type and below_grade / not_sure ground-contact rooms with `wall_covering` ≠ bare (not_sure = covered); sealed, hybrid and unknown crawls | Surfaces hidden behind insulation, plastic sheeting or wall finishes can be much wetter than the air here. These sensors cannot see them. | — | [R4a-21, R4a-41, R6b-20] |
| (variant) hidden_interface_cooled_wall | M | no | no | Exterior-surface room or bathroom, hour with To ≥ Ti | In cooled homes, moisture can collect behind vinyl wallcovering, foil or plastic sheeting on the inside of outside walls. These sensors cannot see it. | — | [R6b-19, R9a-03] |
| VENT_ADDING_MOISTURE / vent_adding_moisture | M | no | no | Vented, hybrid or unknown crawl with outdoor RH available; outdoor Td > crawl air T, or > C's T_cold this hour | Outdoor air is now more humid than surfaces here can take: its dew point is above the temperature here. Outside air coming in is adding moisture. | `outdoor_dew_point` on the `ventilation_adding_moisture` diagnostic (display unit) | [R4a-09, R4a-18] |
| NIGHT_SKY / night_sky | M | no | no | Attic without a fresh probe | On clear nights roof sheathing can cool below the outdoor air temperature. The cautious estimate uses outdoor air and may not be cold enough. Only a probe on the sheathing can show 'low'. | — | [R4b-30] |
| RIM_ESTIMATE / rim_estimate | M | no | no | Crawl without a fresh probe while C (full or partial) is computed this hour | Edge framing (rim and sill) and joist temperatures are rough estimates; no measured values exist to check them. Wood can differ from crawl air by several degrees. | — | [R3 not-found, R3-43] |
| EQUIPMENT_HEAT / equipment_heat | M | no (CR-1: yes) | **yes** when the linked equipment entity is running or unavailable; **no** for the checkbox alone | `near_equipment` checked, or `equipment_entity` running (HA §7.7 rules) | A sensor here is near equipment that gives off heat. It may read warmer and drier than the surfaces at risk, so room air is not a reliable floor. Move it away from the equipment if you can. | `equipment_source` ∈ {checkbox, entity} | [R7-17] |
| INPUT_STALE / input_stale | D | yes | **yes** | Any configured input with now − `last_report_seen` > its stale limit | A sensor for this space has stopped reporting, so it is ignored until it reports again. The Data problem sensor names it. If it reports only every few hours when steady, raise the stale limit in the options. | `data_problem.inputs` | D-10 [R7-07] |
| INPUT_FROZEN / input_frozen | D | yes | **yes** | Air pair: joint no-change > frozen limit. Probe: §F. Weather: temperature attribute unchanged > limit | A sensor for this space has not changed for a long time while conditions around it did, so it may be stuck. It is ignored until it changes. The Data problem sensor names it. | `data_problem.inputs` | D-10 |
| INPUT_INVALID / input_invalid | D | yes | **yes** | unknown, unavailable, non-numeric, NaN, ±inf, wrong or missing unit, RH outside 0–100, or a temperature outside its role's plausibility range (§E) | A sensor for this space is unavailable, not a number, implausible or in an unsupported unit, so it is ignored. The Data problem sensor names it. | `data_problem.inputs` | [R8a-05] |
| SENSOR_RANGE / sensor_range | D | yes | no | Air RH > 80 % (80.0 → off), or air T outside a user-entered rating | A reading here is outside the range where the sensor is most accurate (humidity above 80 %, or a temperature outside the rating you entered). It may drift. A salt check can show this, but field salt checks need careful equilibration. | `sensor_range_reason` ∈ {humidity_above_80, temperature_outside_rating} | [R7-04, R7-07, R7-08, R7-11, R7-12, R7-15] |
| HISTORY_SHORT / history_short | D | yes | no | §N | Less than 30 days of history. The index started from zero, which assumes surfaces were clean and dry at that time. | `history_start` (timestamp) on `mold_index` | [R2a-33] |
| DATA_GAPS / data_gaps | D | yes | **yes** | Coverage over the last 720 h < 90 % (exactly 90 % → off) | Less than 90 % of the last 30 days has usable data. Missing hours are paused, not counted as dry or damp. See the Data coverage sensor. | `data_coverage` entity | [R7-30] |
| HISTORY_BROKEN / history_broken | D | yes | **yes** | A gap > 72 h within the last 720 h (72 h → off); also set by Store restart (§H) | There was a gap of more than 72 hours in the data. The index was paused and does not know what happened then. | — | [R7-30] |
| BELOW_FREEZING / below_freezing | I | no | no | The Ts of E (or of L when E = L) ≤ 0 °C this hour | The surface is at or below freezing. The model assumes no mold growth below freezing. Frost can form when the surface is below the frost point. | — | [ASH-E-09, R2a-19, R3-30] |
| OUT_OF_RANGE (variant) out_of_range_air | I | no | no | Air T valid but outside the Magnus range [R3-30] this hour (e = None) | Air here is outside the range the humidity formulas cover, so humidity values are not shown this hour. It counts as a decline hour only if every surface considered is at or below freezing; otherwise it is held. | — | [R3-30] |
| OUT_OF_RANGE (variant) out_of_range_hot | I | no | no | A series' Ts (or every C candidate) > 50 °C this hour (held) | A surface here is above the temperature range where mold growth is modeled. That hour is held: no growth and no decline. | — | DP [R1-17, R2b-06]; [R2 not-found] |
| MATERIAL_ASSUMED / material_assumed | I | no | no | Always | The surface material class is a default (shown in the Mold index details). Real materials vary, and their class is hard to know without testing. | `material_class` on `mold_index` | [R5-27, R8b-27, ASH-E-13] |
| LIQUID_WATER / liquid_water | I | no | no | Bathroom and garage, always | Humidity sensors cannot see splashes, leaks or wet floors. Wet materials that are dried within 24 to 48 hours usually do not grow mold. | — | [R4b-09, R5-09] |
| NO_SPACE_DATA / no_space_data | I | no | no | Garage, always | No field measurements for this kind of space were found. Results here rest on general models only. | — | [R4 not-found] |
| PARAMS_CHANGED / params_changed | I | no | no | `param_hash` changed; cleared by recompute or reset | Settings changed. The index was kept, not recalculated. Use 'Recompute from history' to apply the new settings to stored data. | — | D-11 |
| NEAR_BOUNDARY / near_boundary | I | **never** | **never** | \|M − edge\| < 0.5 for an active-scheme edge (strict: M 1.5 off, 1.6 on) | The index is within half an index step of a band edge. The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown. The band could be one higher or lower. | — | [R2a-13] (SO-4) |
| HISTORY_APPROXIMATE / history_approximate (new) | I | no | no | The 720-h ring holds any long-term-statistics warm-up hour | Some hours in the last 30 days were filled in from hourly statistics at first setup. Averaging humidity that way adds an error of unknown size, so those hours are approximate. | `approximate_hours` on `mold_index` | D-11 (error size NIR) |
| WARMUP_SKIPPED / warmup_skipped (new) | I | no | no | Warm-up opted in but unusable for this space; cleared when HISTORY_SHORT clears | Long-term statistics could not be used for warm-up (none recorded, or in an unusable unit). The index starts from zero. | — | HA §7.15 |
| OUTDOOR_WEATHER_SERVICE / outdoor_weather_service (new) | I | no | no | Site outdoor source is a weather entity, and this hour's E (calibrated or design) or C uses outdoor T | Outdoor temperature comes from a weather service and may differ from your site. A shaded outdoor sensor on site is better if you have one. | `outdoor_status.source_kind` | Surface §5.2 (representativeness NIR) |
| MATERIAL_CLASS_SUBSTITUTED | — | — | — | **RESERVED, not shipped in v1** (D-02 closed by ASH-E-03 to ASH-E-11; OWNER_DECISIONS) | — | — | — |

**Notes**
- The 50 °C hold and the −45 / +60 °C Magnus limits appear in the README, not in translations.
- `mold_risk.reason_codes` = the keys of all active codes.

### §A2 Entity reasons and attributes that are not flags (exact en, under `state_attributes`)
- **`critical_surface_temperature.reason`:**
  - `no_growth_temperature`: "No surface above freezing can reach the growth threshold at the current moisture level. The air dew point has its own sensor."
  - `out_of_range`: "Air here is outside the range the humidity formulas cover, so this value cannot be calculated this hour."
  - `input_invalid`: "Air humidity is zero or not usable, so this value cannot be calculated."
- **`condensation.kind` / `condensation_possible.kind`:** `dew` (Ts > 0 °C, test Ts ≤ Td) or `frost` (Ts ≤ 0 °C, test Ts ≤ frost point, P2).
- **`mold_index.model_uncertainty`:** a single key, `authors_lab_estimate`. Text: "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown."

### §B Verdict glue contract, space kinds and the mold_index series rule (Math §M.7 / §M.10; HA §7.11.1)

**Inputs to `verdict()` each closed hour**
- **M_L:** L's M if air was valid this hour; else None → `unavailable`.
- **M_E:** E's M only if E had a valid method this hour (it stepped growth, decline or held under measured / calibrated / design / room_air). Otherwise **None**. A stored M from earlier hours is never passed.
- **probe_valid:** a fresh, unfrozen, plausible probe this hour.
- **M_C:** C's M only if C was computed this hour from a FULL cold bound and was not collapsed. Otherwise **None**. That covers unavailable, partial or `collapsed_to_L`, in every space kind.
- **e_method:** E's method this hour.

**Space kinds**

| D-14 type | Ground contact | path | attic | ground_coupled |
|---|---|---|---|---|
| room, bathroom | none | room | no | no |
| room, bathroom | below_grade, slab, **not_sure** | bracket | no | yes |
| below_grade | – | bracket | no | yes |
| crawl_space | – | bracket | no | yes |
| garage | – | bracket | no | yes |
| attic | – | bracket | yes | no |

**Verdict:** Math §M.10 code with the unreachable `elif bC == "low" and not kind.attic` branch removed (C-36). Rules 4 and 5 are unchanged.

**`mold_index` state**
- E's M when M_E is not None; attribute `series` = `estimate`.
- Otherwise L's M; attribute `series` = `room_air`.
- Unavailable when air is invalid.
- `index_room_air` = L.
- `index_cautious` = C (shown for full, partial and collapsed hours, with attributes `partial` and `collapsed`). It is unavailable in hours when C is paused.

**`band_source`:** `measured` / `calibrated` / `design` / `room_air` / `bracket`.

### §C Confidence (Surface §5.10 is the single definition)

**Step 1: method cap**

| Situation | Cap |
|---|---|
| Fresh probe | high |
| Calibrated f, or an interior room (E = L) | medium |
| Design preset; exterior-surface room in a To ≥ Ti hour; any bracket verdict | low |
| Garage without a probe | low (hard cap) |
| Air invalid | none |

**Step 2: history.** high also needs ≥ 720 h since `first_hour` and coverage ≥ 90 % over 720 h; otherwise the cap is medium. Held hours count as covered.

**Step 3: data quality (interim = literal D-12).**
- Drop one level, once, never below low, if any of these is active: **INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, SENSOR_RANGE, HISTORY_SHORT, DATA_GAPS, HISTORY_BROKEN**.
- Codes added in v0.2 are kind I and are not in this set.
- Stored as one DP tuple `CONFIDENCE_DROP_SET` in `core/const.py`.

**CR-1 alternative (only if SO-8 is approved):** drop for SENSOR_RANGE, HISTORY_BROKEN and EQUIPMENT_HEAT, and for INPUT_STALE / INPUT_FROZEN / INPUT_INVALID only when on the preferred surface input (probe or outdoor) and causing a fallback. Never drop for HISTORY_SHORT or DATA_GAPS.

**Confidence `none`:** only when the risk entities are unavailable.

### §D result_limited rule (CR-2; pending SO-1)
- `result_limited` is ON when any active code is in **RL = {NO_OUTDOOR_SOURCE, GROUND_REF_MISSING, EQUIPMENT_HEAT (entity-driven only), INPUT_STALE, INPUT_FROZEN, INPUT_INVALID, DATA_GAPS, HISTORY_BROKEN}**.
- Attributes:
  - `flags`: every active code;
  - `limiting_flags`: active RL codes.
- NEAR_BOUNDARY never counts.
- The entity is never unavailable.
- **If SO-1 is rejected:** the fallback is "ON when any active code except NEAR_BOUNDARY". That too needs a D-13 note.

### §E Range handling (CR-5; pending SO-2)

**Plausibility ranges (DPs; reject sensor faults only; outside → INPUT_INVALID, hour paused for the series that needs that input)**

| Role | Range |
|---|---|
| Air T | −90 to +90 °C |
| Outdoor T | −90 to +60 °C |
| Probe and duct probe | −90 to +100 °C |
| T_g entry | −90 to +60 °C (outdoor range) |
| `record_surface_reading` | probe range |
| Air sensor rating entries | air range |
| All RH | 0–100 % |

**Magnus range [R3-30], −45 to +60 °C:** applied only to values passed to e_w(). Those are air T when computing e, Ts when computing RHs, and Td / frost point for display. It is never applied to To or T_g.

| Case | Outcome |
|---|---|
| Ts ≤ 0 °C (any value, including < −45 °C) | Valid decline hour; no e_w or ln call; BELOW_FREEZING [ASH-E-09] |
| Ts > 50 °C (including > +60 °C) | Valid held hour (no growth, no decline, τ frozen, counted as covered); `out_of_range_hot` (DP) |
| Air T valid but outside the Magnus range | e = None. L: Ti ≤ 0 → decline; else held. E (probe in (0, 50]) and C: held, unless the whole C band is ≤ 0 → decline. Td, RHs and critical temperature: unavailable or unknown with reason `out_of_range`. Flag `out_of_range_air`. |
| To at any plausible value | Used as is (V25) |

- OUT_OF_RANGE is kind I and never sets `data_problem`.
- Vectors: V12, V25.

### §F Probe-frozen rule (Surface §5.6; logic in `core/freshness.py`)
- A probe (or duct probe) is FROZEN when **both** hold:
  1. its `last_value_change` is older than the frozen limit (default 24 h, DP);
  2. over that same window, (max − min of hourly mean space air T) > `probe_frozen_movement` **or** (max − min of hourly To) > `probe_frozen_movement` (default 1 K, DP, a temperature difference).
- If neither range is known, the probe is not frozen.
- The air T/RH pair keeps D-10's joint rule: both unchanged for longer than the limit.
- A weather source is frozen when its converted temperature attribute is unchanged for longer than the limit.
- A frozen probe falls back down the ladder with INPUT_FROZEN.
- Tests: V29, S-22, and the new HA steady-slab test.

### §G Thermal regime (site entity; display only; gates nothing)
- **T_ref(h):** median of the hourly mean Ti of the qualifying spaces with a valid air hour at h.
  - Qualifying = room or bathroom with ground contact = none.
  - If the site has no such space configured, all spaces qualify.
- **Tref_24:** mean of T_ref over the last 24 hours. It needs ≥ 18 hours with a value (reuses the To_24 DP), else None.
- **To_24:** as in Surface §5.1 (≥ 18 valid hours, else None).
- **d = To_24 − Tref_24:**
  - |d| < 2 K → `similar`;
  - d ≤ −2 K → `outdoor_colder`;
  - d ≥ +2 K → `outdoor_warmer`;
  - either one None → `unknown`.
- The 2 K is a DP stored in K and shown ×1.8 for °F.
- The engine gate stays per space and per hour (To < Ti).

### §H Persistence, backfill, Store, RestoreSensor

**Store**
- One HA Store per site entry: `Store(hass, 1, f"{DOMAIN}.{entry_id}", minor_version=1, atomic_writes=True)`, with per-space sections keyed by `subentry_id`.
- Written at every hour close and at unload or shutdown.
- **Per space:**
  - `schema_version`, `model_version`, `param_hash`, `first_hour`, `last_processed_hour`, `last_stop_ts`;
  - series L, E and C, each {m, tau, valid_hours, growth_hours, held_hours, paused_hours, hours_by_method (E only), approximate_hours};
  - the open-hour accumulator;
  - the 720-row ring: hour, ti, e, to, to24, ts_probe, ts_e, method_e, t_cold, t_cold_excl_tg, tg_used, c_fav, ts_c, valid_bits, flags_bitmask, approx_bit;
  - calibration_samples: (utc_day, ti, to, ts, sun_below_horizon), ≤ 2,000;
  - the persisted calibrated-f record {f, date, n_hours, route}, kept separately from the buffer;
  - spot_readings;
  - gap_log;
  - an input tracker per role {last_value, last_value_change, last_report_seen};
  - flag persistence state (NEAR_GRADE_COLDER day history, PARAMS_CHANGED).
- **Per site:**
  - daily_outdoor_means (≤ 405 rows);
  - outdoor_24h;
  - tg_learned, tg_days, valid_days_in_window;
  - the outdoor input tracker.

**No RestoreSensor**
- **Seeded from the Store at startup:** `mold_index`, `index_room_air`, `index_cautious`, `mold_risk`, `risk_elevated`, `risk_possible`, `confidence`, `hours_above_critical_*`, `data_coverage`, `calibrated_factor`, `ground_reference`. They are subject to the availability check at the first heartbeat.
- **Unavailable until the first valid hour closes after startup:** every instantaneous output (surface T and RH, dew point, margin, critical temperature, condensation, condensation possible, duct condensation, ventilation adding moisture, outdoor air drier, dew-point rise, wood EMC).

**Backfill (normative; replaces Math V43 hold)**
- **Sensors:** `state_changes_during_period`. Each row is a report at `last_reported_ts`, or `last_updated` when that column is NULL (NULL means equal [SRC-REC]). A value change is a change in the converted value.
- **Weather:** `get_significant_states(..., significant_changes_only=False)`. Each row is a report at `last_updated`. A value change happens only when the converted temperature attribute changes (identical to the live tracker).
- A recorded value is fresh until the earliest of:
  - the next row;
  - its report time + the stale limit;
  - the next HA stop.
- The last row before an HA stop whose `last_reported` is unknown (VERIFY-HA, O-32) gets no extension beyond its stale limit.
- **No backfill-only hold.** No approximate label for recorder backfill.
- Replay goes through the live accumulator and tracker code. Hours with no fresh data stay paused.
- **Long-term statistics warm-up** (opt-in, first setup only):
  - every warm-up hour sets `approx_bit` and counts in `approximate_hours`;
  - HISTORY_APPROXIMATE is raised while such hours are in the ring;
  - unusable statistics → WARMUP_SKIPPED.

**Unreadable or newer-version Store**
- Never overwrite the file.
- Risk and index entities are unavailable, and the series are paused (no stepping).
- Raise the fixable Repairs issue `store_unreadable_<entry_id>` (ERROR).
- **Fix "Start again from zero"** (exact en): "Saved mold index history could not be read. Start again from zero? Hours still in the recorder are replayed; earlier conditions are not counted."
  - On confirm: M = 0 and τ = 0 for all series, `first_hour` = now, backfill from recorder retention, HISTORY_SHORT and HISTORY_BROKEN set.
- For a newer schema, the fix text adds: "Saved history from a newer version will be discarded."

### §I Reset confirmation
- **Button `reset_index`** (EntityCategory.CONFIG, disabled by default):
  - Pressing it creates the fixable Repairs issue `confirm_reset_<subentry_id>` (WARNING). Pressing again does not duplicate it.
  - Its fix flow confirms "Reset the mold index for this space to zero? Accumulated risk is discarded."
  - On confirm, every series is reset (M = 0, τ = 0), `first_hour` = the current hour (so HISTORY_SHORT is set), PARAMS_CHANGED is cleared, and the logbook gets "Mold index reset by button". The issue is then deleted.
  - Cancelling or ignoring changes nothing.
- **Action `dlabs_hygrisk.reset_index`:**
  - fields `device_id` (required) and `confirm` (boolean; must be true, or it is a schema error);
  - no `series` field; it resets all series;
  - logbook "Mold index reset by action".
- **Fallback if RepairsFlow is unavailable to custom integrations (O-34):** the button is removed and the reset is action-only. That needs a D-13 note from the owner.

### §J Model-error wording, band_source, reason keys
- **NEAR_BOUNDARY text and `mold_index.model_uncertainty`:** see §A / §A2. The bare `model_error` attribute is deleted.
- **README item 3:** "The model's authors estimate about ±0.5 index in their lab comparisons [R2a-13]; field accuracy is unknown, and field studies show the index is sensitive to its inputs and parameters [R2a-31, R7-37]."
- **`mold_risk.reason` keys:**
  - `measured_surface` (rule 1);
  - `calibrated_estimate`, `design_estimate`, `interior_room_air`, `outdoor_not_colder_room_air` (rule 2);
  - `bracket_agree`, `bracket_bounded`, `bracket_at_least`, `bracket_uncertain` (rule 3);
  - `attic_needs_probe` (rule 4);
  - `ground_needs_probe` (rule 5);
  - `not_valid` (air invalid).
- **Attributes of `mold_risk`:** `qualifier` (`at_least` / `bounded` / none), `band_source`, `reason`, `reason_codes`.

### §K Module layout and where constants live
```
custom_components/dlabs_hygrisk/
  __init__.py manifest.json const.py (HA keys only; no numbers) coordinator.py config_flow.py
  entity.py sensor.py binary_sensor.py button.py repairs.py diagnostics.py services.yaml
  icons.json strings.json translations/en.json (generated) brand/icon.png
  core/ __init__.py const.py psychro.py vtt.py series.py aggregate.py freshness.py surface.py
        verdict.py (bands, verdict, confidence) flags.py (codes, kind, conf, RL; no text)
        advice.py solver.py diagnostics.py state.py
script/gen_translations.py (strings.json → en.json; injects DP `why`)  script/gen_sources.py (core/const.py → docs/sources.md)
tools/replay.py   scripts/check_guards.py
docs/ DECISION_RECORD.md EVIDENCE_LOG.md sources.md (generated) examples/ validation_template.md
```
- `core/const.py`: every number as a `Param` (value, unit, claims, source, edition, locator, label ∈ {PROVEN, INFERRED, UNMEASURED, NIR, DP}, why). DPs also carry an allowed range and a decision ID.
- Flow validators and help text read from it.
- **G-6:** no numeric literal anywhere under `custom_components/dlabs_hygrisk/` outside `core/const.py`, except 0, 1, 100 and indices.
- Any `NIR` label fails the release.
- Core imports only the standard library and never reads the clock.

### §L Which Ts the surface entities use; condensation availability (replaces HA §7.11.0)

| Situation this hour | Ts for `surface_temperature`, `surface_humidity`, `dew_point_margin` | `method` | `condensation` (primary) | `condensation_possible` |
|---|---|---|---|---|
| E available (probe; calibrated; design; room_air in an interior room or an exterior-surface room with To ≥ Ti) | E's Ts | measured / calibrated / design / room_air | On when Ts ≤ Td (Ts > 0 °C) or Ts ≤ frost point (Ts ≤ 0 °C); `kind` dew/frost | On C's T_cold where C is computed; otherwise unavailable |
| Probe-only space (ground-coupled, crawl, attic, garage) without a fresh probe, and C computed (full or partial) | C's T_cold | bounded; attribute `partial` | **Unavailable** (no best estimate exists) | On T_cold ≤ Td (or frost point); attribute `partial` |
| E and C both unavailable (exterior-surface room without valid outdoor; probe-only space with T_g missing, or attic without outdoor, and no probe) | none | — | Unavailable | Unavailable |

- `risk_possible`: on when band(M_C) ∈ {elevated, high} in any hour C is computed (full, partial or collapsed). Attribute `partial`. Unavailable when C is paused.
- The verdict ignores partial and collapsed C (§B).
- V24 is the partial (outdoor-missing) case.

### §M CI guard spec (single; Test T5; HA §7.20 points here)

| Guard | Scope | Rule | Runs |
|---|---|---|---|
| G-1 Site strings | Everything except `docs/examples/` | Secret `BANNED_STRINGS` (distinctive strings only); whole-token, case-sensitive; print the file and line only | Push to the default branch, `merge_group`, release tags |
| G-2 Entity IDs | `custom_components/`, `tests/`, `strings.json`, `translations/`, README | Regex `["'](sensor\|binary_sensor\|weather\|climate\|humidifier\|switch\|fan\|input_boolean\|input_number)\.[a-z0-9_]+["']`. Allowlist: the `mw_test_` prefix and the `dlabs_hygrisk.` service prefix | Every push and PR, forks included |
| G-3 Calendar | `.py` under `custom_components/` | `.month`, `tm_mon`, `isocalendar`, strftime/strptime with %m/%b/%B, full month names in string literals | Every push and PR |
| G-3b Season words | `strings.json`, `translations/` | summer, winter, spring, autumn (whole word) | Every push and PR |
| G-3c Climate zones | Code and `strings.json` / `translations/` | `\b[1-8][ABC]\b` within 20 characters of "zone" | Every push and PR |
| G-4 Units in text | `strings.json`, `translations/` | A digit followed by °C or °F. Allowlist keys: `selector.agency_reference.options.ashrae_pd` and the salt-check help key | Every push and PR |
| G-5 Claims | `strings.json`, `translations/`, README, NOTICE, `info.md`, `docs/` minus `docs/examples/` | safe, unsafe, healthy, toxic, detect(s), guarantee, compliant. Agency names outside the `agency_reference` keys in strings and translations. Health wording outside a marked verbatim WHO block [R1-42, R6a-14]. "mould" in `translations/en.json`. Reviewed exceptions go in `.ci/text_allowlist.txt` (file + line + reason) | Every push and PR |
| G-6 Numbers | `custom_components/dlabs_hygrisk/` (AST) | §K rule; each `Param` complete; NIR fails release | Every push and PR; release |
| G-7 Core purity | `core/` | No `homeassistant` import | Every push and PR |
| G-8 Manifest / HACS | Repository | HACS keys; `config_flow`, `iot_class`; version = tag; `hacs.json` name + homeassistant "2025.11.0"; `brand/icon.png`; README image | Every push and PR; release |

### §N HISTORY_SHORT
- On while (current hour index − `first_hour`) < 720.
- `first_hour` = the first processed hour, reset by reset or Store restart. After recompute it is the first replayed hour.
- It counts elapsed hours, not valid hours. DATA_GAPS covers validity.

### §O Validation per OWNER_DECISIONS (replaces Test T8 and edits T9)
- **Gate 1 (install on the owner's HA, only with the owner's OK):**
  - EG-1 to EG-3 pass;
  - CI green (core branch coverage ≥ 90 %, DP; `validate.yml` with no ignored checks);
  - repository description, topics and issues set;
  - `brand/icon.png` present;
  - VM-1 to VM-14 pass.
  - Stage A replay is optional (the owner's OK) and is not a gate.
- **Install smoke test (hours, not weeks):**
  - installs from the HACS custom repository;
  - the spaces the owner chooses are configured;
  - entities and names appear;
  - C8 display units;
  - C6 pulled or disabled sensor → unavailable, Data problem on, no 0;
  - C7: one restart;
  - C1 and C2 on live snapshots against the existing mold_indicator (cf_site recorded only in the validation report);
  - P1 holds over the window;
  - zero ERROR log lines from `dlabs_hygrisk`;
  - The owner reads every advice text.
- **Gate 2 (public pre-release):**
  - smoke test passed;
  - G-1 and G-5 pass;
  - README sources list and climate map present;
  - D-19 name checks done (O-15, O-16);
  - Apache-2.0 LICENSE and NOTICE committed;
  - Terms link live (O-17).
- **Removed:**
  - T8.5;
  - the 14-day minimum;
  - the 7-day re-run;
  - C3, C4, C9, C10 and C11 as gate items. They may be reported if the smoke window happens to exercise them.
- T10 is outside v1.

### §P Calibrated f (Surface §5.5.2; one function in the reference)
- **From a probe:**
  - qualifying hour: valid, Ti − To ≥ 10 K (DP), night only by default (sun below the horizon; all hours if no sun entity);
  - the new f = the median over the 30-day buffer once qualifying hours cover ≥ 7 distinct UTC days AND number ≥ 48 (DPs).
- **Spot readings:** ≥ 3 qualifying readings on different UTC days.
- **Plausibility:** 0 < f ≤ 1. cf ≥ 1 maps to f = 1/cf.
- The persisted f never expires with the buffer. It is replaced by a newer qualifying calibration, a user entry, or `clear_calibration`.

### §Q Open-items numbering
- The register uses O-01 onward (two digits), with a "Legacy" column (Surface O-2/O-3/O-6, CR-1 to CR-5, open_*.json entries).
- O-1, O-4 and O-5 are retired: never defined.
- Sign-off items are SO-1 to SO-8.
- Every section cites only these IDs.


---

## Part 3: Final amendments (main session, 2026-10-05, after cross-check round 4)

These close the remaining serious findings from round 4. They are binding. Where a section's text still differs, these amendments win, and Phase 3 applies them before coding.

- **C-47 (ratified):** Surface §5.11 is the canonical flag catalogue. Its five edited "Raised when" cells replace ledger §A: SURFACE_ESTIMATED, AIR_ONLY, OUTDOOR_NOT_COLDER, NO_OUTDOOR_SOURCE and hidden_interface_cooled_wall. They use the defined room terms (interior / exterior-surface / ground-coupled room).
- **C-48 (ratified):** Canonical §H backfill uses Math §M.13's three ambiguous-hour categories, replacing C-16's "only". Parity tests (H-15, VM-7, C10) assert parity on all other hours. The README states the residual limitation: a sensor silent longer than the stale limit that re-reports the same value looks fresh in backfill.
- **C-49 (ratified):** The PARAMS_CHANGED text is now: "Settings changed. The index was kept, not recalculated. 'Recompute from history' re-applies model settings to stored data; sensor, offset and freshness changes apply only to new hours." Applied in Surface §5.11. Math §M.13 members 5–7 are not re-applied to stored hours.
- **C-50 (placement rule):** `tests/core/vectors.json` is committed and holds generic vectors only. `vtt_reference.py` is not committed to the public repo until every first-site literal (e.g. the first site's example reading) is moved to `docs/examples/example_vectors.json`. Until then it lives in the DLabs project. Test T2 and CLAUDE §4 follow this rule.
- **C-51 (enum and binary states):**
  - `evidence_grade` is {field, lab, modeled, guidance, vendor}, US spelling. Footer rows carry no grade. HA §7.17 and Test H-22 use it.
  - Binaries that depend on an optional input are not created when that input is not configured.
  - When it is configured but missing or invalid this hour, or To is outside the Magnus range, they are `unknown` (available, state None), never `unavailable`.
  - This applies to `outdoor_air_drier` and the other optional-input binaries. Test oracles follow this rule.

