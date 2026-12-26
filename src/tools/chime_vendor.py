#!/usr/bin/env python3
"""chime_vendor.py - vendor and re-verify the CHIME/FRB Catalog 2 repeater audit.

Contract (mirrors src/tools/htru2_vendor.py, for the CHIME/FRB Cat2 Modules 1-4 audit):
  --sync-vendor    copy the pinned JSON/text receipts out of the read-only audit repo into
                   harness/vendor/chime_frb_cat2/ and write pin.json + audit_manifest.json
  --verify-vendor  re-derive the manifest from the staged bytes; compare with pin.json
  --check          re-derive every structural claim from the staged bytes (56 pins, zero split
                   overlap, 10 bake-off cells, 50+70 operating points, 20 packet entries,
                   4 triple-arm consensus IDs, 126 McNemar tables, 0/63 marginal contradictions)
  --facts          re-derive every numeral the two served pages quote; require it on the page
  --site           re-derive every numeral docs/index.html, README.md and docs/llms.txt quote

Raw float64 score streams are deliberately NOT vendored (SHA256SUMS keeps their digests); every
rendered number is recomputed from the JSON receipts alone. Nothing here is hardcoded from prose.
"""
import argparse
import hashlib
import json
import math
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import vendor_scrub

TOOL = "src/tools/chime_vendor.py"
VEND_REL = "harness/vendor/chime_frb_cat2"
SOURCE_DEFAULT = "~/Projects/chime-frb-cat2-repeater-audit"
SOURCE_HEAD_LEN = 7
ENG_PAGE = "engineering/chime-frb-cat2-repeater-governance.md"
PLAIN_PAGE = "plain-english/chime-frb-cat2-repeater-governance.md"
PAGES = (ENG_PAGE, PLAIN_PAGE)
SITE_FILES = ("docs/index.html", "README.md", "docs/llms.txt")

SUMS = "run/preflight/SHA256SUMS"
PREFLIGHT = ("SHA256SUMS", "download_receipts.json", "splits.json")
RECEIPTS = ("G0_env.json", "G2_preflight_data.json", "M2G_gate.json", "M3G_gate.json", "M4G_gate.json")
DOCS_TXT = ("PREREGISTRATION.md", "perm-record.md")
M2 = "run/module2/bakeoff_receipt.json"
M3 = "run/module3/review_packet.json"
M4 = "run/module4/fpr_sweep_receipt.json"
PIN = "pin.json"
MANIFEST = "audit_manifest.json"
EXCLUDE = {PIN, MANIFEST}
OUTSIDE_SUMS = {"perm-record.md", SUMS}

SUMS_PINS = 56
PACKET_N = 20
PACKET_PROPS = 10
CONSENSUS_N = 4
PACKET_SHARED = 13
M2_OPS = 50
M4_OPS = 70
ABL_TOTAL = 126
ABL_ROW = 63
HEAD_ALPHA = 0.10
SIG_LEVEL = 0.05
ARMS = ("A2", "A3", "A4")
GROUPS = ("morphology", "observational", "full")
HEADLINE_CELL = "A4"

# docs_gate.sh arms sabotage these; every token below is also a --check failure token.
MODE_TOKENS = {
    "chime-scores-data-cross": "OP-DRIFT",
    "chime-fact-drift": "FACT-DRIFT",
    "chime-prereg-stale": "PREREG-DRIFT",
    "chime-site-drift": "SITE-DRIFT",
    "chime-marginal-cross": "MARGINAL-CROSS",
}


def sha(target) -> str:
    return hashlib.sha256(pathlib.Path(target).read_bytes()).hexdigest()


