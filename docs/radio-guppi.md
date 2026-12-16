---
layout: default
title: "Radio x TESS: A Receipted Cross-Modality Planet-Detection Study"
---

# Radio <-> TESS cross-modality study (GUPPI leg)

Published 2026-12-13, revised 2026-12-16 (section 10 added), linked from the repo README. Tag legend: **[A]** computed from
artifacts in this tree or named receipts (all hashes in `artifact_hashes.sha256`),
**[B]** quoted from a sealed source record, **[C]** arithmetic/inference from tagged inputs.

## 1. Why two modalities

`src/probe.py` (frozen @ a9c4805) searches TESS 2-minute-cadence photometry on a
0.5-20 d BLS grid. GUPPI baseband voltages arrive at 0.34 us/sample, 2.8 s/file
[B: gate3 baseband records]. The transit search is the same math seven orders of
magnitude down in sample interval; the governance contract (section 8) is run
identically on both legs.

## 2. Archive provenance - what the files actually say

URL [B, gate3 perm-record S9]: `https://bldata.berkeley.edu/ATLAS/GB_ATLAS/`, scan
61027 (DIAG_3I_ATLAS), beam blc26, tier .0002: 12 ON + 12 OFF scans (subints
0013-0066), 2025-12-18 04:47-09:08 UT, 1.258 GB, zero download fails.

Live dataset attrs of subint 0047 `.h5` [A]: `tstart` MJD 61027.318507,
`tsamp` 1.073741824 s, `fch1` 7313.964844 MHz, `foff` -0.002861023 MHz/ch,
`nchans` 65536, `nbits` 32, dataset dims (279, 1, 65536) -> band B = 187.5 MHz.

**Correction [A]:** the gate3 S9 transcript records `fch1` = 12376.46 MHz; the live
attrs say 7313.96 MHz. (12376.46 is the Crab frequency - a mis-transcription.) The
closed S9 is pinned and not edited; the correction lives here and in perm-record S13.

## 3. The 4.35 h ON/OFF lightcurve and RFI

![stitched lightcurve](assets/atlas_beam26_lightcurve.png)
![ON/OFF ratio with RFI spans](assets/atlas_beam26_onoff_rfi.png)

Span 4.3501 h, 3348 ON samples, ON integration 3594.9 s [A/B S9]. ON/OFF ratio
median 0.99816, std 0.12639 [A]. Per-scan sigma (fractional, from the delivered
ratio npz) [A]:

| scan (1-based) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| noise % | 0.234 | 0.135 | 0.212 | **3.96** | **6.06** | **3.55** | 0.0298 | 0.0284 | 0.0287 | **5.73** | **2.57** | 0.188 |

RFI-contaminated scans 4, 5, 6, 10, 11 independently confirmed from the arrays [A],
matching S9 [B]. Null note [B S9]: no coma flux is detectable in beam-total power;
ratio_std 0.126 is the practical ceiling - a 1.2 deg beam dilutes a point-like coma
into 65536 channels of system noise. That is a null on this estimator, not on the comet.

## 4. Noise floor vs radiometer theory

![subint 0047 noise floor](assets/subint0047_noise.png)
![original 0047 zoom (annotation corrected below)](assets/atlas_beam26_scan0047_zoom.png)

Theory: `dS/S = 1/sqrt(2 B tau)` with B = 187.5 MHz and tau = 1.0737 s from the
live attrs [A] gives **0.00498 %**. Measured subint 0047 (279 bins, consecutive-diff
estimator): **sigma = 0.02834 %** [A] -> **5.69x thermal**.

Two published numbers do NOT reproduce, and the receipts win (precedent: gate3 S8,
"the closeout summary recited the task text instead of the receipts"):

* Pre-registered text quoted theory ~= 0.016 % and "1.8x thermal" [B, task text].
  0.0158 % implies B = 18.65 MHz; the delivered files carry 187.5 MHz [A]. The
  pre-registration dropped one digit of bandwidth, hence ~10x on both quoted numbers.
