"""Summarize the reviews of one complete scope and correct the summary by linked revisions.

The part is pure. It opens no file and uses no clock or network. Malformed input raises
`ValueError`, and no message repeats an unchecked value.

`summarize` returns `issued` only with a proof for every task of the frozen inventory, and
otherwise `withheld` with every reason. It asks for no review and grants nothing. `accepted`
lists the tasks with a verified closure that is neither reopened nor provisional. It does not
say that their conclusions are positive, and a known defect alone removes no task from it.

Rules that keep a summary from saying more than its records:

- Copies with different content under one key are a conflict, whatever their order. The previous
  summary is a known copy of everything that it states: closure versions, corrections, judgments
  and expenses. Each of them has to be there again with equal content. Another amount withholds
  only its total, until every copy of a later call has the counted amount again.
- Only the latest closure of a task counts. No older one stands in while it is not verified.
- Every judgment and receipt is compared with the closure that it names.
- The latest input revision of an event replaces its whole earlier assessment. A finding that
  it does not repeat stays listed with the gap `finding_not_repeated`. The gap cannot tell a
  finding that has vanished from one whose new assessment is still under way.
- An unknown amount is never zero, and a saved amount that is unknown now is not used again.

A scope stays withheld until a record outside of this part changes:

- `task_missing`, `review_missing`, `acceptance_missing` and `receipt_missing` end when the named
  record arrives. The last judgment of each finding in the latest input revision has to be one
  with a critic and for a verified closure.
- `task_unlisted` ends when the foreign record is no longer passed, because an inventory is
  frozen. A larger scope is another one. For an event whose judgments all name no task it also
  ends when a later judgment names a listed one.
- `closure_unverified` for the latest closure ends when it is verified, or when a later version
  or generation is. A closure that no summary has stated can also be removed from the scope.
- `closure_unverified` for an earlier version ends only when this version is verified, because
  a judgment claims that it was, or a summary has stated it. A judgment that calls its closure
  not verified withholds nothing and stays history.
- `closure_unverified` for a reopened result without an earlier summary ends with a new verified
  closure. For an event that is not listed it ends when the closure is listed.
- `conflict_open` ends when only one content of the record is passed. If the previous summary has
  stated the record, this has to be the stated content, and a lost record has to come back. A
  judgment also needs the closure version with its evidence and the judgment that it names. A
  receipt for the event of another task ends it when it is no longer passed.
- A withheld total does not hold the summary back. It ends as described above for amounts, with
  a known amount for an unknown one.
- The highest revision has no end. It needs a new scope.

Limits, because the records cannot show it, and duties of the caller:

- All records belong to one project. They name none, so a mixture cannot be recognized here.
- All known copies are passed, with every closure version that a judgment names. A copy that
  never arrives cannot be compared.
- A summary does not state acceptance, receipts or whether the scope is managed. Each call takes
  them as they are given.
- A second conclusion needs a new input or hypothesis revision. The same key is a conflict.
- A conflict that existed before any amount was counted has no end here.
- A correction ID is an identifier of the shared contract. Other texts have to be mapped.
- Whether a digest belongs to true evidence is taken as stated.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
import copy
from fractions import Fraction
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import retro_triage as triage
import usage_telemetry_contract as contract

Json = dict[str, Any]
Basis = tuple[str, str]
Named = tuple[str, Json]  # A decision with its digest
Row = tuple[str, str | None, str | None]

TASK_MISSING, TASK_UNLISTED = "task_missing", "task_unlisted"
CLOSURE_UNVERIFIED, REVIEW_MISSING = "closure_unverified", "review_missing"
CONFLICT_OPEN = "conflict_open"
ACCEPTANCE_MISSING, RECEIPT_MISSING = "acceptance_missing", "receipt_missing"
REASONS = (TASK_MISSING, TASK_UNLISTED, CLOSURE_UNVERIFIED, REVIEW_MISSING, CONFLICT_OPEN,
           ACCEPTANCE_MISSING, RECEIPT_MISSING)
POSITIVE = ("supported_candidate", "replicated_practice", "conditional_success")
NO_SIGNAL = "no_signal"
STATUSES = (NO_SIGNAL, "refuted", "unresolved_investigation", "ineffective_remedy",
            "local_problem", "missing_data", *POSITIVE)
VERIFICATIONS = ("verified", "unverified")
ACCEPTANCES = ("accepted", "open", "unknown")
RECEIPTS = ("terminal", "open", "unknown")
CORRECTIONS = {"defect": "defect_recorded", "reopened": "result_reopened"}
CLOSURE_CHANGED, REVIEW_CHANGED = "closure_changed", "review_changed"
EXPENSES_CHANGED = "expenses_changed"
CAUSES = (*CORRECTIONS.values(), CLOSURE_CHANGED, REVIEW_CHANGED, EXPENSES_CHANGED)
EXPENSE_CONFLICT, EXPENSE_UNKNOWN = "expense_conflict", "expense_unknown"
EXPENSE_UNPRICED = "expense_unpriced"
MAX_REVISION = contract.MAX_COUNTER
# The first one that applies is the reason of a withheld total.
TOTAL_REASONS = (EXPENSE_CONFLICT, EXPENSE_UNKNOWN, EXPENSE_UNPRICED)

_SCOPE_FIELDS = ("scope_id", "inventory", "inventory_digest", "closures", "acceptance", "managed",
                 "receipts")
_CLOSURE_FIELDS = {"task_id", "event_id", "generation", "version", "closure", "evidence_digest",
                   "corrections"}
_DECISION_FIELDS = (
    "event_id", "input_revision", "finding_id", "hypothesis_revision", "subject", "depth", "trial",
    "reason", "gaps", "action", "status", "verification", "positive_allowed", "provisional",
    "cohort_digest", "seal_digest", "objection", "alternatives", "trial_ids", "outcome_digests",
    "recomputation_digest", "cap", "remaining_trials", "stop_rule", "expense_ids", "forecast_link",
    "follow_up_by", "coverage", "duration_ms", "predecessor")
_SUMMARY_FIELDS = ("scope_id", "revision", "predecessor", "tasks", "observations", "conclusions",
                   "accepted", "reopened", "totals", "conflicts", "gaps", "cause")
_STANDING_FIELDS = ("task_id", "event_id", "generation", "version", "evidence_digest")
_JUDGMENT_FIELDS = ("event_id", "finding_id", "input_revision", "hypothesis_revision", "depth",
                    "status", "verification", "provisional")
_OBSERVATION_FIELDS = {"task_id", "kind", "version", *_JUDGMENT_FIELDS, "gaps", "expense_ids",
                       "decision_digest", "history"}
_REPLACED_FIELDS = {"event_id", "finding_id", "decision_digest", "expense_ids"}


class Standing(NamedTuple):
    """The closure that counts for a task, with all corrections of its versions."""

    row: Json
    corrections: list[Json]


class Copies(NamedTuple):
    """The different known amounts of one expense, and the one that was counted last."""

    amounts: set[str]
    counted: str | None


Amounts = dict[Basis, dict[str, Copies]]


class _Reasons:
    """Collect why a summary is withheld, in one row for each reason and task."""

    def __init__(self) -> None:
        self._rows: defaultdict[tuple[str, str | None], set[str]] = defaultdict(set)

    def add(self, reason: str, task: str | None, *references: str) -> None:
        self._rows[reason, task].update(references)

    def listed(self) -> list[Json]:
        keys = sorted(self._rows, key=lambda key: (REASONS.index(key[0]), key[1] or ""))
        return [{"reason": reason, "task_id": task,
                 "references": sorted(self._rows[reason, task])} for reason, task in keys]


# Checks of the input

def _digest(value: Any) -> str:
    try:
        return contract.content_id(value)
    except RecursionError:
        raise ValueError("a record is nested too deeply") from None


def _flag(value: Any) -> None:
    triage._refuse(type(value) is not bool, "invalid flag")


def _check_state(record: Json, name: str, choices: tuple[str, ...], proven: str) -> None:
    """Check a state with its evidence. The proven state needs some."""
    triage._choice(record[name], choices)
    triage._optional_digest(record["evidence_digest"])
    triage._refuse(record[name] == proven and record["evidence_digest"] is None,
                   "a proven state names its evidence")


def _check_corrections(corrections: Any) -> None:
    for item in delivery._records(corrections):
        contract._fields(item, {"correction_id", "decision", "evidence_digest"})
        contract._identifier(item["correction_id"])
        triage._choice(item["decision"], CORRECTIONS)
        contract._hash(item["evidence_digest"])
    delivery._unique((item["correction_id"] for item in corrections), "repeated correction")


def _check_closure(row: Any) -> None:
    contract._fields(row, _CLOSURE_FIELDS)
    contract._identifier(row["task_id"])
    contract._identifier(row["event_id"])
    triage._positive(row["generation"])
    triage._positive(row["version"])
    _check_state(row, "closure", triage.CLOSURES, "verified")
    _check_corrections(row["corrections"])


def _check_receipt(row: Any) -> None:
    contract._fields(row, {"task_id", "event_id", "state", "evidence_digest"})
    contract._identifier(row["task_id"])
    contract._identifier(row["event_id"])
    _check_state(row, "state", RECEIPTS, "terminal")


def validate_scope(scope: Any) -> None:
    """Check one `review_scope`. Whether its digests belong to true evidence is not checked.

    `corrections` of a closure are only those of this closure. The digest of the inventory is
    the `content_id` of its sorted task IDs.
    """
    triage._header(scope, "review_scope", _SCOPE_FIELDS)
    contract._identifier(scope["scope_id"])
    triage._identifiers(scope["inventory"])
    triage._refuse(not scope["inventory"], "inventory_empty")
    contract._hash(scope["inventory_digest"])
    triage._refuse(_digest(sorted(scope["inventory"])) != scope["inventory_digest"],
                   "inventory_mismatch")
    for row in delivery._records(scope["closures"]):
        _check_closure(row)
    contract._fields(scope["acceptance"], {"state", "evidence_digest"})
    _check_state(scope["acceptance"], "state", ACCEPTANCES, "accepted")
    _flag(scope["managed"])
    for row in delivery._records(scope["receipts"]):
        _check_receipt(row)
    triage._refuse(not scope["managed"] and bool(scope["receipts"]), "receipts_not_expected")


def _refuse_positive(row: Json, lacks_condition: bool) -> None:
    triage._refuse(row["status"] in POSITIVE and lacks_condition, "positive_not_allowed")


def _check_judgment(row: Json) -> None:
    """Check what a decision and an observation of a summary have in common."""
    contract._identifier(row["event_id"])
    contract._identifier(row["finding_id"])
    triage._positive(row["input_revision"])
    if row["hypothesis_revision"] is not None:
        triage._positive(row["hypothesis_revision"])
    triage._refuse(contract.validate_counter(row["depth"]) not in triage.ACTIONS, "invalid depth")
    triage._choice(row["status"], STATUSES)
    triage._refuse((row["depth"] == 1) != (row["status"] == NO_SIGNAL),
                   "exactly the first depth gives no signal")
    triage._choice(row["verification"], VERIFICATIONS)
    _flag(row["provisional"])
    _refuse_positive(row, row["provisional"] or row["verification"] != "verified")
    triage._identifiers(row["gaps"])
    triage._identifiers(row["expense_ids"])


def _check_decision(row: Any) -> None:
    """Check the parts of a `review_decision` that a summary uses. The others stay statements."""
    triage._header(row, "review_decision", _DECISION_FIELDS)
    triage._check_subject(row["subject"])
    _check_judgment(row)
    triage._refuse(row["subject"]["event_id"] != row["event_id"], "a decision has another event")
    _flag(row["positive_allowed"])
    triage._refuse(row["provisional"] == triage._is_settled(row["subject"])
                   or row["positive_allowed"] and row["provisional"], "invalid standing")
    _refuse_positive(row, not row["positive_allowed"])
    triage._optional_digest(row["predecessor"])


def _check_expense(row: Any) -> None:
    triage._check_expenses([row])
    for cost in row["costs"]:
        if cost["value"] is not None:
            triage._amount(cost["value"])  # It also limits the length.


# Closures and receipts

def _joined_corrections(rows: Iterable[Json]) -> list[Json]:
    known = {item["correction_id"]: item for row in rows for item in row["corrections"]}
    return [known[name] for name in sorted(known)]


def _disputed_corrections(rows: Iterable[Json]) -> set[str]:
    """Return the IDs of corrections that have more than one content."""
    contents: defaultdict[str, set[str]] = defaultdict(set)
    for item in (item for row in rows for item in row["corrections"]):
        contents[item["correction_id"]].add(_digest(item))
    return {name for name, found in contents.items() if len(found) > 1}


class _Closures:
    """All different closure rows of a scope, and the tasks whose rows disagree."""

    def __init__(self, scope: Json) -> None:
        rows: dict[str, Json] = {}
        for row in scope["closures"]:
            plain = {**row, "corrections": _joined_corrections([row])}
            rows[_digest(plain)] = plain
        self.by_task: defaultdict[str, list[Json]] = defaultdict(list)
        self._owners: defaultdict[str, set[tuple[str, int]]] = defaultdict(set)
        for row in rows.values():
            self.by_task[row["task_id"]].append(row)
            self._owners[row["event_id"]].add((row["task_id"], row["generation"]))
        corrections = _disputed_corrections(rows.values())
        self.disputed = {task for task, found in self.by_task.items()
                         if self._disagree(found, corrections)}
        self._versions = {(row["event_id"], row["version"]): row for row in rows.values()
                          if row["task_id"] not in self.disputed}

    def _disagree(self, rows: list[Json], corrections: set[str]) -> bool:
        """Tell whether one event, version, generation or correction has two contents."""
        versions = {(row["generation"], row["version"]) for row in rows}
        events = {(row["generation"], row["event_id"]) for row in rows}
        return (len(versions) < len(rows)
                or len(events) > len({row["generation"] for row in rows})
                or any(len(self._owners[event]) > 1 for _, event in events)
                or any(item["correction_id"] in corrections
                       for row in rows for item in row["corrections"]))

    def owners(self, event: str) -> set[str]:
        """Return the tasks that claim an event, without adding an unknown one."""
        return {task for task, _ in self._owners.get(event, ())}

    def version(self, event: str, number: int) -> Json | None:
        """Return the row of one version. Tasks whose rows disagree have none."""
        return self._versions.get((event, number))

    def latest(self, task: str) -> list[Json]:
        """Return the row of the last version. Rows that disagree can be several ones."""
        rows = self.by_task.get(task, [])
        last = max(((row["generation"], row["version"]) for row in rows), default=None)
        return [row for row in rows if (row["generation"], row["version"]) == last]

    def standing(self, task: str, has_previous: bool) -> Standing | None:
        """Return the closure that counts, or None while the latest one is not verified.

        A reopened result can only correct a summary that was complete before.
        """
        row = self.latest(task)[0]
        corrections = _joined_corrections(item for item in self.by_task[task]
                                          if item["event_id"] == row["event_id"])
        is_reopened = any(item["decision"] == "reopened" for item in corrections)
        if row["closure"] != "verified" or is_reopened and not has_previous:
            return None
        return Standing(row, corrections)


def _standings(inventory: list[str], closures: _Closures, has_previous: bool,
               reasons: _Reasons) -> dict[str, Standing]:
    """Return the closure that counts for each task, and name every task without one."""
    found: dict[str, Standing] = {}
    for task in {*inventory, *closures.by_task}:
        events = {row["event_id"] for row in closures.by_task.get(task, [])}
        if task not in inventory:
            reasons.add(TASK_UNLISTED, task, *events)
        elif not events:
            reasons.add(TASK_MISSING, task)
        elif task in closures.disputed:
            reasons.add(CONFLICT_OPEN, task, *events)
        elif (standing := closures.standing(task, has_previous)) is None:
            reasons.add(CLOSURE_UNVERIFIED, task, closures.latest(task)[0]["event_id"])
        else:
            found[task] = standing
    return found


def _is_owner(event: str, task: str, closures: _Closures, reasons: _Reasons) -> bool:
    """Tell whether an event is a closure of its task, or name why it is none."""
    owners = closures.owners(event)
    if task in owners:
        return True
    if owners:
        for name in {task, *owners}:
            reasons.add(CONFLICT_OPEN, name, event)
    elif task in closures.by_task:  # Without any closure, the task is missing anyway.
        reasons.add(CLOSURE_UNVERIFIED, task, event)
    return False


def _check_receipts(scope: Json, closures: _Closures, reasons: _Reasons) -> None:
    """Require one terminal receipt for each closure. A missing task has no event for one."""
    copies: defaultdict[tuple[str, str], dict[str, Json]] = defaultdict(dict)
    for row in scope["receipts"]:
        copies[row["task_id"], row["event_id"]][_digest(row)] = row
    for (task, event), rows in copies.items():
        if task not in scope["inventory"]:
            reasons.add(TASK_UNLISTED, task, event)
        elif _is_owner(event, task, closures, reasons) and len(rows) > 1:
            reasons.add(CONFLICT_OPEN, task, event)
    terminal = {key for key, rows in copies.items()
                if any(row["state"] == "terminal" for row in rows.values())}
    for task in scope["inventory"] if scope["managed"] else ():
        events = {row["event_id"] for row in closures.latest(task)}
        if events and not any((task, event) in terminal for event in events):
            reasons.add(RECEIPT_MISSING, task, *events)


# Reviews

def _order(row: Json) -> tuple[int, int]:
    return row["input_revision"], row["hypothesis_revision"] or 0


def _chains(rows: dict[str, Json]) -> list[list[Named]] | None:
    """Order the decisions of each finding, or return None when one does not name the last."""
    groups: defaultdict[str, list[Named]] = defaultdict(list)
    for name, row in rows.items():
        groups[row["finding_id"]].append((name, row))
    for chain in groups.values():
        chain.sort(key=lambda named: _order(named[1]))
        earlier = [None, *(name for name, _ in chain[:-1])]
        if (len({_order(row) for _, row in chain}) < len(chain)
                or [row["predecessor"] for _, row in chain] != earlier):
            return None
    return list(groups.values())


def _replaced(named: Named) -> Json:
    name, row = named
    return {"event_id": row["event_id"], "finding_id": row["finding_id"],
            "decision_digest": name, "expense_ids": sorted(row["expense_ids"])}


def _observation(task: str, chain: list[Named]) -> Json:
    """Return the latest judgment of a chain with the expenses of all."""
    name, row = chain[-1]
    return {"task_id": task, "kind": row["subject"]["kind"], "version": row["subject"]["version"],
            **{field: row[field] for field in _JUDGMENT_FIELDS}, "gaps": sorted(row["gaps"]),
            "expense_ids": sorted({item for _, old in chain for item in old["expense_ids"]}),
            "decision_digest": name, "history": [old for old, _ in chain[:-1]]}


class _Review:
    """Sort the decisions of a scope into counted and replaced ones."""

    def __init__(self, inventory: list[str], closures: _Closures, standings: dict[str, Standing],
                 reviewed: set[str], reasons: _Reasons) -> None:
        self.inventory, self.closures = set(inventory), closures
        self.standings, self.reviewed, self.reasons = standings, reviewed, reasons
        self.observations: list[Json] = []
        self.replaced: defaultdict[str, list[Json]] = defaultdict(list)

    def read(self, decisions: dict[str, Json]) -> None:
        events: defaultdict[str, dict[str, Json]] = defaultdict(dict)
        for name, row in decisions.items():
            events[row["event_id"]][name] = row
        for event, rows in events.items():
            task = self._task(event, rows)
            if task is not None:
                self._add(event, task, rows)
        for task, standing in self.standings.items():
            if standing.row["event_id"] not in events:
                self.reasons.add(REVIEW_MISSING, task, standing.row["event_id"])

    def _task(self, event: str, rows: dict[str, Json]) -> str | None:
        """Return the one task of an event, or name why there is none.

        A judgment without a task name makes no statement about the task.
        """
        names = {row["subject"]["task_id"] for row in rows.values()} - {None}
        unlisted = names - self.inventory if names else {None}
        for name in unlisted:
            self.reasons.add(TASK_UNLISTED, name, event)
        if unlisted:
            return None
        names |= self.closures.owners(event)
        if len(names) == 1 and _chains(rows) is not None:
            return next(iter(names))
        for name in names:
            self.reasons.add(CONFLICT_OPEN, name, event)
        return None

    def _add(self, event: str, task: str, rows: dict[str, Json]) -> None:
        """Count or replace the judgments of one event after their comparison."""
        is_listed = bool(self.closures.owners(event))
        if not is_listed and any(row["subject"]["kind"] == "closure" for row in rows.values()):
            _is_owner(event, task, self.closures, self.reasons)
            return
        if is_listed:
            for row in rows.values():
                self._compare(row["subject"], task)
        standing = self.standings.get(task)
        if standing is None:
            return
        if is_listed and event != standing.row["event_id"]:
            self.replaced[task] += map(_replaced, rows.items())
            return
        self._count(task, rows)
        if is_listed:
            self._check_current(standing.row, task, rows)

    def _compare(self, subject: Json, task: str) -> None:
        """Compare a judgment with the closure of its own version.

        A judgment that calls its closure not verified agrees with such a row. It can only be
        history, because the latest review has to be one of a verified closure.
        """
        closure = self.closures.version(subject["event_id"], subject["version"])
        if closure is None or _has_other_evidence(subject, closure):
            self.reasons.add(CONFLICT_OPEN, task, subject["event_id"])
        if (closure is not None and closure["closure"] != "verified"
                and subject["closure"] == "verified"):
            self.reasons.add(CLOSURE_UNVERIFIED, task, subject["event_id"])

    def _count(self, task: str, rows: dict[str, Json]) -> None:
        """Count the findings of the latest input revision only."""
        last = max(row["input_revision"] for row in rows.values())
        for chain in _chains(rows) or ():
            if chain[-1][1]["input_revision"] == last:
                self.observations.append(_observation(task, chain))
            else:
                self.replaced[task] += map(_replaced, chain)

    def _check_current(self, closure: Json, task: str, rows: dict[str, Json]) -> None:
        """Require a verified review of the verified closure for each finding of the latest input.

        Only the last judgment of a finding speaks for it. The ones before it are history.
        A later version needs no new review when an earlier summary counted the same event.
        """
        last = max(row["input_revision"] for row in rows.values())
        latest = [chain[-1][1] for chain in _chains(rows) or ()
                  if chain[-1][1]["input_revision"] == last]
        lowest = 1 if closure["event_id"] in self.reviewed else closure["version"]
        if not all(row["verification"] == "verified" and row["subject"]["closure"] == "verified"
                   and row["subject"]["version"] >= lowest for row in latest):
            self.reasons.add(REVIEW_MISSING, task, closure["event_id"])


def _has_other_evidence(record: Json, closure: Json) -> bool:
    """Compare two digests. A record without one says nothing about the evidence."""
    return (None not in (record["evidence_digest"], closure["evidence_digest"])
            and record["evidence_digest"] != closure["evidence_digest"])


# Expenses

def _by_expense(rows: Iterable[tuple[Json, Json]]) -> dict[Basis, dict[str, set[str]]]:
    """Return the known amounts of each expense from pairs of expense and cost."""
    found: defaultdict[Basis, dict[str, set[str]]] = defaultdict(dict)
    for expense, cost in rows:
        known = found[cost["basis"], cost["unit"]].setdefault(expense["expense_id"], set())
        if cost["value"] is not None:
            known.add(cost["value"])
    return found


def _saved_amounts(summary: Json) -> Amounts:
    """Return the known copies of a finished summary."""
    conflicts = {(row["basis"], row["unit"], row["expense_id"]): set(row["amounts"])
                 for row in summary["conflicts"]}
    found: Amounts = {}
    for total in summary["totals"]:
        basis = total["basis"], total["unit"]
        found[basis] = {
            item["expense_id"]: Copies(
                conflicts.get((*basis, item["expense_id"]),
                              set() if item["value"] is None else {item["value"]}),
                item["counted"])
            for item in total["expenses"]}
    return found


def _merged(amounts: set[str], saved: Copies) -> Copies:
    """Join the amounts of a call with the saved copies. Neither order nor time settles them."""
    if amounts != {saved.counted}:
        if amounts and saved.counted is not None:
            amounts = amounts | {saved.counted}
        if len(saved.amounts) > 1:
            amounts = amounts | saved.amounts
    return Copies(amounts, next(iter(amounts)) if len(amounts) == 1 else saved.counted)


def _amounts(expenses: list[Json], previous: Json | None) -> Amounts:
    now = _by_expense((row, cost) for row in expenses for cost in row["costs"])
    saved = _saved_amounts(previous) if previous is not None else {}
    return {basis: {name: _merged(now.get(basis, {}).get(name, set()),
                                  saved.get(basis, {}).get(name, Copies(set(), None)))
                    for name in {*now.get(basis, {}), *saved.get(basis, {})}}
            for basis in {*now, *saved}}


def _sum(amounts: list[str]) -> str:
    """Add decimals exactly."""
    places = max(len(amount.partition(".")[2]) for amount in amounts)
    total = sum(map(triage._amount, amounts), Fraction(0)) * 10 ** places
    digits = str(total.numerator).rjust(places + 1, "0")
    whole, part = digits[:len(digits) - places], digits[len(digits) - places:].rstrip("0")
    return f"{whole}.{part}" if part else whole


def _item(name: str, copies: Copies) -> Json:
    reason = (None if len(copies.amounts) == 1 else
              EXPENSE_CONFLICT if copies.amounts else EXPENSE_UNKNOWN)
    return {"expense_id": name, "value": None if reason else next(iter(copies.amounts)),
            "counted": copies.counted, "reason": reason}


def _total(basis: Basis, found: dict[str, Copies], has_unpriced: bool) -> Json:
    items = [_item(name, found[name]) for name in sorted(found)]
    applies = {item["reason"] for item in items} | ({EXPENSE_UNPRICED} if has_unpriced else set())
    reason = next((name for name in TOTAL_REASONS if name in applies), None)
    return {"basis": basis[0], "unit": basis[1],
            "value": None if reason else _sum([item["value"] for item in items]),
            "reason": reason, "expenses": items}


def _expense_conflicts(amounts: Amounts) -> list[Json]:
    rows = [{"expense_id": name, "basis": basis, "unit": unit,
             "amounts": sorted(copies.amounts, key=triage._amount)}
            for (basis, unit), found in amounts.items()
            for name, copies in found.items() if len(copies.amounts) > 1]
    return sorted(rows, key=lambda row: (row["expense_id"], row["basis"], row["unit"]))


# Parts that follow from others

def _unpriced(tasks: list[Json], observations: list[Json], amounts: Amounts,
              stated: set[str]) -> set[str]:
    """Return the expenses without any amount. Replaced judgments have their costs as well."""
    used = {name for row in (*observations, *(old for task in tasks for old in task["replaced"]))
            for name in row["expense_ids"]}
    return (used | stated) - {name for found in amounts.values() for name in found}


def _expense_gaps(totals: list[Json], unpriced: set[str]) -> set[Row]:
    named = [{item["expense_id"]: item["reason"] for item in total["expenses"]}
             for total in totals]
    every = {name for found in named for name in found}
    return {(EXPENSE_UNPRICED, None, name) for name in unpriced} | {
        (reason, None, name) for found in named for name, reason in found.items() if reason} | {
        ("basis_not_stated", None, name) for found in named for name in every - set(found)}


def _not_repeated(task: Json, observations: list[Json]) -> list[Json]:
    """Return the replaced judgments whose finding is not counted any more.

    An event with counted findings has replaced the others by its own later revision. An event
    without any is an earlier closure, and the current one can repeat its findings.
    """
    counted: defaultdict[str, set[str]] = defaultdict(set)
    for row in observations:
        counted[row["event_id"]].add(row["finding_id"])
    current = counted.get(task["event_id"], set())
    return [old for old in task["replaced"]
            if old["event_id"] in counted or old["finding_id"] not in current]


def _review_gaps(tasks: list[Json], observations: list[Json]) -> set[Row]:
    versions = {task["event_id"]: task["version"] for task in tasks}
    gaps: set[Row] = {("finding_not_repeated", task["task_id"], old["finding_id"])
                      for task in tasks for old in _not_repeated(task, observations)}
    for row in observations:
        applies = {"review_provisional": row["kind"] == "closure" and row["provisional"],
                   "assessment_unverified": row["verification"] != "verified",
                   "version_not_reviewed": row["version"] < versions.get(row["event_id"], 1)}
        names = [*row["gaps"], *(name for name, holds in applies.items() if holds)]
        gaps |= {(name, row["task_id"], row["finding_id"]) for name in names}
    return gaps


def _listed(name: str, rows: set[Row]) -> list[Json]:
    """Return gaps or causes as sorted records."""
    ordered = sorted(rows, key=lambda row: (row[0], row[1] or "", row[2] or ""))
    return [dict(zip((name, "task_id", "reference"), row)) for row in ordered]


def _derive(tasks: list[Json], observations: list[Json], amounts: Amounts,
            stated: set[str]) -> Json:
    """Return every part of a summary that follows from the given ones."""
    unpriced = _unpriced(tasks, observations, amounts, stated)
    totals = [_total(basis, amounts[basis], bool(unpriced)) for basis in sorted(amounts)]
    reopened = [task["task_id"] for task in tasks
                if any(item["decision"] == "reopened" for item in task["corrections"])]
    provisional = {row["event_id"] for row in observations if row["provisional"]}
    return {
        "conclusions": {name: sum(row["status"] == name for row in observations)
                        for name in STATUSES},
        "accepted": [task["task_id"] for task in tasks if task["task_id"] not in reopened
                     and task["event_id"] not in provisional],
        "reopened": reopened, "totals": totals, "conflicts": _expense_conflicts(amounts),
        "gaps": _listed("gap", _expense_gaps(totals, unpriced)
                        | _review_gaps(tasks, observations))}


# Revisions

def _check_previous(previous: Any, scope: Json) -> None:
    validate_summary(previous)
    triage._refuse(previous["scope_id"] != scope["scope_id"]
                   or [task["task_id"] for task in previous["tasks"]] != sorted(scope["inventory"]),
                   "predecessor_mismatch")


def _check_kept_reviews(previous: Json, decisions: dict[str, Json], reasons: _Reasons) -> None:
    stated = [(row["task_id"], row["event_id"], {row["decision_digest"], *row["history"]})
              for row in previous["observations"]]
    stated += [(task["task_id"], old["event_id"], {old["decision_digest"]})
               for task in previous["tasks"] for old in task["replaced"]]
    for task, event, digests in stated:
        if not digests <= decisions.keys():
            reasons.add(REVIEW_MISSING, task, event)


def _check_kept_closures(previous: Json, closures: _Closures, reasons: _Reasons) -> None:
    """Find each stated closure version again with equal content."""
    for task in previous["tasks"]:
        row = closures.version(task["event_id"], task["version"])
        listed = [item for found in closures.by_task[task["task_id"]]
                  if found["event_id"] == task["event_id"] for item in found["corrections"]]
        if (row is None or row["generation"] != task["generation"]
                or _has_other_evidence(task, row)
                or any(item not in listed for item in task["corrections"])):
            reasons.add(CONFLICT_OPEN, task["task_id"], task["event_id"])
        if row is not None and row["closure"] != "verified":
            reasons.add(CLOSURE_UNVERIFIED, task["task_id"], task["event_id"])


def _check_kept_expenses(previous: Json, decisions: dict[str, Json], expenses: list[Json],
                         reasons: _Reasons) -> None:
    """Find each stated expense again. One without an amount can also be named by a judgment."""
    given = {row["expense_id"] for row in expenses}
    named = {name for row in decisions.values() for name in row["expense_ids"]}
    lost = ({item["expense_id"] for total in previous["totals"] for item in total["expenses"]}
            - given) | (_stated_unpriced(previous) - given - named)
    if lost:
        reasons.add(CONFLICT_OPEN, None, *lost)


def _task_causes(old: Json, new: Json, is_judged_anew: bool) -> set[Row]:
    task, event = new["task_id"], new["event_id"]
    causes: set[Row] = {(CORRECTIONS[item["decision"]], task, item["correction_id"])
                        for item in new["corrections"] if item not in old["corrections"]}
    if any(old[name] != new[name] for name in _STANDING_FIELDS):
        causes.add((CLOSURE_CHANGED, task, event))
    if is_judged_anew or old["replaced"] != new["replaced"]:
        causes.add((REVIEW_CHANGED, task, event))
    return causes


def _causes(old: Json, new: Json) -> list[Json]:
    """Name everything that differs. Both summaries have the same tasks in the same order."""
    causes: set[Row] = set()
    for before, after in zip(old["tasks"], new["tasks"]):
        first, second = ([row for row in part["observations"]
                          if row["task_id"] == after["task_id"]] for part in (old, new))
        causes |= _task_causes(before, after, first != second)
    if old["totals"] != new["totals"] or _stated_unpriced(old) != _stated_unpriced(new) \
            or old["conflicts"] != new["conflicts"]:
        causes.add((EXPENSES_CHANGED, None, None))
    return _listed("cause", causes)


def _revision(scope_id: str, content: Json, previous: Json | None) -> Json:
    """Return the saved summary for equal content, and otherwise the next linked one."""
    head = {"schema_version": 1, "kind": "review_summary", "scope_id": scope_id}
    if previous is None:
        return {**head, "revision": 1, "predecessor": None, **content, "cause": None}
    if all(previous[name] == value for name, value in content.items()):
        return previous
    triage._refuse(previous["revision"] >= MAX_REVISION, "revision_exhausted")
    return {**head, "revision": previous["revision"] + 1, "predecessor": _digest(previous),
            **content, "cause": _causes(previous, content)}


def _check_inputs(scope: Any, decisions: Any, expenses: Any, previous: Any) -> None:
    validate_scope(scope)
    for row in delivery._records(decisions):
        _check_decision(row)
    for row in delivery._records(expenses):
        _check_expense(row)
    if previous is not None:
        _check_previous(previous, scope)


def summarize(scope: Any, decisions: Any, expenses: Any, previous: Any) -> Json:
    """Return `{status, reasons, summary}` for one `review_scope`.

    `decisions` are all `review_decision` records of the scope, `expenses` all known copies of
    its expenses and `previous` the last issued summary or None. Equal content returns this
    saved summary again.
    """
    _check_inputs(scope, decisions, expenses, previous)
    named, reasons = {_digest(row): row for row in decisions}, _Reasons()
    closures = _Closures(scope)
    standings = _standings(scope["inventory"], closures, previous is not None, reasons)
    _check_receipts(scope, closures, reasons)
    if scope["acceptance"]["state"] != "accepted":
        reasons.add(ACCEPTANCE_MISSING, None)
    reviewed = {task["event_id"] for task in previous["tasks"]} if previous is not None else set()
    review = _Review(scope["inventory"], closures, standings, reviewed, reasons)
    review.read(named)
    if previous is not None:
        _check_kept_reviews(previous, named, reasons)
        _check_kept_closures(previous, closures, reasons)
        _check_kept_expenses(previous, named, expenses, reasons)
    if found := reasons.listed():
        return {"status": "withheld", "reasons": found, "summary": None}
    content = _content(standings, review, expenses, previous)
    return {"status": "issued", "reasons": [],
            "summary": copy.deepcopy(_revision(scope["scope_id"], content, previous))}


def _content(standings: dict[str, Standing], review: _Review, expenses: list[Json],
             previous: Json | None) -> Json:
    tasks = [{**{name: standing.row[name] for name in _STANDING_FIELDS},
              "corrections": standing.corrections, "replaced": review.replaced[task]}
             for task, standing in standings.items()]
    ordered = _ordered(tasks, review.observations)
    stated = {row["expense_id"] for row in expenses if not row["costs"]}
    return {**ordered, **_derive(ordered["tasks"], ordered["observations"],
                                 _amounts(expenses, previous), stated)}


def _ordered(tasks: list[Json], observations: list[Json]) -> Json:
    """Return both lists in their fixed order, which does not depend on the input."""
    return {
        "tasks": [{**task,
                   "corrections": sorted(task["corrections"],
                                         key=lambda item: item["correction_id"]),
                   "replaced": sorted(({**old, "expense_ids": sorted(old["expense_ids"])}
                                       for old in task["replaced"]),
                                      key=lambda old: old["decision_digest"])}
                  for task in sorted(tasks, key=lambda task: task["task_id"])],
        "observations": [{**row, "gaps": sorted(row["gaps"]),
                          "expense_ids": sorted(row["expense_ids"])}
                         for row in sorted(observations, key=lambda row: (row["event_id"],
                                                                          row["finding_id"]))]}


# Check of a finished summary

def _check_task(task: Any) -> None:
    contract._fields(task, {*_STANDING_FIELDS, "corrections", "replaced"})
    contract._identifier(task["task_id"])
    contract._identifier(task["event_id"])
    triage._positive(task["generation"])
    triage._positive(task["version"])
    contract._hash(task["evidence_digest"])
    _check_corrections(task["corrections"])
    for old in delivery._records(task["replaced"]):
        contract._fields(old, _REPLACED_FIELDS)
        contract._identifier(old["event_id"])
        contract._identifier(old["finding_id"])
        contract._hash(old["decision_digest"])
        triage._identifiers(old["expense_ids"])


def _check_observation(row: Any, tasks: dict[str, Json]) -> None:
    contract._fields(row, _OBSERVATION_FIELDS)
    _check_judgment(row)
    contract._identifier(row["task_id"])
    triage._choice(row["kind"], triage.SUBJECT_KINDS)
    triage._positive(row["version"])
    contract._hash(row["decision_digest"])
    triage._digests(row["history"])
    triage._refuse(row["task_id"] not in {task["task_id"] for task in tasks.values()},
                   "an observation of another task")
    triage._refuse(row["kind"] == "signal" and not row["provisional"],
                   "a signal is always provisional")
    task = tasks.get(row["event_id"])
    if task is None:
        triage._refuse(row["kind"] == "closure", "an observation of another closure")
        return
    triage._refuse(row["kind"] != "closure" or row["task_id"] != task["task_id"]
                   or row["version"] > task["version"] or row["verification"] != "verified",
                   "a closure without its verified review")


def _check_rows(summary: Json) -> None:
    """Check tasks and observations, and that each judgment appears once."""
    for task in delivery._records(summary["tasks"]):
        _check_task(task)
    triage._refuse(not summary["tasks"], "a summary needs a task")
    delivery._unique((task["task_id"] for task in summary["tasks"]), "repeated task")
    delivery._unique((task["event_id"] for task in summary["tasks"]), "repeated event")
    tasks = {task["event_id"]: task for task in summary["tasks"]}
    for row in delivery._records(summary["observations"]):
        _check_observation(row, tasks)
    counted = delivery._unique(((row["event_id"], row["finding_id"])
                                for row in summary["observations"]), "repeated observation")
    triage._refuse(not {event for event, _ in counted} >= set(tasks), "a task without a review")
    replaced = [old for task in summary["tasks"] for old in task["replaced"]]
    triage._refuse(any((old["event_id"], old["finding_id"]) in counted for old in replaced),
                   "a judgment is counted and replaced")
    names = [name for row in summary["observations"]
             for name in (row["decision_digest"], *row["history"])]
    delivery._unique([*names, *(old["decision_digest"] for old in replaced)], "repeated decision")


def _check_totals(summary: Json) -> None:
    """Check the shape of all amounts. The comparison with the derived ones comes later."""
    for total in delivery._records(summary["totals"]):
        contract._fields(total, {"basis", "unit", "value", "reason", "expenses"})
        contract._identifier(total["basis"])
        contract._identifier(total["unit"])
        for item in delivery._records(total["expenses"]):
            contract._fields(item, {"expense_id", "value", "counted", "reason"})
            contract._identifier(item["expense_id"])
            for amount in (item["value"], item["counted"]):
                if amount is not None:
                    triage._amount(amount)
        triage._refuse(not total["expenses"], "a total needs an expense")
    for row in delivery._records(summary["conflicts"]):
        contract._fields(row, {"expense_id", "basis", "unit", "amounts"})
        for name in ("expense_id", "basis", "unit"):
            contract._identifier(row[name])
        for amount in delivery._records(row["amounts"]):
            triage._amount(amount)


def _check_counted(copies: Copies, is_first: bool) -> None:
    """A known amount is the counted one. Without it only a later revision can name one."""
    if len(copies.amounts) == 1:
        triage._refuse(copies.counted not in copies.amounts, "another amount was counted")
    elif copies.counted is not None:
        triage._refuse(is_first or bool(copies.amounts) and copies.counted not in copies.amounts,
                       "a counted amount without its copy")


def _stated_unpriced(summary: Json) -> set[str]:
    return {row["reference"] for row in summary["gaps"]
            if row["gap"] == EXPENSE_UNPRICED and row["task_id"] is None}


def _check_gaps(gaps: Any) -> None:
    for row in delivery._records(gaps):
        contract._fields(row, {"gap", "task_id", "reference"})
        contract._identifier(row["gap"])
        contract._identifier(row["reference"])
        if row["task_id"] is not None:
            contract._identifier(row["task_id"])


def _possible_causes(summary: Json) -> set[Row]:
    """Return every cause that the records of a summary allow."""
    causes: set[Row] = {(EXPENSES_CHANGED, None, None)}
    for task in summary["tasks"]:
        causes |= {(name, task["task_id"], task["event_id"])
                   for name in (CLOSURE_CHANGED, REVIEW_CHANGED)}
        causes |= {(CORRECTIONS[item["decision"]], task["task_id"], item["correction_id"])
                   for item in task["corrections"]}
    return causes


def _check_link(summary: Json) -> None:
    """Exactly a later revision names its predecessor and at least one cause."""
    is_first = summary["revision"] == 1
    triage._optional_digest(summary["predecessor"])
    triage._refuse(is_first != (summary["predecessor"] is None)
                   or is_first != (summary["cause"] is None), "invalid link")
    if is_first:
        return
    rows: list[Row] = []
    for row in delivery._records(summary["cause"]):
        contract._fields(row, {"cause", "task_id", "reference"})
        triage._choice(row["cause"], CAUSES)
        for name in ("task_id", "reference"):
            if row[name] is not None:
                contract._identifier(row[name])
        rows.append((row["cause"], row["task_id"], row["reference"]))
    triage._refuse(not rows or not _possible_causes(summary) >= set(rows)
                   or summary["cause"] != _listed("cause", set(rows)), "invalid cause")


def validate_summary(summary: Any) -> None:
    """Derive a finished `review_summary` again from its tasks, observations and amounts.

    Taken as stated: the scope and its completeness, the rows of tasks and observations with
    their digests, the replaced judgments of earlier events, the amounts, the amount that was
    counted last, an expense without any amount that no judgment names, the predecessor, and
    whether the causes are the complete difference from it.
    """
    triage._header(summary, "review_summary", _SUMMARY_FIELDS)
    contract._identifier(summary["scope_id"])
    triage._positive(summary["revision"])
    _check_rows(summary)
    _check_link(summary)
    _check_totals(summary)
    _check_gaps(summary["gaps"])
    amounts = _saved_amounts(summary)
    for copies in (copies for found in amounts.values() for copies in found.values()):
        _check_counted(copies, summary["revision"] == 1)
    ordered = _ordered(summary["tasks"], summary["observations"])
    derived = {**summary, **ordered,
               **_derive(ordered["tasks"], ordered["observations"], amounts,
                         _stated_unpriced(summary))}
    triage._refuse(_digest(derived) != _digest(summary), "summary_not_derived")
