# CHIME/FRB Cat2 repeater audit - engineering report

Nothing here confirms or refutes a repeater: every lead stays a lead, and the one catalog match is a coverage result, not a detection census.

Audit repo at `67ddfdc` (perm-record: C2M4 closeout CLOSED 2026-12-31 @9e90ceb; needle-free check ids + output-shape probe expectations durable laws); four frozen stages
C2M1-C2M4, each closed by an external oracle gate. Citation: `run/preflight/PREFLIGHT_C2M4.md` (S7 signed off by human 2026-12-30). All receipt
digests below were re-verified against `run/preflight/SHA256SUMS` at publish
time; the page renders numerals only from receipt paths or declared
derivations.

## Headline table (frozen contract)

| audit stage | entries | headline split |
|---|---|---|
| C2M1 catalog freeze: sub-burst rows | 5045 | 4539 distinct bursts |
| C2M2 hidden-repeater hunt: apparent one-off candidates | 3258 | 20 arm-A leads |
| C2M3 morphology forensics: dual-arm leads | 75 | 98 member rows |
| C2M4 coverage check: leads vs public catalogs | 75 | 1 matched |

## C2M1 - catalog freeze

`20251231`: 5045 sub-burst rows,
4539 distinct bursts, 3641 distinct
sources, 83 flagged repeater sources,
3258 one-off candidates. Burst evidence states:
3258
`APPARENT_ONE_OFF_CLEAN`,
889
`KNOWN_REPEATER_BURST`,
369 `EXCLUDED_ARTIFACT`,
23 `SIDELOBE_SUSPECT`.
The CSV digest is pinned in `run/preflight/SHA256SUMS` and re-hashed by the
C2PG gate; rows are read-only downstream.

![C2P figure 1: hygiene funnel, catalog rows to clean candidate pools](../assets/c2p/c2p_fig1_hygiene_funnel.png)

### Unit contract, per feature

Every feature the downstream arms consume carries a declared kind, the unit the
catalog publishes for it, and two distribution tests between the one-off and
repeater populations:

| feature | kind | published unit | KS D (p) | Mann-Whitney U (p) | rank-biserial | n one-off / n repeater |
|---|---|---|---|---|---|---|
| `bandwidth` | `observed` | `MHz` | 0.473 (6.50e-169) | 7.89e+05 (3.46e-203) | -0.595 | 3372 / 1156 |
| `bc_width` | `observed` | `ms` | 0.395 (2.98e-118) | 2.90e+06 (5.95e-135) | 0.486 | 3372 / 1156 |
| `bonsai_dm` | `observed` | `pc cm^-3` | 0.512 (1.03e-199) | 7.76e+05 (1.02e-214) | -0.612 | 3443 / 1163 |
| `dm_fitb` | `derived_fit` | `pc cm^-3` | 0.514 (2.46e-199) | 7.56e+05 (2.17e-212) | -0.612 | 3372 / 1156 |
| `exp_low` | `modeled` | `s deg^-2` | 0.585 (1.02e-260) | 1.77e+06 (6.60e-17) | -0.114 | 3442 / 1163 |
| `exp_up` | `modeled` | `s deg^-2` | 0.179 (8.87e-25) | 2.04e+06 (0.284) | 0.021 | 3442 / 1163 |
| `fluence` | `observed` | `Jy ms` | 0.115 (1.73e-09) | 1.83e+06 (1.65e-08) | 0.116 | 3107 / 1054 |
| `sp_run` | `observed` | `Hz ms^-1` | 0.546 (1.67e-225) | 5.81e+05 (1.59e-278) | -0.702 | 3372 / 1156 |
| `width_fitb` | `derived_fit` | `ms` | 0.482 (9.15e-176) | 3.14e+06 (3.21e-211) | 0.61 | 3372 / 1156 |

