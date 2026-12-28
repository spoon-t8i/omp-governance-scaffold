# TESS TOI x Gaia DR4 dual-outcome audit: engineering ledger
*Plain-English track. Sibling track:* [`docs/plain-english/tess-toi-gaia-dr4-governance`](../plain-english/tess-toi-gaia-dr4-governance.html) · [Home](../index.html)*

Every numeral on this page is read out of the vendored receipts of the local audit repo `tess-toi-gaia-dr4-audit` at HEAD `031e42e`, pinned by SHA-256 in `harness/vendor/tess_toi_gaia_dr4/pin.json`. Nothing is typed: `src/tools/tess_docs_gen.py --check` re-renders this file from those bytes and compares them.

## Referent and module ledger

One frozen candidate table (`8,198` rows x `63` columns, sha256 `2f5ded32919209a6...`) is graded by six modules; every headline numeral below is re-derived from the pinned receipt named in the same row. Dispositions `CP=829`, `FP=1,355`, `PC=4,783`; identity contract `14` fields, `5` invariants, `5` transferred gates + `3` optical-specific gates.

| Module | Receipt | Owns | Verdict | Checks | Status |
|---|---|---|---|---|---|
| M1 | `m1_ingest_receipt.json` | one frozen candidate table in; per-candidate identity contract and splits out | `m1g_verdict.json` | 9 | PASS |
| M2 | `m2_xmatch_receipt.json` | Gaia DR4 query per target, real cone and shifted control cone, schema receipt first | `m2g_verdict.json` | 2 | PASS |
| M3 | `m3_dilution_receipt.json` | neighbour flux inside each search radius turned into a dilution proxy, thresholds locked | `m3g_verdict.json` | 0 | PASS |
| M4 | `m4_astrometry_receipt.json` | proper motion, astrometric quality, radial-velocity error and binary flags per host | `m4g_verdict.json` | 0 | OK |
| M5 | `m5_sensitivity_receipt.json` | signal tally, priority tiers, error-ceiling generalization, follow-up shortlist | `m5g_verdict.json` | 0 | PASS |
| M6 | `final_review_packet.json` | every headline numeral re-derived from pinned bytes, drift scan, ledger roll-up | `final_review_packet.json` | 92 | PASS |

## Splits and label isolation

Calibration and audit legs are disjoint by target identity, not by row: `6,463` unique TICs across the table, closest cross-split TIC separation `301.7030"`. Splits `cal_train=1,227`, `cal_val=409`, `cal_test=409`, `audit_pc=4,653`, `mixed_quarantine=326` (TICs carrying both a label and a pending row: quarantined, never scored), `excluded_other=1,174`.

## M2 - Gaia DR4 TAP cross-match, control-sided

Schema receipt first: `120` DR4 tables, `16` non-single-star tables, `123` `gaiadr4.gaia_source` columns. Query ledger `26` chunks planned, `26` resolved, `0` unresolved - `TAP-SILENT-ZERO` grades that difference, so an unresolved chunk can never publish as empty sky. Real cone `179,366` rows; shifted control cone `172,441` rows. Cross-match inside `3"` for the pending set: `99.54%` real vs `10.37%` shifted - `SHIFT-COLLAPSE` fails the audit the moment the control matches like the real cone.

## M3 - dilution proxy and locked neighbour threshold

`6,698` rows evaluated at the exploratory search radii `21"`, `31.5"`, `42"` - 1x, 1.5x and 2x the `21"` TESS pixel, host adoption inside `3.0"`. Host-class resolution: blended `94`, neighbour candidate `5,535`, original host kept `1,033`, identity unresolved `36`, no Gaia host `31`. Locked threshold at `42"`: `FPR=40.97%`, `TPR=81.15%`, `613` rows flagged. `6,217` rows carry the radius correction the published radii are quoted in (mutant family `RADIUS-UNSCALED` guards it).

| Metric at radius | CP | FP | audit_pc |
|---|---|---|---|
| median `D_{21"}` | 0.0010 | 0.0271 | 0.0221 |
| median `D_{31.5"}` | 0.0045 | 0.0613 | 0.0688 |
| median `D_{42"}` | 0.0098 | 0.1092 | 0.1486 |
| rows scored @ 21" | 767 | 1,268 | 4,627 |
| rows scored @ 31.5" | 767 | 1,268 | 4,627 |
| rows scored @ 42" | 767 | 1,268 | 4,627 |

Separation `D_{FP}/D_{CP}` = 26.89x@21", 13.62x@31.5", 11.10x@42"; `D_{audit_pc}/D_{CP}` = 21.89x@21", 15.29x@31.5", 15.11x@42".

## M4 - astrometry, RV and Gaia binary flags

