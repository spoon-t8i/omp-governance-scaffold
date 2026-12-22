# Audit finding — Exo–IPM scattering as a gatekeeper of narrowband technosignatures

**Studied paper.** Exo–IPM Scattering as a Hidden Gatekeeper of Narrowband Technosignatures, Gajjar, Brown, *The Astrophysical Journal* **999**(2), 210 (published 2026-3-5), doi:10.3847/1538-4357/ae3d33 — retrieved 2026-12-20, pinned in `run/receipts/crossref_work.json`, `paper_999_210.pdf`, `docs/source_extract.md`.

**Audit run.** operator-approved 2026-12-20 ("approve — split ν-first"); seed 20261220; mode `declared_full_grid`; 42,017,280 trials = 38,400,000 Gaussian (20,000/cell) + 3,617,280 real-slice (1,884/cell, capped by 2,832 non-reusable windows). Full grid, controls and deviations: `docs/PREFLIGHT_PLAN.md` §3, §10.

## Erratum (2026-12-21) — findings F7 and F11 retracted

Direct visual verification of the published page — crop `run/receipts/crops/p13_arctan-13.png` (p. 13; the same form appears on pp. 3 and 14) — prints the peak-loss law as **`A × (2/π)·arctan(W0/Δν_sb)`, no square**. Findings **F7** (the printed law is `arctan²`) and **F11** (the paper contradicts its own 6% anchor) are therefore **RETRACTED**. They were our own PDF text-extraction error: `pdftotext`/OCR dropped the Symbol-font `π` glyph and linearised the raised numerator `2`, which manufactures a superscript-2 the page never carried. The manuscript is internally consistent at its own anchor: `(2/π)·arctan(0.1) = 0.0635` ≈ 6% of peak S/N. `docs/source_extract.md` §3.5 carries the erratum at the quoted text; gate `G2` now asserts the printed form and keeps the retracted `arctan²` value only as the failing mutant that keeps the anchor binding. No sweep number moves: the 42,017,280-trial Monte Carlo depends on the Eq. (18)/(21) broadening and the detector, not on the peak-loss prose.

## Peak-retention conventions (anchor: W0 = 1 Hz, Δν_sb = 10 Hz, channel c = 1.0 Hz, Γ = W0 + Δν_sb = 11 Hz)

| convention | value | definition | receipt |
|---|---|---|---|
| continuous peak-density ratio — **the printed law** | 0.06345 (6.35%) | `(2/π)·arctan(W0/Δν_sb)`, no channel window; this is what reproduces the paper's 6% anchor | `G2` |
| bin-centred channel convolution | 0.09797 (9.80%) | analytic 1.0 Hz top-hat convolution of the broadened Lorentzian, normalised as `f(Δν_sb)/f(0)` against the unbroadened `W0 = 1 Hz` line with `f(0) = (4/π)·arctan(1/2) = 0.59033` | `G2` |
| absolute peak-channel power fraction | 0.05779 MC / 0.05783 analytic (5.78%) | fraction of total line power inside one 1.0 Hz top-hat channel with uniform ±c/2 sub-bin scalloping | `G5` |

The three differ by construction, not by error: the convolution row divided by the absolute row is 1.6940 = 1/f(0), the reference-normalisation factor, and the printed law omits the channel window altogether. Any ‘retained peak’ claim must name its convention.

## Verdict on the audited claim

| element of the claim | result | strongest evidence |
|---|---|---|
| narrowband tones are broadened by exo-IPM / stellar-wind plasma | **confirmed** | Eq. (18)/(21) reproduced to 14/14 equation checks; a 10 Hz channel at 0.1 GHz, r = 10 R★ loses 18.1 dB of analytic peak SNR |
| effect is stronger around active M-dwarfs | **confirmed** | `dM_max` broadening ≥ solar and its cliff ≥ solar's at every ν (gate `G11`) |
| effect weakens at higher observing frequency | **confirmed** | Δν_pred 28.09 Hz at 0.1 GHz → 0.042 Hz at 22.5 GHz (ν^(−6/5), fact F1) |
| broadening pushes tones below narrowband SETI thresholds | **true but bounded** | measured cliff ≤ 9.49 dB inside the declared 0–20 dB ladder; the printed (2/π)·arctan law implies at most 7.4 dB (power) more peak loss than the channelised retention anywhere on the grid, while the structured background alone costs +12.72 dB |
| printed peak-loss law usable as a detector prediction | **yes, with a normalisation caveat** | the printed `(2/π)·arctan(W0/Δν_sb)` reproduces its own 6% anchor (6.35%) and stays within 7.4 dB (power) of the channelised retention over the whole grid, but it is a continuous peak-density ratio: read as channel power it is 1.6940× low against the bin-centred convention at the anchor (see the conventions table) |
| our original `arctan²` reading of that law | **retracted 2026-12-21, our extraction artifact** | the artifact exceeds 1 above ν = 2.33 GHz (grid: 5 GHz onward, max 2.34 at 22.5 GHz) and disagrees with the channelised retention by up to 241× — 23.8 dB (48 dB amplitude) at 0.1 GHz — an absurdity that belonged to our extraction, not to the paper |

## The cliff, measured (10 Hz channel, Gaussian leg, SNR ladder 0–20 dB)

