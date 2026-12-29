#!/usr/bin/env python3
"""Offline checks for the local cost and acceptance report of one delivery."""
from __future__ import annotations

import copy
from fractions import Fraction
import importlib.util
import itertools
import json
from pathlib import Path
from types import ModuleType
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/retro_delivery.py"
Json = dict[str, Any]


def load_module(path: Path) -> ModuleType | None:
    """Load the module under test, or None while its file does not exist."""
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


delivery = load_module(MODULE)


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str) -> Json:
    return {"value": None, "reason": reason}


def cost(value: str | None, *, basis: str = "billed", unit: str = "USD",
         reason: str | None = None) -> Json:
    return {"basis": basis, "unit": unit, "value": value, "reason": reason}


def expected(attempt_id: str, *, parent: str | None = None, result_id: str = "result-1") -> Json:
    return {"attempt_id": attempt_id, "result_id": result_id, "parent_attempt_id": parent}


def observed(attempt_id: str, *, parent: str | None = None, result_id: str = "result-1",
             status: str = "completed") -> Json:
    return {"attempt_id": attempt_id, "result_id": result_id, "parent_attempt_id": parent,
            "run_id": f"run-{attempt_id}", "role": "implementer", "phase": "execution",
            "status": known(status), "model": known("model-a")}


def response_key(response_id: str, *, provider: str = "provider-a",
                 scope: str = "account-a") -> Json:
    return {"provider": provider, "provider_scope": scope, "response_id": response_id}


def response(response_id: str, attempt_id: str, *costs: Json, provider: str = "provider-a",
             scope: str = "account-a") -> Json:
    return {**response_key(response_id, provider=provider, scope=scope), "attempt_id": attempt_id,
            "usage": {"input_tokens": known(100), "output_tokens": known(20)},
            "costs": list(costs)}


def subtotal(subtotal_id: str, attempt_id: str, amount: str, covered: list[str] | None) -> Json:
    """Build a subtotal whose verified coverage is None when its breakdown is unknown."""
    keys = None if covered is None else [response_key(item) for item in covered]
    coverage = known(keys) if keys is not None else unknown("breakdown-unavailable")
    return {"subtotal_id": subtotal_id, "attempt_id": attempt_id, "costs": [cost(amount)],
            "coverage": coverage}


def shared(expense_id: str, amount: str, **shares: str) -> Json:
    return {"expense_id": expense_id, "costs": [cost(amount)],
            "coverage": [{"attempt_id": attempt_id, "share": share}
                         for attempt_id, share in shares.items()]}


def envelope(expected_attempts: list[Json], observed_attempts: list[Json],
             responses: list[Json] | None = None, *, subtotals: list[Json] | None = None,
             shared_expenses: list[Json] | None = None) -> Json:
    results = sorted({item["result_id"] for item in expected_attempts} | {"result-1"})
    return {"schema_version": 1, "kind": "delivery", "project_id": "project-a",
            "task_id": "task-a", "generation": 1,
            "source_revision": "a" * 40, "delivery_revision": "b" * 40,
            "cutoff": "2026-01-03T00:00:00Z", "observation_end": "2026-01-02T00:00:00Z",
            "assignments": [{"result_id": item, "required_obligation_ids": ["technical"]}
                            for item in results],
            "expected_attempts": expected_attempts, "observed_attempts": observed_attempts,
            "responses": responses or [], "subtotals": subtotals or [],
            "shared_expenses": shared_expenses or []}


def family_envelope(*, coordinator_response: bool = False) -> Json:
    """Two children under a coordinator, a repeated record, a subtotal and a failed retry."""
    links = [("coordinator", None), ("child-1", "coordinator"), ("child-2", "coordinator"),
             ("retry", "coordinator")]
    responses = [response("r-1", "child-1", cost("2")), response("r-2", "child-2", cost("3")),
                 response("r-1", "child-1", cost("2")), response("r-3", "retry", cost("4"))]
    if coordinator_response:
        responses.append(response("r-4", "coordinator", cost("1")))
    return envelope(
        [expected(name, parent=parent) for name, parent in links],
        [observed(name, parent=parent, status="failed" if name == "retry" else "completed")
         for name, parent in links],
        responses, subtotals=[subtotal("s-1", "coordinator", "5", ["r-1", "r-2"])])


def single_envelope(*responses: Json) -> Json:
    return envelope([expected("a")], [observed("a")],
                    list(responses) or [response("r-1", "a", cost("2"))])


class DeliveryCase(unittest.TestCase):
    """Give every check a readable failure while the module is incomplete."""

    def call(self, name: str, *arguments: Any) -> Any:
        if delivery is None:
            self.fail("scripts/retro_delivery.py is not implemented")
        function = getattr(delivery, name, None)
        if function is None:
            self.fail(f"scripts/retro_delivery.py does not define {name}")
        return function(*arguments)

    def reconcile(self, value: Json) -> Json:
        return self.call("reconcile_expenses", value)

    def assert_rejected(self, value: Any) -> None:
        with self.assertRaises(ValueError):
            self.call("validate_delivery", value)
        with self.assertRaises(ValueError):
            self.reconcile(value)

    def assert_totals(self, view: Json, *amounts: tuple[str, str, str]) -> None:
        self.assertEqual(view["totals"], [{"basis": basis, "unit": unit, "amount": amount}
                                          for basis, unit, amount in amounts])

    def assert_conflict(self, view: Json, kind: str, *claims: tuple[str, Json]) -> None:
        """Require one conflict of this kind that retains exactly these source records."""
        matching = [item for item in view["conflicts"] if item["kind"] == kind]
        self.assertEqual(len(matching), 1, view["conflicts"])
        self.assertCountEqual(matching[0]["claims"],
                              [{"kind": name, "record": record} for name, record in claims])
        self.assertIs(view["comparable"], False)


