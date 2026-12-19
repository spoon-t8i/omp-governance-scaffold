#!/usr/bin/env python3
"""Leg-2: bright extended VIS sources in ECLIPSE fields with zero ECLIPSE match
within 5 arcsec; isolated; 25-50 targets."""
import csv
import glob
import json
import math
import os
import sys

RUN = "run/euclid-pilot-2026-12-18"
CAT = os.path.join(RUN, "data", "ECLIPSE_object_catalogue.csv")


def load_eclipse_grid(rad_arcsec=5.0, cell_deg=0.05):
    grid = {}
    n = 0
    with open(CAT) as f:
        for r in csv.DictReader(f):
            try:
                ra, dec = float(r["RA_obj"]), float(r["DEC_obj"])
            except (KeyError, ValueError):
                continue
            n += 1
            key = (int(math.floor(ra * math.cos(math.radians(dec)) / cell_deg)),
                   int(math.floor(dec / cell_deg)))
            grid.setdefault(key, []).append((ra, dec))
    return grid, rad_arcsec / 3600.0, n


def matched(grid, cell_deg, ra, dec, rdeg):
    ci = int(math.floor(ra * math.cos(math.radians(dec)) / cell_deg))
    cj = int(math.floor(dec / cell_deg))
    rr = rdeg / cell_deg + 1
    for di in range(int(-rr), int(rr) + 2):
        for dj in range(int(-rr), int(rr) + 2):
            for era, edec in grid.get((ci + di, cj + dj), ()):
                d2 = ((ra - era) * math.cos(math.radians(dec))) ** 2 + (dec - edec) ** 2
                if d2 <= rdeg * rdeg:
                    return True
    return False


def main():
    cap = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    grid, rmatch, ncat = load_eclipse_grid()
    print("eclipse entries indexed:", ncat)
    picked = []
    stats = {"rows": 0, "faint": 0, "compact": 0, "eclipse_match": 0, "dup": 0, "bad": 0}
    for path in sorted(glob.glob(os.path.join(RUN, "data", "leg2_c*.csv"))):
        for r in csv.DictReader(open(path)):
            try:
                ra, dec = float(r["ra"]), float(r["dec"])
                fap, fpsf = float(r["flux_vis_2fwhm_aper"]), float(r["flux_vis_psf"])
                ferr = float(r["fluxerr_vis_2fwhm_aper"])
            except (ValueError, KeyError):
                stats["bad"] += 1
                continue
            stats["rows"] += 1
            if not all(map(math.isfinite, (ra, dec, fap, fpsf, ferr))):
                stats["bad"] += 1
                continue
            if ferr <= 0 or fap <= 0 or fap / ferr < 20:
                stats["faint"] += 1
                continue
            ratio = fap / fpsf if fpsf > 0 else 0.0
            if ratio < 1.4:
                stats["compact"] += 1
                continue
            if matched(grid, 0.05, ra, dec, rmatch):
                stats["eclipse_match"] += 1
                continue
            if any(((ra - p["ra"]) * math.cos(math.radians(dec))) ** 2 +
                   (dec - p["dec"]) ** 2 < (12.0 / 3600.0) ** 2 for p in picked):
                stats["dup"] += 1
                continue
            picked.append({"id": f"L2-{len(picked)+1:02d}", "grade": None, "euclj": None,
                           "ra": ra, "dec": dec, "ratio": round(ratio, 3),
                           "flux": fap, "snr": round(fap / ferr, 1)})
    picked.sort(key=lambda p: -p["flux"])
    picked = picked[:cap]
    for i, p in enumerate(picked, 1):
        p["id"] = f"L2-{i:02d}"
    json.dump(picked, open(os.path.join(RUN, "leg2_targets.json"), "w"),
              allow_nan=False, indent=1)
    print("picked:", len(picked), "stats:", json.dumps(stats))


if __name__ == "__main__":
    sys.exit(main())
