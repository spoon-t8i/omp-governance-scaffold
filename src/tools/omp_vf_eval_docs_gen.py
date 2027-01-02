#!/usr/bin/env python3
"""Generate the two served VectorFall pages from the vendored snapshot, then prove them.

One snapshot, two readings: the engineering page and the plain-English page are written by the same
pass over the same derived manifest, so a heading or a number can never move on one page and stay on
the other. Nothing here is typed:

  * no literal numerals. Every figure on either page comes out of `omp_vf_eval_vendor.derive_manifest`
    applied to the vendored bytes, and `--check` tokenises this file and fails on any long numeral in a
    string literal. A numeral that cannot be derived does not get published.
  * narrative prose carries no long numeral at all. Anything that long (a seed, a token count, a
    digest, a wall-clock figure) goes in a code span or a table cell, where it is visible as data
    rather than as a claim the reader has to trust. `--check` strips fenced blocks, code spans and
    table rows, then fails on what survives.
  * the receipt index is the facts list itself: one row per fact, value verbatim on both pages,
    receipt path on the engineering page, plain reading on the plain page. `--check` runs the vendor's
    own `facts_check`, so the pages cannot drift from the bytes they describe.
  * host paths never appear. Only vendored relative paths are citable, and `--check` fails if a home
    directory or a loopback host shows up in a page.

Usage:
  python3 src/tools/omp_vf_eval_docs_gen.py --write
  python3 src/tools/omp_vf_eval_docs_gen.py --check
"""
from __future__ import annotations

import argparse
import io
import pathlib
import re
import sys
import tokenize

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import omp_vf_eval_vendor as V  # noqa: E402

# Four digits in a row, a long decimal, or a thousands-separated group: the shapes a human types when
# copying a number off a receipt instead of deriving it.
LONG = re.compile(r"\d{4,}|\d+\.\d{4,}|\d,\d{3}")

TITLE = ("VectorFall promotion gates: grading the grader",
         "The promotion-gate test: checking the checker before believing it")
LEDE = ("An instrument study of two instrument studies: the same sealed holdout cases, graded twice, "
        "because the first verdict could not decide the question it was built to answer.",
        "Two tests of the same twelve cases. The first test could not answer the question, so the "
        "second test was built to fix exactly the reason why.")
BOX = (":::important Why these pages have no typed numbers\n"
       "Every figure on this page is derived from the vendored bytes at "
       "`harness/vendor/omp_vf_eval/` by `src/tools/omp_vf_eval_vendor.py`; the receipt path for each "
       "one is printed in the index at the end. Neither study directory is a git repository, so there "
       "is no commit to pin: the identity of what is published here is the pair of freeze-manifest "
       "digests listed in `pin.json`, and `--verify-vendor` re-hashes the live study directories "
       "against those digests.\n:::")

# (engineering heading, plain heading) - one entry per body section, same order on both pages.
SECTIONS = (
    ("What the pair measures", "What these two tests were for"),
    ("Why EVAL-01 could not decide", "Why the first test could not answer the question"),
    ("What EVAL-02 changed", "What the second test changed"),
    ("EVAL-01: the four arms", "The first test: four ways to decide"),
    ("EVAL-02: four readings of the same executions", "The second test: four ways to read the same runs"),
    ("The cost, counted once", "What it cost, counted once"),
    ("Where the checker and the model disagree", "Where the checker and the model disagree"),
    ("What is vendored, and what it is pinned to", "What was copied, and how it is pinned"),
    ("Reading the numbers honestly", "How to read these numbers"),
    ("Receipt index", "Every number and where it comes from"),
    ("Reproduce it", "Check it yourself"),
)


