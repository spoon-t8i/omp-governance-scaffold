#!/usr/bin/env python3
"""gates_synthesis_m1.py - S1G: independent raw-referent gate for the Module 1 inventory.

S1G does not trust transfer_inventory.json. It re-reads every frozen source file itself,
re-runs the full-byte >40 MiB stream hash, re-computes the unannotated_tier1 (942) x
incomplete_data_audit_pc (718) TOI intersection from raw rows, verifies input immutability
across its own read window, confirms every recorded digest against a fresh hash, checks the
hypothesis registry is fully PENDING-M2-CLASSIFICATION, scans the artifacts for machine-local
path leaks (/home/, .omp, /tmp/), and writes
harness/vendor/transfer_synthesis/s1g_verdict.json (PASS rc=0 / FAIL rc=1).
"""
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

MIB = 1024 * 1024
BIG_BYTES = 40 * MIB
CHUNK = MIB
LEAK_MARKS = ("/home/", ".omp", "/tmp/")

SCAFFOLD = Path(__file__).resolve().parents[2]
TESS = SCAFFOLD.parent / "tess-toi-gaia-dr4-audit"
ASKAP_VENDOR = SCAFFOLD / "harness" / "vendor" / "askap_racs_low2"
TESS_VENDOR = SCAFFOLD / "harness" / "vendor" / "tess_toi_gaia_dr4"
INV_REL = "harness/vendor/transfer_synthesis/transfer_inventory.json"
VERDICT_REL = "harness/vendor/transfer_synthesis/s1g_verdict.json"

TESS_INPUTS = [
    "run/receipts/final_review_packet.json",
    "run/receipts/m5_priority_table.csv",
    "run/receipts/m5_sensitivity_receipt.json",
    "run/preflight/SHA256SUMS",
    "data/gaia_dr4_m2/gaia_dr4_real_42arcsec.csv",
]


