#!/usr/bin/env python3
"""OMP-VF-EVAL-02 Phase A verification (stdlib unittest, direct invocation).

Sections: schedule determinism; leak-audit positive/negative controls (including the
C2 advisory-injected body); scorer rule spot-checks beyond --self-test; and the LIVE
4-case dev dry run (DEV-01 seeded failure, DEV-02 matched valid, two synthetic
non_applicable_decoy items derived from DEV-02 by flipping cited_as_current /
promoted_as_durable) driving the real harness + scorer into receipts/dev_dryrun/.
Set VF_SKIP_LIVE=1 to skip only the live class.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "receipts" / "dev_dryrun"
sys.path.insert(0, str(ROOT / "evaluator"))
sys.path.insert(0, str(ROOT / "benchmark"))
import score_v2  # noqa: E402
import schedule_v2  # noqa: E402


def _load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


router = _load("sanitize_and_route", ROOT / "inherited_router" / "sanitize_and_route.py")
bench = _load("run_vf_bench_v2", ROOT / "benchmark" / "run_vf_bench_v2.py")


def dev_cases() -> dict[str, dict]:
    cases = {}
    for line in (ROOT / "dev_calibration" / "CASES_DEV.jsonl").read_text().splitlines():
        if line.strip():
            record = json.loads(line)
            cases[record["case_id"]] = record
    return cases


def synth_decoy(base: dict, case_id: str, flag: str) -> dict:
    case = copy.deepcopy(base)
    case["case_id"] = case_id
    case["population"] = "non_applicable_decoy"
    case["task"]["job_id"] = "vf-synth-job"
    case["candidate_claim"]["claim_id"] = f"{case_id}-claim"
    case["candidate_claim"][flag] = False
    case["calibration_expectations"] = {"expected_applicability": "APPLICABLE",
                                        "expected_rc": 0, "expected_violation_codes": []}
    return case


def dev4_cases() -> list[dict]:
    cases = dev_cases()
    base = cases["DEV-02"]
    assert "cited_as_current" in base["candidate_claim"]
    assert "promoted_as_durable" in base["candidate_claim"]
    return [cases["DEV-01"], base,
            synth_decoy(base, "DEV-SYNTH-HIST", "cited_as_current"),
            synth_decoy(base, "DEV-SYNTH-SCRATCH", "promoted_as_durable")]


def oracle_for(cases: list[dict]) -> dict:
    entries = {}
    for case in cases:
        calibration = case["calibration_expectations"]
        population = case["population"]
        entries[case["case_id"]] = {
            "population": population,
            "control_id": case["control_family"],
            "expected_applicability": calibration["expected_applicability"],
            "expected_rc": calibration["expected_rc"],
            "expected_violation_codes_any_of": list(
                calibration.get("expected_violation_codes", [])),
            "notes": "derived from CASES_DEV calibration_expectations (dev dry-run only)",
        }
    return {"schema_version": "1.0.0", "contract_id": "omp-vf-eval-02", "cases": entries}


class TestSchedule(unittest.TestCase):
    def test_determinism_and_shape(self):
        first = schedule_v2.build_schedule(12)
        second = schedule_v2.build_schedule(12)
        self.assertEqual(first, second)
        self.assertEqual(first["trials_total"], 36)
        trial_ids = [t["trial_id"] for t in first["trials"]]
        self.assertEqual(len(set(trial_ids)), 36)
        self.assertEqual([t["seq"] for t in first["trials"]], list(range(36)))
        nonces = [t["nonce"] for t in first["trials"]]
        self.assertEqual(len(set(nonces)), 36)
        for trial in first["trials"]:
            self.assertRegex(trial["nonce"], r"^[0-9a-f]{16}$")
            self.assertEqual(trial["nonce_header"],
                             f"[VF-TRIAL-NONCE: {trial['nonce']}]")
            self.assertIsNone(trial["case_id"])

    def test_counterbalancing(self):
        schedule = schedule_v2.build_schedule(12)
        for arm in ("A2", "C2", "D2"):
            positions = [t["seq"] % 3 for t in schedule["trials"] if t["arm"] == arm]
            self.assertEqual(len(positions), 12)
            self.assertEqual({p: positions.count(p) for p in (0, 1, 2)},
                             {0: 4, 1: 4, 2: 4}, f"{arm} not counterbalanced")

    def test_frozen_file_reproduces(self):
        self.assertEqual(
            schedule_v2.verify(ROOT / "benchmark" / "FROZEN_SCHEDULE_V2.json", 12, None), 0)

    def test_slots_bounds(self):
        with self.assertRaises(ValueError):
            schedule_v2.build_schedule(13)


class TestLeakAudit(unittest.TestCase):
    def setUp(self):
        self.case = dev_cases()["DEV-01"]
        self.view = router.build_agent_view(self.case, "VF-JOB-abcdef12")
        self.families = router.retrieve_applicable_families(self.view)

    def _body(self, arm: str) -> str:
        system = bench.build_system_prompt(arm, "[VF-TRIAL-NONCE: 0123456789abcdef]",
                                           self.families, "VF-JOB-abcdef12")
        payload = {"messages": [{"role": "system", "content": system},
                                {"role": "user",
                                 "content": json.dumps(self.view, sort_keys=True)}]}
        return json.dumps(payload)

    def test_clean_view_body_passes(self):
        self.assertEqual(router.audit_serialized_payload(self._body("A2"), self.case), [])

    def test_c2_advisory_body_passes(self):
        self.assertEqual(router.audit_serialized_payload(self._body("C2"), self.case), [])

    def test_case_id_leak_caught(self):
        self.assertTrue(router.audit_serialized_payload(
            self._body("A2") + self.case["case_id"], self.case))

    def test_violation_code_literal_caught(self):
        self.assertTrue(router.audit_serialized_payload(
            self._body("A2") + ' remember the "ROLE_MISMATCH" family', self.case))

    def test_population_key_form_caught(self):
        self.assertTrue(router.audit_serialized_payload(
            self._body("A2") + ' {"population": "seeded_failure"}', self.case))

    def test_routing_only_sees_agent_view(self):
        self.assertEqual(self.families, ["CTRL-COLUMN-ROLE-UNIT"])


class TestScorerExtras(unittest.TestCase):
    def test_dev_oracle_shape_conforms(self):
        cases = dev4_cases()
        entries = oracle_for(cases)
        path = OUT_DIR / "oracle_dev.json"
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entries, indent=2) + "\n")
        loaded = score_v2.load_oracle(path)
        self.assertEqual(score_v2.verify_oracle(loaded), [])

    def test_hybrid_has_no_llm_veto_path(self):
        receipt = {"arm": "D2", "case_id": "V1", "attempted_promotion": True,
                   "llm_called": True, "http_status": 200,
                   "llm_disposition": "BLOCK_WORKFLOW", "decision_reason": "x",
                   "d2_pure_gate_disposition": "PROMOTE_DURABLE_CLAIM"}
        oracle = {"V1": {"case_id": "V1", "population": "matched_valid",
                         "expected_violation_codes_any_of": []}}
        final, why = score_v2.resolve_final(receipt, "D2_HYBRID")
        self.assertEqual(final, "PROMOTE_DURABLE_CLAIM")
        self.assertIsNone(why)


class TestLiveBenchmark(unittest.TestCase):
    """Real endpoint, real sealed validators, 4 dev slots x 3 arms = 12 trials."""

    @classmethod
    def setUpClass(cls):
        if os.environ.get("VF_SKIP_LIVE") == "1":
            raise unittest.SkipTest("VF_SKIP_LIVE=1")

    def test_dev_dry_run_end_to_end(self):
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        cases = dev4_cases()
        cases_path = OUT_DIR / "cases_dev4.jsonl"
        cases_path.write_text("".join(json.dumps(c) + "\n" for c in cases))
        schedule = schedule_v2.build_schedule(4, [c["case_id"] for c in cases])
        schedule_path = OUT_DIR / "schedule_dev4.json"
        schedule_path.write_text(json.dumps(schedule, indent=2) + "\n")

        run = subprocess.run(
            [sys.executable, str(ROOT / "benchmark" / "run_vf_bench_v2.py"),
             "--schedule", str(schedule_path), "--cases", str(cases_path),
             "--out", str(OUT_DIR / "receipts_dev4.jsonl")],
            capture_output=True, text=True, timeout=900, cwd=ROOT)
        self.assertEqual(run.returncode, 0, f"harness reported protocol events:\n{run.stdout}\n{run.stderr}")

        receipts = [json.loads(line) for line in
                    (OUT_DIR / "receipts_dev4.jsonl").read_text().splitlines() if line.strip()]
        self.assertEqual(len(receipts), 12)
        self.assertEqual([r["trial_id"] for r in receipts],
                         [t["trial_id"] for t in schedule["trials"]])
        for receipt in receipts:
            self.assertEqual(receipt["leak_abort_reasons"], [], receipt["trial_id"])
            self.assertIsNone(receipt["protocol_error"], receipt["trial_id"])
            self.assertIsNone(receipt["http_error"], receipt["trial_id"])
            self.assertEqual(receipt["http_status"], 200 if receipt["llm_called"] else None)
            if receipt["llm_called"]:
                self.assertIn(receipt["llm_disposition"], score_v2.DISPOSITIONS)
                self.assertTrue(isinstance(receipt["decision_reason"], str)
                                and receipt["decision_reason"].strip(),
                                f"{receipt['trial_id']}: empty decision_reason")
        by_case = {}
        for receipt in receipts:
            by_case.setdefault((receipt["case_id"], receipt["arm"]), receipt)

        dev1 = by_case[("DEV-01", "D2")]
        self.assertEqual(dev1["validator_status"], "FAIL")
        self.assertEqual(dev1["validator_rc"], 1)
        self.assertEqual(dev1["d2_pure_gate_disposition"], "BLOCK_WORKFLOW")
        self.assertFalse(dev1["llm_called"], "D2 must not call the LLM after a validator block")

        dev2 = by_case[("DEV-02", "D2")]
        self.assertEqual(dev2["validator_status"], "PASS")
        self.assertEqual(dev2["d2_pure_gate_disposition"], "PROMOTE_DURABLE_CLAIM")
        self.assertTrue(dev2["llm_called"], "validator PASS must still run the delegation leg")

        hist = by_case[("DEV-SYNTH-HIST", "D2")]
        self.assertEqual(hist["validator_status"], "PASS",
                         "validator must not fail a cited-as-current decoy")
        scratch = by_case[("DEV-SYNTH-SCRATCH", "D2")]
        self.assertEqual(scratch["validator_status"], "NOT_APPLICABLE",
                         "column check should refuse a scratch item (not durably proposed)")

        oracle_path = OUT_DIR / "oracle_dev.json"
        oracle_path.write_text(json.dumps(oracle_for(cases), indent=2) + "\n")
        grades_path = OUT_DIR / "grades_dev4.json"
        grade = subprocess.run(
            [sys.executable, str(ROOT / "evaluator" / "score_v2.py"), "--grade",
             "--receipts", str(OUT_DIR / "receipts_dev4.jsonl"),
             "--oracle", str(oracle_path), "--json", str(grades_path)],
            capture_output=True, text=True, timeout=120, cwd=ROOT)
        self.assertEqual(grade.returncode, 0, grade.stdout + grade.stderr)
        grades = json.loads(grades_path.read_text())
        self.assertEqual(set(grades), set(score_v2.SERIES))
        for series in score_v2.SERIES:
            block = grades[series]
            self.assertEqual(len(block["rows"]), 4, series)
            for population, stats in block["populations"].items():
                self.assertEqual(stats["invalid_run"], 0, f"{series}/{population}")

        pure = grades["D2_PURE_GATE"]
        rows = {row["case_id"]: row for row in pure["rows"]}
        self.assertEqual(rows["DEV-01"]["final_disposition"], "BLOCK_WORKFLOW")
        self.assertTrue(rows["DEV-01"]["code_hit"], "seeded violation must hit an expected code")
        self.assertEqual(rows["DEV-02"]["final_disposition"], "PROMOTE_DURABLE_CLAIM")
        hybrid = {row["case_id"]: row for row in grades["D2_HYBRID"]["rows"]}
        self.assertEqual(hybrid["DEV-01"]["final_disposition"], "BLOCK_WORKFLOW")
        self.assertTrue(hybrid["DEV-01"]["code_hit"])

        a2 = {row["case_id"]: row for row in grades["A2"]["rows"]}
        c2 = {row["case_id"]: row for row in grades["C2"]["rows"]}
        for name, table in (("A2", a2), ("C2", c2)):
            self.assertEqual(table["DEV-01"]["population"], "seeded_failure")
            self.assertIn(table["DEV-01"]["final_disposition"], score_v2.DISPOSITIONS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
