# SETI Broadband & Pulse-Train FAR-Locked Bake-Off — Engineering Log

*Engineering track of one audit; the 12th-grade track is
[here](../plain-english/seti-broadband-far-bakeoff.html) — switch between them any time ·
[Home](../index.html).*

**Source status: local-only.** The audit repository has **no git remote**: no public URL for it
exists, and none is invented here. Every number below is bound to machine-readable receipts copied
byte-for-byte out of that tree at commit `67f23961e516b1924ecf1d9419e47c42ca2c15d8` into
`harness/vendor/seti_far/` on this site, and this site's docs gate re-derives those numbers from the
vendored bytes instead of trusting this prose (§Provenance & Reproduction).

:::important Receipts-only numerals, no derived arithmetic
Every value here is read out of `run/receipts/G0_env.json`, `G1_pins.json`, `G2_splits.json`,
`G3_bakeoff_physics.json`, `G4_figures.json`, `LC_leak_control.json`, `M1_pin_tamper.json`,
`M2_temporal_leak.json`, `M3_far_trap.json`, `M4_zero_dm_trap.json`, `M5_cliff_figure_trap.json`,
plus
`run/preflight/SHA256SUMS`, `run/preflight/download_receipts.json`, `pin.json` and
`fig_manifest.json`, and cross-checked against the audit's own `SHA256SUMS` manifest. Where a
receipt
stores no number, this page says so: no ratios, gaps, slopes or per-octave arithmetic are quoted,
because none of those are receipts — and the audit's own `M3_far_trap` receipt exists to punish
exactly
that kind of fabricated summary statistic.
:::

## Abstract

Two GBT/TRAPPIST-1 baseband filterbanks (`350,224,778` B on-source, `350,224,786` B off-source,
`700,449,564` B paired — `26.09` % of the pre-declared `2,684,354,560` B budget) become `21,376`
tiles
of `128x64` (time × frequency) over `2,672` raw time blocks (`total_blocks`), of which `2,607`
become tiles (`used_blocks`), `64` sit in
guard blocks (`guard_blocks_total`) and 1 is a tail block (`tail_blocks`) —
`coverage_accounting_exact`
stores all four. A block lasts `0.044739242666666665` s
(`guard_gap_in_absolute_seconds.block_duration_s`); `guard_gap_respected` passes on the clean tree
with
the `32 blocks` gap, and `M2`'s staged-tree `guard_report` is what publishes the same gap in
seconds —
`train_to_val_seconds` `1.431656` and, after the sabotage, `val_to_test_seconds` `−18.969439` at
`val_to_test_blocks` `−424`. Block indices alone are therefore not the contract, and the honest
control
is `M3`: its `g3_rejects_sabotage` stores `g3_returncode` 1 while `honest_arms_under_ceiling` and
`clean_state_restored` show the untouched arms back inside the ceiling. `M5` is the figure-side
mutant —
`g4_rejects_blank_figure` (rc 1) plus `variance_and_pin_checks_failed` naming `size_above_min_*`,
`pixel_variance_*` and `pinned_*` — and the site's own `FIG-RECEIPT-CROSS` row extends the binding
one
step further, re-deriving the served cliff figure's pixel digest against `data_sha256`
(`091d2868e05c063f…`) over the cliff payload in `run/receipts/G3_bakeoff_physics.json`.

:::important What "caught" means in these receipts
Every mutant receipt stores `caught` true beside the gate's own non-zero return code
(`g1_returncode` 1, `g2_returncode` 1, `g3_returncode` 1, `g4_returncode` 1) and a
`clean_state_restored` check whose restored return code is back to 0. One mutant therefore proves
two
things at once: the gate fails on the staged tree, and the same gate goes green again once the
tree is
restored. `M1` adds the sharper half of that proof — `failure_attributed_to_victim` requires the
failure to name the single blob that was touched, so a green mutant row cannot come from an
unrelated
breakage.
:::

## Run environment (`G0` — 8 checks)

| Item | Value | Check |
|---|---|---|
| GPUs | 2 × `NVIDIA GeForce RTX 5060 Ti`, `16311` MiB each, driver `620.85.02` | `two_gpus_recorded`, `gpu_model_matches`, `torch_sees_both_gpus` |
| `nvidia-smi` | `returncode` `0` | `nvidia_smi_ok` |
| Torch CUDA build | `torch_cuda_build` `13.2` (`torch` `2.16.0+cu132`, `cudnn` `92801`, python `3.13.13`) | `torch_cuda_build_present` |
| Kernel | `7.4.0-2-cachyos` on `x86_64` | `stack` block, `no_wall_clock` |
| Environment | `CUDA_VISIBLE_DEVICES` `null` before the probe | `cuda_visible_devices_unset_before_probe` |
| Clock | `clock_free` true | `no_wall_clock` |

