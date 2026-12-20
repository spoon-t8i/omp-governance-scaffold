---
title: "Is There Interstellar Ice Hiding In SPHEREx DR1? (Plain English)"
description: "Plain-English account of the SPHEREx DR1 ice optical-depth pilot: benchmarked 6-band detector, honest null across 11 ice features."
---

# Is there interstellar ice hiding in SPHEREx DR1?

| Question | Answer |
|---|---|
| The claim we tested | Unrecognized interstellar-ice absorption bands are sitting undetected in SPHEREx DR1 spectra of translucent clouds. |
| What we found | 0 ice claims across 616 sightlines - none survived the physical screens. |
| Is the detector broken? | No - it separates known ice-bearing from ice-free sightlines at p = 0.00016 on the H2O 3.0 um band. |
| Cost | 430,079,564 B against a 500,000,000 B budget. |

## The story
We built an optical-depth spectrum per sightline from six DR1 bands and benchmarked the ice-residual statistic on known dark clouds: 0.295 vs -0.034 medians, p = 0.00016. The instrument can see ice when ice is there.

## The zero, honestly counted
Against the surrogate-null gate (H2O band g = 1.78), the 616 screened translucent-cloud sightlines produced no claims: the top residuals were 26 physically impossible fits (negative continuum curvature) and 49 above-gate secondary features that failed pattern checks. At the survey's resolving power (3.08 um) the main ice bands are blended anyway - a result the pilot states up front. Verdict: `HONEST NULL`.

Receipts: [`spherex_pilot_receipt.json`] (vendored); long-form [engineering write-up](../spherex-ice.html).
