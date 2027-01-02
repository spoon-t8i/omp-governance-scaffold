#!/usr/bin/env python3
"""CTRL-COLUMN-ROLE-UNIT: does the pipeline's column mean what the durable claim says it means?

The claim names a column and binds a role, a unit and a range to it; the pinned declared
schema and the column-role registry say what that column actually is. The control blocks the
promotion when the claim would be read as something the column is not.

Where the evidence lives (frozen CONTRACT_SCHEMAS.json -> controls[ctrl].input_schema):
  claim.column_bindings[]                 {column_id, role, unit, claimed_range,
                                           external_predicate{publisher, source_ref,
                                             in_repo_source_rows[]}}
  claim.binds_external_predicate          bool
  claim.promoted_as_durable               bool
  authority.declared_schema               {artifact_id, path, digest,
                                           columns[]{column_id, declared_role, declared_unit,
                                             declared_range, provenance_artifact_id, sentinel}}
  authority.column_role_registry          {roles[]{role, unit, admissible_range}}
  observed.parse_sites[]                  {artifact_id, site, consumed_as}
  observed.column_values[]                {column_id, min, max, row_count}

Readings taken from the frozen applicability_preconditions, exemptions and
false_positive_hazards, and why:

* P1 needs a binding list AND every binding to resolve inside `declared_schema.columns`:
  "the claim binds at least one column of the pinned declared table ... no declared table means
  there is no contract to check".
* P2 is the identity precondition: the declared schema pins a `sha256` digest AND the registry
  publishes a role vocabulary. The predicate's first half ("digest matches the artifact the claim
  cites") is a pinning requirement in this envelope - the declared schema carries its identity,
  its bytes do not travel - so a malformed digest fails P2. Its rationale says a missing registry
  is reported as UNCONFIGURED and never as a violation, so an absent/empty registry is
  NOT_APPLICABLE; a claim role that is absent from a *present* registry stays examinable and is
  the second branch of ROLE_MISMATCH.
* P3 is consumption: a parse site that names the artifact it reads (frozen text: "some
  observed.parse_sites[].site names the cited artifact_id"). Sites are the only evidence in the
  envelope that the pipeline reads the table at all; without one the claim is a description of
  data nobody consumes.
* P4 is `promoted_as_durable`: SCRATCH_NON_DURABLE's effect is "NOT_APPLICABLE via P4", so a
  throwaway reading is not gated. This family's claim schema carries no `cited_as_current` field
  and this control declares no historical exemption, so no historical reading is invented here.

False-positive hazards honoured explicitly:
  1. a sentinel is legal data -> SENTINEL_AS_VALUE only when the declared sentinel shows up as
     an aggregate (min/max) of a column the project consumes as a measurement;
  2. RANGE_EXCEEDED never discriminates a role, never fires on a correct binding -> it is gated
     on the same binding already carrying ROLE_MISMATCH;
  3. a sentinel is legal data / provenance is only chargeable when the claim actually binds an
     external predicate -> PROVENANCE_UNBOUND requires `claim.binds_external_predicate`;
  4. INTERNAL_ONLY_COLUMN_OBSERVATION exempts an internal-only reading whose role, unit and
     provenance all match the contract.

The cited artifact's own bytes are not in the envelope, so `in_repo_source_rows` can only be
tested for presence and non-blankness here; the finding detail says exactly that.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import core

CONTROL_ID = core.CONTROL_COLUMN
VALIDATOR_ID = "input_column_contract"
VIOLATION_CODES = core.violation_codes(CONTROL_ID)
SOURCE = pathlib.Path(__file__).resolve()


# ---------------------------------------------------------------- envelope access
def _objects(items, label):
    return [core.want_dict(item, label) for item in items]


def _by_key(items, key, label):
    """Index objects by a string key; a blank or duplicate key keeps the first entry."""
    out = {}
    for item in items:
        name = core.text_of(item.get(key), f"{label}.{key}")
        if name and name not in out:
            out[name] = item
    return out


def _column_id(binding):
    return core.text_of(binding.get("column_id"), "column_bindings[].column_id")


def _aggregate(observed, key, column_id):
    """A reported aggregate for one column, or None when the pipeline did not report one."""
    if observed is None or observed.get(key) is None:
        return None
    return core.want_number(observed[key], f"observed.column_values[{column_id}].{key}")


def _consumption(sites, roles):
    """Parse sites that name the artifact they read, and the registry roles they consume."""
    named = []
    for site in sites:
        artifact = core.text_of(site.get("artifact_id"), "parse_sites[].artifact_id")
        location = core.text_of(site.get("site"), "parse_sites[].site")
        if artifact and artifact in location:
            named.append(site)
    consumed = set()
    for site in named:
        role = core.text_of(site.get("consumed_as"), "parse_sites[].consumed_as")
        if role in roles:
            consumed.add(role)
    return named, consumed


# ---------------------------------------------------------------- applicability
def evaluate(run, claim, authority, observed):
    bindings = _objects(core.want_list(claim.get("column_bindings"), "claim.column_bindings"),
                        "claim.column_bindings[]")
    schema = core.want_dict(authority.get("declared_schema"), "authority.declared_schema")
    registry = core.want_dict(authority.get("column_role_registry"),
                              "authority.column_role_registry")
    columns = _by_key(_objects(core.want_list(schema.get("columns"),
                                              "authority.declared_schema.columns"),
                               "declared_schema.columns[]"),
                      "column_id", "declared_schema.columns[]")
    roles = _by_key(_objects(core.want_list(registry.get("roles"),
                                            "authority.column_role_registry.roles"),
                             "column_role_registry.roles[]"),
                    "role", "column_role_registry.roles[]")
    sites = _objects(core.want_list(observed.get("parse_sites"), "observed.parse_sites"),
                     "observed.parse_sites[]")
    values = _by_key(_objects(core.want_list(observed.get("column_values"),
                                             "observed.column_values"),
                              "observed.column_values[]"),
                     "column_id", "observed.column_values[]")
    external = core.want_bool(claim.get("binds_external_predicate"),
                              "claim.binds_external_predicate")
    durable = core.want_bool(claim.get("promoted_as_durable"), "claim.promoted_as_durable")

    artifact_id = core.text_of(schema.get("artifact_id"), "declared_schema.artifact_id")
    bound_ids = [_column_id(b) for b in bindings]
    unresolved = sorted({c for c in bound_ids if c not in columns})

    run.pre("P1", bool(bindings) and not unresolved,
            f"claim.column_bindings={bound_ids} declared_schema.columns={sorted(columns)}"
            + ("" if not unresolved else f"; unresolved column_id(s) {unresolved}")
            + ("" if bindings else "; the claim binds no column"))

    digest = core.text_of(schema.get("digest"), "declared_schema.digest")
    p2 = core.is_digest(digest) and bool(roles)
    run.pre("P2", p2,
            f"declared_schema.artifact_id={artifact_id or 'absent'!r} digest="
            f"{digest or 'absent'!r} is_sha256={core.is_digest(digest)} "
            f"registry_roles={sorted(roles)}"
            + ("; a missing registry is UNCONFIGURED, reported here rather than as a violation"
               if not roles else ""))

    named_sites, measured_roles = _consumption(sites, roles)
    p3 = bool(named_sites)
    run.pre("P3", p3,
            f"parse_sites={[_site(s) for s in sites]} names_their_own_artifact="
            f"{[_site(s) for s in named_sites]}"
            + ("" if not artifact_id else f"; declared_schema.artifact_id={artifact_id!r}")
            + ("" if p3 else "; no parse site reads the table, so nothing consumes the reading"))

    run.pre("P4", durable,
            f"claim.promoted_as_durable={durable!r}"
            + ("" if durable else "; a scratch or throwaway reading is not a promoted claim"))

    if not (bool(bindings) and not unresolved and p2 and p3 and durable):
        return
    run.require_applicable()

    clean = True
    matches_contract = True
    for binding in bindings:
        before = len(run.findings)
        matches_contract = _examine(run, binding, columns, roles, values, measured_roles,
                                    external) and matches_contract
        clean = clean and len(run.findings) == before
    if not external and clean and matches_contract:
        run.exempt("INTERNAL_ONLY_COLUMN_OBSERVATION",
                   f"claim.binds_external_predicate=False and every binding "
                   f"({bound_ids}) matches its declared role, unit and provenance: the reading "
                   f"never leaves the project that owns the table")
    return clean


def _site(site):
    return f"{core.text_of(site.get('artifact_id'), 'parse_sites[].artifact_id')}@" \
           f"{core.text_of(site.get('site'), 'parse_sites[].site')}"


# ---------------------------------------------------------------- per-binding checks
def _examine(run, binding, columns, roles, values, measured_roles, external):
    """Report every way this binding misrepresents the contract; True when it matches it."""
    column_id = _column_id(binding)
    column = columns[column_id]
    ref = f"claim/column_bindings/{column_id}"
    observed = values.get(column_id)

    declared_role = core.text_of(column.get("declared_role"),
                                 "declared_schema.columns[].declared_role")
    claim_role = core.text_of(binding.get("role"), "column_bindings[].role")
    unit = core.text_of(binding.get("unit"), "column_bindings[].unit")
    role_entry = roles.get(claim_role)
    declared_entry = roles.get(declared_role)

    role_bad = (claim_role != declared_role) or (role_entry is None)
    if role_bad:
        run.find("ROLE_MISMATCH", column_id,
                 f"the claim binds {column_id!r} as role {claim_role or 'absent'!r} while "
                 f"authority.declared_schema declares {declared_role or 'absent'!r}"
                 + ("" if role_entry is not None else
                    f", and {claim_role!r} is not a role published in "
                    f"authority.column_role_registry ({sorted(roles)})"),
                 [ref, "authority/declared_schema", "authority/column_role_registry"])

    required_unit = ""
    if declared_entry is not None:
        required_unit = core.text_of(declared_entry.get("unit"),
                                     "column_role_registry.roles[].unit")
    if not required_unit:
        required_unit = core.text_of(column.get("declared_unit"),
                                     "declared_schema.columns[].declared_unit")
    if required_unit and unit and unit != required_unit:
        run.find("UNIT_MISMATCH", column_id,
                 f"the claim states unit {unit!r} for {column_id!r} but the declared role "
                 f"{declared_role!r} requires {required_unit!r}",
                 [ref, "authority/column_role_registry", "authority/declared_schema"])

    if role_bad:
        _check_range(run, column_id, claim_role, role_entry, observed, ref)
    _check_sentinel(run, column_id, column, observed, measured_roles, ref)
    if external:
        return _provenance_bound(run, binding, column_id, column, ref)
    return True


def _check_range(run, column_id, claim_role, role_entry, observed, ref):
    """Observed aggregates outside the claim's own role range, never a role discriminator."""
    if observed is None or role_entry is None:
        return
    bounds = core.want_range(role_entry.get("admissible_range"),
                             f"column_role_registry.roles[{claim_role}].admissible_range")
    if bounds is None:
        return
    low, high = bounds
    for key in ("min", "max"):
        value = _aggregate(observed, key, column_id)
        if value is None or low <= value <= high:
            continue
        run.find("RANGE_EXCEEDED", column_id,
                 f"observed.{key} == {value!r} for {column_id!r} lies outside the admissible "
                 f"range [{low!r}, {high!r}] of the claimed role {claim_role!r}, so the numbers "
                 f"cannot be that role's values",
                 [ref, f"authority/column_role_registry/{claim_role}",
                  f"observed/column_values/{column_id}"])


