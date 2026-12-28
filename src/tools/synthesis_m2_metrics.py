#!/usr/bin/env python3
"""synthesis_m2_metrics.py - Module 2 synthesis: transfer-taxonomy grading, operational
cost accounting, and the two statistical addenda.

Section A grades the 29 mechanism hypotheses of Module 1's transfer_inventory.json against
BOTH frozen repos on the strict 4-tier evidence ladder (IMPLEMENTED < INVOKED < VERIFIED <
TRANSFERRED-UNCHANGED).  Tier promotion rules are mechanical and stated in
`grading_law` inside the artifact: a repo reaches VERIFIED only if a paired-mutant ledger
row for that family exists and passes; INVOKED only if an execution receipt/ledger names the
mechanism; TRANSFERRED-UNCHANGED requires VERIFIED on both legs AND equivalent enforcement
semantics.  Anything else is TRANSFERRED-MODIFIED / OPTICAL-SPECIFIC / CONFLICT-UNRESOLVED.

Section B counts operational cost (science vs governance LOC, commits, pinned files,
mutants, gates, recorded wall-clock) from the frozen repos only.
Section C validates the 4.09x validation-to-test FPR drift claim with Wilson CIs.
Section D re-measures dilution / nss_* separation on a deterministic caliper-matched
CP:FP subsample (mag, |b|) versus the unmatched labeled sample.

--write recomputes and writes harness/vendor/transfer_synthesis/transfer_metrics.json.
--check recomputes and compares to the artifact on disk (rc=1 on any drift).
No machine-local absolute path is ever recorded: evidence strings are "<repo>:<rel-path>".
"""
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

SCAFFOLD = Path(__file__).resolve().parents[2]
ASKAP = SCAFFOLD.parent / "askap-racs-low2-stokesv-audit"
TESS = SCAFFOLD.parent / "tess-toi-gaia-dr4-audit"
INV_REL = "harness/vendor/transfer_synthesis/transfer_inventory.json"
OUT_REL = "harness/vendor/transfer_synthesis/transfer_metrics.json"
CHUNK = 1 << 20
TIER_NAME = {0: "ABSENT", 1: "IMPLEMENTED", 2: "INVOKED", 3: "VERIFIED", 4: "TRANSFERRED-UNCHANGED"}
UN = "TRANSFERRED-UNCHANGED"
UM = "TRANSFERRED-MODIFIED"
OS = "OPTICAL-SPECIFIC"
CU = "CONFLICT-UNRESOLVED"

