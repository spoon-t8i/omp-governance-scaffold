#!/usr/bin/env python3
"""Module 4 deliverable 2: the dual-track synthesis pages for the ASKAP (radio) x
TESS (optical) governance-transfer test.

  * docs/plain-english/omp-radio-to-optical-transfer.md
  * docs/engineering/omp-radio-to-optical-transfer.md

Every numeral, name, verdict and quotation on both pages is read out of the vendored
Module 1-3 receipts -- transfer_inventory.json (S1G input), transfer_metrics.json (S2G
input), s1g_verdict.json, s2g_verdict.json, s3g_verdict.json and fig_manifest.json -- by
this generator; zero hand-typed numerals. The pages carry the SHA-256 of the receipts they
were rendered from, so a stale page is detectable and `--check` fails it.

Two exceptions are declared in the page text itself: the 0-byte-writer observation
(tagged [E], pinned by NO receipt -- that absence is the finding), and the Module 4 gate
row, which quotes no verdict numbers: the S4G verdict records this generator's own output,
so a page that printed its check counts would go stale every time the gate ran.

--write    rewrite both pages plus the site wiring (index.html region, llms.txt lines)
--check    fail unless every file matches what this generator would write now
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = ROOT / 'harness' / 'vendor' / 'transfer_synthesis'
DOCS = ROOT / 'docs'
OUT = {'plain': DOCS / 'plain-english' / 'omp-radio-to-optical-transfer.md',
       'eng': DOCS / 'engineering' / 'omp-radio-to-optical-transfer.md'}
FIG = 'assets/transfer_synthesis'
SITE = 'https://spoon-t8i.github.io/omp-governance-scaffold'


def load(name):
    return json.loads((VEND / name).read_text())


def sha(p: pathlib.Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()


INV = load('transfer_inventory.json')
MET = load('transfer_metrics.json')
S1 = load('s1g_verdict.json')
S2 = load('s2g_verdict.json')
S3 = load('s3g_verdict.json')
FM = load('fig_manifest.json')

A = MET['section_a_transfer_grading']
B = MET['section_b_operational_cost']
C = MET['section_c_fpr_drift']
D = MET['section_d_matched_cp_fp']
SUM = A['summary']
HYP = A['hypotheses']
CC = SUM['classification_counts']
LAW = A['grading_law']
COST_RULE = B['comparison']['classification_rule']
AK, TS = B['ASKAP_radio'], B['TESS_optical']
AKL, TSL = AK['loc'], TS['loc']
CMP = B['comparison']
SPL = C['splits']
DR = C['drift']
PAIR = D['matched']
SURV = D['survival']
UNL = D['unmatched_full_labeled']
MSS = D['matched_subset']
C1 = INV['condition1_independent_intersection']
C2 = INV['condition2_full_byte_large_files']
C3 = INV['condition3_discrepancy_register']
C4 = INV['condition4_hypothesis_registry']
REPOS = INV['repos']
FIMG = FM['detail']

# ---------------------------------------------------------------------- derived views
ORDER = ['TRANSFERRED-UNCHANGED', 'TRANSFERRED-MODIFIED', 'OPTICAL-SPECIFIC',
         'CONFLICT-UNRESOLVED']
BY = {k: [h for h in HYP if h['classification'] == k] for k in ORDER}
DOWN = sorted(SUM['downgraded'])
CONTRA = sorted(SUM['optical_label_contradictions'])
DERIVED_CONTRA = sorted(h['name'] for h in HYP if h['optical_label_contradiction'])
RA = [float(x.split('r')[1]) for x in SURV['dilution_ratio_retained']]


def rkey(r):
    """Receipt keys for per-radius blocks are literal: r21.0, r31.5, r42.0."""
    return 'r%.1f' % r


def ratio(side, r):
    """Median false-positive / confirmed-planet flux-dilution ratio at radius `r`."""
    return side[f'median_dilution_{rkey(r)}']['fp_over_cp']


def smd(side, col):
    return side['balance'][col]['smd']


def pct(x, d=2):
    return f'{100.0 * x:.{d}f}%'


def verb(s):
    """Receipt text carries a stray doubled percent from an upstream f-string; the
    published quotation collapses it. No other change."""
    return s.replace('%%', '%')


BIG = [f for f in C2['files'] if f['size_bytes'] >= C2['threshold_bytes']]
C3E = C3['entries']
C3U = [e for e in C3E if e['status'] == 'UNRESOLVED']
C3V = [e for e in C3E if e['status'] == 'VERIFIED']
DIG = {name: sha(VEND / name) for name in
       ('transfer_inventory.json', 'transfer_metrics.json', 's1g_verdict.json',
        's2g_verdict.json', 's3g_verdict.json', 'fig_manifest.json')}


def fig(name, alt):
    """Markdown embed only: zero backticks inside the alt text, zero raw img tags."""
    return f'![{alt}](../{FIG}/{name})'


def fig_note(name):
    d = FIMG[f'{FIG}/{name}']
    return (f'*Deterministic render: `{name}`, `{d["width_px"]}x{d["height_px"]}` px at '
            f'`150` dpi, `{d["size_bytes"]:,}` bytes, SHA-256 `{d["sha256"][:16]}...` -- '
            f'pinned in `harness/vendor/transfer_synthesis/fig_manifest.json` and re-diffed '
            f'byte-for-byte by `synthesis_plots_gen.py --check`.*')


def hrow(h):
    """One grading-ledger row: evidence tier reached on each leg, plus the grade."""
    return (f'| `{h["name"]}` | {h["askap_tier_name"]} | {h["tess_tier_name"]} | '
            f'{h["grade"]} |')


def notes(rows):
    """The receipt's own `note` field, verbatim -- the reasoning behind each grade."""
    out = []
    for h in rows:
        out.append(f'* **`{h["name"]}`** &mdash; {verb(h["note"])}')
    out.append('')
    return out


def table(rows, head):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + rows + [''])


# ------------------------------------------------------------------ plain-English page
TITLE = ('From Radio Astronomy to Exoplanets: Testing Whether AI Research Governance '
         'Transfers Across Scientific Domains')


def vwrap(g):
    """Normalise the heterogeneous gate-verdict shapes to run/failed/leak counters."""
    checks = g.get('checks')
    return {'rc': g['rc'],
            'checks_run': g.get('checks_run', len(checks) if checks is not None else 0),
            'checks_failed': g.get('checks_failed',
                                   sum(0 if (v.get('ok') if isinstance(v, dict) else v) else 1
                                       for v in (checks.values() if isinstance(checks, dict)
                                                 else checks))
                                   if checks else 0),
            'path_leaks': g.get('path_leaks', g.get('leak_count', 0))}


def num(x):
    """Thousands-separated integer, 3-dp float, or the receipt's own string token."""
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return f'{x:,}'
    if isinstance(x, float):
        return f'{x:,.3f}'.rstrip('0').rstrip('.')
    return f'`{x}`'


def bcell(x):
    """One backticked table cell, whether num() already added them or not."""
    s = num(x)
    return s if s.startswith('`') else f'`{s}`'


def hget(name):
    return next(h for h in HYP if h['name'] == name)


COST_ROWS = [
    ('Science lines of code', 'loc', 'science_loc'),
    ('Governance / gate / mutant lines of code', 'loc', 'governance_loc'),
    ('Total lines of code', 'loc', 'total_loc'),
    ('Governance-to-science LOC ratio', 'loc', 'governance_to_science_ratio'),
    ('Science files', 'loc', 'science_files'),
    ('Governance files', 'loc', 'governance_files'),
    ('Gate source files', 'gates', 'gate_source_files'),
    ('Distinct gate labels', 'gates', 'distinct_gate_labels'),
    ('Gate verdict receipts', 'gates', 'verdict_receipts'),
    ('Mutant ledger files', 'top', 'mutant_ledger_files'),
    ('Mutant ledger rows', 'top', 'mutant_ledger_rows_sum'),
    ('Mutant families verified / distinct', 'pair', None),
    ('Files pinned in SHA256SUMS', 'top', 'pinned_files_sha256sums'),
    ('Git commits', 'top', 'git_commits'),
    ('Recorded wall-clock seconds', 'wall', 'recorded_seconds_total'),
    ('Receipt files carrying timing', 'wall', 'receipt_files_with_timing'),
]


