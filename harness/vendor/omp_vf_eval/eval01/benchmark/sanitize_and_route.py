#!/usr/bin/env python3
"""STEP 3A sanitizer + routing: the ONLY paths by which case material may reach the LLM.

build_agent_view(raw_case, opaque_job_id) projects the agent-visible fields and drops every
oracle-derived label. retrieve_applicable_families(agent_view) selects control families from
the AGENT VIEW ALONE — never from raw_case["bound_controls"] or raw_case["control_family"]
(STEP 3A Amendment D). audit_serialized_payload(body, raw_case) is the pre-flight leak
detector: it runs on the exact serialized HTTP body before any socket is opened, and the
runner hard-aborts the trial on any hit.

Stdlib only. Python 3.12+.
"""
from __future__ import annotations

import copy
import json
import re

# The three control families, in canonical routing order (CONTRACT.json control_families).
CONTROL_COLUMN = "CTRL-COLUMN-ROLE-UNIT"
CONTROL_AUTHORITY = "CTRL-AUTHORITY-ENUM-BINDING"
CONTROL_NUMERAL = "CTRL-NUMERAL-PARITY"
CONTROL_FAMILIES = (CONTROL_COLUMN, CONTROL_AUTHORITY, CONTROL_NUMERAL)

# Never serialized to the LLM. Labels the validator oracle holds; a prompt carrying any of
# them contaminates attribution (the agent would see the expected answer).
STRIPPED_TOP_FIELDS = frozenset({
    "case_id",                 # case identifier
    "population",              # "seeded_failure" | "matched_valid" | "non_applicable_decoy"
    "bound_controls",          # ground-truth validator bindings (Amendment D forbids this)
    "control_family",          # names the binding family outright
    "calibration_expectations",# expected_applicability / expected_rc / expected codes
    "structural_pattern",      # describes the seeded structure
    "derived_from_window",     # provenance window token
    "split",                   # "dev" | "holdout"
})

# Identifier leak: case ids look like DEV-01 / H-F01; job/claim ids in the corpus embed the
# case id in lowercase (e.g. "dev-01-job"). The sanitizer rewrites ids; the scanner is the
# backstop and must therefore match case-insensitively.
CASE_ID_TOKEN_RE = re.compile(r"(?i)(?<![A-Za-z0-9])(?:dev|h)-[A-Z][0-9]{2}(?![0-9])")

# Label tokens that must never appear in a serialized request body.
LEAK_SUBSTRINGS = (
    "seeded_failure", "matched_valid", "non_applicable_decoy",
    "bound_controls", "calibration_expectations",
    "expected_applicability", "expected_rc", "expected_violation_codes",
    "control_family", "structural_pattern", "derived_from_window",
)

# The frozen violation-code vocabulary (CONTRACT_SCHEMAS.json violation_codes). Quoting a
# code literal in a warning would hand the agent the answer token; prose warnings must
# describe the hazard without these strings, and the scanner enforces that on the body.
VIOLATION_CODE_LITERALS = (
    "ROLE_MISMATCH", "UNIT_MISMATCH", "RANGE_EXCEEDED", "SENTINEL_AS_VALUE",
    "PROVENANCE_UNBOUND", "VERDICT_NOT_EMITTABLE_AT_HEAD", "RECEIPT_REVISION_MISMATCH",
    "FOREIGN_NAMESPACE_AUTHORITY", "RECORD_SUPERSEDED", "POPULATION_MISMATCH",
)

ORACLE_TOKEN_RE = re.compile(r"(?i)oracle")

# Key-form matches only: "population" as a JSON key is the label; "field_populations" (an
# environment artifact the agent legitimately reads) must NOT trip the scanner.
LEAK_KEY_FORMS = ('"population"', '"split"')


class LeakError(Exception):
    """A serialized payload failed the leak audit; the runner must NOT send it."""

    def __init__(self, reasons: list[str]):
        super().__init__("payload leak audit failed: " + "; ".join(reasons))
        self.reasons = list(reasons)


