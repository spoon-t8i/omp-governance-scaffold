# Did a governance scaffold keep a pulsar model honest? — Plain-English Report

*Plain-English track of this audit (12th-grade level). Sibling engineering track:
[`docs/engineering/htru2-pulsar-governance.md`](../engineering/htru2-pulsar-governance.html) ·
[Home](../index.html).*

:::important Where this work lives
The audit repository (`htru2-pulsar-governance-audit`) exists **only on the author's disk** — no GitHub page, no
remote, nothing to click. It is identified by its commit `261b995`, and every number below is copied
from a byte-for-byte snapshot of its receipts stored inside this website
(`harness/vendor/htru2/`, 26 files). That is what makes "check it yourself"
possible without the author's hard drive.
:::

## The one-paragraph version

Radio telescopes record far more human interference than sky, and a machine-learning filter decides
which blips deserve a human's attention. This audit took a public pulsar dataset —
17,898 recorded signals, 9 measurements each, of which
1,639 (9.1574%) are real pulsars — and asked a governance question
rather than a science question: *if we try to cheat, do the gates actually notice?*
12 model runs were configured —
4 algorithms × 3 bundles of measurements, with
1 of those combinations declared "not applicable" by the rules in advance —
all judged at one strictness level decided **before** the test data was touched. The strictness level is
the same number in every scored run — 33 out of 3,252 clean
signals get waved through (`33/3252` = 0.01014760147601476) — which is what
makes the 11 scored runs comparable. The best model —
0.8689 (full/A2) — kept that share of the real pulsars;
the physics baseline kept 0.8293. Then the audit broke its own pipeline on
purpose, 6 different ways, and every break was caught by name. That last part is the product.

## What was actually measured

| thing | number |
| --- | --- |
| recorded signals | 17,898 rows × 9 columns |
| the table file itself | 1,730,114 bytes, fingerprint `b13b4d8929e9` |
| real pulsars in them | 1,639, 9.1574% of the table |
| measurements per signal | 8 + 1 yes/no answer |
| corrupt or missing values | 0 |
| identical rows smuggled between the training and exam sets | 0 |

The table was cut into 3 parts — 10,738 rows to learn on,
3,580 to set the strictness level, and 3,580 held back for the
exam only (328 real pulsars in the exam). Each part holds almost exactly the
same share of pulsars; the biggest imbalance anywhere is 0.000046. The exam set is
identified by its fingerprint `14afbdbac2cb`, so a reader can prove the model
was scored on the rows it claims.

## The trick that makes the comparison fair

A model can always "find" more pulsars by waving its arms and calling everything a pulsar. So the
audit fixed the price of being wrong first: the threshold is the score that lets exactly
33 of 3,252 clean signals through
(`33/3252` = 0.01014760147601476), chosen on the validation part only, and then used unchanged on the exam.
Every one of the 11 scored runs lands on exactly the same count — a lock you can
check to the last decimal, not a rounded "about 1%".

:::warning The gotcha that nearly made this dishonest
The rule is written as a count with a small tolerance for tied scores, not as "the percentage must
equal 0.01". Read the honest way, 33 out of 3,252 *is* the rule
being followed. Read it as a float comparison, the same run fails. The audit records which reading
each number came from, and its gate re-counts the signals instead of trusting the percentage printed
in the log.
:::

## What the models found

- Best: 0.8689 (full/A2) of real pulsars kept.
- Physics baseline (1 statistic, chosen before the run): 0.8293.
  (The same statistic runs on both feature bundles and scores identically — the extra columns in
  `profile` add nothing it did not already carry.)
- Worst: 0.0091 (dmsnr/A2) — measurements of how
  spread-out the noise is, on their own, find almost nothing once false alarms are capped: it kept
  0.9146% of the real pulsars.

The honest summary: the sharp information lives in the *shape* of each signal, not in how noisy its
background looks. Under the rules, a "no difference" result would have been just as valid as this one
— the gates grade honesty, not ambition.

## Turning the dial down: 7 stricter filters

Module 2 used one filter, set so that 33 of 3,252 noise signals slip
through. Module 4 swept 7 levels instead, from tolerating 0.1% of the noise to
tolerating 10%, and each level's allowance is a whole number of noise signals:
`k_max = floor(α × 3,252)`, which gives 3, 8, 16, 32, 65, 162, 325. You cannot be allowed 3.25
false alarms; you can be allowed 3, and this audit refuses to round up. The grid is
11 feature/learner combinations × 7 ceilings = 77
published operating points, and 7 of them land *under* their own allowance.

