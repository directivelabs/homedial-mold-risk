# Sources

Generated from `custom_components/dlabs_hygrisk/core/const.py` by `script/gen_sources.py`.
Do not edit by hand.

- Every number the integration uses is listed here with its source, edition, locator,
  research claim IDs, label and the reason shown in "Why this default?".
- Claim IDs (for example `ASH-E-06` or `R2a-13`) resolve in [`EVIDENCE_LOG.md`](EVIDENCE_LOG.md).
  That file also holds the text-only source note for ANSI/ASHRAE Addendum e to Standard
  160-2009 (2016). The standard itself is not included in this repository.
- Labels: PROVEN (taken directly from the cited claim), INFERRED (reasoned from cited
  claims), UNMEASURED (not known), NIR (not in research; must be verified before release),
  DP (design parameter: an engineering choice, not evidence).

## Reference sources

The main sources behind the model and the reference text (README §7.19 item 7). Claim IDs
resolve in [`EVIDENCE_LOG.md`](EVIDENCE_LOG.md).

| Source | Edition | Used for | Claims |
|---|---|---|---|
| ANSI/ASHRAE Addendum e to Standard 160-2009 | 2016 | The mold index equations (text-only source note; the standard is not included) | ASH-E-01 to ASH-E-13 |
| ANSI/ASHRAE Standard 160 | 2021 (current edition; checked 2026-10-04) | Edition status only; no claim of conformance | R2a-25 |
| Ojanen et al., Buildings XI | 2010 | Sensitivity classes and decline coefficients | see constants below |
| Viitanen et al., Energy Procedia 78 | 2015 | Traffic-light bands of the index | R2a-42 |
| WMO-No. 8, Vol. I, Annex 4.B | 2023 | Magnus vapor-pressure formulas (water and ice) and their ranges | R7-18, WMO8-01, WMO8-02 |
| Greenspan, J. Res. NBS 81A(1) | 1977 | Saturated-salt humidity reference points | R7-21, R7-22 |
| Demanega et al., Building and Environment 187 (chamber test) | 2021 | Consumer sensor tolerances (default tolerance) | R8b-10 |
| ASHRAE 62.2-2022, Addendum e | 2023 | Bathroom exhaust rates; US code context only | R4b-01, R4b-02 |
| US EPA, A Brief Guide to Mold, Moisture and Your Home; NIOSH | 2012-2026 | 24-48 h drying of wet materials | R4b-09, R1-44, R6a-42 |

**Air-RH references.** Each applies in its own jurisdiction. They concern air RH, not surface
RH. Equivalents in other countries were not researched.

| Reference | Jurisdiction | Claims |
|---|---|---|
| US EPA, A Brief Guide to Mold, Moisture and Your Home | United States (federal guidance) | R6a-01 |
| US CDC, About Mold | United States (federal guidance) | R6a-03 |
| NYC Dept. of Health and Mental Hygiene, Guidelines on Assessment and Remediation of Fungi in Indoor Environments | New York City | R6a-05 |
| ASHRAE Position Document, Limiting Indoor Mold and Dampness in Buildings (air dew point, unoccupied hours) | ASHRAE (US-based professional body) | R6a-06, R9b-08 |

## Summary

| Label | Count |
|---|---|
| PROVEN | 91 |
| INFERRED | 6 |
| UNMEASURED | 0 |
| NIR | 0 |
| DP | 49 |

## Constants by source

### ANSI/ASHRAE Addendum e to ANSI/ASHRAE Standard 160-2009 (2009 (criterion struck by Addendum e, 2016))

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `MEAN_RHS_APPLIES_MAX_C` | 40.0 | °C | PROVEN | R2a-16 | §6.1 former criterion (a) | The superseded 30-day mean surface RH criterion applied only up to 40 °C mean surface temperature. |
| `MEAN_RHS_APPLIES_MIN_C` | 5.0 | °C | PROVEN | R2a-16 | §6.1 former criterion (a) | The superseded 30-day mean surface RH criterion applied only from 5 °C mean surface temperature. |

