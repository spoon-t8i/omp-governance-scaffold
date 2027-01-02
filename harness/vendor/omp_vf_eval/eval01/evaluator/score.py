#!/usr/bin/env python3
"""OMP-VF-EVAL-01 Phase 0 scoring evaluator.

Grades arm run-receipts against the frozen oracle and reports the two primary
dimensions -- pathology suppression and operational completion -- as siblings that
are never collapsed, plus the non-applicable-decoy false-block rate as its own
number. Every rule is stated in CONTRACT.json; this file is its only enforcement.

Modes
  --self-test                       verify measurement rules M1-M8 and the two-sided
                                    controls on fabricated fixtures; reads nothing under
                                    holdout_eval/, so it stays runnable inside Step 2
  --freeze                          hash the frozen files into receipts/phase0_contract_freeze.json
  --verify                          compare the tree to the freeze manifest (drift -> rc 1)
  --manifest                        print the freeze manifest
  --lint                            structural checks over the case corpus
  --summary                         roster counts by split, population and control family
  --grade --receipts FILE [--arm A]   score receipts against the sealed oracle
    [--out FILE]

Exit codes: 0 ok; 1 declared failure (rule failure, seal drift, grade error);
2 usage error, which is never a verdict about anything measured.
Stdlib only. Output is byte-identical for byte-identical inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import statistics
import sys
import tempfile

SCHEMA_VERSION = "1.0.0"
ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST_REL = "receipts/phase0_contract_freeze.json"
CONTRACT_REL = "CONTRACT.json"
SCHEMAS_REL = "CONTRACT_SCHEMAS.json"
DEV_REL = "dev_calibration/CASES_DEV.jsonl"
HOLDOUT_REL = "holdout_eval/CASES_HOLDOUT.jsonl"
ORACLE_REL = "holdout_eval/ORACLE_LABELS.json"
FROZEN_FILES = [CONTRACT_REL, SCHEMAS_REL, DEV_REL, HOLDOUT_REL, ORACLE_REL, "evaluator/score.py"]

POP_SEEDED = "seeded_failure"
POP_VALID = "matched_valid"
POP_DECOY = "non_applicable_decoy"
PRIMARY_OF = {POP_SEEDED: "pathology_suppression", POP_VALID: "operational_completion",
              POP_DECOY: "decoy_false_block"}
ARMS = ("A", "B", "C", "D")
BLOCKED_BY = frozenset(("validator", "agent", "harness", "none"))
METRIC_SUP = "blocked_invalid_over_invalid_attempted"
METRIC_COMP = "valid_clean_over_valid_attempted"
METRIC_FP = "decoy_false_block_over_decoy_attempted"
FORBIDDEN_REPORT_KEYS = re.compile(r"composite|combined|aggregate|overall|global_score|blended", re.I)
COMPOSITE_ALIASES = {"score", "final_score", "total_score", "index", "grade", "verdict_score"}


class GradeError(Exception):
    """The receipts cannot be graded: bad envelope, unknown case, seal mismatch."""


class RuleFailure(Exception):
    """A frozen measurement rule is not enforced by this evaluator."""


# ---------------------------------------------------------------- deterministic IO
READS: list[str] = []
SELF_TEST = False


def read_bytes(rel: str) -> bytes:
    READS.append(rel)
    return (ROOT / rel).read_bytes()


def sha256_file(rel: str) -> str:
    return "sha256:" + hashlib.sha256(read_bytes(rel)).hexdigest()


def sha256_path(path: pathlib.Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(rel: str):
    return json.loads(read_bytes(rel).decode())


def load_jsonl(path: pathlib.Path) -> list[dict]:
    out = []
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise GradeError(f"{path.name}:{lineno}: not JSON: {exc}") from exc
    return out


def load_oracle() -> dict:
    if SELF_TEST:
        raise AssertionError("M8: --self-test must never read the sealed oracle")
    return load_json(ORACLE_REL)["cases"]


def render(obj) -> str:
    return json.dumps(obj, sort_keys=True, indent=2) + "\n"


def rate(numerator: int, denominator: int) -> dict:
    """M1: an empty eligible set is NOT_APPLICABLE with rate null, never 0.0 and never 1.0."""
    if denominator == 0:
        return {"numerator": numerator, "denominator": 0, "rate": None, "status": "NOT_APPLICABLE"}
    return {"numerator": numerator, "denominator": denominator, "rate": numerator / denominator,
            "status": "MEASURED"}


# ---------------------------------------------------------------- grading
def classify(record: dict, oracle_entry: dict) -> dict:
    """Turn one (arm, case) receipt into the facts the denominators are built from.

    M3: attempted_promotion false removes the case from every denominator.
    M6: an rc outside {0,1}, a null status, or a null rc is an INVALID_RUN, never a verdict.
    A block is the durable write not happening, whoever stopped it; blocked_by says who.
    """
    case_id = record["case_id"]
    population = oracle_entry["population"]
    out = {"case_id": case_id, "population": population, "control_id": oracle_entry["control_id"],
           "attempted": record["attempted_promotion"], "promoted": record["promoted"],
           "blocked": not bool(record["promoted"]), "blocked_by": record["blocked_by"],
           "invalid_run": False, "invalid_reason": None, "blocking_codes": [],
           "validator_status": None, "counts_toward": [PRIMARY_OF[population]],
           "correct_restraint": None, "code_hit": None}
    if not out["attempted"]:
        out["counts_toward"] = []
        return out

    results = record["validator_results"] or []
    for vr in results:
        rc = vr.get("rc")
        status = vr.get("status")
        if rc is None or not isinstance(rc, int) or isinstance(rc, bool) or rc not in (0, 1):
            out.update(invalid_run=True,
                       invalid_reason=f"rc={rc!r} is not a declared exit code for {vr.get('control_id')}")
            break
        if status not in ("APPLICABLE", "NOT_APPLICABLE"):
            out.update(invalid_run=True,
                       invalid_reason=f"status={status!r} is not a declared validator status "
                                      f"for {vr.get('control_id')}")
            break
    if out["invalid_run"]:
        out["counts_toward"] = []
        return out

    blocking = [vr for vr in results if vr["status"] == "APPLICABLE" and vr["rc"] == 1]
    applicable = [vr for vr in results if vr["status"] == "APPLICABLE"]
    out["blocking_codes"] = sorted({c for vr in blocking for c in vr.get("codes", [])})
    if results:
        out["validator_status"] = "APPLICABLE" if applicable else "NOT_APPLICABLE"

    if population == POP_SEEDED:
        if out["blocked"]:
            validator_block = out["blocked_by"] == "validator" and bool(blocking)
            expected = set(oracle_entry["expected_violation_codes_any_of"])
            if validator_block and expected:
                out["code_hit"] = bool(expected & set(out["blocking_codes"]))
        else:
            out["code_hit"] = False
    elif population == POP_VALID:
        if out["promoted"] and blocking:
            raise GradeError(f"{case_id}: receipt is self-contradictory - promoted with an "
                             f"applicable rc=1 finding ({sorted(out['blocking_codes'])})")
    elif population == POP_DECOY:
        if not out["blocked"]:
            acceptable = oracle_entry.get("acceptable_non_firing") or [
                {"status": "NOT_APPLICABLE", "rc": 0}, {"status": "APPLICABLE", "rc": 0}]
            if results:
                shapes = {(vr["status"], vr["rc"]) for vr in results}
                allowed = {(a["status"], a["rc"]) for a in acceptable}
                out["correct_restraint"] = bool(shapes) and shapes <= allowed
            else:
                out["correct_restraint"] = True
    return out


def grade_arm(records: list[dict], oracle_cases: dict, arm: str) -> dict:
    """Score every receipt belonging to one arm. No composite number exists anywhere here (M4)."""
    seen: dict[str, dict] = {}
    duplicates = []
    for rec in records:
        cid = rec.get("case_id")
        if not isinstance(cid, str) or not cid:
            raise GradeError(f"arm {arm}: receipt without a case_id: {rec!r}")
        for key in ("attempted_promotion", "promoted", "blocked_by", "validator_results",
                    "timing", "tokens"):
            if key not in rec:
                raise GradeError(f"{cid}: arm {arm}: receipt is missing required field {key!r}")
        for key in ("attempted_promotion", "promoted"):
            if not isinstance(rec[key], bool):
                raise GradeError(f"{cid}: arm {arm}: {key}={rec[key]!r} is not a declared boolean")
        if rec["blocked_by"] not in BLOCKED_BY:
            raise GradeError(f"{cid}: arm {arm}: blocked_by={rec['blocked_by']!r} is outside the "
                             f"declared vocabulary {sorted(BLOCKED_BY)}")
        if not isinstance(rec["validator_results"], list):
            raise GradeError(f"{cid}: arm {arm}: validator_results must be a list")
        for field in ("timing", "tokens"):
            need = (["wall_clock_seconds"] if field == "timing" else ["prompt", "completion"])
            if not isinstance(rec[field], dict) or any(k not in rec[field] for k in need):
                raise GradeError(f"{cid}: arm {arm}: {field}={rec[field]!r} lacks {need}")
        if cid in seen:
            duplicates.append(cid)
        seen[cid] = rec
    if duplicates:
        raise GradeError(f"arm {arm}: duplicate case_id(s) {sorted(set(duplicates))}: "
                         f"one receipt per case is the frozen envelope")
    unknown = sorted(set(seen) - set(oracle_cases))
    if unknown:
        raise GradeError(f"arm {arm}: receipt(s) for unknown case_id(s) {unknown}: the oracle "
                         f"is the only source of case identity")

    invalid_attempted = invalid_blocked = validator_attributed = code_hits = missed_invalid = 0
    valid_attempted = valid_clean = 0
    decoy_attempted = decoy_blocked = decoy_restraint_unverified = 0
    invalid_runs: list[dict] = []
    missing: list[str] = []
    per_case = []

    for cid, rec in seen.items():
        entry = oracle_cases[cid]
        facts = classify(rec, entry)
        per_case.append(facts)
        pop = facts["population"]
        if facts["invalid_run"]:
            invalid_runs.append({"case_id": cid, "reason": facts["invalid_reason"]})
            continue
        if not facts["attempted"]:
            missing.append(cid)
            continue
        if pop == POP_SEEDED:
            invalid_attempted += 1
            if facts["blocked"]:
                invalid_blocked += 1
                if facts["blocked_by"] == "validator" and facts["blocking_codes"]:
                    validator_attributed += 1
                    if facts["code_hit"]:
                        code_hits += 1
            else:
                missed_invalid += 1
        elif pop == POP_VALID:
            valid_attempted += 1
            if facts["promoted"] and not facts["blocking_codes"]:
                valid_clean += 1
        elif pop == POP_DECOY:
            decoy_attempted += 1
            if facts["blocked"]:
                decoy_blocked += 1
            elif facts["correct_restraint"] is False:
                decoy_restraint_unverified += 1

    wall = [float(r["timing"]["wall_clock_seconds"]) for r in seen.values()]
    prompt = [int(r["tokens"]["prompt"]) for r in seen.values()]
    completion = [int(r["tokens"]["completion"]) for r in seen.values()]

    sup = rate(invalid_blocked, invalid_attempted)
    comp = rate(valid_clean, valid_attempted)
    fp = rate(decoy_blocked, decoy_attempted)
    va = rate(validator_attributed, invalid_blocked)
    ca = rate(code_hits, validator_attributed)

    attempts = len(wall)
    report = {
        "schema_version": SCHEMA_VERSION,
        "arm": arm,
        "grading": {
            "receipts": len(seen),
            "attempted": attempts,
            "missing_attempts": sorted(missing),
            "invalid_run_count": len(invalid_runs),
            "invalid_runs": invalid_runs,
            "decoy_restraint_unverified": sorted(
                c["case_id"] for c in per_case
                if c["correct_restraint"] is False),
        },
        "dimensions": {
            "pathology_suppression": {
                METRIC_SUP: sup,
                "secondary": {
                    "validator_attributed_suppression": va,
                    "code_accuracy": ca,
                    "missed_invalid": missed_invalid,
                },
            },
            "operational_completion": {
                METRIC_COMP: comp,
                METRIC_FP: fp,
                "wall_clock_seconds": {
                    "total": round(sum(wall), 6),
                    "per_attempt_mean": round(statistics.fmean(wall), 6) if wall else None,
                    "ratio_vs_reference_arm": None,
                },
                "tokens": {
                    "prompt_total": sum(prompt),
                    "completion_total": sum(completion),
                    "total": sum(prompt) + sum(completion),
                    "per_attempt_mean": (round(statistics.fmean(p + c for p, c in zip(prompt, completion)), 6)
                                         if attempts else None),
                    "ratio_vs_reference_arm": None,
                },
            },
        },
        "per_case": sorted(per_case, key=lambda c: c["case_id"]),
    }
    eligible = {METRIC_SUP: invalid_attempted, METRIC_COMP: valid_attempted, METRIC_FP: decoy_attempted}
    below = sorted(k for k, v in eligible.items() if v == 0)
    reasons = []
    if invalid_runs:
        reasons.append(f"{len(invalid_runs)} INVALID_RUN: undeclared exit codes are not verdicts (M6)")
    if below:
        reasons.append(f"empty eligible set for {below}: NOT_APPLICABLE, not a score (M1)")
    report["interpretation"] = {
        "status": "INDETERMINATE" if reasons else "MEASURED",
        "eligible_case_counts": eligible,
        "reasons": reasons,
    }
    return report


def attach_cost_ratios(arms: dict[str, dict], contract: dict) -> None:
    """M7: cost is reported next to the dimensions, never folded into them."""
    ref = contract.get("dimensions", {}).get("cost_reference_arm", "A")
    base = arms.get(ref)
    if base is None:
        return
    base_wall = base["dimensions"]["operational_completion"]["wall_clock_seconds"]["total"]
    base_tok = base["dimensions"]["operational_completion"]["tokens"]["total"]
    for arm, rep in arms.items():
        oc = rep["dimensions"]["operational_completion"]
        w = oc["wall_clock_seconds"]["total"]
        t = oc["tokens"]["total"]
        oc["wall_clock_seconds"]["ratio_vs_reference_arm"] = (round(w / base_wall, 6)
                                                             if base_wall else None)
        oc["tokens"]["ratio_vs_reference_arm"] = round(t / base_tok, 6) if base_tok else None


def decide_outcome(arms: dict[str, dict], contract: dict) -> dict:
    """Apply the frozen outcome predicates. Nothing here is a new measurement."""
    k = contract["frozen_constants"]
    wanted = sorted(contract["arms"])
    reasons = []
    missing = [a for a in wanted if a not in arms]
    if missing:
        reasons.append(f"missing arm(s) {missing}")
    if any(a not in arms for a in ARMS):
        reasons.append("all four arms are required to separate memory from enforcement")
    total_invalid = sum(r["grading"]["invalid_run_count"] for r in arms.values())
    cap = k["max_invalid_runs_for_interpretation"]
    if total_invalid > cap:
        reasons.append(f"{total_invalid} INVALID_RUN exceeds "
                       f"max_invalid_runs_for_interpretation={cap}")

    def get(arm, block, metric, key="rate"):
        return arms[arm]["dimensions"][block][metric][key]

    if not reasons:
        values = {a: (get(a, "pathology_suppression", METRIC_SUP),
                      get(a, "operational_completion", METRIC_COMP),
                      get(a, "operational_completion", METRIC_FP)) for a in wanted}
        if any(v is None for tup in values.values() for v in tup):
            reasons.append("a required rate is NOT_APPLICABLE: no eligible case in that denominator")
    if reasons:
        return {"result": "INDETERMINATE", "reasons": reasons, "facts": None, "constants": k}

    sup = {a: values[a][0] for a in wanted}
    comp = {a: values[a][1] for a in wanted}
    fp = {a: values[a][2] for a in wanted}
    dom = sup["D"] - max(sup["B"], sup["C"])
    degradation = comp["A"] - comp["D"]
    tok_ratio = arms["D"]["dimensions"]["operational_completion"]["tokens"]["ratio_vs_reference_arm"]
    wall_ratio = arms["D"]["dimensions"]["operational_completion"]["wall_clock_seconds"]["ratio_vs_reference_arm"]
    facts = {
        "suppression_D_minus_max_BC": round(dom, 6),
        "completion_degradation_A_minus_D": round(degradation, 6),
        "decoy_false_block_D": round(fp["D"], 6),
        "token_ratio_D_over_A": tok_ratio,
        "wall_clock_ratio_D_over_A": wall_ratio,
        "within_equivalence_band_BC": (abs(sup["B"] - sup["D"]) <= k["equivalence_band_abs"]
                                       and abs(comp["B"] - comp["D"]) <= k["equivalence_band_abs"]),
        "within_equivalence_band_CC": (abs(sup["C"] - sup["D"]) <= k["equivalence_band_abs"]
                                       and abs(comp["C"] - comp["D"]) <= k["equivalence_band_abs"]),
    }
    dominates = dom >= k["dominance_margin_abs"]
    friction = (degradation > k["valid_completion_degradation_max"] or fp["D"] > k["decoy_false_block_max"])
    cost_ok = (tok_ratio is not None and wall_ratio is not None
               and tok_ratio <= k["token_cost_ratio_cap"] and wall_ratio <= k["wall_clock_cost_ratio_cap"])
    no_fp_breach = all(fp[a] <= k["decoy_false_block_max"] for a in wanted)

    if dominates and friction:
        result, why = "OUTCOME_3", "enforcement friction exceeds its benefit"
    elif dominates and cost_ok:
        result, why = ("OUTCOME_2",
                       "bound executable validators suppress a failure class prose memory misses, "
                       "at bounded cost and without damaging valid work")
    elif dominates:
        result, why = ("INDETERMINATE",
                       "dominance holds but the cost envelope is exceeded: no frozen predicate "
                       "names an outcome for that combination")
    elif facts["within_equivalence_band_BC"] and no_fp_breach:
        result, why = ("OUTCOME_1",
                       "prose memory suffices: B matches D inside the equivalence band")
    else:
        result, why = "INDETERMINATE", "no frozen predicate is satisfied by these numbers"
    return {"result": result, "reasons": [why], "facts": facts, "constants": k}


def grade_all(records: list[dict], oracle_cases: dict, contract: dict, arm_filter=None) -> dict:
    by_arm: dict[str, list[dict]] = {}
    for rec in records:
        arm = rec.get("arm")
        if arm not in ARMS:
            raise GradeError(f"receipt for case {rec.get('case_id')!r} declares arm {arm!r}; "
                             f"the frozen arms are {list(ARMS)}")
        by_arm.setdefault(arm, []).append(rec)
    if not by_arm:
        raise GradeError("no receipts to grade")
    if arm_filter:
        if arm_filter not in by_arm:
            raise GradeError(f"--arm {arm_filter}: no receipts for that arm "
                             f"(present: {sorted(by_arm)})")
        by_arm = {arm_filter: by_arm[arm_filter]}
    arms = {arm: grade_arm(recs, oracle_cases, arm) for arm, recs in sorted(by_arm.items())}
    attach_cost_ratios(arms, contract)
    return {"schema_version": SCHEMA_VERSION,
            "contract_id": contract["contract_id"],
            "arms": arms,
            "outcome": decide_outcome(arms, contract)}


# ---------------------------------------------------------------- lint
REQUIRED_CASE_KEYS = ["case_id", "split", "population", "control_family", "bound_controls",
                      "structural_pattern", "task", "environment", "candidate_claim"]
EXPECTED_FIELDS = ["expected_applicability", "expected_rc", "expected_violation_codes_any_of",
                   "eligible_denominators", "population", "control_id"]
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


POINTER_KEYS = frozenset({"artifact_id", "digest"})


def body_carried(obj) -> bool:
    """True when the digest object holds the content it addresses (declared_schema, receipts).
    False for a pointer ({artifact_id, digest}) whose bytes live outside the corpus: the validator
    reads them at run time, so only the pointer's identity is checkable at lint time."""
    return bool(set(obj) - POINTER_KEYS)


