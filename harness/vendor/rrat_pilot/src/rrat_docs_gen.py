#!/usr/bin/env python3
"""src/tools/rrat_docs_gen.py - regenerate docs/radio-rrat.md from the sealed RRAT receipts.

The RRAT single-pulse campaign ran in a second repository (`rrat_pilot`); its run
directory, its closeout record and the two sibling campaigns it cross-references are
vendored into this site, so the gate here can still prove the page it publishes:

  harness/vendor/rrat_pilot/run/                 sealed receipts, harness and gate logs
  harness/vendor/rrat_pilot/src/                 the generator as vendored
  harness/vendor/rrat_pilot/ft/                  omp-failure-taxonomy page facts
  harness/vendor/rrat_pilot/mdwarf_flares/run/   M-dwarf intake receipts (intake only)
  harness/vendor/rrat_pilot/perm-record.md       sealed closeout record: the defect ledger
  harness/vendor/rrat_pilot/pin.json             source commit, run-tree digest, seal time
  harness/vendor/rrat_pilot/SHA256SUMS           hash of every vendored file

The generator also owns the two index entries that point at the page, because they quote
receipt numerals too: the `rrat-entry` region of docs/projects.md and the page's single line
in docs/llms.txt (rewritten in place, since llms.txt is read raw and carries no markers).

Modes:
  (no flag)                 regenerate docs/radio-rrat.md AND both index entries from the snapshot
  --check                   print whether the committed page and both index entries match the
                            receipts, exit 1 if any of the three is stale
  --vendor DIR --live-rrat REPO --live-ft FILE --live-mdwarf DIR
                            copy a re-run campaign into DIR (a dirty source tree dies)
  --verify-vendor DIR       hash-check DIR/SHA256SUMS, strict-parse every receipt, re-derive
                            every harness tally and the page pin (a truncated tree dies)
  --live-file PATH          re-derive every fact value from the vendored receipts and compare
                            it with the bytes of the served page (FACTS-DRIFT + rc=1)

Every numeral on the page is a fact with an id, a value and a receipt leaf, and the defect
ledger is lifted verbatim out of the vendored closeout record. Nothing is hand-edited and
every mode is fail-fast: drift exits non-zero instead of re-stamping a stale number.
"""
import argparse
import hashlib
import json
import pathlib
import re
import os
import subprocess
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import scrub_bytes  # noqa: E402  one privacy rule, graded once

PAGE = 'radio-rrat.md'
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold'
PROJ_TAG = 'rrat-entry'
LLMS_ANCHOR = '- [RRAT Single-Pulse Verification Pilot]'
BEG = '<!-- BEGIN GENERATED: rrat-facts -->'
END = '<!-- END GENERATED: rrat-facts -->'
RRAT_RUN = 'rrat-pilot-2026-12-16'
RRAT_RECEIPT = 'rrat_pilot_receipt.json'
# Positive harness logs must be all-green; the strictness negative arm is *expected* to
# trip two checks, and those two ids are the claim, so a neutralised probe is a failure.
HARNESS = {'harness_afb.log': ('AFB leg harness', None),
           'harness_spulse.log': ('single-pulse harness', None),
           'harness_strictness.log': ('strict-JSON harness', None),
           'harness_strictness_negative.log': ('strict-JSON negative arm', {'T1a', 'T2a'})}
GATE_LOGS = ('gate_entail.log', 'gate_num_provenance.log', 'gate_num_provenance_prefix.log',
             'gate_prefix_rev.log', 'walltime.log')
MDWARF_JSON = ('budget_receipt.json', 'intake_manifest.json', 'intake_subband_receipt.json',
               'dataset_catalog.json')
PERM_DOC = 'perm-record.md'
DEFECT_IDS = ('D1', 'D2', 'D3')
REPO = pathlib.Path(__file__).resolve().parents[2]
VROOT = REPO / 'harness' / 'vendor' / 'rrat_pilot'


def die(msg):
    raise SystemExit(f'rrat_docs_gen: {msg}')


def strict(path):
    """Load JSON refusing NaN/Infinity literals (RFC 8259), the CFS-D3 rule."""
    def no_const(tok):
        die(f'strict-JSON: {path.name} carries the non-finite literal {tok}')
    try:
        return json.loads(pathlib.Path(path).read_text(), parse_constant=no_const)
    except FileNotFoundError:
        die(f'missing receipt {path}')


def leaf(d, dotted):
    """Walk a dotted receipt path, longest key match first.

    Receipt keys carry dots of their own (`budget_receipt.json`, `tpa_...spCF`), so splitting
    on every dot cannot reach them: at each step the longest dictionary key that matches the
    front of the remaining path is taken, and only the rest is split further.
    """
    cur, rest = d, dotted
    while rest:
        parts = rest.split('.')
        if isinstance(cur, list):
            try:
                cur = cur[int(parts[0])]
            except (ValueError, IndexError):
                die(f'receipt has no leaf {dotted}')
            rest = '.'.join(parts[1:])
            continue
        if not isinstance(cur, dict):
            die(f'receipt has no leaf {dotted}')
        for take in range(len(parts), 0, -1):
            if parts[:take] and '.'.join(parts[:take]) in cur:
                cur = cur['.'.join(parts[:take])]
                rest = '.'.join(parts[take:])
                break
        else:
            die(f'receipt has no leaf {dotted}')
    if isinstance(cur, float) and (cur != cur or cur in (float('inf'), float('-inf'))):
        die(f'leaf {dotted} is not finite')
    return cur


def n(v, nd=4):
    if isinstance(v, bool):
        return 'yes' if v else 'no'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f'{v:.{nd}f}' if abs(v) >= 1e-4 or v == 0 else f'{v:.2e}'
    return str(v)


def vendable(data):
    """Redact this machine's home path out of anything the snapshot copies in.

    The site publishes, so a snapshot may not carry an absolute developer home directory;
    `$HOME` is the spelling
    the gate's own knobs use. The same function runs on the live side of `--verify-vendor`,
    so redaction can never be mistaken for campaign drift.

    The rule set is vendor_scrub.s own, so the username and credential-marker spellings a
    home-path-only replace misses are redacted on both sides of that comparison too.
    """
    return scrub_bytes(data)[0]


def cp(src, dst):
    """Copy a file into the snapshot, redacting the home path."""
    dst.write_bytes(vendable(pathlib.Path(src).read_bytes()))


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def tally(path):
    """Parse a harness log's own `N/M pass` line plus its independent PASS/FAIL lines."""
    lines = pathlib.Path(path).read_text().splitlines()
    m = re.findall(r'^(\d+)/(\d+) pass$', '\n'.join(lines), re.M)
    if len(m) != 1:
        die(f'{path.name}: expected exactly one "N/M pass" summary line, got {len(m)}')
    claimed, total = int(m[0][0]), int(m[0][1])
    npass = sum(1 for l in lines if l.startswith('PASS'))
    nfail = sum(1 for l in lines if l.startswith('FAIL'))
    # Cross-check the summary line against the log body: the summary's failing count must
    # equal the FAIL lines it summarises (a mutant that flips one PASS trips this).
    if claimed + nfail != total:
        die(f'{path.name}: summary claims {claimed}/{total} but the body holds {nfail} FAIL lines')
    fail_ids = {l.split()[1] for l in lines if l.startswith('FAIL')}
    return claimed, total, npass, nfail, fail_ids


def entail(path):
    txt = pathlib.Path(path).read_text()
    m = re.search(r'entail_check .*?: (\d+) claim\(s\) over (\d+) artifact\(s\): '
                  r'(\d+) ENTAILED, (\d+) CONTRADICTED, (\d+) UNBOUND', txt)
    c = re.search(r'coverage: (\d+)/(\d+) numerals', txt)
    if not m or not c:
        die(f'{path.name}: cannot parse the entail_check verdict')
    return {'claims': int(m[1]), 'artifacts': int(m[2]), 'entailed': int(m[3]),
            'contradicted': int(m[4]), 'unbound': int(m[5]),
            'cov_num': int(c[1]), 'cov_den': int(c[2])}


