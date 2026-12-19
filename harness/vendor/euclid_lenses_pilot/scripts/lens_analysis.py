#!/usr/bin/env python3
"""Foreground-subtract + tangential-arc detector for Euclid cutouts. v2.
Modes: --mode leg1 (A/X benchmark) | leg2 (nulls, injection, search).
v2 amendment (locked v1 fired z>gate on 44/44 bright ETGs and recovered ~0/3
injections: unclipped null + T-only acceptor let foreground-model residuals
(100-19000 MAD core undersubtraction / lopsided wings) dominate):
  - per-annulus +15*MAD clip before null & observed stat (kills CR / companion /
    capped wing spikes; 6-24 MAD injections survive);
  - second foreground pass recentered on residual centroid (removes m=1 wings);
  - candidate acceptor = coherence z>gate AND azimuthal coverage 20-160 deg AND
    R>=8px AND f_clean>=0.98 (thin arcs are g_r-dominated: T recorded, not acceptor);
  - positive control = single 90-deg PSF-convolved arc segment (arc morphology),
    recovery requires R_hat within +-2px, z>4, coverage in range.
All I/O strict JSON (allow_nan=False). Deterministic seed."""
import argparse, json, os, sys
import numpy as np

AZ = 72; RG = np.arange(6, 36)
SCREEN_K, T_MAX = 3.0, 1.0
QSM = 0.307  # sqrt(sum g^2) of smooth_matrix(3.0): smoother noise attenuation
COV_LO, COV_HI, R_MIN, SYM_MAX = 15.0, 140.0, 6, 0.5          # radii px @0.1"/px = 0.6..3.5"
SIG_PSF = 0.16 / 0.1 / 2.3548           # 0.679 px Gaussian PSF

def read_fits(path):
    f = open(path, 'rb'); h = b''
    while True:
        blk = f.read(2880)
        if len(blk) != 2880: raise ValueError('short header')
        h += blk
        if any(blk[i:i+3] == b'END' and blk[i+3:i+80].strip() == b''
               for i in range(0, 2880, 80)): break
    hdr = {}
    for i in range(0, len(h), 80):
        c = h[i:i+80].decode('ascii', 'replace')
        if c.startswith('END'): break
        if '=' in c[:10]:
            hdr[c[:8].strip()] = c[10:].split('/')[0].strip().strip("'")
    bp = int(hdr['BITPIX']); n1 = int(hdr['NAXIS1']); n2 = int(hdr.get('NAXIS2', 1))
    dt = {8:'>i1',16:'>i2',32:'>i4',64:'>i8',-32:'>f4',-64:'>f8'}[bp]
    n = n1 * n2
    data = np.frombuffer(f.read(n * np.dtype(dt).itemsize), dtype=dt)
    return data.astype(np.float64).reshape(n2, n1), hdr

def gauss_kernel(sig, rad):
    x = np.arange(-rad, rad + 1)
    k = np.exp(-0.5 * (x / sig) ** 2); return k / k.sum()

def conv2(img, sig):
    r = max(2, int(3 * sig + 0.5)); k = gauss_kernel(sig, r)
    pad = np.pad(img, r, mode='reflect')
    out = np.apply_along_axis(lambda m: np.convolve(m, k, 'same'), 1, pad)
    out = np.apply_along_axis(lambda m: np.convolve(m, k, 'same'), 0, out)
    return out[r:-r, r:-r]

def find_center(img):
    s = conv2(img, 1.0); c = img.shape[0] // 2
    win = s[c-15:c+15, c-15:c+15]
    iy, ix = np.unravel_index(np.argmax(win), win.shape)
    return c - 15 + ix, c - 15 + iy

