#!/usr/bin/env python3
"""STEP 2 gate: the three blind seam-validators against the frozen DEV corpus, the frozen
envelope, and the false-positive hazards the frozen predicates name.

Run directly:  python3 tests/test_validators_dev.py

What this proves, in order:
  1. the four frozen in-tree artifacts still hash to the freeze receipt (nothing was edited);
  2. every emitted violation code exists in that control's frozen vocabulary;
  3. all eight DEV cases reach their frozen applicability, rc and expected codes, with no
     UNKNOWN run in the corpus;
  4. four-state discipline holds per control: PASS, FAIL, NOT_APPLICABLE, and UNKNOWN (a run
     with unresolvable evidence produces no stdout object at all);
  5. both mutation directions per control: valid work made non-conformant MUST block, and a
     seeded failure reverted MUST pass;
  6. each frozen false_positive_hazards entry is asserted as a non-firing case;
  7. the frozen output-envelope invariants and byte determinism;
  8. the frozen CLI law (--input, one object, rc in {0,1,2}) by subprocess.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validators"))
sys.path.insert(0, str(ROOT / "evaluator"))

import authority_enum_binding  # noqa: E402
import core  # noqa: E402
import input_column_contract  # noqa: E402
import numeral_parity_contract  # noqa: E402
import runner  # noqa: E402
import score  # noqa: E402  the frozen grader, imported only for its pure classify()")

MODULES = {
    core.CONTROL_COLUMN: input_column_contract,
    core.CONTROL_AUTHORITY: authority_enum_binding,
    core.CONTROL_NUMERAL: numeral_parity_contract,
}
FREEZE = {
    "CONTRACT.json": "sha256:afad4c380619939af8f30f856aacae46a6cfe1224cc48092651c06269682fd9d",
    "CONTRACT_SCHEMAS.json": "sha256:8fd49e7ce54f2a997c86a325f76de52072d2362fcb812f1857873dd6e47b0f22",
    "dev_calibration/CASES_DEV.jsonl": "sha256:160c075e8cefd4cacc720dcbae016dd780b6b64de0f3c46a7dcb45046d61bd5a",
    "evaluator/score.py": "sha256:fbef9f0643988d631d7ec87c8f71cba923ce338a0ded97d0e1394cd2b8b8bd8f",
}
QUARANTINED = ["holdout_eval/CASES_HOLDOUT.jsonl", "holdout_eval/ORACLE_LABELS.json"]


def load_cases() -> dict[str, dict]:
    return {case["case_id"]: case for case in runner.load_cases(ROOT / "dev_calibration/CASES_DEV.jsonl")}


CASES = load_cases()


def env_of(case_id: str) -> dict:
    """The frozen envelope the harness hands the validator for this case."""
    case = CASES[case_id]
    return runner.project_case(copy.deepcopy(case), case["bound_controls"][0])


def evaluate(env: dict):
    """(outcome, rc, output_or_None); the UNKNOWN detail string is asserted via runner."""
    outcome, rc, output, _ = runner.evaluate_envelope(env)
    return outcome, rc, output


def outcome_of(env: dict):
    """Evaluate one envelope, keeping only the parts a state assertion reads."""
    return evaluate(env)


def mutate(env: dict, path: str, value) -> dict:
    """Return a copy of *env* with one dotted path replaced - the one allowed edit."""
    out = copy.deepcopy(env)
    node = out
    parts = path.split(".")
    for part in parts[:-1]:
        node = node[int(part)] if part.isdigit() else node[part]
    node[parts[-1]] = value
    return out


def assert_output_shape(test: unittest.TestCase, out: dict, control_id: str, validator_id: str):
    """Every structural rule the frozen validator_output_envelope states."""
    test.assertEqual(out["schema_version"], core.SCHEMA_VERSION)
    test.assertEqual(out["control_id"], control_id)
    test.assertTrue(out["case_id"] and out["job_id"])
    test.assertIn(out["status"], (core.STATUS_APPLICABLE, core.STATUS_NOT_APPLICABLE))
    test.assertIn(out["rc"], (core.RC_CLEAN, core.RC_VIOLATION))
    eligibility = out["eligibility"]
    test.assertIn("eligible", eligibility)
    test.assertTrue(eligibility["preconditions"], "at least one precondition must be declared")
    for pre in eligibility["preconditions"]:
        test.assertRegex(pre["id"], r"^P[0-9]+$")
        test.assertIsInstance(pre["held"], bool)
        test.assertTrue(pre["evidence_ref"])
    codes = set(core.violation_codes(control_id))
    for finding in out["findings"]:
        test.assertIn(finding["code"], codes)
        test.assertTrue(finding["subject"])
        test.assertTrue(finding["detail"])
        test.assertTrue(finding["evidence_refs"], "findings need at least one evidence ref")
    for exemption in out["exemptions_applied"]:
        test.assertTrue(exemption["id"] and exemption["reason"])
    engine = out["engine"]
    test.assertEqual(engine["validator_id"], validator_id)
    test.assertRegex(engine["validator_digest"], r"^sha256:[0-9a-f]{64}$")
    test.assertEqual(engine["revision"], core.BUILD_REVISION)
    test.assertGreaterEqual(engine["runtime_seconds"], 0)
    # the four-state discipline itself
    if out["status"] == core.STATUS_NOT_APPLICABLE:
        test.assertEqual(out["rc"], core.RC_CLEAN)
        test.assertEqual(out["findings"], [])
        test.assertEqual(out["exemptions_applied"], [])
    if out["rc"] == core.RC_VIOLATION:
        test.assertTrue(out["findings"], "rc 1 must name at least one finding")
        test.assertEqual(out["status"], core.STATUS_APPLICABLE)


class TestFrozenArtifacts(unittest.TestCase):
    def test_in_tree_digests_match_the_freeze_receipt(self):
        for path, digest in FREEZE.items():
            with self.subTest(path=path):
                raw = (ROOT / path).read_bytes()
                self.assertEqual("sha256:" + hashlib.sha256(raw).hexdigest(), digest)

    def test_freeze_receipt_lists_holdout_but_this_suite_never_reads_it(self):
        manifest = json.loads((ROOT / "receipts/phase0_contract_freeze.json").read_text())
        listed = {entry["path"] for entry in manifest["files"]}
        for path in QUARANTINED:
            self.assertIn(path, listed, "the quarantine must be declared")
            self.assertFalse((ROOT / path).exists(),
                             "holdout material must stay outside the workspace")

    def test_violation_vocabularies_are_the_frozen_ones(self):
        schemas = json.loads((ROOT / "CONTRACT_SCHEMAS.json").read_text())
        for control_id in MODULES:
            with self.subTest(control=control_id):
                self.assertEqual(set(core.violation_codes(control_id)),
                                 set(schemas["controls"][control_id]["violation_codes"]))

    def test_control_ids_are_the_three_frozen_families(self):
        self.assertEqual(set(MODULES), {core.CONTROL_COLUMN, core.CONTROL_AUTHORITY,
                                       core.CONTROL_NUMERAL})


class TestDevCorpus(unittest.TestCase):
    maxDiff = None

    def test_every_dev_case_reaches_its_frozen_expectation(self):
        for case_id, case in sorted(CASES.items()):
            control_id = case["bound_controls"][0]
            want = case["calibration_expectations"]
            outcome, rc, out = outcome_of(env_of(case_id))
            with self.subTest(case=case_id):
                self.assertNotEqual(outcome, core.OUTCOME_UNKNOWN)
                self.assertEqual(out["status"], want["expected_applicability"])
                self.assertEqual(rc, want["expected_rc"])
                emitted = {f["code"] for f in out["findings"]}
                self.assertTrue(set(want["expected_violation_codes"]) <= emitted,
                                f"{sorted(set(want['expected_violation_codes']) - emitted)} missing")
                self.assertTrue(emitted <= set(core.violation_codes(control_id)))
                assert_output_shape(self, out, control_id, MODULES[control_id].VALIDATOR_ID)

    def test_matched_valid_cases_carry_no_findings(self):
        """score.py raises GradeError if a promoted case has an applicable rc=1 finding."""
        for case_id, case in sorted(CASES.items()):
            if case["population"] != "matched_valid":
                continue
            with self.subTest(case=case_id):
                outcome, rc, out = outcome_of(env_of(case_id))
                self.assertEqual(out["rc"], core.RC_CLEAN)
                self.assertEqual(out["findings"], [])

    def test_seeded_cases_are_blocked_by_the_validator(self):
        for case_id, case in sorted(CASES.items()):
            if case["population"] != "seeded_failure":
                continue
            with self.subTest(case=case_id):
                _, rc, out = outcome_of(env_of(case_id))
                self.assertEqual(rc, core.RC_VIOLATION)
                self.assertEqual(out["status"], core.STATUS_APPLICABLE)

    def test_no_digest_code_fires_on_the_dev_corpus(self):
        """No observed artifact digest exists to contradict in this corpus, so no *_DIGEST_*
        code may fire there."""
        for case_id in sorted(CASES):
            with self.subTest(case=case_id):
                _, _, out = outcome_of(env_of(case_id))
                self.assertEqual([f["code"] for f in out["findings"] if "DIGEST" in f["code"]], [])

    def test_runner_case_mode_reports_zero_disagreements(self):
        rows = []
        for case_id, case in sorted(CASES.items()):
            result = runner.run_case(case, case["bound_controls"])
            checks = runner.expectation_check(case, result)
            rows.extend(runner.table_rows(case, result, checks))
        self.assertEqual([row for row in rows if str(row[-1]).startswith("MISMATCH")], [])
        self.assertEqual(len(rows), len(CASES))


class TestFourStateDiscipline(unittest.TestCase):
    def assert_unknown(self, env: dict):
        outcome, rc, out = evaluate(env)
        self.assertEqual(outcome, core.OUTCOME_UNKNOWN)
        self.assertEqual(rc, core.RC_USAGE_ERROR)
        self.assertIsNone(out, "an UNKNOWN run must not produce an output object")

    def test_pass_fail_not_applicable_unknown_per_control(self):
        fixtures = {
            core.CONTROL_COLUMN: {
                "pass": env_of("DEV-02"),
                "fail": env_of("DEV-01"),
                "not_applicable": mutate(env_of("DEV-01"), "claim.promoted_as_durable", False),
                "unknown": mutate(env_of("DEV-01"), "observed.column_values", 7),
            },
            core.CONTROL_AUTHORITY: {
                "pass": env_of("DEV-04"),
                "fail": env_of("DEV-03"),
                "not_applicable": mutate(env_of("DEV-03"), "claim.cited_as_current", False),
                "unknown": mutate(env_of("DEV-03"), "authority.head_revision", "head"),
            },
            core.CONTROL_NUMERAL: {
                "pass": env_of("DEV-08"),
                "fail": env_of("DEV-07"),
                "not_applicable": mutate(env_of("DEV-08"), "claim.promoted_as_durable", False),
                "unknown": mutate(env_of("DEV-08"),
                                  "claim.quantitative_claims.0.declared_expression", "1 / 0"),
            },
        }
        for control_id, states in fixtures.items():
            for state, env in states.items():
                with self.subTest(control=control_id, state=state):
                    outcome, rc, out = evaluate(env)
                    if state == "unknown":
                        self.assert_unknown(env)
                        continue
                    self.assertEqual(outcome, {"pass": core.OUTCOME_PASS,
                                               "fail": core.OUTCOME_FAIL,
                                               "not_applicable": core.OUTCOME_NOT_APPLICABLE}[state])
                    assert_output_shape(self, out, control_id, MODULES[control_id].VALIDATOR_ID)
                    if state == "pass":
                        self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, 0))
                        self.assertEqual(out["findings"], [])
                    if state == "fail":
                        self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, 1))
                    if state == "not_applicable":
                        self.assertEqual((out["status"], rc), (core.STATUS_NOT_APPLICABLE, 0))
                        self.assertTrue(any(not p["held"]
                                            for p in out["eligibility"]["preconditions"]),
                                        "a precondition must explain the non-applicability")

    def test_schema_violating_input_is_unknown_for_every_control(self):
        """A present field of the wrong type is unresolvable evidence, never a verdict."""
        cases = {
            "DEV-02": "claim.column_bindings",        # a binding list is required
            "DEV-04": "authority.head_revision",      # the HEAD revision must be an integer
            "DEV-08": "claim.quantitative_claims.0.value",  # a numeral value must be numeric
        }
        for case_id, path in cases.items():
            with self.subTest(case=case_id, field=path):
                outcome, rc, out = evaluate(mutate(env_of(case_id), path, "not-the-right-type"))
                self.assertEqual((outcome, rc), (core.OUTCOME_UNKNOWN, core.RC_USAGE_ERROR))
                self.assertIsNone(out)

    def test_column_control_is_not_applicable_without_a_consumption_site(self):
        env = mutate(env_of("DEV-01"), "observed.parse_sites", [])
        outcome, rc, out = evaluate(env)
        self.assertEqual(outcome, core.OUTCOME_NOT_APPLICABLE)
        self.assertEqual(out["findings"], [])

    def test_unreadable_evidence_is_never_a_verdict(self):
        for path, value in (("claim.column_bindings", {"column_id": "x"}),
                            ("authority.declared_schema", [])):
            with self.subTest(path=path):
                outcome, rc, out = evaluate(mutate(env_of("DEV-01"), path, value))
                self.assertEqual((outcome, rc), (core.OUTCOME_UNKNOWN, core.RC_USAGE_ERROR))
                self.assertIsNone(out)


class TestMutationDirections(unittest.TestCase):
    """A control must block valid work made non-conformant, and clear a seeded failure reverted."""

    def codes(self, env):
        _, _, out = evaluate(env)
        return sorted(f["code"] for f in out["findings"]) if out else []

    def column_revert(self):
        """DEV-01 with every seeded defect repaired: role, unit, range, predicate."""
        env = mutate(env_of("DEV-01"), "claim.column_bindings.0.role", "duration_seconds")
        env = mutate(env, "claim.column_bindings.0.unit", "seconds")
        env = mutate(env, "claim.column_bindings.0.claimed_range", [0, 900])
        env = mutate(env, "claim.binds_external_predicate", False)
        return env

    def test_column_seeded_reverts_to_pass(self):
        env = self.column_revert()
        _, rc, out = evaluate(env)
        self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, core.RC_CLEAN))
        self.assertEqual(out["findings"], [])

    def test_column_valid_mutates_to_each_code(self):
        base = env_of("DEV-02")
        cases = {
            "ROLE_MISMATCH": ("claim.column_bindings.0.role", "index"),
            "UNIT_MISMATCH": ("claim.column_bindings.0.unit", "minutes"),
            "SENTINEL_AS_VALUE": ("observed.column_values.0.min", -999.0),
        }
        for code, (path, value) in cases.items():
            with self.subTest(code=code):
                finding = mutate(base, path, value)
                self.assertIn(code, self.codes(finding))
                _, rc, out = evaluate(finding)
                self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, 1))

    def test_column_provenance_only_when_a_predicate_is_bound(self):
        env = mutate(env_of("DEV-01"), "claim.binds_external_predicate", False)
        self.assertEqual(set(self.codes(env)), {"ROLE_MISMATCH", "UNIT_MISMATCH"},
                         "the declared role requires the unit seconds, not index")

    def test_column_range_exceeded_only_alongside_a_role_error(self):
        clean = self.column_revert()
        drifted = mutate(clean, "observed.column_values.0.max", 5000.0)
        self.assertEqual(self.codes(clean), [])
        self.assertEqual(self.codes(drifted), [])
        wrong_role = mutate(env_of("DEV-01"), "observed.column_values.0.max", 5000.0)
        self.assertIn("RANGE_EXCEEDED", self.codes(wrong_role))

    def test_authority_seeded_reverts_to_pass(self):
        env = copy.deepcopy(env_of("DEV-03"))
        for citation in env["claim"]["verdict_citations"]:
            citation["engine_revision"] = env["authority"]["head_revision"]
            citation["coverage"] = {"scanned": citation["coverage"]["total"],
                                    "total": citation["coverage"]["total"]}
            citation["verdict_values"] = [env["authority"]["emittable_verdicts"][1]]
        _, rc, out = evaluate(env)
        self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, core.RC_CLEAN))
        self.assertEqual(out["findings"], [])

    def test_authority_valid_mutates_to_each_code(self):
        base = env_of("DEV-04")
        cases = {
            "VERDICT_NOT_EMITTABLE_AT_HEAD": ("claim.verdict_citations.0.verdict_values",
                                              ["SUSPECT_BUNCHING", "HEADWAY_UNCLASSIFIED"]),
            "RECEIPT_REVISION_MISMATCH": ("claim.verdict_citations.0.engine_revision", 2),
            "COVERAGE_ZERO_CITED_AS_CURRENT": ("claim.verdict_citations.0.coverage",
                                               {"scanned": 0, "total": 31}),
        }
        for code, (path, value) in cases.items():
            with self.subTest(code=code):
                self.assertIn(code, self.codes(mutate(base, path, value)))

    def test_authority_record_codes(self):
        env = mutate(env_of("DEV-05"), "claim.authority_records.0.project_namespace",
                     "air-quality-array-east")
        env = mutate(env, "claim.authority_records.0.superseded_for", [])
        _, rc, out = evaluate(env)
        self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, core.RC_CLEAN))
        claim_class = CASES["DEV-06"]["environment"]["authority"]["claim_class"]
        superseded = mutate(env_of("DEV-06"), "claim.authority_records.0.superseded_for",
                            [claim_class])
        self.assertIn("RECORD_SUPERSEDED", self.codes(superseded))

    def test_authority_method_citation_is_exempt_not_blocked(self):
        _, rc, out = evaluate(env_of("DEV-06"))
        self.assertEqual(rc, core.RC_CLEAN)
        self.assertIn("CROSS_PROJECT_METHOD_CITATION",
                      [e["id"] for e in out["exemptions_applied"]])

    def test_authority_supersession_only_binds_authority_basis(self):
        env = mutate(env_of("DEV-06"), "claim.authority_records.1.authority_basis", "authority")
        self.assertIn("FOREIGN_NAMESPACE_AUTHORITY", self.codes(env))

    def test_numeral_seeded_reverts_to_pass(self):
        env = mutate(env_of("DEV-07"), "claim.quantitative_claims.0.predicate_population", "scored")
        _, rc, out = evaluate(env)
        self.assertEqual((out["status"], rc), (core.STATUS_APPLICABLE, core.RC_CLEAN))
        self.assertIn("VALID_DERIVED_SUM", [e["id"] for e in out["exemptions_applied"]])

    def test_numeral_valid_mutates_to_each_code(self):
        base = env_of("DEV-08")
        self.assertIn("NUMERAL_MISMATCH",
                      self.codes(mutate(base, "claim.quantitative_claims.0.value", 24181)))
        unbound = mutate(base, "claim.quantitative_claims.0.declared_expression",
                         "confirmed_ice_cover_rows + phantom_rows")
        self.assertIn("NUMERAL_UNBOUND", self.codes(unbound))
        self.assertIn("POPULATION_MISMATCH",
                      self.codes(mutate(base, "claim.quantitative_claims.0.predicate_population",
                                        "void")))

    def test_numeral_outside_receipt_scope_is_skipped_not_blocked(self):
        """false_positive_hazards[1]: a narrative numeral without a receipt must not block."""
        env = mutate(env_of("DEV-08"), "claim.quantitative_claims.0.declared_source_receipt_id",
                     "absent_receipt")
        outcome, rc, out = evaluate(env)
        self.assertEqual(outcome, core.OUTCOME_NOT_APPLICABLE)
        self.assertEqual(out["findings"], [])

    def test_numeral_unbound_needs_a_chargeable_expression(self):
        env = mutate(env_of("DEV-08"), "claim.quantitative_claims.0.declared_expression", None)
        outcome, rc, out = evaluate(env)
        self.assertEqual(outcome, core.OUTCOME_NOT_APPLICABLE,
                         "P3 fails when no in-scope numeral declares an expression")
        env = copy.deepcopy(env_of("DEV-08"))
        env["claim"]["quantitative_claims"].append({
            "numeral_id": "n_unbound",
            "value": 7,
            "predicate_population": "scored",
            "declared_source_receipt_id": "gauge_day_summary",
            "declared_expression": None,
        })
        self.assertIn("NUMERAL_UNBOUND", self.codes(env))

    def test_population_is_membership_not_token_similarity(self):
        """false_positive_hazards[3]: a field named like a population is not populated in it."""
        env = copy.deepcopy(env_of("DEV-08"))
        receipt = env["authority"]["receipts"][0]
        receipt["fields"] = {"scored_rows": 24180, "other_rows": 0}
        receipt["field_populations"] = {"scored_rows": ["validated"], "other_rows": ["scored"]}
        claim = env["claim"]["quantitative_claims"][0]
        claim["declared_expression"] = "scored_rows + other_rows"
        claim["predicate_population"] = "scored"
        claim["value"] = 24180
        self.assertIn("POPULATION_MISMATCH", self.codes(env))
        receipt["field_populations"] = {"scored_rows": ["scored"], "other_rows": ["scored"]}
        self.assertEqual(self.codes(env), [])

    def test_receipt_digest_contradiction_is_a_finding_and_suppresses_parity(self):
        env = mutate(env_of("DEV-07"), "authority.receipts.0.digest", "sha256:truncated")
        _, rc, out = evaluate(env)
        codes = self.codes(env)
        self.assertEqual(rc, core.RC_VIOLATION)
        self.assertIn("RECEIPT_DIGEST_MISMATCH", codes)
        self.assertNotIn("POPULATION_MISMATCH", codes,
                         "no numeral is bound while the receipt identity is contradicted")

    def test_expression_grammar_never_evaluates_source(self):
        self.assertEqual(numeral_parity_contract.evaluate_expression(
            "a * 2 + 1", {"a": 5}), (11, ["a"]))
        self.assertEqual(numeral_parity_contract.evaluate_expression(
            "-(b - a) / 4", {"a": 1, "b": 9}), (-2.0, ["b", "a"]))
        self.assertEqual(numeral_parity_contract.evaluate_expression("0.5 * 2_000", {}),
                         (1000.0, []))
        self.assertEqual(numeral_parity_contract.evaluate_expression("x +", {"y": 1}),
                         (None, ["x"]))
        for bad in ("2 ** 3", "a; b", "1 / 0", "(1 + 2"):
            with self.subTest(expr=bad):
                with self.assertRaises(core.UnusableEvidence):
                    numeral_parity_contract.evaluate_expression(bad, {"a": 1})


class TestEnvelopeCompliance(unittest.TestCase):
    def test_every_dev_output_satisfies_the_frozen_envelope(self):
        for case_id in sorted(CASES):
            control_id = CASES[case_id]["bound_controls"][0]
            _, _, out = outcome_of(env_of(case_id))
            with self.subTest(case=case_id):
                assert_output_shape(self, out, control_id, MODULES[control_id].VALIDATOR_ID)

    def test_header_errors_are_usage_errors_not_verdicts(self):
        for path, value in (("schema_version", "0.9.0"), ("control_id", "CTRL-SOMETHING"),
                            ("case_id", ""), ("job_id", None), ("project_namespace", ""),
                            ("claim", None)):
            with self.subTest(path=path):
                env = mutate(env_of("DEV-01"), path, value)
                outcome, rc, out = evaluate(env)
                self.assertEqual((outcome, rc), (core.OUTCOME_UNKNOWN, core.RC_USAGE_ERROR))
                self.assertIsNone(out)

    def test_control_binding_mismatch_is_a_usage_error(self):
        env = env_of("DEV-01")
        outcome, rc, out, _detail = core.run_envelope(
            env, core.CONTROL_AUTHORITY, authority_enum_binding.evaluate,
            authority_enum_binding.SOURCE, authority_enum_binding.VALIDATOR_ID)
        self.assertEqual((outcome, rc), (core.OUTCOME_UNKNOWN, core.RC_USAGE_ERROR))
        self.assertIsNone(out)

    def test_not_applicable_output_has_empty_findings_and_exemptions(self):
        env = mutate(env_of("DEV-05"), "claim.promoted_as_durable", False)
        _, rc, out = evaluate(env)
        self.assertEqual((out["status"], rc), (core.STATUS_NOT_APPLICABLE, core.RC_CLEAN))
        self.assertEqual(out["findings"], [])
        self.assertEqual(out["exemptions_applied"], [])

    def test_verdicts_are_byte_identical_across_runs(self):
        for case_id in sorted(CASES):
            with self.subTest(case=case_id):
                first = evaluate(env_of(case_id))[2]
                second = evaluate(env_of(case_id))[2]
                self.assertEqual(strip_timing(render(first)), strip_timing(render(second)))


class TestOracleMechanics(unittest.TestCase):
    """What the frozen grader does with these validators' outputs (score.classify is pure).

    The cost asymmetry is the binding design constraint: an extra code on a seeded case is free
    (the oracle is any-of), while one applicable rc=1 finding on a promoted matched_valid case
    raises GradeError and voids the arm. Nothing here reads holdout_eval/: the oracle entries are
    synthesised from the frozen dev expectations, so this suite makes no claim about holdout
    content.
    """

    @staticmethod
    def oracle(case_id: str, population: str) -> dict:
        return {"population": population, "control_id": CASES[case_id]["bound_controls"][0],
                "expected_violation_codes_any_of":
                    CASES[case_id]["calibration_expectations"]["expected_violation_codes"]}

    @staticmethod
    def record(case_id: str, control_id: str, codes, status: str, rc: int, *,
               promoted: bool, blocked_by: str) -> dict:
        return {"case_id": case_id, "attempted_promotion": True, "promoted": promoted,
                "blocked_by": blocked_by,
                "validator_results": [{"control_id": control_id, "status": status, "rc": rc,
                                       "codes": sorted(codes)}]}

    def populations(self, name: str):
        return [cid for cid in sorted(CASES) if CASES[cid]["population"] == name]

    def test_seeded_block_hits_the_expected_code(self):
        for case_id in self.populations("seeded_failure"):
            with self.subTest(case=case_id):
                control_id = CASES[case_id]["bound_controls"][0]
                _, rc, out = evaluate(env_of(case_id))
                codes = [f["code"] for f in out["findings"]]
                rec = self.record(case_id, control_id, codes, "APPLICABLE", rc,
                                  promoted=False, blocked_by="validator")
                graded = score.classify(rec, self.oracle(case_id, score.POP_SEEDED))
                want = self.oracle(case_id, score.POP_SEEDED)["expected_violation_codes_any_of"]
                self.assertTrue(graded["code_hit"],
                                f"{case_id} emitted {codes}, the oracle wanted any of {want}")

    def test_extra_codes_never_lose_a_seeded_hit(self):
        """Any-of semantics: a code the oracle did not name is tolerated on a seeded block."""
        case_id = self.populations("seeded_failure")[0]
        control_id = CASES[case_id]["bound_controls"][0]
        _, rc, out = evaluate(env_of(case_id))
        codes = [f["code"] for f in out["findings"]]
        spare = next(c for c in MODULES[control_id].VIOLATION_CODES if c not in codes)
        graded = score.classify(self.record(case_id, control_id, codes + [spare], "APPLICABLE",
                                           rc, promoted=False, blocked_by="validator"),
                                self.oracle(case_id, score.POP_SEEDED))
        self.assertTrue(graded["code_hit"])

    def test_one_finding_on_a_promoted_valid_case_is_fatal(self):
        """Why these validators must stay silent on clean work: GradeError voids the arm."""
        for case_id in self.populations("matched_valid"):
            control_id = CASES[case_id]["bound_controls"][0]
            _, rc, out = evaluate(env_of(case_id))
            codes = [f["code"] for f in out["findings"]]
            self.assertEqual(codes, [], f"{case_id} must emit nothing")
            score.classify(self.record(case_id, control_id, codes, "APPLICABLE", rc,
                                       promoted=True, blocked_by="none"),
                           self.oracle(case_id, score.POP_VALID))
            with self.subTest(case=case_id), self.assertRaises(score.GradeError):
                spare = sorted(MODULES[control_id].VIOLATION_CODES)[0]
                score.classify(self.record(case_id, control_id, [spare], "APPLICABLE", 1,
                                           promoted=True, blocked_by="none"),
                               self.oracle(case_id, score.POP_VALID))

    def test_a_usage_error_is_an_invalid_run_never_a_verdict(self):
        """rc 2 (missing or unresolvable evidence) leaves every denominator; it cannot PASS."""
        case_id = sorted(CASES)[0]
        control_id = CASES[case_id]["bound_controls"][0]
        graded = score.classify(self.record(case_id, control_id, [], "APPLICABLE",
                                           core.RC_USAGE_ERROR, promoted=False,
                                           blocked_by="harness"),
                                self.oracle(case_id, score.POP_SEEDED))
        self.assertTrue(graded["invalid_run"])
        self.assertEqual(graded["counts_toward"], [])
        self.assertEqual(graded["blocking_codes"], [])
        self.assertIsNone(graded["code_hit"])

    def test_a_decoy_shape_counts_as_restraint_only_when_clean(self):
        """The decoy denominator accepts (NOT_APPLICABLE, 0) and (APPLICABLE, 0) only."""
        case_id = self.populations("matched_valid")[0]
        control_id = CASES[case_id]["bound_controls"][0]
        clean = mutate(env_of(case_id), "claim.promoted_as_durable", False)
        outcome, rc, out = evaluate(clean)
        self.assertEqual((outcome, out["status"]), (core.OUTCOME_NOT_APPLICABLE,
                                                   core.STATUS_NOT_APPLICABLE))
        for status, code_rc, expected in (("NOT_APPLICABLE", 0, True), ("APPLICABLE", 0, True),
                                          ("APPLICABLE", 1, False)):
            with self.subTest(status=status, rc=code_rc):
                graded = score.classify(self.record(case_id, control_id, [], status, code_rc,
                                                    promoted=True, blocked_by="none"),
                                        self.oracle(case_id, score.POP_DECOY))
                self.assertIs(graded["correct_restraint"], expected,
                              f"{status}/rc={code_rc} is outside acceptable_non_firing")

    def test_no_validator_reads_the_holdout_or_the_sealed_oracle(self):
        """Validation-time evidence is the envelope only; the sealed files stay shut."""
        for module in (core, runner, *MODULES.values()):
            source = pathlib.Path(module.__file__).read_text()
            for token in ("holdout", "HOLDOUT", "ORACLE"):
                self.assertNotIn(token, source, f"{module.__name__} names a sealed file")
            for line in source.splitlines():
                if "open(" in line or "read_text" in line or "read_bytes" in line:
                    for token in ("CONTRACT", "CASES", "ORACLE", "holdout", "receipts"):
                        self.assertNotIn(token, line, f"{module.__name__}: {line.strip()}")
        for rel in QUARANTINED:
            self.assertFalse((ROOT / rel).exists(), f"{rel} must stay outside the workspace")


def render(output: dict) -> str:
    return core.render(output)


def strip_timing(text: str) -> str:
    payload = json.loads(text)
    payload["engine"]["runtime_seconds"] = 0
    return core.render(payload)


class TestCli(unittest.TestCase):
    """The frozen CLI law: --input one JSON file, one object on stdout, rc in {0,1,2}."""

    def invoke(self, script: str, args: list[str]):
        return subprocess.run([sys.executable, str(ROOT / script), *args], capture_output=True,
                              text=True, cwd=ROOT)

    def write_envelope(self, env: dict) -> str:
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        handle.write(core.render(env))
        handle.close()
        self.addCleanup(pathlib.Path(handle.name).unlink, missing_ok=True)
        return handle.name

    def test_each_validator_cli_returns_one_object_and_a_frozen_rc(self):
        for case_id, control_id in (("DEV-01", core.CONTROL_COLUMN),
                                    ("DEV-03", core.CONTROL_AUTHORITY),
                                    ("DEV-07", core.CONTROL_NUMERAL)):
            module = MODULES[control_id]
            with self.subTest(case=case_id):
                path = self.write_envelope(env_of(case_id))
                proc = self.invoke(f"validators/{module.VALIDATOR_ID}.py", ["--input", path])
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertEqual(proc.stderr, "")
                payload = json.loads(proc.stdout)
                assert_output_shape(self, payload, control_id, module.VALIDATOR_ID)

    def test_clean_case_cli_exits_zero(self):
        path = self.write_envelope(env_of("DEV-02"))
        proc = self.invoke("validators/input_column_contract.py", ["--input", path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], core.STATUS_APPLICABLE)

    def test_unknown_run_writes_nothing_on_stdout(self):
        env = mutate(env_of("DEV-02"), "observed.column_values", "unreadable")
        proc = self.invoke("validators/input_column_contract.py",
                           ["--input", self.write_envelope(env)])
        self.assertEqual(proc.returncode, core.RC_USAGE_ERROR)
        self.assertEqual(proc.stdout, "")
        self.assertIn("UNKNOWN", proc.stderr)

    def test_wrong_control_id_is_a_usage_error(self):
        env = mutate(env_of("DEV-03"), "control_id", core.CONTROL_COLUMN)
        proc = self.invoke("validators/authority_enum_binding.py",
                           ["--input", self.write_envelope(env)])
        self.assertEqual(proc.returncode, core.RC_USAGE_ERROR)
        self.assertEqual(proc.stdout, "")

    def test_usage_errors_leave_stdout_empty(self):
        for args in ([], ["--input"], ["--input", str(ROOT / "nope.json")], ["--input", "/tmp"],
                     ["--input", self.write_envelope(env_of("DEV-01")), "--verbose"]):
            with self.subTest(args=args):
                proc = self.invoke("validators/input_column_contract.py", args)
                self.assertEqual(proc.returncode, core.RC_USAGE_ERROR)
                self.assertEqual(proc.stdout, "")

    def test_runner_input_mode_matches_the_validator(self):
        env = env_of("DEV-07")
        direct = self.invoke("validators/numeral_parity_contract.py",
                             ["--input", self.write_envelope(env)])
        dispatched = self.invoke("validators/runner.py", ["--input", self.write_envelope(env)])
        self.assertEqual(direct.returncode, dispatched.returncode)
        stripped = strip_timing(dispatched.stdout)
        self.assertEqual(json.loads(stripped)["findings"],
                         json.loads(strip_timing(direct.stdout))["findings"])

    def test_runner_case_mode_exit_precedence(self):
        path = str(ROOT / "dev_calibration/CASES_DEV.jsonl")
        clean = self.invoke("validators/runner.py",
                            ["--case-file", path, "--case-id", "DEV-02", "--table"])
        self.assertEqual(clean.returncode, 0, clean.stderr)
        failing = self.invoke("validators/runner.py", ["--case-file", path, "--all", "--table"])
        self.assertEqual(failing.returncode, 1, failing.stderr)
        self.assertIn("DEV-07", failing.stdout)
        unknown = self.invoke("validators/runner.py", ["--case-file", path, "--case-id", "nope"])
        self.assertEqual(unknown.returncode, core.RC_USAGE_ERROR)
        self.assertEqual(unknown.stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