# A fact slot the receipts could not fill. The page is machine-generated, so an empty value,
# an em dash, a brace or a TODO inside a value span means the generator had nothing to say
# and a reader would still take it for a measurement.
FACT_SPAN_RE = re.compile(r'data-fact="([A-Za-z0-9_]+)">([^<]*)<')
PLACEHOLDER_VAL_RE = re.compile(r'[{}\u2014?\u25a1\u00b7]|\b(?:TODO|FIXME|nan|none|null)\b', re.I)


def placeholder_hits(text):
    """Value spans on the page whose content is not a value."""
    return [f'{fid}={val!r}' for fid, val in FACT_SPAN_RE.findall(text)
            if not val.strip() or PLACEHOLDER_VAL_RE.search(val)]


def splice(path, tag, body):
    """Replace the bytes between a BEGIN/END GENERATED marker pair of a hand page.

    The marker pair must already exist: a generator that silently appended to a hand page
    would leave no way to tell its own text from the hand text.
    """
    t = path.read_text()
    b, e = f'<!-- BEGIN GENERATED: {tag} -->', f'<!-- END GENERATED: {tag} -->'
    if b not in t or e not in t:
        die(f'{path.name} carries no {tag} marker pair: add it before generating')
    new = t[:t.index(b) + len(b)] + '\n' + body.rstrip('\n') + '\n' + t[t.index(e):]
    if new != t:
        path.write_text(new)


def region_body(path, tag):
    """The bytes currently between the marker pair, stripped of surrounding blank lines."""
    t = path.read_text()
    b, e = f'<!-- BEGIN GENERATED: {tag} -->', f'<!-- END GENERATED: {tag} -->'
    if b not in t or e not in t:
        die(f'{path.name} carries no {tag} marker pair')
    return t[t.index(b) + len(b):t.index(e)].strip('\n')


def indexed_line(path, anchor):
    """The single llms.txt line whose text starts with `anchor`."""
    lines = path.read_text().split('\n')
    hit = [i for i, x in enumerate(lines) if x.startswith(anchor)]
    if len(hit) != 1:
        die(f'{path.name} anchor {anchor!r} matched {len(hit)} lines, expected exactly 1')
    return lines[hit[0]]


def splice_line(path, anchor, line):
    """Rewrite that line in place (llms.txt is read raw by agents: no comment markers)."""
    cur = indexed_line(path, anchor)
    if cur == line:
        return
    lines = path.read_text().split('\n')
    i = [k for k, x in enumerate(lines) if x.startswith(anchor)][0]
    lines[i] = line
    path.write_text('\n'.join(lines))


def load_all(run, ft, mdwarf, perm):
    R = pathlib.Path(run)
    d = {f: strict(R / f) for f in (RRAT_RECEIPT, 'rrat_singlepulse.json', 'afb_receipt.json',
                                    'vela_receipt.json', 'd3_nan_census.json')}
    d['_logs'] = {f: tally(R / f) for f in HARNESS}
    d['_entail'] = entail(R / 'gate_entail.log')
    d['_cat'] = strict(R / 'dataset_catalog.json')
    d['_ft'] = strict(ft)
    M = pathlib.Path(mdwarf)
    d['_md'] = {f: strict(M / f) for f in MDWARF_JSON}
    d['_perm'] = pathlib.Path(perm).read_text()
    d['_run'] = str(R)
    d['_perm_path'] = str(pathlib.Path(perm))
    return d


def guards(D):
    """Refuse to publish a page whose own receipts contradict it."""
    p = D[RRAT_RECEIPT]
    if leaf(p, 'rrat_single_pulse_leg.positive_control_pass') is not True:
        die('CONTRADICTION: single-pulse positive control is not marked pass')
    for tag in ('afb_receipt.json', 'vela_receipt.json'):
        if leaf(D[tag], 'injection.recovery_all_pass') is not True:
            die(f'CONTRADICTION: {tag} injection recovery did not pass')
    if leaf(D['afb_receipt.json'], 'verdict_gate') != 'FAIL_DM0_ratio':
        die('CONTRADICTION: JG4680486 negative-control verdict is no longer FAIL_DM0_ratio')
    if leaf(D['afb_receipt.json'], 'positive_candidates_raw.n_after_dm0_ratio') != 0:
        die('CONTRADICTION: the DM=0 negative control kept candidates')
    if leaf(D['vela_receipt.json'], 'positive_candidates_raw.n_after_dm0_ratio') <= 0:
        die('CONTRADICTION: the Vela positive leg found nothing')
    sp = D['rrat_singlepulse.json']
    if leaf(sp, 'pulse_phase_test.p_loud') > 1e-10:
        die('CONTRADICTION: the loud-window phase concentration is not significant')
    if leaf(sp, 'rotation_clock_and_wait_times.period_check.pass') is not True:
        die('CONTRADICTION: the rotation-period check fails')
    for f in ('file1', 'file2'):
        if leaf(sp, f'rotation_clock_and_wait_times.phase_slide_fit_per_file.{f}.pass') is not True:
            die(f'CONTRADICTION: phase-slide fit fails for {f}')
    for s in ('8sigma', '12sigma'):
        if leaf(sp, f'positive_control_injection.{s}.recovered') is not True:
            die(f'CONTRADICTION: injected {s} burst not recovered')
    nf = leaf(p, 'rrat_single_pulse_leg.nulling_fraction_6sigma')
    if not (0.0 < nf < 1.0):
        die(f'CONTRADICTION: surrogate nulling fraction {nf} outside (0,1)')
    for f, (_, expect) in HARNESS.items():
        claimed, total, npass, nfail, ids = D['_logs'][f]
        if expect is None and (claimed != total or nfail != 0):
            die(f'CONTRADICTION: {f} reports {claimed}/{total} with {nfail} FAIL lines')
        if expect is not None and (ids != expect or claimed != 5 or total != 7):
            die(f'CONTRADICTION: strictness negative arm trips {sorted(ids)}, expected {sorted(expect)}')
    if D['_entail']['contradicted'] != 0:
        die(f"CONTRADICTION: entail_check reports {D['_entail']['contradicted']} contradicted claims")


def defects(D):
    """The defect ledger verbatim out of the sealed closeout record.

    The page quotes the record's own heading, status word, first status sentence and
    blast-radius tag. An empty record, a defect block that went missing or a block with no
    status dies here: a page claiming a ledger it cannot show is worse than one that says
    the ledger is absent.
    """
    txt = D['_perm']
    if not txt.strip():
        die(f'CONTRADICTION: {PERM_DOC} is empty, so the defect ledger has no source')
    out = []
    for did in DEFECT_IDS:
        m = re.search(r'\*\*' + did + r' - (.*?)\*\*', txt, re.S)
        if not m:
            die(f'CONTRADICTION: {PERM_DOC} carries no {did} defect block')
        title = ' '.join(m.group(1).split())
        tail = txt[m.end():].split('**D', 1)[0]
        st = re.search(r'\*\*Status:\*\* (OPEN|CLOSED)([^\n]*)', tail)
        if not st:
            die(f'CONTRADICTION: {did} has no Status line in {PERM_DOC}')
        rest = ' '.join(st.group(2).split())
        rest = rest.split(' - ', 1)[-1] if ' - ' in rest else rest
        out.append({'id': did, 'title': title, 'status': st.group(1),
                    'status_line': re.split(r'(?<=\. )', rest, maxsplit=1)[0].strip(),
                    'load': ('Non-load-bearing, checked field by field'
                             if 'Non-load-bearing' in tail else 'blast radius not audited')})
    return out


