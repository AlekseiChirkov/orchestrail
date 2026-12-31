"""Join expenses, acceptance decisions and measures to the complete list of assignments.

The transform is pure. It opens no file and uses no clock or network. Every input expense
ends in exactly one place: the assignments that share it, the investment, the expenses
without a usable allocation or purpose, a conflict or a gap. Nothing is estimated: an
amount without a value stays unknown and withholds every total that it belongs to.

`verify(record)` is supplied by the caller and judges expenses, measures, decisions and
claims that an assignment never started. It receives a copy. Only the result `True` counts,
and every other answer means not verified. An exception of the verifier is not caught, so
the call ends without a ledger and nothing counts as verified. An expense that is not
verified keeps its place and loses its amounts.

A cost of the whole trial needs shares over the assignments. Without them it stays in the
pilot spend and withholds the investment and the prices that it may belong to.

Limits, because the records cannot show it:

- An expense names no attempt. A changed attempt of one expense is a conflict only when it
  also changes the allocation or an amount.
- An expense does not say when its cost arose. One that was observed only after the cutoff
  still counts, and its gap makes the ledger incomplete.
- A record that the caller leaves out is not discovered, except that an assignment without
  any expense or proof is unknown.
- One expense that two projects report under different references is not recognized.
- The totals of a row do not show an expense without shares. Read `complete` or the arm.
- The purpose of an expense that is not verified is taken as stated. Its gap is
  `expense_unverified`.
- A delivery report counts when some verifier could have produced it from its envelope. A
  verifier gives one answer for all records of one file and one place. Claims of no work are
  the exception, because the report cites no file for them. It is not visible whether the real
  verifier would refuse evidence that the report calls confirmed, or whether it confirmed a
  record that the report leaves out.
- A delivery set does not say which result a gap or an attempt belongs to. `expenses_of_delivery`
  takes the named assignments and the shares as stated.
- The ledger does not know which arm is the control, so it states no difference or saving.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
import copy
from fractions import Fraction
from pathlib import Path
import re
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
Verifier = Callable[[Json], bool]
Basis = tuple[str, str]
# An exact amount, or the reason why there is none
Amounts = dict[Basis, "Fraction | str"]

# Vocabulary of the ledger and its input
PURPOSES = ("recurring", "one_time", "unresolved")
COST_STATES = ("known", "verified_zero", "unknown")
DECISION_KINDS = ("technical", "procedural")
DECISION_STATES = tuple(delivery._DECISION_REASONS)
# A run that never started can be rejected, but it cannot be accepted or reopened.
WORK_STATES = ("accepted", "reopened")
MEASURES = ("tokens", "human_time", "wait_time", "elapsed_time", "infrastructure_time", "quota")
BILLED_BASIS = "billed"

_INPUT_FIELDS = {"schema_version", "kind", "series_id", "cutoff", "basis", "unit", "assignments",
                 "expenses", "nonstarts", "decisions", "measures"}
_EXPENSE_FIELDS = {"expense_id", "purpose", "category", "costs", "allocations", "source_digest",
                   "observed_at"}
_MEASURE_FIELDS = {"measure_id", "assignment_id", "measure", "unit", "quantity", "source_digest",
                   "observed_at"}
_DECISION_FIELDS = {"result_id", "kind", "state", "sequence", "evidence_digest", "observed_at"}
_NONSTART_FIELDS = {"assignment_id", "evidence_digest", "observed_at"}
_SET_KIND = "delivery_expense_set"
_ROW_FIELDS = {"assignment_ids", "set", "expenses"}
_SET_FIELDS = {"schema_version", "kind", "project_id", "task_id", "input_digest", "expenses",
               "flags", "complete"}
_ITEM_FIELDS = {"expense_id", "kind", "reference", "attempt_ids", "costs"}
_BOOKED_FIELDS = {"expense_id", "purpose", "category", "allocations", "observed_at"}
# The fields of a reference by the kind of its expense
_REFERENCES = {"response": delivery._RESPONSE_KEY, "aggregate": ("subtotal_id",),
               "shared_expense": ("expense_id",)}
# The names of a flag by its kind. An unpriced attempt has its own ID as name.
_FLAG_NAMES = {"coverage": frozenset(delivery._FLAG_REASONS),
               "gap": frozenset(delivery._INPUT_GAPS + delivery._REPORT_GAPS),
               "conflict": delivery._CONFLICT_KINDS}
FLAG_KINDS = (*_FLAG_NAMES, "unpriced_attempt")
_DELIVERY_EXPENSE = re.compile(r"x-[0-9a-f]{32}\Z")


# Validation

def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _check_source(record: Json, digest: str) -> None:
    contract._hash(record[digest])
    contract._timestamp(record["observed_at"])


def _check_expense(expense: Any) -> None:
    contract._fields(expense, _EXPENSE_FIELDS)
    contract._identifier(expense["expense_id"])
    contract._choice(expense["purpose"], frozenset(PURPOSES))
    contract._identifier(expense["category"])
    delivery._validate_costs(expense["costs"])
    if delivery._is_known_observation(expense["allocations"]):
        for item in delivery._records(expense["allocations"]["value"]):
            contract._fields(item, {"assignment_id", "share"})
            contract._identifier(item["assignment_id"])
            delivery._share(item["share"])
        delivery._unique((item["assignment_id"] for item in expense["allocations"]["value"]),
                         "repeated share")
    _check_source(expense, "source_digest")


def _check_measure(measure: Any) -> None:
    contract._fields(measure, _MEASURE_FIELDS)
    contract._identifier(measure["measure_id"])
    contract._identifier(measure["assignment_id"])
    contract._choice(measure["measure"], frozenset(MEASURES))
    contract._identifier(measure["unit"])
    if delivery._is_known_observation(measure["quantity"]):
        contract.validate_decimal(measure["quantity"]["value"])
    _check_source(measure, "source_digest")


def _check_decision(decision: Any) -> None:
    contract._fields(decision, _DECISION_FIELDS)
    contract._identifier(decision["result_id"])
    contract._choice(decision["kind"], frozenset(DECISION_KINDS))
    contract._choice(decision["state"], frozenset(DECISION_STATES))
    delivery._validate_positive(decision["sequence"])
    _check_source(decision, "evidence_digest")


def _check_nonstart(nonstart: Any) -> None:
    contract._fields(nonstart, _NONSTART_FIELDS)
    contract._identifier(nonstart["assignment_id"])
    _check_source(nonstart, "evidence_digest")


def _check_assignments(assignments: Any) -> None:
    _refuse(not delivery._records(assignments), "no assignments")
    for assignment in assignments:
        contract._fields(assignment, {"assignment_id", "result_id", "arm_id"})
        for identifier in assignment.values():
            contract._identifier(identifier)
    for field in ("assignment_id", "result_id"):
        delivery._unique((item[field] for item in assignments), "repeated assignment")


def _check_input(value: Any) -> None:
    contract._fields(value, _INPUT_FIELDS)
    contract._version(value["schema_version"])
    contract._choice(value["kind"], frozenset({"economics_ledger_input"}))
    for field in ("series_id", "basis", "unit"):
        contract._identifier(value[field])
    contract._timestamp(value["cutoff"])
    _check_assignments(value["assignments"])
    for field, check in (("expenses", _check_expense), ("measures", _check_measure),
                         ("decisions", _check_decision), ("nonstarts", _check_nonstart)):
        for record in delivery._records(value[field]):
            check(record)


# Records with one identity and several sources

class _Gaps:
    """Collect the IDs of every gap by its kind."""

    def __init__(self) -> None:
        self.found: dict[str, set[str]] = defaultdict(set)

    def add(self, kind: str, identifier: str) -> None:
        self.found[kind].add(identifier)

    def rows(self) -> list[Json]:
        return [{"kind": kind, "ids": sorted(found)} for kind, found in sorted(self.found.items())]


def _code(name: str, problem: str) -> str:
    """Name the problem of an expense, measure, decision or nonstart."""
    return f"{name}_{problem}"


class _Source(NamedTuple):
    """The different claims under one ID and all their records. Two claims are a conflict."""
    identifier: str
    claims: list[Json]
    records: list[Json]
    verified: bool

    @property
    def is_conflict(self) -> bool:
        return len(self.claims) > 1


class _Evidence(NamedTuple):
    """How the records of one ledger are judged."""
    verify: Verifier
    cutoff: str
    gaps: _Gaps

    def is_verified(self, record: Json) -> bool:
        return self.verify(copy.deepcopy(record)) is True

    def is_late(self, record: Json) -> bool:
        return contract._instant(record["observed_at"]) > contract._instant(self.cutoff)

    def sources(self, name: str, records: list[Json],
                facts: Callable[[Json], Any]) -> list[_Source]:
        """Group records by ID. Equal claims are one, whatever report or time they come from."""
        groups: dict[str, dict[Any, list[Json]]] = defaultdict(lambda: defaultdict(list))
        for record in _distinct(records):
            groups[record[f"{name}_id"]][facts(record)].append(record)
        found = []
        for identifier, claims in sorted(groups.items()):
            same_id = [record for group in claims.values() for record in group]
            verified = any([self.is_verified(record) for record in same_id])
            if all(map(self.is_late, same_id)):
                self.gaps.add(_code(name, "after_cutoff"), identifier)
            if not verified:
                self.gaps.add(_code(name, "unverified"), identifier)
            found.append(_Source(identifier, [group[0] for group in claims.values()],
                                 _distinct(same_id), verified))
        return found


def _distinct(records: list[Json]) -> list[Json]:
    """Return every different record once in an order that does not depend on the input."""
    return [record for _, record in
            sorted({contract.canonical_bytes(item): item for item in records}.items())]


def _conflicts(name: str, sources: list[_Source]) -> list[Json]:
    """Keep every record of a disputed ID, so its amounts and origins stay visible."""
    return [{"kind": f"{name}_identity", "id": source.identifier,
             "claims": copy.deepcopy(source.records)} for source in sources if source.is_conflict]


# Amounts

class _Account:
    """Add exact amounts of each basis and remember every reason that withholds the total."""

    def __init__(self) -> None:
        self.known: dict[Basis, list[Fraction]] = defaultdict(list)
        self.missing: dict[Basis, set[str]] = defaultdict(set)
        self.marks: set[str] = set()

    def add(self, amounts: Amounts, share: Fraction = Fraction(1)) -> None:
        for basis, amount in amounts.items():
            if isinstance(amount, str):
                self.missing[basis].add(amount)
            else:
                self.known[basis].append(amount * share)

    def include(self, other: _Account) -> None:
        for basis, amounts in other.known.items():
            self.known[basis] += amounts
        for basis, reasons in other.missing.items():
            self.missing[basis] |= reasons
        self.marks |= other.marks

    def is_empty(self, basis: Basis) -> bool:
        return not (self.known.get(basis) or self.missing.get(basis) or self.marks)

    def total(self, basis: Basis) -> tuple[Fraction | None, set[str]]:
        """Return the sum of the known amounts and the reasons why it is not the total."""
        reasons = self.missing.get(basis, set()) | self.marks
        known = self.known.get(basis, [])
        return (None if reasons and not known else sum(known, Fraction(0))), reasons

    def row(self, basis: Basis, names: tuple[str, str] = ("basis", "unit")) -> Json:
        amount, reasons = self.total(basis)
        text = None if amount is None else outcomes._ratio_text(amount, 1)
        return {**dict(zip(names, basis)), "known_amount": text,
                "total": None if reasons else text, "reasons": sorted(reasons)}

    def price_row(self, basis: Basis, accepted: int) -> Json:
        amount, reasons = self.total(basis)
        row = self.row(basis)
        row["price"] = (None if amount is None or reasons or not accepted
                        else outcomes._ratio_text(amount, accepted))
        row["reasons"] = sorted(reasons | (set() if accepted else {"no_accepted_results"}))
        return row


def _accounts(names: Iterable[str]) -> dict[str, _Account]:
    return {name: _Account() for name in names}


def _amounts(costs: list[Json], bases: list[Basis], verified: bool) -> Amounts:
    """Read the amount of every basis in use. An expense that names no amount has none."""
    if not verified:
        return dict.fromkeys(bases, _code("expense", "unverified"))
    amounts: Amounts = dict.fromkeys(bases, "amount_absent")
    for cost in costs:
        amounts[delivery._basis(cost)] = (cost["reason"] if cost["value"] is None
                                          else delivery._amount(cost["value"]))
    return amounts


# Expenses

def _shares(expense: Json) -> dict[str, Fraction] | None:
    items = expense["allocations"]["value"]
    return None if items is None else {
        item["assignment_id"]: delivery._share(item["share"]) for item in items}


def _normalized(expense: Json) -> Json:
    """Copy an expense with its unordered lists sorted, so equal claims have equal bytes."""
    allocations = expense["allocations"]
    if allocations["value"] is not None:
        allocations = dict(allocations, value=sorted(
            allocations["value"], key=lambda item: item["assignment_id"]))
    return dict(expense, costs=sorted(expense["costs"], key=delivery._basis),
                allocations=allocations)


def _expense_facts(expense: Json) -> Any:
    """Tell what one expense claims. Its source and the time of observation do not matter."""
    shares = _shares(expense)
    return (expense["purpose"], expense["category"],
            tuple(sorted((*delivery._basis(cost), cost["value"] is None,
                          cost["value"] or cost["reason"]) for cost in expense["costs"])),
            expense["allocations"]["reason"] if shares is None else tuple(sorted(shares.items())))


# Places where an expense ends without a share for any assignment, and why that withholds totals
_WITHHELD = {"conflict": _code("expense", "conflict"), "unlisted": _code("expense", "unlisted"),
             "unallocated": "expense_unallocated", "unresolved": "purpose_unresolved"}
# These expenses may be foreign or wrong, so not even the pilot spend contains them.
_NOT_COUNTED = ("conflict", "unlisted")


class _Spend:
    """Put every expense into exactly one place and mark every total that it withholds."""

    def __init__(self, assigned: set[str], bases: list[Basis], gaps: _Gaps) -> None:
        self.assigned, self.bases, self.gaps = assigned, bases, gaps
        self.places: dict[str, list[str]] = defaultdict(list)
        # Accounts and expense IDs of every assignment by purpose
        self.accounts = {purpose: _accounts(assigned) for purpose in ("recurring", "one_time")}
        self.expense_ids: dict[tuple[str, str], list[str]] = defaultdict(list)
        # Reasons that withhold every arm, because the expense may belong to any of them
        self.unattributed = _accounts(self.accounts)
        self.investment, self.pilot = _Account(), _Account()
        self.touched: set[str] = set()

    def _place_of(self, source: _Source) -> str:
        """Decide alone where an expense ends."""
        expense = source.claims[0]
        shares = _shares(expense)
        if source.is_conflict:
            return "conflict"
        if shares is not None and shares.keys() - self.assigned:
            return "unlisted"
        if shares is None or sum(shares.values()) != 1:
            return "unallocated"
        return expense["purpose"]

    def add(self, source: _Source) -> None:
        place, expense = self._place_of(source), source.claims[0]
        self.places[place].append(source.identifier)
        for claim in source.claims:
            self.touched |= (_shares(claim) or {}).keys() & self.assigned
            if place in _WITHHELD:
                self._withhold(claim, _WITHHELD[place])
        if place in _NOT_COUNTED:
            self.pilot.marks.add(_WITHHELD[place])
            if place == "unlisted":
                self.gaps.add(_WITHHELD[place], source.identifier)
            return
        amounts = _amounts(expense["costs"], self.bases, source.verified)
        self.pilot.add(amounts)
        if isinstance(amounts[self.bases[0]], str):
            self.gaps.add("amount_unknown", source.identifier)
        if place == "unallocated" and _shares(expense) is not None:
            self.gaps.add("shares_unreconciled", source.identifier)
        if place == "one_time":
            self.investment.add(amounts)
        if place not in _WITHHELD:
            for assignment, share in (_shares(expense) or {}).items():
                self.accounts[place][assignment].add(amounts, share)
                self.expense_ids[place, assignment].append(source.identifier)

    def _withhold(self, expense: Json, reason: str) -> None:
        """Mark the totals of the named assignments, or of every arm if any may be meant."""
        shares = _shares(expense) or {}
        is_attributed = not shares.keys() - self.assigned and sum(shares.values()) == 1
        for purpose, accounts in self.accounts.items():
            if expense["purpose"] in (purpose, "unresolved"):
                for assignment in shares.keys() & self.assigned:
                    accounts[assignment].marks.add(reason)
                if not is_attributed:
                    self.unattributed[purpose].marks.add(reason)
        if expense["purpose"] != "recurring":
            self.investment.marks.add(reason)

    def names(self, purpose: str, assignments: Iterable[str]) -> list[str]:
        return sorted({identifier for assignment in assignments
                       for identifier in self.expense_ids[purpose, assignment]})


# Acceptance

# Stopped work has no decision. That is a result and no gap.
_ABSENT = "decision_absent"


def _settle(decisions: list[Json], evidence: _Evidence) -> Json:
    """Let the highest sequence decide, also when its evidence is not verified.

    Falling back to an older decision would restore an acceptance that was withdrawn.
    """
    latest = max((item["sequence"] for item in decisions), default=None)
    deciding = [item for item in decisions if item["sequence"] == latest]
    states = {item["state"] for item in deciding}
    state: str = "unresolved"
    reason: str | None = None
    if not deciding:
        reason = _ABSENT
    elif len(states) > 1:
        reason = _code("decision", "conflict")
    elif not any([evidence.is_verified(item) for item in deciding]):
        reason = _code("decision", "unverified")
    elif states == {"unresolved"}:
        reason = "decision_unresolved"
    else:
        state = states.pop()
    if reason is not None and reason != _ABSENT:
        evidence.gaps.add(reason, deciding[0]["result_id"])
    return {"state": state, "reason": reason,
            "evidence": sorted({item["evidence_digest"] for item in deciding})}


def _settle_all(assignments: list[Json], decisions: list[Json],
                evidence: _Evidence) -> tuple[dict[str, Json], set[str]]:
    """Settle both kinds of acceptance of every result and name the results that show work.

    Any timely record of an acceptance or a withdrawal shows work, whatever became of it.
    """
    timely: dict[tuple[str, str], list[Json]] = defaultdict(list)
    results = {item["result_id"] for item in assignments}
    for decision in _distinct(decisions):
        if decision["result_id"] not in results:
            evidence.gaps.add(_code("decision", "unlisted"), decision["result_id"])
        elif evidence.is_late(decision):
            evidence.gaps.add(_code("decision", "after_cutoff"), decision["result_id"])
        else:
            timely[decision["result_id"], decision["kind"]].append(decision)
    worked = {result for (result, _), found in timely.items()
              if any(item["state"] in WORK_STATES for item in found)}
    return {result: {kind: _settle(timely[result, kind], evidence) for kind in DECISION_KINDS}
            for result in sorted(results)}, worked


# Measures

def _measure_facts(measure: Json) -> Any:
    return (measure["assignment_id"], *_quantity_key(measure), measure["quantity"]["value"],
            measure["quantity"]["reason"])


_QUANTITY = ("measure", "unit")


def _quantity_key(measure: Json) -> Basis:
    return measure["measure"], measure["unit"]


def _measure(sources: list[_Source], spend: _Spend) -> dict[str, _Account]:
    """Add the quantities of every assignment. They never touch an amount of money."""
    accounts = _accounts(spend.assigned)
    for source in sources:
        for claim in source.claims:
            assignment, quantity = claim["assignment_id"], claim["quantity"]
            if assignment not in spend.assigned:
                spend.gaps.add(_code("measure", "unlisted"), source.identifier)
                continue
            if quantity["value"] != "0":
                spend.touched.add(assignment)
            amount: Fraction | str = (_code("measure", "conflict") if source.is_conflict
                                      else _code("measure", "unverified") if not source.verified
                                      else quantity["reason"] if quantity["value"] is None
                                      else delivery._amount(quantity["value"]))
            accounts[assignment].add({_quantity_key(claim): amount})
    return accounts


# Ledger

_UNOBSERVED = "cost_unobserved"


def _proven_nonstarts(nonstarts: list[Json], touched: set[str], assigned: set[str],
                      evidence: _Evidence) -> set[str]:
    """Return the assignments that verifiably never started. Every other claim is a gap."""
    proven = set()
    for nonstart in _distinct(nonstarts):
        assignment = nonstart["assignment_id"]
        if assignment not in assigned:
            evidence.gaps.add(_code("nonstart", "unlisted"), assignment)
        elif evidence.is_late(nonstart):
            evidence.gaps.add(_code("nonstart", "after_cutoff"), assignment)
        elif not evidence.is_verified(nonstart):
            evidence.gaps.add(_code("nonstart", "unverified"), assignment)
        elif assignment in touched:
            evidence.gaps.add(_code("nonstart", "contradicted"), assignment)
        else:
            proven.add(assignment)
    return proven


def _close(accounts: dict[str, _Account], keys: list[Basis], nonstarts: set[str],
           reason: str) -> set[str]:
    """Give every empty amount a verified zero or a reason. Return who has the reason."""
    unobserved = set()
    for assignment, account in accounts.items():
        for key in keys:
            if account.is_empty(key):
                account.add({key: Fraction(0) if assignment in nonstarts else reason})
                if assignment not in nonstarts:
                    unobserved.add(assignment)
    return unobserved


def _bases(value: Json) -> list[Basis]:
    """Return the basis of the contrast first and then every other one in use."""
    first = (value["basis"], value["unit"])
    others = {delivery._basis(cost) for item in value["expenses"] for cost in item["costs"]}
    return [first, *sorted(others - {first})]


def _cost_state(account: _Account, basis: Basis, is_nonstart: bool) -> str:
    if account.total(basis)[1]:
        return "unknown"
    return "verified_zero" if is_nonstart else "known"


def _is_accepted(decisions: Json) -> bool:
    return all(decisions[kind]["state"] == "accepted" for kind in DECISION_KINDS)


def _arm(arm_id: str, rows: list[Json], spend: _Spend) -> Json:
    members = [row["assignment_id"] for row in rows]
    accepted = sum(row["accepted"] for row in rows)
    # The full price adds the allocated one-time costs to the regular price.
    account, prices = _Account(), []
    for purpose, accounts in spend.accounts.items():
        for part in (spend.unattributed[purpose], *(accounts[member] for member in members)):
            account.include(part)
        prices.append([account.price_row(basis, accepted) for basis in sorted(spend.bases)])
    return {"arm_id": arm_id, "assigned": len(rows), "accepted": accepted,
            "acceptance": outcomes._ratio_text(accepted, len(rows)),
            "expense_ids": spend.names("recurring", members),
            "one_time_expense_ids": spend.names("one_time", members),
            "prices": prices[0], "full_prices": prices[1]}


def _cash_savings(arms: list[Json]) -> Json:
    """Never state a saving of money. The ledger does not know which arm is the control."""
    is_billed = all(any(row["basis"] == BILLED_BASIS and row["total"] is not None
                        for row in arm["prices"]) for arm in arms)
    return {"value": None, "reason": "arms_not_compared" if is_billed
            else "billing_evidence_absent"}


def _arm_measures(members: dict[str, list[Json]], quantities: dict[str, _Account],
                  keys: list[Basis]) -> list[Json]:
    found = []
    for arm_id, rows in sorted(members.items()):
        account = _Account()
        for row in rows:
            account.include(quantities[row["assignment_id"]])
        found += [{"arm_id": arm_id, **account.row(key, _QUANTITY)} for key in keys]
    return found


def build_ledger(ledger_input: Any, verify: Verifier) -> Json:
    """Return one row for every assignment with the totals and prices of every arm.

    The result has no reference to a record of the input. A malformed input raises
    ValueError before the verifier is asked.
    """
    _check_input(ledger_input)
    _refuse(not callable(verify), "a verifier is required")
    gaps = _Gaps()
    evidence = _Evidence(verify, ledger_input["cutoff"], gaps)
    assignments = sorted(ledger_input["assignments"], key=lambda item: item["assignment_id"])
    expenses = evidence.sources("expense", list(map(_normalized, ledger_input["expenses"])),
                                _expense_facts)
    measures = evidence.sources("measure", ledger_input["measures"], _measure_facts)
    decisions, worked = _settle_all(assignments, ledger_input["decisions"], evidence)

    spend = _Spend({item["assignment_id"] for item in assignments}, _bases(ledger_input), gaps)
    for source in expenses:
        spend.add(source)
    quantities = _measure(measures, spend)
    keys = sorted({_quantity_key(item) for item in ledger_input["measures"]})
    spend.touched |= {item["assignment_id"] for item in assignments
                      if item["result_id"] in worked}
    nonstarts = _proven_nonstarts(ledger_input["nonstarts"], spend.touched,
                                  spend.assigned, evidence)
    recurring = spend.accounts["recurring"]
    for assignment in _close(recurring, spend.bases, nonstarts, _UNOBSERVED):
        gaps.add(_UNOBSERVED, assignment)
        spend.pilot.marks.add(_UNOBSERVED)
    _close(quantities, keys, nonstarts, "measure_absent")

    bases = sorted(spend.bases)
    members: dict[str, list[Json]] = defaultdict(list)
    rows = []
    for item in assignments:
        assignment, settled = item["assignment_id"], decisions[item["result_id"]]
        rows.append({
            **item, "cost_state": _cost_state(recurring[assignment], spend.bases[0],
                                              assignment in nonstarts),
            "costs": [recurring[assignment].row(basis) for basis in bases],
            "expense_ids": spend.names("recurring", [assignment]),
            "accepted": _is_accepted(settled), "decisions": settled,
            "measures": [quantities[assignment].row(key, _QUANTITY) for key in keys]})
        members[item["arm_id"]].append(rows[-1])
    arms = [_arm(arm_id, found, spend) for arm_id, found in sorted(members.items())]
    open_items = {"unresolved_expense_ids": spend.places["unresolved"],
                  "unallocated_expense_ids": spend.places["unallocated"],
                  "conflicts": [*_conflicts("expense", expenses), *_conflicts("measure", measures)],
                  "gaps": gaps.rows()}
    return {
        "schema_version": 1, "kind": "economics_ledger",
        **{field: ledger_input[field] for field in ("series_id", "cutoff", "basis", "unit")},
        "rows": rows, "arms": arms,
        "investment": {"expense_ids": spend.places["one_time"],
                       "costs": [spend.investment.row(basis) for basis in bases],
                       "pilot_spend": [spend.pilot.row(basis) for basis in bases]},
        **open_items, "measures": _arm_measures(members, quantities, keys),
        "cash_savings": _cash_savings(arms), "complete": not any(open_items.values())}


# Deliveries

def _expense_id(kind: str, project_id: str, reference: Json) -> str:
    """Name an expense by its reference. A provider response has one name in every project."""
    project = None if kind == "response" else project_id
    return f"x-{contract.content_id(['expense', kind, project, reference])[:32]}"


def _report_flags(report: Json) -> list[Json]:
    """List every coverage flag that is not complete, gap, conflict and unpriced attempt."""
    flags = report["coverage"]["delivery"]["flags"]
    return [
        *({"kind": "coverage", "name": name, "details": flag["reasons"]}
          for name, flag in sorted(flags.items())
          if flag["applicable"] and flag["state"] != "complete"),
        *({"kind": "gap", "name": gap["kind"], "details": gap["ids"]} for gap in report["gaps"]),
        *({"kind": "conflict", "name": conflict["kind"], "details": conflict["claims"]}
          for conflict in report["conflicts"]),
        *({"kind": "unpriced_attempt", "name": attempt, "details": []}
          for attempt in report["attempts"]["unpriced_attempt_ids"])]


def _shows(row: Json | None, claim: Json) -> bool:
    """Tell whether one flag of a report has everything that a confirmed claim adds to it."""
    return (row is not None and claim["evidence_digest"] in row["evidence"]
            and delivery._SEVERITY[claim["state"]] <= delivery._SEVERITY[row["state"]]
            and claim["reason"] in (None, *row["reasons"])
            and f"{claim['subject']}_unproven" not in row["reasons"])


def _confirmed_claims(envelope: Json, report: Json) -> list[Json]:
    """Return every timely claim that the report can have counted.

    A claim counts when its file, state and reason show in every row that it concerns: the row
    of its assignment, or all rows for a claim about the whole delivery. One file has one answer
    for all claims of one flag and one assignment. The report cites no file for a claim of no
    work, so the complete ones of the reported nonstarts count.
    """
    total = report["coverage"]["delivery"]["flags"]
    rows = {row["result_id"]: row["flags"] for row in report["coverage"]["assignments"]}
    claimed_nonstarts = {*report["populations"]["nonstart"]["ids"], *(
        result for gap in report["gaps"] if gap["kind"] == "nonstart_contradicted"
        for result in gap["ids"])}
    confirmed: list[Json] = []
    timely = delivery._verified_claims(envelope, lambda _: True)
    for (subject, result), claims in timely.items():
        if subject == "no_work":
            confirmed += [claim for claim in claims
                          if claim["state"] == "complete" and result in claimed_nonstarts]
            continue
        concerned = [total, *rows.values()] if result is None else [rows.get(result, {})]
        files: dict[str, list[Json]] = defaultdict(list)
        for claim in claims:
            files[claim["evidence_digest"]].append(claim)
        for same_file in files.values():
            if all(_shows(flags.get(subject), claim)
                   for flags in concerned for claim in same_file):
                confirmed += same_file
    return confirmed


def _is_reproducible(envelope: Json, report: Json) -> bool:
    """Tell whether some verifier produces exactly this report from the envelope."""
    cited = {(row["result_id"], row["obligation_id"]): row["evidence"]
             for row in report["decisions"]}
    claims = _confirmed_claims(envelope, report)
    # Two reports are rebuilt, because one refused doubt can look confirmed: a doubt about the
    # usage of the whole delivery, when every assignment has an equal one. Only an unlisted
    # result then shows the refusal, because its reason `shared_expense_only` disappears when
    # all counted usage claims are complete. No other flag has such a reason. A refused file
    # loses all its claims about the usage of the delivery, because it has one answer for them.
    usage = [claim for claim in claims
             if claim["subject"] == "usage" and "result_id" not in claim]
    refused = {claim["evidence_digest"] for claim in usage if claim["state"] != "complete"}
    hidden = [claim for claim in claims
              if claim not in usage or claim["evidence_digest"] not in refused]

    def rebuilt(confirmed: list[Json]) -> Json:
        known = set(map(contract.canonical_bytes, confirmed))
        return delivery.build_report(
            envelope, lambda item: item["evidence_digest"] in cited.get(
                (item["result_id"], item["obligation_id"]), ()),
            lambda item: contract.canonical_bytes(item) in known)

    return any(report == rebuilt(confirmed) for confirmed in (claims, hidden))


def delivery_expenses(envelope: Any, report: Any) -> Json:
    """Return the disjoint expenses of one delivery and every flag that is not complete.

    The caller adds purpose, category and allocation. The report must belong to exactly this
    envelope, so it is compared with a report built again from the envelope and from the
    evidence that it cites as confirmed.
    """
    delivery.validate_delivery(envelope)
    delivery.validate_report(report)
    _refuse(not _is_reproducible(envelope, report), "the report belongs to another envelope")
    project = envelope["project_id"]
    expenses = [{"expense_id": _expense_id(item["kind"], project, item["reference"]),
                 **{field: item[field] for field in ("kind", "reference", "attempt_ids", "costs")}}
                for item in delivery.reconcile_expenses(envelope)["expense_references"]]
    flags = _report_flags(report)
    return copy.deepcopy({
        "schema_version": 1, "kind": "delivery_expense_set", "project_id": project,
        "task_id": envelope["task_id"], "input_digest": report["input_digest"],
        "expenses": sorted(expenses, key=lambda item: item["expense_id"]),
        "flags": flags, "complete": not flags})


# Finished sets of deliveries

def is_delivery_expense(identifier: str) -> bool:
    """Tell whether an expense has the form of a name that `delivery_expenses` gives."""
    return _DELIVERY_EXPENSE.fullmatch(identifier) is not None


def check_flag_name(kind: Any, name: Any) -> None:
    """Require a flag that a delivery report can have."""
    contract._choice(kind, frozenset(FLAG_KINDS))
    contract._identifier(name)
    if kind in _FLAG_NAMES:
        contract._choice(name, _FLAG_NAMES[kind])


def _check_identifiers(values: Any) -> None:
    for value in delivery._records(values):
        contract._identifier(value)
    delivery._unique(values, "repeated ID")


def _check_reference(reference: Any, fields: Iterable[str]) -> None:
    contract._fields(reference, set(fields))
    for value in reference.values():
        contract._identifier(value)


def _check_claim(claim: Any) -> None:
    contract._fields(claim, {"kind", "reference", "attempt_ids", "costs"})
    contract._choice(claim["kind"], frozenset(delivery._CLAIM_REFERENCES))
    # The parent of an attempt is optional in a claim.
    fields = [name for name in delivery._CLAIM_REFERENCES[claim["kind"]]
              if name != "parent_attempt_id" or name in claim["reference"]]
    _check_reference(claim["reference"], fields)
    _refuse(not delivery._records(claim["attempt_ids"]), "a claim names no attempt")
    _check_identifiers(claim["attempt_ids"])
    delivery._validate_costs(claim["costs"])


def _check_flag(flag: Any) -> None:
    contract._fields(flag, {"kind", "name", "details"})
    check_flag_name(flag["kind"], flag["name"])
    details = delivery._records(flag["details"])
    if flag["kind"] == "conflict":
        _refuse(not details, "a conflict without a claim")
        for claim in details:
            _check_claim(claim)
        return
    _refuse(flag["kind"] == "unpriced_attempt" and bool(details), "an attempt with details")
    _check_identifiers(details)


def _check_set(found: Any) -> None:
    """Check a finished set. Only its origin stays open, which the caller has to verify."""
    contract._fields(found, _SET_FIELDS)
    contract._version(found["schema_version"])
    contract._choice(found["kind"], frozenset({_SET_KIND}))
    contract._identifier(found["project_id"])
    contract._identifier(found["task_id"])
    contract._hash(found["input_digest"])
    for item in delivery._records(found["expenses"]):
        contract._fields(item, _ITEM_FIELDS)
        contract._choice(item["kind"], frozenset(_REFERENCES))
        _check_reference(item["reference"], _REFERENCES[item["kind"]])
        _refuse(not delivery._records(item["attempt_ids"]), "an expense names no attempt")
        _check_identifiers(item["attempt_ids"])
        _refuse(item["expense_id"] != _expense_id(item["kind"], found["project_id"],
                                                  item["reference"]),
                "an expense has another ID than its reference")
    delivery._unique((item["expense_id"] for item in found["expenses"]), "repeated expense")
    for flag in delivery._records(found["flags"]):
        _check_flag(flag)
    _refuse(found["complete"] is not (not found["flags"]), "a set contradicts its flags")


def expenses_of_delivery(row: Any) -> list[Json]:
    """Return the ledger expenses of one booked delivery, or raise ValueError.

    A row names the assignments of a finished set and gives every expense of it a purpose, a
    category, shares and a time. The amounts come only from the set, whose digest is the source.
    """
    contract._fields(row, _ROW_FIELDS)
    _refuse(not delivery._records(row["assignment_ids"]), "a delivery names no assignment")
    _check_identifiers(row["assignment_ids"])
    _check_set(row["set"])
    booked: dict[str, Json] = {}
    for item in delivery._records(row["expenses"]):
        contract._fields(item, _BOOKED_FIELDS)
        contract._identifier(item["expense_id"])
        _refuse(item["expense_id"] in booked, "an expense is booked twice")
        booked[item["expense_id"]] = item
    costs = {item["expense_id"]: item["costs"] for item in row["set"]["expenses"]}
    _refuse(booked.keys() != costs.keys(), "the booked expenses are not those of the set")
    expenses = [{**item, "costs": costs[name], "source_digest": row["set"]["input_digest"]}
                for name, item in booked.items()]
    for expense in expenses:
        _check_expense(expense)
        _refuse(bool((_shares(expense) or {}).keys() - set(row["assignment_ids"])),
                "a share lies outside the delivery")
    return copy.deepcopy(expenses)
