# CHIME/FRB Catalog 2 Repeater-Governance Audit - Engineering Report
*Engineering track. Sibling plain-English track:
[`docs/plain-english/chime-frb-cat2-repeater-governance.md`](../plain-english/chime-frb-cat2-repeater-governance.html) · [Home](../index.html).*

Every number below is recomputed from `harness/vendor/chime_frb_cat2/` at build time by
`src/tools/chime_docs_gen.py` + `src/tools/chime_vendor.py`; the generator holds no metric literals. The snapshot is digest-pinned against the
source repo's own `SHA256SUMS`, so a receipt edited on either side changes the pin and fails the gate.

## Provenance

| field | value |
|---|---|
| audit source commit | `f3e2af7` |
| vendored snapshot | `harness/vendor/chime_frb_cat2/` (13 files) |
| pin manifest entries | `56` (`.bin` score streams pinned by name, not copied) |
| catalog version | `20251231` (DOI `10.11570/25.0066`) |
| catalog csv | `4,057,396` bytes, `60` columns, sha `5108ada779d2` |
| catalog api sample | sha `180f717edea2` |
| runtime | python `3.14.10 (main, Dec  8 2026, 12:11:07) [GCC 16.2.1 20261122]`, `glibc 2.44`, `x86_64` |
| gpu rule | G0 exits rc=1 whenever CUDA_VISIBLE_DEVICES is set (any value, including empty) - the run is CPU-only by contract |
| packages | numpy `2.5.5`, scikit-learn `1.10.0`, pandas `absent` |
| random seed | `20261226` |
| rulebook digest | `60dd7c13e9bc` (`PREREGISTRATION.md`) |
| permanent-record digest | `f30dfba7369c` (`perm-record.md`) |
| bake-off receipt sha | `cf2997169bd2` |

## Frozen protocol
- Alpha grid: 0.10%, 0.25%, 0.50%, 1.0%, 2.0%, 5.0%, 10.0%.
- `k_max`: 10.0%→75, 5.0%→37, 2.0%→15, 1.0%→7, 0.50%→3, 0.25%→1, 0.10%→0 = floor(alpha x 754).
- M2G threshold rule: tau from val negatives only; strict ceiling count(val_neg>=tau)<=k_max; ties reduce count, recorded honestly.
- M4G threshold rule: tau from val negatives only; k_max=floor(alpha*n_val_neg); strict ceiling count(val_neg>=tau)<=k_max; ties reduce count, recorded honestly; tau applied unchanged to test; paired ablation thresholds each arm at its own val-locked tau at that alpha.
- Score streams vendored as pin names: `10`; streams read by the gate: `20`.
- Module 4 shortlist arm: `observational__A4`.
- Applicability: observational/A1: A1 is morphology-defined (n_subburst only); full/A1: A1 is morphology-defined (n_subburst only).
- Scoring contract: candidate = test repeater source (max score over its test bursts); observational group includes survey metadata (exp_up, exp_low, peak_freq, mjd_inf); FPR is measured against test one-off rows; ranking/prioritization only, no astrophysical causal claim

## Data and splits

| catalog receipt | value |
|---|---|
| rows | 5,045 |
| unique sources | 3,641 |
| TNS-linked burst rows | 4,539 |
| repeater rows | 1,282 |
| one-off sources | 3,558 |
| known repeater sources | 83 |
| multi-burst events | 340 |
| global positive rate | 25.4113% |

| split | rows | sources | positive rows | pos rate | repeater sources | bursts | one-off sources | row sha |
|---|---|---|---|---|---|---|---|---|
| train | 3,030 | 2,185 | 773 | 25.5116% | 50 | 2,742 | 2,135 | `c80505b28d43` |
| val | 1,012 | 729 | 258 | 25.4941% | 17 | 909 | 712 | `a153ee563150` |
| test | 1,003 | 727 | 251 | 25.0249% | 16 | 888 | 711 | `c011dfef6722` |

| overlap pair | rows/sources/events/TNS ids |
|---|---|
| train_test | 0/0/0/0 |
| train_val | 0/0/0/0 |
| val_test | 0/0/0/0 |

