#!/usr/bin/env python3
"""bundle_docs.py - regenerate docs/llms-full.txt from the docs pages on disk.

Why this exists: `llms-full.txt` is the single-file copy the agent-facing index points
at. Bodies appended to it by hand drift, and the drift is silent: the bundle keeps
asserting an older page body than the page it claims to contain. This rebuilds the whole
bundle from the pages and can run as a staleness gate.

Contract
  - every `docs/**/*.md` appears exactly once, in ORDER; a page missing from ORDER or a
    stale entry is a hard failure, never a silent skip;
  - section framing is byte-identical to the historical bundle: 80 `=` rules around a
    `FILE: docs/<name>` line, three blank lines after the header and between sections;
  - `--check` writes nothing and exits 1 when the bundle on disk differs from the
    rebuild, so a gate can catch an edited page with an un-regenerated bundle.

Modes
  bundle_docs.py [--docs DIR] [--check]
"""
import argparse
import pathlib
import sys

ORDER = ['engineering/bl-narrowband-120ly-feasibility.md', 'plain-english/bl-narrowband-120ly-feasibility.md', 'engineering/askap-stokesv-a1-preflight.md', 'plain-english/askap-stokesv-a1-preflight.md', 'engineering/earth-radio-observability-manifest.md', 'plain-english/earth-radio-observability-manifest.md', 'engineering/hi21cm-dwarf-kinematics-audit.md', 'plain-english/hi21cm-dwarf-kinematics-audit.md', 'engineering/chime-frb-cat2-repeater-audit.md', 'plain-english/chime-frb-cat2-repeater-audit.md', 'architecture.md', 'compaction-sieve.md', 'attractors.md', 'workstation.md',
         'projects.md', 'theory.md', 'influences.md', 'omp-governance.md', 'gate-contracts.md',
'mutant-gates.md',
         'cfs-gate4.md', 'chemgym-v2.md', 'cfs-g5.md', 'cfs-g6.md', 'cfs-g9.md', 'radio-guppi.md', 'radio-rrat.md', 'radio-mdwarf.md', 'radio-scint.md',
    'euclid-lenses.md', 'spherex-ice.md',
    'pilots.md',
    'plain-english/six-pilots-overview.md', 'plain-english/euclid-dr1.md',
    'plain-english/spherex-dr1.md', 'plain-english/vg2-uranus-pra.md',
    'plain-english/lotss-dr3-low.md', 'plain-english/seam-01.md',
    'plain-english/seam-02.md',
    'plain-english/seti-plasma.md',
    'plain-english/seti-exoipm-opendata.md',
           'plain-english/milkyway-21cm-rotation-curve.md',
           'plain-english/galaxy-morphology-gradcam.md',
           'plain-english/seti-broadband-far-bakeoff.md',
           'plain-english/commensal-pointing-rfi-ranker.md',
    'plain-english/commensal-pointing-rfi-generalization.md',
    'plain-english/htru2-pulsar-governance.md',
    'plain-english/vectorfall-promotion-gate.md',
    'plain-english/chime-frb-cat2-repeater-governance.md',
    'plain-english/askap-racs-low2-stokesv-governance.md',
    'plain-english/tess-toi-gaia-dr4-governance.md',
    'engineering/vg2-pra.md', 'engineering/lotss-dr3.md', 'engineering/seam-01.md',
    'engineering/seam-02.md', 'engineering/seti-plasma.md',
    'engineering/seti-exoipm-opendata.md',
              'engineering/milkyway-21cm-rotation-curve.md',
              'engineering/galaxy-morphology-gradcam.md',
              'engineering/seti-broadband-far-bakeoff.md',
              'engineering/commensal-pointing-rfi-ranker.md',
    'engineering/commensal-pointing-rfi-generalization.md',
    'engineering/htru2-pulsar-governance.md',
    'engineering/vectorfall-promotion-gate.md',
    'engineering/chime-frb-cat2-repeater-governance.md',
    'engineering/askap-racs-low2-stokesv-governance.md',
    'engineering/tess-toi-gaia-dr4-governance.md',
    'engineering/six-pilots-audit.md',
    'plain-english/omp-radio-to-optical-transfer.md',
    'engineering/omp-radio-to-optical-transfer.md',
    'plain-english/askap-multiband-stokesv-audit.md',
    'engineering/askap-multiband-stokesv-audit.md',
    'plain-english/askap-120ly-earth-feasibility.md',
    'engineering/askap-120ly-earth-feasibility.md']
SEP = '=' * 80
HEADER = '# OMP Governance Scaffold \u2014 Complete Documentation Bundle (llms-full.txt)\n\n\n'


def build(docs: pathlib.Path) -> str:
    present = sorted(p.relative_to(docs).as_posix() for p in docs.rglob('*.md'))
    missing = [n for n in present if n not in ORDER]
    absent = [n for n in ORDER if n not in present]
    if missing or absent:
        sys.exit(f'bundle_docs: ORDER out of sync: unlisted={missing} missing={absent}')
    out = [HEADER]
    for name in ORDER:
        body = (docs / name).read_text().rstrip('\n')
        out.append(f'{SEP}\nFILE: docs/{name}\n{SEP}\n\n\n{body}\n\n\n')
    return ''.join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description='rebuild docs/llms-full.txt from docs/*.md')
    ap.add_argument('--docs', default=str(pathlib.Path(__file__).resolve().parents[2] / 'docs'))
    ap.add_argument('--check', action='store_true', help='fail instead of writing when stale')
    a = ap.parse_args()
    docs = pathlib.Path(a.docs)
    target = docs / 'llms-full.txt'
    new = build(docs)
    old = target.read_text() if target.exists() else ''
    if new == old:
        print(f'bundle_docs: current ({len(old)} bytes)')
        return 0
    if a.check:
        print(f'bundle_docs: STALE ({len(old)} bytes on disk, {len(new)} bytes rebuilt)')
        return 1
    target.write_text(new)
    print(f'bundle_docs: wrote {target} {len(new)} bytes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