class ExpenseTotalTests(DeliveryCase):
    def test_inclusive_subtotal_and_duplicate_add_nothing_to_known_total(self) -> None:
        view = self.reconcile(family_envelope())
        self.assert_totals(view, ("billed", "USD", "9"))
        self.assertEqual(view["conflicts"], [])
        self.assertEqual(view["excluded_subtotal_ids"], ["s-1"])
        self.assertIs(view["comparable"], True)

    def test_separate_coordinator_response_raises_known_total(self) -> None:
        view = self.reconcile(family_envelope(coordinator_response=True))
        self.assert_totals(view, ("billed", "USD", "10"))
        self.assertIs(view["comparable"], True)

    def test_repeated_inclusive_subtotals_add_nothing(self) -> None:
        value = family_envelope()
        value["subtotals"] += [copy.deepcopy(value["subtotals"][0]),
                               subtotal("s-2", "coordinator", "5", ["r-2", "r-1"])]
        view = self.reconcile(value)
        self.assert_totals(view, ("billed", "USD", "9"))
        self.assertEqual(view["excluded_subtotal_ids"], ["s-1", "s-2"])
        self.assertIs(view["comparable"], True)

    def test_unsuccessful_attempts_each_contribute_their_expense_once(self) -> None:
        amounts = {"cancelled": "1", "failed": "2", "quota_stopped": "4",
                   "owner_interrupted": "8", "rejected": "16"}
        records = [response(f"r-{status}", status, cost(amount))
                   for status, amount in amounts.items()]
        view = self.reconcile(envelope([expected(status) for status in amounts],
                                       [observed(status, status=status) for status in amounts],
                                       records + copy.deepcopy(records)))
        self.assert_totals(view, ("billed", "USD", "31"))
        self.assertCountEqual([item["attempt_ids"] for item in view["expense_references"]],
                              [[status] for status in amounts])
        self.assertIs(view["comparable"], True)

    def test_price_bases_and_units_keep_separate_totals(self) -> None:
        view = self.reconcile(single_envelope(
            response("r-1", "a", cost("2"), cost("7", basis="estimate"), cost("3", unit="EUR")),
            response("r-2", "a", cost("0.5"), cost("1", basis="estimate"), cost("4", unit="EUR"))))
        self.assert_totals(view, ("billed", "EUR", "7"), ("billed", "USD", "2.5"),
                           ("estimate", "USD", "8"))

    def test_same_response_id_in_other_provider_scope_is_a_distinct_expense(self) -> None:
        view = self.reconcile(single_envelope(
            response("r-1", "a", cost("2")), response("r-1", "a", cost("3"), scope="account-b"),
            response("r-1", "a", cost("4"), provider="provider-b")))
        self.assert_totals(view, ("billed", "USD", "9"))
        self.assertEqual(view["conflicts"], [])

    def test_decimal_amounts_of_any_length_are_added_exactly(self) -> None:
        tiny = "0." + "0" * 5000 + "1"
        cases = [(("0.1", "0.2"), "0.3"), (("9" * 5000, "1"), "1" + "0" * 5000),
                 (("1", tiny), "1" + tiny[1:]), (("0", "0"), "0")]
        for (first, second), total in cases:
            with self.subTest(lengths=(len(first), len(second))):
                view = self.reconcile(single_envelope(response("r-1", "a", cost(first)),
                                                      response("r-2", "a", cost(second))))
                self.assertTrue(view["totals"] == [{"basis": "billed", "unit": "USD",
                                                    "amount": total}], "inexact total")


class ConflictTests(DeliveryCase):
    def test_different_amounts_for_one_response_are_both_quarantined(self) -> None:
        first, second = response("r-1", "a", cost("2")), response("r-1", "a", cost("7"))
        view = self.reconcile(single_envelope(first, second, response("r-2", "a", cost("4"))))
        self.assert_totals(view, ("billed", "USD", "4"))
        self.assert_conflict(view, "response_identity", ("response", first), ("response", second))

    def test_one_response_claimed_by_unrelated_attempts_is_quarantined(self) -> None:
        first, second = response("r-1", "a", cost("2")), response("r-1", "b", cost("2"))
        view = self.reconcile(envelope(
            [expected("a"), expected("b")], [observed("a"), observed("b")],
            [first, second, response("r-2", "a", cost("4")), response("r-3", "b", cost("8"))]))
        self.assert_totals(view, ("billed", "USD", "12"))
        self.assert_conflict(view, "response_identity", ("response", first), ("response", second))

    def test_one_response_claimed_by_an_attempt_and_its_parent_is_quarantined(self) -> None:
        links = [("parent", None), ("child", "parent")]
        first, second = (response("r-1", name, cost("2")) for name, _ in links)
        view = self.reconcile(envelope(
            [expected(name, parent=parent) for name, parent in links],
            [observed(name, parent=parent) for name, parent in links],
            [first, second, response("r-2", "child", cost("4"))]))
        self.assert_totals(view, ("billed", "USD", "4"))
        self.assert_conflict(view, "response_identity", ("response", first), ("response", second))

    def test_subtotal_without_breakdown_is_quarantined_with_its_possible_items(self) -> None:
        item, claim = response("r-1", "child", cost("2")), subtotal("s-1", "parent", "5", None)
        links = [("parent", None), ("child", "parent"), ("other", None)]
        view = self.reconcile(envelope(
            [expected(name, parent=parent) for name, parent in links],
            [observed(name, parent=parent) for name, parent in links],
            [item, response("r-2", "other", cost("4"))], subtotals=[claim]))
        self.assert_totals(view, ("billed", "USD", "4"))
        self.assertEqual(view["excluded_subtotal_ids"], [])
        self.assert_conflict(view, "subtotal_breakdown_unknown",
                             ("subtotal", claim), ("response", item))

    def test_partially_overlapping_subtotal_is_quarantined(self) -> None:
        item, claim = response("r-1", "a", cost("2")), subtotal("s-1", "a", "5", ["r-1", "r-9"])
        value = single_envelope(item, response("r-2", "a", cost("4")))
        value["subtotals"] = [claim]
        view = self.reconcile(value)
        self.assert_totals(view, ("billed", "USD", "4"))
        self.assert_conflict(view, "subtotal_overlap", ("subtotal", claim), ("response", item))

    def test_subtotal_that_differs_from_its_items_is_quarantined(self) -> None:
        item, claim = response("r-1", "a", cost("2")), subtotal("s-1", "a", "5", ["r-1"])
        value = single_envelope(item, response("r-2", "a", cost("4")))
        value["subtotals"] = [claim]
        view = self.reconcile(value)
        self.assert_totals(view, ("billed", "USD", "4"))
        self.assert_conflict(view, "subtotal_mismatch", ("subtotal", claim), ("response", item))

    def test_subtotal_that_cannot_be_checked_stays_visible_with_its_items(self) -> None:
        claim, clean = subtotal("s-1", "a", "5", ["r-1", "r-2"]), response("r-2", "a", cost("3"))
        first, second = response("r-1", "a", cost("2")), response("r-1", "a", cost("7"))
        unpriced = response("r-1", "a", cost(None, reason="price-unavailable"))
        for kind, records in (("subtotal_overlap", [first, second]),
                              ("subtotal_mismatch", [unpriced])):
            with self.subTest(kind=kind):
                value = single_envelope(clean, *records)
                value["subtotals"] = [claim]
                view = self.reconcile(value)
                self.assertEqual(view["totals"], [])
                self.assertEqual(view["excluded_subtotal_ids"], [])
                self.assert_conflict(view, kind, ("subtotal", claim), ("response", clean),
                                     *(("response", record) for record in records))

    def test_subtotal_covering_a_response_outside_its_attempt_is_quarantined(self) -> None:
        cases = {"unrelated attempt": (None, "a", "b"), "parent attempt": ("a", "a", "b")}
        for name, (parent, owner, claimant) in cases.items():
            with self.subTest(name=name):
                item = response("r-1", owner, cost("2"))
                claim = subtotal("s-1", claimant, "2", ["r-1"])
                view = self.reconcile(envelope(
                    [expected("a"), expected("b", parent=parent)],
                    [observed("a"), observed("b", parent=parent)],
                    [item, response("r-2", "a", cost("4"))], subtotals=[claim]))
                self.assert_totals(view, ("billed", "USD", "4"))
                self.assertEqual(view["excluded_subtotal_ids"], [])
                self.assert_conflict(view, "subtotal_scope",
                                     ("subtotal", claim), ("response", item))

    def test_different_claims_for_one_subtotal_are_quarantined(self) -> None:
        first, second = (subtotal("s-1", "a", amount, ["r-8", "r-9"]) for amount in ("5", "6"))
        value = single_envelope()
        value["subtotals"] = [first, second]
        view = self.reconcile(value)
        self.assert_totals(view, ("billed", "USD", "2"))
        self.assert_conflict(view, "subtotal_identity", ("subtotal", first), ("subtotal", second))

    def test_unknown_breakdown_quarantines_aggregates_below_it(self) -> None:
        links = [("parent", None), ("child", "parent")]
        claim, item = subtotal("s-1", "parent", "9", None), subtotal("s-2", "child", "5", ["r-1"])
        view = self.reconcile(envelope([expected(name, parent=parent) for name, parent in links],
                                       [observed(name, parent=parent) for name, parent in links],
                                       subtotals=[claim, item]))
        self.assertEqual(view["totals"], [])
        self.assert_conflict(view, "subtotal_breakdown_unknown",
                             ("subtotal", claim), ("subtotal", item))

    def test_conflicting_claims_do_not_depend_on_coverage_order(self) -> None:
        value = single_envelope()
        value["subtotals"] = [subtotal("s-1", "a", "5", ["r-1", "r-8", "r-9"])]
        value["shared_expenses"] = [shared("x-1", "6", a="0.5")]
        value["expected_attempts"].append(expected("b"))
        value["shared_expenses"][0]["coverage"].append({"attempt_id": "b", "share": "0.1"})
        changed = copy.deepcopy(value)
        changed["subtotals"][0]["coverage"]["value"].reverse()
        changed["shared_expenses"][0]["coverage"].reverse()
        view = self.reconcile(value)
        self.assertEqual(len(view["conflicts"]), 2)
        self.assertEqual(json.dumps(self.reconcile(changed)), json.dumps(view))

    def test_lone_aggregate_counts_once_only_with_verified_disjoint_scope(self) -> None:
        aggregate = subtotal("s-1", "a", "5", ["r-8", "r-9"])
        value = envelope([expected("a")], [observed("a")], subtotals=[aggregate, dict(aggregate)])
        view = self.reconcile(value)
        self.assert_totals(view, ("billed", "USD", "5"))
        self.assertIs(view["comparable"], True)

        unverified = subtotal("s-1", "a", "5", None)
        view = self.reconcile(envelope([expected("a")], [observed("a")], subtotals=[unverified]))
        self.assertEqual(view["expense_references"], [])
        self.assert_conflict(view, "subtotal_breakdown_unknown", ("subtotal", unverified))

    def test_aggregates_sharing_a_response_are_both_quarantined(self) -> None:
        first = subtotal("s-1", "a", "5", ["r-8", "r-9"])
        second = subtotal("s-2", "a", "6", ["r-7", "r-9"])
        view = self.reconcile(envelope([expected("a")], [observed("a")],
                                       subtotals=[first, second]))
        self.assertEqual(view["expense_references"], [])
        self.assert_conflict(view, "subtotal_overlap", ("subtotal", first), ("subtotal", second))

    def test_changed_frozen_attempt_link_is_a_conflict_that_keeps_its_cost(self) -> None:
        for change in ({"parent_attempt_id": "b"}, {"result_id": "result-2"}):
            with self.subTest(change=change):
                planned = [expected("a"), expected("b", result_id="result-2")]
                seen = {**observed("a"), **change}
                view = self.reconcile(envelope(
                    planned, [seen, observed("b", result_id="result-2")],
                    [response("r-1", "a", cost("2")), response("r-2", "b", cost("3"))]))
                self.assert_totals(view, ("billed", "USD", "5"))
                self.assert_conflict(view, "attempt_identity",
                                     ("expected_attempt", planned[0]), ("observed_attempt", seen))


