---
layout: default
title: "Radio x TESS: A Receipted Cross-Modality Planet-Detection Study"
---

# Radio <-> TESS cross-modality study (GUPPI leg)

Published 2026-12-13, linked from the repo README. Tag legend: **[A]** computed from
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

## 9. Reproduce

```
/home/snoop/venvs/astro-search/bin/python tools_publish_radio.py   # figures + provenance json
sha256sum -c docs/radio_guppi/artifact_hashes.sha256               # repo-relative part
```
The .0002 files need the bitshuffle HDF5 plugin (filter 32028); the working build
line is in gate3 perm-record S9 [B]. Builder: `tools/build_atlas_lc.py` against
`data/atlas_rawspec/`.

## 10. Limits (non-claims)

The radio leg is a noise-floor and provenance study, not a comet or planet
detection [C]. The +/-125 d window is arithmetic on a published sigma_P, not a
radio observation. Baseband (.raw) slices stay pinned in the gate3 tree [B].
