#!/usr/bin/env python3
"""receipt_immutability_guard.py - authoritative-receipt immutability guard.

The command line over `omp_core.immutability`, which holds the logic and the Module 5 story.
This file keeps only the CLI, because `harness/docs_gate.sh`, S3G and S4G all invoke this path as
a subprocess and grade its exit code and its tokens (IMMUTABILITY-OK, RECEIPT-WRITE-THROUGH,
SNAPSHOT-UNSAFE) - never a Python import - so the flags, codes and tokens are the contract:

  --snapshot <out.json> [--roots harness/vendor ...]  paths, byte sizes, SHA-256, sorted
  --verify <snapshot.json>                            re-hash and refuse any drift

--roots are relative to the repository holding this file, and every path in the snapshot document
and on stdout is repo-relative, so a copy of the tree graded by a copy of this guard behaves like
the original and neither output carries a machine-local path. `omp_core` is imported from
alongside this file (`<repo>/src/omp_core`), which is what a fragment copy has to carry.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_SRC = str(ROOT / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from omp_core import immutability  # noqa: E402  (the sys.path line above is what makes it import)


def main(argv):
    ap = argparse.ArgumentParser(prog="receipt_immutability_guard.py", description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", metavar="OUT.json", help="pin authoritative receipts to a file")
    ap.add_argument("--verify", metavar="SNAPSHOT.json", help="re-hash pinned receipts and refuse drift")
    ap.add_argument("--roots", nargs="+", default=["harness/vendor"],
                    metavar="PATH", help="repo-relative root(s) to scan (default harness/vendor)")
    a = ap.parse_args(argv)
    if bool(a.snapshot) == bool(a.verify):
        ap.error("exactly one of --snapshot or --verify is required")
    return (immutability.snapshot(ROOT, a.roots, a.snapshot) if a.snapshot
            else immutability.verify(ROOT, a.verify))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
