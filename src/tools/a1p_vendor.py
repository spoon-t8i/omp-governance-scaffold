#!/usr/bin/env python3
"""a1p_vendor.py - vendor the frozen A1-PREFLIGHT receipts into the scaffold, scrubbed.

The served A1-PREFLIGHT pages are generated from the VENDORED bytes only (VENDOR-NO-HEAD:
the pages never read the live audit repo and never quote a git HEAD). This tool moves the
frozen evidence in and keeps it provably faithful:

  --sync    copy the six frozen files from the audit repo's run/preflight/, applying
            vendor_scrub byte rules, and emit audit_manifest.json + pin.json
  --verify  re-derive every pin: vendored digests == manifest; manifest == pin; when the
            live audit repo is reachable, scrubbed(live) == vendored byte-for-byte; no
            *verdict* artifact anywhere in the vendor dir; zero local-path leaks.

Exit 0 on success, 1 on any violation. No output numerals are quoted to the pages.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = ROOT / "harness" / "vendor" / "askap-stokesv-a1-preflight"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import vendor_scrub  # noqa: E402  (scrub_str/scrub_bytes: the published redaction rules)

FILES = ("a1_forensics_summary.json", "a1_census_full.csv", "a1_null_model_results.json",
         "download_receipts_a1.json", "PREFLIGHT_A1.md", "SHA256SUMS")
ARTIFACT = "ASKAP-STOKESV-A1-PREFLIGHT"
LEAKS = (b"/home/", b"/.omp/", b"/tmp/")
LEAK_RE = re.compile(rb"(?i)snoop")


def src_root() -> pathlib.Path:
    import os
    return pathlib.Path(os.environ.get(
        "ASKAP_120LY_SRC", str(pathlib.Path.home() / "Projects" / "askap-gaia-dr4-120ly-anomaly-audit")))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_rev(root: pathlib.Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(root), *args],
                             capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.strip() or None


def do_sync() -> int:
    pre = src_root() / "run" / "preflight"
    missing = [n for n in FILES if not (pre / n).is_file()]
    if missing:
        print(f"FAIL: audit preflight dir lacks {missing} (set $ASKAP_120LY_SRC)")
        return 1
    VEND.mkdir(parents=True, exist_ok=True)
    files = {}
    for n in FILES:
        live = (pre / n).read_bytes()
        vendored, _changed = vendor_scrub.scrub_bytes(live)
        (VEND / n).write_bytes(vendored)
        files[n] = {"source_sha256": sha(live), "vendored_sha256": sha(vendored),
                    "scrubbed": vendored != live, "bytes": len(vendored)}
    manifest = {"artifact": ARTIFACT + "-MANIFEST", "files": files}
    mb = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    (VEND / "audit_manifest.json").write_bytes(mb)
    full = git_rev(src_root(), "rev-parse", "HEAD") or ""
    short = git_rev(src_root(), "rev-parse", "--short", "HEAD") or ""
    pin = {"artifact": ARTIFACT + "-PIN", "source_head": short, "source_head_full": full,
           "manifest_sha256": sha(mb), "files": len(FILES)}
    (VEND / "pin.json").write_bytes((json.dumps(pin, indent=2, sort_keys=True) + "\n").encode())
    print(f"sync OK: {len(FILES)} files vendored under {VEND.relative_to(ROOT)}")
    return 0


def do_verify() -> int:
    fails = []
    if not VEND.is_dir():
        print("FAIL: vendor dir missing")
        return 1
    have = sorted(p.name for p in VEND.iterdir())
    want = sorted(list(FILES) + ["audit_manifest.json", "pin.json"])
    if have != want:
        fails.append(f"vendor file set drift: have {have} want {want}")
    if any("verdict" in n.lower() for n in have):
        fails.append("verdict artifact inside the vendor dir (VENDOR-NO-HEAD violation)")
    try:
        man = json.loads((VEND / "audit_manifest.json").read_bytes())
        pin = json.loads((VEND / "pin.json").read_bytes())
    except (OSError, json.JSONDecodeError) as e:
        print(f"FAIL: manifest/pin unreadable: {e}")
        return 1
    if man.get("artifact") != ARTIFACT + "-MANIFEST" or pin.get("artifact") != ARTIFACT + "-PIN":
        fails.append("manifest/pin artifact tags wrong")
    if sorted(man.get("files", {})) != sorted(FILES):
        fails.append("manifest does not cover exactly the six frozen files")
    for n, ent in man.get("files", {}).items():
        b = (VEND / n).read_bytes()
        if sha(b) != ent["vendored_sha256"]:
            fails.append(f"{n}: vendored digest != manifest")
        if len(b) != ent["bytes"]:
            fails.append(f"{n}: vendored length != manifest")
        if any(p in b for p in LEAKS) or LEAK_RE.search(b):
            fails.append(f"{n}: local-path leak in vendored bytes")
    if sha((VEND / "audit_manifest.json").read_bytes()) != pin.get("manifest_sha256"):
        fails.append("pin manifest_sha256 != manifest bytes")
    pre = src_root() / "run" / "preflight"
    if pre.is_dir():
        for n, ent in man.get("files", {}).items():
            live = (pre / n).read_bytes()
            if sha(live) != ent["source_sha256"]:
                fails.append(f"{n}: live source digest moved past the manifest pin")
            expect = vendor_scrub.scrub_bytes(live)[0] if ent["scrubbed"] else live
            if expect != (VEND / n).read_bytes():
                fails.append(f"{n}: scrubbed live bytes != vendored bytes (campaign drift)")
        full = git_rev(src_root(), "rev-parse", "HEAD")
        if full and full != pin.get("source_head_full"):
            fails.append("pin source_head_full != live audit HEAD")
    # SHA256SUMS must stay the audit's own line-oriented evidence: parseable digests.
    lines = (VEND / "SHA256SUMS").read_text().splitlines()
    if not lines or not all(re.fullmatch(r"[0-9a-f]{64}  \S+", ln) for ln in lines if ln.strip()):
        fails.append("vendored SHA256SUMS not parseable as digest+path lines")
    for f in fails:
        print("FAIL:", f)
    print("VERIFY OK" if not fails else f"VERIFY FAILED ({len(fails)})")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sync", action="store_true")
    g.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    return do_sync() if a.sync else do_verify()


if __name__ == "__main__":
    sys.exit(main())