* The copied zoom figure annotates "kurtosis 5.7 sigma" [B]. Recomputed live on the
  0047 consecutive differences: excess kurtosis = -0.14 (standard error +/- 0.29),
  fraction |d| > 5 sigma = 0.0 % [A]. The clean scan is Gaussian; heavy tails belong
  to the RFI scans, not to 0047.

## 5. Engine boundary: the grid-mismatch veto

`probe.py scan` run on the 0.18 d ON-block baseline returns SCAN_DETECTED snr 22.7
at P = 0.5 d - exactly the configured `period_range_days` floor [B, gate3 S9 +
gate6 receipt]. A "half-day period" fitted on a 0.18 d baseline is one BLS box over
the ON/OFF gap structure: a false positive BY GRID MISMATCH, not an engine defect.
Rule [C]: a period grid must fit inside the baseline; the frozen engine is scaled
(grid range), never patched.

Because BLS cannot cross the modalities, the cross-modality tool is the
**ephemeris transfer** - section 6.

## 6. Ephemeris transfer: WASP-18 b and the +/-125 d coincidence window

![WASP-18 b fold + coincidence cone](assets/wasp18b_coincidence.png)

From the blind P-refine receipt (`receipts/prefine_wasp18.json`, sha fa576a75...) [A]:
P = 0.941487923 +/- 0.000167373 d, T0 = 1354.4574549 BTJD, 28 matched-filter O-C
epochs, curvature 0.027, antibump -0.032, eclipse-grade. Literature truth P =
0.941452 d [B]: dP = +3.59e-5 d = **0.21 sigma**, phase drift at end of baseline
0.00105 d << t14/2 [A].

Coincidence window [A]: `|t| <= (t14/4) / (sigma_P/P) * P = 125.0 d`
(t14 = 0.0888889 d, the theoretical duration constant in `tools_prefine.py` [B]).
At +/-125 d the truth-vs-adopted band is 0.0048 d, still 4.7x inside the t14/4 =
0.0222 d quarter-duration tolerance [A]. Meaning [C]: a TESS-grade ephemeris tells a
radio array when to look - predicted event times stay inside the quarter-duration
window for 125 days on either side of the fitted epoch.

## 7. Blind cohorts (the governance leg of the same contract)

Protocol: strict label isolation; predictions SHA-256-locked BEFORE the sealed key
is read; a rescore appends files and never overwrites a lock.

| cohort | lock sha256 (first 8) | sens (CP/KP) | spec (FP vetoed) | FP promoted | Null A | Null B |
|---|---|---|---|---|---|---|
| 1, v3 original lock | d3f5af94 | 1/2 | 1/2 | 0 | 4 (fixed) | 6/6 |
| 1, v5 rescore (current) | 92a531b4 / card 6be69fd3 | **2/2** | 1/2 | **0** | 0/40 | 6/6 |
| 2, holdout OOS | 42c6e944 / card 00f1d60f | 1/2 | **2/2** | **0** | 0 | 6/6 |

v3 -> v5 [B, perm-record S11-S12]: cand_02 was a diluted-EB slip (odd/even parity
gate skipped across a 7.29 d gap); the parity-free adjacent-contrast gate
(ratio >= 1.5 and z >= 3) vetoes it on physics; cand_06 restored. Cohort-2 lost
TOI-1271.01 to an over-strict adjacency gate - recorded as a false negative, not
hidden. Zero false positives promoted to PLANET_GRADE in either cohort [A].

## 8. The seven-stage cross-modality contract (codified from what actually ran [C])