def sha256_stream(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def gate_input_digests():
    digests = {}
    for rel in TESS_INPUTS:
        digests[f"tess-toi-gaia-dr4-audit:{rel}"] = sha256_stream(TESS / rel)
    for base in (ASKAP_VENDOR, TESS_VENDOR):
        for root, dirs, files in os.walk(base):
            dirs.sort()
            for name in sorted(files):
                p = Path(root) / name
                rel = str(p.relative_to(SCAFFOLD)).replace(os.sep, "/")
                digests[f"omp-governance-scaffold:{rel}"] = sha256_stream(p)
    return digests


def recompute_intersection():
    with open(TESS / "run" / "receipts" / "m5_priority_table.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    set_a = {r["toi_id"] for r in rows
             if r["split"] == "audit_pc" and r["tier"] == "TIER-1-MULTI-SIGNAL"
             and not r["comment_keywords"].strip()}
    set_b = {r["toi_id"] for r in rows
             if r["split"] == "audit_pc" and r["missing_inputs"].strip()}
    return len(set_a), len(set_b), sorted(set_a & set_b)


def rehash_large_files():
    results = {}
    for root, dirs, files in os.walk(TESS):
        if ".git" in dirs:
            dirs.remove(".git")
        for name in files:
            p = Path(root) / name
            if p.is_file() and p.stat().st_size > BIG_BYTES:
                rel = str(p.relative_to(TESS)).replace(os.sep, "/")
                results[rel] = (p.stat().st_size, sha256_stream(p))
    return results


def main():
    checks = {}
    details = {}
    pre = gate_input_digests()

    inv_path = SCAFFOLD / INV_REL
    if not inv_path.exists():
        print("S1G FAIL: missing", INV_REL)
        return 1
    inv = json.loads(inv_path.read_text())

    # 1. every recorded digest in both evidence blocks matches a fresh hash
    mism = []
    for block, root in (("askap_evidence", "files"), ("tess_evidence", "vendored_files")):
        for e in inv[block][root]:
            fresh = sha256_stream(SCAFFOLD / e["path"])
            if fresh != e["sha256"] or e["size_bytes"] != (SCAFFOLD / e["path"]).stat().st_size:
                mism.append(e["path"])
    for e in inv["tess_evidence"]["source_authoritative_files"]:
        if sha256_stream(TESS / e["path"]) != e["sha256"]:
            mism.append("tess:" + e["path"])
    checks["recorded_digests_fresh_match"] = not mism
    details["digest_mismatches"] = mism

    # 2. intersection recomputed from raw rows
    size_a, size_b, inter = recompute_intersection()
    c1 = inv["condition1_independent_intersection"]
    checks["intersection_recomputed_match"] = (
        size_a == c1["unannotated_tier1"]["size_computed"]
        and size_b == c1["incomplete_data_audit_pc"]["size_computed"]
        and inter == c1["intersection"]["toi_ids_verbatim"]
        and len(inter) == c1["intersection"]["count"])
    details["recomputed"] = {"unannotated_tier1": size_a,
                             "incomplete_data_audit_pc": size_b,
                             "intersection_count": len(inter),
                             "intersection_toi_ids": inter}

    # 3. full-byte >40 MiB re-hash vs recorded entries
    fresh_big = rehash_large_files()
    c2 = inv["condition2_full_byte_large_files"]
    recorded = {e["path"]: e for e in c2["files"]}
    big_ok = set(fresh_big) == set(recorded)
    for path, (size, digest) in fresh_big.items():
        e = recorded.get(path)
        if e is None or e["size_bytes"] != size or e["calculated_sha256"] != digest:
            big_ok = False
    checks["large_files_full_byte_match"] = big_ok
    details["large_file_count"] = len(fresh_big)

    # 4. discrepancy register counts recomputed from its own entries
    c3 = inv["condition3_discrepancy_register"]
    recount = {s: sum(1 for e in c3["entries"] if e["status"] == s)
               for s in ("VERIFIED", "CONFLICT", "UNRESOLVED")}
    checks["discrepancy_counts_consistent"] = recount == c3["counts"]
    details["discrepancy_counts"] = recount

    # 5. hypothesis registry: schema tiers present, everything pending M2
    c4 = inv["condition4_hypothesis_registry"]
    checks["hypotheses_pending_m2"] = (
        c4["evidence_hierarchy_tiers"]
        == ["IMPLEMENTED", "INVOKED", "VERIFIED", "TRANSFERRED-UNCHANGED"]
        and c4["hypothesis_count"] == len(c4["mechanisms"])
        and all(m["evidence_tier"] == "PENDING-M2-CLASSIFICATION" for m in c4["mechanisms"]))
    details["hypothesis_count"] = c4["hypothesis_count"]

    # 6. input immutability across the gate's own read window
    post = gate_input_digests()
    checks["inputs_immutable_pre_post"] = pre == post

    # 7. zero machine-local path leaks in the inventory and in the verdict itself
    verdict = {
        "artifact": "S1G-VERDICT",
        "gate": "S1G",
        "inventory": INV_REL,
        "checks": checks,
        "details": details,
    }

    def scan(obj):
        text = json.dumps(obj, sort_keys=True)
        return [m for m in LEAK_MARKS if m in text]

    inv_hits = scan(inv)
    verdict["leaks"] = {"transfer_inventory.json": inv_hits} if inv_hits else {}
    verdict["leak_count"] = len(inv_hits)
    checks["zero_path_leaks"] = not inv_hits
    verdict["verdict"] = "PASS" if all(checks.values()) else "FAIL"
    verdict["rc"] = 0 if verdict["verdict"] == "PASS" else 1
    final = json.dumps(verdict, indent=2, sort_keys=True) + "\n"
    # the verdict text is scanned too; it must be able to state its own verdict cleanly
    assert not [m for m in LEAK_MARKS if m in final], "verdict text leaked a machine path"
    (SCAFFOLD / VERDICT_REL).write_text(final)
    print("S1G %s rc=%d leaks=%d" % (verdict["verdict"], verdict["rc"], verdict["leak_count"]))
    for name, ok in sorted(checks.items()):
        print(" %-33s %s" % (name, "ok" if ok else "FAIL"))
    return verdict["rc"]


if __name__ == "__main__":
    sys.exit(main())
