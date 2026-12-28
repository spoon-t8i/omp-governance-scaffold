#!/usr/bin/env python3
"""tess_vendor.py - the vendored TESS x Gaia DR4 receipts, and the numerals the pages quote.

Modes
  --sync    copy the frozen receipts out of the audit repo (read-only there), slice the M3
            dilution table down to the columns the figures pool over, derive fig_points.csv
            and write pin.json
  --verify  re-derive every pin, every plotted value and every packet cross-reference from the
            vendored bytes alone
  --facts   print the numeral table the served pages quote (key, value, referent)
  --leaks   scan every vendored byte and both served pages for machine-local paths
  --site    cross-check README.md, docs/index.html and docs/llms.txt against vendored numerals

The receipt is the boundary. A graded numeral reaches a page only through
final_review_packet.json or the M3/M4 receipts, and the two figures draw only
fig_points.csv, which --sync derives from the vendored dilution slice and binds to the M3
receipt's 21 per-split median cells and the M4 receipt's published hit rates. No numeral is
typed from a summary anywhere in this tree.
"""
import argparse
import csv
import hashlib
import json
import os
import pathlib
import statistics
import sys

import vendor_scrub

SOURCE_REPO = "tess-toi-gaia-dr4-audit"
PAGE_RELS = ("engineering/tess-toi-gaia-dr4-governance.md",
             "plain-english/tess-toi-gaia-dr4-governance.md")
SITE_FILES = ("README.md", "docs/index.html", "docs/llms.txt")

VEND_REL = "harness/vendor/tess_toi_gaia_dr4"
PACKET_REL = "run/receipts/final_review_packet.json"
M3_REL = "run/receipts/m3_dilution_receipt.json"
M4_REL = "run/receipts/m4_astrometry_receipt.json"
SHORT_REL = "run/receipts/m5_top_audit_pc_shortlist.csv"
POOL_REL = "run/receipts/m3_dilution_pool.csv"
POINTS_REL = "fig_points.csv"
PIN_REL = "pin.json"
RECEIPTS = (PACKET_REL, M3_REL, M4_REL, SHORT_REL)
PINNED = RECEIPTS + (POOL_REL,)
POOL_COLS = ("tic_id", "split", "disposition",
             "D_gaia_g_proxy_r21", "D_gaia_g_proxy_r31p5", "D_gaia_g_proxy_r42")
RADIUS = (("r21", 21.0, "D_gaia_g_proxy_r21"),
          ("r31p5", 31.5, "D_gaia_g_proxy_r31p5"),
          ("r42", 42.0, "D_gaia_g_proxy_r42"))
POOLS = (("CP", "CP", ("cal_train", "cal_val", "cal_test")),
         ("FP", "FP", ("cal_train", "cal_val", "cal_test")),
         ("audit_pc", "PC", ("audit_pc",)))
NSS_DISP = {"CP": "CP", "FP": "FP", "audit_pc": "PC"}
SRC_TABLE = "run/receipts/m3_dilution_table.csv"
ARTIFACT = "TESS-VENDOR-PIN-1"
RTOL = 1e-9


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jload(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))


def vend_of(root: pathlib.Path) -> pathlib.Path:
    return root / VEND_REL


def load(root: pathlib.Path) -> dict:
    vend = vend_of(root)
    out = {"vend": vend, "pin": jload(vend / PIN_REL),
           "packet": jload(vend / PACKET_REL),
           "m3": jload(vend / M3_REL), "m4": jload(vend / M4_REL)}
    with (vend / SHORT_REL).open(newline="", encoding="utf-8") as f:
        out["shortlist"] = list(csv.DictReader(f))
    with (vend / POOL_REL).open(newline="", encoding="utf-8") as f:
        out["pool"] = list(csv.DictReader(f))
    return out


def numeral(packet: dict, module: str, key: str):
    for row in packet["numerals"][module]:
        if row["id"] == key:
            return row["value"]
    raise KeyError(f"packet numeral {module}/{key} is not published")


