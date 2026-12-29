#!/usr/bin/env python3
"""gates_earth_manifest.py - ERMG: oracle gate for the Earth-reference radio observability manifest.

Sixteen checks over the vendored artifacts, the published pages, the registration
blocks, and the failure ledger; plus one paired mutant pair (NUMERAL-DRIFT proves the
published numerals are receipt-derived, DECISION-FLIP proves the bounded-versus-ideal
rescue counts are decision-honest). Controls run the identical mutant harness on a
pristine copy and must pass.

  gates_earth_manifest.py [--json-out PATH] [--docs DIR]

VENDOR-NO-HEAD: gate verdict files are read for counts only and are never vendored;
this gate re-verifies the head-free tally against freshly read verdicts on every run.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = ROOT / "harness/vendor/earth-radio-manifest"
HOME = pathlib.Path.home()
REPOS = {
    "bl": pathlib.Path(os.environ.get("BL_NARROWBAND_SRC", HOME / "Projects/bl-narrowband-120ly-feasibility-audit")),
    "askap120ly": pathlib.Path(os.environ.get("ASKAP120LY_SRC", HOME / "Projects/askap-gaia-dr4-120ly-anomaly-audit")),
    "racs": pathlib.Path(os.environ.get("RACS_SRC", HOME / "Projects/askap-racs-multiband-stokesv-audit")),
    "scaffold": ROOT,
    "spine": HOME / ".omp/agent",
}
VERDICTS = {"NB1G": ("bl", "nb1g_verdict.json"), "NB2G": ("bl", "nb2g_verdict.json"),
            "NBPG": ("bl", "nbpg_verdict.json"), "M0PG": ("askap120ly", "m0pg_verdict.json")}
FORBIDDEN_KEYS = {"head", "observed_head", "head_sha", "head_commit", "audit_head", "scaffold_head"}
LEDGER_ITEM_COUNT = 9
CHECKS = []


def load(p):
    return json.loads(pathlib.Path(p).read_text())


def add(name, ok, details=""):
    CHECKS.append({"check": name, "ok": bool(ok), "details": str(details)[:300]})


def sci(v):
    return f"{v:.3e}"


def g(v):
    return f"{v:g}"


def keys_of(obj, acc=None):
    acc = set() if acc is None else acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            acc.add(k)
            keys_of(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            keys_of(v, acc)
    return acc


def flip_counts(nb2, mutate=None):
    rows = nb2["recovery_matrix"]
    if mutate:
        rows = mutate(rows)
    out = {}
    for r in rows:
        d = r["distance_ly"]
        f = out.setdefault(d, {"b60": 0, "b300": 0, "i60": 0, "i300": 0, "cells": 0})
        for k, key in (("b60", "flip_bounded_60"), ("b300", "flip_bounded_300"),
                       ("i60", "flip_ideal_60"), ("i300", "flip_ideal_300")):
            f[k] += 1 if r[key] else 0
        f["cells"] += 1
    return out


def run_publish_check(vendor, docs):
    env = dict(os.environ, ERM_VENDOR=str(vendor))
    return subprocess.run([sys.executable, str(ROOT / "src/tools/erm_publish.py"),
                           "--check", "--docs", str(docs)], capture_output=True, text=True, env=env)


def table_rows_ok(text):
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if re.match(r"^\|[\s:|-]+\|$", l) and "-" in l:
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not nxt.startswith("|") or re.match(r"^\|[\s:|-]+\|$", nxt):
                return False, i + 1
    return True, 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out")
    ap.add_argument("--docs", default=str(ROOT / "docs"))
    args = ap.parse_args()
    docs = pathlib.Path(args.docs)
    eng = (docs / "engineering/earth-radio-observability-manifest.md").read_text()
    plain = (docs / "plain-english/earth-radio-observability-manifest.md").read_text()
    nb1 = load(VEND / "nb1_feasibility_receipt.json")
    nb2 = load(VEND / "nb2_drift_recovery_receipt.json")
    m0 = load(VEND / "m0_feasibility_receipt.json")
    tally = load(VEND / "gate_tally.json")["gates"]
    ledger = load(VEND / "ledger.json")["anchors"]
    figman = load(VEND / "erm_fig_manifest.json")

    # 1 vendor sums
    sums = {}
    for l in (VEND / "SHA256SUMS").read_text().splitlines():
        sha, name = l.split()
        sums[name] = sha
    disk = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(VEND.iterdir()) if p.name != "SHA256SUMS"}
    add("vendor-sums-verify", sums == disk, sorted(set(sums) ^ set(disk)))

    # 2 vendor head-free
    bad_keys = set()
    for name in disk:
        if name.endswith(".json") and name != "ledger.json":
            bad_keys |= {k for k in keys_of(load(VEND / name)) if k.lower() in FORBIDDEN_KEYS}
    add("vendor-head-free", not bad_keys, sorted(bad_keys))

    # 3 byte-identical to source receipts
    drift = []
    for name, repo in (("nb1_feasibility_receipt.json", "bl"), ("nb2_drift_recovery_receipt.json", "bl"),
                       ("m0_feasibility_receipt.json", "askap120ly")):
        src = REPOS[repo] / "run/receipts" / name
        if not src.exists() or src.read_bytes() != (VEND / name).read_bytes():
            drift.append(name)
    add("vendor-byte-identical-to-source", not drift, drift)

    # 4 tally consistent with freshly read verdicts
    bad = []
    for art, (repo, fname) in VERDICTS.items():
        v = load(REPOS[repo] / "run/receipts" / fname)
        t = tally[art]
        checks, failed = len(v["checks"]), sum(1 for c in v["checks"] if not c.get("ok", True))
        co = v.get("controls_ok")
        mc = v.get("mutants_caught")
        pm = v.get("paired_mutants", len(v.get("mutants", [])))
        if (t["checks"], t["checks_failed"]) != (checks, failed):
            bad.append(f"{art}:checks")
        co_n = co if isinstance(co, int) else (len(co) if co else None)
        mc_n = mc if isinstance(mc, int) else (len(mc) if mc else None)
        if t["controls_ok"] != co_n:
            bad.append(f"{art}:controls")
        if t["mutants_caught"] != mc_n:
            bad.append(f"{art}:mutants")
        if t["paired_mutants"] != pm:
            bad.append(f"{art}:paired")
    add("tally-consistent-verdicts", not bad, bad)

    # 5 published pages byte-reproduce
    r = run_publish_check(VEND, docs)
    add("publish-check-byte-reproduces", r.returncode == 0, r.stdout[-200:] or r.stderr[-200:])

    # 6 figure digests
    r = subprocess.run([sys.executable, str(ROOT / "src/tools/erm_figures.py"), "--check"],
                       capture_output=True, text=True)
    fig_ok = r.returncode == 0
    for e in figman["figures"]:
        out = ROOT / "docs/assets/earth-radio-manifest" / e["name"]
        if hashlib.sha256(out.read_bytes()).hexdigest() != e["sha256"] or out.stat().st_size != e["bytes"]:
            fig_ok = False
    add("figure-digests", fig_ok, r.stdout[-120:])

    # 7 ledger anchors exist
    bad = []
    for key, a in ledger.items():
        repo = REPOS.get(a["repo"])
        r = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", a["sha"] + "^{commit}"],
                           capture_output=True)
        if r.returncode != 0:
            bad.append(f"{key}@{a['sha']}")
    add("ledger-anchors-exist", not bad, bad)

    # 8 ledger section complete on both tracks
    sec = eng.split("## Failure ledger", 1)[1].split("\n## ", 1)[0]
    items = re.findall(r"^(\d+)\. .+", sec, re.M)
    commit_lines = re.findall(r"Commits: (.+?); guard:", sec)
    anchor_pairs = {(a2["repo"], a2["sha"]) for a2 in ledger.values()}
    rendered = {(t.split("@")[0], t.split("@")[1])
                for cl in commit_lines for t in (x.strip("`") for x in cl.split(", ")) if "@" in t}
    ok = (len(items) == LEDGER_ITEM_COUNT == len(commit_lines)
          and rendered == anchor_pairs & rendered and len(rendered) == len(anchor_pairs)
          and "engineering ledger" in plain)
    add("ledger-section-complete", ok, f"eng={len(items)} commits={len(commit_lines)}")

    # 9 table rows law
    t1, l1 = table_rows_ok(eng)
    t2, l2 = table_rows_ok(plain)
    add("table-rows-law-pages", t1 and t2, f"eng@{l1} plain@{l2}")

    # 10 placeholders
    tok = re.findall(r"\{\{[A-Za-z_]+\}\}", eng + plain, re.I)
    add("no-unresolved-placeholders", not tok, tok)

    # 11 decision honesty
    fl = flip_counts(nb2)
    rows_ok = all(f"| {g(d)} | {f['cells']} | {f['b60']} | {f['b300']} | {f['i60']} | {f['i300']} |" in eng
                  for d, f in sorted(fl.items()))
    ok = (f"`{m0['m0_feasibility_decision']}`" in eng and rows_ok
          and "OBSERVED_DETECTION" not in eng + plain
          and "not evidence of absence" in plain)
    add("decision-honesty", ok, "decision+flip rows+vocabulary")

    # 12 headline table parity (independent re-derivation)
    head = {r["distance_ly"]: r for r in m0["headline"]}
    dmin = min(head)
    bad = []
    for d in sorted(head):
        h = head[d]
        row = (f"| {g(d)} | x{g((d / dmin) ** 2)} | {sci(h['max_aggregate_flux_mjy'])} | "
               f"{sci(h['max_single_transmitter_flux_mjy'])} | {sci(h['required_eirp_w_duty_1_288mhz'])} | "
               f"{sci(h['aggregate_shortfall_ratio'])} |")
        if row not in eng:
            bad.append(g(d))
    add("headline-table-parity", not bad, bad)

    # 13 gate-counts parity
    bad = [name for name, t in sorted(tally.items())
           if f"| {t['artifact']} | {t['checks']} | {t['checks_failed']} |" not in eng]
    add("gate-counts-parity", not bad, bad)

    # 14 path leaks
    leaks = [s for s in ("/home/", ".omp", "/tmp/")
             if s in eng + plain + (docs / "llms.txt").read_text()
             + (docs / "index.html").read_text()
             + "".join((VEND / n).read_text() for n in disk)]
    add("path-leaks-zero", not leaks, leaks)

    # 15 registration
    llms = (docs / "llms.txt").read_text()
    idx = (docs / "index.html").read_text()
    ok = (llms.count("earth-radio-manifest") == 2 == idx.count("earth-radio-manifest")
          and "../engineering/" in plain and "../plain-english/" in eng
          and "../assets/earth-radio-manifest/erm_detectability_ladder.png" in eng
          and "<img" not in eng and "<img" not in plain)
    add("index-registration", ok, f"llms={llms.count('earth-radio-manifest')} idx={idx.count('earth-radio-manifest')}")

    # 16 figure manifest page parity
    bad = [e["name"] for e in figman["figures"]
           if f"`{e['name']}` {e['width_px']}x{e['height_px']} @ {e['dpi']} dpi" not in eng]
    add("figure-manifest-page-parity", not bad, bad)

    # paired mutants + controls
    controls, mutants = [], []
    with tempfile.TemporaryDirectory() as td:
        tdp = pathlib.Path(td)
        docs_c = tdp / "docs"
        shutil.copytree(docs, docs_c)

        def vend_copy(mutate):
            d = tdp / ("v" + str(len(controls) + len(mutants)))
            shutil.copytree(VEND, d)
            if mutate:
                mutate(d)
            return d

        def flip_ideal_zero(d):
            p = d / "nb2_drift_recovery_receipt.json"
            j = json.loads(p.read_text())
            for r in j["recovery_matrix"]:
                r["flip_ideal_300"] = False
                r["flip_ideal_60"] = False
            p.write_text(json.dumps(j))

        def drift_eirp(d):
            p = d / "m0_feasibility_receipt.json"
            j = json.loads(p.read_text())
            j["headline"][0]["required_eirp_w_duty_1_288mhz"] *= 1.001
            p.write_text(json.dumps(j))

        r = run_publish_check(vend_copy(None), docs_c)
        controls.append({"control": "NUMERAL-DRIFT", "ok": r.returncode == 0, "why": "pristine-re-render-matches"})
        r = run_publish_check(vend_copy(drift_eirp), docs_c)
        caught = r.returncode == 1 and "earth-radio-observability-manifest.md" in r.stdout
        mutants.append({"name": "NUMERAL-DRIFT", "expected": "published numerals must move with receipt",
                        "caught": caught, "why": "numeral-drift:receipt-eirp-perturbation"})

        r = run_publish_check(vend_copy(None), docs_c)
        controls.append({"control": "DECISION-FLIP", "ok": r.returncode == 0, "why": "pristine-re-render-matches"})
        r = run_publish_check(vend_copy(flip_ideal_zero), docs_c)
        caught = r.returncode == 1 and "earth-radio-observability-manifest.md" in r.stdout
        mutants.append({"name": "DECISION-FLIP", "expected": "rescue counts must move with decision cells",
                        "caught": caught, "why": "decision-flip:ideal-flip-cleared"})

    add("controls-accepted", all(c["ok"] for c in controls), controls)
    add("mutants-refused", all(m["caught"] for m in mutants), mutants)

    passed = sum(1 for c in CHECKS if c["ok"])
    verdict = {
        "artifact": "ERMG", "checks": CHECKS, "checks_run": len(CHECKS),
        "checks_failed": len(CHECKS) - passed,
        "verdict": "PASS" if passed == len(CHECKS) else "FAIL",
        "controls_ok": [c["control"] for c in controls if c["ok"]],
        "mutants": mutants, "mutants_caught": [m["name"] for m in mutants if m["caught"]],
        "paired_mutants": len(mutants),
    }
    out = json.dumps(verdict, indent=2)
    if args.json_out:
        pathlib.Path(args.json_out).write_text(out + "\n")
    print(out)
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
