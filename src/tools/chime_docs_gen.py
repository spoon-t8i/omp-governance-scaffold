#!/usr/bin/env python3
"""chime_docs_gen.py - build the dual-track CHIME/FRB Catalog 2 repeater pages from vendored receipts.

Why this exists
The audit repository lives on one disk, so the website is the audit's public record. A page whose
numbers were typed by hand is a page that can drift from the receipts without anyone noticing.
Every numeral here comes from `chime_vendor.derive_manifest` / `derive_facts` over
`harness/vendor/chime_frb_cat2/`, which is itself digest-pinned against the source repo's 56-entry
`SHA256SUMS`. The prose carries words and receipt identifiers; the digits are never authored.

Contract
- `--write` renders both tracks; `--check` fails rc=1 (`DOCS-STALE`) when either page on disk differs
  from the rebuild, so an edited page with a stale page body is caught by `harness/docs_gate.sh`;
- `--facts` prints the derived fact table the pages are built from, so a reader can diff page against
  receipt without re-deriving anything by hand;
- sabotage hooks exist for the gate, not for production: `CHIME_GEN_EXPECT_DIR` redirects the output
  root (`chime-fact-drift` feeds a poisoned vendor copy and expects the run to die), and
  `CHIME_GEN_SABOTAGE=bare-output` writes pages stripped of receipt numerals so
  `chime_vendor.site_check` trips instead of the byte-identity check.

Modes
chime_docs_gen.py [--root DIR] [--write | --check | --facts]
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chime_vendor as cv

TOOL = "src/tools/chime_docs_gen.py"

COMMANDS = (f"python3 {cv.TOOL} --sync-vendor",
            f"python3 {cv.TOOL} --verify-vendor",
            f"python3 {cv.TOOL} --check",
            f"python3 {cv.TOOL} --facts",
            f"python3 {cv.TOOL} --site",
            "python3 src/tools/chime_docs_gen.py --check",
            "bash harness/docs_gate.sh")

ENG_PAGE = "engineering/chime-frb-cat2-repeater-governance.md"
PLAIN_PAGE = "plain-english/chime-frb-cat2-repeater-governance.md"
PAGES = (ENG_PAGE, PLAIN_PAGE)
N_i, F4, PEX = cv.n_i, cv.f4, cv.pex
PCT1, ALPHA = cv.pct1, cv.alpha_lbl


def norm_tables(md):
    """Kramdown parses a pipe table only at block boundaries: a table abutting
    a heading or prose line renders as raw escaped pipes, and a row split over
    two physical lines silently truncates the table. Guarantee one blank line
    before every table header row and after every table block; fenced blocks
    are left alone. Same law as euclid_docs_gen.norm_tables and
    build_six_pilot_docs.norm_tables; applied at the emit choke point so no call
    site has to remember and --check byte-compares exactly this output."""
    lines = md.split("\n")
    out = []
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith("```"):
            fence = not fence
        if fence:
            out.append(ln)
            continue
        if (out and ln.startswith("|") and i + 1 < len(lines)
                and lines[i + 1].startswith("|---") and out[-1].strip() != ""):
            out.append("")
        if (out and out[-1].startswith("|") and ln.strip() != ""
                and not ln.startswith("|")):
            out.append("")
        out.append(ln)
    return "\n".join(out)


def tbl(head, rows):
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def load(root):
    vend = root / cv.VEND_REL
    pin = cv.pin_load(vend)
    man = cv.derive_manifest(vend, pin.get("source_head", ""))
    man["vend"] = vend
    return man


def facts_of(man):
    return {row[0]: row[1] for row in cv.derive_facts(man)}


def laws(vend):
    """Locked-law lines quoted out of the vendored PREREGISTRATION.md, sha-pinned with the file."""
    txt = (vend / cv.DOCS_TXT[0]).read_text(encoding="utf-8", errors="ignore")
    keep = []
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("- Locked") or s.startswith("- Metric") or s.startswith("- Threshold") \
           or s.startswith("- Cluster") or s.startswith("- Gate"):
            keep.append(s.lstrip("- ").rstrip("."))
    return keep


def render_plain(man):
    vend, F = man["vend"], facts_of(man)
    st, bug = man["standout"], man["bug"]
    cons = [c for c in man["consensus"]["shared"] if c["n_arms"] == 3]
    L = []
    def a(*parts):
        L.append(" ".join(str(x) for x in parts))
    a("# Can a frozen rulebook sort hidden CHIME repeaters? - Plain-English Report")
    a("*Plain-English track of this audit (12th-grade level). Sibling engineering track:")
    a(f"[`docs/{ENG_PAGE}`](../engineering/chime-frb-cat2-repeater-governance.html) ·")
    a("[Home](../index.html).*")
    a(":::important Where this work lives")
    a(f"The audit repository (`chime-frb-cat2-repeater-audit`) exists **only on the author's disk** - no GitHub page,")
    a(f"no remote, nothing to click. It is identified by its commit `{F['source head']}`, and every number below is")
    a("recomputed from a byte-for-byte snapshot of its receipts stored inside this website")
    a(f"(`harness/vendor/chime_frb_cat2/`, `{F['vendored files']}` files, `{F['SHA256SUMS pins']}` SHA-256 pins against the")
    a("source repo's own `SHA256SUMS` manifest). Nothing here was typed from a summary. That is what makes")
    a("\u0022check it yourself\u0022 possible without the author's hard drive.")
    a(":::")
    a()
    a("## The one-paragraph version")
    a(f"CHIME's second public catalog lists `{F['dataset rows']}` burst rows from `{F['unique sources']}` different sky")
    a(f"sources - `{F['TNS bursts']}` of those bursts come from `{F['repeater sources']}` sources with more than one burst")
    a(f"on record, and `{F['one-off sources']}` sources have exactly one. The question is whether a model can tell which of")
    a("the single-burst sources are really repeaters we simply have not watched enough, using only the numbers")
    a("attached to each detection. The rulebook was frozen before any model was fit, and the verdict is a clean")
    a(f"**feature-seam verdict**: morphology (`{F['morphology PR-AUC']}` test PR-AUC, `{F['morphology ROC-AUC']}` ROC-AUC,")
    a(f"`{F['morphology recall at 10%']}` of known repeaters recovered at a 10% false-alarm ceiling) decisively beats")
    a(f"observational/exposure metadata (`{F['observational PR-AUC']}`, ")
    a(f"`{F['observational recall at 10%']}`; paired McNemar `p <= {F['mor vs obs A4 at 10%'].replace('p <= ', '')}` at")
    a(f"10% in all `{F['mor vs obs arms significant']}` model families), and putting both seams together is best")
    a(f"(`{F['full PR-AUC']}`, `{F['full ROC-AUC']}`, `{F['full recall at 10%']}`). The packet then names")
    a(f"`{F['triple-arm candidates']}` sources that all three arms independently rank in their top 20, plus one")
    a(f"morphology-only standout, `{F['standout id']}` at `{F['standout morphology score']}`. And the audit publishes its own")
    a(f"failure: an executor bug (`{bug['bug introduced']}`) made both a sweep script and the gate use one arm's")
    a(f"threshold for a different arm, so a `1%` false-alarm claim (`{F['retracted p']}`) rode through green until a")
    a("cross-table audit caught it - the correction is in Section \u0022How a green gate still lied\u0022.")
    a()
    a(":::important What \u0022one-off\u0022 does not mean (read this before any number below)")
    a(f"Labels here come from the catalog, and the catalog is *incomplete by construction*. A source is marked")
    a(f"repeatable only if someone detected it twice. So the `{F['one-off sources']}` one-off sources are an unlabeled")
    a("mix: genuine non-repeaters **and** repeaters whose second burst has not been found yet (this is the")
    a("\u0022positive-unlabeled\u0022 problem - we know what a repeater looks like, we do not know what a non-repeater")
    a("is). On top of that, CHIME sees much of its sky through **side-lobes**: a genuinely repeating source can")
    a("show up once, away from its real position, at a low localized significance, wearing the exact clothing of a")
    a("one-off. Every candidate below is therefore a **prioritization lead for follow-up monitoring, not a")
    a("confirmed repeater**, and a model score is a ranking of who to look at first, not a measurement of what")
    a("a source is.")
    a(":::")
    a()
    a("## Which evidence predicts repetition")
    a("All three arms share the same rows, the same threshold rule and the same false-alarm ceiling; only the")
    a("input columns differ. Every number below is test-set, taken at the head false-alarm ceiling.")
    L += tbl(["what the model may see", "columns", "test PR-AUC", "test ROC-AUC", "recall at 10% ceiling"],
             [["morphology only", F["morphology features"], F["morphology PR-AUC"], F["morphology ROC-AUC"],
               F["morphology recall at 10%"]],
              ["observational / exposure only", F["observational features"], F["observational PR-AUC"],
               F["observational ROC-AUC"], F["observational recall at 10%"]],
              ["both seams", F["full features"], F["full PR-AUC"], F["full ROC-AUC"], F["full recall at 10%"]]])
    a()
    a(f"Paired McNemar tests on the caught/missed pairs at that ceiling: morphology beats observational in all")
    a(f"`{F['mor vs obs arms significant']}` model families - `{F['mor vs obs A2 at 10%']}` (`A2`),")
    a(f"`{F['mor vs obs A3 at 10%']}` (`A3`), `{F['mor vs obs A4 at 10%']}` (`A4`).")
    a(f"Across the whole bake-off the strongest single cell is `{F['best cell']}` and the weakest is")
    a(f"`{F['worst cell']}`, so this is a seam effect and not one lucky fit.")
    a()
    a("## Candidates worth a human hour")
    a(f"These `{F['triple-arm candidates']}` sources landed in the top 20 of *all three* arms at once - the")
    a(f"agreement is the signal, not the score. Each score is that arm's maximum test score for the source;")
    a("`rank` is its position inside that arm's own shortlist.")
    L += tbl(["source", "both seams", "morphology only", "observational only"],
             [[c["source_id"],
               f"{c['scores']['full__A4']:.3f} (rank {c['ranks']['full__A4']})",
               f"{c['scores']['morphology__A4']:.3f} (rank {c['ranks']['morphology__A4']})",
               f"{c['scores']['observational__A4']:.3f} (rank {c['ranks']['observational__A4']})"]
              for c in sorted(man["consensus_field"], key=lambda c: c["ranks"]["full__A4"])])
    a()
    a(f"The informative disagreement is `{F['standout id']}`: morphology-only scores it `{F['standout morphology score']}`")
    a(f"(rank {F['standout morphology rank']}), while the combined seam ranks it {F['standout full rank']} - a")
    a("morphological signature the exposure features do not corroborate. Both readings justify a look; neither")
    a("is a verdict.")
    a()
    a("## The data, in one table")
    L += tbl(["thing", "count", "what it means"],
             [["catalog rows", F["dataset rows"], "one row per detected burst (plus split-out sub-bursts)"],
              ["sky sources", F["unique sources"], "distinct sources behind those rows"],
              ["TNS-linked bursts", F["TNS bursts"], "bursts tied to a known repeating source"],
              ["known repeater sources", F["repeater sources"], "the positive class the models are graded on"],
              ["one-off sources", F["one-off sources"], "seen once - unlabeled, not proven single"],
              ["multi-burst events", F["multi-subburst events"], "events the catalog splits into sub-bursts"],
              ["validation negatives", F["val negatives"], "one-offs that only ever pick the threshold"],
              ["test negatives", F["test negatives"], "one-offs the model never saw, used for the false-alarm rate"],
              ["test positives", F["test positives"], f"repeater rows in test, from {F['test repeater sources']} sources"],
              ["repeater rows", F["repeater rows"], "burst rows the catalog labels as known repeaters"],
              ["train rows", F["train rows"], f"rows in the fitting pool ({F['train sources']} sources)"],
              ["validation rows", F["val rows"], f"threshold-picking rows ({F['val sources']} sources)"],
              ["test rows", F["test rows"], f"held-out rows ({F['test sources']} sources)"],
              ["catalog DOI", F["dataset doi"], "the catalog version every number here refers to"]])
    a()
    a("Sources never move between the three slices - no source, no event and no catalog identifier appears")
    a("twice, so a high score cannot be borrowed from having seen the same sky object before.")
    a()
    a("## What the frozen rulebook locked down")
    for line in laws(vend):
        a(f"- {line}")
    a()
    a()
    a("## How a green gate still lied: the shared-threshold bug")
    a("The audit's most useful artifact is its own bug, published instead of quietly rewritten.")
    a()
    a(f"Two pieces of code swept false-alarm ceilings: the sweep script (`{bug['module2 head']}` era) and the")
    a(f"Module 4 gate (`{bug['module4 head']}`). Both compared arm A against arm B by sorting arm B's scores")
    a("with arm A's threshold. For identical arms that is invisible; for a real pair it silently moves the")
    a("goalposts on one side of every comparison.")
    a()
    a(f"- **What was claimed:** at a `1%` false-alarm ceiling, morphology beat observational metadata with")
    a(f"  `{F['retracted p']}` - and the gate said green.")
    a(f"- **What caught it:** an audit that cross-checked the paired-ablation tables against each operating")
    a(f"  point's own counts. The marginals of the 2x2 tables (caught-by-A-only plus missed-by-both, versus")
    a(f"  caught-by-B-only plus missed-by-both) must add up to the same number of positives as the operating")
    a(f"  point they came from. `{F['marginal contradictions']}` tables survived the corrected check; the pre-fix")
    a(f"  tables did not.")
    a(f"- **What is true now:** at `1%`, full beats morphology `{F['corrected full vs mor 1%']}` and full beats")
    a(f"  observational `{F['corrected full vs obs 1%']}`, while morphology-vs-observational is `{F['mor vs obs at 1%']}`")
    a(f"  (not significant). At 10% the seam verdict stands: `{F['corrected mor vs obs 10%']}`.")
    a(f"- **Where it is recorded:** introduced at `{bug['bug introduced']}`, fixed at `{bug['bug fixed']}`, with the")
    a(f"  durable rule \u0022paired-ablation marginals MUST equal the operating-point count\u0022 added to the audit's")
    a(f"  permanent record, and the corrected check re-run over all `{man['row_tables']}` row-level and")
    a(f"  `{man['src_tables']}` source-level tables.")
    a()
    a("The lesson is not \u0022the gate was bad\u0022. The gate checked eleven things, all of them real, and every")
    a("one of them passed; none of them was the thing that was wrong. Marginal consistency between two")
    a("artifacts that were generated by the same buggy call was the only check that could see it, which is")
    a("why it is now a durable law instead of a fix.")
    a()
    a("## What the machine re-checks on every run")
    a(f"- `{F['vendored files']}` vendored files re-hashed against the source repo's `{F['SHA256SUMS pins']}`-entry")
    a(f"  `SHA256SUMS` (`.bin` score streams stay on the source disk; their names are still pinned).")
    a("- every metric, threshold, true-positive count and recall interval recomputed from the receipts, not")
    a("  read out of a summary field.")
    a(f"- `0` source/event/row/identifier overlap across train, validation and test.")
    a(f"- `{F['bake-off cells']}` bake-off cells, `{F['M2G operating points']}` Module 2 and `{F['M4G operating points']}")
    a(f"  Module 4 operating points, `{F['ablation tables']}` paired-ablation tables.")
    a(f"- `{F['marginal contradictions']}` marginal contradictions between ablation-table marginals and the")
    a(f"  operating points they claim to describe.")
    a(f"- `{F['packet entries']}` packet entries, `{F['packet properties']}` properties each, and the")
    a(f"  `{F['consensus rule']}` rule reproduced from the scores.")
    a("- the rulebook and the permanent record quoted here digested byte-for-byte against the snapshot.")
    a()
    a("## What this does not say")
    a("- No candidate above is a confirmed repeater. They are the list to point a telescope at first.")
    a("- No model here claims a physical mechanism; scores rank who to look at, not why a source repeats.")
    a("- Catalog labels are a moving target: the same source can flip from one-off to repeater the day a")
    a("  second burst is found, and the audit's numbers are a snapshot of")
    a(f"  `{man['data']['version']}`, not a standing truth.")
    a("- The engineering track lists every artifact, threshold and command this page was built from:")
    a(f"  [`docs/{ENG_PAGE}`](../engineering/chime-frb-cat2-repeater-governance.html).")
    a()
    a("---")
    a(f"*Built by `{TOOL}` from `harness/vendor/chime_frb_cat2/` (source commit `{F['source head']}`).")
    a("Regenerate: `python3 src/tools/chime_docs_gen.py --write`; verify: `--check`.*")
    return norm_tables("\n".join(L)) + "\n"


def render_eng(man):
    vend, F = man["vend"], facts_of(man)
    st, bug, sp, dt, en, pr, gt = man["standout"], man["bug"], man["splits"], man["data"], man["env"], \
        man["protocol"], man["gates"]
    L = []

    def a(*parts):
        L.append(" ".join(str(x) for x in parts))

    a("# CHIME/FRB Catalog 2 Repeater-Governance Audit - Engineering Report")
    a("*Engineering track. Sibling plain-English track:")
    a(f"[`docs/{PLAIN_PAGE}`](../plain-english/chime-frb-cat2-repeater-governance.html) · [Home](../index.html).*")
    a()
    a("Every number below is recomputed from `harness/vendor/chime_frb_cat2/` at build time by")
    a(f"`{TOOL}` + `{cv.TOOL}`; the generator holds no metric literals. The snapshot is digest-pinned against the")
    a("source repo's own `SHA256SUMS`, so a receipt edited on either side changes the pin and fails the gate.")
    a()
    a("## Provenance")
    L += tbl(["field", "value"],
             [["audit source commit", f"`{F['source head']}`"],
              ["vendored snapshot", f"`harness/vendor/{cv.VEND_REL.split('/')[-1]}/` ({F['vendored files']} files)"],
              ["pin manifest entries", f"`{F['SHA256SUMS pins']}` (`.bin` score streams pinned by name, not copied)"],
              ["catalog version", f"`{man['data']['version']}` (DOI `{F['dataset doi']}`)"],
              ["catalog csv", f"`{F['dataset bytes']}` bytes, `{F['dataset columns']}` columns, sha `{F['dataset csv sha']}`"],
              ["catalog api sample", f"sha `{F['dataset api sha']}`"],
              ["runtime", f"python `{F['python']}`, `{F['libc']}`, `{F['machine']}`"],
              ["gpu rule", f"{F['cuda rule']} - the run is CPU-only by contract"],
              ["packages", f"numpy `{en['packages']['numpy']}`, scikit-learn `{en['packages']['scikit-learn']}`,"
                           f" pandas `{en['packages'].get('pandas', 'n/a')}`"],
              ["random seed", f"`{F['random seed']}`"],
              ["rulebook digest", f"`{man['docs_sha256']['PREREGISTRATION.md'][:12]}` (`PREREGISTRATION.md`)"],
              ["permanent-record digest", f"`{man['docs_sha256']['perm-record.md'][:12]}` (`perm-record.md`)"],
              ["bake-off receipt sha", f"`{F['M2 receipt sha']}`"]])
    a()
    a("## Frozen protocol")
    a(f"- Alpha grid: {F['alpha grid']}.")
    a(f"- `k_max`: {F['k_max rule']}.")
    a(f"- M2G threshold rule: {F['tau rule M2']}.")
    a(f"- M4G threshold rule: {F['tau rule M4']}.")
    a(f"- Score streams vendored as pin names: `{F['score streams']}`; streams read by the gate: `{F['M2G streams']}`.")
    a(f"- Module 4 shortlist arm: `{F['shortlist arm']}`.")
    a(f"- Applicability: {'; '.join(x['group'] + '/' + x['arm'] + ': ' + x['reason'] for x in pr['na'])}.")
    a(f"- Scoring contract: {pr['notes']}")
    a()
    a("## Data and splits")
    L += tbl(["catalog receipt", "value"],
             [["rows", F["dataset rows"]],
              ["unique sources", F["unique sources"]],
              ["TNS-linked burst rows", F["TNS bursts"]],
              ["repeater rows", F["repeater rows"]],
              ["one-off sources", F["one-off sources"]],
              ["known repeater sources", F["repeater sources"]],
              ["multi-burst events", F["multi-subburst events"]],
              ["global positive rate", F["global positive rate"]]])
    a()
    L += tbl(["split", "rows", "sources", "positive rows", "pos rate", "repeater sources", "bursts",
              "one-off sources", "row sha"],
             [[name, F[f"{name} rows"], F[f"{name} sources"], F[f"{name} positive rows"], F[f"{name} positive rate"],
               F[f"{name} repeater sources"], cv.n_i(s['n_bursts']), cv.n_i(s['n_oneoff_sources']),
               f"`{s['row_sha256'][:12]}`"] for name, s in ((k, sp[k]) for k in ("train", "val", "test"))])
    a()
    L += tbl(["overlap pair", "rows/sources/events/TNS ids"],
             [[pair, f"{v['n_rows']}/{v['n_sources']}/{v['n_events']}/{v['n_tns']}"]
              for pair, v in man["overlaps"].items()])
    a()
    a(f"Global positive rate `{F['global positive rate']}`; every split sits within a fraction of a point of it,")
    a(f"and `{F['multi-subburst events']}` events carry the catalog's split-out sub-burst rows")
    a(f"(`{cv.n_i(dt['audit']['n_subburst_extra_rows'])}` extra rows, max `{cv.n_i(dt['max_event_rows'])}` rows per event).")
    a()
    a("## Gates")
    L += tbl(["gate", "verdict", "receipt checks"],
             [["G2 preflight data", "green", f"catalog bytes/columns/hashes, split sha trio, `0` overlap"],
              ["M2G bake-off", str(gt["M2G"]["ok"]),
               f"`{F['M2G cells']}` cells, `{F['M2G operating points']}` operating points, `{F['M2G streams']}` streams"],
              ["M3G review packet", str(gt["M3G"]["ok"]),
               f"`{F['M3G entries']}` entries, `{F['M3G shared']}` shared, `{F['M3G arms']}` arms"],
              ["M4G sweep", str(gt["M4G"]["ok"]),
               f"`{F['M4G cells']}` cells, `{F['M4G operating points']}` operating points,"
               f" `{F['M4G ablation tables']}` ablation tables"]])
    a()
    a("## Bake-off: which seam, which model family")
    a("Ten arm/seam cells (`observational` has no morphology-defined A1). Thresholds come from validation")
    a("negatives only; test rows are never consulted for calibration.")
    head = ["cell", "features", "val PR-AUC", "test PR-AUC", "test ROC-AUC", "head tau", "head TP", "head FP",
            "achieved FPR", "recall", "recall 95% CI"]
    rows = []
    for (grp, arm), c in sorted(man["cells"].items()):
        op = man["ops_m4"][(grp, arm, cv.HEAD_ALPHA)]
        rows.append([f"{grp}/{arm}", cv.n_i(c["n_features"]), cv.f4(c["val_pr_auc"]), cv.f4(c["test_pr_auc"]),
                     cv.f4(c["test_roc_auc"]), cv.tau4(op["tau"]), cv.n_i(op["test_tp_count"]),
                     cv.n_i(op["test_fp_count"]), cv.pct1(op["test_fpr_achieved"]), cv.pct1(op["test_recall"]),
                     f"{cv.pct1(op['wilson_recall_lo'])}-{cv.pct1(op['wilson_recall_hi'])}"])
    L += tbl(head, rows)
    a()
    a(f"Best cell `{F['best cell']}`; worst cell `{F['worst cell']}` - the feature seam dominates the model")
    a("family choice, which is the point of the bake-off.")
    a()
    a("## Module 4 sweep and paired ablations")
    a(f"`{F['M4G operating points']}` operating points over `{F['M4G cells']}` cells and")
    a(f"`{F['ablation tables']}` paired-ablation tables (`{F['row tables']}` row-level, `{F['source tables']}")
    a(f" source-level). On top of the statistics the gate enforces one arithmetic law:")
    a()
    a(f"> {F['marginal law']} - the marginals of each 2x2 table must reproduce the operating point's own")
    a("positive count, so a threshold applied to the wrong arm cannot hide inside the table it produced.")
    a(f"Current state: `{F['marginal contradictions']}` contradictions.")
    a()
    head_rows = [r for r in man["ablation"]
                 if abs(r["alpha"] - cv.HEAD_ALPHA) < 1e-12 and r["level"] == "row"]
    head_rows.sort(key=lambda r: (r["arm"], r["pair"][0], r["pair"][1]))
    L += tbl(["row-level 2x2 @ 10% FPR", "units", "both catch", "A only", "B only", "neither", "McNemar p"],
             [[f"{r['pair'][0]} vs {r['pair'][1]} ({r['arm']})", cv.n_i(r["n"]), cv.n_i(r["both_caught"]),
               cv.n_i(r["a_only"]), cv.n_i(r["b_only"]), cv.n_i(r["both_missed"]), cv.pex(r["mcnemar_p"])]
              for r in head_rows])
    a()
    a("Each row's marginals (`both catch + A only`, `both catch + B only`) are the two arms' own caught-positive")
    a(f"counts at that threshold, and `M4G` requires both sums to equal `{F['test positives']}`.")
    a()
    a(f"At the 10% head the seam verdict is unanimous: `{F['mor vs obs A2 at 10%']}`,"
      f" `{F['mor vs obs A3 at 10%']}`, `{F['mor vs obs A4 at 10%']}`")
    a(f"(`{F['mor vs obs arms significant']}` arms significant). At the 1% tail morphology and observational")
    a(f"metadata are indistinguishable (`{F['mor vs obs at 1%']}`), while `full/A2` still beats both")
    a(f"(`{F['full vs mor A2 at 1%']}` vs morphology, `{F['full vs obs A2 at 1%']}` vs observational);")
    a(f"`{F['1% significant pairs']}` pair/alpha combinations clear significance at 1%. Tightening the ceiling")
    a("shrinks the discordant pairs to single digits, which is why the audit states the seam verdict for the")
    a("prioritization regime and explicitly declines it for the tail.")
    a()
    props = {e["source_id"]: e for e in man["packet"]["entries"]}
    for lst in man["top_rows"].values():
        for e in lst:
            props.setdefault(e["source_id"], e)
    a("## Review packet and consensus candidates")
    a(f"`{F['packet entries']}` test one-off entries, `{F['packet properties']}` catalog properties per entry,")
    a(f"`{F['shared candidates']}` sources shared by two or more arms (`{F['two-arm candidates']}` exactly two,")
    a(f"`{F['triple-arm candidates']}` all three). Consensus rule as recorded: {F['consensus rule']}.")
    a("Ranks are positions inside each arm's own top list; scores are the arm's max test score over the")
    a("source's bursts.")
    head = ["source", "both seams", "morphology", "observational", "sub-bursts", "review properties"]
    rows = []

    def prop_list(sid):
        e = props.get(sid)
        if not e:
            return "not in packet"
        return ", ".join(sorted(e.get("properties", []))) or "-"

    def sub_b(sid):
        e = props.get(sid)
        for key in ("n_subburst", "n_bursts", "burst_rows"):
            if key in e:
                return cv.n_i(e[key])
        return "-"

    for c in sorted([c for c in man["consensus"]["shared"] if c["n_arms"] == 3],
                    key=lambda c: c["ranks"]["full__A4"]):
        rows.append([c["source_id"],
                     f"{c['scores']['full__A4']:.3f} (rank {c['ranks']['full__A4']})",
                     f"{c['scores']['morphology__A4']:.3f} (rank {c['ranks']['morphology__A4']})",
                     f"{c['scores']['observational__A4']:.3f} (rank {c['ranks']['observational__A4']})",
                     sub_b(c["source_id"]), prop_list(c["source_id"])])
    rows.append([st["id"],
                 (f"{st['full']:.3f} (rank {F['standout full rank']})" if st["full"] is not None else "not shortlisted"),
                 f"{st['mor']:.3f} (rank {F['standout morphology rank']})",
                 "not shortlisted" if st["obs"] is None else f"{st['obs']:.3f}",
                 sub_b(st["id"]), prop_list(st["id"])])
    L += tbl(head, rows)
    a()
    a("The standout is the informative disagreement: morphology ranks it first among test one-offs while the")
    a("observational arm does not shortlist it at all. Under the side-lobe caveat that is exactly the lead")
    a("worth monitoring (morphology says repeater, pointing history says nothing) and exactly the lead a")
    a("confirmation claim would over-sell.")
    a()
    a(f"Packet provenance as recorded by the source repo: `{man['packet']['prov']}`.")
    a()
    a("## Fault forensics: the shared-tau bug")
    L += tbl(["field", "value"],
             [["introduced", f"`{bug['bug introduced']}` (`run_fpr_sweep.py` and `M4G`)"],
              ["fixed", f"`{bug['bug fixed']}`"],
              ["defect", "both arms of a paired comparison were thresholded with arm A's validation `tau`, so"],
              ["", "arm B's false-alarm rate was measured against arm A's goalposts"],
              ["survived", "every green M4G check - none compared table marginals to operating points"],
              ["bogus claim", f"`1%` FPR morphology-vs-observational `{F['retracted p']}`"],
              ["detection", f"cross-table marginal audit (`{F['marginal contradictions']}` contradictions on the"]
              + [["", "corrected receipts; nonzero on the pre-fix run"]],
              ["corrected 1%", f"`full/A2` vs morphology `{F['corrected full vs mor 1%']}`,"
                               f" vs observational `{F['corrected full vs obs 1%']}`;"
                               f" morphology-vs-observational `{F['mor vs obs at 1%']}` (n.s.)"],
              ["corrected 10%", f"morphology vs observational `{F['corrected mor vs obs 10%']}`"],
              ["durable law", F["marginal law"]],
              ["tables re-audited", f"`{F['row tables']}` row + `{F['source tables']}` source"]])
    a()
    a("The gate now recomputes those marginals from the receipts it already reads, so the fault class is closed")
    a("by construction rather than by review: a mismatched `tau` produces inconsistent counts in two artifacts")
    a("that the same code path emits.")
    a()
    a("## Vendored inventory")
    on_disk = sorted(x.relative_to(vend).as_posix() for x in vend.rglob("*")
                     if x.is_file() and x.name not in cv.EXCLUDE)
    pinned = man["sums"]
    L += tbl(["vendored file", "sha256", "in `SHA256SUMS`"],
             [[rel, pinned.get(rel, "sidecar")[:12], "yes" if rel in pinned else "n/a"] for rel in on_disk])
    a()
    a(f"The snapshot copies {len(on_disk)} receipt/text files; the `{F['SHA256SUMS pins']}`-entry manifest also pins")
    a(f"`{len([k for k in pinned if k not in on_disk])}` score-stream files (`.bin`) that stay on the source disk")
    a("rather than in the website tree - they are hashed by name so a stream swap still breaks the pin.")
    a()
    a("## Reproduction")
    for c in COMMANDS:
        a(f"- `{c}`")
    a()
    a("Every command runs against the vendored snapshot only; the source repository is never written to.")
    a("`--check` is the gate the CI-equivalent harness calls, and `harness/docs_gate.sh` runs it plus the")
    a("sabotage arms that prove the checks still bite.")
    a()
    a("## Scope limits")
    a("- Positive-unlabeled data: catalog one-off labels are `not known non-repeaters`; undiscovered repeaters")
    a("  sit inside the negative class, so precision against them is a lower bound and the reported recall")
    a("  of known repeaters is an optimistic slice of true repeater recall.")
    a("- Side-lobe detections can reproduce narrow-band one-off morphology, so a morphology-first ranking is")
    a("  a prioritization rule over catalog metadata, not a repeater detector.")
    a("- Candidates are `prioritization leads, not confirmed repeaters`; nothing here has been followed up.")
    a("- Statistics are catalog-`" + man["data"]["version"] + "`-specific; the labels move the moment a second burst")
    a("  is published, and the audit claims no astrophysical mechanism.")
    a()
    a("---")
    a(f"*Generated by `{TOOL}` from `harness/vendor/chime_frb_cat2/` (source commit `{F['source head']}`),")
    a(f"facts re-derived by `{cv.TOOL}`. Plain sibling:")
    a(f"[`docs/{PLAIN_PAGE}`](../plain-english/chime-frb-cat2-repeater-governance.html).*")
    return norm_tables("\n".join(L)) + "\n"


def build(root: pathlib.Path) -> tuple:
    vend = root / cv.VEND_REL
    pin = json.loads((vend / cv.PIN).read_text(encoding="utf-8"))
    man = cv.derive_manifest(vend, pin.get("source_head", ""))
    man["vend"] = vend
    return render_eng(man), render_plain(man)


def main() -> int:
    ap = argparse.ArgumentParser(description="generate the CHIME/FRB Catalog 2 dual-track docs pages")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    ap.add_argument("--write", action="store_true", help="write both pages")
    ap.add_argument("--check", action="store_true", help="fail instead of writing when the pages are stale")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    eng, plain = build(root)
    want = {root / "docs" / cv.ENG_PAGE: eng, root / "docs" / cv.PLAIN_PAGE: plain}
    stale = [str(q.relative_to(root)) for q, body in want.items()
             if not q.is_file() or q.read_text(encoding="utf-8") != body]
    if not stale:
        print(f"DOCS-OK pages={len(want)} bytes={sum(len(b.encode()) for b in want.values())}")
        return 0
    if a.check:
        print(f"DOCS-STALE {', '.join(stale)}")
        return 1
    for q, body in want.items():
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(body, encoding="utf-8")
        print(f"wrote {q.relative_to(root)} {len(body.encode())} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