class SharedExpenseTests(DeliveryCase):
    def shared_envelope(self, *expenses: Json) -> Json:
        names = ("a", "b", "c")
        return envelope([expected(name) for name in names], [observed(name) for name in names],
                        [response(f"r-{name}", name, cost("1")) for name in names],
                        shared_expenses=list(expenses))

    def test_shared_expense_counts_once_for_all_covered_attempts(self) -> None:
        for shares in ({"a": "1/3", "b": "1/3", "c": "1/3"}, {"a": "0.25", "b": "0.75"},
                       {"a": "1"}):
            with self.subTest(shares=shares):
                record = shared("x-1", "6", **shares)
                reordered = dict(record, coverage=record["coverage"][::-1])
                view = self.reconcile(self.shared_envelope(record, reordered))
                self.assert_totals(view, ("billed", "USD", "9"))
                references = [item for item in view["expense_references"]
                              if item["kind"] == "shared_expense"]
                self.assertEqual([item["attempt_ids"] for item in references], [sorted(shares)])
                self.assertEqual(view["conflicts"], [])
                self.assertIs(view["comparable"], True)

    def test_shares_not_adding_up_to_one_are_quarantined(self) -> None:
        for shares in ({"a": "1/3", "b": "1/3"}, {"a": "0.5", "b": "0.6"}):
            with self.subTest(shares=shares):
                record = shared("x-1", "6", **shares)
                view = self.reconcile(self.shared_envelope(record))
                self.assert_totals(view, ("billed", "USD", "3"))
                self.assert_conflict(view, "expense_shares", ("shared_expense", record))

    def test_different_claims_for_one_shared_expense_are_quarantined(self) -> None:
        first = shared("x-1", "6", a="0.5", b="0.5")
        for second in (shared("x-1", "7", a="0.5", b="0.5"), shared("x-1", "6", a="0.5", c="0.5")):
            with self.subTest(second=second):
                view = self.reconcile(self.shared_envelope(first, second))
                self.assert_totals(view, ("billed", "USD", "3"))
                self.assert_conflict(view, "expense_identity",
                                     ("shared_expense", first), ("shared_expense", second))


