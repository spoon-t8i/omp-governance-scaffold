---
layout: default
---

[&larr; Back to Home](index.html)

# Two Reusable Gate Contracts: Honest Nulls and Self-Reading Gates

Two contracts that arrived as findings from the CFS radio-astronomy campaigns rather than as
design choices. Both are portable: neither mentions a telescope, and both are enforced here by
`harness/prove_gate_harness.py` against this repo's own copy of the planner,
`src/gates/plan_check.py`.

| contract | short name | enforced by |
| :-- | :-- | :-- |
| A1 &mdash; the honest-null exit-code law | **A1.3 / G7-03** | `harness/prove_gate_harness.py` cases 1&ndash;6 |
| A2 &mdash; the two-sided `NEGATIVE_PROVEN` outcome gate | **A1.3** | campaign outcome gate + its sabotage arm |
| B &mdash; the self-reading closure-gate anti-deadlock law | **F-4** | `harness/prove_gate_harness.py` case 8 |

---

## Tier 1: The High-Level Picture (Plain-English Intuition)

A safety check has to be able to say "no" before its "yes" means anything. So every check ships
with a deliberately broken input &mdash; a *negative control* &mdash; and the check is trusted only
if it rejects that input with exactly the one exit code that means "I found the fault."

### 1. A broken check is not a failed check

Every program that finishes leaves a number behind: `0` usually means "fine", `1` means "I looked
and I disagree". Most other numbers mean something went wrong *around* the program: `2` is the
code a command line prints when you gave it a flag it does not have or a file it cannot find,
`127` means "that program is not installed", and a code above `128` means the program was killed
before it finished.

Those are not verdicts. A checker that never started, never parsed its arguments, or was killed
halfway has not examined anything, so it cannot have *found* anything. Treating `rc=2` as "the
test failed, therefore the check works" is the mistake that let a campaign mark a gate as proven
against a flag nobody had implemented: the control exited `2`, somebody read that as a failure,
and the gate was certified by a command that had never run. The rule is therefore exact rather
than approximate: **only the one declared failure code counts as a falsification.** Everything
else is recorded as "this gate was never exercised", and the node stays open until the control is
fixed. A missing flag is a typo, and a typo is not evidence.

The same reasoning covers how you read the number. Piping a check through `| tail` reports
`tail`'s exit code, which is `0` almost always &mdash; a genuinely failing check then looks green.
Read the status directly.

### 2. "We found nothing" is a result, and it has to be earned

An experiment can end with an honest zero. If the campaign's only rule is "the check must fail",
then a genuine zero looks like a broken campaign, and the pressure lands in the worst possible
place: someone relaxes a threshold so the run can be called a pass. That is how standards quietly
lower themselves.

So the outcome gate is two-sided. It closes cleanly on a real detection **or** on a proven
absence &mdash; `NEGATIVE_PROVEN` &mdash; and the second branch is allowed only when the check has
just demonstrated three things about itself:

1. **Nobody moved a goalpost.** The thresholds the measuring engine used, the thresholds the
   gate holds, and the thresholds written in the pre-registration document are the same numbers.
2. **The instrument can still find a signal it knows is real.** The same engine, with the same
   frozen thresholds, is run on a planted test case and must detect it. Without this, "nothing in
   the sky" is indistinguishable from "the instrument is broken".
3. **The explanation matches this run.** The written-up diagnosis of *why* nothing was found has
   to reproduce the numbers this run just produced, not the numbers from an earlier, luckier one.

Pass all three and the null closes the node, is recorded as a finding, and claims nothing. Fail
any one and the gate exits `1`. The honesty is in the pairing: the campaign is never forced to
fake a win, and never allowed an unearned one.

### 3. A checker must not lock itself out

Some verification scripts read the report their own previous run wrote, to confirm they are
working over real evidence. There is a trap in that. If the script re-computes the fingerprint of
the *old* report using *today's* rules, and today's rules changed even slightly, the old report
can never match &mdash; and the only file that could ever match is the new report this very run was
about to write. The script then refuses forever, including the one run that would have fixed it.
There is no repair inside the gate, because the file the check demands is the file the check
refuses to let the run create.

