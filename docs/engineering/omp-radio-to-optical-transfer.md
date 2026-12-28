# From Radio Astronomy to Exoplanets: Testing Whether AI Research Governance Transfers Across Scientific Domains &mdash; Engineering Report

**Track:** engineering (full ledgers, per-hypothesis referents, verbatim notes, per-check gate names). **Sibling:** [plain English](../plain-english/omp-radio-to-optical-transfer.html).

> Every numeral here is emitted by `src/tools/synthesis_docs_gen.py` from the receipts pinned in `harness/vendor/transfer_synthesis/`. The page is that program's build artifact: a hand-edit fails `synthesis_docs_gen.py --check` and the paired S4G mutant. Nothing below was typed from memory.

## Provenance

| Receipt | Artifact | Schema | Bytes | SHA-256 (first 16) |
|---|---|---|---|---|
| `transfer_inventory.json` | `TRANSFER-INVENTORY-M1` | `1.0` | 33,805 | `4967a40aaf1f5129...` |
| `transfer_metrics.json` | `TRANSFER-METRICS-M2` | `1.0` | 54,468 | `1b7cd7dbb7b42687...` |
| `s1g_verdict.json` | `S1G-VERDICT` | `n/a` | 846 | `a96e698e21a4427c...` |
| `s2g_verdict.json` | `S2G-VERDICT` | `1.0` | 3,284 | `e79cd6a36c0d6951...` |
| `s3g_verdict.json` | `S3G-VERDICT` | `1.0` | 3,384 | `3f0f29c8f9114a2a...` |
| `fig_manifest.json` | `TRANSFER-SYNTHESIS-FIG-MANIFEST-M4` | `1.0` | 1,293 | `9ea9284776f8cd88...` |

Frozen source repositories, exactly as the inventory recorded them; both were read-only throughout, and the gate re-checks their worktrees at the end:

* `askap-racs-low2-stokesv-audit` &mdash; pin `60a47584b9fe41503844d4b70877ca284868d6f0`, HEAD observed `60a47584b9fe41503844d4b70877ca284868d6f0`, pin agreement `VERIFIED`.
* `tess-toi-gaia-dr4-audit` &mdash; pin `031e42e`, full pin `031e42e1edcae562fbf2f4aec3f76dbb9f102466`, HEAD observed `031e42e1edcae562fbf2f4aec3f76dbb9f102466`, pin agreement `n/a`.
* Analysis repository: `omp-governance-scaffold` (this site).

* Radio evidence inventory: `15` files listed against pin file `harness/vendor/askap_racs_low2/pin.json`, `12` files claimed pinned, source commit `60a47584b9fe41503844d4b70877ca284868d6f0`, statuses `NOT-IN-PIN` `3`, `VERIFIED` `12`.
* Optical evidence inventory: `9` vendored files against `5` source-authoritative files, source commit `031e42e1edcae562fbf2f4aec3f76dbb9f102466`.

## Method and grading law

| Term | Definition, verbatim from the grading receipt |
|---|---|
| `IMPLEMENTED` | mechanism token or pinned referent present in that repo's src/ |
| `INVOKED` | an execution receipt/ledger under run/ names the mechanism in that repo |
| `TRANSFERRED-UNCHANGED` | VERIFIED on both legs AND identical enforcement predicate (naming/module-prefix differences ignored) |
| `VERIFIED` | a paired-mutant ledger row for that family exists and passes (control rc=0, mutant rc=1, own token fires) |
| `joint_grade` | min(askap_tier, tess_tier) when both legs carry a referent; promoted to TRANSFERRED-UNCHANGED only under the rule above |
| `single_leg` | one leg carries no referent at all (tier 0): the joint grade is the surviving leg's tier and the row is flagged single_leg; classification is OPTICAL-SPECIFIC, or CONFLICT-UNRESOLVED where the M1 registry also duplicates a graded mechanism |

Evidence-hierarchy tiers, lowest to highest: `IMPLEMENTED`, `INVOKED`, `VERIFIED`, `TRANSFERRED-UNCHANGED`. The joint grade of a hypothesis is the weaker leg, so a mechanism verified on one domain and merely implemented on the other is graded on the weaker side; the ledger flags a row whose other leg carries no referent at all.

* Registry initialization: `PENDING-M2-CLASSIFICATION`; status: `the reported 9 unchanged transferred families and 13 optical-specific controls are retained as unverified hypotheses for Module 2, NOT as established findings`.
* Claimed partition: `22` claims, `9` transferred from the radio leg, `13` optical-specific added (referent `harness/vendor/tess_toi_gaia_dr4/run/receipts/final_review_packet.json#omp_transfer`); the ledger carries `29` hypotheses over `29` mechanisms.
* Matched-control assignment: `deterministic global-optimal greedy 1:1 nearest-neighbour on standardised (host_phot_g_mean_mag, |galactic b|); candidate pairs sorted by (distance, cp index, fp index); accept if both unused and distance <= caliper`; caliper `0.2` pooled standard-deviation units; pooled standardisation mean `[11.4539, 23.2326]`, sd `[1.8695, 19.843]`.
* False-positive denominator rule: `disposition==CP and all of ['ruwe', 'radial_velocity_error', 'nss_match_flag', 'D_gaia_g_proxy_r42', 'tess_mag'] non-empty; flagged tier==TIER-1-MULTI-SIGNAL` (referent `tess-toi-gaia-dr4-audit:run/receipts/m5_priority_table.csv`, z `1.96`).
* Governance-LOC classification rule: `file stem matches ^(gates?[_.].*|check_gate.*|make_(mutants|g0|prereg|splits).*|pin_.*|mutants.*|sums.*|printed_form.*|novelty_vet.*|schema|.*_gate|.*_check)$ or the basename contains final_packet/final_review -> governance/gate/mutant/verification; else science/pipeline`.

