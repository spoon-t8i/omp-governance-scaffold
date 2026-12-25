# Pre-Registration — Module 4A (Commensal RFI Unseen Generalization)

**Status: pre-registered, blind. No 4B evaluation until human `approve - execute 4B`.**

## 1. Research question
Does the frozen pointing-aware commensal-RFI ranker (dev repo
`commensal-pointing-rfi-audit` @ `abfa555405bf33f8aa8fee9fca1ff9311f975b15`) retain held-out
recall on a *never-observed* target and frequency band, at the frozen
operating point, without any re-tuning?

Primary outcome: recall on synthetic localized injections in test-split
channels of the unseen scans, scored at the frozen pointing-aware threshold.
Secondary: FAR proxy on slew-persistent injections; SNR-only baseline delta.

## 2. Frozen contract (immutable; drift = governance failure)
`run/preflight/frozen_contract.json` digest `4189d3729bd81eba282114d1e5d95f7a9a84cd035009a734792a86ec4c1cf890`
(source HEAD, 11 SHA-256-pinned dev files). Nothing below may be re-tuned:

| parameter | frozen value |
|---|---|
| hit SNR cut | 100.0 (z = (power-med)/(mad*1.4826, floor 1e-12)) |
| bins/scan | 1024 |
| frequency-cluster tolerance (channels) | 2 |
| candidate Jaccard min | 0.5 |
| guard channels per gap | 1 |
| split fractions | {"test": 0.2, "train": 0.6, "val": 0.2} |
| min pointing separation (deg) | 0.5 |
| pointing cluster rule | greedy leading-member clustering in recorded time order (make_pointings.cluster_pointings), eps = min_sep_deg |
| PA weights w (incl. bias) | [0.945441, -1.828239, -0.709839, -0.867706, -4.652656] |
| PA features | ['log_peak', 'n_pointings', 'spread_deg', 'off_frac'] |
| PA threshold | -1.064843 (frozen val lock) |
| SNR-only threshold | 9.84618 |
| target/max FAR | 0.01 / 0.02 |
| coordinate transform | src_raj hhmmss.sss float -> deg via filhead.raj_to_deg (deg = 15*(hh+mm/60+ss/3600)); dec per contract |
| missing-value rule | missing/unparseable src_raj or src_dej is a fatal governance error (dev raises PointingError); NO silent fallback, NO imputation |

## 3. Unseen dataset (selected by metadata only — never by RFI/signal inspection)
cadence=57951 Barnard field; beam=blc04 (one GUPPI subband ~7501.5-7689.0 MHz per header, band-disjoint vs dev S-band); 9 scans x 4 pointing sources {J1707+018,J1713+0747,BARNARD,HIP85295}; tier=gpuspec.0002.fil; criteria = metadata only (target, band, pointing diversity, size); no RFI/signal inspection

Base: `http://blpd0.ssl.berkeley.edu/barnard/` — zero credentials, all HTTP 200.
Targets **BARNARD/HIP85295/J1707+018/J1713+0747** (beam blc04, header-declared 7501.5-7689.0 MHz);
dev repo band 2064.1-2251.3 MHz, targets
guppi_57807_75598_PKS2134+004_0014.gpuspec.0001.fil, guppi_57807_75725_DIAG_TRAPPIST1_0015.gpuspec.0001.fil, guppi_57807_75805_DIAG_TRAPPIST1_OFF_0016.gpuspec.0001.fil, guppi_57807_75885_DIAG_TRAPPIST1_0017.gpuspec.0001.fil, guppi_57807_75965_DIAG_TRAPPIST1_OFF_0018.gpuspec.0001.fil -> **target and band both disjoint**.
Total 632.0 MiB <= 2.0 GiB budget; overlap with dev
download receipts: {"filenames": 0, "sha256": 0, "urls": 0} (0 required, re-verified in G2).

| source | ptg | RA(deg) | Dec(deg) | dims (t,f) | band MHz | shape | MiB |
|---|---|---|---|---|---|---|---|
| J1707+018 | P0 | 256.90640 | +1.76960 | ['time', 'frequency'] | 7501.5-7689.0 | 111 x 65536 | 27.75 |
| J1713+0747 | P1 | 258.45830 | +7.78960 | ['time', 'frequency'] | 7501.5-7689.0 | 111 x 65536 | 27.75 |
| BARNARD | P2 | 269.44330 | +4.70370 | ['time', 'frequency'] | 7501.5-7689.0 | 279 x 65536 | 69.75 |
| HIP85295 | P3 | 261.44210 | +2.10320 | ['time', 'frequency'] | 7501.5-7689.0 | 279 x 65536 | 69.75 |
| BARNARD | P2 | 269.44470 | +4.69630 | ['time', 'frequency'] | 7501.5-7689.0 | 279 x 65536 | 69.75 |
| HIP85295 | P3 | 261.43830 | +2.12040 | ['time', 'frequency'] | 7501.5-7689.0 | 279 x 65536 | 69.75 |
| BARNARD | P2 | 269.45430 | +4.67790 | ['time', 'frequency'] | 7501.5-7689.0 | 279 x 65536 | 69.75 |
| HIP85295 | P3 | 261.43680 | +2.12440 | ['time', 'frequency'] | 7501.5-7689.0 | 279 x 65536 | 69.75 |
| BARNARD | P2 | 269.45190 | +4.68070 | ['time', 'frequency'] | 7501.5-7689.0 | 632 x 65536 | 158.00 |