The rule that prevents it: **judge an old report only by what it says about itself, and verify a
fingerprint only against what this run just produced.** Nothing stored is ever re-hashed under a
newly widened rule.

---

## Tier 2: The Contracts

### Contract A1: the honest-null exit-code contract

`classify_negative` in `src/gates/plan_check.py` maps the control's exit code to a verdict about
the *gate*. `NEGATIVE_OK_RC = 1` is the only accepted value.

| exit code | what it means | verdict on the gate | recorded outcome |
| :-- | :-- | :-- | :-- |
| `0` | the control passed | it discriminates nothing | `VACUOUS` / `NEGATIVE_PASSED`, tool exits `1` |
| `1` | the control found the injected fault | falsifiable, the gate can fail | `NON_VACUOUS_DETECTION`, the node advances |
| `2` | argparse or usage error | the gate was never exercised | `VACUOUS_NEGATIVE`, tool exits `2` |
| `126`, `127` | not executable / not found | the gate was never exercised | `VACUOUS_NEGATIVE`, tool exits `2` |
| negative, or above `128` | terminated by a signal | no verdict was reached | `CRASHED_NEGATIVE`, tool exits `2` |
| any other code | a code the contract does not define | cannot vouch for anything | `VACUOUS_NEGATIVE`, tool exits `2` |
| timed out (`kind=timeout`) | cut off by `--gate-timeout` | falsified nothing | `INCONCLUSIVE`, tool exits `2` |

Two properties of that table are load-bearing and easy to lose:

* **`rc=1` is the sole valid falsification.** `2`, `126`, `127` and signal codes are not "failures
  of the gate"; they are failures *around* the gate. The planner refuses them, writes no `PROVEN`,
  records the attempt with the raw code in `gate_proof.negative_rc`, and `validate` keeps the node
  a violation until the negative is fixed. The attempt is kept as evidence, never erased.
* **Evidence integrity outranks the exit code.** When the node declares a
  `gate_receipt_path` / `receipt_path`, the planner hashes that file before the control runs and
  again after. Byte-identical is `CANONICAL_RECEIPT_UNTOUCHED`; any difference is
  `RECEIPT_CLOBBERED`, which **overrides the category even when the control exited exactly `1`**
  and exits `1` rather than `2`. A control that destroyed the receipt the positive proof cites has
  invalidated the run whatever it exited, so it gets no raw stamp and no scientific stamp.

What a campaign must pre-register, before it touches data:

1. **Every node's `gate_negative` exits `1`.** Never `2`, never `127`: those are the codes that
   mean "the control never ran", and the planner refuses them &mdash; `rc=1` forever, until the
   negative is fixed. A missing flag is a usage error, and a usage error is not a falsification.
2. **The control must leave the canonical receipt untouched.** The planner hashes the declared
   `gate_receipt_path` on both sides of the control. A control that rewrites it is reported
   `RECEIPT_CLOBBERED`, and evidence integrity outranks the exit code: a control that failed
   exactly as declared but destroyed the receipt the proof cites still proves nothing.
3. **Read `$?` or `PIPESTATUS[0]` directly.** `gate | tail` reports `tail`'s exit code, so a
   failing gate looks like a passing one.
4. **A null is a result, not a failure to produce one.** The same gate that must reject a planted
   fault must also be able to report "nothing here" and have that answer checked &mdash; Contract A2.

Origin: `CFS-G7-03` recorded a node as `PROVEN` against a negative that exited `2` &mdash; an
unimplemented `--arm-only` flag that argparse read as a stage path &mdash; and the campaign then
froze a receipt that the control had itself rewritten. Both halves became gates: the exit-code
table above, and the two-sided receipt hash.

### Contract A2: the two-sided `NEGATIVE_PROVEN` outcome gate

Contract A1 grades one node's control. A2 is the same law applied to a *campaign outcome*, so a
null does not have to be laundered into a pass. Reference implementation: `outcome_checks` in
`harness/g08_s4_gate.py` of the `guppi_gate8` campaign, pre-registered as amendment **A1.3**
("gate semantics on a null campaign &mdash; no threshold touched").

