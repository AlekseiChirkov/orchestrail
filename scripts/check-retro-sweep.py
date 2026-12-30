#!/usr/bin/env python3
"""Offline checks for the sweep that turns assignment signals into provisional triage."""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import hashlib
import inspect
import itertools
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import delivery_closure
from finalization_archive import identity, journal_path
from finalization_knowledge import index_observations
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
HEARTBEAT = datetime(2026, 1, 2, tzinfo=timezone.utc)
DEADLINE = 60
FIELDS = {"reviews", "cursors", "gaps", "conflicts", "links"}
NEGATIVE = {"failed", "cancelled", "quota_stopped", "owner_interrupted", "rejected", "stopped", "blocked"}


def at(seconds: float) -> str:
    """Return the UTC time so many seconds after the last heartbeat."""
    return (HEARTBEAT + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def digest(record: Json) -> str:
    return sha(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def assignment(result_id: str = "result-1", **changes: Any) -> Json:
    return outcomes.validate_assignment({
        "schema_version": 1, "kind": "assignment", "result_id": result_id, "release": "release-1",
        "root_result_id": result_id, "parent_result_id": None, "depth": 0, "assignment_revision": 1,
        "start_status": "started", **changes})


def signal(sequence: int, phase: str = "coding", outcome_code: str = "completed", **changes: Any) -> Json:
    return outcomes.validate_signal({
        "schema_version": 1, "kind": "signal", "result_id": "result-1", "attempt_id": "a-1",
        "writer_epoch": 1, "sequence": sequence, "phase": phase, "outcome_code": outcome_code,
        "resource_ids": [], "expense_ids": [], "observed_at": at(-10), "policy_revision": 1, **changes})


def watermark(last_sequence: int, attempt_id: str = "a-1", writer_epoch: int = 1) -> Json:
    return {"attempt_id": attempt_id, "writer_epoch": writer_epoch, "last_sequence": last_sequence}


def item(result_id: str = "result-1", *, attempts: dict[str, list[str]] | None = None, revision: int = 1,
         **changes: Any) -> Json:
    """Build a roster item whose attempts are given as {attempt ID: expected phases}."""
    listed = {"a-1": ["coding"]} if attempts is None else attempts
    return {"project_id": "project-a", "task_id": "task-a", "heartbeat_at": at(0), "started_at": at(-30),
            "closed": False, "assignment": assignment(result_id, assignment_revision=revision),
            "attempts": [{"attempt_id": name, "expected_phases": phases} for name, phases in listed.items()],
            **changes}


def closure(finish: str = "finish-1", *, project_id: str = "project-a", task_id: str = "task-a",
            **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "closure_proof", "project_id": project_id, "task_id": task_id,
            "mode": "standalone", "spec_path": ".ai/specs/example.md", "task_path": ".ai/tasks/todo/example",
            "finish": {"closure_id": sha(f"{finish} closure"), "created_at": at(100), "revision": sha(finish),
                       "source_digest": sha(f"{finish} response")},
            "facts": [{"kind": "closure", "digest": sha(f"{finish} closure")}],
            "delivery": {"status": "not_managed", "reason": None},
            "parent_run": {"status": None, "reason": "not_managed"}, "corrections": [],
            "evidence": [{"role": "response", "digest": sha(f"{finish} response"), "path": "/retained/response"}],
            **changes}


def cursor(last_sequence: int, *, project_id: str = "project-a", result_id: str = "result-1",
           attempt: str = "a-1", writer_epoch: int = 1) -> Json:
    return {"project_id": project_id, "result_id": result_id, "attempt": attempt,
            "writer_epoch": writer_epoch, "last_sequence": last_sequence}


def key(attempt: str, revision: list[Any], kind: str, *, project_id: str = "project-a",
        result_id: str = "result-1") -> Json:
    return {"project_id": project_id, "result_id": result_id, "attempt": attempt, "revision": revision,
            "kind": kind}


def triage(record: Json, *, project_id: str = "project-a") -> Json:
    """Return the review that a queued signal must give."""
    return {"key": key(record["attempt_id"], [record["writer_epoch"], record["sequence"]],
                       f"{record['phase']}:{record['outcome_code']}", project_id=project_id,
                       result_id=record["result_id"]),
            "state": "provisional", "signal_digest": digest(record), "observed_at": record["observed_at"]}


def interruption(now: str, attempt: str = "a-1", revision: int = 1, **scope: str) -> Json:
    """Return the review that an expired assignment must give."""
    return {"key": key(attempt, ["timeout", revision], "expired", **scope), "state": "interrupted-unconfirmed",
            "signal_digest": None, "observed_at": now}


def sequence_gap(first: int, last: int, attempt: str = "a-1", writer_epoch: int = 1) -> Json:
    return {"kind": "sequence_missing", "project_id": "project-a", "result_id": "result-1", "attempt": attempt,
            "writer_epoch": writer_epoch, "first_sequence": first, "last_sequence": last}


def epoch_gap(first: int, last: int, attempt: str = "a-1") -> Json:
    return {"kind": "epoch_missing", "project_id": "project-a", "result_id": "result-1", "attempt": attempt,
            "first_epoch": first, "last_epoch": last}


def phase_gap(phase: str, attempt: str = "a-1") -> Json:
    return {"kind": "phase_missing", "project_id": "project-a", "result_id": "result-1", "attempt": attempt,
            "phase": phase}


def link(finish: str = "finish-1", result_id: str = "result-1", *, project_id: str = "project-a",
         task_id: str = "task-a") -> Json:
    return {"project_id": project_id, "result_id": result_id, "task_id": task_id, "finish_revision": sha(finish)}


def conflict(sequence: int, *records: Json) -> Json:
    return {"project_id": "project-a", "result_id": "result-1", "attempt": "a-1", "revision": [1, sequence],
            "signal_digests": sorted({digest(record) for record in records})}


class SweepCase(unittest.TestCase):
    def sweep(self, roster: Any = None, signals: Any = (), *, now: Any = at(30), **inputs: Any) -> Json:
        """Sweep one assignment that is still alive unless the test says otherwise."""
        if not hasattr(delivery_closure, "sweep_assignments"):
            self.fail("scripts/delivery_closure.py does not define sweep_assignments")
        values = {"watermarks": [], "closures": [], "cursors": [], "reviewed": [], "deadline_seconds": DEADLINE,
                  **inputs}
        result = delivery_closure.sweep_assignments(
            [item()] if roster is None else roster, list(signals) if isinstance(signals, tuple) else signals,
            values["watermarks"], values["closures"], values["cursors"], values["reviewed"], now,
            values["deadline_seconds"])
        self.assertEqual(set(result), FIELDS)
        self.assertEqual(json.loads(json.dumps(result)), result)
        return result


class Observer:
    """Keep reviews and cursors between sweeps as the caller does, both in one step."""

    def __init__(self, case: SweepCase, roster: list[Json], signals: list[Json], **inputs: Any) -> None:
        self.case, self.roster, self.signals, self.inputs = case, roster, signals, inputs
        self.reviewed: list[Json] = []
        self.cursors: list[Json] = []

    def sweep(self, now: str) -> Json:
        result = self.case.sweep(self.roster, self.signals, now=now, cursors=self.cursors,
                                 reviewed=self.reviewed, **self.inputs)
        self.reviewed = [*self.reviewed, *result["reviews"]]
        self.cursors = result["cursors"]
        return result


class InterruptionTests(SweepCase):
    def test_lost_session_swept_twice_gives_one_interruption_and_no_finish(self) -> None:
        observer = Observer(self, [item(attempts={"a-1": ["coding", "planning"]})], [signal(1, "planning")])
        first, second = observer.sweep(at(61)), observer.sweep(at(600))
        self.assertEqual(first["reviews"], [interruption(at(61))])
        self.assertEqual(second["reviews"], [])
        self.assertEqual((first["links"], second["links"]), ([], []))
        self.assertEqual((first["cursors"], second["cursors"]), ([cursor(1)], [cursor(1)]))

    def test_first_sequence_of_a_new_epoch_is_distinct_and_its_replay_is_not(self) -> None:
        observer = Observer(self, [item()], [signal(1, "coding", "started")])
        observer.sweep(at(61))
        restarted = signal(1, "coding", "started", writer_epoch=2, observed_at=at(100))
        observer.signals.append(restarted)
        self.assertEqual(observer.sweep(at(120))["reviews"], [triage(restarted)])
        replayed = observer.sweep(at(180))
        self.assertEqual((replayed["reviews"], replayed["links"]), ([], []))
        self.assertEqual(replayed["cursors"], [cursor(1), cursor(1, writer_epoch=2)])

    def test_later_closure_gives_one_link_and_leaves_the_expenses_alone(self) -> None:
        blocked = signal(1, "coding", "blocked", expense_ids=["x-1", "x-2"])
        observer = Observer(self, [item()], [blocked], closures=[])
        self.assertEqual(len(observer.sweep(at(61))["reviews"]), 2)
        observer.inputs["closures"].append(closure())
        before = copy.deepcopy((observer.signals, observer.inputs))
        finished, replayed = observer.sweep(at(200)), observer.sweep(at(300))
        self.assertEqual((finished["links"], replayed["links"]), ([link()], [link()]))
        self.assertEqual((finished["reviews"], replayed["reviews"]), ([], []))
        self.assertEqual((observer.signals, observer.inputs), before)
        self.assertNotIn("x-1", json.dumps([finished, replayed, observer.reviewed]))

    def test_lost_final_signal_stays_a_gap_after_the_finish_is_recovered(self) -> None:
        observer = Observer(self, [item()], [signal(1, "coding", "started")], watermarks=[watermark(2)],
                            closures=[])
        unproven = [observer.sweep(at(61)), observer.sweep(at(90))]
        observer.inputs["closures"].append(closure())
        proven = [observer.sweep(at(200)), observer.sweep(at(300))]
        self.assertEqual([result["reviews"] for result in [*unproven, *proven]],
                         [[interruption(at(61))], [], [], []])
        self.assertEqual([result["links"] for result in [*unproven, *proven]], [[], [], [link()], [link()]])
        for result in [*unproven, *proven]:
            self.assertCountEqual(result["gaps"], [sequence_gap(2, 2), phase_gap("coding")])
            self.assertEqual(result["cursors"], [cursor(1)])

    def test_heartbeat_is_alive_up_to_and_including_the_deadline(self) -> None:
        for seconds, expired in ((0, False), (59, False), (60, False), (60.5, True), (61, True)):
            with self.subTest(seconds=seconds):
                self.assertEqual(self.sweep(now=at(seconds))["reviews"],
                                 [interruption(at(seconds))] if expired else [])

    def test_the_later_of_start_and_heartbeat_counts(self) -> None:
        for name, changes, expired in (
                ("no heartbeat", {"heartbeat_at": None, "started_at": at(0)}, True),
                ("no start time", {"heartbeat_at": at(0), "started_at": None}, True),
                ("restarted", {"heartbeat_at": at(-500), "started_at": at(50)}, False)):
            with self.subTest(name):
                self.assertEqual(self.sweep([item(**changes)], now=at(61))["reviews"],
                                 [interruption(at(61))] if expired else [])

    def test_unknown_liveness_is_a_visible_gap_and_no_interruption(self) -> None:
        for name, changes in (("no time", {"heartbeat_at": None, "started_at": None}),
                              ("future time", {"heartbeat_at": at(500)})):
            with self.subTest(name):
                result = self.sweep([item(attempts={}, **changes)], now=at(61))
                self.assertEqual(result["reviews"], [])
                self.assertEqual(result["gaps"], [{"kind": "liveness_unknown", "project_id": "project-a",
                                                   "result_id": "result-1"}])

    def test_closed_assignment_does_not_expire(self) -> None:
        for changes in ({}, {"heartbeat_at": None, "started_at": None}):
            result = self.sweep([item(closed=True, attempts={}, **changes)], now=at(9999))
            self.assertEqual((result["reviews"], result["gaps"], result["links"]), ([], [], []))

    def test_assignment_without_an_attempt_uses_the_reserved_marker(self) -> None:
        observer = Observer(self, [item(attempts={})], [])
        first = observer.sweep(at(61))
        self.assertEqual(first["reviews"], [interruption(at(61), "unstarted")])
        self.assertEqual(first["cursors"], [])
        observer.roster = [item()]
        self.assertEqual(observer.sweep(at(90))["reviews"], [])

    def test_new_assignment_revision_can_expire_again(self) -> None:
        observer = Observer(self, [item()], [])
        observer.sweep(at(61))
        observer.roster = [item(revision=2)]
        self.assertEqual(observer.sweep(at(90))["reviews"], [interruption(at(90), revision=2)])

    def test_two_attempts_give_one_interruption_that_names_the_open_one(self) -> None:
        roster = [item(attempts={"a-1": ["coding"], "a-2": ["coding"]})]
        for ended, open_attempt in (("a-1", "a-2"), ("a-2", "a-1")):
            with self.subTest(open_attempt=open_attempt):
                failed = signal(1, "coding", "failed", attempt_id=ended)
                observer = Observer(self, roster, [failed])
                self.assertCountEqual(observer.sweep(at(61))["reviews"],
                                      [triage(failed), interruption(at(61), open_attempt)])
                observer.signals.append(signal(1, "coding", "failed", attempt_id=open_attempt))
                self.assertEqual([review["key"]["kind"] for review in observer.sweep(at(90))["reviews"]],
                                 ["coding:failed"])

    def test_the_newest_signal_selects_the_open_attempt(self) -> None:
        roster = [item(attempts={"a-1": ["coding"], "a-2": ["coding"]})]

        def started(attempt: str, seconds: int) -> Json:
            return signal(1, "coding", "started", attempt_id=attempt, observed_at=at(seconds))

        resumed = [signal(1, "coding", "failed", attempt_id="a-2", observed_at=at(-5)),
                   signal(2, "coding", "failed"), signal(1, "coding", "started", writer_epoch=2)]
        for name, signals, open_attempt in (
                ("first is newer", [started("a-1", -5), started("a-2", -20)], "a-1"),
                ("second is newer", [started("a-1", -20), started("a-2", -5)], "a-2"),
                ("later epoch resumes", resumed, "a-1")):
            for ordered in (signals, signals[::-1]):
                with self.subTest(name, reverse=ordered is not signals):
                    reviews = self.sweep(roster, ordered, now=at(61))["reviews"]
                    self.assertEqual([row for row in reviews if row["key"]["kind"] == "expired"],
                                     [interruption(at(61), open_attempt)])

    def test_a_heartbeat_at_this_moment_is_known(self) -> None:
        result = self.sweep([item(attempts={}, heartbeat_at=at(30))], now=at(30))
        self.assertEqual((result["reviews"], result["gaps"]), ([], []))

    def test_a_known_closure_does_not_hide_a_new_interruption(self) -> None:
        result = self.sweep([item(revision=2)], now=at(61), closures=[closure()])
        self.assertEqual(result["reviews"], [interruption(at(61), revision=2)])
        self.assertEqual(result["links"], [link()])


class SignalTests(SweepCase):
    def test_every_negative_outcome_is_queued_and_no_other(self) -> None:
        for code in sorted(outcomes.OUTCOME_CODES):
            with self.subTest(outcome=code):
                record = signal(1, "coding", code)
                self.assertEqual(self.sweep(signals=[record])["reviews"],
                                 [triage(record)] if code in NEGATIVE else [])

    def test_equal_repeats_are_queued_once(self) -> None:
        record = signal(1, "coding", "failed")
        self.assertEqual(self.sweep(signals=[record, copy.deepcopy(record)])["reviews"], [triage(record)])
        repeated = self.sweep(signals=[record], reviewed=[triage(record)])
        self.assertEqual((repeated["reviews"], repeated["conflicts"]), ([], []))

    def test_late_signals_are_queued_even_when_positive(self) -> None:
        after_deadline = signal(1, observed_at=at(61))
        delayed = signal(1)
        older_epoch = signal(1)
        cases = {
            "observed after the deadline": (after_deadline, {"roster": [item(closed=True)]}),
            "received after the interruption": (delayed, {"now": at(90), "reviewed": [interruption(at(61))]}),
            "older epoch": (older_epoch, {"cursors": [cursor(4, writer_epoch=2)]})}
        for name, (record, inputs) in cases.items():
            with self.subTest(name):
                result = self.sweep(signals=[record], **inputs)
                self.assertEqual(result["reviews"], [triage(record)])
                self.assertIn(cursor(1), result["cursors"])
                replay = {**inputs, "cursors": result["cursors"]}
                self.assertEqual(self.sweep(signals=[record], **replay)["reviews"], [])

    def test_a_signal_that_waited_behind_a_gap_is_not_queued_as_late_by_a_repeated_sweep(self) -> None:
        waiting = signal(3)
        observer = Observer(self, [item()], [signal(1), waiting])
        self.assertEqual(observer.sweep(at(61))["reviews"], [interruption(at(61))])
        self.assertEqual(observer.sweep(at(90))["reviews"], [])
        filled = signal(2, "coding", "started")
        observer.signals.append(filled)
        self.assertCountEqual(observer.sweep(at(120))["reviews"], [triage(filled), triage(waiting)])
        self.assertEqual(observer.sweep(at(150))["reviews"], [])

    def test_the_highest_stored_epoch_decides_in_every_order(self) -> None:
        record = signal(2, writer_epoch=2)
        stored = [cursor(1), cursor(1, writer_epoch=2), cursor(1, writer_epoch=3)]
        for cursors in itertools.permutations(stored):
            with self.subTest(epochs=[row["writer_epoch"] for row in cursors]):
                self.assertEqual(self.sweep(signals=[record], cursors=list(cursors))["reviews"], [triage(record)])

    def test_a_signal_observed_exactly_at_the_deadline_is_not_late(self) -> None:
        result = self.sweep([item(closed=True)], [signal(1, observed_at=at(60))])
        self.assertEqual(result["reviews"], [])

    def test_a_signal_observed_after_the_deadline_is_queued_behind_a_gap(self) -> None:
        overdue = signal(3, observed_at=at(61))
        result = self.sweep([item(closed=True)], [signal(1), overdue])
        self.assertEqual((result["reviews"], result["cursors"]), ([triage(overdue)], [cursor(1)]))

    def test_signals_after_a_resumed_heartbeat_are_not_late(self) -> None:
        result = self.sweep([item(heartbeat_at=at(100))], [signal(1, observed_at=at(90))], now=at(110),
                            reviewed=[interruption(at(61))])
        self.assertEqual(result["reviews"], [])

    def test_a_cursor_never_hides_a_negative_signal_without_a_review(self) -> None:
        record = signal(1, "coding", "failed")
        result = self.sweep(signals=[record], cursors=[cursor(3)])
        self.assertEqual((result["reviews"], result["cursors"]), ([triage(record)], [cursor(3)]))

    def test_different_bytes_at_one_revision_are_set_aside(self) -> None:
        failed = signal(2, "coding", "failed")
        others = {"same kind": signal(2, "coding", "failed", observed_at=at(-9)),
                  "other kind": signal(2, "coding", "completed")}
        for name, other in others.items():
            with self.subTest(name, source="input"):
                result = self.sweep(signals=[signal(1), failed, other, signal(3)])
                self.assertEqual(result["conflicts"], [conflict(2, failed, other)])
                self.assertEqual((result["reviews"], result["cursors"]), ([], [cursor(1)]))
            with self.subTest(name, source="review"):
                result = self.sweep(signals=[signal(1), other], reviewed=[triage(failed)], cursors=[cursor(1)])
                self.assertEqual(result["conflicts"], [conflict(2, failed, other)])
                self.assertEqual((result["reviews"], result["cursors"]), ([], [cursor(1)]))


class CursorAndGapTests(SweepCase):
    def test_cursor_stops_before_a_gap_and_continues_when_it_is_filled(self) -> None:
        failed = signal(3, "coding", "failed")
        observer = Observer(self, [item()], [signal(1, "coding", "started"), failed])
        first = observer.sweep(at(10))
        self.assertEqual((first["reviews"], first["cursors"]), ([triage(failed)], [cursor(1)]))
        self.assertEqual(first["gaps"], [sequence_gap(2, 2)])
        observer.signals.append(signal(2, "coding", "started"))
        second = observer.sweep(at(20))
        self.assertEqual((second["reviews"], second["cursors"], second["gaps"]), ([], [cursor(3)], []))

    def test_no_cursor_is_proposed_before_the_first_sequence(self) -> None:
        result = self.sweep(signals=[signal(2)])
        self.assertEqual((result["cursors"], result["gaps"]), ([], [sequence_gap(1, 1)]))

    def test_every_missing_sequence_up_to_the_watermark_is_named(self) -> None:
        result = self.sweep(signals=[signal(2), signal(5)], watermarks=[watermark(2 ** 53 - 1)])
        self.assertCountEqual(result["gaps"], [sequence_gap(1, 1), sequence_gap(3, 4),
                                               sequence_gap(6, 2 ** 53 - 1)])

    def test_a_watermark_below_a_received_signal_hides_no_gap(self) -> None:
        result = self.sweep(signals=[signal(1), signal(6)], watermarks=[watermark(3)])
        self.assertEqual(result["gaps"], [sequence_gap(2, 5)])

    def test_a_watermark_without_any_signal_is_a_gap(self) -> None:
        result = self.sweep([item(attempts={"a-1": []})], watermarks=[watermark(2, writer_epoch=3)])
        self.assertCountEqual(result["gaps"], [epoch_gap(1, 2), sequence_gap(1, 2, writer_epoch=3)])
        self.assertEqual(result["cursors"], [])

    def test_sequences_behind_the_cursor_are_not_missing(self) -> None:
        result = self.sweep(signals=[signal(4)], cursors=[cursor(3)], watermarks=[watermark(4)])
        self.assertEqual((result["gaps"], result["cursors"]), ([], [cursor(4)]))

    def test_expected_phase_needs_an_end_after_its_last_start(self) -> None:
        roster = [item(attempts={"a-1": ["coding", "planning", "testing"]})]
        result = self.sweep(roster, [signal(1, "planning"), signal(2, "coding"),
                                     signal(3, "coding", "started")])
        self.assertCountEqual(result["gaps"], [phase_gap("coding"), phase_gap("testing")])

    def test_cursors_of_other_results_are_kept(self) -> None:
        others = [cursor(7, result_id="result-9"), cursor(2, project_id="project-b"), cursor(5, writer_epoch=2)]
        result = self.sweep([item(closed=True)], cursors=others)
        self.assertCountEqual(result["cursors"], others)


    def test_a_disputed_end_does_not_finish_a_phase(self) -> None:
        result = self.sweep(signals=[signal(1, "coding", "started"), signal(2), signal(2, observed_at=at(-9))])
        self.assertEqual(result["gaps"], [phase_gap("coding")])

    def test_a_disputed_start_reopens_a_phase(self) -> None:
        result = self.sweep(signals=[signal(1), signal(2, "coding", "started"),
                                     signal(2, "coding", "started", observed_at=at(-9))])
        self.assertEqual(result["gaps"], [phase_gap("coding")])

    def test_nothing_behind_the_cursor_lowers_the_start_of_the_next_gap(self) -> None:
        for name, signals, marks in (("signal", [signal(2), signal(7)], []),
                                     ("watermark", [signal(7)], [watermark(3)])):
            with self.subTest(name):
                result = self.sweep(signals=signals, watermarks=marks, cursors=[cursor(5)])
                self.assertEqual((result["gaps"], result["cursors"]), ([sequence_gap(6, 6)], [cursor(5)]))


class EpochGapTests(SweepCase):
    """Epochs of an attempt start at one, so every lower epoch without a trace is lost."""

    def test_a_lost_first_epoch_is_a_gap_and_does_not_hold_the_later_cursor(self) -> None:
        result = self.sweep(signals=[signal(1, writer_epoch=2)], watermarks=[watermark(1, writer_epoch=2)])
        self.assertEqual((result["gaps"], result["cursors"]), ([epoch_gap(1, 1)], [cursor(1, writer_epoch=2)]))

    def test_a_lost_epoch_between_two_known_ones_is_a_gap(self) -> None:
        result = self.sweep(signals=[signal(1), signal(1, writer_epoch=3)])
        self.assertEqual(result["gaps"], [epoch_gap(2, 2)])

    def test_signals_watermarks_and_cursors_each_make_an_epoch_known(self) -> None:
        disputed = [signal(1, writer_epoch=4), signal(1, writer_epoch=4, observed_at=at(-9))]
        for name, inputs in (("signal", {"signals": [signal(1, writer_epoch=4)]}),
                             ("disputed signal", {"signals": disputed}),
                             ("watermark", {"watermarks": [watermark(1, writer_epoch=4)]}),
                             ("cursor", {"cursors": [cursor(1, writer_epoch=4)]})):
            with self.subTest(name):
                gaps = self.sweep(**inputs)["gaps"]
                self.assertEqual([gap for gap in gaps if gap["kind"] == "epoch_missing"], [epoch_gap(1, 3)])

    def test_attempts_are_judged_apart(self) -> None:
        roster = [item(attempts={"a-1": [], "a-2": [], "a-3": []})]
        signals = [signal(1, writer_epoch=2), signal(1, attempt_id="a-2"),
                   signal(1, attempt_id="a-2", writer_epoch=3)]
        self.assertCountEqual(self.sweep(roster, signals)["gaps"], [epoch_gap(1, 1), epoch_gap(2, 2, "a-2")])

    def test_cost_does_not_depend_on_the_distance_of_the_epochs(self) -> None:
        highest = 2 ** 53 - 1
        result = self.sweep(signals=[signal(1, writer_epoch=highest), signal(1, writer_epoch=5), signal(1)])
        self.assertCountEqual(result["gaps"], [epoch_gap(2, 4), epoch_gap(6, highest - 1)])

    def test_a_late_signal_of_a_lost_epoch_splits_and_closes_the_range(self) -> None:
        observer = Observer(self, [item()], [signal(1), signal(1, writer_epoch=5)])
        self.assertEqual(observer.sweep(at(10))["gaps"], [epoch_gap(2, 4)])
        middle = signal(1, writer_epoch=3)
        observer.signals.append(middle)
        split = observer.sweep(at(20))
        self.assertEqual(split["reviews"], [triage(middle)])
        self.assertCountEqual(split["gaps"], [epoch_gap(2, 2), epoch_gap(4, 4)])
        others = [signal(1, writer_epoch=2), signal(1, writer_epoch=4)]
        observer.signals.extend(others)
        closed = observer.sweep(at(30))
        self.assertCountEqual(closed["reviews"], [triage(record) for record in others])
        self.assertEqual(closed["gaps"], [])
        self.assertEqual(observer.sweep(at(40))["reviews"], [])

    def test_a_negative_signal_after_a_lost_epoch_is_queued_at_once(self) -> None:
        failed = signal(1, "coding", "failed", writer_epoch=3)
        result = self.sweep(signals=[failed])
        self.assertEqual(result["reviews"], [triage(failed)])
        self.assertEqual(result["gaps"], [epoch_gap(1, 2)])

    def test_a_closure_does_not_hide_a_lost_epoch(self) -> None:
        result = self.sweep(signals=[signal(1, writer_epoch=2)], now=at(61), closures=[closure()])
        self.assertEqual((result["links"], result["gaps"]), ([link()], [epoch_gap(1, 1)]))

    def test_a_cursor_outside_the_roster_gives_no_gap(self) -> None:
        others = [cursor(1, result_id="result-9", writer_epoch=4), cursor(1, project_id="project-b", writer_epoch=4)]
        result = self.sweep([item(attempts={"a-1": []})], [signal(1, writer_epoch=2)], cursors=others)
        self.assertEqual(result["gaps"], [epoch_gap(1, 1)])


class ScopeTests(SweepCase):
    def test_equal_result_in_another_project_is_a_different_result(self) -> None:
        first, second = signal(1, "coding", "failed"), signal(1, "coding", "failed", attempt_id="b-1")
        roster = [item(), item(project_id="project-b", attempts={"b-1": ["coding"]})]
        foreign_key = interruption(at(50), project_id="project-b")
        result = self.sweep(roster, [first, second], now=at(61), reviewed=[triage(first), foreign_key],
                            cursors=[cursor(1)], closures=[closure(project_id="project-b")])
        self.assertCountEqual(result["reviews"], [triage(second, project_id="project-b"), interruption(at(61))])
        self.assertCountEqual(result["cursors"], [
            cursor(1), cursor(1, project_id="project-b", attempt="b-1")])
        self.assertEqual(result["links"], [link(project_id="project-b")])

    def test_closure_links_only_results_with_a_review(self) -> None:
        roster = [item("result-1"), item("result-2", attempts={"a-2": []}, heartbeat_at=at(50)),
                  item("result-3", attempts={"a-3": []}, task_id="task-b")]
        result = self.sweep(roster, now=at(61), closures=[closure(), closure("finish-9", task_id="task-c")])
        self.assertEqual(result["links"], [link()])

    def test_one_finish_gives_one_link_and_two_finishes_give_two(self) -> None:
        published = closure(mode="managed", delivery={"status": "complete", "reason": None})
        proofs = [closure(), published, closure("finish-2")]
        result = self.sweep(now=at(61), closures=proofs)
        self.assertCountEqual(result["links"], [link(), link("finish-2")])

    def test_both_spellings_of_utc_are_accepted_for_the_creation_of_a_finish(self) -> None:
        for text in ("2026-01-02T00:01:40Z", "2026-01-02T00:01:40.123456+00:00"):
            with self.subTest(text):
                proof = closure()
                proof["finish"]["created_at"] = text
                self.assertEqual(self.sweep(now=at(61), closures=[proof])["links"], [link()])

    def test_empty_roster_gives_an_empty_result(self) -> None:
        self.assertEqual(self.sweep([], closures=[closure()]), {name: [] for name in FIELDS})


class ContractTests(SweepCase):
    def scenario(self) -> list[Any]:
        """Return positional inputs that give more than one row in every result list."""
        roster = [item(attempts={"a-1": ["planning", "coding"], "a-2": ["testing", "coding"]}),
                  item("result-2", attempts={"a-3": ["coding"]}), item("result-3", attempts={})]
        signals = [signal(1, "coding", "failed", expense_ids=["x-1"]), signal(3), signal(3, "testing"),
                   signal(5, "coding", "blocked"), signal(1, attempt_id="a-2"),
                   signal(2, attempt_id="a-2"), signal(2, attempt_id="a-2", observed_at=at(-9)),
                   signal(1, "coding", "stopped", attempt_id="a-3", result_id="result-2")]
        watermarks = [watermark(7), watermark(4, "a-2"), watermark(2, "a-3")]
        reviewed = [triage(signals[0]), interruption(at(50), "a-1")]
        return [roster, signals, watermarks, [closure(), closure("finish-2")],
                [cursor(1), cursor(3, result_id="result-9")], reviewed, at(61), DEADLINE]

    def call(self, inputs: list[Any]) -> Json:
        names = ("watermarks", "closures", "cursors", "reviewed", "now", "deadline_seconds")
        return self.sweep(inputs[0], inputs[1], **dict(zip(names, inputs[2:], strict=True)))

    def test_parameters_are_those_of_the_agreed_interface(self) -> None:
        self.sweep()
        self.assertEqual(list(inspect.signature(delivery_closure.sweep_assignments).parameters),
                         ["roster", "signals", "watermarks", "closures", "cursors", "reviewed", "now",
                          "deadline_seconds"])

    def test_order_of_the_inputs_does_not_matter(self) -> None:
        inputs = self.scenario()
        expected = self.call(inputs)
        for name in FIELDS:
            self.assertGreater(len(expected[name]), 1, name)
        shuffle = random.Random(7).shuffle
        for _ in range(20):
            changed = copy.deepcopy(inputs)
            for value in [*changed[:6], *(entry["attempts"] for entry in changed[0]),
                          *(entry["expected_phases"] for row in changed[0] for entry in row["attempts"])]:
                shuffle(value)
            self.assertEqual(self.call(changed), expected)

    def test_inputs_stay_unchanged_and_are_not_shared_with_the_result(self) -> None:
        inputs = self.scenario()
        before = copy.deepcopy(inputs)
        result = self.call(inputs)
        self.assertEqual(inputs, before)
        for rows in result.values():
            for row in rows:
                row.clear()
        self.assertEqual(inputs, before)

    def test_result_never_names_an_expense(self) -> None:
        self.assertNotIn("x-1", json.dumps(self.call(self.scenario())))


class RefusalTests(SweepCase):
    """One wrong value refuses the whole call, although all other inputs are valid."""

    def refuse(self, name: str, **inputs: Any) -> None:
        with self.subTest(name), self.assertRaises(ValueError):
            self.sweep(**inputs)

    def test_roster(self) -> None:
        self.sweep()
        attempt = {"attempt_id": "a-1", "expected_phases": ["coding"]}
        wrong = {
            "unknown field": {"extra": 1}, "empty project": {"project_id": ""}, "path as task": {"task_id": "a/b"},
            "local time": {"heartbeat_at": "2026-01-02T00:00:00+01:00"}, "no zone": {"started_at": "2026-01-02"},
            "numeric time": {"heartbeat_at": 5}, "closed as number": {"closed": 0},
            "assignment version": {"assignment": {**assignment(), "schema_version": 2}},
            "assignment kind": {"assignment": signal(1)}, "attempts as object": {"attempts": {}},
            "unknown phase": {"attempts": [{**attempt, "expected_phases": ["sleeping"]}]},
            "repeated phase": {"attempts": [{**attempt, "expected_phases": ["coding", "coding"]}]},
            "repeated attempt": {"attempts": [attempt, attempt]},
            "reserved attempt": {"attempts": [{**attempt, "attempt_id": "unstarted"}]}}
        for name, changes in wrong.items():
            self.refuse(name, roster=[{**item(), **changes}])
        missing = item()
        del missing["closed"]
        self.refuse("missing field", roster=[missing])
        self.refuse("no list", roster={})
        self.refuse("repeated result", roster=[item(), item(attempts={"a-2": []})])
        self.refuse("attempt of two results", roster=[item(), item("result-2")])
        self.refuse("attempt of two projects", roster=[item(), item(project_id="project-b")])

    def test_signals_and_watermarks(self) -> None:
        self.sweep(signals=[signal(1)], watermarks=[watermark(1)])
        for name, changes in {
                "version": {"schema_version": 2}, "unknown field": {"prompt": "text"}, "epoch": {"writer_epoch": 0},
                "sequence": {"sequence": 0}, "boolean sequence": {"sequence": True}, "phase": {"phase": "sleeping"},
                "outcome": {"outcome_code": "finished"}, "time": {"observed_at": "yesterday"},
                "unlisted result": {"result_id": "result-9"}, "unlisted attempt": {"attempt_id": "a-9"}}.items():
            self.refuse(f"signal {name}", signals=[{**signal(1), **changes}])
        for name, changes in {
                "epoch": {"writer_epoch": 0}, "sequence": {"last_sequence": 0}, "unknown field": {"extra": 1},
                "unlisted attempt": {"attempt_id": "a-9"}}.items():
            self.refuse(f"watermark {name}", watermarks=[{**watermark(1), **changes}])
        self.refuse("two watermarks of one stream", watermarks=[watermark(1), watermark(2)])
        self.refuse("signal outside an empty roster", roster=[], signals=[signal(1)])

    def test_closures(self) -> None:
        self.sweep(closures=[closure()])
        finish = closure()["finish"]
        for name, changes in {
                "version": {"schema_version": 2}, "boolean version": {"schema_version": True},
                "kind": {"kind": "finalization_hint"}, "unknown field": {"extra": 1}, "project": {"project_id": ""},
                "task": {"task_id": None}, "no finish": {"finish": None},
                "short revision": {"finish": {**finish, "revision": "abc"}},
                "finish field": {"finish": {**finish, "extra": 1}}}.items():
            self.refuse(name, closures=[{**closure(), **changes}])

    def test_creation_time_of_a_finish(self) -> None:
        self.sweep(closures=[closure()])
        for value in (None, 5, "", "yesterday", "2026-01-02", "2026-01-02T00:01:40", "2026-01-02T00:01:40+01:00"):
            proof = closure()
            proof["finish"]["created_at"] = value
            self.refuse(f"created {value!r}", closures=[proof])

    def test_cursors_and_reviews(self) -> None:
        record = signal(1, "coding", "failed")
        self.sweep(cursors=[cursor(1)], reviewed=[triage(record), interruption(at(61))])
        for name, changes in {
                "epoch": {"writer_epoch": 0}, "sequence": {"last_sequence": 0}, "project": {"project_id": ""},
                "unknown field": {"extra": 1}}.items():
            self.refuse(f"cursor {name}", cursors=[{**cursor(1), **changes}])
        self.refuse("two cursors of one stream", cursors=[cursor(1), cursor(2)])
        for name, base, changes in (
                ("unknown field", triage(record), {"extra": 1}), ("state", triage(record), {"state": "finished"}),
                ("no digest", triage(record), {"signal_digest": None}),
                ("short digest", triage(record), {"signal_digest": "abc"}),
                ("time", triage(record), {"observed_at": "yesterday"}),
                ("expired as provisional", interruption(at(61)), {"state": "provisional"}),
                ("signal as interruption", triage(record), {"state": "interrupted-unconfirmed"}),
                ("epoch", triage(record), {"key": key("a-1", [0, 1], "coding:failed")}),
                ("revision", triage(record), {"key": key("a-1", ["other", 1], "expired")}),
                ("kind", triage(record), {"key": key("a-1", [1, 1], "coding:finished")}),
                ("project", triage(record), {"key": key("a-1", [1, 1], "coding:failed", project_id="")})):
            self.refuse(f"review {name}", reviewed=[{**base, **changes}])
        self.refuse("repeated review", reviewed=[triage(record), triage(record)])

    def test_interruption_with_a_signal_digest(self) -> None:
        self.sweep(reviewed=[interruption(at(61))])
        self.refuse("digest", reviewed=[{**interruption(at(61)), "signal_digest": sha("signal")}])

    def test_clock_and_deadline(self) -> None:
        self.sweep(deadline_seconds=2 ** 53 - 1)
        for value in (None, "", "2026-01-02", "2026-01-02T00:00:00", "2026-01-02T00:00:00+00:00", 5, HEARTBEAT):
            self.refuse(f"now {value!r}", now=value)
        for value in (None, 0, -1, True, 1.5, "60"):
            self.refuse(f"deadline {value!r}", deadline_seconds=value)


class ExistingFunctionTests(unittest.TestCase):
    """Pin the closure functions on one repository whose object IDs are always equal."""

    STATE = "## Phases\n- validation: complete\n- finalization: complete\n"
    OLD, NEW = ".ai/tasks/todo/example", ".ai/tasks/completed/example"
    KNOWLEDGE = ".ai/memory/state.md"

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.write(f"{self.OLD}/state.md", self.STATE)
        self.write(self.KNOWLEDGE, "before\n")
        self.git("init", "-q", "-b", "dev", "--object-format=sha1")
        self.git("add", "--", f"{self.OLD}/state.md", self.KNOWLEDGE)
        self.git("commit", "-qm", "Add fixture files")
        self.tip = self.git("rev-parse", "HEAD")

    def write(self, path: str, content: str) -> None:
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(content)

    def git(self, *arguments: str) -> str:
        person = {f"GIT_{role}_{field}": value for role in ("AUTHOR", "COMMITTER") for field, value in (
            ("NAME", "Fixture"), ("EMAIL", "fixture@example.invalid"), ("DATE", "2026-01-02T00:00:00Z"))}
        environment = {**os.environ, **person, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        # Background maintenance could still write while the temporary directory is removed.
        command = ["git", "-c", "maintenance.auto=false", "-c", "gc.auto=0", "-C", str(self.root), *arguments]
        return subprocess.run(command, check=True, capture_output=True, text=True, env=environment).stdout.strip()

    def finish(self) -> Json:
        """Archive the task, write its journal and return the result of the finalization helper."""
        old, new, spec = self.root / self.OLD, self.root / self.NEW, self.root / ".ai/specs/example.md"
        stable = identity(self.root, old)
        journal = journal_path(self.root, stable)
        new.parent.mkdir(parents=True)
        old.rename(new)
        self.write(self.KNOWLEDGE, "after\n")
        changes = [{"path": self.KNOWLEDGE, "before_sha256": sha("before\n"), "after_sha256": sha("after\n")}]
        manifest = {"task_files": {"state.md": sha(self.STATE)}}
        document = {
            "schema_version": 1, "id": stable, "project_root": str(self.root), "task_original": str(old),
            "task_current": str(new), "spec_original": str(spec), "spec_current": str(spec),
            "snapshot_path": str(journal.parent / "snapshot"), "complete": True, "actions": [],
            "authorization": {"invocation": "phase-finalize", "task_path": str(old), "cleanup": True},
            "manifest": manifest, "repositories": [{"path": str(self.root), "integration": {"tip": self.tip}}],
            "knowledge_files": [{"path": self.KNOWLEDGE, "kind": "current-record",
                                 "before_sha256": sha("before\n")}], "knowledge_changes": changes}
        document["knowledge_indexes"] = index_observations(document, lambda _, *arguments: self.git(*arguments))
        journal.parent.mkdir(parents=True)
        journal.write_text(json.dumps(document))
        return {"command": "finish", "status": "complete", "complete": True, "manifest": manifest,
                "knowledge_changes": changes, "journal_path": str(journal), "revision": sha(journal.read_text()),
                "resolution": {"task_path": str(new), "original_task_path": str(old), "spec_path": str(spec)}}

    def test_results_on_the_fixture_are_unchanged(self) -> None:
        result = self.finish()
        accepted = delivery_closure.accepted_finish(self.root, result)
        added = {name: accepted[name] for name in accepted.keys() - result.keys()}
        state = ("100644", "18945dcb9b2d03959abd625665c0a7c65874b835")
        self.assertEqual(self.tip, "4351126656e75297491fcb9167458cd1715e9e80")
        self.assertEqual({name: accepted[name] for name in result}, result)
        self.assertEqual(added, {
            "archive_intent": {}, "spec_original": str(self.root / ".ai/specs/example.md"),
            "final_state_sha256": sha(self.STATE),
            "knowledge_baseline": {self.KNOWLEDGE: ("100644", "90be1f3056c4f471f977a28497b8d4b392c55a02")}})
        delta = delivery_closure.closure_delta(self.root, self.tip, accepted)
        self.assertEqual([(change.path, change.before, change.after) for change in delta], [
            (self.KNOWLEDGE, ("100644", "90be1f3056c4f471f977a28497b8d4b392c55a02"),
             ("100644", "294186e497a23bf3fbfde12aacc7f720f668fe9a")),
            (f"{self.NEW}/state.md", None, state), (f"{self.OLD}/state.md", state, None)])
        stored = json.loads(json.dumps({"delta": [vars(change) for change in delta]}))
        self.assertEqual(delivery_closure.recorded_changes(stored), delta)
        delivery_closure.store_files(self.root, delta)
        tree = delivery_closure.store_first_tree(self.root, self.tip, delta)
        self.assertEqual(tree, "d4c1bb65c5a1818d66a445d5f3b2d02fe4dfb94f")
        self.assertEqual(delivery_closure.open_paths(self.root, delta, tree, rendered=False),
                         [change.path for change in delta])
        self.git("add", "--", *(change.path for change in delta))
        delivery_closure.verify_staged(self.root, self.tip, delta)
        self.assertEqual(delivery_closure.open_paths(self.root, delta, tree, rendered=False), [])
        self.assertEqual(delivery_closure.leftover_paths(self.root, {"dev": tree}),
                         [change.path for change in delta])

    def test_refusals_on_the_fixture_are_unchanged(self) -> None:
        result = self.finish()
        for changes, message in (
                ({"complete": False}, "Finalization helper has not accepted completion"),
                ({"revision": "0" * 64}, "Finalization result does not bind the current journal revision"),
                ({"manifest": {}}, "Finalization result differs from the journal manifest or knowledge changes"),
                ({"outcomes": {"x": 1}}, "Finalization result differs from the journal outcomes")):
            with self.subTest(message), self.assertRaises(delivery_closure.Blocked) as refused:
                delivery_closure.accepted_finish(self.root, {**result, **changes})
            self.assertEqual(str(refused.exception), message)
        self.write(f"{self.NEW}/state.md", "## Phases\n- finalization: in-progress\n")
        with self.assertRaises(delivery_closure.Blocked) as refused:
            delivery_closure.accepted_finish(self.root, result)
        self.assertEqual(str(refused.exception), "persisted Finalization marker is incomplete")


class ImportTests(unittest.TestCase):
    def test_usage_modules_load_with_the_first_sweep_and_not_with_the_module(self) -> None:
        script = ("import json, sys\n"
                  "sys.path.insert(0, sys.argv[1])\n"
                  "import delivery_closure\n"
                  "def loaded(): return sorted(name for name in sys.modules"
                  " if name.startswith(('usage_telemetry', 'retro_')))\n"
                  "before = loaded()\n"
                  "sweep = getattr(delivery_closure, 'sweep_assignments', None)\n"
                  "if sweep: sweep([], [], [], [], [], [], '2026-01-02T00:00:00Z', 60)\n"
                  "print(json.dumps([before, loaded()]))\n")
        output = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(SCRIPTS)], check=True,
                                capture_output=True, text=True).stdout
        before, after = json.loads(output)
        self.assertEqual(before, [])
        self.assertIn("usage_telemetry_outcomes", after)


if __name__ == "__main__":
    unittest.main()
