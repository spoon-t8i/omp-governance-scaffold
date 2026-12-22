#!/usr/bin/env python3
"""make_exoipm_figure.py - re-render the served Phase 2 figure from receipts this repo carries.

Why: docs/engineering/seti-exoipm-opendata.md and docs/plain-english/seti-exoipm-opendata.md embed
one figure. A hand-tuned PNG, or a receipt that moved under the page, desyncs the picture from the
tables printed beside it - the class this scaffold already refuses for generated numerals. So the
two Phase 2 receipts are vendored under harness/vendor/exoipm_phase2/, their digests pinned in
SHA256SUMS plus pin.json, and the rendered PNG's own digest in fig_manifest.json. Every curve is
read from those bytes at render time; no measured value is typed into this file.

Modes
  --sync-vendor --source AUDIT_REPO   scrub + vendor the two receipts, write SHA256SUMS + pin.json
  --verify-vendor [--root DIR]        sums against bytes, pin against sums, no path survived the scrub
  --sync [--root DIR]                 render the PNG into docs/assets/pilots, write fig_manifest.json
  --check [--root DIR]                refuse a served PNG that is not the bytes --sync wrote, or
                                      receipts whose drawn numbers no longer match what the picture
                                      is pinned to

--sync binds two digests in one act: the PNG's own bytes, and a fingerprint of the numbers the
drawing code reads (series pairs + exponents). --check re-reads the receipts and compares the
fingerprint, then compares the served bytes to the pin - so it catches both a receipt that moved
under the page and a PNG retouched by hand, WITHOUT rasterizing. Rasterizing in the check would tie
the gate to this machine's fonts: a re-render of these same receipts put out 4a1db736e68c earlier
today and 0f35a96aab37 now, pixels differing in 1.3% of samples, data identical. Pinning pixels
alone would call that drift; pinning the fingerprint alone could not see a hand-tuned PNG.

--root DIR relocates BOTH harness/vendor/exoipm_phase2 and docs/assets/pilots, so a gate arm grades
a perturbed copy of the tree the way the other figure arms do. The live audit repo is read by
--sync-vendor only: the gate and its rows run on this repo alone.

Exit 0 current, 1 FIG-STALE-DATA / FIG-STALE-PIXELS / SUMS-STALE / PIN-STALE / HOME-LEAK, 2 usage
or NOSRC.
"""
import argparse
import hashlib
import io
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import file_leaks, scrub_bytes  # the repo's one scrubber, rules in six_pilot_vendor

TOOL = "make_exoipm_figure.py"
VENDOR_REL = "harness/vendor/exoipm_phase2"
FIG_REL = "assets/pilots/fig_exoipm_gain_vs_r.png"
RECEIPTS = ("run/receipts/G6_gaussian_mf.json", "run/receipts/G7_bl_mf.json")
FDOT = 0.0
ROOT = pathlib.Path(__file__).resolve().parents[2]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_digest(entries) -> str:
    """One digest over the sorted (digest, rel) pairs: a whole-vendor pin no arm can swap filewise."""
    h = hashlib.sha256()
    for rel in sorted(entries):
        h.update(f"{entries[rel]}  {rel}\n".encode())
    return h.hexdigest()


def roots(args):
    base = pathlib.Path(args.root) if args.root else ROOT
    vend = base / VENDOR_REL
    return vend, base / "docs" / FIG_REL, vend / "fig_manifest.json"


def load(vend):
    out = {}
    for rel in RECEIPTS:
        p = vend / rel
        if not p.is_file():
            print(f"NOSRC: {p}")
            return None
        out[rel] = json.loads(p.read_text(encoding="utf-8"))
    return out


def gains(node):
    return sorted((float(r["r"]), float(r["gain"])) for r in node["rows"] if r["fdot_ch_per_samp"] == FDOT)


def short(key):
    hit = re.search(r"(\d{5}_\d{5})", key)
    return f"GUPPI ON {hit.group(1)}" if hit else pathlib.PurePosixPath(key).name


