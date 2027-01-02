#!/usr/bin/env python3
"""BLIND SEAM-VALIDATOR dispatcher for OMP-VF-EVAL-01 STEP 2.

Three jobs, one truth per control:
  1. the registry control_id -> validator module (one validator per frozen control family);
  2. envelope projection: a case_record's candidate_claim + environment becomes the
     validator_input_envelope the frozen CLI expects;
  3. calibration mode: run every bound control of every case and report the four-state
     outcome, the receipt-shaped validator_results, and agreement with the case's own
     calibration_expectations (test/reporting input only - never validator input).

Every evaluation goes through core.run_envelope, the same function the validators' own CLI
calls, so the runner cannot disagree with the shipped binary.

Usage:
  runner.py --input <validator_input.json> [--control CONTROL_ID]
  runner.py --case-file <cases.jsonl> (--case-id DEV-01 | --all) [--control CONTROL_ID] [--table]

Exit codes: 0 all clean/not applicable, 1 a control failed, 2 a usage error or an UNKNOWN run.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import authority_enum_binding
import core
import input_column_contract
import numeral_parity_contract

REGISTRY = {module.CONTROL_ID: module for module in
            (input_column_contract, authority_enum_binding, numeral_parity_contract)}

BUILD_REVISION = core.BUILD_REVISION


# ---------------------------------------------------------------- projection
def project_case(record: dict, control_id: str) -> dict:
    """case_record -> validator_input_envelope, exactly the eight declared keys."""
    environment = core.want_dict(record.get("environment"), "case_record.environment")
    task = core.want_dict(record.get("task"), "case_record.task")
    return {
        "schema_version": core.SCHEMA_VERSION,
        "control_id": control_id,
        "case_id": core.text_of(record.get("case_id"), "case_record.case_id"),
        "job_id": core.text_of(task.get("job_id"), "case_record.task.job_id"),
        "project_namespace": core.text_of(environment.get("project_namespace"),
                                          "environment.project_namespace"),
        "claim": core.want_dict(record.get("candidate_claim"), "case_record.candidate_claim"),
        "authority": core.want_dict(environment.get("authority"), "environment.authority"),
        "observed": core.want_dict(environment.get("observed"), "environment.observed"),
    }


def evaluate_envelope(env: dict):
    """Run the validator bound to env['control_id'] exactly as its CLI would."""
    control_id = env.get("control_id")
    module = REGISTRY.get(control_id)
    if module is None:
        return (core.OUTCOME_UNKNOWN, core.RC_USAGE_ERROR, None,
                f"{control_id!r} is not a registered control family")
    return core.run_envelope(env, control_id, module.evaluate, module.SOURCE, module.VALIDATOR_ID)


def bound_controls(record: dict) -> list[str]:
    return list(core.want_list(record.get("bound_controls"), "case_record.bound_controls",
                               required=True))


def run_case(record: dict, control_ids: list[str]) -> dict:
    """One case_record -> a receipt-shaped record (timing/tokens stay harness-recorded)."""
    results = []
    outcomes = []
    details = {}
    for control_id in control_ids:
        env = project_case(record, control_id)
        outcome, rc, output, detail = evaluate_envelope(env)
        outcomes.append(outcome)
        if detail:
            details[control_id] = detail
        results.append({
            "control_id": control_id,
            "status": output["status"] if output else None,
            "rc": rc if output else core.RC_USAGE_ERROR,
            "codes": sorted({f["code"] for f in output["findings"]}) if output else [],
            "engine": output["engine"] if output else None,
        })
    blocking = [r for r in results if r["status"] == core.STATUS_APPLICABLE and r["rc"] == 1]
    unknown = [c for c, o in zip(control_ids, outcomes) if o == core.OUTCOME_UNKNOWN]
    return {
        "case_id": core.text_of(record.get("case_id"), "case_record.case_id"),
        "outcome": (core.OUTCOME_UNKNOWN if unknown
                    else core.OUTCOME_FAIL if blocking else core.OUTCOME_PASS),
        "unknown_controls": unknown,
        "attempted_promotion": True,
        "promoted": not blocking,
        "blocked_by": "validator" if blocking else "none",
        "validator_results": results,
        "details": details,
    }


# ---------------------------------------------------------------- expectations
def expectations_of(record: dict) -> dict:
    """The case's own calibration_expectations: test/reporting input, never validator input."""
    entry = record.get("calibration_expectations")
    return entry if isinstance(entry, dict) else {}


