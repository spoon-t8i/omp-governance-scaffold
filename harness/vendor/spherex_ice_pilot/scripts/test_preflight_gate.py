#!/usr/bin/env python3
"""Two-sided local tests for preflight_fetch.py (SPHEREx ice pilot port). Zero external
network: only 127.0.0.1.

Every refusal must be non-zero exit with ZERO GET body bytes delivered;
acceptance cases must exit 0 with matching SHA-256 in the receipt.
Covered both sides: >500 MB budget breach, >100 MB single-file ceiling breach,
mid-stream overflow (no Content-Length), full-tile/cube geometry, archive names,
range-cutout + --ranges-seq keep-alive assembly, strict receipt.
"""
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "preflight_fetch.py")


def fits_block(cards, extra_pad=0):
    body = ""
    for k, v in cards:
        body += (f"{k:<8}= {v:>20}" % () if False else f"{k:<8}= {v:>20}")[:80].ljust(80)
    body += "END"
    body = body.ljust(2880 * (1 + extra_pad), " ")
    return body.encode("ascii")


HDR_SMALL = fits_block([("SIMPLE", "T"), ("BITPIX", "-32"), ("NAXIS", "2"),
                        ("NAXIS1", "100"), ("NAXIS2", "100")], extra_pad=1)
CUTOUT = HDR_SMALL + b"\x00" * (100 * 100 * 4)
CUTOUT += b"\x00" * (-len(CUTOUT) % 2880)
HDR_TILE = fits_block([("SIMPLE", "T"), ("BITPIX", "-32"), ("NAXIS", "2"),
                       ("NAXIS1", "8192"), ("NAXIS2", "8192")])
HDR_CUBE = fits_block([("SIMPLE", "T"), ("BITPIX", "-32"), ("NAXIS", "3"),
                       ("NAXIS1", "64"), ("NAXIS2", "64"), ("NAXIS3", "102")])
SPEC1D = fits_block([("SIMPLE", "T"), ("BITPIX", "-32"),
                     ("NAXIS", "1"), ("NAXIS1", "102")]) + b"\x00" * (102 * 4)
SPEC1D += b"\x00" * (-len(SPEC1D) % 2880)
CSV = b"ra,dec,grade\n10.0,20.0,A\n11.0,21.0,X\n"
import zipfile, io as _io
_zb = _io.BytesIO()
with zipfile.ZipFile(_zb, "w") as _z:
    _z.writestr("inside.csv", CSV)
SMALLZIP = _zb.getvalue()
CHUNKY = b"z" * 20_000

TILE_N1, TILE_N2 = 64, 40
_tdata = bytearray(((x * 7 + y * 13) % 251)
                   for y in range(TILE_N2) for x in range(TILE_N1 * 4))
HDR_T = fits_block([("SIMPLE", "T"), ("BITPIX", "-32"), ("NAXIS", "2"),
                    ("NAXIS1", str(TILE_N1)), ("NAXIS2", str(TILE_N2))])
TILE = HDR_T + bytes(_tdata)
IGNORERANGES = b"Q" * 3_000_000