def sha_bytes(raw) -> str:
    """hex digest of bytes or text."""
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def jsonable(obj):
    """Tuple-keyed derivations need a stable text form for hashing and sidecars."""
    if isinstance(obj, dict):
        return {("|".join(map(str, k)) if isinstance(k, tuple) else str(k)): jsonable(v)
                for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    return obj


def canon_json(obj, indent=None) -> str:
    if indent:
        return json.dumps(jsonable(obj), sort_keys=True, indent=indent)
    return json.dumps(jsonable(obj), sort_keys=True, separators=(",", ":"))


def sums_lines(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if line:
            digest, path = line.split(None, 1)
            out[path.strip().lstrip("*")] = digest
    return out


def tree_digest(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name not in EXCLUDE:
            h.update(str(p.relative_to(root)).encode())
            h.update(b"\0")
            h.update(p.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def _fail(token: str, detail: str) -> int:
    print(f"{token}: {detail}")
    return 1


def _git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          check=True).stdout.strip()


def artifacts() -> list:
    out = [("run/preflight/" + n, "run/preflight/" + n) for n in PREFLIGHT]
    out += [("run/receipts/" + n, "run/receipts/" + n) for n in RECEIPTS]
    out += [(rel, rel) for rel in (M2, M3, M4)]
    out += [(n, n) for n in DOCS_TXT]
    return out


# --------------------------------------------------------------------------- formatting
def n_i(v) -> str:
    return f"{int(v):,}"


def pex(v) -> str:
    if v is None:
        return "n/a"
    if v >= 0.999999:
        return "1.0"
    if v >= 0.001:
        return f"{v:.4f}"
    return f"{v:.1e}"


def f4(v) -> str:
    return f"{float(v):.4f}"


def pct1(v) -> str:
    return f"{100.0 * float(v):.1f}%"


def pct4(v) -> str:
    return f"{100.0 * float(v):.4f}%"


def alpha_lbl(a) -> str:
    return pct1(a) if a >= 0.01 else f"{100.0 * a:.2f}%"


def tau4(v) -> str:
    return f"{float(v):.4f}"


# --------------------------------------------------------------------------- derive
def _ops(receipt) -> dict:
    """{(group, arm, alpha): operating point} for a bake-off / sweep receipt."""
    out = {}
    for cell in receipt["cells"]:
        for op in cell["operating_points"]:
            out[(cell["group"], cell["arm"], round(op["alpha"], 12))] = op
    return out


def _cells(receipt) -> dict:
    return {(c["group"], c["arm"]): c for c in receipt["cells"]}


def _mcnemar_p(a_only: int, b_only: int) -> float:
    """Exact two-sided binomial McNemar test on the discordant pairs."""
    n = a_only + b_only
    if n == 0:
        return 1.0
    k = min(a_only, b_only)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0 ** n)
    return min(1.0, 2.0 * tail)


BUG_PINS = (
    ("module2 head", r"## Module 2 closeout: .*@([0-9a-f]{7})"),
    ("module4 head", r"## Module 4 closeout: .*@([0-9a-f]{7})"),
    ("sums pins", r"\((\d+) pins, 100% OK\)"),
    ("bug introduced", r"marginal audit \(([0-9a-f]{7})\)"),
    ("bug fixed", r"Fix ([0-9a-f]{7}):"),
    ("marginals clean", r"(\d+) of (\d+) row tables contradict marginals after fix"),
    ("retracted p", r"p<=([0-9.]+) across arms"),
    ("corrected full>mor 1pct", r"full/A2 > morph/A2 \(p=([0-9.]+)\)"),
    ("corrected full>obs 1pct", r"full/A2 > obs/A2 \(p=([0-9.]+)\)"),
    ("corrected mor>obs 10pct", r"morph > obs significant only at 10% \(p <= ([0-9.e-]+)"),
)


def derive_manifest(vend: pathlib.Path, source_head: str = "") -> dict:
    pin_p = vend / PIN
    pin_head = json.loads(pin_p.read_text(encoding="utf-8"))["source_head"] if pin_p.is_file() else source_head
    sums = sums_lines((vend / SUMS).read_text(encoding="utf-8"))
    j = lambda rel: json.loads((vend / rel).read_text(encoding="utf-8"))
    dl = j("run/preflight/download_receipts.json")
    sp = j("run/preflight/splits.json")
    g0, g2 = j("run/receipts/G0_env.json"), j("run/receipts/G2_preflight_data.json")
    m2g, m3g, m4g = j("run/receipts/M2G_gate.json"), j("run/receipts/M3G_gate.json"), j("run/receipts/M4G_gate.json")
    m2, m3, m4 = j(M2), j(M3), j(M4)
    perm = (vend / "perm-record.md").read_text(encoding="utf-8")
    ops2, ops4 = _ops(m2), _ops(m4)
    cells2 = _cells(m2)
    alphas = sorted({k[2] for k in ops4})
    kmax = {a: ops4[("full", HEADLINE_CELL, a)]["k_max"] for a in alphas}

    bug = {}
    for label, rx in BUG_PINS:
        m = re.search(rx, perm)
        if not m:
            return _fail("BUG-DRIFT", f"perm-record.md no longer carries {label}")
        bug[label] = m.group(1) if m.lastindex == 1 else list(m.groups())

    seam = {}
    for g in GROUPS:
        c = cells2[(g, HEADLINE_CELL)]
        op = ops4[(g, HEADLINE_CELL, round(HEAD_ALPHA, 12))]
        seam[g] = {"pr_auc": c["test_pr_auc"], "roc_auc": c["test_roc_auc"],
                   "val_pr_auc": c["val_pr_auc"], "n_features": c["n_features"],
                   "recall": op["test_recall"], "fpr": op["test_fpr_achieved"],
                   "tp": op["test_tp_count"], "fp": op["test_fp_count"],
                   "tau": op["tau"], "ci_lo": op["wilson_recall_lo"], "ci_hi": op["wilson_recall_hi"]}

    row_tab = [t for t in m4["ablation"] if t["level"] == "row"]
    src_tab = [t for t in m4["ablation"] if t["level"] == "source"]
    marg_bad = []
    p_bad = []
    for t in row_tab:
        for side, grp in (("a", t["pair"][0]), ("b", t["pair"][1])):
            want = ops4[(grp, t["arm"], round(t["alpha"], 12))]["test_tp_count"]
            if t[f"caught_{side}"] != want:
                marg_bad.append(f"{grp}/{t['arm']}@{alpha_lbl(t['alpha'])}/{t['level']} "
                                f"caught_{side}={t[f'caught_{side}']} != op {want}")
        if abs(_mcnemar_p(t["a_only"], t["b_only"]) - t["mcnemar_p"]) > 1e-12:
            p_bad.append(f"{t['pair'][0]}>{t['pair'][1]}/{t['arm']}@{alpha_lbl(t['alpha'])}/"
                         f"{t['level']} p={pex(t['mcnemar_p'])} != recomputed")
    head_mor_obs = [t for t in row_tab if t["pair"] == ["morphology", "observational"]
                    and abs(t["alpha"] - HEAD_ALPHA) < 1e-12]
    sig_head = [t for t in head_mor_obs if t["mcnemar_p"] <= 1e-4]
    sig1 = [t for t in row_tab if abs(t["alpha"] - 0.01) < 1e-12 and t["mcnemar_p"] <= SIG_LEVEL]

    pk, top20 = m3["packet"], m3["top20"]
    by_arm = {arm: [e["source_id"] for e in lst] for arm, lst in top20.items()}
    top_rows = {arm: lst for arm, lst in top20.items()}
    recomputed = [e["source_id"] for e in pk if all(e["source_id"] in v for v in by_arm.values())]
    shared = m3["consensus"]["shared"]
    cons3 = [s for s in shared if s["n_arms"] == 3]
    cons2 = [s for s in shared if s["n_arms"] == 2]
    triple = [s["source_id"] for s in cons3]
    n_ge3 = m3["consensus"]["shared_ge3"]
    if sorted(triple) != sorted(recomputed):
        return _fail("PACKET-DRIFT", "consensus triple-arm set disagrees with the recomputed top-20 intersection")
    if n_ge3 != len(cons3):
        return _fail("PACKET-DRIFT", "consensus shared_ge3 count disagrees with the listed triple-arm entries")
    scores = {e["source_id"]: e["scores"] for e in pk}
    ranks = {arm: {e["source_id"]: i + 1 for i, e in enumerate(lst)} for arm, lst in top_rows.items()}
    arm_score = {arm: {e["source_id"]: e["max_score"] for e in lst} for arm, lst in top_rows.items()}
    mor_arm, obs_arm, full_arm = "morphology__A4", "observational__A4", "full__A4"
    mor_pool = [sid for sid in by_arm[mor_arm] if sid not in ranks[obs_arm]]
    standout_id = max(mor_pool, key=lambda s: arm_score[mor_arm][s])
    op_mor = ops4[("morphology", HEADLINE_CELL, round(HEAD_ALPHA, 12))]
    op_obs = ops4[("observational", HEADLINE_CELL, round(HEAD_ALPHA, 12))]
    op_full = ops4[("full", HEADLINE_CELL, round(HEAD_ALPHA, 12))]

    return {
        "tool": TOOL,
        "source_head": pin_head,
        "query_source_head": source_head,
        "sums": sums,
        "sums_pins": len(sums),
        "docs_sha256": {n: sha(vend / n) for n in DOCS_TXT},
        "env": {"cuda": g0["cuda_visible_devices"], "hard_rule": g0["cuda_hard_rule"],
                "python": g0["python_version"], "machine": g0["machine"], "libc": g0["libc"],
                "packages": g0["packages"]},
        "data": {"doi": dl["doi"], "version": dl["version"], "csv_sha256": dl["csv"]["sha256"],
                 "csv_bytes": dl["csv"]["downloaded_bytes"], "api_sha256": dl["api"]["sha256"],
                 "columns": len(g2["schema"]["columns"]),
                 "audit": sp["audit"], "global": sp["global"], "seed": sp["seed"],
                 "max_event_rows": sp["max_event_rows"], "g2_checks": g2["checks"],
                 "zero_overlap": g2["zero_overlap"]},
        "splits": {k: v for k, v in sp["splits"].items()},
        "overlaps": sp["overlaps"],
        "kmax": kmax, "alphas": alphas,
        "protocol": {"tau_m2": m2["tau_rule"], "tau_m4": m4["tau_rule"], "notes": m4["notes"],
                     "seed": m2["seed"], "test_pos_rate": m2["test_pos_rate"],
                     "packages": m2["packages"], "na": m2["na_cells"],
                     "shortlist": m2["shortlist"]["arm"], "m2_receipt_sha256": m4["m2_receipt_sha256"],
                     "streams": len(m2["streams_sha256"])},
        "cells": cells2, "ops_m2": ops2, "ops_m4": ops4, "counts_m2": m2["counts"],
        "seam": seam, "headline_cell": HEADLINE_CELL,
        "gates": {"M2G": m2g, "M3G": m3g, "M4G": m4g},
        "packet": {"n": len(pk), "props": len(pk[0]["properties"]), "entries": pk,
                   "shared": len(m3["consensus"]["shared"]), "top20": by_arm,
                   "rule": m3["consensus"]["rule"], "prov": m3["provenance"]},
        "triple": triple, "consensus_field": cons3, "two_arm": len(cons2), "top_rows": top_rows,
        "consensus_rule": m3["consensus"]["rule"],
        "standout": {"id": standout_id, "mor": arm_score[mor_arm][standout_id],
                     "full": arm_score[full_arm].get(standout_id), "obs": None,
                     "mor_rank": ranks[mor_arm][standout_id],
                     "full_rank": ranks[full_arm].get(standout_id), "obs_rank": None,
                     "mor_pool": len(mor_pool),
                     "entry": next((e for e in pk if e["source_id"] == standout_id), None)},
        "ranks": ranks, "arm_score": arm_score, "consensus": m3["consensus"],
        "ablation": m4["ablation"], "row_tables": len(row_tab), "src_tables": len(src_tab),
        "marg_bad": marg_bad, "p_bad": p_bad,
        "head_sig": [t["arm"] for t in sig_head], "sig1": [(t["pair"], t["arm"], t["mcnemar_p"]) for t in sig1],
        "bug": bug,
        "ops": {"m2": len(ops2), "m4": len(ops4), "head_tau": {"morphology": op_mor["tau"],
                "observational": op_obs["tau"], "full": op_full["tau"]}},
    }


PREREG_PINS = (
    ("val negatives pinned", "PREREGISTRATION.md", r"N_val_neg = 754"),
    ("repeater rows pinned", "PREREGISTRATION.md", r"Repeater rows 1282"),
    ("k_max rule", "PREREGISTRATION.md", r"k_max\(alpha\) = floor\(alpha \* N_val_neg\)"),
    ("tau frozen once", "PREREGISTRATION.md", r"tau computed ONCE"),
    ("PU caveat declared", "PREREGISTRATION.md", r"## 5\. PU / selection caveat"),
    ("one-offs not proven", "PREREGISTRATION.md", r"are NOT proven non-repeaters"),
    ("m4 closeout sha", "perm-record.md", r"## Module 4 closeout: .*@de0506f"),
    ("marginal law", "perm-record.md", r"Durable law: paired-ablation marginals MUST equal"),
    ("shared tau is a bug", "perm-record.md", r"shared cross-arm tau across heterogeneous score distributions is always a bug"),
)


def doc_pin_check(vend: pathlib.Path) -> int:
    """The staged governance text must still hash to the digest the committed audit manifest
    sealed. Reading the digest back off the same bytes could never drift, so the sealed manifest
    is the only admissible reference."""
    sealed_p = vend / MANIFEST
    if not sealed_p.is_file():
        return _fail("PREREG-DRIFT", f"{VEND_REL}/{MANIFEST} absent; run --sync-vendor")
    try:
        sealed = json.loads(sealed_p.read_text(encoding="utf-8")).get("docs_sha256") or {}
    except ValueError as exc:
        return _fail("PREREG-DRIFT", f"{VEND_REL}/{MANIFEST} unparsable ({exc})")
    if not sealed:
        return _fail("PREREG-DRIFT", f"{VEND_REL}/{MANIFEST} seals no governance digests")
    for name, want in sorted(sealed.items()):
        if sha(vend / name) != want:
            return _fail("PREREG-DRIFT",
                         f"staged {name} no longer matches the sealed docs_sha256 digest")
    return 0


def format_check(vend: pathlib.Path) -> int:
    text = {n: (vend / n).read_text(encoding="utf-8") for n in DOCS_TXT}
    lost = [label for label, name, rx in PREREG_PINS if not re.search(rx, text[name])]
    if lost:
        return _fail("PREREG-FORMAT", "the governance text no longer carries: " + "; ".join(lost))
    return 0


# --------------------------------------------------------------------------- sync / verify
def sync_vendor(src: pathlib.Path, root: pathlib.Path) -> int:
    vend = root / VEND_REL
    missing = [s for s, _ in artifacts() if not (src / s).is_file()]
    if missing:
        return _fail("VENDOR-MISSING", f"source lacks: {', '.join(missing)}")
    head = _git(src, "rev-parse", "HEAD")[:SOURCE_HEAD_LEN]
    vend.mkdir(parents=True, exist_ok=True)
    for s, d in artifacts():
        dst = vend / d
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((src / s).read_bytes())
    leaked = [str(p.relative_to(vend)) for p in sorted(vend.rglob("*"))
              if p.is_file() and p.name not in EXCLUDE and vendor_scrub.file_leaks(p)]
    if leaked:
        return _fail("LEAK-HIT", "vendored bytes carry a local path: " + ", ".join(leaked))
    pin = {"source_head": head, "tree_sha256": tree_digest(vend),
           "files": sum(1 for p in vend.rglob("*") if p.is_file() and p.name not in EXCLUDE)}
    man = derive_manifest(vend, head)
    if isinstance(man, int):
        return man
    pin["manifest_sha256"] = sha_bytes(canon_json(man).encode())
    pin["pin_sha256"] = sha_bytes(canon_json({k: v for k, v in pin.items() if k != "pin_sha256"}).encode())
    (vend / MANIFEST).write_text(canon_json(man) + "\n", encoding="utf-8")
    (vend / PIN).write_text(canon_json(pin, indent=1) + "\n", encoding="utf-8")
    print(f"SYNC-OK files={pin['files']} pins={man['sums_pins']} head={head} "
          f"tree={pin['tree_sha256'][:12]}")
    return 0


def verify_vendor(root: pathlib.Path, source: pathlib.Path) -> int:
    vend = root / VEND_REL
    pin_p, man_p = vend / PIN, vend / MANIFEST
    if not pin_p.is_file() or not man_p.is_file():
        return _fail("VENDOR-MISSING", f"{VEND_REL} lacks {PIN} or {MANIFEST}; run --sync-vendor")
    try:
        pin = json.loads(pin_p.read_text(encoding="utf-8"))
    except ValueError as exc:
        return _fail("PIN-FORMAT", f"{VEND_REL}/{PIN} unparsable ({exc})")
    for k in ("source_head", "tree_sha256", "files", "manifest_sha256", "pin_sha256"):
        if k not in pin:
            return _fail("PIN-FORMAT", f"{PIN} lacks {k}")
    if len(pin["source_head"]) != SOURCE_HEAD_LEN:
        return _fail("PIN-FORMAT", f"{PIN}.source_head must be {SOURCE_HEAD_LEN} chars")
    if tree_digest(vend) != pin["tree_sha256"]:
        return _fail("TREE-DRIFT", f"staged bytes drifted from {PIN}; not the frozen audit")
    if sha_bytes(canon_json({k: v for k, v in pin.items() if k != "pin_sha256"})) != pin["pin_sha256"]:
        return _fail("PIN-FORMAT", f"{PIN}.pin_sha256 does not bind its own fields")
    man = derive_manifest(vend, pin["source_head"])
    if isinstance(man, int):
        return man
    if sha_bytes(canon_json(man).encode()) != pin["manifest_sha256"]:
        return _fail("MANIFEST-DRIFT", "re-derived manifest no longer matches the frozen audit")
    if source.is_dir():
        head = _git(source, "rev-parse", "HEAD")[:SOURCE_HEAD_LEN]
        if head != pin["source_head"]:
            return _fail("PIN-STALE", f"{VEND_REL} frozen at audit {pin['source_head']}, {source} is {head}")
    print(f"VERIFY-OK files={pin['files']} pins={man['sums_pins']} head={pin['source_head']} "
          f"manifest={pin['manifest_sha256'][:12]}")
    return 0


# --------------------------------------------------------------------------- checks
ANCHOR = {"n_val_neg": 754, "n_test_neg": 752, "n_test_pos": 251, "n_test_pos_sources": 16}
CSV_REL = "data/chime_cat2/chimefrbcat2.csv"
Z = 1.959963984540054


def _wilson(k: int, n: int) -> tuple:
    ph = k / n
    den = 1.0 + Z * Z / n
    cen = (ph + Z * Z / (2.0 * n)) / den
    half = Z * math.sqrt(ph * (1.0 - ph) / n + Z * Z / (4.0 * n * n)) / den
    return cen - half, cen + half


def sums_check(vend: pathlib.Path, man: dict) -> int:
    if man["sums_pins"] != SUMS_PINS:
        return _fail("SUMS-DRIFT", f"{SUMS} lists {man['sums_pins']} pins, expected {SUMS_PINS}")
    pinned = 0
    for rel, _ in artifacts():
        if rel in OUTSIDE_SUMS:
            continue
        if rel not in man["sums"]:
            return _fail("SUMS-DRIFT", f"vendored {rel} is not pinned in {SUMS}")
        if sha(vend / rel) != man["sums"][rel]:
            return _fail("SUMS-DRIFT", f"staged {rel} does not match its {SUMS} pin")
        pinned += 1
    print(f"  OK sums pins={SUMS_PINS} vendored_pinned={pinned}")
    return 0


def env_check(vend: pathlib.Path, man: dict) -> int:
    e = man["env"]
    if e["cuda"] is not None:
        return _fail("ENV-CROSS", f"G0_env.json cuda_visible_devices={e['cuda']!r}, expected null")
    for pkg in ("numpy", "scikit-learn"):
        if not e["packages"].get(pkg):
            return _fail("ENV-CROSS", f"G0_env.json records no {pkg} version")
    print(f"  OK env python={e['python'].split()[0]} cuda=null")
    return 0


def data_check(vend: pathlib.Path, man: dict) -> int:
    d = man["data"]
    g2 = json.loads((vend / "run/receipts/G2_preflight_data.json").read_text(encoding="utf-8"))
    dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    for label, got in (("download_receipts.files", dl["files"][CSV_REL]), ("G2 csv_sha256", g2["csv_sha256"])):
        if got != d["csv_sha256"]:
            return _fail("DATA-CROSS", f"{label} disagrees with the recorded catalog CSV digest")
    au, gl = d["audit"], d["global"]
    rows = sum(s["n_rows"] for s in man["splits"].values())
    pos = sum(s["n_pos_rows"] for s in man["splits"].values())
    srcs = sum(s["n_sources"] for s in man["splits"].values())
    if not (au["n_rows"] == gl["n_rows"] == rows):
        return _fail("DATA-CROSS", f"row counts disagree: audit {au['n_rows']}, global {gl['n_rows']}, splits {rows}")
    if not (au["n_repeater_rows"] == gl["n_pos"] == pos):
        return _fail("DATA-CROSS", f"repeater-row counts disagree: audit {au['n_repeater_rows']}, global {gl['n_pos']}, splits {pos}")
    if au["n_unique_sources"] != srcs:
        return _fail("DATA-CROSS", f"source counts disagree: audit {au['n_unique_sources']}, splits {srcs}")
    if abs(gl["pos_rate"] - gl["n_pos"] / gl["n_rows"]) > 1e-6:
        return _fail("DATA-CROSS", f"global pos_rate {gl['pos_rate']} != n_pos/n_rows")
    closures = (("rows = bursts + sub-burst extras",
                 au["n_rows"], au["n_bursts"] + au["n_subburst_extra_rows"]),
                ("TNS bursts = bursts", au["n_tns_bursts"], au["n_bursts"]),
                ("sources = repeaters + one-offs",
                 au["n_unique_sources"], au["n_repeater_sources"] + au["n_oneoff_sources"]))
    for label, got, want in closures:
        if got != want:
            return _fail("DATA-CROSS", f"burst/row bookkeeping does not close: {label} {n_i(got)} != {n_i(want)}")
    zo = d["zero_overlap"]
    if any(zo[k] != 0 for k in ("shared_sources", "shared_tns", "shared_events", "shared_rows")):
        return _fail("DATA-CROSS", f"G2 reports nonzero split overlap: {zo}")
    if not (d["doi"] and d["version"]):
        return _fail("DATA-CROSS", "download receipt lost its DOI or version")
    print(f"  OK data rows={n_i(au['n_rows'])} sources={n_i(au['n_unique_sources'])} bursts={n_i(au['n_bursts'])}")
    return 0


def splits_check(vend: pathlib.Path, man: dict) -> int:
    for pair, ov in man["overlaps"].items():
        for kind in ("n_sources", "n_tns", "n_events", "n_rows"):
            if ov[kind] != 0:
                return _fail("SPLIT-CROSS", f"{pair} shares {ov[kind]} {kind[2:]}")
    hashes = {k: (v["source_set_sha256"], v["tns_set_sha256"], v["row_sha256"]) for k, v in man["splits"].items()}
    seen = {}
    for name, hs in hashes.items():
        for h in hs:
            if h in seen:
                return _fail("SPLIT-CROSS", f"{name} and {seen[h]} share a set hash")
            seen[h] = name
    for name, s in man["splits"].items():
        if s["n_rows"] != len(s["indices"]):
            return _fail("SPLIT-CROSS", f"{name} records {s['n_rows']} rows but {len(s['indices'])} indices")
        if abs(s["pos_rate"] - s["n_pos_rows"] / s["n_rows"]) > 1e-6:
            return _fail("SPLIT-CROSS", f"{name} pos_rate does not match its own counts")
        if s["n_repeater_sources"] + s["n_oneoff_sources"] != s["n_sources"]:
            return _fail("SPLIT-CROSS", f"{name} repeater + one-off sources != sources")
    val, test = man["splits"]["val"], man["splits"]["test"]
    for label, got, want in (("n_val_neg", val["n_rows"] - val["n_pos_rows"], ANCHOR["n_val_neg"]),
                             ("n_test_neg", test["n_rows"] - test["n_pos_rows"], ANCHOR["n_test_neg"]),
                             ("n_test_pos", test["n_pos_rows"], ANCHOR["n_test_pos"]),
                             ("n_test_pos_sources", test["n_repeater_sources"], ANCHOR["n_test_pos_sources"])):
        if got != want:
            return _fail("SPLIT-CROSS", f"{label} derived {got}, declared anchor {want}")
    for k, c in man["counts_m2"].items():
        if c != ANCHOR[k]:
            return _fail("SPLIT-CROSS", f"module 2 receipt counts {k}={c}, splits give {ANCHOR[k]}")
    print(f"  OK splits 0 overlap val_neg={ANCHOR['n_val_neg']} test_neg={ANCHOR['n_test_neg']}")
    return 0


def protocol_check(vend: pathlib.Path, man: dict) -> int:
    n_val_neg = ANCHOR["n_val_neg"]
    for a, k in man["kmax"].items():
        if k != int(n_val_neg * a + 1e-9):
            return _fail("KMAX-DRIFT", f"k_max({alpha_lbl(a)})={k}, floor({alpha_lbl(a)} x {n_val_neg})={int(n_val_neg * a)}")
    if len(man["alphas"]) != 7 or len(man["kmax"]) != 7:
        return _fail("KMAX-DRIFT", f"expected 7 alphas, derived {len(man['alphas'])}")
    if man["protocol"]["streams"] != len(man["cells"]):
        return _fail("CELLS-DRIFT", f"bake-off recorded {man['protocol']['streams']} score streams, "
                                    f"expected one per scored cell ({len(man['cells'])})")
    if len(man["protocol"]["na"]) != 2:
        return _fail("CELLS-DRIFT", f"expected 2 n/a cells, receipt lists {len(man['protocol']['na'])}")
    for na in man["protocol"]["na"]:
        if na["group"] == "morphology" or na["arm"] != "A1":
            return _fail("CELLS-DRIFT", f"n/a cell {na['group']}/{na['arm']} is not an A1 non-morphology cell")
    if man["protocol"]["shortlist"] not in man["packet"]["top20"] and man["protocol"]["shortlist"] != "observational__A4":
        return _fail("CELLS-DRIFT", f"module 2 shortlist arm {man['protocol']['shortlist']} is not a bake-off cell")
    print(f"  OK protocol alphas=7 kmax={man['kmax'][man['alphas'][-1]]} streams=20 na=2")
    return 0


def cells_check(vend: pathlib.Path, man: dict) -> int:
    if len(man["cells"]) != 10:
        return _fail("CELLS-DRIFT", f"bake-off derived {len(man['cells'])} cells, expected 10")
    na_pairs = {(x["group"], x["arm"]) for x in man["protocol"]["na"]}
    want = {(g, a) for g in GROUPS for a in ("A1", "A2", "A3", "A4")} - na_pairs
    if set(man["cells"]) != want:
        return _fail("CELLS-DRIFT", f"cell grid changed: {sorted(set(man['cells']) ^ want)}")
    for key, c in man["cells"].items():
        if not (0.0 <= c["test_pr_auc"] <= 1.0 and 0.0 <= c["test_roc_auc"] <= 1.0):
            return _fail("CELLS-DRIFT", f"{key[0]}/{key[1]} test metrics outside [0,1]")
        if c["test_pr_auc"] > c["test_roc_auc"] + 1e-12 and c["test_roc_auc"] < 1.0:
            return _fail("CELLS-DRIFT", f"{key[0]}/{key[1]} PR-AUC exceeds ROC-AUC on a positive-rate {ANCHOR['n_test_pos']}/{ANCHOR['n_test_pos'] + ANCHOR['n_test_neg']} set")
        if len(c["operating_points"]) != 5:
            return _fail("CELLS-DRIFT", f"{key[0]}/{key[1]} carries {len(c['operating_points'])} operating points, expected 5")
    print(f"  OK cells=10 metrics in range")
    return 0


def ops_check(vend: pathlib.Path, man: dict) -> int:
    if len(man["ops_m2"]) != M2_OPS or len(man["ops_m4"]) != M4_OPS:
        return _fail("OP-DRIFT", f"operating-point counts derived M2={len(man['ops_m2'])} M4={len(man['ops_m4'])}, expected {M2_OPS}+{M4_OPS}")
    a2 = {k[2] for k in man["ops_m2"]}
    a4 = {k[2] for k in man["ops_m4"]}
    if not a2 <= a4:
        return _fail("OP-DRIFT", f"module 2 alphas {sorted(a2 - a4)} are absent from the module 4 sweep")
    if len(a4 - a2) != 2 or len(a4) != len(man["alphas"]):
        return _fail("OP-DRIFT", f"module 4 sweeps alphas {sorted(a4)}, module 2 reports {sorted(a2)} "
                                 f"of the {len(man['alphas'])}-point protocol grid")
    n_pos, n_neg = ANCHOR["n_test_pos"], ANCHOR["n_test_neg"]
    for key, o4 in sorted(man["ops_m4"].items()):
        lbl = f"{key[0]}/{key[1]}@{alpha_lbl(key[2])}"
        o2 = man["ops_m2"].get(key)
        if o2 is not None:
            for f in ("tau", "test_tp_count", "test_fp_count", "val_fp_count", "k_max", "test_recall", "test_fpr_achieved"):
                if o2[f] != o4[f]:
                    return _fail("OP-DRIFT", f"{lbl} {f} differs: module 2 {o2[f]} vs module 4 {o4[f]}")
        if o4["val_fp_count"] > o4["k_max"]:
            return _fail("CEILING-BREACH", f"{lbl} val_fp_count {o4['val_fp_count']} exceeds k_max {o4['k_max']}")
        if abs(o4["test_recall"] - o4["test_tp_count"] / n_pos) > 1e-9:
            return _fail("OP-DRIFT", f"{lbl} test_recall != tp/{n_pos}")
        if abs(o4["test_fpr_achieved"] - o4["test_fp_count"] / n_neg) > 1e-9:
            return _fail("OP-DRIFT", f"{lbl} test_fpr_achieved != fp/{n_neg}")
        lo, hi = _wilson(o4["test_tp_count"], n_pos)
        if abs(lo - o4["wilson_recall_lo"]) > 1e-9 or abs(hi - o4["wilson_recall_hi"]) > 1e-9:
            return _fail("WILSON-DRIFT", f"{lbl} recall interval != recomputed Wilson [{lo:.9f}, {hi:.9f}]")
        flo, fhi = _wilson(o4["test_fp_count"], n_neg)
        if abs(flo - o4["wilson_fpr_lo"]) > 1e-9 or abs(fhi - o4["wilson_fpr_hi"]) > 1e-9:
            return _fail("WILSON-DRIFT", f"{lbl} FPR interval != recomputed Wilson [{flo:.9f}, {fhi:.9f}]")
    print(f"  OK ops {M2_OPS}+{M4_OPS} cross M2=M4, ceiling held, Wilson recomputed")
    return 0


def packet_check(vend: pathlib.Path, man: dict) -> int:
    pk = man["packet"]
    if pk["n"] != PACKET_N or pk["props"] != PACKET_PROPS or pk["shared"] != PACKET_SHARED:
        return _fail("PACKET-DRIFT", f"packet derived entries={pk['n']} props={pk['props']} shared={pk['shared']}, expected {PACKET_N}/{PACKET_PROPS}/{PACKET_SHARED}")
    ids = [e["source_id"] for e in pk["entries"]]
    if len(set(ids)) != PACKET_N:
        return _fail("PACKET-DRIFT", "review packet carries duplicate source IDs")
    if len(pk["top20"]) != 3:
        return _fail("PACKET-DRIFT", f"shortlist has {len(pk['top20'])} arm lists, expected 3")
    shortlist_arm = man["protocol"]["shortlist"]
    union = {sid for lst in pk["top20"].values() for sid in lst}
    for arm, lst in pk["top20"].items():
        if len(lst) != PACKET_N or len(set(lst)) != PACKET_N:
            return _fail("PACKET-DRIFT", f"top-20 list {arm} holds {len(lst)} unique IDs")
    if set(pk["top20"][shortlist_arm]) != set(ids):
        return _fail("PACKET-DRIFT", f"the {PACKET_N} packet entries differ from the {shortlist_arm} shortlist "
                                     f"({len(set(pk['top20'][shortlist_arm]))} IDs)")
    if not set(ids) <= union:
        return _fail("PACKET-DRIFT", f"packet names {sorted(set(ids) - union)[:3]}, absent from every arm shortlist")
    scores = {e["source_id"]: e["scores"] for e in pk["entries"]}
    mx = {e["source_id"]: e["max_score"] for arm, lst in pk["top20"].items() for e in
          json.loads((vend / M3).read_text(encoding="utf-8"))["top20"][arm]}
    for sid, s in scores.items():
        for key, v in s.items():
            if not (0.0 <= v <= 1.0):
                return _fail("PACKET-DRIFT", f"{sid} {key} score {v} outside [0,1]")
    if len(man["triple"]) != CONSENSUS_N:
        return _fail("PACKET-DRIFT", f"triple-arm consensus derived {len(man['triple'])}, expected {CONSENSUS_N}")
    if sorted(e["source_id"] for e in man["consensus_field"]) != sorted(man["triple"]):
        return _fail("PACKET-DRIFT", f"packet consensus field {man['consensus_field']} disagrees with the recomputed triple-arm set {man['triple']}")
    st = man["standout"]
    if st["id"] in man["triple"] or st["obs_rank"] is not None or st["mor"] < 0.9:
        return _fail("PACKET-DRIFT", f"morphology-only standout {st['id']} mor={st['mor']} is not an observational-arm blind, morphology-led candidate")
    if st["entry"] is not None and st["entry"]["scores"]["morphology__A4"] != st["mor"]:
        return _fail("PACKET-DRIFT", f"standout {st['id']} packet score disagrees with its top-20 row")
    _ = mx
    print(f"  OK packet entries={PACKET_N} props={PACKET_PROPS} triple={CONSENSUS_N} shared={PACKET_SHARED}")
    return 0


def gate_check(vend: pathlib.Path, man: dict) -> int:
    g = man["gates"]
    for name in ("M2G", "M3G", "M4G"):
        if g[name]["ok"] is not True:
            return _fail("GATE-CROSS", f"{name} gate receipt is not ok")
    c2, c3, c4 = g["M2G"]["checks"], g["M3G"]["checks"], g["M4G"]["checks"]
    want2 = {"cells": 10, "operating_points": M2_OPS, "streams": 20}
    want3 = {"entries": PACKET_N, "props_per_entry": PACKET_PROPS, "shared": PACKET_SHARED}
    want4 = {"ablation_tables": ABL_TOTAL, "cells": 10, "operating_points": M4_OPS}
    for name, got, want in (("M2G", c2, want2), ("M3G", c3, want3), ("M4G", c4, want4)):
        for k, v in want.items():
            if got.get(k) != v:
                return _fail("GATE-CROSS", f"{name} reports {k}={got.get(k)}, receipts derive {v}")
    if c2["streams"] != 2 * man["protocol"]["streams"]:
        return _fail("GATE-CROSS", f"M2G streams={c2['streams']}, receipts derive "
                                   f"2 x {man['protocol']['streams']} (val + test per scored cell)")
    if g["M3G"]["arms"] != 3:
        return _fail("GATE-CROSS", f"M3G arms={g['M3G']['arms']}, three arms were scored")
    for k, v in ANCHOR.items():
        if g["M4G"]["counts"].get(k) != v:
            return _fail("GATE-CROSS", f"M4G counts {k}={g['M4G']['counts'].get(k)}, splits derive {v}")
    if man["protocol"]["m2_receipt_sha256"] != sha(vend / M2):
        return _fail("GATE-CROSS", "module 4 receipt pins a different module 2 receipt digest")
    print("  OK gates M2G/M3G/M4G ok, counts cross-derived")
    return 0


def mcnemar_check(vend: pathlib.Path, man: dict) -> int:
    if len(man["ablation"]) != ABL_TOTAL or man["row_tables"] != ABL_ROW or man["src_tables"] != ABL_ROW:
        return _fail("MCNEMAR-CROSS", f"ablation tables derived row={man['row_tables']} source={man['src_tables']}, expected {ABL_ROW}+{ABL_ROW}")
    if man["p_bad"]:
        return _fail("MCNEMAR-CROSS", f"{len(man['p_bad'])} tables disagree with the recomputed exact McNemar p, first {man['p_bad'][0]}")
    for t in man["ablation"]:
        tot = t["a_only"] + t["b_only"] + t["both_caught"] + t["both_missed"]
        base = ANCHOR["n_test_pos"] if t["level"] == "row" else ANCHOR["n_test_pos_sources"]
        if tot != base:
            return _fail("MCNEMAR-CROSS", f"{t['pair'][0]}>{t['pair'][1]}/{t['arm']}@{alpha_lbl(t['alpha'])}/{t['level']} cells sum to {tot}, expected {base}")
    print(f"  OK mcnemar tables={ABL_TOTAL} p recomputed, discordant cells sum to {ANCHOR['n_test_pos']}")
    return 0


def marginal_check(vend: pathlib.Path, man: dict) -> int:
    if len(man["marg_bad"]) != 0:
        return _fail("MARGINAL-CROSS", f"{len(man['marg_bad'])}/{man['row_tables']} row-level marginals contradict the operating points, first {man['marg_bad'][0]}")
    if man["bug"]["marginals clean"] != [str(len(man["marg_bad"])), str(man["row_tables"])]:
        return _fail("MARGINAL-CROSS", f"perm-record.md claims marginals {man['bug']['marginals clean']}, receipts derive 0/{man['row_tables']}")
    print(f"  OK marginals 0/{man['row_tables']} row-level contradictions")
    return 0


def seam_check(vend: pathlib.Path, man: dict) -> int:
    s = man["seam"]
    if not (s["full"]["pr_auc"] > s["morphology"]["pr_auc"] > s["observational"]["pr_auc"]):
        return _fail("RECALL-DRIFT", "PR-AUC ordering full > morphology > observational no longer holds")
    if not (s["full"]["roc_auc"] > s["morphology"]["roc_auc"] > s["observational"]["roc_auc"]):
        return _fail("RECALL-DRIFT", "ROC-AUC ordering full > morphology > observational no longer holds")
    if sorted(man["head_sig"]) != sorted(ARMS):
        return _fail("RECALL-DRIFT", f"morphology vs observational at {alpha_lbl(HEAD_ALPHA)} FPR is significant for {man['head_sig']}, expected all of {list(ARMS)}")
    if abs(s["morphology"]["recall"] - s["observational"]["recall"]) < 0.15:
        return _fail("RECALL-DRIFT", "morphology recall gain over observational is no longer decisive")
    pairs = {tuple(t["pair"]): t for t in man["ablation"]
             if t["level"] == "row" and t["arm"] == "A2" and abs(t["alpha"] - 0.01) < 1e-12}
    for label, grp in (("corrected full>mor 1pct", "morphology"), ("corrected full>obs 1pct", "observational")):
        want = f"{pairs[('full', grp)]['mcnemar_p']:.4f}"
        if man["bug"][label] != want:
            return _fail("RECALL-DRIFT", f"perm-record.md states full/A2 > {grp}/A2 at 1% FPR as p={man['bug'][label]}, receipt derives {want}")
    mor_obs_10 = [t for t in man["ablation"] if t["level"] == "row" and tuple(t["pair"]) == ("morphology", "observational")
                  and abs(t["alpha"] - HEAD_ALPHA) < 1e-12]
    thr = f"{min(t['mcnemar_p'] for t in mor_obs_10):.0e}".replace("-0", "-").lstrip("0").lstrip("e-")
    _ = thr
    if max(t["mcnemar_p"] for t in mor_obs_10) > 1e-4:
        return _fail("RECALL-DRIFT", "morphology vs observational is not significant at p<=1e-4 for every arm at 10% FPR")
    if man["bug"]["corrected mor>obs 10pct"] != "1e-4":
        return _fail("RECALL-DRIFT", f"perm-record.md states the 10% threshold as {man['bug']['corrected mor>obs 10pct']}")
    print(f"  OK seam mor PR-AUC {f4(s['morphology']['pr_auc'])} > obs {f4(s['observational']['pr_auc'])}, full {f4(s['full']['pr_auc'])}; 3/3 arms at 10%")
    return 0


def bug_check(vend: pathlib.Path, man: dict) -> int:
    b = man["bug"]
    for label in ("bug introduced", "bug fixed"):
        if not re.fullmatch(r"[0-9a-f]{7}", b[label]):
            return _fail("BUG-DRIFT", f"perm-record.md {label} sha {b[label]!r} is not a 7-hex commit")
    head = man["source_head"][:7]
    if not re.fullmatch(r"[0-9a-f]{7}", head):
        return _fail("BUG-DRIFT", f"pin.json HEAD {head!r} is not a 7-hex commit; re-run --sync-vendor")
    if head == b["bug introduced"]:
        return _fail("BUG-DRIFT", f"audit HEAD {head} is the buggy commit, the corrected sweep is not vendored")
    if head == b["bug fixed"]:
        return _fail("BUG-DRIFT", f"audit HEAD {head} is the fix commit itself, later closeout commits are not vendored")
    if int(b["sums pins"]) != SUMS_PINS:
        return _fail("BUG-DRIFT", f"perm-record.md states {b['sums pins']} pins, {SUMS} lists {SUMS_PINS}")
    if float(b["retracted p"]) >= SIG_LEVEL:
        return _fail("BUG-DRIFT", f"retracted 1% claim p<={b['retracted p']} never claimed significance")
    lo, hi = _mor_obs_range(man, 0.01)
    if lo < SIG_LEVEL:
        return _fail("BUG-DRIFT", f"corrected morphology-vs-observational 1% table is significant (p={pex(lo)}), "
                                  f"so the retracted p<={b['retracted p']} claim is not contradicted")
    if any(abs(float(b[k]) - float(b["retracted p"])) < 1e-12 for k in ("corrected full>mor 1pct", "corrected full>obs 1pct")):
        return _fail("BUG-DRIFT", f"retracted p<={b['retracted p']} still equals a corrected 1% p-value")
    if man["gates"]["M4G"]["ok"] is not True:
        return _fail("BUG-DRIFT", "M4G is not green on the corrected receipt")
    print(f"  OK bug {b['bug introduced']} -> {b['bug fixed']}, retracted p<={b['retracted p']} vs corrected {b['corrected full>mor 1pct']}/{b['corrected full>obs 1pct']}")
    return 0


CHECKS = (sums_check, env_check, data_check, splits_check, protocol_check, cells_check, ops_check,
          packet_check, gate_check, mcnemar_check, marginal_check, seam_check, bug_check)


def check(root: pathlib.Path, vend: pathlib.Path) -> int:
    for rel, _ in artifacts():
        if not (vend / rel).is_file():
            return _fail("VENDOR-MISSING", f"{vend / rel} absent; run --sync-vendor")
    pin = json.loads((vend / PIN).read_text(encoding="utf-8"))
    man = derive_manifest(vend, pin.get("source_head", ""))
    if isinstance(man, int):
        return man
    rc = doc_pin_check(vend)
    if rc:
        return rc
    rc = format_check(vend)
    if rc:
        return rc
    for step in CHECKS:
        rc = step(vend, man)
        if rc:
            return rc
    print(f"CHECK-OK pins={man['sums_pins']} cells=10 ops={M2_OPS}+{M4_OPS} tables={ABL_TOTAL} "
          f"marginals=0/{man['row_tables']} packet={PACKET_N} triple={len(man['triple'])}")
    return 0


# --------------------------------------------------------------------------- facts
def _wrap(fn, *args):
    try:
        return fn(*args)
    except Exception as exc:  # a receipt that no longer parses is a drift, not a traceback
        return _fail("RECEIPT-FORMAT", f"{fn.__name__}: {type(exc).__name__}: {exc}")


def f3(v) -> str:
    return f"{float(v):.3f}"


def _extreme(man: dict, key: str, want_max: bool) -> dict:
    cells = list(man["cells"].values())
    return max(cells, key=lambda c: c[key]) if want_max else min(cells, key=lambda c: c[key])


def _cell(man: dict, group: str, arm: str) -> dict:
    return man["cells"][(group, arm)]


def _op4(man: dict, group: str, arm: str, alpha: float = HEAD_ALPHA) -> dict:
    return man["ops_m4"][(group, arm, alpha)]


def _mor_obs(man: dict, arm: str, alpha: float) -> float:
    for t in man["ablation"]:
        if t["pair"] == ["morphology", "observational"] and t["arm"] == arm and abs(t["alpha"] - alpha) < 1e-12 \
                and t["level"] == "row":
            return t["mcnemar_p"]
    raise KeyError(f"no morphology>observational row table for {arm}@{alpha}")


def derive_facts(man: dict) -> list:
    """(label, expected text, pages) - every numeral the two CHIME pages quote, re-derived here."""
    dat, aud, sp, g2 = man["data"], man["data"]["audit"], man["splits"], man["gates"]
    seam, pk, st, bug = man["seam"], man["packet"], man["standout"], man["bug"]
    both, eng, plain = (PLAIN_PAGE, ENG_PAGE), (ENG_PAGE,), (PLAIN_PAGE,)
    best = _extreme(man, "test_pr_auc", True)
    worst = _extreme(man, "test_pr_auc", False)
    m4c = g2["M4G"]["counts"]
    f = [
        ("dataset rows", n_i(aud["n_rows"]), both),
        ("dataset bytes", n_i(dat["csv_bytes"]), eng),
        ("dataset csv sha", dat["csv_sha256"][:12], eng),
        ("dataset api sha", dat["api_sha256"][:12], eng),
        ("dataset columns", n_i(dat["columns"]), eng),
        ("dataset version", str(dat["version"]), eng),
        ("dataset doi", dat["doi"], both),
        ("TNS bursts", n_i(aud["n_tns_bursts"]), both),
        ("unique sources", n_i(aud["n_unique_sources"]), both),
        ("repeater rows", n_i(aud["n_repeater_rows"]), both),
        ("repeater sources", n_i(aud["n_repeater_sources"]), both),
        ("one-off sources", n_i(aud["n_oneoff_sources"]), both),
        ("multi-subburst events", n_i(aud["n_events_multi_subburst"]), eng),
        ("global positive rate", pct4(aud and dat["global"]["pos_rate"]), eng),
        ("val negatives", n_i(m4c["n_val_neg"]), both),
        ("test negatives", n_i(m4c["n_test_neg"]), both),
        ("test positives", n_i(m4c["n_test_pos"]), both),
        ("test repeater sources", n_i(m4c["n_test_pos_sources"]), both),
        ("python", man["env"]["python"], eng),
        ("libc", man["env"]["libc"], eng),
        ("machine", man["env"]["machine"], eng),
        ("cuda rule", man["env"]["hard_rule"], eng),
    ]
    for grp in ("train", "val", "test"):
        s = sp[grp]
        f += [(f"{grp} rows", n_i(s["n_rows"]), eng),
              (f"{grp} sources", n_i(s["n_sources"]), eng),
              (f"{grp} positive rows", n_i(s["n_pos_rows"]), eng),
              (f"{grp} repeater sources", n_i(s["n_repeater_sources"]), both),
              (f"{grp} positive rate", pct4(s["pos_rate"]), eng)]
    for pair in ("train_val", "train_test", "val_test"):
        o = man["overlaps"][pair]
        f.append((f"{pair} overlap", f'{o["n_sources"]}/{o["n_tns"]}/{o["n_events"]}/{o["n_rows"]}', eng))
        kmax_lbl = ", ".join(f"{alpha_lbl(a)}\u2192{k}" for a, k in sorted(man["kmax"].items(), reverse=True))
    f += [("k_max rule", f"{kmax_lbl} = floor(alpha x {n_i(m4c['n_val_neg'])})", eng),
          ("alpha grid", ", ".join(alpha_lbl(a) for a in man["alphas"]), eng),
          ("tau rule M2", man["protocol"]["tau_m2"], eng),
          ("tau rule M4", man["protocol"]["tau_m4"], eng),
          ("random seed", str(man["protocol"]["seed"]), eng),
          ("score streams", n_i(man["protocol"]["streams"]), eng),
          ("shortlist arm", man["protocol"]["shortlist"], eng),
          ("M2 receipt sha", man["protocol"]["m2_receipt_sha256"][:12], eng),
          ("bake-off cells", n_i(len(man["cells"])), both),
          ("best cell", f'{best["group"]}/{best["arm"]} {f4(best["test_pr_auc"])}', both),
          ("worst cell", f'{worst["group"]}/{worst["arm"]} {f4(worst["test_pr_auc"])}', eng),
          ("M2 operating points", n_i(man["ops"]["m2"]), eng),
          ("M4 operating points", n_i(man["ops"]["m4"]), eng)]
    for grp in GROUPS:
        c, op = _cell(man, grp, HEADLINE_CELL), _op4(man, grp, HEADLINE_CELL)
        f += [(f"{grp} features", n_i(c["n_features"]), eng),
              (f"{grp} val PR-AUC", f4(c["val_pr_auc"]), eng),
              (f"{grp} PR-AUC", f4(c["test_pr_auc"]), both),
              (f"{grp} ROC-AUC", f4(c["test_roc_auc"]), both),
              (f"{grp} recall at 10%", pct1(op["test_recall"]), both),
              (f"{grp} achieved FPR", pct1(op["test_fpr_achieved"]), eng),
              (f"{grp} tau", f3(op["tau"]), eng),
              (f"{grp} TP", n_i(op["test_tp_count"]), eng),
              (f"{grp} FP", n_i(op["test_fp_count"]), eng),
              (f"{grp} recall CI", f'{pct1(op["wilson_recall_lo"])}-{pct1(op["wilson_recall_hi"])}', eng)]
    f += [("ablation tables", n_i(man["row_tables"] + man["src_tables"]), both),
          ("row tables", n_i(man["row_tables"]), eng),
          ("source tables", n_i(man["src_tables"]), eng),
          ("marginal contradictions", f'0/{man["row_tables"]}', both),
          ("marginal law", "Durable law: paired-ablation marginals MUST equal", eng)]
    for arm in ARMS:
        f.append((f"mor vs obs {arm} at 10%", f"p <= {pex(_mor_obs(man, arm, HEAD_ALPHA))}", both))
    f.append(("mor vs obs arms significant", str(len(man["head_sig"])), both))
    f += [("full vs mor A2 at 1%", f"p = {pex(_mor_obs_p(man, ['full', 'morphology'], 'A2', 0.01))}", eng),
          ("full vs obs A2 at 1%", f"p = {pex(_mor_obs_p(man, ['full', 'observational'], 'A2', 0.01))}", eng),
          ("1% significant pairs", str(len(man["sig1"])), eng),
          ("mor vs obs at 1%", f"p = {pex(_mor_obs_range(man, 0.01)[0])}-{pex(_mor_obs_range(man, 0.01)[1])}", both),
          ("packet entries", n_i(pk["n"]), both),
          ("packet properties", n_i(pk["props"]), eng),
          ("shared candidates", n_i(pk["shared"]), both),
          ("two-arm candidates", n_i(man["two_arm"]), eng),
          ("triple-arm candidates", n_i(len(man["triple"])), both),
          ("consensus rule", pk["rule"], eng),
          ("standout id", st["id"], both),
          ("standout morphology score", f3(st["mor"]), both),
          ("standout morphology rank", f'rank {st["mor_rank"]}', eng),
          ("standout full rank", f'rank {st["full_rank"]}', eng),
          ("vendored files", n_i(len(artifacts())), eng),
          ("SHA256SUMS pins", n_i(man["sums_pins"]), both),
          ("source head", man["source_head"], eng),
          ("bug introduced", bug["bug introduced"], both),
          ("bug fixed", bug["bug fixed"], both),
          ("retracted p", f'p <= {bug["retracted p"]}', both),
          ("corrected full vs mor 1%", f'p = {bug["corrected full>mor 1pct"]}', both),
          ("corrected full vs obs 1%", f'p = {bug["corrected full>obs 1pct"]}', both),
          ("corrected mor vs obs 10%", f'p <= {bug["corrected mor>obs 10pct"]}', both),
          ("M2G cells", n_i(g2["M2G"]["checks"]["cells"]), eng),
          ("M2G operating points", n_i(g2["M2G"]["checks"]["operating_points"]), eng),
          ("M2G streams", n_i(g2["M2G"]["checks"]["streams"]), eng),
          ("M3G entries", n_i(g2["M3G"]["checks"]["entries"]), eng),
          ("M3G shared", n_i(g2["M3G"]["checks"]["shared"]), eng),
          ("M3G arms", n_i(g2["M3G"]["arms"]), eng),
          ("M4G cells", n_i(g2["M4G"]["checks"]["cells"]), eng),
          ("M4G operating points", n_i(g2["M4G"]["checks"]["operating_points"]), eng),
          ("M4G ablation tables", n_i(g2["M4G"]["checks"]["ablation_tables"]), eng),
    ]
    for e in man["consensus_field"]:
        sid = e["source_id"]
        f += [(f"{sid} full", f3(e["scores"]["full__A4"]), both),
              (f"{sid} morphology", f3(e["scores"]["morphology__A4"]), both),
              (f"{sid} observational", f3(e["scores"]["observational__A4"]), both),
              (f"{sid} full rank", f'rank {e["ranks"]["full__A4"]}', eng),
              (f"{sid} morphology rank", f'rank {e["ranks"]["morphology__A4"]}', eng),
              (f"{sid} observational rank", f'rank {e["ranks"]["observational__A4"]}', eng)]
    return f


def _mor_obs_range(man: dict, alpha: float) -> tuple:
    """row-level morphology vs observational McNemar p-values at one alpha, all arms."""
    p_vals = [t["mcnemar_p"] for t in man["ablation"]
              if t["pair"] == ["morphology", "observational"] and abs(t["alpha"] - alpha) < 1e-12
              and t["level"] == "row"]
    if len(p_vals) != len(ARMS):
        raise KeyError(f"expected {len(ARMS)} morphology-vs-observational row tables at {alpha}, got {len(p_vals)}")
    return min(p_vals), max(p_vals)


def _mor_obs_p(man: dict, pair: list, arm: str, alpha: float) -> float:
    for t in man["ablation"]:
        if t["pair"] == pair and t["arm"] == arm and abs(t["alpha"] - alpha) < 1e-12 and t["level"] == "row":
            return t["mcnemar_p"]
    raise KeyError(f"no {pair} row table for {arm}@{alpha}")


def _load(root: pathlib.Path):
    vend = root / VEND_REL
    pin_p = vend / PIN
    if not pin_p.is_file():
        return _fail("VENDOR-MISSING", f"{VEND_REL} lacks {PIN}; run --sync-vendor"), None
    pin = json.loads(pin_p.read_text(encoding="utf-8"))
    man = _wrap(derive_manifest, vend, pin.get("source_head", ""))
    return (None, man) if not isinstance(man, int) else (man, None)


def facts(root: pathlib.Path) -> int:
    err, man = _load(root)
    if err:
        return err
    gone = [p for p in PAGES if not (root / "docs" / p).is_file()]
    if gone:
        return _fail("FACT-DRIFT", "served page missing: " + ", ".join(gone))
    pages = {p: (root / "docs" / p).read_text(encoding="utf-8") for p in PAGES}
    rows = derive_facts(man)
    missing = [f'{lab} ({want!r}) missing from {p}' for lab, want, ps in rows for p in ps if want not in pages[p]]
    if missing:
        return _fail("FACT-DRIFT", "; ".join(missing[:12]) + ("" if len(missing) <= 12 else f"; ..+{len(missing) - 12}"))
    print(f"FACT-OK pages={len(PAGES)} facts={len(rows)}")
    return 0


# --------------------------------------------------------------------------- site prose
SITE_PINS = ((SITE_FILES[0], (("morphology PR-AUC", "mor"), ("full PR-AUC", "full"),
                              ("full recall", "recall"), ("consensus candidates", "cons"),
                              ("pins", "pins"))),
             (SITE_FILES[1], (("morphology PR-AUC", "mor"), ("full recall", "recall"), ("pins", "pins"))),
             (SITE_FILES[2], (("source head", "head"), ("pins", "pins"), ("full PR-AUC", "full"))))


def derive_site(man: dict) -> list:
    """(file, label, expected) - the numerals the nav card, README row and llms.txt entry quote."""
    vals = {"mor": f4(_cell(man, "morphology", HEADLINE_CELL)["test_pr_auc"]),
            "full": f4(_cell(man, "full", HEADLINE_CELL)["test_pr_auc"]),
            "recall": pct1(_op4(man, "full", HEADLINE_CELL)["test_recall"]),
            "cons": str(len(man["triple"])), "pins": n_i(man["sums_pins"]),
            "head": man["source_head"]}
    return [(rel, lab, vals[key]) for rel, pins in SITE_PINS for lab, key in pins]


def site(root: pathlib.Path) -> int:
    err, man = _load(root)
    if err:
        return err
    for rel in SITE_FILES:
        if not (root / rel).is_file():
            return _fail("SITE-DRIFT", f"{rel} is gone")
    text = {rel: (root / rel).read_text(encoding="utf-8") for rel in SITE_FILES}
    bad = [f"{rel}: {lab} ({want!r})" for rel, lab, want in derive_site(man) if want not in text[rel]]
    if bad:
        return _fail("SITE-DRIFT", "site prose quotes a numeral the receipts do not support: " + "; ".join(bad))
    print(f"SITE-OK files={len(SITE_FILES)} facts={len(derive_site(man))}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="vendor the CHIME/FRB Catalog 2 repeater governance audit")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    ap.add_argument("--source", default=str(pathlib.Path.home() / "Projects/chime-frb-cat2-repeater-audit"),
                    help="path to the local-only audit repo")
    ap.add_argument("--sync-vendor", action="store_true", help="stage the snapshot, write manifest and pin")
    ap.add_argument("--verify-vendor", action="store_true", help="bytes vs SHA256SUMS, pin, HEAD, leak scan")
    ap.add_argument("--check", action="store_true", help="re-derive every manifest claim from the staged bytes")
    ap.add_argument("--facts", action="store_true", help="re-derive every numeral the served pages quote")
    ap.add_argument("--site", action="store_true", help="re-derive every numeral the site prose quotes")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    vend = root / VEND_REL
    if a.sync_vendor:
        return sync_vendor(pathlib.Path(a.source).resolve(), root)
    if a.verify_vendor:
        return verify_vendor(root, pathlib.Path(a.source).resolve())
    if a.check:
        return check(root, vend)
    if a.facts:
        return facts(root)
    if a.site:
        return site(root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
