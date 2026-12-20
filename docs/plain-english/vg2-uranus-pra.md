---
title: "The Uranus Data We Could Not Use: A Partial-Release Audit (Plain English)"
description: "Plain-English account of the VG2 Uranus partial-release audit: real latency structure found, zero usable observations recovered."
---

# The Uranus data we could not use

| Question | Answer |
|---|---|
| The claim we tested | A partial data release (VG2 "early" products) hides recoverable, publication-grade Uranus observations. |
| What we found | Real instrumental structure, yes - 0 usable observations. Verdict: `HONEST NULL`. |
| The surprising part | The latency signature is 3.51x stronger in the UKR subsidiary archive than in the main one, p = 0.00029. |
| Cost | 87,067,996 B against a 500,000,000 B budget. |

## The story
We audited the release like flight-data recorders: timing, gaps, switching artifacts. The "lead-time" fingerprint is real (median ratio 1.02x main archive, p = 0.00029; 3.51x in the UKR branch, p = 0.53) - the archive does carry instrumental memory of how it was taken. But real structure is not a discovery: the science leg had to show injected signals could be *recovered* through the releases corruption, and they could not.

## The recovery ladder (median clearance of injected signals)

| Injected width | Repeated-pattern leg | Blank-field leg |
|---|---|---|
| 2.0 | 0.667 | 0.000 |
| 3.0 | 1.000 | 0.000 |
| 4.0 | 1.000 | 0.000 |
| 5.0 | 1.000 | 0.000 |
| 6.0 | 1.000 | 0.000 |

The pattern leg wakes up at its own injection scale (control FAR 0.01, blank-field leg flat at 0.00) - the pipeline sees what is really there and hallucinates nothing. But at high cadence (60 ms) the releases own corruption erases clearance; the null gate (153,600 surrogates, p999 = 2.75) plus vetoes killed all 200 raw candidates: 12815 below the p999 bar, 93 broadband (solar/UKR pattern), 30087 repeating artifacts. Claims: 0.

## What we did *not* find
No recoverable observations. The latency fingerprint says "this archive was made by a machine with rhythm" - not "there is science in the gaps". Full detail: [engineering page](../engineering/vg2-pra.html).