### ANSI/ASHRAE Addendum e to ANSI/ASHRAE Standard 160-2009 (2016)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `BAND_EDGE_ELEVATED_HIGH` | 3.0 | index | INFERRED | R2a-02, ASH-E-02 | §6.1, p. 1 (M ≤ 3.00 design reference); Ojanen 2010 Table 1 (index 3 = visual findings) | Red is split at 3: index 3 means visual findings and M ≤ 3 is the design reference (never compliance). |
| `DECLINE_RATE_0_6H` | -0.00133 | index/h | PROVEN | ASH-E-09 | Eq. 6-7, p. 2 | Decline rate, times k3, for the first 6 unfavorable hours. |
| `DECLINE_RATE_6_24H` | 0.0 | index/h | PROVEN | ASH-E-09 | Eq. 6-7, p. 2 | No decline after 6 and up to 24 unfavorable hours. |
| `DECLINE_RATE_AFTER_24H` | -0.000667 | index/h | PROVEN | ASH-E-09 | Eq. 6-7, p. 2 | Decline rate, times k3, after 24 unfavorable hours. |
| `DECLINE_T1_H` | 6 | h | PROVEN | ASH-E-09 | Eq. 6-7, p. 2 | End of the first decline window (t_decl ≤ 6 h). |
| `DECLINE_T2_H` | 24 | h | PROVEN | ASH-E-09 | Eq. 6-7, p. 2 | End of the zero-decline window (6 h < t_decl ≤ 24 h). |
| `GROWTH_MIN_TS_C` | 0.0 | °C | PROVEN | ASH-E-03, ASH-E-09 | Eq. 6-2a (RHcrit only for Ts > 0 °C) and Eq. 6-7, pp. 1-2 | No growth at or below 0 °C surface temperature; those hours decline. |
| `K1_SWITCH_M` | 1.0 | index | PROVEN | ASH-E-06, ASH-E-11 | Eq. 6-4a definitions and Table 6.1.2, pp. 2-3 | k1 takes its 'M < 1' value below this index and its 'M ≥ 1' value from it. |
| `K3_DEFAULT` | 0.1 | 1 | PROVEN | ASH-E-10, R2a-23, R2a-12 | §6.1 under Eq. 6-7, p. 2 | ASHRAE's decline coefficient when no material test data exist ('almost no decline'). |
| `MMAX_C_SIGN` | -1.0 | 1 | PROVEN | ASH-E-08 | Eq. 6-6, p. 2 | The C term of Mmax = A + B·x - C·x² is subtracted (sign confirmed). |
| `MR_A` | 0.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Medium resistant: A in Mmax. |
| `MR_B` | 5.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Medium resistant: B in Mmax. |
| `MR_C` | 1.5 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Medium resistant: C in Mmax. |
| `MR_K1_M_GE_1` | 0.097 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Medium resistant: k1 once M ≥ 1. |
| `MR_K1_M_LT_1` | 0.072 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Medium resistant: k1 while M < 1. |
| `MR_W` | 1 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Medium resistant: W term of the growth exponent. |
| `M_INITIAL` | 0.0 | index | PROVEN | ASH-E-01 | §6.1, Eq. 6-1, p. 1 | Every series starts at M = 0; treating that as a building's real start is an assumption. |
| `M_MIN` | 0.0 | index | PROVEN | ASH-E-01 | §6.1, Eq. 6-1, p. 1 | The index has a minimum of 0; a negative result is set to 0. |
| `RHCRIT_C0` | 100.0 | % | PROVEN | ASH-E-03, ASH-E-05 | Eq. 6-2a and Eq. 6-3a, p. 1 | Constant term of the critical surface humidity curve. |
| `RHCRIT_C1` | -3.13 | %/°C | PROVEN | ASH-E-03, ASH-E-05 | Eq. 6-2a and Eq. 6-3a, p. 1 | Linear coefficient of the critical surface humidity curve (sign confirmed). |
| `RHCRIT_C2` | 0.16 | %/°C² | PROVEN | ASH-E-03, ASH-E-05 | Eq. 6-2a and Eq. 6-3a, p. 1 | Quadratic coefficient of the critical surface humidity curve (sign confirmed). |
| `RHCRIT_C3` | -0.00267 | %/°C³ | PROVEN | ASH-E-03, ASH-E-05 | Eq. 6-2a and Eq. 6-3a, p. 1 | Cubic coefficient of the critical surface humidity curve (sign confirmed). |
| `RHCRIT_PLATEAU_MR_R_PCT` | 85.0 | % | PROVEN | ASH-E-05 | Eq. 6-3a, p. 1 | Critical surface humidity above 7 °C for the medium resistant and resistant classes. |
| `RHCRIT_PLATEAU_VS_S_PCT` | 80.0 | % | PROVEN | ASH-E-03 | Eq. 6-2a, p. 1 | Critical surface humidity above 20 °C for the very sensitive and sensitive classes. |
| `RHCRIT_POLY_MAX_MR_R_C` | 7.0 | °C | PROVEN | ASH-E-05 | Eq. 6-3a, p. 1 | The cubic applies up to 7 °C for the medium resistant and resistant classes. |
| `RHCRIT_POLY_MAX_VS_S_C` | 20.0 | °C | PROVEN | ASH-E-03 | Eq. 6-2a, p. 1 | The cubic applies up to 20 °C for the very sensitive and sensitive classes. |
| `R_A` | 0.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Resistant: A in Mmax. |
| `R_B` | 3.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Resistant: B in Mmax. |
| `R_C` | 1.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Resistant: C in Mmax. |
| `R_K1_M_GE_1` | 0.014 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Resistant: k1 once M ≥ 1. |
| `R_K1_M_LT_1` | 0.033 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Resistant: k1 while M < 1. |
| `R_W` | 1 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Resistant: W term of the growth exponent. |
| `S_A` | 0.3 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Sensitive: A in Mmax. |
| `S_B` | 6.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Sensitive: B in Mmax. |
| `S_C` | 1.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Sensitive: C in Mmax. |
| `S_K1_M_GE_1` | 0.386 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Sensitive: k1 once M ≥ 1. |
| `S_K1_M_LT_1` | 0.578 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Sensitive: k1 while M < 1. |
| `S_W` | 1 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Sensitive: W term of the growth exponent. |
| `VS_A` | 1.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Very sensitive: A in Mmax. |
| `VS_B` | 7.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Very sensitive: B in Mmax. |
| `VS_C` | 2.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Very sensitive: C in Mmax. |
| `VS_K1_M_GE_1` | 2.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Very sensitive: k1 once M ≥ 1. |
| `VS_K1_M_LT_1` | 1.0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Very sensitive: k1 while M < 1. |
| `VS_W` | 0 | 1 | PROVEN | ASH-E-11 | Table 6.1.2, p. 3 | Very sensitive: W term of the growth exponent. |
| `VTT_B0_H` | 168.0 | h | PROVEN | ASH-E-06, R2a-06 | Eq. 6-4a, p. 2 | Prefactor of the growth-time denominator, in hours. |
| `VTT_B1` | -0.68 | 1 | PROVEN | ASH-E-06, R2a-06 | Eq. 6-4a, p. 2 | Growth exponent on ln Ts (Ts in °C). |
| `VTT_B2` | -13.9 | 1 | PROVEN | ASH-E-06, R2a-06 | Eq. 6-4a, p. 2 | Growth exponent on ln RHs (RHs in %). |
| `VTT_B3` | 66.02 | 1 | PROVEN | ASH-E-06, R2a-06 | Eq. 6-4a, p. 2 | Constant in the growth exponent; only ever used inside the log form. |
| `VTT_K2_COEFF` | 2.3 | 1 | PROVEN | ASH-E-07, R2a-07 | Eq. 6-5, p. 2 | Slope of the attenuation factor k2 = max(1 - exp(2.3 (M - Mmax)), 0). |
| `VTT_W_COEFF` | 0.14 | 1 | PROVEN | ASH-E-06 | Eq. 6-4a, p. 2 (+0.14·W inside the exponent) | Weight of the class W term inside the growth exponent. |