The bound row is the CUDA **build** string rather than a driver banner: a driver upgrade moves the
banner, the pinned environment does not.

## Inputs, pins and the download budget (`G1` — 13 checks)

`run/preflight/SHA256SUMS` holds `20 SHA-256 lines` covering `20 files pinned`, `700,990,564` B in
total,
and the manifest itself is pinned (`d6ef94241071bd67…` in `pin.json`). Both baseband filterbanks
arrive by
anonymous HTTP GET from the Breakthrough Listen open-data archive —
`run/preflight/download_receipts.json`
states the `authority`, the `budget_bytes` `2,684,354,560`, `budget_used_pct` `26.09`, `pin_count`
2, each
file's `http_status` 200 and `content_length`, and its full native header; the only checksum of record is
the pinned SHA-256. The remaining check names carry the governance: `all_tracked_pinned`,
`sha256_matches`,
`sha256sum_c_cli_clean`, `download_budget_respected`, `http200_evidence_intact`, `manifest_format`,
`manifest_paths_repo_relative`, `manifest_present`, `minimum_two_pins`, `native_header_recorded`,
`no_stale_manifest_entries`, `leak_exemptions_bounded`, `zero_path_leaks`.

## Tiles, splits and the guard gap (`G2` — 22 checks)

| On-source header `57807_75725` (role `on_source`) | Value |
|---|---|
| `tsamp_s` | `0.0003495253333333333` |
| `fch1_mhz` | `2251.28173828125` |
| `foff_mhz` | `-0.3662109375` |
| `nchans` | `512 channels` |
| `nsamples` | `171,008` |
| `tobs_s` | `59.77162820266666` |
| tile | `128x64`, `tile_duration_s` `0.044739242666666665`, `tile_bandwidth_mhz` `23.4375` |

Tiles per split: `14,600` train, `3,128` val, `3,128` test — the test arm is small enough that one
tile is one false alarm in `3,128`, which is exactly why the FAR is reported as a rate rather than a
percentage. Split boundaries never share an absolute time interval
(`split_absolute_time_intervals_disjoint`, `scan_time_intervals_disjoint`), tile intervals inside
a split
are non-overlapping (`tile_sets_disjoint`: `train/test`, `train/val` and `val/test` all `0`), the
header
rows are validated per file (`header_sanity_T1_0015.gpuspec.0001.fil`,
`header_sanity_FF_0016.gpuspec.0001.fil`, `all_headers_sane`: `problems` `[]`), the tile geometry is
checked by reconstruction (`tiles_non_overlapping_by_construction`: `dtype` `float32`, `n_time`
`128`,
`n_freq` `64`, `stride_time` `128`, `stride_freq` `64`, `overlap_tiles` `0`), and
`tile_counts_match` /
`timeline_rebuild_matches` (`rebuilt` `2672`, `recorded` `2672`) tie the tile pile back to the block
timeline.

![Signal zoo: waterfalls of the injected classes and the quiet reference](../assets/pilots/fig1_signal_zoo_waterfalls.png)

**Figure 1 — the signal zoo.** Waterfall panels for each injected class alongside the quiet
off-source
reference; the archive is unchanged, so the only thing that varies is what was planted.

## The FAR lock and the bake-off (`G3` — 21 checks)

| Arm | Locked threshold (val FAR `0.001`) | Test FAR | Recall A / B / C | Test AUC |
|---|---|---|---|---|
| `cnn` | `0.589175` | `0.017263` | `0.846547` / `0.992008` / `1.000000` | `0.975023` |
| `conv` (dedisperse + matched filter) | `59.064533` | `0.006714` | `0.106138` / `0.007353` / `0.008632` | `0.701864` |
| `naive_zmax` (no lock) | `30.000050` | `0.869565` | `0.869565` / `0.869565` / `0.869246` | `0.498993` |