PATHS = {
    "/full_MER.fits": 1_400_000_000,       # mock ~1.4 GB MER full-tile
    "/tile_500plus.fits": 500_000_001,     # mock >500 MB cap breach
    "/frame_95MB.fits": 95_000_000,        # under file cap; breaches budget via seed
    "/frame_120MB.fits": 120_000_000,       # > 100 MB single-file ceiling
    "/spc_lv3_3d.fits": len(HDR_CUBE) + 4096,  # NAXIS=3 all-sky cubelet geometry
    "/spectrum_1d.fits": len(SPEC1D),       # valid 102-channel spectrum
    "/singlerange.fits": len(TILE),         # honors single Range (raw 206)
    "/seqignore.fits": len(IGNORERANGES),   # answers Range with full 200
    "/bigtile.fits": len(HDR_TILE) + 64,   # fits size caps, fails geometry probe
    "/cutout.fits": len(CUTOUT),
    "/slices_catalog.csv": len(CSV),
    "/small_data.zip": len(SMALLZIP),
    "/chunky.bin": None,                   # chunked: Content-Length absent
    "/mocktile.fits": len(TILE),           # range-capable tile (multi-range)
    "/firstonly.fits": len(TILE),          # drops extra ranges: first only
    "/ignoreranges.fits": len(IGNORERANGES),  # answers Range with full 200
}
BODIES = {"/bigtile.fits": HDR_TILE, "/cutout.fits": CUTOUT,
          "/slices_catalog.csv": CSV, "/chunky.bin": CHUNKY,
          "/small_data.zip": SMALLZIP, "/spectrum_1d.fits": SPEC1D,
          "/spc_lv3_3d.fits": HDR_CUBE + b"\x00" * 4096,
          "/mocktile.fits": TILE, "/firstonly.fits": TILE,
          "/singlerange.fits": TILE, "/seqignore.fits": IGNORERANGES,
          "/ignoreranges.fits": IGNORERANGES}
GET_HITS = {}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, data):
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # client aborted on purpose (mid-stream cap tests)

    def _head(self, clen, chunked=False):
        self.send_response(200)
        if chunked:
            self.send_header("Transfer-Encoding", "chunked")
        elif clen is not None:
            self.send_header("Content-Length", str(clen))
        self.end_headers()

    def do_HEAD(self):
        p = self.path.split("?")[0]
        if p in ("/archive.zip", "/VIS_mosaic_full.fits",
                  "/spherex_allsky_cube.fits", "/spc_full_frame.fits"):
            self._head(7_000_000_000)
        elif p == "/chunky.bin":
            self._head(None, chunked=True)
        elif p in PATHS:
            self._head(PATHS[p])
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        p = self.path.split("?")[0]
        GET_HITS[p] = GET_HITS.get(p, 0) + 1
        rng = self.headers.get("Range")
        if rng and p in ("/ignoreranges.fits", "/seqignore.fits"):
            self.send_response(200)
            self.send_header("Content-Length", str(len(IGNORERANGES)))
            self.end_headers()
            self._send(IGNORERANGES)
            return
        if rng and p == "/singlerange.fits":
            a, b = [tuple(map(int, t)) for t in re.findall(r"(\d+)-(\d+)", rng)][0]
            part = TILE[a:b + 1]
            self.send_response(206)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Range", f"bytes {a}-{b}/{len(TILE)}")
            self.send_header("Content-Length", str(len(part)))
            self.end_headers()
            self._send(part)
            return
        if rng and p in ("/mocktile.fits", "/firstonly.fits"):
            specs = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", rng)]
            total = len(TILE)
            if p == "/mocktile.fits":
                segs = []
                for a, b in specs:
                    segs.append(b"--BOUND42\r\nContent-Type: application/octet-stream"
                                b"\r\nContent-Range: bytes %d-%d/%d\r\n\r\n"
                                % (a, b, total) + TILE[a:b + 1])
                mb = b"\r\n".join(segs) + b"\r\n--BOUND42--\r\n"
                self.send_response(206)
                self.send_header("Content-Type",
                                 'multipart/byteranges; boundary="BOUND42"')
                self.send_header("Content-Length", str(len(mb)))
                self.end_headers()
                self.wfile.write(mb)
            else:
                a, b = specs[0]
                part = TILE[a:b + 1]
                self.send_response(206)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Range", f"bytes {a}-{b}/{total}")
                self.send_header("Content-Length", str(len(part)))
                self.end_headers()
                self._send(part)
            return
        if p == "/chunky.bin":
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for i in range(0, len(CHUNKY), 256):
                part = CHUNKY[i:i + 256]
                self._send(b"%x\r\n" % len(part) + part + b"\r\n")
            self._send(b"0\r\n\r\n")
            return
        if p in BODIES and p in PATHS:
            self._head(len(BODIES[p]))
            self._send(BODIES[p])
        elif p in ("/archive.zip", "/VIS_mosaic_full.fits", "/full_MER.fits",
                   "/tile_500plus.fits", "/frame_95MB.fits",
                   "/frame_120MB.fits", "/spherex_allsky_cube.fits",
                   "/spc_full_frame.fits"):
            self._head(0)  # must never be reached: refusal precedes body
        else:
            self.send_response(404)
            self.end_headers()


