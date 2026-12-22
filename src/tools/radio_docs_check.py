#!/usr/bin/env python3
# spine-gate: --check
"""radio_docs_check.py - the L/S/C/X receiver atlas in docs/radio-guppi.md cannot rot.

Why: section 9 of docs/radio-guppi.md publishes numerals (delivered span, f_clean,
sigma_emp, sigma_th, eta_th, the 300 s / 1 s Allan ratio, the strongest RFI slot and the
equal-gain-bracket verdict) that belong to the campaign receipts, vendored under
harness/vendor/radio_guppi/. No generator in this repo writes that section, so every rot
class is silent: a numeral hand-edited into the page, a campaign re-run whose new
sigma_emp never reached it (the delivered-header re-hash moved sigma_emp and f_clean for
all four bands), a re-rendered figure still quoted under the old digest. This tool
re-derives the marked block from the vendored receipts and refuses ANY difference.

A receipt on disk is not a published fact. The same page is also served, and the publish step
has its own silent rot class: the source blob can lag HEAD, the built page can lag the source,
and a block can be correct as markdown yet fail to publish as a table - the band-atlas table
glued straight under its BEGIN marker was served as a literal pipe paragraph, every numeral
visible and none of it a table, while every offline check in this file stayed green. Two
repairs, both graded: the block is an HTML <table>, which every markdown engine passes through
verbatim instead of re-parsing, and --check grades the marker WRAPPING, because a raw-HTML
comment starts no markdown block under itself. --verify-live refetches the published page and
grades it: the source blob at the published ref, the rendered table rows, and the two served
figure digests.

Contract
  - the block sits between  <!-- BEGIN GENERATED: radio-multiband -->  and
    <!-- END GENERATED: radio-multiband -->, the same marker grammar
    make_docs_pages.py uses, so one convention covers every machine-written region;
  - every numeral and every verdict in the block is computed here from the vendored
    receipts: the page is never an input to the numbers it prints;
  - the two figure digests quoted inside the block must equal the vendored
    gbt_multiband_figure_hashes.sha256 entries AND the bytes of the published PNGs under
    docs/assets/, so a re-rendered figure fails the page instead of shipping a stale
    digest next to the new picture;
  - the equal-gain verdict is the campaign's own rule, restated here as data: the two
    OFF scans bracket the ON scan in level (within +/-15 %) and in successive-difference
    noise (spread <= 1.10x) only then does a cadence-scale Allan number read as gain
    drift;
  - the block sits between blank lines inside its markers exactly as wrap() emits it, with a
    blank line above BEGIN as well: that spacing is load-bearing, and --check refuses a block
    glued to either marker even though its bytes between the markers are identical;
  - --verify-live never writes: it compares the host against HEAD. rc 0 = published and
    equal, rc 1 = drift, rc 3 = not graded (no network, or HEAD is not yet the published
    ref, i.e. a push in flight - INFO, never a FAIL). A ?v=<sha> query defeats the ten-minute
    Pages CDN cache; a Pages rebuild can still lag a push by a minute, so grade after it;
  - --check writes nothing and exits 1 with STALE lines; --emit prints the block;
    --sync refreshes the vendored snapshot from the live campaign repo, re-pins
    SHA256SUMS and refreshes docs/assets - the only arm that writes.

Modes
  radio_docs_check.py [--docs DIR] [--vendor DIR] [--live DIR]
                      [--check|--emit|--verify-vendor|--sync|--verify-live]
                      [--live-file F] [--live-ref SHA] [--live-timeout S]

Self-test (deterministic, no network)
  --verify-live --live-file <HTML render of the page's generated block> -> LIVE-OK    exit 0
  --verify-live --live-file the same with one cell perturbed            -> LIVE-DRIFT exit 1
"""
import argparse
import hashlib
import html
import html.parser
import json
import pathlib
import shutil
import subprocess
import sys
import urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import scrub_bytes  # noqa: E402  one privacy rule, graded once

