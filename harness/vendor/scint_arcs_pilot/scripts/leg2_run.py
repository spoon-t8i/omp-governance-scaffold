#!/usr/bin/env python3
"""Leg-2 discovery driver: empirical surrogate-null z, arc injection-recovery, real search.

Usage: leg2_run.py FILE TAG OUTJSON [--amp A] [--eta-inj E] [--nsurr N] [--seed S]
z(eta) = (sums - median_surr) / (1.4826*MAD_surr) per eta; gate = 99th pct of
surrogate max-z (search-wide FWER <1%). Surrogates: time/freq-shuffle, phase-
randomize (secondary domain), fixed seed. allow_nan=False JSON.
"""
import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import numpy as np
import scint_analysis as sa

P_SURR = 0.99
KINDS = ("time", "timediff", "freq", "phase")
QTOP = None

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("tag"); ap.add_argument("out")
    ap.add_argument("--amp", type=float, default=0.0)
    ap.add_argument("--eta-inj", type=float, default=0.0)
    ap.add_argument("--nsurr", type=int, default=67)
    ap.add_argument("--seed", type=int, default=12345)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)

    d = sa.parse(a.file)
    S, tmin, nu = d["S"], d["t_min"], d["nu_mhz"]
    dt = float(np.median(np.diff(tmin))) * 60.0
    fclean = sa.clean_stats(S)
    X, _, _ = sa.prep(S, dt, whiten=True)
    Y, lam, dl = sa.resample_lambda(X, nu)
    P, ft, fl = sa.secondary(Y, dt, dl)
    ft_min = 2.0 * float(np.min(np.abs(ft[ft != 0])))
    fl_min = float(np.min(np.abs(fl[fl != 0])))
    fl_max = 0.95 * float(np.max(np.abs(fl)))
    eg = sa.eta_grid_from_box(ft, fl, n=400)

    def sums_of(Ps):
        return sa.hough_eta(sa.normalize(Ps), ft, fl, eg, ft_min, fl_min, fl_max, q=QTOP)[1]

    def surr_sums(kind):
        if kind == "time":
            Ys, _, _ = sa.resample_lambda(X[rng.permutation(X.shape[0])], nu)
            Ps, _, _ = sa.secondary(Ys, dt, dl)
        elif kind == "timediff":
            sgn = rng.choice([-1.0, 1.0], X.shape[0])
            Ys, _, _ = sa.resample_lambda(X - sgn[:, None] * np.roll(X, -1, axis=0), nu)
            Ps, _, _ = sa.secondary(Ys, dt, dl)
        elif kind == "freq":
            Ys, _, _ = sa.resample_lambda(X[:, rng.permutation(X.shape[1])], nu)
            Ps, _, _ = sa.secondary(Ys, dt, dl)
        else:
            A = np.sqrt(np.maximum(sa.normalize(P), 0))
            Fp = np.fft.fft2(A)
            Ps = np.abs(np.fft.ifft2(np.abs(Fp) * np.exp(1j * rng.uniform(0, 2 * np.pi, A.shape)))) ** 2
        return sums_of(Ps)

    SS = np.array([surr_sums(KINDS[i % 4]) for i in range(4 * a.nsurr)])
    base = np.nanmedian(SS, axis=0)
    spread = 1.4826 * np.nanmedian(np.abs(SS - base), axis=0)
    # floor spread at 1% of base: degenerate eta bins (near-identical surrogate
    # sums) would otherwise explode surrogate z via ~zero MAD and poison the gate
    spread = np.maximum(spread, 0.01 * np.abs(base))
    eps = 1e-12 * max(float(np.nanmax(base)), 1e-30)

    def zvec(s):
        return np.where(np.isfinite(s), (s - base) / np.maximum(spread, eps), np.nan)

    zs = np.array([np.nanmax(zvec(s)) for s in SS])
    gate = float(np.quantile(zs, P_SURR, method="higher"))
    nullstats = {"n": int(len(zs)),
                 "by_kind_mean": {k: float(np.mean(zs[i::4][:a.nsurr])) for i, k in enumerate(KINDS)},
                 "median": float(np.median(zs)), "p95": float(np.quantile(zs, 0.95)),
                 "max": float(zs.max()), "gate": gate}

    sums_real = sums_of(P)
    z = zvec(sums_real)

    inj = None
    if a.amp > 0:
        Yi = sa.inject_arc(Y, ft, fl, a.eta_inj, a.amp, dl, dt, rng)
        Pi, _, _ = sa.secondary(Yi, dt, dl)
        zi = zvec(sums_of(Pi))
        ki = int(np.nanargmax(zi))
        half = zi[ki] / 2.0
        lo = ki
        while lo > 0 and zi[lo] > half: lo -= 1
        hi = ki
        while hi < len(zi) - 1 and zi[hi] > half: hi += 1
        inj = {"eta_inj": a.eta_inj, "eta_rec": float(eg[ki]),
               "z_peak": float(zi[ki]),
               "sigma_eta": float((eg[hi] - eg[lo]) / 2.0) if hi > lo else None,
               "rel_err": float(abs(eg[ki] - a.eta_inj) / a.eta_inj),
               "recovered": bool(abs(eg[ki] - a.eta_inj) / a.eta_inj < 0.15),
               "clears_gate": bool(zi[ki] > gate)}

    cands = []
    for k in range(1, len(eg) - 1):
        if np.isfinite(z[k]) and z[k] > z[k - 1] and z[k] > z[k + 1] and z[k] > gate:
            half = z[k] / 2.0
            lo = k
            while lo > 0 and z[lo] > half: lo -= 1
            hi = k
            while hi < len(eg) - 1 and z[hi] > half: hi += 1
            cands.append({"eta": float(eg[k]), "z": float(z[k]),
                          "sigma_eta": float((eg[hi] - eg[lo]) / 2.0) if hi > lo else None,
                          "doppler_asym": sa.doppler_asym(P, ft, fl, float(eg[k]))})
    out = {"tag": a.tag, "file": a.file.split("/")[-1], "src": d["src"],
           "f_clean": float(fclean), "dt_sec": dt,
           "eta_grid": [float(eg[0]), float(eg[-1])],
           "null": nullstats, "injection": inj,
           "real": {"z_max": float(np.nanmax(z)),
                    "z_at_max_eta": float(eg[int(np.nanargmax(z))]),
                    "candidates": cands},
           "n_candidates": len(cands)}
    json.dump(out, open(a.out, "w"), allow_nan=False)
    print(json.dumps({"tag": out["tag"], "f_clean": out["f_clean"],
                      "z_max": out["real"]["z_max"], "n_candidates": out["n_candidates"]}, allow_nan=False))
    print("gate %.2f null_med %.2f null_max %.2f" % (gate, nullstats["median"], nullstats["max"]))

if __name__ == "__main__":
    main()
