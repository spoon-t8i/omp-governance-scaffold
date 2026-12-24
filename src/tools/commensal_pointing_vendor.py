#!/usr/bin/env python3
"""Commensal pointing-RFI vendor sync + content-bound integrity (Finding #13).

Source: ~/Projects/commensal-pointing-rfi-audit -- a LOCAL-ONLY audit repo with
no git remote; it is cited by content (source_head + pinned digests), never by
URL. `--sync-vendor` copies the audit receipts, the preflight artifacts, the
deployed ranker artifacts and the three publication PNGs byte-for-byte out of
that repo into `harness/vendor/commensal_pointing/` + `docs/assets/pilots/`,
then writes content-bound pins:

  * a per-file SHA-256 pin list (`pin.json`) with a tree digest, the source
    head, the digest of the audit repo's own `run/preflight/SHA256SUMS`, and
    the G4 figure receipt's own pinned digests, byte sizes and pixel variance,
    so a served PNG cannot drift from the figure the audit gate checked;
  * a figure manifest whose `data_sha256` hashes every receipt fact the
    published pages quote, so editing a receipt numeral invalidates the pin
    (FIG-STALE-DATA) instead of leaving the page quoting a stale number;
  * IHDR pixel geometry per PNG, bound three ways (served bytes, G4 receipt
    shape, audit SHA256SUMS digest) -- FIG-STALE-DIMS.

Vendored receipts are compared BYTE-FOR-BYTE against the source repo whenever
it is present (--verify-vendor), so the pages cannot quote numbers the audit
repo no longer holds.

Every leak scan -- vendored text, vendored bytes, and the BYTES of every served
PNG (latin-1 decoded so a byte sequence cannot hide) -- delegates its patterns
to src/tools/vendor_scrub.py. No local /home/, .omp or /tmp/ literal appears
here (Finding #7): a second pattern list is a second thing to forget.

Exit codes: 0 all good, 1 leak/verify failure/violations, 2 usage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

TOOL = "commensal_pointing_vendor.py"
VEND_REL = pathlib.Path("harness/vendor/commensal_pointing")
ASSET_DIR = "assets/pilots"

RECEIPTS = ("G0_env.json", "G1_pins.json", "G2_pointings.json",
            "G3_ranker_physics.json", "G4_figures.json", "LC_leak_control.json",
            "M1_pin_tamper.json", "M2_pointing_collapse.json",
            "M3_radec_scramble.json", "M4_multipointing_rfi.json",
            "M5_blank_figure.json")
PREFLIGHT = ("SHA256SUMS", "download_receipts.json", "pointings_splits.json")
RANKED = ("ranker_bakeoff.json", "figures_summary.json")
FIGS = ("fig1_pointing_slew_hits.png", "fig2_ranker_bakeoff.png",
        "fig3_radec_scramble_ablation.png")
SRC_FIG = {f: "figs/" + f for f in FIGS}
SOURCE_DEFAULT = os.environ.get("COMMENSAL_POINTING_SRC",
                                "~/Projects/commensal-pointing-rfi-audit")
SPECS = [{"key": f, "src": SRC_FIG[f], "served": f"{ASSET_DIR}/{f}"} for f in FIGS]

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from six_pilot_vendor import scrub_str  # noqa: E402  the one rule set, applied to text AND pixels
from vendor_scrub import file_leaks  # noqa: E402


def io_fail(msg: str) -> int:
    print(f"{TOOL}: {msg}", file=sys.stderr)
    return 1


def sha(target) -> str:
    """SHA-256 of a file's bytes, or of bytes already in hand."""
    raw = target if isinstance(target, bytes) else target.read_bytes()
    return hashlib.sha256(raw).hexdigest()


def read_json(path: pathlib.Path, label: str, viol: list):
    try:
        obj = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError) as exc:
        viol.append(f"RECEIPT-CORRUPT: {label}: {exc}")
        return None
    if not isinstance(obj, dict):
        viol.append(f"RECEIPT-CORRUPT: {label}: not a JSON object")
        return None
    return obj


def chk_value(rec: dict, name: str) -> dict:
    """Value of a named check in an audit receipt (checks are name/ok/value lists)."""
    for c in rec.get("checks") or []:
        if isinstance(c, dict) and c.get("name") == name:
            v = c.get("value")
            return v if isinstance(v, dict) else {}
    return {}


def chk_raw(rec: dict, name: str):
    """Raw value of a named audit check, including non-dict values (paths, lists)."""
    for c in rec.get("checks") or []:
        if isinstance(c, dict) and c.get("name") == name:
            return c.get("value")
    return None


