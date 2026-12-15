---
layout: default
title: "CFS Gate 9: Real-Discovery Hunting in 3I/ATLAS - A Receipted Null"
---

# CFS-G9: Hunting a Real Discovery in 3I/ATLAS &mdash; 49 Checks, 7 Arms, Honest Null

> *Every numeral here is a leaf of the sealed receipts vendored at `harness/vendor/guppi_gate9/run/`, written by `src/tools/g9_docs_gen.py`. That script re-computes each receipt's own `scientific_sha256` and refuses to render when a digest, a binding, or a recorded null has moved. Closure schema `cfs-g9-closure/1`, run `56469b9318970a72`, outcome `NEGATIVE_PROVEN`.*

## Part 1 &mdash; what happened, in plain language

![Matched-filter waterfall panels: the synthetic positive control reaches 5-panel grade, the real 3I/ATLAS sweeps do not](assets/g09_waterfall.png)

*Figure. 5 panels, every one re-read from the arm receipts it plots (`5/5` match the gate, tolerance 0.000000001), drawn by `guppi_gate9` from the same staged bytes the gate re-derives. The subject is block `blc32`, role `ON-1`, evaluated at DM 300.375 pc/cm3 and width 2.0 ms; the figure is pinned by `g09_waterfall.json` at 608,960 bytes.*

- **The headline is a negative, and a negative can be a result.** The campaign looked for a dispersed technosignature in real GUPPI observations of the interstellar object 3I/ATLAS and found none: best real candidate 7.9880 matched-filter SNR against a pre-registered bar of 25.0. The outcome is recorded as `NEGATIVE_PROVEN` because the same machinery provably finds a signal when one is there.
- **The archive was staged, not downloaded.** 368,640,000 bytes of range-requested GUPPI data across 12 files, 0.73728 of the 500,000,000 byte budget, zero staging violations, exit 0. Each file is 3,000,000 samples of 256 channels at 0.0001000 s, header 343 bytes.
- **A synthetic pulse was found, loudly.** The Law-2 baseline arm recovers the injection at 583.0657 SNR, DM 302.0 pc/cm3, width 2.0 ms &mdash; the same pipeline that reports nothing on the real sky.
- **Six sabotages were planted, and every one behaved as pre-registered.** See section 4: 7 arms in one run, `8 of 8` checks green (a mutant is *supposed* to trip its own check), plus an isolated single-arm run that honestly exits nonzero.
- **The thresholds were frozen before the hunt.** 21 pre-registered values including SNR bar 25.0, DM grid 0.0 to 1000.0 pc/cm3 in steps of 0.125, and the dispersion constant 4148808 kHz^2 pc^-1 cm^3 ms.

## Part 2 &mdash; the campaign shape

| node | what it had to prove | receipt | result |
|---|---|---|---|
| CFS-G9-01 | real 3I/ATLAS bytes staged inside a frozen budget, and a corrupt input rejected | `g09_stage.json`, `g09_stage_gate_negative.json` | 368,640,000 B staged, 46/50 checks in the corrupt run (the intended failures) |
| CFS-G9-02 | the matched-filter engine itself: fixtures, mutants, resource ceiling | `g09_engine_gate.json` | 25/25 checks, 12 fixture arms, 7976.34 s |
| CFS-G9-03 | blind real-sky sweeps on those bytes plus the Law-2 four-arm gate | `g09_s4_gate.json`, `g09_law2_gate.json` | both sweeps `NULL` on `snr_bar`, law2 8/8 |
| CFS-G9-04 | the closure record: outcome, bindings, and the figure | `g09_closure.json` | 49/49 checks, `NEGATIVE_PROVEN` |

## Part 3 &mdash; the real sky said nothing, twice

Two ON-role sweeps were run blind against the staged bytes. Both are honest nulls: they exit `rc=1` because the candidate fails the pre-registered SNR bar, and the closure record re-derives that verdict from the evidence rather than quoting it.

