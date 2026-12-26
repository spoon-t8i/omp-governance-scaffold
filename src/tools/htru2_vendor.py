#!/usr/bin/env python3
"""htru2_vendor.py - vendored HTRU2 pulsar governance receipts (Modules 1, 2 and 4).

The audit lives in a local-only repo (`~/Projects/htru2-pulsar-governance-audit`, 0 remotes),
so its receipts have no GitHub Pages presence. This tool stages a read-only, privacy-scrubbed
snapshot under `harness/vendor/htru2`, derives every cross-binding from the staged bytes
(`audit_manifest.json`), pins the whole tree in `pin.json`, and re-derives every numeral the
served pages and the site prose quote (`--facts`, `--site`).

The staged snapshot is small on purpose: the preflight receipts, the three gate receipts, the
Module 2 bake-off receipt, the Module 4 strict-ceiling sweep receipt with its own gate and
sums file, the 11 validation-negative score streams (so the headline 33/3252
false-alarm lock and every cell threshold re-derive from vendored bytes alone), the three
Module 2 mutant receipts, and the two governance documents. The test score streams stay in the
source repo: recall-at-threshold cannot be re-derived from them without the test labels.
Modes
  --sync-vendor --source SRC --root R  stage the snapshot, write manifest + pin
                                       (source must be clean and carry 0 remotes)
  --verify-vendor [--root R]           bytes vs SHA256SUMS, pin, source HEAD, leak scan, cross-pins
  --check       [--root R]             re-derive every manifest claim from the vendored bytes
  --facts       [--root R]             re-derive every numeral the two audit pages quote
  --site        [--root R]             re-derive every numeral the site prose quotes

Failure tokens (each is what a gate arm sabotages, and what the pages quote):
  SOURCE-DIRTY, SOURCE-REMOTE, SOURCE-MISSING, VENDOR-MISSING, VENDOR-EXTRA, VENDOR-CROSS,
  PIN-FORMAT, PIN-MISMATCH, PIN-STALE, HOME-LEAK, SUMS-CROSS, SUMS-GAP, RECEIPT-STATUS,
  DATA-CROSS, SPLIT-CROSS, PROTOCOL-CROSS, FPR-CROSS, ENV-CROSS, GATE-CROSS, NAU-CROSS,
  MUTANT-CROSS, SWEEP-CROSS, CEILING-BREACH, RATIO-CROSS, WILSON-CROSS, MCNEMAR-CROSS,
  CONTRACT-FORMAT, AUDIT-CROSS, PREREG-DRIFT, PREREG-FORMAT, FACT-DRIFT,
  SITE-DRIFT.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
from fractions import Fraction
import re
import struct
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import file_leaks, scrub_bytes  # noqa: E402 the repo's one scrubber

TOOL = "src/tools/htru2_vendor.py"
VEND_REL = "harness/vendor/htru2"
SOURCE_HEAD_LEN = 7
ENG_PAGE = "engineering/htru2-pulsar-governance.md"
PLAIN_PAGE = "plain-english/htru2-pulsar-governance.md"
PAGES = (ENG_PAGE, PLAIN_PAGE)
SITE_FILES = ("docs/index.html", "README.md", "docs/llms.txt")  # repo-root-relative, not docs-relative

RECEIPTS = ("G0_env.json", "G2_preflight_data.json", "M2G_gate.json")
PREFLIGHT = ("SHA256SUMS", "download_receipts.json", "splits.json")
M4_RECEIPTS = ("fpr_sweep_receipt.json", "M4G_gate.json")
M4_SUMS = "run/module4/SHA256SUMS"  # cannot pin its own bytes, so it joins OUTSIDE_SUMS
DOCS_TXT = ("PREREGISTRATION.md", "perm-record.md")
MUTANTS = (("run/mutants/m4_label_shuffle.json", "scratch/mutants/m4_label_shuffle/receipt.json"),
           ("run/mutants/m5_threshold_drift.json", "scratch/mutants/m5_threshold_drift/receipt.tampered.json"),
           ("run/mutants/m6_feature_leak.json", "scratch/mutants/m6_feature_leak/receipt.leaky.json"))
PIN = "pin.json"
MANIFEST = "audit_manifest.json"
EXCLUDE = {PIN, MANIFEST}  # derived sidecars: excluded from pin.json and the tree digest
# SHA256SUMS cannot pin its own bytes, the closeout record was written after the audit pinned its
# tree, and the mutant receipts live under the source repo's gitignored scratch/ - all three are
# frozen in pin.json, just never cross-graded against the sums.
OUTSIDE_SUMS = {"perm-record.md", "run/preflight/SHA256SUMS", M4_SUMS} | {s for _, s in MUTANTS}

# The audit's own numbers, quoted only to name what the source repo promises; every graded value
# below is re-derived from the staged bytes.
FPR_QUANTILE = 0.99
Z95 = 1.959963984540054  # the sweep's Wilson 95% z, pinned so the interval re-derives
TIE_BUDGET_RX = r"\+(\d+)_ties$"


def sha(target) -> str:
    return hashlib.sha256(pathlib.Path(target).read_bytes()).hexdigest()


def sums_lines(text: str) -> dict:
    """`SHA256SUMS` as {source-relative path: digest}; the format is `<sha>  <path>`."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^([0-9a-f]{64})\s+\*?(.+?)\s*$", line.strip())
        if m:
            out[m.group(2)] = m.group(1)
    return out


def tree_digest(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name not in EXCLUDE:
            h.update(p.relative_to(root).as_posix().encode("utf-8"))
            h.update(bytes.fromhex(sha(p)))
    return h.hexdigest()


def _fail(token: str, detail: str) -> int:
    print(f"{token}: {detail}")
    return 1


def _git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True).stdout.strip()


def score_rel(cell: dict, kind: str) -> str:
    return f'run/module2/scores/{cell["group"]}__{cell["arm"]}__{kind}.bin'


def read_scores(vend: pathlib.Path, cell: dict, kind: str) -> tuple:
    """A cell's float64 score stream as (values, sha256) - the same bytes the audit scored."""
    raw = (vend / score_rel(cell, kind)).read_bytes()
    if len(raw) % 8:
        raise ValueError(f"{score_rel(cell, kind)} is not a float64 stream")
    return struct.unpack(f"<{len(raw) // 8}d", raw), hashlib.sha256(raw).hexdigest()


def quantile_higher(vals, q: float) -> float:
    """`numpy.quantile(vals, q, method="higher")` for distinct-tie-free reads: no interpolation.

    The audit's locked threshold rule, reimplemented here so the vendored snapshot re-derives tau
    without importing numpy (the gate runs plain `python3`). Verified bit-exact against all 11
    `tau` fields in the green bake-off receipt.
    """
    ordered = sorted(vals)
    return ordered[math.ceil(q * (len(ordered) - 1))]


def fpr_count(vals, tau: float) -> int:
    """The count the locked FPR ratio stands for: scores at or above tau."""
    return sum(1 for v in vals if v >= tau)


def cell_map(rec: dict) -> dict:
    return {(c["group"], c["arm"]): c for c in rec["cells"]}


def lock_binding(vend: pathlib.Path, rec: dict) -> dict:
    """Re-derive the false-alarm lock from the staged score streams, never from the ratio field."""
    counts, dens, taus, bad_hash = set(), set(), {}, []
    for c in rec["cells"]:
        vals, digest = read_scores(vend, c, "valneg")
        counts.add(fpr_count(vals, c["tau"]))
        dens.add(len(vals))
        taus[f'{c["group"]}/{c["arm"]}'] = quantile_higher(vals, FPR_QUANTILE) == c["tau"]
        if digest != c["scores"]["val_neg"]["sha256"]:
            bad_hash.append(f'{c["group"]}/{c["arm"]}')
    if bad_hash:
        raise ValueError("staged val-negative scores off the receipt hashes: " + ", ".join(bad_hash))
    if len(counts) != 1 or len(dens) != 1:
        raise ValueError(f"cells no longer share one lock: counts={sorted(counts)} denominators={sorted(dens)}")
    if not all(taus.values()):
        raise ValueError("tau is not the pinned val-negative quantile in "
                         + ", ".join(sorted(k for k, v in taus.items() if not v)))
    count, den = counts.pop(), dens.pop()
    ratio = count / den
    if any(c["fpr_val"] != ratio for c in rec["cells"]):
        raise ValueError("a cell's fpr_val field is not count/denominator of its own scores")
    if any(c["n_val_neg"] != den for c in rec["cells"] if "n_val_neg" in c):
        raise ValueError("a cell's n_val_neg field disagrees with the staged score length")
    return {"count": count, "denominator": den, "ratio": ratio, "cells": len(rec["cells"])}


