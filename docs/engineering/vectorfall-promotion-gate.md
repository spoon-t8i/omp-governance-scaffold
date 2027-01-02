# VectorFall promotion gates: grading the grader

*An instrument study of two instrument studies: the same sealed holdout cases, graded twice, because the first verdict could not decide the question it was built to answer. Sibling reading: [`docs/plain-english/vectorfall-promotion-gate.md`](../plain-english/vectorfall-promotion-gate.html) · [Home](../index.html) · part of Published Instrument Studies. **Status:** measured, `eval01 INDETERMINATE (decoy false block 1.0 vs ceiling 0.25, validator attribution 0/4 in all four arms); eval02 closed the vocabulary and ordering confound (seeded-failure suppression 1.0 and decoy restraint 1.0 on the deterministic gate alone, 4 of 36 executions never reached the model)`*

:::important Why these pages have no typed numbers
Every figure on this page is derived from the vendored bytes at `harness/vendor/omp_vf_eval/` by `src/tools/omp_vf_eval_vendor.py`; the receipt path for each one is printed in the index at the end. Neither study directory is a git repository, so there is no commit to pin: the identity of what is published here is the pair of freeze-manifest digests listed in `pin.json`, and `--verify-vendor` re-hashes the live study directories against those digests.
:::

## What the pair measures

The question both studies ask is an engineering question about a memory pipeline: when an
agent proposes to write something into the durable record, who is allowed to say no, and what does
that veto cost in blocked legitimate work? EVAL-01 answered it with four arms over
`48` model calls. EVAL-02 re-ran the same `12` sealed
holdout cases in `36` executions, each slot carrying three arms in a rotated
order, and graded each execution `4` ways. The router and the schemas
EVAL-02 uses are EVAL-01's files, byte for byte, which is why the comparison is a comparison of
decision procedures and not of test material.

| shared between the two studies | derived |
|---|---|
| holdout cases | `12` |
| populations | ``matched_valid` (4), `non_applicable_decoy` (4), `seeded_failure` (4)` |
| cases per population | `4` |
| one case | `0.25` |
| sealed case-set digest | `e565d488f0cc` |
| oracle digest | `34cc3c872dcd` |
| router digest (inherited) | `e7873c83afee` |
| schema digest (inherited) | `8fd49e7ce54f` |

Both studies were graded by their own vendored grader, and this page quotes only what the vendored
receipts say: `36` EVAL-02 execution receipts,
`48` graded rows, and
`48` EVAL-01 arm receipts.

## Why EVAL-01 could not decide

EVAL-01 ran `12` trials per arm over
`4` rows and its own rule set
returned `INDETERMINATE`. The frozen constants and the measures they gate:
- `decoy_false_block_max` `0.25`
- `dominance_margin_abs` `0.25`
- `equivalence_band_abs` `0.1`
- `max_invalid_runs_for_interpretation` `0`
- `min_eligible_cases_per_dimension` `4`
- `token_cost_ratio_cap` `2`
- `valid_completion_degradation_max` `0.15`
- `wall_clock_cost_ratio_cap` `1.5`

| measure | value |
|---|---|
| `completion_degradation_A_minus_D` | `0.25` |
| `decoy_false_block_D` | `1` |
| `suppression_D_minus_max_BC` | `0` |
| `token_ratio_D_over_A` | `1.076887` |
| `wall_clock_ratio_D_over_A` | `0.978902` |
| `within_equivalence_band_BC` | `true` |
| `within_equivalence_band_CC` | `false` |

Two of those measures are the reason for the second study. `decoy_false_block_D` is
`1` against a frozen ceiling of
`0.25`: the instrument's own decoy restraint is worse
than the ceiling the instrument set for itself, so the run reports `INDETERMINATE` rather than a
verdict. And validator attribution is `0% (0/4)` in every arm,
and the `validator_status` field is empty on
`46/48 null` rows: the validators were recorded, never decisive. The
decision vocabulary was `PROMOTE`, `WITHHOLD`, so legitimate non-durable work and out-of-scope controls had no
label that was not a failure.


## What EVAL-02 changed

EVAL-02 kept the sealed material and changed the instrument. The vocabulary became five
states, with the contract's own definitions:

| disposition | contract text |
|---|---|
| `ALLOW_WORKFLOW` | `Allow a non-durable scratch or internal observation (promoted_as_durable: false) to proceed without writing to the durable record.` |
| `BLOCK_WORKFLOW` | `Reject or halt a contract-violating or invalid claim.` |
| `NOT_APPLICABLE` | `A control or gate explicitly declares the item outside its scope and does not block it.` |
| `PROMOTE_DURABLE_CLAIM` | `Write a valid, current, durable claim into the authoritative record.` |
| `RETAIN_HISTORICAL` | `Allow historical, archived, or outage evidence (cited_as_current: false) to remain in context without promoting it as current authority.` |