| sweep | block | best SNR | DM | width | subbands passing | OFF-channel correlation | `rc` | verdict | tripped |
|---|---|---|---|---|---|---|---|---|---|
| `ON-1` | `blc20` | 6.7734 | 348.125 | 2.0 | 0 | 0.2744 | 1 | NULL | `snr_bar` |
| `ON-2` | `blc20` | 7.9880 | 14.875 | 128.0 | 0 | 0.3645 | 1 | NULL | `snr_bar` |

Best of the two: **7.9880** on block `blc20` at DM 14.875 pc/cm3, width 128.0 ms, over 8,001 DM trials. Against the frozen bar of 25.0 that is short by 17.0120, and the closure record re-derives the lock rule independently: `rederived=blc20/ON-2/snr=7.9880 stored=blc20/ON-2/snr=7.9879810184140245`.

Two independent guards keep the null from being an excuse:

- **Synthetic reachability**: the identical pipeline on a planted pulse in the same fixture family returns `S4` (`d5302f8661d49d31`&hellip;), so the null is not a broken detector.
- **Negative diagnosis reproduced**: the same sweep re-run independently trips the same check in both passes (`8fa0c6b9658d37cd`&hellip;), so the failure is deterministic and not a fluke run.

## Part 4 &mdash; Law 2: seven arms, six sabotages

A gate earns trust only by failing on sabotage. `g09_law2_gate.json` runs the baseline plus six mutants over the same staged bytes (injection `dm=300.0,seed=20261131,n=3,amp=8.0,width_ms=2.0`, search role `ON-1`, 24 engine jobs).

| arm | sabotage | checks green | best DM | SNR max | OFF-channel correlation | verdict |
|---|---|---|---|---|---|---|
| `baseline` | none: the injected dispersed pulse is left intact | 8/8 | 302.0 | 583.0657 | 0.5765 | S4 |
| `mut-off-dm-smear` | the OFF stream is smeared to mimic dispersion | 6/8 | 302.0 | 536.1906 | 0.5275 | NULL |
| `mut-sign-flipped-dm` | the dedispersion sign is negated, de-chirping the wrong way | 6/8 | 0.0 | 264.7266 | 0.3759 | NULL |
| `mut-swap-on-off` | ON and OFF roles are exchanged | 5/8 | 259.8 | 9.1928 | 0.5147 | NULL |
| `mut-zero-dm` | dedispersion disabled, so no channel delay is applied | 6/8 | 0.0 | 264.7266 | 0.3759 | NULL |
| `veto-pair` | a copy of the ON channel is planted in the OFF stream | 7/8 | 302.0 | 583.0657 | 0.9700 | VETOED |
| `veto-pair-no-veto` | same planted OFF copy, veto switch off | 8/8 | 302.0 | 583.0657 | 0.9700 | S4 |

What each arm is for: **`baseline`** &mdash; the positive control proves the pipeline can find the signal; **`veto-pair`** &mdash; an OFF channel that correlates with ON is RFI, not sky; **`veto-pair-no-veto`** &mdash; without the veto the same forgery passes: the rule is the gate; **`mut-zero-dm`** &mdash; a broadband blob is not a dispersed pulse; **`mut-sign-flipped-dm`** &mdash; the sign of the delay is part of the law; **`mut-off-dm-smear`** &mdash; a matched OFF trace must not look like a pulse; **`mut-swap-on-off`** &mdash; a real signal on the OFF beam scores below the bar.

The veto pair is the sharp edge: `veto-pair` plants a copy of ON into OFF and the veto fires at correlation 0.9700 (ceiling 0.50), while `veto-pair-no-veto` reaches 583.0657 SNR with the veto disabled &mdash; proof that the rule, not the threshold, is the gate.

And the gate must not grade itself: running a single arm alone (`g09_law2_gate_arm-only_baseline.json`, arm `baseline`) exits `rc=1` with 1 failing check, because an isolated arm is not a comparison. Engine `3403e9962d31`&hellip; is the same binary behind every arm.

## Part 5 &mdash; the engine gate (CFS-G9-02)

25/25 checks over 12 fixture arms, 7976.34 s wall, peak RSS 1043.6 MiB against a 4096 MiB ceiling. Each arm records the checks it tripped; an arm that trips nothing when it should is the failure mode this table exists to catch.