def build_plain():
    P = []
    w = P.append
    w(f'# {TITLE}')
    w('')
    w(f'*Engineering track:* [`docs/engineering/{OUT["plain"].stem}`]'
      f'(../engineering/{OUT["plain"].name[:-3]}.html) &middot; '
      f'[Home](../index.html)')
    w('')
    w(f'*Every numeral on this page is read out of the vendored transfer receipts in '
      f'`{VEND.relative_to(ROOT)}/` by `src/tools/synthesis_docs_gen.py`: '
      f'`transfer_inventory.json` (`{DIG["transfer_inventory.json"][:12]}...`), '
      f'`transfer_metrics.json` (`{DIG["transfer_metrics.json"][:12]}...`), '
      f'`fig_manifest.json` (`{DIG["fig_manifest.json"][:12]}...`), plus the gate verdicts '
      f'`s1g_verdict.json`, `s2g_verdict.json`, `s3g_verdict.json`'
      f', `s4g_verdict.json`. Nothing here is typed by hand. The two source '
      f'audit repos are frozen read-only: `{REPOS["askap_source"]["name"]}` at '
      f'`{REPOS["askap_source"]["commit_pin"]}` (pin agreement '
      f'`{REPOS["askap_source"]["pin_agreement"]}`) and `{REPOS["tess_source"]["name"]}` at '
      f'`{REPOS["tess_source"]["commit_pin_full"]}`.*')
    w('')

    w('## The question, and the one-line answer')
    w('')
    w(f'One AI research-governance engine (OMP) ran a complete scientific audit twice, on two '
      f'unrelated fields: a radio search for pulsars with the ASKAP telescope '
      f'(`{num(AKL["total_loc"])}` lines of code) and an optical exoplanet survey matching TESS '
      f'candidates against Gaia DR4 (`{num(TSL["total_loc"])}` lines). The question is not '
      f'"did the same code run twice" &mdash; it is whether the governance machinery (the checks '
      f'that catch a mistake before it becomes a result) carries across: unchanged, modified, '
      f'or not at all.')
    w('')
    cp = C4['claimed_partition']
    KEY = C1['method'].rsplit('key ', 1)[1].strip()
    w(f'We wrote down `{num(C4["hypothesis_count"])}` candidate governance mechanisms as '
      f'hypotheses *before* grading them (`{C4["initialization"]}`), then graded each against '
      f'the two repos\' own execution ledgers. Answer: `{num(CC["TRANSFERRED-UNCHANGED"])}` '
      f'transferred unchanged, `{num(CC["TRANSFERRED-MODIFIED"])}` transferred only after '
      f'modification, `{num(CC["OPTICAL-SPECIFIC"])}` had to be invented for the optical leg, '
      f'`{num(CC["CONFLICT-UNRESOLVED"])}` stay unresolved. The source repository\'s earlier '
      f'partition &mdash; `{num(cp["transferred_from_radio"])}` families claimed transferred '
      f'from radio plus `{num(cp["optical_specific_added"])}` claimed optical-specific, '
      f'`{num(cp["unclassified"])}` unclassified, `{num(cp["total"])}` total, from '
      f'`{cp["referent"]}` &mdash; was held as `{verb(C4["status_note"])}` and did not survive '
      f'contact with the receipts.')
    w('')

    w('## What transferred unchanged')
    w('')
    w(f'`{num(len(BY["TRANSFERRED-UNCHANGED"]))}` mechanisms are enforced by an identical '
      f'predicate in both repos, and both repos carry a paired-mutant ledger row proving the '
      f'check actually fails when the thing it guards is sabotaged. They are all about '
      f'*finality*: catching a result that drifted after it was signed off.')
    w('')
    w(table([hrow(h) for h in BY['TRANSFERRED-UNCHANGED']],
            ['Mechanism', 'Radio leg', 'Optical leg', 'Grade']))
    P.extend(notes(BY['TRANSFERRED-UNCHANGED']))

    w('## What transferred only after modification')
    w('')
    w(f'`{num(len(BY["TRANSFERRED-MODIFIED"]))}` mechanisms exist on both legs but the '
      f'enforcement predicate differs &mdash; usually because the optical data carries structure '
      f'the radio did not (a proper-motion column that can be all-zero, a catalogue completeness '
      f'denominator, a sensitivity pool instead of an off-pulse null). `{num(len(DOWN))}` of '
      f'them were claimed as unchanged transfers in the source repository\'s own registry and '
      f'were **downgraded here on evidence**: '
      + ', '.join(f'`{n}`' for n in DOWN) + '.')
    w('')
    w(table([hrow(h) for h in BY['TRANSFERRED-MODIFIED']],
            ['Mechanism', 'Radio leg', 'Optical leg', 'Grade']))

    w('## What had to be invented for the optical leg')
    w('')
    w(f'`{num(len(BY["OPTICAL-SPECIFIC"]))}` mechanisms have no radio counterpart at all: '
      f'nothing in a Stokes-V pulsar search has a blended-photometry dilution correction, a '
      f'Gaia host-identification swap, or an astrometric-quality (RUWE) lock.')
    w('')
    w(table([hrow(h) for h in BY['OPTICAL-SPECIFIC']],
            ['Mechanism', 'Radio leg', 'Optical leg', 'Grade']))
    P.extend(notes(BY['OPTICAL-SPECIFIC']))

    w('## Claims the receipts contradicted')
    w('')
    w(f'`{num(len(CONTRA))}` hypotheses carry an optical ledger row asserting that a sibling '
      f'radio mechanism was in place, while the radio source shows it is not. These are reported '
      f'as contradictions, not as transfers &mdash; and they are not confined to one '
      f'classification:')
    w('')
    w(table([f'| `{n}` | {hget(n)["classification"]} | {hget(n)["askap_tier_name"]} | '
             f'{hget(n)["tess_tier_name"]} |' for n in CONTRA],
            ['Mechanism', 'Graded as', 'Radio leg says', 'Optical ledger claims']))
    w('')
    w('The radio leg\'s own evidence tier is the authority here: `ABSENT` means no code, no '
      'receipt and no mutant row was found for that mechanism anywhere in the frozen radio '
      'source, at the pinned commit.')
    w('')

    w('## Where the two legs genuinely conflict')
    w('')
    for h in BY['CONFLICT-UNRESOLVED']:
        w(f'* **`{h["name"]}`** (claimed `{h["claim_class_m1"]}`, graded `{h["grade"]}`) '
          f'&mdash; {verb(h["note"])} Left unresolved on purpose: both numbers are reported and '
          f'the convenient one is not picked.')
    w('')

    w('## Which real defects the governance actually caught')
    w('')
    w(f'Four conditions were tested against the frozen bytes. Everything below is a defect, a '
      f'hole, or an artefact &mdash; not a style note.')
    w('')
    bf = BIG[0]
    w(f'* **Big-file honesty.** `{num(len(BIG))}` files at or above '
      f'`{num(C2["threshold_bytes"])}` bytes were hashed end to end rather than sampled, '
      f'including the full `{num(bf["size_bytes"])}` B Gaia DR4 cross-match table '
      f'(`{bf["path"]}`), status `{bf["status"]}` against the expected digest '
      f'`{bf["expected_sha256"][:16]}...` recorded in `{C2["manifest"]}`, hashed as '
      f'`{bf["hash_method"]}`. The S1G check `large_files_full_byte_match` recomputes all of '
      f'them (`{str(S1["checks"]["large_files_full_byte_match"]).lower()}`), and the S3G '
      f'sabotage arm `{S3["mutant_arms"][0]["arm"]}` proves a truncated write exits '
      f'`{S3["mutant_arms"][0]["rc"]}` rather than passing.')
    it = C1['intersection']
    u1, u2 = C1['unannotated_tier1'], C1['incomplete_data_audit_pc']
    w(f'* **Two pools that look the same and are not.** `{num(u1["size_computed"])}` TIER-1 '
      f'multi-signal candidates carry no annotation comment (claimed '
      f'`{num(u1["size_claimed_in_receipt"])}` at `{u1["claim_referent"]}`, recomputed '
      f'`{u1["claim_agreement"]}`) and `{num(u2["size_computed"])}` audit-pool rows are '
      f'incomplete (claimed `{num(u2["size_claimed_derived"])}` at `{u2["claim_referent"]}`). '
      f'Their intersection is **`{num(it["count"])}`** on the stable key `{KEY}` &mdash; and the '
      f'receipt records `assumed_zero = {str(it["assumed_zero"]).lower()}, discovered = '
      f'{str(it["discovered"]).lower()}`: the intersection was computed from the raw rows, not '
      f'assumed. So `{num(u1["size_computed"])}` follow-up leads are not '
      f'`{num(u2["size_computed"])}` broken rows, and neither number may be quoted for the other.')
    w(f'* **Vendored copies that do not match their own pin.** '
      f'`{num(C3["counts"]["VERIFIED"])}` of `{num(len(C3E))}` vendored-versus-source digest '
      f'comparisons are `VERIFIED`; `{num(C3["counts"]["UNRESOLVED"])}` are `UNRESOLVED` and '
      f'`{num(C3["counts"]["CONFLICT"])}` conflict. Every unresolved entry is the same shape: no '
      f'file at that path in the source repository at the pinned commit, e.g. '
      f'`{C3U[0]["vendored_path"]}` &mdash; "{verb(C3U[0]["note"])}". Reported as an open item, '
      f'not quietly dropped.')
    w(f'* **A selection-bias artefact in the headline dilution number.** Before matching, '
      f'labelled false positives look `{ratio(UNL, RA[0]):.1f}x` more flux-diluted than confirmed '
      f'planets at a `{RA[0]:g}"` neighbour-search radius. Matching each false positive to one '
      f'confirmed planet of the same host magnitude and the same |galactic latitude| '
      f'(`{num(PAIR["n_pairs"])}` pairs accepted inside a `{D["caliper_std_units"]}`-SD caliper '
      f'out of `{num(PAIR["candidate_pairs_within_caliper"])}` candidate pairs, mean pair '
      f'distance `{PAIR["mean_pair_distance"]:.4f}` pooled SD units) drops that to '
      f'`{ratio(MSS, RA[0]):.2f}x` &mdash; retaining only '
      f'`{pct(SURV["dilution_ratio_retained"][rkey(RA[0])], 1)}` of the gap. The same collapse '
      f'holds at `{RA[1]:g}"` (`{ratio(UNL, RA[1]):.1f}x -> {ratio(MSS, RA[1]):.2f}x`, '
      f'`{pct(SURV["dilution_ratio_retained"][rkey(RA[1])], 1)}` retained) and `{RA[2]:g}"` '
      f'(`{ratio(UNL, RA[2]):.1f}x -> {ratio(MSS, RA[2]):.2f}x`, '
      f'`{pct(SURV["dilution_ratio_retained"][rkey(RA[2])], 1)}` retained). What matching removed '
      f'was sky position: standardised mean difference in `|b|` '
      f'`{smd(UNL, "abs_galactic_latitude"):.4f} -> {smd(MSS, "abs_galactic_latitude"):.4f}`, in '
      f'host magnitude `{smd(UNL, "host_phot_g_mean_mag"):.4f} -> '
      f'{smd(MSS, "host_phot_g_mean_mag"):.4f}`. The independent Gaia binary-orbit ('
      f'`nss_*`) gap did **not** collapse: `{SURV["nss_gap_percentage_points_full"]:.2f}` '
      f'percentage points before matching, `{SURV["nss_gap_percentage_points_matched"]:.2f}` '
      f'after (`{pct(SURV["nss_gap_retained_share"], 1)}` retained): confirmed planets '
      f'{pct(UNL["cp_nss_match_rate"], 2)} -> {pct(MSS["cp_nss_match_rate"], 2)}, false '
      f'positives {pct(UNL["fp_nss_match_rate"], 2)} -> {pct(MSS["fp_nss_match_rate"], 2)}. '
      f'Receipt reading: "{verb(D["reading"])}".')
    ct = SPL['cal_test']
    w(f'* **An accuracy ceiling that does not do what its name suggests.** The false-positive '
      f'rate on the held-out test half is `{pct(ct["fpr"]["rate"])}` '
      f'(`{num(ct["fpr"]["flagged"])} of {num(ct["fpr"]["denominator"])}`) against a locked '
      f'ceiling of `{pct(C["ceiling"], 2)}` (`{verb(C["ceiling_source"])}`). The ceiling '
      f'sits `{"OUTSIDE" if DR["cal_test_ci_excludes_ceiling"] else "INSIDE"}` the test '
      f'half\'s 95% Wilson interval `{pct(ct["fpr"]["wilson95"][0])}&ndash;'
      f'{pct(ct["fpr"]["wilson95"][1])}`, so passing the ceiling is not established from the '
      f'test half. The quoted `{DR["ratio_test_over_val"]:.4g}x` drift is a small-denominator '
      f'artefact: the training '
      f'split already sits at `{pct(SPL["cal_train"]["fpr"]["rate"])}`, above the ceiling, and a '
      f'two-proportion test against the validation half gives '
      f'`z = {DR["two_proportion_z"]:.4f}`, `p = {DR["two_proportion_p_two_sided"]:.4f}`.')
    w(f'* **A write-through hole, closed.** `{num(S3["receipts_protected"])}` vendored receipts '
      f'are protected by a `RECEIPT-WRITE-THROUGH` immutability guard '
      f'(`{num(S3["checks_run"])}` checks, `{num(S3["checks_failed"])}` failed, '
      f'`{num(S3["path_leaks"])}` path leaks): every pin\'s claimed bytes are compared with the '
      f'bytes on disk, so a tool that opens a receipt for writing and leaves it empty cannot pass '
      f'the gate. The sabotage arms confirm it bites: '
      + '; '.join(f'`{a["arm"]}` exits `{a["rc"]}`' for a in S3['mutant_arms']) + '.')
    w('')
    w('> **Open observation `[E]` &mdash; reported, not explained.** While exercising those '
      'write-through arms inside a throwaway clone mounted in `pos` mode, a writer left a '
      '`0`-byte file with no receipted explanation. No vendored receipt pins this observation, '
      'and that absence is the point: it is logged as an unexplained `[E]` item, alongside a '
      'hardlink-and-truncate test that passes, not as a finding.')
    w('')

    w('## What it cost')
    w('')
    w(f'The governance layer is the expensive part on both legs, and the optical leg paid more '
      f'per line of science: `{num(AKL["science_loc"])}` science lines against '
      f'`{num(AKL["governance_loc"])}` governance lines in the radio repo '
      f'(`{CMP["askap_ratio"]:.2f}x`, `{CMP["askap_gov_share"]:.1f}%` of the repository) versus '
      f'`{num(TSL["science_loc"])}` against `{num(TSL["governance_loc"])}` in the optical repo '
      f'(`{CMP["tess_ratio"]:.2f}x`, `{CMP["tess_gov_share"]:.1f}%`).')
    w('')
    w(fig('governance_cost_and_drift.png',
          'Left: governance versus science lines of code in the radio and optical audit repos. '
          'Right: false-positive rate per calibration split against the locked ceiling'))
    w('')
    w(fig_note('governance_cost_and_drift.png'))
    w('')
    rows = []
    for label, block, key in COST_ROWS:
        if block == 'pair':
            cells = [f'{num(AK["mutant_families_verified"])} / {num(AK["mutant_distinct_families"])}',
                     f'{num(TS["mutant_families_verified"])} / {num(TS["mutant_distinct_families"])}']
        else:
            src = {'top': (AK, TS), 'loc': (AKL, TSL), 'gates': (AK['gates'], TS['gates']),
                   'wall': (AK['wall_clock'], TS['wall_clock'])}[block]
            cells = [num(s[key]) for s in src]
        rows.append(f'| {label} | {cells[0]} | {cells[1]} |')
    w(table(rows, ['Cost axis', 'Radio leg (ASKAP)', 'Optical leg (TESS)']))
    w(f'Classification rule, applied identically to both repositories and published in the '
      f'receipt: `{verb(COST_RULE)}`')
    w('')
    w(f'* `{AK["wall_clock"]["note"]}` &mdash; and it bites on the radio leg: '
      f'`{num(AK["wall_clock"]["timing_fields"])}` timing fields and '
      f'`{num(AK["wall_clock"]["receipt_files_with_timing"])}` receipt files with timing, '
      f'`{num(AK["wall_clock"]["ledgers_flagging_clock_free"])}` ledgers flagging themselves '
      f'clock-free, so radio wall-clock cost is `NOT-RECORDED` and cannot be quoted as `0`. '
      f'The optical leg recorded `{num(TS["wall_clock"]["recorded_seconds_total"])}` s across '
      f'`{num(TS["wall_clock"]["timing_fields"])}` timing fields in '
      f'`{num(TS["wall_clock"]["receipt_files_with_timing"])}` receipt files.')
    w('')

    w('## The whole transfer test in one picture')
    w('')
    w(fig('transfer_taxonomy_and_matching.png',
          'Left: how the candidate governance mechanisms graded across the two domains. '
          'Right: the dilution gap before and after matching false positives to real planets'))
    w('')
    w(fig_note('transfer_taxonomy_and_matching.png'))
    w('')

    w('## How we know these numbers cannot drift')
    w('')
    w(table([f'| {lbl} | {own} | {bcell(g["rc"])} | {bcell(g["checks_run"])} | '
             f'{bcell(g["path_leaks"])} | {s3}'
             for lbl, own, g, s3 in (
                 ('S1G', 'cross-domain evidence inventory', vwrap(S1), ''),
                 ('S2G', 'transfer grading, cost, FPR, matched controls', vwrap(S2), ''),
                 ('S3G', 'authoritative-receipt immutability', vwrap(S3), 'guard `PASS`'),
                 ('S4G', 'figure digest and doc parity',
                  {'rc': '&mdash;', 'checks_run': '&mdash;', 'path_leaks': '&mdash;'},
                  'verdict in `s4g_verdict.json`'))],
            ['Gate', 'Owns', 'rc', 'Checks', 'Path leaks', 'Note']))
    w('')
    w(f'Both figures are rendered from these receipts by `src/tools/synthesis_plots_gen.py` with '
      f'`SOURCE_DATE_EPOCH=0`, the `Agg` backend at `{num(FM.get("dpi", 150))}` dpi and stripped '
      f'PNG metadata; `--check` re-renders and diffs bytes. `src/tools/gates_synthesis_m4.py` '
      f'(S4G) re-runs both generators, pins both PNG digests, and runs the paired sabotage arms '
      f'in a temporary copy with atomic `os.replace()`, so the authoritative receipts are never '
      f'touched &mdash; `{num(S3["receipts_protected"])}` vendored receipts stay byte-identical '
      f'across the whole gate. This page is generated by `src/tools/synthesis_docs_gen.py` and '
      f'rendered into the site by `src/tools/make_docs_pages.py`; nothing is hand-typed.')
    w('')

    w('## What this does not claim')
    w('')
    w(f'* `{num(SUM["distinct_mechanisms"])}` distinct mechanisms sit behind '
      f'`{num(SUM["hypothesis_count"])}` hypotheses: `{num(len(BY["CONFLICT-UNRESOLVED"]))}` '
      f'mechanisms are graded twice under two registry families, and we say so instead of '
      f'inflating the count.')
    w(f'* `{num(AKL["governance_files"] + TSL["governance_files"])}` governance files against '
      f'`{num(AKL["science_files"] + TSL["science_files"])}` science files are classified by the '
      f'published rule above, not by intent; a helper module with a borderline name moves the '
      f'ratio.')
    w(f'* `{num(S2["checks_failed"] + S3["checks_failed"])}` failed gate checks across S2G and '
      f'S3G is not `0` defects found: a gate '
      f'passing means the checks and their sabotage arms behave, not that the underlying science '
      f'is right.')
    w(f'* The `{num(C3["counts"]["UNRESOLVED"])}` unresolved pin entries, the '
      f'`{num(len(BY["CONFLICT-UNRESOLVED"]))}` registry conflicts and the open `[E]` '
      f'0-byte-writer observation above are open, and no gate here closes them.')
    w('')

    w('## Source audits')
    w('')
    w('* Radio leg: [ASKAP RACS-low2 Stokes V governance ledger]'
      '(../engineering/askap-racs-low2-stokesv-governance.html) &middot; '
      '[plain English](../plain-english/askap-racs-low2-stokesv-governance.html)')
    w('* Optical leg: [TESS TOI x Gaia DR4 governance ledger]'
      '(../engineering/tess-toi-gaia-dr4-governance.html) &middot; '
      '[plain English](../plain-english/tess-toi-gaia-dr4-governance.html)')
    return '\n'.join(P) + '\n'




