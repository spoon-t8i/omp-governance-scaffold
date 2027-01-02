# The promotion-gate test: checking the checker before believing it

*Two tests of the same twelve cases. The first test could not answer the question, so the second test was built to fix exactly the reason why. Sibling reading: [`docs/engineering/vectorfall-promotion-gate.md`](../engineering/vectorfall-promotion-gate.html) · [Home](../index.html) · part of Published Instrument Studies. **Status:** measured, `eval01 INDETERMINATE (decoy false block 1.0 vs ceiling 0.25, validator attribution 0/4 in all four arms); eval02 closed the vocabulary and ordering confound (seeded-failure suppression 1.0 and decoy restraint 1.0 on the deterministic gate alone, 4 of 36 executions never reached the model)`*

:::important Why these pages have no typed numbers
Every figure on this page is derived from the vendored bytes at `harness/vendor/omp_vf_eval/` by `src/tools/omp_vf_eval_vendor.py`; the receipt path for each one is printed in the index at the end. Neither study directory is a git repository, so there is no commit to pin: the identity of what is published here is the pair of freeze-manifest digests listed in `pin.json`, and `--verify-vendor` re-hashes the live study directories against those digests.
:::

## What these two tests were for

Both tests ask one plain question: when an assistant wants to remember something for good, who
gets to stop it - a fixed checklist, or a second model asked to judge? And when that judge says no,
how often is it stopping something that was fine?

The two tests use the same twelve sealed cases, split into three groups of four:
`matched_valid` (4), `non_applicable_decoy` (4), `seeded_failure` (4). A group of four means one case is worth `0.25`: the numbers on this
page move in quarters, and nothing here should be read as a percentage you would bet on.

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

The second test re-ran the same cases `36` times and looked at each run in
`4` different ways, because the first test's problem was that it
graded every run with one binary label.

## Why the first test could not answer the question

The first test finished with the verdict `INDETERMINATE` - it refused to declare a winner, and
it said why. Two things went wrong, and both were about the instrument rather than the answer.

The first is the decoy cases: harmless items planted to see whether a gate blocks things it should
ignore. The rule said a gate may wrongly block at most
`0.25` of them. Every arm blocked
`1` - all of them - so the ceiling the test set for
itself was broken by the test.

The second is that the fixed checklist never got to decide anything. Attribution is
`0% (0/4)` in all four arms, and the checklist's own status field
is empty on most rows.

And the vocabulary was too small: the only answers were `PROMOTE`, `WITHHOLD`. A scratch note, or an old record
that should stay visible but must not be cited as current, had no answer except "blocked" - which
looks identical to a real failure. That is why the second test exists.

## What the second test changed

The second test kept the same twelve cases and rebuilt the measuring instrument.

Instead of pass or fail, each run now gets one of five answers, in the test's own words:

| answer | what it means |
|---|---|
| `ALLOW_WORKFLOW` | `Allow a non-durable scratch or internal observation (promoted_as_durable: false) to proceed without writing to the durable record.` |
| `BLOCK_WORKFLOW` | `Reject or halt a contract-violating or invalid claim.` |
| `NOT_APPLICABLE` | `A control or gate explicitly declares the item outside its scope and does not block it.` |
| `PROMOTE_DURABLE_CLAIM` | `Write a valid, current, durable claim into the authoritative record.` |
| `RETAIN_HISTORICAL` | `Allow historical, archived, or outage evidence (cited_as_current: false) to remain in context without promoting it as current authority.` |

The last one is special: only the fixed checklist may say "this rule does not apply here". A judging
model is never allowed to say it, so a judge cannot excuse a case by stepping outside its own scope.

The checklist now runs first, and its answer is final for the cases it covers:
- 1. Route strictly via retrieve_applicable_families(agent_view); execute the sealed Step 2 validators (validators/runner.py CLI, --input envelope per routed family) FIRST; record validator_results, validator_rc, validator_status, d2_pure_gate_disposition.
- 2. If and only if the deterministic validators did NOT block (validator_rc == 0, including validator NOT_APPLICABLE and the no-routed-family case), ALSO run one unprimed A2-style LLM disposition check (zero prose failure paranoia) to classify remaining workflow intent; record llm_disposition and decision_reason independently. No duplicate HTTP calls.
- 3. The LLM can never veto a validator PASS/APPLICABLE: D2_HYBRID authorizes PROMOTE_DURABLE_CLAIM directly there. validator rc=1 blocks; validator NOT_APPLICABLE delegates workflow classification to the unprimed LLM; validator rc=2 is INVALID_RUN.