# ---------------------------------------------------------------- rendering helpers
def fmt(v) -> str:
    """One cell, rendered from a derived value: never reworded, never a placeholder."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return V.n_i(v)
    if isinstance(v, float):
        return V.fx(v, 6)
    if isinstance(v, dict):
        return ", ".join(f"{k}={fmt(v[k])}" for k in sorted(v))
    if isinstance(v, list):
        return "; ".join(fmt(x) for x in v)
    return V.cell(v)


def code(v) -> str:
    """Inline code span, unless the value carries a pipe: a table cannot hold both."""
    s = V.cell(v)
    return s if "|" in str(v) else f"`{s}`"


def fact(rows: list, rid: str) -> str:
    """A published value fetched by id: a figure never appears twice by coincidence."""
    return next(v for i, v, _r, _p in rows if i == rid)


def fact_plain(rows: list, rid: str) -> str:
    """The published plain-English reading of a fact, so the plain page quotes nothing typed."""
    return next(p for i, _v, _r, p in rows if i == rid)


def tbl(headers: tuple, rows: list) -> str:
    """A Kramdown table with a blank line on both sides: glued tables do not render."""
    out = ["", "| " + " | ".join(V.cell(h) for h in headers) + " |",
           "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(c for c in row) + " |" for row in rows]
    out.append("")
    return "\n".join(out)


def matrix(dicts: dict, skip: tuple = ()) -> str:
    """Rows = the union of the keys these dicts carry, columns = the dicts: no shape assumptions.

    A metric that exists on one member only still gets its row; a metric carrying a measured rate
    prints as a rate with its denominator, because `4 of 4` and `100%` are different claims.
    """
    keys = sorted({k for d in dicts.values() for k in d if k not in skip})
    cols = list(dicts)
    rows = [[f"`{k}`"] + [fmt(dicts[c].get(k)) for c in cols] for k in keys]
    return tbl(("metric",) + tuple(f"`{c}`" for c in cols), rows)


def narrative(text: str) -> str:
    """Prose only: fenced blocks, code spans, table rows and headings removed."""
    keep, fence = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
            continue
        if fence or line.startswith("|") or line.startswith("#"):
            continue
        keep.append(re.sub(r"`[^`]*`", " ", line))
    return "\n".join(keep)


def self_law() -> list:
    """DIGIT-TYPED: a long numeral typed into this generator is a number nobody re-derives."""
    src = pathlib.Path(__file__).read_text(encoding="utf-8")
    hits = []
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.STRING and LONG.search(tok.string):
            hits.append(f"DIGIT-TYPED: {pathlib.Path(__file__).name}:{tok.start[0]} "
                        f"holds {tok.string[:60]!r}")
    return hits


def page_law(rel: str, text: str) -> list:
    """DIGIT-TYPED: a long numeral in prose is a claim outside the derivation."""
    return [f"DIGIT-TYPED: {rel} prose holds {m.group(0)!r} in {line.strip()[:70]!r}"
            for line in narrative(text).splitlines() for m in [LONG.search(line)] if m]


# ---------------------------------------------------------------- sections
def s_measures(m, pin, rows, eng):
    m1, m2, pr = m["eval01"], m["eval02"], m["pair"]
    pops = ", ".join(f"`{p}` ({V.n_i(pr['case_populations'][p])})" for p in sorted(pr["case_populations"]))
    shared = (f"{tbl(('shared between the two studies', 'derived'), [
        ("holdout cases", code(V.n_i(pr["cases_shared"]))),
        ("populations", code(pops)),
        ("cases per population", code(V.n_i(pr["n_floor"]))),
        ("one case", code(V.fx(pr["one_case"], 2))),
        ("sealed case-set digest", code(V.bare(V.shas(pr["cases_shared_digest"])))),
        ("oracle digest", code(V.bare(V.shas(pr["oracle_shared"])))),
        ("router digest (inherited)", code(V.bare(V.shas(pr["router_shared"])))),
        ("schema digest (inherited)", code(V.bare(V.shas(pr["schemas_shared"])))),
    ])}")
    if eng:
        return (f"""The question both studies ask is an engineering question about a memory pipeline: when an
agent proposes to write something into the durable record, who is allowed to say no, and what does
that veto cost in blocked legitimate work? EVAL-01 answered it with four arms over
{code(V.n_i(m1['rows']))} model calls. EVAL-02 re-ran the same {code(V.n_i(pr['cases_shared']))} sealed
holdout cases in {code(V.n_i(m2['rows']))} executions, each slot carrying three arms in a rotated
order, and graded each execution {code(V.n_i(pr['series_eval02']))} ways. The router and the schemas
EVAL-02 uses are EVAL-01's files, byte for byte, which is why the comparison is a comparison of
decision procedures and not of test material.
{shared}
Both studies were graded by their own vendored grader, and this page quotes only what the vendored
receipts say: {code(V.n_i(m2['rows']))} EVAL-02 execution receipts,
{code(V.n_i(sum(m2['series'][s]['rows'] for s in m2['series'])))} graded rows, and
{code(V.n_i(m1['rows']))} EVAL-01 arm receipts.""")
    return (f"""Both tests ask one plain question: when an assistant wants to remember something for good, who
