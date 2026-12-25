# SETI Broadband & Pulse-Train Bake-Off: Making An AI Admit Its Own Mistakes

*Plain-English track (12th-grade). The full technical report is
[here](../engineering/seti-broadband-far-bakeoff.html) — switch between them any time ·
[Home](../index.html).*

**Source status: local-only.** This audit lives in a git repository with **no GitHub remote**, so
there is no public repository link to click. Its frozen source line is commit
`67f23961e516b1924ecf1d9419e47c42ca2c15d8`, and every number on both pages was copied out of that
repository's own machine-readable receipts and re-checked against the copies vendored in this site's
tree — nothing here was typed from memory.

## The Question

Most searches for alien radio signals are *narrowband*: they scan for energy stuck in one extremely
thin radio channel, the way a broadcast station sits on one frequency. That is a sensible place to
look, and it has found nothing. But two families of signals slip straight through that net:

* a **short dispersed burst** — a millisecond flash that smears across many channels at once,
  because plasma between us and the source makes low frequencies arrive a moment later than high
  ones (that smearing amount is the **dispersion measure**, or **DM**);
* a **broadband pulse train** — a repeating sequence of such flashes, like a lighthouse.

A conventional narrowband search is blind to both. So the question of this audit was not "can a
neural network spot interesting-looking pictures?" — it was "**can a network beat the classical
detector at finding these signals, while promising the same low mistake rate?**"

## Why Locking The False-Alarm Rate Keeps The AI Honest

**FAR** = false-alarm rate: how often the detector cries wolf on pure noise. Here, 0.1% means 1 wolf
cry per 1,000 quiet tiles.

A detector has two knobs: how good it is at telling signal from noise, and where it draws the line
between "nothing" and "detection". Push the line down and it finds everything — including noise.
That
is how a lazy detector fakes brilliance. So we locked the line **first, on tuning data the model had
already studied** (calibration set: `1,200` planted signals per class, scored `0.943889` before
the line was frozen), froze it, and only
then let it loose on test data it had never touched. The line was frozen at a frozen probability of
`0.589175` for the network and a SNR threshold of `59.064533` for the classical detector — a *logit*
is just the raw un-squashed score before it gets turned into a probability.

## The Data

Two radio snapshots of the sky toward the TRAPPIST-1 system, `59.77162820266666` s each, taken by
a 100-metre-class
radio telescope as part of a public Breakthrough Listen program, downloaded anonymously: one pointed
at the star, one pointed just off it as a reference. (`700,449,564`
bytes: `350,224,778` on-source, `350,224,786` off-source, `http_status` `200` each) and pinned by `20 SHA-256 lines` before anything ran, digitised every
0.0003495253 s across 512 channels 0.3662109375 MHz wide. The
file names carry only the scan identifiers `57807_75725` (on-source) and `57807_75805`
(off-source) — no person's name anywhere.

Those bytes — `26.09` % of the download budget declared before the work started — were cut into
`21,376` little pictures ("tiles") of 128 time steps by 64 channels, taken from `2,672` raw time
blocks, then divided by real **time**: 14,600 for training, 3,128 for tuning, 3,128 for testing,
with a
gap of `32 blocks` (**1.431656** s) between the piles so that no tile — or its immediate neighbour
in time — can sit in two piles at once.

## What We Fed The Detector

Real sky, plus synthetic signals planted by hand at known strengths (signal-to-noise 4 to 15):

| code | signal | what a classical narrowband search sees |
|---|---|---|
| **A** | narrowband drifting tone | its bread and butter — the control arm |
| **B** | short broadband dispersed burst (DM 40-400) | nothing |
| **C** | broadband periodic pulse train (DM 20-120) | nothing |
| **Z** | zero-DM interference (**RFI**: terrestrial, no plasma delay) | its favourite toy |

![Signal zoo: real quiet tiles against planted A/B/C/Z signals](../assets/pilots/fig1_signal_zoo_waterfalls.png)

