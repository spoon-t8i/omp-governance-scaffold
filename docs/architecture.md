---
layout: default
title: OMP Architecture & Core Source
---

# Inside the OMP Governance Engine (`src/`)

## Tier 1: The High-Level Picture (Plain-English Intuition)

Think of an AI coding assistant like a brilliant but forgetful contractor working on a complex house renovation. If you only leave sticky notes on the wall, the contractor eventually loses track of which rooms are off-limits and starts guessing measurements. Instead of writing longer sticky notes, we put a **laminated one-page checklist** at the top of the clipboard and hire an **independent building inspector** (automated Python/Bash checks) who measures every wall with a tape measure before signing off.

### Why a Better Model Alone Doesn't Last for Hours

There is a failure that no amount of model smartness (or cheapness) removes: a multi-hour
conversation simply stops fitting in the model's head. The working memory of a model is a fixed
budget of text, and when it overflows, the runtime squeezes the older conversation into a summary -
a step we call **compaction**. Summaries are themselves written by the model, so they can quietly
change a hyphen-exact command-line flag into a plausible wrong one, drop a "do not touch this
directory" rule as unimportant, and state a guess as a confident fact that every later step then
trusts. We have watched this happen on real runs - see the flag-drift and self-certifying-test
incidents in [Attractors](attractors.html) - which is why this scaffold carries the
[pre-compaction sieve](compaction-sieve.html) instead of trusting any summary.

So the job gets split into three parts that cannot vouch for each other:

1. **The model drafts.** It proposes ideas, writes code, and writes prose - but it cannot declare
   victory. Only a gate can do that.
2. **Standalone checkers grade.** Independent scripts re-run the work and refuse to exit clean when
   it fails. And to prove a checker actually catches mistakes rather than waving everything
   through, we feed it deliberately broken inputs - "mutants" - and require it to reject them; the
   [ChemGym-v2 benches](chemgym-v2.html) required 23/23 mutant controls to trip. A checker that
   never fails is treated as broken, not reassuring
   ([How Mutant Gates Work](mutant-gates.html), [Gate Contracts](gate-contracts.html)).
3. **An outside ledger and sealed receipts remember.** The real numbers, rules, and history live on
   disk - not in the chat - so they survive every squeeze. Every numeral published on this site is
   machine-emitted from a sealed receipt rather than typed by hand.

Radio astronomy is the ideal place to *see* this working, because real telescope data is mostly
noise, interference, and instrument limits, and "nothing found here" is a real, valuable answer:

- **The bar is set before the search.** In [CFS Gate 4](cfs-gate4.html), the best candidate fold
  reached `z=4.7862` against a pre-registered bar of `z_crit=6.0`, and blank-sky trials (41
  dispersion trials) plus surrogates produced 0 + 0 false locks. "No pulsar" is then a result, not
  a vibe.
- **An honest zero that proves the instrument works.** [CFS Gate 9](cfs-g9.html) searched
  368,640,000 bytes of real GUPPI telescope data and recorded `NEGATIVE_PROVEN`: the best real
  candidate scored matched-filter SNR `7.9880` against a frozen bar of `25.0`, the blind-sweep
  gates exited `rc=1` - our exit-code law's only code meaning "the check ran and the claim is
  false" - while the same pipeline recovered a synthetic injected signal at SNR `583.0657`. The
  zero means the sky was quiet, not that the detector was broken.
- **A noise floor that looks like discovery until you null it.** The [UV Ceti burst
  search](radio-mdwarf.html) found 392 nominal 5-sigma spikes, which fell to 367 under a
  shuffle-null gate, 10 under inter-scan coherence, and 0 under an array-wide sign-flip null
  (largest opposite-sign excursion 91.43, larger than the largest positive 80.23) - so 0 bursts
  were claimed, while an injected 8-sigma burst did recover at SNR 30.65, showing the search was
  not blind.
- **Interference gets called interference.** The [RRAT pilot](radio-rrat.html) recovers the known
  Vela pulsar at S/N 37.6592 (the pipeline works) and rejects all 7 zero-dispersion RFI peaks in
  the control field by name (`FAIL_DM0_ratio`).
- **Claims we liked get falsified too.** [SEAM-02](plain-english/seam-02.html) tested a
  sidechannel claim - an "erased" pulsar surviving inside its clipper mask: it worked on clean
  simulations but collapsed under clustered radio interference, with a false-alarm rate of 0.73
  against a 0.02 limit, so the machine stamped the claim `SIDECHANNEL-FALSIFIED`. A system that
  only says *no* to other people's claims is theatre; ours says it to its own favourites.