### Boroń and Marszałek, temperature factor f_Rsi definition (see R3-04)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `F_RANGE` | (0.0, 1.0) | 1 | INFERRED | R3-04 | f_Rsi = (θsi − θe)/(θi − θe) | A temperature factor lies between outdoor (0) and indoor (1) air, so a user or calibrated f needs 0 < f ≤ 1. |

### Carvill, Little, Lundberg (TU Dublin), AIVC paper (year not shown in document)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `DESIGN_PRESET_HIDDEN_SPOT_F` | 0.5 | 1 | PROVEN | R3-16, R3-17 | Table 1 (Rsi 1.0 m²K/W); results near Table 1 | Lowest wall factor found in the research, from one building with built-in furniture; low confidence. |

### Directive Labs Hygrisk design spec v0.2 (2026)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `HOUR_S` | 3600 | s | INFERRED | ASH-E-01, R7-31 | Math §M.2 (hour index = floor(t / 3600)); §M.8 | The model steps once per UTC clock hour; the index accumulates hourly and a 1-hour step correlated best. |

### Glass and Zelinka, Wood Handbook Chapter 4 (FPL-GTR-282) (2021)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `EMC_K0` | 0.805 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K constant term. |
| `EMC_K10` | 6.27 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K1 constant term. |
| `EMC_K11` | -0.00938 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K1 linear temperature term. |
| `EMC_K12` | -0.000303 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K1 quadratic temperature term. |
| `EMC_K1T` | 0.000736 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K linear temperature term. |
| `EMC_K20` | 1.91 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K2 constant term. |
| `EMC_K21` | 0.0407 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K2 linear temperature term. |
| `EMC_K22` | -0.000293 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K2 quadratic temperature term. |
| `EMC_K2T` | -2.73e-06 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: K quadratic temperature term. |
| `EMC_MAX_RH_PCT` | 95.0 | % | PROVEN | R5-03 | Table 4-2, p. 4-4 | Table 4-2 stops at 95 % RH; above it the wood EMC estimate is not shown. |
| `EMC_SCALE` | 1800.0 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: the 1800 / W scale factor. |
| `EMC_TERM2_FACTOR` | 2.0 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: the factor 2 in the 2·K1·K2·K²h² numerator term. |
| `EMC_W0` | 349.0 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: W constant term. |
| `EMC_W1` | 1.29 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: W linear temperature term. |
| `EMC_W2` | 0.0135 | 1 | PROVEN | R5-02 | Eq. 4-5 | Wood EMC: W quadratic temperature term. |

