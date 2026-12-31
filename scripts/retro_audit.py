"""Draw a repeatable sample of low-priority judgments and report what they missed.

The transform is pure. It opens no file and uses no clock, network or random generator.
A plan that existed before the judgments fixes the interval, the seed, the sample size and
the budget of the audit. The draw follows from the plan and the stored judgments alone, so
a replay gives the same cases. A malformed input raises `ValueError`.

A case counts only with a known depth, a confirmation, an independent reviewer and the
digest of exactly the packet of this case. Every other case is unresolved, and one
unresolved case withholds the miss rate. A case also stays unresolved while any answer for
it is deeper than the confirmed depth, whether or not that answer counts. It is settled when
the deeper answer is withdrawn, or when it is confirmed and every confirmed answer of another
depth is withdrawn. An answer of the critical depth is returned for escalation in any state
of the audit, because an escalation is only a warning.

A malformed expense raises `ValueError` like any other malformed input, also beside a
critical answer. The caller then calls `audit_report` again with an empty list of expenses
to get the escalations.

Only the latest input revision of an event inside the interval counts. An event that was
ordinary at first and became a finding later is therefore one judgment and not two. A finding
judged only under an older input revision drops out of the population without a trace in the
report, as soon as another finding of its event is judged under a newer revision inside the
interval.

Limits, because the records cannot show it:

- `confirmation_digest` is a statement of the caller. Nothing here looks at the evidence
  behind it or asks a verifier.
- `facts_digest` is taken as stated. The caller ensures that the facts behind it do not
  reveal the earlier judgment.
- A withdrawn answer leaves no trace here. The caller keeps the record of it.
- An auditor who later judges the same finding is no longer independent. Their earlier answer
  stops counting as soon as that judgment is passed, and the case is open again.
- All judgments of one call belong to one project. The records do not name it, so a mixture
  of projects is not discovered. Equal event IDs of two projects would be taken as one event.
- The remainder of a 64-bit number is not exactly uniform. With n judgments the chance of an
  index deviates by less than n / 2**64 of its size. For a million judgments that is below
  one part in ten million million, far less than the error of any sample.
- An expense with an unknown amount leaves the budget check a lower bound: the known amounts
  alone decide. The missing part stays visible as a null cost with its reason. If copies of
  one expense differ, the largest known amount counts against the budget.
- `frozen_at` and `recorded_at` are taken as stated. If the plan was frozen exactly at the
  start, only the order of the journal can show that it came first.
- A judgment that the caller leaves out is not discovered, unless a stored draw names it or
  its number of eligible judgments.
- Different names or sessions do not prove different persons.
- An expense belongs to one case. The same ID for two cases is a conflict.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
import hashlib
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]

DEPTHS = (1, 2)
CRITICAL_DEPTH = 5

# Why there is no draw, no packet or no miss rate
PLAN_TOO_LATE = "plan_too_late"
INTERVAL_OPEN = "interval_open"
REVIEWER_NOT_INDEPENDENT = "reviewer_not_independent"
AUDIT_MISSING = "audit_missing"
NO_ELIGIBLE = "no_eligible"
BUDGET_EXHAUSTED = "audit_budget_exhausted"
AUDIT_INCOMPLETE = "audit_incomplete"

# Why the cost of a depth is unknown. The first one that applies is reported.
NO_CASES = "no_cases"
EXPENSE_CONFLICT = "expense_conflict"
EXPENSE_UNKNOWN = "expense_unknown"
EXPENSE_MISSING = "expense_missing"

_PLAN_FIELDS = {"audit_id", "depths", "start", "end", "seed", "sample_size", "budget",
                "frozen_at"}
_JUDGMENT_FIELDS = {"event_id", "input_revision", "finding_id", "revision", "depth", "reason",
                    "reviewer", "facts_digest", "recorded_at"}
_REASSESSMENT_FIELDS = {"case", "packet_digest", "reviewer", "depth", "confirmation_digest"}
_EXPENSE_FIELDS = {"expense_id", "case", "costs", "source_digest"}
_COUNTS = ("eligible", "audited", "missed", "missed_critical", "unresolved")
_REPORT_FIELDS = {"audit_id", "plan_digest", "draw_digest", *_COUNTS, "miss_rate",
                  "cost_by_depth", "expense_ids"}


class _Case(NamedTuple):
    """The latest judgment of a finding, and the reviewers of all its known judgments."""
    judgment_id: str
    judgment: Json
    reviewers: list[Json]


class _Expense(NamedTuple):
    """All cases and known amounts that the copies of one expense name."""
    cases: set[int]
    amounts: list[Fraction]
    copies: int


Cases = Mapping[int, _Case]


# Validation

def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _count(value: Any, least: int = 0) -> None:
    _refuse(contract.validate_counter(value) < least, "invalid count")


def _check_depth(value: Any) -> None:
    _count(value, 1)
    _refuse(value > CRITICAL_DEPTH, "invalid depth")


def _amount(value: Any) -> Fraction:
    """Read a canonical decimal of at most 512 characters, the limit of the shared helper."""
    return outcomes._comparison_amount(contract.validate_decimal(value))


def _check_header(value: Any, kind: str, fields: set[str]) -> None:
    contract._fields(value, {"schema_version", "kind", *fields})
    contract._version(value["schema_version"])
    contract._choice(value["kind"], frozenset({kind}))


def _check_audit_id(value: Any) -> None:
    contract._identifier(value)
    _refuse(not value.isascii(), "an audit ID must be ASCII")


def _check_reviewer(value: Any) -> None:
    contract._fields(value, {"worker_id", "session_digest"})
    contract._identifier(value["worker_id"])
    contract._hash(value["session_digest"])


def validate_plan(plan: Any) -> Json:
    """Return a well-formed plan unchanged. One that was frozen too late is well-formed."""
    _check_header(plan, "audit_plan", _PLAN_FIELDS)
    _check_audit_id(plan["audit_id"])
    for depth in delivery._records(plan["depths"]):
        _check_depth(depth)
    _refuse(tuple(plan["depths"]) != DEPTHS, "unsupported depths")
    for field in ("start", "end", "frozen_at"):
        contract._timestamp(plan[field])
    _refuse(contract._instant(plan["start"]) >= contract._instant(plan["end"]), "empty interval")
    _count(plan["seed"])
    _count(plan["sample_size"], 1)
    budget = plan["budget"]
    contract._fields(budget, {"amount", "basis", "unit"})
    _amount(budget["amount"])
    contract._identifier(budget["basis"])
    contract._identifier(budget["unit"])
    return plan


def _check_judgment(judgment: Any) -> None:
    contract._fields(judgment, _JUDGMENT_FIELDS)
    for field in ("event_id", "finding_id", "reason"):
        contract._identifier(judgment[field])
    for field in ("input_revision", "revision"):
        _count(judgment[field], 1)
    _check_depth(judgment["depth"])
    _check_reviewer(judgment["reviewer"])
    contract._hash(judgment["facts_digest"])
    contract._timestamp(judgment["recorded_at"])


def _check_case(case: Any, cases: Cases) -> None:
    _refuse(type(case) is not int or case not in cases, "a case is not in the draw")


def _check_reassessment(answer: Any, cases: Cases) -> None:
    _check_header(answer, "audit_reassessment", _REASSESSMENT_FIELDS)
    _check_case(answer["case"], cases)
    contract._hash(answer["packet_digest"])
    _check_reviewer(answer["reviewer"])
    if delivery._is_known_observation(answer["depth"]):
        _check_depth(answer["depth"]["value"])
    if answer["confirmation_digest"] is not None:
        contract._hash(answer["confirmation_digest"])


def _check_expense(expense: Any, cases: Cases) -> None:
    contract._fields(expense, _EXPENSE_FIELDS)
    contract._identifier(expense["expense_id"])
    _check_case(expense["case"], cases)
    delivery._validate_costs(expense["costs"])
    for cost in expense["costs"]:
        if cost["value"] is not None:
            _amount(cost["value"])
    contract._hash(expense["source_digest"])


# Population and draw

def judgment_id(event_id: str, input_revision: int, finding_id: str) -> str:
    """Return the ID of a judgment. An ordinary event has the finding ID `event`."""
    contract._identifier(event_id)
    _count(input_revision, 1)
    contract._identifier(finding_id)
    return contract.content_id([event_id, input_revision, finding_id])


def _revisions(judgments: Any) -> list[list[Json]]:
    """Return the distinct judgments of each finding in the order of their revisions."""
    findings: dict[tuple[str, str], dict[tuple[int, int], Json]] = {}
    for judgment in delivery._records(judgments):
        _check_judgment(judgment)
        known = findings.setdefault((judgment["event_id"], judgment["finding_id"]), {})
        first = known.setdefault((judgment["input_revision"], judgment["revision"]), judgment)
        _refuse(first != judgment, "two judgments have the same revision")
    ordered = [[known[key] for key in sorted(known)] for known in findings.values()]
    for rows in ordered:
        times = [contract._instant(row["recorded_at"]) for row in rows]
        _refuse(times != sorted(times), "a later revision has an earlier time")
    return ordered


def _population(plan: Json, judgments: Any) -> dict[str, _Case]:
    """Return the eligible findings by the ID of their latest judgment in the interval."""
    start, end = contract._instant(plan["start"]), contract._instant(plan["end"])
    latest: list[tuple[Json, list[Json]]] = []
    revisions: dict[str, int] = {}
    for rows in _revisions(judgments):
        inside = [row for row in rows if start <= contract._instant(row["recorded_at"]) < end]
        if inside:
            event, revision = inside[-1]["event_id"], inside[-1]["input_revision"]
            revisions[event] = max(revision, revisions.get(event, revision))
            latest.append((inside[-1], [row["reviewer"] for row in rows]))
    population = {}
    for row, reviewers in latest:
        if row["depth"] in DEPTHS and row["input_revision"] == revisions[row["event_id"]]:
            identifier = judgment_id(row["event_id"], row["input_revision"], row["finding_id"])
            population[identifier] = _Case(identifier, row, reviewers)
    return population


def draw_cases(identifiers: Any, *, seed: int, audit_id: str, sample_size: int) -> list[Json]:
    """Draw IDs without replacement. All are drawn when fewer exist than planned."""
    for identifier in delivery._records(identifiers):
        contract._identifier(identifier)
    delivery._unique(identifiers, "an ID is repeated")
    _count(seed)
    _check_audit_id(audit_id)
    _count(sample_size, 1)
    remaining = sorted(identifiers)
    rows = []
    for number in range(1, min(sample_size, len(remaining)) + 1):
        text = f"{seed}:audit:{audit_id}:{number}".encode("ascii")
        index = int.from_bytes(hashlib.sha256(text).digest()[:8], "big") % len(remaining)
        rows.append({"draw": number, "remaining": len(remaining), "index": index,
                     "judgment_id": remaining.pop(index)})
    return rows


def _is_late(plan: Json) -> bool:
    return contract._instant(plan["frozen_at"]) > contract._instant(plan["start"])


def _draw_record(plan: Json, population: Mapping[str, _Case]) -> Json:
    return {"schema_version": 1, "kind": "audit_draw", "audit_id": plan["audit_id"],
            "plan_digest": contract.content_id(plan), "eligible": len(population),
            "cases": draw_cases(list(population), seed=plan["seed"], audit_id=plan["audit_id"],
                                sample_size=plan["sample_size"])}


def _outcome(name: str, record: Json | None, reason: str | None) -> Json:
    """Return the record, or withhold it with the reason."""
    return {"status": "withheld" if reason else "done", "reasons": [reason] if reason else [],
            name: None if reason else record}


def draw(plan: Any, judgments: Any, now: str) -> Json:
    """Return the draw of a plan after its interval has ended.

    A plan that was frozen after the start of its interval draws nothing.
    """
    validate_plan(plan)
    population = _population(plan, judgments)
    contract._timestamp(now)
    if _is_late(plan):
        return _outcome("draw", None, PLAN_TOO_LATE)
    if contract._instant(now) < contract._instant(plan["end"]):
        return _outcome("draw", None, INTERVAL_OPEN)
    return _outcome("draw", _draw_record(plan, population), None)


def _drawn_cases(plan: Json, population: Mapping[str, _Case], record: Any) -> dict[int, _Case]:
    """Return the cases by their number. The record must be the draw of this plan."""
    _refuse(_is_late(plan), "a late plan has no draw")
    contract._bounded_tree(record)
    expected = _draw_record(plan, population)
    _refuse(contract._encode(record) != contract._encode(expected),
            "the draw differs from its plan and judgments")
    return {row["draw"]: population[row["judgment_id"]] for row in expected["cases"]}


# Blinded packet

def _packet_record(plan: Json, number: int, case: _Case) -> Json:
    """Name the facts only.

    The judgment ID follows from event and finding, and the finding ID `event` alone
    already means depth 1. So the packet contains none of them.
    """
    return {"schema_version": 1, "kind": "audit_packet", "audit_id": plan["audit_id"],
            "case": number, "facts_digest": case.judgment["facts_digest"]}


def _is_independent(reviewer: Json, case: _Case) -> bool:
    return all(reviewer[field] != earlier[field] for earlier in case.reviewers
               for field in ("worker_id", "session_digest"))


def packet(plan: Any, judgments: Any, record: Any, case: int, reviewer: Any) -> Json:
    """Return the packet of a drawn case for a reviewer who never judged its finding."""
    validate_plan(plan)
    cases = _drawn_cases(plan, _population(plan, judgments), record)
    _check_case(case, cases)
    _check_reviewer(reviewer)
    if not _is_independent(reviewer, cases[case]):
        return _outcome("packet", None, REVIEWER_NOT_INDEPENDENT)
    return _outcome("packet", _packet_record(plan, case, cases[case]), None)


# Report

def _counts_as_answer(plan: Json, answer: Json, case: _Case) -> bool:
    return (answer["depth"]["value"] is not None and answer["confirmation_digest"] is not None
            and _is_independent(answer["reviewer"], case)
            and answer["packet_digest"] == contract.content_id(
                _packet_record(plan, answer["case"], case)))


def _settled_depths(plan: Json, answers: list[Json], cases: Cases,
                    uncounted: set[str]) -> dict[int, int]:
    """Return the new depth of each case whose counting answers agree and are the deepest."""
    counting: dict[int, set[int]] = {}
    deepest: dict[int, int] = {}
    for answer in answers:
        case, depth = answer["case"], answer["depth"]["value"]
        if depth is not None:
            deepest[case] = max(depth, deepest.get(case, depth))
        if (contract.content_id(answer) not in uncounted
                and _counts_as_answer(plan, answer, cases[case])):
            counting.setdefault(case, set()).add(depth)
    return {case: deepest[case] for case, found in counting.items() if found == {deepest[case]}}


def _escalations(answers: list[Json], settled: Mapping[int, int], cases: Cases) -> list[Json]:
    """Return each case with a critical answer, whether or not that answer counts.

    No answer is deeper than a critical one, so such a case is settled only at this depth.
    """
    critical = {answer["case"] for answer in answers
                if answer["depth"]["value"] == CRITICAL_DEPTH}
    return [{"case": case, "judgment_id": cases[case].judgment_id,
             "confirmed": case in settled} for case in sorted(critical)]


def _budget_amount(expense: Json, budget: Json) -> list[Fraction]:
    """Return the amount in the basis and unit of the budget, or nothing if it is unknown."""
    return [_amount(cost["value"]) for cost in expense["costs"]
            if (cost["basis"], cost["unit"]) == (budget["basis"], budget["unit"])
            and cost["value"] is not None]


def _joined_expenses(expenses: Any, budget: Json, cases: Cases) -> dict[str, _Expense]:
    """Join equal copies of an expense and keep the facts of differing ones."""
    copies: dict[str, dict[str, Json]] = {}
    for expense in delivery._records(expenses):
        _check_expense(expense, cases)
        copies.setdefault(expense["expense_id"], {})[contract.content_id(expense)] = expense
    return {name: _Expense({row["case"] for row in rows.values()},
                           [amount for row in rows.values()
                            for amount in _budget_amount(row, budget)], len(rows))
            for name, rows in copies.items()}


def _cost_reason(members: set[int], expenses: Iterable[_Expense]) -> str | None:
    """Return the first reason why the cost of these cases is unknown."""
    paid = {case for expense in expenses for case in expense.cases}
    reasons = {NO_CASES: not members,
               EXPENSE_CONFLICT: any(expense.copies > 1 for expense in expenses),
               EXPENSE_UNKNOWN: any(not expense.amounts for expense in expenses),
               EXPENSE_MISSING: bool(members - paid)}
    return next((reason for reason, applies in reasons.items() if applies), None)


def _depth_cost(depth: int, budget: Json, cases: Cases, expenses: Iterable[_Expense]) -> Json:
    """Return the review cost of the cases that had this depth before the audit."""
    members = {number for number, case in cases.items() if case.judgment["depth"] == depth}
    own = [expense for expense in expenses if expense.cases & members]
    reason = _cost_reason(members, own)
    total = sum((amount for expense in own for amount in expense.amounts), Fraction(0))
    return {"depth": depth, "basis": budget["basis"], "unit": budget["unit"],
            "value": None if reason else outcomes._ratio_text(total, 1), "reason": reason}


def _is_exhausted(budget: Json, expenses: Iterable[_Expense], has_open_cases: bool) -> bool:
    """Compare the known amounts with the limit, which is a lower bound of the real cost."""
    spent = sum((max(expense.amounts, default=Fraction(0)) for expense in expenses), Fraction(0))
    limit = _amount(budget["amount"])
    return spent > limit or (has_open_cases and spent == limit)


def _rate(missed: int, audited: int, reason: str | None) -> Json:
    if reason:
        return {"value": None, "reason": reason}
    share = Fraction(missed, audited)
    return {"value": f"{share.numerator}/{share.denominator}", "reason": None}


def audit_report(plan: Any, judgments: Any, record: Any, reassessments: Any,
                 expenses: Any, *, uncounted: Any = ()) -> Json:
    """Compare the answers with the original judgments and return report and escalations.

    `record` is the stored draw, or None if there is none. Without a draw no answer and no
    expense is accepted. `uncounted` are the digests of answers whose workers may not audit for a
    reason that only the caller knows. Such an answer settles no case, but it still escalates, and
    it keeps its case open while it is the deepest one.
    """
    validate_plan(plan)
    _refuse(type(uncounted) not in (list, tuple), "expected a list of digests")
    for digest in uncounted:
        contract._hash(digest)
    population = _population(plan, judgments)
    cases = {} if record is None else _drawn_cases(plan, population, record)
    for answer in delivery._records(reassessments):
        _check_reassessment(answer, cases)
    paid = _joined_expenses(expenses, plan["budget"], cases)
    settled = _settled_depths(plan, reassessments, cases, set(uncounted))
    missed = [depth for case, depth in settled.items() if depth > cases[case].judgment["depth"]]
    unresolved = len(cases) - len(settled)
    reasons = {PLAN_TOO_LATE: _is_late(plan), AUDIT_MISSING: record is None,
               NO_ELIGIBLE: not cases,
               BUDGET_EXHAUSTED: _is_exhausted(plan["budget"], paid.values(), unresolved > 0),
               AUDIT_INCOMPLETE: unresolved > 0}
    reason = next((name for name, applies in reasons.items() if applies), None)
    if reason == AUDIT_INCOMPLETE and not reassessments:
        reason = AUDIT_MISSING
    report = {"schema_version": 1, "kind": "audit_report", "audit_id": plan["audit_id"],
              "plan_digest": contract.content_id(plan),
              "draw_digest": None if record is None else contract.content_id(record),
              "eligible": len(population), "audited": len(settled), "missed": len(missed),
              "missed_critical": missed.count(CRITICAL_DEPTH), "unresolved": unresolved,
              "miss_rate": _rate(len(missed), len(settled), reason),
              "cost_by_depth": [_depth_cost(depth, plan["budget"], cases, paid.values())
                                for depth in DEPTHS],
              "expense_ids": sorted(paid)}
    return {"report": report, "escalations": _escalations(reassessments, settled, cases)}


# Check of a finished report

def _check_counts(report: Json) -> None:
    for field in _COUNTS:
        _count(report[field])
    drawn = report["audited"] + report["unresolved"]
    _refuse(not report["missed_critical"] <= report["missed"] <= report["audited"],
            "more misses than cases")
    _refuse(drawn > report["eligible"], "more cases than judgments")
    _refuse((drawn > 0) != (report["draw_digest"] is not None and report["eligible"] > 0),
            "the cases contradict the draw")


def _check_rate(report: Json) -> None:
    rate, has_draw = report["miss_rate"], report["draw_digest"] is not None
    has_cases = report["audited"] + report["unresolved"] > 0
    if delivery._is_known_observation(rate):
        _refuse(not has_cases or report["unresolved"] > 0, "a rate needs a complete audit")
        _refuse(rate != _rate(report["missed"], report["audited"], None), "invalid rate")
        return
    possible = {PLAN_TOO_LATE: not has_draw,
                AUDIT_MISSING: not has_draw or (has_cases and report["audited"] == 0),
                NO_ELIGIBLE: has_draw and not has_cases,
                BUDGET_EXHAUSTED: report["unresolved"] > 0 or bool(report["expense_ids"]),
                AUDIT_INCOMPLETE: report["unresolved"] > 0}
    _refuse(not possible.get(rate["reason"], False), "the reason contradicts the counts")


def _check_cost(row: Any, depth: int, has_expenses: bool) -> None:
    contract._fields(row, {"depth", "basis", "unit", "value", "reason"})
    _check_depth(row["depth"])
    _refuse(row["depth"] != depth, "the depths are not in order")
    contract._identifier(row["basis"])
    contract._identifier(row["unit"])
    if delivery._is_known(row):
        contract.validate_decimal(row["value"])
        _refuse(not has_expenses, "a cost needs an expense")
        return
    possible = {NO_CASES: True, EXPENSE_MISSING: True, EXPENSE_CONFLICT: has_expenses,
                EXPENSE_UNKNOWN: has_expenses}
    _refuse(not possible.get(row["reason"], False), "the reason contradicts the expenses")


def _check_costs(report: Json) -> None:
    identifiers, rows = report["expense_ids"], report["cost_by_depth"]
    for identifier in delivery._records(identifiers):
        contract._identifier(identifier)
    _refuse(identifiers != sorted(set(identifiers)), "the expenses are repeated or not in order")
    _refuse(len(delivery._records(rows)) != len(DEPTHS), "a depth has no cost")
    for depth, row in zip(DEPTHS, rows, strict=True):
        _check_cost(row, depth, bool(identifiers))
    _refuse(len({(row["basis"], row["unit"]) for row in rows}) != 1, "the bases differ")
    drawn = report["audited"] + report["unresolved"]
    used_depths = sum(row["reason"] != NO_CASES for row in rows)
    _refuse(used_depths > drawn or (drawn > 0 and not used_depths),
            "the costs contradict the cases")
    _refuse(bool(identifiers) and not drawn, "an expense has no case")


def validate_report(report: Any) -> Json:
    """Return a report unchanged if its rate, reason and counts follow from its own parts.

    The report shows no single case and no budget. So these are taken as stated: the digests,
    the count of eligible and settled cases and of misses, the amounts and their reasons, a
    late plan, and whether a missing audit had no answer at all. An exhausted budget is taken
    as stated as well, but it needs an open case or an expense.
    """
    _check_header(report, "audit_report", _REPORT_FIELDS)
    _check_audit_id(report["audit_id"])
    contract._hash(report["plan_digest"])
    if report["draw_digest"] is not None:
        contract._hash(report["draw_digest"])
    _check_counts(report)
    _check_rate(report)
    _check_costs(report)
    return report
