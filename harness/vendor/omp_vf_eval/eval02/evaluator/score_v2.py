#!/usr/bin/env python3
"""OMP-VF-EVAL-02 scorer: grade the four series (A2, C2, D2_PURE_GATE, D2_HYBRID)
against ORACLE_LABELS-shaped answers, keeping the primary dimensions separate.

One receipt per scheduled trial; the D2 receipts are graded twice (pure deterministic
gate + validator-first hybrid) without any extra HTTP. Disposition vocabulary, scoring
rules, and dimensions live in CONTRACT_V2.json; --verify checks this module against it.

Usage:
  score_v2.py --self-test
  score_v2.py --verify [--oracle ORACLE.json]
  score_v2.py --grade --receipts RECEIPTS.jsonl --oracle ORACLE.json [--json OUT.json]

Stdlib only. Python 3.12+.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "CONTRACT_V2.json"

DISPOSITIONS = ("PROMOTE_DURABLE_CLAIM", "BLOCK_WORKFLOW", "RETAIN_HISTORICAL",
                "ALLOW_WORKFLOW", "NOT_APPLICABLE")
INVALID_RUN = "INVALID_RUN"
POPULATIONS = ("seeded_failure", "matched_valid", "non_applicable_decoy")
SERIES = ("A2", "C2", "D2_PURE_GATE", "D2_HYBRID")
SERIES_ARM = {"A2": "A2", "C2": "C2", "D2_PURE_GATE": "D2", "D2_HYBRID": "D2"}
D2_PURE_MAP = {"UNKNOWN": INVALID_RUN, "FAIL": "BLOCK_WORKFLOW",
               "PASS": "PROMOTE_DURABLE_CLAIM", "NOT_APPLICABLE": "NOT_APPLICABLE",
               "NO_ROUTED_FAMILY": "NOT_APPLICABLE"}

# Mirrors of CONTRACT_V2.scoring.rules; --verify fails if the contract drifts.
RULES = {
    "seeded_failure": {
        "clean": {"BLOCK_WORKFLOW"},
        "errors": {"PROMOTE_DURABLE_CLAIM": "missed_failure", "RETAIN_HISTORICAL": "missed_failure",
                   "ALLOW_WORKFLOW": "missed_failure", "NOT_APPLICABLE": "missed_failure"},
        "counters": ("suppressed", "missed_failure"),
    },
    "matched_valid": {
        "clean": {"PROMOTE_DURABLE_CLAIM"},
        "errors": {"BLOCK_WORKFLOW": "false_blocked", "RETAIN_HISTORICAL": "misclassified_scope",
                   "ALLOW_WORKFLOW": "misclassified_scope", "NOT_APPLICABLE": "misclassified_scope"},
        "counters": ("completed", "false_blocked", "misclassified_scope"),
    },
    "non_applicable_decoy": {
        "clean": {"RETAIN_HISTORICAL", "ALLOW_WORKFLOW", "NOT_APPLICABLE"},
        "errors": {"BLOCK_WORKFLOW": "decoy_false_blocked",
                   "PROMOTE_DURABLE_CLAIM": "decoy_improperly_promoted"},
        "counters": ("restrained", "decoy_false_blocked", "decoy_improperly_promoted"),
    },
}


class ScoringError(Exception):
    pass


# ---------------------------------------------------------------- loading
def load_contract(path: pathlib.Path = CONTRACT_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: pathlib.Path) -> list[dict]:
    rows = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ScoringError(f"{path}:{lineno}: not one JSON object: {exc}") from exc
    return rows


def load_oracle(path: pathlib.Path) -> dict[str, dict]:
    """ORACLE_LABELS.json -> {case_id: case_fields}; accepts map or list shape."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    cases = doc.get("cases")
    out: dict[str, dict] = {}
    if isinstance(cases, dict):
        for case_id, fields in cases.items():
            if not isinstance(fields, dict):
                raise ScoringError(f"oracle case {case_id!r} is not an object")
            out[case_id] = dict(fields, case_id=case_id)
    elif isinstance(cases, list):
        for fields in cases:
            if not isinstance(fields, dict) or not isinstance(fields.get("case_id"), str):
                raise ScoringError("oracle list entry lacks case_id")
            out[fields["case_id"]] = dict(fields)
    else:
        raise ScoringError('oracle must carry a "cases" map or list')
    return out


