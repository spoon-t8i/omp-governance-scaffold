#!/usr/bin/env python3
"""synthesis_plots_gen.py - the two cross-domain transfer-synthesis figures, drawn only from vendored Module 1-3 receipts.

Why this exists: the synthesis pages compare a radio governance audit (ASKAP Stokes V) with an
optical governance audit (TESS x Gaia DR4) and quote a lot of numbers doing it. Hand-typed prose
numerals drift from receipts silently; a figure redrawn by hand drifts worse. Both PNGs here are
rendered from `harness/vendor/transfer_synthesis/{transfer_inventory,transfer_metrics,s3g_verdict}.json`
and pinned by digest, so a numeral that changes in a receipt must change in the pixels.

Usage
  python3 src/tools/synthesis_plots_gen.py --write            # re-render + pin digests
  python3 src/tools/synthesis_plots_gen.py --check            # served pixels must be pinned
  python3 src/tools/synthesis_plots_gen.py --check --docs DIR # grade a copy (mutant arms)

--check is three-sided, the way the per-project figure gates are: the receipts must still hash to
what fig_manifest.json recorded, the served PNGs must hash to what the manifest pins, and
re-rendering the receipts must reproduce those same bytes. A mutated receipt, a hand-edited PNG,
a stale digest and a mutated generator all fail here; nothing is written under --check.

Determinism: Agg backend, fixed figsize/dpi, no Software or Creation-Time PNG chunks,
SOURCE_DATE_EPOCH=0, and one figure per pinned digest.
"""
import argparse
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

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = ROOT / "harness" / "vendor" / "transfer_synthesis"
MANIFEST_NAME = "fig_manifest.json"
FIG_DIR = "assets/transfer_synthesis"
FIG1 = "transfer_taxonomy_and_matching.png"
FIG2 = "governance_cost_and_drift.png"
DPI = 150
RECEIPTS = ("transfer_inventory.json", "transfer_metrics.json", "s3g_verdict.json")

INK = "#1b1f24"
MUTED = "#5b6570"
GRID = "#d8dee4"
C_UNCH = "#2f7d5b"
C_MOD = "#3b6ea5"
C_OPT = "#c2861f"
C_CON = "#a83232"
C_RAW = "#8a4fbd"
C_MATCH = "#2b7a8c"
C_SCI = "#4a5568"
C_GOV = "#b4552b"
C_CEIL = "#a83232"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load():
    met = json.loads((VEND / "transfer_metrics.json").read_text(encoding="utf-8"))
    inv = json.loads((VEND / "transfer_inventory.json").read_text(encoding="utf-8"))
    s3g = json.loads((VEND / "s3g_verdict.json").read_text(encoding="utf-8"))
    return met, inv, s3g


def save(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, facecolor="white",
                metadata={"Software": None, "Creation Time": None})
    plt.close(fig)
    return buf.getvalue()