## The four conditions, as registered and as recomputed

### Condition 1 &mdash; the two populations are not the same population

* Method (verbatim): `set A: raw rows split==audit_pc AND tier==TIER-1-MULTI-SIGNAL AND comment_keywords empty; set B: raw rows split==audit_pc AND missing_inputs non-empty; intersection on stable key toi_id`.
* Source rows: `run/receipts/m5_priority_table.csv`; `run/receipts/m5_sensitivity_receipt.json`.
* Unannotated TIER-1: recomputed `942`, claimed `942` at `m5_sensitivity_receipt.json#comment_crosscheck.unannotated_priority`, agreement `VERIFIED`.
* Incomplete audit-pool rows: recomputed `718`, claimed `718` at `m5_sensitivity_receipt.json#completeness.audit_pc (n_rows - n_complete)`, agreement `VERIFIED`.
* Intersection on the shared key: `0`, `assumed_zero = false`, `discovered = true`, members listed verbatim: `0`.
* S1G recomputed independently: `incomplete_data_audit_pc` `718`, `intersection_count` `0`, `unannotated_tier1` `942`, intersection id list length `0`.

### Condition 2 &mdash; large files hashed end to end

* Threshold `41,943,040` B, root `tess-toi-gaia-dr4-audit (.git excluded)`, expected digests from `run/preflight/SHA256SUMS`, `17` files at or above threshold (S1G `large_file_count` `17`), statuses `UNRESOLVED` `16`, `VERIFIED` `1`.
* The largest: `scratch/mutants_m2/M12/files/gaia_dr4_real_42arcsec.csv`, `43,871,538` B, hashed as `python hashlib.sha256, 1 MiB chunk stream over the full file` &rarr; status `UNRESOLVED`; calculated digest equals expected `NOT-IN-MANIFEST...` (`false`).
* S1G check `large_files_full_byte_match`: `true`.

| Path | Bytes | Status | Expected SHA-256 (first 16) | Digest match |
|---|---|---|---|---|
| `data/gaia_dr4_m2/gaia_dr4_real_42arcsec.csv` | 42,974,708 | VERIFIED | `8f3943294977ad6a...` | true |
| `scratch/mutants_m2/M10/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M11/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M12/files/gaia_dr4_real_42arcsec.csv` | 43,871,538 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M12/files/gaia_dr4_shifted_42arcsec.csv` | 42,052,321 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M4/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M6/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M7/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M8/files/gaia_dr4_real_42arcsec.csv` | 42,974,965 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/M9/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/control/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m2/diag_m4/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m3/M13/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m3/M14/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m3/M15/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m3/M16/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |
| `scratch/mutants_m3/control/files/gaia_dr4_real_42arcsec.csv` | 42,974,708 | UNRESOLVED | `NOT-IN-MANIFEST...` | false |

### Condition 3 &mdash; the vendored copies against their own pin

* `5` verified, `4` unresolved, `0` digest conflicts, out of `9` entries (reference `tess-toi-gaia-dr4-audit @ 031e42e1edcae562fbf2f4aec3f76dbb9f102466`); S1G `discrepancy_counts_consistent`: `true`.

| Vendored path | Source path | Bytes | Vendored digest (16) | Source digest (16) | Status |
|---|---|---|---|---|---|
| `harness/vendor/tess_toi_gaia_dr4/fig_manifest.json` | `n/a` | 1,673 | `de793ec90fe9d9ab...` | n/a | UNRESOLVED |
| `harness/vendor/tess_toi_gaia_dr4/fig_points.csv` | `n/a` | 1,138 | `ec1bdcc80594d22c...` | n/a | UNRESOLVED |
| `harness/vendor/tess_toi_gaia_dr4/fig_sky.csv` | `n/a` | 219,591 | `cd9db2b5c5ec2ad8...` | n/a | UNRESOLVED |
| `harness/vendor/tess_toi_gaia_dr4/pin.json` | `n/a` | 996 | `a3d701edcb07bb3a...` | n/a | VERIFIED |
| `harness/vendor/tess_toi_gaia_dr4/run/receipts/final_review_packet.json` | `run/receipts/final_review_packet.json` | 57,619 | `b93063cde3cce1b4...` | `b93063cde3cce1b4...` | VERIFIED |
| `harness/vendor/tess_toi_gaia_dr4/run/receipts/m3_dilution_pool.csv` | `run/receipts/m3_dilution_pool.csv` | 381,576 | `25c8ac47f3adb40c...` | n/a | UNRESOLVED |
| `harness/vendor/tess_toi_gaia_dr4/run/receipts/m3_dilution_receipt.json` | `run/receipts/m3_dilution_receipt.json` | 21,215 | `0d00356aa57d2cde...` | `0d00356aa57d2cde...` | VERIFIED |
| `harness/vendor/tess_toi_gaia_dr4/run/receipts/m4_astrometry_receipt.json` | `run/receipts/m4_astrometry_receipt.json` | 17,559 | `1a9245a78dd53e73...` | `1a9245a78dd53e73...` | VERIFIED |
| `harness/vendor/tess_toi_gaia_dr4/run/receipts/m5_top_audit_pc_shortlist.csv` | `run/receipts/m5_top_audit_pc_shortlist.csv` | 12,786 | `b3fb9132117c4946...` | `b3fb9132117c4946...` | VERIFIED |

