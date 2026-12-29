# Earth-Reference Radio Observability Manifest: Power, Capability, and Detectability at 10/65/120 ly

*Engineering track. Sibling plain-English track:*
[earth-radio-observability-manifest](../plain-english/earth-radio-observability-manifest.html) &middot; [Home](../index.html).

Machine-emitted from five pinned artifacts &mdash; `nb1_feasibility_receipt.json`, `nb2_drift_recovery_receipt.json`, `m0_feasibility_receipt.json`, the head-free `gate_tally.json`, and `ledger.json` &mdash; all vendored byte-identical under `harness/vendor/earth-radio-manifest/`; gate verdicts contribute counts only (VENDOR-NO-HEAD: a vendored artifact must never carry the HEAD of the repo that vendors it). Every numeral on both tracks is rendered by `src/tools/erm_publish.py` from these artifacts or from arithmetic on receipt values; `--check` byte-reproduces this page and `src/tools/gates_earth_manifest.py` re-derives every count.

## The question, and the three things it conflates

Could the pinned Earth-reference transmitter inventory be detected at 10, 65, and 120 ly? Three different questions ride on that:

1. **Emitted power** (EIRP of the transmitter inventory) &mdash; a property of the source.
2. **Instrument capability** (SEFD, bandwidth, integration time) &mdash; a property of the receiver: the continuum floor is set by the radiometer equation `S_min = SEFD x SNR / sqrt(N_ch x B x tau)`, so halving bandwidth or integration time raises the floor; at fixed bandwidth a 300 s vs 60 s pair differs by sqrt(300/60) = 2.23607 (measured ratio on the pinned band: 2.236, floor 2.444e+00 Jy at 300 s vs 5.465e+00 Jy at 60 s).
3. **Detectability** (per cell, per state) &mdash; a property of the source *and* receiver *and* beam. Emitted power is not capability, and neither is detectability.

![Detectability ladder: carrier-regime flips versus wideband-envelope flips per distance, beside the required 288 MHz EIRP versus distance with inverse-square attenuation factors] (../assets/earth-radio-manifest/erm_detectability_ladder.png)

## Continuum track: what the wideband survey would need (ASKAP 288 MHz channel)

| distance (ly) | flux falls by | max aggregate flux (mJy) | max single transmitter (mJy) | required EIRP, duty 1 (W) | aggregate shortfall ratio |
|---|---|---|---|---|---|
| 10 | x1 | 4.322e-03 | 2.278e-08 | 3.887e+14 | 2.777e+02 |
| 65 | x42.25 | 1.023e-04 | 5.392e-10 | 1.642e+16 | 1.173e+04 |
| 120 | x144 | 3.001e-05 | 1.582e-10 | 5.598e+16 | 3.998e+04 |

Decision: `STOP_PUBLISH_LIMITS` &mdash; the instrument cannot constrain this inventory, so the limits statement is the publication and no candidate list is manufactured from sub-floor cells. The shortfall ratio column is the honest magnitude: the required EIRP grows with the square of distance (attenuation factors derived from the receipt distances), and at 120 ly the required EIRP is x144 the 10 ly value.

## Narrowband carrier track: the coherent-regime flips (2.79 Hz channels)

A coherent carrier concentrated into the `1 Hz` channel with power fraction 0.5 (conservative -3 dB) is a different regime. Wideband envelope (Regime A, 45 cells): 0 cells flip to detectable, while 15 gain narrowband coverage and stay under the floor &mdash; the pinned kHz-MHz bandwidths dilute per-channel flux below the continuum floor. Carrier regime (Regime B, 12 cells): flips to detectable 4 at 10 ly, 2 at 65 ly, 0 at 120 ly. A coherent carrier changes the answer only up close.