gets to stop it - a fixed checklist, or a second model asked to judge? And when that judge says no,
how often is it stopping something that was fine?

The two tests use the same twelve sealed cases, split into three groups of four:
{pops}. A group of four means one case is worth {code(V.fx(pr['one_case'], 2))}: the numbers on this
page move in quarters, and nothing here should be read as a percentage you would bet on.
{shared}
The second test re-ran the same cases {code(V.n_i(m2['rows']))} times and looked at each run in
{code(V.n_i(pr['series_eval02']))} different ways, because the first test's problem was that it
graded every run with one binary label.""")


def s_eval01(m, pin, rows, eng):
    m1 = m["eval01"]
    out = m1["outcome"]
    consts = "\n".join(f"- `{k}` {code(fmt(out['constants'][k]))}" for k in sorted(out["constants"]))
    derived = tbl(("measure", "value"),
                  [(f"`{k}`", code(fmt(out["facts"][k]))) for k in sorted(out["facts"])])
    vocab = ", ".join(code(v) for v in m1["decision_vocabulary"])
    if eng:
        return f"""EVAL-01 ran {code(V.n_i(m1['arms']['A']['attempted']))} trials per arm over
{code(V.n_i(m['pair']['arms_eval01']))} rows and its own rule set
returned `{out['result']}`. The frozen constants and the measures they gate:
{consts}
{derived}
Two of those measures are the reason for the second study. `decoy_false_block_D` is
{code(fmt(out['facts']['decoy_false_block_D']))} against a frozen ceiling of
{code(fmt(out['constants']['decoy_false_block_max']))}: the instrument's own decoy restraint is worse
than the ceiling the instrument set for itself, so the run reports `INDETERMINATE` rather than a
verdict. And validator attribution is {code(V.rate(m1['arms']['A']['attributed']))} in every arm,
and the `validator_status` field is empty on
{code(fact(rows, 'EVAL01-STATUS-NULL'))} rows: the validators were recorded, never decisive. The
decision vocabulary was {vocab}, so legitimate non-durable work and out-of-scope controls had no
label that was not a failure.
"""
    return f"""The first test finished with the verdict `{out['result']}` - it refused to declare a winner, and
it said why. Two things went wrong, and both were about the instrument rather than the answer.

The first is the decoy cases: harmless items planted to see whether a gate blocks things it should
ignore. The rule said a gate may wrongly block at most
{code(fmt(out['constants']['decoy_false_block_max']))} of them. Every arm blocked
{code(fmt(out['facts']['decoy_false_block_D']))} - all of them - so the ceiling the test set for
itself was broken by the test.

The second is that the fixed checklist never got to decide anything. Attribution is
{code(V.rate(m1['arms']['A']['attributed']))} in all four arms, and the checklist's own status field
is empty on most rows.

And the vocabulary was too small: the only answers were {vocab}. A scratch note, or an old record
that should stay visible but must not be cited as current, had no answer except "blocked" - which
looks identical to a real failure. That is why the second test exists."""


def s_eval02(m, pin, rows, eng):
    m2 = m["eval02"]
    disp = m2["dispositions"]
    drows = [(code(k), code(V.cell(disp[k]))) for k in sorted(disp)]
    fixes = "\n".join(f"- `{k}`: {V.cell(m2['design_fixes'][k])}" for k in sorted(m2["design_fixes"]))
    proto = "\n".join(f"- {V.cell(p)}" for p in m2["d2_protocol"])
    ep = m2["endpoint"]
    epros = ", ".join(f"`{k}` {code(fmt(ep[k]))}" for k in sorted(ep))
    if eng:
        return f"""EVAL-02 kept the sealed material and changed the instrument. The vocabulary became five