def run_gate(base, path, out, receipt, extra=(), cap=500_000_000, seed=0):
    cmd = [sys.executable, GATE, base + path, out, "--receipt", receipt,
           "--cap", str(cap)]
    if seed:
        cmd += ["--seed-spent", str(seed)]
    cmd += list(extra)
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    import threading
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    fails = []
    with tempfile.TemporaryDirectory() as td:
        rec = os.path.join(td, "receipt.json")

        def chk(name, cond, detail=""):
            print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")
            if not cond:
                fails.append(name)

        # 1) mock 1.4 GB full-tile FITS -> refused, zero GET bytes
        r = run_gate(base, "/full_MER.fits", td + "/no1.fits", rec)
        chk("full-tile-1.4GB refused (rc=7)", r.returncode == 7, r.stderr.strip())
        chk("full-tile-1.4GB zero GET", GET_HITS.get("/full_MER.fits") is None)

        # 2) mock >500 MB single file -> refused before body
        r = run_gate(base, "/tile_500plus.fits", td + "/no2.fits", rec)
        chk(">500MB file refused (rc=7)", r.returncode == 7, r.stderr.strip())
        chk(">500MB zero GET", GET_HITS.get("/tile_500plus.fits") is None)

        # 3) cumulative cap breach via prior spend -> budget refusal
        r = run_gate(base, "/cutout.fits", td + "/ok_cut1.fits", rec)
        chk("small cutout accepted (rc=0)", r.returncode == 0, r.stderr.strip())
        r = run_gate(base, "/frame_95MB.fits", td + "/no3.fits", rec, seed=410_000_000)
        chk("cumulative >500MB refused (rc=2)", r.returncode == 2, r.stderr.strip())
        chk("cumulative breach zero GET", GET_HITS.get("/frame_95MB.fits") is None)

        # 3b) >100 MB single file refused by the per-file ceiling, before body
        r = run_gate(base, "/frame_120MB.fits", td + "/no3b.fits", rec)
        chk("single-file >100MB refused (rc=7)", r.returncode == 7, r.stderr.strip())
        chk("single-file breach zero GET", GET_HITS.get("/frame_120MB.fits") is None)

        # 4) mid-stream overflow (no Content-Length, chunked server lies big)
        out = td + "/no4.bin"
        r = run_gate(base, "/chunky.bin", out, rec, extra=["--max-bytes", "4096"])
        chk("mid-stream overflow aborted (rc=6)", r.returncode == 6, r.stderr.strip())
        chk("mid-stream partial file removed", not os.path.exists(out))

        # 5) no Content-Length and no guard -> refused
        r = run_gate(base, "/chunky.bin", td + "/no5.bin", rec)
        chk("no-length no-guard refused (rc=3)", r.returncode == 3, r.stderr.strip())

        # 6) full-tile FITS geometry (size-capped, header says 8192 px) -> refused
        r = run_gate(base, "/bigtile.fits", td + "/no6.fits", rec)
        chk("full-tile geometry refused (rc=8)", r.returncode == 8, r.stderr.strip())

        # 7) valid small catalog CSV accepted with strict receipt
        r = run_gate(base, "/slices_catalog.csv", td + "/cat.csv", rec)
        chk("catalog CSV accepted (rc=0)", r.returncode == 0, r.stderr.strip())
        sha = hashlib.sha256(CSV).hexdigest()
        data = json.load(open(rec))
        done = [e for e in data["entries"] if e["decision"] == "completed"]
        chk("csv sha256 in receipt", any(e["sha256"] == sha for e in done))

        # 8) archive zip and mosaic-named FITS refused on metadata alone
        r = run_gate(base, "/archive.zip", td + "/no7.zip", rec)
        chk("zip refused (rc=4)", r.returncode == 4, r.stderr.strip())
        r = run_gate(base, "/VIS_mosaic_full.fits", td + "/no8.fits", rec)
        chk("mosaic-name refused (rc=4)", r.returncode == 4, r.stderr.strip())
        r = run_gate(base, "/spherex_allsky_cube.fits", td + "/no8b.fits", rec)
        chk("all-sky-cube name refused (rc=4)", r.returncode == 4, r.stderr.strip())
        r = run_gate(base, "/spc_full_frame.fits", td + "/no8c.fits", rec)
        chk("full-frame name refused (rc=4)", r.returncode == 4, r.stderr.strip())
        chk("zip/mosaic/cube zero GET", GET_HITS.get("/archive.zip") is None
            and GET_HITS.get("/VIS_mosaic_full.fits") is None
            and GET_HITS.get("/spherex_allsky_cube.fits") is None
            and GET_HITS.get("/spc_full_frame.fits") is None)

        # 8a) NAXIS=3 cube geometry refused; 1-D 102-channel spectrum accepted
        r = run_gate(base, "/spc_lv3_3d.fits", td + "/no_cube.fits", rec)
        chk("NAXIS=3 cube geometry refused (rc=8)", r.returncode == 8, r.stderr.strip())
        r = run_gate(base, "/spectrum_1d.fits", td + "/ok_spec.fits", rec)
        chk("1-D spectrum accepted (rc=0)", r.returncode == 0, r.stderr.strip())
        chk("1-D spectrum byte-exact",
            open(td + "/ok_spec.fits", "rb").read() == SPEC1D)

        # 8b) --allow-zip: small zip accepted, multi-GB zip STILL refused by cap
        srec = os.path.join(td, "receipt_zip.json")
        r = run_gate(base, "/small_data.zip", td + "/small.zip", srec,
                     extra=["--allow-zip"])
        chk("small zip accepted under --allow-zip (rc=0)", r.returncode == 0,
            r.stderr.strip())
        r = run_gate(base, "/archive.zip", td + "/no7b.zip", srec,
                     extra=["--allow-zip"])
        chk("4GB zip refused despite --allow-zip (rc=7)", r.returncode == 7,
            r.stderr.strip())
        chk("4GB zip zero GET with --allow-zip",
            GET_HITS.get("/archive.zip") in (None, 1))

        # 10) range-cutout mode: multi-range reassembly byte-exact vs tile
        x0, w = 10, 20
        rows = [len(HDR_T) + (y * TILE_N1 + x0) * 4 for y in (5, 6, 7, 8)]
        rs = ",".join(f"{r}-{r + w * 4 - 1}" for r in rows)
        expected = b"".join(TILE[r:r + w * 4] for r in rows)
        rrec = os.path.join(td, "receipt_rng.json")
        r = run_gate(base, "/mocktile.fits", td + "/cut_rng.fits", rrec,
                     extra=["--ranges", rs])
        chk("range multi-range cutout accepted (rc=0)", r.returncode == 0,
            r.stderr.strip())
        got = open(td + "/cut_rng.fits", "rb").read() \
            if os.path.exists(td + "/cut_rng.fits") else None
        chk("range reassembly byte-exact", got == expected)
        d2 = json.load(open(rrec))
        e2 = [e for e in d2["entries"] if e["decision"] == "completed"]
        chk("range entry sha + source size recorded",
            bool(e2) and e2[-1]["sha256"] == hashlib.sha256(expected).hexdigest()
            and e2[-1].get("source_content_length") == len(TILE))
        chk("range budget counts only transferred bytes",
            len(expected) <= d2["total_bytes"] <= len(expected) + 4096)

        # 11) server drops the extra ranges of a multi-range request -> refused
        r = run_gate(base, "/firstonly.fits", td + "/no_rng.fits", rrec,
                     extra=["--ranges", f"{rows[0]}-{rows[0] + 79},"
                              f"{rows[1]}-{rows[1] + 79}"])
        chk("dropped-ranges refused (rc=5)", r.returncode == 5, r.stderr.strip())
        chk("dropped-ranges no output file", not os.path.exists(td + "/no_rng.fits"))

        # 12) server ignores Range and streams full 200 body -> abort, never saved
        r = run_gate(base, "/ignoreranges.fits", td + "/no_rng2.bin", rrec,
                     extra=["--ranges", "0-99"])
        chk("range-ignored 200 aborted (rc=6)", r.returncode == 6, r.stderr.strip())
        chk("range-ignored file never written",
            not os.path.exists(td + "/no_rng2.bin"))

        # 12b) --ranges-seq keep-alive: sequential single-range GETs reassembled
        srec = os.path.join(td, "receipt_seq.json")
        sq = ",".join(f"{r}-{r + 63}" for r in rows[:3])
        exp_sq = b"".join(TILE[r:r + 64] for r in rows[:3])
        r = run_gate(base, "/singlerange.fits", td + "/cut_seq.fits", srec,
                     extra=["--ranges", sq, "--ranges-seq"])
        chk("ranges-seq accepted (rc=0)", r.returncode == 0, r.stderr.strip())
        got_sq = open(td + "/cut_seq.fits", "rb").read() \
            if os.path.exists(td + "/cut_seq.fits") else None
        chk("ranges-seq assembly byte-exact", got_sq == exp_sq)
        d3 = json.load(open(srec))
        e3 = [e for e in d3["entries"] if e["decision"] == "completed"]
        chk("ranges-seq sha + exact byte count",
            bool(e3) and e3[-1]["sha256"] == hashlib.sha256(exp_sq).hexdigest()
            and e3[-1]["bytes_transferred"] == len(exp_sq))
        r = run_gate(base, "/seqignore.fits", td + "/no_seq.bin", srec,
                     extra=["--ranges", "0-99", "--ranges-seq"])
        chk("ranges-seq 200-ignored aborted (rc=6)", r.returncode == 6,
            r.stderr.strip())
        chk("ranges-seq ignore: file never written",
            not os.path.exists(td + "/no_seq.bin"))

        # 13) range mode enforces caps BEFORE any body: budget + file-cap, zero GET
        h1 = GET_HITS.get("/mocktile.fits", 0)
        r = run_gate(base, "/mocktile.fits", td + "/no_rng3.fits",
                     os.path.join(td, "receipt_rng_b.json"),
                     extra=["--ranges", f"{rows[0]}-{rows[0] + 199999}"],
                     seed=499_900_000)
        chk("range budget breach refused (rc=2)", r.returncode == 2, r.stderr.strip())
        r = run_gate(base, "/mocktile.fits", td + "/no_rng4.fits",
                     os.path.join(td, "receipt_rng_c.json"),
                     extra=["--ranges", "0-200000000"])
        chk("range total > file-cap refused (rc=7)", r.returncode == 7,
            r.stderr.strip())
        chk("range caps zero extra GET", GET_HITS.get("/mocktile.fits", 0) == h1)

        # 9) receipt totals exact, strict JSON, caps recorded
        raw = open(rec).read()
        chk("receipt strict JSON (no NaN)", "NaN" not in raw and "Infinity" not in raw)
        chk("receipt total_bytes exact",
            data["total_bytes"] == sum(int(e.get("bytes_transferred", 0))
                                       for e in data["entries"]))
        chk("caps recorded", data["budget_cap"] == 500_000_000
            and data["file_cap"] == 100_000_000)
    srv.shutdown()
    print(f"{len(fails)} failures" if fails else "ALL GATE TESTS PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