| regime | cells | flips to detectable | note |
|---|---|---|---|
| wideband envelope (A) | 45 | 0 | 15 coverage gains, none cross the floor |
| carrier regime (B) at 10 ly | 4 | 4 | the only distance where carrier cells cross threshold |
| carrier regime (B) at 65 ly | 4 | 2 | the only distance where carrier cells cross threshold |
| carrier regime (B) at 120 ly | 4 | 0 | under threshold at this distance |

## Drift-compensation track: bounded versus ideal, per distance

Planetary rotation drifts the carrier by up to 3.392e-02 m/s^2 of radial acceleration - a drift RATE that does not decay with distance. Processing cannot rescue cells whose flux is already below the floor; that is the whole ledger of this track.

![Drift recovery ladder: bounded and ideal drift-compensated flips per distance and integration time] (../assets/earth-radio-manifest/erm_drift_recovery_ladder.png)

| distance (ly) | cells | bounded 60 s | bounded 300 s | ideal 60 s | ideal 300 s |
|---|---|---|---|---|---|
| 65 | 120 | 0 | 0 | 0 | 4 |
| 120 | 120 | 0 | 0 | 0 | 0 |

Across 240 recovery cells the bounded search rescues 0 + 0 flips at 65, 120 ly; the ideal oracle 4 + 0 - and even the oracle finds nothing at 120, because there the flux itself is gone. The locked bounded convention, verbatim from the receipt:

```text
L = min(sqrt(max(1, |nu_dot|*t_dump/delta_nu_ch)) * sqrt(1 + g_scallop_worst), L_uncorrected); inter-dump drift aligned across t_dump = 18.25 s integrations; the nu_dot=0 grid template bounds the search at no-worse-than-UNCORRECTED
```

(dump alignment at `t_dump = 18.25 s`; the nu-dot=0 grid template bounds the search at the scallop penalty, which is why bounded is not free even at zero drift.)

## Evidence-state vocabulary (what a null can and cannot mean)

