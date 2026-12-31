# Hunting hidden repeaters in the CHIME/FRB Category 2 catalog, in plain english

Nothing here confirms or refutes a repeater: every lead stays a lead, and the one catalog match is a coverage result, not a detection census.

This report walks one chain of questions through four frozen audit stages: what
the public catalog actually says; whether sources seen only once are really
repeaters we have simply not watched a second time; what the shape of each
burst adds; and whether older public CHIME/FRB catalogs already contain any of
our leads.

![C2P figure 1: hygiene funnel, catalog rows to clean candidate pools](../assets/c2p/c2p_fig1_hygiene_funnel.png)

## Stage 1: freeze the catalog

Stage C2M1 froze the public Category 2 burst file into one receipt:
5045 sub-burst rows describing 4539
distinct bursts across 3641 distinct sources.
83 sources are already flagged as known
repeaters; 3258 sources have only ever been seen
once, and that pool is what a hidden-repeater hunt can work on. Every burst
carries one evidence state:

| evidence state | count |
|---|---|
| APPARENT_ONE_OFF_CLEAN | 3258 |
| EXCLUDED_ARTIFACT | 369 |
| KNOWN_REPEATER_BURST | 889 |
| SIDELOBE_SUSPECT | 23 |

The table comes from `run/receipts/c2m1_catalog_receipt.json`. Later stages may
exclude rows for hygiene, but they never edit this freeze.

## Stage 2: hunt hidden repeaters

Stage C2M2 asked whether some one-off candidates are repeaters seen only once.
Hygiene removed 392 bursts from the arms (artifacts,
sidelobe suspects, flagged-repeaters rows kept as labels only), leaving
81 of the
83 known repeater sources as labelled
positives, 889 positive bursts against
3258 unlabeled bursts, grouped by
81 sources so cross-validation cannot
grade a source against itself.

A ranking model scores each burst; out-of-fold it separates known repeaters
from clean one-offs with ROC AUC 0.912.
At a candidate budget of 0.01 of the unlabeled pool it keeps
33 bursts and recovers
0.198 of the known repeaters; the top tier holds
163 bursts at rate 0.05. The strongest lead is FRB20210116A
(P(repeater) 0.994, label `REPEATER_MORPHOLOGY_CANDIDATE`) - a candidate label,
not a confirmation.

The confounder check is honest too: the burst pool is concentrated toward the
Galactic plane (Mann-Whitney p 3.02e-04
against a uniform sky), so a high dispersion-measure score can mean "crowded
foreground" rather than "repeater". The second arm looks for pairs of bursts
that share sky position and dispersion measure: 45 candidate
pairs among 3258 one-off sources (1045 graph
edges), against an expected random background of
19.2 pairs (worst permutation
37 over
200 shuffles); global false-alarm probability
2.49e-03. Pairing one-offs against the
81 repeater sources gives 9 pairs
(74 edges), FAP 7.46e-03.
Both arms stay above the random background; neither converts a pair into a
verdict. Every output carries a lead label:

| emitted label | count |
|---|---|
| APPARENT_ONE_OFF_BASELINE | 1 |
| DUAL_ARM_CANDIDATE | 36 |
| REPEATER_MORPHOLOGY_CANDIDATE | 20 |
| SKY_DM_PAIR_CANDIDATE | 18 |

## Stage 3: morphology and confounder forensics

Stage C2M3 triaged 75 leads - 20 from
the ranking arm and 55 from the pairing arm,
98 member rows in total - using only catalogue
morphology:

| triage label | count |
|---|---|
| AMBIGUOUS_INCOMPLETE_DATA | 29 |
| MORPHOLOGY_CONSISTENT_LEAD | 9 |
| NONREPEATER_LIKE_REJECTED | 4 |
| SCATTERING_OR_GALACTIC_CONFOUNDED | 33 |

The 9
`MORPHOLOGY_CONSISTENT_LEAD` rows stay leads: "every row is a triage outcome on catalogue morphology; no label is a statement about whether the source repeats".

The stage began by auditing unit conflicts rather than trusting inherited
features. The burst-file metadata labels the scattering time
"Scattering time at 400.1953125 MHz", while the published API
metadata - the only statement of units - declares plain seconds; so the
scattering time is quoted at the band bottom as an upper bound, never averaged
over the band. 2 leads (FRB20200525B, FRB20220228D) still carry unit
conflicts, and the routing ladder puts confounders before morphology disputes:
a lead with scattering, censoring or Galactic confounders is routed CONFOUNDED
first (human ruling 2026-12-30). For
48
of the 75 leads scattering cannot even be separated from
intrinsic width, so a narrow profile is not evidence of a clean source.

