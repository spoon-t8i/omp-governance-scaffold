#!/usr/bin/env python3
"""seti_far_vendor.py - vendored receipts and pinned figure pixels for the SETI broadband / pulse-train FAR-locked bake-off.

Why this exists: the published pages (`docs/plain-english/seti-broadband-far-bakeoff.md`,
`docs/engineering/seti-broadband-far-bakeoff.md`) quote held-out false-alarm rates, recalls,
ROC-AUCs, locked thresholds, filterbank header values and one averaging-cliff drop, and serve three
PNGs rendered in a different repository. That repository has no git remote, so there is no public
URL this site could re-derive a numeral from; a page that still prints `0.017263` after its receipt
stopped yielding it is a finding, so the receipts the numerals came from are vendored here and three
digests bind the served pixels to them:

* `run/receipts/{G0_env,G1_pins,G2_splits,G3_bakeoff_physics,G4_figures,LC_leak_control}.json`,
  `run/receipts/M{1..5}_*.json` and
  `run/preflight/{SHA256SUMS,download_receipts.json}` are copied verbatim (host paths scrubbed when
  `src/tools/vendor_scrub.py` is reachable) into `harness/vendor/seti_far/`. `G1_pins.json` is
  vendored because the pages quote the pin manifest's own digest: `sha256(SHA256SUMS)` is recomputed
  here and must equal G1's `manifest_sha256` (`SUMS-MANIFEST-CROSS`), so the manifest stays pinned
  even though the two filterbank blobs (never vendored) are not on disk.
* `download_receipts.json` carries the endpoints, HTTP statuses, filterbank headers and byte sizes,
  so it is vendored too: per entry `http_status` must be 200, `local_bytes` must equal
  `content_length`, `bytes_streamed` and the header's own `file_bytes`, `sha256_streamed` must equal
  `sha256_verified` and the `data/<name>` line of `SHA256SUMS`, and `total_local_bytes` must be the
  sum over entries, inside `budget_bytes`, with `budget_used_pct` that ratio (`DOWNLOAD-CROSS`). The
  `700,449,564 B` the pages print is then arithmetic over vendored bytes, not prose.
* `run/receipts/M{1..5}_*.json` are the audit's own sabotage runs, vendored so the pages can print
  what each trap measured (a leaky calibration's inflated FAR, a zero-DM trigger rate) without
  quoting prose: `MUTANT-CAUGHT` demands every one of them record `rc=0`, `caught=true`,
  `clock_free=true` and no failed check, i.e. the trap fired and the honest tree was restored.
* `pin.json` pins each vendored file's SHA-256 plus a tree digest, and names `source_head`: the audit
  repository is local-only (`git remote -v` prints nothing), so no remote URL is recorded anywhere.
* `fig_manifest.json` (`schema: "sbbfar/fig-manifest-v1"`) pins the served PNGs by pixel digest and
  records each one's IHDR width and height in `pixels`, so a page that prints a figure's geometry
  prints a receipted value rather than prose; and
  the receipt values they draw are kept in `data_sha256`: a canonical SHA-256 over the vendored G2
  and G3 fields, so a receipt edited after publication moves the digest and fails `FIG-STALE-DATA`
  without touching a pixel. `g4_binding` repeats what G4 records for each figure, and
  `FIG-RECEIPT-CROSS` fails when the two digests of the same bytes disagree; `FIG-SUMS-CROSS` fails
  when the audit manifest's `figs/` line disagrees. `FIG-STALE-DIMS` fails when the served IHDR
  geometry left the manifest, i.e. a differently-sized file was staged under a pinned name.
* FAR locking, split coverage and the cliff are arithmetic over vendored bytes, checked in both
  `sync_vendor` (refuse an inconsistent source) and `verify_vendor` (refuse a mutated snapshot):
    FAR-LOCK-CROSS    locked_thresholds == G3 checks threshold_frozen_<arm> for every arm
    FAR-RECOMPUTE-CROSS test_far == G3 checks npz_recompute_matches far_<arm>_recomputed
    FAR-CEILING       every held-out FAR <= far_test_ceiling, calibration target == far_target_val
    RECALL-RANGE      every FAR, recall and AUC lies in [0, 1] and repeats its own unit-interval
                      check, and the cnn-AUC check repeats the table's AUCs
    GUARD-GAP         32 blocks at each boundary, seconds == 32 * tile duration
    COVERAGE-EXACT    used + guard + tail blocks == total blocks, and the same over tiles
    OVERLAP-ZERO      every split tile-pair overlap is exactly zero, and the tile strides equal
                      their tile sizes, so no tile is read twice
    HEADER-CROSS      tsamp_s, foff_mhz, fch1_mhz, tobs_s, nchans and nsamples agree between G2's
                      split-time header read and the ingest receipt's download-time read, and
                      n_time * tsamp = block duration, freq_blocks * n_freq = nchans and
                      n_freq * |foff| = tile bandwidth close on them
    CLIFF-16x         the time-sweep drop equals 1x minus 16x recall for B and C in both arms; the
                      conv arm's drop is exactly zero, the cnn arm's is a collapse (B reaches 0.0),
                      the grid cell 16x1 repeats the sweep, and the cnn tone recall collapses at 16x
                      while the conv tone recall keeps at least half its 1x value
  A wrong numeral in a page is a FACT-DRIFT finding at the docs gate; a wrong value in a receipt, if
  the receipts stay mutually consistent, would not be caught here -- it needs the audit repository,
  which is why the pages say the audit is local-only and name `--sync-seti-far` as the re-pin path.

exit: 0 ok, 4 stale pins or a broken cross-pin, 5 a personal path survived, 3 source inconsistency
(SRC-INCONSISTENT) / missing source input (SRC-INCOMPLETE), 2 bad usage (--check with no manifest).
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import file_leaks, scrub_bytes  # noqa: E402  one rule set, one home of it
from six_pilot_vendor import scrub_str  # noqa: E402  the same rule set, applied to binary pixels

TOOL = "seti_far_vendor.py"
VEND_REL = "harness/vendor/seti_far"
ASSET_DIR = "assets/pilots"
# The audit's sabotage runs: each must record a trap that fired and an honest tree afterwards, so the
# pages can print what each trap measured instead of asserting it fired.
MUTANTS = ("M1", "M2", "M3", "M4", "M5")
MUTANT_FILES = ("M1_pin_tamper.json", "M2_temporal_leak.json", "M3_far_trap.json",
                "M4_zero_dm_trap.json", "M5_cliff_figure_trap.json")
RECEIPTS = ("G0_env.json", "G1_pins.json", "G2_splits.json", "G3_bakeoff_physics.json",
            "G4_figures.json", "LC_leak_control.json") + MUTANT_FILES
PREFLIGHT = ("SHA256SUMS", "download_receipts.json")
SPECS = {
    "fig1_signal_zoo_waterfalls.png": "figs/fig1_signal_zoo_waterfalls.png",
    "fig2_far_locked_bakeoff.png": "figs/fig2_far_locked_bakeoff.png",
    "fig3_averaging_cliff.png": "figs/fig3_averaging_cliff.png",
}
ARMS = ("cnn", "conv", "naive_zmax")
# The classes the averaging cliff is measured over; Z is a hard negative and is never averaged.
CLASSES = ("A", "B", "C")
# The G2/G3 fields every published numeral is derived from. A digest over these values, not over the
# served pixels: a receipt edited after publication moves it, a re-render does not.
FP_G2 = ("counts", "guard_gap_blocks", "header_meta", "overlaps")
FP_G3 = ("cliff", "far_target_val", "far_test_ceiling", "injection", "locked_thresholds",
         "model", "test_auc", "test_far", "test_recall", "tile", "val")


def sha(p) -> str:
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def png_dims(raw: bytes) -> tuple:
    """(width, height) from the PNG IHDR chunk, the same header any viewer sizes the figure from."""
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR" or len(raw) < 24:
        raise ValueError("served figure carries no IHDR header")
    return (int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big"))


def readsums(p):
    """SHA256SUMS -> {path: digest}; a malformed line is a finding, so it raises."""
    out = {}
    for ln in pathlib.Path(p).read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        digest, name = ln.split()
        if len(digest) != 64:
            raise ValueError(f"{p}: malformed manifest line: {ln[:80]}")
        out[name.strip()] = digest
    return out


def mutant_cross(recs: dict):
    """(ok, why) over the audit's mutant receipts: a trap that did not fire, or left the tree dirty,
    is not evidence that the pipeline is sabotable -- it is a broken trap."""
    for tag in MUTANTS:
        rec = recs[tag]
        if int(rec.get("rc", 1)) != 0:
            return False, f"MUTANT-CAUGHT {tag} receipt rc={rec.get('rc')}"
        if rec.get("gate") != tag or not rec.get("caught"):
            return False, f"MUTANT-CAUGHT {tag} gate={rec.get('gate')} caught={rec.get('caught')}"
        if not rec.get("clock_free"):
            return False, f"MUTANT-CAUGHT {tag} clock_free={rec.get('clock_free')}"
        bad = [c for c, v in rec["checks"].items() if isinstance(v, dict) and not v.get("ok", True)]
        if bad:
            return False, f"MUTANT-CAUGHT {tag} checks failed: {' '.join(sorted(bad))}"
    return True, ""


def g4_pin(g4: dict, name: str) -> dict:
    """What G4 records about one figure: the 16-hex digest prefix it pinned, the size and pixel
    variance it measured, and the floors it graded them against. The receipt stores a prefix, not a
    full digest, so every cross-check against it is a prefix comparison, never 64-hex equality."""
    stem = name[:-4] if name.endswith(".png") else name
    return {"sha256": g4["checks"][f"pinned_{stem}"]["sha256"],
            "size": int(g4["sizes"][f"figs/{name}"]),
            "pixel_std": float(g4["checks"][f"pixel_variance_{stem}"]["pixel_std"]),
            "size_min": int(g4["min_bytes"]),
            "pixel_std_min": float(g4["pixel_std_min"])}


CLIFF_G2 = ("guard_gap_blocks",)
CLIFF_G3 = ("far_target_val", "far_test_ceiling")


def data_payload(g3: dict, g2: dict, g4: dict) -> dict:
    """The receipt values the two pages print, in one canonical blob: split arithmetic and header
    values, the locked thresholds and the FAR-lock targets, the held-out recall/AUC/FAR table, the
    injection recipe the figures draw, the 1x/16x cliff recalls the cliff figure plots, and G4's own
    per-figure pins. `data_sha256` is a digest of this blob, so a receipt edited after publication
    moves the digest and fails `FIG-STALE-DATA` even though no pixel changed."""
    ts = g3["cliff"]["time_sweep"]["recall"]
    return {
        "G2": {k: g2[k] for k in FP_G2},
        "G3": {k: g3[k] for k in FP_G3},
        "HEADER": g2["header_meta"],
        "GUARD": {k: g2[k] for k in CLIFF_G2},
        "LOCK": {k: g3[k] for k in CLIFF_G3},
        "TILE": g3["tile"],
        "VAL": g3["val"],
        "CLIFF": {
            "far_target_val": g3["cliff"]["far_target_val"],
            "thresholding": g3["cliff"]["thresholding"],
            "time_factors": g3["cliff"]["time_sweep"]["factors"],
            "cnn_time_1x": {k: ts["1"][k]["cnn"] for k in CLASSES},
            "cnn_time_16x": {k: ts["16"][k]["cnn"] for k in CLASSES},
            "conv_time_1x": {k: ts["1"][k]["conv"] for k in CLASSES},
            "conv_time_16x": {k: ts["16"][k]["conv"] for k in CLASSES},
        },
        "G4": {name: g4_pin(g4, name) for name in SPECS},
    }


def data_sha256(g3: dict, g2: dict, g4: dict) -> str:
    """Canonical digest over the pinned receipt values, never over pixels."""
    return sha_bytes(json.dumps(data_payload(g3, g2, g4), sort_keys=True).encode("utf-8"))


def dl_cross(dl: dict, sums: dict):
    """(True, "") or (False, reason): the ingest receipt must be self-consistent and agree with the
    audit hash manifest on every blob it claims to have verified."""
    if not dl.get("ok") or not dl.get("within_budget"):
        return False, f"ok={dl.get('ok')} within_budget={dl.get('within_budget')}"
    files = dl["files"]
    if int(dl["pin_count"]) != len(files):
        return False, f"pin_count={dl['pin_count']} entries={len(files)}"
    total = 0
    for name, rec in files.items():
        local, streamed, hdr = int(rec["local_bytes"]), int(rec["bytes_streamed"]), rec["header"]
        if int(rec["http_status"]) != 200:
            return False, f"{name} http_status={rec['http_status']}"
        if local != int(rec["content_length"]) or local != streamed or local <= 0:
            return False, f"{name} bytes local={local} header={rec['content_length']} streamed={streamed}"
        if int(hdr["file_bytes"]) != local or hdr["basename"] != name:
            return False, f"{name} header file_bytes/basename left the entry"
        if rec["sha256_streamed"] != rec["sha256_verified"]:
            return False, f"{name} streamed and verified digests differ"
        if sums.get(f"data/{name}") != rec["sha256_verified"]:
            return False, f"{name} left its SHA256SUMS line"
        total += local
    if int(dl["total_local_bytes"]) != total:
        return False, f"total_local_bytes={dl['total_local_bytes']} sum={total}"
    if total > int(dl["budget_bytes"]):
        return False, f"total {total} over budget {dl['budget_bytes']}"
    if abs(round(100.0 * total / int(dl["budget_bytes"]), 4) - float(dl["budget_used_pct"])) > 1e-9:
        return False, f"budget_used_pct={dl['budget_used_pct']} arithmetic={100.0 * total / int(dl['budget_bytes'])}"
    return True, ""


HEADER_NUMS = (("tsamp_s", "tsamp"), ("foff_mhz", "foff"), ("fch1_mhz", "fch1"), ("tobs_s", "tobs_s"))
HEADER_INTS = ("nchans", "nsamples")


def header_cross(g2: dict, dl: dict):
    """(True, "") or (False, reason): the header values a page prints (`tsamp`, `foff`, `fch1`,
    `tobs_s`, `nchans`, `nsamples`) are agreed by two independently written vendored receipts -- G2's
    split-time read of each file header and the ingest receipt's download-time read -- so editing one
    receipt is not enough to move a published header numeral."""
    for name, meta in g2["header_meta"].items():
        rec = dl["files"].get(name)
        if rec is None:
            return False, f"HEADER-CROSS {name} absent from the ingest receipt"
        hdr = rec["header"]
        for g2k, dlk in HEADER_NUMS:
            if abs(float(meta[g2k]) - float(hdr[dlk])) > 1e-12:
                return False, f"HEADER-CROSS {name} {g2k}={meta[g2k]} ingest={hdr[dlk]}"
        for k in HEADER_INTS:
            if int(meta[k]) != int(hdr[k]):
                return False, f"HEADER-CROSS {name} {k}={meta[k]} ingest={hdr[k]}"
        if meta["role"] != rec["role"]:
            return False, f"HEADER-CROSS {name} role={meta['role']} ingest={rec['role']}"
        # the header arithmetic a page quotes: tobs is nsamples*tsamp, the band is nchans*|foff|
        if abs(int(meta["nsamples"]) * float(meta["tsamp_s"]) - float(meta["tobs_s"])) > 1e-9:
            return False, f"HEADER-TOBS {name} tobs={meta['tobs_s']} nsamples*tsamp={int(meta['nsamples']) * float(meta['tsamp_s'])}"
        if abs(int(meta["nchans"]) * abs(float(meta["foff_mhz"])) - float(hdr["bandwidth_mhz"])) > 1e-9:
            return False, f"HEADER-BAND {name} bandwidth={hdr['bandwidth_mhz']} nchans*|foff|={int(meta['nchans']) * abs(float(meta['foff_mhz']))}"
        # the byte the ingest actually streamed is the byte the header claims, and it was hashed
        if not (int(rec["content_length"]) == int(rec["bytes_streamed"]) == int(hdr["file_bytes"])):
            return False, f"DOWNLOAD-INT {name} content_length={rec['content_length']} streamed={rec['bytes_streamed']} header={hdr['file_bytes']}"
    roles = sorted(m["role"] for m in g2["header_meta"].values())
    if roles != ["off_source", "on_source"]:
        return False, f"HEADER-CROSS roles={roles} expected one on_source and one off_source"
    return True, ""


def g3_cross(g3: dict):
    """(True, "") or (False, reason): the FAR lock and the averaging cliff are arithmetic, so they are
    checked as arithmetic -- a threshold, a rate or a recall that no longer follows from the vendored
    counts is a finding, not a rounding difference."""
    th, ch = g3["locked_thresholds"], g3["checks"]
    tf, tr, auc = g3["test_far"], g3["test_recall"], g3["test_auc"]
    for arm in ("cnn", "conv"):
        frozen = ch.get(f"threshold_frozen_{arm}", {})
        if not frozen.get("ok") or abs(float(th[arm]) - float(frozen["threshold"])) > 1e-9:
            return False, f"FAR-LOCK-CROSS {arm} locked={th[arm]} frozen-check={frozen.get('threshold')}"
    rec = ch["npz_recompute_matches"]
    if not rec.get("ok"):
        return False, "FAR-RECOMPUTE-CROSS npz_recompute_matches is not ok"
    for arm in ("cnn", "conv"):
        if abs(float(tf[arm]) - float(rec[f"far_{arm}_recomputed"])) > 1e-9:
            return False, f"FAR-RECOMPUTE-CROSS {arm} table={tf[arm]} npz={rec[f'far_{arm}_recomputed']}"
    if abs(float(th["conv"]) - float(rec["thr_conv_recomputed"])) > 1e-9:
        return False, f"FAR-RECOMPUTE-CROSS conv threshold table={th['conv']} npz={rec['thr_conv_recomputed']}"
    ceil_ = float(g3["far_test_ceiling"])
    if not ch["ceiling_agrees"].get("ok") or abs(float(ch["ceiling_agrees"]["ceiling"]) - ceil_) > 1e-12:
        return False, f"FAR-CEILING ceiling_agrees={ch['ceiling_agrees']} locked ceiling={ceil_}"
    lock = ch["far_locked_on_val_at_target"]
    if not lock.get("ok") or abs(float(g3["far_target_val"]) - float(lock["far_target_val"])) > 1e-12:
        return False, f"FAR-CEILING calibration target={lock.get('far_target_val')} locked={g3['far_target_val']}"
    for arm in ("cnn", "conv"):
        ctl = ch[f"test_far_controlled_{arm}"]
        if not ctl.get("ok") or abs(float(tf[arm]) - float(ctl["test_far"])) > 1e-9 or float(ctl["test_far"]) > ceil_:
            return False, f"FAR-CEILING {arm} test_far={tf[arm]} controlled-check={ctl}"
    naive = ch["naive_reported_not_locked"]
    if not naive.get("ok") or abs(float(tf["naive_zmax"]) - float(naive["naive_test_far"])) > 1e-9:
        return False, f"FAR-CEILING naive_zmax={tf['naive_zmax']} naive-check={naive.get('naive_test_far')}"
    aucs = ch["cnn_auc_above_conv"].get("auc", {})
    if not ch["cnn_auc_above_conv"].get("ok"):
        return False, "RECALL-RANGE cnn_auc_above_conv is not ok"
    for arm in ARMS:
        if not 0.0 <= float(auc[arm]) <= 1.0 or abs(float(aucs.get(arm, -1.0)) - float(auc[arm])) > 1e-9:
            return False, f"RECALL-RANGE auc {arm}={auc[arm]} check={aucs.get(arm)}"
        for klass, v in tr[arm].items():
            if not 0.0 <= float(v) <= 1.0:
                return False, f"RECALL-RANGE {arm}/{klass}={v}"
            if arm == "naive_zmax":
                continue
            chk = ch.get(f"recall_unit_interval_{arm}_{klass}", {})
            if not chk.get("ok") or abs(float(v) - float(chk["recall"])) > 1e-9:
                return False, f"RECALL-RANGE {arm}/{klass}={v} check={chk.get('recall')}"
    sw, grid = g3["cliff"]["time_sweep"]["recall"], g3["cliff"]["grid"]
    drop = ch["cliff_short_bursts_degrade_at_16x"]
    if not drop.get("ok"):
        return False, "CLIFF-16x short-burst check is not ok"
    for klass in ("B", "C"):
        for arm in ("cnn", "conv"):
            want = float(sw["1"][klass][arm]) - float(sw["16"][klass][arm])
            got = float(drop["drop_1x_minus_16x"][klass][arm])
            if abs(got - want) > 1e-5:
                return False, f"CLIFF-16x {arm}/{klass} drop={got} sweep={want}"
        if abs(float(drop["drop_1x_minus_16x"][klass]["conv"])) > 1e-12:
            return False, f"CLIFF-16x {klass} conv arm moved at all: drop={drop['drop_1x_minus_16x'][klass]['conv']}"
        if not 0.5 < float(drop["drop_1x_minus_16x"][klass]["cnn"]) < 1.0000001:
            return False, f"CLIFF-16x {klass} cnn drop={drop['drop_1x_minus_16x'][klass]['cnn']} did not collapse"
        if float(grid["16x1"]["recall"][klass]["cnn"]) != float(sw["16"][klass]["cnn"]):
            return False, f"CLIFF-GRID 16x1 {klass} != time sweep 16x"
    tone = ch["cliff_tone_survives_time_16x"]
    if not tone.get("ok"):
        return False, "CLIFF-TONE tone check is not ok"
    for key, arm, fac in (("tone_cnn_1x", "cnn", "1"), ("tone_cnn_16x", "cnn", "16"),
                          ("tone_conv_1x", "conv", "1"), ("tone_conv_16x", "conv", "16")):
        if abs(float(tone[key]) - float(sw[fac]["A"][arm])) > 5e-5:
            return False, f"CLIFF-TONE {key}={tone[key]} sweep={sw[fac]['A'][arm]}"
    if float(sw["16"]["A"]["cnn"]) > 0.01 * float(sw["1"]["A"]["cnn"]):
        return False, f"CLIFF-TONE cnn tone survived 16x: {sw['16']['A']['cnn']}"
    if float(sw["16"]["A"]["conv"]) < 0.5 * float(sw["1"]["A"]["conv"]):
        return False, f"CLIFF-TONE conv tone collapsed at 16x: {sw['16']['A']['conv']}"
    for cell, fac in (("1x1", "1"), ("16x1", "16")):
        for klass in CLASSES:
            for arm in ("cnn", "conv"):
                if abs(float(grid[cell]["recall"][klass][arm]) - float(sw[fac][klass][arm])) > 1e-12:
                    return False, f"CLIFF-GRID {cell} {arm}/{klass}={grid[cell]['recall'][klass][arm]} sweep={sw[fac][klass][arm]}"
    return True, ""


def g2_cross(g2: dict):
    """(True, "") or (False, reason): the time-disjoint split is arithmetic, so it is checked as
    arithmetic -- guard gap in blocks and seconds, exact coverage, zero tile reuse."""
    ch, cnt = g2["checks"], g2["counts"]
    if int(g2["guard_gap_blocks"]) != 32 or int(cnt["freq_blocks"]) != 8:
        return False, f"GUARD-GAP blocks={g2['guard_gap_blocks']} freq_blocks={cnt['freq_blocks']}"
    gg = ch["guard_gap_respected"]
    dur = float(ch["guard_gap_in_absolute_seconds"]["block_duration_s"])
    tsamp = float(g2["header_meta"][min(g2["header_meta"])]["tsamp_s"])
    for pair in ("train_to_val", "val_to_test"):
        if int(gg[f"{pair}_blocks"]) != 32 or not gg["ok"]:
            return False, f"GUARD-GAP {pair} blocks={gg[f'{pair}_blocks']}"
        if abs(round(gg[f"{pair}_blocks"] * dur, 6) - float(gg[f"{pair}_seconds"])) > 1e-9:
            return False, f"GUARD-GAP {pair} seconds={gg[f'{pair}_seconds']} blocks*dur={gg[f'{pair}_blocks'] * dur}"
    tile = ch["tiles_non_overlapping_by_construction"]["tile"]
    meta = g2["header_meta"][min(g2["header_meta"])]
    if int(tile["overlap_tiles"]) != 0 or int(tile["stride_time"]) != int(tile["n_time"]) or int(tile["stride_freq"]) != int(tile["n_freq"]):
        return False, f"OVERLAP-ZERO tile strides {tile['stride_time']}/{tile['stride_freq']} n {tile['n_time']}/{tile['n_freq']}"
    if abs(int(tile["n_time"]) * tsamp - dur) > 1e-12 or abs(float(tile["tile_duration_s"]) - dur) > 1e-12:
        return False, f"GUARD-GAP tile duration n_time*tsamp={int(tile['n_time']) * tsamp} block={dur}"
    if int(cnt["freq_blocks"]) * int(tile["n_freq"]) != int(meta["nchans"]):
        return False, f"GUARD-GAP freq_blocks*tile_n_freq={int(cnt['freq_blocks']) * int(tile['n_freq'])} nchans={meta['nchans']}"
    if abs(int(tile["n_freq"]) * abs(float(meta["foff_mhz"])) - float(tile["tile_bandwidth_mhz"])) > 1e-6:
        return False, f"GUARD-GAP tile bandwidth {tile['tile_bandwidth_mhz']} != {tile['n_freq']}*|{meta['foff_mhz']}|"
    for pair, n in g2["overlaps"].items():
        if int(n) != 0:
            return False, f"OVERLAP-ZERO {pair}={n}"
    cov = ch["coverage_accounting_exact"]
    if int(cov["used_blocks"]) + int(cov["guard_blocks_total"]) + int(cov["tail_blocks"]) != int(cov["total_blocks"]):
        return False, "COVERAGE-EXACT blocks"
    tiles = sum(int(v) for v in cnt["tiles_per_split"].values())
    spare = (int(cov["guard_blocks_total"]) + int(cov["tail_blocks"])) * int(cnt["freq_blocks"])
    if tiles + spare != int(cnt["total_tiles"]):
        return False, f"COVERAGE-EXACT tiles split={tiles} spare={spare} total={cnt['total_tiles']}"
    return True, ""


def tree_digest(vend: pathlib.Path) -> str:
    """Digest over every vendored file except the pin itself, so an unlisted extra file is visible."""
    h = hashlib.sha256()
    for p in sorted(vend.rglob("*")):
        if p.is_file() and p.name != "pin.json":
            h.update(p.relative_to(vend).as_posix().encode("utf-8"))
            h.update(bytes.fromhex(sha(p)))
    return h.hexdigest()


def refuse(msg: str) -> int:
    print(f"SRC-INCONSISTENT {msg}")
    return 3


def _src_head(source: pathlib.Path) -> str:
    head = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                          capture_output=True, text=True)
    return head.stdout.strip() if head.returncode == 0 else "unavailable"


def _require_source(source: pathlib.Path):
    missing = []
    for rel in [f"run/receipts/{n}" for n in RECEIPTS] + [f"run/preflight/{n}" for n in PREFLIGHT] + list(SPECS.values()):
        if not (source / rel).is_file():
            missing.append(rel)
    return missing


def sync_vendor(source: pathlib.Path, root: pathlib.Path) -> int:
    """Stage receipts and figures out of an honest source tree; refuse an inconsistent one."""
    missing = _require_source(source)
    if missing:
        print("SRC-INCOMPLETE " + " ".join(missing))
        return 3
    g1 = json.loads((source / "run/receipts/G1_pins.json").read_text(encoding="utf-8"))
    g2 = json.loads((source / "run/receipts/G2_splits.json").read_text(encoding="utf-8"))
    g3 = json.loads((source / "run/receipts/G3_bakeoff_physics.json").read_text(encoding="utf-8"))
    g4 = json.loads((source / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
    lc = json.loads((source / "run/receipts/LC_leak_control.json").read_text(encoding="utf-8"))
    muts = {tag: json.loads((source / f"run/receipts/{n}").read_text(encoding="utf-8"))
            for tag, n in zip(MUTANTS, MUTANT_FILES)}
    dl = json.loads((source / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
    for name, rec in (("G1", g1), ("G2", g2), ("G3", g3), ("G4", g4), ("LC", lc)):
        if int(rec.get("rc", 1)) != 0:
            return refuse(f"source {name} receipt rc={rec.get('rc')}")
    for name, rec in (("G2", g2), ("G3", g3), ("G4", g4), ("LC", lc)):
        bad = [c for c, v in rec["checks"].items() if isinstance(v, dict) and not v.get("ok", True)]
        if bad:
            return refuse(f"source {name} checks failed: {' '.join(sorted(bad))}")
    ok, why = mutant_cross(muts)
    if not ok:
        return refuse(why)
    sums = readsums(source / "run/preflight/SHA256SUMS")
    if sha(source / "run/preflight/SHA256SUMS") != g1["manifest_sha256"]:
        return refuse("SUMS-MANIFEST-CROSS G1 manifest_sha256 left the manifest bytes")
    ok, why = dl_cross(dl, sums)
    if not ok:
        return refuse(f"DOWNLOAD-CROSS {why}")
    for label, fn, rec in (("G2", g2_cross, g2), ("G3", g3_cross, g3)):
        ok, why = fn(rec)
        if not ok:
            return refuse(why if why.split(" ", 1)[0].isupper() else f"{label} {why}")
    ok, why = header_cross(g2, dl)
    if not ok:
        return refuse(why)
    if int(g1["pinned_files"]) != len(sums):
        return refuse(f"G1 pinned_files={g1['pinned_files']} manifest lines={len(sums)}")
    for name, spec in SPECS.items():
        got = sha(source / spec)
        pin = g4_pin(g4, name)
        if not got.startswith(pin["sha256"]):
            return refuse(f"figure {name} left its G4 digest")
        if sums.get(spec) != got:
            return refuse(f"figure {name} left its SHA256SUMS pin")
        if int(g4["sizes"][spec]) != (source / spec).stat().st_size or (source / spec).stat().st_size <= pin["size_min"]:
            return refuse(f"figure {name} size {g4['sizes'][spec]} != bytes on disk or under G4 floor {pin['size_min']}")
    vend = root / VEND_REL
    (vend / "run/receipts").mkdir(parents=True, exist_ok=True)
    (vend / "run/preflight").mkdir(parents=True, exist_ok=True)
    for rel in [f"run/receipts/{n}" for n in RECEIPTS] + [f"run/preflight/{n}" for n in PREFLIGHT]:
        clean, _changed = scrub_bytes((source / rel).read_bytes())
        if rel.endswith(".json"):
            json.loads(clean.decode("utf-8"))  # a scrub that breaks JSON must stop the sync
        (vend / rel).write_bytes(clean)
    (root / "docs" / ASSET_DIR).mkdir(parents=True, exist_ok=True)
    dims = {}
    for name, spec in SPECS.items():
        raw = (source / spec).read_bytes()  # pixels are pinned byte-for-byte: never scrubbed
        dims[name] = png_dims(raw)
        # a PNG text chunk can carry a host path the text scanner skips; the central scrub rules run
        # over latin-1-decoded pixels so binary is graded by the same rule set, and a leaky figure is
        # fixed upstream, never rewritten here (the pin demands identity)
        if any(scrub_str(ln) != ln for ln in raw.decode("latin-1").split("\n")):
            return refuse(f"figure {name} carries a personal path in its bytes")
        (root / "docs" / ASSET_DIR / name).write_bytes(raw)
        if not sha(root / "docs" / ASSET_DIR / name).startswith(g4_pin(g4, name)["sha256"]):
            return refuse(f"figure {name} changed while staging")
    manifest = {
        "schema": "sbbfar/fig-manifest-v1",
        "tool": TOOL,
        "data_sha256": data_sha256(g3, g2, g4),
        "files": {f"{ASSET_DIR}/{name}": sha(root / "docs" / ASSET_DIR / name) for name in SPECS},
        "g4_binding": {f"{ASSET_DIR}/{name}": g4_pin(g4, name)["sha256"] for name in SPECS},
        "pixels": {f"{ASSET_DIR}/{name}": list(dims[name]) for name in SPECS},
        "receipt": "run/receipts/G4_figures.json",
    }
    (vend / "fig_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                            encoding="utf-8")
    pin = {
        "schema": "sbbfar/pin-v1",
        "tool": TOOL,
        "source_note": "local-only audit repository; no git remote, no public repository URL",
        "source_head": _src_head(source),
        "files": {rel: sha(vend / rel)
                  for rel in [f"run/receipts/{n}" for n in RECEIPTS] + [f"run/preflight/{n}" for n in PREFLIGHT]},
        "tree_digest": None,
    }
    pin["tree_digest"] = tree_digest(vend)
    (vend / "pin.json").write_text(json.dumps(pin, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"SYNC-OK files={len(pin['files'])} figures={len(SPECS)}")
    return 0


def _load(vend: pathlib.Path, rel: str):
    return json.loads((vend / rel).read_text(encoding="utf-8"))


def verify_vendor(root: pathlib.Path, quiet: bool = False) -> int:
    """Re-derive every stored digest from the vendored bytes; any mismatch is a finding."""
    vend = root / VEND_REL
    fails = []
    for f in (vend / "pin.json", vend / "fig_manifest.json"):
        if not f.exists():
            print(f"PIN-MISSING {f}")
            return 4
    pin = _load(vend, "pin.json")
    listed = set()
    for rel, want in pin.get("files", {}).items():
        listed.add(rel)
        got = sha(vend / rel) if (vend / rel).is_file() else "MISSING"
        if got != want:
            fails.append(f"PIN-MISMATCH {rel} {got[:12]}")
    for p in sorted(vend.rglob("*")):
        rel = p.relative_to(vend).as_posix()
        if p.is_file() and rel not in listed and rel not in ("pin.json", "fig_manifest.json"):
            fails.append(f"PIN-STALE {rel}")
    if tree_digest(vend) != pin.get("tree_digest"):
        fails.append("PIN-STALE tree_digest")
    # the vendored manifest is the audit manifest: its own digest is pinned by G1, and every line it
    # claims for a figure or a blob must agree with the receipt that quotes the same bytes
    try:
        sums = readsums(vend / "run/preflight/SHA256SUMS")
    except ValueError as exc:
        print(f"SUMS-MALFORMED {exc}")
        return 4
    g1 = _load(vend, "run/receipts/G1_pins.json")
    if sha(vend / "run/preflight/SHA256SUMS") != g1["manifest_sha256"]:
        fails.append("SUMS-MANIFEST-CROSS manifest digest left G1 manifest_sha256")
    if int(g1["pinned_files"]) != len(sums):
        fails.append(f"SUMS-MANIFEST-CROSS pinned_files={g1['pinned_files']} lines={len(sums)}")
    dl = _load(vend, "run/preflight/download_receipts.json")
    ok, why = dl_cross(dl, sums)
    if not ok:
        fails.append(f"DOWNLOAD-CROSS {why}")
    g2 = _load(vend, "run/receipts/G2_splits.json")
    g3 = _load(vend, "run/receipts/G3_bakeoff_physics.json")
    g4 = _load(vend, "run/receipts/G4_figures.json")
    lc = _load(vend, "run/receipts/LC_leak_control.json")
    ok, why = mutant_cross({tag: _load(vend, f"run/receipts/{n}")
                            for tag, n in zip(MUTANTS, MUTANT_FILES)})
    if not ok:
        fails.append(why)
    for label, rec in (("G2", g2), ("G3", g3), ("G4", g4), ("LC", lc)):
        if int(rec.get("rc", 1)) != 0:
            fails.append(f"RECEIPT-RC {label} rc={rec.get('rc')}")
    for label, fn, rec in (("G2", g2_cross, g2), ("G3", g3_cross, g3)):
        ok, why = fn(rec)
        if not ok:
            fails.append(why if why.split(" ", 1)[0].isupper() else f"{label}-CROSS {why}")
    ok, why = header_cross(g2, dl)
    if not ok:
        fails.append(why)
    man = _load(vend, "fig_manifest.json")
    if man.get("data_sha256") != data_sha256(g3, g2, g4):
        fails.append(f"FIG-STALE-DATA {man.get('data_sha256')[:12]}")
    if set(man.get("files", {})) != {f"{ASSET_DIR}/{n}" for n in SPECS}:
        fails.append("FIG-STALE-DATA figure set")
    for served, digest in man.get("files", {}).items():
        if man["g4_binding"].get(served) != g4_pin(g4, pathlib.Path(served).name)["sha256"]:
            fails.append(f"FIG-RECEIPT-CROSS {served} manifest binding left G4")
        if sums.get(f"figs/{pathlib.Path(served).name}") != digest:
            fails.append(f"FIG-SUMS-CROSS {served} manifest digest left SHA256SUMS")
    for p in sorted(vend.rglob("*")):
        if p.suffix in (".py", ".md", ".json", ".txt", ".log", ".sh") or p.name == "SHA256SUMS":
            n = file_leaks(p)
            if n:
                fails.append(f"HOME-LEAK {p.relative_to(vend)} ({n} line(s))")
    for f in fails:
        print(f)
    if fails:
        return 4
    if not quiet:
        print(f"CHECK-OK {TOOL}: {len(pin['files'])} vendored files, {len(SPECS)} figure pins")
    return 0


def check(root: pathlib.Path) -> int:
    """Served pixels against the stored manifest, the G4 receipt, the audit manifest and the floors."""
    vend = root / VEND_REL
    if not (vend / "fig_manifest.json").exists():
        print(f"{TOOL}: no manifest at {vend / 'fig_manifest.json'}; run --sync-vendor --source SRC")
        return 2
    man = _load(vend, "fig_manifest.json")
    g4 = _load(vend, "run/receipts/G4_figures.json")
    sums = readsums(vend / "run/preflight/SHA256SUMS")
    fails = []
    for name in SPECS:
        served = root / "docs" / ASSET_DIR / name
        rel = f"{ASSET_DIR}/{name}"
        want = man["files"].get(rel)
        if want is None:
            fails.append(f"FIG-STALE-DATA {rel} absent from the manifest")
            continue
        if not served.exists():
            fails.append(f"FIG-MISSING {served}")
            continue
        raw = served.read_bytes()
        got = sha_bytes(raw)
        if got != want:
            fails.append(f"FIG-STALE-PIXELS {rel} {got[:12]} != {want[:12]}")
        if not got.startswith(g4_pin(g4, name)["sha256"]):
            fails.append(f"FIG-RECEIPT-CROSS {rel} served pixels left the G4 digest")
        want_dims = man.get("pixels", {}).get(rel)
        if list(want_dims) != list(png_dims(raw)):
            fails.append(f"FIG-STALE-DIMS {rel} served={png_dims(raw)} manifest={list(want_dims)}")
        if sums.get(f"figs/{name}") != got:
            fails.append(f"FIG-SUMS-CROSS {rel} served pixels left the audit manifest")
        # floors come from the vendored receipt, so a page cannot keep a figure the audit called
        # blank, and the figure the gate prints for the docs tree is the same figure G4 graded
        pin = g4_pin(g4, name)
        if len(raw) <= pin["size_min"] or pin["pixel_std"] < pin["pixel_std_min"] or pin["size"] != len(raw):
            fails.append(f"FIG-INSUFFICIENT {rel} size={len(raw)} receipt_size={pin['size']} std={pin['pixel_std']}")
        if any(scrub_str(ln) != ln for ln in raw.decode("latin-1").split("\n")):
            fails.append(f"HOME-LEAK {rel} carries a personal path in its bytes")
    for f in fails:
        print(f)
    if fails:
        return 4
    print(f"CHECK-OK {TOOL}: {len(SPECS)} served figures on their pinned bytes")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog=TOOL, description=__doc__.splitlines()[0])
    ap.add_argument("--source", help="audit repository holding run/receipts and figs")
    ap.add_argument("--root", default=".", help="pages repository root (default: cwd)")
    ap.add_argument("--sync-vendor", action="store_true")
    ap.add_argument("--verify-vendor", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    if a.sync_vendor:
        if not a.source:
            print("sync-vendor needs --source SRC")
            return 2
        return sync_vendor(pathlib.Path(a.source).resolve(), root)
    if a.verify_vendor:
        return verify_vendor(root)
    if a.check:
        return check(root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