**Figure 1 — the signal zoo.** Each row is a 0.044739 s by 23.4375 MHz tile; time runs left to
right,
frequency bottom to top. Row 1: a real, empty sky tile. Rows 2-4: planted tone, burst, pulse train —
note the burst and train lean across frequency, the tone does not. Row 5: zero-DM interference,
which
stands perfectly upright because nothing dispersed it.

## The Scoreboard

Fraction of planted signals found on unseen test data, all three detectors held to the same
locked promise:

| detector | tone (A) | burst (B) | pulse train (C) | false alarms on noise | ranking skill (ROC-AUC) |
|---|---|---|---|---|---|
| classical narrowband matched filter | 0.106138 | 0.007353 | 0.008632 | 0.006714 | 0.701864 |
| **2D-CNN (ours)** | **0.846547** | **0.992008** | **1.000** | 0.017263 | **0.975023** |
| naive time-frequency max (sanity check) | 0.869565 | 0.869565 | 0.869246 | 0.869565 | 0.498993 |

**ROC-AUC** is the probability that a real signal scores higher than a random piece of noise: 0.5 is
a coin flip, 1.0 is perfect. Two things matter here. The network finds bursts the classical
detector almost never finds (**0.992008** against **0.007353**) at a false-alarm rate still inside
the promised
ceiling. And the naive "biggest spike wins" detector looks almost as good as the network at finding
signals — `0.869565` of everything — while crying wolf on `0.869565` of the quiet tiles, and its
ranking skill is a
coin flip. That row is the trap: without a locked false-alarm rate, it would be the headline result.

![FAR-locked bake-off: recall versus false-alarm rate](../assets/pilots/fig2_far_locked_bakeoff.png)

**Figure 2 — the bake-off under a locked promise.** Left: recall per signal class for the three
detectors at their frozen thresholds. Right: every detector's measured false-alarm rate against the
2% test ceiling; the naive row is the one that broke the promise, and it is shown for contrast only,
not scored as a win.

## What Happens When You Average The Sky

Telescope data get "de-dedispersed" — shifted and averaged so a dispersed burst lines up with
itself.
Averaging more samples in time (or across more channels) beats down random noise: the textbook
square-root rule says your sensitivity improves by the square root of the averaging factor, so 16×
averaging should make a burst *easier* to see, never harder.

We trained and scored the network on tiles averaged 1×, 2×, 4×, 8× and 16× in time (and 1×, 2×, 4×
across frequency), re-locking its threshold inside each cell so that every cell promised the same
0.1% false-alarm rate and nothing could peek at test data. Then the physics punched back:

| time averaging | burst recall | pulse-train recall | tone recall | false-alarm rate |
|---|---|---|---|---|
| 1x | 0.992008 | 1.000 | 0.846547 | 0.0012787723785166241 |
| 16x | **0.0** | **0.07704603580562659** | 0.00031969309462915604 | 0.0009590792838874681 |

Short bursts collapse to **zero** and pulse trains fall to 7.7%, while the false-alarm rate stays
pinned — the detector did not get sloppier, it got *blinder*. The receipt stores the loss it
refuses to
average away as a drop from the unpooled value: `0.992008` for short bursts and `0.922954` for the
pulse
train. The reason is that a short
burst spans only a handful of the `0.0003495253` s samples in a tile, so 16× averaging smears it
below
the tile noise;
averaging *in frequency* helps a little, because dispersion smears bursts across frequency rather
than erasing them. The tone, which lives in the time-frequency geometry the classical detector is
built for, only drops from 0.846547 to 0.00031969309462915604 — a different failure, caused by the
network's own smoothing, and the one place the classical filter still wins at 16x
(0.08887468030690537).

![Averaging cliff: recall collapses as time averaging grows](../assets/pilots/fig3_averaging_cliff.png)

**Figure 3 — the averaging cliff.** Left: recall per class as time averaging grows 1× → 16×; bursts
hit the cliff first. Right: measured false-alarm rate per cell, flat against the target line — proof
the collapse is lost sensitivity, not a loosened promise.

