#!/usr/bin/env python3
"""check_docs_assets.py - every image a docs page references must exist on disk.

Why: the docs generators write text only, so a figure that is renamed, moved or never
committed is invisible to fresh-generation parity and to the bundle check - the live
GitHub Pages site would simply ship a broken <img> where a page claims evidence. This
walks every markdown page plus index.html, collects local image references (markdown
`![alt](path)` and `<img src="...">`) and refuses any reference that does not resolve
under the docs directory. Remote and data: references are skipped.

Usage
  check_docs_assets.py [--docs DIR]    exit 1, listing each broken reference
"""
import argparse
import pathlib
import re
import sys


def broken(docs: pathlib.Path):
    out = []
    for p in sorted(list(docs.glob('*.md')) + [docs / 'index.html']):
        if not p.is_file():
            continue
        t = p.read_text()
        refs = (re.findall(r'!\[[^\]]*\]\(([^)\s]+)', t)
                + re.findall(r'<img[^>]*\bsrc="([^"]+)"', t))
        for r in refs:
            if r.startswith(('http://', 'https://', 'data:', '/')):
                continue
            if not (docs / r).exists():
                out.append(f'{p.relative_to(docs)}: {r}')
    return out


def main():
    ap = argparse.ArgumentParser(description='fail when a docs page references a missing asset')
    ap.add_argument('--docs', default=str(pathlib.Path(__file__).resolve().parents[2] / 'docs'))
    a = ap.parse_args()
    docs = pathlib.Path(a.docs)
    pages = [p for p in list(docs.glob('*.md')) + [docs / 'index.html']]
    bad = broken(docs)
    for b in bad:
        print(f'missing asset: {b}')
    print(f'check_docs_assets: {"BROKEN" if bad else "ok"} ({len(pages)} pages)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