def fingerprint(vend):
    """The numbers the drawing code reads, canonicalised: what the picture asserts, not its pixels."""
    d = load(vend)
    if d is None:
        return None
    g6, g7 = d[RECEIPTS[0]], d[RECEIPTS[1]]
    drawn = {
        "control_exponent": float(g6["gain_exponent_r3_r30"]),
        "control_rows": gains(g6),
        "fdot_ch_per_samp": FDOT,
        "per_file": [[short(k), gains(v), float(v["gain_exponent_r3_r30"])]
                     for k, v in sorted(g7["per_file"].items())],
    }
    return sha(json.dumps(drawn, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def render(vend):
    d = load(vend)
    if d is None:
        return None
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    g6, g7 = d[RECEIPTS[0]], d[RECEIPTS[1]]
    gauss = gains(g6)
    gmap = dict(gauss)
    real = [(short(k), gains(v), float(v["gain_exponent_r3_r30"])) for k, v in sorted(g7["per_file"].items())]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.0))
    wide = [(r, y) for r, y in gauss if r >= 1]
    ax1.loglog([p[0] for p in wide], [p[1] for p in wide], "o-", color="#1f77b4", markersize=4, linewidth=1.3,
               label=f"white Gaussian control, exponent {float(g6['gain_exponent_r3_r30']):.3f}")
    for label, rows, exp in real:
        pts = [(r, y) for r, y in rows if r >= 1]
        ax1.loglog([p[0] for p in pts], [p[1] for p in pts], "s-", color="#d62728" if "15" in label else "#8c564b", markersize=4, linewidth=1.3,
                   label=f"{label}, exponent {exp:.3f}")
    rs = [p[0] for p in wide]
    ax1.loglog(rs, [math.sqrt(r + 1.0) for r in rs], "k--", linewidth=1.0,
               label="printed asymptote sqrt(r+1)")
    ax1.set_xticks([1, 3, 10, 30, 100])
    ax1.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax1.set_xlabel("r = dnu_sb / dnu_chan (channels)")
    ax1.set_ylabel("recovery gain (x stationary template)")
    ax1.set_title("A  gain against broadening", fontsize=10, loc="left")
    ax1.legend(fontsize=7, loc="upper left", frameon=True, framealpha=0.85, edgecolor="none")

    for label, rows, _ in real:
        color = "#d62728" if "15" in label else "#8c564b"
        ax2.plot([r for r, _ in rows], [y / gmap[r] for r, y in rows], "s-", color=color, markersize=4, linewidth=1.3, label=label.replace("GUPPI ON ", "file "))
    ax2.axhline(1.0, color="k", linewidth=1.0, linestyle=":")
    ax2.set_xlabel("r = dnu_sb / dnu_chan (channels)")
    ax2.set_ylabel("real-sky gain / Gaussian gain")
    ax2.set_title("B  the real sky loses at r <= 1 and by r = 30", fontsize=10, loc="left")
    ax2.legend(fontsize=7, loc="upper right", frameon=False)
    ax2.annotate("width-aware bank loses to a narrow\ntemplate below r ~ 2", xy=(1.5, 0.62),
                 xytext=(24.0, 0.80), fontsize=7, ha="left",
                 arrowprops=dict(arrowstyle="->", linewidth=0.8))
    fig.text(0.01, 0.015, "receipts: run/receipts/G6_gaussian_mf.json, G7_bl_mf.json; "
                          "rows at fdot_ch_per_samp = 0 (stationary templates)", fontsize=6)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, metadata={"Software": TOOL})
    plt.close(fig)
    return buf.getvalue()


