# From Radio Astronomy to Exoplanets: Testing Whether AI Research Governance Transfers Across Scientific Domains

*Engineering track:* [`docs/engineering/omp-radio-to-optical-transfer`](../engineering/omp-radio-to-optical-transfer.html) &middot; [Home](../index.html)

*Every numeral on this page is read out of the vendored transfer receipts in `harness/vendor/transfer_synthesis/` by `src/tools/synthesis_docs_gen.py`: `transfer_inventory.json` (`4967a40aaf1f...`), `transfer_metrics.json` (`1b7cd7dbb7b4...`), `fig_manifest.json` (`9ea9284776f8...`), plus the gate verdicts `s1g_verdict.json`, `s2g_verdict.json`, `s3g_verdict.json`, `s4g_verdict.json`. Nothing here is typed by hand. The two source audit repos are frozen read-only: `askap-racs-low2-stokesv-audit` at `60a47584b9fe41503844d4b70877ca284868d6f0` (pin agreement `VERIFIED`) and `tess-toi-gaia-dr4-audit` at `031e42e1edcae562fbf2f4aec3f76dbb9f102466`.*

## The question, and the one-line answer

One AI research-governance engine (OMP) ran a complete scientific audit twice, on two unrelated fields: a radio search for pulsars with the ASKAP telescope (`7,161` lines of code) and an optical exoplanet survey matching TESS candidates against Gaia DR4 (`11,271` lines). The question is not "did the same code run twice" &mdash; it is whether the governance machinery (the checks that catch a mistake before it becomes a result) carries across: unchanged, modified, or not at all.

We wrote down `29` candidate governance mechanisms as hypotheses *before* grading them (`PENDING-M2-CLASSIFICATION`), then graded each against the two repos' own execution ledgers. Answer: `3` transferred unchanged, `16` transferred only after modification, `8` had to be invented for the optical leg, `2` stay unresolved. The source repository's earlier partition &mdash; `9` families claimed transferred from radio plus `13` claimed optical-specific, `0` unclassified, `22` total, from `harness/vendor/tess_toi_gaia_dr4/run/receipts/final_review_packet.json#omp_transfer` &mdash; was held as `the reported 9 unchanged transferred families and 13 optical-specific controls are retained as unverified hypotheses for Module 2, NOT as established findings` and did not survive contact with the receipts.

## What transferred unchanged

`3` mechanisms are enforced by an identical predicate in both repos, and both repos carry a paired-mutant ledger row proving the check actually fails when the thing it guards is sabotaged. They are all about *finality*: catching a result that drifted after it was signed off.

| Mechanism | Radio leg | Optical leg | Grade |
|---|---|---|---|
| `M6-FINAL-PACKET-DRIFT` | VERIFIED | VERIFIED | TRANSFERRED-UNCHANGED |
| `SPLIT-LEAK` | VERIFIED | VERIFIED | TRANSFERRED-UNCHANGED |
| `SCHEMA-DRIFT` | VERIFIED | VERIFIED | TRANSFERRED-UNCHANGED |

* **`M6-FINAL-PACKET-DRIFT`** &mdash; identical predicate on both legs: delivered final packet must equal the independently recomputed referent. Only the module prefix differs (radio FINAL-PACKET-DRIFT, optical M6-FINAL-PACKET-DRIFT).
* **`SPLIT-LEAK`** &mdash; same enforcement semantics on both legs: no group (radio sky tile / optical sky group) may appear in two splits; mutant-verified on both (radio SPATIAL-LEAKAGE, optical SPLIT-LEAK).
* **`SCHEMA-DRIFT`** &mdash; identical predicate and identical token on both legs: delivered columns must equal the pinned schema referent; mutant-verified in both ledgers.

## What transferred only after modification

