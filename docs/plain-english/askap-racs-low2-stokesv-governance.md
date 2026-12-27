# Can a hunt for twisting radio waves find a hidden dead star? - Plain-English Report
*Plain-English (12th-grade) track. Sibling engineering track:*
[`docs/engineering/askap-racs-low2-stokesv-governance.md`](../engineering/askap-racs-low2-stokesv-governance.html) · [Home](../index.html).*

:::important Where this work lives
The audit repository (`askap-racs-low2-stokesv-audit`) exists **only on the author's disk** - no GitHub
page, no remote. It is identified by its commit `60a4758`, and every number below is recomputed
from a byte-for-byte snapshot of its receipts stored inside this website (`harness/vendor/askap_racs_low2/`,
`12` files, `775` SHA-256 pins against the source repo's own
`SHA256SUMS` manifest). Nothing here was typed from a summary.
:::

## Act one: the hunt
Radio waves can twist as they travel - left or right, like a corkscrew. Astronomers call the two
twist directions *circular polarization* (technically: Stokes V). Some dead stars called *pulsars* -
city-sized stellar corpses spinning many times a second - send out radio signals with this kind of twist.
The telescope survey (ASKAP, in Australia) recorded `221 × 55` rows in its catalog `AS110.racs_low2_v_v01`:
one row per candidate radio source, fifty-five measured properties each, `221` in total.
The rulebook was written and sealed *before* the results were looked at. It split the sky into three
disjoint sets - `133/44/44` rows (train / validation / test) - so the best sources are `10,262.6"`
apart from any source in another set, with `0` overlap. That way, practice data can never leak into the
final exam.
One honest limit: the survey's full companion catalogue of paired total-intensity data
(`AS110.racs_low2_v02`, `5,324,477` rows) was never downloaded here, so the
instrument-leakage checks - the `LEAK_ABS` and `LEAK_FRAC` floors and the veto for candidates
beside a bright total-intensity neighbour - stand in as a bounded substitute, not a complete
account of how much signal bleeds between the twist channels.
One control deserves explaining. To prove a detection is real and not a lucky coordinate coincidence,
the team deliberately *shifted* the search positions far away - a shift `300×` larger than the biggest
matching circle used on real data - and recounted. The fake shift almost never produced matches
(`k_max = 1` allowed by the sealed ceiling rule), so a match on real data means something.
## Act two: a sign bug and a `102.4σ` mystery
A signal-to-noise ratio says how loud a signal is compared to the hiss of the receiver. It can be
written with or without a sign: a left-twisting signal scores negative. The original pipeline computed
its "loud enough" cutoff from the *signed* numbers - which silently threw away half the sky, every
left-twisting source. The fix (documented as a pre-registered amendment, train-split data only:
retired `28.389` absolute cut `33.067`) re-derived the cutoff from absolute strength.
After the fix, one source dominated: `RACS_1110+43`, a left-twisting signal at `102.4σ` -
so far above the noise that pure chance is off the table. It became the audit's
`N1-CLAIM-BEARING-LEAD`. A sabotage-proofing check swept `36` variations of every decision (thresholds,
multipliers, error ceilings) and the lead survived in every one that mattered -
verdict `SOLE-TEST-LEAD-STABLE`: exactly one test-split lead, and it stays put. A live database novelty check
(has anyone published this object before?) came back `TAP-UNRESOLVED` - the remote query service was
unreachable, so the audit refused to guess and simply recorded the gap - because a failed
observation is not a negative observation.
![Every source the survey detected in circular polarisation: how significant the detection looks under the sign-bearing convention along the bottom, how strongly circularly polarised the source is up the side. The starred lead is a loud left-handed signal: the retired signed cut discarded it, the amended absolute cut keeps it](../assets/askap/stokesv_snr_polarization.png)

## Act three: the star that walked away
A pulsar sits billions of light-years away and does not visibly move. A nearby star does: *proper
motion* is how fast a star drifts across our sky over the years. The Gaia star-mapping satellite
measures it precisely, and Gaia source `778947608243864320` (`WX UMa`, a nearby flare star) was almost exactly under the mystery signal:
moving `4.44"` every year, about `4.9 pc` away (`~16 light-years`)
The survey's search circles are frozen at the telescope's scan moment (`2022.2`). Propagating that
star to the scan epoch moved it from `27.834"` away to `2.292"` - well inside the `3.0"` circle.
A fast, nearby flare star had walked into - then out of - the search circle. Under the sealed
veto rule (`PM-MATCHED-STELLAR`) the candidate was **retired as a pulsar lead after a
high-confidence star-motion match to `WX UMa`** - retired by the position check, not filmed
emitting the signal. The whole arc stays in order: `0` leads while the sign bug hid
left-twisting sources, `1` lead once the fix brought them back, `0` again once the star-motion
check retired it. Final honest count: **0 new pulsars**.

![How far the radio tile sits from the Gaia star as the sky moves: far outside the locked match circle at the Gaia reference epoch, inside it at the survey scan moment, and outside again by the survey midpoint and the survey end - the match is a coordinate accident that exists only at one epoch](../assets/askap/wx_uma_epoch_separation.png)

:::important Where the evidence stops
Lining up `2.292"` from a small, nearby, radio-active red dwarf about
`4.9 pc` away (`~16 light-years`) is strong supporting evidence that the
star is the source. But two positions matching in the sky does not by itself prove which
object emitted the signal: a full attribution would also weigh the measurement error circles,
how many Gaia stars crowd that patch of sky, and the odds of a pure coincidence - a number
this audit deliberately did not invent.
:::

## How the safety checks were tested
A green check is only worth something if it actually turns red on a mistake. The audit broke its own
pipeline on purpose `13` times (sabotage mutants: swapped data, deleted controls, tampered pins) and
each gate caught its mutant - `13/13` - while staying green on the clean copy. Cross-module
consistency re-ran `16/16` agreements between Modules 1-6 with zero contradictions, and the
website you are reading is rebuilt from the pinned receipts, not from notes.

## Bottom line
No new pulsars were found (`0`), and that is the honest, well-defended answer: a rulebook frozen in
advance, a published fix for a bug that hid half the sky, one dramatic candidate retired after a
star-motion match to a nearby star, and checks proven to catch sabotage.

:::tip Check it yourself
```bash
python3 src/tools/askap_vendor.py --verify-vendor
python3 src/tools/askap_docs_gen.py --facts
bash harness/docs_gate.sh
```
:::
