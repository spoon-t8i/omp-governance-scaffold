#!/usr/bin/env python3
"""erm_figures.py - deterministic figures for the Earth-reference radio observability manifest.

Two figures, both 1890x825 px at 150 dpi, rendered from the vendored receipts only:

  erm_detectability_ladder.png  left: evidence-state flips per regime and distance
                                (wideband envelope vs coherent-carrier regime);
                                right: required transmitter EIRP vs distance from the
                                continuum receipt, with the inverse-square attenuation
                                factors derived from the receipt distances.
  erm_drift_recovery_ladder.png flips rescued per distance by bounded vs ideal drift
                                compensation under the locked sqrt(N_ch) convention.

Determinism: Agg backend, SOURCE_DATE_EPOCH=0 before pyplot import, fixed figure size,
and no Software/Creation-Time PNG chunks; byte-identical output across runs. Every
series is asserted non-empty so an empty render can never masquerade as a null result.

Modes:
  erm_figures.py            write figures + erm_fig_manifest.json into the vendor dir
  erm_figures.py --check    re-render in memory; fail if bytes or manifest digests differ
"""
import hashlib
import io
import json
import os
import pathlib
import sys

os.environ["SOURCE_DATE_EPOCH"] = "0"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = pathlib.Path(os.environ.get("ERM_VENDOR") or ROOT / "harness/vendor/earth-radio-manifest")
DOCS_IMG_DIR = ROOT / "docs/assets/earth-radio-manifest"
DPI = 150
FIGSIZE = (1890 / DPI, 825 / DPI)
plt.rcParams.update({
    "figure.dpi": DPI, "savefig.dpi": DPI, "savefig.facecolor": "white",
    "font.size": 12, "axes.titlesize": 13, "axes.labelsize": 11,
})


def load(name):
    return json.loads((VEND / name).read_text())


def _save(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, metadata={"Software": None, "Creation Time": None})
    plt.close(fig)
    return buf.getvalue()


def fig_detectability_ladder():
    nb1 = load("nb1_feasibility_receipt.json")
    m0 = load("m0_feasibility_receipt.json")
    a_rows, b_rows = nb1["flip_matrix"], nb1["flip_matrix_narrowband_carrier"]
    distances = sorted({r["distance_ly"] for r in b_rows})
    assert len(distances) >= 3, distances

    def cnt(rows, dist, key):
        return sum(1 for r in rows if r["distance_ly"] == dist and r[key])

    a_det = [cnt(a_rows, d, "detectable_flip") + cnt(a_rows, d, "above_threshold_flip") for d in distances]
    b_det = [cnt(b_rows, d, "detectable_flip") for d in distances]
    b_above = [cnt(b_rows, d, "above_threshold_flip") for d in distances]
    assert sum(b_det) > 0 and len(b_det) == len(distances)
    a_gain = sum(1 for r in a_rows if r["coverage_gain"])
    assert a_gain > 0

    head = sorted(m0["headline"], key=lambda r: r["distance_ly"])
    hd = [r["distance_ly"] for r in head]
    eirp = [r["required_eirp_w_duty_1_288mhz"] for r in head]
    assert all(v > 0 for v in eirp)
    floor0 = eirp.index(min(eirp))
    atten = [v / eirp[floor0] for v in eirp]
    assert all(ab >= 1.0 for ab in atten)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=FIGSIZE)
    xs = range(len(distances))
    w = 0.26
    ax1.bar([x - w for x in xs], a_det, w, label="wideband envelope flips")
    ax1.bar(list(xs), b_det, w, label="carrier regime flips")
    ax1.bar([x + w for x in xs], b_above, w, label="carrier above threshold")
    ax1.set_xticks(list(xs))
    ax1.set_xticklabels([f"{d:g} ly" for d in distances])
    ax1.set_ylabel("cells flipping to detectable")
    ax1.set_title(f"coherent carrier vs wideband envelope\n({a_gain} wideband cells gain coverage, none cross floor)")
    ax1.legend(fontsize=9)
    ax1.set_ylim(0, max(b_det) + 2)

    ax2.plot(hd, eirp, "o-", color="#1f77b4")
    for d, e, a in zip(hd, eirp, atten):
        ax2.annotate(f"x{a:g}", (d, e), textcoords="offset points", xytext=(8, 6), fontsize=10)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("distance (ly)")
    ax2.set_ylabel("required EIRP at 288 MHz (W, duty 1)")
    ax2.set_title("what it would take to beat the continuum floor\n(flux falls with d squared; factors derived, not typed)")
    fig.tight_layout()
    return _save(fig)


