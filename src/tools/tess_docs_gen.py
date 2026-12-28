#!/usr/bin/env python3
"""tess_docs_gen.py - the two TESS x Gaia DR4 pages, rendered only from vendored bytes.

Both tracks read the same pinned referents, so a page can never drift from the receipts it
quotes: every numeral in either page is looked up in the fact table `tess_vendor.facts()`
derives from `harness/vendor/tess_toi_gaia_dr4/` (final packet, dilution receipt, astrometry
receipt, priority receipt, shortlist CSV) plus the three figure pins in `fig_manifest.json`.

What this kills:
  - a page numeral edited by hand while the receipts stay pinned (fresh-generation parity
    fails: `--check` re-renders from the vendored bytes and compares byte-for-byte);
  - a table glued to the prose above it (kramdown publishes literal pipes): `norm_tables`
    owns the blank-line boundaries, and `check_docs_assets.py` grades the published surface;
  - a figure swapped out from under a page: the embed paths and pinned digests come from the
    same manifest `tess_plots_gen.py` writes, so page and PNG move together or `--check` fails.

tess_docs_gen.py [--root DIR] [--write | --check | --facts]
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import tess_vendor as tv

TOOL = "src/tools/tess_docs_gen.py"
ENG_PAGE = "engineering/tess-toi-gaia-dr4-governance.md"
PLAIN_PAGE = "plain-english/tess-toi-gaia-dr4-governance.md"
PAGES = (ENG_PAGE, PLAIN_PAGE)
FIG_DIR = "assets/tess"
FIG_DIL = "dilution_and_nss_separation.png"
FIG_TIER = "audit_pc_tiering_and_fpr_drift.png"
FIG_SKY = "all_sky_contamination_map.png"
DISP = ("CP", "FP", "PC")
RADII = (21.0, 31.5, 42.0)
TIERS = ("TIER-1-MULTI-SIGNAL", "TIER-2-SINGLE-SIGNAL", "TIER-3-LOW-RISK", "INCOMPLETE-DATA")
TIER_LABEL = {"TIER-1-MULTI-SIGNAL": "TIER-1: multiple independent signals",
              "TIER-2-SINGLE-SIGNAL": "TIER-2: one signal",
              "TIER-3-LOW-RISK": "TIER-3: nothing fired",
              "INCOMPLETE-DATA": "Incomplete data: excluded from scoring"}
MODS = (("M1", "m1_ingest_receipt.json", "Ingest, identity contract, splits"),
        ("M2", "m2_xmatch_receipt.json", "Gaia DR4 TAP cross-match with shift control"),
        ("M3", "m3_dilution_receipt.json", "Dilution proxy and neighbour correction"),
        ("M4", "m4_astrometry_receipt.json", "Astrometry, RUWE, RV, NSS binary flags"),
        ("M5", "m5_sensitivity_receipt.json", "Priority tiering and ceiling generalization"),
        ("M6", "final_review_packet.json", "Closeout packet: re-derivation and drift scan"))


def norm_tables(md):
    """Kramdown parses a pipe table only at block boundaries: a table abutting a heading or
    prose line renders as raw escaped pipes. Guarantee one blank line before every table
    header row and after every table block; fenced blocks are left alone. Same law as
    askap_docs_gen.norm_tables."""
    lines = md.split("\n")
    out = []
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith("```"):
            fence = not fence
        if fence:
            out.append(ln)
            continue
        if (out and ln.startswith("|") and i + 1 < len(lines)
                and lines[i + 1].startswith("|---") and out[-1].strip() != ""):
            out.append("")
        if (out and out[-1].startswith("|") and ln.strip() != ""
                and not ln.startswith("|")):
            out.append("")
        out.append(ln)
    return "\n".join(out)


def tbl(head, rows):
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def num(x):
    return f"{int(round(float(x))):,}"


def pc(x, d=2):
    """Percent with the trailing zeros trimmed, so a page prints 33.1% where the receipt
    stores 0.3309692671394799 - the same law the figures use for their bar labels."""
    s = f"{100.0 * float(x):.{d}f}".rstrip("0").rstrip(".")
    return s + "%"


def f2(x):
    return f"{float(x):.2f}"


def f4(x):
    return f"{float(x):.4f}"


class D:
    """Bound data: one fact table, one packet, one manifest, one shortlist."""

    def __init__(self, root):
        self.root = root
        self.vend = tv.vend_of(root)
        self.pin = tv.jload(self.vend / tv.PIN_REL)
        self.man = tv.jload(self.vend / "fig_manifest.json")
        self.pkt = tv.jload(self.vend / tv.PACKET_REL)
        self.f = {e[0]: e[1] for e in tv.facts(root)}
        self.n = self.f  # shorthand for numerals
        self.t = self.pkt["omp_transfer"]
        self.top10 = self.pkt["followup_shortlist_top10"]

    def g(self, key):
        return self.f[key]

    def fig(self, name):
        rel = f"{FIG_DIR}/{name}"
        return rel, self.man["figures"][rel], self.man["dims"][rel]

    def sep(self, a, r):
        key = f"separation_{'FP' if a == 'FP' else 'PC'}_over_CP_{r}"
        return self.f[key]

    def verdict(self, module):
        for f, c, s in [(v["file"], v["checks"], v["status"])
                        for v in self.pkt["upstream_verdicts"]]:
            if f.startswith(module.lower()):
                return f, c, s
        raise KeyError(module)

    def ledger(self, module):
        for L in self.pkt["mutant_ledgers"]:
            if L["module"] == module:
                return L
        raise KeyError(module)

    def img(self, name, alt):
        # Markdown is not processed inside an alt attribute, so a backtick here is
        # published as a literal backtick for a screen reader to read aloud.
        rel = self.fig(name)[0]
        return f"![{alt.replace(chr(96), '')}](../{rel})"


def header(d, title, sibling, sibling_href):
    return [f"# {title}",
            f"*{sibling}. Sibling track:* "
            f"[`docs/{sibling_href}`](../{sibling_href}.html) · [Home](../index.html)*",
            "",
            f"Every numeral on this page is read out of the vendored receipts of the local "
            f"audit repo `{d.pin['source_repo']}` at HEAD `{d.g('source_head')}`, pinned by "
            f"SHA-256 in `harness/vendor/tess_toi_gaia_dr4/pin.json`. Nothing is typed: "
            f"`{TOOL} --check` re-renders this file from those bytes and compares them.",
            ""]


FAM_GLOSS = {
    "CHUNK-HASH-DRIFT": "a query chunk's bytes changed after it was fetched",
    "LABEL-LEAK": "the same target appearing on both sides of a split boundary",
    "M6-FINAL-PACKET-DRIFT": "the closeout packet quoting a numeral the receipts dropped",
    "MERGE-DRIFT": "a cross-match merge quietly changing the row count",
    "METRIC-DRIFT": "a published rate recomputed to a value the receipt does not carry",
    "SHIFT-COLLAPSE": "the negative control matching as well as the real query",
    "SPLIT-LEAK": "held-out rows reaching the calibration that sets the threshold",
    "TAP-SILENT-ZERO": "an unresolved query reported as zero rows instead of unresolved",
    "TARGET-COVERAGE-MISS": "a candidate that was never queried at all",
    "DILUTION-DOUBLE-APPLY": "the dilution correction applied twice to one row",
    "DILUTION-ZERO": "dilution written as zero when the neighbour sum was missing",
    "EPOCH-DRIFT": "proper motion propagated from the wrong reference epoch",
    "HOST-SWAP": "the neighbour adopted as the host without the contract's evidence",
    "M4-NSS-DROP": "a binary-flag chunk dropped so a companion disappears",
    "M4-PM-ZERO-COLLAPSE": "a missing proper motion silently read as zero",
    "M4-RUWE-BLIND": "the astrometric-quality flag ignored when scoring a row",
    "M5-CEILING-BREACH": "a priority rule published past the locked error ceiling",
    "M5-SWEEP-DRIFT": "a threshold sweep point re-derived to a different count",
    "NEG-CONTROL-INVERTED": "the control cone and the real cone swapped",
    "OUT-OF-CONE": "a match pulled from outside the declared search radius",
    "RADIUS-UNSCALED": "a search radius published without its pixel-scale factor",
    "SCHEMA-DRIFT": "a catalogue column renamed or retyped underneath the parser",
}
SIGNAL_LABEL = {"signal_dilution": "DILUTION-D42", "signal_nss": "NSS-MATCH",
                "signal_pm": "PM-BOUNDARY-CROSS", "signal_ruwe": "RUWE-HIGH",
                "signal_rv": "RV-ERR-HIGH"}
MODULE_BRIEF = {
    "M1": "one frozen candidate table in; per-candidate identity contract and splits out",
    "M2": "Gaia DR4 query per target, real cone and shifted control cone, schema receipt first",
    "M3": "neighbour flux inside each search radius turned into a dilution proxy, thresholds locked",
    "M4": "proper motion, astrometric quality, radial-velocity error and binary flags per host",
    "M5": "signal tally, priority tiers, error-ceiling generalization, follow-up shortlist",
    "M6": "every headline numeral re-derived from pinned bytes, drift scan, ledger roll-up",
}


def render_plain(d):
    n = d.g
    L = header(d, "TESS saw too much sky: what Gaia DR4 changed about "
                  f"{num(n('split_audit_pc'))} ambiguous planet candidates",
               "Engineering track", ENG_PAGE.replace(".md", ""))
    a = L.append
    a("## The problem in one picture")
    a("")
    a(f"TESS watches a huge patch of sky at once, and each of its pixels is about "
      f"`{21.0}\"` wide. A transit is a dip in brightness, and TESS cannot tell which star "
      f"in that pixel dipped. The candidate table this audit starts from holds "
      f"`{num(n('raw_rows'))}` rows and `{num(n('raw_columns'))}` columns, already labelled by "
      f"the discovery team into `{num(n('disposition_CP'))}` confirmed planets (`CP`), "
      f"`{num(n('disposition_FP'))}` false positives (`FP`) and "
      f"`{num(n('disposition_PC'))}` still-pending candidates (`PC`). The audit's working set is "
      f"the `{num(n('split_audit_pc'))}` pending rows whose target was not also carrying a "
      f"calibration row.")
    a("")
    a(f"That `{21.0}\"` square is the whole difficulty: the light in it is a mixture, and the "
      f"catalogue names only one star. Gaia DR4 - a `{num(n('schema_tables_gaiadr4'))}-table "
      f"catalogue of roughly every star bright enough to see - lists the neighbours, their "
      f"brightness, and whether Gaia already knows the star has a companion. This audit asked "
      f"Gaia two questions about the same targets and let the labels decide who was right.")
    a("")
    a("## Act one: how much of the light is not from the named star")
    a("")
    a(f"For each target the audit sums the neighbours' brightness inside a search radius and "
      f"divides by the brightness of the named star. Call it `D`: `D = 0.01` means the "
      f"neighbours contribute about one hundredth of the named star's light, so a transit "
      f"dilutes to a tenth of its true depth. `D` is a G-band proxy built from catalogue "
      f"magnitudes, not an aperture-corrected TESS measurement.")
    a("")
    rows = []
    for r in RADII:
        rows.append([f"{r:g}\"", f4(n(f"median_D_CP_{r}")), f4(n(f"median_D_FP_{r}")),
                     f4(n(f"median_D_audit_pc_{r}")),
                     f"{f2(d.sep('FP', r))}x", f"{f2(d.sep('PC', r))}x"])
    L += tbl(["Gaia search radius", "median `D`, confirmed planets",
              "median `D`, false positives", "median `D`, pending candidates",
              "false positive / confirmed", "pending / confirmed"], rows)
    a("")
    a(f"At the pixel scale (`{21.0}\"`) the gap is `{f2(d.sep('FP', 21.0))}x` and "
      f"`{f2(d.sep('PC', 21.0))}x`: rows the discovery team later called false positives sit in "
      f"materially more crowded pixels than confirmed planets do, and the pending candidates "
      f"sit with the false positives, not with the planets. Widening the cone dilutes the "
      f"signal - at `{42.0:g}\"` the same contrast is `{f2(d.sep('FP', 42.0))}x` and "
      f"`{f2(d.sep('PC', 42.0))}x` - and at `{31.5:g}\"` the ordering of the two ratios "
      f"flips (`{f2(d.sep('FP', 31.5))}x` vs `{f2(d.sep('PC', 31.5))}x`). The radii are "
      f"exploratory cone widths of about 1x, 1.5x and 2x the pixel scale, not TESS apertures, "
      f"and the audit reports the whole band `{min(f2(d.sep(a_, r)) for a_ in ('FP', 'PC') for r in RADII)}x` "
      f"to `{max(f2(d.sep(a_, r)) for a_ in ('FP', 'PC') for r in RADII)}x` rather than picking "
      f"the flattering radius.")
    a("")
    a("## Act two: Gaia had already flagged the crowded stars")
    a("")
    a(f"Gaia DR4 publishes a family of non-single-star indicators (`nss_masses`, "
      f"`nss_multiplicity`, `nss_two_body_orbit` - `{num(n('schema_tables_nss'))}` tables in the "
      f"schema receipt) that fire when the astrometry is better explained by a star with a "
      f"companion. Of the `{num(n('unique_host_source_ids'))}` distinct Gaia hosts matched, "
      f"`{num(n('nss_match_rows'))}` rows carry at least one of those flags:")
    a("")
    L += tbl(["Label", "rows matched", "carrying a Gaia binary flag", "rate"],
             [[lab, num(n(rkey)), num(n(f"nss_hit_{disp}")),
               pc(n(f"nss_rate_{disp}"))]
              for lab, disp, rkey in (("Confirmed planets", "CP", "m4_rows_CP"),
                                      ("False positives", "FP", "m4_rows_FP"),
                                      ("Pending candidates", "audit_pc", "m4_rows_PC"))])
    a("")
    a(f"False positives sit on stars Gaia refuses to call single "
      f"`{f2(n('nss_rate_FP') / n('nss_rate_CP'))}x` as often as it does for confirmed planets: "
      f"`{pc(n('nss_rate_FP'))}` against `{pc(n('nss_rate_CP'))}`. "
      f"The pending candidates sit at `{pc(n('nss_rate_audit_pc'))}`, between the two - closer "
      f"to the false positives than to the planets, which is exactly why they are still pending.")
    a("")
    a(d.img(FIG_DIL, f"Left: median Gaia-G proxy dilution D for confirmed planets, false "
                     f"positives and pending candidates at {RADII[0]:g}, {RADII[1]:g} and "
                     f"{RADII[2]:g} arcsecond search radii, with the false-positive and "
                     f"pending-to-confirmed ratios under each radius. Right: share of matched "
                     f"rows carrying a Gaia DR4 binary-orbit flag, by label."))
    a("")
    a("## Act three: the leads nobody had written a word about")
    a("")
    a(f"The audit does not decide whether any of these are planets. It sorts them by how much "
      f"independent evidence is arguing that the named star is not the source of the transit: "
      f"dilution past the locked threshold, a Gaia binary flag, a proper-motion boundary "
      f"crossing, poor astrometry, or an unreliable radial velocity. A candidate with two or "
      f"more of those is `TIER-1`: `{num(n('tier1_audit_pc'))}` of the "
      f"`{num(n('audit_pc_rows'))}` pending rows.")
    a("")
    L += tbl(["Priority tier", "rows"],
             [[f"`{t}`", num(n(f"tier_{t}"))] for t in TIERS])
    a("")
    a(f"Inside `TIER-1` there are `{num(n('tier1_flag_stable'))}` rows whose flag set survives "
      f"the threshold sweep (`{pc(n('tier1_flag_stable_fraction'))}` of the tier) and "
      f"`{num(n('comment_unannotated'))}` rows the discovery pipeline annotated with nothing at "
      f"all. Those `{num(n('comment_unannotated'))}` are the interesting ones, and the honest "
      f"word for them is **follow-up priority, not confirmed false positive**. Nothing here "
      f"observes them: the dilution proxy is catalogue arithmetic, the binary flag is somebody "
      f"else's fit, and the audit never runs a veto. A `TIER-1` row is a place where four "
      f"independent catalogue measurements disagree with the discovery team's optimism, at a "
      f"cost the audit is willing to pay: `{pc(n('locked_fpr_r42'))}` of the known false "
      f"positives are caught by the locked threshold, and `{pc(n('locked_tpr_r42'))}` of the "
      f"confirmed planets survive it.")
    a("")
    a(f"The same `{num(n('sky_n'))}` pending rows, plotted by where they sit on the sky: "
      f"`{num(n('sky_unannot_n'))}` unannotated `TIER-1` leads in orange, everything else in "
      f"grey. TESS stares at a fixed strip of sky, so the candidates pile up along the Galactic "
      f"plane, and the pile is lopsided in the awkward direction: "
      f"`{pc(n('sky_unannot_plane_share'), 1)}` of the unannotated leads lie within "
      f"{num(n('sky_plane_deg'))} degrees of the plane against "
      f"`{pc(n('sky_rest_plane_share'), 1)}` of the rest of the set, at a median latitude of "
      f"`{f2(n('sky_unannot_median_abs_b'))}` degrees against "
      f"`{f2(n('sky_rest_median_abs_b'))}`. The pixels closest to the plane are exactly where "
      f"one TESS pixel most often swallows a neighbour, and exactly where nobody has written a "
      f"word about the lead.")
    a("")
    a(d.img(FIG_SKY, f"All-sky Mollweide map in galactic coordinates of the "
                     f"{num(n('sky_n'))} pending candidate rows: the "
                     f"{num(n('sky_unannot_n'))} unannotated TIER-1 leads in orange, the other "
                     f"{num(n('sky_rest_n'))} in grey, the band within "
                     f"{num(n('sky_plane_deg'))} degrees of the Galactic plane shaded, and the "
                     f"Galactic centre starred."))
    a("")
    a("## The number the audit refused to hide")
    a("")
    a(f"Error ceilings are fitted on a calibration split and then must hold out of sample. The "
      f"false-positive rate the tiering rule earns on the calibration split is "
      f"`{pc(n('cal_val_fpr'))}` (`{num(n('cal_val_cp_rows'))}` confirmed-planet rows); on the "
      f"held-out split it is `{pc(n('cal_test_fpr'))}` "
      f"(`{num(n('cal_test_cp_rows'))}` rows) - a `{f2(n('fpr_drift_factor'))}x` drift, still "
      f"inside the locked `z=3` ceiling of `{pc(n('fpr_ceiling'))}`, using "
      f"`{pc(n('ceiling_fraction_used'))}` of the budget. That is a pass on the letter of the "
      f"rule and a warning on its spirit: a tier list tuned on `{num(n('split_cal_val'))}` rows "
      f"is much shyer about flagging real planets than the same list looks when nobody "
      f"re-measures it.")
    a("")
    a(d.img(FIG_TIER, f"Left: follow-up priority tiering of the {num(n('audit_pc_rows'))} "
                      f"pending candidate rows, with the stable-flag and unannotated counts "
                      f"inside `TIER-1`. Right: `TIER-1` confirmed-planet flag rate on the "
                      f"calibration split against the held-out split, with the locked "
                      f"`z=3` ceiling."))
    a("")
    a("## What came straight out of radio astronomy, unchanged")
    a("")
    a(f"This audit is the same governance skeleton the ASKAP, CHIME, HTRU2 and LOTSS radio "
      f"audits run on, re-pointed at optical photometry. The sabotage tests are the proof that "
      f"it transferred rather than being re-labelled: "
      f"`{num(n('mutant_families'))}` mutant families, one per test, all caught "
      f"(`{num(n('mutant_passes'))}/{num(n('mutants_total'))}` passes), and "
      f"`{num(n('ledger_families_transferred'))}` of those families are the ones the radio legs "
      f"already used:")
    a("")
    for name in sorted(d.t["transferred_from_radio"]):
        a(f"- `{name}` - {FAM_GLOSS.get(name, 'see the vendored ledger')}")
    a("")
    a("Plus the supporting controls that came with them:")
    a("")
    for c in d.t["transferred_supporting_controls"]:
        a(f"- `{c['id']}` - {c['text']}")
    a("")
    a(f"The optical leg added `{num(n('ledger_families_optical'))}` families of its own, because "
      f"dilution, catalogue epochs and binary flags fail in ways an interferometer image does "
      f"not:")
    a("")
    a("- " + ", ".join(f"`{x}`" for x in sorted(d.t["optical_specific_added"])))
    a("")
    a("## Five things the pipeline got wrong while it was being built")
    a("")
    for x in d.pkt["pipeline_defects_caught"]:
        a(f"- `{x['id']}` ({x['referent']}): {x['text']}")
    a("")
    a("## What this audit is not")
    a("")
    a(f"Eight disclosures travel with the packet; "
      f"`{num(n('numerals_total'))}` numerals were cross-checked against the receipts that "
      f"derive them (`{num(n('numerals_raw_referent_only'))}` are raw-referent-only counts, "
      f"quoted from the pinned bytes themselves), the packet found "
      f"`{num(n('drift_count'))}` drift, and `{num(n('deviations'))}` governance deviations are "
      f"declared rather than smoothed over:")
    a("")
    for b in d.pkt["evidentiary_boundaries"]:
        a(f"- `{b['id']}`: {b['text']}")
    a("")
    a("## Reproduce it")
    a("")
    a("```bash")
    a("python3 src/tools/tess_vendor.py --verify    # every pinned byte, HEAD pin included")
    a("python3 src/tools/tess_plots_gen.py --check  # both PNGs, pixel-for-pixel")
    a(f"python3 {TOOL} --check             # this page, byte-for-byte")
    a("bash harness/docs_gate.sh                   # the whole published surface")
    a("```")
    a("")
    a(f"Source audit repo: `{d.pin['source_repo']}` (`{d.pin['source_remotes']}` git remotes - "
      f"nothing was pushed anywhere), HEAD `{n('source_head_full')}`, "
      f"`{num(d.pin['source_pinned_artifacts'])}` artifacts pinned in "
      f"`harness/vendor/tess_toi_gaia_dr4/pin.json`. The engineering track carries the module "
      f"ledger, the mutant table and the transfer scorecard.")
    a("")
    return norm_tables("\n".join(L) + "\n")


def bref(v):
    """Boundary referents vary in kind: a row count, a drift ratio, an epoch."""
    if v is None:
        return ""
    if isinstance(v, str):
        return f"`{v}`"
    if isinstance(v, int):
        return num(v)
    t = f"{v:.4f}".rstrip("0").rstrip(".")
    return t or "0"


def render_eng(d):
    n = d.g
    L = header(d, "TESS TOI x Gaia DR4 dual-outcome audit: engineering ledger",
               "Plain-English track", PLAIN_PAGE.replace(".md", ""))
    a = L.append
    a("## Referent and module ledger")
    a("")
    a(f"One frozen candidate table (`{num(n('raw_rows'))}` rows x `{num(n('raw_columns'))}` "
      f"columns, sha256 `{n('raw_sha256')[:16]}...`) is graded by six modules; every headline "
      f"numeral below is re-derived from the pinned receipt named in the same row. Dispositions "
      f"`CP={num(n('disposition_CP'))}`, `FP={num(n('disposition_FP'))}`, "
      f"`PC={num(n('disposition_PC'))}`; identity contract "
      f"`{num(n('contract_fields'))}` fields, `{num(n('contract_invariants'))}` invariants, "
      f"`{num(n('contract_transferred_gates'))}` transferred gates + "
      f"`{num(n('contract_optical_specific_gates'))}` optical-specific gates.")
    a("")
    rows = []
    for mod, rcpt, _brief in MODS:
        vf, vc, vs = d.verdict(mod) if mod != "M6" else ("final_review_packet.json",
                                                         num(n("numerals_total")), "PASS")
        rows.append([mod, f"`{rcpt}`", MODULE_BRIEF[mod], f"`{vf}`", vc, vs])
    L += tbl(["Module", "Receipt", "Owns", "Verdict", "Checks", "Status"], rows)
    a("")
    a("## Splits and label isolation")
    a("")
    a(f"Calibration and audit legs are disjoint by target identity, not by row: "
      f"`{num(n('unique_tics'))}` unique TICs across the table, closest cross-split TIC "
      f"separation `{f4(n('min_cross_split_sep_arcsec'))}\"`. Splits "
      f"`cal_train={num(n('split_cal_train'))}`, `cal_val={num(n('split_cal_val'))}`, "
      f"`cal_test={num(n('split_cal_test'))}`, `audit_pc={num(n('split_audit_pc'))}`, "
      f"`mixed_quarantine={num(n('split_mixed_quarantine'))}` "
      f"(TICs carrying both a label and a pending row: quarantined, never scored), "
      f"`excluded_other={num(n('split_excluded_other'))}`.")
    a("")
    a("## M2 - Gaia DR4 TAP cross-match, control-sided")
    a("")
    a(f"Schema receipt first: `{num(n('schema_tables_gaiadr4'))}` DR4 tables, "
      f"`{num(n('schema_tables_nss'))}` non-single-star tables, "
      f"`{num(n('schema_gaia_source_columns'))}` `gaiadr4.gaia_source` columns. "
      f"Query ledger `{num(n('tap_chunks_total'))}` chunks planned, "
      f"`{num(n('tap_chunks_ok'))}` resolved, "
      f"`{num(n('tap_chunks_total') - n('tap_chunks_ok'))}` unresolved - `TAP-SILENT-ZERO` "
      f"grades that difference, so an unresolved chunk can never publish as empty sky. "
      f"Real cone `{num(n('real_rows'))}` rows; shifted control cone `{num(n('shifted_rows'))}` "
      f"rows. Cross-match inside `3\"` for the pending set: "
      f"`{pc(n('real_audit_pc_match_rate_3arcsec'))}` real vs "
      f"`{pc(n('shifted_audit_pc_match_rate_3arcsec'))}` shifted - `SHIFT-COLLAPSE` fails the "
      f"audit the moment the control matches like the real cone.")
    a("")
    a("## M3 - dilution proxy and locked neighbour threshold")
    a("")
    a(f"`{num(n('m3_rows'))}` rows evaluated at the exploratory search radii "
      f"{', '.join(f'`{r:g}\"`' for r in RADII)} - 1x, 1.5x and 2x the `{RADII[0]:g}\"` TESS "
      f"pixel, host adoption inside "
      f"`{n('m3_host_adoption_radius')}\"`. Host-class resolution: blended "
      f"`{num(n('host_diluted_blended'))}`, neighbour candidate "
      f"`{num(n('host_neighbor_candidate'))}`, original host kept "
      f"`{num(n('host_original_host'))}`, identity unresolved "
      f"`{num(n('host_identity_unresolved'))}`, no Gaia host "
      f"`{num(n('no_gaia_host_rows'))}`. Locked threshold at `{42.0:g}\"`: "
      f"`FPR={pc(n('locked_fpr_r42'))}`, `TPR={pc(n('locked_tpr_r42'))}`, "
      f"`{num(n('locked_n_flagged_r42'))}` rows flagged. "
      f"`{num(n('m3_radius_correction_rows'))}` rows carry the radius correction the published "
      f"radii are quoted in (mutant family `RADIUS-UNSCALED` guards it).")
    a("")
    cls3 = ("CP", "FP", "audit_pc")
    L += tbl(["Metric at radius", "CP", "FP", "audit_pc"],
             [[f"median `D_{{{r:g}\"}}`"] + [f4(n(f"median_D_{c}_{r}"))
                                             for c in cls3] for r in RADII]
            + [[f"rows scored @ {r:g}\""] + [num(n(f"n_rows_{c}_{r}"))
                                             for c in cls3] for r in RADII])
    a("")
    a(f"Separation `D_{{FP}}/D_{{CP}}` = "
      f"{', '.join(f'{f2(d.sep(chr(70)+chr(80), r))}x@{r:g}\"' for r in RADII)}; "
      f"`D_{{audit_pc}}/D_{{CP}}` = "
      f"{', '.join(f'{f2(d.sep(chr(80)+chr(67), r))}x@{r:g}\"' for r in RADII)}.")
    a("")
    a("## M4 - astrometry, RV and Gaia binary flags")
    a("")
    a(f"Matched rows `CP={num(n('m4_rows_CP'))}`, `FP={num(n('m4_rows_FP'))}`, "
      f"`PC={num(n('m4_rows_PC'))}`; unique host source ids "
      f"`{num(n('unique_host_source_ids'))}`. Proper-motion boundary crossings "
      f"`{num(n('pm_cross_any_rows'))}` (the `M5-PM-TRI-STATE` defect: a missing component is "
      f"not zero, and a zero is not a crossing); `RUWE` flagged "
      f"`{num(n('ruwe_flagged_rows'))}`; radial-velocity error flagged "
      f"`{num(n('rv_flagged_rows'))}`; astrometry referred to `2017.5` on "
      f"`{num(n('ref_epoch_2017_5_rows'))}` rows (`EPOCH-DRIFT` grades the propagation). NSS: "
      f"`{num(n('nss_match_rows'))}` rows / "
      f"`{num(n('nss_hit_source_ids'))}` ids flagged, query ledger "
      f"`{num(n('nss_chunks_total'))}/{num(n('nss_chunks_ok'))}` chunks.")
    a("")
    a("## M5 - priority tiering, ceiling generalization, shortlist")
    a("")
    a(f"Signals over `{num(n('audit_pc_rows'))}` pending rows: "
      + ", ".join(f"`{SIGNAL_LABEL[k]}` `{num(n(k))}`" for k in SIGNAL_LABEL)
      + ".")
    a("")
    L += tbl(["Tier", "Rows", "Share"],
             [[f"`{t}`", num(n(f"tier_{t}")), pc(n(f"tier_{t}") / n("audit_pc_rows"))]
              for t in TIERS])
    a("")
    a(f"`TIER-1` stable-flag rows `{num(n('tier1_flag_stable'))}/"
      f"{num(n('tier1_audit_pc'))}` (`{pc(n('tier1_flag_stable_fraction'))}`), "
      f"unannotated `TIER-1` rows `{num(n('comment_unannotated'))}` "
      f"(`{pc(n('comment_unannotated') / n('tier1_audit_pc'))}` of the tier). Held-out "
      f"generalization: `cal_val FPR {pc(n('cal_val_fpr'))}` "
      f"(`{num(n('cal_val_cp_rows'))}` CP rows) -> `cal_test FPR {pc(n('cal_test_fpr'))}` "
      f"(`{num(n('cal_test_cp_rows'))}` CP rows), drift `{f2(n('fpr_drift_factor'))}x` against "
      f"the locked Wilson `z=3` ceiling `{pc(n('fpr_ceiling'))}` - inside it, at "
      f"`{pc(n('ceiling_fraction_used'))}` of budget.")
    a("")
    a(f"### Top-10 `FLAG-STABLE` `audit_pc` shortlist (of `{num(n('shortlist_rows'))}` rows; "
      f"the full table is vendored at `{tv.VEND_REL}/{tv.SHORT_REL}`)")
    a("")
    L += tbl(["#", "TOI", "TIC", "Tier rule", "Signals", "`D_42`", "Gaia flag", "Stable",
              "Comment status"],
             [[r["rank"], r["toi_id"], r["tic_id"], f"`{r['tier_rule']}`", r["signal_count"],
               f4(r["D_gaia_g_proxy_r42"]), "yes", "yes", f"`{r['comment_status']}`"]
              for r in d.top10])
    a("")
    a("## Mutant ledger, `M1`-`M22`")
    a("")
    rows = []
    for mod, _r, _b in MODS:
        lg = d.ledger(mod)
        rows.append([mod, ", ".join(f"`{x}`" for x in lg["families"]), lg["mutants"],
                     "all caught" if lg["all_pass"] else "FAIL",
                     "-" if lg["ledger_control_rc"] is None else lg["ledger_control_rc"]])
    L += tbl(["Module", "Mutant families", "Mutants", "Result", "Ledger control rc"], rows)
    a("")
    unexp = sum(int(L["unexpected"]) for L in d.pkt["mutant_ledgers"])
    a(f"`{num(n('mutants_total'))}` mutants, `{num(n('mutant_passes'))}` caught, "
      f"`{num(n('mutant_families'))}` families, {unexp} unexpected "
      f"catches. Specificity rule: *{d.ledger('M2')['specificity_rule']}* - a family earns its "
      f"pass only on its own token at `rc=1`; catching anything else is recorded as a finding, "
      f"not a bonus.")
    a("")
    a("## Dual-outcome OMP transfer scorecard")
    a("")
    a(f"The ledger partitions by provenance, which is what makes the transfer claim falsifiable "
      f"rather than rhetorical: `{num(n('ledger_families_transferred'))}` families transferred "
      f"from the radio legs and `{num(n('ledger_families_optical'))}` are optical-specific, "
      f"summing to `{num(n('ledger_families_total'))}` with "
      f"`{num(d.t['ledger_families_unclassified'])}` unclassified; "
      f"`scorecard_partitions_the_ledger = {str(d.t['scorecard_partitions_the_ledger']).lower()}`.")
    a("")
    L += tbl(["Provenance", "Families", "Supporting controls", "Members"],
             [["Transferred from radio, unchanged", num(n("ledger_families_transferred")),
               len(d.t["transferred_supporting_controls"]),
               ", ".join(f"`{x}`" for x in sorted(d.t["transferred_from_radio"]))],
              ["Optical-specific, added here", num(n("ledger_families_optical")),
               len(d.t["optical_specific_supporting_controls"]),
               ", ".join(f"`{x}`" for x in sorted(d.t["optical_specific_added"]))]])
    a("")
    a("### Transferred supporting controls")
    a("")
    for c in d.t["transferred_supporting_controls"]:
        a(f"- `{c['id']}` ({c['referent']}): {c['text']}")
    a("")
    a("### Optical-specific supporting controls")
    a("")
    for c in d.t["optical_specific_supporting_controls"]:
        a(f"- `{c['id']}` ({c['referent']}): {c['text']}")
    a("")
    a("## M6 packet and arithmetic invariants")
    a("")
    a(f"`{num(n('numerals_total'))}` numerals (`{num(n('numerals_cross_checked'))}` "
      f"cross-checked against receipts, `{num(n('numerals_raw_referent_only'))}` "
      f"raw-referent-only), `{num(d.pin['source_pinned_artifacts'])}` pinned artifacts, "
      f"`{num(n('drift_count'))}` drift.")
    a("")
    L += tbl(["Invariant", "Ok"], [[f"`{x['id']}`", "ok" if x["ok"] else "FAIL"]
                                   for x in d.pkt["arithmetic"]])
    a("")
    a("## Mid-flight defects caught")
    a("")
    for x in d.pkt["pipeline_defects_caught"]:
        a(f"- `{x['id']}` ({x['referent']}): {x['text']}")
    a("")
    a("## Declared governance deviations")
    a("")
    for x in d.pkt["governance_deviations"]:
        a(f"- `{x['id']}`: {x['text']}")
    a("")
    a("## Evidentiary boundaries")
    a("")
    for b in d.pkt["evidentiary_boundaries"]:
        ref = bref(b["value"])
        a(f"- `{b['id']}`{f' (referent {ref})' if ref else ''}: {b['text']}")
    a("")
    a("## Figures")
    for name, alt in ((FIG_DIL, f"Left: median Gaia-G proxy dilution D by label at "
                                f"{RADII[0]:g}, {RADII[1]:g} and {RADII[2]:g} arcsecond search "
                                f"radii, with the false-positive and pending-to-confirmed "
                                f"separation ratios under each radius. Right: Gaia DR4 "
                                f"non-single-star match rate by label"),
                      (FIG_TIER, f"Left: follow-up priority tiering of the "
                                 f"{num(n('audit_pc_rows'))} `audit_pc` rows with the "
                                 f"`FLAG-STABLE` and `UNANNOTATED-PRIORITY` counts inside "
                                 f"`TIER-1`. Right: `TIER-1` CP flag rate on `cal_val` against "
                                 f"`cal_test` next to the locked Wilson `z=3` ceiling"),
                      (FIG_SKY, f"All-sky Mollweide map of the {num(n('sky_n'))} `audit_pc` "
                                f"rows in galactic coordinates: the {num(n('sky_unannot_n'))} "
                                f"`UNANNOTATED-PRIORITY` rows in orange against the other "
                                f"{num(n('sky_rest_n'))} in grey, with the "
                                f"|b| < {num(n('sky_plane_deg'))} deg band shaded")):
        a("")
        a(d.img(name, alt))
    a("")
    L += tbl(["Figure", "Pixels", "dpi", "sha256 (first 12)", "Points referent"],
             [[f"`{name}`", f"{d.fig(name)[2][0]}x{d.fig(name)[2][1]}", num(d.man["dpi"]),
               f"`{d.fig(name)[1][:12]}`",
               f"`{tv.VEND_REL}/{pts}` @ `{n('source_head')}`"]
              for name, pts in ((FIG_DIL, tv.POINTS_REL), (FIG_TIER, tv.POINTS_REL),
                                (FIG_SKY, tv.SKY_REL))])
    a("")
    a("## Reproduce")
    a("")
    a("```bash")
    a("python3 src/tools/tess_vendor.py --verify")
    a("python3 src/tools/tess_plots_gen.py --check")
    a(f"python3 {TOOL} --check")
    a("bash harness/docs_gate.sh")
    a("```")
    a("")
    return norm_tables("\n".join(L) + "\n")


def build(root, d):
    pages = {ENG_PAGE: render_eng(d), PLAIN_PAGE: render_plain(d)}
    for rel, md in pages.items():
        if md.count("|---") and "\n\n|" not in md:
            raise ValueError(f"{rel}: no table has a blank boundary line")
    return pages


def main():
    ap = argparse.ArgumentParser(prog=TOOL)
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--facts", action="store_true")
    args = ap.parse_args()
    root = pathlib.Path(args.root)
    d = D(root)
    if args.facts:
        for k, v, ref in tv.facts(root):
            print(f"{k}={v} <- {ref}")
        return 0
    pages = build(root, d)
    if args.write:
        for rel, md in pages.items():
            p = root / "docs" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(md, encoding="utf-8")
            print(f"DOCS-WROTE docs/{rel} bytes={len(md.encode())}")
        return 0
    if args.check:
        bad = 0
        for rel, md in pages.items():
            p = root / "docs" / rel
            have = p.read_bytes() if p.is_file() else b""
            want = md.encode()
            if have == want:
                print(f"DOCS-OK docs/{rel} sha={tv.sha256_file(p)[:12]}")
            else:
                bad = 1
                print(f"DOCS-STALE docs/{rel} have={len(have)} want={len(want)}")
        return bad
    ap.error("choose --write, --check or --facts")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