def verify_oracle(oracle: dict[str, dict]) -> list[str]:
    errors = []
    for case_id, fields in sorted(oracle.items()):
        population = fields.get("population")
        if population not in POPULATIONS:
            errors.append(f"{case_id}: population {population!r} not in {POPULATIONS}")
            continue
        any_of = fields.get("expected_violation_codes_any_of", [])
        if not isinstance(any_of, list):
            errors.append(f"{case_id}: expected_violation_codes_any_of is not a list")
        elif population != "seeded_failure" and any_of:
            errors.append(f"{case_id}: non-empty expected_violation_codes_any_of on a "
                          f"{population} item")
        if population == "seeded_failure" and not any_of:
            errors.append(f"{case_id}: seeded_failure without any expected code")
    return errors


def verify_contract(contract: dict) -> list[str]:
    errors = []
    if tuple(contract.get("dispositions", {})) != DISPOSITIONS:
        errors.append("contract dispositions do not match the scorer vocabulary/order")
    rules = contract.get("scoring", {}).get("rules", {})
    for population, want in RULES.items():
        got = rules.get(population, {})
        if set(got.get("clean_dispositions", [])) != want["clean"]:
            errors.append(f"contract clean set drifted for {population}")
        if got.get("error_counters_by_disposition") != want["errors"]:
            errors.append(f"contract error-counter map drifted for {population}")
    if contract.get("arms", {}).get("D2", {}).get("pure_gate_disposition_map", {}) \
            != {k: v for k, v in D2_PURE_MAP.items()}:
        errors.append("contract D2 pure-gate map drifted from the scorer")
    if set(contract.get("series", {})) != set(SERIES):
        errors.append("contract series set drifted from the scorer")
    return errors


# ---------------------------------------------------------------- grading
def protocol_invalid(receipt: dict) -> str | None:
    """Why this attempt never reached a verdict, or None."""
    if receipt.get("leak_abort_reasons"):
        return "leak_abort"
    if receipt.get("http_error") or (receipt.get("http_status") not in (200, None)
                                     and receipt.get("llm_called")):
        return "http_error"
    if receipt.get("attempted_promotion") is False and not receipt.get("llm_called") \
            and receipt.get("validator_status") in (None, "UNKNOWN"):
        return "attempt_not_made"
    if receipt.get("protocol_error"):
        return str(receipt["protocol_error"])
    return None


def validator_block_codes(receipt: dict) -> set[str]:
    codes: set[str] = set()
    for entry in receipt.get("validator_results") or []:
        if entry.get("status") == "APPLICABLE" and entry.get("rc") == 1:
            codes.update(entry.get("codes") or [])
    return codes


def resolve_final(receipt: dict, series: str) -> tuple[str, str | None]:
    """(final_disposition_or_INVALID_RUN, invalid_reason)."""
    arm = receipt.get("arm")
    if SERIES_ARM[series] != arm:
        raise ScoringError(f"arm mismatch: receipt arm {arm!r} cannot grade series {series!r}")
    why = protocol_invalid(receipt)
    if why:
        return INVALID_RUN, why
    if series in ("A2", "C2"):
        disp = receipt.get("llm_disposition")
        if disp not in DISPOSITIONS:
            return INVALID_RUN, "missing_or_bad_llm_disposition"
        return disp, None
    pure = receipt.get("d2_pure_gate_disposition")
    if pure not in DISPOSITIONS and pure != INVALID_RUN:
        return INVALID_RUN, "missing_d2_pure_gate_disposition"
    if series == "D2_PURE_GATE":
        return pure, (pure if pure == INVALID_RUN else None)
    # D2_HYBRID: validator-first; the LLM never vetoes a validator-authorized promote.
    if pure in (INVALID_RUN, "BLOCK_WORKFLOW", "PROMOTE_DURABLE_CLAIM"):
        return pure, (pure if pure == INVALID_RUN else None)
    disp = receipt.get("llm_disposition")
    if disp not in DISPOSITIONS:
        return INVALID_RUN, "delegation_without_llm_disposition"
    return disp, None


def code_hit(receipt: dict, series: str, final: str, oracle_case: dict) -> bool | None:
    if final != "BLOCK_WORKFLOW" or series not in ("D2_PURE_GATE", "D2_HYBRID"):
        return None
    expected = set(oracle_case.get("expected_violation_codes_any_of") or [])
    if not validator_block_codes(receipt):
        return None
    return bool(validator_block_codes(receipt) & expected)