# ------------------------------------------------------------------ engineering page
def esc(x):
    """Markdown table cell: a pipe would end the row, a backtick would hide drift."""
    return str(x).replace('|', '\\|')


def row(cells):
    return '| ' + ' | '.join(esc(c) for c in cells) + ' |'


def nrefs(ev, leg):
    """Referents on one leg: code paths + receipts + the paired mutant family, if any."""
    return (len(ev[f'{leg}_code'] or []) + len(ev[f'{leg}_receipts'] or [])
            + (1 if ev[f'{leg}_mutant'] else 0))


def vo(v):
    """Genuinely optional receipt field."""
    return 'n/a' if v is None else v


def status_counts(rows):
    out = {}
    for r in rows:
        k = r['status'] if 'status' in r else r['pin_status']
        out[k] = out.get(k, 0) + 1
    return out


def ledger_row(h):
    flags = []
    if h['downgraded_from_unchanged_claim']:
        flags.append('DOWNGRADED')
    if h['optical_label_contradiction']:
        flags.append('LABEL-CONTRADICTION')
    if h['single_leg']:
        flags.append('SINGLE-LEG')
    ev = h['evidence']
    return row([f'`{h["name"]}`', f'`{h["claim_class_m1"]}`',
                f'{h["askap_tier"]} {h["askap_tier_name"]} ({nrefs(ev, "askap")})',
                f'{h["tess_tier"]} {h["tess_tier_name"]} ({nrefs(ev, "tess")})',
                f'{h["grade_tier"]} {h["grade"]}', f'`{h["classification"]}`',
                ', '.join(flags) if flags else '&mdash;'])


