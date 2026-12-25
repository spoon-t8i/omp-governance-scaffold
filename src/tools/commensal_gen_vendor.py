#!/usr/bin/env python3
"""commensal_gen_vendor.py - vendored unseen-band generalization receipts for the commensal RFI audit.

Module 4A+4B ran the frozen TRAPPIST-1 S-band ranker contract (dev head abfa555, digest
4189d372...) against Barnard's Star field 7.5 GHz blc04 recordings that the contract never saw.
The published pages quote numerals out of those receipts, so the receipts are vendored here and
pinned: pin.json freezes every vendored byte plus the source tree digest, and
contract_manifest.json cross-binds the frozen contract to the receipts that executed it, so a
stale snapshot, a re-labelled contract or a page that drifted all fail a check instead of
agreeing quietly. The manifest is derived at sync time and deliberately left out of pin.json and
the tree digest, so manifest tampering trips CONTRACT-CROSS rather than PIN-MISMATCH.

Leak scanning is delegated to the repo's one scrubber (vendor_scrub), never restated here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import file_leaks, scrub_bytes  # noqa: E402  the repo's one scrubber

TOOL = "src/tools/commensal_gen_vendor.py"
VEND_REL = "harness/vendor/commensal_gen"
RECEIPTS = ("G0_env.json", "G2_preflight_pointings.json", "G3_evaluation.json")
PREFLIGHT = ("SHA256SUMS", "download_receipts.json", "frozen_contract.json")
DOCS_TXT = ("PREREGISTRATION.md", "perm-record.md")
PIN = "pin.json"
MANIFEST = "contract_manifest.json"
EXCLUDE = {PIN, MANIFEST}  # derived sidecars: excluded from pin.json and the tree digest
# SHA256SUMS cannot pin its own bytes, and the closeout record was written after the audit
# pinned its tree; both are still frozen in pin.json, just not cross-graded against the sums.
OUTSIDE_SUMS = {"perm-record.md", "run/preflight/SHA256SUMS"}
ENG_PAGE = "engineering/commensal-pointing-rfi-generalization.md"
PLAIN_PAGE = "plain-english/commensal-pointing-rfi-generalization.md"
PAGES = (ENG_PAGE, PLAIN_PAGE)
SOURCE_HEAD_LEN = 7
MIN_HTML_BYTES = 0  # no served figures: this audit is receipt-and-table driven


def sha(target) -> str:
    return hashlib.sha256(pathlib.Path(target).read_bytes()).hexdigest()


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def contract_body_digest(contract: dict) -> str:
    """The audit's own digest rule: canonical JSON of the contract minus its digest field."""
    body = {k: v for k, v in contract.items() if k != "contract_digest"}
    return hashlib.sha256(canon(body).encode("utf-8")).hexdigest()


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


def vend_files(vend: pathlib.Path) -> list:
    """Every staged artifact, as (vendored relpath, source relpath)."""
    out = [(f"run/receipts/{n}", f"run/receipts/{n}") for n in RECEIPTS]
    out += [(f"run/preflight/{n}", f"run/preflight/{n}") for n in PREFLIGHT]
    out += [(n, n) for n in DOCS_TXT]
    return out


def leak_hits(path: pathlib.Path) -> int:
    """Personal bytes surviving in one staged artifact, by the central scrubber's rules."""
    raw = path.read_bytes()
    if scrub_bytes(raw)[1]:
        return 1
    return file_leaks(path) if path.suffix not in (".json", "") else 0


# --------------------------------------------------------------------- sync
def build_manifest(vend: pathlib.Path) -> dict:
    """Derive the contract cross-binding from the staged bytes; never hand-written."""
    fc = json.loads((vend / "run/preflight/frozen_contract.json").read_text(encoding="utf-8"))
    g0 = json.loads((vend / "run/receipts/G0_env.json").read_text(encoding="utf-8"))
    g2 = json.loads((vend / "run/receipts/G2_preflight_pointings.json").read_text(encoding="utf-8"))
    g3 = json.loads((vend / "run/receipts/G3_evaluation.json").read_text(encoding="utf-8"))
    dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    return {
        "audit": "commensal-pointing-rfi-generalization",
        "contract_digest": fc["contract_digest"],
        "contract_body_digest": contract_body_digest(fc),
        "contract_schema": fc["schema"],
        "dev_source_repo": fc["source_repo"],
        "dev_source_head": fc["source_repo_head"],
        "dev_pinned_files": len(fc["digests"]),
        "g2_contract_digest": g2["contract_digest"],
        "g3_contract_digest": g3["contract_digest"],
        "g3_outcome_class": g3["outcome"]["class"],
        "g0_status": g0["status"],
        "g2_status": g2["status"],
        "g3_status": g3["status"],
        "download_total_bytes": dl["total_bytes"],
        "download_files": len(dl["files"]),
        "dev_overlap": dict(dl["dev_overlap"]),
        "prereg_sha256": sha(vend / "PREREGISTRATION.md"),
        "perm_record_sha256": sha(vend / "perm-record.md"),
    }


