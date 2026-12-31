#!/usr/bin/env python3
"""Offline checks for the depth of a review and the routing of repeated notices.

All names, digests and amounts are synthetic. They describe no task, model or price.
"""
from __future__ import annotations

from collections import Counter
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
MODULE = ROOT / "scripts/retro_triage.py"
Json = dict[str, Any]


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


triage: Any = load_module(MODULE)

YES, NO, UNKNOWN = "yes", "no", "unknown"
ANSWERS = (YES, NO, UNKNOWN)
CLOSURES = ("verified", "unverified", "unknown")
DELIVERIES = ("not_managed", "provisional", "complete", "abandoned", "unknown")
PARENTS = ("none", "open", "closed", "unknown")
POSITIONS = ("in_range", "within_noise", "beyond", "unknown")
FACTS = {"closure": CLOSURES, "critical": ANSWERS, "broad": ANSWERS, "position": POSITIONS,
         "mechanism": ANSWERS, "evidence": ("complete", "incomplete", "unknown"),
         "uncertainty": ANSWERS}
ACTIONS = {1: "verify_with_critic", 2: "find_baseline_and_rivals", 3: "isolated_trial",
           4: "generality_test", 5: "escalate"}
GAPS = ("baseline_missing", "mechanism_missing", "evidence_incomplete", "critical_unknown",
        "broad_unknown", "competing_explanation", "inside_noise")
EVENT_FIELDS = {"schema_version", "kind", "project_id", "subject", "input_revision", "status",
                "depth", "reason", "action", "gaps", "trial", "positive_allowed", "provisional",
                "findings", "ordinary"}
FINDING_FIELDS = {"finding_id", "facts", "row", "depth", "reason", "action", "gaps", "trial",
                  "positive_allowed", "provisional"}
ROUTE_FIELDS = {"route", "project_id", "root_assignment", "finding_id", "evidence_revision",
                "evidence_digest", "duty", "count", "notice_ids", "references"}
MARKER = "marker"


def nested(depth: int = 5000) -> list[Any]:
    """Build a list that a recursive comparison, copy or encoding cannot read."""
    result: list[Any] = []
    for _ in range(depth):
        result = [result]
    return result


JUNK = ([[MARKER]], 7.5, 7, None, True, {MARKER: {MARKER: []}}, f"{MARKER}\ud800", nested(),
        {MARKER: nested()})


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def digest(value: Any) -> str:
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_recorded") -> Json:
    return {"value": None, "reason": reason}


def make_cohort(reference: str | Json = "10", low: str = "9", high: str = "11",
                noise: str | Json = "2", **changes: Any) -> Json:
    """Build a cohort. A reference or noise distance that is a record is taken as it is."""
    centre, distance = (item if isinstance(item, dict) else known(item)
                        for item in (reference, noise))
    return {"schema_version": 1, "kind": "review_cohort", "cohort_id": "cohort-1", "revision": 1,
            "metric": "tokens", "unit": "token", "direction": "lower",
            "members": ["task-1", "task-2"], "reference": centre,
            "range": known([low, high]), "noise": distance,
            "budget": {"amount": "5", "basis": "list-price", "unit": "usd"},
            "stop_rule": "Stop after one pair.", "frozen_at": "2026-01-02T03:04:05Z", **changes}


def make_observation(finding_id: str = "finding-1", value: str | None = "11",
                     **changes: Any) -> Json:
    return {"finding_id": finding_id, "nature": "saving", "metric": "tokens",
            "value": unknown() if value is None else known(value), "depends_on": [],
            "critical": NO, "broad": NO, "mechanism": YES, "uncertainty": NO,
            "inputs": [sha("input 1")], "evidence_digests": [sha("evidence 1")], **changes}


def make_safeguard(state: str = "met", safeguard_id: str = "review", **changes: Any) -> Json:
    return {"safeguard_id": safeguard_id, "mandatory": True, "state": state,
            "evidence_digest": sha(f"safeguard {safeguard_id}"), **changes}


def make_subject(**changes: Any) -> Json:
    return {"kind": "closure", "event_id": "event-1", "version": 1, "task_id": "task-9",
            "closure": "verified", "delivery": "complete", "parent": "none",
            "evidence_digest": sha("closure"), **changes}


def make_signal(**changes: Any) -> Json:
    return make_subject(**{"kind": "signal", "closure": "unverified", "delivery": "provisional",
                           "evidence_digest": None, **changes})


def make_input(*observations: Json, cohort: Json | None = None, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_input", "project_id": "project-1",
            "subject": make_subject(), "input_revision": 1, "predecessor": None,
            "cohort_digest": None if cohort is None else digest(cohort),
            "report_digest": sha("report"), "evidence": {"state": "complete", "gaps": []},
            "safeguards": [make_safeguard()],
            "expenses": [{"expense_id": "expense-1", "source_digest": sha("source"),
                          "costs": [{"basis": "list-price", "unit": "usd", **known("4")}]}],
            "observations": list(observations), "draft_digest": None,
            "policy_digest": sha("policy"), **changes}


def judge(*observations: Json, cohort: Json | None = make_cohort(), **changes: Any) -> Json:
    """Triage one input, and require that the check of finished results accepts the answer."""
    result = triage.triage(make_input(*observations, cohort=cohort, **changes), cohort)
    triage.validate_result(result)
    return result


def make_notice(notice_id: str = "notice-1", **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_notice", "notice_id": notice_id,
            "project_id": "project-1", "root_assignment": "root-1", "finding_id": "finding-1",
            "evidence_revision": 1, "evidence_digest": sha("evidence 1"), "critical": NO,
            "duty": None, "references": [f"reference-{notice_id}"], **changes}


def make_duty(kind: str, duty_id: str) -> Json:
    return {"kind": kind, "duty_id": duty_id}


def make_job(**changes: Any) -> Json:
    return {"project_id": "project-1", "root_assignment": "root-1", "finding_id": "finding-1",
            "evidence_revision": 1, "evidence_digest": sha("evidence 1"), **changes}


def make_references(*names: str, project_id: str = "project-1") -> list[Json]:
    return [{"project_id": project_id, "reference": name} for name in names]


def make_conflict(reason: str, *notice_ids: str, evidence: tuple[str, ...] = ("evidence 1",),
                  **changes: Any) -> Json:
    key = make_job(**changes)
    del key["evidence_digest"]
    return {"reason": reason, **key, "evidence_digests": sorted(map(sha, evidence)),
            "notice_ids": list(notice_ids)}


def kinds(result: Json) -> list[str]:
    return [route["route"] for route in result["routes"]]