def fig1(met) -> bytes:
    """Left: the empirical 29-hypothesis grading. Right: the matched-vs-unmatched selection test."""
    grad = met["section_a_transfer_grading"]
    counts = grad["summary"]["classification_counts"]
    n_hyp = grad["summary"]["hypothesis_count"]
    n_down = len(grad["summary"]["downgraded"])
    hyps = grad["hypotheses"]
    contra = sorted(h["name"] for h in hyps if h["optical_label_contradiction"])
    d = met["section_d_matched_cp_fp"]
    raw, mat = d["unmatched_full_labeled"], d["matched_subset"]
    radii = sorted(k.split("_")[-1] for k in raw if k.startswith("median_dilution_"))
    lab = [r.replace("r", "").replace(".0", "") for r in radii]
    rawv = [raw[f"median_dilution_{r}"]["fp_over_cp"] for r in radii]
    matv = [mat[f"median_dilution_{r}"]["fp_over_cp"] for r in radii]
    kept = [d["survival"]["dilution_ratio_retained"][r] for r in radii]

    fig, (a0, a1) = plt.subplots(1, 2, figsize=(12.6, 5.5))
    fig.subplots_adjust(left=0.145, right=0.985, top=0.795, bottom=0.20, wspace=0.20)

    order = ["TRANSFERRED-MODIFIED", "OPTICAL-SPECIFIC", "TRANSFERRED-UNCHANGED", "CONFLICT-UNRESOLVED"]
    short = {"TRANSFERRED-MODIFIED": "TRANSFERRED\nMODIFIED",
             "OPTICAL-SPECIFIC": "OPTICAL\nSPECIFIC",
             "TRANSFERRED-UNCHANGED": "TRANSFERRED\nUNCHANGED",
             "CONFLICT-UNRESOLVED": "CONFLICT\nUNRESOLVED"}
    col = {"TRANSFERRED-MODIFIED": C_MOD, "OPTICAL-SPECIFIC": C_OPT,
           "TRANSFERRED-UNCHANGED": C_UNCH, "CONFLICT-UNRESOLVED": C_CON}
    ys = range(len(order))
    a0.barh(list(ys), [counts[k] for k in order], height=0.62,
            color=[col[k] for k in order], edgecolor="none")
    a0.set_yticks(list(ys))
    a0.set_yticklabels([short[k] for k in order], fontsize=7.8, color=INK)
    a0.invert_yaxis()
    a0.set_xlim(0, max(counts.values()) * 1.34)
    a0.set_xlabel("mechanism hypotheses", fontsize=8.8, color=INK)
    a0.tick_params(axis="x", labelsize=8, colors=MUTED)
    for k, y in zip(order, ys):
        a0.text(counts[k] + 0.35, y, f"{counts[k]}", va="center", fontsize=9.4,
                color=col[k], fontweight="bold")
    for s in ("top", "right"):
        a0.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        a0.spines[s].set_color(GRID)
    a0.set_title(f"{n_hyp}-hypothesis empirical transfer grading\n"
                 f"{n_down} of {n_hyp} Module 1 'transferred unchanged' claims downgraded on evidence",
                 fontsize=10.2, color=INK, pad=9)
    fig.text(0.015, 0.088, f"Optical-label contradictions carried unresolved ({len(contra)}):  "
             + ", ".join(contra), fontsize=6.9, color=C_CON, ha="left")
    fig.text(0.015, 0.052, "Downgrade law: VERIFIED = receipt-bound in that repo; IMPLEMENTED = src token only; "
             "UNCHANGED = VERIFIED on both legs with an identical predicate",
             fontsize=6.6, color=MUTED, ha="left")

    x = range(len(radii))
    w = 0.36
    a1.bar([i - w / 2 for i in x], rawv, width=w, color=C_RAW, edgecolor="none",
           label="unmatched (all labelled rows)")
    a1.bar([i + w / 2 for i in x], matv, width=w, color=C_MATCH, edgecolor="none",
           label=f"1:1 matched on mag and |b| ({d['matched']['n_pairs']} pairs)")
    for i, (rv, mv, k) in enumerate(zip(rawv, matv, kept)):
        a1.text(i - w / 2, rv + 0.55, f"{rv:.2f}", ha="center", fontsize=8.4, color=C_RAW,
                fontweight="bold")
        a1.text(i + w / 2, mv + 0.55, f"{mv:.2f}", ha="center", fontsize=8.4, color=C_MATCH,
                fontweight="bold")
        a1.text(i + w / 2, mv + 1.45, f"{100 * k:.1f}%\nretained", ha="center", va="bottom",
                fontsize=6.6, color=C_MATCH)
    a1.set_ylim(0, max(rawv) * 1.30)
    a1.set_xticks(list(x))
    a1.set_xticklabels([f"{t} arcsec\nsearch radius" for t in lab], fontsize=8.4, color=INK)
    a1.set_ylabel("median dilution ratio  FP / CP", fontsize=8.8, color=INK)
    a1.tick_params(axis="y", labelsize=8, colors=MUTED)
    for s in ("top", "right"):
        a1.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        a1.spines[s].set_color(GRID)
    a1.legend(fontsize=7.4, frameon=False, loc="upper right")
    a1.set_title("Matching on brightness and sky position collapses the dilution gap\n"
                 f"while the binary-flag gap survives: caliper {d['caliper_std_units']} SD, "
                 f"{d['matched']['candidate_pairs_within_caliper']} candidate pairs",
                 fontsize=10.2, color=INK, pad=9)
    sv = d["survival"]
    fig.text(0.505, 0.088, f"nss binary-match rate gap: {sv['nss_gap_percentage_points_full']:.2f} pp unmatched "
             f"-> {sv['nss_gap_percentage_points_matched']:.2f} pp matched "
             f"({100 * sv['nss_gap_retained_share']:.1f}% retained)",
             fontsize=6.9, color=C_MATCH, ha="left")
    fig.text(0.505, 0.052, f"Dilution separation is the selection artefact ({100 * min(kept):.1f}% retained at "
             f"{lab[1]} arcsec); the optical binary flag is the property that keeps working.",
             fontsize=6.6, color=MUTED, ha="left")
    return save(fig)


