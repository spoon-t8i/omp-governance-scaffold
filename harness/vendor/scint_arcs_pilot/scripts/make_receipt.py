#!/usr/bin/env python3
"""Assemble scint_pilot_receipt.json from budget + leg JSONs. allow_nan=False, no NaN/Inf."""
import json, hashlib, glob, os, sys

RUN = "run/scint-pilot-2026-12-18"
CAP = 500_000_000

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()

def clean(x):
    if isinstance(x, float):
        return x if x == x and abs(x) != float("inf") else None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x

def leg_summ(path):
    j = json.load(open(path))
    r, nl, inj = j["real"], j["null"], j.get("injection")
    return {"file": j.get("file"), "src": j.get("src"), "tag": j["tag"],
            "f_clean": j["f_clean"], "dt_sec": j["dt_sec"],
            "eta_grid_min": j["eta_grid"][0], "eta_grid_max": j["eta_grid"][1],
            "null": nl, "real_z_max": r["z_max"], "real_eta_at_z_max": r["z_at_max_eta"],
            "real_clears_gate": bool(r["z_max"] > nl["gate"]),
            "n_candidates": len(r["candidates"]), "candidates": r["candidates"],
            "injection": inj, "sha256_data": sha(path)}

def main():
    bud = json.load(open(os.path.join(RUN, "budget_receipt.json")))
    entries = bud["entries"]
    tot = sum(int(e.get("bytes_transferred", 0)) for e in entries if e["decision"] == "completed")
    leg1 = [leg_summ(p) for p in sorted(glob.glob(os.path.join(RUN, "leg1_*.json")))]
    leg2 = [leg_summ(p) for p in sorted(glob.glob(os.path.join(RUN, "leg2_*.json")))]
    l2_pass = all(x["injection"] and x["injection"]["recovered"] and x["injection"]["z_peak"] > x["null"]["gate"] for x in leg2)
    l2_cands = sum(x["n_candidates"] for x in leg2 if x["real_clears_gate"])
    # benchmark passes if the known arc CLEARS the empirical gate in >=1 epoch and
    # every epoch localizes the arc within 15% of the literature curvature
    l1_ok = (any(x["real_clears_gate"] for x in leg1)
             and all(abs(x["real_eta_at_z_max"] / 6.076e7 - 1.0) < 0.15 for x in leg1)
             and all(x.get("injection") and x["injection"]["recovered"] for x in leg1))
    rec = {
        "pilot": "interstellar-scintillation-arcs",
        "date": "2026-12-18",
        "pipeline_sha256": {os.path.basename(p): sha(p) for p in
                            ["scripts/scint_analysis.py", "scripts/leg2_run.py", "scripts/preflight_fetch.py"]},
        "budget": {"cap_bytes": CAP, "total_bytes": bud["total_bytes"], "completed_bytes": tot,
                   "n_entries": len(entries), "within_cap": bool(bud["total_bytes"] <= CAP)},
        "provenance": {
            "leg1": "CSIRO DAP doi:10.25919/5f3cd2bc1c213 (Reardon+2020 cpsr2_m J0437-4715, 20-cm)",
            "leg2": "TPA zenodo UWL dynamic spectra: J0908-1739 (2019-10-28), J1057-5226, J1141-3107 (2019-12-15)",
            "gate": "every transfer through scripts/preflight_fetch.py; budget_receipt.json holds per-URL sha256"},
        "method": {"eta_def": "f_lambda = eta * f_t^2, ft in Hz, fl in cycles/(m * s)",
                   "normalize": "secondary spectrum / 2D-median background (block-downsampled)",
                   "surrogates": ["time", "timediff", "freq", "phase-randomized"], "p_surr": 0.99,
                   "per_eta_spread_floor": "max(1.4826*MAD, 0.01*|base|)"},
        "leg1_benchmark": leg1, "leg2_search": leg2,
        "verdict": {"leg1_known_arc_recovered": bool(l1_ok),
                    "leg2_injection_recovery_all_pass": bool(l2_pass),
                    "leg2_real_candidates": int(l2_cands),
                    "leg2": "CANDIDATE(S) FOUND" if l2_cands else "HONEST-NULL"},
    }
    out = os.path.join(RUN, "scint_pilot_receipt.json")
    with open(out, "w") as f:
        json.dump(clean(rec), f, allow_nan=False)
    print("receipt", out, "bytes", os.path.getsize(out), "leg1_ok", l1_ok, "leg2", rec["verdict"]["leg2"])

if __name__ == "__main__":
    main()