BEGIN = '<!-- BEGIN GENERATED: radio-multiband -->'
END = '<!-- END GENERATED: radio-multiband -->'
BANDS = ('l', 's', 'c', 'x')
FIGURES = ('gbt_multiband_rfi_atlas.png', 'gbt_multiband_radiometer_efficiency.png')
PAGE = 'docs/radio-guppi.md'
RAW = 'https://raw.githubusercontent.com/spoon-t8i/omp-governance-scaffold'
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold'
RECEIPTS = (['gbt_multiband_atlas.json', 'gbt_multiband_prereg.json']
            + [f'gbt_multiband_{b}.json' for b in BANDS]
            # The delivered-header re-hash receipts and the header lock/reprobe pair are the
            # evidence section 10 cites, so they travel with the snapshot: completeness is
            # this list, not a count someone remembered to update.
            + [f'gbt_multiband_{b}_rehash.json' for b in BANDS]
            + ['gbt_multiband_header_lock.json', 'gbt_multiband_header_reprobe.json'])
RECEIPTS += [f'{r}.sha256' for r in RECEIPTS if r.endswith('.json')]
# (live campaign path under docs/radio_guppi/, vendored name): the campaign keeps the
# figure digests beside the figures, the vendored bundle keeps them at its root.
DOCS_FILES = [('README.md', 'README.md'),
              ('artifact_hashes.sha256', 'artifact_hashes.sha256'),
              ('assets/gbt_multiband_figure_hashes.sha256', 'gbt_multiband_figure_hashes.sha256')]
LABELS = {'3I/ATLAS-7.3GHz-anchor': '3I/ATLAS blc26 anchor'}
# The nine columns, in published order. One list serves three jobs: the header cells, the
# rendered-row expectation and the column count every data row must match.
COLS = ('receiver', 'delivered MHz', 'f_clean', 'sigma_emp %', 'sigma_th %', 'eta_th',
        'Allan 300 s / 1 s', 'strongest RFI slot', 'equal-gain bracket')


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bracket(row: dict, band_receipt: dict) -> str:
    """The campaign's own equal-gain test, expressed as data, not prose."""
    if band_receipt is None:
        return 'n/a (single-beam rawspec)'
    gs = band_receipt['gain_stability']
    level = gs['off_after_over_off_before']
    spread = gs['sigma_spread']
    if abs(level - 1.0) > 0.15:
        return f'no (level {level:.3f}, noise {spread:.2f}x)'
    if spread > 1.10:
        return f'level yes, OFF noise {spread:.2f}x -> no'
    return f'yes ({spread:.2f}x)'


def figure_digests(vendor: pathlib.Path) -> dict:
    """{name: sha256} from the campaign's own pinned figure hash file."""
    out = {}
    for line in (vendor / 'gbt_multiband_figure_hashes.sha256').read_text().splitlines():
        line = line.strip()
        if line:
            digest, _, name = line.partition('  ')
            out[name.strip()] = digest.strip()
    return out


def atlas_cells(vendor: pathlib.Path) -> list[list[str]]:
    """The nine plain-text cells per receiver, ranked by f_clean exactly as the atlas ranks its
    bands. One derivation for both surfaces: build_block() renders these into the page and
    expected_rows() grades the published render against them."""
    atlas = json.loads((vendor / 'receipts' / 'gbt_multiband_atlas.json').read_text())
    bands = {}
    for b in BANDS:
        bands[b.upper()] = json.loads(
            (vendor / 'receipts' / f'gbt_multiband_{b}.json').read_text())
    rows = []
    for name in atlas['ranking']['f_clean']:
        r = next(x for x in atlas['bands'] if x['band'] == name)
        ratio = ('n/a' if not r.get('allan_at_1s') or not r.get('cadence_allan_at_300s')
                 else '%.2f' % (r['cadence_allan_at_300s'] / r['allan_at_1s']))
        slot = r.get('top_rfi_span')
        slot = ('n/a' if not slot
                else '%.1f-%.1f MHz (%.1f dB)' % (slot['f_lo_MHz'], slot['f_hi_MHz'],
                                                  slot['peak_excursion_dB']))
        rows.append([LABELS.get(name, name),
                     '%.1f-%.1f' % (r['f_lo_MHz'], r['f_hi_MHz']),
                     '%.4f' % r['f_clean'], '%.5f' % r['sigma_emp_pct'],
                     '%.6f' % r['sigma_th_pct'], '%.2f' % r['eta_th'],
                     ratio, slot, bracket(r, bands.get(name))])
    return rows