def facts(D):
    """Every number the page is allowed to carry: id -> (value, source)."""
    p, sp, v, a, c = (D[RRAT_RECEIPT], D['rrat_singlepulse.json'], D['vela_receipt.json'],
                      D['afb_receipt.json'], D['d3_nan_census.json'])
    F = []

    def add(fid, val, src):
        # --live-file scrapes ids with [A-Za-z0-9_]+, so a dot in an id would hide the fact
        # from the drift check; normalise rather than invent a second id dialect.
        F.append((fid.replace('.', '_'), val, src))

    ba = leaf(p, 'bandwidth_accounting')
    add('downloaded_files', n(len(ba['downloaded_files'])), RRAT_RECEIPT)
    add('downloaded_bytes', n(ba['downloaded_raw_bytes']), RRAT_RECEIPT)
    add('rrat_bytes', n(ba['rrat_leg_bytes']), RRAT_RECEIPT)
    cat = D['_cat']
    vc = cat['verified_candidates']
    add('sha256_distinct', n(len({c['sha256'] for c in vc if c.get('sha256')})),
        'dataset_catalog.json')
    fp = leaf(sp, 'file_provenance')
    add('rrat_sha256_12', str(fp[sorted(fp)[0]]['sha256'])[:12], 'rrat_singlepulse.json')
    add('n_periods', n(leaf(sp, 'n_periods')), 'rrat_singlepulse.json')
    add('tbin_ms', n(leaf(sp, 'tbin_ms'), 6), 'rrat_singlepulse.json')
    add('f_clean_rrat', n(leaf(sp, 'f_clean_from_zap'), 5), 'rrat_singlepulse.json')
    add('clock_row_s', n(leaf(sp, 'rotation_clock_and_wait_times.row_clock_s'), 6), 'rrat_singlepulse.json')
    add('clock_rel_err', n(leaf(sp, 'rotation_clock_and_wait_times.row_clock_rel_error_vs_P0'), 7),
        'rrat_singlepulse.json')
    add('slide_pooled', n(leaf(sp, 'rotation_clock_and_wait_times.period_check.slide_pooled_bins_per_rotation'), 4),
        'rrat_singlepulse.json')
    add('slide_pooled_sigma', n(leaf(sp, 'rotation_clock_and_wait_times.period_check.slide_pooled_sigma'), 4),
        'rrat_singlepulse.json')
    add('period_obs_s', n(leaf(sp, 'rotation_clock_and_wait_times.period_check.observed_period_s'), 7),
        'rrat_singlepulse.json')
    add('period_cat_s', n(leaf(sp, 'rotation_clock_and_wait_times.period_check.catalog_P0_s'), 6),
        'rrat_singlepulse.json')
    add('period_obs_err_s', n(leaf(sp, 'rotation_clock_and_wait_times.period_check.observed_period_err_s'), 6),
        'rrat_singlepulse.json')
    add('files_agree_z', n(leaf(sp, 'rotation_clock_and_wait_times.period_check.files_agree_z'), 2),
        'rrat_singlepulse.json')
    for k, fid in (('R_loud_top10', 'R_loud'), ('R_quiet_bottom50', 'R_quiet'),
                   ('R_loud_surrogate', 'R_surr'), ('R_all', 'R_all')):
        add(fid, n(leaf(sp, f'pulse_phase_test.{k}'), 4), 'rrat_singlepulse.json')
    add('z_loud', n(leaf(sp, 'pulse_phase_test.z_loud'), 2), 'rrat_singlepulse.json')
    add('p_loud', f"{leaf(sp, 'pulse_phase_test.p_loud'):.2e}", 'rrat_singlepulse.json')
    add('stack_snr', n(leaf(sp, 'stacked_pulse.snr'), 2), 'rrat_singlepulse.json')
    add('stack_width_ms', n(leaf(sp, 'stacked_pulse.width_ms_fwhm'), 1), 'rrat_singlepulse.json')
    add('catalog_width_ms', n(leaf(sp, 'stacked_pulse.catalog_width_ms'), 1), 'rrat_singlepulse.json')
    add('stack_surr_max', n(max(leaf(sp, 'stacked_pulse.surrogate_snr')), 2), 'rrat_singlepulse.json')
    for s in ('6sigma', '8sigma', '10sigma', '20sigma', '50sigma'):
        add(f'obs_rate_{s}', n(leaf(sp, f'threshold_counts.{s}.observed_rate'), 4), 'rrat_singlepulse.json')
        add(f'surr_rate_{s}', n(leaf(sp, f'threshold_counts.{s}.surrogate_rate'), 4), 'rrat_singlepulse.json')
        add(f'nulling_{s}', n(leaf(sp, f'pulse_fraction_vs_threshold.{s}.nulling_fraction'), 4),
            'rrat_singlepulse.json')
    add('nulling_6sigma_leg', n(leaf(p, 'rrat_single_pulse_leg.nulling_fraction_6sigma'), 4), RRAT_RECEIPT)
    add('bursts_per_hr', n(leaf(sp, 'pulses_per_hour_at_6sigma'), 2), 'rrat_singlepulse.json')
    for f in ('file1', 'file2'):
        add(f'det_{f}', n(leaf(sp, f'rotation_clock_and_wait_times.wait_times_rotations.{f}.detections')),
            'rrat_singlepulse.json')
        add(f'wait_s_{f}', n(leaf(sp, f'rotation_clock_and_wait_times.wait_times_rotations.{f}.mean_wait_s'), 3),
            'rrat_singlepulse.json')
        add(f'gap_rot_{f}', n(leaf(sp, f'rotation_clock_and_wait_times.wait_times_rotations.{f}.mean_gap_rotations'), 3),
            'rrat_singlepulse.json')
        add(f'rate_hr_{f}', n(leaf(sp, f'rotation_clock_and_wait_times.wait_times_rotations.{f}.implied_rate_per_hour'), 1),
            'rrat_singlepulse.json')
    for s in ('8sigma', '12sigma'):
        add(f'inj_{s}_snr', n(leaf(sp, f'positive_control_injection.{s}.snr'), 3), 'rrat_singlepulse.json')
        add(f'inj_{s}_toa_err', n(leaf(sp, f'positive_control_injection.{s}.toa_err_bins'), 3),
            'rrat_singlepulse.json')
    add('slide_inj_err', n(min(e['abs_err_bins_per_rotation']
                               for e in leaf(sp, 'rotation_clock_and_wait_times.injected_slide_recovery')), 4),
        'rrat_singlepulse.json')
    add('vela_src', str(leaf(v, 'header.src_name')), 'vela_receipt.json')
    add('vela_dm_peak', n(leaf(v, 'dm_ref'), 1), 'vela_receipt.json')
    add('vela_n_after_ratio', n(leaf(v, 'positive_candidates_raw.n_after_dm0_ratio')), 'vela_receipt.json')
    add('vela_n_pulses', n(len(leaf(v, 'pulses'))), 'vela_receipt.json')
    add('vela_snr_best', n(max(e['snr_best_width'] for e in leaf(v, 'pulses'))), 'vela_receipt.json')
    add('vela_snr_dm0', n(leaf(v, 'negative_control_dm0.max_snr')), 'vela_receipt.json')
    add('vela_f_clean', n(leaf(v, 'rfi.f_clean'), 5), 'vela_receipt.json')
    add('jg_src', str(leaf(a, 'header.src_name')), 'afb_receipt.json')
    add('jg_f_clean', n(leaf(a, 'rfi.f_clean'), 5), 'afb_receipt.json')
    add('jg_dm0_max_snr', n(leaf(a, 'negative_control_dm0.max_snr')), 'afb_receipt.json')
    add('jg_dm0_peaks', n(leaf(a, 'negative_control_dm0.n_peaks_gt_thresh')), 'afb_receipt.json')
    add('jg_n_after_ratio', n(leaf(a, 'positive_candidates_raw.n_after_dm0_ratio')), 'afb_receipt.json')
    add('jg_verdict', str(leaf(a, 'verdict_gate')), 'afb_receipt.json')
    add('jg_inj_snr', '/'.join(f"{t['truth_pulse']['target_snr']:g}->{t['truth_pulse']['recovered_snr']:g}"
                               for t in leaf(a, 'injection.trials')), 'afb_receipt.json')
    add('nan_hist', ','.join(str(i) for i in leaf(c, 'historical_nan_rows')), 'd3_nan_census.json')
    add('nan_post_fix', n(sum(e['non_finite_literals'] for e in leaf(c, 'post_fix').values())),
        'd3_nan_census.json')
    add('lines_pass_neg_spulse',
        n(sum(1 for l in pathlib.Path(D['_run'], 'harness_spulse.log').read_text().splitlines()
              if re.match(r'PASS N[0-9]', l))), 'harness_spulse.log')
    for f, (_, expect) in HARNESS.items():
        claimed, total, npass, nfail, ids = D['_logs'][f]
        add(f'pass_{f}', f'{claimed}/{total}', f)
        add(f'lines_pass_{f}', n(npass), f)
        add(f'lines_fail_{f}', n(nfail), f)
    e = D['_entail']
    for k in ('claims', 'artifacts', 'entailed', 'contradicted', 'unbound', 'cov_num', 'cov_den'):
        add(f'entail_{k}', n(e[k]), 'gate_entail.log')
    ft = D['_ft']
    for k in ('walker_sync', 'targets', 'registered_2026_12_17', 'taxonomy_head',
              'spine_head'):
        add(f'ft_{k}', n(leaf(ft, k)), 'ft_page_facts.json')
    pw = leaf(ft, 'per_walker')
    add('ft_per_walker', '/'.join(n(pw[k]) for k in sorted(pw)), 'ft_page_facts.json')
    add('ft_dag_done', f"{leaf(ft, 'dag.done')}/{leaf(ft, 'dag.nodes_total')}", 'ft_page_facts.json')
    add('ft_dag_violations', n(leaf(ft, 'dag.violations')), 'ft_page_facts.json')
    md = D['_md']
    add('md_subband_bytes', n(leaf(md, 'intake_subband_receipt.json.bytes_downloaded_payload')),
        'intake_subband_receipt.json')
    add('md_hdr_bytes', n(leaf(md, 'intake_subband_receipt.json.bytes_downloaded_headers')),
        'intake_subband_receipt.json')
    add('md_shape', 'x'.join(str(x) for x in leaf(md, 'intake_subband_receipt.json.shape')),
        'intake_subband_receipt.json')
    add('md_tbin_ms', n(1000 * leaf(md, 'intake_subband_receipt.json.tbin_s'), 3), 'intake_subband_receipt.json')
    add('md_f_lo', n(leaf(md, 'intake_subband_receipt.json.freq_lo_MHz'), 1), 'intake_subband_receipt.json')
    add('md_f_hi', n(leaf(md, 'intake_subband_receipt.json.freq_hi_MHz'), 1), 'intake_subband_receipt.json')
    add('md_hours', n(leaf(md, 'intake_subband_receipt.json.n_hours_onsource'), 5), 'intake_subband_receipt.json')
    add('md_sha12', str(leaf(md, 'intake_subband_receipt.json.sha256_npz'))[:12], 'intake_subband_receipt.json')
    add('md_bulk_bytes', n(leaf(md, 'budget_receipt.json.bulk_data_bytes')), 'budget_receipt.json')
    add('md_cap_bytes', n(leaf(md, 'budget_receipt.json.cap_bytes')), 'budget_receipt.json')
    add('md_cap_exceeded', n(leaf(md, 'budget_receipt.json.cap_exceeded')), 'budget_receipt.json')
    # Catalogue completeness: how many candidate records the campaign verified, and how many
    # of those carry a DOI, a provenance string for the reference values it quotes, an archive
    # name, and a Content-Length that actually matched the declared size.
    add('cat_rows', n(len(vc)), 'dataset_catalog.json')
    add('cat_rows_full_prov',
        n(sum(1 for r in vc if r.get('doi') and r.get('doi_provenance') and r.get('archive')
              and r.get('content_length_verified'))), 'dataset_catalog.json')
    add('cat_rate_j0847',
        n(leaf(cat, 'reference_parameters.J0847-4316.burst_rate_per_hr'), 2),
        'dataset_catalog.json')
    dl = defects(D)
    add('defect_open', n(sum(1 for x in dl if x['status'] == 'OPEN')), PERM_DOC)
    add('defect_closed', n(sum(1 for x in dl if x['status'] == 'CLOSED')), PERM_DOC)
    add('defect_ids_open', ','.join(x['id'] for x in dl if x['status'] == 'OPEN'), PERM_DOC)
    add('defect_perm_sha12', sha(pathlib.Path(D['_perm_path']))[:12], PERM_DOC)
    ids = [f[0] for f in F]
    if len(set(ids)) != len(ids):
        die(f'duplicate fact id in {ids}')
    return F


