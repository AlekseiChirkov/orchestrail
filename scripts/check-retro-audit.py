#!/usr/bin/env python3
"""Offline checks for the repeatable audit of low-priority judgments.

The draw is compared with a second implementation that shares no code with the module.
All judgments, reviewers and amounts are synthetic, and every time is given by the test.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
import copy
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys
from types import ModuleType
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/retro_audit.py"
Json = dict[str, Any]

FROZEN, START, INSIDE, END, LATER = (f"2031-01-01T{hour}:00:00Z"
                                     for hour in ("08", "09", "10", "17", "18"))
LETTERS = ["j-a", "j-b", "j-c", "j-d", "j-e"]
MARKER = "secret value"
JUNK = (None, True, -1, 1.5, "", MARKER, "\ud800", [], [[]], {}, {"a": {"b": []}})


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


audit = load_module(MODULE)


def call(name: str, *arguments: Any, **options: Any) -> Any:
    """Call a function of the module. A missing one is a failure and no error."""
    function = getattr(audit, name, None)
    if function is None:
        raise AssertionError(f"scripts/retro_audit.py has no function {name}")
    return function(*arguments, **options)


# Builders

def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def content_digest(value: Any) -> str:
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def person(name: str) -> Json:
    return {"worker_id": name, "session_digest": digest(f"session of {name}")}


AUDITOR = person("auditor")


def make_plan(**changes: Any) -> Json:
    return {"schema_version": 1, "kind": "audit_plan", "audit_id": "audit-1", "depths": [1, 2],
            "start": START, "end": END, "seed": 7, "sample_size": 2,
            "budget": {"amount": "10", "basis": "billed", "unit": "EUR"},
            "frozen_at": FROZEN, **changes}


def make_judgment(number: int, depth: int = 1, **changes: Any) -> Json:
    return {"event_id": f"event-{number}", "input_revision": 1,
            "finding_id": "event" if depth == 1 else f"finding-{number}", "revision": 1,
            "depth": depth, "reason": "ordinary_result" if depth == 1 else "inside_noise",
            "reviewer": person(f"critic-{number}"), "facts_digest": digest(f"facts {number}"),
            "recorded_at": INSIDE, **changes}


def identity(row: Json) -> str:
    return content_digest([row["event_id"], row["input_revision"], row["finding_id"]])


def expected_draw(identifiers: Iterable[str], seed: int, audit_id: str, size: int) -> list[Json]:
    """Draw by the written rule, without any code of the module."""
    rest, rows = sorted(identifiers), []
    while rest and len(rows) < size:
        number = len(rows) + 1
        prefix = hashlib.sha256(f"{seed}:audit:{audit_id}:{number}".encode("ascii")).hexdigest()
        index = int(prefix[:16], 16) % len(rest)
        rows.append({"draw": number, "remaining": len(rest), "index": index,
                     "judgment_id": rest[index]})
        rest = rest[:index] + rest[index + 1:]
    return rows


class Audit:
    """One plan with its judgments, its draw and the answers for the drawn cases."""

    def __init__(self, depths: Iterable[int] = (1, 2, 1, 2, 2), **changes: Any) -> None:
        self.plan = make_plan(**changes)
        self.judgments = [make_judgment(number, depth) for number, depth in enumerate(depths, 1)]
        self.reassessments: list[Json] = []
        self.expenses: list[Json] = []
        self.record: Json | None = call("draw", self.plan, self.judgments, LATER)["draw"]

    @property
    def cases(self) -> list[int]:
        assert self.record is not None
        return [row["draw"] for row in self.record["cases"]]

    def original(self, case: int) -> Json:
        assert self.record is not None
        wanted = self.record["cases"][case - 1]["judgment_id"]
        return next(row for row in self.judgments if identity(row) == wanted)

    def packet(self, case: int, reviewer: Json = AUDITOR) -> Json:
        return call("packet", self.plan, self.judgments, self.record, case, reviewer)

    def answer(self, case: int, depth: int | None = None, **changes: Any) -> Json:
        """Confirm the given depth, or the original one."""
        value = self.original(case)["depth"] if depth is None else depth
        row = {"schema_version": 1, "kind": "audit_reassessment", "case": case,
               "packet_digest": content_digest(self.packet(case)["packet"]),
               "reviewer": copy.deepcopy(AUDITOR), "depth": {"value": value, "reason": None},
               "confirmation_digest": digest(f"confirmation {case}"), **changes}
        self.reassessments.append(row)
        return row

    def pay(self, case: int, value: str | None = "1", **changes: Any) -> Json:
        row = {"expense_id": f"cost-{case}", "case": case, "source_digest": digest("invoice"),
               "costs": [{"basis": "billed", "unit": "EUR", "value": value,
                          "reason": "price_missing" if value is None else None}], **changes}
        self.expenses.append(row)
        return row

    def result(self) -> Json:
        return call("audit_report", self.plan, self.judgments, self.record,
                    self.reassessments, self.expenses)

    def report(self) -> Json:
        return self.result()["report"]


def worked_example() -> Audit:
    """Two of five cases, and the first one hides a critical signal."""
    example = Audit()
    example.answer(1, 5)
    example.answer(2)
    example.pay(1, "3")
    example.pay(2, "1.5")
    return example


def costs(report: Json) -> dict[int, tuple[str | None, str | None]]:
    return {row["depth"]: (row["value"], row["reason"]) for row in report["cost_by_depth"]}


def unknown(reason: str) -> Json:
    return {"value": None, "reason": reason}


def known(value: str) -> Json:
    return {"value": value, "reason": None}


class AuditCase(unittest.TestCase):
    maxDiff = None

    def refused(self, label: str, action: Callable[[], Any]) -> None:
        """Expect a ValueError whose message shows nothing of the invalid value."""
        with self.subTest(label):
            with self.assertRaises(ValueError) as caught:
                action()
            self.assertNotIn(MARKER, str(caught.exception))

    def broken(self, record: Json, allowed: Iterable[tuple[str, Any]] = ()) -> Iterator[
            tuple[str, Any]]:
        """Yield the record with one wrong container, key or value at a time."""
        accepted = [(name, repr(value)) for name, value in allowed]
        for value in JUNK:
            yield f"record={value!r}", value
            for name in record:
                if (name, repr(value)) not in accepted:
                    yield f"{name}={value!r}", {**record, name: value}
        for name in record:
            yield f"without {name}", {key: value for key, value in record.items() if key != name}
        yield "extra field", {**record, MARKER: 1}
        yield "number as key", {**record, 1: 1}


# Draw

class DrawTests(AuditCase):
    def rows(self, identifiers: list[str], size: int, **changes: Any) -> list[Json]:
        return call("draw_cases", identifiers, **{"seed": 7, "audit_id": "audit-1",
                                                  "sample_size": size, **changes})

    def test_worked_example_draws_two_of_five(self) -> None:
        self.assertEqual(self.rows(LETTERS, 2), [
            {"draw": 1, "remaining": 5, "index": 3, "judgment_id": "j-d"},
            {"draw": 2, "remaining": 4, "index": 0, "judgment_id": "j-a"}])

    def test_sample_as_large_as_the_population_takes_all(self) -> None:
        rows = self.rows(LETTERS[:3], 3)
        self.assertEqual([row["index"] for row in rows], [1, 0, 0])
        self.assertEqual([row["judgment_id"] for row in rows], ["j-b", "j-a", "j-c"])

    def test_fewer_judgments_than_planned_are_all_drawn_once(self) -> None:
        rows = self.rows(LETTERS, 9)
        self.assertEqual(sorted(row["judgment_id"] for row in rows), LETTERS)
        self.assertEqual([row["remaining"] for row in rows], [5, 4, 3, 2, 1])

    def test_draw_equals_the_second_implementation_in_every_order(self) -> None:
        source = random.Random(5)
        for size in (0, 1, 2, 7, 40):
            names = [digest(f"{size} {number}") for number in range(size)]
            for seed, audit_id, taken in ((0, "a", 1), (12, "a:audit:b", 5),
                                          (9007199254740991, "Z.9", 40)):
                expected = expected_draw(names, seed, audit_id, taken)
                for order in (names, sorted(names), source.sample(names, size)):
                    with self.subTest(size=size, seed=seed):
                        self.assertEqual(self.rows(list(order), taken, seed=seed,
                                                   audit_id=audit_id), expected)

    def test_invalid_arguments_of_the_draw_are_refused(self) -> None:
        for value in (None, "j-a", 5, {"j-a": 1}, ["j-a", "j-a"], ["j-a", None], [["j-a"]],
                      [True], [MARKER], ["\ud800"]):
            self.refused(f"ids={value!r}", lambda: self.rows(value, 1))
        for name, values in (("seed", (None, True, -1, "7", 7.0)),
                             ("audit_id", (None, 1, "", "a\u00e9", "\ud800", MARKER, [])),
                             ("sample_size", (None, True, 0, -1, "2", 2.0))):
            for value in values:
                self.refused(f"{name}={value!r}", lambda: self.rows(LETTERS, 2, **{name: value}))

    def test_judgment_id_is_the_digest_of_event_input_revision_and_finding(self) -> None:
        self.assertEqual(call("judgment_id", "event-1", 2, "event"),
                         content_digest(["event-1", 2, "event"]))
        for label, arguments in (("event", (MARKER, 1, "event")), ("boolean", ("e", True, "event")),
                                 ("zero", ("e", 0, "event")), ("finding", ("e", 1, None))):
            self.refused(label, lambda: call("judgment_id", *arguments))


class PopulationTests(AuditCase):
    def drawn(self, judgments: list[Json], now: str = LATER, **changes: Any) -> Json:
        return call("draw", make_plan(sample_size=50, **changes), judgments, now)

    def identifiers(self, judgments: list[Json], **changes: Any) -> list[str]:
        record = self.drawn(judgments, **changes)["draw"]
        self.assertEqual(record["eligible"], len(record["cases"]))
        return sorted(row["judgment_id"] for row in record["cases"])

    def test_stored_draw_names_its_plan_and_every_step(self) -> None:
        judgments = [make_judgment(number) for number in range(1, 6)]
        names = [identity(row) for row in judgments]
        self.assertEqual(call("draw", make_plan(), judgments, END), {
            "status": "done", "reasons": [],
            "draw": {"schema_version": 1, "kind": "audit_draw", "audit_id": "audit-1",
                     "plan_digest": content_digest(make_plan()), "eligible": 5,
                     "cases": expected_draw(names, 7, "audit-1", 2)}})

    def test_start_is_included_and_end_is_excluded(self) -> None:
        times = {START: True, END: False, "2031-01-01T08:59:59.999Z": False,
                 "2031-01-01T16:59:59.999Z": True, "2031-01-01T17:00:00.000Z": False}
        for time, is_inside in times.items():
            row = make_judgment(1, recorded_at=time)
            with self.subTest(time):
                self.assertEqual(self.identifiers([row]), [identity(row)] if is_inside else [])

    def test_only_the_depths_one_and_two_are_eligible(self) -> None:
        rows = [make_judgment(depth, depth) for depth in range(1, 6)]
        self.assertEqual(self.identifiers(rows), sorted(map(identity, rows[:2])))

    def test_only_the_latest_judgment_of_a_finding_counts(self) -> None:
        first = make_judgment(1, 2)
        for label, changes in (("judgment", {"revision": 2}), ("input", {"input_revision": 2})):
            later = {**first, **changes, "recorded_at": "2031-01-01T11:00:00Z"}
            raised = {**later, "depth": 3, "reason": "plausible_departure"}
            outside = {**raised, "recorded_at": END}
            for rows in ([first, later], [later, first]):
                with self.subTest(label):
                    self.assertEqual(self.identifiers(rows), [identity(later)])
            with self.subTest(f"{label} with a higher depth"):
                self.assertEqual(self.identifiers([raised, first]), [])
            with self.subTest(f"{label} after the interval"):
                self.assertEqual(self.identifiers([outside, first]), [identity(first)])

    def test_only_the_latest_input_revision_of_an_event_counts(self) -> None:
        first = make_judgment(1)
        other = make_judgment(1, 2, finding_id="finding-other")
        for depth, eligible in ((2, True), (5, False)):
            later = make_judgment(1, depth, input_revision=2)
            for rows in ([first, other, later], [later, other, first]):
                with self.subTest(depth=depth):
                    self.assertEqual(self.identifiers(rows), [identity(later)] if eligible else [])
        outside = make_judgment(1, 2, input_revision=2, recorded_at=END)
        self.assertEqual(self.identifiers([first, outside]), [identity(first)])

    def test_two_findings_of_one_event_are_two_judgments(self) -> None:
        rows = [make_judgment(1, 2), make_judgment(1, 2, finding_id="finding-other")]
        self.assertEqual(self.identifiers(rows), sorted(map(identity, rows)))

    def test_equal_copy_counts_once_and_a_different_one_is_refused(self) -> None:
        row = make_judgment(1, 2)
        self.assertEqual(self.identifiers([row, copy.deepcopy(row)]), [identity(row)])
        for changes in ({"depth": 3}, {"reason": "other"}, {"reviewer": AUDITOR},
                        {"recorded_at": END}, {"facts_digest": digest("other")}):
            self.refused(str(sorted(changes)), lambda: self.drawn([row, {**row, **changes}]))

    def test_later_revision_with_an_earlier_time_is_refused(self) -> None:
        row = make_judgment(1, 2, recorded_at="2031-01-01T12:00:00Z")
        for changes in ({"revision": 2}, {"input_revision": 2}):
            self.refused(str(changes),
                         lambda: self.drawn([row, {**row, **changes, "recorded_at": INSIDE}]))

    def test_nothing_is_drawn_before_the_interval_has_ended(self) -> None:
        withheld = {"status": "withheld", "reasons": ["interval_open"], "draw": None}
        for now in (START, "2031-01-01T16:59:59.9Z"):
            self.assertEqual(self.drawn([make_judgment(1)], now), withheld)
        self.assertEqual(self.drawn([make_judgment(1)], END)["status"], "done")
        for now in (None, 5, "2031-01-01", MARKER, []):
            self.refused(repr(now), lambda: self.drawn([], now))

    def test_plan_that_was_frozen_after_the_start_draws_nothing(self) -> None:
        for frozen_at in (INSIDE, "2031-01-01T09:00:00.001Z", LATER):
            for judgments in ([make_judgment(1)], []):
                with self.subTest(frozen_at, judgments=len(judgments)):
                    self.assertEqual(self.drawn(judgments, frozen_at=frozen_at), {
                        "status": "withheld", "reasons": ["plan_too_late"], "draw": None})
        self.assertEqual(self.drawn([], frozen_at=START)["status"], "done")

    def test_population_without_a_judgment_gives_an_empty_draw(self) -> None:
        record = self.drawn([])["draw"]
        self.assertEqual((record["eligible"], record["cases"]), (0, []))


class ShapeTests(AuditCase):
    def test_invalid_plan_is_refused_by_every_function(self) -> None:
        call("validate_plan", make_plan())
        for label, value in self.broken(make_plan()):
            self.refused(label, lambda: call("validate_plan", value))
        for name, values in (("schema_version", (2, "1")), ("kind", ("audit_draw",)),
                             ("depths", ([1], [2, 1], [1, 2, 3], [True, 2], [1, 1], (1, 2))),
                             ("audit_id", ("a\u00e9", "a/b")), ("sample_size", (0, "2", 2.0)),
                             ("seed", ("7", 2 ** 60)), ("end", (START, FROZEN, "2031-01-02")),
                             ("start", ("2031-01-01T09:00:00+00:00", "2031-02-30T09:00:00Z")),
                             ("budget", ({"amount": "1.0", "basis": "billed", "unit": "EUR"},
                                         {"amount": 1, "basis": "billed", "unit": "EUR"},
                                         {"amount": "-1", "basis": "billed", "unit": "EUR"},
                                         {"amount": "1", "basis": "billed"}))):
            for value in values:
                self.refused(f"{name}={value!r}",
                             lambda: call("validate_plan", make_plan(**{name: value})))
        late = make_plan(kind="other")
        for name, arguments in (("draw", (late, [], LATER)),
                                ("audit_report", (late, [], None, [], [])),
                                ("packet", (late, [], None, 1, AUDITOR))):
            self.refused(name, lambda: call(name, *arguments))

    def test_invalid_judgment_is_refused(self) -> None:
        for label, value in self.broken(make_judgment(1)):
            self.refused(label, lambda: call("draw", make_plan(), [value], LATER))
        for name, values in (("depth", (0, 6, "1", 1.0)), ("revision", (0, "1")),
                             ("input_revision", (0, 1.0)), ("facts_digest", ("A" * 64, "a" * 63)),
                             ("reviewer", ({"worker_id": "a"}, {**AUDITOR, "worker_id": None},
                                           {**AUDITOR, "session_digest": "a"}))):
            for value in values:
                self.refused(f"{name}={value!r}", lambda: call(
                    "draw", make_plan(), [make_judgment(1, **{name: value})], LATER))
        for value in (None, {}, "event", make_judgment(1), (make_judgment(1),)):
            self.refused(repr(value)[:20], lambda: call("draw", make_plan(), value, LATER))

    def test_invalid_reassessment_is_refused(self) -> None:
        example = worked_example()
        valid = example.reassessments[1]
        for label, value in self.broken(valid, [("confirmation_digest", None)]):
            example.reassessments[1] = value
            self.refused(label, example.result)
        for depth in ({"value": None, "reason": None}, {"value": 1, "reason": "x"}, {"value": 1},
                      {"value": True, "reason": None}, {"value": 6, "reason": None},
                      {"value": 0, "reason": None}, {"value": "1", "reason": None}):
            example.reassessments[1] = {**valid, "depth": depth}
            self.refused(repr(depth), example.result)
        for value in (None, {}, valid, "x"):
            example.reassessments = value
            self.refused(f"list={value!r}"[:30], example.result)

    def test_invalid_expense_is_refused(self) -> None:
        example = worked_example()
        valid = example.expenses[1]
        for label, value in self.broken(valid, [("costs", [])]):
            example.expenses[1] = value
            self.refused(label, example.result)
        cost = valid["costs"][0]
        for value in ({**cost, "value": 1}, {**cost, "value": "1.50"}, {**cost, "value": "-1"},
                      {**cost, "value": None}, {**cost, "reason": "x"}, {**cost, "basis": None}):
            example.expenses[1] = {**valid, "costs": [value]}
            self.refused(repr(value), example.result)
        example.expenses[1] = {**valid, "costs": [cost, cost]}
        self.refused("repeated basis", example.result)
        for value in (None, {}, valid):
            example.expenses = value
            self.refused(f"list={value!r}"[:30], example.result)

    def test_case_outside_the_draw_is_refused(self) -> None:
        for case in (0, 3, True, "1", 1.0):
            example = worked_example()
            self.refused(f"packet {case!r}", lambda: example.packet(case))
            example.reassessments[0]["case"] = case
            self.refused(f"reassessment {case!r}", example.result)
            example = worked_example()
            example.expenses[0]["case"] = case
            self.refused(f"expense {case!r}", example.result)

    def test_stored_draw_must_equal_the_draw_from_plan_and_judgments(self) -> None:
        example = worked_example()
        stored = example.record
        assert stored is not None
        first, second = stored["cases"]
        other = next(identity(row) for row in example.judgments
                     if identity(row) not in (first["judgment_id"], second["judgment_id"]))
        changed = [stored | change for change in (
            {"eligible": 4}, {"eligible": 5.0}, {"cases": [first]}, {"cases": [second, first]},
            {"cases": [first, {**second, "judgment_id": other}]},
            {"cases": [{**first, "draw": True}, second]}, {"plan_digest": digest("other")},
            {"audit_id": "audit-2"}, {"kind": "audit_plan"}, {"schema_version": True})]
        for value in [*changed, *(value for _, value in self.broken(stored) if value is not None)]:
            example.record = value
            self.refused(repr(value)[:60], example.result)
            self.refused(f"packet {value!r}"[:60],
                         lambda: call("packet", example.plan, example.judgments, value, 1, AUDITOR))

    def test_deeply_nested_draw_is_refused(self) -> None:
        example = worked_example()
        assert example.record is not None
        nested: list[Any] = []
        for _ in range(100_000):
            nested = [nested]
        example.record = {**example.record, "cases": nested}
        self.refused("nested", example.result)

    def test_amount_above_the_length_limit_is_refused(self) -> None:
        longest = "9" * 512
        for basis in ("billed", "list_price"):
            for value, is_valid in ((longest, True), (longest + "9", False)):
                example = Audit((1,))
                example.pay(1, costs=[{"basis": basis, "unit": "EUR", "value": value,
                                       "reason": None}])
                if is_valid:
                    call("validate_report", example.report())
                else:
                    self.refused(basis, example.result)
        for value in (longest, "0." + "1" * 510):
            call("validate_plan", make_plan(budget={"amount": value, "basis": "billed",
                                                    "unit": "EUR"}))
            self.refused("budget", lambda: call("validate_plan", make_plan(
                budget={"amount": value + "1", "basis": "billed", "unit": "EUR"})))

    def test_draw_of_other_judgments_is_refused(self) -> None:
        example = worked_example()
        example.judgments = [row for row in example.judgments if row != example.original(1)]
        self.refused("removed judgment", example.result)

    def test_answers_without_a_draw_are_refused(self) -> None:
        for name in ("reassessments", "expenses"):
            example = worked_example()
            example.record = None
            setattr(example, name, [])
            self.refused(name, example.result)


# Blinded packet

class PacketTests(AuditCase):
    def test_packet_has_only_the_case_and_the_facts(self) -> None:
        example = Audit()
        for case in example.cases:
            self.assertEqual(example.packet(case), {"status": "done", "reasons": [], "packet": {
                "schema_version": 1, "kind": "audit_packet", "audit_id": "audit-1", "case": case,
                "facts_digest": example.original(case)["facts_digest"]}})

    def test_packet_is_the_same_for_every_earlier_judgment(self) -> None:
        facts = digest("the same facts")
        packets = []
        for changes in ({}, {"reason": "other_reason"}, {"reviewer": person("other")},
                        {"revision": 4}, {"input_revision": 3}, {"recorded_at": START},
                        {"depth": 2, "finding_id": "finding-1", "reason": "inside_noise"},
                        {"event_id": "event-9"}):
            row = make_judgment(1, **{"facts_digest": facts, **changes})
            record = call("draw", make_plan(), [row], LATER)["draw"]
            packets.append(call("packet", make_plan(), [row], record, 1, AUDITOR)["packet"])
        self.assertEqual(packets, [packets[0]] * len(packets))

    def test_packet_does_not_name_the_judgment(self) -> None:
        # The identifier can be guessed from the event, and `event` alone means depth 1.
        example = Audit()
        for case in example.cases:
            text, row = json.dumps(example.packet(case)), example.original(case)
            for value in (identity(row), row["event_id"], row["finding_id"], row["reason"],
                          *row["reviewer"].values()):
                self.assertNotIn(json.dumps(value), text)

    def test_reviewer_of_the_original_judgment_gets_no_packet(self) -> None:
        example = Audit()
        original = example.original(1)["reviewer"]
        withheld = {"status": "withheld", "reasons": ["reviewer_not_independent"], "packet": None}
        self.assertEqual(example.packet(1, original), withheld)
        for field in ("worker_id", "session_digest"):
            with self.subTest(field):
                self.assertEqual(example.packet(1, {**AUDITOR, field: original[field]}), withheld)
        self.assertEqual(example.packet(2, original)["status"], "done")

    def test_reviewer_of_an_earlier_revision_gets_no_packet(self) -> None:
        first = make_judgment(1, 2)
        for changes in ({"revision": 2}, {"input_revision": 2}):
            rows = [first, {**first, **changes, "reviewer": person("second")}]
            record = call("draw", make_plan(), rows, LATER)["draw"]
            for reviewer, status in ((first["reviewer"], "withheld"),
                                     (person("second"), "withheld"), (AUDITOR, "done")):
                with self.subTest(str(changes), reviewer=reviewer["worker_id"]):
                    self.assertEqual(call("packet", make_plan(), rows, record, 1,
                                          reviewer)["status"], status)

    def test_reviewer_of_a_judgment_outside_the_interval_gets_no_packet(self) -> None:
        inside = make_judgment(1, 2, revision=2)
        for changes in ({"revision": 1, "recorded_at": FROZEN},
                        {"revision": 3, "recorded_at": END}):
            rows = [inside, {**inside, **changes, "reviewer": AUDITOR}]
            record = call("draw", make_plan(), rows, LATER)["draw"]
            with self.subTest(str(changes)):
                self.assertEqual(call("packet", make_plan(), rows, record, 1, AUDITOR)["reasons"],
                                 ["reviewer_not_independent"])

    def test_invalid_reviewer_or_missing_draw_is_refused(self) -> None:
        example = Audit()
        for label, value in self.broken(AUDITOR):
            self.refused(label, lambda: example.packet(1, value))
        example.record = None
        self.refused("no draw", lambda: example.packet(1))


# Report

class ReportTests(AuditCase):
    def test_two_of_five_with_one_missed_critical_signal(self) -> None:
        example = worked_example()
        assert example.record is not None
        depths = [example.original(case)["depth"] for case in example.cases]
        amounts = {depth: sum((Fraction(value) for value, found in zip(("3", "1.5"), depths,
                                                                      strict=True)
                               if found == depth), Fraction(0)) for depth in (1, 2)}
        texts = {Fraction(3): "3", Fraction(3, 2): "1.5", Fraction(9, 2): "4.5"}
        rows = [{"depth": depth, "basis": "billed", "unit": "EUR",
                 "value": texts.get(amounts[depth]),
                 "reason": None if amounts[depth] else "no_cases"} for depth in (1, 2)]
        self.assertEqual(example.result(), {
            "report": {"schema_version": 1, "kind": "audit_report", "audit_id": "audit-1",
                       "plan_digest": content_digest(example.plan),
                       "draw_digest": content_digest(example.record), "eligible": 5, "audited": 2,
                       "missed": 1, "missed_critical": 1, "unresolved": 0,
                       "miss_rate": known("1/2"), "cost_by_depth": rows,
                       "expense_ids": ["cost-1", "cost-2"]},
            "escalations": [{"case": 1, "confirmed": True,
                             "judgment_id": example.record["cases"][0]["judgment_id"]}]})

    def test_replay_gives_the_same_cases_and_adds_no_expense(self) -> None:
        example = worked_example()
        first = example.result()
        self.assertEqual(call("draw", example.plan, example.judgments[::-1], LATER)["draw"],
                         example.record)
        example.reassessments += copy.deepcopy(example.reassessments)
        example.expenses += copy.deepcopy(example.expenses)
        example.judgments += copy.deepcopy(example.judgments)
        self.assertEqual(example.result(), first)

    def test_complete_audit_gives_a_reduced_rate_and_the_cost_of_each_depth(self) -> None:
        example = Audit((1, 1, 2, 2), sample_size=4)
        prices = {1: "0.1", 2: "0.25"}
        for case in example.cases:
            depth = example.original(case)["depth"]
            example.answer(case, 3 if depth == 2 else 1)
            example.pay(case, prices[depth])
        report = example.report()
        self.assertEqual(report["miss_rate"], known("1/2"))
        self.assertEqual((report["audited"], report["missed"], report["missed_critical"]),
                         (4, 2, 0))
        self.assertEqual(costs(report), {1: ("0.2", None), 2: ("0.5", None)})
        self.assertEqual(example.result()["escalations"], [])

    def test_rate_is_exact_at_both_ends_and_for_one_case(self) -> None:
        for size, missed, rate in ((3, 0, "0/1"), (3, 1, "1/3"), (3, 3, "1/1"), (1, 0, "0/1"),
                                   (1, 1, "1/1")):
            example = Audit([1] * size, sample_size=3)
            for case in example.cases:
                example.answer(case, 2 if case <= missed else 1)
            with self.subTest(size=size, missed=missed):
                self.assertEqual(example.report()["miss_rate"], known(rate))

    def test_every_pair_of_depths_is_a_miss_only_when_the_new_one_is_higher(self) -> None:
        for original in (1, 2):
            for depth in range(1, 6):
                example = Audit((original,))
                example.answer(1, depth)
                report = example.report()
                with self.subTest(original=original, depth=depth):
                    self.assertEqual((report["audited"], report["missed"],
                                      report["missed_critical"]),
                                     (1, int(depth > original), int(depth == 5)))
                    self.assertEqual(len(example.result()["escalations"]), int(depth == 5))

    def test_unanswered_case_is_never_an_agreement(self) -> None:
        def unknown_depth(row: Json) -> None:
            row["depth"] = unknown("evidence_unavailable")

        def original_reviewer(row: Json) -> None:
            row["reviewer"] = example.original(2)["reviewer"]

        changes: dict[str, Callable[[Json], Any]] = {
            "missing": lambda row: example.reassessments.remove(row),
            "not confirmed": lambda row: row.update(confirmation_digest=None),
            "unknown depth": unknown_depth,
            "same reviewer": original_reviewer,
            "same session": lambda row: row["reviewer"].update(
                session_digest=example.original(2)["reviewer"]["session_digest"]),
            "other packet": lambda row: row.update(packet_digest=digest("other"))}
        for label, change in changes.items():
            example = Audit()
            example.answer(1)
            change(example.answer(2))
            report = example.report()
            with self.subTest(label):
                self.assertEqual((report["audited"], report["unresolved"], report["missed"]),
                                 (1, 1, 0))
                self.assertEqual(report["miss_rate"], unknown("audit_incomplete"))

    def test_different_confirmed_answers_leave_the_case_unresolved(self) -> None:
        example = worked_example()
        example.answer(1, 1, reviewer=person("second-auditor"))
        for _ in range(2):
            result = example.result()
            self.assertEqual(result["report"]["miss_rate"], unknown("audit_incomplete"))
            self.assertEqual((result["report"]["audited"], result["report"]["missed"]), (1, 0))
            self.assertEqual([row["confirmed"] for row in result["escalations"]], [False])
            example.reassessments.reverse()

    def test_confirmed_answer_settles_a_case_after_an_open_one(self) -> None:
        example = Audit()
        example.answer(1)
        example.answer(2, depth=None, confirmation_digest=None)
        example.answer(2)
        example.answer(2, reviewer=person("second-auditor"))
        for _ in range(2):
            self.assertEqual(example.report()["miss_rate"], known("0/1"))
            example.reassessments.reverse()

    def test_answer_that_is_deeper_than_the_confirmed_one_keeps_the_case_open(self) -> None:
        doubts: dict[str, Json] = {
            "not confirmed": {"confirmation_digest": None},
            "other packet": {"packet_digest": digest("other")},
            "original reviewer": {"reviewer": make_judgment(1)["reviewer"]}}
        for label, changes in doubts.items():
            for settled in (1, 3):
                for depth in range(1, 6):
                    example = Audit((1,))
                    example.answer(1, settled)
                    example.answer(1, depth, **changes)
                    is_open = depth > settled
                    for _ in range(2):
                        result = example.result()
                        report = result["report"]
                        with self.subTest(label, settled=settled, depth=depth):
                            self.assertEqual((report["audited"], report["unresolved"]),
                                             (int(not is_open), int(is_open)))
                            self.assertEqual(
                                report["miss_rate"], unknown("audit_incomplete") if is_open
                                else known("1/1" if settled == 3 else "0/1"))
                            self.assertEqual([row["confirmed"] for row in result["escalations"]],
                                             [False] if depth == 5 else [])
                            call("validate_report", report)
                        example.reassessments.reverse()

    def test_deeper_doubt_ends_when_it_is_withdrawn_or_confirmed(self) -> None:
        example = Audit((1,))
        example.answer(1, 1)
        doubt = example.answer(1, 5, confirmation_digest=None)
        self.assertEqual(example.report()["miss_rate"], unknown("audit_incomplete"))
        withdrawn = [row for row in example.reassessments if row is not doubt]
        example.reassessments = withdrawn
        self.assertEqual(example.report()["miss_rate"], known("0/1"))
        confirmed = {**doubt, "confirmation_digest": digest("confirmed")}
        example.reassessments = [*withdrawn, doubt, confirmed]
        result = example.result()
        self.assertEqual(result["report"]["miss_rate"], unknown("audit_incomplete"))
        self.assertEqual([row["confirmed"] for row in result["escalations"]], [False])
        example.reassessments = [doubt, confirmed]
        result = example.result()
        self.assertEqual(result["report"]["miss_rate"], known("1/1"))
        self.assertEqual([row["confirmed"] for row in result["escalations"]], [True])

    def test_answer_without_a_known_depth_adds_no_doubt(self) -> None:
        example = Audit((1,))
        example.answer(1)
        example.answer(1, depth=None, confirmation_digest=None)["depth"] = unknown("no_evidence")
        self.assertEqual(example.report()["miss_rate"], known("0/1"))

    def test_auditor_who_later_judges_the_finding_no_longer_counts(self) -> None:
        example = Audit((1,))
        example.answer(1)
        self.assertEqual(example.report()["miss_rate"], known("0/1"))
        example.judgments.append(make_judgment(1, revision=2, reviewer=AUDITOR, recorded_at=LATER))
        self.assertEqual(example.report()["miss_rate"], unknown("audit_incomplete"))

    def test_critical_indication_is_escalated_while_the_audit_is_incomplete(self) -> None:
        for label, changes, confirmed in (
                ("confirmed", {}, True), ("not confirmed", {"confirmation_digest": None}, False),
                ("other packet", {"packet_digest": digest("other")}, False)):
            example = Audit()
            assert example.record is not None
            example.answer(2, 5, **changes)
            result = example.result()
            with self.subTest(label):
                self.assertEqual(result["escalations"], [
                    {"case": 2, "confirmed": confirmed,
                     "judgment_id": example.record["cases"][1]["judgment_id"]}])
                self.assertIsNone(result["report"]["miss_rate"]["value"])
                self.assertEqual(result["report"]["missed_critical"], int(confirmed))

    def test_audit_without_a_draw_or_without_an_answer_is_missing(self) -> None:
        example = Audit()
        report = example.report()
        self.assertEqual(report["miss_rate"], unknown("audit_missing"))
        self.assertEqual((report["audited"], report["unresolved"]), (0, 2))
        example.record = None
        report = example.report()
        self.assertEqual(report["miss_rate"], unknown("audit_missing"))
        self.assertEqual((report["eligible"], report["audited"], report["unresolved"],
                          report["draw_digest"]), (5, 0, 0, None))

    def test_only_unusable_answers_are_an_incomplete_audit(self) -> None:
        example = Audit()
        example.answer(1, confirmation_digest=None)
        self.assertEqual(example.report()["miss_rate"], unknown("audit_incomplete"))

    def test_plan_that_was_frozen_after_the_first_judgment_gives_no_rate(self) -> None:
        plan = make_plan(frozen_at="2031-01-01T11:00:00Z")
        judgments = [make_judgment(number) for number in range(1, 4)]
        result = call("audit_report", plan, judgments, None, [], [])
        self.assertEqual(result["report"]["miss_rate"], unknown("plan_too_late"))
        self.assertEqual((result["report"]["eligible"], result["report"]["audited"]), (3, 0))
        timely = Audit((1, 1, 1))
        forged = {**(timely.record or {}), "plan_digest": content_digest(plan)}
        self.refused("draw for a late plan",
                     lambda: call("audit_report", plan, judgments, forged, [], []))

    def test_population_without_an_eligible_judgment_gives_no_rate(self) -> None:
        for depths in ((), (3, 4, 5)):
            report = Audit(depths).report()
            with self.subTest(depths=depths):
                self.assertEqual(report["miss_rate"], unknown("no_eligible"))
                self.assertEqual((report["eligible"], report["audited"], report["unresolved"]),
                                 (0, 0, 0))


class UncountedTests(AuditCase):
    """The caller can name answers of workers who may not audit."""

    def result(self, example: Audit, *uncounted: Json) -> Json:
        return call("audit_report", example.plan, example.judgments, example.record,
                    example.reassessments, example.expenses,
                    uncounted=[content_digest(row) for row in uncounted])

    def test_uncounted_answer_leaves_its_case_open_and_stays_visible(self) -> None:
        example = worked_example()
        self.assertEqual(self.result(example), example.result())
        found = self.result(example, example.reassessments[0])
        report = found["report"]
        call("validate_report", report)
        self.assertEqual((report["audited"], report["missed"], report["unresolved"]), (1, 0, 1))
        self.assertEqual(report["miss_rate"], unknown("audit_incomplete"))
        self.assertEqual([row["confirmed"] for row in found["escalations"]], [False])
        self.assertEqual(report["expense_ids"], ["cost-1", "cost-2"])

    def test_equal_judgment_of_another_auditor_still_counts(self) -> None:
        example = worked_example()
        first = example.reassessments[0]
        example.answer(1, 5, reviewer=person("auditor-2"))
        found = self.result(example, first)
        self.assertEqual((found["report"]["audited"], found["report"]["missed"]), (2, 1))
        self.assertEqual([row["confirmed"] for row in found["escalations"]], [True])

    def test_malformed_names_of_uncounted_answers_are_refused(self) -> None:
        example = worked_example()
        for value in (None, 7, MARKER, {MARKER: 1}, [None], [MARKER], [[MARKER]]):
            self.refused(repr(value), lambda value=value: call(
                "audit_report", example.plan, example.judgments, example.record,
                example.reassessments, example.expenses, uncounted=value))


class CostTests(AuditCase):
    def rate(self, first: str | None, second: str | None, answered: int = 2,
             limit: str = "10") -> Json:
        example = Audit((1, 1), budget={"amount": limit, "basis": "billed", "unit": "EUR"})
        for case in range(1, answered + 1):
            example.answer(case)
        example.pay(1, first)
        example.pay(2, second)
        return example.report()["miss_rate"]

    def test_budget_is_exhausted_above_the_limit_or_at_it_with_open_cases(self) -> None:
        exhausted = unknown("audit_budget_exhausted")
        self.assertEqual(self.rate("4", "6"), known("0/1"))
        self.assertEqual(self.rate("4", "6.000000000000000000001"), exhausted)
        self.assertEqual(self.rate("4", "6", answered=1), exhausted)
        self.assertEqual(self.rate("4", "6", answered=0), exhausted)
        self.assertEqual(self.rate("4", "5.9", answered=1), unknown("audit_incomplete"))
        self.assertEqual(self.rate("0.1", "0.2", limit="0.3"), known("0/1"))
        self.assertEqual(self.rate("11", None), exhausted)

    def test_critical_signal_is_escalated_with_an_exhausted_budget(self) -> None:
        example = worked_example()
        example.pay(1, "50", expense_id="cost-extra")
        result = example.result()
        self.assertEqual(result["report"]["miss_rate"], unknown("audit_budget_exhausted"))
        self.assertEqual((len(result["escalations"]), result["report"]["missed_critical"]), (1, 1))

    def test_unknown_cost_is_null_with_a_reason_and_keeps_the_rate(self) -> None:
        other = [{"basis": "list_price", "unit": "EUR", "value": "1", "reason": None}]
        currency = [{"basis": "billed", "unit": "USD", "value": "1", "reason": None}]
        for label, change, reason in (
                ("no amount", {"value": None}, "expense_unknown"),
                ("no cost row", {"costs": []}, "expense_unknown"),
                ("other basis", {"costs": other}, "expense_unknown"),
                ("other unit", {"costs": currency}, "expense_unknown"),
                ("no expense", None, "expense_missing")):
            example = Audit((1, 1, 2), sample_size=3)
            for case in example.cases:
                example.answer(case)
                is_changed = case == min(number for number in example.cases
                                         if example.original(number)["depth"] == 1)
                if not is_changed:
                    example.pay(case, "2")
                elif change is not None:
                    example.pay(case, **change)
            report = example.report()
            with self.subTest(label):
                self.assertEqual(costs(report), {1: (None, reason), 2: ("2", None)})
                self.assertEqual(report["miss_rate"], known("0/1"))

    def test_depth_without_a_drawn_case_has_no_cost(self) -> None:
        example = Audit((2,))
        example.answer(1)
        example.pay(1, "0")
        self.assertEqual(costs(example.report()), {1: (None, "no_cases"), 2: ("0", None)})

    def test_several_expenses_of_one_case_are_added_once_each(self) -> None:
        example = Audit((1,))
        example.answer(1)
        for name, value in (("b", "1"), ("a", "2.5"), ("b", "1")):
            example.pay(1, value, expense_id=name)
        report = example.report()
        self.assertEqual(costs(report)[1], ("3.5", None))
        self.assertEqual(report["expense_ids"], ["a", "b"])

    def test_different_copies_of_one_expense_withhold_the_cost(self) -> None:
        for limit, rate in (("5", known("0/1")), ("4", unknown("audit_budget_exhausted"))):
            example = Audit((1, 2), budget={"amount": limit, "basis": "billed", "unit": "EUR"})
            for case in example.cases:
                example.answer(case)
            example.pay(1, "1", expense_id="shared")
            example.pay(2, "5", expense_id="shared")
            for _ in range(2):
                report = example.report()
                with self.subTest(limit=limit):
                    self.assertEqual(costs(report), {1: (None, "expense_conflict"),
                                                     2: (None, "expense_conflict")})
                    self.assertEqual(report["miss_rate"], rate)
                    self.assertEqual(report["expense_ids"], ["shared"])
                example.expenses.reverse()


    def test_different_copies_within_one_case_are_a_conflict_too(self) -> None:
        example = Audit((1,))
        example.answer(1)
        example.pay(1, "1", expense_id="same")
        example.pay(1, "2", expense_id="same")
        self.assertEqual(costs(example.report())[1], (None, "expense_conflict"))


class IndependenceTests(AuditCase):
    def test_order_of_the_input_changes_nothing(self) -> None:
        example = worked_example()
        example.pay(1, None, expense_id="cost-0")
        example.answer(2, 5, confirmation_digest=None)
        first = example.result()
        source = random.Random(3)
        for _ in range(10):
            for rows in (example.judgments, example.reassessments, example.expenses):
                source.shuffle(rows)
                rows[:] = [dict(source.sample(list(row.items()), len(row))) for row in rows]
            self.assertEqual(json.dumps(example.result()), json.dumps(first))

    def test_no_function_changes_its_input_or_shares_a_part_with_it(self) -> None:
        example = worked_example()
        inputs = (example.plan, example.judgments, example.record, example.reassessments,
                  example.expenses)
        before = copy.deepcopy(inputs)
        packet, result = example.packet(1), example.result()
        drawn = call("draw", example.plan, example.judgments, LATER)
        self.assertEqual(inputs, before)
        saved = copy.deepcopy((packet, result, drawn))
        for value in inputs:
            assert value is not None
            for row in [value] if isinstance(value, dict) else value:
                for part in [row, *row.values()]:
                    if isinstance(part, (dict, list)):
                        part.clear()
        self.assertEqual((packet, result, drawn), saved)


class FinishedReportTests(AuditCase):
    def reports(self) -> Iterator[tuple[str, Json]]:
        yield "worked example", worked_example().report()
        yield "nothing answered", Audit().report()
        partial = Audit()
        partial.answer(1)
        yield "incomplete", partial.report()
        unusable = Audit()
        unusable.answer(1, confirmation_digest=None)
        yield "unusable", unusable.report()
        yield "nothing eligible", Audit(()).report()
        undrawn = Audit()
        undrawn.record = None
        yield "no draw", undrawn.report()
        yield "late", call("audit_report", make_plan(frozen_at=INSIDE), [make_judgment(1)],
                           None, [], [])["report"]
        costly = worked_example()
        costly.pay(1, "50", expense_id="cost-extra")
        yield "exhausted", costly.report()

    def test_every_report_passes_its_own_check(self) -> None:
        for label, report in self.reports():
            with self.subTest(label):
                call("validate_report", report)
                call("validate_report", json.loads(json.dumps(report)))

    def test_invalid_report_is_refused(self) -> None:
        for label, value in self.broken(worked_example().report()):
            self.refused(label, lambda: call("validate_report", value))

    def test_report_that_contradicts_itself_is_refused(self) -> None:
        reports = dict(self.reports())
        rows = reports["worked example"]["cost_by_depth"]
        for label, changes in (
                ("worked example", {"miss_rate": known("0/1")}),
                ("worked example", {"miss_rate": known("2/4")}),
                ("worked example", {"miss_rate": known("0.5")}),
                ("worked example", {"miss_rate": known(MARKER)}),
                ("worked example", {"miss_rate": unknown("audit_incomplete")}),
                ("worked example", {"miss_rate": unknown("audit_missing")}),
                ("worked example", {"miss_rate": unknown("no_eligible")}),
                ("worked example", {"miss_rate": unknown("plan_too_late")}),
                ("worked example", {"miss_rate": unknown("other")}),
                ("worked example", {"miss_rate": {"value": "1/2", "reason": "audit_missing"}}),
                ("worked example", {"unresolved": 1}),
                ("worked example", {"missed": 3}),
                ("worked example", {"missed_critical": 2}),
                ("worked example", {"eligible": 1}),
                ("worked example", {"expense_ids": ["cost-2", "cost-1"]}),
                ("worked example", {"expense_ids": ["cost-1", "cost-1"]}),
                ("worked example", {"cost_by_depth": rows[::-1]}),
                ("worked example", {"cost_by_depth": rows[:1]}),
                ("worked example", {"cost_by_depth": [rows[0], {**rows[1], "unit": "USD"}]}),
                ("worked example", {"cost_by_depth": [rows[0], {**rows[1], "value": None,
                                                                "reason": None}]}),
                ("nothing answered", {"miss_rate": known("0/1")}),
                ("nothing answered", {"unresolved": 0}),
                ("incomplete", {"miss_rate": known("0/1")}),
                ("incomplete", {"miss_rate": unknown("audit_missing")}),
                ("nothing eligible", {"miss_rate": known("0/1")}),
                ("nothing eligible", {"miss_rate": unknown("audit_missing")}),
                ("no draw", {"audited": 1}),
                ("no draw", {"unresolved": 1}),
                ("no draw", {"expense_ids": ["cost-1"]}),
                ("no draw", {"miss_rate": unknown("audit_incomplete")}),
                ("no draw", {"miss_rate": unknown("audit_budget_exhausted")}),
                ("nothing eligible", {"miss_rate": unknown("audit_budget_exhausted")}),
                ("late", {"draw_digest": digest("draw")})):
            self.refused(f"{label}: {changes}", lambda: call(
                "validate_report", {**reports[label], **changes}))

    def test_report_without_a_rate_still_agrees_with_its_own_counts(self) -> None:
        reports = dict(self.reports())
        rows = reports["nothing answered"]["cost_by_depth"]
        no_cases = [{**row, "value": None, "reason": "no_cases"} for row in rows]
        for label, changes in (
                ("incomplete", {"missed": 2}),
                ("incomplete", {"missed_critical": 1}),
                ("nothing answered", {"cost_by_depth": no_cases}),
                ("no draw", {"cost_by_depth": [{**row, "reason": "expense_missing"}
                                               for row in no_cases]}),
                ("nothing answered", {"cost_by_depth": [{**row, "reason": "expense_conflict"}
                                                        for row in no_cases]}),
                ("nothing answered", {"cost_by_depth": [{**row, "reason": "expense_unknown"}
                                                        for row in no_cases]})):
            self.refused(f"{label}: {changes}", lambda: call(
                "validate_report", {**reports[label], **changes}))

    def test_forged_cost_or_exhausted_budget_is_refused(self) -> None:
        example = Audit((1,))
        example.answer(1)
        example.pay(1)
        report = example.report()
        first, second = report["cost_by_depth"]
        missing = {**first, "value": None, "reason": "expense_missing"}
        for label, changes in (
                ("cost at two depths", {"cost_by_depth": [first, {**second, "value": "1",
                                                                  "reason": None}]}),
                ("unknown cost at the other depth", {"cost_by_depth": [
                    first, {**second, "reason": "expense_missing"}]}),
                ("exhausted without an expense", {
                    "expense_ids": [], "cost_by_depth": [missing, second],
                    "miss_rate": unknown("audit_budget_exhausted")}),
                ("boolean depth", {"cost_by_depth": [{**first, "depth": True}, second]}),
                ("depth as float", {"cost_by_depth": [{**first, "depth": 1.0}, second]})):
            self.refused(label, lambda: call("validate_report", {**report, **changes}))
        empty = Audit(())
        empty.record = None
        self.refused("nothing eligible without a draw", lambda: call(
            "validate_report", {**empty.report(), "miss_rate": unknown("no_eligible")}))

    def test_budget_of_zero_is_exhausted_by_an_open_case_without_an_expense(self) -> None:
        example = Audit((1,), budget={"amount": "0", "basis": "billed", "unit": "EUR"})
        report = example.report()
        self.assertEqual((report["miss_rate"], report["expense_ids"]),
                         (unknown("audit_budget_exhausted"), []))
        call("validate_report", report)

    def test_sum_with_very_many_digits_is_exact_and_passes_the_check(self) -> None:
        example = Audit((1, 1))
        example.pay(1, "9" * 512)
        example.pay(2, "0." + "0" * 509 + "1")
        report = example.report()
        call("validate_report", report)
        self.assertEqual(costs(report)[1], ("9" * 512 + "." + "0" * 509 + "1", None))


if __name__ == "__main__":
    unittest.main()