`16` mechanisms exist on both legs but the enforcement predicate differs &mdash; usually because the optical data carries structure the radio did not (a proper-motion column that can be all-zero, a catalogue completeness denominator, a sensitivity pool instead of an off-pulse null). `12` of them were claimed as unchanged transfers in the source repository's own registry and were **downgraded here on evidence**: `CHUNK-HASH-DRIFT`, `FINAL-PACKET-DRIFT`, `LABEL-LEAK`, `LEAK-ZERO`, `MERGE-DRIFT`, `METRIC-DRIFT`, `PM-ZERO-COLLAPSE`, `SHA256SUMS-BOUNDED`, `SHIFT-COLLAPSE`, `TAP-SILENT-ZERO`, `TAP-UNRESOLVED`, `TARGET-COVERAGE-MISS`.

| Mechanism | Radio leg | Optical leg | Grade |
|---|---|---|---|
| `CHUNK-HASH-DRIFT` | INVOKED | VERIFIED | INVOKED |
| `LABEL-LEAK` | VERIFIED | VERIFIED | VERIFIED |
| `MERGE-DRIFT` | IMPLEMENTED | VERIFIED | IMPLEMENTED |
| `METRIC-DRIFT` | ABSENT | VERIFIED | VERIFIED |
| `SHIFT-COLLAPSE` | VERIFIED | VERIFIED | VERIFIED |
| `TAP-SILENT-ZERO` | IMPLEMENTED | VERIFIED | IMPLEMENTED |
| `TARGET-COVERAGE-MISS` | IMPLEMENTED | VERIFIED | IMPLEMENTED |
| `EPOCH-DRIFT` | VERIFIED | VERIFIED | VERIFIED |
| `M4-PM-ZERO-COLLAPSE` | VERIFIED | VERIFIED | VERIFIED |
| `M5-CEILING-BREACH` | VERIFIED | VERIFIED | VERIFIED |
| `M5-SWEEP-DRIFT` | IMPLEMENTED | VERIFIED | IMPLEMENTED |
| `NEG-CONTROL-INVERTED` | VERIFIED | VERIFIED | VERIFIED |
| `RADIUS-UNSCALED` | IMPLEMENTED | VERIFIED | IMPLEMENTED |
| `TAP-UNRESOLVED` | IMPLEMENTED | INVOKED | IMPLEMENTED |
| `SHA256SUMS-BOUNDED` | INVOKED | INVOKED | INVOKED |
| `LEAK-ZERO` | INVOKED | ABSENT | INVOKED |

## What had to be invented for the optical leg

`8` mechanisms have no radio counterpart at all: nothing in a Stokes-V pulsar search has a blended-photometry dilution correction, a Gaia host-identification swap, or an astrometric-quality (RUWE) lock.

| Mechanism | Radio leg | Optical leg | Grade |
|---|---|---|---|
| `DILUTION-DOUBLE-APPLY` | ABSENT | VERIFIED | VERIFIED |
| `DILUTION-ZERO` | ABSENT | VERIFIED | VERIFIED |
| `HOST-SWAP` | ABSENT | VERIFIED | VERIFIED |
| `M4-NSS-DROP` | ABSENT | VERIFIED | VERIFIED |
| `M4-RUWE-BLIND` | ABSENT | VERIFIED | VERIFIED |
| `OUT-OF-CONE` | ABSENT | VERIFIED | VERIFIED |
| `IDENTITY-CONTRACT-14` | ABSENT | INVOKED | INVOKED |
| `REF-EPOCH-OBSERVED` | ABSENT | INVOKED | INVOKED |

* **`DILUTION-DOUBLE-APPLY`** &mdash; no radio referent: dilution correction of blended photometry has no Stokes-V analogue.
* **`DILUTION-ZERO`** &mdash; no radio referent (optical blend dilution only).
* **`HOST-SWAP`** &mdash; no radio referent (Gaia host-identification swap).
* **`M4-NSS-DROP`** &mdash; no radio referent (Gaia nss_* companion join).
* **`M4-RUWE-BLIND`** &mdash; no radio referent (Gaia RUWE astrometric-quality lock).
* **`OUT-OF-CONE`** &mdash; no radio referent at row level: radio cone geometry is pinned at query-text level (PIN-MISMATCH), never per source row.
* **`IDENTITY-CONTRACT-14`** &mdash; optical-only 14-field module-ownership contract (Module 1 identity ledger).
* **`REF-EPOCH-OBSERVED`** &mdash; optical-only: gaia_ref_epoch vs observation epoch propagation column.

