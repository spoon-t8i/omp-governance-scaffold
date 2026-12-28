#!/usr/bin/env python3
"""synthesis_m1_inventory.py - Module 1 cross-domain evidence inventory (ASKAP radio x TESS optical).

Modes
  --write   hash every authoritative input (pre), build the frozen inventory, re-hash the exact
            same list (post), fail closed on any byte drift, then write
            harness/vendor/transfer_synthesis/transfer_inventory.json deterministically
  --check   rebuild the inventory in memory and require it to be byte-identical to the written
            file (and pre/post inputs immutable); rc=1 on any difference

Experimental rule honoured: nothing historical is rewritten or regenerated. Inconsistencies are
classified VERIFIED / CONFLICT / UNRESOLVED with exact artifact paths and recorded verbatim.
Condition 1 discovers the |unannotated_tier1 n incomplete_data_audit_pc| intersection from raw
rows; it is not assumed. Condition 4 retains the claimed transferred mechanisms as unverified
hypotheses, every one initialized to PENDING-M2-CLASSIFICATION.

Both source repos are opened read-only; only transfer_synthesis/ inside this repo is written.
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

MIB = 1024 * 1024
BIG_BYTES = 40 * MIB
CHUNK = MIB

SCAFFOLD = Path(__file__).resolve().parents[2]
PROJECTS = SCAFFOLD.parent
TESS = PROJECTS / "tess-toi-gaia-dr4-audit"
ASKAP_SRC = PROJECTS / "askap-racs-low2-stokesv-audit"
ASKAP_VENDOR = SCAFFOLD / "harness" / "vendor" / "askap_racs_low2"
TESS_VENDOR = SCAFFOLD / "harness" / "vendor" / "tess_toi_gaia_dr4"
OUT_REL = "harness/vendor/transfer_synthesis/transfer_inventory.json"

TESS_PIN = "031e42e"
TESS_PIN_FULL = "031e42e1edcae562fbf2f4aec3f76dbb9f102466"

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


def sha256_bytes(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_head(repo):
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()


def input_manifest():
    """Every authoritative input this build reads: (repo, repo-relative path)."""
    entries = [("tess-toi-gaia-dr4-audit", rel) for rel in TESS_INPUTS]
    for base, tag in ((ASKAP_VENDOR, "omp-governance-scaffold"),
                      (TESS_VENDOR, "omp-governance-scaffold")):
        for root, dirs, files in os.walk(base):
            dirs.sort()
            for name in sorted(files):
                rel = os.path.relpath(os.path.join(root, name), SCAFFOLD).replace(os.sep, "/")
                entries.append((tag, rel))
    return entries


def hash_inputs(manifest):
    digests = {}
    for repo, rel in manifest:
        root = {"tess-toi-gaia-dr4-audit": TESS, "omp-governance-scaffold": SCAFFOLD}[repo]
        digests[f"{repo}:{rel}"] = sha256_stream(root / rel)
    return digests


def parse_manifest_sums():
    sums = {}
    for line in (TESS / "run" / "preflight" / "SHA256SUMS").read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        digest, rel = line.split(None, 1)
        sums[rel.strip()] = digest
    return sums


def build_condition1():
    """Reconstruct 942 and 718 from raw CSV rows; compute the real intersection."""
    with open(TESS / "run" / "receipts" / "m5_priority_table.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    scope = [r for r in rows if r["split"] == "audit_pc" and r["tier"] == "TIER-1-MULTI-SIGNAL"]
    unannotated = [r for r in scope if not r["comment_keywords"].strip()]
    incomplete = [r for r in rows if r["split"] == "audit_pc" and r["missing_inputs"].strip()]
    set_a = {r["toi_id"] for r in unannotated}
    set_b = {r["toi_id"] for r in incomplete}
    inter = sorted(set_a & set_b)
    receipt = json.loads((TESS / "run" / "receipts" / "m5_sensitivity_receipt.json").read_text())
    claimed_a = receipt["comment_crosscheck"]["unannotated_priority"]
    pc = receipt["completeness"]["audit_pc"]
    claimed_b = pc["n_rows"] - pc["n_complete"]
    return {
        "method": ("set A: raw rows split==audit_pc AND tier==TIER-1-MULTI-SIGNAL AND "
                   "comment_keywords empty; set B: raw rows split==audit_pc AND "
                   "missing_inputs non-empty; intersection on stable key toi_id"),
        "source_rows": [
            "run/receipts/m5_priority_table.csv",
            "run/receipts/m5_sensitivity_receipt.json",
        ],
        "unannotated_tier1": {
            "size_computed": len(set_a),
            "size_claimed_in_receipt": claimed_a,
            "claim_referent": "m5_sensitivity_receipt.json#comment_crosscheck.unannotated_priority",
            "claim_agreement": "VERIFIED" if len(set_a) == claimed_a else "CONFLICT",
        },
        "incomplete_data_audit_pc": {
            "size_computed": len(set_b),
            "size_claimed_derived": claimed_b,
            "claim_referent": ("m5_sensitivity_receipt.json#completeness.audit_pc "
                               "(n_rows - n_complete)"),
            "claim_agreement": "VERIFIED" if len(set_b) == claimed_b else "CONFLICT",
        },
        "intersection": {
            "count": len(inter),
            "toi_ids_verbatim": inter,
            "assumed_zero": False,
            "discovered": True,
        },
    }


def build_condition2(sums):
    """Full-byte stream hash of every file >40 MiB in the TESS repo, excluding .git/."""
    found = []
    for root, dirs, files in os.walk(TESS):
        if ".git" in dirs:
            dirs.remove(".git")
        for name in files:
            p = Path(root) / name
            if p.is_file() and p.stat().st_size > BIG_BYTES:
                found.append(p)
    entries = []
    for p in sorted(found):
        rel = str(p.relative_to(TESS)).replace(os.sep, "/")
        size = p.stat().st_size
        calculated = sha256_stream(p)
        expected = sums.get(rel, "NOT-IN-MANIFEST")
        if expected == "NOT-IN-MANIFEST":
            status = "UNRESOLVED"
        else:
            status = "VERIFIED" if calculated == expected else "CONFLICT"
        entries.append({
            "path": rel,
            "size_bytes": size,
            "expected_sha256": expected,
            "calculated_sha256": calculated,
            "hash_method": "python hashlib.sha256, 1 MiB chunk stream over the full file",
            "status": status,
        })
    return {"threshold_bytes": BIG_BYTES, "root": "tess-toi-gaia-dr4-audit (.git excluded)",
            "manifest": "run/preflight/SHA256SUMS", "files": entries}


def build_condition3():
    """Vendored scaffold TESS receipts vs the source repo at 031e42e."""
    pin = json.loads((TESS_VENDOR / "pin.json").read_text())
    entries = []

    def compare(vend_rel, pin_expected, src_rel):
        vend = TESS_VENDOR / vend_rel
        entry = {
            "vendored_path": f"harness/vendor/tess_toi_gaia_dr4/{vend_rel}",
            "size_bytes": vend.stat().st_size,
            "vendored_sha256": sha256_bytes(vend),
            "pin_expected_sha256": pin_expected,
            "source_path": src_rel,
        }
        src = TESS / src_rel if src_rel else None
        entry["source_sha256"] = sha256_bytes(src) if src and src.exists() else None
        vendored_matches_pin = pin_expected is None or entry["vendored_sha256"] == pin_expected
        if entry["source_sha256"] is None:
            entry["status"] = "UNRESOLVED"
            entry["note"] = ("no file at this path in the source repo at %s; vendored-vs-pin "
                             "digest check %s (derived vendored artifact, see "
                             "src/tools/tess_vendor.py --sync)"
                             % (TESS_PIN, "VERIFIED" if vendored_matches_pin else "CONFLICT"))
        elif entry["vendored_sha256"] == entry["source_sha256"] and vendored_matches_pin:
            entry["status"] = "VERIFIED"
        else:
            entry["status"] = "CONFLICT"
        return entry

    for rel, expected in pin["files"].items():
        entries.append(compare(rel, expected, rel))
    entries.append(compare("fig_points.csv", pin.get("fig_points_sha256"), None))
    entries.append(compare("fig_sky.csv", pin.get("fig_sky_sha256"), None))
    entries.append(compare("fig_manifest.json", None, None))
    entries.append({
        "vendored_path": "harness/vendor/tess_toi_gaia_dr4/pin.json",
        "size_bytes": (TESS_VENDOR / "pin.json").stat().st_size,
        "vendored_sha256": sha256_bytes(TESS_VENDOR / "pin.json"),
        "pin_expected_sha256": None,
        "source_path": None,
        "source_sha256": None,
        "status": "VERIFIED",
        "note": ("the pin itself: source_head_short==%s and source_head_full==%s match the "
                 "observed source HEAD" % (pin["source_head"], pin["source_head_full"]))
        if pin["source_head"] == TESS_PIN and git_head(TESS) == pin["source_head_full"]
        else "note: pin HEAD claim does not match observed source HEAD",
    })
    entries = sorted(entries, key=lambda e: e["vendored_path"])
    counts = {s: sum(1 for e in entries if e["status"] == s)
              for s in ("VERIFIED", "CONFLICT", "UNRESOLVED")}
    return {"reference": "tess-toi-gaia-dr4-audit @ %s" % TESS_PIN_FULL,
            "entries": entries, "counts": counts}


def build_condition4():
    """Raw-referent hypothesis registry; every mechanism PENDING-M2-CLASSIFICATION."""
    packet_rel = "harness/vendor/tess_toi_gaia_dr4/run/receipts/final_review_packet.json"
    packet = json.loads((TESS_VENDOR / "run" / "receipts" / "final_review_packet.json").read_text())
    t = packet["omp_transfer"]
    docs_ref = "docs/engineering/tess-toi-gaia-dr4-governance.md#L89"
    mechanisms = []
    for name in t["transferred_from_radio"]:
        mechanisms.append({
            "name": name,
            "claim_class": "transferred_from_radio",
            "referents": [f"{packet_rel}#omp_transfer.transferred_from_radio", docs_ref],
            "evidence_tier": "PENDING-M2-CLASSIFICATION",
        })
    for name in t["optical_specific_added"]:
        mechanisms.append({
            "name": name,
            "claim_class": "optical_specific_added",
            "referents": [f"{packet_rel}#omp_transfer.optical_specific_added", docs_ref],
            "evidence_tier": "PENDING-M2-CLASSIFICATION",
        })
    for key in ("transferred_supporting_controls", "optical_specific_supporting_controls"):
        for ctrl in t[key]:
            mechanisms.append({
                "name": ctrl["id"],
                "claim_class": key,
                "referents": [f"{packet_rel}#omp_transfer.{key}", ctrl["referent"], docs_ref],
                "claim_text": ctrl["text"],
                "evidence_tier": "PENDING-M2-CLASSIFICATION",
            })
    return {
        "status_note": ("the reported 9 unchanged transferred families and 13 optical-specific "
                        "controls are retained as unverified hypotheses for Module 2, NOT as "
                        "established findings"),
        "claimed_partition": {
            "transferred_from_radio": t["ledger_families_on_transferred_leg"],
            "optical_specific_added": t["ledger_families_on_optical_leg"],
            "total": t["ledger_families_total"],
            "unclassified": t["ledger_families_unclassified"],
            "referent": f"{packet_rel}#omp_transfer",
        },
        "evidence_hierarchy_tiers": ["IMPLEMENTED", "INVOKED", "VERIFIED", "TRANSFERRED-UNCHANGED"],
        "initialization": "PENDING-M2-CLASSIFICATION",
        "mechanisms": mechanisms,
        "hypothesis_count": len(mechanisms),
    }


def build_inventory():
    sums = parse_manifest_sums()
    askap_pin = json.loads((ASKAP_VENDOR / "pin.json").read_text())
    askap_files = []
    for root, dirs, files in os.walk(ASKAP_VENDOR):
        dirs.sort()
        for name in sorted(files):
            p = Path(root) / name
            rel = str(p.relative_to(SCAFFOLD)).replace(os.sep, "/")
            vrel = str(p.relative_to(ASKAP_VENDOR)).replace(os.sep, "/")
            digest = sha256_bytes(p)
            expected = askap_pin["sha256"].get(vrel)
            askap_files.append({
                "path": rel,
                "size_bytes": p.stat().st_size,
                "sha256": digest,
                "pin_status": ("VERIFIED" if expected == digest
                               else "NOT-IN-PIN" if expected is None else "CONFLICT"),
            })
    askap_files.sort(key=lambda e: e["path"])
    askap_head = git_head(ASKAP_SRC)
    askap_pin_status = "VERIFIED" if askap_head == askap_pin["source_head"] else "CONFLICT"

    tess_vend_files = []
    for root, dirs, files in os.walk(TESS_VENDOR):
        dirs.sort()
        for name in sorted(files):
            p = Path(root) / name
            rel = str(p.relative_to(SCAFFOLD)).replace(os.sep, "/")
            tess_vend_files.append({"path": rel, "size_bytes": p.stat().st_size,
                                    "sha256": sha256_bytes(p)})
    tess_vend_files.sort(key=lambda e: e["path"])

    tess_src_files = []
    for rel in TESS_INPUTS:
        p = TESS / rel
        tess_src_files.append({"path": rel, "size_bytes": p.stat().st_size,
                               "sha256": sha256_stream(p)})

    return {
        "artifact": "TRANSFER-INVENTORY-M1",
        "schema_version": "1.0",
        "scope": ("Module 1 cross-domain evidence inventory: frozen ASKAP radio receipts "
                  "vendored in omp-governance-scaffold x frozen TESS optical receipts in "
                  "tess-toi-gaia-dr4-audit; Module 2 grades the mechanism hypotheses"),
        "repos": {
            "scaffold": "omp-governance-scaffold",
            "tess_source": {"name": "tess-toi-gaia-dr4-audit",
                            "commit_pin": TESS_PIN, "commit_pin_full": TESS_PIN_FULL,
                            "head_observed": git_head(TESS)},
            "askap_source": {"name": "askap-racs-low2-stokesv-audit",
                             "commit_pin": askap_pin["source_head"],
                             "head_observed": askap_head,
                             "pin_agreement": askap_pin_status},
        },
        "askap_evidence": {
            "source_repo": "askap-racs-low2-stokesv-audit",
            "source_commit_pin": askap_pin["source_head"],
            "pin_file": "harness/vendor/askap_racs_low2/pin.json",
            "pinned_files_claimed": askap_pin["files"],
            "files": askap_files,
        },
        "tess_evidence": {
            "source_repo": "tess-toi-gaia-dr4-audit",
            "source_commit_pin": TESS_PIN,
            "source_commit_pin_full": TESS_PIN_FULL,
            "source_authoritative_files": tess_src_files,
            "vendored_files": tess_vend_files,
        },
        "condition1_independent_intersection": build_condition1(),
        "condition2_full_byte_large_files": build_condition2(sums),
        "condition3_discrepancy_register": build_condition3(),
        "condition4_hypothesis_registry": build_condition4(),
    }


def render(inventory):
    return (json.dumps(inventory, indent=2, sort_keys=True) + "\n").encode()


def main(argv):
    mode = argv[1] if len(argv) > 1 else "--help"
    if mode not in ("--write", "--check"):
        print(__doc__)
        return 2
    manifest = input_manifest()
    pre = hash_inputs(manifest)
    payload = render(build_inventory())
    post = hash_inputs(manifest)
    changed = sorted(k for k in pre if pre[k] != post.get(k))
    if changed or set(pre) != set(post):
        print("IMMUTABILITY-FAIL changed:", *changed, sep="\n  ")
        return 1
    out = SCAFFOLD / OUT_REL
    if mode == "--check":
        if not out.exists():
            print("CHECK-FAIL: missing", OUT_REL)
            return 1
        if out.read_bytes() != payload:
            print("CHECK-FAIL: rebuild is not byte-identical to", OUT_REL)
            return 1
        print("CHECK-PASS byte-identical rebuild; %d inputs immutable pre==post" % len(pre))
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(payload)
    c1 = json.loads(payload.decode())["condition1_independent_intersection"]
    c2 = json.loads(payload.decode())["condition2_full_byte_large_files"]
    c3 = json.loads(payload.decode())["condition3_discrepancy_register"]
    print("WROTE %s (%d bytes)" % (OUT_REL, len(payload)))
    print("inputs immutable pre==post:", len(pre))
    print("942∩718 computed sizes %d/%d intersection %d"
          % (c1["unannotated_tier1"]["size_computed"],
             c1["incomplete_data_audit_pc"]["size_computed"],
             c1["intersection"]["count"]))
    print(">40MiB files %d statuses %s"
          % (len(c2["files"]),
             {s: sum(1 for e in c2["files"] if e["status"] == s)
              for s in ("VERIFIED", "CONFLICT", "UNRESOLVED")}))
    print("discrepancy counts", c3["counts"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