| # | stage | TESS leg | radio leg |
|---|---|---|---|
| 1 | FREEZE | engine @ a9c4805, thresholds locked | engine + builder constants frozen |
| 2 | PROVENANCE | TAP query + MAST hashes in manifest | URL + h5 attrs + SHA-256 before analysis |
| 3 | ISOLATE/SEAL | stripped anonymous FITS, sealed key | normalized curves, no source labels |
| 4 | BLIND MEASURE | detect/scan/prefine on blind inputs | sigma/RFI/gaps from arrays only |
| 5 | VETO STACK | curvature, antibump, adjacent-contrast, O-C+n_oc, MAD floor | grid-mismatch veto; RFI-scan quarantine |
| 6 | NEGATIVE CONTROLS | Null A phase-scramble 0 locks; Null B inject/recover | OFF scans as natural null; 0 OFF locks [B S7] |
| 7 | LOCK -> UNSEAL | sha256 predictions before key; rescore appends | artifact hashes published before claims |

## 9. Four-receiver band atlas (L, S, C, X)

### 9a. In plain English: why four receivers, and what they said

A radio search is only as good as the slice of spectrum the receiver hands over usable, and
"covers 1.1-1.9 GHz" is a brochure statement, not a measurement. One receiver tells you
nothing about the next: hardware, sky and neighbours all change with frequency, so a study
that characterized a single band would be tuning one instrument while assuming the other
three behaved like it. Running one pre-registered recipe across four receivers turns an
anecdote into a comparison - which band is actually usable, which is merely wide, and how far
the delivered noise floor sits from what the radiometer equation promises.

What came back [A]: **C-band (3947.8-8201.7 MHz) and X-band (7797.4-11102.1 MHz) are the two
workable views**, with 0.80039 and 0.78775 of their delivered span surviving the RFI mask;
S-band follows at 0.76746. **L-band is a different situation.** 0.54993 survives, so just
under half of a 902.344 MHz span is unusable, and the remainder is not quiet: its
successive-difference noise, 0.200184 %, sits 65.35x above the thermal floor, where C-band
sits 21.16x above its own. Plain terms: C-band is a wide window with a few bars across it,
while L-band is a crowded room whose loudest member - a 21.0 dB slot at 1278.5-1287.9 MHz,
satellite-navigation territory [C] - lifts the floor everywhere at once.

