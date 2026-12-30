# HI kinematics and BTFR audit - engineering report

No object in either catalog is reported as a confirmed dark galaxy or a confirmed dark-matter-free object, and no resolved rotation curve is claimed where the receipts record none.

Modules HI1 -> HI2 -> HI3 -> HI3.2; receipt schema `hi32-extended-btfr-1.0`; source
pinned at `7cb8efe`. All numerals below are rendered programmatically from the
vendored receipts.

## Gate scorecard

| gate | checks run | mutants caught |
|---|---|---|
| HI1G | 17 | 5/5 |
| HI2G | 9 | 3/3 |
| HI3G | 12 | 4/4 |
| HI32G | 19 | 5/5 |

Mutant gates: HIPG enrolls two page-level mutants (`HIPG-NUMERAL-DRIFT`,
`HIPG-DECISION-FLIP`) with paired control arms; receipts for each run are kept
under `run/mutants/`.

## Headline funnel (verbatim contract)

| catalog / sample | entries | kinematically resolved |
|---|---|---|
| ALFALFA a100 code.12 | 31502 | 0 |
| WALLABY DR2 source catalogue | 3454 | 179 |
| HI3.2 BTFR-matched sample | 179 | 80 |

## HI1 - ALFALFA a100 code.12

`hi1-kinematics-1.0`; rows 31502, resolved rotation curves 0;
kinematics reason: CATALOG_LACKS_INCLINATION_AND_SIZE.
M-HI audit: 501 re-derived, median |dex|
2.26e-03, max 5.35e-03.
Physics: beam 198 arcsec, i_min 30 deg,
n_beam_resolved 3, M_HI const 2.36e+05,
notch 1400.1-1401.1 MHz.

| state | sources |
|---|---|
| DISTANCE_UNCERTAIN | 1305 |
| FACE_ON_UNCONSTRAINED | 0 |
| GALACTIC_HI_MASK | 25 |
| KINEMATIC_OUTLIER_LEAD | 0 |
| OPTICALLY_FAINT_HI_CANDIDATE | 0 |
| RESOLVED_ROTATION_CURVE | 0 |
| RFI_NOTCH_MASK | 437 |
| UNRESOLVED_INTEGRATED_ONLY | 29735 |

## HI2 - WALLABY DR2

`hi2-wallaby-kinematics-1.0`; total 3454, resolved 179. Join: kin rows
303, duplicate names 67, matched source
rows 329, trusted models 9.
Cross-audit vs ALFALFA (31502 rows): matched 216,
flux deficits 1. Citations: Murugeshan+2024 PASA 41 e088; Westmeier+2022 PASA 39 e124; Kamphuis+2022 PASA 39 e124; Haynes+2018 ApJ 861 49.

| state | sources |
|---|---|
| DISTANCE_UNCERTAIN | 144 |
| FACE_ON_UNCONSTRAINED | 330 |
| GALACTIC_HI_MASK | 0 |
| KINEMATIC_OUTLIER_LEAD | 0 |
| RESOLVED_ROTATION_CURVE | 179 |
| RFI_NOTCH_MASK | 40 |
| SHORT_SPACINGS_FLUX_DEFICIT | 1 |
| UNCONSTRAINED_CANDIDATE | 0 |
| UNRESOLVED_INTEGRATED_ONLY | 2760 |

## HI3 - BTFR v1

`hi3-btfr-audit-1.1`; York fit n 91, slope 0.761 +/-
0.439, intercept 8.15, scatter 0.332,
chi2_red 21.6. Benchmark band slope 3.85,
intercept 1.99, median |delta|
0.706, residual rms
0.938 dex.

| state | sources |
|---|---|
| BTFR_CONFORMANT | 50 |
| BTFR_OUTLIER_CANDIDATE_HIGH_DM | 33 |
| BTFR_OUTLIER_CANDIDATE_LOW_DM | 8 |
| PHOTOMETRY_CONTAMINATED | 2 |
| PHOTOMETRY_UNMATCHED | 86 |

## HI3.2 - photometry and scatter revision

