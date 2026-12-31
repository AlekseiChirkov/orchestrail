#!/usr/bin/env python3
"""Offline checks for the frozen economic plan, its register and its gates.

All names, digests and amounts are synthetic. They describe no model, price or result.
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
MODULE = ROOT / "scripts/economics_protocol.py"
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


protocol: Any = load_module(MODULE)

CLASSES = ("interface", "documentation", "repair", "multi_task_closure")
REVIEWER = "effort:reviewer"
STAGE_FACTORS = {"calibration": [], "single_factor": [REVIEWER],
                 "interaction": [REVIEWER, "handoff:notes"], "joint": [REVIEWER, "handoff:notes"],
                 "confirmatory": [REVIEWER], "replication": [REVIEWER]}
# Lists whose order has a meaning: the plan must already have it.
ORDERED = ("sizes", "treatment_factors")
PASSED = {"passed": True, "reasons": []}


def failed(*reasons: str) -> Json:
    return {"passed": False, "reasons": list(reasons)}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_recorded") -> Json:
    return {"value": None, "reason": reason}


def make_arm(arm_id: str, role: str, **changes: Any) -> Json:
    return {"arm_id": arm_id, "role": role, "release_digest": sha(f"release {role}"),
            "model": "model-x", "effort": "effort-m", "permissions": ["read", "write"],
            "reading_mode": "full", "mandatory_inputs_digest": sha("mandatory"),
            "factors": {REVIEWER: "effort-m", "handoff:notes": "long"}, **changes}


def make_cell(cell_id: str, weight: str, **changes: Any) -> Json:
    return {"cell_id": cell_id, "weight": weight, "task_class": cell_id, "cache": "cold",
            "source_family": "family-s", "difficulty": "band-1", "model": "model-x",
            "load_band": "quiet", **changes}


def make_task(task_id: str, cell_id: str = "simple") -> Json:
    return {"task_id": task_id, "input_digest": sha(f"input {task_id}"), "cell_id": cell_id}


def task_block(number: int, *cells: str) -> Json:
    names = cells or ("simple",)
    return {"block_id": f"block-{number}", "unit": "task",
            "isolation_evidence": sha(f"isolation {number}"),
            "units": [{"unit_id": f"unit-{number}-{cell}", "arm": None,
                       "tasks": [make_task(f"task-{number}-{cell}", cell)]} for cell in names]}


def team_block(number: int, arms: tuple[str, ...] = ("arm-a", "arm-b", "arm-c")) -> Json:
    return {"block_id": f"block-{number}", "unit": "team", "isolation_evidence": None,
            "units": [{"unit_id": f"team-{number}-{arm}", "arm": arm,
                       "tasks": [make_task(f"task-{number}")]} for arm in arms]}


def make_control(name: str, **changes: Any) -> Json:
    return {"control_id": f"control-{name}", "class": name, "fault_digest": sha(f"fault {name}"),
            "alternative_digest": sha(f"alternative {name}"), "fault_detected": known(True),
            "alternative_accepted": known(True), **changes}


def stratum_of(block: Json) -> str:
    return "+".join(sorted({task["cell_id"] for unit in block["units"]
                            for task in unit["tasks"]}))


def set_blocks(plan: Json, blocks: list[Json]) -> Json:
    """Replace the blocks and everything that is keyed by their strata."""
    strata = sorted({stratum_of(block) for block in blocks})
    plan["blocks"] = blocks
    plan["minimum_blocks"] = {stratum: 2 for stratum in strata}
    for number, size in enumerate(plan["statistics"]["sizes"], 1):
        size["allocation"] = {stratum: 6 * number for stratum in strata}
    return plan


def make_arms(stage: str) -> list[Json]:
    candidate = {"factors": {REVIEWER: "effort-m", "handoff:notes": "long",
                             **{name: "changed" for name in STAGE_FACTORS[stage]}}}
    if stage == "calibration":
        return [make_arm("arm-a", "control"), make_arm("arm-b", "ordinary_repeat")]
    if stage in ("confirmatory", "replication"):
        return [make_arm("arm-a", "control"), make_arm("arm-b", "shadow"),
                make_arm("arm-c", "candidate", **candidate)]
    return [make_arm("arm-a", "control"), make_arm("arm-c", "candidate", **candidate)]


def make_plan(stage: str = "confirmatory", blocks: list[Json] | None = None) -> Json:
    arms = make_arms(stage)
    plan = {
        "schema_version": 1, "kind": "economics_plan", "series_id": "series-1",
        "project_id": "project-1", "revision": 1, "frozen_at": "2030-01-01T00:00:00Z",
        "stage": stage,
        "environment": {"source_digest": sha("source"), "installed_digest": sha("installed"),
                        "harness": "harness-x", "harness_version": "1.0",
                        "snapshots": ["snapshot-1", "snapshot-2"]},
        "arms": arms,
        "contrast": {"control": "arm-a", "candidate": arms[-1]["arm_id"],
                     "required_arms": [arm["arm_id"] for arm in arms], "basis": "basis-1",
                     "unit": "unit-1", "treatment_factors": sorted(STAGE_FACTORS[stage]),
                     "effect": "3", "forecast": "The candidate needs less.",
                     "falsifier": "The candidate needs as much.", "main_role": "implementer",
                     "look": "single"},
        "cells": [make_cell("simple", "9/10"), make_cell("complex", "0.1")],
        "minimum_blocks": {}, "blocks": [], "repetitions": 1, "order": "seeded_permutations",
        "controls": [make_control(name) for name in CLASSES],
        "statistics": {"seed": 7, "draws": 8, "simulations": 10, "target_power": "0.8",
                       "calibration_digest": sha("calibration"),
                       "sizes": [{"size_id": f"size-{number}", "allocation": {},
                                  "contrast_cost": "8", "shadow_cost": "3",
                                  "safeguard_cost": "0"} for number in (1, 2)]},
        "economics": {"risk_reserve": "2", "acceptance_forecast": known(20),
                      "horizon": "Two synthetic periods",
                      "adverse": [{"kind": "lower_volume", "value": 5},
                                  {"kind": "added_maintenance", "value": "1"},
                                  {"kind": "cache_mix",
                                   "value": {"simple": "1/2", "complex": "0.5"}},
                                  {"kind": "rollback", "value": "4"}]},
        "safeguards": [{"safeguard_id": f"safeguard-{number}", "outcome": f"harm-{number}",
                        "hard": number == 1, "claim": "absolute", "margin": "0.01",
                        "confidence": "0.95", "unit": "matched_block", "follow_up_ms": 1000,
                        "multiplicity": "bonferroni", "look": "single",
                        "interval_method": "exact_binomial", "minimum_units": 20}
                       for number in (1, 2)],
        "limits": {"budget": "100", "max_attempts": 3, "max_mean_delay_ms": known(500)},
        "follow_up": {"duration_ms": 1000},
        "holdout": {"family": "family-new", "custodian": "custodian-1", "prior_uses": []},
        "authority": {"authority_id": "authority-1", "digest": sha("authority"),
                      "operations": ["evaluate", "repeat"], "budget": "50",
                      "expires_at": "2030-02-01T00:00:00Z"}}
    return set_blocks(plan, blocks or [task_block(number) for number in range(1, 7)])


def arm_of(plan: Json, arm_id: str) -> Json:
    return next(arm for arm in plan["arms"] if arm["arm_id"] == arm_id)


def reading_plan(blocks: int = 6) -> Json:
    """Compare full reading with targeted requests, and preset sections as a diagnostic."""
    plan = make_plan("single_factor", [task_block(number) for number in range(1, blocks + 1)])
    plan["arms"] = [make_arm("arm-a", "control"),
                    make_arm("arm-b", "candidate", reading_mode="preset_sections"),
                    make_arm("arm-c", "candidate", reading_mode="targeted")]
    plan["contrast"].update(required_arms=["arm-a", "arm-b", "arm-c"],
                            treatment_factors=["reading_mode"])
    return plan


def shuffled(value: Any, name: str = "") -> Any:
    """Reverse every list whose order has no meaning."""
    if isinstance(value, dict):
        return {key: shuffled(value[key], key) for key in reversed(value)}
    if isinstance(value, list):
        items = [shuffled(item) for item in value]
        return items if name in ORDERED else items[::-1]
    return value


def paths(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[tuple[Any, ...], Any]]:
    """Yield every value of a record with its path."""
    yield path, value
    children = value.items() if isinstance(value, dict) else (
        enumerate(value) if isinstance(value, list) else ())
    for key, child in children:
        yield from paths(child, (*path, key))


def container_of(record: Any, path: tuple[Any, ...]) -> Any:
    for step in path[:-1]:
        record = record[step]
    return record


def replaced(record: Any, path: tuple[Any, ...], value: Any) -> Any:
    result = copy.deepcopy(record)
    container_of(result, path)[path[-1]] = copy.deepcopy(value)
    return result


def without(record: Any, path: tuple[Any, ...]) -> Any:
    result = copy.deepcopy(record)
    del container_of(result, path)[path[-1]]
    return result


def nested() -> list[Any]:
    """Return a list that no recursive reader can walk."""
    value: list[Any] = []
    for _ in range(2000):
        value = [value]
    return value


def with_nested(record: Any, path: tuple[Any, ...]) -> Any:
    result = copy.deepcopy(record)
    container_of(result, path)[path[-1]] = nested()
    return result


def other_value(value: Any) -> Any:
    """Return another value of the same type."""
    if value is None:
        return "other"
    if type(value) is bool:
        return not value
    if type(value) is int:
        return value + 1
    if len(value) == 64:
        return sha(value)
    return f"{value}1"


class ProtocolCase(unittest.TestCase):
    def setUp(self) -> None:
        self.assertIsNotNone(protocol, "scripts/economics_protocol.py does not exist")

    def assertRefused(self, plan: Any, reason: str = "") -> None:
        with self.assertRaisesRegex(ValueError, f"^{reason}$" if reason else ""):
            protocol.validate_plan(plan)

    def assertVisible(self, plan: Any, digest: str) -> bool:
        """Require a refusal or another digest, and tell whether the plan is valid."""
        try:
            self.assertNotEqual(protocol.plan_digest(plan), digest)
        except ValueError:
            return False
        return True


class PlanTest(ProtocolCase):
    def test_valid_plan_of_every_stage_is_returned_unchanged(self) -> None:
        for stage in STAGE_FACTORS:
            with self.subTest(stage):
                plan = make_plan(stage)
                before = copy.deepcopy(plan)

                result = protocol.validate_plan(plan)

                self.assertIs(result, plan)
                self.assertEqual(plan, before)

    def test_plan_that_is_no_record_is_refused(self) -> None:
        for value in ({}, None, [], "plan", 1, [make_plan()]):
            with self.subTest(repr(value)[:20]):
                self.assertRefused(value)

    def test_unsupported_head_is_refused(self) -> None:
        for field, value in (("schema_version", 2), ("schema_version", True),
                             ("schema_version", "1"), ("kind", "economics_table"),
                             ("stage", "exploration"), ("revision", 0), ("repetitions", 0),
                             ("repetitions", True), ("order", "fixed"),
                             ("frozen_at", "2030-01-01"), ("series_id", ""),
                             ("project_id", "a b")):
            with self.subTest(field, value=value):
                self.assertRefused(replaced(make_plan(), (field,), value))

    def test_unlisted_choice_is_refused(self) -> None:
        for path in (("arms", 1, "role"), ("blocks", 0, "unit"), ("safeguards", 0, "claim"),
                     ("economics", "adverse", 0, "kind")):
            with self.subTest(path):
                self.assertRefused(replaced(make_plan(), path, "another"))
        plan = make_plan(blocks=[team_block(1)])
        self.assertRefused(replaced(plan, ("blocks", 0, "unit"), "person"))
        for arm in plan["arms"]:
            arm["reading_mode"] = "skimmed"
        self.assertRefused(plan)

    def test_each_missing_field_is_refused(self) -> None:
        # A missing minimum withholds the interval later, so the plan stays valid with it.
        plan = make_plan()
        digest = protocol.plan_digest(plan)
        fields = [path for path, _ in paths(plan) if path and isinstance(path[-1], str)]

        accepted = [path for path in fields if self.assertVisible(without(plan, path), digest)]

        self.assertEqual(accepted, [("minimum_blocks", "simple")])

    def test_each_unknown_field_is_refused(self) -> None:
        plan = make_plan()
        for path, value in paths(plan):
            if isinstance(value, dict) and path[-1:] != ("factors",):
                with self.subTest(path):
                    self.assertRefused(replaced(plan, (*path, "extra"), 1))

    def test_values_of_another_type_are_refused_everywhere(self) -> None:
        plan = make_plan()
        for path, value in paths(plan):
            for wrong in (0.5, {}, ["x", ["y"]], None):
                empty_minimum = path == ("minimum_blocks",) and wrong == {}
                if path and value != wrong and not empty_minimum:
                    with self.subTest(path, wrong=wrong):
                        self.assertRefused(replaced(plan, path, wrong))

    def test_noncanonical_amounts_are_refused(self) -> None:
        amounts = (("contrast", "effect"), ("economics", "risk_reserve"), ("limits", "budget"),
                   ("authority", "budget"), ("statistics", "target_power"),
                   ("statistics", "sizes", 0, "contrast_cost"),
                   ("statistics", "sizes", 0, "shadow_cost"),
                   ("statistics", "sizes", 0, "safeguard_cost"),
                   ("economics", "adverse", 1, "value"), ("economics", "adverse", 3, "value"),
                   ("safeguards", 0, "margin"), ("safeguards", 0, "confidence"))
        for path, wrong in itertools.product(
                amounts, ("-1", "-0.5", "+0.5", "0.50", "00.5", ".5", "1e-1", "NaN", "Infinity",
                          "", " 0.5", "\u0661", 1)):
            with self.subTest(path, wrong=wrong):
                self.assertRefused(replaced(make_plan(), path, wrong))

    def test_impossible_probabilities_are_refused(self) -> None:
        for path, wrong in ((("statistics", "target_power"), "0"),
                            (("statistics", "target_power"), "1.1"),
                            (("safeguards", 0, "confidence"), "0"),
                            (("safeguards", 0, "confidence"), "1"),
                            (("safeguards", 0, "margin"), "1.1")):
            with self.subTest(path, wrong=wrong):
                self.assertRefused(replaced(make_plan(), path, wrong))

    def test_observation_has_exactly_one_null(self) -> None:
        for path in (("limits", "max_mean_delay_ms"), ("economics", "acceptance_forecast"),
                     ("controls", 0, "fault_detected"), ("controls", 0, "alternative_accepted")):
            for wrong in ({"value": None, "reason": None}, {"value": 1, "reason": "why"},
                          {"value": True, "reason": "why"}, {"value": None, "reason": ""},
                          {"value": None}, {"value": "1", "reason": None}):
                with self.subTest(path, wrong=wrong):
                    self.assertRefused(replaced(make_plan(), path, wrong))

    def test_missing_thresholds_stay_visible_in_a_valid_plan(self) -> None:
        for path, value in ((("limits", "max_mean_delay_ms"), unknown()),
                            (("economics", "acceptance_forecast"), unknown()),
                            (("minimum_blocks",), {})):
            with self.subTest(path):
                plan = replaced(make_plan(), path, value)

                self.assertIs(protocol.validate_plan(plan), plan)
                self.assertNotEqual(protocol.plan_digest(plan), protocol.plan_digest(make_plan()))

    def test_calibration_table_is_bound_before_every_later_stage(self) -> None:
        for stage in STAGE_FACTORS:
            with self.subTest(stage):
                plan = make_plan(stage)
                plan["statistics"]["calibration_digest"] = None

                if stage == "calibration":
                    self.assertIs(protocol.validate_plan(plan), plan)
                else:
                    self.assertRefused(plan)

    def test_sizes_ascend_and_fund_every_stratum(self) -> None:
        plan = make_plan()
        sizes = plan["statistics"]["sizes"]
        equal = copy.deepcopy(sizes)
        equal[1]["allocation"] = dict(equal[0]["allocation"])
        for wrong in ([], sizes[::-1], equal, [sizes[0], sizes[0]],
                      [{**sizes[0], "allocation": {}}],
                      [{**sizes[0], "allocation": {"simple": 6, "complex": 6}}],
                      [{**sizes[0], "allocation": {"simple": 0}}],
                      [sizes[0], {**sizes[1], "size_id": sizes[0]["size_id"]}]):
            with self.subTest(wrong):
                self.assertRefused(replaced(plan, ("statistics", "sizes"), wrong))

    def test_every_adverse_case_is_frozen_once(self) -> None:
        plan = make_plan()
        cases = plan["economics"]["adverse"]
        for wrong in ([], *(cases[:index] + cases[index + 1:] for index in range(4)),
                      [*cases, cases[0]], [cases[0], *cases[:3]],
                      [{"kind": "lower_volume", "value": 20}, *cases[1:]],
                      [{"kind": "lower_volume", "value": 0}, *cases[1:]],
                      [*cases[:2], {"kind": "cache_mix", "value": {"simple": "1"}}, cases[3]],
                      [*cases[:2], {"kind": "cache_mix",
                                    "value": {"simple": "0.5", "complex": "0.4"}}, cases[3]]):
            with self.subTest(wrong):
                self.assertRefused(replaced(plan, ("economics", "adverse"), wrong))

    def test_safeguard_freezes_its_method_of_proof(self) -> None:
        for field, wrong in (("multiplicity", "none"), ("look", "repeated"),
                             ("interval_method", "resampling")):
            with self.subTest(field):
                self.assertRefused(replaced(make_plan(), ("safeguards", 0, field), wrong))

    def test_safeguard_needs_a_positive_count_of_units(self) -> None:
        for wrong in (0, -1, True, "20", None):
            with self.subTest(wrong=wrong):
                self.assertRefused(replaced(make_plan(), ("safeguards", 0, "minimum_units"),
                                            wrong))
        plan = replaced(make_plan(), ("safeguards", 0, "minimum_units"), 1)
        self.assertNotEqual(protocol.plan_digest(plan), protocol.plan_digest(make_plan()))

    def test_safeguard_without_a_part_of_its_proof_is_refused(self) -> None:
        for field in ("multiplicity", "look", "interval_method", "minimum_units"):
            with self.subTest(field):
                self.assertRefused(without(make_plan(), ("safeguards", 0, field)))

    def test_text_that_cannot_be_encoded_is_refused(self) -> None:
        for path in (("contrast", "forecast"), ("contrast", "falsifier"),
                     ("economics", "horizon")):
            with self.subTest(path):
                self.assertRefused(replaced(make_plan(), path, "Less \ud800"))

    def test_seed_and_counts_that_cannot_be_written_are_refused(self) -> None:
        for path in (("statistics", "seed"), ("statistics", "draws"), ("revision",),
                     ("limits", "max_attempts"), ("safeguards", 0, "minimum_units"),
                     ("limits", "max_mean_delay_ms", "value")):
            with self.subTest(path):
                self.assertRefused(replaced(make_plan(), path, 10 ** 5000))

    def test_deeply_nested_value_of_a_plan_is_refused(self) -> None:
        for name, plan in (("tasks", make_plan()), ("teams", make_plan(blocks=[team_block(1)]))):
            for path, _ in paths(plan):
                if path:
                    with self.subTest(name, path=path):
                        self.assertRefused(with_nested(plan, path))

    def test_margin_that_allows_every_harm_is_refused(self) -> None:
        for number in (0, 1):
            for margin in ("1", "1.01", "2"):
                with self.subTest(number, margin=margin):
                    self.assertRefused(replaced(make_plan(), ("safeguards", number, "margin"),
                                                margin))
        for margin in ("0", "0.99"):
            with self.subTest(margin):
                plan = replaced(make_plan(), ("safeguards", 0, "margin"), margin)

                self.assertIs(protocol.validate_plan(plan), plan)

    def test_plan_without_safeguards_is_refused(self) -> None:
        self.assertRefused(replaced(make_plan(), ("safeguards",), []))

    def test_authority_and_holdout_are_no_part_of_the_validation(self) -> None:
        plan = make_plan()
        plan["authority"]["expires_at"] = "2000-01-01T00:00:00Z"
        plan["authority"]["operations"] = ["evaluate"]
        plan["holdout"]["prior_uses"] = ["tuning-1"]

        self.assertIs(protocol.validate_plan(plan), plan)


class DigestTest(ProtocolCase):
    def test_digest_has_64_lowercase_hexadecimal_digits(self) -> None:
        self.assertRegex(protocol.plan_digest(make_plan()), r"\A[0-9a-f]{64}\Z")

    def test_digest_of_an_invalid_plan_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            protocol.plan_digest(replaced(make_plan(), ("stage",), "exploration"))

    def test_digest_equals_the_canonical_bytes_of_the_sorted_plan(self) -> None:
        plan = make_plan("single_factor", [task_block(1)])
        for container, name in ((plan, "arms"), (plan, "cells"), (plan, "controls"),
                                (plan["economics"], "adverse"), (plan, "safeguards")):
            container[name].sort(key=canonical)

        self.assertEqual(protocol.plan_digest(plan), hashlib.sha256(canonical(plan)).hexdigest())

    def test_no_single_change_of_a_frozen_value_is_silent(self) -> None:
        for name, plan in (("tasks", make_plan()), ("teams", make_plan(blocks=[team_block(1)]))):
            digest = protocol.plan_digest(plan)
            for path, value in paths(plan):
                if not isinstance(value, (dict, list)):
                    with self.subTest(name, path=path):
                        self.assertVisible(replaced(plan, path, other_value(value)), digest)

    def test_values_that_can_change_alone_change_the_digest(self) -> None:
        plan = make_plan()
        digests = {protocol.plan_digest(plan)}
        edits: list[tuple[tuple[Any, ...], Any]] = [
            (("series_id",), "series-2"), (("project_id",), "project-2"), (("revision",), 2),
            (("frozen_at",), "2030-01-02T00:00:00Z"), (("stage",), "replication"),
            (("environment", "source_digest"), sha("other")),
            (("environment", "installed_digest"), sha("other")),
            (("environment", "snapshots"), ["snapshot-1"]),
            (("arms", 0, "release_digest"), sha("other")),
            (("arms", 2, "release_digest"), sha("other")),
            (("arms", 2, "mandatory_inputs_digest"), sha("other")),
            (("arms", 2, "factors", REVIEWER), "effort-z"), (("contrast", "effect"), "4"),
            (("contrast", "forecast"), "Other"), (("contrast", "falsifier"), "Other"),
            (("contrast", "basis"), "basis-2"), (("contrast", "unit"), "unit-2"),
            (("contrast", "main_role"), "planner"), (("cells", 0, "difficulty"), "band-2"),
            (("cells", 0, "cache"), "repeated"), (("minimum_blocks", "simple"), 1),
            (("blocks", 0, "units", 0, "tasks", 0, "input_digest"), sha("other")),
            (("repetitions",), 2), (("controls", 0, "fault_detected"), known(False)),
            (("statistics", "seed"), 8), (("statistics", "draws"), 9),
            (("statistics", "simulations"), 11), (("statistics", "target_power"), "0.7"),
            (("statistics", "calibration_digest"), sha("other")),
            (("economics", "risk_reserve"), "1"), (("economics", "horizon"), "Other"),
            (("economics", "acceptance_forecast"), known(30)),
            (("economics", "adverse", 0, "value"), 6), (("safeguards", 0, "margin"), "0.02"),
            (("safeguards", 0, "hard"), False), (("safeguards", 0, "claim"), "comparative"),
            (("limits", "budget"), "101"), (("limits", "max_attempts"), 4),
            (("limits", "max_mean_delay_ms"), known(501)), (("follow_up", "duration_ms"), 999),
            (("holdout", "family"), "family-2"), (("holdout", "prior_uses"), ["tuning-1"]),
            (("authority", "digest"), sha("other")), (("authority", "budget"), "51"),
            (("authority", "expires_at"), "2030-02-02T00:00:00Z")]
        for path, value in edits:
            digests.add(protocol.plan_digest(replaced(plan, path, value)))

        self.assertEqual(len(digests), len(edits) + 1)

    def test_repeated_member_of_a_list_is_refused(self) -> None:
        for name, plan in (("tasks", make_plan()), ("teams", make_plan(blocks=[team_block(1)]))):
            plan["holdout"]["prior_uses"] = ["tuning-1"]
            for path, value in paths(plan):
                if isinstance(value, list) and value:
                    with self.subTest(name, path=path):
                        self.assertRefused(replaced(plan, path, [*value, value[0]]))

    def test_dropped_member_of_a_list_is_never_silent(self) -> None:
        plan = make_plan(blocks=[task_block(number, "simple", "complex")
                                 for number in range(1, 4)])
        digest = protocol.plan_digest(plan)
        for path, value in paths(plan):
            if isinstance(value, list) and value:
                with self.subTest(path):
                    self.assertVisible(replaced(plan, path, value[1:]), digest)


class FrozenContentTest(ProtocolCase):
    """Every revision of a series has one frozen content, whatever its number and authority."""

    def setUp(self) -> None:
        super().setUp()
        self.assertTrue(hasattr(protocol, "frozen_digest"), "frozen_digest does not exist")

    def test_digest_leaves_out_only_the_revision_and_the_authority(self) -> None:
        plan = make_plan("single_factor", [task_block(1)])
        for container, name in ((plan, "arms"), (plan, "cells"), (plan, "controls"),
                                (plan["economics"], "adverse"), (plan, "safeguards")):
            container[name].sort(key=canonical)
        content = {name: value for name, value in plan.items()
                   if name not in ("revision", "authority")}

        self.assertEqual(protocol.frozen_digest(plan),
                         hashlib.sha256(canonical(content)).hexdigest())

    def test_another_revision_or_authority_keeps_the_digest(self) -> None:
        plan = make_plan()
        digest = protocol.frozen_digest(plan)
        for path, value in ((("revision",), 2), (("authority", "authority_id"), "authority-2"),
                            (("authority", "digest"), sha("other")),
                            (("authority", "operations"), ["evaluate"]),
                            (("authority", "budget"), "51"),
                            (("authority", "expires_at"), "2030-03-01T00:00:00Z")):
            with self.subTest(path):
                self.assertEqual(protocol.frozen_digest(replaced(plan, path, value)), digest)

    def test_no_other_change_is_silent(self) -> None:
        for name, plan in (("tasks", make_plan()), ("teams", make_plan(blocks=[team_block(1)]))):
            digest, valid = protocol.frozen_digest(plan), 0
            for path, value in paths(plan):
                if isinstance(value, (dict, list)) or path[0] in ("revision", "authority"):
                    continue
                with self.subTest(name, path=path):
                    try:
                        other = protocol.frozen_digest(replaced(plan, path, other_value(value)))
                    except ValueError:
                        continue
                    valid += 1
                    self.assertNotEqual(other, digest)
            self.assertGreater(valid, 30)

    def test_order_of_a_list_and_notation_of_the_time_have_no_meaning(self) -> None:
        plan = make_plan()
        digest = protocol.frozen_digest(plan)
        self.assertEqual(protocol.frozen_digest(shuffled(plan)), digest)
        for moment, equal in (("2030-01-01T00:00:00.0Z", True), ("2030-01-01T00:00:00.000Z", True),
                              ("2030-01-01T00:00:00.001Z", False), ("2030-01-01T00:00:01Z", False)):
            with self.subTest(moment):
                other = protocol.frozen_digest(replaced(plan, ("frozen_at",), moment))
                self.assertEqual(other == digest, equal)
        fine, long = (protocol.frozen_digest(replaced(plan, ("frozen_at",), moment))
                      for moment in ("2030-01-01T00:00:00.5Z", "2030-01-01T00:00:00.500Z"))
        self.assertEqual(fine, long)

    def test_invalid_plan_is_refused_and_a_valid_one_is_unchanged(self) -> None:
        for path, value in ((("stage",), "exploration"), (("authority", "budget"), "-1"),
                            (("revision",), 0), (("frozen_at",), "2030-01-01")):
            with self.subTest(path), self.assertRaises(ValueError):
                protocol.frozen_digest(replaced(make_plan(), path, value))
        for value in (None, [], "plan", {}):
            with self.subTest(value), self.assertRaises(ValueError):
                protocol.frozen_digest(value)
        plan = make_plan()
        protocol.frozen_digest(plan)
        self.assertEqual(plan, make_plan())


class FactorTest(ProtocolCase):
    def test_one_factor_is_valid_as_single_trial_and_as_release_contrast(self) -> None:
        for stage in ("single_factor", "confirmatory", "replication"):
            with self.subTest(stage):
                plan = make_plan(stage)

                self.assertEqual(plan["contrast"]["treatment_factors"], [REVIEWER])
                self.assertIs(protocol.validate_plan(plan), plan)

    def test_undeclared_difference_is_refused(self) -> None:
        for change in ({"model": "model-y"}, {"effort": "effort-h"}, {"reading_mode": "targeted"},
                       {"factors": {REVIEWER: "changed", "handoff:notes": "short"}},
                       {"factors": {REVIEWER: "changed"}},
                       {"factors": {REVIEWER: "changed", "handoff:notes": "long",
                                    "boundary:tools": "on"}}):
            with self.subTest(change):
                plan = make_plan("single_factor")
                arm_of(plan, "arm-c").update(change)

                self.assertRefused(plan, "factor_undeclared")

    def test_listed_name_without_a_difference_is_refused(self) -> None:
        for name in ("effort", "handoff:notes", "model", "reading_mode"):
            with self.subTest(name):
                plan = make_plan()
                plan["contrast"]["treatment_factors"] = sorted([REVIEWER, name])

                self.assertRefused(plan, "factor_unchanged")

    def test_number_of_names_follows_the_stage(self) -> None:
        for stage, one_valid, two_valid in (("single_factor", True, False),
                                            ("interaction", False, True), ("joint", False, True),
                                            ("confirmatory", True, True),
                                            ("replication", True, True)):
            for names, valid in (([REVIEWER], one_valid),
                                 ([REVIEWER, "handoff:notes"], two_valid)):
                with self.subTest(stage, names=names):
                    plan = make_plan(stage)
                    plan["contrast"]["treatment_factors"] = names
                    arm_of(plan, "arm-c")["factors"] = {
                        REVIEWER: "changed",
                        "handoff:notes": "changed" if len(names) == 2 else "long"}

                    if valid:
                        self.assertIs(protocol.validate_plan(plan), plan)
                    else:
                        self.assertRefused(plan)

    def test_comparison_without_any_factor_is_only_a_calibration(self) -> None:
        for stage in STAGE_FACTORS:
            with self.subTest(stage):
                plan = make_plan(stage)
                plan["contrast"]["treatment_factors"] = []
                for arm in plan["arms"]:
                    arm["factors"] = {}

                if stage == "calibration":
                    self.assertIs(protocol.validate_plan(plan), plan)
                else:
                    self.assertRefused(plan)

    def test_different_permissions_are_refused_and_never_a_factor(self) -> None:
        for listed in (False, True):
            with self.subTest(listed=listed):
                plan = make_plan("single_factor")
                arm_of(plan, "arm-c")["permissions"] = ["read"]
                if listed:
                    plan["contrast"]["treatment_factors"] = ["permissions"]
                    arm_of(plan, "arm-c")["factors"] = dict(arm_of(plan, "arm-a")["factors"])

                self.assertRefused(plan)

    def test_order_of_permissions_is_no_difference(self) -> None:
        plan = make_plan()
        arm_of(plan, "arm-c")["permissions"].reverse()

        self.assertIs(protocol.validate_plan(plan), plan)

    def test_model_of_the_main_role_has_the_plain_name(self) -> None:
        plan = make_plan("single_factor")
        plan["contrast"]["treatment_factors"] = ["model"]
        arm_of(plan, "arm-c").update(model="model-y",
                                     factors=dict(arm_of(plan, "arm-a")["factors"]))
        for cell in plan["cells"]:
            cell["model"] = None

        self.assertIs(protocol.validate_plan(plan), plan)

    def test_setting_of_the_main_role_has_no_second_name(self) -> None:
        for name in ("model:implementer", "effort:implementer"):
            for listed in (True, False):
                with self.subTest(name, listed=listed):
                    plan = make_plan("single_factor")
                    for arm in plan["arms"]:
                        arm["factors"][name] = "same"
                    if listed:
                        arm_of(plan, "arm-c")["factors"] = {
                            **arm_of(plan, "arm-a")["factors"], name: "changed"}
                        plan["contrast"]["treatment_factors"] = [name]

                    self.assertRefused(plan, "factor_name_invalid")

    def test_name_of_an_arm_field_or_of_no_role_is_no_key_of_the_settings(self) -> None:
        for name in ("model", "effort", "reading_mode", "permissions", "mandatory_inputs_digest",
                     "release_digest", "model:", "effort:"):
            with self.subTest(name):
                plan = make_plan("single_factor")
                for arm in plan["arms"]:
                    arm["factors"][name] = "same"

                self.assertRefused(plan, "factor_name_invalid")

    def test_field_of_a_cell_is_no_name_of_a_setting(self) -> None:
        fields = ("task_class", "cache", "source_family", "difficulty", "load_band")
        for field, suffix, listed in itertools.product(fields, ("", ":reviewer", ":"),
                                                       (True, False)):
            name = field + suffix
            with self.subTest(name, listed=listed):
                plan = make_plan()
                if listed:
                    plan["contrast"]["treatment_factors"] = [name]
                for arm in plan["arms"]:
                    arm["factors"] = {name: "cold"}
                    if not listed:
                        arm["factors"][REVIEWER] = "effort-m"
                arm_of(plan, "arm-c")["factors"][name if listed else REVIEWER] = "repeated"

                self.assertRefused(plan, "factor_name_invalid")

    def test_name_that_only_mentions_a_field_of_a_cell_is_valid(self) -> None:
        for name in ("boundary:cache", "handoff:difficulty"):
            with self.subTest(name):
                plan = make_plan()
                for arm in plan["arms"]:
                    arm["factors"][name] = "same"

                self.assertIs(protocol.validate_plan(plan), plan)

    def test_factor_that_an_arm_does_not_have_is_refused(self) -> None:
        for names in (["boundary:tools"], ["release_digest"], ["mandatory_inputs_digest"]):
            with self.subTest(names):
                plan = make_plan("single_factor")
                plan["contrast"]["treatment_factors"] = names

                self.assertRefused(plan, "factor_name_invalid")
        plan = make_plan()
        del arm_of(plan, "arm-b")["factors"][REVIEWER]

        self.assertRefused(plan, "factor_name_invalid")

    def test_factor_list_is_sorted_without_repetition(self) -> None:
        for names in (["handoff:notes", REVIEWER], [REVIEWER, REVIEWER, "handoff:notes"]):
            with self.subTest(names):
                plan = make_plan("joint")
                plan["contrast"]["treatment_factors"] = names

                self.assertRefused(plan)

    def test_shadow_and_ordinary_repeat_work_like_the_control(self) -> None:
        for stage, change in itertools.product(
                ("confirmatory", "calibration"),
                ({"effort": "effort-h"},
                 {"factors": {REVIEWER: "changed", "handoff:notes": "long"}},
                 {"factors": {REVIEWER: "effort-m", "handoff:notes": "short"}})):
            with self.subTest(stage, change=change):
                plan = make_plan(stage)
                arm_of(plan, "arm-b").update(change)

                self.assertRefused(plan)

    def test_diagnostic_arm_may_differ_in_other_settings(self) -> None:
        plan = reading_plan()
        arm_of(plan, "arm-b")["factors"][REVIEWER] = "effort-h"

        self.assertIs(protocol.validate_plan(plan), plan)

    def test_another_release_is_no_factor(self) -> None:
        plan = make_plan()

        self.assertEqual(len({arm["release_digest"] for arm in plan["arms"]}), 3)
        self.assertIs(protocol.validate_plan(plan), plan)

    def test_each_stage_has_its_arms(self) -> None:
        extra = make_arm("arm-d", "shadow")
        for stage in ("calibration", "confirmatory", "replication"):
            plan = make_plan(stage)
            for name, arms in (("extra", [*plan["arms"], extra]), ("fewer", plan["arms"][:-1]),
                               ("no control", plan["arms"][1:])):
                with self.subTest(stage, case=name):
                    wrong = copy.deepcopy(plan)
                    wrong["arms"] = copy.deepcopy(arms)
                    wrong["contrast"]["required_arms"] = [arm["arm_id"] for arm in arms]

                    self.assertRefused(wrong)

    def test_release_contrast_without_a_shadow_is_refused(self) -> None:
        for stage in ("confirmatory", "replication"):
            with self.subTest(stage):
                plan = make_plan(stage)
                del plan["arms"][1]
                plan["contrast"]["required_arms"] = ["arm-a", "arm-c"]

                self.assertRefused(plan)

    def test_required_arms_are_the_defined_arms(self) -> None:
        for wrong in ([], ["arm-a", "arm-c"], ["arm-a", "arm-b", "arm-c", "arm-d"]):
            with self.subTest(wrong):
                self.assertRefused(replaced(make_plan(), ("contrast", "required_arms"), wrong))
                self.assertRefused(replaced(reading_plan(), ("contrast", "required_arms"), wrong))

    def test_contrast_names_the_control_and_the_candidate(self) -> None:
        for field, wrong in (("control", "arm-b"), ("control", "arm-c"), ("control", "arm-d"),
                             ("candidate", "arm-a"), ("candidate", "arm-b"),
                             ("candidate", "arm-d"), ("look", "double"), ("forecast", " ")):
            with self.subTest(field, wrong=wrong):
                self.assertRefused(replaced(make_plan(), ("contrast", field), wrong))

    def test_calibration_compares_the_control_with_its_repeat(self) -> None:
        self.assertRefused(replaced(make_plan("calibration"), ("contrast", "candidate"), "arm-a"))

    def test_two_arms_with_one_identifier_are_refused(self) -> None:
        plan = reading_plan()
        plan["arms"][1]["arm_id"] = "arm-c"
        plan["contrast"]["required_arms"] = ["arm-a", "arm-c"]

        self.assertRefused(plan)

    def test_setting_without_a_valid_name_is_refused(self) -> None:
        for name in ("", "boundary: tools"):
            with self.subTest(name):
                plan = make_plan()
                for arm in plan["arms"]:
                    arm["factors"][name] = "same"

                self.assertRefused(plan)

    def test_second_control_is_refused(self) -> None:
        plan = reading_plan()
        arm_of(plan, "arm-b").update(role="control", reading_mode="full")

        self.assertRefused(plan)


class CellTest(ProtocolCase):
    def test_weights_are_positive_canonical_and_sum_to_one(self) -> None:
        for first, second in (("0.9", "0.1"), ("9/10", "1/10"), ("1/3", "2/3")):
            with self.subTest(first):
                plan = make_plan()
                plan["cells"][0]["weight"], plan["cells"][1]["weight"] = first, second

                self.assertIs(protocol.validate_plan(plan), plan)
        for first, second in (("1", "0"), ("1", "0/1"), ("0.9", "0.2"), ("0.9", "0.09"),
                              ("2/4", "1/2"), ("1.1", "-0.1"), ("1/2", "0.50"), ("1/0", "0.1"),
                              ("1/3", "0.6666666666666667"), ("01/2", "0.5"), ("1/2/1", "0.5")):
            with self.subTest(first, second=second):
                plan = make_plan()
                plan["cells"][0]["weight"], plan["cells"][1]["weight"] = first, second

                self.assertRefused(plan)

    def test_model_leaves_the_key_when_a_model_is_a_factor(self) -> None:
        for name in ("model", "model:reviewer"):
            plan = make_plan("single_factor")
            for arm in plan["arms"]:
                arm["factors"] = {"model:reviewer": "model-x"}
            candidate = arm_of(plan, "arm-c")
            (candidate if name == "model" else candidate["factors"])[name] = "model-y"
            plan["contrast"]["treatment_factors"] = [name]
            with self.subTest(name, model="kept"):
                self.assertRefused(plan)
            for cell in plan["cells"]:
                cell["model"] = None
            with self.subTest(name, model="null"):
                self.assertIs(protocol.validate_plan(plan), plan)

    def test_every_other_field_of_the_key_has_a_value(self) -> None:
        for field in ("task_class", "cache", "source_family", "difficulty", "model", "load_band"):
            with self.subTest(field):
                self.assertRefused(replaced(make_plan(), ("cells", 0, field), None))

    def test_key_holds_the_assigned_model_and_cache(self) -> None:
        for field, wrong in (("model", "model-y"), ("cache", "unknown"), ("cache", "warm")):
            with self.subTest(field, wrong=wrong):
                self.assertRefused(replaced(make_plan(), ("cells", 0, field), wrong))

    def test_two_cells_with_one_key_are_refused(self) -> None:
        self.assertRefused(replaced(make_plan(), ("cells", 1, "task_class"), "simple"))

    def test_two_keys_with_one_cell_identifier_are_refused(self) -> None:
        plan = replaced(make_plan(), ("cells", 1, "cell_id"), "simple")
        plan["economics"]["adverse"][2]["value"] = {"simple": "1"}

        self.assertRefused(plan)

    def test_cell_identifier_with_the_separator_of_strata_is_refused(self) -> None:
        def renamed(cell_id: str, blocks: list[Json] | None = None) -> Json:
            plan = make_plan(blocks=blocks)
            plan["cells"][1]["cell_id"] = cell_id
            plan["economics"]["adverse"][2]["value"] = {"simple": "0.5", cell_id: "0.5"}
            return plan

        valid = renamed("a-b", [task_block(1, "a-b")])
        self.assertIs(protocol.validate_plan(valid), valid)
        for cell_id in ("a+b", "simple+complex", "+", "a+"):
            for used in (False, True):
                with self.subTest(cell_id, used=used):
                    self.assertRefused(renamed(cell_id,
                                               [task_block(1, cell_id)] if used else None))


class BlockTest(ProtocolCase):
    def test_empty_population_is_refused(self) -> None:
        for path in (("blocks",), ("blocks", 0, "units"), ("blocks", 0, "units", 0, "tasks"),
                     ("cells",), ("arms",)):
            with self.subTest(path):
                self.assertRefused(replaced(make_plan(), path, []))

    def test_task_unit_needs_isolation_and_receives_every_arm(self) -> None:
        self.assertRefused(replaced(make_plan(), ("blocks", 0, "isolation_evidence"), None))
        self.assertRefused(replaced(make_plan(), ("blocks", 0, "units", 0, "arm"), "arm-a"))

    def test_team_and_project_units_receive_one_arm_each(self) -> None:
        for unit in ("team", "project"):
            with self.subTest(unit):
                plan = make_plan(blocks=[team_block(1)])
                plan["blocks"][0]["unit"] = unit

                self.assertIs(protocol.validate_plan(plan), plan)
                self.assertRefused(replaced(plan, ("blocks", 0, "units", 0, "arm"), None))
                self.assertRefused(replaced(plan, ("blocks", 0, "units", 0, "arm"), "arm-d"))

    def test_team_block_without_one_arm_is_refused(self) -> None:
        for arms in itertools.combinations(("arm-a", "arm-b", "arm-c"), 2):
            with self.subTest(arms):
                self.assertRefused(make_plan(blocks=[team_block(1), team_block(2, arms)]))

    def test_one_task_belongs_to_one_block(self) -> None:
        blocks = [task_block(1), task_block(2)]
        blocks[1]["units"][0]["tasks"] = [make_task("task-1-simple")]
        self.assertRefused(make_plan(blocks=blocks))
        blocks[1]["units"][0]["tasks"][0]["input_digest"] = sha("another input")
        self.assertRefused(make_plan(blocks=blocks))

    def test_repeated_assignment_of_a_block_is_refused(self) -> None:
        shared = task_block(1, "simple", "complex")
        shared["units"][1]["tasks"] = [make_task("task-1-simple")]
        teams = team_block(1)
        teams["units"].append({**copy.deepcopy(teams["units"][0]), "unit_id": "team-1-more"})
        for name, block in (("task", shared), ("team", teams)):
            with self.subTest(name):
                self.assertRefused(make_plan(blocks=[block]))

    def test_matched_task_has_one_input_and_one_cell(self) -> None:
        for field, value in (("input_digest", sha("another input")), ("cell_id", "complex")):
            with self.subTest(field):
                block = team_block(1)
                block["units"][1]["tasks"][0][field] = value

                self.assertRefused(make_plan(blocks=[block]))

    def test_arms_of_a_team_block_cover_the_same_cells(self) -> None:
        for unit in ("team", "project"):
            with self.subTest(unit):
                block = {**team_block(1), "unit": unit}
                block["units"][1]["tasks"] = [make_task("task-other", "complex")]
                self.assertRefused(make_plan(blocks=[block]))

                for number, team in enumerate(block["units"]):
                    team["tasks"] = [make_task(f"task-{number}-a"),
                                     make_task(f"task-{number}-b", "complex")]
                plan = make_plan(blocks=[block])
                self.assertIs(protocol.validate_plan(plan), plan)

    def test_repeated_block_or_unit_is_refused(self) -> None:
        for field in ("block_id", "unit_id"):
            with self.subTest(field):
                blocks = [task_block(1), task_block(2)]
                if field == "block_id":
                    blocks[1]["block_id"] = "block-1"
                else:
                    blocks[1]["units"][0]["unit_id"] = "unit-1-simple"

                self.assertRefused(make_plan(blocks=blocks))

    def test_undefined_cell_or_stratum_is_refused(self) -> None:
        self.assertRefused(replaced(make_plan(), ("blocks", 0, "units", 0, "tasks", 0, "cell_id"),
                                    "unlisted"))
        self.assertRefused(replaced(make_plan(), ("minimum_blocks", "complex"), 1))
        self.assertRefused(replaced(make_plan(), ("minimum_blocks", "simple"), 0))


class ControlTest(ProtocolCase):
    def test_four_working_controls_pass(self) -> None:
        result = protocol.check_controls(make_plan())

        self.assertEqual(result["gate"], PASSED)
        self.assertEqual(result["controls"],
                         [{"class": name, "control_id": f"control-{name}", "reasons": []}
                          for name in CLASSES])

    def test_unreliable_control_of_each_class_blocks_with_its_identifier(self) -> None:
        cases = (({"fault_detected": known(False)}, "fault_missed"),
                 ({"alternative_accepted": known(False)}, "alternative_rejected"),
                 ({"fault_detected": unknown()}, "control_unknown"),
                 ({"alternative_accepted": unknown()}, "control_unknown"))
        for (index, name), (change, reason) in itertools.product(enumerate(CLASSES), cases):
            with self.subTest(name, change=change):
                plan = make_plan()
                plan["controls"][index].update(change)

                result = protocol.check_controls(plan)

                self.assertEqual(result["gate"], failed(reason))
                self.assertEqual([row for row in result["controls"] if row["reasons"]],
                                 [{"class": name, "control_id": f"control-{name}",
                                   "reasons": [reason]}])

    def test_absent_class_blocks_with_its_name(self) -> None:
        for index, name in enumerate(CLASSES):
            with self.subTest(name):
                plan = make_plan()
                del plan["controls"][index]

                result = protocol.check_controls(plan)

                self.assertEqual(result["gate"], failed("control_missing"))
                self.assertIn({"class": name, "control_id": None, "reasons": ["control_missing"]},
                              result["controls"])
        self.assertEqual(protocol.check_controls(replaced(make_plan(), ("controls",), []))["gate"],
                         failed("control_missing"))

    def test_working_second_control_does_not_hide_a_failed_one(self) -> None:
        plan = make_plan()
        plan["controls"].append(make_control("repair", control_id="control-second",
                                             fault_detected=known(False),
                                             alternative_accepted=unknown()))

        result = protocol.check_controls(plan)

        self.assertEqual(result["gate"], failed("fault_missed", "control_unknown"))
        self.assertIn({"class": "repair", "control_id": "control-second",
                       "reasons": ["fault_missed", "control_unknown"]}, result["controls"])

    def test_control_without_a_real_difference_is_refused(self) -> None:
        plan = make_plan()
        plan["controls"][0]["alternative_digest"] = plan["controls"][0]["fault_digest"]

        self.assertRefused(plan)
        self.assertRefused(replaced(make_plan(), ("controls", 0, "class"), "another"))


class RegisterTest(ProtocolCase):
    FIELDS = {"assignment_id", "result_id", "series_id", "project_id", "task_id", "input_digest",
              "arm_id", "repetition", "block_id", "unit_id", "cell_id", "stratum_id", "position",
              "repeat_of"}

    def test_register_binds_the_plan(self) -> None:
        plan = make_plan()

        register = protocol.build_register(plan)

        self.assertEqual({key: value for key, value in register.items() if key != "rows"},
                         {"schema_version": 1, "kind": "economics_register",
                          "series_id": "series-1", "project_id": "project-1",
                          "plan_digest": protocol.plan_digest(plan)})
        self.assertEqual(len(register["rows"]), 18)
        for row in register["rows"]:
            self.assertEqual(set(row), self.FIELDS)
            self.assertIsNone(row["repeat_of"])

    def test_register_has_one_row_for_each_key(self) -> None:
        plan = make_plan(blocks=[task_block(1, "simple", "complex"), task_block(2)])
        plan["repetitions"] = 2

        rows = protocol.build_register(plan)["rows"]

        expected = Counter((task, arm, repetition)
                           for task in ("task-1-simple", "task-1-complex", "task-2-simple")
                           for arm in ("arm-a", "arm-b", "arm-c") for repetition in (1, 2))
        self.assertEqual(Counter((row["task_id"], row["arm_id"], row["repetition"])
                                 for row in rows), expected)
        self.assertEqual(len({row["assignment_id"] for row in rows}), 18)
        self.assertEqual(len({row["result_id"] for row in rows}), 18)

    def test_identifiers_derive_from_the_canonical_key(self) -> None:
        names = ("series_id", "project_id", "task_id", "input_digest", "arm_id", "repetition")
        for row in protocol.build_register(make_plan())["rows"]:
            key = canonical({name: row[name] for name in names})
            for field, prefix, purpose in (("assignment_id", "a-", b"assignment:"),
                                           ("result_id", "r-", b"result:")):
                self.assertEqual(row[field],
                                 prefix + hashlib.sha256(purpose + key).hexdigest()[:32])

    def test_recorded_identifiers_of_one_assignment(self) -> None:
        rows = protocol.build_register(make_plan())["rows"]

        row = next(row for row in rows
                   if (row["task_id"], row["arm_id"]) == ("task-1-simple", "arm-a"))

        self.assertEqual((row["assignment_id"], row["result_id"]),
                         ("a-553be935df62b78ca9c232c6a7a36469",
                          "r-fe45e6b5b36832e7e2ecad3562e5acc1"))

    def test_block_stratum_is_the_sorted_set_of_its_cells(self) -> None:
        plan = make_plan(blocks=[task_block(1, "simple", "complex"), task_block(2),
                                 task_block(3, "complex")])

        rows = protocol.build_register(plan)["rows"]

        self.assertEqual({(row["block_id"], row["stratum_id"]) for row in rows},
                         {("block-1", "complex+simple"), ("block-2", "simple"),
                          ("block-3", "complex")})
        self.assertEqual({row["cell_id"] for row in rows if row["block_id"] == "block-1"},
                         {"complex", "simple"})

    def test_team_unit_has_rows_only_for_its_arm(self) -> None:
        rows = protocol.build_register(make_plan(blocks=[team_block(1)]))["rows"]

        self.assertEqual(sorted((row["unit_id"], row["arm_id"], row["task_id"]) for row in rows),
                         [(f"team-1-{arm}", arm, "task-1")
                          for arm in ("arm-a", "arm-b", "arm-c")])

    def test_later_revision_keeps_the_identifiers_and_shows_the_change(self) -> None:
        first = protocol.build_register(make_plan())
        plan = make_plan()
        plan.update(revision=2)
        plan["limits"]["budget"] = "90"

        second = protocol.build_register(plan)

        self.assertEqual(second["rows"], first["rows"])
        self.assertNotEqual(second["plan_digest"], first["plan_digest"])

    def test_each_part_of_the_key_changes_both_identifiers(self) -> None:
        def identifiers(plan: Json) -> set[str]:
            return {row[name] for row in protocol.build_register(plan)["rows"]
                    for name in ("assignment_id", "result_id")
                    if row["block_id"] == "block-1"}

        original = identifiers(make_plan())
        for path, value in ((("series_id",), "series-2"), (("project_id",), "project-2"),
                            (("blocks", 0, "units", 0, "tasks", 0, "task_id"), "task-new"),
                            (("blocks", 0, "units", 0, "tasks", 0, "input_digest"), sha("new"))):
            with self.subTest(path):
                self.assertFalse(original & identifiers(replaced(make_plan(), path, value)))

    def test_invalid_plan_has_no_register(self) -> None:
        with self.assertRaises(ValueError):
            protocol.build_register(replaced(make_plan(), ("blocks",), []))


class OrderTest(ProtocolCase):
    @staticmethod
    def expected_orders(seed: int, blocks: list[str], arms: tuple[str, ...]) -> dict[str, Any]:
        """Derive the orders directly from the recorded rule."""
        ranked = sorted(blocks, key=lambda block: (sha(f"{seed}:order:{block}"), block))
        orders = sorted(itertools.permutations(arms))
        return {block: orders[index % len(orders)] for index, block in enumerate(ranked)}

    @staticmethod
    def register_orders(plan: Json) -> dict[str, Any]:
        rows = sorted(protocol.build_register(plan)["rows"], key=lambda row: row["position"])
        orders: dict[str, Any] = {}
        for row in rows:
            orders[row["block_id"]] = (*orders.get(row["block_id"], ()), row["arm_id"])
        return orders

    def test_six_blocks_use_each_order_of_three_reading_modes_once(self) -> None:
        plan = reading_plan()

        result = protocol.check_order(plan)

        self.assertEqual(result["gate"], PASSED)
        self.assertEqual(result["uses"],
                         [{"stratum_id": "simple", "arm_ids": list(order), "count": 1}
                          for order in itertools.permutations(("arm-a", "arm-b", "arm-c"))])
        self.assertEqual(sorted(self.register_orders(plan).values()),
                         sorted(itertools.permutations(("arm-a", "arm-b", "arm-c"))))

    def test_five_blocks_are_unbalanced(self) -> None:
        result = protocol.check_order(reading_plan(5))

        self.assertEqual(result["gate"], failed("order_unbalanced"))
        self.assertEqual(sorted(use["count"] for use in result["uses"]), [0, 1, 1, 1, 1, 1])

    def test_seven_blocks_are_balanced_within_one_use(self) -> None:
        result = protocol.check_order(reading_plan(7))

        self.assertEqual(result["gate"], PASSED)
        self.assertEqual(sorted(use["count"] for use in result["uses"]), [1, 1, 1, 1, 1, 2])

    def test_strata_are_balanced_separately(self) -> None:
        blocks = [task_block(number, "simple" if number <= 6 else "complex")
                  for number in range(1, 12)]

        result = protocol.check_order(make_plan(blocks=blocks))

        counts: Counter[str] = Counter()
        for use in result["uses"]:
            counts[use["stratum_id"]] += use["count"]
        self.assertEqual(result["gate"], failed("order_unbalanced"))
        self.assertEqual(counts, {"simple": 6, "complex": 5})
        blocks.append(task_block(12, "complex"))
        self.assertEqual(protocol.check_order(make_plan(blocks=blocks))["gate"], PASSED)

    def test_two_arms_need_two_blocks(self) -> None:
        for count, gate in ((1, failed("order_unbalanced")), (2, PASSED), (3, PASSED)):
            with self.subTest(count):
                plan = make_plan("single_factor",
                                 [task_block(number) for number in range(1, count + 1)])

                self.assertEqual(protocol.check_order(plan)["gate"], gate)

    def test_positions_follow_the_seeded_rank_of_the_blocks(self) -> None:
        for seed in (0, 7, 8):
            with self.subTest(seed):
                plan = make_plan(blocks=[task_block(number) for number in range(1, 9)])
                plan["statistics"]["seed"] = seed

                self.assertEqual(self.register_orders(plan),
                                 self.expected_orders(seed, [f"block-{number}"
                                                             for number in range(1, 9)],
                                                      ("arm-a", "arm-b", "arm-c")))

    def test_another_seed_changes_the_register(self) -> None:
        plan = make_plan()
        other = replaced(plan, ("statistics", "seed"), 8)

        self.assertNotEqual(self.register_orders(plan), self.register_orders(other))

    def test_positions_count_from_zero_and_are_equal_in_all_repetitions(self) -> None:
        plan = make_plan()
        plan["repetitions"] = 2

        rows = protocol.build_register(plan)["rows"]

        self.assertEqual({row["position"] for row in rows}, {0, 1, 2})
        self.assertEqual(len({(row["task_id"], row["arm_id"], row["position"]) for row in rows}),
                         18)


class ReadingModeTest(ProtocolCase):
    def test_equal_inputs_and_full_ordinary_reading_pass(self) -> None:
        result = protocol.check_reading_modes(reading_plan())

        self.assertEqual(result, {"gate": PASSED,
                                  "modes": {"arm-a": "full", "arm-b": "preset_sections",
                                            "arm-c": "targeted"}})

    def test_other_mandatory_inputs_of_any_arm_block(self) -> None:
        for index in range(3):
            with self.subTest(index):
                plan = replaced(reading_plan(), ("arms", index, "mandatory_inputs_digest"),
                                sha("other"))

                self.assertEqual(protocol.check_reading_modes(plan)["gate"],
                                 failed("mandatory_inputs_differ"))

    def test_another_ordinary_practice_needs_its_own_control(self) -> None:
        plan = reading_plan()
        for control, candidate, gate in (
                ("ordinary", "targeted", PASSED), ("full", "targeted", PASSED),
                ("preset_sections", "targeted", failed("ordinary_control_missing")),
                ("targeted", "full", failed("ordinary_control_missing")),
                ("full", "ordinary", failed("ordinary_control_missing"))):
            with self.subTest(control, candidate=candidate):
                arm_of(plan, "arm-a")["reading_mode"] = control
                arm_of(plan, "arm-c")["reading_mode"] = candidate

                self.assertEqual(protocol.check_reading_modes(plan)["gate"], gate)

    def test_ordinary_practice_as_a_diagnostic_arm_is_no_control(self) -> None:
        plan = reading_plan()
        arm_of(plan, "arm-b")["reading_mode"] = "ordinary"

        self.assertEqual(protocol.check_reading_modes(plan)["gate"],
                         failed("ordinary_control_missing"))

    def test_both_reasons_are_reported(self) -> None:
        plan = reading_plan()
        arm_of(plan, "arm-a").update(reading_mode="preset_sections",
                                     mandatory_inputs_digest=sha("other"))

        self.assertEqual(protocol.check_reading_modes(plan)["gate"],
                         failed("mandatory_inputs_differ", "ordinary_control_missing"))

    def test_other_settings_of_a_reviewer_do_not_matter(self) -> None:
        plan = make_plan()
        for arm_id in ("arm-a", "arm-b"):
            arm_of(plan, arm_id)["factors"][REVIEWER] = "effort-unusual"

        self.assertEqual(protocol.check_reading_modes(plan)["gate"], PASSED)


def observed(plan: Json) -> list[Json]:
    """Observe exactly what the plan assigned."""
    modes = {arm["arm_id"]: arm["reading_mode"] for arm in plan["arms"]}
    caches = {cell["cell_id"]: cell["cache"] for cell in plan["cells"]}
    return [{"assignment_id": row["assignment_id"], "cache": known(caches[row["cell_id"]]),
             "reading_mode": known(modes[row["arm_id"]]), "position": known(row["position"])}
            for row in protocol.build_register(plan)["rows"]]


def accept(record: Json) -> bool:
    return True


def refuse(record: Json) -> bool:
    return False


def repeat_request(plan: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "economics_repeat_request",
            "plan_digest": protocol.plan_digest(plan), "block_id": "block-1", "cause": "external",
            "evidence_digest": sha("disruption"), "cost": known("10"), "spent": known("40"),
            "requested_at": "2030-01-15T00:00:00Z", **changes}


class ExposureTest(ProtocolCase):
    def classify(self, plan: Json, rows: list[Json], repeats: Any = ()) -> Json:
        """Classify and require that no assignment left the population or its arm."""
        result = protocol.classify_exposure(plan, rows, repeats)
        listed = [name for group in result["groups"].values() for name in group]
        assigned = {row["assignment_id"]: row["arm_id"] for row in result["rows"]}
        planned = [*protocol.build_register(plan)["rows"], *repeats]
        self.assertEqual(set(result["groups"]), {"cold", "repeated", "unknown", "mode_violation"})
        self.assertEqual(sorted(listed), sorted(row["assignment_id"] for row in planned))
        self.assertEqual(len(result["rows"]), len(planned))
        self.assertEqual(assigned, {row["assignment_id"]: row["arm_id"] for row in planned})
        return result

    def test_exposure_as_assigned_passes(self) -> None:
        plan = replaced(make_plan(blocks=[task_block(1), task_block(2, "complex")]),
                        ("cells", 1, "cache"), "repeated")

        result = self.classify(plan, observed(plan))

        self.assertEqual(result["gate"], PASSED)
        self.assertEqual({name: len(group) for name, group in result["groups"].items()},
                         {"cold": 3, "repeated": 3, "unknown": 0, "mode_violation": 0})

    def test_cold_repeated_unknown_and_violating_rows_have_own_groups(self) -> None:
        plan = make_plan()
        rows = observed(plan)
        rows[1]["cache"] = known("repeated")
        rows[2]["cache"] = unknown()
        rows[3]["reading_mode"] = known("targeted")

        result = self.classify(plan, rows)

        names = [row["assignment_id"] for row in rows]
        self.assertEqual(result["groups"]["repeated"], [names[1]])
        self.assertEqual(result["groups"]["unknown"], [names[2]])
        self.assertEqual(result["groups"]["mode_violation"], [names[3]])
        self.assertEqual(set(result["groups"]["cold"]), {names[0], *names[4:]})
        self.assertEqual(result["gate"],
                         failed("exposure_unknown", "cache_differs", "mode_violation"))

    def test_violating_row_keeps_its_observed_cache_state(self) -> None:
        plan = make_plan()
        rows = observed(plan)
        rows[0].update(cache=unknown("no_trace"), reading_mode=known("targeted"))

        result = self.classify(plan, rows)

        row = next(row for row in result["rows"]
                   if row["assignment_id"] == rows[0]["assignment_id"])
        self.assertEqual((row["group"], row["cache"], row["reading_mode"], row["reasons"]),
                         ("mode_violation", unknown("no_trace"), known("targeted"),
                          ["exposure_unknown", "mode_violation"]))

    def test_missing_observation_is_unknown_and_not_dropped(self) -> None:
        plan = make_plan()
        rows = observed(plan)

        result = self.classify(plan, rows[1:])

        self.assertEqual(result["groups"]["unknown"], [rows[0]["assignment_id"]])
        self.assertEqual(result["gate"], failed("exposure_missing"))
        self.assertEqual(len(self.classify(plan, [])["groups"]["unknown"]), 18)

    def test_unknown_reading_mode_is_not_counted_as_followed(self) -> None:
        plan = make_plan()
        rows = observed(plan)
        rows[0]["reading_mode"] = unknown()

        result = self.classify(plan, rows)

        self.assertEqual(result["groups"]["unknown"], [rows[0]["assignment_id"]])
        self.assertEqual(result["gate"], failed("exposure_unknown"))

    def test_realized_order_that_differs_is_visible(self) -> None:
        plan = make_plan()
        rows = observed(plan)
        first, second = rows[0], rows[1]
        self.assertNotEqual(first["position"], second["position"])
        first["position"], second["position"] = second["position"], first["position"]

        result = self.classify(plan, rows)

        self.assertEqual(result["gate"], failed("order_differs"))
        self.assertEqual({row["assignment_id"] for row in result["rows"] if row["reasons"]},
                         {first["assignment_id"], second["assignment_id"]})
        rows = observed(plan)
        rows[0]["position"] = unknown()
        self.assertEqual(self.classify(plan, rows)["gate"], failed("exposure_unknown"))

    def test_foreign_repeated_or_malformed_observations_are_refused(self) -> None:
        plan = make_plan()
        rows = observed(plan)
        for name, wrong in (("foreign", [*rows, {**rows[0], "assignment_id": "a-foreign"}]),
                            ("repeated", [*rows, rows[0]]),
                            ("state", [{**rows[0], "cache": known("warm")}]),
                            ("mode", [{**rows[0], "reading_mode": known("none")}]),
                            ("position", [{**rows[0], "position": known(-1)}]),
                            ("arm", [{**rows[0], "arm_id": "arm-c"}]),
                            ("no reason", [{**rows[0], "cache": unknown("")}]), ("shape", {})):
            with self.subTest(name), self.assertRaises(ValueError):
                protocol.classify_exposure(plan, wrong)

    def test_planned_repeat_belongs_to_the_population(self) -> None:
        plan = make_plan()
        repeat = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]

        result = self.classify(plan, observed(plan), repeat)

        self.assertEqual(set(result["groups"]["unknown"]),
                         {row["assignment_id"] for row in repeat})
        self.assertEqual(result["gate"], failed("exposure_missing"))

    def test_deeply_nested_value_of_an_observation_or_repeat_is_refused(self) -> None:
        plan = make_plan()
        rows = observed(plan)[:1]
        repeat = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]
        for path, _ in paths(rows):
            if path:
                with self.subTest("observation", path=path), self.assertRaises(ValueError):
                    protocol.classify_exposure(plan, with_nested(rows, path))
        for path, _ in paths(repeat):
            if path:
                with self.subTest("repeat", path=path), self.assertRaises(ValueError):
                    protocol.classify_exposure(plan, [], with_nested(repeat, path))
        with self.assertRaises(ValueError):
            protocol.classify_exposure(plan, [], [{"block_id": "block-1", "x": nested()}])

    def test_incomplete_or_changed_repeat_is_refused(self) -> None:
        plan = make_plan()
        repeat = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]
        other = [{**repeat[0], "arm_id": repeat[1]["arm_id"]}, *repeat[1:]]
        for name, wrong in (("incomplete", repeat[1:]), ("changed", other),
                            ("doubled", [*repeat, repeat[0]]), ("twice", repeat * 2),
                            ("original", protocol.build_register(plan)["rows"][:3]),
                            ("malformed", [1])):
            with self.subTest(name), self.assertRaises(ValueError):
                protocol.classify_exposure(plan, observed(plan), wrong)

    def test_block_of_a_repeat_that_is_no_text_is_refused(self) -> None:
        plan = make_plan()
        repeat = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]
        for value in (None, 1, True, ""):
            wrong = [{**repeat[0], "block_id": value}, *repeat[1:]]
            with self.subTest(value=value), self.assertRaises(ValueError):
                protocol.classify_exposure(plan, observed(plan), wrong)
            with self.subTest("request", value=value), self.assertRaises(ValueError):
                protocol.plan_repeat(plan, repeat_request(plan), accept, wrong)


def trial(*factors: str, stage: str = "single_factor", component: str = "supported",
          **changes: Any) -> Json:
    name = "-".join((stage, *factors)).replace(":", "-")
    return {"series_id": f"series-{name}", "stage": stage, "treatment_factors": sorted(factors),
            "candidate_digest": sha("release candidate"), "holdout_family": f"family-{name}",
            "report_digest": sha(f"report {name} {component}"), "component": component,
            **changes}


class AdmissionTest(ProtocolCase):
    BOTH = [trial(REVIEWER), trial("handoff:notes")]

    def gates(self, plan: Json, history: list[Json],
              verify: Callable[[Json], Any] = accept) -> Json:
        result = protocol.admit_contrast(plan, history, verify)
        self.assertEqual(set(result), {"admission", "release", "holdout"})
        return result

    def test_joint_contrast_after_both_trials_and_with_a_fresh_family_is_admitted(self) -> None:
        self.assertEqual(self.gates(make_plan("joint"), self.BOTH),
                         {"admission": PASSED, "release": PASSED, "holdout": PASSED})

    def test_first_stages_need_no_earlier_trial(self) -> None:
        for stage in ("calibration", "single_factor"):
            with self.subTest(stage):
                self.assertEqual(self.gates(make_plan(stage), [])["admission"], PASSED)

    def test_every_later_stage_needs_a_trial_of_each_factor(self) -> None:
        for stage in ("interaction", "joint", "confirmatory", "replication"):
            for history in ([], self.BOTH[1:],
                            [trial(REVIEWER, "handoff:notes", stage="interaction")]):
                with self.subTest(stage, history=history):
                    self.assertEqual(self.gates(make_plan(stage), history)["admission"],
                                     failed("single_factor_missing"))
        self.assertEqual(self.gates(make_plan("joint"), self.BOTH[:1])["admission"],
                         failed("single_factor_missing"))

    def test_contrast_with_a_doubtful_contributor_is_refused_until_its_removal(self) -> None:
        history = [trial(REVIEWER), trial("handoff:notes", component="doubtful")]

        self.assertEqual(self.gates(make_plan("joint"), history)["admission"],
                         failed("contributor_doubtful"))
        self.assertEqual(self.gates(make_plan("confirmatory"), history)["admission"], PASSED)

    def test_doubtful_trial_of_another_factor_does_not_replace_a_missing_one(self) -> None:
        history = [trial(REVIEWER), trial("boundary:tools", component="doubtful")]

        self.assertEqual(self.gates(make_plan("joint"), history)["admission"],
                         failed("single_factor_missing"))

    def test_later_support_does_not_hide_a_doubtful_trial(self) -> None:
        for doubtful in (trial(REVIEWER, component="doubtful", series_id="series-again"),
                         trial(REVIEWER, "handoff:notes", stage="interaction",
                               component="doubtful")):
            with self.subTest(doubtful["stage"]):
                self.assertEqual(
                    self.gates(make_plan("joint"), [*self.BOTH, doubtful])["admission"],
                    failed("contributor_doubtful"))

    def test_family_that_was_used_before_is_refused(self) -> None:
        for stage in ("single_factor", "joint", "confirmatory", "replication"):
            with self.subTest(stage):
                plan = make_plan(stage)
                used = [trial("effort", holdout_family="family-new"), *self.BOTH]

                self.assertEqual(self.gates(plan, used)["holdout"], failed("holdout_used"))
                plan["holdout"]["prior_uses"] = ["tuning-1"]
                self.assertEqual(self.gates(plan, self.BOTH)["holdout"], failed("holdout_used"))

    def test_tuning_sample_of_another_candidate_is_no_exact_release(self) -> None:
        sample = trial(REVIEWER, candidate_digest=sha("prototype"), holdout_family="family-new")
        for stage in ("confirmatory", "replication"):
            with self.subTest(stage):
                self.assertEqual(self.gates(make_plan(stage), [sample]),
                                 {"admission": PASSED, "release": failed("release_not_exact"),
                                  "holdout": failed("holdout_used")})

    def test_used_family_of_the_same_release_is_only_a_used_holdout(self) -> None:
        sample = trial(REVIEWER, holdout_family="family-new")

        self.assertEqual(self.gates(make_plan(), [sample]),
                         {"admission": PASSED, "release": PASSED,
                          "holdout": failed("holdout_used")})

    def test_fresh_contrast_after_a_prototype_has_an_exact_release(self) -> None:
        history = [trial(REVIEWER, candidate_digest=sha("prototype"))]

        self.assertEqual(self.gates(make_plan(), history),
                         {"admission": PASSED, "release": PASSED, "holdout": PASSED})

    def test_release_is_not_judged_before_the_last_stages(self) -> None:
        sample = trial(REVIEWER, candidate_digest=sha("prototype"), holdout_family="family-new")

        self.assertEqual(self.gates(make_plan("joint"), [sample])["release"], PASSED)

    def test_favorable_trial_counts_only_when_it_is_verified(self) -> None:
        for answer in (False, None, 1):
            with self.subTest(answer=answer):
                self.assertEqual(
                    self.gates(make_plan(), self.BOTH, lambda record: answer)["admission"],
                    failed("history_unverified"))
        doubtful = [*self.BOTH, trial(REVIEWER, component="doubtful")]
        self.assertIn("contributor_doubtful",
                      self.gates(make_plan(), doubtful, refuse)["admission"]["reasons"])

    def test_one_verified_trial_is_enough_beside_unverified_ones(self) -> None:
        history = [trial(REVIEWER, series_id=f"series-old-{number}",
                         report_digest=sha(f"{number}")) for number in range(3)]
        for number in range(3):
            with self.subTest(number):
                gates = self.gates(make_plan(), history,
                                   lambda record: record["report_digest"] == sha(f"{number}"))

                self.assertEqual(gates["admission"], PASSED)

    def test_release_contrast_of_one_factor_is_no_single_trial(self) -> None:
        for stage in ("confirmatory", "replication"):
            with self.subTest(stage):
                history = [trial(REVIEWER, stage=stage, component="not_applicable")]

                self.assertEqual(self.gates(make_plan(), history)["admission"],
                                 failed("single_factor_missing"))

    def test_deeply_nested_value_of_the_history_is_refused(self) -> None:
        history = [trial(REVIEWER)]
        for path, _ in paths(history):
            if path:
                with self.subTest(path), self.assertRaises(ValueError):
                    protocol.admit_contrast(make_plan(), with_nested(history, path), accept)

    def test_failure_of_the_verifier_is_not_hidden(self) -> None:
        def broken(record: Json) -> bool:
            raise RuntimeError("no answer")

        with self.assertRaisesRegex(RuntimeError, "no answer"):
            protocol.admit_contrast(make_plan(), self.BOTH, broken)

    def test_malformed_history_is_refused(self) -> None:
        row = trial(REVIEWER)
        for name, wrong in (("no list", {}), ("no record", [1]), ("extra", [{**row, "note": "x"}]),
                            ("twice", [row, row]),
                            ("own series", [{**row, "series_id": "series-1"}]),
                            ("stage", [{**row, "stage": "another"}]),
                            ("component", [{**row, "component": "good"}]),
                            ("component of a stage", [{**row, "component": "not_applicable"}]),
                            ("support of a release", [{**row, "stage": "confirmatory"}]),
                            ("two factors", [{**row, "treatment_factors": ["a", "b"]}]),
                            ("no factor", [{**row, "treatment_factors": []}]),
                            ("digest", [{**row, "candidate_digest": "short"}]),
                            ("report", [{**row, "report_digest": "short"}]),
                            ("series", [{**row, "series_id": ""}]),
                            ("family", [{**row, "holdout_family": ""}]),
                            ("unsorted factors",
                             [{**row, "stage": "joint", "treatment_factors": ["b", "a"]}]),
                            *((f"no {field}", [without(row, (field,))]) for field in row)):
            with self.subTest(name), self.assertRaises(ValueError):
                protocol.admit_contrast(make_plan(), wrong, accept)


class RepeatTest(ProtocolCase):
    def refusal(self, plan: Json, request: Json, *reasons: str,
                verify: Callable[[Json], bool] = accept, repeats: Any = ()) -> None:
        result = protocol.plan_repeat(plan, request, verify, repeats)

        self.assertEqual(result, {"gate": failed(*reasons), "block_id": request["block_id"],
                                  "rows": []})

    def test_disrupted_triple_repeats_every_arm_with_links(self) -> None:
        plan = make_plan()
        before = protocol.build_register(plan)
        original = {row["arm_id"]: row for row in before["rows"] if row["block_id"] == "block-1"}

        result = protocol.plan_repeat(plan, repeat_request(plan), accept)

        self.assertEqual(result["gate"], PASSED)
        self.assertEqual(sorted(row["arm_id"] for row in result["rows"]), sorted(original))
        for row in result["rows"]:
            first = original[row["arm_id"]]
            new = ("assignment_id", "result_id", "repeat_of", "repetition")
            self.assertEqual(row["repeat_of"], first["assignment_id"])
            self.assertEqual(row["repetition"], 2)
            self.assertEqual({key: value for key, value in row.items() if key not in new},
                             {key: value for key, value in first.items() if key not in new})
        identifiers = [{row[name] for row in rows for name in ("assignment_id", "result_id")}
                       for rows in (before["rows"], result["rows"])]
        self.assertFalse(identifiers[0] & identifiers[1])
        self.assertEqual(protocol.build_register(plan), before)

    def test_identifiers_of_a_repeat_are_those_of_the_next_repetition(self) -> None:
        plan = make_plan()
        longer = replaced(plan, ("repetitions",), 2)
        expected = {(row["assignment_id"], row["result_id"])
                    for row in protocol.build_register(longer)["rows"]
                    if row["block_id"] == "block-1" and row["repetition"] == 2}

        rows = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]

        self.assertEqual({(row["assignment_id"], row["result_id"]) for row in rows}, expected)

    def test_block_with_several_tasks_and_repetitions_repeats_completely(self) -> None:
        plan = make_plan(blocks=[task_block(1, "simple", "complex"), task_block(2)])
        plan["repetitions"] = 2
        original = {row["assignment_id"] for row in protocol.build_register(plan)["rows"]
                    if row["block_id"] == "block-1"}

        rows = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]

        self.assertEqual(len(rows), 12)
        self.assertEqual({row["repeat_of"] for row in rows}, original)
        self.assertEqual({row["repetition"] for row in rows}, {3, 4})

    def test_repeat_that_uses_the_whole_budget_is_allowed(self) -> None:
        plan = make_plan()
        for cost, spent, passes in (("10", "40", True), ("10.01", "40", False),
                                    ("10", "40.01", False), ("0", "50", True),
                                    ("0", "50.01", False)):
            with self.subTest(cost, spent=spent):
                request = repeat_request(plan, cost=known(cost), spent=known(spent))

                if passes:
                    self.assertEqual(protocol.plan_repeat(plan, request, accept)["gate"], PASSED)
                else:
                    self.refusal(plan, request, "budget_exceeded")

    def test_smaller_budget_of_plan_or_authority_applies(self) -> None:
        plan = replaced(make_plan(), ("limits", "budget"), "45")

        self.refusal(plan, repeat_request(plan), "budget_exceeded")

    def test_unknown_amount_is_no_zero(self) -> None:
        plan = make_plan()
        for field in ("cost", "spent"):
            with self.subTest(field):
                self.refusal(plan, repeat_request(plan, **{field: unknown()}), "amount_unknown")

    def test_only_an_external_cause_is_accepted(self) -> None:
        plan = make_plan()
        for cause in ("internal", "unknown"):
            with self.subTest(cause):
                self.refusal(plan, repeat_request(plan, cause=cause), "cause_not_external")

    def test_second_repeat_of_the_block_is_refused(self) -> None:
        plan = make_plan()
        first = protocol.plan_repeat(plan, repeat_request(plan), accept)["rows"]

        self.refusal(plan, repeat_request(plan), "repeat_used", repeats=first)
        other = protocol.plan_repeat(plan, repeat_request(plan, block_id="block-2"), accept, first)
        self.assertEqual(other["gate"], PASSED)
        with self.assertRaises(ValueError):
            protocol.plan_repeat(plan, repeat_request(plan), accept, first[1:])

    def test_equal_request_gives_the_same_rows(self) -> None:
        plan = make_plan()

        first, second = (protocol.plan_repeat(plan, repeat_request(plan), accept)
                         for _ in range(2))

        self.assertEqual(len(first["rows"]), 3)
        self.assertEqual(canonical(first), canonical(second))

    def test_authority_must_be_verified_current_and_cover_the_operation(self) -> None:
        plan = make_plan()
        self.refusal(plan, repeat_request(plan), "authority_unverified",
                     verify=lambda record: "authority_id" not in record)
        self.refusal(plan, repeat_request(plan), "request_unverified",
                     verify=lambda record: "authority_id" in record)
        for moment in ("2030-02-01T00:00:00Z", "2030-02-01T00:00:00.5Z", "2031-01-01T00:00:00Z"):
            with self.subTest(moment):
                self.refusal(plan, repeat_request(plan, requested_at=moment), "authority_expired")
        narrow = replaced(plan, ("authority", "operations"), ["evaluate"])
        self.refusal(narrow, repeat_request(narrow), "operation_not_authorized")

    def test_request_for_another_revision_of_the_plan_is_refused(self) -> None:
        plan = make_plan()
        later = replaced(plan, ("revision",), 2)

        self.refusal(later, repeat_request(plan), "plan_differs")

    def test_every_reason_is_reported(self) -> None:
        plan = make_plan()

        self.refusal(plan, repeat_request(plan, cause="internal", cost=known("11")),
                     "cause_not_external", "request_unverified", "authority_unverified",
                     "budget_exceeded", verify=refuse)

    def test_deeply_nested_value_of_a_request_or_repeat_is_refused(self) -> None:
        plan = make_plan()
        request = repeat_request(plan)
        for path, _ in paths(request):
            if path:
                with self.subTest(path), self.assertRaises(ValueError):
                    protocol.plan_repeat(plan, with_nested(request, path), accept)
        with self.assertRaises(ValueError):
            protocol.plan_repeat(plan, request, accept, [{"block_id": "block-1", "x": nested()}])

    def test_malformed_request_is_refused(self) -> None:
        plan = make_plan()
        request = repeat_request(plan)
        for field, value in (("schema_version", 2), ("kind", "another"), ("plan_digest", "short"),
                             ("block_id", "block-9"), ("cause", "weather"),
                             ("evidence_digest", None), ("cost", known("-1")), ("cost", "10"),
                             ("spent", known(40)), ("spent", {"value": None, "reason": None}),
                             ("requested_at", "2030-01-15"), ("note", "x")):
            with self.subTest(field, value=value), self.assertRaises(ValueError):
                protocol.plan_repeat(plan, {**request, field: value}, accept)
        for field in request:
            with self.subTest(field, value="missing"), self.assertRaises(ValueError):
                protocol.plan_repeat(plan, without(request, (field,)), accept)


class StabilityTest(ProtocolCase):
    @staticmethod
    def results(plan: Json, reverse: bool = False) -> dict[str, Any]:
        request = repeat_request(plan)
        history = [trial(REVIEWER), trial("handoff:notes", component="doubtful")]
        seen = observed(plan)[1:]
        repeat = protocol.plan_repeat(plan, request, accept)["rows"]
        if reverse:
            history, seen, repeat = history[::-1], seen[::-1], repeat[::-1]
        return {"digest": protocol.plan_digest(plan), "register": protocol.build_register(plan),
                "controls": protocol.check_controls(plan), "order": protocol.check_order(plan),
                "reading": protocol.check_reading_modes(plan),
                "admission": protocol.admit_contrast(plan, history, accept),
                "exposure": protocol.classify_exposure(plan, seen, repeat),
                "repeat": protocol.plan_repeat(plan, request, accept)}

    @staticmethod
    def plans() -> dict[str, Json]:
        mixed = make_plan("joint", [task_block(number, "simple", "complex")
                                    for number in range(1, 8)])
        mixed["repetitions"] = 2
        mixed["controls"].append(make_control("repair", control_id="control-second",
                                              fault_detected=known(False)))
        teams = make_plan(blocks=[team_block(number) for number in range(1, 4)])
        teams["holdout"]["prior_uses"] = ["use-1", "use-2"]
        for unit in teams["blocks"][0]["units"]:
            unit["tasks"].append(make_task("task-more"))
        return {"tasks": mixed, "teams": teams}

    def test_order_of_input_lists_changes_no_byte(self) -> None:
        for name, plan in self.plans().items():
            other = shuffled(plan)
            self.assertNotEqual(json.dumps(other), json.dumps(plan))

            expected, actual = self.results(plan), self.results(other, reverse=True)

            for part in expected:
                with self.subTest(name, part=part):
                    self.assertEqual(canonical(actual[part]), canonical(expected[part]))

    def test_no_function_changes_its_input(self) -> None:
        for name, plan in self.plans().items():
            with self.subTest(name):
                before = copy.deepcopy(plan)

                self.results(plan)

                self.assertEqual(plan, before)

    def test_every_gate_has_the_recorded_shape(self) -> None:
        def gates(value: Any) -> Iterator[Any]:
            if isinstance(value, dict) and "passed" in value:
                yield value
            elif isinstance(value, dict):
                for child in value.values():
                    yield from gates(child)

        found = [gate for plan in self.plans().values() for gate in gates(self.results(plan))]

        self.assertEqual(len(found), 16)
        for gate in found:
            self.assertEqual(set(gate), {"passed", "reasons"})
            self.assertIs(gate["passed"], not gate["reasons"])

    def test_every_function_refuses_an_invalid_plan(self) -> None:
        plan = make_plan()
        request = repeat_request(plan)
        invalid = replaced(plan, ("cells", 0, "weight"), "1")
        for name, call in (
                ("validate", lambda: protocol.validate_plan(invalid)),
                ("digest", lambda: protocol.plan_digest(invalid)),
                ("register", lambda: protocol.build_register(invalid)),
                ("controls", lambda: protocol.check_controls(invalid)),
                ("order", lambda: protocol.check_order(invalid)),
                ("reading", lambda: protocol.check_reading_modes(invalid)),
                ("exposure", lambda: protocol.classify_exposure(invalid, [])),
                ("admission", lambda: protocol.admit_contrast(invalid, [], accept)),
                ("repeat", lambda: protocol.plan_repeat(invalid, request, accept))):
            with self.subTest(name), self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