## Claims the receipts contradicted

`7` hypotheses carry an optical ledger row asserting that a sibling radio mechanism was in place, while the radio source shows it is not. These are reported as contradictions, not as transfers &mdash; and they are not confined to one classification:

| Mechanism | Graded as | Radio leg says | Optical ledger claims |
|---|---|---|---|
| `EPOCH-DRIFT` | TRANSFERRED-MODIFIED | VERIFIED | VERIFIED |
| `M4-PM-ZERO-COLLAPSE` | TRANSFERRED-MODIFIED | VERIFIED | VERIFIED |
| `M5-CEILING-BREACH` | TRANSFERRED-MODIFIED | VERIFIED | VERIFIED |
| `M5-SWEEP-DRIFT` | TRANSFERRED-MODIFIED | IMPLEMENTED | VERIFIED |
| `NEG-CONTROL-INVERTED` | TRANSFERRED-MODIFIED | VERIFIED | VERIFIED |
| `RADIUS-UNSCALED` | TRANSFERRED-MODIFIED | IMPLEMENTED | VERIFIED |
| `SCHEMA-DRIFT` | TRANSFERRED-UNCHANGED | VERIFIED | VERIFIED |


The radio leg's own evidence tier is the authority here: `ABSENT` means no code, no receipt and no mutant row was found for that mechanism anywhere in the frozen radio source, at the pinned commit.

## Where the two legs genuinely conflict

* **`PM-ZERO-COLLAPSE`** (claimed `transferred_supporting_controls`, graded `VERIFIED`) &mdash; registry double-count: this transferred_supporting_control entry is the same mechanism as optical_specific M4-PM-ZERO-COLLAPSE, so the 29-hypothesis partition contains a duplicate mechanism (27 distinct). Left unresolved on purpose: both numbers are reported and the convenient one is not picked.
* **`FINAL-PACKET-DRIFT`** (claimed `transferred_supporting_controls`, graded `VERIFIED`) &mdash; registry double-count: duplicate of M6-FINAL-PACKET-DRIFT under the radio token name; both refer to one mechanism. Left unresolved on purpose: both numbers are reported and the convenient one is not picked.

## Which real defects the governance actually caught

Four conditions were tested against the frozen bytes. Everything below is a defect, a hole, or an artefact &mdash; not a style note.

