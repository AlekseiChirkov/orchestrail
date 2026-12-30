#!/usr/bin/env python3
"""Offline checks for the coverage of role and phase obligations."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType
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
        matches = engine.resolve_sections(raw.decode(), heading)
        if len(matches) != 1:
            return self.answer("repeated" if matches else "missing")
        found = matches[0]
        start = len(engine.region_bytes(raw, (1, found.start - 1)))
        return self.answer("found", engine.region_bytes(raw, (found.start, found.end)), start)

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
READING_FILES = {**FILES, GRANT: b"# Grant\n\nOne bounded study is approved.\n"}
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


if __name__ == "__main__":
    unittest.main()