The outcome is one of four values, and the gate exits `0` on exactly two of them:

| condition | outcome | gate exit |
| :-- | :-- | :-- |
| `n_s4 >= CAMPAIGN_MIN_S4`, all controls hold | `POSITIVE` | `0` |
| `n_s4 >= CAMPAIGN_MIN_S4`, a control failed | `POSITIVE_CONTROLS_FAILED` | `1` |
| `n_s4 < CAMPAIGN_MIN_S4`, all three controls hold | `NEGATIVE_PROVEN` | `0` |
| `n_s4 < CAMPAIGN_MIN_S4`, a control failed | `NULL_UNPROVEN` | `1` |

The `campaign_outcome` row passes iff `controls_ok and outcome in ("POSITIVE",
"NEGATIVE_PROVEN")`. The three non-vacuity invariants a null must satisfy, with the check name the
receipt carries:

| invariant (label) | check name | what must hold |
| :-- | :-- | :-- |
| no threshold drift | `bars_match_preregistration` | the bars the engine reported per member, the bars the gate holds, and the bars printed in the pre-registration table are the same numbers (`abs(a-b) > 1e-12` is drift); `CAMPAIGN_MIN_S4` must agree between gate and document |
| reachability proven | `synthetic_reachability_s4` | the same engine under the same frozen bars, run on the seeded synthetic positive control persisted at `run/evidence/g08_synthetic_positive.fil`, must reach `S4` |
| diagnosis binds the blind run | `negative_diagnosis_reproduces` | the diagnosis JSON must bind the same stage-receipt `sha256` and reproduce every member's `snr_max`, `dm_best` and `verdict` (floats to `5e-3`) plus `n_s4`, all re-derived blind by this gate |

`negative_diagnosis_reproduces` is only demanded on the null branch (`n_s4 < CAMPAIGN_MIN_S4`);
the first two are always demanded, so a positive cannot be claimed on drifted bars either.

Its own negative control obeys A1: `python3 harness/g08_s4_gate.py --sabotage
{bar-drift,diagnosis,reachability}` poisons exactly one invariant, re-evaluates the outcome logic
against the canonical receipts, writes nothing canonical, prints
`CANONICAL_RECEIPT_UNTOUCHED`, and **must exit `1`**. If the canonical blind receipt is missing the
arm prints `GATE-ERROR` and exits `2` &mdash; the same "never exercised" refusal, applied to the
control itself. Stringency was added, never removed: `CAMPAIGN_MIN_S4 = 2` and every S4 bar stayed
byte-identical to the pre-registration, and the campaign closed at `n_s4 = 0` of `10` members as
`NEGATIVE_PROVEN`.

### Contract B: the self-reading closure gate (anti-deadlock)

A closure gate may read the canonical receipt its own previous run wrote; that is how it confirms
it is closing over real evidence. It may **not** re-hash those stored bytes under the volatile-key
set of the build running it.

Why the second half matters: a receipt's *content* digest is taken with runtime telemetry (run
time, timestamps, peak RSS, pid, hostname) removed. That set grows whenever a gate adds a
telemetry field. A receipt written when the set was smaller therefore carries a digest that no run
of the current code can reproduce, and a gate that compares the stored digest against a
recomputation refuses every invocation &mdash; including the invocation that would have written a
receipt the current set agrees with. There is no repair inside the gate, because the only file
that could satisfy the check is the file the check refuses to let the run write.

The split that fixes it:

| check | reads | may assert |
| :-- | :-- | :-- |
| declaration | the stored receipt | that it declares every volatile key it actually carries, and declares the timestamp key it excludes |
| content digest | the receipt THIS run just wrote | that the digest matches what this run computed, under the declaration that receipt itself carries |

Nothing is re-hashed on the stored side, so an engine that gains a volatile field cannot
retroactively invalidate a receipt hashed under the older rule.