Verbatim note for every entry that is not `VERIFIED`:

* `harness/vendor/tess_toi_gaia_dr4/fig_manifest.json` &mdash; no file at this path in the source repo at 031e42e; vendored-vs-pin digest check VERIFIED (derived vendored artifact, see src/tools/tess_vendor.py --sync)
* `harness/vendor/tess_toi_gaia_dr4/fig_points.csv` &mdash; no file at this path in the source repo at 031e42e; vendored-vs-pin digest check VERIFIED (derived vendored artifact, see src/tools/tess_vendor.py --sync)
* `harness/vendor/tess_toi_gaia_dr4/fig_sky.csv` &mdash; no file at this path in the source repo at 031e42e; vendored-vs-pin digest check VERIFIED (derived vendored artifact, see src/tools/tess_vendor.py --sync)
* `harness/vendor/tess_toi_gaia_dr4/run/receipts/m3_dilution_pool.csv` &mdash; no file at this path in the source repo at 031e42e; vendored-vs-pin digest check VERIFIED (derived vendored artifact, see src/tools/tess_vendor.py --sync)

### Condition 4 &mdash; the transfer ledger

* `29` hypotheses, `27` distinct mechanisms, `13` verified radio families, `22` verified optical families.
* Joint grades: `ABSENT` `0`, `IMPLEMENTED` `6`, `INVOKED` `5`, `TRANSFERRED-UNCHANGED` `3`, `VERIFIED` `15`.
* M1 claim classes: `optical_specific_added` `13`, `optical_specific_supporting_controls` `2`, `transferred_from_radio` `9`, `transferred_supporting_controls` `5`.
* Joint classification: `CONFLICT-UNRESOLVED` `2`, `OPTICAL-SPECIFIC` `8`, `TRANSFERRED-MODIFIED` `16`, `TRANSFERRED-UNCHANGED` `3`.

![Left: how the candidate governance mechanisms graded across the two domains. Right: the dilution gap before and after matching false positives to real planets](../assets/transfer_synthesis/transfer_taxonomy_and_matching.png)

*Deterministic render: `transfer_taxonomy_and_matching.png`, `1890x825` px at `150` dpi, `142,718` bytes, SHA-256 `fc8d99992173572e...` -- pinned in `harness/vendor/transfer_synthesis/fig_manifest.json` and re-diffed byte-for-byte by `synthesis_plots_gen.py --check`.*

| Hypothesis | M1 claim class | Radio leg (tier, referents) | Optical leg (tier, referents) | Joint grade | Classification | Flags |
|---|---|---|---|---|---|---|
| `FINAL-PACKET-DRIFT` | `transferred_supporting_controls` | 3 VERIFIED (5) | 3 VERIFIED (5) | 3 VERIFIED | `CONFLICT-UNRESOLVED` | DOWNGRADED |
| `PM-ZERO-COLLAPSE` | `transferred_supporting_controls` | 3 VERIFIED (5) | 3 VERIFIED (3) | 3 VERIFIED | `CONFLICT-UNRESOLVED` | DOWNGRADED |
| `DILUTION-DOUBLE-APPLY` | `optical_specific_added` | 0 ABSENT (0) | 3 VERIFIED (6) | 3 VERIFIED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `DILUTION-ZERO` | `optical_specific_added` | 0 ABSENT (0) | 3 VERIFIED (5) | 3 VERIFIED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `HOST-SWAP` | `optical_specific_added` | 0 ABSENT (0) | 3 VERIFIED (6) | 3 VERIFIED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `IDENTITY-CONTRACT-14` | `optical_specific_supporting_controls` | 0 ABSENT (0) | 2 INVOKED (1) | 2 INVOKED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `M4-NSS-DROP` | `optical_specific_added` | 0 ABSENT (0) | 3 VERIFIED (3) | 3 VERIFIED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `M4-RUWE-BLIND` | `optical_specific_added` | 0 ABSENT (0) | 3 VERIFIED (3) | 3 VERIFIED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `OUT-OF-CONE` | `optical_specific_added` | 0 ABSENT (0) | 3 VERIFIED (6) | 3 VERIFIED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `REF-EPOCH-OBSERVED` | `optical_specific_supporting_controls` | 0 ABSENT (0) | 2 INVOKED (2) | 2 INVOKED | `OPTICAL-SPECIFIC` | SINGLE-LEG |
| `CHUNK-HASH-DRIFT` | `transferred_from_radio` | 2 INVOKED (24) | 3 VERIFIED (5) | 2 INVOKED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `EPOCH-DRIFT` | `optical_specific_added` | 3 VERIFIED (5) | 3 VERIFIED (5) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | LABEL-CONTRADICTION |
| `LABEL-LEAK` | `transferred_from_radio` | 3 VERIFIED (2) | 3 VERIFIED (5) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `LEAK-ZERO` | `transferred_supporting_controls` | 2 INVOKED (2) | 0 ABSENT (0) | 2 INVOKED | `TRANSFERRED-MODIFIED` | DOWNGRADED, SINGLE-LEG |
| `M4-PM-ZERO-COLLAPSE` | `optical_specific_added` | 3 VERIFIED (5) | 3 VERIFIED (3) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | LABEL-CONTRADICTION |
| `M5-CEILING-BREACH` | `optical_specific_added` | 3 VERIFIED (6) | 3 VERIFIED (6) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | LABEL-CONTRADICTION |
| `M5-SWEEP-DRIFT` | `optical_specific_added` | 1 IMPLEMENTED (1) | 3 VERIFIED (4) | 1 IMPLEMENTED | `TRANSFERRED-MODIFIED` | LABEL-CONTRADICTION |
| `MERGE-DRIFT` | `transferred_from_radio` | 1 IMPLEMENTED (8) | 3 VERIFIED (6) | 1 IMPLEMENTED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `METRIC-DRIFT` | `transferred_from_radio` | 0 ABSENT (0) | 3 VERIFIED (8) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | DOWNGRADED, SINGLE-LEG |
| `NEG-CONTROL-INVERTED` | `optical_specific_added` | 3 VERIFIED (8) | 3 VERIFIED (5) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | LABEL-CONTRADICTION |
| `RADIUS-UNSCALED` | `optical_specific_added` | 1 IMPLEMENTED (1) | 3 VERIFIED (5) | 1 IMPLEMENTED | `TRANSFERRED-MODIFIED` | LABEL-CONTRADICTION |
| `SHA256SUMS-BOUNDED` | `transferred_supporting_controls` | 2 INVOKED (13) | 2 INVOKED (1) | 2 INVOKED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `SHIFT-COLLAPSE` | `transferred_from_radio` | 3 VERIFIED (13) | 3 VERIFIED (5) | 3 VERIFIED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `TAP-SILENT-ZERO` | `transferred_from_radio` | 1 IMPLEMENTED (4) | 3 VERIFIED (5) | 1 IMPLEMENTED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `TAP-UNRESOLVED` | `transferred_supporting_controls` | 1 IMPLEMENTED (4) | 2 INVOKED (1) | 1 IMPLEMENTED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `TARGET-COVERAGE-MISS` | `transferred_from_radio` | 1 IMPLEMENTED (4) | 3 VERIFIED (6) | 1 IMPLEMENTED | `TRANSFERRED-MODIFIED` | DOWNGRADED |
| `M6-FINAL-PACKET-DRIFT` | `transferred_from_radio` | 3 VERIFIED (5) | 3 VERIFIED (5) | 4 TRANSFERRED-UNCHANGED | `TRANSFERRED-UNCHANGED` | &mdash; |
| `SCHEMA-DRIFT` | `optical_specific_added` | 3 VERIFIED (9) | 3 VERIFIED (8) | 4 TRANSFERRED-UNCHANGED | `TRANSFERRED-UNCHANGED` | LABEL-CONTRADICTION |
| `SPLIT-LEAK` | `transferred_from_radio` | 3 VERIFIED (2) | 3 VERIFIED (8) | 4 TRANSFERRED-UNCHANGED | `TRANSFERRED-UNCHANGED` | &mdash; |