## Ruling Out Human Interference

The most likely source of a fake burst is us: transmitters near the telescope produce signals that
travel through no plasma, so they show **zero dispersion**. We planted a hard negative of exactly
that — zero-DM spikes and square-envelope pulses at 30-90 times the noise — and scored it at the
same
frozen thresholds. The network triggered on **8.79%** (`0.087916`) of them — a ratio of `0.088624`
against its own
burst recall of `0.992008` — while the naive spike-hunter
triggered on **100%** (`1.0`). An `0.087916` versus `1.0` separation, and a direct demonstration
that
"loud, sharp thing" is not a detection — a locked-FAR trained head is an RFI discriminator, an
unlocked maximum is not.

## Sabotage Tests: M1-M5

A gate that cannot be cheated is not a gate. We wrote down the five cheapest ways to fake this whole
result, then had the audit's own harness perform each one and confirm the machinery caught it
(rc=1) and that the honest tree passed again afterwards:

| mutant | cheat attempted | caught by |
|---|---|---|
| **M1** | flip one byte of a downloaded data blob, keep the old checksums | `G1` pin check + `sha256sum -c` (rc=1), naming the victim file |
| **M2** | inject a training tile into the test pile and shrink the guard gap | `G2` (rc=1): `8` train/test tile overlaps and a `−424`-block guard violation |
| **M3** | cut thresholds to inflate recall, report a FAR that no longer holds | `G3` (rc=1): false-alarm rate inflated to 0.099744 (cnn) / 0.258632 (conv), recomputation and ceiling checks failed |
| **M4** | claim the "detections" are not human interference | zero-DM hard negative: cnn `0.087916` vs naive `1.0` trigger rate, at burst recall `0.992008` |
| **M5** | render a blank figure with the same name, size and pixel count | `G4` (rc=1): pinned-byte, size and pixel-variance checks failed; honest cliff drop reproduced |

## Where We Failed First (Honest Failures)

* **De-drift in the wrong units.** The first averaging pipeline divided the drift rates by the
  averaging factor, which quietly changes what a "signal" is worth after pooling. The conventional
  detector lost tone recall far faster than physics says it should. Fixed by keeping de-drift in
  channel units under pooling, then re-locking the alarm threshold for every pooled cell — the grid
  re-locks the network's line from `0.36064451932907104` at no averaging to `41.75` at 16× time.
* **Training target.** We then trained on smoothed labels with class weighting and focal loss. Under
  the honest promise; the audit's method log records that design finding *nothing* (test FAR `0.0`,
  recall `0.0` — method-log prose, not one of the vendored receipts). Fixed by plain
  unweighted cross-entropy on the raw score, so the frozen line means the same thing at training and
  test time.
* **A head frozen at one resolution.** The network was calibrated on sharp tiles, so when the data
  are pooled into blocks its scores follow statistics it never saw. Tone recall runs
  `0.8465473145780051` untouched, `0.041879795396419436` at 2× time, `0.0` at 4× and 8×, and
  `0.00031969309462915604` at 16× time — one tile in 3,128 survives. Pooling across frequency
  is gentler for the tone and still loses most of it: `0.7263427109974424` at 2× and
  `0.2375319693094629` at 4×. The short burst takes the harder hit under the same pooling
  (`0.9920076726342711` → `0.8871483375959079` → `0.32384910485933505`), while the pulse train barely
  moves (`1.0` → `0.9987212276214834` → `0.9197570332480819`). The classical detector prefers the
  opposite pooling: its class-A recall barely moves under *time* averaging
  (`0.10613810741687979` → `0.08887468030690537`) and collapses under *frequency* averaging
  (`0.007033248081841432` → `0.006713554987212276`). Averaging does not just blur bursts, it changes what
the
  input *is*.

## What This Proves

