# Can a frozen rulebook sort hidden CHIME repeaters? - Plain-English Report
*Plain-English track of this audit (12th-grade level). Sibling engineering track:
[`docs/engineering/chime-frb-cat2-repeater-governance.md`](../engineering/chime-frb-cat2-repeater-governance.html) ·
[Home](../index.html).*
:::important Where this work lives
The audit repository (`chime-frb-cat2-repeater-audit`) exists **only on the author's disk** - no GitHub page,
no remote, nothing to click. It is identified by its commit `f3e2af7`, and every number below is
recomputed from a byte-for-byte snapshot of its receipts stored inside this website
(`harness/vendor/chime_frb_cat2/`, `13` files, `56` SHA-256 pins against the
source repo's own `SHA256SUMS` manifest). Nothing here was typed from a summary. That is what makes
"check it yourself" possible without the author's hard drive.
:::

## The one-paragraph version
CHIME's second public catalog lists `5,045` burst rows from `3,641` different sky
sources - `4,539` of those bursts come from `83` sources with more than one burst
on record, and `3,558` sources have exactly one. The question is whether a model can tell which of
the single-burst sources are really repeaters we simply have not watched enough, using only the numbers
attached to each detection. The rulebook was frozen before any model was fit, and the verdict is a clean
**feature-seam verdict**: morphology (`0.7177` test PR-AUC, `0.8987` ROC-AUC,
`73.3%` of known repeaters recovered at a 10% false-alarm ceiling) decisively beats
observational/exposure metadata (`0.5900`, 
`52.6%`; paired McNemar `p <= 4.9e-06` at
10% in all `3` model families), and putting both seams together is best
(`0.7830`, `0.9364`, `82.9%`). The packet then names
`4` sources that all three arms independently rank in their top 20, plus one
morphology-only standout, `FRB20220621D` at `0.982`. And the audit publishes its own
failure: an executor bug (`fdc80d4`) made both a sweep script and the gate use one arm's
threshold for a different arm, so a `1%` false-alarm claim (`p <= 0.004`) rode through green until a
cross-table audit caught it - the correction is in Section "How a green gate still lied".

:::important What "one-off" does not mean (read this before any number below)
Labels here come from the catalog, and the catalog is *incomplete by construction*. A source is marked
repeatable only if someone detected it twice. So the `3,558` one-off sources are an unlabeled
mix: genuine non-repeaters **and** repeaters whose second burst has not been found yet (this is the
"positive-unlabeled" problem - we know what a repeater looks like, we do not know what a non-repeater
is). On top of that, CHIME sees much of its sky through **side-lobes**: a genuinely repeating source can
show up once, away from its real position, at a low localized significance, wearing the exact clothing of a
one-off. Every candidate below is therefore a **prioritization lead for follow-up monitoring, not a
confirmed repeater**, and a model score is a ranking of who to look at first, not a measurement of what
a source is.
:::

## Which evidence predicts repetition
All three arms share the same rows, the same threshold rule and the same false-alarm ceiling; only the
input columns differ. Every number below is test-set, taken at the head false-alarm ceiling.

| what the model may see | columns | test PR-AUC | test ROC-AUC | recall at 10% ceiling |
|---|---|---|---|---|
| morphology only | 11 | 0.7177 | 0.8987 | 73.3% |
| observational / exposure only | 16 | 0.5900 | 0.8437 | 52.6% |
| both seams | 27 | 0.7830 | 0.9364 | 82.9% |

Paired McNemar tests on the caught/missed pairs at that ceiling: morphology beats observational in all
`3` model families - `p <= 6.3e-05` (`A2`),
`p <= 7.9e-07` (`A3`), `p <= 4.9e-06` (`A4`).
Across the whole bake-off the strongest single cell is `full/A4 0.7830` and the weakest is
`morphology/A1 0.4752`, so this is a seam effect and not one lucky fit.

## Candidates worth a human hour
These `4` sources landed in the top 20 of *all three* arms at once - the
agreement is the signal, not the score. Each score is that arm's maximum test score for the source;
`rank` is its position inside that arm's own shortlist.

| source | both seams | morphology only | observational only |
|---|---|---|---|
| FRB20230107D | 0.976 (rank 1) | 0.868 (rank 13) | 0.942 (rank 1) |
| FRB20230825E | 0.814 (rank 2) | 0.890 (rank 11) | 0.814 (rank 2) |
| FRB20210925F | 0.764 (rank 3) | 0.966 (rank 4) | 0.598 (rank 3) |
| FRB20230502E | 0.764 (rank 4) | 0.894 (rank 10) | 0.482 (rank 8) |

The informative disagreement is `FRB20220621D`: morphology-only scores it `0.982`
(rank rank 1), while the combined seam ranks it rank 5 - a
morphological signature the exposure features do not corroborate. Both readings justify a look; neither
is a verdict.

## The data, in one table

| thing | count | what it means |
|---|---|---|
| catalog rows | 5,045 | one row per detected burst (plus split-out sub-bursts) |
| sky sources | 3,641 | distinct sources behind those rows |
| TNS-linked bursts | 4,539 | bursts tied to a known repeating source |
| known repeater sources | 83 | the positive class the models are graded on |
| one-off sources | 3,558 | seen once - unlabeled, not proven single |
| multi-burst events | 340 | events the catalog splits into sub-bursts |
| validation negatives | 754 | one-offs that only ever pick the threshold |
| test negatives | 752 | one-offs the model never saw, used for the false-alarm rate |
| test positives | 251 | repeater rows in test, from 16 sources |
| repeater rows | 1,282 | burst rows the catalog labels as known repeaters |
| train rows | 3,030 | rows in the fitting pool (2,185 sources) |
| validation rows | 1,012 | threshold-picking rows (729 sources) |
| test rows | 1,003 | held-out rows (727 sources) |
| catalog DOI | 10.11570/25.0066 | the catalog version every number here refers to |

Sources never move between the three slices - no source, no event and no catalog identifier appears
twice, so a high score cannot be borrowed from having seen the same sky object before.

## What the frozen rulebook locked down


## How a green gate still lied: the shared-threshold bug
The audit's most useful artifact is its own bug, published instead of quietly rewritten.

Two pieces of code swept false-alarm ceilings: the sweep script (`c3718d0` era) and the
Module 4 gate (`de0506f`). Both compared arm A against arm B by sorting arm B's scores
with arm A's threshold. For identical arms that is invisible; for a real pair it silently moves the
goalposts on one side of every comparison.

- **What was claimed:** at a `1%` false-alarm ceiling, morphology beat observational metadata with
  `p <= 0.004` - and the gate said green.
- **What caught it:** an audit that cross-checked the paired-ablation tables against each operating
  point's own counts. The marginals of the 2x2 tables (caught-by-A-only plus missed-by-both, versus
  caught-by-B-only plus missed-by-both) must add up to the same number of positives as the operating
  point they came from. `0/63` tables survived the corrected check; the pre-fix
  tables did not.