| ν (GHz) | Δν_pred (Hz) | analytic loss (dB) | cliff solar (dB) | cliff dM_max (dB) | channelised retention | retracted arctan² artifact | same, normalised |
|---|---|---|---|---|---|---|---|
| 0.1 | 28.09 | 18.14 | none ≤ 20 | none ≤ 20 | 0.1240 | 0.00127 | 0.000513 |
| 0.3 | 7.52 | 8.26 | 7.16 | none ≤ 20 | 0.3866 | 0.0175 | 0.00709 |
| 1.42 | 1.16 | 1.45 | 2.48 | none ≤ 20 | 0.8464 | 0.504 | 0.204 |
| 5 | 0.26 | 0.31 | 1.72 | none ≤ 20 | 0.9644 | 1.74 | 0.705 |
| 10 | 0.11 | 0.14 | 1.65 | 9.49 | 0.9844 | 2.13 | 0.863 |
| 22.5 | 0.04 | 0.05 | 1.61 | 5.96 | 0.9941 | 2.34 | 0.947 |

The last two columns are the RETRACTED extraction artifact, kept so the erratum stays auditable: the artifact stops being a fraction above 2.33 GHz and its normalised form disagrees with the channelised retention by up to 241× (23.8 dB power / 47.7 dB amplitude at 0.1 GHz). The law the page actually prints, (2/π)·arctan(W0/Δν_sb), stays within 7.4 dB (power) of the channelised retention over the whole grid.

Cliff = intrinsic SNR where recovery crosses 0.5. Measured cliff grows at **0.574 dB per 1 dB** of analytic loss (7 bound points, origin-forced fit): a matched detector integrates the broadened profile instead of tracking its peak, so the printed peak-shape law overstates sensitivity loss and sits above the 10·log10 ↔ 20·log10 band. On the real slice no `dM_max` cell crosses at any ν inside the declared ladder (quoted as a bound, never as a number). Cells that *do* cross 0.5 recovery inside 0–20 dB: solar 0.3, 1.42, 5, 10, 22.5 GHz (Gaussian leg) / 1.42, 5, 10, 22.5 GHz (real slice); `dM_max` 10, 22.5 GHz / no ν in the declared grid — every other cell stays below 0.5 recovery at the top of the ladder.

## Thresholds, recomputed

| quantity | Gaussian leg | real slice |
|---|---|---|
| clean-tone detection cliff (10 Hz, unbroadened) | 1.59 dB | 14.31 dB |
| cost of the structured background alone | — | +12.72 dB |
| required SNR, worst `dM_max` arm (10 Hz, worst ν = 0.1 GHz, ΔM = 61.92 dB) | 32.55–63.51 dB | 45.28–76.24 dB |
| false-alarm rate, null controls | 0.000 (ceiling 0.0045) | 0.000 mitigated; 0.178 if a Gaussian threshold is used (178× inflation) |
| positive control, unbroadened tone | recovery 1.000 at 12 dB (target ≥ 0.99) | not run on the real slice; its null control above bounds the false-alarm side |


The map itself is 1920 cells/leg (3840 rows) in `run/receipts/cliff_map.csv`.
## Controls and sabotage arms

- Equation check `G1`: **14 checks, all pass** on the printed Eq. (18)/(21); mutants caught — `M1_freq_exponent_5_6` (6/14 checks fail), `M1b_c2_exponent_6_5` (2/14 checks fail), `M1c_r_over_5_argument` (3/14 checks fail), `M5_piecewise_break_at_5Rstar` (2/14 checks fail).
- `G4` zero-broadening clamp: spread across 0.1→22.5 GHz 0.0145 (flat) vs 0.3615 for the printed law.
- `G5` channelised law by Monte Carlo: 0.05779 vs analytic 0.05783 (rel. err 7.2e-04), i.e. 5.8× the retracted arctan² artifact and 0.911× the printed law.
- `G10` receipt gate: 63 pinned files, tamper arms `M3a_drifted_digest`, `M3b_dropped_entry`, `M3c_missing_root` all caught.
- `G9` data budget: 218,446,012 B on disk vs 524,288,000 B cap; slice zip MD5 True.

Gate status: **11/11 pass** (`harness_receipt.json`); `python3 src/pin_receipts.py --check` exit 0.

## Scope limits

- **GAP-1:** the constant `A` in Eq. (6) is never given numerically in the paper, so absolute broadening comes only from Eq. (18)/(21) (pixel-verified crops `p08_eq18-08.png`, `p10_eq21-10.png`); Eq. (6) is used for shape checks only.
- The paper states no absolute SNR threshold, so the cliff is measured against a declared detection pipeline (128 channels, K = 3 integrations, persistence veto, far-field FAR 1e-3), not against a named survey's published threshold; the *relative* loss is the transferable result.
- Real leg ran 1,884 trials/cell (slice windows are not reused), so its cliffs carry larger MC error and are never quoted without the Gaussian leg beside them.
- **Erratum, our side:** the `arctan²` form quoted throughout the 2026-12-20 run was a PDF extraction artifact (dropped `π` glyph, linearised numerator `2`); the page prints (2/π)·arctan(W0/Δν_sb) = 6.35% at the anchor, matching its own 6%. `G2` reports the retracted value (0.99%) only as the mutant that must *not* match the anchor. Settling the paper's own detector convention still needs a companion release, and none exists (GAP-3).

## Reproduce

```bash
python3 src/harness.py            # 11 gates, exit 0
python3 src/pin_receipts.py --check    # receipt integrity
SWEEP_APPROVED=1 python3 src/sweep.py           # declared grid, nu-first checkpoints
python3 src/make_finding.py            # regenerates this file from run/receipts
```
