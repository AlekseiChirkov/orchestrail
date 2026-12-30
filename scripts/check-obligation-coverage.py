#!/usr/bin/env python3
"""Offline checks for the coverage of role and phase obligations."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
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
import shlex
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
from types import MappingProxyType
from typing import Any
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/obligation_coverage.py"
ENGINE = ROOT / "scripts/measure-context.py"
Json = dict[str, Any]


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


coverage: Any = load_module(MODULE)
engine: Any = load_module(ENGINE)

TESTING = "root:rules/testing.md"
STYLE = "root:rules/style.md"
REVIEWING = "root:rules/reviewing.md"
WAIVER = "task:waiver.md"
OUTSIDE = "work:private/notes.md"
FILES = {
    TESTING: ("# Testing\n\n## Evidence\n\nKeep every résumé of a run.\n\n"
              "## Limits\n\n### Scope\n\nNever skip a check.\n\n"
              "## Review\n\n### Scope\n\nReview the whole change.\n").encode(),
    STYLE: b"# Style\n\n## Names\n\nUse whole words.\n",
    REVIEWING: b"# Reviewing\n\n## Verdict\n\nState one verdict.\n",
    WAIVER: b"# Waiver\n\nThis change has no published page.\n",
    OUTSIDE: b"# Notes\n\n## Evidence\n\nPrivate.\n",
}
CONDITION = "task.tests == required"


@functools.cache
def find_section(raw: bytes, heading: str) -> tuple[Any, ...]:
    matches = engine.resolve_sections(raw.decode(), heading)
    if len(matches) != 1:
        return ("repeated" if matches else "missing",)
    found = matches[0]
    start = len(engine.region_bytes(raw, (1, found.start - 1)))
    return "found", engine.region_bytes(raw, (found.start, found.end)), start


class MemoryReader:
    """A source reader over bytes in memory that records every request."""

    def __init__(self, files: Mapping[str, bytes] = FILES, *, unavailable: Iterable[str] = (),
                 loads: Mapping[str, list[tuple[str, str | None]]] | None = None) -> None:
        self.files = dict(files)
        self.unavailable = set(unavailable)
        self.declared = loads or {}
        self.section_calls: list[tuple[str, str | None]] = []
        self.load_calls: list[tuple[str, str, Json]] = []

    def section(self, path: str, heading: str | None) -> Json:
        self.section_calls.append((path, heading))
        if path in self.unavailable:
            return self.answer("unavailable")
        if path not in self.files:
            return self.answer("missing")
        raw = self.files[path]
        if heading is None:
            return self.answer("found", raw, 0)
        return self.answer(*find_section(raw, heading))

    @staticmethod
    def answer(status: str, content: bytes | None = None, start: int = 0) -> Json:
        if content is None:
            return {"status": status, "digest": None, "start": None, "end": None}
        return {"status": status, "digest": sha256(content), "start": start,
                "end": start + len(content)}

    def range_digest(self, path: str, start: int, end: int) -> str | None:
        raw = self.files.get(path)
        if raw is None or path in self.unavailable or not 0 <= start <= end <= len(raw):
            return None
        return sha256(raw[start:end])

    def loads(self, workflow: str, harness: str, features: Mapping[str, str]) -> list[Json]:
        self.load_calls.append((workflow, harness, dict(features)))
        return [{"path": path, "condition": condition,
                 "result": True if condition is None
                 else engine.evaluate_condition(condition, features)}
                for path, condition in self.declared.get(workflow, [])]


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_observed") -> Json:
    return {"value": None, "reason": reason}


def reference(path: str, heading: str | None = None) -> Json:
    return {"path": path, "heading": heading}


def pinned(path: str, content: bytes) -> Json:
    return {**reference(path), "digest": sha256(content)}


def obligation(obligation_id: str = "keep-evidence", *, role: str = "implementer",
               phase: str = "implementation", path: str = TESTING,
               heading: str | None = "## Evidence", condition: str | None = None,
               proof: str = "check", interfaces: Iterable[str] = (),
               depends_on: Iterable[Json] = ()) -> Json:
    return {"obligation_id": obligation_id, "role": role, "phase": phase,
            "source": reference(path, heading), "condition": condition, "proof": proof,
            "interfaces": list(interfaces), "depends_on": list(depends_on), "surfaces": []}


def scope(role: str = "implementer", phase: str = "implementation", *,
          workflow: str = "implement", authorized: Iterable[str] = (TESTING, STYLE, WAIVER)) -> Json:
    release = {"policy": "policy-1", "release": "release-1", "model": "model-a"}
    return {"role": role, "phase": phase, "attempt_id": f"{role}-{phase}-1", "epoch": 1,
            "actor": f"{role}-a", "workflow": workflow, "harness": "claude",
            "authorized_paths": list(authorized), "pin": {**release, "sources": []},
            "effective": {**release, "revoked": []}}


def reviewer_scope() -> Json:
    return scope("reviewer", "review", workflow="review", authorized=(TESTING, STYLE, REVIEWING))


def waiver(obligation_id: str = "keep-evidence", *, path: str = WAIVER,
           content: bytes = FILES[WAIVER]) -> Json:
    return {"waiver_id": "waiver-1", "role": "implementer", "phase": "implementation",
            "obligation_id": obligation_id, "nonapplicability": "No page is published.",
            "authority": pinned(path, content)}


def author(*obligations: Json) -> Json:
    return {"actor": "implementer-a", "shared_at": "2026-01-02T00:00:00Z",
            "obligations": list(obligations)}


def review(*obligations: Json) -> Json:
    def canonical(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    ordered = sorted(obligations, key=canonical)
    return {"actor": "reviewer-a", "sealed_at": "2026-01-01T00:00:00Z",
            "work_started_at": "2026-01-01T12:00:00Z", "assignment_id": "assignment-1",
            "revisions": ["revision-1"], "digest": sha256(canonical(ordered).encode()),
            "obligations": list(obligations)}


def coverage_input(*obligations: Json, **changes: Any) -> Json:
    """Build a valid input whose author list holds the given obligations."""
    return {"schema_version": 1, "kind": "coverage_input", "project_id": "project-a",
            "task_id": "task-a", "record_id": "record-a", "revision": 1,
            "cutoff": "2026-01-03T00:00:00Z", "delivered_revision": unknown(),
            "action": {"action_id": "action-1", "boundary": "entry", "role": "implementer",
                       "phase": "implementation", "purpose": "ordinary", "authority": None,
                       "remaining_reservation": None},
            "scopes": [scope()], "features": {}, "author": author(*obligations), "review": None,
            "interfaces": [], "changes": [], "receipts": [], "transfer_observation": unknown(),
            "transfers": [], "evidence": [], "waivers": [], "measurements": {}, **changes}


class CoverageCase(unittest.TestCase):
    def setUp(self) -> None:
        if coverage is None:
            self.fail("scripts/obligation_coverage.py does not exist")

    def build(self, record: Json, reader: MemoryReader | None = None) -> Json:
        return coverage.build_map(record, reader or MemoryReader(), engine.evaluate_condition)

    def ids(self, result: Json, name: str) -> list[str]:
        return [row["obligation_id"] for row in result[name]]

    def only(self, result: Json, name: str) -> Json:
        self.assertEqual(len(result[name]), 1, msg=f"{name}={result[name]!r}")
        return result[name][0]

    def assert_only_conflicting(self, result: Json, reason: str, claims: int = 2) -> None:
        self.assertEqual(self.ids(result, "conflicting"), ["keep-evidence"] * claims)
        self.assertEqual([row["reasons"] for row in result["conflicting"]], [[reason]] * claims)
        for name in ("expected", "unresolved", "excluded"):
            self.assertNotIn("keep-evidence", self.ids(result, name))


class OwnershipTests(CoverageCase):
    def test_two_owner_sections_in_one_list_reject_both_claims(self) -> None:
        result = self.build(coverage_input(
            obligation(), obligation(path=STYLE, heading="## Names")))

        self.assert_only_conflicting(result, "owner_conflict")
        self.assertCountEqual([row["source"] for row in result["conflicting"]],
                              [reference(TESTING, "## Evidence"), reference(STYLE, "## Names")])

    def test_author_and_review_owners_that_differ_reject_both_claims(self) -> None:
        result = self.build(coverage_input(
            obligation(), review=review(obligation(path=STYLE, heading="## Names"))))

        self.assert_only_conflicting(result, "owner_conflict")
        self.assertEqual({row["source"]["path"]: row["origins"] for row in result["conflicting"]},
                         {TESTING: ["author"], STYLE: ["review"]})

    def test_owners_that_differ_between_roles_reject_every_claim(self) -> None:
        reviewer = obligation(role="reviewer", phase="review", path=REVIEWING, heading="## Verdict")

        result = self.build(coverage_input(obligation(), reviewer,
                                           scopes=[scope(), reviewer_scope()]))

        self.assert_only_conflicting(result, "owner_conflict")

    def test_removing_one_claim_makes_the_remaining_owner_valid(self) -> None:
        for claim in (obligation(), obligation(path=STYLE, heading="## Names")):
            with self.subTest(claim["source"]["path"]):
                result = self.build(coverage_input(claim))

                self.assertEqual(self.only(result, "expected")["source"], claim["source"])
                self.assertEqual((result["conflicting"], result["unresolved"]), ([], []))

    def test_different_conditions_reject_both_claims_even_when_one_is_false(self) -> None:
        result = self.build(coverage_input(
            obligation(), review=review(obligation(condition=CONDITION)),
            features={"task.tests": known("absent")}))

        self.assert_only_conflicting(result, "condition_conflict")

    def test_different_proof_kinds_reject_both_claims(self) -> None:
        result = self.build(coverage_input(
            obligation(proof="reading"), review=review(obligation(proof="decision"))))

        self.assert_only_conflicting(result, "proof_conflict")

    def test_waiver_does_not_settle_a_conflict(self) -> None:
        result = self.build(coverage_input(
            obligation(), obligation(path=STYLE, heading="## Names"), waivers=[waiver()]))

        self.assert_only_conflicting(result, "owner_conflict")

    def test_load_with_a_condition_of_its_own_in_each_workflow_is_no_conflict(self) -> None:
        reader = MemoryReader(loads={"implement": [(STYLE, CONDITION)], "review": [(STYLE, None)]})

        result = self.build(coverage_input(scopes=[scope(), reviewer_scope()]), reader)

        self.assertEqual({row["role"]: row["condition_result"] for row in result["expected"]},
                         {"implementer": "unknown", "reviewer": "true"})
        self.assertEqual(result["conflicting"], [])


class ConditionTests(CoverageCase):
    def load_map(self, features: Json) -> Json:
        reader = MemoryReader(loads={"implement": [(STYLE, CONDITION)]})
        return self.build(coverage_input(features=features), reader)

    def test_load_with_an_unknown_feature_stays_expected_with_its_expression(self) -> None:
        for name, features in (("absent", {}), ("unobserved", {"task.tests": unknown()})):
            with self.subTest(name):
                result = self.load_map(features)

                row = self.only(result, "expected")
                self.assertEqual(row["obligation_id"], f"load:{STYLE}")
                self.assertEqual((row["condition"], row["condition_result"]),
                                 (CONDITION, "unknown"))
                self.assertEqual(result["excluded"], [])

    def test_load_with_a_true_condition_is_expected(self) -> None:
        row = self.only(self.load_map({"task.tests": known("required")}), "expected")

        self.assertEqual(row["condition_result"], "true")

    def test_load_with_a_known_false_feature_is_excluded_with_its_reason(self) -> None:
        result = self.load_map({"task.tests": known("absent")})

        row = self.only(result, "excluded")
        self.assertEqual((row["obligation_id"], row["condition"], row["condition_result"],
                          row["reason"], row["waiver"]),
                         (f"load:{STYLE}", CONDITION, "false", "condition_false", None))
        self.assertEqual(result["expected"], [])

    def test_listed_conditions_follow_the_same_three_results(self) -> None:
        for features, name, outcome in (({}, "expected", "unknown"),
                                        ({"task.tests": known("required")}, "expected", "true"),
                                        ({"task.tests": known("absent")}, "excluded", "false")):
            with self.subTest(outcome):
                result = self.build(coverage_input(obligation(condition=CONDITION),
                                                   features=features))

                self.assertEqual(self.only(result, name)["condition_result"], outcome)
                self.assertEqual(len(result["expected"]) + len(result["excluded"]), 1)

    def test_waiver_with_a_current_authority_excludes_the_item_and_stays_visible(self) -> None:
        result = self.build(coverage_input(obligation(), waivers=[waiver()]))

        row = self.only(result, "excluded")
        self.assertEqual((row["obligation_id"], row["reason"], row["waiver"]),
                         ("keep-evidence", "waived", waiver()))
        self.assertEqual(result["expected"], [])

    def test_waiver_without_a_current_authority_removes_nothing(self) -> None:
        changed = {**FILES, WAIVER: b"# Waiver\n\nWithdrawn.\n"}
        absent = {path: content for path, content in FILES.items() if path != WAIVER}
        for name, reader in (("changed", MemoryReader(changed)), ("missing", MemoryReader(absent)),
                             ("unavailable", MemoryReader(unavailable=[WAIVER]))):
            with self.subTest(name):
                result = self.build(coverage_input(obligation(), waivers=[waiver()]), reader)

                self.assertEqual(self.ids(result, "expected"), ["keep-evidence"])
                self.assertEqual(result["excluded"], [])

    def test_second_waiver_counts_when_the_first_is_not_current(self) -> None:
        old = waiver(content=b"# Waiver\n\nWithdrawn.\n")

        result = self.build(coverage_input(
            obligation(), waivers=[old, {**waiver(), "waiver_id": "waiver-2"}]))

        self.assertEqual(self.only(result, "excluded")["waiver"]["waiver_id"], "waiver-2")
        self.assertEqual(result["expected"], [])

    def test_waiver_of_another_role_removes_nothing(self) -> None:
        foreign = {**waiver(), "role": "reviewer", "phase": "review"}

        result = self.build(coverage_input(obligation(), waivers=[foreign],
                                           scopes=[scope(), reviewer_scope()]))

        self.assertEqual(self.ids(result, "expected"), ["keep-evidence"])

    def test_current_waiver_of_another_role_or_phase_removes_nothing(self) -> None:
        scopes = [scope(role, phase, authorized=(TESTING, WAIVER))
                  for role, phase in (("implementer", "implementation"),
                                      ("reviewer", "implementation"), ("implementer", "review"))]
        for name, change in (("role", {"role": "reviewer"}), ("phase", {"phase": "review"})):
            with self.subTest(name):
                result = self.build(coverage_input(obligation(), scopes=scopes,
                                                   waivers=[{**waiver(), **change}]))

                self.assertEqual(self.ids(result, "expected"), ["keep-evidence"])
                self.assertEqual(result["excluded"], [])

    def test_waiver_removes_a_shared_obligation_for_its_own_role_only(self) -> None:
        reviewer = scope("reviewer", "review", authorized=(TESTING, WAIVER))

        result = self.build(coverage_input(
            obligation(), obligation(role="reviewer", phase="review"),
            scopes=[scope(), reviewer], waivers=[waiver()]))

        self.assertEqual(self.only(result, "excluded")["role"], "implementer")
        self.assertEqual(self.only(result, "expected")["role"], "reviewer")


class SourceReaderTests(CoverageCase):
    def test_protocol_requires_sections_range_digests_and_loads(self) -> None:
        class SectionsOnly:
            def section(self, path: str, heading: str | None) -> Json:
                raise NotImplementedError

        self.assertIsInstance(MemoryReader(), coverage.SourceReader)
        self.assertNotIsInstance(SectionsOnly(), coverage.SourceReader)

    def test_item_holds_the_digest_and_byte_range_of_its_exact_section(self) -> None:
        reader = MemoryReader()
        headings = {"## Evidence": "## Evidence\n\nKeep every résumé of a run.\n\n",
                    "## Limits → ### Scope": "### Scope\n\nNever skip a check.\n\n",
                    None: FILES[TESTING].decode()}
        for heading, text in headings.items():
            with self.subTest(heading):
                row = self.only(self.build(coverage_input(obligation(heading=heading)), reader),
                                "expected")

                self.assertEqual(FILES[TESTING][row["start"]:row["end"]], text.encode())
                self.assertEqual(row["digest"], sha256(text.encode()))
                self.assertEqual(reader.range_digest(TESTING, row["start"], row["end"]),
                                 row["digest"])

    def test_loads_are_requested_for_each_scope_with_the_known_features(self) -> None:
        reader = MemoryReader()

        self.build(coverage_input(scopes=[scope(), reviewer_scope()], features={
            "task.tests": known("required"), "task.review": unknown()}), reader)

        features = {"task.tests": "required"}
        self.assertCountEqual(reader.load_calls, [("implement", "claude", features),
                                                  ("review", "claude", features)])

    def test_path_outside_the_authorized_paths_is_never_requested(self) -> None:
        reader = MemoryReader(loads={"implement": [(REVIEWING, None)]})
        record = coverage_input(obligation(path=OUTSIDE), obligation("keep-names"),
                                waivers=[waiver("keep-names", path=OUTSIDE,
                                                content=FILES[OUTSIDE])])

        result = self.build(record, reader)

        self.assertEqual({path for path, _ in reader.section_calls}, {TESTING})
        self.assertEqual({row["obligation_id"]: row["reason"] for row in result["unresolved"]},
                         {"keep-evidence": "source_unauthorized",
                          f"load:{REVIEWING}": "source_unauthorized"})
        self.assertIn("keep-names", self.ids(result, "expected"))

    def test_path_authorized_for_another_scope_only_is_not_requested(self) -> None:
        reader = MemoryReader()

        result = self.build(coverage_input(obligation(path=REVIEWING, heading="## Verdict"),
                                           scopes=[scope(), reviewer_scope()]), reader)

        self.assertEqual(self.only(result, "unresolved")["reason"], "source_unauthorized")
        self.assertEqual(reader.section_calls, [])

    def test_unresolved_section_leaves_the_item_expected_with_a_fixed_reason(self) -> None:
        cases = (("## Proof", MemoryReader(), "source_missing"),
                 ("### Scope", MemoryReader(), "source_repeated"),
                 ("## Evidence", MemoryReader({}), "source_missing"),
                 ("## Evidence", MemoryReader(unavailable=[TESTING]), "source_unavailable"))
        for heading, reader, reason in cases:
            with self.subTest(heading=heading, reason=reason):
                result = self.build(coverage_input(obligation(heading=heading)), reader)

                row = self.only(result, "expected")
                self.assertEqual((row["digest"], row["start"], row["end"]), (None, None, None))
                self.assertEqual(self.only(result, "unresolved"), {
                    "role": "implementer", "phase": "implementation",
                    "obligation_id": "keep-evidence", "source": reference(TESTING, heading),
                    "reason": reason})

    def test_map_opens_no_file(self) -> None:
        blocked = AssertionError("the transform opened a file")

        with (mock.patch("builtins.open", side_effect=blocked),
              mock.patch("io.open", side_effect=blocked),
              mock.patch("os.open", side_effect=blocked)):
            result = self.build(coverage_input(obligation()))

        self.assertEqual(self.ids(result, "expected"), ["keep-evidence"])


class ObligationMapTests(CoverageCase):
    def test_item_of_every_origin_is_listed_once_with_all_its_parts(self) -> None:
        load_id = f"load:{STYLE}"
        listed = {"path": STYLE, "heading": None, "proof": "reading"}
        reader = MemoryReader(loads={"implement": [(STYLE, None)]})
        dependency = reference(TESTING, "## Evidence")

        result = self.build(coverage_input(
            obligation(load_id, interfaces=["parser"], **listed),
            review=review(obligation(load_id, interfaces=["help", "parser"],
                                     depends_on=[dependency], **listed))), reader)

        self.assertEqual(result, {
            "expected": [{
                "role": "implementer", "phase": "implementation", "obligation_id": load_id,
                "source": reference(STYLE), "condition": None, "condition_result": "true",
                "proof": "reading", "origins": ["author", "derived", "review"],
                "interfaces": ["help", "parser"], "depends_on": [dependency], "surfaces": [],
                "digest": sha256(FILES[STYLE]), "start": 0, "end": len(FILES[STYLE])}],
            "conflicting": [], "unresolved": [], "excluded": []})

    def test_one_obligation_of_two_roles_gives_one_item_for_each(self) -> None:
        result = self.build(coverage_input(
            obligation(), obligation(role="reviewer", phase="review", proof="decision"),
            scopes=[scope(), reviewer_scope()]))

        self.assertEqual([(row["role"], row["phase"], row["obligation_id"], row["proof"])
                          for row in result["expected"]],
                         [("implementer", "implementation", "keep-evidence", "check"),
                          ("reviewer", "review", "keep-evidence", "decision")])

    def test_shorter_author_list_removes_no_item_of_the_review_list(self) -> None:
        names = obligation("keep-names", path=STYLE, heading="## Names")

        result = self.build(coverage_input(obligation(), review=review(obligation(), names)))

        self.assertEqual({row["obligation_id"]: row["origins"] for row in result["expected"]},
                         {"keep-evidence": ["author", "review"], "keep-names": ["review"]})

    def test_empty_lists_keep_the_derived_loads(self) -> None:
        reader = MemoryReader(loads={"implement": [(STYLE, None)]})

        result = self.build(coverage_input(review=review()), reader)

        row = self.only(result, "expected")
        self.assertEqual((row["obligation_id"], row["origins"], row["proof"]),
                         (f"load:{STYLE}", ["derived"], "reading"))

    def test_item_without_a_scope_stays_expected_and_is_not_read(self) -> None:
        reader = MemoryReader()

        result = self.build(coverage_input(review=review(
            obligation(role="reviewer", phase="review"))), reader)

        self.assertEqual(self.ids(result, "expected"), ["keep-evidence"])
        self.assertEqual(self.only(result, "unresolved")["reason"], "scope_missing")
        self.assertEqual(reader.section_calls, [])

    def test_permuted_lists_give_an_identical_map(self) -> None:
        first = [obligation(interfaces=["parser", "help"],
                            depends_on=[reference(STYLE), reference(TESTING)]),
                 obligation("keep-limits", heading="## Limits"),
                 obligation("keep-names", path=STYLE, heading="## Names"),
                 obligation("keep-names", path=TESTING),
                 obligation("keep-scope", heading="### Scope"),
                 obligation("keep-verdict", role="reviewer", phase="review", path=REVIEWING,
                            heading="## Verdict", condition=CONDITION)]
        second = copy.deepcopy(first[::-1])
        for item in second:
            item["interfaces"].reverse()
            item["depends_on"].reverse()
        loads = [(STYLE, None), (TESTING, CONDITION)]
        waivers = [waiver("keep-limits"), {**waiver("keep-limits"), "waiver_id": "waiver-2"}]
        scopes = [scope(), reviewer_scope()]
        permuted = copy.deepcopy(scopes[::-1])
        for item in permuted:
            item["authorized_paths"].reverse()

        one = self.build(coverage_input(*first, scopes=scopes, waivers=waivers),
                         MemoryReader(loads={"implement": loads}))
        two = self.build(coverage_input(*second, scopes=permuted, waivers=waivers[::-1]),
                         MemoryReader(loads={"implement": loads[::-1]}))

        self.assertEqual(json.dumps(one), json.dumps(two))
        self.assertTrue(all(one.values()), msg=f"a result set stayed empty: {one!r}")

    def test_input_record_is_not_changed(self) -> None:
        record = coverage_input(obligation(interfaces=["parser", "help"]),
                                review=review(obligation(interfaces=["links"])),
                                waivers=[waiver("keep-names")])
        before = copy.deepcopy(record)

        result = self.build(record)

        self.assertEqual(self.only(result, "expected")["interfaces"], ["help", "links", "parser"])
        self.assertEqual(record, before)


def changed(*keys: Any, value: Any) -> Callable[[Json], None]:
    """Return a mutation that replaces the value at a path of keys."""
    def apply(record: Json) -> None:
        target: Any = record
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return apply


def repeated(*keys: Any) -> Callable[[Json], None]:
    """Return a mutation that repeats the first item of the list at a path of keys."""
    def apply(record: Json) -> None:
        target: Any = record
        for key in keys:
            target = target[key]
        target.append(copy.deepcopy(target[0]))
    return apply


class InputValidationTests(CoverageCase):
    def record(self) -> Json:
        return coverage_input(obligation(), review=review(obligation()), waivers=[waiver()],
                              features={"task.tests": known("required")})

    def assert_rejected(self, mutations: Mapping[str, Callable[[Json], None]]) -> None:
        self.assertEqual(self.ids(self.build(self.record()), "excluded"), ["keep-evidence"])
        for name, mutate in mutations.items():
            with self.subTest(name):
                record, reader = self.record(), MemoryReader()
                mutate(record)

                with self.assertRaises(ValueError):
                    self.build(record, reader)
                self.assertEqual((reader.section_calls, reader.load_calls), ([], []))

    def test_input_that_is_no_filled_object_is_rejected(self) -> None:
        for value in (None, {}, [], "", 1):
            with self.subTest(repr(value)), self.assertRaises(ValueError):
                self.build(value)

    def test_every_field_of_the_record_is_required(self) -> None:
        self.assert_rejected({name: lambda record, name=name: record.pop(name)
                              for name in coverage_input()})

    def test_unknown_fields_are_rejected_at_every_level(self) -> None:
        item = ("author", "obligations", 0)
        self.assert_rejected({
            "/".join(map(str, keys)) or "record": changed(*keys, "extra", value="x")
            for keys in ((), ("action",), ("scopes", 0), ("scopes", 0, "pin"),
                         ("scopes", 0, "effective"), ("author",), ("review",), item,
                         (*item, "source"), ("waivers", 0), ("waivers", 0, "authority"),
                         ("features", "task.tests"), ("delivered_revision",))})

    def test_text_that_cannot_be_encoded_is_rejected_everywhere(self) -> None:
        item = ("author", "obligations", 0)
        broken = "x\ud800"
        self.assert_rejected({
            **{"/".join(map(str, keys)): changed(*keys, value=broken) for keys in (
                ("project_id",), ("action", "role"), ("scopes", 0, "actor"),
                (*item, "obligation_id"), (*item, "condition"),
                ("features", "task.tests", "value"), ("waivers", 0, "nonapplicability"))},
            "path": changed("scopes", 0, "authorized_paths", 0, value=f"root:{broken}"),
            "heading": changed(*item, "source", "heading", value=f"## {broken}"),
            "feature name": changed("features", broken, value=known("required")),
            "surface": changed(*item, "surfaces", value=[{"site": broken}]),
            "interface": changed("interfaces", value=[{"interface_id": broken}]),
            "change": changed("changes", value=[{broken: "x"}])})

    def test_unsupported_versions_and_kinds_are_rejected(self) -> None:
        self.assert_rejected({
            "later version": changed("schema_version", value=2),
            "text version": changed("schema_version", value="1"),
            "boolean version": changed("schema_version", value=True),
            "kind": changed("kind", value="coverage"),
            "boundary": changed("action", "boundary", value="exit"),
            "purpose": changed("action", "purpose", value="urgent"),
            "phase": changed("author", "obligations", 0, "phase", value="deployment"),
            "proof": changed("author", "obligations", 0, "proof", value="promise")})

    def test_empty_identifiers_are_rejected(self) -> None:
        self.assert_rejected({"/".join(map(str, keys)): changed(*keys, value="") for keys in (
            ("project_id",), ("task_id",), ("record_id",), ("action", "action_id"),
            ("scopes", 0, "role"), ("scopes", 0, "attempt_id"), ("scopes", 0, "actor"),
            ("author", "actor"), ("review", "assignment_id"),
            ("author", "obligations", 0, "obligation_id"),
            ("author", "obligations", 0, "condition"),
            ("author", "obligations", 0, "source", "heading"),
            ("waivers", 0, "waiver_id"), ("waivers", 0, "nonapplicability"))})

    def test_duplicate_identities_are_rejected(self) -> None:
        self.assert_rejected({"/".join(keys): repeated(*keys) for keys in (
            ("scopes",), ("author", "obligations"), ("review", "obligations"), ("waivers",))})

    def test_nonpositive_revisions_and_epochs_are_rejected(self) -> None:
        self.assert_rejected({f"{'/'.join(map(str, keys))}={value!r}": changed(*keys, value=value)
                              for keys in (("revision",), ("scopes", 0, "epoch"))
                              for value in (0, -1, True, 1.5, "1", None)})

    def test_times_that_are_not_utc_are_rejected(self) -> None:
        self.assert_rejected({f"{'/'.join(keys)}={value!r}": changed(*keys, value=value)
                              for keys in (("cutoff",), ("author", "shared_at"),
                                           ("review", "sealed_at"), ("review", "work_started_at"))
                              for value in ("2026-01-03T00:00:00+02:00", "2026-01-03T00:00:00",
                                            "2026-01-03", "2026-02-30T00:00:00Z", "", None)})

    def test_observations_need_exactly_one_of_value_and_reason(self) -> None:
        neither, both = {"value": None, "reason": None}, {"value": "x", "reason": "y"}
        self.assert_rejected({f"{'/'.join(keys)}={value!r}": changed(*keys, value=value)
                              for keys in (("delivered_revision",), ("transfer_observation",),
                                           ("features", "task.tests"))
                              for value in (neither, both, None)})

    def test_paths_outside_the_named_bases_are_rejected(self) -> None:
        self.assert_rejected({f"{'/'.join(map(str, keys))}={value!r}": changed(*keys, value=value)
                              for keys in (("author", "obligations", 0, "source", "path"),
                                           ("scopes", 0, "authorized_paths", 0),
                                           ("waivers", 0, "authority", "path"))
                              for value in ("rules/testing.md", "home:notes.md", "root:",
                                            "root:/etc/hosts", "root:../notes.md",
                                            "work:a/../../b", "root:a\nb")})

    def test_action_without_its_own_scope_is_rejected(self) -> None:
        self.assert_rejected({"role": changed("action", "role", value="reviewer"),
                              "phase": changed("action", "phase", value="review"),
                              "no scopes": changed("scopes", value=[])})

    def test_malformed_digest_and_condition_are_rejected(self) -> None:
        self.assert_rejected({
            "authority digest": changed("waivers", 0, "authority", "digest", value="abc"),
            "review digest": changed("review", "digest", value=None)})
        with self.assertRaises(ValueError):
            self.build(coverage_input(obligation(condition="when needed")))


class AnswerTests(CoverageCase):
    """The transform trusts no malformed answer of its reader or evaluator."""

    def test_evaluator_answer_other_than_true_false_or_null_is_rejected(self) -> None:
        for answer in (0, 1, "", "false", "unknown", []):
            with self.subTest(repr(answer)), self.assertRaises(ValueError):
                coverage.build_map(coverage_input(obligation(condition=CONDITION)),
                                   MemoryReader(), lambda condition, features, value=answer: value)

    def test_load_result_other_than_true_false_or_null_is_rejected(self) -> None:
        for answer in (0, 1, "", "false", "unknown", []):
            with self.subTest(repr(answer)):
                reader = MemoryReader()
                row = {"path": STYLE, "condition": CONDITION, "result": answer}

                with (mock.patch.object(reader, "loads", return_value=[row]),
                      self.assertRaises(ValueError)):
                    self.build(coverage_input(), reader)

    def test_section_answer_that_contradicts_its_status_is_rejected(self) -> None:
        found = {"status": "found", "digest": "0" * 64, "start": 0, "end": 4}
        absent = {"status": "missing", "digest": None, "start": None, "end": None}
        cases = {"no digest": {**found, "digest": None}, "no start": {**found, "start": None},
                 "no end": {**found, "end": None}, "reversed": {**found, "start": 5},
                 "negative": {**found, "start": -1}, "boolean": {**found, "start": False},
                 "fraction": {**found, "end": 4.0}, "text": {**found, "end": "4"},
                 "missing with digest": {**absent, "digest": "0" * 64},
                 "missing with range": {**absent, "start": 0, "end": 4}}
        for name, answer in cases.items():
            with self.subTest(name):
                reader = MemoryReader()

                with (mock.patch.object(reader, "section", return_value=answer),
                      self.assertRaises(ValueError)):
                    self.build(coverage_input(obligation()), reader)


GRANT = "task:grant.md"
PAGE = "work:docs/page.md"
PARSER = "work:scripts/parser.py"
CONTRACTS = "root:rules/contracts.md"
READING_FILES = {
    **FILES, GRANT: b"# Grant\n\nOne bounded study is approved.\n",
    PAGE: b"# Page\n\nRun the command with one option.\n",
    PARSER: b"OPTIONS = ('one',)\n",
    CONTRACTS: (b"# Contracts\n\n## Meter\n\nWrite one row.\n\n"
                b"## Report\n\nRead every column.\n\n"
                b"## Combined check\n\nCompare both sides.\n"),
}
PLANNED = obligation("plan-limits", role="planner", phase="planning", heading="## Limits",
                     proof="reading")
TESTED = obligation("write-tests", role="tester", phase="tests", path=STYLE, heading="## Names")
IMPLEMENTED = obligation()
REVIEWED = obligation(role="reviewer", phase="review")
SHARED = obligation("keep-names", role="writer", path=STYLE, heading="## Names")
CHAIN = (PLANNED, TESTED, IMPLEMENTED)


def reading_scope(role: str, phase: str, *, sources: Iterable[Json] = (),
                  revoked: Iterable[Json] = (), **effective: str) -> Json:
    """Build a scope with a pin and with the policy and release that are in effect now."""
    result = scope(role, phase, workflow=phase, authorized=(TESTING, STYLE, WAIVER, GRANT))
    result["pin"]["sources"] = list(sources)
    result["effective"].update(effective, revoked=list(revoked))
    return result


def implementer(**changes: Any) -> Json:
    return reading_scope("implementer", "implementation", **changes)


def chain_scopes(acting: Json | None = None) -> list[Json]:
    return [reading_scope("planner", "planning"), reading_scope("tester", "tests"),
            acting or implementer(), reading_scope("reviewer", "review")]


def live(path: str, heading: str | None = None) -> Json:
    return MemoryReader(READING_FILES).section(path, heading)


def pinned_source(path: str, heading: str | None = None) -> Json:
    return {**reference(path, heading), "digest": live(path, heading)["digest"]}


def receipt(item: Json, **changes: Any) -> Json:
    """Build the current receipt of an obligation's owner section, with changed fields."""
    role, phase = item["role"], item["phase"]
    return {"receipt_id": f"receipt-{role}-{item['obligation_id']}", "role": role, "phase": phase,
            "attempt_id": f"{role}-{phase}-1", "epoch": 1,
            "source": pinned_source(**item["source"]), "transfer_id": None,
            "observed_at": "2026-01-02T00:00:00Z", **changes}


def transfer(transfer_id: str = "transfer-1", path: str = TESTING,
             heading: str | None = "## Evidence", **changes: Any) -> Json:
    section = live(path, heading)
    return {"transfer_id": transfer_id, "role": "implementer",
            "attempt_id": "implementer-implementation-1", "epoch": 1, "path": path,
            "start": section["start"], "end": section["end"], "digest": section["digest"],
            "observed_at": "2026-01-02T00:00:00Z", **changes}


def acting(role: str = "implementer", phase: str = "implementation", **changes: Any) -> Json:
    return {**coverage_input()["action"], "role": role, "phase": phase, **changes}


def reading_input(*receipts: Json, obligations: Iterable[Json] = CHAIN, **changes: Any) -> Json:
    """Build an input for the planning, tests and implementation obligations."""
    return coverage_input(*obligations, receipts=list(receipts),
                          **{"scopes": chain_scopes(), **changes})


def complete_input(**changes: Any) -> Json:
    return reading_input(*map(receipt, CHAIN), **changes)


def observed(*transfers: Json, **changes: Any) -> Json:
    return complete_input(transfer_observation=known(True), transfers=list(transfers), **changes)


def gap(reason: str, role: str | None = None, phase: str | None = None,
        subject: str | None = None) -> Json:
    return {"reason": reason, "role": role, "phase": phase, "subject": subject}


class ReadingCase(CoverageCase):
    def setUp(self) -> None:
        super().setUp()
        if not hasattr(coverage, "check_before"):
            self.fail("check_before does not exist")

    def before(self, record: Json, reader: MemoryReader | None = None) -> Json:
        return coverage.check_before(record, reader or MemoryReader(READING_FILES),
                                     engine.evaluate_condition)

    def row(self, result: Json, obligation_id: str = "keep-evidence",
            role: str = "implementer") -> Json:
        rows = [row for row in result["expected"]
                if (row["obligation_id"], row["role"]) == (obligation_id, role)]
        self.assertEqual(len(rows), 1, msg=repr(result["expected"]))
        return rows[0]

    def view(self, result: Json) -> tuple[str, str | None, str | None]:
        """Return the reading state, receipt reference and reason of the implementer's item."""
        row = self.row(result)
        return row["reading"], row["receipt"], row["reason"]

    def assert_complete(self, result: Json) -> None:
        self.assertEqual((result["decision"], result["missing"], result["conflicting"],
                          result["stale"], result["gaps"]), ("complete", [], [], [], []))

    def assert_only_gap(self, result: Json, *gaps: Json) -> None:
        self.assertEqual((result["decision"], result["gaps"]), ("gaps", list(gaps)))
        self.assertEqual((result["missing"], result["conflicting"], result["stale"]), ([], [], []))


class ReceiptTests(ReadingCase):
    def test_missing_tests_receipt_blocks_implementation_until_it_is_current(self) -> None:
        receipts = [receipt(PLANNED), receipt(IMPLEMENTED)]

        blocked = self.before(reading_input(*receipts))
        closed = self.before(reading_input(*receipts, receipt(TESTED)))

        self.assertEqual(blocked["decision"], "gaps")
        self.assertEqual(blocked["missing"], [{
            "role": "tester", "phase": "tests", "obligation_id": "write-tests",
            "source": TESTED["source"], "reasons": ["receipt_missing"]}])
        self.assertEqual(self.ids(blocked, "covered"), ["keep-evidence", "plan-limits"])
        self.assert_complete(closed)
        self.assertEqual(self.ids(closed, "covered"),
                         ["keep-evidence", "plan-limits", "write-tests"])

    def test_reviewer_needs_a_receipt_of_its_own_for_equal_bytes(self) -> None:
        obligations = (*CHAIN, REVIEWED)
        receipts = [receipt(item) for item in CHAIN]
        action = acting("reviewer", "review")

        blocked = self.before(reading_input(*receipts, obligations=obligations, action=action))
        closed = self.before(reading_input(*receipts, receipt(REVIEWED), obligations=obligations,
                                           action=action))

        self.assertEqual(blocked["decision"], "gaps")
        row = self.only(blocked, "missing")
        self.assertEqual((row["role"], row["phase"], row["obligation_id"]),
                         ("reviewer", "review", "keep-evidence"))
        self.assertEqual(self.row(blocked)["digest"],
                         self.row(blocked, role="reviewer")["digest"])
        self.assertEqual(self.row(blocked)["reading"], "current")
        self.assert_complete(closed)

    def test_item_without_any_receipt_is_missing(self) -> None:
        result = self.before(reading_input())

        self.assertEqual(self.ids(result, "missing"),
                         ["keep-evidence", "plan-limits", "write-tests"])
        self.assertEqual(self.view(result), ("missing", None, "receipt_missing"))
        self.assertEqual((result["decision"], result["covered"]), ("gaps", []))

    def test_receipt_that_differs_in_one_part_of_its_scope_does_not_count(self) -> None:
        cases = {"role": {"role": "tester"}, "phase": {"phase": "repair"},
                 "attempt": {"attempt_id": "implementer-implementation-2"},
                 "later epoch": {"epoch": 2},
                 "path": {"source": {**pinned_source(TESTING, "## Evidence"), "path": STYLE}},
                 "heading": {"source": {**pinned_source(TESTING, "## Evidence"),
                                        "heading": "## Limits"}}}
        for name, changes in cases.items():
            with self.subTest(name):
                result = self.before(reading_input(receipt(PLANNED), receipt(TESTED),
                                                   receipt(IMPLEMENTED, **changes)))

                self.assertEqual(self.ids(result, "missing"), ["keep-evidence"])
                self.assertEqual(self.view(result), ("missing", None, "receipt_missing"))

    def test_receipt_of_an_older_epoch_is_stale(self) -> None:
        acting_scope = implementer()
        acting_scope["epoch"] = 2

        result = self.before(complete_input(scopes=chain_scopes(acting_scope)))

        self.assertEqual(self.ids(result, "stale"), ["keep-evidence"])
        self.assertEqual(self.view(result),
                         ("stale", "receipt-implementer-keep-evidence", "epoch_old"))
        self.assertEqual(result["decision"], "gaps")

    def test_receipt_of_changed_bytes_is_stale(self) -> None:
        text = READING_FILES[TESTING].replace(b"of a run", b"of every run")

        result = self.before(complete_input(), MemoryReader({**READING_FILES, TESTING: text}))

        self.assertEqual(self.ids(result, "stale"), ["keep-evidence"])
        self.assertEqual(self.view(result),
                         ("stale", "receipt-implementer-keep-evidence", "source_changed"))

    def test_current_receipt_counts_next_to_a_stale_one(self) -> None:
        old = receipt(IMPLEMENTED, receipt_id="receipt-0",
                      source={**IMPLEMENTED["source"], "digest": "0" * 64})
        for receipts in ([old, receipt(IMPLEMENTED)], [receipt(IMPLEMENTED), old]):
            result = self.before(reading_input(receipt(PLANNED), receipt(TESTED), *receipts))

            self.assert_complete(result)
            self.assertEqual(self.view(result),
                             ("current", "receipt-implementer-keep-evidence", None))

    def test_unreadable_section_is_missing_despite_its_receipt(self) -> None:
        cases = {"source_missing": MemoryReader({**READING_FILES, TESTING: b"# Testing\n"}),
                 "source_unavailable": MemoryReader(READING_FILES, unavailable=[TESTING])}
        for reason, reader in cases.items():
            with self.subTest(reason):
                result = self.before(complete_input(), reader)

                self.assertEqual(self.ids(result, "missing"), ["keep-evidence", "plan-limits"])
                self.assertEqual(self.view(result), ("missing", None, reason))

    def test_every_dependency_needs_a_current_receipt_too(self) -> None:
        names = reference(STYLE, "## Names")
        item = obligation(depends_on=[names])
        dependency = obligation("keep-names", path=STYLE, heading="## Names")
        cases = {"none": ([], "missing", "receipt_missing"),
                 "old": ([receipt(dependency, source={**names, "digest": "0" * 64})], "stale",
                         "source_changed"),
                 "current": ([receipt(dependency)], "current", None)}
        for name, (receipts, state, reason) in cases.items():
            with self.subTest(name):
                result = self.before(reading_input(
                    receipt(PLANNED), receipt(TESTED), receipt(item), *receipts,
                    obligations=(PLANNED, TESTED, item)))

                row = self.row(result)
                self.assertEqual((row["reading"], row["reason"]),
                                 (state, None if reason is None else f"dependency_{state}"))
                self.assertEqual(row["dependencies"], [{
                    "source": names, "reading": state, "reason": reason,
                    "receipt": receipts[0]["receipt_id"] if receipts else None}])
                self.assertEqual(result["decision"], "gaps" if reason else "complete")

    def test_dependency_outside_the_authorized_paths_is_a_gap_and_is_not_read(self) -> None:
        reader = MemoryReader(READING_FILES)
        item = obligation(depends_on=[reference(OUTSIDE, "## Evidence")])

        result = self.before(reading_input(*map(receipt, (PLANNED, TESTED, item)),
                                           obligations=(PLANNED, TESTED, item)), reader)

        self.assertEqual(self.ids(result, "missing"), ["keep-evidence"])
        self.assertEqual(self.row(result)["dependencies"][0]["reason"], "source_unauthorized")
        self.assertNotIn(OUTSIDE, {path for path, _ in reader.section_calls})

    def test_every_one_of_several_dependencies_is_required(self) -> None:
        first, second = reference(STYLE, "## Names"), reference(TESTING, "## Limits")
        item = obligation(depends_on=[first, second])
        read = obligation("keep-names", path=STYLE, heading="## Names")

        result = self.before(reading_input(*map(receipt, (PLANNED, TESTED, item, read)),
                                           obligations=(PLANNED, TESTED, item)))

        self.assertEqual(self.view(result)[::2], ("missing", "dependency_missing"))
        self.assertEqual([(row["source"], row["reading"])
                          for row in self.row(result)["dependencies"]],
                         [(second, "missing"), (first, "current")])


    def test_gap_in_the_last_of_several_dependencies_is_found(self) -> None:
        first, last = reference(TESTING, "## Limits"), reference(STYLE, "## Names")
        item = obligation(depends_on=[first, last])
        read = obligation("keep-limits", heading="## Limits")

        result = self.before(reading_input(*map(receipt, (PLANNED, TESTED, item, read)),
                                           obligations=(PLANNED, TESTED, item)))

        self.assertEqual([(row["source"], row["reading"])
                          for row in self.row(result)["dependencies"]],
                         [(first, "current"), (last, "missing")])
        self.assertEqual(self.view(result)[::2], ("missing", "dependency_missing"))

    def test_missing_section_decides_before_a_stale_one(self) -> None:
        names = reference(STYLE, "## Names")
        item = obligation(depends_on=[names])
        old = {"digest": "0" * 64}
        read = obligation("keep-names", path=STYLE, heading="## Names")
        cases = {"owner stale": ([receipt(item, source={**item["source"], **old})],
                                 "dependency_missing"),
                 "dependency stale": ([receipt(read, source={**names, **old})],
                                      "receipt_missing")}
        for name, (receipts, reason) in cases.items():
            with self.subTest(name):
                result = self.before(reading_input(
                    receipt(PLANNED), receipt(TESTED), *receipts,
                    obligations=(PLANNED, TESTED, item)))

                self.assertEqual(self.view(result)[::2], ("missing", reason))
                self.assertEqual((self.ids(result, "missing"), result["stale"]),
                                 (["keep-evidence"], []))


class ReceiptTransferTests(ReadingCase):
    def delivered(self, *transfers: Json, reader: MemoryReader | None = None,
                  **changes: Any) -> Json:
        """Check a receipt of the implementer that names the first transfer ID."""
        return self.before(reading_input(
            receipt(PLANNED), receipt(TESTED), receipt(IMPLEMENTED, transfer_id="transfer-1"),
            **{"transfer_observation": known(True), "transfers": list(transfers), **changes}),
            reader)

    def test_named_transfer_that_covers_the_section_counts(self) -> None:
        for name, item in (("section", transfer()), ("whole file", transfer(heading=None))):
            with self.subTest(name):
                self.assert_complete(self.delivered(item))

    def test_named_transfer_that_does_not_cover_the_section_leaves_a_gap(self) -> None:
        start, end = live(TESTING, "## Evidence")["start"], live(TESTING, "## Evidence")["end"]
        text = READING_FILES[TESTING]

        def part(first: int, last: int) -> Json:
            return {"start": first, "end": last, "digest": sha256(text[first:last])}

        cases = {"absent": ([], "transfer_missing"),
                 "other id": ([transfer("transfer-2")], "transfer_missing"),
                 "other section": ([transfer(heading="## Limits")], "transfer_mismatch"),
                 "other path": ([transfer(path=STYLE, heading=None)], "transfer_mismatch"),
                 "overlaps the start": ([transfer(**part(0, end - 1))], "transfer_mismatch"),
                 "overlaps the end": ([transfer(**part(start + 1, len(text)))],
                                      "transfer_mismatch"),
                 "zero length": ([transfer(**part(start, start))], "transfer_mismatch"),
                 "role": ([transfer(role="tester")], "transfer_mismatch"),
                 "attempt": ([transfer(attempt_id="attempt-2")], "transfer_mismatch"),
                 "epoch": ([transfer(epoch=2)], "transfer_mismatch")}
        for name, (transfers, reason) in cases.items():
            with self.subTest(name):
                result = self.delivered(*transfers)

                self.assertEqual(self.ids(result, "missing"), ["keep-evidence"])
                self.assertEqual(self.view(result),
                                 ("missing", "receipt-implementer-keep-evidence", reason))

    def test_named_transfer_of_changed_bytes_is_stale(self) -> None:
        result = self.delivered(transfer(heading=None, digest="0" * 64))

        self.assertEqual(self.ids(result, "stale"), ["keep-evidence"])
        self.assertEqual(self.view(result),
                         ("stale", "receipt-implementer-keep-evidence", "transfer_changed"))

    def test_named_transfer_is_checked_when_observation_is_incomplete(self) -> None:
        absent = self.delivered(transfer_observation=unknown())
        present = self.delivered(transfer(), transfer_observation=unknown())

        self.assertEqual(self.view(absent)[2], "transfer_missing")
        self.assert_complete(present)

    def test_one_transfer_serves_several_obligations_as_one_delivery(self) -> None:
        limits = obligation("keep-limits", heading="## Limits")
        items = (PLANNED, TESTED, IMPLEMENTED, limits)
        receipts = [receipt(PLANNED), receipt(TESTED),
                    receipt(IMPLEMENTED, transfer_id="transfer-1"),
                    receipt(limits, transfer_id="transfer-1")]

        result = self.before(reading_input(*receipts, obligations=items, transfers=[
            transfer(heading=None)], transfer_observation=known(True)))

        self.assert_complete(result)
        self.assertEqual((result["transfers"]["deliveries"], result["transfers"]["repeats"]),
                         (known(1), known(0)))

    def test_different_bytes_under_one_transfer_id_are_a_conflict(self) -> None:
        same = {name: transfer()[name] for name in ("start", "end", "digest")}
        changes = {"digest": {"digest": "0" * 64}, "range": {"end": live(TESTING)["end"]},
                   "path": {"path": STYLE, **same}, "role": {"role": "tester"},
                   "epoch": {"epoch": 2}}
        for name, change in changes.items():
            with self.subTest(name):
                result = self.delivered(transfer(), transfer(**change))

                row = self.only(result, "conflicting")
                self.assertEqual((row["obligation_id"], row["reasons"]),
                                 ("keep-evidence", ["transfer_conflict"]))
                self.assertEqual(self.view(result)[0], "missing")
                self.assertEqual(result["gaps"], [gap("transfer_conflict", subject="transfer-1")])
                self.assertEqual(result["decision"], "gaps")
                for count in ("deliveries", "repeats", "transmitted_bytes"):
                    self.assertEqual(result["transfers"][count], unknown("transfer_conflict"))

    def test_stale_receipt_is_named_before_one_without_its_transfer(self) -> None:
        old = receipt(IMPLEMENTED, receipt_id="receipt-z",
                      source={**IMPLEMENTED["source"], "digest": "0" * 64})

        result = self.before(reading_input(
            receipt(PLANNED), receipt(TESTED), old,
            receipt(IMPLEMENTED, receipt_id="receipt-a", transfer_id="transfer-9")))

        self.assertEqual(self.view(result), ("stale", "receipt-z", "source_changed"))

    def test_named_transfer_of_another_file_with_the_same_range_does_not_count(self) -> None:
        sent = transfer()
        content = b"x" * sent["end"]
        reader = MemoryReader({**READING_FILES, GRANT: content})

        result = self.delivered({**sent, "path": GRANT, "digest": sha256(
            content[sent["start"]:sent["end"]])}, reader=reader)

        self.assertEqual(self.view(result)[::2], ("missing", "transfer_mismatch"))
        self.assertEqual(result["decision"], "gaps")

    def test_disputed_receipt_is_named_before_a_stale_one(self) -> None:
        old = receipt(IMPLEMENTED, receipt_id="receipt-0",
                      source={**IMPLEMENTED["source"], "digest": "0" * 64})

        result = self.before(reading_input(
            receipt(PLANNED), receipt(TESTED), old, receipt(IMPLEMENTED, transfer_id="transfer-1"),
            transfer_observation=known(True),
            transfers=[transfer(), transfer(digest="0" * 64)]))

        self.assertEqual(self.only(result, "conflicting")["reasons"], ["transfer_conflict"])
        self.assertEqual(result["stale"], [])

    def test_receipt_from_before_its_transfer_does_not_count(self) -> None:
        for time in ("2026-01-02T00:00:00.5Z", "2026-01-02T06:00:00Z"):
            with self.subTest(time):
                result = self.delivered(transfer(observed_at=time))

                self.assertEqual(self.ids(result, "missing"), ["keep-evidence"])
                self.assertEqual(self.view(result), (
                    "missing", "receipt-implementer-keep-evidence", "transfer_mismatch"))

    def test_receipt_counts_from_the_first_observation_of_its_transfer(self) -> None:
        early = transfer(observed_at="2026-01-01T00:00:00Z")
        equal = transfer(observed_at="2026-01-02T00:00:00.000Z")
        replayed = transfer(observed_at="2026-01-02T06:00:00Z")
        for name, transfers in (("earlier", [early]), ("equal", [equal]),
                                ("replayed", [equal, replayed]), ("reversed", [replayed, equal])):
            with self.subTest(name):
                self.assert_complete(self.delivered(*transfers))

    def test_malformed_range_digest_is_rejected(self) -> None:
        for answer in ("abc", "", 0, False, b"0" * 64):
            with self.subTest(repr(answer)):
                reader = MemoryReader(READING_FILES)

                with (mock.patch.object(reader, "range_digest", return_value=answer),
                      self.assertRaises(ValueError)):
                    self.delivered(transfer(), reader=reader)

    def test_unreadable_range_is_stale(self) -> None:
        reader = MemoryReader(READING_FILES)

        with mock.patch.object(reader, "range_digest", return_value=None):
            result = self.delivered(transfer(), reader=reader)

        self.assertEqual(self.view(result)[::2], ("stale", "transfer_changed"))


class TransferCountTests(ReadingCase):
    def counts(self, record: Json) -> Json:
        return self.before(record)["transfers"]

    def test_second_delivery_of_unchanged_bytes_is_one_repeat(self) -> None:
        size = len("## Evidence\n\nKeep every résumé of a run.\n\n".encode())

        result = self.counts(observed(transfer(), transfer("transfer-2")))

        self.assertEqual((result["deliveries"], result["repeats"], result["transmitted_bytes"]),
                         (known(2), known(1), known(2 * size)))

    def test_counts_are_unknown_without_observation_and_static_size_stays(self) -> None:
        sizes = sum(live(**item["source"])["end"] - live(**item["source"])["start"]
                    for item in CHAIN)
        for transfers in ([], [transfer()]):
            with self.subTest(len(transfers)):
                result = self.counts(complete_input(transfers=transfers,
                                                    transfer_observation=unknown("no_probe")))

                self.assertEqual(result, {
                    "deliveries": unknown("no_probe"), "repeats": unknown("no_probe"),
                    "transmitted_bytes": unknown("no_probe"), "static_bytes": known(sizes)})

    def test_replayed_record_is_not_a_delivery_of_its_own(self) -> None:
        replayed = transfer(observed_at="2026-01-02T06:00:00Z")

        result = self.counts(observed(transfer(), replayed, transfer("transfer-2")))

        self.assertEqual((result["deliveries"], result["repeats"]), (known(2), known(1)))

    def test_deliveries_repeat_only_within_one_role_attempt_epoch_and_range(self) -> None:
        same = {name: transfer()[name] for name in ("start", "end", "digest")}
        cases = {"role": {"role": "tester"}, "attempt": {"attempt_id": "attempt-2"},
                 "epoch": {"epoch": 2}, "path": {"path": STYLE, **same},
                 "range": {"end": live(TESTING)["end"]}, "digest": {"digest": "0" * 64}}
        for name, changes in cases.items():
            with self.subTest(name):
                result = self.counts(observed(transfer(), transfer("transfer-2", **changes)))

                self.assertEqual((result["deliveries"], result["repeats"]), (known(2), known(0)))

    def test_observed_absence_of_transfers_is_zero(self) -> None:
        result = self.counts(observed())

        self.assertEqual((result["deliveries"], result["repeats"], result["transmitted_bytes"]),
                         (known(0), known(0), known(0)))

    def test_empty_range_is_a_delivery_of_no_bytes(self) -> None:
        result = self.counts(observed(transfer(start=4, end=4, digest=sha256(b""))))

        self.assertEqual((result["deliveries"], result["transmitted_bytes"]), (known(1), known(0)))

    def test_static_size_counts_a_shared_section_once_and_includes_dependencies(self) -> None:
        names = reference(STYLE, "## Names")
        shared = obligation("keep-runs", depends_on=[names])
        sections = {(TESTING, "## Evidence"), (STYLE, "## Names")}

        result = self.counts(reading_input(obligations=(TESTED, IMPLEMENTED, shared)))

        self.assertEqual(result["static_bytes"], known(sum(
            live(*section)["end"] - live(*section)["start"] for section in sections)))

    def test_static_size_is_unknown_with_an_unresolved_section(self) -> None:
        reader = MemoryReader(READING_FILES, unavailable=[STYLE])

        result = self.before(complete_input(), reader)

        self.assertEqual(result["transfers"]["static_bytes"], unknown("source_unresolved"))


class PhaseTests(ReadingCase):
    def test_items_of_later_phases_are_pending_in_the_fixed_order(self) -> None:
        phases = ("research", "specification", "planning", "tests", "implementation", "review",
                  "repair", "closure", "memory")
        items = [obligation(f"rule-{phase}", role="worker", phase=phase) for phase in phases]
        scopes = [reading_scope("worker", phase) for phase in phases]
        for index, phase in enumerate(phases):
            with self.subTest(phase):
                result = self.before(coverage_input(
                    *items, scopes=scopes, receipts=[receipt(item) for item in items[:index + 1]],
                    action=acting("worker", phase)))

                self.assert_complete(result)
                self.assertCountEqual(self.ids(result, "pending"),
                                      [f"rule-{later}" for later in phases[index + 1:]])

    def test_pending_item_keeps_its_place_in_the_reading_view(self) -> None:
        result = self.before(reading_input(receipt(PLANNED), action=acting("planner", "planning")))

        self.assert_complete(result)
        self.assertEqual(self.view(result), ("pending", None, "phase_later"))
        self.assertEqual(self.only(result, "covered")["obligation_id"], "plan-limits")

    def test_every_expected_item_is_in_exactly_one_set(self) -> None:
        disputed = obligation("keep-limits", heading="## Limits")
        unread = obligation("keep-names", path=STYLE, heading="## Names")
        record = reading_input(
            receipt(PLANNED), receipt(TESTED, source={**TESTED["source"], "digest": "0" * 64}),
            receipt(IMPLEMENTED), receipt(disputed, transfer_id="transfer-1"),
            obligations=(*CHAIN, REVIEWED, disputed, unread), transfer_observation=known(True),
            transfers=[transfer(), transfer(digest="0" * 64)])

        result = self.before(record)

        sets = {name: [(row["role"], row["obligation_id"]) for row in result[name]]
                for name in ("covered", "missing", "conflicting", "stale", "pending")}
        self.assertEqual(sets, {
            "covered": [("implementer", "keep-evidence"), ("planner", "plan-limits")],
            "missing": [("implementer", "keep-names")],
            "conflicting": [("implementer", "keep-limits")], "stale": [("tester", "write-tests")],
            "pending": [("reviewer", "keep-evidence")]})
        self.assertCountEqual([(row["role"], row["obligation_id"]) for row in result["expected"]],
                              [key for keys in sets.values() for key in keys])

    def shared(self, *receipts: Json, item: Json = SHARED, action: Json | None = None,
               reader: MemoryReader | None = None, **changes: Any) -> Json:
        """Check the chain while a writer has an item of its own in the implementation phase."""
        return self.before(reading_input(
            *map(receipt, CHAIN), *receipts, obligations=(*CHAIN, item),
            scopes=[*chain_scopes(), reading_scope("writer", "implementation")],
            action=action or acting(), **changes), reader)

    def test_unread_or_stale_item_of_another_role_in_the_same_phase_is_pending(self) -> None:
        old = receipt(SHARED, source={**SHARED["source"], "digest": "0" * 64})
        for name, receipts in (("unread", []), ("stale", [old])):
            with self.subTest(name):
                result = self.shared(*receipts)

                self.assert_complete(result)
                self.assertEqual(result["pending"], [{
                    "role": "writer", "phase": "implementation", "obligation_id": "keep-names",
                    "source": SHARED["source"], "reasons": ["other_role"]}])
                row = self.row(result, "keep-names", "writer")
                self.assertEqual((row["reading"], row["receipt"], row["reason"]),
                                 ("pending", None, "other_role"))

    def test_role_that_shares_a_phase_sees_its_own_gap(self) -> None:
        action = acting("writer", "implementation")

        blocked = self.before(reading_input(
            receipt(PLANNED), receipt(TESTED), obligations=(*CHAIN, SHARED), action=action,
            scopes=[*chain_scopes(), reading_scope("writer", "implementation")]))
        closed = self.shared(receipt(SHARED), action=action)

        self.assertEqual((blocked["decision"], self.ids(blocked, "missing"),
                          self.ids(blocked, "pending")),
                         ("gaps", ["keep-names"], ["keep-evidence"]))
        self.assert_complete(closed)

    def test_item_of_every_role_in_an_earlier_phase_still_blocks(self) -> None:
        audited = obligation("keep-scope", role="auditor", phase="tests", heading="## Review")
        old = receipt(audited, source={**audited["source"], "digest": "0" * 64})
        for name, receipts in (("missing", []), ("stale", [old])):
            with self.subTest(name):
                result = self.before(reading_input(
                    *map(receipt, CHAIN), *receipts, obligations=(*CHAIN, audited),
                    scopes=[*chain_scopes(), reading_scope("auditor", "tests")]))

                self.assertEqual((result["decision"], self.ids(result, name), result["pending"]),
                                 ("gaps", ["keep-scope"], []))

    def test_conflict_of_another_role_in_the_same_phase_still_blocks(self) -> None:
        rival = obligation("keep-names", role="writer", heading="## Limits")
        sent = transfer(path=STYLE, heading="## Names", role="writer",
                        attempt_id="writer-implementation-1")
        owners = self.before(complete_input(
            obligations=(*CHAIN, SHARED, rival),
            scopes=[*chain_scopes(), reading_scope("writer", "implementation")]))
        bytes_ = self.shared(receipt(SHARED, transfer_id="transfer-1"),
                             transfer_observation=known(True),
                             transfers=[sent, {**sent, "digest": "0" * 64}])

        for result, reasons in ((owners, [["owner_conflict"]] * 2),
                                (bytes_, [["transfer_conflict"]])):
            with self.subTest(reasons[0][0]):
                self.assertEqual(result["decision"], "gaps")
                self.assertEqual([row["reasons"] for row in result["conflicting"]], reasons)
                self.assertEqual(result["pending"], [])

    def test_disputed_transfer_of_a_later_item_is_a_gap_while_the_item_is_pending(self) -> None:
        sent = transfer(role="reviewer", attempt_id="reviewer-review-1")

        result = self.before(reading_input(
            *map(receipt, CHAIN), receipt(REVIEWED, transfer_id="transfer-1"),
            obligations=(*CHAIN, REVIEWED), transfer_observation=known(True),
            transfers=[sent, {**sent, "digest": "0" * 64}]))

        self.assertEqual(self.only(result, "pending")["reasons"], ["phase_later"])
        self.assert_only_gap(result, gap("transfer_conflict", subject="transfer-1"))

    def test_unresolved_source_of_a_pending_item_stays_visible_and_does_not_block(self) -> None:
        for role, phase, reason in (("writer", "implementation", "other_role"),
                                    ("reviewer", "review", "phase_later")):
            with self.subTest(reason):
                item = obligation("keep-names", role=role, phase=phase, path=WAIVER, heading=None)

                result = self.shared(receipt(item), item=item, reader=MemoryReader(
                    READING_FILES, unavailable=[WAIVER]))

                self.assert_complete(result)
                self.assertEqual(self.only(result, "pending")["reasons"],
                                 [reason, "source_unavailable"])
                row = self.row(result, "keep-names", role)
                self.assertEqual((row["reading"], row["reason"], row["digest"]),
                                 ("pending", reason, None))

    def test_current_receipt_of_another_role_in_the_same_phase_is_shown(self) -> None:
        result = self.shared(receipt(SHARED))

        self.assert_complete(result)
        row = self.row(result, "keep-names", "writer")
        self.assertEqual((row["reading"], row["receipt"], row["reason"]),
                         ("current", "receipt-writer-keep-names", None))
        self.assertIn("keep-names", self.ids(result, "covered"))
        self.assertEqual(result["pending"], [])

    def test_implementation_without_a_tests_obligation_is_a_gap(self) -> None:
        obligations = (PLANNED, IMPLEMENTED, REVIEWED)
        receipts = [receipt(item) for item in obligations]
        for role, phase in (("implementer", "implementation"), ("reviewer", "review")):
            with self.subTest(phase):
                result = self.before(reading_input(*receipts, obligations=obligations,
                                                   action=acting(role, phase)))

                self.assert_only_gap(result, gap("phase_missing", phase="tests"))

    def test_phase_before_implementation_needs_no_tests_obligation(self) -> None:
        result = self.before(reading_input(receipt(PLANNED), obligations=(PLANNED, IMPLEMENTED),
                                           action=acting("planner", "planning")))

        self.assert_complete(result)

    def test_excluded_tests_obligation_satisfies_the_phase(self) -> None:
        tested = {**TESTED, "condition": CONDITION}

        result = self.before(reading_input(
            receipt(PLANNED), receipt(IMPLEMENTED), obligations=(PLANNED, tested, IMPLEMENTED),
            features={"task.tests": known("absent")}))

        self.assert_complete(result)
        self.assertEqual(self.only(result, "excluded")["reason"], "condition_false")

    def test_empty_map_permits_no_action(self) -> None:
        for role, phase in (("planner", "planning"), ("tester", "tests"), ("reviewer", "review")):
            with self.subTest(phase):
                result = self.before(reading_input(obligations=(), action=acting(role, phase)))

                self.assertEqual(result["expected"], [])
                self.assert_only_gap(result, gap("obligations_missing", role, phase))

    def test_acting_role_without_an_obligation_of_its_own_is_a_gap(self) -> None:
        result = self.before(complete_input(action=acting("reviewer", "review")))

        self.assert_only_gap(result, gap("obligations_missing", "reviewer", "review"))

    def test_obligation_of_another_phase_or_role_is_not_one_of_the_acting_role(self) -> None:
        repairs = self.before(reading_input(
            *map(receipt, (*CHAIN, REVIEWED)), obligations=(*CHAIN, REVIEWED),
            scopes=[*chain_scopes(), reading_scope("reviewer", "repair")],
            action=acting("reviewer", "repair")))
        shares = self.before(reading_input(
            *map(receipt, (PLANNED, TESTED, SHARED)), obligations=(PLANNED, TESTED, SHARED),
            scopes=[*chain_scopes(), reading_scope("writer", "implementation")]))

        self.assert_only_gap(repairs, gap("obligations_missing", "reviewer", "repair"))
        self.assert_only_gap(shares, gap("obligations_missing", "implementer", "implementation"))

    def test_acting_role_with_only_a_conflicting_obligation_has_no_second_gap(self) -> None:
        rival = obligation(path=STYLE, heading="## Names")

        result = self.before(complete_input(obligations=(*CHAIN, rival)))

        self.assertEqual((result["decision"], result["gaps"]), ("gaps", []))

    def test_conflicting_owners_block_the_action(self) -> None:
        rival = obligation(path=STYLE, heading="## Names")

        result = self.before(complete_input(obligations=(*CHAIN, rival)))

        self.assertEqual([(row["obligation_id"], row["reasons"]) for row in result["conflicting"]],
                         [("keep-evidence", ["owner_conflict"])] * 2)
        self.assertEqual(result["decision"], "gaps")

    def test_every_boundary_gives_the_same_decision(self) -> None:
        for boundary in ("entry", "worker_start", "continuation", "decision"):
            with self.subTest(boundary):
                action = acting(boundary=boundary)

                self.assert_complete(self.before(complete_input(action=action)))
                self.assertEqual(self.ids(self.before(reading_input(action=action)), "missing"),
                                 ["keep-evidence", "plan-limits", "write-tests"])


class PinTests(ReadingCase):
    SOURCES = [pinned_source(TESTING), pinned_source(STYLE)]

    def resume(self, reader: MemoryReader | None = None, *, sources: Iterable[Json] | None = None,
               record: Json | None = None, **effective: Any) -> tuple[Json, Json]:
        """Check a resumed implementer and return the result with its scope."""
        pin = implementer(sources=self.SOURCES if sources is None else sources, **effective)
        result = self.before({**(record or complete_input()), "scopes": chain_scopes(pin),
                              "action": acting(boundary="continuation")}, reader)
        return result, self.scope(result)

    def scope(self, result: Json, role: str = "implementer") -> Json:
        return next(item for item in result["scopes"] if item["role"] == role)

    def assert_blocked(self, result: Json, reason: str, source: Json | None, before: str | None,
                       after: str | None) -> None:
        state = self.scope(result)
        self.assertEqual(state["differences"], [
            {"reason": reason, "source": source, "pinned": before, "effective": after}])
        self.assertEqual(state["pin_state"], "changed")
        self.assertEqual(result["decision"], "gaps")
        self.assertEqual(result["gaps"], [gap("pin_changed", "implementer", "implementation")])

    def test_unchanged_pin_lets_the_action_continue(self) -> None:
        result, state = self.resume()

        self.assert_complete(result)
        self.assertEqual(state, {
            "role": "implementer", "phase": "implementation",
            "attempt_id": "implementer-implementation-1", "epoch": 1, "pin_state": "unchanged",
            "differences": [], "eligible_sources": sorted(self.SOURCES, key=lambda x: x["path"])})

    def test_new_policy_release_or_model_blocks_and_is_named(self) -> None:
        for field, old in (("policy", "policy-1"), ("release", "release-1"), ("model", "model-a")):
            with self.subTest(field):
                result, state = self.resume(**{field: "next"})

                self.assert_blocked(result, f"{field}_changed", None, old, "next")
                self.assertCountEqual(state["eligible_sources"], self.SOURCES)

    def test_changed_pinned_source_blocks_and_is_not_eligible(self) -> None:
        changed_waiver = b"# Waiver\n\nWithdrawn.\n"
        sources = [*self.SOURCES, pinned_source(WAIVER)]

        result, state = self.resume(MemoryReader({**READING_FILES, WAIVER: changed_waiver}),
                                    sources=sources)

        self.assert_blocked(result, "source_changed", reference(WAIVER), sources[2]["digest"],
                            sha256(changed_waiver))
        self.assertCountEqual(state["eligible_sources"], self.SOURCES)

    def test_unresolved_pinned_source_blocks_with_its_reason(self) -> None:
        absent = {path: text for path, text in READING_FILES.items() if path != WAIVER}
        cases = {"source_missing": (pinned_source(WAIVER), MemoryReader(absent)),
                 "source_unavailable": (pinned_source(WAIVER),
                                        MemoryReader(READING_FILES, unavailable=[WAIVER])),
                 "source_repeated": ({**reference(TESTING, "### Scope"), "digest": "0" * 64},
                                     MemoryReader(READING_FILES)),
                 "source_unauthorized": (pinned_source(OUTSIDE), MemoryReader(READING_FILES))}
        for reason, (source, reader) in cases.items():
            with self.subTest(reason):
                result, state = self.resume(reader, sources=[*self.SOURCES, source])

                self.assert_blocked(result, reason, reference(source["path"], source["heading"]),
                                    source["digest"], None)
                self.assertCountEqual(state["eligible_sources"], self.SOURCES)
                self.assertNotIn(OUTSIDE, {path for path, _ in reader.section_calls})

    def test_revoked_reference_blocks_every_pinned_source_of_its_path(self) -> None:
        for heading in (None, "## Evidence", "## Limits"):
            with self.subTest(heading):
                revoked = reference(TESTING, heading)
                record = reading_input(receipt(TESTED), receipt(IMPLEMENTED),
                                       obligations=(TESTED, IMPLEMENTED))

                result, state = self.resume(record=record, revoked=[revoked])

                self.assert_blocked(result, "source_revoked", revoked, None, None)
                self.assertEqual(state["eligible_sources"], [pinned_source(STYLE)])

    def test_revoked_source_that_is_used_without_a_pin_blocks(self) -> None:
        revoked = reference(TESTING, "## Evidence")
        dependent = obligation("keep-names", path=STYLE, heading="## Names",
                               depends_on=[revoked])
        waived = complete_input(waivers=[waiver()])
        cases = {"owner": (reading_input(receipt(TESTED), receipt(IMPLEMENTED),
                                         obligations=(TESTED, IMPLEMENTED)), revoked),
                 "dependency": (reading_input(
                     *map(receipt, (TESTED, dependent)),
                     receipt(IMPLEMENTED), obligations=(TESTED, dependent)), revoked),
                 "waiver": (waived, reference(WAIVER))}
        for name, (record, reference_) in cases.items():
            with self.subTest(name):
                result, _ = self.resume(sources=[], record=record, revoked=[reference_])

                self.assert_blocked(result, "source_revoked", reference_, None, None)

    def test_reference_revoked_in_any_scope_blocks_the_scope_that_uses_it(self) -> None:
        revoked = reference(STYLE, "## Names")
        for revoking in (("implementer",), ("planner", "implementer", "reviewer")):
            with self.subTest(revoking):
                scopes = chain_scopes()
                for item in scopes:
                    if item["role"] in revoking:
                        item["effective"]["revoked"] = [revoked]

                result = self.before(complete_input(scopes=scopes))

                self.assert_only_gap(result, gap("pin_changed", "tester", "tests"))
                self.assertEqual(
                    {item["role"]: item["differences"] for item in result["scopes"]},
                    {"planner": [], "implementer": [], "reviewer": [], "tester": [
                        {"reason": "source_revoked", "source": revoked, "pinned": None,
                         "effective": None}]})

    def test_source_revoked_in_any_scope_is_eligible_in_none(self) -> None:
        for index, revoking in enumerate(("planner", "tester", "implementer", "reviewer")):
            with self.subTest(revoking):
                scopes = chain_scopes()
                for item in scopes:
                    item["pin"]["sources"] = list(self.SOURCES)
                scopes[index]["effective"]["revoked"] = [reference(STYLE)]

                result = self.before(complete_input(scopes=scopes))

                self.assert_only_gap(result, gap("pin_changed", "implementer", "implementation"),
                                     gap("pin_changed", "planner", "planning"),
                                     gap("pin_changed", "reviewer", "review"),
                                     gap("pin_changed", "tester", "tests"))
                self.assertEqual([item["eligible_sources"] for item in result["scopes"]],
                                 [[pinned_source(TESTING)]] * 4)

    def test_waiver_with_an_authority_revoked_in_another_scope_blocks(self) -> None:
        waived = {**waiver("write-tests"), "role": "tester", "phase": "tests"}

        result = self.before(complete_input(
            waivers=[waived], scopes=chain_scopes(implementer(revoked=[reference(WAIVER)]))))

        self.assertEqual(self.ids(result, "excluded"), ["write-tests"])
        self.assert_only_gap(result, gap("pin_changed", "tester", "tests"))

    def test_current_waiver_is_enough_next_to_one_with_a_revoked_authority(self) -> None:
        grant = waiver(path=GRANT, content=READING_FILES[GRANT])
        for name, first, second in (("revoked first", waiver(), grant),
                                    ("revoked last", grant, waiver())):
            for revoking in ("planner", "implementer"):
                with self.subTest(name, revoking=revoking):
                    scopes = chain_scopes()
                    for item in scopes:
                        if item["role"] == revoking:
                            item["effective"]["revoked"] = [reference(WAIVER)]

                    result = self.before(complete_input(scopes=scopes, waivers=[
                        first, {**second, "waiver_id": "waiver-2"}]))

                    self.assert_complete(result)
                    self.assertEqual(self.only(result, "excluded")["waiver"]["authority"],
                                     grant["authority"])

    def test_revoked_reference_that_the_scope_does_not_use_changes_nothing(self) -> None:
        result, state = self.resume(revoked=[reference(REVIEWING)])

        self.assert_complete(result)
        self.assertEqual(state["pin_state"], "unchanged")

    def test_every_derived_load_must_be_pinned(self) -> None:
        load = obligation(f"load:{STYLE}", path=STYLE, heading=None, proof="reading")
        record = reading_input(*map(receipt, CHAIN), receipt(load))
        declared = {"implementation": [(STYLE, None)]}

        blocked, _ = self.resume(MemoryReader(READING_FILES, loads=declared), record=record,
                                 sources=[pinned_source(TESTING)])
        section_only, _ = self.resume(MemoryReader(READING_FILES, loads=declared), record=record,
                                      sources=[pinned_source(STYLE, "## Names")])
        allowed, _ = self.resume(MemoryReader(READING_FILES, loads=declared), record=record)

        for result in (blocked, section_only):
            self.assert_blocked(result, "load_unpinned", reference(STYLE), None,
                                live(STYLE)["digest"])
        self.assert_complete(allowed)

    def test_load_that_the_author_also_lists_must_be_pinned(self) -> None:
        load = obligation(f"load:{STYLE}", path=STYLE, heading=None, proof="reading")
        record = reading_input(*map(receipt, (*CHAIN, load)), obligations=(*CHAIN, load))
        reader = MemoryReader(READING_FILES, loads={"implementation": [(STYLE, None)]})

        result, _ = self.resume(reader, record=record, sources=[pinned_source(TESTING)])

        self.assertEqual(self.row(result, load["obligation_id"])["origins"], ["author", "derived"])
        self.assert_blocked(result, "load_unpinned", reference(STYLE), None,
                            live(STYLE)["digest"])

    def test_changed_pin_of_another_scope_blocks_too(self) -> None:
        scopes = [reading_scope("planner", "planning", release="release-2"), *chain_scopes()[1:]]

        result = self.before(complete_input(scopes=scopes))

        self.assert_only_gap(result, gap("pin_changed", "planner", "planning"))
        self.assertEqual([self.scope(result, role)["pin_state"]
                          for role in ("planner", "implementer")], ["changed", "unchanged"])


class PurposeTests(ReadingCase):
    def act(self, purpose: str, *, reader: MemoryReader | None = None,
            authority: Json | None = None, remaining: str | None = None,
            record: Json | None = None, **effective: Any) -> Json:
        return self.before({**(record or complete_input()),
                            "scopes": chain_scopes(implementer(**effective)),
                            "action": acting(purpose=purpose, authority=authority,
                                             remaining_reservation=remaining)}, reader)

    def unusable(self) -> dict[str, Json]:
        """Return the arguments of each authority that is absent or no longer current."""
        absent = {path: text for path, text in READING_FILES.items() if path != GRANT}
        grant = pinned_source(GRANT)
        return {"authority_missing": {},
                "authority_changed": {"authority": {**grant, "digest": "0" * 64}},
                "source_missing": {"authority": grant, "reader": MemoryReader(absent)},
                "source_unauthorized": {"authority": pinned_source(OUTSIDE)},
                "authority_revoked": {"authority": grant, "revoked": [reference(GRANT)]}}

    def test_research_needs_a_current_grant_and_a_positive_reservation(self) -> None:
        for remaining in ("1", "0.01"):
            with self.subTest(remaining):
                result = self.act("research", authority=pinned_source(GRANT), remaining=remaining)

                self.assert_complete(result)

    def test_research_without_a_current_grant_is_blocked(self) -> None:
        for reason, arguments in self.unusable().items():
            with self.subTest(reason):
                result = self.act("research", remaining="1", **arguments)

                self.assertEqual(result["decision"], "gaps")
                self.assertIn(gap(reason, "implementer", "implementation"), result["gaps"])

    def test_research_without_a_remaining_reservation_is_blocked(self) -> None:
        for remaining, reason in ((None, "reservation_unknown"), ("0", "reservation_exhausted"),
                                  ("0.00", "reservation_exhausted")):
            with self.subTest(remaining):
                result = self.act("research", authority=pinned_source(GRANT), remaining=remaining)

                self.assert_only_gap(result, gap(reason, "implementer", "implementation"))

    def test_ordinary_action_needs_no_grant(self) -> None:
        self.assert_complete(self.act("ordinary", remaining="0"))

    def test_protective_action_is_allowed_by_its_own_authority_while_gaps_stay(self) -> None:
        result = self.act("protective", authority=pinned_source(GRANT), record=reading_input(),
                          release="release-2", remaining="0")

        self.assertIs(result["protective_action_allowed"], True)
        self.assertEqual((result["decision"], self.ids(result, "missing")),
                         ("gaps", ["keep-evidence", "plan-limits", "write-tests"]))
        self.assertEqual(result["gaps"], [gap("pin_changed", "implementer", "implementation")])

    def test_protective_action_without_a_current_authority_is_not_allowed(self) -> None:
        for reason, arguments in self.unusable().items():
            with self.subTest(reason):
                result = self.act("protective", **arguments)

                self.assertIs(result["protective_action_allowed"], False)
                self.assertEqual(result["decision"], "gaps")
                self.assertIn(gap(reason, "implementer", "implementation"), result["gaps"])

    def test_authority_revoked_in_another_scope_is_not_current(self) -> None:
        for purpose in ("research", "protective"):
            with self.subTest(purpose):
                scopes = chain_scopes()
                scopes[0]["effective"]["revoked"] = [reference(GRANT)]

                result = self.before(complete_input(scopes=scopes, action=acting(
                    purpose=purpose, authority=pinned_source(GRANT), remaining_reservation="1")))

                self.assert_only_gap(
                    result, gap("authority_revoked", "implementer", "implementation"))
                self.assertIs(result["protective_action_allowed"], False)

    def test_other_purposes_never_allow_a_protective_action(self) -> None:
        for purpose in ("ordinary", "research"):
            with self.subTest(purpose):
                result = self.act(purpose, authority=pinned_source(GRANT), remaining="1")

                self.assertIs(result["protective_action_allowed"], False)


class BeforeRecordTests(ReadingCase):
    def test_record_names_its_input_and_its_check(self) -> None:
        record = complete_input()

        result = self.before(record)

        self.assertEqual((result["schema_version"], result["kind"], result["check"]),
                         (1, "coverage", "before"))
        for name in ("project_id", "task_id", "record_id", "revision", "cutoff", "action",
                     "delivered_revision"):
            self.assertEqual(result[name], record[name], msg=name)

    def test_permuted_lists_give_an_identical_record(self) -> None:
        item = obligation("keep-names", path=STYLE, heading="## Names",
                          depends_on=[reference(TESTING, "## Limits"), reference(STYLE)])
        record = observed(
            transfer(), transfer("transfer-2"), transfer("transfer-3"),
            transfer("transfer-3", digest="0" * 64),
            obligations=(*CHAIN, item), waivers=[waiver("keep-names")],
            scopes=chain_scopes(implementer(sources=PinTests.SOURCES, release="release-2",
                                            revoked=[reference(STYLE), reference(TESTING)])))
        record["receipts"].append(receipt(IMPLEMENTED, receipt_id="receipt-2"))
        permuted = copy.deepcopy(record)
        for items in (permuted["receipts"], permuted["transfers"], permuted["scopes"],
                      permuted["author"]["obligations"],
                      permuted["author"]["obligations"][3]["depends_on"],
                      permuted["scopes"][2]["pin"]["sources"],
                      permuted["scopes"][2]["effective"]["revoked"]):
            items.reverse()

        first, second = self.before(record), self.before(permuted)

        self.assertEqual(json.dumps(first), json.dumps(second))
        self.assertEqual(json.dumps(first), json.dumps(self.before(record)))

    def test_conflicts_of_both_kinds_are_sorted(self) -> None:
        rivals = [obligation("keep-verdict", heading=heading) for heading in ("## Limits", None)]
        disputed = [transfer(name, digest=digest) for name in ("transfer-2", "transfer-1")
                    for digest in ("0" * 64, "1" * 64)]

        result = self.before(reading_input(
            receipt(PLANNED), receipt(TESTED), receipt(IMPLEMENTED, transfer_id="transfer-1"),
            obligations=(*CHAIN, *rivals), transfer_observation=known(True), transfers=disputed))

        self.assertEqual(self.ids(result, "conflicting"),
                         ["keep-evidence", "keep-verdict", "keep-verdict"])
        self.assertEqual([row["subject"] for row in result["gaps"]], ["transfer-1", "transfer-2"])

    def test_check_opens_no_file_and_leaves_its_input_unchanged(self) -> None:
        record = observed(transfer())
        original = copy.deepcopy(record)
        blocked = AssertionError("the transform opened a file")

        with (mock.patch("builtins.open", side_effect=blocked),
              mock.patch("io.open", side_effect=blocked),
              mock.patch("os.open", side_effect=blocked)):
            result = self.before(record)

        self.assert_complete(result)
        self.assertEqual(record, original)


class ReadingInputTests(CoverageCase):
    """Receipts, transfers and pins are checked before any source is read."""

    def record(self) -> Json:
        return observed(transfer(), scopes=chain_scopes(implementer(sources=PinTests.SOURCES)))

    def assert_rejected(self, mutations: Mapping[str, Callable[[Json], None]]) -> None:
        self.build(self.record())
        for name, mutate in mutations.items():
            with self.subTest(name):
                record, reader = self.record(), MemoryReader(READING_FILES)
                mutate(record)

                with self.assertRaises(ValueError):
                    self.build(record, reader)
                self.assertEqual((reader.section_calls, reader.load_calls), ([], []))

    def test_fields_of_receipts_and_transfers_are_exact(self) -> None:
        def without(name: str, field: str) -> Callable[[Json], None]:
            return lambda record: record[name][0].pop(field)

        self.assert_rejected({
            **{f"receipts/{field}": without("receipts", field) for field in receipt(PLANNED)},
            **{f"transfers/{field}": without("transfers", field) for field in transfer()},
            **{f"{name}/extra": changed(name, 0, "extra", value="x")
               for name in ("receipts", "transfers")}})

    def test_malformed_values_of_receipts_and_transfers_are_rejected(self) -> None:
        cases = [("receipts", "receipt_id", ""), ("receipts", "role", ""),
                 ("receipts", "phase", "deployment"), ("receipts", "attempt_id", None),
                 ("receipts", "epoch", 0), ("receipts", "epoch", True),
                 ("receipts", "source", reference(TESTING)), ("receipts", "transfer_id", ""),
                 ("receipts", "observed_at", "2026-01-02"), ("transfers", "transfer_id", None),
                 ("transfers", "role", ""), ("transfers", "attempt_id", ""),
                 ("transfers", "epoch", 0), ("transfers", "path", "rules/testing.md"),
                 ("transfers", "start", -1), ("transfers", "start", None),
                 ("transfers", "start", False), ("transfers", "end", 0),
                 ("transfers", "end", 4.5), ("transfers", "digest", "abc"),
                 ("transfers", "observed_at", None)]
        self.assert_rejected({f"{name}/{field}={value!r}": changed(name, 0, field, value=value)
                              for name, field, value in cases})

    def test_repeated_receipt_id_is_rejected(self) -> None:
        self.assert_rejected({"receipts": repeated("receipts")})

    def test_observation_after_the_cutoff_is_rejected(self) -> None:
        self.assert_rejected({f"{name}/{time}": changed(name, 0, "observed_at", value=time)
                              for name in ("receipts", "transfers")
                              for time in ("2026-01-03T00:00:00.5Z", "2026-01-04T00:00:00Z")})

    def test_observation_at_the_cutoff_is_accepted_in_any_precision(self) -> None:
        for cutoff, time in (("2026-01-03T00:00:00Z", "2026-01-03T00:00:00.000Z"),
                             ("2026-01-03T00:00:00.5Z", "2026-01-03T00:00:00.50Z")):
            with self.subTest(time):
                record = {**self.record(), "cutoff": cutoff}
                record["receipts"][0]["observed_at"] = time

                self.assertIn("keep-evidence", self.ids(self.build(record), "expected"))

    def test_transfer_observation_other_than_true_is_rejected(self) -> None:
        self.assert_rejected({repr(value): changed("transfer_observation", value=known(value))
                              for value in (False, 1, 0, "partial", [])})

    def test_reservation_that_is_no_decimal_text_is_rejected(self) -> None:
        self.assert_rejected({repr(value): changed("action", "remaining_reservation", value=value)
                              for value in (1, 1.5, True, "", "-1", "+1", "1e3", "NaN", ".5",
                                            "1.", " 1", "1\n", "١")})

    def test_pin_with_two_entries_for_one_source_is_rejected(self) -> None:
        def second(digest: str) -> Callable[[Json], None]:
            def apply(record: Json) -> None:
                sources = record["scopes"][2]["pin"]["sources"]
                sources.append({**sources[0], "digest": digest})
            return apply

        self.assert_rejected({"other digest": second("0" * 64),
                              "same digest": second(PinTests.SOURCES[0]["digest"])})


VERDICT = obligation("give-verdict", role="reviewer", phase="review", heading="## Review",
                     proof="decision")
WORK = (*CHAIN, VERDICT)
DELIVERED = "commit-1"


def evidence(item: Json, **changes: Any) -> Json:
    """Build the passing evidence that an obligation needs, with changed fields."""
    role, phase = item["role"], item["phase"]
    return {"evidence_id": f"evidence-{role}-{item['obligation_id']}", "revision": 1,
            "role": role, "phase": phase, "obligation_id": item["obligation_id"],
            "attempt_id": f"{role}-{phase}-1", "epoch": 1, "actor": f"{role}-a",
            "kind": item["proof"], "verdict": "pass", "delivered_revision": DELIVERED,
            "inputs": [pinned_source(**source) for source in (item["source"],
                                                              *item["depends_on"])],
            "authority": None, "observed_at": "2026-01-02T12:00:00Z", **changes}


def outcome_input(*items: Json, obligations: Iterable[Json] = WORK, **changes: Any) -> Json:
    """Build an input after a review, with current receipts and the given evidence."""
    listed = list(obligations)
    return coverage_input(*listed, **{
        "review": review(*listed), "receipts": list(map(receipt, listed)),
        "evidence": list(items), "scopes": chain_scopes(), "delivered_revision": known(DELIVERED),
        "action": acting("reviewer", "review"), **changes})


def proven_input(**changes: Any) -> Json:
    return outcome_input(*map(evidence, (TESTED, IMPLEMENTED, VERDICT)), **changes)


def key(item: Json) -> Json:
    return {name: item[name] for name in ("role", "phase", "obligation_id")}


def sealed(record: Json) -> Json:
    """Return a record whose own digest fits its contents again."""
    content = {name: value for name, value in record.items() if name != "record_digest"}
    text = json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {**content, "record_digest": sha256(text.encode())}


class OutcomeCase(ReadingCase):
    def setUp(self) -> None:
        super().setUp()
        for name in ("check_after", "validate_coverage", "compare_arms"):
            if not hasattr(coverage, name):
                self.fail(f"{name} does not exist")

    def after(self, record: Json, reader: MemoryReader | None = None) -> Json:
        """Check a record after its action and require a valid result."""
        result = coverage.check_after(record, reader or MemoryReader(READING_FILES),
                                      engine.evaluate_condition)
        coverage.validate_coverage(result)
        return result

    def prove(self, *items: Json, obligation_: Json = IMPLEMENTED,
              reader: MemoryReader | None = None, **changes: Any) -> Json:
        """Check a complete record in which only these items prove one obligation."""
        others = [item for item in (TESTED, IMPLEMENTED, VERDICT) if key(item) != key(obligation_)]
        listed = [obligation_ if key(item) == key(obligation_) else item for item in WORK]
        return self.after(outcome_input(*map(evidence, others), *items, **{
            "obligations": listed, **changes}), reader)

    def states(self, result: Json, item: Json = IMPLEMENTED) -> tuple[str, ...]:
        """Return the reading, technical and procedural state and the reason of the evidence."""
        row = self.row(result, item["obligation_id"], item["role"])
        return row["reading"], row["technical"], row["procedural"], row["evidence_reason"]

    def assert_open(self, result: Json, name: str, *reasons: str,
                    item: Json = IMPLEMENTED) -> None:
        """Require that one obligation alone is open, in one set and for these reasons."""
        self.assertEqual(result["decision"], "gaps")
        self.assertEqual({other: result[other] for other in ("missing", "stale", "conflicting")}, {
            "missing": [], "stale": [], "conflicting": [],
            name: [{**key(item), "source": item["source"], "reasons": list(reasons)}]})


class EvidenceTests(OutcomeCase):
    def test_current_receipts_and_passing_evidence_are_complete(self) -> None:
        result = self.after(proven_input())

        self.assert_complete(result)
        self.assertEqual({item["obligation_id"]: self.states(result, item) for item in WORK}, {
            "plan-limits": ("current", "not_required", "not_required", None),
            "write-tests": ("current", "passed", "not_required", None),
            "keep-evidence": ("current", "passed", "not_required", None),
            "give-verdict": ("current", "not_required", "passed", None)})
        self.assertEqual(self.row(result)["evidence"], "evidence-implementer-keep-evidence")

    def test_receipt_never_replaces_evidence(self) -> None:
        for item, states in ((IMPLEMENTED, ("current", "missing", "not_required")),
                             (VERDICT, ("current", "not_required", "missing"))):
            with self.subTest(item["obligation_id"]):
                result = self.prove(obligation_=item)

                self.assert_open(result, "missing", "evidence_missing", item=item)
                self.assertEqual(self.states(result, item), (*states, "evidence_missing"))

    def test_evidence_never_replaces_a_missing_or_stale_receipt(self) -> None:
        old = receipt(IMPLEMENTED, source={**IMPLEMENTED["source"], "digest": "0" * 64})
        for state, receipts, reason in (("missing", [], "receipt_missing"),
                                        ("stale", [old], "source_changed")):
            with self.subTest(state):
                result = self.after(proven_input(receipts=[
                    *map(receipt, (PLANNED, TESTED, VERDICT)), *receipts]))

                self.assert_open(result, state, reason)
                self.assertEqual(self.states(result), (state, "passed", "not_required", None))

    def test_worse_state_decides_and_both_reasons_are_named(self) -> None:
        old = receipt(IMPLEMENTED, source={**IMPLEMENTED["source"], "digest": "0" * 64})

        result = self.after(outcome_input(
            *map(evidence, (TESTED, VERDICT)),
            receipts=[*map(receipt, (PLANNED, TESTED, VERDICT)), old]))

        self.assert_open(result, "missing", "source_changed", "evidence_missing")

    def test_reading_obligation_needs_no_evidence_but_a_failure_withholds_it(self) -> None:
        planned = evidence(PLANNED, kind="check", verdict="fail")

        result = self.after(outcome_input(
            *map(evidence, (TESTED, IMPLEMENTED, VERDICT)), planned))

        self.assert_open(result, "missing", "verdict_fail", item=PLANNED)
        self.assertEqual(self.states(result, PLANNED),
                         ("current", "failed", "not_required", "verdict_fail"))

    def test_current_negative_verdict_withholds_coverage_next_to_a_pass(self) -> None:
        for verdict, state in (("fail", "failed"), ("inconclusive", "inconclusive")):
            for time in ("2026-01-02T06:00:00Z", "2026-01-02T18:00:00Z"):
                for name in ("evidence-0", "evidence-z"):
                    with self.subTest(verdict, time=time, name=name):
                        result = self.prove(evidence(IMPLEMENTED), evidence(
                            IMPLEMENTED, evidence_id=name, verdict=verdict, observed_at=time))

                        self.assert_open(result, "missing", f"verdict_{verdict}")
                        self.assertEqual(self.states(result)[1], state)
                        self.assertEqual(self.row(result)["evidence"], name)

    def test_negative_verdict_withholds_coverage_without_the_rules_for_a_pass(self) -> None:
        cases = {"kind": {"kind": "decision"}, "approval": {"kind": "approval"},
                 "carried": {"kind": "carried"}, "no inputs": {"inputs": []},
                 "later epoch": {"epoch": 2},
                 "unreadable input": {"inputs": [pinned_source(OUTSIDE)]}}
        for name, changes in cases.items():
            with self.subTest(name):
                result = self.prove(evidence(IMPLEMENTED), evidence(
                    IMPLEMENTED, evidence_id="evidence-2", verdict="fail", **changes))

                self.assert_open(result, "missing", "verdict_fail")

    def test_author_can_withhold_but_not_give_a_decision(self) -> None:
        own = evidence(VERDICT, evidence_id="evidence-2", actor="implementer-a")
        failed = self.prove(evidence(VERDICT), {**own, "verdict": "fail"}, obligation_=VERDICT)
        passed = self.prove(own, obligation_=VERDICT)

        self.assert_open(failed, "missing", "verdict_fail", item=VERDICT)
        self.assert_open(passed, "missing", "decision_dependent", item=VERDICT)

    def test_decision_needs_an_actor_outside_the_implementation(self) -> None:
        scopes = [*chain_scopes(), reading_scope("writer", "implementation"),
                  reading_scope("fixer", "repair")]
        changed_author = {**author(*WORK), "actor": "author-b"}
        for actor in ("author-b", "implementer-a", "writer-a", "fixer-a"):
            for kind in ("decision", "carried"):
                with self.subTest(actor, kind=kind):
                    result = self.prove(
                        evidence(VERDICT, actor=actor, kind=kind, authority=pinned_source(GRANT)),
                        obligation_=VERDICT, scopes=scopes, author=changed_author)

                    self.assert_open(result, "missing", "decision_dependent", item=VERDICT)

        self.assert_complete(self.prove(evidence(VERDICT, actor="tester-a"), obligation_=VERDICT,
                                        scopes=scopes, author=changed_author))

    def test_worker_may_prove_its_own_check(self) -> None:
        self.assertEqual(evidence(IMPLEMENTED)["actor"], author()["actor"])
        self.assert_complete(self.prove(evidence(IMPLEMENTED)))

    def test_only_the_named_proof_kind_or_carried_evidence_proves(self) -> None:
        grant = pinned_source(GRANT)
        for proof in ("check", "decision", "approval"):
            for kind in ("check", "decision", "approval", "carried"):
                with self.subTest(proof, kind=kind):
                    item = {**VERDICT, "proof": proof}

                    result = self.prove(evidence(item, kind=kind, authority=grant),
                                        obligation_=item)

                    if kind in (proof, "carried"):
                        self.assert_complete(result)
                    else:
                        self.assertEqual(self.ids(result, "missing"), ["give-verdict"])
                        self.assertIn(self.states(result, item)[3],
                                      ("proof_mismatch", "evidence_missing"))

    def test_approval_and_carried_evidence_need_a_current_authority(self) -> None:
        absent = {path: text for path, text in READING_FILES.items() if path != GRANT}
        grant = pinned_source(GRANT)
        cases = {"authority_missing": (None, None),
                 "authority_changed": ({**grant, "digest": "0" * 64}, None),
                 "source_missing": (grant, MemoryReader(absent)),
                 "source_unavailable": (grant, MemoryReader(READING_FILES, unavailable=[GRANT])),
                 "source_unauthorized": (pinned_source(OUTSIDE), None)}
        for kind in ("approval", "carried"):
            item = {**VERDICT, "proof": "approval"}
            for reason, (authority, reader) in cases.items():
                with self.subTest(kind, reason=reason):
                    result = self.prove(evidence(item, kind=kind, authority=authority),
                                        obligation_=item, reader=reader)

                    self.assert_open(result, "missing", reason, item=item)

    def test_authority_revoked_in_any_scope_proves_nothing(self) -> None:
        item = {**VERDICT, "proof": "approval"}
        for kind in ("approval", "carried"):
            for index in range(4):
                with self.subTest(kind, scope=index):
                    scopes = chain_scopes()
                    scopes[index]["effective"]["revoked"] = [reference(GRANT)]

                    result = self.prove(evidence(item, kind=kind, authority=pinned_source(GRANT)),
                                        obligation_=item, scopes=scopes)

                    self.assert_open(result, "missing", "authority_revoked", item=item)

    def test_pass_of_another_scope_or_state_does_not_count(self) -> None:
        old_input = {**pinned_source(STYLE), "digest": "0" * 64}
        own = evidence(IMPLEMENTED)["inputs"]
        cases = {"attempt": ({"attempt_id": "implementer-implementation-2"}, "missing",
                             "evidence_missing"),
                 "later epoch": ({"epoch": 2}, "missing", "epoch_later"),
                 "revision": ({"delivered_revision": "commit-0"}, "stale", "revision_other"),
                 "input": ({"inputs": [*own, old_input]}, "stale", "input_changed")}
        for name, (changes, state, reason) in cases.items():
            with self.subTest(name):
                result = self.prove(evidence(IMPLEMENTED, **changes))

                self.assert_open(result, state, reason)
                self.assertEqual(self.states(result), ("current", state, "not_required", reason))

    def test_pass_for_another_obligation_role_or_phase_does_not_count(self) -> None:
        for name, value in (("obligation_id", "keep-names"), ("role", "tester"),
                            ("phase", "repair")):
            with self.subTest(name):
                result = self.prove(evidence(IMPLEMENTED, **{name: value}))

                self.assert_open(result, "missing", "evidence_missing")

    def test_evidence_of_an_older_epoch_is_stale(self) -> None:
        scopes = chain_scopes()
        scopes[2]["epoch"] = 2
        receipts = [*map(receipt, (PLANNED, TESTED, VERDICT)), receipt(IMPLEMENTED, epoch=2)]

        old = self.prove(evidence(IMPLEMENTED), scopes=scopes, receipts=receipts)
        new = self.prove(evidence(IMPLEMENTED, epoch=2), scopes=scopes, receipts=receipts)

        self.assert_open(old, "stale", "epoch_old")
        self.assert_complete(new)

    def test_outdated_failure_does_not_withhold_a_current_pass(self) -> None:
        old_input = {**pinned_source(STYLE), "digest": "0" * 64}
        for name, changes in (("revision", {"delivered_revision": "commit-0"}),
                              ("input", {"inputs": [old_input]}),
                              ("attempt", {"attempt_id": "implementer-implementation-0"})):
            with self.subTest(name):
                failed = evidence(IMPLEMENTED, evidence_id="evidence-0", verdict="fail", **changes)

                self.assert_complete(self.prove(failed, evidence(IMPLEMENTED)))
                self.assertEqual(self.prove(failed)["decision"], "gaps")

    def test_unknown_delivered_revision_is_proven_by_no_evidence(self) -> None:
        result = self.after(proven_input(delivered_revision=unknown()))

        self.assertEqual(self.ids(result, "missing"),
                         ["keep-evidence", "give-verdict", "write-tests"])
        self.assertEqual(self.states(result)[3], "revision_unknown")

    def test_evidence_with_an_unusable_input_does_not_count(self) -> None:
        own = evidence(IMPLEMENTED)["inputs"]
        cases = {"source_unavailable": (pinned_source(WAIVER),
                                        MemoryReader(READING_FILES, unavailable=[WAIVER])),
                 "source_unauthorized": (pinned_source(OUTSIDE), MemoryReader(READING_FILES)),
                 "source_missing": ({**reference(TESTING, "## Proof"), "digest": "0" * 64},
                                    MemoryReader(READING_FILES))}
        for reason, (source, reader) in cases.items():
            with self.subTest(reason):
                result = self.prove(evidence(IMPLEMENTED, inputs=[*own, source]), reader=reader)

                self.assert_open(result, "missing", reason)
                self.assertNotIn(OUTSIDE, {path for path, _ in reader.section_calls})

    def test_evidence_with_a_revoked_input_does_not_count(self) -> None:
        scopes = chain_scopes()
        scopes[0]["effective"]["revoked"] = [reference(WAIVER)]
        inputs = [*evidence(IMPLEMENTED)["inputs"], pinned_source(WAIVER)]

        result = self.prove(evidence(IMPLEMENTED, inputs=inputs), scopes=scopes)

        self.assert_open(result, "missing", "source_revoked")

    def test_evidence_must_name_the_owner_section_and_every_dependency(self) -> None:
        item = obligation(depends_on=[reference(STYLE, "## Names")])
        names = obligation("keep-names", path=STYLE, heading="## Names")
        complete = evidence(item)["inputs"]
        for name, inputs in (("none", []), ("owner only", complete[:1]),
                             ("dependency only", complete[1:])):
            with self.subTest(name):
                result = self.prove(evidence(item, inputs=inputs), obligation_=item, receipts=[
                    *map(receipt, WORK), receipt(names)])

                self.assert_open(result, "missing", "inputs_incomplete")

        self.assert_complete(self.prove(evidence(item), obligation_=item, receipts=[
            *map(receipt, WORK), receipt(names)]))


class EvidenceRevisionTests(OutcomeCase):
    def test_highest_revision_replaces_the_earlier_verdict(self) -> None:
        for first, second in (("fail", "pass"), ("pass", "fail"), ("pass", "inconclusive")):
            with self.subTest(second):
                items = [evidence(IMPLEMENTED, revision=9, verdict=first),
                         evidence(IMPLEMENTED, revision=10, verdict=second)]

                for result in (self.prove(*items), self.prove(*reversed(items))):
                    if second == "pass":
                        self.assert_complete(result)
                    else:
                        self.assert_open(result, "missing", f"verdict_{second}")

    def test_repeated_record_is_one_revision(self) -> None:
        item = evidence(IMPLEMENTED, inputs=[*evidence(IMPLEMENTED)["inputs"],
                                             pinned_source(STYLE)])
        replayed = {**item, "inputs": item["inputs"][::-1]}

        self.assert_complete(self.prove(item, copy.deepcopy(item), replayed))

    def test_different_records_of_one_revision_are_a_conflict(self) -> None:
        for change in ({"verdict": "fail"}, {"observed_at": "2026-01-02T13:00:00Z"},
                       {"actor": "tester-a"}, {"delivered_revision": "commit-0"}):
            with self.subTest(*change):
                items = [evidence(IMPLEMENTED), evidence(IMPLEMENTED, **change),
                         evidence(IMPLEMENTED, evidence_id="evidence-0")]

                result = self.prove(*items)

                self.assert_open(result, "conflicting", "evidence_conflict")
                self.assertEqual(self.states(result)[1], "conflicting")
                self.assertEqual(result["gaps"], [gap(
                    "evidence_conflict", subject="evidence-implementer-keep-evidence")])

    def test_higher_revision_settles_an_earlier_conflict(self) -> None:
        self.assert_complete(self.prove(
            evidence(IMPLEMENTED), evidence(IMPLEMENTED, verdict="fail"),
            evidence(IMPLEMENTED, revision=2)))

    def test_evidence_id_cannot_move_to_another_obligation(self) -> None:
        failed = evidence(IMPLEMENTED, verdict="fail")
        moved = evidence(TESTED, evidence_id=failed["evidence_id"], revision=2)

        result = self.prove(failed, moved, evidence(IMPLEMENTED, evidence_id="evidence-2"))

        self.assertEqual(self.ids(result, "conflicting"), ["keep-evidence", "write-tests"])
        self.assertEqual(self.only(result, "gaps")["reason"], "evidence_conflict")

    def test_conflict_about_no_expected_obligation_is_a_gap(self) -> None:
        stray = evidence(SHARED)

        result = self.after(proven_input(evidence=[
            *proven_input()["evidence"], stray, {**stray, "verdict": "fail"}]))

        self.assert_only_gap(result, gap("evidence_conflict", subject=stray["evidence_id"]))


class AfterDecisionTests(OutcomeCase):
    def test_requirement_that_the_author_omits_is_open_until_it_is_proven(self) -> None:
        short = author(*CHAIN)
        open_ = self.after(proven_input(author=short, receipts=list(map(receipt, CHAIN)),
                                        evidence=list(map(evidence, (TESTED, IMPLEMENTED)))))
        read = self.after(proven_input(author=short,
                                       evidence=list(map(evidence, (TESTED, IMPLEMENTED)))))
        closed = self.after(proven_input(author=short))

        self.assert_open(open_, "missing", "receipt_missing", "evidence_missing", item=VERDICT)
        self.assertEqual(self.row(open_, "give-verdict", "reviewer")["origins"], ["review"])
        self.assertEqual(open_["for_review"], [key(VERDICT)])
        self.assert_open(read, "missing", "evidence_missing", item=VERDICT)
        self.assert_complete(closed)

    def test_renamed_owner_heading_is_open_until_it_resolves(self) -> None:
        renamed = READING_FILES[TESTING].replace(b"## Evidence", b"## Proof")
        reader = MemoryReader({**READING_FILES, TESTING: renamed})

        result = self.after(proven_input(), reader)

        self.assert_open(result, "missing", "source_missing", "source_missing")
        self.assert_complete(self.after(proven_input()))

    def test_obligation_of_the_review_list_alone_closes_with_a_verified_exclusion(self) -> None:
        extra = obligation("publish-page", role="reviewer", phase="review", path=STYLE,
                           heading=None)
        waived = {**waiver("publish-page"), "role": "reviewer", "phase": "review"}
        lists = {"author": author(*WORK), "review": review(*WORK, extra)}

        open_ = self.after(proven_input(**lists))
        unverified = self.after(proven_input(**lists, waivers=[
            {**waived, "authority": {**waived["authority"], "digest": "0" * 64}}]))
        closed = self.after(proven_input(**lists, waivers=[waived]))

        for result in (open_, unverified):
            self.assert_open(result, "missing", "receipt_missing", "evidence_missing", item=extra)
        self.assert_complete(closed)
        self.assertEqual(self.ids(closed, "excluded"), ["publish-page"])

    def test_waiver_with_an_authority_revoked_in_any_scope_leaves_a_gap(self) -> None:
        for index in range(4):
            with self.subTest(index):
                scopes = chain_scopes()
                scopes[index]["effective"]["revoked"] = [reference(WAIVER)]

                revoked = self.after(proven_input(waivers=[waiver()], scopes=scopes))
                replaced = self.after(proven_input(scopes=scopes, waivers=[waiver(), {
                    **waiver(path=GRANT, content=READING_FILES[GRANT]), "waiver_id": "waiver-2"}]))

                self.assert_only_gap(revoked, gap("pin_changed", "implementer", "implementation"))
                self.assert_complete(replaced)

    def test_every_role_of_the_phase_is_required(self) -> None:
        scopes = [*chain_scopes(), reading_scope("writer", "implementation")]
        listed = (*CHAIN, SHARED)
        proofs = list(map(evidence, (TESTED, IMPLEMENTED)))

        unread = self.after(outcome_input(*proofs, obligations=listed, scopes=scopes,
                                          action=acting(), receipts=list(map(receipt, CHAIN))))
        unproven = self.after(outcome_input(*proofs, obligations=listed, scopes=scopes,
                                            action=acting()))
        closed = self.after(outcome_input(*proofs, evidence(SHARED), obligations=listed,
                                          scopes=scopes, action=acting()))

        self.assert_open(unread, "missing", "receipt_missing", "evidence_missing", item=SHARED)
        self.assert_open(unproven, "missing", "evidence_missing", item=SHARED)
        self.assert_complete(closed)
        for result in (unread, unproven, closed):
            self.assertEqual(result["pending"], [])

    def test_only_an_item_of_a_later_phase_is_pending(self) -> None:
        result = self.after(outcome_input(
            *map(evidence, (TESTED, IMPLEMENTED)), evidence(VERDICT, verdict="fail"),
            action=acting(), receipts=list(map(receipt, CHAIN))))

        self.assert_complete(result)
        self.assertEqual(result["pending"], [{**key(VERDICT), "source": VERDICT["source"],
                                              "reasons": ["phase_later"]}])
        self.assertEqual(self.states(result, VERDICT),
                         ("pending", "not_required", "pending", None))

    def test_list_that_is_not_independent_is_a_named_gap(self) -> None:
        listed = review(*WORK)
        cases = {"absent": None, "dependent": {**listed, "actor": "implementer-a"},
                 "late": {**listed, "sealed_at": "2026-01-02T00:00:00.1Z"},
                 "changed": {**listed, "digest": "0" * 64}}
        for state, value in cases.items():
            with self.subTest(state):
                result = self.after(proven_input(review=value))

                self.assert_only_gap(result, gap(f"review_{state}"))
                self.assertEqual(result["independent_list"], state)

    def test_empty_review_list_is_a_gap(self) -> None:
        result = self.after(proven_input(review=review()))

        self.assert_only_gap(result, gap("review_empty"))
        self.assertEqual(result["independent_list"], "empty")

    def test_worker_of_the_implementation_cannot_write_the_review_list(self) -> None:
        scopes = [*chain_scopes(), reading_scope("writer", "implementation")]

        result = self.after(proven_input(scopes=scopes,
                                         review={**review(*WORK), "actor": "writer-a"}))

        self.assert_only_gap(result, gap("review_dependent"))

    def test_every_problem_of_a_review_list_is_named(self) -> None:
        result = self.after(proven_input(review={
            **review(*WORK), "actor": "implementer-a", "digest": "0" * 64,
            "sealed_at": "2026-01-02T12:00:00Z"}))

        self.assert_only_gap(result, gap("review_changed"), gap("review_dependent"),
                             gap("review_late"))

    def test_list_sealed_at_the_time_of_sharing_is_not_late(self) -> None:
        result = self.after(proven_input(review={
            **review(*WORK), "sealed_at": author()["shared_at"]}))

        self.assert_complete(result)
        self.assertEqual(result["independent_list"], "independent")

    def test_empty_map_is_never_complete(self) -> None:
        for listed in (None, review()):
            with self.subTest(listed is None):
                result = self.after(outcome_input(obligations=(), review=listed))

                self.assertEqual((result["expected"], result["decision"]), ([], "gaps"))
                self.assertIn(gap("obligations_missing", "reviewer", "review"), result["gaps"])

    def test_phase_pin_and_transfer_gaps_stay_after_the_action(self) -> None:
        scopes = chain_scopes(implementer(release="release-2"))
        untested = tuple(item for item in WORK if item is not TESTED)
        sent = transfer()
        cases = {"pin": (proven_input(scopes=scopes),
                         gap("pin_changed", "implementer", "implementation")),
                 "phase": (outcome_input(*map(evidence, (IMPLEMENTED, VERDICT)),
                                         obligations=untested),
                           gap("phase_missing", phase="tests")),
                 "transfer": (proven_input(transfers=[sent, {**sent, "digest": "0" * 64}]),
                              gap("transfer_conflict", subject="transfer-1"))}
        for name, (record, expected) in cases.items():
            with self.subTest(name):
                self.assert_only_gap(self.after(record), expected)

    def test_revoked_owner_source_leaves_a_gap_after_the_action(self) -> None:
        scopes = chain_scopes()
        scopes[0]["effective"]["revoked"] = [reference(STYLE)]

        result = self.after(proven_input(scopes=scopes))

        self.assertIn(gap("pin_changed", "tester", "tests"), result["gaps"])
        self.assertEqual(result["decision"], "gaps")

    def test_grant_is_still_needed_but_a_spent_reservation_is_no_gap(self) -> None:
        def act(purpose: str, authority: Json | None) -> Json:
            return self.after(proven_input(action=acting(
                "reviewer", "review", purpose=purpose, authority=authority,
                remaining_reservation="0")))

        self.assert_complete(act("research", pinned_source(GRANT)))
        for purpose in ("research", "protective"):
            with self.subTest(purpose):
                self.assert_only_gap(act(purpose, None),
                                     gap("authority_missing", "reviewer", "review"))
        self.assertIs(act("protective", pinned_source(GRANT))["protective_action_allowed"], True)


class CoverageRecordTests(OutcomeCase):
    def records(self) -> dict[str, Json]:
        """Return inputs whose results use every set and both shapes of a conflict."""
        rival = obligation("keep-names", path=STYLE, heading="## Names")
        dependent = obligation("keep-limits", heading="## Limits",
                               depends_on=[reference(STYLE), reference(TESTING)])
        later = obligation("keep-memory", role="keeper", phase="memory", path=OUTSIDE)
        waived = obligation("publish-page")
        sent = transfer()
        listed = [*WORK, rival, {**rival, "source": reference(STYLE)}, dependent, later, waived]
        return {
            "complete": proven_input(),
            "nothing": outcome_input(obligations=(), review=None),
            "unread": proven_input(receipts=[]), "unproven": outcome_input(),
            "stale": proven_input(delivered_revision=known("commit-2")),
            "mixed": proven_input(
                author=author(*listed), review=review(*listed), waivers=[waiver("publish-page")],
                receipts=[*map(receipt, (PLANNED, TESTED, VERDICT, dependent)),
                          receipt(IMPLEMENTED, transfer_id="transfer-1")],
                transfer_observation=known(True), transfers=[sent, {**sent, "digest": "0" * 64}],
                scopes=[*chain_scopes(implementer(sources=PinTests.SOURCES, release="release-2")),
                        reading_scope("keeper", "memory")])}

    def mixed(self) -> Json:
        return self.after(self.records()["mixed"])

    def assert_invalid(self, record: Any) -> None:
        with self.assertRaises(ValueError):
            coverage.validate_coverage(record)

    def test_every_built_record_is_valid_for_both_checks(self) -> None:
        for name, record in self.records().items():
            for check in (self.before, self.after):
                with self.subTest(name, check=check.__name__):
                    result = check(record)

                    coverage.validate_coverage(result)
                    coverage.validate_coverage(json.loads(json.dumps(result)))
                    self.assertEqual(result, sealed(result))

    def test_mixed_record_holds_both_shapes_of_a_conflict(self) -> None:
        result = self.mixed()

        self.assertEqual({row["obligation_id"]: set(row) - {*key(row), "source", "reasons"}
                          for row in result["conflicting"]},
                         {"keep-evidence": set(), "keep-names": {"condition", "proof", "origins"}})
        for name in ("covered", "missing", "pending", "excluded", "gaps"):
            self.assertTrue(result[name], msg=name)

    def test_record_without_changes_has_empty_interfaces_and_routes(self) -> None:
        for check in (self.before, self.after):
            result = check(proven_input())

            self.assertEqual((result["interfaces"], result["routes"]), ([], []))

    def test_missing_and_contradictory_keys_go_to_review(self) -> None:
        result = self.mixed()

        expected = {(row["role"], row["phase"], row["obligation_id"])
                    for name in ("missing", "conflicting") for row in result[name]}
        self.assertEqual([tuple(row.values()) for row in result["for_review"]], sorted(expected))
        self.assertEqual(self.after(self.records()["stale"])["for_review"], [])

    def test_observed_set_names_receipts_and_evidence_of_any_key(self) -> None:
        stray = evidence(SHARED)

        result = self.after(proven_input(
            receipts=list(map(receipt, (PLANNED, TESTED, IMPLEMENTED))),
            evidence=[*proven_input()["evidence"], stray]))

        self.assertEqual(result["observed"], [
            {**key(IMPLEMENTED), "receipt": "receipt-implementer-keep-evidence",
             "evidence": ["evidence-implementer-keep-evidence"]},
            {**key(PLANNED), "receipt": "receipt-planner-plan-limits", "evidence": []},
            {**key(VERDICT), "receipt": None, "evidence": ["evidence-reviewer-give-verdict"]},
            {**key(TESTED), "receipt": "receipt-tester-write-tests",
             "evidence": ["evidence-tester-write-tests"]},
            {**key(SHARED), "receipt": None, "evidence": [stray["evidence_id"]]}])

    def test_check_before_an_action_does_not_judge_evidence_or_the_review_list(self) -> None:
        failed = evidence(IMPLEMENTED, verdict="fail")
        for name, items in (("none", []), ("fail", [failed]),
                            ("conflict", [failed, evidence(IMPLEMENTED)])):
            with self.subTest(name):
                result = self.before(outcome_input(*items, review=None))

                self.assert_complete(result)
                self.assertEqual(self.states(result), ("current", "pending", "not_required", None))
                self.assertEqual((result["independent_list"], result["review_digest"]),
                                 ("absent", None))

    def test_measurements_are_shown_and_never_decide(self) -> None:
        measured = {"reason": "Two loads were removed.", "token_count": known(12),
                    "byte_size": known(0), "duration_ms": unknown("no_clock"),
                    "expense_ids": ["expense-1", "expense-2"]}
        sets = ("decision", "covered", "missing", "gaps")
        for record in (proven_input(), outcome_input()):
            plain, shown = self.after(record), self.after({**record, "measurements": measured})

            self.assertEqual((plain["measurements"], shown["measurements"]), ({}, measured))
            self.assertEqual([plain[name] for name in sets], [shown[name] for name in sets])

    def test_input_digest_follows_the_contents_and_not_the_order(self) -> None:
        record = self.records()["mixed"]
        permuted = copy.deepcopy(record)
        for items in (permuted["receipts"], permuted["transfers"], permuted["scopes"],
                      permuted["evidence"], permuted["author"]["obligations"],
                      permuted["review"]["obligations"], permuted["scopes"][1]["pin"]["sources"]):
            items.reverse()

        first, second = self.after(record), self.after(permuted)
        later = self.after({**record, "record_id": "record-b"})

        self.assertEqual(json.dumps(first), json.dumps(second))
        self.assertNotEqual(first["input_digest"], later["input_digest"])

    def test_check_opens_no_file_and_leaves_its_input_unchanged(self) -> None:
        record = self.records()["mixed"]
        original = copy.deepcopy(record)
        blocked = AssertionError("the transform opened a file")

        with (mock.patch("builtins.open", side_effect=blocked),
              mock.patch("io.open", side_effect=blocked),
              mock.patch("os.open", side_effect=blocked)):
            self.after(record)

        self.assertEqual(record, original)

    def test_moved_changed_or_unsupported_record_is_rejected(self) -> None:
        def move(record: Json) -> None:
            record["covered"].append(record["missing"].pop())

        mutations = {"moved id": move, "version": changed("schema_version", value=2),
                     "count": changed("transfers", "static_bytes", "value", value=1),
                     "cutoff": changed("cutoff", value="2026-01-04T00:00:00Z"),
                     "review": changed("review_digest", value="0" * 64),
                     "decision": changed("decision", value="complete"),
                     "kind": changed("kind", value="coverage_input")}
        for name, mutate in mutations.items():
            with self.subTest(name):
                record = self.after(self.records()["unread"])
                mutate(record)

                self.assert_invalid(record)

    def test_contradiction_is_rejected_although_the_digest_fits(self) -> None:
        def drop(name: str) -> Callable[[Json], None]:
            return lambda record: record[name].pop()

        def reverse(name: str) -> Callable[[Json], None]:
            return lambda record: record[name].reverse()

        def cover(record: Json) -> None:
            record["covered"] = sorted(record["covered"] + record["missing"],
                                       key=lambda row: tuple(key(row).values()))
            record.update(missing=[], for_review=[], gaps=[], conflicting=[], stale=[],
                          decision="complete")

        def read(record: Json) -> None:
            record["expected"][0].update(reading="current", reason=None)

        def exclude(record: Json) -> None:
            row, taken = record["excluded"][0], key(record["expected"][0])
            row.update(taken, waiver={**row["waiver"], **taken})

        repeats = {"deliveries": known(1), "repeats": known(1), "transmitted_bytes": known(1),
                   "static_bytes": known(1)}
        mutations = {
            "covered": cover, "state only": read,
            "decision": changed("decision", value="complete"),
            "check": changed("check", value="before"), "gap": lambda record: record["gaps"].pop(0),
            "later action": changed("action", "phase", value="planning"),
            "for review": drop("for_review"), "observed": changed("observed", value=[]),
            "review list": changed("independent_list", value="late"),
            "review digest": changed("review_digest", value=None),
            "unsorted": reverse("expected"), "expected": drop("expected"),
            "missing": drop("missing"), "conflicting": drop("conflicting"),
            "pending": drop("pending"), "pending reason": changed(
                "pending", 0, "reasons", value=["phase_later", "unlisted"]),
            "excluded": changed("excluded", 0, "waiver", value=None),
            "both": exclude,
            "pin": changed("scopes", 0, "pin_state", value="unchanged"),
            "repeat": changed("transfers", value=repeats),
            "protective": changed("protective_action_allowed", value=True),
            "version": changed("schema_version", value=2)}
        for name, mutate in mutations.items():
            with self.subTest(name):
                record = self.mixed()
                mutate(record)

                self.assert_invalid(sealed(record))

    def test_current_reading_with_an_unread_dependency_is_rejected(self) -> None:
        item = obligation(depends_on=[reference(STYLE, "## Names")])
        record = self.prove(evidence(item), obligation_=item, receipts=[
            *map(receipt, WORK), receipt(obligation("keep-names", path=STYLE,
                                                    heading="## Names"))])
        self.assert_complete(record)
        self.row(record)["dependencies"][0].update(reading="missing", reason="receipt_missing")

        self.assert_invalid(sealed(record))

    def test_unread_section_with_a_range_and_action_without_a_scope_are_rejected(self) -> None:
        unread = self.after(proven_input(), MemoryReader(READING_FILES, unavailable=[STYLE]))
        self.row(unread, "write-tests", "tester")["start"] = 0
        unscoped = self.after(proven_input())
        unscoped["scopes"] = [row for row in unscoped["scopes"] if row["role"] != "reviewer"]

        for name, record in (("range", unread), ("scope", unscoped)):
            with self.subTest(name):
                self.assert_invalid(sealed(record))

    def test_record_without_obligations_cannot_claim_to_be_complete(self) -> None:
        record = self.after(self.records()["nothing"])
        record.update(gaps=[], decision="complete")

        self.assert_invalid(sealed(record))

    def test_any_changed_value_is_rejected_with_a_value_error(self) -> None:
        original = self.mixed()

        def places(value: Any, path: tuple[Any, ...] = ()) -> Iterable[tuple[Any, ...]]:
            items = (value.items() if isinstance(value, dict)
                     else enumerate(value) if isinstance(value, list) else ())
            for name, item in items:
                yield (*path, name)
                yield from places(item, (*path, name))

        for path in list(places(original)):
            for value in (None, [], {}, 7, "x"):
                record = copy.deepcopy(original)
                changed(*path, value=value)(record)
                if record == original:
                    continue
                with self.subTest(path, value=value):
                    self.assert_invalid(record)
                    if path != ("record_digest",):
                        try:
                            coverage.validate_coverage(sealed(record))
                        except ValueError:
                            pass

    def test_value_that_is_no_record_is_rejected(self) -> None:
        for value in (None, {}, [], "", 1):
            with self.subTest(repr(value)):
                self.assert_invalid(value)


class EvidenceInputTests(CoverageCase):
    """Evidence and measurements are checked before any source is read."""

    def assert_rejected(self, mutations: Mapping[str, Callable[[Json], None]]) -> None:
        self.build(proven_input())
        for name, mutate in mutations.items():
            with self.subTest(name):
                record, reader = proven_input(), MemoryReader(READING_FILES)
                mutate(record)

                with self.assertRaises(ValueError):
                    self.build(record, reader)
                self.assertEqual((reader.section_calls, reader.load_calls), ([], []))

    def test_fields_of_evidence_are_exact(self) -> None:
        self.assert_rejected({
            "extra": changed("evidence", 0, "extra", value="x"),
            **{field: lambda record, field=field: record["evidence"][0].pop(field)
               for field in evidence(TESTED)}})

    def test_malformed_values_of_evidence_are_rejected(self) -> None:
        source = evidence(TESTED)["inputs"][0]
        cases = [("evidence_id", ""), ("revision", 0), ("revision", True), ("role", ""),
                 ("phase", "deployment"), ("obligation_id", None), ("attempt_id", ""),
                 ("epoch", 0), ("actor", None), ("kind", "reading"), ("kind", "promise"),
                 ("verdict", "passed"), ("verdict", None), ("delivered_revision", None),
                 ("inputs", None), ("inputs", [reference(TESTING)]),
                 ("inputs", [source, {**source, "digest": "0" * 64}]),
                 ("authority", reference(GRANT)), ("observed_at", "2026-01-02"),
                 ("observed_at", "2026-01-03T00:00:00.5Z")]
        self.assert_rejected({f"{field}={value!r}": changed("evidence", 0, field, value=value)
                              for field, value in cases})

    def test_delivered_revision_other_than_text_is_rejected(self) -> None:
        self.assert_rejected({repr(value): changed("delivered_revision", value=known(value))
                              for value in (1, "", True, [])})

    def test_malformed_measurements_are_rejected(self) -> None:
        cases = {"field": {"cost": "1"}, "reason": {"reason": ""}, "no list": {"expense_ids": "x"},
                 "repeated expense": {"expense_ids": ["expense-1", "expense-1"]},
                 "plain count": {"token_count": 4}, "negative": {"token_count": known(-1)},
                 "fraction": {"byte_size": known(1.5)}, "boolean": {"duration_ms": known(True)},
                 "no object": []}
        self.assert_rejected({name: changed("measurements", value=value)
                              for name, value in cases.items()})


class ComparisonTests(OutcomeCase):
    BASELINE = review(*WORK)
    # The author list of both arms leaves out what only the independent list requires.
    SHORT = author(*CHAIN)

    def arm(self, name: str, reader: MemoryReader | None = None, **changes: Any) -> Json:
        return self.after(proven_input(**{"record_id": name, "review": self.BASELINE, **changes}),
                          reader)

    def unproven(self, name: str) -> Json:
        """Return an arm that covers its own list and read the review without a verdict."""
        return self.arm(name, author=self.SHORT,
                        evidence=list(map(evidence, (TESTED, IMPLEMENTED))))

    def comparison(self, control: Json | None = None, candidate: Json | None = None,
                   **changes: Any) -> Json:
        return {"schema_version": 1, "kind": "coverage_comparison", "baseline": self.BASELINE,
                "arms": {"control": control or self.arm("control"),
                         "candidate": candidate or self.arm("candidate")},
                "treatment_differences": [], "resources": {"control": {}, "candidate": {}},
                **changes}

    def compare(self, control: Json | None = None, candidate: Json | None = None,
                **changes: Any) -> Json:
        return coverage.compare_arms(self.comparison(control, candidate, **changes))

    def assert_result(self, result: Json, equivalence: str,
                      *reasons: tuple[str, str | None]) -> None:
        self.assertEqual((result["equivalence"], [(row["reason"], row["arm"])
                                                  for row in result["reasons"]]),
                         (equivalence, list(reasons)))

    def test_two_complete_arms_of_one_baseline_are_equal(self) -> None:
        control, candidate = self.arm("control"), self.arm("candidate", author=self.SHORT)

        result = self.compare(control, candidate)

        self.assert_result(result, "equal")
        self.assertEqual((result["schema_version"], result["kind"]),
                         (1, "coverage_comparison_result"))
        for name, record in (("control", control), ("candidate", candidate)):
            self.assertEqual(result["arms"][name], {
                "record_digest": record["record_digest"], "decision": "complete",
                "missing": [], "extra": [], "disputed": [], "stale": []})
        self.assertEqual(result["baseline"], {
            name: value for name, value in self.BASELINE.items() if name != "obligations"})

    def test_cheaper_arm_without_verifier_evidence_is_denied(self) -> None:
        candidate = self.unproven("candidate")

        result = self.compare(candidate=candidate, resources={
            "control": {"token_count": known(9000)}, "candidate": {"token_count": known(10)}})

        own = {item["obligation_id"] for item in self.SHORT["obligations"]}
        self.assertLessEqual(own, set(self.ids(candidate, "covered")))
        self.assert_result(result, "denied", ("obligation_missing", "candidate"),
                           ("arm_incomplete", "candidate"))
        self.assertEqual(result["arms"]["candidate"]["missing"], [key(VERDICT)])
        self.assertEqual(result["arms"]["control"]["missing"], [])
        self.assertEqual(result["resources"]["candidate"], {"token_count": known(10)})

    def test_verdict_that_both_arms_omit_is_missing_in_both(self) -> None:
        arms = self.unproven("control"), self.unproven("candidate")

        result = self.compare(*arms)

        self.assert_result(result, "denied", *((reason, arm) for arm in ("control", "candidate")
                                               for reason in ("obligation_missing",
                                                              "arm_incomplete")))
        for name in ("control", "candidate"):
            self.assertEqual(result["arms"][name]["missing"], [key(VERDICT)])
        self.assertEqual(self.compare(*arms, baseline=None)["equivalence"], "unknown")

    def test_comparison_without_a_baseline_is_unknown(self) -> None:
        result = self.compare(baseline=None)

        self.assert_result(result, "unknown", ("baseline_missing", None))
        self.assertIsNone(result["baseline"])
        self.assertIsNone(result["arms"]["control"]["extra"])

    def used(self, baseline: Json) -> Json:
        """Compare two arms that both used the given baseline."""
        return self.compare(*(self.arm(name, review=baseline)
                              for name in ("control", "candidate")), baseline=baseline)

    def test_baseline_sealed_after_the_start_of_work_is_unknown(self) -> None:
        late = {**self.BASELINE, "sealed_at": "2026-01-01T12:00:00.1Z"}
        equal = {**self.BASELINE, "sealed_at": self.BASELINE["work_started_at"]}

        self.assert_result(self.used(late), "unknown", ("baseline_late", None))
        self.assert_result(self.used(equal), "equal")

    def test_changed_or_empty_baseline_is_unknown(self) -> None:
        for reason, baseline in (("baseline_changed", {**self.BASELINE, "digest": "0" * 64}),
                                 ("baseline_empty", review())):
            with self.subTest(reason):
                result = self.used(baseline)

                self.assertEqual(result["equivalence"], "unknown")
                self.assertEqual(result["reasons"][0], {"reason": reason, "arm": None})

    def test_baseline_that_an_arm_did_not_use_is_unknown(self) -> None:
        extra = obligation("keep-names", path=STYLE, heading="## Names")
        others = {"shorter": review(*CHAIN), "longer": review(*WORK, extra),
                  "sealed earlier": {**self.BASELINE, "sealed_at": "2025-12-31T00:00:00Z"},
                  "other verifier": {**self.BASELINE, "actor": "reviewer-b"},
                  "other assignment": {**self.BASELINE, "assignment_id": "assignment-2"}}
        for name, baseline in others.items():
            with self.subTest(name):
                both = self.compare(baseline=baseline)
                one = self.compare(self.arm("control", review=baseline), baseline=baseline)

                for result, arms in ((both, ("control", "candidate")), (one, ("candidate",))):
                    self.assertEqual(result["equivalence"], "unknown")
                    self.assertEqual([row["arm"] for row in result["reasons"]
                                      if row["reason"] == "baseline_not_used"], list(arms))

    def test_arm_without_a_review_list_is_unknown(self) -> None:
        result = self.compare(candidate=self.arm("candidate", review=None))

        self.assertEqual(result["equivalence"], "unknown")
        self.assertIn({"reason": "baseline_not_used", "arm": "candidate"}, result["reasons"])

    def test_different_cutoffs_are_unknown(self) -> None:
        later = self.arm("candidate", cutoff="2026-01-04T00:00:00Z")
        same = self.arm("candidate", cutoff="2026-01-03T00:00:00.000Z")

        self.assert_result(self.compare(candidate=later), "unknown", ("cutoff_differs", None))
        self.assert_result(self.compare(candidate=same), "equal")

    def test_records_of_different_work_are_unknown(self) -> None:
        keeper = obligation("keep-memory", role="reviewer", phase="memory")
        cases = {"project": ({"project_id": "project-b"}, "task_differs"),
                 "task": ({"task_id": "task-b"}, "task_differs"),
                 "phase": ({"action": acting("reviewer", "memory"),
                            "scopes": [*chain_scopes(), reading_scope("reviewer", "memory")],
                            "author": author(*WORK, keeper),
                            "receipts": list(map(receipt, (*WORK, keeper))),
                            "evidence": list(map(evidence, (TESTED, IMPLEMENTED, VERDICT,
                                                            keeper)))}, "action_differs")}
        for name, (changes, reason) in cases.items():
            with self.subTest(name):
                self.assert_result(self.compare(candidate=self.arm("candidate", **changes)),
                                   "unknown", (reason, None))

    def test_one_record_cannot_stand_for_both_arms(self) -> None:
        for candidate in (self.arm("control"), self.arm("control", author=self.SHORT)):
            self.assert_result(self.compare(candidate=candidate), "unknown",
                               ("arm_repeated", None))

        self.assert_result(self.compare(candidate=self.arm("control", revision=2)), "unknown",
                           ("arm_repeated", None))

    def test_unknown_outweighs_denied_and_both_are_named(self) -> None:
        candidate = self.arm("candidate", cutoff="2026-01-04T00:00:00Z", evidence=[])

        self.assert_result(self.compare(candidate=candidate), "unknown", ("cutoff_differs", None),
                           ("obligation_missing", "candidate"), ("arm_incomplete", "candidate"))

    def test_extra_covered_obligation_of_one_arm_is_shown(self) -> None:
        extra = obligation("keep-names", path=STYLE, heading="## Names")
        proofs = [*map(evidence, (TESTED, IMPLEMENTED, VERDICT))]

        covered = self.compare(candidate=self.arm(
            "candidate", author=author(*WORK, extra), receipts=[*map(receipt, (*WORK, extra))],
            evidence=[*proofs, evidence(extra)]))
        open_ = self.compare(candidate=self.arm("candidate", author=author(*WORK, extra)))

        self.assert_result(covered, "equal")
        self.assertEqual(covered["arms"]["candidate"]["extra"], [key(extra)])
        self.assertEqual(covered["arms"]["control"]["extra"], [])
        self.assertEqual(open_["equivalence"], "denied")

    def test_obligation_that_one_arm_alone_excludes_is_denied(self) -> None:
        waived = {"waivers": [waiver()]}

        result = self.compare(candidate=self.arm("candidate", **waived))
        both = self.compare(self.arm("control", **waived), self.arm("candidate", **waived))

        self.assert_result(result, "denied", ("exclusion_differs", "candidate"))
        self.assert_result(both, "equal")

    def test_load_that_one_arm_alone_excludes_is_denied(self) -> None:
        load = obligation(f"load:{STYLE}", path=STYLE, heading=None, proof="reading")
        reader = MemoryReader(READING_FILES, loads={"implementation": [(STYLE, CONDITION)]})
        arms = [self.arm(name, reader, features={"task.tests": known(value)},
                         receipts=[*map(receipt, WORK), receipt(load)],
                         scopes=chain_scopes(implementer(sources=PinTests.SOURCES)))
                for name, value in (("control", "required"), ("candidate", "absent"))]

        result = self.compare(*arms)

        self.assertEqual([arm["decision"] for arm in arms], ["complete", "complete"])
        self.assert_result(result, "denied", ("exclusion_differs", "candidate"))
        for name in ("control", "candidate"):
            self.assertEqual(result["arms"][name]["extra"], [key(load)])

    def test_exclusion_that_the_other_arm_does_not_know_is_only_shown(self) -> None:
        extra = obligation("publish-page")

        result = self.compare(candidate=self.arm("candidate", author=author(*WORK, extra),
                                                 waivers=[waiver("publish-page")]))

        self.assert_result(result, "equal")
        self.assertEqual(result["arms"]["candidate"]["extra"], [key(extra)])

    def test_baseline_obligation_of_a_later_phase_is_missing(self) -> None:
        arms = [self.arm(name, action=acting()) for name in ("control", "candidate")]

        result = self.compare(*arms)

        self.assertEqual([arm["decision"] for arm in arms], ["complete", "complete"])
        self.assert_result(result, "denied", ("obligation_missing", "control"),
                           ("obligation_missing", "candidate"))
        self.assertEqual(result["arms"]["candidate"]["missing"], [key(VERDICT)])

    def test_baseline_obligation_that_a_record_lacks_is_missing(self) -> None:
        candidate = self.arm("candidate")
        for name in ("expected", "covered", "observed"):
            candidate[name] = [row for row in candidate[name]
                               if row["obligation_id"] != "write-tests"]
        candidate["gaps"] = [gap("phase_missing", phase="tests")]
        candidate["decision"] = "gaps"

        result = self.compare(candidate=sealed(candidate))

        self.assert_result(result, "denied", ("obligation_missing", "candidate"),
                           ("arm_incomplete", "candidate"))
        self.assertEqual(result["arms"]["candidate"]["missing"], [key(TESTED)])

    def test_disputed_and_stale_keys_are_shown_for_each_arm(self) -> None:
        rival = obligation(path=STYLE, heading="## Names")
        disputed = self.arm("control", author=author(*WORK, rival))
        stale = self.arm("candidate", evidence=[
            *map(evidence, (TESTED, VERDICT)),
            evidence(IMPLEMENTED, delivered_revision="commit-0")])

        result = self.compare(disputed, stale)

        self.assert_result(result, "denied", ("arm_incomplete", "control"),
                           ("arm_incomplete", "candidate"))
        empty = {"missing": [], "extra": [], "disputed": [], "stale": []}
        for name, record, found in (("control", disputed, {"disputed": [key(IMPLEMENTED)]}),
                                    ("candidate", stale, {"stale": [key(IMPLEMENTED)]})):
            self.assertEqual(result["arms"][name], {
                **empty, "record_digest": record["record_digest"], "decision": "gaps", **found})

    def test_treatment_differences_and_resources_never_decide(self) -> None:
        differences = [{"name": "release", "control": "release-1", "candidate": "release-2"},
                       {"name": "effort", "control": "high", "candidate": "low"}]
        resources = {"control": {"token_count": known(1), "expense_ids": ["expense-1"]},
                     "candidate": {"token_count": unknown(), "duration_ms": known(5)}}
        for control, equivalence in ((None, "equal"), (self.unproven("control"), "denied")):
            result = self.compare(control, treatment_differences=differences, resources=resources)

            self.assertEqual(result["equivalence"], equivalence)
            self.assertCountEqual(result["treatment_differences"], differences)
            self.assertEqual(result["resources"], resources)

    def test_record_changed_after_it_was_built_is_rejected(self) -> None:
        later = self.arm("candidate", cutoff="2026-01-04T00:00:00Z")
        later["cutoff"] = "2026-01-03T00:00:00Z"
        other = self.arm("candidate", review=review(*CHAIN))
        other["review_digest"] = self.arm("control")["review_digest"]
        unproven = self.unproven("candidate")
        unproven["decision"] = "complete"
        for name, candidate in (("cutoff", later), ("baseline", other), ("decision", unproven)):
            with self.subTest(name), self.assertRaises(ValueError):
                self.compare(candidate=candidate)

    def test_record_of_the_check_before_an_action_is_no_arm(self) -> None:
        record = self.before(proven_input(record_id="candidate", review=self.BASELINE))

        self.assertEqual(record["decision"], "complete")
        with self.assertRaises(ValueError):
            self.compare(candidate=record)

    def test_malformed_comparison_is_rejected(self) -> None:
        difference = {"name": "release", "control": "a", "candidate": "b"}
        mutations = {
            **{name: lambda record, name=name: record.pop(name) for name in self.comparison()},
            "extra": changed("extra", value="x"), "version": changed("schema_version", value=2),
            "other kind": changed("kind", value="coverage"),
            "one arm": lambda record: record["arms"].pop("control"),
            "third arm": changed("arms", "other", value=self.arm("other")),
            "no record": changed("arms", "control", value=None),
            "no baseline fields": changed("baseline", value={}),
            "difference": changed("treatment_differences", value=["release"]),
            "repeated difference": changed("treatment_differences",
                                           value=[difference, difference]),
            "resource": changed("resources", "control", value={"token_count": 5}),
            "resources": changed("resources", value={"control": {}})}
        for name, mutate in mutations.items():
            with self.subTest(name):
                record = self.comparison()
                mutate(record)

                with self.assertRaises(ValueError):
                    coverage.compare_arms(record)

    def test_comparison_is_repeatable_and_leaves_its_input_unchanged(self) -> None:
        differences = [{"name": name, "control": "a", "candidate": "b"} for name in ("x", "y")]
        record = self.comparison(treatment_differences=differences)
        original = copy.deepcopy(record)
        permuted = {**record, "treatment_differences": differences[::-1],
                    "baseline": {**self.BASELINE,
                                 "obligations": self.BASELINE["obligations"][::-1]}}

        first, second = coverage.compare_arms(record), coverage.compare_arms(permuted)

        self.assertEqual(json.dumps(first), json.dumps(second))
        self.assertEqual(record, original)


METER_CONTRACT = reference(CONTRACTS, "## Meter")
REPORT_CONTRACT = reference(CONTRACTS, "## Report")
CHECK_CONTRACT = reference(CONTRACTS, "## Combined check")
SURFACES = {
    "code": ("interface_consumers", "tests", "integration"),
    "documentation": ("audience", "page", "parser", "help_text", "rendered_examples",
                      "incoming_links", "generation", "publication"),
    "repair": ("reproduction", "reuse_sites", "integrated_revision", "memory", "publication")}
SECTIONS = (reference(TESTING, "## Evidence"), reference(TESTING, "## Limits"),
            reference(TESTING, "## Review"), reference(STYLE, "## Names"), reference(STYLE),
            reference(PAGE), reference(PARSER), METER_CONTRACT, REPORT_CONTRACT, CHECK_CONTRACT)


def contract_id(contract: Json) -> str:
    return f"contract:{contract['path']} → {contract['heading']}"


def interface(*restrictions: str, interface_id: str = "report-format", **changes: Any) -> Json:
    """Build an interface whose consumer has the given restrictions."""
    return {"interface_id": interface_id, "producer": "meter", "consumers": ["report"],
            "verification_owner": "checker", "parties": [
                {"party_id": "meter", "contract": METER_CONTRACT, "obligation_ids": []},
                {"party_id": "report", "contract": REPORT_CONTRACT,
                 "obligation_ids": list(restrictions)},
                {"party_id": "checker", "contract": CHECK_CONTRACT, "obligation_ids": []}],
            **changes}


def change(change_id: str = "change-1", route: str = "code", **changes: Any) -> Json:
    """Build a change that promises nothing new and follows no finding."""
    return {"change_id": change_id, "route": route,
            "path": PARSER if route == "code" else PAGE, "interfaces": [],
            "promises_behavior": known(False), "after_finding": None, "reuse_sites": known([]),
            "publication_required": known(False), **changes}


def on_surface(name: str, of: Json, site: str | None = None) -> Json:
    return {"change_id": of["change_id"], "route": of["route"], "surface": name, "site": site}


def surface_item(name: str, of: Json, site: str | None = None, **changes: Any) -> Json:
    """Build a checked obligation of the reviewer for one surface of a change."""
    obligation_id = "-".join(filter(None, (of["change_id"], of["route"], name, site)))
    return {**obligation(obligation_id, **{"role": "reviewer", "phase": "review",
                                           "heading": "## Review", **changes}),
            "surfaces": [on_surface(name, of, site)]}


def surface_items(of: Json, *names: str) -> list[Json]:
    return [surface_item(name, of) for name in names or SURFACES[of["route"]]]


def change_scopes() -> list[Json]:
    scopes = [*chain_scopes(), reading_scope("keeper", "memory")]
    return [{**item, "authorized_paths": [*item["authorized_paths"], PAGE, PARSER, CONTRACTS]}
            for item in scopes]


def change_input(*items: Json, changes: Iterable[Json] = (), interfaces: Iterable[Json] = (),
                 files: Mapping[str, bytes] = READING_FILES, **fields: Any) -> Json:
    """Build an input after a review in which every section is read and every item is proven."""
    listed, recorded = [*WORK, *items], list(changes)
    scopes = change_scopes()
    reader = MemoryReader(files)

    def pin(source: Json) -> Json:
        return {**source, "digest": reader.section(**source)["digest"]}

    def inputs(item: Json) -> list[Json]:
        named = [(entry["change_id"], entry["route"]) for entry in item["surfaces"]]
        sources = [item["source"], *item["depends_on"],
                   *(reference(entry["path"]) for entry in recorded
                     if (entry["change_id"], entry["route"]) in named)]
        return [pin(json.loads(text)) for text in sorted({json.dumps(source)
                                                         for source in sources})]

    receipts = [{**receipt(IMPLEMENTED), "receipt_id": f"receipt-{owner['role']}-{number}",
                 "role": owner["role"], "phase": owner["phase"],
                 "attempt_id": owner["attempt_id"], "source": pin(source)}
                for owner in scopes for number, source in enumerate(SECTIONS)]
    return outcome_input(
        *(evidence(item, inputs=inputs(item)) for item in listed if item["proof"] != "reading"),
        obligations=listed, **{"scopes": scopes, "receipts": receipts, "changes": recorded,
                               "interfaces": list(interfaces), **fields})


def without_receipt(record: Json, *sources: Json) -> Json:
    """Return an input in which no role has read these sections."""
    return {**record, "receipts": [
        item for item in record["receipts"]
        if reference(item["source"]["path"], item["source"]["heading"]) not in sources]}


def without_evidence(record: Json, *items: Json) -> Json:
    ids = {evidence(item)["evidence_id"] for item in items}
    return {**record, "evidence": [item for item in record["evidence"]
                                   if item["evidence_id"] not in ids]}


def surface_waiver(item: Json) -> Json:
    return {**waiver(item["obligation_id"]), "waiver_id": f"waiver-{item['obligation_id']}",
            "role": item["role"], "phase": item["phase"]}


class ChangeCase(OutcomeCase):
    def before(self, record: Json, reader: MemoryReader | None = None) -> Json:
        """Check a record before its action and require a valid result."""
        result = super().before(record, reader)
        coverage.validate_coverage(result)
        return result

    def implementing(self, record: Json, reader: MemoryReader | None = None) -> Json:
        return self.before({**record, "action": acting()}, reader)

    def subjects(self, result: Json, reason: str) -> list[str]:
        return sorted(row["subject"] for row in result["gaps"] if row["reason"] == reason)

    def route(self, result: Json, name: str = "code") -> Json:
        rows = [row for row in result["routes"] if row["route"] == name]
        self.assertEqual(len(rows), 1, msg=repr(result["routes"]))
        return rows[0]

    def surfaces(self, result: Json, name: str = "code",
                 change_id: str = "change-1") -> dict[Any, tuple[str, str | None]]:
        """Return state and reason of each surface of one change, with the site if it has one."""
        rows = [row for row in self.route(result, name)["changes"]
                if row["change_id"] == change_id]
        self.assertEqual(len(rows), 1)
        return {(row["surface"], row["site"]) if row["site"] else row["surface"]:
                (row["state"], row["reason"]) for row in rows[0]["surfaces"]}

    def reasons(self, result: Json, name: str, role: str = "implementer") -> dict[str, list[str]]:
        return {row["obligation_id"]: row["reasons"] for row in result[name]
                if row["role"] == role}


class InterfaceExpansionTests(ChangeCase):
    CHANGE = change(interfaces=["report-format"])
    CONTRACT_IDS = sorted(map(contract_id, (METER_CONTRACT, REPORT_CONTRACT, CHECK_CONTRACT)))

    def record(self, *restrictions: str, items: Iterable[Json] = (), **fields: Any) -> Json:
        return change_input(*items, changes=[self.CHANGE], interfaces=[interface(*restrictions)],
                            **fields)

    def test_contract_and_restriction_of_a_consumer_are_missing_before_implementation(self) -> None:
        record = without_receipt(self.record("no-new-column"), REPORT_CONTRACT)

        result = self.implementing(record)

        self.assertEqual(result["decision"], "gaps")
        self.assertEqual(result["missing"], [
            {**key(IMPLEMENTED), "obligation_id": name, "source": REPORT_CONTRACT,
             "reasons": [reason]}
            for name, reason in ((contract_id(REPORT_CONTRACT), "receipt_missing"),
                                 ("no-new-column", "obligation_unlisted"))])

    def test_contract_of_every_party_is_expected_from_implementation_on(self) -> None:
        result = self.build(self.record(), MemoryReader(READING_FILES))

        rows = [row for row in result["expected"] if "change" in row["origins"]]
        self.assertEqual({(row["role"], row["phase"]) for row in rows},
                         {("implementer", "implementation"), ("reviewer", "review"),
                          ("keeper", "memory")})
        for role in ("implementer", "reviewer", "keeper"):
            self.assertEqual([row["obligation_id"] for row in rows if row["role"] == role],
                             self.CONTRACT_IDS)
        self.assertEqual({(row["proof"], row["condition"], *row["origins"]) for row in rows},
                         {("reading", None, "change")})

    def test_expanded_items_have_the_reading_states_of_listed_items(self) -> None:
        name = contract_id(REPORT_CONTRACT)
        edited = MemoryReader({**READING_FILES, CONTRACTS: READING_FILES[CONTRACTS].replace(
            b"Read every column.", b"Read two columns.")})
        record = self.record()

        current, stale = self.implementing(record), self.implementing(record, edited)

        self.assert_complete(current)
        self.assertEqual(self.row(current, name)["reading"], "current")
        self.assertIsNotNone(self.row(current, name)["receipt"])
        self.assertEqual(self.row(current, name, "reviewer")["reading"], "pending")
        self.assertEqual(self.reasons(stale, "stale"), {name: ["source_changed"]})

    def test_unlisted_restriction_stays_missing_until_a_list_names_it(self) -> None:
        listed = obligation("no-new-column", role="planner", phase="planning",
                            heading="## Limits", proof="reading",
                            depends_on=[reference(STYLE, "## Names")])

        unlisted = self.implementing(self.record("no-new-column"))
        found = self.implementing(self.record("no-new-column", items=[listed]))
        unread = self.implementing(without_receipt(
            self.record("no-new-column", items=[listed]), listed["source"]))

        self.assertEqual(self.reasons(unlisted, "missing"),
                         {"no-new-column": ["obligation_unlisted"]})
        self.assertIn(["phase_later", "obligation_unlisted"],
                      self.reasons(unlisted, "pending", "reviewer").values())
        self.assert_complete(found)
        row = self.row(found, "no-new-column")
        self.assertEqual((row["source"], row["proof"], row["origins"], row["depends_on"]),
                         (listed["source"], "reading", ["change"], listed["depends_on"]))
        self.assertEqual(self.reasons(unread, "missing"),
                         {"no-new-column": ["receipt_missing"]})

    def test_restriction_that_two_contracts_share_is_missing_once(self) -> None:
        shared = interface("no-new-column")
        shared["parties"][0].update(contract=reference(CONTRACTS),
                                    obligation_ids=["no-new-column"])

        result = self.implementing(change_input(changes=[self.CHANGE], interfaces=[shared]))

        self.assertEqual(self.ids(result, "conflicting"), [])
        self.assertEqual(self.reasons(result, "missing"), {
            f"contract:{CONTRACTS}": ["receipt_missing"],
            "no-new-column": ["obligation_unlisted"]})

    def test_restriction_of_the_role_itself_keeps_its_proof(self) -> None:
        result = self.after(self.record("keep-evidence"))

        row = self.row(result)
        self.assertEqual((row["proof"], row["origins"], row["technical"]),
                         ("check", ["author", "change", "review"], "passed"))
        self.assertEqual(self.row(result, role="reviewer")["proof"], "reading")

    def test_expanded_items_follow_the_rules_of_waivers(self) -> None:
        for name in (contract_id(REPORT_CONTRACT), "no-new-column"):
            with self.subTest(name):
                record = without_receipt(self.record("no-new-column"), REPORT_CONTRACT)
                changed_authority = waiver(name, content=b"# Waiver\n\nWithdrawn.\n")

                waived = self.implementing({**record, "waivers": [waiver(name)]})
                refused = self.implementing({**record, "waivers": [changed_authority]})

                self.assertNotIn(name, self.reasons(waived, "missing"))
                self.assertEqual(self.only(waived, "excluded")["obligation_id"], name)
                self.assertIn(name, self.reasons(waived, "pending", "reviewer"))
                self.assertIn(name, self.reasons(refused, "missing"))

    def test_expanded_restriction_follows_the_condition_of_its_record(self) -> None:
        listed = obligation("no-new-column", role="planner", phase="planning",
                            heading="## Limits", proof="reading", condition=CONDITION)
        for value, name in (({}, "expected"), ({"task.tests": known("absent")}, "excluded")):
            with self.subTest(name):
                result = self.build(self.record("no-new-column", items=[listed], features=value),
                                    MemoryReader(READING_FILES))

                self.assertEqual({row["role"] for row in result[name]
                                  if row["obligation_id"] == "no-new-column"},
                                 {"planner", "implementer", "reviewer", "keeper"})

    def test_list_cannot_give_a_contract_another_owner_or_condition(self) -> None:
        name = contract_id(REPORT_CONTRACT)
        for reason, claim in (
                ("owner_conflict", obligation(name, heading="## Limits", proof="reading")),
                ("condition_conflict", obligation(name, proof="reading", condition=CONDITION,
                                                  **REPORT_CONTRACT))):
            with self.subTest(reason):
                result = self.implementing(self.record(
                    items=[claim], features={"task.tests": known("absent")}))

                self.assertEqual(self.reasons(result, "conflicting"), {name: [reason]})
                self.assertEqual(result["decision"], "gaps")

    def test_revoked_or_unauthorized_contract_blocks(self) -> None:
        record = self.record()
        revoked, closed = copy.deepcopy(record), copy.deepcopy(record)
        revoked["scopes"][2]["effective"]["revoked"] = [reference(CONTRACTS)]
        closed["scopes"][2]["authorized_paths"].remove(CONTRACTS)

        result = self.implementing(revoked)

        self.assertIn(gap("pin_changed", "implementer", "implementation"), result["gaps"])
        self.assertEqual(self.reasons(self.implementing(closed), "missing"),
                         {name: ["source_unauthorized"] for name in self.CONTRACT_IDS})

    def test_interface_that_no_change_names_adds_nothing(self) -> None:
        record = change_input(changes=[change()], interfaces=[interface("no-new-column")])

        result = self.implementing(record)

        self.assert_complete(result)
        self.assertEqual(self.route(result)["decision"], "pending")
        self.assertEqual(result["interfaces"], [])
        self.assertFalse([row for row in result["expected"] if "change" in row["origins"]])

    def test_change_of_an_interface_without_a_record_is_a_gap_in_every_phase(self) -> None:
        for route in ("code", "documentation"):
            record = change_input(changes=[change(route=route, interfaces=["report-format"])])
            for role, phase in (("planner", "planning"), ("implementer", "implementation")):
                with self.subTest(route, phase=phase):
                    result = self.before({**record, "action": acting(role, phase)})

                    self.assert_only_gap(result, gap("interface_unknown",
                                                     subject="report-format"))

    def test_expanded_items_are_no_obligations_of_the_acting_role(self) -> None:
        record = self.record()
        record["author"]["obligations"] = [PLANNED, TESTED]
        record["review"] = None

        result = self.implementing(record)

        self.assertEqual([row["obligation_id"] for row in result["expected"]
                          if row["role"] == "implementer"], self.CONTRACT_IDS)
        self.assert_only_gap(result, gap("obligations_missing", "implementer", "implementation"))

    def test_record_has_one_row_for_each_changed_interface(self) -> None:
        shared = interface("no-new-column")
        other = interface(interface_id="help-format", consumers=["report", "site"], parties=[
            *interface()["parties"],
            {"party_id": "site", "contract": METER_CONTRACT, "obligation_ids": []}])
        unused = interface(interface_id="unused")
        changes = [change(interfaces=["report-format", "help-format"]),
                   change("change-2", "documentation", interfaces=["report-format"])]

        for check in (self.before, self.after):
            result = check(change_input(changes=changes, interfaces=[shared, other, unused]))

            rows = {row["interface_id"]: row for row in result["interfaces"]}
            self.assertEqual(sorted(rows), [row["interface_id"] for row in result["interfaces"]])
            self.assertEqual(set(rows), {"report-format", "help-format"})
            for given in (shared, other):
                row = rows[given["interface_id"]]
                self.assertEqual(set(row), {*given, "changes"})
                self.assertEqual((row["producer"], row["consumers"], row["verification_owner"]),
                                 ("meter", given["consumers"], "checker"))
                self.assertCountEqual(row["parties"], given["parties"])
            self.assertEqual(rows["report-format"]["changes"], [
                {"change_id": "change-1", "route": "code"},
                {"change_id": "change-2", "route": "documentation"}])

    def test_interface_without_consumers_still_needs_a_consumer_surface(self) -> None:
        lonely = interface(consumers=[], parties=[
            party for party in interface()["parties"] if party["party_id"] != "report"])

        result = self.after(change_input(*surface_items(self.CHANGE, "tests", "integration"),
                                         changes=[self.CHANGE], interfaces=[lonely]))

        self.assertEqual(self.only(result, "interfaces")["consumers"], [])
        self.assert_only_gap(result, gap(
            "surface_missing", subject="change-1 → code → interface_consumers"))


class SurfaceTests(ChangeCase):
    def test_command_example_with_new_behavior_brings_every_surface_into_review(self) -> None:
        code, page = change(), change(route="documentation", promises_behavior=known(True))
        record = change_input(*surface_items(code), changes=[code, page])
        required = [*SURFACES["documentation"], "implementation"]

        for check in (self.before, self.after):
            result = check(record)

            self.assert_only_gap(result, *(
                gap("surface_missing", subject=f"change-1 → documentation → {name}")
                for name in required))
            self.assertEqual(self.surfaces(result, "documentation"),
                             {name: ("missing", "surface_missing") for name in required})
            self.assertEqual([self.route(result, name)["decision"]
                              for name in ("code", "documentation")], ["complete", "gaps"])

        closed = self.after(change_input(
            *surface_items(code), *surface_items(page, *required), changes=[code, page]))

        self.assert_complete(closed)
        self.assertEqual(self.route(closed, "documentation")["decision"], "complete")

    def test_implementation_is_affected_unless_no_behavior_is_known_to_be_promised(self) -> None:
        for promise, subjects in ((known(False), []),
                                  (known(True), ["change-1 → documentation → implementation"]),
                                  (unknown(), ["change-1 → documentation → implementation"])):
            with self.subTest(repr(promise)):
                page = change(route="documentation", promises_behavior=promise)

                result = self.after(change_input(*surface_items(page), changes=[page]))

                self.assertEqual(self.subjects(result, "surface_missing"), subjects)
                self.assertEqual(result["decision"], "gaps" if subjects else "complete")

    def test_every_surface_of_every_change_needs_its_own_obligation(self) -> None:
        for route in ("code", "documentation"):
            first, second = change(route=route), change("change-2", route)
            items = [*surface_items(first), *surface_items(second)]
            for item in items:
                with self.subTest(item["obligation_id"]):
                    kept = [other for other in items if other is not item]

                    result = self.after(change_input(*kept, changes=[first, second]))

                    named = item["surfaces"][0]
                    self.assert_only_gap(result, gap("surface_missing", subject=" → ".join(
                        (named["change_id"], route, named["surface"]))))

    def test_open_obligation_of_a_surface_leaves_its_route_open(self) -> None:
        code, page = change(), change(route="documentation")
        items = [*surface_items(code), *surface_items(page)]
        record = change_input(*items, changes=[code, page])
        parser = next(item for item in items if item["surfaces"][0]["surface"] == "parser")

        missing = self.after(without_evidence(record, parser))
        failed = self.after({**record, "evidence": [
            {**item, "verdict": "fail"} if item["obligation_id"] == parser["obligation_id"]
            else item for item in record["evidence"]]})

        for result in (missing, failed):
            self.assertEqual(result["decision"], "gaps")
            self.assertEqual(self.surfaces(result, "documentation")["parser"], ("missing", None))
            self.assertEqual([self.route(result, name)["decision"]
                              for name in ("code", "documentation")], ["complete", "gaps"])

    def test_surface_shows_the_worst_state_of_its_obligations(self) -> None:
        code = change()
        second = {**surface_item("tests", code), "obligation_id": "second-test"}
        record = change_input(*surface_items(code), second, changes=[code])
        stale = [{**item, "delivered_revision": "commit-0"}
                 if item["obligation_id"] == "second-test" else item
                 for item in record["evidence"]]

        self.assertEqual(self.surfaces(self.after(record))["tests"], ("covered", None))
        outdated = self.after({**record, "evidence": stale})
        self.assertEqual(self.surfaces(outdated)["tests"], ("stale", None))
        self.assertEqual(self.route(outdated)["decision"], "gaps")
        rows = self.route(self.after(record))["changes"][0]["surfaces"]
        self.assertEqual([row["obligations"] for row in rows if row["surface"] == "tests"],
                         [[key(surface_item("tests", code)), key(second)]])

    def test_obligation_of_both_routes_closes_a_surface_of_neither(self) -> None:
        code, page = change(), change(route="documentation")
        shared = surface_item("tests", code)
        shared["surfaces"].append(on_surface("parser", page))
        others = [item for item in (*surface_items(code), *surface_items(page))
                  if item["surfaces"][0]["surface"] not in ("tests", "parser")]

        result = self.after(change_input(*others, shared, changes=[code, page]))
        replaced = self.after(change_input(
            *others, shared, {**surface_item("tests", code), "obligation_id": "own-test"},
            surface_item("parser", page), changes=[code, page]))

        self.assertEqual(self.subjects(result, "surface_shared"),
                         ["change-1 → code → tests", "change-1 → documentation → parser"])
        self.assertEqual({row["decision"] for row in result["routes"]}, {"gaps"})
        self.assertEqual(result["decision"], "gaps")
        self.assert_complete(replaced)

    def test_reading_or_conflicting_obligation_closes_no_surface(self) -> None:
        code = change()
        rest = surface_items(code, "interface_consumers", "integration")
        read = surface_item("tests", code, proof="reading")
        rival = {**surface_item("tests", code), "source": reference(STYLE, "## Names")}
        for name, items in (("reading", [read]),
                            ("conflicting", [surface_item("tests", code), rival])):
            with self.subTest(name):
                result = self.after(change_input(*rest, *items, changes=[code]))

                self.assertEqual(self.subjects(result, "surface_missing"),
                                 ["change-1 → code → tests"])

    def test_verified_waiver_or_false_condition_excludes_a_surface(self) -> None:
        code = change()
        rest = surface_items(code, "interface_consumers", "integration")
        conditional = surface_item("tests", code, condition=CONDITION)
        plain = surface_item("tests", code)
        unverified = surface_waiver(plain)
        unverified["authority"]["digest"] = "0" * 64

        waived = self.after(without_evidence(change_input(
            *rest, plain, changes=[code], waivers=[surface_waiver(plain)]), plain))
        absent = self.after(change_input(*rest, conditional, changes=[code],
                                         features={"task.tests": known("absent")}))
        refused = self.after(without_evidence(change_input(
            *rest, plain, changes=[code], waivers=[unverified]), plain))

        for result in (waived, absent):
            self.assert_complete(result)
            self.assertEqual(self.surfaces(result)["tests"], ("excluded", None))
            self.assertEqual(self.route(result)["decision"], "complete")
        self.assertEqual(self.surfaces(refused)["tests"], ("missing", None))

    def test_publication_is_absent_only_with_a_recorded_reason(self) -> None:
        for required in (known(False), unknown(), known(True)):
            page = change(route="documentation", publication_required=required)
            rest = [item for item in surface_items(page)
                    if item["surfaces"][0]["surface"] != "publication"]
            plain = surface_item("publication", page)
            conditional = surface_item("publication", page, condition=CONDITION)
            subject = "change-1 → documentation → publication"
            with self.subTest(repr(required)):
                absent = self.after(change_input(*rest, changes=[page]))
                false = self.after(change_input(*rest, conditional, changes=[page],
                                                features={"task.tests": known("absent")}))
                waived = self.after(change_input(*rest, plain, changes=[page],
                                                 waivers=[surface_waiver(plain)]))
                proven = self.after(change_input(*rest, plain, changes=[page]))

                self.assert_only_gap(absent, gap("surface_missing", subject=subject))
                self.assert_only_gap(false, gap("publication_excluded", subject=subject))
                if required["value"] is not False:
                    self.assert_only_gap(waived, gap("publication_excluded", subject=subject))
                else:
                    self.assert_complete(waived)
                self.assert_complete(proven)

    def test_surface_is_required_from_the_review_phase_on(self) -> None:
        record = change_input(changes=[change()])
        for role, phase in (("planner", "planning"), ("tester", "tests"),
                            ("implementer", "implementation")):
            for check in (self.before, self.after):
                with self.subTest(phase, check=check.__name__):
                    result = check({**record, "action": acting(role, phase)})

                    self.assert_complete(result)
                    self.assertEqual(self.route(result)["decision"], "pending")
                    self.assertEqual(self.surfaces(result)["tests"],
                                     ("pending", "surface_missing"))
        for role, phase in (("reviewer", "review"), ("keeper", "memory")):
            with self.subTest(phase):
                result = self.before({**record, "action": acting(role, phase)})

                self.assertEqual(len(self.subjects(result, "surface_missing")), 3)

    def test_surface_of_a_later_phase_leaves_its_route_pending(self) -> None:
        code = change()
        later = surface_item("tests", code, role="keeper", phase="memory")

        result = self.after(change_input(
            *surface_items(code, "interface_consumers", "integration"), later, changes=[code]))

        self.assert_complete(result)
        self.assertEqual(self.surfaces(result)["tests"], ("pending", None))
        self.assertEqual(self.route(result)["decision"], "pending")

    def test_route_without_a_change_says_that_it_has_none(self) -> None:
        code = change()

        result = self.after(change_input(*surface_items(code), changes=[code]))

        self.assertEqual([row["route"] for row in result["routes"]], ["code", "documentation"])
        self.assertEqual(self.route(result, "documentation"),
                         {"route": "documentation", "decision": "no_change", "changes": []})

    def test_obligation_for_a_change_without_a_record_is_a_gap(self) -> None:
        code = change()
        for name, other in (("id", change("change-2")),
                            ("route", change(route="documentation"))):
            with self.subTest(name):
                stray = surface_item("publication", other)

                result = self.after(change_input(*surface_items(code), stray, changes=[code]))
                alone = self.after(change_input(stray))

                subject = f"{other['change_id']} → {other['route']}"
                for record in (result, alone):
                    self.assert_only_gap(record, gap("change_unknown", subject=subject))
                self.assertEqual(alone["routes"], [])


class RepairTests(ChangeCase):
    """The repair surfaces are checked in the memory phase, the last one of a task."""

    FINDING = change(after_finding="finding-1", reuse_sites=known(["site-a", "site-b"]))

    def items(self, of: Json = FINDING) -> list[Json]:
        """Return one obligation for each code and repair surface and each named site."""
        sites = [surface_item("reuse_sites", of, site) for site in of["reuse_sites"]["value"]
                 or [None]]
        others = [name for name in SURFACES["repair"] if name not in ("reuse_sites", "memory")]
        return [*surface_items(of), *surface_items(of, *others), *sites,
                surface_item("memory", of, role="keeper", phase="memory")]

    def close(self, *items: Json, changes: Iterable[Json] = (FINDING,),
              reader: MemoryReader | None = None, **fields: Any) -> Json:
        keeper = obligation("keep-memory", role="keeper", phase="memory", heading="## Limits")
        return self.after(change_input(*items, keeper, changes=changes, **{
            "action": acting("keeper", "memory"), **fields}), reader)

    def test_changed_source_after_a_finding_needs_new_evidence_for_every_surface(self) -> None:
        items = self.items()
        files = {**READING_FILES, PARSER: READING_FILES[PARSER] + b"# repaired\n"}
        reader = MemoryReader(files)
        names = {item["obligation_id"] for item in items}

        old = self.close(*items, reader=reader)
        renewed = change_input(*items, changes=[self.FINDING], files=files)
        reread = self.close(*items, reader=reader, receipts=renewed["receipts"])

        self.assert_complete(self.close(*items))
        for result in (old, reread):
            self.assertEqual({row["obligation_id"] for row in result["stale"]}, names)
            self.assertEqual({state for state, _ in self.surfaces(result).values()}, {"stale"})
        self.assertEqual({row["evidence_reason"] for row in reread["expected"]
                          if row["obligation_id"] in names}, {"input_changed"})
        for item in items:
            with self.subTest(item["obligation_id"]):
                rest = [old_ if old_["obligation_id"] == item["obligation_id"] else new
                        for old_, new in zip(change_input(*items, changes=[self.FINDING])[
                            "evidence"], renewed["evidence"])]
                keeper = evidence(obligation("keep-memory", role="keeper", phase="memory",
                                             heading="## Limits"))

                result = self.close(*items, reader=reader, receipts=renewed["receipts"],
                                    evidence=[*rest, keeper])

                self.assert_open(result, "stale", "input_changed", item=item)
        self.assert_complete(self.close(*items, reader=reader, files=files))

    def test_every_repair_surface_and_site_needs_an_obligation(self) -> None:
        for item in self.items():
            named = item["surfaces"][0]
            with self.subTest(item["obligation_id"]):
                result = self.close(*(other for other in self.items() if other != item))

                self.assert_only_gap(result, gap("surface_missing", subject=" → ".join(
                    filter(None, ("change-1", "code", named["surface"], named["site"])))))

    def test_site_is_not_closed_by_an_obligation_without_a_site(self) -> None:
        general = surface_item("reuse_sites", self.FINDING)
        kept = [item for item in self.items() if item["surfaces"][0]["site"] != "site-b"]

        result = self.close(*kept, general)

        self.assertEqual(self.surfaces(result)["reuse_sites", "site-a"], ("covered", None))
        self.assert_only_gap(result, gap("surface_missing",
                                         subject="change-1 → code → reuse_sites → site-b"))

    def test_unknown_list_of_reuse_sites_is_a_gap_despite_an_obligation(self) -> None:
        unsure = {**self.FINDING, "reuse_sites": unknown()}
        named = surface_item("reuse_sites", unsure, "site-a")

        result = self.close(*self.items(unsure), named, changes=[unsure])

        self.assert_only_gap(result, gap("reuse_sites_unknown",
                                         subject="change-1 → code → reuse_sites"))
        self.assertEqual(self.route(result)["decision"], "gaps")

    def test_unknown_list_of_reuse_sites_is_shown_before_the_review(self) -> None:
        unsure = {**self.FINDING, "reuse_sites": unknown()}

        result = self.implementing(change_input(changes=[unsure]))

        self.assert_complete(result)
        self.assertEqual(self.surfaces(result)["reuse_sites"], ("pending", "reuse_sites_unknown"))
        self.assertEqual(self.route(result)["decision"], "pending")

    def test_empty_list_of_reuse_sites_still_needs_an_obligation(self) -> None:
        none = {**self.FINDING, "reuse_sites": known([])}
        items = self.items(none)
        without = [item for item in items if item["surfaces"][0]["surface"] != "reuse_sites"]

        self.assert_complete(self.close(*items, changes=[none]))
        self.assert_only_gap(self.close(*without, changes=[none]), gap(
            "surface_missing", subject="change-1 → code → reuse_sites"))

    def test_several_findings_are_closed_separately(self) -> None:
        second = change("change-2", "documentation", after_finding="finding-2",
                        reuse_sites=known(["site-a"]))
        documented = [item for item in {item["obligation_id"]: item
                                        for item in self.items(second)}.values()]

        both = self.close(*self.items(), *documented, changes=[self.FINDING, second])
        one = self.close(*self.items(), changes=[self.FINDING, second])

        self.assert_complete(both)
        self.assertEqual([row["decision"] for row in both["routes"]], ["complete", "complete"])
        self.assertEqual(self.route(one)["decision"], "complete")
        self.assertEqual(self.subjects(one, "surface_missing"), sorted(
            f"change-2 → documentation → {name}" for name in {
                *SURFACES["documentation"], *SURFACES["repair"], "reuse_sites → site-a"}
            - {"reuse_sites"}))

    def test_change_without_a_finding_needs_no_repair_surface(self) -> None:
        plain = change(reuse_sites=unknown())

        result = self.close(*surface_items(plain), changes=[plain])

        self.assert_complete(result)
        self.assertEqual(set(self.surfaces(result)), set(SURFACES["code"]))

    def test_evidence_for_a_surface_must_name_the_changed_file(self) -> None:
        code = change()
        item = surface_item("tests", code)
        record = change_input(*surface_items(code), changes=[code])
        for entry in record["evidence"]:
            if entry["obligation_id"] == item["obligation_id"]:
                entry["inputs"] = [source for source in entry["inputs"]
                                   if source["path"] != PARSER]

        self.assert_open(self.after(record), "missing", "inputs_incomplete", item=item)

    def test_changed_file_must_be_read_before_the_review_of_a_surface(self) -> None:
        code = change()

        result = self.before(without_receipt(
            change_input(*surface_items(code), changes=[code]), reference(PARSER)))

        self.assertEqual(self.reasons(result, "missing", "reviewer"), {
            item["obligation_id"]: ["dependency_missing"] for item in surface_items(code)})

    def test_dependencies_are_followed_only_for_a_recorded_change(self) -> None:
        owner = obligation("read-names", role="planner", phase="planning", path=STYLE,
                           heading="## Names", proof="reading",
                           depends_on=[reference(TESTING, "## Limits")])
        item = obligation("keep-names", depends_on=[reference(STYLE, "## Names")])

        plain = self.after(change_input(owner, item))
        changing = self.implementing(change_input(owner, item, changes=[change()]))

        self.assert_complete(plain)
        self.assertEqual(self.row(plain, "keep-names")["depends_on"], item["depends_on"])
        self.assertCountEqual(self.row(changing, "keep-names")["depends_on"],
                              [*item["depends_on"], *owner["depends_on"]])

    def test_change_at_the_end_of_a_chain_of_dependencies_makes_evidence_stale(self) -> None:
        code = change()
        first = obligation("read-names", role="planner", phase="planning", path=STYLE,
                           heading="## Names", proof="reading",
                           depends_on=[reference(TESTING, "## Limits")])
        second = obligation("read-limits", role="planner", phase="planning",
                            heading="## Limits", proof="reading", depends_on=[reference(STYLE)])
        last = {**surface_item("tests", code), "depends_on": [reference(STYLE, "## Names")]}
        items = [first, second, last, *surface_items(code, "interface_consumers", "integration")]
        record = change_input(*items, changes=[code])
        full = [pinned_source(**source) for source in (
            last["source"], *last["depends_on"], reference(TESTING, "## Limits"),
            reference(STYLE), reference(PARSER))]
        complete = {**record, "evidence": [
            {**entry, "inputs": full} if entry["obligation_id"] == last["obligation_id"]
            else entry for entry in record["evidence"]]}
        edited = MemoryReader({**READING_FILES, STYLE: READING_FILES[STYLE].replace(
            b"# Style\n", b"# Style guide\n", 1)})

        short, stale = self.after(record), self.after(complete, edited)

        self.assert_complete(self.after(complete))
        self.assert_open(short, "missing", "inputs_incomplete", item=last)
        self.assertEqual(self.states(stale, last),
                         ("stale", "stale", "not_required", "input_changed"))


class VagueChangeTests(ChangeCase):
    """A change, an interface or a surface that is described more vaguely never closes a gap."""

    FINDING = RepairTests.FINDING
    LEFT_OUT = object()
    VAGUE = {"left out": LEFT_OUT, "null": None, "unknown": "unknown", "unknown value": unknown(),
             "empty list": [], "known empty list": known([])}
    LESS_SPECIFIC = {("change", "path"): "root:rules", ("change", "interfaces"): ["report-format"],
                     ("change", "reuse_sites"): known(["site-a"]),
                     ("party", "contract"): reference(CONTRACTS)}
    # Each value is a definite statement that nothing else in its record contradicts.
    ACCEPTED = {
        "the change follows no finding, and neither a site nor an item speaks of one": {
            ("short list, finding", "change", "after_finding", "null")},
        "the change affects no interface, or fewer, and touches no contract file": {
            ("short list, restriction", "change", "interfaces", "empty list"),
            ("short list, other restriction", "change", "interfaces", "empty list"),
            ("short list, other restriction", "change", "interfaces", "less specific"),
            ("short list, contract", "change", "interfaces", "empty list")},
        "there are fewer or no other sites, and no item speaks of the omitted one": {
            ("short list, sites", "change", "reuse_sites", "known empty list"),
            ("short list, one site", "change", "reuse_sites", "less specific"),
            ("without change-1-code-reuse_sites-site-b", "change", "reuse_sites",
             "less specific")},
        "the interface carries no restriction, and its contract is still read": {
            (name, "party", "obligation_ids", "empty list")
            for name in ("restriction", "short list, restriction",
                         "short list, other restriction", "short list, touched contract")},
        "the whole contract file was read instead of one section": {
            ("short list, contract", "party", "contract", "less specific")}}

    def input(self, *items: Json, unread: Iterable[Json] = (), waived: Iterable[Json] = (),
              **fields: Any) -> Json:
        """Build an input for the last phase in which every section is known to all evidence."""
        record = change_input(
            *items, obligation("keep-memory", role="keeper", phase="memory",
                               heading="## Limits"),
            waivers=list(map(surface_waiver, waived)), action=acting("keeper", "memory"), **fields)
        for item in record["evidence"]:
            item["inputs"] = [pinned_source(**source)
                              for source in (*SECTIONS, reference(CONTRACTS))]
        record["receipts"] += [
            {**item, "receipt_id": f"{item['receipt_id']}-contracts",
             "source": pinned_source(CONTRACTS)}
            for item in record["receipts"] if item["source"]["path"] == PAGE]
        return without_receipt(record, *unread)

    def open_records(self) -> dict[str, Json]:
        """Return records with one gap each, with long and with short obligation lists."""
        code = {**self.FINDING, "path": CONTRACTS, "interfaces": ["report-format"],
                "publication_required": known(True)}
        page = change(route="documentation", promises_behavior=known(True))
        items = [*surface_items(code), *surface_items(page), surface_item("implementation", page),
                 *(surface_item(name, code) for name in SURFACES["repair"]
                   if name != "reuse_sites"),
                 *(surface_item("reuse_sites", code, site) for site in ("site-a", "site-b"))]
        both = {"changes": [code, page], "interfaces": [interface()]}
        # One surface stands for each way in which a change comes to need a surface.
        dropped = [item for item in items if item["surfaces"][0]["site"] == "site-b"
                   or (item["surfaces"][0]["surface"], item["surfaces"][0]["route"]) in (
                       ("tests", "code"), ("implementation", "documentation"),
                       ("publication", "code"))]
        records = {f"without {item['obligation_id']}": self.input(
            *(other for other in items if other is not item), **both) for item in dropped}
        self.assertEqual(len(records), 4)
        for of in (code, {**code, "publication_required": unknown()}):
            records[f"waived {of['publication_required']}"] = self.input(
                *items, changes=[of, page], interfaces=[interface()],
                waived=[surface_item("publication", of)])
        restricted = [interface("no-new-column"), interface(interface_id="help-format")]
        records["restriction"] = self.input(*items, changes=[code, page],
                                            interfaces=restricted[:1])
        self.assert_complete(self.after(self.input(*items, **both)))

        plain = change(interfaces=["help-format", "report-format"])
        short = {"changes": [plain], "interfaces": restricted}
        records["short list, restriction"] = self.input(*surface_items(plain), **short)
        restricted = [interface(), interface("no-new-column", interface_id="help-format")]
        records["short list, other restriction"] = self.input(
            *surface_items(plain), changes=[plain], interfaces=restricted)
        records["short list, contract"] = self.input(
            *surface_items(plain), changes=[{**plain, "interfaces": ["report-format"]}],
            interfaces=[interface()], unread=[REPORT_CONTRACT])
        touched = change(path=CONTRACTS, interfaces=["report-format"])
        records["short list, touched contract"] = self.input(
            *surface_items(touched), changes=[touched], interfaces=[interface("no-new-column")])
        records["short list, unrepaired sites"] = self.input(
            *surface_items(self.FINDING), changes=[self.FINDING])
        found = change(after_finding="finding-1")
        records["short list, no site item"] = self.input(
            *surface_items(found), *(surface_item(name, found) for name in SURFACES["repair"]
                                     if name != "reuse_sites"), changes=[found])
        records["short list, finding"] = self.input(*surface_items(found), changes=[found])
        repaired = [*surface_items(self.FINDING), *(surface_item(name, self.FINDING)
                                                   for name in SURFACES["repair"])]
        records["short list, sites"] = self.input(*repaired, changes=[self.FINDING])
        records["short list, one site"] = self.input(
            *repaired, surface_item("reuse_sites", self.FINDING, "site-a"),
            changes=[self.FINDING])
        return records

    def places(self, record: Json) -> Iterable[tuple[str, tuple[Any, ...]]]:
        """Return the kind and place of each change, interface, party and kind of surface."""
        yield from (("change", ("changes", number)) for number in range(len(record["changes"])))
        for number, row in enumerate(record["interfaces"]):
            yield "interface", ("interfaces", number)
            yield from (("party", ("interfaces", number, "parties", index))
                        for index, party in enumerate(row["parties"])
                        if party["party_id"] == "report")
        seen = set()
        for number, item in enumerate(record["author"]["obligations"]):
            for index, surface in enumerate(item["surfaces"]):
                kind = (surface["route"], surface["site"] is None)
                if kind not in seen:
                    seen.add(kind)
                    yield "surface", ("author", "obligations", number, "surfaces", index)

    def vaguer(self, record: Json, place: tuple[Any, ...], field: str, value: Any) -> Json:
        """Return the record with one replaced field and a review list that is sealed again."""
        result = json.loads(json.dumps(record))
        target: Any = result
        for name in place:
            target = target[name]
        if value is self.LEFT_OUT:
            del target[field]
        else:
            target[field] = copy.deepcopy(value)
        result["review"] = review(*result["author"]["obligations"])
        return result

    def test_no_vaguer_value_of_any_field_turns_a_gap_into_complete(self) -> None:
        accepted, fields = set(), set()
        refused: set[Any] = set()  # A malformed object is refused in every record.
        for name, record in self.open_records().items():
            self.assertEqual(self.after(record)["decision"], "gaps", msg=name)
            for kind, place in self.places(record):
                target: Any = record
                for step in place:
                    target = target[step]
                for field in target:
                    fields.add((kind, field))
                    values = dict(self.VAGUE)
                    if (kind, field) in self.LESS_SPECIFIC:
                        values["less specific"] = self.LESS_SPECIFIC[kind, field]
                    for label, value in values.items():
                        attempt = json.dumps(target, sort_keys=True), field, label
                        if target[field] == value or attempt in refused:
                            continue
                        try:
                            result = coverage.check_after(
                                self.vaguer(record, place, field, value),
                                MemoryReader(READING_FILES), engine.evaluate_condition)
                        except ValueError:
                            refused.add(attempt)
                            continue
                        if result["decision"] == "complete":
                            accepted.add((name, kind, field, label))

        self.assertEqual(accepted, set().union(*self.ACCEPTED.values()))
        self.assertEqual(fields, {(kind, field) for kind, example in (
            ("change", change()), ("interface", interface()),
            ("party", interface()["parties"][0]), ("surface", on_surface("tests", change())))
            for field in example})

    def test_waiver_does_not_close_a_publication_that_may_be_required(self) -> None:
        for of in (change(route="documentation", publication_required=unknown()),
                   {**self.FINDING, "publication_required": unknown()}):
            with self.subTest(of["route"]):
                items = RepairTests.items(self, of) if of["after_finding"] else surface_items(of)
                waived = next(item for item in items
                              if item["surfaces"][0]["surface"] == "publication")

                result = self.after(self.input(*items, waived=[waived], changes=[of]))

                self.assert_only_gap(result, gap(
                    "publication_excluded", subject=f"change-1 → {of['route']} → publication"))

    def test_reuse_sites_without_a_finding_are_refused(self) -> None:
        record = self.input(changes=[{**self.FINDING, "after_finding": None}])

        for check in (self.before, self.after):
            self.assertRaises(ValueError, check, record)

    def test_unknown_finding_needs_every_repair_surface_and_stays_a_gap(self) -> None:
        for sites in (known([]), known(["site-a"])):
            unsure = {**self.FINDING, "after_finding": "unknown", "reuse_sites": sites}
            items = RepairTests.items(self, unsure)
            with self.subTest(repr(sites)):
                closed = self.after(self.input(*items, changes=[unsure]))
                bare = self.after(self.input(*surface_items(unsure), changes=[unsure]))
                early = self.implementing(self.input(changes=[unsure]))

                self.assert_only_gap(closed, gap(
                    "finding_unknown", subject="change-1 → code → reproduction"))
                self.assertEqual(self.route(closed)["decision"], "gaps")
                self.assertEqual(len(self.subjects(bare, "surface_missing")), 4)
                self.assertEqual(len(self.subjects(bare, "finding_unknown")), 1)
                self.assert_complete(early)
                self.assertEqual(self.surfaces(early)["reproduction"],
                                 ("pending", "finding_unknown"))

    def test_change_of_a_contract_file_must_name_every_interface_of_it(self) -> None:
        both = [interface(), interface("no-new-column", interface_id="help-format")]
        for path in (CONTRACTS, "root:rules"):
            for route in ("code", "documentation"):
                for named in ([], ["report-format"]):
                    record = change_input(changes=[change(route=route, path=path,
                                                          interfaces=named)], interfaces=both)
                    unnamed = [name for name in ("help-format", "report-format")
                               if name not in named]
                    with self.subTest(path, route=route, named=named):
                        for role, phase in (("planner", "planning"),
                                            ("implementer", "implementation")):
                            result = self.before({**record, "action": acting(role, phase)})

                            self.assert_only_gap(result, *(
                                gap("interface_unnamed", subject=f"change-1 → {route} → {name}")
                                for name in unnamed))

    def test_change_that_names_the_interface_of_its_contract_file_expands_it(self) -> None:
        named = change(path=CONTRACTS, interfaces=["report-format"])

        expanded = self.implementing(change_input(changes=[named], interfaces=[interface()]))

        self.assert_complete(expanded)
        self.assertIn(contract_id(REPORT_CONTRACT), self.ids(expanded, "covered"))
        for path in ("root:rules/contracts.md.txt", "root:rules/contracts", "work:rules/other.md"):
            with self.subTest(path):
                beside = change_input(changes=[change(path=path)], interfaces=[interface()])

                self.assert_complete(self.implementing(beside))

    def test_interface_that_another_change_names_is_still_unnamed(self) -> None:
        changes = [change(interfaces=["report-format"]), change("change-2", path=CONTRACTS)]

        result = self.implementing(change_input(changes=changes, interfaces=[interface()]))

        self.assert_only_gap(result, gap("interface_unnamed",
                                         subject="change-2 → code → report-format"))
        self.assertIn(contract_id(REPORT_CONTRACT), self.ids(result, "covered"))

    def test_obligation_for_a_surface_that_its_change_does_not_need_is_a_gap(self) -> None:
        plain, page = change(), change(route="documentation")
        listed = {**self.FINDING, "reuse_sites": known(["site-a"])}
        cases = {
            "no finding": (plain, surface_items(plain), surface_item("reproduction", plain)),
            "site without a finding": ({**plain, "reuse_sites": unknown()}, surface_items(plain),
                                       surface_item("reuse_sites", plain, "site-a")),
            "unlisted site": (listed, RepairTests.items(self, listed),
                              surface_item("reuse_sites", listed, "site-c")),
            "no new behavior": (page, surface_items(page), surface_item("implementation", page)),
            "other route": (page, surface_items(page), surface_item("integration", page))}
        for name, (of, items, extra) in cases.items():
            with self.subTest(name):
                surface = extra["surfaces"][0]

                result = self.after(self.input(*items, extra, changes=[of]))
                early = self.implementing(self.input(*items, extra, changes=[of]))

                expected = gap("surface_unexpected", subject=" → ".join(filter(None, (
                    "change-1", of["route"], surface["surface"], surface["site"]))))
                self.assert_only_gap(result, expected)
                self.assert_only_gap(early, expected)
                self.assert_complete(self.after(self.input(*items, changes=[of])))


class StatementTests(ChangeCase):
    """Statements of one record that contradict each other never give a complete result."""

    CODE = change(interfaces=["report-format"], after_finding="finding-1",
                  reuse_sites=known(["site-a"]), publication_required=known(True))
    PAGE = change(route="documentation", promises_behavior=known(True))
    PLAIN = change()
    LEFT_OUT = VagueChangeTests.LEFT_OUT
    # Other definite values of each field, in addition to the vague ones. The records take
    # opposite values, so each statement is tried against the others in both directions.
    OTHER: dict[tuple[str, str], dict[str, Any]] = {
        ("change", "change_id"): {"other": "change-2"},
        ("change", "route"): {"code": "code", "page": "documentation"},
        ("change", "path"): {"contracts": CONTRACTS, "directory": "root:rules", "other": STYLE},
        ("change", "interfaces"): {"one": ["report-format"], "other": ["help-format"]},
        ("change", "promises_behavior"): {"yes": known(True), "no": known(False)},
        ("change", "after_finding"): {"other": "finding-2"},
        ("change", "reuse_sites"): {"other": known(["site-b"]),
                                    "more": known(["site-a", "site-b"])},
        ("change", "publication_required"): {"yes": known(True), "no": known(False)},
        ("interface", "interface_id"): {"other": "help-format"},
        ("interface", "producer"): {"other": "report"},
        ("interface", "consumers"): {"other": ["checker"]},
        ("interface", "verification_owner"): {"other": "report"},
        ("interface", "parties"): {"fewer": interface()["parties"][:2]},
        ("party", "party_id"): {"other": "reader"},
        ("party", "contract"): {"whole file": reference(CONTRACTS), "other": METER_CONTRACT},
        ("party", "obligation_ids"): {"listed": ["keep-evidence"], "unlisted": ["unlisted"]},
        ("surface", "change_id"): {"other": "change-2"},
        ("surface", "route"): {"code": "code", "page": "documentation"},
        ("surface", "surface"): {"unneeded": "implementation"},
        ("surface", "site"): {"other": "site-b"},
        ("obligation", "obligation_id"): {"other": "other"},
        ("obligation", "role"): {"other": "implementer"},
        ("obligation", "phase"): {"other": "implementation"},
        ("obligation", "source"): {"other": reference(STYLE)},
        ("obligation", "condition"): {"false": CONDITION},
        ("obligation", "proof"): {"reading": "reading", "other": "decision"},
        ("obligation", "interfaces"): {"one": ["report-format"], "other": ["help-format"]},
        ("obligation", "depends_on"): {"more": [reference(STYLE)]},
        ("obligation", "surfaces"): {"one": [on_surface("tests", PLAIN)]},
        ("scope", "role"): {"other": "writer"}, ("scope", "phase"): {"other": "closure"},
        ("waiver", "obligation_id"): {"other": "change-1-code-all"},
        ("action", "phase"): {"other": "review"}}
    # Every value is a definite statement that nothing else in its record contradicts, or
    # one that asks for more or decides nothing. All others give a gap or are refused.
    ACCEPTED: dict[str, dict[str, dict[str, list[str]]]] = {
        "a text that names or describes something and decides nothing": {
            "full": {"action: action_id": ["unknown"], "code: after_finding": ["other"],
                     "scope: actor": ["unknown"], "scope: harness": ["unknown"],
                     "scope: workflow": ["unknown"], "waiver: nonapplicability": ["unknown"],
                     "waiver: waiver_id": ["unknown"]},
            "plain": {"action: action_id": ["unknown"], "scope: actor": ["unknown"],
                      "scope: harness": ["unknown"], "scope: workflow": ["unknown"]}},
        "the code route needs the same surfaces with and without new behavior": {
            "full": {"code: promises_behavior": ["unknown value", "yes"]},
            "plain": {"code: promises_behavior": ["unknown value", "yes"]}},
        "without a finding no reuse site is needed": {
            "full": {"documentation: reuse_sites": ["unknown value"]},
            "plain": {"code: reuse_sites": ["unknown value"]}},
        "the surfaces are proven whether or not they are required": {
            "full": {"code: publication_required": ["no", "unknown value"],
                     "documentation: promises_behavior": ["unknown value"],
                     "waiver: obligation_id": ["unknown"], "waiver: role": ["unknown"]}},
        "no publication is required": {"unpublished": {"code: publication_required": ["no"]}},
        "another file or section was read and is an input of all evidence": {
            "full": {"code: path": ["contracts", "other"], "documentation: path": ["other"],
                     "party: contract": ["other", "whole file"],
                     **{f"{name}: {field}": [label] for field, label in (
                         ("source", "other"), ("depends_on", "more")) for name in (
                         "code-all", "documentation-all", "documentation-publication",
                         "no-new-column")}},
            "plain": {"code: path": ["other"], "party: contract": ["other", "whole file"],
                      "code-all: source": ["other"], "code-all: depends_on": ["more"]},
            "unread": {"party: contract": ["other", "whole file"]}},
        "the evidence is a decision and closes an item of that kind": {
            "full": {"documentation-publication: proof": ["other"]}},
        "a condition that is known to be false excludes the item": {
            "full": {"documentation-all: condition": ["false"],
                     "no-new-column: condition": ["false"]},
            "plain": {"code-all: condition": ["false"]}},
        "the change alone decides which interfaces are expanded": {
            "full": {"code-all: interfaces": ["empty list"],
                     "no-new-column: interfaces": ["empty list"]},
            "unnamed": {"code-all: interfaces": ["empty list"]}},
        "the contracts of a named interface were read": {
            "full": {"documentation: interfaces": ["one"]},
            "plain": {"code: interfaces": ["one"]},
            "unnamed": {"code: interfaces": ["one"]}},
        "no interface is affected, and no item names one": {
            "unread": {"code: interfaces": ["empty list"]}},
        "a reading item closes no surface, and the surface has another item": {
            "full": {"no-new-column: surfaces": ["one"]}},
        "the restriction is listed for another role or there is none": {
            "full": {"party: obligation_ids": ["empty list", "listed"]}},
        "no change and no item names the interface": {
            "plain": {"interface: interface_id": ["other", "unknown"],
                      "party: obligation_ids": ["listed", "unlisted"]}}}

    input = VagueChangeTests.input

    def item(self, name: str, of: Json, *surfaces: str, **fields: Any) -> Json:
        """Build one obligation for several surfaces of a change."""
        return {**surface_item(name, of, **fields), "surfaces": [
            on_surface(surface, of, "site-a" if surface == "reuse_sites" else None)
            for surface in surfaces]}

    def full(self, **fields: Any) -> Json:
        """Build a complete record that makes every kind of statement."""
        publication = self.item("publication", self.PAGE, "publication")
        return self.input(
            self.item("all", self.CODE, *SURFACES["code"], *SURFACES["repair"],
                      interfaces=["report-format"]), publication,
            obligation("no-new-column", role="planner", phase="planning", path=STYLE,
                       heading="## Names", proof="reading", interfaces=["report-format"]),
            self.item("all", self.PAGE, *SURFACES["documentation"][:-1], "implementation"),
            waived=[publication], **{
                "changes": [self.CODE, self.PAGE], "interfaces": [interface("no-new-column")],
                "features": {"task.tests": known("absent")}, **fields})

    def plain(self, of: Json = PLAIN, *, interfaces: Iterable[str] = (), **fields: Any) -> Json:
        """Build a record whose change has an item for the surfaces of its route alone."""
        return self.input(self.item("all", of, *SURFACES[of["route"]], interfaces=interfaces),
                          **{"changes": [of], "interfaces": [interface()], **fields})

    def records(self) -> dict[str, tuple[Json, list[str]]]:
        """Return complete records and records with one gap, each with its kinds of gaps."""
        named = change(interfaces=["report-format"])
        published = change(publication_required=known(True))
        return {
            "full": (self.full(), []), "plain": (self.plain(), []),
            "unread": (self.plain(named, unread=[REPORT_CONTRACT]), []),
            "unnamed": (self.plain(interfaces=["report-format"]), ["interface_unnamed"]),
            "unrecorded": ({**self.plain(named, interfaces=["report-format"]), "interfaces": []},
                           ["interface_unknown"]),
            "unpublished": (self.plain(published), ["surface_missing"])}

    def places(self, record: Json) -> Iterable[tuple[str, tuple[Any, ...], str]]:
        """Return the kind, place and name of one example of each kind of object."""
        for number, item in enumerate(record["changes"]):
            yield "change", ("changes", number), item["route"]
        for number, item in enumerate(record["interfaces"]):
            yield "interface", ("interfaces", number), "interface"
            yield "party", ("interfaces", number, "parties", 1), "party"
        for number, item in enumerate(record["author"]["obligations"]):
            if item["interfaces"] or item["surfaces"]:
                name = item["obligation_id"].removeprefix("change-1-")
                yield "obligation", ("author", "obligations", number), name
            sites = [entry["surface"] == "reuse_sites" for entry in item["surfaces"]]
            for index in {0, sites.index(True)} if True in sites else {0} if sites else ():
                yield "surface", ("author", "obligations", number, "surfaces", index), (
                    f"surface {index} of {name}")
        for name in ("scopes", "waivers"):
            for number, item in enumerate(record[name]):
                if item["role"] == "reviewer":
                    yield name[:-1], (name, number), name[:-1]
        yield "action", ("action",), "action"

    def variants(self, target: Json, kind: str) -> Iterable[tuple[str, str, Any]]:
        """Return each field with every other value, vague or definite, and its label."""
        for field, present in target.items():
            values = {**VagueChangeTests.VAGUE, **self.OTHER.get((kind, field), {})}
            yield from ((field, label, value) for label, value in values.items()
                        if value != present)

    def test_no_statement_changes_alone_without_a_gap(self) -> None:
        accepted, fields = set(), set()
        refused: set[Any] = set()  # A malformed object is refused in every record.
        for name, (record, reasons) in self.records().items():
            result = self.after(record)
            self.assertEqual((name, sorted({row["reason"] for row in result["gaps"]})),
                             (name, reasons))
            self.assertEqual(result["decision"],
                             "complete" if name in ("full", "plain") else "gaps", msg=name)
            for kind, place, subject in self.places(record):
                target = functools.reduce(lambda value, step: value[step], place, record)
                fields.update((kind, field) for field in target)
                for field, label, value in self.variants(target, kind):
                    attempt = json.dumps(target, sort_keys=True), field, label
                    if attempt in refused:
                        continue
                    try:
                        result = coverage.check_after(
                            VagueChangeTests.vaguer(self, record, place, field, value),
                            MemoryReader(READING_FILES), engine.evaluate_condition)
                    except ValueError:
                        refused.add(attempt)
                        continue
                    if result["decision"] == "complete":
                        accepted.add((name, f"{subject}: {field}", label))

        self.assertEqual(accepted, {
            (name, subject, label) for group in self.ACCEPTED.values()
            for name, found in group.items() for subject, labels in found.items()
            for label in labels})
        examples = {"change": change(), "interface": interface(),
                    "party": interface()["parties"][0], "surface": on_surface("page", change()),
                    "obligation": obligation()}
        self.assertEqual(fields, {(kind, field) for kind, example in {
            **examples, "scope": scope(), "waiver": waiver(), "action": acting()}.items()
            for field in example})
        self.assertEqual({name for name in self.OTHER if name[0] in examples}, {
            (kind, field) for kind, example in examples.items() for field in example})

    def test_correct_record_of_every_kind_of_change_is_complete(self) -> None:
        answers = (known(True), known(False), unknown())
        for route, finding, promise, required in itertools.product(
                ("code", "documentation"), (None, "finding-1"), answers, answers):
            names = ["report-format"] if promise == required else []
            of = change(route=route, after_finding=finding, promises_behavior=promise,
                        publication_required=required, interfaces=names,
                        reuse_sites=known(["site-a"] if finding else []))
            needed = {*SURFACES[route], *(SURFACES["repair"] if finding else ())}
            if route == "documentation" and promise != known(False):
                needed.add("implementation")
            if required != known(False):
                needed.add("publication")
            items = [surface_item(name, of, "site-a" if name == "reuse_sites" else None,
                                  interfaces=names) for name in sorted(needed)]
            publication = [item for item in items
                           if item["surfaces"][0]["surface"] == "publication"]
            for waived in ([], publication) if required == known(False) and publication else ([],):
                with self.subTest(route, finding=finding, promise=promise["value"],
                                  required=required["value"], names=names, waived=bool(waived)):
                    result = self.after(self.input(*items, waived=waived, changes=[of],
                                                   interfaces=[interface()]))

                    self.assert_complete(result)
                    self.assertEqual({row["surface"] for row in self.route(result, route)[
                        "changes"][0]["surfaces"]}, needed)

    def test_code_change_needs_a_publication_unless_none_is_required(self) -> None:
        for required in (known(True), unknown()):
            of = change(publication_required=required)
            item = surface_item("publication", of)
            items, subject = surface_items(of), "change-1 → code → publication"
            conditional = {**item, "condition": CONDITION}
            absent = {"features": {"task.tests": known("absent")}}
            with self.subTest(required["value"]):
                missing = self.after(self.input(*items, changes=[of]))
                early = self.implementing(self.input(*items, changes=[of]))
                waived = self.after(self.input(*items, item, waived=[item], changes=[of]))
                excluded = self.after(self.input(*items, conditional, changes=[of], **absent))
                unproven = self.after(without_evidence(
                    self.input(*items, item, changes=[of]), item))

                self.assert_only_gap(missing, gap("surface_missing", subject=subject))
                self.assert_complete(early)
                self.assertEqual(self.surfaces(early)["publication"],
                                 ("pending", "surface_missing"))
                for result in (waived, excluded):
                    self.assert_only_gap(result, gap("publication_excluded", subject=subject))
                self.assertEqual(self.surfaces(unproven)["publication"], ("missing", None))
                self.assert_complete(self.after(self.input(*items, item, changes=[of])))

    def test_code_change_that_needs_no_publication_cannot_have_one(self) -> None:
        of = change()

        result = self.after(self.input(*surface_items(of), surface_item("publication", of),
                                       changes=[of]))

        self.assert_only_gap(result, gap("surface_unexpected",
                                         subject="change-1 → code → publication"))

    def test_change_must_name_every_interface_of_the_items_for_its_surfaces(self) -> None:
        for route in ("code", "documentation"):
            of = change(route=route)
            first, *others = surface_items(of)
            first["interfaces"] = ["report-format"]
            expected = gap("interface_unnamed", subject=f"change-1 → {route} → report-format")
            with self.subTest(route):
                record = self.input(first, *others, changes=[of], interfaces=[interface()])
                waived = {**record, "waivers": [surface_waiver(first)]}
                named = {**record, "changes": [{**of, "interfaces": ["report-format"]}]}

                for checked in (record, waived):
                    self.assert_only_gap(self.after(checked), expected)
                    self.assert_only_gap(self.implementing(checked), expected)
                self.assert_complete(self.after(named))

    def test_each_change_of_an_item_must_name_its_interfaces(self) -> None:
        changes = [change(interfaces=["report-format"]), change("change-2")]
        items = [item for of in changes for item in surface_items(of)]
        items[0]["interfaces"] = ["report-format"]
        shared = {**items[0], "surfaces": [*items[0]["surfaces"], *items[3]["surfaces"]]}
        both = {"changes": changes, "interfaces": [interface()]}

        self.assert_complete(self.after(self.input(*items, **both)))
        self.assert_only_gap(
            self.after(self.input(shared, *items[1:3], *items[4:], **both)),
            gap("interface_unnamed", subject="change-2 → code → report-format"))

    def test_item_that_names_an_unrecorded_interface_is_a_gap(self) -> None:
        cases = {
            "reading": obligation("read-names", role="planner", phase="planning", path=STYLE,
                                  heading="## Names", proof="reading", interfaces=["help-format"]),
            "check": obligation("check-names", path=STYLE, heading="## Names",
                                interfaces=["help-format"]),
            "excluded": obligation("old-names", path=STYLE, heading="## Names",
                                   condition=CONDITION, interfaces=["help-format"])}
        expected = gap("interface_unknown", subject="help-format")
        for name, item in cases.items():
            twin = {**item, "obligation_id": "again"}
            for changes in ([], [self.PLAIN]):
                with self.subTest(name, changed=bool(changes)):
                    record = self.input(item, twin, *(surface_items(self.PLAIN) if changes else ()),
                                        changes=changes, interfaces=[interface()],
                                        features={"task.tests": known("absent")})
                    recorded = {**record, "interfaces": [interface(interface_id="help-format")]}

                    self.assert_only_gap(self.after(record), expected)
                    self.assert_only_gap(self.implementing(record), expected)
                    self.assert_complete(self.after(recorded))

    def test_surface_item_that_names_an_unrecorded_interface_has_both_gaps(self) -> None:
        record = self.plain(interfaces=["help-format"])

        for result in (self.after(record), self.implementing(record)):
            self.assert_only_gap(
                result, gap("interface_unknown", subject="help-format"),
                gap("interface_unnamed", subject="change-1 → code → help-format"))

    def test_interface_that_no_party_connects_with_an_item_is_not_noticed(self) -> None:
        item = obligation("read-names", role="planner", phase="planning", path=STYLE,
                          heading="## Names", proof="reading", interfaces=["report-format"])

        result = self.after(self.input(item, changes=[], interfaces=[interface()]))

        self.assert_complete(result)


class FinishedChangeTests(ChangeCase):
    def record(self, **fields: Any) -> Json:
        """Build a finished record in which nobody has read the changed file."""
        of = change(interfaces=["report-format"])
        items = surface_items(of)
        items[0]["interfaces"] = ["report-format"]
        return self.after(change_input(*items, **{
            "changes": [of], "interfaces": [interface("no-new-column")], **fields}))

    def assert_rejected(self, record: Json, mutate: Callable[[Json], None]) -> None:
        coverage.validate_coverage(sealed(record))
        mutate(record)
        with self.assertRaises(ValueError):
            coverage.validate_coverage(sealed(record))

    def close(self, record: Json) -> None:
        """Remove every gap about the changed file from the rows, sets and routes."""
        for row in record["expected"]:
            if row["surfaces"]:
                row.update(depends_on=[], dependencies=[], reading="current", reason=None)
        closed = [row for row in record["missing"] if row["reasons"] == ["dependency_missing"]]
        record["missing"] = [row for row in record["missing"] if row not in closed]
        record["covered"] = sorted(
            [*record["covered"], *({**row, "reasons": []} for row in closed)],
            key=lambda row: (row["role"], row["phase"], row["obligation_id"]))
        record["for_review"] = []
        for row in record["routes"][0]["changes"][0]["surfaces"]:
            row["state"] = "covered"
        record["routes"][0]["decision"] = record["decision"] = "complete"

    def test_surface_row_without_the_changed_file_is_rejected(self) -> None:
        of = change()
        record = self.after(without_receipt(change_input(*surface_items(of), changes=[of]),
                                            reference(PARSER)))

        self.assertEqual(record["decision"], "gaps")
        self.assert_rejected(record, self.close)

    def test_change_with_another_path_than_its_surface_rows_is_rejected(self) -> None:
        of = change()
        record = self.after(change_input(*surface_items(of), changes=[of]))
        path = record["routes"][0]["changes"][0]

        self.assert_rejected(record, lambda _: path.update(path=PAGE))

    def test_section_of_the_changed_file_is_not_the_changed_file(self) -> None:
        of = change(path=STYLE)
        record = self.after(change_input(*surface_items(of), changes=[of]))

        def narrow(changed_record: Json) -> None:
            for row in changed_record["expected"]:
                if row["surfaces"]:
                    row["depends_on"] = [reference(STYLE, "## Names")]
                    row["dependencies"][0]["source"] = reference(STYLE, "## Names")

        self.assert_rejected(record, narrow)

    def test_rows_of_a_change_that_is_removed_are_rejected(self) -> None:
        of = change(interfaces=["report-format"])
        record = self.after(change_input(changes=[of], interfaces=[interface()]))
        self.assertEqual({row["reason"] for row in record["gaps"]}, {"surface_missing"})

        self.assert_rejected(record, lambda found: found.update(
            routes=[], interfaces=[], gaps=[], decision="complete"))

    def test_rows_of_an_interface_that_is_removed_are_rejected(self) -> None:
        def remove(record: Json) -> None:
            record["routes"][0]["changes"][0]["interfaces"] = record["interfaces"] = []

        of = change(interfaces=["report-format"])
        self.assert_rejected(self.after(change_input(
            *surface_items(of), changes=[of], interfaces=[interface()])), remove)

    def test_rows_of_a_change_must_be_those_of_its_interfaces(self) -> None:
        names = {contract_id(REPORT_CONTRACT), "no-new-column"}

        def forget(record: Json) -> None:
            for row in record["expected"]:
                if "change" in row["origins"]:
                    row["origins"] = ["author"]

        def forget_one(record: Json) -> None:
            row = next(row for row in record["expected"] if row["obligation_id"] in names)
            row["origins"] = ["author"]

        def claim(record: Json) -> None:
            row = next(row for row in record["expected"]
                       if row["obligation_id"] == "keep-evidence")
            row["origins"] = ["author", "change", "review"]

        for mutate in (forget, forget_one, claim):
            with self.subTest(mutate.__name__):
                self.assert_rejected(self.record(), mutate)

    def test_excluded_row_names_its_interfaces_and_needs_the_origin_of_a_change(self) -> None:
        of = change()
        item = {**surface_item("tests", of), "interfaces": ["report-format"]}
        rest = surface_items(of, "interface_consumers", "integration")
        record = self.after(change_input(item, *rest, changes=[of], interfaces=[interface()],
                                         waivers=[surface_waiver(item)]))

        self.assertEqual([row["interfaces"] for row in record["excluded"]], [["report-format"]])
        self.assert_rejected(copy.deepcopy(record), lambda found: found.update(
            gaps=[], decision="complete"))
        self.assert_rejected(copy.deepcopy(record), lambda found: found["excluded"][0].update(
            interfaces=[["report-format"]]))
        self.assert_rejected(record, lambda found: found["excluded"][0].update(
            origins=["author", "change", "review"]))

    def test_gap_about_an_interface_that_a_row_names_cannot_be_dropped(self) -> None:
        of = change()
        first, *others = surface_items(of)
        first["interfaces"] = ["report-format"]
        record = self.after(change_input(first, *others, changes=[of], interfaces=[interface()]))

        self.assertEqual(self.subjects(record, "interface_unnamed"),
                         ["change-1 → code → report-format"])
        self.assert_rejected(record, lambda found: found.update(gaps=[], decision="complete"))

    def test_interface_row_lists_only_the_changes_that_name_it(self) -> None:
        changes = [change(interfaces=["report-format"]), change("change-2"),
                   change(route="documentation", interfaces=["help-format"]),
                   change("change-3", "documentation", interfaces=["report-format"])]

        result = self.after(change_input(changes=changes, interfaces=[
            interface(), interface(interface_id="help-format")]))

        self.assertEqual({row["interface_id"]: row["changes"] for row in result["interfaces"]}, {
            "help-format": [{"change_id": "change-1", "route": "documentation"}],
            "report-format": [{"change_id": "change-1", "route": "code"},
                              {"change_id": "change-3", "route": "documentation"}]})


class TwoListTests(ChangeCase):
    """The author and the reviewer may each record a part of what one obligation names."""

    INTERFACE = "report-format"

    def record(self, written: Json, reviewed: Json, *items: Json, of: Json,
               **fields: Any) -> Json:
        """Build a proven record with one obligation that the two lists describe differently."""
        result = change_input(written, *items, changes=[of], **{
            "interfaces": [interface()], **fields})
        result["review"] = review(*WORK, reviewed, *items)
        full = [pinned_source(**source) for source in SECTIONS]
        result["evidence"] = [{**item, "inputs": full} for item in result["evidence"]]
        return result

    def halves(self, of: Json) -> tuple[Json, Json, list[Json]]:
        """Return one item with only its interface, with only its surface, and the others."""
        first, *others = surface_items(of)
        return ({**first, "interfaces": [self.INTERFACE], "surfaces": []}, first, others)

    def test_two_lists_that_each_record_a_half_are_judged_together(self) -> None:
        for route in ("code", "documentation"):
            of = change(route=route)
            named, covering, others = self.halves(of)
            expected = gap("interface_unnamed", subject=f"change-1 → {route} → report-format")
            for written, reviewed in ((named, covering), (covering, named)):
                with self.subTest(route, author_names_the_interface=written is named):
                    record = without_receipt(
                        self.record(written, reviewed, *others, of=of),
                        METER_CONTRACT, REPORT_CONTRACT, CHECK_CONTRACT)
                    waived = {**record, "waivers": [surface_waiver(covering)]}
                    naming = self.record(written, reviewed, *others,
                                         of={**of, "interfaces": [self.INTERFACE]})

                    for checked in (record, waived):
                        self.assert_only_gap(self.after(checked), expected)
                        self.assert_only_gap(self.implementing(checked), expected)
                    self.assert_complete(self.after(naming))

    def test_arms_whose_lists_each_record_a_half_can_be_compared(self) -> None:
        of = change()
        named, covering, others = self.halves(of)
        record = self.record(named, covering, *others, of=of)
        arms = {name: self.after({**record, "record_id": name})
                for name in ("control", "candidate")}

        result = coverage.compare_arms({
            "schema_version": 1, "kind": "coverage_comparison", "baseline": record["review"],
            "arms": arms, "treatment_differences": [],
            "resources": {"control": {}, "candidate": {}}})

        self.assertEqual((result["equivalence"], [row["reason"] for row in result["reasons"]]),
                         ("denied", ["arm_incomplete", "arm_incomplete"]))

    def test_every_result_fits_itself_when_two_lists_differ_in_any_field(self) -> None:
        of = change()
        first, *others = surface_items(of)
        restriction = obligation("no-new-column", role="planner", phase="planning",
                                 heading="## Limits", proof="reading")
        variants = {
            "same": {}, "interfaces": {"interfaces": [self.INTERFACE]},
            "unrecorded": {"interfaces": ["help-format"]}, "no surface": {"surfaces": []},
            "interface alone": {"interfaces": [self.INTERFACE], "surfaces": []},
            "other surface": {"surfaces": [on_surface("memory", of)]},
            "unknown change": {"surfaces": [on_surface("tests", change("change-9"))]},
            "source": {"source": reference(STYLE, "## Names")},
            "condition": {"condition": CONDITION}, "depends_on": {"depends_on": [reference(STYLE)]},
            "proof": {"proof": "decision"}}
        # Each ordered pair for the item of a surface, and each variant in either list for
        # the restriction of an interface that the change names.
        cases = [(first, [], *pair) for pair in itertools.permutations(variants, 2)]
        cases += [(restriction, [self.INTERFACE], *pair) for name in variants
                  for pair in ((name, "same"), ("same", name))]
        decisions = set()
        for item, names, left, right in cases:
            rest = [restriction, *others] if item is first else [first, *others]
            record = self.record({**item, **variants[left]}, {**item, **variants[right]}, *rest,
                                 of={**of, "interfaces": names},
                                 interfaces=[interface("no-new-column")],
                                 features={"task.tests": known("required")})
            with self.subTest(item["obligation_id"], author=left, review=right):
                # Both checks also validate their result. The swapped pair has the other one.
                early = list(variants).index(left) < list(variants).index(right)
                result = (self.implementing if early else self.after)(record)

                both = [{**item, **variants[name]} for name in (left, right)]
                covers = any(entry["change_id"] == "change-1" for row in both
                             for entry in row["surfaces"])
                self.assertEqual(self.subjects(result, "interface_unnamed"), [
                    f"change-1 → code → {name}" for name in ("help-format", "report-format")
                    if covers and name not in names
                    and any(name in row["interfaces"] for row in both)])
                decisions.add((early, result["decision"]))
        self.assertEqual(decisions, set(itertools.product((True, False), ("complete", "gaps"))))

    def test_conflicting_item_still_shows_what_it_names(self) -> None:
        of = change()
        first, *others = surface_items(of)
        other = {**first, "source": reference(STYLE, "## Names")}
        cases = ((gap("change_unknown", subject="change-9 → code"),
                  {"surfaces": [on_surface("tests", change("change-9"))]}),
                 (gap("interface_unnamed", subject="change-1 → code → report-format"),
                  {"interfaces": [self.INTERFACE]}))
        for expected, named in cases:
            for written, reviewed in (({**first, **named}, other), (other, {**first, **named})):
                with self.subTest(expected["reason"], author=written is not other):
                    result = self.implementing(self.record(written, reviewed, *others, of=of))

                    self.assertEqual({row["obligation_id"]: row["reasons"]
                                      for row in result["conflicting"]},
                                     {first["obligation_id"]: ["owner_conflict"]})
                    self.assertEqual(result["gaps"], [expected])

    def test_party_that_lists_an_item_for_a_surface_needs_the_named_interface(self) -> None:
        of = change()
        items = surface_items(of)
        listed = interface(items[1]["obligation_id"])
        expected = gap("interface_unnamed", subject="change-1 → code → report-format")
        record = change_input(*items, changes=[of], interfaces=[listed])
        named = {**record, "changes": [{**of, "interfaces": [self.INTERFACE]}]}
        waived = {**record, "waivers": [surface_waiver(items[1])]}

        for checked in (record, waived):
            self.assert_only_gap(self.after(checked), expected)
            self.assert_only_gap(self.implementing(checked), expected)
        self.assertEqual(self.after(named)["gaps"], [])


class LoadRestrictionTests(ChangeCase):
    """A restriction may be a load with another condition in each workflow."""

    NAME = f"load:{STYLE}"
    ABSENT = "task.tests == absent"
    LATER = ("implementer", "reviewer", "keeper")

    def check(self, *conditions: str | None, tests: Json | None = None,
              own: str | None = None, unread: bool = False) -> Json:
        """Check a changed interface with loads of the planner, the tester and the implementer."""
        of = change(interfaces=["report-format"])
        workflows = ("planning", "tests", "implementation")
        given = [*conditions, own] if own else conditions
        loads = {workflow: [(STYLE, condition)] for workflow, condition in zip(workflows, given)}
        record = change_input(*surface_items(of), changes=[of], interfaces=[interface(self.NAME)],
                              features={} if tests is None else {"task.tests": tests})
        for item in record["scopes"]:
            if item["workflow"] in loads:
                item["pin"]["sources"] = [pinned_source(STYLE)]
        if unread:
            record["receipts"] = [item for item in record["receipts"]
                                  if item["source"]["path"] != STYLE
                                  or item["role"] not in self.LATER]
        return self.after(record, MemoryReader(READING_FILES, loads=loads))

    def results(self, result: Json) -> dict[str, tuple[str, str | None]]:
        """Return the condition result and condition of the load for each role."""
        return {row["role"]: (row["condition_result"], row["condition"])
                for name in ("expected", "excluded") for row in result[name]
                if row["obligation_id"] == self.NAME}

    def test_loads_with_other_conditions_in_two_workflows_do_not_conflict(self) -> None:
        for conditions, shown in (((CONDITION, None), None), ((None, None), None),
                                  ((CONDITION, CONDITION), CONDITION),
                                  ((CONDITION, self.ABSENT), f"({self.ABSENT}) or ({CONDITION})")):
            with self.subTest(repr(conditions)):
                result = self.check(*conditions, tests=known("required"))
                unread = self.check(*conditions, tests=known("required"), unread=True)

                self.assert_complete(result)
                self.assertEqual({role: self.results(result)[role] for role in self.LATER},
                                 dict.fromkeys(self.LATER, ("true", shown)))
                self.assertEqual(unread["conflicting"], [])
                self.assertEqual({row["role"] for row in unread["missing"]
                                  if row["obligation_id"] == self.NAME},
                                 {"implementer", "reviewer"})

    def test_role_without_the_load_reads_it_unless_every_condition_is_false(self) -> None:
        both = (CONDITION, self.ABSENT)
        for tests, conditions, state in (
                (known("required"), both, "true"), (known("absent"), both, "true"),
                (None, both, "unknown"), (known("other"), both, "false"),
                (None, (CONDITION, None), "true"),
                (known("other"), (CONDITION, "task.flow == full"), "unknown")):
            with self.subTest(tests=tests, conditions=conditions):
                result = self.check(*conditions, tests=tests)

                self.assert_complete(result)
                self.assertEqual({self.results(result)[role][0] for role in self.LATER}, {state})
                self.assertEqual([row["role"] for row in result["excluded"]
                                  if row["role"] in self.LATER],
                                 sorted(self.LATER, key=("implementer", "keeper", "reviewer").index)
                                 if state == "false" else [])

    def test_joined_conditions_of_three_loads_have_a_fixed_order(self) -> None:
        class Placed(str):
            """A text whose hash gives its place in a set."""

            def __hash__(self) -> int:
                return self.place

        texts = ("task.tests == absent", "task.tests == other", "task.tests == required")
        for places in itertools.permutations(range(3)):
            with self.subTest(places):
                conditions = list(map(Placed, texts))
                for condition, place in zip(conditions, places):
                    condition.place = place

                shown = self.results(self.check(*conditions[:2], own=conditions[2]))

                self.assertEqual({shown[role][1] for role in ("reviewer", "keeper")},
                                 {" or ".join(f"({text})" for text in texts)})

    def test_role_with_the_load_keeps_its_own_condition(self) -> None:
        result = self.check(None, None, own=CONDITION, tests=known("absent"))

        self.assert_complete(result)
        self.assertEqual(self.results(result), {
            "planner": ("true", None), "tester": ("true", None),
            "implementer": ("false", CONDITION), "reviewer": ("true", None),
            "keeper": ("true", None)})

    def test_other_restriction_with_two_conditions_is_still_a_conflict(self) -> None:
        of = change(interfaces=["report-format"])
        items = [obligation("no-new-column", role=role, phase=phase, heading="## Limits",
                            proof="reading", condition=condition)
                 for role, phase, condition in (("planner", "planning", CONDITION),
                                                ("tester", "tests", None))]

        result = self.after(change_input(*items, *surface_items(of), changes=[of],
                                         interfaces=[interface("no-new-column")]))

        self.assertEqual({(row["obligation_id"], *row["reasons"])
                          for row in result["conflicting"]},
                         {("no-new-column", "condition_conflict")})
        self.assertEqual({row["condition"] for row in result["conflicting"]
                          if row["role"] == "implementer"}, {None, CONDITION})


class ReferenceTests(ChangeCase):
    def dependent(self, *owned: tuple[Json, Json], depends_on: Json,
                  changes: Iterable[Json] = (change(),)) -> list[Json]:
        """Return what an item depends on next to owners with one dependency each."""
        owners = [obligation(f"owner-{number}", role="planner", phase="planning",
                             proof="reading", depends_on=[needed], **source)
                  for number, (source, needed) in enumerate(owned)]
        item = obligation("keep-names", heading="## Evidence", depends_on=[depends_on])

        result = self.build(change_input(*owners, item, changes=changes),
                            MemoryReader(READING_FILES))

        return self.row(result, "keep-names")["depends_on"]

    def test_dependency_on_a_file_or_section_reaches_the_owners_inside_it(self) -> None:
        names, limits = reference(STYLE, "## Names"), reference(TESTING, "## Limits")
        inner = reference(TESTING, "## Limits → ### Scope")

        for owner, needed, depends_on in ((names, limits, reference(STYLE)),
                                          (inner, names, limits)):
            with self.subTest(repr(depends_on)):
                self.assertCountEqual(self.dependent((owner, needed), depends_on=depends_on),
                                      [depends_on, needed])
                self.assertEqual(self.dependent((owner, needed), depends_on=depends_on,
                                                changes=()), [depends_on])

    def test_dependency_does_not_reach_the_owner_of_another_section(self) -> None:
        limits, needed = reference(TESTING, "## Limits"), reference(STYLE, "## Names")

        for owner in (reference(TESTING, "## Review"), reference(TESTING, "## Limits and more"),
                      reference(CONTRACTS, "## Meter")):
            with self.subTest(repr(owner)):
                self.assertEqual(self.dependent((owner, needed), depends_on=limits), [limits])

    def test_changed_section_makes_what_depends_on_the_whole_file_stale(self) -> None:
        item = obligation("keep-names", depends_on=[reference(STYLE)])
        edited = MemoryReader({**READING_FILES, STYLE: READING_FILES[STYLE].replace(
            b"Use whole words.", b"Use short words.")})

        result = self.after(change_input(item, changes=[change()]), edited)

        self.assertEqual(self.states(result, item),
                         ("stale", "stale", "not_required", "input_changed"))

    def test_contract_path_that_holds_the_separator_of_an_id_is_refused(self) -> None:
        record = change_input(interfaces=[interface()])
        record["interfaces"][0]["parties"][0]["contract"] = reference(
            f"{CONTRACTS} → ## Report")

        self.assertRaises(ValueError, self.after, record)

    def test_read_copy_of_a_restriction_names_no_surface(self) -> None:
        code = change(interfaces=["report-format"])
        items = surface_items(code)
        restriction = items[1]["obligation_id"]

        result = self.after(change_input(*items, changes=[code],
                                         interfaces=[interface(restriction)]))

        self.assertEqual(self.row(result, restriction, "reviewer")["surfaces"],
                         [on_surface("tests", code)])
        for role in ("implementer", "keeper"):
            self.assertEqual(self.row(result, restriction, role)["surfaces"], [])


RULE = "work:docs/rule.md"
TABLE = "work:docs/table.md"
SPELLED_FILES = {
    **READING_FILES, TABLE: b"# Table\n\n## Rows\n\nOne row.\n\n## Report\n\nNo column.\n",
    RULE: (b"# Rule\n\n## Keep evidence\n\nKeep it.\n\n### Detail\n\nSee the table.\n\n"
           b"## Beside\n\n### Other\n\nNothing depends on this.\n")}
EDITED_TABLE = {**SPELLED_FILES, TABLE: SPELLED_FILES[TABLE].replace(b"One row.", b"Two rows.")}
# Every list holds the accepted spellings of one section.
KEEP = ("## Keep evidence", "# Rule → ## Keep evidence")
DETAIL = ("### Detail", "# Rule → ### Detail", "## Keep evidence → ### Detail",
          "# Rule → ## Keep evidence → ### Detail")
BESIDE = ("## Beside", "# Rule → ## Beside", "### Other", "# Rule → ## Beside → ### Other")


def spelled_scopes(*without: str) -> list[Json]:
    """Return scopes that may read the rule and the table, except these roles the rule."""
    return [{**item, "authorized_paths": [*item["authorized_paths"], TABLE,
                                          *([] if item["role"] in without else [RULE])]}
            for item in change_scopes()]


def recorded(record: Json, rows: Iterable[Json], files: Mapping[str, bytes]) -> Json:
    """Return an input with a receipt and evidence for every readable section of these rows."""
    reader = MemoryReader(files)
    receipts, proofs = [], []
    for row in rows:
        places = {(source["path"], source["heading"]) for source in (row["source"],
                                                                     *row["depends_on"])}
        sources = [{**reference(*place), "digest": reader.section(*place)["digest"]}
                   for place in sorted(places, key=repr)]
        sources = [source for source in sources if source["digest"] is not None]
        name = f"receipt-{row['role']}-{row['obligation_id']}"
        receipts += [receipt(row, receipt_id=f"{name}-{number}", source=source)
                     for number, source in enumerate(sources)]
        if row["proof"] != "reading":
            proofs.append(evidence(row, inputs=sources))
    return {**record, "receipts": receipts, "evidence": proofs}


def renewed(old: Json, new: Json, role: str = "implementer") -> Json:
    """Return the old input in which one role alone has read and proven everything again."""
    return {**old, **{name: [after if after["role"] == role else before
                             for before, after in zip(old[name], new[name], strict=True)]
                      for name in ("receipts", "evidence")}}


def respelled(record: Json, spelling: Mapping[tuple[str, str | None], str | None]) -> Json:
    """Return a copy in which receipts and evidence name some sections in another way."""
    def apply(source: Json) -> Json:
        place = source["path"], source["heading"]
        return {**source, "heading": spelling.get(place, source["heading"])}

    return {**record,
            "receipts": [{**item, "source": apply(item["source"])} for item in record["receipts"]],
            "evidence": [{**item, "inputs": list(map(apply, item["inputs"]))}
                         for item in record["evidence"]]}


class SpellingCase(ChangeCase):
    """A section has several accepted headings, because a path may leave out its first levels."""

    CODE = change()

    def owner(self, heading: str | None, needed: Json = reference(TABLE), path: str = RULE,
              name: str = "keep-rule") -> Json:
        return obligation(name, path=path, heading=heading, depends_on=[needed])

    def items(self, *depends_on: Json) -> list[Json]:
        """Return the obligations for the surfaces of the change with these dependencies."""
        return [{**item, "depends_on": list(depends_on)} for item in surface_items(self.CODE)]

    def spelled(self, *items: Json, files: Mapping[str, bytes] = SPELLED_FILES,
                **fields: Any) -> Json:
        """Build an input in which every row of the expected map is read and proven."""
        record = change_input(*items, files=files, **{
            "changes": [self.CODE], "scopes": spelled_scopes(), **fields})
        rows = self.build({**record, "receipts": [], "evidence": []}, MemoryReader(files))
        return recorded(record, rows["expected"], files)

    def check(self, record: Json, files: Mapping[str, bytes] = SPELLED_FILES) -> Json:
        return self.after(record, MemoryReader(files))

    def places(self, result: Json, item: Json) -> list[tuple[str, int, int]]:
        """Return the range of every dependency of a row, without the spelling of any."""
        reader = MemoryReader(SPELLED_FILES)
        row = self.row(result, item["obligation_id"], item["role"])
        found = [(source["path"], reader.section(**source)) for source in row["depends_on"]]
        return sorted((path, section["start"], section["end"]) for path, section in found)

    def place(self, path: str, heading: str | None = None) -> tuple[str, int, int]:
        section = MemoryReader(SPELLED_FILES).section(path, heading)
        self.assertEqual(section["status"], "found", msg=repr((path, heading)))
        return path, section["start"], section["end"]


class SpellingTests(SpellingCase):
    def assert_table_makes_stale(self, owner: Json, depends_on: Json) -> None:
        """Change the table and let only the owner of the rule read and prove it again."""
        items = self.items(depends_on)
        old, new = (self.spelled(owner, *items, files=files)
                    for files in (SPELLED_FILES, EDITED_TABLE))

        first = self.check(old)
        result = self.check(renewed(old, new), EDITED_TABLE)

        self.assert_complete(first)
        self.assertEqual(result["decision"], "gaps")
        self.assertEqual({row["obligation_id"]: row["reasons"] for row in result["stale"]},
                         {item["obligation_id"]: ["dependency_stale", "input_changed"]
                          for item in items})
        self.assertEqual(self.route(result)["decision"], "gaps")
        self.assert_complete(self.check(new, EDITED_TABLE))

    def test_dependency_and_owner_in_different_spellings_share_what_the_owner_needs(self) -> None:
        for owned, named in itertools.product(KEEP, KEEP):
            with self.subTest(owner=owned, dependency=named):
                self.assert_table_makes_stale(self.owner(owned), reference(RULE, named))

    def test_owner_of_a_child_is_followed_in_every_spelling(self) -> None:
        for owned, named in itertools.product(DETAIL, KEEP):
            with self.subTest(owner=owned, dependency=named):
                self.assert_table_makes_stale(self.owner(owned), reference(RULE, named))

    def test_only_a_part_of_a_dependency_brings_its_own_dependencies(self) -> None:
        beside = [(owned, named) for owned in BESIDE for named in (*KEEP, *DETAIL)]
        parents = list(itertools.product((None, "# Rule", *KEEP), DETAIL))
        inside = list(itertools.product((*KEEP, *DETAIL), ("# Rule", None)))
        for followed, pairs in ((False, beside + parents), (True, inside)):
            for owned, named in pairs:
                with self.subTest(owner=owned, dependency=named):
                    items = self.items(reference(RULE, named))
                    result = self.check(self.spelled(self.owner(owned), *items))

                    needed = [self.place(TABLE)] if followed else []
                    self.assertEqual(self.places(result, items[0]), sorted(
                        [self.place(RULE, named), self.place(PARSER), *needed]))

    def test_owner_of_a_whole_file_is_followed_from_the_heading_that_holds_all_of_it(self) -> None:
        self.assert_table_makes_stale(self.owner(None), reference(RULE, "# Rule"))

    def test_sections_with_equal_headings_stay_apart(self) -> None:
        limits, reviewing = "## Limits → ### Scope", "# Testing → ## Review → ### Scope"
        owner = self.owner(limits, path=TESTING)
        for named, followed in ((reviewing, False), ("# Testing → " + limits, True)):
            with self.subTest(named):
                items = self.items(reference(TESTING, named))

                result = self.check(self.spelled(owner, *items))

                self.assert_complete(result)
                self.assertEqual(self.place(TABLE) in self.places(result, items[0]), followed)

    def test_chain_and_cycle_with_mixed_spellings_name_each_section_once(self) -> None:
        owners = [self.owner("### Detail", reference(STYLE, "# Style → ## Names")),
                  self.owner("## Names", reference(TABLE, "## Rows"), STYLE, "keep-names"),
                  self.owner("# Table → ## Rows", reference(RULE, "## Keep evidence"), TABLE,
                             "keep-rows")]
        items = self.items(reference(RULE, "# Rule → ## Keep evidence"))
        record = self.spelled(*owners, *items)
        listed = record["author"]["obligations"]
        permuted = {**record, "author": author(*listed[::-1]), "scopes": record["scopes"][::-1]}
        reader = MemoryReader(SPELLED_FILES)

        result = self.after(record, reader)

        self.assert_complete(result)
        self.assertEqual(self.places(result, items[0]), sorted([
            self.place(RULE, "## Keep evidence"), self.place(STYLE, "## Names"),
            self.place(TABLE, "## Rows"), self.place(PARSER)]))
        self.assertEqual(self.check(permuted), result)
        self.assertEqual(len(reader.section_calls), len(set(reader.section_calls)))

    def test_revoked_file_behind_another_spelling_blocks(self) -> None:
        items = self.items(reference(RULE, KEEP[1]))
        scopes = spelled_scopes()
        for item in scopes:
            item["effective"]["revoked"] = [reference(TABLE)] if item["role"] == "planner" else []

        result = self.check(self.spelled(self.owner(KEEP[0]), *items, scopes=scopes))

        self.assertEqual({row["role"] for row in result["scopes"] if row["differences"]},
                         {"implementer", "reviewer"})


class OneSectionTests(SpellingCase):
    """Whoever read or proved a section once is not asked again because of its spelling."""

    def test_records_that_differ_only_in_a_spelling_have_the_same_rows(self) -> None:
        def view(named: str, needed: str) -> list[Json]:
            items = self.items(reference(RULE, named))
            owner = self.owner("## Keep evidence", reference(TABLE, needed))
            usual = self.spelled(self.owner("## Keep evidence", reference(TABLE, "## Rows")),
                                 *self.items(reference(RULE, "## Keep evidence")))
            lists = {"author": author(*WORK, owner, *items), "review": review(*WORK, owner, *items)}
            result = self.check({**usual, **lists})
            self.assert_complete(result)
            rows = json.loads(json.dumps(result["expected"]))
            for row in rows:
                for source in (*row["depends_on"], *(item["source"]
                                                     for item in row["dependencies"])):
                    source["heading"] = self.place(**source)[1:]
                for name in ("depends_on", "dependencies"):
                    row[name].sort(key=repr)
            return rows

        expected = view("## Keep evidence", "## Rows")
        for named, needed in itertools.product(KEEP, ("## Rows", "# Table → ## Rows")):
            with self.subTest(dependency=named, needed=needed):
                self.assertEqual(view(named, needed), expected)

    def test_two_lists_with_two_spellings_name_one_dependency(self) -> None:
        for names in itertools.permutations(KEEP):
            with self.subTest(names):
                first, second = ([self.owner("## Beside", reference(TABLE)),
                                  *self.items(reference(RULE, name))] for name in names)
                record = self.spelled(*first)
                record["review"] = review(*WORK, *second)

                result = self.check(record)

                self.assert_complete(result)
                self.assertEqual(self.places(result, first[1]),
                                 sorted([self.place(RULE, names[0]), self.place(PARSER)]))

    def test_changed_file_and_the_heading_that_holds_all_of_it_are_one_dependency(self) -> None:
        self.CODE = change(path=RULE)
        items = self.items(reference(RULE, "# Rule"))
        record = self.spelled(*self.items())
        record.update(author=author(*WORK, *items), review=review(*WORK, *items))

        result = self.check(record)

        self.assert_complete(result)
        self.assertEqual(self.row(result, items[0]["obligation_id"], "reviewer")["depends_on"],
                         [reference(RULE)])
        longer = {**SPELLED_FILES, RULE: SPELLED_FILES[RULE] + b"\n# Annex\n\nMore.\n"}
        both = self.check(self.spelled(*items, files=longer), longer)
        self.assertEqual(self.row(both, items[0]["obligation_id"], "reviewer")["depends_on"],
                         [reference(RULE, "# Rule"), reference(RULE)])

    def test_receipt_and_evidence_count_for_every_spelling_of_their_section_alone(self) -> None:
        items = self.items(reference(RULE, KEEP[1]))
        record = self.spelled(*items)
        self.assert_complete(self.check(record))
        place = (RULE, KEEP[1])

        self.assert_complete(self.check(respelled(record, {place: KEEP[0]})))

        reader = MemoryReader(SPELLED_FILES)
        for heading in (None, "### Detail", "## Beside", "## Gone"):
            with self.subTest(heading):
                other = respelled(record, {place: heading})
                for source in (*(item["source"] for item in other["receipts"]),
                               *(source for item in other["evidence"]
                                 for source in item["inputs"])):
                    if source["path"] == RULE:
                        source["digest"] = (reader.section(RULE, heading)["digest"]
                                            or source["digest"])

                result = self.check(other)

                row = self.row(result, items[0]["obligation_id"], "reviewer")
                self.assertEqual((row["reading"], row["reason"], row["technical"]),
                                 ("missing", "dependency_missing", "missing"))

    def test_old_receipt_and_evidence_in_another_spelling_are_stale(self) -> None:
        items = self.items(reference(RULE, KEEP[1]))
        record = respelled(self.spelled(*items), {(RULE, KEEP[1]): KEEP[0]})
        edited = {**SPELLED_FILES, RULE: SPELLED_FILES[RULE].replace(b"Keep it.", b"Keep all.")}

        result = self.check(record, edited)

        self.assertEqual(self.states(result, items[0]),
                         ("stale", "stale", "not_required", "input_changed"))


class UnreadableSectionTests(SpellingCase):
    def test_section_that_only_another_role_may_read_is_still_followed(self) -> None:
        items = self.items(reference(RULE, KEEP[1]))
        owner = self.owner(KEEP[0])

        result = self.check(self.spelled(owner, *items, scopes=spelled_scopes("reviewer")))

        row = self.row(result, items[0]["obligation_id"], "reviewer")
        self.assertIn(reference(TABLE), row["depends_on"])
        self.assertEqual({entry["source"]["path"]: entry["reason"] for entry in
                          row["dependencies"]}, {RULE: "source_unauthorized", PARSER: None,
                                                 TABLE: None})
        self.assertEqual(result["decision"], "gaps")

    def test_headings_alone_decide_when_a_section_cannot_be_read(self) -> None:
        text = SPELLED_FILES[RULE]
        twice = {**SPELLED_FILES, RULE: text + b"\n## Keep evidence\n\nAgain.\n"}
        renamed = {**SPELLED_FILES, RULE: text.replace(b"## Keep evidence", b"## Keep proof")}
        deleted = {path: raw for path, raw in SPELLED_FILES.items() if path != RULE}
        roles = [item["role"] for item in change_scopes()]
        cases = {"repeated": (twice, ()), "missing": (renamed, ()), "deleted": (deleted, ()),
                 "unauthorized": (SPELLED_FILES, roles)}
        for (name, (files, without)), owned in itertools.product(cases.items(), (
                "## Keep evidence", "## Keep evidence → ### Detail")):
            with self.subTest(name, owner=owned):
                items = self.items(reference(RULE, "## Keep evidence"))
                record = self.spelled(self.owner(owned), *items, files=files,
                                      scopes=spelled_scopes(*without))
                reader = MemoryReader(files)

                result = self.after(record, reader)

                row = self.row(result, items[0]["obligation_id"], "reviewer")
                self.assertEqual(row["depends_on"], [reference(RULE, "## Keep evidence"),
                                                     reference(TABLE), reference(PARSER)])
                self.assertEqual((result["decision"], row["reading"]), ("gaps", "missing"))
                self.assertEqual(RULE in {path for path, _ in reader.section_calls},
                                 name != "unauthorized")

    def test_section_that_one_role_alone_may_read_is_still_followed(self) -> None:
        roles = [item["role"] for item in change_scopes()]
        for role in roles:
            with self.subTest(role):
                items = self.items(reference(RULE, KEEP[1]))
                scopes = spelled_scopes(*(name for name in roles if name != role))

                result = self.build(self.spelled(self.owner(KEEP[0]), *items, scopes=scopes),
                                    MemoryReader(SPELLED_FILES))

                self.assertIn(reference(TABLE), self.row(
                    result, items[0]["obligation_id"], "reviewer")["depends_on"])

    def test_two_sections_that_cannot_be_read_stay_two_dependencies(self) -> None:
        named = [reference(RULE, "## Gone"), reference(RULE, "## Lost")]
        items = self.items(*named)

        result = self.check(self.spelled(*items))

        self.assertEqual(self.row(result, items[0]["obligation_id"], "reviewer")["depends_on"],
                         [*named, reference(PARSER)])
        self.assertEqual(result["decision"], "gaps")


class SpelledArmTests(SpellingCase):
    """A comparison reads no file, so an exclusion counts for every heading of its contract."""

    def arm(self, name: str, contract: Json, *waived: str) -> Json:
        """Return a complete arm whose interface has this contract for its consumer."""
        parties = interface()["parties"]
        parties[1] = {**parties[1], "contract": contract}
        waivers = [{**waiver(contract_id(contract)), "waiver_id": f"waiver-{role}", "role": role,
                    "phase": phase} for role, phase in (("implementer", "implementation"),
                                                        ("reviewer", "review")) if role in waived]
        self.CODE = change(interfaces=["report-format"])
        result = self.check(self.spelled(*self.items(), record_id=name, waivers=waivers,
                                         interfaces=[interface(parties=parties)]))
        self.assert_complete(result)
        self.assertEqual({row["role"] for row in result["excluded"]}, set(waived))
        return result

    def compare(self, control: Json, candidate: Json) -> tuple[str, list[tuple[str, str]]]:
        self.CODE = change(interfaces=["report-format"])
        result = coverage.compare_arms({
            "schema_version": 1, "kind": "coverage_comparison",
            "baseline": review(*WORK, *self.items()), "treatment_differences": [],
            "arms": {"control": control, "candidate": candidate},
            "resources": {"control": {}, "candidate": {}}})
        return result["equivalence"], [(row["reason"], row["arm"]) for row in result["reasons"]]

    def test_contract_that_one_arm_excludes_and_the_other_requires_is_denied(self) -> None:
        for one, other in itertools.product(("## Report", "# Contracts → ## Report"), repeat=2):
            with self.subTest(excluded=one, required=other):
                excluding = self.arm("one", reference(CONTRACTS, one), "reviewer")
                requiring = self.arm("other", reference(CONTRACTS, other))

                self.assertEqual(self.compare(excluding, requiring),
                                 ("denied", [("exclusion_differs", "control")]))
                self.assertEqual(self.compare(requiring, excluding),
                                 ("denied", [("exclusion_differs", "candidate")]))

    def test_exclusions_of_other_contracts_or_roles_do_not_decide(self) -> None:
        full, short = (reference(CONTRACTS, heading) for heading in (
            "# Contracts → ## Report", "## Report"))
        scope_, other = (reference(TESTING, f"# Testing → {name} → ### Scope")
                         for name in ("## Limits", "## Review"))
        pairs = {"both excluded": (self.arm("one", full, "reviewer"),
                                   self.arm("other", short, "reviewer")),
                 "same last heading": (self.arm("one", scope_, "reviewer"),
                                       self.arm("other", other)),
                 "child": (self.arm("one", reference(TESTING, "## Limits"), "reviewer"),
                           self.arm("other", reference(TESTING, "## Limits → ### Scope"))),
                 "other file": (self.arm("one", short, "reviewer"),
                                self.arm("other", reference(TABLE, "## Report")))}
        for name, pair in pairs.items():
            with self.subTest(name):
                self.assertEqual(self.compare(*pair), ("equal", []))

    def test_arms_that_waive_one_of_two_overlapping_contracts_alike_are_equal(self) -> None:
        self.CODE = change(interfaces=["report-format"])
        waived = reference(CONTRACTS, "## Report")
        waivers = [{**waiver(contract_id(waived)), "role": "reviewer", "phase": "review"}]
        for heading in ("# Contracts → ## Report", None):
            with self.subTest(heading):
                parties = interface()["parties"]
                parties[0]["contract"] = reference(CONTRACTS, heading)
                arms = [self.check(self.spelled(*self.items(), record_id=name, waivers=waivers,
                                                interfaces=[interface(parties=parties)]))
                        for name in ("one", "other")]

                self.assertEqual([self.ids(arm, "excluded") for arm in arms],
                                 [[contract_id(waived)]] * 2)
                self.assertEqual(self.compare(*arms), ("equal", []))

    def test_whole_contract_file_and_a_section_of_it_are_two_contracts(self) -> None:
        whole = {**waiver(f"contract:{CONTRACTS}"), "role": "reviewer", "phase": "review"}
        arms = []
        for name, contract, waivers in (("one", reference(CONTRACTS), [whole]),
                                        ("other", METER_CONTRACT, [])):
            self.CODE = change(interfaces=[name])
            parties = [{**party, "contract": contract} for party in interface()["parties"]]
            arms.append(self.check(self.spelled(
                *self.items(), record_id=name, waivers=waivers,
                interfaces=[interface(interface_id=name, parties=parties)])))

        self.assertEqual(self.compare(*arms), ("equal", []))
        self.assertEqual(self.compare(*arms[::-1]), ("equal", []))

    def naming(self, name: str, *headings: str, waived: str | None = None, role: str = "reviewer",
               files: Mapping[str, bytes] = SPELLED_FILES, **fields: Any) -> Json:
        """Return a complete arm that names sections of the rule as contracts of its interface.

        The role waives one of them and must read the others.
        """
        self.CODE = change(interfaces=["report-format"])
        parties = [{**party, "contract": reference(RULE, heading)} for party, heading in
                   zip(interface()["parties"], itertools.cycle(headings))]
        phases = {item["role"]: item["phase"] for item in change_scopes()}
        waivers = [] if waived is None else [
            {**waiver(contract_id(reference(RULE, waived))), "role": role, "phase": phases[role]}]
        result = self.check(self.spelled(
            *self.items(), record_id=name, waivers=waivers, files=files,
            interfaces=[interface(parties=parties)], **fields), files)
        self.assert_complete(result)
        self.assertEqual(len(result["excluded"]), len(waivers))
        return result

    def assert_compared(self, one: Json, other: Json, *denied: Json) -> None:
        """Require in both orders that exactly these arms exclude what the other one requires."""
        for control, candidate in ((one, other), (other, one)):
            reasons = [("exclusion_differs", name) for name, arm in (
                ("control", control), ("candidate", candidate)) if arm in denied]
            self.assertEqual(self.compare(control, candidate),
                             ("denied" if reasons else "equal", reasons))

    def test_shared_waiver_does_not_hide_what_one_arm_still_requires(self) -> None:
        for waived, required in itertools.permutations(KEEP):
            with self.subTest(waived=waived):
                one = self.naming("one", waived, waived=waived)
                other = self.naming("other", waived, required, waived=waived)

                self.assert_compared(one, other, one)

    def test_waiver_of_a_second_spelling_is_no_difference_while_the_section_is_required(
            self) -> None:
        for waived, required in itertools.permutations(KEEP):
            with self.subTest(waived=waived):
                both = self.naming("one", waived, required, waived=waived)

                self.assert_compared(both, self.naming("other", required))
                self.assert_compared(both, self.naming("other", waived))
                self.assert_compared(both, self.naming("other", waived, required, waived=required))

    def test_whole_file_and_the_heading_around_all_of_it_are_one_required_contract(self) -> None:
        waiving = self.naming("one", "# Rule", "## Beside", waived="# Rule")
        parties = [{**party, "contract": reference(RULE, heading)} for party, heading in zip(
            interface()["parties"], ("# Rule", None, "## Beside"))]
        whole = self.check(self.spelled(
            *self.items(), record_id="whole", interfaces=[interface(parties=parties)],
            waivers=[{**waiver(contract_id(reference(RULE, "# Rule"))), "role": "reviewer",
                      "phase": "review"}]))
        required = self.naming("other", "# Rule", "## Beside")

        self.assert_compared(whole, required)
        self.assert_compared(waiving, required, waiving)

    def test_another_section_with_the_same_last_heading_does_not_replace_a_waived_one(
            self) -> None:
        detail = b"### Detail\n\nSee the table.\n\n"
        files = {**SPELLED_FILES, RULE: b"# Rule\n\n## Keep evidence\n\n" + detail
                 + b"# Annex\n\n## More\n\n" + detail + b"## End\n"}
        waived, twin = "## Keep evidence → ### Detail", "# Annex → ### Detail"
        reader = MemoryReader(files)
        self.assertEqual(reader.section(RULE, waived)["digest"],
                         reader.section(RULE, twin)["digest"])
        for required in (waived, "# Rule → ### Detail"):
            with self.subTest(required):
                one = self.naming("one", waived, twin, waived=waived, files=files)

                self.assert_compared(one, self.naming("other", required, twin, files=files), one)

    def test_required_section_that_the_records_do_not_prove_to_be_the_same_is_denied(self) -> None:
        edited = {**SPELLED_FILES, RULE: SPELLED_FILES[RULE].replace(b"Keep it.", b"Drop it.")}
        one = self.naming("one", *KEEP, waived=KEEP[0])
        self.assert_compared(one, self.naming("other", KEEP[0], files=edited), one)

        scopes = spelled_scopes("keeper")
        unread = self.naming("one", KEEP[0], "## Beside", waived=KEEP[0], role="keeper",
                             scopes=scopes)
        self.assert_compared(unread, self.naming("other", KEEP[0], "## Beside", scopes=scopes),
                             unread)

    def test_equal_ids_or_equal_waivers_are_no_difference_in_different_versions(self) -> None:
        edited = {**SPELLED_FILES, RULE: SPELLED_FILES[RULE].replace(b"Keep it.", b"Drop it.")}

        self.assert_compared(self.naming("one", *KEEP, waived=KEEP[0]),
                             self.naming("other", KEEP[1], files=edited))
        self.assert_compared(self.naming("one", KEEP[0], waived=KEEP[0]),
                             self.naming("other", KEEP[1], waived=KEEP[1], files=edited))

    def test_copy_of_a_file_or_another_obligation_does_not_replace_what_is_waived(self) -> None:
        self.CODE = change(interfaces=["report-format"])
        copied, extra = "work:docs/copy.md", obligation("read-rule", role="reviewer",
                                                        phase="review", path=RULE, heading=KEEP[0])
        files = {**SPELLED_FILES, copied: SPELLED_FILES[RULE]}
        scopes = [{**item, "authorized_paths": [*item["authorized_paths"], copied]}
                  for item in spelled_scopes()]
        contract = contract_id(reference(RULE, KEEP[0]))
        listed = review(*WORK, *self.items(), extra)

        def arm(name: str, waived: str | None) -> Json:
            parties = [{**party, "contract": reference(path, KEEP[0])} for party, path in
                       zip(interface()["parties"], (RULE, copied, copied))]
            waivers = [] if waived is None else [
                {**waiver(waived), "role": "reviewer", "phase": "review"}]
            result = self.check(self.spelled(
                *self.items(), extra, record_id=name, waivers=waivers, files=files, scopes=scopes,
                interfaces=[interface(parties=parties)]), files)
            self.assert_complete(result)
            return result

        whole = arm("other", None)
        for waived in (contract, "read-rule"):
            with self.subTest(waived):
                result = coverage.compare_arms({
                    "schema_version": 1, "kind": "coverage_comparison", "baseline": listed,
                    "arms": {"control": arm("one", waived), "candidate": whole},
                    "treatment_differences": [], "resources": {"control": {}, "candidate": {}}})

                self.assertEqual([(row["reason"], row["arm"]) for row in result["reasons"]],
                                 [("exclusion_differs", "control")])

    def test_conflicting_contract_counts_as_required(self) -> None:
        def conflicting(name: str, *headings: str, waived: str | None = None) -> Json:
            """Return an arm whose author asks for another proof of the last contract."""
            self.CODE = change(interfaces=["report-format"])
            last = reference(RULE, headings[-1])
            parties = [{**party, "contract": reference(RULE, heading)} for party, heading in
                       zip(interface()["parties"], itertools.cycle(headings))]
            waivers = [] if waived is None else [
                {**waiver(contract_id(reference(RULE, waived))), "role": "reviewer",
                 "phase": "review"}]
            other = obligation(contract_id(last), role="reviewer", phase="review", **last)
            record = self.spelled(*self.items(), record_id=name, waivers=waivers,
                                  interfaces=[interface(parties=parties)])
            record["author"]["obligations"].append(other)
            result = self.check(record)
            self.assertEqual({row["obligation_id"] for row in result["conflicting"]},
                             {contract_id(last)})
            return result

        waiving = self.naming("one", KEEP[0], waived=KEEP[0])
        for heading in KEEP:
            with self.subTest(heading):
                self.assertEqual(self.compare(waiving, conflicting("other", heading))[1], [
                    ("exclusion_differs", "control"), ("arm_incomplete", "candidate")])
        self.assertEqual(self.compare(conflicting("one", *KEEP, waived=KEEP[0]),
                                      self.naming("other", KEEP[1]))[1],
                         [("arm_incomplete", "control")])


class ExcludedSurfaceTests(ChangeCase):
    def record(self) -> Json:
        """Build a result with a waived surface and a waived obligation without a surface."""
        code = change()
        items = surface_items(code)
        return self.after(change_input(
            *items, changes=[code], waivers=[surface_waiver(items[0]),
                                             surface_waiver(IMPLEMENTED)]))

    def test_excluded_row_names_its_surfaces(self) -> None:
        result = self.record()

        self.assert_complete(result)
        self.assertEqual({row["obligation_id"]: row["surfaces"] for row in result["excluded"]}, {
            "keep-evidence": [],
            "change-1-code-interface_consumers": [on_surface("interface_consumers", change())]})

    def test_surface_excluded_by_an_obligation_that_does_not_name_it_is_rejected(self) -> None:
        def surface(record: Json) -> Json:
            return record["routes"][0]["changes"][0]["surfaces"][0]

        def replace(record: Json) -> None:
            surface(record)["obligations"] = [key(IMPLEMENTED)]

        def add(record: Json) -> None:
            surface(record)["obligations"].append(key(IMPLEMENTED))

        def rename(record: Json) -> None:
            for row in record["excluded"]:
                row["surfaces"] = []

        def stray(record: Json) -> None:
            for row in record["excluded"]:
                if row["obligation_id"] == "keep-evidence":
                    row["surfaces"] = [on_surface("tests", change("change-9"))]

        def malform(record: Json) -> None:
            record["excluded"][0]["surfaces"] = ["tests"]

        for mutate in (replace, add, rename, stray, malform):
            with self.subTest(mutate.__name__):
                record = self.record()
                mutate(record)

                self.assertRaises(ValueError, coverage.validate_coverage, sealed(record))


class ChangeRecordTests(ChangeCase):
    def record(self) -> Json:
        """Build an input with both routes, a finding and open and excluded surfaces."""
        code = change(interfaces=["report-format"], after_finding="finding-1",
                      reuse_sites=known(["site-a", "site-b"]))
        page = change(route="documentation", interfaces=["report-format", "help-format"],
                      promises_behavior=unknown())
        waived = surface_item("publication", page)
        shared = surface_item("tests", code)
        shared["surfaces"].append(on_surface("parser", page))
        return change_input(
            *surface_items(code, "integration", "reproduction"), shared,
            surface_item("reuse_sites", code, "site-b"), waived, *surface_items(page, "page"),
            surface_item("memory", code, role="keeper", phase="memory"),
            changes=[code, page, change("change-2")], waivers=[surface_waiver(waived)],
            interfaces=[interface("no-new-column", "keep-evidence"),
                        interface(interface_id="help-format")])

    def test_surface_gaps_keep_the_record_valid_and_open(self) -> None:
        for check in (self.before, self.after):
            result = check(self.record())

            coverage.validate_coverage(json.loads(json.dumps(result)))
            self.assertEqual(result, sealed(result))
            self.assertEqual(result["decision"], "gaps")
            self.assertEqual({row["reason"] for row in result["gaps"]},
                             {"surface_missing", "surface_shared"})

    def test_permuted_lists_give_an_identical_record(self) -> None:
        record = self.record()
        # The lists of author and review share their surfaces, and a sealed list keeps its order.
        permuted = json.loads(json.dumps(record))
        for items in (permuted["changes"], permuted["interfaces"],
                      permuted["interfaces"][0]["parties"],
                      permuted["changes"][1]["interfaces"],
                      permuted["changes"][0]["reuse_sites"]["value"],
                      permuted["interfaces"][1]["parties"][1]["obligation_ids"],
                      *(item["surfaces"] for item in permuted["author"]["obligations"]),
                      permuted["author"]["obligations"], permuted["evidence"]):
            items.reverse()
        self.assertNotEqual(record, permuted)

        first, second = self.after(record), self.after(permuted)

        self.assertEqual((len(first["interfaces"]), len(first["routes"])), (2, 2))
        self.assertEqual(json.dumps(first), json.dumps(second))

    def test_check_leaves_changes_and_interfaces_unchanged(self) -> None:
        record = self.record()
        original = copy.deepcopy(record)

        result = self.after(record)
        self.assertEqual(len(result["routes"]), 2)
        result["routes"][0]["changes"][0]["reuse_sites"]["value"].clear()

        self.assertEqual(record, original)

    def test_contradictory_route_or_interface_is_rejected_although_the_digest_fits(self) -> None:
        code = ("routes", 0, "changes", 0)

        def surface(route: int, name: str, field: str, value: Any) -> Callable[[Json], None]:
            def apply(record: Json) -> None:
                row = next(row for row in record["routes"][route]["changes"][0]["surfaces"]
                           if row["surface"] == name)
                self.assertNotEqual(row[field], value)
                row[field] = value
            return apply

        def drop(*keys: Any) -> Callable[[Json], None]:
            def apply(record: Json) -> None:
                target: Any = record
                for name in keys:
                    target = target[name]
                target.pop(0)
            return apply

        def forget_gap(record: Json) -> None:
            record["gaps"] = [row for row in record["gaps"] if row["reason"] != "surface_shared"]

        def forget_item(record: Json) -> None:
            for name in ("expected", "missing", "pending", "observed", "for_review"):
                record[name] = [row for row in record[name]
                                if row["obligation_id"] != "no-new-column"]

        mutations = {
            "route": drop("routes"), "routes": changed("routes", value=[]),
            "change": drop(*code[:-1]), "surface": drop(*code, "surfaces"),
            "decision": changed("routes", 0, "decision", value="complete"),
            "state": surface(0, "interface_consumers", "state", "covered"),
            "reason": surface(0, "tests", "reason", None),
            "hidden obligation": surface(0, "integration", "obligations", []),
            "other obligation": surface(0, "interface_consumers", "obligations",
                                        [key(IMPLEMENTED)]),
            "promise": changed("routes", 1, "changes", 0, "promises_behavior",
                               value=known(False)),
            "finding": changed(*code, "after_finding", value=None),
            "sites": changed(*code, "reuse_sites", value=known(["site-b"])),
            "publication": changed("routes", 1, "changes", 0, "publication_required",
                                   value=known(True)),
            "extra field": changed("routes", 0, "extra", value="x"),
            "extra change field": changed(*code, "extra", value="x"),
            "gap": forget_gap, "expanded item": forget_item,
            "interface": drop("interfaces"), "interfaces": changed("interfaces", value=[]),
            "producer": changed("interfaces", 0, "producer", value="nobody"),
            "consumers": changed("interfaces", 0, "consumers", value=[]),
            "interface changes": drop("interfaces", 0, "changes"),
            "interface field": changed("interfaces", 0, "extra", value="x"),
            "unsorted parties": lambda record: record["interfaces"][0]["parties"].reverse(),
            "unsorted changes": lambda record: record["routes"][0]["changes"].reverse(),
            "repeated interface": lambda record: record["interfaces"].insert(
                0, copy.deepcopy(record["interfaces"][0])),
            "unsorted routes": lambda record: record["routes"].reverse(),
            "unsorted interfaces": lambda record: record["interfaces"].reverse()}
        built = self.after(self.record())
        self.assertEqual((len(built["interfaces"]), len(built["routes"])), (2, 2))
        for name, mutate in mutations.items():
            with self.subTest(name):
                record = self.after(self.record())
                mutate(record)
                self.assertNotEqual(sealed(record), record)

                self.assertRaises(ValueError, coverage.validate_coverage, sealed(record))

    def test_surface_cannot_be_closed_by_an_obligation_that_does_not_name_it(self) -> None:
        code = change()
        record = self.after(change_input(*surface_items(code, "interface_consumers", "tests"),
                                         changes=[code]))
        self.assert_only_gap(record, gap("surface_missing",
                                         subject="change-1 → code → integration"))
        row = record["routes"][0]["changes"][0]["surfaces"][2]
        row.update(state="covered", reason=None, obligations=[key(IMPLEMENTED)])
        record["routes"][0]["decision"] = "complete"
        record.update(gaps=[], decision="complete")

        self.assertRaises(ValueError, coverage.validate_coverage, sealed(record))

    def test_empty_routes_and_interfaces_need_a_record_without_changes(self) -> None:
        result = self.after(change_input(interfaces=[interface()]))

        self.assert_complete(result)
        self.assertEqual((result["interfaces"], result["routes"]), ([], []))
        for name, value in (("routes", [{}]), ("interfaces", [{}]), ("routes", [{
                "route": "code", "decision": "no_change", "changes": []}])):
            with self.subTest(name), self.assertRaises(ValueError):
                coverage.validate_coverage(sealed({**result, name: value}))


class ChangeInputTests(CoverageCase):
    """Interfaces, changes and surfaces are checked before any source is read."""

    def record(self) -> Json:
        code = change(interfaces=["report-format"], after_finding="finding-1",
                      reuse_sites=known(["site-a"]))
        return change_input(surface_item("reuse_sites", code, "site-a"), changes=[code],
                            interfaces=[interface("no-new-column")])

    def assert_rejected(self, mutations: Mapping[str, Callable[[Json], None]]) -> None:
        self.build(self.record(), MemoryReader(READING_FILES))
        for name, mutate in mutations.items():
            with self.subTest(name):
                record, reader = self.record(), MemoryReader(READING_FILES)
                mutate(record)

                with self.assertRaises(ValueError):
                    self.build(record, reader)
                self.assertEqual((reader.section_calls, reader.load_calls), ([], []))

    def test_fields_of_interfaces_changes_and_surfaces_are_exact(self) -> None:
        def drop(*keys: Any) -> Callable[[Json], None]:
            def apply(record: Json) -> None:
                target: Any = record
                for name in keys[:-1]:
                    target = target[name]
                target.pop(keys[-1])
            return apply

        item = ("author", "obligations", len(WORK), "surfaces", 0)
        for place, fields in ((("interfaces", 0), interface()),
                              (("interfaces", 0, "parties", 0), interface()["parties"][0]),
                              (("changes", 0), change()),
                              (item, on_surface("tests", change()))):
            self.assert_rejected({
                f"{place} extra": changed(*place, "extra", value="x"),
                **{f"{place} {field}": drop(*place, field) for field in fields}})

    def test_malformed_interfaces_are_rejected(self) -> None:
        parties = interface("no-new-column")["parties"]
        cases = [("interface_id", ""), ("producer", None), ("producer", "nobody"),
                 ("consumers", "report"), ("consumers", ["report", "report"]),
                 ("consumers", ["report", "nobody"]), ("consumers", ["report", "meter"]),
                 ("verification_owner", None), ("verification_owner", "nobody"),
                 ("verification_owner", ["checker"]), ("parties", []),
                 ("parties", [*parties, parties[0]]),
                 ("parties", [*parties, {**parties[0], "party_id": "stranger"}]),
                 ("parties", [*parties[:2], {**parties[2], "contract": None}]),
                 ("parties", [*parties[:2], {**parties[2], "contract": pinned(PAGE, b"")}]),
                 ("parties", [*parties[:2], {**parties[2], "obligation_ids": [""]}]),
                 ("parties", [*parties[:2], {**parties[2], "obligation_ids": ["a", "a"]}])]
        self.assert_rejected({
            "repeated": repeated("interfaces"),
            **{f"{field}={value!r}": changed("interfaces", 0, field, value=value)
               for field, value in cases}})

    def test_verification_owner_may_be_another_party(self) -> None:
        for owner in ("meter", "report"):
            record = self.record()
            record["interfaces"][0].update(verification_owner=owner, parties=[
                party for party in record["interfaces"][0]["parties"]
                if party["party_id"] != "checker"])

            result = self.build(record, MemoryReader(READING_FILES))

            self.assertNotIn(contract_id(CHECK_CONTRACT), self.ids(result, "expected"))
            self.assertIn(contract_id(METER_CONTRACT), self.ids(result, "expected"))

    def test_malformed_changes_are_rejected(self) -> None:
        cases = [("change_id", ""), ("route", "repair"), ("route", None), ("path", "page.md"),
                 ("path", "work:../page.md"), ("interfaces", None),
                 ("interfaces", ["report-format", "report-format"]), ("interfaces", [""]),
                 ("after_finding", ""), ("after_finding", True), ("reuse_sites", ["site-a"]),
                 ("reuse_sites", known("site-a")), ("reuse_sites", known(["a", "a"])),
                 ("reuse_sites", known([""])), ("reuse_sites", unknown("")),
                 *((field, value) for field in ("promises_behavior", "publication_required")
                   for value in (True, None, known("yes"), known(1), unknown(""),
                                 {"value": False, "reason": "none"}))]
        self.assert_rejected({
            "repeated": repeated("changes"),
            **{f"{field}={value!r}": changed("changes", 0, field, value=value)
               for field, value in cases}})

    def test_malformed_surfaces_are_rejected(self) -> None:
        place = ("author", "obligations", len(WORK), "surfaces")
        cases = [("change_id", ""), ("route", "repair"), ("surface", "reuse"),
                 ("surface", None), ("surface", "tests"), ("site", ""), ("site", 1)]
        self.assert_rejected({
            "repeated": repeated(*place),
            **{f"{field}={value!r}": changed(*place, 0, field, value=value)
               for field, value in cases}})


class EvidenceIdentityTests(OutcomeCase):
    def test_higher_revision_cannot_change_whose_result_it_is(self) -> None:
        identity = evidence(IMPLEMENTED)["evidence_id"]
        failed = evidence(IMPLEMENTED, verdict="fail", actor="reviewer-a")
        changes = {
            "obligation": {"obligation_id": "keep-names"}, "role": {"role": "reviewer"},
            "phase": {"phase": "review"}, "actor": {"actor": "implementer-a"},
            "kind": {"kind": "carried", "authority": pinned_source(GRANT)},
            "attempt": {"attempt_id": "implementer-implementation-2"}, "epoch": {"epoch": 2},
            "delivered revision": {"delivered_revision": "commit-2"},
            "time": {"observed_at": "2026-01-02T11:59:59.9Z"}}
        for name, fields in changes.items():
            with self.subTest(name):
                later = {**failed, "verdict": "pass", "revision": 2, **fields}
                own = evidence(IMPLEMENTED, evidence_id="evidence-own")

                for items in ((failed, later, own), (later, own, failed)):
                    result = self.prove(*items)

                    self.assert_open(result, "conflicting", "evidence_conflict")
                    self.assertEqual(result["gaps"], [gap("evidence_conflict",
                                                          subject=identity)])

    def test_identity_is_compared_with_every_earlier_revision(self) -> None:
        items = [evidence(IMPLEMENTED, verdict="fail", actor="reviewer-a"),
                 evidence(IMPLEMENTED, revision=2), evidence(IMPLEMENTED, revision=3)]
        times = [evidence(IMPLEMENTED, revision=number, observed_at=f"2026-01-02T{hour}:00:00Z")
                 for number, hour in ((1, 12), (2, 14), (3, 13))]

        for records in (items, times):
            self.assert_open(self.prove(*records), "conflicting", "evidence_conflict")


class FinishedRecordTests(OutcomeCase):
    def assert_invalid(self, record: Json) -> None:
        with self.assertRaises(ValueError):
            coverage.validate_coverage(record)

    def test_record_that_is_no_plain_json_is_rejected_with_a_value_error(self) -> None:
        values = {"set": {1}, "bytes": b"x", "mixed keys": {1: "x", "a": "y"},
                  "number": float("nan"), "tuple": ("x",)}
        places = {"surfaces": ("expected", 0, "surfaces", [None]),
                  "conflict": ("conflicting", [None]), "missing": ("missing", [None]),
                  "gap": ("gaps", [None]), "measurement": ("measurements", None)}
        for name, value in values.items():
            for place, path in places.items():
                with self.subTest(name, place=place):
                    record = self.after(proven_input())
                    wrapped = [{"value": value}] if path[-1] == [None] else {"reason": value}
                    changed(*path[:-1], value=wrapped)(record)

                    self.assert_invalid(record)

    def test_pass_must_name_its_evidence(self) -> None:
        record = self.after(proven_input())
        self.row(record)["evidence"] = None

        self.assert_invalid(sealed(record))

    def test_current_reading_must_name_its_receipt(self) -> None:
        record = self.after(proven_input())
        self.row(record)["receipt"] = None
        for row in record["observed"]:
            if row["obligation_id"] == "keep-evidence":
                row["receipt"] = None

        self.assert_invalid(sealed(record))

    def test_judged_row_needs_the_row_of_its_scope(self) -> None:
        current = self.after(proven_input())
        unread = self.after(outcome_input(receipts=[]))
        for name, record in (("current", current), ("missing", unread)):
            with self.subTest(name):
                record["scopes"] = [row for row in record["scopes"] if row["role"] != "tester"]

                self.assert_invalid(sealed(record))

    def test_item_without_a_scope_stays_valid_only_while_it_is_unread(self) -> None:
        def reason(record: Json) -> None:
            self.row(record, "write-tests", "tester")["reason"] = "receipt_missing"
            record["missing"][0]["reasons"][0] = "receipt_missing"

        def section(record: Json) -> None:
            self.row(record, "write-tests", "tester").update(digest="0" * 64, start=0, end=1)

        scopes = [item for item in chain_scopes() if item["role"] != "tester"]
        result = self.after(proven_input(scopes=scopes))

        self.assertEqual(self.states(result, TESTED),
                         ("missing", "missing", "not_required", "evidence_missing"))
        self.assertEqual(self.ids(result, "missing"), ["write-tests"])
        for mutate in (reason, section):
            with self.subTest(mutate.__name__):
                record = copy.deepcopy(result)
                mutate(record)

                self.assert_invalid(sealed(record))

    def test_passed_evidence_needs_a_known_delivered_revision(self) -> None:
        record = self.after(proven_input())
        record["delivered_revision"] = unknown()

        self.assert_invalid(sealed(record))


class RepeatedArmTests(OutcomeCase):
    def test_two_revisions_of_one_record_are_not_two_arms(self) -> None:
        baseline = review(*WORK)
        arms = {name: self.after(proven_input(review=baseline, revision=number))
                for number, name in enumerate(("control", "candidate"), 1)}

        result = coverage.compare_arms({
            "schema_version": 1, "kind": "coverage_comparison", "baseline": baseline,
            "arms": arms, "treatment_differences": [],
            "resources": {"control": {}, "candidate": {}}})

        self.assertEqual((result["equivalence"], result["reasons"]),
                         ("unknown", [{"reason": "arm_repeated", "arm": None}]))


def with_front_matter(text: bytes, load: str = "on-demand", loads: str = "") -> bytes:
    return f"---\ndescription: Apply one policy\nload: {load}\n{loads}---\n".encode() + text


def load_block(mandatory: Iterable[str] = (), conditional: Iterable[tuple[str, str]] = ()) -> str:
    """Build a load declaration from paths and from pairs of a condition and a path."""
    entries = "".join(f"    - path: {path}\n" for path in mandatory)
    lines = "loads:\n  schema_version: 1\n  mandatory:" + (f"\n{entries}" if entries else " []\n")
    for number, (condition, path) in enumerate(conditional):
        lines += "  conditional:\n" if number == 0 else ""
        lines += (f"    - condition_id: condition_{number}\n"
                  f"      condition: {json.dumps(condition)}\n"
                  f"      path: {path}\n      on_unknown: load\n")
    return lines


def workflow_file(mandatory: Iterable[str] = (),
                  conditional: Iterable[tuple[str, str]] = ()) -> bytes:
    return (f"---\ndescription: Run one phase\n{load_block(mandatory, conditional)}---\n"
            f"{engine.CITATION}\n").encode()


REGISTRY = b"""# Loads

## Condition features

Condition feature task.flow: `full` | `quick`
Condition feature task.tests: `required` | `absent`
Condition feature leaf.type: `leaf` | `composite`
Condition feature leaf.atomic-tests: `red` | `green`
Condition feature leaf.atomic-execution: `complete` | `absent`
Condition feature invocation.mode: `standalone` | `child`
Condition feature run.orchestrator: `none` | `spec-run`
Condition feature flag.characterize: `yes` | `no`
"""
LOADING = "root:rules/contract-loads.md"
ALWAYS_ON = "root:harness/claude/always-on.md"
QUALITY = "root:principles/quality.md"
LIVE_FILES = {
    **{path: with_front_matter(content) if path.startswith("root:rules/") else content
       for path, content in READING_FILES.items()},
    LOADING: with_front_matter(REGISTRY, "always"),
    ALWAYS_ON: b"Load the loading rule at session start.\n",
    "root:harness/claude/capabilities.md": b"hooks: no\n",
    QUALITY: b"# Quality\n\nCheck the result.\n",
    **{f"root:workflows/{name}.md": workflow_file(["rules/testing.md"])
       for name in ("planning", "tests", "review", "memory")},
    "root:workflows/implementation.md": workflow_file(["rules/testing.md"],
                                                      [(CONDITION, "rules/style.md")]),
}


def declared_loads(workflow: str) -> list[tuple[str, str | None]]:
    """Return what the live files declare for a workflow, written down independently."""
    return [(LOADING, None), (ALWAYS_ON, None), (f"root:workflows/{workflow}.md", None),
            (TESTING, None), *([(STYLE, CONDITION)] if workflow == "implementation" else [])]


def repinned(value: Any, files: Mapping[str, bytes]) -> Any:
    """Return a copy in which every reference with a digest names the bytes of these files."""
    if isinstance(value, list):
        return [repinned(item, files) for item in value]
    if not isinstance(value, dict):
        return value
    if value.keys() == {"path", "heading", "digest"}:
        section = MemoryReader(files).section(value["path"], value["heading"])
        return {**value, "digest": section["digest"] or value["digest"]}
    return {name: repinned(item, files) for name, item in value.items()}


def live_input(record: Json, files: Mapping[str, bytes] = LIVE_FILES,
               more: Mapping[str, Iterable[str]] = MappingProxyType({})) -> Json:
    """Return an input whose scopes authorize, pin and have read every load of their workflow.

    `more` names the paths that a workflow loads in addition to the live files.
    """
    record = copy.deepcopy(record)
    for owner in record["scopes"]:
        paths = sorted({*(path for path, _ in declared_loads(owner["workflow"])),
                        *more.get(owner["workflow"], ())})
        owner["authorized_paths"] = sorted({*owner["authorized_paths"], *paths})
        sources = [{**reference(path), "digest": "0" * 64} for path in paths]
        owner["pin"]["sources"] = sources
        read = {item["source"]["path"] for item in record["receipts"]
                if item["role"] == owner["role"] and item["source"]["heading"] is None}
        record["receipts"] += [
            {**receipt(IMPLEMENTED), "receipt_id": f"load-{owner['role']}-{number}",
             "role": owner["role"], "phase": owner["phase"], "attempt_id": owner["attempt_id"],
             "source": source} for number, source in enumerate(sources)
            if source["path"] not in read]
    return repinned(record, files)


class LiveCase(OutcomeCase):
    """A case with real files below a root, a work and a task directory."""

    def setUp(self) -> None:
        super().setUp()
        if not hasattr(engine, "LiveReader"):
            self.fail("the instruction meter has no live reader and no coverage operation")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        for name in ("root", "work", "task"):
            (self.directory / name).mkdir()
        for path, content in LIVE_FILES.items():
            self.write(path, content)

    def file(self, path: str) -> Path:
        return self.directory.joinpath(*path.split(":", 1))

    def write(self, path: str, content: bytes) -> None:
        self.file(path).parent.mkdir(parents=True, exist_ok=True)
        self.file(path).write_bytes(content)

    def reader(self) -> Any:
        return engine.LiveReader(*(self.directory / name for name in ("root", "work", "task")))

    def snapshot(self) -> dict[str, str]:
        return {str(path): os.readlink(path) if path.is_symlink() else sha256(path.read_bytes())
                for path in sorted(self.directory.rglob("*"))
                if path.is_symlink() or path.is_file()}

    def command(self, *arguments: str, meter: Any = None) -> tuple[int, str, str]:
        """Run one operation in this process and return its exit code and both streams."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            try:
                code = (meter or engine).main(list(arguments))
            except SystemExit as stop:
                code = stop.code
        return code, output.getvalue(), errors.getvalue()

    def cover(self, record: Any, phase: str = "after", *, omit: Iterable[str] = (),
              meter: Any = None) -> tuple[int, str, str]:
        """Run the coverage operation on a record, or on the exact bytes of an input file."""
        path = self.directory / "input.json"
        path.write_bytes(record if isinstance(record, bytes) else json.dumps(record).encode())
        bases = [text for name in ("root", "work", "task") if name not in omit
                 for text in (f"--{name}", str(self.directory / name))]
        return self.command("coverage", "--input", str(path), "--phase", phase, *bases, meter=meter)

    def result(self, record: Json, phase: str = "after", *, code: int) -> Json:
        """Return the printed record and require that no file changed."""
        before = self.snapshot()
        returned, output, errors = self.cover(record, phase)
        after = self.snapshot()
        after.pop(str(self.directory / "input.json"))
        before.pop(str(self.directory / "input.json"), None)
        self.assertEqual(before, after)
        self.assertEqual(returned, code, msg=output + errors)
        printed = json.loads(output)
        if printed["kind"] == "coverage":
            coverage.validate_coverage(printed)
        return printed

    def assert_invalid(self, outcome: tuple[int, str, str], message: str = "") -> None:
        code, output, errors = outcome
        self.assertEqual((code, output), (2, ""), msg=errors)
        self.assertIn("invalid-input: ", errors)
        self.assertIn(message, errors)


class LiveReaderTests(LiveCase):
    NOTES = "work:notes.md"
    CONTENT = ("# Notes\r\n\r\n## Résumé\r\n\r\nKeep it.\r\n"
               "```\r\n## Fenced\r\n```\r\n"
               "## Limits\r\n### Scope\r\nOne.\r\n"
               "## Review\r\n### Scope\r\nTwo.").encode()

    def test_reader_fulfills_the_protocol(self) -> None:
        self.assertIsInstance(self.reader(), coverage.SourceReader)

    def test_section_has_the_exact_bytes_of_the_file(self) -> None:
        self.write(self.NOTES, self.CONTENT)
        reader = self.reader()
        for heading, text in {
                "## Résumé": "## Résumé\r\n\r\nKeep it.\r\n```\r\n## Fenced\r\n```\r\n",
                "## Limits → ### Scope": "### Scope\r\nOne.\r\n",
                "## Review → ### Scope": "### Scope\r\nTwo.", "# Notes": self.CONTENT.decode(),
                None: self.CONTENT.decode()}.items():
            with self.subTest(heading):
                section = reader.section(self.NOTES, heading)
                start = self.CONTENT.index(text.encode())

                self.assertEqual(section, {"status": "found", "digest": sha256(text.encode()),
                                           "start": start, "end": start + len(text.encode())})
                self.assertEqual(reader.range_digest(self.NOTES, start, section["end"]),
                                 section["digest"])

    def test_heading_that_is_no_single_section_has_no_bytes(self) -> None:
        self.write(self.NOTES, self.CONTENT)
        for heading, status in (("### Scope", "repeated"), ("## Fenced", "missing"),
                                ("## Absent", "missing"), ("## Limits → ## Review", "missing")):
            with self.subTest(heading):
                self.assertEqual(self.reader().section(self.NOTES, heading),
                                 MemoryReader.answer(status))

    def test_whole_files_of_every_base_are_served(self) -> None:
        self.write("work:empty.txt", b"")
        reader = self.reader()
        for path in (PARSER, WAIVER, TESTING, "work:empty.txt"):
            with self.subTest(path):
                content = self.file(path).read_bytes()

                self.assertEqual(reader.section(path, None),
                                 MemoryReader.answer("found", content, 0))

    def test_range_outside_the_file_has_no_digest(self) -> None:
        reader, size = self.reader(), len(LIVE_FILES[PARSER])

        self.assertEqual(reader.range_digest(PARSER, 0, size), sha256(LIVE_FILES[PARSER]))
        self.assertEqual(reader.range_digest(PARSER, size, size), sha256(b""))
        for path, start, end in ((PARSER, 0, size + 1), (PARSER, -1, 2), (PARSER, 3, 2),
                                 ("work:absent.py", 0, 0)):
            with self.subTest(path=path, start=start, end=end):
                self.assertIsNone(reader.range_digest(path, start, end))

    def test_link_is_followed_only_inside_its_base(self) -> None:
        (self.directory / "outside").mkdir()
        (self.directory / "outside/secret.md").write_bytes(b"# Secret\n")
        for name, target in (("file.md", "../outside/secret.md"), ("folder", "../outside"),
                             ("other.md", "../task/waiver.md"), ("loop.md", "loop.md"),
                             ("inside.md", "docs/page.md")):
            (self.directory / "work" / name).symlink_to(target)
        reader = self.reader()

        for path in ("work:file.md", "work:folder/secret.md", "work:other.md", "work:loop.md"):
            with self.subTest(path):
                self.assertEqual(reader.section(path, None), MemoryReader.answer("unavailable"))
                self.assertIsNone(reader.range_digest(path, 0, 1))
        self.assertEqual(reader.section("work:inside.md", None),
                         MemoryReader.answer("found", LIVE_FILES[PAGE], 0))

    def test_source_without_readable_text_has_its_own_status(self) -> None:
        self.write("work:binary.md", b"\xff\xfe")
        self.write("work:logs/runs/today.jsonl", b"{}\n")
        os.mkfifo(self.directory / "work/pipe.md")
        reader = self.reader()
        for path, status in (("work:absent.md", "missing"), ("work:absent/file.md", "missing"),
                             ("work:docs", "unavailable"), ("work:binary.md", "unavailable"),
                             ("work:pipe.md", "unavailable"),
                             ("work:logs/runs/today.jsonl", "unavailable")):
            with self.subTest(path):
                self.assertEqual(reader.section(path, None), MemoryReader.answer(status))

    def test_file_is_read_once(self) -> None:
        reader = self.reader()
        first = reader.section(PAGE, None)

        self.write(PAGE, b"# Page\n\nOther text.\n")

        self.assertEqual(reader.section(PAGE, None), first)
        self.assertEqual(reader.range_digest(PAGE, 0, first["end"]), first["digest"])
        self.assertEqual(reader.section(PAGE, "# Page")["digest"], first["digest"])


    def test_instruction_that_changed_after_its_loads_were_read_is_unavailable(self) -> None:
        reader = self.reader()

        self.write(TESTING, LIVE_FILES[TESTING] + b"\nNew.\n")

        self.assertEqual(reader.section(TESTING, None), MemoryReader.answer("unavailable"))
        self.assertEqual(reader.section(STYLE, None)["status"], "found")


class LiveLoadTests(LiveCase):
    def rows(self, workflow: str = "implementation", **features: str) -> dict[str, tuple[Any, ...]]:
        found = self.reader().loads(workflow, "claude",
                                    {name.replace("_", "."): value
                                     for name, value in features.items()})
        self.assertEqual([row["path"] for row in found], sorted({row["path"] for row in found}))
        return {row["path"]: (row["condition"], row["result"]) for row in found}

    def test_loads_hold_the_workflow_its_harness_and_every_declared_source(self) -> None:
        for features, result in (({}, None), ({"task_tests": "required"}, True),
                                 ({"task_tests": "absent"}, False)):
            with self.subTest(result):
                self.assertEqual(self.rows(**features), {
                    path: (condition, True if condition is None else result)
                    for path, condition in declared_loads("implementation")})

    def test_loads_are_the_files_of_the_measurement(self) -> None:
        code, output, _ = self.command("measure", "--root", str(self.directory / "root"),
                                       "--workflow", "implementation", "--format", "json")

        self.assertEqual(code, 0)
        self.assertEqual(set(self.rows()), {"root:" + row["path"] for row in
                                            json.loads(output)["results"][0]["files"]})

    def test_conditions_of_every_way_to_a_source_are_merged(self) -> None:
        full, leaf = "task.flow == full", "leaf.type == leaf"
        self.write(STYLE, with_front_matter(
            READING_FILES[STYLE], loads=load_block((), [(full, "principles/quality.md")])))
        ways = {
            "chain": ([(CONDITION, "rules/style.md")], f"{full} and {CONDITION}"),
            "two ways": ([(CONDITION, "rules/style.md"), (leaf, "principles/quality.md")],
                         f"({leaf}) or ({full} and {CONDITION})"),
            "wider way": ([(CONDITION, "rules/style.md"), (full, "principles/quality.md")], full)}
        for name, (conditional, condition) in ways.items():
            with self.subTest(name):
                self.write("root:workflows/implementation.md", workflow_file((), conditional))

                self.assertEqual(self.rows()[QUALITY], (condition, None))
        for features, result in ((("full", "absent", "composite"), False),
                                 (("full", "required", "composite"), True),
                                 (("quick", "absent", "leaf"), True)):
            with self.subTest(features):
                self.write("root:workflows/implementation.md",
                           workflow_file((), ways["two ways"][0]))

                self.assertEqual(self.rows(**dict(zip(("task_flow", "task_tests", "leaf_type"),
                                                      features)))[QUALITY][1], result)

    def test_merged_conditions_have_a_fixed_order(self) -> None:
        conditions = ["task.flow == full", CONDITION, "leaf.type == leaf",
                      "flag.characterize == yes", "invocation.mode == child", "run.orchestrator == none"]
        self.write("root:workflows/review.md", workflow_file(
            (), [(condition, "principles/quality.md") for condition in conditions]))

        self.assertEqual(self.rows("review")[QUALITY][0],
                         " or ".join(f"({condition})" for condition in sorted(conditions)))

    def test_source_that_is_also_loaded_without_a_condition_has_none(self) -> None:
        self.write("root:workflows/implementation.md", workflow_file(
            ["rules/testing.md"], [(CONDITION, "rules/style.md")]))
        self.write(TESTING, with_front_matter(READING_FILES[TESTING],
                                              loads=load_block(["rules/style.md"])))

        self.assertEqual(self.rows(task_tests="absent")[STYLE], (None, True))

    def test_unusable_declaration_or_name_is_refused(self) -> None:
        reader = self.reader()
        for name, arguments in {
                "workflow": ("absent", "claude", {}), "path": ("../rules/style", "claude", {}),
                "harness": ("review", "other", {}),
                "feature": ("review", "claude", {"task.other": "full"}),
                "value": ("review", "claude", {"task.tests": "requird"})}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                reader.loads(*arguments)
        for name, path, content in (
                ("workflow", "root:workflows/review.md", b"# Review\n"),
                ("rule", TESTING, with_front_matter(b"# Testing\n", loads="loads: none\n")),
                ("condition", "root:workflows/review.md",
                 workflow_file((), [("task.other == full", "rules/style.md")]))):
            with self.subTest(name):
                self.write(path, content)
                with self.assertRaises(ValueError):
                    self.reader().loads("review", "claude", {})
                self.write(path, LIVE_FILES[path])

    def declaring(self, heading: str, condition: str | None = None) -> bytes:
        """Return a workflow file that loads one section of a rule."""
        path = "rules/testing.md"
        text = (workflow_file([path]) if condition is None
                else workflow_file((), [(condition, path)]))
        line = f"path: {path}\n".encode()
        return text.replace(line, line + f"      sections: [{json.dumps(heading)}]\n".encode())

    def test_load_of_a_section_that_exists_once_is_accepted(self) -> None:
        for heading in ("## Evidence", "## Limits → ### Scope"):
            with self.subTest(heading):
                files = {**LIVE_FILES, "root:workflows/review.md": self.declaring(heading)}
                self.write("root:workflows/review.md", files["root:workflows/review.md"])

                self.assertEqual(self.cover(live_input(proven_input(), files))[0], 0)

    def test_load_of_a_missing_or_repeated_section_is_refused_whatever_its_condition(self) -> None:
        path = "root:workflows/review.md"
        for heading, code in (("## Renamed", "section-missing"),
                              ("### Scope", "section-ambiguous")):
            for condition, value in ((None, None), (CONDITION, None), (CONDITION, "required"),
                                     (CONDITION, "absent")):
                with self.subTest(heading, condition=condition, value=value):
                    files = {**LIVE_FILES, path: self.declaring(heading, condition)}
                    self.write(path, files[path])
                    record = live_input(proven_input(
                        features={"task.tests": known(value)} if value else {}), files)

                    outcome = self.cover(record)

                    for text in ("workflows/review.md", "rules/testing.md", heading):
                        self.assert_invalid(outcome, text)
                    self.assertIn(code, self.command("check", "--root",
                                                     str(self.directory / "root"))[1])

    def test_section_that_a_loaded_rule_names_is_checked_too(self) -> None:
        declaration = load_block(["rules/testing.md"]) + '      sections: ["## Renamed"]\n'
        self.write(STYLE, with_front_matter(READING_FILES[STYLE], loads=declaration))

        outcome = self.cover(live_input(complete_input()), "before")

        for text in ("rules/style.md", "rules/testing.md", "## Renamed"):
            self.assert_invalid(outcome, text)

    def test_load_without_its_file_is_a_gap_unless_its_condition_is_false(self) -> None:
        self.file(STYLE).unlink()
        for value in (None, "required", "absent"):
            with self.subTest(value):
                record = live_input(complete_input(
                    features={"task.tests": known(value)} if value else {}))

                outcome = self.cover(record, "before")

                if value == "absent":
                    self.assert_invalid(outcome, "workflows/implementation.md")
                    self.assert_invalid(outcome, "rules/style.md")
                    continue
                self.assertEqual(outcome[0], 1, msg=outcome[2])
                self.assertIn(("implementer", f"load:{STYLE}", ["source_missing"]),
                              [(row["role"], row["obligation_id"], row["reasons"])
                               for row in json.loads(outcome[1])["missing"]])

    def test_missing_link_target_behind_a_false_condition_is_refused(self) -> None:
        self.file(STYLE).unlink()
        self.file(STYLE).symlink_to("absent.md")
        record = live_input(complete_input(features={"task.tests": known("absent")}))

        self.assert_invalid(self.cover(record, "before"), "rules/style.md")

    def test_load_of_a_later_phase_without_its_file_names_the_reason(self) -> None:
        self.write("root:workflows/review.md", workflow_file(["principles/absent.md"]))

        result = self.result(live_input(complete_input()), "before", code=1)

        self.assertEqual([row["reasons"] for row in result["pending"]
                          if row["obligation_id"] == "load:root:principles/absent.md"],
                         [["phase_later", "source_unauthorized"]])

    def test_load_without_its_file_stays_in_the_rows(self) -> None:
        self.file(TESTING).unlink()

        self.assertEqual(self.rows("review")[TESTING], (None, True))


class CoverageCommandTests(LiveCase):
    def test_load_with_an_omitted_feature_is_included_with_an_unknown_condition(self) -> None:
        record = live_input(complete_input())

        result = self.result(record, "before", code=0)

        row = self.row(result, f"load:{STYLE}")
        self.assertEqual((row["condition"], row["condition_result"]), (CONDITION, "unknown"))
        record["receipts"] = [item for item in record["receipts"]
                              if item["source"]["path"] != STYLE or item["role"] != "implementer"]
        result = self.result(record, "before", code=1)
        self.assertEqual([(row["role"], row["obligation_id"]) for row in result["missing"]],
                         [("implementer", f"load:{STYLE}")])

    def test_renamed_owner_heading_is_a_gap_until_it_is_restored(self) -> None:
        record = live_input(proven_input())
        first = self.cover(record)
        self.write(TESTING, LIVE_FILES[TESTING].replace(b"## Evidence", b"## Proof"))

        changed = self.result(record, code=1)
        self.write(TESTING, LIVE_FILES[TESTING])

        self.assertEqual({tuple(row["reasons"])[0] for row in changed["missing"]
                          if row["obligation_id"] == "keep-evidence"}, {"source_missing"})
        self.assertEqual(first[0], 0, msg=first[1] + first[2])
        self.assertEqual(self.cover(record), first)

    def test_obligation_of_the_review_list_alone_is_open_until_it_is_proven(self) -> None:
        verdict = receipt(VERDICT)["receipt_id"]
        proven = live_input(proven_input(author=author(*CHAIN)))
        record = {**proven,
                  "receipts": [item for item in proven["receipts"]
                               if item["receipt_id"] != verdict],
                  "evidence": [item for item in proven["evidence"]
                               if item["obligation_id"] != "give-verdict"]}

        result = self.result(record, code=1)

        self.assertEqual([key(row) for row in result["missing"]], [key(VERDICT)])
        self.assertEqual(result["for_review"], [key(VERDICT)])
        self.assertEqual(self.result(proven, code=0)["missing"], [])
        read = self.result({**proven, "evidence": record["evidence"]}, code=1)
        self.assertEqual([(key(row), row["reasons"]) for row in read["missing"]],
                         [(key(VERDICT), ["evidence_missing"])])

    def test_digest_command_of_the_guide_seals_an_accepted_list(self) -> None:
        extra = obligation("prüfen", condition=CONDITION,
                           depends_on=[reference(TESTING), reference(STYLE)])
        listed = [*WORK[::-1], extra]
        path = self.directory / "obligations.json"
        path.write_text(json.dumps(listed, indent=2), encoding="utf-8")
        block = GuidanceTests.GUIDE.read_text(encoding="utf-8").split("```bash\npython3 -I -c ")
        self.assertEqual(len(block), 2, msg="the guide has no command for the digest")
        code = shlex.split(block[1].split("```", 1)[0])[0]
        digest = subprocess.run([sys.executable, "-I", "-c", code, str(path)], check=True,
                                capture_output=True, text=True).stdout.strip()

        result = self.result(live_input(proven_input(
            features={"task.tests": known("absent")},
            review={**review(*listed), "digest": digest})), code=0)

        self.assertEqual(result["independent_list"], "independent")

    def test_changed_pinned_source_blocks_and_is_not_eligible(self) -> None:
        record = live_input(complete_input())
        self.result(record, "before", code=0)
        self.write(STYLE, LIVE_FILES[STYLE] + b"\nNever shorten a name.\n")

        result = self.result(record, "before", code=1)

        scopes = {row["role"]: row for row in result["scopes"]}
        self.assertEqual([(row["reason"], row["source"]) for row in
                          scopes["implementer"]["differences"]],
                         [("source_changed", reference(STYLE))])
        eligible = {item["path"] for item in scopes["implementer"]["eligible_sources"]}
        self.assertEqual(eligible, {path for path, _ in declared_loads("implementation")} - {STYLE})

    def arm(self, name: str, *, code: int, **changes: Any) -> Json:
        return self.result(live_input(proven_input(record_id=name, **changes)), code=code)

    def comparison(self, arms: Mapping[str, Json], **changes: Any) -> Json:
        return {"schema_version": 1, "kind": "coverage_comparison", "baseline": review(*WORK),
                "arms": dict(arms), "treatment_differences": [],
                "resources": {"control": {}, "candidate": {}}, **changes}

    def test_two_arms_without_the_required_verdict_are_denied(self) -> None:
        arms = {name: self.arm(name, code=1, author=author(*CHAIN),
                               evidence=list(map(evidence, (TESTED, IMPLEMENTED))))
                for name in ("control", "candidate")}

        result = self.result(self.comparison(arms), code=1)

        self.assertEqual(result["equivalence"], "denied")
        for name in arms:
            self.assertEqual(result["arms"][name]["missing"], [key(VERDICT)])

    def test_exit_code_of_a_comparison_follows_its_equivalence(self) -> None:
        record = self.comparison({name: self.arm(name, code=0)
                                  for name in ("control", "candidate")})

        equal = self.result(record, code=0)

        self.assertEqual(equal, coverage.compare_arms(record))
        self.assertEqual(equal["equivalence"], "equal")
        unknown_result = self.result({**record, "baseline": None}, code=1)
        self.assertEqual(unknown_result["equivalence"], "unknown")
        self.assert_invalid(self.cover(record, "before"))

    def records(self) -> dict[str, Json]:
        """Return a plain input and one with changes on both routes and a changed interface."""
        changes = [change(interfaces=["report-format"], publication_required=known(True)),
                   change("change-2", "documentation", promises_behavior=known(True))]
        items = [item for of in changes for item in surface_items(of)]
        items.append(surface_item("publication", changes[0]))
        items.append(surface_item("implementation", changes[1]))
        return {"plain": live_input(proven_input()),
                "changes": live_input(change_input(*items, changes=changes, interfaces=[
                    interface("keep-evidence", f"load:{STYLE}")], files=LIVE_FILES)),
                "open changes": live_input(change_input(
                    *items[1:], changes=changes, interfaces=[interface("no-new-column")],
                    files=LIVE_FILES))}

    def test_printed_record_equals_the_direct_call(self) -> None:
        loads = {name: declared_loads(name)
                 for name in ("planning", "tests", "implementation", "review", "memory")}
        for name, record in self.records().items():
            for phase, check in (("before", coverage.check_before),
                                 ("after", coverage.check_after)):
                with self.subTest(name, phase=phase):
                    expected = check(record, MemoryReader(LIVE_FILES, loads=loads),
                                     engine.evaluate_condition)

                    printed = self.result(record, phase, code=int(name == "open changes"))

                    self.assertEqual(printed, expected)
                    self.assertEqual(printed, check(record, self.reader(),
                                                    engine.evaluate_condition))

    def test_routes_and_interfaces_of_the_printed_record_show_the_changes(self) -> None:
        records = self.records()

        closed = self.result(records["changes"], code=0)
        opened = self.result(records["open changes"], code=1)

        self.assertEqual({row["route"]: row["decision"] for row in closed["routes"]},
                         {"code": "complete", "documentation": "complete"})
        self.assertEqual([(row["interface_id"], row["changes"]) for row in closed["interfaces"]],
                         [("report-format", [{"change_id": "change-1", "route": "code"}])])
        self.assertEqual({row["route"]: row["decision"] for row in opened["routes"]},
                         {"code": "gaps", "documentation": "complete"})

    def test_changed_file_is_read_only_within_the_authorized_paths(self) -> None:
        record = self.records()["changes"]
        for owner in record["scopes"]:
            owner["authorized_paths"].remove(PARSER)

        result = self.result(record, code=1)

        self.assertEqual({row["reason"] for row in result["expected"] if row["surfaces"]
                          and row["surfaces"][0]["route"] == "code"}, {"dependency_missing"})

    def test_equal_calls_print_equal_bytes(self) -> None:
        record = self.records()["changes"]
        permuted = {**record, **{name: record[name][::-1] for name in ("receipts", "scopes")}}

        first = self.cover(record)

        self.assertEqual((first[0], first[1].count("\n")), (0, 1))
        self.assertEqual(self.cover(record), first)
        self.assertEqual(self.cover(permuted), first)

    def changed_during_the_call(self, path: str, change_file: Callable[[], None],
                                record: Json) -> tuple[int, str, str]:
        """Run the command and change one file directly after it was read."""
        read, waiting = engine.evidence_scope, [change_file]

        def reading(*arguments: Any) -> bytes:
            content = read(*arguments)
            if content == LIVE_FILES[path] and waiting:
                waiting.pop()()
            return content

        with mock.patch.object(engine, "evidence_scope", reading):
            outcome = self.cover(record)
        self.assertEqual(waiting, [])
        return outcome

    def test_file_that_changes_during_the_call_is_a_named_gap(self) -> None:
        note = obligation(path=PAGE, heading="# Page")
        listed = [note if key(item) == key(note) else item for item in WORK]
        proven = proven_input(author=author(*listed), review=review(*listed))
        for item in proven["scopes"]:
            item["authorized_paths"].append(PAGE)
        ids = {receipt(IMPLEMENTED)["receipt_id"], evidence(IMPLEMENTED)["evidence_id"]}
        for item in (*proven["receipts"], *proven["evidence"]):
            if {item.get("receipt_id"), item.get("evidence_id")} & ids:
                source = item["inputs"][0] if "inputs" in item else item["source"]
                source.update(reference(PAGE, "# Page"))
        record = live_input(proven)
        self.assertEqual(self.cover(record)[0], 0)
        changes = {"other bytes": lambda: self.write(PAGE, b"# Page\n\nOther text.\n"),
                   "removed": lambda: self.file(PAGE).unlink()}
        for name, change_file in changes.items():
            with self.subTest(name):
                self.write(PAGE, LIVE_FILES[PAGE])

                code, output, errors = self.changed_during_the_call(PAGE, change_file, record)

                self.assertEqual(code, 1, msg=errors)
                self.assertEqual([(row["obligation_id"], row["reasons"][0])
                                  for row in json.loads(output)["missing"]],
                                 [("keep-evidence", "source_unavailable")])

    def test_instructions_that_change_during_the_call_never_give_complete(self) -> None:
        record = live_input(proven_input())
        for path in (TESTING, CONTRACTS):
            with self.subTest(path):
                code, output, errors = self.changed_during_the_call(
                    TESTING, functools.partial(self.write, path, LIVE_FILES[path] + b"\nNew.\n"),
                    record)
                self.write(path, LIVE_FILES[path])

                self.assertEqual((code, "source_unavailable" in output),
                                 (1, True) if path == TESTING else (3, False), msg=errors)


class SpelledCommandTests(LiveCase):
    def test_changed_dependency_of_a_repaired_owner_makes_every_surface_stale(self) -> None:
        finding = change(after_finding="finding-1", reuse_sites=known(["site-a"]))
        names = [name for name in SURFACES["repair"] if name != "reuse_sites"]
        surfaces = [*surface_items(finding), *surface_items(finding, *names),
                    surface_item("reuse_sites", finding, "site-a")]
        files = {**LIVE_FILES, **{path: SPELLED_FILES[path] for path in (RULE, TABLE)}}
        edited = {**files, TABLE: EDITED_TABLE[TABLE]}
        for owned, named in ((KEEP[0], KEEP[1]), (KEEP[1], KEEP[0]), (DETAIL[0], KEEP[0])):
            with self.subTest(owner=owned, dependency=named):
                items = [obligation("fix", path=RULE, heading=owned,
                                    depends_on=[reference(TABLE)]),
                         *({**item, "depends_on": [reference(RULE, named)]} for item in surfaces)]
                for path in (RULE, TABLE):
                    self.write(path, files[path])
                record = live_input(change_input(*items, changes=[finding], files=files,
                                                 scopes=spelled_scopes()), files)
                rows = json.loads(self.cover(record)[1])["expected"]
                old, new = (recorded(record, rows, version) for version in (files, edited))
                self.assert_complete(self.result(old, code=0))
                self.write(TABLE, edited[TABLE])

                result = self.result(renewed(old, new), code=1)

                self.assertEqual({row["obligation_id"]: row["reasons"] for row in result["stale"]},
                                 {item["obligation_id"]: ["dependency_stale", "input_changed"]
                                  for item in surfaces})
                self.assertEqual(result["missing"], [])
                self.assert_complete(self.result(new, code=0))


class ListedLoadTests(LiveCase):
    """A list may repeat each load with the condition text that the command prints."""

    FULL, LEAF = "task.flow == full", "leaf.type == leaf"
    CHAIN_TEXT = f"{FULL} and {CONDITION}"
    NAMES, TWICE = "root:principles/names.md", "root:principles/twice.md"
    # Every load with a condition that differs from the live files, written down independently.
    CONDITIONS = {
        ("implementation", STYLE): CONDITION,
        ("implementation", QUALITY): f"({LEAF}) or ({CHAIN_TEXT})",
        ("implementation", NAMES): CHAIN_TEXT,
        ("implementation", TWICE): f"({CHAIN_TEXT}) or ({CHAIN_TEXT})",
        ("review", QUALITY): f"({LEAF}) or ({FULL}) or ({CONDITION})",
        ("tests", QUALITY): FULL}
    FEATURES = {
        "true": {"leaf.type": "composite", "task.flow": "full", "task.tests": "required"},
        "false": {"leaf.type": "composite", "task.flow": "quick", "task.tests": "absent"},
        "unknown": {"leaf.type": "composite", "task.flow": "full"}}

    def setUp(self) -> None:
        super().setUp()
        quality, names, twice = (path.split(":")[1] for path in (QUALITY, self.NAMES, self.TWICE))
        chained = load_block((), [(self.FULL, path) for path in (quality, names, twice)])
        self.files = {
            **LIVE_FILES, self.NAMES: b"# Names\n", self.TWICE: b"# Twice\n",
            STYLE: with_front_matter(READING_FILES[STYLE], loads=chained),
            "root:workflows/implementation.md": workflow_file(["rules/testing.md"], [
                (CONDITION, "rules/style.md"), (self.LEAF, quality), (self.CHAIN_TEXT, twice)]),
            "root:workflows/tests.md": workflow_file(["rules/testing.md"], [(self.FULL, quality)]),
            "root:workflows/review.md": workflow_file(["rules/testing.md"], [
                (condition, quality) for condition in (self.FULL, CONDITION, self.LEAF)])}
        for path, content in self.files.items():
            self.write(path, content)

    def record(self, features: Mapping[str, str], **changes: Any) -> Json:
        more: dict[str, list[str]] = {}
        for workflow, path in self.CONDITIONS:
            more.setdefault(workflow, []).append(path)
        return live_input(proven_input(features={name: known(value) for name, value
                                                 in features.items()}, **changes),
                          self.files, more)

    def derived(self, result: Json) -> list[Json]:
        """Return an obligation for each derived row of a printed record."""
        return [{**{name: row[name] for name in (*key(row), "source", "condition", "proof")},
                 "interfaces": [], "depends_on": [], "surfaces": []}
                for name in ("expected", "excluded") for row in result[name]
                if "derived" in row["origins"]]

    def listing(self, record: Json, items: Iterable[Json], names: Iterable[str]) -> Json:
        """Return a record in which the named lists hold more obligations."""
        build = {"author": author, "review": review}
        return {**record, **{name: build[name](*record[name]["obligations"], *items)
                             for name in names}}

    def conditions(self, result: Json) -> dict[tuple[str, ...], tuple[Any, ...]]:
        return {(name, *key(row).values()): (row["condition"], row["condition_result"])
                for name in ("expected", "excluded") for row in result[name]}

    def test_listed_load_with_several_ways_has_the_result_of_the_derived_load(self) -> None:
        for state, features in self.FEATURES.items():
            for phase in ("before", "after"):
                record = self.record(features)
                plain = self.result(record, phase, code=0)
                merged = [item for item in self.derived(plain)
                          if (item["phase"], item["source"]["path"]) == ("implementation", QUALITY)]
                self.assertEqual([item["condition"] for item in merged],
                                 [self.CONDITIONS["implementation", QUALITY]])
                for names in (["author"], ["review"], ["author", "review"]):
                    with self.subTest(state, phase=phase, names=names):
                        result = self.result(self.listing(record, merged, names), phase, code=0)

                        rows = [row for name in ("expected", "excluded") for row in result[name]
                                if key(row) == key(merged[0])]
                        self.assertEqual([(row["condition_result"], row["origins"])
                                          for row in rows], [(state, sorted(["derived", *names]))])
                        self.assertEqual(self.conditions(result), self.conditions(plain))

    def test_one_true_way_is_enough_although_another_is_unknown(self) -> None:
        record = self.record({"leaf.type": "leaf"})
        loads = self.derived(self.result(record, "before", code=0))

        result = self.result(self.listing(record, loads, ["author"]), "before", code=0)

        self.assertEqual(self.conditions(result)[
            "expected", "implementer", "implementation", f"load:{QUALITY}"][1], "true")

    def test_listed_load_is_accepted_again_after_a_file_changed(self) -> None:
        record = self.record({})
        loads = self.derived(self.result(record, "before", code=0))
        changes = mock.patch.object(engine.LiveReader, "withdraw_changed",
                                    side_effect=[True, False])

        with changes as withdraw:
            result = self.result(self.listing(record, loads, ["review"]), "before", code=0)

        self.assertEqual((result["decision"], withdraw.call_count), ("complete", 2))

    def test_all_derived_loads_can_be_listed_with_their_printed_text(self) -> None:
        for state, features in {**self.FEATURES, "nothing": {}}.items():
            for phase in ("before", "after"):
                with self.subTest(state, phase=phase):
                    record = self.record(features)
                    plain = self.result(record, phase, code=0)
                    loads = self.derived(plain)
                    self.assertEqual({(item["phase"], item["source"]["path"]): item["condition"]
                                      for item in loads if item["condition"] is not None},
                                     self.CONDITIONS)

                    result = self.result(self.listing(record, loads, ["author", "review"]),
                                         phase, code=0)

                    self.assertEqual(self.conditions(result), self.conditions(plain))

    def test_sealed_baseline_with_every_derived_load_compares_two_arms(self) -> None:
        record = self.record(self.FEATURES["unknown"])
        loads = self.derived(self.result(record, code=0))
        listed = self.listing(record, loads, ["review"])
        arms = {name: self.result({**listed, "record_id": name}, code=0)
                for name in ("control", "candidate")}

        result = self.result({
            "schema_version": 1, "kind": "coverage_comparison", "baseline": listed["review"],
            "arms": arms, "treatment_differences": [],
            "resources": {"control": {}, "candidate": {}}}, code=0)

        self.assertEqual((result["equivalence"], result["reasons"]), ("equal", []))

    def conditional(self, condition: str, name: str, **changes: Any) -> Json:
        """Return an input in which one list holds an obligation with this condition."""
        item = obligation("extra-reading", proof="reading", condition=condition)
        return self.listing(self.record({}, **changes), [item], [name])

    def test_condition_that_is_not_the_text_of_a_load_is_refused(self) -> None:
        one, two, three = sorted([self.FULL, self.LEAF, CONDITION])
        texts = (f"({one})", f"({two}) or ({one})", f"{one} or {two}", f"({one}) or {two}",
                 f"{one} or ({two})", f"({one}) or ({two}", f"({one})  or ({two})",
                 f" ({one}) or ({two})", f"({one}) or ({two}) ", f"({one}) and ({two})",
                 f"(({one}) or ({two})) or ({three})", f"({one}) or ({two}) and {three}",
                 "() or ()", ") or (", "(", ")", "()", f"({one}) or ()", f"({one} ) or ({two})")
        for text in texts:
            for name in ("author", "review"):
                with self.subTest(text, name=name):
                    self.assert_invalid(self.cover(self.conditional(text, name), "before"), text)

    def test_condition_with_an_unregistered_feature_or_value_is_refused(self) -> None:
        for text, cause in (
                ("leaf.atomic-tests == gren", "leaf.atomic-tests=gren"),
                ("leaf.atomic-tests != gren", "leaf.atomic-tests=gren"),
                ("leaf.other == green", "leaf.other=green"),
                (f"{CONDITION} and leaf.type == leav", "leaf.type=leav"),
                (f"(task.tests == requird) or ({CONDITION})", "task.tests=requird"),
                (f"({CONDITION}) or (task.tests == unset)", "task.tests=unset")):
            for name in ("author", "review"):
                for phase in ("before", "after"):
                    for features in ({}, {"leaf.atomic-tests": known("red"),
                                          "task.tests": known("absent")}):
                        with self.subTest(text, name=name, phase=phase, features=features):
                            record = {**self.conditional(text, name), "features": features}

                            self.assert_invalid(self.cover(record, phase), cause)

    def test_registered_comparison_without_an_observation_stays_unknown(self) -> None:
        for text in ("leaf.atomic-tests == green", "leaf.atomic-tests != green",
                     f"({CONDITION}) or ({CONDITION} and leaf.atomic-tests == green)"):
            for features in ({}, {"leaf.atomic-tests": unknown(), "task.tests": unknown()}):
                with self.subTest(text, features=features):
                    record = {**self.conditional(text, "author"), "features": features}

                    code, output, errors = self.cover(record, "before")

                    self.assertIn(code, (0, 1), msg=errors)
                    self.assertEqual(self.conditions(json.loads(output))[
                        "expected", "implementer", "implementation", "extra-reading"],
                        (text, "unknown"))

    def test_load_declaration_accepts_only_joined_comparisons(self) -> None:
        text = self.CONDITIONS["implementation", QUALITY]
        with self.assertRaises(ValueError):
            engine.evaluate_condition(text, {})
        path = "root:workflows/implementation.md"
        self.write(path, workflow_file((), [(text, "rules/style.md")]))

        self.assert_invalid(self.cover(self.record({}), "before"), "condition-invalid")


class SecondNameTests(LiveCase):
    """One file has one name in an input, because the checks compare names."""

    def record(self, path: str = PARSER, *, contract: str = CONTRACTS) -> Json:
        """Build a check before the work on a change that names no interface."""
        parties = [{**party, "contract": {**party["contract"], "path": contract}}
                   for party in interface()["parties"]]
        return {**live_input(change_input(changes=[change(path=path)],
                                          interfaces=[interface(parties=parties)])),
                "action": acting()}

    def link(self, name: str, target: str) -> str:
        self.file(name).symlink_to(self.file(target))
        return name

    def test_input_with_one_name_for_each_file_is_accepted(self) -> None:
        self.result(self.record(), "before", code=0)

        for path in (CONTRACTS, "root:rules"):
            with self.subTest(path):
                named = self.result(self.record(path), "before", code=1)

                self.assertEqual([row["reason"] for row in named["gaps"]], ["interface_unnamed"])

    def test_second_name_for_a_contract_file_or_its_directory_is_refused(self) -> None:
        shutil.rmtree(self.directory / "work")
        (self.directory / "work").symlink_to("root")
        for path in ("work:rules/contracts.md", "work:rules"):
            with self.subTest(path):
                self.assert_invalid(self.cover(self.record(path), "before"), path)

    def test_bases_inside_each_other_are_compared_as_files(self) -> None:
        inner = self.directory / "root/rules"
        for path, contract in (("work:contracts.md", CONTRACTS),
                               ("root:rules", "work:contracts.md")):
            with self.subTest(path):
                record = self.record(path, contract=contract)
                source = self.directory / "input.json"
                source.write_text(json.dumps(record))

                self.assert_invalid(self.command(
                    "coverage", "--input", str(source), "--phase", "before", "--root",
                    str(self.directory / "root"), "--work", str(inner),
                    "--task", str(self.directory / "task")), "contracts.md")

    def test_link_to_a_file_under_another_name_is_refused(self) -> None:
        changed = self.link("work:contract.md", "root:rules/contracts.md")
        self.assert_invalid(self.cover(self.record(changed), "before"), changed)

        inside = self.link("root:rules/copy.md", CONTRACTS)
        self.assert_invalid(self.cover(self.record(inside), "before"), inside)

        os.link(self.file(CONTRACTS), self.file("work:hard.md"))
        self.assert_invalid(self.cover(self.record("work:hard.md"), "before"), "work:hard.md")

    def test_second_name_for_a_deleted_file_is_refused(self) -> None:
        shutil.rmtree(self.directory / "work")
        (self.directory / "work").symlink_to("root")
        self.file(CONTRACTS).unlink()

        self.assert_invalid(self.cover(self.record("work:rules/contracts.md"), "before"), CONTRACTS)

    def test_second_name_in_any_part_of_the_input_is_refused(self) -> None:
        shutil.rmtree(self.directory / "work")
        (self.directory / "work").symlink_to("root")
        alias = "work:rules/testing.md"
        record = live_input(proven_input())
        self.assertEqual(self.cover(record)[0], 0)
        named = {**reference(alias), "digest": "0" * 64}
        for name, part in {
                "revocation": record["scopes"][0]["effective"]["revoked"],
                "evidence": record["evidence"][0]["inputs"],
                "pin": record["scopes"][0]["pin"]["sources"],
                "dependency": record["author"]["obligations"][0]["depends_on"]}.items():
            with self.subTest(name):
                part.append(named if name in ("evidence", "pin") else reference(alias))

                self.assert_invalid(self.cover(record), TESTING)
                part.pop()
        self.assert_invalid(self.cover(self.record("work:workflows/memory.md"), "before"),
                            "memory.md")


    FIELDS = {
        "action.authority.path", "scopes.authorized_paths", "scopes.pin.sources.path",
        "scopes.effective.revoked.path", "interfaces.parties.contract.path", "changes.path",
        "receipts.source.path", "transfers.path", "evidence.inputs.path", "evidence.authority.path",
        "waivers.authority.path", "author.obligations.source.path",
        "author.obligations.depends_on.path", "review.obligations.source.path",
        "review.obligations.depends_on.path"}

    def full_record(self) -> Json:
        """Build an input with an entry in every field that names a path."""
        item = obligation(depends_on=[reference(STYLE)])
        listed = [item if key(entry) == key(item) else entry for entry in WORK]
        authority = {**reference(GRANT), "digest": "0" * 64}
        record = change_input(changes=[change(interfaces=["report-format"])],
                              interfaces=[interface()], author=author(*listed),
                              review=review(*listed), waivers=[waiver("keep-names")],
                              transfers=[transfer()], transfer_observation=known(True))
        record["action"]["authority"] = authority
        record["evidence"][0]["authority"] = authority
        record["scopes"][0]["effective"]["revoked"] = [reference(GRANT)]
        return live_input(record)

    def places(self, value: Any, keys: tuple[Any, ...] = ()) -> Iterable[tuple[Any, ...]]:
        """Return where a record names a path, found by the form of the text."""
        if isinstance(value, str):
            if value.split(":")[0] in ("root", "work", "task") and ":" in value:
                yield keys
        elif isinstance(value, (dict, list)):
            for name, item in value.items() if isinstance(value, dict) else enumerate(value):
                yield from self.places(item, (*keys, name))

    def test_second_name_is_refused_in_every_field_that_names_a_path(self) -> None:
        alias = self.link("work:second.md", CONTRACTS)
        record = self.full_record()
        self.assertIn(self.cover(record)[0], (0, 1))
        fields = {".".join(name for name in keys if isinstance(name, str)): keys
                  for keys in self.places(record)}
        self.assertEqual(set(fields), self.FIELDS)
        for name, keys in fields.items():
            with self.subTest(name):
                second = copy.deepcopy(record)
                changed(*keys, value=alias)(second)

                self.assert_invalid(self.cover(second), alias)

    def test_names_that_a_caller_chooses_are_no_paths(self) -> None:
        record = live_input(proven_input())
        names = {part for field in self.FIELDS for part in field.split(".")}
        for name in sorted(names | {"root:rules/testing.md"}):
            with self.subTest(name):
                self.assertEqual(self.cover({**record, "features": {name: unknown()}})[0], 0)
                self.assert_invalid(self.cover({**record, "features": {name: known("full")}}),
                                    f"Unknown feature or value: {name}=full")
                self.assert_invalid(self.cover({**record, "measurements": {name: known(1)}}),
                                    "measurements")

    def test_text_that_looks_like_a_second_name_is_accepted(self) -> None:
        self.link("work:second.md", TESTING)

        self.assertEqual(self.cover(live_input(proven_input(record_id="work:second.md")))[0], 0)

    def test_second_name_for_a_file_that_only_a_load_names_is_refused(self) -> None:
        alias = self.link("work:second.md", "root:workflows/memory.md")
        record = self.record(alias)
        name = "root:workflows/memory.md"
        for owner in record["scopes"]:
            if name in owner["authorized_paths"]:
                owner["authorized_paths"].remove(name)
            owner["pin"]["sources"] = [item for item in owner["pin"]["sources"]
                                       if item["path"] != name]
        record["receipts"] = [item for item in record["receipts"] if item["source"]["path"] != name]
        self.assertNotIn(name, json.dumps(record))

        self.assert_invalid(self.cover(record, "before"), name)

    def test_second_name_that_appears_during_the_call_never_gives_complete(self) -> None:
        contract, second = "work:contract.md", "work:other.md"
        files = {**LIVE_FILES, contract: READING_FILES[CONTRACTS], second: b"# Other\n"}
        for path in (contract, second):
            self.write(path, files[path])
        record = repinned(self.record(second, contract=contract), files)
        self.assertEqual(self.cover(record, "before")[0], 0)
        read = engine.evidence_scope

        def reading(*arguments: Any) -> bytes:
            content = read(*arguments)
            if not self.file(second).is_symlink():
                self.file(second).unlink()
                self.link(second, contract)
            return content

        with mock.patch.object(engine, "evidence_scope", reading):
            self.assert_invalid(self.cover(record, "before"), second)


class CoverageInputFileTests(LiveCase):
    LIMIT = 16 * 1024 * 1024

    def valid(self) -> bytes:
        return json.dumps(live_input(complete_input())).encode()

    def test_malformed_input_is_refused_without_output(self) -> None:
        valid = self.valid()
        self.assertEqual(self.cover(valid, "before")[0], 0)
        doubled = valid.replace(b'"revision": 1,', b'"revision": 1, "revision": 1,', 1)
        self.assertNotEqual(doubled, valid)
        measured = b'"measurements": {'
        self.assertIn(measured, valid)
        for name, content in {
                "empty": b"", "no object": b"[]", "cut off": valid[:-1],
                "no UTF-8": b"\xff" + valid,
                "duplicate key": doubled,
                "not a number": valid.replace(measured, measured + b'"token_count": NaN'),
                "infinite": valid.replace(measured, measured + b'"token_count": 1e999'),
                "deep list": b"[" * 200000,
                "deep record": valid.replace(measured, measured + b'"reason": ' + b"[" * 100000
                                             + b"]" * 100000),
                "other version": valid.replace(b'"schema_version": 1', b'"schema_version": 2'),
                "other kind": valid.replace(b'"coverage_input"', b'"coverage"')}.items():
            with self.subTest(name):
                self.assert_invalid(self.cover(content, "before"))

    def test_input_at_the_size_limit_is_read_and_a_larger_one_is_refused(self) -> None:
        full = self.valid().ljust(self.LIMIT)

        self.assertEqual(self.cover(full, "before")[0], 0)
        self.assert_invalid(self.cover(full + b" ", "before"), "larger")

    def test_input_that_is_no_regular_file_is_refused(self) -> None:
        os.mkfifo(self.directory / "pipe")
        for path in (self.directory / "pipe", self.directory, Path("/dev/zero"),
                     self.directory / "absent.json"):
            with self.subTest(path.name):
                self.assert_invalid(self.command(
                    "coverage", "--input", str(path), "--phase", "before",
                    "--root", str(self.directory / "root")))

    def test_input_and_phase_are_required(self) -> None:
        self.assertEqual(self.cover(self.valid(), "before")[0], 0)
        source = str(self.directory / "input.json")
        for arguments in (("--input", source), ("--phase", "after"),
                          ("--input", source, "--phase", "later")):
            with self.subTest(arguments):
                self.assertEqual(self.command("coverage", *arguments)[:2], (2, ""))

    def test_path_without_its_base_is_refused(self) -> None:
        record = live_input(change_input(changes=[change()]))
        self.assertEqual(self.cover(record, "before")[0], 1)

        self.assert_invalid(self.cover(record, "before", omit=["work"]), "--work")
        self.assert_invalid(self.cover(record, "before", omit=["task"]), "--task")
        shutil.rmtree(self.directory / "work")
        self.assert_invalid(self.cover(record, "before"), "work")

    def test_unusable_instruction_root_is_refused(self) -> None:
        record = live_input(complete_input())
        self.assertEqual(self.cover(record, "before")[0], 0)
        self.write("root:workflows/planning.md", b"# Planning\n")

        self.assert_invalid(self.cover(record, "before"), "workflows/planning.md")
        self.assert_invalid(self.cover({**record, "features": {"task.tests": known("requird")}},
                                       "before"), "requird")
        shutil.rmtree(self.directory / "root/workflows")
        self.assert_invalid(self.cover(record, "before"))

    def test_malformed_condition_of_an_obligation_is_refused(self) -> None:
        listed = author(*CHAIN[:-1], obligation(condition="tests are required"))

        self.assert_invalid(self.cover(live_input(complete_input(author=listed)), "before"))


class CopiedMeterTests(LiveCase):
    """The meter beside another transform, or beside none."""

    def setUp(self) -> None:
        super().setUp()
        modules = mock.patch.dict(sys.modules)
        modules.start()
        self.addCleanup(modules.stop)

    def copied(self, transform: bytes | None) -> Any:
        scripts = self.directory / "scripts"
        scripts.mkdir()
        shutil.copy(ENGINE, scripts)
        if transform is not None:
            (scripts / MODULE.name).write_bytes(transform)
        return load_module(scripts / ENGINE.name)

    def assert_unavailable(self, meter: Any, record: Json) -> None:
        code, output, errors = self.cover(record, meter=meter)
        self.assertEqual((code, output), (3, ""), msg=errors)
        self.assertNotEqual(errors, "")

    def test_result_that_the_module_refuses_is_never_printed(self) -> None:
        refusing = MODULE.read_bytes() + (b"\n\ndef validate_coverage(record):\n"
                                          b"    raise ValueError('refused')\n")

        self.assert_unavailable(self.copied(refusing), live_input(proven_input()))

    def test_meter_without_a_usable_transform_makes_no_decision(self) -> None:
        for name, transform in (("absent", None), ("broken", b"def ("),
                                ("incomplete", b"def validate_input(record):\n    pass\n")):
            with self.subTest(name):
                self.assert_unavailable(self.copied(transform), live_input(proven_input()))
                shutil.rmtree(self.directory / "scripts")

    def test_transform_that_fails_while_it_loads_makes_no_decision(self) -> None:
        for error in ("ValueError", "RecursionError", "KeyError", "OSError"):
            with self.subTest(error):
                shutil.rmtree(self.directory / "scripts", ignore_errors=True)

                self.assert_unavailable(self.copied(f"raise {error}('x')\n".encode()),
                                        live_input(proven_input()))

    def test_launcher_decides_without_writing_a_file(self) -> None:
        self.copied(MODULE.read_bytes())
        shutil.copy(ENGINE.with_suffix(".sh"), self.directory / "scripts")
        (self.directory / "input.json").write_text(json.dumps(live_input(proven_input())))
        before = self.snapshot()

        done = subprocess.run(
            ["bash", "scripts/measure-context.sh", "coverage", "--phase", "after", "--input",
             "input.json", "--root", "root", "--work", "work", "--task", "task"],
            cwd=self.directory, capture_output=True, text=True, timeout=60, check=False)

        self.assertEqual((done.returncode, json.loads(done.stdout or "{}").get("decision")),
                         (0, "complete"), msg=done.stderr)
        self.assertEqual(self.snapshot(), before)


class PinnedOperationTests(unittest.TestCase):
    """The operations that existed before keep their standard output and exit codes."""

    MAP_ROW = {"id": "OBL-001", "kind": "prohibition", "statement": "Keep the evidence of a run.",
               "source": {"path": "rules/testing.md", "section": "## Evidence"},
               "disposition": "rewritten",
               "destination": {"path": "rules/testing.md", "section": "## Evidence"},
               "consumers": ["review"], "load_condition": "mandatory", "verification": "review",
               "reason": None, "narrowing": None}
    # Exit code and SHA-256 of the output, in which the digests that depend on the meter are named.
    EXPECTED: dict[str, tuple[int, str]] = {
        "check": (1, "32e5f55911f6cad77f0fa0011fce9737980dbd9c3e481e1f7bbb84e145236c5f"),
        "check json": (1, "a4aea4ece769b54fb2f8e0e2e8b04adf0b9409eac0e1931b9dd6214903effa15"),
        "measure": (0, "0751987958ccf8d128825acdf75a942591e4ac5c8e9f4506b59891c1b260923a"),
        "measure json": (0, "964ff74420e697bab2a1b7801d107ff3262b8b802b5fe8c7ddd5109ec785f4fc"),
        "measure unknown value": (2, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        "compare": (1, "7db033899e50bc7ca9b4e77458675efcb34f32aa4430e637499d4055ba3d7ff8"),
        "compare json": (1, "f8feb0e7ea0c43b0c952e36d5e28e7bec20d73d8133b947651c9f577578d265a"),
        "obligations": (0, "2acf9b62db2a499591b4c977afb0f070ee502c61588d2ddf58e121299b39cbfe"),
        "obligations open": (1, "1ffc8358ee1350d59b21dc30c5d5ca765fe1169815f3d5b5ba73c0a5fd9c4476"),
        "evidence make": (0, "460121d469e758105a601569f669d615a714e9b2eb4c96543ca0b998cc8e16a3"),
        "evidence make section": (0, "2758039de668e39221452745c3807416c7aa495cd8cfcd1d3c54ee09481eadac"),
        "evidence make root": (2, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        "evidence verify": (0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        "evidence verify changed": (1, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    }

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        for root in ("before", "after"):
            for path, content in LIVE_FILES.items():
                base, relative = path.split(":", 1)
                if base == "root" and root == "after" and relative == "rules/testing.md":
                    content = content.replace(b"Keep every", b"Always keep every")
                target = self.directory / (root if base == "root" else base) / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
        for name, rows in (("map", [self.MAP_ROW]), ("empty", [])):
            (self.directory / f"{name}.json").write_text(json.dumps(
                {"schema_version": 1, "baseline_revision": "b" * 40, "rows": rows}))

    def operations(self) -> dict[str, list[str]]:
        roots = {name: str(self.directory / name) for name in ("before", "after", "work", "task")}
        page = sha256(LIVE_FILES[PAGE])
        measure = ["measure", "--root", roots["after"], "--workflow", "implementation"]
        bases = ["--work", roots["work"], "--task", roots["task"]]
        obligations = ["obligations", "--root", roots["after"], "--baseline", roots["before"],
                       "--map"]
        compare = ["compare", "--before", str(self.directory / "before.json"),
                   "--after", str(self.directory / "after.json")]
        return {
            "check": ["check", "--root", roots["after"]],
            "check json": ["check", "--root", roots["after"], "--format", "json"],
            "measure": measure,
            "measure json": [*measure, "--format", "json", "--feature", "task.tests=absent"],
            "measure unknown value": [*measure, "--feature", "task.tests=other"],
            "compare": compare, "compare json": [*compare, "--format", "json"],
            "obligations": [*obligations, str(self.directory / "map.json")],
            "obligations open": [*obligations, str(self.directory / "empty.json"),
                                 "--format", "json"],
            "evidence make": ["evidence", "make", "--path", "task:grant.md", *bases],
            "evidence make section": ["evidence", "make", "--path", PAGE, "--section", "# Page",
                                      *bases],
            "evidence make root": ["evidence", "make", "--path", TESTING, *bases],
            "evidence verify": ["evidence", "verify",
                                f"EVIDENCE {PAGE} | file | sha256:{page} | format:text@1", *bases],
            "evidence verify changed": [
                "evidence", "verify",
                f"EVIDENCE {PAGE} | file | sha256:{'0' * 64} | format:text@1", *bases]}

    def named(self, output: str, meter: Path) -> str:
        """Name the digests that depend on the meter after computing them here."""
        raw = sha256(meter.read_bytes())
        for root in ("before", "after"):
            base = self.directory / root
            files = {path.relative_to(base).as_posix(): sha256(path.read_bytes())
                     for path in base.rglob("*.md")}
            files[str(meter)] = raw
            digest = sha256("".join(f"{path}\t{files[path]}\n" for path in sorted(files)).encode())
            output = output.replace(digest, f"<inputs {root}>")
        return output.replace(raw, "<meter>")

    def assert_pinned(self, meter: Any) -> None:
        for name in ("before", "after"):
            (self.directory / f"{name}.json").write_text(LiveCase.command(
                self, "measure", "--root", str(self.directory / name), "--workflow",
                "implementation", "--format", "json", meter=meter)[1])
        for name, arguments in self.operations().items():
            with self.subTest(name):
                code, output, _ = LiveCase.command(self, *arguments, meter=meter)
                output = self.named(output, Path(meter.__file__))

                self.assertEqual((code, sha256(output.encode())), self.EXPECTED[name], msg=output)

    def test_operations_keep_their_output_and_exit_codes(self) -> None:
        self.assert_pinned(engine)

    def test_operations_of_a_meter_without_the_transform_keep_them_too(self) -> None:
        copied = self.directory / "scripts" / ENGINE.name
        copied.parent.mkdir()
        shutil.copy(ENGINE, copied)
        with mock.patch.dict(sys.modules):
            self.assert_pinned(load_module(copied))


class GuidanceTests(CoverageCase):
    GUIDE = ROOT / "docs/OBLIGATION-COVERAGE.md"

    def test_example_of_the_guide_is_a_valid_input(self) -> None:
        self.assertTrue(self.GUIDE.is_file(), msg="the guide does not exist")
        blocks = self.GUIDE.read_text(encoding="utf-8").split("```json\n")[1:]

        records = [json.loads(block.split("```", 1)[0]) for block in blocks]

        self.assertEqual([record["kind"] for record in records], ["coverage_input"])
        coverage.validate_input(records[0])

    def test_guide_is_linked_from_the_manuals(self) -> None:
        for path, target in (("docs/README.md", "(OBLIGATION-COVERAGE.md)"),
                             ("docs/USAGE.md", "(OBLIGATION-COVERAGE.md)"),
                             ("scripts/README.md", "(../docs/OBLIGATION-COVERAGE.md)")):
            with self.subTest(path):
                self.assertIn(target, (ROOT / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