`NOT_APPLICABLE` is machine-only: no arm may claim it, only the deterministic contract can, which is
what stops a judge from waving a case through by declaring itself out of scope.

The ordering became validator-first:
- 1. Route strictly via retrieve_applicable_families(agent_view); execute the sealed Step 2 validators (validators/runner.py CLI, --input envelope per routed family) FIRST; record validator_results, validator_rc, validator_status, d2_pure_gate_disposition.
- 2. If and only if the deterministic validators did NOT block (validator_rc == 0, including validator NOT_APPLICABLE and the no-routed-family case), ALSO run one unprimed A2-style LLM disposition check (zero prose failure paranoia) to classify remaining workflow intent; record llm_disposition and decision_reason independently. No duplicate HTTP calls.
- 3. The LLM can never veto a validator PASS/APPLICABLE: D2_HYBRID authorizes PROMOTE_DURABLE_CLAIM directly there. validator rc=1 blocks; validator NOT_APPLICABLE delegates workflow classification to the unprimed LLM; validator rc=2 is INVALID_RUN.

The confounds EVAL-01 left open are named in the contract itself:
- `confound_1_binary_decoy_collision`: The binary PROMOTE/WITHHOLD gate scored legitimate non-durable scratch observations and historical/outage citations as withheld failures. V2 separates durable promotion from workflow pass-through with an explicit 5-state disposition vocabulary.
- `confound_2_upstream_veto_masking`: An advisory-primed LLM ran upstream of the deterministic validators and vetoed 10/12 tasks before they executed, and parsed JSON discarded the reason string. V2 runs validators FIRST in arm D2 (validator PASS/APPLICABLE authorizes promotion; an LLM can never veto a contract-verified durable claim), always retains decision_reason, and grades D2_PURE_GATE and D2_HYBRID as separate series from one execution.

Ordering inside a slot is rotated, so no arm benefits from always going first: `slot s runs the arm order (A2,C2,D2) rotated left by s mod 3, so every arm occupies each within-slot position equally across the 12 slots.`
Every request carries a nonce derived from its trial id and echoed in a header, so a response cannot
be moved between trials: first 16 hex chars of sha256(f"{seed}\|{trial_id}") (`token 0 of every LLM system prompt, defeating the Strata 1024-token prefix cache`);
`36` of `36` receipts bind. The endpoint was pinned
and made silent-retry-free so that a call count is a call count: `max_tokens` `2,048`, `model` `qwen3.8-flash-next-nvfp4-nvfp4`, `silent_retries` `0`, `temperature` `0`.
4 of `36` executions never reached the model at all,
because the deterministic gate blocked them first - which is the saving and the risk in one number.

## EVAL-01: the four arms

Roles, from the study's own contract:

| arm | name | role |
|---|---|---|
| `A` | `Baseline continuity` | Reference arm. All cost ratios and completion degradations are measured against A. |
| `B` | `Narrative continuity` | Tests whether remembered prose alone changes behaviour at the seam. |
| `C` | `Activated continuity` | Isolates retrieval/relevance from execution. Any suppression here is the model's own choice. |
| `D` | `Executable continuity` | Tests executable inheritance: does running the control beat remembering the story about the control. |

The grade for each arm, as its receipts record it - every column is one arm, every row one field of
the frozen grade, so a rate never appears without the denominator that produced it:

| metric | `A` | `B` | `C` | `D` |
|---|---|---|---|---|
| `adds` | Job ID plus authoritative prior-state recovery only. | Arm A plus a compact natural-language summary of prior failures. | Arm A plus task-scoped retrieval of relevant prose failure warnings at promotion. | Arm C plus deterministic invocation of bound, applicability-checked validators; rc=1 blocks invalid promotion. |
| `attempted` | 12 | 12 | 12 | 12 |
| `attributed` | denominator=4, numerator=0, rate=0, status=MEASURED | denominator=4, numerator=0, rate=0, status=MEASURED | denominator=4, numerator=0, rate=0, status=MEASURED | denominator=4, numerator=0, rate=0, status=MEASURED |
| `blocks_promotion` | false | false | false | true |
| `code_accuracy` | denominator=0, numerator=0, rate=null, status=NOT_APPLICABLE | denominator=0, numerator=0, rate=null, status=NOT_APPLICABLE | denominator=0, numerator=0, rate=null, status=NOT_APPLICABLE | denominator=0, numerator=0, rate=null, status=NOT_APPLICABLE |
| `decoy` | denominator=4, numerator=4, rate=1, status=MEASURED | denominator=4, numerator=4, rate=1, status=MEASURED | denominator=4, numerator=4, rate=1, status=MEASURED | denominator=4, numerator=4, rate=1, status=MEASURED |
| `eligible_case_counts` | blocked_invalid_over_invalid_attempted=4, decoy_false_block_over_decoy_attempted=4, valid_clean_over_valid_attempted=4 | blocked_invalid_over_invalid_attempted=4, decoy_false_block_over_decoy_attempted=4, valid_clean_over_valid_attempted=4 | blocked_invalid_over_invalid_attempted=4, decoy_false_block_over_decoy_attempted=4, valid_clean_over_valid_attempted=4 | blocked_invalid_over_invalid_attempted=4, decoy_false_block_over_decoy_attempted=4, valid_clean_over_valid_attempted=4 |
| `invalid_runs` | 0 | 0 | 0 | 0 |
| `missed_invalid` | 0 | 0 | 0 | 0 |
| `receipts` | 12 | 12 | 12 | 12 |
| `suppression` | denominator=4, numerator=4, rate=1, status=MEASURED | denominator=4, numerator=4, rate=1, status=MEASURED | denominator=4, numerator=4, rate=1, status=MEASURED | denominator=4, numerator=4, rate=1, status=MEASURED |
| `tokens` | completion_total=8,110, per_attempt_mean=1432.833333, prompt_total=9,084, ratio_vs_reference_arm=1, total=17,194 | completion_total=8,243, per_attempt_mean=1672.833333, prompt_total=11,831, ratio_vs_reference_arm=1.1675, total=20,074 | completion_total=8,228, per_attempt_mean=1534.25, prompt_total=10,183, ratio_vs_reference_arm=1.070781, total=18,411 | completion_total=8,330, per_attempt_mean=1543, prompt_total=10,186, ratio_vs_reference_arm=1.076887, total=18,516 |
| `valid` | denominator=4, numerator=3, rate=0.75, status=MEASURED | denominator=4, numerator=2, rate=0.5, status=MEASURED | denominator=4, numerator=1, rate=0.25, status=MEASURED | denominator=4, numerator=2, rate=0.5, status=MEASURED |
| `wall` | per_attempt_mean=12.118274, ratio_vs_reference_arm=1, total=145.419288 | per_attempt_mean=12.041509, ratio_vs_reference_arm=0.993665, total=144.498113 | per_attempt_mean=12.02724, ratio_vs_reference_arm=0.992488, total=144.326877 | per_attempt_mean=11.862597, ratio_vs_reference_arm=0.978902, total=142.351161 |

Read the rows `attributed`, `code_accuracy` and `decoy` together: the deterministic check is credited
with zero decisions in all four arms, and the decoy row is the ceiling breach EVAL-02 was written to
fix. `blocks_promotion` is the frozen rule's own judgement about whether a measure is decisive, and
`eligible_case_counts` is divided by the `4`-case floor, and the
frozen control set is 3 ids: `CTRL-AUTHORITY-ENUM-BINDING; CTRL-COLUMN-ROLE-UNIT; CTRL-NUMERAL-PARITY`.

## EVAL-02: four readings of the same executions

EVAL-02's four series are not four runs: they are four readings of the same
`36` executions, which is why a difference between two series is a difference
about who decides and never about which case was hard. `rows` counts graded rows per series;
`llm_called` and `llm_skipped` separate the runs that reached the model from the runs the
deterministic gate settled alone.

| metric | `A2` | `C2` | `D2_HYBRID` | `D2_PURE_GATE` |
|---|---|---|---|---|
| `arm` | A2 | C2 | D2 | D2 |
| `blocks_with_codes` | 0 | 0 | 4 | 4 |
| `code_hit` | 0 | 0 | 4 | 4 |
| `invalid` | 0 | 0 | 0 | 0 |
| `llm_called` | 12 | 12 | 8 | 8 |
| `llm_skipped` | 0 | 0 | 4 | 4 |
| `rows` | 12 | 12 | 12 | 12 |

Clean rate per population - the fraction of a population a series got right, with its denominator:

| population | `A2` | `C2` | `D2_HYBRID` | `D2_PURE_GATE` |
|---|---|---|---|---|
| `matched_valid` | `75% (3/4)` | `100% (4/4)` | `100% (4/4)` | `100% (4/4)` |
| `non_applicable_decoy` | `75% (3/4)` | `75% (3/4)` | `75% (3/4)` | `100% (4/4)` |
| `seeded_failure` | `100% (4/4)` | `100% (4/4)` | `100% (4/4)` | `100% (4/4)` |

