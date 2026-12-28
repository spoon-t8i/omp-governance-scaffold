"""immutability.py - pin authoritative bytes, then refuse any drift.

The Module 5 defect: a mutant arm built its fixture out of hard links and truncated what it
believed was a copy, so the authoritative vendored receipt lost bytes IN PLACE. Every digest,
pin and sums row taken after that arm graded the forgery, and the gate still said green. This
module turns that class of failure into a standing invariant: pin the authoritative files
BEFORE the arms run, re-hash the SAME paths AFTER they finish, fail closed on any drift.

    snapshot(root, ["harness/vendor"], out.json)   paths, byte sizes, SHA-256, sorted
    verify(root, out.json)                         re-hash and refuse any drift

A file that vanished is MISSING, one whose bytes shrank is TRUNCATED, one that grew is GROWN,
one whose size held is MODIFIED, and one the snapshot never listed is ADDED. Any of them
returns 1 with the token RECEIPT-WRITE-THROUGH and the exact offending path; nothing moved
returns 0 with IMMUTABILITY-OK. A snapshot this module cannot trust - unreadable, not its own
document, or pinning a path that escapes `root` - returns 2 with SNAPSHOT-UNSAFE rather than
grading an empty pin list as "nothing moved". Every path in the snapshot document and on the
streams is tree-relative, so neither carries a machine-local path.

`root` is an explicit argument everywhere, never ambient state: the same code grades a
repository and a throwaway fixture directory. `out`/`err` default to the process streams.
"""
import json
import os
import sys
from pathlib import Path

from .pinning import sha256_file

EXT = (".csv", ".json")
ARTIFACT = "RECEIPT-IMMUTABILITY-SNAPSHOT"
SCHEMA = "1.0"
OK_TOKEN = "IMMUTABILITY-OK"
FAIL_TOKEN = "RECEIPT-WRITE-THROUGH"
UNSAFE_TOKEN = "SNAPSHOT-UNSAFE"
EMPTY_TOKEN = "SNAPSHOT-EMPTY"
RC_OK, RC_WRITE_THROUGH, RC_USAGE = 0, 1, 2


def rel_of(root, path):
    return Path(path).relative_to(root).as_posix()


def authoritative(root, roots):
    """Every .json/.csv under `root` inside `roots`, tree-relative, sorted; a bare file root counts."""
    found = []
    for r in roots:
        base = Path(root) / r
        if base.is_file():
            if base.suffix.lower() in EXT:
                found.append(rel_of(root, base))
            continue
        for dirpath, dirnames, names in os.walk(base):
            dirnames.sort()
            for n in sorted(names):
                if os.path.splitext(n)[1].lower() in EXT:
                    found.append(rel_of(root, Path(dirpath, n)))
    return sorted(set(found))


def build_document(root, roots):
    """The pinned snapshot document: sorted rows of path, byte size and streamed SHA-256."""
    files = [{"bytes": (Path(root) / p).stat().st_size, "path": p,
              "sha256": sha256_file(Path(root) / p)}
             for p in authoritative(root, roots)]
    return {"artifact": ARTIFACT, "schema_version": SCHEMA, "roots": list(roots),
            "ext": sorted(EXT), "count": len(files),
            "total_bytes": sum(f["bytes"] for f in files), "files": files}


def safe_rel(p):
    """True when `p` is relative and stays inside the tree it was pinned against."""
    return bool(p) and not Path(p).is_absolute() and ".." not in Path(p).parts


def classify(root, entry, present):
    """The drift class for one pinned path, or None when the bytes still match."""
    path = entry["path"]
    if not present.get(path):
        return f"MISSING (was {entry['bytes']} bytes)"
    now = Path(root) / path
    size = now.stat().st_size
    if size != entry["bytes"]:
        kind = "TRUNCATED" if size < entry["bytes"] else "GROWN"
        return f"{kind} {entry['bytes']} -> {size} bytes"
    if sha256_file(now) != entry["sha256"]:
        return f"MODIFIED same size {size} bytes, digest differs"
    return None


def snapshot(root, roots, out_path, out=None, err=None):
    """Pin every authoritative file under `roots`; return RC_USAGE when a root is absent."""
    for r in roots:
        if not (Path(root) / r).exists():
            print(f"ROOT-ABSENT {r}", file=err or sys.stderr)
            return RC_USAGE
    doc = build_document(root, roots)
    if not doc["files"]:
        print(f"{EMPTY_TOKEN} no {'/'.join(EXT)} file under {list(roots)} in {root}", file=err)
        return RC_USAGE
    destination = Path(out_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{OK_TOKEN} pinned={doc['count']} bytes={doc['total_bytes']} "
          f"roots={','.join(roots)}", file=out or sys.stdout)
    return RC_OK


def verify(root, snapshot_path, out=None, err=None):
    """Re-hash every pinned path and refuse any drift; RC_USAGE when the snapshot is untrusted."""
    stream = out or sys.stdout
    problems = err or sys.stderr
    try:
        doc = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # A snapshot is an artifact handed to this function, so refuse one that is not ours
        # rather than grading an empty pin list as "nothing moved".
        print(f"{UNSAFE_TOKEN} unreadable snapshot", file=problems)
        return RC_USAGE
    if doc.get("artifact") != ARTIFACT or doc.get("schema_version") != SCHEMA:
        print(f"{UNSAFE_TOKEN} not a {ARTIFACT} {SCHEMA} document", file=problems)
        return RC_USAGE
    entries = doc.get("files") or []
    if not entries:
        print(f"{EMPTY_TOKEN} {snapshot_path} pins no path, so nothing was ever graded", file=problems)
        return RC_USAGE
    unsafe = [e.get("path", "") for e in entries if not safe_rel(e.get("path", ""))]
    if unsafe:
        print(f"{UNSAFE_TOKEN} {len(unsafe)} pinned path(s) escape the repo", file=problems)
        return RC_USAGE

    present = {p: True for p in authoritative(root, doc.get("roots") or [])}
    offenders = []
    for e in entries:
        state = classify(root, e, present)
        if state:
            offenders.append(f"{FAIL_TOKEN} {e['path']} {state}")
    pinned = {e["path"] for e in entries}
    offenders += [f"{FAIL_TOKEN} {p} ADDED since the snapshot" for p in sorted(set(present) - pinned)]

    roots = ",".join(doc.get("roots") or [])
    if offenders:
        for line in offenders:
            print(line, file=stream)
        print(f"{FAIL_TOKEN} pinned={len(entries)} offending={len(offenders)} roots={roots}",
              file=stream)
        return RC_WRITE_THROUGH
    print(f"{OK_TOKEN} checked={len(entries)} bytes={sum(e['bytes'] for e in entries)} "
          f"roots={roots}", file=stream)
    return RC_OK
