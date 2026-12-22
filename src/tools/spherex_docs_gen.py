#!/usr/bin/env python3
"""Render docs/spherex-ice.md from the sealed SPHEREx DR1 interstellar-ice pilot.

Every published numeral is re-derived from the receipts vendored under
harness/vendor/spherex_ice_pilot/. The pilot tree itself lives outside the repo
(default ~/tmp/spherex_ice_pilot): --vendor seals a redacted snapshot,
--verify-vendor proves the snapshot still matches the live tree.

Modes:
  --check            vendor integrity + rendered page + generated regions
  --sync-spherex     re-vendor, render page, splice projects.md + llms.txt
  --vendor           seal redacted snapshot from the live pilot tree
  --verify-vendor    re-hash snapshot; cross-check live tree when present
  --emit-facts       print the bound facts as JSON
  --compute-arrays   regenerate the sealed spectral arrays from the live run
  --figures          render the three page figures from the sealed arrays
  --live-file PATH   render from the live pilot tree to --out (no vendor write)
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_scrub import file_leaks  # noqa: E402  one privacy rule, graded once

SCAFFOLD = Path(os.environ.get('OMP_SCAFFOLD')
                or '/home/snoop/Projects/omp-governance-scaffold')
if not (SCAFFOLD / 'docs').is_dir():
    SCAFFOLD = Path(__file__).resolve().parents[2]
DOCS = SCAFFOLD / 'docs'
LIVE = Path(os.environ.get('SPHEREX_PILOT')
            or os.path.expanduser('~/tmp/spherex_ice_pilot'))
RUN_SUB = os.path.join('run', 'spherex-pilot-2026-12-19')
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold/spherex-ice.html'
PAGE = 'spherex-ice.md'
PROJ_TAG = 'spherex-entry'
LLMS_ANCHOR = '- [SPHEREx DR1 Interstellar-Ice Pilot]('
PROJ_ALT = ('SPHEREx DR1 interstellar-ice pilot: a six-band optical-depth detector, '
            'a 1.05M-draw surrogate null and a synthetic-ice ladder on 616 translucent-cloud '
            'sightlines: zero claims.')
LLMS_DESC = ('SPHEREx DR1 interstellar-ice pilot: band-integrated tau on 616 translucent-cloud '
             'sightlines against a 1.05M-draw surrogate null and a synthetic-ice injection '
             'ladder: honest null, sensitivity-limited.')

# receipts sealed into the vendor tree (path inside the pilot -> vendor name)
JSON_NAMES = {
    'spherex_pilot_receipt.json': 'spherex_pilot_receipt.json',
    'budget_receipt.json': 'budget_receipt.json',
    'spherex_verdict.json': 'spherex_verdict.json',
    'detector_run.json': 'detector_run.json',
    'inject.json': 'inject.json',
    'nulls.json': 'nulls.json',
}
LIVE_RUN = os.path.join('run', 'spherex-pilot-2026-12-19')
LIVE_LOG = {
    'logs/intake.log': 'intake.log',
    'logs/fetch_g.log': 'log/fetch_g.log',
    'logs/ice_16.log': 'log/ice_16.log',
    'logs/ice_16b.log': 'log/ice_16b.log',
    'logs/leg2_16.log': 'log/leg2_16.log',
}
FIG_NAMES = {
    'spherex_leg1_h2o.png': 'spherex_leg1_h2o.png',
    'spherex_extrapolation_trap.png': 'spherex_extrapolation_trap.png',
    'spherex_sensitivity_scorecard.png': 'spherex_sensitivity_scorecard.png',
}
RUN_IDS = ('spherex-pilot-2026-12-19',)
PROMPT_NAMES = ('spherex_prompt.txt',)
SCRIPT_NAMES = ('preflight_fetch.py', 'test_preflight_gate.py', 'ice_analysis.py',
                'leg2_analysis.py', 'make_synth.py', 'spherex_harness.py')
PATH_HOSTS = ('/home/snoop', '/root/', 'snoopypub')


def strict(path):
    txt = Path(path).read_text()
    return json.loads(txt, parse_constant=lambda c: (_ for _ in ()).throw(
        ValueError('non-strict JSON constant %r in %s' % (c, path))))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha_tree(root, names=None):
    h = hashlib.sha256()
    root = Path(root)
    for p in sorted(root.rglob('*')):
        if p.is_file() and (names is None or p.name in names):
            h.update(str(p.relative_to(root)).encode())
            h.update(b'\0')
            h.update(p.read_bytes())
            h.update(b'\0')
    return h.hexdigest()


def _vend_text(src):
    """Vendored mirror of a live file: every host path redacted before it ships."""
    return _redact(Path(src).read_text(errors='replace'))


def _redact(text):
    out = re.sub(r'/home/[A-Za-z0-9._-]+', '<path>', text)
    return re.sub(r'/root/', '<path>/', out)


def _live(sub=''):
    p = LIVE / RUN_SUB / sub if sub else LIVE / RUN_SUB
    if not p.is_dir():
        raise SystemExit('ERROR: pilot run tree not found: %s (set SPHEREX_PILOT)' % p)
    return p


def _live_dir():
    if not LIVE.is_dir():
        raise SystemExit('ERROR: pilot tree not found: %s (set SPHEREX_PILOT)' % LIVE)
    return LIVE


def _logs(vroot):
    d = Path(vroot) / 'logs'
    return {name: p.read_text(errors='replace')
            for p in sorted(d.glob('*.log'))
            for name in [p.name[:-4]]}


def sealed_commit():
    """The scaffold commit the vendored snapshot was sealed at, from its own pin.

    Reading live HEAD instead makes the page stale on the next commit: a page that
    pins the commit that built it cannot be checked against itself after it is
    committed, so every control row downstream reports a false drift.
    """
    try:
        return str(json.loads((VROOT / 'pin.json').read_text())['scaffold_commit'])
    except (OSError, KeyError, ValueError):
        return 'unknown'


def scaffold_commit():
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(SCAFFOLD),
                              capture_output=True, text=True).stdout.strip() or 'unknown'
    except OSError:
        return 'unknown'


def read_logs(vroot):
    """Vendored run-log texts, keyed by log name.

    Tallies are NOT harvested from logs: this pilot stamps harness, light-run and mutation
    counts inside the receipt (`verification.harness`), so the receipt is the source of truth
    and a stale or missing log cannot move a number on the page.
    """
    return _logs(vroot)


FACTS = {}
RULES = {}


def add(k, v, src):
    if k in FACTS:
        raise SystemExit('ERROR: duplicate fact key %s' % k)
    FACTS[k] = v
    RULES[k] = src


def N(f, k):
    try:
        return FACTS[k]
    except KeyError:
        raise SystemExit('ERROR: page references unknown fact %r' % k)


def _tau_env(env):
    return '%.2f\\u00b7A_V + %.2f' % (env['slope'], env['intercept'])


def facts(vroot):
    R = strict(Path(vroot) / 'spherex_pilot_receipt.json')
    B = strict(Path(vroot) / 'budget_receipt.json')
    V = strict(Path(vroot) / 'spherex_verdict.json')
    NU = strict(Path(vroot) / 'nulls.json')
    IN = strict(Path(vroot) / 'inject.json')
    DR = strict(Path(vroot) / 'detector_run.json')
    jf = R['verification']
    p = R['premise']
    h = R['headline']
    bud = R['budget']
    syn = R['synthesis']
    ent = json.dumps

    run_id = R['date'] and os.environ.get('SPHEREX_RUN_ID') or RUN_IDS[0]
    add('run-id', run_id, 'vendor manifest run_id')
    add('pilot-date', R['date'], ent('date'))
    add('schema', R['schema'], ent('schema'))
    add('verdict-code', h['verdict_code'], ent('headline.verdict_code'))
    # ---- budget
    spent = int(bud['bytes_spent'])
    if spent != sum(int(e.get('bytes_transferred') or 0) for e in B['entries']
                    if e.get('decision') != 'cap-breach-disclosed'):
        raise SystemExit('ERROR: bytes_spent disagrees with the gate ledger')
    add('bytes-spent', spent, ent('budget.bytes_spent'))
    add('bytes-cap', int(bud['cap_bytes']), ent('budget.cap_bytes'))
    add('bytes-pct', '%.2f%%' % (100.0 * spent / int(bud['cap_bytes'])),
        'bytes_spent / cap_bytes')
    add('bytes-file-cap', int(bud['file_cap_bytes']), ent('budget.file_cap_bytes'))
    add('n-requests', int(bud['n_requests']), ent('budget.n_requests'))
    add('n-refused', int(bud['n_refused']), ent('budget.n_refused'))
    dec = {}
    for e in B['entries']:
        dec[e.get('decision')] = dec.get(e.get('decision'), 0) + 1
    top = max(B['entries'], key=lambda e: int(e.get('bytes_transferred') or 0))
    add('top-transfer', '%s (%s B)' % (top.get('tag'), top.get('bytes_transferred')),
        'max bytes_transferred over budget_receipt entries')
    gc = jf['gate_coverage']
    if len(gc['raw_frames_without_gate_record']) != 0:
        raise SystemExit('ERROR: raw archive frames without a gate record: %s'
                         % gc['raw_frames_without_gate_record'])
    add('n-raw-frames', int(gc['n_raw_archive_frames']), ent('gate_coverage.n_raw_archive_frames'))
    add('ungated-frames', len(gc['raw_frames_without_gate_record']),
        'len(gate_coverage.raw_frames_without_gate_record)')
    add('n-local-derived', int(gc['n_local_derived_files']), ent('gate_coverage.n_local_derived_files'))
    add('sole-http-client', gc['sole_http_client'], ent('gate_coverage.sole_http_client'))
    sb = syn['bytes']
    if int(sb['ungated_bytes']) != 0:
        raise SystemExit('ERROR: %s bytes moved outside the gate' % sb['ungated_bytes'])
    if int(sb['spent']) != spent:
        raise SystemExit('ERROR: synthesis.bytes.spent != budget.bytes_spent')
    add('ungated-bytes', int(sb['ungated_bytes']), ent('synthesis.bytes.ungated_bytes'))
    add('bytes-util', '%.2f%%' % (100.0 * float(sb['utilisation'])), ent('synthesis.bytes.utilisation'))
    # ---- instrument premise
    add('instrument', p['instrument'], ent('premise.instrument'))
    add('collection', p['collection'], ent('premise.collection'))
    add('n-channels-declared', int(p['n_channels_declared']), ent('premise.n_channels_declared'))
    add('resolving-power', p['resolving_power'], ent('premise.resolving_power'))
    add('aperture-arcsec', p['aperture_arcsec'], ent('premise.aperture_arcsec'))
    add('pixel-arcsec', p['pixel_arcsec'], ent('premise.pixel_arcsec'))
    add('band-note', p['band_note'], ent('premise.band_note'))
    bc = p['band_centres_um']
    add('band-centres', ' / '.join('%s %.3f' % (k, bc[k]) for k in sorted(bc)),
        ent('premise.band_centres_um'))
    td = p['tau_definition']
    add('tau-formula', td['formula'], ent('premise.tau_definition.formula'))
    add('tau-cap-d4', td['cap_um']['D4'], ent('premise.tau_definition.cap_um.D4'))
    add('tau-anchor-rule', td['anchor_rule'], ent('premise.tau_definition.anchor_rule'))
    add('tau-cont-degree', td['continuum_polynomial_degree'],
        ent('premise.tau_definition.continuum_polynomial_degree'))
    add('tau-caveat', td['caveat'], ent('premise.tau_definition.caveat'))
    add('kdil', ' / '.join('%s %.4f' % (k, td['k_dilution'][k])
                           for k in sorted(td['k_dilution'])),
        ent('premise.tau_definition.k_dilution'))
    add('k-dilution', td['k_dilution'], ent('premise.tau_definition.k_dilution'))
    # ---- fields / legs
    ar = p['archive']
    add('n-fields', len(ar['fields']), 'len(premise.archive.fields)')
    add('field-px', '%dx%d' % tuple(ar['fields'][0]['shape']), 'premise.archive.fields[0].shape')
    add('pixel-scale', ar['fields'][0]['pixel_scale_arcsec'],
        'premise.archive.fields[0].pixel_scale_arcsec')
    add('f-finite-min', '%.4f' % min(v for f in ar['fields'] for v in f['f_finite'].values()),
        'min over premise.archive.fields[].f_finite[*] (all fields x bands)')
    add('field-sky-d4', ' / '.join('%s %.4f' % (f['box'], f['sky_mjysr']['D4'])
                                   for f in ar['fields'][:4]),
        'premise.archive.fields[].sky_mjysr.D4 (first four)')
    fu = ar['intake_funnel']
    add('funnel-tiles', fu['tiles_used'], ent('premise.archive.intake_funnel.tiles_used'))
    add('labelled-by-leg', ' / '.join('%s %d' % (k, fu['labelled_sources_by_leg'][k])
                                      for k in sorted(fu['labelled_sources_by_leg'])),
        ent('premise.archive.intake_funnel.labelled_sources_by_leg'))
    add('n-labelled-covered', fu['n_labelled_covered'],
        ent('premise.archive.intake_funnel.n_labelled_covered'))
    add('n-labelled-undetected', fu['n_labelled_pixels_undetected'],
        ent('premise.archive.intake_funnel.n_labelled_pixels_undetected'))
    for leg in ('ctrl', 'leg1', 'leg2'):
        add('n-%s' % leg, int(p['legs'][leg]['n']), 'premise.legs.%s.n' % leg)
        fa = p['legs'][leg]['f_clean_aperture']
        add('f-clean-%s' % leg, '%.3f [%.3f, %.3f]' % (fa['median'], fa['p16'], fa['p84']),
            'premise.legs.%s.f_clean_aperture' % leg)
    add('leg2-rows-total', int(DR['n_sources']), ent('detector_run.n_sources'))
    # ---- Leg 1 benchmark
    sep = h['leg1_separation']
    for feat in ('H2O_3.0', 'CO2_4.27', 'CO_4.67'):
        s = sep[feat]
        tag = feat.split('_')[0].lower()
        add('mw-p-%s' % tag, float('%.6g' % s['p']),
            'headline.leg1_separation.%s.p rounded to 6 significant digits' % feat)
        add('medpos-%s' % tag, s['med_pos'], 'headline.leg1_separation.%s.med_pos' % feat)
        add('medneg-%s' % tag, s['med_neg'], 'headline.leg1_separation.%s.med_neg' % feat)
        add('nsep-%s' % tag, '%d+%d' % (s['n_pos'], s['n_neg']),
            'headline.leg1_separation.%s.n_pos+n_neg' % feat)
    if not (sep['H2O_3.0']['p'] < 0.05 and sep['H2O_3.0']['med_pos'] > sep['H2O_3.0']['med_neg']):
        raise SystemExit('ERROR: Leg 1 benchmark does not separate on the claimable band')
    fl = jf['leg1_real_false_positive_floor']['ice_floor_real']
    for feat in ('H2O_3.0', 'CO2_4.27', 'CO_4.67'):
        tag = feat.split('_')[0].lower()
        add('floor-n-%s' % tag, fl[feat]['n'], 'leg1_real_false_positive_floor.%s.n' % feat)
        add('floor-tau-%s' % tag, fl[feat]['median_tau'],
            'leg1_real_false_positive_floor.%s.median_tau' % feat)
        add('floor-sigma-%s' % tag, fl[feat]['sigma_null_ref'],
            'leg1_real_false_positive_floor.%s.sigma_null_ref' % feat)
    # ---- nulls and gate
    if NU['gate_per_feature'] != jf['leg2_null_gate']['gate_per_feature']:
        raise SystemExit('ERROR: null-gate mismatch between nulls.json and the receipt')
    g = jf['leg2_null_gate']['gate_per_feature']
    for feat in ('H2O_3.0', 'CO2_4.27', 'CO_4.67'):
        tag = feat.split('_')[0].lower()
        add('gate-%s' % tag, g[feat], 'leg2_null_gate.gate_per_feature.%s' % feat)
    add('gate-pct', jf['leg2_null_gate']['gate_pct'], ent('leg2_null_gate.gate_pct'))
    add('claimable-band', jf['leg2_null_gate']['claimable_band'],
        ent('leg2_null_gate.claimable_band'))
    su = jf['leg2_surrogate_nulls']
    if su['n_surrogates'] != NU['n_surrogates']:
        raise SystemExit('ERROR: surrogate count mismatch (nulls vs receipt)')
    add('n-surrogates', su['n_surrogates'], ent('leg2_surrogate_nulls.n_surrogates'))
    add('n-surr-per-s', su['n_surrogates_per_sightline'],
        ent('leg2_surrogate_nulls.n_surrogates_per_sightline'))
    add('n-surr-per-feat', su['n_surrogate_draws_per_feature'],
        ent('leg2_surrogate_nulls.n_surrogate_draws_per_feature'))
    add('n-ctrl-triples', su['n_control_triples'], ent('leg2_surrogate_nulls.n_control_triples'))
    add('null-seed', NU['seed'], ent('nulls.seed'))
    add('surr-z-max-h2o', su['surr_z_max']['H2O_3.0'], ent('leg2_surrogate_nulls.surr_z_max.H2O_3.0'))
    add('ctrl-z-max-h2o', su['ctrl_z_max']['H2O_3.0'], ent('leg2_surrogate_nulls.ctrl_z_max.H2O_3.0'))
    add('surr-z-max-co2', su['surr_z_max']['CO2_4.27'], ent('leg2_surrogate_nulls.surr_z_max.CO2_4.27'))
    add('surr-z-max-co', su['surr_z_max']['CO_4.67'], ent('leg2_surrogate_nulls.surr_z_max.CO_4.67'))
    add('null-design', su['design'], ent('leg2_surrogate_nulls.design'))
    add('n-per-source-nulls', len(NU['per_source']), 'len(nulls.per_source)')
    # ---- injection ladder
    si = jf['synthetic_ice_injection']
    if IN['verdict'] != si['verdict']:
        raise SystemExit('ERROR: injection verdict mismatch (inject.json vs receipt)')
    add('inj-verdict', si['verdict'], ent('synthetic_ice_injection.verdict'))
    add('inj-fidelity', si['verdict_fidelity'], ent('synthetic_ice_injection.verdict_fidelity'))
    add('inj-gate-clear', si['verdict_gate'], ent('synthetic_ice_injection.verdict_gate'))
    add('inj-reason', si['verdict_reason'], ent('synthetic_ice_injection.verdict_reason'))
    add('inj-ceiling', si['physical_ceiling_tau_peak'],
        ent('synthetic_ice_injection.physical_ceiling_tau_peak'))
    add('inj-linear', si['linearity_max_tau_peak'], ent('synthetic_ice_injection.linearity_max_tau_peak'))
    add('inj-insens', si['insensitive_at_physical_tau'],
        ent('synthetic_ice_injection.insensitive_at_physical_tau'))
    add('inj-min-clears', si['min_tau_peak_clears_gate'],
        ent('synthetic_ice_injection.min_tau_peak_clears_gate'))
    add('inj-tol', si['tol_rule'], ent('synthetic_ice_injection.tol_rule'))
    add('inj-paired', si['paired_estimator'], ent('synthetic_ice_injection.paired_estimator'))
    add('inj-cross-bleed', si['cross_bleed_max'], ent('synthetic_ice_injection.cross_bleed_max'))
    add('inj-sys', si['systematic']['sys_floor'], ent('synthetic_ice_injection.systematic.sys_floor'))
    add('inj-kappa-prior', si['systematic']['kappa_prior'],
        ent('synthetic_ice_injection.systematic.kappa_prior'))
    add('inj-hosts', IN['n_hosts'], ent('inject.n_hosts'))
    add('inj-n-inj', IN['n_injections'], ent('inject.n_injections'))
    add('inj-grid', '/'.join(str(x) for x in IN['tau_grid']), ent('inject.tau_grid'))
    rows = si['ladder_rows']
    # ladder_rows is the inject table's non-zero rungs that came back INSIDE
    # tolerance (|bias_band| <= tol_band), not every injected rung.
    nz_in = [r for r in IN['table'] if r['tau_inj'] > 0]
    inside = [r for r in nz_in if abs(r['bias_band']) <= (r.get('tol_band') or 0.0)]
    if ([(r['tau_inj'], r['feat']) for r in rows]
            != [(r['tau_inj'], r['feat']) for r in inside]):
        raise SystemExit('ERROR: sealed ladder rows are not the inject-table rungs'
                         ' inside tolerance')
    nz = [r for r in rows if r['tau_inj'] > 0]
    add('inj-rows', len(rows), 'len(synthetic_ice_injection.ladder_rows)')
    add('inj-rungs', len(nz_in), 'nonzero rungs in inject.table')
    add('inj-out-of-tol', len(nz_in) - len(rows),
        'nonzero inject rungs where |bias_band| > tol_band (saturated, excluded'
        ' from the sealed ladder)')
    add('inj-worst-bias', max(abs(r['bias_peak']) for r in nz),
        'max |bias_peak| over nonzero ladder rows')
    add('inj-worst-bias-band', max(abs(r['bias_band']) for r in nz),
        'max |bias_band| over nonzero ladder rows')
    add('inj-worst-scatter', max(r['scatter_band'] for r in nz),
        'max scatter_band over nonzero ladder rows')
    add('inj-zmax-ceil', max(r['z_med'] for r in nz if r['tau_inj'] == si['physical_ceiling_tau_peak']),
        'max z_med over ladder rows at the physical ceiling')
    add('inj-clear-at-ceiling', ' / '.join('%s %.3f' % (r['feat'], r['frac_clear'])
                                          for r in nz if r['tau_inj'] == si['physical_ceiling_tau_peak']),
        'ladder rows at tau_inj = physical_ceiling_tau_peak')
    cen = si['centroid']
    add('inj-centroid', ' / '.join('%s %s (|dl| %.3f um <= %.3f)' %
                                   (k, 'PASS' if cen[k]['pass_centroid'] else 'FAIL',
                                    cen[k]['max_rel_change'] * cen[k].get('lam_step', 0.0)
                                    if cen[k].get('lam_step') else 0.0, cen[k]['lam_tol_um'])
                                   for k in sorted(cen)),
        'synthetic_ice_injection.centroid[*].pass_centroid')
    add('inj-zero-fp', ' / '.join('%s %.3f' % (r['feat'], r['frac_clear'])
                                 for r in IN['table'] if r['tau_inj'] == 0.0),
        'inject.table rows with tau_inj == 0 (frac_clear)')
    add('inj-fp-hosts', '/'.join(IN['fp_host_legs']), ent('inject.fp_host_legs'))
    ceil_rows = [r for r in nz if r['tau_inj'] == si['physical_ceiling_tau_peak']]
    add('inj-clear-max-pct', round(100.0 * max(r['frac_clear'] for r in ceil_rows), 1),
        '100 * max frac_clear over ladder rows at tau_inj =='
        ' synthetic_ice_injection.physical_ceiling_tau_peak')
    _req = re.search(r'required (\d+)%', si['verdict_reason'])
    if _req is None:
        raise SystemExit('ERROR: clearance requirement not parseable from verdict_reason')
    add('inj-required-pct', int(_req.group(1)),
        'synthetic_ice_injection.verdict_reason: "required <n>%"')
    # ---- Leg 2 real-data verdict
    rd = jf['leg2_real_data']
    add('leg2-verdict', rd['verdict_code'], ent('leg2_real_data.verdict_code'))
    add('n-candidates', len(rd['candidates']), 'len(leg2_real_data.candidates)')
    add('n-artifact', len(rd['candidates_artifact_flagged']),
        'len(leg2_real_data.candidates_artifact_flagged)')
    add('n-sed-unphys', len(rd['candidates_sed_unphysical']),
        'len(leg2_real_data.candidates_sed_unphysical)')
    add('n-ice-claims', jf['claims']['n_ice_claims'], ent('claims.n_ice_claims'))
    add('sec-all', jf['claims']['n_secondary_above_gate'], ent('claims.n_secondary_above_gate'))
    add('sec-leg2', len(rd['secondary_above_gate']), 'len(leg2_real_data.secondary_above_gate)')
    add('sec-unphys', jf['claims']['n_secondary_sed_unphysical'],
        ent('claims.n_secondary_sed_unphysical'))
    curv = strict(vroot / 'arrays' / 'spherex_curvature.json')
    for tag, feat in (('h2o', 'H2O_3.0'), ('co2', 'CO2_4.27'), ('co', 'CO_4.67')):
        add('lever-med-%s' % tag, curv['lever_med'][feat],
            'arrays/spherex_curvature.json lever_med["%s"]: median ice-free control '
            'continuum-curvature lever arm' % feat)
    add('sec-rule', rd['secondary_rule'], ent('leg2_real_data.secondary_rule'))
    add('tau-env', _tau_env(rd['tau_av_envelope']), 'tau_av_envelope slope/intercept')
    add('tau-env-slope', rd['tau_av_envelope']['slope'], ent('leg2_real_data.tau_av_envelope.slope'))
    add('tau-env-int', rd['tau_av_envelope']['intercept'],
        ent('leg2_real_data.tau_av_envelope.intercept'))
    add('claim-rule', jf['claims']['note'], ent('claims.note'))
    add('interp', rd['interpretation'], ent('leg2_real_data.interpretation'))
    sc = rd['screen_rule']['thresholds']
    add('screen-fclean', sc['f_clean_min'], ent('leg2_real_data.screen_rule.thresholds.f_clean_min'))
    add('screen-badpx', sc['bad_px_frac_med_max'],
        ent('leg2_real_data.screen_rule.thresholds.bad_px_frac_med_max'))
    add('screen-flagpx', sc['flag_anom_px_max'],
        ent('leg2_real_data.screen_rule.thresholds.flag_anom_px_max'))
    add('sec-zmax', '%.3f' % max(r['z'] for r in rd['secondary_above_gate']),
        'max z over leg2 secondary_above_gate')
    add('sec-tau-max', '%.2f' % max(r['tau_peak'] for r in rd['secondary_above_gate']),
        'max tau_peak over leg2 secondary_above_gate')
    add('n-screen-labels', len(rd['screen_rule']['labels']),
        'len(leg2_real_data.screen_rule.labels)')
    # ---- rules + provenance
    for k, txt in jf['rules'].items():
        add('rule-%s' % k, txt, 'verification.rules.%s' % k)
    hb = jf['harness']
    if hb['n_pass'] != hb['n_checks'] or hb['mutations_expected'] != hb['mutations_as_expected']:
        raise SystemExit('ERROR: receipt records a failing harness')
    if hb['n_pass_light'] != hb['n_checks_light']:
        raise SystemExit('ERROR: receipt records a failing light-mode harness run')
    add('harness-n', hb['n_pass'], 'verification.harness.n_pass == n_checks')
    add('harness-tot', hb['n_checks'], ent('verification.harness.n_checks'))
    add('harness-sha', hb['harness_sha256'][:16], ent('verification.harness.harness_sha256'))
    add('check-ids-sha', hb['check_ids_sha256'][:16], ent('verification.harness.check_ids_sha256'))
    add('mut-pass', hb['mutations_as_expected'], ent('verification.harness.mutations_as_expected'))
    add('mut-tot', hb['mutations_expected'], ent('verification.harness.mutations_expected'))
    add('tally-harness', '%d/%d' % (hb['n_pass'], hb['n_checks']),
        'verification.harness.n_pass == n_checks')
    add('tally-harness-light', '%d/%d' % (hb['n_pass_light'], hb['n_checks_light']),
        'verification.harness.n_pass_light == n_checks_light')
    add('tally-mutants', '%d/%d' % (hb['mutations_as_expected'], hb['mutations_expected']),
        'verification.harness.mutations_as_expected == mutations_expected')
    au = jf['audit_prose']
    add('entail-tool', os.path.basename(au['tool']), ent('verification.audit_prose.tool'))
    add('entail-sha', au['tool_sha256'][:16], ent('verification.audit_prose.tool_sha256'))
    for mode in ('record_mode', 'claims_mode'):
        if int(au[mode]['rc']) != 0:
            raise SystemExit('ERROR: entail_check %s rc=%s' % (mode, au[mode]['rc']))
    add('entail-record', au['record_mode']['summary'], ent('verification.audit_prose.record_mode.summary'))
    add('entail-claims', au['claims_mode']['summary'], ent('verification.audit_prose.claims_mode.summary'))
    add('n-scripts', len(jf['script_sha256']), 'len(verification.script_sha256)')
    add('n-data-files', len(jf['data_files']), 'len(verification.data_files)')
    # The digest names the sealed vendored snapshot; the live run stages the same receipts
    # host-path-redacted, so a live render must pin the snapshot's digest, not the staging dir's.
    add('tree-digest', sha_tree(VROOT, names=set(JSON_NAMES.values())), 'vendor tree digest')
    add('scaffold-commit', sealed_commit(), 'pin.json scaffold_commit')
    return R


# ---------------------------------------------------------------- sealed arrays
FEATS = ('H2O_3.0', 'CO2_4.27', 'CO_4.67')
LAM_UM = {'H2O_3.0': 3.0, 'CO2_4.27': 4.27, 'CO_4.67': 4.67}
LEG_LABEL = {'ctrl': 'ice-free field stars', 'leg1': 'dense-cloud benchmark',
             'leg2': 'translucent-cloud search'}
ARR_NAMES = ('spherex_band_depth.json', 'spherex_null_gate.json',
               'spherex_injection.json', 'spherex_leg1_sep.json', 'spherex_curvature.json')


def _dump(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + '.tmp')
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True, allow_nan=False) + '\n')
    os.replace(tmp, path)


def _mad(vals):
    if not vals:
        return None
    m = sorted(vals)[len(vals) // 2] if len(vals) % 2 else \
        0.5 * (sorted(vals)[len(vals) // 2 - 1] + sorted(vals)[len(vals) // 2])
    dev = sorted(abs(v - m) for v in vals)
    return dev[len(dev) // 2]


def _hist(vals, lo, hi, nb):
    w = (hi - lo) / nb
    counts = [0] * nb
    over = 0
    for v in vals:
        if v is None:
            continue
        i = int((v - lo) / w)
        if i < 0:
            i = 0
        if i >= nb:
            over += 1
            i = nb - 1
        counts[i] += 1
    return counts, over


def arr_band_depth(run):
    rows = strict(run / 'detector_run.json')['rows']
    out = {'feats': list(FEATS), 'lam_um': LAM_UM, 'legs': []}
    for leg in ('ctrl', 'leg1', 'leg2'):
        rr = [r for r in rows if r['leg'] == leg]
        e = {'leg': leg, 'label': LEG_LABEL[leg], 'n': len(rr), 'n_tau': {},
             'tau_med': {}, 'tau_mad': {}, 'tau_peak_med': {}, 'z_med': {}, 'z_max': {}}
        for f in FEATS:
            t = [r['tau'][f] for r in rr if r['tau'].get(f) is not None]
            tp = [r['tau_peak'][f] for r in rr
                  if (r.get('tau_peak') or {}).get(f) is not None]
            z = [r['z'][f] for r in rr if r['z'].get(f) is not None]
            e['n_tau'][f] = len(t)
            e['tau_med'][f] = round(st_median(t), 6) if t else None
            e['tau_mad'][f] = round(_mad(t), 6) if t else None
            e['tau_peak_med'][f] = round(st_median(tp), 6) if tp else None
            e['z_med'][f] = round(st_median(z), 6) if z else None
            e['z_max'][f] = round(max(z), 6) if z else None
        out['legs'].append(e)
    nul = strict(run / 'nulls.json')
    out['gate'] = nul['gate_per_feature']
    out['gate_pct'] = nul['gate_pct']
    out['claimable_band'] = nul['claimable_band']
    return out


def arr_null_gate(run):
    nul = strict(run / 'nulls.json')
    rows = strict(run / 'detector_run.json')['rows']
    edges = [round(i * 0.1, 2) for i in range(41)]
    ser = []
    for f in FEATS:
        sv = [r['coh_z_max'][f] for r in nul['per_source']
              if (r.get('coh_z_max') or {}).get(f) is not None]
        counts, over = _hist(sv, 0.0, 4.0, 40)
        ser.append({'series': 'surrogate-max', 'feat': f, 'n': len(sv),
                    'counts': counts, 'overflow': over})
        for leg in ('ctrl', 'leg2'):
            zv = [r['z'][f] for r in rows if r['leg'] == leg and r['z'].get(f) is not None]
            counts, over = _hist(zv, 0.0, 4.0, 40)
            ser.append({'series': leg, 'feat': f, 'n': len(zv),
                        'counts': counts, 'overflow': over})
    return {'edges': edges, 'series': ser, 'gate': nul['gate_per_feature'],
            'gate_pct': nul['gate_pct'], 'seed': nul['seed'],
            'n_surrogates': nul['n_surrogates'],
            'n_per_source_rows': len(nul['per_source'])}


def arr_injection(run):
    inj = strict(run / 'inject.json')
    vd = strict(run / 'spherex_verdict.json')
    return {'scorecard': {'n_run': vd['n_run'],
                          'n_cross': vd['n_secondary_above_gate'],
                          'n_sed_unphys': vd['n_secondary_sed_unphysical'],
                          'n_artifact': vd['n_leg2_artifact_claims'],
                          'n_claims': vd['n_leg2_ice_claims']},
            'rows': inj['table'], 'ceiling': inj['physical_ceiling_tau_peak'],
            'linearity_max': inj['linearity_max_tau_peak'],
            'min_clears': inj['min_tau_peak_clears'],
            'gate': inj['gate_per_feature'], 'tau_grid': inj['tau_grid'],
            'tol_band_floor': inj['tol_band_floor'], 'verdict': inj['verdict'],
            'tol_rule': inj['tol_rule']}


def arr_leg1_sep(run):
    rows = strict(run / 'detector_run.json')['rows']
    sep = strict(run / 'spherex_verdict.json')['benchmark_separation']
    out = {'feats': list(FEATS), 'lam_um': LAM_UM, 'gate': strict(run / 'nulls.json')['gate_per_feature'], 'legs': {}}
    for f in FEATS:
        out['legs'][f] = {}
        for leg in ('ctrl', 'leg1'):
            z = sorted(round(r['z'][f], 4) for r in rows
                       if r['leg'] == leg and r['z'].get(f) is not None)
            out['legs'][f][leg] = {'n': len(z), 'z': z,
                                   'med': round(st_median(z), 6) if z else None}
    out['separation'] = {f: {k: (round(v, 10) if isinstance(v, float) else v)
                             for k, v in sep[f].items()} for f in FEATS if f in sep}
    return out


def arr_curvature(run):
    rows = strict(run / 'detector_run.json')['rows']
    ctrl = [r for r in rows if r['leg'] == 'ctrl']
    out = {'feats': list(FEATS), 'lam_um': LAM_UM,
           'claimable_band': strict(run / 'nulls.json')['claimable_band'],
           'ctrl_z_max': {}, 'loo_z': {}, 'lever': {}, 'lever_med': {}}
    for f in FEATS:
        lz = sorted(round(r['loo_z'][f], 4) for r in ctrl
                    if (r.get('loo_z') or {}).get(f) is not None)
        lv = sorted(round(r['curv_lever'][f], 4) for r in ctrl
                    if (r.get('curv_lever') or {}).get(f) is not None)
        out['loo_z'][f] = lz
        out['lever'][f] = lv
        out['lever_med'][f] = round(st_median(lv), 4) if lv else None
        out['ctrl_z_max'][f] = round(max(lz), 6) if lz else None
    return out


def st_median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


ARR_BUILD = (('spherex_band_depth.json', arr_band_depth),
             ('spherex_null_gate.json', arr_null_gate),
             ('spherex_injection.json', arr_injection),
             ('spherex_leg1_sep.json', arr_leg1_sep),
             ('spherex_curvature.json', arr_curvature))


def cmd_compute_arrays(a):
    run = _live()
    ad = Path(a.arr_dir)
    ad.mkdir(parents=True, exist_ok=True)
    der = {'tool': 'scripts/spherex_docs_gen.py', 'tool_sha256': sha(__file__),
           'source_run': RUN_SUB, 'arrays': {}}
    for name, fn in ARR_BUILD:
        src = {'spherex_band_depth.json': 'detector_run.json',
               'spherex_null_gate.json': 'nulls.json',
               'spherex_injection.json': 'inject.json',
               'spherex_leg1_sep.json': 'detector_run.json',
               'spherex_curvature.json': 'detector_run.json'}[name]
        _dump(fn(run), ad / name)
        der['arrays'][name] = {'source': '%s/%s' % (RUN_SUB, src),
                               'source_sha256': sha(run / src),
                               'array_sha256': sha(ad / name),
                               'derived_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    _dump(der, ad / 'derivation.json')
    print('compute-arrays: %d arrays -> %s' % (len(der['arrays']), _redact(str(ad))))
    return 0


# --------------------------------------------------------------------- figures
def cmd_figures(a):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ad = Path(a.arr_dir)
    od = Path(a.out_dir)
    od.mkdir(parents=True, exist_ok=True)
    bd = strict(ad / 'spherex_band_depth.json')
    ls = strict(ad / 'spherex_leg1_sep.json')
    cv = strict(ad / 'spherex_curvature.json')
    ij = strict(ad / 'spherex_injection.json')
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False,
                         'axes.spines.right': False, 'figure.dpi': 130})
    legs = {e['leg']: e for e in bd['legs']}
    COL = {'ctrl': '#4c72b0', 'leg2': '#dd8452', 'leg1': '#55a868'}

    # figure 1: Leg 1 dense-cloud benchmark versus ice-free controls (H2O claimable band)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 3.8))
    f = 'H2O_3.0'
    pos, neg = ls['legs'][f]['leg1'], ls['legs'][f]['ctrl']
    bins = [i * 0.2 for i in range(31)]
    a1.hist([neg['z'], pos['z']], bins=bins, color=[COL['ctrl'], COL['leg1']],
            label=['ice-free controls (n=%d)' % neg['n'],
                   'dense-cloud benchmark (n=%d)' % pos['n']])
    a1.axvline(neg['med'], color=COL['ctrl'], ls='--', lw=1.3)
    a1.axvline(pos['med'], color=COL['leg1'], ls='--', lw=1.3)
    a1.axvline(ls['gate'][f], color='#c1272d', lw=1.6,
               label='gate $z_{%.0f}$ = %.3f' % (bd['gate_pct'], ls['gate'][f]))
    sp = ls['separation'][f]
    a1.set_xlabel('$z_{\\mathrm{ice}}$ (H2O 3.0 \u00b5m, matched template)')
    a1.set_ylabel('sightlines')
    a1.set_yscale('log')
    a1.set_title('claimable band: medians %.3f vs %.3f,\nMann-Whitney $p$ = %.1e'
                 % (pos['med'], neg['med'], sp['p']), fontsize=10)
    a1.legend(fontsize=7.5, frameon=False)
    wdt = 0.26
    xs = range(len(FEATS))
    for i, leg in enumerate(('ctrl', 'leg2', 'leg1')):
        e = legs[leg]
        a2.bar([x + (i - 1) * wdt for x in xs],
               [e['tau_med'][g] or 0.0 for g in FEATS], wdt * 0.92,
               yerr=[e['tau_mad'][g] or 0.0 for g in FEATS], capsize=3,
               color=COL[leg], label='%s (n=%s)' % (e['label'], e['n']))
    a2.axhline(0.0, color='0.4', lw=0.8)
    a2.set_xticks(list(xs))
    a2.set_xticklabels(['%s\n%.2f \u00b5m' % (g.split('_')[0], LAM_UM[g]) for g in FEATS])
    a2.set_ylabel(r'band-integrated $\tau$ (median $\pm$ MAD)')
    a2.set_title('six-band $\\tau$: peak optical depth is unmeasurable', fontsize=10)
    a2.legend(fontsize=7.5, frameon=False)
    fig.suptitle('Leg 1 calibration: dense-cloud ice separates from ice-free stars only in the '
                 'H2O band (anchored continuum)', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(od / FIG_NAMES['spherex_leg1_h2o.png'])
    plt.close(fig)

    # figure 2: the extrapolation trap (CO2 / CO ride on extrapolated continuum curvature)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 3.8))
    for g, c in zip(FEATS, ('#55a868', '#c1272d', '#dd8452')):
        z = cv['loo_z'][g]
        a1.hist(z, bins=[i * 0.15 for i in range(41)], histtype='step', lw=1.4, color=c,
                label='%s (n=%d, $p$=%.0e)' % (g.split('_')[0], len(z),
                                               ls['separation'][g]['p']))
    a1.set_yscale('log')
    a1.set_xlabel('ice-free control leave-one-out $z_{\\mathrm{ice}}$')
    a1.set_ylabel('sightlines')
    a1.set_title('control excursions: only H2O is physically anchored', fontsize=10)
    a1.legend(fontsize=7.5, frameon=False)
    data = [cv['lever'][g] for g in FEATS]
    a2.boxplot(data, orientation='horizontal', widths=0.55, showfliers=False,
               patch_artist=True, boxprops=dict(facecolor='#dfe3ea'),
               medianprops=dict(color='#c1272d'))
    a2.set_yticks(range(1, len(FEATS) + 1))
    a2.set_yticklabels(['%s %.2f \u00b5m\nlever %s'
                        % (g.split('_')[0], LAM_UM[g],
                           ('claimable' if cv['claimable_band'] == g.split('_')[0] else 'extrapolated'))
                        for g in FEATS], fontsize=8)
    for i, g in enumerate(FEATS):
        a2.annotate('%.2f' % cv['lever_med'][g],
                    (cv['lever_med'][g], i + 1), textcoords='offset points',
                    xytext=(6, -9), fontsize=8, color='#2b2b2b')
    a2.set_xlabel('continuum curvature lever $|C_{\\mathrm{out}}/C_{\\mathrm{in}}|$ (controls)')
    a2.set_title('bigger lever = more curvature leaking into $\\tau$', fontsize=10)
    fig.suptitle('Diagnostic only: the CO2 4.27 \u00b5m and CO 4.67 \u00b5m bands sit outside the '
                 'anchored continuum', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(od / FIG_NAMES['spherex_extrapolation_trap.png'])
    plt.close(fig)

    # figure 3: synthetic-ice ladder plus the Leg 2 scorecard
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(12.4, 3.9))
    nz = [r for r in ij['rows'] if r['tau_inj'] > 0.0]
    for f2, m in zip(FEATS, ('o', 's', '^')):
        rr = [r for r in nz if r['feat'] == f2]
        if not rr:
            continue
        a1.errorbar([r['tau_inj_band'] for r in rr], [r['tau_band_med'] for r in rr],
                    yerr=[r['tol_band'] for r in rr], marker=m, ms=5, lw=1.0,
                    capsize=2.5, label=f2.split('_')[0])
    lim = max(max(r['tau_inj_band'] for r in nz), max(r['tau_band_med'] for r in nz)) * 1.12
    a1.plot([0, lim], [0, lim], color='0.4', lw=0.9, ls='--')
    a1.set_xlim(0, lim)
    a1.set_ylim(0, lim)
    a1.set_xlabel(r'injected band $\tau$')
    a1.set_ylabel(r'recovered band $\tau$ (median $\pm$ tol)')
    a1.set_title('fidelity: paired recovery inside tolerance', fontsize=10)
    a1.legend(fontsize=8, frameon=False)
    for f2, m in zip(FEATS, ('o', 's', '^')):
        rr = sorted([r for r in nz if r['feat'] == f2], key=lambda r: r['tau_inj'])
        if not rr:
            continue
        a2.plot([r['tau_inj'] for r in rr], [100.0 * r['frac_clear'] for r in rr],
                marker=m, ms=5, lw=1.2, label=f2.split('_')[0])
    a2.axhline(80.0, color='#c1272d', lw=1.4, ls=':', label='80% detection requirement')
    a2.axvline(ij['ceiling'], color='0.3', lw=1.0, ls='-.',
               label=r'physical ceiling $\tau_{\mathrm{peak}}$ = %.1f' % ij['ceiling'])
    a2.set_xlabel(r'injected peak $\tau$')
    a2.set_ylabel('% of sightlines clearing the gate')
    a2.set_ylim(-3, 103)
    a2.set_title('saturation: clearance never reaches 80%', fontsize=10)
    a2.legend(fontsize=7.5, frameon=False)
    sc = ij['scorecard']
    stages = ['Leg 2\nsightlines', 'raw gate\ncrossings', 'SED-\nunphysical', 'artifact-\nclean claims']
    vals = [sc['n_run'], sc['n_cross'], sc['n_sed_unphys'], sc['n_claims']]
    a3.bar(range(4), vals, color=['0.6', '#dd8452', '#c1272d', '#55a868'])
    for i, v in enumerate(vals):
        a3.annotate(str(v), (i, v), ha='center', va='bottom', fontsize=9)
    a3.set_yscale('symlog', linthresh=1.0)
    a3.set_ylim(0, max(vals) * 2.2)
    a3.set_xticks(range(4))
    a3.set_xticklabels(stages, fontsize=8)
    a3.set_ylabel('sightlines (symlog)')
    a3.set_title('real search: %d claims' % sc['n_claims'], fontsize=10)
    fig.suptitle('Sensitivity scorecard: the detector recovers planted ice, but a six-band '
                 'instrument cannot clear the gate on real sightlines', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(od / FIG_NAMES['spherex_sensitivity_scorecard.png'])
    plt.close(fig)
    print('figures: 3 PNGs -> %s' % _redact(str(od)))
    return 0


# ------------------------------------------------------------ extra fact bindings
TAGS = {'H2O_3.0': 'h2o', 'CO2_4.27': 'co2', 'CO_4.67': 'co'}


def facts_more(vroot):
    """Per-feature / per-leg bindings derived from the sealed detector run."""
    run = Path(vroot)
    det = strict(run / 'detector_run.json')
    ver = strict(run / 'spherex_verdict.json')
    nul = strict(run / 'nulls.json')
    inj = strict(run / 'inject.json')
    rows = det['rows']
    bd = arr_band_depth(run)
    legs = {e['leg']: e for e in bd['legs']}
    sep = ver['benchmark_separation']
    floor = det['ice_floor_real']
    add('n-detector-rows', len(rows), 'detector_run.rows')
    add('n-sources', det['n_sources'], 'detector_run.n_sources')
    add('n-bands-detector', len(det['grid']), 'detector_run.grid')
    add('band-edges', ', '.join('%s %.2f-%.2f' % (b, e[0], e[1])
                                for b, e in sorted(det['band_edges_um'].items())),
        'detector_run.band_edges_um')
    add('s-resolution', det['s_resolution'], 'detector_run.s_resolution')
    add('loo-ctrl-ref', ', '.join('%s %+.3f' % (b, v)
                                  for b, v in sorted(det['loo_ctrl_ref'].items())),
        'detector_run.loo_ctrl_ref')
    for f in FEATS:
        t = TAGS[f]
        s = sep[f]
        add('mw-u-' + t, s['U'], 'spherex_verdict.benchmark_separation.%s.U' % f)
        add('npos-' + t, s['n_pos'], 'spherex_verdict.benchmark_separation.%s.n_pos' % f)
        add('nneg-' + t, s['n_neg'], 'spherex_verdict.benchmark_separation.%s.n_neg' % f)
        fl = floor[f]
        add('floor-sem-' + t, fl['sigma_sem'], 'detector_run.ice_floor_real.%s.sigma_sem' % f)
        for leg in ('ctrl', 'leg1', 'leg2'):
            add('zmed-%s-%s' % (leg, t), legs[leg]['z_med'][f],
                'detector_run.rows[leg=%s].z.%s' % (leg, f))
            add('taumed-%s-%s' % (leg, t), legs[leg]['tau_med'][f],
                'detector_run.rows[leg=%s].tau.%s' % (leg, f))
            add('taumad-%s-%s' % (leg, t), legs[leg]['tau_mad'][f],
                'detector_run.rows[leg=%s].tau.%s MAD' % (leg, f))
            add('tauptk-%s-%s' % (leg, t), legs[leg]['tau_peak_med'][f],
                'detector_run.rows[leg=%s].tau_peak.%s' % (leg, f))
            add('ntau-%s-%s' % (leg, t), legs[leg]['n_tau'][f],
                'detector_run.rows[leg=%s] tau present' % leg)
        add('zmax-leg2-' + t, legs['leg2']['z_max'][f], 'detector_run.rows[leg=leg2].z.%s max' % f)
    for leg in ('ctrl', 'leg1', 'leg2'):
        add('rows-' + leg, legs[leg]['n'],
            'sealed band-depth array legs[%s].n (cross-check of premise.legs.%s.n)'
            % (leg, leg))
    fc = [r['f_clean'] for r in rows if r['leg'] == 'leg2' and r.get('f_clean') is not None]
    add('fclean-min-leg2', min(fc), 'detector_run.rows[leg=leg2].f_clean min')
    add('fclean-med-leg2', round(st_median(fc), 6), 'detector_run.rows[leg=leg2].f_clean median')
    add('n-fclean-deficit', sum(1 for v in fc if v < 1.0),
        'detector_run.rows[leg=leg2].f_clean < 1')
    nz = sorted([r for r in inj['table'] if r['tau_inj'] > 0.0],
                key=lambda r: (r['feat'], r['tau_inj']))
    add('ladder-md', '\n'.join(
        '| %s | %.1f | %.3f | %.3f | %+.3f | %.3f | %.2f | %.3f | %.1f%% |' % (
            r['feat'], r['tau_inj'], r['tau_inj_band'], r['tau_band_med'],
            r['bias_band'], r['scatter_band'], r['tau_rec_peak_med'],
            r['z_med'], 100.0 * r['frac_clear']) for r in nz),
        'inject.table nonzero rows')
    add('ladder-header', '| band | injected peak tau | injected band tau | recovered band tau '
        '| bias | scatter | recovered peak tau | median z | % clearing gate |',
        'inject.table columns')


# ------------------------------------------------------------------------ guards
def guards(D):
    """Refuse to publish a page whose facts contradict the sealed artifacts."""
    F = D['facts']

    def bad(msg):
        raise SystemExit('GUARD-FAIL: %s' % msg)

    for k in F:
        if k not in RULES:
            bad('fact %r has no provenance rule' % k)
    for k in RULES:
        if k not in F:
            bad('rule %r has no fact' % k)
    if int(F['bytes-spent']) > int(F['bytes-cap']):
        bad('bytes spent exceeds the declared cap')
    if int(F['ungated-frames']) != 0:
        bad('ungated transfers are not zero')
    if int(F['ungated-bytes']) != 0:
        bad('ungated bytes are not zero')
    if F['verdict-code'] == 'PASS-HONEST-NULL':
        if int(F['n-ice-claims']) or int(F['n-candidates']):
            bad('honest-null verdict with a nonzero claim count')
    else:
        bad('unexpected verdict code %r' % F['verdict-code'])
    for t in TAGS.values():
        if float(F['gate-' + t]) <= 0:
            bad('gate for %s is not positive' % t)
        if not (0.0 < float(F['mw-p-' + t]) <= 1.0):
            bad('Mann-Whitney p for %s out of range' % t)
        if float(F['medpos-' + t]) <= float(F['medneg-' + t]):
            bad('benchmark does not separate on %s' % t)
    if F['inj-fidelity'] != 'PASS':
        bad('injection fidelity is not PASS: %s' % F['inj-fidelity'])
    if F['inj-verdict'] != 'SENSITIVITY-LIMIT':
        bad('unexpected injection verdict %r' % F['inj-verdict'])
    mc = F['inj-min-clears']
    if not (isinstance(mc, dict) and mc and all(v is None for v in mc.values())):
        bad('an injected tau level clears the null gate (%s); the page must not'
            ' claim zero-clearance at any level' % mc)
    if int(F['sec-leg2']) > int(F['sec-all']):
        bad('Leg 2 secondary count exceeds the full-sample count')
    for key in ('tally-harness-light', 'tally-harness', 'tally-mutants'):
        a, _, b = str(F[key]).partition('/')
        if a != b:
            bad('log tally %s is not a clean sweep: %s' % (key, F[key]))
    if float(F['s-resolution']) > 7.0:
        bad('resolving power %s contradicts the six-band premise' % F['s-resolution'])
    if not (0.0 < float(F['inj-clear-max-pct']) < float(F['inj-required-pct'])):
        bad('clearance at the physical ceiling (%s%%) is not short of the required'
            ' rate (%s%%)' % (F['inj-clear-max-pct'], F['inj-required-pct']))
    for t in ('co2', 'co'):
        if not float(F['lever-med-h2o']) < float(F['lever-med-' + t]):
            bad('CURVATURE-ORDER the claimable H2O band must carry the smallest '
                'curvature lever arm (H2O %s vs CO2 %s)'
                % (F['lever-med-h2o'], F['lever-med-co2']))
    if F['inj-insens'] is not True:
        bad('the detector is not formally insensitive at the physical ceiling')
    return len(F)


# ------------------------------------------------------------- vendor and staging
def _write(dest, text):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(dest) + '.tmp')
    tmp.write_text(text)
    os.replace(tmp, dest)


def _vend_files(vroot):
    out = []
    for p in sorted(Path(vroot).rglob('*')):
        if not p.is_file() or p.name in ('pin.json', 'SHA256SUMS'):
            continue
        out.append(str(p.relative_to(vroot)))
    return out


def cmd_vendor(a):
    live = _live_dir()
    rund = live / LIVE_RUN
    for n in JSON_NAMES:
        if not (rund / n).is_file():
            raise SystemExit('ERROR: pilot receipt absent: %s' % _redact(str(rund / n)))
    logs = Path(os.path.expanduser(a.logs)) if a.logs else rund
    vr = Path(os.path.expanduser(a.vendor_root)) if a.vendor_root else VROOT
    ad = Path(a.arr_dir) if a.arr_dir else ARROOT / 'arrays'
    if not (ad / 'derivation.json').is_file():
        raise SystemExit('ERROR: sealed arrays missing; run --compute-arrays first')
    fd = Path(a.fig_dir) if a.fig_dir else DOCS / 'assets'
    vr.mkdir(parents=True, exist_ok=True)
    n = 0
    for name in JSON_NAMES:
        _write(vr / name, _vend_text(rund / name))
        n += 1
    for rel, src in LIVE_LOG.items():
        sp = logs / src
        if not sp.is_file():
            raise SystemExit('ERROR: LOG-MISSING %s under %s'
                             % (src, _redact(str(logs))))
        _write(vr / rel, _redact(sp.read_text(errors='replace')))
        n += 1
    for name in SCRIPT_NAMES:
        sp = live / 'scripts' / name
        if not sp.is_file():
            raise SystemExit('ERROR: SCRIPT-MISSING %s' % _redact(str(sp)))
        _write(vr / 'scripts' / name, _vend_text(sp))
        n += 1
    for name in ARR_NAMES + ('derivation.json',):
        _write(vr / 'arrays' / name, _vend_text(ad / name))
        n += 1
    for a_name, v_name in FIG_NAMES.items():
        fp = fd / a_name
        if not fp.is_file():
            raise SystemExit('ERROR: FIGURE-MISSING %s; run --figures first'
                             % _redact(str(fp)))
        (vr / 'figs').mkdir(parents=True, exist_ok=True)
        (vr / 'figs' / v_name).write_bytes(fp.read_bytes())
        n += 1
    pin = {'generated_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'tool': 'scripts/spherex_docs_gen.py', 'tool_sha256': sha(__file__),
           'scaffold_commit': scaffold_commit(), 'site': SITE,
           'pilot_receipt_sha256': sha(vr / 'spherex_pilot_receipt.json'),
           'tree_digest': sha_tree(vr, _vend_files(vr)),
           'figures': {v_name: {'sha256': sha(vr / 'figs' / v_name),
                                'bytes': (vr / 'figs' / v_name).stat().st_size,
                                'docs_asset': a_name}
                       for a_name, v_name in FIG_NAMES.items()},
           'arrays': {name: sha(vr / 'arrays' / name) for name in ARR_NAMES}}
    _write(vr / 'pin.json', json.dumps(pin, indent=1, sort_keys=True, allow_nan=False) + '\n')
    sums = ''.join('%s  %s\n' % (sha(vr / rel), rel) for rel in _vend_files(vr))
    _write(vr / 'SHA256SUMS', sums)
    print('vendor: %d files + pin + SHA256SUMS -> %s' % (n, _redact(str(vr))))
    return 0


def cmd_verify_vendor(a):
    vr = Path(os.path.expanduser(a.vendor_root)) if a.vendor_root else VROOT
    pinp = vr / 'pin.json'
    if not pinp.is_file():
        raise SystemExit('ERROR: no vendored snapshot; run --vendor first')
    pin = strict(pinp)
    rc = 0

    def fail(msg):
        nonlocal rc
        print(msg)
        rc = 1

    sumsp = vr / 'SHA256SUMS'
    if not sumsp.is_file():
        fail('SUMS-MISSING SHA256SUMS')
    else:
        for line in sumsp.read_text().splitlines():
            if not line.strip():
                continue
            want, rel = line.split('  ', 1)
            fp = vr / rel
            if not fp.is_file() or sha(fp) != want:
                fail('SUMS-DRIFT %s' % rel)
    if sha_tree(vr, _vend_files(vr)) != pin.get('tree_digest'):
        fail('PIN-DRIFT vendored tree does not match the pin digest')
    rp = vr / 'spherex_pilot_receipt.json'
    if not rp.is_file() or sha(rp) != pin.get('pilot_receipt_sha256'):
        fail('PIN-DRIFT vendored pilot receipt differs from the pin')
    for a_name, meta in (pin.get('figures') or {}).items():
        fp = vr / 'figs' / a_name
        if not fp.is_file():
            fail('FIGURE-MISSING figs/%s' % a_name)
        elif sha(fp) != meta.get('sha256'):
            fail('FIGURE-DRIFT figs/%s' % a_name)
    for name, want in (pin.get('arrays') or {}).items():
        fp = vr / 'arrays' / name
        if not fp.is_file() or sha(fp) != want:
            fail('ARRAY-DRIFT arrays/%s' % name)
    der = strict(vr / 'arrays' / 'derivation.json')
    for name, e in (der.get('arrays') or {}).items():
        if e['array_sha256'] != sha(vr / 'arrays' / name):
            fail('DERIV-DRIFT arrays/%s differs from derivation.json' % name)
        lp = _live_dir() / e['source'] if _live_dir().is_dir() else None
        if lp is not None and lp.is_file() and sha(lp) != e['source_sha256']:
            fail('DERIV-DRIFT %s changed after the arrays were sealed' % e['source'])
    live = _live_dir()
    if live.is_dir():
        for name in JSON_NAMES:
            lp = live / LIVE_RUN / name
            vp = vr / name
            if _vend_text(lp) != (vp.read_text() if vp.is_file() else None):
                fail('VENDOR-DRIFT %s is not byte-identical to the live receipt' % name)
        for name in SCRIPT_NAMES:
            lp = live / 'scripts' / name
            vp = vr / 'scripts' / name
            if _vend_text(lp) != (vp.read_text() if vp.is_file() else None):
                fail('VENDOR-DRIFT scripts/%s' % name)
        logs = Path(os.path.expanduser(a.logs)) if a.logs else live / LIVE_RUN
        for rel, src in LIVE_LOG.items():
            sp = logs / src
            vp = vr / rel
            got = _redact(sp.read_text(errors='replace')) if sp.is_file() else None
            if got != (vp.read_text() if vp.is_file() else None):
                fail('VENDOR-DRIFT %s' % rel)
    else:
        print('INFO live pilot tree absent: pin-vs-live rows skipped')
    for p in sorted(vr.rglob('*')):
        # Every text byte of the snapshot, not only the suffixes the rule was written
        # for: vendor_scrub.file_leaks is the rule the copy tool obeys.
        if p.is_file() and file_leaks(p):
            fail('HOME-LEAK %s' % _redact(str(p)))
    print('VENDOR-VERIFY', 'PASS' if rc == 0 else 'FAIL')
    return rc


# ------------------------------------------------------------- page assembly
VROOT = SCAFFOLD / 'harness' / 'vendor' / 'spherex_ice_pilot'
ARROOT = VROOT
LOGS = LIVE / 'log'


def numeral_hits(page):
    """Digit runs (>= 4 digits, or comma-grouped) outside fact spans and whitelists."""
    t = re.sub(r'<!--fact:[A-Za-z0-9_.-]+-->.*?<!--/fact-->', ' ', page, flags=re.S)
    t = re.sub(r'(?s)```.*?```', ' ', t)
    t = re.sub(r'`[^`\n]*`', ' ', t)
    t = re.sub(r'\[[^\]]*\]\([^)]*\)', ' ', t)
    t = re.sub(r'\d{4}-\d{2}-\d{2}', ' ', t)
    t = re.sub(r'\b(19|20)\d{2}\b', ' ', t)
    t = re.sub(r'\b[0-9a-f]{12,}\b', ' ', t)
    return re.findall(r'\d{1,3}(?:,\d{3})+|\d{4,}', t)


def strip_facts(text):
    return re.sub(r'<!--fact:[A-Za-z0-9_.-]+-->|<!--/fact-->', '', text)


def splice_region(text, tag, body):
    b, e = '<!-- BEGIN GENERATED: %s -->' % tag, '<!-- END GENERATED: %s -->' % tag
    if b not in text or e not in text:
        raise SystemExit('ERROR: region markers absent: %s' % tag)
    pre, rest = text.split(b, 1)
    _, post = rest.split(e, 1)
    return pre + b + '\n' + body.strip('\n') + '\n' + e + post


def splice_line(text, anchor, line):
    out, hit = [], 0
    for raw in text.split('\n'):
        if raw.startswith(anchor):
            out.append(line)
            hit += 1
        else:
            out.append(raw)
    if hit != 1:
        raise SystemExit('ERROR: anchor matched %d times: %r' % (hit, anchor))
    return '\n'.join(out)


def F_(tag, v):
    return '<!--fact:%s-->%s<!--/fact-->' % (tag, v)


def load(vroot=None):
    vr = Path(vroot) if vroot else VROOT
    facts(vr)
    facts_more(vr)
    D = {'facts': FACTS, 'logs': read_logs(vr), 'root': str(vr),
         'pin': strict(vr / 'pin.json')}
    D['n_guards'] = guards(D)
    return D


def stage(live=None, logs=None):
    """Flat staging dir so the live run reads exactly like the vendored snapshot."""
    live = Path(live) if live else _live_dir()
    logs = Path(logs) if logs else LOGS
    rund = live / LIVE_RUN
    tmp = Path(tempfile.mkdtemp(prefix='spherex-stage-'))
    for name in JSON_NAMES:
        os.symlink(str(rund / name), str(tmp / name))
    (tmp / 'logs').mkdir()
    for rel, src in LIVE_LOG.items():
        sp = logs / src
        if not sp.is_file():
            raise SystemExit('ERROR: LOG-MISSING %s under %s'
                             % (src, _redact(str(logs))))
        os.symlink(str(sp), str(tmp / 'logs' / (Path(rel).name)))
    (tmp / 'arrays').mkdir()
    ad = rund / 'arrays'
    if ad.is_dir():
        for name in ARR_NAMES:
            src = ad / name
            if not src.is_file():
                raise SystemExit('ERROR: ARRAY-MISSING %s under %s'
                                 % (name, _redact(str(ad))))
            os.symlink(str(src), str(tmp / 'arrays' / name))
    else:
        for name, fn in ARR_BUILD:
            _dump(fn(tmp), tmp / 'arrays' / name)
    os.symlink(str(VROOT / 'pin.json'), str(tmp / 'pin.json'))
    return tmp


def build(live=None, logs=None):
    tmp = stage(live, logs)
    try:
        return load(tmp)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def projects_entry(D):
    F = D['facts']
    return ('- **[SPHEREx DR1 Interstellar-Ice Pilot](spherex-ice.html)** — '
            'six-band optical-depth ice detector ($\\tau = %s$, $R\\approx$%s) benchmarked on '
            '%s dense-cloud sightlines against %s ice-free control sightlines: exact one-sided '
            'Mann-Whitney p = %s on the claimable H2O 3.0 micron band, then an honest-null search '
            'of %s uncatalogued translucent-cloud sightlines against a %s-draw surrogate null '
            '(gate z = %s) and a synthetic-ice injection ladder: %s claims, %s artifact-flagged '
            'peaks, %s unphysical-continuum peaks, and gate clearance on only %s%% of sightlines even at the '
            'physical optical-depth ceiling of %s - all numerals generator-emitted from vendored '
            'receipts, SHA-256 pin %s.') % (
        F_('tau-formula', F['tau-formula']), F_('s-resolution', F['s-resolution']),
        F_('n-leg1', F['n-leg1']), F_('n-ctrl', F['n-ctrl']),
        F_('mw-p-h2o', F['mw-p-h2o']), F_('n-leg2', F['n-leg2']),
        F_('n-surrogates', F['n-surrogates']), F_('gate-h2o', F['gate-h2o']),
        F_('n-ice-claims', F['n-ice-claims']), F_('n-artifact', F['n-artifact']),
        F_('n-sed-unphys', F['n-sed-unphys']),
        F_('inj-clear-max-pct', F['inj-clear-max-pct']),
        F_('inj-ceiling', F['inj-ceiling']), F_('tree-digest', F['tree-digest'])[:16])


def llms_line(D):
    F = D['facts']
    return ('%s%s): SPHEREx DR1 six-band (R~%s) ice detector: band-integrated tau on %s '
            'translucent-cloud sightlines against a %s-draw phase-randomised surrogate null '
            '(gate z %s) and a synthetic-ice ladder that never reaches the %s%% detection '
            'requirement: %s claims, %s artifact-flagged peaks, benchmark separation p=%s on '
            'H2O 3.0 micron, all numerals machine-emitted from sealed receipts with SHA-256 '
            'provenance.') % (
        LLMS_ANCHOR, SITE, F_('s-resolution', F['s-resolution']),
        F_('n-leg2', F['n-leg2']), F_('n-surrogates', F['n-surrogates']),
        F_('gate-h2o', F['gate-h2o']), F_('inj-required-pct', F['inj-required-pct']),
        F_('n-ice-claims', F['n-ice-claims']), F_('n-artifact', F['n-artifact']),
        F_('mw-p-h2o', F['mw-p-h2o']))


def render(D):
    F = D['facts']

    def N(k):
        v = F[k]
        v = ('null' if v is None else 'true' if v is True else 'false' if v is False
             else str(v))
        return '<!--fact:%s-->%s<!--/fact-->' % (k, v)

    L = ['---',
         'title: "SPHEREx DR1 Interstellar-Ice Pilot: a benchmarked optical-depth detector '
         'and an honest null"',
         'description: "SPHEREx DR1 six-band ice optical-depth detector on 616 translucent-cloud '
         'sightlines: surrogate-null gate, synthetic-ice injection ladder, zero claims."',
         'author: "OMP governance-scaffold autonomous pilot"',
         'date: %s' % F['pilot-date'],   # front matter stays raw
         'tags: [pilot, spherex, spectroscopy, ice, optical-depth, statistics]',
         '---',
         '',
         '<!-- Generated by scripts/spherex_docs_gen.py --sync-spherex from the pilot run tree;',
         '     do not edit this file by hand: the docs gate regenerates it from the vendored',
         '     receipts under harness/vendor/spherex_ice_pilot/ and flags any unbound numeral. -->',
         '',
         ':::important Verdict: %s' % F['verdict-code'],   # heading stays raw
         'Across %s translucent-cloud sightlines with real DR1 coverage, the locked detector '
         'produced %s ice detections: %s candidates, %s peaks killed by the artifact screen, '
         '%s by an unphysical continuum, and %s Leg-2 peaks above gate in the CO2 band that the '
         'claim rule forbids because their curvature lever exceeds the control distribution. The '
         'synthetic-ice ladder explains why: not even at a physical peak optical depth of %s does '
         'more than %s%% of sightlines clear the surrogate gate — against the %s%% rate the '
         'claim rule requires — so a positive claim here would have been a false positive.' % (
             N('n-leg2'), N('n-ice-claims'), N('n-candidates'), N('n-artifact'),
             N('n-sed-unphys'), N('sec-leg2'), N('inj-ceiling'), N('inj-clear-max-pct'),
             N('inj-required-pct')),
         ':::',
         '',
         '## The short answers',
         '',
         '| Question | Answer |',
         '| --- | --- |',
         '| Interstellar ice detections claimed | %s — an honest null |' % N('n-ice-claims'),
         '| Translucent-cloud sightlines searched | %s of %s Leg-2 rows selected '
         '(all %s detector rows) |' % (N('n-leg2'), N('leg2-rows-total'), N('n-detector-rows')),
         '| Optical-depth gate (surrogate null, %sth pct) | H2O %s, CO2 %s, CO %s |' % (
             N('gate-pct'), N('gate-h2o'), N('gate-co2'), N('gate-co')),
         '| Benchmark separation, dense cloud vs ice-free | H2O p=%s, CO2 p=%s, CO p=%s |' % (
             N('mw-p-h2o'), N('mw-p-co2'), N('mw-p-co')),
         '| Synthetic ice recovered faithfully? | %s (peak-tau bias %s at the worst rung) |' % (
             N('inj-fidelity'), N('inj-worst-bias')),
         '| Gate clearance at the physical ceiling (peak tau %s) | at most %s%% of sightlines'
             ' (required %s%%) |' % (
             N('inj-ceiling'), N('inj-clear-max-pct'), N('inj-required-pct')),
         '| Download budget | %s of %s bytes (%s) |' % (
             N('bytes-spent'), N('bytes-cap'), N('bytes-pct')),
         '| Pilot closed | %s |' % N('pilot-date'),
         '',
         '# Part I — what this pilot did, in plain language',
         '',
         '## Ice in infrared light',
         '',
         'Between the stars, dust grains carry mantles of frozen water, carbon dioxide and carbon '
         'monoxide. Each mantle species eats infrared light at a signature wavelength — water ice '
         'near 3.0 micron, carbon dioxide near 4.27, carbon monoxide near 4.67 — and the depth of '
         'the bite tells you how much ice the starlight passed through. We measure that bite as an '
         'optical depth, $%s$, where $F_\\lambda$ is the observed flux and $F_{\\mathrm{cont}}$ the '
         'fitted continuum underneath.' % N('tau-formula'),
         '',
         'SPHEREx mapped the whole sky in %s infrared channels between %s, and its data release '
         'ships them averaged into %s wider bands per pixel, so the spectral resolving power is '
         'only about %s: a band is roughly as wide as the ice feature itself. That single fact '
         'dominates everything below.' % (
             N('n-channels-declared'), N('band-note'), N('n-bands-detector'),
             N('resolving-power')),
         '',
         '## The rules we froze before looking',
         '',
         'We fixed the detector and the decision rules in %s while %s sightlines were being '
         'assembled, and sealed them before the search ran. A peak counts only if it clears the '
         'empirical surrogate gate (the %sth percentile of maximum surrogate $z$ per band), the '
         'artifact screens (%s), and the claim rule. %s' % (
             N('pilot-date'), N('n-leg2'), N('gate-pct'), N('claim-rule'), N('sec-rule')),
         '',
         '| Locked value | Value |',
         '| --- | --- |',
         '| Optical depth definition | $%s$ |' % N('tau-formula'),
         '| Continuum rule | %s |' % N('tau-anchor-rule'),
         '| Continuum degree | %s |' % N('tau-cont-degree'),
         '| Resolving power / band dilution | %s / %s |' % (
             N('resolving-power'), N('k-dilution')),
         '| Optical-depth cap in the widest band | %s |' % N('tau-cap-d4'),
         '| Interpolation | %s |' % N('interp'),
         '| Artifact screen thresholds | %s |' % N('screen-fclean'),
         '| Artifact screen labels | %s |' % N('n-screen-labels'),
         '| Secondary-band rule | %s |' % N('sec-rule'),
         '| Band centres | %s |' % N('band-centres'),
         '| Band edges (released channels) | %s |' % N('band-edges'),
         '',
         '## The benchmark: does the detector see ice at all?',
         '',
         'Before trusting a zero, we pointed the detector at %s sightlines behind dense molecular '
         'clouds (literature ice sightlines: Taurus, Chamaeleon, $\\rho$ Oph) and at %s ice-free '
         'control sightlines at low Galactic latitude. The detector separates them on every band: '
         'the dense-cloud median band $z$ is %s against %s for ice-free sightlines on H2O '
         '(one-sided Mann-Whitney $p = %s$, $U = %s$, %s vs %s sightlines), %s against %s on CO2 '
         '($p = %s$) and %s against %s on CO ($p = %s$). So the detector is not blind.' % (
             N('n-leg1'), N('n-ctrl'), N('zmed-leg1-h2o'), N('zmed-ctrl-h2o'),
             N('mw-p-h2o'), N('mw-u-h2o'), N('npos-h2o'), N('nneg-h2o'),
             N('zmed-leg1-co2'), N('zmed-ctrl-co2'), N('mw-p-co2'),
             N('zmed-leg1-co'), N('zmed-ctrl-co'), N('mw-p-co')),
         '',
         'But the ice-free controls themselves sit at a band optical depth of %s (H2O, $n = %s$), '
         '%s (CO2, $n = %s$) and %s (CO, $n = %s$), because a six-band measurement of a wide '
         'absorption trough cannot avoid absorbing continuum curvature into $\\tau$. That is the '
         'floor the null had to be built on, and it is why $z$ is differential: %s' % (
             N('floor-tau-h2o'), N('floor-n-h2o'), N('floor-tau-co2'), N('floor-n-co2'),
             N('floor-tau-co'), N('floor-n-co'), N('tau-caveat')),
         '',
         '![Leg 1 calibration: dense-cloud benchmark versus ice-free control H2O 3.0 micron '
         'matched-template statistics, with band-integrated optical depth per sample](assets/%s)'
         % FIG_NAMES['spherex_leg1_h2o.png'],
         '',
         '## The gate: what counts as surprising',
         '',
         'We built the gate from the data, not from a formula. For %s Leg-2 sightlines we generated '
         '%s phase-randomised surrogate spectra each (%s draws per band), plus %s control triples, '
         'total %s surrogate draws, and took the %sth percentile of the maximum surrogate $z$ per '
         'band: H2O %s, CO2 %s, CO %s. The largest surrogate excursions were %s, %s and %s; the '
         'largest control excursion was %s. Design: %s' % (
             N('n-per-source-nulls'), N('n-surr-per-s'), N('n-surr-per-feat'),
             N('n-ctrl-triples'), N('n-surrogates'), N('gate-pct'), N('gate-h2o'),
             N('gate-co2'), N('gate-co'), N('surr-z-max-h2o'), N('surr-z-max-co2'),
             N('surr-z-max-co'), N('ctrl-z-max-h2o'), N('null-design')),
         '',
         '## Proving it can see ice: the injection ladder',
         '',
         'We planted synthetic ice bands of known peak optical depth into %s real sightlines '
         '(%s injected trials over the ladder %s, controls at injected tau = 0 on %s hosts) and '
         'asked the locked detector to find it. The estimator is %s. Recovery is faithful in the '
         'quantity the '
         'instrument can actually measure: the recovered *band* optical depth sits inside the '
         'paired tolerance at every rung, with worst band-bias %s and worst scatter '
         '%s, and the injected band centre recovered to %s micron. Peak optical depth is *not* '
         'recoverable: at $R\\approx$%s the dilution factor is %s, so band tau scales as k x peak '
         'tau only under an assumed band shape, which is why every peak-tau bias in the ladder '
         're-tests that assumption rather than the ice (formally insensitive at the physical '
         'ceiling: %s).' % (
             N('inj-hosts'), N('inj-n-inj'), N('inj-grid'), N('inj-fp-hosts'),
             N('inj-paired'), N('inj-worst-bias-band'),
             N('inj-worst-scatter'), N('inj-centroid'), N('resolving-power'),
             N('k-dilution'), N('inj-insens')),
         '',
         'And nothing clears the gate: at the physical ceiling of peak tau %s the largest rung-z is '
         '$z$ is %s against a gate of %s, and only %s%% of sightlines clear at that rung (per band: '
         '%s), short of the %s%% rate the claim rule requires. At injected tau = 0 the measured '
         'false-alarm rate is %s, so the ladder plants no false alarms of its own. '
         'Verdict: %s — no ladder rung clears the gate at the required rate.' % (
             N('inj-ceiling'), N('inj-zmax-ceil'), N('gate-h2o'), N('inj-clear-max-pct'),
             N('inj-clear-at-ceiling'), N('inj-required-pct'), N('inj-zero-fp'),
             N('inj-verdict')),
         '',
         '%s' % F['ladder-header'],   # table header row must start the line
         '| --- | --- | --- | --- | --- | --- | --- | --- | --- |',
         N('ladder-md'),
         '',
         '![Synthetic-ice injection ladder (recovered versus injected band optical depth, and '
         'gate-clearance saturation against the physical ceiling) beside the Leg 2 real-search '
         'funnel from 616 sightlines down to zero artifact-clean claims](assets/%s)'
         % FIG_NAMES['spherex_sensitivity_scorecard.png'],
         '',
         '## What we found looking at real translucent clouds',
         '',
         '%s of the %s Leg-2 rows had real DR1 coverage (median finite-channel fraction %s, minimum '
         '%s, %s sightlines with at least one non-finite channel). %s peaks survived the $A_V$ '
         'prior, the optical-depth envelope and the artifact screens, %s were flagged as artifacts '
         '(%s) and %s as unphysical continua. No peak clears the gate, so there is %s to report and '
         'the claimable-band count is %s.' % (
             N('n-leg2'), N('leg2-rows-total'), N('fclean-med-leg2'), N('fclean-min-leg2'),
             N('n-fclean-deficit'), N('n-candidates'), N('n-artifact'), N('screen-badpx'),
             N('n-sed-unphys'), N('n-ice-claims'), N('claimable-band')),
         '',
         'The secondary CO2 band does produce %s peaks above its gate across all legs (%s of them '
         'in Leg 2, largest $z$ %s, largest band tau %s) — and %s' % (
             N('sec-all'), N('sec-leg2'), N('sec-zmax'), N('sec-tau-max'), N('sec-rule')),
         '',
         '![Two panels measured on the ice-free controls: left, leave-one-out matched-'
         'template $z_{\\mathrm{ice}}$ excursions for the H2O, CO2 and CO bands; right, '
         'the continuum curvature lever arm (outer-to-inner continuum curvature ratio) per '
         'band, small where the band sits inside the anchored continuum and several times '
         'larger where it is extrapolated](assets/spherex_extrapolation_trap.png)',
         '*Why the CO2 and CO peaks are not ice: on those same ice-free sightlines the '
         'curvature lever arm is %s for the claimable H2O band against %s for CO2 and %s '
         'for CO, so a peak in either extrapolated band is continuum curvature leaking '
         'into $\\tau$.*'
         % (N('lever-med-h2o'), N('lever-med-co2'), N('lever-med-co')),
         '',
         ':::note An honest zero is the physically correct answer here',
         'With %s channels and $R\\approx$%s, the whole 4.27-micron CO2 feature is smeared '
         'into a single band whose integrated depth saturates: our injection ladder shows the '
         'detector cannot reach the %s%% detection requirement even at the physical ceiling %s, far '
         'above any peak optical depth interstellar ice actually reaches. The %s Leg-2 CO2 peaks '
         'are therefore continuum-curvature leakage, not ice — and we can say that because we '
         'measured the leakage on ice-free sightlines (%s) and on unphysical-continuum '
         'sightlines (%s).' % (
             N('n-channels-declared'), N('resolving-power'), N('inj-required-pct'),
             N('inj-ceiling'), N('sec-leg2'), N('floor-tau-co2'), N('sec-unphys')),
         ':::',
         '',
         '# Part II — the engineering ledger',
         '',
         '## Instrument, coverage and the budget gate',
         '',
         'Collection %s (%s), %s channels, '
         'resolving power %s, %s arcsec aperture on a %s arcsec grid. Every byte entered through '
         'one client, %s: %s requests, %s bytes spent against a %s cap (%s), largest single '
         'transfer %s bytes, single-file ceiling %s bytes, %s requests refused by the gate, '
         '%s ungated transfers. The %s tiles the pipeline needed were computed from %s '
         'locally derived sealed files (frames assembled here, not fetched whole), and %s raw '
         'archive frames were downloaded through the gate.' % (
             N('collection'), N('instrument'), N('n-channels-declared'),
             N('resolving-power'), N('aperture-arcsec'),
             N('pixel-arcsec'), N('sole-http-client'), N('n-requests'), N('bytes-spent'),
             N('bytes-cap'), N('bytes-pct'), N('top-transfer'), N('bytes-file-cap'),
             N('n-refused'), N('ungated-frames'), N('funnel-tiles'), N('n-local-derived'),
             N('n-raw-frames')),
         '',
         'The coverage funnel: %s candidate fields of %s pixels each (plate scale %s arcsec/pixel) '
         'were queried against %s labelled sightlines (%s), of which %s sit on finite DR1 pixels '
         'and %s on pixels flagged all-zero (sky) or absent; %s tiles passed the finite-fraction '
         'floor of %s, and %s of the %s selected Leg-2 rows kept real coverage.' % (
             N('n-fields'), N('field-px'), N('pixel-scale'), N('funnel-tiles'),
             N('labelled-by-leg'), N('n-labelled-covered'), N('n-labelled-undetected'),
             N('f-finite-min'), N('field-sky-d4'), N('n-leg2'), N('leg2-rows-total')),
         '',
         '## The detector',
         '',
         'The continuum is fitted on the reddened-rayleighleigh interpolant of the released '
         'channels (monotone, so its extrapolation cannot turn down and invent absorption), anchored '
         'to a low-order polynomial on the wings: %s. Band optical depth is integrated over each '
         'released channel, with %s; the optical-depth envelope is a line fitted on the Leg-2 '
         'sample (slope %s, intercept %s) and the leave-one-out control reference is %s. '
         'Detection significance is $z = (\\tau - \\mathrm{med}_{\\mathrm{ctrl}}\\tau) / '         '\\sigma$, with $\\sigma$ the widened control MAD plus the control standard error, and the '
         'systematic floor %s.' % (
             N('tau-anchor-rule'), N('tau-cap-d4'), N('tau-env-slope'), N('tau-env-int'),
             N('loo-ctrl-ref'), N('inj-sys')),
         '',
         '## Provenance and reproduction',
         '',
         '| Artifact | Digest / value |',
         '| --- | --- |',
         '| Pilot receipt schema | %s |' % N('schema'),
         '| Vendored-tree digest (SHA-256) | %s |' % N('tree-digest'),
         '| Sealed scaffold commit (snapshot provenance) | %s |' % N('scaffold-commit'),
         '| Harness | %s/%s checks, script SHA-256 %s |' % (
             N('harness-n'), N('harness-tot'), N('harness-sha')),
         '| Mutation harness | %s/%s arms |' % (N('mut-pass'), N('mut-tot')),
         '| Claim ledger | %s claims / %d bound facts, tool SHA-256 %s, record SHA-256 %s |' % (
             N('entail-claims'), len(F), N('entail-tool'), N('entail-record')),
         '| Sealed check identifiers | SHA-256 %s |' % N('check-ids-sha'),
         '| Vendored scripts | %s |' % N('n-scripts'),
         '| Vendored data files | %s |' % N('n-data-files'),
         '',
         'Tallies self-stamped in the receipt: full harness %s, light harness %s, mutation arms '
         '%s. %s archive frames reached the wire, %s of them without a gate record, '
         '%s bytes moved outside the gate, over %s requests (%s refused by the cap).' % (
             N('tally-harness'), N('tally-harness-light'), N('tally-mutants'),
             N('n-raw-frames'), N('ungated-frames'), N('ungated-bytes'),
             N('n-requests'), N('n-refused')),
         '',
         '```bash',
         'cd ~/Projects/omp-governance-scaffold',
         'python3 src/tools/spherex_docs_gen.py --vendor       # re-seal the vendor snapshot',
         'python3 src/tools/spherex_docs_gen.py --verify-vendor # pin, sums, live, digests, leaks',
         'python3 src/tools/spherex_docs_gen.py --check         # grade the committed page',
         'bash harness/docs_gate.sh --gate                      # every pilot generator + mutants',
         'bash harness/docs_gate.sh --mutant-stale-spherex      # must exit 1',
         'bash harness/docs_gate.sh --mutant-vendor-drift-spherex',
         'bash harness/docs_gate.sh --mutant-pin-stale-spherex',
         'bash harness/docs_gate.sh --mutant-figure-digest-spherex',
         'bash harness/docs_gate.sh --mutant-array-byte-spherex',
         '```',
         '',
         '## What the pilot cannot yet do',
         '',
         'It cannot measure a peak ice optical depth, cannot resolve the 4.67-micron CO feature '
         'from the CO2 wing, and cannot separate ice from continuum curvature in the widest band; '
         'each of those needs more spectral channels across the feature, not more sightlines. The '
         'LOO control reference (%s) is the honest size of that residual.' % N('loo-ctrl-ref'),
         '']
    return '\n'.join(L)


# --------------------------------------------------------------------- commands
def cmd_emit_facts(a):
    D = load()
    out = {k: {'value': v[0], 'source': v[1]} for k, v in sorted(D['facts'].items())}
    print(json.dumps({'guards': D['n_guards'], 'rules': len(RULES), 'facts': out},
                     indent=1, sort_keys=True, allow_nan=False))
    return 0


def cmd_sync(a):
    if LIVE.is_dir():
        cmd_vendor(a)
    D = load()
    page = render(D)
    _write(DOCS / PAGE, page)
    proj = DOCS / 'projects.md'
    txt = proj.read_text()
    ent = projects_entry(D)
    region = ('<!-- BEGIN GENERATED: %s -->\n%s\n<!-- END GENERATED: %s -->'
              % (PROJ_TAG, ent, PROJ_TAG))
    if '<!-- BEGIN GENERATED: %s -->' % PROJ_TAG not in txt:
        if not txt.endswith('\n'):
            txt += '\n'
        txt += '\n' + region + '\n'
    else:
        txt = splice_region(txt, PROJ_TAG, ent)
    _write(proj, txt)
    llms = DOCS / 'llms.txt'
    ltxt = llms.read_text()
    line = llms_line(D)
    if any(r.startswith(LLMS_ANCHOR) for r in ltxt.split('\n')):
        ltxt = splice_line(ltxt, LLMS_ANCHOR, line)
    else:
        ltxt = ltxt.rstrip('\n') + '\n' + line + '\n'
    _write(llms, ltxt)
    print('sync: page %s B, facts %d, guards %d' % (len(page), len(D['facts']), D['n_guards']))
    return 0


def cmd_check(a):
    D = load()
    want = render(D)
    got = (DOCS / PAGE).read_text() if (DOCS / PAGE).is_file() else ''
    rc = 0

    def fail(msg):
        nonlocal rc
        print(msg)
        rc = 1

    if want != got:
        rc = 1
        print('DRIFT: %s does not match regeneration from vendor snapshot' % PAGE)
        wl, gl = want.split('\n'), got.split('\n')
        shown = 0
        for i in range(max(len(wl), len(gl))):
            x = wl[i] if i < len(wl) else '<missing>'
            y = gl[i] if i < len(gl) else '<missing>'
            if x != y and shown < 8:
                print(' L%d: want %r got %r' % (i + 1, x[:100], y[:100]))
                shown += 1
    hits = numeral_hits(want)
    if hits:
        rc = 1
        print('UNBOUND-NUMERAL %s: %s' % (PAGE, ', '.join(sorted(set(hits)))))
    if any(h in want for h in PATH_HOSTS):
        fail('HOME-LEAK %s carries a host path' % PAGE)
    for asset, vend in FIG_NAMES.items():
        if ('assets/%s' % asset) not in want:
            fail('FIGURE-UNREFERENCED %s is not embedded in %s' % (asset, PAGE))
        ap = DOCS / 'assets' / asset
        if not ap.is_file():
            fail('FIGURE-MISSING docs/assets/%s' % asset)
        elif sha(ap) != D['pin']['figures'][vend]['sha256']:
            fail('FIGURE-DRIFT docs/assets/%s differs from the vendored digest' % asset)
    proj = (DOCS / 'projects.md').read_text()
    ent = projects_entry(D)
    b, e = '<!-- BEGIN GENERATED: %s -->' % PROJ_TAG, '<!-- END GENERATED: %s -->' % PROJ_TAG
    if b not in proj or e not in proj:
        fail('projects.md spherex region markers absent')
    else:
        cur = proj.split(b, 1)[1].split(e, 1)[0].strip('\n')
        if cur != ent.strip('\n'):
            rc = 1
            print('STALE-REGION: projects.md spherex region is stale')
            for i, (x, y) in enumerate(zip(ent.split('\n'), cur.split('\n'))):
                if x != y:
                    print(' L%d: want %r got %r' % (i + 1, x[:120], y[:120]))
                    break
        rh = numeral_hits(cur)
        if rh:
            fail('UNBOUND-NUMERAL projects.md spherex region: %s' % ', '.join(sorted(set(rh))))
    llms = (DOCS / 'llms.txt').read_text()
    want_line = llms_line(D)
    lines = [r for r in llms.split('\n') if r.startswith(LLMS_ANCHOR)]
    if len(lines) != 1:
        fail('llms.txt spherex line count %d' % len(lines))
    elif lines[0] != want_line:
        rc = 1
        print('STALE-LINE: llms.txt spherex line stale')
        for i, (x, y) in enumerate(zip(want_line, lines[0])):
            if x != y:
                print(' col %d: want %r got %r' % (i, want_line[i:i + 60], lines[0][i:i + 60]))
                break
        lh = numeral_hits(lines[0])
        if lh:
            fail('UNBOUND-NUMERAL llms.txt spherex line: %s' % ', '.join(sorted(set(lh))))
    print('CHECK', 'PASS' if rc == 0 else 'FAIL',
          '(%d facts, %d guards, page %d B)' % (len(D['facts']), D['n_guards'], len(want)))
    return rc


def cmd_live(a):
    D = build(live=a.live_file or LIVE, logs=a.logs or LOGS)
    page = render(D)
    out = Path(os.path.expanduser(a.out)) if a.out else Path('/tmp/spherex_live_page.md')
    _write(out, page)
    served_p = DOCS / PAGE
    served = served_p.read_text() if served_p.is_file() else ''
    live_facts = dict(D['facts'])
    FACTS.clear()
    RULES.clear()
    vf, gf = set(live_facts), set(load()['facts'])
    if vf != gf:
        print('LIVE-FACT-DRIFT only in live %s; only in vendor %s'
              % (sorted(vf - gf)[:5], sorted(gf - vf)[:5]))
        return 1
    print('LIVE page %d B -> %s; served %d B; facts %d/%d identical; match %s'
          % (len(page), _redact(str(out)), len(served), len(vf), len(gf),
             'YES' if page == served else 'NO'))
    if page != served:
        print('LIVE-PAGE-DRIFT the served page is not what the live pilot renders')
        return 1
    return 0


def cmd_self_test(a):
    facts(VROOT) if (VROOT / 'pin.json').is_file() else None
    if FACTS:
        facts_more(VROOT)
        missing = sorted(k for k in RULES if k not in FACTS)
        extra = sorted(k for k in FACTS if k not in RULES)
        if missing or extra:
            print('SELF-TEST FAIL missing=%s extra=%s' % (missing[:4], extra[:4]))
            return 1
    for pat in (r'\d{4}[-/]\d{2}', r'p\s*[=<]\s*0?\.0*\d+'):
        if re.search(pat, 'p=1e-09') is None:
            print('SELF-TEST FAIL: detector regex %s dead' % pat)
            return 1
    print('SELF-TEST PASS')
    return 0


def main():
    global LIVE, LOGS, DOCS
    ap = argparse.ArgumentParser()
    ap.add_argument('--live-spherex', dest='live', default=None)
    ap.add_argument('--logs', default=None)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--sync-spherex', action='store_true')
    ap.add_argument('--vendor', action='store_true')
    ap.add_argument('--verify-vendor', action='store_true')
    ap.add_argument('--emit-facts', action='store_true')
    ap.add_argument('--compute-arrays', action='store_true')
    ap.add_argument('--figures', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--vendor-root', default=None)
    ap.add_argument('--live-file', dest='live_file', default=None)
    ap.add_argument('--docs', default=None)
    ap.add_argument('--arr-dir', default=None)
    ap.add_argument('--fig-dir', dest='fig_dir', default=None)
    ap.add_argument('--out-dir', dest='out_dir', default=None)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    if a.docs:
        DOCS = Path(os.path.expanduser(a.docs))
    if a.live:
        LIVE = Path(os.path.expanduser(a.live))
    if a.logs:
        LOGS = Path(os.path.expanduser(a.logs))
    if a.arr_dir is None:
        a.arr_dir = str(VROOT / 'arrays')
    if a.fig_dir is None:
        a.fig_dir = str(DOCS / 'assets')
    if a.out_dir is None:
        a.out_dir = a.fig_dir
    if a.self_test:
        sys.exit(cmd_self_test(a))
    if a.compute_arrays:
        sys.exit(cmd_compute_arrays(a))
    if a.figures:
        sys.exit(cmd_figures(a))
    if a.vendor:
        sys.exit(cmd_vendor(a))
    if a.verify_vendor:
        sys.exit(cmd_verify_vendor(a))
    if a.emit_facts:
        sys.exit(cmd_emit_facts(a))
    if a.check:
        sys.exit(cmd_check(a))
    if a.sync_spherex:
        sys.exit(cmd_sync(a))
    if a.live_file:
        sys.exit(cmd_live(a))
    ap.print_help()
    sys.exit(2)


if __name__ == '__main__':
    main()