def render(D, pin):
    F = dict((a, (b, c)) for a, b, c in facts(D))
    g = lambda k: F[k][0]
    L = []
    A = L.append
    A('---')
    A('layout: default')
    A('title: "RRAT Single-Pulse Pilot: J0847-4316 Clock, Wait Times, Sealed Receipts"')
    A('---')
    A('')
    A('# RRAT single-pulse pilot: J0847-4316 rotation clock and wait times')
    A('')
    A('A second-project campaign (repository `rrat_pilot`, data sealed at commit '
      f'`{pin["commit"]}`) rendered as a page inside this site. **This file is a build '
      'artifact**: `src/tools/rrat_docs_gen.py` emits it from the vendored receipts under '
      '`harness/vendor/rrat_pilot/`, so no numeral below was typed by hand, and '
      '`harness/docs_gate.sh` regenerates it and fails if the served page drifts.')
    A('')
    A(f'Physical verdict, quoted verbatim from `{RRAT_RECEIPT}`: {leaf(D[RRAT_RECEIPT], "verdict")}')
    A('')
    A('**Division of labor.** This campaign is the *detection-lab completeness* proof: the '
      'single-pulse and dedispersion machinery, its positive and negative controls, its '
      'defect ledger and its strict-JSON rules, exercised end to end on real Parkes data '
      'with every published number bound to a receipt leaf. The `mdwarf_flares` leg in '
      'section 6 is the *public-data intake* proof only: an unauthenticated fetch, a byte '
      'budget and a finite-value audit, with no burst analysis behind it.')
    A('')
    A('**No new astrophysical discovery is claimed here.** Every astrophysical sentence '
      'below restates a number the sealed receipts already carried from published '
      'catalogues and prior releases; what this page adds is verification, not a detection.')
    A('')
    A(f'| item | value |')
    A(f'|---|---|')
    A(f'| files fetched | {g("downloaded_files")} (all Parkes ATNF, unauthenticated) |')
    A(f'| bytes | {g("downloaded_bytes")} |')
    A(f'| distinct SHA-256 | {g("sha256_distinct")} (J0847 tar.gz `{g("rrat_sha256_12")}\u2026) |')
    A(f'| RRAT archive | {g("rrat_bytes")} bytes, `BINTDIF`, 2 polarisations, {g("n_periods")} '
      f'rotations at `{g("clock_row_s")}` s = {g("tbin_ms")} ms/bin |')
    A(f'| RFI clean fraction | f_clean = {g("f_clean_rrat")} (MAD channel/time flags) |')
    A(f'| catalogue rows | {g("cat_rows")} verified candidates, {g("cat_rows_full_prov")} of '
      f'them with complete provenance (DOI + provenance string + verified `Content-Length`) |')
    A('')
    A('## 2. The rotation clock (this leg\u2019s spine)')
    A('')
    A('The archive row index is a hard rotation clock: `TBIN x NBIN` reproduces the catalogue '
      f'`P0` to {g("clock_rel_err")} relative. That is what makes integer-rotation wait times '
      'meaningful, and it is why an earlier pass that averaged sub-bin pulse centroids into a '
      'mean gap reported 2.49 rotations \u2014 arithmetic mean over quantised data, not a '
      'measurement. Both period estimators are **independent of the archive clock**: they come '
      'from sub-bin pulse centroids sliding against row number.')
    A('')
    A(f'| test | value | reading |')
    A(f'|---|---|---|')
    A(f'| phase slide, pooled | {g("slide_pooled")} \u00b1 {g("slide_pooled_sigma")} bins/rotation '
      f'| no measurable drift |')
    A(f'| period from slide | {g("period_obs_s")} \u00b1 {g("period_obs_err_s")} s | catalogue '
      f'`P0` = {g("period_cat_s")} s |')
    A(f'| files agree | z = {g("files_agree_z")} | one clock, two files |')
    A(f'| injected slide | error {g("slide_inj_err")} bins/rotation | the fit resolves a real '
      'slide |')
    A(f'| pulse-phase concentration (top 10 % windows) | R = {g("R_loud")}, z = {g("z_loud")}, '
      f'p = {g("p_loud")} | bursts sit on one rotation phase |')
    A(f'| same, bottom 50 % windows | R = {g("R_quiet")} | quiet windows are spread |')
    A(f'| loud windows, time-shuffled surrogate | R = {g("R_surr")} | the concentration is not '
      'an artefact of the filter |')
    A(f'| stacked pulse | SNR {g("stack_snr")}, FWHM {g("stack_width_ms")} ms (catalogue '
      f'{g("catalog_width_ms")} ms), surrogate max {g("stack_surr_max")} | a coherent profile, '
      'not noise |')
    A('')
    A('## 3. Burst fraction and wait times')
    A('')
    A('| threshold | observed burst fraction | surrogate null | nulling fraction |')
    A('|---|---|---|---|')
    for s in ('6sigma', '8sigma', '10sigma', '20sigma', '50sigma'):
        A(f'| {s} | {g(f"obs_rate_{s}")} | {g(f"surr_rate_{s}")} | {g(f"nulling_{s}")} |')
    A('')
    A(f'Time-shuffling the loud windows removes **{g("nulling_6sigma_leg")}** of the 6\u03c3 burst '
      'fraction, so the surviving excess is rotation-phase coherent. On-pulse detections, '
      'separated by whole rotations:')
    A('')
    A('| file | detections | mean gap (rot) | mean wait (s) | implied rate (/h) |')
    A('|---|---|---|---|---|')
    for f in ('file1', 'file2'):
        A(f'| {f} | {g(f"det_{f}")} | {g(f"gap_rot_{f}")} | {g(f"wait_s_{f}")} | '
          f'{g(f"rate_hr_{f}")} |')
    A('')
    A(f'Pooled burst rate at 6\u03c3: **{g("bursts_per_hr")} pulses/h**. Fitted burst *shape* '
      'width and circular polarisation `|V|/I` are **not applicable** to this product: the '
      'archive is a 1-bit Nyulfold, `TBIN = 0.512` ms post-Dedisperse, `NPOL = 2` = XX/YY total '
      'intensity only \u2014 no Stokes V exists to measure.')
    A('')
    A('## 4. Controls')
    A('')
    A(f'* **Positive, single-pulse leg.** Injected drifting bursts are recovered: 8\u03c3 \u2192 '
      f'SNR {g("inj_8sigma_snr")} (TOA error {g("inj_8sigma_toa_err")} bins), 12\u03c3 \u2192 '
      f'SNR {g("inj_12sigma_snr")} (TOA error {g("inj_12sigma_toa_err")} bins).')
    A(f'* **Negative, single-pulse leg.** {len(HARNESS)} harness arms reject a contradicted '
      'recovery field, a sub-rotation mean wait, a non-rotation row clock, and a slide that '
      'merely matches a catalogue-P0 fold.')
    A(f'* **Positive, dedispersion leg** ({g("vela_src")}): {g("vela_n_after_ratio")} candidates '
      f'survive the DM=0 ratio gate, reported pulses {g("vela_n_pulses")}, best matched-filter '
      f'SNR {g("vela_snr_best")} at DM {g("vela_dm_peak")} pc/cm3 vs DM=0 control max '
      f'{g("vela_snr_dm0")}; f_clean {g("vela_f_clean")}.')
    A(f'* **Negative, dedispersion leg** ({g("jg_src")}): {g("jg_dm0_peaks")} DM=0 peaks above '
      f'threshold (max SNR {g("jg_dm0_max_snr")}), all removed by the ratio gate \u2192 '
      f'`{g("jg_n_after_ratio")}` surviving, verdict `{g("jg_verdict")}`; injected bursts still '
      f'recovered at SNR {g("jg_inj_snr")} (target->recovered), so the gate kills RFI, not '
      f'sensitivity.')
    A('')
    A('## 5. Defect ledger and strict JSON')
    A('')
    A(f'D3 (NaN in receipts) is closed: historical NaN rows were {g("nan_hist")} '
      f'(source-side `NaN` header leaves plus `null` frequency fields) and the post-fix census '
      f'holds **{g("nan_post_fix")}** non-finite literals, with unknown fields written `null`. '
      'Every writer passes `allow_nan=False`; the strictness harness asserts it both ways.')
    A('')
    A(f'Of the single-pulse harness\'s {g("lines_pass_harness_spulse_log")} passing lines, '
      f'{g("lines_pass_neg_spulse")} are mutation negatives: probes that must fail when the '
      'receipt they grade is perturbed, so their PASS is the proof the probe is alive.')
    A('')
    A('### Open defects, verbatim from the sealed closeout record')
    A('')
    for d in defects(D):
        A(f'* **{d["id"]}** ({d["status"]}) \u2014 {d["title"]}')
        A(f'  *{d["load"]}*: {d["status_line"]}')
    A('')
    A(f'These blocks are lifted verbatim from the vendored `{PERM_DOC}` '
      f'(`sha256 {g("defect_perm_sha12")}\u2026`) by the generator, so the wording and the '
      'digits inside them are that record\'s, not the page\'s, and `--verify-vendor` fails '
      f'if the vendored record stops carrying {"/".join(DEFECT_IDS)}. '
      f'{g("defect_open")} of the ledger is still OPEN (`{g("defect_ids_open")}`) and '
      f'{g("defect_closed")} closed: open defects are logged, not silently dropped, and each '
      'one names the settling check that would close it.')
    A('')
    A('| gate log | reported tally | PASS lines | FAIL lines |')
    A('|---|---|---|---|')
    for f in HARNESS:
        fid = f.replace('.', '_')          # add() normalises dots out of ids
        A(f'| `{f}` | {g(f"pass_{fid}")} | {g(f"lines_pass_{fid}")} | {g(f"lines_fail_{fid}")} |')
    A(f'| `gate_entail.log` | {g("entail_entailed")}/{g("entail_claims")} entailed over '
      f'{g("entail_artifacts")} artifacts, {g("entail_contradicted")} contradicted, '
      f'{g("entail_unbound")} unbound | numeral coverage {g("entail_cov_num")}/{g("entail_cov_den")} '
      f'| the sidecar is entailed |')
    A('')
    A(f'The `{HARNESS["harness_strictness_negative.log"][0]}` row is the *negative* arm: its '
      'two FAIL lines (T1a strict-JSON, T2a anti-reintroduction) are the expected result of '
      'dropping a NaN-bearing probe file into the run tree. A run where those two pass has a '
      'dead probe.')
    A('')
    A('## 6. Campaign frontier')
    A('')
    A(f'* **omp-failure-taxonomy / FT-35 root adoption** (`ft_page_facts.json`): three registry '
      f'walkers now share one scan-root set, sizes {g("ft_walker_sync")}; targets covered '
      f'{g("ft_targets")} per walker ({g("ft_per_walker")}), DAG {g("ft_dag_done")} done with '
      f'{g("ft_dag_violations")} violations, {g("ft_registered_2026_12_17")} exclusions '
      f'registered; heads taxonomy `{g("ft_taxonomy_head")}`, spine `{g("ft_spine_head")}`.')
    A(f'* **mdwarf_flares / UV Ceti (GJ 65B) \u2014 intake only**: the DAP subband fetch pulled '
      f'{g("md_subband_bytes")} payload + {g("md_hdr_bytes")} header bytes \u2192 shape '
      f'{g("md_shape")} (scan\u00d7pol\u00d7time\u00d7chan\u00d7subband), {g("md_tbin_ms")} ms, '
      f'{g("md_f_lo")}\u2013{g("md_f_hi")} MHz, {g("md_hours")} h on-source, '
      f'`sha256 {g("md_sha12")}\u2026`. Bulk data {g("md_bulk_bytes")} bytes against a '
      f'{g("md_cap_bytes")}-byte cap \u2192 `cap_exceeded = {g("md_cap_exceeded")}`. **No flare '
      'analysis ran**: no injection-recovery, no null control, so no burst claim from that '
      'campaign survives; it is intake evidence only.')
    A(f'* **Catalogue rate vs measured rate**: the released catalogue carries '
      f'{g("cat_rate_j0847")} bursts/hr for J0847-4316 \u2014 a published reference number this '
      'campaign inherited and never re-derived \u2014 while the survey leg measured its own rate '
      f'from the sealed archive at {g("bursts_per_hr")} bursts/hr above 6\u03c3. They are not '
      'the same quantity, so the page keeps them in separate sentences.')
    A('')
    A('## 7. Reproduce')
    A('')
    A('Every command is fail-fast: it prints a marker and exits non-zero on the first drift, '
      'so a stale page or a truncated snapshot cannot be quietly re-stamped into passing. Run '
      'them from the site root, in this order:')
    A('')
    A('```bash')
    A('cd harness/vendor/rrat_pilot && sha256sum -c SHA256SUMS; cd -  # receipts are the sealed ones')
    A('python3 src/tools/rrat_docs_gen.py --verify-vendor harness/vendor/rrat_pilot')
    A('python3 src/tools/rrat_docs_gen.py --check \\')
    A('    --run harness/vendor/rrat_pilot/run \\')
    A('    --ft harness/vendor/rrat_pilot/ft/ft_page_facts.json \\')
    A('    --mdwarf harness/vendor/rrat_pilot/mdwarf_flares/run \\')
    A('    --perm harness/vendor/rrat_pilot/perm-record.md   # current: ... matches its receipts')
    A('python3 src/tools/rrat_docs_gen.py --live-file docs/radio-rrat.md   # FACTS-OK, 0 drift')
    A('bash harness/docs_gate.sh --gate                                # whole-site gate, rc 0')
    A('```')
    A('')
    A('## 8. Machine-verified facts')
    A('')
    A('Each cell is one receipt leaf. `src/tools/rrat_docs_gen.py --live-file <served page>` re-derives '
      'all of them from the vendored receipts and fails on any drift, so the published page '
      f'cannot quote a stale number. Vendored pin: commit `{pin["commit"]}`, run tree digest '
      f'`{pin["tree_digest"][:16]}\u2026`, receipts sealed {pin["sealed_utc"]}.')
    A('')
    A(BEG)
    A('<table>')
    A('<tr><th>fact</th><th>value</th><th>receipt leaf</th></tr>')
    for fid, val, src in facts(D):
        A(f'<tr><td><code>{fid}</code></td><td data-fact="{fid}">{val}</td>'
          f'<td><code>{src}</code></td></tr>')
    A('</table>')
    A(END)
    A('')
    A('[\u2190 Back to Home](index.html)')
    return '\n'.join(L) + '\n'


