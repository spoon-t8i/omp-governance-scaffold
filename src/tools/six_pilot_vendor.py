#!/usr/bin/env python3
"""Vendor sanitized six-pilot receipts (vg2, lotss, seam01, seam02, seti_plasma) into harness/vendor.

Modes:
  --sync          read live pilot run dirs, sanitize, write canonical JSON + SHA256SUMS + pin.json
  --verify-vendor re-derive from live dirs, check vendored bytes, pin digests, tree digest, privacy
Whitelisted tuples: (src, vend, optional, {'keys': [...], 'counts': {alias: list_key}})
extracts only listed scalars + list lengths (used where the raw file embeds local paths).

Canonical form: scrub(json.loads(raw)) re-dumped with sort_keys + allow_nan=False, one trailing newline.
Non-JSON sources (.csv/.md) are vendored as scrubbed text with one trailing newline (no reformat).
Scrub rules: an operator agent home under any home spelling -> '<operator-gate-home>'; other
'/home/<user>'-style home dirs -> '$HOME'; any remaining case-insensitive username -> 'anon';
non-finite floats (NaN/Inf) -> null (counted, reported).
pin.json 'scaffold_commit' is provenance recorded at seal time; verify NEVER compares it to HEAD.
Exit: 0 ok | 2 live-dir absent | 3 vendor drift | 4 pin stale | 5 privacy leak | 6 source missing | 7 printed-form claim unverified
"""
import argparse, hashlib, json, math, os, pathlib, re, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parents[2]
HOME = os.environ.get('HOME', '')
SNOOP_RE = re.compile(r'snoop', re.IGNORECASE)
# An agent home under a home spelling (/home/<user>, ~, $HOME, ${HOME}, %VAR%) identifies one
# operator's machine as exactly as the literal path did, and a published page or vendored receipt
# says nothing truer for keeping it, so it collapses to the placeholder the prose already uses.
# The dotfile segment is a class, not the literal directory name: this file ships with the site,
# so a scrubber that carried the path it removes would re-leak it.
GATE_HOME_RE = re.compile(
    r'(?:/home/[A-Za-z0-9._-]+|~|\$\{?[A-Za-z_]+\}?|%[A-Za-z_]+%)'
    r'(?:/[^\s"\',;)\]]*)?/\.[A-Za-z0-9._-]+/agent/')
GATE_HOME = '<operator-gate-home>'