| fixture arm | `rc` | checks tripped |
|---|---|---|
| `g09_fx_cw_both` | 1 | `dispersion_required`, `roll_null`, `subband_coherence`, `veto` |
| `g09_fx_cw_on` | 1 | `dispersion_required`, `roll_null`, `subband_coherence` |
| `g09_fx_mut_off_dm_smear` | 1 | `dispersion_required`, `subband_coherence` |
| `g09_fx_mut_sign_flipped_dm` | 1 | `dispersion_required`, `subband_coherence` |
| `g09_fx_mut_swap_on_off` | 1 | `dispersion_required`, `snr_bar`, `subband_coherence` |
| `g09_fx_mut_zero_dm` | 1 | `dispersion_required`, `subband_coherence` |
| `g09_fx_norss` | 1 | `rss_ceiling` |
| `g09_fx_noveto` | 0 | none |
| `g09_fx_reach300` | 0 | none |
| `g09_fx_reach300_b` | 0 | none |
| `g09_fx_under40` | 1 | `dispersion_required` |
| `g09_fx_veto` | 1 | `veto` |

## Part 6 &mdash; the staging negative control

`g09_stage_gate_negative.json` feeds the staging harness a corrupt budget file (`bad_budget.json`) declaring 500,000,001 bytes staged against the 500,000,000 cap &mdash; one byte over, with its own fraction field left at 0.73728. The harness catches it (`corruption_caught = true`), fails exactly 4 of 50 checks while 46 stay green, and leaves the canonical receipt byte-identical (`canonical_untouched = true`, state `4660de5dc45e095b`&hellip;). 8 self-test fixtures, 0 surviving as intended, 12 files staged under clean exit 0.

| check that was meant to fail | what it guards |
|---|---|
| `p33_bytes_staged_sum_and_doc` | the stated total equals the sum of file sizes |
| `p34_budget_cap_holds` | staged bytes never exceed the frozen cap |
| `p35_frac_of_cap_recomputed` | the quoted fraction is recomputed, not asserted |
| `p49_scientific_sha_recomputed` | the digest binds the numbers, not the prose |

## Part 7 &mdash; the closure record

`g09_closure.json` is the node CFS-G9-04 gate: 49/49 checks green, outcome `NEGATIVE_PROVEN`, 16.33 s, peak RSS 68.6 MiB, 54 citations in `run/REPORT.md` re-verified. The digests it binds are exactly the bytes vendored here &mdash; this page refuses to render if they diverge.

| binding | digest |
|---|---|
| closure | `7fded3c71d948eb0`&hellip; |
| stage receipt | `8ac03e36a9024390`&hellip; |
| engine gate | `6db5e3e349752416`&hellip; |
| node3 gate | `373a95101fad97b0`&hellip; |
| law2 gate | `f5cd464ca5b52d9b`&hellip; |
| waterfall receipt | `33d0331471b2d5f5`&hellip; |
| figure png | `861d055561af1057`&hellip; |

Full check table, emitted by looping over the receipt's own `checks` list:

| check | result | detail |
|---|---|---|
| `required_receipt[run/receipts/g09_stage.json]` | PASS | run/receipts/g09_stage.json |
| `required_receipt[run/receipts/g09_stage_gate.json]` | PASS | run/receipts/g09_stage_gate.json |
| `required_receipt[run/receipts/g09_stage_gate_negative.json]` | PASS | run/receipts/g09_stage_gate_negative.json |
| `required_receipt[run/receipts/g09_engine_gate.json]` | PASS | run/receipts/g09_engine_gate.json |
| `required_receipt[run/receipts/g09_s4_gate.json]` | PASS | run/receipts/g09_s4_gate.json |
| `required_receipt[run/receipts/g09_law2_gate.json]` | PASS | run/receipts/g09_law2_gate.json |
| `required_receipt[run/receipts/g09_waterfall.json]` | PASS | run/receipts/g09_waterfall.json |
| `required_receipt[run/receipts/g09_waterfall.png]` | PASS | run/receipts/g09_waterfall.png |
| `required_receipt[run/REPORT.md]` | PASS | run/REPORT.md |
| `required_receipt[docs/PRE_REGISTRATION.md]` | PASS | docs/PRE_REGISTRATION.md |
| `required_receipt[docs/AMENDMENT_A1.md]` | PASS | docs/AMENDMENT_A1.md |
| `required_receipt[docs/AMENDMENT_A2.md]` | PASS | docs/AMENDMENT_A2.md |
| `stage_digest_recomputes` | PASS | stored=8ac03e36a9024390 recomputed=8ac03e36a9024390 |
| `g09_stage_gate_digest_recomputes` | PASS | stored=c8bf0bd71308128c recomputed=c8bf0bd71308128c |
| `g09_engine_gate_digest_recomputes` | PASS | stored=6db5e3e349752416 recomputed=6db5e3e349752416 |
| `g09_s4_gate_digest_recomputes` | PASS | stored=373a95101fad97b0 recomputed=373a95101fad97b0 |
| `g09_law2_gate_digest_recomputes` | PASS | stored=f5cd464ca5b52d9b recomputed=f5cd464ca5b52d9b |
| `g09_waterfall_digest_recomputes` | PASS | stored=33d0331471b2d5f5 recomputed=33d0331471b2d5f5 |
| `blind_sweep[ON-1]` | PASS | run/evidence/g09_sweep_on1.json verdict=NULL rc=1 want_rc=1 |
| `blind_sweep[ON-2]` | PASS | run/evidence/g09_sweep_on2.json verdict=NULL rc=1 want_rc=1 |
| `lock_rule_rederived` | PASS | rederived=blc20/ON-2/snr=7.9880 stored=blc20/ON-2/snr=7.9879810184140245 |
| `negative_diagnosis_reproduces` | PASS | run/evidence/g09_sweep_ON2_pass2.json tripped=snr_bar pass1=snr_bar |
| `synthetic_reachability_s4` | PASS | run/evidence/g09_s3_reach.json verdict=S4 |
| `campaign_outcome_two_sided` | PASS | outcome=NEGATIVE_PROVEN invariants={'bars_match_preregistration': True, 'negative_diagnosis_reproduces': True, 'synthetic_reachability_s4': True} |
| `bars_frozen_and_match_preregistration` | PASS | n=21 agree=True literals=True in_doc=True |
| `law2_arms_expected_verdicts` | PASS | 7 arms |
| `law2_gate_clean` | PASS | pass=8 fail=0 total=8 |
| `law2_binds_staged_bytes` | PASS | law2=8ac03e36a9024390 stage=8ac03e36a9024390 |
| `law2_isolated_arm_honest_null` | PASS | arm_only_rc=1 arm_only=baseline fail=1 inject=dm=40.0,seed=20261131,n=3,amp=8.0,width_ms=2.0 |
| `law2_script_bound` | PASS | gate=0c919a56c38891e0 |
| `law2_file_bound_to_node3` | PASS | law2_file=6415889e28659ebc |
| `law2_arm_receipts_durable` | PASS | 7 arm receipts re-graded |
| `engine_sha_consistent` | PASS | 3403e9962d31bff5 |
| `honest_null_node1_receipt` | PASS | failing=['p33_bytes_staged_sum_and_doc', 'p34_budget_cap_holds', 'p35_frac_of_cap_recomputed', 'p49_scientific_sha_recomputed'] untouched=True |
| `honest_null_node1_rerun` | PASS | rc=1 canonical_untouched=True corrupt=bad_budget.json |
| `honest_null_node2_logged` | PASS | run/evidence/g09_engine_negative_control.log |
| `waterfall_png_matches_receipt` | PASS | bytes=608960 |
| `waterfall_all_panels_match_gate` | PASS | panels=5 match=5 |
| `waterfall_panels_bound_to_arm_receipts` | PASS | 5 panels |
| `waterfall_arms_cross_run_determinism` | PASS | mut-zero-dm:82baab8d6cc4 veto-pair:00b58b862189 |
| `waterfall_binds_node3` | PASS | gate=373a95101fad97b0 outcome=NEGATIVE_PROVEN |
| `report_citations_recompute` | PASS | cites=54 bad=[] uncited_core=[] |
| `entail_strict_clean` | PASS | rc=0 entail_check REPORT.md: 11 claim(s) over 71 artifact(s): 11 ENTAILED, 0 CONTRADICTED, 0 UNBOUND, 0 DECLARED |
| `spine_check_clean` | PASS | rc=0 result: PASS (0 violation(s)) |
| `dag_upstream_closed` | PASS | done=['CFS-G9-01', 'CFS-G9-02', 'CFS-G9-03'] plan_rc=0 stale=False |
| `closure_receipt_declaration_only` | PASS | carried=['generated_utc', 'peak_rss_mib', 'run_id', 'wall_s'] declared=['generated_utc', 'peak_rss_mib', 'run_id', 'wall_s'] |
| `nested_rerun_clean` | PASS | rc1=0 rc2=0  |
| `closure_receipt_digest_is_content_only` | PASS | stored=953024a8aaef45d3 recomputed=953024a8aaef45d3 |
| `closure_content_reproducible` | PASS | run1=953024a8aaef45d3 run2=953024a8aaef45d3 |