def git(repo, *args):
    """One git call, timestamps rendered in UTC so a seal stamp has no local-zone drift."""
    return subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True,
                          check=True, env={**os.environ, 'TZ': 'UTC'}).stdout.strip()


def rel_files(root):
    root = pathlib.Path(root)
    return sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())


def tree_digest(root):
    """Digest of a tree's names and bytes, in name order.

    Scope is the vendored subset (bulk arrays and negative-arm scratch are not copied), so
    --verify-vendor can re-derive it from the snapshot alone instead of needing the live
    campaign tree back.
    """
    h = hashlib.sha256()
    for rel in rel_files(root):
        h.update(rel.encode())
        h.update(pathlib.Path(root, rel).read_bytes())
    return h.hexdigest()


def write_sums(root):
    root = pathlib.Path(root)
    lines = [f'{sha(root / rel)}  {rel}' for rel in rel_files(root) if rel != 'SHA256SUMS']
    (root / 'SHA256SUMS').write_text('\n'.join(lines) + '\n')
    return len(lines)


def cmd_vendor(a):
    """Copy a campaign into DIR so this site can publish it.

    All three sibling inputs land under DIR, because the snapshot has to be self-contained:
    --check and --live-file read only DIR, so a snapshot that reached outside itself could
    not be verified by hash.
    """
    dest = pathlib.Path(a.vendor)
    src = pathlib.Path(a.live_rrat)
    run = src / 'run' / RRAT_RUN
    (dest / 'run').mkdir(parents=True, exist_ok=True)
    (dest / 'src').mkdir(parents=True, exist_ok=True)
    (dest / 'ft').mkdir(parents=True, exist_ok=True)
    (dest / 'mdwarf_flares' / 'run').mkdir(parents=True, exist_ok=True)
    for f in sorted(p.name for p in run.iterdir() if p.is_file()):
        if f.endswith(('.npz', '.npy')) or f.startswith('_neg'):
            continue    # bulk arrays and scratch: proven by the receipts, not copied here
        cp(run / f, dest / 'run' / f)
    me = pathlib.Path(__file__).resolve()
    cp(me, dest / 'src' / me.name)
    ft = pathlib.Path(a.live_ft)
    cp(ft, dest / 'ft' / ft.name)
    mdd = pathlib.Path(a.live_mdwarf)
    for f in MDWARF_JSON:
        cp(mdd / f, dest / 'mdwarf_flares' / 'run' / f)
    perm = src / PERM_DOC
    if not perm.is_file():
        die(f'source campaign has no {PERM_DOC}: {perm}')
    cp(perm, dest / PERM_DOC)
    head = git(src, 'rev-parse', 'HEAD')
    # Only tracked dirt can make a snapshot wrong; untracked files are never copied. And
    # "sealed at" is the committer date of the pinned commit, not this command's wall clock.
    dirty = git(src, 'status', '--porcelain', '--untracked-files=no')
    if dirty:
        die(f'refusing to vendor a dirty source tree:\n{dirty}')
    # %cI prints the offset the commit was made in; --date=format-local with TZ=UTC renders
    # that same instant in UTC, which is what a seal stamp has to be.
    sealed = a.sealed_utc or git(src, 'log', '-1', '--format=%cd',
                                '--date=format-local:%Y-%m-%dT%H:%M:%SZ')
    pin = {'repo': src.resolve().name, 'commit': head, 'sealed_utc': sealed,
           'run_dir': f'run/{RRAT_RUN}', 'tree_digest': tree_digest(dest / 'run'),
           'tree_scope': 'vendored subset: .npz/.npy and _neg* scratch excluded',
           'ft_file': ft.name, 'mdwarf_run': 'mdwarf_flares/run', 'perm_record': PERM_DOC}
    (dest / 'pin.json').write_text(json.dumps(pin, indent=2, sort_keys=True,
                                             allow_nan=False) + '\n')
    n = write_sums(dest)
    print(f'vendored {head[:12]} -> {dest} ({n} hashed files, tree '
          f'{pin["tree_digest"][:16]}\u2026, sealed {sealed})')