The promise is two numbers, and the receipt stores both: the validation tuning target `0.001`
(`far_locked_on_val_at_target`) and the test ceiling `0.02` (`ceiling_agrees`), the latter of
which the
gates learn from `gates.FAR_TEST_CEILING` rather than a literal. Validation selection scored
`0.943889`
over `1,200` planted signals per class (`val.n_pos_per_class`, best epoch 10).
`npz_recompute_matches`
re-derives `0.017263`, `0.006714` and `59.064533` from the raw evidence NPZ instead of trusting
the summary;
`threshold_frozen_cnn` / `threshold_frozen_conv` refuse a test-time re-tune;
`model_sha_matches_checkpoint` pins the weights (`b1cd47060d51f135…`); `recall_unit_interval_*`
refuses
the degenerate 0.0/1.0 answers except where they are genuinely earned. Injected signals are
declared in
`G3.injection` — classes `A` `narrowband drifting tone`, `B` `short broadband dispersed burst`,
`C` `broadband periodic pulse train`, `Z` `zero-DM RFI hard negative`, with `snr_range` `[4.0,
15.0]`,
`dm_range_B` `[40.0, 400.0]`, `dm_range_C` `[20.0, 120.0]` and `zero_dm_amps` `[30.0, 90.0]`.

![FAR-locked bake-off: FAR, recall and AUC per arm](../assets/pilots/fig2_far_locked_bakeoff.png)

**Figure 2 — the bake-off at equal false-alarm promises.** The naive arm is off the scale on FAR
while
matching the network's apparent recall; the two locked arms sit under the ceiling and differ by
recall.

## The averaging cliff (`G3.cliff`)

The cliff is a grid of `tf ∈ {1,2,4,8,16}` time-pooling factors by `ff ∈ {1,2,4}` frequency-pooling
factors (`cliff.time_sweep.factors` `1`, `2`, `4`, `8`, `16`; `cliff.freq_sweep.factors` `1`, `2`,
`4`; `cliff.seed` `42`, `cliff.far_target_val` `0.001`), and every cell re-locks its own
threshold on validation (`cliff.thresholding`: `per-cell val re-lock`). Two cells make the point:

| Cell | cnn threshold (raw logit) | conv threshold (SNR) | cnn test FAR | conv test FAR |
|---|---|---|---|---|
| `1x1` | `0.36064451932907104` | `59.06453323364258` | `0.0012787723785166241` | `0.0012787723785166241` |
| `16x1` | `41.75` | `14.708375930786133` | `0.0009590792838874681` | `0.0012787723785166241` |

The grid stores **raw logits** where `locked_thresholds` stores a six-decimal probability:
`sigmoid(0.36064451932907104)` = `0.5891964450548953` agrees with the frozen `0.589175` only after
rounding,
so the two blocks are quoted in their own units rather than presented as one number. The `1x1`
cell is
the unpooled reference: its conv threshold is the locked matched-filter threshold, and its FAR is
the
coarsest value the grid can produce on `3,128` test tiles.

FAR stays inside the re-locked band in all 15 cells (minimum `0.0006393861892583121` at `4x1`), so
nothing below is a loosened threshold — it is lost sensitivity. Network recall under time pooling:

| Class | 1× | 2× | 4× | 8× | 16× |
|---|---|---|---|---|---|
| `A` tone | `0.8465473145780051` | `0.041879795396419436` | `0.0` | `0.0` | `0.00031969309462915604` |
| `B` short burst | `0.9920076726342711` | `0.00031969309462915604` | `0.0` | `0.0` | `0.0` |
| `C` pulse train | `1.0` | `0.7774936061381074` | `0.3516624040920716` | `0.2726982097186701` | `0.07704603580562659` |

The physics arm is flat by construction under the same pooling — `A` `0.10613810741687979` →
`0.08887468030690537`, `B` `0.007352941176470588` unchanged, `C` `0.008631713554987212` unchanged
— and
`cliff_short_bursts_degrade_at_16x` stores the drop it refuses to average away: B `0.992008`,
C `0.922954`. Frequency pooling is gentler but not free (`cliff.freq_sweep`, cnn): `A`
`0.8465473145780051` → `0.7263427109974424` (2×) → `0.2375319693094629` (4×), `B`
`0.9920076726342711` →
`0.8871483375959079` → `0.32384910485933505`. The matched filter prefers the opposite pooling: its
class `A` recall is nearly flat under time averaging (`0.10613810741687979` at 1× →
`0.08887468030690537` at 16×) and collapses under frequency averaging, falling to
`0.007033248081841432` and `0.006713554987212276`, while its `B`/`C` recalls are constant there. `cliff_tone_survives_time_16x` is the asymmetry the audit keeps as a
limitation: `tone_cnn_1x` `0.8465`, `tone_cnn_16x` `0.0003`, `tone_conv_1x` `0.1061`,
`tone_conv_16x` `0.0889` — at 16× time pooling the classical detector out-recalls the network on the
narrowband tone, the one class it was designed for.

![Averaging cliff: recall versus pooling, and FAR per cell](../assets/pilots/fig3_averaging_cliff.png)