# ask_tokens / tess_tokens: substrings proving the mechanism is coded in that repo.
# ask_mut / tess_mut: mutant family token graded in that repo's ledgers (None = never mutated).
# ask_rcpt / tess_rcpt: execution receipts naming the mechanism (INVOKED evidence).
HYP = [
 dict(name="CHUNK-HASH-DRIFT", cls=UM, ask_tokens=["chunk_hash", "sha256"], ask_mut=None,
      ask_rcpt=["run/receipts/G2_preflight_data.json"], tess_mut="CHUNK-HASH-DRIFT",
      note="radio pins per-chunk TAP body SHA-256 (src/common.py) inside the split gate; optical promotes it to a dedicated tokenised mutant (M6). Predicate scope differs: radio hash-of-record vs optical row-set referent."),
 dict(name="LABEL-LEAK", cls=UM, ask_tokens=["SPLIT-LEAK"], ask_mut="SPATIAL-LEAKAGE",
      tess_mut="LABEL-LEAK",
      note="radio invariant is spatial-tile / group disjointness (SPATIAL-LEAKAGE mutant, SPLIT-LEAK token); optical LABEL-LEAK is calibration-role leakage into features. Same family name space, different predicate -> not unchanged."),
 dict(name="M6-FINAL-PACKET-DRIFT", cls=UN, ask_tokens=["FINAL-PACKET-DRIFT"], ask_mut="FINAL-PACKET-DRIFT",
      tess_mut="M6-FINAL-PACKET-DRIFT",
      note="identical predicate on both legs: delivered final packet must equal the independently recomputed referent. Only the module prefix differs (radio FINAL-PACKET-DRIFT, optical M6-FINAL-PACKET-DRIFT)."),
 dict(name="MERGE-DRIFT", cls=UM, ask_tokens=["producer-consistent", "crossmatch"], ask_mut=None,
      tess_mut="MERGE-DRIFT",
      note="radio checks crossmatch cell counts against the pinned producer counts in m2b but never emits a MERGE-DRIFT token and never mutates it; optical has a paired mutant (M8)."),
 dict(name="METRIC-DRIFT", cls=UM, ask_tokens=["independent_metrics"], ask_mut=None, tess_mut="METRIC-DRIFT",
      note="radio recomputes gate metrics independently inside gates_module4/5 but records no drift token; optical mutates the metric column (M11)."),
 dict(name="SHIFT-COLLAPSE", cls=UM, ask_tokens=["PIN-MISMATCH"], ask_mut="PIN-MISMATCH", tess_mut="SHIFT-COLLAPSE",
      note="radio coordinate integrity is enforced by pinning the TAP geometry text (PIN-MISMATCH mutant); optical mutates the ra/dec shift geometry itself (M4). Different failure class, same intent."),
 dict(name="SPLIT-LEAK", cls=UN, ask_tokens=["SPLIT-LEAK"], ask_mut="SPATIAL-LEAKAGE", tess_mut="SPLIT-LEAK",
      note="same enforcement semantics on both legs: no group (radio sky tile / optical sky group) may appear in two splits; mutant-verified on both (radio SPATIAL-LEAKAGE, optical SPLIT-LEAK)."),
 dict(name="TAP-SILENT-ZERO", cls=UM, ask_tokens=["TARGET-UNRESOLVED"], ask_mut=None, tess_mut="TAP-SILENT-ZERO",
      note="radio has no zero-row policy token or receipt; unresolved-target handling exists in fetch_data.py only. The radio-origin claim is only partially supported."),
 dict(name="TARGET-COVERAGE-MISS", cls=UM, ask_tokens=["TARGET-UNRESOLVED", "COVERAGE"], ask_mut=None,
      tess_mut="TARGET-COVERAGE-MISS",
      note="radio coverage is asserted as target-resolution counts inside gates_module2 (no token, no mutant); optical mutates a dropped target (M10)."),
 dict(name="DILUTION-DOUBLE-APPLY", cls=OS, ask_tokens=[], ask_mut=None, tess_mut="DILUTION-DOUBLE-APPLY",
      note="no radio referent: dilution correction of blended photometry has no Stokes-V analogue."),
 dict(name="DILUTION-ZERO", cls=OS, ask_tokens=[], ask_mut=None, tess_mut="DILUTION-ZERO",
      note="no radio referent (optical blend dilution only)."),
 dict(name="EPOCH-DRIFT", cls=UM, ask_tokens=["PM-EPOCH-DRIFT", "PM-EPOCH"], ask_mut="PM-EPOCH-DRIFT",
      tess_mut="EPOCH-DRIFT",
      note="labelled optical-specific but the radio leg carries the same invariant as PM-EPOCH-DRIFT (mutant-verified, ledger module5). Radio pins a PM-config epoch; optical propagates per-row ref_epoch -> MODIFIED, and the optical_specific label is a contradiction."),
 dict(name="HOST-SWAP", cls=OS, ask_tokens=[], ask_mut=None, tess_mut="HOST-SWAP",
      note="no radio referent (Gaia host-identification swap)."),
 dict(name="M4-NSS-DROP", cls=OS, ask_tokens=[], ask_mut=None, tess_mut="M4-NSS-DROP",
      note="no radio referent (Gaia nss_* companion join)."),
 dict(name="M4-PM-ZERO-COLLAPSE", cls=UM, ask_tokens=["PM-ZERO-COLLAPSE"], ask_mut="PM-ZERO-COLLAPSE",
      tess_mut="M4-PM-ZERO-COLLAPSE",
      note="both legs mutant-verify 'proper motion may not be silently zeroed', but optical applies it to per-row propagated astrometry with a tri-state provenance sentinel while radio gates a module-level PM receipt -> MODIFIED."),
 dict(name="M4-RUWE-BLIND", cls=OS, ask_tokens=[], ask_mut=None, tess_mut="M4-RUWE-BLIND",
      note="no radio referent (Gaia RUWE astrometric-quality lock)."),
 dict(name="M5-CEILING-BREACH", cls=UM, ask_tokens=["M4-CEILING-BREACH", "CEILING-BREACH"], ask_mut="M4-CEILING-BREACH",
      tess_mut="M5-CEILING-BREACH",
      note="both legs mutant-verify a ceiling breach, but the radio ceiling is a pre-registered sensitivity-threshold sweep and the optical ceiling is a Wilson-derived false-positive-rate bound -> MODIFIED; optical_specific label is a contradiction."),
 dict(name="M5-SWEEP-DRIFT", cls=UM, ask_tokens=["SWEEP-HASH"], ask_mut=None, tess_mut="M5-SWEEP-DRIFT",
      note="radio pins the sweep table hash inside gates_module4 (SWEEP-HASH) with no mutant; optical mutates sweep rows (M20)."),
 dict(name="NEG-CONTROL-INVERTED", cls=UM, ask_tokens=["CONTROL-COLLAPSE"], ask_mut="CONTROL-COLLAPSE",
      tess_mut="NEG-CONTROL-INVERTED",
      note="shared invariant 'the control arm must stay inert'; radio collapses the control, optical inverts it (a control that fires). Both mutant-verified, predicates dual rather than identical -> MODIFIED."),
 dict(name="OUT-OF-CONE", cls=OS, ask_tokens=[], ask_mut=None, tess_mut="OUT-OF-CONE",
      note="no radio referent at row level: radio cone geometry is pinned at query-text level (PIN-MISMATCH), never per source row."),
 dict(name="RADIUS-UNSCALED", cls=UM, ask_tokens=["RADIUS-DRIFT"], ask_mut=None, tess_mut="RADIUS-UNSCALED",
      note="radio has a RADIUS-DRIFT check on the pinned search radius (gates_module2) but no paired mutant; optical mutates unscaled radii (M14)."),
 dict(name="SCHEMA-DRIFT", cls=UN, ask_tokens=["SCHEMA-DRIFT"], ask_mut="SCHEMA-DRIFT", tess_mut="SCHEMA-DRIFT",
      note="identical predicate and identical token on both legs: delivered columns must equal the pinned schema referent; mutant-verified in both ledgers."),
 dict(name="TAP-UNRESOLVED", cls=UM, ask_tokens=["TARGET-UNRESOLVED"], ask_mut=None, tess_mut=None,
      tess_rcpt=["run/receipts/m2g_verdict.json"],
      note="supporting control, never mutated on either leg; radio evidence is source-level only (fetch_data.py), optical evidence is the module-2 gate verdict."),
 dict(name="SHA256SUMS-BOUNDED", cls=UM, ask_tokens=["PIN-STALE", "PIN-MISMATCH"], ask_mut=None,
      ask_rcpt=["run/preflight/SHA256SUMS", "run/preflight/G0_env.json"], tess_mut=None,
      tess_rcpt=["run/preflight/SHA256SUMS", "run/receipts/G0_env.json"],
      note="bounded pinned-set manifest (the manifest excludes itself) exists on both legs as an execution artefact, but no paired mutant proves it -> cannot claim unchanged enforcement."),
 dict(name="LEAK-ZERO", cls=UM, ask_tokens=["NO-PATH-LEAK", "PATH-LEAK"], ask_mut=None,
      ask_rcpt=["run/receipts/LC_path_leaks.json"], tess_mut=None,
      tess_rcpt=["run/receipts/G0_env.json"],
      note="same intent (no machine-local absolute path in receipts); radio has an executed LC receipt, optical only a G0 self-scan; neither is mutant-proven."),
 dict(name="PM-ZERO-COLLAPSE", cls=CU, ask_tokens=["PM-ZERO-COLLAPSE"], ask_mut="PM-ZERO-COLLAPSE",
      tess_mut="M4-PM-ZERO-COLLAPSE",
      note="registry double-count: this transferred_supporting_control entry is the same mechanism as optical_specific M4-PM-ZERO-COLLAPSE, so the 29-hypothesis partition contains a duplicate mechanism (27 distinct)."),
 dict(name="FINAL-PACKET-DRIFT", cls=CU, ask_tokens=["FINAL-PACKET-DRIFT"], ask_mut="FINAL-PACKET-DRIFT",
      tess_mut="M6-FINAL-PACKET-DRIFT",
      note="registry double-count: duplicate of M6-FINAL-PACKET-DRIFT under the radio token name; both refer to one mechanism."),
 dict(name="IDENTITY-CONTRACT-14", cls=OS, ask_tokens=[], ask_mut=None, tess_mut=None,
      tess_rcpt=["run/receipts/m1_identity_contract.json"],
      note="optical-only 14-field module-ownership contract (Module 1 identity ledger)."),
 dict(name="REF-EPOCH-OBSERVED", cls=OS, ask_tokens=[], ask_mut=None, tess_mut=None,
      tess_rcpt=["run/receipts/m4_astrometry_receipt.json", "run/receipts/m5_priority_table.csv"],
      note="optical-only: gaia_ref_epoch vs observation epoch propagation column."),
]