def pool_medians(rows: list) -> dict:
    """Median of the non-blank D values for a pooled class at one search radius."""
    out = {}
    for name, disp, splits in POOLS:
        for key, arcsec, col in RADIUS:
            vals = [float(r[col]) for r in rows
                    if r["disposition"] == disp and r["split"] in splits and (r[col] or "").strip()]
            if not vals:
                raise ValueError(f"no dilution values for {name} at {arcsec}")
            out[(name, arcsec)] = (statistics.median(vals), len(vals))
    return out


def points_bytes(pkt: dict, m3: dict, m4: dict) -> bytes:
    """fig_points.csv: the plotted medians, NSS rates, tiering and flag-rate points."""
    rows = load_pool_only(vend_of(pathlib.Path(".")))
    med = pool_medians(rows)
    out = ["figure,series,statistic,radius_arcsec,value,n_rows"]
    for name, _disp, _splits in POOLS:
        for _key, arcsec, _col in RADIUS:
            v, n = med[(name, arcsec)]
            out.append(f"dilution,{name},median_D,{arcsec},{v!r},{n}")
    rates = m4["nss_multiplicity"]["hit_rate_by_disposition"]
    pop = m4["population"]["rows_by_disposition"]
    for name in ("CP", "FP", "audit_pc"):
        cell = rates[NSS_DISP[name]]
        if cell["n_rows"] != pop[NSS_DISP[name]]:
            raise ValueError(f"NSS row count disagrees with the population block for {name}")
        out.append(f"nss,{name},hit_rate,,{cell['hit_rate']!r},{cell['n_rows']}")
        out.append(f"nss,{name},n_nss_hit,,{cell['n_nss_hit']!r},{cell['n_rows']}")
    head = "\n".join(out) + "\n"
    tail = points_bytes_m5(pkt, m4).decode("utf-8").split("\n", 1)[1]
    return (head + tail).encode("utf-8")


def points_bytes_m5(pkt: dict, m5_table_rows: int) -> bytes:
    """The M5 panel points: audit_pc tiering and the CP flag-rate generalization."""
    n = lambda mod, key: numeral(pkt, mod, key)
    audit = n("m5", "rows_per_split")["audit_pc"]
    out = ["figure,series,statistic,radius_arcsec,value,n_rows"]
    for tier, count in sorted(n("m5", "tier_counts_audit_pc").items()):
        out.append(f"tier,{tier},rows,,{count!r},{audit}")
    out.append(f"tier_flag,FLAG-STABLE,rows,,{n('m5', 'tier1_flag_stable_audit_pc')!r},{n('m5', 'tier1_audit_pc')}")
    out.append(f"tier_flag,UNANNOTATED-PRIORITY,rows,,{n('m5', 'comment_unannotated')!r},{n('m5', 'tier1_audit_pc')}")
    for split, key in (("cal_val", "cal_val_fpr"), ("cal_test", "cal_test_fpr")):
        out.append(f"fpr,{split},cp_flag_rate,,{n('m5', key)!r},{n('m5', f'{split}_cp_rows')}")
    out.append(f"fpr,CEILING,locked_wilson_z3,,{n('m5', 'fpr_ceiling')!r},0")
    out.append(f"m5,shortlist,rows,,{n('m5', 'shortlist_rows')!r},{audit}")
    out.append(f"m5,shortlist_top10,rows,,{len(pkt['followup_shortlist_top10'])!r},{n('m5', 'shortlist_rows')}")
    return ("\n".join(out) + "\n").encode("utf-8")


def load_pool_only(vend: pathlib.Path) -> list:
    with (vend / POOL_REL).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def bind_points(m3: dict, rows: list) -> None:
    """Grade the pool slice against the receipt's own 21 per-split median cells."""
    cells = 0
    for split, per_disp in m3["per_split"].items():
        for disp, per_radius in per_disp["by_disposition"].items():
            for key, cell in per_radius.items():
                arcsec = dict((k, a) for k, a, _c in RADIUS)[key]
                col = dict((k, c) for k, _a, c in RADIUS)[key]
                vals = [float(r[col]) for r in rows
                        if r["split"] == split and r["disposition"] == disp and (r[col] or "").strip()]
                want = cell["median_D"]
                if len(vals) != cell["rows_with_dilution"]:
                    raise ValueError(f"slice row count {len(vals)} != receipt {cell['rows_with_dilution']}"
                                     f" for {split}/{disp}/{key}")
                if abs(statistics.median(vals) - want) > RTOL * max(abs(want), 1.0):
                    raise ValueError(f"slice median {statistics.median(vals)!r} != receipt {want!r}"
                                     f" for {split}/{disp}/{key}")
                cells += 1
    if cells != 21:
        raise ValueError(f"expected 21 receipt median cells, graded {cells}")