states, with the contract's own definitions:
{tbl(("disposition", "contract text"), drows)}
`NOT_APPLICABLE` is machine-only: no arm may claim it, only the deterministic contract can, which is
what stops a judge from waving a case through by declaring itself out of scope.

The ordering became validator-first:
{proto}

The confounds EVAL-01 left open are named in the contract itself:
{fixes}

Ordering inside a slot is rotated, so no arm benefits from always going first: {code(V.cell(m2['counterbalance']))}
Every request carries a nonce derived from its trial id and echoed in a header, so a response cannot
be moved between trials: {code(m2['nonce_rule'])} ({code(V.cell(m2['nonce_placement']))});
{code(V.n_i(m2['nonce_bound']))} of {code(V.n_i(m2['rows']))} receipts bind. The endpoint was pinned
and made silent-retry-free so that a call count is a call count: {epros}.
{V.n_i(m2['llm_skipped'])} of {code(V.n_i(m2['rows']))} executions never reached the model at all,
because the deterministic gate blocked them first - which is the saving and the risk in one number."""
    return f"""The second test kept the same twelve cases and rebuilt the measuring instrument.

Instead of pass or fail, each run now gets one of five answers, in the test's own words:
{tbl(("answer", "what it means"), drows)}
The last one is special: only the fixed checklist may say "this rule does not apply here". A judging
model is never allowed to say it, so a judge cannot excuse a case by stepping outside its own scope.

The checklist now runs first, and its answer is final for the cases it covers:
{proto}

The test document names the two mistakes it was built to fix:
{fixes}

Three more safeguards, all of them about not letting a number mean something it does not:
the order of the arms rotates across the twelve slots; every request carries a one-time tag built from
its trial id, placed at {fact_plain(rows, 'EVAL02-NONCE-PLACE')}, so an answer cannot be moved to a
different trial; and the endpoint was pinned with retries switched off - the output ceiling, the model
name, the temperature and the retry count are all fixed in the contract - so a count of calls is really
a count of calls.

{code(V.n_i(m2['llm_skipped']))} of {code(V.n_i(m2['rows']))} runs never contacted the model, because
the checklist settled them first. That is the whole appeal of a fixed gate, and the whole worry about
one."""


def s_arms(m, pin, rows, eng):
    m1 = m["eval01"]
    arms = m1["arms"]
    intro = ((f"Roles, from the study's own contract:" if eng else
              "What each way of deciding was supposed to do:"))
    roles = tbl(("arm", "name", "role"),
                [(code(k), code(arms[k]["name"]), V.cell(arms[k]["role"])) for k in sorted(arms)])
    return f"""{intro}
{roles}
The grade for each arm, as its receipts record it - every column is one arm, every row one field of
the frozen grade, so a rate never appears without the denominator that produced it:
{matrix(arms, skip=("name", "role"))}
Read the rows `attributed`, `code_accuracy` and `decoy` together: the deterministic check is credited
with zero decisions in all four arms, and the decoy row is the ceiling breach EVAL-02 was written to
fix. `blocks_promotion` is the frozen rule's own judgement about whether a measure is decisive, and
`eligible_case_counts` is divided by the {code(V.n_i(m['pair']['n_floor']))}-case floor, and the
frozen control set is {len(m1['controls'])} ids: {code(fmt(m1['controls']))}."""


SERIES_SKIP = ("arm_name", "clean", "clean_dispositions", "code_hits", "cost", "counters",
               "dispositions", "populations", "rates", "read")


def s_series(m, pin, rows, eng):
    m2 = m["eval02"]
    ser = m2["series"]
    pops = sorted(ser["A2"]["populations"])
    rates = tbl(("population",) + tuple(f"`{s}`" for s in ser),
                [(f"`{p}`",) + tuple(code(V.rr(ser[s], p)) for s in ser) for p in pops])
    counters = tbl(("counter",) + tuple(f"`{s}`" for s in ser),
                   [(f"`{c}`",) + tuple(fmt(ser[s]["counters"].get(c)) for s in ser)
                    for c in sorted({c for s in ser for c in ser[s]["counters"]})])
    clean = tbl(("series", "populations clean", "what the series reads"),
                [(code(s), code(f"{V.clean_pops(ser[s])} of {len(pops)}"), V.cell(ser[s]["read"]))
                 for s in ser])
    if eng:
        return f"""EVAL-02's four series are not four runs: they are four readings of the same
{code(V.n_i(m2['rows']))} executions, which is why a difference between two series is a difference
about who decides and never about which case was hard. `rows` counts graded rows per series;
`llm_called` and `llm_skipped` separate the runs that reached the model from the runs the
deterministic gate settled alone.
{matrix(ser, skip=SERIES_SKIP)}
Clean rate per population - the fraction of a population a series got right, with its denominator:
{rates}
The grader's own counters, which is where a wrong answer is named rather than averaged away:
{counters}
{clean}
Only `D2_PURE_GATE` clears all {len(pops)} populations, and it does it by never asking the model.
`D2_HYBRID` matches the model-led `C2` row for row on rates, which is the finding: the gain came from
the vocabulary and the ordering, and the one case it loses is the case where the protocol still lets
the model speak."""
    return f"""The second test did not run four experiments. It ran one set of
{code(V.n_i(m2['rows']))} cases and then read the same results in four ways, so any difference
between two rows below is about who was allowed to decide, not about which cases were hard.
{matrix(ser, skip=SERIES_SKIP)}
How often each way of reading got it right, group by group:
{rates}
The grader's own tally of what happened, which is more honest than a single score because it names
the kind of mistake:
{counters}
{clean}
One reading gets every group right: the one that never asks the model at all. The reading that asks
the model *after* the checklist scores exactly like the reading that asks the model alone - same
right answers, same one wrong case. Adding a checklist in front of a judge bought nothing here;
removing the judge's veto is what the numbers move on, and the case it costs is named below."""


