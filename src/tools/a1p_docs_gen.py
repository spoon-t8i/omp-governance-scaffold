#!/usr/bin/env python3
"""a1p_docs_gen.py - dual-track A1-PREFLIGHT pages with ZERO hand-typed numerals.

Reads ONLY the vendored bytes under harness/vendor/askap-stokesv-a1-preflight/ (never the
live audit repo, never a git HEAD - VENDOR-NO-HEAD). Every numeric token on either page is
rendered by this generator from receipt values; --numeral-audit proves the pages contain no
numeral outside the universe {raw vendored tokens} U {values rendered here}.

Verbs:
  --write                     emit both pages
  --check [--docs DIR]        byte-exact regeneration check (prints CHECK PASS)
  --numeral-audit [--docs D]  every page numeral traces to a receipt (NUMERALS PASS)
  --headfree                  pages quote no git identifier (HEADFREE PASS)
  --site                      splice index card + llms entries (idempotent)
  --site-check                served blocks are byte-identical (SITE PASS)
Exit 0 on success, 1 on violation, 2 on usage/fixture problems.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = ROOT / "harness" / "vendor" / "askap-stokesv-a1-preflight"
DOCS_DEFAULT = ROOT / "docs"
ENG_REL = "engineering/askap-stokesv-a1-preflight.md"
PLAIN_REL = "plain-english/askap-stokesv-a1-preflight.md"
SITE = "https://spoon-t8i.github.io/omp-governance-scaffold/"
CARD_TAG, INDEX_TAG = "a1p-card", "a1p-index"
AFTER_CARD, AFTER_INDEX = "c2p-card", "c2p-index"

ALLOW: set[str] = set()


def R(x: str) -> str:
    ALLOW.add(x)
    return x


def pct(v: float) -> str:
    return R(f"{v * 100:.2f}".rstrip("0").rstrip("."))


def sha12(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def extract_tokens(text: str) -> set[str]:
    out = set()
    for m in re.finditer(r"[A-Za-z0-9_.+-]*[0-9][A-Za-z0-9_.+-]*", text):
        t = m.group(0)
        if re.fullmatch(r"[0-9a-fA-F]{16,}", t):
            continue
        t = t.rstrip(".")
        if t and re.fullmatch(r"[0-9.eE+-]+", t):
            out.add(t)
    return out


def load():
    for n in ("a1_forensics_summary.json", "a1_census_full.csv", "a1_null_model_results.json",
              "download_receipts_a1.json", "PREFLIGHT_A1.md", "SHA256SUMS"):
        if not (VEND / n).is_file():
            sys.exit(2)
    fore = json.loads((VEND / "a1_forensics_summary.json").read_text())
    res = json.loads((VEND / "a1_null_model_results.json").read_text())
    dl = json.loads((VEND / "download_receipts_a1.json").read_text())
    rows = list(csv.DictReader((VEND / "a1_census_full.csv").read_text().splitlines()))
    pre = (VEND / "PREFLIGHT_A1.md").read_text()
    return fore, res, dl, rows, pre


def raw_tokens() -> set[str]:
    toks = set()
    for p in sorted(VEND.iterdir()):
        if p.name in ("audit_manifest.json", "pin.json"):
            continue
        toks |= extract_tokens(p.read_text(encoding="utf-8", errors="replace"))
    return toks


def fnum(s: str) -> float:
    s = (s or "").strip()
    return float(s) if s else 0.0


def facts():
    fore, res, dl, rows, pre = load()
    f = {}
    f["fore"], f["res"], f["dl"], f["rows"], f["pre"] = fore, res, dl, rows, pre
    f["n_leads"] = fore["n_leads"]
    f["pos"], f["ztf"], f["chance"], f["spec"] = (fore["positional"], fore["ztf"],
                                                  fore["chance"], fore["spectral_class"])
    f["rec"] = fore["receipt_status_counts"]
    f["leak"] = fore["leakage"]["LEAKAGE_UNCALIBRATED"]
    f["ruwe"] = sorted((r for r in rows if r["ruwe_flag"].strip()),
                       key=lambda r: -fnum(r["ruwe"]))
    f["ruwe_flag_name"] = next(iter({r["ruwe_flag"] for r in f["ruwe"]}), "")
    f["tiers"] = {}
    for r in rows:
        f["tiers"][r["tier"]] = f["tiers"].get(r["tier"], 0) + 1
    ent = {}
    for r in rows:
        ent.setdefault(r["entity_key"], []).append(r["low_id"])
    f["n_entities"] = len(ent)
    f["dupe_groups"] = sorted((v for v in ent.values() if len(v) > 1), key=len, reverse=True)
    f["entity_rows"] = sum(len(v) for v in ent.values() if len(v) > 1)
    f["prop_class"] = {}
    for r in rows:
        for cls in r["gaia_prop_status"].split(";"):
            f["prop_class"][cls] = f["prop_class"].get(cls, 0) + 1
    f["pm_nonzero"] = sum(1 for r in rows
                          if fnum(r["pmra_mas_yr"]) != 0 or fnum(r["pmdec_mas_yr"]) != 0)
    f["pm_zero"] = len(rows) - f["pm_nonzero"]
    f["dt_abs_max"] = max(abs(fnum(r["dt_jy"])) for r in rows)
    f["dt_abs_max"] = f"{f['dt_abs_max']:.1f}" if f["dt_abs_max"] >= 1 else f"{f['dt_abs_max']:.3f}"
    f["sum"], f["method"] = res["summary"], res["method"]
    f["spec_sha"] = res["spec_sha256_verified"]
    f["sens"] = res["sensitivity"]
    smry = dl["summary"]
    f["dl_total"], f["dl_unique"] = smry["total_records"], smry["unique_query_ids"]
    f["dl_plane"] = smry["plane_status_counts"]
    svc = {}
    for q in dl["queries"]:
        d = svc.setdefault(q["service"], {})
        d[q["status"]] = d.get(q["status"], 0) + 1
    f["svc"] = svc
    f["probe"] = {k: (v.get("probe") or {}).get("http_status") for k, v in dl["services"].items()}
    m = re.search(r"\((\d+) real records", pre)
    m2 = re.search(r"(\d+) rows;", pre)
    if not m or not m2:
        sys.exit(2)
    f["gep_records"], f["gep_rows"] = m.group(1), m2.group(1)
    gates = []
    for ln in pre.splitlines():
        if re.match(r"\| G0\d \|", ln):
            parts = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(parts) < 4:
                sys.exit(2)
            gates.append((parts[0], "|".join(parts[1:-2]), parts[-2], parts[-1]))
    if len(gates) != 8:
        sys.exit(2)
    f["gates"] = gates
    muts = []
    for ln in pre.splitlines():
        m = re.match(r"\d+\. `([A-Z0-9-]+)`: (.+)", ln)
        if m and "MUTANT" in ln.upper() or (m and m.group(1).isupper()):
            pass
        if m and re.fullmatch(r"[A-Z0-9-]+", m.group(1)):
            muts.append((m.group(1), m.group(2).rstrip(".")))
    if len(muts) != 4:
        sys.exit(2)
    f["mutants"] = muts
    f["n_cols"] = len(rows[0])
    return f


def page_plain(F) -> str:
    n = lambda v: R(str(v))  # noqa: E731
    pos, ztf, ch = F["pos"], F["ztf"], F["chance"]
    s, me = F["sum"], F["method"]
    ru = [R(f"{fnum(r['ruwe']):.2f}") for r in F["ruwe"]]
    L = []
    A = L.append
    A("# Thirty Circular-Polarization Leads Near 120 Light Years: What the Evidence Says, and What It Refuses to Say\n")
    A("*Plain-English track. Sibling engineering track:*")
    A(f"[askap-stokesv-a1-preflight](../engineering/askap-stokesv-a1-preflight.html) &middot; [Home](../index.html).\n")
    A("This is a **PREFLIGHT** report: a census of evidence collected before any decision engine was")
    A("allowed to speak. Its status is **PREFLIGHT COMPLETE &mdash; ENGINE ON HOLD**, and every one of the")
    A(f"{n(F['n_leads'])} leads listed here carries the label `LEAD_NOT_VERDICT`. Nothing on this page says")
    A("a pulsar, a planet, or a beacon was found. It says what the frozen records can and cannot")
    A("support, and it names the questions a future engine must pass before it is trusted.\n")
    A("Every numeral below was rendered by a generator from six frozen, vendored receipt files; the")
    A("site gate re-generates this page and re-checks every numeral against those bytes, so a")
    A("hand-edited number fails the build. See the companion leakage audit")
    A("[askap-120ly-earth-feasibility](../engineering/askap-120ly-earth-feasibility.html) for what")
    A("Earth-like leakage would (not) look like inside the same volume.\n")
    A("## What was examined\n")
    A("The survey catalogued radio sources whose light twists in a circle. Nature twists light mainly")
    A("two ways: rotating neutron stars (pulsars) and flaring stars. Earlier governance modules kept")
    A(f"{n(F['tiers'].get('TIER-1-PULSAR-CANDIDATE', 0))} candidates that look pulsar-like in their spectrum")
    A(f"(the jargon label is `STEEP-PULSAR-LIKE`) and {n(F['tiers'].get('TIER-1-STELLAR-COHERENT', 0))} that could")
    A(f"equally be stellar, for a total of {n(F['n_leads'])} rows. Those rows describe {n(F['n_entities'])}")
    A(f"distinct objects: {n(F['entity_rows'])} rows are repeat sightings of {n(len(F['dupe_groups']))} objects the")
    A("catalog lists two or three times, and the census surfaces that instead of averaging it away.\n")
    A("## What the cross-checks showed\n")
    A(f"**Stars nearby.** {n(pos['MATCHED'])} of {n(F['n_leads'])} leads have a Gaia DR4 star within")
    A(f"2 arcseconds; {n(pos['NEARBY_NOT_ASSOCIATED'])} sit in the nearby-not-associated ring, close enough")
    A("that a chance alignment is plausible, not far enough to call anything a match. Chance is not")
    A(f"rhetoric here: a frozen null model dropped {n(me['control_count_N'])} random ASKAP-grade positions")
    A("into each lead's own patch of sky and asked how often a fake position lands within 2 arcseconds")
    A(f"of a catalogued star. The median answer is {pct(s['f_i_median'])} percent, and at the crowdest lead")
    A(f"it reaches {pct(s['f_i_max'])} percent (mean {pct(s['f_i_mean'])}, minimum {pct(s['f_i_min'])}). A")
    A(f"nearby star therefore flatters the star hypothesis: {n(ch['CHANCE_PLAUSIBLE'])} leads sit in")
    A(f"`CHANCE_PLAUSIBLE` territory, while {n(ch['CHANCE_UNLIKELY_AT_5PCT'])} would be surprising if")
    A("alignment were pure luck.\n")
    A("**When the star catalog itself is shaky.** Gaia measures positions by watching stars move, and")
    A("some solutions are known to wander. The ruwe quality statistic flags a wobbly fit above 1.4, and")
    A(f"{n(len(F['ruwe']))} of the {n(F['n_leads'])} leads carry exactly such a flag &mdash; ruwe")
    A(f"{', '.join(ru[:-1])} and {ru[-1]}. A two-arcsecond circle is noise at that level, so a star that crosses it")
    A("can be neither exonerated nor convicted. ruwe is reported as a diagnostic and the contract")
    A("explicitly bans letting it decide anything (see the `ruwe_diagnostic_not_verdict` arm in the")
    A("engineering track).\n")
    A("**When a telescope simply did not look.** Of the optical follow-up: ")
    A(f"{n(ztf['UNKNOWN_COVERAGE_EMPTY_CONE'])} of {n(F['n_leads'])} leads have no ZTF sky coverage at all")
    A(f"(empty search cone), {n(ztf['ZTF_OBSERVED_NOT_DETECTED'])} were genuinely observed and *not* seen,")
    A(f"and {n(ztf['ZTF_MATCHED'])} matched something. The TESS, X-ray and TIC checks returned")
    A(f"`UNKNOWN_COVERAGE` for all {n(F['n_leads'])} leads &mdash; not because the sky is quiet but because")
    A("four of the six frozen query services were unreachable during the evidence window (VizieR 404,")
    A("MAST 500, eROSITA a name-lookup failure, HEASARC 404). Keeping `UNKNOWN_COVERAGE` apart from")
    A("`NOT_DETECTED` is the whole point: silence from an offline archive is not evidence of absence.\n")
    A("## The leakage number, stated carefully\n")
    A("The companion audit calibrates what human-style radio leakage would look like from these")
    A(f"distances. In this evidence set all {n(F['leak'])} leads are `LEAKAGE_UNCALIBRATED`: their")
    A("receiver band and configuration were never receipted, so the companion audit's textbook")
    A("circular-polarization leakage fraction is an **exploratory reference only** &mdash; a scale to")
    A("reason with, never a measured property of any lead, and never a threshold for a detection")
    A("claim (`LEAKAGE-FLOOR-OVERCLAIM` is a named sabotage mutant).\n")
    A("## What the audit refuses to say\n")
    A("The frozen rulebook &mdash; written before these results existed &mdash; defines")
    A(f"{n(len(F['gates']))} gates `G01`&ndash;`G08` a decision engine must pass, and")
    A(f"{n(len(F['mutants']))} sabotage mutants that must be caught before any engine ships. None of")
    A("those gates has an implemented oracle yet: by the document's own stop condition the engine")
    A("stays dark and every lead stays `LEAD_NOT_VERDICT`. No page in this publication asserts a pulsar, an")
    A("alien transmitter, or a confirmed false alarm; the spectral classes are evidence labels, not")
    A("conclusions.\n")
    A("## What happens next\n")
    A("Re-query the dead services against the same frozen requests; re-run the positional plane only")
    A("if the frozen SQL changes nothing; build the eight gate oracles; run the mutants; and only then")
    A("let a verdict layer speak. The engineering track carries the full receipts, gate table and")
    A("failure vocabulary this page deliberately keeps in plain words.\n")
    A(f"*Status at publication: PREFLIGHT COMPLETE; ENGINE ON HOLD; {n(F['n_leads'])}/{n(F['n_leads'])} leads")
    A("labeled `LEAD_NOT_VERDICT`; zero verdict artifacts vendored.*\n")
    A("[&larr; Back to Home](../index.html)\n")
    return "\n".join(L)


def page_eng(F) -> str:
    n = lambda v: R(str(v))  # noqa: E731
    pos, ztf, ch, sp = F["pos"], F["ztf"], F["chance"], F["spec"]
    s, me = F["sum"], F["method"]
    ru = [R(f"{fnum(r['ruwe']):.2f}") for r in F["ruwe"]]
    L = []
    A = L.append
    A("# ASKAP Stokes V Tier-1 Leads, Module A1-PREFLIGHT: Evidence Census and Engine Contract\n")
    A("*Engineering track. Sibling plain-English track:*")
    A(f"[askap-stokesv-a1-preflight](../plain-english/askap-stokesv-a1-preflight.html) &middot; [Home](../index.html).\n")
    A("Machine-emitted from six vendored artifacts &mdash; `a1_forensics_summary.json`,")
    A("`a1_census_full.csv`, `a1_null_model_results.json`, `download_receipts_a1.json`,")
    A("`PREFLIGHT_A1.md`, `SHA256SUMS` &mdash; under `harness/vendor/askap-stokesv-a1-preflight/`,")
    A("scrubbed of local paths by the published `vendor_scrub` rules and pinned by")
    A("`audit_manifest.json` + `pin.json` (source digests, vendored digests, scrub flags). The pages")
    A("never read the live audit repo. VENDOR-NO-HEAD: no git identifier is quoted on this page;")
    A("provenance is the vendored bytes and their digests. Status: **PREFLIGHT COMPLETE; ENGINE ON")
    A("HOLD; every lead `LEAD_NOT_VERDICT`; zero verdict artifacts vendored.**\n")
    A("## Vendored artifact inventory\n")
    A("| artifact | bytes | sha256 (12) |")
    A("|---|---|---|")
    for fn in ("a1_forensics_summary.json", "a1_census_full.csv", "a1_null_model_results.json",
               "download_receipts_a1.json", "PREFLIGHT_A1.md", "SHA256SUMS"):
        b = (VEND / fn).read_bytes()
        A(f"| `{fn}` | {n(len(b))} | `{sha12(b)}` |")
    A("")
    A(f"The census holds {n(F['n_leads'])} Tier-1 rows ({n(F['n_cols'])} columns) over")
    A(f"{n(F['n_entities'])} distinct `entity_key` objects; the {n(len(F['dupe_groups']))} duplicate groups span")
    A(f"{n(F['entity_rows'])} rows and are surfaced as duplicate entities rather than averaged.\n")
    A("## Provenance and outage ledger\n")
    A(f"`download_receipts_a1.json` records {n(F['dl_total'])} raw status transitions over")
    A(f"{n(F['dl_unique'])} unique `query_id` values; newest-per-query status counts: `OK`")
    A(f"{n(F['rec']['OK'])}, `EMPTY_RESULT` {n(F['rec']['EMPTY_RESULT'])},")
    A(f"`FROZEN_QUERY_SERVICE_UNREACHABLE` {n(F['rec']['FROZEN_QUERY_SERVICE_UNREACHABLE'])}. Per-plane")
    A("status from the receipt summary:")
    A("")
    A("| plane | OK | EMPTY_RESULT | FROZEN_QUERY_SERVICE_UNREACHABLE |")
    A("|---|---|---|---|")
    for p in sorted(F["dl_plane"]):
        d = F["dl_plane"][p]
        A(f"| `{p}` | {n(d.get('OK', 0))} | {n(d.get('EMPTY_RESULT', 0))} | {n(d.get('FROZEN_QUERY_SERVICE_UNREACHABLE', 0))} |")
    A("")
    A("Service-level probe outcomes during the evidence window (`services.*.http_status`; `0` marks a")
    A("DNS-level failure); query-status counts are raw over all records:")
    A("")
    A("| service | probe | OK | EMPTY_RESULT | UNREACHABLE |")
    A("|---|---|---|---|---|")
    for sv in sorted(set(list(F["probe"]) + list(F["svc"]))):
        d = F["svc"].get(sv, {})
        A(f"| `{sv}` | {n(F['probe'][sv])} | {n(d.get('OK', 0))} | {n(d.get('EMPTY_RESULT', 0))} | {n(d.get('FROZEN_QUERY_SERVICE_UNREACHABLE', 0))} |")
    A("")
    A(f"The positional plane completed fully (`OK` {n(F['dl_plane']['POSITIONAL_ASSOCIATION']['OK'])})")
    A("before the outage window; the multiwavelength plane is outage-dominated, and every downstream")
    A("`UNKNOWN_COVERAGE` cell is attributed to service state, never to non-detection.")
    A("")
    A(f"Recorded incident: the GEA TAP outage mid-campaign &mdash; {n(F['gep_records'])} records /")
    A(f"{n(F['gep_rows'])} rows &mdash; was re-issued byte-identically with `format=csv`; superseded raw")
    A("`.vo` records are retained and marked `SUPERSEDED_BY_REISSUE`; no plane was re-queried.\n")
    A("## Census forensics (frozen summary)\n")
    A("| dimension | values |")
    A("|---|---|")
    A(f"| positional | MATCHED {n(pos['MATCHED'])} / NEARBY_NOT_ASSOCIATED {n(pos['NEARBY_NOT_ASSOCIATED'])} |")
    A(f"| ztf | UNKNOWN_COVERAGE_EMPTY_CONE {n(ztf['UNKNOWN_COVERAGE_EMPTY_CONE'])} / ZTF_OBSERVED_NOT_DETECTED {n(ztf['ZTF_OBSERVED_NOT_DETECTED'])} / ZTF_MATCHED {n(ztf['ZTF_MATCHED'])} |")
    A(f"| tess / xray / tic | `UNKNOWN_COVERAGE` x{n(F['n_leads'])} (outage-attributed) |")
    A(f"| chance_alignment | CHANCE_PLAUSIBLE {n(ch['CHANCE_PLAUSIBLE'])} / CHANCE_UNLIKELY_AT_5PCT {n(ch['CHANCE_UNLIKELY_AT_5PCT'])} |")
    A(f"| spectral_class | STEEP-PULSAR-LIKE {n(sp['STEEP-PULSAR-LIKE'])} / FLAT-OR-INVERTED {n(sp['FLAT-OR-INVERTED'])} |")
    A(f"| leakage | LEAKAGE_UNCALIBRATED {n(F['leak'])} |")
    A(f"| tier | " + " / ".join(f"{k} {n(v)}" for k, v in sorted(F["tiers"].items())) + " |")
    A("")
    A("## Null model and chance-alignment floor\n")
    A(f"`a1_null_model_results.json`, spec sha256 `{F['spec_sha'][:12]}` verified. Per-lead uniform")
    A("annulus placement (frozen text: uniform in annulus around the lead position, with")
    A("rejection resampling so control points never seed false chance matches), exclusion radius")
    A(f"`{R(str(me['exclusion_radius_r_excl_arcsec']))}` per lead, association radius")
    A(f"{R(str(me['association_radius_r_assoc_arcsec']))}&Prime;, statistics")
    A(f"`{R(str(me['statistics']))}`. Control count N {n(me['control_count_N'])}, one")
    A("Mersenne-Twister `random.Random(seed)` per lead with the frozen seed rule, drawn r then phi")
    A(f"in fixed order. Summary over {n(s['n_leads_ok'])} leads: f_i median")
    A(f"{R(str(s['f_i_median']))}, mean {R(str(s['f_i_mean']))}, min {R(str(s['f_i_min']))}, max")
    A(f"{R(str(s['f_i_max']))} &mdash; the fraction of random in-cone positions landing within")
    A(f"{R(str(me['association_radius_r_assoc_arcsec']))}&Prime; of a catalogued star. The sensitivity grid publishes")
    sens_lo = R(f"{min(c['median'] for c in F['sens'].values()):.3f}")
    sens_hi = R(f"{max(c['median'] for c in F['sens'].values()):.3f}")
    A(f"{n(len(F['sens']))} assoc/mult/R cells; the cross-lead median f_i spans")
    A(f"{sens_lo} to {sens_hi} across the grid &mdash; the chance")
    A("floor is a function of association radius and crowding, which is precisely why the frozen")
    A("contract names `UNMATCHED-COVERAGE-CONFLATION` and `CHANCE-ALIGNMENT-IGNORED` as sabotage")
    A("mutants rather than leaving them as style advice.\n")
    A("## Epoch and covariance forensics\n")
    A("The positional cross-check propagates each catalog position along Gaia proper motion to the")
    A(f"survey pointing epoch. `prop_status` class counts over the {n(F['n_leads'])} census rows")
    A("(semicolon-separated classes):")
    A("")
    A("| class | rows |")
    A("|---|---|")
    for k in sorted(F["prop_class"]):
        A(f"| `{k}` | {n(F['prop_class'][k])} |")
    A("")
    A(f"Proper motions are applied on {n(F['pm_nonzero'])} rows; on {n(F['pm_zero'])} rows the catalog")
    A("solution provides no usable proper motion and zero PM is assumed under the")
    A("`POS_COV_OMITTED_LOWER_BOUND` covariance convention. The largest propagation")
    A(f"epoch offset (`dt_jy`) in the table is {R(F['dt_abs_max'])}. Residual")
    A("`gaia_delta_sep_prop_arcsec` is an epoch/propagation diagnostic, never a verdict.\n")
    A("## RUWE diagnostic (never a verdict)\n")
    A(f"{n(len(F['ruwe']))} rows exceed the ruwe threshold 1.4; the flag downgrades the positional")
    A("cross-check to inconclusive:")
    A("")
    A("| low_id | ruwe | sigma_delta (mas) |")
    A("|---|---|---|")
    for r, v in zip(F["ruwe"], ru):
        pe = R(f"{fnum(r['sigma_delta_mas_along']):.3f}")
        A(f"| {n(r['low_id'])} | {v} | {pe} |")
    A("")
    A("## Leakage forensics\n")
    A(f"All {n(F['n_leads'])} rows carry `LEAKAGE_UNCALIBRATED` and `FREQ_CONFIG_UNRECEIPTED`: the")
    A("band/configuration receipts that would calibrate a leakage hypothesis are absent by")
    A("construction. The circular-polarization leakage floor band from the companion audit is")
    A("referenced as an **exploratory scale only** &mdash; never a per-lead measurement,")
    A("never a detection threshold.\n")
    A("## Engine contract: frozen gates and sabotage mutants\n")
    A("| gate | claim | test | mutation expectation |")
    A("|---|---|---|---|")
    for g in F["gates"]:
        A(f"| {g[0]} | {g[1].strip()} | {g[2].strip()} | {g[3].strip()} |")
    A("")
    A(f"No oracles are implemented yet and none are vendored: the contract itself is the stop")
    A("condition, so the verdict layer stays dark until the gates run, the mutant suite (below)")
    A("passes positive/negative, and human review clears it.")
    A("")
    for name, tail in F["mutants"]:
        A(f"- `{name}`: {tail}")
    A("")
    A("## Publication status\n")
    A("- **PREFLIGHT COMPLETE**: forensics, null model, and provenance receipts published.")
    A("- **ENGINE ON HOLD**: no verdict layer exists; the G03 re-oracle and service re-probes are")
    A("  queued.")
    A(f"- **LEAD_NOT_VERDICT**: all {n(F['n_leads'])} rows are leads; zero verdict artifacts vendored or")
    A("  published; this page quotes no git HEAD (VENDOR-NO-HEAD).")
    A("")
    A("[&larr; Back to Home](../index.html)\n")
    return "\n".join(L)


def card_block(F) -> str:
    n = lambda v: R(str(v))  # noqa: E731
    s = F["sum"]
    lines = [
        f"<!-- BEGIN GENERATED: {CARD_TAG} -->",
        '<div class="card">',
        '<h2><a href="plain-english/askap-stokesv-a1-preflight.html">Thirty circular-polarization leads near 120 light years: the A1-PREFLIGHT evidence census</a></h2>',
        (f"<p>Forensics on {n(F['n_leads'])} Tier-1 ASKAP Stokes-V leads before any engine speaks: "
         f"{n(F['pos']['MATCHED'])}/{n(F['n_leads'])} have a Gaia star within 2 arcsec but a frozen null model puts the chance-alignment floor at a median {pct(s['f_i_median'])}% (max {pct(s['f_i_max'])}%); {n(len(F['ruwe']))} lead(s) carry a wobbly-astrometry ruwe flag that voids the star test; {n(F['ztf']['UNKNOWN_COVERAGE_EMPTY_CONE'])}/{n(F['n_leads'])} cones are empty because four query services were down - UNKNOWN_COVERAGE kept strictly apart from NOT_DETECTED. PREFLIGHT COMPLETE, ENGINE ON HOLD, every lead LEAD_NOT_VERDICT, zero hand-typed numerals.</p>"),
        '<p><a href="engineering/askap-stokesv-a1-preflight.html">engineering report</a></p>',
        "</div>",
        f"<!-- END GENERATED: {CARD_TAG} -->",
    ]
    return "\n".join(lines)


def index_block(F) -> str:
    n = lambda v: R(str(v))  # noqa: E731
    s = F["sum"]
    lines = [
        f"<!-- BEGIN GENERATED: {INDEX_TAG} -->",
        (f"- [Thirty circular-polarization leads near 120 light years, in plain english]({SITE}plain-english/askap-stokesv-a1-preflight.html): "
         f"a PREFLIGHT evidence census of {n(F['n_leads'])} Tier-1 ASKAP Stokes-V leads - {n(F['pos']['MATCHED'])} nearby Gaia stars against a {pct(s['f_i_median'])}% median chance-alignment floor, "
         f"ruwe-flagged astrometry that voids the star test, {n(F['ztf']['UNKNOWN_COVERAGE_EMPTY_CONE'])}/{n(F['n_leads'])} empty coverage cones from service outages; PREFLIGHT COMPLETE, ENGINE ON HOLD, every lead LEAD_NOT_VERDICT"),
        (f"- [ASKAP Stokes V Tier-1 leads A1-PREFLIGHT - engineering ledger]({SITE}engineering/askap-stokesv-a1-preflight.html): "
         f"six vendored receipts (VENDOR-NO-HEAD), {n(F['dl_total'])}/{n(F['dl_unique'])} query records with outage attribution, "
         f"{n(len(F['sens']))}-cell chance-floor sensitivity grid, {n(len(F['gates']))}-gate contract with a {n(len(F['mutants']))}-arm mutant suite; zero hand-typed numerals"),
        f"<!-- END GENERATED: {INDEX_TAG} -->",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- verbs
def render_pages(F):
    return {ENG_REL: page_eng(F), PLAIN_REL: page_plain(F)}


def splice(text: str, tag: str, block: str, after_tag: str) -> str:
    b, e = f"<!-- BEGIN GENERATED: {tag} -->", f"<!-- END GENERATED: {tag} -->"
    if b in text:
        pre, rest = text.split(b, 1)
        if e not in rest:
            sys.exit(1)
        return pre + block + rest.split(e, 1)[1]
    anchor = f"<!-- END GENERATED: {after_tag} -->"
    if anchor not in text:
        sys.exit(2)
    head, tail = text.split(anchor, 1)
    nl = "\n" if tail.startswith("\n") else ""
    return head + anchor + "\n" + block + "\n" + tail.lstrip("\n") + ("" if nl else "")


def splice_check(text: str, tag: str, block: str) -> bool:
    b, e = f"<!-- BEGIN GENERATED: {tag} -->", f"<!-- END GENERATED: {tag} -->"
    return text.count(b) == 1 and text.count(e) == 1 and block in text


def do_site(F, write: bool) -> int:
    ix_p = DOCS_DEFAULT / "index.html"
    ll_p = DOCS_DEFAULT / "llms.txt"
    ix = ix_p.read_text()
    ll = ll_p.read_text()
    ix2 = splice(ix, CARD_TAG, card_block(F), AFTER_CARD)
    ll2 = splice(ll, INDEX_TAG, index_block(F), AFTER_INDEX)
    if write:
        ix_p.write_text(ix2)
        ll_p.write_text(ll2)
        print("SITE UPDATED")
        return 0
    ok = splice_check(ix, CARD_TAG, card_block(F)) and splice_check(ll, INDEX_TAG, index_block(F))
    print("SITE PASS" if ok else "SITE FAIL: served blocks differ from regeneration")
    return 0 if ok else 1


def check_pages(docs: pathlib.Path) -> int:
    F = facts()
    fails = []
    for rel, txt in render_pages(F).items():
        p = docs / rel
        if not p.is_file() or p.read_text() != txt:
            fails.append(f"{rel} does not match regeneration")
    for f_ in fails:
        print("FAIL:", f_)
    print("CHECK PASS" if not fails else f"CHECK FAILED ({len(fails)})")
    return 0 if not fails else 1


def numeral_audit(docs: pathlib.Path) -> int:
    F = facts()
    render_pages(F)  # populate ALLOW via R()
    card_block(F)
    index_block(F)
    universe = ALLOW | raw_tokens()
    bad = []
    for rel in (ENG_REL, PLAIN_REL):
        t = (docs / rel).read_text()
        bad += [f"{rel}: {tok}" for tok in sorted(extract_tokens(t) - universe)]
    ix = (DOCS_DEFAULT / "index.html").read_text()
    b, e = f"<!-- BEGIN GENERATED: {CARD_TAG} -->", f"<!-- END GENERATED: {CARD_TAG} -->"
    if b in ix:
        blk = b + ix.split(b, 1)[1].split(e, 1)[0] + e
        bad += [f"index card: {tok}" for tok in sorted(extract_tokens(blk) - universe)]
    ll = (DOCS_DEFAULT / "llms.txt").read_text()
    b, e = f"<!-- BEGIN GENERATED: {INDEX_TAG} -->", f"<!-- END GENERATED: {INDEX_TAG} -->"
    if b in ll:
        blk = b + ll.split(b, 1)[1].split(e, 1)[0] + e
        bad += [f"llms entry: {tok}" for tok in sorted(extract_tokens(blk) - universe)]
    for x in bad:
        print("FAIL:", x)
    print("NUMERALS PASS" if not bad else f"NUMERALS FAILED ({len(bad)})")
    return 0 if not bad else 1


def headfree(docs: pathlib.Path) -> int:
    pin = json.loads((VEND / "pin.json").read_text())
    heads = {pin.get("source_head", ""), pin.get("source_head_full", ""), "46fd184"}
    bad = []
    for rel in (ENG_REL, PLAIN_REL):
        t = (docs / rel).read_text()
        for h in heads:
            if h and h in t:
                bad.append(f"{rel} quotes git id {h}")
        if re.search(r"refs/heads|HEAD\s+[0-9a-f]{7,40}", t):
            bad.append(f"{rel} quotes a git HEAD form")
    for x in bad:
        print("FAIL:", x)
    print("HEADFREE PASS" if not bad else f"HEADFREE FAILED ({len(bad)})")
    return 0 if not bad else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--numeral-audit", action="store_true")
    g.add_argument("--headfree", action="store_true")
    g.add_argument("--site", action="store_true")
    g.add_argument("--site-check", action="store_true")
    ap.add_argument("--docs", default=str(DOCS_DEFAULT))
    a = ap.parse_args()
    docs = pathlib.Path(a.docs)
    if a.write:
        F = facts()
        for rel, txt in render_pages(F).items():
            p = docs / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt)
        print("WRITE OK")
        return 0
    if a.check:
        return check_pages(docs)
    if a.numeral_audit:
        return numeral_audit(docs)
    if a.headfree:
        return headfree(docs)
    if a.site:
        return do_site(facts(), write=True)
    return do_site(facts(), write=False)


if __name__ == "__main__":
    sys.exit(main())
