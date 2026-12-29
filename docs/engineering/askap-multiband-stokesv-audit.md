# ASKAP RACS Multi-band Stokes-V Audit (Modules M1-M5) - Engineering Report

*Engineering track. Sibling plain-English track:*
[askap-multiband-stokesv-audit](../plain-english/askap-multiband-stokesv-audit.html) · [Home](../index.html).

Every number below is recomputed at build time from the vendored receipts under
`harness/vendor/askap_multiband/`; the generator holds no metric literals. The source audit repo is local-only;
the vendored snapshot is its public record, SHA-64-pinned per file below.

## Provenance (vendored snapshot)

| file | bytes | SHA-64 |
|---|---|---|
| `m1_ingestion_receipt.json` | 23,550 | `3eb254bf9ae14ff1c7141f7d9aeca53cd5f10d42e12e28f55d0a28d1b9aef7c3` |
| `m1b_cone_receipt.json` | 62,349 | `d10e9eebed990889594439307e19841d35b93b58e6c3db570f93e2be4171b5ef` |
| `m2_crossmatch_receipt.json` | 4,137 | `69345a45c18f9f121850fdfb0f5bb26f3795bd22eeb2a93de612eb26806c5e3e` |
| `m3_spectral_receipt.json` | 2,958 | `8d7ca384e957f33d01f0b1ed7b74304796f02ae5f8d97d90730055d6e47f6cf6` |
| `m4_vetting_receipt.json` | 11,661 | `9aa8741b64aa2f208a13bb9a2e0f8221a1f8579545a86ff468936ef044633344` |
| `m4_vetted_candidates.csv` | 90,480 | `bc849ffea37ee71807bc1e4a4a39b48b3a5db34f77258326bfba3b5fc943e007` |
| `m5_fig_manifest.json` | 1,561 | `919454296e45494e20a9998df66b8dbc89f2c68cbd96e494d77fc3f5c3a77a7e` |

## Pipeline and gates

M1 ingested the three RACS band catalogues over CASDA TAP (low 0 rows at 887.5
MHz, mid 115,065 at 1367.5, high 78,160 at 1655.5); Stokes V was
UNAVAILABLE for mid and UNAVAILABLE for high, so the polarization measurement stays on the
low band and the higher bands supply flux, spectral index and multi-band masking. M1b
supplemented coverage with 30-arcsec cones for all 221 targets (9 mid batches,
9 high batches; 144/134 rows after id-dedup; 49/61
targets covered only by the wide coverage probe; 0 silent truncations). M2 matched at
10.0-arcsec locked radius (171 mid, 160 high matches; median offsets
1.317/1.318 arcsec; masks ALL-3 155, LOW+MID 16, LOW+HIGH 5,
LOW-ONLY 45). M3 fit spectral indices (155 three-band fits, median -1.374, IQR
1.972) and classified 82/37/57/45 as
steep/moderate/flat-or-inverted/low-only-non-detection. M4 vetted all 221 rows under
ordered rules with thresholds |V|/I >= 0.02, snr_I >= 10, |snr_V| >= 5,
snr_VI >= 3:

1. `R1-NOISE-RATIO-ARTIFACT: band_mask == LOW-ONLY and not (snr_i_low >= 10.0 and |snr_v_low| >= 5.0 and snr_vi >= 3.0) -> VETTED-OUT-ARTIFACT-OR-LEAKAGE`
2. `R2-LEAKAGE-FLOOR: |V|/I < 0.02 -> VETTED-OUT-ARTIFACT-OR-LEAKAGE`
3. `R3-TIER1-PULSAR: spectral_class == STEEP-PULSAR-LIKE and alpha_primary <= -1.5 and band_mask in ('ALL-3-BANDS', 'LOW+MID', 'LOW+HIGH') and SNR pass -> TIER-1-PULSAR-CANDIDATE`
4. `R4-TIER1-STELLAR: spectral_class == FLAT-OR-INVERTED and alpha_primary >= -0.5 and band_mask in ('ALL-3-BANDS', 'LOW+MID', 'LOW+HIGH') and (SNR pass or pm_status == ATTACHED) -> TIER-1-STELLAR-COHERENT`
5. `R5-TIER2-AMBIGUOUS: otherwise -> TIER-2-MODERATE-OR-AMBIGUOUS`