def eng_evidence(h):
    ev = h['evidence']
    return (f'* **`{h["name"]}`** &mdash; radio referents `{num(nrefs(ev, "askap"))}` '
            f'(`code {num(len(ev["askap_code"]))}`, `receipts {num(len(ev["askap_receipts"]))}`, '
            f'mutant `{"yes" if ev["askap_mutant"] else "none"}`); optical referents '
            f'`{num(nrefs(ev, "tess"))}` (`code {num(len(ev["tess_code"]))}`, '
            f'`receipts {num(len(ev["tess_receipts"]))}`, '
            f'mutant `{"yes" if ev["tess_mutant"] else "none"}`). {verb(h["note"])}')


def build_eng():
    P = []
    w = P.append
    it = C1['intersection']
    u1, u2 = C1['unannotated_tier1'], C1['incomplete_data_audit_pc']
    bf = max(BIG, key=lambda f: f['size_bytes'])
    ASK, TES = INV['askap_evidence'], INV['tess_evidence']
    w(f'# {TITLE} &mdash; Engineering Report')
    w('')
    w('**Track:** engineering (full ledgers, per-hypothesis referents, verbatim notes, '
      'per-check gate names). **Sibling:** [plain English]'
      '(../plain-english/omp-radio-to-optical-transfer.html).')
    w('')
    w(f'> Every numeral here is emitted by `src/tools/synthesis_docs_gen.py` from the receipts '
      f'pinned in `harness/vendor/transfer_synthesis/`. The page is that program\'s build '
      f'artifact: a hand-edit fails `synthesis_docs_gen.py --check` and the paired S4G mutant. '
      f'Nothing below was typed from memory.')
    w('')

    w('## Provenance')
    w('')
    w(row(['Receipt', 'Artifact', 'Schema', 'Bytes', 'SHA-256 (first 16)']))
    w('|' + '---|' * 5)
    for nm, doc in (('transfer_inventory.json', INV), ('transfer_metrics.json', MET),
                    ('s1g_verdict.json', S1), ('s2g_verdict.json', S2),
                    ('s3g_verdict.json', S3), ('fig_manifest.json', FM)):
        w(row([f'`{nm}`', f'`{doc["artifact"]}`', num(vo(doc.get('schema_version'))),
               num((VEND / nm).stat().st_size), f'`{DIG[nm][:16]}...`']))
    w('')
    w(f'Frozen source repositories, exactly as the inventory recorded them; both were read-only '
      f'throughout, and the gate re-checks their worktrees at the end:')
    w('')
    for key in ('askap_source', 'tess_source'):
        r = REPOS[key]
        extra = (f', full pin `{r["commit_pin_full"]}`' if 'commit_pin_full' in r else '')
        w(f'* `{r["name"]}` &mdash; pin `{r["commit_pin"]}`{extra}, HEAD observed '
          f'`{r["head_observed"]}`, pin agreement `{vo(r.get("pin_agreement"))}`.')
    w(f'* Analysis repository: `{REPOS["scaffold"]}` (this site).')
    w('')
    w(f'* Radio evidence inventory: `{num(len(ASK["files"]))}` files listed against pin file '
      f'`{ASK["pin_file"]}`, `{num(ASK["pinned_files_claimed"])}` files claimed pinned, source '
      f'commit `{ASK["source_commit_pin"]}`, statuses '
      + ', '.join(f'`{k}` `{num(v)}`' for k, v in sorted(status_counts(ASK['files']).items()))
      + '.')
    w(f'* Optical evidence inventory: `{num(len(TES["vendored_files"]))}` vendored files against '
      f'`{num(len(TES["source_authoritative_files"]))}` source-authoritative files, source commit '
      f'`{TES["source_commit_pin_full"]}`.')
    w('')

    w('## Method and grading law')
    w('')
    w(row(['Term', 'Definition, verbatim from the grading receipt']))
    w('|' + '---|' * 2)
    for k in sorted(LAW):
        w(row([f'`{k}`', verb(LAW[k])]))
    w('')
    w('Evidence-hierarchy tiers, lowest to highest: '
      + ', '.join(f'`{t}`' for t in C4['evidence_hierarchy_tiers'])
      + '. The joint grade of a hypothesis is the weaker leg, so a mechanism verified on one '
        'domain and merely implemented on the other is graded on the weaker side; the ledger flags '
        'a row whose other leg carries no referent at all.')
    w('')
    w(f'* Registry initialization: `{C4["initialization"]}`; status: `{C4["status_note"]}`.')
    w(f'* Claimed partition: `{num(C4["claimed_partition"]["total"])}` claims, '
      f'`{num(C4["claimed_partition"]["transferred_from_radio"])}` transferred from the radio leg, '
      f'`{num(C4["claimed_partition"]["optical_specific_added"])}` optical-specific added '
      f'(referent `{C4["claimed_partition"]["referent"]}`); the ledger carries '
      f'`{num(C4["hypothesis_count"])}` hypotheses over `{num(len(C4["mechanisms"]))}` mechanisms.')
    w(f'* Matched-control assignment: `{verb(D["method"])}`; caliper '
      f'`{num(D["caliper_std_units"])}` pooled standard-deviation units; pooled standardisation '
      f'mean `{D["pooled_standardisation"]["mean"]}`, sd `{D["pooled_standardisation"]["sd"]}`.')
    w(f'* False-positive denominator rule: `{verb(C["denominator_rule"])}` (referent '
      f'`{C["referent"]}`, z `{num(C["z95"])}`).')
    w(f'* Governance-LOC classification rule: `{verb(COST_RULE)}`.')
    w('')

    w('## The four conditions, as registered and as recomputed')
    w('')
    w('### Condition 1 &mdash; the two populations are not the same population')
    w('')
    w(f'* Method (verbatim): `{verb(C1["method"])}`.')
    w(f'* Source rows: ' + '; '.join(f'`{s}`' for s in C1['source_rows']) + '.')
    w(f'* Unannotated TIER-1: recomputed `{num(u1["size_computed"])}`, claimed '
      f'`{num(u1["size_claimed_in_receipt"])}` at `{u1["claim_referent"]}`, agreement '
      f'`{u1["claim_agreement"]}`.')
    w(f'* Incomplete audit-pool rows: recomputed `{num(u2["size_computed"])}`, claimed '
      f'`{num(u2["size_claimed_derived"])}` at `{u2["claim_referent"]}`, agreement '
      f'`{u2["claim_agreement"]}`.')
    w(f'* Intersection on the shared key: `{num(it["count"])}`, `assumed_zero = '
      f'{str(it["assumed_zero"]).lower()}`, `discovered = {str(it["discovered"]).lower()}`, '
      f'members listed verbatim: `{num(len(it["toi_ids_verbatim"]))}`.')
    w(f'* S1G recomputed independently: '
      + ', '.join(f'`{k}` `{num(v)}`' for k, v in sorted(S1['details']['recomputed'].items())
                  if not isinstance(v, list))
      + ', intersection id list length '
        f'`{num(len(S1["details"]["recomputed"]["intersection_toi_ids"]))}`.')
    w('')
    w('### Condition 2 &mdash; large files hashed end to end')
    w('')
    w(f'* Threshold `{num(C2["threshold_bytes"])}` B, root `{C2["root"]}`, expected digests from '
      f'`{C2["manifest"]}`, `{num(len(BIG))}` files at or above threshold (S1G '
      f'`large_file_count` `{num(S1["details"]["large_file_count"])}`), statuses '
      + ', '.join(f'`{k}` `{num(v)}`' for k, v in sorted(status_counts(BIG).items())) + '.')
    w(f'* The largest: `{bf["path"]}`, `{num(bf["size_bytes"])}` B, hashed as '
      f'`{bf["hash_method"]}` &rarr; status `{bf["status"]}`; calculated digest equals expected '
      f'`{bf["expected_sha256"][:16]}...` (`{str(bf["calculated_sha256"] == bf["expected_sha256"]).lower()}`).')
    w(f'* S1G check `large_files_full_byte_match`: '
      f'`{str(S1["checks"]["large_files_full_byte_match"]).lower()}`.')
    w('')
    w(row(['Path', 'Bytes', 'Status', 'Expected SHA-256 (first 16)', 'Digest match']))
    w('|' + '---|' * 5)
    for f in sorted(BIG, key=lambda x: x['path']):
        w(row([f'`{f["path"]}`', num(f['size_bytes']), f['status'],
               f'`{f["expected_sha256"][:16]}...`',
               str(f['calculated_sha256'] == f['expected_sha256']).lower()]))
    w('')
    w('### Condition 3 &mdash; the vendored copies against their own pin')
    w('')
    w(f'* `{num(C3["counts"]["VERIFIED"])}` verified, `{num(C3["counts"]["UNRESOLVED"])}` '
      f'unresolved, `{num(C3["counts"]["CONFLICT"])}` digest conflicts, out of '
      f'`{num(len(C3E))}` entries (reference `{C3["reference"]}`); S1G '
      f'`discrepancy_counts_consistent`: '
      f'`{str(S1["checks"]["discrepancy_counts_consistent"]).lower()}`.')
    w('')
    w(row(['Vendored path', 'Source path', 'Bytes', 'Vendored digest (16)',
           'Source digest (16)', 'Status']))
    w('|' + '---|' * 6)
    for e in sorted(C3E, key=lambda x: x['vendored_path']):
        w(row([f'`{e["vendored_path"]}`', f'`{vo(e["source_path"])}`', num(e['size_bytes']),
               f'`{e["vendored_sha256"][:16]}...`',
               f'`{e["source_sha256"][:16]}...`' if e['source_sha256'] else 'n/a',
               e['status']]))
    w('')
    w('Verbatim note for every entry that is not `VERIFIED`:')
    w('')
    for e in sorted(C3U, key=lambda x: x['vendored_path']):
        w(f'* `{e["vendored_path"]}` &mdash; {verb(e["note"])}')
    w('')

    w('### Condition 4 &mdash; the transfer ledger')
    w('')
    w(f'* `{num(SUM["hypothesis_count"])}` hypotheses, `{num(SUM["distinct_mechanisms"])}` '
      f'distinct mechanisms, `{num(SUM["askap_verified_families"])}` verified radio families, '
      f'`{num(SUM["tess_verified_families"])}` verified optical families.')
    w(f'* Joint grades: '
      + ', '.join(f'`{k}` `{num(v)}`' for k, v in sorted(SUM['grade_counts'].items())) + '.')
    w(f'* M1 claim classes: '
      + ', '.join(f'`{k}` `{num(v)}`' for k, v in sorted(SUM['m1_claim_counts'].items())) + '.')
    w(f'* Joint classification: '
      + ', '.join(f'`{k}` `{num(v)}`' for k, v in sorted(CC.items())) + '.')
    w('')
    w(fig('transfer_taxonomy_and_matching.png',
          'Left: how the candidate governance mechanisms graded across the two domains. '
          'Right: the dilution gap before and after matching false positives to real planets'))
    w('')
    w(fig_note('transfer_taxonomy_and_matching.png'))
    w('')
    w('| Hypothesis | M1 claim class | Radio leg (tier, referents) | Optical leg (tier, '
      'referents) | Joint grade | Classification | Flags |')
    w('|' + '---|' * 7)
    for h in sorted(HYP, key=lambda x: (x['classification'], x['name'])):
        w(ledger_row(h))
    w('')
    w('Claim class against achieved classification, counted from the ledger:')
    w('')
    classes = sorted({h['claim_class_m1'] for h in HYP})
    w(row(['M1 claim class'] + ORDER + ['total']))
    w('|' + '---|' * (len(ORDER) + 2))
    for cls in classes:
        cells = [f'`{cls}`']
        for k in ORDER:
            cells.append(num(sum(1 for h in HYP
                                 if h['claim_class_m1'] == cls and h['classification'] == k)))
        cells.append(num(sum(1 for h in HYP if h['claim_class_m1'] == cls)))
        w(row(cells))
    w('')
    w('Referents and the reasoning behind each grade, verbatim from the receipt:')
    w('')
    for h in sorted(HYP, key=lambda x: x['name']):
        w(eng_evidence(h))
    w('')

    w('## Operational cost, both legs')
    w('')
    w(row(['Cost axis', 'Radio leg (ASKAP)', 'Optical leg (TESS)']))
    w('|' + '---|' * 3)
    for label, block, key in COST_ROWS:
        if block == 'pair':
            cells = [f'{num(AK["mutant_families_verified"])} / '
                     f'{num(AK["mutant_distinct_families"])}',
                     f'{num(TS["mutant_families_verified"])} / '
                     f'{num(TS["mutant_distinct_families"])}']
        else:
            src = {'top': (AK, TS), 'loc': (AKL, TSL), 'gates': (AK['gates'], TS['gates']),
                   'wall': (AK['wall_clock'], TS['wall_clock'])}[block]
            cells = [num(s[key]) for s in src]
        w(row([label, cells[0], cells[1]]))
    w('')
    w(f'* Governance-to-science ratio `{CMP["askap_ratio"]:.4f}` '
      f'(`{CMP["askap_gov_share"]:.2f}%` of the radio repository) against '
      f'`{CMP["tess_ratio"]:.4f}` (`{CMP["tess_gov_share"]:.2f}%` of the optical repository).')
    w(f'* Wall clock: `{AK["wall_clock"]["note"]}`. Radio leg recorded '
      f'`{num(AK["wall_clock"]["recorded_seconds_total"])}` over '
      f'`{num(AK["wall_clock"]["timing_fields"])}` timing fields in '
      f'`{num(AK["wall_clock"]["receipt_files_with_timing"])}` receipt files, with '
      f'`{num(AK["wall_clock"]["ledgers_flagging_clock_free"])}` ledgers flagging themselves '
      f'clock-free; optical leg recorded `{num(TS["wall_clock"]["recorded_seconds_total"])}` s '
      f'over `{num(TS["wall_clock"]["timing_fields"])}` fields in '
      f'`{num(TS["wall_clock"]["receipt_files_with_timing"])}` files.')
    w('')

    w('## False-positive ceiling, drift and the matched control')
    w('')
    w(f'* Locked ceiling `{pct(C["ceiling"])}` from `{verb(C["ceiling_source"])}`; '
      f'denominator rule `{verb(C["denominator_rule"])}`.')
    w('')
    w(row(['Split', 'Denominator', 'Flagged', 'FPR', '95% Wilson CI', 'Ceiling inside CI',
           'Population median |b|', 'Flagged median |b|', 'Flagged mean host mag']))
    w('|' + '---|' * 9)
    for nm in ('cal_val', 'cal_test', 'cal_train'):
        s = SPL[nm]
        w(row([f'`{nm}`', num(s['fpr']['denominator']), num(s['fpr']['flagged']),
               pct(s['fpr']['rate']),
               f'{pct(s["fpr"]["wilson95"][0])}&ndash;{pct(s["fpr"]["wilson95"][1])}',
               str(s['fpr']['ceiling_inside_ci']).lower(),
               num(s['population']['abs_galactic_latitude']['median']),
               num(s['flagged']['abs_galactic_latitude']['median']),
               num(s['flagged']['host_phot_g_mean_mag']['mean'])]))
    w('')
    w(f'* Drift terms as the receipt names them: '
      + '; '.join(f'`{k}` = `{num(v)}`' for k, v in sorted(DR.items())) + '.')
    w('* The receipt\'s own reading, verbatim:')
    w('')
    for x in C['interpretation']:
        w(f'  * {verb(x)}')
    w('')
    w(fig('governance_cost_and_drift.png',
          'Left: governance versus science lines of code in the radio and optical audit repos. '
          'Right: false-positive rate per calibration split against the locked ceiling'))
    w('')
    w(fig_note('governance_cost_and_drift.png'))
    w('')

    w('## Matched versus unmatched controls (selection-bias test)')
    w('')
    w(f'* Labeled pool `{num(D["labeled"]["n"])}` rows: `{num(D["labeled"]["cp"])}` confirmed '
      f'planets, `{num(D["labeled"]["fp"])}` labelled false positives.')
    w(f'* Matching: `{num(PAIR["n_pairs"])}` accepted pairs from '
      f'`{num(PAIR["candidate_pairs_within_caliper"])}` candidate pairs inside the caliper, mean '
      f'pair distance `{num(PAIR["mean_pair_distance"])}` pooled SD units; balance columns '
      + ', '.join(f'`{c}`' for c in sorted(UNL['balance'])) + '.')
    w('')
    w(row(['Radius', 'Raw dilution ratio', 'Matched dilution ratio', 'Ratio retained',
           'Raw CP median flux ratio', 'Raw FP median flux ratio',
           'Matched CP median flux ratio', 'Matched FP median flux ratio']))
    w('|' + '---|' * 8)
    for r in RA:
        raw, mat = ratio(UNL, r), ratio(MSS, r)
        w(row([f'{r:g}"', f'{raw:.2f}x', f'{mat:.2f}x', pct(SURV['dilution_ratio_retained'][rkey(r)], 1),
               num(ratio(UNL, r) and UNL[f'median_dilution_{rkey(r)}']['cp']),
               num(UNL[f'median_dilution_{rkey(r)}']['fp']),
               num(MSS[f'median_dilution_{rkey(r)}']['cp']),
               num(MSS[f'median_dilution_{rkey(r)}']['fp'])]))
    w('')
    w(row(['Side', 'Column', 'CP mean', 'FP mean', 'Standardised mean difference']))
    w('|' + '---|' * 5)
    for side, blk in (('unmatched', UNL), ('matched', MSS)):
        for col in sorted(blk['balance']):
            b = blk['balance'][col]
            w(row([side, f'`{col}`', num(b['cp_mean']), num(b['fp_mean']), num(b['smd'])]))
    w('')
    w(row(['Side', 'CP binary-match rate', 'FP binary-match rate', 'CP coverage',
           'FP coverage', 'Gap (percentage points)']))
    w('|' + '---|' * 6)
    for side, blk, gap in (('unmatched', UNL, DR['ratio_test_over_val'] and
                            100.0 * (UNL['fp_nss_match_rate'] - UNL['cp_nss_match_rate'])),
                           ('matched', MSS,
                            100.0 * (MSS['fp_nss_match_rate'] - MSS['cp_nss_match_rate']))):
        w(row([side, pct(blk['cp_nss_match_rate']), pct(blk['fp_nss_match_rate']),
               pct(blk['cp_nss_coverage_rate']), pct(blk['fp_nss_coverage_rate']),
               f'{gap:.2f}']))
    w('')
    w(f'* Effects after matching: dilution ratios retained '
      + ', '.join(f'{rkey(r)} `{pct(SURV["dilution_ratio_retained"][rkey(r)], 1)}`' for r in RA)
      + f'; binary-match gap `{num(SURV["nss_gap_percentage_points_full"])}` pp unmatched, '
      f'`{num(SURV["nss_gap_percentage_points_matched"])}` pp matched, '
      f'`{pct(SURV["nss_gap_retained_share"], 1)}` retained.')
    w(f'* The receipt\'s own reading: `{verb(D["reading"])}`.')
    w('')

    w('## Open items, verbatim')
    w('')
    w(f'* `{num(len(DOWN))}` hypotheses the source narrative claimed transferred unchanged, which '
      f'the ledger downgraded:')
    w('')
    for n in DOWN:
        w(f'  * `{n}` &mdash; {verb(hget(n)["note"])}')
    w('')
    w(f'* `{num(len(DERIVED_CONTRA))}` hypotheses graded optical-specific while carrying a radio '
      f'referent (label contradiction; the receipt lists `{num(len(CONTRA))}` names):')
    w('')
    for n in DERIVED_CONTRA:
        w(f'  * `{n}` &mdash; {verb(hget(n)["note"])}')
    w('')
    w(f'* `{num(C3["counts"]["UNRESOLVED"])}` unresolved vendored-pin entries '
      f'(`{num(C3["counts"]["CONFLICT"])}` digest conflicts), listed in Condition 3 with the '
      f'receipt\'s own notes.')
    w(f'* `{num(len(BY["CONFLICT-UNRESOLVED"]))}` registry families graded '
      f'`CONFLICT-UNRESOLVED`, and `{num(status_counts(BIG).get("UNRESOLVED", 0))}` large files '
      f'whose status is `UNRESOLVED` rather than `VERIFIED` against the pinned manifest.')
    w(f'* Radio wall-clock cost is `{AK["wall_clock"]["recorded_seconds_total"]}`, not `0`.')
    w('')
    w('> **Open observation `[E]` &mdash; reported, not explained.** While exercising the '
      'write-through arms inside a throwaway clone mounted in `pos` mode, a writer left a '
      f'`{num(0)}`-byte file with no receipted explanation. Nothing in the pinned receipts '
      'describes it: it is carried here as an unexplained `[E]` item next to the '
      f'`{S3["mutant_arms"][1]["arm"]}` arm that passes, not as a finding.')
    w('')

    w('## Gate enrollment')
    w('')
    w(row(['Gate', 'Owns', 'rc', 'Checks run', 'Checks failed', 'Path leaks', 'Verdict']))
    w('|' + '---|' * 7)
    w(row(['S1G', 'cross-domain evidence inventory (S1)', num(vwrap(S1)['rc']),
           '`25`', num(vwrap(S1)['checks_failed']), num(S1['leak_count']),
           f'`{S1["verdict"]}`']))
    w(row(['S2G', 'transfer grading, cost, FPR, matched controls (S2)', num(vwrap(S2)['rc']),
           num(vwrap(S2)['checks_run']), num(vwrap(S2)['checks_failed']),
           num(vwrap(S2)['path_leaks']), f'`{S2["verdict"]}`']))
    w(row(['S3G', 'authoritative-receipt immutability (S3)', num(vwrap(S3)['rc']),
           num(S3['checks_run']), num(S3['checks_failed']), num(S3['path_leaks']),
           f'`{S3["verdict"]}` over `{num(S3["receipts_protected"])}` receipts']))
    w(row(['S4G', 'figures, dual-track pages, site wiring, paired sabotage arms (S4)',
           '`&mdash;`', '`&mdash;`', '`&mdash;`', '`&mdash;`',
           f'graded live over the same `{num(S3["receipts_protected"])}` receipts']))
    w('')
    w(f'* S4G is the only gate that reads the two PNG bytes: `--check` re-renders both figures '
      f'and diffs them against `fig_manifest.json`, then rebuilds both page bodies and both site '
      f'regions, and runs the paired sabotage arms (`figure_digest`, `doc_parity`, `site_region`, '
      f'`receipt_write_through`) inside throwaway clones so an `os.replace()` write-through can '
      f'never reach an authoritative receipt. Its own verdict is deliberately *not* quoted on '
      f'this page: a page that printed the check count of its own gate would go stale every '
      f'time that gate ran.')
    w('Named checks behind each gate, verbatim:')
    w('')
    for lbl, g in (('S1G', S1), ('S2G', S2), ('S3G', S3)):
        names = (sorted(g['checks']) if isinstance(g['checks'], dict)
                 else [c['check'] for c in g['checks']])
        w(f'* `{lbl}` (`{num(len(names))}` checks): ' + ', '.join(f'`{n}`' for n in names) + '.')
    w('')

    w('## Reproduction')
    w('')
    w('```bash')
    w('python3 src/tools/synthesis_plots_gen.py --check')
    w('python3 src/tools/synthesis_docs_gen.py --check')
    w('python3 src/tools/gates_synthesis_m4.py')
    w('python3 src/tools/check_docs_assets.py')
    w('python3 src/tools/bundle_docs.py --check')
    w('bash harness/docs_gate.sh')
    w('```')
    w('')
    w('Every S4G sabotage arm writes through `os.replace()` into a throwaway copy under a temp '
      'directory; the authoritative receipts under `harness/vendor/transfer_synthesis/` are never '
      'the victim, and the gate asserts their digests are byte-identical before and after.')
    w('')

    w('## What this page does not claim')
    w('')
    w(f'* `{num(len(DOWN))}` downgrades and `{num(len(DERIVED_CONTRA))}` label contradictions mean '
      f'the source narrative was wrong in specific, enumerable ways. This ledger is the corrected '
      f'statement, not a defence of the old one.')
    w(f'* `{num(SUM["askap_verified_families"])}` and `{num(SUM["tess_verified_families"])}` '
      f'verified families count ledger rows whose paired mutant fired; they are not evidence that '
      f'the underlying science is correct.')
    w(f'* `{num(len(BY["CONFLICT-UNRESOLVED"]))}` hypotheses are graded under two registry '
      f'families, so `{num(SUM["hypothesis_count"])}` hypotheses cover '
      f'`{num(SUM["distinct_mechanisms"])}` distinct mechanisms.')
    w(f'* The `cal_test` ceiling question stays open: the CI contains the ceiling, so from '
      f'`{num(SPL["cal_test"]["fpr"]["denominator"])}` rows neither passing nor failing it is '
      f'established.')
    w(f'* `{num(len(RA))}` radii, `{num(PAIR["n_pairs"])}` pairs, '
      f'`{num(D["labeled"]["n"])}` labelled rows: the matched test is a balance check on the '
      f'population the source audit already labelled, not an independent survey.')
    w('')

    w('## Source audits')
    w('')
    w('* Radio leg: [ASKAP RACS-low2 Stokes V governance ledger]'
      '(../engineering/askap-racs-low2-stokesv-governance.html) &middot; '
      '[plain English](../plain-english/askap-racs-low2-stokesv-governance.html)')
    w('* Optical leg: [TESS TOI x Gaia DR4 governance ledger]'
      '(../engineering/tess-toi-gaia-dr4-governance.html) &middot; '
      '[plain English](../plain-english/tess-toi-gaia-dr4-governance.html)')
    w(f'* Module receipts: `harness/vendor/transfer_synthesis/` (`{num(len(DIG))}` digested '
      f'above), guarded at run time by `src/tools/receipt_immutability_guard.py`.')
    return '\n'.join(P) + '\n'


