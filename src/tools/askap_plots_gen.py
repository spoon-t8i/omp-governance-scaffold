#!/usr/bin/env python3
"""askap_plots_gen.py - the two ASKAP figures, drawn only from pinned receipts.

Why: the two pages carry claims a reader can check with their eyes - that the amended
absolute cut recovers the left-twisting lead that the signed cut threw away, and that the
star under the signal walks into the search circle only near the scan epoch. Numbers typed
into a figure by hand drift from the receipts the pages quote, so this generator takes
every numeral from `harness/vendor/askap_racs_low2/` (Module 3/5/6 receipts, Module 5
config) or from the catalog whose SHA-256 those receipts pin, and records the pixels it
pinned in `harness/vendor/askap_racs_low2/fig_manifest.json` - next to the receipts it is
drawn from, and excluded from the vendored tree digest because it describes served pixels,
not vendored source state.

Usage:
  python3 src/tools/askap_plots_gen.py --write [--source <audit repo>]   # re-render + pin
  python3 src/tools/askap_plots_gen.py --check                           # bytes must match

--check is two-sided: the PNGs on disk must hash to what the manifest pins (a hand-edited
or stale figure fails), and re-rendering the pinned data must reproduce those exact bytes
(a figure that no longer follows from the receipts fails). The scatter needs the catalog
CSV itself; the rows it plots are vendored as `points_snr_fvpi.csv`, whose digest is pinned
next to the catalog digest, so --check stays green with the audit repo offline and --write
refuses to draw from a catalog that is not the pinned one.

Determinism: Agg backend, fixed figsize/dpi, no Software/Creation-Time chunks,
SOURCE_DATE_EPOCH=0 - the same receipts produce byte-identical PNGs.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import pathlib
import sys

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import askap_vendor as av  # noqa: E402  (shares the vendored pin with the pages)

TOOL = "src/tools/askap_plots_gen.py"
FIG_DIR = "assets/askap"          # served path, under docs/
FIG1 = "stokesv_snr_polarization.png"
FIG2 = "wx_uma_epoch_separation.png"
EXTRACT = "fig_points.csv"        # figure input; excluded from the vendored tree digest
MANIFEST = "fig_manifest.json"
CATALOG_REL = "data/racs_low2/racs_low2_v_v01.csv"
DPI = 150
MATCH_ARCSEC = 3.0          # locked search-circle radius (radii law, quoted by both pages)
EPOCH_LO, EPOCH_HI = 2016.0, 2024.0
COLS = ("source_id", "peak_flux_v", "noise_v", "peak_flux")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def png_size(data: bytes):
    """[width, height] in pixels, read straight out of the PNG header."""
    return [int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")]


def roots(args):
    root = pathlib.Path(args.root or pathlib.Path(__file__).resolve().parents[2])
    vend = root / av.VEND_REL
    return root, vend, root / "docs" / FIG_DIR


def pinned_catalog_sha(vend: pathlib.Path) -> str:
    """Catalog digest as the vendored receipts pin it - never typed here."""
    for line in (vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, _, path = line.partition("  ")
        if path.strip().lstrip("*") == CATALOG_REL:
            return digest.strip()
    raise SystemExit(f"PIN-STALE: {CATALOG_REL} is not pinned in {vend / 'run/preflight/SHA256SUMS'}")


def receipt_inputs(vend: pathlib.Path) -> dict:
    """Every graded numeral the figures draw, lifted out of the pinned receipts."""
    m6 = json.loads((vend / "run/module6/final_review_packet.json").read_text(encoding="utf-8"))["headline"]
    m3 = m6["module3"]
    m5 = json.loads((vend / "run/module5/pm_receipt.json").read_text(encoding="utf-8"))["headline"]
    bm = m5["best_match"]
    cfg = json.loads((vend / "run/module5/pm_config.json").read_text(encoding="utf-8"))
    doc = cfg["epoch"]["documented_survey_epoch"]
    return {"signed_p95": m3["snr_signed_p95_train_retired"],
            "abs_p95": m3["snr_abs_p95_train_locked"],
            "lead_snr": m3["lead_snr_V"], "lead_fvpi": m3["lead_abs_fvpi_pct"],
            "lead_tile": m3["lead_tile"],
            "gaia": bm["source_id"],
            "star": bm, "radio": m5["position"],
            "sep_static": bm["sep_static_arcsec"], "sep_prop": bm["sep_prop_arcsec"],
            "t_scan": bm["t_racs_jy"], "bracket": bm["sep_prop_bracket_arcsec"],
            "mid_jy": doc["midpoint_jy"], "end_jy": doc["end_jy"]}


def build_points(catalog: pathlib.Path, want_sha: str) -> bytes:
    """(source_id, snr_V, |V|/I %) for every catalog row, from the pinned CSV."""
    if sha(catalog.read_bytes()) != want_sha:
        raise SystemExit(f"CAT-SHA-DRIFT: {catalog} is not the pinned catalog ({want_sha[:12]})")
    out = ["source_id,snr_V,fvpi_pct"]
    with catalog.open(encoding="utf-8") as fh:
        rdr = csv.DictReader(fh)
        missing = [c for c in COLS if c not in (rdr.fieldnames or [])]
        if missing:
            raise SystemExit(f"CAT-COLUMNS: {catalog} lacks {', '.join(missing)}")
        for row in rdr:
            pv, nv, i = (float(row[c]) for c in COLS[1:])
            if nv <= 0 or i == 0:
                raise SystemExit(f"ROW-UNPLOTABLE: {row['source_id']} has non-positive noise or I")
            out.append(f"{row['source_id']},{pv / nv:.6f},{100.0 * abs(pv) / i:.6f}")
    return ("\n".join(out) + "\n").encode("utf-8")


def points_from(raw: bytes):
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    return [(float(r["snr_V"]), float(r["fvpi_pct"])) for r in rows]


def load_points(indir: pathlib.Path, want_sha: str):
    raw = (indir / EXTRACT).read_bytes()
    if sha(raw) != want_sha:
        raise SystemExit(f"EXTRACT-DRIFT: {indir / EXTRACT} does not hash to the pinned digest")
    return points_from(raw), raw


def separation(inp: dict, t_jy):
    """Angular separation (arcsec) from the star's position at epoch t to the radio
    position, under the audit's own law: the catalog carries mu_alpha*cos(dec), so the
    propagation divides that factor back out of RA, leaves Dec unscaled, and measures a
    great-circle distance - the flat-sky hypotenuse is the error the audit refuses."""
    s, ra_r, dec_r = inp["star"], inp["radio"][0], inp["radio"][1]
    dt = t_jy - s["ref_epoch"]
    cd = math.cos(math.radians(s["dec"]))
    ra = s["ra"] + (s["pmra"] * dt) / (3_600_000.0 * cd)
    dec = s["dec"] + (s["pmdec"] * dt) / 3_600_000.0
    r1, d1, r2, d2 = (math.radians(x) for x in (ra, dec, ra_r, dec_r))
    h = math.sin((d2 - d1) / 2.0) ** 2 + math.cos(d1) * math.cos(d2) * math.sin((r2 - r1) / 2.0) ** 2
    return 2.0 * math.asin(min(1.0, math.sqrt(h))) * math.degrees(1.0) * 3600.0


def check_curve(inp: dict) -> float:
    """Recompute the receipt's published separations; worst |difference|, which must be 0."""
    pts = [(inp["star"]["ref_epoch"], inp["sep_static"]), (inp["t_scan"], inp["sep_prop"])]
    pts += [(float(k), v) for k, v in inp["bracket"].items()]
    return max(abs(separation(inp, t) - sep) for t, sep in pts)


