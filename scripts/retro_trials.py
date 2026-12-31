"""Keep the register of trials: identity, one shared budget, holds, debts and import.

Every function is pure. It opens no file, reads no clock and starts nothing. The caller
stores a returned row before it acts on it, and work begins only after `start_trial`
returned `done`. A digest proves equal bytes and never who wrote them.

A changing function returns `status`, `reasons`, `row` and `debt`. The status `unchanged`
answers an equal repeat and `withheld` a refusal, and both leave the row as it is.
A malformed input raises `ValueError`.

`cohort_reasons` compares the budget of one cohort, which lies inside the shared one.

The trial ID covers settings and task input of both variants but not the IDs of their
working copies. The same experiment on fresh copies is therefore the same trial. The plan
digest covers the whole plan.

Every function sees one budget only. The caller compares its revision with the last stored
one and refuses `budget_revision_conflict` and `stale_revision` itself.

Statements that this module takes as given, because the records cannot show them:

- that evidence, proof, isolation and grant documents behind a digest are true
- that the caller passes all rows, all known copies and the current budget
- that the rows for `cohort_reasons` are all trials of the cohort. A row names no cohort
- that the names in `roles` belong to different persons
- that the list of expenses is complete when `evidence_digest` says so

Limits that the caller has to cover:

- One register does not see another one. Two registers that both know a reserved trial can
  each start it, and their equal started rows then merge without a trace. The caller lets
  exactly one register start a trial.
- A shorter task list changes the plan digest but not the trial ID, so it can hide a missing
  outcome. The caller compares the plan digest with the row before `check_result`, which
  itself compares the plan with the supplied grant only.
- `accept_reservation` sees only that the known copy is still reserved. Whether the other
  register has started the trial since is a statement of that register.
- A confirmed older reserved copy can bring back a released trial without a new admission.
  Its start is bound by the limit of the budget but not by a positive trial count.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
import copy
from fractions import Fraction
from pathlib import Path
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_exact_cost as exact_cost

Json = dict[str, Any]
Basis = tuple[str, str]
Register = dict[str, Json]
Versions = dict[str, dict[str, Json]]

STATES = ("reserved", "started", "unresolved", "settled", "released", "conflicted")
VERDICTS = ("confirmed", "rejected", "undecided")
UNFINISHED_REASONS = ("nothing_ran", "stopped", "result_lost", "result_incomplete")
LOCAL_ORIGIN = "local"
MAX_DEPTH = 100  # Levels of a free JSON value

_HOLDING = ("reserved", "started", "unresolved")
_NEVER_STARTED = ("reserved", "released")
_VARIANTS = ("control", "candidate")
_IDENTITY_PARTS = ("settings", "input_digest")
_ROW_FIELDS = {"trial_id", "plan_digest", "state", "cap", "held", "spent", "expense_ids",
               "shared_expenses", "outcome_digest", "origin"}
_AMOUNTS = ("cap", "held", "spent")
_PLAN_FIELDS = {"schema_version", "kind", "hypothesis_digest", "cohort_digest", "variants",
                "isolation_digest", "factor", "criterion", "cap", "stop_rule", "tasks"}
_BUDGET_FIELDS = {"schema_version", "kind", "revision", "limit", "basis", "unit", "max_trials",
                  "accepted_debts"}
_GRANT_FIELDS = {"schema_version", "kind", "grant_id", "trial_id", "plan_digest", "operator",
                 "cap", "safe_case", "expires_at"}
_RESULT_FIELDS = {"schema_version", "kind", "trial_id", "operator", "settings", "commands",
                  "sample", "outcomes", "expenses", "shared_expenses", "request",
                  "reported_digest"}
_ANSWER_FIELDS = {"report_digest", "frozen_digest", "verdict", "reasons", "subject", "broad",
                  "stated_losses"}

# Reason codes that more than one rule can give
BASIS_MISMATCH = "basis_mismatch"
COHORT_EXHAUSTED = "cohort_budget_exhausted"
DUPLICATE_TRIAL = "duplicate_trial"
EVIDENCE_MISSING = "evidence_missing"
EXPENSE_KNOWN = "expense_known"
EXPENSE_MISMATCH = "expense_mismatch"
GRANT_MISMATCH = "grant_mismatch"
GRANT_MISSING = "grant_missing"
PAYER_UNKNOWN = "payer_unknown"
PLAN_MISMATCH = "plan_mismatch"
TRIAL_CONFLICT = "trial_conflict"
TRIAL_STARTED = "trial_started"
TRIAL_UNKNOWN = "trial_unknown"


# Plain checks

def _refuse(condition: bool, message: str) -> None:
    if condition:
        raise ValueError(message)


def _choice(value: Any, choices: Iterable[str]) -> None:
    contract._choice(value, frozenset(choices))


def _optional(value: Any, check: Callable[[Any], Any]) -> None:
    if value is not None:
        check(value)


def _text(value: Any) -> None:
    _refuse(not isinstance(value, str) or not value.strip(), "invalid text")
    _refuse(any("\ud800" <= char <= "\udfff" for char in value), "invalid text")


def _record(value: Any, kind: str, fields: set[str]) -> None:
    contract._fields(value, fields)
    contract._version(value["schema_version"])
    _choice(value["kind"], (kind,))


def _json(value: Any) -> None:
    """Check a free JSON value. The bound keeps every later copy of it possible."""
    level = [value]
    for _ in range(MAX_DEPTH):
        level = [child for item in level if isinstance(item, (dict, list))
                 for child in (item.values() if isinstance(item, dict) else item)]
    _refuse(bool(level), "value is nested too deeply")
    contract.canonical_bytes(value)


def _identifiers(value: Any) -> None:
    for item in delivery._records(value):
        contract._identifier(item)
    delivery._unique(value, "repeated identifier")


# Amounts

def _number(value: Json) -> Fraction:
    return delivery._amount(value["amount"])


def _basis(value: Json) -> Basis:
    return value["basis"], value["unit"]


def _check_amount(value: Any) -> None:
    contract._fields(value, {"amount", "basis", "unit"})
    contract.validate_decimal(value["amount"])
    contract._identifier(value["basis"])
    contract._identifier(value["unit"])


def _money(number: Fraction, basis: Basis) -> Json:
    return {"amount": exact_cost._decimal_string(number), "basis": basis[0], "unit": basis[1]}


def _debt(row: Json | None) -> Json | None:
    if row is None or _number(row["spent"]) <= _number(row["cap"]):
        return None
    return _money(_number(row["spent"]) - _number(row["cap"]), _basis(row["cap"]))


# Register rows

def _reference_key(reference: Json) -> tuple[str, str]:
    return reference["expense_id"], reference["paid_by"]


def _check_references(value: Any) -> None:
    for reference in delivery._records(value):
        contract._fields(reference, {"expense_id", "paid_by"})
        contract._identifier(reference["expense_id"])
        contract._hash(reference["paid_by"])


def _check_row_state(row: Json) -> None:
    """Check that the amounts and lists of a row are possible in its state."""
    state = row["state"]
    cap, held, spent = (_number(row[name]) for name in _AMOUNTS)
    listed = row["expense_ids"] or row["shared_expenses"]
    if state == "conflicted":
        return
    _refuse(held != (cap if state in _HOLDING else 0), "the hold does not fit the state")
    _refuse(state != "settled" and bool(spent or listed), "an expense does not fit the state")
    _refuse(bool(spent) and not row["expense_ids"], "a spent amount needs an expense")
    _refuse((row["outcome_digest"] is None) != (state in ("reserved", "started")),
            "the outcome does not fit the state")


def _check_row(row: Any) -> None:
    contract._fields(row, _ROW_FIELDS)
    contract._hash(row["trial_id"])
    contract._hash(row["plan_digest"])
    _choice(row["state"], STATES)
    for name in _AMOUNTS:
        _check_amount(row[name])
    _refuse(len({_basis(row[name]) for name in _AMOUNTS}) != 1, "a row mixes its bases")
    _identifiers(row["expense_ids"])
    _refuse(row["expense_ids"] != sorted(row["expense_ids"]), "expenses are not sorted")
    references = row["shared_expenses"]
    _check_references(references)
    delivery._unique((item["expense_id"] for item in references), "repeated reference")
    _refuse(references != sorted(references, key=_reference_key), "references are not sorted")
    _refuse(any(item["paid_by"] == row["trial_id"] or item["expense_id"] in row["expense_ids"]
                for item in references), "a reference names an own expense")
    _optional(row["outcome_digest"], contract._hash)
    contract._identifier(row["origin"])
    _check_row_state(row)


def _register(rows: Any) -> Register:
    for row in delivery._records(rows):
        _check_row(row)
    delivery._unique((row["trial_id"] for row in rows), "repeated trial")
    return {row["trial_id"]: row for row in rows}


def row_digest(row: Json) -> str:
    """Return the digest of a register row over all fields without its origin."""
    _check_row(row)
    return _digest(row)


def _digest(row: Json) -> str:
    return contract.content_id({name: row[name] for name in _ROW_FIELDS - {"origin"}})


def _answer(status: str, reasons: Iterable[str], row: Json | None) -> Json:
    return {"status": status, "reasons": sorted(set(reasons)), "row": copy.deepcopy(row),
            "debt": _debt(row)}


def _applying(checks: dict[str, bool]) -> set[str]:
    return {reason for reason, applies in checks.items() if applies}


def _changed(row: Json, **changes: Any) -> Json:
    return _answer("done", (), {**row, **changes})


# Plan, grant and budget

def _check_variant(variant: Any) -> None:
    contract._fields(variant, {"settings", "input_digest", "copy_id"})
    _check_settings(variant["settings"])
    contract._hash(variant["input_digest"])
    contract._identifier(variant["copy_id"])


def _check_settings(settings: Any) -> None:
    _refuse(not isinstance(settings, dict), "invalid settings")
    for name, value in settings.items():
        contract._identifier(name)
        _text(value)


def _check_plan(plan: Any) -> None:
    _record(plan, "trial_plan", _PLAN_FIELDS)
    contract._hash(plan["hypothesis_digest"])
    contract._hash(plan["cohort_digest"])
    contract._fields(plan["variants"], set(_VARIANTS))
    for name in _VARIANTS:
        _check_variant(plan["variants"][name])
    _optional(plan["isolation_digest"], contract._hash)
    contract._identifier(plan["factor"])
    contract._fields(plan["criterion"], {"rejection_condition", "frozen_digest"})
    _text(plan["criterion"]["rejection_condition"])
    contract._hash(plan["criterion"]["frozen_digest"])
    _check_amount(plan["cap"])
    _refuse(not _number(plan["cap"]), "a trial needs a positive cap")
    _text(plan["stop_rule"])
    _identifiers(plan["tasks"])
    _refuse(not plan["tasks"], "a plan needs a task")


def trial_id(hypothesis_digest: str, cohort_digest: str, variants_digest: str,
             criterion_digest: str) -> str:
    """Return the identity of a trial from its four digests in this order."""
    digests = [hypothesis_digest, cohort_digest, variants_digest, criterion_digest]
    for digest in digests:
        contract._hash(digest)
    return contract.content_id(digests)


def _plan_id(plan: Json) -> str:
    """Derive the trial ID. A new attempt has fresh copies, so their IDs are not part of it."""
    variants = {name: {part: plan["variants"][name][part] for part in _IDENTITY_PARTS}
                for name in _VARIANTS}
    return trial_id(plan["hypothesis_digest"], plan["cohort_digest"],
                    contract.content_id(variants), contract.content_id(plan["criterion"]))


def _plan_reasons(plan: Json) -> set[str]:
    control, candidate = (plan["variants"][name] for name in _VARIANTS)
    first, second = control["settings"], candidate["settings"]
    changed = {name for name in first.keys() | second.keys()
               if first.get(name) != second.get(name)}
    return _applying({
        "factor_not_single": changed != {plan["factor"]}
        or control["input_digest"] != candidate["input_digest"],
        "copies_not_isolated": control["copy_id"] == candidate["copy_id"]
        or plan["isolation_digest"] is None})


def _check_signal(signal: Any) -> None:
    contract._fields(signal, {"trial", "current", "evidence_digest"})
    _choice(signal["trial"], ("eligible", "safe_only", "none"))
    _refuse(signal["current"] is not None and type(signal["current"]) is not bool,
            "invalid flag")
    _optional(signal["evidence_digest"], contract._hash)


def _signal_reasons(signal: Json, grant: Json | None) -> set[str]:
    return _applying({
        "signal_vanished": signal["current"] is not True,
        EVIDENCE_MISSING: signal["evidence_digest"] is None,
        "not_eligible": signal["trial"] == "none",
        "safe_case_missing": signal["trial"] == "safe_only" and grant is not None
        and grant["safe_case"] is None})


def _check_grant(grant: Any) -> None:
    _record(grant, "trial_grant", _GRANT_FIELDS)
    contract._identifier(grant["grant_id"])
    contract._hash(grant["trial_id"])
    contract._hash(grant["plan_digest"])
    contract._identifier(grant["operator"])
    _check_amount(grant["cap"])
    _optional(grant["safe_case"], contract._hash)
    contract._timestamp(grant["expires_at"])


def _check_roles(roles: Any) -> None:
    contract._fields(roles, {"critic", "coordinator", "author"})
    for name in roles.values():
        _optional(name, contract._identifier)


def _is_other_grant(grant: Json, trial: Json) -> bool:
    return any(grant[name] != trial[name] for name in ("trial_id", "plan_digest", "cap"))


def _role_reasons(operator: str, roles: Json) -> set[str]:
    names = set(roles.values())
    return _applying({"operator_not_separate": None in names or operator in names})


def _grant_reasons(grant: Json | None, row: Json, roles: Json, now: str) -> set[str]:
    """Compare a grant with the trial of a row. An unknown role is not separate."""
    if grant is None:
        return {GRANT_MISSING}
    return _role_reasons(grant["operator"], roles) | _applying({
        GRANT_MISMATCH: _is_other_grant(grant, row),
        "grant_expired": contract._instant(now) >= contract._instant(grant["expires_at"])})


def _check_authority(grant: Any, roles: Any, now: Any) -> None:
    _optional(grant, _check_grant)
    _check_roles(roles)
    contract._timestamp(now)


def _check_budget(budget: Any) -> None:
    _record(budget, "trial_budget", _BUDGET_FIELDS)
    _refuse(not contract.validate_counter(budget["revision"]), "invalid revision")
    contract.validate_decimal(budget["limit"])
    contract._identifier(budget["basis"])
    contract._identifier(budget["unit"])
    contract.validate_counter(budget["max_trials"])
    for entry in delivery._records(budget["accepted_debts"]):
        contract._fields(entry, {"trial_id", "debt", "evidence_digest"})
        contract._hash(entry["trial_id"])
        _check_amount(entry["debt"])
        _optional(entry["evidence_digest"], contract._hash)
    delivery._unique((entry["trial_id"] for entry in budget["accepted_debts"]),
                     "repeated accepted debt")


def _budget_reasons(known: Register, budget: Json, added: Json | None) -> set[str]:
    """Tell what the shared budget refuses for a new row, or for a start without one."""
    rows = [*known.values(), *([added] if added else [])]
    accepted = {entry["trial_id"]: entry["debt"] for entry in budget["accepted_debts"]
                if entry["evidence_digest"] is not None}
    checks = {
        TRIAL_CONFLICT: any(row["state"] == "conflicted" for row in known.values()),
        "budget_debt": any((debt := _debt(row)) and accepted.get(name) != debt
                           for name, row in known.items()),
        BASIS_MISMATCH: any(_basis(row["cap"]) != _basis(budget) for row in rows)}
    if not checks[BASIS_MISMATCH]:
        total = sum((_number(row["spent"]) + _number(row["held"]) for row in rows), Fraction(0))
        checks["budget_exhausted"] = total > delivery._amount(budget["limit"])
    count = sum(row["state"] != "released" for row in known.values())
    checks["trials_exhausted"] = (count >= budget["max_trials"] if added
                                  else not budget["max_trials"])
    return _applying(checks)


def cohort_reasons(rows: Any, *, budget: Any, cap: Any = None) -> list[str]:
    """Tell what the budget of a cohort refuses for its trials, and for a new one with this cap.

    `rows` are the known trials of the cohort. Amounts in another basis or unit are never
    compared.
    """
    known = _register(rows).values()
    _check_amount(budget)
    amounts = [row[name] for row in known for name in ("spent", "held")]
    if cap is not None:
        _check_amount(cap)
        _refuse(not _number(cap), "a trial needs a positive cap")
        amounts.append(cap)
    if any(_basis(amount) != _basis(budget) for amount in amounts):
        return [BASIS_MISMATCH]
    total = sum(map(_number, amounts), Fraction(0))
    return [COHORT_EXHAUSTED] if total > _number(budget) else []


# Changes of one trial

def admit_trial(rows: Any, *, budget: Any, plan: Any, signal: Any, grant: Any, roles: Any,
                now: Any) -> Json:
    """Reserve the full cap of a new trial, or name every reason against it."""
    known = _register(rows)
    _check_budget(budget)
    _check_plan(plan)
    _check_signal(signal)
    _check_authority(grant, roles, now)
    digest, name = contract.content_id(plan), _plan_id(plan)
    row = known.get(name)
    if row and row["state"] == "reserved" and row["plan_digest"] == digest:
        return _answer("unchanged", (), row)
    new = {"trial_id": name, "plan_digest": digest, "state": "reserved", "cap": plan["cap"],
           "held": plan["cap"], "spent": _money(Fraction(0), _basis(plan["cap"])),
           "expense_ids": [], "shared_expenses": [], "outcome_digest": None,
           "origin": LOCAL_ORIGIN}
    reasons = (_plan_reasons(plan) | _signal_reasons(signal, grant)
               | _grant_reasons(grant, new, roles, now)
               | _budget_reasons({key: item for key, item in known.items() if key != name},
                                 budget, new))
    if row:
        reasons |= {DUPLICATE_TRIAL} | _applying(
            {TRIAL_CONFLICT: row["state"] == "conflicted"})
    return _answer("withheld", reasons, row) if reasons else _changed(new)


# The refusal that a state gives when the called function does not apply to it
_STATE_REASONS = {"reserved": "trial_not_started", "started": TRIAL_STARTED,
                  "unresolved": "trial_unresolved", "settled": "trial_closed",
                  "released": "trial_closed", "conflicted": TRIAL_CONFLICT}


def _state_reasons(row: Json | None, allowed: tuple[str, ...]) -> set[str]:
    if row is None:
        return {TRIAL_UNKNOWN}
    return set() if row["state"] in allowed else {_STATE_REASONS[row["state"]]}


def accept_reservation(rows: Any, *, plan: Any, signal: Any, grant: Any, roles: Any,
                       now: Any) -> Json:
    """Tell whether a trial that another register holds as reserved fits this plan and grant.

    `done` returns the row as it is. The function takes no budget, because it admits nothing:
    the row already holds its cap, and it is already counted.
    """
    known = _register(rows)
    _check_plan(plan)
    _check_signal(signal)
    _check_authority(grant, roles, now)
    name = _plan_id(plan)
    wanted = {"trial_id": name, "plan_digest": contract.content_id(plan), "cap": plan["cap"]}
    row = known.get(name)
    reasons = (_state_reasons(row, ("reserved",)) | _plan_reasons(plan)
               | _signal_reasons(signal, grant) | _grant_reasons(grant, wanted, roles, now))
    if row and row["state"] == "reserved":
        reasons |= _applying({
            DUPLICATE_TRIAL: row["origin"] == LOCAL_ORIGIN,
            PLAN_MISMATCH: row["plan_digest"] != wanted["plan_digest"]
            or row["held"] != plan["cap"]})
    return _answer("withheld", reasons, row) if reasons else _answer("done", (), row)


def start_trial(rows: Any, *, budget: Any, trial_id: Any, grant: Any, roles: Any,
                now: Any) -> Json:
    """Mark a reserved trial as started. Only `done` permits the work to begin."""
    known = _register(rows)
    _check_budget(budget)
    contract._hash(trial_id)
    _check_authority(grant, roles, now)
    row = known.get(trial_id)
    if row and row["state"] == "started":
        return _answer("unchanged", (), row)
    reasons = _state_reasons(row, ("reserved",))
    if not reasons:
        reasons = _grant_reasons(grant, row, roles, now) | _budget_reasons(known, budget, None)
    return _answer("withheld", reasons, row) if reasons else _changed(row, state="started")


def _note(kind: str, **fields: Any) -> str:
    return contract.content_id({"schema_version": 1, "kind": kind, **fields})


def _is_repeat(row: Json | None, state: str, digest: str) -> bool:
    return row is not None and row["state"] == state and row["outcome_digest"] == digest


def release_trial(rows: Any, *, trial_id: Any, proof_digest: Any, reason: Any) -> Json:
    """Free the hold of a reserved trial that is proven not to have started."""
    contract._hash(trial_id)
    row = _register(rows).get(trial_id)
    _optional(proof_digest, contract._hash)
    _text(reason)
    digest = _note("trial_release", trial_id=trial_id, proof_digest=proof_digest, reason=reason)
    if _is_repeat(row, "released", digest):
        return _answer("unchanged", (), row)
    reasons = _state_reasons(row, ("reserved",)) or _applying(
        {"proof_missing": proof_digest is None})
    if reasons:
        return _answer("withheld", reasons, row)
    return _changed(row, state="released", held=_money(Fraction(0), _basis(row["cap"])),
                    outcome_digest=digest)


def mark_unresolved(rows: Any, *, trial_id: Any, reason: Any, evidence_digest: Any = None,
                    expenses: Any = ()) -> Json:
    """Block a trial whose beginning or end is unknown. Its full cap stays held."""
    contract._hash(trial_id)
    row = _register(rows).get(trial_id)
    _text(reason)
    _optional(evidence_digest, contract._hash)
    _refuse(type(expenses) not in (list, tuple), "expected a list of records")
    digest = _note("trial_unresolved", trial_id=trial_id, reason=reason,
                   evidence_digest=evidence_digest)
    if _is_repeat(row, "unresolved", digest) and not expenses:
        return _answer("unchanged", (), row)
    reasons = _state_reasons(row, ("reserved", "started")) | _applying(
        {"expenses_not_allowed": bool(expenses)})
    if reasons:
        return _answer("withheld", reasons, row)
    return _changed(row, state="unresolved", outcome_digest=digest)


# Settlement

def _check_expenses(expenses: Any) -> None:
    for expense in delivery._records(expenses):
        contract._fields(expense, {"expense_id", "costs", "source_digest"})
        contract._identifier(expense["expense_id"])
        delivery._validate_costs(expense["costs"])
        contract._hash(expense["source_digest"])


def _distinct(records: list[Json]) -> list[Json]:
    """Sort records and drop equal repeats."""
    unique = {contract.canonical_bytes(item): item for item in records}
    return [unique[key] for key in sorted(unique)]


def _plain_expenses(expenses: list[Json]) -> list[Json]:
    return _distinct([{**item, "costs": _distinct(item["costs"])} for item in expenses])


def _check_result(result: Any) -> None:
    """Check the shape of an experiment result. A null part is missing, not malformed."""
    _record(result, "experiment_result", _RESULT_FIELDS)
    contract._hash(result["trial_id"])
    contract._identifier(result["operator"])
    if result["settings"] is not None:
        contract._fields(result["settings"], set(), set(_VARIANTS))
        for settings in result["settings"].values():
            _check_settings(settings)
    _optional(result["commands"], _check_commands)
    _optional(result["sample"], _identifiers)
    _optional(result["outcomes"], _check_outcomes)
    _optional(result["expenses"], _check_expenses)
    _optional(result["shared_expenses"], _check_references)
    _refuse(not isinstance(result["request"], dict), "invalid request")
    _json(result["request"])
    contract._hash(result["reported_digest"])


def _check_commands(commands: Any) -> None:
    for command in delivery._records(commands):
        _text(command)


def _check_outcomes(outcomes: Any) -> None:
    for outcome in delivery._records(outcomes):
        contract._fields(outcome, {"task_id", "variant", "value", "reason"})
        contract._identifier(outcome["task_id"])
        _choice(outcome["variant"], _VARIANTS)
        if delivery._is_known(outcome):
            _text(outcome["value"])
    delivery._unique(map(_outcome_key, outcomes), "repeated outcome")


def _outcome_key(outcome: Json) -> tuple[str, str]:
    return outcome["task_id"], outcome["variant"]


def _check_experiment(experiment: Any, reason: Any) -> None:
    if delivery._is_known_observation(experiment):
        _check_result(experiment["value"])
        _refuse(reason is not None, "a result needs no reason")
    else:
        _choice(experiment["reason"], UNFINISHED_REASONS)
        _refuse(reason != experiment["reason"], "the reason differs from the experiment")


def _expense_reasons(expenses: list[Json], basis: Basis, paid: set[str]) -> set[str]:
    names = [item["expense_id"] for item in expenses]
    amounts = [{delivery._basis(cost): cost["value"] for cost in item["costs"]}
               for item in expenses]
    return _applying({
        EXPENSE_MISMATCH: len(set(names)) != len(names),
        EXPENSE_KNOWN: not paid.isdisjoint(names),
        BASIS_MISMATCH: any(basis not in amount for amount in amounts),
        "expense_unknown": any(basis in amount and amount[basis] is None
                               for amount in amounts)})


def _experiment_reasons(name: str, experiment: Json, expenses: list[Json],
                        shared: list[Json]) -> set[str]:
    result = experiment["value"]
    if result is None:
        return set()
    known = result["expenses"] is not None and result["shared_expenses"] is not None
    return _applying({
        PLAN_MISMATCH: result["trial_id"] != name,
        EXPENSE_MISMATCH: not known or _plain_expenses(result["expenses"]) != expenses
        or _distinct(result["shared_expenses"]) != shared})


def _is_payer(row: Json | None, expense_id: str) -> bool:
    return row is not None and expense_id in row["expense_ids"]


def _paid_elsewhere(known: Register, name: str) -> set[str]:
    return {item for key, row in known.items() if key != name for item in row["expense_ids"]}


def _have_settled_payers(shared: list[Json], known: Register) -> bool:
    payers = [(known.get(item["paid_by"]), item["expense_id"]) for item in shared]
    return all(_is_payer(payer, name) and payer["state"] != "conflicted"
               for payer, name in payers)


def _settled(row: Json, digest: str, expenses: list[Json], shared: list[Json]) -> Json:
    basis = _basis(row["cap"])
    spent = sum((delivery._amount(cost["value"]) for item in expenses for cost in item["costs"]
                 if delivery._basis(cost) == basis), Fraction(0))
    return _changed(row, state="settled", held=_money(Fraction(0), basis),
                    spent=_money(spent, basis), outcome_digest=digest,
                    expense_ids=sorted(item["expense_id"] for item in expenses),
                    shared_expenses=sorted(shared, key=_reference_key))


def settle_trial(rows: Any, *, trial_id: Any, experiment: Any, expenses: Any,
                 shared_expenses: Any, evidence_digest: Any, reason: Any) -> Json:
    """Move the proven expenses of a trial to spent and free the rest of its hold."""
    known = _register(rows)
    contract._hash(trial_id)
    _check_experiment(experiment, reason)
    _check_expenses(expenses)
    _check_references(shared_expenses)
    _optional(evidence_digest, contract._hash)
    row = known.get(trial_id)
    expenses, shared = _plain_expenses(expenses), _distinct(shared_expenses)
    digest = _note("trial_settlement", trial_id=trial_id, reason=reason, expenses=expenses,
                   shared_expenses=shared, evidence_digest=evidence_digest,
                   experiment=contract.content_id([experiment["value"], experiment["reason"]]))
    if _is_repeat(row, "settled", digest):
        return _answer("unchanged", (), row)
    reasons = _state_reasons(row, ("started", "unresolved"))
    if not reasons:
        reasons = (_expense_reasons(expenses, _basis(row["cap"]),
                                    _paid_elsewhere(known, trial_id))
                   | _experiment_reasons(trial_id, experiment, expenses, shared)
                   | _applying({EVIDENCE_MISSING: evidence_digest is None,
                                PAYER_UNKNOWN: not _have_settled_payers(shared, known)}))
    if reasons:
        return _answer("withheld", reasons, row)
    return _settled(row, digest, expenses, shared)


# Import, copies and reconciliation

def _known_copies(copies: Any, known: Register) -> Versions:
    result: Versions = {}
    for item in delivery._records(copies):
        contract._fields(item, {"trial_id", "row_digest", "row"})
        contract._hash(item["row_digest"])
        _check_row(item["row"])
        _refuse(item["trial_id"] != item["row"]["trial_id"]
                or item["row_digest"] != _digest(item["row"]), "a copy differs from its digest")
        _refuse(item["trial_id"] not in known, "a copy belongs to no known trial")
        versions = result.setdefault(item["trial_id"], {})
        _refuse(item["row_digest"] in versions, "repeated copy")
        versions[item["row_digest"]] = item["row"]
    return result


def _exposure(row: Json) -> Fraction:
    return _number(row["spent"]) + _number(row["held"])


def _conflicted(versions: dict[str, Json], origin: str, owners: dict[str, str]) -> Json:
    """Suspend all copies of one trial and keep the largest amounts of them.

    `owners` names the trial that pays an expense now. An older copy cannot claim it back.
    """
    rows = list(versions.values())
    leading = max(rows, key=lambda row: (_number(row["spent"]), _exposure(row), _digest(row)))
    basis, name = _basis(leading["cap"]), leading["trial_id"]
    spent = _number(leading["spent"])
    paid = sorted({item for row in rows for item in row["expense_ids"]
                   if owners.setdefault(item, name) == name})
    return {**leading, "state": "conflicted", "origin": origin, "expense_ids": paid,
            "held": _money(max(map(_exposure, rows)) - spent, basis),
            "shared_expenses": [item for row in rows for item in row["shared_expenses"]]}


def _keep_valid_references(row: Json, register: Register) -> None:
    valid = {item["expense_id"]: item
             for item in sorted(row["shared_expenses"], key=_reference_key, reverse=True)
             if _is_payer(register.get(item["paid_by"]), item["expense_id"])
             and item["expense_id"] not in row["expense_ids"]}
    row["shared_expenses"] = [valid[name] for name in sorted(valid)]


def _import_reasons(current: Versions, new: Versions) -> set[str]:
    """Check paid expenses and references over the known and the new versions together."""
    foreign = [row for versions in new.values() for row in versions.values()]
    rows = [*foreign, *(row for versions in current.values() for row in versions.values())]
    bases = {_basis(row["cap"]) for row in rows}
    references = [item for row in foreign for item in row["shared_expenses"]]
    payers: dict[str, set[str]] = {}
    for row in rows:
        for item in row["expense_ids"]:
            payers.setdefault(item, set()).add(row["trial_id"])
    return _applying({
        BASIS_MISMATCH: len(bases) > 1,
        EXPENSE_KNOWN: any(len(names) > 1 for names in payers.values()),
        PAYER_UNKNOWN: any(item["paid_by"] not in payers.get(item["expense_id"], ())
                             for item in references)})


def _imported(status: str, reasons: Iterable[str], register: Register, copies: Versions) -> Json:
    rows = [register[name] for name in sorted(register)]
    listed = [{"trial_id": name, "row_digest": digest, "row": copies[name][digest]}
              for name in sorted(copies) for digest in sorted(copies[name])]
    return copy.deepcopy({"status": status, "reasons": sorted(reasons), "rows": rows,
                          "copies": listed})


def _new_versions(current: Versions, kept: Versions, foreign: list[Json],
                  origin: str) -> Versions:
    """Return the foreign rows whose digest is neither current nor known as a copy."""
    new: Versions = {}
    for row in foreign:
        name, digest = row["trial_id"], _digest(row)
        if digest not in current.get(name, {}) and digest not in kept.get(name, {}):
            new.setdefault(name, {})[digest] = {**row, "origin": origin}
    return new


def _take_over(known: Register, kept: Versions, current: Versions, new: Versions,
               origin: str) -> tuple[Register, Versions]:
    """Add the new versions and suspend every trial that then has more than one."""
    owners = {item: name for part in (current, new) for name, versions in part.items()
              for row in versions.values() for item in row["expense_ids"]}
    register, copies, suspended = dict(known), dict(kept), []
    for name in sorted(new):
        versions, row = {**kept.get(name, {}), **new[name]}, known.get(name)
        # The sum row of known copies is no copy of its own.
        if row and not (row["state"] == "conflicted" and name in kept):
            versions.update(current[name])
        if row is None and len(versions) == 1:
            register[name], = versions.values()
            continue
        copies[name] = versions
        register[name] = _conflicted(versions, row["origin"] if row else origin, owners)
        suspended.append(name)
    for name in suspended:
        _keep_valid_references(register[name], register)
    return register, copies


def import_rows(rows: Any, foreign: Any, *, copies: Any, origin: Any) -> Json:
    """Take over foreign rows once. A differing row suspends all copies of its trial."""
    known = _register(rows)
    kept = _known_copies(copies, known)
    contract._identifier(origin)
    for row in delivery._records(foreign):
        _check_row(row)
    current = {name: {_digest(row): row} for name, row in known.items()}
    new = _new_versions(current, kept, foreign, origin)
    if not new:
        return _imported("unchanged", (), known, kept)
    reasons = _import_reasons(current, new)
    if reasons:
        return _imported("withheld", reasons, known, kept)
    return _imported("done", (), *_take_over(known, kept, current, new, origin))


def export_rows(rows: Any) -> list[Json]:
    """Return the checked rows sorted by trial ID."""
    known = _register(rows)
    return copy.deepcopy([known[name] for name in sorted(known)])


def _confirmation_reasons(known: Register, name: str, chosen: Json,
                          versions: Iterable[Json]) -> set[str]:
    others = [row for key, row in known.items() if key != name]
    wanted = {item["expense_id"] for row in others for item in row["shared_expenses"]
              if item["paid_by"] == name}
    largest = max(_number(row["spent"]) for row in (known[name], *versions))
    return _applying({
        TRIAL_CONFLICT: chosen["state"] == "conflicted",
        "spent_would_fall": _number(chosen["spent"]) < largest,
        # Another copy shows that work may have begun, so its hold cannot become free again.
        TRIAL_STARTED: chosen["state"] in _NEVER_STARTED
        and any(row["state"] not in _NEVER_STARTED for row in versions),
        EXPENSE_KNOWN: not _paid_elsewhere(known, name).isdisjoint(chosen["expense_ids"]),
        PAYER_UNKNOWN: not wanted <= set(chosen["expense_ids"])
        or any(not _is_payer(known.get(item["paid_by"]), item["expense_id"])
               for item in chosen["shared_expenses"])})


def reconcile_trial(rows: Any, *, copies: Any, trial_id: Any, row_digest: Any,
                    evidence_digest: Any) -> Json:
    """End a conflict with one of all known copies that evidence confirms."""
    known = _register(rows)
    versions = _known_copies(copies, known)
    contract._hash(trial_id)
    contract._hash(row_digest)
    _optional(evidence_digest, contract._hash)
    row, mine = known.get(trial_id), versions.get(trial_id, {})
    if row is None:
        return _answer("withheld", (TRIAL_UNKNOWN,), None)
    if row["state"] != "conflicted":
        if evidence_digest is not None and row_digest in mine and row_digest == _digest(row):
            return _answer("unchanged", (), row)
        return _answer("withheld", ("trial_not_conflicted",), row)
    reasons = _applying({EVIDENCE_MISSING: evidence_digest is None,
                         TRIAL_UNKNOWN: row_digest not in mine})
    if row_digest in mine:
        reasons |= _confirmation_reasons(known, trial_id, mine[row_digest], mine.values())
    return _answer("withheld", reasons, row) if reasons else _changed(mine[row_digest])


# Returned results

def _missing_parts(plan: Json, result: Json) -> set[str]:
    """Name every part of a result that is absent, empty or unknown."""
    basis = _basis(plan["cap"])
    planned = {(task, variant) for task in plan["tasks"] for variant in _VARIANTS}
    known = {_outcome_key(item) for item in result["outcomes"] or []
             if item["value"] is not None}
    costs = [{delivery._basis(cost): cost["value"] for cost in item["costs"]}
             for item in result["expenses"] or []]
    return _applying({
        "settings_missing": set(result["settings"] or ()) != set(_VARIANTS),
        "commands_missing": not result["commands"],
        "sample_missing": not result["sample"],
        "outcome_missing": not planned <= known,
        "costs_missing": None in (result["expenses"], result["shared_expenses"])
        or not (costs or result["shared_expenses"])
        or any(amounts.get(basis) is None for amounts in costs)})


def _operator_reasons(plan: Json, result: Json, grant: Json | None, roles: Json) -> set[str]:
    """Check who ran the trial. An expired grant still names its operator."""
    if grant is None:
        return {GRANT_MISSING}
    trial = {"trial_id": _plan_id(plan), "plan_digest": contract.content_id(plan),
             "cap": plan["cap"]}
    return _role_reasons(result["operator"], roles) | _applying(
        {GRANT_MISMATCH: _is_other_grant(grant, trial) or grant["operator"] != result["operator"]})


def _is_other_plan(plan: Json, result: Json) -> bool:
    planned = {name: plan["variants"][name]["settings"] for name in _VARIANTS}
    tasks = set(plan["tasks"])
    return (result["trial_id"] != _plan_id(plan) or result["settings"] != planned
            or set(result["sample"]) != tasks
            or any(item["task_id"] not in tasks for item in result["outcomes"]))


def _check_recomputation(answer: Any) -> None:
    contract._fields(answer, _ANSWER_FIELDS)
    contract._hash(answer["report_digest"])
    contract._hash(answer["frozen_digest"])
    _choice(answer["verdict"], VERDICTS)
    _identifiers(answer["reasons"])
    _refuse(type(answer["broad"]) is not bool, "invalid flag")
    delivery._records(answer["stated_losses"])
    _json({"subject": answer["subject"], "stated_losses": answer["stated_losses"]})


def check_result(plan: Any, result: Any, recompute: Callable[[Json], Json], *, grant: Any,
                 roles: Any) -> Json:
    """Judge a returned result against its plan with a recomputation of the caller.

    A result is complete with all its parts and from the separate operator of the grant.
    The verdict, its reasons, the subject, the breadth and the stated losses are statements
    of `recompute`. Derived here are the missing parts, the operator and the two digest
    comparisons, whose own values are read before `recompute` runs.
    """
    _check_plan(plan)
    _check_result(result)
    _optional(grant, _check_grant)
    _check_roles(roles)
    missing = _missing_parts(plan, result) | _operator_reasons(plan, result, grant, roles)
    verdict = {"complete": not missing, "reasons": sorted(missing), "recomputation_digest": None,
               "verdict": "undecided", "subject": None, "broad": False, "stated_losses": []}
    if missing:
        return verdict
    if _is_other_plan(plan, result):
        return {**verdict, "reasons": [PLAN_MISMATCH]}
    frozen, reported = plan["criterion"]["frozen_digest"], result["reported_digest"]
    try:
        answer = recompute(copy.deepcopy(result["request"]))
    except ValueError:
        return {**verdict, "reasons": ["recomputation_missing"]}
    _check_recomputation(answer)
    reasons = _applying({PLAN_MISMATCH: answer["frozen_digest"] != frozen,
                         "recomputation_conflict": answer["report_digest"] != reported})
    return copy.deepcopy({
        **verdict, "reasons": sorted(reasons | set(answer["reasons"])),
        "recomputation_digest": answer["report_digest"],
        "verdict": "undecided" if reasons else answer["verdict"], "subject": answer["subject"],
        "broad": answer["broad"], "stated_losses": answer["stated_losses"]})
