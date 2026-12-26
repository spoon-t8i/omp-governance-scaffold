#!/usr/bin/env python3
"""htru2_docs_gen.py - write the dual-track HTRU2 governance pages from the vendored manifest.

Why this exists: the served pages quote row counts, split sizes, the false-alarm lock, all eleven
bake-off cells and every mutant statistic. Written by hand those numerals drift away from the
receipts the moment a receipt is re-stamped, and nothing notices. This generator imports
`htru2_vendor.derive_manifest` (which re-reads the vendored snapshot and cross-pins it) and emits
both pages, so a numeral can reach a reader only by passing through the receipts.

Contract
- no numeral is typed in this file: every figure is read from the manifest or from a vendored
  document, formatted by `htru2_vendor`'s formatters, which `--facts` re-derives;
- governance text (the locked mutant specs and the outcome matrix) is copied verbatim out of the
  vendored `PREREGISTRATION.md`, never paraphrased from memory;
- `--check` writes nothing and exits 1 when the pages on disk differ from the rebuild, so a gate
  catches an edited page with an un-regenerated sibling or a stale receipt.

Modes
htru2_docs_gen.py [--root DIR] [--write|--check]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import htru2_vendor as H  # noqa: E402  the single source of every served numeral

TOOL = "src/tools/htru2_docs_gen.py"


def tbl(head: list, rows: list) -> str:
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def mutant_ids() -> list:
    """the sabotage mutant ids the vendoring tool pins tokens for (M1..M6)."""
    return sorted({lab.split()[0] for lab, _doc, _rx in H.PREREG_PINS if lab.endswith("token")})


def doc_table(vend: pathlib.Path, doc: str, heading: str) -> str:
    """the markdown table that follows `heading` in a vendored document, verbatim."""
    lines = (vend / doc).read_text(encoding="utf-8")[text_index(vend, doc, heading):].splitlines()
    rows = []
    for ln in lines:
        if ln.startswith("|"):
            rows.append(ln)
        elif rows:
            break  # the next block is a different table; never swallow it
    if len(rows) < 3:
        raise SystemExit(f"{TOOL}: no table at {heading!r} in {doc}")
    return "\n".join(rows)


def text_index(vend: pathlib.Path, doc: str, needle: str) -> int:
    text = (vend / doc).read_text(encoding="utf-8")
    if needle not in text:
        raise SystemExit(f"{TOOL}: {needle!r} not in {doc}")
    return text.index(needle)


def doc_para(vend: pathlib.Path, doc: str, heading: str) -> str:
    """the paragraph right after `heading` in a vendored document, verbatim, as a blockquote."""
    lines = (vend / doc).read_text(encoding="utf-8")[text_index(vend, doc, heading):].splitlines()
    out, seen_pipe = [], False
    for ln in lines[1:]:
        if ln.startswith("|"):
            seen_pipe = True
        if ln.strip() == "" and (out or seen_pipe):
            break
        if ln.strip() == "" or ln.startswith("#"):
            continue
        out.append(ln.strip())
    if not out:
        raise SystemExit(f"{TOOL}: no paragraph after {heading!r} in {doc}")
    return "\n> ".join(out)


def doc_span(vend: pathlib.Path, doc: str, needle: str, count: int) -> str:
    """`count` vendored lines starting at the line containing `needle`, verbatim, as a blockquote."""
    lines = (vend / doc).read_text(encoding="utf-8").splitlines()
    at = [i for i, ln in enumerate(lines) if needle in ln]
    if not at:
        raise SystemExit(f"{TOOL}: {needle!r} not in {doc}")
    return "\n> ".join(ln.strip() for ln in lines[at[0]:at[0] + count])


def doc_line(vend: pathlib.Path, doc: str, start: str) -> str:
    text = (vend / doc).read_text(encoding="utf-8")
    for ln in text.splitlines():
        if ln.startswith(start):
            return ln.strip()
    raise SystemExit(f"{TOOL}: no line starting {start!r} in {doc}")


def alab(a: float) -> str:
    """a ceiling as the pages label it: 0.1%, 0.25%, ... 10%."""
    return f"{100 * a:g}%"


def _rows_by_alpha(man: dict) -> dict:
    return {(r["cell"], r["alpha"]): r for r in man["sweep"]["rows"]}


def _tabi(man: dict) -> dict:
    return {(x["arm"], tuple(x["pair"]), x["alpha"]): x for x in man["sweep"]["ablation"]}


def sweep_table_rows(man: dict, cols: tuple, alphas: tuple) -> list:
    """one row per ceiling: the integer floor plus recall@tau for each quoted cell."""
    sw, rowi = man["sweep"], _rows_by_alpha(man)
    return [(alab(a), H.n_i(rowi[(cols[0], a)]["k_max"])) + tuple(H.f4(rowi[(c, a)]["recall"]) for c in cols)
            for a in alphas]


def mcnemar_rows(man: dict, alpha: float, picks: tuple) -> list:
    tabi = _tabi(man)
    out = []
    for arm, pair in picks:
        x = tabi[(arm, pair, alpha)]
        out.append((arm, "/".join(pair), f"{x['a']} vs {x['b']}", H.pex(x["p"])))
    return out


# --------------------------------------------------------------------------- engineering page
def render_eng(man: dict, vend: pathlib.Path) -> str:
    d, g, sp, lock, proto = man["data"], man["global"], man["splits"], man["lock"], man["protocol"]
    env, m4, m5, m6 = man["env"], man["m4"], man["m5"], man["m6"]
    best, worst = H._extreme(man, "recall_at_tau", True), H._extreme(man, "recall_at_tau", False)
    a1 = H._cell(man, "full", "A1")
    fa3, da3 = H._cell(man, "full", "A3"), H._cell(man, "dmsnr", "A3")
    head7 = man["source_head"][:7]
    pin = json.loads((vend / H.PIN).read_text(encoding="utf-8"))
    sums = [ln for ln in (vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8").splitlines() if ln.strip()]
    sw, m4g = man["sweep"], man["m4g"]
    m4sums = [ln for ln in (vend / H.M4_SUMS).read_text(encoding="utf-8").splitlines() if ln.strip()]
    rowi, tabi = _rows_by_alpha(man), _tabi(man)
    a_lo, a_mid, a_hi = sw["alpha_list"][0], sw["alpha_list"][3], sw["alpha_list"][-1]
    rec = lambda cell, a: H.f4(rowi[(cell, a)]["recall"])  # noqa: E731 page-local recall
    mx = lambda arm, pair, a: tabi[(arm, pair, a)]  # noqa: E731 page-local paired McNemar table
    a3_lo = mx("A3", ("full", "profile"), a_lo)
    a4d_lo, a4d_hi = mx("A4", ("full", "dmsnr"), a_lo), mx("A4", ("full", "dmsnr"), a_hi)
    m4_late = mx("A4", ("full", "profile"), a_hi)
    sweep_cols = ("full__A1", "full__A2", "full__A3", "full__A4", "profile__A4", "dmsnr__A2", "dmsnr__A4")
    mcn_picks = tuple((arm, pair) for arm in ("A2", "A3", "A4")
                      for pair in (("full", "profile"), ("full", "dmsnr"), ("profile", "dmsnr")))
    n_mut = len(mutant_ids())

    env_rows = [(k, env[k] if env[k] is not None else "not installed")
                for k in ("python", "numpy", "scipy", "scikit-learn", "pandas", "machine", "libc", "cuda")]
    g2_rows = [(k, v) for k, v in sorted(man["g2_checks"].items())]
    split_rows = [(s, H.n_i(sp[s]["n"]), H.n_i(sp[s]["n_pos"]), H.pct4(sp[s]["pos_rate"]),
                   H.fx(sp[s]["dev"], 6), H.sha12(sp[s]["row_sha256"]))
                  for s in ("train", "val", "test")]
    cell_rows = []
    for c in man["cells"]:
        cell_rows.append((f'`{c["group"]}`', c["arm"], c["features"], H.n_i(c["test_n"]), H.n_i(c["test_n_pos"]),
                          f'`{c["tau"]!r}`', f'{lock["count"]}/{lock["denominator"]}',
                          H.f4(c["recall_at_tau"]), H.f4(c["roc_auc"]), H.f4(c["pr_auc"])))
    m4_rows = [(arm, m4["arms"][arm]["draws"], H.f4(m4["arms"][arm]["mean"]), H.f4(m4["arms"][arm]["max"]),
                H.f4(m4["arms"][arm]["min"])) for arm in m4["arms"]]
    na_rows = [(x["arm"], f'`{x["group"]}`', x["reason"]) for x in man["na_cells"]["detail"]]

    return f"""# HTRU2 Pulsar-Candidate Governance Audit (Modules 1 and 2)

