# ASKAP x Gaia DR4 120 ly Earth-Reference Feasibility Audit (M0·M0p) - Engineering Report

*Engineering track. Sibling plain-English track:*
[askap-120ly-earth-feasibility](../plain-english/askap-120ly-earth-feasibility.html) &middot; [Home](../index.html).

Every number below is recomputed at build time from the vendored receipts under `harness/vendor/askap_120ly_feasibility/`; the
generator holds no metric literals. The source audit repo is local-only and the vendored snapshot
is its public record, SHA-256-pinned per file below. This is a calibrated negative feasibility
limit (`STOP_PUBLISH_LIMITS`), not a detection attempt.

## Provenance (vendored snapshot)

| file | bytes | SHA-256 |
|---|---|---|
| `m0_tap_availability.json` | 32,081 | `58baae0e39fe5ef7` |
| `m0_feasibility_receipt.json` | 209,130 | `e3fe8003923ff33f` |
| `m0g_verdict.json` | 9,411 | `c3e369b9aa3b9504` |

## Sample volume and instrument model

The boundary is `120` ly = `36.792` pc, i.e. parallax `>= 27.180` mas, with parallax-over-error
`>= 5` and declination `<= 40` deg. The naive spectral-only cut returns 1,275,501 rows
(87.7x the quality-cut sample); with `ruwe < 1.4 AND phot_g_mean_mag < 20.0` the sample is 14,541 stars, 8,421 of them inside
the reachable declinations (57.9 percent of the quality sample).

Sensitivity: median rms 0.2 mJy per beam, 5 detection sigma, so the published floor is
1.2 mJy; cadence 2 months. Dilution: `S_nu = duty * P_EIRP / (4 pi d^2 max(sig_bw, 288 MHz))`. ASKAP sums total channel power into one continuum pixel; a signal narrower than the 288 MHz channel is diluted by the channel width, not by its own width, so duty cycle multiplies the result.

## Forward model and epoch gating

135 single-transmitter rows and 45 facility-population rows over 5 emitter classes,
3 eras (1950, 2000, 2025), 3 emitter-count brackets and 3 distances. An epoch is
scored `IN_BAND` only if an epoch-active subband overlaps 744-1032 MHz; an envelope that spans the band
with no epoch-active subband inside is `HULL_STRADDLE`, and a class whose envelope never touches
the band is silent.

| era | classes in band | which |
|---|---|---|
| 1950 | 0 | none |
| 2000 | 3 | cellular networks, broadcast TV/FM, aviation military radar |
| 2025 | 2 | cellular networks, aviation military radar |

`1950` is a zero for two unrelated reasons and the receipt separates them by verdict:
`NO_TRANSMITTER_IN_EPOCH` for cellular networks, deep space network (2 classes, no hardware yet) and `OUT_OF_BAND` for
the other 3 (broadcast TV/FM, aviation military radar, planetary radar). Epoch gating is applied per class before any flux is computed, so no
class can borrow a frequency band from a later decade.

Never in band in any era: `DEEP_SPACE_NETWORK, PLANETARY_RADAR`. Hull straddle refused as out of band: `AVIATION_MILITARY_RADAR` / 1950.
In-band subband inventory: cellular networks: LTE Band 13/14 700 MHz public-safety downlink, LTE Band 20 800 MHz (ITU R1) downlink, GSM/UMTS 900 downlink; broadcast TV/FM: UHF TV ITU R1 channels 60-69 (cleared by the 700 MHz refarming); aviation military radar: DME / TACAN ground-to-air (beacon reply), Primary surveillance / secondary air-band.

| emitter class | 1950, 2000, 2025 | 2025 verdict at 10 ly (nominal bracket) |
|---|---|---|
| cellular networks | out of band | in band (1 subband) | in band (3 subbands) | UNCONSTRAINED_BELOW_THRESHOLD |
| broadcast TV/FM | out of band | in band (1 subband) | out of band | OUT_OF_BAND |
| aviation military radar | hull straddle | in band (2 subbands) | in band (2 subbands) | UNCONSTRAINED_BELOW_THRESHOLD |
| deep space network | silent | silent | silent | OUT_OF_BAND |
| planetary radar | out of band | out of band | out of band | OUT_OF_BAND |