`kind` separates what the instrument measured (`observed`) from what the
catalog's own fit produced (`derived_fit`) and what its sky model produced
(`modeled`), and the unit column is C2M1's freeze-time declaration, copied from
the catalog metadata rather than guessed locally. C2M3 re-reads that same
authority and its adjudication wins on three of these rows: `bandwidth` is not a
catalog column at all (`high_freq - low_freq` on a fitted contour, a model
quantity with censoring and no published unit), `sp_run` carries no unit in the
metadata and so is a dimensionless model coefficient rather than an observed
drift, and `exp_up` is published in hours rather than the frozen `s deg^-2`. Read
the table as what was frozen, not as the final contract: `kind` is what lets a
later stage refuse a comparison instead of performing one. The columns carry
`n one-off` and `n repeater` beside each p-value, so a small p on a large pool
cannot be read as a large effect.

## C2M2 - dual arms over the clean pool

Hygiene: 4539 bursts, 392
excluded from the arms; 83 repeater sources
all-rows, 81 surviving in clean arms.
Arm A: ROC AUC (out-of-fold, vs clean mean)
0.912; recall at rate
0.01 keeps
33 candidates with
repeater recall 0.198
(threshold 0.936); top tier
163 at rate 0.05, tau
0.832. Galactic-plane confounder: Mann-Whitney
p 3.02e-04 - the pool is not
sky-uniform, so DM-like scores carry a crowding confound. Arm B:
3258 one-off nodes, 1045 edges,
45 pairs, chance background mean
19.2 (max
37, 200
permutations), global FAP 2.49e-03; one-off vs repeater arm
81 nodes, 74 edges, 9
pairs, FAP 7.46e-03. Emitted labels are
`LEAD_NOT_VERDICT`-mode only:

| emitted label | count |
|---|---|
| APPARENT_ONE_OFF_BASELINE | 1 |
| DUAL_ARM_CANDIDATE | 36 |
| REPEATER_MORPHOLOGY_CANDIDATE | 20 |
| SKY_DM_PAIR_CANDIDATE | 18 |

The decision states `CONFIRMED_REPEATER` / `CONFIRMED_NON_REPEATER` are never emitted.

## C2M3 - unit contract, spectral provenance, routing

Authority for units and functional form: `data/chime_cat2/chime_catalog2_api_meta.json`
("the only published statement of units and functional form", sha256 `180f717edea280555b23098a658922f5331b444a1314df4cb4a66dc318ccc54c`); the CSV
column descriptions are quoted next to every quantity and restricted to the
declared role. The scat_time conflict resolved to the authority: metadata says
"Scattering time at 400.1953125 MHz" but the authority declares
plain seconds, so tau is quoted at the band bottom as an upper bound over the
band (400.2-800.2 MHz). Provenance check:
the model contour matches the reported frequencies for
4341/4758
rows within 0.03 MHz
(fraction 0.912); of
417 deviants,
415 are pinned to a band
edge - the contour is an edge-clipped model artifact, not measured support.
3619 rows are band-edge clipped (share
72.95% of rows carrying a fitburst model;
84 rows lack fitburst entirely;
1132 full-band censored). Preregistration
deviation, quoted: "T1 narrowness is defined on the UNCENSORED derived contour and must hold on every surviving member, because 72.9% of catalogue rows have a model contour pinned to a band edge...".

Frequency lattice and censoring: the fitburst edges sit on a dyadic grid of
`4.88e-04` MHz; `9922` edge cells were censused,
`4389` distinct values, of which
`5` fall off that grid
(400.2, 464.2, 648.9, 666.9, 800.2 MHz), with
`6` cells strictly below the low edge and
`3` strictly above the high edge; the fraction
on-lattice is `0.999`. The band runs
`400.2`-`800.2` MHz with pivot
`400.2` MHz, corroborated by an independent metadata field
(`pivot_corroborated_by_independent_metadata_field`
`true`). A
contour pinned to an edge is therefore reported as a bound, never as support:
bandwidth is a lower bound under "high_freq - low_freq on the fitburst 10% contour, a derived quantity; edge-pinned rows are bounds", and
the frozen tolerances are `edge_lattice_mhz`
`4.88e-04`, `contour_tol_mhz`
`0.03`, `band_edge_tol_mhz`
`1.00e-09`.