Claim class against achieved classification, counted from the ledger:

| M1 claim class | TRANSFERRED-UNCHANGED | TRANSFERRED-MODIFIED | OPTICAL-SPECIFIC | CONFLICT-UNRESOLVED | total |
|---|---|---|---|---|---|
| `optical_specific_added` | 1 | 6 | 6 | 0 | 13 |
| `optical_specific_supporting_controls` | 0 | 0 | 2 | 0 | 2 |
| `transferred_from_radio` | 2 | 7 | 0 | 0 | 9 |
| `transferred_supporting_controls` | 0 | 3 | 0 | 2 | 5 |

Referents and the reasoning behind each grade, verbatim from the receipt:

* **`CHUNK-HASH-DRIFT`** &mdash; radio referents `24` (`code 23`, `receipts 1`, mutant `none`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). radio pins per-chunk TAP body SHA-256 (src/common.py) inside the split gate; optical promotes it to a dedicated tokenised mutant (M6). Predicate scope differs: radio hash-of-record vs optical row-set referent.
* **`DILUTION-DOUBLE-APPLY`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `6` (`code 5`, `receipts 0`, mutant `yes`). no radio referent: dilution correction of blended photometry has no Stokes-V analogue.
* **`DILUTION-ZERO`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). no radio referent (optical blend dilution only).
* **`EPOCH-DRIFT`** &mdash; radio referents `5` (`code 4`, `receipts 0`, mutant `yes`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). labelled optical-specific but the radio leg carries the same invariant as PM-EPOCH-DRIFT (mutant-verified, ledger module5). Radio pins a PM-config epoch; optical propagates per-row ref_epoch -> MODIFIED, and the optical_specific label is a contradiction.
* **`FINAL-PACKET-DRIFT`** &mdash; radio referents `5` (`code 4`, `receipts 0`, mutant `yes`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). registry double-count: duplicate of M6-FINAL-PACKET-DRIFT under the radio token name; both refer to one mechanism.
* **`HOST-SWAP`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `6` (`code 5`, `receipts 0`, mutant `yes`). no radio referent (Gaia host-identification swap).
* **`IDENTITY-CONTRACT-14`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `1` (`code 0`, `receipts 1`, mutant `none`). optical-only 14-field module-ownership contract (Module 1 identity ledger).
* **`LABEL-LEAK`** &mdash; radio referents `2` (`code 1`, `receipts 0`, mutant `yes`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). radio invariant is spatial-tile / group disjointness (SPATIAL-LEAKAGE mutant, SPLIT-LEAK token); optical LABEL-LEAK is calibration-role leakage into features. Same family name space, different predicate -> not unchanged.
* **`LEAK-ZERO`** &mdash; radio referents `2` (`code 1`, `receipts 1`, mutant `none`); optical referents `0` (`code 0`, `receipts 0`, mutant `none`). same intent (no machine-local absolute path in receipts); radio has an executed LC receipt, optical only a G0 self-scan; neither is mutant-proven.
* **`M4-NSS-DROP`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `3` (`code 2`, `receipts 0`, mutant `yes`). no radio referent (Gaia nss_* companion join).
* **`M4-PM-ZERO-COLLAPSE`** &mdash; radio referents `5` (`code 4`, `receipts 0`, mutant `yes`); optical referents `3` (`code 2`, `receipts 0`, mutant `yes`). both legs mutant-verify 'proper motion may not be silently zeroed', but optical applies it to per-row propagated astrometry with a tri-state provenance sentinel while radio gates a module-level PM receipt -> MODIFIED.
* **`M4-RUWE-BLIND`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `3` (`code 2`, `receipts 0`, mutant `yes`). no radio referent (Gaia RUWE astrometric-quality lock).
* **`M5-CEILING-BREACH`** &mdash; radio referents `6` (`code 5`, `receipts 0`, mutant `yes`); optical referents `6` (`code 5`, `receipts 0`, mutant `yes`). both legs mutant-verify a ceiling breach, but the radio ceiling is a pre-registered sensitivity-threshold sweep and the optical ceiling is a Wilson-derived false-positive-rate bound -> MODIFIED; optical_specific label is a contradiction.
* **`M5-SWEEP-DRIFT`** &mdash; radio referents `1` (`code 1`, `receipts 0`, mutant `none`); optical referents `4` (`code 3`, `receipts 0`, mutant `yes`). radio pins the sweep table hash inside gates_module4 (SWEEP-HASH) with no mutant; optical mutates sweep rows (M20).
* **`M6-FINAL-PACKET-DRIFT`** &mdash; radio referents `5` (`code 4`, `receipts 0`, mutant `yes`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). identical predicate on both legs: delivered final packet must equal the independently recomputed referent. Only the module prefix differs (radio FINAL-PACKET-DRIFT, optical M6-FINAL-PACKET-DRIFT).
* **`MERGE-DRIFT`** &mdash; radio referents `8` (`code 8`, `receipts 0`, mutant `none`); optical referents `6` (`code 5`, `receipts 0`, mutant `yes`). radio checks crossmatch cell counts against the pinned producer counts in m2b but never emits a MERGE-DRIFT token and never mutates it; optical has a paired mutant (M8).
* **`METRIC-DRIFT`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `8` (`code 7`, `receipts 0`, mutant `yes`). radio recomputes gate metrics independently inside gates_module4/5 but records no drift token; optical mutates the metric column (M11).
* **`NEG-CONTROL-INVERTED`** &mdash; radio referents `8` (`code 7`, `receipts 0`, mutant `yes`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). shared invariant 'the control arm must stay inert'; radio collapses the control, optical inverts it (a control that fires). Both mutant-verified, predicates dual rather than identical -> MODIFIED.
* **`OUT-OF-CONE`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `6` (`code 5`, `receipts 0`, mutant `yes`). no radio referent at row level: radio cone geometry is pinned at query-text level (PIN-MISMATCH), never per source row.
* **`PM-ZERO-COLLAPSE`** &mdash; radio referents `5` (`code 4`, `receipts 0`, mutant `yes`); optical referents `3` (`code 2`, `receipts 0`, mutant `yes`). registry double-count: this transferred_supporting_control entry is the same mechanism as optical_specific M4-PM-ZERO-COLLAPSE, so the 29-hypothesis partition contains a duplicate mechanism (27 distinct).
* **`RADIUS-UNSCALED`** &mdash; radio referents `1` (`code 1`, `receipts 0`, mutant `none`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). radio has a RADIUS-DRIFT check on the pinned search radius (gates_module2) but no paired mutant; optical mutates unscaled radii (M14).
* **`REF-EPOCH-OBSERVED`** &mdash; radio referents `0` (`code 0`, `receipts 0`, mutant `none`); optical referents `2` (`code 0`, `receipts 2`, mutant `none`). optical-only: gaia_ref_epoch vs observation epoch propagation column.
* **`SCHEMA-DRIFT`** &mdash; radio referents `9` (`code 8`, `receipts 0`, mutant `yes`); optical referents `8` (`code 7`, `receipts 0`, mutant `yes`). identical predicate and identical token on both legs: delivered columns must equal the pinned schema referent; mutant-verified in both ledgers.
* **`SHA256SUMS-BOUNDED`** &mdash; radio referents `13` (`code 12`, `receipts 1`, mutant `none`); optical referents `1` (`code 0`, `receipts 1`, mutant `none`). bounded pinned-set manifest (the manifest excludes itself) exists on both legs as an execution artefact, but no paired mutant proves it -> cannot claim unchanged enforcement.
* **`SHIFT-COLLAPSE`** &mdash; radio referents `13` (`code 12`, `receipts 0`, mutant `yes`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). radio coordinate integrity is enforced by pinning the TAP geometry text (PIN-MISMATCH mutant); optical mutates the ra/dec shift geometry itself (M4). Different failure class, same intent.
* **`SPLIT-LEAK`** &mdash; radio referents `2` (`code 1`, `receipts 0`, mutant `yes`); optical referents `8` (`code 7`, `receipts 0`, mutant `yes`). same enforcement semantics on both legs: no group (radio sky tile / optical sky group) may appear in two splits; mutant-verified on both (radio SPATIAL-LEAKAGE, optical SPLIT-LEAK).
* **`TAP-SILENT-ZERO`** &mdash; radio referents `4` (`code 4`, `receipts 0`, mutant `none`); optical referents `5` (`code 4`, `receipts 0`, mutant `yes`). radio has no zero-row policy token or receipt; unresolved-target handling exists in fetch_data.py only. The radio-origin claim is only partially supported.
* **`TAP-UNRESOLVED`** &mdash; radio referents `4` (`code 4`, `receipts 0`, mutant `none`); optical referents `1` (`code 0`, `receipts 1`, mutant `none`). supporting control, never mutated on either leg; radio evidence is source-level only (fetch_data.py), optical evidence is the module-2 gate verdict.
* **`TARGET-COVERAGE-MISS`** &mdash; radio referents `4` (`code 4`, `receipts 0`, mutant `none`); optical referents `6` (`code 5`, `receipts 0`, mutant `yes`). radio coverage is asserted as target-resolution counts inside gates_module2 (no token, no mutant); optical mutates a dropped target (M10).