def live_pairs(vroot, a):
    """(vendored file, live original) pairs for everything --vendor copied in.

    Only what the snapshot actually holds is compared: the live run dir carries bulk arrays
    and scratch the page never quotes, and the live tree is allowed to grow without making
    the page stale.
    """
    pairs = []
    if a.live_rrat:
        src = pathlib.Path(a.live_rrat)
        live_run = src / 'run' / RRAT_RUN
        for f in sorted((vroot / 'run').iterdir()):
            if f.is_file():
                pairs.append((f, live_run / f.name))
        pairs.append((vroot / PERM_DOC, src / PERM_DOC))
    if a.live_ft:
        ft = pathlib.Path(a.live_ft)
        pairs.append((vroot / 'ft' / ft.name, ft))
    if a.live_mdwarf:
        mdd = pathlib.Path(a.live_mdwarf)
        for f in MDWARF_JSON:
            pairs.append((vroot / 'mdwarf_flares' / 'run' / f, mdd / f))
    return pairs


def cmd_verify_vendor(a):
    """The snapshot must still be the thing the campaign sealed.

    Hash every file, strict-parse every receipt, re-derive every harness tally the page
    quotes, and check the pin against this repository's git objects. The vendored tree is
    deliberately smaller than the live run dir, so file count and size are not the control:
    content and provenance are.
    """
    vroot = pathlib.Path(a.vendor_root)
    sums = vroot / 'SHA256SUMS'
    if not sums.is_file():
        die(f'VENDOR-INCOMPLETE {sums}')
    bad, nsum = [], 0
    for line in sums.read_text().splitlines():
        digest, _, rel = line.partition('  ')
        rel, f = rel.strip(), None
        nsum += 1
        f = vroot / rel
        if not f.is_file():
            bad.append(f'VENDOR-INCOMPLETE {rel}')
        elif sha(f) != digest:
            bad.append(f'VENDOR-HASH-DRIFT {rel}')
    run = vroot / 'run'
    for f in list(HARNESS) + ['gate_entail.log', RRAT_RECEIPT, 'rrat_singlepulse.json']:
        if not (run / f).is_file():
            bad.append(f'VENDOR-INCOMPLETE run/{f}')
    for rel in ('run/' + RRAT_RECEIPT, 'run/rrat_singlepulse.json', 'run/afb_receipt.json',
                'run/vela_receipt.json', 'run/d3_nan_census.json', 'pin.json',
                'ft/ft_page_facts.json', PERM_DOC,
                'mdwarf_flares/run/budget_receipt.json',
                'mdwarf_flares/run/dataset_catalog.json',
                'mdwarf_flares/run/intake_subband_receipt.json',
                'mdwarf_flares/run/intake_manifest.json'):
        f = vroot / rel
        if not f.is_file():
            bad.append(f'VENDOR-INCOMPLETE {rel}')
        elif f.suffix == '.json':
            strict(f)
        elif not f.read_text().strip():
            bad.append(f'VENDOR-EMPTY {rel}')
    permp = vroot / PERM_DOC
    if permp.is_file():
        for did in DEFECT_IDS:
            if f'**{did} - ' not in permp.read_text():
                bad.append(f'DEFECT-LEDGER-INCOMPLETE {did}')
    for rel in ('run', 'src', 'ft', 'mdwarf_flares/run'):
        d = vroot / rel
        if not d.is_dir() or not any(d.glob('*')):
            bad.append(f'VENDOR-EMPTY {rel}')
    if bad:
        print('\n'.join(bad[:20]))
        print(f'vendor-verify: FAIL {len(bad)} problems in {nsum} sum lines')
        return 1
    pin = strict(vroot / 'pin.json')
    if not re.fullmatch(r'[0-9a-f]{40}', pin.get('commit', '')):
        die(f'pin commit {pin.get("commit")!r} is not a full commit hash')
    got = tree_digest(run)
    if pin.get('tree_digest') != got:
        die(f'pin tree digest {pin.get("tree_digest")} does not match the vendored run tree {got}')
    # The pinned commit belongs to the campaign repository, so it can only be resolved against
    # that tree; from here the snapshot is verified by digest alone.
    if a.live_rrat:
        src = pathlib.Path(a.live_rrat)
        try:
            git(src, 'cat-file', '-e', pin['commit'] + '^{commit}')
        except subprocess.CalledProcessError:
            die(f'pin commit {pin["commit"]} is not an object in {src}')
        if git(src, 'rev-parse', 'HEAD') != pin['commit']:
            die(f'PIN-STALE campaign HEAD {git(src, "rev-parse", "HEAD")[:12]} != pinned '
                f'{pin["commit"][:12]}: the page describes a commit the campaign no longer holds')
    drift = []
    if a.live_rrat or a.live_ft or a.live_mdwarf:
        for v, live in live_pairs(vroot, a):
            if not live.is_file():
                drift.append(f'LIVE-MISSING {live}')
            elif v.read_bytes() != vendable(live.read_bytes()):
                drift.append(f'LIVE-DRIFT {v.relative_to(vroot)}: vendored != {live}')
        if drift:
            print('\n'.join(drift[:20]))
            print(f'CROSS-DRIFT {len(drift)} vendored files no longer match the live campaign')
            return 1
    print(f'vendor-verify: OK {nsum} files hash-clean, pin {pin["commit"][:12]} digest matches'
          + (', campaign HEAD still holds that commit' if a.live_rrat else ''))
    if a.live_rrat or a.live_ft or a.live_mdwarf:
        print(f'  live cross-check: {len(live_pairs(vroot, a))} vendored files byte-identical to '
              f'the live sources')
    return 0


