"""Reconcile the expenses of one delivery and price its accepted results.

The transform is pure. It reads no file and grants no authority: the caller
supplies one delivery envelope whose origin it has already verified. Claims
that contradict each other leave the known totals and stay in the conflict list
with their amounts, so no observed expense disappears silently.

Independence of a quality decision is judged only by the verifier that the caller
supplies. This module knows no worker identities and cannot detect a self review.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import re
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import usage_telemetry_contract as contract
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
        contract._fields(assignment, {"result_id", "required_obligation_ids"}, {"contract"})
        contract._identifier(assignment["result_id"])
        if "contract" in assignment:
            contract._identifier(assignment["contract"])
        obligations = _records(assignment["required_obligation_ids"])
        if not obligations:
            raise ValueError("an assignment requires an obligation")
        for obligation in obligations:
            contract._identifier(obligation)
        _unique(obligations, "repeated obligation")
    return _unique((item["result_id"] for item in assignments), "repeated assignment")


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


def validate_delivery(envelope: Any) -> Json:
    """Return a valid delivery envelope unchanged or raise ValueError."""
    contract._bounded_tree(envelope)
    contract._fields(envelope, _ENVELOPE_FIELDS, {"quality_revisions"})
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


def _is_verified(revision: Json, verify_decision: Callable[[Json], bool]) -> bool:
    verified = verify_decision(dict(revision))
    if not isinstance(verified, bool):
        raise ValueError("a decision verifier must return a boolean")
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