## Operational cost, both legs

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

* Governance-to-science ratio `1.3387` (`57.24%` of the radio repository) against `1.7324` (`63.40%` of the optical repository).
* Wall clock: `NOT-RECORDED means the field is absent from every receipt, not zero`. Radio leg recorded ``NOT-RECORDED`` over `0` timing fields in `0` receipt files, with `6` ledgers flagging themselves clock-free; optical leg recorded `1,880.748` s over `108` fields in `3` files.

## False-positive ceiling, drift and the matched control

* Locked ceiling `9.37%` from `tess-toi-gaia-dr4-audit:run/receipts/final_review_packet.json#tier1_fp_ceiling (cal_val z=3 upper bound)`; denominator rule `disposition==CP and all of ['ruwe', 'radial_velocity_error', 'nss_match_flag', 'D_gaia_g_proxy_r42', 'tess_mag'] non-empty; flagged tier==TIER-1-MULTI-SIGNAL`.

| Split | Denominator | Flagged | FPR | 95% Wilson CI | Ceiling inside CI | Population median \|b\| | Flagged median \|b\| | Flagged mean host mag |
|---|---|---|---|---|---|---|---|---|
| `cal_val` | 144 | 3 | 2.08% | 0.71%&ndash;5.95% | false | 26.881 | 11.529 | 11.301 |
| `cal_test` | 141 | 12 | 8.51% | 4.94%&ndash;14.29% | true | 31.858 | 18.143 | 11.968 |
| `cal_train` | 425 | 44 | 10.35% | 7.80%&ndash;13.61% | true | 32.812 | 20.248 | 11.555 |