Global positive rate `25.4113%`; every split sits within a fraction of a point of it,
and `340` events carry the catalog's split-out sub-burst rows
(`506` extra rows, max `9` rows per event).

## Gates

| gate | verdict | receipt checks |
|---|---|---|
| G2 preflight data | green | catalog bytes/columns/hashes, split sha trio, `0` overlap |
| M2G bake-off | True | `10` cells, `50` operating points, `20` streams |
| M3G review packet | True | `20` entries, `13` shared, `3` arms |
| M4G sweep | True | `10` cells, `70` operating points, `126` ablation tables |

## Bake-off: which seam, which model family
Ten arm/seam cells (`observational` has no morphology-defined A1). Thresholds come from validation
negatives only; test rows are never consulted for calibration.

| cell | features | val PR-AUC | test PR-AUC | test ROC-AUC | head tau | head TP | head FP | achieved FPR | recall | recall 95% CI |
|---|---|---|---|---|---|---|---|---|---|---|
| full/A2 | 27 | 0.6237 | 0.7569 | 0.9137 | 0.5729 | 178 | 59 | 7.8% | 70.9% | 65.0%-76.2% |
| full/A3 | 15 | 0.6766 | 0.6778 | 0.8886 | 0.0801 | 154 | 65 | 8.6% | 61.4% | 55.2%-67.2% |
| full/A4 | 27 | 0.7069 | 0.7830 | 0.9364 | 0.2860 | 208 | 72 | 9.6% | 82.9% | 77.7%-87.0% |
| morphology/A1 | 1 | 0.3985 | 0.4752 | 0.6918 | 0.3573 | 117 | 72 | 9.6% | 46.6% | 40.5%-52.8% |
| morphology/A2 | 11 | 0.5786 | 0.7075 | 0.8911 | 0.5708 | 170 | 62 | 8.2% | 67.7% | 61.7%-73.2% |
| morphology/A3 | 6 | 0.6113 | 0.7195 | 0.8896 | 0.4355 | 172 | 66 | 8.8% | 68.5% | 62.5%-74.0% |
| morphology/A4 | 11 | 0.6321 | 0.7177 | 0.8987 | 0.4440 | 184 | 69 | 9.2% | 73.3% | 67.5%-78.4% |
| observational/A2 | 16 | 0.5363 | 0.5592 | 0.8234 | 0.6195 | 132 | 87 | 11.6% | 52.6% | 46.4%-58.7% |
| observational/A3 | 9 | 0.5245 | 0.5250 | 0.7943 | 0.0927 | 116 | 67 | 8.9% | 46.2% | 40.2%-52.4% |
| observational/A4 | 16 | 0.6013 | 0.5900 | 0.8437 | 0.2180 | 132 | 75 | 10.0% | 52.6% | 46.4%-58.7% |

Best cell `full/A4 0.7830`; worst cell `morphology/A1 0.4752` - the feature seam dominates the model
family choice, which is the point of the bake-off.