- **What is true now:** at `1%`, full beats morphology `p = 0.0039` and full beats
  observational `p = 0.0052`, while morphology-vs-observational is `p = 0.2100-1.0`
  (not significant). At 10% the seam verdict stands: `p <= 1e-4`.
- **Where it is recorded:** introduced at `fdc80d4`, fixed at `de0506f`, with the
  durable rule "paired-ablation marginals MUST equal the operating-point count" added to the audit's
  permanent record, and the corrected check re-run over all `63` row-level and
  `63` source-level tables.

The lesson is not "the gate was bad". The gate checked eleven things, all of them real, and every
one of them passed; none of them was the thing that was wrong. Marginal consistency between two
artifacts that were generated by the same buggy call was the only check that could see it, which is
why it is now a durable law instead of a fix.

## What the machine re-checks on every run
- `13` vendored files re-hashed against the source repo's `56`-entry
  `SHA256SUMS` (`.bin` score streams stay on the source disk; their names are still pinned).
- every metric, threshold, true-positive count and recall interval recomputed from the receipts, not
  read out of a summary field.
- `0` source/event/row/identifier overlap across train, validation and test.
- `10` bake-off cells, `50` Module 2 and `70
  Module 4 operating points, `126` paired-ablation tables.
- `0/63` marginal contradictions between ablation-table marginals and the
  operating points they claim to describe.
- `20` packet entries, `10` properties each, and the
  `top-20 per arm of test one-off sources by max source score; shared = in >=2 of the three top-20 lists` rule reproduced from the scores.
- the rulebook and the permanent record quoted here digested byte-for-byte against the snapshot.

## What this does not say
- No candidate above is a confirmed repeater. They are the list to point a telescope at first.
- No model here claims a physical mechanism; scores rank who to look at, not why a source repeats.
- Catalog labels are a moving target: the same source can flip from one-off to repeater the day a
  second burst is found, and the audit's numbers are a snapshot of
  `20251231`, not a standing truth.
- The engineering track lists every artifact, threshold and command this page was built from:
  [`docs/engineering/chime-frb-cat2-repeater-governance.md`](../engineering/chime-frb-cat2-repeater-governance.html).

---
*Built by `src/tools/chime_docs_gen.py` from `harness/vendor/chime_frb_cat2/` (source commit `f3e2af7`).
Regenerate: `python3 src/tools/chime_docs_gen.py --write`; verify: `--check`.*
