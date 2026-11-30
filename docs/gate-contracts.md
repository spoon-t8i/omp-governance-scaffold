---
layout: default
---

[&larr; Back to Home](index.html)

# Two Reusable Gate Contracts: Honest Nulls and Self-Reading Gates

Two contracts that arrived as findings from the CFS radio-astronomy campaigns rather than as
design choices. Both are portable: neither mentions a telescope, and both are enforced here by
`harness/prove_gate_harness.py` against this repo's own copy of the planner,
`src/gates/plan_check.py`.

---

## Tier 1: The High-Level Picture (Plain-English Intuition)

A safety check has to be able to say "no" before its "yes" means anything. So every check ships
with a deliberately broken input &mdash; a *negative control* &mdash; and the check is trusted only
if it rejects that input with exactly the one exit code that means "I found the fault." Any other
failure code (a typo in the command, a missing file, a crash) means the check never looked at
anything, and a check that never looked at anything proves nothing at all.

The second contract is about a check that reads the report its own last run wrote. If that check
re-computes the fingerprint of the *old* report using *today's* rules, and today's rules changed
even slightly, the old report can never match &mdash; and the only thing that could have matched is
the new report this very run was about to write. The check then refuses forever, including the one
run that would have fixed it. The rule: judge an old report only by what it says about itself, and
verify a fingerprint only against what this run just produced.

---

## Tier 2: The Contracts

### Contract A: the honest-null exit-code contract

`classify_negative` in `src/gates/plan_check.py` maps the control's exit code to a verdict about
the *gate*:

| exit code | what it means | verdict on the gate | recorded outcome |
| :-- | :-- | :-- | :-- |
| `0` | the control passed | it discriminates nothing | `VACUOUS` / `NEGATIVE_PASSED`, tool exits `1` |
| `1` | the control found the injected fault | falsifiable, the gate can fail | `NON_VACUOUS_DETECTION`, the node advances |
| `2` | argparse or usage error | the gate was never exercised | `VACUOUS_NEGATIVE`, tool exits `2` |
| `126`, `127` | not executable / not found | the gate was never exercised | `VACUOUS_NEGATIVE`, tool exits `2` |
| negative, or above `128` | terminated by a signal | no verdict was reached | `CRASHED_NEGATIVE`, tool exits `2` |
| any other code | a code the contract does not define | cannot vouch for anything | `VACUOUS_NEGATIVE`, tool exits `2` |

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
   fault must also be able to report "nothing here" and have that answer checked.

Origin: `CFS-G7-03` recorded a node as `PROVEN` against a negative that exited `2` &mdash; an
unimplemented `--arm-only` flag that argparse read as a stage path &mdash; and the campaign then
froze a receipt that the control had itself rewritten. Both halves became gates: the exit-code
table above, and the two-sided receipt hash.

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

Companion rules:

* A re-measurement moves a receipt's raw digest and never its content digest; a changed *result*
  must move the content digest. Both directions are gated (`harness/prove_gate_harness.py`).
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
4. If the gate reads a receipt it wrote, grade the stored bytes on their declaration only.
5. Prove each node with `plan_check.py --prove-gate ID` and require
   `NON_VACUOUS_DETECTION` with `CANONICAL_RECEIPT_UNTOUCHED` in the recorded reason.

## Receipts

| figure | what it is | where it is measured |
| --- | --- | --- |
| `47 / 47` | checks in `harness/prove_gate_harness.py`, `0` failures | `python3 harness/prove_gate_harness.py` |
| `10` | of those checks are the Contract B regression added with this page | `git log -1 -p harness/prove_gate_harness.py` |
| `4` vs `5` | volatile fields declared by the deadlocked receipt vs declared by the engine that judged it | `CFS-G8` `perm-record.md` section 8 |

---

*Part of the [OMP Governance Scaffold](index.html). See
[Ten Governance Laws](omp-governance.html) for the rules these contracts implement.*