## Part 8 &mdash; frozen bars

21 values, matched against the pre-registration by check `bars_frozen_and_match_preregistration`.

| bar | value |
|---|---|
| `CHAN_CONC_MAX` | 0.250000 |
| `DISP_RATIO` | 3.000000 |
| `DM_HI` | 1000.000000 |
| `DM_LO` | 0.000000 |
| `DM_STEP` | 0.125000 |
| `DM_TOL` | 10.000000 |
| `F2_FORMULA` | 1.000000 |
| `K_MS` | 4148808.000000 |
| `MASK_DEGENERATE_FRAC` | 0.200000 |
| `ROLL_CONTROLS` | 200.000000 |
| `ROLL_SEED` | 20261130.000000 |
| `RSS_CEILING_MIB` | 4096.000000 |
| `SNR_BAR` | 25.000000 |
| `SUBBAND_MIN` | 3.000000 |
| `SUBBAND_N` | 4.000000 |
| `SUBBAND_SNR` | 8.000000 |
| `VETO_CHAN_COS` | 0.500000 |
| `W_MS` | [1.000, 2.000, 4.000, 8.000, 16.000, 32.000, 64.000, 128.000] |
| `ZAP_BANDPASS_Z` | 5.000000 |
| `ZAP_NARROW_FRAC` | 0.050000 |
| `ZAP_NARROW_K` | 8.000000 |

## Part 9 &mdash; honest boundaries

- **This is a null about two beams of one object.** It certifies the detector, the staging discipline and the veto logic on the staged 3I/ATLAS bytes; it does not exclude technosignatures elsewhere in the archive, at other DMs, or in data not staged here.
- **The injections are synthetic.** The positive control proves the pipeline can find an injected dispersed pulse at the recorded S4 grade; it does not claim the sky contains one.
- `g09_stage_gate.json` is deliberately **not** vendored. Its sealed self-test detail strings contain absolute developer paths, and editing a sealed receipt to ship it would break the digest that makes it evidence. The staging gate is therefore cited through the closure check `g09_stage_gate_digest_recomputes` and through the vendored negative control.
- Evidence files under `run/evidence/` of the source campaign are named by digest here but not vendored; only the receipts the page reads are shipped.
- Where this page and the campaign harnesses disagree, the harness wins.

## Related

- [CFS Gate 6](cfs-g6.html) &mdash; the positive-control counterpart: a known spacecraft carrier.
- [CFS Gate 5](cfs-g5.html) &mdash; the promotion seam and the 63 vetoed RFI locks.
- [CFS Gate 4](cfs-gate4.html) &mdash; multi-rotation coherent folding and its receipted null.
- [Two Reusable Gate Contracts](gate-contracts.html) &mdash; the honest-null exit-code law this campaign is built on.
- [Projects](projects.html) &mdash; what is running, what is closed.

_Apache License 2.0 &middot; built by `src/tools/g9_docs_gen.py` from `harness/vendor/guppi_gate9/run/`._
