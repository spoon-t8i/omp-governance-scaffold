#!/usr/bin/env python3
"""2D secondary spectrum + parabolic arc Hough fitter for psrflux ASCII dynamic spectra.

Schema: '#'-comment header, columns: isub ichan time(min) freq(MHz) flux flux_err.
Pipeline: mask->lambda-resample->Hamming(10%)->2D FFT power -> eta Hough over
physically valid curvature grid with ft=0 / fl=0 axis masking. Deterministic.
"""
import json
import os
import numpy as np

C_MPS = 299792458.0

def parse(path):
    """Return dict(S=(nsub,nchan) float32, t_sec, nu_hz, mjd0, src, nflag)."""
    meta = {}
    ncol = 0
    with open(path) as fh:
        for line in fh:
            if line.startswith("#"):
                if "MJD0" in line:
                    meta["mjd0"] = float(line.split(":")[1])
                if "source:" in line and "Data file" not in line:
                    meta["src"] = line.split(":")[-1].strip()
                if "Data file" in line:
                    import re as _re
                    m = _re.search(r"/([J]?[0-9]{4}[-+][0-9]{4})/", line)
                    meta["src"] = m.group(1) if m else "?"
                continue
            ncol = len(line.split())
            break
    a = np.loadtxt(path, comments="#", dtype=np.float32, usecols=range(ncol))
    isub = a[:, 0].astype(np.int32)
    ichan = a[:, 1].astype(np.int32)
    nsub = int(isub.max()) + 1
    nch = int(ichan.max()) + 1
    S = np.full((nsub, nch), np.nan, dtype=np.float64)
    S[isub, ichan] = a[:, 4]
    tmin = np.zeros(nsub)
    tmin[np.unique(isub)] = np.nan
    u = np.unique(isub)
    tmin[u] = a[isub == u[0], 2] if nsub == 1 else [a[isub == k, 2][0] for k in u]
    nu = np.zeros(nch)
    uc = np.unique(ichan)
    nu[uc] = [a[(ichan == k) & (isub == u[0]), 3][0] for k in uc]
    meta.setdefault("src", "?")
    return {"S": S, "t_min": tmin.astype(np.float64), "nu_mhz": nu.astype(np.float64),
            "mjd0": meta.get("mjd0"), "src": meta["src"]}

def clean_stats(S):
    bad = ~np.isfinite(S) | (S <= 0)
    return float(1.0 - bad.mean())

def prep(S, dt_sec, whiten=False):
    """Normalise, mask, Hamming windows. Returns X (zero-mean masked).

    whiten=True: per-channel robust standardisation (standard secondary-spectrum
    preprocessing) to kill time-invariant comb bandpass harmonics."""
    S = np.where(np.isfinite(S) & (S > 0), S, np.nan)
    med = np.nanmedian(S)
    sig = 1.4826 * np.nanmedian(np.abs(S - med))
    X = (S - med) / sig
    if whiten:
        cm = np.nanmedian(X, axis=0)
        cs = 1.4826 * np.nanmedian(np.abs(X - cm), axis=0)
        csm = float(np.nanmedian(cs[np.isfinite(cs)]))
        ok = np.isfinite(cs) & (cs > 0.05 * csm)
        X = np.where(ok[None, :], (X - cm) / np.where(ok, cs, 1.0), 0.0)
    X[~np.isfinite(X)] = 0.0
    nt, nf = X.shape
    # explicit 10% outer Hamming taper
    wt = 0.9 * np.hanning(nt) + 0.1
    wf = 0.9 * np.hanning(nf) + 0.1
    return X * wt[:, None] * wf[None, :], med, sig

