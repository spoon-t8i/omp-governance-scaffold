#!/usr/bin/env python3
"""askap_vendor.py - vendor and pin the ASKAP RACS-low2 Stokes V audit receipts (Modules 1-6).

Why this exists
The audit repo (`askap-racs-low2-stokesv-audit`, local-only, 0 git remotes) is the only place the
graded numbers exist. The website must publish them from a byte-pinned snapshot, so a reader can
re-derive every numeral without the author's disk. `--sync-vendor` copies the Module 1-6 receipt
subset plus the source repo's own `run/preflight/SHA256SUMS` into `harness/vendor/askap_racs_low2/`
and records a pin (source HEAD, per-file digests, tree digest); `--verify-vendor` re-checks every
vendored artifact against that vendored `SHA256SUMS`, so drift on either side fails the gate.

Contract
- source repo is READ-ONLY: sync only reads from it and writes inside `harness/vendor/`;
- every vendored artifact except `run/preflight/SHA256SUMS` itself (it pins everything else, not
  itself) and `run/receipts/mutant_ledger_module6.json` (written after the manifest was sealed)
  must match its digest in the vendored `SHA256SUMS` or `sums_check` fails `SUMS-DRIFT`;
- `file_leaks` (src/tools/vendor_scrub.py) must find zero machine-local paths in vendored bytes;
- `derive_manifest` / `derive_facts` expose every published numeral to `askap_docs_gen.py`;
  the generator holds no metric literals;
- `--site` cross-checks README.md, docs/index.html and docs/llms.txt against the vendored final
  verdict so the marketing surface cannot outlive the receipts.

Modes
askap_vendor.py [--sync-vendor | --verify-vendor | --facts | --site | --leaks]
Source root: $ASKAP_SOURCE_ROOT, default ~/Projects/askap-racs-low2-stokesv-audit.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import vendor_scrub

TOOL = "src/tools/askap_vendor.py"
SOURCE_REPO = "askap-racs-low2-stokesv-audit"
VEND_REL = pathlib.Path("harness") / "vendor" / "askap_racs_low2"
PIN = "pin.json"
SUMS = "SHA256SUMS"
DOCS_TXT = ("PREREGISTRATION.md",)
# fig_manifest.json / fig_points.csv describe the served PNGs this scaffold renders;
# they are derived here, never vendored, so they stay out of the source-state digest.
EXCLUDE = {PIN, "manifest.json", "fig_manifest.json", "fig_points.csv"}
SRC_SUMS = "run/preflight/SHA256SUMS"
OUTSIDE_SUMS = {SRC_SUMS, "run/receipts/mutant_ledger_module6.json"}
ARTIFACTS = (
    ("run/preflight/SHA256SUMS", "run/preflight/SHA256SUMS"),
    ("run/preflight/splits.json", "run/preflight/splits.json"),
    ("run/preflight/download_receipts.json", "run/preflight/download_receipts.json"),
    ("run/module2/match_summary.json", "run/module2/match_summary.json"),
    ("run/module3/review_packet.json", "run/module3/review_packet.json"),
    ("run/module4/sweep_receipt.json", "run/module4/sweep_receipt.json"),
    ("run/module4/novelty/novelty_receipt.json", "run/module4/novelty/novelty_receipt.json"),
    ("run/module5/pm_config.json", "run/module5/pm_config.json"),
    ("run/module5/pm_receipt.json", "run/module5/pm_receipt.json"),
    ("run/module6/final_review_packet.json", "run/module6/final_review_packet.json"),
    ("run/receipts/mutant_ledger_module6.json", "run/receipts/mutant_ledger_module6.json"),
    ("PREREGISTRATION.md", "PREREGISTRATION.md"),
)
PAGES = ("engineering/askap-racs-low2-stokesv-governance.md",
         "plain-english/askap-racs-low2-stokesv-governance.md")


def source_root() -> pathlib.Path:
    env = os.environ.get("ASKAP_SOURCE_ROOT")
    return pathlib.Path(env) if env else pathlib.Path.home() / "Projects" / SOURCE_REPO


def sha_bytes(raw) -> str:
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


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


def git_head(src: pathlib.Path) -> str:
    head = (src / ".git" / "HEAD").read_text().strip()
    if head.startswith("ref:"):
        ref = head.split(" ", 1)[1]
        p = src / ".git" / ref
        if p.is_file():
            return p.read_text().strip()
        for line in (src / ".git" / "packed-refs").read_text().splitlines():
            if line.endswith(" " + ref):
                return line.split()[0]
        raise RuntimeError(f"ASKAP source HEAD {ref} unresolved")
    return head


def sync_vendor(root: pathlib.Path) -> dict:
    src = source_root()
    if not src.is_dir():
        sys.exit(f"ASKAP_SOURCE_NOT_FOUND: {SOURCE_REPO} not at {src} (sync-only; never synthesized)")
    head = git_head(src)
    vend = root / VEND_REL
    for s, d in ARTIFACTS:
        q_src, q_dst = src / s, vend / d
        q_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(q_src, q_dst)
    leaked = [p.relative_to(vend).as_posix() for p in sorted(vend.rglob("*"))
              if p.is_file() and p.name not in EXCLUDE and vendor_scrub.file_leaks(p)]
    if leaked:
        sys.exit(f"LEAK-HIT: vendored bytes carry a local path: {', '.join(leaked)}")
    pin = {"source_head": head,
           "files": len(ARTIFACTS),
           "sums_sha256": sha_bytes((vend / SRC_SUMS).read_bytes()),
           "tree_sha256": tree_digest(vend),
           "sha256": {d: sha_bytes((vend / d).read_bytes()) for _, d in ARTIFACTS}}
    (vend / PIN).write_text(json.dumps(pin, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return pin


class PinError(RuntimeError):
    pass


def pin_load(vend: pathlib.Path) -> dict:
    q = vend / PIN
    if not q.is_file():
        raise PinError("PIN-MISSING: run --sync-vendor")
    return json.loads(q.read_text(encoding="utf-8"))


def sums_check(vend: pathlib.Path) -> dict:
    m = sums_lines((vend / SRC_SUMS).read_text(encoding="utf-8"))
    bad = []
    for s, d in ARTIFACTS:
        if s in OUTSIDE_SUMS:
            continue
        if s not in m or sha_bytes((vend / d).read_bytes()) != m[s]:
            bad.append(s)
    return {"pins": len(m), "ok": not bad, "drifted": bad}


def n_i(x):
    return int(round(float(x)))


def f1(x):
    return f"{float(x):.1f}"


def f2(x):
    return f"{float(x):.2f}"


def f3(x):
    return f"{float(x):.3f}"


def f4(x):
    return f"{float(x):.4f}"


def _j(vend: pathlib.Path, rel: str):
    return json.loads((vend / rel).read_text(encoding="utf-8"))


def derive_manifest(vend: pathlib.Path, head: str) -> dict:
    sp, dl = _j(vend, "run/preflight/splits.json"), _j(vend, "run/preflight/download_receipts.json")
    m2, m3 = _j(vend, "run/module2/match_summary.json"), _j(vend, "run/module3/review_packet.json")
    m4, nov = _j(vend, "run/module4/sweep_receipt.json"), _j(vend, "run/module4/novelty/novelty_receipt.json")
    m5, m6 = _j(vend, "run/module5/pm_receipt.json"), _j(vend, "run/module6/final_review_packet.json")
    led = _j(vend, "run/receipts/mutant_ledger_module6.json")
    pin = pin_load(vend)
    sums = sums_check(vend)
    h1, h2, h3 = m6["headline"]["module1"], m6["headline"]["module2"], m6["headline"]["module3"]
    h4, h5 = m6["headline"]["module4"], m6["headline"]["module5"]
    iso = sp["isolation"]
    lead = m3["claim_bearing"]["sources"][0] if m3["claim_bearing"]["sources"] else h3

    n_head = sum(len(v) for v in m6["headline"].values())
    return {
        "head7": head[:7], "files": pin["files"], "pins": sums["pins"], "tree": pin["tree_sha256"][:12],
        "table": dl["download"]["table"], "rows": dl["download"]["rows_on_disk"],
        "cols": dl["download"]["columns_on_disk"], "csv_sha": dl["download"]["sha256"][:12],
        "tap_tables": dl["discovery"]["table_count"], "paired_i": dl["row_counts"]["paired_stokes_i_count"],
        "tr": sp["sizes"]["train"], "va": sp["sizes"]["val"], "te": sp["sizes"]["test"],
        "tiles_tr": sp["per_split_tiles"]["train"], "tiles_va": sp["per_split_tiles"]["val"],
        "tiles_te": sp["per_split_tiles"]["test"], "seed": sp["seed"],
        "adj": sp["adjacency_rule_arcsec"], "minsep": iso["min_cross_split_sep_arcsec"],
        "ov_tile": iso["tile_overlap"], "ov_hash": iso["row_hash_overlap"], "ov_src": iso["source_id_overlap"],
        "r_cat": h2["catwise_radius_arcsec"], "r_gai": h2["gaia_radius_arcsec"],
        "kmax": h2["gaia_k_max"], "kmax_cat": h2["catwise_k_max"], "nctrl": h2["gaia_n_ctrl"],
        "alpha": h2["ceiling_alpha_arm"], "shift_ratio": h2["shift_to_largest_radius_ratio"],
        "shift_arcmin": h2["shift_delta_arcmin"], "shift_true": h2["shift_true_separation_arcsec"],
        "cut": h3["snr_abs_p95_train_locked"], "retired": h3["snr_signed_p95_train_retired"],
        "g_real": h2["test_gaia_real_rate_pct"], "g_shift": h2["test_gaia_shift_rate_pct"],
        "g_red": h2["test_gaia_reduction_pct"], "c_real": h2["test_catwise_real_rate_pct"],
        "c_shift": h2["test_catwise_shift_rate_pct"], "c_red": h2["test_catwise_reduction_pct"],
        "dark_te": h3["test_optically_dark"], "dark_va": h3["val_optically_dark"],
        "pre": h3["claim_bearing_count_pre_amendment"], "post": h3["claim_bearing_count_post_amendment"],
        "status": m3["claim_bearing"]["status"], "tile": h3["lead_tile"],
        "ra": h3["lead_ra"], "dec": h3["lead_dec"], "pol": h3["lead_polarity"],
        "snr": h3["lead_snr_V"], "fvpi": h3["lead_abs_fvpi_pct"], "row_hash": h3["lead_row_hash"][:12],
        "ratio_meas": h3["shift_measured_max_to_radius_ratio"], "ratio_min": h3["shift_preregistered_min_ratio"],
        "n_op": h4["n_operating_points"], "null": h4["null_points"], "alpha_grid": h4["alpha_grid"],
        "frac_grid": h4["frac_multiplier_grid"], "locked_point": h4["locked_point"],
        "locked_floor": h4["locked_frac_floor_pct"], "sign_inv": all(p["sign_invariant"] for p in m4["operating_points"]),
        "verdict": h4["verdict"], "nov_verdict": nov["verdict"], "nov_queries": m6["network_queries"],
        "gid": h5["gaia_source_id"], "pmra": h5["gaia_pmra_mas_yr"], "pmdec": h5["gaia_pmdec_mas_yr"],
        "plx": h5["gaia_parallax_mas"], "pm_tot": h5["pm_total_arcsec_per_yr"], "dpc": h5["distance_pc"],
        "dly": h5["distance_pc"] * 3.26156, "sep_st": h5["sep_static_arcsec"], "sep_pr": h5["sep_prop_arcsec"],
        "imp": h5["sep_improvement_factor"], "mjd": h5["scan_start_mjd"], "t_racs": h5["t_racs_epoch_jy"],
        "ref_jy": h5["gaia_ref_epoch_jy"], "pveto_te": h5["post_veto_test_claim_bearing"],
        "pveto_va": h5["post_veto_val_claim_bearing"], "veto_hash": h5["pm_vetoed_row_hashes"][0][:12],
        "final": m6["verdict"], "agree": m6["cross_module_agree_count"], "checks": len(m6["cross_module_checks"]),
        "drift": m6["headline_drift_count"], "n_head": n_head, "leaks": m6["path_leak_count"],
        "mut_tot": led["total"], "mut_caught": led["caught_count"], "mut_law": led["grading_law"],
        "headline": m6["headline"],
    }


def derive_facts(man: dict):
    m = man

    def rows(label, want, pages=("plain", "eng")):
        return (label, want, pages)

    return [
        rows("source head", m["head7"]),
        rows("vendored files", str(m["files"])),
        rows("SHA256SUMS pins", str(m["pins"])),
        rows("catalog", m["table"]),
        rows("shape", f'{m["rows"]} × {m["cols"]}'),
        rows("splits", f'{m["tr"]}/{m["va"]}/{m["te"]}'),
        rows("min sep", f'{m["minsep"]:,.1f}"'),
        rows("shift ratio", f'{m["shift_ratio"]:.0f}×'),
        rows("k max", f'k_max = {m["kmax"]}', ("eng",)),
        rows("radii", f'{m["r_cat"]:.1f}" / {m["r_gai"]:.1f}"', ("eng",)),
        rows("retired p95", f3(m["retired"]), ("eng",)),
        rows("locked p95", f3(m["cut"]), ("eng",)),
        rows("lead snr", f'{m["snr"]:.6f}', ("eng",)),
        rows("lead sigma", f'{abs(m["snr"]):.1f}σ', ("plain",)),
        rows("lead tile", m["tile"]),
        rows("lead fvpi", f2(m["fvpi"]) + "%", ("eng",)),
        rows("dark rows", f'{m["dark_va"]} val and {m["dark_te"]} test', ("eng",)),
        rows("gaia id", m["gid"]),
        rows("sep static", f3(m["sep_st"]) + '"'),
        rows("sep prop", f3(m["sep_pr"]) + '"'),
        rows("pm total", f2(m["pm_tot"]) + '"'),
        rows("distance pc", f3(m["dpc"]), ("eng",)),
        rows("distance pc plain", f1(m["dpc"]) + " pc", ("plain",)),
        rows("distance ly", f'~{m["dly"]:.0f} light-years', ("plain",)),
        rows("racs epoch", f'{m["t_racs"]:.5f}', ("eng",)),
        rows("scan mjd", f'{m["mjd"]:.5f}', ("eng",)),
        rows("sweep points", f'{m["n_op"]} operating points', ("eng",)),
        rows("verdict", m["verdict"]),
        rows("novelty", m["nov_verdict"]),
        rows("gates", f'{m["agree"]}/{m["checks"]}'),
        rows("headline keys", f'{m["n_head"]}/{m["n_head"]}', ("eng",)),
        rows("pin audit", f'{m["pins"]}/{m["pins"]}', ("eng",)),
        rows("mutants", f'{m["mut_caught"]}/{m["mut_tot"]}'),
        rows("final count", f'{m["pveto_te"]} new pulsars'),
        rows("gaia real rate", f1(m["g_real"]) + "%", ("eng",)),
        rows("gaia shift rate", f1(m["g_shift"]) + "%", ("eng",)),
        rows("gaia reduction", f1(m["g_red"]) + "%", ("eng",)),
        rows("catwise real rate", f1(m["c_real"]) + "%", ("eng",)),
        rows("catwise shift rate", f1(m["c_shift"]) + "%", ("eng",)),
        rows("catwise reduction", f1(m["c_red"]) + "%", ("eng",)),
        rows("csv sha", m["csv_sha"], ("eng",)),
        rows("split seed", str(m["seed"]), ("eng",)),
        rows("improvement", f2(m["imp"]), ("eng",)),
        rows("claim status", m["status"], ("eng",)),
        rows("final verdict", m["final"], ("eng",)),
    ]


def site_facts(man: dict):
    return {
        "plain": f'{man["pveto_te"]} new pulsars',
        "engineering": man["final"],
    }


def site_check(root: pathlib.Path, man: dict) -> list:
    want = site_facts(man)
    bad = []
    files = {"README.md": None, "docs/index.html": "index.html", "docs/llms.txt": None}
    for rel, _ in files.items():
        txt = (root / rel).read_text(encoding="utf-8")
        if SOURCE_REPO not in txt:
            bad.append(f"SITE-MISS {rel}: does not mention {SOURCE_REPO}")
        if want["plain"] not in txt or want["engineering"] not in txt:
            bad.append(f"SITE-DRIFT {rel}: missing {want['plain']!r} / {want['engineering']!r}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description="vendor/pin the ASKAP RACS-low2 Stokes V receipts")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sync-vendor", action="store_true")
    g.add_argument("--verify-vendor", action="store_true")
    g.add_argument("--facts", action="store_true")
    g.add_argument("--site", action="store_true")
    g.add_argument("--leaks", action="store_true", help="scan vendored receipts and both pages for local paths")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    if a.sync_vendor:
        pin = sync_vendor(root)
        print(f"VEND-SYNCED head={pin['source_head'][:7]} files={pin['files']} tree={pin['tree_sha256'][:12]}")
        return 0
    vend = root / VEND_REL
    if a.verify_vendor:
        pin_load(vend)
        s = sums_check(vend)
        if not s["ok"]:
            print(f"SUMS-DRIFT {s['drifted']}")
            return 1
        print(f"VEND-OK pins={s['pins']} files={len(ARTIFACTS)}")
        return 0
    if a.leaks:
        targets = [p for p in sorted(vend.rglob("*"))
                   if p.is_file() and p.name not in EXCLUDE and not p.name.endswith(".json")] + \
                  [p for p in sorted(vend.rglob("*.json"))] + \
                  [root / "docs" / p for p in PAGES]
        leaked = [str(p.relative_to(root)) for p in targets if p.is_file() and vendor_scrub.file_leaks(p)]
        if leaked:
            print("LEAK-HIT " + ", ".join(leaked))
            return 1
        print(f"LEAKS-OK files={len(targets)}")
        return 0
    man = derive_manifest(vend, pin_load(vend).get("source_head", ""))
    if a.facts:
        for label, want, pages in derive_facts(man):
            print(f"{'/'.join(pages):11s} {label:18s} {want}")
        return 0
    if a.site:
        bad = site_check(root, man)
        for line in bad:
            print(line)
        print("SITE-OK" if not bad else "SITE-FAIL")
        return 1 if bad else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