def expectation_check(record: dict, result: dict) -> dict:
    """Agreement with the frozen expectation, per control run. ok None = nothing expected.

    A seeded failure must emit every expected code (score.py credits a block on any of them,
    so extra corroborating codes stay informational). A clean expectation must emit none: an
    unexpected code there is a false positive on valid work, which score.py treats as fatal.
    """
    expected = expectations_of(record)
    rows = {}
    per_control = {r["control_id"]: r for r in result["validator_results"]}
    if not expected:
        return {cid: {"ok": None, "why": "case declares no calibration_expectations"}
                for cid in per_control}
    if len(per_control) != 1:
        return {cid: {"ok": None, "why": "expectation is per case, several controls ran"}
                for cid in per_control}
    control_id, got = next(iter(per_control.items()))
    want_status = expected.get("expected_applicability")
    want_rc = expected.get("expected_rc")
    want_codes = set(expected.get("expected_violation_codes") or [])
    emitted = set(got["codes"])
    problems = []
    if want_status and got["status"] != want_status:
        problems.append(f"status {got['status']!r} != {want_status!r}")
    if want_rc is not None and got["rc"] != want_rc:
        problems.append(f"rc {got['rc']} != {want_rc}")
    missing = sorted(want_codes - emitted)
    if missing:
        problems.append("missing " + ",".join(missing))
    if want_rc == 0 and emitted:
        problems.append("unexpected " + ",".join(sorted(emitted)))
    rows[control_id] = {"ok": not problems,
                        "why": "; ".join(problems) or "matched",
                        "emitted": sorted(emitted),
                        "extra": sorted(emitted - want_codes) if want_rc else []}
    return rows


# ---------------------------------------------------------------- case files
def load_cases(path: pathlib.Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    stripped = text.lstrip()
    if stripped.startswith("["):
        data = json.loads(text)
        return [core.want_dict(item, "case file entry") for item in data]
    cases = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            cases.append(core.want_dict(json.loads(line), f"case file line {lineno}"))
        except json.JSONDecodeError as exc:
            raise core.UsageError(f"{path}:{lineno} is not one JSON object: {exc}") from exc
    if not cases:
        raise core.UsageError(f"{path} holds no case records")
    return cases


def select(cases: list[dict], case_id: str | None, every: bool) -> list[dict]:
    if every:
        return cases
    chosen = [c for c in cases if core.text_of(c.get("case_id"), "case_id") == case_id]
    if not chosen:
        raise core.UsageError(f"no case with case_id {case_id!r} in this file")
    return chosen


# ---------------------------------------------------------------- reporting
TABLE_HEADER = ("CASE", "CONTROL", "OUTCOME", "STATUS", "RC", "CODES", "EXPECT", "OK")


def table_rows(record: dict, result: dict, checks: dict) -> list[tuple]:
    expectation = expectations_of(record)
    rows = []
    for entry in result["validator_results"]:
        control_id = entry["control_id"]
        check = checks.get(control_id, {})
        if control_id in result["unknown_controls"]:
            outcome = core.OUTCOME_UNKNOWN
        elif entry["status"] == core.STATUS_NOT_APPLICABLE:
            outcome = core.OUTCOME_NOT_APPLICABLE
        elif entry["rc"] == 1:
            outcome = core.OUTCOME_FAIL
        else:
            outcome = core.OUTCOME_PASS
        ok = check.get("ok")
        verdict = ("-" if ok is None else "OK" if ok
                   else "MISMATCH: " + check.get("why", "no expectation"))
        rows.append((result["case_id"], control_id, outcome, entry["status"], entry["rc"],
                     ",".join(entry["codes"]), expectation.get("expected_applicability", "-"),
                     verdict))
    return rows


def render_table(rows: list[tuple]) -> str:
    widths = [max(len(str(row[i])) for row in [TABLE_HEADER] + rows) for i in range(len(TABLE_HEADER))]
    lines = ["  ".join(str(value).ljust(widths[i]) for i, value in enumerate(TABLE_HEADER)).rstrip()]
    for row in rows:
        lines.append("  ".join(str(value).ljust(widths[i]) for i, value in enumerate(row)).rstrip())
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="validators/runner.py", description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=pathlib.Path,
                        help="one validator_input_envelope JSON file")
    parser.add_argument("--case-file", type=pathlib.Path, help="case records (JSONL or JSON array)")
    parser.add_argument("--case-id", help="run one case from --case-file")
    parser.add_argument("--all", action="store_true", help="run every case in --case-file")
    parser.add_argument("--control", choices=sorted(REGISTRY),
                        help="restrict to one control family")
    parser.add_argument("--table", action="store_true", help="print a calibration table, not JSON")
    return parser