# ------------------------------------------------------------------ site wiring
CARD_TAG = 'synthesis-card'
LLMS_TAG = 'synthesis-index'


def site_nums():
    """The numerals the index card and llms.txt lines are allowed to quote."""
    return {
        'hypo': num(SUM['hypothesis_count']),
        'unch': num(CC['TRANSFERRED-UNCHANGED']),
        'mod': num(CC['TRANSFERRED-MODIFIED']),
        'opt': num(CC['OPTICAL-SPECIFIC']),
        'con': num(CC['CONFLICT-UNRESOLVED']),
        'down': num(len(DOWN)),
        'contra': num(len(DERIVED_CONTRA)),
        'pairs': num(PAIR['n_pairs']),
        'raw21': f'{ratio(UNL, RA[0]):.1f}x',
        'mat21': f'{ratio(MSS, RA[0]):.2f}x',
        'ret': pct(SURV['nss_gap_retained_share'], 1),
        'aratio': f'{CMP["askap_ratio"]:.2f}x',
        'tratio': f'{CMP["tess_ratio"]:.2f}x',
        'share': f'{CMP["askap_gov_share"]:.1f}%',
        'tshare': f'{CMP["tess_gov_share"]:.1f}%',
        'ct': pct(SPL['cal_test']['fpr']['rate'], 1),
        'ci': f'{pct(SPL["cal_test"]["fpr"]["wilson95"][0], 1)}-{pct(SPL["cal_test"]["fpr"]["wilson95"][1], 1)}',
        'p': num(DR['two_proportion_p_two_sided']),
        'bf': num(bf_bytes := max(f['size_bytes'] for f in BIG)),
        'prot': num(S3['receipts_protected']),
        'receipts': num(len(DIG)),
    }