def png_geometry(path: pathlib.Path, label: str, viol: list):
    """IHDR geometry read straight off the served bytes."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        viol.append(f"FIG-MISSING: {label}: {exc}")
        return None
    if len(raw) < 24 or raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
        viol.append(f"FIG-CORRUPT: {label}: no PNG/IHDR header")
        return None
    w = int.from_bytes(raw[16:20], "big")
    h = int.from_bytes(raw[20:24], "big")
    return {"width": w, "height": h, "pixels": f"{w}x{h}",
            "ihdr": {"width": w, "height": h}}


# --------------------------------------------------------------------------- leak hygiene
def bytes_leak(raw: bytes) -> bool:
    """True when the central rule set finds a personal path in raw bytes.

    latin-1 decodes every byte, so a path cannot hide in a PNG metadata chunk."""
    return any(scrub_str(ln) != ln for ln in raw.decode("latin-1").split("\n"))


def vendored_leaks(vend: pathlib.Path) -> list:
    """Home/tmp-path scan over every vendored artifact, bytes included."""
    viol = []
    for p in sorted(vend.rglob("*")):
        if not p.is_file():
            continue
        if bytes_leak(p.read_bytes()):
            viol.append(f"HOME-LEAK: {p.name}")
        elif p.suffix not in (".json", "") and file_leaks(p):
            viol.append(f"HOME-LEAK: {p.name}")
    return viol


# --------------------------------------------------------------- content-bound fact binding
# Receipt facts the published pages quote. LC/underscore scans are vendored too, because the
# pages quote the probe's hit count and the scanned-file counts.
LC_SCANS = ("_lc_clean_scan.json", "_lc_probe_scan.json", "_leakscan_G1.json")

TOP_FACTS = {
    "G0_env.json": ("status", "nvidia_smi_driver", "gpus", "platform", "python",
                    "torch", "cuda_visible_devices_env"),
    "G1_pins.json": ("status", "pin_count", "pin_groups", "sha256sum_c",
                     "sha256sums_created", "leak_scan"),
    "G2_pointings.json": ("status", "n_scans", "n_distinct_pointings",
                          "min_pointing_separation_deg", "split_channel_counts",
                          "split_overlap", "clock_free_rebuild_byte_identical",
                          "pointings", "waterfall"),
    "G3_ranker_physics.json": ("status", "locked_thresholds", "test_metrics", "auc_gap",
                               "retention_gain", "weights", "seed", "target_val_far",
                               "max_test_far", "candidate_counts",
                               "injection_counts_per_split", "quiet_channels_per_split",
                               "slew_persistent_injections_by_pointings_hit",
                               "far_lock_rule", "min_pairwise_pointing_separation_deg",
                               "deployment", "mutant_flags", "recomputed_metrics",
                               "injection_snr_effective", "hit_snr"),
    "G4_figures.json": ("status", "min_bytes", "seed", "figures", "deployment",
                        "figures_summary", "unreadable", "pins_required"),
    "LC_leak_control.json": ("status", "clean_scan_files", "probe_file",
                             "probe_pattern_ids"),
    "M1_pin_tamper.json": ("status", "G1_rc_under_tamper", "G1_rc_after_restore",
                           "mode", "target"),
    "M2_pointing_collapse.json": ("status", "G2_rc_under_mutation", "G2_rc_clean",
                                  "failed_checks_under_mutation", "mutant_artifact"),
    "M3_radec_scramble.json": ("status", "G3_rc", "mode", "permutations", "seed",
                              "runs"),
    "M4_multipointing_rfi.json": ("status", "G3_rc", "mode", "persist_z_requested",
                                  "runs", "seed"),
    "M5_blank_figure.json": ("status", "G4_rc_blank", "G4_rc_clean", "G4_rc_stale_pin",
                             "G4_rc_stale_pin_control", "failed_checks_blank",
                             "failed_checks_stale_pin", "blank_figure", "mutant_summary",
                             "clean_control_receipt", "stale_pin_control_receipt"),
    "download_receipts.json": ("archive", "base_url", "budget_ok", "credentials_used",
                               "download_budget_bytes", "total_bytes", "transport"),
    "pointings_splits.json": ("band", "guard_channels_per_gap", "n_channels_assigned",
                              "n_channels_guarded", "n_channels_total",
                              "pairwise_pointing_separations_deg",
                              "pairwise_scan_separations_deg", "pointing_of_scan",
                              "pointings", "purpose", "rules", "seed", "splits"),
    "ranker_bakeoff.json": ("artifact", "channel_tol", "counts", "far_lock_rule",
                            "hit_snr", "injection_counts_per_split",
                            "injection_counts_requested_per_split",
                            "injection_snr_range", "injection_snr_request",
                            "max_test_far", "min_pairwise_pointing_separation_deg",
                            "mutant_flags", "penalty_mode", "pointing_feature_names",
                            "pointing_groups_true", "pointing_groups_used",
                            "quiet_channels_per_split", "rankers", "raw_header_caveat",
                            "scan_pointing_coords", "seed", "target_val_far", "weights"),
    "figures_summary.json": ("artifact", "deployment", "fig1", "fig2", "fig3",
                             "figures", "fit", "seed", "source_files"),
}

# check-name -> derived fact block, so a page quoting a check value is bound too
DERIVED = {
    "G2_pointings.json": ("pointing_separations_exceed_0p5_deg",
                          "splits_plus_guards_tile_band",
                          "guard_gap_channels_excluded_from_splits",
                          "guard_gaps_lie_between_their_splits",
                          "shared_band_geometry_across_scans",
                          "declared_pointings_match_recomputation",
                          "zero_channel_overlap_across_splits",
                          "at_least_two_distinct_pointings"),
    "G4_figures.json": ("three_publication_figures_recorded",
                        "figures_exist_and_exceed_20KiB",
                        "figures_have_non_uniform_pixel_variance",
                        "figure_sizes_match_summary_record",
                        "figures_pinned_in_SHA256SUMS",
                        "fig3_ablation_matches_receipt"),
    "LC_leak_control.json": ("probe_planted", "scanner_rejects_probe",
                             "probe_path_flagged", "probe_deleted_in_finally",
                             "tree_clean_after_cleanup"),
    "M5_blank_figure.json": ("G4_exits_nonzero_on_blank_figure",
                             "G4_flags_non_uniform_pixel_variance_only",
                             "stale_pin_control_passes",
                             "G4_exits_nonzero_on_stale_figure_pin",
                             "tracked_payload_untouched_by_mutant",
                             "figure_payload_byte_flipped_in_scratch_copy"),
}


def facts_blob(vend: pathlib.Path) -> dict:
    """Every receipt fact the pages quote, as one deterministic object."""
    out = {}
    for fname, keys in TOP_FACTS.items():
        rec = read_json(vend / fname, fname, [])
        if rec is None:
            continue
        out[fname] = {k: rec.get(k) for k in keys}
        names = DERIVED.get(fname)
        if names:
            out[fname]["_checks"] = {n: chk_value(rec, n) for n in names}
        if fname.startswith("G4_"):
            out[fname]["_sums_pins"] = sums_map(vend / "SHA256SUMS")
    for fname in LC_SCANS:
        rec = read_json(vend / fname, fname, [])
        if rec is not None:
            out[fname] = rec
    return out


def facts_sha(blob: dict) -> str:
    return hashlib.sha256(
        json.dumps(blob, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------- pin construction
def sums_map(path: pathlib.Path) -> dict:
    """The audit's own run/preflight/SHA256SUMS -> {path: sha256}. Malformed lines ignored,
    so a truncated copy fails as a missing pin rather than a false one."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    out = {}
    for ln in text.splitlines():
        parts = ln.split()
        if len(parts) >= 2 and len(parts[0]) == 64 and all(c in "0123456789abcdef" for c in parts[0]):
            out[parts[1]] = parts[0]
    return out


def g4_binding(rec: dict, sums: dict) -> dict:
    """What the audit's own figure gate verified per figure: bytes, pixel variance, recorded
    shape, and the SHA256SUMS digest it checked the path against."""
    sizes = chk_value(rec, "figures_exist_and_exceed_20KiB") or {}
    var = chk_value(rec, "figures_have_non_uniform_pixel_variance") or {}
    size_rec = chk_value(rec, "figure_sizes_match_summary_record") or {}
    pinned = chk_value(rec, "figures_pinned_in_SHA256SUMS") or {}
    out = {}
    for meta in rec.get("figures") or []:
        if not isinstance(meta, dict) or "path" not in meta:
            continue
        path = meta["path"]
        # figure_sizes_match_summary_record keys are basenames, the other checks full paths
        size_entry = size_rec.get(path) or size_rec.get(pathlib.PurePosixPath(path).name) or {}
        out[path] = {
            "bytes": (sizes.get("bytes") or {}).get(path),
            "summary_bytes": size_entry.get("summary"),
            "on_disk_bytes": size_entry.get("on_disk"),
            "pixel_std": meta.get("pixel_std"),
            "rows_with_nonzero_variance": meta.get("rows_with_nonzero_variance"),
            "unique_pixel_values": meta.get("unique_pixel_values"),
            "shape": meta.get("shape"),
            "digest_verified": (pinned.get("digest_and_path_verified") or {}).get(path),
            "sums_sha256": sums.get(path),
        }
    return out