"Clear" needs one guardrail: *no band here is clean.* Twelve channel spans are masked in each
of the four, and temporal RFI duty cycle is 0.0000 in all four - the interference is
always-on, so no light-curve outlier clipper finds it; only a channel mask does [A]. The only
1.0000 in the table is the 187.5 MHz single-beam anchor at 7126.5-7314.0 MHz, and it is a
different product (one beam's rawspec), not a fifth receiver.

![L/S/C/X delivered bandpass with RFI mask](assets/gbt_multiband_rfi_atlas.png)
![empirical vs theoretical radiometer floor and Allan deviation](assets/gbt_multiband_radiometer_efficiency.png)

The section-4 radiometer recipe, pre-registered and run on four GBT receivers: one Breakthrough
Listen field-switch triple (one ON scan bracketed by two calibrator scans) per receiver, delivered
as `*.gpuspec.0002.h5` (bitshuffle, filter 32028), `tsamp` 1.0737418 s, 279 subintegrations per
scan, 12 files, 243 MB (L) to 1.14 GB (C) [A]. `receipts/gbt_multiband_prereg.json` was hash-locked
at 2026-12-14T13:51:17Z and the headers were read by HTTP Range before any payload byte; each file
then records a `prereg_header_agreement` over `fch1, foff, nchans, tsamp, tstart, source_name,
backend_id, machine_id` - true for 12/12 files [A].

The table is not hand-written. `src/tools/radio_docs_check.py` derives every cell from the vendored
receipts under `harness/vendor/radio_guppi/receipts/`, and `harness/docs_gate.sh` rebuilds it and
refuses any difference - including a re-rendered figure, because both PNG digests are quoted inside
the block and compared against the bytes in `docs/assets/`.

<!-- BEGIN GENERATED: radio-multiband -->

<table>
<thead><tr><th>receiver</th><th>delivered MHz</th><th>f_clean</th><th>sigma_emp %</th><th>sigma_th %</th><th>eta_th</th><th>Allan 300 s / 1 s</th><th>strongest RFI slot</th><th>equal-gain bracket</th></tr></thead>
<tbody>
<tr><td>3I/ATLAS blc26 anchor</td><td>7126.5-7314.0</td><td>1.0000</td><td>0.02834</td><td>0.004980</td><td>5.69</td><td>n/a</td><td>n/a</td><td>n/a (single-beam rawspec)</td></tr>
<tr><td>C</td><td>3947.8-8201.7</td><td>0.8004</td><td>0.02475</td><td>0.001169</td><td>21.16</td><td>1.12</td><td>7779.5-7780.1 MHz (1.8 dB)</td><td>level yes, OFF noise 3.76x -&gt; no</td></tr>
<tr><td>X</td><td>7797.4-11102.1</td><td>0.7877</td><td>0.03658</td><td>0.001337</td><td>27.35</td><td>0.34</td><td>8892.8-8899.2 MHz (7.0 dB)</td><td>yes (1.04x)</td></tr>
<tr><td>S</td><td>1818.5-2720.8</td><td>0.7675</td><td>0.04328</td><td>0.002593</td><td>16.69</td><td>0.34</td><td>2407.1-2415.4 MHz (1.7 dB)</td><td>yes (1.08x)</td></tr>
<tr><td>L</td><td>1023.9-1926.3</td><td>0.5499</td><td>0.20018</td><td>0.003063</td><td>65.35</td><td>1.91</td><td>1278.5-1287.9 MHz (21.0 dB)</td><td>no (level 0.689, noise 13.26x)</td></tr>
</tbody>
</table>
<!-- figure sha256 gbt_multiband_rfi_atlas.png d10566e2a99dc903a01941b83a3ab4d08f74ad52b183ffa108f73a151a3efef3 -->
<!-- figure sha256 gbt_multiband_radiometer_efficiency.png 8a421871c1cab7a9afd312475d91791c680b3122dbe1309950d215f8ea7e3fa9 -->

<!-- END GENERATED: radio-multiband -->

* **"delivered MHz" is the file header, not the receiver name.** Delivered spans are wider than the
  nominal receivers on both edges (L 1023.9-1926.3 vs 1100-1900, C 3947.8-8201.7 vs 4000-8000, X
  7797.4-11102.1 vs 8000-12000) [A], and `f_clean` is a fraction of the delivered span, so ranking on
  the brochure bandwidth would have been a different ranking [C].
* **The interference is stationary and narrowband, not transient.** Temporal RFI duty cycle is
  0.0000 in all four delivered bands while 12 channel spans per band are masked [A]: a light-curve
  outlier clipper finds nothing here; only a channel mask does.
* **L-band is the worst receiver, and its noise number is not a noise measurement** - 0.5499 clean,
  a 21.0 dB slot at 1278.5-1287.9 MHz, `sigma_emp` 0.20018 % = 65.35x thermal, and its two calibrator
  scans bracket the ON scan in neither level (0.689) nor noise (13.26x) [A]. Its 1.91 Allan ratio
  therefore cannot be read as 1/f gain drift [C].
* **Only X and S pass the equal-gain test** (OFF-noise spread 1.04x and 1.08x). There the
  300 s / 1 s ratio is 0.34, which is above the white-noise value `sqrt(1/279)` = 0.060 [C] -
  averaging degrades - but it never turns back up: no 1/f divergence inside a single scan.
* **Long tau is a pointing statistic.** `cadence_allan_at_300s` concatenates three consecutive scans
  of three *different* named targets, so pointing steps inflate it [B: atlas notes]. C's 1.12 is
  dominated by scan-to-scan offset (cadence 1 s point 0.00063 vs ON-scan 1 s floor 0.00025, and
  7.36x excess over white at 300 s [A]), and `gain_on_minus_off_over_on` in the same receipts is a
  pointing/target contrast, never a source detection [B].
* **No receiver reaches its radiometer floor.** `eta_th` spans 16.69 (S) to 65.35 (L); the single-beam
  blc26 anchor at 5.69x is the closest of the five [A]. `sigma_th` is `1/sqrt(2 B_clean tau)` with no
  polarization factor, so some of the gap is bookkeeping (the delivered product is one summed stream),
  and its flatness across 1-11 GHz points at instrument and backend rather than sky [C].
* **Correction [A]: the campaign brief attached its `eta_th` numbers to the wrong receivers.**
  The brief asserted `C 17x, L 21x, S 27x, X 65x`; the receipts assign 16.69 to S, 21.16 to C,
  27.35 to X and 65.35 to L - the same four values, permuted. Not cosmetic: on the brief's
  mapping C-band reads closest to thermal, on the receipts that is S-band, and the
  best-to-worst order flips. The table above prints the receipts (precedent: section 4, and
  perm-record S16, where the task text's nominal receiver edges had already cost a published
  frequency column).

### 9c. In plain English: why re-download 7.5 GB of files you already had

The atlas above was measured from 12 delivered `.0002.h5` files, **7 505 630 538 B** in total
(L 728 090 126 + S 726 732 853 + C 3 405 233 622 + X 2 645 573 937) [A: the four
`gbt_multiband_*_rehash.json` receipts]. Every numeral in that table was therefore measured
once, on a machine that does not own the archive. A measurement you cannot re-make is an
anecdote: a silent re-splice, a re-pack, or a file swapped under the same name would move the
numbers without moving the URL.

So the campaign re-made it, in two escalating passes. First without a payload byte: `HEAD`
plus HDF5 header reads over HTTP Range requests - 24 reads, 1 572 864 B - checking
Content-Length against the pre-registration and all ten locked header keys against the
pre-download lock, for 12/12 objects [A: `receipts/gbt_multiband_header_reprobe.json`;
transport retries are counted separately, so a name-resolution hiccup is never read as a
header contradiction]. Then in full: all 12 objects re-downloaded and re-hashed, every SHA-256
byte-identical to the hash recorded at first delivery, **12/12**, pinned in commit `5a1724c`
with the four-band harness at 58/58 [B: that commit's receipt row]. That harness now carries
60 checks and runs 60/60 on this revision [A: re-run for this page], and the artifact lock the
same commit closed verifies **45/45** from the campaign repo root [A].

Two honest caveats on the cost. The bytes are the cheap part - a payload is re-fetchable, the
hash is the claim, and the whole point is that the re-download found nothing, which is the only
result that makes the first one reproducible by someone else. And re-measurement has bitten
before: an earlier delivered-header re-hash moved `sigma_emp` and `f_clean` for all four bands,
which is exactly why the table is machine-generated from the vendored receipts and not typed
into this page [B: perm-record S15-S16].

## 10. Allan variance and the intra-scan search on the seven clean scans

The band atlas (section 9) measures stability across three concatenated scans spaced
300 s apart; this section asks the same question inside a single beam-26 scan -- where
does averaging stop helping, and does anything inside a scan repeat or transit. Seven
of the 12 delivered ON scans are usable: subints 0013, 0015, 0017 (scans 1-3), 0045,
0047, 0049 (scans 7-9) and 0065 (scan 12); the RFI scans 4-6 and 10-11 (0029, 0031,
0033, 0061, 0063) are excluded, not clipped, on section 3's independently confirmed
flags [A]. Each scan is 279 bins at 1.0737418 s [B: delivered attrs], 3348 rows in all,
0 NaN/Inf in the clean set [A]. Every number here is read from one analysis receipt --
`allan_intrascan_receipt.json` (sha256 `f05dc23df14f...`), script `cf63c900f237...`,
campaign tree guppi_gate3 @ 50f0208 [A].

### 10a. In plain English: how steady is the telescope, and did anything knock

**Steadiness.** Allan variance answers one question: when two samples become one,
then four, then eight, how much smaller does the wobble in the flux readings get? An
ideal thermal radiometer is textbook-steady -- quadruple the averaging, halve the
wobble (a slope of -1/2 on the log-log curve). A real telescope wanders: gain drift,
pointing, atmosphere and interplanetary shimmer creep in, and somewhere past that
point extra averaging stops buying anything. Where the wobble stops shrinking is the
Allan time `tau_A`; everything past it carries wander no amount of averaging removes.

None of the seven scans is textbook-steady inside its 279 bins. The quietest scan
(0047) stops improving at **34 s** and stays flat after that [A]; the campaign's
5-minute (300 s) ON/OFF nod sits ~9x past that point, so every ON-OFF pair shares
common-mode wander and the background sits above the textbook minimum -- that is the
single-scan face of section 4's 5.69x thermal excess. Two scans (0013, 0065) are still
improving at the end of the 137-s grid [A] -- steadier-looking behavior at ~7x the
quiet-box wobble level [C: sigma_A(dt) 2.3e-3 and 1.9e-3 vs 2.8e-4]. The rest bottom
out between 1 s and 35 s.

**Was the math fooling itself?** A control scrambles the sample order of 0047 (fixed
seed 42). Scrambling destroys any slow wander, and the scrambled curve indeed falls
along the textbook line -- fitted slope -0.470, no upturn anywhere on the grid [A]. The
real scan bends up; the scrambled one does not. The wander lives in the receiver and
sky, not in the estimator.

**The search.** Inside each clean scan, two searches: a repeating period between 2.5
and 60 s (Lomb-Scargle, after subtracting a 33-s running-median baseline), and
boxcar-shaped bumps 1 to 16 bins wide -- the shape a transit or a wide pulse makes. To
prove the machinery bites, four fake signals were injected into copies of the quiet
scan: 12-s sine waves at 6-sigma and 10-sigma, and 4-bin boxcars at 6-sigma and
10-sigma. All four came back: the sine waves at 11.998 s with the amplitude they went
in at (ratio 1.000), the boxcars at 5.9 and 9.7 sigma within one bin of where they were
hidden [A]. In the real data, nothing crosses the 5-sigma bar anywhere in the three
quiet-box scans (max 4.20 sigma), no period survives two different baseline treatments
in two different scans, and the scans that do flag heavily (313 flags total) are exactly
the ones whose Allan curve already showed wander -- their 5-sigma bar is drawn against
a wobble level the wander itself inflates [C]. At every scale looked at from 1 s to
60 s, the clean scans contain background and shimmer, nothing else.

### 10b. Allan variance and the nodding cadence (technical)

Overlapping Allan deviation of the fractional flux residual `(I - mean)/mean`,
mean-difference form `sigma^2 = mean(diff^2)/2` -- the frequency-data form whose
white-noise slope is -1/2; the second-difference (phase) form returns -1 on white
noise and is not used [A]. Grid `tau = m*dt`, `m` in {1,2,4,8,16,32,64,128}; white fit
over `m <= 8`; `tau_A` = grid argmin.

| subint | white slope (`m <= 8`) | `tau_A` (s) | `m_A` | rise above `tau_A` |
|---|---|---|---|---|
| 0013 | -0.122 | 137.4 | 128 | 1.00 |
| 0015 | -0.009 | 34.4 | 32 | 3.48 |
| 0017 | +0.130 | 4.3 | 4 | 1.99 |
| 0045 | -0.128 | 17.2 | 16 | 3.68 |
| 0047 | -0.109 | 34.4 | 32 | 1.09 |
| 0049 | +0.305 | 1.1 | 1 | 2.26 |
| 0065 | +0.504 | 137.4 | 128 | 1.00 |

Last column: sigma_A at the grid edge over sigma_A at `tau_A` (1.00 = the minimum sits
at the grid edge, so `tau_A` is a bound, not a measured turning point).

* **No -1/2 floor inside a scan.** White-fit slopes span -0.13..+0.50 [A]: every clean
  scan is wander-dominated somewhere inside its 279 bins. The two monotone-at-edge
  scans (0013, 0065) hold their descent to 137.4 s at sigma_A(dt) = 2.3e-3 and 1.9e-3
  -- wander-dominated curves at a high level, not white floors [C].
* **Quiet-box anchor 0047.** sigma_A(dt) = 2.84e-4 fractional = 5.7x the 187.5-MHz
  thermal floor -- section 4's 5.69x excess, same arithmetic through a different
  estimator register [C]. `tau_A` = 34.4 s with only a 9% rise from there to the grid
  edge [A].
* **Negative control (seed 42).** Shuffled 0047: white fit -0.470, full-grid fit -0.613,
  sigma monotone to the grid edge, no upturn [A]. The ~30-s excess on the real scan is
  physical, not an estimator artifact.
* **Cadence.** 300 s nodding sits past `tau_A` in all seven clean scans (`tau_A` <=
  137.4 s; anchor 8.7x) [A]. This is the single-scan statement of 9b's "long tau is a
  pointing statistic": averaging over a nod pair cannot reach the radiometer floor
  because the pair straddles the wander [C].

### 10c. Scale-matched intra-scan period and boxcar search (technical)

Per scan, independently: 31-bin (33.3 s) running-median detrend; Lomb-Scargle over
2.5-60 s (~114 independent frequencies per scan; global Exp(1) FAP); boxcar matched
filters W in {1,2,4,8,15} bins on the same detrended residual, MAD-scaled SNR, bar
5 sigma. A diagnostic LS pass under linear detrend tests every candidate's robustness;
the Exp(1) FAP is optimistic on these residuals -- residual lag-1 correlation
rho_1 ~ 0.46 inflates z [B: perm-record S10].

| subint | top-1 P (s) | z | global FAP | linear-detrend top-1 (s, z) |
|---|---|---|---|---|
| 0013 | 31.84 | 47.8 | 2.0e-19 | 32.89, 15.9 |
| 0015 | 29.92 | 113.7 | 4.8e-48 | 29.92, 60.0 |
| 0017 | 34.01 | 304.4 | 7.4e-131 | 60.00, 29.2 |
| 0045 | 28.22 | 9.0 | 1.3e-2 | 41.03, 9.3 |
| 0047 | 20.48 | 20.7 | 1.2e-7 | 27.19, 12.7 |
| 0049 | 31.84 | 40.2 | 4.2e-16 | 55.53, 17.9 |
| 0065 | 46.82 | 822.9 | 0.0 | 44.72, 57.6 |

* **The only >=2-scan repeater dies under the detrend swap.** 31.8 s appears as top-1
  in 0013 and 0049 [A]; under linear detrend 0049's peak moves to 55.5 s and 0013's z
  falls 47.8 -> 15.9 [A] -- a red-noise wiggle at the same ~30 s scale section 10b
  measures, not a line [C].
* **Injection recovery on 0047: 4/4 pass, reported before any real-data claim** [A]:
  12-s sine 6 sigma -> found 11.998 s, z 68.2, amplitude ratio 1.0003; 10 sigma ->
  11.998 s, ratio 0.9997. 4-bin boxcar 6 sigma -> SNR 5.85, center within 1 bin;
  10 sigma -> SNR 9.69, within 1 bin. Uninjected 0047 carries no 12-s structure
  (top-1 20.5 s; W=4 max 4.19 sigma) [A], so no recovery is a template finding what
  the scan already contained.
* **Boxcar null.** Quiet box (0045/0047/0049): **0** flags >5 sigma, max 3.93/4.19/4.20
  [A]. Scans 0013/0015/0017/0065 flag 27/23/129/134 (313 total; max 50.4 sigma), and
  the flag counts track each scan's own residual MAD scale -- 1.65e-3, 1.12e-3, 5.9e-4,
  7.0e-4 against the quiet box's 3.8-4.8e-4 [A]. 50 sigma on a wander-inflated MAD
  scale is bookkeeping, not sky brightness; these are also the scans with the steepest
  red Allan slopes in 10b's table [C].
* **Nothing survives.** No period robust across >=2 scans under two detrends, no
  boxcar excess above 4.20 sigma in the quiet box, injection controls 4/4 ahead of the
  null [A]. No technosignature candidate leaves this section.

**Verdict:** the beam-26 intra-scan record is red noise at ~30 s scales
(`tau_A`(0047) = 34 s, the 300-s nod ~9x past it) and null at 2.5-60 s periodicity and
1-16-bin boxcars to <= 4.20 sigma in the quiet box -- consistent with section 4's
dilution reading, not with an emission limit.

## 11. Reproduce

```
python tools_publish_radio.py                                  # figures + provenance json (astro-search venv)
sha256sum -c docs/radio_guppi/artifact_hashes.sha256               # repo-relative part
```
The .0002 files need the bitshuffle HDF5 plugin (filter 32028); the working build
line is in gate3 perm-record S9 [B]. Builder: `tools/build_atlas_lc.py` against
`data/atlas_rawspec/`.

```
python3 src/tools/radio_docs_check.py --check  # section 9 block == vendored receipts (gate)
python3 src/tools/radio_docs_check.py --sync   # re-vendor + republish figures, re-pin SHA256SUMS
```
Section 9's numbers come from the campaign tree (guppi_probe @ bac3fa6). There, without touching a
payload byte: `tools_gbt_multiband_rfi.py --stage3` rebuilds the atlas and both figures from the
saved per-band header locks, `harness/gbt_multiband_harness.py` runs 60/60 (50 numerals + 10
figure-bytes), and `(cd docs/radio_guppi/assets && sha256sum -c gbt_multiband_figure_hashes.sha256)`
checks the figures. Vendored digests live in `harness/vendor/radio_guppi/SHA256SUMS`.

Section 10 recomputes from the gate3 tree (guppi_gate3 @ 50f0208) with the inputs pinned --
`data/atlas_beam26_on_lc.fits` (`e0c13e799ec6...`) and `data/atlas_beam26_onoff_ratio.npz`
(`093dfb78a71b...`).

```
python3 run/atlas-allan-intrascan-2026-12-15/allan_intrascan.py   # every section 10 number
```

The 4/4 injection gate runs before the real-data results print; a re-run re-stamps only the
receipt timestamp.

## 12. Limits (non-claims)

The radio leg is a noise-floor and provenance study, not a comet or planet
detection [C]. The +/-125 d window is arithmetic on a published sigma_P, not a
radio observation. Baseband (.raw) slices stay pinned in the gate3 tree [B].
Section 9 is an instrument and interference atlas, not a sky survey: no band triple is a detection,
the three scans of each triple point at three different named targets, and the cadence-scale Allan
numbers fold pointing steps in with gain drift [C]. The `12.28-12.38 GHz` / `1.8x thermal` pair that
the campaign task text quoted for the anchor is a retracted mis-transcription; `7126.5-7314.0 MHz`
and `5.69x` are what the delivered attributes say [A].

Section 10's null is scale-matched: 2.5-60 s periods and 1-16-bin boxcars inside 279-bin
scans on a 33-s median detrend; the Exp(1) FAPs are optimistic at rho_1 ~ 0.46, and the
31.8-s 0013/0049 repeater is detrend-dependent -- labeled red noise, not signal [C].