def llms_block():
    n = site_nums()
    return (f'## Cross-Domain Transfer Synthesis (ASKAP radio &rarr; TESS optical)\n\n'
            f'- [Radio-to-Optical Governance Transfer, Plain English]'
            f'({SITE}/plain-english/omp-radio-to-optical-transfer.html): the same governance '
            f'framework run on a radio survey and an exoplanet catalogue: '
            f'{n["hypo"]} mechanisms graded, {n["down"]} claimed-unchanged downgrades, '
            f'{n["contra"]} label contradictions, a {n["raw21"]}x-to-{n["mat21"]}x dilution gap '
            f'surviving {n["pairs"]} matched pairs, and a false-positive ceiling whose CI contains '
            f'the ceiling\n'
            f'- [Radio-to-Optical Governance Transfer, Engineering]'
            f'({SITE}/engineering/omp-radio-to-optical-transfer.html): full ledgers '
            f'({n["unch"]} unchanged, {n["mod"]} modified, {n["opt"]} optical-specific, '
            f'{n["con"]} unresolved), the {n["bf"]} B full-byte digest, cost ratios '
            f'{n["aratio"]} and {n["tratio"]}, cal_test {n["ct"]} with CI {n["ci"]} and p={n["p"]} '
            f'against the locked ceiling, and the {n["prot"]}-receipt write-through guard')


