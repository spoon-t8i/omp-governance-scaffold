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


![C2P figure 2: spectral provenance, scattering bound, routing ladder](../assets/c2p/c2p_fig2_spectral_scattering.png)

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

## Honest limits

"bandwidth and both widths are fitburst model outputs, censored by the observing band, so a narrow contour can be a model artefact". Morphology labels are catalogue outcomes;
selection effects inherited from the arms are declared in
`c2m2_repeater_receipt.json` and `c2m3_morphology_receipt.json`, and
population rates are not claimable from these joins.

## Gate scorecard

| gate | checks run | mutants caught |
|---|---|---|
| c2m1g | 19 | 4/4 |
| c2m2g | 27 | 4/4 |
| c2m3g | 63 | 4/4 |
| c2m4g | 157 | 12/12 |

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