def build_block(vendor: pathlib.Path) -> str:
    """The machine-owned region, as an HTML table rather than a markdown pipe table.

    Measured on the served page: a pipe table between the GENERATED markers is published as one
    literal paragraph - header row, |-|-| separator and all, dashes folded to em dashes - because
    the block that follows a raw-HTML comment is never re-entered as markdown. Every numeral then
    reaches the page and none of it is a table, which no offline check can see. Raw HTML is the
    one form every markdown engine emits verbatim, so the table itself is what renders.
    """
    digests = figure_digests(vendor)

    def tr(cols, tag):
        return ('<tr>' + ''.join(f'<{tag}>{html.escape(c, quote=False)}</{tag}>'
                                 for c in cols) + '</tr>')

    lines = ['<table>', '<thead>' + tr(COLS, 'th') + '</thead>', '<tbody>']
    lines += [tr(row, 'td') for row in atlas_cells(vendor)]
    lines += ['</tbody>', '</table>']
    lines += [f'<!-- figure sha256 {fig} {digests[fig]} -->' for fig in FIGURES]
    return '\n'.join(lines)


def wrap(block: str) -> str:
    # The blank lines are load-bearing, not cosmetics: the block is raw HTML, and raw HTML glued
    # under a comment or onto a prose line is not guaranteed its own block, so the spacing is
    # part of what makes the table render. check() grades this exact wrapping on the page.
    return f'{BEGIN}\n\n{block}\n\n{END}'


def page_region(page: str) -> str:
    if BEGIN not in page or END not in page:
        sys.exit('STALE radio-multiband: the markers are missing from the page')
    return page.split(BEGIN, 1)[1].split(END, 1)[0].strip('\n')


def check(docs: pathlib.Path, vendor: pathlib.Path) -> int:
    page = (docs / 'radio-guppi.md').read_text()
    want = build_block(vendor)
    have = page_region(page)
    bad = []
    if have != want:
        for i, (h, w) in enumerate(zip(have.splitlines(), want.splitlines())):
            if h != w:
                bad.append(f'STALE line {i}: page   {h}\n              receipts {w}')
        if len(have.splitlines()) != len(want.splitlines()):
            bad.append(f'STALE row count: page {len(have.splitlines())} '
                       f'vs receipts {len(want.splitlines())}')
    else:
        # Identical bytes between the markers: now grade the wrapping, since that is what
        # decides whether a reader ever sees a table.
        if not page.split(BEGIN, 1)[0].endswith('\n\n') or wrap(want) not in page:
            bad.append('STALE spacing: the generated block must sit between blank lines inside '
                       'its markers, exactly as wrap() emits it, or the band-atlas table is '
                       'published as a literal paragraph instead of a table')
    digests = figure_digests(vendor)
    for fig in FIGURES:
        for root, tag in ((vendor / 'assets', 'vendored'), (docs / 'assets', 'published')):
            p = root / fig
            if not p.exists():
                bad.append(f'STALE {tag} figure absent: {p}')
            elif sha256(p) != digests[fig]:
                bad.append(f'STALE {tag} figure bytes != pinned digest: {p}')
        if f'digest {digests[fig]}' not in have and digests[fig] not in have:
            bad.append(f'STALE page does not quote the pinned digest for {fig}')
    for bad_line in bad:
        print(bad_line)
    if bad:
        print(f'radio_docs_check: {len(bad)} stale item(s)')
        return 1
    print('radio_docs_check: page section 9 matches the vendored receipts and figures')
    return 0


