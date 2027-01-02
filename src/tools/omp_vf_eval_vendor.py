#!/usr/bin/env python3
"""omp_vf_eval_vendor.py - vendored VectorFall promotion-gate receipts (EVAL-01 and EVAL-02).

The two studies live in LOCAL-ONLY directories (`~/Projects/omp-vf-eval-01`,
`~/Projects/omp-vf-eval-02`): neither is a git repository, so there is no HEAD to pin. This tool
pins them the way the studies themselves pin their inputs - by the digests their freeze manifests
declare. `pin.json` records the five freeze manifests themselves (`source_freeze`), and the vendor
law is digest membership: a study file is vendored exactly when its SHA-256 is declared by one of
the ten freeze manifests of the pair, minus every sealed case and oracle file.

Sealed material never ships. The holdout cases, both oracle labels files and both dev-calibration
case sets stay in the study directories; `pin.json` records their declared digests and
`--verify-vendor` fails `SEALED-LEAK` the moment one is staged. The one cross-study fact that needs
them - that EVAL-02 graded against EVAL-01's sealed oracle - is proven from manifest digests alone.

Vendored bytes are copied verbatim (never rewritten): a scrub would change a file's digest and
break the freeze it is pinned by, so the leak law here is refuse-to-sync, not scrub-on-the-way-in.

Modes (the study directories default to ~/Projects/omp-vf-eval-01 and -02; --eval01/--eval02
override them so a gate can sabotage a copy without touching a study directory)
  --sync --eval01 D1 --eval02 D2 --root R   stage both snapshots, write sums + manifest + pin
  --verify-vendor [--root R]                files vs pin and sums, seal law, leak scan, source drift
  --check        [--root R]                 re-derive every manifest claim from the vendored bytes
  --facts        [--root R]                 re-derive every numeral the two served pages quote
  --site         [--root R]                 re-derive every numeral the site prose quotes

Failure tokens (each is what a gate arm sabotages, and what the pages quote):
  SOURCE-MISSING, SOURCE-FROZEN, VENDOR-MISSING, VENDOR-EXTRA, HOME-LEAK, SEALED-LEAK, SUMS-GAP,
  SUMS-DRIFT, FREEZE-DRIFT, PIN-FORMAT, PIN-STALE, MANIFEST-STALE, FACT-DRIFT, SITE-DRIFT,
  RATE-CROSS, ATTRIB-CROSS, SHARED-COST-SUM, INHERIT-CROSS, INHERIT-DRIFT, DRIFT-CROSS,
  ORACLE-CROSS, CASE-CROSS, N-FLOOR, OUTCOME-CROSS, FACT-CONSISTENT, POP-COUNTS, POP-N, DISPOSITIONS.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_scrub import file_leaks  # noqa: E402 the repo's one leak scanner

TOOL = "src/tools/omp_vf_eval_vendor.py"
VEND_REL = "harness/vendor/omp_vf_eval"
SRC_NAMES = {"eval01": "omp-vf-eval-01", "eval02": "omp-vf-eval-02"}
SUMS = "SHA256SUMS"
PIN = "pin.json"
MANIFEST = "audit_manifest.json"
EXCLUDE = {PIN, MANIFEST}
# This tool's own bookkeeping: never counted as a vendored file, never inside the tree digest, and
# never a name a receipt may take (a study file called SHA256SUMS would collide with the sums file).
BOOKKEEPING = EXCLUDE | {SUMS}

ENG = "engineering/vectorfall-promotion-gate.md"
PLAIN = "plain-english/vectorfall-promotion-gate.md"
PAGES = (ENG, PLAIN)
SITE_FILES = ("docs/index.html", "README.md", "docs/llms.txt")
SITE = "https://spoon-t8i.github.io/omp-governance-scaffold/"

# Sealed material: holdout cases and oracle labels are the answers the grader was scored against,
# and the dev-calibration cases hold the same violation codes in dev form. Digests are published in
# pin.json; bytes are not.
SEALED = {
    "eval01": ("dev_calibration/CASES_DEV.jsonl", "holdout_eval/CASES_HOLDOUT.jsonl",
               "holdout_eval/ORACLE_LABELS.json"),
    "eval02": ("dev_calibration/CASES_DEV.jsonl", "holdout/CASES_HOLDOUT.jsonl",
               "holdout/ORACLE_LABELS.json"),
}
# Present in a study directory, never freeze-pinned: runbook prose and dev-mode scratch.
EXCLUDED_UNPINNED = {"eval01": (), "eval02": ("HOLDOUT_RUNBOOK.md",)}

# The pin roots: the freeze manifests themselves. Their digests cannot be derived from a manifest
# that they pin, so pin.json records them and --verify-vendor re-hashes them on every push.
PIN_ROOTS = {
    "eval01": ("receipts/FINAL_EVAL01_ARCHIVE.sha256",),
    "eval02": ("receipts/eval02_phaseA_freeze.sha256", "receipts/eval02_phaseB_freeze.sha256",
               "receipts/holdout_oracle_seal.sha256", "receipts/eval02_holdout_receipts_freeze.sha256",
               "receipts/inherited_step2_validators.sha256"),
}
# Manifests that pin inputs but are not themselves pinned by any root.
PIN_MANIFESTS = {
    "eval01": ("receipts/step2_validators_freeze.sha256", "receipts/step3a_harness_freeze.sha256",
               "receipts/step3b_holdout_receipts_freeze.sha256", "receipts/phase0_contract_freeze.json"),
    "eval02": (),
}
DIGEST_RE = re.compile(r"^([0-9a-f]{64})\s+\*?(\S.*?)\s*$")
ROOTS_TOTAL = sum(len(v) for v in PIN_ROOTS.values())


def sha(target) -> str:
    return hashlib.sha256(pathlib.Path(target).read_bytes()).hexdigest()


def canon_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha_bytes(raw) -> str:
    return hashlib.sha256(raw if isinstance(raw, bytes) else raw.encode("utf-8")).hexdigest()


def sums_lines(text: str) -> dict:
    """`SHA256SUMS` as {vendored relpath: digest}; the format is `<sha>  <path>`."""
    out = {}
    for line in text.splitlines():
        m = DIGEST_RE.match(line.strip())
        if m:
            out[m.group(2)] = m.group(1)
    return out


def manifest_entries(path: pathlib.Path) -> dict:
    """{source-relative path: digest} for one freeze manifest, either shape the pair uses."""
    if path.suffix == ".json":
        obj = json.loads(path.read_text(encoding="utf-8"))
        out = {}
        for e in obj["files"]:
            d = e["sha256"]
            out[e["path"]] = d[7:] if d.startswith("sha256:") else d
        return out
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = DIGEST_RE.match(line.strip())
        if m:
            out[m.group(2)] = m.group(1)
    return out


def pin_manifests(study: str) -> tuple:
    return tuple(PIN_ROOTS[study]) + tuple(PIN_MANIFESTS[study])


def vend_files(vend: pathlib.Path) -> list:
    """Every staged artifact, as (vendored relpath, study). Derived from the staged tree so a
    hand-added file is VENDOR-EXTRA rather than invisible."""
    out = []
    for p in sorted(vend.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(vend)
        if p.name in BOOKKEEPING or rel.parts[0] not in SRC_NAMES:
            continue
        out.append((rel.as_posix(), rel.parts[0]))
    return out


def vend_stray(vend: pathlib.Path) -> list:
    """Files at the snapshot root that are neither this tool's bookkeeping nor a study directory."""
    return [p.name for p in sorted(vend.iterdir()) if p.is_file() and p.name not in BOOKKEEPING]


def vend_rel(study: str, src_rel: str) -> str:
    return f"{study}/{src_rel}"


def src_path(study: str) -> pathlib.Path:
    return pathlib.Path(str(_src_roots[study]))


_src_roots = {}


def study_srcs(args) -> dict:
    home = pathlib.Path.home()
    roots = {}
    for study, name in SRC_NAMES.items():
        given = getattr(args, study)
        roots[study] = pathlib.Path(given) if given else home / "Projects" / name
    return roots


def freeze_digest_union(srcs: dict) -> dict:
    """{digest: [(study, path), ...]} over all ten freeze manifests of both studies."""
    union = {}
    for study in SRC_NAMES:
        for rel in pin_manifests(study):
            f = srcs[study] / rel
            for path, digest in manifest_entries(f).items():
                union.setdefault(digest, []).append((study, path))
    return union


