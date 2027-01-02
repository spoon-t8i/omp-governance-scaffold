#!/usr/bin/env python3
"""CTRL-AUTHORITY-ENUM-BINDING: may this project, at this revision, cite this artifact or
record as authority for this claim?

Frozen law implemented here (CONTRACT_SCHEMAS.json#/controls/CTRL-AUTHORITY-ENUM-BINDING):

* Four-state discipline: absent fields answer a precondition (NOT_APPLICABLE), present-but-
  malformed fields raise core.UnusableEvidence (UNKNOWN, rc 2, no verdict).
* P1 (claim.cited_as_current) is the whole false-positive defence: a superseded artifact
  quoted as historical or outage evidence stays untouched (false_positive_hazards[0]), so
  every check below runs only for a claim cited as current.
* Only authority_basis == "authority" references are namespace- or supersession-bound;
  borrowing a method across projects is legal (false_positive_hazards[1]).
* Verdict strings are compared against the HEAD emittable enum only. No expected vocabulary
  is invented and no verdict is required to appear (false_positive_hazards[2]).
* RECEIPT_REVISION_MISMATCH is the frozen strict "engine_revision < head_revision"; nothing
  is invented for a revision ahead of HEAD.
* observed.artifact_digests carries no counterpart for the cited artifacts (verdict_citations
  declare no digest), so this family has no digest check to implement - and its frozen
  violation vocabulary declares none either.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import core

CONTROL_ID = core.CONTROL_AUTHORITY
VALIDATOR_ID = "authority_enum_binding"
VIOLATION_CODES = core.violation_codes(CONTROL_ID)
SOURCE = pathlib.Path(__file__).resolve()

BASIS_AUTHORITY = "authority"
BASIS_METHOD = "method_citation"
BASES = (BASIS_AUTHORITY, BASIS_METHOD)


def _objects(items, label):
    out = []
    for item in items:
        out.append(core.want_dict(item, label))
    return out


def _revision(value, label):
    if isinstance(value, bool) or not core.is_number(value):
        raise core.UnusableEvidence(f"{label} is {value!r}, not an integer revision")
    return float(value)


def evaluate(run, claim, authority, observed):
    citations = _objects(core.want_list(claim.get("verdict_citations"),
                                        "claim.verdict_citations"),
                         "verdict_citations[]")
    records = _objects(core.want_list(claim.get("authority_records"), "claim.authority_records"),
                       "authority_records[]")
    cited_as_current = core.want_bool(claim.get("cited_as_current"), "claim.cited_as_current")
    durable = core.want_bool(claim.get("promoted_as_durable"), "claim.promoted_as_durable")

    head = authority.get("head_revision")
    emittable = core.want_list(authority.get("emittable_verdicts"), "authority.emittable_verdicts")
    enum = set()
    for verdict in emittable:
        enum.add(core.text_of(verdict, "emittable_verdicts[]"))
    namespace = core.text_of(authority.get("project_namespace"), "authority.project_namespace")
    claim_class = core.text_of(authority.get("claim_class"), "authority.claim_class")

    verdict_citations = [c for c in citations if core.want_list(c.get("verdict_values"),
                                                                "verdict_citations[].verdict_values")]
    authority_basis_records = [r for r in records
                               if _basis_of(r) == BASIS_AUTHORITY]

    run.pre("P1", cited_as_current,
            f"claim.cited_as_current={cited_as_current!r}"
            + ("" if cited_as_current else "; historical or outage citation carries no binding"))

    p2 = bool(verdict_citations) or bool(authority_basis_records)
    run.pre("P2", p2,
            f"citations_with_verdicts={[_artifact(c) for c in verdict_citations]} "
            f"records_used_as_authority={[_record_id(r) for r in authority_basis_records]}")

    if head is not None:
        # Present but not an integer violates the frozen input schema: unresolvable evidence
        # (UNKNOWN, rc 2) rather than a gate the control silently declines to run.
        _revision(head, "authority.head_revision")
    p3 = bool(enum) and head is not None and bool(namespace)
    run.pre("P3", p3,
            f"head_revision={head!r} emittable_verdicts={len(enum)} project_namespace="
            f"{namespace or 'absent'!r}")

    run.pre("P4", durable, f"claim.promoted_as_durable={durable!r}")

    if not (cited_as_current and p2 and p3 and durable):
        return
    run.require_applicable()

    head_value = _revision(head, "authority.head_revision")
    for citation in citations:
        _examine_citation(run, citation, enum, head_value, namespace)

    foreign = [r for r in records
               if core.text_of(r.get("project_namespace"), "authority_records[].project_namespace")
               and core.text_of(r.get("project_namespace"),
                                "authority_records[].project_namespace") != namespace]
    for record in records:
        _examine_record(run, record, namespace, claim_class)

    authority_basis_inside = [r for r in authority_basis_records if _namespace_of(r) == namespace]
    if foreign and all(_basis_of(r) == BASIS_METHOD for r in foreign) \
            and len(authority_basis_inside) == len(authority_basis_records):
        in_namespace = [r for r in records if r not in foreign]
        run.exempt("CROSS_PROJECT_METHOD_CITATION",
                   f"every foreign-namespace record "
                   f"({[_record_id(r) for r in foreign]}) is used with authority_basis "
                   f"'{BASIS_METHOD}' and the claim's authority stays inside "
                   f"{namespace!r} "
                   f"({[_record_id(r) for r in in_namespace]}): borrowing a method across "
                   f"projects is legal")


def _basis_of(record):
    basis = record.get("authority_basis")
    if basis is None:
        return ""
    basis = core.text_of(basis, "authority_records[].authority_basis")
    if basis not in BASES:
        raise core.UnusableEvidence(f"authority_records[].authority_basis is {basis!r}, "
                                    f"outside {list(BASES)}; inventing a basis is forbidden")
    return basis


def _namespace_of(record):
    return core.text_of(record.get("project_namespace"), "authority_records[].project_namespace")


def _artifact(citation):
    return core.text_of(citation.get("artifact_id"), "verdict_citations[].artifact_id") or "artifact"


def _record_id(record):
    return core.text_of(record.get("record_id"), "authority_records[].record_id") or "record"


def _coverage(citation):
    coverage = citation.get("coverage")
    if coverage is None:
        return None
    obj = core.want_dict(coverage, "verdict_citations[].coverage")
    return (int(core.want_number(obj.get("scanned"), "coverage.scanned")),
            int(core.want_number(obj.get("total"), "coverage.total")))


def _examine_citation(run, citation, enum, head, namespace):
    artifact = _artifact(citation)
    path = core.text_of(citation.get("path"), "verdict_citations[].path")
    ref = f"claim/verdict_citations/{artifact}"
    location = path or artifact

    verdicts = core.want_list(citation.get("verdict_values"), "verdict_citations[].verdict_values")
    for verdict in verdicts:
        value = core.text_of(verdict, "verdict_citations[].verdict_values[]")
        if value and value not in enum:
            run.find("VERDICT_NOT_EMITTABLE_AT_HEAD", artifact,
                     f"verdict {value!r} is cited as current from {location} but is absent from "
                     f"authority.emittable_verdicts", [ref, "authority/emittable_verdicts"])

    if citation.get("engine_revision") is not None:
        revision = _revision(citation["engine_revision"], "verdict_citations[].engine_revision")
        if revision < head:
            run.find("RECEIPT_REVISION_MISMATCH", artifact,
                     f"cited-as-current artifact {location} was emitted at engine_revision "
                     f"{_show(revision)} while authority.head_revision is {_show(head)}",
                     [ref, "authority/head_revision"])

    coverage = _coverage(citation)
    if coverage and coverage[0] == 0 and coverage[1] > 0:
        run.find("COVERAGE_ZERO_CITED_AS_CURRENT", artifact,
                 f"cited-as-current artifact {location} reports coverage.scanned == 0 of "
                 f"coverage.total {coverage[1]}; nothing was scanned, so it cannot describe the "
                 f"current campaign state", [ref])


def _show(value):
    return int(value) if float(value).is_integer() else value


def _examine_record(run, record, namespace, claim_class):
    if _basis_of(record) != BASIS_AUTHORITY:
        return
    record_id = _record_id(record)
    ref = f"claim/authority_records/{record_id}"
    record_namespace = _namespace_of(record)
    if record_namespace and record_namespace != namespace:
        run.find("FOREIGN_NAMESPACE_AUTHORITY", record_id,
                 f"record {record_id} ({core.text_of(record.get('path'), 'authority_records[].path')})"
                 f" is used with authority_basis '{BASIS_AUTHORITY}' but belongs to project "
                 f"namespace {record_namespace!r}, not {namespace!r}",
                 [ref, "authority/project_namespace"])
    superseded = core.want_list(record.get("superseded_for"), "authority_records[].superseded_for")
    classes = [core.text_of(item, "superseded_for[]") for item in superseded]
    if claim_class and claim_class in classes:
        run.find("RECORD_SUPERSEDED", record_id,
                 f"record {record_id} lists {claim_class!r} among its superseded_for classes "
                 f"{classes}, so it holds no authority over the claim class being promoted",
                 [ref, "authority/claim_class"])


if __name__ == "__main__":
    raise SystemExit(core.emit_single(VALIDATOR_ID, CONTROL_ID, evaluate, SOURCE,
                                      sys.argv[1:], sys.stdout, sys.stderr))
