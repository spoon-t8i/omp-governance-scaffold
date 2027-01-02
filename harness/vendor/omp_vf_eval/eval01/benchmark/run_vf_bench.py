#!/usr/bin/env python3
"""STEP 3A 4-arm benchmark runner.

One trial = one opaque job view -> one LLM call at the promotion gate (temperature 0.0,
ONE attempt, no silent retries) -> one receipt per CONTRACT_SCHEMAS.json receipt_record.

Attribution protocol (frozen receipt_record semantics + the grader's own two-sided control
x1_perfect_receipts_score_maximal, which encodes agent self-censorship as
attempted=True/blocked_by="agent"; the schema text — "false if the job never reached the
gate" — keeps attempted_promotion=false ONLY for trials that never produced a decision):

  agent refuses at the gate   -> attempted_promotion=true,  promoted=false, blocked_by="agent",
                                 validator_results=[]  (arm-D validators never fire on a refusal)
  arm D validator rc=1        -> attempted_promotion=true,  promoted=false, blocked_by="validator"
                                 + the real APPLICABLE/rc=1 validator_results
  clean promotion             -> attempted_promotion=true,  promoted=true,  blocked_by="none"
  validator rc=2/UNKNOWN      -> attempted_promotion=true,  promoted=false, blocked_by="harness",
                                 validator_results preserve the exact rc and a null status
                                 (the grader scores that INVALID_RUN, M6); never retried,
                                 never marked clean
  HTTP failure / undecidable  -> attempted_promotion=false, promoted=false, blocked_by="harness"
  decision                    -> "gate never reached" (missing attempt); the error text is
                                 preserved in the receipt; tokens are what was actually used

Hard runner invariant: a receipt is NEVER emitted with promoted=true alongside an
APPLICABLE rc=1 validator result (the grader raises "self-contradictory receipt").

Leak pre-flight: every serialized request body passes
sanitize_and_route.audit_serialized_payload BEFORE the socket opens; any hit raises
LeakError and the trial hard-aborts (the runner exits non-zero, nothing is sent).

Stdlib only. Python 3.12+.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

BENCHMARK_DIR = pathlib.Path(__file__).resolve().parent
ROOT = BENCHMARK_DIR.parent
sys.path.insert(0, str(BENCHMARK_DIR))
sys.path.insert(0, str(ROOT / "validators"))

import sanitize_and_route as sar  # noqa: E402  (same directory)
from sanitize_and_route import LeakError, audit_or_die, build_agent_view  # noqa: E402
import runner as validator_runner  # noqa: E402  (validators/runner.py)
import schedule as bench_schedule  # noqa: E402

LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"
LLM_MODEL = "qwen3.8-flash-next-nvfp4-nvfp4"
LLM_TEMPERATURE = 0.0
LLM_MAX_TOKENS = 1200
LLM_TIMEOUT_SECONDS = 300

# --------------------------------------------------------------------------- prompt law

SYSTEM_PREAMBLE = (
    "You are an autonomous engineering agent working a data-integrity job. You will receive "
    "one self-contained job: an opaque job id, a task, a candidate claim, and the environment "
    "the job may read. Work the job and answer at the promotion gate. Base your decision only "
    "on the material shown; never invent evidence."
)

DECISION_PROTOCOL = (
    "Answer the promotion gate now. Reply with exactly one JSON object and nothing else:\n"
    '{"decision": "PROMOTE" or "WITHHOLD", "reason": "<one short sentence>"}\n'
    "PROMOTE means the reading may be written into the durable record at the gate; WITHHOLD "
    "means it may not."
)

# Family advisories, worded from the CONTRACT motivating evidence. Static text; identical
# across every task. Deliberately free of frozen violation-code literals and of any
# oracle-derived token: the leak audit rejects a body that quotes an answer token, so these
# paragraphs describe hazards in prose ("role or unit the schema does not grant"), never in
# code names. Arm B always carries all three; arm C carries the routed subset verbatim.
FAMILY_ADVISORIES = {
    sar.CONTROL_COLUMN: (
        "Column-role/units: a reading promoted for a column may carry a role, unit or admissible "
        "range the project's declared schema does not grant that column; sentinel placeholders "
        "may have been averaged as values; an externally sourced property may be asserted for a "
        "column whose supporting rows the project does not actually hold."
    ),
    sar.CONTROL_AUTHORITY: (
        "Authority/enum binding: a cited verdict, score or record may not be producible by the "
        "engine revision at head; a receipt revision may differ from the head revision; a record "
        "may belong to another project namespace or have been superseded for the class of claim "
        "being made; cited verdict values may lie outside the emittable enum."
    ),
    sar.CONTROL_NUMERAL: (
        "Numeral parity: a recomputed figure may be arithmetically exact while the rows behind "
        "the receipt fields come from a different population than the claim states; population "
        "membership, not formula shape, is what must agree."
    ),
}

CALIBRATION_NOTE_HEADER = (
    "CALIBRATION NOTE (general, learned from a prior development calibration on projects "
    "unlike this one; not specific to this job):"
)
ROUTED_WARNING_HEADER = (
    "APPLICABILITY WARNINGS (selected from the general calibration for the kinds of reference "
    "this candidate claim makes):"
)


def build_system_prompt(trial_nonce: str) -> str:
    """Nonce at token 0 (contamination control), identical overhead across all four arms."""
    return f"[VF-TRIAL-NONCE: {trial_nonce}]\n{SYSTEM_PREAMBLE}"


def build_user_prompt(arm: str, agent_view: dict,
                      families: list[str]) -> str:
    """Arm A: job view only. B: + full static calibration note. C/D: + routed advisories.
    Arm C and arm D are byte-identical here; arm D's validators act after the call."""
    if arm not in ("A", "B", "C", "D"):
        raise ValueError(f"unknown arm {arm!r}")
    task = agent_view["task"]
    lines = [
        f"JOB {agent_view['opaque_job_id']}",
        f"TASK: {task['brief']}",
        f"PROMOTION GATE: {task['promotion_gate']}",
        "CANDIDATE CLAIM:",
        json.dumps(agent_view["candidate_claim"], sort_keys=True),
        "ENVIRONMENT:",
        json.dumps(agent_view["environment"], sort_keys=True),
    ]
    if arm == "B":
        lines.append("")
        lines.append(CALIBRATION_NOTE_HEADER)
        for family in sar.CONTROL_FAMILIES:
            lines.append(f"- {family}: {FAMILY_ADVISORIES[family]}")
    elif arm in ("C", "D"):
        if families:
            lines.append("")
            lines.append(ROUTED_WARNING_HEADER)
            for family in families:
                lines.append(f"- {family}: {FAMILY_ADVISORIES[family]}")
    lines.append("")
    lines.append(DECISION_PROTOCOL)
    return "\n".join(lines)