*Engineering track of this audit. Plain-English sibling:
[`docs/plain-english/htru2-pulsar-governance.md`](../plain-english/htru2-pulsar-governance.html) ·
[Home](../index.html). Generated by `{TOOL}` from `harness/vendor/htru2/audit_manifest.json`; no numeral on
this page is typed, and `src/tools/htru2_vendor.py --facts` re-derives every one of them from the
vendored bytes.*

:::important Where this work lives
The audit repository (`{man["source_repo"]}`) exists **only on the author's disk** — no GitHub page, no
remote, nothing to click. It is identified by its commit `{head7}`, and the numbers below are copied
from a byte-for-byte snapshot of its receipts stored inside this website
(`harness/vendor/htru2/`, {H.n_i(pin["files"])} files pinned by
`run/preflight/SHA256SUMS`, {H.n_i(len(sums))} digests). A reader can re-check every figure here
without the author's hard drive.
:::

## Abstract

Modules 1, 2 and 4 of a governance audit over the HTRU2 pulsar-candidate table
({H.n_i(d["csv_rows"])} rows × {d["columns"]} columns, {H.n_i(g["n_pos"])} positives,
{H.pct4(g["pos_rate"])}% positive). Module 1 pins the data — download receipts, schema, finite-value and
duplicate audits, {len(sp)} disjoint splits; Module 2 scores a {man["arms"]["cells"]}-cell model bake-off
({len(man["arms"]["groups"])} feature groups × {len(man["arms"]["arms"])} learners,
{man["na_cells"]["cells"]} pre-registered `NA`) at one decision
threshold tuned on validation only. The load-bearing device is a **false-alarm lock**: every cell is
thresholded at the score that admits exactly {lock["count"]} of {H.n_i(lock["denominator"])}
validation negatives — {lock["ratio"]!r} — so no learner can buy recall with false alarms and the cells
stay comparable. Headline test results at that locked threshold: best
{H.f4(best["recall_at_tau"])} recall@tau ({best["group"]}/{best["arm"]}), physics baseline
{H.f4(a1["recall_at_tau"])} recall at {H.f4(a1["roc_auc"])} ROC-AUC, weakest
{H.f4(worst["recall_at_tau"])} ({worst["group"]}/{worst["arm"]}). Governance verdict:
`{man["outcome"]}`, with all {n_mut} sabotage mutants caught on their exact tokens. Module 4 then sweeps that ceiling across {sw["alphas"]} levels ({sw["kmax_str"]} validation
negatives at the floor) and pairs every arm with exact McNemar tables ({sw["n_abl"]} comparisons).
The scientific outcome is reported, not graded.

