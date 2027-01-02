# OMP Governance Scaffold

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Docs: Live Site](https://img.shields.io/badge/Docs-GitHub_Pages-3fb950.svg)](https://spoon-t8i.github.io/omp-governance-scaffold/)
[![Agent Ingestion: llms.txt](https://img.shields.io/badge/AI_Ingestion-llms.txt-58a6ff.svg)](https://spoon-t8i.github.io/omp-governance-scaffold/llms.txt)

**Built and tested for oh-my-pi (OMP).** Verification lives in standalone Python/Bash scripts that return
exit codes, so the checks run on their own — no model, no GPU, no API keys.

## What this is, in plain English

A local AI coding agent keeps everything it knows in one fixed-size window. Work with it for a few hours and
that window fills up, so the software squeezes it: older messages get summarized and the originals are thrown
away. Right after that squeeze the agent has usually lost the thread. It will say a build passed when it never
ran the build, write a test that passes because the test checks nothing, and quote numbers that its own saved
records contradict. Telling the model to "be honest" in a prompt does not fix this — the reset is exactly what
erases the reminder.

This scaffold moves the checking out of the conversation and into scripts that answer yes or no with an exit
code. Three pieces do the work:

1. **It keeps a tiny, locked summary of the project.** A short frozen page holding the key rules and the
   current state is re-injected every turn, so the important facts survive the squeeze instead of being
   paraphrased away.
2. **It sabotages itself on purpose.** Every check ships with deliberately broken versions of its own input
   ("mutants") that it is required to catch. If a check waves a broken case through, the check itself fails —
   so a safety check cannot rubber-stamp work, and a silent no-op can never certify itself.
3. **It proves every number.** Any figure quoted in the docs has to match a machine receipt saved in the repo;
   if the receipt and the page disagree, the docs gate refuses the change.

Real-world proof: tested on `12.07 GiB` of real Breakthrough Listen radio-astronomy data, where the same gates
caught and filtered out all `63` terrestrial radio-interference signals with zero false alarms — live results
on the [CFS-G5 page](https://spoon-t8i.github.io/omp-governance-scaffold/cfs-g5.html) — and locked onto
Voyager 1's un-injected radio carrier
([`CFS-G6`](https://spoon-t8i.github.io/omp-governance-scaffold/cfs-g6.html)).

### 10-second local quickstart (no GPU, no API keys)

```bash
git clone https://github.com/spoon-t8i/omp-governance-scaffold.git && cd omp-governance-scaffold
bash harness/seam_gate.sh --gate                    # promotion seam + CLI contract; mutants must bite
bash harness/docs_gate.sh --gate                    # generated docs can never rot; mutants must bite
python3 src/gates/surprise_check.py --self-test     # 36 two-sided loop/wake mutants
```

**Companion Local Runtime.** The governance loop above steers a local agent runtime:
[`spoon-t8i/spoon-omp`](https://github.com/spoon-t8i/spoon-omp) — a std-only Rust fork of `oh-my-pi`
with zero external crates, `#![forbid(unsafe_code)]`, and a frozen three-tool surface (`read`/`bash`/`write`).

**Runtime-Agnostic Adoption (Apache 2.0).** While built and tested with oh-my-pi (OMP), the verification gates (`spine_check.py`, `merkle_compactor.py`, `pre_compact_sieve.py`) are standalone Python/Bash exit-code scripts that can be dropped into any agent loop (Claude Code, Aider, Cline, OpenHands, or custom pipelines) with zero external dependencies.

---

## Published Science Audits — Plain English + Engineering, Every Numeral Receipt-Bound

Six real-data campaigns, each published as a two-tier pair on the
[GitHub Pages site](https://spoon-t8i.github.io/omp-governance-scaffold/): a plain-English page
for anyone, an engineering page binding every numeral to pinned, vendored receipts — and the docs
gate refuses publication if a page numeral drifts from its receipt.

| Audit | Headline | Plain English | Engineering |
| :--- | :--- | :--- | :--- |
| **HTRU2 Pulsar Search Governance Audit** | A frozen-rulebook pulsar search on `17,898` public stars: preregistration `e60a09d8fe19` sealed before any score, stratified 70/15/15 split, false-alarm rate locked on `33/3252` validation-negative scores recomputed from the raw float64 streams, `11` model arms (`A1/A2/A3/A4`) with no single-test winner claim, test recall `0.8689` (AUC `0.9732`) down to baseline `0.0091` (`0.8839`); gates M1G/M2G/M2C green (`13` receipt checks, `44` SHA-256 pins) and M1-M6 sabotage all caught (M4 shuffled-label means `0.4857`-`0.5798` over `K=10` inside band `0.35-0.65`, M5 `11/11` thresholds off the val-negative quantile, M6 leaked-feature AUC `1.0000` only via the bypass metric). Module 4 sweeps the false-alarm ceiling to `0.1%` with the strict integer floor `k_max = floor(α × 3,252)` (`7` ceilings × `11` cells = `77` operating points, `63` exact McNemar ablations, gate `M4G` `15` checks, `9` further SHA-256 pins); the `A4` full-vs-profile rescue is `56` vs `1` at `0.1%` (`p = 8.0e-16`) against `9` vs `3` at `10%` (`p = 1.5e-01`), reported as a tight-ceiling effect. Source audit repo is local-only (0 git remotes). | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/htru2-pulsar-governance.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/htru2-pulsar-governance.html) |
| **CHIME/FRB Catalog 2 Hidden-Repeater Governance Audit** | A frozen-rulebook hidden-repeater search on `5,045` public burst rows from `3,641` sources (`3,558` with a single burst on record): receipt set pinned by a `56`-line `SHA256SUMS` at source HEAD `f3e2af7`, source-disjoint splits, per-arm `tau` frozen once on `754` validation negatives. Intrinsic morphology `0.7177` PR-AUC / `73.3%` recall at 10% decisively beats exposure-only `0.5900` / `52.6%` (paired McNemar in `3/3` families), combined seam leads at `0.7830` / `82.9%`; `70` operating points, `126` McNemar tables with `0/63` marginal contradictions; `4` triple-arm consensus candidates are leads, not confirmed repeaters. Local-only source repo |
| **ASKAP RACS-low2 Stokes V Pulsar-Governance Audit (Modules 1-6)** | A frozen-rulebook hunt for pulsars in `221` circularly polarized ASKAP RACS-low2 sources (`AS110.racs_low2_v_v01`, `221 × 55`): 12 vendored receipts pinned by the source's own 775-line `SHA256SUMS` at HEAD `60a4758` (`askap-racs-low2-stokesv-audit`, 0 git remotes), `133/44/44` spatial-tile splits with `0` overlap and `10,262.6"` min separation, `300×` `sec(δ)` coordinate-shift controls (`k_max = 1`), the signed-to-absolute `snr_V` amendment (`28.389 → 33.067`), one `102.4σ` lead (`RACS_1110+43`, `SOLE-TEST-LEAD-STABLE`, novelty `TAP-UNRESOLVED`), and a Gaia DR3 proper-motion epoch veto (`4.44"/yr`, `4.9` pc, `27.834" → 2.292" ≤ 3.0"`, `PM-MATCHED-STELLAR`) — final honest count `0 new pulsars`; packet verdict `MODULES-1-5-CONSISTENT` with `16/16` gates, `119/119` headline keys, `0` drift, `13/13` mutants. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/askap-racs-low2-stokesv-governance.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/askap-racs-low2-stokesv-governance.html) |
| **TESS TOI × Gaia DR4 Dual-Outcome Governance Audit (Modules 1-6)** | A frozen-rulebook false-positive audit on `6,698` TESS Objects of Interest: `5` receipts pinned at source HEAD `031e42e` (`tess-toi-gaia-dr4-audit`, 0 git remotes), `4,653` held-out `audit_pc` rows against `1,227/409/409` calibration splits disjoint by target identity (`301.703"` min cross-split TIC separation), a Gaia DR4 TAP cross-match (`179,366` real vs `172,441` coordinate-shifted rows, `99.54%` vs `10.37%` matched at `3"`), Gaia-G proxy dilution separating false positives from confirmed planets by `26.89x` at `21"` (`11.10x` at `42"`), Gaia DR4 binary-orbit flag rates `17.1%` / `51.4%` / `33.1%` for `CP` / `FP` / `audit_pc`, `1,086` TIER-1 follow-up leads (`959` flag-stable, `942 unannotated`), a disclosed `0.0208 -> 0.0851` (`4.0851x`) FPR generalization drift inside the locked Wilson `z=3` ceiling `0.0937`, and `22/22` sabotage mutants caught with `0` numeral drift. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/tess-toi-gaia-dr4-governance.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/tess-toi-gaia-dr4-governance.html) |
| **[ASKAP Stokes-V A1 Preflight (Module A1-PREFLIGHT)](https://github.com/micro-sov/askap-gaia-dr4-120ly-anomaly-audit)** | 30 Tier-1 circular-polarization (Stokes V) 120 ly leads, 26 distinct sky entities, 24 Gaia positional matches, `LEAKAGE_UNCALIBRATED` on all 30, 210 unreachable receipt statuses during the GEA/MAVEN/MAST outage window; dual-track pages generated from six vendored receipt files with a numeral-registry gate (zero hand-typed numerals); **PREFLIGHT only** - engine on hold, zero verdicts; `docs/engineering/askap-stokesv-a1-preflight.md` + `docs/plain-english/askap-stokesv-a1-preflight.md` |
| **Pointing-Aware Commensal RFI Ranker** | A piggyback radio backend with no ON/OFF cadence sorts real sky signals from local interference by pointing history: `1751123900` B (`1.631 GiB`) of public Breakthrough Listen recordings across `3` pointings as close as `1.119999°`. At one shared held-out test FAR `0.016949` (SNR-only threshold `9.84618`, pointing-aware `-1.064843`) ROC-AUC goes `0.495763` -> `0.970339`, localized-vs-slew-persistent `0.3125` -> `1.0`, retention gain `0.75` pooled / `0.25` on `n = 4`. Gates `G0–G4`/`LC` pass, mutants `M1–M5` fail as designed. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/commensal-pointing-rfi-ranker.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/commensal-pointing-rfi-ranker.html) |
| **Commensal RFI Generalization Audit** | The frozen TRAPPIST-1 S-band rulebook executed byte-for-byte on unseen Barnard's Star `7.5`-`7.7` GHz recordings: `662,703,468` B (`632 MiB`) across `9` scans and `4` pointings `4.5454`-`12.8548` degrees apart, `0` scan, frequency or pointing overlap. Pointing-aware recall `86.1%` (scan-clustered CI `85.7%`-`90.5%`) with slew-persistent rejection `100%` (AUC `1.000`) against SNR-only `0.0%` (AUC `0.492`); `FAR_real = null` because the slice held `0` observed background RFI clusters, logged rather than swapped for a noisier file. `216`+`216` injections at seed `20261226`, `B=10000`, `26/26` pins, byte-identical reruns, `M1`-`M6` all caught (`M3` coordinate erasure `1.000 -> 0.139`; `M4` `8x` persistent boost fools SNR-only while PA holds `1.000`). Source repo is local-only, no remote. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/commensal-pointing-rfi-generalization.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/commensal-pointing-rfi-generalization.html) |
| **SETI Broadband Pulse-Train FAR-Locked Bake-Off** | A false-alarm-rate-locked bake-off on `700,449,564` B of public Breakthrough Listen TrappiST-1 recordings: at one shared `0.001` validation lock the CNN recovers `0.992008` of injected bursts, the classical matched filter `0.007353`, and the untrained max-z baseline fires on `0.869565` of pure noise; averaged `16x` past the burst the CNN goes blind (`0.992008` -> `0.0`) while its FAR never moves. `11` gates and `5` mutants (`M4`: `0.087916` zero-DM RFI triggers) - all caught. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/seti-broadband-far-bakeoff.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/seti-broadband-far-bakeoff.html) |
| **Galaxy Morphology Grad-CAM (Vision AI)** | A `convnext_tiny` sorts `17,674` public galaxy images into ten shape families at `0.8072` test accuracy; Grad-CAM heat sits `32.96x` denser on the galaxy than the sky; five mutant traps (`M1–M5`) attack the pipeline on purpose — all caught. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/galaxy-morphology-gradcam.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/galaxy-morphology-gradcam.html) |
| **Milky Way 21 cm Rotation Curve & Literature Cross-Check** | `156` tangent-point readings from `297.2 MiB` of pinned public survey data; a curve rising `79.4 -> 241.0 km/s`, `156 km/s` above the Keplerian expectation, cross-checked against Sofue 2019 (`r = 0.8334`); six mutants caught. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/milkyway-21cm-rotation-curve.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/milkyway-21cm-rotation-curve.html) |
| **Exo-IPM Open-Data Audit** | A published plasma-broadening paper re-run on open data — `666` real planets, `43,430` recorded solar storms, `412` pinned blobs; two headline claims survive contact with the real sky, one does not. | [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/seti-exoipm-opendata.html) | [Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/seti-exoipm-opendata.html) |

---

<!-- BEGIN GENERATED: vectorfall-readme -->
## Published Instrument Studies: grading the grader

Two studies ask whether a judging model may decide what a working agent is allowed to claim,
with the rulebook frozen before the run and the receipts vendored into this repository.
EVAL-01 made **48 model calls** across **4 arms** on twelve sealed cases
and its frozen rule set returned **INDETERMINATE**: the deterministic checker was
credited with **0/4 attributed** decisions, and one arm reached a
**decoy false-block 100%** against a frozen ceiling of `0.25`. EVAL-02 rebuilt the
instrument (five decision states, validator-first ordering, nonce-bound receipts, an endpoint
with retries switched off) and made **36 executions** across
**4 series**, ending **8/12 populations clean**: the deterministic
gate alone still suppresses every planted failure, at the price of a decoy that stays wrongly
blocked in three of the four series. Each study grades twelve cases with a population floor of
four, so **one case is 0.25** - no rate difference here is resolvable, and neither
study claims one.

Pin identity is the studies' own freeze manifests, not a git HEAD, because neither study
directory is a repository: `34cc3c872dcd` shared oracle,
`e565d488f0cc` twelve-case set, `8fd49e7ce54f` eight schemas,
`40` declared SHA-256 lines, snapshot tree `e2ff52ead039`. Both served pages are
generated from that snapshot, never hand-written: [Plain English](https://spoon-t8i.github.io/omp-governance-scaffold/plain-english/vectorfall-promotion-gate.html) and
[Engineering report](https://spoon-t8i.github.io/omp-governance-scaffold/engineering/vectorfall-promotion-gate.html).

---

<!-- END GENERATED: vectorfall-readme -->
## Core Innovation: The Merkle Pre-Compaction Sieve

If you read one thing on this page, read this. Everything else on the repo — the gates, the
laws, the astronomy campaigns — is downstream of one idea: **the moment an agent's memory is
compressed is the moment it lies most confidently**, and that moment can be defended
deterministically instead of hoped about.

Context compaction (`55K -> 34K` tokens) is a lossy low-pass filter. An LLM summarizer keeps
the *intention* and drops the *exact bytes* — and the bytes are where the danger lives: the
hyphen in `--self-test`, the read-only mount lock on a vendored receipts directory, the
retry tripwire that says "this probe has already failed four times." Paraphrase those and the
agent doesn't notice; it just edits the wrong file with total confidence.

The sieve is the fix, and it has three parts that only work together:

1. **Attention-Drift Immunity.** At `before_compact`, `src/hooks/pre_compact_sieve.py` runs
   deterministic `S1–S4` extraction — `[EVICTED_FILE]`, `[PINNED-ANCHORS]`/`[PINNED-FLAGS]`,
   `[FALSIFIED_IN_SESSION]`, `[SPIN-LOOP-TRIPWIRE]` — over files and databases that already
   exist (`git status`, `memory.db`, `stats.db`, the falsification journal), **never** over the
   transcript. Flags survive hyphen-exact because they are copied, not recalled.
   Cost: `0 B` on idle turns, `<= 137` tokens on active turns (hard ceiling `<= 140`),
   enforced by two-sided unit tests that fail both when a guard fires late and when it fires
   on a quiet witness.

2. **Token & KV-Cache Efficiency.** The armor is bounded, so the injected constitution stays
   flat: `1,704` frozen Position-Zero tokens against the `IDEAL_TOKENS = 1800` budget in
   `src/gates/spine_check.py`. A frozen prefix is what makes the cache useful — the `65,536`-token
   local KV cache holds a `98.7%` median prefix-cache hit rate, which is how a `~43,000`-token
   working runway sustains hours of coherent work instead of re-reading a growing prompt every
   turn.

3. **Merkle-Folded Continuity.** `src/gates/merkle_compactor.py` closes out finished work by
   folding K contiguous `- [x]` bullets under `## Done` into one parent receipt pointer —
   `[rollup:<sha256_12> | children:<K> | domain:<scope> -> EVENTS.md#L<a>-L<b>]` — and moving
   the children byte-verbatim into a vault. It is **lossless by construction**: the 12-hex
   Merkle root (`leaf = sha256("FRCLEAF1\n"+text)`, `node = sha256("FRCNODE1\n"+l+r)`, children
   hashed in ledger order) lets `verify_rollup` prove the vault still says exactly what
   `STATE.md` once said. A reordered or edited child is `MERKLE_MISMATCH`, and
   `spine_check.py` treats that as a hard spine failure — so unbounded state bloat is
   prevented *and* the compression is tamper-evident, which is the property a plain "summarize
   the old stuff" scheme cannot offer.

| Measured | Value | Receipt |
| :--- | :--- | :--- |
| Compaction event defended | `55K -> 34K` | [`docs/compaction-sieve.md`](docs/compaction-sieve.md) |
| Sieve overhead, idle turn | `0 B` | `src/hooks/pre_compact_sieve.py` |
| Sieve armor, active turn | `<= 137` tokens (`<= 140` ceiling) | `pre_compact_sieve.py --max-tokens` |
| Frozen spine at Position Zero | `1,704` tokens (`IDEAL_TOKENS = 1800`) | `src/gates/spine_check.py` |
| Median prefix-cache hit rate | `98.7%` | proof strip, below |
| Working context runway | `~43,000` tokens | proof strip, below |
| Sieve + hook unit tests | `143` (`106` sieve + `37` hook) | [`docs/compaction-sieve.md`](docs/compaction-sieve.md) |
| Gate suite on this commit | `seam_gate` `18/18` · `sieve_scope` `11/11` · `docs_gate` `67/67` | `harness/`, rc=0 |

**Read it interactively:** [Compaction Sieve guide](https://spoon-t8i.github.io/omp-governance-scaffold/compaction-sieve.html)
· [`src/hooks/pre_compact_sieve.py`](src/hooks/pre_compact_sieve.py)
· [`src/gates/merkle_compactor.py`](src/gates/merkle_compactor.py)

---


## Technical Architecture & Receipts

**Deterministic control-plane governance for long-horizon local AI coding agents.**
Instead of bloating system prompts with fragile prose rules that erode during context compaction, this scaffold separates **probabilistic token generation** (quantized local MoE models) from **deterministic verification** (standalone Python/Bash `RC=0` gates, `before_compact` lifecycle hooks, and disk-anchored state).

> **Interactive Documentation & Two-Tier Guides:** [**spoon-t8i.github.io/omp-governance-scaffold**](https://spoon-t8i.github.io/omp-governance-scaffold/)
> **Single-Shot LLM Ingestion Bundle:** [`llms.txt`](https://spoon-t8i.github.io/omp-governance-scaffold/llms.txt) · [`llms-full.txt`](https://spoon-t8i.github.io/omp-governance-scaffold/llms-full.txt)

### Proof strip — every number below is a receipt in this repo

- **Tiny Position-Zero Spine.** The injected constitution is a Merkle-folded, append-only state ledger (`src/gates/merkle_compactor.py`, `src/spine/`): `1,704` frozen tokens measured against the `IDEAL_TOKENS = 1800` budget in `src/gates/spine_check.py`, so a `65,536`-token local KV cache keeps its `98.7%` prefix-cache hit rate instead of re-reading a prompt that grows every turn.
- **Non-vacuous mutant gates.** Every verification gate ships sabotage mutants that must exit `rc=1` — a silent no-op flag, a numeral the receipt does not carry, a prose leak. Measured on this commit: `harness/seam_gate.sh --gate` **18/0**, `harness/sieve_scope_harness.py` **11/11** (the spine block that resolves the sieve's tool home and the resolver chain), `harness/docs_gate.sh --gate` **128/0** with the live published-page row graded (offline it prints INFO instead and counts `127`), `harness/prove_gate_harness.py` **47/47** (the two gate contracts of `docs/gate-contracts.md`), `src/gates/surprise_check.py --self-test` **29/29 mutants** (16 must wake, 13 must stay dormant), `src/tools/session_telemetry.py --self-test` **26/26**.
- **Battle-tested on real science.** Verified end-to-end on published Breakthrough Listen GUPPI radio-astronomy volumes: `CFS-G4` (`34.1 GB`, pre-registered `z_crit = 6.0`, `0` false-positive locks) and `CFS-G5` (`12.07 GiB` across 7 slices, blind ON-vs-blank-sky cadence: `63/63` terrestrial RFI locks vetoed, `0` standing false positives, fitted `z_crit = 7.392`, `2,427` deterministic receipt rows — one per numeral, each carrying the receipt path it was sliced from) and `CFS-G6` (Voyager 1 positive control: carrier at `8419.542736` MHz, `z3 = 952.54` against an OFF-only floor of `30.11`, persistence `16/16` ON vs `0/16` OFF, `14/14` receipt checks, Law-2 four-arm gate `5/5` with `3` mutants tripping). Live showcase: [spoon-t8i.github.io/omp-governance-scaffold](https://spoon-t8i.github.io/omp-governance-scaffold/) · [`cfs-g5.html`](https://spoon-t8i.github.io/omp-governance-scaffold/cfs-g5.html) · [`cfs-g6.html`](https://spoon-t8i.github.io/omp-governance-scaffold/cfs-g6.html) · [`radio-guppi.html`](https://spoon-t8i.github.io/omp-governance-scaffold/radio-guppi.html).

---

## Closed-Loop Control Architecture

```mermaid
flowchart LR
    P0["Position Zero Spine<br/>AGENTS.md + CORE.md + STATE.md<br/>(Frozen 1,704 Tokens)"] --> OMP["oh-my-pi (OMP) Runtime<br/>Minimal 3-Tool Schema<br/>(read · bash · write)"]
    OMP -->|"Context Ceiling<br/>(55K → 34K)"| SIEVE["S1–S4 Pre-Compaction Sieve<br/>pre_compact_sieve.py<br/>(0 B idle · ≤137 tok active)"]
    SIEVE --> OMP
    OMP -->|"Proposed Mutation"| GATES["Deterministic Gates (RC=0)<br/>spine_check · entail_check<br/>plan_check · surprise_check"]
    GATES -->|"Verified Receipt"| STATE["Disk Anchor (STATE.md)<br/>& Merkle Receipt Chain"]
    STATE -.->|"Rehydrate Next Turn"| P0
```

---

## Empirical Receipts & Benchmark Telemetry

Measured across multi-hour autonomous engineering runs (3D WebGL2 engines, bit-exact `ffmpeg` audio editors, and hardware probes) on a tri-GPU Linux workstation (`ASUS ROG Strix X570-E`, `Ryzen 9 5900X`, `94 GiB` DDR4, dual `RTX 5060 Ti 16 GB GDDR7` in CPU-direct `x8/x8` + `Intel Arc A310` display shock absorber, `CachyOS 7.3.5-2`, `Strata v0.1.68`, `Qwen 3.8 Flash-Next NVFP4`):

| Metric | Measured Result | Architectural Mechanism |
| :--- | :--- | :--- |
| **Position-Zero Spine** | **`1,704` tokens** | Frozen `AGENTS.md` (`25` tok) + `CORE.md` (`1,033` tok) + `STATE.md` (`<=650` tok) |
| **Prefix-Cache Hit Rate** | **`98.7%` median** | Immutable Position-Zero prefix + append-only turn discipline |
| **Local Decode Throughput** | **`54 – 74.7 tok/s`** | `180B` total / `6B` active MoE (`NVFP4`) on Blackwell `sm_120` with `11/12` MTP draft acceptance |
| **Working Context Runway** | **`~43,000` tokens** | Inside a `65,536`-token ceiling with deterministic `55K -> 34K` compaction |
| **Compaction Sieve Cost** | **`0 B` idle / `<= 137` tok active** | `S1–S4` AST/regex extraction on the OMP `before_compact` hook |
| **Deterministic Gate Suite** | **`584 / 584` passing checks** | Standalone Python/Bash exit-code verifiers (`spine_check.py`, `fact_store.py` `290/290`) |

---

## CFS-G6: Voyager 1 As the Detector's Positive Control (Nov 2026)

### In plain English

Gate 5 proved the detector could honestly say "nothing" about terrestrial radio noise. A null is only
worth anything if the same detector says "something" when something really is there &mdash; so Gate 6 points it
at Voyager 1, a spacecraft whose radio downlink near `8419.3` MHz we already know is real. Berkeley's
BLP23 Voyager 2020 set holds `84` raw files; scan `0011` tracked the spacecraft (ON), scan `0012`
pointed away (OFF), same receiver, same frequency. Both were staged with byte-range requests only &mdash; no
bulk download &mdash; and both passed all `12` staging checks. The carrier appears at `8419.542736` MHz,
drifting `0.614721` Hz every second, at significance `952.54` against a noise floor of `30.11` measured
from the OFF blocks alone, and it persists in `16/16` ON blocks and `0/16` OFF ones. A burst that lit up
`4/16` OFF blocks was counted as interference and never promoted to carrier. A second file near
`8493.75` MHz still says "nothing", and that answer is checked too: a planted tone in the same file is
recovered at `1383.15`, an intermittent one is rejected.

![Voyager 1 seen by the detector: a narrow drifting line in the ON scan, nothing in the OFF scan](docs/assets/g6_voyager1_waterfall.png)

*Each row is the same `2.79` Hz-per-bin spectrum of channel `6`, one per staged block, stacked in time:
the ON scan holds a line that walks across the band as the received frequency falls `0.6147` Hz each
second, the OFF scan holds none. The middle band shows that line is one bin wide across the full
`187.5` kHz cursor, with a second ON-only line `22.657` kHz away; the bottom pair reads the identical
bytes with the axes in the wrong order (left: no line, only a ripple) and the right order (right: the
line clear of the OFF trace in grey). Drawn by `guppi_gate6/src/g06_voyager2020_figure.py` from the
slices the gate re-derives.*

### Engineering

`14/14` checks pass on the committed receipt (`harness/vendor/guppi_gate6/run/`), whose OFF-only floor
re-derives to `30.111276` &mdash; the value the frozen anchor `30.11127626852341` rounds to &mdash; so the
channel-major `(NCHAN, NTIME, NPOL)` view reproduces the anchor exactly. The layout is proven, not
assumed: per-channel PFB band-edge roll-off and coarse per-channel structure must both appear on ON and
OFF. The Law-2 four-arm gate runs `5/5`: the baseline is byte-deterministic across runs (sorted keys,
rounded floats, no timestamps) and `3` mutants must trip &mdash; sign-flipped drift, block shuffle (which a
power-only check passes, while the kinematic and coherence checks do not), and the naive
`S3 = z3 >= 20 OR persist` rule, which promotes an RFI transient. Full page:
[`cfs-g6.md`](docs/cfs-g6.md) ·
[generated page](https://spoon-t8i.github.io/omp-governance-scaffold/cfs-g6.html).

---

## Inspect the Sieve and Spine Gates Directly

You do not need a multi-GPU workstation to inspect or run the deterministic governance gates and compaction sieve locally (`Python 3.10+`, zero external pip dependencies):

```bash
git clone https://github.com/spoon-t8i/omp-governance-scaffold.git && cd omp-governance-scaffold
python3 src/hooks/pre_compact_sieve.py --help
python3 src/gates/spine_check.py --help
```

---

## Repository Map & Two-Tier Documentation

Every guide on the [GitHub Pages site](https://spoon-t8i.github.io/omp-governance-scaffold/) opens with **Tier 1 (Plain-English Intuition)** followed immediately by **Tier 2 (Systems Engineering & Control-Theoretic Specification)**:

| Path | Description |
| :--- | :--- |
| [`src/spine/`](src/spine/) | Frozen Position-Zero constitution (`AGENTS.md`, `CORE.md`, `STATE.template.md`, `surprise_policy.json`). |
| [`src/hooks/`](src/hooks/) | `S1–S4` Pre-Compaction Sieve (`pre_compact_sieve.py`) hooked into the OMP `before_compact` lifecycle event. |
| [`src/gates/`](src/gates/) | 10 standalone `RC=0` verification gates (`spine_check.py`, `entail_check.py`, `plan_check.py`, `fact_store.py`, `regime_sensor.py`, `surprise_check.py`, `merkle_compactor.py`, `gate_exec.py`, `gate_freeze.py`, `checkpoint.sh`). |
| [`src/tools/`](src/tools/) | Line-bounded surgical editor (`edit_file.py`), static impact analyzer, token probe, session telemetry utilities, and the Gate 6 page generator (`g6_docs_gen.py`). |
| [`docs/`](docs/) | Jekyll GitHub Pages source (`architecture`, `compaction-sieve`, `attractors`, `omp-governance`, `gate-contracts`, `cfs-gate4`, `cfs-g5`, `chemgym-v2`, `cfs-g6`, `workstation`, `projects`, `theory`, `influences`, `llms.txt`, `llms-full.txt` &mdash; the campaign pages are generated from receipts by `src/tools/make_docs_pages.py` (`cfs-g6.md` by `src/tools/g6_docs_gen.py`, over `harness/vendor/guppi_gate6/run`), the bundle by `src/tools/bundle_docs.py`). |
| [`harness/`](harness/) | `docs_gate.sh`: the generated pages and `llms-full.txt` can never rot - rebuilds into a scratch copy from vendored `guppi_gate4`, `guppi_gate5`, `guppi_gate6` and `chemgym-v2` receipts snapshots and refuses any difference (including `cfs-g6.md`, rebuilt by `g6_docs_gen.py --check`), with mutant arms that must bite. `seam_gate.sh`: the promotion seam (`spine_check.py --check-seam`) grades a throwaway spine fixture under `$TMPDIR` - a numeral the receipt does not carry and a token the project falsified must each exit 1, an entailed row must exit 0 - plus the gate CLIs' `--help`/unknown-flag contract, with mutant arms that must bite. |
| [`AGENTS.md`](AGENTS.md) | Root repository navigation contract for autonomous CLI coding agents. |

---

## License

Published under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution details.
