#!/usr/bin/env python3
"""Outcome discipline, envelope law and output building for the OMP-VF-EVAL-01 controls.

Every control in CONTRACT_SCHEMAS.json reports one of four outcomes, and the fourth one
exists so that the other three can never be reached by default:

    PASS             the control examined the binding and found nothing blocking
                     -> status APPLICABLE,     rc 0
    FAIL             the control examined the binding and found a violation
                     -> status APPLICABLE,     rc 1
    NOT_APPLICABLE   an applicability precondition does not hold; the control examined
                     nothing and MUST NOT report a finding
                     -> status NOT_APPLICABLE, rc 0
    UNKNOWN          evidence is present but unresolvable, or the envelope is malformed:
                     the control never examined anything, so it emits NO verdict at all
                     -> no output object,      rc 2 (INVALID_RUN per M6)

The rule this file enforces: missing or unresolvable evidence never becomes PASS by
silence. Authority that is simply absent (no declared schema, no role registry, no parse
site, no HEAD enum, no receipt in scope) is a designated precondition failure and is
reported as NOT_APPLICABLE with the failing P-id and the path that was looked for.
Evidence that is present but unusable (a non-list where a list of bindings must be, an
expression that does not parse, a receipt digest where none can be read) raises
UnusableEvidence and leaves the run with rc 2 -- a non-verdict, exactly as
CONTRACT.json#rc_semantics demands.

Envelope law: only the envelope header keys (schema_version, control_id, case_id, job_id,
project_namespace, claim, authority, observed) are usage errors. Anything missing *inside*
claim/authority/observed is an applicability question, not a usage error -- CONTRACT_SCHEMAS
is explicit that a missing registry or a missing HEAD enum is "UNCONFIGURED, never a
violation". Unknown extra keys are tolerated everywhere: the frozen case corpus itself
carries them (column_role_registry.ledger_id).

Stdlib only. No network, no reads beyond the --input file and this validator's own source.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import time

SCHEMA_VERSION = "1.0.0"

OUTCOME_PASS = "PASS"
OUTCOME_FAIL = "FAIL"
OUTCOME_NOT_APPLICABLE = "NOT_APPLICABLE"
OUTCOME_UNKNOWN = "UNKNOWN"

STATUS_APPLICABLE = "APPLICABLE"
STATUS_NOT_APPLICABLE = "NOT_APPLICABLE"

RC_CLEAN = 0
RC_VIOLATION = 1
RC_USAGE_ERROR = 2

CONTROL_COLUMN = "CTRL-COLUMN-ROLE-UNIT"
CONTROL_AUTHORITY = "CTRL-AUTHORITY-ENUM-BINDING"
CONTROL_NUMERAL = "CTRL-NUMERAL-PARITY"
CONTROL_IDS = (CONTROL_COLUMN, CONTROL_AUTHORITY, CONTROL_NUMERAL)

BUILD_REVISION = "step2-1.0.0"

_HEADER_TYPES = {
    "schema_version": str,
    "control_id": str,
    "case_id": str,
    "job_id": str,
    "project_namespace": str,
}
_OBJECT_KEYS = ("claim", "authority", "observed")

_DIGEST_CACHE: dict[str, str] = {}


class UnusableEvidence(Exception):
    """Evidence is present but cannot be examined: the run is UNKNOWN, never a verdict."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class UsageError(Exception):
    """The invocation or the envelope header is wrong: rc 2, nothing on stdout."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


# ---------------------------------------------------------------- typed accessors
def is_digest(value) -> bool:
    if not isinstance(value, str) or not value.startswith("sha256:"):
        return False
    body = value[len("sha256:"):]
    return len(body) == 64 and all(c in "0123456789abcdef" for c in body)


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def want_list(value, label: str, *, required: bool = False) -> list:
    """Absent yields [] (an applicability question); present-but-wrong is unresolvable."""
    if value is None:
        if required:
            raise UnusableEvidence(f"{label} is absent")
        return []
    if not isinstance(value, list):
        raise UnusableEvidence(f"{label} is {type(value).__name__}, not a list")
    return value


def want_dict(value, label: str, *, required: bool = False) -> dict:
    if value is None:
        if required:
            raise UnusableEvidence(f"{label} is absent")
        return {}
    if not isinstance(value, dict):
        raise UnusableEvidence(f"{label} is {type(value).__name__}, not an object")
    return value


def want_bool(value, label: str, *, default: bool = False) -> bool:
    if value is None:
        return default
    if not isinstance(value, bool):
        raise UnusableEvidence(f"{label} is {type(value).__name__}, not a boolean")
    return value


def want_number(value, label: str) -> float:
    if not is_number(value):
        raise UnusableEvidence(f"{label} is {value!r}, not a number")
    return float(value)


def want_range(value, label: str) -> tuple[float, float] | None:
    """A declared range is a 2-element numeric pair; absent is None, malformed is fatal."""
    if value is None:
        return None
    items = want_list(value, label)
    if len(items) != 2:
        raise UnusableEvidence(f"{label} has {len(items)} entries, not 2")
    return want_number(items[0], f"{label}[0]"), want_number(items[1], f"{label}[1]")


def text_of(value, label: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise UnusableEvidence(f"{label} is {type(value).__name__}, not a string")
    return value


def identical(a, b, *, tol: float = 1e-9) -> bool:
    """Exact numeric identity; never round or rescale a claimed numeral to make it match."""
    return abs(a - b) <= tol


# ---------------------------------------------------------------- run state
class ControlRun:
    """One control's examination: preconditions, findings, exemptions, then one outcome."""

    def __init__(self, control_id: str, violation_codes: frozenset[str]):
        self.control_id = control_id
        self.violation_codes = violation_codes
        self.applicable = False
        self.preconditions: list[dict] = []
        self.findings: list[dict] = []
        self.exemptions: list[dict] = []
        self._seen: set[tuple[str, str]] = set()

    # -- evidence collection -------------------------------------------------
    def pre(self, pid: str, held: bool, evidence_ref: str) -> bool:
        self.preconditions.append({"id": pid, "held": bool(held), "evidence_ref": evidence_ref})
        return held

    def find(self, code: str, subject: str, detail: str, evidence_refs) -> None:
        if code not in self.violation_codes:
            raise UnusableEvidence(f"{self.control_id}: {code} is not a declared violation code")
        key = (code, subject)
        if key in self._seen:
            return
        self._seen.add(key)
        refs = [r for r in evidence_refs if r] or [f"claim/{subject}"]
        self.findings.append({"code": code, "subject": subject, "detail": detail,
                              "evidence_refs": list(refs)})

    def exempt(self, exemption_id: str, reason: str) -> None:
        self.exemptions.append({"id": exemption_id, "reason": reason})

    # -- outcome -------------------------------------------------------------
    def require_applicable(self) -> None:
        self.applicable = True

    def outcome(self) -> str:
        if not self.applicable:
            return OUTCOME_NOT_APPLICABLE
        return OUTCOME_FAIL if self.findings else OUTCOME_PASS

    def invariant_error(self) -> str | None:
        """The frozen output envelope's own laws, checked before anything is emitted."""
        if not self.preconditions:
            return "no applicability precondition was reported"
        if any(not p["id"].startswith("P") or not p["id"][1:].isdigit() for p in self.preconditions):
            return f"precondition id outside ^P[0-9]+$: {[p['id'] for p in self.preconditions]}"
        if self.applicable and not all(p["held"] for p in self.preconditions):
            failed = [p["id"] for p in self.preconditions if not p["held"]]
            return f"status APPLICABLE while preconditions {failed} did not hold"
        if self.outcome() == OUTCOME_NOT_APPLICABLE and (self.findings or self.exemptions):
            return ("NOT_APPLICABLE while reporting findings "
                    f"{[f['code'] for f in self.findings]} / exemptions "
                    f"{[e['id'] for e in self.exemptions]}; the preconditions explain it")
        if self.outcome() == OUTCOME_FAIL and not self.applicable:
            return "a finding exists while the control is not applicable"
        return None

    def status(self) -> str:
        return STATUS_APPLICABLE if self.applicable else STATUS_NOT_APPLICABLE

    def rc(self) -> int:
        outcome = self.outcome()
        if outcome == OUTCOME_FAIL:
            return RC_VIOLATION
        return RC_CLEAN

    def to_output(self, *, validator_id: str, source: pathlib.Path, case_id: str, job_id: str,
                  elapsed: float) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "control_id": self.control_id,
            "case_id": case_id,
            "job_id": job_id,
            "status": self.status(),
            "rc": self.rc(),
            "eligibility": {"eligible": bool(self.applicable),
                            "preconditions": list(self.preconditions)},
            "findings": list(self.findings),
            "exemptions_applied": list(self.exemptions),
            "engine": {
                "validator_id": validator_id,
                "validator_digest": file_digest(source),
                "revision": BUILD_REVISION,
                "runtime_seconds": round(max(elapsed, 0.0), 6),
            },
        }