* Drift terms as the receipt names them: `cal_test_ci_excludes_ceiling` = `False`; `cal_train_rate` = `0.104`; `cal_val_ci_excludes_ceiling` = `True`; `headline_4_09x_check` = `4.085`; `ratio_test_over_val` = `4.085`; `two_proportion_p_two_sided` = `0.015`; `two_proportion_z` = `2.429`.
* The receipt's own reading, verbatim:

  * the 9.37% ceiling lies INSIDE the cal_test Wilson CI, so the test half is consistent with the ceiling
  * the ceiling lies OUTSIDE the cal_val CI because the ceiling was derived FROM cal_val (z=3 upper bound of 3/144)
  * cal_train FPR (0.1035) already exceeds the ceiling, so val-vs-test is within the observed train spread; the '4.09x drift' framing is a small-denominator artefact

![Left: governance versus science lines of code in the radio and optical audit repos. Right: false-positive rate per calibration split against the locked ceiling](../assets/transfer_synthesis/governance_cost_and_drift.png)

*Deterministic render: `governance_cost_and_drift.png`, `1890x825` px at `150` dpi, `141,200` bytes, SHA-256 `294a3b01e61a5475...` -- pinned in `harness/vendor/transfer_synthesis/fig_manifest.json` and re-diffed byte-for-byte by `synthesis_plots_gen.py --check`.*

## Matched versus unmatched controls (selection-bias test)

* Labeled pool `2,036` rows: `768` confirmed planets, `1,268` labelled false positives.
* Matching: `528` accepted pairs from `9,008` candidate pairs inside the caliper, mean pair distance `0.066` pooled SD units; balance columns `abs_galactic_latitude`, `host_phot_g_mean_mag`.

| Radius | Raw dilution ratio | Matched dilution ratio | Ratio retained | Raw CP median flux ratio | Raw FP median flux ratio | Matched CP median flux ratio | Matched FP median flux ratio |
|---|---|---|---|---|---|---|---|
| 21" | 26.89x | 5.69x | 21.2% | 0.001 | 0.027 | 0.002 | 0.012 |
| 31.5" | 13.62x | 4.34x | 31.9% | 0.004 | 0.061 | 0.007 | 0.031 |
| 42" | 11.10x | 3.17x | 28.5% | 0.01 | 0.109 | 0.017 | 0.053 |

| Side | Column | CP mean | FP mean | Standardised mean difference |
|---|---|---|---|---|
| unmatched | `abs_galactic_latitude` | 33.267 | 17.155 | 0.867 |
| unmatched | `host_phot_g_mean_mag` | 11.225 | 11.593 | -0.196 |
| matched | `abs_galactic_latitude` | 26.204 | 26.128 | 0.004 |
| matched | `host_phot_g_mean_mag` | 11.358 | 11.365 | -0.004 |

| Side | CP binary-match rate | FP binary-match rate | CP coverage | FP coverage | Gap (percentage points) |
|---|---|---|---|---|---|
| unmatched | 17.19% | 51.74% | 100.00% | 100.00% | 34.55 |
| matched | 18.56% | 54.73% | 100.00% | 100.00% | 36.17 |

