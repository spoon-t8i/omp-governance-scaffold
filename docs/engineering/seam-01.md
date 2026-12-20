---
layout: default
title: "SEAM-01 Statistical Seam Refutation: Engineering Record"
---

# SEAM-01 statistical seam - engineering
Question: does the unified detection statistic carry a usable signal/noise "seam" (~1 decade at matched conditions)? Verdict: `SEAM-FALSIFIED`.

![SEAM-01 panel](../assets/pilots/fig_03_seam01.png)
## Provenance

| Artifact | Role |
|---|---|
| `harness/vendor/seam01_pilot/run/leg2.json` | seam grid: class x SNR x threshold |
| `harness/vendor/seam01_pilot/run/null_gates.json` | surrogate null gates |
| `harness/vendor/seam01_pilot/run/leg1.json` | statistic self-checks |
| `harness/vendor/seam01_pilot/run/harness_receipt.json` | harness tally |
| `harness/vendor/seam01_pilot/run/budget_receipt.json` | offline budget |
| `harness/vendor/seam01_pilot/run/config.json` | VG2 anchor slice parameters |

## Seam widths (decades, 50% / 80% clearance points)

| clearance 50% | SNR 3 | SNR 6 | SNR 9 | SNR 12 | SNR 15 |
|---|---|---|---|---|---|
| impulsive | 3.00 | 3.13 | 3.27 | 3.23 | 3.25 |
| narrowband | 2.71 | 2.91 | 3.03 | 3.85 | 3.94 |
| symbol | 3.04 | 3.48 | 3.83 | 4.14 | 4.44 |

| clearance 80% | SNR 3 | SNR 6 | SNR 9 | SNR 12 | SNR 15 |
|---|---|---|---|---|---|
| impulsive | 2.61 | 2.85 | 2.99 | 2.97 | 3.03 |
| narrowband | 2.52 | 2.72 | 2.80 | 2.91 | 3.02 |
| symbol | 2.78 | 2.99 | 3.48 | 3.81 | 4.17 |

Union: 4.148 decades @50% (rho_hi = 239.15, rho_lo = 0.017), 3.803 @80% (rho_hi = 178.09, rho_lo = 0.028). Per-class maxima: impulsive 3.27, narrowband 3.94, symbol 4.44. Against the ~1-decade claim this is a refutation of the small-size form.
## VG2 anchor cross-validation
Slice VG2-Uranus-PRA-100x (SNR 9 dB, rho 0.01, tau_rx 60 ms, tau_tx 6000 ms): observed clearance pair 0.97 / 0.0. Matched corruption model reproduces it (1.00 clearance, retention 0.12); mismatched model collapses to 0.24 - the seam is calibration-relative.
## Null gates
100,800 surrogates (50,400 circular-shift + 50,400 phase-randomized), gate quantile 0.99: z_p99 flat 2.2907, power 2.1362, pe 3.0063, composite-OR 3.0867; false-alarm self-check 0.01 per family. Independent trial bank: 20,160 rows, trials factor 13.0, Bonferroni FAR 0.02.
## Controls
- Harness 4/4; entail check 0 contradictions.
- Budget: net 0 / 0 B (0 attempts, 0 B) - fully offline re-analysis; peak RSS 619.8 MiB.
## Limits
Three signal classes, five SNR steps, two thresholds; refutation is scoped to the tested statistic family and grid.
