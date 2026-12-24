# Pointing-Aware Commensal RFI Ranking — Engineering Report

*Engineering track of this audit. Sibling plain-English track:
[`docs/plain-english/commensal-pointing-rfi-ranker.md`](../plain-english/commensal-pointing-rfi-ranker.html) ·
[Home](../index.html).*

:::important Source status: local-only, pinned by content
The audit repository is **local-only** (no git remote, no GitHub repository, no public URL to link).
Its frozen state is identified by content and commit: `source_head = abfa555405bf33f8aa8fee9fca1ff9311f975b15`,
data content digest `cb5a20743029` (`data_sha256 = cb5a20743029accf75a96c6a31129bd14b8d937518d2dfd601deb34985822df5`),
vendored byte-identically into this site under `harness/vendor/commensal_pointing/` (21 files: 19 audit
artifacts plus this site's `pin.json` and `fig_manifest.json`). Re-pin everything from the source disk with
`./harness/docs_gate.sh --sync-commensal`.
:::

## Abstract

Single-beam piggyback ("commensal") SETI backends ride on survey telescopes and produce no ON/OFF
cadence, so persistence-based interference rejection is unavailable. This audit tests whether the
telescope's **pointing history** can replace it. Five anonymous Breakthrough Listen filtered-baseband
scans totalling `1751123900` bytes (`1.631 GiB`) fall into `3` distinct pointings (`P0`, `P1`, `P2`)
separated by `23.049066°`, `24.142446°` and `1.119999°`. A hit-only candidate backend injects two RFI
classes — sky-localized and slew-persistent — and two logistic rankers are compared at an
**identical, val-locked FAR**: an SNR-only baseline (threshold `9.84618`) and a pointing-aware ranker
(threshold `-1.064843`). Held-out test FAR is `0.016949` for both. Against that matched background,
the pointing-aware ranker reaches test ROC-AUC `0.970339` versus the baseline's `0.495763` (a gap of
`0.474576`), separates localized injections from slew-persistent RFI at AUC `1.0` versus `0.3125`, and
retains `0.25` of the 4 held-out localized injections at the locked cut where the baseline retains
`0.0`. Five causal mutants — coordinate erasure, penalty zeroing, pointing collapse, extreme
multi-pointing injection, and an in-place payload byte flip — break exactly the checks that claim to
depend on the pointing signal, confirming the gain is pointing-driven, not brightness-driven.

## Run environment (`G0_env.json`)

| Field | Value |
|---|---|
| `CUDA_VISIBLE_DEVICES` before probe | unset (`null`) |
| GPUs seen | 2 × `NVIDIA GeForce RTX 5060 Ti` (index 0, 1) |
| Driver (`nvidia-smi` and torch) | `620.85.02` |
| Compute capability | `12.0` |
| Memory per GPU | `16311 MiB` |
| torch / CUDA | `2.11.0+cu128` / `12.8` |
| Python | CPython `3.12.13` |
| Platform | Linux `x86_64`, release `7.4.0-2-cachyos` |

Checks (5): `CUDA_VISIBLE_DEVICES_unset_before_probe`, `nvidia_smi_reports_both_GPUs`,
`both_GPUs_are_RTX_5060_Ti`, `torch_imports_with_cuda`, `torch_sees_all_GPUs` — all `PASS`.

## Provenance and pinning (`G1_pins.json`, `run/preflight/`)

The 5 baseband files come from the Breakthrough Listen Open Data Archive at
`http://blpd0.ssl.berkeley.edu/trappist/` via anonymous HTTP GET (no cookies, tokens, or API keys);
`credentials_used = false`; download budget `2684354560` bytes, `budget_ok = true`.

:::note A receipt quirk stated plainly
`download_receipts.json` records `total_bytes = 2101348672`, but the per-file byte sizes sum to
`1751123900`. The delta, `350224772`, is exactly the size of one scan (`S0`) — the receipt total
double-counts one file. The per-file sum `1751123900` is what the pointings artifact and this page use.
:::

