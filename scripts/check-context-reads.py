#!/usr/bin/env python3
"""Offline checks for the diagnosis of repeated optional reads."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
import contextlib
import copy
import functools
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
from typing import Any
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/context_reads.py"
HELPER = ROOT / "scripts/context-pack.py"
Json = dict[str, Any]
Change = Callable[[Json], Any]


def load_module(path: Path) -> ModuleType | None:
    """Load a script by path, or return None while its file does not exist."""
    if not path.exists():
        return None
    name = path.stem.replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


diagnosis: Any = load_module(MODULE)
packets: Any = load_module(HELPER)

GUIDE = "root:docs/guide.md"
MARKER = "the-author-considers-it-correct"
MAX_COUNTER = 9007199254740991
REQUIRED = ("required_full_read", "direct_read_duty", "independent_assessment",
            "successor_bootstrap", "compaction", "resume")
UNKNOWN_REASONS = ("necessity_unknown", "interface_unknown", "dependencies_unknown",
                   "receipt_missing", "transfer_missing")
RESULT_FIELDS = {
    "schema_version", "kind", "project_id", "task_id", "record_id", "revision", "input_digest",
    "assessed", "pairs", "excluded", "unknown", "conflicting", "replay", "for_review",
    "measurements"}
PLACE = ("role", "attempt_id", "epoch", "path")
DELIVERY = (*PLACE, "start", "end", "digest")


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def encode(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_observed") -> Json:
    return {"value": None, "reason": reason}


def pinned(path: str, heading: str | None = None, content: str = "text") -> Json:
    return {"path": path, "heading": heading, "digest": sha256(content)}


def at(second: int | str) -> str:
    """Return a UTC time in one fixed minute, such as `at(5)` or `at("05.25")`."""
    return f"2026-01-31T00:00:{second:02}Z" if isinstance(second, int) else (
        f"2026-01-31T00:00:{second}Z")


STYLE = pinned("root:rules/style.md")
TERMS = pinned("work:docs/terms.md", "# Terms → ## Run")


def read(name: str, second: int | str = 0, **changes: Any) -> Json:
    """Return an optional read of 40 bytes with all facts known."""
    return copy.deepcopy({
        "read_id": name, "transfer_id": f"{name}-transfer", "receipt_id": f"{name}-receipt",
        "worker": "worker-1", "role": "implementer", "attempt_id": "attempt-1", "epoch": 1,
        "authority": {"path": "root:grants/reader.json", "digest": sha256("grant")},
        "path": GUIDE, "start": 10, "end": 50, "digest": sha256("evidence"),
        "purpose": "Find the second caller.", "dependencies": known([STYLE, TERMS]),
        "interface": known("unchanged"), "necessity": known("optional"),
        "elapsed_ms": known(7), "observed_at": at(second), **changes})


def receipt(item: Json, **changes: Any) -> Json:
    """Return the receipt that fits a read."""
    return copy.deepcopy({
        "receipt_id": item["receipt_id"], **{name: item[name] for name in PLACE[:3]},
        "phase": "implementation",
        "source": {"path": item["path"], "heading": "## Evidence", "digest": item["digest"]},
        "transfer_id": item["transfer_id"], "observed_at": item["observed_at"], **changes})


def transfer(item: Json, **changes: Any) -> Json:
    """Return the transfer that fits a read."""
    return copy.deepcopy({"transfer_id": item["transfer_id"],
                          **{name: item[name] for name in DELIVERY},
                          "observed_at": item["observed_at"], **changes})


def distinct(rows: Iterable[Json], field: str) -> list[Json]:
    """Return the first row of each ID and no row without an ID."""
    found: Json = {}
    for row in rows:
        found.setdefault(row[field], row)
    return [row for name, row in found.items() if name is not None]


def record(*reads: Json, **changes: Any) -> Json:
    """Return a record with one fitting receipt and transfer for each read."""
    return copy.deepcopy({
        "schema_version": 1, "kind": "context_reads", "project_id": "sample-project",
        "task_id": "sample-task", "record_id": "reads-1", "revision": 3, "reads": list(reads),
        "receipts": distinct(map(receipt, reads), "receipt_id"),
        "transfers": distinct(map(transfer, reads), "transfer_id"),
        "measurements": {"reason": "Compare repeated reading.", "coverage": known("one phase"),
                         "duration_ms": known(90), "expense_ids": ["expense-2", "expense-1"]},
        **changes})


def matching(count: int) -> list[Json]:
    """Return equal optional reads that differ in identity, time and duration only."""
    return [read(f"read-{number}", number, elapsed_ms=known(10 ** number))
            for number in range(1, count + 1)]


def changed(value: Json, change: Change) -> Json:
    value = copy.deepcopy(value)
    change(value)
    return value


def names(rows: Iterable[Json]) -> list[tuple[str, str]]:
    return [(row["first"], row["repeat"]) for row in rows]


def reasons(rows: list[Json]) -> dict[str, str]:
    return {row["read_id"]: row["reason"] for row in rows}


# One different value for each part of the key
KEY_CHANGES: dict[str, Json] = {
    "worker": {"worker": "worker-2"},
    "role": {"role": "tester"},
    "attempt": {"attempt_id": "attempt-2"},
    "epoch": {"epoch": 2},
    "authority path": {"authority": {"path": "root:grants/other.json",
                                     "digest": sha256("grant")}},
    "authority digest": {"authority": {"path": "root:grants/reader.json",
                                       "digest": sha256("other grant")}},
    "path": {"path": "work:docs/guide.md"},
    "start": {"start": 9},
    "end": {"end": 51},
    "digest": {"digest": sha256("other evidence")},
    "purpose": {"purpose": "Find the third caller."},
    "missing dependency": {"dependencies": known([STYLE])},
    "no dependency": {"dependencies": known([])},
    "dependency path": {"dependencies": known([{**STYLE, "path": "work:rules/style.md"}, TERMS])},
    "dependency heading": {"dependencies": known([{**STYLE, "heading": "# Style"}, TERMS])},
    "dependency digest": {"dependencies": known([{**STYLE, "digest": sha256("new")}, TERMS])},
}
# The changes above that touch different fields
KEY_FIELDS = ("worker", "role", "attempt", "epoch", "authority digest", "path", "start", "end",
              "digest", "purpose", "no dependency")


class ReadsCase(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        if diagnosis is None:
            self.fail("scripts/context_reads.py does not exist")
        # Without this control a diagnosis that finds nothing would pass the other tests.
        self.assertEqual(names(self.assess(*matching(2))["pairs"]), [("read-1", "read-2")],
                         msg="no repeat is found")

    def assess(self, *reads: Json, **changes: Any) -> Json:
        return self.assess_record(record(*reads, **changes))

    def assess_record(self, value: Json) -> Json:
        """Assess a record and check what must hold for every result."""
        result = diagnosis.assess_reads(value)
        ids = {item["read_id"] for item in value["reads"]}
        refused = [*(row["read_id"] for row in result["excluded"] + result["unknown"]),
                   *result["conflicting"]]
        repeats = [row["repeat"] for row in result["pairs"]]
        paired = {name for pair in names(result["pairs"]) for name in pair}
        self.assertEqual(len(refused), len(set(refused)), msg="a read has two rows")
        self.assertEqual(len(repeats), len(set(repeats)), msg="a read is repeated twice")
        self.assertEqual(paired & set(refused), set(), msg="a refused read is a candidate")
        self.assertLessEqual(paired | set(refused), ids)
        self.assertEqual(result["assessed"], len(ids))
        self.assertCountEqual(result["replay"]["control"], ids - set(result["conflicting"]))
        self.assertEqual(result["replay"]["candidate"], [
            name for name in result["replay"]["control"] if name not in repeats])
        if result["pairs"]:
            self.assertEqual(result["for_review"]["excess_bytes"],
                             known(sum(row["bytes"] for row in result["pairs"])))
        return result

    def assert_no_pair(self, result: Json, excess: Json) -> None:
        self.assertEqual(result["pairs"], [])
        self.assertEqual(result["replay"]["candidate"], result["replay"]["control"])
        self.assertEqual(result["for_review"], {"excess_bytes": excess, "elapsed_ms": excess})


class PairTests(ReadsCase):
    def test_three_matching_reads_give_two_candidates_and_replay_data(self) -> None:
        value = record(*matching(3))
        before = encode(value)

        result = self.assess_record(value)

        place = {"worker": "worker-1", "role": "implementer", "attempt_id": "attempt-1",
                 "epoch": 1}
        self.assertEqual(result["pairs"], [
            {"first": "read-1", "repeat": "read-2", **place, "bytes": 40,
             "elapsed_ms": known(100)},
            {"first": "read-1", "repeat": "read-3", **place, "bytes": 40,
             "elapsed_ms": known(1000)}])
        self.assertEqual(result["replay"], {"control": ["read-1", "read-2", "read-3"],
                                            "candidate": ["read-1"]})
        self.assertEqual(result["for_review"],
                         {"excess_bytes": known(80), "elapsed_ms": known(1100)})
        self.assertEqual((result["excluded"], result["unknown"], result["conflicting"]),
                         ([], [], []))
        self.assertEqual(encode(value), before)

    def test_single_read_is_known_and_has_no_excess(self) -> None:
        result = self.assess(read("only"))

        self.assert_no_pair(result, known(0))
        self.assertEqual((result["assessed"], result["replay"]["control"]), (1, ["only"]))

    def test_empty_list_has_no_total(self) -> None:
        result = self.assess()

        self.assert_no_pair(result, unknown("no_reads"))
        self.assertEqual((result["assessed"], result["replay"]),
                         (0, {"control": [], "candidate": []}))

    def test_each_different_part_of_the_key_prevents_a_pair(self) -> None:
        for name, change in KEY_CHANGES.items():
            for one, other in ((change, {}), ({}, change)):
                with self.subTest(name, changed_first=bool(one)):
                    self.assert_no_pair(self.assess(read("a", 1, **one), read("b", 2, **other)),
                                        known(0))
            with self.subTest(name, both=True):
                self.assertEqual(names(self.assess(read("a", 1, **change),
                                                   read("b", 2, **change))["pairs"]),
                                 [("a", "b")])

    def test_similar_text_is_not_equal_text(self) -> None:
        for field in ("worker", "role", "attempt_id", "purpose"):
            for one, other in (("Value", "value"), ("value", "value "), ("value", " value"),
                               ("é", "e\u0301"), ("ﬁ", "fi"), ("1", "01"),
                               ("x" * 5000 + "a", "x" * 5000 + "b")):
                with self.subTest(field, one=one[-6:], other=other[-6:]):
                    self.assert_no_pair(self.assess(read("a", 1, **{field: one}),
                                                    read("b", 2, **{field: other})), known(0))
        for one, other in (("root:a.md", "root:A.md"), ("root:a.md", "root:a.md "),
                           ("root:a.md", "work:a.md"), ("root:é.md", "root:e\u0301.md"),
                           ("root:work:a.md", "work:a.md"), ("root:a → b", "root:a")):
            with self.subTest(one=one, other=other):
                self.assert_no_pair(self.assess(read("a", 1, path=one), read("b", 2, path=other)),
                                    known(0))
            with self.subTest(authority=one, other=other):
                digest = sha256("grant")
                self.assert_no_pair(self.assess(
                    read("a", 1, authority={"path": one, "digest": digest}),
                    read("b", 2, authority={"path": other, "digest": digest})), known(0))

    def test_text_that_moves_between_fields_is_a_different_key(self) -> None:
        for separator in ("", " ", "|", ":", "/", ",", "', '", '","', " → "):
            for one, other in itertools.permutations(("worker", "role", "attempt_id", "purpose"),
                                                     2):
                with self.subTest(separator=separator, fields=(one, other)):
                    self.assert_no_pair(self.assess(
                        read("a", 1, **{one: f"x{separator}y", other: "z"}),
                        read("b", 2, **{one: "x", other: f"y{separator}z"})), known(0))
        for one, other in (((1, 123), (11, 23)), ((1, 11), (11, 11))):
            with self.subTest(ranges=(one, other)):
                self.assert_no_pair(self.assess(
                    read("a", 1, start=one[0], end=one[1]),
                    read("b", 2, start=other[0], end=other[1])), known(0))
        digest = STYLE["digest"]
        joined = {"path": "root:a → # B", "heading": None, "digest": digest}
        split = {"path": "root:a", "heading": "# B", "digest": digest}
        self.assert_no_pair(self.assess(read("a", 1, dependencies=known([joined])),
                                        read("b", 2, dependencies=known([split]))), known(0))

    def test_order_of_dependencies_has_no_meaning(self) -> None:
        result = self.assess(read("a", 1, dependencies=known([STYLE, TERMS])),
                             read("b", 2, dependencies=known([TERMS, STYLE])))

        self.assertEqual(names(result["pairs"]), [("a", "b")])

    def test_reads_of_two_workers_stay_in_their_own_groups(self) -> None:
        other = {"worker": "worker-2", "role": "tester", "attempt_id": "attempt-9", "epoch": 4,
                 "start": 0, "end": 3, "path": "work:notes.md"}
        result = self.assess(
            read("a1", 1), read("b1", 2, **other), read("a2", 3, elapsed_ms=known(5)),
            read("b2", 4, **other, elapsed_ms=known(60)))

        self.assertEqual(result["pairs"], [
            {"first": "a1", "repeat": "a2", "worker": "worker-1", "role": "implementer",
             "attempt_id": "attempt-1", "epoch": 1, "bytes": 40, "elapsed_ms": known(5)},
            {"first": "b1", "repeat": "b2", "worker": "worker-2", "role": "tester",
             "attempt_id": "attempt-9", "epoch": 4, "bytes": 3, "elapsed_ms": known(60)}])
        self.assertEqual(result["for_review"],
                         {"excess_bytes": known(43), "elapsed_ms": known(65)})
        self.assertEqual(result["replay"], {"control": ["a1", "b1", "a2", "b2"],
                                            "candidate": ["a1", "b1"]})

    def test_one_receipt_can_serve_several_reads_of_its_place(self) -> None:
        reads = [{**item, "receipt_id": "shared"} for item in matching(2)]

        self.assertEqual(names(self.assess(*reads)["pairs"]), [("read-1", "read-2")])

    def test_empty_range_repeats_zero_bytes(self) -> None:
        result = self.assess(read("a", 1, start=0, end=0), read("b", 2, start=0, end=0))

        self.assertEqual((names(result["pairs"]), result["for_review"]["excess_bytes"]),
                         ([("a", "b")], known(0)))

    def test_elapsed_time_is_unknown_when_one_repeat_has_none(self) -> None:
        for missing in ("read-2", "read-3"):
            with self.subTest(missing):
                reads = matching(3)
                late = next(item for item in reads if item["read_id"] == missing)
                late["elapsed_ms"] = unknown("clock")
                result = self.assess(*reads)
                self.assertEqual(result["for_review"], {"excess_bytes": known(80),
                                                        "elapsed_ms": unknown("elapsed_unknown")})
                self.assertEqual({row["repeat"]: row["elapsed_ms"] for row in result["pairs"]},
                                 {**{f"read-{n}": known(10 ** n) for n in (2, 3)},
                                  missing: unknown("clock")})
                self.assertEqual(result["unknown"], [])

    def test_elapsed_time_of_a_first_read_is_not_needed(self) -> None:
        first, second = matching(2)
        self.assertEqual(
            self.assess({**first, "elapsed_ms": unknown()}, second)["for_review"]["elapsed_ms"],
            known(100))
        self.assert_no_pair(self.assess({**first, "elapsed_ms": unknown()}), known(0))

    def test_zero_elapsed_time_is_a_known_time(self) -> None:
        reads = [read("a", 1), read("b", 2, elapsed_ms=known(0))]
        self.assertEqual(self.assess(*reads)["for_review"]["elapsed_ms"], known(0))

    def test_largest_counters_add_up_exactly(self) -> None:
        reads = [read(name, second, start=0, end=MAX_COUNTER, elapsed_ms=known(MAX_COUNTER))
                 for second, name in enumerate("abc")]
        self.assertEqual(self.assess(*reads)["for_review"], {
            "excess_bytes": known(2 * MAX_COUNTER), "elapsed_ms": known(2 * MAX_COUNTER)})


class OrderTests(ReadsCase):
    def test_observation_time_and_not_the_list_decides_the_order(self) -> None:
        reads = [read("c", 1), read("a", 2), read("b", 3)]
        for ordered in itertools.permutations(reads):
            result = self.assess(*ordered)
            self.assertEqual(names(result["pairs"]), [("c", "a"), ("c", "b")])
            self.assertEqual(result["replay"], {"control": ["c", "a", "b"], "candidate": ["c"]})

    def test_fractions_of_a_second_are_compared_as_numbers(self) -> None:
        times = ("05", "05.05", "05.1", "05.10000000000000000001", "05.45", "05.5", "10")
        reads = [read(f"{9 - number}", second) for number, second in enumerate(times)]
        for ordered in (reads, reads[::-1]):
            self.assertEqual(self.assess(*ordered)["replay"]["control"],
                             ["9", "8", "7", "6", "5", "4", "3"])

    def test_equal_times_are_ordered_by_read_id(self) -> None:
        reads = [read("b", "05.0"), read("c", "05"), read("a", "05.00")]
        for ordered in itertools.permutations(reads):
            result = self.assess(*ordered)
            self.assertEqual(names(result["pairs"]), [("a", "b"), ("a", "c")])
            self.assertEqual(result["replay"]["control"], ["a", "b", "c"])

    def test_change_between_equal_reads_starts_a_new_group(self) -> None:
        other = {"digest": sha256("other evidence")}
        result = self.assess(read("1", 1), read("2", 2), read("3", 3, **other), read("4", 4),
                             read("5", 5), read("6", 6, **other), read("7", 7, **other))

        self.assertEqual(names(result["pairs"]), [("1", "2"), ("4", "5"), ("6", "7")])
        self.assertEqual(result["for_review"]["excess_bytes"], known(120))

    def test_change_counts_whoever_saw_it(self) -> None:
        other = read("x", 2, digest=sha256("other evidence"))
        observers = {
            "other worker": {"worker": "worker-2", "role": "tester", "attempt_id": "attempt-2",
                             "epoch": 7, "purpose": "Other."},
            "required read": {"necessity": known("resume")},
            "changed interface": {"interface": known("changed")},
            "unknown necessity": {"necessity": unknown()},
            "unknown dependencies": {"dependencies": unknown()},
            "no receipt": {"receipt_id": None},
            "no transfer": {"transfer_id": None},
            "other authority": {"authority": {"path": "task:grant.json",
                                              "digest": sha256("x")}}}
        for name, change in observers.items():
            for second in (1, 2, 3):  # Also at the time of the first and of the repeat
                with self.subTest(name, second=second):
                    result = self.assess(read("a", 1), {**other, **change, "observed_at":
                                                        at(second)}, read("b", 3))
                    self.assertEqual(result["pairs"], [])
            for second in (0, 4):
                with self.subTest(name, second=second):
                    result = self.assess(read("a", 1), {**other, **change, "observed_at":
                                                        at(second)}, read("b", 3))
                    self.assertEqual(names(result["pairs"]), [("a", "b")])

    def test_change_seen_by_a_conflicting_read_counts(self) -> None:
        plain, differing = read("x", 2), read("x", 2, digest=sha256("other evidence"))
        for copies in ((plain, differing), (differing, plain)):
            with self.subTest(first=copies[0]["digest"][:6]):
                result = self.assess(read("a", 1), *copies, read("b", 3))
                self.assertEqual((result["pairs"], result["conflicting"]), ([], ["x"]))
                self.assertEqual(result["for_review"]["excess_bytes"], unknown("reads_unknown"))

    def test_other_place_does_not_show_a_change(self) -> None:
        for change in ({"start": 11}, {"end": 49}, {"path": "root:docs/other.md"}):
            with self.subTest(change=change):
                result = self.assess(read("a", 1), read("b", 3), read(
                    "x", 2, digest=sha256("other evidence"), **change))
                self.assertEqual(names(result["pairs"]), [("a", "b")])

    @staticmethod
    def plain_pairs(reads: list[Json]) -> dict[str, str]:
        """Read the rule again: the earliest equal read without a different digest until now."""
        found = {}
        for later in reads:
            earlier = [item for item in reads if item["digest"] == later["digest"]
                       and (item["observed_at"], item["read_id"])
                       < (later["observed_at"], later["read_id"])
                       and not any(item["observed_at"] <= other["observed_at"]
                                   <= later["observed_at"]
                                   for other in reads if other["digest"] != item["digest"])]
            if earlier:
                found[later["read_id"]] = min(
                    earlier, key=lambda item: (item["observed_at"], item["read_id"]))["read_id"]
        return found

    def test_every_sequence_of_four_reads_follows_the_plain_rule(self) -> None:
        reads, expected = [], {}
        states = list(itertools.product(("old", "new"), (1, 2, 3)))
        for number, sequence in enumerate(itertools.product(states, repeat=4)):
            case = [read(f"{number}-{index}", second, path=f"root:{number}.md",
                         digest=sha256(content), dependencies=known([]))
                    for index, (content, second) in enumerate(sequence)]
            reads += case
            expected.update(self.plain_pairs(case))

        result = self.assess(*reads)

        self.assertEqual({row["repeat"]: row["first"] for row in result["pairs"]}, expected)
        self.assertGreater(len(expected), 1000)


class ExclusionTests(ReadsCase):
    def test_reviewer_and_resumed_worker_are_no_saving(self) -> None:
        for reader in ({}, {"worker": "reviewer-1", "role": "reviewer"}):
            with self.subTest(reader=reader):
                reviewer = read("review", 1, necessity=known("independent_assessment"), **reader)
                resumed = read("resumed", 2, necessity=known("resume"))
                result = self.assess(reviewer, resumed)

                self.assert_no_pair(result, known(0))
                self.assertEqual(result["excluded"], [
                    {"read_id": "resumed", "reason": "resume"},
                    {"read_id": "review", "reason": "independent_assessment"}])
                self.assertEqual(result["unknown"], [])

    def test_each_required_necessity_alone_is_excluded_by_name(self) -> None:
        for necessity in REQUIRED:
            for position in range(3):
                with self.subTest(necessity, position=position):
                    reads = matching(3)
                    reads[position]["necessity"] = known(necessity)
                    name = reads[position]["read_id"]
                    left = [item["read_id"] for item in reads if item["read_id"] != name]
                    result = self.assess(*reads)
                    self.assertEqual(result["excluded"], [{"read_id": name, "reason": necessity}])
                    self.assertEqual(names(result["pairs"]), [tuple(left)])
                    self.assertEqual(result["for_review"]["excess_bytes"], known(40))
                    self.assertIn(name, result["replay"]["candidate"])

    def test_changed_interface_is_excluded(self) -> None:
        for position in range(2):
            with self.subTest(position=position):
                reads = matching(2)
                reads[position]["interface"] = known("changed")
                result = self.assess(*reads)
                self.assert_no_pair(result, known(0))
                self.assertEqual(result["excluded"], [
                    {"read_id": reads[position]["read_id"], "reason": "changed_interface"}])

    def test_continuation_beside_three_optional_reads_is_the_only_exclusion(self) -> None:
        result = self.assess(*matching(3), read("resumed", 4, necessity=known("resume")))

        self.assertEqual(names(result["pairs"]), [("read-1", "read-2"), ("read-1", "read-3")])
        self.assertEqual(reasons(result["excluded"]), {"resumed": "resume"})
        self.assertEqual(result["replay"]["candidate"], ["read-1", "resumed"])


def without(kind: str) -> Change:
    """Return a change that makes one fact of the read `a` missing."""
    def apply(value: Json) -> None:
        item = next(row for row in value["reads"] if row["read_id"] == "a")
        if kind in ("receipt", "transfer"):
            rows = value[f"{kind}s"]
            rows[:] = [row for row in rows if row[f"{kind}_id"] != item[f"{kind}_id"]]
        else:
            item[kind] = unknown()
    return apply


FACTS = ("necessity", "interface", "dependencies", "receipt", "transfer")


class UnknownTests(ReadsCase):
    def assert_unknown(self, value: Json, reason: str) -> None:
        """Check that the read `a` is unknown and no pair is left."""
        result = self.assess_record(value)
        self.assertEqual(result["unknown"], [{"read_id": "a", "reason": reason}])
        self.assert_no_pair(result, unknown("reads_unknown"))

    def test_first_missing_fact_in_the_fixed_order_is_named(self) -> None:
        for order in ((1, 2), (2, 1)):
            whole = record(read("a", order[0]), read("b", order[1]))
            for missing in itertools.product((False, True), repeat=len(FACTS)):
                if not any(missing):
                    continue
                with self.subTest(order=order, missing=missing):
                    value = copy.deepcopy(whole)
                    for kind in itertools.compress(FACTS, missing):
                        without(kind)(value)
                    self.assert_unknown(value, next(itertools.compress(UNKNOWN_REASONS, missing)))

    def test_receipt_that_does_not_fit_is_missing(self) -> None:
        whole = record(read("a", 1), read("b", 2))
        changes: dict[str, Json] = {"role": {"role": "tester"}, "epoch": {"epoch": 2},
                                    "attempt": {"attempt_id": "attempt-2"},
                                    "path": {"source": pinned("work:docs/guide.md")},
                                    "ID": {"receipt_id": "A-receipt"}}
        for name, change in changes.items():
            with self.subTest(name):
                self.assert_unknown(changed(
                    whole, lambda value: value["receipts"][0].update(change)), "receipt_missing")

    def test_transfer_that_does_not_fit_is_missing(self) -> None:
        whole = record(read("a", 1), read("b", 2))
        for name, change in {"role": {"role": "tester"}, "attempt": {"attempt_id": "attempt-2"},
                             "epoch": {"epoch": 2}, "path": {"path": "work:docs/guide.md"},
                             "start": {"start": 9}, "end": {"end": 51},
                             "digest": {"digest": sha256("other")},
                             "ID": {"transfer_id": "a-transfer "}}.items():
            with self.subTest(name):
                self.assert_unknown(changed(
                    whole, lambda value: value["transfers"][0].update(change)),
                    "transfer_missing")

    def test_read_without_a_receipt_or_transfer_id_is_unknown(self) -> None:
        for field, reason in (("receipt_id", "receipt_missing"),
                              ("transfer_id", "transfer_missing")):
            with self.subTest(field):
                self.assert_unknown(changed(
                    record(read("a", 1), read("b", 2)),
                    lambda value: value["reads"][0].update({field: None})), reason)

    def test_disputed_transfer_is_missing_in_any_order(self) -> None:
        reads = [read("a", 1), read("b", 2)]
        fitting = transfer(reads[0])
        for change in ({"end": 51}, {"digest": sha256("other")}, {"role": "tester"},
                       {"epoch": 2, "observed_at": at(0)}):
            rows = [transfer(reads[1]), fitting, fitting, {**fitting, **change}]
            for ordered in itertools.permutations(rows):
                with self.subTest(change=change):
                    self.assert_unknown(record(*reads, transfers=list(ordered)),
                                        "transfer_missing")

    def test_transfer_that_is_recorded_twice_still_fits(self) -> None:
        reads = [read("a", 1), read("b", 2)]
        rows = [*map(transfer, reads), transfer(reads[0]), transfer(reads[1], observed_at=at(9))]

        self.assertEqual(names(self.assess(*reads, transfers=rows)["pairs"]), [("a", "b")])

    def test_one_transfer_never_proves_two_reads(self) -> None:
        shared = [{**item, "transfer_id": "shared"} for item in matching(2)]
        result = self.assess(*shared)
        self.assert_no_pair(result, unknown("reads_unknown"))
        self.assertEqual(reasons(result["unknown"]),
                         dict.fromkeys(("read-1", "read-2"), "transfer_missing"))

        # The transfer may belong to the read that is required or disputed.
        required = {**shared[0], "necessity": known("resume")}
        result = self.assess(required, shared[1], read("c", 3))
        self.assertEqual((reasons(result["excluded"]), reasons(result["unknown"])),
                         ({"read-1": "resume"}, {"read-2": "transfer_missing"}))
        self.assertEqual(result["pairs"], [])
        disputed = {**shared[0], "transfer_id": "read-1-transfer"}
        for copies in ((shared[0], disputed), (disputed, shared[0])):
            result = self.assess(*copies, shared[1], read("c", 3))
            self.assertEqual((result["conflicting"], reasons(result["unknown"]), result["pairs"]),
                             (["read-1"], {"read-2": "transfer_missing"}, []))

    def test_unknown_read_beside_a_pair_adds_nothing(self) -> None:
        for kind in FACTS:
            for second in (0, 2, 9):
                with self.subTest(kind, second=second):
                    result = self.assess_record(changed(record(
                        *matching(2), read("a", second, elapsed_ms=known(10 ** 6))),
                        without(kind)))
                    self.assertEqual(names(result["pairs"]), [("read-1", "read-2")])
                    self.assertEqual(result["for_review"],
                                     {"excess_bytes": known(40), "elapsed_ms": known(100)})
                    self.assertEqual(list(reasons(result["unknown"])), ["a"])
                    self.assertIn("a", result["replay"]["candidate"])


class ConflictTests(ReadsCase):
    def test_equal_copies_of_a_read_count_once(self) -> None:
        first, second = matching(2)
        reordered = {**second, "dependencies": known([TERMS, STYLE])}
        for ordered in itertools.permutations((first, first, second, reordered)):
            result = self.assess(*ordered)
            self.assertEqual((result["assessed"], names(result["pairs"]), result["conflicting"]),
                             (2, [("read-1", "read-2")], []))
            self.assertEqual(result["for_review"],
                             {"excess_bytes": known(40), "elapsed_ms": known(100)})

    def test_any_difference_under_one_id_is_a_conflict(self) -> None:
        plain = read("a", 1)
        changes: dict[str, Json] = {
            **KEY_CHANGES, "transfer ID": {"transfer_id": "other"}, "receipt ID":
            {"receipt_id": "other"}, "no receipt ID": {"receipt_id": None},
            "interface": {"interface": known("changed")}, "no interface": {"interface": unknown()},
            "necessity": {"necessity": known("resume")}, "elapsed": {"elapsed_ms": known(8)},
            "no elapsed": {"elapsed_ms": unknown()}, "time": {"observed_at": at(0)},
            "form of the time": {"observed_at": at("01.0")}}
        for name, change in changes.items():
            differing = {**plain, **change}
            for copies in ((plain, differing), (differing, plain), (plain, differing, plain),
                           (differing, plain, plain)):
                with self.subTest(name, copies=len(copies)):
                    result = self.assess(*copies)
                    self.assertEqual((result["assessed"], result["conflicting"]), (1, ["a"]))
                    self.assertEqual((result["excluded"], result["unknown"]), ([], []))
                    self.assert_no_pair(result, unknown("reads_unknown"))
                    self.assertEqual(result["replay"]["control"], [])

    def test_different_reasons_for_unknown_facts_are_a_conflict(self) -> None:
        for field in ("dependencies", "interface", "necessity", "elapsed_ms"):
            with self.subTest(field):
                result = self.assess(read("a", 1, **{field: unknown("one")}),
                                     read("a", 1, **{field: unknown("two")}))
                self.assertEqual((result["conflicting"], result["unknown"]), (["a"], []))

    def test_conflicting_read_never_joins_a_group(self) -> None:
        for second in (0, 2, 9):
            copies = [read("x", second), read("x", second, purpose="Other.")]
            for ordered in itertools.permutations([*matching(2), *copies]):
                result = self.assess(*ordered)
                self.assertEqual((names(result["pairs"]), result["conflicting"]),
                                 ([("read-1", "read-2")], ["x"]))
                self.assertEqual(result["for_review"],
                                 {"excess_bytes": known(40), "elapsed_ms": known(100)})

    def test_similar_ids_are_different_reads(self) -> None:
        ids = ("a", "A", "a ", "é", "e\u0301", "1", "01")
        result = self.assess(*(read(name, second) for second, name in enumerate(ids)))

        self.assertEqual((result["assessed"], result["conflicting"]), (len(ids), []))
        self.assertEqual(names(result["pairs"]), [("a", name) for name in ids[1:]])


# All states of the facts of one read: necessity, interface, dependencies, receipt and transfer
STATES = list(itertools.product(("optional", *REQUIRED, None), ("unchanged", "changed", None),
                                *[(True, False)] * 3))


def plain_reason(state: tuple[Any, ...]) -> tuple[str, str] | None:
    """Read the rules again: return the list and the reason that a read belongs to, or None."""
    necessity, interface, dependencies, has_receipt, has_transfer = state
    if necessity not in ("optional", None):
        return "excluded", necessity
    if interface == "changed":
        return "excluded", "changed_interface"
    if necessity is None:
        return "unknown", "necessity_unknown"
    if interface is None:
        return "unknown", "interface_unknown"
    if not dependencies:
        return "unknown", "dependencies_unknown"
    if not has_receipt:
        return "unknown", "receipt_missing"
    return None if has_transfer else ("unknown", "transfer_missing")


class CombinationTests(ReadsCase):
    """Many isolated cases in one record. Each case has files of its own."""

    def setUp(self) -> None:
        super().setUp()
        self.reads: list[Json] = []
        self.receipts: list[Json] = []
        self.transfers: list[Json] = []
        self.rows: dict[str, dict[str, str]] = {"excluded": {}, "unknown": {}}
        self.pairs: list[tuple[str, str]] = []

    def add(self, name: str, state: tuple[Any, ...], second: int, **changes: Any) -> bool:
        """Add a read in a state and return whether it can be a part of a pair."""
        necessity, interface, dependencies, has_receipt, has_transfer = state
        item = read(name, second, **{"dependencies": known([STYLE]), **changes})
        item["necessity"] = known(necessity) if necessity else unknown()
        item["interface"] = known(interface) if interface else unknown()
        if not dependencies:
            item["dependencies"] = unknown()
        self.reads.append(item)
        self.receipts += [receipt(item)] if has_receipt else []
        self.transfers += [transfer(item)] if has_transfer else []
        expected = plain_reason(state)
        if expected is not None:
            self.rows[expected[0]][name] = expected[1]
        return expected is None

    def check(self) -> None:
        result = self.assess(*self.reads, receipts=self.receipts, transfers=self.transfers)

        self.assertCountEqual(names(result["pairs"]), self.pairs)
        for name, rows in self.rows.items():
            self.assertEqual(reasons(result[name]), rows)
        self.assertEqual(result["for_review"], {
            "excess_bytes": known(40 * len(self.pairs)), "elapsed_ms": known(7 * len(self.pairs))})

    def test_only_two_reads_with_all_facts_are_a_pair(self) -> None:
        whole = STATES[0]
        self.assertIsNone(plain_reason(whole))
        cases = [*((whole, state) for state in STATES), *((state, whole) for state in STATES[1:]),
                 *((state, state) for state in STATES[1:]),
                 # Neighbors in the list differ in one fact or in several.
                 *itertools.pairwise(STATES)]
        for number, (one, other) in enumerate(cases):
            path = f"root:{number}.md"
            fits = [self.add(f"{number}-1", one, 1, path=path),
                    self.add(f"{number}-2", other, 2, path=path)]
            if all(fits):
                self.pairs.append((f"{number}-1", f"{number}-2"))

        self.check()
        self.assertEqual(len(self.pairs), 1)

    def test_state_and_key_change_together_never_give_a_pair(self) -> None:
        for number, (state, (field, change)) in enumerate(itertools.product(
                STATES, [("none", {}), *((name, KEY_CHANGES[name]) for name in KEY_FIELDS)])):
            path = f"root:{number}.md"
            self.add(f"{number}-1", STATES[0], 1, path=path)
            changes = {"path": path, **change}
            if field == "path":
                changes["path"] = f"work:{number}.md"
            fits = self.add(f"{number}-2", state, 2, **changes)
            if fits and field == "none":
                self.pairs.append((f"{number}-1", f"{number}-2"))

        self.check()
        self.assertEqual(len(self.pairs), 1)

    def test_every_set_of_different_key_fields_prevents_a_pair(self) -> None:
        for number, chosen in enumerate(itertools.product((False, True), repeat=len(KEY_FIELDS))):
            path = f"root:{number}.md"
            self.add(f"{number}-1", STATES[0], 1, path=path)
            changes: Json = {"path": path}
            for field in itertools.compress(KEY_FIELDS, chosen):
                changes.update({"path": f"work:{number}.md"} if field == "path"
                               else KEY_CHANGES[field])
            self.add(f"{number}-2", STATES[0], 2, **changes)
            if not any(chosen):
                self.pairs.append((f"{number}-1", f"{number}-2"))

        self.check()
        self.assertEqual(len(self.pairs), 1)


def mixed() -> Json:
    """Return a record that fills every part of a result."""
    reads = [*matching(3), read("resumed", 4, necessity=known("resume")),
             read("interface", 5, interface=known("changed")),
             read("unclear", 6, necessity=unknown()), read("lost", 7, receipt_id=None),
             read("double", 8), read("double", 8, purpose="Other."),
             read("broken", 9), read("broken", 9, epoch=2)]
    return record(*reads)


class ResultTests(ReadsCase):
    def test_result_has_exactly_the_agreed_fields(self) -> None:
        for value in (record(), record(*matching(1)), record(*matching(3)), mixed()):
            result = self.assess_record(value)
            self.assertEqual(set(result), RESULT_FIELDS)
            self.assertEqual(set(result["for_review"]), {"excess_bytes", "elapsed_ms"})
            self.assertEqual(set(result["replay"]), {"control", "candidate"})
            for row in result["pairs"]:
                self.assertEqual(set(row), {"first", "repeat", "worker", "role", "attempt_id",
                                            "epoch", "bytes", "elapsed_ms"})
            for row in result["excluded"] + result["unknown"]:
                self.assertEqual(set(row), {"read_id", "reason"})
            for total in result["for_review"].values():
                self.assertEqual(set(total), {"value", "reason"})
                self.assertNotEqual(total["value"] is None, total["reason"] is None)

    def test_every_part_of_the_result_is_filled_from_its_own_reads(self) -> None:
        value = mixed()

        result = self.assess_record(value)

        self.assertEqual({name: result[name] for name in (
            "schema_version", "kind", "project_id", "task_id", "record_id", "revision",
            "measurements")}, {
                "schema_version": 1, "kind": "context_reads_result",
                "project_id": "sample-project", "task_id": "sample-task", "record_id": "reads-1",
                "revision": 3, "measurements": value["measurements"]})
        self.assertEqual(result["assessed"], 9)
        self.assertEqual(names(result["pairs"]), [("read-1", "read-2"), ("read-1", "read-3")])
        self.assertEqual(result["excluded"], [
            {"read_id": "interface", "reason": "changed_interface"},
            {"read_id": "resumed", "reason": "resume"}])
        self.assertEqual(result["unknown"], [
            {"read_id": "lost", "reason": "receipt_missing"},
            {"read_id": "unclear", "reason": "necessity_unknown"}])
        self.assertEqual(result["conflicting"], ["broken", "double"])
        self.assertEqual(result["replay"], {
            "control": ["read-1", "read-2", "read-3", "resumed", "interface", "unclear", "lost"],
            "candidate": ["read-1", "resumed", "interface", "unclear", "lost"]})
        self.assertEqual(result["for_review"],
                         {"excess_bytes": known(80), "elapsed_ms": known(1100)})

    def test_measurements_are_returned_and_decide_nothing(self) -> None:
        value = record(*matching(3))
        plain = self.assess_record(value)
        for change in ({"coverage": unknown("not_measured")}, {"duration_ms": unknown("clock")},
                       {"duration_ms": known(0)}, {"expense_ids": []}, {"reason": "Other."},
                       {"expense_ids": ["b", "a", "A"]}):
            with self.subTest(change=change):
                measurements = {**value["measurements"], **change}
                result = self.assess_record({**value, "measurements": measurements})
                self.assertEqual(result["measurements"], measurements)
                self.assertEqual({**result, "measurements": None, "input_digest": None},
                                 {**plain, "measurements": None, "input_digest": None})

    def test_order_of_records_does_not_change_the_result(self) -> None:
        value = mixed()
        expected = self.assess_record(value)
        for name in ("reads", "receipts", "transfers"):
            rows = value[name]
            for ordered in (rows[::-1], *(rows[shift:] + rows[:shift]
                                          for shift in range(1, len(rows)))):
                with self.subTest(name):
                    self.assertEqual(self.assess_record({**value, name: ordered}), expected)
        for item in value["reads"]:
            item["dependencies"]["value"].reverse()
        self.assertEqual(self.assess_record(value), expected)

    def test_equal_input_gives_an_equal_result_and_stays_unchanged(self) -> None:
        value = mixed()
        value["reads"].reverse()
        before = encode(value)

        first = self.assess_record(value)

        self.assertEqual(self.assess_record(value), first)
        self.assertEqual(encode(value), before)

    def test_result_shares_no_part_with_the_input(self) -> None:
        def parts(value: Any) -> Iterator[int]:
            if isinstance(value, (dict, list)):
                yield id(value)
                for part in value.values() if isinstance(value, dict) else value:
                    yield from parts(part)

        value = mixed()
        result = self.assess_record(value)

        self.assertEqual(set(parts(result)) & set(parts(value)), set())

    def test_input_digest_names_the_canonical_input(self) -> None:
        value = mixed()
        digest = self.assess_record(value)["input_digest"]
        ordered = copy.deepcopy(value)
        for item in ordered["reads"]:
            item["dependencies"]["value"].sort(key=encode)
        for name in ("reads", "receipts", "transfers"):
            ordered[name].sort(key=encode)
        self.assertEqual(digest, hashlib.sha256(encode(ordered)).hexdigest())

        changes: list[Change] = [
            lambda value: value.update(record_id="reads-2"),
            lambda value: value.update(revision=4),
            lambda value: value["reads"][0].update(purpose="Other."),
            lambda value: value["receipts"][0].update(phase="review"),
            lambda value: value["transfers"][0].update(observed_at=at(9)),
            lambda value: value["measurements"].update(reason="Other."),
            lambda value: value["measurements"]["expense_ids"].reverse()]
        digests = {self.assess_record(changed(value, change))["input_digest"]
                   for change in changes}
        self.assertEqual(len(digests | {digest}), len(changes) + 1)

    def test_assessment_opens_no_file(self) -> None:
        value = mixed()
        with (mock.patch("builtins.open", side_effect=AssertionError("opened a file")),
              mock.patch("io.open", side_effect=AssertionError("opened a file")),
              mock.patch("os.open", side_effect=AssertionError("opened a file"))):
            self.assertEqual(len(self.assess_record(value)["pairs"]), 2)


class InputTests(ReadsCase):
    def assert_refused(self, value: Any) -> None:
        with self.assertRaises(ValueError):
            diagnosis.assess_reads(value)

    def test_every_field_is_required_and_no_other_is_accepted(self) -> None:
        whole = record(*matching(1))
        places: dict[str, Callable[[Json], Json]] = {
            "record": lambda value: value, "read": lambda value: value["reads"][0],
            "authority": lambda value: value["reads"][0]["authority"],
            "dependency": lambda value: value["reads"][0]["dependencies"]["value"][0],
            **{name: lambda value, name=name: value["reads"][0][name]
               for name in ("dependencies", "interface", "necessity", "elapsed_ms")},
            "receipt": lambda value: value["receipts"][0],
            "receipt source": lambda value: value["receipts"][0]["source"],
            "transfer": lambda value: value["transfers"][0],
            "measurements": lambda value: value["measurements"],
            "coverage": lambda value: value["measurements"]["coverage"],
            "duration": lambda value: value["measurements"]["duration_ms"]}
        for name, place in places.items():
            for field in place(whole):
                with self.subTest(name, missing=field):
                    value = copy.deepcopy(whole)
                    del place(value)[field]
                    self.assert_refused(value)
            with self.subTest(name, additional=True):
                value = copy.deepcopy(whole)
                place(value)["note"] = MARKER
                self.assert_refused(value)

    def test_one_unsupported_value_refuses_the_record(self) -> None:
        texts = ("", " ", 1, True, "two\nlines", "\0", "\x7f", "\ud800", ["a"], {})
        paths = ("docs/guide.md", "home:guide.md", "packet:guide.md", "root:", "root:/guide.md",
                 "root:../guide.md", "root:docs/./guide.md", "root:a//b", "root:a\n", None, 1, [])
        digests = ("", "0" * 63, "AB" * 32, "0" * 65, None, 0)
        positive = (0, -1, "1", None, True, 1.0, float("nan"), 10 ** 5000)
        counters = (-1, "1", None, True, 1.0, float("inf"), MAX_COUNTER + 1, 10 ** 5000)
        times = ("2026-01-31", "2026-01-31T00:00:00", "2026-13-31T00:00:00Z",
                 "2026-01-31T00:00:00+00:00", None, 1)
        observations = (None, "optional", [], {}, {"value": None, "reason": None},
                        {"value": "optional", "reason": "known"}, unknown(""), unknown(" "),
                        {"value": None, "reason": 1}, known(""), known(1), known(True), known({}),
                        known(1.5))

        def top(name: str) -> Callable[[Any], Change]:
            return lambda bad: lambda value: value.update({name: bad})

        def inside(rows: str, name: str) -> Callable[[Any], Change]:
            return lambda bad: lambda value: value[rows][0].update({name: bad})

        def measured(name: str) -> Callable[[Any], Change]:
            return lambda bad: lambda value: value["measurements"].update({name: bad})

        grant = {"path": GUIDE, "digest": sha256("grant")}
        cases: list[tuple[str, Iterable[Any], Callable[[Any], Change]]] = [
            ("version", (0, 2, "1", True, 1.0, None), top("schema_version")),
            ("kind", ("context_boundary", "context_reads_result", "", None, []), top("kind")),
            ("revision", positive, top("revision")),
            *((name, (*texts, None), top(name)) for name in ("project_id", "task_id",
                                                             "record_id")),
            *((name, (None, {}, "", (), [None], ["a"], [[]]), top(name))
              for name in ("reads", "receipts", "transfers")),
            *((name, (*texts, None), inside("reads", name))
              for name in ("read_id", "worker", "role", "attempt_id", "purpose")),
            *((name, texts, inside("reads", name)) for name in ("receipt_id", "transfer_id")),
            ("read epoch", positive, inside("reads", "epoch")),
            ("read start", (*counters, 51), inside("reads", "start")),
            ("read end", (*counters, 9), inside("reads", "end")),
            ("read path", paths, inside("reads", "path")),
            ("read digest", digests, inside("reads", "digest")),
            ("read time", times, inside("reads", "observed_at")),
            ("authority", (None, GUIDE, {}, [], pinned(GUIDE), {**grant, "digest": None},
                           *({**grant, "path": path} for path in paths)),
             inside("reads", "authority")),
            ("necessity", (*observations, known("Optional"), known("optional "),
                           known(["optional"]), known("unchanged"), known(None)),
             inside("reads", "necessity")),
            ("interface", (*observations, known("optional"), known("Changed"),
                           known(["unchanged"])), inside("reads", "interface")),
            ("dependencies", (*observations, [STYLE], known(STYLE), known([None]),
                              known([GUIDE]), known([{**STYLE, "digest": None}]),
                              known([{**STYLE, "heading": "Style"}]),
                              known([{**STYLE, "heading": ["# Style"]}]),
                              *(known([{**STYLE, "path": path}]) for path in paths),
                              known([STYLE, STYLE]),
                              known([STYLE, {**STYLE, "digest": sha256("other")}])),
             inside("reads", "dependencies")),
            ("elapsed", (None, 1, {}, unknown(""), {"value": 1, "reason": "known"},
                         *(known(bad) for bad in counters if bad is not None)),
             inside("reads", "elapsed_ms")),
            ("receipt ID", (*texts, None), inside("receipts", "receipt_id")),
            ("receipt phase", ("execution", None), inside("receipts", "phase")),
            ("receipt epoch", positive, inside("receipts", "epoch")),
            ("receipt source", (None, GUIDE, pinned("packet:a.md")), inside("receipts", "source")),
            ("receipt time", times, inside("receipts", "observed_at")),
            ("transfer ID", (*texts, None), inside("transfers", "transfer_id")),
            ("transfer epoch", positive, inside("transfers", "epoch")),
            ("transfer path", paths, inside("transfers", "path")),
            ("transfer start", (-1, 51, None, True, "1"), inside("transfers", "start")),
            ("transfer digest", digests, inside("transfers", "digest")),
            ("transfer time", times, inside("transfers", "observed_at")),
            ("measurements", (None, [], {}, "text"), top("measurements")),
            ("reason", (*texts, None), measured("reason")),
            ("coverage", (None, "one phase", {"value": None, "reason": None}, unknown(""),
                          {"value": "one phase", "reason": "known"},
                          *map(known, texts)), measured("coverage")),
            ("duration", (None, 1, unknown(""), {"value": 1, "reason": "known"},
                          *(known(bad) for bad in counters if bad is not None)),
             measured("duration_ms")),
            ("expenses", (None, "expense-1", {}, [None], [""], [1], [["a"]],
                          ["expense-1", "expense-1"]), measured("expense_ids"))]
        whole = record(*matching(1))
        self.assess_record(whole)
        for name, values, change in cases:
            for number, bad in enumerate(values):
                with self.subTest(name, number=number):
                    self.assert_refused(changed(whole, change(bad)))

    def test_bad_read_is_refused_wherever_it_stands(self) -> None:
        for position in range(3):
            for change in ({"epoch": 0}, {"necessity": known("other")}, {"end": 9}):
                with self.subTest(position=position, change=change):
                    self.assert_refused(changed(
                        record(*matching(3)),
                        lambda value: value["reads"][position].update(change)))

    def test_repeated_receipt_id_refuses_the_record(self) -> None:
        value = record(*matching(2))
        for change in ({}, {"epoch": 2}):
            with self.subTest(change=change):
                self.assert_refused({**value, "receipts": [
                    *value["receipts"], {**value["receipts"][0], **change}]})

    def test_foreign_types_and_deep_nesting_give_only_a_value_error(self) -> None:
        def nest(depth: int) -> list[Any]:
            value: list[Any] = []
            for _ in range(depth):
                value = [value]
            return value

        def places(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
            if path:
                yield path
            if isinstance(value, (dict, list)):
                for name, part in value.items() if isinstance(value, dict) else enumerate(value):
                    yield from places(part, (*path, name))

        whole = record(*matching(1))
        nested = [nest(depth) for depth in (400, 100_000)]
        makers: dict[str, Callable[[Any], Any]] = {
            "nested": lambda old: nested[0], "deeply nested": lambda old: nested[1],
            "generator": lambda old: (part for part in ()), "set": lambda old: {1},
            "bytes": lambda old: b"text", "tuple": lambda old: (old,),
            "list as tuple": lambda old: tuple(old) if isinstance(old, list) else (),
            "number as key": lambda old: {**old, 1: MARKER} if isinstance(old, dict) else {1: 1},
            "tuple as key": lambda old: {(1, 2): old}, "not a number": lambda old: float("nan"),
            "text that UTF-8 cannot encode": lambda old: "\ud800",
            "key that UTF-8 cannot encode": lambda old: {"\ud800": old}}
        try:
            for path in list(places(whole)):
                *outer, last = path
                holder = functools.reduce(lambda part, key: part[key], outer, whole)
                old = holder[last]
                for name, make in makers.items():
                    with self.subTest(name, path=path):
                        holder[last] = make(old)
                        # No context manager, because it would keep and print the nested value.
                        try:
                            diagnosis.assess_reads(whole)
                        except ValueError:
                            continue
                        finally:
                            holder[last] = old
                        self.fail("the value was accepted")
            self.assess_record(whole)  # The restored record is still valid
            for value in (*nested, (part for part in ()), {1: 1}, tuple(whole.items()), None,
                          "record", {1}):
                try:
                    diagnosis.assess_reads(value)
                except ValueError:
                    continue
                self.fail("the record was accepted")
        finally:
            for value in nested:  # Release it step by step, because that needs the stack
                while value:
                    value = value.pop()

    def test_refusal_does_not_repeat_the_refused_value(self) -> None:
        whole = record(*matching(1))
        for name, change in {
                "kind": lambda value: value.update(kind=MARKER),
                "additional field": lambda value: value.update({MARKER: 1}),
                "necessity": lambda value: value["reads"][0].update(necessity=known(MARKER)),
                "interface": lambda value: value["reads"][0].update(interface=known(MARKER)),
                "path": lambda value: value["reads"][0].update(path=MARKER),
                "digest": lambda value: value["reads"][0].update(digest=MARKER),
                "receipt phase": lambda value: value["receipts"][0].update(phase=MARKER),
                "duration": lambda value: value["measurements"].update(
                    duration_ms=known(MARKER))}.items():
            with self.subTest(name):
                with self.assertRaises(ValueError) as caught:
                    diagnosis.assess_reads(changed(whole, change))

                self.assertNotIn(MARKER, str(caught.exception))


# The command of the packet helper with real files

class CommandTests(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        if not hasattr(packets, "MODULE_COMMANDS"):
            self.fail("the packet helper has no table MODULE_COMMANDS and no command reads")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        environment = mock.patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop("ORCHESTRAIL_CONTEXT_PACKETS", None)
        # Without this control a command that refuses everything would pass the refusal tests.
        self.assertEqual(self.command(encode(record(*matching(2))))[0], 0)

    def run_helper(self, *arguments: str, helper: Any = None) -> tuple[int, bytes, str]:
        output, errors = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = (helper or packets).main(list(arguments))
        output.flush()
        return code, output.buffer.getvalue(), errors.getvalue()

    def command(self, content: bytes, helper: Any = None) -> tuple[int, bytes, str]:
        """Run the command on the exact bytes of an input file and require that none changed."""
        path = self.directory / "input.json"
        path.write_bytes(content)
        before = self.snapshot()
        outcome = self.run_helper("reads", "--input", str(path), helper=helper)
        self.assertEqual(self.snapshot(), before)
        return outcome

    def snapshot(self) -> dict[str, tuple[bytes, int]]:
        return {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
                for path in self.directory.rglob("*") if path.is_file()}

    def assert_refused(self, outcome: tuple[int, bytes, str], code: int, error: str) -> None:
        empty = dict.fromkeys(("verdict", "action", "kind", "path", "digest", "parts", "sources",
                               "source_bytes", "bytes", "line", "ordering"))
        self.assertEqual((outcome[0], json.loads(outcome[1])), (code, {
            **empty, "schema_version": 1, "command": "reads", "status": "error", "error": error,
            "reasons": [{"reason": error, "label": None}]}), msg=outcome[2])
        self.assertRegex(outcome[2], rf"\Acontext-pack: {error}: [^\n]+\n\Z")
        self.assertNotIn(MARKER, outcome[2])

    def test_closed_standard_output_gives_code_3_without_a_traceback(self) -> None:
        path = self.directory / "input.json"
        path.write_bytes(encode(record(*matching(2))))
        command = [sys.executable, "-I", "-B", str(ROOT / "scripts/context-pack.py"), "reads",
                   "--input", str(path)]
        reader, writer = os.pipe()
        os.close(reader)
        self.addCleanup(os.close, writer)
        closing = ["sh", "-c", '"$@" >&-', "sh", *command]
        for name, started, output in (("no reader", command, writer), ("closed", closing, None)):
            with self.subTest(name):
                done = subprocess.run(started, stdout=output, stderr=subprocess.PIPE)
                self.assertEqual(done.returncode, 3, msg=done.stderr)
                self.assertRegex(done.stderr, rb"\Acontext-pack: io-error: \w+\n\Z")
        with self.subTest("no reader of either stream"):
            self.assertEqual(subprocess.run(command, stdout=writer, stderr=writer).returncode, 3)
        with self.subTest("a refusal without a reader"):
            path.write_bytes(b"{")
            done = subprocess.run(command, stdout=writer, stderr=subprocess.PIPE)
            self.assertEqual(done.returncode, 3)
            self.assertNotIn(b"Traceback", done.stderr)

    def test_three_optional_reads_and_a_continuation_give_two_candidates(self) -> None:
        value = record(*matching(3), read("read-4", 4, necessity=known("resume")))

        code, printed, errors = self.command(encode(value))

        result = json.loads(printed)
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(names(result["pairs"]), [("read-1", "read-2"), ("read-1", "read-3")])
        self.assertEqual(reasons(result["excluded"]), {"read-4": "resume"})
        self.assertEqual(result["replay"]["candidate"], ["read-1", "read-4"])
        self.assertEqual(result["for_review"]["excess_bytes"], known(80))

    def test_printed_record_equals_the_direct_call(self) -> None:
        for name, value in {
                "pairs": record(*matching(3)), "nothing": record(),
                "unknown": record(*matching(2), read("read-3", 3, necessity=unknown())),
                "conflict": record(*matching(2), read("read-2", 2, end=51)),
                "Unicode": record(*(read(f"read-{number}", number, purpose="Résumé → 🧾")
                                    for number in (1, 2)))}.items():
            with self.subTest(name):
                self.assertEqual(self.command(encode(value)), (
                    0, encode(diagnosis.assess_reads(value)) + b"\n", ""))

    def test_malformed_record_is_refused_without_its_values(self) -> None:
        whole = record(*matching(2))
        for name, value in {
                "no record": [MARKER], "additional field": {**whole, MARKER: 1},
                "other version": {**whole, "schema_version": MARKER},
                "path": changed(whole, lambda value: value["reads"][0].update(path=MARKER)),
                "necessity": changed(whole, lambda value: value["reads"][0].update(
                    necessity=known(MARKER))),
                "receipt": changed(whole, lambda value: value["receipts"][0].update(phase=MARKER)),
                "duration": changed(whole, lambda value: value["measurements"].update(
                    duration_ms=known(MARKER)))}.items():
            with self.subTest(name):
                self.assert_refused(self.command(encode(value)), 2, "invalid-input")

    def test_unusable_document_is_refused_without_its_content(self) -> None:
        valid = encode(record(*matching(2)))
        for name, content in {
                "empty": b"", "no JSON": MARKER.encode(), "not UTF-8": b"\xff" + valid,
                "repeated key": valid[:-1] + f',"{MARKER}":1,"{MARKER}":2}}'.encode(),
                "not a number": valid.replace(b'"revision":3', b'"revision":NaN'),
                "very long number": valid.replace(b'"revision":3', b'"revision":' + b"1" * 5000),
                "no Unicode text": valid.replace(b'"sample-task"', b'"\\ud800"', 1),
                "nested value": valid.replace(b'"revision":3', b'"revision":' + b"[" * 100_000
                                              + b"]" * 100_000),
                "too large": valid.ljust(16 * 1024 * 1024 + 1)}.items():
            with self.subTest(name):
                self.assertNotEqual(content, valid)
                self.assert_refused(self.command(content), 2, "invalid-input")
        self.assert_refused(self.run_helper("reads", "--input", str(self.directory / MARKER)), 2,
                            "invalid-input")

    def test_wrong_option_is_refused_without_its_value(self) -> None:
        path = str(self.directory / "input.json")
        for arguments in ((), ("--input", path, "--root", MARKER), ("--input", path, MARKER)):
            with self.subTest(arguments):
                self.assert_refused(self.run_helper("reads", *arguments), 2, "usage")

    def test_missing_module_is_unavailable(self) -> None:
        scripts = self.directory / "scripts"
        scripts.mkdir()
        for name in (HELPER.name, "obligation_coverage.py", "usage_telemetry_contract.py"):
            shutil.copy(ROOT / "scripts" / name, scripts)
        with mock.patch.dict(sys.modules):
            helper = load_module(scripts / HELPER.name)

            self.assert_refused(self.command(encode(record()), helper), 3, "module-unavailable")
            (scripts / MODULE.name).write_text(
                f"def assess_reads(_):\n    raise KeyError('{MARKER}')\n")
            self.assert_refused(self.command(encode(record()), helper), 3, "internal-error")

    def test_switch_disables_the_command_before_it_reads_anything(self) -> None:
        absent = str(self.directory / "absent.json")
        for value in ("off", "yes"):
            with self.subTest(value=value):
                with mock.patch.dict(os.environ, ORCHESTRAIL_CONTEXT_PACKETS=value):
                    self.assert_refused(self.run_helper("reads", "--input", absent), 4, "disabled")
        with mock.patch.dict(os.environ, ORCHESTRAIL_CONTEXT_PACKETS="on"):
            self.assertEqual(self.command(encode(record()))[0], 0)


if __name__ == "__main__":
    unittest.main()