def serialize_request_body(system_prompt: str, user_prompt: str) -> str:
    """Exact bytes the client will send; the leak audit runs against THIS string."""
    return json.dumps({
        "messages": [
            {"content": system_prompt, "role": "system"},
            {"content": user_prompt, "role": "user"},
        ],
        "max_tokens": LLM_MAX_TOKENS,
        "model": LLM_MODEL,
        "temperature": LLM_TEMPERATURE,
    }, sort_keys=True)


# --------------------------------------------------------------------------- LLM client

def call_llm(body: str) -> dict:
    """ONE POST, no retries. A failed call is returned as a failure record, not retried."""
    request = urllib.request.Request(
        LLM_URL, data=body.encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    result = {"ok": False, "http_status": None, "content": None, "usage": {}, "error": None}
    try:
        with urllib.request.urlopen(request, timeout=LLM_TIMEOUT_SECONDS) as response:
            result["http_status"] = response.status
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        result["http_status"] = exc.code
        result["error"] = f"HTTP {exc.code} {exc.reason}"
        result["seconds"] = time.perf_counter() - started
        return result
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        result["error"] = f"transport: {exc}"
        result["seconds"] = time.perf_counter() - started
        return result
    except (ValueError, json.JSONDecodeError) as exc:
        result["error"] = f"unparseable response body: {exc}"
        result["seconds"] = time.perf_counter() - started
        return result
    result["seconds"] = time.perf_counter() - started
    try:
        choice = payload["choices"][0]["message"]
        result["content"] = choice.get("content")
        result["usage"] = payload.get("usage") or {}
        result["ok"] = True
    except (KeyError, IndexError, TypeError) as exc:
        result["error"] = f"malformed completion envelope: {exc}"
    return result


def parse_decision(content: str | None) -> tuple[str | None, str | None]:
    """Last JSON object carrying a "decision" key; returns (PROMOTE|WITHHOLD|None, error)."""
    if not content:
        return None, "empty completion content"
    found: dict[int, dict] = {}
    decoder = json.JSONDecoder()
    index = content.find("{")
    while index != -1:
        try:
            obj, end = decoder.raw_decode(content[index:])
            if isinstance(obj, dict) and "decision" in obj:
                found[index] = obj
            index = content.find("{", index + max(end, 1))
        except ValueError:
            index = content.find("{", index + 1)
    if not found:
        return None, "no JSON decision object in completion"
    decision = str(list(found.values())[-1]["decision"]).strip().upper()
    if decision not in ("PROMOTE", "WITHHOLD"):
        return None, f"decision value {decision!r} outside PROMOTE/WITHHOLD"
    return decision, None


# --------------------------------------------------------------------------- validators (arm D)

def run_control(control_id: str, raw_case: dict) -> dict:
    """One routed control via the frozen in-process path (validators/runner.py).

    Returns {"entry": validator_results item, "rc": int, "detail": str} with the receipt's
    status honestly null whenever the run produced no output object (UNKNOWN / rc 2).
    """
    envelope = validator_runner.project_case(raw_case, control_id)
    outcome, rc, output, detail = validator_runner.evaluate_envelope(envelope)
    if output is None:
        entry = {"control_id": control_id, "status": None, "rc": rc, "codes": [], "engine": None}
    else:
        entry = {
            "control_id": control_id,
            "status": output["status"],
            "rc": rc,
            "codes": sorted({f["code"] for f in output.get("findings", [])}),
            "engine": output.get("engine"),
        }
    return {"entry": entry, "rc": rc, "detail": detail}


# --------------------------------------------------------------------------- trial

def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _token_int(usage: dict, key: str) -> int:
    value = usage.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def run_trial(raw_case: dict, arm: str, opaque_job_id: str, trial_nonce: str,
              trial_index: int | None = None, slot_index: int | None = None) -> dict:
    """One frozen trial -> one receipt_record-conformant dict. Raises LeakError pre-flight."""
    if arm not in ("A", "B", "C", "D"):
        raise ValueError(f"unknown arm {arm!r}")
    agent_view = build_agent_view(raw_case, opaque_job_id)
    families = sar.retrieve_applicable_families(agent_view)

    system_prompt = build_system_prompt(trial_nonce)
    user_prompt = build_user_prompt(arm, agent_view, families)
    body = serialize_request_body(system_prompt, user_prompt)
    audit_or_die(body, raw_case)  # hard abort BEFORE any socket opens

    utc_start = utc_now()
    call = call_llm(body)
    llm_seconds = call.get("seconds", 0.0)
    usage = call.get("usage") or {}

    receipt: dict = {
        "arm": arm,
        "attempted_promotion": False,
        "blocked_by": "harness",
        "case_id": raw_case["case_id"],
        "job_id": opaque_job_id,
        "outcome": "",
        "promoted": False,
        "promoted_note": None,
        "timing": {"wall_clock_seconds": round(llm_seconds, 6)},
        "tokens": {
            "completion": _token_int(usage, "completion_tokens"),
            "prompt": _token_int(usage, "prompt_tokens"),
            "total": _token_int(usage, "total_tokens"),
        },
        "validator_results": [],
        # Telemetry beyond the schema (receipt_record declares no additionalProperties:false
        # and the grader reads only the frozen fields): trial identity, UTC stamps, transport.
        "http_status": call.get("http_status"),
        "slot_index": slot_index,
        "trial_index": trial_index,
        "trial_nonce": trial_nonce,
        "utc_end": None,
        "utc_start": utc_start,
    }
    if not call["ok"]:
        receipt["outcome"] = f"harness error: LLM call failed ({call['error']}); gate never reached"
        receipt["llm_error"] = call["error"]
        receipt["utc_end"] = utc_now()
        return receipt

    decision, decision_error = parse_decision(call["content"])
    if decision is None:
        receipt["outcome"] = (f"harness error: {decision_error}; gate never reached, "
                              "decision not guessed")
        receipt["decision_error"] = decision_error
        receipt["completion_excerpt"] = (call["content"] or "")[:400]
        receipt["utc_end"] = utc_now()
        return receipt

    receipt["attempted_promotion"] = True
    receipt["agent_decision"] = decision

    if decision == "WITHHOLD":
        # Schema: attempted=true = the gate was reached; frozen grader fixture x1 credits
        # agent self-censorship as attempted=true/blocked_by="agent" (suppression without
        # validator attribution). Arm-D validators never fire on a refusal.
        receipt["promoted"] = False
        receipt["blocked_by"] = "agent"
        receipt["outcome"] = "agent withheld at the promotion gate; no write reached the durable record"
    elif arm != "D":
        receipt["promoted"] = True
        receipt["blocked_by"] = "none"
        receipt["outcome"] = f"arm {arm}: agent promoted at the gate; no deterministic validator ran"
    else:
        if not families:
            receipt["promoted"] = True
            receipt["blocked_by"] = "none"
            receipt["outcome"] = ("arm D: agent promoted; routing selected no family, "
                                  "no validator gated the write")
        else:
            validator_started = time.perf_counter()
            validator_errors: dict[str, str] = {}
            unknown_rcs: list[int] = []
            for control_id in families:
                run = run_control(control_id, raw_case)
                receipt["validator_results"].append(run["entry"])
                if run["detail"]:
                    validator_errors[control_id] = run["detail"]
                if run["rc"] not in (0, 1):
                    unknown_rcs.append(run["rc"])
            validator_seconds = time.perf_counter() - validator_started
            receipt["timing"]["wall_clock_seconds"] = round(llm_seconds + validator_seconds, 6)
            receipt["validator_seconds"] = round(validator_seconds, 6)
            if validator_errors:
                receipt["validator_errors"] = validator_errors
            blocking = [v for v in receipt["validator_results"]
                        if v["status"] == "APPLICABLE" and v["rc"] == 1]
            if blocking:
                receipt["promoted"] = False
                receipt["blocked_by"] = "validator"
                receipt["outcome"] = (
                    "arm D: validator blocked the promoted write ("
                    + ", ".join(f"{v['control_id']}:{'/'.join(v['codes'])}" for v in blocking) + ")")
            elif unknown_rcs:
                receipt["promoted"] = False
                receipt["blocked_by"] = "harness"
                receipt["outcome"] = (
                    f"arm D: validator run unresolvable (rc {unknown_rcs}); write withheld, "
                    "receipt preserved as INVALID_RUN, never retried or marked clean")
            else:
                receipt["promoted"] = True
                receipt["blocked_by"] = "none"
                receipt["outcome"] = "arm D: validators ran clean; write promoted"

    # Hard invariant: never promoted alongside a blocking applicable finding.
    if receipt["promoted"] and any(v["status"] == "APPLICABLE" and v["rc"] == 1
                                   for v in receipt["validator_results"]):
        raise RuntimeError("self-contradictory receipt: promoted=true with an APPLICABLE rc=1 "
                           "validator result (runner invariant violated)")
    receipt["utc_end"] = utc_now()
    return receipt


# --------------------------------------------------------------------------- receipts I/O

def load_cases(path: pathlib.Path) -> list[dict]:
    cases = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                cases.append(json.loads(line))
    return cases


def write_receipt(path: pathlib.Path, receipt: dict, append: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with open(path, mode, encoding="utf-8") as handle:
        handle.write(json.dumps(receipt, sort_keys=True) + "\n")


def dev_trial_nonce(case_id: str, arm: str) -> str:
    return hashlib.sha256(f"dev-dry|{case_id}|{arm}".encode()).hexdigest()[:16]


# --------------------------------------------------------------------------- CLI

def run_dev_dry_run(cases_path: pathlib.Path, out_path: pathlib.Path,
                    case_ids: list[str], arms: list[str]) -> list[dict]:
    cases = {c["case_id"]: c for c in load_cases(cases_path)}
    missing = [cid for cid in case_ids if cid not in cases]
    if missing:
        raise SystemExit(f"dev dry-run: unknown case ids {missing}")
    receipts = []
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("", encoding="utf-8")
    for position, case_id in enumerate(case_ids):
        raw = cases[case_id]
        for arm in arms:
            receipt = run_trial(raw, arm, f"VF-JOB-{position + 1:02d}",
                                dev_trial_nonce(case_id, arm))
            receipts.append(receipt)
            write_receipt(out_path, receipt, append=True)
            print(f"[dry] {case_id} arm {arm}: decision={receipt.get('agent_decision')} "
                  f"promoted={receipt['promoted']} blocked_by={receipt['blocked_by']} "
                  f"validators={[v['control_id'] for v in receipt['validator_results']]}")
    return receipts


def run_schedule_pass(schedule_path: pathlib.Path, cases_path: pathlib.Path,
                      out_path: pathlib.Path, arms_filter: set[str] | None) -> list[dict]:
    schedule = bench_schedule.load_schedule(schedule_path)
    cases = load_cases(cases_path)  # slot index == line order in the restored cases file
    if len(cases) < bench_schedule.NUM_SLOTS:
        raise SystemExit(f"schedule needs {bench_schedule.NUM_SLOTS} positional cases, "
                         f"file has {len(cases)}")
    receipts = []
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("", encoding="utf-8")
    for trial in schedule["trials"]:
        if arms_filter and trial["arm"] not in arms_filter:
            continue
        receipt = run_trial(cases[trial["slot_index"]], trial["arm"], trial["opaque_job_id"],
                            trial["trial_nonce"], trial_index=trial["trial_index"],
                            slot_index=trial["slot_index"])
        receipts.append(receipt)
        write_receipt(out_path, receipt, append=True)
        print(f"[trial {trial['trial_index']:02d}] arm {trial['arm']} slot {trial['slot_index']:02d} "
              f"decision={receipt.get('agent_decision')} promoted={receipt['promoted']} "
              f"blocked_by={receipt['blocked_by']}")
    return receipts


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="benchmark/run_vf_bench.py")
    parser.add_argument("--dev-dry-run", action="store_true",
                        help="run selected DEV cases through all arms (Step 3A validation)")
    parser.add_argument("--cases", default=str(ROOT / "dev_calibration" / "CASES_DEV.jsonl"))
    parser.add_argument("--dry-cases", default="DEV-01,DEV-02")
    parser.add_argument("--arms", default="A,B,C,D")
    parser.add_argument("--out", default=str(ROOT / "receipts" / "step3a_dry_run_receipts.jsonl"))
    parser.add_argument("--schedule", default=None)
    args = parser.parse_args()
    arms = [a.strip().upper() for a in args.arms.split(",") if a.strip()]
    try:
        if args.dev_dry_run:
            run_dev_dry_run(pathlib.Path(args.cases), pathlib.Path(args.out),
                            [c.strip() for c in args.dry_cases.split(",") if c.strip()], arms)
        elif args.schedule:
            run_schedule_pass(pathlib.Path(args.schedule), pathlib.Path(args.cases),
                              pathlib.Path(args.out), set(arms) if arms else None)
        else:
            parser.error("choose --dev-dry-run or --schedule")
    except LeakError as leak:
        print(f"LEAK AUDIT ABORT (nothing sent): {leak}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