class AttemptCoverageTests(DeliveryCase):
    def test_unobserved_expected_attempt_is_missing_and_known_cost_remains(self) -> None:
        view = self.reconcile(envelope([expected("a"), expected("b")], [observed("a")],
                                       [response("r-1", "a", cost("2"))]))
        self.assertEqual(view["expected_attempt_ids"], ["a", "b"])
        self.assertEqual(view["observed_attempt_ids"], ["a"])
        self.assertEqual(view["missing_attempt_ids"], ["b"])
        self.assertEqual(view["unexpected_attempt_ids"], [])
        self.assert_totals(view, ("billed", "USD", "2"))
        self.assertIs(view["comparable"], False)

    def test_resumed_work_lists_every_unobserved_earlier_attempt(self) -> None:
        planned = [expected("first"), expected("second", parent="first"),
                   expected("latest", parent="second")]
        view = self.reconcile(envelope(planned, [observed("latest", parent="second")],
                                       [response("r-1", "latest", cost("2"))]))
        self.assertEqual(view["missing_attempt_ids"], ["first", "second"])
        self.assertEqual(view["observed_attempt_ids"], ["latest"])
        self.assert_totals(view, ("billed", "USD", "2"))
        self.assertIs(view["comparable"], False)

    def test_unexpected_attempt_is_reported_and_keeps_its_cost(self) -> None:
        view = self.reconcile(envelope(
            [expected("a")], [observed("a"), observed("extra")],
            [response("r-1", "a", cost("2")), response("r-2", "extra", cost("3"))]))
        self.assertEqual(view["unexpected_attempt_ids"], ["extra"])
        self.assertEqual(view["missing_attempt_ids"], [])
        self.assert_totals(view, ("billed", "USD", "5"))
        self.assertIs(view["comparable"], False)

    def test_attempt_without_a_known_amount_is_unpriced(self) -> None:
        priced = response("r-1", "a", cost("2"))
        cases = {"no expense": [], "missing amount": [
                     response("r-2", "b", cost(None, reason="price-unavailable"))],
                 "partly missing": [response("r-2", "b", cost("0")),
                                    response("r-3", "b", cost(None, reason="price-unavailable"))],
                 "other basis only": [response("r-2", "b", cost("0"), cost("1", basis="estimate"))]}
        for name, records in cases.items():
            with self.subTest(name=name):
                view = self.reconcile(envelope([expected("a"), expected("b")],
                                               [observed("a"), observed("b")], [priced, *records]))
                unpriced = ["a"] if name == "other basis only" else ["b"]
                self.assertEqual(view["unpriced_attempt_ids"], unpriced)
                self.assertIn({"basis": "billed", "unit": "USD", "amount": "2"}, view["totals"])
                self.assertIs(view["comparable"], False)

    def test_unpriced_response_is_not_hidden_by_a_priced_sibling(self) -> None:
        both = (cost("2"), cost("1", basis="estimate"))
        cases = {"no amount at all": ([cost("2")], []),
                 "one basis absent": (both, [cost("3")])}
        for name, (first, second) in cases.items():
            with self.subTest(name=name):
                view = self.reconcile(single_envelope(response("r-1", "a", *first),
                                                      response("r-2", "a", *second)))
                self.assertEqual(view["unpriced_attempt_ids"], ["a"])
                self.assertEqual(view["conflicts"], [])
                self.assertEqual(len(view["expense_references"]), 2)
                self.assertIs(view["comparable"], False)

    def test_other_counted_expense_without_a_used_basis_is_unpriced(self) -> None:
        both = (cost("2"), cost("1", basis="estimate"))
        split = shared("x-1", "6", a="0.5", b="0.5")
        aggregate = subtotal("s-1", "b", "5", ["r-8", "r-9"])
        cases = {"shared": ({"shared_expenses": [split]}, ["a", "b"]),
                 "aggregate": ({"subtotals": [aggregate]}, ["b"])}
        for name, (expenses, unpriced) in cases.items():
            with self.subTest(name=name):
                view = self.reconcile(envelope(
                    [expected("a"), expected("b")], [observed("a"), observed("b")],
                    [response("r-1", "a", *both), response("r-2", "b", *both)], **expenses))
                self.assertEqual(view["unpriced_attempt_ids"], unpriced)
                self.assertEqual(len(view["expense_references"]), 3)
                self.assertIs(view["comparable"], False)

    def test_inclusive_subtotal_creates_no_price_gap_of_its_own(self) -> None:
        estimate = cost("1", basis="estimate")
        links = [("parent", None), ("child", "parent")]
        for extra in ([], [cost(None, basis="estimate", reason="price-unavailable")]):
            with self.subTest(extra=extra):
                claim = subtotal("s-1", "parent", "2", ["r-1"])
                claim["costs"] += extra
                view = self.reconcile(envelope(
                    [expected(name, parent=parent) for name, parent in links],
                    [observed(name, parent=parent) for name, parent in links],
                    [response("r-1", "child", cost("2"), estimate)], subtotals=[claim]))
                self.assertEqual(view["excluded_subtotal_ids"], ["s-1"])
                self.assertEqual(view["unpriced_attempt_ids"], [])
                self.assertIs(view["comparable"], True)

    def test_comparable_view_prices_every_counted_expense_in_every_used_basis(self) -> None:
        estimate, absent = cost("1", basis="estimate"), cost(None, reason="price-unavailable")
        options = ([], [cost("2")], [estimate], [cost("2"), estimate], [absent])
        violations, comparable = [], 0
        for first, second, third in itertools.product(options, repeat=3):
            value = envelope([expected("a"), expected("b")], [observed("a"), observed("b")],
                             [response("r-1", "a", *first), response("r-2", "b", *second)],
                             subtotals=[dict(subtotal("s-1", "a", "0", ["r-9"]), costs=third)],
                             shared_expenses=[dict(shared("x-1", "0", a="0.5", b="0.5"),
                                                   costs=second)])
            view = self.reconcile(value)
            priced = [{(item["basis"], item["unit"]) for item in reference["costs"]
                       if item["value"] is not None} for reference in view["expense_references"]]
            if view["comparable"]:
                comparable += 1
                if not all(priced) or any(bases != priced[0] for bases in priced):
                    violations.append((first, second, third))
        self.assertEqual(violations, [])
        self.assertEqual(comparable, 3)

    def test_assignment_without_any_attempt_is_a_named_gap(self) -> None:
        value = single_envelope()
        self.assertIs(self.reconcile(value)["comparable"], True)
        value["assignments"] += [{"result_id": name, "required_obligation_ids": ["technical"]}
                                 for name in ("result-3", "result-2")]
        view = self.reconcile(value)
        self.assertEqual(view.get("unattempted_result_ids"), ["result-2", "result-3"])
        self.assertEqual(view["missing_attempt_ids"], [])
        self.assert_totals(view, ("billed", "USD", "2"))
        self.assertIs(view["comparable"], False)

    def test_assignment_with_any_listed_attempt_is_not_unattempted(self) -> None:
        planned, seen = expected("b", result_id="result-2"), observed("b", result_id="result-2")
        cases = {"expected and observed": ([planned], [seen], True),
                 "only expected": ([planned], [], False), "only observed": ([], [seen], False)}
        for name, (more_expected, more_observed, comparable) in cases.items():
            with self.subTest(name=name):
                value = envelope([expected("a"), *more_expected], [observed("a"), *more_observed],
                                 [response("r-1", "a", cost("2"))])
                value["responses"].append(response("r-2", "b", cost("3")))
                value["assignments"] = [
                    {"result_id": item, "required_obligation_ids": ["technical"]}
                    for item in ("result-1", "result-2")]
                view = self.reconcile(value)
                self.assertEqual(view.get("unattempted_result_ids"), [])
                self.assertIs(view["comparable"], comparable)

    def test_inclusive_subtotal_without_an_amount_prices_no_attempt(self) -> None:
        links = [("parent", None), ("child", "parent")]
        for costs in ([], [cost(None, reason="price-unavailable")]):
            with self.subTest(costs=costs):
                claim = dict(subtotal("s-1", "parent", "0", ["r-1"]), costs=costs)
                view = self.reconcile(envelope(
                    [expected(name, parent=parent) for name, parent in links],
                    [observed(name, parent=parent) for name, parent in links],
                    [response("r-1", "child", cost("2"))], subtotals=[claim]))
                self.assertEqual(view["unpriced_attempt_ids"], ["parent"])
                self.assert_totals(view, ("billed", "USD", "2"))
                self.assertIs(view["comparable"], False)

    def test_empty_inventory_never_allows_comparison(self) -> None:
        view = self.reconcile(envelope([], []))
        self.assertEqual(view["totals"], [])
        self.assertEqual(view["missing_attempt_ids"], [])
        self.assertIs(view["comparable"], False)


