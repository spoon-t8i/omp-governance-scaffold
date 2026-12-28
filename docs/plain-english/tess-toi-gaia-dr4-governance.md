# TESS saw too much sky: what Gaia DR4 changed about 4,653 ambiguous planet candidates
*Engineering track. Sibling track:* [`docs/engineering/tess-toi-gaia-dr4-governance`](../engineering/tess-toi-gaia-dr4-governance.html) · [Home](../index.html)*

Every numeral on this page is read out of the vendored receipts of the local audit repo `tess-toi-gaia-dr4-audit` at HEAD `031e42e`, pinned by SHA-256 in `harness/vendor/tess_toi_gaia_dr4/pin.json`. Nothing is typed: `src/tools/tess_docs_gen.py --check` re-renders this file from those bytes and compares them.

## The problem in one picture

TESS watches a huge patch of sky at once, and each of its pixels is about `21.0"` wide. A transit is a dip in brightness, and TESS cannot tell which star in that pixel dipped. The candidate table this audit starts from holds `8,198` rows and `63` columns, already labelled by the discovery team into `829` confirmed planets (`CP`), `1,355` false positives (`FP`) and `4,783` still-pending candidates (`PC`). The audit's working set is the `4,653` pending rows whose target was not also carrying a calibration row.

That `21.0"` square is the whole difficulty: the light in it is a mixture, and the catalogue names only one star. Gaia DR4 - a `120-table catalogue of roughly every star bright enough to see - lists the neighbours, their brightness, and whether Gaia already knows the star has a companion. This audit asked Gaia two questions about the same targets and let the labels decide who was right.

## Act one: how much of the light is not from the named star

For each target the audit sums the neighbours' brightness inside a search radius and divides by the brightness of the named star. Call it `D`: `D = 0.01` means the neighbours contribute about one hundredth of the named star's light, so a transit dilutes to a tenth of its true depth. `D` is a G-band proxy built from catalogue magnitudes, not an aperture-corrected TESS measurement.

| Gaia search radius | median `D`, confirmed planets | median `D`, false positives | median `D`, pending candidates | false positive / confirmed | pending / confirmed |
|---|---|---|---|---|---|
| 21" | 0.0010 | 0.0271 | 0.0221 | 26.89x | 21.89x |
| 31.5" | 0.0045 | 0.0613 | 0.0688 | 13.62x | 15.29x |
| 42" | 0.0098 | 0.1092 | 0.1486 | 11.10x | 15.11x |

At the pixel scale (`21.0"`) the gap is `26.89x` and `21.89x`: rows the discovery team later called false positives sit in materially more crowded pixels than confirmed planets do, and the pending candidates sit with the false positives, not with the planets. Widening the cone dilutes the signal - at `42"` the same contrast is `11.10x` and `15.11x` - and at `31.5"` the ordering of the two ratios flips (`13.62x` vs `15.29x`). The radii are exploratory cone widths of about 1x, 1.5x and 2x the pixel scale, not TESS apertures, and the audit reports the whole band `11.10x` to `26.89x` rather than picking the flattering radius.

## Act two: Gaia had already flagged the crowded stars

Gaia DR4 publishes a family of non-single-star indicators (`nss_masses`, `nss_multiplicity`, `nss_two_body_orbit` - `16` tables in the schema receipt) that fire when the astrometry is better explained by a star with a companion. Of the `6,429` distinct Gaia hosts matched, `2,328` rows carry at least one of those flags:

| Label | rows matched | carrying a Gaia binary flag | rate |
|---|---|---|---|
| Confirmed planets | 770 | 132 | 17.14% |
| False positives | 1,275 | 656 | 51.45% |
| Pending candidates | 4,653 | 1,540 | 33.1% |

False positives sit on stars Gaia refuses to call single `3.00x` as often as it does for confirmed planets: `51.45%` against `17.14%`. The pending candidates sit at `33.1%`, between the two - closer to the false positives than to the planets, which is exactly why they are still pending.

![Left: median Gaia-G proxy dilution D for confirmed planets, false positives and pending candidates at 21, 31.5 and 42 arcsecond search radii, with the false-positive and pending-to-confirmed ratios under each radius. Right: share of matched rows carrying a Gaia DR4 binary-orbit flag, by label.](../assets/tess/dilution_and_nss_separation.png)

## Act three: the leads nobody had written a word about

The audit does not decide whether any of these are planets. It sorts them by how much independent evidence is arguing that the named star is not the source of the transit: dilution past the locked threshold, a Gaia binary flag, a proper-motion boundary crossing, poor astrometry, or an unreliable radial velocity. A candidate with two or more of those is `TIER-1`: `1,086` of the `4,653` pending rows.