def resample_lambda(X, nu_mhz):
    """Uniform-wavelength channel axis.

    Channel frequencies nu_mhz must already be sorted by increasing lambda
    (decreasing nu). Interpolating the axis itself keeps time structure in
    each column and resamples the wavelength sampling uniformly in O(nf).
    Guarded: the target axis must be strictly increasing."""
    lam = C_MPS / (np.asarray(nu_mhz, dtype=float) * 1e6)
    lam_u = np.linspace(lam.min(), lam.max(), len(lam))
    if np.any(np.diff(lam_u) <= 0) or np.any(~np.isfinite(lam)) or np.any(~np.isfinite(lam_u)):
        raise ValueError("resample_lambda: non-monotonic or non-finite wavelength axis")
    order = np.argsort(lam, kind="stable")
    lam = lam[order]
    Xs = X[:, order]
    Y = np.empty((X.shape[0], len(lam_u)), dtype=X.dtype)
    for j in range(X.shape[0]):
        Y[j] = np.interp(lam_u, lam, Xs[j])
    dl = lam_u[1] - lam_u[0]
    return Y, lam_u, dl

def secondary(X, dt_sec, dl):
    """2D FFT power, fftshifted. ft axis Hz, fl axis cycles/(m*sec)."""
    nt, nf = X.shape
    P = np.abs(np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(X)))) ** 2
    ft = np.fft.fftshift(np.fft.fftfreq(nt, d=dt_sec))
    fl = np.fft.fftshift(np.fft.fftfreq(nf, d=dl))
    return P, ft, fl

