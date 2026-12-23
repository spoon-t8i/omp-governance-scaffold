#!/usr/bin/env python3
"""milkyway_21cm_vendor.py - vendored receipts and pinned figure pixels for the Milky Way 21 cm audit.

Why this exists: the published pages (`docs/plain-english/milkyway-21cm.md`,
`docs/engineering/milkyway-21cm.md`) quote rotation-curve numerals and serve three PNGs that
were rendered in a different repository. A page that quotes `232.9 km/s` with nothing on disk
to derive it from cannot be checked once that repo is gone, so the receipts the numerals came
from are vendored here and three digests bind the served pixels to them:

* `run/receipts/G2_schema.json`, `G3_rotation_curve.json`, `G4_figures.json`,
  `run/preflight/SHA256SUMS` and `run/preflight/download_receipts.json` are copied verbatim
  (host paths scrubbed when `src/tools/vendor_scrub.py` is reachable) into
  `harness/vendor/milkyway_21cm/`;
* `download_receipts.json` carries the endpoints, HTTP statuses and byte sizes, so it is
  vendored too: every entry's bytes and SHA-256 must agree with the `SHA256SUMS` line for the
  same product (`DOWNLOAD-CROSS`). The `297.2 MiB` the pages print is then arithmetic over
  vendored bytes, not prose.
* `pin.json` pins each vendored file's SHA-256 plus a tree digest over `run/`, so a vendored
  byte nobody re-pinned is a finding (`PIN-STALE`);
* `fig_manifest.json` pins the SHA-256 of the three served PNGs twice over - once from the
  bytes actually on disk in `docs/assets/pilots/`, once from the audit's own `G4` receipt and
  `SHA256SUMS` lines for `figs/*.png`. A picture swapped in and re-pinned against itself still
  contradicts `G4` (`FIG-RECEIPT-CROSS`).

Unlike the exoipm figure there is nothing to re-render here: the PNGs come from the audit's
`figs/`, so this tool never draws. That is why the cross-binding above replaces a re-render.

Modes
  milkyway_21cm_vendor.py --sync-vendor --source SRC [--root DIR]
  milkyway_21cm_vendor.py --verify-vendor [--root DIR]
  milkyway_21cm_vendor.py --check [--root DIR]

Exit codes: 0 ok, 1 a named failure token was printed, 2 a mode precondition is unmet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import file_leaks, scrub_bytes  # the repo's one scrubber, rules in six_pilot_vendor

TOOL = "src/tools/milkyway_21cm_vendor.py"
VEND_REL = "harness/vendor/milkyway_21cm"
ASSET_DIR = "assets/pilots"
RECEIPTS = ("G2_schema.json", "G3_rotation_curve.json", "G4_figures.json")
SPECS = {  # served asset name -> path inside the source repo
    "fig1_milkyway_allsky_21cm.png": "figs/fig1_milkyway_allsky_21cm.png",
    "fig2_galplane_lv_heatmap.png": "figs/fig2_galplane_lv_heatmap.png",
    "fig3_galactic_rotation_curve.png": "figs/fig3_galactic_rotation_curve.png",
}
CUBE = "data/lab/lab_galplane_lv.fits"
DL = "run/preflight/download_receipts.json"
MIN_BYTES = 20_480          # G4's non-blank floors, re-imposed on the served pixels
MIN_STD = 1.0
MIN_UNIQUE = 32


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def fingerprint(rotation: dict) -> str:
    """Content digest over the physics the pages quote: scalars, envelope, bins, summary."""
    keep = ("constants", "threshold", "envelope", "rotcurve", "summary")
    body = {k: rotation[k] for k in keep}
    body["cube_sha256"] = rotation["provenance"]["cube_sha256"]
    return hashlib.sha256(canon(body).encode("utf-8")).hexdigest()


def tree_digest(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode("utf-8"))
            h.update(bytes.fromhex(sha(p)))
    return h.hexdigest()


def sums_lines(text: str) -> dict:
    """`SHA256SUMS` as {repo-relative path: digest}; the format is `<sha>  <path>`."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^([0-9a-f]{64})\s+\*?(.+?)\s*$", line.strip())
        if m:
            out[m.group(2)] = m.group(1)
    return out


