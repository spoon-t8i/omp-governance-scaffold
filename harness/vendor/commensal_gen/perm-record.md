# PERM RECORD - commensal-pointing-rfi-generalization

**Status:** CLOSED 2026-12-25 · Module 4A+4B, local `main` `64751e9`, 0 remotes, clean tree —
verdict **supported**: the pointing-aware commensal ranker keeps 0.861 recall of sky-localized
injections (scan-clustered CI [0.857, 0.905], B=10000) where the frozen SNR-only ranker keeps
0.000 on a *completely unseen* BL cadence (new target, new band, new beams), while holding
persistent rejection at 1.000 [1.000, 1.000]; governance clean end to end (zero contract drift,
M1-M6 all caught, 26/26 pins).

Every number below is [A] measured by a gate/receipt in this repo; nothing inferred from code alone.

## 1. Rehydration map

| need | command / file |
|---|---|
| full gate suite (G0-G3, LC, M1-M6) | `bash src/run_gates.sh` -> rc=0; rc=1 on any governance violation, NEVER on scientific outcome |
| blind evaluation alone | `python3 src/evaluate.py` -> `run/receipts/G3_evaluation.json` (deterministic: independent runs byte-identical) |
| pins | `python3 src/make_sums.py` (26 pins) ; `sha256sum -c run/preflight/SHA256SUMS` -> 26 OK |
| frozen contract | `run/preflight/frozen_contract.json`, digest `4189d3729bd81eba282114d1e5d95f7a9a84cd035009a734792a86ec4c1cf890`, extracted from dev repo `commensal-pointing-rfi-audit` @ `abfa555405bf33f8aa8fee9fca1ff9311f975b15` |
| unseen data receipts | `run/preflight/download_receipts.json`, `run/receipts/G2_preflight_pointings.json`, `run/receipts/G0_env.json` |
| pre-registration (incl. §7 run-time addendum) | `PREREGISTRATION.md` — governance-vs-science matrix §6; 4B adaptations locked pre-signal §7 |
| mutants | `scratch/mutants/<name>/` (gitignored): m1_pin_tamper, m2_contract_drift, m3_pointing_erase, m4_persist_boost, m5_eval_contract_drift, m6_inject_val |

## 2. Unseen dataset (pre-registered selection, zero signal peeking)

BL cadence `blc04` GUPPI, 7501.5-7689.0 MHz (7.5 GHz; dev audit was TRAPPIST-1 S-band),
9 scans all MJD 57951, 632 MiB of 9 gpuspec filterbanks, 65536 chans, bins/scan
111/279x7/632 (dev: uniform 1024). 4 distinct pointings (J1707+018, J1713+0747, BARNARD,
HIP85295), pairwise separations in `G2_preflight_pointings.json` (floor >= 0.5 deg, actual
min/max recorded there). Zero filename/URL/SHA overlap with dev receipts (G2 check). Single
session -> between-session variance NOT quantified (stated in PREREG §5).

## 3. Module 4B result (the generalization test)

Splits test 13108 / train 39320 / val 13106 channels (frozen fractions). Injections seed
20261226, carrier-level 216 localized + 216 slew-persistent (delivered = requested 216/216),
each localized carrier spanning its full 3-4 scan pointing group; placement >= 1500 channels
from every measured hit channel (quiet pool 4370 ch). Observed background clusters on test:
**0** (dev: 55) -> FAR_real and AUC(loc-vs-background) recorded `null` — a scientific finding
about the quiet unseen band, not a gate failure.

| metric | pointing-aware | SNR-only baseline |
|---|---|---|
| localized recall | 0.861 CI [0.857, 0.905] | 0.000 |
| persistent rejection | 1.000 CI [1.000, 1.000] | 0.989 |
| AUC(loc vs pers) | 1.000 | 0.492 |

Dev comparison: dev PA recall 0.25 (different injection population: per-scan scattered 24/24);
unseen CI excludes dev -> advantage magnitude is population-dependent, existence generalizes.
Outcome class `supported` with rc=0: scientific outcomes NEVER flip the exit code.

## 4. Mutants (all CAUGHT)

| mutant | observable | verdict |
|---|---|---|
| M1 1-byte pin tamper | G1 hash fail rc=1 | caught |
| M2 contract weight/threshold +1e-4 | G2 `contract_drift` rc=1 | caught |
| M3 pointing-erase | PA rejection 1.000 -> 0.139 (drop >= 0.15, sci rc=0) | caught |
| M4 persistent x8 boost | SNR-only AUC(loc>pers) 0.49 -> 0.00 while PA holds 1.000 | caught |
| M5 eval-time contract +1e-4 | rc=1 `contract_drift` | caught |
| M6 injections placed in val | rc=1 `injection_contamination` (45086 rows) | caught |

## 5. Commits & dev lineage

`9e2d25f` Module 4A preflight+preregistration (frozen contract, 9 unseen scans, G0-G2/LC, M1-M2)
-> `64751e9` Module 4B blind evaluation, G3+M3-M6 gates, PREREG §7 addendum -> this record.
Isolation: this repo never edited the dev repo; dev contract files read-only, digest verified at
every gate. Re-verify closure: `bash src/run_gates.sh` (expect `MODULE 4A+4B GATES: ALL GATES PASS`).