* **Big-file honesty.** `17` files at or above `41,943,040` bytes were hashed end to end rather than sampled, including the full `42,974,708` B Gaia DR4 cross-match table (`data/gaia_dr4_m2/gaia_dr4_real_42arcsec.csv`), status `VERIFIED` against the expected digest `8f3943294977ad6a...` recorded in `run/preflight/SHA256SUMS`, hashed as `python hashlib.sha256, 1 MiB chunk stream over the full file`. The S1G check `large_files_full_byte_match` recomputes all of them (`true`), and the S3G sabotage arm `mutant_write_through_truncation` proves a truncated write exits `1` rather than passing.
* **Two pools that look the same and are not.** `942` TIER-1 multi-signal candidates carry no annotation comment (claimed `942` at `m5_sensitivity_receipt.json#comment_crosscheck.unannotated_priority`, recomputed `VERIFIED`) and `718` audit-pool rows are incomplete (claimed `718` at `m5_sensitivity_receipt.json#completeness.audit_pc (n_rows - n_complete)`). Their intersection is **`0`** on the stable key `toi_id` &mdash; and the receipt records `assumed_zero = false, discovered = true`: the intersection was computed from the raw rows, not assumed. So `942` follow-up leads are not `718` broken rows, and neither number may be quoted for the other.
* **Vendored copies that do not match their own pin.** `5` of `9` vendored-versus-source digest comparisons are `VERIFIED`; `4` are `UNRESOLVED` and `0` conflict. Every unresolved entry is the same shape: no file at that path in the source repository at the pinned commit, e.g. `harness/vendor/tess_toi_gaia_dr4/fig_manifest.json` &mdash; "no file at this path in the source repo at 031e42e; vendored-vs-pin digest check VERIFIED (derived vendored artifact, see src/tools/tess_vendor.py --sync)". Reported as an open item, not quietly dropped.
* **A selection-bias artefact in the headline dilution number.** Before matching, labelled false positives look `26.9x` more flux-diluted than confirmed planets at a `21"` neighbour-search radius. Matching each false positive to one confirmed planet of the same host magnitude and the same |galactic latitude| (`528` pairs accepted inside a `0.2`-SD caliper out of `9,008` candidate pairs, mean pair distance `0.0656` pooled SD units) drops that to `5.69x` &mdash; retaining only `21.2%` of the gap. The same collapse holds at `31.5"` (`13.6x -> 4.34x`, `31.9%` retained) and `42"` (`11.1x -> 3.17x`, `28.5%` retained). What matching removed was sky position: standardised mean difference in `|b|` `0.8669 -> 0.0044`, in host magnitude `-0.1955 -> -0.0037`. The independent Gaia binary-orbit (`nss_*`) gap did **not** collapse: `34.55` percentage points before matching, `36.17` after (`104.7%` retained): confirmed planets 17.19% -> 18.56%, false positives 51.74% -> 54.73%. Receipt reading: "photometric dilution separation largely disappears under mag/|b| matching (selection effect); the nss_* binary-match gap is untouched by matching (genuine population difference)".
* **An accuracy ceiling that does not do what its name suggests.** The false-positive rate on the held-out test half is `8.51%` (`12 of 141`) against a locked ceiling of `9.37%` (`tess-toi-gaia-dr4-audit:run/receipts/final_review_packet.json#tier1_fp_ceiling (cal_val z=3 upper bound)`). The ceiling sits `INSIDE` the test half's 95% Wilson interval `4.94%&ndash;14.29%`, so passing the ceiling is not established from the test half. The quoted `4.085x` drift is a small-denominator artefact: the training split already sits at `10.35%`, above the ceiling, and a two-proportion test against the validation half gives `z = 2.4295`, `p = 0.0151`.
* **A write-through hole, closed.** `231` vendored receipts are protected by a `RECEIPT-WRITE-THROUGH` immutability guard (`25` checks, `0` failed, `0` path leaks): every pin's claimed bytes are compared with the bytes on disk, so a tool that opens a receipt for writing and leaves it empty cannot pass the gate. The sabotage arms confirm it bites: `mutant_write_through_truncation` exits `1`; `mutant_hardlink_truncation` exits `1`.

> **Open observation `[E]` &mdash; reported, not explained.** While exercising those write-through arms inside a throwaway clone mounted in `pos` mode, a writer left a `0`-byte file with no receipted explanation. No vendored receipt pins this observation, and that absence is the point: it is logged as an unexplained `[E]` item, alongside a hardlink-and-truncate test that passes, not as a finding.

## What it cost

The governance layer is the expensive part on both legs, and the optical leg paid more per line of science: `3,062` science lines against `4,099` governance lines in the radio repo (`1.34x`, `57.2%` of the repository) versus `4,125` against `7,146` in the optical repo (`1.73x`, `63.4%`).

![Left: governance versus science lines of code in the radio and optical audit repos. Right: false-positive rate per calibration split against the locked ceiling](../assets/transfer_synthesis/governance_cost_and_drift.png)

*Deterministic render: `governance_cost_and_drift.png`, `1890x825` px at `150` dpi, `141,200` bytes, SHA-256 `294a3b01e61a5475...` -- pinned in `harness/vendor/transfer_synthesis/fig_manifest.json` and re-diffed byte-for-byte by `synthesis_plots_gen.py --check`.*