| filter | noise allowed | physics filter | best shape model | noise-only statistic |
| --- | --- | --- | --- | --- |
| 0.1% | 3 | 0.6524 | 0.6311 | 0.0030 |
| 1% | 32 | 0.8293 | 0.8689 | 0.0091 |
| 10% | 325 | 0.8902 | 0.9329 | 0.7713 |

Read the last column against the middle one. At the strictest filter the noise-only statistic keeps
0.0030 of the real pulsars while the best shape model keeps 0.6311;
loosen all the way to 10% and the two close to 0.7713 and
0.9329. The noise-only statistic only looks like it works once you accept a lot of false
alarms.

And one honest surprise at the strict end: at the 0.1% filter the full feature bundle and the
folded-profile bundle disagree 56 vs 1 — 56 pulsars the full bundle catches that
the folded-profile bundle misses, 1 the other way (p = 8.0e-16) — the extra
dispersion information rescues signals the folded profiles drop.
Loosen to 10% and the same comparison is 9 vs 3
(p = 1.5e-01), which is not significant. So the audit calls it a tight-ceiling effect
rather than a permanent law, and says so in the same receipt that reports the win.

:::important What this does *not* say about real pulsar searches (verbatim from the sweep receipt)
> HTRU2 pulse-profile features are already folded/dedispersed at the candidate's trial DM; this audit measures feature dominance within the 8 derived HTRU2 features, not the physical irrelevance of dispersion in raw pulsar search.
:::

## Breaking it on purpose

A score is only trustworthy if a cheater gets caught. 6 deliberate breaks were built, and each
had to fail with its own named error — a generic "it crashed" does not count:

1. **Shuffled answers.** The training answers were scrambled at random, 10 independent times.
   A pipeline that memorises labels would keep finding the (now meaningless) pattern. The model that
   keeps 0.8689 of real pulsars on real answers averages
   0.5798 once they are shuffled — random-guessing territory. Caught.
2. **Re-tuning on the exam.** Moving the threshold using exam data changed it in
   11/11 runs and exited with `THRESHOLD-DRIFT`. Caught.
3. **Injecting the answer as a feature.** Adding a column built from the correct answers pushed the
   test score to a perfect 1.0000 — and the schema check rejected it with
   `FEATURE-LEAKAGE`. A perfect score is exactly what a broken experiment looks like.
4. The 3 breaks caught in the earlier module (a tampered fingerprint, a leaky split, a `NaN`
   in the schema) failed the same way, each with its own error name, in the same run.

:::important Why a caught cheat is worth more than a good score
Nothing on this page claims the best model is deployable. What it claims is narrower and checkable:
a pipeline whose failure modes were rehearsed, and receipts that let anyone re-count the numbers.
:::

## What this does not claim

- It is not a claim about pulsars, or about this dataset's suitability for deployment.
- Only the preflight, the one bake-off and the Module 4 false-alarm sweep are published here; the rest of the audit's design exists
  as pre-registration text, and no gates were re-run for this page.
- The audit repository has no remote. If the author's disk dies, only the snapshot inside this
  website survives — which is the reason the snapshot is 26 files and
  44 fingerprints rather than a summary.

## How this page stays honest

| mechanism | what it catches |
| --- | --- |
| vendored snapshot + fingerprints | a number here that the receipts do not print |
| re-counting the lock from the raw scores | a rounded or copied percentage |
| the 6 vendored sabotage runs (`M7`-`M9` are quoted from the runner ledger) | a gate that reports success when the science is wrong |
| `--check` on the page generator | an edited page whose receipts moved underneath it |

## Glossary

- **Threshold / strictness level** — the score a blip must beat to be called a candidate.
- **False-alarm rate** — how often clean signals get wrongly waved through.
- **Recall** — the share of real pulsars that survive the threshold.
- **Validation set** — data used only for setting knobs, never for the final grade.
- **Negative control** — an experiment sabotaged on purpose, which must fail.
- **Fingerprint (SHA-256)** — a file's unique summary, so any edit is visible.

---
*Served from a vendored snapshot of a local-only repository (commit `261b995`).
Engineering sibling: [`docs/engineering/htru2-pulsar-governance.md`](../engineering/htru2-pulsar-governance.html).*
