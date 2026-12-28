"""gate_io.py - verdict JSON that a later run can prove.

A gate's JSON is an artifact: it gets committed, diffed, and read by someone who was not in the
room. Two properties make that possible and neither is free.

DETERMINISM. `render_verdict` fixes key order, indent and the trailing newline, so a second run
over unchanged code emits the bytes the first run already wrote. `check_verdict` grades exactly
that: identical bytes return 0 with VERDICT-CHECK-OK, any difference returns 1 with
VERDICT-DRIFT. A --check arm therefore re-verifies an artifact instead of re-writing it, which
is the difference between a gate that is evidence and a gate that is a stamp.

SELF-MUTATION. A gate that writes its own verdict inside the tree it is grading re-opens the
window the immutability guard just closed: the harness pins that tree, the arms run, and a gate
that re-wrote its own verdict in there shows up as MODIFIED or ADDED. So `--json-out` is the
sanctioned escape hatch and `resolve_json_out` enforces the direction of it - an explicit
destination must live OUTSIDE the graded subtree (GATEIO-SELF-MUTATION refuses otherwise), while
the built-in default stays the in-tree artifact the repository commits.

`write_verdict` lands through `atomic_mutant.atomic_write`, so a reader either sees the previous
verdict whole or the new one whole, never half of either.
"""
import json
import os
import sys
from pathlib import Path

from .atomic_mutant import atomic_write

INDENT = 2
PROTECTED_SUBTREES = ("harness/vendor",)
CHECK_OK_TOKEN = "VERDICT-CHECK-OK"
CHECK_DRIFT_TOKEN = "VERDICT-DRIFT"
SELF_MUTATION_TOKEN = "GATEIO-SELF-MUTATION"


class SelfMutationError(RuntimeError):
    """The verdict destination lies inside the tree the gate is grading."""


def render_verdict(doc, indent=INDENT):
    """The one serialization: sorted keys, fixed indent, trailing newline."""
    return json.dumps(doc, indent=indent, sort_keys=True) + "\n"


def verdict_document(checks, artifact, schema_version=1, path_leaks=0, extra=None):
    """The shared verdict shape: sorted check rows, PASS only when every row holds and nothing leaked."""
    rows = sorted(({"check": str(c["check"]), "detail": str(c.get("detail", ""))[:200],
                    "ok": bool(c["ok"])} for c in checks), key=lambda r: r["check"])
    failed = sorted(r["check"] for r in rows if not r["ok"])
    doc = {"artifact": artifact, "schema_version": schema_version, "checks": rows,
           "checks_failed": failed, "checks_run": len(rows),
           "path_leaks": int(path_leaks),
           "rc": 0 if not failed and not path_leaks else 1,
           "verdict": "PASS" if not failed and not path_leaks else "FAIL"}
    if extra:
        doc.update(extra)
    return doc


def add_json_out(ap, default_rel):
    """The two flags every gate needs: where the verdict goes, and check-instead-of-write."""
    ap.add_argument("--json-out", default=None, metavar="PATH",
                    help=f"verdict JSON outside the graded tree (default {default_rel})")
    ap.add_argument("--check", action="store_true",
                    help="compare the verdict bytes instead of rewriting them")
    return ap


def relative_to_root(path, root):
    """`path` in posix form relative to `root`, or None when it is not under `root`."""
    try:
        return Path(os.path.normpath(str(path))).relative_to(os.path.normpath(str(root))).as_posix()
    except ValueError:
        return None


def resolve_json_out(value, root, default_rel, protected=PROTECTED_SUBTREES,
                     allow_authoritative=False):
    """Absolute destination for a verdict, refusing one that lands inside a graded subtree.

    Normalized lexically, never resolved against the filesystem: the destination need not exist
    yet and its parents may be symlinks. Relative `value` resolves against the working
    directory, as any other CLI path does.
    """
    raw = Path(value) if value else Path(root) / default_rel
    p = raw if raw.is_absolute() else Path.cwd() / raw
    p = Path(os.path.normpath(str(p)))
    rel = relative_to_root(p, root)
    hit = [s for s in protected
           if rel is not None and (rel == s or rel.startswith(s.rstrip("/") + "/"))]
    if hit and not allow_authoritative:
        raise SelfMutationError(
            f"{SELF_MUTATION_TOKEN} {rel}: the verdict must not live inside the graded subtree "
            f"{hit[0]}; pass --json-out outside it")
    return p


def write_verdict(path, doc, indent=INDENT):
    """Land a rendered verdict atomically, creating parent directories as needed."""
    return atomic_write(path, render_verdict(doc, indent))


def check_verdict(path, doc, indent=INDENT, out=None):
    """0 + VERDICT-CHECK-OK when `path` already holds exactly these bytes, else 1 + VERDICT-DRIFT."""
    stream = out or sys.stdout
    want = render_verdict(doc, indent).encode("utf-8")
    target = Path(path)
    try:
        have = target.read_bytes()
    except OSError as exc:
        print(f"{CHECK_DRIFT_TOKEN} {target.name} unreadable ({type(exc).__name__})", file=stream)
        return 1
    if have == want:
        print(f"{CHECK_OK_TOKEN} {target.name} bytes={len(want)}", file=stream)
        return 0
    print(f"{CHECK_DRIFT_TOKEN} {target.name} present={len(have)} want={len(want)}", file=stream)
    return 1