Primary fit n 80, slope 0.16 +/- 0.374,
intercept 9.5, scatter 0.298, chi2_red
19.8, intrinsic scatter 0.25 dex.
Errors-only control (HI3.1 photometry): slope -0.341 +/-
0.554 (n 67). Scatter-inflated control: slope
0.0904 +/- 0.197, chi2_red 1.32.
The slope is indistinguishable from flat in every arm; the receipts do not
constrain the BTFR slope in either direction.

Benchmark: band exceeded 44/80, median |delta|
0.808, max 2.08, rms
0.95, band scatter 0.25 dex.
Crossmatch vs HI3 fetch: agreement 1, same source
93, only-in-HI3.2 fetch 17.
Matched-sample provenance: V_W50 75,
V_MODEL 5; magnitude arms G
67, PRO 13.

| state | sources |
|---|---|
| BTFR_CONFORMANT | 38 |
| BTFR_OUTLIER_CANDIDATE_HIGH_DM | 34 |
| BTFR_OUTLIER_CANDIDATE_LOW_DM | 8 |
| PHOTOMETRY_APERTURE_MISSING | 28 |
| PHOTOMETRY_CONTAMINATED | 2 |
| PHOTOMETRY_UNMATCHED | 69 |

## Outlier attribution HI3 -> HI3.2

| bucket | galaxies |
|---|---|
| still outliers | 33 |
| new vs HI3.1 photometry | 6 |
| dropped from matched sample | 5 |
| resolved by photometry | 0 |
| resolved by scatter inclusion | 0 |

Attribution note: photometry no longer matched/usable; NOT credited to physics.

## Error budget

| quantity | HI3 | HI3.2 |
|---|---|---|
| median rel sigma M_HI | 0.146 | 0.146 |
| median sigma log M_bar | 0.0634 | 0.0635 |
| median sigma log V | 0.0185 | 0.0177 |

Sanity limit 1; passed
true. Max |z| in the canonical BTFR frame is
9.4 (HI3); the largest benchmark-frame |z| in HI3.2 is
8.31. The fix commit subject claims a
4738x pre-fix overstatement of M-HI errors; the pre-fix sigma budget
was never pinned as a receipt, so that factor is a git-blob claim, not a receipt
fact, and no pre/post comparison is reported.

Pinned constants (HI3.2): `bench_intercept` 1.99; `bench_slope` 3.85; `crossmatch_agreement_min` 0.95; `dist_rel_sigma` 0.05; `flux_cal_floor` 0.1; `helium_factor` 1.33; `m_sun_w1` 3.24; `max_g_minus_pro_offset_dex` 0.75; `max_median_rel_sigma_mhi` 1; `max_rel_sigma_mhi` 5; `search_arcsec` 10; `sigma_int_dex` 0.25; `sigma_upsilon` 0.15; `upsilon_w1` 0.5; `v_floor_kms` 6; `v_prov_rel` 0.4; `w1_sigmag_floor` 0.02; `w1_snr_min` 10; `z_threshold` 3.

## Decision honesty

Forbidden decision states `CONFIRMED_DARK_GALAXY` and
`CONFIRMED_DARK_MATTER_FREE` appear in no receipt as emitted
(emit counts False, 0,
0). No page text asserts either claim; the HIPG
decision-flip mutant proves the page-level gate catches it.

## Figures

![Kinematic-resolution funnel](../assets/hi21cm/hi_kinematics_hygiene_funnel.png)

![BTFR plane, matched sample](../assets/hi21cm/hi_btfr_plane_matched_80.png)

![Error budget, attribution, scorecard](../assets/hi21cm/hi_error_budget_attribution_scorecard.png)

Figure bytes are pinned in `hip_fig_manifest.json`; this page links the same
PNG bytes the audit repo renders (no re-render at publish time).

## Reproduce

```
python3 src/hip_figures.py --write
python3 src/hip_publish.py --write
python3 src/gates_hip.py --json-out run/receipts/hipg_verdict.json
bash harness/docs_gate.sh
```

Vendored receipts: `harness/vendor/hi21cm-dwarf-kinematics-audit/` (SHA256SUMS beside them; verdict
files are deliberately NOT vendored). Plain-english companion:
[plain page](../plain-english/hi21cm-dwarf-kinematics-audit.html); [index](../index.html).