def g4_rule(data: bytes) -> tuple:
    """G4's non-blank floors without a PNG decoder: length, distinct levels, spread."""
    uniq = len(set(data))
    n = len(data)
    mean = sum(data) / max(1, n)
    std = (sum((b - mean) ** 2 for b in data) / max(1, n)) ** 0.5
    return n, uniq, std


def stage(src: pathlib.Path, dst: pathlib.Path) -> int:
    """Copy one receipt through the repo's scrubber, refusing a file that still leaks."""
    data, changed = scrub_bytes(src.read_bytes())
    if src.suffix == ".json":
        try:
            json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            return _fail("SCRUB-BROKE-JSON", f"{src.name}: {exc}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    if file_leaks(dst):
        return _fail("HOME-LEAK", f"{dst}: a machine-local path survived the scrub")
    print(f"VENDOR-{'SCRUBBED' if changed else 'COPY'} {dst.name} {changed} line(s) changed")
    return 0


def _fail(token: str, detail: str) -> int:
    print(f"{token}: {detail}")
    return 1


def sync_vendor(source: pathlib.Path, root: pathlib.Path) -> int:
    """Stage receipts and figures out of an honest source tree; refuse an inconsistent one."""
    src_sums = source / "run/preflight/SHA256SUMS"
    src_dl = source / DL
    missing = [str(p.relative_to(source)) for p in
               [src_sums, src_dl,
                *sorted(source.joinpath("run/receipts").joinpath(n) for n in RECEIPTS)]
               if not p.is_file()]
    missing += [SPEC for SPEC in SPECS.values() if not (source / SPEC).is_file()]
    if missing:
        return _fail("SRC-INCOMPLETE", " ".join(missing))

    sums = sums_lines(src_sums.read_text(encoding="utf-8"))
    g4 = json.loads((source / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    # The source must agree with itself before any byte is staged: a figure whose bytes no
    # longer match the receipt that blessed it must stop the vendor, not get vendored.
    for name, spec in SPECS.items():
        got = sha(source / spec)
        want_g4 = (g4.get("figures") or {}).get(spec, {}).get("sha256")
        want_sums = sums.get(spec)
        if not (got == want_g4 == want_sums):
            return _fail("SRC-INCONSISTENT",
                         f"{spec}: bytes {got[:12]} G4 {(want_g4 or '?')[:12]} "
                         f"sums {(want_sums or '?')[:12]}")

    vend = root / VEND_REL
    staged = [vend / "run/receipts" / name for name in RECEIPTS]
    staged += [vend / "run/preflight/SHA256SUMS", vend / DL]
    for src, dst in zip([source / "run/receipts" / n for n in RECEIPTS] + [src_sums, src_dl],
                        staged):
        if (rc := stage(src, dst)):
            return rc

    files = {p.relative_to(vend).as_posix(): sha(p) for p in staged}
    head = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                          capture_output=True, text=True)
    (vend / "pin.json").write_text(canon({
        "tool": TOOL,
        "source": "local-only audit repository (no git remote)",
        "source_head": (head.stdout or "unknown").strip(),
        "files": files,
        "tree_digest": tree_digest(vend / "run"),
    }) + "\n", encoding="utf-8")

    adir = root / "docs" / ASSET_DIR
    adir.mkdir(parents=True, exist_ok=True)
    served = {}
    for name, spec in SPECS.items():
        out = adir / name
        shutil.copyfile(source / spec, out)
        served[f"{ASSET_DIR}/{name}"] = sha(out)
    (vend / "fig_manifest.json").write_text(canon({
        "files": served,
        "receipt": "run/receipts/G4_figures.json",
        "g4_binding": {f"{ASSET_DIR}/{name}": g4["figures"][spec]["sha256"]
                       for name, spec in SPECS.items()},
        "data_sha256": fingerprint(json.loads(
            (source / "run/receipts/G3_rotation_curve.json").read_text(encoding="utf-8"))),
        "renderer": "pre-rendered by the audit repository (figs/); this tool never draws",
        "tool": TOOL,
    }) + "\n", encoding="utf-8")
    print(f"VENDOR-OK vend={VEND_REL} files={len(files)} figures={len(served)}")
    return 0


def verify_vendor(root: pathlib.Path, quiet: bool = False) -> int:
    """Re-derive every stored digest from the bytes on disk; any mismatch is a finding."""
    vend = root / VEND_REL
    pin_p, man_p = vend / "pin.json", vend / "fig_manifest.json"
    if not pin_p.is_file() or not man_p.is_file():
        return _fail("PIN-MISSING", f"{pin_p} {man_p}")
    pin = json.loads(pin_p.read_text(encoding="utf-8"))
    man = json.loads(man_p.read_text(encoding="utf-8"))

    for rel, want in sorted(pin["files"].items()):
        got = sha(vend / rel)
        if got != want:
            return _fail("PIN-MISMATCH", f"{rel}: {got[:12]} != pinned {want[:12]}")
    if tree_digest(vend / "run") != pin["tree_digest"]:
        return _fail("PIN-STALE", "run tree digest differs from the one pin.json pins")

    sums = sums_lines((vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8"))
    for name in RECEIPTS:
        rel = f"run/receipts/{name}"
        if sums.get(rel) != sha(vend / rel):
            return _fail("SUMS-STALE", rel)
    dl_p = vend / DL
    if sums.get(DL) != sha(dl_p):
        return _fail("SUMS-STALE", DL)
    dl = json.loads(dl_p.read_text(encoding="utf-8"))
    for path, rec in sorted((dl.get("files") or {}).items()):
        if not rec.get("bytes") or sums.get(path) != rec.get("sha256"):
            return _fail("DOWNLOAD-CROSS", f"{path}: bytes or SHA disagree with SHA256SUMS")
    cube_sum = sums.get(CUBE)
    g3 = json.loads((vend / "run/receipts/G3_rotation_curve.json").read_text(encoding="utf-8"))
    if cube_sum != g3["provenance"]["cube_sha256"]:
        return _fail("CUBE-PIN-CROSS", CUBE)

    if fingerprint(g3) != man["data_sha256"]:
        return _fail("FIG-STALE-DATA", "the vendored rotation receipt yields a different digest")
    g4 = json.loads((vend / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    for rel, want in sorted(man["g4_binding"].items()):
        name = rel.rsplit("/", 1)[1]
        spec = SPECS[name]
        if g4["figures"][spec]["sha256"] != want:
            return _fail("FIG-RECEIPT-CROSS", rel)
        if sums.get(spec) != want:
            return _fail("FIG-SUMS-CROSS", rel)
    if not quiet:
        print(f"VERIFY-OK files={len(pin['files'])} figures={len(man['files'])}")
    return 0


def check(root: pathlib.Path) -> int:
    """Prove the served pixels are the pixels the audit receipted."""
    rc = verify_vendor(root, quiet=True)
    if rc:
        return rc
    man = json.loads((root / VEND_REL / "fig_manifest.json").read_text(encoding="utf-8"))
    sums = sums_lines((root / VEND_REL / "run/preflight/SHA256SUMS").read_text(encoding="utf-8"))
    for rel, want in sorted(man["files"].items()):
        served = root / "docs" / rel
        if not served.is_file():
            return _fail("FIG-MISSING", rel)
        data = served.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            return _fail("FIG-MISSING", f"{rel}: not a PNG")
        got = sha(served)
        if got != want:
            return _fail("FIG-STALE-PIXELS", f"{rel}: {got[:12]} != pinned {want[:12]}")
        if man["g4_binding"][rel] != got:
            return _fail("FIG-RECEIPT-CROSS", rel)
        if sums.get(SPECS[rel.rsplit("/", 1)[1]]) != got:
            return _fail("FIG-SUMS-CROSS", rel)
        n, uniq, std = g4_rule(data)
        if uniq < MIN_UNIQUE or std < MIN_STD:
            return _fail("FIG-BLANK", f"{rel}: unique={uniq} std={std:.2f}")
        if n < MIN_BYTES:
            return _fail("FIG-INSUFFICIENT", f"{rel}: {n} bytes < {MIN_BYTES}")
    print(f"CHECK-OK figures={len(man['files'])}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog=TOOL)
    ap.add_argument("--source", help="audit repository holding run/receipts and figs")
    ap.add_argument("--root", default=".", help="pages repository root (default: cwd)")
    ap.add_argument("--sync-vendor", action="store_true")
    ap.add_argument("--verify-vendor", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    if a.sync_vendor:
        if not a.source:
            print("sync-vendor needs --source SRC")
            return 2
        return sync_vendor(pathlib.Path(a.source).resolve(), root)
    if a.verify_vendor:
        return verify_vendor(root)
    if a.check:
        return check(root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
