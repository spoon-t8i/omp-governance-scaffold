#!/usr/bin/env python3
"""milkyway_21cm_vendor.py - vendored receipts and pinned figure pixels for the Milky Way 21 cm audit.

Why this exists: the published pages (`docs/plain-english/milkyway-21cm-rotation-curve.md`,
`docs/engineering/milkyway-21cm-rotation-curve.md`) quote rotation-curve and literature-cross-check
numerals and serve three PNGs that were rendered in a different, local-only repository. A page
that quotes `239.777 km/s` with nothing on disk to derive it from cannot be checked once that repo
is gone, so the receipts the numerals came from are vendored here and the digests below bind the
served pixels and the quoted numerals to them:

* `run/receipts/G0_env.json`, `G2_schema.json`, `G3_physics.json`, `G4_figures.json`,
  `run/preflight/SHA256SUMS`, `download_receipts.json` and `lab_galplane_spec.json` are copied
  (host paths scrubbed via the repo's central `vendor_scrub.py`) into
  `harness/vendor/milkyway_21cm/`;
* `download_receipts.json` carries endpoints, HTTP statuses and byte sizes: every entry's SHA-256
  must agree with the `SHA256SUMS` line for the same product and its status must be 200
  (`DOWNLOAD-CROSS`). The `297.2 MiB` the pages print is arithmetic over vendored bytes;
* `pin.json` pins each vendored file's SHA-256 plus a tree digest and the audit repo's
  `source_head`, so a vendored byte nobody re-pinned is a finding (`PIN-STALE`, `PIN-MISMATCH`);
* every vendored receipt's digest must also equal the audit's own `SHA256SUMS` line for that
  path (`SUMS-CROSS`), and `G3`'s cube pin must equal the `SHA256SUMS` line for the cube it was
  extracted from (`CUBE-PIN-CROSS`);
* `fig_manifest.json` pins the three served PNGs three times over: the bytes actually on disk in
  `docs/assets/pilots/` (`FIG-STALE-PIXELS`), the IHDR pixel geometry read back from those bytes
  (`FIG-STALE-DIMS`), and the audit's own `G4_figures.json` pin plus `SHA256SUMS` line for
  `figs/*.png` (`FIG-RECEIPT-CROSS`). A picture swapped in and re-pinned against itself still
  contradicts `G4`.
* `data_sha256` is a canonical fingerprint over the `G3_physics.json` blocks the pages quote
  (physics constants, threshold, bins, terminal velocities, quadrant symmetry, GC/anti-centre,
  Kepler proof, flatness, terminal locus, spiral-arm ridges, literature cross-check, summary and
  the cube provenance). Re-pointing the manifest at different rotation bytes fails
  (`FIG-STALE-DATA`).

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
RECEIPTS = ("G0_env.json", "G2_schema.json", "G3_physics.json", "G4_figures.json")
PREFLIGHT = ("SHA256SUMS", "download_receipts.json", "lab_galplane_spec.json")
SPECS = {  # served asset name -> path inside the source repo
    "fig1_lv_diagram.png": "figs/fig1_lv_diagram.png",
    "fig2_rotation_curve.png": "figs/fig2_rotation_curve.png",
    "fig3_physics_ablation_mutants.png": "figs/fig3_physics_ablation_mutants.png",
}
CUBE = "data/lab/lab_galplane_lv.fits"
DL = "run/preflight/download_receipts.json"
SUMS = "run/preflight/SHA256SUMS"
MIN_BYTES = 20_480          # G4's non-blank floors, re-imposed on the served pixels
MIN_STD = 1.0
MIN_UNIQUE = 32
FINGERPRINT_KEYS = ("schema", "constants", "threshold", "axis", "cube_stats", "terminal_velocities",
                    "quadrant_symmetry", "rotation_curve", "gc_anticentre_kinematics", "kepler_proof",
                    "flatness", "terminal_locus", "spiral_arm_ridges", "literature_crosscheck",
                    "summary")


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def fingerprint(g3: dict) -> str:
    """Content digest over the physics the pages quote; cube pin folded in via provenance."""
    body = {k: g3[k] for k in FINGERPRINT_KEYS}
    body["cube_sha256"] = g3["provenance"]["sha256"]
    return hashlib.sha256(canon(body).encode("utf-8")).hexdigest()


def tree_digest(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    # pin.json is the digest itself; fig_manifest.json is derived from the receipts and the served
    # pixels at sync time, so pinning it would make a tampered manifest fire PIN-MISMATCH instead of
    # the FIG-STALE-DATA / FIG-RECEIPT-CROSS checks that actually read its contents.
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name not in ("pin.json", "fig_manifest.json"):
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


def ihdr(data: bytes) -> tuple:
    """(width, height) from the PNG IHDR chunk; raises if the magic is wrong."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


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
    src_sums = source / SUMS
    src_dl = source / DL
    missing = [str(p.relative_to(source)) for p in
               [src_sums, src_dl,
                *sorted(source.joinpath("run/receipts").joinpath(n) for n in RECEIPTS),
                *sorted(source.joinpath("run/preflight").joinpath(n) for n in PREFLIGHT if n != "SHA256SUMS"),
                *sorted(source.joinpath(s) for s in SPECS.values())]
               if not p.is_file()]
    if missing:
        return _fail("SYNC-MISSING", ", ".join(missing))
    sums = sums_lines(src_sums.read_text(encoding="utf-8"))
    g3 = json.loads((source / "run/receipts/G3_physics.json").read_text(encoding="utf-8"))
    g4 = json.loads((source / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    dl = json.loads(src_dl.read_text(encoding="utf-8"))
    if g3["provenance"]["sha256"] != sums.get(CUBE):
        return _fail("CUBE-PIN-CROSS", "G3 provenance disagrees with SHA256SUMS at the source")
    for rel, r in dl["files"].items():
        if int(r["bytes"]) <= 0 or r["http_status"] != 200 or r["sha256"] != sums.get(rel):
            return _fail("DOWNLOAD-CROSS", f"{rel} disagrees with SHA256SUMS at the source")
    for name, srel in SPECS.items():
        e = g4["figures"][name]
        if not e["ok"] or e["pin"] != sha(source / srel) or sums.get(srel) != e["pin"]:
            return _fail("SYNC-G4", f"{name}: source figure, G4 pin and SHA256SUMS disagree")
    vend = root / VEND_REL
    if vend.exists():
        shutil.rmtree(vend)
    for p in sorted((source / "run/receipts").joinpath(n) for n in RECEIPTS):
        rc = stage(p, vend / "run/receipts" / p.name)
        if rc:
            return rc
    for name in PREFLIGHT:
        p = source / "run/preflight" / name
        if p.name == "SHA256SUMS" or name == "SHA256SUMS":
            rc = stage(src_sums, vend / SUMS)
        else:
            rc = stage(p, vend / "run/preflight" / name)
        if rc:
            return rc
    head = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                          capture_output=True, text=True)
    if head.returncode != 0:
        return _fail("SYNC-HEAD", "source has no git HEAD to pin")
    served = root / "docs" / ASSET_DIR
    figures, dims, g4_binding = {}, {}, {}
    for name, srel in SPECS.items():
        dst = served / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / srel, dst)
        if file_leaks(dst):
            return _fail("HOME-LEAK", f"{dst}: served figure bytes leak a machine-local path")
        if sha(dst) != sha(source / srel):
            return _fail("SYNC-FIG", f"{name}: served copy is not byte-identical to the source")
        figures[f"{ASSET_DIR}/{name}"] = sha(dst)
        dims[f"{ASSET_DIR}/{name}"] = list(ihdr(dst.read_bytes()))
        g4_binding[f"{ASSET_DIR}/{name}"] = g4["figures"][name]["pin"]
    manifest = {"data_sha256": fingerprint(json.loads((vend / "run/receipts/G3_physics.json")
                                                      .read_text(encoding="utf-8"))),
                "figures": figures, "dims": dims, "g4_binding": g4_binding, "tool": TOOL}
    (vend / "fig_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                            encoding="utf-8")
    files = {p.relative_to(vend).as_posix(): sha(p)
             for p in sorted(vend.rglob("*"))
             if p.is_file() and p.name not in ("pin.json", "fig_manifest.json")}
    pin = {"files": files, "source": "local-only audit repository (no git remote)",
           "source_head": head.stdout.strip(), "tool": TOOL, "tree_digest": tree_digest(vend)}
    (vend / "pin.json").write_text(json.dumps(pin, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"SYNC-OK files={len(files)} figures={len(figures)} source_head={pin['source_head'][:12]}")
    return 0


def verify_vendor(root: pathlib.Path) -> int:
    """Grade the vendored snapshot against its own pins and the audit's cross-receipts."""
    vend = root / VEND_REL
    pin_p, man_p = vend / "pin.json", vend / "fig_manifest.json"
    if not (vend.is_dir() and pin_p.is_file() and man_p.is_file()):
        return _fail("VENDOR-MISSING", f"run --sync-vendor first ({vend})")
    pin = json.loads(pin_p.read_text(encoding="utf-8"))
    man = json.loads(man_p.read_text(encoding="utf-8"))
    on_disk = {p.relative_to(vend).as_posix() for p in vend.rglob("*")
               if p.is_file() and p.name not in ("pin.json", "fig_manifest.json")}
    pinned = set(pin["files"])
    if on_disk - pinned:
        return _fail("PIN-STALE", f"unpinned vendored files: {sorted(on_disk - pinned)}")
    for rel, want in pin["files"].items():
        f = vend / rel
        if not f.is_file():
            return _fail("PIN-MISMATCH", f"{rel}: pinned file is missing")
        if sha(f) != want:
            return _fail("PIN-MISMATCH", f"{rel}: bytes left their pinned digest")
        if file_leaks(f):
            return _fail("HOME-LEAK", f"{rel}: vendored copy leaks a machine-local path")
    if tree_digest(vend) != pin["tree_digest"]:
        return _fail("PIN-STALE", "tree digest over run/ does not match pin.json")
    sums = sums_lines((vend / SUMS).read_text(encoding="utf-8"))
    for rel in [f"run/receipts/{n}" for n in RECEIPTS] + ["run/preflight/download_receipts.json",
                                                          "run/preflight/lab_galplane_spec.json"]:
        if sums.get(rel) != sha(vend / rel):
            return _fail("SUMS-CROSS", f"{rel}: vendored copy off the audit's SHA256SUMS line")
    g3 = json.loads((vend / "run/receipts/G3_physics.json").read_text(encoding="utf-8"))
    if g3["provenance"]["sha256"] != sums.get(CUBE):
        return _fail("CUBE-PIN-CROSS", "G3 provenance disagrees with SHA256SUMS")
    dl = json.loads((vend / DL).read_text(encoding="utf-8"))
    for rel, r in dl["files"].items():
        if int(r["bytes"]) <= 0 or r["http_status"] != 200 or r["sha256"] != sums.get(rel):
            return _fail("DOWNLOAD-CROSS", f"{rel}: endpoint receipt off SHA256SUMS")
    g4 = json.loads((vend / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    for rel, want in man["g4_binding"].items():
        name = pathlib.Path(rel).name
        if g4["figures"][name]["pin"] != want or sums.get(f"figs/{name}") != want:
            return _fail("FIG-RECEIPT-CROSS", f"{rel}: manifest G4 binding contradicts G4/SHA256SUMS")
    if fingerprint(g3) != man["data_sha256"]:
        return _fail("FIG-STALE-DATA", "fig_manifest data_sha256 is tied to different physics bytes")
    print(f"VERIFY-OK files={len(pin['files'])} receipts={len(RECEIPTS)} pins={len(sums)} "
          f"downloads={len(dl['files'])}")
    return 0


def check(root: pathlib.Path) -> int:
    """Grade the served pixels: pinned bytes, pinned IHDR geometry, and G4's non-blank floors."""
    man_p = root / VEND_REL / "fig_manifest.json"
    if not man_p.is_file():
        return _fail("VENDOR-MISSING", f"run --sync-vendor first ({man_p})")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for rel, want in man["figures"].items():
        f = root / "docs" / rel
        if not f.is_file():
            return _fail("FIG-MISSING", f"{rel} is not served")
        data = f.read_bytes()
        if sha(f) != want:
            return _fail("FIG-STALE-PIXELS", f"{rel}: served bytes left their pinned pixels")
        try:
            dims = list(ihdr(data))
        except ValueError as exc:
            return _fail("FIG-STALE-DIMS", f"{rel}: {exc}")
        if dims != man["dims"][rel]:
            return _fail("FIG-STALE-DIMS", f"{rel}: IHDR {dims} != pinned {man['dims'][rel]}")
        n, uniq, std = g4_rule(data)
        if n < MIN_BYTES:
            return _fail("FIG-BLANK", f"{rel}: {n} bytes under the {MIN_BYTES} floor")
        if uniq < MIN_UNIQUE or std < MIN_STD:
            return _fail("FIG-INSUFFICIENT", f"{rel}: uniq={uniq} std={std:.2f}")
    print(f"CHECK-OK figures={len(man['figures'])} ihdr=pinned bytes=pinned")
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
