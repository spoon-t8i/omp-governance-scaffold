---
title: "Can A Statistic Tell Where The Signal Line Is? (Plain English)"
description: "Plain-English account of SEAM-01: the statistical "seam" between signal and noise claimed for a detection framework is refuted on matched simulation."
---

# Can a statistic tell where the signal line is?

| Question | Answer |
|---|---|
| The claim we tested | A unified detection statistic has a usable "seam" - a zone where it transitions between noise and signal - with a clearance advantage of about 1 decade at matched conditions. |
| What we found | The seam exists but is 4.15 decades wide at the 50% point across the union of classes - refuted for its stated small-size form. Verdict: `SEAM-FALSIFIED`. |
| The VG2 tie-in | At the one real-data anchor (VG2-Uranus 100x, SNR 9 dB, rho = 0.01) the predicted pair 0.97 vs 0.0 was reproduced by simulation only when the corruption model was matched: 1.00 clearance matched vs 0.24 mismatched. |
| Cost | net 0 / 0 B (fully offline re-analysis; 0 network attempts, 0 B). |

## The story
The seam claim says: between pure noise and clear signal there is a narrow band of ambiguities whose width the statistic can pin. We built matched simulations for three signal classes at five signal-to-noise steps and measured the width directly. The statistic does show a transition - but it is 4.15 decades wide (50% point, union across classes), and 3.80 decades at the 80% point: far too wide to act as a "line". Worse, when we ran the statistic away from its calibration point, clearance collapsed (1.00 matched vs 0.24 mismatched at the VG2 anchor) - the seam is an artifact of matched assumptions.

## The per-class seam widths (50% point, decades)

| Class | SNR 3 | SNR 6 | SNR 9 | SNR 12 | SNR 15 |
|---|---|---|---|---|---|
| impulsive | 3.00 | 3.13 | 3.27 | 3.23 | 3.25 |
| narrowband | 2.71 | 2.91 | 3.03 | 3.85 | 3.94 |
| symbol | 3.04 | 3.48 | 3.83 | 4.14 | 4.44 |
| **union** | **4.15** | | | | |

Detail: [engineering page](../engineering/seam-01.html).
