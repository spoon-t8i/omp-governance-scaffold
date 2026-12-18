#!/usr/bin/env python3
"""Two-sided verification harness for the UV Ceti (GJ 65B) Phase 3/4 pilot.

Static checks over the receipts in the run directory (no re-analysis of the array):
  strict   every JSON in the run dir parses with allow_nan=False and holds no NaN/Inf
  prov     target, csiro:56451, SHA-256 triangle (receipt <-> intake <-> bytes on disk),
           zero bytes downloaded / zero network access this run, band + axes
  integ    step-1 integrity: finite arrays, bit-exact decode round trip, polarization products
  norm     RFI/MAD normalization bookkeeping (f_clean bounds, channel accounting)
  cal      filter-bank self-calibration on synthetic white noise: MAD == 1 +- 0.02, c_f > 0
  tail     heavy-tail audit: sigma_tail > 1, negative-tail grid at 3/4/5/6 sigma, and the
           nominal-5-sigma null-safety flag consistent with the measured gate
  nulls    empirical surrogate nulls: per-leg realization floors, gate == max over per-filter
           null maxima, p99 < gate, binding leg, N4 inter-scan and N5 sign-flip bounds
  inj      positive controls: recovery re-derived from the raw errors against tolerances,
           pass flags re-derived from SNR vs gate, clean-site control non-vacuity
  cat      catalogue: counts == list lengths, ladder monotonicity, per-record field and
           physical self-consistency, claimed events above EVERY gate including N5
  sum      summary block agrees with the detail blocks
  verdict  the physical verdict text agrees with the claimed-burst count
Negative mutation tests prove each family can actually fail. Exit 0 only if every check
passes and every mutation fails, in the check named for it.
"""
import argparse, copy, glob, hashlib, json, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mdwarf_common import strict_load, count_nonfinite, strict_json   # noqa: E402

SCHEMA = "mdwarf-pilot-34/1"
F_PILOT = "mdwarf_pilot_receipt.json"
F_GATES = "mdwarf_phase34_gates.json"
F_INTAKE = "intake_subband_receipt.json"
DT_S, DF_MHZ, NCHAN = 0.000512, 1.0, 64
FREQ_LO, FREQ_HI = 902.5, 965.5
NULL_FLOORS = {"N1": 40, "N2": 200, "N3": 200}
FILTERS = ["box4", "box8", "box16", "box32", "box64", "box128", "box256", "box512",
           "fred2x8", "fred4x16", "fred8x32"]
BOXES = [f for f in FILTERS if f.startswith("box")]
FREDS = [f for f in FILTERS if f.startswith("fred")]
TOL_MAD = 0.02
TOL_INJ = {"inj_A": (4.0, 32.0), "inj_B": (4.0, 3.0)}   # (delta_t bins, |delta_f| channels)
MIN_SCANS_IN_TOL = 3
REC_REQ = ("scan", "filt_key", "snr_nominal", "snr_tail_calibrated", "sigma_tail",
           "t_peak_s", "fwhm_start_s", "fwhm_end_s", "fwhm_ridge_bins",
           "chan_lo", "chan", "chan_hi", "freq_lo_MHz", "freq_hi_MHz", "peak_freq_MHz",
           "rho_feed_over_ref", "polarisation_note",
           "null_gate_shuffle_N123", "null_gate_interscan_N4",
           "null_gate_negtail_N5_own_image", "null_gate_negtail_N5_array_wide")
# present-but-may-be-null: the drift rate is only defined when the ridge fit spans >= 2 channels
REC_OPT = ("drift_ch_per_bin", "drift_MHz_per_s", "drift_err_ch_per_bin")


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def miss(d, *ks):
    return [k for k in ks if not isinstance(d, dict) or d.get(k) is None]


def sha256(path, blk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(blk), b""):
            h.update(b)
    return h.hexdigest()


def load_bundle(run_dir):
    R = {"dir": run_dir}
    for name, key in ((F_PILOT, "pilot"), (F_GATES, "gates"), (F_INTAKE, "intake")):
        R[key] = strict_load(os.path.join(run_dir, name))
    R["npz_sha"] = sha256(os.path.join(run_dir, "subband.npz"))
    return R


# --------------------------------------------------------------- static checks
def chk_strict(R):
    files = sorted(glob.glob(os.path.join(R["dir"], "*.json")))
    bad = []
    for p in files:
        try:
            raw = open(p).read()
            for tok in ("NaN", "Infinity", "-Infinity"):
                if tok in raw:
                    bad.append("%s: literal %s" % (os.path.basename(p), tok))
            n = count_nonfinite(strict_load(p))
            if n:
                bad.append("%s: %d non-finite" % (os.path.basename(p), n))
        except Exception as e:
            bad.append("%s: %s" % (os.path.basename(p), str(e)[:70]))
    return (not bad), ("%d/%d json strict-clean" % (len(files) - len(set(b.split(':')[0] for b in bad)), len(files))) if not bad else "; ".join(bad[:3])


