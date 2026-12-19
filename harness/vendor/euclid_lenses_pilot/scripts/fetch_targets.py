#!/usr/bin/env python3
"""For each target: SIA cone -> MER VIS science/noise/flag tile URLs ->
WCS row-window cutouts via preflight gate. Resume-safe per target id."""
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def sia_products(ra, dec, out_csv, receipt, tag):
    url = ("https://irsa.ipac.caltech.edu/SIA?POS=circle+" + f"{ra:.6f}+{dec:.6f}+0.001"
           + "&MAXREC=200&BAND=7e-7&RESPONSEFORMAT=CSV")
    r = subprocess.run([PY, os.path.join(HERE, "preflight_fetch.py"), url, out_csv,
                        "--receipt", receipt, "--tag", tag],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr.strip()
    rows = list(csv.DictReader(open(out_csv)))
    want = {"sci": [], "rms": [], "flag": []}
    for row in rows:
        u = row.get("access_url", "")
        st = (row.get("dataproduct_subtype") or "").lower()
        if st == "science" and "-VIS" in u:
            want["sci"].append(u)
        elif st == "noise" and "-VIS" in u:
            want["rms"].append(u)
        elif "MOSAIC-VIS-FLAG" in u:
            want["flag"].append(u)
    return want, None


S3BASE = "https://nasa-irsa-euclid-dr1.s3.amazonaws.com"
def s3ize(u):
    if "/ibe/data/euclid/" in u:
        return S3BASE + u.split("/ibe/data/euclid", 1)[1]
    return u


def cutout(url, out, ra, dec, receipt, tag):
    r = subprocess.run([PY, os.path.join(HERE, "fits_cutout.py"),
                        "--url", s3ize(url), "--out", out, "--ra", str(ra), "--dec", str(dec),
                        "--receipt", receipt, "--tag", tag],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return {"error": (r.stdout or r.stderr).strip()[-160:]}


def main():
    targets_p, out_dir, receipt = sys.argv[1], sys.argv[2], sys.argv[3]
    tagp = sys.argv[4] if len(sys.argv) > 4 else "tgt"
    targets = json.load(open(targets_p))
    os.makedirs(out_dir, exist_ok=True)
    man_p = os.path.join(out_dir, "manifest.json")
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    for t in targets:
        tid = t["id"]
        if tid in man and man[tid].get("sci"):
            continue
        ra, dec = float(t["ra"]), float(t["dec"])
        want, err = sia_products(ra, dec, os.path.join(out_dir, f"sia_{tid}.csv"),
                                  receipt, f"{tagp}_sia")
        rec = {"ra": ra, "dec": dec, "grade": t.get("grade"), "euclj": t.get("euclj")}
        if err or not want["sci"]:
            rec["error"] = err or "no sci tile in SIA"
            man[tid] = rec
            json.dump(man, open(man_p, "w"), allow_nan=False, indent=1)
            print(tid, "NO_TILE", rec["error"], flush=True)
            continue
        for kind in ("sci", "rms", "flag"):
            urls = want.get(kind) or []
            for i, u in enumerate(urls[:3]):
                out = os.path.join(out_dir, f"{tid}_{kind}.fits")
                m = cutout(u, out, ra, dec, receipt, f"{tagp}_{kind}{i}")
                if "error" not in m:
                    m["url"] = u
                    rec[kind] = m
                    break
                rec[kind + "_tried"] = urls
            else:
                if kind == "sci":
                    rec["error"] = "all sci cutouts failed"
                    break
        man[tid] = rec
        json.dump(man, open(man_p, "w"), allow_nan=False, indent=1)
        ok = "sci" in rec and "error" not in rec
        print(tid, rec.get("grade"), "OK" if ok else "FAIL",
              rec.get("sci", {}).get("f_clean"), rec.get("sci", {}).get("scale"), flush=True)
    n_ok = sum(1 for v in man.values() if v.get("sci") and "error" not in v)
    print("DONE", n_ok, "/", len(targets), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