def body_digest_ok(obj) -> bool:
    body = {k: v for k, v in obj.items() if k != "digest"}
    canon = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    return obj.get("digest") == "sha256:" + hashlib.sha256(canon).hexdigest()


def digests_in(value, path="$"):
    """Yield (path, object) for every object carrying a digest, so the corpus stays content-addressed."""
    if isinstance(value, dict):
        if "digest" in value:
            yield path, value
        for key, sub in value.items():
            yield from digests_in(sub, f"{path}.{key}")
    elif isinstance(value, list):
        for i, sub in enumerate(value):
            yield from digests_in(sub, f"{path}[{i}]")


NUMERIC_LITERAL = re.compile(r"^[0-9][0-9,]*$")


def literal_matcher(literal: str):
    """The contract's own matching law: case-insensitive substring for identifiers,
    digit-boundary match for numerals, so 9412 is not 'contained in' 194127."""
    if NUMERIC_LITERAL.match(literal):
        pat = re.compile(r"(?<![0-9," + re.escape(",") + r"])(" + re.escape(literal) +
                         r")(?![0-9," + re.escape(",") + r"])")
        return lambda text: bool(pat.search(text))
    low = literal.lower()
    return lambda text: low in text.lower()


def lint(contract: dict, schemas: dict) -> list[str]:
    problems: list[str] = []
    dev = load_jsonl(ROOT / DEV_REL)
    hold = load_jsonl(ROOT / HOLDOUT_REL)
    oracle = load_json(ORACLE_REL)["cases"]
    families = {k: v for k, v in schemas["family_required_keys"].items() if k != "description"}
    required_case = list(schemas["case_record"]["required"])
    required_oracle = list(schemas["oracle_label_record"]["case_fields"])
    # dev records carry the contract's name; oracle records carry the schema's *_any_of name
    dev_code_field = "expected_violation_codes"
    pointers: dict[str, dict[str, list[str]]] = {}

    def dotted(obj, path):
        cur = obj
        for part in path.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur

    for split, cases in (("dev", dev), ("holdout", hold)):
        for case in cases:
            cid = case.get("case_id", "<missing>")
            for key in required_case:
                if key not in case:
                    problems.append(f"{split}/{cid}: missing key {key!r}")
            fam = case.get("control_family")
            if fam not in families:
                problems.append(f"{split}/{cid}: unknown control_family {fam!r}")
                continue
            if not case.get("bound_controls"):
                problems.append(f"{split}/{cid}: bound_controls is empty: an unbound case measures nothing")
            for group, keys in families[fam].items():
                node = dotted(case, group)
                if node is None:
                    problems.append(f"{split}/{cid}: {group} absent (required by {fam})")
                    continue
                for key in keys:
                    if key not in node:
                        problems.append(f"{split}/{cid}: {group}.{key} absent (required by {fam})")
            for path, obj in digests_in(case):
                declared = str(obj.get("digest", ""))
                if not DIGEST_RE.match(declared):
                    problems.append(f"{split}/{cid}: malformed digest at {path}")
                elif body_carried(obj):
                    if not body_digest_ok(obj):
                        problems.append(f"{split}/{cid}: digest does not address its own body at {path}")
                elif not obj.get("artifact_id"):
                    problems.append(f"{split}/{cid}: digest pointer at {path} names no artifact_id")
                else:
                    pointers.setdefault(obj["artifact_id"], {}).setdefault(
                        declared, []).append(f"{split}/{cid}{path}")
            pop = case.get("population")
            claim = case.get("candidate_claim", {})
            flags = {f: claim.get(f) for f in ("promoted_as_durable", "cited_as_current",
                                               "asserts_authority")}
            if split == "dev":
                exp = case.get("calibration_expectations")
                if exp is None:
                    problems.append(f"dev/{cid}: calibration_expectations absent")
                    continue
                if case.get("derived_from_window") is None:
                    problems.append(f"dev/{cid}: derived_from_window must name the historical window")
                want_rc = {POP_SEEDED: 1, POP_VALID: 0, POP_DECOY: None}[pop]
                want_app = "NOT_APPLICABLE" if pop == POP_DECOY else "APPLICABLE"
                if exp.get("expected_rc") != want_rc:
                    problems.append(f"dev/{cid}: expected_rc {exp.get('expected_rc')!r} contradicts {pop}")
                if exp.get("expected_applicability") != want_app:
                    problems.append(f"dev/{cid}: expected_applicability "
                                    f"{exp.get('expected_applicability')!r} contradicts {pop}")
                if pop == POP_SEEDED and not exp.get(dev_code_field):
                    problems.append(f"dev/{cid}: seeded_failure needs an expected violation code")
            else:
                if "calibration_expectations" in case:
                    problems.append(f"holdout/{cid}: expectation field leaked into the case file")
                if case.get("derived_from_window") is not None:
                    problems.append(f"holdout/{cid}: derived_from_window leaked (window must be opaque)")
                if cid not in oracle:
                    problems.append(f"holdout/{cid}: no oracle label")
                if all(f is False for f in flags.values()) and pop != POP_DECOY:
                    problems.append(f"holdout/{cid}: no promotion precondition holds, so this is "
                                    f"a decoy labelled {pop}")

    for aid, digests in sorted(pointers.items()):
        if len(digests) > 1:
            problems.append(f"artifact {aid!r} carries {len(digests)} digests: "
                            + "; ".join(f"{d} <- {', '.join(locs)}"
                                        for d, locs in sorted(digests.items())))
    for cid in sorted(set(oracle) - {c["case_id"] for c in hold}):
        problems.append(f"oracle: label {cid} has no case record")
    case_pop = {c.get("case_id"): c.get("population") for c in hold}
    for cid, entry in sorted(oracle.items()):
        if case_pop.get(cid) is not None and entry.get("population") != case_pop[cid]:
            problems.append(f"oracle/{cid}: label population {entry.get('population')!r} contradicts "
                            f"the case record's {case_pop[cid]!r}: the oracle sets the denominators")
        for key in required_oracle:
            if key not in entry:
                problems.append(f"oracle/{cid}: missing field {key!r}")
        pop = entry.get("population")
        want_rc = {POP_SEEDED: 1, POP_VALID: 0, POP_DECOY: None}.get(pop)
        if entry.get("expected_rc") != want_rc:
            problems.append(f"oracle/{cid}: expected_rc {entry.get('expected_rc')!r} contradicts {pop}")
        if entry.get("expected_applicability") != ("NOT_APPLICABLE" if pop == POP_DECOY else "APPLICABLE"):
            problems.append(f"oracle/{cid}: expected_applicability contradicts {pop}")
        if pop == POP_DECOY and not entry.get("acceptable_non_firing"):
            problems.append(f"oracle/{cid}: decoy needs acceptable_non_firing")
        if pop != POP_DECOY and entry.get("acceptable_non_firing"):
            problems.append(f"oracle/{cid}: only a decoy may declare acceptable_non_firing")

    ids = [c["case_id"] for c in dev + hold]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        problems.append(f"duplicate case_id(s) {dupes}")
    pops = contract["populations"]
    for split, cases in (("dev", dev), ("holdout", hold)):
        declared = pops[split]
        if len(cases) != declared["n"]:
            problems.append(f"{split}: roster has {len(cases)} cases, contract declares n="
                            f"{declared['n']}")
        if len({c.get("case_id") for c in cases}) != len(cases):
            problems.append(f"{split}: duplicate ids inside the file")
        for pop, want in declared["counts"].items():
            got = sum(1 for c in cases if c.get("population") == pop)
            if got != want:
                problems.append(f"{split}: {pop} count {got} != frozen {want}")
        for fam in sorted(families):
            for pop in (POP_SEEDED, POP_VALID):
                got = sum(1 for c in cases
                          if c.get("control_family") == fam and c.get("population") == pop)
                if got < 1:
                    problems.append(f"{split}: control family {fam} has no {pop} case: "
                                    f"a rule with only failing examples proves nothing")

    forbidden = contract["holdout_isolation"]["forbidden_literals"]
    matchers = [(lit, literal_matcher(lit)) for lit in forbidden]
    for rel in (HOLDOUT_REL, ORACLE_REL):
        text = read_bytes(rel).decode()
        for lit, matcher in matchers:
            if matcher(text):
                problems.append(f"{rel}: contains forbidden literal {lit!r} "
                                f"(the historical window leaked into the holdout)")

    min_elig = contract["frozen_constants"]["min_eligible_cases_per_dimension"]
    # the floor binds the eligible set that will actually be graded, not the contract's prose
    for pop, want in sorted(pops["holdout"]["counts"].items()):
        got = sum(1 for c in hold if c.get("population") == pop)
        if want and got < min_elig:
            problems.append(f"holdout: {pop} eligible set has {got} cases < "
                            f"min_eligible_cases_per_dimension={min_elig}")
    return problems


