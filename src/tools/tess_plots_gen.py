#!/usr/bin/env python3
"""tess_plots_gen.py - the two TESS x Gaia DR4 figures, drawn only from vendored bytes.

Usage
  python3 src/tools/tess_plots_gen.py --write                    # re-render + pin digests
  python3 src/tools/tess_plots_gen.py --check                    # served pixels must be pinned

--check is three-sided: the vendored receipts must hash to their pin, the served PNGs must
hash to what fig_manifest.json pins, and re-rendering the vendored points must reproduce
those same bytes. A hand-edited PNG, a stale digest and a mutated generator all fail here.

Determinism: Agg backend, fixed figsize/dpi, no Software/Creation-Time PNG chunks,
SOURCE_DATE_EPOCH=0, and one figure per pinned digest.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import pathlib
import sys

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tess_vendor as tv

DPI = 150
FIG_DIR = "assets/tess"
FIG1 = "dilution_and_nss_separation.png"
FIG2 = "audit_pc_tiering_and_fpr_drift.png"
FIGS = (FIG1, FIG2)
TOOL = "src/tools/tess_plots_gen.py"
INK = "#1a2233"
GRID = "#c9d0dc"
SERIES = {"CP": "#1f6f8b", "FP": "#b5462f", "audit_pc": "#5b5f97"}
TIER_COL = {"TIER-1-MULTI-SIGNAL": "#b5462f", "TIER-2-SINGLE-SIGNAL": "#1f6f8b",
            "TIER-3-LOW-RISK": "#7a8699", "INCOMPLETE-DATA": "#c08a2e"}


def points_load(vend: pathlib.Path) -> list:
    with (vend / tv.POINTS_REL).open(newline="", encoding="utf-8") as f:
        return [{**row, "value": float(row["value"]), "n_rows": int(row["n_rows"])}
                for row in csv.DictReader(f)]


def pick(rows: list, figure: str) -> list:
    return [r for r in rows if r["figure"] == figure]


def style(ax, title, ylabel=None):
    ax.set_title(title, fontsize=10.5, color=INK, pad=7)
    ax.tick_params(labelsize=8.5, colors=INK)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9, color=INK)


def save(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, metadata={"Software": None, "Creation Time": None})
    plt.close(fig)
    return buf.getvalue()


def draw_dilution_and_nss(rows: list) -> bytes:
    """Left: median proxy dilution by search radius. Right: Gaia DR4 nss_* hit rate by class."""
    rad = [21.0, 31.5, 42.0]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 4.4))
    w = 0.26
    for i, (name, _disp, _splits) in enumerate(tv.POOLS):
        xs = [j + (i - 1) * w for j in range(len(rad))]
        vals = [next(r["value"] for r in pick(rows, "dilution")
                     if r["series"] == name and float(r["radius_arcsec"]) == a) for a in rad]
        ax1.bar(xs, vals, width=w, color=SERIES[name], label=name, edgecolor="none")
        for x, v in zip(xs, vals):
            ax1.text(x, v * 1.35, f"{v:.4f}", ha=("right", "center", "left")[i], fontsize=6.0, color=INK)
    ax1.set_yscale("log")
    ax1.set_ylim(5e-4, 1.7)
    ratio_lab = []
    for a in rad:
        cp = next(r["value"] for r in pick(rows, "dilution") if r["series"] == "CP" and float(r["radius_arcsec"]) == a)
        fp = next(r["value"] for r in pick(rows, "dilution") if r["series"] == "FP" and float(r["radius_arcsec"]) == a)
        pc = next(r["value"] for r in pick(rows, "dilution") if r["series"] == "audit_pc" and float(r["radius_arcsec"]) == a)
        ratio_lab.append(f'{a}"\n{fp / cp:.1f}x / {pc / cp:.1f}x')
    ax1.set_xticks(range(len(rad)))
    ax1.set_xticklabels(ratio_lab, fontsize=8.2)
    ax1.set_xlabel("Gaia search radius; FP/CP and audit_pc/CP median ratio below",
                   fontsize=8.6, color=INK)
    style(ax1, "Median proxy dilution D inside the TESS pixel", "D = neighbour flux / target flux")
    ax1.legend(fontsize=7.2, frameon=False, loc="upper left", handlelength=1.2)

    order = ["CP", "FP", "audit_pc"]
    rates = [next(r["value"] for r in pick(rows, "nss") if r["series"] == s and r["statistic"] == "hit_rate") for s in order]
    hits = [next(r["value"] for r in pick(rows, "nss") if r["series"] == s and r["statistic"] == "n_nss_hit") for s in order]
    tot = [next(r["n_rows"] for r in pick(rows, "nss") if r["series"] == s and r["statistic"] == "hit_rate") for s in order]
    bars = ax2.bar(range(3), [100 * r for r in rates], width=0.55,
                   color=[SERIES[s] for s in order], edgecolor="none")
    for b, r, h, n in zip(bars, rates, hits, tot):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.1,
                 f"{100 * r:.1f}%\n{int(h)} of {int(n)}", ha="center", fontsize=7.6, color=INK)
    ax2.set_ylim(0, 62)
    ax2.set_xticks(range(3))
    ax2.set_xticklabels(["CP\nconfirmed planet", "FP\nfalse positive", "audit_pc\ncandidate"], fontsize=8.5)
    ax2.set_xlabel("M1 disposition (transferred radio leg)", fontsize=9, color=INK)
    style(ax2, "Gaia DR4 nss_* binary-orbit match rate", "share of rows with a NSS match (%)")
    fig.tight_layout(pad=1.1)
    return save(fig)


def draw_tiering_and_fpr(rows: list) -> bytes:
    """Left: audit_pc follow-up tiering. Right: TIER-1 CP flag-rate generalization vs ceiling."""
    tiers = pick(rows, "tier")
    flags = {r["series"]: r["value"] for r in pick(rows, "tier_flag")}
    order = sorted((t["series"] for t in tiers), key=lambda k: (not k.startswith("TIER"), k))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 4.4))
    vals = [next(t["value"] for t in tiers if t["series"] == s) for s in order]
    ypos = list(range(len(order)))[::-1]
    ax1.barh(ypos, vals, height=0.6,
             color=[TIER_COL[s] for s in order], edgecolor="none")
    for y, v in zip(ypos, vals):
        ax1.text(v + 45, y, f"{int(v):,}", va="center", fontsize=8.2, color=INK)
    ax1.set_yticks(range(len(order)))
    ax1.set_yticklabels([s.replace("-", " ").title() for s in reversed(order)], fontsize=8.2)
    ax1.set_ylim(-0.72, len(order) - 0.42)
    ax1.set_xlim(0, 2900)
    ax1.set_xlabel(f"audit_pc rows ({int(tiers[0]['n_rows']):,} total)", fontsize=9, color=INK)
    ax1.grid(axis="x", color=GRID, linewidth=0.6, alpha=0.7)
    ax1.set_axisbelow(True)
    ax1.tick_params(labelsize=8.5, colors=INK)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax1.spines[spine].set_color(GRID)
    ax1.set_title("Follow-up priority tiering of the candidate set", fontsize=9.8, color=INK, pad=7)
    ax1.text(1060, 0.62,
             f"of {int(vals[order.index('TIER-1-MULTI-SIGNAL')]):,} TIER-1 rows\n"
             f"{int(flags['FLAG-STABLE']):,} carry a stable FLAG comment\n"
             f"{int(flags['UNANNOTATED-PRIORITY']):,} carry no comment at all",
             fontsize=7.6, color=INK, va="top",
             bbox=dict(boxstyle="round,pad=0.4", facecolor="none", edgecolor=GRID))

    fpr = {r["series"]: r["value"] for r in pick(rows, "fpr")}
    names = ["cal_val", "cal_test"]
    bars = ax2.bar(range(2), [100 * fpr[n] for n in names], width=0.5,
                   color=["#1f6f8b", "#b5462f"], edgecolor="none")
    for b, n in zip(bars, names):
        rows_n = next(r["n_rows"] for r in pick(rows, "fpr") if r["series"] == n)
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() / 2 - 0.42,
                 f"{100 * fpr[n]:.2f}%\n{rows_n} CP rows", ha="center", va="center",
                 fontsize=7.8, color="white")
    ax2.axhline(100 * fpr["CEILING"], color=INK, linestyle="--", linewidth=1.1)
    ax2.text(1.44, 100 * fpr["CEILING"] + 0.45,
             f"locked z=3 ceiling {100 * fpr['CEILING']:.2f}%", ha="right", fontsize=7.4, color=INK)
    ax2.annotate("", xy=(1, 100 * fpr["cal_test"] + 0.35), xytext=(0, 100 * fpr["cal_val"] + 0.35),
                 arrowprops=dict(arrowstyle="->", color=INK, linewidth=0.9))
    ax2.text(-0.42, 11.2,
             f"{fpr['cal_test'] / fpr['cal_val']:.2f}x drift, still inside the\nceiling "
             f"({100 * fpr['cal_test']:.2f}% used of the {100 * fpr['CEILING']:.2f}% budget)",
             ha="left", va="center", fontsize=7.4, color=INK)
    ax2.set_ylim(0, 12.9)
    ax2.set_xticks(range(2))
    ax2.set_xticklabels(["calibration split\n(cal_val)", "held-out split\n(cal_test)"], fontsize=8.5)
    style(ax2, "TIER-1 CP flag rate, out of sample", "CP flag rate (%)")
    fig.tight_layout(pad=1.1)
    return save(fig)


def render() -> dict:
    return {f"{FIG_DIR}/{FIG1}": draw_dilution_and_nss(_ROWS),
            f"{FIG_DIR}/{FIG2}": draw_tiering_and_fpr(_ROWS)}


def dims(png: bytes) -> list:
    return [int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")]


def manifest(root: pathlib.Path, pngs: dict) -> dict:
    vend = tv.vend_of(root)
    pkt = tv.jload(vend / tv.PACKET_REL)
    return {"data_sha256": tv.sha256_file(vend / tv.PACKET_REL),
            "points_sha256": tv.sha256_file(vend / tv.POINTS_REL),
            "figures": {rel: hashlib.sha256(b).hexdigest() for rel, b in sorted(pngs.items())},
            "dims": {rel: dims(b) for rel, b in sorted(pngs.items())},
            "g4_binding": {rel: hashlib.sha256(b).hexdigest() for rel, b in sorted(pngs.items())},
            "dpi": DPI, "figsize": [7.6, 4.4],
            "source_head": tv.jload(vend / tv.PIN_REL)["source_head"],
            "packet_artifact": pkt["artifact"],
            "tool": TOOL}


def manifest_path(root: pathlib.Path) -> pathlib.Path:
    return tv.vend_of(root) / "fig_manifest.json"


def check(root: pathlib.Path) -> int:
    tv.verify(root)
    man = json.loads(manifest_path(root).read_text(encoding="utf-8"))
    fails = []
    pngs = render()
    for rel, want in sorted(man["figures"].items()):
        f = root / "docs" / rel
        if not f.is_file():
            fails.append(f"FIGURE-MISSING {rel}")
            continue
        served = f.read_bytes()
        if hashlib.sha256(served).hexdigest() != want:
            fails.append(f"FIGURE-DIGEST {rel}: served bytes != manifest pin")
        if hashlib.sha256(pngs[rel]).hexdigest() != want:
            fails.append(f"PLOT-DRIFT {rel}: re-render != pin (stale figure or mutated generator)")
        if man["dims"][rel] != dims(served):
            fails.append(f"PLOT-DIMS {rel}: served {dims(served)} != pinned {man['dims'][rel]}")
    if man["points_sha256"] != tv.sha256_file(tv.vend_of(root) / tv.POINTS_REL):
        fails.append("PLOT-POINTS fig_points.csv drifted from the manifest")
    if fails:
        for line in fails:
            print(line)
        return 1
    print(f"PLOT-OK figures={len(pngs)} dpi={DPI} points_sha={man['points_sha256'][:12]} "
          f"source_head={man['source_head']}")
    return 0


def write(root: pathlib.Path) -> int:
    tv.verify(root)
    pngs = render()
    for rel, data in pngs.items():
        out = root / "docs" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    man = manifest(root, pngs)
    manifest_path(root).write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for rel, data in sorted(pngs.items()):
        print(f"PLOT-WROTE {rel} {len(data)} bytes sha={man['figures'][rel][:12]} dims={man['dims'][rel]}")
    return 0


_ROWS = None


def main() -> int:
    global _ROWS
    ap = argparse.ArgumentParser(description="render the TESS x Gaia DR4 figures from vendored bytes")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="re-render both PNGs and re-pin digests")
    mode.add_argument("--check", action="store_true", help="refuse pixels the pin does not vouch for")
    ap.add_argument("--root", default=".", help="scaffold repo root (default: cwd)")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    _ROWS = points_load(tv.vend_of(root))
    return write(root) if a.write else check(root)


if __name__ == "__main__":
    sys.exit(main())