| Cost axis | Radio leg (ASKAP) | Optical leg (TESS) |
|---|---|---|
| Science lines of code | 3,062 | 4,125 |
| Governance / gate / mutant lines of code | 4,099 | 7,146 |
| Total lines of code | 7,161 | 11,271 |
| Governance-to-science LOC ratio | 1.339 | 1.732 |
| Science files | 12 | 18 |
| Governance files | 11 | 17 |
| Gate source files | 6 | 6 |
| Distinct gate labels | 15 | 5 |
| Gate verdict receipts | 0 | 6 |
| Mutant ledger files | 6 | 6 |
| Mutant ledger rows | 51 | 22 |
| Mutant families verified / distinct | 13 / 13 | 22 / 22 |
| Files pinned in SHA256SUMS | 775 | 179 |
| Git commits | 13 | 6 |
| Recorded wall-clock seconds | `NOT-RECORDED` | 1,880.748 |
| Receipt files carrying timing | 0 | 3 |

Classification rule, applied identically to both repositories and published in the receipt: `file stem matches ^(gates?[_.].*|check_gate.*|make_(mutants|g0|prereg|splits).*|pin_.*|mutants.*|sums.*|printed_form.*|novelty_vet.*|schema|.*_gate|.*_check)$ or the basename contains final_packet/final_review -> governance/gate/mutant/verification; else science/pipeline`

* `NOT-RECORDED means the field is absent from every receipt, not zero` &mdash; and it bites on the radio leg: `0` timing fields and `0` receipt files with timing, `6` ledgers flagging themselves clock-free, so radio wall-clock cost is `NOT-RECORDED` and cannot be quoted as `0`. The optical leg recorded `1,880.748` s across `108` timing fields in `3` receipt files.

## The whole transfer test in one picture

![Left: how the candidate governance mechanisms graded across the two domains. Right: the dilution gap before and after matching false positives to real planets](../assets/transfer_synthesis/transfer_taxonomy_and_matching.png)

*Deterministic render: `transfer_taxonomy_and_matching.png`, `1890x825` px at `150` dpi, `142,718` bytes, SHA-256 `fc8d99992173572e...` -- pinned in `harness/vendor/transfer_synthesis/fig_manifest.json` and re-diffed byte-for-byte by `synthesis_plots_gen.py --check`.*

## How we know these numbers cannot drift

| Gate | Owns | rc | Checks | Path leaks | Note |
|---|---|---|---|---|---|
| S1G | cross-domain evidence inventory | `0` | `7` | `0` | 
| S2G | transfer grading, cost, FPR, matched controls | `0` | `29` | `0` | 
| S3G | authoritative-receipt immutability | `0` | `25` | `0` | guard `PASS`
| S4G | figure digest and doc parity | `&mdash;` | `&mdash;` | `&mdash;` | verdict in `s4g_verdict.json`


Both figures are rendered from these receipts by `src/tools/synthesis_plots_gen.py` with `SOURCE_DATE_EPOCH=0`, the `Agg` backend at `150` dpi and stripped PNG metadata; `--check` re-renders and diffs bytes. `src/tools/gates_synthesis_m4.py` (S4G) re-runs both generators, pins both PNG digests, and runs the paired sabotage arms in a temporary copy with atomic `os.replace()`, so the authoritative receipts are never touched &mdash; `231` vendored receipts stay byte-identical across the whole gate. This page is generated by `src/tools/synthesis_docs_gen.py` and rendered into the site by `src/tools/make_docs_pages.py`; nothing is hand-typed.

## What this does not claim

* `27` distinct mechanisms sit behind `29` hypotheses: `2` mechanisms are graded twice under two registry families, and we say so instead of inflating the count.
* `28` governance files against `30` science files are classified by the published rule above, not by intent; a helper module with a borderline name moves the ratio.
* `0` failed gate checks across S2G and S3G is not `0` defects found: a gate passing means the checks and their sabotage arms behave, not that the underlying science is right.
* The `4` unresolved pin entries, the `2` registry conflicts and the open `[E]` 0-byte-writer observation above are open, and no gate here closes them.

## Source audits

* Radio leg: [ASKAP RACS-low2 Stokes V governance ledger](../engineering/askap-racs-low2-stokesv-governance.html) &middot; [plain English](../plain-english/askap-racs-low2-stokesv-governance.html)
* Optical leg: [TESS TOI x Gaia DR4 governance ledger](../engineering/tess-toi-gaia-dr4-governance.html) &middot; [plain English](../plain-english/tess-toi-gaia-dr4-governance.html)