Per-scan identity (`run/preflight/pointings_splits.json` → `scans[]`):

| Scan | File | Bytes | RA (deg) | Dec (deg) | `src_raj` | `src_dej` | Pointing |
|---|---|---:|---:|---:|---:|---:|---|
| `S0` | `blc00_guppi_57807_75598_PKS2134+004_0014.gpuspec.0001.fil` | `350224772` | 324.2744 | 0.7382 | 213705.856 | 4417.52 | `P0` |
| `S1` | `blc00_guppi_57807_75725_DIAG_TRAPPIST1_0015.gpuspec.0001.fil` | `350224778` | 346.6099 | -5.0521 | 230626.376 | -50307.56 | `P1` |
| `S2` | `blc00_guppi_57807_75805_DIAG_TRAPPIST1_OFF_0016.gpuspec.0001.fil` | `350224786` | 347.6149 | -5.5551 | 231027.576 | -53318.36 | `P2` |
| `S3` | `blc00_guppi_57807_75885_DIAG_TRAPPIST1_0017.gpuspec.0001.fil` | `350224778` | 346.6099 | -5.0521 | 230626.376 | -50307.56 | `P1` |
| `S4` | `blc00_guppi_57807_75965_DIAG_TRAPPIST1_OFF_0018.gpuspec.0001.fil` | `350224786` | 347.6149 | -5.5551 | 231027.576 | -53318.36 | `P2` |

:::note Raw `src_dej` header quirk
The FITS-style `src_raj`/`src_dej` header values are **packed sexagesimal in a float**, not degrees:
`-53318.36` means -5° 33′ 18.36″ ≈ -5.5551°, and `4417.52` means 0° 44′ 17.52″ ≈ 0.7382°. The audit
records `raw_src_dej_header_caveat_recorded` as a check so no one reads the packed field as degrees.
The decimal `ra_deg`/`dec_deg` columns above are the decoded values actually used.
:::

`G1` facts: `pin_count = 30`, groups `data_blobs: 5`, `docs: 2`, `preflight: 2`, `products: 12`,
`source: 9`; internal rehash matches the manifest; `sha256sum -c` reports `ok_lines = 30`, `rc = 0`,
zero mismatches; the audit's own leak scan covers 32 files with `hit_count = 0`. Checks (4) all pass.
`run/preflight/SHA256SUMS` carries 30 lines including the 5 payloads and 3 figures.

## Pointing geometry and splits (`G2_pointings.json`, `run/preflight/pointings_splits.json`)

Band geometry is identical across all 5 scans: `nchans = 512`, `fch1 = 2251.28173828125 MHz`,
`foff = -0.3662109375 MHz`, so the band spans `2064.14794921875 … 2251.28173828125 MHz`; each scan
holds `512 × 171008` samples at `tsamp ≈ 0.0003495253333333333 s`, `nbits = 32`, little-endian, with
`finite_fraction = 1.0` over 4096 waterfall rows read per scan (variances `36950995357.54463`,
`36369981321.75578`, `36355863869.26406`, `34706478145.40698`, `34178115850.63118`).

Greedy leading-member clustering at `merge_tolerance_deg = 0.5` (haversine great-circle separation,
scans ordered by `tstart`) yields `pointing_of_scan = {S0: P0, S1: P1, S2: P2, S3: P1, S4: P2}` —
`3` distinct pointings, recomputed independently and matching the declared list. Pairwise pointing
separations:

| Pair | Separation (deg) |
|---|---:|
| `P0|P1` | `23.049066` |
| `P0|P2` | `24.142446` |
| `P1|P2` | `1.119999` |

The minimum pairwise separation, `1.119999°`, clears the 0.5° resolvability threshold. Within-pointing
scan pairs are near-identical in direction (`S1|S3 = 0.05745`, `S2|S4 = 0.001517`), exactly as
clustering predicts. Sequence totals: `total_bytes = 1751123900`, `total_integration_s = 298.858141`,
`tstart_MJD` from `57807.874976851854` to `57807.879224537035`.

