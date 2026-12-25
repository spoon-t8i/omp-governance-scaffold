# Did the RFI filter still work on data it had never seen? — Plain-English Report

*Plain-English track of this audit (12th-grade level). Sibling engineering track:
[`docs/engineering/commensal-pointing-rfi-generalization.md`](../engineering/commensal-pointing-rfi-generalization.html) ·
[Home](../index.html). Want the story of how the filter was built? Read the companion development
audit, [Can a telescope tell a real signal from its own interference?](commensal-pointing-rfi-ranker.html).*

:::important Where this work lives
The audit repository (`commensal-pointing-rfi-generalization`) exists **only on the author's disk** —
no GitHub page, no remote, nothing to click. It is identified by its commit, `0b00a27`, and the numbers
on this page are copied from a byte-for-byte snapshot of its receipts stored inside this website, so a
reader can re-check every figure without having the author's hard drive.
:::

## The one-paragraph version

A year of radio-astronomy clean-up work produced a small scoring rule that decides which blips in a
telescope recording are interference from Earth and which might be sky. The rule was built, tuned and
rated on one star system (TRAPPIST-1) in one radio band. This audit asks the only question that matters
for a filter like that: **does it still work when the world changes?** We froze the rule exactly as it
was, downloaded a completely different set of recordings — the Barnard's Star field, around
`7.5`–`7.7` GHz, `9 scans` of data, `4 pointings`, `632 MiB` (`662,703,468` bytes), not one file or byte in common with the
training material — and scored it blind. The rule caught `86.1%` of the planted sky-like signals
(safely inside a range of `85.7%`–`90.5%`) while throwing out `100%` of the planted interference that
follows the telescope as it moves. The obvious alternative — flag whatever is loudest — caught `0.0%`.
One honest gap: the new recordings turned out to be quiet, so there were `0 observed background RFI clusters`
to measure false alarms against, and we say so instead of going shopping for a noisier file.

## Why re-testing on unseen data was the real test

Radio interference is not universal. A transmitter that floods one frequency band, or an antenna that
rings in one direction, teaches a filter habits that may be useless somewhere else. In machine-learning
language the new data is **out-of-distribution**: same instrument family, different sky position,
different frequencies, different scheduling. A filter that only memorised the quirks of its training
data looks brilliant right up to the moment it meets something else.

So the rule was **frozen** first: the five weights, the two decision cut-offs and the arithmetic used to
standardise the inputs were written into a single contract file whose fingerprint, `4189d37...`, is
recorded on disk. Nothing in the second half of the audit was allowed to change that file — not a
threshold, not a decimal place. Then came recordings the contract had never touched: GUPPI observations
from the Barnard's Star field, one subband near 7.5 GHz, gathered by metadata only (target, band,
pointing variety, file size) with the actual signal content deliberately unexamined, so the choice of
data could not quietly be nudged in the filter's favour.

Two ingredients made the unseen set worth having. First, the telescope was pointed at four different
places around that field, separated by between `4.5454` and `12.8548` degrees on the sky. Second, the
planted test signals came in two flavours. **Sky-localized** bursts appear at the same sky position in
several recordings taken at different pointings — real astronomy behaves that way. **Slew-persistent
RFI** stays glued to the same spot in the instrument as the telescope moves, sweeping across the sky —
human electronics behave that way. Telling those two apart requires knowing where the telescope was
pointing, which is exactly the information a brightness-only filter does not use.

## What the numbers say

| What we planted | Brightness-only filter | The frozen pointing-aware rule |
|---|---|---|
| Sky-like signals found | `0.0%` | `86.1%` |
| Confidence range (95%) | — | `85.7%`–`90.5%` |
| Slew-persistent interference rejected | `100%` | `100%` |
| Ranking score, sky vs interference (1 = perfect) | `0.492` | `1.000` |

The percentages come from `216 localized` and `216 persistent` planted signals, all added to the
held-out portion of the data only, after the rule was locked. The confidence range is
**scan-clustered**: rather than pretending each of the 13,108 frequency channels is an independent
experiment, the resampling moves whole recordings (`10,000` redraws), because channels inside one
recording share the same weather, the same receiver, the same interference. Ignoring that would have
made the range look far tighter — and far more confident — than the evidence supports.

