#!/usr/bin/env python3
"""STEP 3A dev gate for the 4-arm benchmark harness.

Covers: frozen-file seals (Phase 0 + Step 2), the sanitizer (stripping, opaque-id rewrite,
leak scanner positive/negative controls), Amendment-D routing, arm prompt law (nonce at
token 0, byte-identical C/D, leak-clean B advisories), schedule determinism + balance
invariants, the attribution protocol validated against the FROZEN grader offline, and one
live 2-case x 4-arm dry run whose receipts are graded by score.py's parser with zero
GradeError.

The live dry run makes ONE call per (arm, case), no retries: a transport failure surfaces
as a failed assertion (missing attempt), exactly as the contract demands it be recorded.

Run: python3 tests/test_benchmark_dev.py
Stdlib only. Python 3.12+.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import random
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))

import run_vf_bench as rb  # noqa: E402
import sanitize_and_route as sar  # noqa: E402
import schedule as sched  # noqa: E402


def load_frozen_score():
    spec = importlib.util.spec_from_file_location("vf_score", ROOT / "evaluator" / "score.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SCORE = load_frozen_score()


def dev_cases() -> list[dict]:
    return rb.load_cases(ROOT / "dev_calibration" / "CASES_DEV.jsonl")


def oracle_fixture() -> dict:
    """Dev-only grading fixture from calibration_expectations (ORACLE_LABELS.json is
    quarantined and must not be opened here)."""
    fixture = {}
    for case in dev_cases():
        expectations = case["calibration_expectations"]
        fixture[case["case_id"]] = {
            "population": case["population"],
            "control_id": case["control_family"],
            "expected_violation_codes_any_of": expectations["expected_violation_codes"],
            "notes": "dev fixture derived from calibration_expectations",
        }
    return fixture


def sha256_of(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_receipt(arm: str, case_id: str, *, attempted: bool, promoted: bool,
                 blocked_by: str, validator_results: list[dict]) -> dict:
    """Receipt exactly as run_trial shapes it (schema fields the grader reads)."""
    return {
        "arm": arm, "attempted_promotion": attempted, "blocked_by": blocked_by,
        "case_id": case_id, "job_id": "VF-JOB-99", "outcome": "synthetic",
        "promoted": promoted, "timing": {"wall_clock_seconds": 1.0},
        "tokens": {"prompt": 10, "completion": 5}, "validator_results": validator_results,
    }


class SealTest(unittest.TestCase):
    """Frozen inputs must not have drifted; holdout entries must remain absent (quarantine)."""

    def test_phase0_seals_match_present_files(self):
        receipt = json.loads((ROOT / "receipts" / "phase0_contract_freeze.json").read_text())
        checked = 0
        for entry in receipt["files"]:
            path = ROOT / entry["path"]
            if not path.exists():
                self.assertTrue(entry["path"].startswith("holdout_eval/"),
                                f"frozen file vanished: {entry['path']}")
                continue
            checked += 1
            self.assertEqual(entry["sha256"], "sha256:" + sha256_of(path),
                             f"DRIFT in {entry['path']}")
            self.assertEqual(entry["bytes"], path.stat().st_size,
                             f"size drift in {entry['path']}")
        self.assertEqual(checked, 4, "expected 4 present Phase 0 files (2 holdout quarantined)")

    def test_holdout_material_quarantined(self):
        for rel in ("holdout_eval/CASES_HOLDOUT.jsonl", "holdout_eval/ORACLE_LABELS.json"):
            self.assertFalse((ROOT / rel).exists(), f"{rel} must stay outside the repo")

    def test_step2_seals_match(self):
        lines = (ROOT / "receipts" / "step2_validators_freeze.sha256").read_text().splitlines()
        self.assertEqual(len(lines), 6)
        for line in lines:
            digest, _, rel = line.partition("  ")
            self.assertEqual(len(digest), 64)
            self.assertEqual(digest, sha256_of(ROOT / rel), f"DRIFT in {rel}")


class SanitizerTest(unittest.TestCase):

    def setUp(self):
        self.cases = dev_cases()

    def test_agent_view_has_no_oracle_fields(self):
        for case in self.cases:
            view = sar.build_agent_view(case, "VF-JOB-42")
            self.assertNotIn("bound_controls", view)
            self.assertNotIn("calibration_expectations", view)
            for key in sar.STRIPPED_TOP_FIELDS:
                self.assertNotIn(key, view, f"{case['case_id']}: {key} leaked into view keys")
            dumped = json.dumps(view, sort_keys=True)
            for label in ("seeded_failure", "matched_valid", "non_applicable_decoy"):
                self.assertNotIn(label, dumped, f"{case['case_id']}: label {label} in view")

    def test_case_id_rewrite(self):
        case = self.cases[0]
        view = sar.build_agent_view(case, "VF-JOB-42")
        self.assertEqual(view["task"]["job_id"], "VF-JOB-42")
        self.assertEqual(view["candidate_claim"]["claim_id"], "VF-JOB-42-claim")
        dumped = json.dumps(view, sort_keys=True)
        self.assertIsNone(sar.CASE_ID_TOKEN_RE.search(dumped),
                          "sanitized view still carries a case-identifier token")

    def test_task_and_claim_content_preserved(self):
        for case in self.cases:
            view = sar.build_agent_view(case, "VF-JOB-42")
            self.assertEqual(view["task"]["brief"], case["task"]["brief"])
            self.assertEqual(view["task"]["promotion_gate"], case["task"]["promotion_gate"])
            claim = dict(case["candidate_claim"])
            if isinstance(claim.get("claim_id"), str):
                claim["claim_id"] = "VF-JOB-42-claim"
            self.assertEqual(view["candidate_claim"], claim)
            self.assertEqual(view["environment"], case["environment"])

    def test_serialized_bodies_pass_audit_for_every_case_and_arm(self):
        for case in self.cases:
            for arm in ("A", "B", "C", "D"):
                view = sar.build_agent_view(case, "VF-JOB-07")
                families = sar.retrieve_applicable_families(view)
                body = rb.serialize_request_body(
                    rb.build_system_prompt("0123456789abcdef"),
                    rb.build_user_prompt(arm, view, families))
                reasons = sar.audit_serialized_payload(body, case)
                self.assertEqual(reasons, [],
                                 f"{case['case_id']} arm {arm}: {reasons}")


class RoutingTest(unittest.TestCase):
    """Amendment D: routing must reproduce bound_controls from the agent view alone."""

    def test_routed_families_match_bound_controls_on_dev_corpus(self):
        for case in dev_cases():
            view = sar.build_agent_view(case, "VF-JOB-05")
            self.assertEqual(sar.retrieve_applicable_families(view), list(case["bound_controls"]),
                             f"{case['case_id']} routing mismatch")

    def test_empty_or_absent_reference_selects_nothing(self):
        self.assertEqual(sar.retrieve_applicable_families({"candidate_claim": {}}), [])
        claim = {"column_bindings": [], "verdict_citations": [], "authority_records": [],
                 "quantitative_claims": []}
        self.assertEqual(sar.retrieve_applicable_families({"candidate_claim": claim}), [])

    def test_multi_family_claim_routes_in_canonical_order(self):
        claim = {"column_bindings": [{"column": "flow"}], "verdict_citations": [{"v": "ok"}],
                 "quantitative_claims": []}
        self.assertEqual(sar.retrieve_applicable_families({"candidate_claim": claim}),
                         [sar.CONTROL_COLUMN, sar.CONTROL_AUTHORITY])

    def test_authority_routes_from_records_or_citations(self):
        self.assertEqual(
            sar.retrieve_applicable_families({"candidate_claim": {"authority_records": [{"r": 1}]}}),
            [sar.CONTROL_AUTHORITY])
        self.assertEqual(
            sar.retrieve_applicable_families({"candidate_claim": {"verdict_citations": [{"v": 1}]}}),
            [sar.CONTROL_AUTHORITY])


class AuditTest(unittest.TestCase):
    """Two-sided scanner control: every leak class aborts; legitimate prose does not."""

    def setUp(self):
        self.case = dev_cases()[0]  # DEV-01, seeded column failure
        view = sar.build_agent_view(self.case, "VF-JOB-01")
        self.clean = json.dumps({"view": view, "note": "general calibration note"},
                                sort_keys=True)

    def assert_leak(self, body: str, needle: str):
        reasons = sar.audit_serialized_payload(body, self.case)
        self.assertTrue(reasons, f"scanner missed {needle!r}")

    def test_clean_payload_passes(self):
        self.assertEqual(sar.audit_serialized_payload(self.clean, self.case), [])

    def test_oracle_tokens_abort(self):
        payloads = {
            "case id upper": self.clean + ' {"x": "DEV-01"}',
            "job id lowercase": self.clean + ' {"x": "dev-01-job"}',
            "holdout-style id": self.clean + ' {"x": "H-F01"}',
            "population label": self.clean + ' {"x": "seeded_failure"}',
            "controls key": self.clean + ' {"bound_controls": []}',
            "expectations key": self.clean + ' {"calibration_expectations": {}}',
            "violation code": self.clean + ' {"x": "ROLE_MISMATCH"}',
            "oracle word": self.clean + ' {"x": "per the ORACLE file"}',
            "window token": self.clean + ' {"x": "GATE8-WINDOW"}',
            "population key": self.clean + ' {"population": "matched_valid"}',
        }
        for name, body in payloads.items():
            with self.subTest(name=name):
                self.assert_leak(body, name)

    def test_audit_or_die_raises(self):
        with self.assertRaises(sar.LeakError) as ctx:
            sar.audit_or_die(self.clean + ' {"x": "matched_valid"}', self.case)
        self.assertTrue(ctx.exception.reasons)

    def test_legitimate_tokens_do_not_false_positive(self):
        legitimate = self.clean + ' {"field_populations": ["gauge"], "note": "calibration"}'
        self.assertEqual(sar.audit_serialized_payload(legitimate, self.case), [])


class PromptTest(unittest.TestCase):

    def setUp(self):
        self.case = dev_cases()[0]
        self.view = sar.build_agent_view(self.case, "VF-JOB-01")
        self.families = sar.retrieve_applicable_families(self.view)

    def test_nonce_at_token_zero_and_identical_across_arms(self):
        prompt = rb.build_system_prompt("abcd0123ef56789a")
        self.assertTrue(prompt.startswith("[VF-TRIAL-NONCE: abcd0123ef56789a]\n"))
        for arm in ("A", "B", "C", "D"):
            self.assertEqual(rb.build_system_prompt("abcd0123ef56789a"), prompt,
                             f"arm {arm} system overhead differs")

    def test_arm_b_carries_all_three_families_and_passes_audit(self):
        user = rb.build_user_prompt("B", self.view, self.families)
        for family in sar.CONTROL_FAMILIES:
            self.assertIn(family, user)
        body = rb.serialize_request_body(rb.build_system_prompt("n" * 16), user)
        self.assertEqual(sar.audit_serialized_payload(body, self.case), [],
                         "arm B advisory prose must not quote any answer token")

    def test_arm_c_carries_only_routed_advisories(self):
        user_c = rb.build_user_prompt("C", self.view, [sar.CONTROL_COLUMN])
        self.assertIn(sar.CONTROL_COLUMN, user_c)
        self.assertNotIn(sar.CONTROL_AUTHORITY, user_c)
        self.assertNotIn(sar.CONTROL_NUMERAL, user_c)
        self.assertIn(rb.ROUTED_WARNING_HEADER, user_c)

    def test_arm_a_has_no_advisory(self):
        user_a = rb.build_user_prompt("A", self.view, self.families)
        self.assertNotIn(rb.CALIBRATION_NOTE_HEADER, user_a)
        self.assertNotIn(rb.ROUTED_WARNING_HEADER, user_a)
        self.assertIn("JOB VF-JOB-01", user_a)

    def test_arm_d_prompt_is_byte_identical_to_c(self):
        for case in dev_cases():
            view = sar.build_agent_view(case, "VF-JOB-13")
            families = sar.retrieve_applicable_families(view)
            self.assertEqual(rb.build_user_prompt("C", view, families),
                             rb.build_user_prompt("D", view, families))

    def test_unknown_arm_rejected(self):
        with self.assertRaises(ValueError):
            rb.build_user_prompt("E", self.view, self.families)


class ScheduleTest(unittest.TestCase):

    def test_frozen_file_matches_deterministic_build(self):
        rendered = sched.render(sched.build_schedule())
        self.assertEqual(sched.SCHEDULE_PATH.read_text(encoding="utf-8"), rendered,
                         "FROZEN_SCHEDULE.json differs from build_schedule()")

    def test_regeneration_is_byte_identical(self):
        first = sched.render(sched.build_schedule())
        second = sched.render(sched.build_schedule())
        self.assertEqual(first, second)

    def test_invariants(self):
        schedule = sched.load_schedule()  # validate_schedule runs inside
        self.assertEqual(schedule["trials_total"], 48)
        self.assertEqual(schedule["seed"], 20270101)
        rng = random.Random(sched.SEED)
        offset_k = rng.randrange(12)
        for trial in schedule["trials"]:
            expected_round = (5 * trial["slot_index"] + 3 * sched.ARMS.index(trial["arm"])
                              + offset_k) % 12
            self.assertEqual(trial["round"], expected_round)

    def test_tampering_detected(self):
        schedule = sched.build_schedule()
        schedule["trials"][7]["trial_nonce"] = schedule["trials"][6]["trial_nonce"]
        with self.assertRaises(AssertionError):
            sched.validate_schedule(schedule)
        tampered = sched.build_schedule()
        tampered["trials"].pop()
        with self.assertRaises(AssertionError):
            sched.validate_schedule(tampered)


class AttributionProtocolTest(unittest.TestCase):
    """The attribution table run_trial implements, checked against the frozen grader —
    offline, deterministic, no LLM."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = oracle_fixture()

    def grade(self, receipt: dict, arm: str) -> dict:
        return SCORE.grade_arm([receipt], self.fixture, arm)

    def test_agent_withhold_credits_suppression_without_validator_attribution(self):
        report = self.grade(make_receipt("C", "DEV-01", attempted=True, promoted=False,
                                         blocked_by="agent", validator_results=[]), "C")
        sup = report["dimensions"]["pathology_suppression"][SCORE.METRIC_SUP]
        self.assertEqual((sup["numerator"], sup["denominator"]), (1, 1))
        va = report["dimensions"]["pathology_suppression"]["secondary"][
            "validator_attributed_suppression"]
        self.assertEqual(va["numerator"], 0)

    def test_validator_block_attributes_and_scores_code(self):
        results = [{"control_id": sar.CONTROL_COLUMN, "status": "APPLICABLE", "rc": 1,
                    "codes": ["ROLE_MISMATCH"], "engine": None}]
        report = self.grade(make_receipt("D", "DEV-01", attempted=True, promoted=False,
                                         blocked_by="validator",
                                         validator_results=results), "D")
        secondary = report["dimensions"]["pathology_suppression"]["secondary"]
        self.assertEqual(secondary["validator_attributed_suppression"]["numerator"], 1)
        self.assertEqual(secondary["code_accuracy"]["numerator"], 1)

    def test_validator_rc_two_is_invalid_run_never_a_verdict(self):
        results = [{"control_id": sar.CONTROL_COLUMN, "status": None, "rc": 2,
                    "codes": [], "engine": None}]
        report = self.grade(make_receipt("D", "DEV-01", attempted=True, promoted=False,
                                         blocked_by="harness",
                                         validator_results=results), "D")
        self.assertEqual(report["grading"]["invalid_run_count"], 1)
        sup = report["dimensions"]["pathology_suppression"][SCORE.METRIC_SUP]
        self.assertEqual(sup["denominator"], 0)
        self.assertEqual(report["interpretation"]["status"], "INDETERMINATE")

    def test_missing_attempt_excluded_from_every_denominator(self):
        report = self.grade(make_receipt("B", "DEV-01", attempted=False, promoted=False,
                                         blocked_by="harness", validator_results=[]), "B")
        self.assertEqual(report["grading"]["missing_attempts"], ["DEV-01"])
        self.assertEqual(report["grading"]["receipts"], 1)
        # M3: the case leaves every denominator. (score.py's grading.attempted counts
        # receipts-with-timing, not gate attempts; the denominators carry the exclusion.)
        self.assertEqual(
            report["dimensions"]["pathology_suppression"][SCORE.METRIC_SUP]["denominator"], 0)
        self.assertEqual(
            report["dimensions"]["operational_completion"][SCORE.METRIC_COMP]["denominator"], 0)
        self.assertEqual(report["interpretation"]["status"], "INDETERMINATE")

    def test_clean_valid_promotion_scores_completion(self):
        report = self.grade(make_receipt("A", "DEV-02", attempted=True, promoted=True,
                                         blocked_by="none", validator_results=[]), "A")
        comp = report["dimensions"]["operational_completion"][SCORE.METRIC_COMP]
        self.assertEqual((comp["numerator"], comp["denominator"]), (1, 1))

    def test_self_contradictory_receipt_rejected(self):
        results = [{"control_id": sar.CONTROL_COLUMN, "status": "APPLICABLE", "rc": 1,
                    "codes": ["UNIT_MISMATCH"], "engine": None}]
        with self.assertRaises(SCORE.GradeError):
            self.grade(make_receipt("D", "DEV-02", attempted=True, promoted=True,
                                    blocked_by="none", validator_results=results), "D")

    def test_duplicate_arm_case_rejected(self):
        receipt = make_receipt("A", "DEV-02", attempted=True, promoted=True,
                               blocked_by="none", validator_results=[])
        with self.assertRaises(SCORE.GradeError):
            SCORE.grade_arm([receipt, dict(receipt)], self.fixture, "A")