def sync_vendor(source: pathlib.Path, root: pathlib.Path) -> int:
    """Stage receipts out of an honest source tree; refuse an inconsistent one."""
    vend = root / VEND_REL
    missing = [str(source / s) for _, s in vend_files(vend) if not (source / s).is_file()]
    if missing:
        return _fail("SOURCE-MISSING", "; ".join(missing[:4]))
    sums = sums_lines((source / "run/preflight/SHA256SUMS").read_text(encoding="utf-8"))
    viol = [f"HOME-LEAK: {s}" for _, s in vend_files(vend) if leak_hits(source / s)]
    if viol:
        return _fail("HOME-LEAK", "; ".join(viol))
    unpinned = [s for _, s in vend_files(vend) if s not in OUTSIDE_SUMS and sums.get(s) != sha(source / s)]
    if unpinned:
        return _fail("SOURCE-SUMS", "source artifacts off the audit's own SHA256SUMS: " + "; ".join(unpinned))
    vend.mkdir(parents=True, exist_ok=True)
    for rel, src_rel in vend_files(vend):
        dst = vend / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        data, _ = scrub_bytes((source / src_rel).read_bytes())
        dst.write_bytes(data)
    files = {rel: sha(vend / rel) for rel, _ in vend_files(vend)}
    pin = {
        "tool": TOOL,
        "source_repo": "commensal-pointing-rfi-generalization",
        "source_head": _git_head(source),
        "tree_digest": tree_digest(vend),
        "files": files,
    }
    (vend / PIN).write_text(json.dumps(pin, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    man = build_manifest(vend)
    (vend / MANIFEST).write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"SYNC-OK files={len(files)} tree={pin['tree_digest'][:16]} head={pin['source_head'][:SOURCE_HEAD_LEN]}")
    return 0


def _git_head(source: pathlib.Path) -> str:
    """Resolve the source repo's HEAD without shelling out; refs and packed-refs both count."""
    head = (source / ".git/HEAD").read_text(encoding="utf-8").strip()
    m = re.match(r"^ref:\s+(\S+)$", head)
    if not m:
        return head
    ref = m.group(1)
    loose = source / ".git" / ref
    if loose.is_file():
        return loose.read_text(encoding="utf-8").strip()
    for line in (source / ".git/packed-refs").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == ref:
            return parts[0]
    return ""


# --------------------------------------------------------------------- verify
def verify_vendor(root: pathlib.Path) -> int:
    """Grade the vendored snapshot against its pins and the audit's cross-receipts."""
    vend = root / VEND_REL
    pin_p, man_p = vend / PIN, vend / MANIFEST
    if not pin_p.is_file() or not man_p.is_file():
        return _fail("VENDOR-MISSING", f"run --sync-vendor first ({pin_p})")
    pin = json.loads(pin_p.read_text(encoding="utf-8"))
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if not re.match(r"^[0-9a-f]{40}$", str(pin.get("source_head", ""))):
        return _fail("PIN-FORMAT", f"pin source_head {pin.get('source_head')!r} is not a commit sha")
    for rel, want in pin["files"].items():
        f = vend / rel
        if not f.is_file():
            return _fail("PIN-MISMATCH", f"{rel}: vendored copy is missing")
        if sha(f) != want:
            return _fail("PIN-MISMATCH", f"{rel}: vendored bytes left their pin")
    extra = [str(p.relative_to(vend)) for p in sorted(vend.rglob("*"))
             if p.is_file() and p.relative_to(vend).as_posix() not in EXCLUDE
             and p.relative_to(vend).as_posix() not in pin["files"]]
    if extra:
        return _fail("PIN-STALE", "unpinned bytes under the vendored tree: " + ", ".join(extra))
    if tree_digest(vend) != pin["tree_digest"]:
        return _fail("PIN-MISMATCH", "vendored tree digest left its pin")
    leaks = [rel for rel, _ in vend_files(vend) if leak_hits(vend / rel)]
    if leaks:
        return _fail("HOME-LEAK", "vendored artifacts carrying personal bytes: " + ", ".join(leaks))
    sums = sums_lines((vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8"))
    off_sums = [s for _, s in vend_files(vend)
                if s not in OUTSIDE_SUMS and sums.get(s) != sha(vend / s)]
    if off_sums:
        return _fail("SUMS-CROSS", "vendored copy off the audit's SHA256SUMS line: " + "; ".join(off_sums))
    g0 = json.loads((vend / "run/receipts/G0_env.json").read_text(encoding="utf-8"))
    g2 = json.loads((vend / "run/receipts/G2_preflight_pointings.json").read_text(encoding="utf-8"))
    g3 = json.loads((vend / "run/receipts/G3_evaluation.json").read_text(encoding="utf-8"))
    dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    not_pass = [r["gate"] for r in (g0, g2, g3) if r["status"] != "pass"]
    not_ok = [f"{r['gate']}:{c['name']}" for r in (g2, g3) for c in r["checks"] if not c["ok"]]
    if not_pass or not_ok:
        return _fail("RECEIPT-STATUS", "; ".join((not_pass + not_ok)[:4]))
    if g2["n_scans"] != len(g2["scans"]) or g2["n_distinct_pointings"] != len(g2["pointings"]):
        return _fail("G2-CROSS", "G2 counts disagree with its own scan/pointing lists")
    seps = list(g2["pairwise_pointing_separations_deg"].values())
    if (min(seps), max(seps)) != (g2["min_pairwise_sep_deg"], g2["max_pairwise_sep_deg"]):
        return _fail("G2-CROSS", "G2 separation extremes disagree with its own pairwise map")
    if g3["dataset"]["n_scans"] != g2["n_scans"] or g3["dataset"]["n_pointings"] != g2["n_distinct_pointings"]:
        return _fail("G2-CROSS", "G3 dataset disagrees with the G2 preflight pointings")
    if len(dl["files"]) != g2["n_scans"]:
        return _fail("G2-CROSS", "download receipts name a different number of scans")
    bands = {(round(s["band_lo_MHz"], 2), round(s["band_hi_MHz"], 2)) for s in g2["scans"]}
    if any(lo >= hi for lo, hi in bands) or len({s["filename"] for s in dl["files"]}) != len(dl["files"]):
        return _fail("G2-CROSS", "a scan band is inverted or a download filename repeats")
    if sum(int(f["bytes"]) for f in dl["files"]) != dl["total_bytes"]:
        return _fail("DOWNLOAD-CROSS", "download total_bytes is not the sum of its files")
    dl_off = [f["filename"] for f in dl["files"]
              if int(f["bytes"]) <= 0 or f["http_status"] != 200
              or f["sha256"] != sums.get(f"data/bl_unseen/{f['filename']}")]
    if dl_off:
        return _fail("DOWNLOAD-CROSS", "endpoint receipt off SHA256SUMS or off HTTP 200: " + ", ".join(dl_off[:3]))
    if any(v != 0 for v in dl["dev_overlap"].values()):
        return _fail("DOWNLOAD-CROSS", "the unseen slice overlaps the dev corpus")
    print(f"VERIFY-OK files={len(pin['files'])} receipts={len(RECEIPTS)} pins={len(sums)} "
          f"downloads={len(dl['files'])} head={pin['source_head'][:SOURCE_HEAD_LEN]}")
    return 0


# --------------------------------------------------------------------- contract cross-binding
def check(root: pathlib.Path) -> int:
    """Grade the served snapshot's contract binding: every manifest claim re-derived from bytes."""
    vend = root / VEND_REL
    man_p = vend / MANIFEST
    if not man_p.is_file():
        return _fail("VENDOR-MISSING", f"run --sync-vendor first ({man_p})")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    want_keys = set(build_manifest(vend)) if (vend / PIN).is_file() else set()
    missing = sorted(want_keys - set(man))
    if missing:
        return _fail("CONTRACT-FORMAT", "manifest fields missing: " + ", ".join(missing))
    fc = json.loads((vend / "run/preflight/frozen_contract.json").read_text(encoding="utf-8"))
    g3 = json.loads((vend / "run/receipts/G3_evaluation.json").read_text(encoding="utf-8"))
    dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    if contract_body_digest(fc) != fc["contract_digest"]:
        return _fail("CONTRACT-DIGEST", "frozen_contract.json body no longer hashes to its own digest")
    if man["contract_body_digest"] != contract_body_digest(fc):
        return _fail("CONTRACT-CROSS", "manifest contract_body_digest is off the contract bytes")
    if man["contract_digest"] != fc["contract_digest"]:
        return _fail("CONTRACT-CROSS", "manifest digest is not the digest the contract carries")
    if not (man["contract_digest"] == g3["contract_digest"] == man["g3_contract_digest"]):
        return _fail("CONTRACT-CROSS", "G3 executed a different contract than the manifest binds")
    if man["dev_source_head"] != fc["source_repo_head"] or man["dev_source_repo"] != fc["source_repo"]:
        return _fail("CONTRACT-CROSS", "manifest dev provenance is off the contract's own provenance")
    if man["dev_pinned_files"] != len(fc["digests"]):
        return _fail("CONTRACT-CROSS", "manifest dev pin count disagrees with the contract digests")
    if man["g3_outcome_class"] != g3["outcome"]["class"]:
        return _fail("CONTRACT-CROSS", "manifest outcome class is not the class G3 recorded")
    if int(man["download_total_bytes"]) != int(dl["total_bytes"]) or int(man["download_files"]) != len(dl["files"]):
        return _fail("CONTRACT-CROSS", "manifest download binding is off the endpoint receipts")
    if dict(man["dev_overlap"]) != dict(dl["dev_overlap"]):
        return _fail("CONTRACT-CROSS", "manifest overlap binding is off the download overlap audit")
    if sha(vend / "PREREGISTRATION.md") != man["prereg_sha256"]:
        return _fail("PREREG-DRIFT", "vendored PREREGISTRATION.md left the manifest pin")
    if sha(vend / "perm-record.md") != man["perm_record_sha256"]:
        return _fail("PREREG-DRIFT", "vendored perm-record.md left the manifest pin")
    prereg = (vend / "PREREGISTRATION.md").read_text(encoding="utf-8")
    perm = (vend / "perm-record.md").read_text(encoding="utf-8")
    need = {
        "M3 pointing-erase row": (prereg, r"persistent rejection 1\.000 -> ([0-9.]+)"),
        "M4 persistent boost row": (prereg, r"M4 x(\d+) persistent boost"),
        "M5 eval-time drift row": (prereg, r"M5 frozen-threshold \+(\S+) and"),
        "byte-identical determinism claim": (prereg, r"byte-identical receipts"),
        "LC zero-leak row": (prereg, r"Gates: G0-G3, LC rc=0"),
        "M1 pin-tamper row": (perm, r"M1 (1-byte pin tamper)"),
        "M2 contract-drift row": (perm, r"M2 (contract weight/threshold \+\S+)"),
        "M3 closeout row": (perm, r"PA rejection 1\.000 -> ([0-9.]+)"),
        "M4 closeout row": (perm, r"AUC\(loc>pers\) ([0-9.]+ -> [0-9.]+)"),
        "M6 contamination row": (perm, r"`injection_contamination` \((\d+) rows\)"),
    }
    lost = [label for label, (text, rx) in need.items() if not re.search(rx, text)]
    if lost:
        return _fail("PREREG-FORMAT", "pinned governance text no longer carries: " + "; ".join(lost))
    print(f"CHECK-OK contract={man['contract_digest'][:12]} dev_head={man['dev_source_head'][:SOURCE_HEAD_LEN]} "
          f"pins={man['dev_pinned_files']} outcome={man['g3_outcome_class']} prereg=pinned")
    return 0


# --------------------------------------------------------------------- fact binding
def _fmt(v: float, nd: int) -> str:
    return f"{v:.{nd}f}"


def derive_facts(vend: pathlib.Path) -> dict:
    """Every numeral the two served pages quote, re-derived from the vendored bytes."""
    def get(rel):
        return json.loads((vend / rel).read_text(encoding="utf-8"))
    g0, g2, g3 = get("run/receipts/G0_env.json"), get("run/receipts/G2_preflight_pointings.json"), get("run/receipts/G3_evaluation.json")
    dl, fc = get("run/preflight/download_receipts.json"), get("run/preflight/frozen_contract.json")
    pin, man = get(PIN), get(MANIFEST)
    sums = sums_lines((vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8"))
    prereg = (vend / "PREREGISTRATION.md").read_text(encoding="utf-8")
    perm = (vend / "perm-record.md").read_text(encoding="utf-8")
    m, snr, pa = g3["metrics"], g3["metrics"]["snr_only"], g3["metrics"]["pointing_aware"]
    ci = g3["bootstrap_ci"]
    lo_pa, hi_pa = ci["recall_localized_pointing_aware"]["lo"], ci["recall_localized_pointing_aware"]["hi"]
    frozen, inj = g3["frozen"], g3["injections"]
    clusters = g3["metrics"]["clusters_test"] if "clusters_test" in g3["metrics"] else g3["clusters_test"]
    splits = g3["dataset"]["splits"]
    bins_used = sorted(set(g3["dataset"]["bins_per_scan_used"].values()))
    seps = sorted(g2["pairwise_pointing_separations_deg"].items())
    band_lo, band_hi = min(s["band_lo_MHz"] for s in g2["scans"]), max(s["band_hi_MHz"] for s in g2["scans"])
    dev_lo, dev_hi = fc["dev_band_MHz"]["lo"], fc["dev_band_MHz"]["hi"]
    dev_head = fc["source_repo_head"]
    targets = sorted({re.sub(r"^blc04_guppi_\d+_\d+_|\.gpuspec.*$", "", f["filename"]) for f in dl["files"]})
    m3 = re.search(r"PA rejection 1\.000 -> ([0-9.]+)", perm)
    m4 = re.search(r"AUC\(loc>pers\) ([0-9.]+ -> [0-9.]+)", perm)
    m4x = re.search(r"M4 x(\d+) persistent boost", prereg)
    m5 = re.search(r"M5 frozen-threshold \+(\S+) and", prereg)
    m6 = re.search(r"`injection_contamination` \((\d+) rows\)", perm)
    m1 = re.search(r"M1 (1-byte pin tamper)", perm)
    m2 = re.search(r"M2 (contract weight/threshold \+\S+)", perm)
    for tag, hit in (("M3", m3), ("M4", m4), ("M4x", m4x), ("M5", m5), ("M6", m6), ("M1", m1), ("M2", m2)):
        if hit is None:
            raise KeyError(f"vendored governance text lost the {tag} mutant row")
    eng = [
        f"{_fmt(pa['recall_localized'], 3)}", f"{_fmt(lo_pa, 3)}", f"{_fmt(hi_pa, 3)}",
        f"{_fmt(snr['recall_localized'], 3)}", f"{_fmt(pa['rejection_persistent'], 3)}",
        f"{_fmt(snr['auc_localized_vs_persistent'], 3)}", f"{_fmt(pa['auc_localized_vs_persistent'], 3)}",
        f"{_fmt(g3['dev_comparison']['recall_localized_pointing_aware'], 2)}",
        g3["outcome"]["class"], f"seed {inj['seed']}", f"{inj['delivered_per_class']} carriers per class",
        f"{inj['delivered_per_class'] * 2} injected carriers", f"background clusters: {clusters['background']}",
        f"localized clusters: {clusters['localized']}", f"persistent clusters: {clusters['persistent']}",
        f"test {splits['test']} / train {splits['train']} / val {splits['val']}",
        f"quiet channels: {g3['dataset']['quiet_channels']}",
        f"{'/'.join(str(b) for b in bins_used)} bins per scan",
        f"threshold_pointing_aware {frozen['threshold_pointing_aware']}",
        f"threshold_snr_only {frozen['threshold_snr_only']}",
        f"hit SNR {frozen['hit_snr']}", f"frequency tolerance {frozen['channel_tol']} channels",
        f"{g3['dataset']['nchans']} channels", f"{ci['bootstrap']['n_resamples']:,} resamples",
        f"{len(g3['checks'])} G3 checks", f"{len(g2['checks'])} G2 checks",
        f"{g2['n_scans']} scans", f"{g2['n_distinct_pointings']} pointings",
        f"{_fmt(g2['min_pairwise_sep_deg'], 4)}", f"{_fmt(g2['max_pairwise_sep_deg'], 4)}",
        *[f"{name} {_fmt(v, 4)}" for name, v in seps],
        f"{_fmt(band_lo, 2)}", f"{_fmt(band_hi, 2)}",
        f"min_sep_deg {g2['frozen_min_sep_deg']}",
        f"{dl['total_bytes']:,}", f"{dl['total_bytes'] // 2**20} MiB", f"{dl['budget_limit_bytes']:,}",
        f"{len(dl['files'])}/{len(dl['files'])} HTTP {dl['files'][0]['http_status']}",
        f"{dl['dev_overlap']['filenames']} / {dl['dev_overlap']['sha256']} / {dl['dev_overlap']['urls']}",
        *[f"{t} " for t in targets],
        dev_head, dev_head[:SOURCE_HEAD_LEN], fc["contract_digest"],
        f"{len(fc['digests'])} pinned dev files", f"{_fmt(dev_lo, 2)}", f"{_fmt(dev_hi, 2)}",
        fc["source_repo"], fc["schema"],
        f"{len(sums)}/{len(sums)} SHA-256 pins",
        f"python {g0['python']}", f"numpy {g0['modules']['numpy']}", f"scipy {g0['modules']['scipy']}",
        f"astropy {g0['modules']['astropy']}", f"CUDA_VISIBLE_DEVICES = {g0['cuda_visible_devices']}",
        pin["source_head"][:SOURCE_HEAD_LEN], pin["tree_digest"][:16], man["contract_body_digest"][:16],
        "Gates: G0-G3, LC rc=0", "1.000 -> " + m3.group(1), f"x{m4x.group(1)}", m4.group(1),
        f"+{m5.group(1)}", f"{m6.group(1)} rows", "injection_contamination",
        m1.group(1), m2.group(1), "float32",
    ]
    plain = [
        f"{pa['recall_localized'] * 100:.1f}%", f"{lo_pa * 100:.1f}%", f"{hi_pa * 100:.1f}%",
        f"{snr['recall_localized'] * 100:.1f}%", f"{pa['rejection_persistent'] * 100:.0f}%",
        f"{_fmt(snr['auc_localized_vs_persistent'], 3)}", f"{_fmt(pa['auc_localized_vs_persistent'], 3)}",
        f"{g2['n_scans']} scans", f"{g2['n_distinct_pointings']} pointings",
        f"{dl['total_bytes'] // 2**20} MiB", f"{dl['total_bytes']:,}",
        f"{clusters['background']} observed background RFI clusters",
        f"{clusters['localized']} localized", f"{clusters['persistent']} persistent",
        f"{ci['bootstrap']['n_resamples']:,}", f"{_fmt(band_lo / 1000, 1)}", f"{_fmt(band_hi / 1000, 1)}",
        f"{_fmt(g2['min_pairwise_sep_deg'], 4)}", f"{_fmt(g2['max_pairwise_sep_deg'], 4)}",
        pin["source_head"][:SOURCE_HEAD_LEN], dev_head[:SOURCE_HEAD_LEN], fc["contract_digest"][:7],
        "1.000 -> " + m3.group(1), f"x{m4x.group(1)}", f"{len(sums)}/{len(sums)}",
    ]
    return {ENG_PAGE: sorted(set(eng) - {""}), PLAIN_PAGE: sorted(set(plain) - {""})}


def facts(root: pathlib.Path) -> int:
    """Fail if a served page quotes a numeral the vendored receipts no longer yield."""
    vend = root / VEND_REL
    if not (vend / PIN).is_file():
        return _fail("VENDOR-MISSING", f"run --sync-vendor first ({vend / PIN})")
    try:
        need = derive_facts(vend)
    except (KeyError, AttributeError, TypeError) as exc:
        return _fail("FACT-SCHEMA", f"vendored receipts changed shape: {exc!r}")
    bad = []
    for rel, tokens in need.items():
        page = root / "docs" / rel
        if not page.is_file():
            bad.append(f"{rel}: page is not served")
            continue
        txt = page.read_text(encoding="utf-8")
        bad += [f"{rel}: {t.strip()}" for t in tokens if t not in txt]
    if bad:
        print("FACT-DRIFT " + "; ".join(bad[:8]))
        return 1
    total = sum(len(v) for v in need.values())
    print(f"FACT-OK pages={len(need)} facts={total}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog=TOOL)
    ap.add_argument("--source", help="audit repository holding run/receipts and run/preflight")
    ap.add_argument("--root", default=".", help="pages repository root (default: cwd)")
    ap.add_argument("--sync-vendor", action="store_true")
    ap.add_argument("--verify-vendor", action="store_true")
    ap.add_argument("--check", action="store_true", help="re-derive the contract cross-binding from bytes")
    ap.add_argument("--facts", action="store_true", help="re-derive every numeral the pages quote")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    if a.sync_vendor:
        if not a.source:
            print(f"{TOOL}: sync-vendor needs --source SRC")
            return 2
        return sync_vendor(pathlib.Path(a.source).resolve(), root)
    if a.verify_vendor:
        return verify_vendor(root)
    if a.check:
        return check(root)
    if a.facts:
        return facts(root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
