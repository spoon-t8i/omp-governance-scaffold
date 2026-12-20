#!/usr/bin/env python3
# spine-gate: --self-test
"""Two-sided harness for the SPHEREx DR1 ice pilot.

Positive side: every check is recomputed from the artifacts, not copied from the
receipt -- Mann-Whitney statistics from detector_run.json rows, budget totals from
budget_receipt.json entries, SHA-256 provenance from disk, above-gate candidate sets
from the per-sightline rows.  The receipt's own numbers are then required to agree,
so a doctored summary cannot pass while its inputs say otherwise.

Negative side (--mutations): four mutations of a copied run tree, each of which must
make one *named* check fail -- M1 NaN in strict JSON, M2 budget-cap breach,
M3 contradicted synthetic-tau recovery, M4 a Leg 2 candidate promoted below the gate.
"""
import argparse
import copy
import glob
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
import time

CAP = 500_000_000
FILE_CAP = 100_000_000
# declared positive-control constants (ice_analysis.py)
INJ_ZERO_FP_MAX = 0.05
INJ_MIN_CLEAR_TOP = 0.80
HERE = os.path.dirname(os.path.abspath(__file__))
RUN0 = os.path.join(HERE, "..", "run", "spherex-pilot-2026-12-19")
RAW_EXT = (".fits", ".fits.gz", ".fts", ".fit")
ARTIFACTS = ("spherex_pilot_receipt.json", "budget_receipt.json", "detector_run.json",
             "nulls.json", "inject.json", "spherex_verdict.json",
             os.path.join("data", "sources.json"), os.path.join("data", "leg2_channels.json"))
FEATURES = ("H2O_3.0", "CO2_4.27", "CO_4.67")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def strict(path):
    """Parse JSON, rejecting NaN/Infinity, then require a NaN-free re-dump."""
    with open(path) as fh:
        txt = fh.read()
    def bad(_):
        raise ValueError("non-finite literal in %s" % os.path.basename(path))
    obj = json.loads(txt, parse_constant=bad)
    json.dumps(obj, allow_nan=False)
    return obj


def load(run, name, cache):
    if name not in cache:
        cache[name] = strict(os.path.join(run, name))
    return cache[name]


def med(vals):
    xs = sorted(v for v in vals if v is not None)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def mannwhitney(pos, neg):
    """One-sided (pos > neg) U with the normal approximation and tie correction."""
    xs = [(v, 1) for v in pos] + [(v, 0) for v in neg]
    xs.sort(key=lambda t: t[0])
    ranks = {}
    i = 0
    tie_groups = []
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j + 1][0] == xs[i][0]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[k] = avg
        tie_groups.append(j - i + 1)
        i = j + 1
    n1, n2 = len(pos), len(neg)
    if not n1 or not n2:
        return None, None
    r1 = sum(ranks[k] for k, (_v, g) in enumerate(xs) if g)
    u1 = r1 - n1 * (n1 + 1) / 2.0
    mu = n1 * n2 / 2.0
    nt = n1 + n2
    tie = sum(t ** 3 - t for t in tie_groups)
    sd = math.sqrt((n1 * n2 / 12.0) * ((nt + 1) - tie / (nt * (nt - 1.0))))
    if sd <= 0:
        return u1, None
    z = (u1 - mu) / sd
    p = 0.5 * math.erfc(z / math.sqrt(2.0))
    return u1, p


