#!/usr/bin/env python3
"""Two-sided harness for euclid_pilot_receipt.json. rc=0 iff every check passes.
Independently RECOMPUTES budget, provenance, leg1 bench, leg2 null-gate, candidate
set and injection verdict from primary files (scores_*.json, manifests,
budget_receipt.json, artifact_L2-15.json, disk); receipt claims must match.
Strict JSON: NaN/Infinity anywhere -> fail."""
import hashlib, json, os, sys
RD = "run/euclid-pilot-2026-12-18"
DISC = "cap-breach-disclosed"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def strict_parse(t):
    def bad(x): raise ValueError("non-strict constant %s" % x)
    return json.loads(t, parse_constant=bad)
def j(p): return json.load(open(p))
def med(v):
    v = sorted(v); n = len(v)
    return v[n // 2] if n % 2 else round((v[n // 2 - 1] + v[n // 2]) / 2, 3)
def mw_U(a, x): return sum(1 for u in a for v in x if u > v) + 0.5 * sum(1 for u in a for v in x if u == v)
def led():
    ent = j(f"{RD}/budget_receipt.json")["entries"]
    gated = sum(int(e.get("bytes_transferred") or 0) for e in ent if e.get("decision") != DISC)
    done = [e for e in ent if e.get("decision") == "completed"]
    disc = [e for e in ent if e.get("decision") == DISC]
    mx = max((int(e["bytes_transferred"]) for e in done), default=0)
    disclen = int(disc[0].get("content_length") or disc[0]["bytes_transferred"]) if len(disc) == 1 else None
    discsha = disc[0].get("sha256") if len(disc) == 1 else "multi"
    return gated, mx, len(done), len(ent), disclen, discsha

def checks(R):
    f = []
    def ck(name, cond): f.append((name, bool(cond)))
    g, mx, ndone, nent, disclen, discsha = led()
    b = R["budget"]
    ck("budget: gated==ledger non-disclosed", b["gated_bytes_spent"] == g)
    ck("budget: <=500MB cap", b["gated_bytes_spent"] <= b["cap_bytes"] <= 500_000_000 and g <= 500_000_000)
    ck("budget: max file <=150MB and ==ledger", b["max_single_file_bytes"] == mx and mx <= 150_000_000)
    ck("budget: counts match ledger", b["completed_transfers"] == ndone and b["ledger_entries"] == nent)
    big = max((os.path.getsize(os.path.join(dp, fn)) for dp, _, fs in os.walk("run") for fn in fs), default=0)
    ck("budget: no file >150MB on disk", big <= 150_000_000)
    u = R["ungated_probe"]
    ck("ungated probe: disclosed length==ledger, sha None, zero retained",
       u["attempted_content_length_bytes"] == disclen and discsha is None and u["bytes_retained"] == 0)
    s1 = j(f"{RD}/scores_leg1.json"); s2 = j(f"{RD}/scores_leg2.json")
    for leg, man_p in (("leg1", f"{RD}/cutouts_leg1/manifest.json"), ("leg2", f"{RD}/cutouts_leg2/manifest.json")):
        man = j(man_p)
        have = {t: e["sci"]["out"] for t, e in man.items() if (e.get("sci") or {}).get("out") and os.path.exists(e["sci"]["out"])}
        rec = R[leg]["intake"]["sha256"]
        ok = (len(rec) == len(have) and set(rec) == set(have)
              and all(sha(have[t]) == rec[t] and man[t]["sci"].get("sha256") == rec[t][:12] for t in have))
        ck(f"provenance[{leg}]: {len(have)} full sha recomputed + 12-hex manifest prefix lineage", len(have) >= 20 and ok)
    rows1 = R["leg1"]["rows"]; rp1 = s1["rows"]
    ck("leg1: rows==primary", len(rows1) == len(rp1) and
       all(a["tid"] == b2["tid"] and a["z"] == b2["z"] and a.get("grade") == b2.get("grade")
           and a["sha256"] == b2["sha256"] for a, b2 in zip(rows1, rp1)))
    A = [r["z"] for r in rp1 if r.get("grade") == "A" and r["z"] is not None]
    X = [r["z"] for r in rp1 if r.get("grade") == "X" and r["z"] is not None]
    bm = R["leg1"]["bench"]; xfloor = max(X)
    ck("leg1: bench z lists==primary", bm["z_A"] == sorted(A, reverse=True) and bm["z_X"] == sorted(X, reverse=True))
    ck("leg1: bench stats recomputed",
       bm["median_A"] == med(A) and bm["median_X"] == med(X) and bm["grade_x_floor_z"] == xfloor
       and abs(bm["mannwhitney_U"] - mw_U(A, X)) < 1e-9
       and bm["mannwhitney_rank_frac"] == round(mw_U(A, X) / (len(A) * len(X)), 3)
       and bm["recovery_A_at_floor"] == sum(1 for z in A if z > xfloor))
    sep = (mw_U(A, X) / 100 >= 0.70 and med(A) > med(X) and bm["mannwhitney_p_one_sided"] is not None
           and bm["mannwhitney_p_one_sided"] <= 0.05)
    ck("leg1: separation_pass recomputed", bm["separation_pass"] == sep)
    ck("leg1: grades complete & finite", len(A) == 10 and len(X) == 10 and all(abs(z) < 1e9 for z in A + X))
    L2 = R["leg2"]; rows2p = [r for r in s2["rows"] if "z" in r]
    rows2r = {r["tid"]: r for r in L2["rows"] if "z" in r}
    match = (len(rows2r) == len(rows2p) and
             all(rows2r[r["tid"]]["z"] == r["z"] and rows2r[r["tid"]]["z_null_p995"] == r["z_null_p995"]
                 and rows2r[r["tid"]].get("T") == r.get("T") and rows2r[r["tid"]]["f_clean"] == r["f_clean"]
                 for r in rows2p))
    ck("leg2: rows==primary (z,p99.5,T,f_clean)", match)
    inj_ok = True; inj_p = []
    for r in rows2p:
        rr = rows2r.get(r["tid"], {})
        if len(rr.get("injection", [])) != len(r.get("injection", [])): inj_ok = False; continue
        for ia, ib in zip(rr.get("injection", []), r.get("injection", [])):
            inj_ok &= (ia["R_inj_px"] == ib["R_inj_px"] and ia["amp_mad"] == ib["amp_mad"]
                       and ia["recovered"] == ib["recovered"] and ia["R_hat_px"] == ib["R_hat_px"])
            inj_p.append((r["tid"], ib))
    ck("leg2: injection trials==primary", inj_ok and len(inj_p) == 27)
    emp = max(r["z_null_p995"] for r in rows2p)
    gate = round(max(xfloor, emp), 3)
    ck("leg2: gate==max(X floor, emp p99.5)", L2["null_gate"]["snr_lens_null_gate"] == gate
       and abs(L2["null_gate"]["empirical_p995_max"] - round(emp, 3)) < 1e-9)
    passing = {r["tid"] for r in rows2p if r["z"] is not None and r["z"] > gate
               and r.get("T") is not None and r["T"] <= 1.0 and r["f_clean"] >= 0.98}
    got = {c["tid"] for c in L2["candidates"]}
    docd = {d["tid"] for d in L2["subthreshold_documented"]}
    ck("leg2: every stat-pass filed (reported or documented)", passing == got | docd and not (got & docd))
    art = j(f"{RD}/artifact_L2-15.json")
    for d in L2["subthreshold_documented"]:
        if d["tid"] in passing:
            ck(f"leg2[{d['tid']}]: documented artifact reject matches artifact file",
               d["artifact_screen"] == "FAIL" and d["jitter"]["clears_gate_at_centers"] == art["n_clear_gate_21.609"]
               and d["jitter"]["clears_gate_at_centers"] < len(art["jitter"]) and art["min_z"] < gate)
    ck("leg2: candidates clear gate+screen", all(c["z"] > gate and c["T"] <= 1.0 and c["f_clean"] >= 0.98
                                                 for c in L2["candidates"]))
    def loc(i):
        return (i["recovered"] and i["R_hat_px"] is not None
                and abs(i["R_hat_px"] - i["R_inj_px"]) <= 2 and (i["T2"] is None or i["T2"] <= 1.0))
    flagc = all((i["z"] is not None and i["z"] > i["gate_null_p995"]) == i["recovered"] for _, i in inj_p)
    locprec = all(loc(i) for _, i in inj_p if i["recovered"])
    by = {}
    for _, i in inj_p:
        c = by.setdefault(i["amp_mad"], [0, 0, 0]); c[0] += 1
        if i["recovered"]: c[1] += 1
        if loc(i): c[2] += 1
    amps = sorted(by)
    mono = all(by[amps[k]][1] / by[amps[k]][0] <= by[amps[k + 1]][1] / by[amps[k + 1]][0] for k in range(len(amps) - 1))
    sens = {str(a): {"trials": by[a][0], "z_clears": by[a][1], "localized": by[a][2],
                     "loc_rate": round(by[a][2] / by[a][0], 3)} for a in amps}
    misses = [{"tid": t, "R_inj_px": i["R_inj_px"], "z": i["z"], "gate_null_p995": i["gate_null_p995"]}
              for t, i in inj_p if i["amp_mad"] == 24 and not i["recovered"]]
    flags = {"flag_consistent": flagc, "localization_precise_among_clears": locprec,
             "monotone_in_amp": mono, "n_trials": len(inj_p), "n24_clears": by.get(24, [0, 0, 0])[1]}
    vp = "PASS" if (flagc and locprec and mono and by.get(24, [0, 0, 0])[1] >= 6 and len(inj_p) == 27) else "FAIL"
    ck("leg2: injection verdict recomputed", L2["injection_verdict"] == vp and L2["injection_sensitivity"] == sens
       and L2["injection_flags"] == flags and L2["injection_misses_24sigma"] == misses)
    ck("leg2: verdict consistent with candidate count",
       (L2["real_data_verdict"].startswith("HONEST NULL") and not L2["candidates"])
       or (not L2["real_data_verdict"].startswith("HONEST NULL") and L2["candidates"]))
    ck("leg2: f_clean bounds match primary",
       L2["intake"]["f_clean_min"] == min(r["f_clean"] for r in rows2p)
       and L2["intake"]["f_clean_max"] == max(r["f_clean"] for r in rows2p))
    return f
def main():
    path = sys.argv[1] if len(sys.argv) > 1 else f"{RD}/euclid_pilot_receipt.json"
    try: R = strict_parse(open(path).read())
    except ValueError as e: print("FAIL strict-JSON:", e); return 1
    res = checks(R)
    bad = [n for n, ok in res if not ok]
    for n, ok in res: print(("PASS " if ok else "FAIL ") + n)
    if bad: print("HARNESS FAIL:", len(bad), "of", len(res)); return 1
    print("HARNESS PASS: %d checks" % len(res)); return 0
if __name__ == "__main__": sys.exit(main())