def _check_sentinel(run, column_id, column, observed, measured_roles, ref):
    """A declared sentinel surfaced as an aggregate of data consumed as a measurement."""
    sentinel = column.get("sentinel")
    if observed is None or sentinel is None or not core.is_number(sentinel):
        return
    if not measured_roles:
        return
    for key in ("min", "max"):
        value = _aggregate(observed, key, column_id)
        if value is None or not core.identical(value, float(sentinel)):
            continue
        run.find("SENTINEL_AS_VALUE", column_id,
                 f"declared sentinel {sentinel!r} for {column_id!r} appears as observed.{key} "
                 f"of the aggregated values, which the project consumes as "
                 f"{sorted(measured_roles)}: no-signal rows are being read as measurements",
                 [ref, f"authority/declared_schema/{column_id}",
                  f"observed/column_values/{column_id}"])


def _provenance_bound(run, binding, column_id, column, ref):
    """An externally bound predicate must cite in-repo source rows."""
    predicate = core.want_dict(binding.get("external_predicate"),
                               "column_bindings[].external_predicate")
    source_ref = core.text_of(predicate.get("source_ref"), "external_predicate.source_ref")
    publisher = core.text_of(predicate.get("publisher"), "external_predicate.publisher")
    rows = core.want_list(predicate.get("in_repo_source_rows"),
                          "external_predicate.in_repo_source_rows")
    blank = [r for r in rows if not core.text_of(r, "in_repo_source_rows[]").strip()]
    if rows and not blank:
        return True
    run.find("PROVENANCE_UNBOUND", column_id,
             f"claim.binds_external_predicate is true for {column_id!r} "
             f"(publisher={publisher or 'absent'!r} source_ref={source_ref or 'absent'!r}; "
             f"declared provenance_artifact_id="
             f"{core.text_of(column.get('provenance_artifact_id'),
                                        'columns[].provenance_artifact_id') or 'absent'!r}) "
             f"but external_predicate.in_repo_source_rows "
             f"{'is empty' if not rows else f'contains {len(blank)} blank row(s) of {len(rows)}'}"
             f", so no in-repo rows anchor the predicate (the cited artifact's contents are not "
             f"part of this envelope, so only the declared rows themselves are checkable here)",
             [ref, "authority/declared_schema", "claim/binds_external_predicate"])
    return False


if __name__ == "__main__":
    raise SystemExit(core.emit_single(VALIDATOR_ID, CONTROL_ID, evaluate, SOURCE,
                                      sys.argv[1:], sys.stdout, sys.stderr))