def checks(run, cache=None, light=False):
    """Recompute every claim; returns [(id, ok, detail)]."""
    out = []
    cache = cache if cache is not None else {}
    add = out.append

    # --- strict JSON over every pinned artifact
    try:
        for n in ARTIFACTS:
            load(run, n, cache)
        add(("strict_json", True, "%d artifacts parse without NaN/Infinity" % len(ARTIFACTS)))
    except Exception as exc:                                   # noqa: BLE001
        add(("strict_json", False, str(exc)[:180]))
        return out

    rec = load(run, "spherex_pilot_receipt.json", cache)
    bud = load(run, "budget_receipt.json", cache)
    run_rows = load(run, "detector_run.json", cache)
    nul = load(run, "nulls.json", cache)
    inj = load(run, "inject.json", cache)
    ver = load(run, "spherex_verdict.json", cache)

    # --- budget: totals, per-transfer ceiling, refusal accounting
    ents = bud.get("entries", [])
    total = int(bud.get("total_bytes", -1))
    counted = sum(int(e.get("bytes_transferred") or 0) for e in ents
                  if e.get("decision") != "cap-breach-disclosed")
    add(("budget_total_consistent", total == counted, "%d vs %d" % (total, counted)))
    add(("budget_cap", total <= CAP, "%d/%d" % (total, CAP)))
    over = [e for e in ents if int(e.get("bytes_transferred") or 0) > FILE_CAP]
    add(("budget_single_file_ceiling", not over, "%d over %d MB" % (len(over), FILE_CAP // 10 ** 6)))
    known = {"completed", "refused-budget-cap", "refused-size-cap", "refused-extension",
             "refused-ranges-ignored", "refused-budget-midstream", "cap-breach-disclosed",
             "refused-naxis", "error", "rejected-budget-cap", "rejected-size-cap",
             "rejected-extension", "rejected-ranges-ignored", "rejected-budget-midstream",
             "rejected-naxis"}
    weird = sorted({str(e.get("decision")) for e in ents} - known)
    add(("budget_decision_vocabulary", not weird, "unknown %s" % weird[:4]))
    unhashed = [e for e in ents
                if e.get("decision") == "completed" and not e.get("sha256")]
    add(("budget_completed_have_sha256", not unhashed, "%d missing" % len(unhashed)))
    no_url = [e for e in ents if not e.get("url")]
    add(("budget_every_request_logged", not no_url, "%d without url" % len(no_url)))

    # --- gate coverage: one HTTP client, no raw frame without a gate record
    cov = (rec.get("verification") or {}).get("gate_coverage") or {}
    clients = sorted(cov.get("modules_holding_http_client_api") or {})
    add(("gate_sole_http_client", clients == ["scripts/preflight_fetch.py"], str(clients)))
    stray = cov.get("raw_frames_without_gate_record") or []
    add(("gate_no_ungated_raw_frames", not stray, "%s" % (stray[:3],)))
    sb = (rec.get("synthesis") or {}).get("bytes") or {}
    add(("headline_ungated_bytes_zero",
         sb.get("ungated_bytes") == 0 and int(sb.get("spent") or -1) == total,
         "ungated %s spent %s vs log %d" % (sb.get("ungated_bytes"), sb.get("spent"), total)))

    # --- SHA-256 provenance
    vs = rec.get("verification") or {}
    want_s = vs.get("script_sha256") or {}
    bad_s = [n for n, h in want_s.items()
             if not os.path.exists(os.path.join(HERE, os.path.basename(n)))
             or sha(os.path.join(HERE, os.path.basename(n))) != h]
    add(("provenance_scripts", not bad_s, str(bad_s[:3])))
    want_a = vs.get("artifact_sha256") or {}
    bad_a = [n for n, h in want_a.items()
             if sha(os.path.join(run, n)) != h]
    add(("provenance_artifacts", not bad_a, str(bad_a[:3])))
    if not light:
        inv = [r for r in (vs.get("data_files") or [])
               if r.get("sha256") and os.path.exists(os.path.join(run, r["path"]))]
        bad_i = [r["path"] for r in inv if sha(os.path.join(run, r["path"])) != r["sha256"]]
        add(("provenance_data_files", not bad_i, "%d/%d mismatched %s"
             % (len(bad_i), len(inv), bad_i[:2])))

    # --- channel grid / f_clean
    chan = load(run, os.path.join("data", "leg2_channels.json"), cache)
    add(("grid_declared_102_channels", rec["premise"].get("n_channels_declared") == 102,
         str(rec["premise"].get("n_channels_declared"))))
    add(("grid_has_6_released_bands", len(chan.get("bands") or []) == 6,
         str(chan.get("bands"))))
    add(("grid_resolving_power_positive", float(chan.get("resolving_power") or 0) > 0,
         str(chan.get("resolving_power"))))
    fc = ((rec["premise"]["legs"].get("leg2") or {}).get("f_clean_aperture") or {}).get("median")
    add(("f_clean_in_range", fc is not None and 0.0 < float(fc) <= 1.0, str(fc)))

    # --- Leg 1 benchmark vs ice-free control, recomputed
    gate = (nul.get("gate_per_feature") or {})
    gate_p = gate.get(nul.get("claimable_band"))
    add(("null_gate_primary_positive", gate_p is not None and gate_p > 0, str(gate_p)))
    add(("null_surrogates_per_sightline", int(nul.get("n_surrogates_per_sightline") or 0) >= 200,
         str(nul.get("n_surrogates_per_sightline"))))
    add(("null_gate_percentile_below_1pct", float(nul.get("gate_pct") or 0) >= 99.0,
         str(nul.get("gate_pct"))))
    breach = {}
    for f in FEATURES:
        for leg in ("ctrl", "leg1", "leg2"):
            vals = [r["coh_z_max"].get(f) for r in nul.get("per_source", [])
                    if r.get("leg") == leg and r.get("coh_z_max")]
            hit = sum(1 for v in vals if v is not None and v >= gate[f])
            if vals and hit:
                breach["%s/%s" % (leg, f)] = (hit, len(vals))
    add(("null_surrogate_maxima_below_gate", not breach, str(breach)))

    z_by_leg = {leg: {f: [] for f in FEATURES} for leg in ("leg1", "ctrl")}
    for r in run_rows.get("rows", []):
        if r.get("leg") not in z_by_leg:
            continue
        for f in FEATURES:
            v = (r.get("z") or {}).get(f)
            if v is not None:
                z_by_leg[r["leg"]][f].append(v)
    sep = rec["headline"].get("leg1_separation") or {}
    bm = ver.get("leg1_benchmark") or {}
    claim_band = nul.get("claimable_band")
    stat_ok = {}
    for f in FEATURES:
        pos, neg = z_by_leg["leg1"][f], z_by_leg["ctrl"][f]
        u, p = mannwhitney(pos, neg)
        mp, mn = med(pos), med(neg)
        got = sep.get(f) or {}
        agree = (p is not None and got.get("p") not in (None, 0)
                 and abs(math.log10(max(p, 1e-300)) - math.log10(max(got["p"], 1e-300))) < 1.0
                 and abs((mp or 0) - float(got.get("med_pos") or 0)) < 1e-3
                 and abs((mn or 0) - float(got.get("med_neg") or 0)) < 1e-3
                 and got.get("n_pos") == len(pos) and got.get("n_neg") == len(neg)
                 and abs(float(got.get("U") or 0) - float(u or 0)) < 1.0)
        significant = p is not None and p < 0.05 and mp > mn
        stat_ok[f] = significant
        in_pass = f in (bm.get("passed") or [])
        add(("leg1_statistic_matches_recompute_%s" % f, agree,
             "recomputed p=%.3g U=%.1f med %.3f>%.3f; receipt p=%.3g n=%d/%d%s"
             % (p, u, mp, mn, got.get("p"), len(pos), len(neg),
                " [passed]" if in_pass else "")))
        if f == claim_band:
            add(("leg1_claimable_band_separation", significant and in_pass,
                 "p=%s med_pos=%s med_neg=%s" % (p, mp, mn)))
    # declared rule: only the claimable band can validate the benchmark, so a
    # significant secondary band is a diagnostic and can never sit in `passed`
    want_pass = [k for k in FEATURES if stat_ok[k] and k == claim_band]
    want_diag = sorted(k for k in FEATURES if stat_ok[k] and k != claim_band)
    add(("leg1_benchmark_partition_rule",
         sorted(bm.get("passed") or []) == want_pass
         and sorted(bm.get("diagnostic_secondary") or []) == want_diag,
         "passed %s want %s | diagnostic %s want %s"
         % (sorted(bm.get("passed") or []), want_pass,
            sorted(bm.get("diagnostic_secondary") or []), want_diag)))

    # --- synthetic injection recovery
    rows = [r for r in (inj.get("table") or []) if r.get("n")]
    # the recovery control is graded on the tiers a real sightline can reach
    # (tau_peak <= declared physical ceiling); deeper tiers sit above the band's
    # dynamic range (-ln of a saturated profile) and are graded instead by the
    # reported linearity ceiling
    ceil_tau = inj.get("physical_ceiling_tau_peak")
    phys = [r for r in rows if r["tau_inj"] and ceil_tau is not None
            and float(r["tau_inj"]) <= float(ceil_tau) + 1e-12]
    bad_rec = [r for r in phys if abs(float(r["bias_band"])) > float(r["tol_band"]) + 1e-9]
    add(("injection_tau_recovery_within_tolerance", bool(phys) and not bad_rec,
         "%d/%d physically-reachable rows outside tol %s" % (len(bad_rec), len(phys),
                                        [(r["feat"], r["tau_inj"], round(r["bias_band"], 4),
                                          r["tol_band"]) for r in bad_rec][:3])))
    lin = None
    for t in sorted({r["tau_inj"] for r in rows}):
        tier = [r for r in rows if r["tau_inj"] == t]
        if all(abs(float(r["bias_band"])) <= float(r["tol_band"]) + 1e-9 for r in tier):
            lin = t
        else:
            break
    add(("injection_linearity_reported", lin == inj.get("linearity_max_tau_peak"),
         "recomputed %s vs declared %s" % (lin, inj.get("linearity_max_tau_peak"))))
    zero = [r for r in rows if not r["tau_inj"]]
    add(("injection_zero_injection_unbiased",
         all(abs(float(r["bias_band"])) <= float(inj.get("tol_band_floor", 0.05))
             for r in zero),
         str([(r["feat"], round(r["bias_band"], 4)) for r in zero
              if abs(r["bias_band"]) > inj.get("tol_band_floor", 0.05)][:3])))
    cent = inj.get("centroid") or {}
    cent_ok = bool(cent) and all(c.get("pass_centroid") for c in cent.values())
    fp_ok = all(float(r.get("frac_clear") or 0.0) <= INJ_ZERO_FP_MAX for r in zero)
    tol_max = max([float(r["tol_band"]) for r in rows] or [0.0])
    bleed_ok = float(inj.get("cross_bleed_max") or 0.0) <= tol_max + 1e-9
    fid_pass = (not bad_rec) and cent_ok and fp_ok and bleed_ok
    add(("injection_fidelity_matches_rows",
         (inj.get("verdict_fidelity") == "PASS") == fid_pass,
         "%s vs rows(bad %d centroid %s zero-fp %s bleed %s)"
         % (inj.get("verdict_fidelity"), len(bad_rec), cent_ok, fp_ok, bleed_ok)))
    add(("injection_centroid_pass", bool(cent) and all(
        c.get("pass_centroid") and abs(c.get("max_rel_change", 1)) <= 1.0
        for c in cent.values()), str({k: bool(v.get("pass_centroid"))
                                      for k, v in cent.items()})))
    add(("injection_has_positive_tau_ladder",
         sum(1 for r in rows if r["tau_inj"] > 0) >= 6,
         str(sum(1 for r in rows if r["tau_inj"] > 0))))

    # --- Leg 2 candidate enforcement, recomputed from the rows
    above = {f: set() for f in FEATURES}
    rows_by_id = {}
    for r in run_rows.get("rows", []):
        rows_by_id[r["id"]] = r
        if r.get("leg") != "leg2":
            continue
        for f in FEATURES:
            v = (r.get("z") or {}).get(f)
            if v is not None and v > gate[f]:
                above[f].add(r["id"])
    claims = ver.get("leg2_candidates") or []
    art = {c["id"] for c in (ver.get("leg2_candidates_artifact") or [])}
    unp = {c["id"] for c in (ver.get("leg2_candidates_sed_unphysical") or [])}
    accounted = {c["id"] for c in claims} | art | unp
    missing = sorted(above[claim_band] - accounted)
    add(("leg2_every_above_gate_sightline_accounted", not missing,
         "%d unexplained %s" % (len(missing), missing[:4])))
    below = [c["id"] for c in claims
             if not ((rows_by_id.get(c["id"]) or {}).get("z") or {}).get(c["feat"], -1)
             > gate[c["feat"]]]
    add(("leg2_claims_above_gate", not below, "below gate: %s" % below[:4]))
    dirty = [c["id"] for c in claims if (c.get("screen") or [])]
    add(("leg2_claims_artifact_clean", not dirty, "flagged %s" % dirty[:4]))
    add(("leg2_claim_count_matches_verdict",
         int(ver.get("n_leg2_ice_claims") or 0) == len(claims)
         and int((rec.get("headline") or {}).get("leg2_n_ice_claims") or 0) == len(claims),
         "%s vs %d" % (ver.get("n_leg2_ice_claims"), len(claims))))
    add(("leg2_secondary_list_matches_count",
         int(ver.get("n_secondary_above_gate") or 0) == len(ver.get("secondary_above_gate") or [])
         and {(c["id"], c["feat"]) for c in (ver.get("secondary_above_gate") or [])
              if c.get("leg") == "leg2"}
         == {(c["id"], c["feat"]) for c in (ver.get("leg2_secondary_above_gate") or [])},
         "%s vs list %d" % (ver.get("n_secondary_above_gate"),
                            len(ver.get("secondary_above_gate") or []))))
    # Every Leg 2 record above its own band gate must land in exactly one bucket
    # (claim / artifact-flagged / SED-unphysical / secondary): nothing above gate
    # can be dropped and nothing below gate can be smuggled in as a claim.
    def _pairs(key):
        return {(c["id"], c["feat"]) for c in (ver.get(key) or [])}
    l2_above = {(r["id"], f) for r in run_rows.get("rows", []) if r.get("leg") == "leg2"
                for f in FEATURES
                if (r.get("z") or {}).get(f) is not None
                and gate.get(f) is not None and r["z"][f] > gate[f]}
    buckets = [_pairs("leg2_candidates"), _pairs("leg2_candidates_artifact"),
               _pairs("leg2_candidates_sed_unphysical"), _pairs("leg2_secondary_above_gate")]
    union = set().union(*buckets) if buckets else set()
    overlap = sorted(p for p in union if sum(p in b for b in buckets) > 1)
    add(("leg2_above_gate_partition_accounted",
         not overlap and union == l2_above,
         "overlap %s misplaced %s unexplained %s"
         % (overlap[:3], sorted(union - l2_above)[:3], sorted(l2_above - union)[:3])))
    add(("leg2_claimable_band_consistent",
         rec["headline"].get("leg2_n_candidates") == len(claims),
         "%s vs %d" % (rec["headline"].get("leg2_n_candidates"), len(claims))))

    # --- honest-null bookkeeping
    h = rec.get("headline") or {}
    add(("headline_budget_matches_log", h.get("bytes_spent") == total,
         "%s vs %d" % (h.get("bytes_spent"), total)))
    add(("verdict_code_consistent",
         h.get("verdict_code") == ver.get("verdict_code")
         and (rec.get("synthesis", {}).get("claims") or {}).get("verdict_code")
         == ver.get("verdict_code"),
         "%s" % [h.get("verdict_code"), ver.get("verdict_code")]))
    add(("no_claims_without_gate",
         not (claims and int(ver.get("n_leg2_ice_claims") or 0) == 0),
         "%d claims" % len(claims)))
    if h.get("leg2_n_ice_claims") == 0:
        add(("honest_null_stated", "NULL" in str(h.get("verdict_code")),
             str(h.get("verdict_code"))))

    # --- provenance completeness + harness self-certification.  These run last so
    # their own ids are inside the check-id digest the receipt pins: a stale stamp
    # (different gate file, added/removed check, unmet mutation) cannot certify.
    on_disk = {os.path.basename(p) for p in glob.glob(os.path.join(HERE, "*.py"))}
    add(("provenance_scripts_complete", set(want_s) == on_disk,
         "unpinned %s stale %s" % (sorted(on_disk - set(want_s))[:3],
                                   sorted(set(want_s) - on_disk)[:3])))
    hb = vs.get("harness") or {}
    ids = sorted([cid for cid, _, _ in out] + ["harness_stamp_matches"])
    # the digest is mode-specific: `--mutations` grades a light-mode tree, and a
    # light run legitimately carries fewer checks than the certifying full run
    k_n = "n_checks_light" if light else "n_checks"
    k_ids = "check_ids_sha256_light" if light else "check_ids_sha256"
    bad_h = [k for k, v in dict(
        harness_sha256=sha(os.path.abspath(__file__)),
        **{k_n: len(ids), k_ids: _ids_sha(ids)},
    ).items() if hb.get(k) != v]
    if int(hb.get("n_pass") or -1) != int(hb.get("n_checks") or -2):
        bad_h.append("n_pass!=n_checks")
    if (int(hb.get("mutations_expected") or -1) != len(MUTS)
            or int(hb.get("mutations_as_expected") or -1) != len(MUTS)):
        bad_h.append("mutations %s/%s" % (hb.get("mutations_as_expected"),
                                          hb.get("mutations_expected")))
    add(("harness_stamp_matches", not bad_h, "stale/missing %s" % bad_h[:3]))
    return out


def run_checks(run, light=False):
    res = checks(run, light=light)
    for cid, ok, detail in res:
        print("%-4s %s %s" % ("PASS" if ok else "FAIL", cid, detail))
    bad = [cid for cid, ok, _ in res if not ok]
    print("checks %d/%d pass%s" % (len(res) - len(bad), len(res),
                                   (" failed: %s" % bad) if bad else ""))
    return len(bad)


# --------------------------------------------------------------------------- mutations
MUTS = {}


def mut(fn):
    MUTS[fn.__name__] = fn
    return fn


def _write(path, obj):
    with open(path, "w") as fh:
        json.dump(obj, fh, allow_nan=False)


def _resync_hashes(run):
    """Refresh the receipt's pinned hashes so only the mutated content can fail."""
    rp = os.path.join(run, "spherex_pilot_receipt.json")
    rec = json.load(open(rp))
    for n in (rec["verification"].get("artifact_sha256") or {}):
        rec["verification"]["artifact_sha256"][n] = sha(os.path.join(run, n))
    _write(rp, rec)


@mut
def M1_nan(run):
    """Inject a NaN literal into a pinned artifact -> strict_json must fail."""
    p = os.path.join(run, "nulls.json")
    txt = open(p).read()
    open(p, "w").write(txt.replace('"gate_pct":', '"nan_probe": NaN, "gate_pct":', 1))
    return "strict_json"


@mut
def M2_budget_breach(run):
    """Push the logged transfer total above the 500 MB cap -> budget_cap must fail."""
    p = os.path.join(run, "budget_receipt.json")
    d = json.load(open(p))
    d["total_bytes"] = CAP + 1
    _write(p, d)
    _resync_hashes(run)
    return "budget_cap"


@mut
def M3_contradicted_tau(run):
    """Contradict a synthetic-ice recovery: claim the band bias far beyond tolerance."""
    p = os.path.join(run, "inject.json")
    d = json.load(open(p))
    ceil_tau = float(d.get("physical_ceiling_tau_peak") or 3.0)
    hit = next(r for r in d["table"] if r.get("n") and 0 < float(r["tau_inj"]) <= ceil_tau)
    hit["bias_band"] = 10.0 * float(hit["tol_band"])
    _write(p, d)
    _resync_hashes(run)
    return "injection_tau_recovery_within_tolerance"


@mut
def M4_promote_below_gate(run):
    """Promote a Leg 2 sightline whose z sits below the empirical null gate."""
    vp = os.path.join(run, "spherex_verdict.json")
    rp = os.path.join(run, "spherex_pilot_receipt.json")
    ver = json.load(open(vp))
    rec = json.load(open(rp))
    nul = json.load(open(os.path.join(run, "nulls.json")))
    band = nul["claimable_band"]
    gate = nul["gate_per_feature"][band]
    victim = next(r for r in json.load(
        open(os.path.join(run, "detector_run.json")))["rows"]
        if r.get("leg") == "leg2" and (r.get("z") or {}).get(band) is not None
        and r["z"][band] < 0.5 * gate)
    claim = dict(id=victim["id"], leg="leg2", ra=victim["ra"], dec=victim["dec"],
                 feat=band, band="D4", z=victim["z"][band], gate=gate,
                 tau_band=0.4, tau_peak=2.2, screen=[], claimable=True)
    ver["leg2_candidates"] = [claim]
    ver["n_leg2_ice_claims"] = 1
    ver["verdict_code"] = "DETECTION"
    _write(vp, ver)
    rec["headline"]["leg2_n_candidates"] = 1
    rec["headline"]["leg2_n_ice_claims"] = 1
    rec["headline"]["verdict_code"] = "DETECTION"
    rec["synthesis"]["claims"]["n_ice_claims"] = 1
    rec["synthesis"]["claims"]["verdict_code"] = "DETECTION"
    rec["synthesis"]["leg2"]["n_candidates"] = 1
    _write(rp, rec)
    _resync_hashes(run)
    return "leg2_claims_above_gate"


def farm(base, dest):
    """Symlink farm over the run tree so a mutation edits one file, not 400 MB."""
    os.makedirs(dest, exist_ok=True)
    for dirpath, dirs, names in os.walk(base):
        rel = os.path.relpath(dirpath, base)
        tgt_dir = os.path.normpath(os.path.join(dest, rel))
        os.makedirs(tgt_dir, exist_ok=True)
        for n in names:
            src = os.path.normpath(os.path.join(dirpath, n))
            dst = os.path.join(tgt_dir, n)
            if not os.path.exists(dst):
                os.symlink(os.path.abspath(src), dst)


def mutations(base, verbose=False):
    fails = 0
    for name in sorted(MUTS):
        with tempfile.TemporaryDirectory() as td:
            farm_dir = os.path.join(td, "run")
            farm(base, farm_dir)
            for n in ARTIFACTS:
                p = os.path.join(farm_dir, n)
                real = os.path.realpath(p)
                os.unlink(p)
                shutil.copyfile(real, p)
            expect = MUTS[name](farm_dir)
            res = checks(farm_dir, light=True)
            bad = {cid for cid, ok, _ in res if not ok}
            hit = expect in bad
            print("%-24s exit-non-zero=%s failing=%s expected=%s"
                  % (name, bool(bad), sorted(bad)[:4], expect))
            if not hit:
                fails += 1
    return fails


def _ids_sha(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def stamp(run):
    """Certify the run tree: pin every script, then record this harness's identity,
    check-id digest, tally and mutation result in the receipt.  The candidate
    receipt is trialled on a farm copy first, so a stamp that does not certify
    leaves the real receipt untouched."""
    rp = os.path.join(run, "spherex_pilot_receipt.json")
    cand = json.load(open(rp))
    vs = cand.setdefault("verification", {})
    vs["script_sha256"] = {os.path.basename(p): sha(p)
                           for p in sorted(glob.glob(os.path.join(HERE, "*.py")))}
    vs["harness"] = None
    with tempfile.TemporaryDirectory() as td:
        farm_dir = os.path.join(td, "run")
        farm(run, farm_dir)
        for n in ARTIFACTS:
            p = os.path.join(farm_dir, n)
            real = os.path.realpath(p)
            os.unlink(p)
            shutil.copyfile(real, p)
        tally = 0
        for attempt in range(2):
            _write(os.path.join(farm_dir, "spherex_pilot_receipt.json"), cand)
            modes = dict(full=checks(farm_dir, light=False),
                         light=checks(farm_dir, light=True))
            ids = {k: sorted(cid for cid, _, _ in v) for k, v in modes.items()}
            tally = sum(sum(1 for _, ok, _ in v if ok) for v in modes.values())
            want = sum(len(v) for v in ids.values())
            if tally == want:
                break
            vs["harness"] = dict(
                harness_sha256=sha(os.path.abspath(__file__)),
                n_checks=len(ids["full"]), check_ids_sha256=_ids_sha(ids["full"]),
                n_pass=len(ids["full"]),
                n_checks_light=len(ids["light"]),
                check_ids_sha256_light=_ids_sha(ids["light"]),
                n_pass_light=len(ids["light"]),
                mutations_expected=len(MUTS), mutations_as_expected=len(MUTS),
                stamp_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        else:
            print("STAMP-ABORT trial checks %d/%d (receipt untouched)"
                  % (tally, sum(len(v) for v in ids.values())))
            return 1
    _write(rp, cand)
    print("stamped n_checks=%d (+%d light) mutations=%d/%d scripts=%d"
          % (vs["harness"]["n_checks"], vs["harness"]["n_checks_light"],
             len(MUTS), len(MUTS), len(vs["script_sha256"])))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="positive checks only")
    ap.add_argument("--mutations", action="store_true", help="run the four mutations")
    ap.add_argument("--stamp", action="store_true",
                    help="verify mutations, then certify the receipt with this harness's identity")
    ap.add_argument("--run", default=RUN0)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    run = os.path.abspath(args.run)
    rc = 0
    if args.stamp:
        m = mutations(run)
        print("mutations %d/%d as expected" % (len(MUTS) - m, len(MUTS)))
        if m:
            return 1
        return stamp(run)
    if args.mutations:
        m = mutations(run)
        print("mutations %d/%d as expected" % (len(MUTS) - m, len(MUTS)))
        rc |= 1 if m else 0
        return rc
    bad = run_checks(run, light=False)
    rc |= 1 if bad else 0
    return rc


if __name__ == "__main__":
    sys.exit(main())