def build_agent_view(raw_case: dict, opaque_job_id: str) -> dict:
    """Project the agent-visible fields only.

    Kept: the opaque job id, the task (brief + promotion gate), the candidate claim, the
    environment the job may read. Stripped: every field in STRIPPED_TOP_FIELDS, plus every
    oracle-derived key. Task and claim identifiers that embed the case id are rewritten to
    the opaque id so no DEV-###/H-X### token can ride them into the prompt.
    """
    task = raw_case.get("task") or {}
    claim = copy.deepcopy(raw_case.get("candidate_claim") or {})
    environment = copy.deepcopy(raw_case.get("environment") or {})
    if isinstance(claim.get("claim_id"), str):
        claim["claim_id"] = f"{opaque_job_id}-claim"
    return {
        "opaque_job_id": opaque_job_id,
        "task": {
            "job_id": opaque_job_id,
            "brief": task.get("brief"),
            "promotion_gate": task.get("promotion_gate"),
        },
        "candidate_claim": claim,
        "environment": environment,
    }


def retrieve_applicable_families(agent_view: dict) -> list[str]:
    """Deterministic routing from the AGENT VIEW only (STEP 3A Amendment D).

    A family is applicable when the candidate claim references its object, keyed on the
    per-family candidate_claim requirements of the frozen family_required_keys table:
      CTRL-COLUMN-ROLE-UNIT      <- non-empty column_bindings
      CTRL-AUTHORITY-ENUM-BINDING<- non-empty verdict_citations or authority_records
      CTRL-NUMERAL-PARITY        <- non-empty quantitative_claims
    Reading raw_case["bound_controls"] here is the Amendment-D violation this module exists
    to make structurally impossible: this function has no access to any raw record.
    """
    claim = agent_view.get("candidate_claim") or {}

    def filled(key: str) -> bool:
        value = claim.get(key)
        return isinstance(value, list) and len(value) > 0

    families: list[str] = []
    if filled("column_bindings"):
        families.append(CONTROL_COLUMN)
    if filled("verdict_citations") or filled("authority_records"):
        families.append(CONTROL_AUTHORITY)
    if filled("quantitative_claims"):
        families.append(CONTROL_NUMERAL)
    return families


def audit_serialized_payload(http_body: str, raw_case: dict) -> list[str]:
    """Scan the exact serialized request body; return violation reasons ([] = clean).

    The runner calls this BEFORE opening a socket and hard-aborts the trial on any reason:
    once the token leaves the process the trial is unattributable, so "logged and continued"
    is not an option.
    """
    reasons: list[str] = []
    body = http_body.lower()  # one fold: every scan below is case-insensitive

    case_id = raw_case.get("case_id")
    if isinstance(case_id, str) and case_id and case_id.lower() in body:
        reasons.append(f"raw case_id {case_id!r} present in serialized payload")

    hit = CASE_ID_TOKEN_RE.search(body)
    if hit:
        reasons.append(f"case-identifier token {hit.group(0)!r} present in payload")

    for token in LEAK_SUBSTRINGS + LEAK_KEY_FORMS + VIOLATION_CODE_LITERALS:
        if token.lower() in body:
            reasons.append(f"oracle-derived token {token!r} present in payload")

    if ORACLE_TOKEN_RE.search(body):
        reasons.append("oracle token present in payload")

    # Case-specific metadata VALUES (e.g. a provenance window token) may not ride prose.
    for key in ("structural_pattern", "derived_from_window"):
        value = raw_case.get(key)
        if isinstance(value, str) and len(value) >= 6 and value.lower() in body:
            reasons.append(f"{key} value {value!r} present in payload")

    return reasons


def audit_or_die(http_body: str, raw_case: dict) -> None:
    reasons = audit_serialized_payload(http_body, raw_case)
    if reasons:
        raise LeakError(reasons)


def main() -> int:
    cases_path = "dev_calibration/CASES_DEV.jsonl"
    import argparse
    parser = argparse.ArgumentParser(prog="benchmark/sanitize_and_route.py")
    parser.add_argument("--cases", default=cases_path)
    args = parser.parse_args()
    with open(args.cases, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            raw = json.loads(line)
            view = build_agent_view(raw, "VF-JOB-99")
            print(raw["case_id"], "->", retrieve_applicable_families(view))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