class _Rows(html.parser.HTMLParser):
    """Every rendered table row as whitespace-collapsed cell texts. A page that publishes the
    atlas as a paragraph yields no rows: that is the finding, not a parsing miss."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._cells: list[str] = []
        self._buf: list[str] = []
        self._in_row = self._in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self._in_row, self._cells = True, []
        elif tag in ('td', 'th') and self._in_row:
            self._in_cell, self._buf = True, []

    def handle_data(self, data):
        if self._in_cell:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self._in_cell:
            self._cells.append(' '.join(''.join(self._buf).split()))
            self._in_cell = False
        elif tag == 'tr' and self._in_row:
            if self._cells:
                self.rows.append(self._cells)
            self._in_row = False


def expected_rows(vendor: pathlib.Path) -> list[list[str]]:
    """Header plus data rows as plain-text cells: every one of these must appear in the
    published page\u2019s rendered <table>, cell for cell. Same derivation as the block, so no
    hand-written table on the page can satisfy the live arm."""
    return [list(COLS), *atlas_cells(vendor)]


def _git(root: pathlib.Path, *args: str):
    """stdout of a git command at root, or None if git itself refuses (no repo, no network)."""
    try:
        r = subprocess.run(('git', *args), cwd=root, capture_output=True, timeout=60)
    except OSError:
        return None
    return r.stdout.decode(errors='replace').strip() if r.returncode == 0 else None


def _git_blob(root: pathlib.Path, *args: str):
    """Raw stdout bytes of a git command, or None if git refuses. _git strips, which is right
    for a sha and fatal for comparing a file: every page ends in a newline, so a stripped
    `git show HEAD:page` never equals the file on disk and the clean-tree guard fails on every
    clean tree - a permanent false LIVE-DRIFT that reads like a real publish defect."""
    try:
        r = subprocess.run(('git', *args), cwd=root, capture_output=True, timeout=60)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _fetch(url: str, timeout: int):
    """Body bytes at url, or None on any transport or HTTP failure. Unreachable is a skip,
    never a drift finding - that is what makes this row safe to leave permanently wired."""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'radio-docs-gate'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read() if r.status == 200 else None
    except Exception:
        return None


def _grade_rows(body: bytes, vendor: pathlib.Path) -> list[str]:
    """Served bytes -> rendered rows -> compared with the rows derived from the receipts. Zero
    rows is the loudest finding a page can give: the block reached the host and no markdown
    engine made a table of it."""
    parser = _Rows()
    parser.feed(body.decode(errors='replace'))
    bad = []
    for want in expected_rows(vendor):
        if want not in parser.rows:
            bad.append('LIVE-DRIFT the served page does not render the row '
                       + ' | '.join(want))
    if not parser.rows:
        bad.append('LIVE-DRIFT the served page renders no table rows at all: the generated '
                   'block reached the host as text and no markdown engine made a table of it')
    return bad


def verify_live(docs: pathlib.Path, vendor: pathlib.Path, page_file: str = '',
                ref: str = '', timeout: int = 30) -> int:
    """Grade what the host serves, not what the receipts claim: HEAD\u2019s source blob, the
    published page\u2019s rendered table rows against the rows derived from the vendored
    receipts, and both served figures against the pinned PNG digests.

    --live-file grades a local copy against the page under --docs instead of the network, so
    the arm has a deterministic self-test; the network arm compares that page with HEAD\u2019s
    committed copy first, so a dirty working tree cannot certify a page the host never saw.
    """
    page_md = (docs / 'radio-guppi.md').read_bytes()
    if page_file:
        # Offline self-test: grade this file AS the served page. Deliberately not a byte
        # comparison with the markdown source - the source stays correct in exactly the failure
        # this arm exists for, so only the rendered rows count.
        bad = _grade_rows(pathlib.Path(page_file).read_bytes(), vendor)
        for line in bad:
            print(f'radio_docs_check: {line}')
        if bad:
            print(f'radio_docs_check: {len(bad)} live item(s)')
            return 1
        print('radio_docs_check: LIVE-OK the served-page copy renders every band-atlas row '
              'derived from the vendored receipts')
        return 0

    root = docs.resolve().parent
    head_sha = _git(root, 'rev-parse', 'HEAD')
    published = (ref or _git(root, 'ls-remote', 'origin', 'refs/heads/main') or '')
    published = published.split('\t')[0].strip()
    committed = _git_blob(root, 'show', f'HEAD:{PAGE}')
    if not head_sha or not published or committed is None:
        print('radio_docs_check: LIVE-SKIP no HEAD sha, no published ref or no git repo')
        return 3
    if committed != page_md:
        print('radio_docs_check: LIVE-DRIFT the page under grading is not HEAD\u2019s copy '
              '(grade a clean tree, or commit the repair first)')
        return 1
    if published != head_sha:
        # The host publishes another commit. Grading HEAD\u2019s expectations against that
        # build would report a FAIL for a push still in flight: INFO, and re-run once it lands.
        print(f'radio_docs_check: LIVE-PENDING published {published[:8]} != HEAD {head_sha[:8]}')
        return 3

    bad, skip = [], ''
    blob = _fetch(f'{RAW}/{published}/{PAGE}', timeout)
    if blob is None:
        skip = f'cannot fetch {RAW}/{published}/{PAGE}'
    elif blob != page_md:
        bad.append(f'LIVE-DRIFT the source blob at {published[:8]} is not HEAD\u2019s page')
    body = _fetch(f'{SITE}/radio-guppi.html?v={published}', timeout)
    if body is None:
        skip = skip or 'cannot fetch the served page (offline, or the Pages rebuild is behind)'
    else:
        bad += _grade_rows(body, vendor)
    digests = figure_digests(vendor)
    for fig in FIGURES:
        asset = _fetch(f'{SITE}/assets/{fig}?v={published}', timeout)
        if asset is None:
            skip = skip or f'cannot fetch the served figure {fig}'
        elif hashlib.sha256(asset).hexdigest() != digests[fig]:
            bad.append(f'LIVE-DRIFT the served {fig} is not the pinned digest '
                       f'{digests[fig][:12]}')
    for line in bad:
        print(f'radio_docs_check: {line}')
    if bad:
        print(f'radio_docs_check: {len(bad)} live item(s)')
        return 1
    if skip:
        print(f'radio_docs_check: LIVE-SKIP {skip} -> not graded')
        return 3
    print(f'radio_docs_check: LIVE-OK {published[:8]} serves HEAD\u2019s source, the rendered '
          f'band-atlas table and both pinned figure digests')
    return 0


def verify_vendor(vendor: pathlib.Path) -> int:
    """The vendored snapshot must stand on its own: every receipt the page cites is present,
    parses and carries payload, and every vendored figure equals its pinned digest. Section 9
    re-derives from these files, so an absent, empty or truncated copy has to fail here rather
    than let the table agree with nothing."""
    bad = []
    for rel in RECEIPTS:
        p = vendor / 'receipts' / rel
        if not p.exists():
            bad.append(f'MISSING receipt: {p}')
            continue
        text = p.read_text()
        if not text.strip():
            bad.append(f'EMPTY receipt: {p}')
        elif rel.endswith('.json') and not json.loads(text):
            bad.append(f'EMPTY payload: {p}')
    for _, dst in DOCS_FILES:
        p = vendor / dst
        if not p.exists() or not p.read_text().strip():
            bad.append(f'MISSING or empty docs artifact: {p}')
    digests = (figure_digests(vendor)
               if (vendor / 'gbt_multiband_figure_hashes.sha256').exists() else {})
    for fig in FIGURES:
        p = vendor / 'assets' / fig
        if not p.exists():
            bad.append(f'MISSING vendored figure: {p}')
        elif digests.get(fig) != sha256(p):
            bad.append(f'STALE vendored figure bytes != pinned digest: {p}')
    for line in bad:
        print(line)
    if bad:
        print(f'radio_docs_check: {len(bad)} incomplete item(s)')
        return 1
    print(f'radio_docs_check: vendored snapshot complete ({len(RECEIPTS)} receipt files, '
          f'{len(FIGURES)} figures)')
    return 0


def copy_scrubbed(src: pathlib.Path, dst: pathlib.Path) -> None:
    # Copy a campaign artifact in, machine-local identity scrubbed. A receipt records how
    # the operator ran the campaign, so the live tree legitimately holds /home/<user>/...
    # inputs the published snapshot must not; a raw copy re-introduces the leak on the
    # next --sync-radio, and those bytes would then fail the row that scans every vendored
    # byte. Figures stay raw: the scanner skips binaries, and rewriting PNG bytes is worse.
    dst.write_bytes(scrub_bytes(src.read_bytes())[0])


def sync(vendor: pathlib.Path, docs: pathlib.Path, live: pathlib.Path) -> int:
    src_r, src_a = live / 'receipts', live / 'docs' / 'radio_guppi'
    for src_rel, _ in DOCS_FILES:
        if not (src_a / src_rel).exists():
            sys.exit(f'sync: live campaign is missing {src_a / src_rel}')
    for rel in RECEIPTS:
        if not (src_r / rel).exists():
            sys.exit(f'sync: live campaign is missing {src_r / rel}')
    receipts_dir = vendor / 'receipts'
    receipts_dir.mkdir(parents=True, exist_ok=True)
    (vendor / 'assets').mkdir(parents=True, exist_ok=True)
    for rel in RECEIPTS:
        copy_scrubbed(src_r / rel, vendor / receipts_dir / rel)
    for src_rel, dst_rel in DOCS_FILES:
        copy_scrubbed(src_a / src_rel, vendor / dst_rel)
    (docs / 'assets').mkdir(parents=True, exist_ok=True)
    for fig in FIGURES:
        shutil.copyfile(src_a / 'assets' / fig, vendor / 'assets' / fig)
        shutil.copyfile(src_a / 'assets' / fig, docs / 'assets' / fig)
    # The page's derived region is rebuilt from the refreshed receipts: the prose around it
    # is hand-written and stays untouched, so --sync can only ever move the machine-owned block.
    page = (docs / 'radio-guppi.md').read_text()
    if BEGIN not in page or END not in page:
        sys.exit(f'sync: {docs / "radio-guppi.md"} carries no radio-multiband markers')
    head, rest = page.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    refreshed = head + wrap(build_block(vendor)) + tail
    if refreshed != page:
        (docs / 'radio-guppi.md').write_text(refreshed)
    # Both manifests are pinned AFTER the copies: SHA256SUMS.assets is repo-root-relative so
    # the published bytes carry their own digest, and the vendor manifest then covers it too
    # (only SHA256SUMS itself stays out, since it cannot contain its own hash).
    am = vendor / 'SHA256SUMS.assets'
    am.write_text(''.join(f'{sha256(docs / "assets" / fig)}  docs/assets/{fig}\n'
                          for fig in FIGURES))
    files = sorted(str(p.relative_to(vendor)) for p in vendor.rglob('*')
                   if p.is_file() and p.name != 'SHA256SUMS')
    (vendor / 'SHA256SUMS').write_text(
        ''.join(f'{sha256(vendor / f)}  {f}\n' for f in files))
    print(f'radio_docs_check: vendored {len(files)} file(s) under {vendor}, '
          f'figures published under {docs / "assets"}, page table refreshed')
    return 0


def main() -> int:
    here = pathlib.Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--docs', default=str(here / 'docs'))
    ap.add_argument('--vendor', default=str(here / 'harness' / 'vendor' / 'radio_guppi'))
    ap.add_argument('--live', default=str(pathlib.Path.home() / 'Projects' / 'guppi_probe'))
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='gate: fail instead of writing')
    mode.add_argument('--emit', action='store_true', help='print the derived block')
    mode.add_argument('--verify-vendor', action='store_true',
                      help='prove the vendored snapshot is complete and non-empty')
    mode.add_argument('--sync', action='store_true', help='refresh vendor + docs/assets')
    mode.add_argument('--verify-live', action='store_true',
                      help='refetch the published page and grade it against HEAD')
    ap.add_argument('--live-file', default='',
                    help='grade this file as the served page (offline self-test)')
    ap.add_argument('--live-ref', default='', help='published ref, else git ls-remote origin')
    ap.add_argument('--live-timeout', type=int, default=30, help='per-fetch budget in seconds')
    a = ap.parse_args()
    docs, vendor = pathlib.Path(a.docs), pathlib.Path(a.vendor)
    if a.sync:
        return sync(vendor, docs, pathlib.Path(a.live).expanduser())
    if not (vendor / 'receipts' / 'gbt_multiband_atlas.json').exists():
        sys.exit(f'radio_docs_check: no vendored atlas under {vendor} (run --sync)')
    if a.verify_vendor:
        return verify_vendor(vendor)
    if a.emit:
        print(wrap(build_block(vendor)))
        return 0
    if a.verify_live:
        return verify_live(docs, vendor, a.live_file, a.live_ref, a.live_timeout)
    return check(docs, vendor)


if __name__ == '__main__':
    sys.exit(main())
