#!/usr/bin/env python3
# spine-gate: --self-test
"""Synthetic Leg-1/ctrl/Leg-2 spectra in the photometry.py record schema.

Purpose: the Step-3 controls (empirical null, synthetic-ice injection, Leg-1
benchmark) must be exercised on data whose units and fields match what
photometry.py really writes, otherwise the harness validates an estimator
against a schema the real run never produces.  photometry.py reports

    flux = sum(aperture pixels in MJy/sr) * pixel_area_sr * 1e6   [Jy]

i.e. a band-integrated aperture flux that is NOT multiplied by the band width.
So the truth here is built as F_lambda(band centre) * (hi - lo) and the
detector's flux/(hi-lo) conversion back to a density is the exact inverse.

K_DIL is recomputed here from a Gaussian laboratory profile and asserted equal
to the detector's constant, so the injection test cannot pass by both sides
sharing a wrong dilution factor.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

import ice_analysis as IA

SEED = 20261219
SCALE = 1.0            # Jy per (F_lambda * um): band-independent, cancels in tau
REL_NOISE = 0.015      # 1.5% per-band photometric floor


def k_dilution(lam_center, sigma, lo, hi):
    """int profile / (peak * band width): band tau per unit peak tau."""
    g = 200
    xs = np.linspace(lo, hi, g)
    prof = np.exp(-0.5 * ((xs - lam_center) / sigma) ** 2)
    return float(np.trapezoid(prof, xs) / (hi - lo))


def band_truth(leg, rng, curv):
    """(index, curvature, per-feature peak tau) for one sightline."""
    no_ice = {"H2O_3.0": 0.0, "CO2_4.27": 0.0, "CO_4.67": 0.0}
    if leg == "leg1":                       # dense-cloud background star
        return 1.8 + rng.uniform(0.0, 0.4), curv, {
            # Elias 16-class dense-cloud sightlines: tau_3.0 ~ 1-2, CO2 ~ 0.5-1,
            # CO ~ 0.2-0.6 (peak optical depths, German et al. / GB09 magnitudes)
            "H2O_3.0": rng.uniform(0.80, 2.20), "CO2_4.27": rng.uniform(0.40, 1.10),
            "CO_4.67": rng.uniform(0.20, 0.60)}
    if leg == "leg2":                       # translucent edge: redder, more curvature
        return 1.8 + rng.uniform(0.0, 0.6), curv * rng.uniform(0.6, 1.6), dict(no_ice)
    return 1.8 + rng.uniform(-0.2, 0.2), curv * rng.uniform(0.0, 1.2), dict(no_ice)


def source(i, leg, rng, curv, noise, art=False):
    idx, cv, taus = band_truth(leg, rng, curv)
    amp = 10.0 ** rng.uniform(-1.0, 0.5)
    bands, truth_tau = {}, dict(taus)
    for b in IA.ORDER:
        lo, hi = IA.BANDS[b][0], IA.BANDS[b][1]
        lam = math.sqrt(lo * hi)
        u = math.log(lam / 2.0)
        f_lam = amp * SCALE * math.exp(-idx * u + cv * u * u)
        for feat, tp in taus.items():
            # band-integrated dilution applies only to the band that hosts the
            # feature; attenuating the anchors too would make tau identically 0
            if tp and IA.test_band_for(feat) == b:
                f_lam *= math.exp(-IA.K_DIL[feat] * tp)
        flux = f_lam * (hi - lo)
        flux *= math.exp(rng.normal(0.0, noise))
        err = max(flux * noise, 1e-30)
        ff = 0.0
        if art and b in ("D5", "D6"):
            ff = 0.30
        bands[b] = dict(flux=flux, err=err, var=err ** 2,
                        sky=flux * 0.05, bad_px_frac=ff, zodi=flux * 0.01,
                        sigma_box=err, sigma_blank=err, z_emp=0.0)
    f_clean = sum(1 for b in IA.ORDER if bands[b]["bad_px_frac"] < 0.02) / float(len(IA.ORDER))
    sid = "%s-%02d" % (leg, i)
    rec = dict(id=sid, leg=leg, ra=rng.uniform(0, 360), dec=rng.uniform(-60, 60),
               glat=rng.uniform(-90, 90), av=(0.1 if leg == "ctrl" else rng.uniform(2, 6)),
               f_clean=f_clean,
               bad_px_frac_med=float(np.median([bands[b]["bad_px_frac"] for b in IA.ORDER])),
               zodi_med=float(np.median([bands[b]["zodi"] for b in IA.ORDER])),
               n_blank=40, centre_shift_px=[round(rng.normal(0, 0.4), 3),
                                            round(rng.normal(0, 0.4), 3)],
               wcs_roundtrip_arcsec=(1.2 if (art and leg == "ctrl") else 0.02),
               sha256=dict((b, hashlib.sha256(("%s|%s|%.9g" % (sid, b, bands[b]["flux"]))
                                              .encode()).hexdigest()[:16]) for b in IA.ORDER),
               bands=bands)
    truth_tau.update(index=idx, curvature=cv, amp=amp)
    return rec, truth_tau


def build(out_dir, curv=0.06, noise=REL_NOISE, counts=(8, 10, 25), seed=SEED):
    rng = np.random.default_rng(seed)
    srcs, truth = [], {}
    for n, leg in zip(counts, ("leg1", "ctrl", "leg2")):
        for i in range(n):
            rec, tt = source(i, leg, rng, curv, noise)
            srcs.append(rec)
            truth[rec["id"]] = tt
    for i in range(2):                      # artifact-killed sightlines
        rec, tt = source(i, "ctrl", rng, curv, noise, art=True)
        rec["id"] = "art-%02d" % i
        srcs.append(rec)
        truth[rec["id"]] = tt
    doc = dict(provenance=dict(generator=os.path.abspath(__file__),
                               generator_sha256=hashlib.sha256(
                                   open(os.path.abspath(__file__), "rb").read())
                                   .hexdigest()[:16],
                               seed=seed, curvature=curv, rel_noise=noise,
                               model="F_lambda = A * exp(-index*ln(lam/2) + curv*ln(lam/2)^2)"
                                     " * exp(-K_DIL*tau_peak) in the band hosting the feature; flux = F_lambda*(hi-lo)"),
               truth=truth, n_sources=len(srcs), sources=srcs)
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    with open(os.path.join(out_dir, "data", "sources.json"), "w") as fh:
        json.dump(doc, fh, indent=1, allow_nan=False)
    return doc


def self_test():
    """Two-sided: the dilution constants must match an independent profile
    integration, and a no-ice source must come out with tau ~ 0."""
    for feat in IA.FEATURES:
        lo, hi = IA.BANDS[IA.test_band_for(feat)][0], IA.BANDS[IA.test_band_for(feat)][1]
        k = k_dilution(IA.FEATURES[feat], IA.SIG3[feat] / 3.0, lo, hi)
        # a 200-pt trapezoid vs the detector's grid agree to ~1e-5; a wrong
        # sigma or wrong test band moves K_DIL by percent, so 1e-4 still bites
        assert abs(k - IA.K_DIL[feat]) < 1e-4, (feat, k, IA.K_DIL[feat])
    rng = np.random.default_rng(1)
    rec, _ = source(0, "ctrl", rng, 0.0, 1e-9)
    f, e, _v = IA.fluxes_of(rec)
    t = IA.band_tau(f, e, sigma_sys=IA.sigma_systematic(f, e))
    assert all(abs(t[k]["tau"]) < 0.02 for k in IA.FEATURES), \
        {k: t[k]["tau"] for k in IA.FEATURES}
    rec1, tt = source(0, "leg1", np.random.default_rng(2), 0.0, 1e-9)
    f1, e1, _v = IA.fluxes_of(rec1)
    t1 = IA.band_tau(f1, e1, sigma_sys=IA.sigma_systematic(f1, e1))
    assert abs(t1["H2O_3.0"]["tau_peak"] - tt["H2O_3.0"]) < 0.02, t1["H2O_3.0"]
    print("ok k_dilution matches, flat-SED tau<0.02, leg1 tau recovered")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(self_test())
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--curv", type=float, default=0.06)
    ap.add_argument("--noise", type=float, default=REL_NOISE)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()
    d = build(a.run, curv=a.curv, noise=a.noise, seed=a.seed)
    print("wrote %d sources to %s (curv %.3f noise %.3f)"
          % (d["n_sources"], os.path.join(a.run, "data", "sources.json"), a.curv, a.noise))