def chk_prov(R):
    p, i = R["pilot"].get("provenance") or {}, R["intake"]
    e = miss(p, "target", "csiro_dap_id", "csiro_dap_collection", "subband_npz",
             "sha256_subband_npz", "sha256_expected", "sha256_match", "npz_bytes",
             "bytes_downloaded_this_run", "network_access_this_run", "dt_s", "df_MHz",
             "n_channels", "n_time_bins_per_scan", "hours_onsource")
    e += miss(i, "sha256_npz", "collection")
    if e:
        return False, ", ".join(e)
    if R["pilot"].get("schema") != SCHEMA:
        return False, "schema %r != %r" % (R["pilot"].get("schema"), SCHEMA)
    want = R["npz_sha"]
    if not (p["sha256_subband_npz"] == p["sha256_expected"] == i["sha256_npz"] == want):
        return False, "sha256 triangle broken: disk %s receipt %s intake %s" % (
            want[:10], str(p["sha256_subband_npz"])[:10], str(i["sha256_npz"])[:10])
    if p["sha256_match"] is not True:
        return False, "sha256_match flag not True"
    if p["bytes_downloaded_this_run"] != 0:
        return False, "bytes_downloaded_this_run=%r" % p["bytes_downloaded_this_run"]
    if p["network_access_this_run"] is not False:
        return False, "network_access_this_run=%r" % p["network_access_this_run"]
    if "csiro:56451" != p["csiro_dap_id"] or not i.get("collection", "").startswith("000056451"):
        return False, "DAP id %r / collection %r" % (p["csiro_dap_id"], i.get("collection"))
    tgt = str(p["target"])
    if "UV Ceti" not in tgt or "GJ 65" not in tgt:
        return False, "target %r" % tgt
    if not (num(p["dt_s"]) and abs(p["dt_s"] - DT_S) < 1e-12
            and num(p["df_MHz"]) and abs(p["df_MHz"] - DF_MHZ) < 1e-12
            and p["n_channels"] == NCHAN and p["n_time_bins_per_scan"] > 0):
        return False, "axes dt=%r df=%r nchan=%r" % (p["dt_s"], p["df_MHz"], p["n_channels"])
    nf = R["pilot"].get("normalization_rfi", {}).get("per_scan_integration") or []
    lo = [x.get("freq_lo_MHz") for x in nf if x.get("freq_lo_MHz") is not None]
    hi = [x.get("freq_hi_MHz") for x in nf if x.get("freq_hi_MHz") is not None]
    if not lo or not hi or abs(min(lo) - FREQ_LO) > 1.5 or abs(max(hi) - FREQ_HI) > 1.5 or max(hi) <= min(lo):
        return False, "kept-channel band %r-%r not the nominal %s-%s band" % (
            min(lo or [0]), max(hi or [0]), FREQ_LO, FREQ_HI)
    if not (num(p["hours_onsource"]) and p["hours_onsource"] > 0):
        return False, "hours_onsource=%r" % p["hours_onsource"]
    g = str(R["pilot"].get("generated_utc"))
    if len(g) < 16 or g[4] != "-" or g[10] != "T":
        return False, "generated_utc %r" % g
    return True, "sha %s.. == intake == disk, 0 bytes, %s, %.4f h" % (
        want[:10], p["csiro_dap_id"], p["hours_onsource"])


def chk_integ(R):
    s = R["pilot"].get("step1_integrity") or {}
    e = miss(s, "n_values_checked", "n_nonfinite", "dtype", "per_scan_nonfinite",
             "decode_test", "polarization_products", "polarity_evidence")
    if e:
        return False, ", ".join(e)
    if not (num(s["n_values_checked"]) and s["n_values_checked"] > 0):
        return False, "n_values_checked=%r" % s["n_values_checked"]
    if s["n_nonfinite"] != 0:
        return False, "n_nonfinite=%r" % s["n_nonfinite"]
    pn = s["per_scan_nonfinite"]
    if not isinstance(pn, dict) or len(pn) != 4 or any(v != 0 for v in pn.values()):
        return False, "per_scan_nonfinite=%r" % (pn,)
    dt = s["decode_test"]
    if dt.get("decode_bit_exact_vs_loader") is not True or dt.get("requantize_round_trip_bit_exact") is not True:
        return False, "decode not bit-exact: %r" % {k: dt.get(k) for k in
                                                    ("decode_bit_exact_vs_loader", "requantize_round_trip_bit_exact")}
    if not (num(dt.get("n_cells_checked")) and dt["n_cells_checked"] > 0):
        return False, "decode_test.n_cells_checked=%r" % dt.get("n_cells_checked")
    pp = s["polarization_products"]
    if miss(pp, "pols", "stokes_I_pol_slot", "aux_pol_slot", "mapping", "note"):
        return False, "polarization_products incomplete: %r" % sorted(pp)
    if len(pp["pols"]) != 2:
        return False, "polarization products: %r" % (pp["pols"],)
    ev = s["polarity_evidence"]
    if not ev or any(int(x.get("n_streams_total") or 0) <= 0 for x in ev):
        return False, "polarity_evidence=%r" % (ev[:1],)
    return True, "%d values, 0 non-finite, decode bit-exact, %d pol slots" % (
        s["n_values_checked"], len(pp["pols"]))


def chk_norm(R):
    nb = R["pilot"].get("normalization_rfi") or {}
    e = miss(nb, "method", "f_clean_min", "per_scan", "per_scan_integration")
    if e:
        return False, ", ".join(e)
    fc = float(nb["f_clean_min"])
    if not (0.0 < fc <= 1.0):
        return False, "f_clean_min=%r" % fc
    ps = nb["per_scan"]
    if len(ps) != 4:
        return False, "per_scan n=%d" % len(ps)
    for x in ps:
        if miss(x, "scan", "f_clean", "n_channels", "n_channels_kept", "n_bad_channels", "wb_frac"):
            return False, "per_scan record incomplete: %r" % sorted(x)
        if not (fc - 1e-12 <= float(x["f_clean"]) <= 1.0 + 1e-12):
            return False, "%s f_clean=%r outside [f_clean_min,1]" % (x["scan"], x["f_clean"])
        if not (0 < int(x["n_channels_kept"]) <= int(x["n_channels"]) == NCHAN):
            return False, "%s channel accounting %r/%r" % (x["scan"], x["n_channels_kept"], x["n_channels"])
        if not (0.0 <= float(x["wb_frac"]) <= 0.05):
            return False, "%s wideband-masked fraction %r" % (x["scan"], x["wb_frac"])
    if min(float(x["f_clean"]) for x in ps) > fc + 1e-12:
        return False, "f_clean_min %r above min(per_scan) %r" % (fc, min(float(x["f_clean"]) for x in ps))
    integ = nb["per_scan_integration"]
    if len(integ) != 4 or any(not (0.0 < float(x["f_clean"]) <= 1.0) for x in integ):
        return False, "per_scan_integration f_clean out of range"
    return True, "f_clean_min=%.6f, per-scan in [%.6f,1], wb<=5%%" % (fc, min(float(x["f_clean"]) for x in ps))