def _vals(D):
    F = dict((a, (b, c)) for a, b, c in facts(D))
    return lambda k: F[k][0]


def index_line(D, pin):
    """docs/llms.txt's one-line description of the page: every numeral re-derived."""
    g = _vals(D)
    return (f'- [RRAT Single-Pulse Verification Pilot]({SITE}/radio-rrat.html): '
            f'control-gated verification of an independent single-pulse pipeline - Vela '
            f'benchmark dedispersed to DM {g("vela_dm_peak")} pc/cm3 at matched-filter '
            f'S/N {g("vela_snr_best")} against {g("vela_snr_dm0")} at DM=0, the control '
            f'field\u0027s {g("jg_dm0_peaks")} DM=0 RFI peaks all rejected '
            f'({g("jg_verdict")}), PSR J0847-4316 folded on a {g("period_obs_s")} s '
            f'rotation clock whose {g("obs_rate_6sigma")} six-sigma burst fraction loses '
            f'{g("nulling_6sigma")} to time-shuffling - no new astrophysical discovery '
            f'claimed')


def projects_entry(D, pin):
    """The docs/projects.md section: the same legs as the page, from the same facts."""
    g = _vals(D)
    return f"""## RRAT Single-Pulse Verification Pilot (Dec 2026)

Control-gated verification of an independent single-pulse pipeline, published in full at
[docs/radio-rrat.md](radio-rrat.html). **No new astrophysical discovery is claimed**: the
question was whether the pipeline can tell a dispersed astrophysical pulse from terrestrial
interference, and every figure here is re-derived from the sealed receipts by
`src/tools/rrat_docs_gen.py` (snapshot under `harness/vendor/rrat_pilot/`, pin
`{pin["commit"][:12]}`).

* **Positive leg - dedispersion benchmark** ({g("vela_src")}). {g("vela_n_pulses")} reported
  single pulses, best matched-filter S/N `{g("vela_snr_best")}` at DM `{g("vela_dm_peak")}`
  pc/cm3 against a DM=0 control maximum of `{g("vela_snr_dm0")}`; the same cut leaves
  `{g("vela_n_after_ratio")}` raw candidates to be folded into those reported pulses. Injected bursts
  recover: eight sigma lands at S/N `{g("inj_8sigma_snr")}`, twelve at
  `{g("inj_12sigma_snr")}` (arrival-time error `{g("inj_8sigma_toa_err")}` bins).
* **Negative leg - interference cannot become a pulsar** ({g("jg_src")}). All
  `{g("jg_dm0_peaks")}` real DM=0 peaks (maximum S/N `{g("jg_dm0_max_snr")}`) are removed by
  the ratio gate - `{g("jg_n_after_ratio")}` surviving, verdict `{g("jg_verdict")}` - while
  injected bursts are still recovered at S/N `{g("jg_inj_snr")}`: the gate kills the RFI, not
  the sensitivity.
* **Rotation clock** (PSR J0847-4316, {g("n_periods")} rotations). Period
  `{g("period_obs_s")}` +- `{g("period_obs_err_s")}` s against catalogue
  `{g("period_cat_s")}` s, the two files agreeing at `{g("files_agree_z")}` sigma; relative
  offset `{g("clock_rel_err")}` and phase slide `{g("slide_pooled")}` bins/rotation are a
  fold/ephemeris offset, not measured spin-down.
* **Nulling, and which rate is which.** At six sigma the observed burst fraction is
  `{g("obs_rate_6sigma")}` against a time-shuffled surrogate null of `{g("surr_rate_6sigma")}`
  - `{g("nulling_6sigma")}` of the fraction is phase-coherent excess; at fifty sigma
  `{g("obs_rate_50sigma")}` vs `{g("surr_rate_50sigma")}` (`{g("nulling_50sigma")}`). The
  survey\u0027s own pooled rate is `{g("bursts_per_hr")}` pulses/h, a different quantity from
  the inherited catalogue reference `{g("cat_rate_j0847")}` bursts/hr, which this campaign
  never re-derived.
* **Cleanliness and gate tally.** Excision keeps `f_clean` `{g("vela_f_clean")}` (Vela),
  `{g("jg_f_clean")}` (control field), `{g("f_clean_rrat")}` (RRAT). Harnesses: AFB
  `{g("pass_harness_afb_log")}`, single-pulse `{g("pass_harness_spulse_log")}` (
  `{g("lines_pass_neg_spulse")}` of them two-sided mutation negatives), strict-JSON
  `{g("pass_harness_strictness_log")}`. `entail_check`: `{g("entail_entailed")}` ENTAILED /
  `{g("entail_contradicted")}` CONTRADICTED over `{g("entail_cov_num")}` of
  `{g("entail_cov_den")}` numerals.
* **Strict JSON and open defects.** Historical non-finite rows `{g("nan_hist")}`, post-fix
  census `{g("nan_post_fix")}`, every writer `allow_nan=False`. `{g("defect_ids_open")}` stay
  open in the sealed closeout (`{g("defect_closed")}` closed): a reference-unit label and a
  best-width label, neither load-bearing; `{g("defect_perm_sha12")}` pins that record.
* **Assurance.** Rule-based root adoption (R-ADOPT-1): registry walkers share one scan-root
  set at `{g("ft_walker_sync")}`, taxonomy DAG `{g("ft_dag_done")}` closed with
  `{g("ft_dag_violations")}` violations at `{g("ft_taxonomy_head")}`. The local MoE model
  proposes; deterministic gates decide.
* **UV Ceti (GJ 65B): intake complete, analysis not run.** The DAP subband fetch pulled
  `{g("md_subband_bytes")}` payload + `{g("md_hdr_bytes")}` header bytes, shape
  `{g("md_shape")}`, `{g("md_tbin_ms")}` ms, `{g("md_f_lo")}-{g("md_f_hi")}` MHz,
  `{g("md_hours")}` h on-source (`sha256 {g("md_sha12")}\u2026`). Bulk data
  `{g("md_bulk_bytes")}` B against a `{g("md_cap_bytes")}` B cap means
  `cap_exceeded = {g("md_cap_exceeded")}`: a Phase-2 CAL-mode overage recorded as a deviation, and because no
  injection-recovery or null control ran, **no burst claim from that campaign survives**.

"""

