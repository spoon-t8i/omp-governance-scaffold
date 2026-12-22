#!/usr/bin/env python3
"""Render docs/euclid-lenses.md from the sealed Euclid DR1 strong-lens pilot.

Every published numeral is re-derived from the receipts vendored under
harness/vendor/euclid_lenses_pilot/. The pilot tree itself lives outside the
repo (default ~/tmp/euclid_lenses_pilot): --vendor seals a redacted snapshot,
--verify-vendor proves the snapshot still matches the live tree.

Modes:
  --check            vendor integrity + rendered page + generated regions
  --sync-euclid      re-vendor, render page, splice projects.md + llms.txt
  --vendor           seal redacted snapshot from the live pilot tree
  --verify-vendor    re-hash snapshot; cross-check live tree when present
  --emit-facts       print the bound facts as JSON
  --compute-arrays   regenerate the sealed pixel arrays from the live cutouts (needs live)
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
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_scrub import file_leaks  # noqa: E402  one privacy rule, graded once

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / 'docs'
VROOT = REPO / 'harness' / 'vendor' / 'euclid_lenses_pilot'
PAGE = 'euclid-lenses.md'
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold/euclid-lenses.html'
PROJ_TAG = 'euclid-entry'
LLMS_ANCHOR = '- [Euclid DR1 Strong Lens Pilot]('
RUN_SUB = 'run/euclid-pilot-2026-12-18'
JSON_NAMES = ('euclid_pilot_receipt.json', 'budget_receipt.json', 'artifact_L2-15.json')
SCRIPT_NAMES = ('euclid_harness.py', 'fetch_targets.py', 'fits_cutout.py',
                'lens_analysis.py', 'make_receipt.py', 'preflight_fetch.py',
                'select_leg2.py', 'test_euclid_mutations.py', 'test_preflight_gate.py')
LOGMAP = {'logs/preflight_gate.log': 'preflight_gate.log',
          'logs/euclid_harness.log': 'euclid_harness.log',
          'logs/euclid_mutants.log': 'harness_mutants_raw.log'}


FIG_NAMES = ('euclid_grade_a_lens.png', 'euclid_artefact_candidate.png',
             'euclid_injection_and_scorecard.png')


def _arrdir():
    return Path(os.environ.get('EUCLID_ARR_DIR', '/tmp/euclid_arrays'))


def _live_dir():
    return Path(os.path.expanduser(os.environ.get(
        'EUCLID_LIVE', '~/tmp/euclid_lenses_pilot')))


def _showcase(r):
    # Highest-scoring recovered injection trial: the planted arc shown in Figure 3.
    best = None
    for x in r['leg2']['injection_rows']:
        for t in x['injection']:
            if t['recovered'] and t['z'] is not None and \
                    (best is None or (t['z'], -t['R_inj_px']) > (best['z'], -best['R_inj_px'])):
                best = dict(t, tid=x['tid'])
    if best is None:
        die('SHOWCASE-MISSING no recovered injection trial')
    return best


def _grade_a_best(r):
    return max((x for x in r['leg1']['rows']
                if x.get('grade') == 'A' and x.get('z') is not None),
               key=lambda x: (x['z'], x['tid']))


def die(msg):
    print('euclid_docs_gen: ' + msg)
    sys.exit(1)


def C(n):
    return f'{n:,}'


def _redact(text):
    t = text.replace('/home/snoop', '$HOME')
    t = re.sub(r'(?i)(awsaccesskeyid|aws_secret_access_key|x-amz-security-token)'
               r'["\':= ]+[A-Za-z0-9/+=._-]{6,}', r'\1=[REDACTED]', t)
    return t


def vendable(raw):
    try:
        return _redact(raw.decode('utf-8'))
    except UnicodeDecodeError:
        return None


def strict(path):
    def bad(x):
        raise SystemExit(f'euclid_docs_gen: NaN/Inf in {path}')
    with open(path) as f:
        return json.load(f, parse_constant=bad)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha_tree(root, files):
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(rel.encode())
        h.update(b'\0')
        h.update(bytes.fromhex(sha(root / rel)))
    return h.hexdigest()


def scaffold_commit():
    return subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'],
                          capture_output=True, text=True).stdout.strip()


def N(F, k):
    return f'<!--fact:{k}-->{F[k][0]}<!--/fact-->'


def _live(a):
    return Path(os.path.expanduser(a.live_euclid))


def _logs(a):
    return Path(os.path.expanduser(a.logs))


def _logtext(logs_dir, rel, src):
    for name in (Path(rel).name, src):
        p = Path(logs_dir) / name
        if p.is_file():
            return p.read_text()
    die(f'LOG-MISSING {rel}')


def read_logs(logs_dir):
    L = {
        'pre': _logtext(logs_dir, 'logs/preflight_gate.log', 'preflight_gate.log'),
        'har': _logtext(logs_dir, 'logs/euclid_harness.log', 'euclid_harness.log'),
        'mut': _logtext(logs_dir, 'logs/euclid_mutants.log', 'harness_mutants_raw.log'),
    }
    tal = {
        't_pass': sum(1 for ln in L['pre'].splitlines() if ln.startswith('PASS ')),
        't_fail': sum(1 for ln in L['pre'].splitlines() if ln.startswith('FAIL ')),
    }
    m = re.search(r'HARNESS PASS: (\d+) checks', L['har'])
    tal['h_checks'] = int(m.group(1)) if m else 0
    m = re.search(r'MUTATIONS PASS (\d+)/(\d+)', L['mut'])
    tal['m_pass'] = int(m.group(1)) if m else -1
    tal['m_total'] = int(m.group(2)) if m else -1
    return L, tal


def facts(r, b, art, L, tal, pin):
    R = RUN_SUB + '/euclid_pilot_receipt.json#'
    Bs = RUN_SUB + '/budget_receipt.json#'
    A = RUN_SUB + '/artifact_L2-15.json#'
    m, bd, l1, l2 = r['meta'], r['budget'], r['leg1'], r['leg2']
    dp, ng, jf = m['detector_params'], l2['null_gate'], l2['injection_flags']
    sens, bench, jit = l2['injection_sensitivity'], l1['bench'], art['jitter']
    sd = l2['subthreshold_documented'][0]
    hosts = sorted({re.match(r'https?://([^/]+)/', e['url']).group(1)
                    for e in b['entries']})
    errs = sum(1 for e in b['entries'] if e['decision'] == 'error')
    F = {}

    def add(k, v, src):
        F[k] = (str(v), src)

    add('project', m['project'], R + 'meta.project')
    add('run-id', m['run'], R + 'meta.run')
    add('date-pilot', m['date_utc'], R + 'meta.date_utc')
    add('detector', m['detector'], R + 'meta.detector')
    add('seed', dp['seed'], R + 'meta.detector_params.seed')
    shp = l1['intake']['pixel_geometry']['shape']
    add('cutout-px', f'{shp[0]}×{shp[1]}', R + 'leg1.intake.pixel_geometry.shape')
    add('pixel-scale', dp['pixel_scale_arcsec'], R + 'meta.detector_params.pixel_scale_arcsec')
    add('psf', dp['psf_fwhm_arcsec'], R + 'meta.detector_params.psf_fwhm_arcsec')
    add('theta-min', dp['theta_E_range_arcsec'][0], R + 'meta.detector_params.theta_E_range_arcsec')
    add('theta-max', dp['theta_E_range_arcsec'][1], R + 'meta.detector_params.theta_E_range_arcsec')
    add('annulus-bins', dp['azimuthal_bins'], R + 'meta.detector_params.azimuthal_bins')
    add('r-min', dp['R_px'][0], R + 'meta.detector_params.R_px')
    add('r-max', dp['R_px'][1], R + 'meta.detector_params.R_px')
    add('shuffles', dp['null_shuffles'], R + 'meta.detector_params.null_shuffles')
    add('screen-k', dp['screen_k_sigma'], R + 'meta.detector_params.screen_k_sigma')
    add('t-max', dp['T_max'], R + 'meta.detector_params.T_max')
    add('sym-max', dp['sym_max'], R + 'meta.detector_params.sym_max')
    add('cov-min', dp['coverage_window_deg'][0], R + 'meta.detector_params.coverage_window_deg')
    add('cov-max', dp['coverage_window_deg'][1], R + 'meta.detector_params.coverage_window_deg')
    add('smooth-noise', dp['smooth_noise_unit_QSM'], R + 'meta.detector_params.smooth_noise_unit_QSM')
    add('zenodo', m['sources']['zenodo_record'], R + 'meta.sources.zenodo_record')
    add('match-radius', m['sources']['uncatalogued_match_radius_arcsec'], R + 'meta.sources.uncatalogued_match_radius_arcsec')
    add('budget-cap', C(bd['cap_bytes']), R + 'budget.cap_bytes')
    add('budget-spent', C(bd['gated_bytes_spent']), R + 'budget.gated_bytes_spent')
    add('budget-pct', f"{bd['gated_bytes_spent'] / bd['cap_bytes'] * 100:.1f}%", R + 'budget.gated_bytes_spent')
    add('max-file', C(bd['max_single_file_bytes']), R + 'budget.max_single_file_bytes')
    add('file-ceiling', C(bd['single_file_ceiling_bytes']), R + 'budget.single_file_ceiling_bytes')
    add('transfers', bd['completed_transfers'], R + 'budget.completed_transfers')
    add('ledger-entries', bd['ledger_entries'], R + 'budget.ledger_entries')
    add('hosts-list', '; '.join(hosts), Bs + 'entries[].url')
    add('err-count', errs, Bs + 'entries[].decision')
    add('probe-decision', r['ungated_probe']['decision'], R + 'ungated_probe.decision')
    add('probe-answered', C(r['ungated_probe']['attempted_content_length_bytes']), R + 'ungated_probe.attempted_content_length_bytes')
    add('probe-retained', r['ungated_probe']['bytes_retained'], R + 'ungated_probe.bytes_retained')
    add('waiver-date', b['waiver']['date'], Bs + 'waiver.date')
    add('waiver-exempt', C(b['waiver']['exempt_bytes']), Bs + 'waiver.exempt_bytes')
    add('waiver-terms', b['waiver']['terms'], Bs + 'waiver.terms')
    add('leg1-n', l1['n'], R + 'leg1.n')
    add('grade-a-n', len(bench['z_A']), R + 'leg1.bench.z_A')
    add('grade-x-n', len(bench['z_X']), R + 'leg1.bench.z_X')
    add('median-a', bench['median_A'], R + 'leg1.bench.median_A')
    add('median-x', bench['median_X'], R + 'leg1.bench.median_X')
    add('mw-u', bench['mannwhitney_U'], R + 'leg1.bench.mannwhitney_U')
    add('mw-frac', bench['mannwhitney_rank_frac'], R + 'leg1.bench.mannwhitney_rank_frac')
    add('mw-p', bench['mannwhitney_p_one_sided'], R + 'leg1.bench.mannwhitney_p_one_sided')
    add('floor-z', bench['grade_x_floor_z'], R + 'leg1.bench.grade_x_floor_z')
    add('recovery-a', bench['recovery_A_at_floor'], R + 'leg1.bench.recovery_A_at_floor')
    add('zmax-a', max(bench['z_A']), R + 'leg1.bench.z_A')
    add('zmax-x', max(bench['z_X']), R + 'leg1.bench.z_X')
    add('inj-trials', jf['n_trials'], R + 'leg2.injection_flags.n_trials')
    add('inj-radii', '/'.join(str(x) for x in sorted({i['R_inj_px'] for row in l2['injection_rows'] for i in row['injection']})), R + 'leg2.injection_rows[].injection[].R_inj_px')
    add('inj-amps', '/'.join(str(k) for k in sorted(sens, key=int)), R + 'leg2.injection_sensitivity')
    add('inj-thetas', '/'.join(str(x) for x in sorted({i['theta_E_inj_arcsec'] for row in l2['injection_rows'] for i in row['injection']})), R + 'leg2.injection_rows[].injection[].theta_E_inj_arcsec')
    for amp in sorted(sens, key=int):
        s = sens[amp]
        add(f'inj-amp-{amp}', amp, R + f'leg2.injection_sensitivity.{amp}')
        add(f'inj-m{amp}-clears', f"{s['z_clears']}/{s['trials']}", R + f'leg2.injection_sensitivity.{amp}')
        add(f'inj-m{amp}-rate', s['loc_rate'], R + f'leg2.injection_sensitivity.{amp}.loc_rate')
    tot_c = sum(s['z_clears'] for s in sens.values())
    tot_l = sum(s['localized'] for s in sens.values())
    add('inj-loc-pct', f'{tot_l / tot_c * 100:.0f}%', R + 'leg2.injection_sensitivity.*.localized')
    add('inj-loc-px', '±2 px (±0.2")', R + 'leg2.injection_flags.localization_precise_among_clears')
    add('inj-misses', len(l2['injection_misses_24sigma']), R + 'leg2.injection_misses_24sigma')
    add('inj-miss-tid', '; '.join(f"{x['tid']} at radius {x['R_inj_px']}" for x in l2['injection_misses_24sigma']), R + 'leg2.injection_misses_24sigma')
    add('inj-verdict', l2['injection_verdict'], R + 'leg2.injection_verdict')
    add('leg2-targets', l2['n_manifest'], R + 'leg2.n_manifest')
    add('leg2-analyzed', l2['n_analyzed'], R + 'leg2.n_analyzed')
    add('leg2-errors', l2['n_error'], R + 'leg2.n_error')
    add('leg2-nomatch', l2['uncatalogued_check']['targets_with_eclipse_match_within_5arcsec'], R + 'leg2.uncatalogued_check.targets_with_eclipse_match_within_5arcsec')
    add('p995-max', ng['empirical_p995_max'], R + 'leg2.null_gate.empirical_p995_max')
    add('gate', ng['snr_lens_null_gate'], R + 'leg2.null_gate.snr_lens_null_gate')
    add('leg2-candidates', len(l2['candidates']), R + 'leg2.candidates')
    add('leg2-verdict', l2['real_data_verdict'], R + 'leg2.real_data_verdict')
    add('f-clean', l2['intake']['f_clean_min'], R + 'leg2.intake.f_clean_min')
    add('art-z', sd['z'], R + 'leg2.subthreshold_documented[0].z')
    add('art-centers', sd['jitter']['centers'], R + 'leg2.subthreshold_documented[0].jitter.centers')
    add('art-clears', sd['jitter']['clears_gate_at_centers'], R + 'leg2.subthreshold_documented[0].jitter.clears_gate_at_centers')
    add('art-verdict', sd['verdict'], R + 'leg2.subthreshold_documented[0].verdict')
    add('art-min-z', art['min_z'], A + 'min_z')
    add('art-arc-accept', art['n_arc_accept'], A + 'n_arc_accept')
    add('art-theta-min', min(j['theta_E'] for j in jit), A + 'jitter[].theta_E')
    add('art-theta-max', max(j['theta_E'] for j in jit), A + 'jitter[].theta_E')
    add('tally-gate-pass', tal['t_pass'], 'logs/preflight_gate.log')
    add('tally-gate-fail', tal['t_fail'], 'logs/preflight_gate.log')
    add('harness-checks', tal['h_checks'], 'logs/euclid_harness.log')
    add('mutants-pass', tal['m_pass'], 'logs/euclid_mutants.log')
    add('mutants-total', tal['m_total'], 'logs/euclid_mutants.log')
    ga = _grade_a_best(r)
    add('ga-tid', ga['tid'], R + 'leg1.rows[grade=A].z max')
    add('ga-theta', ga['theta_E_arcsec'], R + 'leg1.rows[grade=A].theta_E_arcsec')
    show = _showcase(r)
    SRC = R + 'leg2.injection_rows[].injection[] recovered z max'
    add('inj-show-tid', show['tid'], SRC)
    add('inj-show-amp', show['amp_mad'], SRC + '.amp_mad')
    add('inj-show-r', show['R_inj_px'], SRC + '.R_inj_px')
    add('inj-show-theta', show['theta_E_inj_arcsec'], SRC + '.theta_E_inj_arcsec')
    add('inj-show-rhat', show['R_hat_px'], SRC + '.R_hat_px')
    add('inj-show-z', show['z'], SRC + '.z')
    add('inj-show-gate', show['gate_null_p995'], SRC + '.gate_null_p995')
    if pin.get('tree_digest'):
        add('tree-digest', pin['tree_digest'][:12], 'pin.json#tree_digest')
    return F


def guards(D):
    r, b, art = D['r'], D['b'], D['art']
    tal, L = D['tal'], D['logs']

    def g(why, cond):
        if not cond:
            die('GUARD: ' + why)
    show = _showcase(D['r'])
    g('injection showcase localised', abs(show['R_hat_px'] - show['R_inj_px']) <= 2
      and show['z'] > show['gate_null_p995'])

    m, bd, l1, l2 = r['meta'], r['budget'], r['leg1'], r['leg2']
    bench, ng, jf = l1['bench'], l2['null_gate'], l2['injection_flags']
    sd = l2['subthreshold_documented'][0]
    a15 = l2['artifact_L2-15']
    g('meta.project', m['project'] == 'euclid_lenses_pilot')
    g('meta.run', m['run'] == RUN_SUB.rsplit('/', 1)[-1])
    g('budget within cap', 0 < bd['gated_bytes_spent'] <= bd['cap_bytes'])
    g('ledger file agrees on entries', bd['ledger_entries'] == len(b['entries']))
    g('ledger file agrees on bytes', b['total_bytes'] == bd['gated_bytes_spent'])
    g('completed within entries', bd['completed_transfers'] <= bd['ledger_entries'])
    g('max file within ceiling', bd['max_single_file_bytes'] <= bd['single_file_ceiling_bytes'])
    g('probe retained zero', r['ungated_probe']['bytes_retained'] == 0)
    g('probe disclosed', r['ungated_probe']['decision'] == 'cap-breach-disclosed')
    g('waiver covers probe', b['waiver']['exempt_bytes'] ==
      r['ungated_probe']['attempted_content_length_bytes'])
    g('leg1 separation', bench['separation_pass']
      and bench['mannwhitney_p_one_sided'] <= 0.05
      and bench['mannwhitney_rank_frac'] >= 0.70)
    g('floor is Grade-X max', bench['grade_x_floor_z'] == max(bench['z_X']))
    g('z tails overlap', max(bench['z_A']) > bench['grade_x_floor_z'])
    g('leg1 rows', l1['n'] == len(l1['rows']) == len(bench['z_A']) + len(bench['z_X']))
    g('leg2 rows', l2['n_analyzed'] + l2['n_error'] == l2['n_manifest'] == len(l2['rows']))
    g('uncatalogued universe', l2['uncatalogued_check']['n_targets'] == l2['n_analyzed'])
    g('uncatalogued clean', l2['uncatalogued_check']['targets_with_eclipse_match_within_5arcsec'] == 0)
    g('gate max rule', ng['snr_lens_null_gate'] == max(ng['empirical_p995_max'], ng['grade_x_floor_z']))
    g('gate dominated by floor', ng['grade_x_floor_z'] == bench['grade_x_floor_z']
      and ng['snr_lens_null_gate'] == bench['grade_x_floor_z'])
    g('no surviving candidates', l2['candidates'] == [])
    g('honest null verdict', str(l2['real_data_verdict']).startswith('HONEST NULL'))
    g('L2-15 sole subthreshold', len(l2['subthreshold_documented']) == 1
      and sd['tid'] == 'L2-15' and sd['stat_gate_clears'] is True
      and sd['artifact_screen'] == 'FAIL' and sd['gate'] == ng['snr_lens_null_gate'])
    g('jitter screen rejects', sd['jitter']['centers'] == 5
      and sd['jitter']['clears_gate_at_centers'] == 1
      and sd['jitter']['min_z'] == min(j['z'] for j in art['jitter']))
    g('jitter artifact agrees', a15['jitter'] == art['jitter']
      and a15['gate'] == art['gate'] == ng['snr_lens_null_gate']
      and a15['min_z'] == art['min_z'])
    g('artifact below gate', art['min_z'] < ng['snr_lens_null_gate'])
    g('one center clears', a15['n_clear_gate_21.609'] == art['n_clear_gate_21.609'] == 1)
    g('injection flags', jf['flag_consistent'] and jf['localization_precise_among_clears']
      and jf['monotone_in_amp'])
    g('injection trials', jf['n_trials']
      == sum(s['trials'] for s in l2['injection_sensitivity'].values()) == 27)
    g('clears all localized', all(s['localized'] == s['z_clears']
                                 for s in l2['injection_sensitivity'].values()))
    g('misses match', len(l2['injection_misses_24sigma'])
      == l2['injection_sensitivity']['24']['trials'] - jf['n24_clears'] == 2)
    g('injection verdict', l2['injection_verdict'] == 'PASS')
    g('clean frames', l2['intake']['f_clean_min'] >= 0.99)
    g('gate log', 'ALL GATE TESTS PASS' in L['pre']
      and tal['t_fail'] == 0 and tal['t_pass'] > 0)
    g('harness log', tal['h_checks'] > 0 and 'HARNESS PASS' in L['har'])
    g('mutants log', tal['m_pass'] == tal['m_total'] > 0 and 'PASS clean' in L['mut'])


def build(r, b, art, logs_dir, pin):
    L, tal = read_logs(logs_dir)
    D = {'r': r, 'b': b, 'art': art, 'logs': L, 'tal': tal, 'pin': pin}
    D['facts'] = facts(r, b, art, L, tal, pin)
    guards(D)
    return D


def load(vroot=None, logs_dir=None):
    vroot = Path(vroot) if vroot else VROOT
    logs = Path(logs_dir) if logs_dir else vroot / 'logs'
    r = strict(vroot / 'run' / JSON_NAMES[0])
    b = strict(vroot / 'run' / JSON_NAMES[1])
    art = strict(vroot / 'run' / JSON_NAMES[2])
    pinp = vroot / 'pin.json'
    return build(r, b, art, logs, strict(pinp) if pinp.is_file() else {})


def norm_tables(md):
    """Kramdown parses a pipe table only at block boundaries: a table abutting
    a heading or prose line renders as raw escaped pipes, and a row split over
    two physical lines silently truncates the table. Guarantee one blank line
    before every table header row and after every table block; fenced blocks
    are left alone."""
    lines = md.split('\n')
    out = []
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith('```'):
            fence = not fence
        if fence:
            out.append(ln)
            continue
        if (out and ln.startswith('|') and i + 1 < len(lines)
                and lines[i + 1].startswith('|---') and out[-1].strip() != ''):
            out.append('')
        if (out and out[-1].startswith('|') and ln.strip() != ''
                and not ln.startswith('|')):
            out.append('')
        out.append(ln)
    return '\n'.join(out)


def render(D):
    F = D['facts']
    p = []
    w = p.append
    w('---')
    w('layout: default')
    w('title: Euclid DR1 Strong Lens Pilot')
    w('---')
    w('')
    w('# Euclid DR1 strong-lens pilot: a benchmarked detector, and an honest zero\n')
    w('| Question | Answer |')
    w('|---|---|')
    w(f'| New strong lenses claimed | {N(F, "leg2-candidates")} (honest null) |')
    w(f'| New sky fields searched | {N(F, "leg2-analyzed")} of {N(F, "leg2-targets")} selected'
      f' ({N(F, "leg2-errors")} could not be fetched) |')
    w(f'| Arc score a candidate must beat | {N(F, "gate")} (lensing SNR) |')
    w(f'| Detector benchmark on known lenses | exact one-sided p = {N(F, "mw-p")} |')
    w(f'| Planted fake arcs recovered | {N(F, "inj-m24-clears")} found at the brightest level;'
      f' {N(F, "inj-loc-pct")} of all detections placed within {N(F, "inj-loc-px")} |')
    w(f'| Download budget used | {N(F, "budget-spent")} of {N(F, "budget-cap")} bytes'
      f' ({N(F, "budget-pct")}) |')
    w(f'| Pilot closed | {N(F, "date-pilot")} |\n')
    w('## Part I — what this pilot did, in plain language\n')
    w('### What it looked for')
    w('When a foreground galaxy pulls on the light of a galaxy behind it, the background')
    w('galaxy can be stretched into a glowing arc — a *strong gravitational lens*.')
    w('This pilot searched Euclid DR1 images around sky targets that the ECLIPSE')
    w('catalogue of Euclid DR1 strong lenses does **not** already list as lenses:')
    w(f'every analysed target sits more than {N(F, "match-radius")} arcsec from any')
    w('catalogued lens, so a positive would have been genuinely new sky.\n')
    w('### Why it was tested on known lenses first')
    w('A detector is only trustworthy on unknown sky if it first separates objects')
    w('whose answer we already know. Two published groups from the ECLIPSE catalogue')
    w(f'(Zenodo record {N(F, "zenodo")}) were scored: {N(F, "grade-a-n")} Grade A')
    w(f'(confident lenses) and {N(F, "grade-x-n")} Grade X (rejected, probably not')
    w('lenses). The detector scored the two groups apart as *distributions* — median')
    w(f'Grade A {N(F, "median-a")} vs Grade X {N(F, "median-x")}, Mann-Whitney')
    w(f'U = {N(F, "mw-u")} (rank fraction {N(F, "mw-frac")}, exact one-sided')
    w(f'p = {N(F, "mw-p")}). The separation is real but partial: the best Grade A')
    w(f'object scores {N(F, "zmax-a")}, above the best Grade X score')
    w(f'({N(F, "zmax-x")}), so one high score cannot certify a single object by')
    w('itself. That is why every survivor also faces an artefact screen.\n')
    w('![Grade A lens: raw Euclid VIS cutout, recovered foreground galaxy, and '
      'subtraction residual with the Einstein radius marked](assets/euclid_grade_a_lens.png)')
    w(f'*Figure 1. One field, three stages, for {N(F, "ga-tid")}: the raw VIS cutout;')
    w(f'the smooth elliptical model of its foreground galaxy; the residual after')
    w(f'subtraction with the recovered Einstein radius ({N(F, "ga-theta")}″) as a dashed')
    w(f'circle and a {N(F, "psf")} PSF scale note. Its arc score, {N(F, "zmax-a")}, clears')
    w(f'the Grade-X floor {N(F, "floor-z")}: a known lens, recovered from behind its own')
    w('glare.*\n')
    w('### Why fake arcs were planted')
    w('A search that finds nothing proves nothing unless it can find something it')
    w('deliberately hid. Synthetic arcs were injected into real image frames:')
    w(f'{N(F, "inj-trials")} trials, arc radii {N(F, "inj-radii")} px, lens radii')
    w(f'{N(F, "inj-thetas")}", brightness {N(F, "inj-amps")}× the background noise.')
    w('Every injected arc that cleared the detection gate was placed within')
    w(f'{N(F, "inj-loc-px")} of the truth ({N(F, "inj-loc-pct")}), and the hit rate')
    w(f'rose with brightness: {N(F, "inj-m6-clears")}, {N(F, "inj-m12-clears")} and')
    w(f'{N(F, "inj-m24-clears")} of nine trials at the three levels')
    w(f'(verdict {N(F, "inj-verdict")}). {N(F, "inj-misses")} of the brightest')
    w(f'injections escaped on one noisy field ({N(F, "inj-miss-tid")}) — disclosed,\n')
    w('### The one candidate that passed the first screen')
    w('On real data, exactly one object cleared the statistical gate: an arc score')
    w(f'of {N(F, "art-z")} against the required {N(F, "gate")}. Before believing')
    w('it, the fit was re-centred at different spots around the claimed lens.')
    w(f'Across {N(F, "art-centers")} recentrings only {N(F, "art-clears")} still')
    w('cleared the gate, and the fitted lens size wandered between')
    w(f'{N(F, "art-theta-min")}" and {N(F, "art-theta-max")}" depending on where the')
    w('centre was put — the signature of a chance alignment of light, not a lens.')
    w('It was killed as an artefact, with the receipt verdict:')
    w(f'*{N(F, "art-verdict")}*. Surviving new lenses: {N(F, "leg2-candidates")}.\n')
    w('![The single statistical gate clearer: raw cutout, arc residual, and the '
      'centre-jitter rescore that killed it](assets/euclid_artefact_candidate.png)')
    w(f'*Figure 2. The one field that cleared the {N(F, "gate")} gate — and why it did')
    w(f'not survive. The residual shows a coherent arc at {N(F, "art-theta-min")}″–')
    w(f'{N(F, "art-theta-max")}″, but re-scoring the detector at the recorded jittered')
    w(f'centres (bars; solid line = the gate, dotted = the best jittered score) leaves')
    w(f'{N(F, "art-clears")} of {N(F, "art-centers")} clearings: the signal tracks the fit')
    w('window, not the sky.*\n')
    w('### Why finding nothing is still a result')
    w('The receipt states the outcome verbatim:')
    w(f'> {N(F, "leg2-verdict")}\n')
    w('A negative from a detector that separates known lenses, recovers planted arcs')
    w('and kills its own best candidate is evidence the search was honest — that is')
    w('what the pilot was built to be able to say.\n')
    w('![A planted arc recovered on a quiet Leg 2 field, recovery rate by planted '
      'brightness, and every real Leg 2 field scored against the gate](assets/euclid_injection_and_scorecard.png)')
    w(f'*Figure 3. Top: the brightest recovered planted arc — amplitude')
    w(f'{N(F, "inj-show-amp")}× noise planted at radius {N(F, "inj-show-r")} px into field')
    w(f'{N(F, "inj-show-tid")}, re-scored at {N(F, "inj-show-rhat")} px (dashed) with score')
    w(f'{N(F, "inj-show-z")}, far above that quiet field\u2019s own shuffle gate')
    w(f'{N(F, "inj-show-gate")}. Bottom-left: localisation rate by planted amplitude;')
    w(f'bottom-right: all {N(F, "leg2-analyzed")} real fields against the binding gate')
    w(f'{N(F, "gate")} — the amber bar is the artefact of Figure 2; nothing else')
    w('clears.*\n')
    w('## Part II — engineering record\n')
    w('### Claim boundary')
    w(f'No new strong lens is claimed ({N(F, "leg2-candidates")} candidates')
    w('survive the combined gate and centre-jitter artefact screen). The detector')
    w('shows distribution-level, not per-object, discrimination. Every numeral on')
    w('this page is bound to a receipt path in hidden fact spans;')
    w('`harness/docs_gate.sh` re-derives them from the sealed snapshot under')
    w('`harness/vendor/euclid_lenses_pilot/` and fails the gate on any drift.\n')
    w('### Budget and transfer ledger')
    w('| Item | Value |')
    w('|---|---|')
    w(f'| Budget cap | {N(F, "budget-cap")} B |')
    w(f'| Gated bytes spent | {N(F, "budget-spent")} B ({N(F, "budget-pct")}) |')
    w(f'| Completed transfers | {N(F, "transfers")} of {N(F, "ledger-entries")} ledger rows'
      f' ({N(F, "err-count")} recorded transfer errors) |')
    w(f'| Largest single file | {N(F, "max-file")} B (per-file ceiling {N(F, "file-ceiling")} B) |')
    w(f'| Hosts | {N(F, "hosts-list")} |')
    w(f'| Ungated probe | full-tile probe answered {N(F, "probe-answered")} B with no '
      f'Content-Length; not completed ({N(F, "probe-decision")}), '
      f'{N(F, "probe-retained")} B retained |')
    w(f'| Operator waiver ({N(F, "waiver-date")}) | exempts {N(F, "waiver-exempt")} B: '
      f'{N(F, "waiver-terms")} |\n')
    w(f'### Detector {N(F, "detector")}')
    w('| Parameter | Value |')
    w('|---|---|')
    w(f'| Cutout | {N(F, "cutout-px")} px at {N(F, "pixel-scale")}"/px, PSF {N(F, "psf")}" FWHM |')
    w(f'| Einstein-radius bank | {N(F, "theta-min")}" – {N(F, "theta-max")}" |')
    w(f'| Azimuthal annulus | {N(F, "annulus-bins")} bins, R ∈ [{N(F, "r-min")},'
      f' {N(F, "r-max")}] px |')
    w(f'| Null distribution | {N(F, "shuffles")} azimuthal-shuffle draws |')
    w(f'| Arc acceptance | T ≤ {N(F, "t-max")}, symmetry ≤ {N(F, "sym-max")}, '
      f'coverage {N(F, "cov-min")}° – {N(F, "cov-max")}° |')
    w(f'| Artefact screen | {N(F, "screen-k")}σ centre-jitter re-centring; smooth-noise '
      f'unit QSM = {N(F, "smooth-noise")} |')
    w(f'| Seed | {N(F, "seed")} |\n')
    w('### Leg 1 — ECLIPSE Grade A vs Grade X benchmark')
    w('| Statistic | Value |')
    w('|---|---|')
    w(f'| Sample | {N(F, "leg1-n")} objects: {N(F, "grade-a-n")} Grade A + {N(F, "grade-x-n")} Grade X |')
    w(f'| Median score | A {N(F, "median-a")} / X {N(F, "median-x")} |')
    w(f'| Mann-Whitney | U = {N(F, "mw-u")}, rank fraction {N(F, "mw-frac")}, exact one-sided p = {N(F, "mw-p")} |')
    w(f'| Gate floor (= Grade-X max) | {N(F, "floor-z")} |')
    w(f'| Grade A scoring above the floor | {N(F, "recovery-a")} of {N(F, "grade-a-n")} |')
    w(f'| Tails overlap | max A {N(F, "zmax-a")} > floor {N(F, "floor-z")} = max X {N(F, "zmax-x")} |')
    w('')
    w('The floor is deliberately the Grade-X maximum: the gate is tuned to suppress')
    w('false positives, so only the strongest known lenses clear it — z is not a')
    w('one-to-one identifier, which is why Leg 2 adds an artefact screen.\n')
    w('### Positive control — synthetic arc injections')
    w(f'{N(F, "inj-trials")} trials; per level of {N(F, "inj-amps")}× noise:')
    w('| Amplitude (MAD) | Cleared gate | Localised among clears |')
    w('|---|---|---|')
    w(f'| {N(F, "inj-amp-6")} | {N(F, "inj-m6-clears")} | {N(F, "inj-m6-rate")} |')
    w(f'| {N(F, "inj-amp-12")} | {N(F, "inj-m12-clears")} | {N(F, "inj-m12-rate")} |')
    w(f'| {N(F, "inj-amp-24")} | {N(F, "inj-m24-clears")} | {N(F, "inj-m24-rate")} |')
    w('')
    w(f'All clears localised within {N(F, "inj-loc-px")} ({N(F, "inj-loc-pct")});')
    w(f'misses at the brightest level: {N(F, "inj-misses")} ({N(F, "inj-miss-tid")});')
    w(f'verdict {N(F, "inj-verdict")}.\n')
    w('### Leg 2 — the uncatalogued search')
    w(f'{N(F, "leg2-targets")} manifest targets, {N(F, "leg2-analyzed")} analysed')
    w(f'({N(F, "leg2-errors")} persistent fetch errors), clean-frame fraction at')
    w(f'least {N(F, "f-clean")}. No target lies within {N(F, "match-radius")}" of an')
    w(f'ECLIPSE entry ({N(F, "leg2-nomatch")} matches), so the searched sky is')
    w('uncatalogued by construction. The detection gate is')
    w(f'max(empirical shuffle tail {N(F, "p995-max")}, Grade-X floor')
    w(f'{N(F, "floor-z")}) = **{N(F, "gate")}**. Surviving candidates:')
    w(f'{N(F, "leg2-candidates")}. Verbatim receipt verdict:')
    w(f'> {N(F, "leg2-verdict")}\n')
    w('### The load-bearing rejection: L2-15 centre-jitter screen')
    w('The sole stat-gate clearer scored above the gate only when the fit centre sat')
    w('at one particular spot. The five recentrings are stored verbatim in the')
    w('receipt (`artifact_L2-15.json#jitter`; R, T and cov per detector table above):')
    w('')
    w('```text')
    w('dx  dy       z  R  theta_E      T  cov   sym')
    for j in D['art']['jitter']:
        w(f"{j['dx']:>2} {j['dy']:>3} {j['z']:>7} {j['R']:>2} {j['theta_E']:>7}"
          f" {j['T']:>6} {j['cov']:>4} {j['sym']:>5}")
    w('```')
    w('')
    w(f'{N(F, "art-arc-accept")} of {N(F, "art-centers")} centres pass arc')
    w(f'acceptance, yet only {N(F, "art-clears")} of {N(F, "art-centers")} clears')
    w(f'the gate (lowest recentred score {N(F, "art-min-z")} against {N(F, "gate")}).')
    w(f'Receipt verdict: *{N(F, "art-verdict")}*.\n')
    w('### Limitations')
    w(f'- The gate is pinned by the Grade-X floor ({N(F, "floor-z")}) rather than')
    w(f'  the shuffle tail ({N(F, "p995-max")}): high precision, reduced')
    w(f'  sensitivity — only {N(F, "recovery-a")} of {N(F, "grade-a-n")} known Grade')
    w('  A lenses score above it.')
    w(f'- Single {N(F, "cutout-px")} px cutout per target; lenses larger than')
    w(f'  {N(F, "theta-max")}" or fields with coverage below {N(F, "cov-min")}° are')
    w('  outside the template bank.')
    w(f'- {N(F, "inj-misses")} brightest-level injections escaped on one noisy field')
    w(f'  ({N(F, "inj-miss-tid")}).')
    w(f'- {N(F, "leg2-errors")} of {N(F, "leg2-targets")} manifest targets were never')
    w('  analysed (persistent fetch errors).')
    w('- Distribution-level benchmark only: a single high score stays ambiguous')
    w(f'  (max Grade A {N(F, "zmax-a")} vs floor {N(F, "floor-z")}).\n')
    w('### Verification and provenance')
    w('Tallies parsed from logs vendored verbatim under')
    w('`harness/vendor/euclid_lenses_pilot/logs/`: preflight fetch gate')
    w(f'{N(F, "tally-gate-pass")} pass / {N(F, "tally-gate-fail")} fail; harness')
    w(f'{N(F, "harness-checks")} checks; mutation controls {N(F, "mutants-pass")} of')
    w(f'{N(F, "mutants-total")} caught — strict NaN rejection, budget-cap breach,')
    w('fabricated injection recovery, sub-gate candidate promotion, plus the clean')
    w(f'control. Snapshot tree digest {N(F, "tree-digest")}; sealed from the')
    w(f'{N(F, "run-id")} receipts with host paths redacted. All JSON parsed')
    w('strict (NaN and Infinity rejected).')
    w('')
    w('### Figures')
    w('The three figures render by `--figures` from sealed pixel arrays under')
    w('`harness/vendor/euclid_lenses_pilot/arrays/`. `derivation.json` binds every')
    w('array to the cutout path, SHA-256 and receipt score it came from; the PNG')
    w('digests are pinned in `pin.json`, checksummed in `SHA256SUMS`, and re-checked')
    w('against the served files by `docs_gate.sh`.')
    return norm_tables('\n'.join(p) + '\n')


def _vend_files():
    base = (['run/' + n for n in JSON_NAMES] + sorted(LOGMAP)
            + ['scripts/' + n for n in SCRIPT_NAMES])
    for sub in ('figs', 'arrays'):
        d = VROOT / sub
        if d.is_dir():
            base += [f'{sub}/{p.name}' for p in sorted(d.iterdir()) if p.is_file()]
    return base


def _write(dest, text):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if text is None:
        die(f'cannot vendor undecodable source {dest}')
    dest.write_text(text)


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


def projects_entry(D):
    F = D['facts']
    return ('- **[Euclid DR1 Strong Lens Pilot](euclid-lenses.html)** — '
            'dual-track (plain-English + engineering) report of an honest-null strong-lens '
            f'search: detector {N(F, "detector")} separates ECLIPSE Grade A/X at exact '
            f'one-sided p = {N(F, "mw-p")} (Mann-Whitney U = {N(F, "mw-u")}); '
            f'**{N(F, "leg2-candidates")} new lenses** across {N(F, "leg2-analyzed")} '
            f'uncatalogued DR1 fields at gate {N(F, "gate")}, with {N(F, "inj-loc-pct")} of '
            f'{N(F, "inj-trials")} planted-arc trials localised when detected; the sole '
            'stat-gate clearer killed by a centre-jitter artefact screen; every digit '
            'generator-emitted from vendored receipts, '
            f'{N(F, "tally-gate-pass")}/{N(F, "tally-gate-fail")} preflight-gate '
            f'tests, budget {N(F, "budget-pct")} of cap. [llms]({SITE[:SITE.rfind("/") + 1]}llms.txt)')


def llms_line(D):
    F = D['facts']
    return (f'- [Euclid DR1 Strong Lens Pilot]({SITE}): Euclid DR1 strong-lens '
            f'detector benchmarked on ECLIPSE Grade A/X (median z {N(F, "median-a")} vs '
            f'{N(F, "median-x")}, exact p={N(F, "mw-p")}), then an honest-null search of '
            f'{N(F, "leg2-analyzed")} uncatalogued fields — {N(F, "leg2-candidates")} new '
            f'lenses, sole gate-clearer rejected as a centre-jitter artefact '
            f'({N(F, "art-clears")}/{N(F, "art-centers")} recentrings survive), all '
            'numerals machine-emitted from sealed receipts.')


def splice_region(text, tag, new):
    b, e = f'<!-- BEGIN GENERATED: {tag} -->', f'<!-- END GENERATED: {tag} -->'
    if b not in text or e not in text:
        die(f'missing region markers for {tag!r}; seed them in the target file first')
    pre, rest = text.split(b, 1)
    _, rest = rest.split(e, 1)
    return pre + b + '\n' + new.strip('\n') + '\n' + e + rest


def splice_line(text, anchor, new):
    if anchor not in text:
        die(f'anchor {anchor!r} not present in target')
    lines = text.split('\n')
    for i, ln in enumerate(lines):
        if ln.startswith(anchor):
            lines[i] = new
            return '\n'.join(lines)
    die(f'anchor {anchor!r} has no line')


def cmd_emit_facts(a):
    D = load()
    for k, (v, src) in D['facts'].items():
        print(json.dumps([k, str(v), src], allow_nan=False))
    print(f'emit-facts: {len(D["facts"])} facts')
    return 0


def cmd_vendor(a):
    live, logs = _live(a), _logs(a)
    rund = live / RUN_SUB
    if not (rund / JSON_NAMES[0]).is_file():
        die(f'pilot receipts absent under {_redact(str(live))}')
    VROOT.mkdir(parents=True, exist_ok=True)
    written = 0
    for name in JSON_NAMES:
        _write(VROOT / 'run' / name, vendable((rund / name).read_bytes()))
        written += 1
    for rel, src in LOGMAP.items():
        srcp = logs / src
        if not srcp.is_file():
            srcp = logs / Path(rel).name
        if not srcp.is_file():
            die(f'LOG-MISSING {src} under {_redact(str(logs))}')
        _write(VROOT / rel, _redact(srcp.read_text()))
        written += 1
    for name in SCRIPT_NAMES:
        _write(VROOT / 'scripts' / name, vendable((live / 'scripts' / name).read_bytes()))
        written += 1
    arr = _arrdir()
    if not (arr / 'derivation.json').is_file():
        die(f'ARRAYS-MISSING run --compute-arrays first ({_redact(str(arr))})')
    (VROOT / 'arrays').mkdir(parents=True, exist_ok=True)
    for p in sorted(arr.iterdir()):
        if p.is_file() and p.suffix in ('.npy', '.json'):
            (VROOT / 'arrays' / p.name).write_bytes(p.read_bytes())
            written += 1
    (VROOT / 'figs').mkdir(parents=True, exist_ok=True)
    figs = {}
    for name in FIG_NAMES:
        srcp = DOCS / 'assets' / name
        if not srcp.is_file():
            die(f'FIG-MISSING {name}: run --figures first')
        (VROOT / 'figs' / name).write_bytes(srcp.read_bytes())
        figs[name] = {'sha256': sha(srcp), 'bytes': srcp.stat().st_size}
        written += 1
    pin = {'generated_utc': None,
           'tree_digest': sha_tree(VROOT, _vend_files()),
           'scaffold_commit': scaffold_commit(),
           'pilot_receipt_sha256': hashlib.sha256(
               vendable((rund / JSON_NAMES[0]).read_bytes()).encode()).hexdigest(),
           'figures': figs}
    (VROOT / 'pin.json').write_text(json.dumps(pin, indent=1, allow_nan=False) + '\n')
    lines = []
    for p in sorted(VROOT.rglob('*')):
        if p.is_file() and p.name != 'SHA256SUMS' \
                and '__pycache__' not in p.parts and p.suffix != '.pyc':
            lines.append(f'{sha(p)}  {p.relative_to(VROOT).as_posix()}')
    (VROOT / 'SHA256SUMS').write_text('\n'.join(lines) + '\n')
    print(f'vendor: {written} files, tree_digest {pin["tree_digest"][:16]}')
    return 0


def cmd_verify(a):
    vroot = Path(os.path.expanduser(a.vendor_root)) if a.vendor_root else VROOT
    if not (vroot / 'pin.json').is_file():
        die('no vendored snapshot; --vendor first')
    pin = strict(vroot / 'pin.json')
    live, logs = _live(a), _logs(a)
    rc = 0
    sumsp = vroot / 'SHA256SUMS'
    if not sumsp.is_file():
        print('SUMS-DRIFT SHA256SUMS missing'); rc = 1
    else:
        for line in sumsp.read_text().splitlines():
            if not line.strip():
                continue
            want, rel = line.split('  ', 1)
            fp = vroot / rel
            if not fp.is_file() or sha(fp) != want:
                print(f'SUMS-DRIFT {rel}'); rc = 1
    # HOST-ABSENT: the live pilot tree and the campaign log dir are the peer this control
    # compares against, and neither is version-controlled. With either gone the parity
    # claim is not gradable on this box, so it gets its own verdict (rc 3) instead of a
    # drift the snapshot never committed. Digests, pin, arrays and the leak rule are still
    # graded, and a real drift outranks the partial verdict.
    host = live / RUN_SUB
    missing = [p for p in (host, logs) if not p.is_dir()]
    for p in missing:
        print(f'HOST-ABSENT {_redact(str(p))}')
    if not missing:
        for name in JSON_NAMES:
            lp = live / RUN_SUB / name
            v = vendable(lp.read_bytes()) if lp.is_file() else None
            vp = vroot / 'run' / name
            if v is None or not vp.is_file() or v != vp.read_text():
                print(f'VENDOR-DRIFT run/{name}'); rc = 1
        for rel, src in LOGMAP.items():
            srcp = logs / src
            if not srcp.is_file():
                srcp = logs / Path(rel).name
            vp = vroot / rel
            lv = None
            if srcp.is_file():
                try:
                    lv = _redact(srcp.read_text())
                except UnicodeDecodeError:
                    lv = None
            if lv is None or not vp.is_file() or lv != vp.read_text():
                print(f'VENDOR-DRIFT {rel}'); rc = 1
        for name in SCRIPT_NAMES:
            sp = live / 'scripts' / name
            v = vendable(sp.read_bytes()) if sp.is_file() else None
            vp = vroot / 'scripts' / name
            if v is None or not vp.is_file() or v != vp.read_text():
                print(f'VENDOR-DRIFT scripts/{name}'); rc = 1
    for name in FIG_NAMES:
        vp = vroot / 'figs' / name
        if not vp.is_file():
            print(f'FIGURE-MISSING figs/{name}'); rc = 1
        elif (pin.get('figures') or {}).get(name, {}).get('sha256') != sha(vp):
            print(f'FIGURE-DRIFT figs/{name}'); rc = 1
    if not (vroot / 'arrays' / 'derivation.json').is_file():
        print('ARRAYS-MISSING arrays/derivation.json'); rc = 1
    try:
        td = sha_tree(vroot, _vend_files())
    except OSError:
        td = 'missing'
    if td != pin.get('tree_digest'):
        print('PIN-DRIFT vendored tree does not match the pin digest'); rc = 1
    psha = pin.get('pilot_receipt_sha256')
    rp = vroot / 'run' / JSON_NAMES[0]
    if psha and (not rp.is_file() or sha(rp) != psha):
        print('PIN-DRIFT vendored pilot receipt differs from the pin'); rc = 1
    for p in sorted(vroot.rglob('*')):
        # Every text byte of the snapshot, not only the suffixes the rule was written
        # for: vendor_scrub.file_leaks is the rule the copy tool obeys.
        if p.is_file() and file_leaks(p):
            print(f'HOME-LEAK {_redact(str(p))}'); rc = 1
    if rc:
        print('VENDOR-VERIFY FAIL')
    elif missing:
        # rc 3: nothing the snapshot owns contradicts itself, and the live peer needed to
        # grade parity is not on this box. Not a pass, not a drift: see docs_gate.sh INFO.
        print('VENDOR-VERIFY PARTIAL host-absent'); rc = 3
    else:
        print('VENDOR-VERIFY PASS')
    return rc


def _load_pipeline():
    import importlib
    for base in (VROOT / 'scripts', _live_dir() / 'scripts'):
        if (base / 'lens_analysis.py').is_file():
            sys.path.insert(0, str(base))
            return importlib.import_module('lens_analysis')
    die('PIPELINE-MISSING lens_analysis.py not found in snapshot or live tree')


def cmd_compute_arrays(a):
    # Rebuild the figure pixel arrays from the live pilot cutouts, sealing every
    # array against its cutout path, SHA-256 and receipt score.
    import numpy as np
    la = _load_pipeline()
    live = Path(os.path.expanduser(a.live_euclid))
    rund = live / RUN_SUB
    if not (rund / JSON_NAMES[0]).is_file():
        die(f'pilot receipts absent under {_redact(str(rund))}')
    r = strict(rund / JSON_NAMES[0])
    art = strict(rund / JSON_NAMES[2])
    ga = _grade_a_best(r)
    sd = r['leg2']['subthreshold_documented'][0]
    show = _showcase(r)

    def field(mode, tid):
        # The fetch manifest was transient; the cutout filename IS the target id, so
        # each figure field binds to its on-disk path plus the digest sealed at render time.
        sp = rund / f'cutouts_{mode}' / f'{tid}_sci.fits'
        if not sp.is_file():
            die(f'FIELD-MISSING {mode}/{tid}: no cutout on disk')
        img, hdr = la.read_fits(sp)
        mask = ~np.isfinite(img)
        rms_p = sp.with_name(sp.name.replace('_sci.fits', '_rms.fits'))
        if rms_p.exists():
            rimg, _ = la.read_fits(rms_p)
            mask |= ~np.isfinite(rimg) | (rimg <= 0)
        img0 = np.where(np.isfinite(img), img, 0.0)
        res, xc, yc, ell = la.elliptical_subtract(img0, mask)
        res = la.conv2(res, la.SIG_PSF)
        return img0, res, float(xc), float(yc), hdr, '/'.join(sp.parts[-2:]), sha(sp)

    arr = _arrdir()
    arr.mkdir(parents=True, exist_ok=True)
    spec = []
    img, res, xc, yc, hdr, rel, s = field('leg1', ga['tid'])
    np.save(arr / 'fig1_raw.npy', img)
    np.save(arr / 'fig1_res.npy', res)
    spec.append({'fig': 'fig1', 'kind': 'grade_a', 'tid': ga['tid'], 'cutout': rel,
                 'sha256': s, 'z': ga['z'],
                 'theta_E_arcsec': ga['theta_E_arcsec'], 'xc': xc, 'yc': yc,
                 'ra': hdr.get('CRVAL1'), 'dec': hdr.get('CRVAL2')})
    img, res, xc, yc, hdr, rel, s = field('leg2', sd['tid'])
    np.save(arr / 'fig2_raw.npy', img)
    np.save(arr / 'fig2_res.npy', res)
    spec.append({'fig': 'fig2', 'kind': 'artefact', 'tid': sd['tid'], 'cutout': rel,
                 'sha256': s, 'z': sd['z'], 'ra': sd['ra'], 'dec': sd['dec'],
                 'gate': art['gate'], 'min_z': art['min_z'],
                 'theta_E_arcsec': sd['theta_E_arcsec'], 'xc': xc, 'yc': yc,
                 'jitter': art['jitter']})
    img, res, xc, yc, hdr, rel, s = field('leg2', show['tid'])
    b, mads = la.prep_b(la.ring_cube(res, xc, yc))
    sig = np.maximum(mads, 1.4826 * np.median(np.abs(res)) + 1e-12)
    amp = show['amp_mad'] * sig[show['R_inj_px'] - la.RG[0]]
    res2, _ = la.inject_arc(res, xc, yc, show['R_inj_px'], amp)
    np.save(arr / 'fig3_raw.npy', img)
    np.save(arr / 'fig3_res.npy', res2)
    spec.append({'fig': 'fig3', 'kind': 'injection', 'tid': show['tid'], 'cutout': rel,
                 'sha256': s, 'xc': xc, 'yc': yc,
                 'trial': {k: show[k] for k in ('R_inj_px', 'amp_mad', 'R_hat_px', 'z',
                                                'theta_E_inj_arcsec', 'gate_null_p995')},
                 'sens': {k: {'z_clears': v['z_clears'], 'localized': v['localized'],
                              'trials': v['trials']}
                          for k, v in r['leg2']['injection_sensitivity'].items()},
                 'scorecard': {'gate': r['leg2']['null_gate']['snr_lens_null_gate'],
                               'flag_tid': sd['tid'],
                               'fields': [{'tid': x['tid'], 'z': x['z']}
                                          for x in r['leg2']['rows'] if 'z' in x]}})
    deriv = {'note': 'figure pixel arrays sealed from the pilot cutouts; each bound '
                     'to its cutout path, SHA-256 and receipt score',
             'pipeline': 'elliptical_subtract + conv2(SIG_PSF) (vendored '
                         'scripts/lens_analysis.py), injection amplitude amp_mad x sig',
             'pixel_scale_arcsec': 0.1, 'figures': spec}
    (arr / 'derivation.json').write_text(json.dumps(deriv, indent=1, allow_nan=False) + '\n')
    print(f'compute-arrays: {len(spec)} fields -> {_redact(str(arr))}')
    return 0


def cmd_figures(a):
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    arr = _arrdir()
    if not (arr / 'derivation.json').is_file():
        die(f'ARRAYS-MISSING run --compute-arrays first ({_redact(str(arr))})')
    deriv = strict(arr / 'derivation.json')
    S = {s['fig']: s for s in deriv['figures']}
    out = DOCS / 'assets'
    out.mkdir(parents=True, exist_ok=True)
    ACC, GATE, OK, WARN, MUT = '#56B4E9', '#D55E00', '#009E73', '#E69F00', '#8A8F98'

    def panels(vals):
        v = np.sort(np.abs(np.asarray(vals)).ravel())
        s = max(v[int(0.997 * (v.size - 1))], 1e-12)
        return np.arcsinh(np.asarray(vals) / (s / 8.0))

    def frame(ax, vals, title):
        ax.imshow(panels(vals), cmap='gray', origin='lower')
        ax.set_title(title, fontsize=9)
        ax.set_xticks([]); ax.set_yticks([])

    def circle(ax, s, r_px, ls='--', color=ACC):
        th = np.linspace(0, 2 * np.pi, 240)
        ax.plot(s['xc'] + r_px * np.cos(th), s['yc'] + r_px * np.sin(th),
                ls, color=color, lw=1.2)

    def scale_bar(ax, arcsec):
        x0, y0 = 6, 6
        ax.plot([x0, x0 + arcsec / 0.1], [y0, y0], color='white', lw=2)
        ax.text(x0, y0 + 3, f'{arcsec}\u2033', color='white', fontsize=7)

    def coords(s):
        s = {k: float(s[k]) for k in ('ra', 'dec') if s.get(k) is not None}
        return (f"RA {s['ra']:.4f}° Dec {s['dec']:.4f}°"
                if s.get('ra') is not None and s.get('dec') is not None else '')

    s = S['fig1']
    raw = np.load(arr / 'fig1_raw.npy'); res = np.load(arr / 'fig1_res.npy')
    fig, axs = plt.subplots(1, 3, figsize=(9.4, 3.5), constrained_layout=True)
    frame(axs[0], raw, 'raw VIS cutout')
    frame(axs[1], raw - res, 'foreground galaxy (raw minus residual)')
    frame(axs[2], res, 'residual: arc survives')
    circle(axs[2], s, s['theta_E_arcsec'] / 0.1)
    scale_bar(axs[0], 2.0)
    fig.suptitle(f"Grade A lens {s['tid']}: arc score {s['z']}, Einstein radius "
                 f"{s['theta_E_arcsec']}\u2033  {coords(s)}", fontsize=10)
    fig.savefig(out / 'euclid_grade_a_lens.png', dpi=220)
    plt.close(fig)

    s = S['fig2']
    raw = np.load(arr / 'fig2_raw.npy'); res = np.load(arr / 'fig2_res.npy')
    jit = s['jitter']
    fig, axs = plt.subplots(1, 3, figsize=(9.4, 3.5), constrained_layout=True)
    frame(axs[0], raw, 'raw VIS cutout')
    frame(axs[1], res, 'residual: arc at the fitted centre')
    circle(axs[1], s, jit[0]['R'], ls=':')
    ax = axs[2]
    xs = range(1, len(jit) + 1)
    zs = [j['z'] for j in jit]
    ax.bar(xs, zs, color=[OK if z >= s['gate'] else MUT for z in zs], width=0.7)
    ax.axhline(s['gate'], color=GATE, lw=1.2)
    ax.axhline(s['min_z'], color='black', lw=0.8, ls=':')
    ax.set_xticks(list(xs))
    ax.set_xticklabels([f"({j['dx']:+g},{j['dy']:+g})" for j in jit], fontsize=7)
    n_clear = sum(1 for z in zs if z >= s['gate'])
    ax.set_title(f"jittered-centre rescore: {n_clear}/{len(jit)} clear the gate", fontsize=9)
    fig.suptitle(f"Stat-gate clearer {s['tid']} killed by the artefact screen: "
                 f"score {s['z']} vs gate {s['gate']}  {coords(s)}", fontsize=10)
    fig.savefig(out / 'euclid_artefact_candidate.png', dpi=220)
    plt.close(fig)

    s = S['fig3']
    raw = np.load(arr / 'fig3_raw.npy'); res = np.load(arr / 'fig3_res.npy')
    t = s['trial']
    fig = plt.figure(figsize=(9.4, 6.2), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])
    a0 = fig.add_subplot(gs[0, 0]); frame(a0, raw, 'raw quiet field')
    a1 = fig.add_subplot(gs[0, 1]); frame(a1, res, 'planted arc in residual')
    circle(a1, s, t['R_inj_px'], ls='-', color=GATE)
    circle(a1, s, t['R_hat_px'], ls='--', color=ACC)
    a1.text(4, 92, f"planted {t['R_inj_px']} px / found {t['R_hat_px']} px",
            color='white', fontsize=7)
    ax = fig.add_subplot(gs[1, :2])
    sens = s['sens']
    lv = sorted(sens, key=int)
    rates = [100.0 * sens[k]['localized'] / sens[k]['trials'] for k in lv]
    ax.bar([f'{k}x' for k in lv], rates, color=[MUT if r < 100 else OK for r in rates],
           width=0.55)
    for x, k in zip(range(len(lv)), lv):
        ax.text(x, rates[x] + 2, f"{sens[k]['localized']}/{sens[k]['trials']}",
                ha='center', fontsize=8)
    ax.set_ylim(0, 115); ax.set_ylabel('% localised at R_inj', fontsize=8)
    ax.set_xlabel('planted arc amplitude (MAD units)', fontsize=8)
    ax.tick_params(labelsize=8)
    ax2 = fig.add_subplot(gs[:, 2])
    sc = s['scorecard']
    fl = sorted(sc['fields'], key=lambda x: -(x['z'] if x['z'] is not None else -99))
    zs = [x['z'] if x['z'] is not None else 0 for x in fl]
    ax2.barh(range(len(fl))[::-1], zs,
             color=[WARN if x['tid'] == sc['flag_tid'] else MUT for x in fl], height=0.75)
    ax2.axvline(sc['gate'], color=GATE, lw=1.2)
    ax2.set_ylabel('field score z (sorted)', fontsize=8)
    ax2.set_xlabel(f"binding gate {sc['gate']}", fontsize=8)
    ax2.tick_params(labelsize=6); ax2.set_yticks([])
    fig.suptitle(f"Recovery control: planted arc in quiet field {s['tid']} scores "
                 f"{t['z']} over its own gate {t['gate_null_p995']}; then all real fields",
                 fontsize=10)
    fig.savefig(out / 'euclid_injection_and_scorecard.png', dpi=220)
    plt.close(fig)
    for name in FIG_NAMES:
        p = out / name
        print(f'figure {name} {sha(p)[:12]} {p.stat().st_size:,} B')
    return 0


def cmd_sync(a):
    if not (VROOT / 'run').is_dir():
        die('vendored snapshot missing; --vendor first')
    cmd_compute_arrays(a)
    cmd_figures(a)
    cmd_vendor(a)
    D = load()
    page = render(D)
    (DOCS / PAGE).write_text(page)
    proj = DOCS / 'projects.md'
    proj.write_text(splice_region(proj.read_text(), PROJ_TAG, projects_entry(D)))
    llms = DOCS / 'llms.txt'
    llms.write_text(splice_line(llms.read_text(), LLMS_ANCHOR, llms_line(D)))
    print(f'sync: page {len(page):,} B, facts {len(D["facts"])}')
    return 0


def cmd_check(a):
    D = load()
    want = render(D)
    got = (DOCS / PAGE).read_text()
    rc = 0
    if want != got:
        rc = 1
        print(f'DRIFT: {PAGE} does not match regeneration from vendor snapshot')
        wl, gl = want.split('\n'), got.split('\n')
        shown = 0
        for i in range(max(len(wl), len(gl))):
            x = wl[i] if i < len(wl) else '<missing>'
            y = gl[i] if i < len(gl) else '<missing>'
            if x != y and shown < 8:
                print(f'  L{i + 1}: want {x[:100]!r} got {y[:100]!r}')
                shown += 1
    hits = numeral_hits(want)
    if hits:
        rc = 1
        print(f'UNBOUND-NUMERALS in rendered page: {hits[:10]}')
    ent = projects_entry(D)
    region = (f'<!-- BEGIN GENERATED: {PROJ_TAG} -->\n{ent}\n'
              f'<!-- END GENERATED: {PROJ_TAG} -->')
    if region not in (DOCS / 'projects.md').read_text():
        rc = 1
        print('DRIFT: projects.md euclid region stale')
    if llms_line(D) not in (DOCS / 'llms.txt').read_text():
        rc = 1
        print('DRIFT: llms.txt euclid line stale')
    print('CHECK', 'PASS' if rc == 0 else f'FAIL {rc}')
    return rc


def cmd_live(a):
    """Render from the LIVE pilot tree; the gate row diffs this against the served page."""
    live, logs = _live(a), _logs(a)
    rund = live / RUN_SUB
    for n in JSON_NAMES:
        if not (rund / n).is_file():
            print('LIVE-ABSENT ' + _redact(str(rund / n)))
            return 2
    for rel, src in LOGMAP.items():
        if not ((logs / src).is_file() or (logs / Path(rel).name).is_file()):
            print('LIVE-ABSENT (logs) ' + _redact(str(logs)))
            return 2
    pinp = (Path(os.path.expanduser(a.vendor_root)) if a.vendor_root else VROOT) / 'pin.json'
    if not pinp.is_file():
        die('no vendored pin; --vendor first')
    D = build(strict(rund / JSON_NAMES[0]), strict(rund / JSON_NAMES[1]),
              strict(rund / JSON_NAMES[2]), logs, strict(pinp))
    out = render(D)
    got = Path(os.path.expanduser(a.live)).read_text()
    if out != got:
        print('LIVE-DRIFT served page != live pilot re-render')
        return 1
    print('LIVE-FILE PASS served page re-derives from the live pilot')
    return 0


def main():
    global DOCS
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--live-euclid', default='~/tmp/euclid_lenses_pilot')
    ap.add_argument('--logs', default=os.environ.get('EUCLID_LOG_DIR', '/tmp/euclid_logs'))
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--sync-euclid', action='store_true')
    ap.add_argument('--vendor', action='store_true')
    ap.add_argument('--verify-vendor', action='store_true')
    ap.add_argument('--emit-facts', action='store_true')
    ap.add_argument('--compute-arrays', action='store_true')
    ap.add_argument('--figures', action='store_true')
    ap.add_argument('--vendor-root', default=None)
    ap.add_argument('--live-file', dest='live', default=None)
    ap.add_argument('--docs', default=None)
    a = ap.parse_args()
    if a.docs:
        DOCS = Path(os.path.expanduser(a.docs))
    if a.compute_arrays:
        sys.exit(cmd_compute_arrays(a))
    if a.figures:
        sys.exit(cmd_figures(a))
    if a.check:
        sys.exit(cmd_check(a))
    if a.sync_euclid:
        sys.exit(cmd_sync(a))
    if a.vendor:
        sys.exit(cmd_vendor(a))
    if a.verify_vendor:
        sys.exit(cmd_verify(a))
    if a.live:
        sys.exit(cmd_live(a))
    if a.emit_facts:
        sys.exit(cmd_emit_facts(a))
    ap.print_help()
    sys.exit(2)


if __name__ == '__main__':
    main()