Gate ledger (this page never quotes M0PG's own counts; see its verdict receipt):

| gate | verdict receipt | checks run | verdict |
|---|---|---|---|

| M0G | `m0g_verdict.json` | 22 | PASS |
| M0PG | `m0pg_verdict.json` | - | see that receipt |

## Flux and required power

| distance (ly) | brightest single transmitter (mJy) | brightest population total (mJy) | decades below floor | population multiple needed | EIRP for 288 MHz duty 1 (W) | EIRP for 20 MHz duty 0.15 (W) |
|---|---|---|---|---|---|---|
| 10 | 2.28e-08 | 4.32e-03 | 2.44 | 277 | 3.89e+14 | 2.59e+15 |
| 65 | 5.39e-10 | 1.02e-04 | 4.07 | 11,730 | 1.64e+16 | 1.09e+17 |
| 120 | 1.58e-10 | 3.00e-05 | 4.60 | 39,982 | 5.60e+16 | 3.73e+17 |

Best nominal aggregate: 4.32e-04 mJy at 10 ly (cellular networks, 2025, 7,000,000 facilities, source:
order-of-magnitude upper bound on terrestrial base stations) = 0.036 percent of the 1.2 mJy floor. Over all in-band rows the shortfall spans
2.44 to 11.73 decades.

![Left: continuum-diluted flux density on a logarithmic axis against distance in light years for every class and epoch whose subband lands inside the receiver band, thick lines for facility-population totals and thin lines for single transmitters, with the detection floor drawn as a heavy horizontal line and the remaining shortfall marked by a double arrow. Right: bars of how many decades below that floor each bracket sits, grouped by class and coloured by emitter-count bracket.](../assets/askap_120ly_feasibility/feasibility_flux_vs_floor.png)

| figure | bytes | SHA-256 |
|---|---|---|
| `feasibility_flux_vs_floor.png` | 193,066 | `f0ff77b1a18aee76` |
| `feasibility_epoch_band_matrix.png` | 112,021 | `2d9fff6b2cac23dd` |

![Left panel: grid of emitter class against era, each cell labelled in band, out of band, hull straddle or silent, with the number of subbands inside the receiver band written in the cell. Right panel: required isotropic-equivalent radiated power against distance on logarithmic axes for a wide duty-cycle-one signal and a narrow duty-cycled signal, both reaching the detection floor after channel dilution.](../assets/askap_120ly_feasibility/feasibility_epoch_band_matrix.png)

## Why Track C was not executed

`0` of the 180 modelled rows (135 single-transmitter, 45 facility-population) reach the floor, so the run terminates at `STOP_PUBLISH_LIMITS`. The
cross-match arm is not run because a null ASKAP continuum cross-match cannot constrain
Earth-equivalent leakage below the 1.2 mJy floor: every candidate row is already
`UNCONSTRAINED_BELOW_THRESHOLD` (63 rows), and a null carries no information about a signal 2.44 to 11.73
decades under the noise. Asserting `UNCONSTRAINED_ABOVE_THRESHOLD` or a population upper limit
from such a null would overstate the receipt, so it is refused by name in the model
(`gate_claims_constraint`) and graded by M0PG.

## Boundaries and caveats (carried verbatim on both tracks)

- `120` ly is a chosen sample-volume boundary (36.792 pc, parallax `>= 27.180` mas), not a
  universal technosignature horizon.
- Epoch scoping is per-era: in-band class counts are 0 / 3 / 2 for 1950, 2000, 2025;
  `DEEP_SPACE_NETWORK, PLANETARY_RADAR` are never in band in any era, and `AVIATION_MILITARY_RADAR` / 1950 is a hull straddle.
- Per-row epoch columns exist for one polarisation product only, so no cadence or variability
  claim is made; the 2-month cadence is recorded as instrument context only.
- Facility counts are order-of-magnitude upper bounds, and every bracket (low / nominal / high) is
  reported so the reader can see how much of the conclusion survives a pessimistic emitter model.
- A null cross-match below the floor is `UNCONSTRAINED_BELOW_THRESHOLD`; it is not an upper limit and not a null result.

## Determinism and gates

Figures are re-rendered byte-identical from the pinned receipts (`SOURCE_DATE_EPOCH`, fixed PNG
metadata, 150 dpi, 1890×825 px) by `src/m0p_figures.py` in the source repo; pages are re-rendered
byte-identical by `src/m0p_pages.py`. M0PG verifies figure and page byte determinism, receipt-to-page
numeral parity, alt-text hygiene, path-leak freedom and two paired sabotage arms (numeral drift,
decision flip); its own counts live only in `m0pg_verdict.json`.