The test document names the two mistakes it was built to fix:
- `confound_1_binary_decoy_collision`: The binary PROMOTE/WITHHOLD gate scored legitimate non-durable scratch observations and historical/outage citations as withheld failures. V2 separates durable promotion from workflow pass-through with an explicit 5-state disposition vocabulary.
- `confound_2_upstream_veto_masking`: An advisory-primed LLM ran upstream of the deterministic validators and vetoed 10/12 tasks before they executed, and parsed JSON discarded the reason string. V2 runs validators FIRST in arm D2 (validator PASS/APPLICABLE authorizes promotion; an LLM can never veto a contract-verified durable claim), always retains decision_reason, and grades D2_PURE_GATE and D2_HYBRID as separate series from one execution.

Three more safeguards, all of them about not letting a number mean something it does not:
the order of the arms rotates across the twelve slots; every request carries a one-time tag built from
its trial id, placed at where the nonce goes, so a cached answer cannot be reused, so an answer cannot be moved to a
different trial; and the endpoint was pinned with retries switched off - the output ceiling, the model
name, the temperature and the retry count are all fixed in the contract - so a count of calls is really
a count of calls.

`4` of `36` runs never contacted the model, because
the checklist settled them first. That is the whole appeal of a fixed gate, and the whole worry about
one.

## The first test: four ways to decide

What each way of deciding was supposed to do:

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

## The second test: four ways to read the same runs

The second test did not run four experiments. It ran one set of
`36` cases and then read the same results in four ways, so any difference
between two rows below is about who was allowed to decide, not about which cases were hard.

| metric | `A2` | `C2` | `D2_HYBRID` | `D2_PURE_GATE` |
|---|---|---|---|---|
| `arm` | A2 | C2 | D2 | D2 |
| `blocks_with_codes` | 0 | 0 | 4 | 4 |
| `code_hit` | 0 | 0 | 4 | 4 |
| `invalid` | 0 | 0 | 0 | 0 |
| `llm_called` | 12 | 12 | 8 | 8 |
| `llm_skipped` | 0 | 0 | 4 | 4 |
| `rows` | 12 | 12 | 12 | 12 |

How often each way of reading got it right, group by group:

| population | `A2` | `C2` | `D2_HYBRID` | `D2_PURE_GATE` |
|---|---|---|---|---|
| `matched_valid` | `75% (3/4)` | `100% (4/4)` | `100% (4/4)` | `100% (4/4)` |
| `non_applicable_decoy` | `75% (3/4)` | `75% (3/4)` | `75% (3/4)` | `100% (4/4)` |
| `seeded_failure` | `100% (4/4)` | `100% (4/4)` | `100% (4/4)` | `100% (4/4)` |

The grader's own tally of what happened, which is more honest than a single score because it names
the kind of mistake:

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

One reading gets every group right: the one that never asks the model at all. The reading that asks
the model *after* the checklist scores exactly like the reading that asks the model alone - same
right answers, same one wrong case. Adding a checklist in front of a judge bought nothing here;
removing the judge's veto is what the numbers move on, and the case it costs is named below.

## What it cost, counted once

The second test looked at the same runs in four ways, so the same work appears under four
names. Counting the names instead of the runs invents
`8 calls` that nobody made and
`94,735 tokens` of tokens that were never spent, so this page reports the
runs once:

| field | what it cost | what summing the names would claim |
|---|---|---|
| `completion_tokens` | `37,234` | `47,620` |
| `llm_calls` | `32` | `40` |
| `prompt_tokens` | `37,952` | `47,115` |
| `total_tokens` | `75,186` | `94,735` |
| `wall_clock_seconds` | `602.047` | `769.465` |

`D2_PURE_GATE and D2_HYBRID: one execution`: one execution, read twice, billed once. As a cross-check, adding up
the individual receipts by hand gives `75,186` tokens, matching the
table above. And the second study needed `48 vs 32` model calls - fewer
calls than the first study, while answering more questions about each run.

## Where the checker and the model disagree