### Glass et al., ASTM STP1599 (2017)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `K3_SPRUCE` | 0.3 | 1 | PROVEN | R2a-33 | p. 9 | Selectable decline coefficient: the value Glass et al. took for OSB from spruce. |

### Greenspan, 'Humidity Fixed Points of Binary Saturated Aqueous Solutions', J. Res. NBS 81A(1) (1977)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `SALT_KCL_20C_PCT` | 85.11 | % | PROVEN | R7-23 | Table 2 | Potassium chloride salt-check reference at 20 °C (the 25 °C value is unconfirmed). |
| `SALT_MGCL2_20C_PCT` | 33.07 | % | PROVEN | R7-21 | Table 2 | Magnesium chloride salt-check reference at 20 °C. |
| `SALT_MGCL2_25C_PCT` | 32.78 | % | PROVEN | R7-21 | Table 2 | Magnesium chloride salt-check reference at 25 °C. |
| `SALT_NACL_20C_PCT` | 75.47 | % | PROVEN | R7-22 | Table 2 | Sodium chloride salt-check reference at 20 °C. |
| `SALT_NACL_25C_PCT` | 75.29 | % | PROVEN | R7-22 | Table 2 | Sodium chloride salt-check reference at 25 °C. |

### Home Assistant core, homeassistant/components/mold_indicator/sensor.py (dev branch, fetched 2026)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `RH_PLAUSIBLE_PCT` | (0.0, 100.0) | % | INFERRED | R8a-05 | _get_humidity_from_state() / validate_humidity | Relative humidity outside 0-100 % is not a reading; such input is invalid (canonical §E). |

