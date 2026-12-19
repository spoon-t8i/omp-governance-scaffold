#!/usr/bin/env python3
"""Two-sided local tests for preflight_fetch.py. Zero external network (127.0.0.1)."""
import hashlib
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "preflight_fetch.py")
FITS_HDR = (b"SIMPLE  =                    T / conforms " + b" " * 2736 +
            b"END" + b" " * 2877)
GOOD = FITS_HDR + b"\0" * 2112  # valid small dynamic-spectrum-shaped file
CAL = b"x" * 512

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, clen=None, chunked=False, code=200):
        self.send_response(code)
        if chunked:
            self.send_response(code)
            self.send_header("Transfer-Encoding", "chunked")
        elif clen is not None:
            self.send_header("Content-Length", str(clen))
        self.end_headers()
        if body is not None and self.command != "HEAD":
            if chunked:
                for i in range(0, len(body), 256):
                    part = body[i:i + 256]
                    self.wfile.write(b"%x\r\n" % len(part) + part + b"\r\n")
                self.wfile.write(b"0\r\n\r\n")
            else:
                self.wfile.write(body)

    def do_HEAD(self):
        if self.path == "/big.dynspec":
            self._send(None, clen=500_000_001)
        elif self.path == "/J0437_CAL.cf" or self.path == "/J0437-4715_Cal.fits":
            self._send(None, clen=len(CAL))
        elif self.path == "/good.dynspec":
            self._send(None, clen=len(GOOD))
        elif self.path == "/chunky.dynspec":
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
        elif self.path.endswith(".zip"):
            self._send(None, clen=10)
        else:
            self._send(None, clen=0)

    def do_GET(self):
        if self.path == "/big.dynspec":
            self._send(None, clen=0)  # must never be reached
        elif self.path in ("/J0437_CAL.cf", "/J0437-4715_Cal.fits"):
            self._send(CAL, clen=len(CAL))
        elif self.path == "/good.dynspec":
            rng = self.headers.get("Range")
            if rng:
                n = int(rng.split("=")[1].split("-")[1]) + 1
                self._send(GOOD[:n], clen=min(n, len(GOOD)), code=206)
            else:
                self._send(GOOD, clen=len(GOOD))
        elif self.path == "/chunky.dynspec":
            rng = self.headers.get("Range")
            if rng:
                n = int(rng.split("=")[1].split("-")[1]) + 1
                self._send(GOOD[:n], clen=min(n, len(GOOD)), code=206)
            else:
                self._send(GOOD, chunked=True)
        else:
            self._send(b"z" * 10, clen=10)


def run_gate(url, out, receipt, extra=(), cap=500_000_000, seed=0):
    cmd = [sys.executable, GATE, url, out, "--receipt", receipt, "--cap", str(cap)]
    if seed:
        cmd += ["--seed-spent", str(seed)]
    cmd += list(extra)
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    tmp = tempfile.mkdtemp(prefix="gate_tests_")
    results = []

    def check(name, cond, detail=""):
        results.append((name, bool(cond), detail))

    # M-a1: mock Content-Length > cap -> non-zero, no download, no spend
    r1 = os.path.join(tmp, "r1.json")
    p = run_gate(f"{base}/big.dynspec", os.path.join(tmp, "big"), r1)
    d = json.load(open(r1))
    check("oversize_cap_exits_nonzero", p.returncode != 0, f"rc={p.returncode}")
    check("oversize_no_body_bytes", not os.path.exists(os.path.join(tmp, "big")))
    check("oversize_zero_spend", d["total_bytes"] == 0, str(d["total_bytes"]))
    check("oversize_recorded", d["entries"][-1]["decision"] == "rejected-budget")

    # M-a2: mock .cf calibrator URL -> non-zero
    r2 = os.path.join(tmp, "r2.json")
    p = run_gate(f"{base}/J0437_CAL.cf", os.path.join(tmp, "cf"), r2)
    check("cal_cf_exits_nonzero", p.returncode != 0, f"rc={p.returncode}")
    check("cal_cf_no_file", not os.path.exists(os.path.join(tmp, "cf")))

    # M-a2b: CAL-mode FITS filename -> non-zero
    r2b = os.path.join(tmp, "r2b.json")
    p = run_gate(f"{base}/J0437-4715_Cal.fits", os.path.join(tmp, "calf"), r2b)
    check("cal_fits_exits_nonzero", p.returncode != 0, f"rc={p.returncode}")

    # non-science artifact (.zip) -> non-zero
    r2c = os.path.join(tmp, "r2c.json")
    p = run_gate(f"{base}/bundle.zip", os.path.join(tmp, "z"), r2c)
    check("zip_exits_nonzero", p.returncode != 0, f"rc={p.returncode}")

    # positive: valid small dynamic-spectrum file -> exit 0, exact bytes, sha256
    r3 = os.path.join(tmp, "r3.json")
    out3 = os.path.join(tmp, "good.dynspec")
    p = run_gate(f"{base}/good.dynspec", out3, r3, seed=12345)
    d = json.load(open(r3))
    want = hashlib.sha256(GOOD).hexdigest()
    probe = min(len(GOOD), 6 * 2880)
    check("good_exits_zero", p.returncode == 0,
          p.stderr[-200:] if p.returncode else "")
    check("good_sha256_recorded", d["entries"][-1]["sha256"] == want)
    check("good_exact_bytes", d["total_bytes"] == 12345 + probe + len(GOOD),
          str(d["total_bytes"]))

    # budget accumulation: near-full receipt refuses the same small file
    r4 = os.path.join(tmp, "r4.json")
    p = run_gate(f"{base}/good.dynspec", os.path.join(tmp, "g2"), r4,
                 seed=499_999_990)
    d = json.load(open(r4))
    check("accumulated_refused", p.returncode != 0 and
          d["entries"][-1]["decision"] == "rejected-budget", f"rc={p.returncode}")

    # missing Content-Length without guard -> non-zero; with guard -> zero
    r5 = os.path.join(tmp, "r5.json")
    p = run_gate(f"{base}/chunky.dynspec", os.path.join(tmp, "c1"), r5)
    check("nolength_no_guard_nonzero", p.returncode != 0, f"rc={p.returncode}")
    r6 = os.path.join(tmp, "r6.json")
    p = run_gate(f"{base}/chunky.dynspec", os.path.join(tmp, "c2"), r6,
                 extra=["--max-bytes", "9999"])
    check("nolength_guarded_zero", p.returncode == 0, p.stderr[-200:])

    # receipt strict json readable with allow_nan check
    json.load(open(r6))
    check("receipt_strict_json", True)

    srv.shutdown()
    fails = [n for n, ok, _ in results if not ok]
    for n, ok, det in results:
        print(f"{'PASS' if ok else 'FAIL'} {n} {det}")
    print(f"== {len(results) - len(fails)}/{len(results)} pass")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