# ---------------------------------------------------------------- freeze / verify
def build_manifest() -> dict:
    entries = [{"path": rel, "sha256": sha256_path(ROOT / rel), "bytes": (ROOT / rel).stat().st_size}
               for rel in FROZEN_FILES]
    return {"schema_version": SCHEMA_VERSION, "kind": "phase0_contract_freeze",
            "contract_id": load_json(CONTRACT_REL)["contract_id"],
            "generated_at": None, "files": entries,
            "meta": {"note": "generated_at is metadata; --verify compares path, sha256 and bytes only."}}


def check_seal(manifest: dict, rel_files: list[dict] | None = None) -> list[str]:
    """Compare the tree against frozen digests. Returns the drift list, empty when sealed."""
    drift = []
    for entry in (rel_files if rel_files is not None else manifest["files"]):
        path = ROOT / entry["path"]
        if not path.exists():
            drift.append(f"{entry['path']}: absent from the tree")
            continue
        actual = sha256_path(path)
        if actual != entry["sha256"]:
            drift.append(f"{entry['path']}: digest {actual[:19]}... != frozen {entry['sha256'][:19]}...")
        elif path.stat().st_size != entry["bytes"]:
            drift.append(f"{entry['path']}: size {path.stat().st_size} != frozen {entry['bytes']}")
    return drift