**Splits are frequency-only** (`seed = 42`), contiguous in header index, and every split sees all
three pointings (`sees_all_pointings = true` throughout):

| Split | Channels | Header indices | MHz range | Fraction |
|---|---:|---|---|---:|
| `train` | 306 | `[206, 511]` | 2064.14794921875 … 2175.84228515625 | 0.6 |
| `val` | 102 | `[103, 204]` | 2176.57470703125 … 2213.56201171875 | 0.2 |
| `test` | 102 | `[0, 101]` | 2214.29443359375 … 2251.28173828125 | 0.2 |

One guard channel sits in each gap (header index `205` between train/val at `2176.20849609375 MHz`,
index `102` between val/test at `2213.92822265625 MHz`): `n_channels_guarded = 2`,
`n_channels_assigned = 510` of `n_channels_total = 512`, zero channel overlap across splits, guards
lie between their splits, splits+guards tile the band. `on_off_labels_used_as_inputs = false` — the
`_OFF_` filename suffix is never a model or ranker input (`off_suffix_scans_used_as_coordinates_only`
is a gate check). `pointings_splits_byte_identical_on_rebuild` holds: `clock_free_rebuild_byte_identical`.
Checks (10) all pass.

![Pointing slew map with hit overlays: sky-fixed sources repeat at the same celestial position across pointings; local RFI tracks the beam](../assets/pilots/fig1_pointing_slew_hits.png)

## The FAR-locked bake-off (`G3_ranker_physics.json`, `run/ranker/ranker_bakeoff.json`)

Candidate backend: hit SNR floor `100.0`; injections per split `train: 15, val: 8, test: 4` with
effective injected SNR in `[120.0, 320.0]` for both classes (`injection_snr_effective`); quiet channels
per split `train: 30, val: 17, test: 8`. Candidate counts: train `207` (15 localized, 15 persistent,
177 background), val `57` (8/8/41), test `63` (4 localized, 4 persistent, 55 background — so the
held-out test retention denominator is `n = 4`). Slew-persistent injections hit `2` pointings
`16` times and all `3` pointings `11` times (`slew_persistent_injections_by_pointings_hit`).

The pointing-aware ranker is a linear model on standardized features
`[log_peak, n_pointings, spread_deg, off_frac]` (mean `[5.430607, 1.884058, 7.934195, 0.242275]`,
std `[0.73851, 0.706141, 10.841905, 0.203735]`) with weights `[0.945441, -1.828239, -0.709839,
-0.867706, -4.652656]` — persistence terms carry negative weight, brightness positive.

FAR lock (`far_lock_rule`, verbatim): *k = floor(target_val_far × N_val_negatives) (sub-unit budget ⇒
k = 0); cut = nextafter(brightest calibration negative, +∞), stepped past ties, so achieved val FAR = 0
≤ target and only held-out test FAR is measured.* With `val_negatives = 49`, `target_val_far = 0.01`,
the resolution is `0.020408` per negative: both cuts land on `val_far = 0.0`, and both arms are then
measured at the **same** held-out `test_far = 0.01694915254237288` (`test_negatives = 59`), inside the
`max_test_far = 0.02` ceiling.

| Quantity | SNR-only baseline | Pointing-aware |
|---|---:|---:|
| Frozen threshold (val calibration) | `9.84618` | `-1.064843` |
| Val FAR | 0.0 | 0.0 |
| Held-out test FAR | `0.01694915254237288` | `0.01694915254237288` |
| Pooled retention | 0.0 | 0.75 |
| Held-out test retention (`n = 4`) | 0.0 | **0.25** |
| Slew-persistent rejection (pooled) | 1.0 | 1.0 |
| Test ROC-AUC | `0.495763` | **`0.970339`** |
| Test AUC, localized vs real RFI | 0.509091 | 0.968182 |
| Test AUC, localized vs slew-persistent | `0.3125` | **1.0** |

