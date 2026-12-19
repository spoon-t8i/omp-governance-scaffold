#!/usr/bin/env python3
"""Two-sided harness for the scintillation-arc pilot. Exit 0 = all checks pass.

Checks: strict JSON (no NaN/Inf), budget <= 500 MB with per-entry sha256,
leg1 known-arc recovery vs empirical gate, leg2 injection-recovery,
null-gate enforcement on real candidates. Mutation mode --mutate M{1..4}
re-runs on a mutated temp receipt and MUST exit non-zero.
"""
import json, math, os, re, subprocess, sys, tempfile

CAP = 500_000_000
ETA_LIT = 6.076e7

def strict_load(path):
    def boom(c):
        raise ValueError("non-strict JSON constant: %s" % c)
    return json.load(open(path), parse_constant=boom)

def check(rec, run):
    fails = []
    def ck(cond, msg):
        if not cond:
            fails.append(msg)
    # strictness is implicit in strict_load; re-verify every number finite
    def walk(x, path="$"):
        if isinstance(x, float):
            ck(math.isfinite(x), "non-finite float at %s" % path)
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(v, path + "." + k)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, "%s[%d]" % (path, i))
    walk(rec)
    bud = rec["budget"]
    ck(bud["total_bytes"] <= CAP, "budget cap breach %s" % bud["total_bytes"])
    ck(bud["total_bytes"] <= bud["cap_bytes"], "total>cap field")
    br = strict_load(os.path.join(run, "budget_receipt.json"))
    ck(br["total_bytes"] == bud["total_bytes"], "budget total mismatch vs receipt")
    sh = re.compile(r"^[0-9a-f]{64}$")
    for e in br["entries"]:
        if e["decision"] == "completed":
            ck(bool(sh.match(e.get("sha256") or "")), "missing sha256 for %s" % e["url"][:60])
    # leg1 benchmark
    l1 = rec["leg1_benchmark"]
    ck(len(l1) >= 1, "no leg1 epochs")
    ck(any(x["real_clears_gate"] for x in l1), "leg1: known arc clears gate in no epoch")
    for x in l1:
        ck(abs(x["real_eta_at_z_max"] / ETA_LIT - 1.0) < 0.15, "leg1 %s eta off literature" % x["tag"])
        inj = x.get("injection")
        ck(inj and inj["recovered"] and inj["rel_err"] < 0.1, "leg1 %s injection not recovered" % x["tag"])
    ck(rec["verdict"]["leg1_known_arc_recovered"], "verdict leg1 flag false")
    # leg2: positive control + gate enforcement
    l2 = rec["leg2_search"]
    ck(len(l2) >= 2, "too few leg2 epochs")
    for x in l2:
        inj = x.get("injection")
        ck(inj and inj["rel_err"] < 0.1 and inj["z_peak"] > x["null"]["gate"],
           "leg2 %s injection-recovery failed" % x["tag"])
        if x["real_z_max"] > x["null"]["gate"]:
            ck(x["n_candidates"] >= 1, "leg2 %s z>gate but 0 candidates" % x["tag"])
        else:
            ck(x["n_candidates"] == 0, "leg2 %s promoted sub-gate candidate" % x["tag"])
        for c in x["candidates"]:
            ck(c["z"] > x["null"]["gate"], "leg2 %s candidate below gate promoted" % x["tag"])
    ck(rec["verdict"]["leg2_injection_recovery_all_pass"], "leg2 injection verdict false")
    want = "CANDIDATE(S) FOUND" if any(x["real_clears_gate"] for x in l2) else "HONEST-NULL"
    ck(rec["verdict"]["leg2"] == want, "leg2 verdict string != evidence (%s)" % want)
    return fails

def main():
    run = "run/scint-pilot-2026-12-18"
    path = os.path.join(run, "scint_pilot_receipt.json")
    mut = None
    argv = sys.argv[1:]
    i = 0
    while i < len(argv):
        if argv[i] == "--receipt":
            path = argv[i + 1]; i += 2
        elif argv[i] == "--mutate":
            mut = argv[i + 1]; i += 2
        else:
            i += 1
    if mut:
        rec = strict_load(path)
        if mut == "M1":
            rec["leg2_search"][0]["real_z_max"] = float("nan")  # re-serialize with allow_nan=True -> NaN token
        elif mut == "M2":
            rec["budget"]["total_bytes"] = CAP + 1
        elif mut == "M3":
            inj = rec["leg2_search"][0]["injection"]
            inj["eta_rec"] = inj["eta_inj"] * 3.0; inj["rel_err"] = 2.0; inj["recovered"] = False
        elif mut == "M4":
            x = rec["leg2_search"][0]
            x["real_z_max"] = x["null"]["gate"] + 5.0  # promote sub-gate: candidates stay 0
            x["real_clears_gate"] = True
        else:
            sys.exit(2)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(rec, f, allow_nan=(mut == "M1"))
            tmp = f.name
        p = subprocess.run([sys.executable, __file__, "--receipt", tmp], capture_output=True)
        os.unlink(tmp)
        ok = p.returncode != 0
        print("%s: mutant exit %d -> %s" % (mut, p.returncode, "caught" if ok else "MISSED"))
        sys.exit(0 if ok else 1)
    fails = check(strict_load(path), run)
    for f in fails:
        print("FAIL", f)
    print("HARNESS", "PASS" if not fails else "FAIL %d" % len(fails))
    sys.exit(0 if not fails else 1)

if __name__ == "__main__":
    main()