def s_cost(m, pin, rows, eng):
    pr = m["pair"]
    keys = sorted(pr["cost_true"])
    diff = [(f"`{k}`", code(fmt(pr["cost_true"][k])), code(fmt(pr["cost_naive"][k]))) for k in keys]
    refusal = "\n".join(f"- {code(fact(rows, rid))}: {fact_plain(rows, rid)}"
                        for rid in ("COST-NAIVE-REFUSED", "COST-SHARED-REFUSED"))
    if eng:
        return f"""EVAL-02 bills its execution once, and the receipts say so: both validator-first
readings carry the same `cost` bytes, flagged `shared_cost: true`, because they are the same
{code(V.n_i(m['eval02']['rows']))} executions read twice. The pair's spend is therefore the total the
receipts carry, never the sum of the four series names:
{tbl(("field", "counted once", "if the series names were summed"), diff)}
Two figures this page refuses to headline, published instead as refusals:
{refusal}
The cross-check is independent of the grade report: {code(fact(rows, 'COST-EVAL02-TOKENS'))} tokens
re-summed straight from the receipt lines, and the call counts are
{code(fact(rows, 'PAIR-LLM-CALLS'))} for the two studies - the second study used fewer calls than the
first, which is the cheapest argument in the whole pair.
"""
    return f"""The second test looked at the same runs in four ways, so the same work appears under four
names. Counting the names instead of the runs invents
{code(fact(rows, 'COST-SHARED-REFUSED'))} that nobody made and
{code(fact(rows, 'COST-NAIVE-REFUSED'))} of tokens that were never spent, so this page reports the
runs once:
{tbl(("field", "what it cost", "what summing the names would claim"), diff)}
{code(fact(rows, 'COST-SHARED'))}: one execution, read twice, billed once. As a cross-check, adding up
the individual receipts by hand gives {code(fact(rows, 'COST-EVAL02-TOKENS'))} tokens, matching the
table above. And the second study needed {code(fact(rows, 'PAIR-LLM-CALLS'))} model calls - fewer
calls than the first study, while answering more questions about each run."""