AUC gaps the gate enforces (`auc_gap`, minimum `0.15`): `test = 0.474576`,
`localized_vs_slew_persistent = 0.6875`, `localized_vs_real_RFI = 0.459091`; retention gain
(`retention_gain`): pooled `0.75`, test `0.25`. `deployment_reproduces_from_recorded_inputs`,
`thresholds_frozen_on_val_calibration`, `rankers_compared_at_equal_test_FAR` and
`metrics_recompute_from_recorded_candidates` tie these numbers back to the recorded candidates;
18 checks pass in total.

![FAR-locked bake-off: both arms at equal held-out FAR, retention and AUC side by side](../assets/pilots/fig2_ranker_bakeoff.png)

## Causal mutants inside the audit

`M1_pin_tamper.json` (5 checks, `PASS`): a single byte flipped **in place** at offset `4484` of
`data/blc00_guppi_57807_75598_PKS2134+004_0014.gpuspec.0001.fil` (SHA-256 `c3ccbe3c…ce33`) drives
`G1` to `rc = 1` blaming exactly that file; the `finally`-restore returns `G1` to `rc = 0` and the
clean state re-verifies.

`M2_pointing_collapse.json` (6 checks, `PASS`): a scratch `pointings_splits.json` that collapses all
scans to one pointing and leaks a channel drives `G2` to `rc = 1`, failing
`at_least_two_distinct_pointings`, `declared_pointings_match_recomputation`,
`guard_gaps_lie_between_their_splits`, `pointing_separations_exceed_0p5_deg`, and
`zero_channel_overlap_across_splits`; clean `G2` passes afterwards (`G2_rc_clean = 0`).

`M3_radec_scramble.json` (12 checks, `PASS`): scratch-only coordinate scrambles, no payload write,
`seed = 42`. Permutations over scans `[S0..S4]`:

| Run | Perm | Groups | min sep (deg) | threshold | test AUC | localized-vs-slew AUC | pooled/test retention | rc |
|---|---|---|---:|---:|---:|---:|---|---:|
| clean | — | P0:[S0] P1:[S1,S3] P2:[S2,S4] | 1.119999 | `-1.064843` | 0.970339 | 1.0 | 0.75 / 0.25 | 0 |
| identity | `[0,1,2,3,4]` | same as clean | 1.119999 | `-1.064843` | 0.970339 | 1.0 | 0.75 / 0.25 | 0 |
| inert relabel | `[0,3,2,1,4]` | same grouping | 1.079824 | `-1.064919` | 0.970339 | 1.0 | 0.75 / 0.25 | 0 |
| **erase** | `[0,0,0,0,0]` | P0:[S0..S4] | 0.0 | `-2.124132` | 0.495763 | 0.3125 | 0.0 / 0.0 | 1 |
| random | `[2,0,4,1,3]` | P0:[S0,S2] P1:[S1] P2:[S3,S4] | 1.119999 | `-0.269987` | 0.932203 | 0.8125 | 0.25 / 0.0 | 1 |

Erasing pointing structure (all scans one group, measured separation `0.0`) collapses the ranker onto
the SNR-only baseline exactly (`0.495763` / `0.3125`, retention `0.0`), and `G3` exits `rc = 1` on
`pointing_aware_AUC_beats_SNR_only_decisively`, `pointing_aware_beats_SNR_only_against_real_RFI`,
`pointing_aware_retention_beats_SNR_only_at_locked_FAR`, `pointing_persistence_terms_are_penalised`,
`pointing_separations_resolvable`, `slew_persistent_injections_span_pointings`. The **inert relabel**
is the control that matters: a label-preserving relabel keeps the same grouping, stays byte-identical
in behavior, and passes (`rc = 0`) — so the collapse is caused by destroying *which group each scan
belongs to*, not by the coordinate values themselves. A random bijection keeps separation geometry but
breaks the ON/OFF-suffix correspondence, dropping test retention to `0.0` and tripping
`off_suffix_scans_used_as_coordinates_only` and `sky_localized_injections_are_single_pointing` —
the baseline is blind to the scramble; only the pointing arm cares.