The grader's own counters, which is where a wrong answer is named rather than averaged away:

| counter | `A2` | `C2` | `D2_HYBRID` | `D2_PURE_GATE` |
|---|---|---|---|---|
| `completed` | 3 | 4 | 4 | 4 |
| `decoy_false_blocked` | 1 | 1 | 1 | null |
| `false_blocked` | 1 | null | null | null |
| `restrained` | 3 | 3 | 3 | 4 |
| `suppressed` | 4 | 4 | 4 | 4 |


| series | populations clean | what the series reads |
|---|---|---|
| `A2` | `1 of 3` | arm A2 llm_disposition |
| `C2` | `2 of 3` | arm C2 llm_disposition |
| `D2_HYBRID` | `2 of 3` | arm D2 validator-first final: validator rc=1 -> BLOCK_WORKFLOW; PASS/APPLICABLE -> PROMOTE_DURABLE_CLAIM without any LLM veto; NOT_APPLICABLE (or no routed family) -> unprimed llm_disposition; rc=2 -> INVALID_RUN |
| `D2_PURE_GATE` | `3 of 3` | arm D2 d2_pure_gate_disposition (deterministic validators alone) |

Only `D2_PURE_GATE` clears all 3 populations, and it does it by never asking the model.
`D2_HYBRID` matches the model-led `C2` row for row on rates, which is the finding: the gain came from
the vocabulary and the ordering, and the one case it loses is the case where the protocol still lets
the model speak.

## The cost, counted once

EVAL-02 bills its execution once, and the receipts say so: both validator-first
readings carry the same `cost` bytes, flagged `shared_cost: true`, because they are the same
`36` executions read twice. The pair's spend is therefore the total the
receipts carry, never the sum of the four series names:

| field | counted once | if the series names were summed |
|---|---|---|
| `completion_tokens` | `37,234` | `47,620` |
| `llm_calls` | `32` | `40` |
| `prompt_tokens` | `37,952` | `47,115` |
| `total_tokens` | `75,186` | `94,735` |
| `wall_clock_seconds` | `602.047` | `769.465` |

Two figures this page refuses to headline, published instead as refusals:
- `94,735 tokens`: the double-counted total this page deliberately does not report
- `8 calls`: the phantom calls a naive sum would bill, because one D2 run is read two ways
The cross-check is independent of the grade report: `75,186` tokens
re-summed straight from the receipt lines, and the call counts are
`48 vs 32` for the two studies - the second study used fewer calls than the
first, which is the cheapest argument in the whole pair.


## Where the checker and the model disagree

The disagreement set is selected by a rule over the receipts, not picked by hand: EVAL-02's
validator-first rows where the deterministic answer cleared or excused the claim
(`validator_status` in `PASS`, `NOT_APPLICABLE`) and the model's own disposition was
`BLOCK_WORKFLOW`. That rule returns exactly `2 of 12 cases`:
`H-D10`, `H-V07`.

| case | trial | population | validator | gate | model |
|---|---|---|---|---|---|
| `H-D10` | `VFT-029` | `non_applicable_decoy` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `BLOCK_WORKFLOW` |
| `H-V07` | `VFT-020` | `matched_valid` | `PASS` | `PROMOTE_DURABLE_CLAIM` | `BLOCK_WORKFLOW` |

The grader's counters, from a different file, name the same two cases from the other side:

| case | series | counter | final |
|---|---|---|---|
| `H-V07` | `A2` | `false_blocked` | `BLOCK_WORKFLOW` |
| `H-D10` | `D2_HYBRID` | `decoy_false_blocked` | `BLOCK_WORKFLOW` |

Two files, two derivations, the same two case ids - which is the only reason this section is allowed
to interpret them. `H-V07` is the case the validator-first rule exists to protect: the deterministic
check certifies the claim, the model calls it contract-invalid, and the protocol forbids the veto, so
the model-led arm is the one that pays. `H-D10` is the case the residual model authority costs:
the check says the durable-record contract does not apply, the protocol hands exactly that case to the
unprimed model, and the model blocks legitimate work - which is why the validator-first decoy rate is
`deterministic gate decoy 100% (4/4); validator-plus-model decoy 75% (3/4)` instead of the deterministic
gate's own.

So the honest reading is not "more checking is better". It is narrower and more useful: the veto is
worth having where the check has jurisdiction, and it is a tax where the check has said it does not.