def normalize(P, size=31):
    """Normalized secondary spectrum: divide by 2D-median background.

    Background estimated on a 1/8 block-mean grid (window scaled by 1/8) then
    bilinearly upsampled: the median background is smooth on the window scale,
    so this is visually identical at ~50x the speed for large arrays.
    Arrays smaller than 64 px on a side use the exact medfilt2d."""
    from scipy.signal import medfilt2d
    tiny = max(float(np.percentile(P, 1.0)), 1e-30)
    Pm = np.maximum(P, tiny)
    f = 8
    nt, nf = Pm.shape
    if nt < 64 or nf < 64:
        bg = medfilt2d(Pm, (size, size))
    else:
        nt2, nf2 = nt // f, nf // f
        B = Pm[:nt2 * f, :nf2 * f].reshape(nt2, f, nf2, f).mean(axis=(1, 3))
        w = max(3, (size // f) | 1)
        B = medfilt2d(B, (w, w))
        from scipy.ndimage import map_coordinates
        ri, rf = np.meshgrid(np.linspace(0, nt2 - 1, nt), np.linspace(0, nf2 - 1, nf), indexing="ij")
        bg = map_coordinates(B, (ri, rf), order=1, mode="nearest")
    return P / np.maximum(bg, tiny)

def hough_eta(P, ft, fl, eta_grid, ft_min_hz=0.0, fl_min=0.0, fl_max=None, q=None):
    """Normalized parabola-sum SNR per eta. z vs median/MAD over grid.

    q in (0,1]: ridge metric — average of the top-q fraction of curve pixels
    (an arc is a ridge, not a uniform excess); None = plain mean.
    fl_max: drop curve points with |fl| >= fl_max (kills fl-edge interp
    columns that masquerade as low-eta arcs). Vectorized over the eta grid."""
    ft2 = ft ** 2
    eg = np.outer(eta_grid, ft2)                       # (K, nt): fl = eta*ft^2
    idx = np.clip(np.searchsorted(fl, eg.ravel()).reshape(eg.shape), 0, len(fl) - 1)
    flv = fl[idx]
    ok = np.broadcast_to(np.abs(ft)[None, :] > ft_min_hz, eg.shape).copy()
    if fl_min:
        ok &= np.abs(flv) > fl_min
    ok &= (eg >= fl.min()) & (eg <= fl.max())
    if fl_max is not None:
        ok &= np.abs(flv) < fl_max
    n_ok = ok.sum(axis=1)
    V = np.where(ok, P[np.arange(len(ft))[None, :], idx], -np.inf)
    sums = np.full(len(eta_grid), np.nan)
    good = n_ok >= 8
    if q is not None and 0 < q < 1:
        nq = np.maximum(8, (q * n_ok).astype(int))
        Vs = np.sort(V, axis=1)                        # ascending; -inf first
        cols = np.arange(V.shape[1])[None, :]
        sel = np.where(ok & (cols >= (V.shape[1] - nq[:, None])), Vs, np.nan)
        with np.errstate(invalid="ignore"):
            sums[good] = np.nanmean(sel[good], axis=1)
    else:
        sums[good] = np.where(ok, V, 0.0).sum(axis=1)[good] / n_ok[good]
    med = np.nanmedian(sums)
    mad = 1.4826 * np.nanmedian(np.abs(sums - med))
    z = np.where(np.isfinite(sums) & (mad > 0), (sums - med) / mad, np.nan)
    return z, sums

def eta_grid_from_box(ft, fl, n=300):
    """Physically valid curvature grid: parabolas that stay inside the box."""
    ft_edge = np.abs(ft).max()
    fl_edge = np.abs(fl).max()
    fl_res = fl[1] - fl[0]
    lo = fl_res / ft_edge ** 2
    hi = fl_edge / ft_edge ** 2
    return np.logspace(np.log10(lo), np.log10(hi), n)

def arc_snr(P, ft, fl, eta, ft_min_hz=1.5e-3, fl_min=0.0, band=0):
    """Parabola-sum SNR (z-scale) at one eta, optional fl band offset ignored=0."""
    ft2 = ft ** 2
    idx = np.clip(np.searchsorted(fl, eta * ft2), 0, len(fl) - 1)
    ok = (np.abs(ft) > ft_min_hz) & (eta * ft2 >= fl.min()) & (eta * ft2 <= fl.max())
    if band:
        ok &= np.abs(fl[idx] - eta * ft2) <= band
    vals = P[np.arange(len(ft)), idx][ok]
    return float(vals.mean()) if len(vals) else 0.0

def search(P, ft, fl, dft=None, dl=None, eta_grid_in=None, ft_min_hz=0.0, fl_min=0.0):
    eg = eta_grid_from_box(ft, fl) if eta_grid_in is None else eta_grid_in
    z, sums = hough_eta(P, ft, fl, eg, ft_min_hz, fl_min)
    k = int(np.nanargmax(z))
    return {"eta": float(eg[k]), "z": float(z[k]), "z_grid": z,
            "eta_grid_min": float(eg.min()), "eta_grid_max": float(eg.max())}

def doppler_asym(P, ft, fl, eta):
    ft2 = ft ** 2
    idx = np.clip(np.searchsorted(fl, eta * ft2), 0, len(fl) - 1)
    ok = (eta * ft2 >= fl.min()) & (eta * ft2 <= fl.max())
    thr = 2.0 * float(np.min(np.abs(ft[ft != 0])))
    pos = ok & (ft > thr)
    neg = ok & (ft < -thr)
    a = P[np.arange(len(ft)), idx][pos].mean()
    b = P[np.arange(len(ft)), idx][neg].mean()
    return float((a - b) / (a + b)) if (a + b) > 0 else 0.0

def inject_arc(X, ft, fl, eta, amp, dl, dt_sec, rng):
    """Build screen whose secondary power adds a strip along fl=eta*ft^2."""
    nt, nf = X.shape
    Z = (rng.standard_normal((nt, nf)) + 1j * rng.standard_normal((nt, nf))) / np.sqrt(2)
    # parabolic phase: screen(t,dlam) = sum_k exp(2pi i (ft_k t + eta ft_k^2 lam))
    tt = (np.arange(nt) - nt // 2) * dt_sec
    ll = (np.arange(nf) - nf // 2) * dl
    ft_k = np.fft.fftshift(np.fft.fftfreq(nt, d=dt_sec))
    ft_use = ft_k[np.abs(ft_k) > 1.5e-3]
    scr = np.zeros((nt, nf), dtype=np.complex128)
    for fk in ft_use:
        scr += np.exp(2j * np.pi * (fk * tt) )[:, None] * np.exp(2j * np.pi * (eta * fk ** 2) * ll)[None, :]
    scr /= np.sqrt(len(ft_use))
    tgt = float(np.abs(X).std()) * amp
    scr *= tgt / max(float(np.abs(scr).std()), 1e-30)
    return X + scr.real.astype(X.dtype)