def fig2(met, s3g) -> bytes:
    """Left: operational cost per leg. Right: FPR drift against the locked ceiling."""
    cost = met["section_b_operational_cost"]
    legs = ["ASKAP_radio", "TESS_optical"]
    names = ["ASKAP radio\n(Stokes V)", "TESS optical\n(Gaia DR4)"]
    sci = [cost[l]["loc"]["science_loc"] for l in legs]
    gov = [cost[l]["loc"]["governance_loc"] for l in legs]
    ratio = [cost[l]["loc"]["governance_to_science_ratio"] for l in legs]
    share = [cost["comparison"][f"{'askap' if i == 0 else 'tess'}_gov_share"] for i in range(2)]

    c = met["section_c_fpr_drift"]
    order = ["cal_val", "cal_test", "cal_train"]
    rate = [c["splits"][s]["fpr"]["rate"] for s in order]
    ci = [c["splits"][s]["fpr"]["wilson95"] for s in order]
    den = [c["splits"][s]["fpr"]["denominator"] for s in order]
    flg = [c["splits"][s]["fpr"]["flagged"] for s in order]
    ceil_ = c["ceiling"]
    inside = [c["splits"][s]["fpr"]["ceiling_inside_ci"] for s in order]

    fig, (a0, a1) = plt.subplots(1, 2, figsize=(12.6, 5.5))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.795, bottom=0.20, wspace=0.24)

    x = range(len(legs))
    w = 0.36
    a0.bar([i - w / 2 for i in x], sci, width=w, color=C_SCI, edgecolor="none",
           label="science / pipeline LOC")
    a0.bar([i + w / 2 for i in x], gov, width=w, color=C_GOV, edgecolor="none",
           label="governance / gate / mutant LOC")
    for i, (s_, g_, r_, sh_) in enumerate(zip(sci, gov, ratio, share)):
        a0.text(i - w / 2, s_ + 190, f"{s_:,}", ha="center", fontsize=8.6, color=C_SCI,
                fontweight="bold")
        a0.text(i + w / 2, g_ + 190, f"{g_:,}", ha="center", fontsize=8.6, color=C_GOV,
                fontweight="bold")
        a0.text(i, max(s_, g_) * 0.52, f"{r_:.2f}x\n{sh_:.1f}% of repo", ha="center", va="center",
                fontsize=8.0, color="white", fontweight="bold")
    a0.set_ylim(0, max(gov) * 1.20)
    a0.set_xticks(list(x))
    a0.set_xticklabels(names, fontsize=8.6, color=INK)
    a0.set_ylabel("Python lines of code", fontsize=8.8, color=INK)
    a0.tick_params(axis="y", labelsize=8, colors=MUTED)
    for s in ("top", "right"):
        a0.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        a0.spines[s].set_color(GRID)
    a0.legend(fontsize=7.4, frameon=False, loc="upper left")
    a0.set_title("Governance is the majority of the codebase on both legs\n"
                 "frozen rulebook, gates, mutant arms and receipt tooling counted as governance",
                 fontsize=10.2, color=INK, pad=9)
    am = cost["ASKAP_radio"]["mutant_families_verified"]
    tm = cost["TESS_optical"]["mutant_families_verified"]
    fig.text(0.015, 0.088, f"Verified mutant families: ASKAP {am}, TESS {tm};  pinned files in the source "
             f"SHA256SUMS: ASKAP {cost['ASKAP_radio']['pinned_files_sha256sums']}, "
             f"TESS {cost['TESS_optical']['pinned_files_sha256sums']}",
             fontsize=6.9, color=MUTED, ha="left")
    fig.text(0.015, 0.052, "Wall-clock runtimes are NOT-RECORDED in either leg's ledgers, so no speed "
             "claim is made here (Module 1 UNRESOLVED item).",
             fontsize=6.6, color=MUTED, ha="left")

    err = [[r - a for r, a in zip(rate, [c0[0] for c0 in ci])],
           [b - r for r, b in zip(rate, [c1[1] for c1 in ci])]]
    cols = [C_CEIL if ins else INK for ins in inside]
    a1.errorbar(rate, range(len(order)), xerr=err, fmt="none", ecolor=MUTED, elinewidth=1.4,
                capsize=4.0, zorder=2)
    a1.scatter(rate, list(range(len(order))), color=cols, s=52, zorder=3)
    a1.axvline(ceil_, color=C_CEIL, linestyle="--", linewidth=1.3, zorder=1,
               label=f"locked ceiling {100 * ceil_:.2f}%")
    for i, (r_, d_, f_, ins) in enumerate(zip(rate, den, flg, inside)):
        a1.text(r_, i - 0.17, f"{100 * r_:.2f}%  ({f_} of {d_})", ha="center", va="bottom",
                fontsize=8.2, color=cols[i], fontweight="bold")
    a1.set_yticks(list(range(len(order))))
    a1.set_yticklabels([f"{s_}\n{'ceiling inside CI' if ins else 'ceiling outside CI'}"
                        for s_, ins in zip(order, inside)], fontsize=8.2, color=INK)
    a1.invert_yaxis()
    a1.set_xlim(0.0, max(ci[-1][1], ci[1][1]) * 1.10)
    a1.set_xlabel("false-positive rate on held-out candidates", fontsize=8.8, color=INK)
    a1.tick_params(axis="x", labelsize=8, colors=MUTED)
    a1.set_ylim(len(order) - 0.40, -0.95)
    a1.legend(fontsize=7.2, frameon=False, loc="upper right")
    for s in ("top", "right", "left"):
        a1.spines[s].set_visible(False)
    a1.spines["bottom"].set_color(GRID)
    a1.set_title(f"Headline {c['drift']['ratio_test_over_val']:.4f}x drift, read as an interval\n"
                 "the Wilson interval, not the point estimate, is what the ceiling was locked against",
                 fontsize=10.2, color=INK, pad=9)
    fig.text(0.505, 0.088, f"Two-proportion test cal_val vs cal_test: z = {c['drift']['two_proportion_z']:.4f}, "
             f"p = {c['drift']['two_proportion_p_two_sided']:.4f}; the ceiling sits inside cal_test's CI "
             f"and outside cal_val's",
             fontsize=6.9, color=C_CEIL, ha="left")
    fig.text(0.505, 0.052, f"cal_train already sits above the ceiling ({100 * rate[2]:.2f}%), so the "
             f"{c['drift']['ratio_test_over_val']:.2f}x headline is a small-denominator artefact "
             f"({flg[0]} flags on {den[0]} rows) - Module 3 guard protects {s3g['receipts_protected']} receipts.",
             fontsize=6.6, color=MUTED, ha="left")
    return save(fig)