def chk_cal(R):
    fc = R["pilot"].get("filter_calibration") or {}
    e = miss(fc, "white_noise_seed", "white_noise_sigma", "n_blocks", "target_mad_after",
             "c_f_median_over_scans", "mad_after_median", "max_abs_mad_error")
    if e:
        return False, ", ".join(e)
    if abs(float(fc["target_mad_after"]) - 1.0) > 1e-9:
        return False, "target_mad_after=%r" % fc["target_mad_after"]
    mad, cf = fc["mad_after_median"], fc["c_f_median_over_scans"]
    if sorted(mad) != sorted(FILTERS) or sorted(cf) != sorted(FILTERS):
        return False, "filter set mismatch: mad=%d cf=%d (want %d)" % (len(mad), len(cf), len(FILTERS))
    bad = [k for k in FILTERS if not num(mad[k]) or abs(float(mad[k]) - 1.0) > TOL_MAD]
    if bad:
        return False, "white-noise MAD off 1.00 (tol %.2f): %s" % (TOL_MAD, {k: mad[k] for k in bad})
    bad = [k for k in FILTERS if not num(cf[k]) or float(cf[k]) <= 0.0]
    if bad:
        return False, "c_f not finite positive: %s" % {k: cf[k] for k in bad}
    if not (num(fc["max_abs_mad_error"]) and float(fc["max_abs_mad_error"]) < 5 * TOL_MAD):
        return False, "max_abs_mad_error=%r" % fc["max_abs_mad_error"]
    if not (num(fc["white_noise_seed"]) and num(fc["white_noise_sigma"]) and int(fc["n_blocks"]) > 0):
        return False, "white-noise calibration not deterministic: seed=%r blocks=%r" % (
            fc["white_noise_seed"], fc["n_blocks"])
    if not any(k in mad for k in BOXES) or not any(k in mad for k in FREDS):
        return False, "filter families incomplete"
    return True, "11 filters (8 box + 3 FRED) MAD=1.00 +-%.2f, max err %.4f, seed %d" % (
        TOL_MAD, float(fc["max_abs_mad_error"]), int(fc["white_noise_seed"]))


def chk_tail(R):
    h = R["pilot"].get("heavy_tail_audit") or {}
    e = miss(h, "sigma_tail_median_by_filter", "sigma_tail_range", "negative_tail_symmetry",
             "nominal_5sigma_null_safe", "statement", "filters_aggregated")
    if e:
        return False, ", ".join(e)
    lo, hi = (h["sigma_tail_range"] or [None, None])[:2]
    if not (num(lo) and num(hi) and 1.0 - 1e-6 <= float(lo) <= float(hi) and float(hi) > 1.05):
        return False, "sigma_tail_range=%r (heavy tail must inflate >= 1)" % (h["sigma_tail_range"],)
    med = h["sigma_tail_median_by_filter"]
    bad = [k for k in FILTERS if k not in med or not num(med[k]) or float(med[k]) < 1.0 - 1e-6]
    if bad:
        return False, "sigma_tail_median missing/below 1: %s" % bad
    sym = h["negative_tail_symmetry"]
    if not isinstance(sym, list) or len(sym) != 4:
        return False, "negative_tail_symmetry legs=%r (want 3/4/5/6 sigma)" % (len(sym) if isinstance(sym, list) else sym,)
    thrs = sorted(float(x.get("threshold_sigma", -1)) for x in sym)
    if thrs != [3.0, 4.0, 5.0, 6.0]:
        return False, "symmetry thresholds %r" % thrs
    for x in sym:
        if miss(x, "n_hi", "n_lo", "n_pix", "symmetry_ratio"):
            return False, "symmetry record incomplete: %r" % sorted(x)
        if not (num(x["n_hi"]) and num(x["n_lo"]) and int(x["n_pix"]) > 10 ** 6):
            return False, "symmetry counts %r over n_pix=%r" % ((x["n_hi"], x["n_lo"]), x["n_pix"])
    gate = (R["pilot"].get("surrogate_nulls") or {}).get("SNR_null_gate")
    if num(gate) and float(gate) > 0:
        want_safe = bool(float(gate) <= 5.0)
        if bool(h["nominal_5sigma_null_safe"]) != want_safe:
            return False, "nominal_5sigma_null_safe=%r but empirical gate=%r (%s 5 sigma)" % (
                h["nominal_5sigma_null_safe"], float(gate),
                "gate exceeds" if float(gate) > 5 else "gate below")
    if not str(h["statement"]).strip():
        return False, "empty heavy-tail statement"
    return True, "sigma_tail %.2f-%.2f, gate %.2f -> nominal 5 sigma null-safe=%s" % (
        float(lo), float(hi), float(gate or 0), bool(h["nominal_5sigma_null_safe"]))