| Priority tier | rows |
|---|---|
| `TIER-1-MULTI-SIGNAL` | 1,086 |
| `TIER-2-SINGLE-SIGNAL` | 2,340 |
| `TIER-3-LOW-RISK` | 509 |
| `INCOMPLETE-DATA` | 718 |

Inside `TIER-1` there are `959` rows whose flag set survives the threshold sweep (`88.31%` of the tier) and `942` rows the discovery pipeline annotated with nothing at all. Those `942` are the interesting ones, and the honest word for them is **follow-up priority, not confirmed false positive**. Nothing here observes them: the dilution proxy is catalogue arithmetic, the binary flag is somebody else's fit, and the audit never runs a veto. A `TIER-1` row is a place where four independent catalogue measurements disagree with the discovery team's optimism, at a cost the audit is willing to pay: `40.97%` of the known false positives are caught by the locked threshold, and `81.15%` of the confirmed planets survive it.

The same `4,653` pending rows, plotted by where they sit on the sky: `942` unannotated `TIER-1` leads in orange, everything else in grey. TESS stares at a fixed strip of sky, so the candidates pile up along the Galactic plane, and the pile is lopsided in the awkward direction: `45.9%` of the unannotated leads lie within 10 degrees of the plane against `28.5%` of the rest of the set, at a median latitude of `11.47` degrees against `20.05`. The pixels closest to the plane are exactly where one TESS pixel most often swallows a neighbour, and exactly where nobody has written a word about the lead.

![All-sky Mollweide map in galactic coordinates of the 4,653 pending candidate rows: the 942 unannotated TIER-1 leads in orange, the other 3,711 in grey, the band within 10 degrees of the Galactic plane shaded, and the Galactic centre starred.](../assets/tess/all_sky_contamination_map.png)

## The number the audit refused to hide

Error ceilings are fitted on a calibration split and then must hold out of sample. The false-positive rate the tiering rule earns on the calibration split is `2.08%` (`144` confirmed-planet rows); on the held-out split it is `8.51%` (`141` rows) - a `4.09x` drift, still inside the locked `z=3` ceiling of `9.37%`, using `90.85%` of the budget. That is a pass on the letter of the rule and a warning on its spirit: a tier list tuned on `409` rows is much shyer about flagging real planets than the same list looks when nobody re-measures it.

![Left: follow-up priority tiering of the 4,653 pending candidate rows, with the stable-flag and unannotated counts inside TIER-1. Right: TIER-1 confirmed-planet flag rate on the calibration split against the held-out split, with the locked z=3 ceiling.](../assets/tess/audit_pc_tiering_and_fpr_drift.png)

## What came straight out of radio astronomy, unchanged

This audit is the same governance skeleton the ASKAP, CHIME, HTRU2 and LOTSS radio audits run on, re-pointed at optical photometry. The sabotage tests are the proof that it transferred rather than being re-labelled: `22` mutant families, one per test, all caught (`22/22` passes), and `9` of those families are the ones the radio legs already used:

- `CHUNK-HASH-DRIFT` - a query chunk's bytes changed after it was fetched
- `LABEL-LEAK` - the same target appearing on both sides of a split boundary
- `M6-FINAL-PACKET-DRIFT` - the closeout packet quoting a numeral the receipts dropped
- `MERGE-DRIFT` - a cross-match merge quietly changing the row count
- `METRIC-DRIFT` - a published rate recomputed to a value the receipt does not carry
- `SHIFT-COLLAPSE` - the negative control matching as well as the real query
- `SPLIT-LEAK` - held-out rows reaching the calibration that sets the threshold
- `TAP-SILENT-ZERO` - an unresolved query reported as zero rows instead of unresolved
- `TARGET-COVERAGE-MISS` - a candidate that was never queried at all

Plus the supporting controls that came with them:

- `TAP-UNRESOLVED` - an unresolved TAP chunk is reported as unresolved, never as zero rows; completeness is a reported state, not a default
- `SHA256SUMS-BOUNDED` - the manifest covers a declared, bounded pinned set and excludes its own hash file and the mutant scratch tree
- `LEAK-ZERO` - no machine path, agent directory or temp scratch path appears in any published artifact
- `PM-ZERO-COLLAPSE` - the radio leg treated an empty proper-motion column as zero motion; the optical leg carries the same control as an explicit tri-state, proved by M4-PM-ZERO-COLLAPSE
- `FINAL-PACKET-DRIFT` - the final review packet is regenerated from pinned artifacts and byte-checked, the same closed-referent discipline the radio audit used for its closing packet, proved by M22

The optical leg added `13` families of its own, because dilution, catalogue epochs and binary flags fail in ways an interferometer image does not:

- `DILUTION-DOUBLE-APPLY`, `DILUTION-ZERO`, `EPOCH-DRIFT`, `HOST-SWAP`, `M4-NSS-DROP`, `M4-PM-ZERO-COLLAPSE`, `M4-RUWE-BLIND`, `M5-CEILING-BREACH`, `M5-SWEEP-DRIFT`, `NEG-CONTROL-INVERTED`, `OUT-OF-CONE`, `RADIUS-UNSCALED`, `SCHEMA-DRIFT`

## Five things the pipeline got wrong while it was being built

- `M1-SEXAGESIMAL-NONE` (m1_ingest_receipt.json#parser_notes): sexagesimal RA/Dec parse returned None silently; fixed to an explicit parse-or-raise path so a bad coordinate cannot become a silent miss
- `M2-MERGE-INDEX` (m2_tap_ledger.json#chunks): chunk merge drifted on column index and chunk_rows signature; caught by the TAP ledger's raw-row re-count
- `M5-PM-TRI-STATE` (m5_priority_table.csv#flag_pm_boundary_cross): PM tri-state parsed NOT-EVALUABLE as a value; the boundary population is now counted separately (185 audit_pc rows carry a boundary-cross flag) instead of being folded into the numeric comparison
- `M5-FLAG-ONLY-CEILING` (m5g_verdict.json#tokens): the ceiling gate was flag-only and ignored the measured rate; it now gates on the computed FPR and its Wilson upper bound
- `M5-SANDBOX-TRUNCATION` (make_mutants_m5.py): mutant sandboxes truncated pinned inputs through hard links; every mutant now writes via temp file plus os.replace

## What this audit is not

Eight disclosures travel with the packet; `92` numerals were cross-checked against the receipts that derive them (`17` are raw-referent-only counts, quoted from the pinned bytes themselves), the packet found `0` drift, and `2` governance deviations are declared rather than smoothed over:

- `SEARCH-RADII-EXPLORATORY`: the 21, 31.5 and 42 arcsec search radii are exploratory Gaia cone widths of about 1x, 1.5x and 2x the TESS pixel scale; they are not TESS photometric apertures and no aperture correction is applied at them
- `GAIA-G-PROXY`: the dilution statistic D is a Gaia-G flux ratio taken from catalog fluxes as a proxy for TESS-band aperture dilution; TESS-band dilution needs a colour transform and a real aperture, so D ranks candidates (613 rows flagged at the widest radius) and is not a photometric correction with a bandpass error
- `CATALOG-SOURCE-ONLY-UNVERIFIED`: lightcurve_crowding_provenance is carried as CATALOG-SOURCE-ONLY-UNVERIFIED for every row: the catalog Source column is not a crowding-correction reference and nothing in this audit upgrades it
- `TIER-1-FOLLOWUP-NOT-CONFIRMED`: TIER-1 is a follow-up priority, not a confirmed false positive: 959 audit_pc rows are proposed for high-resolution imaging and only the ExOFOp Comments cross-check speaks to existing annotations
- `LOW-RUWE-NO-CLOSE-COMPANION`: a low RUWE says no astrometric excess noise was detected in the cross-match window; it does not exclude a tight or high-contrast companion, so a low-RUWE candidate is demoted rather than cleared
- `CEILING-DRIFT-DISCLOSED`: the locked FPR ceiling is derived on cal_val (0.093679 Wilson upper bound) and the held-out cal_test rate is 0.085106, a 4.09x drift that stays under the ceiling (0.9085 of it used); the drift is reported, not smoothed
- `REF-EPOCH-OBSERVED`: Gaia DR4 ref_epoch is taken from observed rows (modal 2017.5), the column metadata is epoch-silent; recorded as OBSERVED-AUTHORITATIVE-METADATA-SILENT
- `NO-END-TO-END-LABELS`: no candidate is labelled with an independent follow-up result; the audit measures catalog-level transferability of controls, not a verified companion census, and completeness is reported as TAP-unresolved where a chunk did not return

## Reproduce it

```bash
python3 src/tools/tess_vendor.py --verify    # every pinned byte, HEAD pin included
python3 src/tools/tess_plots_gen.py --check  # both PNGs, pixel-for-pixel
python3 src/tools/tess_docs_gen.py --check             # this page, byte-for-byte
bash harness/docs_gate.sh                   # the whole published surface
```

Source audit repo: `tess-toi-gaia-dr4-audit` (`0` git remotes - nothing was pushed anywhere), HEAD `031e42e1edcae562fbf2f4aec3f76dbb9f102466`, `28` artifacts pinned in `harness/vendor/tess_toi_gaia_dr4/pin.json`. The engineering track carries the module ledger, the mutant table and the transfer scorecard.