def render() -> dict:
    met, inv, s3g = load()
    return {FIG1: fig1(met), FIG2: fig2(met, s3g)}


def manifest_payload(figs: dict) -> dict:
    man = {"artifact": "TRANSFER-SYNTHESIS-FIG-MANIFEST-M4",
           "schema_version": "1.0",
           "dpi": DPI,
           "source_artifacts": ["transfer_inventory.json", "transfer_metrics.json", "s3g_verdict.json"],
           "receipt_sha256": {r: sha((VEND / r).read_bytes()) for r in RECEIPTS},
           "figures": {},
           "detail": {}}
    for name, blob in sorted(figs.items()):
        rel = f"{FIG_DIR}/{name}"
        h = sha(blob)
        w, hh = _px(blob)
        man["figures"][rel] = h
        man["detail"][rel] = {"sha256": h, "size_bytes": len(blob),
                              "width_px": w, "height_px": hh}
    return man


def _px(blob: bytes):
    import struct
    w, hh = struct.unpack(">II", blob[16:24])
    return w, hh


def atomic_write(path: pathlib.Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def main() -> int:
    ap = argparse.ArgumentParser(description="render and pin the two transfer-synthesis figures")
    ap.add_argument("--write", action="store_true", help="render PNGs and rewrite the manifest")
    ap.add_argument("--check", action="store_true", help="fail unless served bytes match the pin")
    ap.add_argument("--docs", default=str(ROOT / "docs"), help="served docs tree to grade")
    a = ap.parse_args()
    if a.write == a.check:
        ap.error("exactly one of --write or --check")
    docs = pathlib.Path(a.docs)
    figs = render()
    man_path = VEND / MANIFEST_NAME

    if a.write:
        for name, blob in figs.items():
            if sha(blob) != sha(render()[name]):
                sys.exit(f"synthesis_plots_gen: {name} is not byte-stable across renders")
            out = docs / FIG_DIR / name
            out.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(out, blob)
        payload = manifest_payload(figs)
        atomic_write(man_path, (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode())
        for rel, h in sorted(payload["figures"].items()):
            print(f"wrote docs/{rel} {payload['detail'][rel]['size_bytes']} bytes "
                  f"{payload['detail'][rel]['width_px']}x{payload['detail'][rel]['height_px']} {h[:12]}")
        return 0

    if not man_path.is_file():
        sys.exit(f"synthesis_plots_gen: no manifest at {man_path}; run --write")
    man = json.loads(man_path.read_text(encoding="utf-8"))
    bad = []
    for r, want in man["receipt_sha256"].items():
        got = sha((VEND / r).read_bytes())
        if got != want:
            bad.append(f"receipt {r} drifted from the manifest pin ({got[:12]} != {want[:12]})")
    for rel, want in sorted(man["figures"].items()):
        f = docs / rel
        if not f.is_file():
            bad.append(f"{rel}: pinned figure missing from the served tree")
            continue
        served = f.read_bytes()
        if sha(served) != want:
            bad.append(f"{rel}: served bytes do not match the manifest pin")
        if sha(figs[rel.split('/')[-1]]) != want:
            bad.append(f"{rel}: re-render from the receipts does not reproduce the pin")
    if bad:
        for b in bad:
            print(f"synthesis_plots_gen: {b}")
        return 1
    print(f"synthesis_plots_gen: {len(man['figures'])} figures match the pin and the re-render at {DPI} dpi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
