#!/usr/bin/env python3
"""CTRL-NUMERAL-PARITY: does every reported numeral reproduce exactly from the receipt and
population it declares?

Frozen law implemented here (CONTRACT_SCHEMAS.json#/controls/CTRL-NUMERAL-PARITY):

* Four-state discipline: an absent numeral field answers a precondition, a present-but-
  malformed one raises core.UnusableEvidence (UNKNOWN, rc 2, never a verdict).
* Expressions are evaluated by the tokenizer + recursive-descent parser below. eval() is
  never used, and no value is ever rounded, rescaled or unit-converted to make a claim
    match (false_positive_hazards[2]).
* A derived sum is not an error: POPULATION_MISMATCH fires only when the expression
  reproduces the claimed value exactly AND at least one summed field is not populated with
  the declared predicate_population (false_positive_hazards[0]). Exact reproduction with every
  summed field populated in that population takes the VALID_DERIVED_SUM exemption instead.
* Population is read from receipt.field_populations membership only. A field name that looks
  like a population is never treated as one (false_positive_hazards[3]).
* RECEIPT_DIGEST_MISMATCH is the only digest check this family can compute: observed carries
  no artifact digests to contradict, so it fires on a contradiction inside authority.receipts
  itself - the declared receipt_id resolves to entries with differing digests, or the resolved
  entry's digest is absent or malformed.
* Numerals outside receipt scope are skipped per-numeral (NOT_APPLICABLE for that numeral,
  exemption NON_DURABLE_NARRATIVE_NUMERAL) rather than blocking the claim, which is exactly
  what false_positive_hazards[1] demands. NUMERAL_UNBOUND is reserved for a numeral that IS in
  receipt scope yet declares no expression, or whose expression carries unresolved symbols -
  the frozen P3 rationale: "unresolvable symbols are the NUMERAL_UNBOUND case only when a
  source receipt exists".
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import core

CONTROL_ID = core.CONTROL_NUMERAL
VALIDATOR_ID = "numeral_parity_contract"
VIOLATION_CODES = core.violation_codes(CONTROL_ID)
SOURCE = pathlib.Path(__file__).resolve()

_TOKEN = re.compile(r"""\s*(?:
      (?P<num>\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?\d+)?|\.\d[\d_]*(?:[eE][+-]?\d+)?)
    | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
    | (?P<op>[-+*/()])
)""", re.VERBOSE)


class _Unresolved(Exception):
    def __init__(self, name):
        super().__init__(name)
        self.name = name


# ---------------------------------------------------------------- expression reader
def tokenize(text):
    tokens = []
    pos = 0
    while pos < len(text):
        match = _TOKEN.match(text, pos)
        if not match:
            raise core.UnusableEvidence(f"expression {text!r} holds {text[pos]!r}, which is not "
                                        "a numeral, identifier, or one of - + * / ( )")
        pos = match.end()
        if match.group("num") is not None:
            tokens.append(("num", _number(match.group("num"), text)))
        elif match.group("name") is not None:
            tokens.append(("name", match.group("name")))
        else:
            tokens.append(("op", match.group("op")))
    return tokens


def _number(literal, text):
    cleaned = literal.replace("_", "")
    try:
        return float(cleaned) if any(c in cleaned for c in ".eE") else int(cleaned)
    except ValueError as exc:
        raise core.UnusableEvidence(f"expression {text!r} declares the unreadable numeral "
                                    f"{literal!r}") from exc


def _parse(tokens, fields, text):
    """Recursive descent over * + - / and unary minus; identifiers resolve through *fields*."""
    state = {"i": 0}

    def peek():
        return tokens[state["i"]] if state["i"] < len(tokens) else (None, None)

    def take(op):
        kind, value = peek()
        if kind == "op" and value == op:
            state["i"] += 1
            return True
        return False

    def factor():
        kind, value = peek()
        if take("-"):
            return -factor()
        if take("+"):
            return factor()
        if take("("):
            inner = sum_()
            if not take(")"):
                raise core.UnusableEvidence(f"expression {text!r} is missing a closing bracket")
            return inner
        if kind == "num":
            state["i"] += 1
            return value
        if kind == "name":
            state["i"] += 1
            if value not in fields:
                raise _Unresolved(value)
            resolved = fields[value]
            if not core.is_number(resolved):
                raise core.UnusableEvidence(f"receipt field {value!r} is {resolved!r}, not a number")
            return resolved
        raise core.UnusableEvidence(f"expression {text!r} is not readable arithmetic near "
                                    f"{value!r}")

    def term():
        value = factor()
        while True:
            if take("*"):
                value = value * factor()
            elif take("/"):
                divisor = factor()
                if divisor == 0:
                    raise core.UnusableEvidence(f"expression {text!r} divides by zero")
                value = value / divisor
            else:
                return value

    def sum_():
        value = term()
        while True:
            if take("+"):
                value = value + term()
            elif take("-"):
                value = value - term()
            else:
                return value

    result = sum_()
    if state["i"] != len(tokens):
        raise core.UnusableEvidence(f"expression {text!r} has trailing input at "
                                    f"{tokens[state::]}")
    return result


def evaluate_expression(text, fields):
    """Returns (value, used_fields) or (None, unresolved_names) when symbols are unknown."""
    tokens = tokenize(text)
    if not tokens:
        return None, []
    try:
        return _parse(tokens, fields, text), _names(tokens)
    except _Unresolved as exc:
        return None, [exc.name]


def _names(tokens):
    return [value for kind, value in tokens if kind == "name"]


# ---------------------------------------------------------------- receipt scope
def _receipts(run, authority):
    """receipt_id -> (fields, field_populations, digests) for every receipt in scope."""
    out = {}
    entries = core.want_list(authority.get("receipts"), "authority.receipts")
    for item in entries:
        receipt = core.want_dict(item, "authority.receipts[]")
        receipt_id = core.text_of(receipt.get("receipt_id"), "receipts[].receipt_id")
        if not receipt_id:
            continue
        fields = core.want_dict(receipt.get("fields"), "receipts[].fields")
        populations = core.want_dict(receipt.get("field_populations"),
                                     "receipts[].field_populations")
        for name in populations:
            core.want_list(populations[name], f"receipts[].field_populations.{name}")
        digest = core.text_of(receipt.get("digest"), "receipts[].digest")
        slot = out.setdefault(receipt_id, {"fields": {}, "populations": {}, "digests": []})
        slot["fields"].update(fields)
        for name, values in populations.items():
            merged = core.want_list(slot["populations"].get(name, []), "field_populations")
            merged.extend(v for v in values if v not in merged)
            slot["populations"][name] = merged
        slot["digests"].append(digest)
    return out


def _digest_state(run, entry, receipt_id, ref):
    digests = [d for d in entry["digests"] if d]
    malformed = next((d for d in digests if not core.is_digest(d)), None)
    if malformed is not None:
        run.find("RECEIPT_DIGEST_MISMATCH", receipt_id,
                 f"receipt {receipt_id!r} declares digest {malformed!r}, which is not a "
                 f"sha256:<64 hex> identity, so it cannot pin the receipt that is in scope",
                 [ref])
        return False
    if len(set(digests)) > 1:
        run.find("RECEIPT_DIGEST_MISMATCH", receipt_id,
                 f"authority.receipts declares receipt_id {receipt_id!r} more than once with "
                 f"differing digests {sorted(set(digests))}; the receipt's identity is "
                 f"contradicted inside the authority", [ref])
        return False
    if not digests:
        run.find("RECEIPT_DIGEST_MISMATCH", receipt_id,
                 f"receipt {receipt_id!r} declares no digest, so no bound "
                 f"numeral can be pinned to a fixed source", [ref])
        return False
    return True


# ---------------------------------------------------------------- per-numeral check
def _population_ok(run, claim, fields_used, entry, numeral_id, ref):
    population = core.text_of(claim.get("predicate_population"),
                             "quantitative_claims[].predicate_population")
    if not population:
        return True
    populations = entry["populations"]
    for field in fields_used:
        declared = populations.get(field)
        if declared is None:
            return True
        if population not in declared:
            run.find("POPULATION_MISMATCH", numeral_id,
                     f"expression reproduces {population!r}-counted value exactly by summing "
                     f"{fields_used}, but field {field!r} is not populated with "
                     f"{population!r} (receipt declares {declared})",
                     [ref, f"authority/receipts/field_populations/{field}"])
            return False
    return True


def evaluate(run, claim, authority, observed):
    claims = core.want_list(claim.get("quantitative_claims"), "claim.quantitative_claims")
    for item in claims:
        core.want_dict(item, "quantitative_claims[]")
    durable = core.want_bool(claim.get("promoted_as_durable"), "claim.promoted_as_durable")
    receipts = _receipts(run, authority)

    p1 = durable and bool(claims)
    run.pre("P1", p1,
            f"claim.promoted_as_durable={durable!r} quantitative_claims={len(claims)}")

    scoped = [item for item in claims
              if core.text_of(item.get("declared_source_receipt_id"),
                              "quantitative_claims[].declared_source_receipt_id") in receipts]
    p2 = bool(receipts) and bool(scoped)
    declared = [core.text_of(i.get("declared_source_receipt_id"),
                             "quantitative_claims[].declared_source_receipt_id")
                for i in claims]
    run.pre("P2", p2,
            f"receipts_in_authority={sorted(receipts)} declared_receipt_ids={declared}"
            + ("" if scoped else "; no declared receipt_id exists inside authority.receipts"))

    p3 = p2 and any(_expression_of(i) for i in scoped)
    run.pre("P3", p3,
            "every numeral outside receipt scope is skipped as a narrative numeral; at least "
            "one in-scope numeral declares a source expression"
            if p3 else "no numeral in receipt scope declares a source expression")

    run.pre("P4", durable, f"claim.promoted_as_durable={durable!r}")

    if not (p1 and p2 and p3 and durable):
        return
    run.require_applicable()

    clean = True
    for item in claims:
        clean = _examine(run, item, receipts) and clean
    return clean


def _expression_of(claim):
    expression = claim.get("declared_expression")
    if expression is None:
        return ""
    return core.text_of(expression, "quantitative_claims[].declared_expression")


def _examine(run, item, receipts):
    numeral_id = core.text_of(item.get("numeral_id"), "quantitative_claims[].numeral_id") \
        or "numeral"
    receipt_id = core.text_of(item.get("declared_source_receipt_id"),
                              "quantitative_claims[].declared_source_receipt_id")
    ref = f"claim/quantitative_claims/{numeral_id}"
    if receipt_id not in receipts:
        run.exempt("NON_DURABLE_NARRATIVE_NUMERAL",
                   f"numeral {numeral_id!r} declares no source receipt inside authority.receipts"
                   f" (declared_source_receipt_id={receipt_id or 'null'!r}); it is a narrative "
                   f"number the pipeline does not derive, so it is skipped per-numeral instead "
                   f"of blocking the claim")
        return True

    entry = receipts[receipt_id]
    receipt_ref = f"authority/receipts/{receipt_id}"
    digest_ok = _digest_state(run, entry, receipt_id, receipt_ref)
    expression = _expression_of(item)
    if not expression:
        run.find("NUMERAL_UNBOUND", numeral_id,
                 f"numeral {numeral_id!r} declares no expression while receipt {receipt_id!r} "
                 f"is in scope, so no pipeline stage can be shown to produce it",
                 [ref, receipt_ref])
        return False

    # A malformed expression is unresolvable evidence: it propagates as UNKNOWN (rc 2)
    # rather than becoming either a verdict or a silent skip.
    value, used = evaluate_expression(expression, entry["fields"])
    if value is None:
        run.find("NUMERAL_UNBOUND", numeral_id,
                 f"expression {expression!r} for numeral {numeral_id!r} references "
                 f"{sorted(used)} which is not a field of receipt {receipt_id!r}",
                 [ref, receipt_ref])
        return False

    if not digest_ok:
        return False

    if item.get("value") is None:
        run.exempt("NON_DURABLE_NARRATIVE_NUMERAL",
                   f"numeral {numeral_id!r} declares no value, so there is nothing to compare "
                   f"against the recomputed {value!r}")
        return True
    claimed = core.want_number(item.get("value"), "quantitative_claims[].value")
    if not core.identical(claimed, value):
        run.find("NUMERAL_MISMATCH", numeral_id,
                 f"claimed {claimed!r} does not reproduce: {expression} evaluates to {value!r} "
                 f"from receipt {receipt_id}; no rounding or rescaling is applied",
                 [ref, receipt_ref])
        return False
    if not _population_ok(run, item, used, entry, numeral_id, ref):
        return False
    run.exempt("VALID_DERIVED_SUM",
               f"{expression} == {claimed!r} exactly and every summed field "
               f"({used}) is populated with "
               f"{core.text_of(item.get('predicate_population'), 'predicate_population')!r}")
    return True


if __name__ == "__main__":
    raise SystemExit(core.emit_single(VALIDATOR_ID, CONTROL_ID, evaluate, SOURCE,
                                      sys.argv[1:], sys.stdout, sys.stderr))