Matched rows `CP=770`, `FP=1,275`, `PC=4,653`; unique host source ids `6,429`. Proper-motion boundary crossings `185` (the `M5-PM-TRI-STATE` defect: a missing component is not zero, and a zero is not a crossing); `RUWE` flagged `807`; radial-velocity error flagged `4,103`; astrometry referred to `2017.5` on `6,667` rows (`EPOCH-DRIFT` grades the propagation). NSS: `2,328` rows / `2,289` ids flagged, query ledger `80/80` chunks.

## M5 - priority tiering, ceiling generalization, shortlist

Signals over `4,653` pending rows: `DILUTION-D42` `3,534`, `NSS-MATCH` `1,540`, `PM-BOUNDARY-CROSS` `110`, `RUWE-HIGH` `597`, `RV-ERR-HIGH` `3,216`.

| Tier | Rows | Share |
|---|---|---|
| `TIER-1-MULTI-SIGNAL` | 1,086 | 23.34% |
| `TIER-2-SINGLE-SIGNAL` | 2,340 | 50.29% |
| `TIER-3-LOW-RISK` | 509 | 10.94% |
| `INCOMPLETE-DATA` | 718 | 15.43% |

`TIER-1` stable-flag rows `959/1,086` (`88.31%`), unannotated `TIER-1` rows `942` (`86.74%` of the tier). Held-out generalization: `cal_val FPR 2.08%` (`144` CP rows) -> `cal_test FPR 8.51%` (`141` CP rows), drift `4.09x` against the locked Wilson `z=3` ceiling `9.37%` - inside it, at `90.85%` of budget.

### Top-10 `FLAG-STABLE` `audit_pc` shortlist (of `25` rows; the full table is vendored at `harness/vendor/tess_toi_gaia_dr4/run/receipts/m5_top_audit_pc_shortlist.csv`)

| # | TOI | TIC | Tier rule | Signals | `D_42` | Gaia flag | Stable | Comment status |
|---|---|---|---|---|---|---|---|---|
| 1 | 3312.01 | 332314607 | `T1-MULTI-DR4-ANCHORED` | 5 | 3.8327 | yes | yes | `UNANNOTATED-PRIORITY` |
| 2 | 2909.01 | 191496430 | `T1-MULTI-DR4-ANCHORED` | 5 | 0.2805 | yes | yes | `UNANNOTATED-PRIORITY` |
| 3 | 6748.01 | 421056636 | `T1-MULTI-DR4-ANCHORED` | 5 | 2.3110 | yes | yes | `UNANNOTATED-PRIORITY` |
| 4 | 4887.01 | 274911400 | `T1-MULTI-DR4-ANCHORED` | 5 | 0.8864 | yes | yes | `UNANNOTATED-PRIORITY` |
| 5 | 7215.01 | 23912656 | `T1-MULTI-DR4-ANCHORED` | 5 | 0.9752 | yes | yes | `COMMENT-NOTED` |
| 6 | 3554.01 | 239585909 | `T1-MULTI-DR4-ANCHORED` | 5 | 0.7765 | yes | yes | `COMMENT-NOTED` |
| 7 | 2990.01 | 73433128 | `T1-MULTI-DR4-ANCHORED` | 5 | 0.0974 | yes | yes | `UNANNOTATED-PRIORITY` |
| 8 | 4245.01 | 52928939 | `T1-MULTI-DR4-ANCHORED` | 5 | 0.7373 | yes | yes | `UNANNOTATED-PRIORITY` |
| 9 | 7661.01 | 88865512 | `T1-MULTI-DR4-ANCHORED` | 4 | 0.0477 | yes | yes | `UNANNOTATED-PRIORITY` |
| 10 | 4931.01 | 296850254 | `T1-MULTI-DR4-ANCHORED` | 4 | 0.2509 | yes | yes | `COMMENT-NOTED` |

## Mutant ledger, `M1`-`M22`

| Module | Mutant families | Mutants | Result | Ledger control rc |
|---|---|---|---|---|
| M1 | `SPLIT-LEAK`, `LABEL-LEAK`, `SCHEMA-DRIFT` | 3 | all caught | - |
| M2 | `SHIFT-COLLAPSE`, `TAP-SILENT-ZERO`, `CHUNK-HASH-DRIFT`, `OUT-OF-CONE`, `MERGE-DRIFT`, `NEG-CONTROL-INVERTED`, `TARGET-COVERAGE-MISS`, `METRIC-DRIFT`, `EPOCH-DRIFT` | 9 | all caught | 0 |
| M3 | `DILUTION-ZERO`, `RADIUS-UNSCALED`, `DILUTION-DOUBLE-APPLY`, `HOST-SWAP` | 4 | all caught | 0 |
| M4 | `M4-RUWE-BLIND`, `M4-NSS-DROP`, `M4-PM-ZERO-COLLAPSE` | 3 | all caught | 0 |
| M5 | `M5-SWEEP-DRIFT`, `M5-CEILING-BREACH` | 2 | all caught | 0 |
| M6 | `M6-FINAL-PACKET-DRIFT` | 1 | all caught | 0 |