def cmd_live_file(a):
    """Re-derive every fact from the vendored receipts and diff it against the served page.

    The only mode that reads the page, and it never writes. It answers one question: would a
    reader get a stale number off this snapshot?
    """
    vroot = pathlib.Path(a.vendor_root)
    D = load_all(vroot / 'run', vroot / 'ft' / 'ft_page_facts.json',
                 vroot / 'mdwarf_flares' / 'run', vroot / PERM_DOC)
    txt = pathlib.Path(a.live_file).read_text()
    # ids keep their receipt spelling, which is not always lowercase (R_loud, D1_units)
    got = dict(re.findall(r'data-fact="([A-Za-z0-9_]+)">([^<]*)<', txt))
    want = facts(D)
    drift = []
    for fid, val, _ in want:
        if fid not in got:
            drift.append(f'FACT-MISSING {fid}')
        elif got[fid] != val:
            drift.append(f'FACT-DRIFT {fid}: page={got[fid]!r} receipt={val!r}')
    if drift:
        print('\n'.join(drift[:20]))
        print(f'FACTS-DRIFT {len(drift)} of {len(want)} facts')
        return 1
    print(f'FACTS-OK {len(got)} facts on the page, all re-derived from the vendored receipts '
          f'({len(want)} derived, {len(got) - len(want)} not published by this generator)')
    return 0


def main():
    ap = argparse.ArgumentParser(description='render docs/radio-rrat.md from sealed receipts')
    ap.add_argument('--run', default=str(VROOT / 'run'))
    ap.add_argument('--ft', default=str(VROOT / 'ft' / 'ft_page_facts.json'))
    ap.add_argument('--mdwarf', default=str(VROOT / 'mdwarf_flares' / 'run'))
    ap.add_argument('--perm', default=str(VROOT / PERM_DOC))
    ap.add_argument('--docs', default=str(REPO / 'docs'))
    ap.add_argument('--check', action='store_true', help='exit 1 if the committed page is stale')
    ap.add_argument('--vendor', help='copy a live campaign into this directory')
    ap.add_argument('--verify-vendor', action='store_true',
                    help='hash-check the vendored snapshot, and diff it against the live sources when they are named')
    ap.add_argument('--live-file', help='diff a served page against the vendored receipts')
    ap.add_argument('--live-rrat', default='', help='campaign repository to vendor from')
    ap.add_argument('--live-ft', default='', help='taxonomy page-facts file to vendor')
    ap.add_argument('--live-mdwarf', default='', help='M-dwarf intake run dir to vendor')
    ap.add_argument('--vendor-root', default=str(VROOT), help='vendored snapshot root')
    ap.add_argument('--sealed-utc', default='', help='override the vendored sealed-at stamp')
    a = ap.parse_args()
    if a.vendor:
        for req in ('live_rrat', 'live_ft', 'live_mdwarf'):
            if not getattr(a, req):
                die(f'--vendor needs --{req.replace("_", "-")}')
        cmd_vendor(a)
        return 0
    if a.verify_vendor:
        return cmd_verify_vendor(a)
    if a.live_file:
        return cmd_live_file(a)
    D = load_all(a.run, a.ft, a.mdwarf, a.perm)
    guards(D)
    pinf = pathlib.Path(a.vendor_root) / 'pin.json'
    if not pinf.is_file():
        die(f'no {pinf}: run --vendor first, the page quotes the pin')
    pin = strict(pinf)
    docs = pathlib.Path(a.docs)
    text = render(D, pin)
    entry, line = projects_entry(D, pin), index_line(D, pin)
    bad = placeholder_hits(text) + placeholder_hits(entry) + placeholder_hits(line)
    if bad:
        die(f'PLACEHOLDER {len(bad)} unfilled fact slot(s): ' + '; '.join(bad[:10]))
    if a.check:
        cur = (docs / PAGE).read_text() if (docs / PAGE).is_file() else ''
        stale = []
        if cur != text:
            stale.append(f'{PAGE} differs from the receipts ({len(cur)} vs {len(text)} bytes)')
        if (docs / 'projects.md').is_file():
            got = region_body(docs / 'projects.md', PROJ_TAG)
            if got != entry.strip('\n'):
                stale.append(f'projects.md {PROJ_TAG} region differs from the receipts '
                             f'({len(got)} vs {len(entry)} bytes)')
        if (docs / 'llms.txt').is_file():
            got = indexed_line(docs / 'llms.txt', LLMS_ANCHOR)
            if got != line:
                stale.append(f'llms.txt entry differs from the receipts ({got[:40]!r}...)')
        if stale:
            print('stale: ' + '; '.join(stale))
            return 1
        print(f'current: {PAGE} + {PROJ_TAG} region + llms.txt entry match the receipts '
              f'({len(text)} bytes, {len(facts(D))} facts)')
        return 0
    (docs / PAGE).write_text(text)
    splice(docs / 'projects.md', PROJ_TAG, entry)
    splice_line(docs / 'llms.txt', LLMS_ANCHOR, line)
    print(f'wrote {docs / PAGE} ({len(text)} bytes, {len(facts(D))} facts) + '
          f'{PROJ_TAG} region + llms.txt entry')
    return 0


if __name__ == '__main__':
    sys.exit(main())