def write_pins(vendor_dir: pathlib.Path, root: pathlib.Path, source_head: str) -> int:
    """(re)build fig_manifest.json + pin.json, each bound to the other and to the served bytes."""
    g4 = read_json(vendor_dir / "G4_figures.json", "G4_figures.json", [])
    if g4 is None:
        return io_fail("G4_figures.json unreadable in the vendored tree")
    sums = sums_map(vendor_dir / "SHA256SUMS")
    g4b = g4_binding(g4, sums)
    blob = facts_blob(vendor_dir)
    if not blob:
        print("ERR: no receipts to bind", file=sys.stderr)
        return 1

    figures = []
    served = {}
    for spec in SPECS:
        p = root / "docs" / spec["served"]
        if not p.is_file():
            print(f"FIG-MISSING: {p}", file=sys.stderr)
            return 1
        raw = p.read_bytes()
        geom = png_geometry(p, spec["key"], [])
        if "pixels" not in geom:
            print(f"FIG-BAD: {spec['key']} {geom}", file=sys.stderr)
            return 1
        bound = g4b.get(spec["src"], {})
        entry = {
            "key": spec["key"],
            "served": spec["served"],
            "source": spec["src"],
            "sha256": sha(raw),
            "size_bytes": len(raw),
            "pixels": geom["pixels"],
            "ihdr": geom["ihdr"],
            "g4_bytes": bound.get("bytes"),
            "g4_summary_bytes": bound.get("summary_bytes"),
            "g4_pixel_std": bound.get("pixel_std"),
            "g4_rows_nonzero_variance": bound.get("rows_with_nonzero_variance"),
            "g4_unique_pixel_values": bound.get("unique_pixel_values"),
            "g4_shape": bound.get("shape"),
            "g4_digest_verified": bound.get("digest_verified"),
            "sums_sha256": bound.get("sums_sha256"),
        }
        figures.append(entry)
        served[spec["key"]] = entry

    manifest = {
        "source_head": source_head,
        "source_local_only": True,
        "min_bytes": g4.get("min_bytes"),
        "seed": g4.get("seed"),
        "receipt_status": g4.get("status"),
        "variance_floors": chk_value(g4, "figures_have_non_uniform_pixel_variance").get("floors"),
        "figures": figures,
        "data_sha256": facts_sha(blob),
    }
    mp = vendor_dir / "fig_manifest.json"
    mp.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    files = []
    for f in sorted(vendor_dir.rglob("*"),
                    key=lambda q: q.relative_to(vendor_dir).as_posix()):
        if f.is_file() and f.name != "pin.json":
            rel = f.relative_to(vendor_dir).as_posix()
            files.append({"path": rel, "sha256": sha(f),
                          "size_bytes": f.stat().st_size})
    pin = {
        "source_head": source_head,
        "source_local_only": True,
        "sums_sha256": sha((vendor_dir / "SHA256SUMS").read_bytes()),
        "sums_pin_count": len(sums),
        "data_sha256": manifest["data_sha256"],
        "manifest_sha256": sha(mp.read_bytes()),
        "g4_receipt": g4b,
        "download_cross": download_cross(vendor_dir),
        "served": served,
        "files": files,
        "tree_digest": hashlib.sha256("".join(f["sha256"] for f in files).encode()).hexdigest(),
    }
    (vendor_dir / "pin.json").write_text(json.dumps(pin, indent=2, sort_keys=True) + "\n",
                                         encoding="utf-8")
    print(f"PINNED {len(files)} vendored files + {len(served)} served figures "
          f"source_head={source_head[:12]} tree={pin['tree_digest'][:16]}")
    return 0


# --------------------------------------------------------------------------------- sync
# vendor filename -> audit-repo-relative source, so --verify-vendor can re-compare bytes
SOURCE_OF = {}
for _n in RECEIPTS + LC_SCANS:
    SOURCE_OF[_n] = "run/receipts/" + _n
for _n in PREFLIGHT:
    SOURCE_OF[_n] = "run/preflight/" + _n
for _n in RANKED:
    SOURCE_OF[_n] = "run/ranker/" + _n
SERVED_OF = {spec["key"]: ("docs/" + spec["served"], spec["src"]) for spec in SPECS}


def source_head(source: pathlib.Path) -> str:
    if source is None or not source.is_dir():
        return ""
    try:
        r = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=30)
    except Exception:
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def sync_vendor(source: pathlib.Path, root: pathlib.Path) -> int:
    if source is None or not source.is_dir():
        print(f"SOURCE-MISSING: {source}", file=sys.stderr)
        return 1
    vendor_dir = root / VEND_REL
    vendor_dir.mkdir(parents=True, exist_ok=True)
    for name, rel in SOURCE_OF.items():
        src = source / rel
        if not src.is_file():
            print(f"SOURCE-INCOMPLETE: missing source {rel}", file=sys.stderr)
            return 1
        dst = vendor_dir / name
        if dst.is_file() and dst.read_bytes() != src.read_bytes():
            print(f"SYNC-DRIFT: vendored {name} differs from source; --sync-vendor "
                  f"refuses to overwrite silently", file=sys.stderr)
            return 1
        if not dst.is_file():
            shutil.copyfile(src, dst)
    for key, (served_rel, src_rel) in SERVED_OF.items():
        src = source / src_rel
        if not src.is_file():
            print(f"SOURCE-INCOMPLETE: missing source {src_rel}", file=sys.stderr)
            return 1
        dst = root / served_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.is_file() and dst.read_bytes() != src.read_bytes():
            print(f"SYNC-DRIFT: served {key} differs from source {src_rel}", file=sys.stderr)
            return 1
        if not dst.is_file():
            shutil.copyfile(src, dst)
    print(f"SYNCED {len(SOURCE_OF)} vendored artifacts + {len(SERVED_OF)} served figures "
          f"byte-identically from {source.name}")
    return write_pins(vendor_dir, root, source_head(source))


def verify_vendor(source: pathlib.Path, vendor_dir: pathlib.Path, root: pathlib.Path) -> int:
    """Byte-for-byte proof that the vendored receipts and served figures still match the
    audit repo. When that local-only repo is absent, say so and defer to --check."""
    if source is None or not source.is_dir():
        print(f"SKIP: source audit repo not present ({source}); the vendored snapshots are "
              f"the published evidence, --check still verifies them internally")
        return 0
    bad = []
    for name, rel in SOURCE_OF.items():
        src, dst = source / rel, vendor_dir / name
        if not src.is_file():
            bad.append(f"VERIFY-SOURCE-MISSING: {rel}")
        elif not dst.is_file():
            bad.append(f"VERIFY-VENDOR-MISSING: {name}")
        elif src.read_bytes() != dst.read_bytes():
            bad.append(f"VERIFY-DRIFT: {name} != source {rel}")
    for key, (served_rel, src_rel) in SERVED_OF.items():
        src, dst = source / src_rel, root / served_rel
        if not src.is_file():
            bad.append(f"VERIFY-SOURCE-MISSING: {src_rel}")
        elif not dst.is_file():
            bad.append(f"VERIFY-SERVED-MISSING: {dst}")
        elif src.read_bytes() != dst.read_bytes():
            bad.append(f"VERIFY-DRIFT: served {key} != source {src_rel}")
    if bad:
        for b in bad:
            print(b, file=sys.stderr)
        return 1
    print(f"VERIFY-VENDOR: {len(SOURCE_OF)} vendored files + {len(SERVED_OF)} served figures "
          f"byte-identical to {source.name}@{source_head(source)[:12]}")
    return 0


# ---------------------------------------------------------------------------- integrity check
def download_cross(vend: pathlib.Path) -> dict:
    """The download receipt's own arithmetic, pinned as found.

    Its ``total_bytes`` field is not the sum of its per-file records: exactly one scan is
    counted twice. That discrepancy is the audit's, so it is published and pinned rather than
    quietly corrected -- and any *further* disagreement is a violation."""
    dl = read_json(vend / "download_receipts.json", "download_receipts.json", []) or {}
    files = dl.get("files") or {}
    total = sum(int(f.get("bytes") or 0) for f in files.values())
    receipt = int(dl.get("total_bytes") or 0)
    return {"n_files": len(files),
            "sum_of_file_bytes": total,
            "receipt_total_bytes": receipt,
            "delta_bytes": receipt - total,
            "single_file_bytes": sorted({int(f.get("bytes") or 0) for f in files.values()})}


def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _rndeq(a, b, nd: int) -> bool:
    """A figure prints `b` rounded to `nd` decimals; the receipt holds `a`."""
    x, y = _num(a), _num(b)
    return x is not None and y is not None and round(x, nd) == round(y, nd)


def _close(a, b, tol=1e-9) -> bool:
    x, y = _num(a), _num(b)
    return x is not None and y is not None and abs(x - y) <= tol


def _num_leaves(prefix: str, obj, out: dict):
    if isinstance(obj, dict):
        for k, v in obj.items():
            _num_leaves(f"{prefix}.{k}", v, out)
    else:
        x = _num(obj)
        if x is not None:
            out[prefix] = x