* A 2D convolutional network, held to the **same** false-alarm promise as the classical detector,
  finds dispersed bursts and pulse trains the classical search is structurally blind to — 0.992008
  and 1.000 recall against 0.007353 and 0.008632.
* That gain is not free, and we measured the price: the same signals become undetectable if you
  average the data the way sensitivity arguments casually assume.
* The naive alternative is not a weaker detector, it is a different kind of lie: same apparent
  sensitivity, a `0.869565` false-alarm rate, coin-flip ranking.
* Every number above survives five deliberate attempts to fake it, and all **108 published
checks** pass —
`G0` 8, `G1` 13, `G2` 22, `G3` 21, `G4` 12, `LC` 4 and the five sabotage receipts `M1`-`M5` with
28 —
with no timestamps and no wall-clock reads.

## Provenance & Reproduction

| Item | Value |
|---|---|
| Audit source commit (local-only, no remote) | `67f23961e516b1924ecf1d9419e47c42ca2c15d8` |
| Vendored receipt files | 15 in `harness/vendor/seti_far/` (G0-G4, LC, M1-M5, checksum manifest, download receipt, pin, figure manifest); `pin.json` pins the 13 receipts among them |
| Vendor snapshot tree digest | `c743e729b18607277124db0077943b4634d08cd0646177e0e4f354d0dc3094fa` |
| Figure pixel pins (SHA-256, first 16) | fig1 `5b2ae23d22bb6e31`, fig2 `f40a4ddcbdafb860`, fig3 `47a210b1191bfd42` |
| Figure-data binding digest | `091d2868e05c063f62ec36ae91d3941be62792e27227d22b892263898bd9b8aa` |
| Gate / harness | `docs_gate.sh` — vendored-receipt verify (`CHECK-OK`), served-figure check, a figure-embed row for all three figures on both tracks, a fact check that re-derives every quoted numeral from the receipts, a path-leak scrub, plus five `--mutant-*-seti-far` sabotage modes keyed on `PIN-STALE`, `FIG-STALE-PIXELS`, `FIG-STALE-DATA`, `FIG-RECEIPT-CROSS`, `FACT-DRIFT`, `MUTANT-CAUGHT`, `HOME-LEAK` |

Re-pin from the audit tree (see the engineering page for the full command list):
`./harness/docs_gate.sh --sync-seti-far`.

## Caveats

* 14 training passes over the data on two 16 GB consumer GPUs; 3,128 quiet test tiles resolve the
  false-alarm rate to about 1 in 3,128, and the promised test ceiling is
2% (the network sits at `0.017263` — inside the ceiling, above its `0.1%` (`0.001`) tuning target,
and
reported that way).
* Signals are **simulated** into genuinely quiet sky data. The labels are exact, but a real
  extraterrestrial signal is under no obligation to look like our model of one.
* The off-source reference is a **separate scan** (`57807_75805`, a later entry in the observing
log),
  not a hole cut out of the on-source file; its recorded intervals are checked to be disjoint from
the
  on-source ones, and it is used only for provenance, never as a test label.
* The out-of-distribution result above means "averaged data needs its own calibration", not "the
  network is broken on averaged data".
* **No detection is claimed.** TRAPPIST-1 stayed quiet; this is a sensitivity and honesty audit, not
  a discovery.

## Next

* Push the cliff audit to the injection-recovery curves real pipelines publish, and test whether a
  network trained on raw data can be scored fairly after averaging.
* Add a second on/off pair from the same program so split governance is tested against more than one
  timeline.
* Feed the zero-DM hard negative into the sibling tracks' RFI controls, where it is currently
absent.

---

**Siblings**: [Exoplanet IP&M Open-Data Audit](seti-exoipm-opendata.html) ·
[Plasma-Broadening Audit](seti-plasma.html) · [Milky Way 21 cm](milkyway-21cm-rotation-curve.html) ·
[Galaxy Morphology Grad-CAM](galaxy-morphology-gradcam.html) · [Hub](../index.html)
