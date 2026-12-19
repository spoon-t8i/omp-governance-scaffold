#!/usr/bin/env python3
"""WCS-driven cutout from a remote FITS tile WITHOUT downloading it.

All byte traffic goes through preflight_fetch.py (--ranges). Fetches the tile
header in doubling block windows until END, inverts the TAN WCS for the target
sky position, requests ONLY the row-window bytes covering the requested box
(default 10" square), then writes a small local FITS with a corrected header
(shifted CRPIX) around the raw big-endian rows.
"""
import argparse
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import time

FITS_BLOCK = 2880


def gate_fetch(url, out, receipt, tag, gate, python, ranges=None, seq=False):
    cmd = [python, gate, url, out, "--receipt", receipt, "--tag", tag]
    if ranges:
        cmd += ["--ranges", ranges]
    if ranges and seq:
        cmd += ["--ranges-seq"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    ok = r.returncode == 0
    return ok, r.stdout.strip(), r.stderr.strip(), time.time() - t0


def parse_cards(data):
    """Return (cards dict, complete, header_bytes). cards: key->raw value str."""
    cards, n = {}, len(data) // 80
    for i in range(n):
        c = data[i * 80:(i + 1) * 80]
        key = c[:8].decode("ascii", "replace").strip()
        if key == "END":
            hb = (i + 1 + 27) // 28 * FITS_BLOCK
            return cards, True, hb
        if key in ("COMMENT", "HISTORY", ""):
            continue
        cards[key] = c[10:30].decode("ascii", "replace").strip()
    return cards, False, None


def hdr_float(cards, key):
    v = cards.get(key)
    if v is None:
        return None
    return float(v.split("/")[0].strip())


def tan_deproject(ra, dec, ra0, dec0):
    """Sky -> intermediate world coords (degrees), TAN (gnomonic)."""
    a, d = math.radians(ra), math.radians(dec)
    a0, d0 = math.radians(ra0), math.radians(dec0)
    cosc = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(a - a0)
    xi = math.cos(d) * math.sin(a - a0) / cosc
    eta = (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(a - a0)) / cosc
    return math.degrees(xi), math.degrees(eta)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ra", type=float, required=True)
    ap.add_argument("--dec", type=float, required=True)
    ap.add_argument("--arcsec", type=float, default=10.0)
    ap.add_argument("--receipt", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--gate", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "preflight_fetch.py"))
    ap.add_argument("--python", default=sys.executable)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as td:
        # 1) header: doubling block windows until END
        cards, hb = None, None
        for blocks in (4, 12, 28, 60):
            htmp = os.path.join(td, "hdr.bin")
            ok, out, err, _ = gate_fetch(args.url, htmp, args.receipt, args.tag + "_hdr",
                                          args.gate, args.python, ranges=f"0-{blocks * FITS_BLOCK - 1}")
            if not ok:
                print(json.dumps({"error": f"header fetch: {err}"}, allow_nan=False))
                return 3
            cards, complete, hb = parse_cards(open(htmp, "rb").read())
            if complete:
                break
        if not hb:
            print(json.dumps({"error": "header END not found in 60 blocks"}, allow_nan=False))
            return 3
        if cards.get("SIMPLE") != "T" or int(cards["NAXIS"]) < 2:
            print(json.dumps({"error": "primary HDU not a simple image"}, allow_nan=False))
            return 3
        n1, n2 = int(cards["NAXIS1"]), int(cards["NAXIS2"])
        bitpix = int(cards["BITPIX"])
        esz = abs(bitpix) // 8
        fmt = {-32: ">f", -64: ">d", 16: ">h", 32: ">i", 8: ">b"}[bitpix]

        # 2) WCS invert -> center pixel (0-based)
        cd = {}
        for a in (1, 2):
            for b in (1, 2):
                v = hdr_float(cards, f"CD{a}_{b}")
                if v is None:
                    print(json.dumps({"error": f"missing CD{a}_{b}"}, allow_nan=False))
                    return 3
                cd[(a, b)] = v
        crpix1, crpix2 = hdr_float(cards, "CRPIX1"), hdr_float(cards, "CRPIX2")
        crval1, crval2 = hdr_float(cards, "CRVAL1"), hdr_float(cards, "CRVAL2")
        det = cd[(1, 1)] * cd[(2, 2)] - cd[(1, 2)] * cd[(2, 1)]
        xi, eta = tan_deproject(args.ra, args.dec, crval1, crval2)
        dx = (xi * cd[(2, 2)] - eta * cd[(1, 2)]) / det
        dy = (eta * cd[(1, 1)] - xi * cd[(2, 1)]) / det
        cx, cy = (crpix1 - 1) + dx, (crpix2 - 1) + dy

        # 3) window
        scale = math.sqrt(abs(det)) * 3600.0
        w = int(round(args.arcsec / scale))
        if w > min(n1, n2):
            print(json.dumps({"error": f"box {w}px > tile {n1}x{n2}"}, allow_nan=False))
            return 3
        x0 = int(round(cx - w / 2.0))
        y0 = int(round(cy - w / 2.0))
        x0 = max(0, min(x0, n1 - w))
        y0 = max(0, min(y0, n2 - w))
        if not (0 <= cx < n1 and 0 <= cy < n2):
            print(json.dumps({"error": "target outside tile", "cx": cx, "cy": cy}, allow_nan=False))
            return 3

        # 4) row-window ranges through the gate
        payload = b""
        gbytes = 0
        y = 0
        while y < w:
            chunk = min(1024, w - y)
            rows = [hb + (y0 + y + i) * n1 * esz + x0 * esz for i in range(chunk)]
            spec = ",".join(f"{r}-{r + w * esz - 1}" for r in rows)
            ptmp = os.path.join(td, f"rows_{y}.bin")
            ok, gout, err, _ = gate_fetch(args.url, ptmp, args.receipt,
                                           f"{args.tag}_r{y}", args.gate, args.python, ranges=spec, seq=True)
            if not ok:
                print(json.dumps({"error": f"rows fetch: {err}"}, allow_nan=False))
                return 3
            payload += open(ptmp, "rb").read()
            y += chunk
        expect = w * w * esz
        if len(payload) != expect:
            print(json.dumps({"error": f"payload {len(payload)} != {expect}"}, allow_nan=False))
            return 3

        # 5) local FITS with shifted CRPIX
        nancount = 0
        npix = len(payload) // esz
        if bitpix in (-32, -64):
            c = "d" if bitpix == -64 else "f"
            for v in struct.unpack(f">{npix}{c}", payload):
                if v != v or v in (float("inf"), float("-inf")):
                    nancount += 1
        f_clean = 1.0 - nancount / max(1, npix)
        out_cards = [
            ("SIMPLE", "T"), ("BITPIX", str(bitpix)), ("NAXIS", "2"),
            ("NAXIS1", str(w)), ("NAXIS2", str(w)),
            ("CRPIX1", f"{crpix1 - x0:.6f}"), ("CRPIX2", f"{crpix2 - y0:.6f}"),
            ("CRVAL1", f"{crval1:.8f}"), ("CRVAL2", f"{crval2:.8f}"),
            ("CD1_1", f"{cd[(1, 1)]:.10e}"), ("CD1_2", f"{cd[(1, 2)]:.10e}"),
            ("CD2_1", f"{cd[(2, 1)]:.10e}"), ("CD2_2", f"{cd[(2, 2)]:.10e}"),
            ("CTYPE1", f"'{cards.get('CTYPE1', 'RA---TAN')}'"),
            ("CTYPE2", f"'{cards.get('CTYPE2', 'DEC--TAN')}'"),
            ("BUNIT", f"'{cards.get('BUNIT', 'e-/s')}'"),
        ]
        hist = [f"HISTORY src=rows x0={x0} y0={y0} w={w} from tile {n1}x{n2}"]
        hdr = b""
        for k, v in out_cards:
            hdr += (f"{k:<8}= {v}").ljust(80)[:80].encode("ascii", "replace")
        for h in hist:
            hdr += h[:80].ljust(80).encode("ascii")
        hdr += "END".ljust(80).encode("ascii")
        hdr = hdr.ljust((len(hdr) + 2879) // 2880 * 2880, b" ")
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "wb") as fh:
            fh.write(hdr + payload)
        sha = hashlib.sha256(hdr + payload).hexdigest()
        json.dump({"out": args.out, "w": w, "scale_arcsec": round(scale, 4),
                   "box": [x0, y0, w], "f_clean": round(f_clean, 5), "sha256": sha,
                   "bitpix": bitpix, "header_bytes": hb}, open(args.out + ".meta.json", "w"),
                  allow_nan=False)
        print(json.dumps({"out": args.out, "w": w, "scale": round(scale, 4),
                          "f_clean": round(f_clean, 5), "sha256": sha[:12]}, allow_nan=False))
        return 0


if __name__ == "__main__":
    sys.exit(main())
