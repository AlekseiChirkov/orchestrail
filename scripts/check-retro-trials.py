#!/usr/bin/env python3
"""Offline checks for the register of trials: identity, budget, holds, debts and import.

All names, digests and amounts are synthetic. No trial, command or model runs here. The
small `Model` at the end states the rules again with plain integers, and random orders of
events compare the register with it.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
import copy
from fractions import Fraction
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import random
import sys
from types import ModuleType
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
Json = dict[str, Any]


def load_module(name: str) -> ModuleType | None:
    """Load a script by name, or return None while its file does not exist."""
    path = ROOT / "scripts" / f"{name}.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


trials: Any = load_module("retro_trials")

NOW = "2030-01-10T00:00:00Z"
LATER = "2030-01-20T00:00:00Z"
STATES = ("reserved", "started", "unresolved", "settled", "released", "conflicted")
ROW_FIELDS = {"trial_id", "plan_digest", "state", "cap", "held", "spent", "expense_ids",
              "shared_expenses", "outcome_digest", "origin"}
# Values that no field accepts by accident: wrong types, nested parts and a lone surrogate
MARK = "strange-value"
STRANGE = (None, True, False, 0, 7, -1, 1.5, "", "\ud800", MARK + "\ud800", [], [None], [[MARK]],
           {}, {MARK: {MARK: []}}, {7: MARK}, (MARK,), {MARK})


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def money(amount: Any, basis: str = "billed", unit: str = "USD") -> Json:
    return {"amount": str(amount), "basis": basis, "unit": unit}


def expense(name: str, amount: Any, basis: str = "billed", unit: str = "USD") -> Json:
    """Build an expense, with an unknown amount for None."""
    known = amount is not None
    return {"expense_id": name, "source_digest": sha(f"source {name}"),
            "costs": [{"basis": basis, "unit": unit, "value": str(amount) if known else None,
                       "reason": None if known else "price_unverified"}]}


def shared(name: str, payer: str) -> Json:
    return {"expense_id": name, "paid_by": payer}


def make_plan(name: str = "one", cap: Any = 5, **changes: Any) -> Json:
    """Two variants that differ only in the effort, on separate copies of one task."""
    return {"schema_version": 1, "kind": "trial_plan", "hypothesis_digest": sha(f"idea {name}"),
            "cohort_digest": sha("cohort"),
            "variants": {role: {"settings": {"effort": effort, "model": "model-1"},
                                "input_digest": sha("task input"), "copy_id": f"copy-{role}"}
                         for role, effort in (("control", "high"), ("candidate", "low"))},
            "isolation_digest": sha("isolation"), "factor": "effort",
            "criterion": {"rejection_condition": "the cost does not fall",
                          "frozen_digest": sha("frozen plan")},
            "cap": money(cap), "stop_rule": "stop at the cap", "tasks": ["task-1", "task-2"],
            **changes}


def plan_id(plan: Json) -> str:
    """Derive the trial ID. The IDs of the working copies are not part of it."""
    variants = {role: {"settings": item["settings"], "input_digest": item["input_digest"]}
                for role, item in plan["variants"].items()}
    return digest([plan["hypothesis_digest"], plan["cohort_digest"], digest(variants),
                   digest(plan["criterion"])])


def with_fresh_copies(plan: Json, attempt: str = "second") -> Json:
    """Return the same experiment on new working copies, as a new attempt would have them."""
    fresh = copy.deepcopy(plan)
    for role, item in fresh["variants"].items():
        item["copy_id"] = f"copy-{role}-{attempt}"
    return fresh


def make_grant(plan: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "trial_grant", "grant_id": "grant-1",
            "trial_id": plan_id(plan), "plan_digest": digest(plan), "operator": "operator-1",
            "cap": plan["cap"], "safe_case": None, "expires_at": LATER, **changes}


def make_budget(limit: Any = 100, max_trials: int = 10, *accepted: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "trial_budget", "revision": 1, "limit": str(limit),
            "basis": "billed", "unit": "USD", "max_trials": max_trials,
            "accepted_debts": list(accepted), **changes}


def acceptance(name: str, amount: Any, evidence: str | None = sha("owner decision")) -> Json:
    return {"trial_id": name, "debt": money(amount), "evidence_digest": evidence}


def make_signal(**changes: Any) -> Json:
    return {"trial": "eligible", "current": True, "evidence_digest": sha("signal"), **changes}


def make_roles(**changes: Any) -> Json:
    return {"critic": "critic-1", "coordinator": "coordinator-1", "author": "author-1",
            **changes}


def make_row(name: str, state: str = "settled", cap: Any = 5, spent: Any = 0,
             paid: tuple[str, ...] = (), references: tuple[Json, ...] = (),
             **changes: Any) -> Json:
    """Build a register row by hand. `name` stands for the trial ID, or is one already."""
    holding = state in ("reserved", "started", "unresolved")
    paid = paid or ((f"cost-{spent}",) if spent != 0 else ())
    return {"trial_id": name if len(name) == 64 else sha(name), "plan_digest": sha("plan"),
            "state": state, "cap": money(cap), "held": money(cap if holding else 0),
            "spent": money(spent), "expense_ids": sorted(paid),
            "shared_expenses": sorted(references, key=lambda item: item["expense_id"]),
            "outcome_digest": None if state in ("reserved", "started") else sha("outcome"),
            "origin": "register-a", **changes}


def row_digest(row: Json) -> str:
    return digest({name: value for name, value in row.items() if name != "origin"})


def unfinished(reason: str) -> Json:
    return {"value": None, "reason": reason}


def make_result(plan: Json, costs: list[Json], references: tuple[Json, ...] = (),
                **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "experiment_result", "trial_id": plan_id(plan),
            "operator": "operator-1",
            "settings": {name: item["settings"] for name, item in plan["variants"].items()},
            "commands": ["run control", "run candidate"], "sample": list(plan["tasks"]),
            "outcomes": [{"task_id": task, "variant": role, "value": "accepted", "reason": None}
                         for task in plan["tasks"] for role in plan["variants"]],
            "expenses": costs, "shared_expenses": list(references),
            "request": {"schema_version": 1, "kind": "savings_request", "parts": ["a", "b"]},
            "reported_digest": sha("report"), **changes}


def make_answer(verdict: str = "confirmed", **changes: Any) -> Json:
    return {"report_digest": sha("report"), "frozen_digest": sha("frozen plan"),
            "verdict": verdict, "reasons": [], "subject": {"candidate": "release-2"},
            "broad": True, "stated_losses": [], **changes}


def paths(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[tuple[Any, ...], Any]]:
    yield path, value
    if isinstance(value, dict):
        for key in list(value):
            yield from paths(value[key], (*path, key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from paths(item, (*path, index))


def container_of(value: Any, path: tuple[Any, ...]) -> Any:
    for key in path[:-1]:
        value = value[key]
    return value


class TrialCase(unittest.TestCase):
    """Common calls with valid arguments. A test replaces only what it is about."""

    maxDiff = None

    def setUp(self) -> None:
        self.assertIsNotNone(trials, "the module of the trial register does not exist")

    def admit(self, rows: list[Json], plan: Json, **changes: Any) -> Json:
        return trials.admit_trial(rows, **{
            "budget": make_budget(), "plan": plan, "signal": make_signal(),
            "grant": make_grant(plan), "roles": make_roles(), "now": NOW, **changes})

    def start(self, rows: list[Json], plan: Json, **changes: Any) -> Json:
        return trials.start_trial(rows, **{
            "budget": make_budget(), "trial_id": plan_id(plan), "grant": make_grant(plan),
            "roles": make_roles(), "now": NOW, **changes})

    def release(self, rows: list[Json], name: str, **changes: Any) -> Json:
        return trials.release_trial(rows, **{
            "trial_id": name, "proof_digest": sha("nothing started"), "reason": "not needed",
            **changes})

    def unresolved(self, rows: list[Json], name: str, **changes: Any) -> Json:
        return trials.mark_unresolved(rows, **{
            "trial_id": name, "reason": "the answer was lost", **changes})

    def settle(self, rows: list[Json], name: str, *expenses: Json, why: str = "stopped",
               **changes: Any) -> Json:
        return trials.settle_trial(rows, **{
            "trial_id": name, "experiment": unfinished(why), "expenses": list(expenses),
            "shared_expenses": [], "evidence_digest": sha("all expenses"), "reason": why,
            **changes})

    def reconcile(self, rows: list[Json], copies: list[Json], row: Json,
                  **changes: Any) -> Json:
        return trials.reconcile_trial(rows, **{
            "copies": copies, "trial_id": row["trial_id"], "row_digest": row_digest(row),
            "evidence_digest": sha("ruling"), **changes})

    def bring(self, rows: list[Json], *foreign: Json, copies: list[Json] | None = None,
              origin: str = "register-b") -> Json:
        return trials.import_rows(rows, list(foreign), copies=copies or [], origin=origin)

    def check(self, plan: Json, result: Json, recompute: Callable[[Json], Any],
              **changes: Any) -> Json:
        return trials.check_result(plan, result, recompute, **{
            "grant": make_grant(plan), "roles": make_roles(), **changes})

    def assert_done(self, answer: Json, state: str, held: Any, spent: Any,
                    debt: Any = None) -> Json:
        self.assertEqual((answer["status"], answer["reasons"]), ("done", []))
        row = answer["row"]
        self.assertEqual((row["state"], row["held"], row["spent"]),
                         (state, money(held), money(spent)))
        self.assertEqual(answer["debt"], None if debt is None else money(debt))
        return row

    def assert_withheld(self, answer: Json, row: Json | None, *reasons: str) -> None:
        self.assertEqual((answer["status"], answer["reasons"], answer["row"]),
                         ("withheld", sorted(reasons), row))

    def assert_same(self, answer: Json, row: Json) -> None:
        self.assertEqual((answer["status"], answer["reasons"], answer["row"]),
                         ("unchanged", [], row))

    def admitted(self, plan: Json) -> Json:
        return self.admit([], plan)["row"]

    def started(self, plan: Json) -> Json:
        return self.start([self.admitted(plan)], plan)["row"]


class IdentityAndAdmissionTests(TrialCase):
    def test_identity_of_a_trial_is_the_digest_of_its_four_digests_in_order(self) -> None:
        self.assertEqual(trials.trial_id("a" * 64, "b" * 64, "c" * 64, "d" * 64),
                         "7d6bf90d1447493537f0cfac293327fb4694a05da359f3ca2538c4637fc6bef3")
        self.assertNotEqual(trials.trial_id("a" * 64, "b" * 64, "c" * 64, "d" * 64),
                            trials.trial_id("b" * 64, "a" * 64, "c" * 64, "d" * 64))
        for wrong in (*STRANGE, "A" * 64, "a" * 63):
            for place in range(4):
                values = ["a" * 64] * 4
                values[place] = wrong
                with self.subTest(place, wrong=repr(wrong)), self.assertRaises(ValueError):
                    trials.trial_id(*values)

    def test_plan_with_one_changed_factor_on_isolated_copies_is_admitted(self) -> None:
        plan = make_plan()
        row = self.assert_done(self.admit([], plan), "reserved", 5, 0)
        self.assertEqual(set(row), ROW_FIELDS)
        self.assertEqual((row["trial_id"], row["plan_digest"], row["cap"]),
                         (plan_id(plan), digest(plan), money(5)))
        self.assertEqual((row["expense_ids"], row["shared_expenses"], row["outcome_digest"]),
                         ([], [], None))

    def test_variants_that_differ_in_anything_but_the_factor_are_refused(self) -> None:
        def second_setting(plan: Json) -> None:
            plan["variants"]["candidate"]["settings"]["model"] = "model-2"

        def added_setting(plan: Json) -> None:
            plan["variants"]["candidate"]["settings"]["cache"] = "warm"

        def nothing_changed(plan: Json) -> None:
            plan["variants"]["candidate"]["settings"]["effort"] = "high"

        def other_factor(plan: Json) -> None:
            plan["factor"] = "model"

        def other_input(plan: Json) -> None:
            plan["variants"]["candidate"]["input_digest"] = sha("another task")

        for change in (second_setting, added_setting, nothing_changed, other_factor, other_input):
            plan = make_plan()
            change(plan)
            with self.subTest(change.__name__):
                self.assert_withheld(self.admit([], plan), None, "factor_not_single")

    def test_factor_that_only_one_variant_sets_is_a_single_change(self) -> None:
        plan = make_plan()
        del plan["variants"]["control"]["settings"]["effort"]
        self.assert_done(self.admit([], plan), "reserved", 5, 0)

    def test_shared_copy_or_missing_isolation_evidence_is_refused(self) -> None:
        plan = make_plan()
        plan["variants"]["candidate"]["copy_id"] = "copy-control"
        self.assert_withheld(self.admit([], plan), None, "copies_not_isolated")
        plan = make_plan(isolation_digest=None)
        self.assert_withheld(self.admit([], plan), None, "copies_not_isolated")

    def test_cap_of_zero_is_no_valid_plan(self) -> None:
        with self.assertRaises(ValueError):
            self.admit([], make_plan(cap=0))

    def test_signal_must_be_current_eligible_and_proven(self) -> None:
        plan = make_plan()
        for changes, reason in (({"current": False}, "signal_vanished"),
                                ({"current": None}, "signal_vanished"),
                                ({"trial": "none"}, "not_eligible"),
                                ({"trial": "safe_only"}, "safe_case_missing"),
                                ({"evidence_digest": None}, "evidence_missing")):
            with self.subTest(changes):
                self.assert_withheld(self.admit([], plan, signal=make_signal(**changes)), None,
                                     reason)
        grant = make_grant(plan, safe_case=sha("safe case"))
        self.assert_done(self.admit([], plan, signal=make_signal(trial="safe_only"),
                                    grant=grant), "reserved", 5, 0)

    def test_grant_is_checked_at_the_admission_and_again_at_the_start(self) -> None:
        plan = make_plan()
        row = self.admitted(plan)
        cases = [(None, "grant_missing"),
                 (make_grant(plan, trial_id=sha("other")), "grant_mismatch"),
                 (make_grant(plan, plan_digest=sha("other")), "grant_mismatch"),
                 (make_grant(plan, cap=money(4)), "grant_mismatch"),
                 (make_grant(plan, cap=money(6)), "grant_mismatch"),
                 (make_grant(plan, cap=money(5, "estimate")), "grant_mismatch"),
                 (make_grant(plan, cap=money(5, unit="XXX")), "grant_mismatch"),
                 (make_grant(plan, expires_at=NOW), "grant_expired"),
                 (make_grant(plan, expires_at="2030-01-09T23:59:59.9Z"), "grant_expired"),
                 *((make_grant(plan, operator=name), "operator_not_separate")
                   for name in ("critic-1", "coordinator-1", "author-1"))]
        for grant, reason in cases:
            with self.subTest(reason, grant=grant):
                self.assert_withheld(self.admit([], plan, grant=grant), None, reason)
                self.assert_withheld(self.start([row], plan, grant=grant), row, reason)
        grant = make_grant(plan, expires_at="2030-01-10T00:00:00.001Z")
        self.assert_done(self.admit([], plan, grant=grant), "reserved", 5, 0)
        self.assert_done(self.start([row], plan, grant=grant), "started", 5, 0)

    def test_operator_is_not_separate_from_an_unknown_role(self) -> None:
        plan = make_plan()
        for name in make_roles():
            with self.subTest(name):
                self.assert_withheld(self.admit([], plan, roles=make_roles(**{name: None})),
                                     None, "operator_not_separate")

    def test_all_reasons_are_listed_together_in_sorted_order(self) -> None:
        plan = make_plan(isolation_digest=None, factor="model")
        answer = self.admit([], plan, signal=make_signal(current=False), grant=None,
                            budget=make_budget(1, 0))
        self.assert_withheld(answer, None, "factor_not_single", "copies_not_isolated",
                             "signal_vanished", "grant_missing", "budget_exhausted",
                             "trials_exhausted")

    def test_known_trial_is_never_admitted_again(self) -> None:
        plan = make_plan()
        name = plan_id(plan)
        row = self.admitted(plan)
        self.assert_same(self.admit([row], plan), row)
        for state in STATES[1:5]:
            known = make_row(name, state, plan_digest=digest(plan))
            with self.subTest(state):
                self.assert_withheld(self.admit([known], plan), known, "duplicate_trial")
        known = make_row(name, "conflicted", plan_digest=digest(plan))
        self.assert_withheld(self.admit([known], plan), known, "duplicate_trial",
                             "trial_conflict")

    def test_reserved_trial_with_another_plan_text_is_a_duplicate(self) -> None:
        row = self.admitted(make_plan())
        for plan in (make_plan(cap=4), make_plan(stop_rule="stop after one task"),
                     make_plan(isolation_digest=sha("newer evidence"))):
            self.assertEqual(plan_id(plan), row["trial_id"])
            self.assert_withheld(self.admit([row], plan), row, "duplicate_trial")

    def test_fresh_copies_are_the_same_trial_with_another_plan_digest(self) -> None:
        plan = make_plan()
        fresh = with_fresh_copies(plan)
        first, second = self.admitted(plan), self.admitted(fresh)
        self.assertEqual(first["trial_id"], second["trial_id"])
        self.assertNotEqual(first["plan_digest"], second["plan_digest"])
        self.assertEqual((second["trial_id"], second["plan_digest"]),
                         (plan_id(plan), digest(fresh)))
        self.assert_withheld(self.admit([], fresh, grant=make_grant(plan)), None,
                             "grant_mismatch")
        self.assert_withheld(self.start([first], fresh), first, "grant_mismatch")

    def test_fresh_copies_never_restart_a_known_trial(self) -> None:
        plan = make_plan()
        fresh, name = with_fresh_copies(plan), plan_id(plan)
        for state in STATES:
            known = make_row(name, state, plan_digest=digest(plan))
            answer = self.admit([known], fresh)
            with self.subTest(state):
                self.assertEqual((answer["status"], answer["row"]), ("withheld", known))
                self.assertIn("duplicate_trial", answer["reasons"])

    def test_changed_settings_or_input_are_another_trial(self) -> None:
        plan = make_plan()
        settings, task = copy.deepcopy(plan), copy.deepcopy(plan)
        settings["variants"]["candidate"]["settings"]["effort"] = "medium"
        for item in task["variants"].values():
            item["input_digest"] = sha("another task")
        names = {self.admitted(item)["trial_id"] for item in (plan, settings, task)}
        self.assertEqual(names, {plan_id(plan), plan_id(settings), plan_id(task)})
        self.assertEqual(len(names), 3)

    def test_changed_hypothesis_is_a_new_trial_and_the_spent_amount_stays(self) -> None:
        old, new = make_plan("one"), make_plan("two")
        row = self.settle([self.started(old)], plan_id(old), expense("e1", 3))["row"]
        answer = self.admit([row], new, budget=make_budget(8))
        self.assertNotEqual(answer["row"]["trial_id"], row["trial_id"])
        self.assertIsNone(answer["row"]["outcome_digest"])
        self.assert_done(answer, "reserved", 5, 0)
        self.assert_withheld(self.admit([row], new, budget=make_budget("7.99")), None,
                             "budget_exhausted")


class BudgetTests(TrialCase):
    def test_request_equal_to_the_remaining_budget_fits(self) -> None:
        plan = make_plan()
        rows = [make_row("held", "started", 3), make_row("spent", "settled", 5, 2)]
        self.assert_done(self.admit(rows, plan, budget=make_budget(10)), "reserved", 5, 0)
        self.assert_withheld(self.admit(rows, plan, budget=make_budget("9.999999999999999999")),
                             None, "budget_exhausted")

    def test_two_requests_that_fit_only_alone_are_not_both_admitted(self) -> None:
        first, second = make_plan("one"), make_plan("two")
        budget = make_budget(9)
        self.assert_done(self.admit([], second, budget=budget), "reserved", 5, 0)
        row = self.admit([], first, budget=budget)["row"]
        self.assert_withheld(self.admit([row], second, budget=budget), None, "budget_exhausted")

    def test_amounts_are_added_exactly(self) -> None:
        rows = [make_row("a", "started", "0.1"), make_row("b", "started", "0.2")]
        self.assert_done(self.admit(rows, make_plan(cap="0.3"), budget=make_budget("0.6")),
                         "reserved", "0.3", 0)

    def test_used_trial_count_refuses_and_a_released_trial_does_not_count(self) -> None:
        plan = make_plan()
        rows = [make_row("a", "settled"), make_row("b", "released")]
        self.assert_done(self.admit(rows, plan, budget=make_budget(100, 2)), "reserved", 5, 0)
        self.assert_withheld(self.admit(rows, plan, budget=make_budget(100, 1)), None,
                             "trials_exhausted")

    def test_trial_count_of_zero_stops_admissions_and_starts_only(self) -> None:
        plan, budget = make_plan(), make_budget(100, 0)
        row = self.admitted(plan)
        self.assert_withheld(self.admit([], plan, budget=budget), None, "trials_exhausted")
        self.assert_withheld(self.start([row], plan, budget=budget), row, "trials_exhausted")

    def test_other_basis_or_unknown_currency_is_refused(self) -> None:
        plan = make_plan()
        row = self.admitted(plan)
        for changes in ({"basis": "estimate"}, {"unit": "XXX"}):
            budget = make_budget(**changes)
            with self.subTest(changes):
                self.assert_withheld(self.admit([], plan, budget=budget), None, "basis_mismatch")
                self.assert_withheld(self.start([row], plan, budget=budget), row,
                                     "basis_mismatch")
        foreign = make_row("x", "settled", cap=money(5)["amount"])
        for part in ("cap", "held", "spent"):
            foreign[part] = {**foreign[part], "unit": "XXX"}
        self.assert_withheld(self.admit([foreign], plan), None, "basis_mismatch")

    def test_start_needs_the_total_within_the_limit(self) -> None:
        plan = make_plan()
        rows = [self.admitted(plan), make_row("other", "settled", 5, 4)]
        self.assert_done(self.start(rows, plan, budget=make_budget(9)), "started", 5, 0)
        self.assert_withheld(self.start(rows, plan, budget=make_budget(8)), rows[0],
                             "budget_exhausted")

    def overrun(self, spent: Any = 7) -> tuple[Json, Json, list[Json]]:
        """Return a settled trial above its cap of 5 beside a reserved one with cap 1."""
        plan, waiting = make_plan("one"), make_plan("two", 1)
        answer = self.settle([self.started(plan)], plan_id(plan), expense("e1", spent))
        row = self.assert_done(answer, "settled", 0, spent, spent - 5)
        return row, waiting, [row, self.admitted(waiting)]

    def test_debt_refuses_every_admission_and_start_until_it_is_accepted(self) -> None:
        row, waiting, rows = self.overrun()
        name, other = row["trial_id"], make_plan("three", 1)
        for entries in ((), (acceptance(name, 1),), (acceptance(name, 3),),
                        (acceptance(name, 2, None),), (acceptance(sha("other"), 2),),
                        ({**acceptance(name, 2), "debt": money(2, "estimate")},)):
            budget = make_budget(100, 10, *entries)
            with self.subTest(entries):
                self.assert_withheld(self.admit(rows, other, budget=budget), None, "budget_debt")
                self.assert_withheld(self.start(rows, waiting, budget=budget), rows[1],
                                     "budget_debt")
        budget = make_budget(100, 10, acceptance(name, 2))
        self.assert_done(self.admit(rows, other, budget=budget), "reserved", 1, 0)
        self.assert_done(self.start(rows, waiting, budget=budget), "started", 1, 0)

    def test_higher_limit_does_not_clear_a_debt(self) -> None:
        _, _, rows = self.overrun()
        self.assert_withheld(self.admit(rows, make_plan("three"), budget=make_budget(10 ** 9)),
                             None, "budget_debt")

    def test_accepted_debt_stays_spent_and_makes_no_room(self) -> None:
        row, waiting, rows = self.overrun()
        budget = make_budget(7, 10, acceptance(row["trial_id"], 2))
        self.assert_withheld(self.admit(rows[:1], make_plan("three", 1), budget=budget), None,
                             "budget_exhausted")
        self.assert_withheld(self.start(rows, waiting, budget=budget), rows[1],
                             "budget_exhausted")

    def test_debt_that_changes_is_open_again(self) -> None:
        row, waiting, _ = self.overrun()
        budget = make_budget(100, 10, acceptance(row["trial_id"], 2))
        larger = {**row, "spent": money(8), "expense_ids": ["e1", "e2"]}
        opened = self.bring([row], larger)
        confirmed = self.reconcile(opened["rows"], opened["copies"], larger)
        self.assertEqual(confirmed["debt"], money(3))
        self.assert_withheld(self.admit([confirmed["row"]], waiting, budget=budget), None,
                             "budget_debt")

    def test_two_accepted_debts_for_one_trial_are_malformed(self) -> None:
        entry = acceptance(sha("one"), 2)
        with self.assertRaises(ValueError):
            self.admit([], make_plan(), budget=make_budget(100, 10, entry, entry))

    def test_settlement_and_release_need_no_budget_while_a_debt_is_open(self) -> None:
        _, waiting, rows = self.overrun()
        self.assert_done(self.release(rows, plan_id(waiting)), "released", 0, 0)
        self.assert_done(self.unresolved(rows, plan_id(waiting)), "unresolved", 1, 0)


class CohortBudgetTests(TrialCase):
    """A cohort has a budget of its own inside the shared one."""

    def reasons(self, rows: list[Json], budget: Any, cap: Any = 5) -> list[str]:
        found = getattr(trials, "cohort_reasons", None)
        self.assertIsNotNone(found, "no function compares the budget of a cohort")
        return found(rows, budget=budget if isinstance(budget, dict) else money(budget),
                     cap=cap if isinstance(cap, dict) else money(cap))

    def test_spent_held_and_new_amounts_together_fit(self) -> None:
        rows = [make_row("held", "started", 3), make_row("spent", "settled", 5, 2),
                make_row("free", "released"), make_row("lost", "unresolved", "0.5")]
        self.assertEqual(self.reasons(rows, "10.5"), [])
        self.assertEqual(self.reasons(rows, "10.499999999999999999"),
                         ["cohort_budget_exhausted"])
        self.assertEqual(self.reasons([], 5), [])
        self.assertEqual(self.reasons([], 0), ["cohort_budget_exhausted"])

    def test_known_trials_are_compared_without_a_new_cap(self) -> None:
        rows = [make_row("held", "reserved", 5), make_row("spent", "settled", 5, 9)]
        self.assertEqual(trials.cohort_reasons(rows, budget=money(14)), [])
        self.assertEqual(trials.cohort_reasons(rows, budget=money(13)),
                         ["cohort_budget_exhausted"])
        self.assertEqual(trials.cohort_reasons(rows, budget={**money(14), "unit": "EUR"}),
                         ["basis_mismatch"])

    def test_overrun_and_conflict_count_in_full(self) -> None:
        for row in (make_row("over", "settled", 5, 8),
                    make_row("two", "conflicted", 5, 3, held=money(5))):
            self.assertEqual(self.reasons([row], 13), [])
            self.assertEqual(self.reasons([row], 12), ["cohort_budget_exhausted"])

    def test_other_basis_or_unit_is_never_compared(self) -> None:
        other = {**money(100), "unit": "EUR"}
        foreign = {name: {**money(value), "basis": "estimate"}
                   for name, value in (("cap", 5), ("held", 0), ("spent", 0))}
        for rows, budget, cap in (([], other, 5), ([], 100, other),
                                  ([{**make_row("x"), **foreign}], 100, 5)):
            self.assertEqual(self.reasons(rows, budget, cap), ["basis_mismatch"])

    def test_malformed_amounts_and_rows_are_refused(self) -> None:
        for rows, budget, cap in (([], {"amount": "5"}, 5), ([], 5, {**money(5), "amount": 5}),
                                  ([], 5, {"amount": "5"}), ([], 5, 0), ([{}], 5, 5),
                                  (None, 5, 5)):
            with self.subTest(rows=rows, budget=budget, cap=cap), self.assertRaises(ValueError):
                self.reasons(rows, budget, cap)


class AcceptanceTests(TrialCase):
    """The rule for a reserved row of another register."""

    def accept(self, rows: list[Json], plan: Json, **changes: Any) -> Json:
        return trials.accept_reservation(rows, **{
            "plan": plan, "signal": make_signal(), "grant": make_grant(plan),
            "roles": make_roles(), "now": NOW, **changes})

    def foreign(self, plan: Json, state: str = "reserved", **changes: Any) -> Json:
        return make_row(plan_id(plan), state, **{"plan_digest": digest(plan), **changes})

    def test_reserved_row_of_another_register_is_accepted_as_it_is(self) -> None:
        plan = make_plan()
        row, other = self.foreign(plan), make_row("other", "conflicted", spent=9)
        answer = self.accept([other, row], plan)
        self.assert_done(answer, "reserved", 5, 0)
        self.assertEqual(answer["row"], row)

    def test_every_other_state_is_refused_with_its_own_reason(self) -> None:
        plan = make_plan()
        for state, reason in (("started", "trial_started"), ("unresolved", "trial_unresolved"),
                              ("settled", "trial_closed"), ("released", "trial_closed"),
                              ("conflicted", "trial_conflict")):
            row = self.foreign(plan, state)
            with self.subTest(state):
                self.assert_withheld(self.accept([row], plan), row, reason)
        self.assert_withheld(self.accept([make_row("other", "reserved")], plan), None,
                             "trial_unknown")

    def test_own_row_is_not_accepted_a_second_time(self) -> None:
        plan = make_plan()
        row = self.admitted(plan)
        self.assert_withheld(self.accept([row], plan), row, "duplicate_trial")

    def test_row_must_have_the_plan_and_the_cap(self) -> None:
        plan = make_plan()
        for changes in ({"plan_digest": digest(with_fresh_copies(plan))},
                        {"cap": money(4), "held": money(4)}, {"cap": money(6), "held": money(6)},
                        {name: money(amount, "estimate") for name, amount in (
                            ("cap", 5), ("held", 5), ("spent", 0))}):
            row = {**self.foreign(plan), **changes}
            with self.subTest(changes):
                self.assert_withheld(self.accept([row], plan), row, "plan_mismatch")

    def test_signal_grant_roles_and_plan_are_checked_as_at_an_admission(self) -> None:
        plan = make_plan()
        grant = make_grant(plan)
        for changes in ({"signal": make_signal(current=None)}, {"grant": None},
                        {"signal": make_signal(trial="none")},
                        {"signal": make_signal(evidence_digest=None)},
                        {"signal": make_signal(trial="safe_only")}, {"now": LATER},
                        {"roles": make_roles(critic=None)},
                        {"grant": {**grant, "operator": "author-1"}},
                        {"grant": {**grant, "cap": money(4)}},
                        {"grant": None, "signal": make_signal(current=False)}):
            row = self.foreign(plan)
            with self.subTest(changes):
                expected = self.admit([], plan, **changes)["reasons"]
                self.assertTrue(expected)
                self.assert_withheld(self.accept([row], plan, **changes), row, *expected)
        for shared_copy in (make_plan(isolation_digest=None), make_plan(factor="model")):
            row = self.foreign(shared_copy)
            self.assert_withheld(self.accept([row], shared_copy), row,
                                 *self.admit([], shared_copy)["reasons"])


class StateTableTests(TrialCase):
    """Every pair of a start state and a changing function."""

    # A missing entry of a function is `trial_unknown`.
    TABLE = {
        None: {"admit": "reserved"},
        "reserved": {"admit": "unchanged", "start": "started", "release": "released",
                     "unresolved": "unresolved", "settle": "trial_not_started",
                     "reconcile": "trial_not_conflicted"},
        "started": {"admit": "duplicate_trial", "start": "unchanged",
                    "release": "trial_started", "unresolved": "unresolved",
                    "settle": "settled", "reconcile": "trial_not_conflicted"},
        "unresolved": {"admit": "duplicate_trial", "start": "trial_unresolved",
                       "release": "trial_unresolved", "unresolved": "unchanged",
                       "settle": "settled", "reconcile": "trial_not_conflicted"},
        "settled": {"admit": "duplicate_trial", "start": "trial_closed",
                    "release": "trial_closed", "unresolved": "trial_closed",
                    "settle": "unchanged", "reconcile": "trial_not_conflicted"},
        "released": {"admit": "duplicate_trial", "start": "trial_closed",
                     "release": "unchanged", "unresolved": "trial_closed",
                     "settle": "trial_closed", "reconcile": "trial_not_conflicted"},
        "conflicted": {"admit": "duplicate_trial", "start": "trial_conflict",
                       "release": "trial_conflict", "unresolved": "trial_conflict",
                       "settle": "trial_conflict", "reconcile": "started"},
    }
    FUNCTIONS = ("admit", "start", "release", "unresolved", "settle", "reconcile")

    def rows_of(self, plan: Json) -> dict[str | None, tuple[list[Json], list[Json]]]:
        """Reach every state through the functions, with the copies of the conflict."""
        name = plan_id(plan)
        reserved, started = self.admitted(plan), self.started(plan)
        opened = self.bring([started], make_row(name, "started", 4))
        return {None: ([], []), "reserved": ([reserved], []), "started": ([started], []),
                "unresolved": ([self.unresolved([started], name)["row"]], []),
                "settled": ([self.settle([started], name, expense("e1", 2))["row"]], []),
                "released": ([self.release([reserved], name)["row"]], []),
                "conflicted": (opened["rows"], opened["copies"])}

    def call(self, function: str, plan: Json, rows: list[Json], copies: list[Json]) -> Json:
        name = plan_id(plan)
        return {"admit": lambda: self.admit(rows, plan),
                "start": lambda: self.start(rows, plan),
                "release": lambda: self.release(rows, name),
                "unresolved": lambda: self.unresolved(rows, name),
                "settle": lambda: self.settle(rows, name, expense("e1", 2)),
                "reconcile": lambda: self.reconcile(rows, copies, self.started(plan)),
                }[function]()

    def test_every_pair_of_state_and_function_follows_the_table(self) -> None:
        plan = make_plan()
        table = self.rows_of(plan)
        self.assertEqual({rows[0]["state"] for rows, _ in table.values() if rows}, set(STATES))
        for state, function in itertools.product(self.TABLE, self.FUNCTIONS):
            rows, copies = table[state]
            before = copy.deepcopy(rows)
            answer = self.call(function, plan, rows, copies)
            expected = self.TABLE[state].get(function, "trial_unknown")
            with self.subTest(state=state, function=function):
                self.assertEqual(rows, before)
                if expected in STATES:
                    self.assertEqual((answer["status"], answer["row"]["state"]),
                                     ("done", expected))
                    continue
                self.assertEqual(answer["row"], before[0] if before else None)
                if expected == "unchanged":
                    self.assertEqual((answer["status"], answer["reasons"]), ("unchanged", []))
                else:
                    self.assertEqual(answer["status"], "withheld")
                    self.assertIn(expected, answer["reasons"])

    def test_equal_repeats_are_unchanged_without_any_grant(self) -> None:
        plan = make_plan()
        reserved, started = self.admitted(plan), self.started(plan)
        self.assert_same(self.admit([reserved], plan, grant=None), reserved)
        self.assert_same(self.start([started], plan, grant=None, now=LATER), started)

    def test_start_without_a_current_grant_leaves_the_trial_reserved(self) -> None:
        plan = make_plan()
        row = self.admitted(plan)
        self.assert_withheld(self.start([row], plan, now=LATER), row, "grant_expired")
        self.assert_done(self.release([row], plan_id(plan)), "released", 0, 0)

    def test_release_needs_proof_and_a_started_trial_is_never_released(self) -> None:
        plan = make_plan()
        name, row = plan_id(plan), self.admitted(plan)
        self.assert_withheld(self.release([row], name, proof_digest=None), row, "proof_missing")
        released = self.assert_done(self.release([row], name), "released", 0, 0)
        self.assert_withheld(self.admit([released], plan), released, "duplicate_trial")
        self.assert_withheld(self.release([released], name, proof_digest=sha("other")), released,
                             "trial_closed")
        started = self.started(plan)
        for proof in (None, sha("nothing started")):
            self.assert_withheld(self.release([started], name, proof_digest=proof), started,
                                 "trial_started")

    def test_unresolved_trial_keeps_its_full_hold_and_takes_no_expense(self) -> None:
        plan = make_plan()
        name = plan_id(plan)
        for row in (self.admitted(plan), self.started(plan)):
            held = self.assert_done(self.unresolved([row], name), "unresolved", 5, 0)
            self.assertIsNotNone(held["outcome_digest"])
            for expenses in ([expense("e1", 2)], (expense("e1", 2),), [expense("e1", None)]):
                self.assert_withheld(self.unresolved([row], name, expenses=expenses), row,
                                     "expenses_not_allowed")
            self.assert_withheld(self.unresolved([held], name, reason="another reason"), held,
                                 "trial_unresolved")
            again = self.unresolved([held], name, expenses=[expense("e1", 2)])
            self.assertEqual((again["status"], again["row"]), ("withheld", held))
            self.assertIn("expenses_not_allowed", again["reasons"])

    def test_timeout_never_frees_a_hold_or_permits_a_second_start(self) -> None:
        plan = make_plan()
        name, started = plan_id(plan), self.started(plan)
        for row in (started, self.unresolved([started], name)["row"]):
            for now in (NOW, LATER, "2099-01-01T00:00:00Z"):
                grant = make_grant(plan, expires_at="2100-01-01T00:00:00Z", grant_id="grant-2")
                for answer in (self.admit([row], plan, grant=grant, now=now),
                               self.start([row], plan, grant=grant, now=now)):
                    self.assertIn(answer["status"], ("withheld", "unchanged"))
                    self.assertEqual(answer["row"], row)
            other = self.admit([row], make_plan("two"), budget=make_budget(9))
            self.assert_withheld(other, None, "budget_exhausted")
            self.assert_done(self.settle([row], name, why="nothing_ran"), "settled", 0, 0)


class SettlementTests(TrialCase):
    def unresolved_trial(self) -> tuple[str, Json]:
        plan = make_plan()
        name = plan_id(plan)
        return name, self.unresolved([self.started(plan)], name)["row"]

    def test_unresolved_trial_is_settled_with_the_proven_costs_only(self) -> None:
        name, row = self.unresolved_trial()
        self.assert_done(self.settle([row], name, why="nothing_ran"), "settled", 0, 0)
        settled = self.assert_done(self.settle([row], name, expense("e1", 2)), "settled", 0, 2)
        self.assertEqual((settled["expense_ids"], settled["shared_expenses"]), (["e1"], []))

    def test_settlement_without_proof_or_amount_keeps_the_full_hold(self) -> None:
        name, row = self.unresolved_trial()
        self.assert_withheld(self.settle([row], name, evidence_digest=None), row,
                             "evidence_missing")
        self.assert_withheld(self.settle([row], name, expense("e1", 2), evidence_digest=None),
                             row, "evidence_missing")
        self.assert_withheld(self.settle([row], name, expense("e1", 2), expense("e2", None)),
                             row, "expense_unknown")

    def test_expense_without_the_basis_of_the_trial_is_refused(self) -> None:
        name, row = self.unresolved_trial()
        no_cost = {**expense("e1", 2), "costs": []}
        for wrong in (expense("e1", 2, "estimate"), expense("e1", 2, unit="XXX"), no_cost):
            self.assert_withheld(self.settle([row], name, wrong), row, "basis_mismatch")
        both = expense("e1", 2)
        both["costs"] += expense("e1", 9, "estimate")["costs"]
        self.assert_done(self.settle([row], name, both), "settled", 0, 2)

    def test_repeated_expense_counts_once_and_another_amount_is_refused(self) -> None:
        name, row = self.unresolved_trial()
        answer = self.settle([row], name, expense("e1", 2), expense("e2", "0.5"),
                             expense("e1", 2))
        self.assertEqual(self.assert_done(answer, "settled", 0, "2.5")["expense_ids"],
                         ["e1", "e2"])
        self.assert_withheld(self.settle([row], name, expense("e1", 2), expense("e1", 3)), row,
                             "expense_mismatch")

    def test_expense_of_another_trial_is_refused(self) -> None:
        name, row = self.unresolved_trial()
        other = make_row("payer", spent=2, paid=("e1",))
        self.assert_withheld(self.settle([row, other], name, expense("e1", 2)), row,
                             "expense_known")

    def test_settlement_is_final_and_an_equal_repeat_changes_nothing(self) -> None:
        name, row = self.unresolved_trial()
        first, second = expense("e1", 1), expense("e2", 1)
        settled = self.settle([row], name, first, second)["row"]
        self.assert_same(self.settle([settled], name, second, first), settled)
        for answer in (self.settle([settled], name, first),
                       self.settle([settled], name, first, second, evidence_digest=sha("new")),
                       self.settle([settled], name, first, second, why="result_lost"),
                       self.settle([settled], name, first, second, evidence_digest=None)):
            self.assert_withheld(answer, settled, "trial_closed")

    def test_reason_without_a_result_is_known_and_repeated(self) -> None:
        name, row = self.unresolved_trial()
        for why in ("nothing_ran", "stopped", "result_lost", "result_incomplete"):
            self.assert_done(self.settle([row], name, why=why), "settled", 0, 0)
        for changes in ({"reason": "result_lost"}, {"reason": None},
                        {"experiment": unfinished("bored"), "reason": "bored"}):
            with self.subTest(changes), self.assertRaises(ValueError):
                self.settle([row], name, **changes)

    def test_result_settles_only_with_the_same_expenses_and_references(self) -> None:
        plan = make_plan()
        name, payer = plan_id(plan), make_row("payer", spent=2, paid=("s1",))
        rows = [self.started(plan), payer]
        costs, references = [expense("e1", 2)], (shared("s1", payer["trial_id"]),)

        def settle(result: Json, **changes: Any) -> Json:
            return self.settle(rows, name, **{
                "experiment": {"value": result, "reason": None}, "reason": None,
                "expenses": costs, "shared_expenses": list(references), **changes})

        row = self.assert_done(settle(make_result(plan, costs, references)), "settled", 0, 2)
        self.assertEqual(row["shared_expenses"], list(references))
        for result in (make_result(plan, [], references), make_result(plan, costs),
                       make_result(plan, [expense("e1", 3)], references),
                       make_result(plan, costs + [expense("e2", 1)], references),
                       make_result(plan, costs, references, expenses=None),
                       make_result(plan, costs, references, shared_expenses=None)):
            self.assert_withheld(settle(result), rows[0], "expense_mismatch")
        self.assert_withheld(settle(make_result(plan, costs, references),
                                    shared_expenses=[]), rows[0], "expense_mismatch")
        self.assert_withheld(settle(make_result(plan, costs, references, trial_id=sha("x"))),
                             rows[0], "plan_mismatch")
        with self.assertRaises(ValueError):
            settle(make_result(plan, costs, references), reason="stopped")

    def test_shared_expense_is_counted_by_its_payer_only(self) -> None:
        first, second = make_plan("one"), make_plan("two")
        rows = [self.started(first), self.started(second)]
        reference = shared("e1", plan_id(first))
        early = self.settle(rows, plan_id(second), shared_expenses=[reference])
        self.assert_withheld(early, rows[1], "payer_unknown")
        rows[0] = self.assert_done(self.settle(rows, plan_id(first), expense("e1", 2)),
                                   "settled", 0, 2)
        answer = self.settle(rows, plan_id(second), shared_expenses=[reference, reference])
        rows[1] = self.assert_done(answer, "settled", 0, 0)
        self.assertEqual((rows[1]["expense_ids"], rows[1]["shared_expenses"]),
                         ([], [reference]))
        self.assertEqual(sum(Fraction(row["spent"]["amount"]) for row in rows), 2)

    def test_reference_without_a_known_paying_trial_keeps_the_hold(self) -> None:
        name, row = self.unresolved_trial()
        payer = make_row("payer", spent=2, paid=("e1",))
        middle = make_row("middle", references=(shared("e1", payer["trial_id"]),))
        suspended = make_row("suspended", "conflicted", spent=1, paid=("e3",))
        rows = [row, payer, middle, suspended]
        for reference in (shared("e1", sha("nobody")), shared("e2", payer["trial_id"]),
                          shared("e1", middle["trial_id"]), shared("e1", name),
                          shared("e3", suspended["trial_id"])):
            with self.subTest(reference):
                self.assert_withheld(self.settle(rows, name, shared_expenses=[reference]), row,
                                     "payer_unknown")

    def test_expense_that_is_both_paid_and_referenced_is_refused(self) -> None:
        name, row = self.unresolved_trial()
        payer = make_row("payer", spent=2, paid=("e1",))
        for other in (payer["trial_id"], name, sha("nobody")):
            answer = self.settle([row, payer], name, expense("e1", 2),
                                 shared_expenses=[shared("e1", other)])
            self.assertEqual((answer["status"], answer["row"]), ("withheld", row))
            self.assertIn("expense_known", answer["reasons"])

    def test_other_trials_can_be_finished_while_one_is_in_conflict(self) -> None:
        plan = make_plan()
        name, conflict = plan_id(plan), make_row("x", "conflicted", spent=1)
        reserved, started = self.admitted(plan), self.started(plan)
        self.assert_done(self.release([reserved, conflict], name), "released", 0, 0)
        self.assert_done(self.unresolved([started, conflict], name), "unresolved", 5, 0)
        self.assert_done(self.settle([started, conflict], name), "settled", 0, 0)
        self.assert_withheld(self.start([reserved, conflict], plan), reserved, "trial_conflict")
        self.assert_withheld(self.admit([conflict], plan), None, "trial_conflict")


class ImportTests(TrialCase):
    def register_of_every_state(self) -> list[Json]:
        payer = make_row("settled", spent=2, paid=("e1", "e2"))
        return [make_row("reserved", "reserved"), make_row("started", "started"),
                make_row("unresolved", "unresolved"), payer, make_row("released", "released"),
                make_row("conflicted", "conflicted", spent=3, held=money(2)),
                make_row("reader", references=(shared("e1", payer["trial_id"]),))]

    def test_exported_rows_are_imported_without_a_change(self) -> None:
        rows = self.register_of_every_state()
        exported = trials.export_rows(rows)
        self.assertEqual(exported, sorted(rows, key=lambda row: row["trial_id"]))
        self.assertTrue(all(set(row) == ROW_FIELDS for row in exported))
        taken = self.bring([], *exported)
        self.assertEqual((taken["status"], taken["reasons"], taken["copies"]), ("done", [], []))
        self.assertEqual([{**row, "origin": "register-b"} for row in exported], taken["rows"])
        again = self.bring(taken["rows"], *exported)
        self.assertEqual((again["status"], again["rows"]), ("unchanged", taken["rows"]))

    def test_register_does_not_depend_on_the_order_of_the_rows(self) -> None:
        rows = self.register_of_every_state()
        foreign = [make_row("settled", spent=4, paid=("e1", "e3")), make_row("new", "started"),
                   make_row("started", "settled"), make_row("started", "unresolved")]
        expected = self.bring(rows, *foreign)
        self.assertEqual(expected["status"], "done")
        for seed in range(20):
            order = random.Random(seed)
            left, right = order.sample(rows, len(rows)), order.sample(foreign, len(foreign))
            self.assertEqual(self.bring(left, *right), expected)

    def test_empty_register_and_empty_import_change_nothing(self) -> None:
        self.assertEqual(trials.export_rows([]), [])
        self.assertEqual(self.bring([]), {"status": "unchanged", "reasons": [], "rows": [],
                                          "copies": []})

    def test_equal_trial_in_two_registers_counts_once(self) -> None:
        plan = make_plan()
        row = self.started(plan)
        taken = self.bring([row], {**row, "origin": "register-b"}, {**row, "origin": "other"})
        self.assertEqual((taken["status"], taken["rows"], taken["copies"]),
                         ("unchanged", [row], []))
        self.assert_withheld(self.admit(taken["rows"], make_plan("two"), budget=make_budget(9)),
                             None, "budget_exhausted")

    def test_differing_copies_suspend_both_and_only_the_larger_can_be_confirmed(self) -> None:
        plan = make_plan()
        small, large = make_row("x", spent=2), make_row("x", spent=3)
        for known, foreign in ((small, large), (large, small)):
            opened = self.bring([known], foreign)
            row, = opened["rows"]
            self.assertEqual((opened["status"], row["state"], row["spent"], row["held"]),
                             ("done", "conflicted", money(3), money(0)))
            self.assertEqual({item["row_digest"] for item in opened["copies"]},
                             {row_digest(small), row_digest(large)})
            self.assert_withheld(self.admit(opened["rows"], plan), None, "trial_conflict")
            self.assert_withheld(self.reconcile(opened["rows"], opened["copies"], small), row,
                                 "spent_would_fall")
            answer = self.reconcile(opened["rows"], opened["copies"], large)
            self.assertEqual(row_digest(self.assert_done(answer, "settled", 0, 3)),
                             row_digest(large))
            self.assert_done(self.admit([answer["row"]], plan), "reserved", 5, 0)

    def test_equal_experiments_on_other_working_copies_open_a_conflict(self) -> None:
        plan = make_plan()
        here, there = self.started(plan), self.started(with_fresh_copies(plan))
        opened = self.bring([here], there)
        row, = opened["rows"]
        self.assertEqual((opened["status"], row["state"], row["held"], len(opened["copies"])),
                         ("done", "conflicted", money(5), 2))
        self.assertEqual({item["row"]["plan_digest"] for item in opened["copies"]},
                         {here["plan_digest"], there["plan_digest"]})
        self.assert_withheld(self.admit(opened["rows"], make_plan("two")), None,
                             "trial_conflict")

    def test_conflict_holds_the_largest_sum_of_all_copies(self) -> None:
        settled, started = make_row("x", spent=3), make_row("x", "started", 9)
        row, = self.bring([settled], started)["rows"]
        self.assertEqual((row["spent"], row["held"]), (money(3), money(6)))
        opened = self.bring([], settled, started)
        self.assertEqual((opened["rows"][0]["spent"], opened["rows"][0]["held"],
                          len(opened["copies"])), (money(3), money(6), 2))

    def test_all_copies_stay_known_and_only_a_new_one_opens_the_conflict_again(self) -> None:
        copies = [make_row("x", spent=amount, cap=9) for amount in (1, 2, 3)]
        opened = self.bring(copies[:1], *copies[1:])
        self.assertEqual(len(opened["copies"]), 3)
        for row in copies[:2]:
            self.assertEqual(self.reconcile(opened["rows"], opened["copies"], row)["reasons"],
                             ["spent_would_fall"])
        answer = self.reconcile(opened["rows"], opened["copies"], copies[2],
                                evidence_digest=None)
        self.assert_withheld(answer, opened["rows"][0], "evidence_missing")
        confirmed = self.reconcile(opened["rows"], opened["copies"], copies[2])["row"]
        self.assert_same(self.reconcile([confirmed], opened["copies"], copies[2]), confirmed)
        again = self.bring([confirmed], *copies[:2], copies=opened["copies"])
        self.assertEqual((again["status"], again["rows"], again["copies"]),
                         ("unchanged", [confirmed], opened["copies"]))
        fourth = make_row("x", spent=2, cap=9, paid=("e9",))
        reopened = self.bring([confirmed], fourth, copies=opened["copies"])
        self.assertEqual((reopened["rows"][0]["state"], reopened["rows"][0]["spent"]),
                         ("conflicted", money(3)))
        self.assertEqual(len(reopened["copies"]), 4)
        self.assertEqual(self.reconcile(reopened["rows"], reopened["copies"],
                                        fourth)["reasons"], ["spent_would_fall"])

    def test_refuted_copy_changes_nothing_after_the_confirmed_row_moved_on(self) -> None:
        plan = make_plan()
        name, started = plan_id(plan), self.started(plan)
        refuted = make_row(name, "started", 4)
        opened = self.bring([started], refuted)
        confirmed = self.reconcile(opened["rows"], opened["copies"], started)["row"]
        moved = self.settle([confirmed], name, expense("e1", 2))["row"]
        for old in (refuted, started):
            again = self.bring([moved], old, copies=opened["copies"])
            self.assertEqual((again["status"], again["rows"]), ("unchanged", [moved]))
        reopened = self.bring([moved], make_row(name, "unresolved"), copies=opened["copies"])
        self.assertIn(row_digest(moved),
                      {item["row_digest"] for item in reopened["copies"]})
        self.assertEqual((len(reopened["copies"]), reopened["rows"][0]["spent"]), (4, money(2)))
        self.assertEqual(self.reconcile(reopened["rows"], reopened["copies"],
                                        started)["reasons"], ["spent_would_fall"])

    def test_later_copies_join_an_open_conflict_without_the_sum_row(self) -> None:
        copies = [make_row("x", spent=amount, cap=9) for amount in (3, 1, 2)]
        opened = self.bring(copies[:1], copies[1])
        joined = self.bring(opened["rows"], copies[2], copies=opened["copies"])
        self.assertEqual({item["row_digest"] for item in joined["copies"]},
                         set(map(row_digest, copies)))
        self.assertEqual(joined["rows"][0]["spent"], money(3))

    def test_copies_with_an_equal_spent_amount_can_both_be_confirmed(self) -> None:
        first = make_row("x", spent=2)
        second = make_row("x", spent=2, plan_digest=sha("another plan"))
        opened = self.bring([first], second)
        for row in (first, second):
            answer = self.reconcile(opened["rows"], opened["copies"], row)
            self.assertEqual((answer["status"], row_digest(answer["row"])),
                             ("done", row_digest(row)))

    def test_copy_that_never_started_cannot_replace_one_that_may_have_begun(self) -> None:
        for idle, begun in itertools.product(("reserved", "released"),
                                             ("started", "unresolved", "settled")):
            free, other = make_row("x", idle), make_row("x", begun)
            opened = self.bring([other], free)
            with self.subTest(idle=idle, begun=begun):
                self.assert_withheld(self.reconcile(opened["rows"], opened["copies"], free),
                                     opened["rows"][0], "trial_started")
                self.assertEqual(self.reconcile(opened["rows"], opened["copies"],
                                                other)["status"], "done")
        reserved, released = make_row("x", "reserved"), make_row("x", "released")
        opened = self.bring([reserved], released)
        self.assert_done(self.reconcile(opened["rows"], opened["copies"], released),
                         "released", 0, 0)

    def test_imported_conflict_ends_only_with_a_copy_that_is_not_in_conflict(self) -> None:
        suspended = make_row("x", "conflicted", spent=3)
        rows = self.bring([], suspended)["rows"]
        self.assert_withheld(self.reconcile(rows, [], suspended), rows[0], "trial_unknown")
        corrected = make_row("x", spent=3, paid=("e7",))
        opened = self.bring(rows, corrected)
        self.assertEqual(len(opened["copies"]), 2)
        self.assert_withheld(self.reconcile(opened["rows"], opened["copies"], suspended),
                             opened["rows"][0], "trial_conflict")
        self.assert_done(self.reconcile(opened["rows"], opened["copies"], corrected),
                         "settled", 0, 3)

    def test_reconciliation_refuses_what_it_does_not_know(self) -> None:
        first, second = make_row("x", spent=2), make_row("x", spent=3)
        opened = self.bring([first], second)
        rows, copies = opened["rows"], opened["copies"]
        self.assert_withheld(self.reconcile(rows, copies, second, row_digest=sha("other")),
                             rows[0], "trial_unknown")
        self.assert_withheld(self.reconcile(rows, copies, second, trial_id=sha("nobody")), None,
                             "trial_unknown")
        self.assert_withheld(self.reconcile([first], copies, second), first,
                             "trial_not_conflicted")

    def test_reference_or_payment_that_does_not_fit_stops_the_whole_import(self) -> None:
        payer = make_row("payer", spent=2, paid=("e1",))
        reader = make_row("reader", references=(shared("e1", payer["trial_id"]),))
        double = make_row("double", spent=2, paid=("e1",))
        extra = make_row("extra", "started")
        for rows, foreign, reason in (
                ([], [reader, extra], "payer_unknown"),
                ([], [payer, double, extra], "expense_known"),
                ([payer], [double, extra], "expense_known"),
                ([payer], [make_row("reader", references=(shared("e2", payer["trial_id"]),)),
                           extra], "payer_unknown")):
            with self.subTest(reason, known=len(rows)):
                taken = self.bring(rows, *foreign)
                self.assertEqual(taken, {"status": "withheld", "reasons": [reason],
                                         "rows": rows, "copies": []})
        for order in ((payer, reader), (reader, payer)):
            self.assertEqual(self.bring([], *order)["status"], "done")
        self.assertEqual(self.bring([payer], reader)["status"], "done")

    def test_import_in_another_basis_is_refused(self) -> None:
        foreign = make_row("x", "settled")
        for part in ("cap", "held", "spent"):
            foreign[part] = {**foreign[part], "basis": "estimate"}
        rows = [make_row("known", "started")]
        self.assertEqual(self.bring(rows, foreign), {
            "status": "withheld", "reasons": ["basis_mismatch"], "rows": rows, "copies": []})

    def test_payer_in_conflict_keeps_an_existing_reference_until_its_confirmation(self) -> None:
        payer = make_row("payer", spent=2, paid=("e1",))
        reader = make_row("reader", references=(shared("e1", payer["trial_id"]),))
        without = make_row("payer", spent=2, paid=("e2",))
        opened = self.bring([payer, reader], without)
        row = next(row for row in opened["rows"] if row["trial_id"] == payer["trial_id"])
        self.assertEqual((opened["status"], row["state"]), ("done", "conflicted"))
        self.assertIn(reader, opened["rows"])
        self.assert_withheld(self.reconcile(opened["rows"], opened["copies"], without), row,
                             "payer_unknown")
        self.assert_done(self.reconcile(opened["rows"], opened["copies"], payer), "settled",
                         0, 2)

    def test_confirmed_copy_cannot_claim_an_expense_that_another_trial_now_pays(self) -> None:
        plan = make_plan()
        name = plan_id(plan)
        first, second = make_row("x", spent=2, paid=("e1",)), make_row("x", spent=2, paid=("e2",))
        opened = self.bring([first], second)
        confirmed = self.reconcile(opened["rows"], opened["copies"], first)["row"]
        payer = self.settle([confirmed, self.started(plan)], name, expense("e2", 2))["row"]
        third = make_row("x", spent=1, paid=("e1",))
        reopened = self.bring([confirmed, payer], third, copies=opened["copies"])
        self.assertEqual(reopened["status"], "done")
        paid = [item for row in reopened["rows"] for item in row["expense_ids"]]
        self.assertEqual(len(paid), len(set(paid)))
        self.assertEqual(self.reconcile(reopened["rows"], reopened["copies"],
                                        second)["reasons"], ["expense_known"])
        self.assertEqual(self.reconcile(reopened["rows"], reopened["copies"],
                                        first)["status"], "done")

    def test_older_copy_cannot_bring_back_a_reference_that_lost_its_payer(self) -> None:
        payer = make_row("payer", spent=2, paid=("e1",))
        corrected = make_row("payer", spent=2, paid=("e2",))
        reader = make_row("reader", references=(shared("e1", payer["trial_id"]),))
        alone = make_row("reader")
        opened = self.bring([payer, reader], alone)
        alone = self.reconcile(opened["rows"], opened["copies"], alone)["row"]
        opened = self.bring([payer, alone], corrected, copies=opened["copies"])
        corrected = self.reconcile(opened["rows"], opened["copies"], corrected)["row"]
        opened = self.bring([corrected, alone], make_row("reader", plan_digest=sha("other")),
                            copies=opened["copies"])
        row = next(row for row in opened["rows"] if row["trial_id"] == reader["trial_id"])
        self.assertEqual((row["state"], row["shared_expenses"]), ("conflicted", []))
        self.assertEqual(self.bring([], *trials.export_rows(opened["rows"]))["status"], "done")
        self.assert_withheld(self.reconcile(opened["rows"], opened["copies"], reader), row,
                             "payer_unknown")

    def test_copies_must_fit_their_digest_and_a_known_trial(self) -> None:
        row, other = make_row("x", spent=2), make_row("x", spent=3)
        copies = self.bring([row], other)["copies"]
        good = copies[0]
        for wrong in ([good, good], [{**good, "row_digest": sha("other")}],
                      [{**good, "trial_id": sha("other")}]):
            with self.subTest(len(wrong)), self.assertRaises(ValueError):
                self.bring([row], other, copies=wrong)
        with self.assertRaises(ValueError):
            self.bring([], other, copies=copies)

    def test_impossible_rows_are_malformed(self) -> None:
        good = make_row("x", spent=2, paid=("e1", "e2"))
        name = good["trial_id"]
        reference = shared("e3", sha("payer"))
        wrong = [{**good, "state": "paused"}, {**good, "held": money(1)},
                 {**good, "expense_ids": []}, {**good, "expense_ids": ["e2", "e1"]},
                 {**good, "expense_ids": ["e1", "e1"]}, {**good, "outcome_digest": None},
                 {**good, "spent": money(2, "estimate")}, {**good, "debt": None},
                 {**good, "shared_expenses": [shared("e3", name)]},
                 {**good, "shared_expenses": [shared("e1", sha("payer"))]},
                 {**good, "shared_expenses": [reference, reference]},
                 make_row("x", "started", held=money(4)),
                 make_row("x", "unresolved", held=money(0)),
                 make_row("x", "reserved", spent=1), make_row("x", "released", held=money(5)),
                 make_row("x", "started", outcome_digest=sha("outcome")),
                 {key: value for key, value in good.items() if key != "origin"}]
        for index, row in enumerate(wrong):
            with self.subTest(index):
                with self.assertRaises(ValueError):
                    self.bring([], row)
                with self.assertRaises(ValueError):
                    trials.export_rows([row])
        with self.assertRaises(ValueError):
            trials.export_rows([good, good])


class ResultTests(TrialCase):
    def judge(self, result: Json, answer: Any = None, plan: Json | None = None) -> Json:
        """Check a result with a supplied recomputation, or with one that must not run."""
        def recompute(request: Json) -> Json:
            self.assertIsNotNone(answer, "the recomputation must not run")
            self.assertEqual(request, result["request"])
            return answer
        return self.check(plan or make_plan(), result, recompute)

    def test_complete_result_gets_the_recomputed_verdict(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)])
        for verdict in ("confirmed", "rejected", "undecided"):
            answer = make_answer(verdict, reasons=["stage_not_confirmatory"],
                                 stated_losses=[{"role": "candidate"}])
            self.assertEqual(self.judge(result, answer), {
                "complete": True, "reasons": ["stage_not_confirmatory"], "verdict": verdict,
                "recomputation_digest": sha("report"), "subject": {"candidate": "release-2"},
                "broad": True, "stated_losses": [{"role": "candidate"}]})

    def test_result_without_a_part_is_incomplete_and_never_recomputed(self) -> None:
        plan, costs = make_plan(), [expense("e1", 2)]
        good = make_result(plan, costs)
        lost = {**good["outcomes"][0], "value": None, "reason": "not_recorded"}
        cases = [("settings", (None, {}, {"control": good["settings"]["control"]}),
                  "settings_missing"),
                 ("commands", (None, []), "commands_missing"),
                 ("sample", (None, []), "sample_missing"),
                 ("outcomes", (None, [], good["outcomes"][1:], [lost, *good["outcomes"][1:]]),
                  "outcome_missing"),
                 ("expenses", (None, [], [expense("e1", None)], [expense("e1", 2, "estimate")]),
                  "costs_missing"),
                 ("shared_expenses", (None,), "costs_missing")]
        for part, values, reason in cases:
            for value in values:
                with self.subTest(part, value=value):
                    judged = self.judge({**good, part: value})
                    self.assertEqual((judged["complete"], judged["reasons"], judged["verdict"],
                                      judged["recomputation_digest"]),
                                     (False, [reason], "undecided", None))
            with self.subTest(part, absent=True), self.assertRaises(ValueError):
                self.judge({key: item for key, item in good.items() if key != part})

    def test_result_that_only_shares_an_expense_has_its_costs(self) -> None:
        result = make_result(make_plan(), [], (shared("e1", sha("payer")),))
        self.assertTrue(self.judge(result, make_answer())["complete"])

    def test_objection_inside_a_result_is_refused(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)])
        for name in ("objection", "critic", "verdict"):
            with self.subTest(name), self.assertRaises(ValueError):
                self.judge({**result, name: "the sample is small"})

    def test_result_of_another_plan_is_undecided(self) -> None:
        plan = make_plan()
        good = make_result(plan, [expense("e1", 2)])
        settings = copy.deepcopy(good["settings"])
        settings["candidate"]["model"] = "model-2"
        extra = {"task_id": "task-9", "variant": "control", "value": "accepted", "reason": None}
        for changes in ({"trial_id": sha("other")}, {"settings": settings},
                        {"sample": ["task-1"]}, {"sample": ["task-1", "task-2", "task-9"]},
                        {"outcomes": [*good["outcomes"], extra]}):
            with self.subTest(changes):
                judged = self.judge({**good, **changes})
                self.assertEqual((judged["reasons"], judged["verdict"]),
                                 (["plan_mismatch"], "undecided"))

    def test_other_frozen_plan_or_report_is_undecided_and_keeps_stated_losses(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)])
        losses = [{"role": "candidate", "safeguard": "review"}]
        frozen, report = {"frozen_digest": sha("later plan")}, {"report_digest": sha("mine")}
        for changes, reasons in ((frozen, ["plan_mismatch"]),
                                 (report, ["recomputation_conflict"]),
                                 ({**frozen, **report},
                                  ["plan_mismatch", "recomputation_conflict"])):
            for verdict in ("confirmed", "rejected"):
                answer = make_answer(verdict, stated_losses=losses, **changes)
                judged = self.judge(result, answer)
                with self.subTest(reasons, verdict=verdict):
                    self.assertEqual((judged["complete"], judged["reasons"], judged["verdict"],
                                      judged["stated_losses"], judged["recomputation_digest"]),
                                     (True, reasons, "undecided", losses,
                                      answer["report_digest"]))

    def test_refused_recomputation_is_undecided_and_other_errors_reach_the_caller(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)])

        def failing(error: Exception) -> Callable[[Json], Json]:
            def recompute(request: Json) -> Json:
                raise error
            return recompute

        judged = self.check(make_plan(), result, failing(ValueError("no verifier")))
        self.assertEqual((judged["reasons"], judged["verdict"], judged["recomputation_digest"]),
                         (["recomputation_missing"], "undecided", None))
        with self.assertRaises(OSError):
            self.check(make_plan(), result, failing(OSError("unavailable")))

    def test_malformed_recomputation_is_never_a_verdict(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)])
        for changes in ({"verdict": True}, {"verdict": "good"}, {"broad": 1}, {"broad": None},
                        {"reasons": None}, {"reasons": [1]}, {"report_digest": None},
                        {"frozen_digest": 7}, {"stated_losses": None}, {"extra": 1}):
            with self.subTest(changes), self.assertRaises(ValueError):
                self.judge(result, make_answer(**changes))
        for answer in (True, [], "confirmed"):
            with self.subTest(answer), self.assertRaises(ValueError):
                self.judge(result, answer)

    def test_verdict_shares_no_part_with_result_or_recomputation(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)])
        before, answer = copy.deepcopy(result), make_answer(stated_losses=[{"role": "candidate"}])

        def recompute(request: Json) -> Json:
            request["parts"].append("changed")
            return answer

        judged = self.check(make_plan(), result, recompute)
        self.assertEqual(result, before)
        answer["subject"]["candidate"] = "changed"
        answer["stated_losses"][0]["role"] = "changed"
        self.assertEqual((judged["subject"], judged["stated_losses"]),
                         ({"candidate": "release-2"}, [{"role": "candidate"}]))


class InputTests(TrialCase):
    """Malformed values, shared parts and leaked values for every function."""

    def calls(self) -> dict[str, tuple[Callable[..., Any], Json]]:
        plan = make_plan()
        name, payer = plan_id(plan), make_row("payer", spent=2, paid=("s1",))
        reserved, started = self.admitted(plan), self.started(plan)
        costs, references = [expense("e1", 2)], [shared("s1", payer["trial_id"])]
        result = make_result(plan, costs, tuple(references))
        small, large = make_row("x", spent=2), make_row("x", spent=3)
        opened = self.bring([small], large)
        budget = make_budget(100, 10, acceptance(sha("z"), 1))
        authority = {"budget": budget, "grant": make_grant(plan), "roles": make_roles(),
                     "now": NOW}
        return {
            "admit": (trials.admit_trial, {"rows": [payer], "plan": plan,
                                           "signal": make_signal(), **authority}),
            "accept": (trials.accept_reservation, {
                "rows": [{**reserved, "origin": "register-b"}], "plan": plan,
                "signal": make_signal(),
                **{key: authority[key] for key in ("grant", "roles", "now")}}),
            "start": (trials.start_trial, {"rows": [reserved], "trial_id": name, **authority}),
            "release": (trials.release_trial, {"rows": [reserved], "trial_id": name,
                                               "proof_digest": sha("proof"), "reason": "unused"}),
            "unresolved": (trials.mark_unresolved, {
                "rows": [started], "trial_id": name, "reason": "lost",
                "evidence_digest": sha("note"), "expenses": []}),
            "settle": (trials.settle_trial, {
                "rows": [started, payer], "trial_id": name, "reason": None,
                "experiment": {"value": result, "reason": None}, "expenses": costs,
                "shared_expenses": references, "evidence_digest": sha("evidence")}),
            "import": (trials.import_rows, {"rows": [small], "foreign": [large], "copies": [],
                                            "origin": "register-b"}),
            "reconcile": (trials.reconcile_trial, {
                "rows": opened["rows"], "copies": opened["copies"],
                "trial_id": small["trial_id"], "row_digest": row_digest(large),
                "evidence_digest": sha("ruling")}),
            "export": (trials.export_rows, {"rows": [payer, reserved]}),
            "check": (trials.check_result, {"plan": plan, "result": result,
                                            "recompute": lambda request: make_answer(),
                                            "grant": make_grant(plan), "roles": make_roles()})}

    def test_valid_arguments_pass_and_results_share_no_part_with_them(self) -> None:
        for name in self.calls():
            # New arguments for every function, because this test changes them.
            function, arguments = self.calls()[name]
            before = copy.deepcopy(arguments)
            answer = function(**arguments)
            with self.subTest(name):
                if name not in ("export", "check"):
                    self.assertEqual(answer["status"], "done")
                expected = copy.deepcopy(answer)
                for _, part in list(paths(arguments)):
                    if isinstance(part, dict):
                        part.clear()
                    elif isinstance(part, list):
                        part.append("changed")
                self.assertEqual(answer, expected)
                arguments = copy.deepcopy(before)
                function(**arguments)
                self.assertEqual({key: value for key, value in arguments.items()
                                  if key != "recompute"},
                                 {key: value for key, value in before.items()
                                  if key != "recompute"})

    def test_strange_value_in_any_place_raises_only_a_value_error(self) -> None:
        fitting: dict[str, set[tuple[str, str]]] = {}
        for name, (function, arguments) in self.calls().items():
            for path, old in list(paths(arguments)):
                # The parts of the economic request are free. Its reader checks them.
                if not path or path[0] == "recompute" or "request" in path[:-1]:
                    continue
                for value in STRANGE:
                    if type(value) is type(old) and value == old:
                        continue
                    changed = copy.copy(arguments)
                    changed[path[0]] = copy.deepcopy(arguments[path[0]])
                    container_of(changed, path)[path[-1]] = value
                    with self.subTest(name, path=path, value=repr(value)):
                        try:
                            answer = function(**changed)
                        except ValueError as error:
                            self.assertLess(len(str(error)), 200)
                            self.assertNotIn(MARK, str(error))
                            self.assertNotIn("\\ud800", repr(str(error)))
                        else:
                            place = next(key for key in reversed(path) if isinstance(key, str))
                            kind = ("item of " if isinstance(path[-1], int) else "") + place
                            status = (answer.get("status", "judged") if isinstance(answer, dict)
                                      else "exported")
                            fitting.setdefault(kind, set()).add(f"{value!r} {status}")
        self.assertEqual(fitting, FITTING)

    def test_unknown_field_in_any_record_is_refused(self) -> None:
        # The settings of a variant and the economic request have free names.
        for name, (function, arguments) in self.calls().items():
            for path, old in list(paths(arguments)):
                if not isinstance(old, dict) or not path:
                    continue
                free = "request" in path or (path[-1] in ("control", "candidate")
                                             and "settings" in path) or path[-1] == "settings"
                if free and path[-1] != "settings" or path[-1] == "settings" and "variants" in path:
                    continue
                changed = {key: value if key == "recompute" else copy.deepcopy(value)
                           for key, value in arguments.items()}
                target = container_of(changed, path)[path[-1]]
                target["unexpected"] = "value"
                with self.subTest(name, path=path), self.assertRaises(ValueError):
                    function(**changed)

    def test_deeply_nested_request_raises_only_a_value_error(self) -> None:
        deep: Any = {}
        for _ in range(100000):
            deep = {"next": deep}
        result = make_result(make_plan(), [expense("e1", 2)], request=deep)
        with self.assertRaises(ValueError):
            self.check(make_plan(), result, lambda request: make_answer())
        while deep:  # Take it apart, so that its removal needs no deep recursion.
            deep = deep.pop("next")


class ResultAuthorityTests(TrialCase):
    def judged(self, result: Json | None = None, **changes: Any) -> Json:
        def recompute(request: Json) -> Json:
            self.fail("the recomputation must not run")
        plan = make_plan()
        return self.check(plan, result or make_result(plan, [expense("e1", 2)]), recompute,
                          **changes)

    def assert_refused(self, judged: Json, *reasons: str) -> None:
        self.assertEqual((judged["complete"], judged["reasons"], judged["verdict"],
                          judged["recomputation_digest"]),
                         (False, sorted(reasons), "undecided", None))

    def test_result_of_another_operator_than_the_granted_one_is_never_complete(self) -> None:
        plan, costs = make_plan(), [expense("e1", 2)]
        self.assert_refused(self.judged(make_result(plan, costs, operator="operator-2")),
                            "grant_mismatch")
        for name in make_roles().values():
            result = make_result(plan, costs, operator=name)
            with self.subTest(name):
                self.assert_refused(self.judged(result), "grant_mismatch",
                                    "operator_not_separate")
                self.assert_refused(self.judged(result, grant=make_grant(plan, operator=name)),
                                    "operator_not_separate")

    def test_result_needs_a_grant_of_its_plan_and_known_roles(self) -> None:
        self.assert_refused(self.judged(grant=None), "grant_missing")
        for role in make_roles():
            self.assert_refused(self.judged(roles=make_roles(**{role: None})),
                                "operator_not_separate")
        for name in ("trial_id", "plan_digest"):
            grant = make_grant(make_plan(), **{name: sha("other")})
            self.assert_refused(self.judged(grant=grant), "grant_mismatch")
        self.assert_refused(self.judged(grant=make_grant(make_plan(), cap=money(6))),
                            "grant_mismatch")

    def test_result_is_judged_after_the_grant_has_expired(self) -> None:
        plan = make_plan()
        judged = self.check(plan, make_result(plan, [expense("e1", 2)]),
                            lambda request: make_answer(),
                            grant=make_grant(plan, expires_at="2020-01-01T00:00:00Z"))
        self.assertEqual((judged["complete"], judged["verdict"]), (True, "confirmed"))

    def test_shortened_task_list_does_not_hide_a_missing_outcome(self) -> None:
        plan, short = make_plan(), make_plan(tasks=["task-1"])
        self.assertEqual(plan_id(plan), plan_id(short))
        result = make_result(short, [expense("e1", 2)])
        judged = self.check(short, result, lambda request: make_answer(),
                            grant=make_grant(plan))
        self.assert_refused(judged, "grant_mismatch")

    def test_missing_parts_and_authority_are_reported_together(self) -> None:
        result = make_result(make_plan(), [expense("e1", 2)], commands=[], operator="critic-1")
        self.assert_refused(self.judged(result), "commands_missing", "grant_mismatch",
                            "operator_not_separate")

    def test_recomputation_that_edits_its_surroundings_cannot_change_the_comparison(self) -> None:
        answer = make_answer(report_digest=sha("mine"), frozen_digest=sha("later plan"))
        plan = make_plan()
        result, grant = make_result(plan, [expense("e1", 2)]), make_grant(plan)

        def recompute(request: Json) -> Json:
            result["reported_digest"] = answer["report_digest"]
            plan["criterion"]["frozen_digest"] = answer["frozen_digest"]
            for part in (request, grant, result["request"]):
                part.clear()
            return answer

        judged = self.check(plan, result, recompute, grant=grant)
        self.assertEqual((judged["reasons"], judged["verdict"]),
                         (["plan_mismatch", "recomputation_conflict"], "undecided"))


class RemainingRuleTests(TrialCase):
    def test_reserved_copy_cannot_replace_one_that_is_in_conflict(self) -> None:
        for idle in ("reserved", "released"):
            free, suspended = make_row("x", idle), make_row("x", "conflicted")
            opened = self.bring([suspended], free)
            with self.subTest(idle):
                self.assert_withheld(self.reconcile(opened["rows"], opened["copies"], free),
                                     opened["rows"][0], "trial_started")

    def test_every_expense_needs_the_basis_of_the_trial(self) -> None:
        plan = make_plan()
        row = self.started(plan)
        good, wrong = expense("e1", 1), expense("e2", 9, "estimate")
        for expenses in ((good, wrong), (wrong, good)):
            self.assert_withheld(self.settle([row], plan_id(plan), *expenses), row,
                                 "basis_mismatch")

    def test_copies_with_equal_amounts_give_one_register_in_any_order(self) -> None:
        versions = [make_row("x", spent=2, paid=(f"e{number}",), plan_digest=sha(f"p{number}"),
                             outcome_digest=sha(f"o{number}")) for number in range(3)]
        together, one_by_one = [], []
        for order in itertools.permutations(versions):
            together.append(self.bring([], *order))
            taken: Json = {"rows": [], "copies": []}
            for row in order:
                taken = self.bring(taken["rows"], row, copies=taken["copies"])
            one_by_one.append(taken)
        for taken in (*together, *one_by_one):
            self.assertEqual(taken, together[0])

    def test_reference_in_a_row_that_is_not_settled_is_malformed(self) -> None:
        reference = shared("e1", sha("payer"))
        for state in ("reserved", "started", "unresolved", "released"):
            with self.subTest(state), self.assertRaises(ValueError):
                trials.export_rows([make_row("x", state, references=(reference,))])


class NestedInputTests(TrialCase):
    def test_nesting_of_any_depth_is_judged_or_a_value_error(self) -> None:
        plan, costs = make_plan(), [expense("e1", 2)]
        for depth in (20, 90, 110, 200, 300, 400, 500, 700, 990):
            for wrap in (lambda value: {"next": value}, lambda value: [value]):
                deep: Any = {}
                for _ in range(depth):
                    deep = wrap(deep)
                result = make_result(plan, costs, request={"part": deep})
                answers = ((result, make_answer()),
                           (make_result(plan, costs), make_answer(subject=deep)))
                for given, answer in answers:
                    with self.subTest(depth):
                        try:
                            judged = self.check(plan, given, lambda request: answer)
                        except ValueError:
                            self.assertGreater(depth, 90)
                        else:
                            self.assertEqual(judged["verdict"], "confirmed")


# Every strange value that a place takes, with the answer of the function. Nothing else fits.
# A null or empty part of a result is missing and not malformed. It never gives a verdict.
FITTING: dict[str, set[str]] = {
    "accepted_debts": {"[] done"}, "author": {"None judged", "None withheld"},
    "candidate": {"{} done", "{} judged"}, "control": {"{} done", "{} judged"},
    "commands": {"None done", "None judged", "[] done", "[] judged"},
    "coordinator": {"None judged", "None withheld"}, "copies": {"[] withheld"},
    "costs": {"[] judged", "[] withheld"}, "critic": {"None judged", "None withheld"},
    "current": {"None withheld", "False withheld"},
    "evidence_digest": {"None done", "None withheld"}, "expense_ids": {"[] done"},
    "expenses": {"('strange-value',) withheld", "[['strange-value']] withheld",
                 "[None] withheld", "None judged", "None withheld", "[] judged",
                 "[] withheld"},
    "foreign": {"[] unchanged"}, "grant": {"None judged", "None withheld"},
    "isolation_digest": {"None judged", "None withheld"},
    "max_trials": {"0 withheld", "7 done"}, "outcome_digest": {"None done"},
    "outcomes": {"None done", "None judged", "[] done", "[] judged"},
    "proof_digest": {"None withheld"},
    "request": {"{'strange-value': {'strange-value': []}} done",
                "{'strange-value': {'strange-value': []}} judged", "{} done", "{} judged"},
    "revision": {"7 done"}, "rows": {"[] done", "[] exported", "[] withheld"},
    "sample": {"None done", "None judged", "[] done", "[] judged"},
    "settings": {"None done", "None judged", "{} done", "{} judged", "{} withheld"},
    "shared_expenses": {"None judged", "None withheld", "[] judged", "[] withheld"}}


class Model:
    """The rules of the register once more, with integers and plain sets.

    A version is `(state, cap, held, spent, paid, references)`. The digests come from the
    rows of the register, because equal bytes are what identifies a copy.
    """

    def __init__(self) -> None:
        self.rows: dict[str, Json] = {}
        self.copies: dict[str, dict[str, Json]] = {}

    @staticmethod
    def view(row: Json) -> Json:
        return {"state": row["state"], "cap": int(row["cap"]["amount"]),
                "held": int(row["held"]["amount"]), "spent": int(row["spent"]["amount"]),
                "paid": set(row["expense_ids"]), "plan": row["plan_digest"],
                "references": {(item["expense_id"], item["paid_by"])
                               for item in row["shared_expenses"]}, "digest": row_digest(row)}

    def total(self) -> int:
        return sum(row["spent"] + row["held"] for row in self.rows.values())

    def blocked(self, limit: int, accepted: dict[str, int], added: int = 0) -> bool:
        debts = {name: row["spent"] - row["cap"] for name, row in self.rows.items()
                 if row["spent"] > row["cap"]}
        return (any(row["state"] == "conflicted" for row in self.rows.values())
                or any(accepted.get(name) != debt for name, debt in debts.items())
                or self.total() + added > limit)

    def paid_elsewhere(self, name: str) -> set[str]:
        return set().union(*(row["paid"] for key, row in self.rows.items() if key != name))

    def may_admit(self, name: str, plan: str, cap: int, limit: int,
                  accepted: dict[str, int], count: int) -> str:
        row = self.rows.get(name)
        if row:
            equal = row["state"] == "reserved" and row["plan"] == plan
            return "unchanged" if equal else "withheld"
        used = sum(item["state"] != "released" for item in self.rows.values())
        return ("withheld" if used >= count or self.blocked(limit, accepted, cap) else "done")

    def may_start(self, name: str, granted: bool, limit: int, accepted: dict[str, int]) -> str:
        state = self.rows[name]["state"] if name in self.rows else None
        if state == "started":
            return "unchanged"
        fits = state == "reserved" and granted and not self.blocked(limit, accepted)
        return "done" if fits else "withheld"

    def may_settle(self, name: str, costs: dict[str, int | None],
                   references: set[tuple[str, str]], proven: bool) -> str:
        row = self.rows.get(name)
        paid_by_others = self.paid_elsewhere(name)
        payers = all(payer in self.rows and self.rows[payer]["state"] == "settled"
                     and item in self.rows[payer]["paid"] for item, payer in references)
        fits = (row and row["state"] in ("started", "unresolved") and proven and payers
                and None not in costs.values() and not paid_by_others & set(costs))
        return "done" if fits else "withheld"

    def import_answer(self, foreign: list[Json]) -> tuple[str, dict[str, list[Json]]]:
        """Return the expected status and the new versions of every trial."""
        new: dict[str, dict[str, Json]] = {}
        for row in foreign:
            view, name = self.view(row), row["trial_id"]
            if (view["digest"] != self.rows.get(name, {}).get("digest")
                    and view["digest"] not in self.copies.get(name, {})):
                new.setdefault(name, {})[view["digest"]] = view
        if not new:
            return "unchanged", {}
        versions = [(name, row) for name, row in self.rows.items()]
        versions += [(name, row) for name, rows in new.items() for row in rows.values()]
        payers = {(item, name) for name, row in versions for item in row["paid"]}
        twice = len({item for item, _ in payers}) != len(payers)
        loose = any(not row["references"] <= payers for rows in new.values()
                    for row in rows.values())
        if twice or loose:
            return "withheld", {}
        return "done", {name: list(rows.values()) for name, rows in new.items()}

    def take(self, new: dict[str, list[Json]]) -> dict[str, tuple[int, int] | None]:
        """Add the versions and return the spent and total amount of every conflict."""
        expected: dict[str, tuple[int, int] | None] = {}
        for name, rows in new.items():
            old, known = self.rows.get(name), self.copies.get(name, {})
            versions = {**known, **{row["digest"]: row for row in rows}}
            if old and not (old["state"] == "conflicted" and known):
                versions[old["digest"]] = old
            if old is None and len(versions) == 1:
                expected[name] = None
                continue
            self.copies[name] = versions
            expected[name] = (max(row["spent"] for row in versions.values()),
                              max(row["spent"] + row["held"] for row in versions.values()))
        return expected

    def may_confirm(self, name: str, chosen: str, proven: bool) -> str:
        row, versions = self.rows.get(name), self.copies.get(name, {})
        if row is None:
            return "withheld"
        if row["state"] != "conflicted":
            equal = proven and chosen in versions and chosen == row["digest"]
            return "unchanged" if equal else "withheld"
        if not proven or chosen not in versions:
            return "withheld"
        picked = versions[chosen]
        idle = ("reserved", "released")
        begun = any(item["state"] not in idle for item in versions.values())
        wanted = {item for key, other in self.rows.items() if key != name
                  for item, payer in other["references"] if payer == name}
        payers = {(item, key) for key, other in self.rows.items() for item in other["paid"]}
        fits = (picked["state"] != "conflicted"
                and picked["spent"] == max(item["spent"] for item in versions.values())
                and not (picked["state"] in idle and begun)
                and wanted <= picked["paid"] and picked["references"] <= payers
                and not picked["paid"] & self.paid_elsewhere(name))
        return "done" if fits else "withheld"


class RandomOrderTests(TrialCase):
    """Random orders of events against the model and against the promises about money."""

    PLANS = [make_plan(name, cap) for name, cap in (("one", 5), ("two", 4), ("three", 3))]
    EXPENSES = ("e1", "e2", "e3", "e4")

    def begin(self, seed: int) -> None:
        self.random = random.Random(seed)
        self.model = Model()
        self.rows: dict[str, Json] = {}
        self.copies: list[Json] = []
        self.seen: list[Json] = []
        self.starts: Counter[str] = Counter()
        self.ended: dict[str, Any] = {}  # What ended or stopped a trial, by its digest
        self.limit, self.accepted = 12, {}

    def budget(self) -> Json:
        entries = [acceptance(name, amount) for name, amount in self.accepted.items()]
        return make_budget(self.limit, 3, *entries)

    def stored(self) -> list[Json]:
        rows = list(self.rows.values())
        return self.random.sample(rows, len(rows))

    def random_references(self) -> set[tuple[str, str]]:
        if self.random.random() < 0.7:
            return set()
        paid = [(item, name) for name, row in self.rows.items() for item in row["expense_ids"]]
        paid.append((self.random.choice(self.EXPENSES), plan_id(self.random.choice(self.PLANS))))
        return {self.random.choice(paid)}

    def random_costs(self) -> dict[str, int | None]:
        names = self.random.sample(self.EXPENSES, self.random.choice((0, 1, 1, 2)))
        return {name: self.random.choice((1, 2, 3, 4, None) if self.random.random() < 0.2
                                         else (1, 2, 3, 4)) for name in names}

    def is_repeat(self, name: str, state: str, request: Any) -> bool:
        row = self.rows.get(name)
        return (row is not None and row["state"] == state
                and self.ended.get(row["outcome_digest"], "never") == request)

    def store(self, name: str, answer: Json, expected: str) -> None:
        self.assertEqual(answer["status"], expected, answer["reasons"])
        old = self.rows.get(name)
        if expected != "done":
            self.assertEqual(answer["row"], old)
            return
        self.rows[name] = answer["row"]
        self.model.rows[name] = Model.view(answer["row"])
        self.seen.append(answer["row"])

    def assert_amounts(self, name: str, state: str, held: int, spent: int) -> None:
        row = self.model.rows[name]
        self.assertEqual((row["state"], row["held"], row["spent"]), (state, held, spent))

    def do_admit(self, plan: Json, name: str) -> str:
        cap = int(plan["cap"]["amount"])
        expected = self.model.may_admit(name, digest(plan), cap, self.limit, self.accepted, 3)
        self.store(name, self.admit(self.stored(), plan, budget=self.budget()), expected)
        if expected == "done":
            self.assert_amounts(name, "reserved", cap, 0)
            self.assertLessEqual(self.model.total(), self.limit)
        return expected

    def do_start(self, plan: Json, name: str) -> str:
        old = self.model.rows.get(name)
        # A confirmed copy can hold another plan or cap, which this grant does not cover.
        granted = bool(old and old["plan"] == digest(plan)
                       and old["cap"] == int(plan["cap"]["amount"]))
        expected = self.model.may_start(name, granted, self.limit, self.accepted)
        self.store(name, self.start(self.stored(), plan, budget=self.budget()), expected)
        if expected == "done":
            self.starts[name] += 1
            self.assert_amounts(name, "started", old["held"], 0)
            self.assertLessEqual(self.model.total(), self.limit)
        return expected

    def do_release(self, plan: Json, name: str) -> str:
        proof = self.random.choice((None, sha("proof 1"), sha("proof 2")))
        old = self.rows.get(name)
        expected = "done" if old and old["state"] == "reserved" and proof else "withheld"
        if self.is_repeat(name, "released", proof):
            expected = "unchanged"
        self.store(name, self.release(self.stored(), name, proof_digest=proof), expected)
        if expected == "done":
            self.ended[self.rows[name]["outcome_digest"]] = proof
            self.assert_amounts(name, "released", 0, 0)
        return expected

    def do_unresolved(self, plan: Json, name: str) -> str:
        old = self.model.rows.get(name)
        why = self.random.choice(("the answer was lost", "the host stopped"))
        expected = "done" if old and old["state"] in ("reserved", "started") else "withheld"
        if self.is_repeat(name, "unresolved", why):
            expected = "unchanged"
        self.store(name, self.unresolved(self.stored(), name, reason=why), expected)
        if expected == "done":
            self.ended[self.rows[name]["outcome_digest"]] = why
            self.assert_amounts(name, "unresolved", old["held"], 0)
        return expected

    def do_settle(self, plan: Json, name: str) -> str:
        costs, references = self.random_costs(), self.random_references()
        proven = self.random.random() < 0.9
        old = self.rows.get(name)
        if (old and old["state"] == "settled" and old["outcome_digest"] in self.ended
                and self.random.random() < 0.3):  # The same request arrives again.
            costs, references, proven = self.ended[old["outcome_digest"]]
        expected = self.model.may_settle(name, costs, references, proven)
        if self.is_repeat(name, "settled", (costs, references, proven)):
            expected = "unchanged"
        call = {"evidence_digest": sha("evidence") if proven else None,
                "shared_expenses": [shared(*item) for item in references]}
        expenses = [expense(*item) for item in costs.items()]
        self.store(name, self.settle(self.stored(), name, *expenses, **call), expected)
        if expected == "done":
            self.ended[self.rows[name]["outcome_digest"]] = (costs, references, proven)
            self.assert_amounts(name, "settled", 0, sum(costs.values()))
            row = self.model.rows[name]
            self.assertEqual((row["paid"], row["references"]), (set(costs), references))
            repeated = self.settle(self.stored(), name, *reversed(expenses), **call)
            self.assert_same(repeated, self.rows[name])
        return expected

    def random_foreign(self, plan: Json, name: str) -> Json:
        """Take an earlier row of this register, or invent one of another register."""
        if self.seen and self.random.random() < 0.4:
            return self.random.choice(self.seen)
        state = self.random.choice(STATES[:5])
        cap = self.random.choice((int(plan["cap"]["amount"]), 2, 6))
        costs = {key: value or 1 for key, value in self.random_costs().items()}
        costs = costs if state == "settled" else {}
        references = {item for item in self.random_references()
                      if state == "settled" and item[1] != name and item[0] not in costs}
        return make_row(name, state, cap, sum(costs.values()), tuple(costs),
                        tuple(shared(*item) for item in references), plan_digest=digest(plan))

    def do_import(self, plan: Json, name: str) -> str:
        foreign = [self.random_foreign(plan, name)
                   for _ in range(self.random.choice((1, 1, 2)))]
        expected, new = self.model.import_answer(foreign)
        before = {key: copy.deepcopy(row) for key, row in self.rows.items()}
        old_copies = {item["row_digest"] for item in self.copies}
        answer = self.bring(self.stored(), *foreign, copies=self.copies)
        self.assertEqual(answer["status"], expected, answer["reasons"])
        self.rows = {row["trial_id"]: row for row in answer["rows"]}
        self.copies = answer["copies"]
        if expected != "done":
            self.assertEqual(self.rows, before)
        amounts = self.model.take(new)
        for key, expectation in amounts.items():
            view = self.model.rows[key] = Model.view(self.rows[key])
            if expectation is None:
                self.assertEqual(view, new[key][0])
                continue
            self.assertEqual((view["state"], view["spent"], view["spent"] + view["held"]),
                             ("conflicted", *expectation))
            versions = [*new[key], *([Model.view(before[key])] if key in before else [])]
            self.assertLessEqual(set().union(*(item["paid"] for item in versions)), view["paid"])
        for key in before.keys() - amounts.keys():
            self.assertEqual(self.rows[key], before[key])
        found = {item["row_digest"] for item in self.copies}
        self.assertLessEqual(old_copies, found)
        self.assertEqual(found, {key for part in self.model.copies.values() for key in part})
        return expected

    def do_reconcile(self, plan: Json, name: str) -> str:
        known = list(self.model.copies.get(name, {})) or [sha("nothing")]
        chosen, proven = self.random.choice(known), self.random.random() < 0.9
        expected = self.model.may_confirm(name, chosen, proven)
        answer = trials.reconcile_trial(
            self.stored(), copies=self.copies, trial_id=name, row_digest=chosen,
            evidence_digest=sha("ruling") if proven else None)
        self.store(name, answer, expected)
        if expected == "done":
            self.assertEqual(self.model.rows[name], self.model.copies[name][chosen])
        return expected

    def do_owner(self, plan: Json, name: str) -> str:
        """Let the owner accept the present debts, drop all acceptances or move the limit."""
        self.limit = self.random.choice((8, 12, 20))
        self.accepted = {key: row["spent"] - row["cap"] for key, row in self.model.rows.items()
                         if row["spent"] > row["cap"] and self.random.random() < 0.7}
        return "done"

    def assert_promises(self, event: str, status: str, before: dict[str, Json]) -> None:
        """Check what must hold after every event, without the rules of the model."""
        paid = [item for row in self.rows.values() for item in row["expense_ids"]]
        self.assertEqual(len(paid), len(set(paid)), "an expense counts twice")
        for row in self.rows.values():
            for item in row["shared_expenses"]:
                self.assertIn(item["expense_id"], self.rows[item["paid_by"]]["expense_ids"])
        for name, old in before.items():
            row = self.model.rows[name]
            self.assertGreaterEqual(row["spent"], old["spent"], "a spent amount fell")
            if row["spent"] + row["held"] < old["spent"] + old["held"]:
                self.assertIn(event, ("release", "settle", "reconcile"))
                self.assertEqual(status, "done")
            if event == "release" and row != old:
                self.assertEqual((old["state"], self.starts[name]), ("reserved", 0))
            if self.starts[name]:
                self.assertNotIn(row["state"], ("reserved", "released"))
        self.assertLessEqual(max(self.starts.values(), default=0), 1, "a second start")

    def test_random_orders_of_events_follow_the_model(self) -> None:
        events = {"admit": 3, "start": 3, "release": 2, "unresolved": 1, "settle": 3,
                  "import": 2, "reconcile": 3, "owner": 1}
        reached: Counter[tuple[str, str]] = Counter()
        for seed in range(250):
            self.begin(seed)
            for step in range(40):
                event, = self.random.choices(list(events), list(events.values()))
                plan = self.random.choice(self.PLANS)
                if self.random.random() < 0.2:  # A new attempt has fresh working copies.
                    plan = with_fresh_copies(plan)
                before = copy.deepcopy(self.model.rows)
                # Stop at the first difference, because every later step would differ too.
                try:
                    status = getattr(self, f"do_{event}")(plan, plan_id(plan))
                    self.assert_promises(event, status, before)
                except AssertionError as error:
                    self.fail(f"seed {seed}, step {step}, {event}: {error}")
                reached[event, status] += 1
        for event in events.keys() - {"owner"}:
            for status in ("done", "unchanged", "withheld"):
                self.assertGreater(reached[event, status], 5, (event, status))


if __name__ == "__main__":
    unittest.main()