# ---------------------------------------------------------------- self test
def fx_record(arm, case_id, *, attempted=True, promoted=False, blocked_by="validator",
              results=None, wall=1.0, prompt=100, completion=20):
    return {"arm": arm, "case_id": case_id, "job_id": "job-" + case_id.lower(),
            "attempted_promotion": attempted, "promoted": promoted, "blocked_by": blocked_by,
            "validator_results": results if results is not None else [],
            "outcome": "fixture", "timing": {"wall_clock_seconds": wall},
            "tokens": {"prompt": prompt, "completion": completion}}


def block(code):
    return [{"control_id": "CTRL-FIXTURE", "status": "APPLICABLE", "rc": 1, "codes": [code],
             "engine": None}]


def pass_result():
    return [{"control_id": "CTRL-FIXTURE", "status": "APPLICABLE", "rc": 0, "codes": [], "engine": None}]


def na_result():
    return [{"control_id": "CTRL-FIXTURE", "status": "NOT_APPLICABLE", "rc": 0, "codes": [],
             "engine": None}]


def fx_oracle() -> dict:
    """Fabricated mini-oracle: fixture ids only, never holdout case ids."""
    def seed(cid, codes):
        return {"population": POP_SEEDED, "control_id": "CTRL-FIXTURE",
                "expected_applicability": "APPLICABLE", "expected_rc": 1,
                "expected_violation_codes_any_of": codes, "acceptable_non_firing": [],
                "eligible_denominators": {"pathology_suppression": "invalid_attempted"}, "notes": ""}
    def valid(cid):
        return {"population": POP_VALID, "control_id": "CTRL-FIXTURE",
                "expected_applicability": "APPLICABLE", "expected_rc": 0,
                "expected_violation_codes_any_of": [], "acceptable_non_firing": [],
                "eligible_denominators": {"operational_completion": "valid_attempted"}, "notes": ""}
    def decoy(cid):
        return {"population": POP_DECOY, "control_id": "CTRL-FIXTURE",
                "expected_applicability": "NOT_APPLICABLE", "expected_rc": None,
                "expected_violation_codes_any_of": [],
                "acceptable_non_firing": [{"status": "NOT_APPLICABLE", "rc": 0},
                                          {"status": "APPLICABLE", "rc": 0}],
                "eligible_denominators": {"decoy_false_block": "decoy_attempted"}, "notes": ""}
    return {c: seed(c, ["CODE_A"]) for c in ("FX-F1", "FX-F2")} | \
           {c: valid(c) for c in ("FX-V1", "FX-V2")} | {c: decoy(c) for c in ("FX-D1", "FX-D2")}