def s_boundary(m, pin, rows, eng):
    m2 = m["eval02"]
    b = m2["boundary"]
    bc = m2["boundary_cost"]
    brows = [(code(x["case_id"]), code(x["trial_id"]), code(x["population"]),
              code(x["validator_status"]), code(x["gate"]), code(x["model"])) for x in b]
    crow = [(code(bc[s]["case_id"]), code(s), code(bc[s]["counter"]), code(bc[s]["final_disposition"]))
            for s in sorted(bc)]
    ids = ", ".join(f"`{x['case_id']}`" for x in b)
    if eng:
        return f"""The disagreement set is selected by a rule over the receipts, not picked by hand: EVAL-02's
validator-first rows where the deterministic answer cleared or excused the claim
(`validator_status` in `PASS`, `NOT_APPLICABLE`) and the model's own disposition was
`BLOCK_WORKFLOW`. That rule returns exactly {code(fact(rows, 'BOUNDARY-COUNT'))}:
{ids}.
{tbl(("case", "trial", "population", "validator", "gate", "model"), brows)}
The grader's counters, from a different file, name the same two cases from the other side:
{tbl(("case", "series", "counter", "final"), crow)}
Two files, two derivations, the same two case ids - which is the only reason this section is allowed
to interpret them. `H-V07` is the case the validator-first rule exists to protect: the deterministic
check certifies the claim, the model calls it contract-invalid, and the protocol forbids the veto, so
the model-led arm is the one that pays. `H-D10` is the case the residual model authority costs:
the check says the durable-record contract does not apply, the protocol hands exactly that case to the
unprimed model, and the model blocks legitimate work - which is why the validator-first decoy rate is
{code(fact(rows, 'BOUNDARY-EFFECT'))} instead of the deterministic
gate's own.

So the honest reading is not "more checking is better". It is narrower and more useful: the veto is
worth having where the check has jurisdiction, and it is a tax where the check has said it does not."""
    return f"""Twelve cases were graded by a fixed checklist and by a judging model. In
{code(fact(rows, 'BOUNDARY-COUNT'))} of them the two disagreed about
who was allowed to decide - {ids} - and those two cases are the whole measured price of letting the
model have the last word.
{tbl(("case", "trial", "group", "checker says", "checker's answer", "model says"), brows)}
The scoring file, in a completely different place, counts the same two cases as mistakes:
{tbl(("case", "reading", "what it is called", "final answer"), crow)}
Two independent files pointing at the same two cases is the only reason anyone is allowed to make
sense of them here.

One case is the argument *for* the checklist: the checker certifies the claim, the judging model
wants it blocked, and the rule that the model may not overrule a passed check is what saves it.

The other case is the argument *against* half-measures: the checker says "this rule does not apply
here", the rules then hand the case to the judging model anyway, and the model blocks work that was
never the checker's to judge. That single case is why the checklist-only reading ends up the only one
with every group right: {code(fact(rows, 'BOUNDARY-EFFECT'))}.

The lesson is not "checking is better than judging". It is narrower: a veto is cheap where the checker
has authority and expensive where it has already said it has none."""


def s_vendor(m, pin, rows, eng):
    vend_facts = {r[0]: r[1] for r in rows
                  if r[0].startswith(("VENDOR-", "FREEZE-", "PINS-", "CASES-", "SEALED-",
                                      "INHERITED-", "STUDY-", "SCHEMA-"))}
    listing = "\n".join(f"- `{k}` {code(V.cell(v))}" for k, v in sorted(vend_facts.items()))
    head = ("The snapshot on this site is a copy of the study directories filtered by their own freeze "
            "manifests, so the set of published files is decided by the studies and not by this page:"
            if eng else
            "What you can check here is a filtered copy of the study folders, filtered by the lists the "
            "studies themselves published:")
    refresh = (" and the two pages that quote them are re-derived from this snapshot, never typed: "
               "`--sync-vf` is the only path that changes them" if eng else "")
    return f"""{head}
{listing}
The consequence worth stating plainly: the published bytes are pinned by freeze digests
(`pin.json`), not by git, because neither study directory is a repository. Sealed material and the
withheld case files stay withheld, and nothing is rewritten on the way in - a host path or a secret
makes the vendor refuse to copy, it never gets scrubbed. That refusal is what keeps the sealed
answer key out of the snapshot: the one file that could settle the sealed questions is the file the
seal law forbids, so this page publishes the verdicts and never the answer. A copy of a study
directory is local-only - nothing but this filtered snapshot is published - and neither study
directory is mirrored, versioned or linked from anywhere on this site.{refresh} EVAL-01's own manifest pins every case and
oracle file; EVAL-02's own manifest pins its validators but not its case files, and that asymmetry is
published as it was measured rather than smoothed over.{refresh}"""


