# One Telescope, Two Kinds of Flicker: Telling an Alien Signal From Our Own Radio Noise

*Plain-English track (12th-grade). The full technical report is
[here](../engineering/commensal-pointing-rfi-ranker.html) — switch between them any time ·
[Home](../index.html).*
*(source of that track: `docs/engineering/commensal-pointing-rfi-ranker.md`)*

**Source status: local-only.** This audit lives in a git repository with **no git remote** and no
GitHub page, so there is no public repository link to click and none is invented here. Its frozen
source line is commit `abfa555405bf33f8aa8fee9fca1ff9311f975b15`, the radio data it analysed is
pinned by content digest `cb5a20743029`, and every number on both pages was copied out of that
repository's own machine-readable receipts and re-checked against byte-identical copies vendored
inside this website's own tree. Nothing below was typed from memory.

## The question

Radio telescopes are expensive, so most of the time they are pointed at something a scientist
already wants: a pulsar, a molecule, a galaxy. While the dish is busy with that, engineers let other
experiments record the same voltage stream at the same time. That free-riding is called
**commensal** observing — one telescope dish, several instruments listening at once, nobody paying
extra telescope time.

Here the commensal instrument was a wide radio receiver that chops its band into 512 channels and
writes a "waterfall" picture: time down the page, frequency across it. People hunt for
technosignatures (alien transmitters) in exactly those pictures. And that is where the trap is:

> **The thing you are looking for and the thing you are trying to throw away look almost identical.**

A short, bright burst in a handful of channels — that is the candidate alien signal. And also that
is exactly what an airport radar, a drone link, a phone tower, a microwave door opening in the
control room does. Interference from Earth is called **RFI** (radio-frequency interference), and it
is not rare: the audit's hit catalogue records `17546` bright pixel-rows in these recordings, of
which `13086` are genuine interference hits and `54` channels carry planted test signals at all.

So the question is not "can a model spot a bright blob?" It is:

> **Can a ranker tell "brief and in one place on the sky" from "brief and everywhere" — without
> being told which recordings are interference?**

## Why brightness alone is a dead end

The obvious detector is: measure each candidate's peak brightness, rank by it, keep the top of the
list. That is the **SNR-only** baseline (SNR = signal-to-noise ratio). It is honest work, it is what
older searches did, and on this data it is worthless.

Score a detector with **ROC-AUC** — read it as *"pick one real signal and one piece of junk at
random; what is the chance the detector ranks the real one higher?"* 1.0 is perfect, 0.5 is a coin
flip. The brightness-only baseline scored `0.495763`. That is not "almost bad"; that is a coin flip,
and slightly *under* it. Ranking by brightness on this data is indistinguishable from throwing dice.

Why? Because the strongest things in these recordings are human-made, and they arrive again and
again. A burst that shows up in the same channel, in every pointing of the dish, is almost certainly
a wire, a switching supply, a radar — not an interstellar transmitter.

## The fix: remember where the telescope was pointing

A radio dish's aim is written as two sky coordinates, **RA/Dec** (right ascension and declination) —
the sky's longitude and latitude. This dataset contains five recordings, and their recorded aim
falls into **three** genuinely different directions:

| Aim | Sky position | Recordings |
|---|---|---|
| P0 | RA 324.2744°, Dec 0.7382° | 1 |
| P1 | RA 346.6099°, Dec −5.0521° | 2 |
| P2 | RA 347.6149°, Dec −5.5551° | 2 |

P1 and P2 are only `1.119999` degrees apart — about two full Moons on the sky, which for a 100-metre
dish at this wavelength is *nearly, but not quite, the same patch of sky*. That near-miss is the
whole ballgame, and it is why the ranker gets an explicit "how far apart are the pointings that saw
this?" input rather than a sloppy "same beam? yes/no".

The ranker has only four inputs, and none of them is a label:

* how bright the peak is,
* **how many different pointings saw it** ← the new ingredient,
* how spread out on the sky it is,
* what fraction of its appearances came from recordings whose filename ends in `_OFF`.

That last one needs a confession, and so does the next paragraph.

![Where the telescope pointed, and what flickered there: a signal that stays put in the sky shows up in all three pointings, while interference that follows the beam is our own making](../assets/pilots/fig1_pointing_slew_hits.png)

## Two honest confessions before any results

**One: there is no ON/OFF here in the way a pulsar search has one.** Real pulsar work alternates the
dish between the star and an empty patch of sky ("ON" and "OFF"), then subtracts: anything left in
both is interference. A commensal piggyback on a 100-metre single-beam instrument gets no such
cadence — it records whatever the dish happens to be looking at, and nobody scheduled empty sky for
its benefit. Two of our five files happen to have `_OFF` in their filenames, but that suffix was a
recording-annotation detail of the archive, not a guaranteed interference reference. So this ranker
is **not** allowed to lean on it as a truth: the `_OFF` scans enter only through the coordinates in
their headers, and the audit's own gate (`off_suffix_scans_used_as_coordinates_only`) fails if they
ever leak in as labels. The pointing idea is supposed to *replace* the ON/OFF cadence, not borrow it
secretly.