Routing: 75 leads
(20 arm-A, 55 arm-B-only,
98 members). Confounder-first precedence (human
ruling 2026-12-30): incomplete data and confounded discriminators route before
any T1/T4/T6 morphology dispute; the 2 unit-conflict
leads (FRB20200525B, FRB20220228D) stay routed CONFOUNDED while
their conflict codes remain visible. Triage labels:

| triage label | count |
|---|---|
| AMBIGUOUS_INCOMPLETE_DATA | 29 |
| MORPHOLOGY_CONSISTENT_LEAD | 9 |
| NONREPEATER_LIKE_REJECTED | 4 |
| SCATTERING_OR_GALACTIC_CONFOUNDED | 33 |

Per-lead discriminator availability, over the same lead set:

| discriminator | available | unavailable |
|---|---|---|
| `bandwidth_contour` | 30 | 45 |
| `galactic_branch` | 75 | 0 |
| `intrinsic_width` | 48 | 27 |
| `scattering` | 27 | 48 |
| `spectral_running` | 73 | 2 |

Confounder annotations that the routing records, restricted to the codes this
page cites:

| annotation | leads carrying it |
|---|---|
| `BANDWIDTH_IS_MODEL_DERIVED_NOT_CHANNEL_MEASURED` | 75 |
| `BC_WIDTH_IS_DETECTION_BOXCAR_ON_A_FILTER_LADDER` | 73 |
| `CHI_SQ_PER_DOF_REFUSED_AS_DISCRIMINATOR` | 73 |
| `BAND_EDGE_CENSORED_BANDWIDTH_IS_A_BOUND` | 49 |
| `SCAT_TIME_FLOOR_ZERO_NOT_EXTRAPOLATED` | 46 |
| `SCAT_TIME_QUOTED_AT_BAND_BOTTOM_UPPER_BOUND_OVER_BAND` | 27 |
| `WIDTH_NOT_ATTRIBUTABLE_TO_SOURCE_SCATTERING_CONFOUNDER` | 25 |
| `SPECTRAL_CURVATURE_UNDETERMINED` | 13 |

Routing ladder, leads per rule:

| rule | leads routed |
|---|---|
| `T2_BAND_CENSORED` | 49 |
| `T4_SCATTERING_DOMINANT` | 25 |
| `T1_SPECTRAL_NARROW` | 16 |
| `T4S_SCATTERING_STRONG` | 14 |
| `T8_CURVATURE_UNDETERMINED` | 13 |
| `T3_FULL_BAND_CENSORED` | 12 |
| `T5_DM_MODEL_DISCORDANCE` | 7 |
| `T6_CONTRADICTORY_MORPHOLOGY` | 4 |
| `T10_FIT_LOW_TRUST` | 3 |
| `T7_SPECTRAL_MODEL_ABSENT` | 2 |
| `T9_GALACTIC_PROXIMITY` | 0 |

Rule counts only. The receipt also stores per-rule ratios against the clean base
rate; those ratios are deliberately absent here, and the audit's own epistemics
forbid converting any routing count into an enrichment claim.

![C2P figure 2: spectral provenance, scattering bound, routing ladder](../assets/c2p/c2p_fig2_spectral_scattering.png)

![C2P figure 4: morphology space, missing discriminators, confounder annotations](../assets/c2p/c2p_fig4_morph_confound.png)

## C2M4 - sentinel policy, join, coverage semantics