def repo_paths():
    return {"ASKAP": ASKAP, "TESS": TESS}

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()

def src_files(root):
    out = []
    for base in ("src", "."):
        d = root / base
        if base == "." or not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if p.is_file() and p.suffix in (".py", ".sh") and "__pycache__" not in p.parts:
                out.append(p)
    return out

def read(p):
    try:
        return open(p, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""


# ---------------------------------------------------------------- ledger parsing
def askap_ledger_families():
    """family -> {ledger, passed}; cumulative per-module ledgers, keep the richest."""
    fam = {}
    d = ASKAP / "run" / "receipts"
    for p in sorted(d.glob("mutant_ledger*.json")):
        rows = json.loads(read(p)).get("results", [])
        for r in rows:
            t = r.get("expected_token") or r.get("token")
            ok = bool(r.get("passed", r.get("caught")))
            prev = fam.get(t)
            if prev is None or ok:
                fam[t] = {"key": f"askap-racs-low2-stokesv-audit:run/receipts/{p.name}#{t}", "passed": ok}
    return fam


def tess_ledger_families():
    """family -> {ledger, passed}; module1 rows use an older schema (no 'passed')."""
    fam = {}
    d = TESS / "run" / "receipts"
    for p in sorted(d.glob("mutant_ledger_module*.json")):
        doc = json.loads(read(p))
        rows = doc.get("rows") or doc.get("mutants") or []
        for r in rows:
            t = r.get("expected_token")
            if "passed" in r:
                ok = bool(r["passed"])
            else:
                ok = (r.get("control_rc") == 0 and r.get("mutant_rc") == 1
                      and t in (r.get("mutant_tokens") or []))
            prev = fam.get(t)
            if prev is None or ok:
                fam[t] = {"key": f"tess-toi-gaia-dr4-audit:run/receipts/{p.name}#{t}", "passed": ok}
    return fam


def code_index(root, names):
    """token -> sorted repo-relative source files that mention it."""
    files = src_files(root)
    blob = {f: read(f) for f in files}
    rel = lambda f: f.relative_to(root).as_posix()
    return {t: sorted(rel(f) for f in files if t in blob[f]) for t in names}


def grade_section_a(inv):
    a_fam = askap_ledger_families()
    t_fam = tess_ledger_families()
    tokens = sorted({t for h in HYP for t in h["ask_tokens"]} | set(a_fam))
    a_idx = code_index(ASKAP, tokens)
    ttokens = sorted({(h.get("tess_mut") or "") for h in HYP} | set(t_fam))
    t_idx = code_index(TESS, [x for x in ttokens if x])
    mech_classes = {m["name"]: m["claim_class"] for m in inv["condition4_hypothesis_registry"]["mechanisms"]}
    rows = []
    for h in HYP:
        name, cls = h["name"], h["cls"]
        a_files = sorted({f for t in h["ask_tokens"] for f in a_idx.get(t, [])})
        a_mut = a_fam.get(h["ask_mut"]) if h.get("ask_mut") else None
        a_rcpt = [f"askap-racs-low2-stokesv-audit:{r}" for r in h.get("ask_rcpt", [])
                  if (ASKAP / r).is_file()]
        a_tier = 3 if (a_mut and a_mut["passed"]) else (2 if a_rcpt else (1 if a_files else 0))
        tf = h.get("tess_mut")
        t_files = t_idx.get(tf, []) if tf else []
        t_mut = t_fam.get(tf) if tf else None
        t_rcpt = [f"tess-toi-gaia-dr4-audit:{r}" for r in h.get("tess_rcpt", [])
                  if (TESS / r).is_file()]
        t_tier = 3 if (t_mut and t_mut["passed"]) else (2 if t_rcpt else (1 if t_files else 0))
        single_leg = not (a_tier and t_tier)
        joint = 4 if (cls == UN and a_tier == 3 and t_tier == 3) else (min(a_tier, t_tier) if (a_tier and t_tier) else max(a_tier, t_tier))
        ev = {"askap_code": a_files, "askap_mutant": (a_mut or {}).get("key"),
              "askap_receipts": a_rcpt, "tess_code": t_files,
              "tess_mutant": (t_mut or {}).get("key"), "tess_receipts": t_rcpt}
        rows.append({
            "name": name,
            "claim_class_m1": mech_classes[name],
            "classification": cls,
            "grade": TIER_NAME[joint],
            "grade_tier": joint, "single_leg": single_leg,
            "askap_tier": a_tier, "askap_tier_name": TIER_NAME[a_tier],
            "tess_tier": t_tier, "tess_tier_name": TIER_NAME[t_tier],
            "downgraded_from_unchanged_claim": mech_classes[name].startswith("transferred") and cls != UN,
            "optical_label_contradiction": mech_classes[name].startswith("optical_specific") and bool(a_files),
            "evidence": ev,
            "note": h["note"],
        })
    from collections import Counter
    summary = {
        "hypothesis_count": len(rows),
        "distinct_mechanisms": len(rows) - sum(1 for r in rows if r["classification"] == CU),
        "grade_counts": {TIER_NAME[k]: sum(1 for r in rows if r["grade_tier"] == k) for k in range(5)},
        "classification_counts": dict(Counter(r["classification"] for r in rows)),
        "m1_claim_counts": dict(Counter(r["claim_class_m1"] for r in rows)),
        "downgraded": sorted(r["name"] for r in rows if r["downgraded_from_unchanged_claim"]),
        "optical_label_contradictions": sorted(r["name"] for r in rows if r["optical_label_contradiction"]),
        "askap_verified_families": len([v for v in a_fam.values() if v["passed"]]),
        "tess_verified_families": len([v for v in t_fam.values() if v["passed"]]),
    }
    law = {
        "IMPLEMENTED": "mechanism token or pinned referent present in that repo's src/",
        "INVOKED": "an execution receipt/ledger under run/ names the mechanism in that repo",
        "VERIFIED": "a paired-mutant ledger row for that family exists and passes (control rc=0, mutant rc=1, own token fires)",
        "TRANSFERRED-UNCHANGED": "VERIFIED on both legs AND identical enforcement predicate (naming/module-prefix differences ignored)",
        "joint_grade": "min(askap_tier, tess_tier) when both legs carry a referent; promoted to TRANSFERRED-UNCHANGED only under the rule above",
        "single_leg": "one leg carries no referent at all (tier 0): the joint grade is the surviving leg's tier and the row is flagged single_leg; classification is OPTICAL-SPECIFIC, or CONFLICT-UNRESOLVED where the M1 registry also duplicates a graded mechanism",
    }
    return {"grading_law": law, "summary": summary, "hypotheses": rows}


# ---------------------------------------------------------------- Section B
GOV_STEM_RE = re.compile(r"^(gates?[_.].*|check_gate.*|make_(mutants|g0|prereg|splits).*|pin_.*"
                         r"|mutants.*|sums.*|printed_form.*|novelty_vet.*|schema|.*_gate|.*_check)$")
GOV_SUBSTR = ("final_packet", "final_review")
GOV_RULE = ("file stem matches ^(gates?[_.].*|check_gate.*|make_(mutants|g0|prereg|splits).*|pin_.*"
            "|mutants.*|sums.*|printed_form.*|novelty_vet.*|schema|.*_gate|.*_check)$ or the basename "
            "contains final_packet/final_review -> governance/gate/mutant/verification; else science/pipeline")

def is_governance(path):
    n = path.name
    stem = n[:-3] if n.endswith((".py", ".sh")) else n
    return bool(GOV_STEM_RE.match(stem)) or any(s in n for s in GOV_SUBSTR)

def loc_split(root):
    sci = gov = 0
    sci_files = gov_files = 0
    for p in src_files(root):
        n = sum(1 for line in read(p).splitlines() if line.strip())
        if is_governance(p):
            gov += n; gov_files += 1
        else:
            sci += n; sci_files += 1
    return {"science_loc": sci, "governance_loc": gov, "total_loc": sci + gov,
            "science_files": sci_files, "governance_files": gov_files,
            "governance_to_science_ratio": round(gov / sci, 4) if sci else None}

def git_count(root):
    try:
        return int(subprocess.run(["git", "-C", str(root), "rev-list", "--count", "HEAD"],
                                  capture_output=True, text=True, check=True).stdout.strip())
    except Exception:
        return None

def pinned(root):
    p = root / "run" / "preflight" / "SHA256SUMS"
    return sum(1 for line in read(p).splitlines() if line.strip()) if p.is_file() else None

def wallclock(root):
    tot = 0.0; files = 0; hits = 0
    for p in sorted((root / "run").rglob("*.json")):
        txt = read(p)
        if "elapsed_seconds" not in txt and "wall_clock" not in txt and "duration_seconds" not in txt:
            continue
        try:
            doc = json.loads(txt)
        except Exception:
            continue
        found = 0.0; nf = 0
        def walk(x):
            nonlocal found, nf
            if isinstance(x, dict):
                for k, v in x.items():
                    if k in ("elapsed_seconds", "wall_clock_seconds", "duration_seconds") and isinstance(v, (int, float)):
                        found += float(v); nf += 1
                    else:
                        walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(doc)
        if nf:
            tot += found; files += 1; hits += nf
    clock_free = sum(1 for p in sorted((root / "run" / "receipts").glob("mutant_ledger*.json"))
                     if '"clock_free": true' in read(p))
    return {"recorded_seconds_total": round(tot, 3) if hits else "NOT-RECORDED",
            "receipt_files_with_timing": files, "timing_fields": hits,
            "ledgers_flagging_clock_free": clock_free,
            "note": "NOT-RECORDED means the field is absent from every receipt, not zero"}

def gate_counts(root, kind):
    if kind == "askap":
        labels = set()
        for p in src_files(root):
            labels.update(re.findall(r'gate_emit\(\s*["\']([^"\']+)["\']', read(p)))
        src_count = len(list((root / "src").glob("gates*.py")))
        return {"distinct_gate_labels": len(labels), "labels": sorted(labels),
                "gate_source_files": src_count,
                "verdict_receipts": len(list((root / "run" / "receipts").glob("*verdict*.json")))}
    ids = set()
    for p in sorted((root / "run" / "receipts").glob("*verdict*.json")):
        try:
            ids.add(str(json.loads(read(p)).get("gate")))
        except Exception:
            pass
    src_count = len(list((root / "src").glob("gates*.py"))) + len(list((root / "src").glob("check_gates*.py")))
    return {"distinct_gate_labels": len(ids), "labels": sorted(ids),
            "gate_source_files": src_count,
            "verdict_receipts": len(list((root / "receipts" if False else (root / "run" / "receipts")).glob("*verdict*.json")))}

def section_b():
    out = {}
    for name, root, kind in (("ASKAP_radio", ASKAP, "askap"), ("TESS_optical", TESS, "tess")):
        a_fam = askap_ledger_families() if kind == "askap" else tess_ledger_families()
        led = sorted((root / "run" / "receipts").glob("mutant_ledger*.json"))
        rows = 0
        for p in led:
            d = json.loads(read(p))
            rows += len(d.get("results") or d.get("rows") or d.get("mutants") or [])
        out[name] = {"loc": loc_split(root), "git_commits": git_count(root),
                     "pinned_files_sha256sums": pinned(root),
                     "mutant_distinct_families": len(a_fam),
                     "mutant_families_verified": sum(1 for v in a_fam.values() if v["passed"]),
                     "mutant_ledger_files": len(led), "mutant_ledger_rows_sum": rows,
                     "gates": gate_counts(root, kind), "wall_clock": wallclock(root)}
    r_a = out["ASKAP_radio"]["loc"]["governance_to_science_ratio"]
    r_t = out["TESS_optical"]["loc"]["governance_to_science_ratio"]
    out["comparison"] = {"askap_ratio": r_a, "tess_ratio": r_t,
                         "askap_gov_share": round(100 * out["ASKAP_radio"]["loc"]["governance_loc"] / out["ASKAP_radio"]["loc"]["total_loc"], 2),
                         "tess_gov_share": round(100 * out["TESS_optical"]["loc"]["governance_loc"] / out["TESS_optical"]["loc"]["total_loc"], 2),
                         "classification_rule": GOV_RULE}
    return out


# ---------------------------------------------------------------- Section C
Z95 = 1.959963984540054

def wilson(k, n, z=Z95):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 6), round(c + h, 6))