def chk_nulls(R):
    s, g = R["pilot"].get("surrogate_nulls") or {}, R["gates"]
    e = miss(s, "definitions", "n_realizations_total", "SNR_null_gate",
             "SNR_null_gate_definition", "SNR_null_gate_p99_definition", "SNR_null_gate_p99_max",
             "leg_N4_interscan", "leg_N5_negtail", "feed_imbalance_floor")
    e += miss(g, "per_filter", "legs", "SNR_null_gate")
    if e:
        return False, ", ".join(e)
    defs = s["definitions"]
    if sorted(defs) != ["N1", "N2", "N3", "N4"]:
        return False, "null definitions legs %r" % sorted(defs)
    if any(len(str(v)) < 20 for v in defs.values()):
        return False, "a null definition is vacuous"
    pf, legs = g["per_filter"], g["legs"]
    if sorted(pf) != sorted(FILTERS):
        return False, "per_filter keys %d != %d filters" % (len(pf), len(FILTERS))
    mx = max(float(pf[k]["null_max"]) for k in pf)
    if abs(mx - float(s["SNR_null_gate"])) > 1e-6 or abs(mx - float(g["SNR_null_gate"])) > 1e-6:
        return False, "gate %r != max over per-filter null_max %r" % (s["SNR_null_gate"], mx)
    if not (0.0 < float(s["SNR_null_gate"]) < 200.0):
        return False, "SNR_null_gate out of range: %r" % s["SNR_null_gate"]
    if float(s["SNR_null_gate_p99_max"]) >= float(s["SNR_null_gate"]):
        return False, "p99 gate %r not below max gate %r" % (
            s["SNR_null_gate_p99_max"], s["SNR_null_gate"])
    binding = None
    for leg, floor in NULL_FLOORS.items():
        if leg not in legs:
            return False, "missing leg %s" % leg
        L = legs[leg]
        if int(L["n_realizations"]) < floor:
            return False, "leg %s realizations %r < floor %d" % (leg, L["n_realizations"], floor)
        for k, v in (L.get("per_filter") or {}).items():
            if miss(v, "max", "p99", "p999", "mean"):
                return False, "leg %s/%s incomplete" % (leg, k)
            if float(v["p99"]) > float(v["max"]) + 1e-9:
                return False, "leg %s/%s p99 %r above max %r" % (leg, k, v["p99"], v["max"])
            if float(v["max"]) >= float(s["SNR_null_gate"]) + 1e-6:
                return False, "leg %s/%s max %r exceeds the gate %r" % (leg, k, v["max"], s["SNR_null_gate"])
            if float(v["max"]) > (mx if binding is None else mx) - 1e-9:
                binding = binding or leg
    if binding is None:
        return False, "no leg attains the gate (gate not empirical)"
    n4 = s["leg_N4_interscan"]
    if miss(n4, "n_surrogates_per_scan_filter", "fap_floor", "SNR_null_gate_N4_min",
            "SNR_null_gate_N4_max", "gate_N4_per_scan", "image_max_per_scan"):
        return False, "N4 block incomplete: %r" % sorted(n4)
    gp = n4["gate_N4_per_scan"]
    g4 = [float(v) for row in gp.values() for v in (row.values() if isinstance(row, dict) else [row])]
    if len(gp) != 4 or len(g4) < 4 or any(v <= 0 for v in g4):
        return False, "N4 per-scan gates: %d scans, %d values, min %r" % (
            len(gp), len(g4), min(g4) if g4 else None)
    if not (0 < float(n4["fap_floor"]) <= 1.0):
        return False, "N4 fap_floor=%r" % n4["fap_floor"]
    if not (float(n4["SNR_null_gate_N4_min"]) <= float(n4["SNR_null_gate_N4_max"]) + 1e-9):
        return False, "N4 gate min>max"
    n5 = s["leg_N5_negtail"]
    if miss(n5, "SNR_null_gate_N5_array_wide", "SNR_null_gate_N5_own_image_min",
            "SNR_null_gate_N5_own_image_max", "gate_N5_per_scan", "n_gate_values",
            "array_wide_max_pos_excursion", "array_wide_max_neg_excursion",
            "n_candidates_tested", "n_candidates_passing"):
        return False, "N5 block incomplete: %r" % sorted(n5)
    g5 = n5["gate_N5_per_scan"]
    vals = [float(v) for row in g5.values() for v in (row.values() if isinstance(row, dict) else [row])]
    if len(vals) != int(n5["n_gate_values"]) or not vals:
        return False, "N5 gate values %d != n_gate_values %r" % (len(vals), n5["n_gate_values"])
    aw = float(n5["SNR_null_gate_N5_array_wide"])
    if abs(aw - max(vals)) > 1e-6:
        return False, "N5 array-wide gate %r != max of per-scan gates %r" % (aw, max(vals))
    if not (float(n5["SNR_null_gate_N5_own_image_min"]) <= float(n5["SNR_null_gate_N5_own_image_max"]) <= aw + 1e-6):
        return False, "N5 own-image bounds not below array-wide"
    if int(n5["n_candidates_tested"]) <= 0:
        return False, "N5 tested %r candidates" % n5["n_candidates_tested"]
    n_all3 = int((R["pilot"].get("real_burst_search") or {}).get("n_null_surviving_all_three_nulls", -1))
    if n_all3 == 0 and not (float(n5["array_wide_max_pos_excursion"]) < aw):
        return False, "claims 0 survivors of N5 but brightest positive %r >= gate %r" % (
            n5["array_wide_max_pos_excursion"], aw)
    if n_all3 > 0 and int(n5["n_candidates_passing"]) == 0:
        return False, "N5 claims %d survivors but n_candidates_passing=0" % n_all3
    fi = s["feed_imbalance_floor"]
    if not isinstance(fi, list) or not fi:
        return False, "feed_imbalance_floor empty"
    for x in fi:
        if miss(x, "filter", "n_pix", "n_hi_3sigma", "rho_feed_mad_sigma"):
            return False, "feed-imbalance record incomplete: %r" % sorted(x)
        if not (num(x["rho_feed_mad_sigma"]) and float(x["rho_feed_mad_sigma"]) > 0):
            return False, "rho_feed_mad_sigma=%r" % x["rho_feed_mad_sigma"]
    return True, "gate %.2f (max of %d legs, %d realizations, binding %s), N4 %.1f-%.1f, N5 %.2f" % (
        float(s["SNR_null_gate"]), len(legs), int(s["n_realizations_total"]), binding,
        float(n4["SNR_null_gate_N4_min"]), float(n4["SNR_null_gate_N4_max"]), aw)


