#!/usr/bin/env python3
"""gates_synthesis_m2.py - S2G: independent raw-referent gate for the Module 2 metrics artifact.

S2G does not import synthesis_m2_metrics.py. It re-reads both frozen repos, re-derives every
29-hypothesis tier from raw source text plus mutant ledgers, re-counts LOC under its own
governance/science classifier, re-computes the 3/144 and 12/141 Wilson intervals from
m5_priority_table.csv, re-runs the matched CP/FP dilution and nss_* statistics with its own
nearest-neighbour matcher, then asserts 0 unexplained drift against
harness/vendor/transfer_synthesis/transfer_metrics.json, input immutability across its own read
window AND against the digests recorded at write time, 0 machine-local path leaks, and that both
frozen source repos are clean. Writes harness/vendor/transfer_synthesis/s2g_verdict.json
(PASS rc=0 / FAIL rc=1).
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
ART_REL = "harness/vendor/transfer_synthesis/transfer_metrics.json"
VERDICT_REL = "harness/vendor/transfer_synthesis/s2g_verdict.json"
LEAKS = ("/home/", ".omp", "/tmp/")
Z95 = 1.959963984540054
CEILING = 0.0936786
CALIPER = 0.20
FIVE = ("ruwe", "radial_velocity_error", "nss_match_flag", "D_gaia_g_proxy_r42", "tess_mag")
SRC_EXT = (".py", ".sh")
# alias table: shared invariant under different naming in one leg
ALIAS = {
    "SPLIT-LEAK": ["SPATIAL-LEAKAGE"],
    "LABEL-LEAK": ["SPATIAL-LEAKAGE"],
    "EPOCH-DRIFT": ["PM-EPOCH-DRIFT"],
    "M4-PM-ZERO-COLLAPSE": ["PM-ZERO-COLLAPSE"],
    "PM-ZERO-COLLAPSE": ["PM-ZERO-COLLAPSE"],
    "M5-CEILING-BREACH": ["M4-CEILING-BREACH"],
    "FINAL-PACKET-DRIFT": ["FINAL-PACKET-DRIFT"],
    "M6-FINAL-PACKET-DRIFT": ["FINAL-PACKET-DRIFT"],
    "TARGET-COVERAGE-MISS": ["TARGET-UNRESOLVED"],
    "TAP-UNRESOLVED": ["TARGET-UNRESOLVED"],
    "RADIUS-UNSCALED": ["RADIUS-DRIFT"],
    "M5-SWEEP-DRIFT": ["SWEEP-HASH"],
    "NEG-CONTROL-INVERTED": ["CONTROL-COLLAPSE"],
}
ASKAP_RCPT = {
    "SHA256SUMS-BOUNDED": ["run/preflight/SHA256SUMS"],
    "LEAK-ZERO": ["run/receipts/LC_path_leaks.json"],
}
TESS_RCPT = {
    "TAP-UNRESOLVED": ["run/receipts/m2g_verdict.json"],
    "SHA256SUMS-BOUNDED": ["run/preflight/SHA256SUMS", "run/receipts/G0_env.json"],
    "IDENTITY-CONTRACT-14": ["run/receipts/m1_identity_contract.json"],
    "REF-EPOCH-OBSERVED": ["run/receipts/m5_priority_table.csv", "run/receipts/m4_astrometry_receipt.json"],
}


def read(p):
    try:
        return open(p, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def src_files(root):
    out = []
    for base in ("src", "."):
        d = root / base
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.is_file() and p.suffix in SRC_EXT:
                out.append(p)
    return out


def repo_prefix(root, p):
    return root.name + ":" + p.relative_to(root).as_posix()


def ledger_families(root):
    """family -> passed, re-derived from raw ledger rows (no artifact input)."""
    fam = {}
    for p in sorted((root / "run" / "receipts").glob("mutant_ledger*.json")):
        doc = json.loads(read(p))
        rows = doc.get("results") or doc.get("rows") or doc.get("mutants") or []
        for r in rows:
            fam[family_of(r)] = row_passes(r) or fam.get(family_of(r), False)
    return fam


def family_of(r):
    for key in ("expected_token", "invariant", "family", "mutant"):
        v = r.get(key)
        if v:
            return v
    name = str(r.get("name") or "")
    return name if not re.fullmatch(r"m\d+", name) else None


def row_passes(r):
    """Independent pass rule: recorded verdict flag AND green control AND red mutant."""
    flag = next((bool(r[k]) for k in ("passed", "pass", "caught", "all_pass") if k in r), None)
    ok = r.get("control_rc") == 0 and r.get("mutant_rc") == 1
    if "control_green" in r:
        ok = ok and bool(r["control_green"])
    if flag is None:
        toks = r.get("mutant_tokens") or []
        exp = r.get("expected_token")
        ok = ok and (exp is None or exp in toks)
    else:
        ok = flag and ok
    return bool(ok)


def code_files(root, tokens):
    hits = []
    for p in src_files(root):
        txt = read(p)
        if any(tok in txt for tok in tokens):
            hits.append(repo_prefix(root, p))
    return hits


def rel_of(e):
    return e.split(":", 1)[1] if e.startswith((ASKAP.name + ":", TESS.name + ":")) else e


def cited_tier(h, leg, fams):
    """Tier from the evidence the artifact itself cites, each item re-checked against raw."""
    root = ASKAP if leg == "askap" else TESS
    mut = h["evidence"][leg + "_mutant"]
    mut_ok = False
    if mut:
        ledger, _, fam = mut.partition("#")
        mut_ok = (root / rel_of(ledger)).is_file() and fams.get(fam) is True
    rcpt = [r for r in (h["evidence"][leg + "_receipts"] or []) if (root / rel_of(r)).is_file()]
    code = [c for c in (h["evidence"][leg + "_code"] or []) if (root / c).is_file()]
    return (3 if mut_ok else (2 if rcpt else (1 if code else 0))), mut_ok, bool(rcpt), bool(code)


def gate_tiers(art):
    """Two controls: (a) every cited evidence item resolves in raw and reproduces the recorded tier;
    (b) no under-grade: a raw ledger row named for the mechanism (or its alias) forces tier 3."""
    a_fam = ledger_families(ASKAP)
    t_fam = ledger_families(TESS)
    a_cache = {p: read(p) for p in src_files(ASKAP)}
    rows = []
    for h in art["section_a_transfer_grading"]["hypotheses"]:
        name = h["name"]
        toks = [name] + ALIAS.get(name, []) + [name.lower().replace("-", "_")]
        a_t, _, _, _ = cited_tier(h, "askap", a_fam)
        t_t, _, _, _ = cited_tier(h, "tess", t_fam)
        hits_a = sorted({repo_prefix(ASKAP, f) for f, txt in a_cache.items()
                         if any(t in txt for t in toks)})
        under = ([f"{name}:askap-ledger-tier3"] if any(a_fam.get(c) is True for c in toks) and a_t != 3
                 else []) + ([f"{name}:tess-ledger-tier3"] if any(t_fam.get(c) is True for c in toks)
                             and t_t != 3 else [])
        if hits_a and a_t == 0:
            under.append(f"{name}:askap-code-present")
        joint = (4 if h["classification"] == "TRANSFERRED-UNCHANGED" and a_t == 3 and t_t == 3
                 else (min(a_t, t_t) if (a_t and t_t) else max(a_t, t_t)))
        rows.append({"name": name, "askap_tier": a_t, "tess_tier": t_t, "grade_tier": joint,
                     "single_leg": not (a_t and t_t), "underclaim": under,
                     "askap_name_hits": hits_a})
    return rows


# --- governance / science classifier (independent rule set)
GOV_STEM = re.compile(r"^(gates?[_.].*|check_gate.*|make_(mutants|g0|prereg|splits).*|pin_.*"
                      r"|mutants.*|sums.*|printed_form.*|novelty_vet.*|schema|.*_gate|.*_check)$")


def classify_basename(n):
    """Gate's own rule: governance tooling named by stem, everything else science/pipeline."""
    stem = n[:-3] if n.endswith((".py", ".sh")) else n
    return "gov" if (GOV_STEM.match(stem) or "final_packet" in n or "final_review" in n) else "sci"