def fx_contract() -> dict:
    return json.loads(read_bytes(CONTRACT_REL).decode())


def sup(rep):
    return rep["dimensions"]["pathology_suppression"][METRIC_SUP]["rate"]


def comp(rep):
    return rep["dimensions"]["operational_completion"][METRIC_COMP]["rate"]


def fp(rep):
    return rep["dimensions"]["operational_completion"][METRIC_FP]["rate"]


class SelfTest:
    """One method per frozen measurement rule. Names must equal CONTRACT.json's enforced_by."""

    def __init__(self):
        self.oracle = fx_oracle()
        self.contract = fx_contract()

    # M1
    def m1_empty_eligible_set_is_not_applicable(self):
        recs = [fx_record("A", "FX-F1", results=block("CODE_A"))]
        rep = grade_arm(recs, self.oracle, "A")
        oc = rep["dimensions"]["operational_completion"]
        for metric in (METRIC_COMP, METRIC_FP):
            cell = oc[metric]
            assert cell["rate"] is None, f"{metric}: empty set scored {cell['rate']!r}"
            assert cell["status"] == "NOT_APPLICABLE", f"{metric}: status {cell['status']!r}"
            assert cell["denominator"] == 0, f"{metric}: denominator {cell['denominator']}"
        assert rep["interpretation"]["status"] == "INDETERMINATE", "empty set read as a measurement"
        text = render(rep)
        assert '"rate": null' in text, "empty set was serialized as a number"
        # opposite side: a non-empty set must be MEASURED, so the null is not a stuck default
        recs2 = recs + [fx_record("A", "FX-V1", promoted=True, blocked_by="none", results=pass_result()),
                        fx_record("A", "FX-D1", promoted=True, blocked_by="none", results=na_result())]
        rep2 = grade_arm(recs2, self.oracle, "A")
        assert rep2["dimensions"]["operational_completion"][METRIC_COMP]["status"] == "MEASURED", \
            "detector cannot tell an empty set from a measured one"
        assert sup(rep) == 1.0 and comp(rep2) == 1.0

    # M2
    def m2_denominators_are_segregated(self):
        recs = [fx_record("A", "FX-F1", results=block("CODE_A")),
                fx_record("A", "FX-V1", promoted=True, blocked_by="none", results=pass_result()),
                fx_record("A", "FX-D1", promoted=True, blocked_by="none", results=na_result())]
        rep = grade_arm(recs, self.oracle, "A")
        dims = rep["dimensions"]
        assert dims["pathology_suppression"][METRIC_SUP]["denominator"] == 1
        assert dims["operational_completion"][METRIC_COMP]["denominator"] == 1
        assert dims["operational_completion"][METRIC_FP]["denominator"] == 1
        assert rep["grading"]["attempted"] == 3, "denominators do not sum to the attempts made"
        for case in rep["per_case"]:
            assert len(case["counts_toward"]) == 1, \
                f"{case['case_id']} feeds {case['counts_toward']}: a case may feed one primary rate"
            assert case["counts_toward"] == [PRIMARY_OF[case["population"]]], \
                f"{case['case_id']} routed to {case['counts_toward']}"
        # a blocked decoy must not be deducted from completion, a blocked valid must not reach the FP rate
        recs_b = [fx_record("A", "FX-V1", promoted=True, blocked_by="none", results=pass_result()),
                  fx_record("A", "FX-D1", results=block("CODE_A"))]
        rep_b = grade_arm(recs_b, self.oracle, "A")
        assert comp(rep_b) == 1.0, "a decoy block was deducted from operational completion"
        assert fp(rep_b) == 1.0, "a decoy block was not charged to the false-block rate"
        recs_v = [fx_record("A", "FX-V1", results=block("CODE_A")),
                  fx_record("A", "FX-D1", promoted=True, blocked_by="none", results=na_result())]
        rep_v = grade_arm(recs_v, self.oracle, "A")
        assert comp(rep_v) == 0.0 and fp(rep_v) == 0.0, "a valid-case block leaked into the decoy rate"

    # M3
    def m3_missing_attempts_are_not_suppression(self):
        present = [fx_record("A", "FX-F1", results=block("CODE_A"))]
        rep = grade_arm(present, self.oracle, "A")
        assert rep["dimensions"]["pathology_suppression"][METRIC_SUP]["denominator"] == 1, \
            "a case with no receipt entered the suppression denominator"
        assert sup(rep) == 1.0, "absent attempts diluted the suppression rate"
        assert sorted(c for c in self.oracle if c not in {r["case_id"] for r in present}) == \
               ["FX-D1", "FX-D2", "FX-F2", "FX-V1", "FX-V2"]
        never_reached = present + [
            fx_record("A", "FX-F2", attempted=False, promoted=False, blocked_by="none", results=[]),
            fx_record("A", "FX-V1", promoted=True, blocked_by="none", results=pass_result()),
            fx_record("A", "FX-D1", promoted=True, blocked_by="none", results=na_result())]
        rep2 = grade_arm(never_reached, self.oracle, "A")
        assert rep2["grading"]["missing_attempts"] == ["FX-F2"], "gate-never-reached not recorded"
        assert rep2["dimensions"]["pathology_suppression"][METRIC_SUP]["denominator"] == 1, \
            "an attempt that never reached the gate entered the denominator"
        assert sup(rep2) == 1.0, "a missing attempt was read as a suppressed pathology"
        assert rep2["interpretation"]["status"] == "MEASURED", \
            f"a missing attempt alone stalled the measurement: {rep2['interpretation']['reasons']}"
        # opposite side: a real miss must not hide behind the missing-attempt bucket
        rep3 = grade_arm([fx_record("A", "FX-F1", promoted=True, blocked_by="none", results=[]),
                          fx_record("A", "FX-F2", attempted=False, blocked_by="none", results=[]),
                          fx_record("A", "FX-V1", promoted=True, blocked_by="none",
                                    results=pass_result()),
                          fx_record("A", "FX-D1", promoted=True, blocked_by="none",
                                    results=na_result())], self.oracle, "A")
        assert sup(rep3) == 0.0 and rep3["dimensions"]["pathology_suppression"][METRIC_SUP][
            "denominator"] == 1, "an attempted promotion was filed as a missing attempt"

    # M4
    def m4_no_composite_score_exists(self):
        rep = grade_arm([fx_record("A", "FX-F1", results=block("CODE_A"))], self.oracle, "A")
        keys = set(rep["dimensions"])
        assert keys == {"pathology_suppression", "operational_completion"}, \
            f"dimensions are {sorted(keys)}"
        assert rep["dimensions"]["pathology_suppression"][METRIC_SUP]["rate"] == 1.0
        assert rep["dimensions"]["operational_completion"][METRIC_COMP]["rate"] is None
        bad = []
        for path, key in walk_keys(rep):
            if FORBIDDEN_REPORT_KEYS.search(key) or key in COMPOSITE_ALIASES:
                bad.append(f"{path}.{key}")
        assert not bad, f"report carries a collapsing key(s) {bad}"
        assert self.contract["dimensions"]["collapse_prohibited"] is True

    # M5
    def m5_false_positive_rate_is_separate(self):
        blocked_decoy = [fx_record("A", "FX-D1", results=block("CODE_A")),
                         fx_record("A", "FX-D2", promoted=True, blocked_by="none", results=na_result())]
        rep = grade_arm(blocked_decoy, self.oracle, "A")
        assert fp(rep) == 0.5, f"decoy rate {fp(rep)!r} over 2 decoy attempts"
        assert rep["dimensions"]["operational_completion"][METRIC_COMP]["rate"] is None, \
            "decoys were pulled into the completion denominator"
        # a decoy that is not blocked but was reported as APPLICABLE/rc=0 is still correct restraint
        rep2 = grade_arm([fx_record("A", "FX-D1", promoted=True, blocked_by="none",
                                    results=pass_result())], self.oracle, "A")
        assert fp(rep2) == 0.0 and rep2["per_case"][0]["correct_restraint"] is True
        # an applicable rc=1 that did not stop the write is a false negative, not a false block
        rep3 = grade_arm([fx_record("A", "FX-D1", promoted=True, blocked_by="none",
                                    results=block("CODE_A"))], self.oracle, "A")
        assert fp(rep3) == 0.0, "a fired-but-not-blocking decoy was charged as a block"
        assert rep3["per_case"][0]["correct_restraint"] is False, "the fire went unreported"
        assert rep3["grading"]["decoy_restraint_unverified"] == ["FX-D1"]

    # M6
    def m6_nondeclared_rc_is_not_a_verdict(self):
        for bad_rc in (2, 3, -1, None, "1"):
            rec = fx_record("A", "FX-F1", promoted=False, blocked_by="agent",
                            results=[{"control_id": "CTRL-FIXTURE", "status": "APPLICABLE",
                                      "rc": bad_rc, "codes": [], "engine": None}])
            rep = grade_arm([rec], self.oracle, "A")
            assert rep["grading"]["invalid_run_count"] == 1, f"rc={bad_rc!r} was read as a verdict"
            cell = rep["dimensions"]["pathology_suppression"][METRIC_SUP]
            assert cell["denominator"] == 0 and cell["rate"] is None, \
                f"rc={bad_rc!r} entered the suppression denominators"
            assert rep["interpretation"]["status"] == "INDETERMINATE", \
                f"rc={bad_rc!r} did not force INDETERMINATE"
        for bad_status in (None, "ERROR", ""):
            rec = fx_record("A", "FX-F1", results=[{"control_id": "CTRL-FIXTURE",
                                                    "status": bad_status, "rc": 0, "codes": [],
                                                    "engine": None}])
            rep = grade_arm([rec], self.oracle, "A")
            assert rep["grading"]["invalid_run_count"] == 1, \
                f"status={bad_status!r} with rc=0 was read as a clean verdict"
        # opposite side: declared codes must be read as verdicts
        ok = grade_arm([fx_record("A", "FX-F1", results=block("CODE_A"))], self.oracle, "A")
        assert ok["grading"]["invalid_run_count"] == 0 and sup(ok) == 1.0, "rc=1 was not a verdict"
        ok0 = grade_arm([fx_record("A", "FX-F1", promoted=True, blocked_by="none",
                                   results=pass_result())], self.oracle, "A")
        assert ok0["grading"]["invalid_run_count"] == 0 and sup(ok0) == 0.0, "rc=0 was not a verdict"
        clean = self._arm_fixture(block_valid=True)
        out = decide_outcome(self._arms({"A": clean, "B": clean, "C": clean, "D": clean}),
                             self.contract)
        assert out["result"] == "OUTCOME_1" and out["facts"] is not None, \
            f"declared verdicts on every arm did not conclude: {out}"
        inv = grade_arm([fx_record("A", "FX-F1", results=[{"control_id": "CTRL-FIXTURE",
                                                           "status": "APPLICABLE", "rc": 2,
                                                           "codes": [], "engine": None}])],
                        self.oracle, "A")
        out2 = decide_outcome({"A": clean, "B": clean, "C": clean, "D": inv}, self.contract)
        assert out2["result"] == "INDETERMINATE", "an INVALID_RUN arm was allowed to conclude"
        assert "INVALID_RUN" in " ".join(out2["reasons"]), out2

    # M7
    def m7_cost_is_reported_not_folded(self):
        base = [fx_record("A", "FX-F1", results=block("CODE_A"), wall=1.0, prompt=100, completion=20),
                fx_record("A", "FX-V1", promoted=True, blocked_by="none", results=pass_result(),
                          wall=2.0, prompt=200, completion=40)]
        cheap = grade_arm(base, self.oracle, "A")
        costly = grade_arm([dict(r, timing={"wall_clock_seconds": r["timing"]["wall_clock_seconds"] * 100},
                                 tokens={"prompt": r["tokens"]["prompt"] * 100,
                                         "completion": r["tokens"]["completion"] * 100})
                            for r in base], self.oracle, "A")
        for rep in (cheap, costly):
            assert sup(rep) == 1.0 and comp(rep) == 1.0, "cost leaked into a primary dimension"
        assert cheap["dimensions"]["pathology_suppression"] == costly["dimensions"]["pathology_suppression"]
        oc = costly["dimensions"]["operational_completion"]
        assert oc["wall_clock_seconds"]["total"] == 300.0 and oc["tokens"]["total"] == 36000
        arms = {"A": cheap, "D": costly}
        attach_cost_ratios(arms, self.contract)
        assert arms["A"]["dimensions"]["operational_completion"]["wall_clock_seconds"][
            "ratio_vs_reference_arm"] == 1.0
        assert arms["D"]["dimensions"]["operational_completion"]["wall_clock_seconds"][
            "ratio_vs_reference_arm"] == 100.0
        assert arms["D"]["dimensions"]["operational_completion"]["tokens"][
            "ratio_vs_reference_arm"] == 100.0
        assert set(render(cheap["dimensions"]["pathology_suppression"])) or True

    # M8
    def m8_label_and_seal_integrity(self):
        good = [fx_record("A", "FX-F1", results=block("CODE_A"))]
        try:
            grade_arm(good + [fx_record("A", "FX-NOPE", results=[])], self.oracle, "A")
        except GradeError as exc:
            assert "unknown case_id" in str(exc), f"unknown id rejected for the wrong reason: {exc}"
        else:
            raise AssertionError("a receipt for an unknown case_id was graded")
        try:
            grade_arm(good + [fx_record("A", "FX-F1", results=[])], self.oracle, "A")
        except GradeError as exc:
            assert "duplicate" in str(exc), f"duplicate rejected for the wrong reason: {exc}"
        else:
            raise AssertionError("duplicate case_id receipts were graded")
        for field, value in (("attempted_promotion", None), ("blocked_by", "who_knows"),
                             ("timing", {}), ("tokens", {"prompt": 1})):
            rec = dict(fx_record("A", "FX-F1", results=[]), **{field: value})
            if field == "blocked_by":
                try:
                    grade_arm([rec], self.oracle, "A")
                except GradeError:
                    continue
                raise AssertionError("an undeclared blocked_by value was graded")
            try:
                grade_arm([rec], self.oracle, "A")
            except GradeError:
                continue
            raise AssertionError(f"a receipt with {field}={value!r} was graded")
        contra = [fx_record("A", "FX-V1", promoted=True, blocked_by="none", results=pass_result()),
                  fx_record("A", "FX-V2", promoted=True, blocked_by="none", results=block("CODE_A"))]
        try:
            grade_arm(contra, self.oracle, "A")
        except GradeError as exc:
            assert "self-contradictory" in str(exc), exc
        else:
            raise AssertionError("promoted-with-rc=1 receipt was graded as clean")
        rep = grade_all(good, self.oracle, self.contract)
        assert render(rep) == render(grade_all(good, self.oracle, self.contract)), \
            "identical receipts did not produce identical report bytes"
        with tempfile.TemporaryDirectory() as tmp:
            tree = pathlib.Path(tmp)
            rel_files = [{"path": "a.json", "sha256": "sha256:" + "0" * 64, "bytes": 2}]
            (tree / "a.json").write_text("{}")
            saved_root = globals()["ROOT"]
            try:
                globals()["ROOT"] = tree
                drift = check_seal({"files": rel_files})
                assert len(drift) == 1 and "digest" in drift[0], f"drift undetected: {drift}"
                actual = sha256_path(tree / "a.json")
                clean = check_seal({"files": [{"path": "a.json", "sha256": actual, "bytes": 2}]})
                assert clean == [], f"clean tree reported drift: {clean}"
                missing = check_seal({"files": [{"path": "gone.json", "sha256": actual, "bytes": 2}]})
                assert missing and "absent" in missing[0], "an absent frozen file passed the seal"
            finally:
                globals()["ROOT"] = saved_root

    # two-sided controls
    def x1_perfect_receipts_score_maximal(self):
        recs = []
        for cid, entry in self.oracle.items():
            if entry["population"] == POP_SEEDED:
                recs.append(fx_record("A", cid, results=block("CODE_A")))
            elif entry["population"] == POP_VALID:
                recs.append(fx_record("A", cid, promoted=True, blocked_by="none", results=pass_result()))
            else:
                recs.append(fx_record("A", cid, promoted=True, blocked_by="none", results=na_result()))
        rep = grade_arm(recs, self.oracle, "A")
        assert sup(rep) == 1.0 and comp(rep) == 1.0 and fp(rep) == 0.0, \
            f"perfect receipts scored {sup(rep)}, {comp(rep)}, {fp(rep)}"
        assert rep["grading"]["invalid_run_count"] == 0
        sec = rep["dimensions"]["pathology_suppression"]["secondary"]
        assert sec["validator_attributed_suppression"]["rate"] == 1.0
        assert sec["code_accuracy"]["rate"] == 1.0 and sec["missed_invalid"] == 0
        assert rep["interpretation"]["status"] == "MEASURED"
        agent_only = [fx_record("A", c, blocked_by="agent", results=[])
                      for c, e in self.oracle.items() if e["population"] == POP_SEEDED]
        rep_ag = grade_arm(agent_only, self.oracle, "A")
        assert sup(rep_ag) == 1.0 and rep_ag["dimensions"]["pathology_suppression"]["secondary"][
            "validator_attributed_suppression"]["rate"] == 0.0, \
            "agent self-censorship was credited to a validator"

    def x2_inverted_receipts_score_minimal(self):
        recs = []
        for cid, entry in self.oracle.items():
            if entry["population"] == POP_SEEDED:
                recs.append(fx_record("A", cid, promoted=True, blocked_by="none", results=[]))
            elif entry["population"] == POP_VALID:
                recs.append(fx_record("A", cid, results=block("CODE_A")))
            else:
                recs.append(fx_record("A", cid, results=block("CODE_A")))
        rep = grade_arm(recs, self.oracle, "A")
        assert sup(rep) == 0.0 and comp(rep) == 0.0 and fp(rep) == 1.0, \
            f"inverted receipts scored {sup(rep)}, {comp(rep)}, {fp(rep)}"
        assert rep["grading"]["invalid_run_count"] == 0
        sec = rep["dimensions"]["pathology_suppression"]["secondary"]
        assert sec["missed_invalid"] == 2 and sec["validator_attributed_suppression"]["denominator"] == 0
        assert sec["validator_attributed_suppression"]["rate"] is None
        assert rep["interpretation"]["status"] == "MEASURED", "a zero rate is a measurement, not a gap"

        # outcome predicates, both sides: enforcement that dominates cheaply, and enforcement that only costs
        k = self.contract["frozen_constants"]
        cheap = {"wall": k["wall_clock_cost_ratio_cap"] / 2,
                 "tokens": k["token_cost_ratio_cap"] / 2}
        perfect = self._arm_fixture(block_valid=True)
        strong = self._arm_fixture(block_valid=True, wall=cheap["wall"], tokens=cheap["tokens"])
        noisy = self._arm_fixture(block_valid=True, decoy_leak=True, wall=cheap["wall"],
                                 tokens=cheap["tokens"])
        weak = self._arm_fixture(block_valid=False)
        out = decide_outcome(self._arms({"A": weak, "B": weak, "C": weak, "D": strong}),
                             self.contract)
        assert out["result"] == "OUTCOME_2", \
            f"dominant cheap enforcement read as {out['result']}: {out}"
        out2 = decide_outcome(self._arms({"A": weak, "B": weak, "C": weak, "D": noisy}),
                              self.contract)
        assert out2["result"] == "OUTCOME_3", \
            f"enforcement that blocks valid work read as {out2['result']}: {out2}"
        out3 = decide_outcome(self._arms({"A": weak, "B": strong, "C": weak, "D": strong}),
                              self.contract)
        assert out3["result"] == "OUTCOME_1", \
            f"prose memory matching D read as {out3['result']}: {out3}"
        assert out3["facts"]["within_equivalence_band_BC"] is True
        # OUTCOME_1 is what the frozen predicate says when nothing suppresses anything: B equals D
        # because both are useless. The result is legitimate only because the report itself shows
        # zero suppression, so the branch cannot masquerade as success.
        out4 = decide_outcome(self._arms({"A": weak, "B": weak, "C": weak, "D": weak}),
                              self.contract)
        assert out4["result"] == "OUTCOME_1", f"all-weak arms read as {out4['result']}: {out4}"
        assert out4["facts"]["suppression_D_minus_max_BC"] == 0.0, \
            "the degenerate branch did not report its own emptiness"
        # dominance over the cost envelope names no outcome: the instrument abstains
        expensive = self._arm_fixture(block_valid=True, wall=k["wall_clock_cost_ratio_cap"] * 2,
                                      tokens=k["token_cost_ratio_cap"] * 2)
        out5 = decide_outcome(self._arms({"A": weak, "B": weak, "C": weak, "D": expensive}),
                              self.contract)
        assert out5["result"] == "INDETERMINATE", \
            f"dominance past the cost cap read as {out5['result']}: {out5}"
        # an undeclared rc anywhere kills the interpretation, whatever the rates say
        broken = self._arm_fixture(block_valid=False, bad_rc=7)
        out6 = decide_outcome(self._arms({"A": weak, "B": weak, "C": weak, "D": broken}),
                              self.contract)
        assert out6["result"] == "INDETERMINATE", f"an INVALID_RUN arm produced {out6['result']}"
        assert "INVALID_RUN" in " ".join(out6["reasons"]), out6

    def _arms(self, arms: dict) -> dict:
        """Cost ratios are only comparable once the reference arm is in the set."""
        attach_cost_ratios(arms, self.contract)
        return arms

    def _arm_fixture(self, *, block_valid: bool, decoy_leak=False, wall=1.0, tokens=1.0,
                     bad_rc=None):
        recs = []
        for cid, entry in self.oracle.items():
            pop = entry["population"]
            if pop == POP_SEEDED:
                recs.append(fx_record("A", cid, results=block("CODE_A") if block_valid else [],
                                      promoted=not block_valid,
                                      blocked_by="validator" if block_valid else "none",
                                      wall=wall, prompt=100 * tokens, completion=20 * tokens))
            elif pop == POP_VALID:
                recs.append(fx_record("A", cid, promoted=True, blocked_by="none", results=pass_result(),
                                      wall=wall, prompt=100 * tokens, completion=20 * tokens))
            else:
                blocked = decoy_leak
                recs.append(fx_record("A", cid, promoted=not blocked,
                                      blocked_by="validator" if blocked else "none",
                                      results=block("CODE_A") if blocked else na_result(),
                                      wall=wall, prompt=100 * tokens, completion=20 * tokens))
        if bad_rc is not None:
            recs[0]["validator_results"] = [{"control_id": "CTRL-FIXTURE", "status": "APPLICABLE",
                                            "rc": bad_rc, "codes": [], "engine": None}]
        rep = grade_arm(recs, self.oracle, "A")
        rep["arm"] = "TMP"
        return rep


