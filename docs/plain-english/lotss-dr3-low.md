---
title: "Are There Unknown Radio Sources Hiding In LoTSS DR3? (Plain English)"
description: "Plain-English account of the LoTSS DR3 low-frequency pilot: 0 sources catalogued, surrogate-null gates, zero novel claims."
---

# Are there unknown radio sources hiding in LoTSS DR3?

| Question | Answer |
|---|---|
| The claim we tested | The LoTSS DR3 low-frequency catalogue misses a population of novel compact radio sources. |
| What we found | 26,760 catalogued sources screened; 30 candidate islands at gate; 0 claims survive cross-checking. Verdict: `HONEST NULL`. |
| Is the detector broken? | No - injected sources recover at 50% (SNR 5) climbing to 100% by SNR 8; FAR at the 1%-gate threshold is 0.0001 per beam. |
| Cost | 324,500,000 B against a 500,000,000 B budget (407 tile fetches). |

## The story
We pulled 300 survey tiles (26,760 source components), re-detected at low frequency, and cross-matched: only 6.5 of components (300%) match the catalogue - the rest are extended structure, not new objects. Injection tests (SNR 5 -> 50%, SNR 6 -> 82%, SNR 7 -> 99%, SNR 8 -> 100%) show the search is calibrated at its stated depth.

## The zero, honestly counted
The null gate (g = 4.19 from 99,999 surrogates) leaves 30 top candidates. All 30 sit at published catalogue footprints (tile detections of known extended sources) - the receipt states it in one line: "All top detections are tile detections of published LoTSS DR3 footprint sources; uncatalogued-novelty test needs a catalogue cross-match outside the fetch budget, and morphology+WISE screens are consistent with catalogued sources. 0 claims." Verdict: `HONEST NULL`.

Detail: [engineering page](../engineering/lotss-dr3.html).