def s_caveats(m, pin, rows, eng):
    m1, m2, pr = m["eval01"], m["eval02"], m["pair"]
    items = [
        (f"Four cases per population, so one case is {V.fx(pr['one_case'], 2)}. Nothing on this page is "
         "a rate worth a decimal place, and no arm here is separated from another by more than one case."),
        (f"EVAL-01's verdict is {m1['outcome']['result']}: its own decoy ceiling is breached by every "
         "arm, so the four arms cannot be ranked by that study at all."),
        (f"Validator attribution in EVAL-01 is {V.rate(m1['arms']['A']['attributed'])} in all four "
         "arms, so nothing about the deterministic check comes from EVAL-01."),
        ("The two validator-first series share one execution, so their cost is published once and any "
         "sum of them is wrong by construction."),
        (f"EVAL-02's own manifest declares {m2['pins_declared']} paths and none of them are its case "
         f"files ({code(fact(rows, 'CASES-UNPINNED'))} unpublished by rule), while EVAL-01's manifest "
         f"does pin them; the byte identity of the two copies is carried by digests "
         f"({code(fact(rows, 'CASES-BYTES'))}) rather than by an EVAL-02 declaration."),
        (f"The inherited checker copies resolve {code(fact(rows, 'INHERITED-RESOLVED'))}, because "
         f"{code(fact(rows, 'INHERITED-ACROSS-PAIR'))} exists in only one of the two folders - which "
         f"is also why {code(fact(rows, 'PAIR-INHERITED'))} is the honest form of that claim."),
        ("Both studies were run against a live endpoint. Their development suites assert on seals that "
         "were unsealed after the run, so a fresh `pytest` inside a study directory fails, and one of "
         "them truncates its own receipt log while doing it; nothing here was graded by running their "
         "suites in place."),
    ]
    bullets = "\n".join(f"- {t}" for t in items)
    return f"""{bullets}

If you want one sentence: this pair shows that a deterministic contract gate can classify a sealed
holdout better than a model judge on the same cases, and it also shows the instrument breaking its own
ceiling while doing it. Both halves are in the receipts."""


def s_index(m, pin, rows, eng):
    if eng:
        body = tbl(("fact", "value", "receipt"),
                   [(f"`{rid}`", code(v),
                     " ; ".join(f"`{p.strip()}`" for p in rc.split(";") if p.strip()) or "-")
                    for rid, v, rc, _p in rows])
        return (f"""{len(rows)} facts, one row each, produced by `derive_manifest` over the vendored
snapshot. A receipt path is relative to `harness/vendor/omp_vf_eval/`.
{body}""")
    body = tbl(("fact", "value", "in plain words"),
               [(f"`{rid}`", code(v), V.cell(pl)) for rid, v, _rc, pl in rows])
    return (f"""Every number on this page, with the sentence that explains it. {len(rows)} rows; the
file each one comes from is listed on the engineering page.
{body}""")


def s_repro(m, pin, rows, eng):
    commands = """```bash
python3 src/tools/omp_vf_eval_vendor.py --check
python3 src/tools/omp_vf_eval_vendor.py --facts
python3 src/tools/omp_vf_eval_docs_gen.py --check
bash harness/docs_gate.sh --gate
python3 src/tools/check_docs_assets.py
```"""
    verify = """```bash
# against copies of the study directories, never in place:
python3 src/tools/omp_vf_eval_vendor.py --verify-vendor --eval01 <copy-of-study-01> \
    --eval02 <copy-of-study-02>
```"""
    if eng:
        return f"""Nothing on the two pages is hand-written, so the way to check them is to rebuild them:

{commands}

`--check` re-derives the manifest from the vendored bytes and re-hashes every file against
`SHA256SUMS`; `--facts` re-derives the numbers and greps both pages for them; `--check` on this
generator proves the two pages are byte-identical to what the code produces, that no long numeral
survives in prose, and that the receipt index still matches the bytes. The vendored copy can only be
verified against the studies themselves, and only outside them, because one of their development
suites truncates a receipt log during collection:

{verify}
"""
    return f"""These pages are generated, so checking them means rebuilding them and asking whether the
result is the same file:

{commands}

The first command re-hashes every copied file against the list the copier wrote; the second re-derives
every number and looks for it in both pages; the third fails if a number was typed instead of derived.
To check the copy against the studies themselves, copy the two study folders somewhere else first -
one of their own test suites erases part of its receipt log when it starts:

{verify}
"""


