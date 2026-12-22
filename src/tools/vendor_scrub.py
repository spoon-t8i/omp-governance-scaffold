#!/usr/bin/env python3
"""Machine-local identity must not ride along in vendored bytes.

A vendored campaign snapshot is copied out of the operator's checkout, so it can carry the
operator's disk: a `/home/<user>/tmp/...` recorded as a receipt input, a
`file:///home/<user>/...` line in a hash manifest, a username embedded in a credential URL.
The six-pilot vendor has refused such bytes since its HOME-LEAK row, but the older guppi and
radio snapshots were copied before that rule existed, and a plain `cp` inside a sync arm is
not a scrub - it re-introduces the leak on the next refresh.

Three verbs, one rule set. The rules are imported from six_pilot_vendor.py instead of being
restated here, so "what counts as personal" cannot drift between the pilot that refuses it
and the tool that removes it:

  --emit PATH          scrub one file to stdout (a sync arm pipes this into the vendor tree)
  --in-place PATH...   rewrite files here, naming what changed
  --check PATH...      gate mode: one HOME-LEAK line per surviving hit, exit 5 if any

--check walks text files only (a NUL byte in the first 8 KiB means binary - the same cut
`grep -I` makes), so gitignored `__pycache__` residue never fails a row over bytes nobody
serves. The username rule is the repo's own: `(?i)snoop` -> `anon`, applied after the home
paths, so a URL whose host is the developer's name is redacted too.

exit: 0 clean, 5 a personal path survived (--check), 2 bad usage or an unreadable path.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from six_pilot_vendor import scrub_str  # noqa: E402  one rule set, one home of it

# A NUL in the head means a binary, the classification grep -I uses for the shipped tree.
SNIFF = 8192


def _text(data: bytes):
    """The bytes decoded as text, or None for binary / non-UTF-8 (those are never rewritten)."""
    if b'\x00' in data[:SNIFF]:
        return None
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return None


def scrub_bytes(data: bytes):
    """(bytes, changed_lines): text-only, byte-identical when no rule matches."""
    text = _text(data)
    if text is None:
        return data, 0
    lines = text.split('\n')
    out = [scrub_str(ln) for ln in lines]
    changed = sum(1 for a, b in zip(lines, out) if a != b)
    if not changed:
        return data, 0
    return '\n'.join(out).encode('utf-8'), changed


def file_leaks(path) -> int:
    """
    Personal lines surviving in one file of bytes; 0 for binary and for clean text.

    A verifier that restates the rule narrows it: the euclid, scint and spherex snapshot
    checks scanned only json/log/py/md/txt for the substring /home/, so a leak in another
    suffix, or a username outside a home path, walked past their own HOME-LEAK row. They
    call this instead, so a vendored tree is graded by the scanner that also refuses to
    copy the byte in.
    """
    text = _text(pathlib.Path(path).read_bytes())
    if text is None:
        return 0
    return sum(1 for ln in text.splitlines() if scrub_str(ln) != ln)


def _files(path: pathlib.Path):
    if path.is_dir():
        yield from (p for p in sorted(path.rglob('*')) if p.is_file())
    else:
        yield path


def check(paths) -> int:
    """Gate mode: every text file under PATH, every line the scrubber would rewrite is a leak."""
    missing = [p for p in paths if not pathlib.Path(p).exists()]
    for p in missing:
        print(f'vendor_scrub: no such path: {p}', file=sys.stderr)
    if missing:
        return 2
    leaks = scanned = 0
    for root in paths:
        for f in _files(pathlib.Path(root)):
            text = _text(f.read_bytes())
            if text is None:
                continue
            scanned += 1
            for i, ln in enumerate(text.splitlines(), 1):
                if scrub_str(ln) != ln:
                    leaks += 1
                    print(f'HOME-LEAK {f}:{i}')
    if leaks:
        print(f'vendor_scrub: {leaks} personal path(s) survive in {scanned} text file(s)')
        return 5
    print(f'CHECK-OK vendor_scrub: no personal path in {scanned} text file(s)')
    return 0


def emit(path: str) -> int:
    p = pathlib.Path(path)
    if not p.is_file():
        print(f'vendor_scrub: no such file: {path}', file=sys.stderr)
        return 2
    sys.stdout.buffer.write(scrub_bytes(p.read_bytes())[0])
    return 0


def in_place(paths) -> int:
    bad = [p for p in paths if not pathlib.Path(p).is_file()]
    for p in bad:
        print(f'vendor_scrub: no such file: {p}', file=sys.stderr)
    if bad:
        return 2
    changed = 0
    for path in paths:
        p = pathlib.Path(path)
        data, n = scrub_bytes(p.read_bytes())
        if n:
            p.write_bytes(data)
            changed += 1
            print(f'SCRUBBED {path} ({n} line(s))')
    print(f'vendor_scrub: {changed} of {len(paths)} file(s) rewritten')
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--emit', metavar='PATH', help='scrub one file to stdout')
    mode.add_argument('--in-place', nargs='+', metavar='PATH',
                      help='rewrite these files in place')
    mode.add_argument('--check', nargs='+', metavar='PATH',
                      help='gate: print HOME-LEAK per surviving hit, exit 5 if any')
    a = ap.parse_args()
    if a.emit:
        return emit(a.emit)
    if a.in_place:
        return in_place(a.in_place)
    return check(a.check)


if __name__ == '__main__':
    sys.exit(main())
