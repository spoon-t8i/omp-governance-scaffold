# Audit finding — Exo–IPM scattering as a gatekeeper of narrowband technosignatures

**Studied paper.** Exo–IPM Scattering as a Hidden Gatekeeper of Narrowband Technosignatures, Gajjar, Brown, *The Astrophysical Journal* **999**(2), 210 (published 2026-3-5), doi:10.3847/1538-4357/ae3d33 — retrieved 2026-12-20, pinned in `run/receipts/crossref_work.json`, `paper_999_210.pdf`, `docs/source_extract.md`.

**Audit run.** operator-approved 2026-12-20 ("approve — split ν-first"); seed 20261220; mode `declared_full_grid`; 42,017,280 trials = 38,400,000 Gaussian (20,000/cell) + 3,617,280 real-slice (1,884/cell, capped by 2,832 non-reusable windows). Full grid, controls and deviations: `docs/PREFLIGHT_PLAN.md` §3, §10.

## Verdict on the audited claim

| element of the claim | result | strongest evidence |
|---|---|---|
| narrowband tones are broadened by exo-IPM / stellar-wind plasma | **confirmed** | Eq. (18) reproduced to 14/14 equation checks; a 10 Hz channel at 0.1 GHz, r = 10 R★ loses 18.1 dB of analytic peak SNR |
| effect is stronger around active M-dwarfs | **confirmed** | `dM_max` broadening ≥ solar and its cliff ≥ solar's at every ν (gate `G11`) |
| effect weakens at higher observing frequency | **confirmed** | Δν_pred 28.09 Hz at 0.1 GHz → 0.042 Hz at 22.5 GHz (ν^(−6/5), fact F1) |
| broadening pushes tones below narrowband SETI thresholds | **true but bounded, and not by the published amount** | measured cliff ≤ 9.49 dB inside the declared ladder, versus up to 24 dB (48 dB in the amplitude convention) implied by the printed arctan² law |
| published peak-loss law can be used as a detector prediction | **rejected** | printed arctan² exceeds 1 above ν = 2.33 GHz (grid: 5 GHz onward, max 2.34 at 22.5 GHz), and its normalised form is off by up to 241× — 23.8 dB — at 0.1 GHz and is not the paper's own 6% anchor (finding F11) |

## The cliff, measured (10 Hz channel, Gaussian leg, SNR ladder 0–20 dB)

| ν (GHz) | Δν_pred (Hz) | analytic loss (dB) | cliff solar (dB) | cliff dM_max (dB) | channelised retention | printed arctan² | printed arctan²/normalised |
|---|---|---|---|---|---|---|---|
| 0.1 | 28.09 | 18.14 | none ≤ 20 | none ≤ 20 | 0.1240 | 0.00127 | 0.000513 |
| 0.3 | 7.52 | 8.26 | 7.16 | none ≤ 20 | 0.3866 | 0.0175 | 0.00709 |
| 1.42 | 1.16 | 1.45 | 2.48 | none ≤ 20 | 0.8464 | 0.504 | 0.204 |
| 5 | 0.26 | 0.31 | 1.72 | none ≤ 20 | 0.9644 | 1.74 | 0.705 |
| 10 | 0.11 | 0.14 | 1.65 | 9.49 | 0.9844 | 2.13 | 0.863 |
| 22.5 | 0.04 | 0.05 | 1.61 | 5.96 | 0.9941 | 2.34 | 0.947 |

The printed arctan² column is not a fraction above 2.33 GHz, and its normalised form disagrees with the channelised retention by up to 241× (23.8 dB power / 47.7 dB amplitude at 0.1 GHz); the paper's own linear Lorentzian form stays within 7.4 dB (power) over the whole grid.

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
- `G5` channelised law by Monte Carlo: 0.05779 vs analytic 0.05783 (rel. err 7.2e-04), i.e. 5.8× the printed arctan² value.
- `G10` receipt gate: 63 pinned files, tamper arms `M3a_drifted_digest`, `M3b_dropped_entry`, `M3c_missing_root` all caught.
- `G9` data budget: 218,446,012 B on disk vs 524,288,000 B cap; slice zip MD5 True.

Gate status: **11/11 pass** (`harness_receipt.json`); `python3 src/pin_receipts.py --check` exit 0.

## Scope limits

- **GAP-1:** the constant `A` in Eq. (6) is never given numerically in the paper, so absolute broadening comes only from Eq. (18)/(21) (pixel-verified crops `p08_eq18-08.png`, `p10_eq21-10.png`); Eq. (6) is used for shape checks only.
- The paper states no absolute SNR threshold, so the cliff is measured against a declared detection pipeline (128 channels, K = 3 integrations, persistence veto, far-field FAR 1e-3), not against a named survey's published threshold; the *relative* loss is the transferable result.
- Real leg ran 1,884 trials/cell (slice windows are not reused), so its cliffs carry larger MC error and are never quoted without the Gaussian leg beside them.
- **F11 (paper-internal):** `arctan²(0.1) ≈ 6%` is false as written — arctan² gives 0.99%, the linear Lorentzian (2/π)·arctan gives 6.35%. Both are implemented; settling which one the authors intended requires their detector definition, and no companion code, arXiv manuscript, or Zenodo/GitHub release exists for this paper.

## Reproduce

```bash
python3 src/harness.py            # 11 gates, exit 0
python3 src/pin_receipts.py --check    # receipt integrity
SWEEP_APPROVED=1 python3 src/sweep.py           # declared grid, nu-first checkpoints
python3 src/make_finding.py            # regenerates this file from run/receipts
```