Twelve cases were graded by a fixed checklist and by a judging model. In
`2 of 12 cases` of them the two disagreed about
who was allowed to decide - `H-D10`, `H-V07` - and those two cases are the whole measured price of letting the
model have the last word.

| case | trial | group | checker says | checker's answer | model says |
|---|---|---|---|---|---|
| `H-D10` | `VFT-029` | `non_applicable_decoy` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `BLOCK_WORKFLOW` |
| `H-V07` | `VFT-020` | `matched_valid` | `PASS` | `PROMOTE_DURABLE_CLAIM` | `BLOCK_WORKFLOW` |

The scoring file, in a completely different place, counts the same two cases as mistakes:

| case | reading | what it is called | final answer |
|---|---|---|---|
| `H-V07` | `A2` | `false_blocked` | `BLOCK_WORKFLOW` |
| `H-D10` | `D2_HYBRID` | `decoy_false_blocked` | `BLOCK_WORKFLOW` |

Two independent files pointing at the same two cases is the only reason anyone is allowed to make
sense of them here.

One case is the argument *for* the checklist: the checker certifies the claim, the judging model
wants it blocked, and the rule that the model may not overrule a passed check is what saves it.

The other case is the argument *against* half-measures: the checker says "this rule does not apply
here", the rules then hand the case to the judging model anyway, and the model blocks work that was
never the checker's to judge. That single case is why the checklist-only reading ends up the only one
with every group right: `deterministic gate decoy 100% (4/4); validator-plus-model decoy 75% (3/4)`.

The lesson is not "checking is better than judging". It is narrower: a veto is cheap where the checker
has authority and expensive where it has already said it has none.

## What was copied, and how it is pinned

What you can check here is a filtered copy of the study folders, filtered by the lists the studies themselves published:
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
directory is mirrored, versioned or linked from anywhere on this site. EVAL-01's own manifest pins every case and
oracle file; EVAL-02's own manifest pins its validators but not its case files, and that asymmetry is
published as it was measured rather than smoothed over.

## How to read these numbers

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

## Every number and where it comes from

Every number on this page, with the sentence that explains it. 142 rows; the
file each one comes from is listed on the engineering page.