| state | occurrences (this manifest's matrices) | meaning |
|---|---|---|
| `ABOVE_INSTRUMENT_THRESHOLD` | 6 | predicted signal exceeds the noise floor: a detection would have been expected if it were present |
| `DETECTABLE_IF_ILLUMINATED` | 8 | the beam would see it only if the target were in the beam at the time |
| `NO_TRANSMITTER` | 18 | this class emits nothing in this band in this era: nothing to hear even in principle |
| `OUT_OF_BAND` | 225 | the instrument does not observe this frequency at all |
| `UNCONSTRAINED_BELOW_THRESHOLD` | 394 | the predicted signal is under the noise floor: a null here cannot exclude anything |

No cell in any matrix is an observed detection of anything; the vocabulary above is the strongest claim any cell supports. **Silence at a floor that could not have heard is uninformative, not absence** &mdash; `UNCONSTRAINED_BELOW_THRESHOLD` cells constrain nothing.

## Failure ledger: what broke, and what now refuses to let it break again

1. SEFD unit-conversion blow-up (bandwidth unit confusion) inflated one instrument's system noise by a factor of tens. Caught by the physics-bounds mutant SEFD-PHYSICS-BLOWUP, which injects an unphysical SEFD and must be refused.
   Commits: `bl@9fec9ce`, `bl@660cf6c`; guard: NB1G mutant SEFD-PHYSICS-BLOWUP.
2. The nu-dot=0 grid point pays the worst-case scallop loss: the bounded bound carries the sqrt(1 + g_scallop_worst) factor even at zero drift. The locked convention is reproduced verbatim from the receipt above; NB2G re-derives every bounded bound and the nu-dot-distance invariance of drift itself.
   Commits: `bl@e141219`; guard: NB2G nu-dot-distance-invariance + bounded-bound recomputation.
3. VENDOR-NO-HEAD: vendoring a verdict that embeds its own repository HEAD creates a self-reference loop (the vendored digest moves whenever the vendoring commit moves). Vendored artifacts here carry no HEAD; gate verdicts contribute counts only, via the head-free tally, and the ERMG vendor-head-free check enforces it.
   Commits: `bl@9ebb670`, `scaffold@8a801a2`; guard: ERMG vendor-head-free + vendor-byte-identical-to-source.
4. Spine checkpoint refused on three HORIZON_STALE caps plus a state-file size cap; resolved by re-measurement, an archive roll-up under the token budget, and a bounds re-stamp, not by bypassing the gate. The refusal mechanism is the guard.
   Commits: `spine@7a57a8a`; guard: spine bound_check horizon + spine_check.
5. M0P returned STOP_PUBLISH_LIMITS: no Track-C candidate was manufactured from sub-floor cells; the limit statement itself is the publication. M0G decision-parity pins the decision string end to end.
   Commits: `askap120ly@80b94e0`; guard: M0PG decision-parity (decision=STOP_PUBLISH_LIMITS).
6. Epoch-hull law: HULL_STRADDLE is not IN_BAND; band overlap is a (class x epoch) predicate and consumers read the published predicate rather than recomputing it from diluted flux. M0G era-verdict-split and epoch-band-expectation hold the line.
   Commits: `scaffold@1302bcc`; guard: M0G era-verdict-split + epoch_band_expectation.
7. kramdown degrades header-only tables to em-dash rows; the table-rows law (blank-line separated, data row present after separator) is enforced on every markdown table by the docs gate and by ERMG table-rows-law-pages.
   Commits: `racs@c69c893`; guard: docs_gate table-rows law + ERMG table-rows-law-pages.
8. Lowercase placeholder keys escaped the uppercase-only normalize prepass and shipped unresolved; the guard now rejects any unresolved brace token on the rendered page regardless of case (ERMG no-unresolved-placeholders).
   Commits: `racs@c69c893`; guard: pages-fully-rendered guard + ERMG no-unresolved-placeholders.
9. A HEAD-moving fix needs a re-pin cycle, not an amend: receipt digests were re-pinned to the post-fix audit commit rather than rewritten in place, keeping the seal history auditable (the same cycle this manifest's vendor digests follow).
   Commits: `scaffold@88dfb34`; guard: vendor digest pair (docs_gate enrollment idiom).

## Gate ledger (counts only; verdicts are never vendored)

| gate | checks | failed | controls accepted | mutants caught | paired |
|---|---|---|---|---|---|
| M0PG | 27 | 0 | 2 | 2 | 2 |
| NB1G | 18 | 0 | 7 | 7 | 7 |
| NB2G | 22 | 0 | 4 | 4 | 4 |
| NBPG | 20 | 0 | 2 | 2 | 2 |

## Provenance digests (sha256 of each vendored artifact)

```text
ab143098cc1664974b4228b5564cbc172d2e6e7c6cc7f502c53ed8632d97530a  erm_fig_manifest.json
c16f36ff4e66b3c07d22528ab3e2aaa7e4b2b4ce385fc2fba9544e70bdd4391e  gate_tally.json
eb3d4f48c09a719fc4d6456890ca79cfd184d9ffde3cf5d8ce9628c6adea2b3c  ledger.json
e3fe8003923ff33f627dfbce960b9e0ee57402a7a164a48d21b7dc725763077e  m0_feasibility_receipt.json
0b0c6d09f9e5980e48fd3119c6412229cdb897de58421b384643d9b37c2d3fbc  nb1_feasibility_receipt.json
012e015e24498085a659e3ade14f12d25cbb586b674a6c788542ddeadd8f9640  nb2_drift_recovery_receipt.json
```

Figures are deterministic (same bytes every run): `erm_detectability_ladder.png` 1890x825 @ 150 dpi, `erm_drift_recovery_ladder.png` 1890x825 @ 150 dpi; digests pinned in `erm_fig_manifest.json`.

Verdict artifacts and receipts live in the audit repos; the figures above carry zero hand-typed numerals, and the paired ERMG mutants (NUMERAL-DRIFT, DECISION-FLIP) prove the numerals on this page and the bounded-versus-ideal rescue counts both move when, and only when, the underlying receipts move.
