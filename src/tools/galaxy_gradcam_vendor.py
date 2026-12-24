#!/usr/bin/env python3
"""galaxy_gradcam_vendor.py - vendored receipts and pinned figure pixels for the Galaxy
Morphology Grad-CAM audit.

The source audit repository is LOCAL-ONLY (no git remote), so this vendored snapshot is
the only copy the published site can grade. Three modes:

  --sync-vendor --source <audit-repo>   stage receipts + served figures, rewrite the pin
  --verify-vendor                       re-derive every stored digest from vendored bytes
  --check                               prove the served PNGs are the receipted pixels

verify-vendor exits nonzero on any finding: PIN-MISMATCH (a vendored receipt left its
pinned digest), PIN-STALE (the snapshot tree digest no longer matches pin.json),
SUMS-CROSS (SHA256SUMS contradicts the G4 figure receipt), FIG-RECEIPT-CROSS (the
manifest's G4 binding contradicts G4 itself), FIG-STALE-DATA (the manifest's data
digest no longer recomputes from the vendored G2/G3/ingest receipts). check exits
nonzero with FIG-STALE-PIXELS (served bytes off the pinned sample), FIG-MISSING or
FIG-TOO-SMALL (under G4's exclusive byte floor).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import scrub_bytes, scrub_str  # one scrubber, rules shared repo-wide

TOOL = "src/tools/galaxy_gradcam_vendor.py"
REPO = pathlib.Path(__file__).resolve().parents[2]
VEND_REL = "harness/vendor/galaxy_gradcam"
ASSET_DIR = "assets/pilots"
RECEIPTS = ("G0_env.json", "G2_dataset_splits.json", "G3_eval_physics.json", "G4_figures.json")
PREFLIGHT = ("SHA256SUMS", "download_receipts.json")
SPECS = {  # served asset name -> path inside the audit repo
    "fig1_gradcam_morphology_grid.png": "figs/fig1_gradcam_morphology_grid.png",
    "fig2_confusion_calibration.png": "figs/fig2_confusion_calibration.png",
    "fig3_embedding_projection.png": "figs/fig3_embedding_projection.png",
}
MIN_BYTES_EXCLUSIVE = 20_480  # G4's own floor, re-imposed on the served pixels


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def fingerprint(g2: dict, g3: dict, dl: dict) -> str:
    """Content digest over the numerals the pages quote: splits, dedup counts, test
    metrics, per-class F1, rotation invariance, saliency ratio, ingest totals."""
    body = {
        "g2": {
            "n_ingested": g2["n_ingested"],
            "n_usable": g2["n_usable"],
            "excluded_duplicate": g2["checks"]["usable_accounting"]["excluded_duplicate"],
            "excluded_uniform": g2["checks"]["usable_accounting"]["excluded_uniform"],
            "split_sizes": g2["split_sizes"],
            "fractions": g2["fractions"],
            "seed": g2["seed"],
            "inputs_fingerprint": g2["checks"]["inputs_fingerprint"]["recomputed"],
            "strat_tolerance": g2["checks"]["stratification"]["tolerance"],
            "strat_max_deviation": g2["checks"]["stratification"]["recomputed_max_deviation"],
        },
        "g3": {
            "accuracy": g3["test"]["accuracy"],
            "macro_f1": g3["test"]["macro_f1"],
            "n": g3["test"]["n"],
            "per_class_f1": g3["test"]["per_class_f1"],
            "rotation90": g3["rotation90"],
            "saliency": g3["saliency"],
            "arch": g3["model"]["arch"],
            "sha256": g3["model"]["sha256"],
        },
        "ingest": {
            "bytes": dl["totals"]["bytes"],
            "files": dl["totals"]["files"],
            "revision": dl["source"]["revision"],
            "total_images": dl["source"]["total_images"],
            "declared_rows": dl["source"]["declared_rows"],
            "credentials_used": dl["policy"]["credentials_used"],
        },
    }
    return hashlib.sha256(canon(body).encode("utf-8")).hexdigest()


def tree_digest(vend: pathlib.Path) -> str:
    """Digest over every vendored file except the pin itself (a pin cannot contain
    its own digest)."""
    files = {
        str(p.relative_to(vend)): sha(p)
        for p in sorted(vend.rglob("*"))
        if p.is_file() and p.relative_to(vend).as_posix() != "pin.json"
    }
    return hashlib.sha256(canon(files).encode("utf-8")).hexdigest()


def readsums(p: pathlib.Path) -> dict:
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, _, rel = line.partition(" ")
            out[rel.strip().lstrip("*")] = digest
    return out


def token(t: str, detail: str) -> int:
    print(f"{t}: {detail}")
    return 1


def refuse(detail: str) -> int:
    print(f"SYNC-REFUSED: {detail}")
    return 2


def sync_vendor(source: pathlib.Path, root: pathlib.Path) -> int:
    """Stage receipts and figures out of an honest source tree; refuse an inconsistent one."""
    for rel in [f"run/receipts/{n}" for n in RECEIPTS] + [f"run/preflight/{n}" for n in PREFLIGHT] + list(SPECS.values()):
        if not (source / rel).is_file():
            return refuse(f"source lacks {rel}")
    g2 = json.loads((source / "run/receipts/G2_dataset_splits.json").read_text(encoding="utf-8"))
    g3 = json.loads((source / "run/receipts/G3_eval_physics.json").read_text(encoding="utf-8"))
    g4 = json.loads((source / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    dl = json.loads((source / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    for name, rec in (("G2", g2), ("G3", g3), ("G4", g4)):
        if not rec.get("ok"):
            return refuse(f"source {name} receipt is not ok")
    if not dl["totals"]["all_sha256_match"] or not dl["totals"]["under_budget"]:
        return refuse("ingest totals are not fully verified or over budget")
    sums = readsums(source / "run/preflight/SHA256SUMS")
    for name, spec in SPECS.items():
        got = sha(source / spec)
        if got != g4["files"][name]["sha256"]:
            return refuse(f"figure {name} left its G4 digest")
        if sums.get(spec) != got:
            return refuse(f"figure {name} left its SHA256SUMS pin")
        if (source / spec).stat().st_size <= MIN_BYTES_EXCLUSIVE:
            return refuse(f"figure {name} under G4 byte floor")
    vend = root / VEND_REL
    (vend / "run/receipts").mkdir(parents=True, exist_ok=True)
    (vend / "run/preflight").mkdir(parents=True, exist_ok=True)
    for rel in [f"run/receipts/{n}" for n in RECEIPTS] + [f"run/preflight/{n}" for n in PREFLIGHT]:
        clean, _changed = scrub_bytes((source / rel).read_bytes())  # (bytes, changed_lines)
        if rel.endswith(".json"):
            json.loads(clean.decode("utf-8"))  # a scrub that breaks JSON must stop the sync
        (vend / rel).write_bytes(clean)
    (root / "docs" / ASSET_DIR).mkdir(parents=True, exist_ok=True)
    for name, spec in SPECS.items():
        raw = (source / spec).read_bytes()  # pixels are pinned byte-for-byte: never scrubbed
        # a PNG text chunk can carry a host path the text scanner skips; the central scrub
        # rules run over latin-1-decoded pixels so binary is graded by the same rule set,
        # and a leaky figure is fixed upstream, never rewritten here (the pin demands identity)
        if any(scrub_str(ln) != ln for ln in raw.decode("latin-1").split("\n")):
            return refuse(f"figure {name} carries a personal path in its bytes")
        (root / "docs" / ASSET_DIR / name).write_bytes(raw)
        if sha(root / "docs" / ASSET_DIR / name) != g4["files"][name]["sha256"]:
            return refuse(f"figure {name} changed while staging")
    head = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                          capture_output=True, text=True)
    manifest = {
        "schema": "gmgca/fig-manifest-v1",
        "tool": TOOL,
        "data_sha256": fingerprint(g2, g3, dl),
        "files": {f"{ASSET_DIR}/{name}": sha_bytes((root / "docs" / ASSET_DIR / name).read_bytes())
                  for name in SPECS},
        "g4_binding": {f"{ASSET_DIR}/{name}": g4["files"][name]["sha256"] for name in SPECS},
        "receipt": "run/receipts/G4_figures.json",
    }
    (vend / "fig_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                            encoding="utf-8")
    pin = {
        "schema": "gmgca/pin-v1",
        "tool": TOOL,
        "source_note": "local-only audit repository; no git remote, no public repository URL",
        "source_head": head.stdout.strip() if head.returncode == 0 else "unavailable",
        "files": {
            rel: sha(vend / rel)
            for rel in [f"run/receipts/{n}" for n in RECEIPTS] + [f"run/preflight/{n}" for n in PREFLIGHT]
        },
        "tree_digest": None,
    }
    pin["tree_digest"] = tree_digest(vend)
    (vend / "pin.json").write_text(json.dumps(pin, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"SYNC-OK files={len(pin['files'])} figures={len(SPECS)}")
    return 0


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def verify_vendor(root: pathlib.Path, quiet: bool = False) -> int:
    """Re-derive every stored digest from the vendored bytes; any mismatch is a finding."""
    vend = root / VEND_REL
    try:
        pin = json.loads((vend / "pin.json").read_text(encoding="utf-8"))
        man = json.loads((vend / "fig_manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return token("VEND-MISSING", f"vendored snapshot unreadable: {exc}")
    findings = []
    for rel, want in pin["files"].items():
        p = vend / rel
        if not p.is_file():
            findings.append(("PIN-MISMATCH", f"{rel} missing from the snapshot"))
            continue
        got = sha(p)
        if got != want:
            findings.append(("PIN-MISMATCH", f"{rel} digest {got[:12]}... left its pin {want[:12]}..."))
    if tree_digest(vend) != pin["tree_digest"]:
        findings.append(("PIN-STALE", "snapshot tree digest no longer matches pin.json"))
    g4 = json.loads((vend / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    sums = readsums(vend / "run/preflight/SHA256SUMS")
    for name in SPECS:
        if sums.get(SPECS[name]) != g4["files"][name]["sha256"]:
            findings.append(("SUMS-CROSS", f"SHA256SUMS contradicts the G4 pin for {name}"))
        rel = f"{ASSET_DIR}/{name}"
        if man["g4_binding"].get(rel) != g4["files"][name]["sha256"]:
            findings.append(("FIG-RECEIPT-CROSS", f"manifest G4 binding contradicts G4 for {name}"))
    g2 = json.loads((vend / "run/receipts/G2_dataset_splits.json").read_text(encoding="utf-8"))
    g3 = json.loads((vend / "run/receipts/G3_eval_physics.json").read_text(encoding="utf-8"))
    dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    if man["data_sha256"] != fingerprint(g2, g3, dl):
        findings.append(("FIG-STALE-DATA", "figure manifest pinned to different receipt values"))
    if findings:  # every finding prints, not just the first: a mutant that breaks two
        return max(token(t_, d_) for t_, d_ in findings) + 0  # bindings must still name the rest
    if not quiet:
        print(f"VERIFY-OK receipts={len(pin['files'])}")
    return 0


def check(root: pathlib.Path) -> int:
    """Prove the served pixels are the pixels the audit receipted."""
    vend = root / VEND_REL
    try:
        man = json.loads((vend / "fig_manifest.json").read_text(encoding="utf-8"))
        g4 = json.loads((vend / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return token("VEND-MISSING", f"vendored snapshot unreadable: {exc}")
    for name in SPECS:
        rel = f"{ASSET_DIR}/{name}"
        p = root / "docs" / rel
        if not p.is_file():
            return token("FIG-MISSING", f"served figure absent: {rel}")
        got = sha(p)
        if got != man["files"][rel] or got != g4["files"][name]["sha256"]:
            return token("FIG-STALE-PIXELS", f"{rel} bytes left the pinned sample")
        if p.stat().st_size <= MIN_BYTES_EXCLUSIVE:
            return token("FIG-TOO-SMALL", f"{rel} under G4's exclusive byte floor")
    print(f"CHECK-OK figures={len(SPECS)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog=TOOL, description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sync-vendor", action="store_true")
    mode.add_argument("--verify-vendor", action="store_true")
    mode.add_argument("--check", action="store_true")
    ap.add_argument("--source", type=pathlib.Path, default=pathlib.Path.home() / "Projects/galaxy-morphology-gradcam-audit")
    ap.add_argument("--root", type=pathlib.Path, default=REPO)
    a = ap.parse_args()
    if a.sync_vendor:
        return sync_vendor(a.source.expanduser(), a.root.expanduser())
    if a.verify_vendor:
        return verify_vendor(a.root.expanduser())
    return check(a.root.expanduser())


if __name__ == "__main__":
    sys.exit(main())