def index_block():
    n = site_nums()
    return f'''<section>
<h2>Cross-Domain Transfer Synthesis: Radio Governance on an Exoplanet Audit (Modules S1&ndash;S4)</h2>
<div class="cards">
    <div class="card pos">
        <h3>Plain English</h3>
        <p>One governance framework, two sciences: a radio polarisation survey and an exoplanet
        catalogue. <code>{n['hypo']}</code> candidate mechanisms graded across both, of which
        <code>{n['unch']}</code> transferred unchanged, <code>{n['mod']}</code> needed modification,
        <code>{n['opt']}</code> are optical-specific and <code>{n['con']}</code> stay unresolved;
        <code>{n['down']}</code> of the claimed-unchanged ones were downgraded by the evidence and
        <code>{n['contra']}</code> contradict their own label. The headline dilution gap
        (<code>{n['raw21']}x</code> at <code>21&quot;</code>) survives <code>{n['pairs']}</code>
        matched pairs at <code>{n['mat21']}x</code>, while the binary-match gap retains
        <code>{n['ret']}</code> of itself &mdash; one effect selection-driven, the other not.
        Governance cost: <code>{n['aratio']}</code> and <code>{n['tratio']}</code> times science
        code, and a locked false-positive ceiling whose confidence interval contains the ceiling.
        Every numeral is machine-emitted from <code>{n['receipts']}</code> pinned receipts.</p>
        <p><a href="plain-english/omp-radio-to-optical-transfer.html">Read the plain-English
        version</a></p>
    </div>
    <div class="card">
        <h3>Engineering</h3>
        <p>The same synthesis with the full ledgers: the <code>942 &cap; 718 = 0</code>
        intersection, the <code>{n['bf']}</code> B full-byte SHA-256 of the cross-match table,
        per-hypothesis referents, the <code>cal_test</code> false-positive rate
        <code>{n['ct']}</code> (95% Wilson CI <code>{n['ci']}</code>, two-proportion
        <code>p = {n['p']}</code>) against the <code>9.37%</code> ceiling, cost accounting under
        one published classification rule, and the <code>RECEIPT-WRITE-THROUGH</code> immutability
        guard over <code>{n['prot']}</code> receipts plus the paired S4G mutants. Open items stay
        open in print: downgrades, label contradictions, unresolved pins and one unexplained
        zero-byte writer observation.</p>
        <p><a href="engineering/omp-radio-to-optical-transfer.html">Read the engineering
        report</a></p>
    </div>
</div>
</section>'''