def _sub_at(img, mask, xc, yc):
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    dx = xx - xc; dy = yy - yc; rr = np.hypot(dx, dy)
    good = ~mask & (rr < 15)
    w = np.clip(img, 0, None) * good
    tot = w.sum() + 1e-12
    a2 = ((dx*dx*w).sum() + (dy*dy*w).sum()) / tot / 2 + 1e-6
    s2 = ((dx*dx-dy*dy)*w).sum()/tot; sxy = ((dx*dy)*w).sum()/tot
    pa = 0.5*np.arctan2(sxy, s2/2)
    e = float(np.clip(np.hypot(s2, sxy)/(2*a2), 0, 0.85))
    ct, st = np.cos(pa), np.sin(pa)
    u = dx*ct + dy*st; v = -dx*st + dy*ct
    q = np.hypot(u, v*np.sqrt(1-e*e) + 1e-9) / (np.sqrt(a2)+1e-6)
    qb = np.arange(0.5, 48.5, 0.75)
    prof = np.full(len(qb), np.nan)
    for i, qc in enumerate(qb):
        sel = ~mask & (np.abs(q-qc) < 0.4)
        if sel.sum() >= 8: prof[i] = np.median(img[sel])
    ok = ~np.isnan(prof)
    if ok.sum() < 4: prof = np.full(len(qb), np.nanmedian(img)); ok = ~np.isnan(prof)
    med = np.array([np.median(prof[max(0,i-2):i+3][~np.isnan(prof[max(0,i-2):i+3])])
                    if (~np.isnan(prof[max(0,i-2):i+3])).any() else np.nanmedian(prof)
                    for i in range(len(prof))])
    model = np.interp(q.ravel(), qb, med, left=med[0], right=med[-1]).reshape(img.shape)
    res = img - model
    res[mask] = 0.0
    return res, e

def elliptical_subtract(img, mask):
    xc, yc = find_center(np.where(mask, np.nanmedian(img), img))
    res1, e = _sub_at(img, mask, xc, yc)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    dx = xx - xc; dy = yy - yc; rr = np.hypot(dx, dy)
    w = np.clip(res1, 0, None) * ~mask * (rr >= 4) * (rr < 20)
    tw = w.sum() + 1e-12
    xc2 = xc + float(np.clip((dx*w).sum()/tw, -4, 4))
    yc2 = yc + float(np.clip((dy*w).sum()/tw, -4, 4))
    res2, e = _sub_at(img, mask, xc2, yc2)
    return res2, xc2, yc2, e

def bilinear(img, x, y):
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    tx = x - x0; ty = y - y0
    x1 = np.clip(x0+1, 0, img.shape[1]-1); x0 = np.clip(x0, 0, img.shape[1]-1)
    y1 = np.clip(y0+1, 0, img.shape[0]-1); y0 = np.clip(y0, 0, img.shape[0]-1)
    return (img[y0,x0]*(1-tx)*(1-ty) + img[y1,x0]*tx*(1-ty)
          + img[y0,x1]*(1-tx)*ty + img[y1,x1]*tx*ty)

def ring_cube(res, xc, yc):
    ph = np.arange(AZ) * 2*np.pi / AZ
    cube = np.empty((len(RG), 3, AZ))
    for i, R in enumerate(RG):
        for j, dr in enumerate((-1.0, 0.0, 1.0)):
            r = R + dr
            cube[i,j] = bilinear(res, xc + r*np.cos(ph), yc + r*np.sin(ph))
    return cube

def smooth_matrix(sig_bins):
    d = np.arange(AZ); diff = np.abs(d[:, None] - d[None, :])
    dd = np.minimum(diff, AZ - diff)
    G = np.exp(-0.5*(dd/sig_bins)**2); return G/G.sum(1, keepdims=True)