In this repo the content-only digest is `scientific_sha256`: parse the JSON, drop every key in
`VOLATILE_RECEIPT_KEYS` (`ran`, `timestamp`, `utc_ran`, `elapsed_s`, `wall_s`, `vmhwm_MiB`,
`rss_mib`, `peak_rss_mib`, `pid`, `hostname`, `receipt_sha256`), re-serialize with sorted keys and
tight separators, then hash. Unreadable or non-JSON is a reported error, never a silent fallback to
the raw-bytes hash &mdash; a fallback would let a receipt that stopped being JSON keep a green
scientific pin. The campaign-side engine keeps the same rule under the name `VOLATILE_FIELDS`, and
the nested re-run receipt this run wrote (`run/evidence/g08_closure_rerun.json`) is the only file
the digest check is allowed to grade.

Companion rules:

* A re-measurement moves a receipt's raw digest and never its content digest; a changed *result*
  must move the content digest. Both directions are gated (`harness/prove_gate_harness.py`).
* The digest check must also assert the excluded timestamp key is actually *present* in the
  receipt, so the exclusion is a real exclusion rather than a vacuous one over an absent key.
* If the volatile set genuinely changed and an old digest must be retired, that is a re-pin
  (`plan_check.py --repin ID --why ...`), which runs the same negative-control boundary: an
  unauthorized or unfalsifiable re-pin is refused, and a refused re-pin leaves the pin where it was.
* This is Law 10 from the other side: a stale freeze is re-gated or re-pinned by an authorized
  run, never re-labelled &mdash; and never made unreachable by its own checker.

Origin: `CFS-G8` finding `F-4`. The campaign's closure gate re-hashed its stored canonical receipt
under the current volatile set; that receipt had been written by an older build and declared four
volatile fields where the engine now declared five, so its stored digest matched no list at all.
The gate exited `1` on every run and no run could produce the file it existed to write. The repair
is the two-row split above; the regression is case 8 of `harness/prove_gate_harness.py`, where the
declaration form passes on the first run and on the immediate re-run while the re-hash form refuses
the same bytes twice and cannot be proven.

### Applying either contract to a new campaign

1. Pre-register the exit-code table and the receipt-untouched rule in the campaign's
   `docs/PRE_REGISTRATION.md` before any data is touched (Law 6: contracts and thresholds are
   frozen before the first byte).
2. Give every node a `gate_receipt_path`, so the planner can hash both sides of the control.
3. Write the negative control as an injected fault in the gate's own input, never as a missing
   flag or an absent file.
4. If a null can close a node, make it two-sided: freeze the bars, plant a positive the instrument
   must find, and require the diagnosis to reproduce this run's numbers.
5. If the gate reads a receipt it wrote, grade the stored bytes on their declaration only.
6. Prove each node with `plan_check.py --prove-gate ID` and require
   `NON_VACUOUS_DETECTION` with `CANONICAL_RECEIPT_UNTOUCHED` in the recorded reason.

## Receipts

| figure | what it is | where it is measured |
| --- | --- | --- |
| `47 / 47` | checks in `harness/prove_gate_harness.py`, `0` failures | `python3 harness/prove_gate_harness.py` |
| `61 / 61` | checks in `harness/docs_gate.sh`, `0` failures | `bash harness/docs_gate.sh` |
| `18 / 18` | checks in `harness/seam_gate.sh`, `0` failures | `bash harness/seam_gate.sh` |
| `10` | of those `47` checks are the Contract B regression added with this page | `git log -1 -p harness/prove_gate_harness.py` |
| `3` | sabotage arms a null outcome gate must refuse (`bar-drift`, `diagnosis`, `reachability`) | `guppi_gate8` `harness/g08_s4_gate.py` |
| `4` vs `5` | volatile fields declared by the deadlocked receipt vs declared by the engine that judged it | `CFS-G8` `perm-record.md` section 8 |

---

*Part of the [OMP Governance Scaffold](index.html). See
[Ten Governance Laws](omp-governance.html) for the rules these contracts implement, and
[How Mutant Gates Work](mutant-gates.html) for the end-to-end machinery with receipts.*