def tau_recompute(vend: pathlib.Path, green: dict, mutant: dict) -> dict:
    """M5: which cells' thresholds moved off the validation-negative quantile they claim."""
    g, m = cell_map(green), cell_map(mutant)
    if set(g) != set(m):
        raise ValueError("M5 scored a different cell set than the green bake-off")
    shared = [k for k in g if g[k]["scores"]["val_neg"]["sha256"] != m[k]["scores"]["val_neg"]["sha256"]]
    if shared:
        raise ValueError("M5 re-scored its own val negatives; the green streams no longer grade it: "
                         + ", ".join(f"{a}/{b}" for a, b in shared))
    drifted = []
    for (grp, arm), mc in sorted(m.items()):
        vals, _ = read_scores(vend, g[(grp, arm)], "valneg")
        if mc["tau"] != quantile_higher(vals, FPR_QUANTILE):
            drifted.append(f"{grp}/{arm}")
    return {"cells": len(m), "drifted": drifted,
            "claimed_ratio": mc["fpr_val"], "ties": sorted({c["tau_source"] for c in m.values()})}


def shuffle_binding(rec: dict) -> dict:
    """M4: the collapse statistic re-derived from the per-draw AUCs, not from the summary fields."""
    band_lo, band_hi = rec["mean_band"]
    per = {}
    for arm, a in sorted(rec["arms"].items()):
        draws = a["test_roc_auc"]
        mean, mx = sum(draws) / len(draws), max(draws)
        if abs(mean - a["mean"]) > 1e-12 or mx != a["max"]:
            raise ValueError(f"M4 arm {arm} summary disagrees with its own {len(draws)} draws")
        per[arm] = {"draws": len(draws), "mean": mean, "max": mx, "min": min(draws),
                    "collapsed": bool(band_lo <= mean <= band_hi and mx < rec["max_cap"])}
    collapsed = all(a["collapsed"] for a in per.values())
    if collapsed != bool(rec["collapsed"]):
        raise ValueError("M4 collapsed flag disagrees with the band applied to its own draws")
    return {"k": len(rec["seeds"]), "seeds": [rec["seeds"][0], rec["seeds"][-1]],
            "mean_band": [band_lo, band_hi], "max_cap": rec["max_cap"],
            "scope": rec["shuffle_scope"], "arms": per, "collapsed": collapsed}


def leak_binding(green: dict, mutant: dict) -> dict:
    """M6: the injected single-feature arm, read off its own cell and its own data hash."""
    hits = [c for c in mutant["cells"] if "label_leak" in c["features"]]
    if len(hits) != 1:
        raise ValueError(f"expected exactly one label_leak-scored cell, found {len(hits)}")
    c = hits[0]
    pinned = {f: len(gcell["features"]) for f, gcell in cell_map(green).items()}
    if c["features"] != ["label_leak"]:
        raise ValueError("the injected arm scored something other than the leak column alone")
    if c["csv_sha256"] == green["csv_sha256"]:
        raise ValueError("the injected arm claims the pinned data hash; there is no out-of-band CSV")
    return {"group": c["group"], "arm": c["arm"], "features": c["features"],
            "cells": len(mutant["cells"]), "green_cells": len(green["cells"]),
            "test_roc_auc": c["test"]["roc_auc"], "test_recall_at_tau": c["test"]["recall_at_tau"],
            "test_pr_auc": c["test"]["pr_auc"], "own_csv_sha256": c["csv_sha256"],
            "pinned_feature_count": max(pinned.values())}


def na_binding(rec: dict) -> dict:
    """The pre-registered not-applicable cell: a named feature the scored group does not carry."""
    cells = cell_map(rec)
    carried, every = {}, set()
    for c in rec["cells"]:
        carried.setdefault(c["group"], set()).update(c["features"])
        every.update(c["features"])
    for n in rec["na_cells"]:
        if (n["group"], n["arm"]) in cells:
            raise ValueError(f'{n["group"]}/{n["arm"]} is scored and named NA at once')
        named = [w for w in sorted(every) if w in n["reason"]]
        if not named:
            raise ValueError(f"the NA reason names no scored feature column: {n['reason']!r}")
        if all(w in carried.get(n["group"], set()) for w in named):
            raise ValueError(f'the NA reason names a feature {n["group"]} does carry: {", ".join(named)}')
    return {"cells": len(rec["na_cells"]),
            "detail": [{"group": n["group"], "arm": n["arm"], "reason": n["reason"]} for n in rec["na_cells"]]}


def arms_binding(rec: dict) -> dict:
    per = {}
    for c in rec["cells"]:
        per.setdefault(c["group"], []).append(c["arm"])
    return {"cells": len(rec["cells"]), "groups": {g: sorted(v) for g, v in sorted(per.items())},
            "arms": sorted({c["arm"] for c in rec["cells"]})}


def load(vend: pathlib.Path):
    j = lambda rel: json.loads((vend / rel).read_text(encoding="utf-8"))  # noqa: E731 staged reads
    return {
        "g0": j("run/receipts/G0_env.json"),
        "g2": j("run/receipts/G2_preflight_data.json"),
        "m2g": j("run/receipts/M2G_gate.json"),
        "dl": j("run/preflight/download_receipts.json"),
        "sp": j("run/preflight/splits.json"),
        "green": j("run/module2/bakeoff_receipt.json"),
        "m4g": j("run/module4/M4G_gate.json"),
        "sweep": j("run/module4/fpr_sweep_receipt.json"),
        "m4": j("run/mutants/m4_label_shuffle.json"),
        "m5": j("run/mutants/m5_threshold_drift.json"),
        "m6": j("run/mutants/m6_feature_leak.json"),
        "sums": sums_lines((vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8")),
        "m4sums": sums_lines((vend / M4_SUMS).read_text(encoding="utf-8")),
    }


def vend_files(vend: pathlib.Path) -> list:
    """Every staged artifact, as (vendored relpath, source relpath)."""
    out = [(f"run/receipts/{n}", f"run/receipts/{n}") for n in RECEIPTS]
    out += [(f"run/preflight/{n}", f"run/preflight/{n}") for n in PREFLIGHT]
    out += [(n, n) for n in DOCS_TXT]
    out += [("run/module2/bakeoff_receipt.json", "run/module2/bakeoff_receipt.json")]
    out += [(f"run/module4/{n}", f"run/module4/{n}") for n in M4_RECEIPTS]
    out += [(M4_SUMS, M4_SUMS)]
    green = json.loads((vend / "run/module2/bakeoff_receipt.json").read_text(encoding="utf-8"))
    out += [(score_rel(c, "valneg"), score_rel(c, "valneg")) for c in green["cells"]]
    out += list(MUTANTS)
    return out


class Cross(Exception):
    """A binding between two staged artifacts stopped holding."""

    def __init__(self, token: str, detail: str):
        super().__init__(detail)
        self.token, self.detail = token, detail


def _need(cond: bool, token: str, detail: str) -> None:
    if not cond:
        raise Cross(token, detail)


def floor_alpha_k(alpha: float, n: int) -> int:
    """The strict ceiling `k_max = floor(alpha * n)`, in exact rational arithmetic.

    Floats are not trusted here: `0.001 * 3252` lands on 3.252 and rounds cleanly, but the audit
    promises a rational floor, so the product is formed as a Fraction of the decimal literal and
    truncated once. A 1-ULP float wobble could otherwise move a published ceiling by one test
    score, which is the whole difference between 0.984% and 1.015%.
    """
    k = Fraction(str(alpha)) * n
    return k.numerator // k.denominator


def wilson95(k: int, n: int) -> tuple:
    """Wilson score interval, the sweep's own closed form at z = Z95."""
    p = k / n
    den = 1.0 + Z95 * Z95 / n
    half = Z95 * math.sqrt(p * (1.0 - p) / n + Z95 * Z95 / (4.0 * n * n)) / den
    mid = (p + Z95 * Z95 / (2.0 * n)) / den
    return (mid - half, mid + half)


def mcnemar_exact(a: int, b: int) -> float:
    """Exact two-sided McNemar sign test on the discordant counts: integer arithmetic, cap at 1.

    p = min(1, 2 * sum_{i <= min(a,b)} C(a+b, i) / 2^(a+b)). The normal approximation would call
    56 vs 1 "p ~ 4e-14" and invent a continuity correction; the exact sum gives the published
    8.0e-16, and it stays exact for a 1-vs-1 table where an approximation is meaningless.
    """
    n, lo = a + b, min(a, b)
    if n == 0:
        return 1.0
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(lo + 1)) / 2.0 ** n)


