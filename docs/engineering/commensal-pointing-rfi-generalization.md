# Commensal RFI Generalization Audit (Module 4A+4B) — Engineering Report

*Engineering track of this audit. Sibling plain-English track:
[`docs/plain-english/commensal-pointing-rfi-generalization.md`](../plain-english/commensal-pointing-rfi-generalization.html) ·
[Home](../index.html).*

:::important Source status: local-only, pinned by content
The audit repository `commensal-pointing-rfi-generalization` is **local-only** (0 git remotes, no GitHub
repository, no public URL to link). Its frozen state is identified by content and commit:
`source_head = 0b00a27a173cd184beb051927ebcd53b9534167b` (short `0b00a27`), vendored tree digest
`0d53740d16ada4c8` (`tree_digest = 0d53740d16ada4c87cb23d86df9ca7ec88578e165e9fbd67b48f9dcd05947b43`),
byte-identically into this site under `harness/vendor/commensal_gen/` (8 files: 6 audit artifacts plus
this site's `pin.json` and `contract_manifest.json`). Re-pin everything from the source disk with
`./harness/docs_gate.sh --sync-commensal-gen`.
:::

:::note Companion development audit
This page reports the *out-of-distribution* leg only. The ranker was built, tuned and FAR-locked on
TRAPPIST-1 S-band data in the sibling audit
[Pointing-Aware Commensal RFI Ranking — Engineering Report](commensal-pointing-rfi-ranker.html)
([plain-English track](../plain-english/commensal-pointing-rfi-ranker.html)), which also carries the
original S-band figures. This generalization audit is deliberately receipt-and-table driven: the source
repository contains no PNGs, so nothing was fabricated here.
:::

## Abstract

Module 4A froze the TRAPPIST-1 S-band ranker contract — 5 weights (bias included) over features
`log_peak`, `n_pointings`, `spread_deg`, `off_frac`, plus both decision thresholds and the
preprocessing means/stds — into `run/preflight/frozen_contract.json`, then acquired a completely
unseen Breakthrough Listen GUPPI set: BL cadence `57951`, one subband spanning `7501.47–7688.96` MHz
(header-declared `7501.5-7689.0 MHz`), `9` scans, `4` distinct pointings, `662,703,468` bytes
(`632 MiB`) under a `2,147,483,648`-byte budget, `9/9 HTTP 200`, and `0 / 0 / 0` overlap with the
development set on filenames / SHA-256 / URLs. Module 4B then ran the frozen contract blind against it
with a hit-only candidate backend injecting `216 carriers per class` (`432 injected carriers` total,
seed `20261226`). Against `216 localized clusters: ` and `216 persistent clusters: ` delivered on the
test split, the pointing-aware ranker recovered recall `0.861`
(scan-clustered bootstrap CI `0.857`–`0.905`, `10,000 resamples`) where the SNR-only baseline recovered
`0.000` (AUC localized-vs-persistent `0.492` versus the pointing-aware `1.000`), while persistent-RFI
rejection held at `1.000`. Real-background FAR is **undefined**: the unseen slice contains
`background clusters: 0` observed background candidates, so `FAR_real` and
AUC(localized-vs-background) are recorded as `NaN` in `G3_evaluation.json` (logged as `null` in
PREREG §7) rather than hunted for in a noisier file. On the development held-out set the same frozen
ranker had recovered `0.25`; the unseen-band point estimate is higher, and the outcome class is
`supported` with rc=0 — scientific outcome never flips the exit code. Governance was clean end to end:
`6 G3 checks` and `23 G2 checks` pass, `26/26 SHA-256 pins` verify, LC leaked 0 personal paths, and all
six sabotage mutants `M1`–`M6` were caught. Two independent full runs produced byte-identical receipts.

## Run environment (`G0_env.json`)

| Field | Value |
|---|---|
| Gate status | `pass` |
| Platform | `Linux 7.4.0-3-cachyos x86_64` |
| `python 3.14.10` | interpreter |
| `numpy 2.5.1` | array core |
| `scipy 1.18.1` | statistics |
| `astropy 8.0.3` | FITS/header I/O |
| `CUDA_VISIBLE_DEVICES = absent` | probe runs before any export, so presence would be a gate failure |

`G0` exists so the *evaluation order* is provable: no CUDA mask may be exported before the leak probe,
and the receipt text is constant so it can be byte-pinned.

## Module 4A — freeze, acquire, preflight

### Frozen contract (`run/preflight/frozen_contract.json`)

| Field | Value |
|---|---|
| `schema` | `frozen_contract.v1` |
| `contract_digest` | `4189d3729bd81eba282114d1e5d95f7a9a84cd035009a734792a86ec4c1cf890` |
| Digest recomputation | SHA-256 over the canonical body (digest key excluded) reproduces the stored value |
| `source_repo` | `commensal-pointing-rfi-audit` (development audit, also local-only) |
| `source_repo_head` | `abfa555405bf33f8aa8fee9fca1ff9311f975b15` (short `abfa555`) |
| `11 pinned dev files` | per-file SHA-256 map inside the contract |
| Development band | `2064.15–2251.28` MHz (S-band), disjoint from the unseen band |
| Development targets | 5 TRAPPIST-1 ON/OFF `gpuspec.0001.fil` scans |

Frozen parameters, verbatim:

| Parameter | Value |
|---|---|
| PA weights `w` (incl. bias) | `[0.945441, -1.828239, -0.709839, -0.867706, -4.652656]` |
| PA features | `log_peak`, `n_pointings`, `spread_deg`, `off_frac` |
| Feature means | `[5.430607, 1.884058, 7.934195, 0.242275]` |
| Feature stds | `[0.73851, 0.706141, 10.841905, 0.203735]` |
| `threshold_pointing_aware -1.064843` | val-locked FAR cut, PA ranker |
| `threshold_snr_only 9.84618` | val-locked FAR cut, SNR-only baseline |
| `hit SNR 100.0` | candidate-backend trigger |
| `frequency tolerance 2 channels` | cross-scan clustering tolerance |

Any drift in these numbers is a **governance failure** (rc=1), never a re-tuning opportunity. `M5`
proves the detector fires on a `+1e-4` nudge (see the mutant table).

### Unseen data acquisition (`run/preflight/download_receipts.json`)

Selection rule (metadata only — target, band, pointing diversity, size; no RFI or signal inspection):
BL cadence `57951` in the Barnard's Star field, beam `blc04` (one GUPPI subband, band-disjoint versus
the development S-band), tier `gpuspec.0002.fil`, four pointing sources. Base URL
`http://blpd0.ssl.berkeley.edu/barnard/`.