class ExpenseViewTests(DeliveryCase):
    def mixed_envelope(self) -> Json:
        """Combine every expense kind with gaps and conflicts."""
        value = family_envelope(coordinator_response=True)
        value["expected_attempts"] += [expected("lost-1"), expected("lost-2"), expected("bulk")]
        value["observed_attempts"] += [observed("extra-1"), observed("extra-2"), observed("bulk")]
        value["responses"] += [response("r-5", "extra-1", cost("1")),
                               response("r-5", "extra-1", cost("2")),
                               response("r-6", "extra-2", cost("3")),
                               response("r-6", "extra-2", cost("4"))]
        value["subtotals"].append(subtotal("s-9", "bulk", "20", ["r-8", "r-9"]))
        value["shared_expenses"].append(shared("x-1", "0.5", bulk="0.5", retry="0.5"))
        return value

    def test_view_exposes_disjoint_references_that_explain_the_totals(self) -> None:
        view = self.reconcile(self.mixed_envelope())
        self.assertLessEqual({"totals", "expected_attempt_ids", "observed_attempt_ids",
                              "missing_attempt_ids", "unexpected_attempt_ids",
                              "unpriced_attempt_ids", "conflicts", "excluded_subtotal_ids",
                              "expense_references", "comparable"}, set(view))
        self.assert_totals(view, ("billed", "USD", "30.5"))
        references = view["expense_references"]
        identities = [(item["kind"], json.dumps(item["reference"], sort_keys=True))
                      for item in references]
        wanted = [("response", response_key(f"r-{number}")) for number in range(1, 5)]
        wanted += [("aggregate", {"subtotal_id": "s-9"}),
                   ("shared_expense", {"expense_id": "x-1"})]
        self.assertCountEqual(identities, [(kind, json.dumps(key, sort_keys=True))
                                           for kind, key in wanted])
        self.assertEqual(sum(Fraction(entry["value"]) for item in references
                             for entry in item["costs"]), Fraction("30.5"))
        self.assertEqual(json.loads(json.dumps(view, allow_nan=False)), view)

    def test_permuted_input_gives_an_identical_view(self) -> None:
        value = self.mixed_envelope()
        original = copy.deepcopy(value)
        view = self.reconcile(value)
        self.assertEqual(value, original)
        self.assertEqual(view["missing_attempt_ids"], ["lost-1", "lost-2"])
        self.assertEqual(view["unexpected_attempt_ids"], ["extra-1", "extra-2"])
        self.assertEqual(len(view["conflicts"]), 2)
        fields = ("assignments", "expected_attempts", "observed_attempts", "responses",
                  "subtotals", "shared_expenses")
        serialized = json.dumps(view)
        for reverse, shift in itertools.product((False, True), range(4)):
            with self.subTest(reverse=reverse, shift=shift):
                changed = copy.deepcopy(original)
                for field in fields:
                    items = changed[field][::-1] if reverse else changed[field]
                    changed[field] = items[shift:] + items[:shift]
                for item in changed["subtotals"]:
                    item["coverage"]["value"].reverse()
                for item in changed["shared_expenses"]:
                    item["coverage"].reverse()
                self.assertEqual(json.dumps(self.reconcile(changed)), serialized)


class DeliveryValidationTests(DeliveryCase):
    def assert_fields_rejected(self, cases: list[tuple[tuple[str | int, ...], Any]]) -> None:
        """Replace one value at a time in an accepted envelope."""
        base = family_envelope()
        base["shared_expenses"] = [shared("x-1", "6", retry="1")]
        self.assertEqual(self.call("validate_delivery", copy.deepcopy(base)), base)
        for path, replacement in cases:
            with self.subTest(path=path, replacement=repr(replacement)[:60]):
                changed = copy.deepcopy(base)
                target: Any = changed
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = replacement
                self.assert_rejected(changed)

    def test_unknown_schema_version_or_kind_is_rejected(self) -> None:
        self.assert_fields_rejected([(("schema_version",), item) for item in (0, 2, True, "1", None)]
                                    + [(("kind",), item) for item in ("report", "", None)])

    def test_invalid_delivery_key_is_rejected(self) -> None:
        self.assert_fields_rejected(
            [((field,), item) for field in ("project_id", "task_id") for item in ("", " ", 1, None)]
            + [(("generation",), item) for item in (0, -1, True, "1", None)])

    def test_invalid_revision_or_time_is_rejected(self) -> None:
        self.assert_fields_rejected(
            [((field,), item) for field in ("source_revision", "delivery_revision")
             for item in ("a" * 7, "g" * 40, "a" * 41, "", None)]
            + [((field,), item) for field in ("cutoff", "observation_end")
               for item in ("2026-01-02", "2026-01-02T00:00:00", "2026-01-02T00:00:00+01:00",
                            "2026-13-02T00:00:00Z", "", None)])

    def test_invalid_count_or_amount_is_rejected(self) -> None:
        count, amount = ("responses", 0, "usage", "input_tokens"), ("responses", 0, "costs", 0)
        self.assert_fields_rejected(
            [(count + ("value",), item) for item in (-1, 1.5, True, "1", 2 ** 53)]
            + [(amount + ("value",), item)
               for item in ("-1", "1.0", "01", "1e3", "NaN", "", " 1", 1, 1.5)]
            + [(amount + (field,), item) for field in ("basis", "unit") for item in ("", None)])

    def test_unknown_value_requires_a_reason_and_known_value_forbids_it(self) -> None:
        paths = [("responses", 0, "usage", "input_tokens"), ("responses", 0, "costs", 0),
                 ("observed_attempts", 0, "status"), ("observed_attempts", 0, "model"),
                 ("subtotals", 0, "coverage")]
        self.assert_fields_rejected([(path + ("value",), None) for path in paths]
                                    + [(path + ("reason",), "unneeded") for path in paths])
        value = family_envelope()
        value["observed_attempts"][0]["model"] = unknown("not-recorded")
        value["responses"][0]["usage"]["input_tokens"] = unknown("not-recorded")
        self.assertEqual(self.call("validate_delivery", copy.deepcopy(value)), value)

    def test_empty_or_malformed_structure_is_rejected(self) -> None:
        self.assert_fields_rejected(
            [((field,), item) for field in ("expected_attempts", "observed_attempts", "responses",
                                            "subtotals", "shared_expenses", "assignments")
             for item in (None, {}, [{}], [None])]
            + [(("unlisted",), 1), (("responses", 0, "unlisted"), 1),
               (("observed_attempts", 0, "status", "value"), "invented"),
               (("subtotals", 0, "coverage", "value"), []),
               (("subtotals", 0, "coverage", "value"), [response_key("r-1")] * 2),
               (("shared_expenses", 0, "coverage"), []),
               (("shared_expenses", 0, "coverage"), [{"attempt_id": "retry", "share": "0.5"}] * 2),
               (("shared_expenses", 0, "coverage", 0, "share"), "1/0"),
               (("shared_expenses", 0, "coverage", 0, "share"), "-1")])
        for value in (None, [], "", {}):
            with self.subTest(value=value):
                self.assert_rejected(value)
        for field in family_envelope():
            with self.subTest(absent=field):
                incomplete = family_envelope()
                del incomplete[field]
                self.assert_rejected(incomplete)

    def test_repeated_identities_are_rejected(self) -> None:
        for field in ("expected_attempts", "observed_attempts", "assignments"):
            with self.subTest(field=field):
                value = family_envelope()
                self.assertEqual(self.call("validate_delivery", copy.deepcopy(value)), value)
                value[field].append(copy.deepcopy(value[field][0]))
                self.assert_rejected(value)
        with self.subTest(field="costs"):
            self.assert_rejected(single_envelope(response("r-1", "a", cost("2"), cost("3"))))

    def test_reference_to_an_unlisted_attempt_or_result_is_rejected(self) -> None:
        self.assert_fields_rejected([
            (("responses", 0, "attempt_id"), "absent"), (("subtotals", 0, "attempt_id"), "absent"),
            (("shared_expenses", 0, "coverage", 0, "attempt_id"), "absent"),
            (("expected_attempts", 0, "parent_attempt_id"), "absent"),
            (("observed_attempts", 0, "parent_attempt_id"), "absent"),
            (("expected_attempts", 0, "result_id"), "absent")])

    def test_cyclic_attempt_parents_are_rejected(self) -> None:
        for size in (1, 2, 3):
            names = [f"n-{number}" for number in range(size)]
            links = list(zip(names, names[1:] + names[:1]))
            for field, build in (("expected_attempts", expected), ("observed_attempts", observed)):
                with self.subTest(size=size, field=field):
                    value = envelope([expected(name) for name in names],
                                     [observed(name) for name in names])
                    self.assertEqual(self.call("validate_delivery", copy.deepcopy(value)), value)
                    value[field] = [build(name, parent=parent) for name, parent in links]
                    self.assert_rejected(value)

    def test_long_attempt_chain_is_accepted(self) -> None:
        names = [f"n-{number}" for number in range(3000)]
        links = list(zip(names, [None, *names]))
        value = envelope([expected(name, parent=parent) for name, parent in links], [])
        self.assertEqual(self.reconcile(value)["missing_attempt_ids"], sorted(names))