## Module 4 sweep and paired ablations
`70` operating points over `10` cells and
`126` paired-ablation tables (`63` row-level, `63
 source-level). On top of the statistics the gate enforces one arithmetic law:

> Durable law: paired-ablation marginals MUST equal - the marginals of each 2x2 table must reproduce the operating point's own
positive count, so a threshold applied to the wrong arm cannot hide inside the table it produced.
Current state: `0/63` contradictions.

| row-level 2x2 @ 10% FPR | units | both catch | A only | B only | neither | McNemar p |
|---|---|---|---|---|---|---|
| full vs morphology (A2) | 251 | 158 | 20 | 12 | 61 | 0.2153 |
| full vs observational (A2) | 251 | 124 | 54 | 8 | 65 | 1.7e-09 |
| morphology vs observational (A2) | 251 | 107 | 63 | 25 | 56 | 6.3e-05 |
| full vs morphology (A3) | 251 | 117 | 37 | 55 | 42 | 0.0758 |
| full vs observational (A3) | 251 | 98 | 56 | 18 | 79 | 1.1e-05 |
| morphology vs observational (A3) | 251 | 80 | 92 | 36 | 43 | 7.9e-07 |
| full vs morphology (A4) | 251 | 178 | 30 | 6 | 37 | 7.0e-05 |
| full vs observational (A4) | 251 | 117 | 91 | 15 | 28 | 1.9e-14 |
| morphology vs observational (A4) | 251 | 94 | 90 | 38 | 29 | 4.9e-06 |

Each row's marginals (`both catch + A only`, `both catch + B only`) are the two arms' own caught-positive
counts at that threshold, and `M4G` requires both sums to equal `251`.

At the 10% head the seam verdict is unanimous: `p <= 6.3e-05`, `p <= 7.9e-07`, `p <= 4.9e-06`
(`3` arms significant). At the 1% tail morphology and observational
metadata are indistinguishable (`p = 0.2100-1.0`), while `full/A2` still beats both
(`p = 0.0039` vs morphology, `p = 0.0052` vs observational);
`2` pair/alpha combinations clear significance at 1%. Tightening the ceiling
shrinks the discordant pairs to single digits, which is why the audit states the seam verdict for the
prioritization regime and explicitly declines it for the tail.

## Review packet and consensus candidates
`20` test one-off entries, `10` catalog properties per entry,
`13` sources shared by two or more arms (`9` exactly two,
`4` all three). Consensus rule as recorded: top-20 per arm of test one-off sources by max source score; shared = in >=2 of the three top-20 lists.
Ranks are positions inside each arm's own top list; scores are the arm's max test score over the
source's bursts.

| source | both seams | morphology | observational | sub-bursts | review properties |
|---|---|---|---|---|---|
| FRB20230107D | 0.976 (rank 1) | 0.868 (rank 13) | 0.942 (rank 1) | 1 | bc_width, dec, dm_fitb, exp_up, fluence, ra, scat_time, sp_idx, sp_run, width_fitb |
| FRB20230825E | 0.814 (rank 2) | 0.890 (rank 11) | 0.814 (rank 2) | 2 | bc_width, dec, dm_fitb, exp_up, fluence, ra, scat_time, sp_idx, sp_run, width_fitb |
| FRB20210925F | 0.764 (rank 3) | 0.966 (rank 4) | 0.598 (rank 3) | 2 | bc_width, dec, dm_fitb, exp_up, fluence, ra, scat_time, sp_idx, sp_run, width_fitb |
| FRB20230502E | 0.764 (rank 4) | 0.894 (rank 10) | 0.482 (rank 8) | 3 | bc_width, dec, dm_fitb, exp_up, fluence, ra, scat_time, sp_idx, sp_run, width_fitb |
| FRB20220621D | 0.678 (rank rank 5) | 0.982 (rank rank 1) | not shortlisted | - | - |

The standout is the informative disagreement: morphology ranks it first among test one-offs while the
observational arm does not shortlist it at all. Under the side-lobe caveat that is exactly the lead
worth monitoring (morphology says repeater, pointing history says nothing) and exactly the lead a
confirmation claim would over-sell.

Packet provenance as recorded by the source repo: `{'m2_receipt_sha256': 'cf2997169bd260e2f9da1f647d3bc8701abf0b489a685e7eb72691c0a2fcf9e6', 'rule': 'post-hoc, zero retraining; frozen float64 streams verified against M2 streams_sha256; properties from raw CSV rows', 'shortlist_selection': 'observational-group cell with highest VAL PR-AUC (val only)', 'streams_sha256': {'full__A4': 'ff8ecbd82efbdb1119ed0dbe581db4c2fff4ae81b9254aca36d5f92f687fd388', 'morphology__A4': '4ca79fec48cde6ea6e37ed2250867a325a57311fa7654825e07de00eb71550c8', 'observational__A4': '58ab8a1884b433fcc1770698f48b9e8a3a5564532085ca63c7ff2126e3a6141a'}}`.

## Fault forensics: the shared-tau bug

| field | value |
|---|---|
| introduced | `fdc80d4` (`run_fpr_sweep.py` and `M4G`) |
| fixed | `de0506f` |
| defect | both arms of a paired comparison were thresholded with arm A's validation `tau`, so |
|  | arm B's false-alarm rate was measured against arm A's goalposts |
| survived | every green M4G check - none compared table marginals to operating points |
| bogus claim | `1%` FPR morphology-vs-observational `p <= 0.004` |
| detection | cross-table marginal audit (`0/63` contradictions on the | ['', 'corrected receipts; nonzero on the pre-fix run'] |
| corrected 1% | `full/A2` vs morphology `p = 0.0039`, vs observational `p = 0.0052`; morphology-vs-observational `p = 0.2100-1.0` (n.s.) |
| corrected 10% | morphology vs observational `p <= 1e-4` |
| durable law | Durable law: paired-ablation marginals MUST equal |
| tables re-audited | `63` row + `63` source |

The gate now recomputes those marginals from the receipts it already reads, so the fault class is closed
by construction rather than by review: a mismatched `tau` produces inconsistent counts in two artifacts
that the same code path emits.

## Vendored inventory

| vendored file | sha256 | in `SHA256SUMS` |
|---|---|---|
| PREREGISTRATION.md | 60dd7c13e9bc | yes |
| perm-record.md | sidecar | n/a |
| run/module2/bakeoff_receipt.json | cf2997169bd2 | yes |
| run/module3/review_packet.json | b6815deca226 | yes |
| run/module4/fpr_sweep_receipt.json | 446bd35dde06 | yes |
| run/preflight/SHA256SUMS | sidecar | n/a |
| run/preflight/download_receipts.json | a95671ea03c4 | yes |
| run/preflight/splits.json | bd515d98b18f | yes |
| run/receipts/G0_env.json | 7d33faafbfc5 | yes |
| run/receipts/G2_preflight_data.json | 209bd7bb693c | yes |
| run/receipts/M2G_gate.json | 7efda31ff9a9 | yes |
| run/receipts/M3G_gate.json | 2c0ffcb0d90f | yes |
| run/receipts/M4G_gate.json | ecb959a2e476 | yes |

The snapshot copies 13 receipt/text files; the `56`-entry manifest also pins
`45` score-stream files (`.bin`) that stay on the source disk
rather than in the website tree - they are hashed by name so a stream swap still breaks the pin.

## Reproduction
- `python3 src/tools/chime_vendor.py --sync-vendor`
- `python3 src/tools/chime_vendor.py --verify-vendor`
- `python3 src/tools/chime_vendor.py --check`
- `python3 src/tools/chime_vendor.py --facts`
- `python3 src/tools/chime_vendor.py --site`
- `python3 src/tools/chime_docs_gen.py --check`
- `bash harness/docs_gate.sh`

Every command runs against the vendored snapshot only; the source repository is never written to.
`--check` is the gate the CI-equivalent harness calls, and `harness/docs_gate.sh` runs it plus the
sabotage arms that prove the checks still bite.

## Scope limits
- Positive-unlabeled data: catalog one-off labels are `not known non-repeaters`; undiscovered repeaters
  sit inside the negative class, so precision against them is a lower bound and the reported recall
  of known repeaters is an optimistic slice of true repeater recall.
- Side-lobe detections can reproduce narrow-band one-off morphology, so a morphology-first ranking is
  a prioritization rule over catalog metadata, not a repeater detector.
- Candidates are `prioritization leads, not confirmed repeaters`; nothing here has been followed up.
- Statistics are catalog-`20251231`-specific; the labels move the moment a second burst
  is published, and the audit claims no astrophysical mechanism.

---
*Generated by `src/tools/chime_docs_gen.py` from `harness/vendor/chime_frb_cat2/` (source commit `f3e2af7`),
facts re-derived by `src/tools/chime_vendor.py`. Plain sibling:
[`docs/plain-english/chime-frb-cat2-repeater-governance.md`](../plain-english/chime-frb-cat2-repeater-governance.html).*