def paths(value: Any, prefix: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """Give the path of every container and every value of a record."""
    yield prefix
    items = value.items() if isinstance(value, dict) else (
        enumerate(value) if isinstance(value, list) else ())
    for key, child in items:
        yield from paths(child, (*prefix, key))


def at(value: Any, path: tuple[Any, ...]) -> Any:
    for key in path:
        value = value[key]
    return value


def replaced(value: Any, path: tuple[Any, ...], new: Any) -> Any:
    """Copy a record with another part. The part itself is not copied, so it can be deep."""
    if not path:
        return new
    result = copy.deepcopy(value)
    at(result, path[:-1])[path[-1]] = new
    return result


def same(first: Any, second: Any) -> bool:
    return type(first) is type(second) and first == second


def all_facts() -> Iterator[Json]:
    for values in itertools.product(*FACTS.values()):
        yield dict(zip(FACTS, values))


def expected_gaps(facts: Json) -> list[str]:
    applies = {"baseline_missing": facts["position"] == "unknown",
               "mechanism_missing": facts["position"] == "beyond" and facts["mechanism"] != YES,
               "evidence_incomplete": facts["evidence"] != "complete",
               "critical_unknown": facts["critical"] == UNKNOWN,
               "broad_unknown": facts["broad"] == UNKNOWN,
               "competing_explanation": facts["uncertainty"] != NO,
               "inside_noise": facts["position"] == "within_noise"}
    return [gap for gap in GAPS if applies[gap]]


def expected_depth(facts: Json) -> int:
    """Take the highest depth that applies, without any order of rows."""
    closed = facts["closure"] == "verified"
    depths = {1}
    if not closed or expected_gaps(facts):
        depths.add(2)
    if closed and facts["position"] == "beyond" and facts["mechanism"] == YES:
        depths.add(3)
    if closed and facts["broad"] == YES:
        depths.add(4)
    if facts["critical"] == YES:
        depths.add(5)
    return max(depths)


def expected_reason(facts: Json, depth: int) -> tuple[str, str]:
    if facts["closure"] != "verified":
        return ("D1", "critical_before_closure") if depth == 5 else ("D2", "provisional_signal")
    if depth == 2:
        return "D7", expected_gaps(facts)[0]
    return {5: ("D3", "critical_risk"), 4: ("D4", "broad_claim"),
            3: ("D5", "plausible_departure"), 1: ("D6", "ordinary_result")}[depth]


def expected_trial(facts: Json, depth: int) -> str:
    if facts["closure"] != "verified" or facts["evidence"] != "complete":
        return "none"
    if depth == 5:
        return "none" if facts["position"] == "unknown" else "safe_only"
    return "eligible" if depth in (3, 4) and facts["critical"] == NO else "none"


class Suite(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.assertIsNotNone(triage, "scripts/retro_triage.py does not exist")

    def assert_refused(self, call: Callable[[], Any], code: str | None = None) -> None:
        with self.assertRaises(ValueError) as caught:
            call()
        self.assertNotIn(MARKER, str(caught.exception))
        if code is not None:
            self.assertEqual(str(caught.exception), code)

    def assert_junk_refused(self, record: Json, check: Callable[[Any], Any],
                            allowed: Callable[[tuple[Any, ...], Any], bool]) -> None:
        """Put a wrong type at every place. Only the named places may accept it."""
        check(record)
        for path in paths(record):
            for junk in JUNK:
                if same(at(record, path), junk):
                    continue
                changed = replaced(record, path, junk)
                with self.subTest(path=path, junk=type(junk).__name__):
                    if allowed(path, junk):
                        check(changed)
                    else:
                        self.assert_refused(lambda: check(changed))

    def assert_fields_exact(self, record: Json, check: Callable[[Any], Any],
                            open_paths: tuple[tuple[Any, ...], ...] = ()) -> None:
        """Every object refuses a missing field and an additional field."""
        for path in paths(record):
            target = at(record, path)
            if not isinstance(target, dict) or path in open_paths:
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


class DepthTableTest(Suite):
    def test_every_combination_equals_the_highest_applicable_depth(self) -> None:
        depths: Counter[int] = Counter()
        for facts in all_facts():
            depth = expected_depth(facts)
            row, reason = expected_reason(facts, depth)
            expected = {"row": row, "depth": depth, "reason": reason, "action": ACTIONS[depth],
                        "gaps": expected_gaps(facts), "trial": expected_trial(facts, depth)}
            if triage.decide(facts) != expected:
                self.fail(f"{facts}: {triage.decide(facts)} instead of {expected}")
            depths[depth] += 1

        self.assertEqual(depths, {1: 3, 2: 1689, 3: 36, 4: 216, 5: 972})

    def test_a_critical_fact_wins_over_every_other_fact(self) -> None:
        for facts in all_facts():
            if facts["critical"] == YES:
                answer = triage.decide(facts)
                self.assertEqual((answer["depth"], answer["action"]), (5, "escalate"))
                self.assertNotEqual(answer["trial"], "eligible")

    def test_an_unknown_fact_never_gives_a_lower_depth_than_the_harmless_answer(self) -> None:
        harmless = {"critical": NO, "broad": NO, "position": "in_range", "evidence": "complete",
                    "uncertainty": NO}
        for facts in all_facts():
            for name, value in harmless.items():
                if facts[name] == UNKNOWN:
                    better = triage.decide({**facts, name: value})
                    self.assertGreaterEqual(triage.decide(facts)["depth"], better["depth"])

    def test_malformed_facts_are_refused(self) -> None:
        facts = {name: values[0] for name, values in FACTS.items()}

        self.assert_junk_refused(facts, triage.decide, lambda path, junk: False)
        self.assert_fields_exact(facts, triage.decide)

    def test_an_answer_shares_no_part_with_a_later_answer(self) -> None:
        facts = {**{name: values[0] for name, values in FACTS.items()}, "position": "unknown"}
        first = triage.decide(facts)
        first["gaps"].append(MARKER)

        self.assertNotIn(MARKER, triage.decide(facts)["gaps"])


class PositionTest(Suite):
    def test_both_ends_of_range_and_noise_are_inclusive(self) -> None:
        cases = {"7": "beyond", "7.99": "beyond", "8": "within_noise", "8.99": "within_noise",
                 "9": "in_range", "10": "in_range", "11": "in_range", "11.01": "within_noise",
                 "12": "within_noise", "12.000000000000000000001": "beyond", "13": "beyond"}
        for direction in ("lower", "higher"):
            for value, expected in cases.items():
                with self.subTest(value=value, direction=direction):
                    cohort = make_cohort(direction=direction)
                    self.assertEqual(triage.position(known(value), cohort), expected)

    def test_zero_noise_and_a_single_point_leave_no_middle(self) -> None:
        cohort = make_cohort("0.3", "0.3", "0.3", "0")

        self.assertEqual([triage.position(known(value), cohort) for value in ("0.3", "0.31", "0")],
                         ["in_range", "beyond", "beyond"])

    def test_values_of_different_scale_are_compared_exactly(self) -> None:
        cohort = make_cohort("0.3", "0.25", "0.35", "0.1")

        self.assertEqual([triage.position(known(value), cohort)
                          for value in ("0.2", "0.4", "0.35", "0.4000000000000000000001")],
                         ["within_noise", "within_noise", "in_range", "beyond"])

    def test_each_missing_part_makes_the_position_unknown(self) -> None:
        self.assertEqual(triage.position(unknown(), make_cohort()), "unknown")
        self.assertEqual(triage.position(known("10"), None), "unknown")
        for name in ("reference", "range", "noise"):
            with self.subTest(name):
                cohort = make_cohort(**{name: unknown()})
                self.assertEqual(triage.position(known("10"), cohort), "unknown")

    def test_an_invalid_value_is_refused(self) -> None:
        values = (*JUNK, known("1.0"), known("-1"), known(1), known(True), known("1e3"),
                  {"value": None, "reason": None}, {"value": "1", "reason": "why"})
        for number, value in enumerate(values):
            with self.subTest(number=number):
                self.assert_refused(lambda: triage.position(value, make_cohort()))


class CohortTest(Suite):
    def test_a_range_must_contain_the_reference_and_stay_inside_the_noise(self) -> None:
        for low, high, code in (("10.5", "11", "reference_outside_range"),
                                ("9", "9.5", "reference_outside_range"),
                                ("11", "9", "reference_outside_range"),
                                ("7.9", "11", "range_outside_noise"),
                                ("9", "12.1", "range_outside_noise")):
            with self.subTest(low=low, high=high):
                cohort = make_cohort(low=low, high=high)
                self.assert_refused(lambda: triage.validate_cohort(cohort), code)
        for low, high in (("8", "12"), ("10", "10"), ("9", "10")):
            with self.subTest(low=low, high=high):
                triage.validate_cohort(make_cohort(low=low, high=high))

    def test_a_reversed_range_is_refused_without_a_reference(self) -> None:
        cohort = make_cohort(low="11", high="9", reference=unknown())

        self.assert_refused(lambda: triage.validate_cohort(cohort))

    def test_members_are_named_once_and_never_empty(self) -> None:
        for members in ([], ["task-1", "task-1"], [""]):
            with self.subTest(members=members):
                self.assert_refused(lambda: triage.validate_cohort(make_cohort(members=members)))

    def test_every_part_is_checked(self) -> None:
        self.assert_junk_refused(make_cohort(), triage.validate_cohort,
                                 lambda path, junk: path == ("revision",) and junk == 7
                                 and type(junk) is int)
        self.assert_fields_exact(make_cohort(), triage.validate_cohort)
        for path, value in ((("revision",), 0), (("schema_version",), 2),
                            (("kind",), "review_input"), (("direction",), "both"),
                            (("range", "value"), ["9"]),
                            (("range", "value"), ["9", "10", "11"]), (("stop_rule",), " "),
                            (("frozen_at",), "2026-01-02T03:04:05+01:00"),
                            (("frozen_at",), "2026-13-02T03:04:05Z")):
            with self.subTest(path=path, value=value):
                changed = replaced(make_cohort(), path, value)
                self.assert_refused(lambda: triage.validate_cohort(changed))


class InputTest(Suite):
    def check(self, record: Any) -> None:
        triage.validate_input(record)

    def test_a_product_of_the_review_is_never_a_subject(self) -> None:
        for kind in ("report", "summary", "draft", "decision"):
            for closure in CLOSURES:
                with self.subTest(kind=kind, closure=closure):
                    record = make_input(make_observation(critical=YES),
                                        subject=make_subject(kind=kind, closure=closure))
                    self.assert_refused(lambda: self.check(record), "recursive_subject")
                    self.assert_refused(lambda: triage.triage(record, None), "recursive_subject")

    def test_every_part_is_checked(self) -> None:
        def allowed(path: tuple[Any, ...], junk: Any) -> bool:
            if junk is None:
                return path in {("cohort_digest",), ("report_digest",),
                                ("safeguards", 0, "evidence_digest")}
            return type(junk) is int and path == ("subject", "version")

        record = make_input(make_observation(depends_on=["review"]), cohort=make_cohort())

        self.assert_junk_refused(record, self.check, allowed)
        self.assert_fields_exact(record, self.check)

    def test_unknown_words_and_versions_are_refused(self) -> None:
        record = make_input(make_observation())
        for path, value in ((("schema_version",), 2), (("schema_version",), True),
                            (("kind",), "review_cohort"), (("project_id",), ""),
                            (("input_revision",), 0), (("input_revision",), True),
                            (("subject", "version"), 0), (("subject", "kind"), "task"),
                            (("subject", "closure"), "closed"), (("subject", "delivery"), "done"),
                            (("subject", "parent"), None), (("evidence", "state"), "partial"),
                            (("safeguards", 0, "state"), "waived"),
                            (("observations", 0, "nature"), "opinion"),
                            (("observations", 0, "critical"), True),
                            (("observations", 0, "value"), known("01")),
                            (("policy_digest",), "A" * 64)):
            with self.subTest(path=path, value=value):
                self.assert_refused(lambda: self.check(replaced(record, path, value)))

    def test_a_repeated_or_unknown_name_is_refused(self) -> None:
        expense = make_input()["expenses"][0]
        digests = [sha("evidence 1")] * 2
        for name, record in (
                ("finding", make_input(make_observation(), make_observation(value="13"))),
                ("safeguard", make_input(safeguards=[make_safeguard(), make_safeguard("lost")])),
                ("expense", make_input(expenses=[expense, expense])),
                ("evidence", make_input(make_observation(evidence_digests=digests))),
                ("gap", make_input(evidence={"state": "incomplete", "gaps": ["one", "one"]})),
                ("dependency", make_input(make_observation(depends_on=["review", "review"]))),
                ("unlisted dependency", make_input(make_observation(depends_on=["other"])))):
            with self.subTest(name):
                self.assert_refused(lambda: self.check(record))

    def test_names_of_derived_findings_are_reserved(self) -> None:
        for name in ("event", "safeguard:review"):
            with self.subTest(name):
                record = make_input(make_observation(name))
                self.assert_refused(lambda: self.check(record), "reserved_finding_id")

    def test_a_safeguard_name_too_long_for_its_finding_is_refused(self) -> None:
        limit = 256 - len("safeguard:")
        self.check(make_input(safeguards=[make_safeguard(safeguard_id="s" * limit)]))

        for length in (limit + 1, 256):
            with self.subTest(length=length):
                record = make_input(safeguards=[make_safeguard(safeguard_id="s" * length)])
                self.assert_refused(lambda: self.check(record))

    def test_parts_that_contradict_each_other_are_refused(self) -> None:
        for name, record in (
                ("complete with a gap", make_input(evidence={"state": "complete", "gaps": ["g"]})),
                ("signal with a verified closure",
                 make_input(subject=make_subject(kind="signal"))),
                ("verified closure without evidence",
                 make_input(subject=make_subject(evidence_digest=None))),
                ("first revision with a predecessor", make_input(predecessor=sha("earlier"))),
                ("later revision without a predecessor", make_input(input_revision=2)),
                ("unnamed task without a gap", make_input(subject=make_subject(task_id=None)))):
            with self.subTest(name):
                self.assert_refused(lambda: self.check(record))
        self.check(make_input(input_revision=2, predecessor=sha("earlier")))
        self.check(make_input(subject=make_subject(task_id=None),
                              evidence={"state": "incomplete", "gaps": ["task_unidentified"]}))

    def test_another_cohort_than_the_named_one_is_refused(self) -> None:
        record = make_input(make_observation(), cohort=make_cohort())
        for cohort, source in ((make_cohort(noise="3"), record),
                               (make_cohort(), make_input(make_observation()))):
            with self.subTest(named=source["cohort_digest"] is not None):
                self.assert_refused(lambda: triage.triage(source, cohort), "cohort_mismatch")

    def test_an_invalid_cohort_is_refused_although_its_digest_agrees(self) -> None:
        cohort = make_cohort(high="13")
        record = make_input(make_observation(), cohort=cohort)

        self.assert_refused(lambda: triage.triage(record, cohort), "range_outside_noise")


class EventTest(Suite):
    def test_an_ordinary_result_gives_no_signal_and_no_finding(self) -> None:
        result = judge(make_observation(value="11"))

        self.assertEqual(result, {
            "schema_version": 1, "kind": "review_triage", "project_id": "project-1",
            "subject": make_subject(), "input_revision": 1, "status": "no_signal", "depth": 1,
            "reason": "ordinary_result", "action": "verify_with_critic", "gaps": [],
            "trial": "none", "positive_allowed": True, "provisional": False, "findings": [],
            "ordinary": 1})

    def test_both_tails_reach_the_depth_of_their_distance(self) -> None:
        for direction in ("lower", "higher"):
            for value, depth, reason in (("11", 1, "ordinary_result"), ("9", 1, "ordinary_result"),
                                         ("12", 2, "inside_noise"), ("8", 2, "inside_noise"),
                                         ("13", 3, "plausible_departure"),
                                         ("7", 3, "plausible_departure")):
                with self.subTest(value=value, direction=direction):
                    result = judge(make_observation(value=value),
                                   cohort=make_cohort(direction=direction))
                    self.assertEqual((result["depth"], result["reason"], result["action"]),
                                     (depth, reason, ACTIONS[depth]))
                    self.assertEqual(result["trial"], "eligible" if depth == 3 else "none")

    def test_missing_history_asks_for_a_baseline(self) -> None:
        for name, result in (
                ("cohort", judge(make_observation(), cohort=None)),
                ("reference", judge(make_observation(), cohort=make_cohort(reference=unknown()))),
                ("value", judge(make_observation(value=None))),
                ("metric", judge(make_observation(metric="minutes")))):
            with self.subTest(name):
                self.assertEqual((result["status"], result["depth"], result["reason"]),
                                 ("signal", 2, "baseline_missing"))
                self.assertEqual(result["action"], "find_baseline_and_rivals")

    def test_a_named_cohort_that_is_not_available_counts_as_missing(self) -> None:
        record = make_input(make_observation(critical=YES), cohort=make_cohort())
        result = triage.triage(record, None)

        self.assertEqual((result["depth"], result["gaps"]), (5, ["baseline_missing"]))

    def test_a_possible_cache_effect_is_a_competing_explanation(self) -> None:
        for value, gaps in (("12", ["competing_explanation", "inside_noise"]),
                            ("10", ["competing_explanation"])):
            for uncertainty in (YES, UNKNOWN):
                with self.subTest(value=value, uncertainty=uncertainty):
                    result = judge(make_observation(value=value, uncertainty=uncertainty))
                    self.assertEqual((result["depth"], result["reason"], result["gaps"]),
                                     (2, "competing_explanation", gaps))

    def test_a_lost_guarantee_escalates_with_incomplete_metrics(self) -> None:
        result = judge(make_observation(), safeguards=[make_safeguard("lost")],
                       evidence={"state": "incomplete", "gaps": ["cost_unknown"]})

        self.assertEqual((result["depth"], result["reason"], result["action"], result["trial"]),
                         (5, "critical_risk", "escalate", "none"))
        self.assertEqual(result["gaps"], ["evidence_incomplete"])
        self.assertEqual([item["finding_id"] for item in result["findings"]],
                         ["safeguard:review", "finding-1"])
        self.assertIs(result["positive_allowed"], False)

    def test_a_lost_guarantee_without_a_baseline_permits_no_trial(self) -> None:
        for observations in ((), (make_observation(),),
                             (make_observation(depends_on=["review"]),)):
            with self.subTest(observations=len(observations)):
                result = judge(*observations, cohort=None, safeguards=[make_safeguard("lost")])
                self.assertEqual((result["depth"], result["reason"], result["trial"]),
                                 (5, "critical_risk", "none"))
                self.assertIn("baseline_missing", result["gaps"])

    def test_a_lost_guarantee_with_full_evidence_permits_only_a_safe_case(self) -> None:
        result = judge(make_observation(depends_on=["review"]),
                       safeguards=[make_safeguard("lost")])

        self.assertEqual([(item["finding_id"], item["depth"], item["trial"], item["gaps"])
                          for item in result["findings"]],
                         [("finding-1", 5, "safe_only", []),
                          ("safeguard:review", 5, "safe_only", [])])
        self.assertEqual((result["trial"], result["gaps"]), ("safe_only", []))

    def test_the_finding_of_a_loss_takes_the_weakest_measurement_of_the_event(self) -> None:
        far, near = make_observation("a", value="13"), make_observation("b", mechanism=NO)
        for name, observations, position, mechanism, uncertainty in (
                ("nothing observed", (), "unknown", UNKNOWN, UNKNOWN),
                ("far", (far,), "beyond", YES, NO),
                ("far and near", (far, near), "beyond", UNKNOWN, NO),
                ("near", (near,), "in_range", UNKNOWN, NO),
                ("missing", (far, make_observation("c", value=None)), "unknown", YES, NO),
                ("no mechanism", (far, make_observation("c", value="7", mechanism=NO)),
                 "beyond", UNKNOWN, NO),
                ("open question", (near, make_observation("c", uncertainty=UNKNOWN)),
                 "in_range", UNKNOWN, UNKNOWN),
                ("rival", (make_observation("c", uncertainty=UNKNOWN),
                           make_observation("d", uncertainty=YES)), "in_range", YES, YES)):
            with self.subTest(name):
                result = judge(*observations, safeguards=[make_safeguard("lost")])
                self.assertEqual(result["findings"][0]["finding_id"], "safeguard:review")
                self.assertEqual("competing_explanation" in result["findings"][0]["gaps"],
                                 uncertainty != NO)
                self.assertEqual(result["findings"][0]["facts"], {
                    "closure": "verified", "critical": YES, "broad": NO, "position": position,
                    "mechanism": mechanism, "evidence": "complete", "uncertainty": uncertainty})

    def test_only_a_dependent_observation_inherits_the_loss(self) -> None:
        safeguards = [make_safeguard("lost"), make_safeguard(safeguard_id="backup")]
        result = judge(make_observation("finding-1", depends_on=["backup"]),
                       make_observation("finding-2", depends_on=["backup", "review"]),
                       safeguards=safeguards)

        self.assertEqual([item["finding_id"] for item in result["findings"]],
                         ["finding-2", "safeguard:review"])
        self.assertEqual((result["depth"], result["ordinary"]), (5, 1))

    def test_an_optional_safeguard_changes_nothing(self) -> None:
        for state in ("lost", "unknown", "not_applicable"):
            with self.subTest(state):
                result = judge(make_observation(depends_on=["review"]),
                               safeguards=[make_safeguard(state, mandatory=False)])
                self.assertEqual(result["status"], "no_signal")

    def test_an_unproven_mandatory_safeguard_is_an_evidence_gap(self) -> None:
        for name, safeguard, depth in (
                ("unknown", make_safeguard("unknown"), 2),
                ("met without evidence", make_safeguard("met", evidence_digest=None), 2),
                ("not applicable without evidence",
                 make_safeguard("not_applicable", evidence_digest=None), 2),
                ("not applicable", make_safeguard("not_applicable"), 1),
                ("lost without evidence", make_safeguard("lost", evidence_digest=None), 5)):
            with self.subTest(name):
                result = judge(make_observation(), safeguards=[safeguard])
                self.assertEqual((result["depth"], result["trial"]), (depth, "none"))
                self.assertEqual(result["gaps"], [] if depth == 1 else ["evidence_incomplete"])
                self.assertIs(result["positive_allowed"], depth == 1)

    def test_a_loss_takes_the_weakest_evidence_of_the_event(self) -> None:
        for name, observations, stated, expected in (
                ("proven", (make_observation(),), "complete", "complete"),
                ("one observation without evidence",
                 (make_observation(), make_observation("finding-2", evidence_digests=[])),
                 "complete", "incomplete"),
                ("unknown", (make_observation(evidence_digests=[]),), "unknown", "unknown")):
            with self.subTest(name):
                result = judge(*observations, safeguards=[make_safeguard("lost")],
                               evidence={"state": stated, "gaps": []})
                loss = result["findings"][0]
                self.assertEqual((loss["finding_id"], loss["facts"]["evidence"]),
                                 ("safeguard:review", expected))
                self.assertEqual(result["trial"],
                                 "safe_only" if expected == "complete" else "none")

    def test_unknown_evidence_stays_unknown_beside_an_unproven_safeguard(self) -> None:
        result = judge(make_observation(), safeguards=[make_safeguard("unknown")],
                       evidence={"state": "unknown", "gaps": []})

        self.assertEqual(result["findings"][0]["facts"]["evidence"], "unknown")

    def test_an_observation_without_evidence_is_never_ordinary(self) -> None:
        result = judge(make_observation(evidence_digests=[]), make_observation("finding-2"))

        self.assertEqual((result["depth"], result["reason"], result["ordinary"]),
                         (2, "evidence_incomplete", 1))
        self.assertIs(result["positive_allowed"], False)

    def test_signals_count_by_distinct_task_input(self) -> None:
        one, two = sha("input 1"), sha("input 2")
        for inputs, broad, depth in (([one], NO, 1), ([one, one, one], NO, 1), ([], NO, 1),
                                     ([one, two], NO, 4), ([two, one, one], UNKNOWN, 4),
                                     ([one], YES, 4), ([one, one], UNKNOWN, 2)):
            with self.subTest(count=len(inputs), broad=broad):
                result = judge(make_observation(inputs=inputs, broad=broad))
                self.assertEqual(result["depth"], depth)

    def test_a_critical_signal_before_closure_escalates_without_a_positive_answer(self) -> None:
        for closure in ("unverified", "unknown"):
            result = judge(make_observation(critical=YES, value="7"),
                           subject=make_signal(closure=closure))
            with self.subTest(closure):
                self.assertEqual((result["depth"], result["reason"], result["action"]),
                                 (5, "critical_before_closure", "escalate"))
                self.assertEqual((result["trial"], result["positive_allowed"],
                                  result["provisional"]), ("none", False, True))

    def test_a_repeated_signal_before_closure_stays_at_depth_two(self) -> None:
        inputs = [sha(f"input {number}") for number in range(5)]
        result = judge(make_observation(value="13", inputs=inputs, broad=YES),
                       subject=make_signal())

        self.assertEqual((result["depth"], result["reason"], result["trial"]),
                         (2, "provisional_signal", "none"))
        self.assertIs(result["positive_allowed"], False)

    def test_an_event_without_an_observation_is_not_called_ordinary(self) -> None:
        for subject, reason in ((make_subject(), "baseline_missing"),
                                (make_signal(), "provisional_signal")):
            with self.subTest(reason):
                result = judge(subject=subject)
                self.assertEqual((result["depth"], result["reason"], result["ordinary"]),
                                 (2, reason, 0))
                self.assertEqual([item["finding_id"] for item in result["findings"]], ["event"])
                self.assertIs(result["positive_allowed"], False)

    def test_a_positive_answer_needs_every_condition(self) -> None:
        for closure, delivery, parent, evidence, critical in itertools.product(
                CLOSURES, DELIVERIES, PARENTS, FACTS["evidence"], ANSWERS):
            subject = make_subject(closure=closure, delivery=delivery, parent=parent)
            result = judge(make_observation(critical=critical), subject=subject,
                           evidence={"state": evidence, "gaps": []})
            settled = (closure == "verified" and delivery in ("not_managed", "complete")
                       and parent in ("none", "closed"))
            allowed = settled and evidence == "complete" and critical == NO
            if (result["provisional"], result["positive_allowed"]) != (not settled, allowed):
                self.fail(f"{subject}, {evidence}, {critical}: {result}")
            for finding in result["findings"]:
                self.assertEqual((finding["provisional"], finding["positive_allowed"]),
                                 (not settled, allowed))

    def test_a_task_without_a_name_keeps_its_evidence_incomplete(self) -> None:
        result = judge(make_observation(), subject=make_subject(task_id=None),
                       evidence={"state": "incomplete", "gaps": ["task_unidentified"]})

        self.assertEqual((result["depth"], result["reason"]), (2, "evidence_incomplete"))
        self.assertIsNone(result["subject"]["task_id"])

    def test_the_event_takes_the_highest_depth_and_every_gap(self) -> None:
        result = judge(make_observation("a", value="12"), make_observation("b", value="13"),
                       make_observation("c", broad=YES, uncertainty=UNKNOWN),
                       make_observation("d"), make_observation("e", value="10"))

        self.assertEqual((result["depth"], result["reason"], result["action"], result["trial"]),
                         (4, "broad_claim", "generality_test", "eligible"))
        self.assertEqual([(item["finding_id"], item["depth"]) for item in result["findings"]],
                         [("c", 4), ("b", 3), ("a", 2)])
        self.assertEqual(result["gaps"], ["competing_explanation", "inside_noise"])
        self.assertEqual(result["ordinary"], 2)

    def test_the_event_names_the_first_reason_and_the_strictest_trial(self) -> None:
        later = judge(make_observation("a", value="12"), make_observation("b", uncertainty=YES))
        mixed = judge(make_observation("a", value="13"),
                      make_observation("b", value="13", critical=UNKNOWN))

        self.assertEqual(later["reason"], "competing_explanation")
        self.assertEqual([item["trial"] for item in mixed["findings"]], ["eligible", "none"])
        self.assertEqual(mixed["trial"], "none")

    def test_every_finding_repeats_the_decision_of_its_facts(self) -> None:
        for critical, broad, mechanism, uncertainty in itertools.product(ANSWERS, repeat=4):
            for value in ("10", "12", "13", None):
                given = {"critical": critical, "broad": broad, "mechanism": mechanism,
                         "uncertainty": uncertainty}
                result = judge(make_observation(value=value, **given))
                place = {"10": "in_range", "12": "within_noise", "13": "beyond", None: "unknown"}
                facts = {"closure": "verified", "position": place[value],
                         "evidence": "complete", **given}
                decision = triage.decide(facts)
                self.assertEqual(result["depth"], decision["depth"])
                for finding in result["findings"]:
                    self.assertEqual(finding["facts"], facts)
                    self.assertEqual({name: finding[name] for name in decision}, decision)

    def test_results_have_the_frozen_shape(self) -> None:
        result = judge(make_observation(value="12"), safeguards=[make_safeguard("lost")])

        self.assertEqual(set(result), EVENT_FIELDS)
        self.assertEqual(len(result["findings"]), 2)
        for finding in result["findings"]:
            self.assertEqual(set(finding), FINDING_FIELDS)
            self.assertEqual(set(finding["facts"]), set(FACTS))

    def test_the_order_of_the_input_changes_nothing(self) -> None:
        cohort = make_cohort()
        record = make_input(
            make_observation("a", value="12", depends_on=["review", "backup"]),
            make_observation("b", value="13", inputs=[sha("1"), sha("2")]),
            make_observation("c", value=None), cohort=cohort,
            safeguards=[make_safeguard("lost"), make_safeguard("lost", "backup"),
                        make_safeguard("unknown", "third")])
        turned = copy.deepcopy(record)
        for rows in (turned["observations"], turned["safeguards"],
                     *(item[name] for item in turned["observations"]
                       for name in ("depends_on", "inputs"))):
            rows.reverse()

        result = triage.triage(record, cohort)
        self.assertEqual(len(result["findings"]), 5)
        self.assertEqual(triage.triage(turned, cohort), result)

    def test_findings_of_equal_depth_are_sorted_by_name(self) -> None:
        for names in ("abc", "cba", "bca"):
            with self.subTest(names):
                result = judge(*(make_observation(name, value="13") for name in names))
                self.assertEqual([item["finding_id"] for item in result["findings"]],
                                 ["a", "b", "c"])

    def test_a_result_shares_no_part_with_its_input(self) -> None:
        cohort = make_cohort()
        record = make_input(make_observation(value="12"), cohort=cohort)
        before = copy.deepcopy((record, cohort))
        result = triage.triage(record, cohort)
        saved = copy.deepcopy(result)

        self.assertEqual((record, cohort), before)
        self.assertEqual(result["subject"], record["subject"])
        record["subject"]["parent"] = "open"
        record["observations"][0]["critical"] = YES
        self.assertEqual(result, saved)


class ResultCheckTest(Suite):
    def result(self) -> Json:
        return judge(make_observation("a", value="12"), make_observation("b", value="13"),
                     make_observation("c"), safeguards=[make_safeguard("lost")])

    def test_every_derived_part_is_derived_again(self) -> None:
        result = self.result()
        changes = [(("status",), "no_signal"), (("depth",), 4), (("reason",), "broad_claim"),
                   (("action",), "isolated_trial"), (("gaps",), []), (("trial",), "eligible"),
                   (("positive_allowed",), True), (("provisional",), True),
                   (("subject", "parent"), "open"), (("subject", "closure"), "unknown"),
                   (("findings",), []), (("findings",), result["findings"][::-1]),
                   (("findings",), result["findings"][1:]),
                   (("findings",), [*result["findings"], result["findings"][-1]]),
                   (("findings", 0, "facts", "critical"), NO),
                   (("findings", 1, "facts", "position"), "in_range")]
        changes += [(("findings", 1, name), value) for name, value in (
            ("row", "D7"), ("depth", 5), ("reason", "critical_risk"), ("action", "escalate"),
            ("gaps", ["inside_noise"]), ("trial", "none"), ("positive_allowed", True),
            ("provisional", True))]
        for path, value in changes:
            with self.subTest(path=path, value=str(value)[:40]):
                self.assertNotEqual(at(result, path), value)
                changed = replaced(result, path, value)
                self.assert_refused(lambda: triage.validate_result(changed))

    def test_facts_that_the_subject_excludes_are_refused(self) -> None:
        signal = judge(make_observation(), subject=make_signal())
        ordinary = judge(make_observation(value="12"))
        for name, result, path, value in (
                ("other closure", signal, ("findings", 0, "facts", "closure"), "unknown"),
                ("harmless loss", ordinary, ("findings", 0, "finding_id"), "safeguard:review"),
                ("unnamed task", ordinary, ("subject", "task_id"), None)):
            with self.subTest(name):
                changed = replaced(result, path, value)
                self.assert_refused(lambda: triage.validate_result(changed))

    def test_a_value_of_another_type_is_refused_although_it_is_equal(self) -> None:
        ordinary = judge(make_observation())
        for result, path, value in (
                (ordinary, ("depth",), True), (ordinary, ("depth",), 1.0),
                (ordinary, ("positive_allowed",), 1), (ordinary, ("provisional",), 0),
                (self.result(), ("findings", 1, "depth"), 3.0),
                (self.result(), ("findings", 1, "provisional"), 0)):
            with self.subTest(path=path, value=value):
                self.assertEqual(at(result, path), value)
                changed = replaced(result, path, value)
                self.assert_refused(lambda: triage.validate_result(changed))

    def test_a_result_without_any_row_is_refused(self) -> None:
        changed = {**judge(make_observation()), "ordinary": 0}

        self.assert_refused(lambda: triage.validate_result(changed))

    def test_an_ordinary_count_needs_a_verified_closure(self) -> None:
        changed = {**judge(make_observation(), subject=make_signal()), "ordinary": 1}

        self.assert_refused(lambda: triage.validate_result(changed))

    def test_the_event_finding_stands_alone(self) -> None:
        event = judge()
        other = judge(make_observation(value=None, critical=UNKNOWN, broad=UNKNOWN,
                                       mechanism=UNKNOWN, uncertainty=UNKNOWN))
        beside = {**event, "findings": [*event["findings"], *other["findings"]]}

        for name, changed in (("ordinary", {**event, "ordinary": 1}), ("finding", beside)):
            with self.subTest(name):
                self.assert_refused(lambda: triage.validate_result(changed))

    def forge(self, *rows: tuple[str, Json], ordinary: int = 0, **changes: Any) -> Json:
        """Build a result whose derived parts all agree, whatever its facts are."""
        findings = [{"finding_id": name, "facts": facts, **triage.decide(facts),
                     "positive_allowed": False, "provisional": False} for name, facts in rows]
        findings.sort(key=lambda item: (-item["depth"], item["finding_id"]))
        first = findings[0]
        found = {gap for item in findings for gap in item["gaps"]}
        trials = [item["trial"] for item in findings if item["depth"] == first["depth"]]
        return {**judge(make_observation()), "status": "signal",
                **{name: first[name] for name in ("depth", "reason", "action")},
                "gaps": [gap for gap in GAPS if gap in found],
                "trial": min(trials, key=("none", "safe_only", "eligible").index),
                "positive_allowed": False, "findings": findings, "ordinary": ordinary, **changes}

    def test_facts_that_no_input_can_give_are_refused(self) -> None:
        near = {"closure": "verified", "critical": NO, "broad": NO, "position": "within_noise",
                "mechanism": YES, "evidence": "complete", "uncertainty": YES}
        loss = {**near, "critical": YES}
        nothing = {**dict.fromkeys(FACTS, UNKNOWN), "closure": "verified"}
        lost = {**nothing, "critical": YES, "broad": NO}
        bare = {**near, "evidence": "incomplete"}
        for name, rows, ordinary, valid in (
                ("loss", (("safeguard:x", loss), ("a", near)), 0, True),
                ("loss with ordinary", (("safeguard:x", loss), ("a", near)), 2, True),
                ("loss of unknown mechanism",
                 (("safeguard:x", {**loss, "mechanism": UNKNOWN}), ("a", near)), 2, True),
                ("loss alone", (("safeguard:x", lost), ("safeguard:y", lost)), 0, True),
                ("event", (("event", nothing),), 0, True),
                ("one without evidence", (("a", bare), ("b", near)), 1, True),
                ("loss without a name", (("safeguard:", loss), ("a", near)), 0, False),
                ("loss with a broad claim",
                 (("safeguard:x", {**loss, "broad": YES}), ("a", near)), 0, False),
                ("loss with better evidence",
                 (("safeguard:x", loss), ("a", bare)), 0, False),
                ("loss with weaker evidence",
                 (("safeguard:x", {**loss, "evidence": "incomplete"}), ("a", near)), 1, False),
                ("loss with another position",
                 (("safeguard:x", {**loss, "position": "in_range"}), ("a", near)), 0, False),
                ("loss with another answer",
                 (("safeguard:x", {**loss, "uncertainty": NO}), ("a", near)), 0, False),
                ("loss with another mechanism",
                 (("safeguard:x", {**loss, "mechanism": UNKNOWN}), ("a", near)), 0, False),
                ("two different losses",
                 (("safeguard:x", loss), ("safeguard:y", {**loss, "mechanism": UNKNOWN}),
                  ("a", near)), 1, False),
                ("loss alone with an invented answer",
                 (("safeguard:x", {**lost, "uncertainty": NO}),), 0, False),
                ("ordinary with unknown evidence",
                 (("a", {**near, "evidence": UNKNOWN}),), 3, False),
                ("unknown beside complete evidence",
                 (("a", {**near, "evidence": UNKNOWN}), ("b", near)), 0, False),
                ("event with a known fact",
                 (("event", {**nothing, "critical": YES}),), 0, False)):
            with self.subTest(name):
                changed = self.forge(*rows, ordinary=ordinary)
                if valid:
                    triage.validate_result(changed)
                else:
                    self.assert_refused(lambda: triage.validate_result(changed))

    def test_an_unnamed_task_has_no_ordinary_observation(self) -> None:
        changed = replaced(judge(make_observation()), ("subject", "task_id"), None)

        self.assert_refused(lambda: triage.validate_result(changed))

    def test_every_part_is_checked(self) -> None:
        def allowed(path: tuple[Any, ...], junk: Any) -> bool:
            return type(junk) is int and path in {("subject", "version"), ("input_revision",),
                                                  ("ordinary",)}

        self.assert_junk_refused(self.result(), triage.validate_result, allowed)
        self.assert_fields_exact(self.result(), triage.validate_result)


class NoticeTest(Suite):
    def test_a_hundred_equal_notices_leave_room_for_what_matters(self) -> None:
        notices = [make_notice(f"notice-{number:03}") for number in range(100)]
        notices += [make_notice("critical", finding_id="finding-2", critical=YES),
                    make_notice("role", duty=make_duty("role", "duty-role")),
                    make_notice("critic", duty=make_duty("critic", "duty-critic"))]
        result = triage.route_notices(notices, [])

        self.assertEqual(kinds(result), ["escalation", "required_duty", "required_duty",
                                         "provisional_job"])
        self.assertEqual(result["routes"][0]["notice_ids"], ["critical"])
        self.assertEqual([route["duty"] for route in result["routes"][1:3]],
                         [make_duty("critic", "duty-critic"), make_duty("role", "duty-role")])
        self.assertEqual(result["routes"][3]["count"], 100)
        self.assertEqual(len(result["routes"][3]["notice_ids"]), 100)
        self.assertEqual(result["references"], make_references(
            *sorted(f"reference-{notice['notice_id']}" for notice in notices)))
        self.assertEqual(result["conflicts"], [])

    def test_the_shape_of_an_answer_is_exact(self) -> None:
        result = triage.route_notices([make_notice("b"), make_notice("a")], [])
        key = make_job()

        self.assertEqual(result, {
            "routes": [{"route": "provisional_job", **key, "duty": None, "count": 2,
                        "notice_ids": ["a", "b"], "references": ["reference-a", "reference-b"]}],
            "references": make_references("reference-a", "reference-b"),
            "coalesced": [{**key, "count": 2, "into": "new"}], "conflicts": []})
        self.assertEqual(set(result["routes"][0]), ROUTE_FIELDS)

    def test_a_single_notice_is_not_reported_as_joined(self) -> None:
        result = triage.route_notices([make_notice()], [])

        self.assertEqual((kinds(result), result["coalesced"]), (["provisional_job"], []))

    def test_an_existing_job_is_not_funded_again(self) -> None:
        result = triage.route_notices([make_notice()], [make_job(), make_job()])

        self.assertEqual(result["routes"], [])
        self.assertEqual(result["coalesced"], [{**make_job(), "count": 1, "into": "existing"}])
        self.assertEqual(result["references"], make_references("reference-notice-1"))

    def test_an_existing_job_holds_back_no_escalation_and_no_duty(self) -> None:
        notices = [make_notice("a", critical=YES),
                   make_notice("b", duty=make_duty("event", "duty-1"))]

        self.assertEqual(kinds(triage.route_notices(notices, [make_job()])),
                         ["escalation", "required_duty"])

    def test_a_critical_notice_keeps_its_duty(self) -> None:
        notice = make_notice(critical=YES, duty=make_duty("critic", "duty-1"))

        self.assertEqual(kinds(triage.route_notices([notice], [])),
                         ["escalation", "required_duty"])

    def test_only_work_with_the_same_key_is_joined(self) -> None:
        for name, value in (("project_id", "project-2"), ("root_assignment", "root-2"),
                            ("finding_id", "finding-2"), ("evidence_revision", 2)):
            with self.subTest(name):
                result = triage.route_notices(
                    [make_notice("a"), make_notice("b", **{name: value})], [])
                self.assertEqual(kinds(result), ["provisional_job"] * 2)
                self.assertEqual(result["coalesced"], [])

    def test_a_repeated_duty_name_removes_no_duty(self) -> None:
        duty = make_duty("role", "duty-1")
        result = triage.route_notices([make_notice("a", duty=duty), make_notice("b", duty=duty),
                                       make_notice("c")], [])

        self.assertEqual(kinds(result), ["required_duty", "required_duty", "provisional_job"])

    def test_each_critical_notice_keeps_its_own_escalation(self) -> None:
        result = triage.route_notices([make_notice("a", critical=YES),
                                       make_notice("b", critical=YES)], [])

        self.assertEqual([route["notice_ids"] for route in result["routes"]], [["a"], ["b"]])

    def test_a_delivery_that_arrives_twice_is_one_notice(self) -> None:
        plain = make_notice("plain")
        critical = make_notice("critical", critical=YES, duty=make_duty("role", "duty-1"))
        result = triage.route_notices([plain, critical, plain, critical], [])

        self.assertEqual(kinds(result), ["escalation", "required_duty", "provisional_job"])
        self.assertEqual((result["routes"][2]["count"], result["routes"][2]["notice_ids"]),
                         (2, ["plain"]))

    def test_one_notice_name_with_two_contents_is_refused(self) -> None:
        notices = [make_notice(), make_notice(critical=YES)]

        self.assert_refused(lambda: triage.route_notices(notices, []), "notice_conflict")

    def test_changed_evidence_needs_reconciliation_and_still_escalates(self) -> None:
        other = sha("evidence 2")
        first = make_notice("a")
        for critical, expected in ((YES, ["escalation"]), (NO, []), (UNKNOWN, [])):
            second = make_notice("b", evidence_digest=other, critical=critical)
            for notices, jobs in (([first, second], []), ([second], [make_job()])):
                with self.subTest(critical=critical, jobs=len(jobs)):
                    result = triage.route_notices(notices, jobs)
                    self.assertEqual(kinds(result), expected)
                    rows = [make_conflict("critical_unknown", "b", evidence=("evidence 2",))]
                    self.assertEqual(result["conflicts"], [
                        *(rows if critical == UNKNOWN else []),
                        make_conflict("reconciliation_required",
                                      *(notice["notice_id"] for notice in notices),
                                      evidence=("evidence 1", "evidence 2"))])
                    self.assertEqual(result["coalesced"], [])
                    self.assertIn(*make_references("reference-b"), result["references"])

    def test_existing_jobs_with_different_evidence_need_reconciliation(self) -> None:
        jobs = [make_job(), make_job(evidence_digest=sha("evidence 2"))]
        expected = [make_conflict("reconciliation_required",
                                  evidence=("evidence 1", "evidence 2"))]

        self.assertEqual(triage.route_notices([], jobs)["conflicts"], expected)
        expected[0]["notice_ids"] = ["notice-1"]
        result = triage.route_notices([make_notice()], jobs)
        self.assertEqual((result["routes"], result["conflicts"]), ([], expected))

    def test_changed_evidence_removes_no_duty(self) -> None:
        notices = [make_notice("a"), make_notice("b", evidence_digest=sha("evidence 2"),
                                                 duty=make_duty("role", "duty-1"))]
        result = triage.route_notices(notices, [])

        self.assertEqual(kinds(result), ["required_duty"])
        self.assertEqual(len(result["conflicts"]), 1)

    def test_a_notice_without_a_root_is_never_joined_or_lost(self) -> None:
        notices = [make_notice("a", root_assignment=None), make_notice("b", root_assignment=None),
                   make_notice("c", root_assignment=None, critical=YES),
                   make_notice("d", root_assignment=None, duty=make_duty("role", "duty-1"))]
        result = triage.route_notices(notices, [])

        self.assertEqual(kinds(result), ["escalation", "required_duty"])
        self.assertEqual(result["conflicts"],
                         [make_conflict("root_missing", name, root_assignment=None)
                          for name in "abcd"])
        self.assertEqual(len(result["references"]), 4)

    def test_an_unknown_critical_answer_stays_a_provisional_job(self) -> None:
        result = triage.route_notices([make_notice(critical=UNKNOWN)], [])

        self.assertEqual(kinds(result), ["provisional_job"])
        self.assertEqual(result["conflicts"], [make_conflict("critical_unknown", "notice-1")])

    def test_an_unknown_critical_answer_stays_visible_among_joined_work(self) -> None:
        notices = [make_notice("a"), make_notice("c", critical=UNKNOWN),
                   make_notice("b", critical=UNKNOWN)]
        for jobs, routes in (([], ["provisional_job"]), ([make_job()], [])):
            with self.subTest(jobs=len(jobs)):
                result = triage.route_notices(notices, jobs)
                self.assertEqual(kinds(result), routes)
                self.assertEqual(result["coalesced"][0]["count"], 3)
                self.assertEqual(result["conflicts"],
                                 [make_conflict("critical_unknown", "b", "c")])

    def test_an_unknown_critical_answer_is_shown_with_a_duty_and_without_a_root(self) -> None:
        duty = make_notice("a", critical=UNKNOWN, duty=make_duty("role", "duty-1"))
        loose = [make_notice(name, critical=UNKNOWN, root_assignment=None) for name in "bc"]
        result = triage.route_notices([duty, *loose], [])

        self.assertEqual(kinds(result), ["required_duty"])
        self.assertEqual(result["conflicts"], [
            *(make_conflict(reason, name, root_assignment=None)
              for reason in ("critical_unknown", "root_missing") for name in "bc"),
            make_conflict("critical_unknown", "a")])

    def test_names_belong_to_their_project(self) -> None:
        notices = [make_notice(references=["shared"]),
                   make_notice(project_id="project-2", critical=YES, references=["shared"])]
        result = triage.route_notices(notices, [])

        self.assertEqual([(route["route"], route["project_id"]) for route in result["routes"]],
                         [("escalation", "project-2"), ("provisional_job", "project-1")])
        self.assertEqual(result["references"], [
            *make_references("shared"), *make_references("shared", project_id="project-2")])
        self.assertEqual(result["conflicts"], [])

    def test_the_order_of_references_makes_no_other_notice(self) -> None:
        notices = [make_notice(references=["a", "b"]), make_notice(references=["b", "a"])]
        result = triage.route_notices(notices, [])

        self.assertEqual((kinds(result), result["routes"][0]["notice_ids"]),
                         (["provisional_job"], ["notice-1"]))

    def test_nothing_gives_nothing(self) -> None:
        self.assertEqual(triage.route_notices([], []),
                         {"routes": [], "references": [], "coalesced": [], "conflicts": []})

    def test_the_order_of_notices_and_jobs_changes_nothing(self) -> None:
        other = sha("evidence 2")
        notices = [make_notice("a", references=["r-2", "r-1"]), make_notice("b", critical=YES),
                   make_notice("c", finding_id="finding-0", critical=YES),
                   make_notice("d", duty=make_duty("role", "duty-2")),
                   make_notice("e", duty=make_duty("critic", "duty-1")),
                   make_notice("f", root_assignment="root-2"),
                   make_notice("g", root_assignment="root-2", evidence_digest=other),
                   make_notice("h", root_assignment=None), make_notice("i", evidence_revision=3)]
        jobs = [make_job(evidence_revision=3), make_job(finding_id="finding-7")]
        expected = triage.route_notices(notices, jobs)

        self.assertEqual(triage.route_notices(notices[::-1], jobs[::-1]), expected)
        self.assertEqual(kinds(expected), ["escalation"] * 2 + ["required_duty"] * 2
                         + ["provisional_job"])

    def test_an_answer_shares_no_part_with_the_notices(self) -> None:
        notices = [make_notice(duty=make_duty("role", "duty-1"))]
        before = copy.deepcopy(notices)
        result = triage.route_notices(notices, [])
        saved = copy.deepcopy(result)

        self.assertEqual(notices, before)
        self.assertEqual(result["routes"][0]["duty"], notices[0]["duty"])
        notices[0]["duty"]["duty_id"] = "changed"
        notices[0]["references"].append("changed")
        self.assertEqual(result, saved)

    def test_every_part_of_a_notice_and_a_job_is_checked(self) -> None:
        notice = make_notice(duty=make_duty("role", "duty-1"))

        def route(record: Any) -> None:
            triage.route_notices([record], [])

        def allowed(path: tuple[Any, ...], junk: Any) -> bool:
            if junk is None:
                return path in {("root_assignment",), ("duty",)}
            return type(junk) is int and path == ("evidence_revision",)

        self.assert_junk_refused(notice, route, allowed)
        self.assert_fields_exact(notice, route)
        self.assert_junk_refused(make_job(), lambda job: triage.route_notices([], [job]),
                                 lambda path, junk: type(junk) is int
                                 and path == ("evidence_revision",))
        self.assert_fields_exact(make_job(), lambda job: triage.route_notices([], [job]))
        for junk in JUNK:
            with self.subTest(container=type(junk).__name__):
                self.assert_refused(lambda: triage.route_notices(junk, []))
                self.assert_refused(lambda: triage.route_notices([], junk))
        for path, value in ((("schema_version",), 2), (("kind",), "review_input"),
                            (("evidence_revision",), 0), (("critical",), "maybe"),
                            (("duty", "kind"), "other"), (("references",), ["r", "r"])):
            with self.subTest(path=path):
                self.assert_refused(lambda: route(replaced(notice, path, value)))


if __name__ == "__main__":
    unittest.main()