That is the whole trick for multi-hour work: the model imagines, the scripts grade, and the ledger
remembers. Any one of the three alone fails - the model forgets, an untested checker rots, and a
ledger without fresh receipts just launders old mistakes.

---

## Tier 2: Systems Engineering & Deterministic Control Loop

At the systems level, this architecture decouples **probabilistic token generation** (executed by a quantized local model) from **deterministic state verification** (enforced by standalone exit-code gates and lifecycle hooks). Position Zero is frozen at `1,704` tokens (`AGENTS.md` + `CORE.md` + `STATE.md`) to maximize prefix-cache reuse (`98.7%` median), while external scripts enforce hard invariants (`RC=0`) across file mutations, closure receipts, and regime shifts.

---


*Licensed under the Apache License 2.0. Browse the complete source tree in [`src/`](https://github.com/spoon-t8i/omp-governance-scaffold/tree/main/src).*

Unlike prompt-only agent wrappers, this scaffold separates **probabilistic reasoning** (handled by the local model) from **deterministic verification** (enforced by standalone Python/Bash gates and lifecycle hooks).

---

## 1. Repository Source Map

| Module Path | Role in the Control Loop |
| :--- | :--- |
| [`src/spine/AGENTS.md`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/spine/AGENTS.md) | Minimal root entry pointer (`25 tokens`) loaded at Position Zero. |
| [`src/spine/CORE.md`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/spine/CORE.md) | Frozen governance constitution (`1,033 tokens`): epistemic tags (`[A]`–`[F]`), Seam Laws, and tool contracts. |
| [`src/spine/STATE.template.md`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/spine/STATE.template.md) | 8-field disk state anchor (`<= 650 tokens`) rehydrated across memory resets. |
| [`src/hooks/pre_compact_sieve.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/hooks/pre_compact_sieve.py) | `S1–S4` Pre-Compaction Sieve (`0 B` idle, `<= 137` tokens active) preserving tasks, locks, flags, and loop tripwires. |
| [`src/gates/spine_check.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/gates/spine_check.py) | Enforces token budgets, anchor resolution, and closure digests (`RC=0` required). |
| [`src/gates/entail_check.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/gates/entail_check.py) | Audits closed records and manifests to verify every numeric claim maps to a physical receipt. |
| [`src/gates/fact_store.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/gates/fact_store.py) | SQLite/FTS5 long-horizon fact store with regime-pin demotion (`290/290` harness checks). |
| [`src/gates/regime_sensor.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/gates/regime_sensor.py) | Hardware and inference-engine fingerprint sensor triggering demotion when binary builds shift. |
| [`src/gates/surprise_check.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/gates/surprise_check.py) | `L2B` anomaly detector waking governance only on un-gated mutations or referent drift. |
| [`src/tools/edit_file.py`](https://github.com/spoon-t8i/omp-governance-scaffold/blob/main/src/tools/edit_file.py) | Surgical line-bounded file patcher preventing whole-file rewrites on quantized models. |

---

## 2. Live Frozen Spine (`src/spine/CORE.md`)

Below is the exact sanitized governance spine pinned at Position Zero on every turn:

```markdown
Rule 0 (OPERATOR OVERRIDE — HIGHEST PRECEDENCE): On "stop", "bailout", "status only", "existing info only", "no more tools", or a question not asking for verification/spine changes, IMMEDIATELY emit ZERO tool calls (no tool use), skip verification/closure gates, answer from existing context (label unverified items [UNVERIFIED/INTERIM]) — overrides all rules.

# OMP vNext — CORE

Mission: a project must survive this session's loss — reasoning: model; state: files; continuity:
tooling; truth > verifiable claim.

## Claims
Tag every claim: [A] measured, [B] source, [C] inference, [D] speculation, [E] hypothesis,
[F] unknown+validation. C-F never as A-B; A/B need receipts, C-F the settling check; never invent a
citation; uncheckable: name the check.
`entail_check.py --claims` audits each tag against the run's receipts.

## Engineering
Correctness, then six-month maintainability: delete dead weight, boring design over abstraction.
Execution kernel: disk beats recap (`git status -sb`); `set -euo pipefail`,
never mask a pipeline (`|| true`, `| head`, `| tail`); write only the explicit scope, scratch in /tmp.

## Artifacts
Injected: AGENTS.md, CORE.md, STATE.md (cap 780 tok, NOTE above 650) — price with --all-costs before
cutting. PERM.md indexes durable records, <project>/perm-record.md each closeout; EVENTS.md and the
vault on demand.

## Enforcement
Rules live in tools, not prose: `--help` = flags, docstring = contract,
`harness/<tool>_harness.py` = test; a script is a gate by declaring `# spine-gate: ARGS` in its first
40 lines. spine_check.py alone grades the spine: exit 0 = clean, a differing closure hash = stale; fix
the artifact or the check, never prose.
plan_check.py: a node closes only on a gate that ran, passed and is newer than its code.
ownership.py: which authority (PLANNING DESIGN CLOSURE STATE EXECUTION, LOCAL/ADVISORY) crossed
reasoning into procedure; read-only. checkpoint.sh: commit spine + projects before risky work, nothing
until revalidation and every sieve pass. rehydrate.py: resume a project — tree, closed nodes, ready
gate, failing attempts, dead branch, spine price. edit_file.py: multi-hunk edits, validated, atomic.
query_expand.py deterministic retrieval feeding `read`: concepts from identifier splits,
suffix stems and spine aliases, scored by correlated term density and proximity into top-K
path:N-M ranges; --fact-boost lifts the window a live fact pins so a dead claim cannot steer
`read`.
impact_analysis.py: what a change reaches, smallest gate set that proves it.
num_provenance.py: audited numbers bind to a declared evidence file or hard-fail.
fact_store.py: claims pin the SHA-256 of the slice that makes them true; drift demotes; only a --repin
gate run restores. pre_compact_sieve.py: re-read list before a collapse.
compaction_clock.py: which clock fired. surprise_check.py: zero-token disk probe, wakes with
[L2B-SURPRISE-INTERRUPT]; governance probes fail open, never stall a compaction or commit.

## Verification
Non-trivial change: run the thing; tool output is evidence, reasoning is not. Never bypass a gate — run
its own CLI, never an imported module or function. Two-sided controls: positive passes, negative fails.
Bind every numeric status to a runtime symbol plus one orthogonal check; a failed probe forks
`modules/FAULT_ISOLATION.md`, never a new launcher. Every STATE.md project has a runnable harness; a bug
keeps its failing-before/passing-after test; tests assert consumer-visible boundaries and error paths,
never wiring or tautologies.

## Recovery
Session can die: `tools/checkpoint.sh` before risky work, `tools/rehydrate.py` after restart; files over
memory. Repeated failure, unknown cause: `modules/FAULT_ISOLATION.md`.

## Ironclad Insight Forge v2.0
Truth > clarity > insight > usefulness > brevity. Abduction: H1/H2/H3 on fit, simplicity, testability,
downside -> action + confidence -> disconfirmers, next check; zero-mutation first. Hidden constraints,
second-order effects, false binaries. Code: tempfile fixtures; rows in == rows out.

```

---

## 3. Why Oh-My-Pi (OMP): Accepting Rust Runtime Weight for Compaction & Hash Determinism

Choosing **Oh-My-Pi (OMP)** as the agent runtime is a deliberate engineering trade-off. Because OMP bundles a compiled Rust native layer (`brush` in-process shell, native parsers, and a broad default tool suite), its out-of-the-box binary footprint and default tool schemas are heavier than minimal Python wrappers.

We trim that excess surface area at startup (`--no-prewalk`, restricting exposed tools to `read`, `bash`, and `write`) while keeping the two core OMP capabilities that make deterministic governance possible:

1. **First-Class Compaction Lifecycle Hooks (`before_compact`):** OMP exposes clean pre-compaction interception points right before history compresses (`55K -> 34K` tokens). This allows our `S1–S4` Pre-Compaction Sieve (`pre_compact_sieve.py`) to inject exact active directives, read-only directory locks, and hyphen-exact CLI flags without modifying upstream runtime binaries.
2. **Native File-Hashing & Anchor Primitives (`hashline` / SHA-256 Receipts):** OMP's native Rust-backed hashing and line-anchored editing primitives eliminate whole-file rewrite drift on 4-bit quantized models (`NVFP4`) and bind state milestones directly to verifiable disk hashes (`H1`/`H2` receipt chains).
