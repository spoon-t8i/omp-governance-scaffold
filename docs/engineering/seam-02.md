---
layout: default
title: "SEAM-02 RFI-Clipper Sidechannel: Engineering Record"
---

# SEAM-02 clipper sidechannel - engineering
Question: does the clipper mask preserve recoverable structure after near-total data erasure (sidechannel)? Verdict: `SIDECHANNEL-FALSIFIED` - clutter/jitter collapses mask-only recovery below 50% at or below 20 RFI spikes/record, and/or clustered-RFI FAR exceeds 2% after filtering

![SEAM-02 panel](../assets/pilots/fig_04_seam02.png)
## Provenance

| Artifact | Role |
|---|---|
| `harness/vendor/seam02_pilot/run/leg1.json` | mask-only recovery target |
| `harness/vendor/seam02_pilot/run/leg2.json` | 60-cell stress grid |
| `harness/vendor/seam02_pilot/run/null_gates.json` | null cell + z gates |
| `harness/vendor/seam02_pilot/run/stress.json` | FAR under storm/clock scenarios |
| `harness/vendor/seam02_pilot/run/verdict.json` | verdict + reason |
| `harness/vendor/seam02_pilot/run/budget_receipt.json` | RSS + network guard |

## Leg 1 - clean-condition target (passes)
SNR 14 dB, clipper k = 8, rho = 2: mask_clear 1.0000 (target 0.9), data_clear 0.01, erasure_frac 0.9979, MWU U = 40,000.0, p = 9.7e-120; period error median 0.00391; mean zero-crossings 64.67 over 200 realizations.
## Leg 2 - stress grid (60 cells)

| k | RFI axis | mask_clear @ RFI 5 | jitter worst (%s) |
|---|---|---|---|
| 10 | 0.0, 5.0, 20.0, 50.0 | 0.365 | 0.552 |
| 6 | 0.0, 5.0, 20.0, 50.0 | 0.427 | 0.927 |
| 8 | 0.0, 5.0, 20.0, 50.0 | 0.531 | 0.979 |

Grid minimum over jitter <= 0.2: 0.5521 (k=6). Null cell (no signal): mask_clear 0.8675, z_p99 2.861 over 100,800 surrogates, q99 30.013.
## Stress FAR vs the 0.02 limit

| Scenario | raw max | filtered max |
|---|---|---|
| clock (no RFI) | 1.000 | 0.253 |
| clock + heavy RFI | - | 0.647 |
| clustered storms (worst cell) | 0.873 | 0.728 |

Storm cells and comb flags: gap192_r2 raw 0.578 filt 0.583 comb 0.0025; gap192_r4 raw 0.777 filt 0.695 comb 0.0675; gap192_r8 raw 0.782 filt 0.420 comb 0.3825; gap47_r2 raw 0.532 filt 0.632 comb 0.005; gap47_r4 raw 0.800 filt 0.652 comb 0.1375; gap47_r8 raw 0.873 filt 0.458 comb 0.475; gap96_r2 raw 0.590 filt 0.690 comb 0.0125; gap96_r4 raw 0.755 filt 0.728 comb 0.09; gap96_r8 raw 0.818 filt 0.388 comb 0.4875.
## Controls
- Harness 9/9 (M1-M4 fail-closed: strict JSON, zero-byte offline, mask-only recovery, post-clip erasure consistency); harness_sha256 d5138195b9887f2d...
- Budget: network 0 B / 0 attempts (guard: 13 records); peak RSS 647.9 MiB of 4096 MiB cap.
## Limits
Synthetic grid (k, RFI rate, jitter); "sidechannel-falsified" scopes to mask-only pipelines under clustered interference.