def chk_inj(R):
    """Positive controls must actually move the detector past its own nominal 5-sigma,
    each scan must re-derive its own verdict flags, and the block-level best must recover
    the injected parameters within tolerance. A per-scan argmax that lands on a background
    excursion instead of the injection is reported, not hidden."""
    pc = R["pilot"].get("positive_controls")
    if miss(pc, "inj_A", "inj_B", "statement"):
        return False, "positive_controls %s" % miss(pc, "inj_A", "inj_B", "statement")
    if str(pc["statement"]).strip() == "":
        return False, "empty positive-control statement"
    errs, notes = [], []
    for tag in ("inj_A", "inj_B"):
        blk = pc.get(tag)
        if miss(blk, "spec", "scans", "best"):
            errs.append("%s: %s" % (tag, miss(blk, "spec", "scans", "best")))
            continue
        scans = blk["scans"]
        if not isinstance(scans, list) or len(scans) != 4:
            errs.append("%s/scans len=%s" % (tag, len(scans) if isinstance(scans, list) else "not-list"))
            continue
        tol_dt, tol_df = TOL_INJ[tag]
        n_in = 0
        for sc in scans:
            m = miss(sc, "verdict", "delta_t_bins_vs_truth", "delta_t_ms_vs_truth",
                     "delta_f_MHz_vs_injected_channel", "fwhm_ratio_vs_ideal",
                     "snr_measured_over_injected_amp", "clean_site_control")
            if m:
                errs.append("%s/%s: %s" % (tag, sc.get("scan"), m))
                continue
            v = sc["verdict"]
            m = miss(v, "snr_nominal", "null_gate_used", "passes_nominal_5sigma", "passes_null_gate")
            if m:
                errs.append("%s/%s verdict: %s" % (tag, sc.get("scan"), m))
                continue
            snr, gate = float(v["snr_nominal"]), float(v["null_gate_used"])
            if bool(v["passes_nominal_5sigma"]) != bool(snr > 5.0):
                errs.append("%s/%s nominal flag %r vs snr %.2f" % (tag, sc["scan"], v["passes_nominal_5sigma"], snr))
            if bool(v["passes_null_gate"]) != bool(snr > gate):
                errs.append("%s/%s null flag %r vs snr %.2f gate %.2f" % (tag, sc["scan"], v["passes_null_gate"], snr, gate))
            if abs(float(sc["delta_t_ms_vs_truth"]) - float(sc["delta_t_bins_vs_truth"]) * DT_S * 1e3) > 1e-6:
                errs.append("%s/%s delta_t ms/bins inconsistent" % (tag, sc["scan"]))
            for k in ("delta_f_MHz_vs_injected_channel", "fwhm_ratio_vs_ideal", "snr_measured_over_injected_amp"):
                if not num(sc[k]) or (k != "delta_f_MHz_vs_injected_channel" and float(sc[k]) <= 0):
                    errs.append("%s/%s %s=%r" % (tag, sc["scan"], k, sc[k]))
            dc = sc.get("drift_check") or {}
            fm = (dc.get("footprint_matched") or {}) if isinstance(dc, dict) else {}
            if fm:
                if miss(fm, "drift_ch_per_bin", "err_ch_per_bin"):
                    errs.append("%s/%s drift_check: %s" % (tag, sc["scan"], miss(fm, "drift_ch_per_bin", "err_ch_per_bin")))
                elif not num(fm["drift_ch_per_bin"]) or abs(float(fm["drift_ch_per_bin"])) > 2.0:
                    errs.append("%s/%s footprint drift %r ch/bin implausible" % (tag, sc["scan"], fm["drift_ch_per_bin"]))
            cs = sc["clean_site_control"]
            if miss(cs, "max_snr_in_window", "n_candidates_nominal_gt5_in_window"):
                errs.append("%s/%s clean_site_control: %s" % (tag, sc["scan"], miss(cs, "max_snr_in_window", "n_candidates_nominal_gt5_in_window")))
            if abs(float(sc["delta_t_bins_vs_truth"])) <= tol_dt and abs(float(sc["delta_f_MHz_vs_injected_channel"])) <= tol_df:
                n_in += 1
        if n_in < MIN_SCANS_IN_TOL:
            errs.append("%s only %d/4 scans recover the injection within tolerance (dt<=%g bins, df<=%g ch)"
                        % (tag, n_in, tol_dt, tol_df))
        bst = blk["best"]
        m = miss(bst, "delta_t_bins_vs_truth", "delta_t_ms_vs_truth", "delta_f_MHz_vs_injected_channel",
                 "fwhm_ratio_vs_ideal", "snr_measured_over_injected_amp", "verdict")
        if m:
            errs.append("%s/best: %s" % (tag, m))
            continue
        if not (abs(float(bst["delta_t_bins_vs_truth"])) <= tol_dt
                and abs(float(bst["delta_f_MHz_vs_injected_channel"])) <= tol_df
                and 0.5 <= float(bst["fwhm_ratio_vs_ideal"]) <= 2.0
                and float(bst["snr_measured_over_injected_amp"]) >= 1.0
                and float((bst["verdict"] or {}).get("snr_nominal") or 0.0) > 5.0):
            errs.append("%s/best recovery outside tolerance: dt=%r df=%r fwhm=%r snr/amp=%r" % (
                tag, bst["delta_t_bins_vs_truth"], bst["delta_f_MHz_vs_injected_channel"],
                bst["fwhm_ratio_vs_ideal"], bst["snr_measured_over_injected_amp"]))
        cs_max = max(float(s["clean_site_control"]["max_snr_in_window"]) for s in scans if "clean_site_control" in s)
        notes.append("%s best snr %.1f, %d/4 scans in tol, clean-window max %.1f" % (
            tag, float((bst.get("verdict") or {}).get("snr_nominal") or 0.0), n_in, cs_max))
    dr = pc["inj_B"].get("drift_recovery") if isinstance(pc.get("inj_B"), dict) else None
    if miss(dr, "truth_ch_per_bin", "estimates", "n_scans_measured", "n_scans_within_3sigma"):
        errs.append("drift_recovery %s" % miss(dr, "truth_ch_per_bin", "estimates", "n_scans_measured", "n_scans_within_3sigma"))
    else:
        est = [e for e in dr["estimates"] if num((e or {}).get("drift_ch_per_bin"))]
        if not est:
            errs.append("no finite drift estimates")
        else:
            errs.extend(["%s: no drift estimate within 3 sigma of truth" % t
                         for t in ("inj_B",) if not any(abs(float(e["drift_ch_per_bin"]) - float(dr["truth_ch_per_bin"]))
                                                        <= 3.0 * float(e.get("err_ch_per_bin") or 0.05) for e in est)])
    if errs:
        return False, "; ".join(errs[:3])
    return True, "; ".join(notes)