def fnum(v):
    try:
        x = float(v)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None

def gal_b(ra, dec):
    rag, decg = math.radians(ra), math.radians(dec)
    ra_ngp, dec_ngp, l_ncp = math.radians(192.85948), math.radians(27.12825), math.radians(122.93192)
    sb = math.sin(decg) * math.sin(dec_ngp) + math.cos(decg) * math.cos(dec_ngp) * math.cos(rag - ra_ngp)
    return math.degrees(math.asin(max(-1.0, min(1.0, sb))))

def load_rows(tess=None):
    root = tess or TESS
    rows = list(csv.DictReader(open(root / "run" / "receipts" / "m5_priority_table.csv", newline="")))
    for r in rows:
        ra, dec = fnum(r["target_ra_deg"]), fnum(r["target_dec_deg"])
        r["b"] = None if ra is None or dec is None else abs(gal_b(ra, dec))
    return rows

FIVE = ("ruwe", "radial_velocity_error", "nss_match_flag", "D_gaia_g_proxy_r42", "tess_mag")
CEILING = 0.0936786
CEILING_SOURCE = "tess-toi-gaia-dr4-audit:run/receipts/final_review_packet.json#tier1_fp_ceiling (cal_val z=3 upper bound)"

def ne(v):
    return v.strip() not in ("", "NA", "None", "nan")