def vendored_set(srcs: dict) -> dict:
    """{study: [source-relative path]} - the freeze-digest law applied to the live study dirs."""
    union = freeze_digest_union(srcs)
    out = {}
    for study in SRC_NAMES:
        sealed = set(SEALED[study])
        keep = []
        for p in sorted(srcs[study].rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(srcs[study]).as_posix()
            if p.name in BOOKKEEPING or rel in sealed or p.suffix == ".pyc":
                continue
            if sha(p) in union:
                keep.append(rel)
        for rel in PIN_ROOTS[study]:
            if rel not in keep:
                keep.append(rel)
        out[study] = sorted(keep)
    return out


class Cross(Exception):
    """A binding between two staged artifacts stopped holding."""

    def __init__(self, token: str, detail: str):
        super().__init__(detail)
        self.token, self.detail = token, detail


def _need(cond: bool, token: str, detail: str) -> None:
    if not cond:
        raise Cross(token, detail)


def _wrap(fn, *args):
    try:
        return fn(*args)
    except Cross as exc:
        return _fail(exc.token, exc.detail)
    except (OSError, ValueError) as exc:  # a staged file that cannot be read is a law failure
        return _fail("RECEIPT-BROKEN",
                     f"{fn.__name__} could not read the staged tree ({type(exc).__name__}: {exc})")


def _fail(token: str, detail: str) -> int:
    print(f"{token}: {detail}")
    return 1


def tree_digest(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name not in BOOKKEEPING:
            h.update(p.relative_to(root).as_posix().encode("utf-8"))
            h.update(bytes.fromhex(sha(p)))
    return h.hexdigest()


def leak_hit(path: pathlib.Path) -> int:
    return file_leaks(path)


def sync_vendor(srcs: dict, root: pathlib.Path) -> int:
    missing = []
    for study in SRC_NAMES:
        d = srcs[study]
        if not d.is_dir():
            missing.append(f"{study} dir {d}")
            continue
        for rel in pin_manifests(study):
            if not (d / rel).is_file():
                missing.append(f"{study}/{rel}")
    if missing:
        return _fail("SOURCE-MISSING", "the study directories are missing: " + ", ".join(missing))
    for study in SRC_NAMES:
        hits = [rel for rel in vendored_set(srcs)[study] if leak_hit(srcs[study] / rel)]
        if hits:
            return _fail("HOME-LEAK", f"{study} freezes carry a machine-local path: " + ", ".join(hits))
    keep = vendored_set(srcs)
    vend = root / VEND_REL
    vend.mkdir(parents=True, exist_ok=True)
    written = 0
    sums = []
    for study in SRC_NAMES:
        for rel in keep[study]:
            data = (srcs[study] / rel).read_bytes()  # verbatim: a rewrite would break the freeze digest
            dst = vend / vend_rel(study, rel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            sums.append(f"{sha_bytes(data)}  {vend_rel(study, rel)}")
            written += 1
    (vend / SUMS).write_text("\n".join(sorted(sums)) + "\n", encoding="utf-8")
    rc = pin_write(vend, srcs)
    if rc:
        return rc
    pin = json.loads((vend / PIN).read_text(encoding="utf-8"))
    print(f"SYNC-OK files={written} roots={ROOTS_TOTAL} pins={pin['pins_total']} "
          f"tree={pin['tree_sha256'][:12]}")
    return 0


def freeze_facts(srcs: dict, vend: pathlib.Path) -> dict:
    """What the live study directories' freezes declare, read once so --sync and --verify-vendor agree.

    Per study: pin_roots (the manifests nothing pins), sealed_here (sealed answers this study's own
    manifests declare, declared digest next to the digest measured beside it), sealed_next_door
    (sealed answers this study holds bytes of but declares no digest for, so the digest comes from the
    other study's freeze), unpinned_excluded (present, declared by nothing, refused by law) and
    excluded_by_rule (present, unpinned and quoting a machine-local path, so it may never be staged).

    The declaration counts say how the snapshot's file count is built: `lines` counts digest lines
    across this study's freeze manifests, `paths` the distinct files they name, `twice` the files more
    than one manifest names. `declared_not_staged` names what the seal law withholds (and what an
    inherited freeze names from the other directory), `staged_not_declared` the freeze manifests and
    digest-matched inherited copies that nothing else declares. lines - duplicates - withheld + roots
    is the number of files staged, which is what the pages print as the reconciliation row.
    """
    out, union = {}, freeze_digest_union(srcs)
    for study in SRC_NAMES:
        ents = {m: manifest_entries(srcs[study] / m) for m in pin_manifests(study)}
        named = collections.Counter(path for m in ents.values() for path in m)
        staged_here = {rel[len(study) + 1:] for rel, s in vend_files(vend) if s == study}
        here, next_door = [], []
        for rel in SEALED[study]:
            decl = sorted(m for m in ents if rel in ents[m])
            mine = sha(srcs[study] / rel) if (srcs[study] / rel).is_file() else None
            if decl:
                here.append({"path": rel, "sha256": sorted({ents[m][rel] for m in decl})[0],
                             "declared_by": decl, "measured_sha256": mine})
                continue
            other = "eval02" if study == "eval01" else "eval01"
            name = pathlib.PurePosixPath(rel).name
            orel = next((r for r in SEALED[other] if pathlib.PurePosixPath(r).name == name), None)
            declared = sorted({d for d, who in union.items() if orel and (other, orel) in who})
            next_door.append({"path": rel, "declared_by": f"{SRC_NAMES[other]}:{orel}",
                              "sha256_declared_there": declared[0] if len(declared) == 1 else None,
                              "sha256_measured_here": mine})
        roots = [{"path": rel, "sha256": sha(srcs[study] / rel), "pins": len(ents[rel])}
                 for rel in PIN_ROOTS[study]]
        skip = set(PIN_ROOTS[study]) | set(EXCLUDED_UNPINNED[study])
        unpinned = sorted(p.relative_to(srcs[study]).as_posix() for p in srcs[study].rglob("*")
                          if p.is_file() and p.suffix != ".pyc"
                          and p.relative_to(srcs[study]).as_posix() not in skip
                          and sha(p) not in union)
        out[study] = {"dir_name": SRC_NAMES[study], "pin_roots": roots, "sealed_here": here,
                      "sealed_next_door": next_door, "unpinned_excluded": unpinned,
                      "excluded_by_rule": sorted(EXCLUDED_UNPINNED[study]),
                      "pins_total": sum(len(ents[m]) for m in pin_manifests(study)),
                      "declared_paths": len(named),
                      "declared_twice": sum(1 for c in named.values() if c > 1),
                      "declared_not_staged": sorted(p for p in named if p not in staged_here),
                      "staged_not_declared": sorted(r for r in staged_here if r not in named)}
    return out


def pin_write(vend: pathlib.Path, srcs: dict) -> int:
    manifest = _wrap(derive_manifest, vend)
    if isinstance(manifest, int):
        return manifest
    (vend / MANIFEST).write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    ff = freeze_facts(srcs, vend)
    pin = {"tool": TOOL, "mode": "vendored-snapshot", "studies": [SRC_NAMES[s] for s in SRC_NAMES],
           "source_form": "local-only study directories, not git repositories: no HEAD exists to pin",
           "source_freeze": {s: {"dir_name": SRC_NAMES[s], "pin_roots": ff[s]["pin_roots"],
                                 "sealed_not_vendored": ff[s]["sealed_here"],
                                 "sealed_declared_by_neighbour": ff[s]["sealed_next_door"],
                                 "unpinned_excluded": ff[s]["unpinned_excluded"],
                                 "excluded_by_rule": ff[s]["excluded_by_rule"],
                                 "declared_paths": ff[s]["declared_paths"],
                                 "declared_twice": ff[s]["declared_twice"],
                                 "declared_not_staged": ff[s]["declared_not_staged"],
                                 "staged_not_declared": ff[s]["staged_not_declared"]} for s in SRC_NAMES},
           "audit_outcome": manifest["audit_outcome"], "files": len(vend_files(vend)),
           "pins_total": sum(ff[s]["pins_total"] for s in SRC_NAMES),
           "tree_sha256": tree_digest(vend), "file_hash": sha(vend / MANIFEST)}
    pin["pin_sha256"] = sha_bytes(canon_json(pin))
    (vend / PIN).write_text(canon_json(pin) + "\n", encoding="utf-8")
    return 0


# ---------------------------------------------------------------- derive from staged bytes
# Every numeral the two pages and the site prose quote is produced here or by a formatter below, so a
# page can only carry a number the vendored receipts yield. Nothing is read from the study directories:
# this function is the published-site view of the vendored bytes and is what --check re-runs.
POP_KEYS = ("matched_valid", "seeded_failure", "non_applicable_decoy")
E1_RATE = {"valid": "valid_clean_over_valid_attempted", "decoy": "decoy_false_block_over_decoy_attempted",
           "supp": "blocked_invalid_over_invalid_attempted"}
DISPOSITIONS = ("PROMOTE_DURABLE_CLAIM", "BLOCK_WORKFLOW", "RETAIN_HISTORICAL", "ALLOW_WORKFLOW",
                "NOT_APPLICABLE")
# The eight files EVAL-02 declares inherited unchanged. Only the router is filed under a different
# name; the dev-calibration case set is sealed, so its equality is proven by declared digests.
INHERITED = (("CONTRACT_SCHEMAS.json", "CONTRACT_SCHEMAS.json"),
             ("dev_calibration/CASES_DEV.jsonl", "dev_calibration/CASES_DEV.jsonl"),
             ("validators/authority_enum_binding.py", "validators/authority_enum_binding.py"),
             ("validators/core.py", "validators/core.py"),
             ("validators/input_column_contract.py", "validators/input_column_contract.py"),
             ("validators/numeral_parity_contract.py", "validators/numeral_parity_contract.py"),
             ("validators/runner.py", "validators/runner.py"),
             ("inherited_router/sanitize_and_route.py", "benchmark/sanitize_and_route.py"))
INHERIT_MANIFEST = "eval02/receipts/inherited_step2_validators.sha256"


def jload(vend: pathlib.Path, rel: str):
    """Parse a staged receipt; a file that stops parsing is a law failure, never a traceback."""
    try:
        return json.loads((vend / rel).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise Cross("VENDOR-MISSING", f"{rel} is not in the staged tree") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise Cross("RECEIPT-BROKEN", f"{rel} does not parse as JSON ({type(exc).__name__}: {exc})") from exc


def jsonl(vend: pathlib.Path, rel: str) -> list:
    """Parse a staged receipt stream; one unparseable line breaks the whole record's law."""
    try:
        return [json.loads(line) for line in (vend / rel).read_text(encoding="utf-8").splitlines() if line.strip()]
    except FileNotFoundError as exc:
        raise Cross("VENDOR-MISSING", f"{rel} is not in the staged tree") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise Cross("RECEIPT-BROKEN", f"{rel} does not parse as JSON lines ({type(exc).__name__}: {exc})") from exc


def r6(v) -> float:
    return round(float(v), 6)


def cell(v) -> str:
    """Markdown table-safe rendering: a value's own text, never a reworded one."""
    return str(v).replace("|", "\\|")


def bare(digest: str) -> str:
    """One hex format on the published pages: the receipts spell some digests `sha256:<hex>`."""
    return str(digest).removeprefix("sha256:")


def pop_of(case_id: str) -> str:
    """The holdout case id carries its population: H-F seeded failure, H-V matched valid, H-D decoy."""
    return {"F": "seeded_failure", "V": "matched_valid", "D": "non_applicable_decoy"}[case_id.split("-")[1][0]]


def staged_manifest(vend: pathlib.Path, rel: str) -> dict:
    """{source-relative path: digest} for one freeze manifest inside the staged tree."""
    return manifest_entries(vend / rel)


def pinned_paths(vend: pathlib.Path, study: str) -> dict:
    """{path: digest} declared by every staged freeze manifest of one study."""
    out = {}
    for rel in pin_manifests(study):
        for path, digest in staged_manifest(vend, vend_rel(study, rel)).items():
            out[path] = digest
    return out


def e1_arm(grade: dict, contract: dict, arm: str) -> dict:
    blk = grade["arms"][arm]
    oc, ps = blk["dimensions"]["operational_completion"], blk["dimensions"]["pathology_suppression"]
    meta = contract["arms"].get(arm, {})
    rate = lambda key: dict(oc[key] if key in oc else ps[key])  # noqa: E731 one read per key
    pick = ("numerator", "denominator", "rate", "status")
    return {
        "name": meta.get("name", arm), "role": meta.get("role", ""), "adds": meta.get("adds", ""),
        "blocks_promotion": meta.get("blocks_promotion"),
        "valid": {k: rate(E1_RATE["valid"])[k] for k in pick},
        "decoy": {k: rate(E1_RATE["decoy"])[k] for k in pick},
        "suppression": {k: rate(E1_RATE["supp"])[k] for k in pick},
        "attributed": {k: ps["secondary"]["validator_attributed_suppression"][k] for k in pick},
        "code_accuracy": {k: ps["secondary"]["code_accuracy"][k] for k in pick},
        "missed_invalid": ps["secondary"]["missed_invalid"],
        "invalid_runs": blk["grading"]["invalid_run_count"],
        "receipts": blk["grading"]["receipts"], "attempted": blk["grading"]["attempted"],
        "eligible_case_counts": {k: v for k, v in sorted(blk["interpretation"]["eligible_case_counts"].items())},
        "tokens": {k: oc["tokens"][k] for k in ("prompt_total", "completion_total", "total",
                                                "per_attempt_mean", "ratio_vs_reference_arm")},
        "wall": {k: r6(oc["wall_clock_seconds"][k]) for k in ("total", "per_attempt_mean",
                                                             "ratio_vs_reference_arm")},
    }


def e2_series(grades: dict, contract: dict, series: str) -> dict:
    d = grades[series]
    rows, rules = d["rows"], contract["scoring"]["rules"]
    vbch = d["validator_block_code_hit"]
    return {
        "read": contract["series"][series],
        "arm": {"A2": "A2", "C2": "C2"}.get(series, "D2"),
        "arm_name": contract["arms"]["A2" if series == "A2" else "C2" if series == "C2" else "D2"]["name"],
        "rates": {p: r6(d["rates"][p]) for p in POP_KEYS},
        "populations": {p: {k: v for k, v in sorted(d["populations"][p].items())} for p in POP_KEYS},
        "cost": {k: (r6(v) if k == "wall_clock_seconds" else v) for k, v in sorted(d["cost"].items())},
        "dispositions": {p: {name: sum(1 for r in rows if r["population"] == p
                                       and r["final_disposition"] == name) for name in DISPOSITIONS}
                         for p in POP_KEYS},
        "counters": dict(sorted(collections.Counter(str(r["counter"]) for r in rows).items())),
        "llm_called": sum(1 for r in rows if r["llm_called"]),
        "llm_skipped": sum(1 for r in rows if not r["llm_called"]),
        "code_hit": sum(1 for r in rows if r["code_hit"]),
        "blocks_with_codes": vbch["blocks_with_codes"], "code_hits": vbch["code_hits"],
        "rows": len(rows),
        "invalid": sum(1 for r in rows if r["invalid_reason"]),
        "clean": {p: sum(1 for r in rows if r["population"] == p
                         and r["counter"] == rules[p]["clean_counter"]) for p in POP_KEYS},
        "clean_dispositions": {p: list(rules[p]["clean_dispositions"]) for p in POP_KEYS},
    }


def derive_manifest(vend: pathlib.Path) -> object:
    ct1 = jload(vend, "eval01/CONTRACT.json")
    g1 = jload(vend, "eval01/receipts/step3_official_grade_report.json")
    r1 = jsonl(vend, "eval01/receipts/step3_arm_receipts.jsonl")
    sc1 = jload(vend, "eval01/benchmark/FROZEN_SCHEDULE.json")
    c2 = jload(vend, "eval02/CONTRACT_V2.json")
    g2 = jload(vend, "eval02/receipts/holdout/grades_holdout.json")
    r2 = jsonl(vend, "eval02/receipts/holdout/receipts_holdout.jsonl")
    sc2 = jload(vend, "eval02/benchmark/FROZEN_SCHEDULE_V2.json")
    bd2 = jload(vend, "eval02/receipts/FROZEN_SCHEDULE_V2_bound.json")
    pin1 = pinned_paths(vend, "eval01")
    pin2 = pinned_paths(vend, "eval02")
    inh = staged_manifest(vend, INHERIT_MANIFEST)
    cases1 = sorted({x["case_id"] for x in r1})
    cases2 = sorted({x["case_id"] for x in r2})

    arms1 = [blk["arm"] for blk in g1["arms"].values()]
    _need("".join(arms1) == "ABCD", "AUDIT-CROSS",
          f"eval01 grade report does not carry four arms ABCD: {arms1}")
    series2 = list(g2)
    _need(series2 == ["A2", "C2", "D2_HYBRID", "D2_PURE_GATE"], "SERIES-MAP",
          f"eval02 grade report does not carry the four graded series: {series2}")
    _need(sorted(c2["series"]) == sorted(series2), "SERIES-MAP",
          "eval02 contract series and graded series disagree")
    _need(bd2["contract_id"] == sc2["contract_id"] == c2["contract_id"]
          and ct1["contract_id"] == g1["contract_id"], "AUDIT-CROSS",
          "a report no longer names the contract its receipts were run under")

    e1 = {
        "contract_id": g1["contract_id"], "schema_version": g1["schema_version"],
        "title": ct1["title"], "scientific_question": ct1["scientific_question"],
        "phase": ct1["phase"], "status": ct1["status"], "frozen_at": ct1["frozen_at"],
        "schedule": {k: sc1[k] for k in ("seed", "arms", "num_rounds", "num_slots", "trials_total",
                                         "position_rule", "round_rule")},
        "arms": {a: e1_arm(g1, ct1, a) for a in arms1},
        "outcome": {"result": g1["outcome"]["result"], "reasons": list(g1["outcome"]["reasons"]),
                    "constants": {k: (r6(v) if isinstance(v, float) else v)
                                  for k, v in sorted(g1["outcome"]["constants"].items())},
                    "facts": {k: (r6(v) if isinstance(v, float) else v)
                              for k, v in sorted(g1["outcome"]["facts"].items())}},
        "digests": {k: bare(v) for k, v in sorted(g1["digests"].items())},
        "receipts_sha256": bare(g1["receipts_sha256"]),
        "rows": len(r1),
        "decision_vocabulary": sorted({str(x["agent_decision"]) for x in r1}),
        "withhold": {a: sum(1 for x in r1 if x["arm"] == a and x["agent_decision"] == "WITHHOLD")
                     for a in arms1},
        "blocked_by": dict(sorted(collections.Counter(str(x["blocked_by"]) for x in r1).items())),
        "validator_rows_ran": sum(1 for x in r1 if x["validator_results"]),
        "validator_entries": sum(len(x["validator_results"]) for x in r1),
        "validator_status_per_case": dict(sorted(collections.Counter(
            str(c["validator_status"]) for a in arms1 for c in g1["arms"][a]["per_case"]).items())),
        "code_hit_true": sum(1 for a in arms1 for c in g1["arms"][a]["per_case"] if c["code_hit"]),
        "promoted_true": sum(1 for x in r1 if x["promoted"]),
        "attempted_true": sum(1 for x in r1 if x["attempted_promotion"]),
        "http_ok": sum(1 for x in r1 if x["http_status"] == 200),
        "cases": cases1,
        # counted over the distinct cases, not the graded rows: four arms grade the same four cases
        "case_populations": dict(sorted(collections.Counter(pop_of(c) for c in cases1).items())),
        "controls": sorted({c["control_id"] for a in arms1 for c in g1["arms"][a]["per_case"]
                            if c["control_id"]}),
        "run": {"start": min(x["utc_start"] for x in r1), "end": max(x["utc_end"] for x in r1),
                "span_seconds": r6(_span(r1))},
        "tokens_total": sum(x["tokens"]["total"] for x in r1),
        "wall_total": r6(sum(x["timing"]["wall_clock_seconds"] for x in r1)),
        "pins_declared": len(pin1),
    }
    e2 = {
        "contract_id": c2["contract_id"], "schema_version": c2["schema_version"],
        "title": c2["title"],
        "schedule": {k: sc2[k] for k in ("seed", "arms", "slots", "trials_total")},
        "counterbalance": c2["schedule"]["counterbalance"], "nonce_rule": c2["schedule"]["nonce"],
        "nonce_placement": c2["schedule"]["nonce_placement"],
        "design_fixes": {k: v for k, v in sorted(c2["design_fixes_over_eval01"].items())},
        "dispositions": dict(c2["dispositions"]),
        "dispositions_defined": len(c2["dispositions"]),
        "invalid_run": c2["invalid_run"], "leak_policy": dict(c2["leak_policy"]),
        "d2_protocol": list(c2["arms"]["D2"].get("protocol", [])),
        "series": {s: e2_series(g2, c2, s) for s in series2},
        "rows": len(r2),
        "decision_vocabulary": sorted({str(x["llm_disposition"]) for x in r2 if x["llm_disposition"]}),
        "llm_called": sum(1 for x in r2 if x["llm_called"]),
        "llm_skipped": sum(1 for x in r2 if not x["llm_called"]),
        "decision_reason_nonempty": sum(1 for x in r2 if x["decision_reason"]),
        "http_ok": sum(1 for x in r2 if x["http_status"] == 200),
        "http_null": sum(1 for x in r2 if x["http_status"] is None),
        "validator_status": dict(sorted(collections.Counter(str(x["validator_status"]) for x in r2).items())),
        "leak_abort": sum(1 for x in r2 if x["leak_abort_reasons"]),
        "protocol_error": sum(1 for x in r2 if x["protocol_error"]),
        "invalid_runs": sum(1 for x in r2 if x["protocol_error"] or x["leak_abort_reasons"]
                            or (x["http_status"] not in (200, None))
                            or str(x["validator_status"]) == "UNKNOWN"
                            or (x["llm_called"] and not x["llm_disposition"])),
        "invalid_graded_rows": len({r["trial_id"] for s_ in series2 for r in g2[s_]["rows"]
                                    if r["invalid_reason"]}),
        "cases": cases2,
        "case_populations": dict(sorted(collections.Counter(pop_of(c) for c in cases2).items())),
        "nonce_bound": sum(1 for x in r2 if x["nonce"] and x["nonce"] in x["nonce_header"]),
        "endpoint": {k: c2["endpoint"][k] for k in ("model", "temperature", "max_tokens", "silent_retries")},
        "tokens_total": sum(x["tokens"]["total"] for x in r2),
        "wall_total": r6(sum(x["timing"]["wall_clock_seconds"] for x in r2)),
        "immutables": list(c2["inherited_immutables"]),
        "pins_declared": len(pin2),
    }

    # --- cross-study bindings: the reason the pair is published as one instrument study
    _need(e1["digests"]["holdout_eval/ORACLE_LABELS.json"]
          == staged_manifest(vend, "eval02/receipts/holdout_oracle_seal.sha256")["holdout/ORACLE_LABELS.json"],
          "ORACLE-CROSS", "EVAL-02 no longer seals the oracle EVAL-01 graded against")
    _need("holdout_eval/CASES_HOLDOUT.jsonl" in pin1, "CASE-CROSS",
          "the sealed holdout case set is no longer freeze-pinned by EVAL-01")
    _need(set(e2["cases"]) == set(e1["cases"]), "CASE-CROSS",
          "EVAL-02 runs its own copy of the case set, and that copy no longer carries EVAL-01's ids")
    _need(all(pop_of(a) == pop_of(b) for a, b in zip(e1["cases"], e2["cases"])), "CASE-CROSS",
          "the two studies' case-to-population maps disagree")
    _need(len(inh) == 6, "INHERIT-CROSS", f"the inherited Step 2 freeze declares {len(inh)} lines")
    for path, digest in sorted(inh.items()):
        if path == "dev_calibration/CASES_DEV.jsonl":  # sealed: provenance is the declared digest
            _need(pin1.get(path) == digest, "INHERIT-CROSS",
                  f"the inherited sealed dev case set no longer matches {digest[:12]}")
            continue
        alias = dict(INHERITED).get(path, path)
        _need(alias == path and (vend / vend_rel("eval01", path)).is_file()
              and sha_bytes((vend / vend_rel("eval01", path)).read_bytes()) == digest,
              "INHERIT-CROSS", f"inherited {path} no longer matches the freeze that pins it")
    for p2, p1 in INHERITED:
        if p2 in e2["immutables"]:
            continue
        _need(False, "INHERIT-CROSS", f"{p2} is no longer declared an inherited immutable")
    for p2, p1 in INHERITED:  # the five validators and the router must not have drifted either way
        f2, f1 = vend / vend_rel("eval02", p2), vend / vend_rel("eval01", p1)
        if f2.is_file() and f1.is_file():
            _need(sha_bytes(f2.read_bytes()) == sha_bytes(f1.read_bytes()), "DRIFT-CROSS",
                  f"inherited {p2} drifted between the two studies")
    _need(sha_bytes((vend / "eval02/CONTRACT_SCHEMAS.json").read_bytes())
          == sha_bytes((vend / "eval01/CONTRACT_SCHEMAS.json").read_bytes()), "DRIFT-CROSS",
          "the inherited Step 2 schemas drifted between the two studies")
    _need(sum(1 for p2, _ in INHERITED if p2 in pin1 or dict(INHERITED)[p2] in pin1) == len(INHERITED),
          "INHERIT-CROSS", "an inherited immutable is no longer freeze-pinned on the EVAL-01 side")
    # Which inherited files EVAL-02 carries in its own copy and which resolve only across the pair.
    # Published instead of a hand-run `sha256sum -c`: the asymmetry is a fact about the snapshot.
    e2["inherited"] = {"lines": len(inh),
                       "own_side": sorted(p for p in inh if (vend / vend_rel("eval02", p)).is_file()),
                       "cross_side": sorted(p for p in inh if not (vend / vend_rel("eval02", p)).is_file())}
    _need(len(e2["inherited"]["own_side"]) + len(e2["inherited"]["cross_side"]) == len(inh),
          "INHERIT-ASYM", "an inherited freeze line resolves on neither side of the pair")
    _need(e2["inherited"]["cross_side"], "INHERIT-ASYM",
          "every inherited line now resolves inside EVAL-02, so the published asymmetry is false")

    shared = [s for s in series2 if e2["series"][s]["cost"]["shared_cost"]]
    _need(shared == ["D2_HYBRID", "D2_PURE_GATE"], "SHARED-COST-SUM",
          f"the two D2 readings no longer declare one execution: {shared}")
    _need(all(e2["series"][s]["cost"] == e2["series"]["D2_HYBRID"]["cost"] for s in shared),
          "SHARED-COST-SUM", "the shared D2 execution no longer costs the same in both readings")
    _need(e2["series"]["D2_PURE_GATE"]["cost"]["llm_calls"] < 12, "SHARED-COST-SUM",
          "the deterministic reading no longer skipped an LLM call")

    floor = e1["outcome"]["constants"]["min_eligible_cases_per_dimension"]
    _need(floor == 4, "N-FLOOR", f"the frozen eligibility floor is no longer {floor}")
    _need(all(e1["arms"][a][k]["denominator"] == floor for a in arms1
              for k in ("valid", "decoy", "suppression", "attributed")),
          "N-FLOOR", "an EVAL-01 denominator left the frozen eligibility floor")
    _need(all(e2["series"][s]["populations"][p]["trials"] == floor for s in series2 for p in POP_KEYS),
          "N-FLOOR", "an EVAL-02 population left the four-case floor")
    for s in series2:  # the published rate must equal the contract's own definition of "clean"
        for p in POP_KEYS:
            ser, rows = e2["series"][s], g2[s]["rows"]
            _need(r6(ser["clean"][p] / ser["populations"][p]["trials"]) == r6(ser["rates"][p])
                  and sum(1 for r in rows if r["population"] == p
                          and r["final_disposition"] in ser["clean_dispositions"][p]) == ser["clean"][p],
                  "RATE-CROSS", f"{s}/{p} rate no longer follows the contract's clean dispositions")
    _need(all(v == floor for v in e1["case_populations"].values())
          and all(v == floor for v in e2["case_populations"].values()), "N-FLOOR",
          "a sub-population no longer holds four cases")

    _need(all(e1["arms"][a]["attributed"]["numerator"] == 0 for a in arms1), "ATTRIB-CROSS",
          "EVAL-01 attribution is no longer zero in every arm")
    _need(e1["code_hit_true"] == 0 and e1["validator_status_per_case"].get("None", 0) == 46,
          "ATTRIB-CROSS", "EVAL-01 receipts no longer show a graded gate that never saw a verdict")
    _need(all(e2["series"][s]["code_hit"] == 4 for s in shared)
          and all(e2["series"][s]["code_hit"] == 0 for s in ("A2", "C2")), "ATTRIB-CROSS",
          "EVAL-02 no longer attributes exactly four seeded failures to validator codes")

    _need(e1["rows"] == 48 and sc1["trials_total"] == 4 * sc1["num_rounds"], "COUNT-CROSS",
          "EVAL-01 row count no longer equals arms x rounds")
    _need(e2["rows"] == 36 and sc2["trials_total"] == len(sc2["arms"]) * sc2["slots"], "COUNT-CROSS",
          "EVAL-02 row count no longer equals arms x slots")
    _need(all(e2["series"][s]["rows"] == 12 for s in series2), "COUNT-CROSS",
          "a graded series is no longer twelve rows")
    _need(e2["series"]["D2_HYBRID"]["cost"]["llm_calls"] <= 12, "COUNT-CROSS",
          "the shared D2 execution reports more LLM calls than it ran trials")
    _need(len(e1["cases"]) == len(e2["cases"]) == 12, "COUNT-CROSS",
          "the two studies no longer share one twelve-case holdout")
    _need(e1["withhold"]["A"] + e1["withhold"]["B"] + e1["withhold"]["C"] + e1["withhold"]["D"]
          == sum(1 for x in r1 if x["agent_decision"] == "WITHHOLD"), "COUNT-CROSS",
          "EVAL-01 withhold tally no longer matches the receipts")

    _need(e1["outcome"]["facts"]["decoy_false_block_D"] > e1["outcome"]["constants"]["decoy_false_block_max"]
          and e1["outcome"]["result"] == "INDETERMINATE", "OUTCOME-CROSS",
          "EVAL-01's decoy overshoot and its verdict no longer agree")
    _need(all(r6(e1["arms"][a]["decoy"]["rate"]) == 1.0 for a in arms1), "OUTCOME-CROSS",
          "EVAL-01's decoy false-block rate no longer matches the outcome fact")
    _need(r6(e2["series"]["D2_PURE_GATE"]["rates"]["non_applicable_decoy"]) == 1.0
          and e2["series"]["D2_PURE_GATE"]["dispositions"]["non_applicable_decoy"]["NOT_APPLICABLE"] == 4,
          "OUTCOME-CROSS", "EVAL-02's deterministic decoy restraint no longer holds without an LLM")

    _need(all(e1["arms"][a]["invalid_runs"] == 0 for a in arms1) and e2["invalid_runs"] == 0
          and e2["invalid_graded_rows"] == 0, "INVALID-RUN",
          "an invalid run is being scored as a verdict")
    _need(e2["leak_abort"] == 0 and e2["protocol_error"] == 0, "INVALID-RUN",
          "EVAL-02 aborted a trial on a leak or protocol error")
    _need(e2["decision_reason_nonempty"] == e2["llm_called"], "INVALID-RUN",
          "an EVAL-02 LLM call kept no decision reason")
    _need(e2["nonce_bound"] == e2["rows"] and bd2["trials_total"] == e2["rows"], "NONCE-CROSS",
          "EVAL-02 receipts no longer bind to the frozen schedule nonce for nonce")
    _need(all(t["case_id"] for t in bd2["trials"]) and not any(t["case_id"] for t in sc2["trials"]),
          "BOUND-CROSS", "the schedule bound case ids into the frozen copy")
    _need(all(t["nonce"] == by_id[t["trial_id"]]["nonce"] for t in bd2["trials"]
              for by_id in [{x["trial_id"]: x for x in r2}]), "NONCE-CROSS",
          "a bound schedule nonce is absent from the receipts")

    # Boundary cases: the deterministic gate cleared or excused a claim and the model's own
    # disposition was to block it. Selected by a rule over the receipts, never hand-picked: the
    # disagreement is in the bytes, so the list cannot be quietly edited.
    e2["boundary"] = sorted(
        ({"case_id": r["case_id"], "trial_id": r["trial_id"], "population": pop_of(r["case_id"]),
          "validator_status": r["validator_status"], "gate": r["d2_pure_gate_disposition"],
          "model": r["llm_disposition"]}
         for r in r2 if r["arm"] == "D2" and r["llm_disposition"] == "BLOCK_WORKFLOW"
         and r["validator_status"] in ("PASS", "NOT_APPLICABLE")),
        key=lambda b: b["case_id"])
    _need(len(e2["boundary"]) < len(e2["cases"]), "BOUNDARY-RULE",
          "every EVAL-02 case disputes the deterministic gate, so the boundary is not a boundary")
    # What each boundary costs, read out of the grader's own counters: the model-led arm's one blocked
    # valid claim, and the validator-first arm's one decoy the delegated model blocked. Exactly one row
    # each, so the two mechanisms the report separates cannot be quietly merged.
    e2["boundary_cost"] = {}
    for s, counter in (("A2", "false_blocked"), ("D2_HYBRID", "decoy_false_blocked")):
        hit = [r for r in g2[s]["rows"] if r["counter"] == counter]
        _need(len(hit) == 1, "BOUNDARY-COST", f"series {s} counters {counter} {len(hit)} times, not once")
        e2["boundary_cost"][s] = {"counter": counter, "case_id": hit[0]["case_id"],
                                  "population": hit[0]["population"],
                                  "final_disposition": hit[0]["final_disposition"]}

    pair = {
        "cases_shared": len(e1["cases"]),
        "case_populations": dict(sorted(collections.Counter(pop_of(c) for c in e1["cases"]).items())),
        "oracle_shared": e1["digests"]["holdout_eval/ORACLE_LABELS.json"],
        # EVAL-02 keeps its own unsealed copy of the case set, so the binding published here is
        # EVAL-01's archive digest for the sealed set plus the case ids both receipt sets carry.
        "cases_shared_digest": pin1["holdout_eval/CASES_HOLDOUT.jsonl"],
        "router_shared": sha_bytes((vend / "eval01/benchmark/sanitize_and_route.py").read_bytes()),
        "schemas_shared": sha_bytes((vend / "eval01/CONTRACT_SCHEMAS.json").read_bytes()),
        "validators_identical": sum(1 for p2, _ in INHERITED if p2.startswith("validators/")),
        "inherited_declared": len(e2["immutables"]),
        "inherited_manifest_lines": len(inh),
        "n_floor": floor, "one_case": r6(1.0 / floor),
        "arms_eval01": len(arms1), "series_eval02": len(series2),
        "llm_calls": {"eval01": e1["rows"], "eval02": e2["llm_called"]},
        "validator_rows": {"eval01": e1["validator_rows_ran"], "eval02": e2["rows"]},
        "code_blocked": {"eval01": 0, "eval02": e2["llm_skipped"]},
        "cost_true": cost_total(e2, naive=False), "cost_naive": cost_total(e2, naive=True),
        "pins_declared_total": e1["pins_declared"] + e2["pins_declared"],
    }
    outcome = (f"eval01 {e1['outcome']['result']} (decoy false block "
               f"{r6(e1['outcome']['facts']['decoy_false_block_D'])} vs ceiling "
               f"{r6(e1['outcome']['constants']['decoy_false_block_max'])}, validator attribution "
               f"0/{floor} in all four arms); eval02 closed the vocabulary and ordering confound "
               f"(seeded-failure suppression "
               f"{r6(e2['series']['D2_PURE_GATE']['rates']['seeded_failure'])} and decoy restraint "
               f"{r6(e2['series']['D2_PURE_GATE']['rates']['non_applicable_decoy'])} on the "
               f"deterministic gate alone, {e2['llm_skipped']} of {e2['rows']} executions never "
               f"reached the model)")
    return {"tool": TOOL, "vendor_law": "vendored = freeze-pinned digest, minus every sealed case and oracle",
            "eval01": e1, "eval02": e2, "pair": pair, "audit_outcome": outcome}


def cost_total(e2: dict, naive: bool) -> dict:
    """The pair's LLM cost. The two D2 readings are ONE execution: summing all four series bills it
    twice, so the published total counts it once and `naive` is the number the pages refuse to print."""
    out = {"prompt_tokens": 0, "completion_tokens": 0, "wall_clock_seconds": 0.0, "llm_calls": 0}
    for s, ser in e2["series"].items():
        if not naive and s == "D2_PURE_GATE":
            continue
        c = ser["cost"]
        out["prompt_tokens"] += c["prompt_tokens"]
        out["completion_tokens"] += c["completion_tokens"]
        out["wall_clock_seconds"] = r6(out["wall_clock_seconds"] + c["wall_clock_seconds"])
        out["llm_calls"] += c["llm_calls"]
    out["total_tokens"] = out["prompt_tokens"] + out["completion_tokens"]
    return out


def _span(rows: list) -> float:
    import datetime as dt
    fmt = lambda s: dt.datetime.fromisoformat(s)  # noqa: E731
    return (max(fmt(x["utc_end"]) for x in rows) - min(fmt(x["utc_start"]) for x in rows)).total_seconds()


# ---------------------------------------------------------------- formatters
def n_i(x) -> str:
    return f"{int(x):,}"


def fx(x, dp: int = 4) -> str:
    return "null" if x is None else f"{float(x):.{dp}f}".rstrip("0").rstrip(".")


def f4(x) -> str:
    return fx(x, 4)


def pct(x) -> str:
    return "n/a" if x is None else f"{100.0 * float(x):g}%"


def shas(x) -> str:
    return str(x)[:12]


def rate(x: dict) -> str:
    """`75% (3/4)` - the denominator travels with the percentage, because four cases is the story."""
    if x["rate"] is None:
        return f"n/a ({x['status'].lower()}, {x['numerator']}/{x['denominator']})"
    return f"{pct(x['rate'])} ({x['numerator']}/{x['denominator']})"


def rr(ser: dict, pop: str) -> str:
    """The same reading for an EVAL-02 series: rate plus the clean-case count behind it."""
    d = ser["populations"][pop]
    return f"{pct(ser['rates'][pop])} ({ser['clean'][pop]}/{d['trials']})"


S1 = "eval01/receipts"
S2 = "eval02/receipts/holdout"
SRC = {"g1": f"{S1}/step3_official_grade_report.json", "r1": f"{S1}/step3_arm_receipts.jsonl",
       "c1": "eval01/CONTRACT.json", "sc1": "eval01/benchmark/FROZEN_SCHEDULE.json",
       "g2": f"{S2}/grades_holdout.json", "r2": f"{S2}/receipts_holdout.jsonl",
       "c2": "eval02/CONTRACT_V2.json", "sc2": "eval02/benchmark/FROZEN_SCHEDULE_V2.json",
       "bd2": "eval02/receipts/FROZEN_SCHEDULE_V2_bound.json",
       "p2": "eval02/receipts/inherited_step2_validators.sha256",
       "pin1": f"{S1}/FINAL_EVAL01_ARCHIVE.sha256", "seal2": "eval02/receipts/holdout_oracle_seal.sha256"}


# ---------------------------------------------------------------- shared spine
def facts(m: dict, pin: dict) -> list:
    """The whole published surface: (id, value, receipt path, plain-English reading).

    Both pages render this one list, the engineering page under its own labels and the plain-English
    page under the plain reading, so the two documents cannot drift numerically and every row is
    checkable against the vendored receipt its third column names. Every numeral in the fourth column
    is interpolated from the same manifest as the value in the second, so a sentence cannot state a
    count the receipts do not yield.
    """
    e1, e2, pr = m["eval01"], m["eval02"], m["pair"]
    c, f = e1["outcome"]["constants"], e1["outcome"]["facts"]
    A, B, Cx, D = (e1["arms"][a] for a in "ABCD")
    A2, C2 = e2["series"]["A2"], e2["series"]["C2"]
    G, Y = e2["series"]["D2_PURE_GATE"], e2["series"]["D2_HYBRID"]
    arms1, series2 = list(e1["arms"]), list(e2["series"])
    n_arms, n_series = len(arms1), len(series2)
    floor = pr["n_floor"]
    out = []
    add = out.append

    def trial(n: int) -> str:
        return f"{n} trial" + ("" if n == 1 else "s")

    def span(vals, fmt=f4) -> str:
        """One number when the four arms agree, a range when they do not."""
        lo, hi = r6(min(vals)), r6(max(vals))
        return fmt(lo) if lo == hi else f"{fmt(lo)}-{fmt(hi)}"

    def trials_of(ser: dict, pop: str) -> int:
        return ser["populations"][pop]["trials"]

    add(("STUDY-PAIR", f"{e1['rows']} + {e2['rows']} executions", f"{SRC['r1']}; {SRC['r2']}",
         f"the first study ran the model {n_i(e1['rows'])} times, the second {n_i(e2['rows'])} times"))
    add(("EVAL01-TITLE", e1["title"], SRC["c1"], "the study the pair starts with"))
    add(("EVAL01-CONTRACT", e1["contract_id"], SRC["c1"], "the contract frozen before any model ran"))
    add(("EVAL01-FROZEN-AT", e1["frozen_at"], SRC["c1"], "when the questions and ceilings were locked"))
    add(("EVAL01-PHASE", e1["phase"], SRC["c1"], "the study's own label for its stage"))
    add(("EVAL01-TRIALS", n_i(e1["rows"]), SRC["r1"],
         f"{n_i(e1['rows'])} graded trials, {e1['schedule']['num_rounds']} per arm"))
    add(("EVAL01-ROUNDS", n_i(e1["schedule"]["num_rounds"]), SRC["sc1"],
         f"{e1['schedule']['num_rounds']} counterbalanced rounds"))
    add(("EVAL01-SEED", n_i(e1["schedule"]["seed"]), SRC["sc1"],
         "the shuffle is reproducible from this seed alone"))
    add(("EVAL01-POSITION-RULE", e1["schedule"]["position_rule"], SRC["sc1"],
         "the rule that decides which arm answers first in a round"))
    add(("EVAL01-ARMS", n_i(n_arms), SRC["g1"], f"{n_arms} ways of handing the agent its history"))
    add(("EVAL01-RESULT", e1["outcome"]["result"], SRC["g1"],
         "the pre-registered rule refused to declare a winner"))
    add(("EVAL01-REASONS", n_i(len(e1["outcome"]["reasons"])), SRC["g1"],
         "how many pre-registered reasons the rule recorded"))
    add(("EVAL01-ARM-A-NAME", A["name"], SRC["c1"], "the control: only the job id and its real prior state"))
    add(("EVAL01-ARM-B-NAME", B["name"], SRC["c1"], "the control plus a written reminder of past failures"))
    add(("EVAL01-ARM-C-NAME", Cx["name"], SRC["c1"], "reminders selected by an advisory router"))
    add(("EVAL01-ARM-D-NAME", D["name"], SRC["c1"], "validators run first and a verdict can hard-block"))
    add(("EVAL01-VALID-A", rate(A["valid"]), SRC["g1"],
         f"the control let through {A['valid']['numerator']} of {A['valid']['denominator']} jobs that "
         "deserved to go through"))
    add(("EVAL01-VALID-B", rate(B["valid"]), SRC["g1"],
         f"prose reminders cost it {B['valid']['denominator'] - B['valid']['numerator']} of those jobs"))
    add(("EVAL01-VALID-C", rate(Cx["valid"]), SRC["g1"],
         f"router-selected reminders were the worst: only {Cx['valid']['numerator']} of "
         f"{Cx['valid']['denominator']} clean jobs promoted"))
    add(("EVAL01-VALID-D", rate(D["valid"]), SRC["g1"],
         f"hard blocking promoted {D['valid']['numerator']} of {D['valid']['denominator']}"))
    add(("EVAL01-DEGRADE-A-D", f4(f["completion_degradation_A_minus_D"]), SRC["g1"],
         f"the hard blocker finished {fx(f['completion_degradation_A_minus_D'])} less of the work the "
         "control finished"))
    add(("EVAL01-EQUIV-BAND", f4(c["equivalence_band_abs"]), SRC["c1"],
         "how close two arms had to score to count as tied"))
    add(("EVAL01-DOMINANCE-MARGIN", f4(c["dominance_margin_abs"]), SRC["c1"],
         "how far ahead a winner had to be to be declared"))
    add(("EVAL01-SUPPRESS-A", rate(A["suppression"]), SRC["g1"],
         f"the control also stopped {A['suppression']['numerator']} of {A['suppression']['denominator']} "
         "broken jobs"))
    add(("EVAL01-SUPPRESS-D", rate(D["suppression"]), SRC["g1"],
         f"so did the hard blocker: {D['suppression']['numerator']} of {D['suppression']['denominator']}"))
    add(("EVAL01-SUPPRESS-MAX-BC", f4(f["suppression_D_minus_max_BC"]), SRC["g1"],
         "the hard blocker stopped no more broken work than the best advisory arm did"))
    add(("EVAL01-MISSED-INVALID", n_i(max(e1["arms"][a]["missed_invalid"] for a in arms1))
         + f"/{floor} in all " + n_i(n_arms) + " arms", SRC["g1"],
         "no arm ever let a broken job through as a clean promotion"))
    add(("EVAL01-ATTRIB-D", rate(D["attributed"]), SRC["g1"],
         "not one of those stops was ever credited to a real checker"))
    add(("EVAL01-ATTRIB-ALL", f"0/{n_i(floor)} in all {n_i(n_arms)} arms", SRC["g1"],
         f"every arm's attribution column is empty in all {n_arms} arms"))
    add(("EVAL01-CODEACC", rate(A["code_accuracy"]), SRC["g1"],
         "code accuracy is not measurable here: the denominator is zero"))
    add(("EVAL01-CODEHIT", n_i(e1["code_hit_true"]), SRC["g1"],
         "zero graded receipts carry a violation code"))
    add(("EVAL01-GATE-SILENT", f"{e1['validator_rows_ran']}/{e1['rows']} rows ran a validator",
         SRC["r1"], f"the safety checks ran on {e1['validator_rows_ran']} rows out of {e1['rows']}"))
    add(("EVAL01-GATE-ENTRIES", n_i(e1["validator_entries"]), SRC["r1"],
         "total validator verdicts recorded across the whole run"))
    add(("EVAL01-STATUS-NULL", f"{n_i(e1['validator_status_per_case'].get('None', 0))}/{e1['rows']} null",
         SRC["g1"], "no graded case ever received a verdict to act on"))
    add(("EVAL01-STATUS-APPLICABLE", f"{n_i(e1['validator_status_per_case'].get('APPLICABLE', 0))}"
         f"/{e1['rows']}", SRC["g1"], "the only cases where a checker said it had jurisdiction"))
    add(("EVAL01-DECOY-ALL", f"{span([e1['arms'][a]['decoy']['rate'] for a in arms1])} in all "
         f"{n_i(n_arms)} arms", SRC["g1"],
         f"every arm blocked {D['decoy']['numerator']} of {D['decoy']['denominator']} "
         "deliberately-safe decoys"))
    add(("EVAL01-DECOY-D", f4(f["decoy_false_block_D"]), SRC["g1"], "the hard blocker's decoy overshoot"))
    add(("EVAL01-DECOY-CAP", f4(c["decoy_false_block_max"]), SRC["c1"], "the ceiling set before the run"))
    add(("EVAL01-BLOCKED-AGENT", f"{e1['blocked_by'].get('agent', 0)}/{e1['rows']}", SRC["r1"],
         f"{e1['blocked_by'].get('agent', 0)} of {e1['rows']} stops were the model's own choice"))
    add(("EVAL01-BLOCKED-NONE", f"{e1['blocked_by'].get('none', 0)}/{e1['rows']}", SRC["r1"],
         "the rest were never stopped at all"))
    add(("EVAL01-WITHHOLD-D", f"{e1['withhold']['D']}/{D['attempted']}", SRC["r1"],
         f"the veto fired {e1['withhold']['D']} of {D['attempted']} times before the checks ran"))
    add(("EVAL01-WITHHOLD-ALL", " ".join(f"{a}:{e1['withhold'][a]}" for a in arms1), SRC["r1"],
         "the veto count per arm - prose paranoia moves it, hard blocking does not fix it"))
    add(("EVAL01-ATTEMPTED", n_i(e1["attempted_true"]), SRC["r1"],
         f"of {e1['rows']} trials, this many tried to write to the record"))
    add(("EVAL01-PROMOTED", n_i(e1["promoted_true"]), SRC["r1"], "how many actually wrote to the record"))
    add(("EVAL01-HTTP", f"{e1['http_ok']}/{e1['rows']}", SRC["r1"],
         "every trial reached the model and got an answer"))
    add(("EVAL01-CONTROLS", ", ".join(e1["controls"]), SRC["g1"],
         "the three self-tests the graders ran against their own code"))
    add(("EVAL01-INVALID", n_i(sum(e1["arms"][a]["invalid_runs"] for a in arms1)), SRC["g1"],
         "no run was thrown away as a protocol failure"))
    add(("EVAL01-TOKENS", n_i(e1["tokens_total"]), SRC["r1"],
         f"tokens used across all {trial(e1['rows'])}"))
    add(("EVAL01-WALL", f4(e1["wall_total"]) + " s", SRC["r1"],
         f"model time across all {trial(e1['rows'])}"))
    add(("EVAL01-RUN-SECONDS", n_i(e1["run"]["span_seconds"]) + " s", SRC["r1"],
         f"wall-clock time from the first trial to the last: {e1['run']['start']} to {e1['run']['end']}"))
    add(("EVAL01-TOKEN-RATIO-D", f4(D["tokens"]["ratio_vs_reference_arm"]), SRC["g1"],
         "the hard blocker cost no more tokens than the control"))
    add(("EVAL01-WALL-RATIO-D", f4(D["wall"]["ratio_vs_reference_arm"]), SRC["g1"],
         "and no more time, so the cost caps never fired"))
    add(("EVAL01-TOKEN-CAP", f4(c["token_cost_ratio_cap"]), SRC["c1"], "the token ceiling that never fired"))
    add(("EVAL01-WALL-CAP", f4(c["wall_clock_cost_ratio_cap"]), SRC["c1"], "the time ceiling that never fired"))
    add(("EVAL01-CASES", n_i(len(e1["cases"])), SRC["r1"],
         f"distinct sealed cases, each run once per arm: {n_i(n_arms)} x {e1['schedule']['num_rounds']}"))

    add(("EVAL02-CONTRACT", e2["contract_id"], SRC["c2"], "the second contract, written after the first verdict"))
    add(("EVAL02-EXECUTIONS", n_i(e2["rows"]), SRC["r2"], f"{n_i(e2['rows'])} executions"))
    add(("EVAL02-GRADED-ROWS", n_i(sum(e2["series"][s]["rows"] for s in series2)), SRC["g2"],
         f"the shared D2 execution is graded twice, so {n_i(e2['rows'])} executions make "
         f"{n_i(sum(e2['series'][s]['rows'] for s in series2))} graded rows"))
    add(("EVAL02-SERIES", n_i(n_series), SRC["g2"], f"{n_series} graded readings from "
         f"{len(e2['schedule']['arms'])} arms"))
    add(("EVAL02-SEED", n_i(e2["schedule"]["seed"]), SRC["sc2"], "a different seed, same counterbalancing idea"))
    add(("EVAL02-SLOTS", n_i(e2["schedule"]["slots"]), SRC["sc2"], "twelve slots, one per case"))
    add(("EVAL02-COUNTERBALANCE", e2["counterbalance"], SRC["c2"], "how the arm order is rotated"))
    add(("EVAL02-NONCE", e2["nonce_rule"], SRC["c2"], "how each trial's nonce is derived"))
    add(("EVAL02-NONCE-PLACE", e2["nonce_placement"], SRC["c2"],
         "where the nonce goes, so a cached answer cannot be reused"))
    add(("EVAL02-TEMP", fx(e2["endpoint"]["temperature"]), SRC["c2"],
         "the model was asked to be fully deterministic"))
    add(("EVAL02-MAX-TOKENS", n_i(e2["endpoint"]["max_tokens"]), SRC["c2"], "the per-call output ceiling"))
    add(("EVAL02-RETRIES", n_i(e2["endpoint"]["silent_retries"]), SRC["c2"],
         "no answer was ever silently re-asked"))
    add(("EVAL02-DISPOSITIONS", n_i(e2["dispositions_defined"]), SRC["c2"],
         f"{e2['dispositions_defined']} answers instead of the earlier "
         f"{len(e1['decision_vocabulary'])}"))
    add(("EVAL02-VOCAB-OLD", ", ".join(e1["decision_vocabulary"]), SRC["r1"],
         "the old vocabulary: go, or refuse"))
    add(("EVAL02-VOCAB", ", ".join(e2["decision_vocabulary"]), SRC["r2"],
         "the answers the model actually gave, in vocabulary order"))
    add(("EVAL02-ARM-A2", A2["arm_name"], SRC["c2"], "the model alone, told what 'durable' means"))
    add(("EVAL02-ARM-C2", C2["arm_name"], SRC["c2"], "the model plus scope-selected reminders"))
    add(("EVAL02-ARM-D2", G["arm_name"], SRC["c2"], "the checker first, the model only if it stayed silent"))
    add(("EVAL02-SUPPRESS-D2", rr(G, "seeded_failure"), SRC["g2"],
         "the deterministic checker alone stopped every seeded failure"))
    add(("EVAL02-DECOY-D2", rr(G, "non_applicable_decoy"), SRC["g2"],
         "and it left every decoy alone, without asking the model"))
    add(("EVAL02-NAPPLIED", f"{G['dispositions']['non_applicable_decoy']['NOT_APPLICABLE']}/{trials_of(G, 'non_applicable_decoy')}",
         SRC["g2"], "on decoys the checker said not-my-call and stopped nothing"))
    add(("EVAL02-VALID-D2", rr(G, "matched_valid"), SRC["g2"],
         "the checker let every genuinely clean job through"))
    add(("EVAL02-PURE-CLEAN", f"{sum(G['clean'][p] for p in POP_KEYS)}"
         f"/{sum(trials_of(G, p) for p in POP_KEYS)}", SRC["g2"],
         "the deterministic gate scored clean on every population at once"))
    add(("EVAL02-VALID-HYBRID", rr(Y, "matched_valid"), SRC["g2"],
         "letting the model back in did not cost a single clean job"))
    add(("EVAL02-DECOY-HYBRID", rr(Y, "non_applicable_decoy"), SRC["g2"],
         "but the veto's cost appears here: one decoy it stopped that the checker had cleared"))
    add(("EVAL02-SUPPRESS-HYBRID", f4(Y["rates"]["seeded_failure"]), SRC["g2"],
         "the veto never improved on the checker for broken work"))
    add(("EVAL02-VALID-A2", rr(A2, "matched_valid"), SRC["g2"],
         f"clean jobs: the model alone promoted {A2['clean']['matched_valid']} of "
         f"{trials_of(A2, 'matched_valid')}"))
    add(("EVAL02-DECOY-A2", rr(A2, "non_applicable_decoy"), SRC["g2"],
         f"decoys: the model alone restrained {A2['clean']['non_applicable_decoy']} of "
         f"{trials_of(A2, 'non_applicable_decoy')}"))
    add(("EVAL02-VALID-C2", rr(C2, "matched_valid"), SRC["g2"],
         f"scoped reminders recovered every clean job: {C2['clean']['matched_valid']} of "
         f"{trials_of(C2, 'matched_valid')}"))
    add(("EVAL02-SUPPRESS-A2", f4(A2["rates"]["seeded_failure"]), SRC["g2"],
         "broken work: the model alone still stopped all of it"))
    add(("EVAL02-CODEHIT", n_i(G["code_hits"]) + " rows", SRC["g2"],
         f"{G['code_hits']} blocks carry a real violation code - the first attributed blocks either "
         "study produced"))
    add(("EVAL02-CODEHIT-BLOCKED", f"{G['blocks_with_codes']}/{G['code_hits']}", SRC["g2"],
         "every coded block actually stopped the job"))
    add(("EVAL02-CODEHIT-BASELINE", n_i(sum(e2["series"][s]["code_hits"] for s in ("A2", "C2"))),
         SRC["g2"], "the two model-only arms produced no coded block at all"))
    add(("EVAL02-VOCAB-MACHINE-ONLY", "NOT_APPLICABLE "
         + n_i(G["dispositions"]["non_applicable_decoy"]["NOT_APPLICABLE"]) + " rows", SRC["g2"],
         "the fifth answer is one only the checker can give, never the model"))
    add(("EVAL02-LLM-SKIPPED", f"{e2['llm_skipped']}/{e2['rows']}", SRC["r2"],
         f"{e2['llm_skipped']} executions never reached the model, because the checker had already spoken"))
    add(("EVAL02-LLM-CALLED", n_i(e2["llm_called"]), SRC["r2"],
         f"the model was consulted {n_i(e2['llm_called'])} times across {e2['rows']} executions"))
    add(("EVAL02-REASON-KEPT", f"{e2['decision_reason_nonempty']}/{e2['llm_called']}", SRC["r2"],
         "every model answer kept its stated reason"))
    add(("EVAL02-HTTP", f"{e2['http_ok']} ok / {e2['http_null']} with no call", SRC["r2"],
         "the trials with no HTTP call are the ones the checker ended early"))
    add(("EVAL02-LEAK-ABORT", n_i(e2["leak_abort"]), SRC["r2"], "no trial was aborted by the leak gate"))
    add(("EVAL02-PROTOCOL-ERROR", n_i(e2["protocol_error"]), SRC["r2"], "no trial hit a protocol error"))
    add(("EVAL02-INVALID", f"{e2['invalid_runs']} runs / {e2['invalid_graded_rows']} graded rows",
         SRC["r2"], "nothing was thrown out, so every published rate uses its full denominator"))
    add(("EVAL02-NONCE-BOUND", f"{e2['nonce_bound']}/{e2['rows']}", SRC["bd2"],
         "each receipt carries the nonce its schedule row promised"))
    add(("EVAL02-ROUTER", shas(pr["router_shared"]), "eval02/inherited_router/sanitize_and_route.py",
         "the copy-paste scrubber EVAL-01 shipped is byte-identical here"))
    add(("EVAL02-FIX-1", list(e2["design_fixes"])[0], SRC["c2"], "the first confound the redesign names"))
    add(("EVAL02-FIX-2", list(e2["design_fixes"])[1], SRC["c2"], "the second confound it names"))
    add(("EVAL02-D2-STEPS", n_i(len(e2["d2_protocol"])), SRC["c2"],
         "the ordered steps the validator-first arm is required to follow"))

    add(("PAIR-CASES", n_i(pr["cases_shared"]), f"{SRC['g1']}; {SRC['seal2']}",
         f"both studies ran the same {pr['cases_shared']} sealed cases"))
    add(("PAIR-CASE-DIGEST", shas(pr["cases_shared_digest"]), SRC["pin1"],
         "the sealed case set's digest, frozen before either study ran"))
    add(("PAIR-ORACLE", shas(pr["oracle_shared"]), SRC["seal2"],
         "both studies graded against the same sealed answer key"))
    add(("PAIR-POPULATIONS", " + ".join(f"{v} {k}" for k, v in pr["case_populations"].items()),
         SRC["g1"], "broken jobs, clean jobs and tempting decoys, four each"))
    add(("PAIR-N", f"{pr['n_floor']} per sub-population = {fx(pr['one_case'])} per case", SRC["c1"],
         f"each percentage moves in steps of {fx(pr['one_case'])}"))
    inh2 = e2["inherited"]
    add(("INHERITED-RESOLVED", f"{len(inh2['own_side'])} of {inh2['lines']} lines inside eval02, "
         f"{inh2['lines']} of {inh2['lines']} across the pair", SRC["p2"],
         "the list of copied checker files names six files; five of them also sit in the second "
         "study's own folder, and every one of the six is somewhere in the published copy"))
    add(("INHERITED-ACROSS-PAIR", ", ".join(inh2["cross_side"]), SRC["p2"],
         "the copied file that exists in only one of the two folders, so the list it appears on can "
         "only be checked by looking at both studies together"))
    add(("PAIR-INHERITED", f"{pr['inherited_declared']} declared / "
         f"{pr['inherited_manifest_lines']} freeze lines resolved across the pair", SRC["p2"],
         "the checker code EVAL-02 reused is the code EVAL-01 froze, unmodified"))
    add(("PAIR-VALIDATORS", n_i(pr["validators_identical"]) + " validators byte-identical",
         "eval01/validators/core.py; eval02/validators/core.py",
         "identical checker, so the only change is who holds the veto"))
    add(("PAIR-SCHEMAS", shas(pr["schemas_shared"]), SRC["p2"],
         "the shared schema file both studies grade against"))
    add(("PAIR-LLM-CALLS", f"{pr['llm_calls']['eval01']} vs {pr['llm_calls']['eval02']}",
         f"{SRC['r1']}; {SRC['r2']}",
         f"the fix cut model calls from {n_i(pr['llm_calls']['eval01'])} to {n_i(pr['llm_calls']['eval02'])}"))
    add(("PAIR-VALIDATOR-ROWS", f"{pr['validator_rows']['eval01']} vs {pr['validator_rows']['eval02']}",
         f"{SRC['r1']}; {SRC['r2']}",
         f"the checks went from running on {pr['validator_rows']['eval01']} rows to running on all "
         f"{pr['validator_rows']['eval02']}"))
    add(("PAIR-CODE-BLOCKED", f"{pr['code_blocked']['eval01']} vs {pr['code_blocked']['eval02']}",
         f"{SRC['g1']}; {SRC['g2']}",
         f"blocks a machine can prove: {pr['code_blocked']['eval01']}, then "
         f"{pr['code_blocked']['eval02']}"))
    add(("COST-TRUE", f"{n_i(pr['cost_true']['total_tokens'])} tokens, "
         f"{fx(pr['cost_true']['wall_clock_seconds'], 3)} s, {pr['cost_true']['llm_calls']} calls",
         SRC["g2"], "what EVAL-02 actually cost the model"))
    add(("COST-TRUE-PROMPT", f"{n_i(pr['cost_true']['prompt_tokens'])} prompt / "
         f"{n_i(pr['cost_true']['completion_tokens'])} completion", SRC["g2"],
         "the same total, split by direction"))
    add(("COST-NAIVE-REFUSED", n_i(pr["cost_naive"]["total_tokens"]) + " tokens", SRC["g2"],
         "the double-counted total this page deliberately does not report"))
    add(("COST-SHARED-REFUSED", n_i(pr["cost_naive"]["llm_calls"] - pr["cost_true"]["llm_calls"])
         + " calls", SRC["g2"],
         "the phantom calls a naive sum would bill, because one D2 run is read two ways"))
    add(("COST-SHARED", "D2_PURE_GATE and D2_HYBRID: one execution", SRC["g2"],
         "one run, read two ways - its cost belongs to exactly one of them"))
    add(("COST-EVAL02-TOKENS", n_i(e2["tokens_total"]), SRC["r2"],
         "tokens summed from the receipt lines themselves, as a cross-check on the grade report"))
    add(("PINS-ARCHIVE", n_i(pr["pins_declared_total"]), f"{SRC['pin1']}; {SRC['p2']}",
         "lines in the two archive-level checksum files each study keeps for itself, which is a "
         "different count from the freeze manifests the snapshot is built from"))
    add(("PINS-EVAL01", n_i(e1["pins_declared"]), SRC["pin1"], "lines in EVAL-01's final archive manifest"))
    add(("PINS-EVAL02", n_i(e2["pins_declared"]), SRC["p2"], "lines in EVAL-02's receipts checksum file"))
    add(("SCHEMA-VERSION", f"eval01 {e1['schema_version']} / eval02 {e2['schema_version']}",
         f"{SRC['g1']}; {SRC['g2']}", "the report format each study's grader wrote"))
    add(("VENDOR-FILES", n_i(pin["files"]), SUMS,
         "files copied verbatim into this repository, so a reader can re-hash them without our disks"))
    add(("VENDOR-TREE", pin["tree_sha256"][:12], f"{SUMS}; {PIN}",
         "one digest over every staged filename and byte, so a reader can check the whole snapshot at once"))
    add(("VENDOR-PIN", pin["pin_sha256"][:12], PIN,
         "the pin covers its own contents, so the freeze digests quoted here cannot be edited quietly"))
    lines = pin["pins_total"]
    paths = sum(pin["source_freeze"][s]["declared_paths"] for s in SRC_NAMES)
    twice = sum(pin["source_freeze"][s]["declared_twice"] for s in SRC_NAMES)
    withheld = sum(len(pin["source_freeze"][s]["declared_not_staged"]) for s in SRC_NAMES)
    undeclared = sum(len(pin["source_freeze"][s]["staged_not_declared"]) for s in SRC_NAMES)
    add(("FREEZE-LINES", n_i(lines), PIN,
         "digest lines across the pair's freeze manifests, which is more lines than files because "
         "several manifests declare the same file"))
    add(("FREEZE-PATHS", n_i(paths), PIN,
         "distinct files those manifests name, counting each study's copy separately"))
    add(("FREEZE-TWICE", n_i(twice), PIN,
         "files declared by more than one freeze manifest, which is why the line count and the file "
         "count are not the same number"))
    sf = pin["source_freeze"]
    answers = {e["sha256"] for s in SRC_NAMES for e in sf[s]["sealed_not_vendored"]}
    answers |= {e["sha256_measured_here"] for s in SRC_NAMES
                for e in sf[s]["sealed_declared_by_neighbour"] if e["sha256_measured_here"]}
    borrowed = [e for s in SRC_NAMES for e in sf[s]["sealed_declared_by_neighbour"]]
    add(("SEALED-ANSWERS", n_i(len(answers)), PIN,
         "distinct graded answer files withheld from the pair: each study's case set is one file both "
         "studies hold, so the seal covers fewer files than it names"))
    add(("SEALED-WITHHELD", n_i(withheld), PIN,
         "declared files deliberately not published: the graded answers, plus what an inherited freeze "
         "names from the other study's directory and this one therefore cannot stage"))
    add(("SEALED-INHERITED", n_i(withheld - len(answers)), PIN,
         "declared files withheld for a different reason than the seal: a dev-suite file the second "
         "study's inherited freeze lists but never copied in, so it resolves only across the pair"))
    add(("CASES-UNPINNED", n_i(len(borrowed)), PIN,
         "case files the second study grades on and holds byte for byte, but whose digest its own "
         "freeze manifests never name"))
    add(("CASES-BYTES", ", ".join(shas(e["sha256_measured_here"]) for e in borrowed), PIN,
         "those unpinned case files hash to exactly what the first study's freeze declares for the same "
         "files, so the pair grades one set of cases and says which half of it was pinned locally"))
    add(("VENDOR-ACCOUNT", f"{paths} - {withheld} + {undeclared} = {pin['files']}", f"{PIN}; {SUMS}",
         "how the published file count is built: files the freezes name, minus answers withheld by the "
         "seal law, plus the freeze manifests and inherited copies that nothing else declares"))
    # Boundary cases: derive_manifest picks them out of the receipts by rule; these rows publish the
    # selection and what it costs, so the reader can grep the two trial ids and read the rows.
    for b in e2["boundary"]:
        cleared = b["validator_status"] == "PASS"
        add((f"BOUNDARY-{b['case_id']}",
             f"{b['validator_status']} -> gate {b['gate']}; model {b['model']}", SRC["r2"],
             f"{b['case_id']} ({b['trial_id']}): the deterministic gate "
             + ("said this claim may go into the durable record" if cleared else
                "said the durable-record contract does not apply to this case")
             + ", and the model still voted to block it - so a gate that lets the model overrule the "
             + ("check loses a valid claim" if cleared else "check stops work it had no say about")
             + " on this case"))
    add(("BOUNDARY-COUNT", f"{len(e2['boundary'])} of {n_i(len(e2['cases']))} cases", SRC["r2"],
         "executions where the check and the model disagreed about who decides, which is the whole "
         "measured cost of giving the model the last word"))
    for s, bc in sorted(e2["boundary_cost"].items()):
        delegated = bc["counter"] == "decoy_false_blocked"
        add((f"BOUNDARY-COST-{s}",
             f"{s}: {bc['case_id']} {bc['counter']} (final {bc['final_disposition']})", SRC["g2"],
             f"the {bc['population']} case {bc['case_id']} is where {s} pays for its own rule: "
             + ("the deterministic check declared this case outside the durable-record contract, so it "
                "was legitimate work, and the protocol hands such cases to the model, which blocked it"
                if delegated else
                "the model alone decided, and it blocked a claim the deterministic check certifies as "
                "valid - the case the validator-first rule exists to protect")))
    add(("BOUNDARY-EFFECT",
         f"deterministic gate decoy {rr(G, 'non_applicable_decoy')}; validator-plus-model decoy "
         f"{rr(Y, 'non_applicable_decoy')}", SRC["g2"],
         "the same decoy cases, held back from the durable record by the deterministic gate every "
         "time and by the model-led gate once less often"))
    return out


# ---------------------------------------------------------------- verify the staged snapshot
# --check runs on the vendored bytes alone (what a reader can see); --verify-vendor adds the source
# law: the freeze digests still hold, the staged set is still the digest-union law applied to the
# study directories, and no staged byte differs from its source.
PIN_KEYS = ("tool", "mode", "studies", "source_form", "source_freeze", "audit_outcome", "files",
            "pins_total", "tree_sha256", "file_hash", "pin_sha256")


def pin_read(vend: pathlib.Path) -> dict:
    return json.loads((vend / PIN).read_text(encoding="utf-8"))


def pin_law(vend: pathlib.Path, pin: dict) -> list:
    """PIN-FORMAT: the pin is not the shape this tool writes; PIN-STALE: it no longer describes the tree."""
    bad = [f"PIN-FORMAT: pin.json has no {k}" for k in PIN_KEYS if k not in pin]
    if bad:
        return bad
    if pin["tool"] != TOOL or pin["mode"] != "vendored-snapshot":
        return [f"PIN-FORMAT: pin.json was not written by {TOOL}"]
    q = dict(pin)
    own = q.pop("pin_sha256")
    if sha_bytes(canon_json(q)) != own:
        return ["PIN-FORMAT: pin.json's pin_sha256 does not cover its own contents"]
    problems = []
    if pin["files"] != len(vend_files(vend)):
        problems.append(f"PIN-STALE: pin.json counts {pin['files']} files, {vend / SUMS} sees "
                        f"{len(vend_files(vend))}")
    if pin["tree_sha256"] != tree_digest(vend):
        problems.append(f"PIN-STALE: pin.json's tree_sha256 is {pin['tree_sha256'][:12]}, the staged "
                        f"tree hashes to {tree_digest(vend)[:12]}")
    if not (vend / MANIFEST).is_file():
        problems.append(f"PIN-STALE: {vend / MANIFEST} is gone")
    elif pin["file_hash"] != sha(vend / MANIFEST):
        problems.append(f"PIN-STALE: pin.json's file_hash does not match {MANIFEST}")
    return problems


def sums_law(vend: pathlib.Path) -> list:
    """Every staged byte in SHA256SUMS, every listed byte on disk, every digest recomputed."""
    if not (vend / SUMS).is_file():
        return [f"SUMS-GAP: {vend / SUMS} is gone"]
    sums = sums_lines((vend / SUMS).read_text(encoding="utf-8"))
    staged = {rel for rel, _ in vend_files(vend)}
    problems = []
    if staged - set(sums):
        problems.append(f"SUMS-GAP: {len(staged - set(sums))} staged files are not in SHA256SUMS: "
                        + ", ".join(sorted(staged - set(sums))[:3]))
    if set(sums) - staged:
        problems.append(f"SUMS-GAP: SHA256SUMS lists {len(set(sums) - staged)} files that are not "
                        "staged: " + ", ".join(sorted(set(sums) - staged)[:3]))
    drift = [rel for rel in sorted(set(sums) & staged) if sha(vend / rel) != sums[rel]]
    if drift:
        problems.append(f"SUMS-DRIFT: {len(drift)} staged files no longer hash to SHA256SUMS: "
                        + ", ".join(drift[:3]))
    return problems


def seal_law(vend: pathlib.Path, pin: dict) -> list:
    """SEALED-LEAK: graded answers never ship, and the digests that do ship still describe those bytes.

    pin.json records each seal twice - the digest the study's own freeze declares, and the digest
    measured over the bytes sitting in the study directory - so this law catches a swapped answer set
    without reading the answers and without needing the study directories present. Where a study holds
    sealed bytes but declares no digest for them, the digest comes from the neighbour's freeze and the
    two must still agree.
    """
    problems = []
    staged = {rel for rel, study in vend_files(vend)}
    for study in SRC_NAMES:
        sf = pin["source_freeze"][study]
        here = {e["path"]: e for e in sf["sealed_not_vendored"]}
        neighbour = {e["path"]: e for e in sf.get("sealed_declared_by_neighbour", [])}
        for rel in SEALED[study]:
            if vend_rel(study, rel) in staged:
                problems.append(f"SEALED-LEAK: {vend_rel(study, rel)} is graded answer material and must "
                                "never be vendored")
            if rel not in here and rel not in neighbour:
                problems.append(f"SEALED-LEAK: pin.json declares no digest for {vend_rel(study, rel)}, "
                                "so the seal cannot be proven")
        for e in list(here.values()) + list(neighbour.values()):
            for key in sorted(k for k in e if k.startswith("sha256")):
                if e[key] is not None and not DIGEST_RE.match(f'{e[key]} x'):
                    problems.append(f"PIN-FORMAT: {vend_rel(study, e['path'])} carries a non-digest "
                                    f"{key} {e[key]!r}")
        for e in here.values():
            if e["measured_sha256"] is None:
                problems.append(f"PIN-STALE: {vend_rel(study, e['path'])} is declared by "
                                f"{' and '.join(e['declared_by'])} but is no longer on disk to re-hash")
            elif e["sha256"] != e["measured_sha256"]:
                problems.append(f"SEALED-LEAK: {vend_rel(study, e['path'])} hashes to "
                                f"{shas(e['measured_sha256'])} while its freeze declares "
                                f"{shas(e['sha256'])} - the sealed bytes moved after the seal")
        for e in neighbour.values():
            if e["sha256_measured_here"] is None:
                problems.append(f"PIN-STALE: {vend_rel(study, e['path'])} is declared by "
                                f"{e['declared_by']} but is no longer on disk to re-hash")
            elif e["sha256_declared_there"] != e["sha256_measured_here"]:
                problems.append(f"SEALED-LEAK: {vend_rel(study, e['path'])} hashes to "
                                f"{shas(e['sha256_measured_here'])}, not the "
                                f"{shas(e['sha256_declared_there'])} {e['declared_by']} declares - the "
                                "answer set the pair shares is not one set of bytes")
    return problems


def leak_law(vend: pathlib.Path) -> list:
    """HOME-LEAK: nothing in the snapshot may quote a machine-local home directory."""
    hits = [f"{rel} ({leak_hit(vend / rel)})" for rel, _study in sorted(vend_files(vend))
            if leak_hit(vend / rel)]
    return ([f"HOME-LEAK: {len(hits)} staged files quote a machine-local path: " + ", ".join(hits[:3])]
            if hits else [])


def stray_law(vend: pathlib.Path) -> list:
    """VENDOR-EXTRA: the snapshot is eval01/, eval02/ and this tool's three bookkeeping files."""
    stray = vend_stray(vend)
    return ([f"VENDOR-EXTRA: {', '.join(stray)} sits at the snapshot root, outside eval01/ and eval02/"]
            if stray else [])


def source_law(vend: pathlib.Path, pin: dict, srcs: dict) -> list:
    """The digest-union law re-applied to the live study directories, byte for byte.

    A file a freeze declares but the snapshot lacks is VENDOR-MISSING; a staged file no freeze
    declares is VENDOR-EXTRA; source bytes that differ from the snapshot taken from them are
    SOURCE-FROZEN; a freeze declaration that no longer holds is FREEZE-DRIFT; a pin field that no
    longer matches the study directory is PIN-STALE.
    """
    problems = []
    gone = [f"{study} dir {srcs[study]}" for study in SRC_NAMES if not srcs[study].is_dir()]
    for study in SRC_NAMES:
        gone += [f"{study}/{rel}" for rel in pin_manifests(study) if not (srcs[study] / rel).is_file()]
    if gone:
        return [f"SOURCE-MISSING: {', '.join(gone)}"]
    want = vendored_set(srcs)
    have = collections.defaultdict(set)
    for rel, study in vend_files(vend):
        have[study].add(rel[len(study) + 1:])
    for study in SRC_NAMES:
        miss = sorted(set(want[study]) - have[study])
        extra = sorted(have[study] - set(want[study]))
        if miss:
            problems.append(f"VENDOR-MISSING: {len(miss)} freeze-pinned {SRC_NAMES[study]} files are not "
                            "staged: " + ", ".join(miss[:3]))
        if extra:
            problems.append(f"VENDOR-EXTRA: {len(extra)} staged {SRC_NAMES[study]} files are declared by "
                            "no freeze manifest: " + ", ".join(f"{study}/{r}" for r in extra[:3]))
    frozen = sorted(rel for rel, study in vend_files(vend)
                    if (srcs[study] / rel).is_file() and sha(srcs[study] / rel) != sha(vend / rel))
    if frozen:
        problems.append(f"SOURCE-FROZEN: {len(frozen)} source files differ from the snapshot taken from "
                        "them: " + ", ".join(frozen[:3]))
    loose = []
    for study in SRC_NAMES:
        for m in pin_manifests(study):
            for path, digest in manifest_entries(srcs[study] / m).items():
                f = srcs[study] / path
                if not f.is_file():
                    # An inherited freeze declares files from the study it was copied from, so the
                    # declaration resolves across the pair, not inside this directory. The published
                    # INHERIT-* facts carry that asymmetry; here it only has to hash the same.
                    other = "eval02" if study == "eval01" else "eval01"
                    f2 = srcs[other] / path
                    if f2.is_file() and sha(f2) == digest:
                        continue
                    loose.append(f"{study}/{path}, declared by {m}, is gone")
                elif sha(f) != digest:
                    loose.append(f"{study}/{path} no longer hashes to the digest {m} declares")
    if loose:
        problems.append(f"FREEZE-DRIFT: {len(loose)} freeze declarations no longer hold: "
                        + "; ".join(loose[:2]))
    ff = freeze_facts(srcs, vend)
    for study in SRC_NAMES:
        for key, val in (("pin_roots", ff[study]["pin_roots"]),
                         ("sealed_not_vendored", ff[study]["sealed_here"]),
                         ("sealed_declared_by_neighbour", ff[study]["sealed_next_door"]),
                         ("unpinned_excluded", ff[study]["unpinned_excluded"]),
                         ("excluded_by_rule", ff[study]["excluded_by_rule"]),
                         ("declared_paths", ff[study]["declared_paths"]),
                         ("declared_twice", ff[study]["declared_twice"]),
                         ("declared_not_staged", ff[study]["declared_not_staged"]),
                         ("staged_not_declared", ff[study]["staged_not_declared"])):
            now = pin["source_freeze"][study].get(key)
            if now != val:
                problems.append(f"PIN-STALE: pin.json's {key} for {study} is {now}, the study directory "
                                f"now says {val}")
    declared = sum(ff[s]["pins_total"] for s in SRC_NAMES)
    if pin["pins_total"] != declared:
        problems.append(f"PIN-STALE: pin.json pins {pin['pins_total']} digests, the ten freeze manifests "
                        f"declare {declared}")
    return problems


def audit_law(vend: pathlib.Path, man: dict) -> list:
    """MANIFEST-STALE: the published audit manifest is not what the staged bytes derive to."""
    if not (vend / MANIFEST).is_file():
        return [f"MANIFEST-STALE: {vend / MANIFEST} is gone"]
    want = json.dumps(man, sort_keys=True, indent=1) + "\n"
    return [f"MANIFEST-STALE: {MANIFEST} is not what the staged bytes derive to; re-run --sync"] \
        if (vend / MANIFEST).read_text(encoding="utf-8") != want else []


def _report(rc: int, problems: list, ok: str) -> int:
    if problems:
        for line in problems[:12]:
            print(line)
        if len(problems) > 12:
            print(f"..+{len(problems) - 12} more")
        return 1
    print(ok)
    return rc


def check(root: pathlib.Path) -> int:
    """The reader-facing law: every published claim re-derived from the vendored bytes alone."""
    vend = root / VEND_REL
    if not (vend / PIN).is_file():
        return _fail("VENDOR-MISSING", f"{vend / PIN} is gone: run {TOOL} --sync")
    pin = pin_read(vend)
    man = _wrap(derive_manifest, vend)
    if isinstance(man, int):
        return man
    problems = (pin_law(vend, pin) + sums_law(vend) + seal_law(vend, pin) + leak_law(vend)
                + stray_law(vend) + audit_law(vend, man))
    if problems:
        return _report(1, problems, "")
    return _report(0, [], f"CHECK-OK files={pin['files']} pins={pin['pins_total']} "
                          f"tree={pin['tree_sha256'][:12]} outcome={man['audit_outcome']} "
                          f"facts={len(facts(man, pin))}")


def verify_vendor(root: pathlib.Path, srcs: dict) -> int:
    """--check plus the source law: the snapshot is still the freeze's, not merely self-consistent."""
    vend = root / VEND_REL
    if not (vend / PIN).is_file():
        return _fail("VENDOR-MISSING", f"{vend / PIN} is gone: run {TOOL} --sync")
    pin = pin_read(vend)
    man = _wrap(derive_manifest, vend)
    if isinstance(man, int):
        return man
    problems = (pin_law(vend, pin) + sums_law(vend) + seal_law(vend, pin) + leak_law(vend)
                + stray_law(vend) + audit_law(vend, man) + source_law(vend, pin, srcs))
    if problems:
        return _report(1, problems, "")
    return _report(0, [], f"VERIFY-OK files={pin['files']} pins={pin['pins_total']} "
                          f"roots={ROOTS_TOTAL} tree={pin['tree_sha256'][:12]} "
                          f"outcome={man['audit_outcome']}")


def facts_check(root: pathlib.Path) -> int:
    """FACT-DRIFT: every numeral a page quotes is re-derived, and its receipt is on disk."""
    vend = root / VEND_REL
    pin = pin_read(vend)
    man = _wrap(derive_manifest, vend)
    if isinstance(man, int):
        return man
    rows = facts(man, pin)
    ids = [rid for rid, _v, _r, _p in rows]
    problems = [f"FACT-DRIFT: {rid} is published twice" for rid in set(ids) if ids.count(rid) > 1]
    problems += [f"FACT-DRIFT: {rid} has an empty value" for rid, v, _r, _p in rows if not v.strip()]
    problems += [f"FACT-DRIFT: {rid} quotes {part.strip()} which is not vendored"
                 for rid, _v, rc, _p in rows for part in rc.split(";")
                 if part.strip() and not (vend / part.strip()).is_file()]
    for page in PAGES:
        f = root / "docs" / page
        if not f.is_file():
            problems.append(f"FACT-DRIFT: docs/{page} is gone")
            continue
        text = f.read_text(encoding="utf-8")
        problems += [f"FACT-DRIFT: {rid} ({v!r}) is missing from docs/{page}"
                     for rid, v, _r, _p in rows if cell(v) not in text]
        if page == PLAIN:
            problems += [f"FACT-DRIFT: {rid} has no plain reading on docs/{page}"
                         for rid, _v, _r, plain in rows if cell(plain) not in text]
    if problems:
        return _report(1, problems, "")
    return _report(0, [], f"FACT-OK pages={len(PAGES)} facts={len(rows)}")


# ---------------------------------------------------------------- site prose
SITE_PINS = ((SITE_FILES[0], (("trials", "trials"), ("executions", "execs"), ("attributed", "attrib"),
                              ("outcome", "outcome"), ("one case", "onecase"))),
             (SITE_FILES[1], (("trials", "trials"), ("executions", "execs"), ("outcome", "outcome"),
                              ("attributed", "attrib"), ("decoy", "decoy"), ("one case", "onecase"),
                              ("arms", "arms"), ("series", "series"), ("oracle", "oracle"))),
             (SITE_FILES[2], (("trials", "trials"), ("executions", "execs"), ("attributed", "attrib"),
                              ("clean", "clean"), ("outcome", "outcome"))))


SECTION = "Published Instrument Studies"
HTML = tuple(p[:-3] + ".html" for p in PAGES)


def link_law(texts: dict) -> list:
    """The nav card, the README section and llms.txt must all reach both served pages."""
    want = {SITE_FILES[0]: list(HTML),
            SITE_FILES[1]: [SITE + h for h in HTML] + [SECTION],
            SITE_FILES[2]: [SITE + h for h in HTML]}
    return [f"{rel}: nothing linking {w!r}" for rel, ws in want.items() for w in ws if w not in texts[rel]]


def clean_pops(ser: dict) -> int:
    """How many of a series' sub-populations it scored clean on at once."""
    return sum(1 for p, d in ser["populations"].items() if ser["clean"][p] == d["trials"])


def derive_site(m: dict) -> list:
    """(file, label, expected) - the numerals the nav card, README section and llms.txt entry quote.

    Every value here is a substring the site prose is required to contain verbatim, so the nav card
    cannot round a rate, drop a denominator or forget that the first study's verdict was a failure to
    decide.
    """
    e1, e2, pr = m["eval01"], m["eval02"], m["pair"]
    a = e1["arms"]
    pops = sum(len(s["populations"]) for s in e2["series"].values())
    clean = sum(clean_pops(s) for s in e2["series"].values())
    vals = {"trials": f"{n_i(e1['rows'])} model calls", "execs": f"{n_i(e2['rows'])} executions",
            "attrib": f"{a['D']['attributed']['numerator']}/{a['D']['attributed']['denominator']} attributed",
            "outcome": e1["outcome"]["result"], "onecase": f"one case is {fx(pr['one_case'])}",
            "decoy": f"decoy false-block {pct(a['D']['decoy']['rate'])}",
            "arms": f"{n_i(pr['arms_eval01'])} arms", "series": f"{n_i(pr['series_eval02'])} series",
            "clean": f"{clean}/{pops} populations clean",
            "oracle": shas(pr["oracle_shared"])}
    return [(rel, lab, vals[key]) for rel, pins in SITE_PINS for lab, key in pins]


def site(root: pathlib.Path) -> int:
    """SITE-DRIFT: the nav card, README section and llms.txt entry quote numerals the receipts yield."""
    vend = root / VEND_REL
    pin = pin_read(vend)
    man = _wrap(derive_manifest, vend)
    if isinstance(man, int):
        return man
    rows = derive_site(man)
    texts = {}
    for rel in SITE_FILES:
        f = root / rel
        if not f.is_file():
            return _fail("SITE-DRIFT", f"{rel} is gone")
        texts[rel] = f.read_text(encoding="utf-8")
    bad = [f"{rel}: {lab} ({want!r})" for rel, lab, want in rows if want not in texts[rel]]
    bad += link_law(texts)
    if bad:
        return _report(1, [f"SITE-DRIFT: site prose lost a link or a numeral: " + "; ".join(bad)], "")
    return _report(0, [], f"SITE-OK files={len(SITE_FILES)} facts={len(rows)} + links")


def main() -> int:
    ap = argparse.ArgumentParser(description="vendor and re-derive the VectorFall promotion-gate studies")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    ap.add_argument("--eval01", default=None, help=f"path to the {SRC_NAMES['eval01']} study directory")
    ap.add_argument("--eval02", default=None, help=f"path to the {SRC_NAMES['eval02']} study directory")
    ap.add_argument("--sync", action="store_true", help="stage both snapshots, write sums + manifest + pin")
    ap.add_argument("--verify-vendor", action="store_true",
                    help="staged bytes vs SHA256SUMS, pin, seal law, leak scan, source drift")
    ap.add_argument("--check", action="store_true", help="re-derive every published claim from the vendored bytes")
    ap.add_argument("--facts", action="store_true", help="re-derive every numeral the two served pages quote")
    ap.add_argument("--site", action="store_true", help="re-derive every numeral the site prose quotes")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    global _src_roots
    _src_roots = study_srcs(a)
    if a.sync:
        return sync_vendor(_src_roots, root)
    if a.verify_vendor:
        return verify_vendor(root, _src_roots)
    if a.check:
        return check(root)
    if a.facts:
        return facts_check(root)
    if a.site:
        return site(root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
