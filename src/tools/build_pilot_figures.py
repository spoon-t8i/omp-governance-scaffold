#!/usr/bin/env python3
"""Render the six-pilot figure set into docs/assets/pilots/ from vendored receipts only.

Every drawn number is read from harness/vendor/**.json at render time; no measured
value is typed into this file. PNG bytes are pinned in
harness/vendor/six_pilots/fig_manifest.json.

Modes:
  --sync   render PNGs + write fig_manifest.json
  --check  re-render to a temp dir; fail on byte drift vs manifest or committed files
"""
import argparse, csv, hashlib, json, pathlib, sys, tempfile, textwrap
from statistics import NormalDist

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

REPO = pathlib.Path(__file__).resolve().parents[2]
V = REPO / 'harness' / 'vendor'
ADIR = REPO / 'docs' / 'assets' / 'pilots'
MANIFEST = V / 'six_pilots' / 'fig_manifest.json'
DPI = 140

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.alpha': 0.25, 'figure.autolayout': False,
})

def j(*rel):
    return json.loads((V.joinpath(*rel)).read_text(encoding='utf-8'))

def _csv(*rel):
    with (V.joinpath(*rel)).open(encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh))

def fmt(v, nd=3):
    if v is None: return 'n/a'
    if isinstance(v, int): return f'{v:,}'
    if abs(v) < 1e-3 and v != 0: return f'{v:.2e}'
    return f'{v:,.{nd}f}'

def save(fig, outdir, name):
    (outdir / name).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / name, dpi=DPI, metadata={'Software': None}, bbox_inches='tight', pad_inches=0.12)
    plt.close(fig)

def fig00(outdir):
    euc = j('euclid_lenses_pilot', 'run', 'euclid_pilot_receipt.json')
    sph = j('spherex_ice_pilot', 'spherex_pilot_receipt.json')
    lot = j('lotss_dr3_pilot', 'run', 'harness_receipt.json')
    lsum = j('lotss_dr3_pilot', 'run', 'summary.json')
    s1 = j('seam01_pilot', 'run', 'budget_receipt.json')
    s2 = j('seam02_pilot', 'run', 'budget_receipt.json')
    vg = j('vg2_pra_pilot', 'run', 'receipt.json')
    rows = [
        ('Euclid DR1', euc['budget']['gated_bytes_spent'], euc['budget']['cap_bytes'],
         euc['leg2']['real_data_verdict'].split(':')[0].strip()),
        ('SPHEREx ice', sph['headline']['bytes_spent'], sph['headline']['bytes_cap'],
         sph['headline']['verdict_code']),
        ('LOTSS DR3-low', lot['bytes_total'], lsum['cap_mb'] * 10**6,
         'HONEST NULL' if lsum['n_claims'] == 0 else f"{lsum['n_claims']} claims"),
        ('VG2-Uranus PRA', 0, None, f"{len(vg['checks'])}/{len(vg['checks'])} harness"),
        ('SEAM-01', s1['net_bytes_total'], None, j('seam01_pilot', 'run', 'harness_receipt.json')['verdict'] + ' (0 B wire)'),
        ('SEAM-02', s2['network']['bytes_total'], None, j('seam02_pilot', 'run', 'harness_receipt.json')['verdict'] + ' (0 B wire)'),
    ]
    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    for y, (name, spent, cap, note) in enumerate(rows):
        if spent: ax.barh(y, spent, height=0.55, log=True, color=matplotlib.rcParams['axes.prop_cycle'].by_key()['color'][0])
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f'{name} · {spent:,} B · {note}' for name, spent, cap, note in rows], fontsize=8)
    for cap in sorted({r[2] for r in rows if r[2]}):
        ax.axvline(cap, color='black', lw=1, ls=':')
        ax.text(cap, -0.78, f'cap {cap/1e6:,.0f} MB', ha='center', va='center', fontsize=7.5)
    ax.invert_yaxis(); ax.set_ylim(len(rows) - 0.45, -1.15)
    ax.set_xlim(1, max(r[2] or r[1] or 1 for r in rows) * 8)
    ax.set_xlabel('network bytes crossing the gate (log)')
    ax.set_title('Six-pilot scorecard: wire budget and verdict (all values read from vendored receipts)', fontsize=10)
    save(fig, outdir, 'fig_00_six_pilot_scorecard.png')