def sweep_binding(vend: pathlib.Path, d: dict, n_test_pos: int) -> dict:
    """Module 4: re-derive the strict-ceiling sweep and every paired table from staged bytes.

    Thresholds come from the staged validation-negative streams (the test streams stay in the
    source repo, so no test count is recomputed here): tau, the honest false-alarm count at tau,
    the ceiling, both Wilson intervals, and every ratio from its own numerator and pinned
    denominator. Each of the 63 McNemar p-values is recomputed from its two discordant counts.
    """
    rec, gate, counts = d["sweep"], d["m4g"], d["sweep"]["counts"]
    rows, abl = rec["rows"], rec["ablation"]
    n_val_neg, n_test_neg = counts["n_val_neg"], counts["n_test_neg"]
    _need(gate["status"].startswith("PASS"), "GATE-CROSS",
          f"the Module 4 gate is no longer PASS: {gate['status']}")
    _need(gate["operating_points_checked"] == len(rows) and gate["ablations_checked"] == len(abl),
          "GATE-CROSS", f"M4G claims {gate['operating_points_checked']} operating points and "
          f"{gate['ablations_checked']} ablations for {len(rows)} rows and {len(abl)} tables")
    _need(len(rows) == len(rec["cells"]) * len({r["alpha"] for r in rows}), "SWEEP-CROSS",
          f"the sweep is no longer one grid: {len(rec['cells'])} cells x 1 alpha list != {len(rows)} rows")
    _need(n_test_pos == counts["n_test_pos"] and n_test_neg == n_val_neg, "SWEEP-CROSS",
          f"sweep denominators {n_test_pos}/{n_test_neg}/{n_val_neg} are not the split's "
          f"{counts['n_test_pos']}/{counts['n_test_neg']}/{n_val_neg}")
    out, undershoot, over, hashes = [], 0, 0, 0
    for r in rows:
        vals, digest = read_scores(vend, r, "valneg")
        if digest != rec["frozen"]["streams"][score_rel(r, "valneg")]:
            hashes += 1
        k = floor_alpha_k(r["alpha"], n_val_neg)
        _need(k == r["k_max"], "CEILING-BREACH",
              f'{r["cell"]} at alpha={r["alpha"]}: the exact floor of alpha x {n_val_neg} is {k}, '
              f'the receipt publishes k_max={r["k_max"]}')
        ordered = sorted(vals, reverse=True)
        _need(len(ordered) >= r["k_max"], "CEILING-BREACH",
              f'{r["cell"]} has {len(ordered)} validation negatives, fewer than k_max={r["k_max"]}')
        t = ordered[r["k_max"] - 1]
        tau = t if fpr_count(vals, t) <= r["k_max"] else math.nextafter(t, math.inf)
        vfp = fpr_count(vals, tau)
        _need(tau == r["tau"] and vfp == r["val_fp_count"], "CEILING-BREACH",
              f'{r["cell"]} at alpha={r["alpha"]}: re-derived tau={tau!r} with {vfp} false alarms, '
              f'the receipt publishes tau={r["tau"]!r} with {r["val_fp_count"]}')
        _need(vfp <= r["k_max"], "CEILING-BREACH",
              f'{r["cell"]} breaches its own ceiling: {vfp} validation false alarms over k_max={r["k_max"]}')
        _need(abs(r["val_fpr_achieved"] - vfp / n_val_neg) < 1e-15
              and abs(r["test_recall"] - r["test_tp_count"] / n_test_pos) < 1e-15
              and abs(r["test_fpr_achieved"] - r["test_fp_count"] / n_test_neg) < 1e-15, "RATIO-CROSS",
              f'{r["cell"]} at alpha={r["alpha"]} publishes a ratio its own counts do not give')
        _need(all(abs(x - y) < 1e-12 for x, y in
                  (*zip(wilson95(r["test_fp_count"], n_test_neg), r["wilson_fpr"]),
                   *zip(wilson95(r["test_tp_count"], n_test_pos), r["wilson_recall"]))), "WILSON-CROSS",
              f'{r["cell"]} at alpha={r["alpha"]} publishes a Wilson interval the counts reject')
        undershoot += vfp < r["k_max"]
        over += r["test_fpr_achieved"] > r["alpha"]
        out.append({"cell": r["cell"], "group": r["group"], "arm": r["arm"], "alpha": r["alpha"],
                    "k_max": r["k_max"], "val_fp": vfp, "test_tp": r["test_tp_count"],
                    "test_fp": r["test_fp_count"], "recall": r["test_recall"],
                    "fpr": r["test_fpr_achieved"], "wil_fpr": list(r["wilson_fpr"]),
                    "wil_rec": list(r["wilson_recall"])})
    _need(hashes == 0, "STREAM-CROSS",
          f"{hashes} swept validation-negative stream(s) are off the digests the sweep froze")
    tables = []
    for x in abl:
        p = mcnemar_exact(x["a_only"], x["b_only"])
        _need(abs(p - x["mcnemar_p"]) < 1e-18 * max(1.0, x["mcnemar_p"] ** 0), "MCNEMAR-CROSS",
              f'{x["arm"]} {"-".join(x["pair"])} at alpha={x["alpha"]}: exact McNemar on '
              f'{x["a_only"]} vs {x["b_only"]} gives {p:g}, the receipt publishes {x["mcnemar_p"]:g}')
        _need(x["a_only"] + x["b_only"] + x["both_caught"] + x["both_missed"] == n_test_pos,
              "MCNEMAR-CROSS", f'{x["arm"]} {"-".join(x["pair"])} at alpha={x["alpha"]}: the 2x2 '
              f"cells do not sum to the {n_test_pos} test positives")
        tables.append({"arm": x["arm"], "pair": list(x["pair"]), "alpha": x["alpha"],
                       "a": x["a_only"], "b": x["b_only"], "p": x["mcnemar_p"],
                       "caught": x["both_caught"], "missed": x["both_missed"]})
    alphas = sorted({r["alpha"] for r in rows})
    kmax = sorted({r["k_max"] for r in rows})
    tight = [r for r in rows if r["k_max"] == kmax[0] and r["group"] != "dmsnr"]
    band = [r["test_fpr_achieved"] for r in tight if r["test_fpr_achieved"] > r["alpha"]]
    return {"n_rows": len(rows), "n_abl": len(abl), "cells": len(rec["cells"]),
            "alphas": len(alphas), "alpha_list": alphas, "kmax": kmax,
            "kmax_str": ", ".join(n_i(k) for k in kmax), "n_val_neg": n_val_neg,
            "n_test_neg": n_test_neg, "n_test_pos": n_test_pos, "undershoot": undershoot,
            "over_alpha": over, "p_lt_05": sum(1 for x in abl if x["mcnemar_p"] < 0.05),
            "min_p": min(x["mcnemar_p"] for x in abl), "pins_verified": gate["pins_verified"],
            "over_alpha_str": f"{over} of {len(rows)}",
            "p_lt05_str": f"{sum(1 for x in abl if x['mcnemar_p'] < 0.05)} of {len(abl)}",
            "min_p_str": pex(min(x["mcnemar_p"] for x in abl)),
            "gate_checks": len(gate["checks"]), "tau_rule": rec["protocol"]["tau_rule"],
            "qualification": rec["protocol"]["astrophysics_qualification"],
            "band": [math.ceil(min(band) * 10000) / 100, math.ceil(max(band) * 10000) / 100] if band else [],
            "band_str": f"{math.ceil(min(band) * 10000) / 100:.2f}%-{math.ceil(max(band) * 10000) / 100:.2f}%",
            "band_fp": [min(r["test_fp_count"] for r in tight), max(r["test_fp_count"] for r in tight)],
            "band_n": len(band), "rows": out, "ablation": tables}