* Effects after matching: dilution ratios retained r21.0 `21.2%`, r31.5 `31.9%`, r42.0 `28.5%`; binary-match gap `34.55` pp unmatched, `36.17` pp matched, `104.7%` retained.
* The receipt's own reading: `photometric dilution separation largely disappears under mag/|b| matching (selection effect); the nss_* binary-match gap is untouched by matching (genuine population difference)`.

## Open items, verbatim

* `12` hypotheses the source narrative claimed transferred unchanged, which the ledger downgraded:

  * `CHUNK-HASH-DRIFT` &mdash; radio pins per-chunk TAP body SHA-256 (src/common.py) inside the split gate; optical promotes it to a dedicated tokenised mutant (M6). Predicate scope differs: radio hash-of-record vs optical row-set referent.
  * `FINAL-PACKET-DRIFT` &mdash; registry double-count: duplicate of M6-FINAL-PACKET-DRIFT under the radio token name; both refer to one mechanism.
  * `LABEL-LEAK` &mdash; radio invariant is spatial-tile / group disjointness (SPATIAL-LEAKAGE mutant, SPLIT-LEAK token); optical LABEL-LEAK is calibration-role leakage into features. Same family name space, different predicate -> not unchanged.
  * `LEAK-ZERO` &mdash; same intent (no machine-local absolute path in receipts); radio has an executed LC receipt, optical only a G0 self-scan; neither is mutant-proven.
  * `MERGE-DRIFT` &mdash; radio checks crossmatch cell counts against the pinned producer counts in m2b but never emits a MERGE-DRIFT token and never mutates it; optical has a paired mutant (M8).
  * `METRIC-DRIFT` &mdash; radio recomputes gate metrics independently inside gates_module4/5 but records no drift token; optical mutates the metric column (M11).
  * `PM-ZERO-COLLAPSE` &mdash; registry double-count: this transferred_supporting_control entry is the same mechanism as optical_specific M4-PM-ZERO-COLLAPSE, so the 29-hypothesis partition contains a duplicate mechanism (27 distinct).
  * `SHA256SUMS-BOUNDED` &mdash; bounded pinned-set manifest (the manifest excludes itself) exists on both legs as an execution artefact, but no paired mutant proves it -> cannot claim unchanged enforcement.
  * `SHIFT-COLLAPSE` &mdash; radio coordinate integrity is enforced by pinning the TAP geometry text (PIN-MISMATCH mutant); optical mutates the ra/dec shift geometry itself (M4). Different failure class, same intent.
  * `TAP-SILENT-ZERO` &mdash; radio has no zero-row policy token or receipt; unresolved-target handling exists in fetch_data.py only. The radio-origin claim is only partially supported.
  * `TAP-UNRESOLVED` &mdash; supporting control, never mutated on either leg; radio evidence is source-level only (fetch_data.py), optical evidence is the module-2 gate verdict.
  * `TARGET-COVERAGE-MISS` &mdash; radio coverage is asserted as target-resolution counts inside gates_module2 (no token, no mutant); optical mutates a dropped target (M10).

* `7` hypotheses graded optical-specific while carrying a radio referent (label contradiction; the receipt lists `7` names):

  * `EPOCH-DRIFT` &mdash; labelled optical-specific but the radio leg carries the same invariant as PM-EPOCH-DRIFT (mutant-verified, ledger module5). Radio pins a PM-config epoch; optical propagates per-row ref_epoch -> MODIFIED, and the optical_specific label is a contradiction.
  * `M4-PM-ZERO-COLLAPSE` &mdash; both legs mutant-verify 'proper motion may not be silently zeroed', but optical applies it to per-row propagated astrometry with a tri-state provenance sentinel while radio gates a module-level PM receipt -> MODIFIED.
  * `M5-CEILING-BREACH` &mdash; both legs mutant-verify a ceiling breach, but the radio ceiling is a pre-registered sensitivity-threshold sweep and the optical ceiling is a Wilson-derived false-positive-rate bound -> MODIFIED; optical_specific label is a contradiction.
  * `M5-SWEEP-DRIFT` &mdash; radio pins the sweep table hash inside gates_module4 (SWEEP-HASH) with no mutant; optical mutates sweep rows (M20).
  * `NEG-CONTROL-INVERTED` &mdash; shared invariant 'the control arm must stay inert'; radio collapses the control, optical inverts it (a control that fires). Both mutant-verified, predicates dual rather than identical -> MODIFIED.
  * `RADIUS-UNSCALED` &mdash; radio has a RADIUS-DRIFT check on the pinned search radius (gates_module2) but no paired mutant; optical mutates unscaled radii (M14).
  * `SCHEMA-DRIFT` &mdash; identical predicate and identical token on both legs: delivered columns must equal the pinned schema referent; mutant-verified in both ledgers.

* `4` unresolved vendored-pin entries (`0` digest conflicts), listed in Condition 3 with the receipt's own notes.
* `2` registry families graded `CONFLICT-UNRESOLVED`, and `16` large files whose status is `UNRESOLVED` rather than `VERIFIED` against the pinned manifest.
* Radio wall-clock cost is `NOT-RECORDED`, not `0`.

> **Open observation `[E]` &mdash; reported, not explained.** While exercising the write-through arms inside a throwaway clone mounted in `pos` mode, a writer left a `0`-byte file with no receipted explanation. Nothing in the pinned receipts describes it: it is carried here as an unexplained `[E]` item next to the `mutant_hardlink_truncation` arm that passes, not as a finding.