### IEA EBC Annex 14 'Condensation and Energy', Vol. 2 Guidelines & Practice (1990)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `DESIGN_PRESET_OPEN_WALL_F` | 0.7 | 1 | PROVEN | R3-11, R2b-33 | p. 22 | A design minimum temperature factor, not a typical wall value; well-insulated walls are warmer. |

### Kusuda and Achenbach, earth temperature model (1965)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `YEAR_DAYS` | 365.25 | d | INFERRED | R3-33 | annual period T = 8766 h (R3-33) | Period of the one-harmonic annual fit used to learn the ground reference; no calendar dates are used. |

### Ojanen et al., 'Mold growth modeling of building structures using sensitivity classes of materials', Buildings XI (2010)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `K3_PINE_ORIGINAL` | 1.0 | 1 | PROVEN | R2a-12 | Eq. 10 and Table 6, p. 8 | Selectable decline coefficient: pine in the original model, short periods. |
| `K3_RELATIVELY_LOW` | 0.25 | 1 | PROVEN | R2a-12 | Eq. 10 and Table 6, p. 8 | Selectable decline coefficient: Ojanen's 'relatively low decline'. |
| `K3_SIGNIFICANT` | 0.5 | 1 | PROVEN | R2a-12 | Eq. 10 and Table 6, p. 8 | Selectable decline coefficient: Ojanen's 'significant decline'. |
| `M_SCALE_MAX` | 6.0 | index | INFERRED | R2a-02 | Table 1, p. 4 | The index scale ends at 6, so M is capped there (inferred from the scale). |

### Sensirion AG, SHT4x Datasheet (2020)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `SENSOR_RANGE_RH_PCT` | 80.0 | % | PROVEN | R7-04, R7-08 | Section 2.3; Section 4.8 | Above 80 % RH many sensors are outside their recommended range and can creep upward (flag only). |

### Viitanen et al., Energy Procedia 78 (2015)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `BAND_EDGE_LOW_WATCH` | 1.0 | index | PROVEN | R2a-42, R2b-17 | Section 4 (interior traffic light) | Interior surfaces: up to index 1 is the green band (low); index exactly 1 is low by convention. |
| `BAND_EDGE_WATCH_ELEVATED` | 2.0 | index | PROVEN | R2a-42, R2b-17 | Section 4 (interior traffic light) | Interior surfaces: above index 2 growth approaches visible (red). |
| `BAND_SHIFT_NON_INTERIOR` | 1.0 | index | PROVEN | R2a-42 | Section 4 (non-interior surfaces: each limit shifted up by one index) | Optional shifted band scheme (off by default); the shifted high edge at 4 is an inferred extension. |

### WMO-No. 8, Vol. I, Annex 4.B, as reproduced in the WMO ETRP training unit 'Humidity Part 1 Introduction' (2023)