PILOTS = {
    'vg2_pra_pilot': {
        'live_env': 'VG2_LIVE',
        'live_default': 'tmp/vg2_uranus_pra_pilot/run/vg2-pra-2026-12-19',
        'files': [
            ('reports/receipt.json', 'run/receipt.json', False),
            ('reports/leg1.json', 'run/leg1.json', False),
            ('reports/injection.json', 'run/injection.json', False),
            ('reports/hr60gate.json', 'run/hr60gate.json', False),
            ('reports/nullgate.json', 'run/nullgate.json', False),
            ('reports/leg2_claims.json', 'run/leg2_claims.json', False),
            ('reports/artifacts.json', 'run/artifacts.json', False),
            ('budget_receipt.json', 'run/budget_receipt.json', False,
             {'keys': ['file_cap_bytes', 'total_bytes_spent', 'total_cap_bytes'],
              'counts': {'n_requests': 'requests'}}),
        ],
    },
    'lotss_dr3_pilot': {
        'live_env': 'LOTSS_LIVE',
        'live_default': 'tmp/lotss_dr3_pilot/run/lotss-dr3-2026-12-20',
        'files': [
            ('reports/summary.json', 'run/summary.json', False),
            ('reports/inject_gate.json', 'run/inject_gate.json', False),
            ('reports/grid_progress.json', 'run/grid_progress.json', False),
            ('reports/leg2_candidates.json', 'run/leg2_candidates.json', False),
            ('reports/harness_receipt.json', 'run/harness_receipt.json', False),
        ],
    },
    'seam01_pilot': {
        'live_env': 'SEAM01_LIVE',
        'live_default': 'tmp/seam01_pilot/run/seam01-2026-12-20',
        'files': [
            ('artifacts/leg1.json', 'run/leg1.json', False),
            ('artifacts/leg2.json', 'run/leg2.json', False),
            ('artifacts/null_gates.json', 'run/null_gates.json', False),
            ('artifacts/bank.json', 'run/bank.json', False),
            ('artifacts/harness_receipt.json', 'run/harness_receipt.json', False),
            ('artifacts/budget_receipt.json', 'run/budget_receipt.json', False),
            ('config.json', 'run/config.json', False),
        ],
    },
    'seam02_pilot': {
        'live_env': 'SEAM02_LIVE',
        'live_default': 'tmp/seam02_pilot/run/seam02-2026-12-20',
        'files': [
            ('artifacts/leg1.json', 'run/leg1.json', False),
            ('artifacts/leg2.json', 'run/leg2.json', False),
            ('artifacts/null_gates.json', 'run/null_gates.json', False),
            ('artifacts/stress.json', 'run/stress.json', False),
            ('artifacts/harness_receipt.json', 'run/harness_receipt.json', False),
            ('artifacts/budget_receipt.json', 'run/budget_receipt.json', False),
            ('artifacts/verdict.json', 'run/verdict.json', False),
            ('config.json', 'run/config.json', False),
        ],
    },
    'seti_plasma_pilot': {
        'live_env': 'SETI_PLASMA_LIVE',
        'live_default': 'Projects/seti-plasma-broadening-audit',
        'files': [
            ('run/receipts/harness_receipt.json', 'run/receipts/harness_receipt.json', False),
            ('run/receipts/sweep_receipt.json', 'run/receipts/sweep_receipt.json', False),
            ('run/receipts/equation_verification.json', 'run/receipts/equation_verification.json', False),
            ('run/receipts/slice_stats.json', 'run/receipts/slice_stats.json', False),
            ('run/receipts/cliff_by_class.csv', 'run/receipts/cliff_by_class.csv', False),
            ('run/receipts/cliff_micro.csv', 'run/receipts/cliff_micro.csv', False),
            ('run/receipts/crops/p13_arctan-13.png', 'run/receipts/crops/p13_arctan-13.png',
             False, {'bin': True}),
            ('run/preflight/metadata.json', 'run/preflight/metadata.json', False),
            ('docs/FINDING.md', 'docs/FINDING.md', False),
        ],
    },
}

STATS = {'path_redacted': 0, 'user_redacted': 0, 'nonfinite_nullified': 0}


def scrub_str(s):
    """One string, scrubbed: the repo's whole definition of machine-local identity.

    vendor_scrub.py imports this rather than restating the rules, so the pilot that
    refuses a personal path and the tool that removes one cannot drift apart.
    """
    global STATS
    orig = s
    s = GATE_HOME_RE.sub(GATE_HOME + '/', s)   # before the home rule, so no tail survives it
    if HOME and HOME in s:
        s = s.replace(HOME, '$HOME')
    if '/home/snoop' in s or '/home/' in s:
        s = re.sub(r'/home/[A-Za-z0-9._-]+', '$HOME', s)
    if SNOOP_RE.search(s):
        STATS['user_redacted'] += 1
        s = SNOOP_RE.sub('anon', s)
    if orig != s and ('/home' in orig or GATE_HOME in s):
        STATS['path_redacted'] += 1
    return s