Gate ledger (this page never quotes M5G's own counts; see its verdict receipt):

| gate | verdict receipt | checks run | verdict |
|---|---|---|---|
| M1G | `receipts/m1g_verdict.json` | 11 | PASS |
| M2G | `receipts/m2g_verdict.json` | 11 | PASS |
| M3G | `receipts/m3g_verdict.json` | 11 | PASS |
| M4G | `receipts/m4g_verdict.json` | 18 | PASS |
| M5G | `receipts/m5g_verdict.json` | - | - |

## Vetting outcome

| tier | rows |
|---|---|
| TIER-1-PULSAR-CANDIDATE | 27 |
| TIER-1-STELLAR-COHERENT | 3 |
| TIER-2-MODERATE-OR-AMBIGUOUS | 107 |
| VETTED-OUT-ARTIFACT-OR-LEAKAGE | 84 |

Median |V|/I overall is 0.1371; on LOW-ONLY-NON-DETECTION rows it is 0.6167 - a faint-$I$
noise-ratio artifact, not polarized emission. Overall median snr_VI on TIER-2 rows is
0.64.

![Top left: horizontal bars of low-band source counts by RACS band-overlap mask. Bottom left: histogram of angular match offsets to RACS-mid and RACS-high counterparts on a logarithmic count axis, with the locked match radius marked. Right: horizontal bars of the strongest Tier-1 candidates ordered by polarization SNR, coloured by spectral class, each annotated with its spectral index.](../assets/racs_multiband/multiband_coverage_and_top_candidates.png)

Top-15 TIER-1 candidates by snr_VI (alpha from M3, class from M3, mask from M2):

| rank | source | snr_VI | V/I frac | snr_I | alpha | spectral class | band mask |
|---|---|---|---|---|---|---|---|
| 1 | `RACS_0739-37_2812` 15.88 | 0.041 | 15.88 | -1.59 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 2 | `RACS_0822-43_420` 15.59 | 0.185 | 15.59 | -2.83 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 3 | `RACS_1433-69_1079` 15.21 | 0.025 | 15.21 | -3.72 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 4 | `RACS_0144-18_4659` 15.15 | 0.407 | 15.15 | -1.80 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 5 | `RACS_1600-50_2017` 15.12 | 0.242 | 15.12 | -2.67 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 6 | `RACS_1430-68_847` 14.58 | 0.021 | 14.58 | -3.69 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 7 | `RACS_1224-62_1082` 14.05 | 0.058 | 14.05 | -3.60 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 8 | `RACS_1713-50_460` 10.53 | 0.050 | 10.53 | -3.12 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 9 | `RACS_1314-62_4558` 10.26 | 0.073 | 10.26 | -3.38 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 10 | `RACS_1314-62_1291` 9.47 | 0.052 | 9.47 | -2.75 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 11 | `RACS_1550-25_1311` 9.46 | 0.714 | 9.46 | -2.85 | STEEP-PULSAR-LIKE | LOW+HIGH |
| 12 | `RACS_1644-43_1434` 9.31 | 0.100 | 9.31 | -2.36 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 13 | `RACS_1713-50_477` 8.42 | 0.054 | 8.42 | -2.68 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 14 | `RACS_1453-62_2877` 7.48 | 0.034 | 7.48 | -3.00 | STEEP-PULSAR-LIKE | ALL-3-BANDS |
| 15 | `RACS_1404-62_2798` 6.64 | 0.114 | 6.64 | -2.81 | STEEP-PULSAR-LIKE | ALL-3-BANDS |

![Left: scatter of the three-band spectral index against fractional circular polarization on a logarithmic axis, points coloured by M4 vetting tier, with the spectral-class boundaries and the leakage floor drawn as dashed lines. Right: stacked bars of M4 vetting tiers within each M3 spectral class.](../assets/racs_multiband/multiband_spectral_and_vetting.png)

Figures are deterministic 150-dpi (1890x825 px): `docs/assets/racs_multiband/multiband_spectral_and_vetting.png` (135,077 B, SHA-64 `89604b36a187d03f64cc00f4507f8764c2ba39e0ab71afd287c41743b79b7d42`),
`docs/assets/racs_multiband/multiband_coverage_and_top_candidates.png` (188,237 B, `77e98b72bc6f021a239a79e2568d11e72da704c125e6fe9de383ca0389abfa4b`).

## Boundaries and caveats (carried verbatim on both tracks)

- RACS-mid and RACS-high are Stokes $I$ only: the Stokes $V$ tables are `UNAVAILABLE` on CASDA TAP, and the 1655.5 MHz band is `EPOCH-UNAVAILABLE` on all 221/221 target rows.
- The 0.6167 median $|V|/I$ on `LOW-ONLY-NON-DETECTION` rows is a faint-$I$ noise-ratio artifact: 44/45 vetted out; 0 promoted to `TIER-1`.
- Rank 11 (`RACS_1550-25_1311`, $|V|/I$ = 0.714, snr_I = 15.3) clears the floor but is a faint-$I$ ratio case; 5 `TIER-1` rows disagree with frozen-low2 morphology priors (corroboration only); `TIER-2` (107 rows, median snr_VI = 0.64) is an evidence ledger, not a detection claim.

## Determinism and gates

Figures are re-rendered byte-identical from the pinned receipts (SOURCE_DATE_EPOCH=0, fixed
PNG metadata) by `src/m5_figures.py` in the source repo; pages are re-rendered byte-identical
by the scaffold-side build of this file. M5G verifies receipt-to-HTML numeral parity,
caveat presence, alt-text hygiene and path-leak freedom; its own counts live only in
`m5g_verdict.json`.
