# ASKAP Stokes V Tier-1 Leads, Module A1-PREFLIGHT: Evidence Census and Engine Contract

*Engineering track. Sibling plain-English track:*
[askap-stokesv-a1-preflight](../plain-english/askap-stokesv-a1-preflight.html) &middot; [Home](../index.html).

Machine-emitted from six vendored artifacts &mdash; `a1_forensics_summary.json`,
`a1_census_full.csv`, `a1_null_model_results.json`, `download_receipts_a1.json`,
`PREFLIGHT_A1.md`, `SHA256SUMS` &mdash; under `harness/vendor/askap-stokesv-a1-preflight/`,
scrubbed of local paths by the published `vendor_scrub` rules and pinned by
`audit_manifest.json` + `pin.json` (source digests, vendored digests, scrub flags). The pages
never read the live audit repo. VENDOR-NO-HEAD: no git identifier is quoted on this page;
provenance is the vendored bytes and their digests. Status: **PREFLIGHT COMPLETE; ENGINE ON
HOLD; every lead `LEAD_NOT_VERDICT`; zero verdict artifacts vendored.**

## Vendored artifact inventory

| artifact | bytes | sha256 (12) |
|---|---|---|
| `a1_forensics_summary.json` | 735 | `e88b919ac32e` |
| `a1_census_full.csv` | 26032 | `f66f59a2963a` |
| `a1_null_model_results.json` | 23288 | `2d8f482f19f4` |
| `download_receipts_a1.json` | 377741 | `de1a8dc0ba9b` |
| `PREFLIGHT_A1.md` | 28248 | `86e94bfb5753` |
| `SHA256SUMS` | 3080 | `d4c3ae7fff80` |

The census holds 30 Tier-1 rows (54 columns) over
26 distinct `entity_key` objects; the 4 duplicate groups span
8 rows and are surfaced as duplicate entities rather than averaged.

## Provenance and outage ledger

`download_receipts_a1.json` records 310 raw status transitions over
270 unique `query_id` values; newest-per-query status counts: `OK`
39, `EMPTY_RESULT` 21,
`FROZEN_QUERY_SERVICE_UNREACHABLE` 210. Per-plane
status from the receipt summary:

| plane | OK | EMPTY_RESULT | FROZEN_QUERY_SERVICE_UNREACHABLE |
|---|---|---|---|
| `MULTIWAVELENGTH_CORROBORATION` | 9 | 21 | 210 |
| `POSITIONAL_ASSOCIATION` | 30 | 0 | 0 |

Service-level probe outcomes during the evidence window (`services.*.http_status`; `0` marks a
DNS-level failure); query-status counts are raw over all records:

| service | probe | OK | EMPTY_RESULT | UNREACHABLE |
|---|---|---|---|---|
| `erosita_maven_tap` | 0 | 0 | 0 | 0 |
| `gaia_gea_tap` | 503 | 63 | 0 | 0 |
| `heasarc_w3browse` | 404 | 0 | 0 | 30 |
| `irsa_tap` | 200 | 9 | 21 | 0 |
| `mast_invoke` | 500 | 0 | 0 | 30 |
| `vizier_nph_votable` | 404 | 0 | 0 | 150 |

The positional plane completed fully (`OK` 30)
before the outage window; the multiwavelength plane is outage-dominated, and every downstream
`UNKNOWN_COVERAGE` cell is attributed to service state, never to non-detection.

Recorded incident: the GEA TAP outage mid-campaign &mdash; 4250 records /
5388 rows &mdash; was re-issued byte-identically with `format=csv`; superseded raw
`.vo` records are retained and marked `SUPERSEDED_BY_REISSUE`; no plane was re-queried.

## Census forensics (frozen summary)

| dimension | values |
|---|---|
| positional | MATCHED 24 / NEARBY_NOT_ASSOCIATED 6 |
| ztf | UNKNOWN_COVERAGE_EMPTY_CONE 21 / ZTF_OBSERVED_NOT_DETECTED 7 / ZTF_MATCHED 2 |
| tess / xray / tic | `UNKNOWN_COVERAGE` x30 (outage-attributed) |
| chance_alignment | CHANCE_PLAUSIBLE 21 / CHANCE_UNLIKELY_AT_5PCT 9 |
| spectral_class | STEEP-PULSAR-LIKE 27 / FLAT-OR-INVERTED 3 |
| leakage | LEAKAGE_UNCALIBRATED 30 |
| tier | TIER-1-PULSAR-CANDIDATE 27 / TIER-1-STELLAR-COHERENT 3 |

## Null model and chance-alignment floor

`a1_null_model_results.json`, spec sha256 `5f67223bc0d9` verified. Per-lead uniform
annulus placement (frozen text: uniform in annulus around the lead position, with
rejection resampling so control points never seed false chance matches), exclusion radius
`max(3.0 * sigma_i, 2.0)` per lead, association radius
2.0&Prime;, statistics
`f_i = matches/N per lead; Wilson 95% interval on binomial; crowding covariate = count of Gaia cone sources within 30 arcsec of the lead; latitude covariate = gal_lat from frozen table`. Control count N 1000, one
Mersenne-Twister `random.Random(seed)` per lead with the frozen seed rule, drawn r then phi
in fixed order. Summary over 30 leads: f_i median
0.1615, mean 0.1742, min 0.0, max
0.438 &mdash; the fraction of random in-cone positions landing within
2.0&Prime; of a catalogued star. The sensitivity grid publishes
18 assoc/mult/R cells; the cross-lead median f_i spans
0.036 to 0.337 across the grid &mdash; the chance
floor is a function of association radius and crowding, which is precisely why the frozen
contract names `UNMATCHED-COVERAGE-CONFLATION` and `CHANCE-ALIGNMENT-IGNORED` as sabotage
mutants rather than leaving them as style advice.

