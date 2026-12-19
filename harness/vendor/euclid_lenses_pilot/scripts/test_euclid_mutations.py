#!/usr/bin/env python3
"""Two-sided mutation tests: clean receipt -> harness rc=0; each mutation -> rc!=0.
Exit 0 iff every expectation held."""
import copy, json, os, subprocess, sys, tempfile
PILOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RCPT = os.path.join(PILOT, "run/euclid-pilot-2026-12-18/euclid_pilot_receipt.json")
HARN = os.path.join(PILOT, "scripts/euclid_harness.py")
def run(path):
    return subprocess.run([sys.executable, HARN, path], cwd=PILOT, capture_output=True, text=True)
def mutant(R, fn):
    M = copy.deepcopy(R); fn(M)
    fd, p = tempfile.mkstemp(suffix=".json", dir="/tmp"); os.close(fd)
    with open(p, "w") as f: json.dump(M, f, allow_nan=False)
    return p
def m2(R): R["budget"]["gated_bytes_spent"] = 600_000_001
def m3(R):
    def find(rs):
        for r in rs:
            for k, t in enumerate(r.get("injection", [])):
                if not t["recovered"]: return r["tid"], k
        raise AssertionError("no unrecovered trial found")
    tid, k = find(R["leg2"]["rows"])
    for rs in (R["leg2"]["rows"], R["leg2"]["injection_rows"]):
        t = next(x for x in rs if x["tid"] == tid)["injection"][k]
        t["recovered"] = True; t["R_hat_px"] = t["R_inj_px"]
def m4(R):
    r = next(x for x in R["leg2"]["rows"] if x["tid"] == "L2-30")
    R["leg2"]["candidates"].append({"tid": r["tid"], "ra": r["ra"], "dec": r["dec"], "z": r["z"],
                                    "theta_E_arcsec": r["theta_E_arcsec"], "T": r["T"],
                                    "coverage_deg": r["coverage_deg"], "f_clean": r["f_clean"]})
def main():
    raw = open(RCPT).read(); R = json.loads(raw)
    out = []
    rc = run(RCPT).returncode
    out.append(("clean", rc == 0))
    fd, p1 = tempfile.mkstemp(suffix=".json", dir="/tmp")
    with os.fdopen(fd, "w") as f:
        assert '"detector": "v8"' in raw, "M1 anchor missing"
        f.write(raw.replace('"detector": "v8"', '"detector": NaN', 1))
    out.append(("M1 NaN strict-parse", run(p1).returncode != 0))
    p2, p3, p4 = mutant(R, m2), mutant(R, m3), mutant(R, m4)
    out.append(("M2 budget cap breach", run(p2).returncode != 0))
    out.append(("M3 fabricated injection recovery", run(p3).returncode != 0))
    out.append(("M4 sub-gate candidate promoted", run(p4).returncode != 0))
    for p in (p1, p2, p3, p4): os.unlink(p)
    ok = all(v for _, v in out)
    for n, v in out: print(("PASS " if v else "FAIL ") + n)
    print("MUTATIONS", "PASS 5/5" if ok else "FAIL")
    return 0 if ok else 1
if __name__ == "__main__": sys.exit(main())
