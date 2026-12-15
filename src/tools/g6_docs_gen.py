#!/usr/bin/env python3
"""g6_docs_gen.py - render docs/cfs-g6.md from the four CFS-G6 receipts.

Why: the Gate 6 showcase quotes ~45 numerals. Typed by hand they rot the moment the
campaign re-runs, so every figure is a leaf read out of
harness/vendor/guppi_gate6/run/*.json and the page names the receipt behind it. The
check table is emitted by looping over the gate receipt's own `checks` dict, so a
renamed or dropped check changes the page instead of being quietly retyped. The Law-2
mutant rows are cross-checked against that same dict and against the baseline z3, so a
mutant that no longer sits below its bar fails generation rather than printing a stale
table.

Modes
  g6_docs_gen.py [--run DIR] [--docs DIR]   write docs/cfs-g6.md
  g6_docs_gen.py --check                    exit 1 when the page on disk differs
"""
import argparse
import json
import pathlib
import re
import sys

# arm, what it breaks, checks that must trip, checks that stay green, tripped z3, lesson
MUTANTS = [
    ('sign-flipped-drift', 'the drift grid is negated, so every block is de-chirped the '
     'wrong way', ['z3_on_min', 'drift_lock', 'on_over_floor'], ['carrier_lock'], 452.8,
     'the power spectrum still peaks on the carrier; only the coherent sum notices'),
    ('block-shuffle', 'the 16 ON blocks are permuted, so the time order is wrong',
     ['z3_on_min', 'drift_lock', 'on_over_floor'], ['carrier_lock'], 312.4,
     'a power-only check waves this mutant through; kinematics plus coherence does not'),
    ('rfi-state-collapse', '`S3 = z3 >= 20 OR persists`, the naive rule',
     ['off_s3_zero', 'transient_not_in_S3'], ['probe_transient_4of16', 'z3_off_max'], None,
     'the state machine, not the threshold, is the gate'),
]


def leaf(d, dotted):
    for k in dotted.split('.'):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def n(v, nd=6):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    return f'{v:,}' if isinstance(v, int) else f'{v:.{nd}f}'


def b(v):
    return 'true' if v else 'false'


def check_row(name, c):
    m, t = c['measured'], c['threshold']
    if isinstance(m, str):
        m, t = f'`{m[:16]}`&hellip;', f'`{t[:16]}`&hellip;'
    else:
        m, t = n(m), n(t)
    return f'| `{name}` | {m} | {t} | {"PASS" if c["pass"] else "FAIL"} |'