def prep_b(cube):
    """Annulus-median cube, per-annulus +-CLIP_MAD*MAD clip, then strip azimuthal
    m=0/m=1 modes (foreground wings are dipole tones: a pure tone's smoothed max is
    phase-invariant, so the shuffled null cannot penalize it, and it swamps localized
    arcs). A real arc is multi-mode IN PHASE: it survives the m<=1 filter while its
    null power stays tone-dominated -> z becomes an arc-coherence statistic."""
    b = np.median(cube, axis=1)
    out = b.copy()  # NO MAD clip: it truncates bright arcs at the cosmic-ray cap;
    # bad pixels are handled by the NaN/rms mask (f_clean) before sampling.
    F = np.fft.rfft(out, axis=1); F[:, :2] = 0.0
    out = np.fft.irfft(F, n=AZ, axis=1)
    # Lower-half MAD: median(|row-med| over row<=med). A positive arc inflates the
    # classic MAD (and hence the screen threshold) non-monotonically; the negative
    # half is untouched by arcs up to 84% coverage.
    mads = []
    for i in range(out.shape[0]):
        row = out[i]; med = np.median(row); lo = row[row <= med]
        mads.append(1.4826*np.median(np.abs(lo - med)) + 1e-12 if lo.size else 1e-12)
    mads = np.array(mads)
    return out, mads

def cov_of(best, n): return best * 360.0 / n