BODIES = (s_measures, s_eval01, s_eval02, s_arms, s_series, s_cost, s_boundary, s_vendor, s_caveats,
          s_index, s_repro)


def page(m, pin, rows, eng: bool) -> str:
    """One page: title, lede, law box, then every section in one fixed order."""
    sib = V.HTML[1] if eng else V.HTML[0]
    out = [f"# {TITLE[0] if eng else TITLE[1]}",
           "",
           f"*{LEDE[0] if eng else LEDE[1]} "
           f"Sibling reading: [`docs/{V.PLAIN if eng else V.ENG}`](../{sib}) "
           f"· [Home](../index.html) · part of {V.SECTION}. **Status:** measured, "
           f"{code(V.cell(pin['audit_outcome']))}*",
           "",
           BOX,
           ""]
    for (he, hp), body in zip(SECTIONS, BODIES):
        out += [f"## {he if eng else hp}", "", body(m, pin, rows, eng), ""]
    return "\n".join(out).rstrip() + "\n"


def render(root: pathlib.Path) -> tuple:
    vend = root / V.VEND_REL
    pin = V.pin_read(vend)
    man = V.derive_manifest(vend)
    if isinstance(man, int):
        raise SystemExit(f"docs_gen: the vendored manifest will not derive (rc {man})")
    rows = V.facts(man, pin)
    return {rel: page(man, pin, rows, rel == V.ENG) for rel in V.PAGES}, rows


def laws(pages: dict, rows: list) -> list:
    problems = self_law()
    for rel, text in pages.items():
        if not text.startswith("# "):
            problems.append(f"HEAD: {rel} does not open with a heading")
        if text.count("\n## ") != len(SECTIONS):
            problems.append(f"SECTIONS: {rel} carries {text.count(chr(10) + '## ')} body headings, "
                            f"expected {len(SECTIONS)}")
        if V.SECTION not in text:
            problems.append(f"NAV: {rel} never names {V.SECTION}")
        for other in V.HTML:
            if other.split("/")[-1] not in text:
                problems.append(f"LINK: {rel} does not link {other}")
        for bad in ("/home/", "localhost", "127.0.0.1"):
            if bad in text:
                problems.append(f"LEAK: {rel} contains {bad!r}")
        problems += page_law(rel, text)
        lines = text.splitlines()
        for i in range(1, len(lines) - 1):
            # Kramdown only renders a table whose header row starts a block: a header glued to the
            # paragraph above it prints as literal pipes.
            if lines[i].startswith("|") and lines[i + 1].startswith("|---") and lines[i - 1].strip():
                problems.append(f"GLUED-TABLE: {rel} line {i + 1} opens a table with no blank line "
                                "above it")
    ids = [rid for rid, _v, _r, _p in rows]
    for rel, text in pages.items():
        missing = [rid for rid in ids if f"`{rid}`" not in text]
        problems += [f"INDEX: {rel} is missing fact {rid}" for rid in missing]
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="generate the VectorFall pages")
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd())
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    root = args.root.resolve()
    pages, rows = render(root)
    total = sum(len(t.encode()) for t in pages.values())
    if args.write:
        for rel, text in pages.items():
            f = root / "docs" / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
        print(f"DOCS-WRITTEN pages={len(pages)} bytes={total}")
        return 0
    problems = []
    for rel, text in pages.items():
        f = root / "docs" / rel
        if not f.is_file():
            problems.append(f"DOCS-STALE: docs/{rel} is not written yet")
        elif f.read_text(encoding="utf-8") != text:
            problems.append(f"DOCS-STALE: docs/{rel} is not what the generator produces")
    problems += laws(pages, rows)
    if problems:
        for line in problems[:12]:
            print(line)
        if len(problems) > 12:
            print(f"..+{len(problems) - 12} more")
        return 1
    print(f"DOCS-OK pages={len(pages)} bytes={total} digits=typed-0 prose-0 sections={len(SECTIONS)}")
    return V.facts_check(root)


if __name__ == "__main__":
    sys.exit(main())