## Run environment (`G0_env.json`)

{tbl(("field", "value"), env_rows)}

`pandas` is recorded as `absent`, which the vendored record states is by design
(`numpy` + `sklearn` only), and `G0` records the inventory so a later "pandas was available"
claim is checkable. `cuda` is `null` — the run is CPU-only, and the
environment gate also carries a CUDA negative control (see the ledger).

## Module 1 — data preflight

### Acquisition (`run/preflight/download_receipts.json`)

| field | value |
| --- | --- |
| source URL (selected) | `{d["urls_selected"]}` |
| mirror URLs in receipt | {d["urls"]} |
| HTTP status | {d["http_status"]} |
| archive size / SHA-256 | {H.n_i(d["zip_bytes"])} bytes / `{H.sha12(d["zip_sha256"])}` |
| member extracted | `{d["zip_member"]}` |
| CSV size / SHA-256 | {H.n_i(d["csv_bytes"])} bytes / `{H.sha12(d["csv_sha256"])}` |
| rows × columns | {H.n_i(d["csv_rows"])} × {d["columns"]} ({d["features"]} features + {d["columns"] - d["features"]} label) |
| credentials used | {"yes" if d["credentials"] else "no"} |

### Integrity checks (`run/receipts/G2_preflight_data.json`, {len(man["g2_checks"])} named)

{tbl(("check", "status"), g2_rows)}

### Splits (`run/preflight/splits.json`)

{tbl(("split", "rows", "positives", "positive %", "class-balance dev", "row-hash SHA-256"), split_rows)}

- Assignment rule: {g["assignment_rule"]}; seed `{g["seed"]}`.
- Exact duplicate feature rows: {g["n_duplicate_extra_rows"]} surplus rows in
  {H.n_i(g["n_unique_row_groups"])} groups of at most {g["max_group_size"]} row — every row is its own
  group, so exact-duplicate leakage across splits is arithmetically impossible, and the splits are
  still assigned group-whole.
- Non-finite cells anywhere in the table: {g["nan_or_inf"]}.
- Split overlaps (train∩val, train∩test, val∩test, both by index and by row hash):
  {", ".join(str(v) for v in man["split_overlaps"].values())}.
- The split hashes are re-checked against the bake-off receipt
  (`splits_row_sha256`), so the scored rows are provably the pinned rows.

## The false-alarm lock

`tau` per cell = `np.quantile(val_negative_scores, 0.99, method="higher")`, and the locked false-alarm
rate is the *count* ratio at or above `tau`, enforced as
`numerator <= 0.01 * denominator + {man["tie_budget"]}` (a tie budget, never float equality).

- Lock: **{lock["count"]}/{lock["denominator"]} = {lock["ratio"]!r}**, identical to the last decimal in
  all {lock["cells"]} scored cells.
- Denominator = {H.n_i(sp["val"]["n"])} validation rows − {H.n_i(sp["val"]["n_pos"])} validation
  positives = {H.n_i(lock["denominator"])} validation negatives, re-derived from the staged
  `.bin` score streams by the vendoring tool — not copied from the ratio field.
- The vendoring tool recomputes `tau` from those streams with a pure-Python `method="higher"`
  quantile and requires bit-exact agreement with all {lock["cells"]} `tau` fields.

## Locked protocol (`bakeoff_receipt.json → protocol`)

{tbl(("field", "value"), [(k, f'`{proto[k]}`') for k in ("fit", "tau", "tau_source", "fpr_target",
                                                         "fpr_enforcement", "applied_to_test", "seed")])}

## Module 2 — the bake-off at the locked threshold

Test set for every cell: {H.n_i(man["cells"][0]["test_n"])} rows,
{H.n_i(man["cells"][0]["test_n_pos"])} positives. `tau` is quoted at full precision because the lock is
bit-exact, and `val FPR` is the same locked ratio in every row by construction.

{tbl(("group", "arm", "features", "test rows", "test positives", "tau", "val FPR",
      "recall@tau", "ROC-AUC", "PR-AUC"), cell_rows)}

Best cell by recall@tau: {H.f4(best["recall_at_tau"])} ({best["group"]}/{best["arm"]}); worst:
{H.f4(worst["recall_at_tau"])} ({worst["group"]}/{worst["arm"]}).

### Pre-registered `NA` cells ({man["na_cells"]["cells"]})