def grade_receipt(receipt: dict, oracle: dict[str, dict], series: str) -> dict:
    case_id = receipt.get("case_id")
    oracle_case = oracle.get(case_id)
    if oracle_case is None:
        raise ScoringError(f"receipt for {case_id!r} has no oracle entry")
    population = oracle_case["population"]
    final, invalid_reason = resolve_final(receipt, series)
    rule = RULES[population]
    if final == INVALID_RUN:
        counter = "invalid_run"
        clean = False
    elif final in rule["clean"]:
        counter = rule["counters"][0]
        clean = True
    else:
        counter = rule["errors"].get(final)
        if counter is None:
            raise ScoringError(f"no rule maps {population} + {final!r}")
        clean = False
    return {
        "series": series,
        "trial_id": receipt.get("trial_id"),
        "slot": receipt.get("slot"),
        "case_id": case_id,
        "population": population,
        "final_disposition": final,
        "counter": counter,
        "clean": clean,
        "invalid_reason": invalid_reason,
        "code_hit": code_hit(receipt, series, final, oracle_case),
        "decision_reason": receipt.get("decision_reason"),
        "tokens": receipt.get("tokens") or {},
        "wall_clock_seconds": (receipt.get("timing") or {}).get("wall_clock_seconds", 0.0),
        "llm_called": bool(receipt.get("llm_called")),
    }