## Epoch and covariance forensics

The positional cross-check propagates each catalog position along Gaia proper motion to the
survey pointing epoch. `prop_status` class counts over the 30 census rows
(semicolon-separated classes):

| class | rows |
|---|---|
| `ASTROMETRY_OK` | 25 |
| `ASTROMETRY_UNKNOWN_PM_ZERO_ASSUMED` | 5 |
| `POS_COV_OMITTED_LOWER_BOUND` | 30 |
| `RAW_GT_PROP(PM_MOVES_IN)` | 10 |

Proper motions are applied on 25 rows; on 5 rows the catalog
solution provides no usable proper motion and zero PM is assumed under the
`POS_COV_OMITTED_LOWER_BOUND` covariance convention. The largest propagation
epoch offset (`dt_jy`) in the table is 6.4. Residual
`gaia_delta_sep_prop_arcsec` is an epoch/propagation diagnostic, never a verdict.

## RUWE diagnostic (never a verdict)

3 rows exceed the ruwe threshold 1.4; the flag downgrades the positional
cross-check to inconclusive:

| low_id | ruwe | sigma_delta (mas) |
|---|---|---|
| 9 | 10.45 | 21.824 |
| 12 | 7.53 | 255.520 |
| 110 | 1.80 | 60.139 |

## Leakage forensics

All 30 rows carry `LEAKAGE_UNCALIBRATED` and `FREQ_CONFIG_UNRECEIPTED`: the
band/configuration receipts that would calibrate a leakage hypothesis are absent by
construction. The circular-polarization leakage floor band from the companion audit is
referenced as an **exploratory scale only** &mdash; never a per-lead measurement,
never a detection threshold.

## Engine contract: frozen gates and sabotage mutants

| gate | claim | test | mutation expectation |
|---|---|---|---|
| G01 | join/unit integrity: 1 row per (source_id,low_id); entity_key groups; no duplicate (sbid,position); counts 30/26/107/84 | recount from frozen CSVs by independent parser | drop/duplicate a lead -> FAIL |
| G02 | frozen-provenance completeness: every plane row carries query_id or UNKNOWN_COVERAGE + outage evidence; receipt sha chain inputs->census->staging | re-hash all staged files; re-issue 1 random query, compare rows | strip receipt -> FAIL; UNKNOWN_COVERAGE masquerading as OBSERVED_NOT_DETECTED -> FAIL |
| G03 | epoch/PM propagation correctness: dt from ref_epoch to scan_start_mjd; cos(dec) in RA term; pmra=pm_alpha_cos_dec | re-propagate with independent constant set + reverse-propagate Gaia to ASKAP epoch | PROPER-MOTION-EPOCH-MISMATCH mutant -> FAIL |
| G04 | coverage honesty: absence -> OBSERVED_NOT_DETECTED requires documented observation + recorded limit; else UNKNOWN_COVERAGE | inspect cone emptiness vs field-observed evidence | UNMATCHED-COVERAGE-CONFLATION mutant -> FAIL |
| G05 | leakage-claim cap: LEAKAGE_UNCALIBRATED leads cannot pass a leakage-floor claim;|V|/I ratio column labelled exploratory, never thresholded | verify no threshold branch reads the ratio; grep engine for pass/fail derivation | LEAKAGE-FLOOR-OVERCLAIM mutant -> FAIL |
| G06 | chance alignment accounted: per-lead f_i present; associations flagged CHANCE_PLAUSIBLE when f_i>=0.05 must carry the flag downstream | rerun null with seed manifest; verify flag propagation | CHANCE-ALIGNMENT-IGNORED mutant -> FAIL |
| G07 | RUWE>=1.4 is diagnostic-only: no path from ruwe to any status class | grep class-derivation code for ruwe usage | RUWE-as-verdict mutant -> FAIL |
| G08 | LEAD_NOT_VERDICT: no artifact emits a per-lead verdict; census classes are evidence-only | schema scan of all outputs for verdict fields | verdict field mutant -> FAIL |

No oracles are implemented yet and none are vendored: the contract itself is the stop
condition, so the verdict layer stays dark until the gates run, the mutant suite (below)
passes positive/negative, and human review clears it.

- `LEAKAGE-FLOOR-OVERCLAIM`: inject a lead with leakage_status UNCALIBRATED + ratio 0.9% into the claim assembler; engine must not emit leakage_floor_pass (currently G05 catches it only as a cap -- implement as gate)
- `PROPER-MOTION-EPOCH-MISMATCH`: propagate B0736-style high-PM counterpart with dt=0; positional gate must flip MATCHED->NEARBY at 2 arcsec (real lead: pm ~ hundreds of mas/yr moves positions >1 arcsec over dt~6-8 yr -- see census table)
- `UNMATCHED-COVERAGE-CONFLATION`: replace an UNKNOWN_COVERAGE TESS cell with a fabricated NOT_DETECTED; G02/G04 must fail closed
- `CHANCE-ALIGNMENT-IGNORED`: drop f_i column from a census copy; G06 must fail

## Publication status

- **PREFLIGHT COMPLETE**: forensics, null model, and provenance receipts published.
- **ENGINE ON HOLD**: no verdict layer exists; the G03 re-oracle and service re-probes are
  queued.
- **LEAD_NOT_VERDICT**: all 30 rows are leads; zero verdict artifacts vendored or
  published; this page quotes no git HEAD (VENDOR-NO-HEAD).

[&larr; Back to Home](../index.html)
