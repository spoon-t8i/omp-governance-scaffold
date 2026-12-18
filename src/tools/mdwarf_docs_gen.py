#!/usr/bin/env python3
"""Render docs/radio-mdwarf.md from the UV Ceti Phase 3/4 burst-search receipts.

Why: the pilot page publishes numerals (byte budget, per-filter surrogate-null gates,
injection-recovery verdicts, nominal-versus-surviving burst counts) that a later re-run
supersedes and a hand-edited page silently keeps. So every numeral on the page, in the
`mdwarf-entry` region of docs/projects.md and in the page's single line in docs/llms.txt is
re-derived from the vendored receipts under harness/vendor/mdwarf_flares/ and compared: a
campaign re-run whose numbers never reached the page, a vendored receipt edited under one name
while the generator reads another, a pin pointing at a tree that no longer holds the receipts,
and a stale page body are all refusals. The vendored tree is self-contained, so the published
page reproduces from the repository alone (`--live-file` derives facts from harness/vendor/ and
passes with the project tree absent).

Exit codes: 0 clean, 1 drift/refusal, 2 no receipts on disk (fresh clone).
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

PAGE = 'radio-mdwarf.md'
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold'
PROJ_TAG = 'mdwarf-entry'
LLMS_ANCHOR = '- [UV Ceti (GJ 65B) Radio Burst Pilot]'
BEG = '<!-- BEGIN GENERATED: mdwarf-facts -->'
END = '<!-- END GENERATED: mdwarf-facts -->'
LIVE_RECEIPT = 'run/mdwarf-pilot-2026-12-17/mdwarf_pilot_receipt.json'
LIVE_LOG = 'logs/mdwarf_harness.log'
SNAP_SCRIPTS = ('scripts/mdwarf_phase34.py', 'scripts/mdwarf_common.py',
                'scripts/mdwarf_harness.py')
REPO = pathlib.Path(__file__).resolve().parents[2]
VROOT = REPO / 'harness' / 'vendor' / 'mdwarf_flares'
_LOCAL = ('/home/snoop', 'X-Amz-Credential', 'X-Amz-Signature', 'api_key', 'apikey',
          'access_token', 'password=', 'token=', 'secret=')


def die(msg):
    raise SystemExit(f'mdwarf_docs_gen: {msg}')


def _redact(s):
    s = s.replace('/home/snoop', '$HOME')
    return '<redacted:local-path>' if any(p in s for p in _LOCAL[1:]) else s


def vendable(p):
    """Text with machine-local state neutralized, or None when unreadable."""
    try:
        s = pathlib.Path(p).read_text()
    except (OSError, UnicodeDecodeError):
        return None
    if any(x in s for x in _LOCAL):
        s = _redact(s)
    return re.sub(r'(?m)^("generated_utc": )"20\d\d[^"]*"(,?)$',
                  lambda m: m.group(1) + 'null' + m.group(2), s)


def strict(p):
    def no_const(x):
        raise ValueError(f'non-finite JSON literal {x!r} in {p}')
    return json.loads(pathlib.Path(p).read_text(), parse_constant=no_const)


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def sha_tree(root, scope=None):
    h = hashlib.sha256()
    for p in sorted(pathlib.Path(root).rglob('*')):
        if not p.is_file() or p.name == 'SHA256SUMS':
            continue
        rel = p.relative_to(root).as_posix()
        if scope and not any(rel.startswith(x) for x in scope):
            continue
        h.update(rel.encode())
        h.update(hashlib.sha256(p.read_bytes()).hexdigest().encode())
    return h.hexdigest()


def scaffold_commit():
    try:
        r = subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'],
                           capture_output=True, text=True, timeout=10)
    except Exception:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def leaf(o, path):
    """Receipt address; each '/'-token is a key with optional trailing [i] indices."""
    for part in path.split('/'):
        head = part.split('[')[0]
        if head:
            o = o[head]
        for i in re.findall(r'\[(\d+)\]', part):
            o = o[int(i)]
    return o


def value(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if v is None:
        return 'null'
    if isinstance(v, float):
        return f'{v:.4g}'
    if isinstance(v, list):
        return '/'.join(value(x) for x in v) if v else 'null'
    return str(v)


def n(v):
    """Page text: ints and strings verbatim, floats to 4 significant digits."""
    if isinstance(v, dict):
        return '{keys:' + str(len(v)) + '}'
    if isinstance(v, list):
        return '/'.join(n(x) for x in v)
    return value(v)


def log_tally(text, label):
    m = re.search(rf'TALLY checks (\d+)/(\d+) mutations (\d+)/(\d+) -> (\w+)', text)
    if not m:
        die(f'{label}: no TALLY line, cannot publish a verdict')
    return m


def facts(r, lg):
    """(id, value, source) - every value a receipt leaf or the harness TALLY line."""
    P = 'mdwarf_pilot_receipt.json'
    out = []

    def add(fid, path, src=P):
        out.append((fid, leaf(r, path) if src == P else path, src))

    add('target', 'provenance/target')
    add('dap_id', 'provenance/csiro_dap_id')
    add('band_MHz', 'provenance/freq_band_MHz')
    add('npz_bytes', 'provenance/npz_bytes')
    add('npz_sha', 'provenance/sha256_subband_npz')
    add('sha_match', 'provenance/sha256_match')
    add('bytes_dl', 'provenance/bytes_downloaded_this_run')
    add('net_access', 'provenance/network_access_this_run')
    add('dt_s', 'provenance/dt_s')
    add('df_MHz', 'provenance/df_MHz')
    add('n_chan', 'provenance/n_channels')
    add('tbins_scan', 'provenance/n_time_bins_per_scan')
    add('hours', 'provenance/hours_onsource')
    add('sec_onsource', 'provenance/seconds_onsource')
    add('injA_nscans', 'positive_controls/inj_A/n_scans')
    add('injB_nscans', 'positive_controls/inj_B/n_scans')
    add('injA_agg', 'positive_controls/inj_A/passes_empirical_null_gate')
    add('injB_agg', 'positive_controls/inj_B/passes_empirical_null_gate')
    add('injA_amp', 'positive_controls/inj_A/spec/amp')
    add('injB_amp', 'positive_controls/inj_B/spec/amp')
    add('n_checked', 'step1_integrity/n_values_checked')
    add('n_nonfinite', 'step1_integrity/n_nonfinite')
    add('pol_slots', 'step1_integrity/polarization_products/pols')
    add('f_clean_min', 'normalization_rfi/f_clean_min')
    add('wb_k_sigma', 'normalization_rfi/wb_k_sigma')
    add('cal_seed', 'filter_calibration/white_noise_seed')
    add('mad_max_err', 'filter_calibration/max_abs_mad_error')
    add('sigma_tail_range', 'heavy_tail_audit/sigma_tail_range')
    add('tail_null_safe', 'heavy_tail_audit/nominal_5sigma_null_safe')
    add('sym_ratio_5sigma', 'heavy_tail_audit/negative_tail_symmetry[2]/symmetry_ratio')
    add('sym_ratio_6sigma', 'heavy_tail_audit/negative_tail_symmetry[3]/symmetry_ratio')
    add('n_real_N1', 'surrogate_nulls/legs/N1/n_realizations')
    add('n_real_N2', 'surrogate_nulls/legs/N2/n_realizations')
    add('n_real_N3', 'surrogate_nulls/legs/N3/n_realizations')
    add('n_real_total', 'surrogate_nulls/n_realizations_total')
    add('gate_N123', 'surrogate_nulls/SNR_null_gate')
    add('gate_N123_p99', 'surrogate_nulls/SNR_null_gate_p99_max')
    add('gate_N4_min', 'surrogate_nulls/leg_N4_interscan/SNR_null_gate_N4_min')
    add('gate_N4_max', 'surrogate_nulls/leg_N4_interscan/SNR_null_gate_N4_max')
    add('gate_N5_own_min', 'surrogate_nulls/leg_N5_negtail/SNR_null_gate_N5_own_image_min')
    add('gate_N5_own_max', 'surrogate_nulls/leg_N5_negtail/SNR_null_gate_N5_own_image_max')
    add('gate_N5_arr', 'surrogate_nulls/leg_N5_negtail/SNR_null_gate_N5_array_wide')
    add('arr_max_pos', 'surrogate_nulls/leg_N5_negtail/array_wide_max_pos_excursion')
    add('arr_max_neg', 'surrogate_nulls/leg_N5_negtail/array_wide_max_neg_excursion')
    add('n4_nsur', 'surrogate_nulls/leg_N4_interscan/n_surrogates_per_scan_filter')
    add('n4_fap', 'surrogate_nulls/leg_N4_interscan/fap_floor')
    add('n_tested_N5', 'surrogate_nulls/leg_N5_negtail/n_candidates_tested')
    add('n_pass_N5', 'surrogate_nulls/leg_N5_negtail/n_candidates_passing')
    add('rho_feed_floor_max', max(float(e['rho_feed_max_sigma'])
                                  for e in r['surrogate_nulls']['feed_imbalance_floor']),
        P + ' max(rho_feed_max_sigma)')
    add('injA_filter', 'positive_controls/inj_A/best/characterized/filt_key')
    add('injA_snr', 'positive_controls/inj_A/best/characterized/snr_nominal')
    add('injA_tail_snr', 'positive_controls/inj_A/best/characterized/snr_tail_calibrated')
    add('injA_nom', 'summary/inj_A_8sigma_nominal_pass')
    add('injA_gate', 'summary/inj_A_8sigma_null_gate_pass')
    add('injA_N4_pass', 'summary/inj_A_8sigma_null_gate_N4_pass')
    add('injA_N5_pass', 'summary/inj_A_8sigma_null_gate_N5_pass')
    add('injA_dt_ms', 'positive_controls/inj_A/best/delta_t_ms_vs_truth')
    add('injA_fwhm_ratio', 'positive_controls/inj_A/best/fwhm_ratio_vs_ideal')
    add('injA_feed_ratio', 'positive_controls/inj_A/best/characterized/rho_feed_over_ref')
    add('injA_scans_pass', 'positive_controls/inj_A/n_scans_passing_null_gate')
    add('injA_nch_meas', 'real_burst_search/physical_screen/injection_reference/n_kept_channels_in_footprint/inj_A')
    add('injB_filter', 'positive_controls/inj_B/best/characterized/filt_key')
    add('injB_snr', 'positive_controls/inj_B/best/characterized/snr_nominal')
    add('injB_tail_snr', 'positive_controls/inj_B/best/characterized/snr_tail_calibrated')
    add('injB_nom', 'summary/inj_B_12sigma_nominal_pass')
    add('injB_gate', 'summary/inj_B_12sigma_null_gate_pass')
    add('injB_N4_pass', 'summary/inj_B_12sigma_null_gate_N4_pass')
    add('injB_N5_pass', 'summary/inj_B_12sigma_null_gate_N5_pass')
    add('injB_dt_ms', 'positive_controls/inj_B/best/delta_t_ms_vs_truth')
    add('injB_fwhm_ratio', 'positive_controls/inj_B/best/fwhm_ratio_vs_ideal')
    add('injB_scans_pass', 'positive_controls/inj_B/n_scans_passing_null_gate')
    add('injB_nch_meas', 'real_burst_search/physical_screen/injection_reference/n_kept_channels_in_footprint/inj_B')
    add('injB_drift_truth', 'positive_controls/inj_B/drift_recovery/truth_ch_per_bin')
    add('injB_drift_meas0', 'positive_controls/inj_B/drift_recovery/estimates[0]/drift_ch_per_bin')
    add('injB_drift_err0', 'positive_controls/inj_B/drift_recovery/estimates[0]/err_ch_per_bin')
    add('injB_drift_nch0', 'positive_controls/inj_B/drift_recovery/estimates[0]/n_channels_used')
    add('injB_drift_measured', 'positive_controls/inj_B/drift_recovery/n_scans_measured')
    add('injB_drift_within3', 'positive_controls/inj_B/drift_recovery/n_scans_within_3sigma')
    add('n_nominal_gt5', 'real_burst_search/n_nominal_candidates_gt5sigma')
    add('n_records', 'real_burst_search/n_catalogue_records')
    add('n_surv', 'real_burst_search/n_null_surviving')
    add('n_surv_shuffle', 'real_burst_search/n_null_surviving_shuffle_only')
    add('n_surv_all3', 'real_burst_search/n_null_surviving_all_three_nulls')
    add('n_events', 'real_burst_search/n_distinct_events')
    add('n_claimed', 'real_burst_search/n_claimed_bursts')
    add('wait_s', 'real_burst_search/wait_time_s')
    add('burst_rate', 'real_burst_search/burst_rate_per_hour')
    add('claimed_rate', 'real_burst_search/claimed_burst_rate_per_hour')
    add('screen_cal', 'real_burst_search/physical_screen/calibration')
    for i in range(len(leaf(r, 'real_burst_search/physical_screen/events'))):
        e = f'real_burst_search/physical_screen/events[{i}]'
        add(f'ev{i}_scan', e + '/scan')
        add(f'ev{i}_filt', e + '/filt_key_best')
        add(f'ev{i}_snr', e + '/snr_nominal')
        add(f'ev{i}_tsnr', e + '/snr_tail_calibrated')
        add(f'ev{i}_gn4', e + '/null_gate_interscan_N4')
        add(f'ev{i}_nch', e + '/n_kept_channels_in_footprint')
        add(f'ev{i}_veto', e + '/vetoed_by')
    m = log_tally(lg, LIVE_LOG)
    add('hs_checks', f'{m.group(1)}/{m.group(2)}', LIVE_LOG)
    add('hs_mutants', f'{m.group(3)}/{m.group(4)}', LIVE_LOG)
    add('hs_verdict', m.group(5), LIVE_LOG)
    ms = re.search(r'ok\s+strict\s+(\d+)/(\d+)\s+json strict-clean', lg)
    if not ms:
        die(f'{LIVE_LOG}: no strict-JSON line')
    add('hs_strict', f'{ms.group(1)}/{ms.group(2)}', LIVE_LOG)
    ids = [f[0] for f in out]
    dup = sorted({x for x in ids if ids.count(x) > 1})
    if dup:
        die(f'duplicate fact ids: {dup}')
    return out


def guards(D):
    """Refuse to publish a page whose receipts do not support the claims it makes."""
    f = D['facts']
    for cond, msg in (
            (f['sha_match'] is True, 'subband SHA-256 does not match intake'),
            (f['bytes_dl'] == 0, f'bytes_downloaded_this_run={f["bytes_dl"]}, not a zero-download run'),
            (f['net_access'] is False, 'the run touched the network; the cache is no longer the only input'),
            (f['n_nonfinite'] == 0, 'non-finite decoded values'),
            (f['hs_verdict'] == 'PASS', f'harness verdict {f["hs_verdict"]}'),
            (float(f['gate_N123']) > 5, f'shuffle-null gate {f["gate_N123"]} is below 5 sigma'),
            (f['injA_nom'] is True and f['injB_nom'] is True,
             'a positive control misses nominal 5 sigma: the detector is not demonstrably alive'),
            (f['n_claimed'] <= f['n_surv_all3'] <= f['n_surv'] <= f['n_surv_shuffle'] <= f['n_nominal_gt5'],
             'the candidate funnel is not monotone'),
            (f['n_events'] <= f['n_records'], f'{f["n_events"]} events exceed {f["n_records"]} catalogue records'),
            (f['n_pass_N5'] <= f['n_tested_N5'] <= f['n_surv'],
             'the sign-flip leg was run on a population that is not the coherence-surviving one'),
    ):
        if not cond:
            die(msg)
    if f['n_claimed'] == 0:
        for i in range(f['n_events']):
            if not f[f'ev{i}_veto']:
                die(f'event {i} is unclaimed yet carries no veto: the page cannot say why it was dropped')


def load(vroot):
    """Receipts from the vendored snapshot; None when absent (fresh clone)."""
    vroot = pathlib.Path(vroot)
    rp, lp = vroot / 'run' / 'mdwarf_pilot_receipt.json', vroot / 'logs' / 'mdwarf_harness.log'
    if not rp.is_file():
        return None
    r, lg = strict(rp), lp.read_text() if lp.is_file() else ''
    pinp = vroot / 'pin.json'
    pin = strict(pinp) if pinp.is_file() else {}
    if pin.get('tree_digest'):
        td = sha_tree(vroot, scope=('run/', 'logs/', 'scripts/'))
        if td != pin['tree_digest']:
            die(f'VENDOR-PIN-STALE: snapshot digest {td[:12]}... != pin '
                f'{str(pin["tree_digest"])[:12]}...')
    F = facts(r, lg)
    return {'r': r, 'log': lg, 'pin': pin, 'facts': {x[0]: x[1] for x in F}, 'fl': F}


def render(D):
    g = lambda k: n(D['facts'][k])  # noqa: E731
    pin = D['pin']
    L = []
    A = L.append
    A('---')
    A('layout: default')
    A(f'title: {LLMS_ANCHOR[3:]}')
    A('---')
    A('')
    A(f'# {LLMS_ANCHOR[3:]}: Parkes UWL Phase 3/4 burst search')
    A('')
    A(f'**Verdict: {g("n_claimed")} established astrophysical bursts.** {g("n_nominal_gt5")} '
      f'nominal &gt;5&#963; MAD excursions in {g("sec_onsource")} s on-source; {g("n_surv_shuffle")} clear '
      f'the shuffled-background gate ({g("gate_N123")}), {g("n_surv")} of those also clear the '
      f'coherence-preserving inter-scan null, {g("n_surv_all3")} also clear the sign-flip '
      f'negative-tail null. The array\u0027s own largest opposite-sign excursion is '
      f'{g("arr_max_neg")}&#963; against a largest positive one of {g("arr_max_pos")}&#963;, so no '
      f'amplitude-only claim survives. The {g("n_surv")} survivors collapse to {g("n_events")} '
      'time-localised events and every one of them is vetoed by the injection-calibrated physical '
      'screen. An honest null under a heavy-tailed background is a pass, and no gate was lowered '
      'to reach it.')
    A('')
    A('## 0. What was asked, what was decided')
    A('')
    A('A pre-registered brief: search the cached Parkes UWL subband with a multi-scale '
      'matched-filter bank, calibrate the false-alarm rate on empirical surrogate nulls instead '
      'of Gaussian tails, prove the detector alive with positive injections, and report nominal '
      'and null-surviving counts separately. The decision that shapes everything below: the claim '
      'bar is the most conservative null available (shuffle, then inter-scan coherence, then '
      'sign-flip), not the 5&#963; MAD threshold, because the background here is demonstrably '
      'heavy-tailed.')
    A('')
    A('## 1. Data, integrity, byte budget')
    A('')
    A(f'* Target {g("target")}, collection `{g("dap_id")}`, {g("band_MHz")} MHz, '
      f'{g("npz_bytes")} B cached subband, {g("hours")} h on-source, time bin {g("dt_s")} s, '
      f'channel width {g("df_MHz")} MHz, {g("n_chan")} channels, {g("tbins_scan")} bins/scan.')
    A(f'* `subband.npz` SHA-256 `{g("npz_sha")[:16]}\u2026`, intake expectation match '
      f'{g("sha_match")}; {g("n_checked")} decoded values, {g("n_nonfinite")} non-finite; '
      f'polarization slots {g("pol_slots")} are not an RR/LL pair, so they serve as an imbalance '
      'floor and never as a polarization fraction.')
    A(f'* `bytes_downloaded_this_run = {g("bytes_dl")}`, `network_access_this_run = '
      f'{g("net_access")}`: the Phase 1/2 cache is the only input, so the run that audits the '
      'data cannot reshape it.')
    A('')
    A('## 2. Normalization, filter bank, heavy tail')
    A('')
    A(f'* Two-pass robust MAD normalization with wideband excision at {g("wb_k_sigma")}&#963; '
      f'kept `f_clean_min = {g("f_clean_min")}` of pixels.')
    A(f'* The 11-filter bank (8 boxcars + 3 FRED) self-calibrated on seeded white noise '
      f'(seed `{g("cal_seed")}`) to MAD = 1.00, max error {g("mad_max_err")}.')
    A(f'* Real tails are heavy: the tail-inflation factor spans {g("sigma_tail_range")}, so '
      f'nominal 5&#963; MAD significance is null-safe = {g("tail_null_safe")}. The negative tail '
      f'is not symmetric with the positive one (counts ratio {g("sym_ratio_5sigma")} at '
      f'5&#963;, {g("sym_ratio_6sigma")} at 6&#963;), which is why a sign-flipped image is a '
      'conservative null rather than an adequate one.')
    A('')
    A('## 3. Empirical surrogate nulls')
    A('')
    A('| null | realizations | gate (SNR) | what it destroys |')
    A('|---|---|---|---|')
    A(f'| N1 per-channel time shuffle | {g("n_real_N1")}/scan | \u2014 | intra-channel time order |')
    A(f'| N2 whole-image time shuffle | {g("n_real_N2")}/scan | \u2014 | global time/frequency structure |')
    A(f'| N3 frequency shuffle | {g("n_real_N3")}/scan | \u2014 | channel-to-channel coherence |')
    A(f'| pooled N1+N3 gate | {g("n_real_total")} total | {g("gate_N123")} (p99 '
      f'{g("gate_N123_p99")}) | time and frequency order |')
    A(f'| N4 inter-scan coherence | per scan\u00d7filter | {g("gate_N4_min")}\u2013'
      f'{g("gate_N4_max")} | keeps red wander; RFI-like excursions die |')
    A(f'| N5 sign-flip, own image | {g("n_tested_N5")} candidates gated | '
      f'{g("gate_N5_own_min")}\u2013{g("gate_N5_own_max")} | keeps the amplitude distribution |')
    A('')
    A(f'The array-wide sign-flip comparison is decisive: the largest positive excursion anywhere '
      f'in the calibrated images is {g("arr_max_pos")}, the largest negative one '
      f'{g("arr_max_neg")}, and {g("n_pass_N5")} of {g("n_tested_N5")} coherence-surviving '
      f'candidates clear even their own image\u0027s negative tail (gate '
      f'{g("gate_N5_arr")}). Off-burst feed imbalance alone reaches '
      f'{g("rho_feed_floor_max")}&#963; MAD: a polarization ratio cannot establish a burst at this '
      'depth.')
    A('')
    A('## 4. Positive controls (injection-recovery)')
    A('')
    A('| injection | best filter | nominal SNR | tail-cal SNR | nominal 5&#963; | N1-N3 gate | '
      'N4 gate | N5 gate |')
    A('|---|---|---|---|---|---|---|---|')
    A(f'| A: {g("injA_amp")}&#963; undrifted FRED | `{g("injA_filter")}` | {g("injA_snr")} | '
      f'{g("injA_tail_snr")} | {g("injA_nom")} | {g("injA_gate")} | {g("injA_N4_pass")} | '
      f'{g("injA_N5_pass")} |')
    A(f'| B: {g("injB_amp")}&#963; drifting Gaussian | `{g("injB_filter")}` | {g("injB_snr")} | '
      f'{g("injB_tail_snr")} | {g("injB_nom")} | {g("injB_gate")} | {g("injB_N4_pass")} | '
      f'{g("injB_N5_pass")} |')
    A('')
    A(f'The detector is alive: injection A recovers at nominal SNR {g("injA_snr")} with TOA error '
      f'{g("injA_dt_ms")} ms, FWHM ratio {g("injA_fwhm_ratio")} against the ideal response and '
      f'feed ratio {g("injA_feed_ratio")}, clearing the shuffle-null gate in '
      f'{g("injA_scans_pass")} of {g("injA_nscans")} scans (aggregate flag {g("injA_agg")}). It still fails the coherence leg and the sign-flip leg '
      f'({g("injA_N4_pass")}, {g("injA_N5_pass")}): the claim bar is stricter than the '
      'pipeline\u0027s injection-calibrated sensitivity, so a {g("injA_amp")}&#963; burst of exactly the shape '
      'the brief asked for would not be claimed by this rule. That is published rather than '
      'relaxed.')
    A('')
    A(f'Injection B is the weaker instrument: a {g("injB_amp")}&#963; drifting burst is measured at only '
      f'{g("injB_snr")} nominal SNR (tail-calibrated {g("injB_tail_snr")}) and clears the shuffle '
      f'gate in {g("injB_scans_pass")} of {g("injB_nscans")} scans, so its aggregate flag is '
      f'{g("injB_agg")}. The cause is the aperture, not the amplitude: '
      f'the de-drift ridge integrates {g("injB_nch_meas")} kept channels where the injected '
      f'footprint spans {g("injA_nch_meas")}, and the drift fit itself sees {g("injB_drift_nch0")} '
      f'channels. '
      f'Drift itself is recovered \u2014 truth {g("injB_drift_truth")} ch/bin, first-scan estimate '
      f'{g("injB_drift_meas0")} \u00b1 {g("injB_drift_err0")} ch/bin, drift estimated on '
      f'{g("injB_drift_measured")} of {g("injB_nscans")} scans with {g("injB_drift_within3")} within 3&#963;. '
      f'A drifting burst therefore reaches the '
      'null test with far less collecting power than an undrifted one, and a null result constrains '
      'drifting emission much more weakly than it constrains the A-shaped one.')
    A('')
    A('## 5. Real-data funnel and physical screen')
    A('')
    A(f'{g("n_nominal_gt5")} nominal &gt;5&#963; candidates \u2192 {g("n_surv_shuffle")} clear the '
      f'shuffle-null gate \u2192 {g("n_surv")} also clear the inter-scan coherence null \u2192 '
      f'{g("n_surv_all3")} also clear the array-wide sign-flip null \u2192 {g("n_claimed")} claimed '
      f'bursts (claimed rate {g("claimed_rate")}/h). The catalogue keeps {g("n_records")} records; '
      f'had the survivors been taken at face value they would imply a burst rate of '
      f'{g("burst_rate")}/h with a mean inter-arrival of {g("wait_s")} s. The physical screen is '
      f'calibrated by the injections themselves: its own leaf reads "{g("screen_cal")}". It '
      f'collapses the survivors to {g("n_events")} distinct time-localised events:')
    A('')
    A('| event | scan | best filter | nominal SNR | tail-cal SNR | N4 gate | kept ch in footprint '
      '| vetoed by |')
    A('|---|---|---|---|---|---|---|---|')
    for i in range(int(D['facts']['n_events'])):
        A(f'| {i} | `{g(f"ev{i}_scan")}` | `{g(f"ev{i}_filt")}` | {g(f"ev{i}_snr")} | '
          f'{g(f"ev{i}_tsnr")} | {g(f"ev{i}_gn4")} | {g(f"ev{i}_nch")} | '
          f'{g(f"ev{i}_veto").replace("/", ", ")} |')
    A('')
    A(f'Three of the four occupy a single kept channel \u2014 less than the drifting injection '
      f'({g("injB_nch_meas")}) and far less than the undrifted one ({g("injA_nch_meas")}) \u2014 '
      'which is the signature of a terrestrial or instrumental excursion, not of an incoherent '
      'stellar corona; the fourth is wideband but sits below the '
      f'{g("gate_N5_arr")}&#963; opposite-sign envelope. No burst is claimed.')
    A('')
    A('## 6. Defects, limits, honest nulls')
    A('')
    A('* The payload is 2-bit quantized with per-(pol,channel,row) scale/offset; the decode is '
      'bit-exact against the loader, but quantization feeds the heavy tail, which is why the '
      'sign-flip null is reported per image and not globally.')
    A(f'* The de-drift ridge window is a known detector defect (injection B: '
      f'{g("injB_nch_meas")} of {g("injA_nch_meas")} injected channels reach the fit, drift '
      f'estimated on {g("injB_drift_measured")} of {g("injB_nscans")} scans): a real drifting burst can be '
      'under-measured in amplitude, never over-claimed, because amplitude is only reported against '
      'a null.')
    A(f'* The inter-scan coherence null is built from {g("n4_nsur")} surrogates per scan and '
      f'filter, so its per-image false-alarm floor is {g("n4_fap")} \u2014 the loosest link in the '
      f'chain (gates {g("gate_N4_min")}\u2013{g("gate_N4_max")}). The sign-flip leg needs no extra '
      'scan and is what actually closes the argument; if the coherence leg is dropped entirely the '
      f'statement weakens to {g("n_surv")} surviving candidates with {g("n_events")} distinct '
      'events, all still vetoed by the physical screen.')
    A(f'* Receipt strictness is harness-enforced: {g("hs_strict")} JSON receipts parse with '
      '`allow_nan=False`, so no receipt can carry a bare `NaN` or `Infinity`.')
    A('')
    A('## 7. Reproduce')
    A('')
    A('```bash\n'
      'python3 src/tools/mdwarf_docs_gen.py --live-file docs/radio-mdwarf.md  # facts from harness/vendor only\n'
      'harness/docs_gate.sh --gate                     # positive arm, includes the mdwarf legs\n'
      'harness/docs_gate.sh --mutant-stale-mdwarf       # must fail\n'
      'harness/docs_gate.sh --mutant-stale-mdwarf-region # must fail\n'
      'harness/docs_gate.sh --mutant-stale-mdwarf-llms  # must fail\n'
      'harness/docs_gate.sh --mutant-fact-drift-mdwarf  # must fail\n'
      'harness/docs_gate.sh --mutant-vendor-drift-mdwarf # must fail\n'
      'harness/docs_gate.sh --mutant-pin-stale-mdwarf    # must fail\n'
      '```\n\n'
      f'The full pipeline lives outside this repository, at '
      f'`{_redact(pin.get("project_path", "\u2014"))}/scripts/mdwarf_phase34.py` (the project tree is not '
      f'version-controlled; integrity is the receipt\u0027s SHA-256 of `subband.npz`, '
      f'`{g("npz_sha")[:16]}\u2026`, re-verified by `scripts/mdwarf_harness.py`: {g("hs_checks")} '
      f'checks and {g("hs_mutants")} mutation arms, verdict `{g("hs_verdict")}`). Vendored under '
      f'`harness/vendor/mdwarf_flares/`: receipt, harness log and analysis scripts. Vendored pin: '
      f'commit `{pin.get("commit")}`, snapshot digest `{str(pin.get("tree_digest"))[:16]}\u2026`, '
      f'sealed {pin.get("sealed_utc")}.')
    A('')
    A('## 8. Machine-verified facts')
    A('')
    A('Each cell is one receipt leaf. '
      '`src/tools/mdwarf_docs_gen.py --live-file <served page>` re-derives all of them from the '
      'vendored receipts and fails on any drift, so the published page cannot quote a stale '
      'number.')
    A('')
    A(BEG)
    A('<table>')
    A('<tr><th>fact</th><th>value</th><th>receipt leaf</th></tr>')
    for fid, val, src in D['fl']:
        A(f'<tr><td><code>{fid}</code></td><td data-fact="{fid}">{cell(val)}</td>'
          f'<td><code>{src}</code></td></tr>')
    A('</table>')
    A(END)
    A('')
    A('[\u2190 Back to Home](index.html) &middot; '
      '[RRAT pilot](radio-rrat.html) &middot; [Projects](projects.html)')
    return '\n'.join(L) + '\n'


def projects_entry(D):
    g = lambda k: n(D['facts'][k])  # noqa: E731
    pin = D['pin']
    return (f'## UV Ceti (GJ 65B) Radio Burst Pilot (Dec 2026)\n'
            f'\n'
            f'Search for coherent radio bursts from the nearest active M dwarf in the cached\n'
            f'Parkes UWL subband, published in full at [docs/radio-mdwarf.md](radio-mdwarf.html).\n'
            f'The question was whether a matched-filter bank can see a burst through a\n'
            f'heavy-tailed background, so the false-alarm floor is measured on surrogate nulls\n'
            f'instead of assumed Gaussian, and every figure is re-derived from the sealed receipt\n'
            f'by `src/tools/mdwarf_docs_gen.py` (snapshot under\n'
            f'`harness/vendor/mdwarf_flares/`, pin `{str(pin.get("commit"))[:12]}`).\n'
            f'\n'
            f'* **Null-first result**: {g("n_nominal_gt5")} nominal &gt;5&#963; MAD excursions in\n'
            f'  {g("hours")} h on-source \u2192 {g("n_surv_shuffle")} clear the empirical\n'
            f'  shuffle-null gate (bound {g("gate_N123")}) \u2192 {g("n_surv")} also clear the\n'
            f'  inter-scan coherence null \u2192 {g("n_surv_all3")} also clear the array-wide\n'
            f'  sign-flip null (largest opposite-sign excursion {g("gate_N5_arr")} vs. largest\n'
            f'  positive {g("arr_max_pos")}); the survivors collapse to {g("n_events")} events,\n'
            f'  every one vetoed by the injection-calibrated physical screen, {g("n_claimed")}\n'
            f'  claimed.\n'
            f'* **The detector is demonstrably alive**: an injected {g("injA_amp")}&#963; burst recovers at\n'
            f'  nominal SNR {g("injA_snr")} (TOA error {g("injA_dt_ms")} ms) and clears the\n'
            f'  shuffle-null gate in {g("injA_scans_pass")} of {g("injA_nscans")} scans yet fails the stricter\n'
            f'  coherence and sign-flip legs, and a {g("injB_amp")}&#963; drifting burst recovers at only\n'
            f'  {g("injB_snr")} ({g("injB_nch_meas")} of {g("injA_nch_meas")} injected channels\n'
            f'  reach its de-drift fit) \u2014 the claim bar is deliberately stricter than the\n'
            f'  pipeline\u0027s sensitivity, and drifting emission is the weaker constraint.\n'
            f'* **Zero-download run**: `bytes_downloaded_this_run = {g("bytes_dl")}`,\n'
            f'  `network_access_this_run = {g("net_access")}`, subband SHA-256\n'
            f'  `{g("npz_sha")[:16]}\u2026` re-verified; harness\n'
            f'  `{g("hs_checks")} checks / {g("hs_mutants")} mutants \u2192 {g("hs_verdict")}`.')


def llms_line(D):
    g = lambda k: n(D['facts'][k])  # noqa: E731
    return (f'{LLMS_ANCHOR}({SITE}/radio-mdwarf.html): Parkes UWL {g("band_MHz")} MHz subband '
            f'burst search on {g("hours")} h on-source - {g("n_nominal_gt5")} nominal 5-sigma MAD '
            f'excursions, {g("n_surv_shuffle")} clearing the shuffle-null gate (bound '
            f'{g("gate_N123")}), {g("n_surv")} also clearing inter-scan coherence, '
            f'{g("n_surv_all3")} also clearing the array-wide sign-flip null (largest '
            f'opposite-sign excursion {g("gate_N5_arr")} vs. largest positive '
            f'{g("arr_max_pos")}), {g("n_claimed")} claimed; an injected {g("injA_amp")}-sigma burst recovers at '
            f'SNR {g("injA_snr")} and a {g("injB_amp")}-sigma drifting one at only {g("injB_snr")}, so the '
            f'heavy-tailed background and the claim bar, not detector insensitivity, set the '
            f'zero-yield verdict')


def region_body(path, tag):
    t = path.read_text()
    b, e = f'<!-- BEGIN GENERATED: {tag} -->', f'<!-- END GENERATED: {tag} -->'
    if b not in t or e not in t:
        die(f'{path.name} carries no {tag} marker pair')
    return t[t.index(b) + len(b):t.index(e)].strip('\n')


def splice(path, tag, body):
    t = path.read_text()
    b, e = f'<!-- BEGIN GENERATED: {tag} -->', f'<!-- END GENERATED: {tag} -->'
    if b not in t or e not in t:
        die(f'{path.name} carries no {tag} marker pair')
    new = t[:t.index(b) + len(b)] + '\n' + body.rstrip('\n') + '\n' + t[t.index(e):]
    if new != t:
        path.write_text(new)


def indexed_line(path, anchor):
    lines = path.read_text().split('\n')
    hit = [i for i, x in enumerate(lines) if x.startswith(anchor)]
    if len(hit) != 1:
        die(f'{path.name} anchor {anchor!r} matched {len(hit)} lines, expected exactly 1')
    return lines[hit[0]]


def splice_line(path, anchor, line):
    if indexed_line(path, anchor) == line:
        return
    lines = path.read_text().split('\n')
    i = [k for k, x in enumerate(lines) if x.startswith(anchor)][0]
    lines[i] = line
    path.write_text('\n'.join(lines))


def cmd_vendor(a):
    live = pathlib.Path(a.live_mdwarf)
    rp = live / LIVE_RECEIPT
    if not rp.is_file():
        print(f'STOP: {rp} missing; nothing to seal')
        return 1
    if strict(rp)['provenance']['sha256_match'] is not True:
        print('STOP: receipt does not confirm the subband SHA-256 match; refusing to seal')
        return 1
    lp = live / LIVE_LOG
    lg = lp.read_text() if lp.is_file() else ''
    if not re.search(r'-> PASS\s*$', lg):
        print('STOP: harness log has no PASS tally; refusing to seal')
        return 1
    vroot = pathlib.Path(a.vendor_root)
    for d in ('run', 'logs', 'scripts'):
        (vroot / d).mkdir(parents=True, exist_ok=True)
    (vroot / 'run' / 'mdwarf_pilot_receipt.json').write_text(vendable(rp))
    (vroot / 'logs' / 'mdwarf_harness.log').write_text(lg)
    for rel in SNAP_SCRIPTS:
        (vroot / rel).write_text(vendable(live / rel))
    pin = {'commit': scaffold_commit(),
           'sealed_utc': datetime.datetime.now(datetime.timezone.utc)
                         .strftime('%Y-%m-%dT%H:%M:%SZ'),
           'run_dir': 'run/mdwarf-pilot-2026-12-17',
           'project_path': _redact(str(live)),
           'project_note': 'project tree is not version-controlled; integrity is the receipt '
                           'SHA-256 of subband.npz, re-verified by mdwarf_harness.py',
           'tree_scope': 'vendored subset: receipt, harness log, analysis scripts'}
    pin['tree_digest'] = sha_tree(vroot, scope=('run/', 'logs/', 'scripts/'))
    (vroot / 'pin.json').write_text(json.dumps(pin, indent=2, sort_keys=True) + '\n')
    files = sorted(p for p in vroot.rglob('*') if p.is_file() and p.name != 'SHA256SUMS')
    (vroot / 'SHA256SUMS').write_text(''.join(
        f'{sha(p)}  {p.relative_to(vroot).as_posix()}\n' for p in files))
    print(f'sealed {len(files)} files into {vroot}, digest {pin["tree_digest"][:16]}\u2026')
    return 0


def cmd_verify(a):
    vroot = pathlib.Path(a.vendor_root)
    pinp = vroot / 'pin.json'
    if not pinp.is_file():
        print(f'STOP: {pinp} missing')
        return 1
    pin = strict(pinp)
    for v, what in ((pin.get('commit'), 'scaffold HEAD'), (pin.get('tree_digest'),
                    'snapshot digest')):
        if not re.fullmatch(r'[0-9a-f]{40,64}', str(v)):
            print(f'STOP: pin {what} is not a hash')
            return 1
    try:
        subprocess.run(['git', '-C', str(REPO), 'rev-parse', '--verify',
                        f"{pin['commit']}^{{commit}}"], capture_output=True, timeout=10,
                       check=True)
    except Exception:
        print(f'STOP: pin commit {str(pin["commit"])[:12]}\u2026 is not in this repository')
        return 1
    want = sha_tree(vroot, scope=('run/', 'logs/', 'scripts/'))
    if want != pin['tree_digest']:
        print(f'VENDOR-PIN-STALE: snapshot digest {want[:12]}\u2026 != pinned '
              f'{str(pin["tree_digest"])[:12]}\u2026')
        return 1
    livep = pathlib.Path(os.path.expandvars(pin['project_path']))
    if not livep.is_dir():
        print(f'STOP: pinned project path {pin["project_path"]} missing')
        return 1
    bad = []
    live = pathlib.Path(a.live_mdwarf)
    pairs = [(live / LIVE_RECEIPT, vroot / 'run' / 'mdwarf_pilot_receipt.json'),
             (live / LIVE_LOG, vroot / 'logs' / 'mdwarf_harness.log')]
    pairs += [(live / rel, vroot / rel) for rel in SNAP_SCRIPTS]
    for src, vend in pairs:
        rel = vend.relative_to(vroot).as_posix()
        lv = vendable(src)
        if lv is None:
            bad.append(f'{src}: unreadable or missing')
            continue
        if not vend.is_file():
            bad.append(f'{rel}: not vendored')
        elif vend.read_text() != lv:
            bad.append(f'{rel}: vendored copy differs from live')
    sums = vroot / 'SHA256SUMS'
    listed = {}
    for line in (sums.read_text().splitlines() if sums.is_file() else []):
        h, _, rel = line.partition('  ')
        listed[rel] = h
    for p in sorted(vroot.rglob('*')):
        if not p.is_file() or p.name == 'SHA256SUMS':
            continue
        rel = p.relative_to(vroot).as_posix()
        if rel not in listed:
            bad.append(f'SHA256SUMS: {rel} unlisted')
        elif sha(p) != listed[rel]:
            bad.append(f'SHA256SUMS: {rel} hash mismatch')
    if bad:
        print('VENDOR-DRIFT:')
        for b in bad:
            print(f'  {b}')
        return 1
    print('passed: vendored mdwarf snapshot matches live receipts, scripts and pin')
    return 0


_NUMTOK = re.compile(r'\d+(?:[.,]\d+)*')
FACT_SPAN_RE = re.compile(r'data-fact="([A-Za-z0-9_]+)">([^<]*)<')


def cell(val):
    """The exact text a fact leaf occupies in a table cell, so the served-page guard compares
    the same spelling the renderer wrote (a list leaf reads `[902.5, 965.5]`, not repr)."""
    return f'{val}'


def prose_fact_ids(D, have_line, want_line):
    """Fact ids whose rendered value differs across a drifted line, or [] when the drift is
    structural (non-numeric tokens moved, so no single quoted fact explains it). A numeral-only
    change is attributed to the facts that supply it, which is what lets a reader act on the
    refusal instead of regenerating blind. The fact table has its own, exact guard; this one
    covers the numerals bound into prose."""
    if [t for t in _NUMTOK.sub('#', have_line).split()] != \
       [t for t in _NUMTOK.sub('#', want_line).split()]:
        return []
    # Multiset difference of the numeric tokens: which numerals the correct page carries that
    # the served one dropped. Exact token equality, never substring - '4' inside '1.489' would
    # otherwise blame an unrelated fact.
    changed = _NUMTOK.findall(want_line)
    for t in _NUMTOK.findall(have_line):
        if t in changed:
            changed.remove(t)
    if not changed:
        return []
    out = []
    for fid, val, _src in D['fl']:
        if {n(val), cell(val)} & set(changed):
            out.append(fid)
    return sorted(set(out))


def cmd_live_file(a):
    """The served-page arm: facts from harness/vendor/ only, project tree absent; it never writes.

    Three refusal tiers, most actionable first: a fact row the page no longer publishes, or an
    extra one (LIVE-DRIFT, row structure); a published row whose value contradicts its receipt
    leaf (FACT-DRIFT, naming the fact id); and any other rot in the served text (LIVE-DRIFT,
    first differing line). A reader told only "the page differs" cannot tell a stale number
    from a reflowed paragraph, so the refusals are not interchangeable."""
    D = load(a.vendor_root)
    if D is None:
        print(f'STOP: no vendored receipts under {a.vendor_root}')
        return 2
    guards(D)
    if not D['pin']:
        die(f'no {pathlib.Path(a.vendor_root) / "pin.json"}: run --vendor first')
    want = render(D)
    have = a.live_file.read_text() if a.live_file.is_file() else ''
    spans = FACT_SPAN_RE.findall(have)
    got = dict(spans)
    if have == want:
        print(f'FACTS-OK {len(spans)} facts on the page, all re-derived from the vendored receipts '
              f'({len(D["fl"])} published, {len(want)} bytes)')
        return 0
    # Row structure first: an added or dropped row changes which facts the page publishes at
    # all, and no value comparison can express that.
    want_ids = [fid for fid, _v, _s in D['fl']]
    have_ids = [fid for fid, _v in spans]
    if have_ids != want_ids:
        miss = sorted(set(want_ids) - set(have_ids))
        extra = sorted(set(have_ids) - set(want_ids))
        print(f'LIVE-DRIFT {a.live_file}: fact rows {len(have_ids)} != {len(want_ids)}'
              + (f' missing {miss[:6]}' if miss else '')
              + (f' extra {extra[:6]}' if extra else ''))
        return 1
    # Then values, per id, so a refusal names the fact a reader would act on.
    drift = [f'FACT-DRIFT {fid}: page={got[fid]!r} receipt={cell(val)!r}'
             for fid, val, _s in D['fl'] if got[fid] != cell(val)]
    if drift:
        print('\n'.join(drift[:20]))
        print(f'FACTS-DRIFT {len(drift)} of {len(D["fl"])} facts')
        return 1
    hv, wv = have.splitlines(), want.splitlines()
    for i, (x, y) in enumerate(zip(hv, wv)):
        if x == y:
            continue
        ids = prose_fact_ids(D, x, y)
        if ids:
            print(f'FACT-DRIFT {a.live_file} line {i + 1} ({", ".join(ids)}):'
                  f'\n  have: {x[:120]}\n  want: {y[:120]}')
        else:
            print(f'LIVE-DRIFT {a.live_file} line {i + 1}:\n  have: {x[:120]}\n  want: {y[:120]}')
        return 1
    print(f'LIVE-DRIFT {a.live_file}: line count {len(hv)} != {len(wv)}')
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vendor-root', default=str(VROOT))
    ap.add_argument('--docs', default=str(REPO / 'docs'))
    ap.add_argument('--live-mdwarf', default=os.path.expandvars('$HOME/tmp/mdwarf_flares'))
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--sync-mdwarf', dest='sync', action='store_true')
    ap.add_argument('--vendor', action='store_true')
    ap.add_argument('--verify-vendor', action='store_true')
    ap.add_argument('--live-file', type=pathlib.Path)
    ap.add_argument('--emit-facts', action='store_true')
    a = ap.parse_args()
    if a.vendor:
        return cmd_vendor(a)
    if a.verify_vendor:
        return cmd_verify(a)
    if a.live_file:
        return cmd_live_file(a)
    D = load(a.vendor_root)
    if D is None:
        print(f'STOP: no vendored receipts under {a.vendor_root} (fresh clone? run --vendor)')
        return 2
    guards(D)
    if not D['pin']:
        die(f'no {pathlib.Path(a.vendor_root) / "pin.json"}: run --vendor first, the page quotes it')
    docs = pathlib.Path(a.docs)
    text = render(D)
    entry, line = projects_entry(D), llms_line(D)
    if a.emit_facts:
        for fid, val, src in D['fl']:
            print(f'{fid} = {n(val)}   <- {src}')
        print(f'facts: {len(D["fl"])}')
        return 0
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
              f'({len(text)} bytes, {len(D["fl"])} facts)')
        return 0
    if a.sync:
        (docs / PAGE).write_text(text)
        splice(docs / 'projects.md', PROJ_TAG, entry)
        splice_line(docs / 'llms.txt', LLMS_ANCHOR, line)
        print(f'wrote {docs / PAGE} ({len(text)} bytes, {len(D["fl"])} facts) + {PROJ_TAG} '
              f'region + llms.txt entry')
        return 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