def _canvas():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def render_scatter(points, inp) -> bytes:
    plt = _canvas()
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    ax.grid(True, alpha=0.3)
    ax.scatter(xs, ys, s=16, c="#1f4e79", alpha=0.6, linewidths=0,
               label=f"catalog rows ({len(points)})", zorder=2)
    ax.axvline(inp["signed_p95"], color="#c1121f", linestyle="--", linewidth=1.4,
               label=f"initial signed cut +{inp['signed_p95']:.3f} (retired)")
    ax.axvline(inp["abs_p95"], color="#1b7f3a", linestyle="--", linewidth=1.4,
               label=f"amended absolute cut +/-{inp['abs_p95']:.3f}")
    ax.axvline(-inp["abs_p95"], color="#1b7f3a", linestyle="--", linewidth=1.4)
    ax.axvline(0.0, color="#555555", linestyle=":", linewidth=1.0)
    ax.scatter([inp["lead_snr"]], [inp["lead_fvpi"]], marker="*", s=210, c="#c1121f",
               edgecolors="black", linewidths=0.6, zorder=4,
               label=f"{inp['lead_tile']}: snr_V = {inp['lead_snr']:.2f}, |V|/I = {inp['lead_fvpi']:.2f}%")
    ax.annotate(inp["lead_tile"], (inp["lead_snr"], inp["lead_fvpi"]),
                textcoords="offset points", xytext=(14, -22), fontsize=8,
                arrowprops=dict(arrowstyle="-", linewidth=0.7, color="#333333"))
    ax.set_xlim(-120.0, 152.0)
    ax.set_ylim(0.0, 112.0)
    ax.set_xlabel("signed detection significance, snr_V = peak_flux_V / noise_V")
    ax.set_ylabel("fractional circular polarisation  |V|/I  (%)")
    ax.set_title("Stokes V detections: a signed cut discards the left-twisting lead", fontsize=10)
    ax.legend(fontsize=7.4, loc="upper left", framealpha=0.92)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, metadata={"Software": None, "Creation Time": None})
    plt.close(fig)
    return buf.getvalue()