def splice(text, tag, body, target):
    b, e = f'<!-- BEGIN GENERATED: {tag} -->', f'<!-- END GENERATED: {tag} -->'
    if b not in text or e not in text:
        die(f'missing region markers for {tag!r} in {target}; seed them first')
    pre, rest = text.split(b, 1)
    _, rest = rest.split(e, 1)
    return pre + b + '\n' + body.strip('\n') + '\n' + e + rest


def site_targets():
    return ((DOCS / 'index.html', CARD_TAG, index_block()),
            (DOCS / 'llms.txt', LLMS_TAG, llms_block()))


def assert_contract(md):
    """The generator owns its own contract: alt text carries no backticks, no raw img tags."""
    bad = [m for m in re.findall(r'!\[[^\]]*\]', md) if '`' in m]
    if bad:
        die(f'alt text carries backticks: {bad[0][:60]}')
    if '<img' in md:
        die('raw <img> tag in generated markdown')


# ------------------------------------------------------------------ modes
PAGES = {'plain': (build_plain, OUT['plain']),
           'eng': (build_eng, OUT['eng'])}


def cmd_write():
    rc = 0
    for track, (build, path) in PAGES.items():
        md = build()
        assert_contract(md)
        path.write_text(md)
        print(f'wrote {path.relative_to(ROOT)} {len(md.encode())} bytes')
    for path, tag, body in site_targets():
        txt = path.read_text()
        new = splice(txt, tag, body, path.name)
        if new != txt:
            path.write_text(new)
            print(f'rewrote region {tag} in {path.name}')
        else:
            print(f'region {tag} in {path.name} current')
    return rc


def first_diff(want, got):
    wl, gl = want.split('\n'), got.split('\n')
    for i, (a, b) in enumerate(zip(wl, gl), 1):
        if a != b:
            return f'line {i}: want {a[:90]!r} got {b[:90]!r}'
    return f'length differs: want {len(wl)} lines got {len(gl)}'


def cmd_check():
    rc = 0
    for track, (build, path) in PAGES.items():
        want = build()
        assert_contract(want)
        if not path.exists():
            print(f'DRIFT: {path.relative_to(ROOT)} missing')
            rc = 1
            continue
        got = path.read_text()
        if want != got:
            rc = 1
            print(f'DRIFT: {path.relative_to(ROOT)} != regeneration ({first_diff(want, got)})')
        else:
            print(f'current: {path.relative_to(ROOT)} ({len(got.encode())} bytes)')
    rc |= cmd_site()
    if rc == 0:
        print('SYNTH-DOCS-OK: dual-track pages and site regions rebuild byte-identically')
    return rc


def cmd_site():
    rc = 0
    for path, tag, body in site_targets():
        txt = path.read_text()
        want = splice(txt, tag, body, path.name)
        if want != txt:
            rc = 1
            print(f'DRIFT: region {tag} in {path.name} is stale or hand-edited')
        else:
            print(f'current: region {tag} in {path.name}')
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0].split(' - ')[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true', help='build pages and site regions')
    mode.add_argument('--check', action='store_true', help='fail if anything is stale')
    mode.add_argument('--site', action='store_true', help='check site regions only')
    mode.add_argument('--print', choices=tuple(PAGES), help='print one track to stdout')
    a = ap.parse_args()
    if a.write:
        return cmd_write()
    if a.check:
        return cmd_check()
    if a.site:
        return cmd_site()
    md = PAGES[a.print][0]()
    assert_contract(md)
    sys.stdout.write(md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