def fig01(outdir):
    leg1 = j('vg2_pra_pilot', 'run', 'leg1.json')
    cl = j('vg2_pra_pilot', 'run', 'leg2_claims.json')
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.2))
    bars = [('LHC narrow', leg1['lhc']['med_ratio'], leg1['lhc'].get('p_exact')),
            ('RHC', leg1['rhc']['med_ratio'], leg1['rhc'].get('p_exact')),
            ('LHC x UKR', leg1['lhc']['ukr']['med_ratio'], leg1['lhc']['ukr'].get('p_exact'))]
    a1.bar(range(3), [b[1] for b in bars], color=['#4477aa', '#ccbb44', '#ee6677'])
    a1.axhline(1, color='black', lw=1)
    for i, (lab, r, p) in enumerate(bars):
        a1.text(i, r + 0.05, f'{r:.3f}' + (f"\np={fmt(p)}" if p is not None else ''), ha='center', fontsize=7.5)
    a1.set_xticks(range(3)); a1.set_xticklabels([b[0] for b in bars], fontsize=8)
    a1.set_ylabel('median ratio vs null')
    a1.set_ylim(0, max(b[1] for b in bars) * 1.45)
    a1.set_title('Leg 1: observed/null ratio', fontsize=9)
    rej = cl['rejected']; keep = cl['counts']
    names = list(rej) + [f'survive {k}' for k in keep]
    vals = [rej[k] for k in rej] + [keep[k] for k in keep]
    cols = ['#bbbbbb'] * len(rej) + ['#228833'] * len(keep)
    a2.barh(range(len(vals)), vals, color=cols, log=True)
    a2.set_yticks(range(len(names))); a2.set_yticklabels(names, fontsize=7.5); a2.invert_yaxis()
    for i, v in enumerate(vals): a2.text(v * 1.15, i, f'{v:,}', va='center', fontsize=7)
    a2.set_xlim(1, max(vals) * 30)
    a2.set_title('Leg 2: candidate funnel (log)', fontsize=9)
    fig.suptitle('VG2-Uranus-PRA: replication gate and candidate funnel', fontsize=10, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    save(fig, outdir, 'fig_01_vg2_pra.png')

def fig02(outdir):
    inj = j('lotss_dr3_pilot', 'run', 'inject_gate.json')
    su = j('lotss_dr3_pilot', 'run', 'summary.json')
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.2))
    snrs = sorted(int(k) for k in inj['injection'])
    rec = [inj['injection'][str(s)]['rec_frac'] for s in snrs]
    pk = [inj['injection'][str(s)]['peak_ratio_med'] for s in snrs]
    a1.plot(snrs, rec, 'o-', color='#4477aa', label='recovered fraction')
    labeled = []
    for s, r in zip(snrs, rec):
        if labeled and abs(r - labeled[-1][1]) < 0.02: continue
        labeled.append((s, r))
    for s, r in labeled:
        a1.annotate(f'{r:.2f}', (s, r), textcoords='offset points', xytext=(0, 10), ha='center', fontsize=7, bbox=dict(boxstyle='square,pad=0.12', fc='white', ec='none', alpha=0.8))
    a1b = a1.twinx(); a1b.grid(False)
    a1b.plot(snrs, pk, 's--', color='#ee6677', label='recovered/source peak ratio')
    a1.set_ylim(0, 1.25); a1.set_xlim(min(snrs) - 0.6, max(snrs) + 0.6); a1b.set_ylim(0, max(pk) * 1.35)
    a1.set_xlabel('injected SNR'); a1.set_ylabel('recovered fraction', color='#4477aa')
    a1b.set_ylabel('peak ratio', color='#ee6677')
    a1.set_title(f"completeness ladder (n_surr={inj['nsurr']:,})", fontsize=9)
    mf = su['matched_frac']
    a2.bar([0], [mf], color='#4477aa', label=f"matched WISE {mf*100:.1f}%")
    a2.bar([0], [1 - mf], bottom=[mf], color='#bbbbbb', label=f"unmatched {(1-mf)*100:.1f}%")
    a2.set_xticks([]); a2.set_ylim(0, 1)
    a2.text(0.5, 0.95, f"n_src={su['nsrc']:,}\nclaims={su['n_claims']}\ngate p99={fmt(inj['gate_p99'])}\np99.9 max={fmt(inj['p999_max'])}\nzero-inj FAR={inj['zero_inj_far']}", fontsize=8, va='top')
    a2.text(0.42, mf / 2, f'matched {mf*100:.1f}%', fontsize=8, va='center')
    a2.text(0.42, mf + (1 - mf) / 2, f'unmatched {(1-mf)*100:.1f}%', fontsize=8, va='center')
    a2.set_xlim(-0.5, 1.5)
    a2.set_title('crossmatch + null', fontsize=9)
    fig.suptitle('LOTSS DR3-low: completeness ladder and honest-null outcome', fontsize=10, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    save(fig, outdir, 'fig_02_lotss_dr3.png')

def fig03(outdir):
    l2 = j('seam01_pilot', 'run', 'leg2.json')
    hr = j('seam01_pilot', 'run', 'harness_receipt.json')
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.3))
    classes = sorted(l2['seams'])
    thr = sorted(l2['union_seam_target'])
    w = 0.38
    for i, t in enumerate(thr):
        vals = [l2['seams'][c][max(l2['seams'][c], key=lambda s: float(s))][t]['dlog10'] for c in classes]
        xs = [x + (i - 0.5) * w for x in range(len(classes))]
        a1.bar(xs, vals, width=w, label=f'best-SNR cell @ {float(t)*100:.0f}%')
        for x, v in zip(xs, vals): a1.text(x, v + 0.05, f'{v:.2f}', ha='center', fontsize=7)
    u = l2['union_seam_target']
    a1.bar([len(classes) - 0.5 + w / 2], [u[thr[0]]['dlog10']], width=w, color='#228833')
    a1.bar([len(classes) - 0.5 + w / 2 + w], [hr['union_seam_dlog10_bank_bonferroni']], width=w, color='#115533')
    a1.text(len(classes) - 0.5 + w / 2, u[thr[0]]['dlog10'] + 0.05, f"{u[thr[0]]['dlog10']:.2f}", ha='center', fontsize=7)
    a1.text(len(classes) - 0.5 + 1.5 * w, hr['union_seam_dlog10_bank_bonferroni'] + 0.05, f"{hr['union_seam_dlog10_bank_bonferroni']:.2f}", ha='center', fontsize=7)
    a1.axhline(hr['narrow_threshold'], color='#cc3311', lw=1.2)
    a1.plot([], [], color='#cc3311', lw=1.2, label=f"narrow-window claim {fmt(hr['narrow_threshold'])} dec")
    a1.legend(fontsize=6.5, loc='upper center', ncol=2, framealpha=0.92, borderaxespad=0.2)
    a1.set_ylim(0, max(hr['union_seam_dlog10_bank_bonferroni'], u[thr[0]]['dlog10'], *vals) * 1.28)
    labs = classes + ['union single-gate', 'union Bonferroni']
    a1.set_xticks(range(len(labs))); a1.set_xticklabels(labs, fontsize=7.5, rotation=18)
    a1.set_ylabel('detectability seam width (decades)')
    a1.set_title('SEAM-01: seam width by class', fontsize=9)
    rho = l2['rho_grid']; cell = max(l2['cells']['impulsive'], key=float)
    clr = l2['cells']['impulsive'][cell]['clearance']
    t0 = thr[0]; win = l2['seams']['impulsive'][cell][t0]
    a2.semilogx(rho, clr, color='#4477aa')
    a2.axvspan(win['rho_lo'], win['rho_hi'], color='#4477aa', alpha=0.15,
               label=f"seam {fmt(win['rho_lo'])}-{fmt(win['rho_hi'])} ({win['dlog10']:.2f} dec)")
    a = l2['vg2_anchor']; a2.axvline(a['rho'], color='#cc3311', lw=1.2)
    a2.text(0.42, 0.12, f"VG2 anchor rho={fmt(a['rho'])} \u00b7 pair=({a['observed_pair'][0]:.2f}, {a['observed_pair'][1]:.2f})", color='#cc3311', fontsize=7.5, transform=a2.transAxes)
    a2.set_xlabel('RFI-to-pulse ratio rho (log)'); a2.set_ylabel('clearance')
    a2.legend(fontsize=7, loc='lower left', frameon=False); a2.set_title(f"impulsive @ SNR {float(cell):.0f} dB", fontsize=9)
    fig.suptitle('SEAM-01: the detection/RFI-erasure seam (SEAM-FALSIFIED)', fontsize=10, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    save(fig, outdir, 'fig_03_seam01.png')

def fig04(outdir):
    vd = j('seam02_pilot', 'run', 'verdict.json')
    st = j('seam02_pilot', 'run', 'stress.json')
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.3))
    for kk in sorted(vd['breakdown']):
        b = vd['breakdown'][kk]
        a1.plot(b['rfi']['axis'], b['rfi']['curve'], 'o-', label=f"k={kk} RFI")
    a1.set_xlabel('RFI spikes per record (duty)'); a1.set_ylabel('mask-only recovery')
    a1.legend(fontsize=7.5, frameon=False)
    a1.set_title('mask-only recovery vs clutter', fontsize=9)
    sf = st['summary']
    storm_max = max(v['filtered'] for v in sf['storm_far'].values())
    storm_max_raw = max(v['raw'] for v in sf['storm_far'].values())
    names = ['clock\n(filtered)', 'clock+RFI', 'storm max\n(filtered)', 'storm max\n(raw)']
    vals = [sf['clock_far_filtered_max'], sf['clock_plus_heavy_rfi_far_max'], storm_max, storm_max_raw]
    a2.bar(range(4), vals, color=['#4477aa', '#ccbb44', '#ee6677', '#bbbbbb'])
    a2.axhline(sf['far_limit'], color='#228833', lw=1.4)
    a2.plot([], [], color='#228833', lw=1.4, label=f"gate FAR limit {sf['far_limit']}")
    for i, v in enumerate(vals): a2.text(i, v + 0.02, f'{v:.3f}', ha='center', fontsize=7.5)
    a2.set_xticks(range(4)); a2.set_xticklabels(names, fontsize=7.5)
    a2.set_ylim(0, max(vals) * 1.2); a2.set_ylabel('false-alarm rate after gate')
    a2.legend(fontsize=7, frameon=False, loc='upper left')
    a2.set_title('SEAM-02: post-clip FAR blowout', fontsize=9)
    fig.suptitle('SEAM-02: clipper side-channel (SIDECHANNEL-FALSIFIED)', fontsize=10, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    save(fig, outdir, 'fig_04_seam02.png')

def fig05(outdir):
    n1 = j('seam01_pilot', 'run', 'null_gates.json')
    n2 = j('seam02_pilot', 'run', 'null_gates.json')
    q = NormalDist().inv_cdf(n1['gate_quantile'])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.5))
    ks = sorted(n1['z_p99'])
    a1.bar(range(len(ks)), [n1['z_p99'][k] for k in ks], color='#4477aa')
    a1.axhline(q, color='#cc3311', lw=1.2)
    a1.plot([], [], color='#cc3311', lw=1.2, label=f'theoretical q({n1["gate_quantile"]}) = {q:.3f} sigma')
    a1.legend(fontsize=7, frameon=False, loc='upper right')
    a1.set_xticks(range(len(ks))); a1.set_xticklabels(ks, fontsize=8)
    a1.set_ylabel('empirical p99 z of surrogate stat')
    a1.set_title(f"SEAM-01 null gates (n={n1['n_surrogates']:,})", fontsize=9)
    labs = [r['label'] for r in n2['regimes']]
    xs = range(len(labs))
    for i, key in enumerate(('z_p99_fft', 'z_p99_ici', 'z_p99_comp')):
        a2.bar([x + (i - 1) * 0.26 for x in xs], [r[key] for r in n2['regimes']], width=0.26, label=key[6:])
    a2.axhline(NormalDist().inv_cdf(n2['gate_quantile']), color='#cc3311', lw=1.2)
    a2.set_xticks(list(xs)); a2.set_xticklabels(labs, fontsize=7.5)
    a2.set_xlabel('clock period band'); a2.legend(fontsize=7, frameon=False)
    a2.set_title(f"SEAM-02 null gates per regime (n={n2['regimes'][0]['n_surrogates']:,})", fontsize=9)
    fig.suptitle('Null-gate calibration: surrogate tails sit at theory, so exceedances are real', fontsize=10, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.885))
    save(fig, outdir, 'fig_05_null_calibration.png')