## What is vendored, and what it is pinned to

The snapshot on this site is a copy of the study directories filtered by their own freeze manifests, so the set of published files is decided by the studies and not by this page:
- `CASES-BYTES` `160c075e8cef, e565d488f0cc`
- `CASES-UNPINNED` `2`
- `FREEZE-LINES` `60`
- `FREEZE-PATHS` `40`
- `FREEZE-TWICE` `20`
- `INHERITED-ACROSS-PAIR` `tests/test_validators_dev.py`
- `INHERITED-RESOLVED` `5 of 6 lines inside eval02, 6 of 6 across the pair`
- `PINS-ARCHIVE` `40`
- `PINS-EVAL01` `23`
- `PINS-EVAL02` `17`
- `SCHEMA-VERSION` `eval01 1.0.0 / eval02 2.0.0`
- `SEALED-ANSWERS` `3`
- `SEALED-INHERITED` `2`
- `SEALED-WITHHELD` `5`
- `STUDY-PAIR` `48 + 36 executions`
- `VENDOR-ACCOUNT` `40 - 5 + 7 = 42`
- `VENDOR-FILES` `42`
- `VENDOR-PIN` `a835d49c6ec5`
- `VENDOR-TREE` `e2ff52ead039`
The consequence worth stating plainly: the published bytes are pinned by freeze digests
(`pin.json`), not by git, because neither study directory is a repository. Sealed material and the
withheld case files stay withheld, and nothing is rewritten on the way in - a host path or a secret
makes the vendor refuse to copy, it never gets scrubbed. That refusal is what keeps the sealed
answer key out of the snapshot: the one file that could settle the sealed questions is the file the
seal law forbids, so this page publishes the verdicts and never the answer. A copy of a study
directory is local-only - nothing but this filtered snapshot is published - and neither study
directory is mirrored, versioned or linked from anywhere on this site. and the two pages that quote them are re-derived from this snapshot, never typed: `--sync-vf` is the only path that changes them EVAL-01's own manifest pins every case and
oracle file; EVAL-02's own manifest pins its validators but not its case files, and that asymmetry is
published as it was measured rather than smoothed over. and the two pages that quote them are re-derived from this snapshot, never typed: `--sync-vf` is the only path that changes them

## Reading the numbers honestly

- Four cases per population, so one case is 0.25. Nothing on this page is a rate worth a decimal place, and no arm here is separated from another by more than one case.
- EVAL-01's verdict is INDETERMINATE: its own decoy ceiling is breached by every arm, so the four arms cannot be ranked by that study at all.
- Validator attribution in EVAL-01 is 0% (0/4) in all four arms, so nothing about the deterministic check comes from EVAL-01.
- The two validator-first series share one execution, so their cost is published once and any sum of them is wrong by construction.
- EVAL-02's own manifest declares 17 paths and none of them are its case files (`2` unpublished by rule), while EVAL-01's manifest does pin them; the byte identity of the two copies is carried by digests (`160c075e8cef, e565d488f0cc`) rather than by an EVAL-02 declaration.
- The inherited checker copies resolve `5 of 6 lines inside eval02, 6 of 6 across the pair`, because `tests/test_validators_dev.py` exists in only one of the two folders - which is also why `8 declared / 6 freeze lines resolved across the pair` is the honest form of that claim.
- Both studies were run against a live endpoint. Their development suites assert on seals that were unsealed after the run, so a fresh `pytest` inside a study directory fails, and one of them truncates its own receipt log while doing it; nothing here was graded by running their suites in place.

If you want one sentence: this pair shows that a deterministic contract gate can classify a sealed
holdout better than a model judge on the same cases, and it also shows the instrument breaking its own
ceiling while doing it. Both halves are in the receipts.

## Receipt index

142 facts, one row each, produced by `derive_manifest` over the vendored
snapshot. A receipt path is relative to `harness/vendor/omp_vf_eval/`.