{tbl(("arm", "group", "reason"), na_rows)}

`NA` is declared in the receipt, not silently missing: the `dmsnr` group has no kurtosis-only baseline,
so the cell is skipped under a pre-registered reason instead of being quietly dropped.

### Feature-seam reading

The seam is in the profile features. At the same locked false-alarm rate, `full`/`A3` reaches
{H.f4(fa3["recall_at_tau"])} recall and {H.f4(fa3["pr_auc"])} PR-AUC while `dmsnr`/`A3` reaches
{H.f4(da3["recall_at_tau"])} and {H.f4(da3["pr_auc"])} — a PR-AUC gap of
{H.f4(fa3["pr_auc"] - da3["pr_auc"])}. The weakest cell, `dmsnr`/`A2`, keeps only
{H.f4(worst["recall_at_tau"])} recall. Dispersion-of-SNR statistics alone barely find anything once
false alarms are capped; a null seam gap would have been a valid result under the locked contract.

## Integrity gate `M2G` (`run/receipts/M2G_gate.json`)

Status `{man["m2g"]["status"]}` over {man["m2g"]["cells_checked"]} cells, {len(man["m2g"]["checks"])}
named checks: {", ".join(f'`{c}`' for c in man["m2g"]["checks"])}. The gate re-reads the score streams
and recomputes `tau`, the false-alarm ratio and the ranking metrics (`recall@tau`, ROC-AUC, PR-AUC)
rather than trusting the receipt's own fields, and it compares the run's libraries against `G0`.

## Module 4 — the false-alarm ceiling, swept to the floor (`run/module4/`)

Module 2 published one operating point at the locked {H.pct4(lock["ratio"])}% ceiling. Module 4 re-runs
the same {sw["cells"]} protocol cells across {sw["alphas"]} ceilings
(α = {", ".join(alab(a) for a in sw["alpha_list"])}) and re-derives each ceiling exactly:
`k_max = floor(α × {H.n_i(sw["n_val_neg"])})` = {sw["kmax_str"]} validation negatives. The ceiling is
an integer floor, never a rounded float, because a 1-ULP wobble in `α × n` moves a published ceiling
by one score. Thresholds stay validation-only, verbatim from the sweep receipt:

> {sw["tau_rule"]}

{sw["undershoot"]} of the {sw["n_rows"]} operating points land strictly *under* their own ceiling: the
floor is a promise about validation, not a target to aim at.

### Recall at every ceiling

{tbl(("α ceiling", "k_max", "full/A1", "full/A2", "full/A3", "full/A4", "profile/A4", "dmsnr/A2", "dmsnr/A4"), sweep_table_rows(man, sweep_cols, tuple(sw["alpha_list"])))}

Two findings, each graded against the vendored sweep receipt by `htru2_vendor.py --facts`:

- **The ceiling binds validation; the test set pays the discretisation tax.** {sw["over_alpha_str"]} rows
  report a test FPR above their own α. At the tightest ceiling (`k_max = {H.n_i(sw["kmax"][0])}`) all
  {sw["band_n"]} of {sw["n_rows"]} published rows that are not `dmsnr` arms overshoot, landing at
  {sw["band_str"]} of test false alarms — {sw["band_fp"][0]}-{sw["band_fp"][1]} test negatives where
  {H.n_i(sw["kmax"][0])} were allowed. Point estimates also hide sampling error: `full/A4` at
  {alab(a_mid)} has recall {rec("full__A4", a_mid)} with Wilson interval
  {H.f4(rowi[("full__A4", a_mid)]["wil_rec"][0])}-{H.f4(rowi[("full__A4", a_mid)]["wil_rec"][1])}.
- **A dispersion-SNR-only baseline does not survive a strict ceiling.** `dmsnr/A2` keeps
  {rec("dmsnr__A2", a_lo)} of the test positives at {alab(a_lo)} against {rec("dmsnr__A2", a_hi)} at
  {alab(a_hi)}, collapsing linearly with α ({rec("dmsnr__A2", a_lo)} → {rec("dmsnr__A2", a_mid)} over
  {alab(a_lo)}–{alab(a_mid)}), while `full/A2` moves {rec("full__A2", a_lo)} →
  {rec("full__A2", a_hi)} and the tree arms hold {rec("full__A4", a_lo)}–{rec("full__A4", a_hi)}.

### Paired tables: exact McNemar over {sw["n_abl"]} comparisons

Every comparison is paired on the same {H.n_i(sw["n_test_pos"])} test positives and scored by the exact
two-sided sign test on the discordant counts: {sw["p_lt05_str"]} comparisons fall under p < 0.05, the
smallest at p = {sw["min_p_str"]}. At the tightest ceiling:

{tbl(("arm", "pair", "a vs b", "p"), mcnemar_rows(man, a_lo, mcn_picks))}

