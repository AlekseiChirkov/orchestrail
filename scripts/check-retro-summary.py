#!/usr/bin/env python3
"""Offline checks for the summary of a complete scope and its linked corrections.

All names, digests and amounts are synthetic. They describe no task, model or price.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import copy
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/retro_summary.py"
Json = dict[str, Any]
Place = tuple[Any, ...]


def load_module(path: Path) -> ModuleType | None:
    """Load a script by path, or return None while its file does not exist."""
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


summary: Any = load_module(MODULE)

# The order of the reasons in every answer
REASONS = ("task_missing", "task_unlisted", "closure_unverified", "review_missing",
           "conflict_open", "acceptance_missing", "receipt_missing")
POSITIVE = ("supported_candidate", "replicated_practice", "conditional_success")
STATUSES = ("no_signal", "refuted", "unresolved_investigation", "ineffective_remedy",
            "local_problem", "missing_data", *POSITIVE)
SUMMARY_FIELDS = {"schema_version", "kind", "scope_id", "revision", "predecessor", "tasks",
                  "observations", "conclusions", "accepted", "reopened", "totals", "conflicts",
                  "gaps", "cause"}
TASK_FIELDS = {"task_id", "event_id", "generation", "version", "evidence_digest", "corrections",
               "replaced"}
OBSERVATION_FIELDS = {"task_id", "kind", "version", "event_id", "finding_id", "input_revision",
                      "hypothesis_revision", "depth", "status", "verification", "provisional",
                      "gaps", "expense_ids", "decision_digest", "history"}
# Parts of a decision that a summary neither reads nor repeats
STATED = {"trial", "reason", "action", "cohort_digest", "seal_digest", "objection",
          "alternatives", "trial_ids", "outcome_digests", "recomputation_digest", "cap",
          "remaining_trials", "stop_rule", "forecast_link", "follow_up_by", "coverage",
          "duration_ms"}
MARKER = "marker"
JUNK = ([[MARKER]], 7.5, 7, None, True, {MARKER: {MARKER: []}}, f"{MARKER}\ud800")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def digest(value: Any) -> str:
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def make_correction(decision: str, correction_id: str = "correction-1") -> Json:
    return {"correction_id": correction_id, "decision": decision,
            "evidence_digest": sha(correction_id)}


def make_closure(number: int = 1, **changes: Any) -> Json:
    return {"task_id": f"task-{number}", "event_id": f"event-{number}", "generation": 1,
            "version": 1, "closure": "verified", "evidence_digest": sha(f"closure {number}"),
            "corrections": [], **changes}


def make_receipt(number: int = 1, **changes: Any) -> Json:
    return {"task_id": f"task-{number}", "event_id": f"event-{number}", "state": "terminal",
            "evidence_digest": sha(f"receipt {number}"), **changes}


def make_scope(size: int = 3, managed: bool = False, **changes: Any) -> Json:
    numbers = range(1, size + 1)
    inventory = [f"task-{number}" for number in numbers]
    return {"schema_version": 1, "kind": "review_scope", "scope_id": "scope-1",
            "inventory": inventory, "inventory_digest": digest(sorted(inventory)),
            "closures": [make_closure(number) for number in numbers],
            "acceptance": {"state": "accepted", "evidence_digest": sha("acceptance")},
            "managed": managed,
            "receipts": [make_receipt(number) for number in numbers] if managed else [],
            **changes}


def make_subject(number: int = 1, **changes: Any) -> Json:
    return {"kind": "closure", "event_id": f"event-{number}", "version": 1,
            "task_id": f"task-{number}", "closure": "verified", "delivery": "complete",
            "parent": "none", "evidence_digest": sha(f"closure {number}"), **changes}


def make_decision(number: int = 1, finding_id: str = "event", status: str = "no_signal",
                  subject: Json | None = None, **changes: Any) -> Json:
    """Build a decision about the closure of one task, or about the given subject."""
    subject = make_subject(number) if subject is None else subject
    settled = (subject["closure"] == "verified" and subject["parent"] in ("none", "closed")
               and subject["delivery"] in ("not_managed", "complete"))
    return {"schema_version": 1, "kind": "review_decision", "event_id": subject["event_id"],
            "input_revision": 1, "finding_id": finding_id, "hypothesis_revision": None,
            "subject": subject, "depth": 1 if status == "no_signal" else 3, "trial": "none",
            "reason": "ordinary_result", "gaps": [], "action": "verify_with_critic",
            "status": status, "verification": "verified", "positive_allowed": settled,
            "provisional": not settled, "cohort_digest": sha("cohort"),
            "seal_digest": sha("seal"), "objection": None, "alternatives": [], "trial_ids": [],
            "outcome_digests": [], "recomputation_digest": None, "cap": None,
            "remaining_trials": 0, "stop_rule": "Stop after one pair.", "expense_ids": [],
            "forecast_link": None, "follow_up_by": None, "coverage": None, "duration_ms": None,
            "predecessor": None, **changes}


def make_signal(number: int = 1, status: str = "local_problem", **changes: Any) -> Json:
    """Build a decision about a signal that came before the closure of a task."""
    subject = make_subject(number, kind="signal", event_id=f"signal-{number}",
                           closure="unverified", delivery="provisional", evidence_digest=None)
    return make_decision(number, "finding-1", status, subject, **changes)


def make_revision(earlier: Json, **changes: Any) -> Json:
    """Build the next assessment of the same observation."""
    return {**earlier, "input_revision": earlier["input_revision"] + 1,
            "predecessor": digest(earlier), **changes}


def make_cost(value: str | None = "4", basis: str = "list-price", unit: str = "usd") -> Json:
    return {"basis": basis, "unit": unit, "value": value,
            "reason": "not_recorded" if value is None else None}


def make_expense(expense_id: str = "expense-1", *costs: Json, source: str = "source") -> Json:
    return {"expense_id": expense_id, "costs": list(costs) or [make_cost()],
            "source_digest": sha(source)}


def make_decisions(size: int = 3) -> list[Json]:
    return [make_decision(number) for number in range(1, size + 1)]


def reason(code: str, task_id: str | None = None, *references: str) -> Json:
    return {"reason": code, "task_id": task_id, "references": sorted(references)}


def gap(code: str, task_id: str | None, reference: str) -> Json:
    return {"gap": code, "task_id": task_id, "reference": reference}


def cause(code: str, task_id: str | None = None, reference: str | None = None) -> Json:
    return {"cause": code, "task_id": task_id, "reference": reference}


def counts(**known: int) -> Json:
    return {**dict.fromkeys(STATUSES, 0), **known}


def row_of(result: Json, task_id: str) -> Json:
    return next(row for row in result["tasks"] if row["task_id"] == task_id)


def amounts_of(result: Json) -> dict[tuple[str, str], tuple[str | None, str | None]]:
    return {(row["basis"], row["unit"]): (row["value"], row["reason"])
            for row in result["totals"]}


def paths(value: Any, prefix: Place = ()) -> Iterator[Place]:
    """Give the path of every container and every value of a record."""
    yield prefix
    items = value.items() if isinstance(value, dict) else (
        enumerate(value) if isinstance(value, list) else ())
    for key, child in items:
        yield from paths(child, (*prefix, key))


def at(value: Any, path: Place) -> Any:
    for key in path:
        value = value[key]
    return value


def replaced(value: Any, path: Place, new: Any) -> Any:
    if not path:
        return copy.deepcopy(new)
    result = copy.deepcopy(value)
    at(result, path[:-1])[path[-1]] = copy.deepcopy(new)
    return result


def same(first: Any, second: Any) -> bool:
    return type(first) is type(second) and first == second


class Suite(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.assertIsNotNone(summary, "scripts/retro_summary.py does not exist")

    def issue(self, scope: Json, decisions: list[Json], expenses: list[Json] | None = None,
              previous: Json | None = None) -> Json:
        """Return an issued summary that the check of finished summaries accepts."""
        answer = summary.summarize(scope, decisions, expenses or [], previous)
        self.assertEqual((answer["status"], answer["reasons"]), ("issued", []))
        summary.validate_summary(answer["summary"])
        return answer["summary"]

    def assert_withheld(self, reasons: list[Json], scope: Json, decisions: list[Json],
                        expenses: list[Json] | None = None,
                        previous: Json | None = None) -> None:
        self.assertEqual(summary.summarize(scope, decisions, expenses or [], previous),
                         {"status": "withheld", "reasons": reasons, "summary": None})

    def assert_refused(self, call: Callable[[], Any], code: str | None = None) -> None:
        with self.assertRaises(ValueError) as caught:
            call()
        self.assertNotIn(MARKER, str(caught.exception))
        if code is not None:
            self.assertEqual(str(caught.exception), code)

    def assert_junk_refused(self, record: Any, check: Callable[[Any], Any],
                            allowed: Callable[[Place, Any], bool | None]) -> None:
        """Put a wrong type at every place. None allows both answers, but no other error."""
        check(record)
        for path, junk in itertools.product(paths(record), JUNK):
            if same(at(record, path), junk):
                continue
            changed = replaced(record, path, junk)
            with self.subTest(path=path, junk=type(junk).__name__):
                if allowed(path, junk) is None:
                    try:
                        check(changed)
                    except ValueError as error:
                        self.assertNotIn(MARKER, str(error))
                elif allowed(path, junk):
                    check(changed)
                else:
                    self.assert_refused(lambda: check(changed))

    def assert_fields_exact(self, record: Any, check: Callable[[Any], Any]) -> None:
        """Every object refuses a missing field and an additional field."""
        for path in paths(record):
            target = at(record, path)
            if not isinstance(target, dict):
                continue
            for name in target:
                changed = copy.deepcopy(record)
                del at(changed, path)[name]
                with self.subTest(path=path, missing=name):
                    self.assert_refused(lambda: check(changed))
            changed = copy.deepcopy(record)
            at(changed, path)[MARKER] = 1
            with self.subTest(path=path, added=True):
                self.assert_refused(lambda: check(changed))


class ScopeStoryTest(Suite):
    def test_a_missing_task_event_holds_the_summary_back_and_is_named(self) -> None:
        scope = make_scope()
        scope["closures"].pop()

        self.assert_withheld([reason("task_missing", "task-3")], scope, make_decisions(2))

    def test_replays_and_a_shared_response_count_once(self) -> None:
        decisions = [make_decision(1, expense_ids=["response-1"]),
                     make_decision(2, "finding-1", "local_problem",
                                   expense_ids=["response-1", "response-2"]),
                     make_decision(3)]
        expenses = [make_expense("response-1", make_cost("4"), source="report 1"),
                    make_expense("response-1", make_cost("4"), source="report 2"),
                    make_expense("response-2", make_cost("0.5"))]
        once = self.issue(make_scope(), decisions, expenses)
        replayed = self.issue(make_scope(), decisions * 3, expenses * 2)

        self.assertEqual(replayed, once)
        self.assertEqual(once["conclusions"], counts(no_signal=2, local_problem=1))
        self.assertEqual(len(once["observations"]), 3)
        self.assertEqual(amounts_of(once), {("list-price", "usd"): ("4.5", None)})
        self.assertEqual((once["revision"], once["predecessor"], once["cause"]), (1, None, None))
        self.assertEqual(once["accepted"], ["task-1", "task-2", "task-3"])

    def test_a_later_defect_gives_a_linked_revision_without_a_review(self) -> None:
        first = self.issue(make_scope(), make_decisions())
        saved = copy.deepcopy(first)
        scope = make_scope()
        # The proof of the defect is a new version of the same closure.
        scope["closures"].append(make_closure(2, version=2, corrections=[
            make_correction("defect")], evidence_digest=sha("closure 2 with defect")))
        answer = summary.summarize(scope, make_decisions(), [], first)
        second = self.issue(scope, make_decisions(), previous=first)

        self.assertEqual(set(answer), {"status", "reasons", "summary"})
        self.assertEqual(answer["reasons"], [])
        self.assertEqual(first, saved)
        self.assertEqual((second["revision"], second["predecessor"]), (2, digest(first)))
        self.assertEqual(second["cause"], [cause("closure_changed", "task-2", "event-2"),
                                           cause("defect_recorded", "task-2", "correction-1")])
        self.assertEqual(second["observations"], first["observations"])
        self.assertEqual(row_of(second, "task-2")["corrections"], [make_correction("defect")])
        self.assertEqual(second["gaps"], [gap("version_not_reviewed", "task-2", "event")])
        # A defect does not reopen the result.
        self.assertEqual(second["accepted"], ["task-1", "task-2", "task-3"])

    def test_equal_inputs_return_the_saved_summary(self) -> None:
        first = self.issue(make_scope(), make_decisions(), [make_expense()])
        scope = make_scope()
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        second = self.issue(scope, make_decisions(), [make_expense()], first)

        self.assertEqual(self.issue(make_scope(), make_decisions(), [make_expense()], first),
                         first)
        self.assertEqual(self.issue(scope, make_decisions() * 2, [make_expense()] * 2, second),
                         second)
        self.assertEqual(second["cause"], [cause("defect_recorded", "task-1", "correction-1")])


class WithheldTest(Suite):
    """Each reason has its own task, so that any two of them can appear together."""

    SIZE = 5

    @staticmethod
    def drop_task(scope: Json, decisions: list[Json]) -> Json:
        scope["closures"] = [row for row in scope["closures"] if row["task_id"] != "task-1"]
        decisions[:] = [row for row in decisions if row["event_id"] != "event-1"]
        return reason("task_missing", "task-1")

    @staticmethod
    def add_unlisted(scope: Json, decisions: list[Json]) -> Json:
        scope["closures"].append(make_closure(9))
        return reason("task_unlisted", "task-9", "event-9")

    @staticmethod
    def open_closure(scope: Json, decisions: list[Json]) -> Json:
        next(row for row in scope["closures"] if row["task_id"] == "task-2").update(
            closure="unknown", evidence_digest=None)
        return reason("closure_unverified", "task-2", "event-2")

    @staticmethod
    def drop_review(scope: Json, decisions: list[Json]) -> Json:
        decisions[:] = [row for row in decisions if row["event_id"] != "event-3"]
        return reason("review_missing", "task-3", "event-3")

    @staticmethod
    def add_copy(scope: Json, decisions: list[Json]) -> Json:
        decisions.append(make_decision(4, expense_ids=["expense-1"]))
        return reason("conflict_open", "task-4", "event-4")

    @staticmethod
    def drop_acceptance(scope: Json, decisions: list[Json]) -> Json:
        scope["acceptance"] = {"state": "unknown", "evidence_digest": None}
        return reason("acceptance_missing")

    @staticmethod
    def drop_receipt(scope: Json, decisions: list[Json]) -> Json:
        scope["receipts"] = [row for row in scope["receipts"] if row["task_id"] != "task-5"]
        return reason("receipt_missing", "task-5", "event-5")

    def breakers(self) -> tuple[Callable[[Json, list[Json]], Json], ...]:
        return (self.drop_task, self.add_unlisted, self.open_closure, self.drop_review,
                self.add_copy, self.drop_acceptance, self.drop_receipt)

    def withhold(self, *breakers: Callable[[Json, list[Json]], Json]) -> None:
        scope, decisions = make_scope(self.SIZE, managed=True), make_decisions(self.SIZE)
        expected = [breaker(scope, decisions) for breaker in breakers]
        self.assert_withheld(expected, scope, decisions, [make_expense()])

    def test_the_complete_scope_is_issued(self) -> None:
        self.issue(make_scope(self.SIZE, managed=True), make_decisions(self.SIZE))

    def test_every_reason_is_reached_alone(self) -> None:
        reached = []
        for breaker in self.breakers():
            with self.subTest(breaker=breaker.__name__):
                self.withhold(breaker)
                reached.append(breaker(make_scope(self.SIZE, managed=True), [])["reason"])

        self.assertEqual(tuple(reached), REASONS)

    def test_every_pair_and_all_reasons_are_reported_together(self) -> None:
        for pair in itertools.combinations(self.breakers(), 2):
            with self.subTest(pair=[breaker.__name__ for breaker in pair]):
                self.withhold(*pair)
        self.withhold(*self.breakers())

    def test_a_reason_names_every_task_that_it_concerns(self) -> None:
        scope = make_scope()
        scope["closures"] = scope["closures"][:1]

        self.assert_withheld([reason("task_missing", "task-2"), reason("task_missing", "task-3")],
                             scope, make_decisions(1))

    def test_a_decision_or_receipt_outside_the_inventory_is_unlisted(self) -> None:
        scope = make_scope(managed=True)

        self.assert_withheld([reason("task_unlisted", "task-9", "event-9")], scope,
                             [*make_decisions(), make_decision(9)])
        scope["receipts"].append(make_receipt(9))
        self.assert_withheld([reason("task_unlisted", "task-9", "event-9")], scope,
                             make_decisions())

    def test_a_review_without_a_task_name_belongs_to_no_listed_task(self) -> None:
        signal = make_signal(1)
        signal["subject"]["task_id"] = None

        self.assert_withheld([reason("task_unlisted", None, "signal-1")], make_scope(),
                             [*make_decisions(), signal])

    def test_a_reviewed_closure_that_the_scope_does_not_list_is_unverified(self) -> None:
        other = make_decision(subject=make_subject(1, event_id="event-1b"))

        self.assert_withheld([reason("closure_unverified", "task-1", "event-1b")], make_scope(),
                             [*make_decisions(), other])

    def test_only_a_verified_review_of_the_verified_closure_is_a_review(self) -> None:
        before = make_subject(1, closure="unverified", evidence_digest=None)
        for name, decision in {
                "no critic": make_decision(verification="unverified"),
                "before the closure": make_decision(status="missing_data", subject=before),
                "one finding of two": make_decision(1, "finding-2", "missing_data",
                                                    verification="unverified")}.items():
            others = [make_decision(1, "finding-1", "local_problem")] * (name[:3] == "one")
            with self.subTest(name=name):
                self.assert_withheld([reason("review_missing", "task-1", "event-1")],
                                     make_scope(), [*make_decisions()[1:], decision, *others])

    def test_a_later_assessment_without_a_critic_does_not_fall_back_to_the_earlier_one(
            self) -> None:
        first = make_decision(1)
        later = make_revision(first, verification="unverified")

        self.assert_withheld([reason("review_missing", "task-1", "event-1")], make_scope(),
                             [*make_decisions(), later])

    def test_a_first_summary_needs_a_review_of_the_current_version(self) -> None:
        scope = make_scope()
        scope["closures"].append(make_closure(1, version=2, evidence_digest=sha("version 2")))

        self.assert_withheld([reason("review_missing", "task-1", "event-1")], scope,
                             make_decisions())
        current = make_decision(subject=make_subject(1, version=2,
                                                     evidence_digest=sha("version 2")))
        self.assertEqual(self.issue(scope, [current, *make_decisions()[1:]])["gaps"], [])

    def test_a_managed_scope_needs_a_terminal_receipt_for_the_current_event(self) -> None:
        for name, receipt in {
                "open": make_receipt(1, state="open"),
                "unknown": make_receipt(1, state="unknown", evidence_digest=None)}.items():
            scope = make_scope(managed=True)
            scope["receipts"][0] = receipt
            with self.subTest(name=name):
                self.assert_withheld([reason("receipt_missing", "task-1", "event-1")], scope,
                                     make_decisions())

    def test_an_unmanaged_scope_needs_no_receipt_and_accepts_none(self) -> None:
        self.issue(make_scope(managed=False), make_decisions())
        scope = make_scope(receipts=[make_receipt()])

        self.assert_refused(lambda: summary.summarize(scope, make_decisions(), [], None),
                            "receipts_not_expected")

    def test_an_open_acceptance_is_no_acceptance(self) -> None:
        for state, evidence in (("open", sha("open")), ("open", None), ("unknown", None)):
            with self.subTest(state=state):
                scope = make_scope(acceptance={"state": state, "evidence_digest": evidence})
                self.assert_withheld([reason("acceptance_missing")], scope, make_decisions())


class ConflictTest(Suite):
    def assert_conflict(self, scope: Json, decisions: list[Json], *references: str) -> None:
        """A conflict holds the summary back in either order of its copies."""
        expected = [reason("conflict_open", "task-1", *references)]
        self.assert_withheld(expected, scope, decisions)
        flipped = {**scope, "closures": scope["closures"][::-1],
                   "receipts": scope["receipts"][::-1]}
        self.assert_withheld(expected, flipped, decisions[::-1])

    def test_two_contents_of_one_decision_are_never_settled_by_order(self) -> None:
        first = make_decision(1)
        for name, other in {
                "same key": {**first, "expense_ids": ["expense-1"]},
                "same key with a link": {**first, "predecessor": digest(first)},
                "stated part": {**first, "duration_ms": 5}}.items():
            with self.subTest(name=name):
                self.assert_conflict(make_scope(), [*make_decisions(), other], "event-1")

    def test_a_revision_must_name_the_decision_before_it(self) -> None:
        first = make_decision(1)
        second = make_revision(first)
        for name, rows in {
                "no predecessor": [first, {**second, "predecessor": None}],
                "another predecessor": [first, {**second, "predecessor": sha("other")}],
                "missing predecessor": [second],
                "skipped predecessor": [first, second, make_revision(second,
                                                                     predecessor=digest(first))],
        }.items():
            with self.subTest(name=name):
                self.assert_conflict(make_scope(), [*rows, *make_decisions()[1:]], "event-1")

    def test_a_review_with_other_evidence_or_of_a_later_version_is_a_conflict(self) -> None:
        for changes in ({"evidence_digest": sha("other")}, {"version": 2}):
            with self.subTest(changes=changes):
                decision = make_decision(subject=make_subject(1, **changes))
                self.assert_conflict(make_scope(), [decision, *make_decisions()[1:]], "event-1")

    def test_two_contents_of_one_closure_are_a_conflict(self) -> None:
        for name, changes, events in (
                ("evidence", {"evidence_digest": sha("other")}, ("event-1",)),
                ("state", {"closure": "unknown", "evidence_digest": None}, ("event-1",)),
                ("event", {"event_id": "event-1b"}, ("event-1", "event-1b")),
                ("generation", {"generation": 2}, ("event-1",))):
            scope = make_scope()
            scope["closures"].append(make_closure(1, **changes))
            with self.subTest(name=name):
                self.assert_conflict(scope, make_decisions(), *events)

    def test_two_contents_of_one_correction_are_a_conflict(self) -> None:
        scope = make_scope()
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        scope["closures"].append(make_closure(1, version=2,
                                              corrections=[make_correction("reopened")]))

        self.assert_conflict(scope, make_decisions(), "event-1")

    def test_two_contents_of_one_receipt_are_a_conflict(self) -> None:
        scope = make_scope(managed=True)
        scope["receipts"].append(make_receipt(1, evidence_digest=sha("other")))

        self.assert_conflict(scope, make_decisions(), "event-1")

    def test_an_event_of_two_tasks_is_a_conflict_for_both(self) -> None:
        both = [reason("conflict_open", f"task-{number}", "event-1") for number in (1, 2)]
        moved = make_signal(2)
        moved["subject"]["event_id"] = moved["event_id"] = "signal-1"
        signals = [make_signal(1), {**moved, "finding_id": "finding-2"}]

        self.assert_withheld([{**row, "references": ["signal-1"]} for row in both], make_scope(),
                             [*make_decisions(), *signals])
        scope = make_scope(2)
        scope["closures"][1]["event_id"] = "event-1"
        self.assert_withheld(both, scope, make_decisions(1))

    def test_a_review_under_the_name_of_another_task_is_a_conflict_for_both(self) -> None:
        moved = make_decision(subject=make_subject(1, task_id="task-2"))

        self.assert_withheld([reason("conflict_open", f"task-{number}", "event-1")
                              for number in (1, 2)], make_scope(),
                             [moved, *make_decisions()[1:]])

    def test_a_judgment_without_a_task_name_still_names_its_predecessor(self) -> None:
        unnamed = make_signal(1, input_revision=2)
        unnamed["subject"]["task_id"] = None
        decisions = [*make_decisions(), make_signal(1), unnamed]
        answer = summary.summarize(make_scope(), decisions, [], None)

        self.assertEqual(answer["status"], "withheld")
        self.assertEqual(answer["reasons"], [reason("conflict_open", "task-1", "signal-1")])
        self.assertEqual(summary.summarize(make_scope(), decisions[::-1], [], None), answer)

    def test_equal_copies_of_closures_and_receipts_count_once(self) -> None:
        scope = make_scope(managed=True)
        expected = self.issue(scope, make_decisions())
        doubled = {**scope, "closures": scope["closures"] * 2, "receipts": scope["receipts"] * 2}

        self.assertEqual(self.issue(doubled, make_decisions()), expected)


class ObservationTest(Suite):
    def test_only_the_latest_assessment_counts_and_the_earlier_ones_stay_listed(self) -> None:
        first = make_decision(1, "finding-1", "missing_data", expense_ids=["expense-1"])
        second = {**first, "hypothesis_revision": 1, "predecessor": digest(first)}
        third = make_revision(second, status="local_problem", gaps=["cache_unknown"],
                              expense_ids=["expense-2"])
        result = self.issue(make_scope(1), [third, first, second],
                            [make_expense("expense-1"), make_expense("expense-2")])

        self.assertEqual(result["conclusions"], counts(local_problem=1))
        self.assertEqual(result["observations"], [{
            "task_id": "task-1", "kind": "closure", "version": 1, "event_id": "event-1",
            "finding_id": "finding-1", "input_revision": 2, "hypothesis_revision": 1, "depth": 3,
            "status": "local_problem", "verification": "verified", "provisional": False,
            "gaps": ["cache_unknown"], "expense_ids": ["expense-1", "expense-2"],
            "decision_digest": digest(third), "history": [digest(first), digest(second)]}])
        self.assertEqual(result["gaps"], [gap("cache_unknown", "task-1", "finding-1")])
        # An earlier assessment has its cost, although its judgment is replaced.
        self.assertEqual(amounts_of(result), {("list-price", "usd"): ("8", None)})

    def test_a_finding_that_the_latest_assessment_does_not_repeat_stays_visible(self) -> None:
        vanished = make_decision(1, "finding-1", "local_problem", expense_ids=["expense-1"])
        ordinary = make_decision(1, input_revision=2)
        result = self.issue(make_scope(1), [vanished, ordinary], [make_expense()])

        self.assertEqual(result["conclusions"], counts(no_signal=1))
        self.assertEqual(row_of(result, "task-1")["replaced"],
                         [{"event_id": "event-1", "finding_id": "finding-1",
                           "decision_digest": digest(vanished), "expense_ids": ["expense-1"]}])
        self.assertEqual(result["gaps"], [gap("finding_not_repeated", "task-1", "finding-1")])
        self.assertEqual(amounts_of(result), {("list-price", "usd"): ("4", None)})

    def test_every_conclusion_is_counted_under_its_own_name(self) -> None:
        for status in STATUSES:
            with self.subTest(status=status):
                result = self.issue(make_scope(1), [make_decision(1, "finding-1", status)])
                self.assertEqual(result["conclusions"], counts(**{status: 1}))

    def test_a_signal_before_the_closure_counts_but_replaces_no_review(self) -> None:
        signal = make_signal(1, verification="unverified")
        result = self.issue(make_scope(1), [make_decision(1), signal])

        self.assertEqual(result["conclusions"], counts(no_signal=1, local_problem=1))
        self.assertEqual(result["accepted"], ["task-1"])
        self.assertEqual(result["gaps"], [gap("assessment_unverified", "task-1", "finding-1")])
        self.assert_withheld([reason("review_missing", "task-1", "event-1")], make_scope(1),
                             [signal])

    def test_a_provisional_review_is_counted_but_not_accepted(self) -> None:
        for changes in ({"parent": "open"}, {"parent": "unknown"}, {"delivery": "provisional"},
                        {"delivery": "abandoned"}, {"delivery": "unknown"}):
            with self.subTest(changes=changes):
                decision = make_decision(status="missing_data", finding_id="finding-1",
                                         subject=make_subject(1, **changes))
                result = self.issue(make_scope(2), [decision, make_decision(2)])
                self.assertEqual(result["accepted"], ["task-2"])
                self.assertEqual(result["conclusions"], counts(missing_data=1, no_signal=1))
                self.assertEqual(result["gaps"],
                                 [gap("review_provisional", "task-1", "finding-1")])

    def test_a_gap_of_a_review_cannot_pass_for_a_gap_of_the_summary(self) -> None:
        decision = make_decision(1, gaps=["expense_unpriced"])
        result = self.issue(make_scope(1), [decision], [make_expense()])

        self.assertEqual(result["gaps"], [gap("expense_unpriced", "task-1", "event")])
        self.assertEqual(amounts_of(result), {("list-price", "usd"): ("4", None)})


class ReopeningTest(Suite):
    def reopened_scope(self, *later: Json) -> Json:
        scope = make_scope(2)
        scope["closures"][0]["corrections"] = [make_correction("reopened")]
        scope["closures"] += later
        return scope

    def test_a_reopened_result_leaves_the_accepted_list_until_it_is_closed_again(self) -> None:
        decisions = make_decisions(2)
        first = self.issue(make_scope(2), decisions)
        second = self.issue(self.reopened_scope(), decisions, previous=first)

        self.assertEqual((second["accepted"], second["reopened"]), (["task-2"], ["task-1"]))
        self.assertEqual(second["cause"], [cause("result_reopened", "task-1", "correction-1")])
        # No older judgment stands in for a later closure that is not verified.
        started = make_closure(1, event_id="event-1b", generation=2, closure="unverified",
                               evidence_digest=None)
        self.assert_withheld([reason("closure_unverified", "task-1", "event-1b")],
                             self.reopened_scope(started), decisions, previous=second)
        # A verified closure needs its own review.
        closed = {**started, "closure": "verified", "evidence_digest": sha("closure 1b")}
        scope = self.reopened_scope(closed)
        self.assert_withheld([reason("review_missing", "task-1", "event-1b")], scope, decisions,
                             previous=second)
        review = make_decision(subject=make_subject(1, event_id="event-1b",
                                                    evidence_digest=sha("closure 1b")))
        third = self.issue(scope, [*decisions, review], previous=second)

        self.assertEqual((third["accepted"], third["reopened"]), (["task-1", "task-2"], []))
        self.assertEqual((third["revision"], third["predecessor"]), (3, digest(second)))
        self.assertEqual(third["cause"], [cause("closure_changed", "task-1", "event-1b"),
                                          cause("review_changed", "task-1", "event-1b")])
        self.assertEqual(third["conclusions"], counts(no_signal=2))
        self.assertEqual([row["decision_digest"] for row in row_of(third, "task-1")["replaced"]],
                         [digest(decisions[0])])

    def test_a_first_summary_is_not_issued_with_a_reopened_result(self) -> None:
        self.assert_withheld([reason("closure_unverified", "task-1", "event-1")],
                             self.reopened_scope(), make_decisions(2))

    def test_a_later_unverified_closure_without_a_reopening_is_not_skipped(self) -> None:
        scope = make_scope(2)
        scope["closures"].append(make_closure(1, event_id="event-1b", generation=2,
                                              closure="unknown", evidence_digest=None))
        first = self.issue(make_scope(2), make_decisions(2))

        for previous in (None, first):
            self.assert_withheld([reason("closure_unverified", "task-1", "event-1b")], scope,
                                 make_decisions(2), previous=previous)

    def test_a_managed_scope_needs_the_receipt_of_the_new_closure(self) -> None:
        scope = make_scope(1, managed=True)
        scope["closures"][0]["corrections"] = [make_correction("reopened")]
        scope["closures"].append(make_closure(1, event_id="event-1b", generation=2))
        decisions = [make_decision(1),
                     make_decision(subject=make_subject(1, event_id="event-1b"))]

        self.assert_withheld([reason("receipt_missing", "task-1", "event-1b")], scope, decisions)
        scope["receipts"].append(make_receipt(1, event_id="event-1b"))
        self.assertEqual(self.issue(scope, decisions)["accepted"], ["task-1"])

    def test_a_correction_of_an_earlier_version_is_not_lost(self) -> None:
        scope = self.reopened_scope(make_closure(1, version=2))
        first = self.issue(make_scope(2), make_decisions(2))

        self.assertEqual(self.issue(scope, make_decisions(2), previous=first)["reopened"],
                         ["task-1"])


class ExpenseTest(Suite):
    USD = ("list-price", "usd")

    def total(self, *expenses: Json, **changes: Any) -> Json:
        return self.issue(make_scope(1), [make_decision(1, **changes)], list(expenses))

    def test_amounts_are_added_exactly(self) -> None:
        big = "123456789012345678901234567890"
        tiny = "0.000000000000000000001"
        for values, expected in ((("0.1", "0.2"), "0.3"), (("0", "0"), "0"),
                                 (("0.5", "0.5"), "1"), (("95", "5"), "100"),
                                 ((big, tiny), big + tiny[1:])):
            with self.subTest(values=values):
                result = self.total(*(make_expense(f"expense-{number}", make_cost(value))
                                      for number, value in enumerate(values)))
                self.assertEqual(amounts_of(result), {self.USD: (expected, None)})

    def test_no_expense_gives_no_total(self) -> None:
        self.assertEqual(self.total()["totals"], [])

    def test_each_basis_and_unit_has_its_own_total(self) -> None:
        shared = make_expense("expense-1", make_cost("4"), make_cost("3", "invoice"),
                              make_cost("900", unit="token"))
        result = self.total(shared, shared, make_expense("expense-2", make_cost("1")))

        self.assertEqual(amounts_of(result), {
            self.USD: ("5", None), ("invoice", "usd"): ("3", None),
            ("list-price", "token"): ("900", None)})
        self.assertEqual(result["gaps"], [gap("basis_not_stated", None, "expense-2")])

    def test_different_amounts_withhold_the_total_of_that_basis_only(self) -> None:
        result = self.total(make_expense("expense-1", make_cost("10"), make_cost("3", "invoice")),
                            make_expense("expense-1", make_cost("9"), make_cost("3", "invoice")),
                            make_expense("expense-2", make_cost("1"), make_cost("1", "invoice")))

        self.assertEqual(amounts_of(result), {self.USD: (None, "expense_conflict"),
                                              ("invoice", "usd"): ("4", None)})
        self.assertEqual(result["conflicts"], [{"expense_id": "expense-1", "basis": "list-price",
                                                "unit": "usd", "amounts": ["9", "10"]}])
        self.assertEqual(result["gaps"], [gap("expense_conflict", None, "expense-1")])

    def test_an_unknown_cost_is_not_zero(self) -> None:
        result = self.total(make_expense("expense-1", make_cost(None)),
                            make_expense("expense-2", make_cost("1")))

        self.assertEqual(result["totals"], [{
            "basis": "list-price", "unit": "usd", "value": None, "reason": "expense_unknown",
            "expenses": [{"expense_id": "expense-1", "value": None, "counted": None,
                          "reason": "expense_unknown"},
                         {"expense_id": "expense-2", "value": "1", "counted": "1",
                          "reason": None}]}])
        self.assertEqual(result["gaps"], [gap("expense_unknown", None, "expense-1")])

    def test_a_copy_without_an_amount_does_not_contradict_a_known_amount(self) -> None:
        copies = [make_expense("expense-1", make_cost(None)), make_expense("expense-1")]
        for rows in (copies, copies[::-1]):
            self.assertEqual(amounts_of(self.total(*rows)), {self.USD: ("4", None)})

    def test_an_expense_without_any_amount_leaves_every_total_unknown(self) -> None:
        unpriced = {"expense_id": "expense-9", "costs": [], "source_digest": sha("source")}
        for name, result in {
                "named by a decision": self.total(make_expense(), expense_ids=["expense-9"]),
                "without costs": self.total(make_expense(), unpriced)}.items():
            with self.subTest(name=name):
                self.assertEqual(amounts_of(result), {self.USD: (None, "expense_unpriced")})
                self.assertEqual(result["gaps"], [gap("expense_unpriced", None, "expense-9")])

    def test_a_replaced_judgment_keeps_its_unpriced_expense_visible(self) -> None:
        vanished = make_decision(1, "finding-1", "local_problem", expense_ids=["expense-9"])
        result = self.issue(make_scope(1), [vanished, make_decision(1, input_revision=2)],
                            [make_expense()])

        self.assertEqual(amounts_of(result), {self.USD: (None, "expense_unpriced")})
        self.assertIn(gap("expense_unpriced", None, "expense-9"), result["gaps"])

    def test_a_conflict_is_named_before_an_unknown_amount(self) -> None:
        result = self.total(make_expense("expense-1", make_cost("1")),
                            make_expense("expense-1", make_cost("2")),
                            make_expense("expense-2", make_cost(None)), expense_ids=["expense-9"])

        self.assertEqual(amounts_of(result), {self.USD: (None, "expense_conflict")})
        self.assertEqual([row["gap"] for row in result["gaps"]],
                         ["expense_conflict", "expense_unknown", "expense_unpriced"])


class SavedAmountTest(Suite):
    """The amount that a saved summary counts is a known copy of its expense."""

    USD = ("list-price", "usd")

    def follow(self, *steps: list[Json]) -> Json:
        """Issue one summary after the other, each with the expenses of its step."""
        result = None
        for expenses in steps:
            result = self.issue(make_scope(1), make_decisions(1), expenses, result)
        assert result is not None
        return result

    @staticmethod
    def of(*values: str | None) -> list[Json]:
        return [make_expense("expense-1", make_cost(value)) for value in values]

    def assert_conflict(self, result: Json, amounts: list[str], counted: str | None) -> None:
        self.assertEqual(amounts_of(result), {self.USD: (None, "expense_conflict")})
        self.assertEqual(result["conflicts"], [{"expense_id": "expense-1", "basis": "list-price",
                                                "unit": "usd", "amounts": amounts}])
        self.assertEqual(result["gaps"], [gap("expense_conflict", None, "expense-1")])
        self.assertEqual(result["totals"][0]["expenses"], [
            {"expense_id": "expense-1", "value": None, "counted": counted,
             "reason": "expense_conflict"}])

    def test_another_amount_than_the_saved_one_is_a_conflict(self) -> None:
        for other, amounts in (("5", ["4", "5"]), ("3", ["3", "4"]), ("10", ["4", "10"])):
            with self.subTest(other=other):
                result = self.follow(self.of("4"), self.of(other))
                self.assert_conflict(result, amounts, "4")
                self.assertEqual(result["cause"], [cause("expenses_changed")])

    def test_repetition_does_not_settle_the_difference(self) -> None:
        second = self.follow(self.of("4"), self.of("5"))

        self.assertEqual(self.follow(self.of("4"), self.of("5"), self.of("5"), self.of("5")),
                         second)
        self.assertEqual(self.follow(self.of("4"), self.of("5"), self.of("4", "5")), second)
        self.assertEqual(self.follow(self.of("4"), self.of("5"), self.of(None)), second)

    def test_the_difference_stays_in_a_revision_with_another_cause(self) -> None:
        second = self.follow(self.of("4"), self.of("5"))
        scope = make_scope(1)
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        third = self.issue(scope, make_decisions(1), self.of("5"), second)

        self.assertEqual(third["cause"], [cause("defect_recorded", "task-1", "correction-1")])
        self.assert_conflict(third, ["4", "5"], "4")

    def test_a_third_amount_joins_the_known_ones(self) -> None:
        self.assert_conflict(self.follow(self.of("4"), self.of("5"), self.of("6")),
                             ["4", "5", "6"], "4")

    def test_a_copy_that_matches_the_counted_amount_ends_the_difference(self) -> None:
        result = self.follow(self.of("4"), self.of("5"), self.of("4"))

        self.assertEqual(amounts_of(result), {self.USD: ("4", None)})
        self.assertEqual((result["revision"], result["conflicts"], result["gaps"]), (3, [], []))
        self.assertEqual(result["cause"], [cause("expenses_changed")])

    def test_a_conflict_without_a_counted_amount_is_not_settled_by_leaving_one_out(self) -> None:
        for later in (["9"], ["10"], [None]):
            with self.subTest(later=later):
                result = self.follow(self.of("9", "10"), self.of(*later))
                self.assert_conflict(result, ["9", "10"], None)
                self.assertEqual(result["revision"], 1)

    def test_an_unknown_amount_that_becomes_known_is_no_conflict(self) -> None:
        result = self.follow(self.of(None), self.of("5"))

        self.assertEqual(amounts_of(result), {self.USD: ("5", None)})
        self.assertEqual((result["conflicts"], result["gaps"]), ([], []))
        self.assertEqual(result["cause"], [cause("expenses_changed")])

    def test_a_known_amount_that_becomes_unknown_withholds_the_total(self) -> None:
        for name, later in {
                "unknown": self.of(None),
                "no costs": [{"expense_id": "expense-1", "costs": [],
                              "source_digest": sha("source")}],
                "another basis": [make_expense("expense-1", make_cost("3", "invoice"))]}.items():
            with self.subTest(name=name):
                result = self.follow(self.of("4"), later)
                self.assertEqual(amounts_of(result)[self.USD], (None, "expense_unknown"))
                self.assertIn(gap("expense_unknown", None, "expense-1"), result["gaps"])
                self.assertEqual(result["cause"], [cause("expenses_changed")])

    def test_an_unknown_amount_in_between_does_not_hide_a_difference(self) -> None:
        self.assert_conflict(self.follow(self.of("4"), self.of(None), self.of("5")),
                             ["4", "5"], "4")
        self.assertEqual(amounts_of(self.follow(self.of("4"), self.of(None), self.of("4"))),
                         {self.USD: ("4", None)})

    def test_only_the_basis_with_the_difference_is_withheld(self) -> None:
        def both(value: str) -> list[Json]:
            return [make_expense("expense-1", make_cost(value), make_cost("3", "invoice"))]

        self.assertEqual(amounts_of(self.follow(both("4"), both("5"))),
                         {self.USD: (None, "expense_conflict"), ("invoice", "usd"): ("3", None)})

    def test_the_counted_amount_of_a_finished_summary_is_checked(self) -> None:
        place = ("totals", 0, "expenses", 0, "counted")
        first, unknown = self.follow(self.of("4")), self.follow(self.of(None))
        conflict = self.follow(self.of("4"), self.of("5"))
        for name, result, value in (
                ("other than the value", first, "5"), ("missing", first, None),
                ("in a first revision", unknown, "4"), ("not among the copies", conflict, "6"),
                ("no amount", conflict, "05")):
            with self.subTest(name=name):
                self.assert_refused(
                    lambda: summary.validate_summary(replaced(result, place, value)))


class RevisionTest(Suite):
    def test_a_new_judgment_or_expense_is_named_as_the_cause(self) -> None:
        decisions = make_decisions(2)
        first = self.issue(make_scope(2), decisions)
        later = make_revision(decisions[0], status="local_problem", depth=2)
        second = self.issue(make_scope(2), [*decisions, later], previous=first)
        third = self.issue(make_scope(2), [*decisions, later], [make_expense()], second)

        self.assertEqual(second["cause"], [cause("review_changed", "task-1", "event-1")])
        self.assertEqual(second["conclusions"], counts(no_signal=1, local_problem=1))
        self.assertEqual(third["cause"], [cause("expenses_changed")])
        self.assertEqual((third["revision"], third["predecessor"]), (3, digest(second)))

    def test_a_scope_that_is_open_again_gets_no_revision(self) -> None:
        first = self.issue(make_scope(), make_decisions())
        scope = make_scope(acceptance={"state": "unknown", "evidence_digest": None})

        self.assert_withheld([reason("acceptance_missing")], scope, make_decisions(),
                             previous=first)

    def test_the_summary_of_another_scope_or_inventory_is_refused(self) -> None:
        first = self.issue(make_scope(), make_decisions())
        for scope, decisions in ((make_scope(scope_id="scope-2"), make_decisions()),
                                 (make_scope(2), make_decisions(2)),
                                 (make_scope(4), make_decisions(4))):
            self.assert_refused(lambda: summary.summarize(scope, decisions, [], first),
                                "predecessor_mismatch")

    def test_a_record_of_the_saved_summary_cannot_disappear(self) -> None:
        old = make_decision(1, "finding-1", "missing_data")
        gone = make_decision(1, "finding-2", "local_problem")
        new = make_revision(old, status="local_problem")
        scope = make_scope(1)
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        first = self.issue(scope, [old, gone, new], [make_expense()])

        self.assert_withheld([reason("review_missing", "task-1", "event-1")], scope, [old, new],
                             [make_expense()], first)
        self.assert_withheld([reason("review_missing", "task-1", "event-1")], scope, [old, gone],
                             [make_expense()], first)
        self.assert_withheld([reason("review_missing", "task-1", "event-1"),
                              reason("conflict_open", "task-1", "event-1")], scope, [gone, new],
                             [make_expense()], first)
        self.assert_withheld([reason("conflict_open", None, "expense-1")], scope,
                             [old, gone, new], [], first)
        self.assert_withheld([reason("conflict_open", "task-1", "event-1")], make_scope(1),
                             [old, gone, new], [make_expense()], first)

    def test_no_operation_changes_or_shares_its_input(self) -> None:
        scope = make_scope(2)
        decisions = [make_decision(1, gaps=["gap-1"], expense_ids=["expense-1"]),
                     make_decision(2)]
        expenses = [make_expense()]
        first = self.issue(scope, decisions, expenses)
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        inputs = [scope, decisions, expenses, first]
        before = copy.deepcopy(inputs)
        second = self.issue(scope, decisions, expenses, first)
        repeated = self.issue(scope, decisions, expenses, second)
        saved = copy.deepcopy([second, repeated])

        self.assertEqual(inputs, before)
        scope["closures"][0]["corrections"][0]["decision"] = "reopened"
        decisions[0]["gaps"].append("changed")
        decisions[0]["expense_ids"].append("changed")
        first["observations"][0]["gaps"].append("changed")
        self.assertEqual([second, repeated], saved)
        second["observations"][0]["gaps"].append("changed")
        second["tasks"][0]["corrections"].clear()
        self.assertEqual(repeated, saved[1])


def rich_case() -> tuple[Json, list[Json], list[Json]]:
    """Return a scope that fills every list of a summary."""
    scope = make_scope(3, managed=True)
    scope["closures"][0]["corrections"] = [make_correction("reopened", "correction-0")]
    scope["closures"].append(make_closure(1, event_id="event-1b", generation=2, corrections=[
        make_correction("defect", "correction-2"), make_correction("defect", "correction-1")]))
    scope["receipts"].append(make_receipt(1, event_id="event-1b"))
    old = make_decision(2, "finding-1", "missing_data", expense_ids=["expense-2", "expense-1"],
                        gaps=["gap-2", "gap-1"], hypothesis_revision=1)
    decisions = [
        make_decision(1), make_decision(1, "finding-0", "refuted"),
        make_decision(1, "finding-1", "conditional_success",
                      make_subject(1, event_id="event-1b"), hypothesis_revision=1),
        old, make_revision(old), make_decision(2, "finding-2", "local_problem"),
        make_decision(2, "finding-3", "local_problem", input_revision=2),
        make_decision(3), make_signal(3), make_signal(2, "refuted", verification="unverified")]
    expenses = [
        make_expense("expense-1", make_cost("4"), make_cost("2", "invoice")),
        make_expense("expense-2", make_cost("1")), make_expense("expense-2", make_cost("10")),
        make_expense("expense-2", make_cost("9")), make_expense("expense-3", make_cost(None))]
    return scope, decisions, expenses


class ShapeTest(Suite):
    def test_the_summary_has_the_frozen_shape(self) -> None:
        scope, decisions, expenses = rich_case()
        result = self.issue(scope, decisions, expenses)

        self.assertEqual(set(result), SUMMARY_FIELDS)
        self.assertEqual((result["schema_version"], result["kind"], result["scope_id"]),
                         (1, "review_summary", "scope-1"))
        self.assertEqual(list(result["conclusions"]), list(STATUSES))
        self.assertEqual(sum(result["conclusions"].values()), len(result["observations"]))
        for row in result["tasks"]:
            self.assertEqual(set(row), TASK_FIELDS)
        for row in result["observations"]:
            self.assertEqual(set(row), OBSERVATION_FIELDS)
        self.assertEqual([len(row["replaced"]) for row in result["tasks"]], [2, 1, 0])
        self.assertEqual(result["conflicts"][0]["amounts"], ["1", "9", "10"])
        self.assertEqual(result["accepted"], ["task-1", "task-2", "task-3"])

    def test_the_order_of_the_input_changes_no_byte(self) -> None:
        scope, decisions, expenses = rich_case()
        first = self.issue(scope, decisions, expenses)
        turned = {name: value[::-1] if isinstance(value, list) else value
                  for name, value in scope.items()}
        turned["closures"] = [{**row, "corrections": row["corrections"][::-1]}
                              for row in turned["closures"]]
        costs = [{**row, "costs": row["costs"][::-1]} for row in expenses[::-1]]
        again = self.issue(turned, decisions[::-1], costs)

        self.assertEqual(json.dumps(again), json.dumps(first))
        self.assertEqual(self.issue(turned, decisions[::-1], costs, first), first)

    def test_the_order_of_the_input_changes_no_reason(self) -> None:
        scope = make_scope(3, managed=True)
        scope["receipts"] = []
        scope["closures"] = [make_closure(1), make_closure(1, event_id="event-1b"),
                             make_closure(9), make_closure(8)]
        decisions = [make_decision(1), make_decision(1, gaps=["gap-1"]), make_decision(7)]
        first = summary.summarize(scope, decisions, [], None)
        turned = {name: value[::-1] if isinstance(value, list) else value
                  for name, value in scope.items()}

        self.assertEqual(first["status"], "withheld")
        self.assertEqual(json.dumps(summary.summarize(turned, decisions[::-1], [], None)),
                         json.dumps(first))


class InputTest(Suite):
    def test_every_part_of_a_scope_is_checked(self) -> None:
        scope = make_scope(2, managed=True)
        scope["closures"][0]["corrections"] = [make_correction("defect")]

        def allowed(path: Place, junk: Any) -> bool:
            return type(junk) is int and path[-1:] in {("generation",), ("version",)}

        self.assert_junk_refused(scope, summary.validate_scope, allowed)
        self.assert_fields_exact(scope, summary.validate_scope)
        for path, value in ((("schema_version",), 2), (("kind",), "review_summary"),
                            (("closures", 0, "generation"), 0), (("closures", 0, "version"), 0),
                            (("closures", 0, "closure"), "closed"),
                            (("closures", 0, "corrections", 0, "decision"), "fixed"),
                            (("acceptance", "state"), "yes"), (("receipts", 0, "state"), "done"),
                            (("inventory",), ["task-1", "task-1"])):
            with self.subTest(path=path):
                self.assert_refused(lambda: summary.validate_scope(replaced(scope, path, value)))

    def test_an_empty_or_changed_inventory_is_refused(self) -> None:
        self.assert_refused(lambda: summary.summarize(make_scope(0), [], [], None),
                            "inventory_empty")
        for inventory in (["task-1"], ["task-1", "task-2", "task-4"]):
            scope = make_scope(inventory=inventory)
            self.assert_refused(lambda: summary.summarize(scope, make_decisions(), [], None),
                                "inventory_mismatch")

    def test_a_proven_state_names_its_evidence(self) -> None:
        scope = make_scope(managed=True)
        for path in (("closures", 0), ("acceptance",), ("receipts", 0)):
            changed = replaced(scope, (*path, "evidence_digest"), None)
            with self.subTest(path=path):
                self.assert_refused(lambda: summary.validate_scope(changed))

    def test_a_repeated_correction_is_refused(self) -> None:
        scope = make_scope()
        scope["closures"][0]["corrections"] = [make_correction("defect")] * 2

        self.assert_refused(lambda: summary.validate_scope(scope))

    def test_every_part_of_a_decision_that_is_read_is_checked(self) -> None:
        decision = make_decision(1, "finding-1", "missing_data", gaps=["gap-1"],
                                 expense_ids=["expense-1"], hypothesis_revision=2)

        def summarize(row: Any) -> None:
            summary.summarize(make_scope(1), [row], [], None)

        def allowed(path: Place, junk: Any) -> bool | None:
            if path and path[0] in STATED:
                return None
            if type(junk) is int:
                return path in {("input_revision",), ("hypothesis_revision",),
                                ("subject", "version")}
            return junk is None and path in {("hypothesis_revision",), ("subject", "task_id")}

        self.assert_junk_refused(decision, summarize, allowed)
        self.assert_fields_exact(decision, summarize)

    def test_a_decision_that_contradicts_itself_is_refused(self) -> None:
        open_parent = make_subject(1, parent="open")
        for name, changes in {
                "depth without a finding": {"depth": 2},
                "finding at the first depth": {"status": "refuted", "depth": 1},
                "no depth": {"status": "refuted", "depth": 0},
                "too deep": {"status": "refuted", "depth": 6},
                "unknown status": {"status": "accepted", "depth": 3},
                "another event": {"event_id": "event-2"},
                "settled but provisional": {"provisional": True, "positive_allowed": False},
                "not settled": {"subject": open_parent, "provisional": False},
                "allowed while provisional": {"subject": open_parent, "provisional": True,
                                              "positive_allowed": True},
                "repeated expense": {"expense_ids": ["expense-1", "expense-1"]}}.items():
            with self.subTest(name=name):
                decision = {**make_decision(1), **changes}
                self.assert_refused(lambda: summary.summarize(make_scope(1), [decision], [], None))

    def test_a_positive_conclusion_needs_its_conditions(self) -> None:
        for status, changes in itertools.product(POSITIVE, ({"verification": "unverified"},
                                                            {"positive_allowed": False})):
            with self.subTest(status=status, changes=changes):
                decision = make_decision(1, "finding-1", status, **changes)
                self.assert_refused(lambda: summary.summarize(make_scope(1), [decision], [], None),
                                    "positive_not_allowed")

    def test_a_product_of_the_review_is_never_summarized_as_an_event(self) -> None:
        for kind in ("report", "summary", "draft", "decision"):
            decision = make_decision(1)
            decision["subject"]["kind"] = kind
            with self.subTest(kind=kind):
                self.assert_refused(lambda: summary.summarize(make_scope(1), [decision], [], None),
                                    "recursive_subject")

    def test_every_part_of_an_expense_is_checked(self) -> None:
        def summarize(row: Any) -> None:
            summary.summarize(make_scope(1), make_decisions(1), [row], None)

        expense = make_expense("expense-1", make_cost("4"), make_cost(None, "invoice"))
        self.assert_junk_refused(expense, summarize, lambda path, junk: False)
        self.assert_fields_exact(expense, summarize)
        for value in ("-1", "1.0", "01", "1e3", ""):
            with self.subTest(value=value):
                self.assert_refused(lambda: summarize(make_expense("expense-1",
                                                                   make_cost(value))))

    def test_each_argument_must_have_its_type(self) -> None:
        good: list[Any] = [make_scope(1), make_decisions(1), [], None]
        for place, junk in itertools.product(range(4), JUNK):
            if place == 3 and junk is None:
                continue
            arguments = [*good[:place], junk, *good[place + 1:]]
            with self.subTest(place=place, junk=type(junk).__name__):
                self.assert_refused(lambda: summary.summarize(*arguments))


class NestingTest(Suite):
    """A value that is nested thousands of levels deep is refused like any other bad value."""

    def assert_deep_refused(self, record: Json, check: Callable[[Any], Any]) -> None:
        nested: list[Any] = [[], {}]
        for _ in range(20_000):
            nested = [[nested[0]], {MARKER: nested[1]}]
        check(record)
        for path, number in itertools.product(paths(record), (0, 1)):
            changed = copy.deepcopy(record)
            if path:
                at(changed, path[:-1])[path[-1]] = nested[number]
            else:
                changed = nested[number]
            with self.subTest(path=path, container=("list", "object")[number]):
                self.assert_refused(lambda: check(changed))

    def test_a_scope(self) -> None:
        scope = make_scope(1, managed=True)
        scope["closures"][0]["corrections"] = [make_correction("defect")]

        self.assert_deep_refused(scope, summary.validate_scope)
        self.assert_deep_refused(scope, lambda value: summary.summarize(
            value, make_decisions(1), [], None))

    def test_a_decision_with_the_parts_that_are_only_stated(self) -> None:
        self.assert_deep_refused(
            make_decision(1, gaps=["gap-1"], expense_ids=["expense-1"]),
            lambda value: summary.summarize(make_scope(1), [value], [], None))

    def test_an_expense(self) -> None:
        self.assert_deep_refused(make_expense(), lambda value: summary.summarize(
            make_scope(1), make_decisions(1), [value], None))

    def test_a_finished_summary(self) -> None:
        scope, decisions, expenses = rich_case()
        first = self.issue(scope, decisions, expenses)
        second = self.issue(scope, decisions, [*expenses, make_expense("expense-4")], first)

        self.assert_deep_refused(second, summary.validate_summary)
        self.assert_deep_refused(second, lambda value: summary.summarize(
            scope, decisions, expenses + [make_expense("expense-4")], value))


class SummaryCheckTest(Suite):
    def finished(self) -> Json:
        """Return a second revision, so that it has a predecessor and causes."""
        scope, decisions, expenses = rich_case()
        first = self.issue(scope, decisions, expenses)
        scope["closures"][1]["corrections"] = [make_correction("reopened", "correction-3")]
        return self.issue(scope, decisions, [*expenses, make_expense("expense-4")], first)

    def test_every_derived_part_is_derived_again(self) -> None:
        result = self.finished()
        self.assertEqual((result["accepted"], result["reopened"]),
                         (["task-1", "task-3"], ["task-2"]))
        changes: dict[str, Any] = {
            "conclusions": {**result["conclusions"], "conditional_success": 2},
            "accepted": ["task-1", "task-2", "task-3"], "reopened": [], "gaps": [],
            "conflicts": [], "totals": [], "observations": result["observations"][::-1],
            "tasks": result["tasks"][::-1]}
        for name, value in changes.items():
            with self.subTest(name=name):
                self.assert_refused(lambda: summary.validate_summary({**result, name: value}))
        for path, value in ((("totals", 0, "value"), "9"), (("totals", 1, "reason"), None),
                            (("totals", 0, "expenses", 0, "value"), "3"),
                            (("conflicts", 0, "amounts"), ["1"]),
                            (("conflicts", 0, "amounts"), ["9", "1", "10"]),
                            (("conflicts", 0, "amounts"), ["1", "1"]),
                            (("observations", 0, "status"), "refuted"),
                            (("observations", 0, "task_id"), "task-2"),
                            (("observations", 0, "provisional"), True),
                            (("tasks", 1, "corrections"), []), (("tasks", 1, "replaced"), []),
                            (("tasks", 0, "version"), 2)):
            with self.subTest(path=path):
                changed = replaced(result, path, value)
                self.assertNotEqual(changed, result)
                self.assert_refused(lambda: summary.validate_summary(changed))

    def test_only_a_later_revision_has_a_predecessor_and_a_cause(self) -> None:
        first, second = self.issue(make_scope(), make_decisions()), self.finished()
        for result, changes in ((first, {"revision": 2}), (first, {"cause": []}),
                                (first, {"predecessor": sha("other")}),
                                (second, {"revision": 1}), (second, {"revision": 0}),
                                (second, {"predecessor": None}), (second, {"cause": None}),
                                (second, {"cause": []}),
                                (second, {"cause": second["cause"][::-1]})):
            with self.subTest(changes=changes):
                self.assert_refused(lambda: summary.validate_summary({**result, **changes}))

    def test_a_cause_refers_to_a_record_of_the_summary(self) -> None:
        result = self.finished()
        for wrong in (cause("defect_recorded", "task-2", "correction-3"),
                      cause("result_reopened", "task-2", "correction-9"),
                      cause("review_changed", "task-9", "event-9"),
                      cause("closure_changed", "task-2", "event-3"),
                      cause("expenses_changed", "task-2", "event-2"), cause("review_changed"),
                      cause("other", "task-2", "event-2")):
            with self.subTest(wrong=wrong):
                self.assert_refused(lambda: summary.validate_summary({**result,
                                                                      "cause": [wrong]}))

    def test_a_task_without_its_review_is_refused(self) -> None:
        result = self.issue(make_scope(1), [make_decision(1)])
        empty = {**result, "observations": [], "conclusions": counts()}

        self.assert_refused(lambda: summary.validate_summary(empty))
        self.assert_refused(lambda: summary.validate_summary({**empty, "tasks": [],
                                                              "accepted": []}))

    def test_rows_that_exclude_each_other_are_refused(self) -> None:
        """Each change keeps the counts and gaps consistent, so only the rows are wrong."""
        result = self.issue(make_scope(2), [*make_decisions(2), make_signal(1)])
        first, second, signal = result["observations"]
        tasks = result["tasks"]
        other = {**signal, "finding_id": "finding-2", "decision_digest": sha("other")}
        for name, changes in {
                "review of an unlisted closure": {
                    "observations": [first, second, {**signal, "kind": "closure"}],
                    "gaps": [gap("review_provisional", "task-1", "finding-1")]},
                "closure without a critic": {
                    "observations": [{**first, "verification": "unverified"}, second, signal],
                    "gaps": [gap("assessment_unverified", "task-1", "event")]},
                "settled signal": {
                    "observations": [first, second, {**signal, "provisional": False}]},
                "repeated decision": {"observations": [
                    first, second, {**signal, "decision_digest": first["decision_digest"]}]},
                "repeated observation": {
                    "observations": [first, second, signal, {**other, "finding_id": "finding-1"}],
                    "conclusions": counts(no_signal=2, local_problem=2)},
                "repeated task": {"tasks": [tasks[0], tasks[0], tasks[1]],
                                  "accepted": ["task-1", "task-1", "task-2"]},
                "one event of two tasks": {
                    "tasks": [tasks[0], {**tasks[1], "event_id": "event-1"}],
                    "observations": [first, signal],
                    "conclusions": counts(no_signal=1, local_problem=1)},
                "one event under the second task": {
                    "tasks": [tasks[0], {**tasks[1], "event_id": "event-1"}],
                    "observations": [{**first, "task_id": "task-2"}, signal],
                    "conclusions": counts(no_signal=1, local_problem=1)},
                "one finding counted and replaced": {
                    "tasks": [{**tasks[0], "replaced": [{
                        "event_id": "event-1", "finding_id": "event", "expense_ids": [],
                        "decision_digest": sha("other")}]}, tasks[1]],
                    "gaps": [gap("finding_not_repeated", "task-1", "event")]},
                "two events of one task": {
                    "tasks": [tasks[0], {**tasks[1], "task_id": "task-1"}],
                    "observations": [first, {**second, "task_id": "task-1"}, signal],
                    "accepted": ["task-1", "task-1"]}}.items():
            with self.subTest(name=name):
                self.assert_refused(lambda: summary.validate_summary({**result, **changes}))
        summary.validate_summary({**result, "observations": [first, second, signal, other],
                                  "conclusions": counts(no_signal=2, local_problem=2)})

    def test_every_part_is_checked(self) -> None:
        result = self.finished()

        def allowed(path: Place, junk: Any) -> bool:
            if path[-1:] == ("hypothesis_revision",):
                return junk is None or type(junk) is int
            if path[-1:] == ("version",) and path[0] == "observations":
                return type(junk) is int and result["observations"][path[1]]["kind"] == "signal"
            return type(junk) is int and path[-1:] in {("revision",), ("generation",),
                                                       ("input_revision",)}

        self.assert_junk_refused(result, summary.validate_summary, allowed)
        self.assert_fields_exact(result, summary.validate_summary)

    def test_a_previous_summary_is_checked_before_it_is_used(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        changed = {**first, "accepted": []}

        self.assert_refused(lambda: summary.summarize(make_scope(1), make_decisions(1), [],
                                                      changed))


class RuleDetailTest(Suite):
    """Cases in which only one part of a rule decides."""

    def test_the_highest_version_of_a_closure_counts(self) -> None:
        scope = make_scope(1)
        later = make_closure(1, version=2, evidence_digest=sha("version 2"))
        scope["closures"].append(later)
        review = make_decision(subject=make_subject(1, version=2,
                                                    evidence_digest=sha("version 2")))
        result = self.issue(scope, [review])

        self.assertEqual((result["tasks"][0]["version"], result["tasks"][0]["evidence_digest"]),
                         (2, sha("version 2")))

    def test_two_versions_of_one_closure_with_different_events_are_a_conflict(self) -> None:
        scope = make_scope(1)
        scope["closures"].append(make_closure(1, event_id="event-1b", version=2))

        self.assert_withheld([reason("conflict_open", "task-1", "event-1", "event-1b")], scope,
                             make_decisions(1))

    def test_a_reopened_result_keeps_its_own_receipt(self) -> None:
        first = self.issue(make_scope(1, managed=True), make_decisions(1))
        scope = make_scope(1, managed=True)
        scope["closures"][0]["corrections"] = [make_correction("reopened")]

        self.assertEqual(self.issue(scope, make_decisions(1), previous=first)["reopened"],
                         ["task-1"])

    def test_a_missing_task_is_named_once_although_it_has_a_review(self) -> None:
        scope = make_scope(2)
        scope["closures"].pop()

        self.assert_withheld([reason("task_missing", "task-2")], scope, make_decisions(2))

    def test_an_earlier_review_with_other_evidence_is_a_conflict_too(self) -> None:
        wrong = make_decision(subject=make_subject(1, evidence_digest=sha("other")))
        later = make_revision(wrong, subject=make_subject(1))

        self.assert_withheld([reason("conflict_open", "task-1", "event-1")], make_scope(1),
                             [wrong, later])

    def test_a_finding_of_an_earlier_closure_is_open_until_it_is_repeated(self) -> None:
        scope = make_scope(1)
        scope["closures"].append(make_closure(1, event_id="event-1b", generation=2))
        current = make_decision(subject=make_subject(1, event_id="event-1b"))
        first = self.issue(scope, [make_decision(1), current])
        late = make_decision(1, "finding-1", "local_problem")
        second = self.issue(scope, [make_decision(1), current, late], previous=first)

        self.assertEqual((first["gaps"], second["gaps"]),
                         ([], [gap("finding_not_repeated", "task-1", "finding-1")]))
        self.assertEqual(second["cause"], [cause("review_changed", "task-1", "event-1b")])

    def test_a_known_correction_is_not_named_as_a_cause_again(self) -> None:
        scope = make_scope(1)
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        first = self.issue(scope, make_decisions(1))
        second = self.issue(scope, make_decisions(1), [make_expense()], first)

        self.assertEqual(second["cause"], [cause("expenses_changed")])

    def test_an_expense_without_an_amount_is_a_cause_without_any_total(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        unpriced = {"expense_id": "expense-9", "costs": [], "source_digest": sha("source")}
        second = self.issue(make_scope(1), make_decisions(1), [unpriced], first)

        self.assertEqual((second["totals"], second["cause"]), ([], [cause("expenses_changed")]))

    def test_further_rows_that_exclude_each_other_are_refused(self) -> None:
        result = self.issue(make_scope(2), [*make_decisions(2), make_signal(1)])
        first, second, signal = result["observations"]
        tasks = result["tasks"]
        for name, changes in {
                "one event of two tasks without a signal": {
                    "tasks": [tasks[0], {**tasks[1], "event_id": "event-1"}],
                    "observations": [{**first, "task_id": "task-2"}],
                    "conclusions": counts(no_signal=1)},
                "signal of another task": {
                    "observations": [first, second, {**signal, "task_id": "task-9"}]},
                "total without an expense": {
                    "totals": [{"basis": "list-price", "unit": "usd", "value": "0",
                                "reason": None, "expenses": []}]}}.items():
            with self.subTest(name=name):
                self.assert_refused(lambda: summary.validate_summary({**result, **changes}))

    def test_a_provisional_review_of_a_summary_has_no_positive_conclusion(self) -> None:
        subject = make_subject(1, parent="open")
        result = self.issue(make_scope(1), [make_decision(1, "finding-1", "missing_data",
                                                          subject)])
        for status in POSITIVE:
            changed = {**result, "conclusions": counts(**{status: 1}),
                       "observations": [{**result["observations"][0], "status": status}]}
            with self.subTest(status=status):
                self.assert_refused(lambda: summary.validate_summary(changed),
                                    "positive_not_allowed")


class KnownCopyTest(Suite):
    """The previous summary is a known copy of everything that it states."""

    CONFLICT = [reason("conflict_open", "task-1", "event-1")]

    @staticmethod
    def corrected(*corrections: Json, **changes: Any) -> Json:
        scope = make_scope(1)
        scope["closures"].append(make_closure(1, version=2, evidence_digest=sha("version 2"),
                                              corrections=list(corrections), **changes))
        return scope

    def test_a_known_correction_with_other_content_is_a_conflict(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        for old, new in itertools.permutations((
                make_correction("reopened"), make_correction("defect"),
                {**make_correction("reopened"), "evidence_digest": sha("other")}), 2):
            second = self.issue(self.corrected(old), make_decisions(1), previous=first)
            with self.subTest(old=old, new=new):
                self.assert_withheld(self.CONFLICT, self.corrected(new), make_decisions(1),
                                     previous=second)
                self.assert_withheld(self.CONFLICT, self.corrected(
                    new, make_correction("defect", "correction-2")), make_decisions(1),
                    previous=second)

    def test_a_known_correction_that_moves_to_another_closure_is_a_conflict(self) -> None:
        scope = make_scope(1)
        scope["closures"][0]["corrections"] = [make_correction("defect")]
        first = self.issue(scope, make_decisions(1))
        moved = make_scope(1)
        moved["closures"].append(make_closure(1, event_id="event-1b", generation=2,
                                              corrections=[make_correction("defect")]))
        review = make_decision(subject=make_subject(1, event_id="event-1b"))

        self.assert_withheld(self.CONFLICT, moved, [make_decision(1), review], previous=first)

    def test_one_correction_with_two_contents_is_a_conflict_across_closures(self) -> None:
        scope = make_scope(2)
        for row, decision in zip(scope["closures"], ("defect", "reopened")):
            row["corrections"] = [make_correction(decision)]
        self.assert_withheld([reason("conflict_open", f"task-{number}", f"event-{number}")
                              for number in (1, 2)], scope, make_decisions(2))

    def test_a_known_closure_version_with_other_content_is_a_conflict(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        second = self.issue(self.corrected(), make_decisions(1), previous=first)
        for name, changes in {"evidence": {"evidence_digest": sha("other")},
                              "generation": {"generation": 2}}.items():
            scope = make_scope(1)
            scope["closures"].append({**self.corrected()["closures"][1], **changes})
            with self.subTest(name=name):
                self.assert_withheld(self.CONFLICT, scope, make_decisions(1), previous=second)
        # A new version beside the changed one hides nothing.
        scope = make_scope(1)
        scope["closures"] += [make_closure(1, version=2, evidence_digest=sha("other")),
                              make_closure(1, version=3, evidence_digest=sha("version 3"))]
        self.assert_withheld(self.CONFLICT, scope, make_decisions(1), previous=second)

    def test_a_known_closure_version_cannot_disappear(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        second = self.issue(self.corrected(), make_decisions(1), previous=first)
        later = make_scope(1)
        later["closures"].append(make_closure(1, version=3, evidence_digest=sha("version 3")))

        for scope in (make_scope(1), later):
            self.assert_withheld(self.CONFLICT, scope, make_decisions(1), previous=second)

    def test_a_known_closure_that_is_no_longer_verified_is_named(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        second = self.issue(self.corrected(), make_decisions(1), previous=first)
        expected = [reason("closure_unverified", "task-1", "event-1")]
        scope = self.corrected(closure="unknown")
        scope["closures"][1]["evidence_digest"] = None
        self.assert_withheld(expected, scope, make_decisions(1), previous=second)
        scope["closures"].append(make_closure(1, version=3, evidence_digest=sha("version 3")))
        self.assert_withheld(expected, scope, make_decisions(1), previous=second)
        scope["closures"][1]["evidence_digest"] = sha("other")
        self.assert_withheld([*expected, *self.CONFLICT], scope, make_decisions(1),
                             previous=second)

    def test_a_really_new_version_is_a_changed_closure(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        second = self.issue(self.corrected(), make_decisions(1), previous=first)

        self.assertEqual(second["cause"], [cause("closure_changed", "task-1", "event-1")])

    def test_an_expense_without_an_amount_cannot_disappear(self) -> None:
        unpriced = {"expense_id": "expense-9", "costs": [], "source_digest": sha("source")}
        unknown = make_expense("expense-9", make_cost(None))
        for name, lost in (("unpriced", unpriced), ("unknown", unknown)):
            for others in ([], [make_expense()]):
                first = self.issue(make_scope(1), make_decisions(1), [lost, *others])
                with self.subTest(name=name, others=len(others)):
                    self.assert_withheld([reason("conflict_open", None, "expense-9")],
                                         make_scope(1), make_decisions(1), others, first)

    def test_a_known_closure_that_moves_to_another_generation_is_a_conflict(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        scope = make_scope(1, closures=[make_closure(1, generation=2)])

        self.assert_withheld(self.CONFLICT, scope, make_decisions(1), previous=first)

    def test_an_expense_that_is_still_without_an_amount_changes_nothing(self) -> None:
        unpriced = {"expense_id": "expense-9", "costs": [], "source_digest": sha("source")}
        first = self.issue(make_scope(1), make_decisions(1), [unpriced])

        self.assertEqual(self.issue(make_scope(1), make_decisions(1), [unpriced], first), first)

    def test_an_unpriced_expense_that_a_judgment_names_is_still_there(self) -> None:
        decisions = [make_decision(1, expense_ids=["expense-9"])]
        first = self.issue(make_scope(1), decisions, [make_expense()])

        self.assertEqual(self.issue(make_scope(1), decisions, [make_expense()], first), first)


class JudgedClosureTest(Suite):
    """Every judgment is compared with the closure of its own event and version."""

    def two_versions(self, **first: Any) -> Json:
        scope = make_scope(1)
        scope["closures"][0].update(first)
        scope["closures"].append(make_closure(1, version=2, evidence_digest=sha("version 2")))
        return scope

    def judged(self, **subject: Any) -> list[Json]:
        """Return a judgment of the first version and its successor for the second one."""
        first = make_decision(subject=make_subject(1, **subject))
        second = make_decision(subject=make_subject(1, version=2,
                                                    evidence_digest=sha("version 2")),
                               input_revision=2, predecessor=digest(first))
        return [first, second]

    def test_other_evidence_for_an_earlier_version_is_a_conflict(self) -> None:
        self.issue(self.two_versions(), self.judged())
        expected = [reason("conflict_open", "task-1", "event-1")]
        foreign = self.judged(evidence_digest=sha("foreign"))
        self.assert_withheld(expected, self.two_versions(), foreign)

        first = self.issue(make_scope(1), make_decisions(1))
        later = make_revision(make_decision(1),
                              subject=make_subject(1, evidence_digest=sha("foreign")))
        self.assert_withheld(expected, self.two_versions(), [make_decision(1), later],
                             previous=first)
        unproven = self.judged(closure="unknown", delivery="unknown",
                               evidence_digest=sha("foreign"))
        self.assert_withheld(expected, self.two_versions(), unproven)

    def test_a_judgment_of_an_unverified_version_never_counts(self) -> None:
        expected = [reason("closure_unverified", "task-1", "event-1")]
        for state, evidence in (("unverified", sha("closure 1")), ("unknown", None)):
            scope = self.two_versions(closure=state, evidence_digest=evidence)
            with self.subTest(state=state):
                self.assert_withheld(expected, scope, self.judged())
                provisional = self.judged(closure="unverified", delivery="unknown",
                                          evidence_digest=None)
                self.assertEqual(self.issue(scope, provisional)["observations"][0]["history"],
                                 [digest(provisional[0])])
                # The version itself does no harm when nobody judged it.
                self.issue(scope, [make_decision(subject=make_subject(
                    1, version=2, evidence_digest=sha("version 2")))])

    def test_a_judgment_is_compared_although_the_latest_closure_is_unverified(self) -> None:
        scope = self.two_versions()
        scope["closures"][1].update(closure="unknown", evidence_digest=None)
        foreign = make_decision(subject=make_subject(1, evidence_digest=sha("foreign")))

        self.assert_withheld([reason("closure_unverified", "task-1", "event-1"),
                              reason("conflict_open", "task-1", "event-1")], scope, [foreign])

    def test_a_judgment_of_a_version_that_is_not_listed_is_a_conflict(self) -> None:
        scope = make_scope(1)
        scope["closures"] = self.two_versions()["closures"][1:]

        self.assert_withheld([reason("conflict_open", "task-1", "event-1")], scope, self.judged())

    def test_the_judgments_of_an_earlier_event_are_compared_as_well(self) -> None:
        current = make_decision(subject=make_subject(1, event_id="event-1b"))
        for changes, code in (({"evidence_digest": sha("other")}, "conflict_open"),
                              ({"closure": "unknown", "evidence_digest": None},
                               "closure_unverified"), ({"version": 2}, "conflict_open")):
            scope = make_scope(1, closures=[
                make_closure(1, **changes), make_closure(1, event_id="event-1b", generation=2)])
            with self.subTest(changes=changes):
                self.assert_withheld([reason(code, "task-1", "event-1")], scope,
                                     [make_decision(1), current])


class RepairedRuleTest(Suite):
    def test_a_finding_that_a_later_signal_does_not_repeat_stays_visible(self) -> None:
        old = make_signal(1)
        new = {**old, "input_revision": 2, "finding_id": "finding-2"}
        # The same name under the closure does not stand in for the signal.
        for decisions in ([make_decision(1)], [make_decision(1, "finding-1", "refuted")]):
            result = self.issue(make_scope(1), [*decisions, old, new])
            self.assertEqual(result["gaps"],
                             [gap("finding_not_repeated", "task-1", "finding-1")])

    def closed_again(self) -> tuple[Json, list[Json], Json]:
        """Return scope, decisions and summary of a task that was reopened and closed again."""
        decisions = make_decisions(1)
        first = self.issue(make_scope(1), decisions)
        scope = make_scope(1)
        scope["closures"][0]["corrections"] = [make_correction("reopened")]
        second = self.issue(scope, decisions, previous=first)
        scope["closures"].append(make_closure(1, event_id="event-1b", generation=2))
        decisions.append(make_decision(1, "finding-9", "local_problem",
                                       make_subject(1, event_id="event-1b")))
        return scope, decisions, self.issue(scope, decisions, previous=second)

    def test_a_new_closure_that_turns_unverified_brings_no_older_judgment_back(self) -> None:
        scope, decisions, third = self.closed_again()
        expected = [reason("closure_unverified", "task-1", "event-1b")]
        later = make_closure(1, event_id="event-1b", generation=2, version=2,
                             closure="unverified", evidence_digest=None)
        defect = {**later, "corrections": [make_correction("defect", "correction-2")]}
        itself = {**scope["closures"][1], "closure": "unverified", "evidence_digest": None}
        for name, closures in {"later version": [*scope["closures"], later],
                               "with a defect": [*scope["closures"], defect],
                               "itself": [scope["closures"][0], itself]}.items():
            with self.subTest(name=name):
                self.assert_withheld(expected, {**scope, "closures": closures}, decisions,
                                     previous=third)
        # The rules apply as before as soon as the closure is verified.
        verified = {**later, "closure": "verified", "evidence_digest": sha("version 2")}
        fourth = self.issue({**scope, "closures": [*scope["closures"], verified]}, decisions,
                            previous=third)
        self.assertEqual(fourth["cause"], [cause("closure_changed", "task-1", "event-1b")])
        self.assertEqual(self.issue(scope, decisions, previous=third), third)

    def test_a_receipt_for_an_event_that_is_not_listed_is_named(self) -> None:
        for state in ("terminal", "open"):
            scope = make_scope(2, managed=True)
            scope["receipts"].append(make_receipt(1, event_id="event-0", state=state))
            with self.subTest(state=state):
                self.assert_withheld([reason("closure_unverified", "task-1", "event-0")], scope,
                                     make_decisions(2))

    def test_a_receipt_for_the_event_of_another_task_is_a_conflict_for_both(self) -> None:
        scope = make_scope(2, managed=True)
        scope["receipts"].append(make_receipt(1, event_id="event-2"))

        self.assert_withheld([reason("conflict_open", f"task-{number}", "event-2")
                              for number in (1, 2)], scope, make_decisions(2))

    def test_one_terminal_receipt_is_enough_while_the_copies_name_several_events(self) -> None:
        scope = make_scope(1, managed=True)
        scope["closures"].append(make_closure(1, event_id="event-1b"))
        conflict = reason("conflict_open", "task-1", "event-1", "event-1b")
        for number in (0, 1):
            scope["receipts"] = [make_receipt(1, event_id=("event-1", "event-1b")[number])]
            self.assert_withheld([conflict], scope, make_decisions(1))
        scope["receipts"] = []
        self.assert_withheld([conflict, reason("receipt_missing", "task-1", "event-1",
                                               "event-1b")], scope, make_decisions(1))

    def test_the_highest_revision_has_no_successor(self) -> None:
        first = self.issue(make_scope(1), make_decisions(1))
        second = self.issue(make_scope(1), make_decisions(1), [make_expense()], first)
        last = {**second, "revision": 9007199254740991}
        summary.validate_summary(last)

        self.assertEqual(self.issue(make_scope(1), make_decisions(1), [make_expense()], last),
                         last)
        self.assert_refused(lambda: summary.summarize(
            make_scope(1), make_decisions(1), [make_expense(), make_expense("expense-2")], last),
            "revision_exhausted")
        before = {**last, "revision": last["revision"] - 1}
        self.assertEqual(self.issue(make_scope(1), make_decisions(1), [
            make_expense(), make_expense("expense-2")], before)["revision"], last["revision"])


class LateEvidenceTest(Suite):
    """A judgment may say itself that its closure was not verified yet."""

    UNVERIFIED = [reason("closure_unverified", "task-1", "event-1")]

    @staticmethod
    def provisional(state: str = "unverified", finding_id: str = "finding-1",
                    **changes: Any) -> Json:
        subject = make_subject(1, closure=state, delivery="provisional", evidence_digest=None)
        return make_decision(1, finding_id, "local_problem", subject, **changes)

    @staticmethod
    def scope(state: str = "unverified", *later: Json) -> Json:
        return make_scope(1, closures=[
            make_closure(1, closure=state, evidence_digest=None),
            *(later or [make_closure(1, version=2, evidence_digest=sha("version 2"))])])

    @staticmethod
    def review(finding_id: str = "finding-1", earlier: Json | None = None,
               **subject: Any) -> Json:
        """Return the verified review of the second version, or of the given subject."""
        return make_decision(1, finding_id, "refuted", make_subject(1, **(subject or {
            "version": 2, "evidence_digest": sha("version 2")})), input_revision=2,
            predecessor=None if earlier is None else digest(earlier))

    def test_late_evidence_ends_the_provisional_state(self) -> None:
        for listed, stated in itertools.product(("unverified", "unknown"), repeat=2):
            early = self.provisional(stated)
            result = self.issue(self.scope(listed), [early, self.review(earlier=early)])
            with self.subTest(listed=listed, stated=stated):
                self.assertEqual(result["conclusions"], counts(refuted=1))
                self.assertEqual((result["accepted"], result["gaps"]), (["task-1"], []))
                self.assertEqual(result["observations"][0]["history"], [digest(early)])

    def test_a_provisional_finding_that_is_not_repeated_stays_visible(self) -> None:
        early = self.provisional(expense_ids=["expense-9"])
        result = self.issue(self.scope(), [early, self.review("finding-2")])

        self.assertEqual(result["conclusions"], counts(refuted=1))
        self.assertEqual([row["decision_digest"] for row in result["tasks"][0]["replaced"]],
                         [digest(early)])
        self.assertEqual(result["gaps"], [gap("expense_unpriced", None, "expense-9"),
                                          gap("finding_not_repeated", "task-1", "finding-1")])

    def test_a_new_generation_ends_the_provisional_state_too(self) -> None:
        early = self.provisional()
        scope = self.scope("unknown", make_closure(1, event_id="event-1b", generation=2))
        for finding_id, gaps in (("finding-1", []), ("finding-2", [
                gap("finding_not_repeated", "task-1", "finding-1")])):
            with self.subTest(finding_id=finding_id):
                result = self.issue(scope, [early, self.review(finding_id, event_id="event-1b")])
                self.assertEqual(result["conclusions"], counts(refuted=1))
                self.assertEqual((result["accepted"], result["gaps"]), (["task-1"], gaps))

    def test_a_saved_summary_is_corrected_after_late_evidence(self) -> None:
        first_review = make_decision(1, "finding-1", "refuted")
        first = self.issue(make_scope(1), [first_review])
        early = self.provisional(input_revision=2, predecessor=digest(first_review))
        early["subject"]["version"] = 2
        scope = make_scope(1)
        scope["closures"].append(make_closure(1, version=2, closure="unverified",
                                              evidence_digest=None))
        self.assert_withheld(self.UNVERIFIED, scope, [first_review, early], previous=first)
        scope["closures"].append(make_closure(1, version=3, evidence_digest=sha("version 3")))
        self.assert_withheld([reason("review_missing", "task-1", "event-1")], scope,
                             [first_review, early], previous=first)
        late = make_decision(1, "finding-1", "refuted", make_subject(
            1, version=3, evidence_digest=sha("version 3")), input_revision=3,
            predecessor=digest(early))
        second = self.issue(scope, [first_review, early, late], previous=first)

        self.assertEqual((second["revision"], second["accepted"]), (2, ["task-1"]))
        self.assertEqual(second["conclusions"], counts(refuted=1))
        self.assertEqual(second["observations"][0]["history"],
                         [digest(first_review), digest(early)])
        self.assertEqual(self.issue(scope, [first_review, early, late], previous=second), second)

    def test_a_provisional_judgment_alone_is_never_enough(self) -> None:
        early = self.provisional()
        only = make_scope(1, closures=[make_closure(1, closure="unverified",
                                                    evidence_digest=None)])
        self.assert_withheld(self.UNVERIFIED, only, [early])
        missing = [reason("review_missing", "task-1", "event-1")]
        self.assert_withheld(missing, self.scope(), [early])
        self.assert_withheld(missing, self.scope(), [
            early, {**self.review(earlier=early), "verification": "unverified"}])

    def test_a_claim_of_a_verified_closure_still_withholds(self) -> None:
        for changes in ({}, {"delivery": "provisional"}, {"parent": "open"}):
            claim = make_decision(1, "finding-1", "missing_data", make_subject(1, **changes))
            for scope, review in (
                    (self.scope(), self.review(earlier=claim)),
                    (self.scope("unknown", make_closure(1, event_id="event-1b", generation=2)),
                     self.review(event_id="event-1b"))):
                with self.subTest(changes=changes, event=review["event_id"]):
                    self.assert_withheld(self.UNVERIFIED, scope, [claim, review])

    def test_a_provisional_judgment_with_other_evidence_is_still_a_conflict(self) -> None:
        early = self.provisional()
        early["subject"]["evidence_digest"] = sha("other")
        scope = self.scope()
        scope["closures"][0]["evidence_digest"] = sha("closure 1")

        self.assert_withheld([reason("conflict_open", "task-1", "event-1")], scope,
                             [early, self.review(earlier=early)])


class HypothesisRevisionTest(Suite):
    """Only the last judgment of a finding speaks for it within one input revision."""

    MISSING = [reason("review_missing", "task-1", "event-1")]

    @staticmethod
    def scope() -> Json:
        return make_scope(1, closures=[
            make_closure(1, closure="unverified", evidence_digest=None),
            make_closure(1, version=2, evidence_digest=sha("version 2"))])

    @staticmethod
    def judged(finding_id: str = "finding-1", **changes: Any) -> Json:
        return make_decision(1, finding_id, "refuted", make_subject(
            1, version=2, evidence_digest=sha("version 2")),
            **{"input_revision": 2, "hypothesis_revision": 1, **changes})

    def starts(self, **changes: Any) -> dict[str, Json]:
        """Return a judgment without a critic, and one before the closure was verified."""
        early = make_subject(1, closure="unverified", delivery="provisional",
                             evidence_digest=None)
        return {"no critic": self.judged(verification="unverified", **changes),
                "before the closure": make_decision(
                    1, "finding-1", "missing_data", early,
                    **{"input_revision": 2, "hypothesis_revision": 1, **changes})}

    def test_a_replaced_judgment_of_the_same_input_is_history(self) -> None:
        for name, start in self.starts().items():
            last = self.judged(hypothesis_revision=2, predecessor=digest(start))
            with self.subTest(name=name):
                result = self.issue(self.scope(), [start, last])
                self.assertEqual(result["conclusions"], counts(refuted=1))
                self.assertEqual((result["accepted"], result["gaps"]), (["task-1"], []))
                self.assertEqual(result["observations"][0]["history"], [digest(start)])

    def test_the_same_holds_after_an_issued_summary(self) -> None:
        first_review = self.judged(input_revision=1)
        first = self.issue(self.scope(), [first_review])
        for name, start in self.starts(predecessor=digest(first_review)).items():
            last = self.judged(hypothesis_revision=2, predecessor=digest(start))
            with self.subTest(name=name):
                self.assert_withheld(self.MISSING, self.scope(), [first_review, start],
                                     previous=first)
                second = self.issue(self.scope(), [first_review, start, last], previous=first)
                self.assertEqual(second["revision"], 2)
                self.assertEqual(second["observations"][0]["history"],
                                 [digest(first_review), digest(start)])

    def test_the_last_judgment_of_every_finding_has_to_be_verified(self) -> None:
        for name, start in self.starts().items():
            verified = self.judged()
            relapse = {**start, "hypothesis_revision": 2, "predecessor": digest(verified)}
            with self.subTest(name=name):
                for rows in itertools.permutations([start, self.judged("finding-2")]):
                    self.assert_withheld(self.MISSING, self.scope(), list(rows))
                self.assert_withheld(self.MISSING, self.scope(), [verified, relapse])

    def test_a_replaced_judgment_does_not_need_the_current_version(self) -> None:
        scope = make_scope(1)
        scope["closures"].append(make_closure(1, version=2, evidence_digest=sha("version 2")))
        start = make_decision(1, "finding-1", "refuted", input_revision=2, hypothesis_revision=1)
        last = self.judged(hypothesis_revision=2, predecessor=digest(start))

        self.assertEqual(self.issue(scope, [start, last])["accepted"], ["task-1"])
        self.assert_withheld(self.MISSING, scope, [start])

    def test_a_provisional_judgment_of_a_version_that_is_not_listed_is_a_conflict(self) -> None:
        scope = self.scope()
        del scope["closures"][0]
        for start in self.starts().values():
            start["subject"]["version"] = 1
            last = self.judged(hypothesis_revision=2, predecessor=digest(start))
            self.assert_withheld([reason("conflict_open", "task-1", "event-1")], scope,
                                 [start, last])


class TaskNameTest(Suite):
    """A judgment without a task name says nothing about the task of its event."""

    @staticmethod
    def signals(*names: str | None) -> list[Json]:
        """Return linked judgments of one signal, each with the given task name."""
        rows: list[Json] = []
        for name in names:
            row = make_revision(rows[-1]) if rows else make_signal(1)
            rows.append({**row, "subject": {**row["subject"], "task_id": name}})
        return rows

    def test_an_event_belongs_to_the_one_task_that_its_judgments_name(self) -> None:
        for names in ((None, "task-2"), ("task-2", None), (None, "task-2", None),
                      ("task-2", None, "task-2")):
            rows = self.signals(*names)
            for order in (rows, rows[::-1]):
                with self.subTest(names=names, first=order[0]["input_revision"]):
                    result = self.issue(make_scope(), [*order, *make_decisions()])
                    found = [row for row in result["observations"]
                             if row["event_id"] == "signal-1"]
                    self.assertEqual([(row["task_id"], row["decision_digest"], row["history"])
                                      for row in found],
                                     [("task-2", digest(rows[-1]),
                                       [digest(row) for row in rows[:-1]])])
                    self.assertEqual(result["conclusions"],
                                     counts(no_signal=3, local_problem=1))

    def test_a_later_judgment_with_or_without_a_name_gives_a_linked_revision(self) -> None:
        for names in (("task-2", None), ("task-2", None, "task-2"), (None, "task-2", None)):
            rows = self.signals(*names)
            first = self.issue(make_scope(), [*make_decisions(), *rows[:-1]])
            with self.subTest(names=names):
                second = self.issue(make_scope(), [*make_decisions(), *rows], previous=first)
                self.assertEqual((second["revision"], second["predecessor"]), (2, digest(first)))
                self.assertEqual(second["cause"], [cause("review_changed", "task-2", "event-2")])

    def test_a_name_that_arrives_after_an_issued_summary_ends_the_wait(self) -> None:
        first = self.issue(make_scope(), make_decisions())
        rows = self.signals(None, "task-2")

        self.assert_withheld([reason("task_unlisted", None, "signal-1")], make_scope(),
                             [*make_decisions(), rows[0]], previous=first)
        second = self.issue(make_scope(), [*make_decisions(), *rows], previous=first)
        self.assertEqual(second["revision"], 2)

    def test_two_different_names_are_a_conflict_for_both_tasks(self) -> None:
        both = [reason("conflict_open", f"task-{number}", "signal-1") for number in (1, 2)]
        first = self.issue(make_scope(), make_decisions())
        for names in set(itertools.permutations(["task-1", "task-2", None])) | {
                ("task-1", "task-2"), ("task-2", "task-1")}:
            for previous in (None, first):
                with self.subTest(names=names, has_previous=previous is not None):
                    self.assert_withheld(both, make_scope(),
                                         [*make_decisions(), *self.signals(*names)],
                                         previous=previous)

    def test_no_name_or_a_name_outside_the_inventory_stays_unlisted(self) -> None:
        first = self.issue(make_scope(), make_decisions())
        for names, task in (((None, None), None), ((None, "task-9"), "task-9"),
                            (("task-9", None), "task-9"),
                            (("task-1", None, "task-9"), "task-9")):
            for previous in (None, first):
                with self.subTest(names=names, has_previous=previous is not None):
                    self.assert_withheld([reason("task_unlisted", task, "signal-1")],
                                         make_scope(),
                                         [*make_decisions(), *self.signals(*names)],
                                         previous=previous)

    def test_a_listed_closure_does_not_replace_the_missing_name(self) -> None:
        unnamed = make_decision(subject=make_subject(1, task_id=None))

        self.assert_withheld([reason("task_unlisted", None, "event-1")], make_scope(1),
                             [unnamed])
        self.issue(make_scope(1), [unnamed, make_revision(make_decision(),
                                                          predecessor=digest(unnamed))])


if __name__ == "__main__":
    unittest.main()