Sentinels: 640 baseband cells carry the
`-9999` sentinel; limit strings (signs
`<` `>` `~`) occur in
109 baseband /
15 outrigger cells, each stored as a
`object {limit, value} pair` and never coerced to a float
(`never_float`). Missing sentinels
`empty string` `null` `-9999` `-9999.0` `non-numeric` `non-finite` map to none, and zero
substitution is `never` (669
outrigger cells empty). Join: exact `tns_name`,
`exact string equality only; no fuzzy sky match; no coordinate conversion; one source counted once`. Census: 75 leads /
75 unique names vs 140
baseband records (2018-2019) and
83 outrigger records
(2022-2024);
9 /
25 leads fall in-window; matches
1 baseband (FRB20190111B),
0 outrigger. Control joins: outriggers vs
Cat2 23 matched /
60 absent; baseband vs Cat2
140 matched /
0 absent - the join itself is healthy.
Coverage classes emitted: `MATCHED` / `NOT_IN_PUBLIC_CATALOG`
(1 /
74);
`NOT_IN_PUBLIC_CATALOG` means ABSENT_NO_COVERAGE_METADATA because
coverage metadata is unavailable for
`basecat1`, `outriggers1`.
`OBSERVED_NOT_DETECTED` / `NOT_OBSERVED` are prohibited -
neither basecat1 nor outriggers1 ships per-source coverage metadata; absence from a catalog is not a non-detection claim, so unmatched leads are NOT_IN_PUBLIC_CATALOG. "basecat1 selects on baseband-voltage availability and outriggers1 on targeted KKO follow-up; neither selection is comparable to the Cat2 pools, so no population-level rate or fraction claim is made anywhere in this receipt". Published verdicts:
0; host proofs:
0. Citation: `run/preflight/PREFLIGHT_C2M4.md` (S7 signed off by human 2026-12-30).

![C2P figure 3: coverage windows and selection classes](../assets/c2p/c2p_fig3_coverage_selection.png)

### Unit mixing and sentinel gates

Position errors arrive in incompatible units and are never reconciled
arithmetically: "outriggers a_err/b_err arcmin vs Cat2 ra_err/dec_err degrees: never mixed, never converted (name-only join)". The outrigger columns publish
`a_err` / `b_err` in `arcmin` while Cat2
publishes its errors in `degrees`, and
`conversion_performed` is `false`. The
baseband position-error column is `UNPUBLISHED in api metadata; declared non-quantitative`, so it
is carried as context only. Missing values never become zeros:
`zero_substitution` is `never`, so the
669 empty outrigger cells and the
640 `-9999` baseband cells map to none, and a
limit string stays a `object {limit, value} pair`.

### Name years, and what the joins cannot say

| name year | leads | outrigger records |
|---|---|---|
| `2018` | 3 | 0 |
| `2019` | 6 | 0 |
| `2020` | 20 | 0 |
| `2021` | 21 | 0 |
| `2022` | 13 | 1 |
| `2023` | 12 | 80 |
| `2024` | 0 | 2 |

![C2P figure 5: coverage years, in-window leads, control joins](../assets/c2p/c2p_fig5_epoch_coverage.png)

A zero in the right-hand column means that catalog holds no records named for
that year, nothing more. The census is computed on the year inside each name
because no public catalog in this chain publishes a comparable epoch column; it
is the mechanical reason the in-window counts are small, and it stays a coverage
statement. The prohibition is recorded, not implied:
`population_rate_claim_prohibited` is
`true` and `population_claims`
is empty; host fields are characterization-only
(`host_fields_are_characterization_only`
`true`) and polarization
fields likewise (`polarization_fields_are_characterization_only`
`true`). With no
per-source coverage metadata the join can emit classes only.

## Provenance chain

Bytes first: the download receipt is
`run/preflight/download_receipts_c2m4.json` (sha256
`8fcb7d4282d73957d5953bf5acefdef8b2ba046f6d4d12a89988a4b755341527`). The unit and functional-form
authority is `data/chime_cat2/chime_catalog2_api_meta.json` (the only published statement of units and functional form, sha256
`180f717edea280555b23098a658922f5331b444a1314df4cb4a66dc318ccc54c`).

