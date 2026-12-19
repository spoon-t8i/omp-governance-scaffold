#!/usr/bin/env python3
"""Pre-download budget & mode gate. HEAD/metadata check BEFORE any body streaming.

Refuses (non-zero exit, zero body bytes) if:
  (a) spent_so_far + Content-Length > cap (default 500,000,000 B), or Content-Length
      is missing without an explicit --max-bytes capped-stream guard;
  (b) the artifact is a calibrator (.cf/.cal extension, CAL-mode filename token, or
      PSRFITS PSSOPT MODE/OBS_MODE == CAL/GAIN) or a non-science artifact
      (archive/image/web extensions).

Every attempted and completed transfer is recorded in the budget receipt
(URL, status, exact bytes, SHA-256) BEFORE the download can be deleted.
Receipt JSON is strict: allow_nan=False.

Exit codes: 0 ok | 2 budget breach | 3 no Content-Length & no --max-bytes guard |
4 calibrator/non-science | 5 http/network error | 6 cap exceeded mid-stream.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_CAP = 500_000_000
UA = "scint-arcs-pilot/1.0 (preflight-fetch)"
REJECT_EXT = {".cf", ".cal", ".calfits", ".zip", ".tar", ".gz", ".tgz", ".bz2",
              ".xz", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".html", ".htm",
              ".mp4", ".avi"}
FITS_EXT = {".fits", ".rfits", ".psfit", ".psfits", ".f90", ".dynspec",
            ".sbd", ".sbb", ".sbe", ".sbd2", ".sbb2", ".sbe2"}
CAL_MODES = {"CAL", "GAIN", "CALIBRATION"}
FITS_BLOCK = 2880


def _load_receipt(path):
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return {"budget_cap": DEFAULT_CAP, "entries": [], "notes": []}


def _spent(rec):
    return sum(int(e.get("bytes_transferred", 0)) for e in rec["entries"])


def _save_receipt(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    with os.fdopen(fd, "w") as fh:
        json.dump(rec, fh, indent=1, allow_nan=False)
    os.replace(tmp, path)


def _record(path, rec, entry):
    entry["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    rec["entries"].append(entry)
    rec["total_bytes"] = _spent(rec)
    _save_receipt(path, rec)


def _head(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        cl = r.headers.get("Content-Length")
        return r.status, (int(cl) if cl is not None else None), dict(r.headers)


def _range_get(url, n):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Range": f"bytes=0-{n - 1}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        cr = r.headers.get("Content-Range")
        total = None
        if cr and "/" in cr:
            try:
                total = int(cr.rsplit("/", 1)[1])
            except ValueError:
                pass
        return r.status, r.read(), total


def _fits_cal_probe(url, probe_bytes=6 * FITS_BLOCK):
    """Return (mode_or_None, bytes_used); raises on network error."""
    status, data, _ = _range_get(url, probe_bytes)
    mode = None
    if data[:10] != b"SIMPLE  = ":
        return mode, len(data)
    off = 0
    while off + FITS_BLOCK <= len(data):
        blk = data[off:off + FITS_BLOCK]
        off += FITS_BLOCK
        for i in range(0, FITS_BLOCK, 80):
            card = blk[i:i + 80].decode("ascii", "replace")
            key = card[:8].strip()
            if key in ("MODE", "OBS_MODE", "PSSMODE"):
                val = card[10:].split("/")[0].strip().strip("'").strip()
                if val.upper() in CAL_MODES:
                    mode = val.upper()
        if card[:8].strip() == "END":
            pass
    return mode, len(data)


def _cal_filename(name):
    base = os.path.basename(urllib.parse.urlparse(name).path).lower()
    ext = os.path.splitext(base)[1]
    if ext in REJECT_EXT:
        return f"rejected-extension:{ext}"
    if re.search(r"(^|[_\-.])cal([_\-.]|$)", base):
        return "calibrator-filename-token"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--receipt", required=True)
    ap.add_argument("--cap", type=int, default=DEFAULT_CAP)
    ap.add_argument("--max-bytes", type=int, default=None,
                    help="capped-stream guard when Content-Length is missing")
    ap.add_argument("--tag", default="")
    ap.add_argument("--seed-spent", type=int, default=0,
                    help="one-time provenance for bytes spent before the gate existed")
    ap.add_argument("--skip-fits-probe", action="store_true")
    args = ap.parse_args()

    rec = _load_receipt(args.receipt)
    rec["budget_cap"] = args.cap
    if args.seed_spent and rec.get("notes", []) == [] or args.seed_spent and \
            not any(n.get("seed") for n in rec.get("notes", [])):
        rec.setdefault("notes", []).append(
            {"seed": True, "bytes": args.seed_spent,
             "why": "pre-gate API/JS discovery probes, accounted conservatively"})
        rec["entries"].append({"url": "SEED:pre-gate-discovery-probes",
                               "http_status": None, "decision": "pre-gate-accounting",
                               "bytes_transferred": args.seed_spent, "sha256": None})
        _save_receipt(args.receipt, rec)
    spent = _spent(rec)

    entry = {"url": args.url, "tag": args.tag, "out": args.out,
             "http_status": None, "content_length": None,
             "decision": None, "reason": None, "bytes_transferred": 0,
             "sha256": None}

    # 1) metadata: HEAD, fallback Range 0-0 for total size
    clen = None

    def _fallback_range():
        nonlocal clen
        st2, _d, total = _range_get(args.url, 1)
        clen = total
        entry["bytes_transferred"] += len(_d)
        entry["http_status"] = st2

    try:
        st, clen, _hdr = _head(args.url)
        entry["http_status"] = st
    except urllib.error.HTTPError as e:
        entry["http_status"] = e.code
        if e.code in (405, 403):
            try:
                _fallback_range()
            except Exception as e2:
                entry["decision"] = "error"
                entry["reason"] = f"head-fallback-{type(e2).__name__}"
                _record(args.receipt, rec, entry)
                print(f"REFUSED head-fallback {type(e2).__name__}", file=sys.stderr)
                return 5
        else:
            entry["decision"] = "error"
            entry["reason"] = f"http-{e.code}"
            _record(args.receipt, rec, entry)
            print(f"REFUSED http {e.code}", file=sys.stderr)
            return 5
    except Exception:
        # HEAD timeout/reset (some APIs hang on HEAD): Range probe fallback
        try:
            _fallback_range()
        except Exception as e2:
            entry["decision"] = "error"
            entry["reason"] = f"head-{type(e2).__name__}"
            _record(args.receipt, rec, entry)
            print(f"REFUSED head {type(e2).__name__}", file=sys.stderr)
            return 5

    # 2) calibrator / non-science refusal BEFORE body bytes
    why = _cal_filename(args.url)
    if why:
        entry["decision"] = "rejected-calibrator-or-nonscience"
        entry["reason"] = why
        _record(args.receipt, rec, entry)
        print(f"REFUSED {why}", file=sys.stderr)
        return 4

    # 3) budget refusal BEFORE body bytes
    if clen == 0:
        clen = None  # chunked/unknown length: treat as missing Content-Length
    limit = clen if clen is not None else args.max_bytes
    if clen is None and args.max_bytes is None:
        entry["decision"] = "rejected-no-length"
        entry["reason"] = "Content-Length missing and no --max-bytes guard"
        _record(args.receipt, rec, entry)
        print("REFUSED no Content-Length, no capped-stream guard", file=sys.stderr)
        return 3
    if spent + limit > args.cap:
        entry["decision"] = "rejected-budget"
        entry["reason"] = f"spent {spent} + content_length {limit} > cap {args.cap}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED budget: {spent}+{limit}>{args.cap}", file=sys.stderr)
        return 2

    # 4) PSRFITS mode tag probe (Range; counted against budget)
    ext = os.path.splitext(urllib.parse.urlparse(args.url).path)[1].lower()
    if ext in FITS_EXT and not args.skip_fits_probe:
        try:
            mode, nb = _fits_cal_probe(args.url)
            entry["bytes_transferred"] += nb
            entry["fits_mode"] = mode
            if mode in CAL_MODES:
                entry["decision"] = "rejected-calibrator-or-nonscience"
                entry["reason"] = f"psrfits-mode:{mode}"
                _record(args.receipt, rec, entry)
                print(f"REFUSED calibrator PSRFITS MODE={mode}", file=sys.stderr)
                return 4
        except Exception as e:
            entry["decision"] = "error"
            entry["reason"] = f"probe-{type(e).__name__}"
            _record(args.receipt, rec, entry)
            print(f"REFUSED fits probe {type(e).__name__}", file=sys.stderr)
            return 5
        if spent + entry["bytes_transferred"] + (clen or 0) > args.cap:
            entry["decision"] = "rejected-budget"
            entry["reason"] = "cap exceeded once probe bytes counted"
            _record(args.receipt, rec, entry)
            print("REFUSED budget after probe", file=sys.stderr)
            return 2

    # 5) capped stream to disk, hash while writing
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    h = hashlib.sha256()
    got = 0
    hard = args.max_bytes if clen is None else (clen if args.max_bytes is None
                                                else min(clen, args.max_bytes))
    try:
        req = urllib.request.Request(args.url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=300) as r, \
                open(args.out, "wb") as fh:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                got += len(chunk)
                if got > hard:
                    fh.close()
                    os.remove(args.out)
                    entry["bytes_transferred"] += got
                    entry["decision"] = "rejected-budget-midstream"
                    entry["reason"] = f"streamed {got} > guard {hard}"
                    _record(args.receipt, rec, entry)
                    print(f"ABORT mid-stream cap {got}>{hard}", file=sys.stderr)
                    return 6
                h.update(chunk)
                fh.write(chunk)
    except Exception as e:
        entry["bytes_transferred"] += got
        entry["decision"] = "error"
        entry["reason"] = f"stream-{type(e).__name__}"
        _record(args.receipt, rec, entry)
        print(f"ERROR stream {type(e).__name__}", file=sys.stderr)
        return 5

    entry["bytes_transferred"] += got
    entry["sha256"] = h.hexdigest()
    entry["decision"] = "completed"
    _record(args.receipt, rec, entry)
    print(json.dumps({"bytes": got, "sha256": entry["sha256"][:16],
                      "total_spent": rec["total_bytes"], "out": args.out},
                     allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