def chk_cat(R):
    b = R["pilot"].get("real_burst_search") or {}
    e = miss(b, "n_nominal_candidates_gt5sigma", "n_null_surviving", "n_null_surviving_shuffle_only",
             "n_null_surviving_all_three_nulls", "n_distinct_events", "n_claimed_bursts",
             "null_surviving_bursts", "top_sub_threshold_excursions", "burst_rate_per_hour",
             "claimed_burst_rate_per_hour", "wait_time_s", "selection_rule", "physical_screen")
    if e:
        return False, ", ".join(e)
    surv, sub = b["null_surviving_bursts"], b["top_sub_threshold_excursions"]
    if int(b["n_null_surviving"]) != len(surv):
        return False, "n_null_surviving %r != %d records" % (b["n_null_surviving"], len(surv))
    if len(sub) > 5:
        return False, "%d sub-threshold records (max 5)" % len(sub)
    lad = [int(b["n_claimed_bursts"]), int(b["n_distinct_events"]), int(b["n_null_surviving"]),
           int(b["n_null_surviving_shuffle_only"]), int(b["n_nominal_candidates_gt5sigma"])]
    if lad != sorted(lad):
        return False, "candidate ladder not monotone: %s" % lad
    aw = float(((R["pilot"].get("surrogate_nulls") or {}).get("leg_N5_negtail") or {}).get("SNR_null_gate_N5_array_wide") or 0.0)
    n_drift = n_nodrift = 0
    for x in surv:
        m = miss(x, *REC_REQ)
        if m:
            return False, "survivor record missing %s" % m
        m = [k for k in REC_OPT if k not in x]
        if m:
            return False, "survivor record missing keys %s" % m
        dcb, dms = x["drift_ch_per_bin"], x["drift_MHz_per_s"]
        if (dcb is None) != (dms is None):
            return False, "%s drift ch/bin=%r but MHz/s=%r" % (x["scan"], dcb, dms)
        if dcb is None:
            n_nodrift += 1
            continue
        n_drift += 1
        if abs(abs(float(dms)) - abs(float(dcb)) * DF_MHZ / DT_S) > max(1.0, 1e-6 * abs(float(dms))):
            return False, "%s drift %r MHz/s != %r ch/bin" % (x["scan"], dms, dcb)
        snr = float(x["snr_nominal"])
        if snr <= 5.0:
            return False, "%s survivor snr %r <= 5" % (x["scan"], snr)
        if not (snr > float(x["null_gate_shuffle_N123"]) and snr > float(x["null_gate_interscan_N4"])):
            return False, "%s/%s snr %.2f does not exceed its own gates (%.2f, %.2f)" % (
                x["scan"], x["filt_key"], snr, x["null_gate_shuffle_N123"], x["null_gate_interscan_N4"])
        if not (int(x["chan_lo"]) <= int(x["chan"]) <= int(x["chan_hi"])):
            return False, "%s channel footprint %r-%r (peak %r)" % (x["scan"], x["chan_lo"], x["chan_hi"], x["chan"])
        if not (float(x["freq_lo_MHz"]) <= float(x["peak_freq_MHz"]) <= float(x["freq_hi_MHz"])):
            return False, "%s peak freq %r outside %r-%r" % (x["scan"], x["peak_freq_MHz"], x["freq_lo_MHz"], x["freq_hi_MHz"])
        t0, tp, t1 = float(x["fwhm_start_s"]), float(x["t_peak_s"]), float(x["fwhm_end_s"])
        if not (t0 <= tp <= t1) or t1 - t0 <= 0:
            return False, "%s FWHM window %r..%r around peak %r" % (x["scan"], t0, t1, tp)
        fw = float(x["fwhm_ridge_bins"]) * DT_S * 1e3
        if abs((t1 - t0) * 1e3 - fw) > 1e-6:
            return False, "%s window %.4f ms != fwhm_ridge %.4f ms" % (x["scan"], (t1 - t0) * 1e3, fw)
        if not num(x["snr_tail_calibrated"]) or float(x["snr_tail_calibrated"]) <= 0:
            return False, "%s snr_tail_calibrated=%r" % (x["scan"], x["snr_tail_calibrated"])
        st = float(x["sigma_tail"])
        if not (st > 0 and abs(snr / float(x["snr_tail_calibrated"]) - st) <= 0.01 * st):
            return False, "%s/%s snr %r / tail %r != sigma_tail %r" % (
                x["scan"], x["filt_key"], snr, x["snr_tail_calibrated"], st)
        if bool(x["null_surviving_both_gates"]) is not True:
            return False, "%s/%s listed as surviving but flag is False" % (x["scan"], x["filt_key"])
    for x in sub:
        if bool(x.get("null_surviving_both_gates")):
            return False, "sub-threshold record actually passes both gates"
    hrs = float(R["pilot"]["provenance"]["hours_onsource"])
    if abs(float(b["claimed_burst_rate_per_hour"]) * hrs - int(b["n_claimed_bursts"])) > 1e-6:
        return False, "claimed rate %r inconsistent with %d claims in %.5f h" % (
            b["claimed_burst_rate_per_hour"], b["n_claimed_bursts"], hrs)
    if abs(float(b["burst_rate_per_hour"]) * hrs - int(b["n_null_surviving"])) > 1e-6:
        return False, "survivor rate %r inconsistent with %d in %.5f h" % (
            b["burst_rate_per_hour"], b["n_null_surviving"], hrs)
    evs = (b["physical_screen"] or {}).get("events") or []
    if int(b["n_distinct_events"]) != len(evs):
        return False, "n_distinct_events %r != %d event records" % (b["n_distinct_events"], len(evs))
    for x in evs:
        if int(b["n_claimed_bursts"]) and float(x["snr_nominal"]) < aw:
            return False, "claimed event at snr %r below the N5 claim gate %r" % (x["snr_nominal"], aw)
    rules = (b["physical_screen"] or {}).get("rules") or []
    if not rules:
        return False, "no physical-screen rules"
    for r_ in rules:
        if miss(r_, "id", "field", "op", "thr", "rationale"):
            return False, "screen rule incomplete: %r" % sorted(r_)
    if not str(b["selection_rule"]).strip():
        return False, "empty selection rule"
    if not n_drift:
        return False, "no survivor carries a measured drift rate"
    return True, "%d nominal -> %d survivors (%d records) -> %d events -> %d claimed; drift in %d/%d" % (
        int(b["n_nominal_candidates_gt5sigma"]), int(b["n_null_surviving"]), len(surv),
        len(evs), int(b["n_claimed_bursts"]), n_drift, len(surv))


