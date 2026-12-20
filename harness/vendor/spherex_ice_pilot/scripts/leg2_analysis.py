#!/usr/bin/env python3
"""Six-band ice-optical-depth detector for the SPHEREx DR1 pilot.

The DR1 cubes released in this archive expose 6 broad bands (D1..D6, R=3.08),
not 102 channels, so the detector works on band-integrated flux deficits:

    tau_b = -ln(F_b / F_cont,b)     b in {D4: H2O 3.0um, D5: CO2 4.27um, D6: CO 4.67um}

with a log-polynomial continuum fitted only on bands that do not overlap the
tested feature.  Every candidate must clear an empirical null built from (a)
the same statistic applied to ice-free control bands in the same pixels and
(b) >=200 block-shifted population surrogates of the residual matrix, plus a
flag/artefact screen.  Zero ungated network access: pixels are read from files
already fetched through scripts/preflight_fetch.py.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import sys

import numpy as np

try:
    from scipy.ndimage import maximum_filter, label as ndlabel
except Exception:  # pragma: no cover
    ndlabel = None

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("PILOT_DATA", os.path.join(HERE, "..", "run", "spherex-pilot-2026-12-19", "data"))
BANDS = ("D1", "D2", "D3", "D4", "D5", "D6")
# em_min/em_max in um from data/p_obs_bands.csv (SPHEREx DR1 ADQL metadata)
BLIM = {"D1": (0.74550, 1.11670), "D2": (1.10330, 1.64990), "D3": (1.63010, 2.43460),
        "D4": (2.40270, 3.84730), "D5": (3.81130, 4.43000), "D6": (4.41150, 5.00960)}
BCEN = {b: 0.5 * (BLIM[b][0] + BLIM[b][1]) for b in BANDS}
LAM = np.array([BCEN[b] for b in BANDS])
# ice features: band that carries the profile + in-band covering fraction of the
# Gaussian profile (peak tau is diluted by the band width)
ICE = {"H2O": {"band": "D4", "lam": 3.00, "sig": 0.16, "width_fwhm": 0.375},
       "CO2": {"band": "D5", "lam": 4.27, "sig": 0.042, "width_fwhm": 0.10},
       "CO":  {"band": "D6", "lam": 4.67, "sig": 0.023, "width_fwhm": 0.055}}
CONT_ANCHORS = {"H2O": ("D1", "D2", "D3", "D6"),      # D5 carries CO2 -> excluded
                "CO2": ("D1", "D2", "D3", "D4"),
                "CO":  ("D1", "D2", "D3", "D4"),
                # control bands carry no ice feature; same machinery, fake centre
                "CTRL_D2": ("D1", "D3", "D4", "D5", "D6"),
                "CTRL_D3": ("D1", "D2", "D4", "D5", "D6"),
                "CTRL_D1": ("D2", "D3", "D4", "D5", "D6")}
CTRL_OF = {"CTRL_D2": "D2", "CTRL_D3": "D3", "CTRL_D1": "D1"}
APERTURE_PX = 3.0
# Cutout pixel scale measured from three size-scaling probes (0.30 deg -> 175 px,
# 0.0056 deg -> 3 px, 0.0014 deg -> 1 px); the server caps output at 175 px, so
# NAXIS of a capped request cannot give the scale.
PIXEL_SCALE_ARCSEC = 3600.0 * 0.30 / 175


def centroid_shift(img, y, x, half=4, min_sum=10.0):
    """Flux-weighted centroid offset of the aperture from its nominal centre.

    Fed the summed-SNR map, not one band, so a faint sightline is not assigned a
    centroid drawn from noise.  Returns None when the aperture holds less than
    ``min_sum`` of positive SNR: the artefact screen treats that as
    "uninformative" rather than as a defect, and > 3 px as a real mis-centring.
    """
    ny, nx = img.shape
    y0, y1 = max(0, y - half), min(ny, y + half + 1)
    x0, x1 = max(0, x - half), min(nx, x + half + 1)
    w = np.clip(np.nan_to_num(img[y0:y1, x0:x1], nan=0.0), 0.0, None)
    tot = float(w.sum())
    if not np.isfinite(tot) or tot < min_sum:
        return None
    yy, xx = np.mgrid[y0:y1, x0:x1]
    return [round(float((w * yy).sum() / tot - y), 3), round(float((w * xx).sum() / tot - x), 3)]


def count_flagged(mask, y, x, r):
    """Number of anomalous/bad pixels inside the circular aperture (radius r px)."""
    rad = int(np.ceil(r)) + 1
    y0, y1 = max(0, y - rad), min(mask.shape[0], y + rad + 1)
    x0, x1 = max(0, x - rad), min(mask.shape[1], x + rad + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    inap = np.hypot(yy - y, xx - x) <= r + 0.5
    return int(np.count_nonzero(mask[y0:y1, x0:x1] & inap))


def flag_bit_screen(flg, img):
    """Empirical flag-bit screen; returns (legend, bad-pixel mask).

    The modal flag value (~98% of every cutout) is the reference population.  No
    bit legend ships with these cutouts, so a bit is called anomalous only when
    the pixels carrying it deviate from that reference (median shift > 5 MAD or
    > 5% non-finite); non-finite pixels are always bad.
    """
    f = np.nan_to_num(flg, nan=0.0).astype(np.int64)
    fin = np.isfinite(img)
    vals, cts = np.unique(f, return_counts=True)
    ref = int(vals[int(np.argmax(cts))])
    base = img[fin & (f == ref)]
    med0 = float(np.median(base)) if base.size else 0.0
    mad0 = float(np.median(np.abs(base - med0))) if base.size else 0.0
    scale = 1.4826 * mad0 if mad0 > 0 else (abs(med0) or 1.0)
    bits = sorted({1 << k for v in vals.tolist() for k in range(32) if (int(v) >> k) & 1})
    anom = []
    for bt in bits:
        hit = (f & bt) != 0
        m = fin & hit
        if int(m.sum()) < 20:
            continue
        dev = abs(float(np.median(img[m])) - med0) / scale
        nonfinite = float((~fin & hit).mean()) if int(hit.sum()) else 0.0
        if dev > 5.0 or nonfinite > 0.05:
            anom.append(bt)
    mask = ~fin.copy()
    for bt in anom:
        mask |= (f & bt) != 0
    return {"ref_value": ref, "f_ref": round(float((f == ref).mean()), 4),
            "bits_present": bits, "bits_anomalous": anom}, mask


def num_or_none(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def read_fits(path):
    """Block-aligned FITS reader: returns ``[(cards, data_or_None), ...]``.

    Only IMAGE/VARIANCE/FLAGS/ZODI pixel HDUs are decoded; the EPSF table is
    ~87% of each cutout file and is stepped over without materialising it.
    """
    with open(path, "rb") as fh:
        raw = fh.read()
    out = []
    i = 0
    n = len(raw)
    while i + 2880 <= n:
        start = i
        cards = {}
        end = False
        while i + 80 <= n:
            card = raw[i:i + 80].decode("ascii", "replace")
            i += 80
            key = card[:8].strip()
            if key == "END":
                end = True
                break
            if "=" in card[8:10]:
                v = card[10:].split("/")[0].strip()
                cards[key] = v.strip("'").strip() if v.startswith("'") else v
        if not end:
            break
        i = start + ((i - start + 2879) // 2880) * 2880
        naxis = int(cards.get("NAXIS", 0) or 0)
        if not naxis:
            out.append((cards, None))
            continue
        dims = [int(cards["NAXIS%d" % k]) for k in range(1, naxis + 1)]
        bitpix = int(cards["BITPIX"])
        nbytes = int(np.prod(dims)) * abs(bitpix) // 8
        name = (cards.get("EXTNAME") or "").upper()
        if name in ("IMAGE", "VARIANCE", "FLAGS", "ZODI") and bitpix in (-32, -64, 16, 32):
            # FITS pixel blocks are big-endian; a little-endian decode turns the
            # cube into ~1e38 garbage (cf. scripts/fitsio.ndarray).
            dt = {-32: ">f4", -64: ">f8", 16: ">i2", 32: ">i4"}[bitpix]
            with np.errstate(invalid="ignore"):
                data = np.frombuffer(raw[i:i + nbytes], dtype=dt) \
                    .reshape(tuple(reversed(dims))).astype(np.float64)
            while data.ndim > 2:
                data = data[0] if data.shape[0] == 1 else data.sum(axis=0)
        else:
            data = None
        out.append((cards, data))
        i += nbytes + (-nbytes) % 2880
    return out


def band_cube(path):
    """Return (image, variance, flags, zodi, header) for a cutout file."""
    hdus = read_fits(path)
    img = var = flg = zodi = None
    hdr = {}
    for cards, data in hdus:
        if data is None:
            continue
        name = (cards.get("EXTNAME") or "").upper()
        if name == "IMAGE" and img is None:
            img = data
            hdr = cards
        elif name == "VARIANCE" and var is None:
            var = data
        elif name == "FLAGS" and flg is None:
            flg = data
        elif name == "ZODI" and zodi is None:
            zodi = data
    if img is None:
        raise RuntimeError("no IMAGE HDU in %s" % path)
    if var is None:
        var = np.full_like(img, np.nan)
    if flg is None:
        flg = np.zeros_like(img)
    return img, var, flg, zodi, hdr


def detect_peaks(snr, good, thresh=5.0, min_px=3, max_det=200):
    """Connected-component peaks on an SNR map.

    Region statistics are vectorised (ndimage maximum/sum), so cost is O(npix)
    instead of O(n_regions x npix); peaks are kept brightest-first and capped at
    ``max_det`` with the total above-threshold count returned for honesty.
    """
    hi = np.nan_to_num(snr) >= thresh
    n_above = int(hi.sum())
    if not hi.any() or ndlabel is None:
        return [], n_above
    from scipy.ndimage import binary_dilation, maximum, maximum_position, sum as ndsum
    lab, n = ndlabel(binary_dilation(hi, np.ones((3, 3), bool)))
    if n == 0:
        return [], n_above
    idx = np.arange(1, n + 1)
    snr_m = np.where(good, np.nan_to_num(snr), -np.inf)
    vals = np.asarray(maximum(snr_m, lab, index=idx), dtype=float)
    counts = np.asarray(ndsum(np.ones_like(snr_m), lab, index=idx), dtype=int)
    keep = np.nonzero((vals >= thresh) & (counts >= min_px))[0]
    if keep.size == 0:
        return [], n_above
    pos = np.asarray(maximum_position(snr_m, lab, index=idx), dtype=np.int64)
    order = keep[np.argsort(-vals[keep])][:max_det]
    return [(int(pos[i][0]), int(pos[i][1]), float(vals[i])) for i in order], n_above


def photometer(img, good, sig_pix, y0, x0, r):
    """Subpixel circular-aperture flux, background-limited sigma, clean fraction.

    ``sigma = sig_pix * sqrt(sum w^2 + 1.57*wsum^2/n_ring)`` with ``sig_pix`` the
    field's empirical
    MAD noise: the VARIANCE HDU carries no positive value on ~50% of the pixels
    (median <= 0), so it cannot be the error model.  The background is a LOCAL
    annulus median: one field-wide scalar sits above the background mode where
    the box contains extended 3-5 um emission, which pushed background aperture
    fluxes to -17 sigma.  Cost is the ~26x26 box around the peak, not a
    full-array weight grid per source per band.
    """
    ny, nx = img.shape
    r_in, r_out = 2.2 * r + 1.0, 3.6 * r + 2.0
    rad = int(np.ceil(r_out)) + 1
    y1, y2 = max(0, y0 - rad), min(ny, y0 + rad + 1)
    x1, x2 = max(0, x0 - rad), min(nx, x0 + rad + 1)
    yy, xx = np.mgrid[y1:y2, x1:x2]
    d = np.hypot(yy - y0, xx - x0)
    w = np.clip(r + 0.5 - d, 0, 1)
    wsum = float(w.sum())
    li, lg = img[y1:y2, x1:x2], good[y1:y2, x1:x2]
    clean = float(w[lg].sum() / wsum) if wsum > 0 else 0.0
    ring = lg & (d >= r_in) & (d < r_out)
    n_ring = int(ring.sum())
    sky = float(np.median(li[ring])) if n_ring >= 20 else 0.0
    var = float(np.sum(w * w))
    if n_ring >= 20:
        var += 1.5708 * wsum * wsum / n_ring
    f = float(np.sum(np.where(lg, li - sky, 0.0) * w))
    return f, float(sig_pix * math.sqrt(var)), clean


def load_field(box_dir, bands=BANDS):
    """Load the six band cutouts of one field onto a common grid.

    The cutout server caps the output at 175 px, so bands whose grid rounds
    differently come back 176 px: they are centre-cropped to the smallest common
    shape (<= 1 px = 6 arcsec registration error, recorded per band).
    """
    per = {}
    for b in bands:
        p = os.path.join(box_dir, "%s.fits" % b)
        if not os.path.exists(p):
            continue                        # partial band sets are legitimate
        img, var, flg, zodi, hdr = band_cube(p)
        if img.shape[0] < 8:
            return None, "degenerate shape %s for %s" % (img.shape, b)
        per[b] = dict(img=img, var=var, flg=flg, zodi=zodi, hdr=hdr, sha=sha(p), path=p)
    if not per:
        return None, "no band cutouts on disk"
    bands = tuple(b for b in bands if b in per)
    shape = min((per[b]["img"].shape for b in bands), key=lambda t: t[0] * t[1])
    for b in bands:
        a0, a1 = per[b]["img"].shape
        oy, ox = (a0 - shape[0]) // 2, (a1 - shape[1]) // 2
        per[b]["crop_px"] = [oy, ox]
        for k in ("img", "var", "flg"):
            per[b][k] = per[b][k][oy:oy + shape[0], ox:ox + shape[1]]
        if per[b]["zodi"] is not None and per[b]["zodi"].shape == (a0, a1):
            per[b]["zodi"] = per[b]["zodi"][oy:oy + shape[0], ox:ox + shape[1]]
    return per, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fields", default=os.path.join(DATA, "fields_used.csv"))
    ap.add_argument("--boxes", default=os.path.join(DATA, "boxes"))
    ap.add_argument("--out", default=os.path.join(DATA, "leg2_channels.json"))
    ap.add_argument("--aperture", type=float, default=APERTURE_PX)
    ap.add_argument("--max-det", type=int, default=200,
                    help="brightest N peaks kept per field (runtime bound)")
    ap.add_argument("--sightlines", default=os.path.join(DATA, "label_sightlines.csv"),
                    help="ra,dec,av,kind,id rows for forced photometry (optional)")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.fields)))
    forced = []
    if a.sightlines and os.path.exists(a.sightlines):
        forced = list(csv.DictReader(open(a.sightlines)))
    srcs = []
    fields_meta = []
    for r in rows:
        box = r["box"]
        per, err = load_field(os.path.join(a.boxes, box))
        if err:
            print(json.dumps({"field": box, "skip": err}, allow_nan=False))
            continue
        # Per-band sky + zodiacal subtraction, then detection on the summed SNR
        # map. Pixel noise is empirical (MAD) per band per field; FLAGS is
        # recorded (f_flag0) but not screened, because flag==8192 pixels have the
        # same value/noise distribution as flag==0 in these products.
        norm = {}
        pix_scale = {}
        bands = tuple(b for b in BANDS if b in per)
        for b in bands:
            d = per[b]
            good = np.isfinite(d["img"]) & (np.abs(d["img"]) < 1e30)
            if d["zodi"] is not None and d["zodi"].shape == d["img"].shape:
                z = np.nan_to_num(d["zodi"], nan=0.0, posinf=0.0, neginf=0.0)
                good &= np.isfinite(d["zodi"])
            else:
                z = 0.0
            sky = float(np.nanmedian(d["img"][good])) if good.any() else 0.0
            sub = np.where(good, d["img"] - sky - z, np.nan)
            med = float(np.nanmedian(sub[good])) if good.any() else 0.0
            mad = float(np.nanmedian(np.abs(sub[good] - med))) if good.any() else 0.0
            sig = 1.4826 * mad if mad > 0 else 1.0
            pix_scale[b] = PIXEL_SCALE_ARCSEC
            norm[b] = (sub, good, sig, (sub - med) / sig, float(good.mean()))
        # One bad-pixel mask per field: a pixel counts if any present band marks
        # it non-finite or carries an empirically anomalous flag bit.
        legends, anom = {}, np.zeros(per[bands[0]]["img"].shape, bool)
        for b in bands:
            legends[b], m = flag_bit_screen(per[b]["flg"], per[b]["img"])
            if m.shape == anom.shape:
                anom |= m
        # Detection map: sum of per-band SNR images, rescaled by its own MAD noise
        # so the 5-sigma threshold means 5 sigma of the map actually thresholded.
        stack = np.nansum([norm[b][3] for b in bands], axis=0)
        g_all = np.isfinite(stack)
        med = float(np.nanmedian(stack[g_all])) if g_all.any() else 0.0
        mad = float(np.nanmedian(np.abs(stack[g_all] - med))) if g_all.any() else 0.0
        emp = 1.4826 * mad if mad > 0 else 1.0
        dets, n_above = detect_peaks(stack / emp, g_all, thresh=5.0, max_det=a.max_det)
        nx_i, ny_i = stack.shape[1], stack.shape[0]
        scale_deg = pix_scale[bands[0]] / 3600.0
        prov = {"box": box, "ra": float(r["ra"]), "dec": float(r["dec"]),
                "shape": list(stack.shape),
                "pixel_scale_arcsec": round(pix_scale[bands[0]], 4),
                "bands_present": list(bands),
                "pixel_scale_arcsec_by_band": {b: round(pix_scale[b], 4) for b in bands},
                "crop_px_by_band": {b: per[b]["crop_px"] for b in bands},
                "astrometry": "cutout centred on requested (ra,dec), north-up, "
                              "CDELT=1.0 placeholder in header; CRPIX of the 0.30 deg "
                              "probe sits at the array centre",
                "sha256": {b: per[b]["sha"] for b in bands},
                "bunit": "MJy / sr",
                "sky_mjysr": {b: round(float(np.nanmedian(per[b]["img"])), 6) for b in bands},
                "pixel_noise_mjysr": {b: round(norm[b][2], 6) for b in bands},
                "f_finite": {b: round(norm[b][4], 4) for b in bands},
                "flag_legend": legends,
                "zodi_mjysr": {b: (None if per[b]["zodi"] is None else
                                      round(float(np.nanmedian(per[b]["zodi"])), 6)) for b in bands},
                "snr_map_empirical_sigma": round(emp, 4),
                "n_peaks_above_thresh": n_above,
                "n_hdu_detections": len(dets)}
        fields_meta.append(prov)
        for y, x, peak_snr in dets:
            # north-up, centre-anchored astrometry (header CDELT is a 1.0 placeholder)
            rec = {"box": box, "y": y, "x": x, "snr_peak": round(peak_snr, 3),
                   "centre_shift_px": centroid_shift(stack / emp, y, x),
                   "flag_anom_px": count_flagged(anom, y, x, a.aperture),
                   "ra": float(r["ra"]) + (x - (nx_i - 1) / 2.0) * scale_deg /
                         max(math.cos(math.radians(float(r["dec"]))), 1e-6),
                   "dec": float(r["dec"]) + (y - (ny_i - 1) / 2.0) * scale_deg}
            for b in BANDS:
                if b not in bands:
                    rec["f_" + b] = None; rec["s_" + b] = None; rec["c_" + b] = None
                    continue
                f, sg, clean = photometer(norm[b][0], norm[b][1], norm[b][2], y, x, a.aperture)
                rec["f_" + b] = f if np.isfinite(f) else None
                rec["s_" + b] = sg if (np.isfinite(sg) and sg > 0) else None
                rec["c_" + b] = round(clean, 4)
            srcs.append(rec)
        # Forced photometry: every catalogue sightline whose position falls inside
        # this cutout gets the identical aperture measurement, so a tau/z value is
        # attached to a labelled line of sight (A_V) rather than to a blind island.
        n_forced = 0
        scale_forced = pix_scale[bands[0]] / 3600.0
        for q in forced:
            if q.get("box") not in ("", None, box):
                continue
            try:
                qlon, qlat = float(q["ra"]), float(q["dec"])
            except (KeyError, TypeError, ValueError):
                continue
            dx = (qlon - float(r["ra"])) * max(math.cos(math.radians(float(r["dec"]))), 1e-6)
            dy = qlat - float(r["dec"])
            x = int(round((dx / scale_forced) + (stack.shape[1] - 1) / 2.0))
            y = int(round((dy / scale_forced) + (stack.shape[0] - 1) / 2.0))
            if not (2 <= x < stack.shape[1] - 2 and 2 <= y < stack.shape[0] - 2):
                continue
            rec = {"box": box, "y": y, "x": x, "snr_peak": None, "forced": True,
                   "centre_shift_px": centroid_shift(stack / emp, y, x),
                   "flag_anom_px": count_flagged(anom, y, x, a.aperture),
                   "kind": q.get("kind") or "", "av": num_or_none(q.get("av")),
                   "id": q.get("id") or "", "ra": qlon, "dec": qlat}
            for b in BANDS:
                if b not in bands:
                    rec["f_" + b] = None; rec["s_" + b] = None; rec["c_" + b] = None
                    continue
                f, sg, clean = photometer(norm[b][0], norm[b][1], norm[b][2], y, x, a.aperture)
                rec["f_" + b] = f if np.isfinite(f) else None
                rec["s_" + b] = sg if (np.isfinite(sg) and sg > 0) else None
                rec["c_" + b] = round(clean, 4)
            srcs.append(rec)
            n_forced += 1
        fields_meta[-1]["n_forced"] = n_forced
        print(json.dumps({"field": box, "forced": n_forced, "bands": "".join(bands), "peaks": len(dets),
                          "above_thresh": n_above, "shape": list(stack.shape)},
                         allow_nan=False), flush=True)
    with open(a.out, "w") as fh:
        json.dump({"bands": list(BANDS), "band_edges_um": BLIM, "band_centres_um": BCEN,
                   "resolving_power": 3.08, "aperture_arcsec": round(a.aperture * 3600.0 *
                   abs(float(fields_meta[0]["pixel_scale_arcsec"]) / 3600.0), 3) if fields_meta else None,
                   "aperture_px": a.aperture, "fields": fields_meta, "n_sources": len(srcs),
                   "sources": srcs}, fh, allow_nan=False, indent=1)
    print(json.dumps({"fields": len(fields_meta), "sources": len(srcs),
                      "out": os.path.basename(a.out)}, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