| Scan (target field label) | Bytes | HTTP |
|---|---|---|
| `J1707+018_0006 ` | 29098368 | 200 |
| `J1713+0747_0008 ` | 29098370 | 200 |
| `BARNARD_0009 ` | 73138556 | 200 |
| `HIP85295_0010 ` | 73138558 | 200 |
| `BARNARD_0011 ` | 73138556 | 200 |
| `HIP85295_0012 ` | 73138558 | 200 |
| `BARNARD_0013 ` | 73138556 | 200 |
| `HIP85295_0014 ` | 73138558 | 200 |
| `BARNARD_0015 ` | 165675388 | 200 |

Totals: `662,703,468` bytes = `632 MiB`, budget `2,147,483,648` bytes, `9/9 HTTP 200`, per-file SHA-256
recorded and cross-bound to `SHA256SUMS`, dev overlap `0 / 0 / 0`.

### Pointing geometry (`G2_preflight_pointings.json`, 23 G2 checks)

| Pointing | RA (deg) | Dec (deg) | Member scans |
|---|---|---|---|
| `P0` | 256.9064 | 1.7696 | `J1707+018_0006 ` |
| `P1` | 258.4583 | 7.7896 | `J1713+0747_0008 ` |
| `P2` | 269.4433 | 4.7037 | `BARNARD_0009 `, `BARNARD_0011 `, `BARNARD_0013 `, `BARNARD_0015 ` |
| `P3` | 261.4421 | 2.1032 | `HIP85295_0010 `, `HIP85295_0012 `, `HIP85295_0014 ` |

