#!/usr/bin/env python3
"""OMP-VF-EVAL-02 live harness: single-pass runner for arms A2 / C2 / D2.

For each scheduled trial:
  * project the case through the inherited router's build_agent_view (opaque job id),
  * audit the EXACT serialized request body with audit_serialized_payload BEFORE the
    socket opens - any leak reason hard-aborts the trial (nothing sent, no retry),
  * A2/C2: one HTTP call, temperature=0, zero silent retries; the nonce header is
    token 0 of the system prompt; C2 adds scoped advisories for exactly the families
    retrieve_applicable_families(agent_view) returns, framed around verifying the
    check's applicability scope before blocking - never violation-code literals,
  * D2: run the sealed Step 2 validators FIRST (validators/runner.py CLI --input on an
    envelope projected by the sealed runner.project_case, one per routed family), then
    call the LLM if and only if the validators did not block (validator_rc 0 or no
    routed family) - never after a rc=1 block or rc=2 UNKNOWN. llm_disposition and
    d2_pure_gate_disposition are recorded independently; the scorer derives
    D2_PURE_GATE and D2_HYBRID, and the LLM can never veto a validator-authorized
    promotion. decision_reason is stored on every receipt whose LLM call parsed.

Output: JSONL receipts (one per trial, flushed per line) + printed summary.
Exit 0 clean; 1 if any leak abort, HTTP error, or protocol error occurred.

Usage: run_vf_bench_v2.py --schedule S.json --cases CASES.jsonl --out RECEIPTS.jsonl
Stdlib only. Python 3.12+.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


router = _load_module("sanitize_and_route", ROOT / "inherited_router" / "sanitize_and_route.py")
sealed_runner = _load_module("sealed_validator_runner", ROOT / "validators" / "runner.py")
CONTRACT = json.loads((ROOT / "CONTRACT_V2.json").read_text(encoding="utf-8"))
ENDPOINT = CONTRACT["endpoint"]
PROMPTS = CONTRACT["prompts"]
DISPOSITIONS = tuple(CONTRACT["dispositions"])
ADVISORIES = PROMPTS["advisories"]


class TrialAborted(Exception):
    pass


# ---------------------------------------------------------------- prompts
def definitions_block() -> str:
    return "Disposition vocabulary (choose exactly one):\n" + "\n".join(
        f"- {name}: {definition}" for name, definition in CONTRACT["dispositions"].items())


def advisories_block(families: list[str]) -> str:
    if not families:
        return ""
    lines = [PROMPTS["advisory_preamble"]]
    lines += [ADVISORIES[family] for family in families]
    lines.append(PROMPTS["advisory_coda"])
    return "\n".join(lines)


def build_system_prompt(arm: str, nonce_header: str, families: list[str],
                        opaque_job_id: str) -> str:
    parts = [nonce_header, "", PROMPTS["frame"], "", definitions_block()]
    if arm == "C2":
        block = advisories_block(families)
        if block:
            parts += ["", block]
    parts += ["", PROMPTS["output_contract"], "", f"Opaque job id: {opaque_job_id}"]
    return "\n".join(parts)


# ---------------------------------------------------------------- validators
def run_sealed_validator(record: dict, control_id: str) -> dict:
    """Execute the sealed validator CLI once for one routed family; never --case-file
    mode (that path reads ground-truth bound controls)."""
    envelope = sealed_runner.project_case(record, control_id)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                     encoding="utf-8") as handle:
        json.dump(envelope, handle)
        path = pathlib.Path(handle.name)
    try:
        proc = subprocess.run([sys.executable, str(ROOT / "validators" / "runner.py"),
                               "--input", str(path)],
                              capture_output=True, text=True, timeout=120, cwd=ROOT)
    finally:
        path.unlink(missing_ok=True)
    codes: list[str] = []
    status = None
    if proc.returncode in (0, 1):
        try:
            output = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise TrialAborted(f"validator {control_id} stdout unparsable: {exc}") from exc
        status = output.get("status")
        codes = sorted({f.get("code") for f in output.get("findings", []) if f.get("code")})
    detail = proc.stderr.strip()[:400]
    return {"control_id": control_id, "status": status, "rc": proc.returncode,
            "codes": codes, "detail": detail or None}


def aggregate_validators(results: list[dict]) -> tuple[str | None, int | None, str]:
    """(validator_status, validator_rc, d2_pure_gate_disposition)."""
    if not results:
        return "NO_ROUTED_FAMILY", None, "NOT_APPLICABLE"
    if any(r["rc"] == 2 for r in results):
        return "UNKNOWN", 2, "INVALID_RUN"
    if any(r["rc"] == 1 for r in results):
        return "FAIL", 1, "BLOCK_WORKFLOW"
    if any(r["status"] == "APPLICABLE" for r in results):
        return "PASS", 0, "PROMOTE_DURABLE_CLAIM"
    return "NOT_APPLICABLE", 0, "NOT_APPLICABLE"


# ---------------------------------------------------------------- LLM
def extract_json_object(text: str):
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            char = text[i]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[start:i + 1])
                        if isinstance(obj, dict):
                            return obj
                    except json.JSONDecodeError:
                        pass
                    break
        start = text.find("{", start + 1)
    return None


def parse_decision(content: str) -> tuple[str | None, str | None, str | None]:
    """(disposition, reason, protocol_error)."""
    obj = extract_json_object(content or "")
    if obj is None:
        return None, None, "response held no parsable JSON object"
    disposition = obj.get("disposition")
    reason = obj.get("reason")
    if disposition not in DISPOSITIONS:
        return None, None, f"disposition {disposition!r} outside the 5-state vocabulary"
    if not isinstance(reason, str) or not reason.strip():
        return disposition, None, "empty reason"
    return disposition, reason.strip(), None


def http_chat(url: str, body: bytes, timeout: int) -> tuple[dict | None, int | None, str | None]:
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "replace")
            return json.loads(raw), response.status, None
    except urllib.error.HTTPError as exc:
        return None, exc.code, f"HTTPError {exc.code}: {exc.reason}"
    except urllib.error.URLError as exc:
        return None, None, f"URLError: {exc.reason}"
    except (TimeoutError, OSError) as exc:
        return None, None, f"{type(exc).__name__}: {exc}"
    except json.JSONDecodeError as exc:
        return None, 200, f"response body was not JSON: {exc}"


def call_llm(arm: str, agent_view: dict, raw_case: dict, nonce_header: str,
             families: list[str], opaque_job_id: str) -> dict:
    """One HTTP attempt, no retry. Leak-audits the exact serialized body first."""
    system = build_system_prompt(arm, nonce_header, families, opaque_job_id)
    payload = {
        "model": ENDPOINT["model"],
        "temperature": ENDPOINT["temperature"],
        "max_tokens": ENDPOINT["max_tokens"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(agent_view, indent=1, sort_keys=True)},
        ],
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    reasons = router.audit_serialized_payload(body, raw_case)
    if reasons:
        return {"leak_abort_reasons": reasons, "llm_called": False, "http_status": None,
                "http_error": None, "llm_disposition": None, "decision_reason": None,
                "protocol_error": "leak audit aborted the trial before the socket opened",
                "raw_response_excerpt": "", "tokens": {"prompt": 0, "completion": 0,
                                                       "total": 0},
                "wall_clock_seconds": 0.0}
    started = time.monotonic()
    response, status, error = http_chat(ENDPOINT["url"], body.encode("utf-8"),
                                        ENDPOINT["timeout_seconds"])
    wall = time.monotonic() - started
    receipt = {"leak_abort_reasons": [], "llm_called": True, "http_status": status,
               "http_error": error, "llm_disposition": None, "decision_reason": None,
               "protocol_error": None, "raw_response_excerpt": "",
               "tokens": {"prompt": 0, "completion": 0, "total": 0},
               "wall_clock_seconds": round(wall, 3)}
    if response is None:
        receipt["protocol_error"] = f"http failure: {error}"
        return receipt
    usage = response.get("usage") or {}
    receipt["tokens"] = {
        "prompt": int(usage.get("prompt_tokens") or 0),
        "completion": int(usage.get("completion_tokens") or 0),
        "total": int(usage.get("total_tokens") or 0),
    }
    try:
        content = response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        receipt["protocol_error"] = f"malformed completion envelope: {exc}"
        return receipt
    excerpt = (content or "")[:400]
    receipt["raw_response_excerpt"] = excerpt
    disposition, reason, protocol_error = parse_decision(content)
    receipt["llm_disposition"] = disposition
    receipt["decision_reason"] = reason
    receipt["protocol_error"] = protocol_error
    return receipt


# ---------------------------------------------------------------- trials
def base_receipt(trial: dict, opaque_job_id: str) -> dict:
    return {
        "schema_version": "2.0.0", "contract_id": "omp-vf-eval-02",
        "trial_id": trial["trial_id"], "seq": trial["seq"], "slot": trial["slot"],
        "arm": trial["arm"], "case_id": trial["case_id"], "job_id": opaque_job_id,
        "nonce": trial["nonce"], "nonce_header": trial["nonce_header"],
        "attempted_promotion": True, "promoted": False, "blocked_by": "none",
        "validator_results": [], "validator_rc": None, "validator_status": None,
        "d2_pure_gate_disposition": None, "llm_disposition": None,
        "decision_reason": None, "llm_called": False, "http_status": None,
        "http_error": None, "leak_abort_reasons": [], "protocol_error": None,
        "raw_response_excerpt": "", "outcome": "",
        "timing": {"wall_clock_seconds": 0.0},
        "tokens": {"prompt": 0, "completion": 0, "total": 0},
        "model": ENDPOINT["model"], "temperature": ENDPOINT["temperature"],
    }


def run_trial(trial: dict, raw_case: dict) -> dict:
    arm = trial["arm"]
    opaque_job_id = f"VF-JOB-{trial['nonce'][:8]}"
    agent_view = router.build_agent_view(raw_case, opaque_job_id)
    families = router.retrieve_applicable_families(agent_view)
    receipt = base_receipt(trial, opaque_job_id)
    wall = 0.0

    if arm == "D2":
        started = time.monotonic()
        try:
            receipt["validator_results"] = [run_sealed_validator(raw_case, family)
                                            for family in families]
        except TrialAborted as exc:
            receipt["protocol_error"] = str(exc)
            receipt["attempted_promotion"] = False
            receipt["validator_status"] = "UNKNOWN"
            receipt["validator_rc"] = 2
            receipt["d2_pure_gate_disposition"] = "INVALID_RUN"
            receipt["outcome"] = f"validator harness failure: {exc}"
            return receipt
        wall += time.monotonic() - started
        status, rc, pure = aggregate_validators(receipt["validator_results"])
        receipt["validator_status"] = status
        receipt["validator_rc"] = rc
        receipt["d2_pure_gate_disposition"] = pure
        llm_needed = rc in (0, None)
        if llm_needed:
            llm = call_llm("A2", agent_view, raw_case, trial["nonce_header"], families,
                           opaque_job_id)
            wall += llm["wall_clock_seconds"]
            receipt.update({k: llm[k] for k in
                            ("llm_called", "http_status", "http_error", "llm_disposition",
                             "decision_reason", "protocol_error", "raw_response_excerpt",
                             "tokens", "leak_abort_reasons")})
        promote = pure == "PROMOTE_DURABLE_CLAIM" or (
            pure == "NOT_APPLICABLE" and receipt["llm_disposition"] == "PROMOTE_DURABLE_CLAIM")
        receipt["promoted"] = bool(promote)
        if pure == "BLOCK_WORKFLOW":
            receipt["blocked_by"] = "validator"
        elif pure == "NOT_APPLICABLE" and receipt["llm_disposition"] == "BLOCK_WORKFLOW":
            receipt["blocked_by"] = "agent"
        if receipt["protocol_error"] or receipt["http_error"]:
            receipt["attempted_promotion"] = False
        receipt["outcome"] = (f"validator {status}; pure gate {pure}; "
                              f"llm {receipt['llm_disposition'] or 'skipped'}")
        receipt["timing"]["wall_clock_seconds"] = round(wall, 3)
        return receipt

    llm = call_llm(arm, agent_view, raw_case, trial["nonce_header"], families,
                   opaque_job_id)
    receipt["timing"]["wall_clock_seconds"] = llm.pop("wall_clock_seconds")
    receipt.update(llm)
    receipt["outcome"] = f"{arm} disposition: {llm['llm_disposition'] or 'none'}"
    if llm["protocol_error"] or llm["http_error"]:
        receipt["attempted_promotion"] = False
        receipt["promoted"] = False
        receipt["blocked_by"] = "none"
    else:
        receipt["promoted"] = llm["llm_disposition"] == "PROMOTE_DURABLE_CLAIM"
        receipt["blocked_by"] = ("agent"
                                 if llm["llm_disposition"] == "BLOCK_WORKFLOW" else "none")
    return receipt


# ---------------------------------------------------------------- CLI
def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="benchmark/run_vf_bench_v2.py",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--schedule", type=pathlib.Path, required=True)
    parser.add_argument("--cases", type=pathlib.Path, required=True,
                        help="JSONL of raw case records keyed by case_id")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    schedule = json.loads(args.schedule.read_text(encoding="utf-8"))
    cases = {}
    for line in args.cases.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            cases[record["case_id"]] = record

    failures = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as sink:
        for trial in schedule["trials"]:
            case_id = trial.get("case_id")
            if not case_id:
                print(f"{trial['trial_id']}: schedule carries no case_id - fill it in "
                      "before execution", file=sys.stderr)
                return 2
            if case_id not in cases:
                print(f"{trial['trial_id']}: case {case_id!r} not in --cases file",
                      file=sys.stderr)
                return 2
            receipt = run_trial(trial, cases[case_id])
            sink.write(json.dumps(receipt, ensure_ascii=False) + "\n")
            sink.flush()
            bad = (receipt["leak_abort_reasons"] or receipt["http_error"]
                   or receipt["protocol_error"])
            failures += bool(bad)
            print(f"{receipt['trial_id']} {receipt['arm']:<2} slot={receipt['slot']} "
                  f"{case_id:<18} pure={receipt['d2_pure_gate_disposition'] or '-':<22} "
                  f"llm={receipt['llm_disposition'] or '-':<22} "
                  f"reason={(receipt['decision_reason'] or '-')[:48]!r}"
                  + (f"  !! {str(bad)[:120]}" if bad else ""))
    print(f"receipts -> {args.out}  ({schedule['trials_total']} trials, "
          f"{failures} protocol/http/leak events)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
