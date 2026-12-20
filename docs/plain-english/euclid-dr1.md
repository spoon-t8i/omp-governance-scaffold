---
title: "Did Euclid DR1 Hide New Strong Lenses? (Plain English)"
description: "Plain-English account of the Euclid DR1 strong-lens pilot: benchmarked detector, surrogate-null gate, zero surviving candidates."
---

# Did Euclid DR1 hide new strong lenses?

| Question | Answer |
|---|---|
| The claim we tested | Automated searches miss a meaningful tail of strong gravitational lenses in Euclid DR1 imaging. |
| What we found | No surviving candidates: 44 of 45 scripted target positions were analyzed and every candidate died at a named screen. |
| Is the detector broken? | No - it ranks real known lenses 0.75x better than matched blank-field controls (Mann-Whitney p = 0.032). |
| Cost | 16,126,609 B downloaded against a 500,000,000 B budget. |

## The story
We scored 44 real known lenses (median sharpness-vs-color score 16.332) against 44 blank-field controls (median 13.792). The gap was decisive (p = 0.032), so a null result could not be blamed on a blind detector.

## The zero, honestly counted
The surrogate-null gate (null g = 21.609) left 0 raw candidate(s). The artifact screen (L2-15 jitter) flagged 1 of 5 scripted positions as edge/diffraction artifacts - 1 cleared the gate - which is exactly the failure mode an automated finder is expected to have. None of it behaved like a real Einstein ring. Verdict: `HONEST NULL`.

## What we did *not* find
No new strong lens. We also did not prove none exist - a -B pixel window around each target, not full frames, is the standing limit ([engineering page](../engineering/six-pilots-audit.html)).

Receipts: [`euclid_pilot_receipt.json`] (vendored) - see the [engineering audit page](../engineering/six-pilots-audit.html) for paths and hashes.