def quality(result_id: str, sequence: int, decision: str = "accepted", *,
            obligation: str = "technical", reviewer: str = "reviewer-a",
            revision: str = "b" * 40, contract: str = "contract-a",
            observed_at: str = "2026-01-01T00:00:00Z") -> Json:
    return {"result_id": result_id, "delivery_revision": revision, "contract": contract,
            "obligation_id": obligation, "sequence": sequence, "reviewer": reviewer,
            "decision": decision, "authority": "assignment-7", "evidence_digest": "d" * 64,
            "observed_at": observed_at}


def quality_envelope(amounts: dict[str, str], *revisions: Json,
                     obligations: tuple[str, ...] = ("technical",)) -> Json:
    """Give every result one attempt with one response of the stated amount."""
    value = envelope([expected(f"a-{name}", result_id=name) for name in amounts],
                     [observed(f"a-{name}", result_id=name) for name in amounts],
                     [response(f"r-{name}", f"a-{name}", cost(amount))
                      for name, amount in amounts.items()])
    value["assignments"] = [{"result_id": name, "contract": "contract-a",
                             "required_obligation_ids": list(obligations)} for name in amounts]
    value["quality_revisions"] = list(revisions)
    return value


def verify_reviewer(revision: Json) -> bool:
    """Stand in for the caller, who knows which reviewers are independent of the work."""
    return revision["reviewer"] in {"reviewer-a", "reviewer-b"}


class QualityCase(DeliveryCase):
    def resolve(self, value: Json, verify: Any = verify_reviewer) -> Json:
        return self.call("resolve_decisions", value, verify)

    def prices(self, value: Json) -> list[Json]:
        decisions = self.resolve(value)
        return self.call("price_results", self.reconcile(value), decisions)

    def assert_results(self, view: Json, *, accepted: tuple[str, ...] = (),
                       rejected: tuple[str, ...] = (), reopened: tuple[str, ...] = (),
                       unresolved: tuple[str, ...] = ()) -> None:
        self.assertEqual({name: view[f"{name}_result_ids"]
                          for name in ("accepted", "rejected", "reopened", "unresolved")},
                         {"accepted": list(accepted), "rejected": list(rejected),
                          "reopened": list(reopened), "unresolved": list(unresolved)})

    def assert_price(self, value: Json, known_amount: str, accepted_count: int,
                     price: str | None, *reasons: str) -> None:
        """Require one billed price whose absence is explained by exactly these reasons."""
        self.assertEqual(self.prices(value), [
            {"basis": "billed", "unit": "USD", "known_amount": known_amount,
             "accepted_count": accepted_count, "price": price, "reasons": list(reasons)}])