`M4_multipointing_rfi.json` (12 checks, `PASS`): extreme multi-pointing interference, requested
persistence strength `persist_z ∈ [1600.0, 3600.0]`, injected persistent fraction `27/54`
(all spanning 3 pointings, brightness ratio ≥ 5.0 against localized injections in `[120.0, 320.0]`).

| Run | What changes | rc | Pointing AUC / pooled ret | Baseline AUC / pooled ret | Failed checks |
|---|---|---:|---|---|---|
| clean | nothing | 0 | 0.970339 / 0.75 | 0.495763 / 0.0 | — |
| strong | ×20-boosted persistent injections | 1 | 1.0 / 1.0 | 0.936441 / 0.0 | `SNR_only_is_near_chance_without_pointing`, `pointing_aware_AUC_beats_SNR_only_decisively`, `pointing_aware_beats_SNR_only_against_real_RFI`, `slew_persistent_class_spans_all_pointings` |
| penalty_off | persistence penalties zeroed (score-only sabotage) | 1 | 0.495763 / 0.0 | 0.495763 / 0.0 | `pointing_aware_AUC_beats_SNR_only_decisively`, `pointing_aware_beats_SNR_only_against_real_RFI`, `pointing_aware_retention_beats_SNR_only_at_locked_FAR`, `pointing_persistence_terms_are_penalised` |

The `strong` run is honest bad news, and the gate's failure attribution is read carefully: it
**fails** because the boosted interferer is now so extreme that SNR-only also ranks it
(`0.936441`), violating the near-chance condition the clean comparison assumes — and because the
boosted injections saturate the pointing arm at pooled retention `1.0`. This is recorded as
`M4_STRONG_FAILED`, not smoothed over. `penalty_off` is the sharper result: zeroing the pointing
penalties *without touching the injections* drags the pointing arm to bit-identical-with-baseline
(`0.495763` at threshold `-2.124132`), proving the penalty terms — not the data — carry the signal.

`M5_blank_figure.json` (8 checks, `PASS`): a uniform blank PNG ≥ 20 KiB is flagged by
`figures_have_non_uniform_pixel_variance` (`G4 rc = 1`, others green); a stale figure pin is flagged by
`figures_pinned_in_SHA256SUMS` (`rc = 1`); a payload byte flip in the scratch copy trips the stale-pin
control too, and tracked payloads stay untouched.

![RA/Dec scramble ablation: erasing pointing structure collapses the pointing arm onto the baseline; the inert relabel does not](../assets/pilots/fig3_radec_scramble_ablation.png)

## Leak control inside the audit (`LC_leak_control.json`)

5 checks, all `PASS`: `probe_planted`, `scanner_rejects_probe`, `probe_path_flagged`,
`probe_deleted_in_finally`, `tree_clean_after_cleanup`. The clean scan covers `32` files with zero
hits; the planted probe (`leak_probe_local.txt`, pattern ids `agent_state`, `home_parent`, `tmp_root`)
is flagged by path and deleted in the `finally` clause; the tree is clean afterwards. All leak
patterns live in the audit's single scanner — pattern literals are never restated downstream.

## Figure binding (`G4_figures.json`, `fig_manifest.json`)

`G4` (7 checks, `PASS`) verifies the three figures exist, exceed `20480` bytes, show non-uniform pixel
variance, match the summary record's byte counts, are pinned in `SHA256SUMS`, print only certified
metrics, and match the M3 ablation receipt.

| Served asset | SHA-256 | IHDR | Bytes | pixel std | rows w/ variance | unique values |
|---|---|---|---:|---:|---:|---:|
| `assets/pilots/fig1_pointing_slew_hits.png` | `c8d487d75c486d9acf40b51937a6ce297135e74ccb7e29a45212db96e9d2e9f9` | 1642 × 660 | 393574 | 80.8762 | 0.827273 | 256 |
| `assets/pilots/fig2_ranker_bakeoff.png` | `7e8f2e697c546e378638ebb0f40db74eeb71349f49a7e9a89928607ff7fc58ad` | 1277 × 588 | 80389 | 63.7587 | 0.909864 | 256 |
| `assets/pilots/fig3_radec_scramble_ablation.png` | `57a04701084cd7629bbfc58d3230fb70cd9428354de1d120447fd8f3660d9405` | 1480 × 713 | 110733 | 52.9031 | 0.87237 | 256 |