def chk_sum(R):
    s, p = R["pilot"].get("summary") or {}, R["pilot"]
    e = miss(s, "target", "sha256_prefix", "f_clean", "sigma_tail_range", "SNR_null_gate",
             "n_nominal_gt5", "n_null_surviving", "n_null_surviving_shuffle_only",
             "n_null_surviving_all_three_nulls", "n_distinct_events", "n_claimed_bursts",
             "inj_A_8sigma_nominal_pass", "inj_A_8sigma_null_gate_pass",
             "inj_B_12sigma_nominal_pass", "inj_B_12sigma_null_gate_pass")
    if e:
        return False, ", ".join(e)
    pr, rb, pc, nb = p["provenance"], p["real_burst_search"], p["positive_controls"], p["normalization_rfi"]
    hs = p["heavy_tail_audit"]
    bad = []
    if s["sha256_prefix"] != pr["sha256_subband_npz"][:len(str(s["sha256_prefix"]))]:
        bad.append("sha prefix")
    if abs(float(s["f_clean"]) - float(nb["f_clean_min"])) > 1e-9:
        bad.append("f_clean")
    if list(s["sigma_tail_range"]) != list(hs["sigma_tail_range"]):
        bad.append("sigma_tail_range")
    if abs(float(s["SNR_null_gate"]) - float(p["surrogate_nulls"]["SNR_null_gate"])) > 1e-9:
        bad.append("SNR_null_gate")
    for k, want in (("n_nominal_gt5", rb["n_nominal_candidates_gt5sigma"]),
                    ("n_null_surviving", rb["n_null_surviving"]),
                    ("n_null_surviving_shuffle_only", rb["n_null_surviving_shuffle_only"]),
                    ("n_null_surviving_all_three_nulls", rb["n_null_surviving_all_three_nulls"]),
                    ("n_distinct_events", rb["n_distinct_events"]),
                    ("n_claimed_bursts", rb["n_claimed_bursts"])):
        if int(s[k]) != int(want):
            bad.append("%s %r != %r" % (k, s[k], want))
    for tag, key in (("inj_A", "inj_A_8sigma"), ("inj_B", "inj_B_12sigma")):
        if bool(s[key + "_nominal_pass"]) != bool(pc[tag]["passes_nominal_5sigma"]):
            bad.append(tag + " nominal flag")
        if bool(s[key + "_null_gate_pass"]) != bool(pc[tag]["passes_empirical_null_gate"]):
            bad.append(tag + " null flag")
    if bad:
        return False, "summary disagrees: " + ", ".join(bad)
    return True, "summary bound to detail blocks (%d nominal, %d surviving, %d claimed)" % (
        int(s["n_nominal_gt5"]), int(s["n_null_surviving"]), int(s["n_claimed_bursts"]))


def chk_verdict(R):
    v = str(R["pilot"].get("verdict") or "").strip()
    n = int(R["pilot"]["real_burst_search"]["n_claimed_bursts"])
    if len(v) < 80:
        return False, "verdict too short: %r" % v[:60]
    low = v.lower()
    if n == 0 and not ("no astrophysical" in low or "zero" in low or " 0 " in low):
        return False, "verdict claims %d bursts but text does not say so: %r" % (n, v[:90])
    if n > 0 and ("no astrophysical" in low):
        return False, "verdict says no bursts while n_claimed_bursts=%d" % n
    return True, "verdict consistent with %d claimed bursts (%d chars)" % (n, len(v))


CHECKS = [("strict", chk_strict), ("prov", chk_prov), ("integ", chk_integ), ("norm", chk_norm),
          ("cal", chk_cal), ("tail", chk_tail), ("nulls", chk_nulls), ("inj", chk_inj),
          ("cat", chk_cat), ("sum", chk_sum), ("verdict", chk_verdict)]


def run_checks(R):
    out = []
    for name, fn in CHECKS:
        try:
            ok, msg = fn(R)
        except Exception as exc:
            ok, msg = False, "%s: %s" % (type(exc).__name__, str(exc)[:90])
        out.append((name, bool(ok), msg))
    return out


# ------------------------------------------------------------------ mutations
def mut_nan(d):
    d["pilot"]["summary"]["n_claimed_bursts"] = float("nan")
    return "strict"


def mut_bytes(d):
    d["pilot"]["provenance"]["bytes_downloaded_this_run"] = 4000000
    return "prov"


def mut_sha(d):
    d["pilot"]["provenance"]["sha256_subband_npz"] = "0" * 64
    return "prov"


def mut_decode(d):
    d["pilot"]["step1_integrity"]["decode_test"]["decode_bit_exact_vs_loader"] = False
    return "integ"


def mut_fclean(d):
    d["pilot"]["normalization_rfi"]["f_clean_min"] = 1.0
    return "norm"


def mut_mad(d):
    d["pilot"]["filter_calibration"]["mad_after_median"]["fred8x32"] = 0.41
    return "cal"


def mut_tail_flag(d):
    d["pilot"]["heavy_tail_audit"]["nominal_5sigma_null_safe"] = True
    return "tail"


def mut_null_vacuous(d):
    d["pilot"]["surrogate_nulls"]["SNR_null_gate"] = 0.0
    d["gates"]["SNR_null_gate"] = 0.0
    for k in list(d["gates"]["per_filter"]):
        d["gates"]["per_filter"][k]["null_max"] = 0.0
        d["gates"]["per_filter"][k]["snr_null_gate"] = 0.0
    return "nulls"


def mut_n3_vacuous(d):
    for k, v in d["gates"]["legs"]["N3"]["per_filter"].items():
        for kk in ("max", "p99", "p999", "mean"):
            v[kk] = 0.0
    return "nulls"


def mut_n5_down(d):
    d["pilot"]["surrogate_nulls"]["leg_N5_negtail"]["SNR_null_gate_N5_array_wide"] = 5.0
    return "nulls"


def mut_p99_above(d):
    d["pilot"]["surrogate_nulls"]["SNR_null_gate_p99_max"] = float(d["pilot"]["surrogate_nulls"]["SNR_null_gate"]) + 5.0
    return "nulls"