def render_epoch(inp) -> bytes:
    plt = _canvas()
    import numpy as np
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    t = np.linspace(EPOCH_LO, EPOCH_HI, 801)
    sep = [separation(inp, x) for x in t]
    ax.grid(True, alpha=0.3)
    ax.axhspan(0.0, MATCH_ARCSEC, color="#1b7f3a", alpha=0.12,
               label=f"match zone (<= {MATCH_ARCSEC:.1f}\")")
    ax.plot(t, sep, color="#1f4e79", linewidth=1.9, zorder=3,
            label=f"Gaia DR3 {inp['gaia']} propagated separation")
    ax.axhline(MATCH_ARCSEC, color="#c1121f", linestyle="--", linewidth=1.3, zorder=3,
               label=f"locked match threshold {MATCH_ARCSEC:.1f}\"")
    marks = [(inp["star"]["ref_epoch"], inp["sep_static"], "Gaia DR3", (8, 6)),
             (inp["t_scan"], inp["sep_prop"], "ASKAP scan", (10, -14)),
             (inp["mid_jy"], inp["bracket"][f"{inp['mid_jy']:.1f}"], "survey midpoint", (-6, 10)),
             (inp["end_jy"], inp["bracket"][f"{inp['end_jy']:.1f}"], "survey end", (-44, 10))]
    for x, y, name, off in marks:
        ax.scatter([x], [y], s=34, c="#c1121f" if y <= MATCH_ARCSEC else "#1f4e79",
                   edgecolors="black", linewidths=0.5, zorder=5)
        ax.annotate(f"{name}\n({x:.4g}, {y:.2f}\")", (x, y), textcoords="offset points",
                    xytext=off, fontsize=7.2, zorder=6)
    ax.set_xlim(EPOCH_LO, EPOCH_HI)
    ax.set_ylim(0.0, 30.0)
    ax.set_xlabel("observation epoch (Julian year)")
    ax.set_ylabel("angular separation to " + inp["lead_tile"] + ' (")')
    ax.set_title("Epoch propagation moves the star into the search circle, then out", fontsize=10)
    ax.legend(fontsize=7.4, loc="upper right", framealpha=0.92)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, metadata={"Software": None, "Creation Time": None})
    plt.close(fig)
    return buf.getvalue()