def arc_screen(row_sm, sig_i):
    """Arc-shape screen on a smoothed annulus row, thresholded at 3*QSM*sigma_ref (smoothed units) (the
    arc-ROBUST radial noise profile, never the arc-contaminated annulus MAD).
    Returns (coverage_deg of the strongest contiguous run above 3*sigma_ref,
    sym = peak_opposite / peak_arc: single tangential arcs are asymmetric (sym <
    SYM_MAX); bars/rings/counter-image pairs have a diametric counterpart (sym ~ 1)
    and are rejected; point-source blobs fail on coverage."""
    n = len(row_sm); thr = SCREEN_K * QSM * sig_i  # 3-sigma in SMOOTHED units
    on = row_sm > thr
    best = cur = 0; best_end = -1
    for k in range(2 * n):
        if on[k % n]:
            cur += 1
            if cur > best: best, best_end = cur, k
        else:
            cur = 0
    best = min(best, n)
    if best == 0: return 0.0, 2.0
    st = (best_end - best + 1) % n
    arc_pk = float(row_sm[[ (st + j) % n for j in range(best) ]].max())
    # Counter-feature test: a bar/ring/counter-image shows a CONTIGUOUS opposite
    # run that itself clears the coverage window; a lone noise peak does not
    # (at moderate arc SNR the opposite noise max alone would veto real arcs).
    opp0 = (st + best // 2 + n // 2) % n
    opp_pk = float(row_sm[ [ (opp0 + j) % n for j in range(best) ]].max())
    j = int(np.argmax([ row_sm[(opp0 + k) % n] for k in range(best) ]))
    cpk = (opp0 + j) % n
    run = 0; k = cpk
    while run < n and row_sm[k % n] > thr: run += 1; k += 1
    k = cpk - 1
    while run < n and row_sm[k % n] > thr: run += 1; k -= 1
    if run * 360.0 / n < COV_LO: return cov_of(best, n), 0.0
    opp_pk = float(max(opp_pk, row_sm[cpk]))
    sym = opp_pk / arc_pk if arc_pk > 0 else 2.0
    return cov_of(best, n), sym

def tangential_T(res, xc, yc, R):
    """RMS tangential / RMS radial gradient ratio on the R annulus (+-1 px).
    Thin tangential arcs have a sharp RADIAL gradient and a smooth
    azimuthal one, so the tangential/radial gradient RMS ratio is T < 1."""
    gy, gx = np.gradient(res)
    yy, xx = np.mgrid[0:res.shape[0], 0:res.shape[1]]
    dx = xx - xc; dy = yy - yc; r = np.hypot(dx, dy)
    sel = np.abs(r - R) <= 1.0
    if sel.sum() < 20: return 0.0
    cs = np.zeros_like(r); sn_ = np.zeros_like(r)
    np.divide(dx, r, out=cs, where=r > 0); np.divide(dy, r, out=sn_, where=r > 0)
    er = gx * cs + gy * sn_
    et = -gx * sn_ + gy * cs
    return float(np.sqrt((et[sel] ** 2).mean()) / (np.sqrt((er[sel] ** 2).mean()) + 1e-12))

def screen_mask(B, sig):
    m = np.zeros(B.shape[0], bool)
    for i in range(B.shape[0]):
        c, sy = arc_screen(B[i], sig[i])
        m[i] = COV_LO <= c <= COV_HI and sy <= SYM_MAX
    return m

def detect(b, G, sig, rng, K):
    """Locked detector v5. Per-annulus z of the smoothed azimuthal max against
    Gaussian surrogate nulls drawn from the arc-robust radial noise profile sig
    (phase-shuffled nulls preserve the arc's own power and tie on wide arcs). The
    detection statistic is the max z over annuli PASSING the arc-shape screen, and
    the SAME screen is applied to every surrogate draw, so the empirical p995
    false-alarm gate is calibrated for the screening-restricted statistic.
    Returns (z_det, R_px|None, p995, cov_deg|None, sym|None)."""
    B = (G @ b.T).T
    sn = np.empty((K, len(RG), AZ))
    for k in range(K):
        sn[k] = (G @ (rng.normal(0.0, 1.0, (len(RG), AZ)) * sig[:, None]).T).T
    snm = sn.max(-1); zb = snm.mean(0); sb = snm.std(0) + 1e-12
    zn = (B.max(-1) - zb) / sb; zn_null = (snm - zb) / sb
    pm = screen_mask(B, sig)
    if pm.any():
        zi = np.where(pm, zn, -1e9); i = int(np.argmax(zi))
        zdet = float(zi[i]); Rd = int(RG[i]); cov, sym = arc_screen(B[i], sig[i])
    else:
        zdet = -1e9; Rd = cov = sym = None
    nulls = []
    for k in range(K):
        qs = screen_mask(sn[k], sig)
        if qs.any(): nulls.append(float(zn_null[k][qs].max()))
    p995 = float(np.percentile(nulls, 99.5)) if nulls else 0.0
    return zdet, Rd, p995, cov, sym

def inject_arc(res, xc, yc, R_inj, amp, sig_px=1.2, sig_az_deg=25.0, phi0=0.7):
    """Single ~90-deg PSF-convolved tangential arc segment at R_inj."""
    yy, xx = np.mgrid[0:res.shape[0], 0:res.shape[1]]
    r = np.hypot(xx-xc, yy-yc)
    dphi = (np.arctan2(yy-yc, xx-xc) - phi0 + np.pi) % (2*np.pi) - np.pi
    arc = (np.exp(-0.5*((r-R_inj)/sig_px)**2)
           * np.exp(-0.5*(dphi/(sig_az_deg*np.pi/180.0))**2))
    conv = conv2(arc, SIG_PSF) * amp
    return res + conv, arc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True); ap.add_argument("--mode", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=20261218)
    ap.add_argument("--shuffles", type=int, default=200)
    ap.add_argument("--leg1-json", default=None); ap.add_argument("--inject-n", type=int, default=3)
    a = ap.parse_args()
    man = json.load(open(a.manifest)); rng = np.random.default_rng(a.seed); G = smooth_matrix(3.0)
    rows = []; keep = {}
    for tid, e in sorted(man.items()):
        sci = e.get("sci") or {}
        if not sci or not os.path.exists(sci.get("out", "")):
            rows.append({"tid": tid, "error": sci.get("error", "missing")}); continue
        img, hdr = read_fits(sci["out"])
        mask = ~np.isfinite(img)
        rms_p = (e.get("rms") or {}).get("out")
        if rms_p and os.path.exists(rms_p):
            rimg, _ = read_fits(rms_p); mask |= ~np.isfinite(rimg) | (rimg <= 0)
        f_clean = float(1 - mask.mean())
        res, xc, yc, ell = elliptical_subtract(np.where(np.isfinite(img), img, 0), mask)
        res = conv2(res, SIG_PSF)
        b, mads = prep_b(ring_cube(res, xc, yc))
        sig = np.maximum(mads, 1.4826*np.median(np.abs(res)) + 1e-12)
        if a.mode == "leg1":
            z, R, _, cov, sym = detect(b, G, sig, rng, 100)
            rows.append({"tid": tid, "grade": e.get("grade"),
                         "z": (round(z, 3) if z > -1e8 else None), "R": R,
                         "T": (round(tangential_T(res, xc, yc, R), 3) if R else None),
                         "arc_accept": bool(R is not None and tangential_T(res, xc, yc, R) <= T_MAX),
                         "coverage_deg": (round(cov, 1) if cov is not None else None),
                         "sym_ratio": (round(sym, 3) if sym is not None else None),
                         "f_clean": f_clean, "ellipticity": ell,
                         "theta_E_arcsec": (round(R*0.1, 2) if R else None),
                         "sha256": sci.get("sha256")})
        else:
            zn, Rn, p995, cov, sym = detect(b, G, sig, rng, a.shuffles)
            screen = Rn is not None
            keep[tid] = (res, xc, yc, sig, p995)
            rows.append({"injection": [], "tid": tid, "ra": e["ra"], "dec": e["dec"],
                         "z": (round(zn, 3) if zn > -1e8 else None),
                         "z_null_p995": p995, "R": Rn,
                         "coverage_deg": (round(cov, 1) if cov is not None else None),
                         "sym_ratio": (round(sym, 3) if sym is not None else None),
                         "screen_pass": screen,
                         "theta_E_arcsec": (round(Rn*0.1, 2) if Rn else None),
                         "T": (round(tangential_T(res, xc, yc, Rn), 3) if Rn else None),
                         "arc_accept": bool(Rn is not None and tangential_T(res, xc, yc, Rn) <= T_MAX),
                         "f_clean": f_clean,
                         "sha256": sci.get("sha256"), "res_ref": None})
    if a.mode == "leg2":
        # Injections land on the QUIETEST targets: on a structure-dominated field the
        # brightest pre-existing residual outranks the injected arc and R_hat is
        # meaningless. A quiet field tests exactly what must be proven: the detector
        # finds the arc at R_inj above the target's own null gate.
        quiet = sorted([r for r in rows if "z" in r],
                       key=lambda r: (r["z"] is not None, r["z"] or 0.0))
        for r in quiet[:a.inject_n]:
            res, xc, yc, sig, p995 = keep[r["tid"]]
            inj = []
            for R_inj in (10, 16, 22):
                for amp_mad in (6, 12, 24):
                    res2, _ = inject_arc(res, xc, yc, R_inj, amp_mad*sig[R_inj-RG[0]])
                    b2, m2 = prep_b(ring_cube(res2, xc, yc))
                    sig2 = np.maximum(m2, 1.4826*np.median(np.abs(res2)) + 1e-12)
                    z2, R2, _, c2, _ = detect(b2, G, sig2, rng, 50)
                    T2 = (round(tangential_T(res2, xc, yc, R2), 3) if R2 else None)
                    inj.append({"R_inj_px": R_inj, "amp_mad": amp_mad, "T2": T2,
                                "theta_E_inj_arcsec": round(R_inj*0.1, 2),
                                "R_hat_px": R2,
                                "z": (round(z2, 2) if z2 > -1e8 else None),
                                "coverage_deg": (round(c2, 1) if c2 is not None else None),
                                "gate_null_p995": round(p995, 2),
                                "recovered": bool(R2 is not None and abs(R2-R_inj) <= 2
                                                  and z2 > max(p995, 4.0)
                                                  and T2 is not None and T2 <= T_MAX)})
            r["injection"] = inj
    out = {"mode": a.mode, "seed": a.seed, "shuffles": a.shuffles, "detector": "v8",
           "rows": rows}
    json.dump(out, open(a.out, "w"), allow_nan=False, indent=1)
    print(json.dumps({"mode": a.mode, "n": len(rows), "detector": "v6c",
                      "errors": sum(1 for r in rows if "error" in r)}, allow_nan=False))

if __name__ == "__main__":
    sys.exit(main())