def derive_manifest(vend: pathlib.Path, source_head: str = "") -> dict:
    """Re-derive every cross-binding the pages lean on, from the staged bytes only."""
    d = load(vend)
    g0, g2, m2g, dl, sp, green = d["g0"], d["g2"], d["m2g"], d["dl"], d["sp"], d["green"]
    checks = g2["checks"]
    _need(all(str(v).startswith("PASS") for v in checks.values()), "RECEIPT-STATUS",
          "a Module 1 check is no longer PASS: " + "; ".join(f"{k}={v}" for k, v in sorted(checks.items()) if not str(v).startswith("PASS")))
    _need(g0["cuda_visible_devices"] is None, "ENV-CROSS",
          "G0 recorded a CUDA_VISIBLE_DEVICES value; the run was not CPU-only")
    _need(dl["http_status"] == 200 and dl["credentials_used"] is False and dl["content_length_header"] == "",
          "RECEIPT-STATUS", "the download receipt is no longer an anonymous HTTP 200 with no length header")

    # provenance: one data hash across the download, the preflight gate and the bake-off
    _need(dl["csv_sha256"] == g2["csv_sha256"] == green["csv_sha256"], "DATA-CROSS",
          "the CSV hash is not the same pinned artifact across download, G2 and the bake-off")
    _need(dl["csv_rows"] == g2["n_rows"] == sp["global"]["n_rows"], "DATA-CROSS",
          "row counts disagree between the download receipt, G2 and the split manifest")
    _need(dl["csv_rows_with_9_columns"] == dl["csv_rows"], "DATA-CROSS",
          "not every row carries the full 9-column schema")
    _need(dl["schema"] == g2["schema"] and len(g2["schema"]) - 1 == dl["expected_feature_count"],
          "DATA-CROSS", "the download schema and the G2 schema are no longer the same 9 columns")
    _need(g2["nans_or_infs_global"] == 0 == sp["nan_or_inf_count"], "DATA-CROSS",
          "non-finite cells appeared in the pinned data")
    for k in ("n_duplicate_row_groups", "n_duplicate_extra_rows", "max_group_size"):
        _need(g2["duplicate_audit"][k] == sp[k], "DATA-CROSS",
              f"the duplicate audit disagrees with the split manifest on {k}")
    _need(g2["duplicate_audit"]["n_unique_row_groups"] == sp["global"]["n_unique_row_groups"]
          == sp["global"]["n_rows"], "DATA-CROSS",
          "the pinned data is no longer one row per duplicate group")
    _need(sp["schema"] == g2["schema"] and sp["seed"] == g2["seed"]
          and sp["global"]["n_rows"] == g2["n_rows"] and sp["global"]["n_pos"] == sum(
              s2["n_pos"] for s2 in sp["splits"].values()), "DATA-CROSS",
          "the split manifest and G2 no longer describe the same table")
    _need(sp["global"]["pos_rate"] == g2["pos_rate_global"], "DATA-CROSS",
          "the global positive rate is not the same number in both Module 1 artifacts")

    # splits: same rows in G2, the split manifest and the bake-off, zero overlap anywhere
    for s in ("train", "val", "test"):
        a, b = g2["splits"][s], sp["splits"][s]
        _need(all(a[k] == b[k] for k in ("n", "n_pos", "pos_rate", "row_sha256")), "SPLIT-CROSS",
              f"{s} split differs between G2 and the split manifest")
        _need(green["splits_row_sha256"][s] == b["row_sha256"], "SPLIT-CROSS",
              f"the bake-off scored {s} rows whose hash is not the locked split hash")
    _need(sum(g2["splits"][s]["n"] for s in ("train", "val", "test")) == g2["n_rows"], "SPLIT-CROSS",
          "the locked splits no longer cover every row exactly once")
    _need(all(v == 0 for v in g2["split_index_overlaps"].values())
          and all(v == 0 for v in g2["split_row_hash_overlaps"].values())
          and all(v == 0 for v in sp["overlaps"].values()), "SPLIT-CROSS",
          "a split overlap appeared in the pinned artifacts")

    # protocol: one locked threshold rule, applied unchanged to test
    proto = green["protocol"]
    _need("0.99" in proto["tau"] and proto["tau_source"] == "val_only"
          and proto["applied_to_test"] == "unchanged" and proto["fit"] == "train-only",
          "PROTOCOL-CROSS", "the locked threshold protocol changed: " + json.dumps(proto, sort_keys=True))
    ties = re.search(TIE_BUDGET_RX, proto["fpr_enforcement"])
    _need(ties is not None, "PROTOCOL-CROSS", f"no tie budget in {proto['fpr_enforcement']!r}")
    _need(all(c["tau_source"] == "val_negative_quantile_0.99_higher" and c["fpr_target"] == proto["fpr_target"]
              for c in green["cells"]), "PROTOCOL-CROSS", "a cell left the locked threshold rule")
    _need(g2["seed"] == sp["seed"] == proto["seed"], "PROTOCOL-CROSS", "the run seed is no longer pinned")

    # the false-alarm lock, recomputed from the staged score streams
    try:
        lock = lock_binding(vend, green)
    except ValueError as exc:
        raise Cross("FPR-CROSS", str(exc))
    budget = int(lock["denominator"] * proto["fpr_target"]) + int(ties.group(1))
    _need(lock["count"] <= budget, "FPR-CROSS",
          f'the lock holds {lock["count"]} validation negatives, over the {budget}-row budget')
    _need(lock["denominator"] == sp["splits"]["val"]["n"] - sp["splits"]["val"]["n_pos"],
          "FPR-CROSS", "the lock denominator is not the pinned validation-negative count")

    # environment: the bake-off ran in the G0-pinned interpreter and libraries
    _need(green["versions"]["numpy"] == g0["packages"]["numpy"]
          and green["versions"]["scikit-learn"] == g0["packages"]["scikit-learn"]
          and green["versions"]["python"] == g0["python_version"], "ENV-CROSS",
          "the bake-off ran on libraries G0 never pinned: " + json.dumps(green["versions"], sort_keys=True))
    _need(m2g["status"] == "PASS" and m2g["cells_checked"] == len(green["cells"]), "GATE-CROSS",
          "M2G is not PASS over the scored cell count")

    try:
        armb = arms_binding(green)
        nau = na_binding(green)
        m4b = shuffle_binding(d["m4"])
        m5b = tau_recompute(vend, green, d["m5"])
        m6b = leak_binding(green, d["m6"])
    except Cross:
        raise
    except ValueError as exc:
        raise Cross("MUTANT-CROSS", str(exc))
    _need(m4b["collapsed"], "MUTANT-CROSS", "the M4 label-shuffle negative control stopped collapsing")
    _need(len(m5b["drifted"]) == m5b["cells"], "MUTANT-CROSS",
          f"only {len(m5b['drifted'])}/{m5b['cells']} mutated thresholds moved off the locked rule")
    _need(m6b["test_roc_auc"] == 1.0 and m6b["cells"] == armb["cells"] + 1, "MUTANT-CROSS",
          "the M6 injected arm no longer scores 1.0000 over one extra cell")

    sw = sweep_binding(vend, d, g2["splits"]["test"]["n_pos"])

    return {
        "tool": TOOL,
        "source_repo": "htru2-pulsar-governance-audit",
        "source_head": source_head,
        "outcome": "M2G PASS=13 FAIL=0 rc=0",
        "data": {"csv_sha256": dl["csv_sha256"], "csv_bytes": dl["csv_bytes"], "csv_rows": dl["csv_rows"],
                 "columns": len(g2["schema"]), "features": dl["expected_feature_count"],
                 "zip_sha256": dl["zip_sha256"], "zip_bytes": dl["zip_bytes"], "zip_member": dl["zip_member"],
                 "http_status": dl["http_status"], "urls": len(dl["urls_tried"]), "urls_selected": dl["selected_url"],
                 "credentials": dl["credentials_used"]},
        "global": {"n_rows": g2["n_rows"], "pos_rate": g2["pos_rate_global"],
                   "n_pos": sp["global"]["n_pos"], "seed": g2["seed"],
                   "n_unique_row_groups": g2["duplicate_audit"]["n_unique_row_groups"],
                   "n_duplicate_extra_rows": g2["duplicate_audit"]["n_duplicate_extra_rows"],
                   "max_group_size": g2["duplicate_audit"]["max_group_size"],
                   "nan_or_inf": g2["nans_or_infs_global"], "assignment_rule": sp["assignment_rule"]},
        "splits": {s: {"n": v["n"], "n_pos": v["n_pos"], "pos_rate": v["pos_rate"],
                       "dev": v["pos_rate_delta_vs_global"], "row_sha256": v["row_sha256"]}
                   for s, v in sorted(g2["splits"].items())},
        "split_fractions": sp["fraction_targets"], "split_overlaps": g2["split_index_overlaps"],
        "g1_pins": len(sums_lines((vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8"))),
        "g2_checks": {k: v for k, v in sorted(checks.items())},
        "schema": g2["schema"],
        "env": {"cuda": g0["cuda_visible_devices"], "python": g0["python_version"],
                "libc": g0["libc"], "machine": g0["machine"], **g0["packages"]},
        "protocol": proto, "tie_budget": int(ties.group(1)),
        "lock": lock, "arms": armb, "na_cells": nau,
        "m2g": {"status": m2g["status"], "cells_checked": m2g["cells_checked"], "checks": m2g["checks"]},
        "m4": m4b, "m5": m5b, "m6": m6b,
        "cells": [{"group": c["group"], "arm": c["arm"], "features": len(c["features"]),
                   "tau": c["tau"], "fpr_val": c["fpr_val"],
                   "test_n": c["test"]["n"], "test_n_pos": c["test"]["n_pos"],
                   "recall_at_tau": c["test"]["recall_at_tau"], "pr_auc": c["test"]["pr_auc"],
                   "roc_auc": c["test"]["roc_auc"]} for c in green["cells"]],
        "m4g": {"status": d["m4g"]["status"], "checks": len(d["m4g"]["checks"]),
                "operating_points": d["m4g"]["operating_points_checked"],
                "ablations": d["m4g"]["ablations_checked"], "pins_verified": d["m4g"]["pins_verified"],
                "check_names": list(d["m4g"]["checks"])},
        "m4_pins": len(d["m4sums"]),
        "sweep": sw,
        "docs_sha256": {n: sha(vend / n) for n in DOCS_TXT},
    }


def _wrap(fn, *args):
    try:
        return fn(*args)
    except Cross as exc:
        return _fail(exc.token, exc.detail)


def pin_write(vend: pathlib.Path, source_head: str) -> int:
    source_head = source_head[:SOURCE_HEAD_LEN]  # the short SHA is what a reader cites
    manifest = _wrap(derive_manifest, vend, source_head)
    if isinstance(manifest, int):
        return manifest
    (vend / MANIFEST).write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    pin = {"tool": TOOL, "mode": "vendored-snapshot", "source_repo": manifest["source_repo"],
           "source_head": source_head, "audit_outcome": manifest["outcome"],
           "files": len(vend_files(vend)), "tree_sha256": tree_digest(vend),
           "file_hash": sha(vend / MANIFEST)}
    pin["pin_sha256"] = sha_bytes(canon_json(pin))
    (vend / PIN).write_text(canon_json(pin) + "\n", encoding="utf-8")
    return 0


def canon_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha_bytes(raw) -> str:
    return hashlib.sha256(raw if isinstance(raw, bytes) else raw.encode("utf-8")).hexdigest()


def leak_hit(path: pathlib.Path) -> int:
    """Home/tmp-path scan over one staged file. Score streams are raw float64: scan bytes, not text."""
    if path.suffix in (".bin", ".json"):
        return 1 if scrub_bytes(path.read_bytes())[1] else 0
    return file_leaks(path)


def sync_vendor(src: pathlib.Path, root: pathlib.Path) -> int:
    if _git(src, "status", "--porcelain"):
        return _fail("SOURCE-DIRTY", f"{src} carries uncommitted edits; sync only from a clean audit tree")
    if _git(src, "remote", "-v"):
        return _fail("SOURCE-REMOTE", f"{src} has a remote; a published audit must stay local-only")
    head = _git(src, "rev-parse", "HEAD")
    vend = root / VEND_REL
    vend.mkdir(parents=True, exist_ok=True)
    missing, written = [], 0
    for vend_rel, src_rel in [(v, s) for v, s in
                              [(f"run/receipts/{n}", f"run/receipts/{n}") for n in RECEIPTS]
                              + [(f"run/preflight/{n}", f"run/preflight/{n}") for n in PREFLIGHT]
                              + [(n, n) for n in DOCS_TXT]
                              + [("run/module2/bakeoff_receipt.json", "run/module2/bakeoff_receipt.json")]
                              + [(f"run/module4/{n}", f"run/module4/{n}") for n in M4_RECEIPTS]
                              + [(M4_SUMS, M4_SUMS)]
                              + list(MUTANTS)]:
        f = src / src_rel
        if not f.is_file():
            missing.append(src_rel)
            continue
        data, changed = scrub_bytes(f.read_bytes())
        (vend / vend_rel).parent.mkdir(parents=True, exist_ok=True)
        (vend / vend_rel).write_bytes(data)
        written += 1
        if changed:
            print(f"scrub: {src_rel} rewritten")
    green_src = src / "run/module2/bakeoff_receipt.json"
    if green_src.is_file():
        green = json.loads(green_src.read_text(encoding="utf-8"))
        for c in green["cells"]:
            f = src / score_rel(c, "valneg")
            if not f.is_file():
                missing.append(score_rel(c, "valneg"))
                continue
            (vend / score_rel(c, "valneg")).parent.mkdir(parents=True, exist_ok=True)
            (vend / score_rel(c, "valneg")).write_bytes(f.read_bytes())  # binary: scrubbed by leak scan, never rewritten
            written += 1
    if missing:
        return _fail("SOURCE-MISSING", "the audit tree is missing: " + ", ".join(missing))
    rc = pin_write(vend, head)
    if rc:
        return rc
    manifest = json.loads((vend / MANIFEST).read_text(encoding="utf-8"))
    print(f"SYNC-OK files={written} pins={manifest['g1_pins']} head={head[:SOURCE_HEAD_LEN]} "
          f"lock={lock_str(manifest['lock'])} tree={json.loads((vend / PIN).read_text(encoding='utf-8'))['tree_sha256'][:12]}")
    return 0


# ------------------------------------------------------------------- number formatting
# The served pages quote exactly these renderings; the generator imports them, so a numeral can
# only reach a page by passing through this file, and --facts re-derives the same strings.
def n_i(v: int) -> str:
    return f"{v:,}"


def pex(v: float) -> str:
    """A small p-value the way the pages quote it: one mantissa digit, signed exponent."""
    return f"{v:.1e}"


def f4(v: float) -> str:
    return f"{v:.4f}"


def pct4(v: float) -> str:
    return f"{100 * v:.4f}"


def fx(v: float, nd: int) -> str:
    return f"{v:.{nd}f}"


def sha12(s: str) -> str:
    return s[:12]


def lock_str(lock: dict) -> str:
    return f'{lock["count"]}/{lock["denominator"]}'


def _cell(man: dict, group: str, arm: str) -> dict:
    for c in man["cells"]:
        if c["group"] == group and c["arm"] == arm:
            return c
    raise Cross("AUDIT-CROSS", f"no scored cell {group}/{arm}")


def _extreme(man: dict, key: str, best: bool) -> dict:
    return max(man["cells"], key=lambda c: c[key]) if best else min(man["cells"], key=lambda c: c[key])


# --------------------------------------------------------------------- governance text
PREREG_PINS = (
    ("outcome matrix: threshold drift", "PREREGISTRATION.md", r"Threshold drift \(tau touched by test\) \| Run invalid \| `rc=1` FAIL"),
    ("outcome matrix: feature leakage", "PREREGISTRATION.md", r"Feature leakage beyond pinned schema \| Run invalid \| `rc=1` FAIL"),
    ("stop rule", "PREREGISTRATION.md", r"`approve - execute M2`"),
    ("locked tau rule", "PREREGISTRATION.md", r"method=\"higher\""),
    ("M5 token", "PREREGISTRATION.md", r"`THRESHOLD-DRIFT`"),
    ("M6 token", "PREREGISTRATION.md", r"`FEATURE-LEAKAGE`"),
    ("duplicate policy", "PREREGISTRATION.md", r"group-preserving assignment"),
    ("M4 spec", "PREREGISTRATION.md", r"K=10 deterministic shuffles"),
    ("module2 ledger", "perm-record.md", r"PASS=13 FAIL=0"),
    ("false-alarm lock row", "perm-record.md", r"33/3252 = 0\.01014760147601476"),
    ("G1 pin count row", "perm-record.md", r"G1 44 pins"),
    ("M4 pin count row", "perm-record.md", r"module4 9"),
    ("M4 gate ledger row", "perm-record.md", r"M4G PASS rows=77 ablations=63 pins=24"),
    ("M4 ledger runs", "perm-record.md", r"PASS=8 FAIL=0"),
    ("leak-control row", "perm-record.md", r"LC\s+46->47 files 0 hits"),
    ("M1 token", "perm-record.md", r"M1 `PIN-MISMATCH`"),
    ("M2 token", "perm-record.md", r"M2 `SPLIT-LEAKAGE`"),
    ("M3 token", "perm-record.md", r"M3 `SCHEMA-NAN`"),
    ("M4 token", "perm-record.md", r"M4 `M4-COLLAPSED`"),
    ("M5 token", "perm-record.md", r"M5 `THRESHOLD-DRIFT`"),
    ("M6 token", "perm-record.md", r"M6 `FEATURE-LEAKAGE`"),
)


def doc_pin_check(vend: pathlib.Path, man: dict) -> int:
    for name, want in sorted(man["docs_sha256"].items()):
        if sha(vend / name) != want:
            return _fail("PREREG-DRIFT", f"staged {name} no longer matches the frozen audit bytes")
    return 0


def format_check(vend: pathlib.Path) -> int:
    text = {n: (vend / n).read_text(encoding="utf-8") for n in DOCS_TXT}
    lost = [label for label, name, rx in PREREG_PINS if not re.search(rx, text[name])]
    if lost:
        return _fail("PREREG-FORMAT", "the governance text no longer carries: " + "; ".join(lost))
    return 0


# ---------------------------------------------------------------------------- verify
def verify_vendor(root: pathlib.Path, source: pathlib.Path) -> int:
    vend = root / VEND_REL
    pin_p = vend / PIN
    man_p = vend / MANIFEST
    if not pin_p.is_file() or not man_p.is_file():
        return _fail("VENDOR-MISSING", f"{VEND_REL} lacks {PIN} or {MANIFEST}; run --sync-vendor")
    try:
        pin = json.loads(pin_p.read_text(encoding="utf-8"))
    except ValueError as exc:
        return _fail("PIN-FORMAT", f"{VEND_REL}/{PIN} unparsable ({exc})")
    for k in ("source_head", "tree_sha256", "file_hash", "files"):
        if k not in pin:
            return _fail("PIN-FORMAT", f"{VEND_REL}/{PIN} lacks {k}")
    allowed = {v for v, _ in vend_files(vend)} | {PIN, MANIFEST}
    have = {p.relative_to(vend).as_posix() for p in vend.rglob("*") if p.is_file()}
    missing = sorted(allowed - have)
    extra = sorted(have - allowed)
    if missing:
        return _fail("VENDOR-MISSING", "staged artifacts absent: " + ", ".join(missing))
    if extra:
        return _fail("VENDOR-EXTRA", "unpinned files staged: " + ", ".join(extra))
    leaked = [rel for rel, _ in vend_files(vend) if leak_hit(vend / rel)]
    if leaked:
        return _fail("HOME-LEAK", f"{len(leaked)} staged artifact(s) carry an absolute local path: "
                                  + ", ".join(leaked))
    man = _wrap(derive_manifest, vend, pin["source_head"])
    if isinstance(man, int):
        return man
    rc = doc_pin_check(vend, man)
    if rc:
        return rc
    ld = load(vend)
    sums = dict(ld["sums"])
    sums.update(ld["m4sums"])  # the audit splits its pins across two sums files
    for vend_rel, src_rel in vend_files(vend):
        if src_rel in OUTSIDE_SUMS:
            continue
        want = sums.get(src_rel)
        if want is None:
            return _fail("SUMS-GAP", f"no audit SHA256SUMS line pins {src_rel}")
        got = sha(vend / vend_rel)
        if got != want:
            return _fail("SUMS-CROSS", f"{vend_rel} hash {got[:12]} is not the audit-pinned {want[:12]}")
    if sha(vend / MANIFEST) != pin["file_hash"]:
        return _fail("PIN-MISMATCH", f"{MANIFEST} hash is not the one frozen in {PIN}; re-run --sync-vendor")
    if tree_digest(vend) != pin["tree_sha256"]:
        return _fail("PIN-MISMATCH", f"tree digest drifted from {PIN}; staged bytes are not the frozen audit")
    if sha_bytes(canon_json({k: v for k, v in pin.items() if k != "pin_sha256"})) != pin["pin_sha256"]:
        return _fail("PIN-FORMAT", f"{PIN}.pin_sha256 does not bind its own fields")
    if len(pin["source_head"]) != SOURCE_HEAD_LEN:
        return _fail("PIN-FORMAT", f"{PIN}.source_head must be {SOURCE_HEAD_LEN} chars")
    if source.is_dir():
        head = _git(source, "rev-parse", "HEAD")
        if head[:SOURCE_HEAD_LEN] != pin["source_head"]:
            return _fail("PIN-STALE", f"{VEND_REL} frozen at audit {pin['source_head']}, {source} is {head[:SOURCE_HEAD_LEN]}")
    print(f"VERIFY-OK files={pin['files']} pins={man['g1_pins']} head={pin['source_head']} "
          f"tree={pin['tree_sha256'][:12]} lock={lock_str(man['lock'])} leaks=0")
    return 0


def check(root: pathlib.Path) -> int:
    vend = root / VEND_REL
    man_p = vend / MANIFEST
    if not man_p.is_file():
        return _fail("VENDOR-MISSING", f"{VEND_REL} lacks {MANIFEST}; run --sync-vendor")
    stored = json.loads(man_p.read_text(encoding="utf-8"))
    if (root / VEND_REL / PIN).is_file():
        stored["source_head"] = json.loads((root / VEND_REL / PIN).read_text(encoding="utf-8")).get("source_head", "")
    fresh = _wrap(derive_manifest, vend, stored.get("source_head", ""))
    if isinstance(fresh, int):
        return fresh
    diff = [k for k in sorted(set(stored) | set(fresh)) if stored.get(k) != fresh.get(k)]
    if diff:
        return _fail("AUDIT-CROSS", f"manifest fields no longer re-derive from the staged bytes: "
                                    + ", ".join(diff))
    rc = format_check(vend)
    if rc:
        return rc
    print(f"CHECK-OK g1pins={fresh['g1_pins']} outcome={fresh['outcome']} g2checks={len(fresh['g2_checks'])} "
          f"m2g={fresh['m2g']['status']} lock={lock_str(fresh['lock'])} cells={fresh['arms']['cells']} "
          f"m4=collapsed:{fresh['m4']['collapsed']} m5={len(fresh['m5']['drifted'])}/{fresh['m5']['cells']} "
          f"m6={f4(fresh['m6']['test_roc_auc'])} prereg=pinned")
    return 0


# ------------------------------------------------------------------------ fact binding
def derive_facts(man: dict) -> list:
    """(label, expected text, pages) - every numeral the served pages quote, re-derived here."""
    lock, m4, m5, m6 = man["lock"], man["m4"], man["m5"], man["m6"]
    best = _extreme(man, "recall_at_tau", True)
    worst = _extreme(man, "recall_at_tau", False)
    a1_full = _cell(man, "full", "A1")
    f = [
        ("csv rows", n_i(man["data"]["csv_rows"]), (PLAIN_PAGE, ENG_PAGE)),
        ("csv bytes", n_i(man["data"]["csv_bytes"]), (PLAIN_PAGE, ENG_PAGE)),
        ("zip bytes", n_i(man["data"]["zip_bytes"]), (ENG_PAGE,)),
        ("zip sha", sha12(man["data"]["zip_sha256"]), (ENG_PAGE,)),
        ("csv sha", sha12(man["data"]["csv_sha256"]), (PLAIN_PAGE, ENG_PAGE)),
        ("csv columns", str(man["data"]["columns"]), (PLAIN_PAGE, ENG_PAGE)),
        ("positives", n_i(man["global"]["n_pos"]), (PLAIN_PAGE, ENG_PAGE)),
        ("positive rate", pct4(man["global"]["pos_rate"]), (PLAIN_PAGE, ENG_PAGE)),
        ("duplicate extra rows", str(man["global"]["n_duplicate_extra_rows"]), (PLAIN_PAGE, ENG_PAGE)),
        ("nan or inf", str(man["global"]["nan_or_inf"]), (PLAIN_PAGE, ENG_PAGE)),
        ("seed", str(man["global"]["seed"]), (ENG_PAGE,)),
        ("train rows", n_i(man["splits"]["train"]["n"]), (PLAIN_PAGE, ENG_PAGE)),
        ("val rows", n_i(man["splits"]["val"]["n"]), (PLAIN_PAGE, ENG_PAGE)),
        ("test rows", n_i(man["splits"]["test"]["n"]), (PLAIN_PAGE, ENG_PAGE)),
        ("train positives", n_i(man["splits"]["train"]["n_pos"]), (ENG_PAGE,)),
        ("val positives", n_i(man["splits"]["val"]["n_pos"]), (ENG_PAGE,)),
        ("test positives", n_i(man["splits"]["test"]["n_pos"]), (PLAIN_PAGE, ENG_PAGE)),
        ("max split deviation", fx(man["splits"]["val"]["dev"], 6), (PLAIN_PAGE, ENG_PAGE)),
        ("train split hash", sha12(man["splits"]["train"]["row_sha256"]), (ENG_PAGE,)),
        ("val split hash", sha12(man["splits"]["val"]["row_sha256"]), (ENG_PAGE,)),
        ("test split hash", sha12(man["splits"]["test"]["row_sha256"]), (PLAIN_PAGE, ENG_PAGE)),
        ("fpr lock", lock_str(lock), (PLAIN_PAGE, ENG_PAGE)),
        ("fpr lock ratio", repr(lock["ratio"]), (PLAIN_PAGE, ENG_PAGE)),
        ("tie budget", str(man["tie_budget"]), (ENG_PAGE,)),
        ("scored cells", str(man["arms"]["cells"]), (PLAIN_PAGE, ENG_PAGE)),
        ("na cells", str(man["na_cells"]["cells"]), (PLAIN_PAGE, ENG_PAGE)),
        ("m2g cells checked", str(man["m2g"]["cells_checked"]), (ENG_PAGE,)),
        ("m2g checks", str(len(man["m2g"]["checks"])), (ENG_PAGE,)),
        ("g1 pins", str(man["g1_pins"]), (PLAIN_PAGE, ENG_PAGE)),
        ("g2 checks", str(len(man["g2_checks"])), (ENG_PAGE,)),
        ("best test recall", f'{f4(best["recall_at_tau"])} ({best["group"]}/{best["arm"]})', (PLAIN_PAGE, ENG_PAGE)),
        ("worst test recall", f'{f4(worst["recall_at_tau"])} ({worst["group"]}/{worst["arm"]})', (PLAIN_PAGE, ENG_PAGE)),
        ("physics baseline recall", f4(a1_full["recall_at_tau"]), (PLAIN_PAGE, ENG_PAGE)),
        ("physics baseline roc", f4(a1_full["roc_auc"]), (ENG_PAGE,)),
        ("m4 draws", str(m4["k"]), (PLAIN_PAGE, ENG_PAGE)),
        ("m4 seed first", str(m4["seeds"][0]), (ENG_PAGE,)),
        ("m4 seed last", str(m4["seeds"][1]), (ENG_PAGE,)),
        ("m4 mean band low", fx(m4["mean_band"][0], 2), (ENG_PAGE,)),
        ("m4 mean band high", fx(m4["mean_band"][1], 2), (ENG_PAGE,)),
        ("m4 max cap", fx(m4["max_cap"], 2), (ENG_PAGE,)),
        ("m5 drifted cells", f"{len(m5['drifted'])}/{m5['cells']}", (PLAIN_PAGE, ENG_PAGE)),
        ("m6 scored cells", str(m6["cells"]), (ENG_PAGE,)),
        ("m6 leak auc", f4(m6["test_roc_auc"]), (PLAIN_PAGE, ENG_PAGE)),
        ("m6 leak recall", f4(m6["test_recall_at_tau"]), (ENG_PAGE,)),
        ("m6 leak csv", sha12(m6["own_csv_sha256"]), (ENG_PAGE,)),
        ("download urls", str(man["data"]["urls"]), (ENG_PAGE,)),
        ("http status", str(man["data"]["http_status"]), (ENG_PAGE,)),
        ("numpy version", man["env"]["numpy"], (ENG_PAGE,)),
        ("sklearn version", man["env"]["scikit-learn"], (ENG_PAGE,)),
        ("prereg sha", sha12(man["docs_sha256"]["PREREGISTRATION.md"]), (ENG_PAGE,)),
        ("perm sha", sha12(man["docs_sha256"]["perm-record.md"]), (ENG_PAGE,)),
    ]
    for arm in m4["arms"]:
        a = m4["arms"][arm]
        f.append((f"m4 {arm} mean", f4(a["mean"]), (PLAIN_PAGE if arm == "A2" else ENG_PAGE, ENG_PAGE)))
        f.append((f"m4 {arm} max", f4(a["max"]), (ENG_PAGE,)))
        f.append((f"m4 {arm} min", f4(a["min"]), (ENG_PAGE,)))
    for c in man["cells"]:
        tag = f'{c["group"]}/{c["arm"]}'
        f.append((f"recall {tag}", f4(c["recall_at_tau"]), (ENG_PAGE,)))
        f.append((f"pr-auc {tag}", f4(c["pr_auc"]), (ENG_PAGE,)))
        f.append((f"roc-auc {tag}", f4(c["roc_auc"]), (ENG_PAGE,)))
        f.append((f"tau {tag}", repr(c["tau"]), (ENG_PAGE,)))
    sw, m4g = man["sweep"], man["m4g"]
    rowi = {(r["cell"], r["alpha"]): r for r in sw["rows"]}
    tabi = {(x["arm"], tuple(x["pair"]), x["alpha"]): x for x in sw["ablation"]}
    SWEEP_COLS = ("full__A1", "full__A2", "full__A3", "full__A4", "profile__A4",
                  "dmsnr__A2", "dmsnr__A4")
    PLAIN_SWEEP_CELLS = ("full__A1", "full__A2", "dmsnr__A2")
    PLAIN_SWEEP_ALPHAS = (0.001, 0.01, 0.1)  # the plain page shows three ceilings, not ten
    f += [("mod4 sweep rows", n_i(sw["n_rows"]), (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 ablations", n_i(sw["n_abl"]), (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 cells", str(sw["cells"]), (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 alphas", str(sw["alphas"]), (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 kmax set", sw["kmax_str"], (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 pins", str(man["m4_pins"]), (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 gate checks", str(m4g["checks"]), (ENG_PAGE,)),
          ("mod4 gate pins", str(sw["pins_verified"]), (ENG_PAGE,)),
          ("mod4 undershoot", str(sw["undershoot"]), (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 over alpha", sw["over_alpha_str"], (ENG_PAGE,)),
          ("mod4 p<0.05", sw["p_lt05_str"], (ENG_PAGE,)),
          ("mod4 min p", sw["min_p_str"], (ENG_PAGE,)),
          ("mod4 band", sw["band_str"], (ENG_PAGE,)),
          ("mod4 band test counts", f"{sw['band_fp'][0]}-{sw['band_fp'][1]}", (ENG_PAGE,)),
          ("mod4 band rows", f'{sw["band_n"]} of {sw["n_rows"]}', (ENG_PAGE,)),
          ("mod4 tau rule", sw["tau_rule"], (ENG_PAGE,)),
          ("mod4 qualification", sw["qualification"], (PLAIN_PAGE, ENG_PAGE))]
    for a in sw["alpha_list"]:
        for c in SWEEP_COLS:
            on_plain = c in PLAIN_SWEEP_CELLS and a in PLAIN_SWEEP_ALPHAS
            f.append((f"mod4 recall {c} @ {a}", f4(rowi[(c, a)]["recall"]),
                      (PLAIN_PAGE if on_plain else ENG_PAGE, ENG_PAGE)))
    for arm in ("A2", "A3", "A4"):
        for pair in (("full", "profile"), ("full", "dmsnr"), ("profile", "dmsnr")):
            x = tabi[(arm, pair, sw["alpha_list"][0])]
            f.append((f"mod4 mcn {arm} {'/'.join(pair)} @0.1%", f'{x["a"]} vs {x["b"]}',
                      (PLAIN_PAGE if (arm, pair) == ("A4", ("full", "profile")) else ENG_PAGE, ENG_PAGE)))
            f.append((f"mod4 mcn p {arm} {'/'.join(pair)} @0.1%", pex(x["p"]),
                      (PLAIN_PAGE if (arm, pair) == ("A4", ("full", "profile")) else ENG_PAGE, ENG_PAGE)))
    late = tabi[("A4", ("full", "profile"), sw["alpha_list"][-1])]
    f += [("mod4 mcn A4 full/profile @10%", f'{late["a"]} vs {late["b"]}', (PLAIN_PAGE, ENG_PAGE)),
          ("mod4 mcn p A4 full/profile @10%", pex(late["p"]), (PLAIN_PAGE, ENG_PAGE))]
    hi = rowi[("full__A4", 0.01)]  # the 1% ceiling the label names
    f.append(("m4 wilson full/A4 recall @1%", f'{f4(hi["wil_rec"][0])}-{f4(hi["wil_rec"][1])}', (ENG_PAGE,)))
    return f


def facts(root: pathlib.Path) -> int:
    vend = root / VEND_REL
    pin = json.loads((vend / PIN).read_text(encoding="utf-8"))
    man = _wrap(derive_manifest, vend, pin.get("source_head", ""))
    if isinstance(man, int):
        return man
    pages = {p: (root / "docs" / p).read_text(encoding="utf-8") for p in PAGES}
    rows = derive_facts(man)
    missing = [f'{lab} ({want!r}) missing from {p}' for lab, want, ps in rows for p in ps if want not in pages[p]]
    if missing:
        return _fail("FACT-DRIFT", "; ".join(missing[:12]) + ("" if len(missing) <= 12 else f"; ..+{len(missing) - 12}"))
    print(f"FACT-OK pages={len(PAGES)} facts={len(rows)}")
    return 0


SITE_PINS = ((SITE_FILES[0], (("rows", "data"), ("lock", "lock"), ("best recall", "best"),
                              ("worst recall", "worst"), ("shuffle draws", "m4k"), ("leak auc", "m6"))),
             (SITE_FILES[1], (("rows", "data"), ("lock", "lock"), ("best recall", "best"), ("gates", "gates"))),
             (SITE_FILES[2], (("lock", "lock"), ("best recall", "best"), ("worst recall", "worst"))))


def derive_site(man: dict) -> list:
    """(file, label, expected) - the numerals the nav card, README row and llms.txt entry quote."""
    lock, m4, m6 = man["lock"], man["m4"], man["m6"]
    best = _extreme(man, "recall_at_tau", True)
    worst = _extreme(man, "recall_at_tau", False)
    vals = {"data": n_i(man["data"]["csv_rows"]), "lock": lock_str(lock),
            "best": f4(best["recall_at_tau"]), "worst": f4(worst["recall_at_tau"]),
            "m4k": str(m4["k"]), "m6": f4(m6["test_roc_auc"]), "gates": str(len(man["m2g"]["checks"]) + 2)}
    return [(rel, lab, vals[key]) for rel, pins in SITE_PINS for lab, key in pins]


def site(root: pathlib.Path) -> int:
    vend = root / VEND_REL
    pin = json.loads((vend / PIN).read_text(encoding="utf-8"))
    man = _wrap(derive_manifest, vend, pin.get("source_head", ""))
    if isinstance(man, int):
        return man
    rows = derive_site(man)
    bad = []
    for rel in SITE_FILES:
        p = root / rel
        if not p.is_file():
            return _fail("SITE-DRIFT", f"{rel} is gone")
    text = {rel: (root / rel).read_text(encoding="utf-8") for rel in SITE_FILES}
    for rel, lab, want in rows:
        if want not in text[rel]:
            bad.append(f'{rel}: {lab} ({want!r})')
    if bad:
        return _fail("SITE-DRIFT", "site prose quotes a numeral the receipts do not support: " + "; ".join(bad))
    print(f"SITE-OK files={len(SITE_FILES)} facts={len(rows)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="vendor the HTRU2 pulsar governance audit")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    ap.add_argument("--source", default=str(pathlib.Path.home() / "Projects/htru2-pulsar-governance-audit"),
                    help="path to the local-only audit repo")
    ap.add_argument("--sync-vendor", action="store_true", help="stage the snapshot, write manifest and pin")
    ap.add_argument("--verify-vendor", action="store_true", help="bytes vs SHA256SUMS, pin, HEAD, leak scan, cross-pins")
    ap.add_argument("--check", action="store_true", help="re-derive every manifest claim from the staged bytes")
    ap.add_argument("--facts", action="store_true", help="re-derive every numeral the served pages quote")
    ap.add_argument("--site", action="store_true", help="re-derive every numeral the site prose quotes")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    if a.sync_vendor:
        return sync_vendor(pathlib.Path(a.source).resolve(), root)
    if a.verify_vendor:
        return verify_vendor(root, pathlib.Path(a.source).resolve())
    if a.check:
        return check(root)
    if a.facts:
        return facts(root)
    if a.site:
        return site(root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