def verify(root: pathlib.Path) -> dict:
    """Every pin and plotted value, re-derived; raises on the first drift."""
    d = load(root)
    vend, pin, pkt = d["vend"], d["pin"], d["packet"]
    if pin.get("artifact") != ARTIFACT:
        raise ValueError(f"unexpected vendor pin artifact {pin.get('artifact')!r}")
    for rel in PINNED:
        got = sha256_file(vend / rel)
        if got != pin["files"][rel]:
            raise ValueError(f"VENDOR-DRIFT {rel}: bytes {got[:12]} != pin {pin['files'][rel][:12]}")
    for rel in (M3_REL, M4_REL, SHORT_REL):
        want = pkt["pinned_artifacts"][rel]
        if sha256_file(vend / rel) != want:
            raise ValueError(f"PACKET-PIN-DRIFT {rel}: bytes do not match the packet's own pin")
    pts = sha256_file(vend / POINTS_REL)
    if pts != pin["fig_points_sha256"]:
        raise ValueError(f"VENDOR-DRIFT {POINTS_REL}: bytes {pts[:12]} != pin {pin['fig_points_sha256'][:12]}")
    bind_points(d["m3"], d["pool"])
    rates = d["m4"]["nss_multiplicity"]["hit_rate_by_disposition"]
    for name in ("CP", "FP", "audit_pc"):
        cell = rates[NSS_DISP[name]]
        if abs(cell["n_nss_hit"] / cell["n_rows"] - cell["hit_rate"]) > RTOL:
            raise ValueError(f"NSS hit rate for {name} does not divide out of its own counts")
    if len(d["shortlist"]) != numeral(pkt, "m5", "shortlist_rows"):
        raise ValueError("vendored shortlist row count != packet m5.shortlist_rows")
    top = pkt["followup_shortlist_top10"]
    for want, got in zip(top, d["shortlist"][:len(top)]):
        if str(want["tic_id"]) != str(got["tic_id"]) or str(want["rank"]) != str(got["rank"]):
            raise ValueError("packet top-10 does not match the head of the vendored shortlist")
    return d


