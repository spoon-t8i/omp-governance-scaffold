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
  - --check writes nothing and exits 1 with STALE lines; --emit prints the block;
    --sync refreshes the vendored snapshot from the live campaign repo, re-pins
    SHA256SUMS and refreshes docs/assets - the only arm that writes.

Modes
  radio_docs_check.py [--docs DIR] [--vendor DIR] [--live DIR]
                      [--check|--emit|--verify-vendor|--sync]
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import sys

BEGIN = '<!-- BEGIN GENERATED: radio-multiband -->'
END = '<!-- END GENERATED: radio-multiband -->'
BANDS = ('l', 's', 'c', 'x')
FIGURES = ('gbt_multiband_rfi_atlas.png', 'gbt_multiband_radiometer_efficiency.png')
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


def build_block(vendor: pathlib.Path) -> str:
    atlas = json.loads((vendor / 'receipts' / 'gbt_multiband_atlas.json').read_text())
    bands = {}
    for b in BANDS:
        bands[b.upper()] = json.loads(
            (vendor / 'receipts' / f'gbt_multiband_{b}.json').read_text())
    digests = figure_digests(vendor)
    rows = []
    for name in atlas['ranking']['f_clean']:
        r = next(x for x in atlas['bands'] if x['band'] == name)
        ratio = ('n/a' if not r.get('allan_at_1s') or not r.get('cadence_allan_at_300s')
                 else '%.2f' % (r['cadence_allan_at_300s'] / r['allan_at_1s']))
        slot = r.get('top_rfi_span')
        slot = ('n/a' if not slot
                else '%.1f-%.1f MHz (%.1f dB)' % (slot['f_lo_MHz'], slot['f_hi_MHz'],
                                                  slot['peak_excursion_dB']))
        rows.append('| %s | %.1f-%.1f | %.4f | %.5f | %.6f | %.2f | %s | %s | %s |' % (
            LABELS.get(name, name), r['f_lo_MHz'], r['f_hi_MHz'], r['f_clean'],
            r['sigma_emp_pct'], r['sigma_th_pct'], r['eta_th'], ratio, slot,
            bracket(r, bands.get(name))))
    lines = ['| receiver | delivered MHz | f_clean | sigma_emp % | sigma_th % | eta_th '
             '| Allan 300 s / 1 s | strongest RFI slot | equal-gain bracket |',
             '|---|---|---|---|---|---|---|---|---|'] + rows
    for fig in FIGURES:
        lines.append(f'<!-- figure sha256 {fig} {digests[fig]} -->')
    return '\n'.join(lines)


def wrap(block: str) -> str:
    return f'{BEGIN}\n{block}\n{END}'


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


def sync(vendor: pathlib.Path, docs: pathlib.Path, live: pathlib.Path) -> int:
    src_r, src_a = live / 'receipts', live / 'docs' / 'radio_guppi'
    for src_rel, _ in DOCS_FILES:
        if not (src_a / src_rel).exists():
            sys.exit(f'sync: live campaign is missing {src_a / src_rel}')
    for rel in RECEIPTS:
        if not (src_r / rel).exists():
            sys.exit(f'sync: live campaign is missing {src_r / rel}')
    (vendor / 'receipts').mkdir(parents=True, exist_ok=True)
    (vendor / 'assets').mkdir(parents=True, exist_ok=True)
    for rel in RECEIPTS:
        shutil.copyfile(src_r / rel, vendor / 'receipts' / rel)
    for src_rel, dst_rel in DOCS_FILES:
        shutil.copyfile(src_a / src_rel, vendor / dst_rel)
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
    return check(docs, vendor)


if __name__ == '__main__':
    sys.exit(main())