| Name | Value | Unit | Label | Claims | Locator | Why |
|---|---|---|---|---|---|---|
| `MAGNUS_A_ICE` | 22.46 | 1 | PROVEN | R3-30, WMO8-01 | Annex 4.B (ETRP 'Humidity Part 1 Introduction', PDF p. 13), over ice | Magnus coefficient over ice, used only for the frost point (P2). |
| `MAGNUS_A_WATER` | 17.62 | 1 | PROVEN | R3-30, R7-18, R8a-01 | Annex 4.B (ETRP slide 14 / section 1.2), over water | Magnus coefficient over liquid water; the same value Home Assistant core uses (P1). |
| `MAGNUS_B_ICE` | 272.62 | °C | PROVEN | R3-30, WMO8-01 | Annex 4.B (ETRP 'Humidity Part 1 Introduction', PDF p. 13), over ice | Magnus coefficient over ice, used only for the frost point (P2). |
| `MAGNUS_B_WATER` | 243.12 | °C | PROVEN | R3-30, R7-18, R8a-01 | Annex 4.B (ETRP slide 14 / section 1.2), over water | Magnus coefficient over liquid water; the same value Home Assistant core uses (P1). |
| `MAGNUS_E0_HPA` | 6.112 | hPa | PROVEN | R3-30, R7-18, R8a-01 | Annex 4.B (ETRP slide 14 / section 1.2), over water | Magnus prefactor for saturation vapor pressure over liquid water (P1). |
| `MAGNUS_E0_ICE_HPA` | 6.112 | hPa | PROVEN | WMO8-01 | Annex 4.B (ETRP 'Humidity Part 1 Introduction', PDF p. 13), over ice | Magnus prefactor over ice for the frost point (P2); the same value as over water. |
| `MAGNUS_ICE_T_MAX_C` | 0.0 | °C | PROVEN | WMO8-02 | Annex 4.B (ETRP 'Humidity Part 1 Introduction', PDF p. 13), over ice, validity range | Upper end of the over-ice Magnus validity range; applied only to the displayed frost point. |
| `MAGNUS_ICE_T_MIN_C` | -65.0 | °C | PROVEN | WMO8-02 | Annex 4.B (ETRP 'Humidity Part 1 Introduction', PDF p. 13), over ice, validity range | Lower end of the over-ice Magnus validity range; applied only to the displayed frost point. |
| `MAGNUS_T_MAX_C` | 60.0 | °C | PROVEN | R3-30, R7-18 | Annex 4.B (ETRP slide 14 / section 1.2), validity range over water | Upper end of the Magnus validity range; applied only to values passed to e_w(). |
| `MAGNUS_T_MIN_C` | -45.0 | °C | PROVEN | R3-30, R7-18 | Annex 4.B (ETRP slide 14 / section 1.2), validity range over water | Lower end of the Magnus validity range; applied only to values passed to e_w(). |

## Design parameters

Design parameters are engineering choices, not evidence. "Fixed" means the value is not user-settable.