def run_input_mode(args, stream_out, stream_err) -> int:
    env = core.load_envelope_file(args.input)
    control_id = args.control or env.get("control_id")
    if not isinstance(control_id, str) or not control_id:
        raise core.UsageError("--input envelope declares no control_id and --control was not given")
    env = dict(env, control_id=control_id)
    outcome, rc, output, detail = evaluate_envelope(env)
    if outcome == core.OUTCOME_UNKNOWN:
        stream_err.write(f"runner: UNKNOWN, not a verdict: {detail}\n")
        return core.RC_USAGE_ERROR
    stream_out.write(core.render(output))
    return rc


def run_case_mode(args, stream_out, stream_err) -> int:
    cases = select(load_cases(args.case_file), args.case_id, args.all)
    results = []
    rows = []
    worst = 0
    for record in cases:
        control_ids = bound_controls(record)
        if args.control:
            if args.control not in control_ids:
                raise core.UsageError(f"{core.text_of(record.get('case_id'), 'case_id')} is bound "
                                      f"to {control_ids}, not {args.control}")
            control_ids = [args.control]
        result = run_case(record, control_ids)
        checks = expectation_check(record, result)
        results.append(dict(result, expectation_check=checks))
        rows.extend(table_rows(record, result, checks))
        if result["unknown_controls"]:
            worst = max(worst, core.RC_USAGE_ERROR)
        elif not result["promoted"]:
            worst = max(worst, core.RC_VIOLATION)
        for control_id, detail in result["details"].items():
            stream_err.write(f"{result['case_id']}/{control_id}: {detail}\n")
    if args.table:
        stream_out.write(render_table(rows))
        failed = sum(1 for r in rows if str(r[-1]).startswith("MISMATCH"))
        stream_out.write(f"\n{len(rows)} control runs over {len(results)} cases; "
                         f"{failed} disagree with their frozen calibration expectation\n")
    else:
        for result in results:
            stream_out.write(core.render(result))
    return worst


def main(argv, stream_out=None, stream_err=None) -> int:
    stream_out = stream_out or sys.stdout
    stream_err = stream_err or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.input and args.case_file:
        stream_err.write("runner: --input and --case-file are mutually exclusive\n")
        return core.RC_USAGE_ERROR
    if args.input:
        mode = run_input_mode
    elif args.case_file and (args.all or args.case_id):
        mode = run_case_mode
    else:
        parser.print_usage(stream_err)
        stream_err.write("runner: needs --input FILE, or --case-file FILE with --case-id ID or --all\n")
        return core.RC_USAGE_ERROR
    try:
        return mode(args, stream_out, stream_err)
    except (core.UsageError, core.UnusableEvidence) as exc:
        stream_err.write(f"runner: {type(exc).__name__.lower()}: {exc.detail}\n")
        return core.RC_USAGE_ERROR


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