The brightness-only score of `0.492` is worth pausing on. It sits essentially at coin-flip territory
for separating sky signals from interference: loudness carries no useful information about which is
which. The pointing-aware rule's `1.000` means it never once ranked a planted piece of interference
above a planted sky signal.

## The result we did not manufacture: no false-alarm rate

A filter's other half is how often it cries wolf on genuine data. To measure that, you need real
background interference in the new recordings that the filter did not flag. There were
`0 observed background RFI clusters` in this slice — the Barnard's Star field, in this subband, on these
recordings, was quiet at the strictness the contract demanded.

That makes the real-world false-alarm rate **undefined** (the receipt records it as `null`), and the
temptation was obvious: pick a busier file, loosen the trigger, wait until a few background blips
appear, and print a flattering number. We did none of that. The honest reading is that this audit
proves the rule's *ear* — it hears sky-like structure and refuses interference — on data it never saw,
and leaves the *false-alarm* question open, in writing, with the fingerprint of the quiet data attached.
The development audit still carries the noise-restricted false-alarm rate measured on the original
S-band material: 0.00001667 per quiet channel.

## Deliberately breaking it, on purpose

A test suite that always passes proves nothing, so six sabotage experiments were run against the frozen
pipeline. Four matter for a reader without a statistics background:

- Erasing the pointing coordinates made rejection of slew-persistent interference collapse from
  `1.000 -> 0.139`. That is the proof the rule genuinely reads sky geometry: take the geometry away and
  the result falls apart rather than merely getting slightly worse.
- Multiplying the planted interference by `x8` in power made the brightness-only ranking score plunge
  (`0.49 -> 0.00`) while the pointing-aware rule held rejection at `1.000`. Turning the interference up
  does not fool a filter that is not listening for volume.
- Nudging one frozen number by the tiniest amount, and planting test signals in the tuning portion of
  the data instead of the held-out portion, both stopped the pipeline with a failure instead of
  reporting a result.

The two remaining experiments tamper with the sealed records themselves — one byte of a fingerprinted
file, or one decimal of the contract — and both are detected by hash checks. On the audit's own side,
`26/26` SHA-256 fingerprints verify, and running the whole evaluation twice produced byte-identical
receipts, so the numbers above are not a lucky draw.

## How this page stays honest

| Claim on this page | Where it is checked |
|---|---|
| Every numeral | recomputed from the vendored receipt files at every docs build |
| The frozen rule matches the development audit | contract fingerprint cross-bound to the execution receipts |
| No personal file paths | central leak scrubber over all published text |
| Snapshot is stale or edited | hash-pin check fails the build, telling you to re-sync from source |

:::note Glossary
- **Out-of-distribution** — test data drawn from a different situation than the training data (here:
  different sky field, different frequency band, different scheduling).
- **Frozen contract** — the tuned weights, cut-offs and preprocessing arithmetic sealed in one file and
  identified by fingerprint, so later results cannot be quietly re-tuned into existence.
- **Scan-clustered confidence interval** — an uncertainty range computed by resampling whole
  recordings, not individual channels, so correlated measurements are not counted twice.
- **Slew-persistent RFI** — interference that stays fixed in the instrument's own coordinates, so it
  sweeps across the sky as the telescope slews between pointings.
- **Null FAR / undefined false-alarm rate** — the honest answer when the test data contains no real
  background interference to be fooled by: report nothing rather than invent an opportunity.
- **Pointing-aware** — a method that uses where the telescope was pointed, not just how strong a blip
  was.
:::

*Served from a vendored snapshot of a local-only repository (commit `0b00a27`, development contract
fingerprint `4189d37`, development audit at `abfa555`). Companion development audit:
[plain-English](commensal-pointing-rfi-ranker.html) ·
[engineering](../engineering/commensal-pointing-rfi-ranker.html).*