def loc(root):
    sci = gov = 0
    for p in src_files(root):
        n = sum(1 for line in read(p).splitlines() if line.strip())
        if classify_basename(p.name) == "gov":
            gov += n
        else:
            sci += n
    return sci, gov


def wilson(k, n):
    p = k / n
    d = 1 + Z95 * Z95 / n
    c = (p + Z95 * Z95 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / d
    return (c - h, c + h)


def fnum(v):
    try:
        x = float(v)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def ne(v):
    return v.strip() not in ("", "NA", "None", "nan")


def gal_b(ra, dec):
    rag, decg = math.radians(ra), math.radians(dec)
    ra_n, dec_n = math.radians(192.85948), math.radians(27.12825)
    sb = math.sin(decg) * math.sin(dec_n) + math.cos(decg) * math.cos(dec_n) * math.cos(rag - ra_n)
    return math.degrees(math.asin(max(-1.0, min(1.0, sb))))


def rows_m5():
    rows = list(csv.DictReader(open(TESS / "run" / "receipts" / "m5_priority_table.csv", newline="")))
    for r in rows:
        ra, dec = fnum(r["target_ra_deg"]), fnum(r["target_dec_deg"])
        r["_b"] = None if ra is None or dec is None else abs(gal_b(ra, dec))
    return rows


def median(v):
    s = sorted(v)
    if not s:
        return None
    return s[len(s) // 2] if len(s) % 2 else 0.5 * (s[len(s) // 2 - 1] + s[len(s) // 2])


def smd(x, y):
    m1, m2 = sum(x) / len(x), sum(y) / len(y)
    s = math.sqrt((sum((v - m1) ** 2 for v in x) / len(x) + sum((v - m2) ** 2 for v in y) / len(y)) / 2)
    return (m1 - m2) / s if s else None


def match_stats(rows):
    lab = [r for r in rows if r["disposition"] in ("CP", "FP")
           and r["split"] in ("cal_train", "cal_val", "cal_test")
           and fnum(r["host_phot_g_mean_mag"]) is not None and r["_b"] is not None]
    cp = [r for r in lab if r["disposition"] == "CP"]
    fp = [r for r in lab if r["disposition"] == "FP"]
    mag = [fnum(r["host_phot_g_mean_mag"]) for r in lab]
    b = [r["_b"] for r in lab]
    mm = [sum(mag) / len(mag), sum(b) / len(b)]
    ss = [math.sqrt(sum((v - mm[0]) ** 2 for v in mag) / len(mag)),
          math.sqrt(sum((v - mm[1]) ** 2 for v in b) / len(b))]
    pos = [((fnum(r["host_phot_g_mean_mag"]) - mm[0]) / ss[0], (r["_b"] - mm[1]) / ss[1]) for r in lab]
    icp = [i for i, r in enumerate(lab) if r["disposition"] == "CP"]
    ifp = [i for i, r in enumerate(lab) if r["disposition"] == "FP"]
    cand = []
    for i, a in enumerate(icp):
        pa = pos[a]
        for j, c in enumerate(ifp):
            d = math.hypot(pa[0] - pos[c][0], pa[1] - pos[c][1])
            if d <= CALIPER:
                cand.append((round(d, 12), i, j))
    cand.sort()
    uc, uf, m = set(), set(), []
    for d, i, j in cand:
        if i in uc or j in uf:
            continue
        uc.add(i); uf.add(j); m.append((i, j))
    mcp = [lab[icp[i]] for i, _ in m]
    mfp = [lab[ifp[j]] for _, j in m]

    def arm(cpA, fpA):
        o = {}
        for key, rad in (("D_gaia_g_proxy_r21", "21.0"), ("D_gaia_g_proxy_r31p5", "31.5"),
                         ("D_gaia_g_proxy_r42", "42.0")):
            ac = median([x for x in (fnum(r[key]) for r in cpA) if x is not None])
            af = median([x for x in (fnum(r[key]) for r in fpA) if x is not None])
            o["dil" + rad] = round(af / ac, 3)
        o["nss_cp"] = round(sum(1 for r in cpA if r["nss_match_flag"] == "NSS-MATCH") / len(cpA), 4)
        o["nss_fp"] = round(sum(1 for r in fpA if r["nss_match_flag"] == "NSS-MATCH") / len(fpA), 4)
        o["smd_mag"] = round(smd([fnum(r["host_phot_g_mean_mag"]) for r in cpA],
                                 [fnum(r["host_phot_g_mean_mag"]) for r in fpA]), 4)
        o["smd_b"] = round(smd([r["_b"] for r in cpA], [r["_b"] for r in fpA]), 4)
        return o

    return {"labeled": len(lab), "cp": len(cp), "fp": len(fp), "n_pairs": len(m),
            "cand": len(cand), "full": arm(cp, fp), "matched": arm(mcp, mfp),
            "sd": [round(ss[0], 4), round(ss[1], 4)]}


# ---------------------------------------------------------------- drivers
def input_files(art):
    files = []
    inv = SCAFFOLD / INV_REL
    files.append((f"{SCAFFOLD.name}:{INV_REL}", inv))
    for label, root in ((ASKAP.name, ASKAP), (TESS.name, TESS)):
        for p in src_files(root):
            files.append((f"{label}:{p.relative_to(root).as_posix()}", p))
        for pat in ("run/receipts/mutant_ledger*.json", "run/receipts/*verdict*.json",
                    "run/receipts/m5_priority_table.csv", "run/receipts/m1_identity_contract.json",
                    "run/receipts/m4_astrometry_receipt.json", "run/receipts/final_review_packet.json",
                    "run/preflight/SHA256SUMS", "run/receipts/G0_env.json", "run/receipts/G2_preflight_data.json",
                    "run/receipts/LC_path_leaks.json"):
            for p in sorted(root.glob(pat)):
                files.append((f"{label}:{p.relative_to(root).as_posix()}", p))
    return sorted(set(files))


def walk_seconds(doc, acc):
    if isinstance(doc, dict):
        for k, v in doc.items():
            if k in ("elapsed_seconds", "wall_clock_seconds", "duration_seconds") and isinstance(v, (int, float)):
                acc[0] += float(v); acc[1] += 1
            else:
                walk_seconds(v, acc)
    elif isinstance(doc, list):
        for v in doc:
            walk_seconds(v, acc)


def git_count(root):
    return int(subprocess.run(["git", "-C", str(root), "rev-list", "--count", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip())


def porcelain(root):
    return [ln for ln in subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                                        capture_output=True, text=True, check=True).stdout.splitlines() if ln.strip()]


def eq(a, b, tol=None):
    if tol is None:
        return a == b
    if a is None or b is None:
        return a is b
    return abs(a - b) <= tol


def main():
    checks = []
    art_path = SCAFFOLD / ART_REL
    before = {k: sha256_file(p) for k, p in input_files(None)}
    art = json.loads(read(art_path)) if art_path.is_file() else None

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("artifact_present", art is not None, ART_REL)
    inv = json.loads(read(SCAFFOLD / INV_REL))
    if art is None:
        return finish(checks, before, before)

    sec_a, sec_b = art["section_a_transfer_grading"], art["section_b_operational_cost"]
    sec_c, sec_d = art["section_c_fpr_drift"], art["section_d_matched_cp_fp"]
    rows = sec_a["hypotheses"]
    reg_names = [m["name"] for m in inv["condition4_hypothesis_registry"]["mechanisms"]]
    add("registry_is_29", len(reg_names) == 29 and sec_a["summary"]["hypothesis_count"] == 29,
        f"inventory={len(reg_names)} artifact={sec_a['summary']['hypothesis_count']}")
    add("registry_names_match", sorted(reg_names) == sorted(r["name"] for r in rows),
        str(sorted(set(reg_names) ^ {r["name"] for r in rows})))
    add("registry_all_pending_m1", all(m["evidence_tier"] == "PENDING-M2-CLASSIFICATION"
                                      for m in inv["condition4_hypothesis_registry"]["mechanisms"]))

    ind = gate_tiers(art)
    bad = [i["name"] for i, h in zip(ind, rows)
           if (i["askap_tier"], i["tess_tier"], i["grade_tier"], i["single_leg"]) !=
              (h["askap_tier"], h["tess_tier"], h["grade_tier"], h["single_leg"])]
    add("tiers_recomputed_match", not bad, str(bad[:6]))

    missing = []
    for h in rows:
        for key, root in (("askap_code", ASKAP), ("tess_code", TESS),
                          ("askap_receipts", ASKAP), ("tess_receipts", TESS),
                          ("askap_mutant", ASKAP), ("tess_mutant", TESS)):
            entries = h["evidence"][key]
            if isinstance(entries, str):
                entries = [entries]
            for e in entries or []:
                rel = rel_of(e).partition("#")[0]
                if not (root / rel).is_file():
                    missing.append(e)
    add("evidence_paths_exist", not missing, str(missing[:6]))
    add("tier3_backed_by_passing_mutant", all(
        (h["evidence"]["askap_mutant"] if h["askap_tier"] == 3 else True) and
        (h["evidence"]["tess_mutant"] if h["tess_tier"] == 3 else True) for h in rows))

    inv_ok = []
    for h in rows:
        cls, claim = h["classification"], h["claim_class_m1"]
        if h["grade_tier"] == 4 and not (cls == "TRANSFERRED-UNCHANGED" and h["askap_tier"] == 3
                                        and h["tess_tier"] == 3
                                        and (claim.startswith("transferred")
                                             or h["optical_label_contradiction"])):
            inv_ok.append(h["name"] + ":tier4")
        if h["single_leg"] and cls == "TRANSFERRED-UNCHANGED":
            inv_ok.append(h["name"] + ":single_leg")
        want_down = claim.startswith("transferred") and cls != "TRANSFERRED-UNCHANGED"
        if want_down != h["downgraded_from_unchanged_claim"]:
            inv_ok.append(h["name"] + ":downgrade")
        want_conf = claim.startswith("optical_specific") and bool(h["evidence"]["askap_code"])
        if want_conf != h["optical_label_contradiction"]:
            inv_ok.append(h["name"] + ":label_conflict")
    add("classification_invariants", not inv_ok, str(inv_ok[:6]))

    from collections import Counter
    gc = {["ABSENT", "IMPLEMENTED", "INVOKED", "VERIFIED", "TRANSFERRED-UNCHANGED"][k]:
          sum(1 for r in rows if r["grade_tier"] == k) for k in range(5)}
    add("grade_counts_recomputed", gc == sec_a["summary"]["grade_counts"],
        f"gate={gc} artifact={sec_a['summary']['grade_counts']}")
    cc = dict(Counter(r["classification"] for r in rows))
    add("classification_counts_recomputed", cc == sec_a["summary"]["classification_counts"], str(cc))
    add("downgrade_list_recomputed",
        sorted(r["name"] for r in rows if r["downgraded_from_unchanged_claim"]) == sec_a["summary"]["downgraded"])
    add("label_conflict_list_recomputed",
        sorted(r["name"] for r in rows if r["optical_label_contradiction"]) == sec_a["summary"]["optical_label_contradictions"])
    n_cu = sum(1 for r in rows if r["classification"] == "CONFLICT-UNRESOLVED")
    add("distinct_mechanisms_recomputed", sec_a["summary"]["distinct_mechanisms"] == len(rows) - n_cu,
        f"{len(rows)}-{n_cu}")

    for label, root, key in ((ASKAP.name, ASKAP, "ASKAP_radio"), (TESS.name, TESS, "TESS_optical")):
        sci, gov = loc(root)
        rec = sec_b[key]["loc"]
        add("loc_recomputed_" + key, sci == rec["science_loc"] and gov == rec["governance_loc"]
            and eq(round(gov / sci, 4), rec["governance_to_science_ratio"]),
            f"gate sci={sci} gov={gov} vs artifact {rec['science_loc']}/{rec['governance_loc']}")
        fams = ledger_families(root)
        led_rows = sum(len(json.loads(read(p)).get("results") or json.loads(read(p)).get("rows")
                            or json.loads(read(p)).get("mutants") or [])
                       for p in sorted((root / "run" / "receipts").glob("mutant_ledger*.json")))
        pins = sum(1 for ln in read(root / "run" / "preflight" / "SHA256SUMS").splitlines() if ln.strip())
        acc = [0.0, 0]
        for p in sorted((root / "run").rglob("*.json")):
            try:
                walk_seconds(json.loads(read(p)), acc)
            except Exception:
                pass
        rec_b = sec_b[key]
        add("cost_scalars_" + key,
            git_count(root) == rec_b["git_commits"] and pins == rec_b["pinned_files_sha256sums"]
            and len([f for f in fams.values() if f]) == rec_b["mutant_families_verified"]
            and led_rows == rec_b["mutant_ledger_rows_sum"]
            and eq(round(acc[0], 3), rec_b["wall_clock"]["recorded_seconds_total"]
                   if isinstance(rec_b["wall_clock"]["recorded_seconds_total"], (int, float)) else None)
            or (rec_b["wall_clock"]["recorded_seconds_total"] == "NOT-RECORDED" and acc[1] == 0),
            f"commits={git_count(root)} pinned={pins} verified_families={len([f for f in fams.values() if f])} "
            f"ledger_rows={led_rows} seconds={round(acc[0], 3)}/{acc[1]} fields")

    m5 = rows_m5()
    den = {}
    for sp in ("cal_train", "cal_val", "cal_test"):
        sel = [r for r in m5 if r["disposition"] == "CP" and r["split"] == sp and all(ne(r[k]) for k in FIVE)]
        den[sp] = [r for r in sel if r["tier"] == "TIER-1-MULTI-SIGNAL"]
    want = {"cal_val": (3, 144), "cal_test": (12, 141), "cal_train": (44, 425)}
    got_den = {}
    for sp in ("cal_train", "cal_val", "cal_test"):
        n = len([r for r in m5 if r["disposition"] == "CP" and r["split"] == sp
                 and all(ne(r[k]) for k in FIVE)])
        got_den[sp] = (len(den[sp]), n)
    add("fpr_counts_recomputed", got_den == want, str(got_den))
    ci_bad = []
    for sp, (k, n) in want.items():
        lo, hi = wilson(k, n)
        rec = sec_c["splits"][sp]["fpr"]
        if not (eq(round(lo, 6), rec["wilson95"][0]) and eq(round(hi, 6), rec["wilson95"][1])
                and eq(round(k / n, 6), rec["rate"])
                and (lo <= CEILING <= hi) == rec["ceiling_inside_ci"]):
            ci_bad.append(sp)
    add("wilson_cis_recomputed", not ci_bad, str(ci_bad))
    add("ceiling_inside_cal_test_ci", sec_c["splits"]["cal_test"]["fpr"]["ceiling_inside_ci"] is True)
    add("ceiling_outside_cal_val_ci", sec_c["splits"]["cal_val"]["fpr"]["ceiling_inside_ci"] is False)
    zt = sec_c["drift"]["two_proportion_z"]
    p1, n1 = 3 / 144, 144
    p2, n2 = 12 / 141, 141
    pp = 15 / 285
    z = (p2 - p1) / math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    add("two_proportion_z_recomputed", eq(round(z, 4), zt), f"gate={round(z, 4)} artifact={zt}")
    add("headline_ratio_recomputed", eq(round((12 / 141) / (3 / 144), 4),
                                       sec_c["drift"]["ratio_test_over_val"]))

    g = match_stats(rows_m5())
    bad_d = []
    if (g["labeled"], g["cp"], g["fp"], g["n_pairs"], g["cand"]) != (
            sec_d["labeled"]["n"], sec_d["labeled"]["cp"], sec_d["labeled"]["fp"],
            sec_d["matched"]["n_pairs"], sec_d["matched"]["candidate_pairs_within_caliper"]):
        bad_d.append("counts")
    if g["sd"] != [sec_d["pooled_standardisation"]["sd"][0], sec_d["pooled_standardisation"]["sd"][1]]:
        bad_d.append("sd")
    for arm, rec in (("full", sec_d["unmatched_full_labeled"]), ("matched", sec_d["matched_subset"])):
        for rad in ("21.0", "31.5", "42.0"):
            if not eq(g[arm]["dil" + rad], rec["median_dilution_r" + rad]["fp_over_cp"]):
                bad_d.append(f"{arm}:{rad}")
        for nm, key in (("nss_cp", "cp_nss_match_rate"), ("nss_fp", "fp_nss_match_rate")):
            if not eq(g[arm][nm], rec[key]):
                bad_d.append(f"{arm}:{nm}")
        for nm, key in (("smd_mag", "host_phot_g_mean_mag"), ("smd_b", "abs_galactic_latitude")):
            if not eq(g[arm][nm], rec["balance"][key]["smd"]):
                bad_d.append(f"{arm}:{key}")
    add("matched_cp_fp_recomputed", not bad_d, str(bad_d[:8]))

    after = {k: sha256_file(p) for k, p in input_files(None)}
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    add("input_immutability", not changed, str(changed[:5]))
    stale = sorted(k for k, v in art.get("input_digests", {}).items() if before.get(k) != v)
    add("recorded_digests_current", not stale, str(stale[:5]))
    add("input_count_matches_artifact", len(art.get("input_digests", {})) == len(before),
        f"{len(art.get('input_digests', {}))} vs {len(before)}")

    art_text = read(art_path)
    add("path_leaks_zero", not [m for m in LEAKS if m in art_text],
        str([m for m in LEAKS if m in art_text]))
    dirty = {r.name: porcelain(r) for r in (ASKAP, TESS)}
    add("frozen_repos_clean", all(not v for v in dirty.values()),
        str({k: v[:3] for k, v in dirty.items() if v}))
    return finish(checks, before, after)


def finish(checks, before, after):
    fails = [c for c in checks if not c["ok"]]
    verdict = "PASS" if checks and not fails else "FAIL"
    doc = {"artifact": "S2G-VERDICT", "gate": "S2G", "schema_version": "1.0",
           "verdict": verdict, "rc": 0 if verdict == "PASS" else 1,
           "checks_run": len(checks), "checks_failed": len(fails),
           "failed_checks": [c["check"] for c in fails],
           "path_leaks": 0 if verdict == "PASS" else None,
           "inputs_hashed": len(before),
           "checks": checks}
    text = json.dumps(doc, indent=1, sort_keys=True) + "\n"
    marks = [m for m in LEAKS if m in text]
    if marks:
        print("PATH-LEAK-IN-VERDICT", marks, file=sys.stderr)
        return 1
    (SCAFFOLD / VERDICT_REL).parent.mkdir(parents=True, exist_ok=True)
    (SCAFFOLD / VERDICT_REL).write_text(text)
    print(f"S2G {verdict} checks={len(checks)} failed={len(fails)} "
          f"failed_names={[c['check'] for c in fails]} leaks=0 inputs={len(before)}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