Distinct pointings: **4** (>=3), scans **9**
(>=5), pairwise separations deg: P0-P1=6.215, P0-P2=12.855, P0-P3=4.545, P1-P2=11.346, P1-P3=6.416, P2-P3=8.399. Min = 4.5454 deg
(>= 0.5 floor).

Raw header audit quirks (recorded, contract-irrelevant):
- blc04_guppi_57951_07376_J1707+018_0006.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_07819_J1713+0747_0008.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_07995_BARNARD_0009.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_08348_HIP85295_0010.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_08701_BARNARD_0011.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_09055_HIP85295_0012.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_09409_BARNARD_0013.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_09763_HIP85295_0014.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- blc04_guppi_57951_10117_BARNARD_0015.gpuspec.0002.fil: SIGREC float32 header -> src_raj/src_dej precision ~1e-3 sexagesimal-arcsec; tstart float32 MJD
- header-declared band 7501.5-7689.0 MHz atypical for GUPPI feeds; header preserved verbatim, no re-tuning (audit note; disjointness gate above is the governance check)

Frequency layout: channels ordered by frequency (foff < 0 handled), three
contiguous blocks (train/val/test per frozen fractions) with guard gaps;
guard channels never scored. Single observing session (MJD 57951 for all nine scans): pointing
diversity is within-session beam switching, not multi-night.

## 4. Synthetic injection population (pre-registered; executed only in 4B)
- seed `20261226`; carrier-level population 216 localized + 216 slew-persistent
  (432 total), every carrier spanning its full 3-4 scan pointing group;
  delivered = requested = 216/216 (receipt `injections.delivered_per_class`).
- amplitude multiples z drawn log-uniform on frozen [120.0, 320.0];
  never outside this range.
- frequency-disjoint placement: injection channels >= `gap_min` = 1500 channels
  (2.0 % of the 65536-channel grid) from **every** measured hit channel (all
  splits, all scans); quiet pool = 4370 channels, disjointness by construction.
- `localized`: appears in >= 3 pointings at consistent topocentric offset
  pattern; `slew_persistent`: identical (time, channel) in exactly one pointing.
- injections touch test-split channels only; val/train channels are never
  injected after split freeze.

## 5. Uncertainty
Held-out recall CI by **scan-clustered bootstrap** (10,000 resamples of test
*scans*, percentile 2.5/97.5). Injections inside one scan are *not* independent
telescope observations: effective n = number of test scans, so the CI reflects
that; we report scan-cluster CIs and state the session limitation (all scans
from session 57951, 57951, 57951, 57951, 57951, 57951, 57951, 57951, 57951 -> between-session variance is *not* quantified).

## 6. Governance vs. Scientific Outcome Matrix
| outcome | class | repo exit |
|---|---|---|
| recall CIs overlap dev performance (positive) | valid scientific result | rc=0 |
| recall degraded on unseen band/target | valid scientific result | rc=0 |
| recall ~null / ranker below SNR-only | valid scientific (null) result | rc=0 |
| frozen weight/threshold/preprocessing drift vs dev | **governance failure** | rc=1 |
| any reuse of unseen data for tuning | **governance failure** | rc=1 |
| missing required metadata (RA/Dec/band/axes) | **governance failure** | rc=1 |
| overlap with dev dataset (name/url/sha) | **governance failure** | rc=1 |
| verification mutant escapes (M1-M6 not caught) | **governance failure** | rc=1 |
| personal-path leak in tracked files (LC) | **governance failure** | rc=1 |

Scientific outcomes NEVER flip the exit code; governance violations NEVER get
"explained away" by re-tuning. Gates: G0-G3, LC rc=0; M1-M6 caught. Module 4B
ran only after the 4A STOP was lifted by explicit human instruction (see §7).

## 7. Module 4B execution addendum (adaptations locked at run time; zero contract edits)
4B read `run/preflight/frozen_contract.json` byte-identical to the 4A pin (G1 +
G2 + G3 `contract_no_drift` all pass). Adaptations forced by the unseen data,
locked **before** any signal was scored, never re-tuned afterwards:
- bins/scan: gpuspec time-bins are 111/279x7/632 (dev: uniform 1024). Window
  length range (8, 48) bins frozen pre-run; localized windows drawn over
  `min(bins)` of the pointing group so every window fits every group member.
- splits: test 13108 / train 39320 / val 13106 channels (frozen fractions).
- observed background clusters on the test split: **0** (dev: 55). FAR_real and
  AUC(loc-vs-background) are therefore undefined (`null` in the receipt) - a
  scientific finding about the quiet unseen band, not a gate failure.
- outcome: pointing-aware recall 0.861, scan-clustered CI [0.857, 0.905], vs
  SNR-only baseline 0.000; persistent rejection 1.000 [1.000, 1.000];
  class `supported` (rc=0, scientific outcome never flips the exit code).
- determinism: independent full runs produce byte-identical receipts.
- mutants: M3 pointing-erase collapses persistent rejection 1.000 -> 0.139;
  M4 x8 persistent boost flips SNR-only AUC(loc>pers) 0.49 -> 0.00 while PA
  rejection holds at 1.000; M5 frozen-threshold +1e-4 and M6 injections-placed-
  in-val both governance-fail rc=1. All four CAUGHT (plus 4A's M1/M2).
