---
layout: default
---

[&larr; Back to Home](index.html)

# How Mutant Gates Work: Two Readings

Every claim on this page is read out of files in this repository and two campaign repositories,
with the file and the receipt named beside it. The formal statements of the two contracts live on
[Two Reusable Gate Contracts](gate-contracts.html); this page carries the machinery end to end
&mdash; how a gate is actually proven, what each exit code means, how the official record is
protected, and the real failures the machinery caught.

| tier | for whom | covers |
| :-- | :-- | :-- |
| [Tier 1](#tier-1-the-12th-grade-reading) | an attentive reader with no insider background | why passing is not enough, sabotage checks, exit codes in plain words, protecting the official record |
| [Tier 2](#tier-2-the-systems-engineer-reading) | whoever implements or audits a gate | the two-sided contract, the `classify_negative` exit-code table, receipt hashing, volatile stripping, F-4, receipts for every numeral |

---

## Tier 1: The 12th-Grade Reading

### 1. Why "the test passed" is not enough

Imagine a smoke detector. Pressing it once and hearing nothing tells you almost nothing, because
there are two reasons it stayed quiet: the detector works and there is no fire, or the detector is
dead. The only way to tell those apart is to bring the detector something it *should* react to
&mdash; smoke from a match &mdash; and confirm it reacts.

A software check has the same problem. A *gate* is a scripted check that ends by leaving a small
number behind when it finishes: that number is called its **exit code**. By convention `0` means
"everything looked fine" and `1` means "I found a problem". But a gate that prints `0` has never,
by itself, proven that it could ever print anything else. It might be a gate that prints `0` no
matter what. So every gate in this system ships with a **mutant**: a deliberately broken input
&mdash; a sabotaged file, a faked signal, a flipped sign &mdash; that a *working* gate must
reject. The mutant arm is only accepted if the gate rejects the sabotage with exactly the one
exit code that means "I found the fault": `1`.

A gate that cannot say no has not said yes to anything. That single sentence is the whole design.

### 2. The two arms, and the numbers they leave behind

Every proof has two runs. The **positive arm** runs the gate on the real thing; it must leave `0`.
The **mutant arm** (engineers call it a *negative control*) runs the same gate on the deliberate
break; it must leave `1`. The number the gate leaves behind decides everything:

| number left behind | what it really means | is it a catch? |
| :-- | :-- | :-- |
| `1` | "I looked, and I found the fault" | yes &mdash; the only accepted catch |
| `0` | "I looked, and the sabotage looked fine to me" | no &mdash; the checker is blind |
| `2` | "I never even got to look" (the command itself was wrong) | no &mdash; and this one is a trap |
| `126` / `127` | "the program I was told to run does not exist or cannot run" | no |
| killed by a signal | "it died mid-thought" | no |

The trap is `2`. That number usually comes not from the gate but from the command line itself
&mdash; a mistyped flag, a file in the wrong place. The gate never ran, so it made no claim about
the sabotage either way. Treating "the control crashed before doing anything" as if it were "the
control failed to catch the fault" poisons the record in exactly the direction that matters: it
makes a working gate look unproven, or &mdash; worse, and this actually happened &mdash; an old
version of the bookkeeping recorded such a run as *proven*, and a whole research campaign froze on
top of it. The rule now is blunt: **only `1` counts as a catch; every other number is recorded as
"this control proved nothing", and the node stays open.**

A real receipt of the trap: a sabotage command invented a flag (`--arm-only`) that the gate never
implemented, so the gate printed `GATE-ERROR missing stage receipt --arm-only` and exited `2` in
ten milliseconds &mdash; far too fast to have touched any telescope data
([archived receipt](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/archive/gates/plan--CFS-G7-03-negative_20261130T021810133232.log)).

### 3. The sabotage is not allowed to edit the report card

When a gate passes, it writes an official record: a **receipt** &mdash; a saved file with the
verdict and the numbers, the one artifact a later claim may cite. Running the sabotage next is
risky for a subtle reason: a sloppy sabotage script might *overwrite* that receipt while "proving"
the gate fails. Then the record no longer proves anything. (One campaign's sabotage arm really did
rewrite the gate's own receipt file mid-proof.)

The protection is simple: take a **fingerprint** of the receipt file &mdash; a SHA-256 hash, a
164-digit code that changes if even one character of the file changes &mdash; before the sabotage,
and again after. Same fingerprint: the proof is stamped `CANONICAL_RECEIPT_UNTOUCHED`. Different:
the verdict is `RECEIPT_CLOBBERED` and the whole proof is refused *even if the sabotage exited the
correct `1`*. An alarm that edits its own logbook has not demonstrated anything.

### 4. The fingerprint ignores the clock, not the results

Receipts carry two kinds of contents: results (the numbers that matter) and telemetry (when it
ran, how much memory it used). Telemetry legitimately changes on every re-run, so a fingerprint
that includes it would report "the record changed!" every single time &mdash; even though nothing
scientific changed. The system therefore computes a second, content-only fingerprint that strips a
declared list of **volatile fields** (timestamps, memory watermarks) before hashing. Two rules
follow. First, stripping is a *declared* list, never a guess: a field is volatile only because
somebody wrote down that it is. Second, always name which fingerprint you are quoting &mdash; raw
bytes and content-only bytes give different, equally-correct numbers for the same file.

### 5. A grader who reads their own answer sheet (the F-4 rule)

Some gates read their own previous receipt to do their job &mdash; a closing gate that checks the
numbers of the gates before it. That creates a loop hazard: today's rules for "which fields count
as volatile" get compared against bytes that were hashed under *yesterday's* rules, and the old
receipt matches no digest the new code can compute. In one real campaign the engine added a fifth
volatile field while the stored receipt declared only four &mdash; every re-run of the closing
gate then refused, forever, including the run whose whole purpose was to rewrite that receipt.
The gate was deadlocked on its own output. The rule that ended it, called **F-4**: judge stored
bytes by the rules written inside them, and check a fingerprint only against what *this run* just
wrote. (Like grading a student by the answer key that shipped with their edition of the book.)

### 6. "Nothing found" is not the same as "broken"

A radio telescope pipeline that reports *no signal found* is telling the truth about the sky, not
malfunctioning &mdash; provided you know the pipeline *could* have found one. That is the
**honest null**: the sabotage arm first proves the detector reacts to a planted fake signal, and
only then does "nothing in the real data, exit `1`, here are the exact checks that came up short"
earn the verdict `NEGATIVE_PROVEN`. "Nothing" becomes a discovery-grade answer precisely because
the sabotage proved the noticer can notice. What is never accepted: silence with no sabotage
result, a usage error, or a "nothing" that doesn't name which checks tripped &mdash; those are an
unplugged detector, not a clean sky.

### 7. How small sabotages hide &mdash; three true stories

- **The sabotage that quietly stopped landing.** One sabotage edits a source file with a
  find-and-replace targeting one line. A code formatter later re-wrapped that line across two, the
  edit silently hit nothing, the gate exited `2` ("I never got to look") &mdash; and the run looked
  like an uncaught fault for entirely the wrong reason. Fix: anchor sabotage edits on short lines
  the formatter never moves, and re-run every sabotage lane after any reformat.
- **The harness that measured its own footprints.** A closing check proved its result was
  reproducible by running itself twice and comparing. But it saved its scratch notes into a folder
  that another part of the check counts files in. Run one counted 68 artifacts, run two counted 69
  &mdash; one digit differed, the reproducibility check failed, and it could *never* pass, because
  it was measuring its own scratch. Fix: scratch goes outside the counted area, in `/tmp`, deleted
  after reading.
- **The sabotage that exited `0`.** If the sabotage command finishes with `0`, either the checker
  is blind or the sabotage did nothing &mdash; both are failures. The site's own documentation gate
  has three sabotage arms, and its rule is: an arm exits `1` only when its sabotage fired; an arm
  that exits `0` (blind sabotage) makes the main gate *refuse to pass*. A control that certifies
  itself is not a control.

---

## Tier 2: The Systems-Engineer Reading

All line references are to
[`src/gates/plan_check.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/gates/plan_check.py)
and
[`harness/prove_gate_harness.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/harness/prove_gate_harness.py)
in this repo unless named otherwise.

### 1. The contract surface

A plan node declares the whole two-sided contract as fields: `gate` (positive command),
`gate_negative` (control command, run from the same project root, run *after* the positive),
`gate_receipt` / `gate_receipt_path` (the canonical receipt the gate writes), and the optional
`gate_negative_receipt`. `--run-gate NODE` executes the positive and archives its output but
proves nothing; `--prove-gate NODE` runs both arms and stamps `node.gate_proof` with
`positive_rc`, `negative_rc`, `proven`, `verdict`, `negative_reason`, and &mdash; when a receipt
survives &mdash; both receipt digests.

| `--prove-gate` exit | condition | node state |
| :-- | :-- | :-- |
| `0` | positive `rc==0` **and** control `rc==1` **and** canonical receipt hash unchanged &rarr; `PROVEN` | advances |
| `1` | control `rc==0` &rarr; `VACUOUS` / `NEGATIVE_PASSED`; or receipt hash moved between the two sides &rarr; `RECEIPT_CLOBBERED` (outranks a correct `rc==1`) | does not advance |
| `2` | positive gate failed; control `rc==2`, `126`, `127`, or a signal &rarr; `VACUOUS_NEGATIVE` / `CRASHED_NEGATIVE`; declared receipt missing or unparseable | does not advance &mdash; this is the CFS-G7-03 shape |

`validate()` closes the loop: a `closed` node that declared `gate_negative` must carry a
`gate_proof` verdict `PROVEN`, else `--check` refuses it ("never shown able to fail"). `--repin`
runs the *same* boundary &mdash; a control that exits `2` cannot authorize a frozen-claim re-pin
either.

### 2. `classify_negative` &mdash; the honest-null exit-code law (A1.3)

```python
NEGATIVE_OK_RC = 1

rc == 1            NON_VACUOUS_DETECTION   the one falsification
rc == 0            NEGATIVE_PASSED         "it passed, so the gate discriminates nothing"
rc == 2            VACUOUS_NEGATIVE        "usage/CLI error, the gate was never exercised"
rc in (126, 127)   VACUOUS_NEGATIVE        command not found or not executable
rc < 0 or rc > 128 CRASHED_NEGATIVE        terminated by a signal
otherwise          VACUOUS_NEGATIVE        undefined code; the detail names it
```

The asymmetry between `1` and `2` as engine outcomes is deliberate: `rc==0` is a *statement the
gate made* (it looked at the sabotage and saw nothing wrong) so it is a gate defect and exits `1`;
`rc==2/126/127`/signal is *no statement from the gate at all* &mdash; the CLI, the shell, or the
kernel answered &mdash; so nothing is known and the engine exits `2` without advancing the node.
The engine comment records why: "CFS-G7-03's registered negative exited 2 &mdash; an unimplemented
`--arm-only` flag, read as a stage path &mdash; and `--prove-gate` recorded that as PROVEN, then
the campaign froze on it. A control that never ran is not a falsification." Last-line discipline
(F9): each arm prints `checks: N` as its final line, and no `| head` / `| tail` is ever allowed on
gate output (exit-code masking, fork invariant GI-007).

### 3. Canonical-receipt preservation, in order

1. Positive gate runs; `rc==0` required.
2. `rec_before = canonical_file_sha256(receipt)`; `sci_before = scientific_sha256(receipt)` &mdash;
   both computed **from the bytes the positive gate left, before the control runs**. Hashing again
   afterward would let a rewriting control move the very pin it must leave alone.
3. Control runs; `rec_after = canonical_file_sha256(receipt)`.
4. `rec_before == rec_after` &rarr; `negative_reason` gains `CANONICAL_RECEIPT_UNTOUCHED`, and
   `gate_proof` is stamped with both the raw and the scientific digest of the surviving receipt.
5. `rec_before != rec_after` &rarr; `RECEIPT_CLOBBERED`, exit `1`, and *neither* digest is stamped
   &mdash; a clobbered receipt certifies nothing, so the closure table gets no pin from it.

A declared receipt that fails to parse refuses the whole proof with exit `2`: neither side can be
bound to it.

### 4. Volatile stripping and the two digests

`scientific_sha256` = SHA-256 over `json.dumps(_strip_volatile(doc), sort_keys=True,
separators=(",", ":"))`. The effective volatile set for a receipt is the union of the fields the
receipt *itself declares* (`volatile: [...]`) and the engine set `VOLATILE_KEYS`
(`ran`, `timestamp`, `timestamp_utc`, `vmhwm_KiB`, `vmhwm_MiB`, `rss_mib`, `duration_ms`). The
union matters: `duration_ms` never appears in a gate-written receipt because the gate omits it and
the engine appends it when it writes the gate receipt &mdash; it lives in the engine set only.
Consequence enforced by the two digests: a re-run that moves only telemetry leaves the scientific
pin intact, while a changed *result* moves it; the closure re-gates on the scientific digest, so
the same measurement cannot re-stale the closure. Quote the field name beside any digest you cite:
raw-bytes and stripped-bytes digests of the same file differ, and both are correct
(`guppi_gate9/perm-record.md` &sect;2).

### 5. F-4: the self-reading closure gate anti-deadlock law

The rule: **grade stored bytes by what they declare; verify a digest only against what this run
just wrote.** The harness pins both sides of it (`prove_gate_harness.py` case 8): a fixture gate
that reads its own receipt under *declaration-based* grading passes on run 1, passes on run 2,
moves telemetry between runs (`rss_mib` 412 &rarr; 413) while the content digest stays identical,
and `--prove-gate` returns `PROVEN` with `CANONICAL_RECEIPT_UNTOUCHED`. The same gate run in
*re-hash* mode &mdash; stored bytes judged under today's volatile set &mdash; exits `1` with
`VOLATILE_SET_DRIFT` on every run, never manages to rewrite the receipt it demands, and cannot be
proven (exit `2`, `NOT PROVEN`): a permanent deadlock, not a one-time repair. The real incident:
`CFS-G8`'s closure gate re-hashed the stored receipt under the new engine volatile set (receipt
declared 4 fields, engine declared 5), so the old bytes matched no digest the new code could
compute and every run refused &mdash; repaired by `--re-pin`, then fixed structurally by F-4.

### 6. Honest nulls and `NEGATIVE_PROVEN`

A scientific NULL is a first-class outcome; a broken engine is not. The outcome gate records
`NEGATIVE_PROVEN` only when the same run reports `verdict=NULL` *and* `non_vacuity_ok` *and*
`tripped` names the bars that failed &mdash; a NULL with empty `tripped` means the detector never
evaluated anything. The sabotage side names its arms: `guppi_gate8`'s `harness/g08_s4_gate.py`
declares three (`bar-drift`, `diagnosis`, `reachability`) and refuses all three with `rc==1`.
Field example from `guppi_gate9`: real-sky maximum matched-filter SNR `7.9880` against the frozen
bar `25.0`, blind sweeps exit `rc=1` naming `snr_bar`, while the same pipeline recovers a planted
synthetic injection at `583.0657` &mdash; the forced-arm baseline receipt
(`harness/vendor/guppi_gate9/run/g09_law2_gate_arm-only_baseline.json`) shows the arm tripping
`dispersion_required` as designed. That pairing &mdash; sabotage reacts, sky does not &mdash; is
what turns "no discovery" into a publishable, receipted negative.

### 7. Enforcing the enforcers

- `harness/prove_gate_harness.py` (47 checks, 8 cases) drives this repo's own `plan_check.py`
  against a throwaway plan: case 1 rc=2 refused as `VACUOUS_NEGATIVE` with node left open; case 2
  rc=0 refused as `VACUOUS`/`NEGATIVE_PASSED`; case 3 rc=1 proves; case 4 `127` and `SIGKILL`
  refused (`VACUOUS_NEGATIVE` / `CRASHED_NEGATIVE`); case 5 receipt hashed on both sides, clean
  control stamped, rewriting control refused with both stamps absent; case 6 scientific digest
  ignores telemetry and catches a changed result; case 7 `--repin` honors the same boundary; case 8
  F-4 both ways.
- `harness/docs_gate.sh` (104 checks offline, 105 when the published-pages row can be graded) guards the page you are reading: it regenerates every
  generated page into a scratch copy and refuses *any* byte of difference, rebuilds
  `llms-full.txt` with `--check`, verifies `gate wrote nothing under docs/` by tree digest,
  refuses a page href that resolves on disk yet 404s on the published site, grades `llms.txt`
  two-sided (every entry resolves, and every published page has an entry), requires the served page
  to equal the page HEAD holds, requires a sync arm's output to reach HEAD whole, and runs
  twenty-four sabotage arms that must each exit `1`: three page-level arms
  (`--mutant-stale-numeral`, `--mutant-stale-bundle`, `--mutant-missing-asset`), four radio arms
  (`--mutant-stale-radio`, `--mutant-stale-live`, `--mutant-live-render`, `--mutant-glued-marker`),
  two site-map arms (`--mutant-dead-page-href`, `--mutant-missing-index-entry`), six arms in the
  `rrat` family and eight in `mdwarf`
  (`--mutant-stale-<fam>`, `--mutant-stale-<fam>-region`, `--mutant-stale-<fam>-llms`,
  `--mutant-vendor-drift-<fam>`, `--mutant-pin-stale-<fam>`, `--mutant-fact-drift-<fam>`, and for
  `mdwarf` also a page blind to its own campaign and a stripped generated region), and one sync arm
  (`--mutant-partial-sync`) that half-commits a sync in a throwaway clone. An arm whose sabotage did
  not fire exits `0` and the positive run refuses to pass.
- `spoon-t8i-omp-fork` `harness/fork01_negative.sh` is a minimal worked example: two mutants,
  each printing the gate's own refusal and `CANONICAL_RECEIPT_UNTOUCHED`, ending
  `NON_VACUOUS_DETECTION fork01: all mutants rejected, receipt untouched`, exit `1`
  (receipt `archive/gates/plan--FORK-01-negative_20261202T001446621450.log`, commit `8b9f35e`).

### 8. Failure modes the machinery actually caught

| # | mode | what happened | how it presents now | receipt |
| :-- | :-- | :-- | :-- | :-- |
| 1 | `rc=2` recorded as a catch | unimplemented `--arm-only` flag read as a stage path; gate never ran (10.7 ms); old engine logged `PROVEN`; campaign froze | `VACUOUS_NEGATIVE`, exit `2`, node not advanced | `src/archive/gates/plan--CFS-G7-03-negative_20261130T021810133232.log`, commit `d4037c4` |
| 2 | control rewrites the evidence | the `--arm-only` control overwrote `run/receipts/g03_law2_gate.json` between the two hashes | `RECEIPT_CLOBBERED`, outranks a correct `rc==1`, no digests stamped | `plan_check.py` prove-gate; harness case 5 |
| 3 | self-reading deadlock | closure gate re-hashed its stored receipt under today's volatile set; stored declared 4, engine declared 5 &rarr; matched nothing, refused forever | declaration-based grading; `VOLATILE_SET_DRIFT` only ever on the (rejected) re-hash lane | `CFS-G8` `perm-record.md` &sect;8; harness case 8 |
| 4 | gate measuring its own scratch | nested rerun wrote scratch into `run/evidence/`; artifact count 68 &rarr; 69; reproducibility check differed by one digit and could never close | scratch in `/tmp`, loaded by absolute path, unlinked after read | `guppi_gate9/perm-record.md` &sect;3 |
| 5 | anchor drift | a mutant `sed` was coupled to rustfmt formatting (`chain_width` 60 re-wrapped the guard call); the edit silently stopped landing; `rc=2` then reads as `VACUOUS_NEGATIVE` | anchor on short guard lines; re-run every negative lane after any reformat | `spoon-t8i-omp-fork/perm-record.md`, durable rules |
| 6 | sabotage that exits `0` | a control that passes either proves the gate blind or proves the control inert | `NEGATIVE_PASSED` refusal; `docs_gate.sh` mutant arms refuse on a blind arm | harness case 2; `docs_gate.sh` arm contract |
| 7 | telemetry re-stamping closure | a re-measurement that moved only `vmhwm` moved a naive closure hash and re-staled a proven closure | scientific digest strips declared + engine volatile fields before hashing | harness case 6; &sect;4 above |
| 8 | declared arm never run | the gate advertised 24 sabotage arms but its `--gate` loop drove 16: six `rrat` arms and two `mdwarf` arms, each proven to exit `1` by hand, so an arm going blind (sabotage no longer landing &rarr; exit `0`) changed no tally | the loop drives every declared arm; adding eight raised the offline tally 89 &rarr; 104 checks | `harness/docs_gate.sh` mutant loop; `git log -1 --stat` |

### 9. How to verify any of this yourself

```bash
python3 harness/prove_gate_harness.py        # last line: 47 checks, 0 failure(s)
bash harness/docs_gate.sh --gate             # last lines: passed: 104 failed: 0, checks: 104
#   (105 when the published-pages row reaches the Pages build; it prints INFO and is
#    not counted when the build is behind HEAD or there is no network)
bash harness/docs_gate.sh --mutant-stale-bundle   # exits 1: the arm bites
```

To prove a node: `python3 src/gates/plan_check.py PLAN --prove-gate NODE` and read four things
&mdash; `gate_proof.verdict == "PROVEN"`, `negative_reason` containing
`NON_VACUOUS_DETECTION` and `CANONICAL_RECEIPT_UNTOUCHED`, both receipt digests stamped, and the
node advanced. Any other combination means the control, not the sky, is the thing that failed.

### 10. Numerals on this page, and what proves them

| numeral | claim | receipt |
| :-- | :-- | :-- |
| `1` | the only accepted negative exit code | `plan_check.py` `NEGATIVE_OK_RC` |
| `2` / `126` / `127` / signal | vacuous-crash classes, never recorded as catches | `classify_negative`; harness cases 1, 4 |
| `10.725` ms | duration of the `rc==2` CFS-G7-03 control (never touched data) | archived negative receipt header |
| `4` vs `5` | volatile fields declared by the deadlocked receipt vs declared by the engine | `CFS-G8` `perm-record.md` &sect;8 |
| `68` &rarr; `69` | artifact-count drift that made a closure gate measure its own scratch | `guppi_gate9/perm-record.md` &sect;3 |
| `2` | mutants in the FORK-01 negative lane | `plan--FORK-01-negative_&hellip;.log`, commit `8b9f35e` |
| `47` / `61` | prove-gate contract checks / docs gate checks | harness last lines, &sect;9 commands |
| `3` | sabotage arms a null outcome gate must refuse | `guppi_gate8` `harness/g08_s4_gate.py` |
| `7.9880` / `25.0` / `583.0657` | best real-sky SNR / frozen bar / synthetic recovery | `guppi_gate9` receipts; [CFS Gate 9](cfs-g9.html) |
| `BLOCK_WORKFLOW` on a row the checker already cleared | the promotion gate that the gate itself fails: some graded rows are validator-clear and model-blocked at once, which no aggregate rate shows, so the boundary rows are listed one by one | [VectorFall promotion gates](engineering/vectorfall-promotion-gate.html) |

---

*Part of the [OMP Governance Scaffold](index.html). The formal contract statements live in
[Two Reusable Gate Contracts](gate-contracts.html); the laws they implement are in
[Ten Governance Laws](omp-governance.html).*