def manifest_body(inp, extract: bytes, pngs) -> bytes:
    """Three copies of every figure digest: the pin, the G4 binding, and the bytes on disk.
    A served page and its manifest can only stay honest if a third reader can cross-check
    the two that were written by the same hand."""
    figs = {f"{FIG_DIR}/{n}": sha(b) for n, b in sorted(pngs.items())}
    dims = {f"{FIG_DIR}/{n}": png_size(b) for n, b in sorted(pngs.items())}
    return (json.dumps({"tool": TOOL,
                        "data_sha256": pinned_catalog_sha(inp["vend"]),
                        "points_sha256": sha(extract),
                        "rows": len(extract.decode("utf-8").splitlines()) - 1,
                        "dpi": DPI,
                        "epoch_curve_max_dev_arcsec": check_curve(inp),
                        "figures": figs,
                        "g4_binding": dict(figs),
                        "dims": dims}, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="render the pinned ASKAP figures")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="re-render both PNGs and re-pin digests")
    mode.add_argument("--check", action="store_true", help="refuse pixels the pin does not vouch for")
    ap.add_argument("--source", help="audit repo holding the catalog CSV (--write only)")
    ap.add_argument("--root", help="relocate the scaffold repo")
    a = ap.parse_args()
    root, vend, figdir = roots(a)
    inp = receipt_inputs(vend)
    inp["vend"] = vend

    if a.write:
        src = pathlib.Path(a.source) if a.source else None
        want = pinned_catalog_sha(vend)
        if src is None or not (src / CATALOG_REL).is_file():
            raise SystemExit(f"SRC-MISSING: --write needs --source <repo> holding {CATALOG_REL}")
        extract = build_points(src / CATALOG_REL, want)
        pngs = {FIG1: render_scatter(points_from(extract), inp), FIG2: render_epoch(inp)}
        figdir.mkdir(parents=True, exist_ok=True)
        (vend / EXTRACT).write_bytes(extract)
        for name, data in pngs.items():
            (figdir / name).write_bytes(data)
        body = manifest_body(inp, extract, pngs)
        (vend / MANIFEST).write_bytes(body)
        print(f"PLOT-WRITTEN rows={len(extract.decode().splitlines()) - 1} "
              f"curve_dev={check_curve(inp):.2e}\" -> {FIG_DIR}/{FIG1}, {FIG_DIR}/{FIG2}")
        return 0

    man = json.loads((vend / MANIFEST).read_text(encoding="utf-8"))
    points, extract = load_points(vend, man["points_sha256"])
    if man["data_sha256"] != pinned_catalog_sha(vend):
        print(f"PIN-STALE: manifest catalog digest {man['data_sha256'][:12]} != receipt pin")
        return 1
    dev = check_curve(inp)
    if dev > 1e-3:
        print(f"CURVE-DRIFT: propagation misses the receipt separations by {dev:.2e}\"")
        return 1
    pngs = {FIG1: render_scatter(points, inp), FIG2: render_epoch(inp)}
    bad = 0
    for name, data in pngs.items():
        disk = figdir / name
        rel = f"{FIG_DIR}/{name}"
        pinned = man["figures"][rel]
        if man["g4_binding"].get(rel) != pinned:
            print(f"FIG-BINDING {rel}: the G4 binding and the figure pin disagree")
            bad += 1
        if not disk.is_file():
            print(f"FIG-MISSING {FIG_DIR}/{name}")
            bad += 1
            continue
        if sha(disk.read_bytes()) != pinned:
            print(f"FIG-DIGEST {FIG_DIR}/{name}: on-disk bytes != manifest pin")
            bad += 1
        if disk.read_bytes() != data:
            print(f"FIG-RENDER {FIG_DIR}/{name}: pinned receipts no longer reproduce these bytes")
            bad += 1
    if bad:
        return 1
    print(f"PLOT-OK figures=2 rows={len(points)} dpi={DPI} curve_dev={dev:.2e}\" "
          f"digests={len(man['figures'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