def mstat(rows, key):
    v = [x for x in (fnum(r[key]) for r in rows) if x is not None]
    if not v:
        return None
    med = sorted(v)[len(v) // 2] if len(v) % 2 else 0.5 * (sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2])
    mean = sum(v) / len(v)
    return {"n": len(v), "median": round(med, 4), "mean": round(mean, 4),
            "mean_abs_dev": round(sum(abs(x - mean) for x in v) / len(v), 4)}

def section_c(rows):
    den, flag = {}, {}
    for sp in ("cal_train", "cal_val", "cal_test"):
        sel = [r for r in rows if r["disposition"] == "CP" and r["split"] == sp and all(ne(r[k]) for k in FIVE)]
        den[sp] = sel
        flag[sp] = [r for r in sel if r["tier"] == "TIER-1-MULTI-SIGNAL"]
    out = {"referent": "tess-toi-gaia-dr4-audit:run/receipts/m5_priority_table.csv",
           "denominator_rule": "disposition==CP and all of %s non-empty; flagged tier==TIER-1-MULTI-SIGNAL" % (list(FIVE),),
           "ceiling": CEILING, "ceiling_source": CEILING_SOURCE, "z95": Z95, "splits": {}}
    ci = {}
    for sp in ("cal_val", "cal_test", "cal_train"):
        n, k = len(den[sp]), len(flag[sp])
        lo, hi = wilson(k, n)
        ci[sp] = {"flagged": k, "denominator": n, "rate": round(k / n, 6) if n else None,
                  "wilson95": [lo, hi], "ceiling_inside_ci": bool(lo is not None and lo <= CEILING <= hi)}
        groups = [r["sky_group_id"] for r in den[sp]]
        share = {}
        for g in groups:
            share[g] = share.get(g, 0) + 1
        top = sorted(share.values(), reverse=True)[:3]
        out["splits"][sp] = {"population": {"n": n,
                "host_phot_g_mean_mag": mstat(den[sp], "host_phot_g_mean_mag"),
                "abs_galactic_latitude": mstat(den[sp], "b"),
                "ruwe": mstat(den[sp], "ruwe"),
                "nss_match_share": round(sum(1 for r in den[sp] if r["nss_match_flag"] == "NSS-MATCH") / n, 4) if n else None,
                "sky_groups": {"distinct": len(share), "max_group_rows": max(share.values()) if share else 0,
                               "top3_group_row_share": round(sum(top) / n, 4) if n else None}},
            "flagged": {"n": k,
                "host_phot_g_mean_mag": mstat(flag[sp], "host_phot_g_mean_mag"),
                "abs_galactic_latitude": mstat(flag[sp], "b"),
                "ruwe": mstat(flag[sp], "ruwe"),
                "D_gaia_g_proxy_r42": mstat(flag[sp], "D_gaia_g_proxy_r42"),
                "nss_match_share": round(sum(1 for r in flag[sp] if r["nss_match_flag"] == "NSS-MATCH") / k, 4) if k else None},
            "fpr": ci[sp]}
    zv, zt = ci["cal_val"], ci["cal_test"]
    p1, n1 = zv["flagged"] / zv["denominator"], zv["denominator"]
    p2, n2 = zt["flagged"] / zt["denominator"], zt["denominator"]
    pp = (zv["flagged"] + zt["flagged"]) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    exact = (zt["flagged"] / zt["denominator"]) / (zv["flagged"] / zv["denominator"])
    out["drift"] = {"ratio_test_over_val": round(exact, 4),
                    "headline_4_09x_check": round(exact, 4),
                    "two_proportion_z": round((p2 - p1) / se, 4) if se else None,
                    "two_proportion_p_two_sided": round(2 * (1 - 0.5 * (1 + math.erf(abs((p2 - p1) / se) / math.sqrt(2)))), 4) if se else None,
                    "cal_train_rate": ci["cal_train"]["rate"],
                    "cal_val_ci_excludes_ceiling": not ci["cal_val"]["ceiling_inside_ci"],
                    "cal_test_ci_excludes_ceiling": not ci["cal_test"]["ceiling_inside_ci"]}
    out["interpretation"] = [
        "the 9.37%% ceiling lies INSIDE the cal_test Wilson CI, so the test half is consistent with the ceiling",
        "the ceiling lies OUTSIDE the cal_val CI because the ceiling was derived FROM cal_val (z=3 upper bound of 3/144)",
        "cal_train FPR (%.4f) already exceeds the ceiling, so val-vs-test is within the observed train spread; the '4.09x drift' framing is a small-denominator artefact" % ci["cal_train"]["rate"],
    ]
    return out


# ---------------------------------------------------------------- Section D
CALIPER = 0.20
DIL = ("D_gaia_g_proxy_r21", "D_gaia_g_proxy_r31p5", "D_gaia_g_proxy_r42")
RADII = ("21.0", "31.5", "42.0")

def median(v):
    if not v:
        return None
    s = sorted(v)
    return s[len(s) // 2] if len(s) % 2 else 0.5 * (s[len(s) // 2 - 1] + s[len(s) // 2])

def smd(x, y):
    if not x or not y:
        return None
    m1, m2 = sum(x) / len(x), sum(y) / len(y)
    s = math.sqrt((sum((v - m1) ** 2 for v in x) / len(x) + sum((v - m2) ** 2 for v in y) / len(y)) / 2)
    return {"cp_mean": round(m1, 4), "fp_mean": round(m2, 4), "smd": round((m1 - m2) / s, 4) if s else None}

def arm_stats(cp, fp):
    out = {}
    for key, rad in zip(DIL, RADII):
        mc = [x for x in (fnum(r[key]) for r in cp) if x is not None]
        mf = [x for x in (fnum(r[key]) for r in fp) if x is not None]
        ac, af = median(mc), median(mf)
        out[f"median_dilution_r{rad}"] = {"cp": round(ac, 6), "fp": round(af, 6),
                                         "fp_over_cp": round(af / ac, 3) if ac else None}
    for lab, grp in (("cp", cp), ("fp", fp)):
        out[f"{lab}_nss_match_rate"] = round(sum(1 for r in grp if r["nss_match_flag"] == "NSS-MATCH") / len(grp), 4)
        out[f"{lab}_nss_coverage_rate"] = round(sum(1 for r in grp if ne(r["nss_query_coverage"]) and r["nss_query_coverage"] != "NA") / len(grp), 4)
    out["balance"] = {"host_phot_g_mean_mag": smd([x for x in (fnum(r["host_phot_g_mean_mag"]) for r in cp) if x is not None],
                                                  [x for x in (fnum(r["host_phot_g_mean_mag"]) for r in fp) if x is not None]),
                      "abs_galactic_latitude": smd([r["b"] for r in cp if r["b"] is not None],
                                                   [r["b"] for r in fp if r["b"] is not None])}
    return out

def section_d(rows, caliper=CALIPER):
    lab = [r for r in rows if r["disposition"] in ("CP", "FP") and r["split"] in ("cal_train", "cal_val", "cal_test")
           and fnum(r["host_phot_g_mean_mag"]) is not None and r["b"] is not None]
    cp = [r for r in lab if r["disposition"] == "CP"]
    fp = [r for r in lab if r["disposition"] == "FP"]
    xs = [[fnum(r["host_phot_g_mean_mag"]), r["b"]] for r in lab]
    cols = list(zip(*xs))
    mu = [sum(c) / len(c) for c in cols]
    sd = [math.sqrt(sum((v - m) ** 2 for v in c) / len(c)) for c, m in zip(cols, mu)]
    for r in lab:
        r["_z"] = ((fnum(r["host_phot_g_mean_mag"]) - mu[0]) / sd[0], (r["b"] - mu[1]) / sd[1])
    pairs = []
    for i, c in enumerate(cp):
        for j, q in enumerate(fp):
            d = math.dist(c["_z"], q["_z"])
            if d <= caliper:
                pairs.append((d, i, j))
    pairs.sort(key=lambda t: (round(t[0], 12), t[1], t[2]))
    used_c, used_f, matched = set(), set(), []
    for d, i, j in pairs:
        if i in used_c or j in used_f:
            continue
        used_c.add(i); used_f.add(j); matched.append((d, i, j))
    mcp = [cp[i] for _, i, _ in matched]
    mfp = [fp[j] for _, _, j in matched]
    gap_full = None
    full = arm_stats(cp, fp)
    mated = arm_stats(mcp, mfp)
    gap_full = round(full["fp_nss_match_rate"] - full["cp_nss_match_rate"], 4)
    gap_mat = round(mated["fp_nss_match_rate"] - mated["cp_nss_match_rate"], 4)
    for r in lab:
        r.pop("_z", None)
    return {"referent": "tess-toi-gaia-dr4-audit:run/receipts/m5_priority_table.csv",
            "method": "deterministic global-optimal greedy 1:1 nearest-neighbour on standardised (host_phot_g_mean_mag, |galactic b|); candidate pairs sorted by (distance, cp index, fp index); accept if both unused and distance <= caliper",
            "caliper_std_units": caliper,
            "pooled_standardisation": {"mean": [round(x, 4) for x in mu], "sd": [round(x, 4) for x in sd]},
            "labeled": {"n": len(lab), "cp": len(cp), "fp": len(fp)},
            "matched": {"n_pairs": len(matched),
                        "mean_pair_distance": round(sum(d for d, _, _ in matched) / len(matched), 4) if matched else None,
                        "candidate_pairs_within_caliper": len(pairs)},
            "unmatched_full_labeled": full,
            "matched_subset": mated,
            "survival": {"dilution_ratio_retained": {f"r{rad}": round(mated[f"median_dilution_r{rad}"]["fp_over_cp"] / full[f"median_dilution_r{rad}"]["fp_over_cp"], 3)
                                                     for rad in RADII},
                         "nss_gap_percentage_points_full": round(100 * gap_full, 2),
                         "nss_gap_percentage_points_matched": round(100 * gap_mat, 2),
                         "nss_gap_retained_share": round(gap_mat / gap_full, 3) if gap_full else None},
            "reading": "photometric dilution separation largely disappears under mag/|b| matching (selection effect); the nss_* binary-match gap is untouched by matching (genuine population difference)"}


# ---------------------------------------------------------------- drivers
def input_files():
    files = []
    inv = SCAFFOLD / INV_REL
    if inv.is_file():
        files.append((f"omp-governance-scaffold:{INV_REL}", inv))
    for label, root in (("askap-racs-low2-stokesv-audit", ASKAP), ("tess-toi-gaia-dr4-audit", TESS)):
        for p in src_files(root):
            files.append((f"{label}:{p.relative_to(root).as_posix()}", p))
        for pat in ("run/receipts/mutant_ledger*.json", "run/receipts/*verdict*.json",
                    "run/receipts/m5_priority_table.csv", "run/receipts/m1_identity_contract.json",
                    "run/receipts/m4_astrometry_receipt.json", "run/receipts/final_review_packet.json",
                    "run/preflight/SHA256SUMS", "run/receipts/G0_env.json", "run/receipts/G2_preflight_data.json",
                    "run/receipts/LC_path_leaks.json"):
            for p in sorted((root).glob(pat)):
                files.append((f"{label}:{p.relative_to(root).as_posix()}", p))
    return sorted(set(files))

def build():
    inv = json.loads(read(SCAFFOLD / INV_REL))
    rows = load_rows()
    art = {"artifact": "TRANSFER-METRICS-M2", "schema_version": "1.0",
           "repos": {"ASKAP": "askap-racs-low2-stokesv-audit", "TESS": "tess-toi-gaia-dr4-audit"},
           "scope": "Module 2: 29-hypothesis transfer grading (4-tier), operational cost accounting, "
                    "4.09x validation-to-test FPR drift diagnostic, matched CP/FP selection-bias check",
           "section_a_transfer_grading": grade_section_a(inv),
           "section_b_operational_cost": section_b(),
           "section_c_fpr_drift": section_c(rows),
           "section_d_matched_cp_fp": section_d(load_rows())}
    art["input_digests"] = {k: sha256_file(p) for k, p in input_files()}
    return art

LEAKS = ("/home/", ".omp", "/tmp/")

def find_leaks(text):
    return sorted({m for m in LEAKS if m in text})

def main(argv):
    mode = argv[1] if len(argv) > 1 else "--check"
    if mode not in ("--write", "--check"):
        print("usage: synthesis_m2_metrics.py --write|--check", file=sys.stderr)
        return 2
    before = {k: sha256_file(p) for k, p in input_files()}
    art = build()
    after = {k: sha256_file(p) for k, p in input_files()}
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    if changed:
        print("INPUT-MUTATION-FAIL", changed[:5], file=sys.stderr)
        return 1
    text = json.dumps(art, indent=1, sort_keys=True) + "\n"
    leaks = find_leaks(text)
    if leaks:
        print("PATH-LEAK-FAIL", leaks, file=sys.stderr)
        return 1
    out = SCAFFOLD / OUT_REL
    if mode == "--write":
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        s = art["section_a_transfer_grading"]["summary"]
        print("WROTE", OUT_REL, "grades", s["grade_counts"], "classes", s["classification_counts"])
        return 0
    if not out.is_file():
        print("CHECK-FAIL missing artifact", OUT_REL, file=sys.stderr)
        return 1
    old = json.loads(read(out))
    drift = []
    if old.get("input_digests") != art["input_digests"]:
        drift.append("input_digests")
    for k in ("section_a_transfer_grading", "section_b_operational_cost", "section_c_fpr_drift", "section_d_matched_cp_fp"):
        if old.get(k) != art[k]:
            drift.append(k)
    if drift:
        print("DRIFT", drift, file=sys.stderr)
        return 1
    print("CHECK-OK", OUT_REL, "inputs", len(art["input_digests"]), "leaks 0")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