def scrub(obj):
    if isinstance(obj, dict):
        return {scrub_str(str(k)) if isinstance(k, str) else k: scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    if isinstance(obj, str):
        return scrub_str(obj)
    if isinstance(obj, float) and not math.isfinite(obj):
        STATS['nonfinite_nullified'] += 1
        return None
    return obj


def canonical(src_path, wl=None):
    if wl and wl.get('bin'):
        # An evidence crop rides as its exact bytes: no text scrub applies to a PNG, and the
        # receipt's crop_sha256 is only checkable if the vendor leaves the bytes untouched.
        return src_path.read_bytes()
    if src_path.suffix != '.json':
        text = scrub(src_path.read_text(encoding='utf-8'))
        return (text if text.endswith('\n') else text + '\n').encode('utf-8')
    obj = json.loads(src_path.read_text(encoding='utf-8'))
    obj = scrub(obj)
    if wl:
        out = {k: obj[k] for k in wl['keys']}
        out.update({alias: len(obj[src]) for alias, src in wl['counts'].items()})
        obj = out
    return json.dumps(obj, sort_keys=True, separators=(',', ':'),
                      allow_nan=False, ensure_ascii=True).encode('utf-8') + b'\n'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def live_dir(key, override=None):
    cfg = PILOTS[key]
    p = override or os.environ.get(cfg['live_env']) or os.path.join(HOME, cfg['live_default'])
    return pathlib.Path(p)


def head_commit():
    try:
        return subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return 'unknown'


def tree_digest(entries):
    h = hashlib.sha256()
    for rel in sorted(entries):
        h.update(f'{rel} {entries[rel]}\n'.encode('utf-8'))
    return h.hexdigest()


def _printed_form(pilot_root):
    """Printed-form violations over one vendored pilot root; the rules live in
    printed_form_check.py, which is imported rather than restated here."""
    d = str(pathlib.Path(__file__).resolve().parent)
    if d not in sys.path:
        sys.path.insert(0, d)
    from printed_form_check import check_pilot
    viol, _ = check_pilot(pilot_root)
    return viol


def do_sync(root, lives):
    rc = 0
    total = 0
    for key, cfg in PILOTS.items():
        live = live_dir(key, lives.get(key))
        if not live.is_dir():
            print(f'LIVE-ABSENT {key} {live}')
            rc = 2
            continue
        entries, missing = {}, []
        vroot = root / key
        for spec in cfg['files']:
            src_rel, vend_rel, optional = spec[:3]
            wl = spec[3] if len(spec) > 3 else None
            sp = live / src_rel
            if not sp.is_file():
                if optional:
                    continue
                missing.append(src_rel)
                continue
            data = canonical(sp, wl)
            (vroot / vend_rel).parent.mkdir(parents=True, exist_ok=True)
            (vroot / vend_rel).write_bytes(data)
            entries[vend_rel] = sha(data)
        if missing:
            print(f'SRC-MISSING {key} {",".join(missing)}')
            rc = 6
            continue
        (vroot / 'SHA256SUMS').write_text(
            ''.join(f'{entries[r]}  {r}\n' for r in sorted(entries)), encoding='utf-8')
        pin = {'generated_utc': None, 'tree_digest': tree_digest(entries),
               'scaffold_commit': head_commit(), 'pilot': key, 'files': entries}
        (vroot / 'pin.json').write_bytes(
            json.dumps(pin, sort_keys=True, indent=2, allow_nan=False).encode('utf-8') + b'\n')
        for code, where, detail in _printed_form(vroot):
            print(f'PRINTED-FORM {code} {key}/{where} {detail}')
            rc = 7
        total += len(entries)
        print(f'VENDOR-OK {key} files={len(entries)} tree={pin["tree_digest"][:12]}')
    print(f'six_pilot_vendor: SYNC {"FAIL" if rc else "OK"} files={total} '
          f'path_redacted={STATS["path_redacted"]} user_redacted={STATS["user_redacted"]} '
          f'nonfinite_nullified={STATS["nonfinite_nullified"]}')
    return rc


def do_verify(root, lives):
    fails = []
    nfiles = 0
    for key, cfg in PILOTS.items():
        vroot = root / key
        if not vroot.is_dir():
            fails.append(f'VENDOR-MISSING {key}')
            continue
        try:
            pin = json.loads((vroot / 'pin.json').read_text())
        except Exception as e:
            fails.append(f'PIN-UNREADABLE {key} {e}')
            continue
        if pin.get('scaffold_commit', '') in ('', None):
            fails.append(f'PIN-STALE {key} scaffold_commit provenance missing')
        # SHA256SUMS two-sided
        sums_txt = (vroot / 'SHA256SUMS').read_text().splitlines()
        sums = {}
        for line in sums_txt:
            h, _, rel = line.partition('  ')
            sums[rel] = h
        on_disk = sorted(str(p.relative_to(vroot)) for p in vroot.rglob('*')
                         if p.is_file() and p.name not in ('pin.json', 'SHA256SUMS')
                         and '.git' not in p.parts)
        if set(sums) != set(on_disk):
            fails.append(f'SUMS-DRIFT {key} pin/sums/disk sets differ')
            continue
        # pin.files == sums
        if pin.get('files') != sums:
            fails.append(f'PIN-STALE {key} files map != SHA256SUMS')
            continue
        # disk bytes == pin digest
        for rel in on_disk:
            data = (vroot / rel).read_bytes()
            if sha(data) != sums[rel]:
                fails.append(f'VENDOR-DRIFT {key} {rel}')
            # privacy: every vendored byte
            txt = data.decode('utf-8', 'replace')
            if '/home/' in txt or SNOOP_RE.search(txt):
                fails.append(f'HOME-LEAK {key} {rel}')
            nfiles += 1
        if pin.get('tree_digest') != tree_digest(sums):
            fails.append(f'PIN-STALE {key} tree_digest mismatch')
        # live re-derivation
        live = live_dir(key, lives.get(key))
        if not live.is_dir():
            fails.append(f'LIVE-ABSENT {key} {live}')
            continue
        for spec in cfg['files']:
            src_rel, vend_rel = spec[0], spec[1]
            wl = spec[3] if len(spec) > 3 else None
            sp = live / src_rel
            if not sp.is_file():
                continue
            if canonical(sp, wl) != (vroot / vend_rel).read_bytes():
                fails.append(f'VENDOR-DRIFT {key} {vend_rel} != live canonical')
    for key in PILOTS:
        if (root / key).is_dir():
            for code, where, detail in _printed_form(root / key):
                fails.append(f'PRINTED-FORM {code} {key}/{where} {detail}')
    if fails:
        for f in fails:
            print('six_pilot_vendor: ' + f)
        rc = 7 if any('PRINTED-FORM' in f for f in fails) \
            else 2 if any('LIVE-ABSENT' in f for f in fails) else 5 if any('HOME-LEAK' in f for f in fails) \
            else 4 if any('PIN-STALE' in f or 'PIN-UNREADABLE' in f for f in fails) \
            else 3
        print(f'six_pilot_vendor: VERIFY-FAIL rc={rc} ({len(fails)})')
        return rc
    print(f'six_pilot_vendor: VERIFY-OK pilots={len(PILOTS)} files={nfiles}')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sync', action='store_true')
    ap.add_argument('--verify-vendor', action='store_true')
    ap.add_argument('--root', default=str(REPO / 'harness' / 'vendor'))
    ap.add_argument('--live-vg2')
    ap.add_argument('--live-lotss')
    ap.add_argument('--live-seam01')
    ap.add_argument('--live-seam02')
    ap.add_argument('--live-seti')
    a = ap.parse_args()
    if a.sync == a.verify_vendor:
        print('six_pilot_vendor: need exactly one of --sync/--verify-vendor')
        return 1
    root = pathlib.Path(a.root)
    lives = {'vg2_pra_pilot': a.live_vg2, 'lotss_dr3_pilot': a.live_lotss,
             'seam01_pilot': a.live_seam01, 'seam02_pilot': a.live_seam02,
             'seti_plasma_pilot': a.live_seti}
    return do_sync(root, lives) if a.sync else do_verify(root, lives)


if __name__ == '__main__':
    sys.exit(main())