def facts(root: pathlib.Path) -> list:
    """(key, value, referent) for every numeral the two served pages quote."""
    d = verify(root)
    pkt, m3, m4 = d["packet"], d["m3"], d["m4"]
    N = lambda mod, key: numeral(pkt, mod, key)
    med = pool_medians(d["pool"])
    rows = []

    def add(key, value, referent):
        rows.append((key, value, referent))

    P, M3R, M4R = "final_review_packet.json", "m3_dilution_receipt.json", "m4_astrometry_receipt.json"
    add("raw_rows", N("m1", "raw_rows"), f"{P}#numerals.m1.raw_rows")
    add("raw_columns", N("m1", "raw_columns"), f"{P}#numerals.m1.raw_columns")
    add("raw_bytes", N("m1", "raw_bytes"), f"{P}#numerals.m1.raw_bytes")
    add("raw_sha256", N("m1", "raw_sha256"), f"{P}#numerals.m1.raw_sha256")
    for key in ("CP", "FP", "PC"):
        add(f"disposition_{key}", N("m1", "disposition_counts")[key], f"{P}#numerals.m1.disposition_counts")
    add("schema_tables_gaiadr4", N("m1", "schema_tables_gaiadr4"), f"{P}#numerals.m1.schema_tables_gaiadr4")
    add("schema_tables_nss", N("m1", "schema_tables_nss"), f"{P}#numerals.m1.schema_tables_nss")
    add("schema_gaia_source_columns", N("m1", "schema_gaia_source_columns"), f"{P}#numerals.m1.schema_gaia_source_columns")
    add("contract_fields", N("m1", "contract_fields"), f"{P}#numerals.m1.contract_fields")
    add("contract_invariants", N("m1", "contract_invariants"), f"{P}#numerals.m1.contract_invariants")
    add("contract_transferred_gates", N("m1", "contract_transferred_gates"), f"{P}#numerals.m1.contract_transferred_gates")
    add("contract_optical_specific_gates", N("m1", "contract_optical_specific_gates"), f"{P}#numerals.m1.contract_optical_specific_gates")
    add("min_cross_split_sep_arcsec", N("m1", "min_cross_split_sep_arcsec"), f"{P}#numerals.m1.min_cross_split_sep_arcsec")
    for split, n in sorted(N("m1", "split_rows_per_split").items()):
        add(f"split_{split}", n, f"{P}#numerals.m1.split_rows_per_split")
    add("unique_tics", N("m2", "unique_tics"), f"{P}#numerals.m2.unique_tics")
    add("tap_chunks_total", N("m2", "tap_chunks_total"), f"{P}#numerals.m2.tap_chunks_total")
    add("tap_chunks_ok", N("m2", "tap_chunks_ok"), f"{P}#numerals.m2.tap_chunks_ok")
    add("real_rows", N("m2", "real_rows"), f"{P}#numerals.m2.real_rows")
    add("shifted_rows", N("m2", "shifted_rows"), f"{P}#numerals.m2.shifted_rows")
    add("real_audit_pc_match_rate_3arcsec", N("m2", "real_audit_pc_match_rate_3arcsec"),
        f"{P}#numerals.m2.real_audit_pc_match_rate_3arcsec")
    add("shifted_audit_pc_match_rate_3arcsec", N("m2", "shifted_audit_pc_match_rate_3arcsec"),
        f"{P}#numerals.m2.shifted_audit_pc_match_rate_3arcsec")
    add("m3_rows", N("m3", "rows"), f"{P}#numerals.m3.rows")
    for key, value in sorted(N("m3", "host_hypothesis_counts").items()):
        add(f"host_{key}", value, f"{P}#numerals.m3.host_hypothesis_counts")
    add("no_gaia_host_rows", N("m3", "no_gaia_host_rows"), f"{P}#numerals.m3.no_gaia_host_rows")
    add("locked_fpr_r42", N("m3", "locked_fpr_r42"), f"{P}#numerals.m3.locked_fpr_r42")
    add("locked_tpr_r42", N("m3", "locked_tpr_r42"), f"{P}#numerals.m3.locked_tpr_r42")
    add("locked_n_flagged_r42", N("m3", "locked_n_flagged_r42"), f"{P}#numerals.m3.locked_n_flagged_r42")
    for _key, arcsec, _col in RADIUS:
        for name, _disp, _splits in POOLS:
            v, n = med[(name, arcsec)]
            add(f"median_D_{name}_{arcsec}", v, f"{POOL_REL}#pooled median over scored rows")
            add(f"n_rows_{name}_{arcsec}", n, f"{POOL_REL}#pooled rows with a non-blank D")
        cp = med[("CP", arcsec)][0]
        add(f"separation_FP_over_CP_{arcsec}", med[("FP", arcsec)][0] / cp, f"{POOL_REL}#ratio of pooled medians")
        add(f"separation_PC_over_CP_{arcsec}", med[("audit_pc", arcsec)][0] / cp, f"{POOL_REL}#ratio of pooled medians")
    add("m3_radius_correction_rows", m3["aggregate"]["rows_with_radius_correction"], f"{M3R}#aggregate")
    add("m3_search_radii", m3["exploratory_search_radii_arcsec"], f"{M3R}#exploratory_search_radii_arcsec")
    add("m3_host_adoption_radius", m3["host_adoption_radius_arcsec"], f"{M3R}#host_adoption_radius_arcsec")
    for disp, n in sorted(N("m4", "rows_by_disposition").items()):
        add(f"m4_rows_{disp}", n, f"{P}#numerals.m4.rows_by_disposition")
    add("unique_host_source_ids", N("m4", "unique_host_source_ids"), f"{P}#numerals.m4.unique_host_source_ids")
    add("pm_cross_any_rows", N("m4", "pm_cross_any_rows"), f"{P}#numerals.m4.pm_cross_any_rows")
    add("ruwe_flagged_rows", N("m4", "ruwe_flagged_rows"), f"{P}#numerals.m4.ruwe_flagged_rows")
    add("rv_flagged_rows", N("m4", "rv_flagged_rows"), f"{P}#numerals.m4.rv_flagged_rows")
    add("nss_match_rows", N("m4", "nss_match_rows"), f"{P}#numerals.m4.nss_match_rows")
    add("nss_hit_source_ids", N("m4", "nss_hit_source_ids"), f"{P}#numerals.m4.nss_hit_source_ids")
    add("nss_chunks_total", N("m4", "nss_chunks_total"), f"{P}#numerals.m4.nss_chunks_total")
    add("nss_chunks_ok", N("m4", "nss_chunks_ok"), f"{P}#numerals.m4.nss_chunks_ok")
    add("ref_epoch_2017_5_rows", N("m4", "ref_epoch_values")["2017.5"], f"{P}#numerals.m4.ref_epoch_values")
    for name in ("CP", "FP", "audit_pc"):
        cell = m4["nss_multiplicity"]["hit_rate_by_disposition"][NSS_DISP[name]]
        add(f"nss_rate_{name}", cell["hit_rate"], f"{M4R}#nss_multiplicity.hit_rate_by_disposition")
        add(f"nss_hit_{name}", cell["n_nss_hit"], f"{M4R}#nss_multiplicity.hit_rate_by_disposition")
    add("audit_pc_rows", N("m5", "rows_per_split")["audit_pc"], f"{P}#numerals.m5.rows_per_split")
    for tier, n in sorted(N("m5", "tier_counts_audit_pc").items()):
        add(f"tier_{tier}", n, f"{P}#numerals.m5.tier_counts_audit_pc")
    add("tier1_audit_pc", N("m5", "tier1_audit_pc"), f"{P}#numerals.m5.tier1_audit_pc")
    add("tier1_flag_stable", N("m5", "tier1_flag_stable_audit_pc"), f"{P}#numerals.m5.tier1_flag_stable_audit_pc")
    add("tier1_flag_stable_fraction", N("m5", "tier1_flag_stable_audit_pc_fraction"),
        f"{P}#numerals.m5.tier1_flag_stable_audit_pc_fraction")
    add("comment_unannotated", N("m5", "comment_unannotated"), f"{P}#numerals.m5.comment_unannotated")
    add("comment_nonempty", N("m5", "comment_nonempty"), f"{P}#numerals.m5.comment_nonempty")
    add("signal_dilution", N("m5", "signal_counts_audit_pc")["DILUTION-D42"], f"{P}#numerals.m5.signal_counts_audit_pc")
    add("signal_nss", N("m5", "signal_counts_audit_pc")["NSS-MATCH"], f"{P}#numerals.m5.signal_counts_audit_pc")
    add("signal_pm", N("m5", "signal_counts_audit_pc")["PM-BOUNDARY-CROSS"], f"{P}#numerals.m5.signal_counts_audit_pc")
    add("signal_ruwe", N("m5", "signal_counts_audit_pc")["RUWE-HIGH"], f"{P}#numerals.m5.signal_counts_audit_pc")
    add("signal_rv", N("m5", "signal_counts_audit_pc")["RV-ERR-HIGH"], f"{P}#numerals.m5.signal_counts_audit_pc")
    add("cal_val_cp_rows", N("m5", "cal_val_cp_rows"), f"{P}#numerals.m5.cal_val_cp_rows")
    add("cal_test_cp_rows", N("m5", "cal_test_cp_rows"), f"{P}#numerals.m5.cal_test_cp_rows")
    add("cal_val_fpr", N("m5", "cal_val_fpr"), f"{P}#numerals.m5.cal_val_fpr")
    add("cal_test_fpr", N("m5", "cal_test_fpr"), f"{P}#numerals.m5.cal_test_fpr")
    add("fpr_ceiling", N("m5", "fpr_ceiling"), f"{P}#numerals.m5.fpr_ceiling")
    add("fpr_drift_factor", N("m5", "cal_test_fpr") / N("m5", "cal_val_fpr"), f"{P}#ratio of the two published rates")
    add("ceiling_fraction_used", N("m5", "ceiling_fraction_used"), f"{P}#numerals.m5.ceiling_fraction_used")
    add("within_ceiling", N("m5", "within_ceiling"), f"{P}#numerals.m5.within_ceiling")
    add("shortlist_rows", N("m5", "shortlist_rows"), f"{P}#numerals.m5.shortlist_rows")
    t = pkt["omp_transfer"]
    add("mutants_total", pkt["verification"]["mutants_total"], f"{P}#verification.mutants_total")
    add("mutant_passes", pkt["verification"]["mutant_passes"], f"{P}#verification.mutant_passes")
    add("mutant_families", pkt["verification"]["mutant_families"], f"{P}#verification.mutant_families")
    add("numerals_total", pkt["verification"]["numerals_total"], f"{P}#verification.numerals_total")
    add("numerals_cross_checked", pkt["verification"]["numerals_cross_checked_against_receipts"],
        f"{P}#verification.numerals_cross_checked_against_receipts")
    add("numerals_raw_referent_only", pkt["verification"]["numerals_raw_referent_only"],
        f"{P}#verification.numerals_raw_referent_only")
    add("drift_count", pkt["verification"]["drift_count"], f"{P}#verification.drift_count")
    add("ledger_families_total", t["ledger_families_total"], f"{P}#omp_transfer.ledger_families_total")
    add("ledger_families_optical", t["ledger_families_on_optical_leg"], f"{P}#omp_transfer.ledger_families_on_optical_leg")
    add("ledger_families_transferred", t["ledger_families_on_transferred_leg"], f"{P}#omp_transfer.ledger_families_on_transferred_leg")
    add("defects_caught", len(pkt["pipeline_defects_caught"]), f"{P}#pipeline_defects_caught")
    add("boundaries", len(pkt["evidentiary_boundaries"]), f"{P}#evidentiary_boundaries")
    add("deviations", len(pkt["governance_deviations"]), f"{P}#governance_deviations")
    add("source_head", d["pin"]["source_head"], f"{PIN_REL}#source_head")
    add("source_head_full", d["pin"]["source_head_full"], f"{PIN_REL}#source_head_full")
    add("pinned_artifacts", len(pkt["pinned_artifacts"]), f"{P}#pinned_artifacts")
    add("upstream_verdicts", len(pkt["upstream_verdicts"]), f"{P}#upstream_verdicts")
    return rows