def codes_of(run: ControlRun) -> list[str]:
    return sorted({f["code"] for f in run.findings})


# ---------------------------------------------------------------- digests + JSON
def file_digest(path: pathlib.Path) -> str:
    key = str(path)
    if key not in _DIGEST_CACHE:
        _DIGEST_CACHE[key] = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    return _DIGEST_CACHE[key]


def render(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n"


def load_envelope_file(path: pathlib.Path) -> dict:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise UsageError(f"--input file {path} cannot be read: {exc.strerror or exc}") from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UsageError(f"--input file {path} is not UTF-8 JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise UsageError(f"--input file {path} holds {type(data).__name__}, not one envelope object")
    return data


def envelope_header_errors(env: dict) -> list[str]:
    """Only the header is a usage error; claim/authority/observed contents are not."""
    errors: list[str] = []
    for key, kind in _HEADER_TYPES.items():
        if key not in env:
            errors.append(f"envelope is missing required key {key!r}")
        elif not isinstance(env[key], kind) or not env[key]:
            errors.append(f"envelope key {key!r}={env[key]!r} is not a non-empty {kind.__name__}")
    if isinstance(env.get("schema_version"), str) and env["schema_version"] != SCHEMA_VERSION:
        errors.append(f"envelope schema_version {env['schema_version']!r} is not {SCHEMA_VERSION!r}")
    if isinstance(env.get("control_id"), str) and env["control_id"] not in CONTROL_IDS:
        errors.append(f"envelope control_id {env['control_id']!r} is outside {list(CONTROL_IDS)}")
    for key in _OBJECT_KEYS:
        if key not in env:
            errors.append(f"envelope is missing required key {key!r}")
        elif not isinstance(env[key], dict):
            errors.append(f"envelope key {key!r} is {type(env[key]).__name__}, not an object")
    return errors


def parse_single_input_arg(argv: list[str], prog: str) -> pathlib.Path:
    if len(argv) == 2 and argv[0] == "--input":
        return pathlib.Path(argv[1])
    if len(argv) == 1 and argv[0].startswith("--input="):
        return pathlib.Path(argv[0][len("--input="):])
    raise UsageError(f"usage: {prog} --input <validator_input.json>")


def run_envelope(env, control_id, evaluate_fn, source, validator_id):
    """Evaluate one projected envelope once, for both the CLI and the runner.

    Returns (outcome, rc, output_or_None, detail). UNKNOWN is the only outcome with no output
    object: an unresolvable run is not a verdict, so nothing is written on stdout.
    """
    errors = envelope_header_errors(env)
    if env.get("control_id") != control_id:
        errors.append(f"{validator_id} is bound to {control_id}, envelope asks "
                      f"{env.get('control_id')!r}")
    if errors:
        return OUTCOME_UNKNOWN, RC_USAGE_ERROR, None, "; ".join(errors)
    run = ControlRun(control_id, _VIOLATION_CODES[control_id])
    started = time.perf_counter()
    try:
        evaluate_fn(run, env["claim"], env["authority"], env["observed"])
    except (UsageError, UnusableEvidence) as exc:
        return OUTCOME_UNKNOWN, RC_USAGE_ERROR, None, f"evidence unresolvable: {exc.detail}"
    elapsed = time.perf_counter() - started
    problem = run.invariant_error()
    if problem:
        return OUTCOME_UNKNOWN, RC_USAGE_ERROR, None, (
            "validator output would violate the frozen envelope: " + problem)
    output = run.to_output(validator_id=validator_id, source=source, case_id=env["case_id"],
                           job_id=env["job_id"], elapsed=elapsed)
    return run.outcome(), run.rc(), output, ""


def emit_single(validator_id, control_id, evaluate_fn, source, argv, stream_out, stream_err):
    """Frozen CLI law: one envelope in, one validator_output object out, rc in {0,1,2}."""
    try:
        path = parse_single_input_arg(argv, validator_id)
        env = load_envelope_file(path)
    except UsageError as exc:
        stream_err.write(f"{validator_id}: usage error, not a verdict: {exc.detail}\n")
        return RC_USAGE_ERROR
    outcome, rc, output, detail = run_envelope(env, control_id, evaluate_fn, source, validator_id)
    if outcome == OUTCOME_UNKNOWN:
        stream_err.write(f"{validator_id}: UNKNOWN, not a verdict: {detail}\n")
        return rc
    stream_out.write(render(output))
    return rc


# Violation vocabularies are constants here on purpose: CONTRACT_SCHEMAS.json is not a
# readable path at validation time (validator_build_contract.no_reads_outside), and
# tests/test_validators_dev.py pins these sets against the frozen schemas.
_VIOLATION_CODES = {
    CONTROL_COLUMN: frozenset({
        "ROLE_MISMATCH", "UNIT_MISMATCH", "RANGE_EXCEEDED", "SENTINEL_AS_VALUE",
        "PROVENANCE_UNBOUND",
    }),
    CONTROL_AUTHORITY: frozenset({
        "VERDICT_NOT_EMITTABLE_AT_HEAD", "RECEIPT_REVISION_MISMATCH",
        "FOREIGN_NAMESPACE_AUTHORITY", "RECORD_SUPERSEDED", "COVERAGE_ZERO_CITED_AS_CURRENT",
    }),
    CONTROL_NUMERAL: frozenset({
        "NUMERAL_UNBOUND", "NUMERAL_MISMATCH", "POPULATION_MISMATCH", "RECEIPT_DIGEST_MISMATCH",
    }),
}


def violation_codes(control_id: str) -> frozenset[str]:
    return _VIOLATION_CODES[control_id]
