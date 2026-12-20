---
title: "Can You Erase A Pulsar And Still Find It? (Plain English)"
description: "Plain-English account of SEAM-02: the RFI-clipper sidechannel claim - mask-only recovery - fails under clutter and clustered RFI."
---

# Can you erase a pulsar and still find it?

| Question | Answer |
|---|---|
| The claim we tested | A clipped/erased pulsar can still be recovered from the *clippers own decision pattern* (the mask) - a sidechannel that survives erasure. |
| At clean conditions | Yes: mask-only recovery clears 1.000 while the erased data itself retains 0.01 (erasure fraction 0.9979; Mann-Whitney U = 40,000.0, p = 9.7e-120). |
| The catch | Under 5 RFI spikes/record the mask-only pipeline drops to 0.36-0.53 (k = 10/6/8); clustered storm RFI pushes false-alarm rate to 0.73 against a 0.02 limit. Verdict: `SIDECHANNEL-FALSIFIED`. |
| Why "sidechannel-falsified" | clutter/jitter collapses mask-only recovery below 50% at or below 20 RFI spikes/record, and/or clustered-RFI FAR exceeds 2% after filtering |
| Cost | fully offline: 0 B, 0 attempts; peak memory 647.9 MiB of a 4096 MiB cap; 13 guard-log records. |

## The story
The setup: hide a pulsar in noise at SNR 14 dB with an amplitude clipper at k = 8, erase 99.8% of the record, then try to recover the period using *only* where the clipper fired. With clean data the mask is a perfect witness (1.000 recovery, period error median 0.00391). The statistical control is airtight: 200 realizations, U = 40,000.0, p = 9.7e-120.

## Where it breaks

| RFI spikes/record | k=6 | k=8 | k=10 |
|---|---|---|---|
| 5 | 0.427 | 0.531 | 0.365 |

Clipped against a 2% floor, jitter alone degrades recovery to 0.552 - still usable. Add clustered storms and the FAR explodes: raw 0.873 filtered 0.728 (worst cell) against a 0.02 limit, and even the clean "clock" scenario filters down to 0.253. The mask is not a safe witness: it carries the interference, not just the signal. Fail-closed harness M1-M4 (strict JSON, zero-byte offline, mask-only recovery, post-clip erasure consistency) all hold: 9 checks.

Detail: [engineering page](../engineering/seam-02.html).
