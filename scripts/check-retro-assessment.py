#!/usr/bin/env python3
"""Offline checks for the redacted packet, the sealed judgment, rivals and the conclusion.

The plain reading of the conclusion table in this suite shares no code with the module. It
judges generated combinations of facts, and named checks hold each rule by itself. All
projects, digests, amounts and texts are synthetic.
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
MODULE = ROOT / "scripts/retro_assessment.py"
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


assessment: Any = load_module(MODULE)
triage: Any = load_module(ROOT / "scripts/retro_triage.py")

MARKER = "AUTHOR-SAYS"
JUNK = ([], {}, 0, 1, True, False, None, "", [MARKER], {MARKER: {"deep": [MARKER]}},
        f"{MARKER} with spaces", f"{MARKER}\ud800")
POSITIVE = ("conditional_success", "replicated_practice", "supported_candidate")
STATUSES = {"no_signal", "refuted", "unresolved_investigation", "ineffective_remedy",
            "local_problem", "missing_data", *POSITIVE}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def content_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_recorded") -> Json:
    return {"value": None, "reason": reason}


def amount(value: str, basis: str = "list", unit: str = "USD") -> Json:
    return {"amount": value, "basis": basis, "unit": unit}


def cost(value: str | None, basis: str = "list", unit: str = "USD") -> Json:
    return {"basis": basis, "unit": unit, "value": value,
            "reason": "not_priced" if value is None else None}


# Review input

def make_cohort(**changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_cohort", "cohort_id": "cohort-1", "revision": 1,
            "metric": "cost_per_result", "unit": "USD", "direction": "lower",
            "members": ["m-1", "m-2"], "reference": known("10"), "range": known(["9", "11"]),
            "noise": known("2"), "budget": amount("5"), "stop_rule": "stop after two trials",
            "frozen_at": "2030-01-01T00:00:00Z", **changes}


def safeguard(name: str = "review", state: str = "met", mandatory: bool = True) -> Json:
    return {"safeguard_id": name, "mandatory": mandatory, "state": state,
            "evidence_digest": sha(f"proof of {name}")}


def expense(name: str = "x-1", *costs: Json) -> Json:
    return {"expense_id": name, "costs": list(costs or (cost("4"),)), "source_digest": sha(name)}


def observation(name: str = "finding-1", **changes: Any) -> Json:
    return {"finding_id": name, "nature": "saving", "metric": "cost_per_result",
            "value": known("6"), "depends_on": ["review"], "critical": "no", "broad": "no",
            "mechanism": "yes", "uncertainty": "no", "inputs": [sha("task")],
            "evidence_digests": [sha("evidence")], **changes}


def make_input(cohort: Json | None = None, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_input", "project_id": "project-a",
            "subject": {"kind": "closure", "event_id": "event-1", "version": 1,
                        "task_id": "task-1", "closure": "verified", "delivery": "complete",
                        "parent": "none", "evidence_digest": sha("closure")},
            "input_revision": 1, "predecessor": None,
            "cohort_digest": content_digest(make_cohort() if cohort is None else cohort),
            "report_digest": sha("report"), "evidence": {"state": "complete", "gaps": []},
            "safeguards": [safeguard()], "expenses": [expense()],
            "observations": [observation()], "draft_digest": sha("draft"),
            "policy_digest": sha("policy"), **changes}


def skipped_review_input() -> Json:
    """A cheaper result that left out a mandatory review."""
    return make_input(safeguards=[safeguard(state="lost")],
                      observations=[observation(value=known("1"), critical="yes")])


# Assessment records

def worker(name: str) -> Json:
    return {"worker_id": name, "session_digest": sha(f"session of {name}")}


def make_roles(**changes: Any) -> Json:
    return {"author": worker("author"), "coordinator": worker("coordinator"),
            "experimenter": worker("experimenter"), **changes}


def make_seal(packet_digest: str = sha("packet"), **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "critic_seal", "packet_digest": packet_digest,
            "critic": worker("critic"), "exposure": [],
            "judgment": {"cost": "confirmed", "quality": "doubtful", "text": "Cheap, but why?"},
            "objection": "A warm cache explains the lower cost as well.", **changes}


def make_test(name: str = "warm-cold", price: str = "2", author: Json | None = None,
              rival: Json | None = None, basis: str = "list") -> Json:
    return {"test_id": name, "cost": amount(price, basis), "predictions": {
        "author": {"warm": "lower", "cold": "lower"} if author is None else author,
        "rival": {"warm": "lower", "cold": "unchanged"} if rival is None else rival}}


def plain_test(name: str = "other-model", price: str = "1", **changes: Any) -> Json:
    """A test with different predictions that says nothing about the cache."""
    return make_test(name, price, **{"author": {"other-model": "lower"},
                                     "rival": {"other-model": "higher"}, **changes})


def win_checks(**changes: str) -> Json:
    return {"cache": "possible", "model": "excluded", "workload": "excluded",
            "omitted_duties": "excluded", **changes}


def make_hypothesis(seal: Json | None = None, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_hypothesis", "hypothesis_id": "hypothesis-1",
            "revision": 1, "seal_digest": content_digest(make_seal() if seal is None else seal),
            "mechanism": "The shorter instruction needs fewer tokens.", "factor": "instruction",
            "forecast": "The cost falls by a third in both states.",
            "rejection_condition": "The cost with a cold cache does not fall.",
            "safeguards": ["review", "tests"], "rival": "A warm cache made the run cheap.",
            "tests": [make_test()], "cap": amount("5"), "remaining_trials": 2,
            "stop_rule": "Stop after the first complete pair.", "checks": win_checks(),
            "evidence_digests": [sha("evidence")], **changes}


HYPOTHESIS_KEY = ("mechanism", "factor", "forecast", "rejection_condition", "safeguards",
                  "rival", "tests", "stop_rule")


def check_hypothesis(hypothesis: Any, **changes: Any) -> Json:
    seal = make_seal()
    return assessment.check_hypothesis(hypothesis, **{
        "nature": "success", "seal": seal, "packet_digest": seal["packet_digest"],
        "roles": make_roles(), "remaining": amount("5"), **changes})


def make_rebuttal(seal: Json | None = None, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_rebuttal",
            "seal_digest": content_digest(make_seal() if seal is None else seal),
            "text": "The cache was cold in both runs.", "evidence_digests": [sha("cold run")],
            **changes}


# Conclusion facts

def make_subject(name: str = "a", **changes: Any) -> Json:
    return {"project_id": f"project-{name}", "authority_digest": sha(f"authority {name}"),
            "candidate_digest": sha("candidate"), "control_digest": sha("control"),
            "comparison_digest": sha("comparison"), "holdout_family": f"family-{name}",
            "earlier_families": [], "cells": ["cell-1", "cell-2"],
            "evidence_ids": [f"proof-{name}-1", f"proof-{name}-2"], **changes}


def make_result(name: str = "a", verdict: str = "confirmed", **changes: Any) -> Json:
    return {"complete": True, "reasons": [], "recomputation_digest": sha(f"report {name}"),
            "verdict": verdict, "subject": make_subject(name), "broad": True,
            "stated_losses": [], **changes}


def original(**changes: Any) -> Json:
    return {"trial_id": "trial-a", "role": "original", "state": "settled",
            "project_id": "project-a", "authorization_digest": sha("grant a"),
            "inputs": [sha("task a")], "result": make_result(), **changes}


def replication(name: str = "b", **changes: Any) -> Json:
    return {"trial_id": f"trial-{name}", "role": "replication", "state": "settled",
            "project_id": f"project-{name}", "authorization_digest": sha(f"grant {name}"),
            "inputs": [sha(f"task {name}")], "result": make_result(name), **changes}


def accepted_seal() -> Json:
    return {"accepted": True, "reasons": [], "seal_digest": sha("seal")}


def make_facts(*trials: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "conclusion_facts", "depth": 3, "nature": "success",
            "remedy": False, "safeguards": [safeguard()], "cause": "unknown",
            "closure": "verified", "provisional": False, "evidence": "complete",
            "positive_allowed": True, "seal": accepted_seal(), "across_projects": False,
            "used_inputs": [], "trials": list(trials or (original(),)), **changes}


NINE_EXAMPLES: dict[str, Callable[[], Json]] = {
    "no_signal": lambda: make_facts(depth=1, trials=[]),
    "refuted": lambda: make_facts(original(result=make_result(verdict="rejected"))),
    "unresolved_investigation": lambda: make_facts(original(state="started", result=None)),
    "ineffective_remedy": lambda: make_facts(
        original(result=make_result(verdict="rejected")), nature="problem", remedy=True),
    "local_problem": lambda: make_facts(nature="problem", cause="reproduced", trials=[]),
    "missing_data": lambda: make_facts(trials=[]),
    "conditional_success": make_facts,
    "replicated_practice": lambda: make_facts(original(), replication()),
    "supported_candidate": lambda: make_facts(original(), replication(), across_projects=True),
}


def plain_status(facts: Json) -> str:
    """Read the conclusion table row by row for facts with at most one trial."""
    trial = facts["trials"][0] if facts["trials"] else None
    result = trial["result"] if trial and trial["state"] == "settled" else None
    verdict = result["verdict"] if result and result["complete"] else None
    is_win = facts["nature"] in ("saving", "success")
    if facts["depth"] == 1:
        return "no_signal"
    if is_win and any(item["mandatory"] and item["state"] == "lost"
                      for item in facts["safeguards"]):
        return "refuted"
    if trial and trial["state"] in ("reserved", "started", "unresolved", "conflicted"):
        return "unresolved_investigation"
    if facts["depth"] == 5 and facts["cause"] != "reproduced":
        return "unresolved_investigation"
    if verdict == "rejected":
        return "ineffective_remedy" if facts["remedy"] else "refuted"
    if facts["nature"] == "problem" and facts["cause"] == "reproduced":
        return "local_problem"
    is_sound = (facts["closure"] == "verified" and not facts["provisional"]
                and facts["evidence"] == "complete" and facts["seal"] is not None
                and facts["positive_allowed"])
    return "conditional_success" if is_sound and verdict == "confirmed" else "missing_data"


# Walks over a record

def nodes(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    yield path
    children: Any = (value.items() if isinstance(value, dict)
                     else enumerate(value) if isinstance(value, list) else ())
    for key, child in children:
        yield from nodes(child, (*path, key))


def containers(value: Any) -> Iterator[Any]:
    if isinstance(value, (dict, list)):
        yield value
        for child in value.values() if isinstance(value, dict) else value:
            yield from containers(child)


def replaced(value: Any, path: tuple[Any, ...], new: Any) -> Any:
    if not path:
        return copy.deepcopy(new)
    result = copy.deepcopy(value)
    target = result
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = copy.deepcopy(new)
    return result


def reversed_lists(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: reversed_lists(value[key]) for key in reversed(list(value))}
    return [reversed_lists(item) for item in reversed(value)] if isinstance(value, list) else value


class AssessmentCase(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.assertIsNotNone(assessment, "the assessment module does not exist")

    def assert_refused(self, call: Callable[..., Any], *args: Any, **options: Any) -> None:
        with self.assertRaises(ValueError) as caught:
            call(*args, **options)
        self.assertNotIn(MARKER, str(caught.exception))

    def assert_survives_junk(self, call: Callable[[Any], Any], valid: Any) -> None:
        """Put junk in place of every node. Only a result or a clean ValueError may follow."""
        call(copy.deepcopy(valid))
        for path in nodes(valid):
            for junk in JUNK:
                with self.subTest(path=path, junk=repr(junk)):
                    try:
                        call(replaced(valid, path, junk))
                    except ValueError as error:
                        self.assertNotIn(MARKER, str(error))

    def assert_exact_fields(self, call: Callable[[Any], Any], valid: Json) -> None:
        """Refuse a missing field, a further field, a foreign kind and every other version."""
        call(copy.deepcopy(valid))
        for name in valid:
            with self.subTest(missing=name):
                self.assert_refused(call, {key: item for key, item in valid.items() if key != name})
        self.assert_refused(call, {**valid, "note": MARKER})
        self.assert_refused(call, {**valid, 1: MARKER})
        self.assert_refused(call, {**valid, "kind": "review_summary"})
        for version in (0, 2, "1", True, None):
            with self.subTest(version=repr(version)):
                self.assert_refused(call, {**valid, "schema_version": version})

    def assert_no_shared_part(self, call: Callable[[Any], Any], value: Any) -> None:
        """Change each part of the input after the call, then each part of the result."""
        given = copy.deepcopy(value)
        result = call(given)
        frozen = copy.deepcopy(result)
        self.assertEqual(given, value, "the call changed its input")
        for part in (given, result):
            for container in list(containers(part)):
                container.clear()
            if part is given:
                self.assertEqual(result, frozen, "the result shares a part with its input")
        self.assertEqual(call(copy.deepcopy(value)), frozen, "a result shares module state")


class PacketTests(AssessmentCase):
    def packet(self, review: Json, cohort: Json | None = None) -> Json:
        return assessment.facts_packet(review, make_cohort() if cohort is None else cohort)

    def test_packet_of_a_skipped_review_holds_facts_and_criteria_only(self) -> None:
        packet = self.packet(skipped_review_input())
        withheld = packet.pop("withheld")
        self.assertEqual(packet, {
            "schema_version": 1, "kind": "facts_packet",
            "observations": [{"label": "observation-1", "metric": "cost_per_result",
                              "value": known("1"), "gap": None}],
            "cohort": known({"reference": known("10"), "range": known(["9", "11"]),
                             "noise": known("2"), "metric": "cost_per_result", "unit": "USD",
                             "direction": "lower"}),
            "safeguards": [{"safeguard_id": "review", "mandatory": True, "state": "lost"}],
            "evidence": {"state": "complete", "gaps": []},
            "expenses": {"count": 1, "totals": [cost("4")]}})
        self.assertEqual(withheld, sorted([
            "cohort.budget", "cohort.cohort_id", "cohort.frozen_at", "cohort.members",
            "cohort.revision", "cohort.stop_rule", "cohort_digest", "draft_digest",
            "expenses.expense_id", "expenses.source_digest", "input_revision",
            "observations.broad", "observations.critical", "observations.depends_on",
            "observations.evidence_digests", "observations.finding_id", "observations.inputs",
            "observations.mechanism", "observations.nature", "observations.uncertainty",
            "policy_digest", "predecessor", "project_id", "report_digest",
            "safeguards.evidence_digest", "subject"]))

    def test_author_text_in_every_withheld_field_never_reaches_the_packet(self) -> None:
        plain = make_input()
        expected = self.packet(plain)
        paths = [(name,) for name in (
            "project_id", "subject", "input_revision", "predecessor", "report_digest",
            "draft_digest", "policy_digest")]
        paths += [("observations", 0, name) for name in (
            "finding_id", "nature", "depends_on", "critical", "broad", "mechanism",
            "uncertainty", "inputs", "evidence_digests")]
        paths += [("expenses", 0, "expense_id"), ("expenses", 0, "source_digest"),
                  ("safeguards", 0, "evidence_digest")]
        for path in paths:
            with self.subTest(path=path):
                try:
                    packet = self.packet(replaced(plain, path, MARKER))
                except ValueError as error:
                    self.assertNotIn(MARKER, str(error))
                else:
                    self.assertEqual(packet, expected)

    def test_author_text_nested_in_an_allowed_field_is_refused(self) -> None:
        for path, value in (
                (("observations", 0, "value"), {**known("6"), "note": MARKER}),
                (("observations", 0, "value"), unknown(f"{MARKER} because of the cache")),
                (("observations", 0, "value"), known(f"6 {MARKER}")),
                (("observations", 0, "metric"), {"name": MARKER}),
                (("observations", 0, "metric"), f"{MARKER} saved cost"),
                (("safeguards", 0, "state"), MARKER),
                (("safeguards", 0, "mandatory"), MARKER),
                (("safeguards", 0, "safeguard_id"), f"{MARKER} it is safe"),
                (("evidence", "gaps"), [f"{MARKER} nothing is missing"]),
                (("evidence", "gaps"), [{"kind": MARKER}]),
                (("evidence", "state"), MARKER),
                (("evidence", "note"), MARKER),
                (("expenses", 0, "costs", 0, "note"), MARKER),
                (("expenses", 0, "costs", 0, "basis"), f"{MARKER} cheap")):
            with self.subTest(path=path):
                self.assert_refused(self.packet, replaced(make_input(), path, value))
        for name in ("cause", "author", "hypothesis", "proposed_fix", "depth", "arm"):
            with self.subTest(name):
                self.assert_refused(self.packet, make_input(**{name: MARKER}))
                self.assert_refused(self.packet, make_input(
                    observations=[observation(**{name: MARKER})]))

    def test_name_that_is_no_code_is_replaced_and_never_withholds_the_packet(self) -> None:
        plain = self.packet(make_input())["withheld"]
        for gaps, shown in (([MARKER], ["unnamed_gap"]), (["usage.missing", "Usage", "x" * 65],
                                                          ["unnamed_gap"]),
                            (["usage_missing", MARKER], ["unnamed_gap", "usage_missing"])):
            with self.subTest(gaps=gaps):
                packet = self.packet(make_input(evidence={"state": "incomplete", "gaps": gaps}))
                self.assertEqual(packet["evidence"]["gaps"], shown)
                self.assertEqual(packet["withheld"], sorted([*plain, "evidence.gaps.name"]))
        packet = self.packet(make_input(observations=[observation(value=unknown(MARKER))]))
        self.assertEqual(packet["observations"][0]["value"], unknown("unnamed_reason"))
        self.assertEqual(packet["withheld"], sorted([*plain, "observations.value.reason"]))
        for name in ("reference", "range", "noise"):
            with self.subTest(name):
                cohort = make_cohort(**{name: unknown(MARKER)})
                packet = self.packet(make_input(cohort), cohort)
                self.assertEqual(packet["cohort"]["value"][name], unknown("unnamed_reason"))
                self.assertEqual(packet["withheld"], sorted([*plain, f"cohort.{name}.reason"]))
                self.assertNotIn(MARKER, json.dumps(packet))

    def test_renamed_or_reordered_label_gives_an_equal_packet(self) -> None:
        rows = [observation("control", value=known("9")), observation("candidate"),
                observation("zz", metric="defects", value=unknown())]
        renamed = [{**row, "finding_id": name} for row, name in zip(rows, ("c", "b", "a"))]
        first = self.packet(make_input(observations=rows))
        self.assertEqual(self.packet(make_input(observations=renamed)), first)
        self.assertEqual(self.packet(make_input(observations=rows[::-1])), first)
        self.assertEqual([row["label"] for row in first["observations"]],
                         ["observation-1", "observation-2", "observation-3"])
        self.assertNotIn("candidate", json.dumps(first))

    def test_reversed_rows_and_keys_give_an_equal_digest(self) -> None:
        review = make_input(
            safeguards=[safeguard("tests"), safeguard("review", "unknown", False)],
            expenses=[expense("x-1", cost("1"), cost("5", "tokens", "token")),
                      expense("x-2", cost("2"), cost("6", "tokens", "token"))],
            evidence={"state": "incomplete", "gaps": ["usage_missing", "baseline_missing"]})
        other = {**reversed_lists(review), "cohort_digest": review["cohort_digest"]}
        self.assertEqual(content_digest(self.packet(other)), content_digest(self.packet(review)))

    def test_expense_totals_are_exact_for_each_basis(self) -> None:
        for name, expenses, totals in (
                ("sum", [expense("a", cost("0.1")), expense("b", cost("0.2"))], [cost("0.3")]),
                ("whole", [expense("a", cost("0.5")), expense("b", cost("1.5"))], [cost("2")]),
                ("zero", [expense("a", cost("0"))], [cost("0")]),
                ("large", [expense("a", cost("90071992547409910")), expense("b", cost("0.01"))],
                 [cost("90071992547409910.01")]),
                ("bases", [expense("a", cost("1"), cost("7", "tokens", "token")),
                           expense("b", cost("2"), cost("8", "tokens", "token"))],
                 [cost("3"), cost("15", "tokens", "token")]),
                ("unknown", [expense("a", cost("1")), expense("b", cost(None))],
                 [{**cost(None), "reason": "expense_unknown"}]),
                ("absent", [expense("a", cost("1")), {**expense("b"), "costs": []}],
                 [{**cost(None), "reason": "amount_absent"}]),
                ("none", [], [])):
            with self.subTest(name):
                shown = self.packet(make_input(expenses=expenses))["expenses"]
                self.assertEqual(shown, {"count": len(expenses), "totals": totals})

    def test_missing_cohort_or_value_stays_unknown(self) -> None:
        evidence = {"state": "incomplete", "gaps": ["usage_missing"]}
        for digest in (None, sha("a cohort that was not found")):
            with self.subTest(digest=digest):
                packet = assessment.facts_packet(
                    make_input(cohort_digest=digest, evidence=evidence), None)
                self.assertEqual(packet["cohort"], unknown("cohort_missing"))
                self.assertEqual(packet["evidence"]["gaps"], [
                    "baseline_missing", "cohort_missing", "usage_missing"])
        named = make_input(evidence={"state": "incomplete", "gaps": ["cohort_missing"]})
        self.assertEqual(assessment.facts_packet(named, None)["evidence"]["gaps"],
                         ["baseline_missing", "cohort_missing"])
        cohort = make_cohort(reference=unknown(), range=unknown(), noise=unknown())
        shown = self.packet(make_input(cohort), cohort)["cohort"]["value"]
        self.assertEqual([shown[name] for name in ("reference", "range", "noise")],
                         [unknown()] * 3)
        packet = self.packet(make_input(observations=[observation(value=unknown())]))
        self.assertEqual(packet["observations"][0]["value"], unknown())

    def gaps(self, rows: list[Json], cohort: Json | None) -> tuple[list[Any], list[str]]:
        """Return the gap of each shown observation by metric and value, then those of all."""
        digest = None if cohort is None else content_digest(cohort)
        packet = assessment.facts_packet(
            make_input(cohort_digest=digest, observations=rows), cohort)
        return ([(row["metric"], row["value"]["value"], row["gap"])
                 for row in packet["observations"]], packet["evidence"]["gaps"])

    def test_bounds_name_the_metric_that_they_belong_to(self) -> None:
        for changes in ({"metric": "latency_seconds"}, {"unit": "EUR"}, {"direction": "higher"}):
            with self.subTest(changes=changes):
                cohort = make_cohort(**changes)
                packet = self.packet(make_input(cohort), cohort)
                expected = {"metric": "cost_per_result", "unit": "USD", "direction": "lower",
                            **changes}
                self.assertEqual({name: packet["cohort"]["value"].get(name) for name in expected},
                                 expected)
                self.assertFalse({f"cohort.{name}" for name in expected}
                                 & set(packet["withheld"]))

    def test_observation_of_another_metric_has_no_baseline(self) -> None:
        cost_row = observation()
        latency = observation("finding-2", metric="latency_seconds", value=known("9.5"))
        missing = "baseline_missing"
        for name, rows, shown, gaps in (
                ("fits", [cost_row], [("cost_per_result", "6", None)], []),
                ("other", [latency], [("latency_seconds", "9.5", missing)], [missing]),
                ("one of two", [latency, cost_row],
                 [("cost_per_result", "6", None), ("latency_seconds", "9.5", missing)], [missing]),
                ("another case", [observation(metric="Cost_per_result")],
                 [("Cost_per_result", "6", missing)], [missing]),
                ("no value", [observation(value=unknown())],
                 [("cost_per_result", None, missing)], [missing]),
                ("no observation", [], [], [missing])):
            with self.subTest(name):
                self.assertEqual(self.gaps(rows, make_cohort()), (shown, gaps))
        self.assertEqual(self.gaps([cost_row], None),
                         ([("cost_per_result", "6", missing)], [missing, "cohort_missing"]))

    def test_packet_and_depth_table_agree_on_every_baseline(self) -> None:
        cohorts = [None, *(make_cohort(**changes) for changes in (
            {}, {"metric": "latency_seconds"}, {"unit": "EUR"}, {"direction": "higher"},
            {"reference": unknown()}, {"range": unknown()}, {"noise": unknown()},
            {"reference": unknown(), "range": unknown(), "noise": unknown()}))]
        single = [observation(metric=metric, value=value)
                  for metric in ("cost_per_result", "latency_seconds")
                  for value in (known("9"), known("12"), known("13"), unknown())]
        pairs = [[first, {**other, "finding_id": "finding-2"}]
                 for first, other in itertools.combinations(single, 2)]
        seen = set()
        for cohort, rows in itertools.product(cohorts, [[], *([row] for row in single), *pairs]):
            for state in ("met", "lost"):
                review = make_input(cohort_digest=cohort and content_digest(cohort),
                                    observations=rows, safeguards=[safeguard(state=state)])
                with self.subTest(cohort=cohort, rows=rows, state=state):
                    judged = triage.triage(review, cohort)
                    found = {row["finding_id"]: row["gaps"] for row in judged["findings"]}
                    packet = assessment.facts_packet(review, cohort)
                    shown = {(row["metric"], row["value"]["value"]): row["gap"]
                             for row in packet["observations"]}
                    for row in rows:
                        gap = shown[row["metric"], row["value"]["value"]]
                        table = "baseline_missing" in found.get(row["finding_id"], [])
                        self.assertEqual(gap, "baseline_missing" if table else None)
                        seen.add(gap)
                    self.assertEqual("baseline_missing" in packet["evidence"]["gaps"],
                                     "baseline_missing" in judged["gaps"])
        self.assertEqual(seen, {None, "baseline_missing"})

    def test_order_of_the_observations_does_not_follow_their_gaps(self) -> None:
        rows = [observation("a", metric="a_latency"), observation("b"),
                observation("c", metric="z_latency")]
        self.assertEqual([row[0] for row in self.gaps(rows, make_cohort())[0]],
                         ["a_latency", "cost_per_result", "z_latency"])

    def test_withheld_part_of_a_cohort_changes_only_its_digest(self) -> None:
        plain = self.packet(make_input())
        for changes in ({"cohort_id": MARKER}, {"revision": 7}, {"members": [MARKER]},
                        {"budget": amount("77", MARKER, MARKER)}, {"stop_rule": MARKER},
                        {"frozen_at": "2029-01-01T00:00:00Z"}):
            with self.subTest(changes=changes):
                cohort = make_cohort(**changes)
                self.assertEqual(self.packet(make_input(cohort), cohort), plain)
        self.assertLessEqual({f"cohort.{name}" for name in (
            "cohort_id", "revision", "members", "budget", "stop_rule", "frozen_at")},
            set(plain["withheld"]))

    def test_name_of_a_metric_is_shown_as_it_was_frozen(self) -> None:
        """The packet knows no arm, so it cannot tell a label inside of a name."""
        cohort = make_cohort(metric="candidate_cost")
        for metric, gap in (("candidate_cost", None), ("cost_per_result", "baseline_missing")):
            with self.subTest(metric=metric):
                packet = self.packet(make_input(cohort, observations=[
                    observation("candidate", metric=metric)]), cohort)
                self.assertEqual(packet["cohort"]["value"]["metric"], "candidate_cost")
                self.assertEqual([(row["label"], row["metric"], row["gap"])
                                  for row in packet["observations"]],
                                 [("observation-1", metric, gap)])
                self.assertEqual(json.dumps(packet).count("candidate"), 2 if gap is None else 1)

    def test_cohort_that_the_depth_table_refuses_has_no_packet(self) -> None:
        for changes in ({"reference": known("12")}, {"noise": known("0.5")}, {"members": []},
                        {"revision": 0}, {"budget": MARKER}, {"stop_rule": " "},
                        {"metric": f"{MARKER} saved cost"}, {"frozen_at": MARKER}):
            for metric in ("cost_per_result", "latency_seconds"):
                with self.subTest(changes=changes, metric=metric):
                    cohort = make_cohort(**changes)
                    review = make_input(cohort, observations=[observation(metric=metric)])
                    self.assert_refused(triage.triage, review, cohort)
                    self.assert_refused(assessment.facts_packet, review, cohort)

    def test_another_cohort_than_the_named_one_is_refused(self) -> None:
        for review, cohort in ((make_input(), make_cohort(noise=known("3"))),
                               (make_input(), make_cohort(cohort_id="renamed")),
                               (make_input(cohort_digest=None), make_cohort())):
            with self.assertRaisesRegex(ValueError, "^cohort_mismatch$"):
                assessment.facts_packet(review, cohort)

    def test_references_that_may_be_null_are_accepted(self) -> None:
        plain = make_input()
        absent = make_input(report_digest=None, draft_digest=None, predecessor=None,
                            subject={**plain["subject"], "evidence_digest": None},
                            safeguards=[{**safeguard(), "evidence_digest": None}])
        self.assertEqual(self.packet(absent), self.packet(plain))

    def test_repeated_identifier_is_refused(self) -> None:
        for name, rows in (("observations", [observation(), observation(value=known("7"))]),
                           ("safeguards", [safeguard(), safeguard(state="lost")]),
                           ("expenses", [expense(), expense()]),
                           ("evidence", {"state": "incomplete", "gaps": ["a", "a"]})):
            with self.subTest(name):
                self.assert_refused(self.packet, make_input(**{name: rows}))

    def test_malformed_input_raises_only_value_error(self) -> None:
        self.assert_exact_fields(self.packet, make_input())
        self.assert_survives_junk(self.packet, make_input())
        cohort = make_cohort()

        def with_cohort(value: Any) -> Json:
            try:
                digest = content_digest(value)
            except (TypeError, UnicodeError):  # a mixed key or a lone surrogate has no digest
                digest = sha("cohort")
            return assessment.facts_packet(make_input(cohort_digest=digest), value)

        self.assert_exact_fields(with_cohort, cohort)
        self.assert_survives_junk(with_cohort, cohort)
        for path, value in ((("range",), known(["9"])), (("range",), known(["11", "9"])),
                            (("noise",), known("-1")), (("reference",), known(10)),
                            (("direction",), "sideways"), (("unit",), None)):
            with self.subTest(path=path, value=value):
                self.assert_refused(with_cohort, replaced(cohort, path, value))

    def test_packet_shares_no_part_with_its_input(self) -> None:
        self.assert_no_shared_part(self.packet, make_input())


class SealTests(AssessmentCase):
    def check(self, seal: Any, **changes: Any) -> Json:
        return assessment.check_seal(seal, **{"packet_digest": sha("packet"),
                                              "roles": make_roles(), **changes})

    def test_independent_critic_of_the_same_packet_is_accepted(self) -> None:
        seal = make_seal()
        self.assertEqual(self.check(seal), {"accepted": True, "reasons": [],
                                            "seal_digest": content_digest(seal)})
        self.assertTrue(self.check(seal, roles=make_roles(experimenter=None))["accepted"])

    def test_each_defect_of_a_seal_has_its_own_reason(self) -> None:
        exposed = make_seal(exposure=["draft"])
        cases = [("packet_differs", make_seal(sha("another packet")), {}),
                 ("exposure_declared", exposed, {}),
                 ("role_unknown", make_seal(), {"roles": make_roles(author=None)}),
                 ("role_unknown", make_seal(), {"roles": make_roles(coordinator=None)})]
        for role in ("author", "coordinator", "experimenter"):
            same_name = {**worker("critic"), "session_digest": sha("another session")}
            same_session = {**worker("critic"), "worker_id": "another-name"}
            cases += [("critic_not_independent", make_seal(), {"roles": make_roles(**{role: who})})
                      for who in (worker("critic"), same_name, same_session)]
        for reason, seal, options in cases:
            with self.subTest(reason=reason, options=options):
                result = self.check(seal, **options)
                self.assertEqual((result["accepted"], result["reasons"]), (False, [reason]))
        together = self.check(exposed, packet_digest=sha("other"),
                              roles=make_roles(author=worker("critic"), coordinator=None))
        self.assertEqual(together["reasons"], ["critic_not_independent", "exposure_declared",
                                               "packet_differs", "role_unknown"])

    def test_exposure_may_name_a_withheld_field(self) -> None:
        result = self.check(make_seal(exposure=["cohort.members", "Draft"]))
        self.assertEqual(result["reasons"], ["exposure_declared"])

    def test_empty_or_malformed_seal_is_refused(self) -> None:
        for changes in ({"objection": ""}, {"objection": " \n"}, {"objection": None},
                        {"exposure": None}, {"exposure": ["draft", "draft"]}, {"judgment": {}},
                        {"judgment": {"cost": "good", "quality": "confirmed", "text": "x"}},
                        {"judgment": {"cost": "confirmed", "quality": "confirmed", "text": ""}},
                        {"critic": {"worker_id": "critic"}}, {"packet_digest": "a" * 63},
                        {"packet_digest": "A" * 64}):
            with self.subTest(changes):
                self.assert_refused(self.check, make_seal(**changes))
        self.assert_exact_fields(self.check, make_seal())
        self.assert_survives_junk(self.check, make_seal(exposure=["draft"]))
        self.assert_survives_junk(lambda roles: self.check(make_seal(), roles=roles), make_roles())
        self.assert_refused(self.check, make_seal(), packet_digest=None)

    def test_disclosure_needs_the_seal_and_the_fixed_draft_bytes(self) -> None:
        draft = b"The shorter instruction made it cheaper."
        fixed = hashlib.sha256(draft).hexdigest()
        seal = make_seal()

        def disclose(given: Any = draft, **changes: Any) -> Json:
            return assessment.check_disclosure(given, **{
                "draft_digest": fixed, "packet_digest": sha("packet"), "seal": seal,
                "roles": make_roles(), **changes})

        self.assertEqual(disclose(), {"accepted": True, "reasons": [], "draft_digest": fixed,
                                      "seal_digest": content_digest(seal)})
        for reason, result in (
                ("draft_changed", disclose(draft + b"\n")),
                ("draft_missing", disclose(draft_digest=None)),
                ("seal_missing", disclose(seal=None)),
                ("packet_differs", disclose(packet_digest=sha("another packet"))),
                ("critic_not_independent", disclose(roles=make_roles(author=worker("critic"))))):
            with self.subTest(reason):
                self.assertEqual((result["accepted"], result["reasons"]), (False, [reason]))
        for given in (draft.decode(), None, 1, [draft]):
            with self.subTest(given=repr(given)):
                self.assert_refused(disclose, given)
        self.assert_refused(disclose, draft_digest=MARKER)

    def test_rebuttal_names_the_seal_and_carries_no_judgment(self) -> None:
        seal = make_seal()
        before = copy.deepcopy(seal)
        rebuttal = make_rebuttal(seal)
        self.assertEqual(assessment.check_rebuttal(rebuttal, seal),
                         {"accepted": True, "reasons": [], "seal_digest": content_digest(seal),
                          "rebuttal_digest": content_digest(rebuttal)})
        self.assertEqual(seal, before)
        for name, changed in (("judgment", make_seal(judgment={
                "cost": "confirmed", "quality": "confirmed", "text": "Convinced."})),
                ("objection", make_seal(objection="None any more."))):
            with self.subTest(name):
                result = assessment.check_rebuttal(rebuttal, changed)
                self.assertEqual((result["accepted"], result["reasons"]), (False, ["seal_differs"]))
        for name in ("judgment", "objection"):
            self.assert_refused(assessment.check_rebuttal, {**rebuttal, name: seal[name]}, seal)
        self.assert_refused(assessment.check_rebuttal, make_rebuttal(text=" "), seal)
        for evidence in ([MARKER], [sha("cold run"), sha("cold run")], None):
            with self.subTest(evidence=evidence):
                self.assert_refused(assessment.check_rebuttal,
                                    make_rebuttal(evidence_digests=evidence), seal)
        self.assert_exact_fields(lambda value: assessment.check_rebuttal(value, seal), rebuttal)
        self.assert_survives_junk(lambda value: assessment.check_rebuttal(value, seal), rebuttal)
        self.assert_survives_junk(lambda value: assessment.check_rebuttal(rebuttal, value), seal)


class HypothesisTests(AssessmentCase):
    def assert_reasons(self, result: Json, *reasons: str) -> None:
        self.assertEqual((result["accepted"], result["reasons"]), (not reasons, sorted(reasons)))

    def test_possible_cache_effect_is_accepted_with_a_warm_and_cold_test(self) -> None:
        hypothesis = make_hypothesis()
        self.assertEqual(check_hypothesis(hypothesis), {
            "accepted": True, "reasons": [], "test": make_test(), "open_checks": ["cache"],
            "hypothesis_digest": assessment.hypothesis_digest(hypothesis)})

    def test_possible_cache_effect_needs_different_predictions_for_warm_and_cold(self) -> None:
        equal = {"warm": "lower", "cold": "unchanged"}
        for name, tests in (
                ("equal predictions", [make_test(author=equal, rival=equal)]),
                ("another factor", [plain_test()]),
                ("warm only", [make_test(author={"warm": "lower"}, rival={"warm": "higher"})]),
                ("cold only", [make_test(author={"cold": "lower"}, rival={"cold": "higher"})]),
                ("difference elsewhere", [make_test(
                    author={**equal, "other-model": "lower"},
                    rival={**equal, "other-model": "higher"})]),
                ("no test", [])):
            with self.subTest(name):
                result = check_hypothesis(make_hypothesis(tests=tests))
                self.assert_reasons(result, "no_distinguishing_test")
                self.assertIsNone(result["test"])
        excluded = make_hypothesis(tests=[plain_test()], checks=win_checks(cache="excluded"))
        self.assert_reasons(check_hypothesis(excluded))

    def test_hypothesis_needs_the_digest_of_an_accepted_seal(self) -> None:
        hypothesis = make_hypothesis()
        self.assert_reasons(check_hypothesis(hypothesis, seal=None), "seal_missing")
        self.assert_reasons(check_hypothesis(make_hypothesis(seal_digest=sha("later"))),
                            "seal_differs")
        exposed = make_seal(exposure=["draft"])
        self.assert_reasons(check_hypothesis(make_hypothesis(exposed), seal=exposed),
                            "exposure_declared")
        self.assert_reasons(check_hypothesis(hypothesis, packet_digest=sha("another")),
                            "packet_differs")
        self.assert_reasons(check_hypothesis(hypothesis, roles=make_roles(
            author=worker("critic"))), "critic_not_independent")

    def test_every_check_of_a_win_is_required_and_known(self) -> None:
        for nature, name in itertools.product(("saving", "success", "claim"), win_checks()):
            checks = win_checks(cache="excluded")
            missing = {key: state for key, state in checks.items() if key != name}
            with self.subTest(nature=nature, check=name):
                self.assert_reasons(check_hypothesis(make_hypothesis(checks=missing),
                                                     nature=nature), "check_missing")
                self.assert_reasons(check_hypothesis(make_hypothesis(
                    checks={**checks, name: "unknown"}), nature=nature), "check_unknown")
                possible = check_hypothesis(make_hypothesis(
                    checks={**checks, name: "possible"}), nature=nature)
                self.assertEqual((possible["accepted"], possible["open_checks"]), (True, [name]))

    def test_failure_needs_the_symptom_and_its_earliest_cause(self) -> None:
        checks = {"symptom": "reproduced", "earliest_cause": "suspected"}

        def check(**changes: Any) -> Json:
            return check_hypothesis(make_hypothesis(checks=changes, tests=[plain_test()]),
                                    nature="problem")

        self.assert_reasons(check(**checks))
        self.assertEqual(check(**checks)["open_checks"], ["earliest_cause"])
        for name in checks:
            with self.subTest(name):
                self.assert_reasons(check(**{**checks, name: "unknown"}), "check_unknown")
                self.assert_reasons(check(**{key: state for key, state in checks.items()
                                             if key != name}), "check_missing")
        self.assert_reasons(check(**win_checks(cache="excluded")), "check_missing")

    def test_rival_equal_to_the_mechanism_is_no_rival(self) -> None:
        hypothesis = make_hypothesis()
        for rival in (hypothesis["mechanism"], f" {hypothesis['mechanism'].upper()} ",
                      "The shorter  instruction needs\nfewer tokens",
                      "The shorter instruction \u2014 needs, fewer tokens!"):
            with self.subTest(rival):
                self.assert_reasons(check_hypothesis(make_hypothesis(rival=rival)),
                                    "rival_not_distinct")

    def test_rival_that_differs_in_a_word_or_sign_is_distinct(self) -> None:
        for mechanism, rival in (("It needs fewer tokens.", "It needs few tokens."),
                                 ("Cost < 5", "Cost > 5")):
            with self.subTest(rival):
                self.assert_reasons(check_hypothesis(
                    make_hypothesis(mechanism=mechanism, rival=rival)))

    def test_cheapest_affordable_distinguishing_test_is_selected(self) -> None:
        equal = {"other-model": "lower"}
        for name, tests, limit, expected in (
                ("cheapest", [plain_test("a", "3"), plain_test("b", "2")], "5", "b"),
                ("numeric order", [plain_test("a", "10"), plain_test("b", "9")], "50", "b"),
                ("equal cost", [plain_test("b", "2"), plain_test("a", "2")], "5", "a"),
                ("equal predictions", [plain_test("a", "1", rival=equal), plain_test("b", "2")],
                 "5", "b"),
                ("exact limit", [plain_test("a", "2")], "2", "a"),
                ("free", [plain_test("a", "0")], "0", "a"),
                ("above the rest", [plain_test("a", "2.01")], "2", None),
                ("above the cap", [plain_test("a", "20.01")], "99", None),
                ("other basis", [plain_test("a", "1", basis="tokens")], "5", None),
                ("none", [], "5", None)):
            for rows in (tests, tests[::-1]):
                with self.subTest(name=name, first=rows[:1]):
                    hypothesis = make_hypothesis(tests=rows, cap=amount("20"),
                                                 checks=win_checks(cache="excluded"))
                    result = assessment.select_test(hypothesis, amount(limit))
                    selected = next((row for row in tests if row["test_id"] == expected), None)
                    self.assertEqual(result, {
                        "test": selected,
                        "reasons": [] if expected else ["no_distinguishing_test"]})

    def test_rest_of_the_budget_in_another_unit_or_unknown_pays_nothing(self) -> None:
        hypothesis = make_hypothesis()
        for rest in (amount("5", "tokens"), amount("5", unit="EUR")):
            with self.subTest(rest):
                self.assertEqual(assessment.select_test(hypothesis, rest),
                                 {"test": None, "reasons": ["no_distinguishing_test"]})
        for rest in (None, "5", unknown(), amount("-1"), {**amount("5"), "amount": 5}):
            with self.subTest(repr(rest)):
                self.assert_refused(assessment.select_test, hypothesis, rest)

    def test_cheaper_test_of_another_factor_does_not_settle_a_cache_effect(self) -> None:
        hypothesis = make_hypothesis(tests=[plain_test(), make_test()])
        self.assertEqual(assessment.select_test(hypothesis, amount("5"))["test"], make_test())

    def test_digest_covers_the_frozen_fields_only(self) -> None:
        hypothesis = make_hypothesis(tests=[make_test("b"), plain_test("a")])
        expected = content_digest({
            **{name: hypothesis[name] for name in HYPOTHESIS_KEY},
            "tests": [plain_test("a"), make_test("b")]})
        self.assertEqual(assessment.hypothesis_digest(hypothesis), expected)
        for changes in ({"hypothesis_id": "renamed"}, {"revision": 2}, {"cap": amount("9")},
                        {"remaining_trials": 0}, {"evidence_digests": [sha("new")]},
                        {"seal_digest": sha("new seal")}, {"checks": win_checks(model="possible")},
                        {"tests": hypothesis["tests"][::-1]}, {"safeguards": ["tests", "review"]}):
            with self.subTest(same=changes):
                self.assertEqual(assessment.hypothesis_digest({**hypothesis, **changes}), expected)
        for changes in ({"mechanism": "Other."}, {"factor": "model"}, {"forecast": "Other."},
                        {"rejection_condition": "Other."}, {"safeguards": ["review"]},
                        {"rival": "Other."}, {"tests": [make_test("b", "3"), plain_test("a")]},
                        {"stop_rule": "Other."}):
            with self.subTest(other=changes):
                self.assertNotEqual(assessment.hypothesis_digest({**hypothesis, **changes}),
                                    expected)

    def test_incomplete_or_malformed_hypothesis_is_refused(self) -> None:
        for name in ("mechanism", "factor", "forecast", "rejection_condition", "rival",
                     "stop_rule"):
            for value in ("", "  ", None):
                with self.subTest(name=name, value=value):
                    self.assert_refused(check_hypothesis, make_hypothesis(**{name: value}))
        warm = {"warm": "lower"}
        for changes in ({"safeguards": []}, {"safeguards": ["review", "review"]},
                        {"revision": 0}, {"revision": True}, {"remaining_trials": -1},
                        {"remaining_trials": True}, {"cap": amount("1.0")},
                        {"factor": ["model", "instruction"]},
                        {"tests": [make_test(), make_test()]},
                        {"tests": [make_test(author=warm)]},
                        {"tests": [make_test(author={}, rival={})]},
                        {"tests": [make_test(author=warm, rival={"warm": MARKER})]},
                        {"checks": win_checks(cache="reproduced")},
                        {"checks": {**win_checks(), "weather": "excluded"}}):
            with self.subTest(changes):
                self.assert_refused(check_hypothesis, make_hypothesis(**changes))
        self.assert_exact_fields(check_hypothesis, make_hypothesis())
        self.assert_survives_junk(check_hypothesis, make_hypothesis())
        self.assert_survives_junk(assessment.hypothesis_digest, make_hypothesis())
        for nature in ("draft", None, True, ["success"]):
            with self.subTest(nature=nature):
                self.assert_refused(check_hypothesis, make_hypothesis(), nature=nature)

    def test_result_shares_no_part_with_the_hypothesis(self) -> None:
        self.assert_no_shared_part(check_hypothesis, make_hypothesis())


class GeneralityTests(AssessmentCase):
    def claim(self, **changes: Any) -> Json:
        task = {"project_id": "project-b", "authorization_digest": sha("grant b"),
                "inputs": [sha("task b")]}
        options = {"other": {**task, **changes.pop("task", {})}, "used_inputs": [],
                   "across_projects": False, **changes}
        first = {"project_id": "project-a", "authorization_digest": sha("grant a"),
                 "inputs": [sha("task a")]}
        return assessment.check_claim(first, options.pop("other"), **options)

    def test_practice_needs_an_untouched_task(self) -> None:
        refused = {"supported": False, "reasons": ["untouched_task_missing"]}
        self.assertEqual(self.claim(), {"supported": True, "reasons": []})
        self.assertEqual(self.claim(task={"project_id": "project-a",
                                          "authorization_digest": None}),
                         {"supported": True, "reasons": []})
        for name, options in (
                ("used before", {"used_inputs": [sha("x"), sha("task b")]}),
                ("task of the first trial", {"task": {"inputs": [sha("task a")]}}),
                ("one of two was used", {"task": {"inputs": [sha("task b"), sha("task a")]}}),
                ("no task", {"task": {"inputs": []}}), ("no second trial", {"other": None})):
            with self.subTest(name):
                self.assertEqual(self.claim(**options), refused)

    def test_unknown_first_task_proves_no_untouched_task(self) -> None:
        first = {"project_id": "project-a", "authorization_digest": None, "inputs": []}
        other = {**first, "inputs": [sha("task b")]}
        self.assertEqual(
            assessment.check_claim(first, other, used_inputs=[], across_projects=False),
            {"supported": False, "reasons": ["untouched_task_missing"]})

    def test_claim_across_projects_needs_a_second_authorized_project(self) -> None:
        self.assertEqual(self.claim(across_projects=True), {"supported": True, "reasons": []})
        for name, task in (("no authorization", {"authorization_digest": None}),
                           ("authorization of the first", {"authorization_digest": sha("grant a")}),
                           ("same project", {"project_id": "project-a"})):
            with self.subTest(name):
                self.assertEqual(self.claim(task=task, across_projects=True),
                                 {"supported": False, "reasons": ["second_project_missing"]})
        self.assertEqual(self.claim(other=None, across_projects=True)["reasons"],
                         ["second_project_missing", "untouched_task_missing"])

    def test_independent_trials_support_each_other(self) -> None:
        for across in (False, True):
            with self.subTest(across):
                self.assertEqual(
                    assessment.check_generality(make_subject("a"), make_subject("b"), across),
                    {"supported": True, "reasons": [], "gaps": []})

    def test_each_dependence_of_two_trials_has_its_own_reason(self) -> None:
        for reason, first, other in (
                ("candidate_differs", {}, {"candidate_digest": sha("x")}),
                ("comparison_differs", {}, {"comparison_digest": sha("x")}),
                ("cells_unsupported", {}, {"cells": ["cell-1", "cell-3"]}),
                ("evidence_shared", {}, {"evidence_ids": ["own", "proof-a-2"]}),
                ("holdout_used", {}, {"holdout_family": "family-a"}),
                ("holdout_used", {"earlier_families": ["family-b"]}, {}),
                ("holdout_used", {}, {"earlier_families": ["family-b"]}),
                ("holdout_used", {"earlier_families": ["family-a"]}, {})):
            for across in (False, True):
                with self.subTest(reason=reason, first=first, other=other, across=across):
                    self.assertEqual(
                        assessment.check_generality(make_subject("a", **first),
                                                    make_subject("b", **other), across),
                        {"supported": False, "reasons": [reason], "gaps": []})

    def test_trial_without_named_evidence_is_not_independent(self) -> None:
        full, empty = [make_subject(name) for name in "ab"], [
            make_subject(name, evidence_ids=[]) for name in "ab"]
        for first, other in ((empty[0], full[1]), (full[0], empty[1]), tuple(empty)):
            for across in (False, True):
                with self.subTest(first=first["evidence_ids"], other=other["evidence_ids"]):
                    self.assertEqual(assessment.check_generality(first, other, across), {
                        "supported": False, "reasons": ["evidence_missing"], "gaps": []})

    def test_later_trial_may_name_the_family_and_have_more_cells(self) -> None:
        other = make_subject("b", earlier_families=["family-a"],
                             cells=["cell-3", "cell-2", "cell-1"])
        self.assertTrue(
            assessment.check_generality(make_subject("a"), other, True)["supported"])

    def test_equal_project_or_authority_is_refused_across_projects_only(self) -> None:
        for changes in ({"project_id": "project-a"}, {"authority_digest": sha("authority a")}):
            other = make_subject("b", **changes)
            with self.subTest(changes):
                self.assertEqual(assessment.check_generality(make_subject("a"), other, True),
                                 {"supported": False, "reasons": ["project_not_independent"],
                                  "gaps": []})
                self.assertTrue(
                    assessment.check_generality(make_subject("a"), other, False)["supported"])

    def test_other_control_is_a_gap_and_no_reason(self) -> None:
        other = make_subject("b", control_digest=sha("another control"))
        self.assertEqual(assessment.check_generality(make_subject("a"), other, True),
                         {"supported": True, "reasons": [], "gaps": ["control_differs"]})

    def test_all_reasons_are_sorted_and_independent_of_row_order(self) -> None:
        first = make_subject("a")
        other = make_subject("a", candidate_digest=sha("x"), comparison_digest=sha("y"),
                             cells=["cell-9", "cell-8"], control_digest=sha("z"))
        result = assessment.check_generality(first, other, True)
        self.assertEqual(result, {"supported": False, "gaps": ["control_differs"], "reasons": [
            "candidate_differs", "cells_unsupported", "comparison_differs", "evidence_shared",
            "holdout_used", "project_not_independent"]})
        self.assertEqual(assessment.check_generality(reversed_lists(first), reversed_lists(other),
                                                     True), result)

    def test_malformed_subject_or_claim_is_refused(self) -> None:
        first, other = make_subject("a"), make_subject("b")
        for name in first:
            with self.subTest(missing=name):
                self.assert_refused(assessment.check_generality, first, {
                    key: value for key, value in other.items() if key != name}, True)
        for changes in ({"cells": []}, {"cells": ["c", "c"]}, {"evidence_ids": None},
                        {"earlier_families": "family-a"}, {"note": MARKER},
                        {"candidate_digest": "x"}, {"holdout_family": None}):
            with self.subTest(changes):
                self.assert_refused(assessment.check_generality, first, {**other, **changes}, True)
                self.assert_refused(assessment.check_generality, {**other, **changes}, first, True)
        for across in (None, 1, 0, "yes"):
            with self.subTest(across=across):
                self.assert_refused(assessment.check_generality, first, other, across)
                self.assert_refused(self.claim, across_projects=across)
        self.assert_refused(self.claim, used_inputs=None)
        self.assert_refused(self.claim, used_inputs=[MARKER])
        self.assert_survives_junk(
            lambda value: assessment.check_generality(first, value, True), other)
        self.assert_survives_junk(
            lambda value: assessment.check_claim(value, None, used_inputs=[],
                                                 across_projects=True),
            {"project_id": "p", "authorization_digest": sha("g"), "inputs": [sha("t")]})


class ConclusionTests(AssessmentCase):
    def conclude(self, *trials: Json, **changes: Any) -> Json:
        return assessment.conclude(make_facts(*trials, **changes))

    def assert_conclusion(self, result: Json, status: str, *reasons: str) -> None:
        self.assertEqual((result["status"], result["reasons"]), (status, sorted(reasons)))

    def test_each_of_the_nine_conclusions_has_one_example(self) -> None:
        self.assertEqual(set(NINE_EXAMPLES), STATUSES)
        for status, build in NINE_EXAMPLES.items():
            with self.subTest(status):
                result = assessment.conclude(build())
                self.assertEqual(result["status"], status)
                self.assertEqual(result["verification"], "verified")
                self.assertEqual(set(result), {
                    "schema_version", "kind", "status", "verification", "reasons", "gaps",
                    "escalations", "facts"})
                self.assertEqual((result["schema_version"], result["kind"]),
                                 (1, "review_conclusion"))

    def test_missing_critic_never_reaches_a_positive_conclusion(self) -> None:
        refused = {"accepted": False, "reasons": ["exposure_declared"], "seal_digest": sha("seal")}
        for status, build in NINE_EXAMPLES.items():
            for seal in (None, refused):
                with self.subTest(status=status, seal=seal):
                    result = assessment.conclude({**build(), "seal": seal})
                    self.assertEqual(result["verification"], "unverified")
                    self.assertEqual(result["status"],
                                     "missing_data" if status in POSITIVE else status)
                    self.assertIn("critic_missing", result["reasons"] + result["gaps"])
        self.assert_conclusion(self.conclude(seal=refused), "missing_data", "critic_missing",
                               "exposure_declared")

    def test_lost_mandatory_safeguard_refutes_any_saving(self) -> None:
        lost = [safeguard("tests"), safeguard(state="lost")]
        seal = make_seal(content_digest(assessment.facts_packet(
            skipped_review_input(), make_cohort())))
        accepted = assessment.check_seal(seal, packet_digest=seal["packet_digest"],
                                         roles=make_roles())
        for nature, trials in itertools.product(
                ("saving", "success"),
                ([], [original()], [original(state="started", result=None)],
                 [original(), replication()])):
            with self.subTest(nature=nature, trials=len(trials)):
                result = self.conclude(depth=5, nature=nature, safeguards=lost, seal=accepted,
                                       positive_allowed=False, trials=trials)
                self.assert_conclusion(result, "refuted", "mandatory_safeguard_lost")
                self.assertEqual(result["verification"], "verified")
        for name, state in (("optional", safeguard(state="lost", mandatory=False)),
                            ("unknown", safeguard(state="unknown"))):
            with self.subTest(name):
                self.assertNotEqual(self.conclude(safeguards=[state])["status"], "refuted")

    def test_lost_mandatory_safeguard_blocks_every_positive_conclusion(self) -> None:
        for nature in ("claim", "problem"):
            with self.subTest(nature):
                result = self.conclude(original(), replication(), nature=nature,
                                       safeguards=[safeguard(state="lost")])
                self.assertNotIn(result["status"], POSITIVE)

    def test_lost_mandatory_safeguard_is_named_in_every_status(self) -> None:
        lost = {"safeguards": [safeguard(state="lost")], "positive_allowed": False}
        rejected = original(result=make_result(verdict="rejected"))
        for status, changes in (
                ("local_problem", {"nature": "problem", "cause": "reproduced", "trials": []}),
                ("ineffective_remedy", {"nature": "problem", "remedy": True,
                                        "trials": [rejected]}),
                ("refuted", {"nature": "claim", "trials": [rejected]}),
                ("unresolved_investigation", {"nature": "problem", "depth": 5}),
                ("unresolved_investigation", {"nature": "claim", "depth": 5})):
            with self.subTest(status=status, nature=changes["nature"]):
                result = self.conclude(**lost, **changes)
                self.assertEqual(result["status"], status)
                self.assertIn("mandatory_safeguard_lost", result["gaps"])
        for changes in ({"nature": "claim"}, {"nature": "saving"}):
            result = self.conclude(**lost, **changes)
            self.assertIn("mandatory_safeguard_lost", result["reasons"])
            self.assertNotIn("mandatory_safeguard_lost", result["gaps"])

    def test_unproven_mandatory_safeguard_permits_nothing(self) -> None:
        for state, digest in (("unknown", sha("proof")), ("unknown", None), ("met", None),
                              ("not_applicable", None)):
            rows = [safeguard("tests"),
                    {**safeguard(state=state), "evidence_digest": digest}]
            with self.subTest(state=state, proven=digest is not None):
                for trials in ([original()], [original(), replication()]):
                    self.assert_conclusion(self.conclude(trials=trials, safeguards=rows),
                                           "missing_data", "safeguard_unproven")
                self.assertIn("safeguard_unproven", self.conclude(
                    nature="problem", cause="reproduced", trials=[], safeguards=rows)["gaps"])
                self.assert_refused(self.conclude, depth=1, trials=[], safeguards=rows)
                optional = [{**row, "mandatory": False} for row in rows]
                self.assertEqual(self.conclude(safeguards=optional)["status"],
                                 "conditional_success")
        unproven_loss = [{**safeguard(state="lost"), "evidence_digest": None}]
        result = self.conclude(safeguards=unproven_loss)
        self.assert_conclusion(result, "refuted", "mandatory_safeguard_lost")
        self.assertEqual(result["gaps"], ["safeguard_unproven"])

    def test_critical_depth_that_permits_a_positive_result_is_refused(self) -> None:
        for cause in ("reproduced", "unknown"):
            with self.subTest(cause):
                self.assert_refused(self.conclude, depth=5, cause=cause)
        self.assert_conclusion(self.conclude(depth=5, cause="reproduced", positive_allowed=False),
                               "missing_data", "positive_not_allowed")

    def test_unknown_cause_below_the_critical_depth_opens_nothing(self) -> None:
        for depth in (2, 3, 4):
            with self.subTest(depth):
                self.assertEqual(self.conclude(depth=depth)["status"], "conditional_success")

    def test_rejected_verdict_stays_visible_behind_an_open_trial(self) -> None:
        result = self.conclude(original(result=make_result(verdict="rejected")),
                               replication(state="conflicted", result=None))
        self.assert_conclusion(result, "unresolved_investigation", "trial_conflicted")
        self.assertEqual(result["gaps"], ["verdict_rejected"])

    def test_open_trial_or_unknown_cause_stays_unresolved(self) -> None:
        for state in ("reserved", "started", "unresolved", "conflicted"):
            for role in (original, replication):
                trials = [role(state=state, result=None)]
                if role is replication:
                    trials.append(original())
                with self.subTest(state=state, role=role.__name__):
                    self.assert_conclusion(self.conclude(trials=trials),
                                           "unresolved_investigation", f"trial_{state}")
        for cause in ("unknown", "suspected"):
            with self.subTest(cause):
                self.assert_conclusion(self.conclude(depth=5, cause=cause, nature="problem",
                                                     positive_allowed=False),
                                       "unresolved_investigation", "cause_not_reproduced")
        self.assert_conclusion(
            self.conclude(original(state="started", result=None), depth=5,
                          positive_allowed=False),
            "unresolved_investigation", "trial_started", "cause_not_reproduced")

    def test_rejected_verdict_needs_a_complete_recomputed_result(self) -> None:
        for remedy, status in ((True, "ineffective_remedy"), (False, "refuted")):
            for name, changes, expected in (
                    ("complete", {}, status),
                    ("incomplete", {"complete": False}, "missing_data"),
                    ("not recomputed", {"recomputation_digest": None}, "missing_data"),
                    ("another plan", {"reasons": ["plan_mismatch"]}, "missing_data"),
                    ("another report", {"reasons": ["recomputation_conflict"]}, "missing_data")):
                with self.subTest(remedy=remedy, name=name):
                    result = self.conclude(original(result=make_result(
                        verdict="rejected", **changes)), remedy=remedy)
                    self.assertEqual(result["status"], expected)
        self.assert_conclusion(self.conclude(original(result=make_result(
            verdict="rejected", reasons=["safeguard_worse"]))), "refuted", "verdict_rejected",
            "safeguard_worse")

    def test_rejected_replication_refutes_a_confirmed_original(self) -> None:
        result = self.conclude(original(), replication(result=make_result("b", "rejected")))
        self.assert_conclusion(result, "refuted", "verdict_rejected")

    def test_each_missing_part_gives_missing_data_with_its_reason(self) -> None:
        for reason, changes in (
                ("closure_not_verified", {"closure": "unverified"}),
                ("closure_not_verified", {"closure": "unknown"}),
                ("provisional", {"provisional": True}),
                ("evidence_incomplete", {"evidence": "incomplete"}),
                ("evidence_incomplete", {"evidence": "unknown"}),
                ("critic_missing", {"seal": None}),
                ("positive_not_allowed", {"positive_allowed": False}),
                ("trial_missing", {"trials": []}),
                ("trial_missing", {"trials": [original(state="released", result=None)]}),
                ("trial_missing", {"trials": [replication()]}),
                ("result_incomplete", {"trials": [original(result=None)]}),
                ("result_incomplete", {"trials": [original(result=make_result(complete=False))]}),
                ("recomputation_missing", {"trials": [original(
                    result=make_result(recomputation_digest=None))]}),
                ("verdict_undecided", {"trials": [original(
                    result=make_result(verdict="undecided"))]})):
            with self.subTest(reason=reason, changes=list(changes)):
                self.assert_conclusion(self.conclude(**changes), "missing_data", reason)
        self.assert_conclusion(
            self.conclude(trials=[], closure="unknown", provisional=True, evidence="unknown",
                          seal=None, positive_allowed=False),
            "missing_data", "closure_not_verified", "provisional", "evidence_incomplete",
            "critic_missing", "positive_not_allowed", "trial_missing")

    def test_trial_without_a_verifier_stays_missing_data(self) -> None:
        result = self.conclude(original(result=make_result(
            verdict="undecided", reasons=["evidence_unverified"], subject=None, broad=None)))
        self.assert_conclusion(result, "missing_data", "verdict_undecided", "evidence_unverified")
        self.assertEqual(result["escalations"], [])

    def test_conflicting_recomputation_supports_nothing(self) -> None:
        for reason in ("plan_mismatch", "recomputation_conflict"):
            with self.subTest(reason):
                self.assert_conclusion(
                    self.conclude(original(result=make_result(reasons=[reason]))),
                    "missing_data", "verdict_undecided", reason)

    def test_stated_loss_escalates_and_proves_nothing(self) -> None:
        losses = [{"arm_id": "B", "role": "candidate", "safeguard_id": "review"},
                  {"arm_id": "B", "role": "candidate", "event_id": "event-7"}]
        expected = [{"reason": "candidate_loss_stated", "trial_id": "trial-a",
                     "losses": sorted(losses, key=lambda row: json.dumps(row, sort_keys=True))}]
        undecided = make_result(verdict="undecided", stated_losses=losses)
        result = self.conclude(original(result=undecided))
        self.assert_conclusion(result, "missing_data", "verdict_undecided",
                               "candidate_loss_stated")
        self.assertEqual(result["escalations"], expected)
        again = self.conclude(original(result={**undecided, "stated_losses": losses[::-1]}))
        self.assertEqual(again, result)
        with self.subTest("a confirmed verdict beside a loss"):
            result = self.conclude(original(result=make_result(stated_losses=losses)))
            self.assert_conclusion(result, "missing_data", "candidate_loss_stated")
        with self.subTest("a loss in the replication"):
            result = self.conclude(original(), replication(
                result=make_result("b", "undecided", stated_losses=losses)))
            self.assert_conclusion(result, "missing_data", "candidate_loss_stated")
            self.assertEqual([row["trial_id"] for row in result["escalations"]], ["trial-b"])
        with self.subTest("an earlier row of the table"):
            result = self.conclude(original(state="unresolved", result=undecided))
            self.assertEqual(result["status"], "unresolved_investigation")
            self.assertEqual(result["escalations"], expected)

    def test_stated_loss_of_a_released_trial_still_escalates(self) -> None:
        released = replication(state="released", result=make_result(
            "b", stated_losses=[{"arm_id": "B"}]))
        result = self.conclude(original(), released)
        self.assert_conclusion(result, "missing_data", "candidate_loss_stated")
        self.assertEqual([row["trial_id"] for row in result["escalations"]], ["trial-b"])

    def test_reason_of_a_result_in_another_spelling_is_kept(self) -> None:
        result = self.conclude(original(result=make_result(
            verdict="undecided", reasons=["Usage.missing"], stated_losses=[{"arm_id": "B"}])))
        self.assertIn("Usage.missing", result["reasons"])
        self.assertEqual(len(result["escalations"]), 1)

    def test_single_factor_trial_gives_a_conditional_claim(self) -> None:
        reasons = ["stage_not_confirmatory", "recomputation_absent"]
        result = self.conclude(original(result=make_result(reasons=reasons, broad=False)))
        self.assert_conclusion(result, "conditional_success", "verdict_confirmed")
        self.assertEqual(result["gaps"], sorted([*reasons, "untouched_task_missing"]))

    def test_used_task_leaves_a_general_claim_conditional(self) -> None:
        for name, changes, other in (
                ("used before", {"used_inputs": [sha("task b")]}, {}),
                ("task of the original", {}, {"inputs": [sha("task a")]})):
            with self.subTest(name):
                result = self.conclude(original(), replication(**other), **changes)
                self.assert_conclusion(result, "conditional_success", "verdict_confirmed")
                self.assertEqual(result["gaps"], ["untouched_task_missing"])

    def test_claim_across_projects_waits_for_its_authorization(self) -> None:
        result = self.conclude(original(), replication(authorization_digest=None),
                               across_projects=True)
        self.assert_conclusion(result, "replicated_practice", "verdict_confirmed")
        self.assertEqual(result["gaps"], ["second_project_missing"])
        alone = self.conclude(original(), across_projects=True)
        self.assertEqual((alone["status"], alone["gaps"]), (
            "conditional_success", ["second_project_missing", "untouched_task_missing"]))

    def test_dependent_replication_leaves_the_next_lower_claim(self) -> None:
        for reason, changes in (
                ("candidate_differs", {"candidate_digest": sha("x")}),
                ("comparison_differs", {"comparison_digest": sha("x")}),
                ("cells_unsupported", {"cells": ["cell-1"]}),
                ("evidence_shared", {"evidence_ids": ["proof-a-1"]}),
                ("holdout_used", {"holdout_family": "family-a"})):
            for across in (False, True):
                with self.subTest(reason=reason, across=across):
                    other = make_result("b", subject=make_subject("b", **changes))
                    result = self.conclude(original(), replication(result=other),
                                           across_projects=across)
                    self.assertEqual((result["status"], result["gaps"]),
                                     ("conditional_success", [reason]))
        same_authority = make_subject("b", authority_digest=sha("authority a"))
        result = self.conclude(original(), across_projects=True, trials=[
            original(), replication(result=make_result("b", subject=same_authority))])
        self.assertEqual((result["status"], result["gaps"]),
                         ("replicated_practice", ["project_not_independent"]))

    def test_narrow_or_unconfirmed_replication_supports_no_general_claim(self) -> None:
        for gap, trials in (
                ("claim_not_broad", [original(result=make_result(broad=False)), replication()]),
                ("claim_not_broad", [original(), replication(result=make_result("b", broad=None))]),
                ("subject_missing", [original(), replication(
                    result=make_result("b", subject=None))]),
                ("replication_unconfirmed", [original(), replication(result=None)]),
                ("replication_unconfirmed", [original(), replication(
                    result=make_result("b", "undecided"))]),
                ("replication_unconfirmed", [original(), replication(
                    result=make_result("b", complete=False))])):
            with self.subTest(gap=gap):
                result = self.conclude(trials=trials)
                self.assertEqual(result["status"], "conditional_success")
                self.assertIn(gap, result["gaps"])

    def test_original_without_a_subject_supports_no_general_claim(self) -> None:
        result = self.conclude(original(result=make_result(subject=None)), replication())
        self.assertEqual((result["status"], result["gaps"]),
                         ("conditional_success", ["subject_missing"]))

    def test_other_control_stays_named_beside_a_refused_replication(self) -> None:
        other = make_result("b", subject=make_subject("b", control_digest=sha("x")))
        result = self.conclude(original(), replication(inputs=[sha("task a")], result=other))
        self.assertEqual((result["status"], result["gaps"]),
                         ("conditional_success", ["control_differs", "untouched_task_missing"]))

    def test_one_supporting_replication_is_enough_beside_a_dependent_one(self) -> None:
        used = replication("c", inputs=[sha("task a")])
        for trials in ([original(), used, replication()], [replication(), used, original()]):
            result = self.conclude(trials=trials)
            self.assertEqual((result["status"], result["gaps"]),
                             ("replicated_practice", ["untouched_task_missing"]))

    def test_task_or_holdout_of_any_other_trial_is_used(self) -> None:
        same_task = {"inputs": [sha("task b")]}
        same_family = make_subject("c", holdout_family="family-b")
        for gap, later in (
                ("untouched_task_missing", replication("c", **same_task)),
                ("holdout_used", replication("c", result=make_result("c", subject=same_family)))):
            for verdict in ("undecided", "confirmed"):
                result = make_result("b", verdict)
                for state in ({"result": result}, {"result": {**result, "complete": False}}):
                    trials = [original(), replication(**state), later]
                    for rows in (trials, trials[::-1]):
                        with self.subTest(gap=gap, verdict=verdict, complete=state):
                            concluded = self.conclude(trials=rows)
                            self.assertEqual(concluded["status"], "conditional_success")
                            self.assertIn(gap, concluded["gaps"])
        lost = replication(result=None)
        for other, status in ((lost, "conditional_success"),
                              ({**lost, "state": "released"}, "replicated_practice"),
                              ({**lost, "inputs": []}, "conditional_success")):
            with self.subTest(state=other["state"], inputs=len(other["inputs"])):
                self.assertEqual(self.conclude(original(), other, replication(
                    "c", **same_task))["status"], status)

    def test_unknown_holdouts_are_not_called_equal(self) -> None:
        result = self.conclude(original(), *(replication(name, result=make_result(
            name, "undecided", subject=None)) for name in "bc"))
        self.assertEqual((result["status"], result["gaps"]),
                         ("conditional_success", ["replication_unconfirmed"]))

    def test_refused_replication_stays_visible_beside_a_supporting_one(self) -> None:
        for across, status in ((False, "replicated_practice"), (True, "supported_candidate")):
            for other in (replication(result=make_result("b", "undecided")),
                          replication(result=None)):
                with self.subTest(across=across, result=other["result"] is not None):
                    result = self.conclude(original(), other, replication("c"),
                                           across_projects=across)
                    self.assertEqual((result["status"], result["gaps"]),
                                     (status, ["replication_unconfirmed"]))

    def test_gap_is_closed_by_a_supporting_replication_without_it(self) -> None:
        def with_control(name: str, control: str) -> Json:
            subject = make_subject(name, control_digest=sha(control))
            return replication(name, result=make_result(name, subject=subject))

        for controls, gaps in ((("x", "control"), []), (("control", "x"), []),
                               (("x", "y"), ["control_differs"])):
            with self.subTest(controls):
                result = self.conclude(original(), *map(with_control, "bc", controls))
                self.assertEqual((result["status"], result["gaps"]),
                                 ("replicated_practice", gaps))

    def test_other_control_is_named_as_a_gap(self) -> None:
        other = make_result("b", subject=make_subject("b", control_digest=sha("x")))
        result = self.conclude(original(), replication(result=other), across_projects=True)
        self.assertEqual((result["status"], result["gaps"]),
                         ("supported_candidate", ["control_differs"]))

    def test_every_combination_follows_the_first_matching_row(self) -> None:
        trials: list[list[Json]] = [[], [original(result=None)]]
        trials += [[original(state=state, result=None)]
                   for state in ("reserved", "started", "unresolved", "conflicted", "released")]
        trials += [[original(result=make_result(verdict=verdict, complete=complete))]
                   for verdict in ("confirmed", "rejected", "undecided")
                   for complete in (True, False)]
        seen = set()
        for depth, nature, lost, cause, remedy, rows, sound in itertools.product(
                (1, 2, 5), ("saving", "problem"), (False, True), ("reproduced", "unknown"),
                (False, True), trials, range(6)):
            facts = make_facts(
                depth=depth, nature=nature, cause=cause, remedy=remedy, trials=rows,
                safeguards=[safeguard(state="lost" if lost else "met")],
                **[{}, {"closure": "unknown"}, {"provisional": True}, {"evidence": "unknown"},
                   {"seal": None}, {"positive_allowed": False}][sound])
            if lost or depth == 5:
                facts["positive_allowed"] = False
            if depth == 1 and (lost or sound in (1, 3)):
                continue
            result = assessment.conclude(facts)
            seen.add(result["status"])
            if result["status"] != plain_status(facts):
                self.fail(f"{result['status']} instead of {plain_status(facts)}: {facts}")
        self.assertEqual(seen, STATUSES - {"replicated_practice", "supported_candidate"})

    def test_ordinary_depth_that_contradicts_the_facts_is_refused(self) -> None:
        for changes in ({"safeguards": [safeguard(state="lost")]}, {"closure": "unknown"},
                        {"closure": "unverified"}, {"evidence": "incomplete"},
                        {"evidence": "unknown"}):
            with self.subTest(changes):
                self.assert_refused(self.conclude, depth=1, trials=[], **changes)

    def test_equal_facts_in_any_order_give_an_equal_digest(self) -> None:
        facts = make_facts(
            original(result=make_result(reasons=["stage_not_confirmatory",
                                                 "recomputation_absent"])),
            replication(inputs=[sha("task b"), sha("task d")]), replication("c"),
            across_projects=True,
            safeguards=[safeguard("tests"), safeguard()], used_inputs=[sha("y"), sha("x")])
        first = assessment.conclude(facts)
        self.assertEqual(content_digest(assessment.conclude(copy.deepcopy(facts))),
                         content_digest(first))
        self.assertEqual(content_digest(assessment.conclude(reversed_lists(facts))),
                         content_digest(first))

    def test_finished_conclusion_is_derived_again(self) -> None:
        for status, build in NINE_EXAMPLES.items():
            record = assessment.conclude(build())
            with self.subTest(status):
                assessment.validate_conclusion(copy.deepcopy(record))
                for name, value in (
                        ("status", next(iter(STATUSES - {status}))),
                        ("verification", "unverified"), ("reasons", []), ("gaps", ["other"]),
                        ("escalations", [{}]), ("schema_version", True),
                        ("facts", {**record["facts"], "remedy": 0}), ("note", MARKER)):
                    with self.subTest(changed=name):
                        self.assert_refused(assessment.validate_conclusion,
                                            {**record, name: value})
        # A stored record comes back from its bytes, so no two parts of it are one object
        record = json.loads(json.dumps(self.conclude(original(
            result=make_result(stated_losses=[{"count": 1}])))))
        assessment.validate_conclusion(record)
        self.assert_refused(assessment.validate_conclusion, replaced(
            record, ("escalations", 0, "losses", 0, "count"), True))
        self.assert_survives_junk(assessment.validate_conclusion, assessment.conclude(make_facts()))

    def test_deeply_nested_value_raises_only_value_error(self) -> None:
        deep: Json = {}
        for _ in range(sys.getrecursionlimit() * 2):
            deep = {"more": deep}
        record = assessment.conclude(make_facts())
        cohort = make_cohort(members=[deep])
        for name, call in {
                "cohort": lambda: assessment.facts_packet(make_input(), cohort),
                "loss": lambda: assessment.conclude(make_facts(original(
                    result=make_result(stated_losses=[deep])))),
                "record": lambda: assessment.validate_conclusion(
                    {**record, "escalations": [deep]})}.items():
            with self.subTest(name):
                self.assert_refused(call)

    def test_malformed_facts_are_refused(self) -> None:
        for changes in (
                {"depth": 0}, {"depth": 6}, {"depth": True}, {"depth": "3"}, {"nature": "draft"},
                {"remedy": 1}, {"cause": None}, {"closure": "yes"}, {"provisional": None},
                {"evidence": True}, {"positive_allowed": 1}, {"across_projects": 0},
                {"seal": {**accepted_seal(), "accepted": 1}},
                {"seal": {**accepted_seal(), "reasons": ["packet_differs"]}},
                {"seal": {**accepted_seal(), "accepted": False}},
                {"seal": sha("seal")}, {"used_inputs": [MARKER]},
                {"safeguards": [safeguard(), safeguard()]},
                {"trials": [original(), original()]},
                {"trials": [original(), original(trial_id="trial-z")]},
                {"trials": [original(state="finished")]}, {"trials": [original(role="copy")]},
                {"trials": [original(result=make_result(verdict="local_only"))]},
                {"trials": [original(result=make_result(complete=1))]},
                {"trials": [original(result=make_result(broad="yes"))]},
                {"trials": [original(result=make_result(stated_losses=[MARKER]))]},
                {"trials": [original(result={**make_result(), "outcome": MARKER})]}):
            with self.subTest(changes):
                self.assert_refused(assessment.conclude, make_facts(**changes))
        self.assert_exact_fields(assessment.conclude, make_facts())
        self.assert_survives_junk(assessment.conclude, make_facts(original(result=make_result(
            stated_losses=[{"arm_id": "B", "role": "candidate"}]))))

    def test_escalation_and_facts_of_one_conclusion_are_separate(self) -> None:
        result = self.conclude(original(result=make_result(stated_losses=[{"arm_id": "B"}])))
        result["escalations"][0]["losses"][0]["arm_id"] = "changed"
        self.assertEqual(result["facts"]["trials"][0]["result"]["stated_losses"],
                         [{"arm_id": "B"}])

    def test_conclusion_shares_no_part_with_its_facts(self) -> None:
        facts = make_facts(
            original(result=make_result(stated_losses=[{"arm_id": "B", "more": ["x"]}])),
            replication(), safeguards=[safeguard("review"), safeguard("tests")])
        self.assert_no_shared_part(assessment.conclude, facts)
        self.assert_no_shared_part(assessment.conclude, reversed_lists(facts))


if __name__ == "__main__":
    unittest.main()