def _metrics_close(a, b, ignore=()) -> bool:
    """Every numeric leaf the two metric blocks share, equal to 1e-9. A mutant run reports a
    subset of the certified gate's metrics, so only the intersection is comparable; the floor
    keeps an empty intersection from counting as agreement. `ignore` drops leaves a re-locked
    threshold legitimately moves (the FAR is locked per arm, the ranking is what collapses)."""
    la, lb = {}, {}
    _num_leaves("m", a, la)
    _num_leaves("m", b, lb)
    shared = {k for k in set(la) & set(lb) if not any(k.endswith("." + i) for i in ignore)}
    return len(shared) >= 8 and all(_close(la[k], lb[k]) for k in shared)


def _run(rec: dict, name: str) -> dict:
    return (rec.get("runs") or {}).get(name) or {}


def _metrics(rec: dict, run: str, ranker: str) -> dict:
    return (_run(rec, run).get("metrics") or {}).get(ranker) or {}


def check_vendor(root: pathlib.Path, pages: tuple) -> int:
    """Everything a reader of the published pages is entitled to assume, re-derived from bytes."""
    vend = root / VEND_REL
    viol: list = []
    say = viol.append
    pin = read_json(vend / "pin.json", "pin.json", viol)
    man = read_json(vend / "fig_manifest.json", "fig_manifest.json", viol)
    # SHA256SUMS is a digest list, not JSON: it is read by sums_map, never read_json
    recs = {n: read_json(vend / n, n, viol) for n in
            RECEIPTS + LC_SCANS + PREFLIGHT + RANKED if n != "SHA256SUMS"}
    if pin is None or man is None or any(v is None for v in recs.values()):
        return report(viol, "nothing: pins or receipts unreadable")
    R = {n: recs[n] for n in RECEIPTS}
    g0, g1, g2, g3, g4 = (R["G0_env.json"], R["G1_pins.json"], R["G2_pointings.json"],
                          R["G3_ranker_physics.json"], R["G4_figures.json"])
    lc, m1, m2 = R["LC_leak_control.json"], R["M1_pin_tamper.json"], R["M2_pointing_collapse.json"]
    m3, m4, m5 = (R["M3_radec_scramble.json"], R["M4_multipointing_rfi.json"],
                  R["M5_blank_figure.json"])
    dl, ps = recs["download_receipts.json"], recs["pointings_splits.json"]
    bk, fs = recs["ranker_bakeoff.json"], recs["figures_summary.json"]
    sums = sums_map(vend / "SHA256SUMS")

    # ---- receipts still say what the audit shipped them saying
    for name in RECEIPTS:
        if R[name].get("status") != "PASS":
            say(f"GATE-STATUS: {name} status={R[name].get('status')!r}")
        bad = [c.get("name") for c in R[name].get("checks") or [] if c.get("ok") is not True]
        if bad:
            say(f"GATE-STATUS: {name} ships non-ok checks {bad}")
    if not re_head(pin.get("source_head")) or not re_head(man.get("source_head")):
        say("PIN-STALE: source_head is not a 40-hex commit")
    if pin.get("source_head") != man.get("source_head"):
        say("PIN-STALE: pin.json and fig_manifest.json name different source commits")
    if pin.get("source_local_only") is not True or man.get("source_local_only") is not True:
        say("PIN-STALE: source_local_only flag missing")

    # ---- pins over the vendored tree
    listed = {e.get("path"): e.get("sha256") for e in pin.get("files") or []}
    if list(listed) != sorted(listed):
        say("PIN-STALE: pin.json file list is not sorted")
    actual = {f.relative_to(vend).as_posix(): sha(f)
              for f in vend.rglob("*") if f.is_file() and f.name != "pin.json"}
    for p in sorted(set(listed) | set(actual)):
        if p not in actual:
            say(f"VEND-MISSING: {p} is pinned but absent")
        elif p not in listed:
            say(f"VEND-UNPINNED: {p} is present but not pinned")
        elif listed[p] != actual[p]:
            say(f"PIN-STALE: {p} bytes no longer match pin.json")
    if pin.get("tree_digest") != hashlib.sha256(
            "".join(listed[p] for p in sorted(listed)).encode()).hexdigest():
        say("PIN-STALE: tree_digest does not match the pinned file digests")
    for label, path, want in (("SHA256SUMS", vend / "SHA256SUMS", pin.get("sums_sha256")),
                              ("fig_manifest.json", vend / "fig_manifest.json",
                               pin.get("manifest_sha256"))):
        if path.is_file() and sha(path.read_bytes()) != want:
            say(f"PIN-STALE: {label} bytes no longer match the recorded digest")
    if pin.get("sums_pin_count") != len(sums):
        say(f"PIN-STALE: pin.json claims {pin.get('sums_pin_count')} SHA256SUMS lines, "
            f"the vendored text yields {len(sums)}")

    # ---- content binding: the facts the pages quote, hashed
    blob = facts_blob(vend)
    digest = facts_sha(blob)
    if digest != man.get("data_sha256"):
        say("FACT-DRIFT: receipt facts no longer match fig_manifest.json data_sha256")
    if digest != pin.get("data_sha256"):
        say("FACT-DRIFT: receipt facts no longer match pin.json data_sha256")

    # ---- served figures: bytes, geometry, receipt cross, audit pin
    floors = man.get("variance_floors") or {}
    man_figs = {f.get("key"): f for f in man.get("figures") or []}
    pin_figs = pin.get("served") or {}
    if set(man_figs) != {s["key"] for s in SPECS} or set(pin_figs) != set(man_figs):
        say(f"PIN-STALE: figure set mismatch manifest={sorted(man_figs)} pin={sorted(pin_figs)}")
    for spec in SPECS:
        key, served = spec["key"], root / "docs" / spec["served"]
        m, p = man_figs.get(key), pin_figs.get(key)
        if m is None or p is None:
            continue
        if m != p:
            say(f"PIN-STALE: {key} entry differs between fig_manifest.json and pin.json")
        if not served.is_file():
            say(f"FIG-MISSING: docs/{spec['served']}")
            continue
        raw = served.read_bytes()
        geom = png_geometry(served, key, viol) or {}
        if sha(raw) != m.get("sha256"):
            say(f"FIG-STALE-DATA: docs/{spec['served']} bytes no longer match its pin")
        if len(raw) != m.get("size_bytes"):
            say(f"FIG-STALE-DATA: docs/{spec['served']} is {len(raw)} B, pin says "
                f"{m.get('size_bytes')} B")
        if geom.get("pixels") != m.get("pixels") or geom.get("ihdr") != m.get("ihdr"):
            say(f"FIG-STALE-DIMS: docs/{spec['served']} is {geom.get('pixels')} "
                f"{geom.get('ihdr')}, pin says {m.get('pixels')} {m.get('ihdr')}")
        if geom.get("ihdr") and m.get("g4_shape") != [geom["ihdr"]["height"],
                                                      geom["ihdr"]["width"], 3]:
            say(f"FIG-STALE-DIMS: {key} recorded shape {m.get('g4_shape')} is not the "
                f"IHDR geometry {[geom['ihdr']['height'], geom['ihdr']['width'], 3]}")
        if _num(m.get("size_bytes")) is None or m["size_bytes"] < _num(man.get("min_bytes") or 0):
            say(f"FIG-INSUFFICIENT: {key} {m.get('size_bytes')} B < min_bytes "
                f"{man.get('min_bytes')}")
        for got, floor_key, floor in ((m.get("g4_pixel_std"), "pixel_std",
                                       floors.get("pixel_std")),
                                      (m.get("g4_rows_nonzero_variance"),
                                       "rows_with_nonzero_variance",
                                       floors.get("rows_with_nonzero_variance")),
                                      (m.get("g4_unique_pixel_values"), "unique_pixel_values",
                                       floors.get("unique_pixel_values"))):
            if _num(got) is None or _num(floor) is None or got < floor:
                say(f"FIG-INSUFFICIENT: {key} {floor_key}={got} below the receipt floor {floor}")
        if not _close(m.get("g4_bytes"), m.get("size_bytes")) or \
           not _close(m.get("g4_summary_bytes"), m.get("size_bytes")):
            say(f"FIG-RECEIPT-CROSS: {key} served bytes != G4 on-disk/summary bytes "
                f"({m.get('g4_bytes')}/{m.get('g4_summary_bytes')})")
        if m.get("g4_digest_verified") is not True:
            say(f"FIG-RECEIPT-CROSS: {key} was not digest-and-path verified by G4")
        pinned_sums = sums.get(spec["src"])
        if m.get("sums_sha256") != pinned_sums or pinned_sums != m.get("sha256"):
            say(f"FIG-SUMS-CROSS: {key} served digest, its pin and the audit SHA256SUMS "
                f"entry for {spec['src']} disagree")
    if man.get("receipt_status") != g4.get("status") or man.get("min_bytes") != g4.get("min_bytes") \
            or man.get("seed") != g4.get("seed"):
        say("FIG-RECEIPT-CROSS: fig_manifest.json header no longer matches G4_figures.json")

    # ---- pointing governance: one answer across three receipts
    ps_splits, ps_band = ps.get("splits") or {}, ps.get("band") or {}
    if g2.get("split_channel_counts") != {k: (v or {}).get("n_channels")
                                          for k, v in ps_splits.items()}:
        say("CROSS-SPLITS: G2 split_channel_counts != pointings_splits.json counts")
    n_split = sum(int((v or {}).get("n_channels") or 0) for v in ps_splits.values())
    if n_split + int(ps.get("n_channels_guarded") or 0) != ps_band.get("nchans") or \
            ps.get("n_channels_total") != ps_band.get("nchans"):
        say(f"CROSS-BAND: splits {n_split} + guards {ps.get('n_channels_guarded')} != "
            f"nchans {ps_band.get('nchans')}")
    if any(v for v in (g2.get("split_overlap") or {}).values()):
        say(f"CROSS-OVERLAP: G2 reports non-empty split overlap {g2.get('split_overlap')}")
    g2_pairs = chk_value(g2, "pointing_separations_exceed_0p5_deg").get("pairwise_deg") or {}
    ps_pairs = ps.get("pairwise_pointing_separations_deg") or {}
    min_sep = min(ps_pairs.values()) if ps_pairs else None
    if not ps_pairs or g2_pairs != ps_pairs:
        say(f"CROSS-MINSEP: G2 {sorted(g2_pairs)} and pointings_splits {sorted(ps_pairs)} "
            f"disagree on pairwise separations")
    for label, val in (("G2", g2.get("min_pointing_separation_deg")),
                       ("G3", g3.get("min_pairwise_pointing_separation_deg")),
                       ("bakeoff", bk.get("min_pairwise_pointing_separation_deg")),
                       ("bakeoff artifact", bk.get("artifact_min_pairwise_pointing_separation_deg"))):
        if not _close(val, min_sep):
            say(f"CROSS-MINSEP: {label} separation {val} != pointings_splits {min_sep}")
    rule = float((ps.get("rules") or {}).get("min_separation_deg") or 0)
    if min_sep is None or min_sep <= rule:
        say(f"CROSS-MINSEP: minimum separation {min_sep} does not clear the {rule} deg rule")
    declared = chk_value(g2, "at_least_two_distinct_pointings").get("declared") or []
    n_pts = len(ps.get("pointings") or {})
    if sorted(declared) != sorted(ps.get("pointings") or {}) or \
            g2.get("n_distinct_pointings") != n_pts or \
            g2.get("n_scans") != len(ps.get("pointing_of_scan") or {}):
        say(f"CROSS-POINTINGS: G2 and pointings_splits.json disagree on pointing identity")
    if g2.get("clock_free_rebuild_byte_identical") is not True:
        say("CROSS-G2: the pointing rebuild is not byte-identical without a clock")
    if not all((w or {}).get("finite_fraction") == 1.0 for w in g2.get("waterfall") or []):
        say("CROSS-G2: a waterfall scan carries non-finite samples")

    # ---- the frozen deployment and the gate agree on every number the pages quote
    for rk in ("baseline", "pointing"):
        b, a = (bk.get("rankers") or {}).get(rk) or {}, \
               (g3.get("test_metrics") or {}).get(rk) or {}
        for key in ("auc_test", "auc_test_localized_vs_slew_persistent",
                    "auc_test_vs_real_rfi_only", "retention", "slew_persistent_rejection",
                    "test_far", "test_far_real_rfi", "test_far_slew_persistent",
                    "threshold", "val_far"):
            if key in b and not _close(b[key], a.get(key)):
                say(f"CROSS-G3-BK: {rk}.{key} bakeoff={b[key]} G3={a.get(key)}")
    if bk.get("weights") != g3.get("weights") or \
            bk.get("pointing_feature_names") != (g3.get("weights") or {}).get("features"):
        say("CROSS-G3-BK: the bakeoff weight vector/features != G3 weights/features")
    if g3.get("candidate_counts") != bk.get("counts"):
        say(f"CROSS-COUNTS: G3 candidate_counts {g3.get('candidate_counts')} != bakeoff counts")
    if g3.get("injection_counts_per_split") != bk.get("injection_counts_per_split") or \
            g3.get("quiet_channels_per_split") != bk.get("quiet_channels_per_split"):
        say("CROSS-COUNTS: G3 injection/quiet-channel counts != bakeoff counts")
    if g3.get("far_lock_rule") != bk.get("far_lock_rule") or \
            g3.get("target_val_far") != bk.get("target_val_far") or \
            g3.get("max_test_far") != bk.get("max_test_far") or g3.get("seed") != bk.get("seed"):
        say("CROSS-FAR-RULE: G3 and the bakeoff disagree on the FAR lock rule, targets or seed")

    # ---- the FAR lock: calibration FAR is exactly zero, only test FAR is measured
    lock = g3.get("locked_thresholds") or {}
    if _close((lock.get("baseline") or {}).get("threshold"),
              (lock.get("pointing") or {}).get("threshold")):
        say("FAR-LOCK: both rankers locked the same threshold")
    for rk in ("baseline", "pointing"):
        m, e = (g3.get("test_metrics") or {}).get(rk) or {}, lock.get(rk) or {}
        if not _close(m.get("val_far"), 0.0) or not _close(e.get("val_far"), 0.0):
            say(f"FAR-LOCK: {rk} calibration FAR {m.get('val_far')} is not zero")
        if _num(e.get("threshold")) is None or not _close(e.get("threshold"), m.get("threshold")):
            say(f"FAR-LOCK: {rk} locked threshold {e.get('threshold')} != measured {m.get('threshold')}")
        if _num(e.get("val_negatives")) != 49 or \
                not _close(e.get("val_far_target"), g3.get("target_val_far")):
            say(f"FAR-LOCK: {rk} calibration set {e.get('val_negatives')} negatives at target "
                f"{e.get('val_far_target')} != {g3.get('target_val_far')}")
        if (_num(m.get("test_far")) if _num(m.get("test_far")) is not None else 9) \
                > (_num(g3.get("max_test_far")) or 0):
            say(f"FAR-LOCK: {rk} test FAR {m.get('test_far')} exceeds max_test_far "
                f"{g3.get('max_test_far')}")
        if (_num(e.get("val_far_resolution")) or 0) < (_num(g3.get("target_val_far")) or 0):
            say(f"FAR-LOCK: {rk} val_far_resolution {e.get('val_far_resolution')} is below the "
                f"target {g3.get('target_val_far')}: the k=0 rule is no longer the reason")
        if e.get("threshold_source") != "val_calibration":
            say(f"FAR-LOCK: {rk} threshold was not calibrated on validation")

    # ---- the claims the pages put in words
    gap, rg = g3.get("auc_gap") or {}, g3.get("retention_gain") or {}
    bm = (g3.get("test_metrics") or {}).get("baseline") or {}
    pm = (g3.get("test_metrics") or {}).get("pointing") or {}
    for label, mkey in (("test", "auc_test"),
                        ("localized_vs_slew_persistent", "auc_test_localized_vs_slew_persistent"),
                        ("localized_vs_real_RFI", "auc_test_vs_real_rfi_only")):
        want = round((pm.get(mkey) or 0) - (bm.get(mkey) or 0), 6)
        if _num(gap.get(label)) is None or abs(gap[label] - want) > 5e-7:
            say(f"CROSS-AUCGAP: auc_gap.{label}={gap.get(label)} but pointing-baseline={want}")
    for scope, mkey in (("test", "retention"), ("pooled", "pooled_retention")):
        want = round((pm.get(mkey) or 0) - (bm.get(mkey) or 0), 6)
        if _num(rg.get(scope)) is None or abs(rg[scope] - want) > 5e-7:
            say(f"CROSS-RETENTION: retention_gain.{scope}={rg.get(scope)} but "
                f"pointing-baseline={want}")

    # ---- figure payloads re-checked against the numbers printed inside them
    f2, f3 = fs.get("fig2") or {}, fs.get("fig3") or {}
    for key in ("baseline", "pointing"):
        blk, m = f2.get(key) or {}, (g3.get("test_metrics") or {}).get(key) or {}
        for fk, mk in (("threshold", "threshold"), ("test_far", "test_far"),
                       ("retention", "retention"),
                       ("auc_test_localized_vs_slew_persistent",
                        "auc_test_localized_vs_slew_persistent"),
                       ("slew_persistent_rejection", "slew_persistent_rejection")):
            if fk in blk and not _rndeq(blk[fk], m.get(mk), 6):
                say(f"CROSS-FIG2: printed fig2.{key}.{fk}={blk[fk]} != measured {m.get(mk)}")
    cond = (("clean", pm), ("baseline_clean_sky", bm),
            ("structure_erased", _metrics(m3, "erase", "pointing")),
            ("inert_relabel", _metrics(m3, "identity", "pointing")))
    for label, m in cond:
        blk = f3.get(label) or {}
        for fk, mk in (("auc_test", "auc_test"),
                       ("auc_test_localized_vs_slew_persistent",
                        "auc_test_localized_vs_slew_persistent"),
                       ("retention", "retention"), ("test_far", "test_far")):
            if fk in blk and not _rndeq(blk[fk], m.get(mk), 4):
                say(f"CROSS-FIG3: printed fig3.{label}.{fk}={blk[fk]} != measured {m.get(mk)}")
    if (f3.get("clean") or {}).get("n_pointings_used") != n_pts or \
            (f3.get("structure_erased") or {}).get("n_pointings_used") != 1 or \
            (f3.get("structure_erased") or {}).get("distinct_n_pointings_in_test_clusters") != [1]:
        say("CROSS-FIG3: the printed pointing counts do not show 3 pointings collapsing to 1")
    if f3.get("inert_matches_clean") is not True or \
            not _close(f3.get("erased_within_of_baseline"), 0.0):
        say("CROSS-FIG3: the erase/inert controls are not the certified pair")
    g4_paths = {m.get("path") for m in g4.get("figures") or []}
    if g4_paths != set(SRC_FIG.values()) or \
            [m.get("path") for m in fs.get("figures") or []] != list(SRC_FIG.values()):
        say(f"CROSS-G4: figure path set mismatch receipt={sorted(g4_paths)}")

    # ---- the five mutant arms still bite, and the certified controls still pass
    if m1.get("G1_rc_under_tamper") != 1 or m1.get("G1_rc_after_restore") != 0:
        say(f"MUTANT-M1: G1 rc map {m1.get('G1_rc_under_tamper')}/"
            f"{m1.get('G1_rc_after_restore')} != 1/0")
    tgt = m1.get("target") or {}
    tname = (tgt.get("file") or "").split("/")[-1]
    if tgt.get("sha256") != (dl.get("files") or {}).get(tname, {}).get("sha256") or \
            tgt.get("sha256") != sums.get(tgt.get("file")):
        say("CROSS-M1: the tampered blob's recorded digest is neither the download receipt's "
            "nor the SHA256SUMS entry for that file")
    flip = chk_value(m1, "byte_flipped_in_pinned_blob")
    if flip.get("file") != tgt.get("file") or flip.get("offset") != tgt.get("byte_offset"):
        say("CROSS-M1: the flip location and the recorded target disagree")
    if "restore" not in str(m1.get("mode") or ""):
        say("CROSS-M1: the tamper mode does not name a restore, so the audit tree could stay dirty")

    if m2.get("G2_rc_clean") != 0 or m2.get("G2_rc_under_mutation") != 1:
        say(f"MUTANT-M2: G2 rc map {m2.get('G2_rc_under_mutation')}/"
            f"{m2.get('G2_rc_clean')} != 1/0")
    if sorted(m2.get("failed_checks_under_mutation") or []) != [
            "at_least_two_distinct_pointings", "declared_pointings_match_recomputation",
            "guard_gaps_lie_between_their_splits", "pointing_separations_exceed_0p5_deg",
            "zero_channel_overlap_across_splits"]:
        say(f"MUTANT-M2: collapsed check set {m2.get('failed_checks_under_mutation')}")
    collapse = chk_value(m2, "mutant_collapses_pointings_and_leaks_a_channel")
    p0 = (ps.get("pointings") or {}).get("P0") or {}
    if collapse.get("collapsed_to") != [p0.get("ra_deg"), p0.get("dec_deg")]:
        say(f"CROSS-M2: collapse target {collapse.get('collapsed_to')} is not P0's own "
            f"coordinates {[p0.get('ra_deg'), p0.get('dec_deg')]}")
    train_lo = ((ps_splits.get("train") or {}).get("header_chan_index_range") or [None])[0]
    if collapse.get("injected_train_channel") != train_lo:
        say(f"CROSS-M2: the leaked channel {collapse.get('injected_train_channel')} is not the "
            f"first train channel {train_lo}")
    if not str(m2.get("mutant_artifact") or "").startswith("scratch/"):
        say(f"MUTANT-M2: mutant artifact {m2.get('mutant_artifact')} is not scratch-only")

    rc3 = m3.get("G3_rc") or {}
    if rc3 != {"clean": 0, "identity": 0, "inert": 0, "erase": 1, "random": 1}:
        say(f"MUTANT-M3: G3 rc map {rc3} != clean/identity/inert 0, erase/random 1")
    if not _metrics_close(_metrics(m3, "erase", "pointing"), _metrics(m3, "erase", "baseline"),
                          ignore=("threshold",)):
        say("MUTANT-M3: erasing RA/Dec did not collapse the pointing ranker onto SNR-only")
    for run in ("identity", "inert"):
        if not _metrics_close(_metrics(m3, run, "pointing"), _metrics(m3, "clean", "pointing"),
                              ignore=("threshold",)):
            say(f"MUTANT-M3: relabel {run} changed the pointing ranker's metrics")
    if not _metrics_close(_metrics(m3, "clean", "pointing"), pm) or \
            not _metrics_close(_metrics(m3, "clean", "baseline"), bm):
        say("MUTANT-M3: the clean mutant run no longer reproduces the frozen deployment")
    if _metrics_close(_metrics(m3, "erase", "pointing"), _metrics(m3, "clean", "pointing")):
        say("MUTANT-M3: the erase arm is inert, it matches the clean run")
    if m3.get("seed") != g3.get("seed") or not _close(
            _run(m3, "clean").get("min_sep_deg"), min_sep) or \
            len(_run(m3, "clean").get("pointing_groups_used") or {}) != n_pts or \
            len(_run(m3, "erase").get("pointing_groups_used") or {}) != 1:
        say("MUTANT-M3: the ablation is not the same protocol as the certified gate")
    if (_num(_metrics(m3, "random", "pointing").get("pooled_retention")) or 9) >= \
            (_num(_metrics(m3, "clean", "pointing").get("pooled_retention")) or 0):
        say("MUTANT-M3: a random coordinate scramble cost the pointing ranker no retention")
    perm = m3.get("permutations") or {}
    nscan = g2.get("n_scans")
    if perm.get("identity") != list(range(nscan)) or perm.get("erase") != [0] * nscan or \
            any(sorted(perm.get(k) or []) != list(range(nscan)) for k in ("inert", "random")) or \
            perm.get("inert") == perm.get("identity") or perm.get("random") == perm.get("identity"):
        say(f"MUTANT-M3: permutation set {perm} is not identity/erase/inert/random over "
            f"{nscan} scans")

    rc4 = m4.get("G3_rc") or {}
    if rc4 != {"clean": 0, "penalty_off": 1, "strong": 1}:
        say(f"MUTANT-M4: G3 rc map {rc4} != clean 0, penalty_off/strong 1")
    if not _metrics_close(_metrics(m4, "penalty_off", "pointing"),
                          _metrics(m4, "penalty_off", "baseline"), ignore=("threshold",)):
        say("MUTANT-M4: zeroing the n_pointings penalty did not collapse pointing onto SNR-only")
    sab = chk_value(m4, "pointing_penalty_sabotage_collapses_ranker")
    pw, feats = sab.get("penalty_weights") or [], sab.get("features") or []
    if feats != (bk.get("pointing_feature_names") or []) or len(pw) != len(feats) + 1 or \
            pw[1] != 0.0 or not any(w != 0.0 for w in pw):
        say(f"MUTANT-M4: sabotage weights {pw} on {feats} are not 'n_pointings zeroed, rest kept'")
    if not _metrics_close(sab.get("collapsed_pointing_metrics"),
                          _metrics(m4, "penalty_off", "pointing"), ignore=("threshold",)):
        say("MUTANT-M4: the sabotage receipt's collapsed metrics != the penalty_off run")
    if not _metrics_close(_metrics(m4, "clean", "pointing"), pm):
        say("MUTANT-M4: the clean run no longer reproduces the certified pointing ranker")
    if (_num(_metrics(m4, "strong", "pointing").get("auc_test")) or 0) < 0.999999 or \
            (_num(_metrics(m4, "strong", "baseline").get(
                "auc_test_localized_vs_slew_persistent")) or 1) >= 0.5:
        say("MUTANT-M4: under extreme interference the pointing ranker is not perfect while "
            "SNR-only is below chance")
    snr = chk_value(m4, "injected_interferer_SNR_range_recorded")
    if snr.get("persistent") != m4.get("persist_z_requested") or \
            snr.get("persistent") != [1600.0, 3600.0] or \
            (_num(snr.get("brightness_ratio_min")) or 0) < 5.0 or \
            chk_value(m4, "snr_only_ranks_bright_RFI_above_sky_signals").get("snr_only_auc") \
            != _num(_metrics(m4, "strong", "baseline").get(
                "auc_test_localized_vs_slew_persistent")):
        say(f"MUTANT-M4: strong-arm injection record {snr} is not the 1600-3600 SNR band at "
            f"brightness >= 5x, or the SNR-only AUC is not the measured one")
    span = chk_value(m4, "slew_persistent_RFI_spans_all_three_pointings")
    if span.get("persistent_injections_by_distinct_pointings") != {"3": span.get("injected_persistent")} or \
            span.get("test_persistent_clusters_n_pointings") != [3] or not span.get("injected_persistent"):
        say(f"MUTANT-M4: injected interferers {span} do not span all three pointings")
    if chk_value(m4, "sabotage_is_score_only_not_injection") != {
            "injection_counts_per_split": bk.get("injection_counts_per_split"),
            "min_sep_deg": min_sep} or \
            chk_value(m4, "extreme_injection_changes_only_persistence_not_placement").get(
                "counts") != bk.get("counts"):
        say("MUTANT-M4: the mutants changed injections/placement, not just the score")

    if (m5.get("G4_rc_blank"), m5.get("G4_rc_clean"), m5.get("G4_rc_stale_pin"),
            m5.get("G4_rc_stale_pin_control")) != (1, 0, 1, 0):
        say(f"MUTANT-M5: G4 rc map blank={m5.get('G4_rc_blank')} clean={m5.get('G4_rc_clean')} "
            f"stale={m5.get('G4_rc_stale_pin')} control={m5.get('G4_rc_stale_pin_control')}")
    if sorted(m5.get("failed_checks_blank") or []) != ["figures_have_non_uniform_pixel_variance"]:
        say(f"MUTANT-M5: blank-arm failures {m5.get('failed_checks_blank')}")
    if sorted(m5.get("failed_checks_stale_pin") or []) != ["figures_pinned_in_SHA256SUMS"]:
        say(f"MUTANT-M5: stale-pin-arm failures {m5.get('failed_checks_stale_pin')}")
    m5c = {c.get("name"): c for c in m5.get("checks") or []}
    for name in ("clean_control_G4_passes", "uniform_blank_png_written_above_20KiB",
                 "G4_exits_nonzero_on_blank_figure", "G4_flags_non_uniform_pixel_variance_only",
                 "stale_pin_control_passes", "figure_payload_byte_flipped_in_scratch_copy",
                 "G4_exits_nonzero_on_stale_figure_pin", "tracked_payload_untouched_by_mutant"):
        if name not in m5c or not m5c[name].get("ok"):
            say(f"MUTANT-M5: check {name!r} absent or not ok")
    for label in ("blank_figure", "mutant_summary", "clean_control_receipt",
                  "stale_pin_control_receipt"):
        if not str(m5.get(label) or "").startswith("scratch/"):
            say(f"MUTANT-M5: {label}={m5.get(label)} is not scratch-only")

    # ---- leak control: the scanner's own arithmetic
    clean_scan = recs["_lc_clean_scan.json"]
    probe_scan = recs["_lc_probe_scan.json"]
    lc_g1 = recs["_leakscan_G1.json"]
    n_clean = lc.get("clean_scan_files")
    if not lc.get("clean_scan_files") or any(r.get("files_scanned") != n_clean for r in
                                             (clean_scan, lc_g1)) or \
            (g1.get("leak_scan") or {}).get("files_scanned") != n_clean:
        say(f"CROSS-LC: clean-scan file counts disagree ({n_clean}, "
            f"{clean_scan.get('files_scanned')}, {lc_g1.get('files_scanned')}, "
            f"{(g1.get('leak_scan') or {}).get('files_scanned')})")
    if probe_scan.get("files_scanned") != (n_clean or 0) + 1:
        say(f"CROSS-LC: the probe scan covered {probe_scan.get('files_scanned')} files, "
            f"expected {n_clean} + the probe")
    hits = probe_scan.get("hits") or []
    if probe_scan.get("hit_count") != len(hits) or \
            probe_scan.get("pattern_ids_seen") != sorted(lc.get("probe_pattern_ids") or []) or \
            any("<LEAK>" not in str(h.get("masked_line") or "") for h in hits) or \
            chk_value(lc, "scanner_rejects_probe").get("hit_count") != len(hits) or \
            chk_value(lc, "scanner_rejects_probe").get("rc") != 1 or \
            chk_value(lc, "tree_clean_after_cleanup") != {"hit_count": 0, "rc": 0}:
        say(f"CROSS-LC: probe hit counts {probe_scan.get('hit_count')} vs {len(hits)}")
    probe = lc.get("probe_file")
    if not probe or chk_raw(lc, "probe_planted") != probe or \
            chk_raw(lc, "probe_deleted_in_finally") != probe or \
            any(h.get("path") != probe for h in hits) or \
            lc.get("checks") is None or \
            sorted({h.get("pattern_id") for h in hits}) != sorted(lc.get("probe_pattern_ids") or []) or \
            chk_raw(lc, "probe_path_flagged") != sorted({h.get("pattern_id") for h in hits}):
        say(f"CROSS-LC: the probe {probe!r} is not the file the scanner flagged "
            f"({sorted({h.get('pattern_id') for h in hits})})")
    if (g1.get("leak_scan") or {}).get("hit_count") != 0 or lc_g1.get("hit_count") != 0:
        say("CROSS-LC: the audit tree's own leak scan is not clean")

    # ---- the audit's own pin gate
    if g1.get("pin_count") != len(sums) or pin.get("sums_pin_count") != len(sums) or \
            not g1.get("pin_groups"):
        say(f"CROSS-G1: pin count {g1.get('pin_count')} vs {len(sums)} vendored SHA256SUMS lines")
    if sum((g1.get("pin_groups") or {}).values()) != g1.get("pin_count"):
        say(f"CROSS-G1: pin groups {g1.get('pin_groups')} do not sum to {g1.get('pin_count')}")
    if g1.get("sha256sum_c") != {"mismatches": [], "ok_lines": g1.get("pin_count"), "rc": 0} or \
            g1.get("leak_scan") != {"files_scanned": lc.get("clean_scan_files"), "hit_count": 0}:
        say(f"CROSS-G1: rehash state {g1.get('sha256sum_c')} / leak scan {g1.get('leak_scan')}")
    if g1.get("sha256sums_created") is not False:
        say("CROSS-G1: the audit reports it created SHA256SUMS rather than verifying it")

    # ---- G0 hardware and the download arithmetic the pages have to disclose
    if len(g0.get("gpus") or []) != (g0.get("torch") or {}).get("device_count") or \
            len({(g or {}).get("name") for g in g0.get("gpus") or []}) != 1:
        say(f"CROSS-G0: GPU census {len(g0.get('gpus') or [])} vs "
            f"{(g0.get('torch') or {}).get('device_count')}")
    if g0.get("nvidia_smi_driver") != (g0.get("gpus") or [{}])[0].get("driver_version") or \
            g0.get("cuda_visible_devices_env") is not None:
        say("CROSS-G0: driver or CUDA_VISIBLE_DEVICES state contradicts the probe")
    if (g0.get("torch") or {}).get("device_count") != 2:
        say("CROSS-G0: the certified run did not have both GPUs")
    dlx = download_cross(vend)
    if dlx["n_files"] != g2.get("n_scans"):
        say(f"DOWNLOAD-CROSS: the download receipt lists {dlx['n_files']} files, not the "
            f"{g2.get('n_scans')} scans the pointings receipt counts")
    for name, meta in (dl.get("files") or {}).items():
        if sums.get("data/" + name) != meta.get("sha256"):
            say(f"CROSS-SUMS-DATA: download digest for {name} is not the SHA256SUMS entry")
    if dlx["delta_bytes"] != 0 and dlx["delta_bytes"] not in dlx["single_file_bytes"]:
        say(f"DOWNLOAD-CROSS: total_bytes and the per-file records differ by "
            f"{dlx['delta_bytes']} B, which is no longer one recorded scan's size")
    pin_dl = pin.get("download_cross") or {}
    if pin_dl and pin_dl != dlx:
        say(f"DOWNLOAD-CROSS: the pinned arithmetic {pin_dl} no longer matches the receipt {dlx}")

    # ---- the published pages: every load-bearing numeral, in the text itself
    base = ("1.119999", "0.970339", "0.495763", "0.3125", "1.631 GiB", "local-only")
    per_page = {
        0: base + ("no git remote",),
        1: base + ("1751123900", "9.84618", "-1.064843", "0.016949",
                   "./harness/docs_gate.sh --sync-commensal",
                   "--mutant-figure-byte-commensal", "--mutant-figure-data-commensal",
                   "--mutant-pin-stale-commensal", "--mutant-fact-drift-commensal",
                   "--mutant-g4-cross-commensal"),
    }
    for i, page in enumerate(pages):
        path = root / "docs" / page
        if not path.is_file():
            say(f"PAGE-MISSING: docs/{page}")
            continue
        text = path.read_text(encoding="utf-8")
        if "github.com" in text.lower():
            say(f"PAGE-URL: docs/{page} cites a repository URL, but the audit source is "
                f"local-only and is cited by content")
        for sibling in pages:
            if sibling != page and sibling not in text:
                say(f"PAGE-TRACK: docs/{page} does not link its sibling track {sibling}")
        want = list(per_page[i])
        if pin:
            want.append(str(pin.get("source_head")))
        if man:
            want.append(str(man.get("data_sha256"))[:12])
        for lit in want:
            if lit not in text:
                say(f"PAGE-FACT: docs/{page} does not quote {lit!r}")
    if len(set(pages)) != len(pages) or not pages:
        say("PAGE-TRACK: two tracks expected")

    return report(viol, (f"{len(listed)} vendored files, {len(man_figs)} figure pins, "
                         f"data_sha256={str(man.get('data_sha256'))[:12]}, "
                         f"source_head={str(pin.get('source_head'))[:12]} local-only"))


