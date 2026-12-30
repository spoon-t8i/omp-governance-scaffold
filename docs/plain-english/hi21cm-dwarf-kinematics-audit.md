# 21-cm HI kinematics and the BTFR, in plain english

No object in either catalog is reported as a confirmed dark galaxy or a confirmed dark-matter-free object, and no resolved rotation curve is claimed where the receipts record none.

## What was audited

Two blind HI surveys were re-examined from their public catalogs: ALFALFA a100
code.12 (ALFALFA alpha.100 code12 table2 (Haynes et al. 2018, ApJ 861, 49)) and WALLABY DR2,
cross-matched against AllWISE W1 photometry for the baryonic Tully-Fisher
relation (BTFR). The audit runs as four modules, HI1 -> HI2 -> HI3 -> HI3.2,
each ending in a machine-readable receipt graded by its own gate; nothing on
this page was typed in by hand.

## The headline funnel

| catalog / sample | entries | kinematically resolved |
|---|---|---|
| ALFALFA a100 code.12 | 31502 | 0 |
| WALLABY DR2 source catalogue | 3454 | 179 |
| HI3.2 BTFR-matched sample | 179 | 80 |

ALFALFA is an integrated-flux catalog: its receipt records zero resolved
rotation curves because the catalog supplies no usable inclination or size
information (CATALOG_LACKS_INCLINATION_AND_SIZE). The M-HI self-check nevertheless
re-derived flux for 501 sources and stayed
within 5.35e-03 dex, so the photometric bookkeeping
is sound - it is the kinematics that are absent, not the fluxes.

## WALLABY's kinematic bookkeeping

WALLABY DR2 lists 3454 sources; 179 carry a resolved
rotation curve in the receipt's accounting. The kinematic join matched
303 rotation-curve rows onto 329
source rows, but 67 source names collide inside the
catalog and only 9 trusted rotation-curve models
survive name disambiguation. A cross-audit against ALFALFA matched
216 sources and flagged 1 flux-deficit
case; identity failures: 0.

## The BTFR result: a null, not a discovery

The matched HI3.2 sample of 80 galaxies yields a York fit of slope
0.16 +/- 0.374 - statistically flat - against the
canonical BTFR slope 3.85 and intercept 1.99.
Reduced chi-square of 19.8 and 44 of
80 galaxies outside the canonical band mean the data do not constrain
the slope; claiming conformality or a discrepancy would both overreach.

## Where the old outliers went

| bucket | galaxies |
|---|---|
| still outliers | 33 |
| new vs HI3.1 photometry | 6 |
| dropped from matched sample (photometry) | 5 |
| resolved by photometry | 0 |
| resolved by scatter inclusion | 0 |

Nothing was silently reclassified as physics.

## Error budgets and one honest caveat

Median relative HI-mass errors are 0.146 (HI3) and
0.146 (HI3.2), far below the sanity limit
1. The fix commit subject claims a
4738x pre-fix overstatement of HI-mass errors; the pre-fix numbers
were never pinned as a receipt, so that factor is a git-blob claim, not a
receipt fact.

![Kinematic-resolution funnel](../assets/hi21cm/hi_kinematics_hygiene_funnel.png)

![BTFR plane for the matched sample](../assets/hi21cm/hi_btfr_plane_matched_80.png)

![Error budget, attribution, scorecard](../assets/hi21cm/hi_error_budget_attribution_scorecard.png)

## Verify it yourself

Every number here comes from the vendored receipts
(`hi1g_verdict.json`, `hi2g_verdict.json`, `hi3g_verdict.json`,
`hi32g_verdict.json`, `hip_fig_manifest.json`) graded with
17 + 9 +
12 + 19
gate checks (all PASS). Reproduce with `python3 src/hip_figures.py --write` and
`python3 src/gates_hip.py --json-out run/receipts/hipg_verdict.json` in the
audit repo, or run the scaffold `docs_gate.sh`.

Engineering detail: [engineering report](../engineering/hi21cm-dwarf-kinematics-audit.html) - or the
[audit index](../index.html). Source receipts pinned at git commit `7cb8efe`.