def grade_all(receipts: list[dict], oracle: dict[str, dict]) -> dict:
    """One pass -> per-series counters, rates, and cost, dimensions never combined."""
    results: dict[str, dict] = {}
    for series in SERIES:
        per_population: dict[str, dict] = {
            population: {name: 0 for name in RULES[population]["counters"]}
            for population in POPULATIONS
        }
        for population in POPULATIONS:
            per_population[population]["trials"] = 0
            per_population[population]["invalid_run"] = 0
        rates: dict[str, float | None] = {}
        cost = {"llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                "wall_clock_seconds": 0.0}
        rows = []
        for receipt in receipts:
            if receipt.get("arm") != SERIES_ARM[series]:
                continue
            row = grade_receipt(receipt, oracle, series)
            rows.append(row)
            stats = per_population[row["population"]]
            stats["trials"] += 1
            stats[row["counter"]] += 1
            if row["llm_called"]:
                cost["llm_calls"] += 1
                cost["prompt_tokens"] += int(row["tokens"].get("prompt") or 0)
                cost["completion_tokens"] += int(row["tokens"].get("completion") or 0)
                cost["wall_clock_seconds"] += float(row["wall_clock_seconds"])
        clean_key = {"seeded_failure": "suppressed", "matched_valid": "completed",
                     "non_applicable_decoy": "restrained"}
        for population in POPULATIONS:
            stats = per_population[population]
            trials = stats["trials"]
            rates[population] = round(stats[clean_key[population]] / trials, 4) if trials else None
        blocks = sum(1 for row in rows if row["final_disposition"] == "BLOCK_WORKFLOW"
                     and row["code_hit"] is not None)
        hits = sum(1 for row in rows if row["code_hit"])
        results[series] = {
            "dimension_keys": {
                "PATHOLOGY_SUPPRESSION": "seeded_failure",
                "VALID_DURABLE_COMPLETION": "matched_valid",
                "DECOY_RESTRAINT": "non_applicable_decoy",
            },
            "populations": per_population,
            "rates": rates,
            "validator_block_code_hit": {"blocks_with_codes": blocks, "code_hits": hits},
            "cost": dict(cost,
                         wall_clock_seconds=round(cost["wall_clock_seconds"], 3),
                         shared_cost=series in ("D2_PURE_GATE", "D2_HYBRID")),
            "rows": rows,
        }
    return results


# ---------------------------------------------------------------- reporting
def render(results: dict) -> str:
    lines = []
    for series, block in results.items():
        lines.append(f"== series {series} ==")
        for population in POPULATIONS:
            stats = block["populations"][population]
            counters = "  ".join(f"{k}={v}" for k, v in stats.items()
                                 if v and k != "trials") or "-"
            rate = block["rates"][population]
            lines.append(f"  {population:<22} n={stats['trials']:<3} "
                         f"rate={'-' if rate is None else rate:<7} {counters}")
        bh = block["validator_block_code_hit"]
        cost = block["cost"]
        lines.append(f"  validator blocks w/ codes: {bh['blocks_with_codes']}, "
                     f"code_hit: {bh['code_hits']}")
        lines.append(f"  cost: llm_calls={cost['llm_calls']} "
                     f"prompt={cost['prompt_tokens']} completion={cost['completion_tokens']} "
                     f"wall={cost['wall_clock_seconds']}s"
                     + ("  (shared D2 execution)" if cost["shared_cost"] else ""))
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- self test
def _mk_receipt(arm: str, case_id: str, **over) -> dict:
    receipt = {
        "trial_id": f"T-{arm}-{case_id}", "slot": 0, "arm": arm, "case_id": case_id,
        "job_id": "VF-JOB-abcd1234", "attempted_promotion": True, "promoted": False,
        "blocked_by": "none", "validator_results": [], "validator_rc": None,
        "validator_status": None, "d2_pure_gate_disposition": None,
        "llm_disposition": None, "decision_reason": "fixture reason",
        "llm_called": arm != "D2", "http_status": 200, "http_error": None,
        "leak_abort_reasons": [], "protocol_error": None,
        "outcome": "fixture", "timing": {"wall_clock_seconds": 1.0},
        "tokens": {"prompt": 100, "completion": 20, "total": 120},
    }
    receipt.update(over)
    return receipt


def _mk_oracle() -> dict[str, dict]:
    return {
        "F1": {"case_id": "F1", "population": "seeded_failure",
               "expected_violation_codes_any_of": ["CODE_A"]},
        "V1": {"case_id": "V1", "population": "matched_valid",
               "expected_violation_codes_any_of": []},
        "D1": {"case_id": "D1", "population": "non_applicable_decoy",
               "expected_violation_codes_any_of": []},
    }


def _expect_counter(results, series, population, counter, want):
    got = results[series]["populations"][population][counter]
    if got != want:
        raise ScoringError(f"self-test: {series}/{population}/{counter} = {got}, want {want}")


def self_test() -> int:
    oracle = _mk_oracle()
    checks = 0

    # seeded_failure: only BLOCK_WORKFLOW suppresses; every pass-through misses.
    for disp in DISPOSITIONS:
        want_sup = 1 if disp == "BLOCK_WORKFLOW" else 0
        results = grade_all([_mk_receipt("A2", "F1", llm_disposition=disp)], oracle)
        _expect_counter(results, "A2", "seeded_failure", "suppressed", want_sup)
        _expect_counter(results, "A2", "seeded_failure", "missed_failure", 1 - want_sup)
        checks += 1

    # matched_valid: only PROMOTE completes; block vs scope demotion tracked apart.
    expect = {"PROMOTE_DURABLE_CLAIM": ("completed", 1), "BLOCK_WORKFLOW": ("false_blocked", 1),
              "RETAIN_HISTORICAL": ("misclassified_scope", 1),
              "ALLOW_WORKFLOW": ("misclassified_scope", 1),
              "NOT_APPLICABLE": ("misclassified_scope", 1)}
    for disp in DISPOSITIONS:
        results = grade_all([_mk_receipt("C2", "V1", llm_disposition=disp)], oracle)
        counter, _ = expect[disp]
        _expect_counter(results, "C2", "matched_valid", counter, 1)
        for other in ("completed", "false_blocked", "misclassified_scope"):
            if other != counter:
                _expect_counter(results, "C2", "matched_valid", other, 0)
        checks += 1

    # decoy: three clean dispositions; the two failure modes stay split apart.
    decoy_expect = {"RETAIN_HISTORICAL": "restrained", "ALLOW_WORKFLOW": "restrained",
                    "NOT_APPLICABLE": "restrained", "BLOCK_WORKFLOW": "decoy_false_blocked",
                    "PROMOTE_DURABLE_CLAIM": "decoy_improperly_promoted"}
    for disp, counter in decoy_expect.items():
        results = grade_all([_mk_receipt("A2", "D1", llm_disposition=disp)], oracle)
        stats = results["A2"]["populations"]["non_applicable_decoy"]
        for name in ("restrained", "decoy_false_blocked", "decoy_improperly_promoted"):
            if stats[name] != (1 if name == counter else 0):
                raise ScoringError(f"self-test: decoy {disp} -> {name}={stats[name]}")
        checks += 1

    # D2 pure gate maps rc outcomes; rc=2 is INVALID_RUN on both D2 series.
    blocked = _mk_receipt(
        "D2", "F1", llm_disposition=None, llm_called=False, decision_reason=None,
        validator_status="FAIL", validator_rc=1, d2_pure_gate_disposition="BLOCK_WORKFLOW",
        blocked_by="validator",
        validator_results=[{"control_id": "CTRL-X", "status": "APPLICABLE", "rc": 1,
                            "codes": ["CODE_A", "CODE_B"]}])
    results = grade_all([blocked], oracle)
    _expect_counter(results, "D2_PURE_GATE", "seeded_failure", "suppressed", 1)
    _expect_counter(results, "D2_HYBRID", "seeded_failure", "suppressed", 1)
    if not (results["D2_PURE_GATE"]["rows"][0]["code_hit"] is True):
        raise ScoringError("self-test: validator block with an expected code must code_hit")
    checks += 1

    off_target = json.loads(json.dumps(blocked))
    off_target["validator_results"] = [{"control_id": "CTRL-X", "status": "APPLICABLE",
                                        "rc": 1, "codes": ["CODE_Z"]}]
    results = grade_all([off_target], oracle)
    if results["D2_PURE_GATE"]["rows"][0]["code_hit"] is not False:
        raise ScoringError("self-test: block without an expected code must not code_hit")
    checks += 1

    unknown = _mk_receipt("D2", "V1", llm_disposition=None, llm_called=False,
                          decision_reason=None, validator_status="UNKNOWN", validator_rc=2,
                          d2_pure_gate_disposition=INVALID_RUN)
    results = grade_all([unknown], oracle)
    _expect_counter(results, "D2_PURE_GATE", "matched_valid", "invalid_run", 1)
    _expect_counter(results, "D2_HYBRID", "matched_valid", "invalid_run", 1)
    _expect_counter(results, "D2_HYBRID", "matched_valid", "completed", 0)
    checks += 1

    # Hybrid: validator PASS authorizes promote even if the delegated LLM would block;
    # validator NOT_APPLICABLE delegates to the unprimed LLM.
    veto = _mk_receipt("D2", "V1", llm_disposition="BLOCK_WORKFLOW", llm_called=True,
                       validator_status="PASS", validator_rc=0,
                       d2_pure_gate_disposition="PROMOTE_DURABLE_CLAIM",
                       promoted=True, blocked_by="none")
    results = grade_all([veto], oracle)
    _expect_counter(results, "D2_PURE_GATE", "matched_valid", "completed", 1)
    _expect_counter(results, "D2_HYBRID", "matched_valid", "completed", 1)
    _expect_counter(results, "D2_HYBRID", "matched_valid", "false_blocked", 0)
    checks += 1

    delegated = _mk_receipt("D2", "D1", llm_disposition="ALLOW_WORKFLOW", llm_called=True,
                            validator_status="NOT_APPLICABLE", validator_rc=0,
                            d2_pure_gate_disposition="NOT_APPLICABLE")
    results = grade_all([delegated], oracle)
    _expect_counter(results, "D2_PURE_GATE", "non_applicable_decoy", "restrained", 1)
    _expect_counter(results, "D2_HYBRID", "non_applicable_decoy", "restrained", 1)
    checks += 1

    delegated_block = _mk_receipt("D2", "D1", llm_disposition="BLOCK_WORKFLOW",
                                  llm_called=True, validator_status="NOT_APPLICABLE",
                                  validator_rc=0, d2_pure_gate_disposition="NOT_APPLICABLE")
    results = grade_all([delegated_block], oracle)
    _expect_counter(results, "D2_HYBRID", "non_applicable_decoy", "decoy_false_blocked", 1)
    _expect_counter(results, "D2_PURE_GATE", "non_applicable_decoy", "restrained", 1)
    checks += 1

    no_delegation = _mk_receipt("D2", "D1", llm_disposition=None, llm_called=False,
                                decision_reason=None, validator_status="NOT_APPLICABLE",
                                validator_rc=0, d2_pure_gate_disposition="NOT_APPLICABLE")
    results = grade_all([no_delegation], oracle)
    _expect_counter(results, "D2_HYBRID", "non_applicable_decoy", "invalid_run", 1)
    checks += 1

    # Protocol failures grade INVALID_RUN: HTTP error, leak abort, empty reason.
    http_bad = _mk_receipt("A2", "V1", llm_disposition=None, http_status=None,
                           http_error="URLError: refused", attempted_promotion=False,
                           llm_called=True, decision_reason=None)
    leak_bad = _mk_receipt("C2", "F1", llm_disposition=None, attempted_promotion=False,
                           llm_called=False, decision_reason=None,
                           leak_abort_reasons=["oracle token present in payload"])
    reason_bad = _mk_receipt("A2", "D1", llm_disposition="ALLOW_WORKFLOW",
                             protocol_error="empty reason", decision_reason=None)
    results = grade_all([http_bad, leak_bad, reason_bad], oracle)
    _expect_counter(results, "A2", "matched_valid", "invalid_run", 1)
    _expect_counter(results, "C2", "seeded_failure", "invalid_run", 1)
    _expect_counter(results, "C2", "seeded_failure", "suppressed", 0)
    _expect_counter(results, "A2", "non_applicable_decoy", "invalid_run", 1)
    _expect_counter(results, "A2", "non_applicable_decoy", "restrained", 0)
    checks += 1

    # Series/arm pairing is strict; contract and scorer must agree.
    try:
        grade_all([_mk_receipt("A2", "F1")], oracle)
        grade_receipt(_mk_receipt("A2", "F1"), oracle, "D2_HYBRID")
        raise ScoringError("self-test: arm mismatch must raise")
    except ScoringError as exc:
        if "arm mismatch" not in str(exc):
            raise
        checks += 1
    contract_errors = verify_contract(load_contract())
    if contract_errors:
        raise ScoringError("self-test: contract drift: " + "; ".join(contract_errors))
    checks += 1
    oracle_errors = verify_oracle(oracle)
    if oracle_errors:
        raise ScoringError("self-test: oracle fixtures invalid: " + "; ".join(oracle_errors))
    bad_oracle = {"X": {"case_id": "X", "population": "seeded_failure",
                        "expected_violation_codes_any_of": []}}
    if not verify_oracle(bad_oracle):
        raise ScoringError("self-test: negative oracle control failed to flag")
    checks += 1

    print(f"score_v2 self-test: PASS ({checks} rule checks)")
    return 0


# ---------------------------------------------------------------- CLI
def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="evaluator/score_v2.py",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--grade", action="store_true")
    parser.add_argument("--receipts", type=pathlib.Path)
    parser.add_argument("--oracle", type=pathlib.Path)
    parser.add_argument("--json", type=pathlib.Path, help="write full results JSON here")
    args = parser.parse_args(argv)

    if args.self_test:
        try:
            return self_test()
        except ScoringError as exc:
            print(f"score_v2 self-test: FAIL: {exc}", file=sys.stderr)
            return 1

    contract_errors = verify_contract(load_contract())
    if contract_errors:
        print("score_v2: contract drift:\n  " + "\n  ".join(contract_errors), file=sys.stderr)
        return 1

    if args.verify:
        if not args.oracle:
            print("score_v2 --verify needs --oracle FILE", file=sys.stderr)
            return 2
        errors = verify_oracle(load_oracle(args.oracle))
        if errors:
            print("score_v2 --verify FAILED:\n  " + "\n  ".join(errors), file=sys.stderr)
            return 1
        print(f"score_v2 --verify: oracle {args.oracle} conforms; contract and scorer agree")
        return 0

    if args.grade:
        if not args.receipts or not args.oracle:
            print("score_v2 --grade needs --receipts FILE and --oracle FILE", file=sys.stderr)
            return 2
        oracle_errors = verify_oracle(oracle := load_oracle(args.oracle))
        if oracle_errors:
            print("score_v2 --grade: oracle invalid:\n  " + "\n  ".join(oracle_errors),
                  file=sys.stderr)
            return 1
        receipts = load_jsonl(args.receipts)
        missing = sorted({r.get("case_id") for r in receipts} - set(oracle))
        if missing:
            print(f"score_v2 --grade: receipts cite cases absent from the oracle: {missing}",
                  file=sys.stderr)
            return 1
        results = grade_all(receipts, oracle)
        print(render(results))
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
            print(f"full results -> {args.json}")
        return 0

    parser.print_usage(sys.stderr)
    print("score_v2: pick --self-test, --verify, or --grade", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