def fig_drift_recovery_ladder():
    nb2 = load("nb2_drift_recovery_receipt.json")
    rows = nb2["recovery_matrix"]
    distances = sorted({r["distance_ly"] for r in rows})
    assert len(distances) >= 2

    def cnt(dist, key):
        return sum(1 for r in rows if r["distance_ly"] == dist and r[key])

    b300 = [cnt(d, "flip_bounded_300") for d in distances]
    b60 = [cnt(d, "flip_bounded_60") for d in distances]
    i300 = [cnt(d, "flip_ideal_300") for d in distances]
    i60 = [cnt(d, "flip_ideal_60") for d in distances]
    assert len(b300) == len(distances) and sum(i300) + sum(i60) + sum(b300) + sum(b60) > 0

    fig, ax = plt.subplots(figsize=FIGSIZE)
    xs = range(len(distances))
    w = 0.2
    ax.bar([x - 1.5 * w for x in xs], b60, w, label="bounded, 60 s")
    ax.bar([x - 0.5 * w for x in xs], b300, w, label="bounded, 300 s")
    ax.bar([x + 0.5 * w for x in xs], i60, w, label="ideal, 60 s")
    ax.bar([x + 1.5 * w for x in xs], i300, w, label="ideal, 300 s")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([f"{d:g} ly" for d in distances])
    ax.set_ylabel("cell flips to detectable-if-illuminated")
    ax.set_title("drift compensation rescues cells only where flux already survives\n"
                 "(bounded search pays the nu-dot=0 scallop bound; ideal is a ceiling, not a plan)")
    ax.legend(fontsize=9)
    ax.set_ylim(0, max(i300 + i60 + b300 + b60) + 2)
    fig.tight_layout()
    return _save(fig)


def render():
    return {
        "erm_detectability_ladder.png": fig_detectability_ladder(),
        "erm_drift_recovery_ladder.png": fig_drift_recovery_ladder(),
    }


def main():
    check = "--check" in sys.argv
    figs = render()
    manifest_path = VEND / "erm_fig_manifest.json"
    entries = []
    for name, blob in sorted(figs.items()):
        assert len(blob) > 1000, name
        entries.append({"name": name, "sha256": hashlib.sha256(blob).hexdigest(),
                        "bytes": len(blob), "dpi": DPI,
                        "width_px": round(FIGSIZE[0] * DPI), "height_px": round(FIGSIZE[1] * DPI)})
    manifest = json.dumps({"artifact": "ERM-FIGURES", "figures": entries}, indent=2) + "\n"
    if check:
        ok = manifest_path.exists() and manifest_path.read_text() == manifest
        for entry in entries:
            out = DOCS_IMG_DIR / entry["name"]
            if not out.exists() or hashlib.sha256(out.read_bytes()).hexdigest() != entry["sha256"]:
                ok = False
        print(json.dumps({"mode": "check", "ok": ok, "figures": [e["name"] for e in entries]}))
        return 0 if ok else 1
    DOCS_IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, blob in figs.items():
        (DOCS_IMG_DIR / name).write_bytes(blob)
    manifest_path.write_text(manifest)
    print(json.dumps({"mode": "write", "figures": [e["name"] for e in entries],
                      "sha": [e["sha256"][:12] for e in entries]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