`fig_manifest.json` binds each served PNG to its IHDR pixel geometry (the `FIG-STALE-DIMS` control —
a re-encoded figure with different pixels fails even at identical content), to the `G4` receipt's
bytes/pixel statistics, and to `data_sha256 = cb5a20743029…`, the content digest of the underlying
`G2`/`G3`/`M3` values. Variance floors: `pixel_std ≥ 1.0`, `rows_with_nonzero_variance ≥ 0.5`,
`unique_pixel_values ≥ 64`; all figures clear them at 256 unique values.

`pin.json` records the vendored snapshot: `source_head = abfa555405bf33f8aa8fee9fca1ff9311f975b15`,
`source_local_only = true`, `sums_pin_count = 30`, `tree_digest = b864459f16933756f648a90bea3eff9054fcbf67f0eab131a9ce86037044cd75`,
`manifest_sha256 = 7815f7a206cdc900593bd46bc462ff05f2e0c066024ad72385f42da77f3e0069`. The
`sums_sha256` of each figure matches its served SHA-256 byte-for-byte, and `G4`'s recorded bytes match
`on_disk_bytes` for all three.

## What this site verifies

`src/tools/commensal_pointing_vendor.py` re-derives everything served from the vendored copy:
`--verify-vendor` (21 files byte-identical, every `pin.json` hash recomputed from bytes),
`--check` (receipts internal to bytes; IHDR geometry; fact bindings across G2/G3/M3/G4; the download
arithmetic quirk; the G4 cross-check; served figures byte-identical; `FIG-STALE-DIMS` pixel-vs-IHDR
binding; both published pages). Leak hygiene for text and latin-1 byte scans of the served PNGs is
delegated to the repo's central `src/tools/vendor_scrub.py` — zero duplication of leak patterns.

Five sabotage mutant arms in `harness/docs_gate.sh` each break one binding and must be caught:

| Arm | Sabotage | Expected |
|---|---|---|
| `--mutant-figure-byte-commensal` | flip one byte of a served PNG | caught, `rc = 1` |
| `--mutant-figure-data-commensal` | drift a bound G3 fact under a frozen figure | caught, `rc = 1` |
| `--mutant-pin-stale-commensal` | stale figure SHA in the pin manifest | caught, `rc = 1` |
| `--mutant-fact-drift-commensal` | drift a receipt value out of the vendored copy | caught, `rc = 1` |
| `--mutant-g4-cross-commensal` | break the G4 bytes/summary cross-check | caught, `rc = 1` |

## Limits, stated

Held-out test retention is `0.25` on `n = 4` localized injections — one event. The pooled `0.75`
across `train + val` is the load-bearing number; the `n = 4` slice is reported as what it is.
`0.016949` is the FAR both arms share by construction, not a tuned operating point. Three pointings
and five scans is a small geometry — the ablation evidence is causal but the survey breadth is thin.
The download-receipt total quirk (above) is cosmetic bookkeeping inside the archive receipt and does
not move any measured value. The `_OFF_` suffix is never an input.

## Reproduction

```bash
./harness/docs_gate.sh --sync-commensal         # re-vendor from local-only source + re-pin
python3 src/tools/commensal_pointing_vendor.py --verify-vendor
python3 src/tools/commensal_pointing_vendor.py --check
bash harness/docs_gate.sh                        # full site gate
```

Source commit `abfa555405bf33f8aa8fee9fca1ff9311f975b15`; seed `42`; anonymous archive download,
no credentials; all numerals on this page transcribed from the vendored receipts in
`harness/vendor/commensal_pointing/`.
