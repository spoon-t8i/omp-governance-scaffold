#!/usr/bin/env python3
"""receipt_immutability_guard.py - authoritative-receipt immutability guard.

The Module 5 defect: a mutant arm built its fixture out of hard links and truncated what it
believed was a copy, so the authoritative vendored receipt lost bytes IN PLACE. Every digest,
pin and sums row taken after that arm graded the forgery, and the gate still said green. This
guard turns that class of failure into a standing invariant: pin the authoritative receipts
BEFORE the arms run, re-hash the SAME paths AFTER they finish, fail closed on any drift.

  --snapshot <out.json> [--roots harness/vendor ...]  paths, byte sizes, SHA-256, sorted
  --verify <snapshot.json>                            re-hash and refuse any drift

A file that vanished is MISSING, one whose bytes shrank is TRUNCATED, one that grew is GROWN,
one whose size held is MODIFIED, and one the snapshot never listed is ADDED. Any of them exits
1 with the token RECEIPT-WRITE-THROUGH and the exact offending path; nothing moved exits 0 with
IMMUTABILITY-OK. Every path in the snapshot document and on stdout is repo-relative, so neither
carries a machine-local path.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT = (".csv", ".json")
ARTIFACT = "RECEIPT-IMMUTABILITY-SNAPSHOT"
SCHEMA = "1.0"
OK_TOKEN = "IMMUTABILITY-OK"
FAIL_TOKEN = "RECEIPT-WRITE-THROUGH"
UNSAFE_TOKEN = "SNAPSHOT-UNSAFE"
RC_OK, RC_WRITE_THROUGH, RC_USAGE = 0, 1, 2


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rel_of(path):
    return Path(path).relative_to(ROOT).as_posix()


def authoritative(roots):
    """Every .json/.csv under ROOT, repo-relative, sorted; a root that is a bare file counts."""
    found = []
    for r in roots:
        base = ROOT / r
        if base.is_file():
            if base.suffix.lower() in EXT:
                found.append(rel_of(base))
            continue
        for dirpath, dirnames, names in os.walk(base):
            dirnames.sort()
            for n in sorted(names):
                if os.path.splitext(n)[1].lower() in EXT:
                    found.append(rel_of(Path(dirpath, n)))
    return sorted(set(found))


def snapshot(roots, out_path):
    for r in roots:
        if not (ROOT / r).exists():
            print(f"ROOT-ABSENT {r}", file=sys.stderr)
            return RC_USAGE
    files = [{"bytes": (ROOT / p).stat().st_size, "path": p, "sha256": sha256_file(ROOT / p)}
             for p in authoritative(roots)]
    doc = {"artifact": ARTIFACT, "schema_version": SCHEMA, "roots": list(roots),
           "ext": sorted(EXT), "count": len(files),
           "total_bytes": sum(f["bytes"] for f in files), "files": files}
    text = json.dumps(doc, indent=1, sort_keys=True) + "\n"
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"{OK_TOKEN} pinned={len(files)} bytes={doc['total_bytes']} roots={','.join(roots)}")
    return RC_OK


def safe_rel(p):
    return bool(p) and not Path(p).is_absolute() and ".." not in Path(p).parts


def classify(entry, present):
    """The drift class for one pinned path, or None when the bytes still match."""
    path = entry["path"]
    if not present.get(path):
        return f"MISSING (was {entry['bytes']} bytes)"
    now = ROOT / path
    size = now.stat().st_size
    if size != entry["bytes"]:
        kind = "TRUNCATED" if size < entry["bytes"] else "GROWN"
        return f"{kind} {entry['bytes']} -> {size} bytes"
    if sha256_file(now) != entry["sha256"]:
        return f"MODIFIED same size {size} bytes, digest differs"
    return None


def verify(snapshot_path):
    try:
        doc = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # The snapshot is an artifact handed to this tool, so refuse one that is not ours
        # rather than grading an empty pin list as "nothing moved".
        print(f"{UNSAFE_TOKEN} unreadable snapshot", file=sys.stderr)
        return RC_USAGE
    if doc.get("artifact") != ARTIFACT or doc.get("schema_version") != SCHEMA:
        print(f"{UNSAFE_TOKEN} not a {ARTIFACT} {SCHEMA} document", file=sys.stderr)
        return RC_USAGE
    entries = doc.get("files") or []
    unsafe = [e.get("path", "") for e in entries if not safe_rel(e.get("path", ""))]
    if unsafe:
        print(f"{UNSAFE_TOKEN} {len(unsafe)} pinned path(s) escape the repo", file=sys.stderr)
        return RC_USAGE

    present = {p: True for p in authoritative(doc.get("roots") or [])}
    offenders = []
    for e in entries:
        state = classify(e, present)
        if state:
            offenders.append(f"{FAIL_TOKEN} {e['path']} {state}")
    pinned = {e["path"] for e in entries}
    offenders += [f"{FAIL_TOKEN} {p} ADDED since the snapshot" for p in sorted(set(present) - pinned)]

    if offenders:
        for line in offenders:
            print(line)
        print(f"{FAIL_TOKEN} pinned={len(entries)} offending={len(offenders)} "
              f"roots={','.join(doc.get('roots') or [])}")
        return RC_WRITE_THROUGH
    print(f"{OK_TOKEN} checked={len(entries)} bytes={sum(e['bytes'] for e in entries)} "
          f"roots={','.join(doc.get('roots') or [])}")
    return RC_OK


def main(argv):
    ap = argparse.ArgumentParser(prog="receipt_immutability_guard.py", description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", metavar="OUT.json", help="pin authoritative receipts to a file")
    ap.add_argument("--verify", metavar="SNAPSHOT.json", help="re-hash pinned receipts and refuse drift")
    ap.add_argument("--roots", nargs="+", default=["harness/vendor"],
                    metavar="PATH", help="repo-relative root(s) to scan (default harness/vendor)")
    a = ap.parse_args(argv)
    if bool(a.snapshot) == bool(a.verify):
        ap.error("exactly one of --snapshot or --verify is required")
    return snapshot(a.roots, a.snapshot) if a.snapshot else verify(a.verify)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