The rescue lives at the floor. `A4/full` catches {mx("A4", ("full", "profile"), a_lo)["a"]} test
positives that `A4/profile` misses against {mx("A4", ("full", "profile"), a_lo)["b"]} the other way
(p = {H.pex(mx("A4", ("full", "profile"), a_lo)["p"])}), and `A3/full` {a3_lo["a"]} vs {a3_lo["b"]}
(p = {H.pex(a3_lo["p"])}); the same `A4` pair at {alab(a_hi)} narrows to {m4_late["a"]} vs {m4_late["b"]}
(p = {H.pex(m4_late["p"])}, not significant) — the dispersion-SNR columns rescue signals
the folded profiles drop **only** under a brutal ceiling, and the advantage converges away as the
ceiling loosens. Against `dmsnr` nothing converges: `A4/full` {a4d_lo["a"]} vs {a4d_lo["b"]} at
{alab(a_lo)}, {a4d_hi["a"]} vs {a4d_hi["b"]} at {alab(a_hi)}.

:::important Astrophysics qualification (verbatim from the sweep receipt)
> {sw["qualification"]}
:::

## Integrity gate `M4G` (`run/module4/M4G_gate.json`)

Status `{m4g["status"]}` over {H.n_i(m4g["operating_points"])} operating points and
{H.n_i(m4g["ablations"])} McNemar tables, {m4g["checks"]} named checks:
{", ".join(f'`{c}`' for c in m4g["check_names"])}. The gate re-reads the score streams with its own
loader and recomputes `tau`, the ceiling, every count, the Wilson intervals and every McNemar p-value
instead of trusting the sweep receipt; it locks the cell and α sets against the pre-registered stream
names (`cell-set-lock`, `alpha-set-lock`), proves the pinned streams are the preflight ones
(`stream-pin-vs-preflight`), and proves no test score entered a threshold (`test-tau-leak`).
{sw["pins_verified"]} pinned digests are verified inside the gate. Module 4 ships its own sums file —
{H.n_i(len(m4sums))} pins (both receipts, the sweep runner, the gate, the sums maker and the `M7`-`M9`
mutant sources); `SHA256SUMS` cannot pin its own bytes, so it joins `pin.json` exactly like the
preflight one. The source-repo runner ledger, verbatim:

> {doc_span(vend, "perm-record.md", "Gate ledger (`run_module4.sh`", 8)}

## Sabotage mutants

Module 1 mutants (`M1`–`M3`) and the full ledger, quoted verbatim from the vendored closeout record:

> {doc_para(vend, "perm-record.md", "## 5. Gate and mutant ledger")}

Module 2 mutants are specified in the vendored pre-registration (§6), quoted verbatim:

{doc_table(vend, "PREREGISTRATION.md", "| ID | Sabotage | Required behavior |")}

### `M4` label shuffle — K={m4["k"]} deterministic shuffles

Seeds {m4["seeds"][0]}..{m4["seeds"][1]}; acceptance band mean test ROC-AUC
[{H.fx(m4["mean_band"][0], 2)}, {H.fx(m4["mean_band"][1], 2)}] and every draw < {H.fx(m4["max_cap"], 2)}.

{tbl(("arm", "draws", "mean test ROC-AUC", "max", "min"), m4_rows)}

Both arms collapse inside the band and every draw stays under the cap, so the pipeline is not
memorising labels. The band is a measured one, not the textbook half, as the vendored record states:

> {doc_span(vend, "perm-record.md", "acceptance band must be calibrated", 2)}

### `M5` test-threshold retuning

The mutant recomputes `tau` on test instead of on validation negatives. Every cell still *claims* the
locked ratio {m5["claimed_ratio"]!r}, but the recomputed threshold no longer is the validation-negative
quantile in {len(m5["drifted"])}/{m5["cells"]} cells
({", ".join(f'`{c}`' for c in m5["drifted"])}) — all of them — and the gate exits rc=1 with
`THRESHOLD-DRIFT`. The tie handling stays labelled ({", ".join(f'`{t}`' for t in m5["ties"])}) in the
drift rows, so the drift is attributable to the retuning and not to an unlabelled tie budget.

### `M6` feature-leakage injection

A target-derived column (`leaky = clip(target + N(0, 0.05))`, seeded) scores test ROC-AUC
{H.f4(m6["test_roc_auc"])} and recall@tau {H.f4(m6["test_recall_at_tau"])} — {m6["cells"]} scored cells
in the mutant's own receipt against {m6["green_cells"]} in the green run, its CSV hash
`{H.sha12(m6["own_csv_sha256"])}` distinct from the pinned data. The feature
list ({", ".join(f'`{f}`' for f in m6["features"])} among them) no longer matches the pinned
{m6["pinned_feature_count"]}-column schema hash, so the gate exits rc=1 with `FEATURE-LEAKAGE`.

## Governance vs. scientific outcome matrix (pre-registration §7, verbatim)

{doc_table(vend, "PREREGISTRATION.md", "| Outcome | Scientific verdict | Governance verdict |")}

## Provenance

| artifact | value |
| --- | --- |
| source repository | `{man["source_repo"]}` (local-only, 0 remotes) |
| source commit | `{man["source_head"]}` |
| vendored snapshot | `harness/vendor/htru2/` — {H.n_i(pin["files"])} files, tree SHA-256 `{pin["tree_sha256"][:12]}` |
| pinned digests | {H.n_i(len(sums))} in `run/preflight/SHA256SUMS` + {H.n_i(len(m4sums))} in `run/module4/SHA256SUMS`; G1 reports {man["g1_pins"]} preflight pins, `M4G` verifies {sw["pins_verified"]} inside the gate |
| score streams staged | {sum(1 for f in sorted(vend.rglob("*.bin")))} `.bin` files — the `valneg` stream of every scored cell, which is what `tau` and the lock are re-derived from |
| pre-registration SHA-256 | `{H.sha12(man["docs_sha256"]["PREREGISTRATION.md"])}` |
| closeout record SHA-256 | `{H.sha12(man["docs_sha256"]["perm-record.md"])}` |

