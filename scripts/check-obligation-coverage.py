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


if __name__ == "__main__":
    unittest.main()