def build_pool(src: pathlib.Path) -> bytes:
    with (src / SRC_TABLE).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in POOL_COLS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"{SRC_TABLE} is missing {missing}")
        out = [",".join(POOL_COLS)]
        n = 0
        for r in reader:
            out.append(",".join((r.get(c) or "") for c in POOL_COLS))
            n += 1
    if n != 6698:
        raise ValueError(f"{SRC_TABLE} sliced {n} rows, expected 6698")
    return ("\n".join(out) + "\n").encode("utf-8")


def sync(root: pathlib.Path, src: pathlib.Path) -> int:
    head_full = (src / ".git" / "HEAD").read_text().strip() if (src / ".git" / "HEAD").is_file() else ""
    refs = src / ".git" / "refs" / "heads" / "main"
    if refs.is_file():
        head_full = refs.read_text().strip()
    head = head_full[:7]
    # The "local-only audit repo" claim on the published pages has to be a measurement, not a
    # sentence: read the remote stanzas straight out of the source working tree's git config.
    cfg = src / ".git" / "config"
    remotes = sum(1 for ln in (cfg.read_text(encoding="utf-8", errors="ignore").splitlines())
                  if ln.strip().lower().startswith("[remote ")) if cfg.is_file() else -1
    vend = vend_of(root)
    (vend / "run" / "receipts").mkdir(parents=True, exist_ok=True)
    for rel in RECEIPTS:
        data = (src / rel).read_bytes()
        (vend / rel).write_bytes(data)
    (vend / POOL_REL).write_bytes(build_pool(src))
    pkt = jload(vend / PACKET_REL)
    for rel in (M3_REL, M4_REL, SHORT_REL):
        if sha256_file(vend / rel) != pkt["pinned_artifacts"][rel]:
            raise ValueError(f"copied {rel} does not match the packet's own pin")
    points = points_bytes(pkt, jload(vend / M3_REL), jload(vend / M4_REL))
    (vend / POINTS_REL).write_bytes(points)
    pin = {"artifact": ARTIFACT,
           "files": {rel: sha256_file(vend / rel) for rel in PINNED},
           "fig_points_sha256": sha256_file(vend / POINTS_REL),
           "source_head": head,
           "source_head_full": head_full,
           "source_pinned_artifacts": len(pkt["pinned_artifacts"]),
           "source_repo": src.resolve().name,
           "source_remotes": remotes}
    (vend / PIN_REL).write_text(json.dumps(pin, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    verify(root)
    print(f"TESS-VENDOR-SYNC files={len(PINNED)} head={head} "
          f"points_sha={pin['fig_points_sha256'][:12]}")
    return 0


def num(v) -> str:
    return f"{v:,}" if isinstance(v, int) else str(v)


def leaks_check(root: pathlib.Path) -> int:
    """Every vendored byte and both served pages must be free of machine-local paths."""
    vend = vend_of(root)
    targets = [p for p in sorted(vend.rglob("*")) if p.is_file()] + \
              [root / "docs" / rel for rel in PAGE_RELS]
    leaked = [str(p.relative_to(root)) for p in targets if p.is_file()
              and vendor_scrub.file_leaks(p)]
    if leaked:
        print("LEAK-HIT " + ", ".join(leaked))
        return 1
    print(f"LEAKS-OK files={len(targets)}")
    return 0


def site_facts(vals: dict) -> dict:
    """The two numerals the nav surfaces must quote verbatim, both receipt-derived."""
    return {"plain": f"{num(vals['comment_unannotated'])} unannotated",
            "engineering": f"{vals['mutant_passes']}/{vals['mutants_total']}"}


def site_check(root: pathlib.Path, vals: dict) -> list:
    want = site_facts(vals)
    bad = []
    for rel in SITE_FILES:
        txt = (root / rel).read_text(encoding="utf-8")
        if SOURCE_REPO not in txt:
            bad.append(f"SITE-MISS {rel}: does not mention {SOURCE_REPO}")
        if want["plain"] not in txt or want["engineering"] not in txt:
            bad.append(f"SITE-DRIFT {rel}: missing {want['plain']!r} / {want['engineering']!r}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description="vendor and verify the TESS x Gaia DR4 receipts")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sync", action="store_true", help="copy receipts from the audit repo and re-pin")
    mode.add_argument("--verify", action="store_true", help="re-derive every pin from vendored bytes")
    mode.add_argument("--facts", action="store_true", help="print the quoted numeral table")
    mode.add_argument("--leaks", action="store_true",
                      help="scan vendored bytes and both pages for local paths")
    mode.add_argument("--site", action="store_true",
                      help="check the nav surfaces against vendored numerals")
    ap.add_argument("--source", default=os.path.expanduser("~/Projects/tess-toi-gaia-dr4-audit"),
                    help="audit repo holding the frozen receipts (--sync only)")
    ap.add_argument("--root", default=".", help="scaffold repo root (default: cwd)")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    if a.sync:
        return sync(root, pathlib.Path(a.source).resolve())
    d = verify(root)
    if a.leaks:
        return leaks_check(root)
    vals = {k: v for k, v, _ in facts(root)}
    if a.site:
        bad = site_check(root, vals)
        for b in bad:
            print(b)
        print("SITE-OK" if not bad else "SITE-FAIL")
        return 1 if bad else 0
    if a.facts:
        for key, value, referent in facts(root):
            print(f"{key}\t{value}\t{referent}")
        return 0
    print(f"TESS-VENDOR-OK files={len(PINNED)} head={d['pin']['source_head']} "
          f"points_sha={d['pin']['fig_points_sha256'][:12]} cells=21 rates=3 shortlist={len(d['shortlist'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
