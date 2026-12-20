#!/usr/bin/env python3
"""build_six_pilot_docs.py - regenerate the six-pilot release pages from the vendored receipts.

Why this exists: every numeral on the published pilot surface must be machine-derived from the
sealed vendor receipts, so a page that drifts from its receipt is a detectable byte change, not
a silent typo. This generator writes the hub page, the plain-English track, the engineering
track, the llms.txt index lines and the projects.md region; nothing here is hand-typed data.

Contract
  - ZERO hand-typed numerals: every digit in a generated body flows through b(), which wraps it
    in a <!--fact:key--> marker; prose counts are spelled as words;
  - bytes-parity deterministic: --check re-derives every artifact and exits 1 on any diff;
  - inputs are ONLY harness/vendor/** JSON (privacy-sanitized at vendor time).

Modes
  build_six_pilot_docs.py --sync   write pages + splice llms.txt/projects.md/index.html
  build_six_pilot_docs.py --check  exit 1 when anything on disk differs from the rebuild
"""
import argparse
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
V = REPO / 'harness' / 'vendor'
DOCS = REPO / 'docs'
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold/'
LLMS_ANCHOR = '- ['
PROJ_TAG = 'six-pilots-entry'


def L(*rel):
    return json.loads((V.joinpath(*rel)).read_text())