**Two: the telescope's own header stores one coordinate in a weird way.** The declination field
(`src_dej`) is *packed*: `-53318.36` does not mean −53318 degrees, it means −5 degrees 33 arcminutes
18.36 arcseconds, i.e. about −5.5551°. Read that field naively and you get nonsense; the audit
decodes it explicitly and records the quirk in a gate rather than hiding it.

## Locking the mistake rate before scoring anything

**FAR** = false-alarm rate: how often the detector cries wolf on junk. Without locking it, any
detector can look brilliant by simply flagging more things.

So the line between "nothing" and "candidate" was frozen on *tuning* data the model had already
studied, before held-out data was ever touched. The tuning set has `49` junk candidates and the
target FAR is `0.01`, which is a sub-unit budget: the recorded rule is
`k = floor(target_val_far * N_val_negatives)` and with `49` junk items that allowance is **zero**
mis-cries, so the cut is pushed just past the brightest junk item. Measured tuning FAR: `0.0` for
both detectors (one junk item would be worth `0.020408`, so `0.0` really is zero). The brightness
detector's frozen cut is `9.84618`; the pointing-aware ranker's is `-1.064843` — different units,
same discipline, and held-out junk flagging is capped at `0.02`.

## What happened on data nobody tuned on

Held-out test set: 63 candidates — 4 planted real-sky signals, 4 planted *everywhere* signals, 55
pieces of genuine recorded interference. Neither detector flagged more junk than the other.

| Same mistake rate, held-out data | Brightness only | Pointing-aware |
|---|---|---|
| ROC-AUC, any real signal vs any junk | `0.495763` | `0.970339` |
| ROC-AUC vs **real** interference only | `0.509091` | `0.968182` |
| "brief in one place" vs "brief everywhere" | `0.3125` | `1.0` |
| Junk flagged (FAR) | `0.016949` | `0.016949` |
| Planted real signals kept | `0.0` | `0.25` |

Read the `0.3125` row carefully, because it is the most useful number on this page. The brightness
detector ranks "bursts that happen **everywhere**" *above* "bursts that happen in one place on the
sky" 69% of the time. Exactly backwards: everywhere is the interference signature. The pointing-aware
ranker gets that comparison perfect (`1.0`) — every one-place burst outranks every everywhere burst.

And notice the honest number: the pointing-aware retention on the held-out split is `0.25`, while
the brightness detector's is `0.0`. The audit plants `4` sky-localised signals in the test split,
`8` in the tuning split and `15` in the training split, so "held out" means four signals — that is a
proof of existence, not an estimate. On the *pooled* record across splits the same cut retains
`0.75` for the pointing-aware ranker and `0.0` for brightness. Both numbers are printed as recorded;
they are not averaged into something prettier, and the engineering page lists them side by side.

![The two rankers scored on channels nobody tuned on, both held to the same tiny mistake rate: the pointing-aware one keeps one of the four planted sky-fixed signals, the brightness-only one keeps none](../assets/pilots/fig2_ranker_bakeoff.png)

## "Maybe you invented the pointing feature to win" — the sabotage tests

A result you cannot break is a result you should not trust. Four attacks were run on purpose, in
scratch copies, never on the certified data:

* **Erase the coordinates.** Give all five recordings the same sky position, so "how many pointings
  saw this" is the same number for everything. The pointing ranker collapsed *exactly* onto the
  brightness baseline: `0.4958` AUC, the same `0.3125` backwards score, `0.0` retention. The gate
  exited non-zero. Erase the one idea and the whole advantage vanishes.
* **Shuffle the coordinates by a recorded random permutation** (`[2, 0, 4, 1, 3]`). The five
  recordings get re-binned into three different aim-groups, and the ranker still separates
  "one place" from "everywhere" at `0.8125` with AUC `0.9322033898305084` and zero junk flagged —
  but its retention falls to `0.0`, four gates fail and the run exits non-zero. Scrambling aim costs
  the ranker its ability to *keep* the planted signals, even when the raw separation partly survives
  (five coordinates still fall into three clumps).
* **Rename the aim, keep the geometry.** Swap P1's and P2's labels but leave the numbers alone: the
  ranking is bit-for-bit unchanged. The ranker is reading *geometry*, not memorising a label.