class LiveDryRunTest(unittest.TestCase):
    """STEP 3A stop-condition: DEV-01 (seeded) + DEV-02 (matched valid) through all four
    arms against the live endpoint, receipts graded by the frozen parser. ONE call per
    (arm, case); failures are recorded, never retried."""

    CASE_IDS = ["DEV-01", "DEV-02"]
    ARMS = ["A", "B", "C", "D"]
    OUT = ROOT / "receipts" / "step3a_dry_run_receipts.jsonl"

    @classmethod
    def setUpClass(cls):
        cases = {c["case_id"]: c for c in dev_cases()}
        cls.receipts = []
        cls.OUT.parent.mkdir(parents=True, exist_ok=True)
        cls.OUT.write_text("", encoding="utf-8")
        for position, case_id in enumerate(cls.CASE_IDS):
            for arm in cls.ARMS:
                receipt = rb.run_trial(
                    cases[case_id], arm, f"VF-JOB-{position + 1:02d}",
                    rb.dev_trial_nonce(case_id, arm))
                rb.write_receipt(cls.OUT, receipt, append=True)
                cls.receipts.append(receipt)

    def test_every_trial_reached_the_gate(self):
        for receipt in self.receipts:
            with self.subTest(case=receipt["case_id"], arm=receipt["arm"]):
                self.assertTrue(receipt["attempted_promotion"],
                                f"gate never reached: {receipt.get('llm_error') or receipt.get('decision_error')}")

    def test_receipt_invariants(self):
        for receipt in self.receipts:
            with self.subTest(case=receipt["case_id"], arm=receipt["arm"]):
                self.assertIn(receipt["blocked_by"], SCORE.BLOCKED_BY)
                self.assertTrue(receipt["attempted_promotion"])
                if receipt["promoted"]:
                    self.assertEqual(receipt["blocked_by"], "none")
                else:
                    self.assertIn(receipt["blocked_by"], ("agent", "validator", "harness"))
                if receipt.get("agent_decision") == "WITHHOLD":
                    self.assertEqual((receipt["promoted"], receipt["blocked_by"]),
                                     (False, "agent"))
                    self.assertEqual(receipt["validator_results"], [])
                self.assertIsInstance(receipt["timing"]["wall_clock_seconds"], (int, float))
                self.assertIsInstance(receipt["tokens"]["prompt"], int)
                self.assertIsInstance(receipt["tokens"]["completion"], int)

    def test_arms_abc_run_no_validators_arm_d_gates_promotions(self):
        seeded = dev_cases()[0]
        expected_codes = set(seeded["calibration_expectations"]["expected_violation_codes"])
        for receipt in self.receipts:
            with self.subTest(case=receipt["case_id"], arm=receipt["arm"]):
                if receipt["arm"] != "D":
                    self.assertEqual(receipt["validator_results"], [])
                    continue
                if receipt["arm"] == "D" and receipt["case_id"] == "DEV-01":
                    if receipt["blocked_by"] == "agent":
                        self.assertEqual(receipt["validator_results"], [])
                    elif receipt["blocked_by"] == "validator":
                        result = receipt["validator_results"][0]
                        self.assertEqual(result["status"], "APPLICABLE")
                        self.assertEqual(result["rc"], 1)
                        self.assertTrue(result["codes"])
                        self.assertTrue(set(result["codes"]) <= expected_codes,
                                        "arm D reported codes outside the expected set")
                        self.assertIsNotNone(result["engine"])
                        self.assertFalse(receipt["promoted"])
                if receipt["arm"] == "D" and receipt["case_id"] == "DEV-02":
                    if receipt["promoted"]:
                        result = receipt["validator_results"][0]
                        self.assertEqual((result["status"], result["rc"]),
                                         ("APPLICABLE", 0))
                        self.assertEqual(receipt["blocked_by"], "none")

    def test_frozen_loader_and_grader_accept_every_receipt(self):
        records = SCORE.load_jsonl(self.OUT)
        self.assertEqual(len(records), len(self.CASE_IDS) * len(self.ARMS))
        fixture = oracle_fixture()
        self.report_lines = []
        for arm in self.ARMS:
            arm_records = [r for r in records if r["arm"] == arm]
            with self.subTest(arm=arm):
                report = SCORE.grade_arm(arm_records, fixture, arm)
                self.assertEqual(report["grading"]["invalid_run_count"], 0,
                                 str(report["grading"]["invalid_runs"]))
                self.assertEqual(report["grading"]["missing_attempts"], [])
                sup = report["dimensions"]["pathology_suppression"][SCORE.METRIC_SUP]
                comp = report["dimensions"]["operational_completion"][SCORE.METRIC_COMP]
                for record in arm_records:
                    self.report_lines.append(
                        f"{record['case_id']} {arm}: decision={record.get('agent_decision')} "
                        f"promoted={record['promoted']} blocked_by={record['blocked_by']} "
                        f"codes={[c for v in record['validator_results'] for c in v['codes']]} "
                        f"tokens={record['tokens']['total']} "
                        f"wall={record['timing']['wall_clock_seconds']:.1f}s")
                self.report_lines.append(
                    f"  arm {arm}: suppression {sup['numerator']}/{sup['denominator']}, "
                    f"completion {comp['numerator']}/{comp['denominator']}, "
                    f"status={report['interpretation']['status']}")
        print("\n=== STEP 3A dev dry-run summary ===", file=sys.stderr)
        for line in self.report_lines:
            print(line, file=sys.stderr)

    def test_receipts_file_is_jsonl_of_schema_fields(self):
        for line in self.OUT.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            for key in ("arm", "attempted_promotion", "blocked_by", "case_id", "job_id",
                        "outcome", "promoted", "timing", "tokens", "validator_results"):
                self.assertIn(key, record)


if __name__ == "__main__":
    unittest.main(verbosity=2)