| file | role | sha256 (truncated) |
|---|---|---|
| `data/chime_cat2/chime_catalog2_api_meta.json` | `cat2-schema-authority` | `180f717edea28055` |
| `data/chime_outrigger_baseband/basecat1_api_meta.json` | `schema-authority` | `a8b5d6ff4dba75ca` |
| `data/chime_outrigger_baseband/basecat1_catalog.json` | `catalog-data` | `499b5f13e6fd1ece` |
| `data/chime_outrigger_baseband/outriggers1.csv` | `catalog-data` | `4b068b53b1223b93` |
| `data/chime_outrigger_baseband/outriggers1.json` | `catalog-data-cross-check` | `57e2d443987adb03` |
| `data/chime_outrigger_baseband/outriggers1_api_meta.json` | `schema-authority` | `5c805c729cc671cc` |
| `data/raw/chimefrbcat2.csv` | `cat2-catalog-data` | `5108ada779d279a2` |

Truncations are the first sixteen hex characters published in the download
receipt; the full digests live there and in `run/preflight/SHA256SUMS`. Each
stage re-hashes its predecessor, so the chain is bytes -> `c2m1` -> `c2m2` ->
`c2m3` -> `c2m4`, and `c2m4` re-records the three predecessor digests:

| stage | upstream receipt sha256 |
|---|---|
| `run/receipts/c2m1_catalog_receipt.json` | `1c3ff828bc13f220704d6df44f8650b9ea84fe5a58b9a4b1b8a9b6da27f6a283` |
| `run/receipts/c2m2_repeater_receipt.json` | `0d65da9451c363fa9549693b72ab6be6ac4addd0531cd7a58f75fc0c7f55285c` |
| `run/receipts/c2m3_morphology_receipt.json` | `d363837fdf0a791d3dfefd3a40be7c8d0bb07af99c897042e9fb1ca8bfa81607` |

The frozen contract for this publication is
`run/preflight/PREFLIGHT_C2M4.md` (`S7 signed off by human 2026-12-30`, sha256
`fa26005831537c884720d53b930a13403a92309c6d7996832cf76be61f0f480e`), and the catalog file it freezes is sha256
`5108ada779d279a2547d9f9e73ae25bfdd40d8496d6ba7255ec29c6629057a48`.

## Honest limits

"bandwidth and both widths are fitburst model outputs, censored by the observing band, so a narrow contour can be a model artefact". Morphology labels are catalogue outcomes;
selection effects inherited from the arms are declared in
`c2m2_repeater_receipt.json` and `c2m3_morphology_receipt.json`, and
population rates are not claimable from these joins.

## Gate scorecard

| gate | checks run | mutants caught |
|---|---|---|
| C2M1G | 19 | 4/4 |
| C2M2G | 27 | 4/4 |
| C2M3G | 63 | 4/4 |
| C2M4G | 157 | 12/12 |

Across C2M1G-C2M4G: 24/24 mutants caught,
identity controls separate. The page-level gate C2PG registers two paired
mutants (`NUMERAL-DRIFT` -> `headline-table-parity`, `DECISION-FLIP` ->
`decision-honesty`) plus a paired identity control, executed inside an
ephemeral `.c2pg-*` sandbox that is removed on exit. The scaffold gate invokes
`src/gates_c2p.py --json-out` with an external path, so no C2PG verdict enters
the vendor directory; the C2M1G-C2M4G verdicts are read locally from
`run/receipts/` and deliberately not vendored.

## Reproduce

```
python3 src/c2p_figures.py --write
python3 src/c2p_publish.py --write
python3 src/gates_c2p.py --json-out run/receipts/c2pg_verdict.json
bash harness/docs_gate.sh
```

Vendored receipts: `harness/vendor/chime-frb-cat2-repeater-audit/` (SHA256SUMS beside them; verdict
files deliberately NOT vendored). Plain-english companion:
[plain page](../plain-english/chime-frb-cat2-repeater-audit.html); [index](../index.html).