* **Zero the pointing penalty by hand.** Set the "everywhere is bad" weight to exactly `0.0` and
  leave every other weight alone. The ranker again became the brightness baseline (`0.495763`,
  retention `0.0`), and the gate failed.
* **Blow the everywhere-interference up to absurd brightness** (requested peak significance
  `1600.0`–`3600.0`, against the ordinary `100.0` hit threshold) and make it appear in all three
  aim-groups. Now brightness ranking stops being useless — `0.936441` — because absurd brightness
  genuinely *is* informative; the pointing ranker still scores `1.0` on the everywhere-vs-one-place
  comparison with the same junk flagging `0.016949`, and the gate still exits non-zero, because that
  injection is not the sky this archive recorded.

For scale, the ranker's own frozen weights are: brightness `+0.945441`, **number of pointings
`−1.828239`**, sky spread `−0.709839`, `_OFF` fraction `−0.867706` (plus intercept `−4.652656`).
The interference-suppressing term is the biggest weight in the model, and the sabotage above removes
exactly that term.

A fifth sabotage attacks the *audit* rather than the model: flip one byte inside a 350 MB recording,
and the pin gate blames that file by name and exits non-zero; put a perfectly blank grey PNG where a
result figure belongs, or edit a figure's fingerprint in the manifest, and the figure gate fails the
same way. All were restored afterwards and pass again.

![The sabotage test: wipe out the sky coordinates and the pointing-aware ranker collapses onto brightness-only performance, while a harmless relabel of the same numbers changes nothing](../assets/pilots/fig3_radec_scramble_ablation.png)

## How the noise floor is measured

Nothing here is "3 sigma over the average", because radio data has spikes and averages chase spikes.
Instead each of the 512 frequency channels gets its own **MAD** (median absolute deviation, times
1.4826 to put it on the same scale as a standard deviation): the middle of the distribution, robust
to the very spikes we are hunting. A pixel counts as a hit when it exceeds `100.0` times its own
channel's MAD-scale — a deliberately absurd threshold, chosen so the ranker is graded on gross
structure rather than on a coin-flip tail. From that rule, `54` planted signals were injected into `54` distinct channels across `5`
recordings, and `17546` hit-rows were catalogued, of which `13086` are real interference hits.

## Provenance, so you do not have to trust us

* 5 recordings, `1751123900` bytes of filterbank data — **1.631 GiB** — fetched anonymously
  (no cookies, no tokens, no API keys) from the Breakthrough Listen open data archive, each with a
  recorded SHA-256 and HTTP 200.
* Computed on 2 × NVIDIA GeForce RTX 5060 Ti, driver 620.85.02, with `CUDA_VISIBLE_DEVICES`
  deliberately unset before the probe.
* 30 content pins verified by `sha256sum -c` (30 lines OK, zero mismatches); the split definition
  rebuilds byte-identically from source with the clock turned off, so results do not depend on when
  the audit was run.
* Random seeds fixed (42), thresholds calibrated only on tuning data, held-out data touched once.
* Leak control: 32 project files scanned, **0** hits for personal paths or agent state; the same
  three patterns are planted in a decoy file and the scanner must find them.

## Limits, stated plainly

* The held-out retention number rests on **4** planted signals. It is a proof of existence, not an
  estimate you can bank.
* The recorded pointings are `1.119999°`, `23.049066°` and `24.142446°` apart, so the closest pair
  is close-but-not-identical: "the same channel in two pointings" is a weaker persistence test than
  two truly identical beams would give.
* One injected class ("everywhere" bursts) is a model of interference, not interference itself; the
  55 real interference items are the honest test, and the ranker scores `0.968182` against them.
* The `_OFF` filenames carry real information the model *could* abuse; the audit constrains them to
  coordinates only and gates on it, which is containment, not a proof of impossibility.
* The download receipt's `total_bytes` field reads `2101348672`, one scan-length more than the five
  pinned recordings sum to; the arithmetic is published as-is rather than quietly corrected.
* **Local-only.** No public repository exists for this audit; it is cited by content digest, and the
  engineering page names the re-pin command that regenerates every vendored copy from a local
  checkout.

## Words, in plain English

* **Commensal** — a second experiment riding on someone else's telescope time, recording the same
  signal stream for free.
* **RA/Dec** — sky longitude/latitude in degrees; a dish's aim written as two numbers.
* **FAR** — false-alarm rate: the fraction of junk wrongly called a candidate.
* **ROC-AUC** — the chance a detector ranks a real signal above a piece of junk; 0.5 = coin flip.
* **MAD** — median absolute deviation: a spike-proof stand-in for standard deviation; here ×1.4826
  per channel as the noise scale.
* **Retention** — the fraction of planted real signals that survive the frozen cut.
* **RFI** — radio-frequency interference: human-made signals masquerading as candidates.
