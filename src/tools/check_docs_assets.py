#!/usr/bin/env python3
"""check_docs_assets.py - every reference a docs page makes must resolve where the reader lands.

Why: the docs generators write text only, so three drifts are invisible to fresh-generation
parity and to the bundle check - a figure renamed, moved or never committed; a page link that
points at the markdown source instead of the published page; an agent index that no longer
lists a published page. All three ship silently and the reader meets a broken <img> or a 404.
Grades the published surface, not the filesystem: GitHub Pages serves <stem>.html and never
<stem>.md, so a relative href to a source file resolves fine on disk and 404s for the reader -
which is exactly the class this refuses.

Three checks, one exit code:
  1. images     - every local `![alt](path)` / `<img src="...">` resolves under docs/.
  2. page links - every relative link resolves to a page the site publishes, or to an asset
                  on disk; any href at a `.md` source is a dead link on the site.
  3. index      - docs/llms.txt is two-sided: every published page is indexed AND nothing it
                  indexes lacks a page. A one-sided "every index target exists" check cannot
                  see a page that shipped without ever being indexed, so it is not a control.
An index with no site hrefs at all is reported as every page missing, never as clean.
Remote, data:, anchor-only and mailto: references are skipped; docs/llms-full.txt is a text
bundle with no server surface, so its mirrored hrefs are not graded.

Usage
  check_docs_assets.py [--docs DIR]    exit 1, listing each unresolved reference
"""
import argparse
import pathlib
import posixpath
import re
import sys

# Where the committed docs are published; the Pages build turns each docs/*.md into this.
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold/'


def pages(docs: pathlib.Path):
    """Site-relative page paths the site publishes, derived from the sources on disk.

    Subdirectory pages publish under their subdirectory: docs/plain-english/x.md
    becomes plain-english/x.html.
    """
    return {p.relative_to(docs).with_suffix('.html').as_posix()
            for p in docs.rglob('*.md')} | {'index.html'}


def broken(docs: pathlib.Path):
    """Unresolved image and page references, as '<page>: <ref> (<why>)'."""
    pub = pages(docs)
    out = []
    for p in sorted(list(docs.rglob('*.md')) + [docs / 'index.html']):
        if not p.is_file():
            continue
        t = p.read_text()
        rel = p.relative_to(docs).as_posix()
        base = posixpath.dirname(rel)  # a subdirectory page resolves refs against itself
        imgs = (re.findall(r'!\[[^\]]*\]\(([^)\s]+)', t)
                + re.findall(r'<img[^>]*\bsrc="([^"]+)"', t))
        for r in imgs:
            if r.startswith(('http://', 'https://', 'data:', '/')):
                continue
            tgt = posixpath.normpath(posixpath.join(base, r))
            if tgt.startswith('..'):
                out.append(f'{rel}: {r} (escapes docs/)')
            elif not (docs / tgt).exists():
                out.append(f'{rel}: {r} (no asset under docs/)')
        hrefs = ([m for m in re.findall(r'(?<!!)\[[^\]]*\]\(([^)\s]+)\)', t) if not m.startswith('!')]
                 + re.findall(r'\shref="([^"]+)"', t))
        for r in hrefs:
            if r.startswith(('http://', 'https://', 'data:', '#', 'mailto:', '/')):
                continue
            name = r.split('#')[0]
            if not name:
                continue
            tgt = posixpath.normpath(posixpath.join(base, name))
            if tgt in pub:
                continue
            if tgt.endswith('.md'):
                out.append(f'{rel}: {r} (the site serves {tgt[:-3]}.html, never {tgt})')
            elif tgt.startswith('..'):
                out.append(f'{rel}: {r} (escapes docs/)')
            elif not (docs / tgt).exists():
                out.append(f'{rel}: {r} (no page or asset under docs/)')
    return out


def index_gaps(docs: pathlib.Path):
    """(indexed with no page, published but unindexed) for docs/llms.txt."""
    pub = pages(docs)
    llms = docs / 'llms.txt'
    if not llms.is_file():
        return [], sorted(pub) + ['llms.txt is missing']
    hrefs = set(re.findall(re.escape(SITE) + r'([A-Za-z0-9._/-]+)', llms.read_text()))
    if not hrefs:
        return [], sorted(pub)
    return sorted(hrefs - pub), sorted(pub - hrefs)


def main():
    ap = argparse.ArgumentParser(description='fail when a docs page references a missing asset, '
                                             'hrefs a page the site does not serve, or an index '
                                             'that has drifted from the pages')
    ap.add_argument('--docs', default=str(pathlib.Path(__file__).resolve().parents[2] / 'docs'))
    a = ap.parse_args()
    docs = pathlib.Path(a.docs)
    bad = broken(docs)
    for b in bad:
        print(f'unresolved reference: {b}')
    phantom, missing = index_gaps(docs)
    for h in phantom:
        print(f'index phantom: llms.txt indexes {h} but no page publishes it')
    for h in missing:
        print(f'index gap: {h} is published but llms.txt does not index it')
    n = sum(1 for p in list(docs.glob('*.md')) + [docs / 'index.html'] if p.is_file())
    fails = len(bad) + len(phantom) + len(missing)
    print(f'check_docs_assets: {"BROKEN" if fails else "ok"} ({n} pages, {fails} unresolved)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
