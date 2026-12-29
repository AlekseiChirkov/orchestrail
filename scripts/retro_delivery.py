"""Reconcile the expenses of one delivery, price its accepted results and report coverage.

The transform is pure. It reads no file and grants no authority: the caller
supplies one delivery envelope whose origin it has already verified. Claims
that contradict each other leave the known totals and stay in the conflict list
with their amounts, so no observed expense disappears silently.

Independence of a quality decision or a coverage claim is judged only by the verifier
that the caller supplies. This module knows no worker identities and cannot detect a
self review. Completeness that nobody proved is reported as unknown.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import re
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import usage_telemetry_contract as contract
import usage_telemetry_duration as duration
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
Parents = dict[str, str | None]
Basis = tuple[str, str]

ATTEMPT_STATUSES = frozenset({"completed", "failed", "cancelled", "quota_stopped",
                              "owner_interrupted", "rejected", "stopped", "blocked"})
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_RATIO = re.compile(r"[1-9][0-9]{0,17}/[1-9][0-9]{0,17}\Z")
_RESPONSE_KEY = ("provider", "provider_scope", "response_id")
_ENVELOPE_FIELDS = {"schema_version", "kind", "project_id", "task_id", "generation",
                    "source_revision", "delivery_revision", "cutoff", "observation_end",
                    "assignments", "expected_attempts", "observed_attempts", "responses",
                    "subtotals", "shared_expenses"}
_ATTEMPT_FIELDS = {"attempt_id", "result_id", "parent_attempt_id"}
_QUALITY_FIELDS = {"result_id", "delivery_revision", "contract", "obligation_id", "sequence",
                   "reviewer", "decision", "authority", "evidence_digest", "observed_at"}
# Every decision leads to an obligation state and the reason why it withholds a price.
_DECISION_STATES = {"accepted": ("accepted", None), "rejected": ("rejected", None),
                    "reopened": ("reopened", "result_reopened"),
                    "revoked": ("reopened", "result_reopened"),
                    "defect": ("reopened", "result_reopened"),
                    "disputed": ("unresolved", "decision_disputed")}
_DECISION_REASONS = {
    "accepted": frozenset({None}), "rejected": frozenset({None}),
    "reopened": frozenset({"result_reopened"}),
    "unresolved": frozenset({"decision_absent", "decision_conflict", "decision_disputed"})}
_COVERAGE_INPUTS = {"lint_snapshot", "waits", "inapplicable_flags", "coverage_evidence"}
_CLAIM_FIELDS = {"subject", "state", "reason", "authority", "evidence_digest", "observed_at"}
_WAIT_FIELDS = {"wait_id", "attempt_id", "clock", "start_ms", "end_ms"}
_PLAN_FIELDS = ("arm", "phase", "class", "model")
_INTERRUPTED = frozenset({"owner_interrupted", "quota_stopped", "stopped"})

# Closed lists of the report. Every derived reason has one fixed state in its flag.
# A claim flag also shows the measurement reasons of verified claims that are not complete.
_SEVERITY = {"complete": 0, "unknown": 1, "incomplete": 2}
_WORK_GAPS = {"assignment_unattempted": "incomplete", "attempt_missing": "incomplete"}
_FLAG_REASONS: dict[str, dict[str, str]] = {
    "inventory": {**_WORK_GAPS, "assignment_unlisted": "incomplete",
                  "attempt_conflict": "incomplete", "attempt_unexpected": "incomplete",
                  "nonstart_contradicted": "incomplete", "attempt_status_unknown": "unknown",
                  "inventory_unproven": "unknown", "no_assignments": "unknown"},
    "usage": {**_WORK_GAPS, "expense_conflict": "incomplete", "usage_count_unknown": "incomplete",
              "usage_not_itemized": "incomplete", "shared_expense_only": "unknown",
              "usage_unproven": "unknown", "no_assignments": "unknown"},
    "attribution": {**_WORK_GAPS, "attempt_conflict": "incomplete",
                    "expense_conflict": "incomplete", "aggregate_only": "unknown",
                    "expense_absent": "unknown", "no_assignments": "unknown"},
    "decisions": {"decision_absent": "incomplete", "decision_conflict": "incomplete",
                  "decision_disputed": "incomplete", "result_reopened": "incomplete",
                  "no_assignments": "unknown"},
    "exposure": {**_WORK_GAPS, "model_deviation": "incomplete", "model_unknown": "unknown",
                 "exposure_unproven": "unknown", "no_assignments": "unknown"},
    "follow_up": {"follow_up_unproven": "unknown", "no_assignments": "unknown"}}
_VALUATION_REASONS = {**_WORK_GAPS, "expense_conflict": "incomplete",
                      "price_missing": "incomplete"}
_CLAIM_FLAGS = ("inventory", "usage", "exposure", "follow_up")
_OPTIONAL_FLAGS = frozenset({"exposure", "follow_up"})
# Only the inputs show these gaps. All others follow from the other parts of the report.
_INPUT_GAPS = ("attempt_missing", "attempt_status_unknown", "observation_after_cutoff",
               "lint_unstable", "lint_unknown", "nonstart_contradicted")
_REPORT_GAPS = ("no_assignments", "assignment_unattempted", "assignment_unlisted",
                "attempt_unexpected", "expense_conflict", "price_missing", "no_price_basis",
                "decision_unresolved", "coverage_incomplete", "coverage_unknown")
# These input gaps leave open whether every expense up to the cutoff is known.
_PRICE_GAPS = frozenset(_INPUT_GAPS) - {"attempt_missing"}
# These gaps withhold every price even where the valuation of a basis is complete.
_COST_GAPS = frozenset({"attempt_unexpected", "expense_conflict"})
_WAIT_REASONS = frozenset({"waits_not_recorded", "clock_unknown", "clock_mismatch",
                           "wait_conflict"})
_CONFLICT_KINDS = frozenset({
    "attempt_identity", "expense_identity", "expense_shares", "response_identity",
    "subtotal_breakdown_unknown", "subtotal_identity", "subtotal_mismatch", "subtotal_overlap",
    "subtotal_scope"})
_LINK = ("attempt_id", "result_id", "parent_attempt_id")
_CLAIM_REFERENCES = {"response": _RESPONSE_KEY, "subtotal": ("subtotal_id",),
                     "shared_expense": ("expense_id",), "expected_attempt": _LINK,
                     "observed_attempt": _LINK}
_MEMBER_SETS = ("assigned", "started", "observed", "quality_resolved", "accepted", "cancelled",
                "interrupted", "reopened", "nonstart")
_ATTEMPT_SETS = ("expected_attempt_ids", "observed_attempt_ids", "missing_attempt_ids",
                 "unexpected_attempt_ids", "unpriced_attempt_ids", "unattempted_result_ids")
_KEY_FIELDS = ("project_id", "task_id", "generation", "source_revision", "delivery_revision",
               "cutoff")
_REPORT_FIELDS = {"schema_version", "kind", *_KEY_FIELDS, "input_digest", "status", "comparable",
                  "gaps", "populations", "groups", "model_deviations", "coverage", "attempts",
                  "totals", "prices", "conflicts", "excluded_subtotal_ids", "resources",
                  "wait_union_ms", "decisions"}


# Envelope validation

def _records(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError("expected a list of records")
    return value


def _unique(values: Iterable[Any], message: str) -> set[Any]:
    items = list(values)
    if len(set(items)) != len(items):
        raise ValueError(message)
    return set(items)


def _is_known(observation: Json) -> bool:
    """Check that exactly one of value and reason is given and tell which one."""
    if (observation["value"] is None) == (observation["reason"] is None):
        raise ValueError("a null value requires a reason and a known value forbids it")
    if observation["value"] is None:
        contract._identifier(observation["reason"])
        return False
    return True


def _is_known_observation(value: Any) -> bool:
    contract._fields(value, {"value", "reason"})
    return _is_known(value)


def _amount(text: str) -> Fraction:
    return Fraction(Decimal(contract.validate_decimal(text)))


def _share(text: Any) -> Fraction:
    share = (Fraction(text) if isinstance(text, str) and _RATIO.fullmatch(text)
             else _amount(text))
    if not share:
        raise ValueError("an expense share must be positive")
    return share


def _validate_costs(costs: Any) -> None:
    for cost in _records(costs):
        contract._fields(cost, {"basis", "unit", "value", "reason"})
        contract._identifier(cost["basis"])
        contract._identifier(cost["unit"])
        if _is_known(cost):
            contract.validate_decimal(cost["value"])
    _unique(map(_basis, costs), "repeated price basis")


def _validate_response_key(value: Json) -> None:
    for field in _RESPONSE_KEY:
        contract._identifier(value[field])


def _validate_assignments(assignments: Any) -> set[str]:
    for assignment in _records(assignments):
        contract._fields(assignment, {"result_id", "required_obligation_ids"},
                         {"contract", "planned"})
        contract._identifier(assignment["result_id"])
        if "contract" in assignment:
            contract._identifier(assignment["contract"])
        if "planned" in assignment:
            _validate_plan(assignment["planned"])
        obligations = _records(assignment["required_obligation_ids"])
        if not obligations:
            raise ValueError("an assignment requires an obligation")
        for obligation in obligations:
            contract._identifier(obligation)
        _unique(obligations, "repeated obligation")
    return _unique((item["result_id"] for item in assignments), "repeated assignment")


def _validate_plan(plan: Any) -> None:
    contract._fields(plan, set(_PLAN_FIELDS))
    for value in plan.values():
        if _is_known_observation(value):
            contract._identifier(value["value"])


def _validate_attempt_link(attempt: Json) -> None:
    contract._identifier(attempt["attempt_id"])
    contract._identifier(attempt["result_id"])
    if attempt["parent_attempt_id"] is not None:
        contract._identifier(attempt["parent_attempt_id"])


def _validate_attempts(expected: Any, observed: Any, results: set[str]) -> set[str]:
    """Validate both attempt lists and return every listed attempt ID."""
    for attempt in _records(expected):
        contract._fields(attempt, _ATTEMPT_FIELDS)
        _validate_attempt_link(attempt)
        if attempt["result_id"] not in results:
            raise ValueError("expected attempt has no assignment")
    for attempt in _records(observed):
        contract._fields(attempt, _ATTEMPT_FIELDS | {"run_id", "role", "phase", "status", "model"})
        _validate_attempt_link(attempt)
        for field in ("run_id", "role", "phase"):
            contract._identifier(attempt[field])
        if _is_known_observation(attempt["status"]):
            contract._choice(attempt["status"]["value"], ATTEMPT_STATUSES)
        if _is_known_observation(attempt["model"]):
            contract._identifier(attempt["model"]["value"])
    for attempts in (expected, observed):
        _unique((item["attempt_id"] for item in attempts), "repeated attempt")
    _require_acyclic(_parents(expected))
    parents = _parents(expected + observed)
    _require_acyclic(parents)
    return set(parents)


def _parents(attempts: list[Json]) -> Parents:
    return {item["attempt_id"]: item["parent_attempt_id"] for item in attempts}


def _require_acyclic(parents: Parents) -> None:
    finished: set[str] = set()
    for start in parents:
        path: set[str] = set()
        current: str | None = start
        while current is not None and current not in finished:
            if current not in parents:
                raise ValueError("unlisted parent attempt")
            if current in path:
                raise ValueError("cyclic attempt parents")
            path.add(current)
            current = parents[current]
        finished |= path


def _validate_expenses(envelope: Json, attempt_ids: set[str]) -> None:
    for response in _records(envelope["responses"]):
        contract._fields(response, {*_RESPONSE_KEY, "attempt_id", "usage", "costs"})
        _validate_response_key(response)
        _validate_costs(response["costs"])
        if not isinstance(response["usage"], dict):
            raise ValueError("usage must be an object")
        for name, count in response["usage"].items():
            contract._identifier(name)
            if _is_known_observation(count):
                contract.validate_counter(count["value"])
        _require_listed(response["attempt_id"], attempt_ids)
    for subtotal in _records(envelope["subtotals"]):
        contract._fields(subtotal, {"subtotal_id", "attempt_id", "costs", "coverage"})
        contract._identifier(subtotal["subtotal_id"])
        _validate_costs(subtotal["costs"])
        _require_listed(subtotal["attempt_id"], attempt_ids)
        if _is_known_observation(subtotal["coverage"]):
            keys = _records(subtotal["coverage"]["value"])
            if not keys:
                raise ValueError("verified coverage must name a response")
            for key in keys:
                contract._fields(key, set(_RESPONSE_KEY))
                _validate_response_key(key)
            _unique(map(_response_key, keys), "repeated response in coverage")
    for expense in _records(envelope["shared_expenses"]):
        contract._fields(expense, {"expense_id", "costs", "coverage"})
        contract._identifier(expense["expense_id"])
        _validate_costs(expense["costs"])
        if not _records(expense["coverage"]):
            raise ValueError("a shared expense must cover an attempt")
        for item in expense["coverage"]:
            contract._fields(item, {"attempt_id", "share"})
            _require_listed(item["attempt_id"], attempt_ids)
            _share(item["share"])
        _unique((item["attempt_id"] for item in expense["coverage"]), "repeated covered attempt")


def _require_listed(attempt_id: Any, attempt_ids: set[str]) -> None:
    contract._identifier(attempt_id)
    if attempt_id not in attempt_ids:
        raise ValueError("expense refers to an unlisted attempt")


def _validate_positive(value: Any) -> None:
    if contract.validate_counter(value) < 1:
        raise ValueError("a generation or sequence must be positive")


def _validate_revision(value: Any) -> None:
    if not isinstance(value, str) or _REVISION.fullmatch(value) is None:
        raise ValueError("a revision must be a full Git object ID")


def _validate_quality(revisions: Any, assignments: list[Json]) -> None:
    required = {(item["result_id"], obligation) for item in assignments
                for obligation in item["required_obligation_ids"]}
    for revision in _records(revisions):
        contract._fields(revision, _QUALITY_FIELDS)
        for field in ("result_id", "contract", "obligation_id", "reviewer", "authority"):
            contract._identifier(revision[field])
        if _obligation_key(revision) not in required:
            raise ValueError("quality revision refers to an unlisted obligation")
        _validate_revision(revision["delivery_revision"])
        _validate_positive(revision["sequence"])
        contract._choice(revision["decision"], frozenset(_DECISION_STATES))
        contract._hash(revision["evidence_digest"])
        contract._timestamp(revision["observed_at"])


def _validate_waits(waits: Any, attempt_ids: set[str]) -> None:
    for item in _records(waits):
        contract._fields(item, _WAIT_FIELDS)
        contract._identifier(item["wait_id"])
        _require_listed(item["attempt_id"], attempt_ids)
        if _is_known_observation(item["clock"]):
            contract._identifier(item["clock"]["value"])
        if contract.validate_counter(item["start_ms"]) > contract.validate_counter(item["end_ms"]):
            raise ValueError("a wait must not end before it starts")


def _validate_claims(claims: Any, results: set[str]) -> None:
    """Validate coverage claims. A claim without a result ID covers the whole delivery."""
    for claim in _records(claims):
        contract._fields(claim, _CLAIM_FIELDS, {"result_id"})
        contract._choice(claim["subject"], frozenset({*_CLAIM_FLAGS, "no_work"}))
        contract._choice(claim["state"], frozenset(_SEVERITY))
        if claim["state"] != "complete":
            contract._choice(claim["reason"], contract.MEASUREMENT_REASONS)
        elif claim["reason"] is not None:
            raise ValueError("a complete claim forbids a reason")
        contract._identifier(claim["authority"])
        contract._hash(claim["evidence_digest"])
        contract._timestamp(claim["observed_at"])
        if "result_id" in claim or claim["subject"] == "no_work":
            contract._identifier(claim.get("result_id"))
            if claim["result_id"] not in results:
                raise ValueError("coverage claim refers to an unlisted assignment")


def _validate_coverage_inputs(envelope: Json, results: set[str], attempt_ids: set[str]) -> None:
    if "lint_snapshot" in envelope and _is_known_observation(envelope["lint_snapshot"]):
        contract._choice(envelope["lint_snapshot"]["value"], frozenset({"stable", "unstable"}))
    _validate_waits(envelope.get("waits", []), attempt_ids)
    for flag in _records(envelope.get("inapplicable_flags", [])):
        contract._choice(flag, _OPTIONAL_FLAGS)
    _unique(envelope.get("inapplicable_flags", []), "repeated flag")
    _validate_claims(envelope.get("coverage_evidence", []), results)


def validate_delivery(envelope: Any) -> Json:
    """Return a valid delivery envelope unchanged or raise ValueError."""
    contract._bounded_tree(envelope)
    contract._fields(envelope, _ENVELOPE_FIELDS, {"quality_revisions", *_COVERAGE_INPUTS})
    contract._version(envelope["schema_version"])
    contract._choice(envelope["kind"], frozenset({"delivery"}))
    contract._identifier(envelope["project_id"])
    contract._identifier(envelope["task_id"])
    _validate_positive(envelope["generation"])
    for field in ("source_revision", "delivery_revision"):
        _validate_revision(envelope[field])
    contract._timestamp(envelope["cutoff"])
    contract._timestamp(envelope["observation_end"])
    results = _validate_assignments(envelope["assignments"])
    attempt_ids = _validate_attempts(envelope["expected_attempts"], envelope["observed_attempts"],
                                     results)
    _validate_expenses(envelope, attempt_ids)
    _validate_quality(envelope.get("quality_revisions", []), envelope["assignments"])
    _validate_coverage_inputs(envelope, results, attempt_ids)
    return envelope


# Expense reconciliation

def _basis(cost: Json) -> Basis:
    return cost["basis"], cost["unit"]


def _response_key(record: Json) -> tuple[str, ...]:
    return tuple(record[field] for field in _RESPONSE_KEY)


def _covered_keys(subtotal: Json) -> list[tuple[str, ...]]:
    return [_response_key(key) for key in subtotal["coverage"]["value"]]


def _covered_attempts(expense: Json) -> list[str]:
    return [item["attempt_id"] for item in expense["coverage"]]


def _normalized(record: Json) -> Json:
    """Copy a record with its unordered lists sorted, so equal claims have equal bytes."""
    result = dict(record, costs=sorted(record["costs"], key=_basis))
    if "subtotal_id" in record and record["coverage"]["value"] is not None:
        result["coverage"] = dict(record["coverage"], value=sorted(
            record["coverage"]["value"], key=_response_key))
    elif "expense_id" in record:
        result["coverage"] = sorted(record["coverage"], key=lambda item: item["attempt_id"])
    return result


def _distinct_claims(records: list[Json], fields: tuple[str, ...]) -> dict[Any, list[Json]]:
    """Group records by identity and keep one copy of every different claim."""
    groups: dict[Any, dict[bytes, Json]] = {}
    for record in map(_normalized, records):
        identity = tuple(record[field] for field in fields)
        groups.setdefault(identity, {})[contract.canonical_bytes(record)] = record
    return {identity: list(claims.values()) for identity, claims in groups.items()}


def _claim(kind: str, record: Json) -> Json:
    return {"kind": kind, "record": record}


def _conflict(kind: str, claims: list[Json]) -> Json:
    return {"kind": kind, "claims": sorted(claims, key=contract.canonical_bytes)}


def _reference(kind: str, record: Json, fields: tuple[str, ...], attempt_ids: list[str]) -> Json:
    return {"kind": kind, "reference": {field: record[field] for field in fields},
            "attempt_ids": attempt_ids, "costs": record["costs"]}


def _sums(cost_lists: Iterable[list[Json]]) -> dict[Basis, Fraction]:
    sums: dict[Basis, Fraction] = {}
    for costs in cost_lists:
        for cost in costs:
            if cost["value"] is not None:
                sums[_basis(cost)] = sums.get(_basis(cost), Fraction(0)) + _amount(cost["value"])
    return sums


def _known_bases(costs: list[Json]) -> set[Basis]:
    return {_basis(cost) for cost in costs if cost["value"] is not None}


def _explains(items: list[Json], subtotal: Json) -> bool:
    """Tell whether completely priced items add up to every known subtotal amount."""
    claimed = _sums([subtotal["costs"]])
    itemized = _sums(item["costs"] for item in items)
    return all(itemized.get(basis) == amount
               and all(basis in _known_bases(item["costs"]) for item in items)
               for basis, amount in claimed.items())


def _is_within(attempt_id: str, ancestor: str, parents: Parents) -> bool:
    current: str | None = attempt_id
    while current is not None and current != ancestor:
        current = parents[current]
    return current == ancestor


def _overlap_groups(subtotals: list[Json]) -> list[list[Json]]:
    """Join subtotals that share a covered response, directly or through others."""
    groups: list[tuple[set[tuple[str, ...]], list[Json]]] = []
    for subtotal in subtotals:
        keys, members = set(_covered_keys(subtotal)), [subtotal]
        separate = []
        for group in groups:
            if keys & group[0]:
                keys |= group[0]
                members += group[1]
            else:
                separate.append(group)
        groups = [*separate, (keys, members)]
    return [members for _, members in groups]


def _classify_subtotals(subtotals: list[Json], responses: dict[Any, list[Json]],
                        parents: Parents
                        ) -> tuple[list[Json], list[Json], list[tuple[str, list[Json]]]]:
    """Split subtotals with a verified breakdown into inclusive, lone and disputed ones."""
    inclusive: list[Json] = []
    disputes: list[tuple[str, list[Json]]] = []
    partly_itemized: list[Json] = []
    for subtotal in subtotals:
        claims = [responses.get(key, []) for key in _covered_keys(subtotal)]
        if not all(claims):
            partly_itemized.append(subtotal)
        elif any(len(items) > 1 for items in claims):
            disputes.append(("subtotal_overlap", [subtotal]))
        elif not all(_is_within(items[0]["attempt_id"], subtotal["attempt_id"], parents)
                     for items in claims):
            disputes.append(("subtotal_scope", [subtotal]))
        elif not _explains([items[0] for items in claims], subtotal):
            disputes.append(("subtotal_mismatch", [subtotal]))
        else:
            inclusive.append(subtotal)
    aggregates: list[Json] = []
    for members in _overlap_groups(partly_itemized):
        if len(members) == 1 and responses.keys().isdisjoint(_covered_keys(members[0])):
            aggregates += members
        else:
            disputes.append(("subtotal_overlap", members))
    return inclusive, aggregates, disputes


def _reconcile_itemized(envelope: Json) -> tuple[list[Json], list[Json], list[Json]]:
    """Return expense references, inclusive subtotals and conflicts of responses."""
    responses = _distinct_claims(envelope["responses"], _RESPONSE_KEY)
    subtotal_claims = _distinct_claims(envelope["subtotals"], ("subtotal_id",)).values()
    conflicts = [_conflict(kind, [_claim(name, item) for item in claims])
                 for kind, name, groups in (("response_identity", "response", responses.values()),
                                            ("subtotal_identity", "subtotal", subtotal_claims))
                 for claims in groups if len(claims) > 1]
    counted = {key: claims[0] for key, claims in responses.items() if len(claims) == 1}
    subtotals = [claims[0] for claims in subtotal_claims if len(claims) == 1]
    verified = [item for item in subtotals if item["coverage"]["value"] is not None]
    parents = _parents(envelope["expected_attempts"] + envelope["observed_attempts"])
    inclusive, aggregates, disputes = _classify_subtotals(verified, responses, parents)

    disputed_keys: set[tuple[str, ...]] = set()
    disputed_aggregates: set[str] = set()
    for kind, members in disputes:
        keys = {key for item in members for key in _covered_keys(item)} & responses.keys()
        disputed_keys |= keys
        conflicts.append(_conflict(kind, [
            *(_claim("subtotal", item) for item in members),
            *(_claim("response", item) for key in keys for item in responses[key])]))

    # A subtotal without a breakdown may include any expense at or below its attempt.
    for subtotal in subtotals:
        if subtotal["coverage"]["value"] is not None:
            continue
        items = {key: item for key, item in counted.items()
                 if _is_within(item["attempt_id"], subtotal["attempt_id"], parents)}
        nested = [item for item in aggregates
                  if _is_within(item["attempt_id"], subtotal["attempt_id"], parents)]
        disputed_keys |= items.keys()
        disputed_aggregates |= {item["subtotal_id"] for item in nested}
        conflicts.append(_conflict("subtotal_breakdown_unknown", [
            *(_claim("subtotal", item) for item in [subtotal, *nested]),
            *(_claim("response", item) for item in items.values())]))

    references = [_reference("response", item, _RESPONSE_KEY, [item["attempt_id"]])
                  for key, item in counted.items() if key not in disputed_keys]
    references += [_reference("aggregate", item, ("subtotal_id",), [item["attempt_id"]])
                   for item in aggregates if item["subtotal_id"] not in disputed_aggregates]
    return references, inclusive, conflicts


def _reconcile_shared(expenses: list[Json]) -> tuple[list[Json], list[Json]]:
    """Return references and conflicts of expenses shared between attempts."""
    references, conflicts = [], []
    for claims in _distinct_claims(expenses, ("expense_id",)).values():
        if len(claims) > 1:
            kind = "expense_identity"
        elif sum(_share(item["share"]) for item in claims[0]["coverage"]) != 1:
            kind = "expense_shares"
        else:
            references.append(_reference("shared_expense", claims[0], ("expense_id",),
                                         _covered_attempts(claims[0])))
            continue
        conflicts.append(_conflict(kind, [_claim("shared_expense", item) for item in claims]))
    return references, conflicts


def _attempt_conflicts(expected: dict[str, Json], observed: dict[str, Json]) -> list[Json]:
    return [_conflict("attempt_identity", [_claim("expected_attempt", expected[identifier]),
                                           _claim("observed_attempt", observed[identifier])])
            for identifier in expected.keys() & observed.keys()
            if any(expected[identifier][field] != observed[identifier][field]
                   for field in _ATTEMPT_FIELDS)]


def _unpriced_attempts(observed: Iterable[str], references: list[Json],
                       inclusive: list[Json]) -> list[str]:
    """List attempts without expenses or with one that lacks an amount in a basis in use.

    An inclusive subtotal with a known amount shows that the expenses of its attempt are
    itemized. It adds nothing to the totals, so its own amounts create no gap.
    """
    bases = {_basis(cost) for item in references for cost in item["costs"]}
    covered = {item["attempt_id"] for item in inclusive if _known_bases(item["costs"])}
    incomplete: set[str] = set()
    for item in references:
        covered.update(item["attempt_ids"])
        if not bases or _known_bases(item["costs"]) != bases:
            incomplete.update(item["attempt_ids"])
    return sorted(identifier for identifier in observed
                  if identifier in incomplete or identifier not in covered)


def reconcile_expenses(envelope: Any) -> Json:
    """Count every distinct expense once and expose each gap and conflict."""
    validate_delivery(envelope)
    expected = {item["attempt_id"]: item for item in envelope["expected_attempts"]}
    observed = {item["attempt_id"]: item for item in envelope["observed_attempts"]}
    references, inclusive, conflicts = _reconcile_itemized(envelope)
    shared_references, shared_conflicts = _reconcile_shared(envelope["shared_expenses"])
    references += shared_references
    conflicts += shared_conflicts + _attempt_conflicts(expected, observed)

    missing = sorted(expected.keys() - observed.keys())
    unexpected = sorted(observed.keys() - expected.keys())
    unpriced = _unpriced_attempts(observed, references, inclusive)
    attempted = {item["result_id"] for item in [*expected.values(), *observed.values()]}
    unattempted = sorted({item["result_id"] for item in envelope["assignments"]} - attempted)
    totals = _sums(item["costs"] for item in references)
    return {
        "totals": [{"basis": basis, "unit": unit, "amount": outcomes._ratio_text(amount, 1)}
                   for (basis, unit), amount in sorted(totals.items())],
        "expected_attempt_ids": sorted(expected),
        "observed_attempt_ids": sorted(observed),
        "missing_attempt_ids": missing,
        "unexpected_attempt_ids": unexpected,
        "unpriced_attempt_ids": unpriced,
        "unattempted_result_ids": unattempted,
        "conflicts": sorted(conflicts, key=contract.canonical_bytes),
        "excluded_subtotal_ids": sorted(item["subtotal_id"] for item in inclusive),
        "expense_references": sorted(references, key=contract.canonical_bytes),
        "comparable": bool(expected) and not (missing or unexpected or unpriced or unattempted
                                              or conflicts),
    }


# Acceptance decisions

def _obligation_key(revision: Json) -> tuple[str, str]:
    return revision["result_id"], revision["obligation_id"]


def _applies(revision: Json, envelope: Json, contracts: dict[str, str | None]) -> bool:
    """Tell whether a revision can decide its obligation at the cutoff.

    Acceptance and rejection hold only for the object they examined. A withdrawal or a
    dispute follows the result to later objects until a higher sequence settles it.
    """
    return (contract._instant(revision["observed_at"]) <= contract._instant(envelope["cutoff"])
            and revision["contract"] == contracts[revision["result_id"]]
            and (revision["decision"] not in ("accepted", "rejected")
                 or revision["delivery_revision"] == envelope["delivery_revision"]))


def _is_verified(record: Json, verify: Callable[[Json], bool]) -> bool:
    verified = verify(dict(record))
    if not isinstance(verified, bool):
        raise ValueError("a verifier must return a boolean")
    return verified


def _decide(result_id: str, obligation_id: str, revisions: list[Json]) -> Json:
    """Settle one obligation by the highest sequence among its verified revisions."""
    latest = max((item["sequence"] for item in revisions), default=None)
    deciding = [item for item in revisions if item["sequence"] == latest]
    if not deciding:
        state, reason = "unresolved", "decision_absent"
    elif len(deciding) > 1:
        state, reason = "unresolved", "decision_conflict"
    else:
        state, reason = _DECISION_STATES[deciding[0]["decision"]]
    return {"result_id": result_id, "obligation_id": obligation_id, "state": state,
            "reason": reason, "revisions": deciding}


def resolve_decisions(envelope: Any, verify_decision: Callable[[Json], bool]) -> Json:
    """Settle every required obligation and classify each result once.

    The caller's verifier alone judges whether a revision is authentic, authorized and
    independent of the work. It must return False for a self review, because nothing here
    can recognize one. Its exceptions propagate: ignoring a reopening that could not be
    verified would restore an older acceptance.
    """
    validate_delivery(envelope)
    if not callable(verify_decision):
        raise ValueError("a decision verifier is required")
    contracts = {item["result_id"]: item.get("contract") for item in envelope["assignments"]}
    distinct = {contract.canonical_bytes(item): item
                for item in envelope.get("quality_revisions", [])}
    verified: dict[tuple[str, str], list[Json]] = {}
    for _, revision in sorted(distinct.items()):
        if _applies(revision, envelope, contracts) and _is_verified(revision, verify_decision):
            verified.setdefault(_obligation_key(revision), []).append(revision)

    results: dict[str, list[str]] = {
        state: [] for state in ("reopened", "unresolved", "rejected", "accepted")}
    decisions: list[Json] = []
    for assignment in sorted(envelope["assignments"], key=lambda item: item["result_id"]):
        result_id = assignment["result_id"]
        settled = [_decide(result_id, obligation, verified.get((result_id, obligation), []))
                   for obligation in sorted(assignment["required_obligation_ids"])]
        states = {item["state"] for item in settled}
        # The first state present decides, so acceptance needs every obligation accepted.
        results[next(state for state in results if state in states)].append(result_id)
        decisions += settled
    return {**{f"{state}_result_ids": identifiers for state, identifiers in results.items()},
            "decisions": decisions}


# Price per accepted result

def _has_inventory_gap(expenses: Json) -> bool:
    """Tell whether expenses of any basis may be missing or disputed."""
    itemized = {identifier for item in expenses["expense_references"]
                for identifier in item["attempt_ids"]}
    return bool(expenses["missing_attempt_ids"] or expenses["unexpected_attempt_ids"]
                or expenses["unattempted_result_ids"] or expenses["conflicts"]
                or set(expenses["unpriced_attempt_ids"]) - itemized)


def price_results(expenses: Json, decisions: Json) -> list[Json]:
    """Divide each reconciled total by the accepted results or say why no price exists."""
    totals = {(item["basis"], item["unit"]): item["amount"] for item in expenses["totals"]}
    cost_lists = [item["costs"] for item in expenses["expense_references"]]
    conflicting = [claim["record"].get("costs", []) for item in expenses["conflicts"]
                   for claim in item["claims"]]
    accepted_count = len(decisions["accepted_result_ids"])
    shared_reasons = {item["reason"] for item in decisions["decisions"]} - {None}
    if not accepted_count:
        shared_reasons.add("no_accepted_results")
    if _has_inventory_gap(expenses):
        shared_reasons.add("incomplete_costs")

    prices = []
    for basis, unit in sorted({_basis(cost) for costs in cost_lists + conflicting
                               for cost in costs}):
        reasons = set(shared_reasons)
        if any((basis, unit) not in _known_bases(costs) for costs in cost_lists):
            reasons.add("incomplete_costs")
        amount = totals.get((basis, unit))
        prices.append({
            "basis": basis, "unit": unit, "known_amount": amount,
            "accepted_count": accepted_count,
            "price": None if reasons else outcomes._ratio_text(_amount(amount), accepted_count),
            "reasons": sorted(reasons)})
    return prices


# Coverage of the frozen inventory

class _Finding(NamedTuple):
    """States, reasons and evidence digests found for one flag. An empty one is complete."""
    states: frozenset[str] = frozenset()
    reasons: frozenset[str] = frozenset()
    evidence: frozenset[str] = frozenset()


_Claims = dict[tuple[str, str | None], list[Json]]


class _Facts(NamedTuple):
    """Everything that the parts of one report are derived from."""
    envelope: Json
    expenses: Json
    decisions: Json
    claims: _Claims
    assigned: list[str]
    attempts: dict[str, set[str]]
    active_attempts: set[str]
    nonstarts: set[str]
    refuted_nonstarts: set[str]
    deviations: list[Json]


def _verified_claims(envelope: Json, verify_evidence: Callable[[Json], bool] | None) -> _Claims:
    """Group the claims observed by the cutoff that the caller's verifier confirms.

    The key is the subject and the result ID, or None for a claim about the whole delivery.
    """
    claims: _Claims = {}
    if verify_evidence is None:
        return claims
    if not callable(verify_evidence):
        raise ValueError("an evidence verifier must be callable")
    distinct = {contract.canonical_bytes(item): item
                for item in envelope.get("coverage_evidence", [])}
    cutoff = contract._instant(envelope["cutoff"])
    for _, claim in sorted(distinct.items()):
        if (contract._instant(claim["observed_at"]) <= cutoff
                and _is_verified(claim, verify_evidence)):
            claims.setdefault((claim["subject"], claim.get("result_id")), []).append(claim)
    return claims


def _expense_records(envelope: Json) -> list[tuple[str, list[str]]]:
    """List the kind and the attempts of every recorded expense, disputed ones included."""
    return [*(("response", [item["attempt_id"]]) for item in envelope["responses"]),
            *(("subtotal", [item["attempt_id"]]) for item in envelope["subtotals"]),
            *(("shared_expense", _covered_attempts(item)) for item in envelope["shared_expenses"])]


def _plan(assignment: Json) -> Json:
    missing = {"value": None, "reason": "plan_not_recorded"}
    plan = assignment.get("planned", {})
    return {field: _observation(plan.get(field, missing)) for field in _PLAN_FIELDS}


def _observation(value: Json) -> Json:
    return {"value": value["value"], "reason": value["reason"]}


def _model_deviations(envelope: Json) -> list[Json]:
    """List attempts whose actual model is unknown or differs from the known planned one."""
    plans = {item["result_id"]: _plan(item)["model"]["value"] for item in envelope["assignments"]}
    rows = [{"attempt_id": item["attempt_id"], "result_id": item["result_id"],
             "planned": plans[item["result_id"]], "actual": _observation(item["model"])}
            for item in envelope["observed_attempts"] if plans.get(item["result_id"]) is not None
            and item["model"]["value"] != plans[item["result_id"]]]
    return sorted(rows, key=lambda item: item["attempt_id"])


def _with_ancestors(envelope: Json, attempt_ids: Iterable[str]) -> set[str]:
    """Add every ancestor that the frozen or the observed attempt list names."""
    parents: dict[str, set[str]] = defaultdict(set)
    for item in envelope["expected_attempts"] + envelope["observed_attempts"]:
        parents[item["attempt_id"]].update({item["parent_attempt_id"]} - {None})
    found = set(attempt_ids)
    pending = list(found)
    while pending:
        added = parents[pending.pop()] - found
        found |= added
        pending += added
    return found


def _collect_facts(envelope: Json, decisions: Json, claims: _Claims) -> _Facts:
    attempts: dict[str, set[str]] = {item["result_id"]: set() for item in envelope["assignments"]}
    assigned = sorted(attempts)
    for item in envelope["expected_attempts"] + envelope["observed_attempts"]:
        attempts.setdefault(item["result_id"], set()).add(item["attempt_id"])
    active = {item["attempt_id"] for item in envelope["observed_attempts"]}
    active.update(identifier for _, identifiers in _expense_records(envelope)
                  for identifier in identifiers)
    states = {result_id: {claim["state"] for claim in claims.get(("no_work", result_id), [])}
              for result_id in assigned}
    accepted = {item["result_id"] for item in decisions["decisions"] if item["state"] == "accepted"}
    waiting = {item["attempt_id"] for item in envelope.get("waits", [])}
    traces = _with_ancestors(envelope, active | waiting)
    # One complete claim can be refuted, but only undisputed ones prove a nonstart.
    refuted = {item for item in assigned if "complete" in states[item]
               and (item in accepted or attempts[item] & traces)}
    proven = {item for item in assigned if states[item] == {"complete"}}
    return _Facts(envelope, reconcile_expenses(envelope), decisions, claims, assigned, attempts,
                  active, proven - refuted, refuted, _model_deviations(envelope))


def _unexplained_missing(facts: _Facts) -> list[str]:
    explained = {identifier for result_id in facts.nonstarts
                 for identifier in facts.attempts[result_id]}
    return [item for item in facts.expenses["missing_attempt_ids"] if item not in explained]


def _single_claim_responses(envelope: Json) -> tuple[list[Json], int]:
    """Return every undisputed response once and the number of disputed response IDs."""
    groups = _distinct_claims(envelope["responses"], _RESPONSE_KEY).values()
    single = [claims[0] for claims in groups if len(claims) == 1]
    return single, len(groups) - len(single)


def _resource_names(envelope: Json) -> set[str]:
    return {name for item in envelope["responses"] for name in item["usage"]}


def _is_measured(response: Json, name: str) -> bool:
    return name in response["usage"] and response["usage"][name]["value"] is not None


def _attempt_marks(facts: _Facts) -> Iterable[tuple[str, str, Iterable[str]]]:
    """Yield a flag and a reason with the attempts that they concern."""
    view, envelope = facts.expenses, facts.envelope
    for flag in ("inventory", "usage", "attribution", "exposure"):
        yield flag, "attempt_missing", _unexplained_missing(facts)
    yield "inventory", "attempt_unexpected", view["unexpected_attempt_ids"]
    yield "inventory", "attempt_status_unknown", _open_attempts(envelope)
    for conflict in view["conflicts"]:
        reason, flags = (("attempt_conflict", ("inventory", "attribution"))
                         if conflict["kind"] == "attempt_identity"
                         else ("expense_conflict", ("usage", "attribution")))
        for flag in flags:
            yield flag, reason, _conflict_attempts(conflict)
    names = _resource_names(envelope)
    for item in envelope["responses"]:
        if not item["usage"] or not all(_is_measured(item, name) for name in names):
            yield "usage", "usage_count_unknown", [item["attempt_id"]]
    for item in view["expense_references"]:
        if item["kind"] == "aggregate":
            yield "usage", "usage_not_itemized", item["attempt_ids"]
            yield "attribution", "aggregate_only", item["attempt_ids"]
    kinds: dict[str, set[str]] = defaultdict(set)
    for kind, identifiers in _expense_records(envelope):
        for identifier in identifiers:
            kinds[identifier].add(kind)
    observed = view["observed_attempt_ids"]
    yield "usage", "shared_expense_only", [
        item for item in observed if kinds[item] == {"shared_expense"}]
    yield "attribution", "expense_absent", [item for item in observed if not kinds[item]]


def _open_attempts(envelope: Json) -> list[str]:
    return sorted(item["attempt_id"] for item in envelope["observed_attempts"]
                  if item["status"]["value"] is None)


def _claim_attempts(claim: Json) -> list[str]:
    record = claim["record"]
    return _covered_attempts(record) if claim["kind"] == "shared_expense" else [
        record["attempt_id"]]


def _conflict_attempts(conflict: Json) -> list[str]:
    return [item for claim in conflict["claims"] for item in _claim_attempts(claim)]


def _finding(table: dict[str, str], reasons: Iterable[str]) -> _Finding:
    found = frozenset(reasons)
    return _Finding(frozenset(table[reason] for reason in found), found)


def _merged(findings: Iterable[_Finding]) -> _Finding:
    items = list(findings)
    return _Finding(*(frozenset().union(*(item[index] for item in items)) for index in range(3)))


def _claim_finding(claims: _Claims, subject: str, result_id: str | None) -> _Finding:
    """Combine the claims for one assignment, or only delivery-wide ones without an ID."""
    applicable = [item for key in {None, result_id} for item in claims.get((subject, key), [])]
    if not applicable:
        return _finding(_FLAG_REASONS[subject], [f"{subject}_unproven"])
    return _Finding(frozenset(item["state"] for item in applicable),
                    frozenset(item["reason"] for item in applicable) - {None},
                    frozenset(item["evidence_digest"] for item in applicable))


def _result_reasons(facts: _Facts) -> dict[tuple[str, str], set[str]]:
    """Collect the derived reasons of every flag, keyed by result ID and flag."""
    marks: dict[tuple[str, str], set[str]] = defaultdict(set)
    for flag, reason, identifiers in _attempt_marks(facts):
        for identifier in identifiers:
            marks[identifier, flag].add(reason)
    reasons: dict[tuple[str, str], set[str]] = defaultdict(set)
    for result_id, identifiers in facts.attempts.items():
        for flag in _FLAG_REASONS:
            reasons[result_id, flag].update(*(marks[item, flag] for item in identifiers))
    for result_id in set(facts.expenses["unattempted_result_ids"]) - facts.nonstarts:
        for flag in ("inventory", "usage", "attribution", "exposure"):
            reasons[result_id, flag].add("assignment_unattempted")
    for result_id in facts.refuted_nonstarts:
        reasons[result_id, "inventory"].add("nonstart_contradicted")
    for item in facts.deviations:
        reasons[item["result_id"], "exposure"].add(
            "model_unknown" if item["actual"]["value"] is None else "model_deviation")
    return reasons


def _result_findings(facts: _Facts) -> dict[str, dict[str, _Finding]]:
    """Judge every flag for each result, unlisted ones included."""
    reasons = _result_reasons(facts)
    evidence: dict[str, set[str]] = defaultdict(set)
    for item in facts.decisions["decisions"]:
        reasons[item["result_id"], "decisions"].update({item["reason"]} - {None})
        evidence[item["result_id"]].update(_decision_evidence(item))
    findings: dict[str, dict[str, _Finding]] = {}
    for result_id in facts.attempts:
        flags = {}
        for flag, table in _FLAG_REASONS.items():
            found = reasons[result_id, flag]
            claimed = _Finding(evidence=frozenset(evidence[result_id] if flag == "decisions"
                                                  else ()))
            if flag in _CLAIM_FLAGS:
                claimed = _claim_finding(facts.claims, flag, result_id)
                if claimed.states == {"complete"}:
                    # A verified claim settles whether such an attempt had own responses.
                    found = found - {"shared_expense_only"}
            flags[flag] = _merged([_finding(table, found), claimed])
        findings[result_id] = flags
    return findings


def _decision_evidence(decision: Json) -> list[str]:
    return sorted({item["evidence_digest"] for item in decision["revisions"]})


def _delivery_findings(facts: _Facts, findings: dict[str, dict[str, _Finding]]
                       ) -> dict[str, _Finding]:
    """Combine all results. Only a delivery-wide claim proves the assignment list itself."""
    combined = {}
    for flag, table in _FLAG_REASONS.items():
        parts = [flags[flag] for flags in findings.values()]
        if flag == "inventory" or (flag in _CLAIM_FLAGS and not findings):
            parts.append(_claim_finding(facts.claims, flag, None))
        if flag == "inventory" and len(findings) > len(facts.assigned):
            parts.append(_finding(table, ["assignment_unlisted"]))
        if not facts.assigned:
            parts.append(_finding(table, ["no_assignments"]))
        combined[flag] = _merged(parts)
    return combined


def _valuation_findings(facts: _Facts, bases: list[Basis]) -> dict[str, dict[Basis, _Finding]]:
    """Judge for each result and price basis whether every expense has an amount."""
    view = facts.expenses
    shared: dict[str, set[str]] = defaultdict(set)
    for identifier in _unexplained_missing(facts):
        shared[identifier].add("attempt_missing")
    for conflict in view["conflicts"]:
        if conflict["kind"] != "attempt_identity":
            for identifier in _conflict_attempts(conflict):
                shared[identifier].add("expense_conflict")
    itemized = {item for reference in view["expense_references"]
                for item in reference["attempt_ids"]}
    for identifier in set(view["unpriced_attempt_ids"]) - itemized:
        shared[identifier].add("price_missing")
    unpriced: dict[Basis, set[str]] = {
        basis: {item for reference in view["expense_references"]
                if basis not in _known_bases(reference["costs"])
                for item in reference["attempt_ids"]} for basis in bases}
    unattempted = set(view["unattempted_result_ids"]) - facts.nonstarts
    findings: dict[str, dict[Basis, _Finding]] = {}
    for result_id, identifiers in facts.attempts.items():
        common = set().union(*(shared[item] for item in identifiers))
        common |= {"assignment_unattempted"} if result_id in unattempted else set()
        findings[result_id] = {
            basis: _finding(_VALUATION_REASONS, common | (
                {"price_missing"} if identifiers & unpriced[basis] else set()))
            for basis in bases}
    return findings


def _state(finding: _Finding) -> str:
    return max(finding.states, key=_SEVERITY.__getitem__, default="complete")


def _coverage_entry(facts: _Facts, flags: dict[str, _Finding],
                    valuation: dict[Basis, _Finding]) -> Json:
    inapplicable = facts.envelope.get("inapplicable_flags", [])
    return {"flags": {flag: {"state": _state(item), "applicable": flag not in inapplicable,
                             "reasons": sorted(item.reasons), "evidence": sorted(item.evidence)}
                      for flag, item in flags.items()},
            "valuation": [{"basis": basis, "unit": unit, "state": _state(item),
                           "reasons": sorted(item.reasons)}
                          for (basis, unit), item in valuation.items()]}


def _coverage(facts: _Facts, bases: list[Basis]) -> Json:
    flags, valuation = _result_findings(facts), _valuation_findings(facts, bases)
    combined = {basis: _merged(item[basis] for item in valuation.values()) for basis in bases}
    return {"delivery": _coverage_entry(facts, _delivery_findings(facts, flags), combined),
            "assignments": [{"result_id": item, **_coverage_entry(facts, flags[item],
                                                                  valuation[item])}
                            for item in facts.assigned]}


# Parts of the report

def _members(identifiers: Iterable[str]) -> Json:
    found = sorted(identifiers)
    return {"ids": found, "count": len(found)}


def _result_sets(facts: _Facts) -> dict[str, set[str]]:
    statuses: dict[str, set[str | None]] = defaultdict(set)
    for item in facts.envelope["observed_attempts"]:
        statuses[item["result_id"]].add(item["status"]["value"])
    view = facts.decisions
    return {"assigned": set(facts.assigned),
            "started": {item for item in facts.assigned
                        if facts.attempts[item] & facts.active_attempts},
            "observed": {item for item in facts.assigned if item in statuses},
            "quality_resolved": {*view["accepted_result_ids"], *view["rejected_result_ids"]},
            "accepted": set(view["accepted_result_ids"]),
            "cancelled": {item for item in facts.assigned
                          if "cancelled" in statuses.get(item, ())},
            "interrupted": {item for item in facts.assigned
                            if _INTERRUPTED & statuses.get(item, set())},
            "reopened": set(view["reopened_result_ids"]), "nonstart": facts.nonstarts}


def _priced_sets(coverage: Json, observed: Iterable[str]) -> list[tuple[Basis, set[str]]]:
    """List for each price basis the observed results whose expenses all have an amount."""
    seen = set(observed)
    return [(_basis(row), {item["result_id"] for item in coverage["assignments"]
                           if item["valuation"][index]["state"] == "complete"} & seen)
            for index, row in enumerate(coverage["delivery"]["valuation"])]


def _populations(sets: dict[str, set[str]], priced: list[tuple[Basis, set[str]]],
                 group: set[str]) -> Json:
    return {**{name: _members(sets[name] & group) for name in _MEMBER_SETS},
            "priced": [{"basis": basis, "unit": unit, **_members(found & group)}
                       for (basis, unit), found in priced]}


def _groups(facts: _Facts, sets: dict[str, set[str]],
            priced: list[tuple[Basis, set[str]]]) -> list[Json]:
    plans: dict[bytes, tuple[Json, set[str]]] = {}
    for item in facts.envelope["assignments"]:
        plan = _plan(item)
        plans.setdefault(contract.canonical_bytes(plan), (plan, set()))[1].add(item["result_id"])
    return [{"planned": plan, "populations": _populations(sets, priced, group)}
            for _, (plan, group) in sorted(plans.items(), key=lambda item: item[0])]


def _public_conflict(conflict: Json) -> Json:
    """Show the identity, attempts and amounts of every claim without its other content."""
    return {"kind": conflict["kind"], "claims": [
        {"kind": item["kind"],
         "reference": {field: item["record"][field] for field in _CLAIM_REFERENCES[item["kind"]]
                       if item["record"][field] is not None},
         "attempt_ids": _claim_attempts(item),
         "costs": [{field: cost[field] for field in ("basis", "unit", "value", "reason")}
                   for cost in item["record"].get("costs", [])]} for item in conflict["claims"]]}


def _resources(envelope: Json) -> list[Json]:
    responses, disputed = _single_claim_responses(envelope)
    rows = []
    for name in sorted(_resource_names(envelope)):
        counts = [item["usage"][name]["value"] for item in responses if _is_measured(item, name)]
        rows.append({"resource": name, "known_total": sum(counts),
                     "unmeasured_response_count": len(responses) - len(counts) + disputed})
    return rows


def _wait_union(waits: list[Json] | None) -> Json:
    """Measure the time covered by waits, only when one known clock measured all of them."""
    def unknown(reason: str) -> Json:
        return {"value": None, "reason": reason}

    if waits is None:
        return unknown("waits_not_recorded")
    if not waits:
        return {"value": 0, "reason": None}
    clocks = {item["clock"]["value"] for item in waits}
    if None in clocks:
        return unknown("clock_unknown")
    if len(clocks) > 1:
        return unknown("clock_mismatch")
    # No wait can have this ID, because an identifier contains no space.
    window = {"id": "all waits", "clock": clocks.pop(),
              "start_ms": min(item["start_ms"] for item in waits),
              "end_ms": max(item["end_ms"] for item in waits)}
    union = duration.analyze_intervals(window, [
        {**item, "id": item["wait_id"], "parent_id": window["id"], "clock": window["clock"]}
        for item in waits], complete=True)["coverage_ms"]
    return unknown("wait_conflict") if union is None else {"value": union, "reason": None}


def _sorted_lists(value: Any) -> Any:
    """Sort every list, because no list of the envelope has a meaningful order."""
    if isinstance(value, dict):
        return {key: _sorted_lists(item) for key, item in value.items()}
    if isinstance(value, list):
        return sorted(map(_sorted_lists, value), key=contract.canonical_bytes)
    return value


# Rules that the report builder and its validator share

def _input_gaps(facts: _Facts) -> dict[str, list[str] | None]:
    """Name the gaps that only the inputs show. None means that the gap is absent."""
    envelope = facts.envelope
    lint = envelope.get("lint_snapshot", {"value": None})["value"]
    late = contract._instant(envelope["observation_end"]) > contract._instant(envelope["cutoff"])
    return {"attempt_missing": _unexplained_missing(facts) or None,
            "attempt_status_unknown": _open_attempts(envelope) or None,
            "observation_after_cutoff": [] if late else None,
            "lint_unstable": [] if lint == "unstable" else None,
            "lint_unknown": [] if lint is None else None,
            "nonstart_contradicted": sorted(facts.refuted_nonstarts) or None}


def _report_gaps(report: Json) -> dict[str, list[str] | None]:
    """Name the gaps that the other parts of a report show."""
    populations, attempts = report["populations"], report["attempts"]
    delivery = report["coverage"]["delivery"]
    states = {flag: item["state"] for flag, item in delivery["flags"].items()
              if item["applicable"]}
    states["valuation"] = max((item["state"] for item in delivery["valuation"]),
                              key=_SEVERITY.__getitem__, default="complete")
    nonstarts = set(populations["nonstart"]["ids"])
    return {
        "no_assignments": None if populations["assigned"]["ids"] else [],
        "assignment_unattempted": [item for item in attempts["unattempted_result_ids"]
                                   if item not in nonstarts] or None,
        "assignment_unlisted": attempts["unassigned_result_ids"] or None,
        "attempt_unexpected": attempts["unexpected_attempt_ids"] or None,
        "expense_conflict": sorted({item["kind"] for item in report["conflicts"]}) or None,
        "price_missing": attempts["unpriced_attempt_ids"] or None,
        "no_price_basis": None if report["prices"] else [],
        "decision_unresolved": sorted({item["result_id"] for item in report["decisions"]
                                       if item["reason"] is not None}) or None,
        **{f"coverage_{state}": sorted(flag for flag, found in states.items()
                                       if found == state) or None
           for state in ("incomplete", "unknown")}}


def _coverage_price_reasons(gaps: Iterable[str], flags: Json) -> set[str]:
    """Tell why the known expenses are not proven to be all expenses up to the cutoff."""
    reasons = set(_PRICE_GAPS.intersection(gaps))
    for flag in ("inventory", "usage"):
        if not (contract.MEASUREMENT_REASONS | {f"{flag}_unproven"}).isdisjoint(
                flags[flag]["reasons"]):
            reasons.add(f"{flag}_unproven")
    return reasons


def _is_comparable(status: str, prices: list[Json]) -> bool:
    return (status == "complete" and bool(prices)
            and all(item["price"] is not None for item in prices))


# Report

def _report_prices(facts: _Facts) -> list[Json]:
    """Price the results with every proven nonstart counted as zero."""
    view = dict(facts.expenses, missing_attempt_ids=_unexplained_missing(facts),
                unattempted_result_ids=[item for item in facts.expenses["unattempted_result_ids"]
                                        if item not in facts.nonstarts])
    return price_results(view, facts.decisions)


def _withhold(row: Json, reasons: set[str]) -> Json:
    combined = sorted({*row["reasons"], *reasons})
    return dict(row, price=None if combined else row["price"], reasons=combined)


def _describe(facts: _Facts) -> Json:
    """Build every part of the report that does not depend on its gaps."""
    envelope, view = facts.envelope, facts.expenses
    prices = _report_prices(facts)
    coverage = _coverage(facts, [_basis(item) for item in prices])
    sets = _result_sets(facts)
    priced = _priced_sets(coverage, sets["observed"])
    return {
        "schema_version": 1, "kind": "delivery_report",
        **{field: envelope[field] for field in _KEY_FIELDS},
        "input_digest": contract.content_id(_sorted_lists(envelope)),
        "populations": _populations(sets, priced, sets["assigned"]),
        "groups": _groups(facts, sets, priced), "model_deviations": facts.deviations,
        "coverage": coverage,
        "attempts": {**{name: view[name] for name in _ATTEMPT_SETS},
                     "unassigned_result_ids": sorted(facts.attempts.keys() - sets["assigned"])},
        "totals": view["totals"], "prices": prices,
        "conflicts": [_public_conflict(item) for item in view["conflicts"]],
        "excluded_subtotal_ids": view["excluded_subtotal_ids"],
        "resources": _resources(envelope), "wait_union_ms": _wait_union(envelope.get("waits")),
        "decisions": [{**{field: item[field] for field in
                          ("result_id", "obligation_id", "state", "reason")},
                       "evidence": _decision_evidence(item)}
                      for item in facts.decisions["decisions"]]}


def build_report(envelope: Any, verify_decision: Callable[[Json], bool],
                 verify_evidence: Callable[[Json], bool] | None = None) -> Json:
    """Report the coverage, known costs and prices of one delivery.

    The status is complete only without any named gap. A price is given only when its
    expenses are proven complete. The verifiers alone judge authenticity, authority and
    independence, and their exceptions propagate. Without an evidence verifier every
    coverage claim is ignored. The report shows no observation time, reviewer or role.
    """
    decisions = resolve_decisions(envelope, verify_decision)
    facts = _collect_facts(envelope, decisions, _verified_claims(envelope, verify_evidence))
    report = _describe(facts)
    gaps = {**_input_gaps(facts), **_report_gaps(report)}
    report["gaps"] = [{"kind": kind, "ids": list(identifiers)}
                      for kind, identifiers in sorted(gaps.items()) if identifiers is not None]
    kinds = [item["kind"] for item in report["gaps"]]
    reasons = _coverage_price_reasons(kinds, report["coverage"]["delivery"]["flags"])
    report["prices"] = [_withhold(item, reasons) for item in report["prices"]]
    report["status"] = "provisional" if kinds else "complete"
    report["comparable"] = _is_comparable(report["status"], report["prices"])
    return report


# Report validation

def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _validate_ids(value: Any) -> set[str]:
    for item in _records(value):
        contract._identifier(item)
    _require(value == sorted(set(value)), "IDs must be sorted and distinct")
    return set(value)


def _validate_digests(value: Any) -> None:
    for item in _records(value):
        contract._hash(item)
    _require(value == sorted(set(value)), "digests must be sorted and distinct")


def _validate_members(value: Json) -> set[str]:
    found = _validate_ids(value["ids"])
    _require(contract.validate_counter(value["count"]) == len(found), "wrong number of IDs")
    return found


def _validate_bases(rows: Any, fields: set[str]) -> list[Basis]:
    for row in _records(rows):
        contract._fields(row, {"basis", "unit", *fields})
        contract._identifier(row["basis"])
        contract._identifier(row["unit"])
    bases = [_basis(row) for row in rows]
    _require(bases == sorted(set(bases)), "price bases must be sorted and distinct")
    return bases


def _validate_population(value: Any) -> dict[Any, set[str]]:
    """Return the validated ID sets by name and, for priced results, by price basis."""
    contract._fields(value, {*_MEMBER_SETS, "priced"})
    sets: dict[Any, set[str]] = {}
    for name in _MEMBER_SETS:
        contract._fields(value[name], {"ids", "count"})
        sets[name] = _validate_members(value[name])
    _validate_bases(value["priced"], {"ids", "count"})
    sets.update({_basis(row): _validate_members(row) for row in value["priced"]})
    return sets


def _validate_populations(report: Json) -> None:
    sets = _validate_population(report["populations"])
    _require(all(found <= sets["assigned"] for found in sets.values())
             and sets["observed"] <= sets["started"]
             and sets["cancelled"] | sets["interrupted"] <= sets["observed"]
             and not sets["nonstart"] & sets["started"], "inconsistent populations")
    grouped: list[str] = []
    plans = []
    for group in _records(report["groups"]):
        contract._fields(group, {"planned", "populations"})
        _validate_plan(group["planned"])
        plans.append(contract.canonical_bytes(group["planned"]))
        found = _validate_population(group["populations"])
        _require(found.keys() == sets.keys() and bool(found["assigned"])
                 and all(found[name] == sets[name] & found["assigned"] for name in sets),
                 "a group differs from the population")
        grouped += found["assigned"]
    _require(plans == sorted(set(plans)) and sorted(grouped) == sorted(sets["assigned"]),
             "groups must divide the assignments")


def _validate_attempts_section(report: Json) -> None:
    attempts, assigned = report["attempts"], set(report["populations"]["assigned"]["ids"])
    contract._fields(attempts, {*_ATTEMPT_SETS, "unassigned_result_ids"})
    sets = {name: _validate_ids(value) for name, value in attempts.items()}
    planned, seen = sets["expected_attempt_ids"], sets["observed_attempt_ids"]
    _require(sets["missing_attempt_ids"] == planned - seen
             and sets["unexpected_attempt_ids"] == seen - planned
             and sets["unpriced_attempt_ids"] <= seen
             and sets["unattempted_result_ids"] <= assigned
             and not sets["unassigned_result_ids"] & assigned, "inconsistent attempts")
    _validate_deviations(report)


def _validate_deviations(report: Json) -> None:
    models = {result_id: group["planned"]["model"]["value"] for group in report["groups"]
              for result_id in group["populations"]["assigned"]["ids"]}
    rows = _records(report["model_deviations"])
    for row in rows:
        contract._fields(row, {"attempt_id", "result_id", "planned", "actual"})
        contract._identifier(row["planned"])
        if _is_known_observation(row["actual"]):
            contract._identifier(row["actual"]["value"])
        contract._identifier(row["result_id"])
        _require(models.get(row["result_id"]) == row["planned"] != row["actual"]["value"],
                 "not a model deviation")
    _require(_validate_ids([row["attempt_id"] for row in rows])
             <= set(report["attempts"]["observed_attempt_ids"]), "unobserved deviation")


def _validate_state(row: Json, table: dict[str, str], other_reasons: frozenset[str]) -> None:
    """Require the state that the reasons imply. Other reasons allow both weaker states."""
    reasons = _records(row["reasons"])
    for reason in reasons:
        contract._choice(reason, table.keys() | other_reasons)
    _require(reasons == sorted(set(reasons)), "reasons must be sorted and distinct")
    fixed = {table[reason] for reason in reasons if reason in table}
    if not reasons:
        allowed = {"complete"}
    elif "incomplete" in fixed:
        allowed = {"incomplete"}
    else:
        # The reason of a claim does not show whether the claim was unknown or incomplete.
        allowed = {"unknown"} if set(reasons) <= table.keys() else {"unknown", "incomplete"}
    contract._choice(row["state"], frozenset(allowed))


def _validate_entry(entry: Json, bases: list[Basis]) -> None:
    contract._fields(entry["flags"], set(_FLAG_REASONS))
    for flag, item in entry["flags"].items():
        contract._fields(item, {"state", "applicable", "reasons", "evidence"})
        _validate_state(item, _FLAG_REASONS[flag],
                        contract.MEASUREMENT_REASONS if flag in _CLAIM_FLAGS else frozenset())
        _validate_digests(item["evidence"])
        _require(type(item["applicable"]) is bool
                 and (item["applicable"] or flag in _OPTIONAL_FLAGS), "flag always applies")
        _require(item["state"] != "complete" or bool(item["evidence"]) or flag == "attribution",
                 "a complete flag requires evidence")
    _require(_validate_bases(entry["valuation"], {"state", "reasons"}) == bases,
             "a valuation requires every price basis")
    for item in entry["valuation"]:
        _validate_state(item, _VALUATION_REASONS, frozenset())


def _validate_rollup(total: Json, parts: list[Json], extras: set[str] | None) -> None:
    """Require that a delivery-wide row hides nothing that its assignments show.

    Expenses of unlisted results may weaken the row further. Then extras is None. Otherwise
    only the given reasons may add to those of the assignments.
    """
    for field in ("reasons", "evidence"):
        shown = {item for part in parts for item in part.get(field, [])}
        added = set(total.get(field, [])) - shown
        _require(shown <= set(total.get(field, [])), "a delivery row hides an assignment")
        _require(extras is None or added <= extras, "a delivery row shows an unexplained entry")
        if field == "reasons":
            worst = max([_SEVERITY[part["state"]] for part in parts]
                        + [_SEVERITY["unknown"]] * bool(added), default=0)
            _require(_SEVERITY[total["state"]] == worst
                     or extras is None and _SEVERITY[total["state"]] > worst,
                     "a delivery state differs from its assignments")


def _validate_coverage(report: Json) -> None:
    coverage = report["coverage"]
    contract._fields(coverage, {"delivery", "assignments"})
    bases = _validate_bases(report["populations"]["priced"], {"ids", "count"})
    delivery, rows = coverage["delivery"], _records(coverage["assignments"])
    contract._fields(delivery, {"flags", "valuation"})
    _validate_entry(delivery, bases)
    for row in rows:
        contract._fields(row, {"result_id", "flags", "valuation"})
        _validate_entry(row, bases)
    assigned = report["populations"]["assigned"]["ids"]
    _require([row["result_id"] for row in rows] == assigned, "coverage requires every assignment")
    is_open = not assigned or bool(report["attempts"]["unassigned_result_ids"])
    for flag, total in delivery["flags"].items():
        parts = [row["flags"][flag] for row in rows]
        _require(all(part["applicable"] == total["applicable"] for part in parts),
                 "a flag applies to all assignments or to none")
        extras = {"inventory_unproven"} if flag == "inventory" else set()
        _validate_rollup(total, parts, None if is_open else extras)
    for index, total in enumerate(delivery["valuation"]):
        _validate_rollup(total, [row["valuation"][index] for row in rows],
                         None if is_open else set())
    _validate_coverage_links(report)


def _validate_coverage_links(report: Json) -> None:
    """Require that priced results and model deviations match the coverage."""
    coverage = report["coverage"]
    priced = _priced_sets(coverage, report["populations"]["observed"]["ids"])
    _require([(_basis(row), set(row["ids"])) for row in report["populations"]["priced"]]
             == priced, "priced results differ from their valuation")
    for reason, is_known in (("model_deviation", True), ("model_unknown", False)):
        shown = {row["result_id"] for row in coverage["assignments"]
                 if reason in row["flags"]["exposure"]["reasons"]}
        _require(shown == {row["result_id"] for row in report["model_deviations"]
                           if (row["actual"]["value"] is not None) == is_known},
                 "exposure differs from the model deviations")


def _validate_decision(row: Any) -> None:
    contract._fields(row, {"result_id", "obligation_id", "state", "reason", "evidence"})
    contract._identifier(row["result_id"])
    contract._identifier(row["obligation_id"])
    contract._choice(row["state"], frozenset(_DECISION_REASONS))
    if row["reason"] is not None:
        contract._identifier(row["reason"])
    _require(row["reason"] in _DECISION_REASONS[row["state"]], "reason differs from state")
    _validate_digests(row["evidence"])
    _require(bool(row["evidence"]) == (row["reason"] != "decision_absent"),
             "a decision requires evidence")


def _validate_decisions(report: Json) -> None:
    states: dict[str, set[str]] = defaultdict(set)
    reasons: dict[str, set[str]] = defaultdict(set)
    evidence: dict[str, set[str]] = defaultdict(set)
    for row in _records(report["decisions"]):
        _validate_decision(row)
        states[row["result_id"]].add(row["state"])
        reasons[row["result_id"]].update({row["reason"]} - {None})
        evidence[row["result_id"]].update(row["evidence"])
    keys = [_obligation_key(row) for row in report["decisions"]]
    _require(keys == sorted(set(keys)), "decisions must be sorted and distinct")
    sets = {name: set(report["populations"][name]["ids"]) for name in _MEMBER_SETS}
    _require(sets["assigned"] == states.keys()
             and sets["accepted"] == {item for item in states if states[item] == {"accepted"}}
             and sets["quality_resolved"] == {item for item in states if not reasons[item]}
             and sets["reopened"] == {item for item in states if "reopened" in states[item]},
             "populations differ from the decisions")
    _require(not any("accepted" in states[item] for item in sets["nonstart"]),
             "a nonstart has no accepted decision")
    for row in report["coverage"]["assignments"]:
        flag = row["flags"]["decisions"]
        _require(set(flag["reasons"]) == reasons[row["result_id"]]
                 and set(flag["evidence"]) == evidence[row["result_id"]],
                 "coverage differs from the decisions")


def _validate_conflicts(report: Json) -> None:
    listed = {*report["attempts"]["expected_attempt_ids"],
              *report["attempts"]["observed_attempt_ids"]}
    for conflict in _records(report["conflicts"]):
        contract._fields(conflict, {"kind", "claims"})
        contract._choice(conflict["kind"], _CONFLICT_KINDS)
        _require(bool(_records(conflict["claims"])), "a conflict requires a claim")
        for claim in conflict["claims"]:
            contract._fields(claim, {"kind", "reference", "attempt_ids", "costs"})
            contract._choice(claim["kind"], frozenset(_CLAIM_REFERENCES))
            fields = set(_CLAIM_REFERENCES[claim["kind"]])
            contract._fields(claim["reference"], fields - {"parent_attempt_id"},
                             fields & {"parent_attempt_id"})
            for identifier in claim["reference"].values():
                contract._identifier(identifier)
            attempts = _validate_ids(claim["attempt_ids"])
            _require(bool(attempts) and attempts <= listed
                     and claim["reference"].get("attempt_id", claim["attempt_ids"][0]) in attempts
                     and (claim["kind"] == "shared_expense" or len(attempts) == 1),
                     "a claim requires its listed attempts")
            _validate_costs(claim["costs"])


def _validate_measures(report: Json) -> None:
    names = []
    for row in _records(report["resources"]):
        contract._fields(row, {"resource", "known_total", "unmeasured_response_count"})
        contract._identifier(row["resource"])
        _require(type(row["known_total"]) is int and row["known_total"] >= 0, "invalid total")
        contract.validate_counter(row["unmeasured_response_count"])
        names.append(row["resource"])
    _require(names == sorted(set(names)), "resources must be sorted and distinct")
    usage = report["coverage"]["delivery"]["flags"]["usage"]["reasons"]
    _require(not {"usage_count_unknown", "expense_conflict"}.isdisjoint(usage)
             or not any(row["unmeasured_response_count"] for row in report["resources"]),
             "an unmeasured response requires a usage gap")
    if _is_known_observation(report["wait_union_ms"]):
        value = report["wait_union_ms"]["value"]
        _require(type(value) is int and value >= 0, "invalid wait union")
    else:
        contract._choice(report["wait_union_ms"]["reason"], _WAIT_REASONS)


def _validate_gaps(report: Json) -> dict[str, list[str]]:
    """Require exactly the gaps that the other parts show and valid input gaps."""
    gaps: dict[str, list[str]] = {}
    for item in _records(report["gaps"]):
        contract._fields(item, {"kind", "ids"})
        contract._choice(item["kind"], frozenset(_INPUT_GAPS + _REPORT_GAPS))
        _validate_ids(item["ids"])
        gaps[item["kind"]] = item["ids"]
    _require([item["kind"] for item in report["gaps"]] == sorted(gaps),
             "gaps must be sorted and distinct")
    shown = {kind: found for kind, found in _report_gaps(report).items() if found is not None}
    _require({kind: found for kind, found in gaps.items() if kind in _REPORT_GAPS} == shown,
             "gaps differ from the other parts of the report")
    attempts, nonstarts = report["attempts"], report["populations"]["nonstart"]["ids"]
    missing = set(attempts["missing_attempt_ids"])
    assigned = set(report["populations"]["assigned"]["ids"])
    _require(set(gaps.get("attempt_missing", [])) <= missing
             and (bool(nonstarts) or set(gaps.get("attempt_missing", [])) == missing)
             and set(gaps.get("attempt_status_unknown", []))
             <= set(attempts["observed_attempt_ids"])
             and set(gaps.get("nonstart_contradicted", [])) <= assigned - set(nonstarts)
             and not {"lint_unstable", "lint_unknown"} <= gaps.keys(), "invalid input gap")
    for kind in _INPUT_GAPS:
        _require(kind not in gaps or bool(gaps[kind]) == (kind in _FLAG_REASONS["inventory"]),
                 "a gap names IDs exactly when it concerns single records")
    _validate_gap_reasons(gaps, report["coverage"]["delivery"])
    return gaps


def _validate_gap_reasons(gaps: dict[str, list[str]], delivery: Json) -> None:
    """Require that every delivery-wide row names each gap that concerns it, and no other."""
    conflicts = set(gaps.get("expense_conflict", []))
    present = gaps.keys() - {"expense_conflict"}
    present |= {"attempt_conflict"} if "attempt_identity" in conflicts else set()
    present |= {"expense_conflict"} if conflicts - {"attempt_identity"} else set()
    checked = {*_INPUT_GAPS, *_REPORT_GAPS, "attempt_conflict"} - {"price_missing"}
    rows = [(_FLAG_REASONS[flag], row) for flag, row in delivery["flags"].items()]
    rows += [(_VALUATION_REASONS, row) for row in delivery["valuation"]]
    for table, row in rows:
        # Amounts are missing for single price bases, so this gap does not concern every row.
        concerned = present & table.keys() - {"price_missing"}
        _require(concerned == checked & set(row["reasons"]),
                 "a gap differs from the coverage")


def _validate_prices(report: Json, gaps: dict[str, list[str]]) -> None:
    _validate_bases(report["totals"], {"amount"})
    totals = {_basis(row): contract.validate_decimal(row["amount"]) for row in report["totals"]}
    bases = _validate_bases(report["prices"],
                            {"known_amount", "accepted_count", "price", "reasons"})
    delivery = report["coverage"]["delivery"]
    valuation = {_basis(row): row["state"] for row in delivery["valuation"]}
    disputed = {_basis(cost) for conflict in report["conflicts"]
                for claim in conflict["claims"] for cost in claim["costs"]}
    _require(bases == list(valuation) and totals.keys() | disputed <= valuation.keys(),
             "every price basis requires a price row")
    accepted_count = report["populations"]["accepted"]["count"]
    shared = _coverage_price_reasons(gaps, delivery["flags"])
    shared |= {row["reason"] for row in report["decisions"]} - {None}
    shared |= set() if accepted_count else {"no_accepted_results"}
    if _COST_GAPS & gaps.keys():
        shared.add("incomplete_costs")
    for row in report["prices"]:
        reasons = shared | ({"incomplete_costs"} if valuation[_basis(row)] != "complete"
                            else set())
        _require(row["reasons"] == sorted(reasons), "price reasons differ from the gaps")
        _require(type(row["accepted_count"]) is int and row["accepted_count"] == accepted_count,
                 "wrong accepted count")
        amount = totals.get(_basis(row))
        _require(row["known_amount"] == amount, "a price row differs from the totals")
        _require(bool(reasons) or amount is not None, "a missing price requires a reason")
        _require(row["price"] == (None if reasons else outcomes._ratio_text(
            _amount(amount), accepted_count)), "a price differs from its amount and reasons")


def _validate_report_header(report: Any) -> None:
    contract._bounded_tree(report)
    contract._fields(report, _REPORT_FIELDS)
    contract._version(report["schema_version"])
    contract._choice(report["kind"], frozenset({"delivery_report"}))
    contract._identifier(report["project_id"])
    contract._identifier(report["task_id"])
    _validate_positive(report["generation"])
    _validate_revision(report["source_revision"])
    _validate_revision(report["delivery_revision"])
    contract._timestamp(report["cutoff"])
    contract._hash(report["input_digest"])


def validate_report(report: Any) -> Json:
    """Return a consistent delivery report unchanged or raise ValueError."""
    _validate_report_header(report)
    _validate_populations(report)
    _validate_attempts_section(report)
    _validate_conflicts(report)
    _validate_coverage(report)
    _validate_decisions(report)
    _validate_measures(report)
    _validate_ids(report["excluded_subtotal_ids"])
    _validate_prices(report, _validate_gaps(report))
    _require(report["status"] == ("provisional" if report["gaps"] else "complete"),
             "the status differs from the gaps")
    _require(report["comparable"] is _is_comparable(report["status"], report["prices"]),
             "the comparability differs from the status and prices")
    return report