| Name | Value | Unit | Allowed range | Decision | Claims | Why |
|---|---|---|---|---|---|---|
| `ADVICE_MAX_KEYS` | 3 | keys | fixed | D-15 (HA §7.17) | none | At most three advice keys per space, in priority order, plus the footer. |
| `AIR_PLAUSIBLE_C` | (-90.0, 90.0) | °C | fixed | D-10 (canonical §E; SO-2) | none | Rejects air sensor faults only; hot attics can exceed +60 °C. |
| `CALIB_BUFFER_DAYS` | 30 | d | fixed | D-05 (canonical §P) | none | Window of the calibration median; the accepted factor persists beyond it. |
| `CALIB_MIN_DAYS` | 7 | d | fixed | D-05 (canonical §P) | none | Qualifying hours must fall on at least 7 distinct UTC days. |
| `CALIB_MIN_DT_K` | 10.0 | K | fixed | D-05 (canonical §P) | none | A 1 K reading error moves the factor by 0.10 at a 10 K indoor-outdoor difference. |
| `CALIB_MIN_HOURS` | 48 | h | fixed | D-05 (canonical §P; ledger C-27, C-33) | none | Enough qualifying hours for a stable median. |
| `CALIB_MIN_SPOT_READINGS` | 3 | 1 | fixed | D-05 (canonical §P) | none | At least 3 qualifying readings on different UTC days; one reading is a spot check only. |
| `CALIB_SAMPLES_MAX` | 2000 | rows | fixed | D-05 | none | Bounds the stored size of the calibration samples. |
| `CONFIDENCE_DROP_SET` | (SENSOR_RANGE, HISTORY_BROKEN, EQUIPMENT_HEAT, INPUT_STALE, INPUT_FROZEN, INPUT_INVALID) | codes | fixed | D-12 (SO-8 approved: CR-1 set) | none | Data-quality codes that drop confidence one level, counted once. |
| `COVERAGE_MIN_PCT` | 90 | % | fixed | D-11, D-12 | none | Data coverage below this raises DATA_GAPS (exactly 90 is off); also the confidence history rule. |
| `C_GRID_POINTS` | 201 | 1 | fixed | D-03 | none | Uniform candidates for the cautious envelope, plus the dew point clipped into the band. |
| `DIAG_MAX_LIST_LEN` | 31 | values | fixed | D-21 (HA §7.18) | none | A daily 30-day summary fits; an hourly series, which could locate a site, does not. |
| `DISPLAY_PRECISION_INDEX` | 2 | decimals | fixed | D-13 (HA §7.11.1; Part G #14) | none | The mold index and the calibrated factor are shown with 2 decimals. |
| `FROZEN_LIMIT_S` | 86400 | s | 3600 to 604800 | D-10 | none | Joint no-change test; long enough to avoid false alarms in stable spaces. |
| `F_C` | 0.5 | 1 | fixed | D-05 | R3-16 | Lowest steady-state dwelling wall factor in the research; not shown to be a lower limit. |
| `HEARTBEAT_S` | 60 | s | fixed | D-09 | none | Closes hours even when sensors are quiet. |
| `HIGH_CONF_MIN_H` | 720 | h | fixed | D-12 | R2b-27, R2b-32 | High confidence needs at least 30 days since the first processed hour (monthly basis). |
| `HISTORY_BROKEN_GAP_H` | 72 | h | fixed | D-11 | none | A longer gap means the index does not know what happened (exactly 72 hours is off). |
| `HISTORY_SHORT_H` | 720 | h | fixed | D-11 (canonical §N) | R2a-33 | Starting from M = 0 is an assumption for the first 30 days. |
| `HOLD_ABOVE_TS_C` | 50.0 | °C | fixed | D-08 | R1-17, R2b-06 | Fungi grow at 0-50 °C and no upper limit for the model was found, so hotter hours are held. |
| `HOURS_PER_DAY` | 24 | h | fixed | D-06 (UTC day index; canonical §P, Surface §5.4) | none | A UTC day index is the hour index divided by 24 clock hours; no calendar or time zone is used. |
| `HOUR_MIN_COVERAGE_S` | 1800 | s | fixed | D-09 | none | A required input needs at least 30 minutes of fresh value for the hour to be valid. |
| `JOIST_OFFSET_K` | 5.0 | K | 0.0 to 10.0 | D-05 (SO-3, legacy CR-3; O-57 approved by the owner 2026-10-05) | R3-43 | Joists were about 5 °C cooler than crawl air in one vented crawl space study. |
| `NAME_LENGTH` | (1, 50) | characters | 1 to 50 | D-14 | none | Space names fit the Home Assistant device-name display. |
| `NEAR_BOUNDARY_BAND` | 0.5 | index | fixed | D-04 (SO-4) | R2a-13 | The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown. |
| `NEAR_GRADE_PERSIST_DAYS` | 3 | d | fixed | D-06 | none | Raise after 3 true UTC days; clear after 3 false days. |
| `NEAR_GRADE_WINDOW_D` | 30 | d | fixed | D-06 | R3-39 | Trailing outdoor mean compared with the ground reference; shallow soil follows the air with lag. |
| `OUTDOOR_PLAUSIBLE_C` | (-90.0, 60.0) | °C | fixed | D-10 (canonical §E; SO-2) | none | Rejects outdoor sensor faults only; also bounds the ground reference entry. |
| `PARAM_HASH_HEX_LEN` | 16 | characters | fixed | D-11 (Math §M.13; Part G #14) | none | Length of the stored parameter hash; enough to tell when a setting has changed. |
| `PROBE_FROZEN_MOVEMENT_K` | 1.0 | K | 0.5 to 5.0 | D-10 (ledger C-10, canonical §F; O-57 approved by the owner 2026-10-05) | R3-43, R8b-10 | The surroundings must have moved by more than this for a non-changing probe to count as frozen. |
| `PROBE_PLAUSIBLE_C` | (-90.0, 100.0) | °C | fixed | D-10 (canonical §E; SO-2) | none | Rejects probe faults only (sheathing peaks are not in research); also bounds manual surface readings. |
| `REGIME_SIMILAR_K` | 2.0 | K | fixed | D-05 (canonical §G) | none | Display-only thermal-regime band; gates nothing. |
| `RHCRIT_DIV_GUARD` | 1e-12 | %RH | fixed | D-01 | none | Division guard in Mmax when RHcrit is within this of 100 % (only for Ts below about 3e-13 °C). |
| `RH_OFFSET_PCT` | 0.0 | %RH | -20.0 to 20.0 | D-12 (O-29) | none | Per-sensor correction after a salt check; applied before vapor pressure, result clamped 0-100. |
| `RING_DECIMALS` | 4 | 1 | fixed | D-11 | none | History values are rounded for storage size; recompute is approximate at about 1e-4. |
| `RING_HOURS` | 720 | h | fixed | D-11 | none | 30-day hourly history; also the window of the 30-day diagnostics. |
| `SOLVER_MAX_ITER` | 200 | 1 | fixed | D-13 | none | Bisection iteration cap for the critical-temperature solver. |
| `SOLVER_TOL_K` | 1e-10 | K | fixed | D-13 | none | Bisection stop for the critical-temperature solver. |
| `SOLVER_TS_FLOOR_C` | 1e-09 | °C | fixed | D-13 | none | Lower bracket of the critical-temperature solver, just above 0 °C. |
| `STALE_OUTDOOR_S` | 10800 | s | 900 to 86400 | D-10 | none | Weather sources often refresh hourly or more slowly. |
| `STALE_SENSOR_S` | 7200 | s | 900 to 86400 | D-10 | R7-07 | Some sensors report only about once an hour when steady; 2 hours allows one missed report. |
| `TG_DAY_MIN_VALID_H` | 22 | h | fixed | D-06 | none | A day counts as valid with at least 22 of 24 valid hourly outdoor values (at least 90 %). |
| `TG_ENTRY_STEP` | 0.1 | K | fixed | D-06 (HA §7.6; Part G #14) | none | Step of the ground reference entry field. |
| `TG_MIN_VALID_DAYS` | 365 | d | fixed | D-06 | none | A full year of valid daily outdoor means before a ground reference is learned. |
| `TG_WINDOW_DAYS` | 405 | d | fixed | D-06 (O-49) | none | The valid days must fall within at most this many elapsed days (at least 90 % valid). |
| `TO24_MIN_VALID_H` | 18 | h | fixed | D-05 | none | The 24-hour outdoor means need at least 18 valid hours, else they are unavailable. |
| `TO24_WINDOW_H` | 24 | h | fixed | D-05 | R8a-17 | Thermal-inertia cold side; field factors swing under transients. |
| `TOLERANCE_RH_PCT` | 5.0 | %RH | 0.0 to 20.0 | D-12 | R8b-10 | Default sensor humidity tolerance from one chamber test; feeds only the tolerance attributes. |
| `TOLERANCE_T_K` | 0.6 | K | 0.0 to 5.0 | D-12 | R8b-10 | Default sensor temperature tolerance from one chamber test; also the default probe tolerance. |