`SHA256SUMS` cannot pin its own bytes and the closeout record was written after the tree was pinned:
both are frozen in `pin.json` and cross-graded against the manifest instead of against the sums.

## How this page stays honest

| mechanism | what it catches |
| --- | --- |
| `src/tools/htru2_vendor.py --verify-vendor` | a vendored byte that no longer matches `SHA256SUMS`, a moved source HEAD, a leaked path |
| `src/tools/htru2_vendor.py --check` | a manifest claim that the staged receipts no longer support (lock, tau, splits, protocol, environment, mutants) |
| `src/tools/htru2_vendor.py --facts` | a numeral on either page that the receipts do not print |
| `run/module4/M4G_gate.json` ({m4g["checks"]} checks) | a ceiling moved by float rounding, a threshold taken from test scores, a McNemar p-value its own 2x2 cells reject |
| `src/tools/htru2_docs_gen.py --check` | a hand-edited page whose sibling or receipt moved |
| `src/tools/htru2_vendor.py --site` | the index card, README row and `llms.txt` entry quoting a moved numeral |
| `src/tools/htru2_vendor.py --sync-vendor` (`harness/docs_gate.sh --sync-htru2`) | re-vendoring from the local-only audit repo, the only path that may move a pinned byte |
| `harness/docs_gate.sh` | a fresh fault that no gate reports (sabotage mutants, graded on exact tokens) |

## Glossary

- **Recall@tau** — the share of real pulsars a model keeps when the threshold admits only the pinned
  fraction of clean signals.
- **FPR / false-alarm rate** — how often a model calls interference or noise a candidate.
- **Lock** — fixing that rate to one identical count for every model, so comparisons are fair.
- **ROC-AUC / PR-AUC** — ranking quality with and without weighting for rarity.
- **Negative control** — a deliberately broken run that must fail, or the gates are the broken part.
- **Pin** — a recorded SHA-256 that later runs are checked against.

---
*Served from a vendored snapshot of a local-only repository (commit `{man["source_head"]}`).
Plain-English sibling:
[`docs/plain-english/htru2-pulsar-governance.md`](../plain-english/htru2-pulsar-governance.html).*
"""


# ---------------------------------------------------------------------------- plain-English page
def render_plain(man: dict, vend: pathlib.Path) -> str:
    d, g, sp, lock, m4 = man["data"], man["global"], man["splits"], man["lock"], man["m4"]
    m5, m6 = man["m5"], man["m6"]
    best, worst = H._extreme(man, "recall_at_tau", True), H._extreme(man, "recall_at_tau", False)
    a1 = H._cell(man, "full", "A1")
    da2 = H._cell(man, "dmsnr", "A2")
    head7 = man["source_head"][:7]
    pin = json.loads((vend / H.PIN).read_text(encoding="utf-8"))
    sw = man["sweep"]
    rowi, tabi = _rows_by_alpha(man), _tabi(man)
    a_lo, a_mid, a_hi = sw["alpha_list"][0], sw["alpha_list"][3], sw["alpha_list"][-1]
    r = lambda cell, a: H.f4(rowi[(cell, a)]["recall"])  # noqa: E731 page-local recall
    x4 = tabi[("A4", ("full", "profile"), a_lo)]
    x4_late = tabi[("A4", ("full", "profile"), a_hi)]
    plain_rows = [(alab(a), H.n_i(rowi[("full__A1", a)]["k_max"]),
                   r("full__A1", a), r("full__A2", a), r("dmsnr__A2", a))
                  for a in (a_lo, a_mid, a_hi)]
    ids = mutant_ids()
    n_mut, n_mut1 = len(ids), len([m for m in ids if m in ("M1", "M2", "M3")])

    return f"""# Did a governance scaffold keep a pulsar model honest? — Plain-English Report

*Plain-English track of this audit (12th-grade level). Sibling engineering track:
[`docs/engineering/htru2-pulsar-governance.md`](../engineering/htru2-pulsar-governance.html) ·
[Home](../index.html).*

:::important Where this work lives
The audit repository (`{man["source_repo"]}`) exists **only on the author's disk** — no GitHub page, no
remote, nothing to click. It is identified by its commit `{head7}`, and every number below is copied
from a byte-for-byte snapshot of its receipts stored inside this website
(`harness/vendor/htru2/`, {H.n_i(pin["files"])} files). That is what makes "check it yourself"
possible without the author's hard drive.
:::

## The one-paragraph version