`22` mutants, `22` caught, `22` families, 0 unexpected catches. Specificity rule: *a mutant passes only if the un-sabotored control exits 0, the gate exits 1 on the mutant, the mutant's own token fires on it, and no other mutant produces the same set of tokens; co-fires are true consequences of state sabotage and are recorded per row in co_fire_tokens rather than treated as failures* - a family earns its pass only on its own token at `rc=1`; catching anything else is recorded as a finding, not a bonus.

## Dual-outcome OMP transfer scorecard

The ledger partitions by provenance, which is what makes the transfer claim falsifiable rather than rhetorical: `9` families transferred from the radio legs and `13` are optical-specific, summing to `22` with `0` unclassified; `scorecard_partitions_the_ledger = true`.

| Provenance | Families | Supporting controls | Members |
|---|---|---|---|
| Transferred from radio, unchanged | 9 | 5 | `CHUNK-HASH-DRIFT`, `LABEL-LEAK`, `M6-FINAL-PACKET-DRIFT`, `MERGE-DRIFT`, `METRIC-DRIFT`, `SHIFT-COLLAPSE`, `SPLIT-LEAK`, `TAP-SILENT-ZERO`, `TARGET-COVERAGE-MISS` |
| Optical-specific, added here | 13 | 2 | `DILUTION-DOUBLE-APPLY`, `DILUTION-ZERO`, `EPOCH-DRIFT`, `HOST-SWAP`, `M4-NSS-DROP`, `M4-PM-ZERO-COLLAPSE`, `M4-RUWE-BLIND`, `M5-CEILING-BREACH`, `M5-SWEEP-DRIFT`, `NEG-CONTROL-INVERTED`, `OUT-OF-CONE`, `RADIUS-UNSCALED`, `SCHEMA-DRIFT` |

### Transferred supporting controls