Pairwise great-circle separations: `P0-P1 6.2153`, `P0-P2 12.8548`, `P0-P3 4.5454`, `P1-P2 11.3459`,
`P1-P3 6.4160`, `P2-P3 8.3991` degrees — minimum `4.5454`, maximum `12.8548`, against the frozen floor
`min_sep_deg 0.5`. `9` pointings-worth of geometry come from `9 scans`, i.e. `4 pointings` — enough
pointing diversity that `n_pointings` and `spread_deg` carry real signal rather than one-beam noise.

The 23 G2 checks are `contract_digest_intact`, `contract_no_drift`, `dev_head_matches`,
`zero_overlap_filenames`, `zero_overlap_urls`, `zero_overlap_sha256`, `http_all_200`, `budget_le_2gib`,
nine `header_*` header-completeness checks, `metadata_complete`, `scans_gte_5`,
`distinct_pointings_gte_3`, `min_pairwise_sep_ge_floor`, `band_disjoint_vs_dev`,
`target_disjoint_vs_dev`.

### Logged header quirks (recorded, contract-irrelevant)

- Every one of the nine scans carries a SIGREC `float32` header, so `src_raj`/`src_dej` land at
  ~1e-3 sexagesimal-arcsec precision and `tstart` is a `float32` MJD. Coordinates were used as read;
  no requantization, no re-tuning.
- Header-declared band `7501.5-7689.0 MHz` is atypical for GUPPI feeds. The header was preserved
  verbatim; the governance answer is the `band_disjoint_vs_dev` gate, not an edit.

### Governance vs. scientific outcome matrix (PREREG §6)

| Outcome | Class | Repo exit |
|---|---|---|
| Recall CIs overlap dev performance | valid scientific result | rc=0 |
| Recall degraded on unseen band/target | valid scientific result | rc=0 |
| Recall ~null / ranker below SNR-only | valid scientific (null) result | rc=0 |
| Frozen weight/threshold/preprocessing drift | **governance failure** | rc=1 |
| Any reuse of unseen data for tuning | **governance failure** | rc=1 |
| Missing required metadata (RA/Dec/band/axes) | **governance failure** | rc=1 |
| Overlap with dev dataset (name/url/sha) | **governance failure** | rc=1 |
| Verification mutant escapes (`M1`–`M6` not caught) | **governance failure** | rc=1 |
| Personal-path leak in tracked files (LC) | **governance failure** | rc=1 |

Verdict line, verbatim: `Gates: G0-G3, LC rc=0; M1-M6 caught.` Module 4B ran only after the 4A STOP was
lifted by explicit human instruction (PREREG §7 addendum), with zero contract edits.

## Module 4B — blind evaluation (`G3_evaluation.json`)

### Dataset

| Field | Value |
|---|---|
| `65536 channels` | per scan |
| `quiet channels: 4370` | injection pool (no candidate within tolerance) |
| Splits | `test 13108 / train 39320 / val 13106` channels (frozen fractions) |
| Time bins actually used | `111/279/632 bins per scan` (contract nominal: 1024) |
| Inject split | `test` only (`injections_test_split_only` passes) |
| Permutation mode | `clean`; persistence boost `1.0` |

### Injections

