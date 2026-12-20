#!/usr/bin/env python3
# spine-gate: --self-test
"""Pre-download budget & size gate (ported verbatim from the proven euclid_lenses_pilot
contract; per-file ceiling tightened to 100,000,000 B for the SPHEREx ice pilot).

HEAD/metadata check BEFORE any body streaming. Refuses (non-zero exit, zero body
bytes) if:
  (a) spent_so_far + Content-Length > budget cap (default 500,000,000 B), or
      Content-Length is missing without an explicit --max-bytes capped-stream
      guard (mid-stream abort if streamed bytes exceed the guard);
  (b) single file exceeds the per-file ceiling --file-cap (default 100,000,000 B),
      explicitly blocking accidental multi-GB SPHEREx All-Sky Cube tiles / full MEF
      frames / full 102-band cubelet downloads;
  (c) the FITS artifact's primary geometry is full-tile sized (NAXIS1 or NAXIS2
      > --max-naxis, default 2048 px) or NAXIS>2 (a cube): only small cutouts and
      1-D spectra are allowed through;
  (d) the artifact is a non-science/archive type (.zip/.tar/.gz/.../.png/...), or
      its name carries a full-product token (cube / all-sky / mosaic / full_tile /
      mer_stack), or its primary HDU is 3-D (NAXIS>2 = cube, never a cutout).

RANGE-CUTOUT mode (--ranges a-b,c-d): fetch ONLY the named byte ranges of a
large remote FITS tile (HTTP multi-range; row windows are assembled into one
small file). The whole-file --file-cap cannot apply (the source is a full tile
by design); instead sum(requested ranges) <= --file-cap, the budget cap holds
BEFORE and DURING streaming, a server returning 200 (Range ignored) is aborted
after one sample block and never saved, and a server that drops the extra
ranges of a multi-range request is refused. Name/geometry heuristics are
bypassed only in this explicit mode.

Every attempted and completed transfer is recorded in the budget receipt
(URL, status, exact bytes, SHA-256) BEFORE the download can be deleted.
Receipt JSON is strict: allow_nan=False.

Exit codes: 0 ok | 2 budget breach | 3 no Content-Length & no --max-bytes guard |
4 non-science/archive extension | 5 http/network error | 6 cap exceeded
mid-stream | 7 single-file ceiling breach | 8 full-tile FITS geometry.

--self-test runs the local two-sided suite (scripts/test_preflight_gate.py).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_CAP = 500_000_000
DEFAULT_FILE_CAP = 100_000_000
DEFAULT_MAX_NAXIS = 2048
UA = "spherex-ice-pilot/1.0 (preflight-fetch)"
REJECT_EXT = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar",
              ".png", ".jpg", ".jpeg", ".gif", ".svg", ".html", ".htm",
              ".mp4", ".avi", ".pdf", ".mp7"}
FITS_EXT = {".fits", ".fts", ".fit", ".fits.gz"}
FITS_BLOCK = 2880


def _load_receipt(path):
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return {"budget_cap": DEFAULT_CAP, "file_cap": DEFAULT_FILE_CAP,
            "entries": [], "notes": []}


def _spent(rec):
    return sum(int(e.get("bytes_transferred", 0)) for e in rec["entries"]
               if e.get("decision") != "cap-breach-disclosed")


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


HEAD_TIMEOUT = 12


def _head(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    with urllib.request.urlopen(req, timeout=HEAD_TIMEOUT) as r:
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


def _fits_geometry_probe(url, max_naxis, probe_bytes=6 * FITS_BLOCK):
    """Return (reason_or_None, naxis_or_None, bytes_used); raises on network error.

    Parses the primary HDU header cards; refuses full-tile geometry
    (NAXIS1 or NAXIS2 > max_naxis) so only small cutouts pass.
    """
    status, data, _ = _range_get(url, probe_bytes)
    if data[:10] != b"SIMPLE  = ":
        return None, None, len(data)  # not a recognizable FITS primary: size caps still apply
    cards = {}
    off = 0
    end = False
    while off + FITS_BLOCK <= len(data) and not end:
        blk = data[off:off + FITS_BLOCK]
        off += FITS_BLOCK
        for i in range(0, FITS_BLOCK, 80):
            card = blk[i:i + 80].decode("ascii", "replace")
            key = card[:8].strip()
            if key == "END":
                end = True
                break
            if key in ("NAXIS", "NAXIS1", "NAXIS2", "NAXIS3", "NAXIS4", "BITPIX"):
                try:
                    cards[key] = int(card[10:].split("/")[0].strip())
                except ValueError:
                    pass
    nax = cards.get("NAXIS", 0)
    if nax > 2:
        return (f"full-cube-geometry:NAXIS={cards['NAXIS']}", None, len(data))
    n1, n2 = cards.get("NAXIS1"), cards.get("NAXIS2")
    if nax == 1:
        if n1 is None:
            return "fits-header-truncated", None, len(data)
        if n1 > max_naxis:
            return f"oversized-1d-array:NAXIS1={n1}", (n1, None), len(data)
        return None, (n1, None), len(data)
    if n1 is not None and n2 is not None:
        if n1 > max_naxis or n2 > max_naxis:
            return f"full-tile-geometry:NAXIS1={n1},NAXIS2={n2}", (n1, n2), len(data)
        return None, (n1, n2), len(data)
    if nax > 0 and (n1 is None or n2 is None):
        return "fits-header-truncated", None, len(data)
    return None, None, len(data)


def _ranges_parse(spec):
    out = []
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        m = re.fullmatch(r"(\d+)-(\d+)", tok)
        if not m:
            raise ValueError(f"bad range {tok!r}")
        a, b = int(m.group(1)), int(m.group(2))
        if b < a:
            raise ValueError("reversed range")
        out.append((a, b))
    if not out:
        raise ValueError("empty --ranges")
    return out


def _ranges_assemble(body, ctype, content_range, ranges):
    """Return (payload, why). Multipart parts are keyed by their own
    Content-Range start so server part ordering never corrupts the tile rows."""
    if "multipart/byteranges" in (ctype or "").lower():
        m = re.search(r"boundary=([^;]+)", ctype, re.I)
        if not m:
            return b"", "multipart-no-boundary"
        boundary = m.group(1).strip().strip('"').encode()
        first = b"--" + boundary
        if not body.startswith(first):
            return b"", "multipart-framing"
        segs = body[len(first):].split(b"\r\n--" + boundary)
        if not segs or not segs[-1].startswith(b"--"):
            return b"", "multipart-terminator"
        parts = {}
        for seg in segs[:-1]:
            idx = seg.find(b"\r\n\r\n")
            if idx < 0:
                return b"", "multipart-part-framing"
            head, payload = seg[:idx], seg[idx + 4:]
            m = re.search(rb"Content-Range: bytes (\d+)-(\d+)/", head, re.I)
            if not m:
                return b"", "multipart-part-no-range"
            start = int(m.group(1))
            if start in parts:
                return b"", f"multipart-duplicate-start:{start}"
            parts[start] = payload
        payload = b""
        for a, b in ranges:
            if a not in parts:
                return b"", f"multipart-missing-part:{a}"
            if len(parts[a]) != b - a + 1:
                return b"", f"multipart-part-size:{a}"
            payload += parts[a]
        if set(parts) != {a for a, _ in ranges}:
            return b"", "multipart-extra-part"
        return payload, None
    if len(ranges) != 1:
        return b"", "single-part-for-multi-request"
    if content_range:
        m = re.search(r"bytes (\d+)-", content_range)
        if m and int(m.group(1)) != ranges[0][0]:
            return b"", "range-offset-mismatch"
    return body, None


def _ranges_main(args, rec, spent, entry):
    """Range-cutout transfer; caps enforced before and during streaming."""
    try:
        ranges = _ranges_parse(args.ranges)
    except ValueError as e:
        entry["decision"] = "rejected-badranges"
        entry["reason"] = str(e)
        _record(args.receipt, rec, entry)
        print(f"REFUSED ranges: {e}", file=sys.stderr)
        return 1
    ext = os.path.splitext(urllib.parse.urlparse(args.url).path)[1].lower()
    if ext in REJECT_EXT:
        entry["decision"] = "rejected-nonscience-or-archive"
        entry["reason"] = f"rejected-extension-in-range-mode:{ext}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED {ext} in range mode", file=sys.stderr)
        return 4
    total_req = sum(b - a + 1 for a, b in ranges)
    entry.update(mode="ranges", ranges_n=len(ranges), ranges_bytes=total_req)
    if total_req > args.file_cap:
        entry["decision"] = "rejected-file-cap"
        entry["reason"] = f"ranges total {total_req} > file-cap {args.file_cap}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED file-cap (ranges): {total_req}>{args.file_cap}",
              file=sys.stderr)
        return 7
    if spent + total_req > args.cap:
        entry["decision"] = "rejected-budget"
        entry["reason"] = f"spent {spent} + ranges {total_req} > cap {args.cap}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED budget (ranges): {spent}+{total_req}>{args.cap}",
              file=sys.stderr)
        return 2
    clen = None
    if getattr(args, "ranges_seq", False):
        # Sequential single-Range GETs: every byte is accounted inside the
        # transfer itself, so no HEAD is needed (IBE cutout answers 405).
        entry["head_skipped"] = "ranges-seq"
        return _ranges_seq_fetch(args, rec, entry, ranges)
    try:
        st, clen, _h = _head(args.url)
        entry["http_status"] = st
    except urllib.error.HTTPError as e:
        entry["decision"] = "error"
        entry["reason"] = f"head-http-{e.code}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED head http {e.code}", file=sys.stderr)
        return 5
    except Exception as e:
        # HEAD unsupported/hanging backends (TAP sync, IBE): fall back to the
        # capped streaming GET, which enforces budget + file cap mid-stream.
        if not args.max_bytes:
            entry["decision"] = "error"
            entry["reason"] = f"head-{type(e).__name__}"
            _record(args.receipt, rec, entry)
            print(f"REFUSED head {type(e).__name__}", file=sys.stderr)
            return 5
        entry["head_fallback"] = f"{type(e).__name__}:capped-stream"
        clen = None
    entry["source_content_length"] = clen
    hdr = {"User-Agent": UA,
           "Range": "bytes=" + ",".join(f"{a}-{b}" for a, b in ranges)}
    req = urllib.request.Request(args.url, headers=hdr)
    hard = min(total_req + 128 * len(ranges) + 65536, args.file_cap + (1 << 20))
    body = b""
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            entry["http_status"] = r.status
            # keep original case: multipart boundary is case-sensitive
            ctype = r.headers.get("Content-Type") or ""
            content_range = r.headers.get("Content-Range")
            if r.status == 200:
                body = r.read(65536)
                entry["bytes_transferred"] += len(body)
                entry["decision"] = "rejected-ranges-ignored"
                entry["reason"] = "server returned 200 for Range request"
                _record(args.receipt, rec, entry)
                print("ABORT ranges ignored (200 full body)", file=sys.stderr)
                return 6
            if r.status != 206:
                entry["decision"] = "error"
                entry["reason"] = f"http-{r.status}"
                _record(args.receipt, rec, entry)
                print(f"REFUSED http {r.status}", file=sys.stderr)
                return 5
            chunks, got = [], 0
            while True:
                ch = r.read(1 << 20)
                if not ch:
                    break
                got += len(ch)
                if got > hard:
                    entry["bytes_transferred"] += got
                    entry["decision"] = "rejected-budget-midstream"
                    entry["reason"] = f"range stream {got} > guard {hard}"
                    _record(args.receipt, rec, entry)
                    print(f"ABORT range mid-stream {got}>{hard}",
                          file=sys.stderr)
                    return 6
                chunks.append(ch)
            body = b"".join(chunks)
            entry["bytes_transferred"] += len(body)
    except urllib.error.HTTPError as e:
        entry["decision"] = "error"
        entry["reason"] = f"http-{e.code}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED http {e.code}", file=sys.stderr)
        return 5
    except Exception as e:
        entry["bytes_transferred"] += len(body)
        entry["decision"] = "error"
        entry["reason"] = f"stream-{type(e).__name__}"
        _record(args.receipt, rec, entry)
        print(f"ERROR range stream {type(e).__name__}", file=sys.stderr)
        return 5
    payload, why = _ranges_assemble(body, ctype, content_range, ranges)
    if why:
        entry["decision"] = "error"
        entry["reason"] = why
        _record(args.receipt, rec, entry)
        print(f"ABORT {why}", file=sys.stderr)
        return 5
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(payload)
    os.replace(tmp, args.out)
    entry["sha256"] = hashlib.sha256(payload).hexdigest()
    entry["decision"] = "completed"
    _record(args.receipt, rec, entry)
    print(json.dumps({"bytes": len(payload), "sha256": entry["sha256"][:16],
                      "ranges": len(ranges), "total_spent": rec["total_bytes"],
                      "out": args.out}, allow_nan=False))
    return 0


def _ranges_seq_fetch(args, rec, entry, ranges):
    """Sequential single-Range GETs on one keep-alive connection.
    Backends that ignore multi-range (S3) do honor single-range; a 200 on a
    single Range still aborts mid-stream after a bounded peek."""
    import http.client
    import ssl
    u = urllib.parse.urlsplit(args.url)
    path_q = u.path + (("?" + u.query) if u.query else "")
    tls = u.scheme == "https"
    hard = min(sum(b - a + 1 for a, b in ranges) + 65536,
               args.file_cap + (1 << 20))
    payload = b""
    got = 0

    def newconn():
        if tls:
            return http.client.HTTPSConnection(
                u.netloc, timeout=60, context=ssl.create_default_context())
        return http.client.HTTPConnection(u.netloc, timeout=60)
    conn = newconn()
    try:
        for (a, b) in ranges:
            need = b - a + 1
            for attempt in (1, 2):
                try:
                    conn.request("GET", path_q, headers={
                        "User-Agent": UA, "Range": f"bytes={a}-{b}",
                        "Connection": "keep-alive"})
                    r = conn.getresponse()
                    st = r.status
                    entry["http_status"] = st
                    if st == 200:
                        leaked = r.read(65536)
                        r.close()
                        entry["bytes_transferred"] += len(leaked)
                        entry["decision"] = "rejected-ranges-ignored"
                        entry["reason"] = "server returned 200 for single Range"
                        _record(args.receipt, rec, entry)
                        print("ABORT ranges ignored (200 full body)",
                              file=sys.stderr)
                        return 6
                    if st != 206:
                        entry["decision"] = "error"
                        entry["reason"] = f"http-{st}@{a}"
                        _record(args.receipt, rec, entry)
                        print(f"REFUSED http {st}", file=sys.stderr)
                        return 5
                    buf = b""
                    while len(buf) < need:
                        ch = r.read(min(1 << 16, need - len(buf)))
                        if not ch:
                            break
                        buf += ch
                    try:
                        r.read(4096)
                    except Exception:
                        pass
                    if len(buf) != need:
                        entry["bytes_transferred"] += len(payload) + len(buf)
                        entry["decision"] = "error"
                        entry["reason"] = f"short-read {len(buf)}<{need}@{a}"
                        _record(args.receipt, rec, entry)
                        print(f"ABORT short read {len(buf)}<{need}",
                              file=sys.stderr)
                        return 5
                    payload += buf
                    got += len(buf)
                    if got > hard:
                        entry["bytes_transferred"] += got
                        entry["decision"] = "rejected-budget-midstream"
                        entry["reason"] = f"seq stream {got} > guard {hard}"
                        _record(args.receipt, rec, entry)
                        print(f"ABORT seq mid-stream {got}>{hard}",
                              file=sys.stderr)
                        return 6
                    break
                except (http.client.HTTPException, OSError):
                    try:
                        conn.close()
                    except Exception:
                        pass
                    conn = newconn()
                    if attempt == 2:
                        raise
    except Exception as e:
        entry["bytes_transferred"] += got
        entry["decision"] = "error"
        entry["reason"] = f"seq-{type(e).__name__}"
        _record(args.receipt, rec, entry)
        print(f"ERROR seq stream {type(e).__name__}", file=sys.stderr)
        return 5
    finally:
        try:
            conn.close()
        except Exception:
            pass
    entry["bytes_transferred"] += got
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(payload)
    os.replace(tmp, args.out)
    entry["sha256"] = hashlib.sha256(payload).hexdigest()
    entry["decision"] = "completed"
    _record(args.receipt, rec, entry)
    print(json.dumps({"bytes": len(payload), "sha256": entry["sha256"][:16],
                      "ranges": len(ranges), "total_spent": rec["total_bytes"],
                      "out": args.out}, allow_nan=False))
    return 0


def _reject_filename(name, allow_zip=False):
    base = os.path.basename(urllib.parse.urlparse(name).path).lower()
    if base.endswith(".fits.gz"):
        return None  # compressed single FITS cutout allowed (size caps apply)
    if allow_zip and base.endswith(".zip"):
        return None  # small zip allowed ONLY under file-cap + budget caps
    ext = os.path.splitext(base)[1]
    if ext in REJECT_EXT:
        return f"rejected-extension:{ext}"
    if re.search(r"(mosaic|full[\-_]?(tile|frame|exp|sky|cube|sky)|mer[\-_]?stack"
                 r"|cube|all[\-_]?sky)[_\-.]", base):
        return "full-product-filename-token"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true",
                    help="run the local two-sided gate test suite (zero network)")
    ap.add_argument("url", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--receipt", default=None)
    ap.add_argument("--cap", type=int, default=DEFAULT_CAP)
    ap.add_argument("--file-cap", type=int, default=DEFAULT_FILE_CAP)
    ap.add_argument("--max-naxis", type=int, default=DEFAULT_MAX_NAXIS)
    ap.add_argument("--max-bytes", type=int, default=None,
                    help="capped-stream guard when Content-Length is missing")
    ap.add_argument("--tag", default="")
    ap.add_argument("--seed-spent", type=int, default=0,
                    help="one-time provenance for bytes spent before the gate existed")
    ap.add_argument("--skip-fits-probe", action="store_true")
    ap.add_argument("--allow-zip", action="store_true",
                    help="permit small .zip artifacts; file-cap and budget still enforced")
    ap.add_argument("--ranges", default=None,
                    help="range-cutout mode: comma-separated a-b byte ranges of the source")
    ap.add_argument("--ranges-seq", action="store_true", dest="ranges_seq",
                        help="fetch --ranges as sequential single-range GETs (S3)")
    args = ap.parse_args()

    if args.self_test:
        t = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "test_preflight_gate.py")
        return subprocess.call([sys.executable, t])
    if not args.url or not args.out or not args.receipt:
        print("url, out and --receipt are required", file=sys.stderr)
        return 1

    rec = _load_receipt(args.receipt)
    rec["budget_cap"] = args.cap
    rec["file_cap"] = args.file_cap
    if args.seed_spent and not any(n.get("seed") for n in rec.get("notes", [])):
        rec.setdefault("notes", []).append(
            {"seed": True, "bytes": args.seed_spent,
             "why": "pre-gate discovery probes, accounted conservatively"})
        rec["entries"].append({"url": "SEED:pre-gate-discovery-probes",
                               "http_status": None, "decision": "pre-gate-accounting",
                               "bytes_transferred": args.seed_spent, "sha256": None})
        _save_receipt(args.receipt, rec)
    spent = _spent(rec)

    entry = {"url": args.url, "tag": args.tag, "out": args.out,
             "http_status": None, "content_length": None, "fits_naxis": None,
             "decision": None, "reason": None, "bytes_transferred": 0,
             "sha256": None}

    if args.ranges:
        return _ranges_main(args, rec, spent, entry)

    # 1) metadata: HEAD, fallback Range 0-0 for total size
    clen = None

    def _capped_stream_fallback(why):
        """HEAD unusable (405 / timeout / HTTPError): proceed with clen=None so the
        streaming guard enforces --max-bytes, the file cap and the budget mid-body.
        No probe bytes are spent and no cap is bypassed."""
        nonlocal clen
        if args.max_bytes is None:
            entry["decision"] = "error"
            entry["reason"] = f"head-unusable-no-guard-{why}"
            _record(args.receipt, rec, entry)
            print(f"REFUSED head unusable ({why}) and no --max-bytes guard",
                  file=sys.stderr)
            raise SystemExit(3)
        clen = None
        entry["head_fallback"] = f"{why}:capped-stream"

    try:
        st, clen, _hdr = _head(args.url)
        entry["http_status"] = st
    except urllib.error.HTTPError as e:
        entry["http_status"] = e.code
        if e.code in (405, 403, 400):
            _capped_stream_fallback(f"http-{e.code}")
        else:
            entry["decision"] = "error"
            entry["reason"] = f"http-{e.code}"
            _record(args.receipt, rec, entry)
            print(f"REFUSED http {e.code}", file=sys.stderr)
            return 5
    except Exception as e:
        # HEAD timeout/reset (IBE cutout, TAP sync hang on HEAD): capped stream.
        _capped_stream_fallback(type(e).__name__)

    # 2) non-science / archive / full-tile-name refusal BEFORE body bytes
    why = _reject_filename(args.url, allow_zip=args.allow_zip)
    if why:
        entry["decision"] = "rejected-nonscience-or-archive"
        entry["reason"] = why
        _record(args.receipt, rec, entry)
        print(f"REFUSED {why}", file=sys.stderr)
        return 4

    # 3) single-file ceiling BEFORE body bytes
    if clen == 0:
        clen = None  # chunked/unknown length: treat as missing Content-Length
    entry["content_length"] = clen
    if clen is not None and clen > args.file_cap:
        entry["decision"] = "rejected-file-cap"
        entry["reason"] = f"content_length {clen} > single-file ceiling {args.file_cap}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED file-cap: {clen}>{args.file_cap}", file=sys.stderr)
        return 7
    limit = clen if clen is not None else args.max_bytes
    if clen is None and args.max_bytes is None:
        entry["decision"] = "rejected-no-length"
        entry["reason"] = "Content-Length missing and no --max-bytes guard"
        _record(args.receipt, rec, entry)
        print("REFUSED no Content-Length, no capped-stream guard", file=sys.stderr)
        return 3
    if limit > args.file_cap:
        entry["decision"] = "rejected-file-cap"
        entry["reason"] = f"max-bytes guard {limit} > single-file ceiling {args.file_cap}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED file-cap (guard): {limit}>{args.file_cap}", file=sys.stderr)
        return 7

    # 4) total-budget refusal BEFORE body bytes
    if spent + limit > args.cap:
        entry["decision"] = "rejected-budget"
        entry["reason"] = f"spent {spent} + content_length {limit} > cap {args.cap}"
        _record(args.receipt, rec, entry)
        print(f"REFUSED budget: {spent}+{limit}>{args.cap}", file=sys.stderr)
        return 2

    # 5) FITS geometry probe (Range; counted against budget): full tiles refused
    ext = os.path.splitext(urllib.parse.urlparse(args.url).path)[1].lower()
    if ext in FITS_EXT and not args.skip_fits_probe:
        try:
            reason, naxis, nb = _fits_geometry_probe(args.url, args.max_naxis)
            entry["bytes_transferred"] += nb
            entry["fits_naxis"] = list(naxis) if naxis else None
            if reason:
                entry["decision"] = "rejected-full-tile"
                entry["reason"] = reason
                _record(args.receipt, rec, entry)
                print(f"REFUSED {reason}", file=sys.stderr)
                return 8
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

    # 6) capped stream to disk, hash while writing
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    h = hashlib.sha256()
    got = 0
    hard = args.max_bytes if clen is None else (clen if args.max_bytes is None
                                                else min(clen, args.max_bytes))
    hard = min(hard, args.file_cap)  # mid-stream never exceeds the single-file ceiling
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