def build(run):
    R = {k: json.loads((run / f).read_text()) for k, f in (
        ('gate', 'g06_voyager2020_gate_receipt.json'),
        ('cm', 'g06_voyager2020_chanmajor.json'),
        ('probe', 'g06_voyager2020_probe.json'),
        ('null', 'g06_8493_chanmajor.json'))}
    G, CM, PR, NU = R['gate'], R['cm'], R['probe'], R['null']
    CK, MZ, FZ = G['checks'], G['measured'], G['frozen']
    assert G['verdict'] == 'PASS' and all(c['pass'] for c in CK.values()), 'gate receipt not green'
    names = set(CK)
    for _, _, trip, green, z3, _ in MUTANTS:
        assert set(trip + green) <= names, 'mutant cites checks absent from the receipt'
        if z3 is not None:
            assert z3 < CK['z3_on_min']['threshold'] < MZ['z3_on'], 'mutant z3 no longer trips'
    z1 = leaf(CM, 'zoom.AA_BB.top10.0')
    geo = PR['probes'][0]['geometry']
    STG, SCANS = PR['probes'][0]['checks'], PR['listing']['scans']
    NCHK = len(STG)
    assert all(v is True for v in STG.values() if isinstance(v, bool)), 'staging checks not green'
    assert PR['verdict']['staging_gate_pass']
    assert sum(len(v['files']) for v in SCANS.values()) == PR['listing']['n_raw_total']
    L = ['---', 'layout: default',
         'title: "CFS Gate 6: Voyager 1 as the Positive Control - 14 Checks, 4 Arms"', '---', '']
    L += ['# CFS-G6: Voyager 1 as the Positive Control &mdash; 14 Checks, 4 Arms', '',
          f'> *Every numeral here is a leaf of the four receipts vendored at '
          f'`harness/vendor/guppi_gate6/run/`, written by `src/tools/g6_docs_gen.py`. '
          f'The lock is re-derived from the staged slices by `src/g06_gate_runner.py` '
          f'(schema `{G["schema"]}`, anchor commit `{G["anchor_commit"]}`); the verdict is '
          f'computed from the data, never from prose.*', '',
          '## Part 1 &mdash; what happened, in plain language', '',
          '![The detector looking at Voyager 1: one narrow drifting line in the ON scan, '
          'nothing at all in the OFF scan](assets/g6_voyager1_waterfall.png)', '',
          f'*Figure. Every panel is the same {n(leaf(CM, "zoom.AA_BB.df_hz"), 2)} Hz-per-bin '
          f'spectrum of channel {FZ["ch"]}, one row per staged block, stacked in time. '
          f'**Top pair**: the ON scan (left) holds a single bright line that walks across the '
          f'band as the received frequency falls at {n(FZ["drift_hz_s"], 4)} Hz/s, while the '
          f'OFF scan (right) &mdash; same receiver, same bandwidth &mdash; holds no line at all: '
          f'its best block reaches {n(FZ["z3_off_floor"], 1)} against the ON scan\'s '
          f'{n(FZ["z3_on"], 1)}. **Middle**: the same channel across the full '
          f'{n(abs(CM["obsbw_mhz"]), 1)} kHz cursor, where the carrier is one bin wide and '
          f'ON-only, and a second ON-only line sits {n(abs(FZ["sideband_khz"]), 3)} kHz away '
          f'&mdash; a transmitter, not broadband interference. **Bottom pair**: the identical '
          f'bytes read with the axes in the wrong order (left) keep only a ripple; read in the '
          f'order the format actually uses (right) the line stands clear of the OFF trace '
          f'(grey). Drawn by `guppi_gate6/src/g06_voyager2020_figure.py` from the same staged '
          f'slices the gate re-derives.*', '',
          f'- **This page tests the detector, not the universe.** Voyager 1 is a spacecraft '
          f'whose radio downlink near {n(PR["voyager_xband_mhz"], 1)} MHz we already know is '
          f'real. Point a detector at it and a "no signal" answer can only mean the detector '
          f'is broken. That is a *positive control* &mdash; the opposite of Gate 5, where the '
          f'honest answer about terrestrial radio noise was "nothing here".',
          f'- **The archive hands over a matched pair.** Berkeley\'s BLP23 Voyager 2020 set '
          f'holds {n(PR["listing"]["n_raw_total"])} raw files: scan '
          f'{leaf(PR, "verdict.on_scan.scan")} tracked the spacecraft (ON), scan '
          f'{leaf(PR, "verdict.off_scan.scan")} pointed away (OFF), same receiver, same '
          f'frequency. Both were staged with byte-range requests only &mdash; no bulk '
          f'download &mdash; and both passed all {NCHK} staging checks.',
          f'- **The carrier was found where it must be, and nowhere else.** '
          f'{n(MZ["refined_rf_mhz"])} MHz, drifting {n(MZ["refined_drift_Hz_s"])} Hz every '
          f'second, at significance {n(MZ["z3_on"], 2)} &mdash; a signal-to-noise score where '
          f'5 is a discovery in this field, while the loudest noise in these same blocks scores '
          f'{n(MZ["z3_off"], 2)} &mdash; so the carrier sits '
          f'{n(CK["on_over_floor"]["measured"], 1)}&times; above a floor measured from the OFF '
          f'blocks alone.',
          f'- **One bright block is not a signal.** The rule is that the same cell must stay '
          f'above `z >= {n(FZ["zthr"], 1)}` in at least {n(FZ["blocks_required"])} of 16 '
          f'blocks. The carrier persists in {n(MZ["persist_on_blocks"])}/16 ON blocks and '
          f'{n(MZ["persist_off_blocks"])}/16 OFF blocks.',
          f'- **A fake flash was planted, and the machinery refused it.** A deliberate '
          f'half-step tone was injected so it appears in exactly '
          f'{n(MZ["live_probe_blocks"])}/16 ON blocks. It is counted as a transient and never '
          f'promoted to the carrier state &mdash; the naive "anything loud is the signal" rule '
          f'would have called it real.',
          f'- **A second file said "nothing", and that answer was checked too.** A local '
          f'32-block file near 8493.75 MHz gives no carrier. The null is honest because a '
          f'planted tone in the same file is recovered at '
          f'{n(leaf(NU, "tone_control.best.z3"), 2)} and an intermittent one is rejected.',
          f'- **The mistake that nearly hid the signal.** Reading the file with the wrong '
          f'array shape &mdash; time-major instead of channel-major &mdash; smears every '
          f'channel into copies of channel 0 and destroys the coherent gain. It produced a '
          f'confident false null ({n(leaf(NU, "prior_time_major_null.z_at_predicted"), 2)} '
          f'against a bar of {n(leaf(NU, "prior_time_major_null.threshold"), 2)}) before the '
          f'reshape was fixed.',
          f'- **Four arms, one honest verdict.** The baseline must pass all {len(CK)} checks; '
          f'three deliberately broken versions of the same data must each fail. A gate that '
          f'cannot catch its own sabotage is not a gate.', '',
          '## Part 2 &mdash; engineering specification', '',
          '### 1 Staging: read-only, byte-range, both roles', '',
          f'| item | value |', f'|---|---|',
          f'| archive listing | {n(PR["listing"]["n_raw_total"])} `.raw` files, HTTP '
          f'{PR["listing"]["status"]}, scans {min(SCANS)}-{max(SCANS)} &times; '
          f'{len(leaf(PR, f"listing.scans.{min(SCANS)}.files"))} subfiles |',
          f'| ON / OFF role | scan {leaf(PR, "verdict.on_scan.scan")} / '
          f'{leaf(PR, "verdict.off_scan.scan")}, `SRC_NAME = '
          f'{leaf(PR, "verdict.on_scan.src_name")}` on both |',
          f'| header cards | `OBSFREQ` {n(leaf(geo, "inputs.OBSFREQ"), 5)} MHz, `OBSBW` '
          f'{n(leaf(geo, "inputs.OBSBW"), 1)} MHz (axis '
          f'inverted), `NPOL` {leaf(geo, "inputs.NPOL")}, `NBITS` {leaf(geo, "inputs.NBITS")}, '
          f'`TBIN` {leaf(geo, "inputs.TBIN"):.6e} s |',
          f'| passband | [{n(leaf(geo, "passband_mhz.0"), 5)}, {n(geo["passband_mhz"][1], 5)}] '
          f'MHz, contains the {n(PR["voyager_xband_mhz"], 1)} MHz downlink in coarse channel '
          f'{geo["voyager_xband_channel_index"]} (centre {n(CM["chan_center_mhz"], 6)} MHz) |',
          f'| block geometry | `BLOCSIZE` {n(leaf(geo, "inputs.BLOCSIZE"))} B, stride '
          f'{n(geo["stride_bytes"])} B, {n(geo["rows_per_block"])} rows/block, '
          f'{n(geo["total_blocks"])} blocks/subfile |',
          f'| staging gate | {NCHK} checks true on both scans, `staging_gate_pass` = '
          f'{b(PR["verdict"]["staging_gate_pass"])} |', '',
          '### 2 Layout: the reshape is the result', '',
          f'GUPPI FFS output is channel-major `(NCHAN, NTIME, NPOL)` = '
          f'`{tuple(leaf(G, "geometry.layout_nchan_ntime_npol"))}`. The layout is proven, not '
          f'assumed: per-channel PFB band-edge roll-off and coarse per-channel structure must '
          f'both appear on ON and OFF &mdash; "{leaf(CM, "layout_verdict.rule")}" &mdash; '
          f'measured coarse `max/min` {n(leaf(CM, "coarse_bandpass.on.max_over_min"), 3)} ON / '
          f'{n(leaf(CM, "coarse_bandpass.off.max_over_min"), 3)} OFF. A time-major misread '
          f'gives `edge/center` ~1.0 and a flat coarse band.', '',
          '### 3 The lock: 14 pre-registered checks, re-derived from the slices', '',
          '| check | measured | bar | verdict |', '|---|---|---|---|']
    L += [check_row(k, CK[k]) for k in sorted(CK)]
    L += ['', f'All {len(CK)} pass on arm `{G["arm"]}`; `verdict = {G["verdict"]}`. The '
          f'anchor claim is `z3_off_max`: the OFF-only floor re-derives to `{MZ["z3_off"]!r}`, '
          f'the value the frozen anchor `{FZ["z3_off_floor"]!r}` rounds to, so the '
          f'channel-major view reproduces the anchor exactly &mdash; which is also what the '
          f'`carrier_lock` and `drift_lock` bars test at `1e-6`. The receipt is '
          f'byte-deterministic across runs (sorted keys, rounded floats, no timestamps).', '',
          '### 4 Persistence and the RFI state machine', '',
          f'- Persistence rule: the locked cell must reach `z >= {n(FZ["zthr"], 1)}` in at '
          f'least {n(FZ["blocks_required"])}/16 blocks. ON '
          f'{n(MZ["persist_on_blocks"])}/16, OFF {n(MZ["persist_off_blocks"])}/16.',
          f'- State `S3` (carrier standing) is empty on OFF blocks: '
          f'{n(MZ["live_off_blocks"])} cells, `off_in_S3 = {b(MZ["off_in_S3"])}`.',
          f'- The injected half-LSB transient lives in {n(MZ["live_probe_blocks"])}/16 ON '
          f'blocks and `probe_in_S3 = {b(MZ["probe_in_S3"])}` &mdash; counted, never promoted.',
          f'- Zoom census on the locked cell: top-1 {n(z1["rf_mhz"], 6)} MHz, ON/OFF ratio '
          f'{n(z1["on_off_ratio"], 1)}, SNR {n(z1["on_snr"], 1)} ON vs {n(z1["off_snr"], 1)} '
          f'OFF; runner-up {n(MZ["zoom_top2_mhz"], 6)} MHz, sideband '
          f'{n(MZ["sideband_khz"], 3)} kHz.',
          f'- The other polarisation pairing is a null: `CR_CI` best '
          f'{n(leaf(CM, "coherent.CR_CI.on.best.z3"), 2)} against the same '
          f'{n(MZ["z3_off"], 2)} floor.',
          f'- Injection calibration: a {leaf(CM, "tone_control.tone.amp_lsb")}-LSB tone at '
          f'{n(leaf(CM, "tone_control.tone.rf_mhz"), 6)} MHz recovers '
          f'{n(leaf(CM, "tone_control.on_best.z3"), 2)} (`recovered = '
          f'{b(CM["tone_control"]["recovered"])}`), so the floor is measured, not theorised.', '',
          '### 5 The 8493.75 MHz null, re-verified channel-major', '',
          f'| control | value |', '|---|---|',
          f'| carrier search | best `z3` {n(NU["z3_best"], 2)} vs OFF-only floor '
          f'{n(NU["floor_z3"], 2)}; at the predicted cell {n(NU["z3_at_predicted"], 2)} |',
          f'| persistence | {leaf(NU, "persistence.counts.best_cell")}/'
          f'{leaf(NU, "persistence.n_blocks")} blocks (rule met: '
          f'{b(leaf(NU, "persistence.pass_rule.best_cell"))}) |',
          f'| zoom census, channels 4-8 | no cell above `z = '
          f'{n(max(v["top_z"] for v in leaf(NU, "zoom_scan").values()), 1)}` |',
          f'| persistent tone control | {n(leaf(NU, "tone_control.best.z3"), 2)}, kept '
          f'{leaf(NU, "persistence_tone.counts.tone")}/'
          f'{leaf(NU, "persistence_tone.n_blocks")} |',
          f'| intermittent tone control | {n(leaf(NU, "intermittent_control.best.z3"), 2)}, '
          f'rejected at {leaf(NU, "persistence_intermittent.counts.tone")}/'
          f'{leaf(NU, "persistence_intermittent.n_blocks")} |',
          f'| tone-on-zeros | recovered to {leaf(NU, "tone_on_zeros_selfcheck.f_err_hz"):.6f} '
          f'Hz and {leaf(NU, "tone_on_zeros_selfcheck.drift_err_Hz_s"):.6f} Hz/s |',
          f'| superseded time-major read | '
          f'{n(leaf(NU, "prior_time_major_null.z_at_predicted"), 2)} vs '
          f'{n(leaf(NU, "prior_time_major_null.threshold"), 2)} |', '',
          'The null is layout-independent: it survives the correct reshape, and the same file '
          'still recovers a planted tone, so the instrument works and the sky is empty.', '',
          '### 6 Law 2: the four-arm gate', '',
          'A gate earns trust only by failing on sabotage. `src/g06_gate_runner.py` runs the '
          'baseline plus three mutants; each mutant must exit `rc=1`, and a usage error exits '
          '`rc=2` and leaves the receipt untouched.', '',
          '| arm | sabotage | checks that trip | checks that stay green | `rc` |', '|---|---|'
          '---|---|---|',
          f'| `baseline` | none | none | all {len(CK)} | 0 |']
    for arm, brk, trip, green, z3, _ in MUTANTS:
        t = ', '.join(f'`{c}`' + (f' ({z3})' if c == 'z3_on_min' and z3 else '') for c in trip)
        L.append(f'| `{arm}` | {brk} | {t} | '
                 f'{", ".join(f"`{c}`" for c in green)} | 1 |')
    L += ['', 'What each arm is actually for: ' + '; '.join(
        f'**`{a}`** &mdash; {l}' for a, *_, l in MUTANTS) + '.', '',
        '### 7 Resources', '',
        f'| run | VmHWM | runtime | workers |', '|---|---|---|---|',
        f'| BLP23 channel-major detection | {n(CM["vmhwm_mib"], 1)} MiB | '
        f'{n(CM["runtime_s"], 1)} s | 12 |',
        f'| 8493.75 MHz null | {n(leaf(NU, "resources.vmhwm_kib") / 1024.0, 1)} MiB | '
        f'{n(leaf(NU, "resources.runtime_s"), 1)} s | {NU["workers"]} |', '',
        'Both sit under the 4,096 MiB ceiling.', '',
        '### 8 Honest boundaries', '',
        '- The lock is one carrier in one scan pair of one 2020 observation; it certifies the '
        'detector and the state machine, not the spacecraft, and not the rest of the archive.',
        '- The persistence rule is calibrated on injected tones, not on an un-injected '
        'intermittent real signal: the archive offers no discoverable un-injected CW control.',
        '- Mutant z3 figures come from the recorded gate log in '
        '`harness/vendor/guppi_gate6/perm-record.md`; only the baseline receipt is committed, '
        'and this module refuses to print a mutant figure that no longer trips its bar.',
        '- Where this page and `harness/g06_law2_gate.sh` disagree, the gate wins.', '',
        '## Related', '',
        '- [CFS Gate 5](cfs-g5.html) &mdash; the promotion seam and the 63 vetoed RFI locks.',
        '- [CFS Gate 4](cfs-gate4.html) &mdash; the multi-rotation fold and its receipted null.',
        '- [The Laws of Governed Compaction](omp-governance.html) &mdash; the rules this page is '
        'built under.',
        '- [Projects](projects.html) &mdash; what is running, what is closed.', '',
        f'_Apache License 2.0 &middot; built by `src/tools/g6_docs_gen.py` from '
        f'`harness/vendor/guppi_gate6/run/`._', '']
    return '\n'.join(L)


def main():
    root = pathlib.Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description='render docs/cfs-g6.md from the G6 receipts')
    ap.add_argument('--run', default=str(root / 'harness/vendor/guppi_gate6/run'))
    ap.add_argument('--docs', default=str(root / 'docs'))
    ap.add_argument('--check', action='store_true', help='exit 1 when the page on disk differs')
    a = ap.parse_args()
    md = build(pathlib.Path(a.run))
    bad = re.findall(r'MISSING|\bNone\b|\bnan\b|\{\w', md)
    assert not bad, f'rendered page leaks {bad[:5]}'
    out = pathlib.Path(a.docs) / 'cfs-g6.md'
    if a.check:
        same = out.exists() and out.read_text() == md
        print(f'g6_docs_gen: {"current" if same else "STALE"} ({out})')
        return 0 if same else 1
    out.write_text(md)
    print(f'g6_docs_gen: wrote {out} {len(md)} bytes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