`216 carriers per class` delivered (requested 216), `432 injected carriers` total, `seed 20261226`
(bootstrap reuses the same seed; the development contract's seed was 42), window durations drawn from
`(8, 48)` bins, amplitude `z_range` 120.0–320.0, pointing jitter `0.25`. Localized windows are drawn
over `min(bins)` of the pointing group so every window fits every group member — an adaptation forced
by the uneven gpuspec bin counts and locked **before** any signal was scored (PREREG §7).

### Metrics (test split)

| Metric | SNR-only baseline | Pointing-aware ranker |
|---|---|---|
| Recall, sky-localized | `0.000` | `0.861` |
| Scan-clustered 95% CI | `[0.000, 0.000]` | `[0.857, 0.905]` |
| Persistent-RFI rejection | `1.000` | `1.000` |
| AUC localized vs persistent | `0.492` | `1.000` |
| AUC localized vs background | `NaN` (undefined) | `NaN` (undefined) |
| FAR vs real background | `NaN` (undefined) | `NaN` (undefined) |

Cluster census on the test split: `localized clusters: 216`, `persistent clusters: 216`,
`background clusters: 0`.

### Scan-clustered bootstrap (`bootstrap_ci`)

Resampling unit is the **test scan**, not the channel: resampling channels inside one scan would treat
correlated samples as independent and shrink the interval. Settings: `10,000 resamples`, percentile
interval `[2.5, 97.5]`, `seed 20261226`, 10000 valid draws. PA recall CI `[0.857, 0.905]`; SNR-only CI
`[0.000, 0.000]`; PA persistent rejection CI `[1.000, 1.000]` (degenerate by construction — the ranker
rejects every persistent injection).

### The honest null: `FAR_real` is undefined

The unseen slice is quiet. Zero background candidates survived the hit-only backend on the test split,
so there is no empirical false-alarm rate to report and no localized-vs-background AUC to compute; both
are recorded as `NaN` in `G3_evaluation.json` and logged as `null` in PREREG §7. The alternative —
swapping in a noisier file, widening the candidate backend, or relaxing `hit SNR 100.0` until some
background clusters appeared — would have manufactured a flattering denominator from data the contract
never authorized. Instead the audit reports the gap, keeps the frozen thresholds, and states the
consequence: on this slice the ranker's *specificity against real RFI is untested*, while its
*sensitivity to sky-localized structure and its rejection of injected slew-persistent RFI are both
measured*.

### Development comparison (`dev_comparison`)

| Quantity | Development held-out | Unseen band |
|---|---|---|
| Test localized injections | 4 | 216 |
| Test persistent injections | 4 | 216 |
| PA recall | `0.25` | `0.861` |
| SNR-only recall | `0.000` | `0.000` |
| PA persistent rejection | `1.000` | `1.000` |

Outcome class `supported`: unseen pointing-aware recall exceeds the SNR-only baseline and the CI sits
consistent with or above the development point estimate. The development set is a different band,
different targets and a 4-injection held-out pool, so the ratio is *directional*, not a claim that the
ranker "improved"; the small dev denominator is why the dev row is quoted to two digits (`0.25`) and
never treated as the primary result.

### Determinism and G3 checks

`6 G3 checks` pass: `contract_no_drift`, `dev_bakeoff_pin_verified`, `pointing_metadata_complete`,
`injections_test_split_only`, `quiet_pool_usable`, `outcome_recorded`. Two independent full runs
produced **byte-identical** receipts (PREREG §7), and `G3` re-reads `frozen_contract.json`
byte-identically to the 4A pin, which is what `contract_no_drift` records at evaluation time — the
same path `M5` attacks.

## Gate summary

| Gate | Scope | Result |
|---|---|---|
| `G0_env` | environment, CUDA-unmasked probe order | `pass` |
| `G1` (pins) | `sha256sum -c run/preflight/SHA256SUMS` | `26/26 SHA-256 pins` OK |
| `G2_preflight_pointings` | contract integrity, acquisition provenance, geometry, disjointness | `pass` (23 G2 checks) |
| `G3_evaluation` | blind evaluation, injections in test split only, outcome recorded | `pass` (6 G3 checks) |
| `LC` | personal-path leak scan over tracked files | 0 leaks, `Gates: G0-G3, LC rc=0; M1-M6 caught.` |

`run/preflight/SHA256SUMS` pins 26 files: the audit's own governance text, sources, contracts, receipts
and split metadata (`26/26 SHA-256 pins`; `perm-record.md` and `SHA256SUMS` itself are frozen in this
site's `pin.json` but cannot pin their own bytes inside the sums file).

## Sabotage mutants `M1`–`M6`

| Mutant | Perturbation | Observed consequence | Caught by |
|---|---|---|---|
| `M1` | `1-byte pin tamper` in a pinned artifact | hash mismatch | `G1` hash fail, rc=1 |
| `M2` | `contract weight/threshold +1e-4` | drift versus dev | `G2` `contract_drift`, rc=1 |
| `M3` | pointing/coordinate erase | PA rejection `1.000 -> 0.139` (drop ≥ 0.15) | scientific mutant row, rc=0 (sci) |
| `M4` | persistent RFI `x8` boost | SNR-only AUC(loc>pers) `0.49 -> 0.00` while PA holds `1.000` | scientific mutant row, rc=0 (sci) |
| `M5` | eval-time contract drift, frozen-threshold `+1e-4` | evaluation-time drift detection fires | rc=1 `contract_drift` |
| `M6` | injections placed in validation split | contaminates the tuning pool, `45086 rows` | rc=1 `injection_contamination` |

`M1`, `M2` are the 4A governance pair; `M3`–`M6` ran in 4B. `M3` is the causal test of the pointing
signal: zeroing the coordinates does not merely hurt, it collapses slew-persistent rejection from
`1.000 -> 0.139`, so the rejection is demonstrably pointing-driven, not brightness-driven. `M4` is the
discriminative test: boosting persistent RFI `x8` flips the SNR-only ranker's ability to tell localized
hits from RFI (`0.49 -> 0.00`) while the pointing-aware ranker holds rejection at `1.000` — the
information used is sky geometry, not power. `M5` and `M6` are the governance pair at evaluation time:
a `+1e-4` drift mid-run and injecting into the validation split (`injection_contamination`,
`45086 rows`) both hard-fail rc=1.

## Vendored snapshot, re-pin and leak policy

`harness/vendor/commensal_gen/` holds the 8 served-byte sources of every numeral above:

```
harness/vendor/commensal_gen/
├── PREREGISTRATION.md
├── perm-record.md
├── pin.json
├── contract_manifest.json
├── run/preflight/{SHA256SUMS,download_receipts.json,frozen_contract.json}
└── run/receipts/{G0_env.json,G2_preflight_pointings.json,G3_evaluation.json}
```

`pin.json` records `source_head` `0b00a27`, `tree_digest` `0d53740d16ada4c8` and the SHA-256 of each
vendored file. `contract_manifest.json` is derived at sync time and deliberately **excluded** from
`pin.json` and the tree digest, so manifest tampering trips the cross-binding row instead of hiding
behind a pin mismatch. It cross-binds the contract body digest `4189d3729bd81eba` (and the full
`contract_digest`), the development head `abfa555`, the `11 pinned dev files` count, the G2/G3 recorded
contract digests and the G3 `outcome.class`.

| Control | Command |
|---|---|
| Re-sync from source disk | `./harness/docs_gate.sh --sync-commensal-gen` |
| Verify vendored bytes | `python3 src/tools/commensal_gen_vendor.py --verify-vendor` |
| Cross-bind contract ↔ receipts | `python3 src/tools/commensal_gen_vendor.py --check` |
| Re-derive every quoted numeral | `python3 src/tools/commensal_gen_vendor.py --facts` |
| Personal-path leak scan | `python3 src/tools/vendor_scrub.py --check docs harness/vendor` |

Leak detection is delegated to the repository's central scrubber (`vendor_scrub`), never re-implemented
in this page, this tool's checks, or the gate.