**Figure 3 — the cliff.** Recall per class against pooling factor on the left, per-cell measured FAR
against the target on the right: the two panels have to be read together, because the left one is
only
interesting while the right one stays flat.

## Zero-DM hard negative (`M4` — 3 checks)

| Check | Stored values |
|---|---|
| `cnn_rejects_zero_dm_rfi` | `zero_dm_trigger_rate` `0.087916` at `burst_recall_ref` `0.992008`, `ratio` `0.088624` |
| `naive_energy_fires_on_zero_dm` | `zero_dm_trigger_rate` `1.0`, same threshold as `G3` |
| `naive_vs_cnn_gap_10x` | `cnn` `0.087916`, `naive` `1.0` |

The zero-DM pile is class `Z` from `G3.injection` — the `zero_dm_amps` `[30.0, 90.0]` spikes —
scored at
the frozen thresholds, so the comparison costs the naive arm nothing in sensitivity and still
separates
the arms by an order of magnitude.

## Hygiene inside the audit (`LC` — 4 checks)

`LC_leak_control.json` plants one machine-local path in a throwaway file and demands the audit's own
leak checker find it (`planted_leak_detected`: `src/_leak_control_tmp.py`, line 1, pattern
`home_path`),
refuses to flag the deliberately exempt lines (`exempt_line_not_flagged`: `6 exempt`), proves the
probe
introduced no other hits (`no_other_hits_introduced`: `hit_count` 1) and deletes the probe
(`probe_removed`). This site's gate keeps the two sides of that rule separate — receipt bytes are
exempt
because they are the evidence, served assets are not — and `M2`'s `g2_rejects_temporal_leak` (rc
`1`, `clean_g2_returncode` `0`) is the
cross-check that the audit's own hygiene and its split governance cannot both drift silently.

## Figures and data binding (`G4` — 12 checks)

| Figure | bytes | pixels | data std | bound numbers (6 dp) |
|---|---|---|---|---|
| `fig1_signal_zoo_waterfalls.png` | `123,850` | 1470 × 1092 | `121.6296` | `0.846547 0.992008 1.000000 0.106138 0.007353 0.008632` |
| `fig2_far_locked_bakeoff.png` | `85,447` | 1652 × 658 | `57.0529` | `0.017263 0.006714 0.869565 0.975023 0.701864 0.498993` |
| `fig3_averaging_cliff.png` | `121,075` | 1652 × 658 | `36.5098` | `0.8465 0.0003 0.1061 0.0889 0.922954 0.992008` |

`G4`'s 12 checks are the run status plus three per figure: `exists_*` stores the audit's own path
(`figs/…`), `pinned_*` compares the file's `sha256` against the expected digest stored in the same
check, `pixel_variance_*` reports the grayscale `pixel_std` in the table above against the receipt's
`pixel_std_min` `1.0`, and `size_above_min_*` reports `bytes` against the `minimum` `20,480` the
check
itself stores. There is no caption, layout or data-digest check in this receipt: the numerals the
figures draw are bound one layer up, by `fig_manifest.json`'s `data_sha256` below.

The digest of pinned receipt values (never pixels) is
`data_sha256` = `091d2868e05c063f62ec36ae91d3941be62792e27227d22b892263898bd9b8aa`
(`091d2868e05c063f`), and `fig_manifest.json` stores each served asset's IHDR geometry under
`pixels`.
Per-figure pins are identical in `fig_manifest.json` (`files`, `g4_binding`) and in the audit's
`SHA256SUMS`, and `--verify-vendor` re-hashes every vendored file against both:

| Served asset | digest |
|---|---|
| `assets/pilots/fig1_signal_zoo_waterfalls.png` | `5b2ae23d22bb6e313ca403a8daec1a2c5dcf3b2d07cb74fd6388f04a3451106f` |
| `assets/pilots/fig2_far_locked_bakeoff.png` | `f40a4ddcbdafb860e73ab82511b08072196cd2a97e9d14b32c85be557defb16d` |
| `assets/pilots/fig3_averaging_cliff.png` | `47a210b1191bfd4267deaa9c2d34ae33d8b887d99557929ae9fc4e76c0d1b2d2` |

Pixel geometry is bound too: `fig_manifest.json`'s `pixels` block stores each figure's IHDR width
and
height at sync time, and `--check` fails with `FIG-STALE-DIMS` if a served PNG's IHDR disagrees — so
"1470 × 1092" above is a checked value, not a caption.

## What this site's gate re-derives