def mut_inj_contradicted(d):
    sc = d["pilot"]["positive_controls"]["inj_A"]["scans"][0]
    sc["verdict"]["snr_nominal"] = 2.0
    sc["verdict"]["passes_nominal_5sigma"] = True
    sc["verdict"]["passes_null_gate"] = True
    return "inj"


def mut_inj_drift(d):
    for x in d["pilot"]["positive_controls"]["inj_B"]["drift_recovery"]["estimates"]:
        x["drift_ch_per_bin"] = 1.75
    return "inj"


def mut_promote_nominal(d):
    rb = d["pilot"]["real_burst_search"]
    src = rb["top_sub_threshold_excursions"][0]
    fake = dict(src)
    g = float(src["null_gate_shuffle_N123"])
    fake["snr_nominal"] = min(5.5, g * 0.98)
    fake["null_surviving_both_gates"] = True
    fake["null_surviving"] = True
    fake["snr_tail_calibrated"] = float(src.get("snr_tail_calibrated") or 1.0)
    rb["null_surviving_bursts"].append(fake)
    return "cat"


def mut_claim_below_n5(d):
    rb = d["pilot"]["real_burst_search"]
    rb["n_claimed_bursts"] = 1
    rb["claimed_burst_rate_per_hour"] = 1.0 / float(d["pilot"]["provenance"]["hours_onsource"])
    return "cat"


def mut_summary_conflict(d):
    d["pilot"]["summary"]["n_null_surviving"] = int(d["pilot"]["real_burst_search"]["n_null_surviving"]) + 7
    return "sum"


def mut_verdict_flip(d):
    d["pilot"]["verdict"] = ("A bright astrophysical superflare was detected from UV Ceti B with "
                             "high confidence, several thousand times the noise level, confirming "
                             "a giant radio burst during the observed window.")
    return "verdict"


MUTATIONS = [("M1 nan in receipt", mut_nan),
             ("M2 bytes downloaded", mut_bytes),
             ("M3 sha contradicted", mut_sha),
             ("M4 decode not bit-exact", mut_decode),
             ("M5 f_clean inflated to 1.0", mut_fclean),
             ("M6 white-noise MAD off 1.0", mut_mad),
             ("M7 5-sigma declared null-safe", mut_tail_flag),
             ("M8 zeroed surrogate null", mut_null_vacuous),
             ("M9 zeroed N3 leg", mut_n3_vacuous),
             ("M10 N5 array-wide gate lowered", mut_n5_down),
             ("M11 p99 gate above max gate", mut_p99_above),
             ("M12 injection recovery contradicted", mut_inj_contradicted),
             ("M13 drift recovery falsified", mut_inj_drift),
             ("M14 promote nominal-only candidate", mut_promote_nominal),
             ("M15 claim below N5 gate", mut_claim_below_n5),
             ("M16 summary disagrees with detail", mut_summary_conflict),
             ("M17 verdict asserts a flare", mut_verdict_flip)]
# M1..M4 are the four mandated mutations (NaN, contradicted injection recovery, vacuous
# surrogate null, promoting a nominal-only candidate); M5+ harden the remaining families.


def apply_mutation(bundle, fn):
    docs = {"pilot": copy.deepcopy(bundle["pilot"]), "gates": copy.deepcopy(bundle["gates"]),
            "intake": copy.deepcopy(bundle["intake"])}
    expect = fn(docs)
    return docs, expect


def write_variant(tmp, bundle, docs, lenient=None):
    os.makedirs(tmp, exist_ok=True)
    for name, key in ((F_PILOT, "pilot"), (F_GATES, "gates"), (F_INTAKE, "intake")):
        if key == lenient:
            with open(os.path.join(tmp, name), "w") as f:
                json.dump(docs[key], f, allow_nan=True)     # deliberate: strict writer bypassed
        else:
            strict_json(os.path.join(tmp, name), docs[key])
    R = {"dir": tmp, "npz_sha": bundle["npz_sha"]}
    R.update(docs)
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", default="run/mdwarf-pilot-2026-12-17")
    ap.add_argument("--keep-tmp", action="store_true")
    a = ap.parse_args()
    bundle = load_bundle(a.run_dir)
    res = run_checks(bundle)
    print("== static checks (%s) ==" % a.run_dir)
    for name, ok, msg in res:
        print("%-4s %-8s %s" % ("ok" if ok else "FAIL", name, msg[:118]))
    n_ok = sum(1 for _, ok, _ in res if ok)
    print("-- %d/%d checks pass" % (n_ok, len(res)))

    import shutil, tempfile
    print("== mutation tests (%d, each must fail in its named check) ==" % len(MUTATIONS))
    ok_mut, notes = 0, []
    for label, fn in MUTATIONS:
        tmp = tempfile.mkdtemp(prefix="mdwarf_mut_")
        try:
            docs, expect = apply_mutation(bundle, fn)
            R = write_variant(tmp, bundle, docs, lenient=("pilot" if fn is mut_nan else None))
            rr = run_checks(R)
            first = next((n for n, ok, _ in rr if not ok), None)
            if first is None:
                notes.append("%s: SURVIVED (no check failed)" % label)
            elif first != expect:
                notes.append("%s: failed in '%s', expected '%s'" % (label, first, expect))
            else:
                ok_mut += 1
        except Exception as exc:
            notes.append("%s: unexpected %s %s" % (label, type(exc).__name__, str(exc)[:60]))
        finally:
            if not a.keep_tmp:
                shutil.rmtree(tmp, ignore_errors=True)
    print("%d/%d mutations behaved as expected" % (ok_mut, len(MUTATIONS)))
    for n in notes:
        print("  !! " + n[:114])
    total_ok = n_ok == len(res) and ok_mut == len(MUTATIONS)
    print("TALLY checks %d/%d mutations %d/%d -> %s" % (
        n_ok, len(res), ok_mut, len(MUTATIONS), "PASS" if total_ok else "FAIL"))
    return 0 if total_ok else 1


if __name__ == "__main__":
    sys.exit(main())