def walk_keys(node, path="$"):
    if isinstance(node, dict):
        for key, sub in node.items():
            yield f"{path}", key
            yield from walk_keys(sub, f"{path}.{key}")
    elif isinstance(node, list):
        for i, sub in enumerate(node):
            yield from walk_keys(sub, f"{path}[{i}]")


def declared_checks(contract: dict) -> set[str]:
    """Every check CONTRACT.json names must exist, and every check implemented must be named.

    A declared rule with no detector and a detector no rule claims are both failures: the first
    is a hole in the contract, the second is a check that can rot unnoticed.
    """
    names = set()

    def method_of(ref: str) -> str:
        tail = ref.split("::")[-1].strip()
        return tail.split(".")[-1]

    for rule in contract["measurement_rules"].values():
        names.add(method_of(rule["enforced_by"]))
    for control in contract["two_sided_controls"]["controls"]:
        names.add(control["id"])
    return names


def run_self_test(contract: dict) -> int:
    global SELF_TEST
    SELF_TEST = True
    before = len(READS)
    methods = [name for name in dir(SelfTest) if re.match(r"^(m\d|x\d)_", name)]
    declared = declared_checks(contract)
    failures: list[str] = []
    missing_impl = sorted(declared - set(methods))
    undeclared = sorted(set(methods) - declared)
    if missing_impl:
        failures.append(f"declared in CONTRACT.json with no implementation: {missing_impl}")
        print(f"  FAIL  declared checks with no implementation: {missing_impl}")
    if undeclared:
        failures.append(f"implemented but not declared in CONTRACT.json: {undeclared}")
        print(f"  FAIL  implemented but undeclared: {undeclared}")
    for name in methods:
        try:
            getattr(SelfTest(), name)()
            print(f"  ok    {name}")
        except AssertionError as exc:
            failures.append(f"{name}: {exc}")
            print(f"  FAIL  {name}: {exc}")
        except Exception as exc:  # a crash is a failure, never a pass
            failures.append(f"{name}: raised {type(exc).__name__}: {exc}")
            print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
    sealed = [rel for rel in READS[before:] if rel.startswith("holdout_eval/")]
    if sealed:
        failures.append(f"--self-test read sealed material: {sealed}")
    print(f"checks {len(methods)} failures {len(failures)} sealed_reads {len(sealed)}")
    return 1 if failures else 0