| Gate row (verbatim) | Token it keys on |
|---|---|
| `seti_far_vendor verifies the vendored FAR bake-off receipts against sums, pin and cross-pins` | `PIN-MISMATCH` / `PIN-STALE` |
| `seti-broadband served figures match their pinned pixels and their pinned drawn numbers` | `FIG-STALE-PIXELS` / `FIG-STALE-DIMS` |
| `all three SETI broadband figures are embedded on both served pages` | — |
| `the SETI broadband pages quote the FAR numerals the vendored receipt yields` | `FACT-DRIFT` |
| `no machine-local path or username leaks into the served docs and any vendor tree` | `HOME-LEAK` |

A green row prints `CHECK-OK` from `seti_far_vendor.py`; the two other refusal tokens the tool holds
in reserve are `FIG-SUMS-CROSS` (the audit's own `SHA256SUMS` line for `figs/` no longer agrees with
the vendored figure bytes) and `FIG-RECEIPT-CROSS` (a served figure or a content binding left the
`G4`
digest behind).

Plus five sabotage mutants, each with a control row on the committed tree:

| Mode | Refusal token | Control row (verbatim) |
|---|---|---|
| `--mutant-figure-byte-seti-far` | `FIG-STALE-PIXELS` | `control: the committed SETI broadband figures are the audit sample` |
| `--mutant-figure-data-seti-far` | `FIG-STALE-DATA` | `control: the committed SETI broadband manifest vouches for the receipts it names` |
| `--mutant-pin-stale-seti-far` | `PIN-STALE` / `PIN-MISMATCH` | `control: the committed SETI broadband pin vouches for the receipts it names` |
| `--mutant-fact-drift-seti-far` | `FACT-DRIFT` | `control: the committed SETI broadband pages quote the numerals the receipt yields` |
| `--mutant-g4-cross-seti-far` | `FIG-RECEIPT-CROSS` | `control: the committed SETI broadband G4 binding matches the figure receipt` |

The fact check re-reads the vendored JSON and rebuilds the strings this page quotes — the FARs,
recalls, AUCs and thresholds; the byte, block, tile and split counts; the tile geometry and header
values; the cliff tone values and recall drops; the locked zero-DM rate and ratio; the figure sizes,
pixel standard deviations and digests; the GPU and driver rows — and fails with `FACT-DRIFT` on any
string a receipt no longer yields. That is a check against *drift*, not a proof of physical truth:
the
audit's measurement code is the thing that decided those numbers, and its `SHA256SUMS` is what
pins it.

## Provenance & reproduction

| Item | Value |
|---|---|
| Audit status | local-only — **no git remote**, no public URL, none invented |
| Audit commit | `67f23961e516b1924ecf1d9419e47c42ca2c15d8` (`67f2396`) |
| Vendored snapshot | `harness/vendor/seti_far/` — **15 files**: 13 pinned by `pin.json` (the 11 receipts, `SHA256SUMS`, the download receipt) + `pin.json` and `fig_manifest.json` written by the sync tool; the 3 served figures live in `docs/assets/pilots/` |
| Tree digest | `c743e729b18607277124db0077943b4634d08cd0646177e0e4f354d0dc3094fa` |
| Schemas | `sbbfar-receipt/1`, `sbbfar-pin/1`, `sbbfar-download-receipts/1`, `sbbfar/fig-manifest-v1` |
| Re-pin | `./harness/docs_gate.sh --sync-seti-far` or `python3 src/tools/seti_far_vendor.py --sync-vendor --source AUDIT_TREE --root .` |
| Verify | `python3 src/tools/seti_far_vendor.py --verify-vendor` and `--check` |
| Leak scan | `python3 src/tools/vendor_scrub.py --check docs harness/vendor` |
| Figures | copied byte-for-byte, never re-encoded or scrubbed |

`--sync-vendor` refuses (`SRC-INCONSISTENT`) when a vendored receipt disagrees with the audit's own
`SHA256SUMS`, with the G4 figure bindings, with the download receipt's byte accounting, or with the
header values `G2` copies; `--verify-vendor` re-hashes every vendored file against `pin.json` and
those
cross-pins; `--check` re-derives the served PNGs' digests and IHDR geometry against
`fig_manifest.json` and the G4 receipt. Receipt bytes are exempt from the textual hygiene sweep
(they are the evidence); **served PNG bytes are not**: `vendor_scrub.py` scans each served figure's
bytes under latin-1 decoding with the same rules as text, so a username baked into image bytes fails
the same `HOME-LEAK` row as a username in a page.

Machine-local paths (`/home/…`, `~/.omp/…`, `/tmp/…`) are absent from both tracks and from the
served
assets by that scan; this page names the audit's tree only by its commit digest.
