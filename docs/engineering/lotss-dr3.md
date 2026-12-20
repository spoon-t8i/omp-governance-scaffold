---
layout: default
title: "LoTSS DR3 Low-Frequency Novel-Source Search: Engineering Record"
---

# LoTSS DR3 low-frequency search - engineering
Question: does LoTSS DR3 miss a population of novel compact low-frequency sources? Verdict: `HONEST NULL`; claims 0.

![LoTSS panel](../assets/pilots/fig_02_lotss_dr3.png)
## Provenance

| Artifact | Role |
|---|---|
| `harness/vendor/lotss_dr3_pilot/run/summary.json` | survey stats + completeness |
| `harness/vendor/lotss_dr3_pilot/run/inject_gate.json` | injection recovery + FAR |
| `harness/vendor/lotss_dr3_pilot/run/leg2_candidates.json` | candidate ledger (summary) |
| `harness/vendor/lotss_dr3_pilot/run/harness_receipt.json` | harness tally + digests |

## Method
- 300 tiles -> 26,760 components; cross-match matched_frac = 0.065000 (6.5%).
- Re-detection at low frequency; surrogate null gate g(p99) = 4.190 from 99,999 surrogates; FAR(theta>=5) = 0.0001 per beam.

## Completeness ladder

| SNR | recovered fraction |
|---|---|
| 5 | 0.50 |
| 6 | 0.82 |
| 7 | 0.99 |
| 8 | 1.00 |

## Candidate disposition
30 gate survivors, all at catalogue footprints - receipt note: "All top detections are tile detections of published LoTSS DR3 footprint sources; uncatalogued-novelty test needs a catalogue cross-match outside the fetch budget, and morphology+WISE screens are consistent with catalogued sources. 0 claims." Claims: 0.
## Controls
- Harness 7/7; budget 324,500,000 B of 500,000,000 B (407 tile fetches); harness_sha256 e92f8668dac3de95...
## Limits
Compact-source definition; extended structure deliberately excluded from "novel" bookkeeping.