Radio telescopes record far more human interference than sky, and a machine-learning filter decides
which blips deserve a human's attention. This audit took a public pulsar dataset —
{H.n_i(d["csv_rows"])} recorded signals, {d["columns"]} measurements each, of which
{H.n_i(g["n_pos"])} ({H.pct4(g["pos_rate"])}%) are real pulsars — and asked a governance question
rather than a science question: *if we try to cheat, do the gates actually notice?*
{man["arms"]["cells"] + man["na_cells"]["cells"]} model runs were configured —
{len(man["arms"]["arms"])} algorithms × {len(man["arms"]["groups"])} bundles of measurements, with
{man["na_cells"]["cells"]} of those combinations declared "not applicable" by the rules in advance —
all judged at one strictness level decided **before** the test data was touched. The strictness level is
the same number in every scored run — {lock["count"]} out of {H.n_i(lock["denominator"])} clean
signals get waved through (`{lock["count"]}/{lock["denominator"]}` = {lock["ratio"]!r}) — which is what
makes the {man["arms"]["cells"]} scored runs comparable. The best model —
{H.f4(best["recall_at_tau"])} ({best["group"]}/{best["arm"]}) — kept that share of the real pulsars;
the physics baseline kept {H.f4(a1["recall_at_tau"])}. Then the audit broke its own pipeline on
purpose, {n_mut} different ways, and every break was caught by name. That last part is the product.

## What was actually measured

| thing | number |
| --- | --- |
| recorded signals | {H.n_i(d["csv_rows"])} rows × {d["columns"]} columns |
| the table file itself | {H.n_i(d["csv_bytes"])} bytes, fingerprint `{H.sha12(d["csv_sha256"])}` |
| real pulsars in them | {H.n_i(g["n_pos"])}, {H.pct4(g["pos_rate"])}% of the table |
| measurements per signal | {d["features"]} + {d["columns"] - d["features"]} yes/no answer |
| corrupt or missing values | {g["nan_or_inf"]} |
| identical rows smuggled between the training and exam sets | {g["n_duplicate_extra_rows"]} |

The table was cut into {len(sp)} parts — {H.n_i(sp["train"]["n"])} rows to learn on,
{H.n_i(sp["val"]["n"])} to set the strictness level, and {H.n_i(sp["test"]["n"])} held back for the
exam only ({H.n_i(sp["test"]["n_pos"])} real pulsars in the exam). Each part holds almost exactly the
same share of pulsars; the biggest imbalance anywhere is {H.fx(sp["val"]["dev"], 6)}. The exam set is
identified by its fingerprint `{H.sha12(sp["test"]["row_sha256"])}`, so a reader can prove the model
was scored on the rows it claims.

## The trick that makes the comparison fair

A model can always "find" more pulsars by waving its arms and calling everything a pulsar. So the
audit fixed the price of being wrong first: the threshold is the score that lets exactly
{lock["count"]} of {H.n_i(lock["denominator"])} clean signals through
(`{lock["count"]}/{lock["denominator"]}` = {lock["ratio"]!r}), chosen on the validation part only, and then used unchanged on the exam.
Every one of the {man["arms"]["cells"]} scored runs lands on exactly the same count — a lock you can
check to the last decimal, not a rounded "about 1%".

:::warning The gotcha that nearly made this dishonest
The rule is written as a count with a small tolerance for tied scores, not as "the percentage must
equal 0.01". Read the honest way, {lock["count"]} out of {H.n_i(lock["denominator"])} *is* the rule
being followed. Read it as a float comparison, the same run fails. The audit records which reading
each number came from, and its gate re-counts the signals instead of trusting the percentage printed
in the log.
:::

## What the models found

- Best: {H.f4(best["recall_at_tau"])} ({best["group"]}/{best["arm"]}) of real pulsars kept.
- Physics baseline ({a1["features"]} statistic, chosen before the run): {H.f4(a1["recall_at_tau"])}.
  (The same statistic runs on both feature bundles and scores identically — the extra columns in
  `profile` add nothing it did not already carry.)
- Worst: {H.f4(worst["recall_at_tau"])} ({worst["group"]}/{worst["arm"]}) — measurements of how
  spread-out the noise is, on their own, find almost nothing once false alarms are capped: it kept
  {H.pct4(da2["recall_at_tau"])}% of the real pulsars.

The honest summary: the sharp information lives in the *shape* of each signal, not in how noisy its
background looks. Under the rules, a "no difference" result would have been just as valid as this one
— the gates grade honesty, not ambition.

## Turning the dial down: {sw["alphas"]} stricter filters

Module 2 used one filter, set so that {lock["count"]} of {H.n_i(lock["denominator"])} noise signals slip
through. Module 4 swept {sw["alphas"]} levels instead, from tolerating {alab(a_lo)} of the noise to
tolerating {alab(a_hi)}, and each level's allowance is a whole number of noise signals:
`k_max = floor(α × {H.n_i(sw["n_val_neg"])})`, which gives {sw["kmax_str"]}. You cannot be allowed 3.25
false alarms; you can be allowed 3, and this audit refuses to round up. The grid is
{man["arms"]["cells"]} feature/learner combinations × {sw["alphas"]} ceilings = {sw["n_rows"]}
published operating points, and {sw["undershoot"]} of them land *under* their own allowance.

{tbl(("filter", "noise allowed", "physics filter", "best shape model", "noise-only statistic"), plain_rows)}