def re_head(value) -> bool:
    """A git commit id: 40 lowercase hex, nothing else."""
    return isinstance(value, str) and len(value) == 40 and all(
        c in "0123456789abcdef" for c in value)


def report(viol: list, ok_subject: str) -> int:
    for v in viol:
        print(v, file=sys.stderr)
    if viol:
        print(f"CHECK-FAIL {TOOL}: {len(viol)} violation(s)", file=sys.stderr)
        return 1
    print(f"CHECK-OK {TOOL}: {ok_subject}")
    return 0


PAGES = ("plain-english/commensal-pointing-rfi-ranker.md",
         "engineering/commensal-pointing-rfi-ranker.md")


def main() -> int:
    ap = argparse.ArgumentParser(prog=TOOL, description=__doc__.splitlines()[0])
    ap.add_argument("--source", default=SOURCE_DEFAULT,
                    help="local-only audit repository (no remote; cited by content)")
    ap.add_argument("--root", default=".", help="pages repository root (default: cwd)")
    ap.add_argument("--sync-vendor", action="store_true")
    ap.add_argument("--verify-vendor", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    source = pathlib.Path(a.source).expanduser()
    if a.sync_vendor:
        return sync_vendor(source, root)
    if a.verify_vendor:
        return verify_vendor(source, root / VEND_REL, root)
    if a.check:
        return check_vendor(root, PAGES)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