class DecisionTests(QualityCase):
    def test_claimed_acceptance_without_independent_decision_counts_nothing(self) -> None:
        cases = {"no decision": [], "self review": [quality("one", 1, reviewer="worker-a")]}
        for name, revisions in cases.items():
            with self.subTest(name=name):
                value = quality_envelope({"one": "9"}, *revisions)
                self.assert_results(self.resolve(value), unresolved=("one",))
                self.assert_price(value, "9", 0, None, "decision_absent", "no_accepted_results")

    def test_missing_mandatory_approval_prevents_acceptance(self) -> None:
        obligations = ("technical", "approval")
        value = quality_envelope({"one": "9"}, quality("one", 1), obligations=obligations)
        self.assert_results(self.resolve(value), unresolved=("one",))
        self.assert_price(value, "9", 0, None, "decision_absent", "no_accepted_results")
        value["quality_revisions"].append(quality("one", 1, obligation="approval"))
        self.assert_results(self.resolve(value), accepted=("one",))
        self.assert_price(value, "9", 1, "9")

    def test_later_withdrawal_removes_acceptance_only_from_the_later_view(self) -> None:
        for decision in ("revoked", "reopened", "defect"):
            with self.subTest(decision=decision):
                accepted = quality_envelope({"one": "9"}, quality("one", 1))
                accepted["responses"] *= 2
                earlier = self.resolve(accepted)
                self.assert_results(earlier, accepted=("one",))
                history = copy.deepcopy(accepted)
                history["quality_revisions"].append(
                    quality("one", 2, decision, observed_at="2026-01-04T00:00:00Z"))
                self.assertEqual(self.resolve(history), earlier)
                later = dict(history, cutoff="2026-01-05T00:00:00Z")
                self.assert_results(self.resolve(later), reopened=("one",))
                self.assertEqual(self.reconcile(later), self.reconcile(accepted))
                self.assert_price(later, "9", 0, None, "no_accepted_results", "result_reopened")

    def test_result_keeps_one_identity_across_closure_generations(self) -> None:
        first = quality_envelope({"one": "9"}, quality("one", 1))
        for revoked in ("b" * 40, "c" * 40):
            with self.subTest(revoked=revoked[0]):
                second = dict(copy.deepcopy(first), generation=2, delivery_revision="c" * 40)
                second["quality_revisions"].append(quality("one", 2, "revoked", revision=revoked))
                self.assert_results(self.resolve(first), accepted=("one",))
                self.assert_results(self.resolve(second), reopened=("one",))
                second["quality_revisions"].append(quality("one", 3, revision="c" * 40))
                self.assert_results(self.resolve(second), accepted=("one",))

    def test_pending_dispute_of_an_earlier_generation_still_blocks_acceptance(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1, revision="c" * 40),
                                 quality("one", 2, "disputed"))
        value.update(generation=2, delivery_revision="c" * 40)
        self.assert_results(self.resolve(value), unresolved=("one",))
        self.assert_price(value, "9", 0, None, "decision_disputed", "no_accepted_results")

    def test_replayed_older_acceptance_cannot_restore_a_reopened_result(self) -> None:
        older = quality("two", 1)
        records = [quality("one", 1), older, quality("two", 2, "reopened"), copy.deepcopy(older),
                   dict(older, observed_at="2026-01-02T00:00:00Z")]
        for order in itertools.permutations(records):
            value = quality_envelope({"one": "10", "two": "20"}, *order)
            self.assert_results(self.resolve(value), accepted=("one",), reopened=("two",))
        self.assert_price(value, "30", 1, None, "result_reopened")

    def test_decision_for_another_object_or_contract_does_not_apply(self) -> None:
        for change in ({"revision": "c" * 40}, {"contract": "contract-b"}):
            for decision in ("accepted", "rejected"):
                with self.subTest(change=change, decision=decision):
                    other = quality("one", 2, decision, **change)
                    self.assert_results(self.resolve(quality_envelope({"one": "9"}, other)),
                                        unresolved=("one",))
                    value = quality_envelope({"one": "9"}, quality("one", 1), other)
                    self.assert_results(self.resolve(value), accepted=("one",))

    def test_assignment_without_a_frozen_contract_is_never_accepted(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1))
        del value["assignments"][0]["contract"]
        self.assert_results(self.resolve(value), unresolved=("one",))

    def test_only_decisions_observed_by_the_cutoff_apply(self) -> None:
        for observed_at, applies in (("2026-01-03T00:00:00Z", True),
                                     ("2026-01-03T00:00:00.000Z", True),
                                     ("2026-01-03T00:00:00.0000001Z", False)):
            with self.subTest(observed_at=observed_at):
                value = quality_envelope({"one": "9"}, quality("one", 1, observed_at=observed_at))
                results = {"accepted" if applies else "unresolved": ("one",)}
                self.assert_results(self.resolve(value), **results)

    def test_different_decisions_with_the_latest_sequence_block_acceptance(self) -> None:
        for other in (quality("one", 2, "rejected"), quality("one", 2, reviewer="reviewer-b")):
            with self.subTest(other=other):
                value = quality_envelope({"one": "9"}, quality("one", 2), other)
                view = self.resolve(value)
                self.assert_results(view, unresolved=("one",))
                self.assertCountEqual(view["decisions"][0]["revisions"],
                                      [quality("one", 2), other])
                self.assert_price(value, "9", 0, None, "decision_conflict", "no_accepted_results")
                value["quality_revisions"].append(quality("one", 3))
                self.assert_results(self.resolve(value), accepted=("one",))

    def test_repeated_or_unverified_equal_sequence_is_no_conflict(self) -> None:
        for other in (quality("one", 1), quality("one", 1, "rejected", reviewer="worker-a")):
            with self.subTest(other=other):
                value = quality_envelope({"one": "9"}, quality("one", 1), other)
                self.assert_results(self.resolve(value), accepted=("one",))

    def test_view_exposes_the_deciding_revision_of_every_obligation(self) -> None:
        names = ("accepted", "disputed", "rejected", "reopened", "absent")
        approvals = [quality(name, 1, obligation="approval") for name in names]
        deciding = {name: quality(name, 2, name) for name in names[:-1]}
        value = quality_envelope({name: "1" for name in names}, *approvals, *deciding.values(),
                                 quality("accepted", 1, "rejected"),
                                 obligations=("technical", "approval"))
        original = copy.deepcopy(value)
        view = self.resolve(value)
        self.assertEqual(value, original)
        self.assert_results(view, accepted=("accepted",), rejected=("rejected",),
                            reopened=("reopened",), unresolved=("absent", "disputed"))
        reasons = {"absent": "decision_absent", "disputed": "decision_disputed",
                   "reopened": "result_reopened"}
        states = {"absent": "unresolved", "disputed": "unresolved"}
        wanted = []
        for name in sorted(names):
            wanted += [{"result_id": name, "obligation_id": "approval", "state": "accepted",
                        "reason": None, "revisions": [quality(name, 1, obligation="approval")]},
                       {"result_id": name, "obligation_id": "technical",
                        "state": states.get(name, name), "reason": reasons.get(name),
                        "revisions": [deciding[name]] if name in deciding else []}]
        self.assertEqual(view["decisions"], wanted)
        self.assertEqual(json.loads(json.dumps(view, allow_nan=False)), view)
        for field in ("assignments", "quality_revisions"):
            value[field].reverse()
        for assignment in value["assignments"]:
            assignment["required_obligation_ids"].reverse()
        self.assertEqual(json.dumps(self.resolve(value)), json.dumps(view))

    def test_rejection_is_final_only_when_every_obligation_is_resolved(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1, "rejected"),
                                 obligations=("technical", "approval"))
        self.assert_results(self.resolve(value), unresolved=("one",))
        value["quality_revisions"].append(quality("one", 1, obligation="approval"))
        self.assert_results(self.resolve(value), rejected=("one",))

    def test_empty_delivery_has_no_results_and_no_prices(self) -> None:
        value = quality_envelope({})
        self.assert_results(self.resolve(value))
        self.assertEqual(self.prices(value), [])


class DecisionVerifierTests(QualityCase):
    def test_failed_verification_never_falls_back_to_an_older_acceptance(self) -> None:
        def unavailable(revision: Json) -> bool:
            if revision["decision"] == "reopened":
                raise TimeoutError("evidence unavailable")
            return True

        value = quality_envelope({"one": "9"}, quality("one", 1), quality("one", 2, "reopened"))
        self.assert_results(self.resolve(value), reopened=("one",))
        with self.assertRaises(TimeoutError):
            self.resolve(value, unavailable)

    def test_verifier_must_be_callable_and_return_a_boolean(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1))
        self.assert_results(self.resolve(value), accepted=("one",))
        for verify in (None, True, lambda revision: None, lambda revision: 1,
                       lambda revision: "accepted"):
            with self.subTest(verify=verify), self.assertRaises(ValueError):
                self.resolve(value, verify)

    def test_verifier_cannot_change_the_recorded_decision(self) -> None:
        def rewrite(revision: Json) -> bool:
            revision["decision"] = "accepted"
            return True

        value = quality_envelope({"one": "9"}, quality("one", 1, "rejected"))
        original = copy.deepcopy(value)
        self.assert_results(self.resolve(value, rewrite), rejected=("one",))
        self.assertEqual(value, original)