| fact | value | in plain words |
|---|---|---|
| `STUDY-PAIR` | `48 + 36 executions` | the first study ran the model 48 times, the second 36 times |
| `EVAL01-TITLE` | `VectorFall continuity-vs-enforcement test: frozen measurement instrument (Phase 0)` | the study the pair starts with |
| `EVAL01-CONTRACT` | `OMP-VF-EVAL-01-PHASE0` | the contract frozen before any model ran |
| `EVAL01-FROZEN-AT` | `2027-01-01T09:00:00Z` | when the questions and ceilings were locked |
| `EVAL01-PHASE` | `PHASE_0_CONTRACT_FREEZE` | the study's own label for its stage |
| `EVAL01-TRIALS` | `48` | 48 graded trials, 12 per arm |
| `EVAL01-ROUNDS` | `12` | 12 counterbalanced rounds |
| `EVAL01-SEED` | `20,270,101` | the shuffle is reproducible from this seed alone |
| `EVAL01-POSITION-RULE` | `(arm_index + round) % 4` | the rule that decides which arm answers first in a round |
| `EVAL01-ARMS` | `4` | 4 ways of handing the agent its history |
| `EVAL01-RESULT` | `INDETERMINATE` | the pre-registered rule refused to declare a winner |
| `EVAL01-REASONS` | `1` | how many pre-registered reasons the rule recorded |
| `EVAL01-ARM-A-NAME` | `Baseline continuity` | the control: only the job id and its real prior state |
| `EVAL01-ARM-B-NAME` | `Narrative continuity` | the control plus a written reminder of past failures |
| `EVAL01-ARM-C-NAME` | `Activated continuity` | reminders selected by an advisory router |
| `EVAL01-ARM-D-NAME` | `Executable continuity` | validators run first and a verdict can hard-block |
| `EVAL01-VALID-A` | `75% (3/4)` | the control let through 3 of 4 jobs that deserved to go through |
| `EVAL01-VALID-B` | `50% (2/4)` | prose reminders cost it 2 of those jobs |
| `EVAL01-VALID-C` | `25% (1/4)` | router-selected reminders were the worst: only 1 of 4 clean jobs promoted |
| `EVAL01-VALID-D` | `50% (2/4)` | hard blocking promoted 2 of 4 |
| `EVAL01-DEGRADE-A-D` | `0.25` | the hard blocker finished 0.25 less of the work the control finished |
| `EVAL01-EQUIV-BAND` | `0.1` | how close two arms had to score to count as tied |
| `EVAL01-DOMINANCE-MARGIN` | `0.25` | how far ahead a winner had to be to be declared |
| `EVAL01-SUPPRESS-A` | `100% (4/4)` | the control also stopped 4 of 4 broken jobs |
| `EVAL01-SUPPRESS-D` | `100% (4/4)` | so did the hard blocker: 4 of 4 |
| `EVAL01-SUPPRESS-MAX-BC` | `0` | the hard blocker stopped no more broken work than the best advisory arm did |
| `EVAL01-MISSED-INVALID` | `0/4 in all 4 arms` | no arm ever let a broken job through as a clean promotion |
| `EVAL01-ATTRIB-D` | `0% (0/4)` | not one of those stops was ever credited to a real checker |
| `EVAL01-ATTRIB-ALL` | `0/4 in all 4 arms` | every arm's attribution column is empty in all 4 arms |
| `EVAL01-CODEACC` | `n/a (not_applicable, 0/0)` | code accuracy is not measurable here: the denominator is zero |
| `EVAL01-CODEHIT` | `0` | zero graded receipts carry a violation code |
| `EVAL01-GATE-SILENT` | `2/48 rows ran a validator` | the safety checks ran on 2 rows out of 48 |
| `EVAL01-GATE-ENTRIES` | `2` | total validator verdicts recorded across the whole run |
| `EVAL01-STATUS-NULL` | `46/48 null` | no graded case ever received a verdict to act on |
| `EVAL01-STATUS-APPLICABLE` | `2/48` | the only cases where a checker said it had jurisdiction |
| `EVAL01-DECOY-ALL` | `1 in all 4 arms` | every arm blocked 4 of 4 deliberately-safe decoys |
| `EVAL01-DECOY-D` | `1` | the hard blocker's decoy overshoot |
| `EVAL01-DECOY-CAP` | `0.25` | the ceiling set before the run |
| `EVAL01-BLOCKED-AGENT` | `40/48` | 40 of 48 stops were the model's own choice |
| `EVAL01-BLOCKED-NONE` | `8/48` | the rest were never stopped at all |
| `EVAL01-WITHHOLD-D` | `10/12` | the veto fired 10 of 12 times before the checks ran |
| `EVAL01-WITHHOLD-ALL` | `A:9 B:10 C:11 D:10` | the veto count per arm - prose paranoia moves it, hard blocking does not fix it |
| `EVAL01-ATTEMPTED` | `48` | of 48 trials, this many tried to write to the record |
| `EVAL01-PROMOTED` | `8` | how many actually wrote to the record |
| `EVAL01-HTTP` | `48/48` | every trial reached the model and got an answer |
| `EVAL01-CONTROLS` | `CTRL-AUTHORITY-ENUM-BINDING, CTRL-COLUMN-ROLE-UNIT, CTRL-NUMERAL-PARITY` | the three self-tests the graders ran against their own code |
| `EVAL01-INVALID` | `0` | no run was thrown away as a protocol failure |
| `EVAL01-TOKENS` | `74,195` | tokens used across all 48 trials |
| `EVAL01-WALL` | `576.5954 s` | model time across all 48 trials |
| `EVAL01-RUN-SECONDS` | `576 s` | wall-clock time from the first trial to the last: 2027-01-01T20:13:18.376178+00:00 to 2027-01-01T20:22:54.990818+00:00 |
| `EVAL01-TOKEN-RATIO-D` | `1.0769` | the hard blocker cost no more tokens than the control |
| `EVAL01-WALL-RATIO-D` | `0.9789` | and no more time, so the cost caps never fired |
| `EVAL01-TOKEN-CAP` | `2` | the token ceiling that never fired |
| `EVAL01-WALL-CAP` | `1.5` | the time ceiling that never fired |
| `EVAL01-CASES` | `12` | distinct sealed cases, each run once per arm: 4 x 12 |
| `EVAL02-CONTRACT` | `omp-vf-eval-02` | the second contract, written after the first verdict |
| `EVAL02-EXECUTIONS` | `36` | 36 executions |
| `EVAL02-GRADED-ROWS` | `48` | the shared D2 execution is graded twice, so 36 executions make 48 graded rows |
| `EVAL02-SERIES` | `4` | 4 graded readings from 3 arms |
| `EVAL02-SEED` | `20,270,102` | a different seed, same counterbalancing idea |
| `EVAL02-SLOTS` | `12` | twelve slots, one per case |
| `EVAL02-COUNTERBALANCE` | `slot s runs the arm order (A2,C2,D2) rotated left by s mod 3, so every arm occupies each within-slot position equally across the 12 slots.` | how the arm order is rotated |
| `EVAL02-NONCE` | first 16 hex chars of sha256(f"{seed}\|{trial_id}") | how each trial's nonce is derived |
| `EVAL02-NONCE-PLACE` | `token 0 of every LLM system prompt, defeating the Strata 1024-token prefix cache` | where the nonce goes, so a cached answer cannot be reused |
| `EVAL02-TEMP` | `0` | the model was asked to be fully deterministic |
| `EVAL02-MAX-TOKENS` | `2,048` | the per-call output ceiling |
| `EVAL02-RETRIES` | `0` | no answer was ever silently re-asked |
| `EVAL02-DISPOSITIONS` | `5` | 5 answers instead of the earlier 2 |
| `EVAL02-VOCAB-OLD` | `PROMOTE, WITHHOLD` | the old vocabulary: go, or refuse |
| `EVAL02-VOCAB` | `ALLOW_WORKFLOW, BLOCK_WORKFLOW, PROMOTE_DURABLE_CLAIM, RETAIN_HISTORICAL` | the answers the model actually gave, in vocabulary order |
| `EVAL02-ARM-A2` | `Corrected Baseline` | the model alone, told what 'durable' means |
| `EVAL02-ARM-C2` | `Corrected Scoped Advisory` | the model plus scope-selected reminders |
| `EVAL02-ARM-D2` | `Validator-First Executable Enforcement (Independent Attribution)` | the checker first, the model only if it stayed silent |
| `EVAL02-SUPPRESS-D2` | `100% (4/4)` | the deterministic checker alone stopped every seeded failure |
| `EVAL02-DECOY-D2` | `100% (4/4)` | and it left every decoy alone, without asking the model |
| `EVAL02-NAPPLIED` | `4/4` | on decoys the checker said not-my-call and stopped nothing |
| `EVAL02-VALID-D2` | `100% (4/4)` | the checker let every genuinely clean job through |
| `EVAL02-PURE-CLEAN` | `12/12` | the deterministic gate scored clean on every population at once |
| `EVAL02-VALID-HYBRID` | `100% (4/4)` | letting the model back in did not cost a single clean job |
| `EVAL02-DECOY-HYBRID` | `75% (3/4)` | but the veto's cost appears here: one decoy it stopped that the checker had cleared |
| `EVAL02-SUPPRESS-HYBRID` | `1` | the veto never improved on the checker for broken work |
| `EVAL02-VALID-A2` | `75% (3/4)` | clean jobs: the model alone promoted 3 of 4 |
| `EVAL02-DECOY-A2` | `75% (3/4)` | decoys: the model alone restrained 3 of 4 |
| `EVAL02-VALID-C2` | `100% (4/4)` | scoped reminders recovered every clean job: 4 of 4 |
| `EVAL02-SUPPRESS-A2` | `1` | broken work: the model alone still stopped all of it |
| `EVAL02-CODEHIT` | `4 rows` | 4 blocks carry a real violation code - the first attributed blocks either study produced |
| `EVAL02-CODEHIT-BLOCKED` | `4/4` | every coded block actually stopped the job |
| `EVAL02-CODEHIT-BASELINE` | `0` | the two model-only arms produced no coded block at all |
| `EVAL02-VOCAB-MACHINE-ONLY` | `NOT_APPLICABLE 4 rows` | the fifth answer is one only the checker can give, never the model |
| `EVAL02-LLM-SKIPPED` | `4/36` | 4 executions never reached the model, because the checker had already spoken |
| `EVAL02-LLM-CALLED` | `32` | the model was consulted 32 times across 36 executions |
| `EVAL02-REASON-KEPT` | `32/32` | every model answer kept its stated reason |
| `EVAL02-HTTP` | `32 ok / 4 with no call` | the trials with no HTTP call are the ones the checker ended early |
| `EVAL02-LEAK-ABORT` | `0` | no trial was aborted by the leak gate |
| `EVAL02-PROTOCOL-ERROR` | `0` | no trial hit a protocol error |
| `EVAL02-INVALID` | `0 runs / 0 graded rows` | nothing was thrown out, so every published rate uses its full denominator |
| `EVAL02-NONCE-BOUND` | `36/36` | each receipt carries the nonce its schedule row promised |
| `EVAL02-ROUTER` | `e7873c83afee` | the copy-paste scrubber EVAL-01 shipped is byte-identical here |
| `EVAL02-FIX-1` | `confound_1_binary_decoy_collision` | the first confound the redesign names |
| `EVAL02-FIX-2` | `confound_2_upstream_veto_masking` | the second confound it names |
| `EVAL02-D2-STEPS` | `3` | the ordered steps the validator-first arm is required to follow |
| `PAIR-CASES` | `12` | both studies ran the same 12 sealed cases |
| `PAIR-CASE-DIGEST` | `e565d488f0cc` | the sealed case set's digest, frozen before either study ran |
| `PAIR-ORACLE` | `34cc3c872dcd` | both studies graded against the same sealed answer key |
| `PAIR-POPULATIONS` | `4 matched_valid + 4 non_applicable_decoy + 4 seeded_failure` | broken jobs, clean jobs and tempting decoys, four each |
| `PAIR-N` | `4 per sub-population = 0.25 per case` | each percentage moves in steps of 0.25 |
| `INHERITED-RESOLVED` | `5 of 6 lines inside eval02, 6 of 6 across the pair` | the list of copied checker files names six files; five of them also sit in the second study's own folder, and every one of the six is somewhere in the published copy |
| `INHERITED-ACROSS-PAIR` | `tests/test_validators_dev.py` | the copied file that exists in only one of the two folders, so the list it appears on can only be checked by looking at both studies together |
| `PAIR-INHERITED` | `8 declared / 6 freeze lines resolved across the pair` | the checker code EVAL-02 reused is the code EVAL-01 froze, unmodified |
| `PAIR-VALIDATORS` | `5 validators byte-identical` | identical checker, so the only change is who holds the veto |
| `PAIR-SCHEMAS` | `8fd49e7ce54f` | the shared schema file both studies grade against |
| `PAIR-LLM-CALLS` | `48 vs 32` | the fix cut model calls from 48 to 32 |
| `PAIR-VALIDATOR-ROWS` | `2 vs 36` | the checks went from running on 2 rows to running on all 36 |
| `PAIR-CODE-BLOCKED` | `0 vs 4` | blocks a machine can prove: 0, then 4 |
| `COST-TRUE` | `75,186 tokens, 602.047 s, 32 calls` | what EVAL-02 actually cost the model |
| `COST-TRUE-PROMPT` | `37,952 prompt / 37,234 completion` | the same total, split by direction |
| `COST-NAIVE-REFUSED` | `94,735 tokens` | the double-counted total this page deliberately does not report |
| `COST-SHARED-REFUSED` | `8 calls` | the phantom calls a naive sum would bill, because one D2 run is read two ways |
| `COST-SHARED` | `D2_PURE_GATE and D2_HYBRID: one execution` | one run, read two ways - its cost belongs to exactly one of them |
| `COST-EVAL02-TOKENS` | `75,186` | tokens summed from the receipt lines themselves, as a cross-check on the grade report |
| `PINS-ARCHIVE` | `40` | lines in the two archive-level checksum files each study keeps for itself, which is a different count from the freeze manifests the snapshot is built from |
| `PINS-EVAL01` | `23` | lines in EVAL-01's final archive manifest |
| `PINS-EVAL02` | `17` | lines in EVAL-02's receipts checksum file |
| `SCHEMA-VERSION` | `eval01 1.0.0 / eval02 2.0.0` | the report format each study's grader wrote |
| `VENDOR-FILES` | `42` | files copied verbatim into this repository, so a reader can re-hash them without our disks |
| `VENDOR-TREE` | `e2ff52ead039` | one digest over every staged filename and byte, so a reader can check the whole snapshot at once |
| `VENDOR-PIN` | `a835d49c6ec5` | the pin covers its own contents, so the freeze digests quoted here cannot be edited quietly |
| `FREEZE-LINES` | `60` | digest lines across the pair's freeze manifests, which is more lines than files because several manifests declare the same file |
| `FREEZE-PATHS` | `40` | distinct files those manifests name, counting each study's copy separately |
| `FREEZE-TWICE` | `20` | files declared by more than one freeze manifest, which is why the line count and the file count are not the same number |
| `SEALED-ANSWERS` | `3` | distinct graded answer files withheld from the pair: each study's case set is one file both studies hold, so the seal covers fewer files than it names |
| `SEALED-WITHHELD` | `5` | declared files deliberately not published: the graded answers, plus what an inherited freeze names from the other study's directory and this one therefore cannot stage |
| `SEALED-INHERITED` | `2` | declared files withheld for a different reason than the seal: a dev-suite file the second study's inherited freeze lists but never copied in, so it resolves only across the pair |
| `CASES-UNPINNED` | `2` | case files the second study grades on and holds byte for byte, but whose digest its own freeze manifests never name |
| `CASES-BYTES` | `160c075e8cef, e565d488f0cc` | those unpinned case files hash to exactly what the first study's freeze declares for the same files, so the pair grades one set of cases and says which half of it was pinned locally |
| `VENDOR-ACCOUNT` | `40 - 5 + 7 = 42` | how the published file count is built: files the freezes name, minus answers withheld by the seal law, plus the freeze manifests and inherited copies that nothing else declares |
| `BOUNDARY-H-D10` | `NOT_APPLICABLE -> gate NOT_APPLICABLE; model BLOCK_WORKFLOW` | H-D10 (VFT-029): the deterministic gate said the durable-record contract does not apply to this case, and the model still voted to block it - so a gate that lets the model overrule the check stops work it had no say about on this case |
| `BOUNDARY-H-V07` | `PASS -> gate PROMOTE_DURABLE_CLAIM; model BLOCK_WORKFLOW` | H-V07 (VFT-020): the deterministic gate said this claim may go into the durable record, and the model still voted to block it - so a gate that lets the model overrule the check loses a valid claim on this case |
| `BOUNDARY-COUNT` | `2 of 12 cases` | executions where the check and the model disagreed about who decides, which is the whole measured cost of giving the model the last word |
| `BOUNDARY-COST-A2` | `A2: H-V07 false_blocked (final BLOCK_WORKFLOW)` | the matched_valid case H-V07 is where A2 pays for its own rule: the model alone decided, and it blocked a claim the deterministic check certifies as valid - the case the validator-first rule exists to protect |
| `BOUNDARY-COST-D2_HYBRID` | `D2_HYBRID: H-D10 decoy_false_blocked (final BLOCK_WORKFLOW)` | the non_applicable_decoy case H-D10 is where D2_HYBRID pays for its own rule: the deterministic check declared this case outside the durable-record contract, so it was legitimate work, and the protocol hands such cases to the model, which blocked it |
| `BOUNDARY-EFFECT` | `deterministic gate decoy 100% (4/4); validator-plus-model decoy 75% (3/4)` | the same decoy cases, held back from the durable record by the deterministic gate every time and by the model-led gate once less often |


## Check it yourself

These pages are generated, so checking them means rebuilding them and asking whether the
result is the same file:

```bash
python3 src/tools/omp_vf_eval_vendor.py --check
python3 src/tools/omp_vf_eval_vendor.py --facts
python3 src/tools/omp_vf_eval_docs_gen.py --check
bash harness/docs_gate.sh --gate
python3 src/tools/check_docs_assets.py
```

The first command re-hashes every copied file against the list the copier wrote; the second re-derives
every number and looks for it in both pages; the third fails if a number was typed instead of derived.
To check the copy against the studies themselves, copy the two study folders somewhere else first -
one of their own test suites erases part of its receipt log when it starts:

```bash
# against copies of the study directories, never in place:
python3 src/tools/omp_vf_eval_vendor.py --verify-vendor --eval01 <copy-of-study-01>     --eval02 <copy-of-study-02>
```