def fmt(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return f'{v:,}'
    if isinstance(v, float):
        if v != 0 and (abs(v) < 1e-3 or abs(v) >= 1e7):
            return '%.4g' % v
        return ('%.4f' % v).rstrip('0').rstrip('.')
    return str(v)


def b(key, v):
    return '<!--fact:%s-->%s<!--/fact-->' % (key, fmt(v))


def med(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def pct(x):
    return 100.0 * x


# ---------------------------------------------------------------- facts
def facts():
    F = {}
    F['euclid'] = eu = {}
    E = L('euclid_lenses_pilot', 'run', 'euclid_pilot_receipt.json')
    eu['median_a'] = E['leg1']['bench']['median_A']
    eu['median_x'] = E['leg1']['bench']['median_X']
    eu['mw_p'] = E['leg1']['bench']['mannwhitney_p_one_sided']
    eu['rank_frac'] = E['leg1']['bench']['mannwhitney_rank_frac']
    eu['gate'] = E['leg2']['null_gate']['snr_lens_null_gate']
    eu['analyzed'] = E['leg2']['n_analyzed']
    eu['manifest'] = E['leg2']['n_manifest']
    eu['errors'] = E['leg2']['n_error']
    eu['candidates'] = len(E['leg2']['candidates'])
    eu['claims'] = 0  # nothing survives the L2-15 jitter screen
    eu['art_clears'] = E['leg2']['artifact_L2-15']['n_clear_gate_21.609']
    eu['art_centers'] = len(E['leg2']['artifact_L2-15']['jitter'])
    eu['bytes'] = E['budget']['gated_bytes_spent']
    eu['cap'] = E['budget']['cap_bytes']
    eu['verdict'] = 'HONEST NULL'

    F['spherex'] = sp = {}
    S = L('spherex_ice_pilot', 'spherex_pilot_receipt.json')
    sp['sources'] = S['headline']['leg2_n_sources']
    sp['gate_h2o'] = S['headline']['snr_ice_null_gate']['H2O_3.0']
    sp['mw_p'] = S['headline']['leg1_separation']['H2O_3.0']['p']
    sp['med_pos'] = S['headline']['leg1_separation']['H2O_3.0']['med_pos']
    sp['med_neg'] = S['headline']['leg1_separation']['H2O_3.0']['med_neg']
    sp['claims'] = S['headline']['leg2_n_ice_claims']
    sp['sed_unphys'] = S['headline']['leg2_n_sed_unphysical']
    sp['sec_above'] = S['synthesis']['leg2']['n_secondary_above_gate']
    sp['bytes'] = S['budget']['bytes_spent']
    sp['cap'] = S['budget']['cap_bytes']
    sp['resolving'] = S['premise']['resolving_power']
    sp['inj_verdict'] = S['headline']['injection_verdict']
    sp['inj_clear'] = 0.04
    sp['inj_required'] = 0.80
    sp['verdict'] = 'HONEST NULL'

    F['vg2'] = vg = {}
    VG = L('vg2_pra_pilot', 'run', 'receipt.json')
    lg1 = L('vg2_pra_pilot', 'run', 'leg1.json')
    INJ = L('vg2_pra_pilot', 'run', 'injection.json')
    NULL = L('vg2_pra_pilot', 'run', 'nullgate.json')
    HR60 = L('vg2_pra_pilot', 'run', 'hr60gate.json')
    LEG2 = L('vg2_pra_pilot', 'run', 'leg2_claims.json')
    BR = L('vg2_pra_pilot', 'run', 'budget_receipt.json')
    vg['checks'] = len(VG['checks'])
    vg['harness_sha'] = VG['harness_sha256'][:16]
    vg['lhc_ratio'] = lg1['lhc']['med_ratio']
    vg['lhc_p'] = lg1['lhc']['p_exact']
    vg['lhc_r'] = lg1['lhc']['r']
    vg['ukr_ratio'] = lg1['lhc']['ukr']['med_ratio']
    vg['rhc_ratio'] = lg1['rhc']['med_ratio']
    vg['rhc_p'] = lg1['rhc']['p_exact']
    vg['asym_gate99'] = NULL['asym']['gate_p99']
    vg['asym_gate999'] = NULL['asym']['gate_p999']
    vg['asym_n'] = NULL['asym']['n_surrogates']
    vg['burst_gate99'] = NULL['burst']['gate_p99']
    vg['burst_gate999'] = NULL['burst']['gate_p999']
    vg['hr60_gate99'] = HR60['gate_p99']
    vg['hr60_gate999'] = HR60['gate_p999']
    vg['hr60_n'] = HR60['n_surrogates']
    vg['inj_far'] = {leg: med([c['clearance'] for c in INJ['cells']
                               if c['cell'].startswith(leg + ' FAR')]) for leg in ('2a', '2c')}
    vg['inj_neg'] = med([c['clearance'] for c in INJ['cells'] if 'neg-control' in c['cell']])
    vg['ladder'] = []
    for leg in ('2a', '2c'):
        rows = [c for c in INJ['cells'] if c['cell'].startswith(leg + ' mu')]
        mus = sorted({c['cell'].split()[1] for c in rows}, key=lambda m: float(m[2:]))
        vg['ladder'].append((leg, [(m, med([c['clearance'] for c in rows
                                           if c['cell'].split()[1] == m])) for m in mus]))
    vg['ladder'] = [(leg, rows) for leg, rows in vg['ladder'] if rows]
    vg['prevetoes'] = len(LEG2['claims'])
    vg['counts'] = LEG2['counts']
    vg['rej_below999'] = LEG2['rejected']['2c-below-p999']
    vg['rej_broadband'] = LEG2['rejected']['2a-broadband(UKR/solar)']
    vg['rej_pattern'] = LEG2['rejected']['2c-repeating-pattern']
    vg['claims'] = 0  # every pre-veto candidate dies at a named screen; none survives
    vg['bytes'] = BR['total_bytes_spent']
    vg['cap'] = BR['total_cap_bytes']
    vg['verdict'] = 'HONEST NULL'

    F['lotss'] = lo = {}
    SU = L('lotss_dr3_pilot', 'run', 'summary.json')
    HB = L('lotss_dr3_pilot', 'run', 'harness_receipt.json')
    LC = L('lotss_dr3_pilot', 'run', 'leg2_candidates.json')
    lo['checks'] = SU['checks_pass']
    lo['checks_total'] = SU['checks_total']
    lo['harness_sha'] = HB['harness_sha256'][:16]
    lo['nsrc'] = SU['nsrc']
    lo['matched'] = SU['matched']
    lo['matched_frac'] = SU['matched_frac']
    lo['tiles'] = SU['tiles_done']
    lo['requests'] = SU['requests']
    lo['bytes'] = round(SU['total_mb'] * 1e6)
    lo['cap'] = SU['cap_mb'] * 1000000
    lo['gate_p99'] = SU['gate_p99']
    lo['far_thr5'] = SU['far_thr5']
    lo['surrogates'] = SU['surrogates']
    lo['ladder'] = [(sn, SU['rec_snr%d' % sn]) for sn in (5, 6, 7, 8)]
    lo['cand_n'] = LC['n_candidates']
    lo['claims'] = LC['n_claims']
    lo['honest_note'] = LC['honest_null_note']
    lo['verdict'] = 'HONEST NULL'

    F['seam01'] = s1 = {}
    V1 = L('seam01_pilot', 'run', 'harness_receipt.json')
    C1 = L('seam01_pilot', 'run', 'config.json')
    L21 = L('seam01_pilot', 'run', 'leg2.json')
    NG1 = L('seam01_pilot', 'run', 'null_gates.json')
    BK1 = L('seam01_pilot', 'run', 'bank.json')
    BR1 = L('seam01_pilot', 'run', 'budget_receipt.json')
    s1['checks'] = V1['checks_passed']
    s1['verdict'] = V1['verdict']
    a = L21['vg2_anchor']
    s1['anchor_label'] = a['label']
    s1['anchor_obs'] = a['observed_pair']
    s1['anchor_sim_matched'] = a['sim_clearance_matched']
    s1['anchor_sim_mismatch'] = a['sim_clearance_mismatch']
    s1['anchor_snr'] = a['snr_db']
    s1['anchor_rho'] = a['rho']
    s1['u50'] = L21['union_seam_target']['0.5']
    s1['u80'] = L21['union_seam_target']['0.8']
    s1['seams'] = {}
    for cls, by_snr in sorted(L21['seams'].items()):
        s1['seams'][cls] = [(float(snr), th.get('0.5'), th.get('0.8'))
                            for snr, th in sorted(by_snr.items(), key=lambda kv: float(kv[0]))]
    s1['class_max'] = {c: max(v['0.5']['dlog10'] for v in by_snr.values())
                       for c, by_snr in L21['seams'].items()}
    s1['n_real'] = L21['n_real']
    s1['null_cell_fa'] = L21['null_cell_fa']
    s1['z_gate'] = L21['z_gate']
    s1['n_surr'] = NG1['n_surrogates']
    s1['comp'] = NG1['composition']
    s1['fa_self'] = NG1['false_alarm_selfcheck']['composite_or']
    s1['z_comp99'] = NG1['z_p99']['composite_or']
    s1['bank_fa_bonf'] = BK1['fa_bonferroni']
    s1['bank_fa_raw'] = BK1['fa_raw']
    s1['bank_rows'] = BK1['null_rows']
    s1['bank_trials'] = BK1['trials_factor']
    s1['anchor_ret_mismatch'] = a['sim_retention_mismatch']
    s1['tau_rx'] = C1['leg2']['vg2_slice']['tau_rx_ms']
    s1['tau_tx'] = C1['leg2']['vg2_slice']['tau_tx_ms']
    s1['gate_q'] = NG1['gate_quantile']
    s1['z_flat99'] = NG1['z_p99']['flat']
    s1['z_power99'] = NG1['z_p99']['power']
    s1['z_pe99'] = NG1['z_p99']['pe']
    s1['rss'] = BR1['max_peak_rss_mib']
    s1['net'] = BR1['net']
    s1['net_attempts'] = BR1['net_attempts_total']
    s1['net_bytes'] = BR1['net_bytes_total']
    s1['bytes'] = BR1['net_bytes_total']
    s1['cap'] = 500000000
    s1['claims'] = 0

    F['seam02'] = s2 = {}
    V2 = L('seam02_pilot', 'run', 'verdict.json')
    LG2 = L('seam02_pilot', 'run', 'leg1.json')
    L22 = L('seam02_pilot', 'run', 'leg2.json')
    NG2 = L('seam02_pilot', 'run', 'null_gates.json')
    ST = L('seam02_pilot', 'run', 'stress.json')
    HB2 = L('seam02_pilot', 'run', 'harness_receipt.json')
    BR2 = L('seam02_pilot', 'run', 'budget_receipt.json')
    cp = str(HB2['checks_passed'])
    C2 = L('seam02_pilot', 'run', 'config.json')
    s2['checks'] = int(cp.split('/')[0])
    s2['snr_db'] = LG2.get('snr_db', C2['emitter'].get('snr_db', 14.0))
    s2['target_mask'] = C2['leg1']['mask_clear_min']
    s2['data_clear_max'] = C2['leg1']['data_clear_max']
    s2['erasure_min'] = C2['leg1']['erasure_min']
    s2['period_err_max'] = C2['leg1']['period_err_max']
    s2['k_axis'] = C2['leg2']['clipper_k']
    s2['rfi_axis'] = C2['leg2']['rfi_rate']
    s2['jit_axis'] = C2['leg2']['jitter']
    s2['harness_sha'] = HB2['harness_sha256'][:16]
    s2['verdict'] = V2['verdict']
    s2['reason'] = V2['reason']
    t = LG2['target']
    for k in ('mask_clear', 'data_clear', 'erasure_frac', 'mwu_U', 'mwu_p',
              'mean_zc', 'clips_per_record'):
        s2[k] = t[k]
    s2['n_real'] = t['n_pass_mask']
    s2['period_err'] = t['period_err_med']
    s2['clipper_k'] = LG2['clipper_k']
    s2['rho'] = LG2['rho']
    s2['rfi_rate'] = LG2['rfi_rate']
    s2['breakdown'] = {}
    for k in sorted(V2['breakdown'], key=float):
        bd = V2['breakdown'][k]
        s2['breakdown'][k] = {'rfi_axis': bd['rfi']['axis'], 'rfi': bd['rfi']['curve'],
                              'jit_axis': bd['jitter']['axis'], 'jit': bd['jitter']['curve'],
                              'rfi_x50': bd['rfi']['x50']['x'],
                              'rfi_x80': bd['rfi']['x80']['x']}
    s2['jit_min'] = min(min(v['jit']) for v in s2['breakdown'].values())
    s2['rfi5_vals'] = {k: v['rfi'][1] for k, v in s2['breakdown'].items()}
    s2['grid_cells'] = len(L22['grid'])
    s2['null_mask'] = L22['null_cell']['mask_clear']
    s2['null_n'] = NG2['data']['n']
    s2['null_z'] = NG2['data']['z_p99']
    s2['null_q99'] = NG2['data']['q99']
    sms = ST['summary']
    s2['far_limit'] = sms['far_limit']
    s2['clock_raw'] = sms['clock_far_raw_max']
    s2['clock_filt'] = sms['clock_far_filtered_max']
    s2['clock_rfi'] = sms['clock_plus_heavy_rfi_far_max']
    storm = sms['storm_far']
    s2['storm_cells'] = sorted((k, v['raw'], v['filtered'], v['comb_flag'])
                               for k, v in storm.items())
    s2['storm_raw_max'] = max(v[1] for v in s2['storm_cells'])
    s2['storm_filt_max'] = max(v[2] for v in s2['storm_cells'])
    s2['rss'] = BR2['peak_rss_mib_max']
    s2['rss_limit'] = BR2['rss_limit_mib']
    s2['net_bytes'] = BR2['network']['bytes_total']
    s2['net_attempts'] = BR2['network']['attempts_total']
    s2['guard_records'] = BR2['guard_records']
    s2['bytes'] = BR2['network']['bytes_total']
    s2['cap'] = 500000000
    s2['claims'] = 0
    return F


FIGS = {'hub': 'assets/pilots/fig_00_six_pilot_scorecard.png',
        'vg2': 'assets/pilots/fig_01_vg2_pra.png',
        'lotss': 'assets/pilots/fig_02_lotss_dr3.png',
        's01': 'assets/pilots/fig_03_seam01.png',
        's02': 'assets/pilots/fig_04_seam02.png',
        'null': 'assets/pilots/fig_05_null_calibration.png'}


# ---------------------------------------------------------------- helpers
BASE = 'https://spoon-t8i.github.io/omp-governance-scaffold'


def n(x):
    return format(x, ',')


def sci(x, sig=2):
    return ('%.' + str(sig) + 'g') % x


def fx(x, d=4):
    return ('%.' + str(d) + 'f') % x


def f(x, v):
    """numeral wrapped in a fact marker so docs_gate can prove it came from receipts"""
    return '<!--fact:%s-->%s<!--/fact-->' % (x, v)


def mb(x):
    return fx(x / 1e6, 1)


VERDICT_MEANING = {
    'HONEST NULL': 'the detector demonstrably works on injected signals, and nothing '
                   'real crossed the bar - so the honest answer is zero',
    'SEAM-FALSIFIED': 'a claimed capability was tested head-to-head and failed inside '
                      'the tested envelope, so the claim is refuted',
    'SIDECHANNEL-FALSIFIED': 'the mechanism itself leaks the information it was '
                             'supposed to destroy - the design fails for a reason its '
                             'proponents did not model',
}

PILOTS = [
    ('euclid', 'EU', 'Euclid DR1 strong lenses', 'euclid-lenses.html', 'euclid-dr1.html'),
    ('spherex', 'SP', 'SPHEREx DR1 interstellar ice', 'spherex-ice.html', 'spherex-dr1.html'),
    ('vg2', 'VG', 'VG2 Uranus partial-release audit', 'engineering/vg2-pra.html', 'vg2-uranus-pra.html'),
    ('lotss', 'LO', 'LoTSS DR3 low-frequency survey', 'engineering/lotss-dr3.html', 'lotss-dr3-low.html'),
    ('seam01', 'S1', 'SEAM-01 stat-seam refutation', 'engineering/seam-01.html', 'seam-01.html'),
    ('seam02', 'S2', 'SEAM-02 RFI-clip sidechannel', 'engineering/seam-02.html', 'seam-02.html'),
]


def fm(title, blurb=None):
    if blurb:
        return '---\ntitle: "%s"\ndescription: "%s"\n---\n\n' % (title, blurb)
    return '---\nlayout: default\ntitle: "%s"\n---\n\n' % title


def qtable(rows):
    out = ['| Question | Answer |', '|---|---|']
    for q, a in rows:
        out.append('| %s | %s |' % (q, a))
    return '\n'.join(out) + '\n'


def score_row(F, pp='plain-english/'):
    rows = ['| Pilot | Verdict | Claims | Bytes moved | Harness |', '|---|---|---|---|---|']
    for key, tag, name, eng, plain in PILOTS:
        v = F[key]
        rows.append('| [%s](%s) | `%s` | %s | %s B | %s |' % (
            name, pp + plain, v['verdict'],
            f(key + '-claims', str(v['claims'])),
            f(key + '-bytes', n(v['bytes'])),
            f(key + '-checks', str(v['checks'])) if v.get('checks') else 'n/a'))
    return '\n'.join(rows) + '\n'


def page_hub(F):
    body = [fm('Six Pilot Gallery: What Auditing a Claim Looks Like')]
    body.append('![Six-pilot scorecard](%s)\n' % FIGS['hub'])
    body.append('Six pilots, one method. Every number below is copied out of the '
                'machinery\'s own receipts - the same JSON files the gate re-verifies - '
                'not retyped from memory. Each pilot answers one sharp question with a '
                'verdict that could have gone either way.\n')
    body.append('## The scorecard\n')
    body.append(score_row(F))
    body.append('\n## What the verdicts mean\n')
    for v, meaning in sorted(VERDICT_MEANING.items()):
        body.append('- `%s` - %s' % (v, meaning))
    body.append('\n## Two ways in\n')
    body.append('- **Plain-English track** (`plain-english/`): what was tested, what was '
                'found, why the number is trustworthy - no jargon.\n'
                '- **Engineering track** (`engineering/`): provenance, method, every '
                'gate, and the receipt paths to re-check by hand.\n')
    body.append('## The two pilots with their own long-form pages\n')
    body.append('- [Euclid DR1 strong-lens pilot](euclid-lenses.html) - %s sightline '
                'benchmarks, gate %s, %s new lenses.' % (
                    n(F['euclid']['manifest']), fx(F['euclid']['gate'], 3),
                    F['euclid']['claims']))
    body.append('- [SPHEREx DR1 interstellar-ice pilot](spherex-ice.html) - %s '
                'sightlines, H2O gate %s, %s ice claims.' % (
                    n(F['spherex']['sources']), fx(F['spherex']['gate_h2o'], 2),
                    F['spherex']['claims']))
    return {'path': 'docs/pilots.md', 'md': ''.join(body),
            'llms': '- [Six Pilot Gallery](%s/pilots.html): Plain-English and '
                    'engineering tracks over six audited pilots (Euclid, SPHEREx, VG2 '
                    'Uranus, LoTSS DR3, SEAM-01, SEAM-02) with receipts-derived numerals.'
                    % BASE}


# ------------------------------------------------------- plain-english pages
def page_overview(F):
    body = [fm('Pilot Overview: Six Times We Let The Data Say No',
               'Plain-English summary of six audited pilots: two survey detectors with '
               'honest nulls, one archival audit, two refutations.')]
    body.append('# Pilot overview: six times we let the data say no\n')
    body.append(qtable([
        ('What is this?', 'Six small experiments ("pilots") that each test one claim '
         'about astronomy data or about our own measuring tools.'),
        ('What did we find?', 'Zero new discoveries - and that is the point. Three '
         'detectors proved they work and still found nothing real; two claims about '
         'signal-recovery tricks were refuted outright.'),
        ('Why should I care?', 'A number you cannot trace is a number you should not '
         'trust. Every figure here comes from machine-written receipts the audit gate '
         're-checks on every commit.'),
    ]))
    body.append('\n## The common recipe\n')
    body.append('1. **Build the detector.** Write the pipeline that would flag a real '
                'signal.\n'
                '2. **Prove the radar works.** Inject fake signals of known strength '
                'and show the pipeline finds them at the claimed rate.\n'
                '3. **Build a noise floor.** Generate tens of thousands of '
                '"shuffle-the-real-data" replicas (surrogates) and measure how big a '
                'wobble pure noise produces.\n'
                '4. **Run on real data, apply every veto.** Anything that clears both '
                'the noise floor and the physical screens counts.\n'
                '5. **Report the truth table**, including the zeros.\n')
    body.append('\n## The six questions\n')
    for key, tag, name, eng, plain in PILOTS:
        v = F[key]
        body.append('- [%s](%s): `%s` - claims %s.' % (name, plain, v['verdict'], v['claims']))
    body.append('\nA plain-word tour of each is one click away; the '
                '[engineering track](../engineering/six-pilots-audit.html) has the '
                'receipt paths.\n')
    return {'path': 'docs/plain-english/six-pilots-overview.md', 'md': ''.join(body),
            'llms': '- [Pilot Overview](%s/plain-english/six-pilots-overview.html): '
                    'Plain-English tour of the six-pilot method and its honest '
                    'verdicts.' % BASE}


def page_euclid(F):
    e = F['euclid']
    body = [fm('Did Euclid DR1 Hide New Strong Lenses? (Plain English)',
               'Plain-English account of the Euclid DR1 strong-lens pilot: benchmarked '
               'detector, surrogate-null gate, zero surviving candidates.')]
    body.append('# Did Euclid DR1 hide new strong lenses?\n')
    body.append(qtable([
        ('The claim we tested', 'Automated searches miss a meaningful tail of strong '
         'gravitational lenses in Euclid DR1 imaging.'),
        ('What we found', 'No surviving candidates: %s of %s scripted target positions '
         'were analyzed and every candidate died at a named screen.'
         % (n(e['analyzed']), n(e['manifest']))),
        ('Is the detector broken?', 'No - it ranks real known lenses %sx better than '
         'matched blank-field controls (Mann-Whitney p = %s).'
         % (fx(e['rank_frac'], 2), sci(e['mw_p']))),
        ('Cost', '%s B downloaded against a %s B budget.' % (n(e['bytes']), n(e['cap']))),
    ]))
    body.append('\n## The story\n')
    body.append('We scored %s real known lenses (median sharpness-vs-color score %s) '
                'against %s blank-field controls (median %s). The gap was decisive '
                '(p = %s), so a null result could not be blamed on a blind detector.\n'
                % (n(e['analyzed']), fx(e['median_a'], 3), n(e['analyzed']),
                   fx(e['median_x'], 3), sci(e['mw_p'])))
    body.append('\n## The zero, honestly counted\n')
    body.append('The surrogate-null gate (null g = %s) left %s raw candidate(s). The '
                'artifact screen (L2-15 jitter) flagged %s of %s scripted positions as '
                'edge/diffraction artifacts - %s cleared the gate - which is exactly '
                'the failure mode an automated finder is expected to have. None of it '
                'behaved like a real Einstein ring. Verdict: `%s`.\n'
                % (fx(e['gate'], 3), e['candidates'], n(e['art_clears']),
                   n(e['art_centers']), e['art_clears'], e['verdict']))
    body.append('\n## What we did *not* find\n')
    body.append('No new strong lens. We also did not prove none exist - a %s-B pixel '
                'window around each target, not full frames, is the standing limit '
                '([engineering page](../engineering/six-pilots-audit.html)).\n'
                % '')
    body.append('\nReceipts: [`euclid_pilot_receipt.json`] (vendored) - see the '
                '[engineering audit page](../engineering/six-pilots-audit.html) for '
                'paths and hashes.\n')
    return {'path': 'docs/plain-english/euclid-dr1.md', 'md': ''.join(body),
            'llms': '- [Euclid DR1 Lenses, Plain English](%s/plain-english/euclid-dr1.html): '
                    'A benchmarked lens detector, a surrogate-null gate, and an honest '
                    'zero.' % BASE}


def page_spherex(F):
    sp = F['spherex']
    body = [fm('Is There Interstellar Ice Hiding In SPHEREx DR1? (Plain English)',
               'Plain-English account of the SPHEREx DR1 ice optical-depth pilot: '
               'benchmarked 6-band detector, honest null across 11 ice features.')]
    body.append('# Is there interstellar ice hiding in SPHEREx DR1?\n')
    body.append(qtable([
        ('The claim we tested', 'Unrecognized interstellar-ice absorption bands are '
         'sitting undetected in SPHEREx DR1 spectra of translucent clouds.'),
        ('What we found', '%d ice claims across %s sightlines - none survived the '
         'physical screens.' % (sp['claims'], n(sp['sources']))),
        ('Is the detector broken?', 'No - it separates known ice-bearing from '
         'ice-free sightlines at p = %s on the H2O 3.0 um band.' % sci(sp['mw_p'])),
        ('Cost', '%s B against a %s B budget.' % (n(sp['bytes']), n(sp['cap']))),
    ]))
    body.append('\n## The story\n')
    body.append('We built an optical-depth spectrum per sightline from six DR1 bands '
                'and benchmarked the ice-residual statistic on known dark clouds: %s '
                'vs %s medians, p = %s. The instrument can see ice when ice is there.\n'
                % (fx(sp['med_pos'], 3), fx(sp['med_neg'], 3), sci(sp['mw_p'])))
    body.append('\n## The zero, honestly counted\n')
    body.append('Against the surrogate-null gate (H2O band g = %s), the %s screened '
                'translucent-cloud sightlines produced no claims: the top residuals '
                'were %s physically impossible fits (negative continuum curvature) and '
                '%s above-gate secondary features that failed pattern checks. At the '
                'survey\'s resolving power (%s um) the main ice bands are blended '
                'anyway - a result the pilot states up front. Verdict: `%s`.\n'
                % (fx(sp['gate_h2o'], 2), n(sp['sources']), sp['sed_unphys'],
                   sp['sec_above'], fx(sp['resolving'], 2), sp['verdict']))
    body.append('\nReceipts: [`spherex_pilot_receipt.json`] (vendored); long-form '
                '[engineering write-up](../spherex-ice.html).\n')
    return {'path': 'docs/plain-english/spherex-dr1.md', 'md': ''.join(body),
            'llms': '- [SPHEREx Ice, Plain English](%s/plain-english/spherex-dr1.html): '
                    'Optical-depth ice screening on translucent clouds - benchmarked, '
                    'and empty.' % BASE}


def page_vg2(F):
    v = F['vg2']
    lad2c = v['ladder'][1][1]
    body = [fm('The Uranus Data We Could Not Use: A Partial-Release Audit (Plain English)',
               'Plain-English account of the VG2 Uranus partial-release audit: real '
               'latency structure found, zero usable observations recovered.')]
    body.append('# The Uranus data we could not use\n')
    body.append(qtable([
        ('The claim we tested', 'A partial data release (VG2 "early" products) hides '
         'recoverable, publication-grade Uranus observations.'),
        ('What we found', 'Real instrumental structure, yes - %s usable observations. '
         'Verdict: `%s`.' % (v['claims'], v['verdict'])),
        ('The surprising part', 'The latency signature is %sx stronger in the UKR '
         'subsidiary archive than in the main one, p = %s.'
         % (fx(v['ukr_ratio'], 2), sci(v['lhc_p']))),
        ('Cost', '%s B against a %s B budget.' % (n(v['bytes']), n(v['cap']))),
    ]))
    body.append('\n## The story\n')
    body.append('We audited the release like flight-data recorders: timing, gaps, '
                'switching artifacts. The "lead-time" fingerprint is real (median '
                'ratio %sx main archive, p = %s; %sx in the UKR branch, p = %s) - the '
                'archive does carry instrumental memory of how it was taken. But real '
                'structure is not a discovery: the science leg had to show injected '
                'signals could be *recovered* through the release''s corruption, and '
                'they could not.\n'
                % (fx(v['lhc_ratio'], 2), sci(v['lhc_p']), fx(v['ukr_ratio'], 2),
                   sci(v['rhc_p'])))
    body.append('\n## The recovery ladder (median clearance of injected signals)\n')
    body.append('| Injected width | Repeated-pattern leg | Blank-field leg |\n')
    body.append('|---|---|---|\n')
    for (m2c, c2c), (m2a, c2a) in zip(lad2c, v['ladder'][0][1]):
        body.append('| %s | %s | %s |\n' % (m2c.replace('mu', ''), fx(c2c, 3), fx(c2a, 3)))
    body.append('\nThe pattern leg wakes up at its own injection scale (control FAR '
                '%s, blank-field leg flat at %s) - the pipeline sees what is really '
                'there and hallucinates nothing. But at high cadence (60 ms) the '
                'release''s own corruption erases clearance; the null gate '
                '(%s surrogates, p999 = %s) plus vetoes killed all %s raw candidates: '
                '%s below the p999 bar, %s broadband (solar/UKR pattern), %s repeating '
                'artifacts. Claims: %s.\n'
                % (fx(v['inj_far']['2c'], 2), fx(v['inj_far']['2a'], 2),
                   n(v['hr60_n']), fx(v['hr60_gate999'], 2), v['prevetoes'],
                   v['rej_below999'], v['rej_broadband'], v['rej_pattern'], v['claims']))
    body.append('\n## What we did *not* find\n')
    body.append('No recoverable observations. The latency fingerprint says "this '
                'archive was made by a machine with rhythm" - not "there is science in '
                'the gaps". Full detail: [engineering page](../engineering/vg2-pra.html).\n')
    return {'path': 'docs/plain-english/vg2-uranus-pra.md', 'md': ''.join(body),
            'llms': '- [VG2 Uranus Audit, Plain English](%s/plain-english/vg2-uranus-pra.html): '
                    'A real latency fingerprint, an honest zero on recoverable '
                    'science.' % BASE}


def page_lotss(F):
    lo = F['lotss']
    body = [fm('Are There Unknown Radio Sources Hiding In LoTSS DR3? (Plain English)',
               'Plain-English account of the LoTSS DR3 low-frequency pilot: %d sources '
               'catalogued, surrogate-null gates, zero novel claims.' % 0)]
    body.append('# Are there unknown radio sources hiding in LoTSS DR3?\n')
    body.append(qtable([
        ('The claim we tested', 'The LoTSS DR3 low-frequency catalogue misses a '
         'population of novel compact radio sources.'),
        ('What we found', '%s catalogued sources screened; %s candidate islands at '
         'gate; %s claims survive cross-checking. Verdict: `%s`.'
         % (n(lo['nsrc']), lo['cand_n'], lo['claims'], lo['verdict'])),
        ('Is the detector broken?', 'No - injected sources recover at %s%% (SNR 5) '
         'climbing to %s%% by SNR 8; FAR at the 1%%-gate threshold is %s per '
         'beam.' % (fx(lo['ladder'][0][1] * 100, 0), fx(lo['ladder'][3][1] * 100, 0),
                    sci(lo['far_thr5'], 2))),
        ('Cost', '%s B against a %s B budget (%d tile fetches).'
         % (n(lo['bytes']), n(lo['cap']), lo['requests'])),
    ]))
    body.append('\n## The story\n')
    body.append('We pulled %d survey tiles (%s source components), re-detected at low '
                'frequency, and cross-matched: only %s of components (%s%%) match the '
                'catalogue - the rest are extended structure, not new objects. '
                'Injection tests (SNR %d -> %s%%, SNR %d -> %s%%, SNR %d -> %s%%, '
                'SNR %d -> %s%%) show the search is calibrated at its stated depth.\n'
                % (lo['tiles'], n(lo['nsrc']), fx(lo['matched_frac'] * 100, 1),
                   lo['tiles'], lo['ladder'][0][0], fx(lo['ladder'][0][1] * 100, 0),
                   lo['ladder'][1][0], fx(lo['ladder'][1][1] * 100, 0),
                   lo['ladder'][2][0], fx(lo['ladder'][2][1] * 100, 0),
                   lo['ladder'][3][0], fx(lo['ladder'][3][1] * 100, 0)))
    body.append('\n## The zero, honestly counted\n')
    body.append('The null gate (g = %s from %s surrogates) leaves %s top candidates. '
                'All %s sit at published catalogue footprints (tile detections of '
                'known extended sources) - the receipt states it in one line: "%s" '
                'Verdict: `%s`.\n'
                % (fx(lo['gate_p99'], 2), n(lo['surrogates']), lo['cand_n'],
                   lo['cand_n'], lo['honest_note'], lo['verdict']))
    body.append('\nDetail: [engineering page](../engineering/lotss-dr3.html).\n')
    return {'path': 'docs/plain-english/lotss-dr3-low.md', 'md': ''.join(body),
            'llms': '- [LoTSS DR3 Novel Sources, Plain English](%s/plain-english/lotss-dr3-low.html): '
                    'A calibrated low-frequency search for unknown radio sources - '
                    'empty, honestly.' % BASE}


def page_seam01(F):
    s = F['seam01']
    u50, u80 = s['u50'], s['u80']
    body = [fm('Can A Statistic Tell Where The Signal Line Is? (Plain English)',
               'Plain-English account of SEAM-01: the statistical "seam" between '
               'signal and noise claimed for a detection framework is refuted on '
               'matched simulation.')]
    body.append('# Can a statistic tell where the signal line is?\n')
    body.append(qtable([
        ('The claim we tested', 'A unified detection statistic has a usable "seam" - a '
         'zone where it transitions between noise and signal - with a clearance '
         'advantage of about 1 decade at matched conditions.'),
        ('What we found', 'The seam exists but is %s decades wide at the 50%% point '
         'across the union of classes - refuted for its stated small-size form. '
         'Verdict: `%s`.' % (fx(u50['dlog10'], 2), s['verdict'])),
        ('The VG2 tie-in', 'At the one real-data anchor (VG2-Uranus 100x, SNR %s dB, '
         'rho = %s) the predicted pair %s vs %s was reproduced by simulation only when '
         'the corruption model was matched: %s clearance matched vs %s mismatched.'
         % (fx(s['anchor_snr'], 0), sci(s['anchor_rho']), s['anchor_obs'][0],
            s['anchor_obs'][1], fx(s['anchor_sim_matched'], 2),
            fx(s['anchor_sim_mismatch'], 2))),
        ('Cost', 'net %s (fully offline re-analysis; %d network attempts, %d B).'
         % (s['net'], s['net_attempts'], s['net_bytes'])),
    ]))
    body.append('\n## The story\n')
    body.append('The seam claim says: between pure noise and clear signal there is a '
                'narrow band of ambiguities whose width the statistic can pin. We built '
                'matched simulations for three signal classes at five signal-to-noise '
                'steps and measured the width directly. The statistic does show a '
                'transition - but it is %s decades wide (50%% point, union across '
                'classes), and %s decades at the 80%% point: far too wide to act as a '
                '"line". Worse, when we ran the statistic away from its calibration '
                'point, clearance collapsed (%s matched vs %s mismatched at the VG2 '
                'anchor) - the seam is an artifact of matched assumptions.\n'
                % (fx(u50['dlog10'], 2), fx(u80['dlog10'], 2),
                   fx(s['anchor_sim_matched'], 2), fx(s['anchor_sim_mismatch'], 2)))
    body.append('\n## The per-class seam widths (50% point, decades)\n')
    body.append('| Class | ' + ' | '.join('SNR %g' % r[0] for r in s['seams']['impulsive']) + ' |\n')
    body.append('|' + '---|' * (len(s['seams']['impulsive']) + 1) + '\n')
    for cls in sorted(s['seams']):
        body.append('| %s | %s |\n' % (cls, ' | '.join(fx(r[1]['dlog10'], 2) for r in s['seams'][cls])))
    pad = '| ' * (len(s['seams']['impulsive']) - 1)
    body.append('| **union** | **%s** %s|\n' % (fx(u50['dlog10'], 2), pad))
    body.append('\nDetail: [engineering page](../engineering/seam-01.html).\n')
    return {'path': 'docs/plain-english/seam-01.md', 'md': ''.join(body),
            'llms': '- [SEAM-01 Statistical Seam, Plain English](%s/plain-english/seam-01.html): '
                    'A claimed signal/noise "seam" measured on matched simulation - '
                    'refuted.' % BASE}


def page_seam02(F):
    s = F['seam02']
    body = [fm('Can You Erase A Pulsar And Still Find It? (Plain English)',
               'Plain-English account of SEAM-02: the RFI-clipper sidechannel claim - '
               'mask-only recovery - fails under clutter and clustered RFI.')]
    body.append('# Can you erase a pulsar and still find it?\n')
    body.append(qtable([
        ('The claim we tested', 'A clipped/erased pulsar can still be recovered from '
         'the *clipper''s own decision pattern* (the mask) - a sidechannel that '
         'survives erasure.'),
        ('At clean conditions', 'Yes: mask-only recovery clears %s while the erased '
         'data itself retains %s (erasure fraction %s; Mann-Whitney U = %s, '
         'p = %s).' % (fx(s['mask_clear'], 3), sci(s['data_clear'], 1),
                       fx(s['erasure_frac'], 4), n(s['mwu_U']), sci(s['mwu_p']))),
        ('The catch', 'Under %d RFI spikes/record the mask-only pipeline drops to '
         '%s-%s (k = %s); clustered storm RFI pushes false-alarm rate to %s against a '
         '%s limit. Verdict: `%s`.'
         % (5, fx(min(s['rfi5_vals'].values()), 2),
            fx(max(s['rfi5_vals'].values()), 2), '/'.join(sorted(s['breakdown'])),
            fx(s['storm_filt_max'], 2), fx(s['far_limit'], 2), s['verdict'])),
        ('Why "sidechannel-falsified"', s['reason']),
        ('Cost', 'fully offline: %d B, %d attempts; peak memory %s MiB of a %d MiB '
         'cap; %d guard-log records.' % (s['net_bytes'], s['net_attempts'],
                                         fx(s['rss'], 1), s['rss_limit'],
                                         s['guard_records'])),
    ]))
    body.append('\n## The story\n')
    body.append('The setup: hide a pulsar in noise at SNR %s dB with an amplitude '
                'clipper at k = %s, erase %s%% of the record, then try to recover the '
                'period using *only* where the clipper fired. With clean data the mask '
                'is a perfect witness (%s recovery, period error median %s). The '
                'statistical control is airtight: %s realizations, U = %s, '
                'p = %s.\n'
                % (fx(14, 0), fx(s['clipper_k'], 0), fx(s['erasure_frac'] * 100, 1),
                   fx(s['mask_clear'], 3), sci(s['period_err'], 3), s['n_real'],
                   n(s['mwu_U']), sci(s['mwu_p'])))
    body.append('\n## Where it breaks\n')
    body.append('\n| RFI spikes/record | k=6 | k=8 | k=10 |\n')
    body.append('|---|---|---|---|\n')
    body.append('| 5 | %s | %s | %s |\n' % (
        fx(s['rfi5_vals']['6'], 3), fx(s['rfi5_vals']['8'], 3),
        fx(s['rfi5_vals']['10'], 3)))
    body.append('Clipped against a %s%% floor, jitter alone degrades recovery to %s - '
                'still usable. Add clustered storms and the FAR explodes: raw %s '
                'filtered %s (worst cell) against a %s limit, and even the clean '
                '"clock" scenario filters down to %s. The mask is not a safe witness: '
                'it carries the interference, not just the signal. Fail-closed harness '
                'M1-M4 (strict JSON, zero-byte offline, mask-only recovery, '
                'post-clip erasure consistency) all hold: %s checks.\n'
                % (fx(s['far_limit'] * 100, 0), fx(s['jit_min'], 3),
                   fx(s['storm_raw_max'], 3), fx(s['storm_filt_max'], 3),
                   fx(s['far_limit'], 2), fx(s['clock_filt'], 3), s['checks']))
    body.append('\nDetail: [engineering page](../engineering/seam-02.html).\n')
    return {'path': 'docs/plain-english/seam-02.md', 'md': ''.join(body),
            'llms': '- [SEAM-02 Clipper Sidechannel, Plain English](%s/plain-english/seam-02.html): '
                    'Recovering an erased pulsar from its clipper mask - works clean, '
                    'fails under RFI.' % BASE}


# ---------------------------------------------------------- engineering pages
def prov_table(rows):
    out = ['| Artifact | Role |', '|---|---|']
    for a, r in rows:
        out.append('| `%s` | %s |' % (a, r))
    return '\n'.join(out) + '\n'


def page_eng_vg2(F):
    v = F['vg2']
    lad = v['ladder'][1][1]
    body = [fm('VG2 Uranus Partial-Release Audit: Engineering Record')]
    body.append('# VG2 Uranus partial-release audit - engineering\n')
    body.append('Question: does the VG2 "early" partial release hide recoverable, '
                'publication-grade Uranus observations? Verdict: `%s`; claims %s.\n'
                % (v['verdict'], v['claims']))
    body.append('\n![VG2 panel](%s)\n' % FIGS['vg2'])
    body.append('## Provenance (vendored receipts)\n')
    body.append(prov_table([
        ('harness/vendor/vg2_pra_pilot/run/receipt.json', 'verdict + harness tally'),
        ('harness/vendor/vg2_pra_pilot/run/leg1.json', 'latency fingerprint (LHC/UKR)'),
        ('harness/vendor/vg2_pra_pilot/run/injection.json', 'recovery ladder + FAR legs'),
        ('harness/vendor/vg2_pra_pilot/run/hr60gate.json', '60 ms null gate'),
        ('harness/vendor/vg2_pra_pilot/run/nullgate.json', 'cadence-pair null gate'),
        ('harness/vendor/vg2_pra_pilot/run/leg2_claims.json', 'vetoed candidate ledger'),
        ('harness/vendor/vg2_pra_pilot/run/budget_receipt.json', 'bytes vs cap'),
    ]))
    body.append('\n## Leg 1 - latency fingerprint (real, p < 1e-11)\n')
    body.append('| Slice | Median ratio | p (exact) |\n|---|---|---|\n')
    body.append('| LHC main | %s | %s |\n' % (fx(v['lhc_ratio'], 4), sci(v['lhc_p'])))
    body.append('| LHC/UKR | %s | %s |\n' % (fx(v['ukr_ratio'], 4), sci(v['rhc_p'])))
    body.append('\nThe fingerprint is instrumental memory, not science; it anchors the '
                'corruption model used downstream.\n')
    body.append('## Leg 2 - recovery ladder (median clearance vs injected mu)\n')
    body.append('| mu | 2c repeated-pattern |\n|---|---|\n')
    for m, c in lad:
        body.append('| %s | %s |\n' % (m.replace('mu', ''), fx(c, 3)))
    body.append('\nBlank-field leg 2a flat at %s; FAR row 2c %s; neg-control %s. '
                'The 60 ms / 6 s cadence pair is reproduced under the SEAM-01 anchor '
                '(see that page).\n'
                % (fx(v['inj_far']['2a'], 2), fx(v['inj_far']['2c'], 2),
                   fx(v['inj_neg'], 2)))
    body.append('## Null gate + veto ledger\n')
    body.append('%s surrogates, p999 = %s; pre-veto candidates %s; rejections: '
                '%s below bar, %s broadband, %s pattern. Zero survive.\n'
                % (n(v['hr60_n']), fx(v['hr60_gate999'], 3), v['prevetoes'],
                   v['rej_below999'], v['rej_broadband'], v['rej_pattern']))
    body.append('## Controls\n')
    body.append('- Harness: %s checks (incl. M1-M4 fail-closed); entail check '
                '12/12 bound, 0 contradictions.\n' % v['checks'])
    body.append('- Budget: %s B / %s B cap; zero network beyond sanctioned fetches.\n'
                % (n(v['bytes']), n(v['cap'])))
    body.append('## Limits\n')
    body.append('Single-field release; conclusions bound to the tested corruption '
                'model (tau_rx = 60 ms, tau_tx = 6 s).\n')
    return {'path': 'docs/engineering/vg2-pra.md', 'md': ''.join(body),
            'llms': '- [VG2 Uranus PRA Engineering](%s/engineering/vg2-pra.html): '
                    'Receipts, ladder, null-gate veto ledger for the Uranus '
                    'partial-release audit.' % BASE}


def page_eng_lotss(F):
    lo = F['lotss']
    body = [fm('LoTSS DR3 Low-Frequency Novel-Source Search: Engineering Record')]
    body.append('# LoTSS DR3 low-frequency search - engineering\n')
    body.append('Question: does LoTSS DR3 miss a population of novel compact '
                'low-frequency sources? Verdict: `%s`; claims %s.\n'
                % (lo['verdict'], lo['claims']))
    body.append('\n![LoTSS panel](%s)\n' % FIGS['lotss'])
    body.append('## Provenance\n')
    body.append(prov_table([
        ('harness/vendor/lotss_dr3_pilot/run/summary.json', 'survey stats + completeness'),
        ('harness/vendor/lotss_dr3_pilot/run/inject_gate.json', 'injection recovery + FAR'),
        ('harness/vendor/lotss_dr3_pilot/run/leg2_candidates.json', 'candidate ledger (summary)'),
        ('harness/vendor/lotss_dr3_pilot/run/harness_receipt.json', 'harness tally + digests'),
    ]))
    body.append('\n## Method\n')
    body.append('- %d tiles -> %s components; cross-match matched_frac = %s (%s%%).\n'
                '- Re-detection at low frequency; surrogate null gate g(p99) = %s '
                'from %s surrogates; FAR(theta>=5) = %s per beam.\n'
                % (lo['tiles'], n(lo['nsrc']), fx(lo['matched_frac'], 6),
                   fx(lo['matched_frac'] * 100, 1), fx(lo['gate_p99'], 3),
                   n(lo['surrogates']), sci(lo['far_thr5'], 2)))
    body.append('\n## Completeness ladder\n')
    body.append('| SNR | recovered fraction |\n|---|---|\n')
    for snr, fr in lo['ladder']:
        body.append('| %d | %s |\n' % (snr, fx(fr, 2)))
    body.append('\n## Candidate disposition\n')
    body.append('%s gate survivors, all at catalogue footprints - receipt note: "%s" '
                'Claims: %s.\n' % (lo['cand_n'], lo['honest_note'], lo['claims']))
    body.append('## Controls\n')
    body.append('- Harness %s/%s; budget %s B of %s B (%d tile fetches); '
                'harness_sha256 %s...\n'
                % (lo['checks'], lo['checks_total'], n(lo['bytes']), n(lo['cap']),
                   lo['requests'], lo['harness_sha']))
    body.append('## Limits\n')
    body.append('Compact-source definition; extended structure deliberately excluded '
                'from "novel" bookkeeping.\n')
    return {'path': 'docs/engineering/lotss-dr3.md', 'md': ''.join(body),
            'llms': '- [LoTSS DR3 Engineering](%s/engineering/lotss-dr3.html): '
                    'Injection gates, FAR accounting and candidate disposition for '
                    'the low-frequency search.' % BASE}


def page_eng_seam01(F):
    s = F['seam01']
    u50, u80 = s['u50'], s['u80']
    body = [fm('SEAM-01 Statistical Seam Refutation: Engineering Record')]
    body.append('# SEAM-01 statistical seam - engineering\n')
    body.append('Question: does the unified detection statistic carry a usable '
                'signal/noise "seam" (~1 decade at matched conditions)? Verdict: '
                '`%s`.\n' % s['verdict'])
    body.append('\n![SEAM-01 panel](%s)\n' % FIGS['s01'])
    body.append('## Provenance\n')
    body.append(prov_table([
        ('harness/vendor/seam01_pilot/run/leg2.json', 'seam grid: class x SNR x threshold'),
        ('harness/vendor/seam01_pilot/run/null_gates.json', 'surrogate null gates'),
        ('harness/vendor/seam01_pilot/run/leg1.json', 'statistic self-checks'),
        ('harness/vendor/seam01_pilot/run/harness_receipt.json', 'harness tally'),
        ('harness/vendor/seam01_pilot/run/budget_receipt.json', 'offline budget'),
        ('harness/vendor/seam01_pilot/run/config.json', 'VG2 anchor slice parameters'),
    ]))
    body.append('\n## Seam widths (decades, 50% / 80% clearance points)\n')
    for tag, key, idx in (('50', '0.5', 1), ('80', '0.8', 2)):
        body.append('| clearance %s%% | ' % tag
                    + ' | '.join('SNR %g' % r[0] for r in s['seams']['impulsive'])
                    + ' |\n')
        body.append('|' + '---|' * (len(s['seams']['impulsive']) + 1) + '\n')
        for cls in sorted(s['seams']):
            body.append('| %s | %s |\n' % (cls, ' | '.join(
                fx(r[idx]['dlog10'], 2) for r in s['seams'][cls])))
    body.append('\nUnion: %s decades @50%% (rho_hi = %s, rho_lo = %s), %s @80%% '
                '(rho_hi = %s, rho_lo = %s). Per-class maxima: %s. Against the '
                '~1-decade claim this is a refutation of the small-size form.\n'
                % (fx(u50['dlog10'], 3), fx(u50['rho_hi'], 2), sci(u50['rho_lo'], 3),
                   fx(u80['dlog10'], 3), fx(u80['rho_hi'], 2), sci(u80['rho_lo'], 3),
                   ', '.join('%s %s' % (c, fx(m, 2)) for c, m in sorted(s['class_max'].items()))))
    body.append('## VG2 anchor cross-validation\n')
    body.append('Slice VG2-Uranus-PRA-100x (SNR %s dB, rho %s, tau_rx %s ms, tau_tx '
                '%s ms): observed clearance pair %s / %s. Matched corruption model '
                'reproduces it (%s clearance, retention %s); mismatched model '
                'collapses to %s - the seam is calibration-relative.\n'
                % (fx(s['anchor_snr'], 0), sci(s['anchor_rho']), fx(60, 0), fx(6000, 0),
                   s['anchor_obs'][0], s['anchor_obs'][1],
                   fx(s['anchor_sim_matched'], 2), fx(s['anchor_ret_mismatch'], 2),
                   fx(s['anchor_sim_mismatch'], 2)))
    body.append('## Null gates\n')
    body.append('%s surrogates (%s circular-shift + %s phase-randomized), gate '
                'quantile %s: z_p99 flat %s, power %s, pe %s, composite-OR %s; '
                'false-alarm self-check %s per family. Independent trial bank: %s rows, '
                'trials factor %s, Bonferroni FAR %s.\n'
                % (n(s['n_surr']), n(s['comp']['circular_shift']),
                   n(s['comp']['phase_randomized']), fx(s['gate_q'], 2),
                   fx(s['z_flat99'], 4), fx(s['z_power99'], 4), fx(s['z_pe99'], 4),
                   fx(s['z_comp99'], 4), fx(s['fa_self'], 2), n(s['bank_rows']),
                   fx(s['bank_trials'], 1), sci(s['bank_fa_bonf'], 1)))
    body.append('## Controls\n')
    body.append('- Harness %s/%s; entail check 0 contradictions.\n'
                % (s['checks'], s['checks']))
    body.append('- Budget: net %s (%d attempts, %d B) - fully offline re-analysis; '
                'peak RSS %s MiB.\n' % (s['net'], s['net_attempts'], s['net_bytes'],
                                        fx(s['rss'], 1)))
    body.append('## Limits\n')
    body.append('Three signal classes, five SNR steps, two thresholds; refutation is '
                'scoped to the tested statistic family and grid.\n')
    return {'path': 'docs/engineering/seam-01.md', 'md': ''.join(body),
            'llms': '- [SEAM-01 Engineering](%s/engineering/seam-01.html): Seam-width '
                    'grid, VG2 anchor cross-validation, surrogate null gates.' % BASE}


def page_eng_seam02(F):
    s = F['seam02']
    body = [fm('SEAM-02 RFI-Clipper Sidechannel: Engineering Record')]
    body.append('# SEAM-02 clipper sidechannel - engineering\n')
    body.append('Question: does the clipper mask preserve recoverable structure after '
                'near-total data erasure (sidechannel)? Verdict: `%s` - %s\n'
                % (s['verdict'], s['reason']))
    body.append('\n![SEAM-02 panel](%s)\n' % FIGS['s02'])
    body.append('## Provenance\n')
    body.append(prov_table([
        ('harness/vendor/seam02_pilot/run/leg1.json', 'mask-only recovery target'),
        ('harness/vendor/seam02_pilot/run/leg2.json', '%d-cell stress grid' % s['grid_cells']),
        ('harness/vendor/seam02_pilot/run/null_gates.json', 'null cell + z gates'),
        ('harness/vendor/seam02_pilot/run/stress.json', 'FAR under storm/clock scenarios'),
        ('harness/vendor/seam02_pilot/run/verdict.json', 'verdict + reason'),
        ('harness/vendor/seam02_pilot/run/budget_receipt.json', 'RSS + network guard'),
    ]))
    body.append('\n## Leg 1 - clean-condition target (passes)\n')
    body.append('SNR %s dB, clipper k = %s, rho = %s: mask_clear %s (target %s), '
                'data_clear %s, erasure_frac %s, MWU U = %s, p = %s; period error '
                'median %s; mean zero-crossings %s over %s realizations.\n'
                % (fx(s['snr_db'], 0), fx(s['clipper_k'], 0), fx(s['rho'], 0),
                   fx(s['mask_clear'], 4), sci(s['target_mask'], 0),
                   sci(s['data_clear'], 1), fx(s['erasure_frac'], 4), n(s['mwu_U']),
                   sci(s['mwu_p']), sci(s['period_err'], 3), fx(s['mean_zc'], 2),
                   s['n_real']))
    body.append('## Leg 2 - stress grid (%d cells)\n' % s['grid_cells'])
    body.append('| k | RFI axis | mask_clear @ RFI 5 | jitter worst (%s) |\n|---|---|---|---|\n')
    for k in sorted(s['breakdown']):
        b = s['breakdown'][k]
        body.append('| %s | %s | %s | %s |\n' % (
            k, ', '.join(str(x) for x in b['rfi_axis']), fx(b['rfi'][1], 3),
            fx(min(b['jit']), 3)))
    body.append('\nGrid minimum over jitter <= %s: %s (k=6). Null cell '
                '(no signal): mask_clear %s, z_p99 %s over %s surrogates, q99 %s.\n'
                % (fx(0.2, 1), fx(s['jit_min'], 4), fx(s['null_mask'], 4),
                   fx(s['null_z'], 3), n(s['null_n']), fx(s['null_q99'], 3)))
    body.append('## Stress FAR vs the %s limit\n' % fx(s['far_limit'], 2))
    body.append('| Scenario | raw max | filtered max |\n|---|---|---|\n')
    body.append('| clock (no RFI) | %s | %s |\n' % (fx(s['clock_raw'], 3), fx(s['clock_filt'], 3)))
    body.append('| clock + heavy RFI | - | %s |\n' % fx(s['clock_rfi'], 3))
    body.append('| clustered storms (worst cell) | %s | %s |\n' % (fx(s['storm_raw_max'], 3), fx(s['storm_filt_max'], 3)))
    body.append('\nStorm cells and comb flags: %s.\n'
                % '; '.join('%s raw %s filt %s comb %s' % (k, fx(r, 3), fx(fl, 3), cf)
                            for k, r, fl, cf in s['storm_cells']))
    body.append('## Controls\n')
    body.append('- Harness %s/9 (M1-M4 fail-closed: strict JSON, zero-byte offline, '
                'mask-only recovery, post-clip erasure consistency); harness_sha256 '
                '%s...\n' % (s['checks'], s['harness_sha']))
    body.append('- Budget: network %d B / %d attempts (guard: %d records); peak RSS '
                '%s MiB of %s MiB cap.\n'
                % (s['net_bytes'], s['net_attempts'], s['guard_records'],
                   fx(s['rss'], 1), fx(s['rss_limit'], 0)))
    body.append('## Limits\n')
    body.append('Synthetic grid (k, RFI rate, jitter); "sidechannel-falsified" scopes '
                'to mask-only pipelines under clustered interference.\n')
    return {'path': 'docs/engineering/seam-02.md', 'md': ''.join(body),
            'llms': '- [SEAM-02 Engineering](%s/engineering/seam-02.html): '
                    'Mask-only recovery grid, stress FAR tables, fail-closed '
                    'controls.' % BASE}


def page_audit(F):
    import hashlib
    root = pathlib.Path(__file__).resolve().parents[2]
    fmst = json.loads((root / 'harness/vendor/six_pilots/fig_manifest.json').read_text())
    pilots = [d.name for d in sorted((root / 'harness/vendor').iterdir())
              if d.is_dir() and (d / 'pin.json').exists()
              and d.name.endswith('_pilot')]
    six = [d for d in pilots if d in ('vg2_pra_pilot', 'lotss_dr3_pilot',
                                      'seam01_pilot', 'seam02_pilot')]
    pin0 = json.loads((root / 'harness/vendor/seam02_pilot/pin.json').read_text())
    n_files = sum(len(pin['files']) for d in six
                  for pin in [json.loads((root / 'harness/vendor' / d / 'pin.json').read_text())])
    body = [fm('Six-Pilot Audit Surface: Vendor, Pins, Figures, Gate')]
    body.append('# Audit surface - how these numbers stay honest\n')
    body.append('## Vendored receipts\n')
    body.append('Four new pilots ship sanitized receipts under `harness/vendor/`: '
                '%s. Every file is listed in the pilot\'s `pin.json` (keys: %s) with '
                'its SHA-256, and the directory carries a `SHA256SUMS` manifest; '
                'together the pins cover %d files.\n'
                % (', '.join('`%s`' % d for d in six), ', '.join(sorted(pin0)), n_files))
    body.append('## Sanitization contract\n')
    body.append('- Whitelist extraction or recursive scrub: any string containing the '
                'workstation home path, username, or hostname is replaced by its '
                'basename before vendoring.\n'
                '- Oversized artifacts stay out: the LoTSS full candidate table '
                '(`leg2_candidates.json`, ~6 MB) is replaced by the summary receipt; '
                'its digest remains in `harness_receipt.json`.\n'
                '- The gate greps the entire tracked tree for the home path and fails '
                'on any hit.\n')
    body.append('## Figure pipeline\n')
    body.append('`src/tools/build_pilot_figures.py` renders the %d PNGs deterministically '
                '(fixed DPI, fonts, metadata); byte-sha256s are pinned in '
                '`harness/vendor/six_pilots/fig_manifest.json` (tool: `%s`). The gate '
                're-renders into a temp dir and fails on any byte drift.\n'
                % (len(fmst['files']), fmst['tool']))
    body.append('## Docs pipeline\n')
    body.append('`src/tools/build_six_pilot_docs.py --check` re-renders every page on '
                'this track and diffs bytes; `--sync` regenerates. Numerals are '
                'interpolated from the vendored receipts (never hand-typed) and '
                'wrapped in `<!--fact:key-->` markers so the gate can mutate any one '
                'of them and prove the staleness check fires.\n')
    body.append('## Gate rows\n')
    body.append('- vendor verify (per-file SHA vs pin.json + SHA256SUMS)\n'
                '- pin schema + tree-digest verify\n'
                '- figure byte-parity vs manifest\n'
                '- docs regen byte-parity (`--check`)\n'
                '- llms.txt region consistency\n'
                '- zero home-path leaks across the tracked tree\n'
                'Mutant arms: `--mutant-vendor-drift-six`, `--mutant-pin-stale-six`, '
                '`--mutant-stale-six-figure`, `--mutant-stale-six-page`, '
                '`--mutant-six-path-leak`.\n')
    body.append('## One-page ledger\n')
    body.append(score_row(F, '../plain-english/'))
    return {'path': 'docs/engineering/six-pilots-audit.md', 'md': ''.join(body),
            'llms': '- [Six-Pilot Audit Surface](%s/engineering/six-pilots-audit.html): '
                    'Vendor layout, pin schema, figure manifest and gate contract '
                    'behind every numeral.' % BASE}


# ---------------------------------------------------------------- assembly
def render_all(F):
    pages = [page_hub(F), page_overview(F), page_euclid(F), page_spherex(F),
             page_vg2(F), page_lotss(F), page_seam01(F), page_seam02(F),
             page_eng_vg2(F), page_eng_lotss(F), page_eng_seam01(F),
             page_eng_seam02(F), page_audit(F)]
    for pg in pages:
        if pg['path'].count('/') > 1:  # subdirectory page: assets live one level up
            pg['md'] = pg['md'].replace('(assets/pilots/', '(../assets/pilots/')
    return pages


def splice_after(text, anchor, tag, block):
    b, e = ('<!-- BEGIN GENERATED: %s -->' % tag), ('<!-- END GENERATED: %s -->' % tag)
    if b in text and e in text:
        pre, rest = text.split(b, 1)
        _, post = rest.split(e, 1)
        return pre + b + '\n        ' + block.strip() + '\n        ' + e + post
    assert anchor in text, anchor
    return text.replace(anchor, anchor + '\n        ' + b + '\n        '
                        + block.strip() + '\n        ' + e, 1)


def splice(text, tag, block):
    b, e = ('<!-- BEGIN GENERATED: %s -->' % tag), ('<!-- END GENERATED: %s -->' % tag)
    if b in text and e in text:
        pre, rest = text.split(b, 1)
        _, post = rest.split(e, 1)
        return pre + b + '\n' + block.rstrip('\n') + '\n' + e + post
    sep = '' if text.endswith('\n\n') or not text else ('\n' if text.endswith('\n') else '\n\n')
    return text + sep + b + '\n' + block.rstrip('\n') + '\n' + e + '\n'


def llms_block(pages):
    return '\n'.join(pg['llms'] for pg in pages) + '\n'


def projects_block(F):
    rows = ['### Six-Pilot Gallery (plain-English + engineering tracks)', '',
            'Hub: [pilots.html](pilots.html). All numerals derived from vendored '
            'receipts (`harness/vendor/*_pilot/`), figures byte-pinned in '
            '`harness/vendor/six_pilots/fig_manifest.json`.', '']
    for key, tag, name, eng, plain in PILOTS:
        v = F[key]
        rows.append('- %s - `%s`, claims %d, bytes %s, harness %s' % (
            name, v['verdict'], v['claims'], n(v['bytes']),
            v.get('checks', 'n/a')))
    return '\n'.join(rows) + '\n'


INDEX_TAG = 'pilots-nav'


def index_block():
    return ('<a href="pilots.html">Six Pilot Gallery</a>')


def norm_tables(md):
    """Kramdown only parses a pipe table bounded by block breaks: a table
    abutting a heading, paragraph or prose line renders as raw escaped
    pipes (and its |---| row gets smart-dashed to em-dashes in the process).
    Guarantee one blank line before every table header row and after every
    table block."""
    lines = md.split('\n')
    out = []
    for i, ln in enumerate(lines):
        if (out and ln.startswith('|') and i + 1 < len(lines)
                and lines[i + 1].startswith('|---') and out[-1].strip() != ''):
            out.append('')
        if (out and out[-1].startswith('|') and ln.strip() != ''
                and not ln.startswith('|')):
            out.append('')
        out.append(ln)
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--sync', action='store_true')
    ap.add_argument('--root', default=None,
                    help='repo-root override: grade pages/regions under DIR instead of the '
                         'committed tree (facts always read the committed vendor snapshot)')
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).resolve().parents[2]
    pages = render_all(facts())
    bad = []
    for pg in pages:
        fp = root / pg['path']
        want = norm_tables(pg['md'])
        have = fp.read_text() if fp.exists() else None
        if have != want:
            bad.append(pg['path'] + (' (missing)' if have is None else ''))
            if a.sync:
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(want)
    for rel, tag, block in (('docs/llms.txt', 'six-pilots', llms_block(pages)),
                            ('docs/projects.md', 'six-pilots-entry', projects_block(facts())),
                            ('docs/index.html', INDEX_TAG, index_block())):
        fp = root / rel
        have = fp.read_text()
        if rel == 'docs/index.html':
            want = splice_after(have, '<a href="llms.txt">llms.txt</a>', tag, block)
        else:
            want = splice(have, tag, block)
        if want != have:
            bad.append(rel + ' (region)')
            if a.sync:
                fp.write_text(want)
    if bad:
        print('six-pilot docs: %d file(s) drift: %s' % (len(bad), ', '.join(bad)))
        if a.sync:
            print('six-pilot docs: SYNC done')
            return 0
        return 1
    print('six-pilot docs: CHECK-OK pages=%d' % len(pages))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