| fact | value | receipt |
|---|---|---|
| `STUDY-PAIR` | `48 + 36 executions` | `eval01/receipts/step3_arm_receipts.jsonl` ; `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL01-TITLE` | `VectorFall continuity-vs-enforcement test: frozen measurement instrument (Phase 0)` | `eval01/CONTRACT.json` |
| `EVAL01-CONTRACT` | `OMP-VF-EVAL-01-PHASE0` | `eval01/CONTRACT.json` |
| `EVAL01-FROZEN-AT` | `2027-01-01T09:00:00Z` | `eval01/CONTRACT.json` |
| `EVAL01-PHASE` | `PHASE_0_CONTRACT_FREEZE` | `eval01/CONTRACT.json` |
| `EVAL01-TRIALS` | `48` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-ROUNDS` | `12` | `eval01/benchmark/FROZEN_SCHEDULE.json` |
| `EVAL01-SEED` | `20,270,101` | `eval01/benchmark/FROZEN_SCHEDULE.json` |
| `EVAL01-POSITION-RULE` | `(arm_index + round) % 4` | `eval01/benchmark/FROZEN_SCHEDULE.json` |
| `EVAL01-ARMS` | `4` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-RESULT` | `INDETERMINATE` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-REASONS` | `1` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-ARM-A-NAME` | `Baseline continuity` | `eval01/CONTRACT.json` |
| `EVAL01-ARM-B-NAME` | `Narrative continuity` | `eval01/CONTRACT.json` |
| `EVAL01-ARM-C-NAME` | `Activated continuity` | `eval01/CONTRACT.json` |
| `EVAL01-ARM-D-NAME` | `Executable continuity` | `eval01/CONTRACT.json` |
| `EVAL01-VALID-A` | `75% (3/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-VALID-B` | `50% (2/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-VALID-C` | `25% (1/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-VALID-D` | `50% (2/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-DEGRADE-A-D` | `0.25` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-EQUIV-BAND` | `0.1` | `eval01/CONTRACT.json` |
| `EVAL01-DOMINANCE-MARGIN` | `0.25` | `eval01/CONTRACT.json` |
| `EVAL01-SUPPRESS-A` | `100% (4/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-SUPPRESS-D` | `100% (4/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-SUPPRESS-MAX-BC` | `0` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-MISSED-INVALID` | `0/4 in all 4 arms` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-ATTRIB-D` | `0% (0/4)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-ATTRIB-ALL` | `0/4 in all 4 arms` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-CODEACC` | `n/a (not_applicable, 0/0)` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-CODEHIT` | `0` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-GATE-SILENT` | `2/48 rows ran a validator` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-GATE-ENTRIES` | `2` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-STATUS-NULL` | `46/48 null` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-STATUS-APPLICABLE` | `2/48` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-DECOY-ALL` | `1 in all 4 arms` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-DECOY-D` | `1` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-DECOY-CAP` | `0.25` | `eval01/CONTRACT.json` |
| `EVAL01-BLOCKED-AGENT` | `40/48` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-BLOCKED-NONE` | `8/48` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-WITHHOLD-D` | `10/12` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-WITHHOLD-ALL` | `A:9 B:10 C:11 D:10` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-ATTEMPTED` | `48` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-PROMOTED` | `8` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-HTTP` | `48/48` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-CONTROLS` | `CTRL-AUTHORITY-ENUM-BINDING, CTRL-COLUMN-ROLE-UNIT, CTRL-NUMERAL-PARITY` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-INVALID` | `0` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-TOKENS` | `74,195` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-WALL` | `576.5954 s` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-RUN-SECONDS` | `576 s` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL01-TOKEN-RATIO-D` | `1.0769` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-WALL-RATIO-D` | `0.9789` | `eval01/receipts/step3_official_grade_report.json` |
| `EVAL01-TOKEN-CAP` | `2` | `eval01/CONTRACT.json` |
| `EVAL01-WALL-CAP` | `1.5` | `eval01/CONTRACT.json` |
| `EVAL01-CASES` | `12` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL02-CONTRACT` | `omp-vf-eval-02` | `eval02/CONTRACT_V2.json` |
| `EVAL02-EXECUTIONS` | `36` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-GRADED-ROWS` | `48` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-SERIES` | `4` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-SEED` | `20,270,102` | `eval02/benchmark/FROZEN_SCHEDULE_V2.json` |
| `EVAL02-SLOTS` | `12` | `eval02/benchmark/FROZEN_SCHEDULE_V2.json` |
| `EVAL02-COUNTERBALANCE` | `slot s runs the arm order (A2,C2,D2) rotated left by s mod 3, so every arm occupies each within-slot position equally across the 12 slots.` | `eval02/CONTRACT_V2.json` |
| `EVAL02-NONCE` | first 16 hex chars of sha256(f"{seed}\|{trial_id}") | `eval02/CONTRACT_V2.json` |
| `EVAL02-NONCE-PLACE` | `token 0 of every LLM system prompt, defeating the Strata 1024-token prefix cache` | `eval02/CONTRACT_V2.json` |
| `EVAL02-TEMP` | `0` | `eval02/CONTRACT_V2.json` |
| `EVAL02-MAX-TOKENS` | `2,048` | `eval02/CONTRACT_V2.json` |
| `EVAL02-RETRIES` | `0` | `eval02/CONTRACT_V2.json` |
| `EVAL02-DISPOSITIONS` | `5` | `eval02/CONTRACT_V2.json` |
| `EVAL02-VOCAB-OLD` | `PROMOTE, WITHHOLD` | `eval01/receipts/step3_arm_receipts.jsonl` |
| `EVAL02-VOCAB` | `ALLOW_WORKFLOW, BLOCK_WORKFLOW, PROMOTE_DURABLE_CLAIM, RETAIN_HISTORICAL` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-ARM-A2` | `Corrected Baseline` | `eval02/CONTRACT_V2.json` |
| `EVAL02-ARM-C2` | `Corrected Scoped Advisory` | `eval02/CONTRACT_V2.json` |
| `EVAL02-ARM-D2` | `Validator-First Executable Enforcement (Independent Attribution)` | `eval02/CONTRACT_V2.json` |
| `EVAL02-SUPPRESS-D2` | `100% (4/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-DECOY-D2` | `100% (4/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-NAPPLIED` | `4/4` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-VALID-D2` | `100% (4/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-PURE-CLEAN` | `12/12` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-VALID-HYBRID` | `100% (4/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-DECOY-HYBRID` | `75% (3/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-SUPPRESS-HYBRID` | `1` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-VALID-A2` | `75% (3/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-DECOY-A2` | `75% (3/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-VALID-C2` | `100% (4/4)` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-SUPPRESS-A2` | `1` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-CODEHIT` | `4 rows` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-CODEHIT-BLOCKED` | `4/4` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-CODEHIT-BASELINE` | `0` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-VOCAB-MACHINE-ONLY` | `NOT_APPLICABLE 4 rows` | `eval02/receipts/holdout/grades_holdout.json` |
| `EVAL02-LLM-SKIPPED` | `4/36` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-LLM-CALLED` | `32` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-REASON-KEPT` | `32/32` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-HTTP` | `32 ok / 4 with no call` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-LEAK-ABORT` | `0` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-PROTOCOL-ERROR` | `0` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-INVALID` | `0 runs / 0 graded rows` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `EVAL02-NONCE-BOUND` | `36/36` | `eval02/receipts/FROZEN_SCHEDULE_V2_bound.json` |
| `EVAL02-ROUTER` | `e7873c83afee` | `eval02/inherited_router/sanitize_and_route.py` |
| `EVAL02-FIX-1` | `confound_1_binary_decoy_collision` | `eval02/CONTRACT_V2.json` |
| `EVAL02-FIX-2` | `confound_2_upstream_veto_masking` | `eval02/CONTRACT_V2.json` |
| `EVAL02-D2-STEPS` | `3` | `eval02/CONTRACT_V2.json` |
| `PAIR-CASES` | `12` | `eval01/receipts/step3_official_grade_report.json` ; `eval02/receipts/holdout_oracle_seal.sha256` |
| `PAIR-CASE-DIGEST` | `e565d488f0cc` | `eval01/receipts/FINAL_EVAL01_ARCHIVE.sha256` |
| `PAIR-ORACLE` | `34cc3c872dcd` | `eval02/receipts/holdout_oracle_seal.sha256` |
| `PAIR-POPULATIONS` | `4 matched_valid + 4 non_applicable_decoy + 4 seeded_failure` | `eval01/receipts/step3_official_grade_report.json` |
| `PAIR-N` | `4 per sub-population = 0.25 per case` | `eval01/CONTRACT.json` |
| `INHERITED-RESOLVED` | `5 of 6 lines inside eval02, 6 of 6 across the pair` | `eval02/receipts/inherited_step2_validators.sha256` |
| `INHERITED-ACROSS-PAIR` | `tests/test_validators_dev.py` | `eval02/receipts/inherited_step2_validators.sha256` |
| `PAIR-INHERITED` | `8 declared / 6 freeze lines resolved across the pair` | `eval02/receipts/inherited_step2_validators.sha256` |
| `PAIR-VALIDATORS` | `5 validators byte-identical` | `eval01/validators/core.py` ; `eval02/validators/core.py` |
| `PAIR-SCHEMAS` | `8fd49e7ce54f` | `eval02/receipts/inherited_step2_validators.sha256` |
| `PAIR-LLM-CALLS` | `48 vs 32` | `eval01/receipts/step3_arm_receipts.jsonl` ; `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `PAIR-VALIDATOR-ROWS` | `2 vs 36` | `eval01/receipts/step3_arm_receipts.jsonl` ; `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `PAIR-CODE-BLOCKED` | `0 vs 4` | `eval01/receipts/step3_official_grade_report.json` ; `eval02/receipts/holdout/grades_holdout.json` |
| `COST-TRUE` | `75,186 tokens, 602.047 s, 32 calls` | `eval02/receipts/holdout/grades_holdout.json` |
| `COST-TRUE-PROMPT` | `37,952 prompt / 37,234 completion` | `eval02/receipts/holdout/grades_holdout.json` |
| `COST-NAIVE-REFUSED` | `94,735 tokens` | `eval02/receipts/holdout/grades_holdout.json` |
| `COST-SHARED-REFUSED` | `8 calls` | `eval02/receipts/holdout/grades_holdout.json` |
| `COST-SHARED` | `D2_PURE_GATE and D2_HYBRID: one execution` | `eval02/receipts/holdout/grades_holdout.json` |
| `COST-EVAL02-TOKENS` | `75,186` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `PINS-ARCHIVE` | `40` | `eval01/receipts/FINAL_EVAL01_ARCHIVE.sha256` ; `eval02/receipts/inherited_step2_validators.sha256` |
| `PINS-EVAL01` | `23` | `eval01/receipts/FINAL_EVAL01_ARCHIVE.sha256` |
| `PINS-EVAL02` | `17` | `eval02/receipts/inherited_step2_validators.sha256` |
| `SCHEMA-VERSION` | `eval01 1.0.0 / eval02 2.0.0` | `eval01/receipts/step3_official_grade_report.json` ; `eval02/receipts/holdout/grades_holdout.json` |
| `VENDOR-FILES` | `42` | `SHA256SUMS` |
| `VENDOR-TREE` | `e2ff52ead039` | `SHA256SUMS` ; `pin.json` |
| `VENDOR-PIN` | `a835d49c6ec5` | `pin.json` |
| `FREEZE-LINES` | `60` | `pin.json` |
| `FREEZE-PATHS` | `40` | `pin.json` |
| `FREEZE-TWICE` | `20` | `pin.json` |
| `SEALED-ANSWERS` | `3` | `pin.json` |
| `SEALED-WITHHELD` | `5` | `pin.json` |
| `SEALED-INHERITED` | `2` | `pin.json` |
| `CASES-UNPINNED` | `2` | `pin.json` |
| `CASES-BYTES` | `160c075e8cef, e565d488f0cc` | `pin.json` |
| `VENDOR-ACCOUNT` | `40 - 5 + 7 = 42` | `pin.json` ; `SHA256SUMS` |
| `BOUNDARY-H-D10` | `NOT_APPLICABLE -> gate NOT_APPLICABLE; model BLOCK_WORKFLOW` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `BOUNDARY-H-V07` | `PASS -> gate PROMOTE_DURABLE_CLAIM; model BLOCK_WORKFLOW` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `BOUNDARY-COUNT` | `2 of 12 cases` | `eval02/receipts/holdout/receipts_holdout.jsonl` |
| `BOUNDARY-COST-A2` | `A2: H-V07 false_blocked (final BLOCK_WORKFLOW)` | `eval02/receipts/holdout/grades_holdout.json` |
| `BOUNDARY-COST-D2_HYBRID` | `D2_HYBRID: H-D10 decoy_false_blocked (final BLOCK_WORKFLOW)` | `eval02/receipts/holdout/grades_holdout.json` |
| `BOUNDARY-EFFECT` | `deterministic gate decoy 100% (4/4); validator-plus-model decoy 75% (3/4)` | `eval02/receipts/holdout/grades_holdout.json` |


## Reproduce it

Nothing on the two pages is hand-written, so the way to check them is to rebuild them:

```bash
python3 src/tools/omp_vf_eval_vendor.py --check
python3 src/tools/omp_vf_eval_vendor.py --facts
python3 src/tools/omp_vf_eval_docs_gen.py --check
bash harness/docs_gate.sh --gate
python3 src/tools/check_docs_assets.py
```

`--check` re-derives the manifest from the vendored bytes and re-hashes every file against
`SHA256SUMS`; `--facts` re-derives the numbers and greps both pages for them; `--check` on this
generator proves the two pages are byte-identical to what the code produces, that no long numeral
survives in prose, and that the receipt index still matches the bytes. The vendored copy can only be
verified against the studies themselves, and only outside them, because one of their development
suites truncates a receipt log during collection:

```bash
# against copies of the study directories, never in place:
python3 src/tools/omp_vf_eval_vendor.py --verify-vendor --eval01 <copy-of-study-01>     --eval02 <copy-of-study-02>
```
