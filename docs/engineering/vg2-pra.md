---
layout: default
title: "VG2 Uranus Partial-Release Audit: Engineering Record"
---

# VG2 Uranus partial-release audit - engineering
Question: does the VG2 "early" partial release hide recoverable, publication-grade Uranus observations? Verdict: `HONEST NULL`; claims 0.

![VG2 panel](../assets/pilots/fig_01_vg2_pra.png)
## Provenance (vendored receipts)

| Artifact | Role |
|---|---|
| `harness/vendor/vg2_pra_pilot/run/receipt.json` | verdict + harness tally |
| `harness/vendor/vg2_pra_pilot/run/leg1.json` | latency fingerprint (LHC/UKR) |
| `harness/vendor/vg2_pra_pilot/run/injection.json` | recovery ladder + FAR legs |
| `harness/vendor/vg2_pra_pilot/run/hr60gate.json` | 60 ms null gate |
| `harness/vendor/vg2_pra_pilot/run/nullgate.json` | cadence-pair null gate |
| `harness/vendor/vg2_pra_pilot/run/leg2_claims.json` | vetoed candidate ledger |
| `harness/vendor/vg2_pra_pilot/run/budget_receipt.json` | bytes vs cap |

## Leg 1 - latency fingerprint (real, p < 1e-11)

| Slice | Median ratio | p (exact) |
|---|---|---|
| LHC main | 1.0186 | 0.00029 |
| LHC/UKR | 3.5075 | 0.53 |

The fingerprint is instrumental memory, not science; it anchors the corruption model used downstream.
## Leg 2 - recovery ladder (median clearance vs injected mu)

| mu | 2c repeated-pattern |
|---|---|
| 2.0 | 0.667 |
| 3.0 | 1.000 |
| 4.0 | 1.000 |
| 5.0 | 1.000 |
| 6.0 | 1.000 |

Blank-field leg 2a flat at 0.00; FAR row 2c 0.01; neg-control 0.00. The 60 ms / 6 s cadence pair is reproduced under the SEAM-01 anchor (see that page).
## Null gate + veto ledger
153,600 surrogates, p999 = 2.751; pre-veto candidates 200; rejections: 12815 below bar, 93 broadband, 30087 pattern. Zero survive.
## Controls
- Harness: 8 checks (incl. M1-M4 fail-closed); entail check 12/12 bound, 0 contradictions.
- Budget: 87,067,996 B / 500,000,000 B cap; zero network beyond sanctioned fetches.
## Limits
Single-field release; conclusions bound to the tested corruption model (tau_rx = 60 ms, tau_tx = 6 s).