def sync_vendor(source, vend):
    src = pathlib.Path(source)
    entries = {}
    for rel in RECEIPTS:
        p = src / rel
        if not p.is_file():
            print(f"NOSRC: {p}")
            return 2
        data, changed = scrub_bytes(p.read_bytes())
        try:
            json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            print(f"SCRUB-BROKE-JSON: {rel}: {exc}")
            return 2
        dest = vend / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        if file_leaks(dest):
            print(f"HOME-LEAK: {rel} still carries a machine-local path after the scrub")
            return 1
        entries[rel] = sha(data)
        print(f"VENDOR-{'SCRUBBED' if changed else 'COPY'} {rel} {changed} line(s) changed")
    (vend / "SHA256SUMS").write_text("".join(f"{entries[r]}  {r}\n" for r in sorted(entries)), encoding="utf-8")
    (vend / "pin.json").write_text(json.dumps({"files": entries, "tool": TOOL,
                                               "tree_digest": tree_digest(entries)}, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
    print(f"SYNC-VENDOR-OK {len(entries)} receipts pinned under {VENDOR_REL}")
    return 0


def verify_vendor(vend):
    sums_p, pin_p = vend / "SHA256SUMS", vend / "pin.json"
    for p in (sums_p, pin_p):
        if not p.is_file():
            print(f"NOSRC: {p}")
            return 2
    sums = {}
    for ln in sums_p.read_text(encoding="utf-8").splitlines():
        digest, sep, rel = ln.partition("  ")
        if sep:
            sums[rel] = digest
    on_disk = {}
    for rel in RECEIPTS:
        p = vend / rel
        if not p.is_file():
            print(f"NOSRC: {p}")
            return 2
        on_disk[rel] = sha(p.read_bytes())
        if file_leaks(p):
            print(f"HOME-LEAK: {rel}")
            return 1
    drift = [r for r in RECEIPTS if r in sums and sums[r] != on_disk[r]]
    untracked = sorted(set(on_disk) - set(sums))
    stale_entries = sorted(set(sums) - set(on_disk))
    if drift or untracked or stale_entries:
        print("SUMS-STALE " + ",".join(drift + untracked + stale_entries))
        return 1
    pin = json.loads(pin_p.read_text(encoding="utf-8"))
    if pin.get("files") != on_disk or pin.get("tree_digest") != tree_digest(on_disk):
        print("PIN-STALE pin.json no longer vouches for the receipts it names")
        return 1
    print(f"VERIFY-OK {len(on_disk)} vendored receipts match SHA256SUMS and pin.json")
    return 0


def sync(vend, fig, manifest):
    data = render(vend)
    fp = fingerprint(vend)
    if data is None or fp is None:
        return 2
    import matplotlib
    fig.parent.mkdir(parents=True, exist_ok=True)
    fig.write_bytes(data)
    manifest.write_text(json.dumps({"data_sha256": fp, "files": {FIG_REL: sha(data)},
                                    "renderer": f"matplotlib {matplotlib.__version__}", "tool": TOOL},
                                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"SYNC-OK {FIG_REL} pixels {sha(data)[:12]} data {fp[:12]}")
    return 0


def check(vend, fig, manifest):
    """Two independent refusals: the numbers the receipts draw, then the bytes being served."""
    if not manifest.is_file():
        print(f"FIG-MANIFEST-MISSING: {manifest}")
        return 1
    if not fig.is_file():
        print(f"FIG-STALE-PIXELS: {fig} absent")
        return 1
    man = json.loads(manifest.read_text(encoding="utf-8"))
    md = (man.get("files") or {}).get(FIG_REL)
    pinned_fp = man.get("data_sha256")
    if md is None or pinned_fp is None:
        print(f"PIN-STALE: {manifest} pins no {'figure digest' if md is None else 'data_sha256'}; run --sync")
        return 1
    fp = fingerprint(vend)
    if fp is None:
        return 2
    if fp != pinned_fp:
        print(f"FIG-STALE-DATA: the vendored receipts draw {fp[:12]}, the served picture is pinned to {pinned_fp[:12]}")
        return 1
    cd = sha(fig.read_bytes())
    if cd != md:
        print(f"FIG-STALE-PIXELS: served {fig} is {cd[:12]}, manifest pins {md[:12]}")
        return 1
    print(f"CHECK-OK 1 figure {FIG_REL} matches the vendored receipts ({fp[:12]})")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog=TOOL, description="vendored-source figure builder")
    m = ap.add_mutually_exclusive_group(required=True)
    m.add_argument("--sync-vendor", action="store_true", help="scrub + vendor receipts from --source, write sums + pin")
    m.add_argument("--verify-vendor", action="store_true", help="recheck vendored bytes against sums + pin")
    m.add_argument("--sync", action="store_true", help="render the PNG and pin its digest")
    m.add_argument("--check", action="store_true", help="refuse pixels or numbers the pin does not vouch for")
    ap.add_argument("--source", help="Phase 2 audit repo holding run/receipts (--sync-vendor only)")
    ap.add_argument("--root", help="relocate both the vendored receipts and docs/assets/pilots")
    a = ap.parse_args(argv)
    vend, fig, manifest = roots(a)
    if a.sync_vendor:
        if not a.source:
            ap.error("--sync-vendor needs --source")
        return sync_vendor(a.source, vend)
    if a.verify_vendor:
        return verify_vendor(vend)
    if a.sync:
        return sync(vend, fig, manifest)
    return check(vend, fig, manifest)


if __name__ == "__main__":
    sys.exit(main())
