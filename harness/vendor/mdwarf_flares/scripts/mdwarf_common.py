"""Shared I/O + robust statistics for the M-dwarf radio pilot.

Data model
----------
subband.npz  : data (nscan, npol, nsub, nch, nbin) uint8 raw total-power codes,
               freqs (nscan, nch) MHz, tbin_s, pols (npol) int, scan_names.
intake receipt: per-scan DAT_OFFS / DAT_SCL (per pol, per channel) giving
               physical value = (code - OFFS) * SCL  (PSRFITS SCALE='FluxDen').
Loader returns, per scan, `codes` (uint8) and `x` (float32 physical) shaped
(npol, nch, nt) with nt = nsub*nbin, time the fastest axis (PSRFITS SUBINT order
NPOL>NCHAN>NBIN verified against the file's own column layout).
"""
import json, math
import numpy as np

MADX = 1.4826
NONFINITE = object()


def strict_json(path, obj):
    txt = json.dumps(obj, indent=1, allow_nan=False, default=lambda o: None)
    if "NaN" in txt or "Infinity" in txt:
        raise ValueError("non-finite value leaked into receipt %s" % path)
    open(path, "w", encoding="utf-8").write(txt)
    return txt


def count_nonfinite(o):
    n = 0
    if isinstance(o, dict):
        for v in o.values():
            n += count_nonfinite(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            n += count_nonfinite(v)
    elif isinstance(o, float):
        n += 0 if math.isfinite(o) else 1
    return n


def strict_load(path):
    def boom(x):
        raise ValueError("non-strict JSON constant %r in %s" % (x, path))
    return json.load(open(path, encoding="utf-8"), parse_constant=boom)


def mad_sigma(x, axis=None):
    x = np.asarray(x, dtype=np.float64)
    med = np.median(x, axis=axis, keepdims=True)
    return MADX * np.median(np.abs(x - med), axis=axis)


class ScanLoader:
    """Lazy per-scan access to subband.npz (memmapped; no full read)."""

    def __init__(self, npz_path, receipt_path):
        self.z = np.load(npz_path, allow_pickle=False)
        self.rc = strict_load(receipt_path)
        self.D = self.z["data"]
        self.scans = [str(s) for s in self.z["scan_names"]]
        self.dt = float(self.z["tbin_s"])
        self.pols = [int(p) for p in self.z["pols"]]

    def __len__(self):
        return len(self.scans)

    def get(self, si):
        sc = self.scans[si]
        m = [s for s in self.rc["scans"] if s["scan"] == sc][0]
        codes = np.moveaxis(self.D[si], 2, 1).astype(np.uint8)      # (npol, nch, nsub, nbin)
        npol, nch, nsub, nbin = codes.shape
        offs = np.array(m["dat_offs"], dtype=np.float64)            # (npol, nch)
        scl = np.array(m["dat_scl"], dtype=np.float64)
        x = np.empty((npol, nch, nsub * nbin), dtype=np.float32)
        for p in range(npol):
            raw = codes[p].reshape(nch, nsub * nbin).astype(np.float32)
            x[p] = (raw - offs[p][:, None].astype(np.float32)) * scl[p][:, None].astype(np.float32)
        t_off = m["rows_used"][0] * nbin * self.dt
        return dict(scan=sc, file=m["file"], codes=codes, x=x,
                    freq=np.asarray(self.z["freqs"], dtype=np.float64)[si].copy(),
                    dt=self.dt, npol=npol, nch=nch, nsub=nsub, nbin=nbin, nt=nsub * nbin,
                    pols=list(self.pols),
                    mjd0=m["imjd"] + (m["smjd"] + t_off) / 86400.0, t_off_s=t_off,
                    code_min=int(codes.min()), code_max=int(codes.max()))


def robust_blocks(x, blk=8192):
    """Piecewise-constant robust baseline/sigma per channel. x: (nch, nt)."""
    nch, nt = x.shape
    nblk = int(math.ceil(nt / blk))
    pad = nblk * blk - nt
    xp = np.concatenate([x, np.repeat(x[:, -1:], pad, axis=1)], axis=1) if pad else x
    v = xp.reshape(nch, nblk, blk).astype(np.float64)
    med = np.median(v, axis=2)
    sig = MADX * np.median(np.abs(v - med[:, :, None]), axis=2)
    sig = np.where(sig > 0, sig, np.nanmedian(sig[sig > 0]) if np.any(sig > 0) else 1.0)
    return med, sig, blk


def apply_blocks(v, b, blk, nt):
    """Expand per-block values (nch, nblk) to (nch, nt)."""
    e = np.repeat(b, blk, axis=1)[:, :nt]
    return e


def channel_quality(codes_pol, sig_c, med_sig, sat_max, sat_min):
    """Per-channel keep mask: sigma range + saturation."""
    npol_free = sig_c
    ok = (npol_free > 0.35 * med_sig) & (npol_free < 3.0 * med_sig)
    nsat = ((codes_pol >= sat_max) | (codes_pol <= sat_min)).mean(axis=1)
    ok &= (nsat < 0.01)
    return ok, nsat