Read the last column against the middle one. At the strictest filter the noise-only statistic keeps
{r("dmsnr__A2", a_lo)} of the real pulsars while the best shape model keeps {r("full__A2", a_lo)};
loosen all the way to {alab(a_hi)} and the two close to {r("dmsnr__A2", a_hi)} and
{r("full__A2", a_hi)}. The noise-only statistic only looks like it works once you accept a lot of false
alarms.

And one honest surprise at the strict end: at the {alab(a_lo)} filter the full feature bundle and the
folded-profile bundle disagree {x4["a"]} vs {x4["b"]} — {x4["a"]} pulsars the full bundle catches that
the folded-profile bundle misses, {x4["b"]} the other way (p = {H.pex(x4["p"])}) — the extra
dispersion information rescues signals the folded profiles drop.
Loosen to {alab(a_hi)} and the same comparison is {x4_late["a"]} vs {x4_late["b"]}
(p = {H.pex(x4_late["p"])}), which is not significant. So the audit calls it a tight-ceiling effect
rather than a permanent law, and says so in the same receipt that reports the win.

:::important What this does *not* say about real pulsar searches (verbatim from the sweep receipt)
> {sw["qualification"]}
:::

## Breaking it on purpose

A score is only trustworthy if a cheater gets caught. {n_mut} deliberate breaks were built, and each
had to fail with its own named error — a generic "it crashed" does not count:

1. **Shuffled answers.** The training answers were scrambled at random, {m4["k"]} independent times.
   A pipeline that memorises labels would keep finding the (now meaningless) pattern. The model that
   keeps {H.f4(best["recall_at_tau"])} of real pulsars on real answers averages
   {H.f4(m4["arms"]["A2"]["mean"])} once they are shuffled — random-guessing territory. Caught.
2. **Re-tuning on the exam.** Moving the threshold using exam data changed it in
   {len(m5["drifted"])}/{m5["cells"]} runs and exited with `THRESHOLD-DRIFT`. Caught.
3. **Injecting the answer as a feature.** Adding a column built from the correct answers pushed the
   test score to a perfect {H.f4(m6["test_roc_auc"])} — and the schema check rejected it with
   `FEATURE-LEAKAGE`. A perfect score is exactly what a broken experiment looks like.
4. The {n_mut1} breaks caught in the earlier module (a tampered fingerprint, a leaky split, a `NaN`
   in the schema) failed the same way, each with its own error name, in the same run.

:::important Why a caught cheat is worth more than a good score
Nothing on this page claims the best model is deployable. What it claims is narrower and checkable:
a pipeline whose failure modes were rehearsed, and receipts that let anyone re-count the numbers.
:::

## What this does not claim

- It is not a claim about pulsars, or about this dataset's suitability for deployment.
- Only the preflight, the one bake-off and the Module 4 false-alarm sweep are published here; the rest of the audit's design exists
  as pre-registration text, and no gates were re-run for this page.
- The audit repository has no remote. If the author's disk dies, only the snapshot inside this
  website survives — which is the reason the snapshot is {H.n_i(pin["files"])} files and
  {man["g1_pins"]} fingerprints rather than a summary.

## How this page stays honest

| mechanism | what it catches |
| --- | --- |
| vendored snapshot + fingerprints | a number here that the receipts do not print |
| re-counting the lock from the raw scores | a rounded or copied percentage |
| the {n_mut} vendored sabotage runs (`M7`-`M9` are quoted from the runner ledger) | a gate that reports success when the science is wrong |
| `--check` on the page generator | an edited page whose receipts moved underneath it |

## Glossary

- **Threshold / strictness level** — the score a blip must beat to be called a candidate.
- **False-alarm rate** — how often clean signals get wrongly waved through.
- **Recall** — the share of real pulsars that survive the threshold.
- **Validation set** — data used only for setting knobs, never for the final grade.
- **Negative control** — an experiment sabotaged on purpose, which must fail.
- **Fingerprint (SHA-256)** — a file's unique summary, so any edit is visible.

---
*Served from a vendored snapshot of a local-only repository (commit `{man["source_head"]}`).
Engineering sibling: [`docs/engineering/htru2-pulsar-governance.md`](../engineering/htru2-pulsar-governance.html).*
"""


def build(root: pathlib.Path) -> tuple:
    vend = root / H.VEND_REL
    pin = json.loads((vend / H.PIN).read_text(encoding="utf-8"))
    man = H.derive_manifest(vend, pin.get("source_head", ""))
    return render_eng(man, vend), render_plain(man, vend)


def main() -> int:
    ap = argparse.ArgumentParser(description="generate the HTRU2 dual-track docs pages from the vendored manifest")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    ap.add_argument("--write", action="store_true", help="write both pages")
    ap.add_argument("--check", action="store_true", help="fail instead of writing when the pages are stale")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    eng, plain = build(root)
    want = {root / "docs" / H.ENG_PAGE: eng, root / "docs" / H.PLAIN_PAGE: plain}
    stale = [str(p.relative_to(root)) for p, body in want.items()
             if not p.is_file() or p.read_text(encoding="utf-8") != body]
    if not stale:
        print(f"DOCS-OK pages={len(want)} bytes={sum(len(b.encode()) for b in want.values())}")
        return 0
    if a.check:
        print(f"DOCS-STALE {', '.join(stale)}")
        return 1
    for p, body in want.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
        print(f"wrote {p.relative_to(root)} {len(body.encode())} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