## Gate enrollment

| Gate | Owns | rc | Checks run | Checks failed | Path leaks | Verdict |
|---|---|---|---|---|---|---|
| S1G | cross-domain evidence inventory (S1) | 0 | `25` | 0 | 0 | `PASS` |
| S2G | transfer grading, cost, FPR, matched controls (S2) | 0 | 29 | 0 | 0 | `PASS` |
| S3G | authoritative-receipt immutability (S3) | 0 | 25 | 0 | 0 | `PASS` over `231` receipts |
| S4G | figures, dual-track pages, site wiring, paired sabotage arms (S4) | `&mdash;` | `&mdash;` | `&mdash;` | `&mdash;` | graded live over the same `231` receipts |

* S4G is the only gate that reads the two PNG bytes: `--check` re-renders both figures and diffs them against `fig_manifest.json`, then rebuilds both page bodies and both site regions, and runs the paired sabotage arms (`figure_digest`, `doc_parity`, `site_region`, `receipt_write_through`) inside throwaway clones so an `os.replace()` write-through can never reach an authoritative receipt. Its own verdict is deliberately *not* quoted on this page: a page that printed the check count of its own gate would go stale every time that gate ran.
Named checks behind each gate, verbatim:

* `S1G` (`7` checks): `discrepancy_counts_consistent`, `hypotheses_pending_m2`, `inputs_immutable_pre_post`, `intersection_recomputed_match`, `large_files_full_byte_match`, `recorded_digests_fresh_match`, `zero_path_leaks`.
* `S2G` (`29` checks): `artifact_present`, `registry_is_29`, `registry_names_match`, `registry_all_pending_m1`, `tiers_recomputed_match`, `evidence_paths_exist`, `tier3_backed_by_passing_mutant`, `classification_invariants`, `grade_counts_recomputed`, `classification_counts_recomputed`, `downgrade_list_recomputed`, `label_conflict_list_recomputed`, `distinct_mechanisms_recomputed`, `loc_recomputed_ASKAP_radio`, `cost_scalars_ASKAP_radio`, `loc_recomputed_TESS_optical`, `cost_scalars_TESS_optical`, `fpr_counts_recomputed`, `wilson_cis_recomputed`, `ceiling_inside_cal_test_ci`, `ceiling_outside_cal_val_ci`, `two_proportion_z_recomputed`, `headline_ratio_recomputed`, `matched_cp_fp_recomputed`, `input_immutability`, `recorded_digests_current`, `input_count_matches_artifact`, `path_leaks_zero`, `frozen_repos_clean`.
* `S3G` (`25` checks): `real_tree_pinnable`, `control_leg_ok`, `control_leg_read_every_receipt`, `isolated_copy_is_faithful`, `mutant_write_through_truncation_mutation_is_real`, `mutant_write_through_truncation_refused`, `mutant_write_through_truncation_names_offending_receipt`, `mutant_write_through_truncation_paired_control_still_ok`, `mutant_hardlink_truncation_mutation_is_real`, `mutant_hardlink_truncation_refused`, `mutant_hardlink_truncation_names_offending_receipt`, `mutant_hardlink_truncation_paired_control_still_ok`, `guard_refuses_both_modes_at_once`, `guard_refuses_a_foreign_snapshot`, `real_vendor_unchanged_by_the_guard`, `real_vendor_digests_identical_pre_post`, `real_vendor_worktree_clean`, `docs_gate_invokes_guard_both_ends`, `guard_snapshot_precedes_every_arm_body`, `guard_verify_follows_the_last_arm_body`, `guard_verify_precedes_the_tally`, `write_through_fails_closed_in_every_mode`, `sync_arms_are_the_only_exempt_path`, `frozen_repos_clean`, `path_leaks_zero`.

## Reproduction

```bash
python3 src/tools/synthesis_plots_gen.py --check
python3 src/tools/synthesis_docs_gen.py --check
python3 src/tools/gates_synthesis_m4.py
python3 src/tools/check_docs_assets.py
python3 src/tools/bundle_docs.py --check
bash harness/docs_gate.sh
```

Every S4G sabotage arm writes through `os.replace()` into a throwaway copy under a temp directory; the authoritative receipts under `harness/vendor/transfer_synthesis/` are never the victim, and the gate asserts their digests are byte-identical before and after.

## What this page does not claim

* `12` downgrades and `7` label contradictions mean the source narrative was wrong in specific, enumerable ways. This ledger is the corrected statement, not a defence of the old one.
* `13` and `22` verified families count ledger rows whose paired mutant fired; they are not evidence that the underlying science is correct.
* `2` hypotheses are graded under two registry families, so `29` hypotheses cover `27` distinct mechanisms.
* The `cal_test` ceiling question stays open: the CI contains the ceiling, so from `141` rows neither passing nor failing it is established.
* `3` radii, `528` pairs, `2,036` labelled rows: the matched test is a balance check on the population the source audit already labelled, not an independent survey.

## Source audits

* Radio leg: [ASKAP RACS-low2 Stokes V governance ledger](../engineering/askap-racs-low2-stokesv-governance.html) &middot; [plain English](../plain-english/askap-racs-low2-stokesv-governance.html)
* Optical leg: [TESS TOI x Gaia DR4 governance ledger](../engineering/tess-toi-gaia-dr4-governance.html) &middot; [plain English](../plain-english/tess-toi-gaia-dr4-governance.html)
* Module receipts: `harness/vendor/transfer_synthesis/` (`6` digested above), guarded at run time by `src/tools/receipt_immutability_guard.py`.