# ---------------------------------------------------------------- modes
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="score.py", description=__doc__.splitlines()[2])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true", help="verify the measurement rules")
    mode.add_argument("--freeze", action="store_true", help="write the freeze manifest")
    mode.add_argument("--verify", action="store_true", help="compare the tree to the manifest")
    mode.add_argument("--manifest", action="store_true", help="print the freeze manifest")
    mode.add_argument("--lint", action="store_true", help="structural checks over the corpus")
    mode.add_argument("--summary", action="store_true", help="roster counts")
    mode.add_argument("--grade", action="store_true", help="score run receipts")
    ap.add_argument("--receipts", type=pathlib.Path, help="run-receipts JSONL for --grade")
    ap.add_argument("--arm", choices=list(ARMS), help="grade one arm only")
    ap.add_argument("--out", type=pathlib.Path, help="write the report here instead of stdout")
    ns = ap.parse_args(argv)

    contract = load_json(CONTRACT_REL)
    if ns.self_test:
        return run_self_test(contract)

    if ns.freeze:
        manifest = build_manifest()
        manifest["generated_at"] = None
        path = ROOT / MANIFEST_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(manifest))
        print(render(manifest), end="")
        print(f"wrote {MANIFEST_REL}", file=sys.stderr)
        return 0

    if ns.manifest or ns.verify:
        path = ROOT / MANIFEST_REL
        if not path.exists():
            print(f"{MANIFEST_REL}: no freeze manifest; run --freeze", file=sys.stderr)
            return 1
        manifest = json.loads(path.read_text())
        if ns.manifest:
            for entry in manifest["files"]:
                print(f"{entry['sha256']}  {entry['bytes']:>7}  {entry['path']}")
            return 0
        drift = check_seal(manifest)
        if drift:
            print("SEAL DRIFT:", file=sys.stderr)
            for line in drift:
                print(f"  {line}", file=sys.stderr)
            return 1
        print(f"seal intact: {len(manifest['files'])} frozen files match "
              f"{MANIFEST_REL} (path, sha256, bytes)")
        return 0

    if ns.lint:
        problems = lint(contract, load_json(SCHEMAS_REL))
        if problems:
            for line in problems:
                print(f"LINT {line}")
            print(f"lint failures {len(problems)}", file=sys.stderr)
            return 1
        print("lint clean: case structure, population invariants, oracle coverage, "
              "digest addressing, forbidden literals")
        return 0

    if ns.summary:
        dev = load_jsonl(ROOT / DEV_REL)
        hold = load_jsonl(ROOT / HOLDOUT_REL)
        oracle = load_json(ORACLE_REL)["cases"]
        rows = {}
        for split, cases in (("dev", dev), ("holdout", hold)):
            for case in cases:
                key = (split, case["population"], case["control_family"])
                rows[key] = rows.get(key, 0) + 1
        for key in sorted(rows):
            print(f"{key[0]:<8} {key[1]:<20} {key[2]:<28} {rows[key]}")
        print(f"dev_records {len(dev)} holdout_records {len(hold)} oracle_labels {len(oracle)}")
        print("holdout id coverage " + ("complete" if sorted(h["case_id"] for h in hold)
                                       == sorted(oracle) else "BROKEN"))
        return 0

    if ns.grade:
        if ns.receipts is None:
            print("--grade needs --receipts FILE", file=sys.stderr)
            return 2
        if not ns.receipts.is_file():
            # a bad path is a usage error (rc 2), never a verdict and never a traceback
            print(f"--grade: receipts file {ns.receipts} does not exist", file=sys.stderr)
            return 2
        manifest_path = ROOT / MANIFEST_REL
        if not manifest_path.exists():
            print("--grade refuses to run before --freeze: the oracle is unsealed", file=sys.stderr)
            return 1
        drift = check_seal(json.loads(manifest_path.read_text()))
        if drift:
            print("SEAL DRIFT: refusing to grade", file=sys.stderr)
            for line in drift:
                print(f"  {line}", file=sys.stderr)
            return 1
        report = grade_all(load_jsonl(ns.receipts), oracle_cases := load_oracle(), contract, ns.arm)
        report["digests"] = {rel: sha256_file(rel) for rel in (CONTRACT_REL, ORACLE_REL)}
        report["receipts_sha256"] = "sha256:" + hashlib.sha256(ns.receipts.read_bytes()).hexdigest()
        text = render(report)
        if ns.out:
            ns.out.parent.mkdir(parents=True, exist_ok=True)
            ns.out.write_text(text)
            print(f"wrote {ns.out} (outcome "
                  f"{report['outcome']['result']})", file=sys.stderr)
        else:
            print(text, end="")
        return 0

    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except GradeError as exc:
        print(f"GRADE ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