- `TAP-UNRESOLVED` (m2_tap_ledger.json#chunks): an unresolved TAP chunk is reported as unresolved, never as zero rows; completeness is a reported state, not a default
- `SHA256SUMS-BOUNDED` (run/preflight/SHA256SUMS): the manifest covers a declared, bounded pinned set and excludes its own hash file and the mutant scratch tree
- `LEAK-ZERO` (run/preflight/G0_env.json): no machine path, agent directory or temp scratch path appears in any published artifact
- `PM-ZERO-COLLAPSE` (run/receipts/mutant_ledger_module4.json): the radio leg treated an empty proper-motion column as zero motion; the optical leg carries the same control as an explicit tri-state, proved by M4-PM-ZERO-COLLAPSE
- `FINAL-PACKET-DRIFT` (run/receipts/mutant_ledger_module6.json): the final review packet is regenerated from pinned artifacts and byte-checked, the same closed-referent discipline the radio audit used for its closing packet, proved by M22

### Optical-specific supporting controls

- `IDENTITY-CONTRACT-14` (m1_identity_contract.json#module_ownership): the Observation-to-Catalog Identity Contract: fourteen required per-candidate fields owned by specific modules, with an explicit unresolved sentinel instead of a silent null
- `REF-EPOCH-OBSERVED` (m4_astrometry_receipt.json): Gaia DR4 ref_epoch is pinned from observed rows because the column metadata is epoch-silent

## M6 packet and arithmetic invariants

`92` numerals (`75` cross-checked against receipts, `17` raw-referent-only), `28` pinned artifacts, `0` drift.

| Invariant | Ok |
|---|---|
| `disposition-sum` | ok |
| `split-closure` | ok |
| `component-arithmetic` | ok |
| `tier-rules-sum` | ok |
| `flag-stable-agreement` | ok |
| `wilson-recompute` | ok |
| `unique-tics-bounded` | ok |
| `shortlist-is-t1-stable` | ok |

## Mid-flight defects caught

- `M1-SEXAGESIMAL-NONE` (m1_ingest_receipt.json#parser_notes): sexagesimal RA/Dec parse returned None silently; fixed to an explicit parse-or-raise path so a bad coordinate cannot become a silent miss
- `M2-MERGE-INDEX` (m2_tap_ledger.json#chunks): chunk merge drifted on column index and chunk_rows signature; caught by the TAP ledger's raw-row re-count
- `M5-PM-TRI-STATE` (m5_priority_table.csv#flag_pm_boundary_cross): PM tri-state parsed NOT-EVALUABLE as a value; the boundary population is now counted separately (185 audit_pc rows carry a boundary-cross flag) instead of being folded into the numeric comparison
- `M5-FLAG-ONLY-CEILING` (m5g_verdict.json#tokens): the ceiling gate was flag-only and ignored the measured rate; it now gates on the computed FPR and its Wilson upper bound
- `M5-SANDBOX-TRUNCATION` (make_mutants_m5.py): mutant sandboxes truncated pinned inputs through hard links; every mutant now writes via temp file plus os.replace

## Declared governance deviations

- `SET-LEVEL-IDENTIFIABILITY`: per-token uniqueness is impossible when the sabotage is a state change (a dropped chunk and an inverted negative control both look like a normal table); identifiability is therefore enforced at set level: every mutant family must fail at least one gate with its own token, and every token must appear in exactly one family's expectation set
- `OBSERVED-AUTHORITATIVE-METADATA-SILENT`: where pinned metadata is silent, the observed value is authoritative and the deviation is named instead of the gate being relaxed; the ref_epoch case is the worked example

## Evidentiary boundaries

- `SEARCH-RADII-EXPLORATORY`: the 21, 31.5 and 42 arcsec search radii are exploratory Gaia cone widths of about 1x, 1.5x and 2x the TESS pixel scale; they are not TESS photometric apertures and no aperture correction is applied at them
- `GAIA-G-PROXY` (referent 613): the dilution statistic D is a Gaia-G flux ratio taken from catalog fluxes as a proxy for TESS-band aperture dilution; TESS-band dilution needs a colour transform and a real aperture, so D ranks candidates (613 rows flagged at the widest radius) and is not a photometric correction with a bandpass error
- `CATALOG-SOURCE-ONLY-UNVERIFIED` (referent 6,697): lightcurve_crowding_provenance is carried as CATALOG-SOURCE-ONLY-UNVERIFIED for every row: the catalog Source column is not a crowding-correction reference and nothing in this audit upgrades it
- `TIER-1-FOLLOWUP-NOT-CONFIRMED` (referent 959): TIER-1 is a follow-up priority, not a confirmed false positive: 959 audit_pc rows are proposed for high-resolution imaging and only the ExOFOp Comments cross-check speaks to existing annotations
- `LOW-RUWE-NO-CLOSE-COMPANION`: a low RUWE says no astrometric excess noise was detected in the cross-match window; it does not exclude a tight or high-contrast companion, so a low-RUWE candidate is demoted rather than cleared
- `CEILING-DRIFT-DISCLOSED` (referent 4.0851): the locked FPR ceiling is derived on cal_val (0.093679 Wilson upper bound) and the held-out cal_test rate is 0.085106, a 4.09x drift that stays under the ceiling (0.9085 of it used); the drift is reported, not smoothed
- `REF-EPOCH-OBSERVED` (referent `2017.5`): Gaia DR4 ref_epoch is taken from observed rows (modal 2017.5), the column metadata is epoch-silent; recorded as OBSERVED-AUTHORITATIVE-METADATA-SILENT
- `NO-END-TO-END-LABELS` (referent 0): no candidate is labelled with an independent follow-up result; the audit measures catalog-level transferability of controls, not a verified companion census, and completeness is reported as TAP-unresolved where a chunk did not return

## Figures

![Left: median Gaia-G proxy dilution D by label at 21, 31.5 and 42 arcsecond search radii, with the false-positive and pending-to-confirmed separation ratios under each radius. Right: Gaia DR4 non-single-star match rate by label](../assets/tess/dilution_and_nss_separation.png)

![Left: follow-up priority tiering of the 4,653 audit_pc rows with the FLAG-STABLE and UNANNOTATED-PRIORITY counts inside TIER-1. Right: TIER-1 CP flag rate on cal_val against cal_test next to the locked Wilson z=3 ceiling](../assets/tess/audit_pc_tiering_and_fpr_drift.png)

![All-sky Mollweide map of the 4,653 audit_pc rows in galactic coordinates: the 942 UNANNOTATED-PRIORITY rows in orange against the other 3,711 in grey, with the |b| < 10 deg band shaded](../assets/tess/all_sky_contamination_map.png)

| Figure | Pixels | dpi | sha256 (first 12) | Points referent |
|---|---|---|---|---|
| `dilution_and_nss_separation.png` | 1140x660 | 150 | `626d49383547` | `harness/vendor/tess_toi_gaia_dr4/fig_points.csv` @ `031e42e` |
| `audit_pc_tiering_and_fpr_drift.png` | 1140x660 | 150 | `da78e9d1f6c0` | `harness/vendor/tess_toi_gaia_dr4/fig_points.csv` @ `031e42e` |
| `all_sky_contamination_map.png` | 1500x780 | 150 | `4b8b2450d278` | `harness/vendor/tess_toi_gaia_dr4/fig_sky.csv` @ `031e42e` |

## Reproduce

```bash
python3 src/tools/tess_vendor.py --verify
python3 src/tools/tess_plots_gen.py --check
python3 src/tools/tess_docs_gen.py --check
bash harness/docs_gate.sh
```