A second trap is baked into the width numbers themselves. Burst width and
bandwidth in this catalog are outputs of a fitted spectral model, not readings
from instrument channels, and `3619` rows have
that model's contour pinned to the very edge of the
`400.2`-`800.2` MHz band
(`72.95`% of the rows that carry a model at all): a narrow
profile there is an instrument limit, not a property of the source. Of the
`4389` distinct edge frequencies the catalog publishes,
`5` do not land on the dyadic grid
(`4.88e-04` MHz) that the rest follow, so comparing two rows can
mean comparing two resolutions.

![C2P figure 2: spectral provenance, scattering bound, routing ladder](../assets/c2p/c2p_fig2_spectral_scattering.png)

![C2P figure 4: morphology space, missing discriminators, confounder annotations](../assets/c2p/c2p_fig4_morph_confound.png)

Plotting the same leads makes the routing visible: contour width against
scattering, coloured by triage label, with the frozen narrowness and scattering
thresholds drawn as reference lines - and only leads that carry an uncensored
contour can be drawn at all. The counts beside it say why the triage argues about
confounders rather than shapes: on most leads the discriminator simply does not
exist. The annotation panel heads with `BANDWIDTH_IS_MODEL_DERIVED_NOT_CHANNEL_MEASURED` on
`75` leads - the contour is a model output, not a
channel measurement, so narrowness alone is never a repeater argument. Text drawn
inside the figures is abbreviated for space; every code spelled out in this page
and in the receipts is verbatim.

The band-bottom constraint is the same story as a single number: the catalog
quotes its scattering time at `400.2`
MHz, the bottom edge of the band, so every scattering figure here is an upper
bound over the band, never an average across it.
`27` leads carry that annotation and
`46` carry a scattering time of exactly zero - a
floor, not a measurement.

## Stage 4: does another catalog already have our leads?

Stage C2M4 joined the 75 leads, by exact name, against two
older public CHIME/FRB catalogs: 140 baseband records
(2018-2019) and
83 outrigger records
(2022-2024). Only
9 leads fall inside the baseband window
and 25 inside the outrigger window.
Exactly 1 lead,
FRB20190111B, appears in the baseband
catalog, and 0 in the outrigger catalog.
74 leads are
`NOT_IN_PUBLIC_CATALOG`.

That is not a non-detection. Neither catalog publishes per-source coverage
metadata (`basecat1`: false, `outriggers1`: false),
so absence may mean "never searched" rather than "searched and missed":
"neither basecat1 nor outriggers1 ships per-source coverage metadata; absence from a catalog is not a non-detection claim, so unmatched leads are NOT_IN_PUBLIC_CATALOG". "basecat1 selects on baseband-voltage availability and outriggers1 on targeted KKO follow-up; neither selection is comparable to the Cat2 pools, so no population-level rate or fraction claim is made anywhere in this receipt". This report states a
coverage result, not a rate.

The years say it more plainly. `3` leads carry a name year of
`2018` and `6` of `2019`, the baseband catalog's window, while
`20` are named for `2020` and `21` for `2021` - years
no public catalog in this chain covers at all. The outrigger catalog is just as
narrow at the other end: `1` of its records carry `2022`,
`80` carry `2023` and `2` carry `2024`, while
`13` of our leads are named for `2022` and `12` for
`2023`, none for `2024`. Two catalogs sampled for other reasons overlap our leads
only where their windows happen to fall, and a year with no records there is not
a year nothing happened.

![C2P figure 5: coverage years, in-window leads, control joins](../assets/c2p/c2p_fig5_epoch_coverage.png)

![C2P figure 3: coverage windows and selection classes](../assets/c2p/c2p_fig3_coverage_selection.png)

## Why there are no verdicts

The labels `CONFIRMED_REPEATER` and `CONFIRMED_NON_REPEATER` are forbidden
across the whole arc, as are `OBSERVED_NOT_DETECTED` and `NOT_OBSERVED` -
both forbidden: without
coverage, "not seen" and "not searched" are indistinguishable. The receipts
publish 0 repeater verdicts and
0 host proofs.

## Verify it yourself

Every number above is interpolated from four frozen receipts
(`c2m1_catalog_receipt.json` ... `c2m4_external_receipt.json`) and the figure
manifest `c2p_fig_manifest.json`, all vendored with SHA256SUMS beside them.
The gate verdicts (`C2M1G`-`C2M4G`) stay in the audit repo's `run/receipts/`
and are deliberately not vendored. The engineering track carries the unit
contract, sentinel policy and gate scorecard:
[engineering report](../engineering/chime-frb-cat2-repeater-audit.html).