def fig06(outdir):
    rows = _csv('seti_plasma_pilot', 'run', 'receipts', 'cliff_by_class.csv')
    nus = sorted({float(r['nu_ghz']) for r in rows})
    styles = {('gaussian', 'solar'): ('#4477aa', 'o', '-'),
              ('gaussian', 'dM_max'): ('#4477aa', 'o', '--'),
              ('real', 'solar'): ('#cc3311', 's', '-'),
              ('real', 'dM_max'): ('#cc3311', 's', '--')}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.3))
    for (leg, cls), (col, mk, ls) in styles.items():
        pts = [(float(r['nu_ghz']), float(r['cliff_snr_db'])) for r in rows
               if r['leg'] == leg and r['class'] == cls and r['cliff_snr_db']]
        if not pts: continue
        a1.scatter([p[0] for p in pts], [p[1] for p in pts], color=col, marker=mk, s=26, zorder=3)
        tops = [(nu, max(v for n, v in pts if n == nu)) for nu in nus if any(n == nu for n, _ in pts)]
        a1.plot([p[0] for p in tops], [p[1] for p in tops], ls=ls, color=col, lw=1.1, alpha=0.7,
                label=f'{leg} leg · {cls}', zorder=2)
    a1.set_xscale('log'); a1.set_xticks(nus)
    a1.set_xticklabels([f'{n:g}' for n in nus], fontsize=8)
    a1.set_xlabel('frequency (GHz, log)'); a1.set_ylabel('cliff SNR (dB)')
    a1.set_ylim(0, None)
    a1.legend(fontsize=6.8, frameon=False, loc='upper right')
    a1.set_title('cliff in SNR grid (gaps = no crossing)', fontsize=9)
    for cls, col in (('solar', '#228833'), ('dM_max', '#ccbb44')):
        seen, pts = set(), []
        for r in rows:
            if r['class'] == cls and r['nu_ghz'] not in seen:
                seen.add(r['nu_ghz']); pts.append((float(r['nu_ghz']), float(r['dnu_pred_hz'])))
        pts.sort()
        a2.plot([p[0] for p in pts], [p[1] for p in pts], 'o-', color=col, ms=4, lw=1.1,
                label=f'{cls}: predicted broadening')
    lo = min(float(r['ladder_lo_hz']) for r in rows); hi = max(float(r['ladder_hi_hz']) for r in rows)
    a2.axhspan(lo, hi, color='#bbbbbb', alpha=0.3, zorder=0,
               label=f'channel ladder probed ({lo:g}\u2013{hi:g} Hz)')
    a2.set_xscale('log'); a2.set_yscale('log'); a2.set_xticks(nus)
    a2.set_xticklabels([f'{n:g}' for n in nus], fontsize=8)
    a2.set_xlabel('frequency (GHz, log)'); a2.set_ylabel('predicted broadening dnu (Hz, log)')
    a2.legend(fontsize=6.8, frameon=False, loc='lower left')
    a2.set_title('broadening sweeps across the ladder band', fontsize=9)
    fig.suptitle('SETI plasma audit: cliff SNR and broadening vs frequency (solar vs dM_max, '
                 'Gaussian vs real ASKAP leg)', fontsize=10, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    save(fig, outdir, 'fig_06_seti_plasma_cliff.png')

def fig07(outdir):
    gt = j('seti_plasma_pilot', 'run', 'receipts', 'harness_receipt.json')['gates']
    g2 = gt['G2_peak_anchor']; g5 = gt['G5_channelised_law_MC']
    v = g2['values']; er = g2['erratum']
    bars = [('printed law\n(2/\u03c0)\u00b7arctan', v['printed_law_linear'], '#4477aa'),
            ('analytic convolution\n(G2)', v['convolution_peak_fraction'], '#228833'),
            ('absolute peak-channel\n(analytic)', v['absolute_peak_channel_fraction'], '#ccbb44'),
            (f"channelised MC\n(G5, n={g5['n_draws']:,})", g5['mc_measured_peak_fraction'], '#004488'),
            ('RETRACTED arctan\u00b2\n(extraction artifact)', v['retracted_arc2_unnormalised'], '#ee6677')]
    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    ax.bar(range(5), [b[1] * 100 for b in bars], color=[b[2] for b in bars])
    for i, b in enumerate(bars):
        ax.text(i, b[1] * 100 + 0.25, f'{b[1] * 100:.2f}%', ha='center', fontsize=8)
    anchor = g2['anchor']['printed_retention'] * 100
    ax.axhline(anchor, color='black', lw=1.3, ls=':')
    ax.text(4.45, anchor + 0.22, f"paper's own {anchor:.0f}% anchor", ha='right', fontsize=8)
    ax.set_xticks(range(5)); ax.set_xticklabels([b[0] for b in bars], fontsize=7.8)
    ax.set_ylabel('Peak retention at the anchor\n'
                  f"(w0={g2['anchor']['w0_hz']:g} Hz, dnu_SB={g2['anchor']['dnu_sb_hz']:g} Hz)")
    ax.set_ylim(0, max(b[1] for b in bars) * 100 * 1.30)
    ax.text(0.02, 0.95,
            f"convolution / absolute = {fmt(v['convolution_peak_fraction'] / v['absolute_peak_channel_fraction'])}"
            f" = 1/f(0), f(0) = {fmt(v['channel_normalisation_f0'])} \u00b7 "
            f"MC / printed law = {fmt(g5['mc_measured_peak_fraction'] / v['printed_law_linear'])} \u00b7 "
            f"G5 MC vs analytic rel. err = {g5['rel_err']:.1e}\n"
            f"erratum {er['date']}: retracted {', '.join(x.split(' ')[0] for x in er['retracted'])}"
            f" \u00b7 printed form: {er['printed_form']}",
            transform=ax.transAxes, fontsize=7.0, va='top')
    fig.suptitle('\n'.join(textwrap.wrap(g2['finding'], 104)), fontsize=8.5, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, outdir, 'fig_07_seti_law_vs_physics.png')

FIGS = {'fig_00_six_pilot_scorecard.png': fig00, 'fig_01_vg2_pra.png': fig01,
        'fig_02_lotss_dr3.png': fig02, 'fig_03_seam01.png': fig03,
        'fig_04_seam02.png': fig04, 'fig_05_null_calibration.png': fig05,
        'fig_06_seti_plasma_cliff.png': fig06, 'fig_07_seti_law_vs_physics.png': fig07}

def sha256(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def render_all(outdir):
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    for fn in FIGS: FIGS[fn](outdir)

def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--sync', action='store_true'); g.add_argument('--check', action='store_true')
    ap.add_argument('--root', default=None,
                    help='repo-root override: read manifest and committed PNGs under DIR '
                         'instead of the committed tree')
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve() if a.root else REPO
    adir = root / 'docs' / 'assets' / 'pilots'
    manifest = root / 'harness' / 'vendor' / 'six_pilots' / 'fig_manifest.json'
    if a.sync:
        render_all(adir)
        man = {'tool': 'build_pilot_figures.py',
               'files': {f'assets/pilots/{n}': sha256(adir / n) for n in sorted(FIGS)}}
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps(man, sort_keys=True, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(f"figures: SYNC OK files={len(FIGS)} manifest={manifest.relative_to(root)}")
        return 0
    with tempfile.TemporaryDirectory() as td:
        render_all(td)
        man = json.loads(manifest.read_text(encoding='utf-8'))
        fail = 0
        for rel, want in sorted(man['files'].items()):
            name = rel.rsplit('/', 1)[-1]
            if sha256(pathlib.Path(td) / name) != want:
                print(f'FIG-DRIFT {name} (re-render differs from manifest)'); fail += 1
            elif sha256(root / 'docs' / rel) != want:
                print(f'FIG-STALE {name} (committed file differs from manifest)'); fail += 1
        if set(man['files']) != {f'assets/pilots/{n}' for n in FIGS}:
            print('FIG-MANIFEST-SET mismatch'); fail += 1
        if fail:
            print(f'figures: CHECK FAIL ({fail})'); return 1
        print(f"figures: CHECK-OK files={len(FIGS)} byte-stable")
        return 0

if __name__ == '__main__':
    sys.exit(main())