class PriceTests(QualityCase):
    def test_price_includes_the_cost_of_stopped_work(self) -> None:
        for status in ("stopped", "failed", "cancelled"):
            with self.subTest(status=status):
                value = quality_envelope({"done": "6", "halted": "5"}, quality("done", 1),
                                         quality("halted", 1, "rejected"))
                value["observed_attempts"][1]["status"] = known(status)
                self.assert_results(self.resolve(value), accepted=("done",), rejected=("halted",))
                self.assert_price(value, "11", 1, "11")

    def test_second_decision_controls_the_price_of_the_same_spend(self) -> None:
        cases: list[tuple[list[Json], int, str | None, list[str]]] = [
            ([], 1, None, ["decision_absent"]),
            ([quality("two", 1, "disputed")], 1, None, ["decision_disputed"]),
            ([quality("two", 1, "rejected")], 1, "30", []),
            ([quality("two", 1)], 2, "15", [])]
        for decision, count, price, reasons in cases:
            with self.subTest(price=price, reasons=reasons):
                value = quality_envelope({"one": "10", "two": "20"}, quality("one", 1), *decision)
                self.assert_price(value, "30", count, price, *reasons)

    def test_complete_delivery_without_accepted_results_has_no_price(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1, "rejected"))
        self.assert_price(value, "9", 0, None, "no_accepted_results")

    def test_price_divides_reconciled_totals_without_recounting_responses(self) -> None:
        value = family_envelope(coordinator_response=True)
        value["assignments"][0]["contract"] = "contract-a"
        value["quality_revisions"] = [quality("result-1", 1)]
        self.assert_price(value, "10", 1, "10")
        decisions, view = self.resolve(value), self.reconcile(value)
        view["totals"][0]["amount"] = "12"
        self.assertEqual(self.call("price_results", view, decisions)[0]["price"], "12")

    def test_incomplete_costs_withhold_the_price_and_keep_the_known_amount(self) -> None:
        priced = response("r-one", "a-one", cost("9"))
        cases: dict[str, tuple[str, list[Json]]] = {
            "missing attempt": ("expected_attempts", [expected("lost", result_id="one")]),
            "unexpected attempt": ("observed_attempts", [observed("extra", result_id="one")]),
            "conflict": ("responses", [response("r-2", "a-one", cost("1")),
                                       response("r-2", "a-one", cost("2"))]),
            "missing amount": ("responses", [response("r-2", "a-one", cost(
                None, reason="price-unavailable"))])}
        for name, (field, records) in cases.items():
            with self.subTest(name=name):
                value = quality_envelope({"one": "9"}, quality("one", 1))
                self.assertEqual(value["responses"], [priced])
                value[field] += records
                self.assert_price(value, "9", 1, None, "incomplete_costs")
        with self.subTest(name="attempt without expense"):
            value = quality_envelope({"one": "9"}, quality("one", 1))
            value["expected_attempts"].append(expected("idle", result_id="one"))
            value["observed_attempts"].append(observed("idle", result_id="one"))
            self.assert_price(value, "9", 1, None, "incomplete_costs")

    def test_assignment_of_unknown_cost_withholds_the_price(self) -> None:
        def unattempted(value: Json) -> None:
            value["expected_attempts"].pop()
            value["observed_attempts"].pop()

        def unexpected(value: Json) -> None:
            value["expected_attempts"].pop()

        def without_amount(value: Json) -> None:
            for field in ("expected_attempts", "observed_attempts"):
                value[field][0]["parent_attempt_id"] = "a-two"
            value["subtotals"] = [dict(subtotal("s-1", "a-two", "0", ["r-one"]), costs=[])]

        for change in (unattempted, unexpected, without_amount):
            for decision, count in (("accepted", 2), ("rejected", 1)):
                with self.subTest(change=change.__name__, decision=decision):
                    value = quality_envelope({"one": "9", "two": "0"}, quality("one", 1),
                                             quality("two", 1, decision))
                    value["responses"].pop()
                    change(value)
                    self.assert_price(value, "9", count, None, "incomplete_costs")

    def test_basis_known_only_from_conflicting_claims_has_no_price(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1))
        value["responses"] = []
        self.assertEqual(self.prices(value), [])
        gap = {"unit": "USD", "accepted_count": 1, "price": None, "reasons": ["incomplete_costs"]}
        claims = [response("r-2", "a-one", cost(amount, basis="estimate")) for amount in "12"]
        cases: dict[str, tuple[dict[str, list[Json]], list[Json]]] = {
            "responses": ({"responses": claims},
                          [{"basis": "estimate", "known_amount": None, **gap}]),
            "other basis counted": (
                {"responses": [response("r-1", "a-one", cost("9")), *claims]},
                [{"basis": "billed", "known_amount": "9", **gap},
                 {"basis": "estimate", "known_amount": None, **gap}]),
            "subtotal": ({"subtotals": [subtotal("s-1", "a-one", "5", None)]},
                         [{"basis": "billed", "known_amount": None, **gap}]),
            "shared expense": ({"shared_expenses": [shared("x-1", "6", **{"a-one": "0.5"})]},
                               [{"basis": "billed", "known_amount": None, **gap}])}
        for name, (records, rows) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.prices(dict(value, **records)), rows)

    def test_each_price_basis_is_judged_by_its_own_amounts(self) -> None:
        value = quality_envelope({"one": "9"}, quality("one", 1))
        value["responses"] = [
            response("r-1", "a-one", cost("2"), cost("1", basis="estimate")),
            response("r-2", "a-one", cost("3"),
                     cost(None, basis="tariff", reason="price-unavailable"))]
        gap = {"unit": "USD", "accepted_count": 1, "price": None, "reasons": ["incomplete_costs"]}
        self.assertEqual(self.prices(value), [
            {"basis": "billed", "unit": "USD", "known_amount": "5", "accepted_count": 1,
             "price": "5", "reasons": []},
            {"basis": "estimate", "known_amount": "1", **gap},
            {"basis": "tariff", "known_amount": None, **gap}])

    def test_price_is_exact_for_any_amount(self) -> None:
        long_amount = "1" + "0" * 5000
        cases = [(("0.1", "0.2"), "0.15"), (("5", "0"), "2.5"), (("0", "0"), "0"),
                 ((long_amount, long_amount), long_amount)]
        for (first, second), price in cases:
            with self.subTest(length=len(first)):
                value = quality_envelope({"one": first, "two": second},
                                         quality("one", 1), quality("two", 1))
                self.assertTrue(self.prices(value)[0]["price"] == price, "inexact price")
        value = quality_envelope({name: "0" for name in ("one", "two", "three")},
                                 *(quality(name, 1) for name in ("one", "two", "three")))
        value["responses"][0]["costs"] = [cost("10")]
        self.assert_price(value, "10", 3, "10/3")


class QualityValidationTests(QualityCase):
    def test_malformed_quality_revision_is_rejected(self) -> None:
        base = quality_envelope({"one": "9"}, quality("one", 1))
        self.assert_results(self.resolve(base), accepted=("one",))
        self.assertEqual(self.call("validate_delivery", copy.deepcopy(base)), base)
        cases = [(field, item) for field in ("reviewer", "authority", "contract", "result_id",
                                             "obligation_id", "decision")
                 for item in ("", " ", 1, None)]
        cases += [("sequence", item) for item in (0, -1, True, "1", None)]
        cases += [("delivery_revision", item) for item in ("a" * 7, "g" * 40, None)]
        cases += [("evidence_digest", item) for item in ("d" * 63, "D" * 64, "", None)]
        cases += [("observed_at", item) for item in ("2026-01-01", "2026-01-01T00:00:00+01:00",
                                                     None)]
        cases += [("decision", "approved"), ("result_id", "absent"), ("obligation_id", "absent"),
                  ("unlisted", 1)]
        for field, item in cases:
            with self.subTest(field=field, item=item):
                changed = copy.deepcopy(base)
                changed["quality_revisions"][0][field] = item
                self.assert_rejected(changed)
                with self.assertRaises(ValueError):
                    self.resolve(changed)
        for field in quality("one", 1):
            with self.subTest(absent=field):
                changed = copy.deepcopy(base)
                del changed["quality_revisions"][0][field]
                self.assert_rejected(changed)
        for item in (None, {}, [None], [{}]):
            with self.subTest(quality_revisions=item):
                self.assert_rejected(dict(base, quality_revisions=item))
        for item in ("", " ", 1, None):
            with self.subTest(contract=item):
                changed = copy.deepcopy(base)
                changed["assignments"][0]["contract"] = item
                self.assert_rejected(changed)

    def test_envelope_without_quality_evidence_leaves_results_unresolved(self) -> None:
        self.assert_results(self.resolve(family_envelope()), unresolved=("result-1",))


class SuiteRegistrationTests(unittest.TestCase):
    def test_suite_is_registered_once_as_an_isolated_unit(self) -> None:
        source = "scripts/check-delivery-cost.py"
        definition = json.loads((ROOT / "scripts/test-set.json").read_text(encoding="utf-8"))
        units = [unit for unit in definition["units"] if unit["source"] == source]
        self.assertEqual([unit["argv"] for unit in units], [["{python}", "-I", source]])


if __name__ == "__main__":
    unittest.main()
