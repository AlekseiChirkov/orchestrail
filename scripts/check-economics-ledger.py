#!/usr/bin/env python3
"""Offline checks for the ledger of expenses, acceptance decisions and measures.

All names, digests and amounts are synthetic. They describe no model, price or result.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import copy
from fractions import Fraction
import hashlib
import importlib.util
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


delivery: Any = load_module("retro_delivery")
ledger: Any = load_module("economics_ledger")

CUTOFF = "2030-01-10T00:00:00Z"
EARLY = "2030-01-05T00:00:00Z"
LATE = "2030-01-10T00:00:00.001Z"
PRIMARY = ("billed", "unit-1")
ESTIMATE = ("estimate", "unit-1")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_recorded") -> Json:
    return {"value": None, "reason": reason}


def cost(value: str | None, reason: str | None = None,
         basis: tuple[str, str] = PRIMARY) -> Json:
    return {"basis": basis[0], "unit": basis[1], "value": value, "reason": reason}


def shares(**parts: str) -> Json:
    return known([{"assignment_id": name, "share": share} for name, share in parts.items()])


def expense(name: str, amount: str | None, *assignments: str, **changes: Any) -> Json:
    """Build a recurring expense of one assignment, or of none that is known."""
    return {"expense_id": name, "purpose": "recurring", "category": "execution",
            "costs": [cost(amount, None if amount is not None else "price_unverified")],
            "allocations": (shares(**{assignments[0]: "1"}) if assignments
                            else unknown("allocation_unknown")),
            "source_digest": sha(f"source {name}"), "observed_at": EARLY, **changes}


def decision(result_id: str, kind: str, state: str = "accepted", sequence: int = 1,
             **changes: Any) -> Json:
    return {"result_id": result_id, "kind": kind, "state": state, "sequence": sequence,
            "evidence_digest": sha(f"evidence {result_id} {kind} {state} {sequence}"),
            "observed_at": EARLY, **changes}


def accepted(*names: str) -> list[Json]:
    return [decision(f"result-{name}", kind) for name in names
            for kind in ("technical", "procedural")]


def measure(name: str, assignment: str, kind: str, unit: str, quantity: str | None,
            **changes: Any) -> Json:
    return {"measure_id": name, "assignment_id": assignment, "measure": kind, "unit": unit,
            "quantity": known(quantity) if quantity is not None else unknown("not_measured"),
            "source_digest": sha(f"source {name}"), "observed_at": EARLY, **changes}


def nonstart(assignment: str, **changes: Any) -> Json:
    return {"assignment_id": assignment, "evidence_digest": sha(f"nonstart {assignment}"),
            "observed_at": EARLY, **changes}


def make_input(expenses: list[Json] | None = None, decisions: list[Json] | None = None,
               **changes: Any) -> Json:
    """Two arms with two assignments each: a1 and a2 are the control, c1 and c2 the candidate."""
    return {"schema_version": 1, "kind": "economics_ledger_input", "series_id": "series-1",
            "cutoff": CUTOFF, "basis": PRIMARY[0], "unit": PRIMARY[1],
            "assignments": [{"assignment_id": name, "result_id": f"result-{name}",
                             "arm_id": f"arm-{name[0]}"} for name in ("a1", "a2", "c1", "c2")],
            "expenses": expenses or [], "decisions": decisions or [], "nonstarts": [],
            "measures": [], **changes}


def reversal_input(**changes: Any) -> Json:
    """The accepted work of the candidate is cheaper, but its stopped work is not."""
    return make_input([expense("x-1", "8", "a1"), expense("x-2", "1", "a2"),
                       expense("x-3", "6", "c1"), expense("x-4", "5", "c2")],
                      accepted("a1", "c1"), **changes)


def accept(record: Json) -> bool:
    return True


def refusing(*refused: str) -> Callable[[Json], bool]:
    """Verify everything except the records with one of these digests."""
    return lambda record: not {record.get("evidence_digest"),
                               record.get("source_digest")} & set(refused)


def arm(view: Json, name: str) -> Json:
    return next(item for item in view["arms"] if item["arm_id"] == f"arm-{name}")


def row(view: Json, assignment: str) -> Json:
    return next(item for item in view["rows"] if item["assignment_id"] == assignment)


def in_basis(rows: list[Json], basis: tuple[str, str] = PRIMARY) -> Json:
    return next(item for item in rows if (item["basis"], item["unit"]) == basis)


def price(view: Json, name: str, field: str = "prices",
          basis: tuple[str, str] = PRIMARY) -> Json:
    return in_basis(arm(view, name)[field], basis)


def gaps(view: Json) -> dict[str, list[str]]:
    return {item["kind"]: item["ids"] for item in view["gaps"]}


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


def shuffled(value: Any, source: random.Random) -> Any:
    """Change the order of every list and every object."""
    if isinstance(value, dict):
        keys = list(value)
        source.shuffle(keys)
        return {key: shuffled(value[key], source) for key in keys}
    if isinstance(value, list):
        items = [shuffled(item, source) for item in value]
        source.shuffle(items)
        return items
    return value


class LedgerCase(unittest.TestCase):
    def setUp(self) -> None:
        self.assertIsNotNone(ledger, "scripts/economics_ledger.py does not exist")

    def build(self, value: Json, verify: Callable[[Json], Any] = accept) -> Json:
        return ledger.build_ledger(value, verify)

    def assertRefused(self, value: Any) -> None:
        with self.assertRaises(ValueError):
            ledger.build_ledger(value, accept)

    def assertCosts(self, item: Json, known_amount: str | None, total: str | None,
                    *reasons: str) -> None:
        self.assertEqual((item["known_amount"], item["total"], item["reasons"]),
                         (known_amount, total, sorted(reasons)))

    def assertPrice(self, item: Json, total: str | None, value: str | None,
                    *reasons: str) -> None:
        self.assertEqual((item["total"], item["price"], item["reasons"]),
                         (total, value, sorted(reasons)))


class PriceTest(LedgerCase):
    def test_stopped_work_reverses_the_apparent_saving(self) -> None:
        view = self.build(reversal_input())

        self.assertPrice(price(view, "a"), "9", "9")
        self.assertPrice(price(view, "c"), "11", "11")
        self.assertEqual(Fraction(price(view, "a")["price"]) - Fraction(price(view, "c")["price"]),
                         -2)
        self.assertEqual(view["gaps"], [])
        self.assertIs(view["complete"], True)

    def test_failed_work_of_one_assignment_stays_in_the_price(self) -> None:
        value = reversal_input()
        value["expenses"] += [expense(f"x-retry-{number}", "2", "a1") for number in (1, 2)]

        view = self.build(value)

        self.assertPrice(price(view, "a"), "13", "13")
        self.assertEqual(row(view, "a1")["expense_ids"], ["x-1", "x-retry-1", "x-retry-2"])

    def test_price_is_exact(self) -> None:
        value = make_input([expense("x-1", "0.1", "a1"), expense("x-2", "0.2", "a2"),
                            expense("x-3", "10", "c1"), expense("x-4", "0", "c2")],
                           accepted("a1", "a2", "c1", "c2"))
        value["assignments"].append({"assignment_id": "c3", "result_id": "result-c3",
                                     "arm_id": "arm-c"})
        value["expenses"].append(expense("x-5", "0", "c3"))
        value["decisions"] += accepted("c3")

        view = self.build(value)

        self.assertPrice(price(view, "a"), "0.3", "0.15")
        self.assertPrice(price(view, "c"), "10", "10/3")

    def test_full_price_adds_the_allocated_one_time_cost(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-pilot", "6", purpose="one_time",
                                         allocations=shares(a1="1/3", c2="2/3")))

        view = self.build(value)

        self.assertPrice(price(view, "a"), "9", "9")
        self.assertPrice(price(view, "a", "full_prices"), "11", "11")
        self.assertPrice(price(view, "c", "full_prices"), "15", "15")
        self.assertEqual(arm(view, "a")["expense_ids"], ["x-1", "x-2"])
        self.assertEqual(arm(view, "a")["one_time_expense_ids"], ["x-pilot"])
        self.assertEqual(row(view, "a1")["expense_ids"], ["x-1"])


class AcceptanceTest(LedgerCase):
    def only_accepted(self, decisions: list[Json], verify: Callable[[Json], Any] = accept) -> Json:
        value = reversal_input()
        value["decisions"] = decisions
        return self.build(value, verify)

    def test_lost_evidence_keeps_the_expenses_and_withholds_the_price(self) -> None:
        for kind in ("technical", "procedural"):
            with self.subTest(kind):
                lost = sha(f"evidence result-a1 {kind} accepted 1")

                view = self.build(reversal_input(), refusing(lost))

                self.assertEqual(arm(view, "a")["accepted"], 0)
                self.assertPrice(price(view, "a"), "9", None, "no_accepted_results")
                self.assertEqual(arm(view, "a")["expense_ids"], ["x-1", "x-2"])
                self.assertEqual(row(view, "a1")["decisions"][kind]["reason"],
                                 "decision_unverified")
                self.assertEqual(gaps(view), {"decision_unverified": ["result-a1"]})
                self.assertPrice(price(view, "c"), "11", "11")

    def test_stopped_assignment_without_a_closure_halves_the_acceptance(self) -> None:
        view = self.build(reversal_input())

        self.assertEqual((arm(view, "a")["accepted"], arm(view, "a")["assigned"]), (1, 2))
        self.assertEqual(Fraction(arm(view, "a")["acceptance"]), Fraction(1, 2))
        self.assertEqual(arm(view, "a")["expense_ids"], ["x-1", "x-2"])
        self.assertEqual(row(view, "a2")["decisions"]["technical"],
                         {"state": "unresolved", "reason": "decision_absent", "evidence": []})
        self.assertIs(view["complete"], True)

    def test_only_the_value_true_verifies_a_decision(self) -> None:
        for answer in (1, "yes", None, [True]):
            with self.subTest(repr(answer)):
                view = self.build(reversal_input(), lambda record, answer=answer:
                                  answer if "evidence_digest" in record else True)

                self.assertEqual([item["accepted"] for item in view["arms"]], [0, 0])

    def test_accepted_result_needs_both_kinds_of_evidence(self) -> None:
        for kind in ("technical", "procedural"):
            with self.subTest(kind):
                view = self.only_accepted([decision("result-a1", kind)])

                self.assertIs(row(view, "a1")["accepted"], False)
                self.assertEqual(row(view, "a1")["decisions"][kind]["state"], "accepted")
                self.assertPrice(price(view, "a"), "9", None, "no_accepted_results")

    def test_each_changed_fact_of_a_decision_removes_the_acceptance(self) -> None:
        original = accepted("a1")
        self.assertIs(row(self.only_accepted(original, original.__contains__), "a1")["accepted"],
                      True)
        for number, record in enumerate(original):
            other_kind = original[1 - number]["kind"]
            for field, changed in (("result_id", "result-a2"), ("kind", other_kind),
                                   ("state", "rejected"), ("state", "reopened"),
                                   ("state", "unresolved"), ("sequence", 2),
                                   ("evidence_digest", sha("other")), ("observed_at", LATE)):
                with self.subTest(record["kind"], field=field, value=changed):
                    decisions = replaced(original, (number, field), changed)

                    view = self.only_accepted(decisions, original.__contains__)

                    self.assertIs(row(view, "a1")["accepted"], False)
                    self.assertEqual(arm(view, "a")["accepted"], 0)

    def test_highest_sequence_decides(self) -> None:
        first = accepted("a1")
        for state, is_accepted in (("rejected", False), ("reopened", False), ("accepted", True)):
            with self.subTest(state):
                later = decision("result-a1", "technical", state, 2)

                view = self.only_accepted([later, *first])

                self.assertIs(row(view, "a1")["accepted"], is_accepted)
                self.assertEqual(row(view, "a1")["decisions"]["technical"],
                                 {"state": state, "reason": None,
                                  "evidence": [later["evidence_digest"]]})
                self.assertEqual(view["gaps"], [])

    def test_unverified_withdrawal_does_not_restore_the_older_acceptance(self) -> None:
        later = decision("result-a1", "procedural", "reopened", 2)

        view = self.only_accepted([*accepted("a1"), later], refusing(later["evidence_digest"]))

        self.assertIs(row(view, "a1")["accepted"], False)
        self.assertEqual(gaps(view), {"decision_unverified": ["result-a1"]})

    def test_equal_sequences_with_different_states_are_unresolved(self) -> None:
        view = self.only_accepted([*accepted("a1"), decision("result-a1", "technical", "rejected")])

        found = row(view, "a1")["decisions"]["technical"]
        self.assertEqual((found["state"], found["reason"]), ("unresolved", "decision_conflict"))
        self.assertEqual(found["evidence"], sorted(
            sha(f"evidence result-a1 technical {state} 1") for state in ("accepted", "rejected")))
        self.assertEqual(gaps(view), {"decision_conflict": ["result-a1"]})
        self.assertIs(view["complete"], False)

    def test_equal_sequences_with_one_state_are_one_decision(self) -> None:
        second = decision("result-a1", "technical", evidence_digest=sha("second report"))

        view = self.only_accepted([*accepted("a1"), second, copy.deepcopy(second)],
                                  refusing(sha("second report")))

        self.assertEqual((arm(view, "a")["accepted"], view["gaps"]), (1, []))

    def test_stated_doubt_is_a_gap(self) -> None:
        view = self.only_accepted([*accepted("a1"),
                                   decision("result-a1", "technical", "unresolved", 2)])

        self.assertEqual(row(view, "a1")["decisions"]["technical"]["reason"],
                         "decision_unresolved")
        self.assertEqual(gaps(view), {"decision_unresolved": ["result-a1"]})

    def test_decision_counts_up_to_the_cutoff(self) -> None:
        for observed_at, count, found in ((CUTOFF, 1, {}), (LATE, 0, {
                "decision_after_cutoff": ["result-a1"]})):
            with self.subTest(observed_at):
                decisions = [dict(item, observed_at=observed_at) for item in accepted("a1")]

                view = self.only_accepted(decisions)

                self.assertEqual((arm(view, "a")["accepted"], gaps(view)), (count, found))

    def test_late_withdrawal_is_visible_and_does_not_decide(self) -> None:
        view = self.only_accepted([*accepted("a1"), decision(
            "result-a1", "technical", "reopened", 2, observed_at=LATE)])

        self.assertIs(row(view, "a1")["accepted"], True)
        self.assertEqual(gaps(view), {"decision_after_cutoff": ["result-a1"]})
        self.assertIs(view["complete"], False)


class MeasureTest(LedgerCase):
    def test_unverified_prices_stay_unknown_beside_the_measures(self) -> None:
        value = reversal_input(measures=[
            measure("m-tokens", "a1", "tokens", "input_tokens", "1200"),
            measure("m-human", "a1", "human_time", "minutes", "30"),
            measure("m-machine", "a1", "infrastructure_time", "minutes", "45")])
        value["expenses"][0]["costs"] = [cost(None, "subscription_unverified")]
        value["expenses"].append(expense("x-labor", None, "a1", category="review", costs=[
            cost(None, "labor_rate_unverified")]))

        view = self.build(value)

        self.assertCosts(in_basis(row(view, "a1")["costs"]), None, None,
                         "labor_rate_unverified", "subscription_unverified")
        self.assertEqual(row(view, "a1")["cost_state"], "unknown")
        self.assertPrice(price(view, "a"), None, None, "labor_rate_unverified",
                         "subscription_unverified")
        self.assertEqual(price(view, "a")["known_amount"], "1")
        self.assertEqual([(item["measure"], item["unit"], item["total"])
                          for item in row(view, "a1")["measures"]],
                         [("human_time", "minutes", "30"),
                          ("infrastructure_time", "minutes", "45"),
                          ("tokens", "input_tokens", "1200")])
        self.assertEqual({(item["basis"], item["unit"]) for item in arm(view, "a")["prices"]},
                         {PRIMARY})
        self.assertEqual(gaps(view), {"amount_unknown": ["x-1", "x-labor"]})
        self.assertPrice(price(view, "c"), "11", "11")

    def test_expense_without_a_verified_source_has_no_amount(self) -> None:
        for answer in (False, 1, None):
            with self.subTest(repr(answer)):
                view = self.build(reversal_input(), lambda record, answer=answer:
                                  answer if record.get("expense_id") == "x-1" else True)

                self.assertCosts(in_basis(row(view, "a1")["costs"]), None, None,
                                 "expense_unverified")
                self.assertPrice(price(view, "a"), None, None, "expense_unverified")
                self.assertEqual(arm(view, "a")["expense_ids"], ["x-1", "x-2"])
                self.assertEqual(gaps(view), {"amount_unknown": ["x-1"],
                                              "expense_unverified": ["x-1"]})

    def test_fewer_tokens_of_a_fixed_subscription_are_no_cash_saving(self) -> None:
        value = reversal_input(measures=[
            measure(f"m-{name}", name, "tokens", "input_tokens", quantity)
            for name, quantity in (("a1", "900"), ("a2", "100"), ("c1", "500"), ("c2", "200"))])
        for item in value["expenses"]:
            item["costs"] = [cost(None, "subscription_fixed")]

        view = self.build(value)

        totals = {item["arm_id"]: item["total"] for item in view["measures"]}
        self.assertEqual(totals, {"arm-a": "1000", "arm-c": "700"})
        self.assertEqual(view["cash_savings"], unknown("billing_evidence_absent"))
        self.assertPrice(price(view, "a"), None, None, "subscription_fixed")

    def test_bills_of_every_arm_are_still_no_statement_about_a_saving(self) -> None:
        self.assertEqual(self.build(reversal_input())["cash_savings"],
                         unknown("arms_not_compared"))

        value = reversal_input()
        value["basis"] = "estimate"
        for item in value["expenses"]:
            item["costs"][0]["basis"] = "estimate"
        self.assertEqual(self.build(value)["cash_savings"], unknown("billing_evidence_absent"))

    def test_missing_bill_of_one_arm_is_missing_billing_evidence(self) -> None:
        for number in range(4):
            with self.subTest(number):
                value = replaced(reversal_input(), ("expenses", number, "costs"),
                                 [cost(None, "subscription_fixed")])

                self.assertEqual(self.build(value)["cash_savings"],
                                 unknown("billing_evidence_absent"))

    def test_every_kind_and_unit_has_its_own_total(self) -> None:
        kinds = ("tokens", "human_time", "wait_time", "elapsed_time", "infrastructure_time",
                 "quota")
        value = reversal_input(measures=[
            measure(f"m-{kind}-{unit}-{name}", name, kind, unit, "2.5")
            for kind in kinds for unit in ("u", "v") for name in ("a1", "a2")])

        view = self.build(value)

        found = [item for item in view["measures"] if item["arm_id"] == "arm-a"]
        self.assertEqual([(item["measure"], item["unit"]) for item in found],
                         sorted((kind, unit) for kind in kinds for unit in ("u", "v")))
        for item in found:
            self.assertCosts(item, "5", "5")
        self.assertPrice(price(view, "a"), "9", "9")

    def test_absent_quantity_is_unknown_and_not_zero(self) -> None:
        value = reversal_input(measures=[measure("m-1", "a1", "tokens", "t", "10"),
                                         measure("m-2", "c1", "tokens", "t", None)])

        view = self.build(value)

        self.assertCosts(row(view, "a2")["measures"][0], None, None, "measure_absent")
        self.assertCosts(row(view, "c1")["measures"][0], None, None, "not_measured")
        by_arm = {item["arm_id"]: item for item in view["measures"]}
        self.assertCosts(by_arm["arm-a"], "10", None, "measure_absent")
        self.assertCosts(by_arm["arm-c"], None, None, "measure_absent", "not_measured")
        self.assertIs(view["complete"], True)

    def test_repeated_measure_counts_once_and_a_changed_one_is_a_conflict(self) -> None:
        first = measure("m-1", "a1", "tokens", "t", "10")
        again = dict(first, source_digest=sha("second report"), observed_at=CUTOFF)
        view = self.build(reversal_input(measures=[first, again]))
        self.assertCosts(row(view, "a1")["measures"][0], "10", "10")

        for field, changed in (("quantity", known("11")), ("quantity", unknown()),
                               ("assignment_id", "c1"), ("measure", "quota"), ("unit", "u")):
            with self.subTest(field, value=changed):
                second = dict(again, **{field: changed})

                view = self.build(reversal_input(measures=[first, second]))

                self.assertCosts(next(item for item in row(view, "a1")["measures"]
                                      if (item["measure"], item["unit"]) == ("tokens", "t")),
                                 None, None, "measure_conflict")
                self.assertEqual([(item["kind"], item["id"]) for item in view["conflicts"]],
                                 [("measure_identity", "m-1")])
                self.assertCountEqual(view["conflicts"][0]["claims"], [first, second])
                self.assertIs(view["complete"], False)

    def test_unverified_measure_has_no_quantity(self) -> None:
        item = measure("m-1", "a1", "tokens", "t", "10")

        view = self.build(reversal_input(measures=[item]), refusing(item["source_digest"]))

        self.assertCosts(row(view, "a1")["measures"][0], None, None, "measure_unverified")
        self.assertEqual(gaps(view), {"measure_unverified": ["m-1"]})


class PurposeTest(LedgerCase):
    def test_pilot_and_monitoring_in_two_summaries_count_once_by_purpose(self) -> None:
        pilot = expense("x-pilot", "6", "a1", purpose="one_time", category="pilot")
        monitoring = expense("x-monitor", "2", "a1", category="monitoring")
        second = [dict(item, source_digest=sha("second summary"), observed_at=CUTOFF)
                  for item in (pilot, monitoring)]

        view = self.build(make_input([pilot, monitoring, *second], accepted("a1")))

        self.assertCosts(in_basis(view["investment"]["costs"]), "6", "6")
        self.assertEqual(view["investment"]["expense_ids"], ["x-pilot"])
        self.assertCosts(in_basis(row(view, "a1")["costs"]), "2", "2")
        self.assertEqual(arm(view, "a")["expense_ids"], ["x-monitor"])
        self.assertEqual(in_basis(view["investment"]["pilot_spend"])["known_amount"], "8")
        self.assertEqual(view["conflicts"], [])

    def test_investment_without_an_expense_is_zero(self) -> None:
        view = self.build(reversal_input())

        self.assertEqual(view["investment"]["expense_ids"], [])
        self.assertCosts(in_basis(view["investment"]["costs"]), "0", "0")
        self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "20", "20")

    def test_unknown_investment_is_not_zero(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-pilot", None, "a1", purpose="one_time"))

        view = self.build(value)

        self.assertCosts(in_basis(view["investment"]["costs"]), None, None, "price_unverified")
        self.assertPrice(price(view, "a"), "9", "9")
        self.assertPrice(price(view, "a", "full_prices"), None, None, "price_unverified")
        self.assertEqual(gaps(view), {"amount_unknown": ["x-pilot"]})

    def test_unresolved_purpose_stays_visible_and_withholds_its_totals(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-open", "3", "a1", purpose="unresolved"))

        view = self.build(value)

        self.assertEqual(view["unresolved_expense_ids"], ["x-open"])
        self.assertCosts(in_basis(row(view, "a1")["costs"]), "8", None, "purpose_unresolved")
        self.assertPrice(price(view, "a"), None, None, "purpose_unresolved")
        self.assertPrice(price(view, "c"), "11", "11")
        self.assertCosts(in_basis(view["investment"]["costs"]), None, None, "purpose_unresolved")
        self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "23", "23")
        self.assertIs(view["complete"], False)


class AllocationTest(LedgerCase):
    def test_shared_expense_is_divided_by_its_shares(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-shared", "1", allocations=shares(
            a1="1/3", a2="1/3", c1="1/3")))

        view = self.build(value)

        self.assertCosts(in_basis(row(view, "a1")["costs"]), "25/3", "25/3")
        self.assertPrice(price(view, "a"), "29/3", "29/3")
        self.assertPrice(price(view, "c"), "34/3", "34/3")
        self.assertEqual([item for item in ("a", "c")
                          if "x-shared" in arm(view, item)["expense_ids"]], ["a", "c"])

    def test_shares_that_do_not_sum_to_one_allocate_nothing(self) -> None:
        for second, is_allocated in (("0.4", False), ("0.5", True), ("0.6", False)):
            with self.subTest(second):
                value = reversal_input()
                value["expenses"].append(expense("x-shared", "2", allocations=shares(
                    a1="0.5", a2=second)))

                view = self.build(value)

                self.assertEqual(view["unallocated_expense_ids"],
                                 [] if is_allocated else ["x-shared"])
                self.assertEqual(gaps(view), {} if is_allocated else {
                    "shares_unreconciled": ["x-shared"]})
                self.assertIs(view["complete"], is_allocated)
                self.assertEqual(price(view, "a")["known_amount"], "11" if is_allocated else "9")
                self.assertEqual(in_basis(view["investment"]["pilot_spend"])["total"], "22")

    def test_unallocated_expense_stays_in_the_pilot_spend_and_withholds_every_arm(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-loose", "7"))

        view = self.build(value)

        self.assertEqual(view["unallocated_expense_ids"], ["x-loose"])
        self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "27", "27")
        for name, amount in (("a", "9"), ("c", "11")):
            self.assertEqual(price(view, name)["known_amount"], amount)
            self.assertPrice(price(view, name), None, None, "expense_unallocated")
        self.assertCosts(in_basis(view["investment"]["costs"]), "0", "0")
        self.assertIs(view["complete"], False)

    def test_unallocated_one_time_expense_withholds_the_investment(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-loose", "7", purpose="one_time"))

        view = self.build(value)

        self.assertEqual((view["unallocated_expense_ids"], view["investment"]["expense_ids"]),
                         (["x-loose"], []))
        self.assertCosts(in_basis(view["investment"]["costs"]), None, None, "expense_unallocated")
        self.assertPrice(price(view, "a"), "9", "9")
        self.assertPrice(price(view, "a", "full_prices"), None, None, "expense_unallocated")
        self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "27", "27")


class IdentityTest(LedgerCase):
    def test_source_and_time_of_a_repeated_expense_do_not_matter(self) -> None:
        for field, changed in (("source_digest", sha("other")), ("observed_at", CUTOFF),
                               ("observed_at", LATE)):
            with self.subTest(field, value=changed):
                value = reversal_input()
                value["expenses"].append(dict(value["expenses"][0], **{field: changed}))

                view = self.build(value)

                self.assertPrice(price(view, "a"), "9", "9")
                self.assertIs(view["complete"], True)

    def test_equal_shares_and_costs_in_another_form_or_order_are_one_expense(self) -> None:
        costs = [cost("4"), cost("5", basis=ESTIMATE)]
        first = expense("x-1", None, costs=costs, allocations=shares(a1="0.5", a2="1/2"))
        second = dict(first, costs=costs[::-1], allocations=shares(a2="0.5", a1="1/2"))

        view = self.build(make_input([first, second], accepted("a1")))

        self.assertEqual(view["conflicts"], [])
        self.assertPrice(price(view, "a"), "4", "4")

    def test_each_changed_fact_of_an_expense_is_a_conflict(self) -> None:
        first = expense("x-1", "8", "a1")
        for path, changed in (
                (("purpose",), "one_time"), (("purpose",), "unresolved"),
                (("category",), "review"), (("costs", 0, "value"), "9"),
                (("costs", 0, "basis"), "estimate"), (("costs", 0, "unit"), "unit-2"),
                (("costs",), [cost(None, "price_unverified")]), (("costs",), []),
                (("allocations", "value", 0, "assignment_id"), "a2"),
                (("allocations", "value", 0, "share"), "0.9"),
                (("allocations",), unknown("allocation_unknown"))):
            with self.subTest(path, value=changed):
                second = replaced(first, path, changed)
                value = reversal_input()
                value["expenses"].append(second)

                view = self.build(value)

                self.assertEqual(len(view["conflicts"]), 1)
                conflict = view["conflicts"][0]
                self.assertEqual((conflict["kind"], conflict["id"]), ("expense_identity", "x-1"))
                self.assertCountEqual(conflict["claims"], [value["expenses"][0], second])
                self.assertNotIn("x-1", arm(view, "a")["expense_ids"])
                self.assertNotIn("x-1", view["investment"]["expense_ids"])
                self.assertEqual(price(view, "a")["known_amount"], "1")
                self.assertPrice(price(view, "a"), None, None, "expense_conflict")
                self.assertEqual(row(view, "a1")["cost_state"], "unknown")
                self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "12", None,
                                 "expense_conflict")
                self.assertIs(view["complete"], False)

    def test_conflict_keeps_every_record_of_the_expense(self) -> None:
        first = expense("x-1", "8", "a1")
        records = [first, dict(first, source_digest=sha("second report")),
                   dict(first, category="review")]

        view = self.build(make_input([*records, copy.deepcopy(first)]))

        self.assertCountEqual(view["conflicts"][0]["claims"], records)

    def test_different_reasons_of_an_unknown_amount_are_a_conflict(self) -> None:
        first = expense("x-1", None, "a1")

        view = self.build(make_input([first, dict(first, costs=[cost(None, "rate_missing")])]))

        self.assertEqual(len(view["conflicts"]), 1)

    def test_conflict_about_the_purpose_withholds_the_investment(self) -> None:
        first = expense("x-1", "8", "a1")

        view = self.build(make_input([first, dict(first, purpose="one_time")]))

        self.assertCosts(in_basis(view["investment"]["costs"]), None, None, "expense_conflict")

    def test_one_verified_source_proves_a_repeated_expense(self) -> None:
        value = reversal_input()
        value["expenses"].append(dict(value["expenses"][0], source_digest=sha("weak report")))

        view = self.build(value, refusing(sha("weak report")))

        self.assertPrice(price(view, "a"), "9", "9")
        self.assertIs(view["complete"], True)

    def test_unlisted_identifiers_are_gaps_and_never_omitted(self) -> None:
        value = reversal_input(nonstarts=[nonstart("a9")],
                               measures=[measure("m-9", "a9", "tokens", "t", "1")])
        value["expenses"].append(expense("x-9", "4", "a9"))
        value["decisions"] += [decision("result-a9", "technical")]

        view = self.build(value)

        self.assertEqual(gaps(view), {
            "decision_unlisted": ["result-a9"], "expense_unlisted": ["x-9"],
            "measure_unlisted": ["m-9"], "nonstart_unlisted": ["a9"]})
        self.assertEqual(len(view["rows"]), 4)
        self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "20", None,
                         "expense_unlisted")
        self.assertPrice(price(view, "a"), None, None, "expense_unlisted")
        self.assertIs(view["complete"], False)

    def test_expense_with_one_unlisted_share_is_not_divided(self) -> None:
        value = reversal_input()
        value["expenses"].append(expense("x-9", "4", allocations=shares(a1="0.5", a9="0.5")))

        view = self.build(value)

        self.assertCosts(in_basis(row(view, "a1")["costs"]), "8", None, "expense_unlisted")
        self.assertEqual(gaps(view), {"expense_unlisted": ["x-9"]})
        self.assertNotIn("x-9", arm(view, "a")["expense_ids"])

    def test_late_expense_still_counts_and_is_visible(self) -> None:
        value = replaced(reversal_input(), ("expenses", 1, "observed_at"), LATE)

        view = self.build(value)

        self.assertPrice(price(view, "a"), "9", "9")
        self.assertEqual(gaps(view), {"expense_after_cutoff": ["x-2"]})
        self.assertIs(view["complete"], False)


class NonstartTest(LedgerCase):
    def without_second(self, **changes: Any) -> Json:
        value = reversal_input(**changes)
        del value["expenses"][1]
        return value

    def test_never_started_assignment_is_a_verified_zero(self) -> None:
        view = self.build(self.without_second(
            nonstarts=[nonstart("a2")], measures=[measure("m-1", "a1", "tokens", "t", "5")]))

        self.assertEqual(row(view, "a2")["cost_state"], "verified_zero")
        self.assertCosts(in_basis(row(view, "a2")["costs"]), "0", "0")
        self.assertCosts(row(view, "a2")["measures"][0], "0", "0")
        self.assertPrice(price(view, "a"), "8", "8")
        self.assertEqual(arm(view, "a")["assigned"], 2)
        self.assertIs(view["complete"], True)

    def test_unobserved_assignment_is_unknown_and_not_free(self) -> None:
        view = self.build(self.without_second())

        self.assertEqual(row(view, "a2")["cost_state"], "unknown")
        self.assertCosts(in_basis(row(view, "a2")["costs"]), None, None, "cost_unobserved")
        self.assertEqual(price(view, "a")["known_amount"], "8")
        self.assertPrice(price(view, "a"), None, None, "cost_unobserved")
        self.assertPrice(price(view, "c"), "11", "11")
        self.assertCosts(in_basis(view["investment"]["pilot_spend"]), "19", None,
                         "cost_unobserved")
        self.assertEqual(gaps(view), {"cost_unobserved": ["a2"]})

    def test_nonstart_needs_a_verified_and_timely_proof(self) -> None:
        for kind, claim, verify in (
                ("nonstart_unverified", nonstart("a2"), refusing(sha("nonstart a2"))),
                ("nonstart_after_cutoff", nonstart("a2", observed_at=LATE), accept)):
            with self.subTest(kind):
                view = self.build(self.without_second(nonstarts=[claim]), verify)

                self.assertEqual(row(view, "a2")["cost_state"], "unknown")
                self.assertEqual(gaps(view), {kind: ["a2"], "cost_unobserved": ["a2"]})

    def test_observed_work_contradicts_a_nonstart(self) -> None:
        claims: dict[str, Json] = {
            "one-time expense": {"expenses": [expense("x-9", "1", "a2", purpose="one_time")]},
            "unresolved expense": {"expenses": [expense("x-9", "1", "a2", purpose="unresolved")]},
            "unpriced expense": {"expenses": [expense("x-9", None, "a2")]},
            "unreconciled share": {"expenses": [expense("x-9", "1", allocations=shares(a2="0.5"))]},
            "disputed expense": {"expenses": [expense("x-9", "1", "a2"),
                                              expense("x-9", "2", "a2")]},
            "expense shared with an unlisted assignment": {"expenses": [
                expense("x-9", "1", allocations=shares(a2="0.5", a9="0.5"))]},
            "quantity": {"measures": [measure("m-9", "a2", "tokens", "t", "1")]},
            "unknown quantity": {"measures": [measure("m-9", "a2", "tokens", "t", None)]},
            "accepted decision": {"decisions": [decision("result-a2", "technical")]}}
        for name, records in claims.items():
            with self.subTest(name):
                value = self.without_second(nonstarts=[nonstart("a2")])
                for field, items in records.items():
                    value[field] += items

                view = self.build(value)

                self.assertEqual(row(view, "a2")["cost_state"], "unknown")
                self.assertEqual(gaps(view)["nonstart_contradicted"], ["a2"])
                self.assertIsNone(price(view, "a")["price"])

    def with_decisions(self, *history: tuple[str, int], kind: str = "technical",
                       observed_at: str = EARLY, verify: Callable[[Json], Any] = accept) -> Json:
        """Claim that a2 never started beside this history of its decisions."""
        value = self.without_second(nonstarts=[nonstart("a2")])
        value["decisions"] += [decision("result-a2", kind, state, sequence,
                                        observed_at=observed_at) for state, sequence in history]
        return self.build(value, verify)

    def assertContradicted(self, view: Json) -> None:
        self.assertEqual(gaps(view).get("nonstart_contradicted"), ["a2"])
        self.assertEqual(row(view, "a2")["cost_state"], "unknown")
        self.assertPrice(price(view, "a"), None, None, "cost_unobserved")
        self.assertIs(view["complete"], False)

    def test_replaced_or_disputed_acceptance_contradicts_a_nonstart(self) -> None:
        for kind in ("technical", "procedural"):
            for history in ((("accepted", 1), ("reopened", 2)), (("accepted", 1), ("rejected", 2)),
                            (("accepted", 1), ("unresolved", 2)),
                            (("accepted", 1), ("rejected", 1)), (("reopened", 1),),
                            (("reopened", 1), ("rejected", 2))):
                with self.subTest(kind, history=history):
                    self.assertContradicted(self.with_decisions(*history, kind=kind))

    def test_unverified_acceptance_or_withdrawal_contradicts_a_nonstart(self) -> None:
        for state in ("accepted", "reopened"):
            with self.subTest(state):
                self.assertContradicted(self.with_decisions(
                    (state, 1), verify=lambda record: record.get("result_id") != "result-a2"))

    def test_acceptance_at_the_cutoff_contradicts_a_nonstart(self) -> None:
        self.assertContradicted(self.with_decisions(("accepted", 1), ("reopened", 2),
                                                    observed_at=CUTOFF))

    def test_rejection_or_doubt_alone_does_not_contradict_a_nonstart(self) -> None:
        for state, found in (("rejected", {}), ("unresolved", {
                "decision_unresolved": ["result-a2"]})):
            with self.subTest(state):
                view = self.with_decisions((state, 1))

                self.assertEqual(row(view, "a2")["cost_state"], "verified_zero")
                self.assertPrice(price(view, "a"), "8", "8")
                self.assertEqual(gaps(view), found)

    def test_late_acceptance_does_not_contradict_a_nonstart(self) -> None:
        for state in ("accepted", "reopened"):
            with self.subTest(state):
                view = self.with_decisions((state, 1), observed_at=LATE)

                self.assertEqual(row(view, "a2")["cost_state"], "verified_zero")
                self.assertEqual(gaps(view), {"decision_after_cutoff": ["result-a2"]})

    def test_spend_wins_over_the_claim_of_no_start(self) -> None:
        view = self.build(reversal_input(nonstarts=[nonstart("a2")]))

        self.assertEqual(row(view, "a2")["cost_state"], "known")
        self.assertPrice(price(view, "a"), "9", "9")
        self.assertEqual(gaps(view), {"nonstart_contradicted": ["a2"]})
        self.assertIs(view["complete"], False)

    def test_every_claim_of_a_disputed_expense_contradicts_a_nonstart(self) -> None:
        for name, other in (("a2", "c2"), ("c2", "a2")):
            with self.subTest(name):
                value = self.without_second(nonstarts=[nonstart(name)])
                value["expenses"] = [expense("x-9", "1", name), expense("x-9", "1", other)]

                view = self.build(value)

                self.assertEqual(row(view, name)["cost_state"], "unknown")
                self.assertEqual(gaps(view)["nonstart_contradicted"], [name])

    def test_measured_zero_supports_a_nonstart(self) -> None:
        view = self.build(self.without_second(
            nonstarts=[nonstart("a2")], measures=[measure("m-9", "a2", "tokens", "t", "0")]))

        self.assertEqual(row(view, "a2")["cost_state"], "verified_zero")

    def test_known_expense_of_zero_is_no_nonstart(self) -> None:
        view = self.build(make_input([expense("x-1", "0", "a1")]))

        self.assertEqual(row(view, "a1")["cost_state"], "known")
        self.assertCosts(in_basis(row(view, "a1")["costs"]), "0", "0")


class BasisTest(LedgerCase):
    def test_two_bases_keep_separate_totals_and_prices(self) -> None:
        value = reversal_input()
        for item in value["expenses"]:
            item["costs"].append(cost("10", basis=ESTIMATE))

        view = self.build(value)

        self.assertPrice(price(view, "a"), "9", "9")
        self.assertPrice(price(view, "a", basis=ESTIMATE), "20", "20")
        self.assertEqual([(item["basis"], item["unit"]) for item in row(view, "a1")["costs"]],
                         [PRIMARY, ESTIMATE])

    def test_unknown_amount_withholds_only_its_basis(self) -> None:
        for name, costs in (("null", [cost("8"), cost(None, "rate_missing", ESTIMATE)]),
                            ("absent", [cost("8")])):
            with self.subTest(name):
                value = reversal_input()
                for item in value["expenses"]:
                    item["costs"].append(cost("10", basis=ESTIMATE))
                value["expenses"][0]["costs"] = costs

                view = self.build(value)

                self.assertPrice(price(view, "a"), "9", "9")
                self.assertEqual(row(view, "a1")["cost_state"], "known")
                self.assertPrice(price(view, "a", basis=ESTIMATE), None, None,
                                 "rate_missing" if name == "null" else "amount_absent")
                self.assertEqual(price(view, "a", basis=ESTIMATE)["known_amount"], "10")
                self.assertPrice(price(view, "c", basis=ESTIMATE), "20", "20")
                self.assertIs(view["complete"], True)

    def test_amount_only_in_another_basis_is_unknown_in_the_contrast(self) -> None:
        value = replaced(reversal_input(), ("expenses", 0, "costs", 0, "unit"), "unit-2")

        view = self.build(value)

        self.assertEqual(row(view, "a1")["cost_state"], "unknown")
        self.assertPrice(price(view, "a"), None, None, "amount_absent")
        self.assertEqual(gaps(view), {"amount_unknown": ["x-1"]})

    def test_basis_of_the_contrast_is_shown_without_any_expense(self) -> None:
        view = self.build(make_input())

        self.assertPrice(price(view, "a"), None, None, "cost_unobserved", "no_accepted_results")
        self.assertEqual(gaps(view), {"cost_unobserved": ["a1", "a2", "c1", "c2"]})


class ConservationTest(LedgerCase):
    PLACES = ("recurring", "one_time", "unresolved", "unallocated", "unreconciled", "unlisted",
              "conflict")

    def generated(self, source: random.Random) -> tuple[Json, dict[str, tuple[str, Json]]]:
        """Return an input and the place that every expense was built for."""
        names = [f"{letter}{number}" for letter in "abc"
                 for number in range(1, source.randint(1, 3) + 1)]
        value = make_input(assignments=[
            {"assignment_id": name, "result_id": f"result-{name}", "arm_id": f"arm-{name[0]}"}
            for name in names])
        built: dict[str, tuple[str, Json]] = {}
        for number in range(source.randint(0, 12)):
            place = source.choice(self.PLACES)
            members = source.sample(names, source.randint(1, min(3, len(names))))
            parts = {name: f"1/{len(members)}" if len(members) > 1 else "1" for name in members}
            if place == "unlisted":
                parts = {members[0]: "0.25", "z9": "0.75"}
            if place == "unreconciled":
                parts[members[0]] = source.choice(("1/7", "3/2"))
            purpose = {"recurring": "recurring", "one_time": "one_time",
                       "unresolved": "unresolved"}.get(place) or source.choice(
                           ("recurring", "one_time", "unresolved"))
            costs = [cost(source.choice(("0", "0.1", "2", "7.25", "1000000000000000000001")),
                          basis=basis) for basis in (PRIMARY, ESTIMATE)]
            if source.random() < 0.2:
                costs[source.randrange(2)].update(value=None, reason="price_unverified")
            item = expense(f"x-{number}", None, purpose=purpose, costs=costs,
                           allocations=unknown() if place == "unallocated" else shares(**parts))
            value["expenses"] += [item] * source.randint(1, 2)
            if source.random() < 0.4:
                value["expenses"].append(dict(item, source_digest=sha(f"again {number}")))
            if place == "conflict":
                value["expenses"].append(dict(item, category="another"))
            built[item["expense_id"]] = (place, item)
        value["decisions"] = accepted(*source.sample(names, source.randint(0, len(names))))
        return value, built

    def test_every_expense_has_exactly_one_place(self) -> None:
        source = random.Random(1)
        for case in range(150):
            value, built = self.generated(source)
            view = self.build(value)
            found = {
                "recurring": {item for part in view["arms"] for item in part["expense_ids"]},
                "one_time": set(view["investment"]["expense_ids"]),
                "unresolved": set(view["unresolved_expense_ids"]),
                "unallocated": set(view["unallocated_expense_ids"]),
                "unlisted": set(gaps(view).get("expense_unlisted", [])),
                "conflict": {item["id"] for item in view["conflicts"]}}
            expected: dict[str, set[str]] = {name: set() for name in found}
            for name, (place, _) in built.items():
                expected["unallocated" if place == "unreconciled" else place].add(name)
            with self.subTest(case):
                self.assertEqual(found, expected)
                self.assertEqual(sum(map(len, found.values())), len(built))

    def test_totals_equal_the_sums_of_the_disjoint_expenses(self) -> None:
        source = random.Random(2)
        for case in range(150):
            value, built = self.generated(source)
            view = self.build(value)
            for basis in (PRIMARY, ESTIMATE):
                amounts = {name: next(item["value"] for item in record["costs"]
                                      if (item["basis"], item["unit"]) == basis)
                           for name, (_, record) in built.items()}
                with self.subTest(case, basis=basis):
                    if built or basis == PRIMARY:
                        self.check_totals(view, built, amounts, basis)

    def check_totals(self, view: Json, built: dict[str, tuple[str, Json]],
                     amounts: dict[str, str | None], basis: tuple[str, str]) -> None:
        def expected(place: str, weight: Callable[[Json], Fraction]) -> list[Fraction]:
            return [Fraction(str(amounts[name])) * weight(record)
                    for name, (found, record) in built.items()
                    if found == place and amounts[name] is not None and weight(record)]

        def check(item: Json, parts: list[Fraction], is_free: bool = False) -> None:
            text = item["known_amount"]
            if text is None:
                self.assertEqual(parts, [])
                self.assertTrue(item["reasons"])
            else:
                self.assertTrue(parts or is_free)
                self.assertEqual(Fraction(text), sum(parts))
            self.assertEqual(item["total"], None if item["reasons"] else text)

        def share_of(names: set[str]) -> Callable[[Json], Fraction]:
            return lambda record: sum((Fraction(item["share"])
                                       for item in record["allocations"]["value"]
                                       if item["assignment_id"] in names), Fraction(0))

        for item in view["rows"]:
            check(in_basis(item["costs"], basis),
                  expected("recurring", share_of({item["assignment_id"]})))
        for item in view["arms"]:
            members = {found["assignment_id"] for found in view["rows"]
                       if found["arm_id"] == item["arm_id"]}
            shown = dict(in_basis(item["prices"], basis))
            shown["reasons"] = [reason for reason in shown["reasons"]
                                if reason != "no_accepted_results"]
            check(shown, expected("recurring", share_of(members)))
        whole = [part for place in ("recurring", "one_time", "unresolved", "unallocated",
                                    "unreconciled")
                 for part in expected(place, lambda record: Fraction(1))]
        check(in_basis(view["investment"]["costs"], basis),
              expected("one_time", lambda record: Fraction(1)), is_free=True)
        check(in_basis(view["investment"]["pilot_spend"], basis), whole, is_free=True)

    def test_order_of_the_input_changes_no_byte(self) -> None:
        source = random.Random(3)
        for case in range(60):
            value, _ = self.generated(source)
            value["measures"] = [measure(f"m-{number}", item["assignment_id"], "tokens", "t", "2")
                                 for number, item in enumerate(value["assignments"])]
            value["nonstarts"] = [nonstart(value["assignments"][0]["assignment_id"])]
            value["decisions"] += [decision(value["assignments"][0]["result_id"], "technical",
                                            "rejected")]
            before = canonical(value)

            results = {canonical(self.build(item)) for item in (
                value, shuffled(value, source), shuffled(value, source))}

            with self.subTest(case):
                self.assertEqual(len(results), 1)
                self.assertEqual(canonical(value), before)

    def test_removing_the_price_of_any_expense_never_lowers_a_total(self) -> None:
        value = reversal_input()
        for number, item in enumerate(value["expenses"]):
            with self.subTest(item["expense_id"]):
                changed = replaced(value, ("expenses", number, "costs"),
                                   [cost(None, "price_unverified")])
                name = "a" if number < 2 else "c"

                view = self.build(changed)

                self.assertPrice(price(view, name), None, None, "price_unverified")
                self.assertIs(view["complete"], False)


class ShapeTest(LedgerCase):
    def full_input(self) -> Json:
        value = reversal_input(nonstarts=[nonstart("a2")],
                               measures=[measure("m-1", "a1", "tokens", "t", "5")])
        value["expenses"] += [expense("x-5", "2", "a1", purpose="one_time"),
                              expense("x-6", None, "c1"), expense("x-7", "3")]
        return value

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        view = self.build(self.full_input())

        self.assertEqual(set(view), {
            "schema_version", "kind", "series_id", "cutoff", "basis", "unit", "rows", "arms",
            "investment", "unresolved_expense_ids", "unallocated_expense_ids", "conflicts",
            "gaps", "measures", "cash_savings", "complete"})
        self.assertEqual((view["schema_version"], view["kind"]), (1, "economics_ledger"))
        self.assertEqual([view[field] for field in ("series_id", "cutoff", "basis", "unit")],
                         ["series-1", CUTOFF, *PRIMARY])
        amounts = {"known_amount", "total", "reasons"}
        for item in view["rows"]:
            self.assertEqual(set(item), {"assignment_id", "result_id", "arm_id", "cost_state",
                                         "costs", "expense_ids", "accepted", "decisions",
                                         "measures"})
            self.assertEqual(set(item["costs"][0]), {"basis", "unit", *amounts})
            self.assertEqual(set(item["measures"][0]), {"measure", "unit", *amounts})
            self.assertEqual(set(item["decisions"]), {"technical", "procedural"})
        for item in view["arms"]:
            self.assertEqual(set(item), {"arm_id", "assigned", "accepted", "acceptance",
                                         "expense_ids", "one_time_expense_ids", "prices",
                                         "full_prices"})
            self.assertEqual(set(item["prices"][0]), {"basis", "unit", "price", *amounts})
            self.assertEqual(set(item["full_prices"][0]), {"basis", "unit", "price", *amounts})
        self.assertEqual(set(view["investment"]), {"expense_ids", "costs", "pilot_spend"})
        self.assertEqual(set(view["measures"][0]), {"arm_id", "measure", "unit", *amounts})
        self.assertEqual(set(view["gaps"][0]), {"kind", "ids"})
        self.assertEqual(json.loads(canonical(view)), view)

    def test_every_listed_assignment_has_one_row_with_its_identifiers(self) -> None:
        value = self.full_input()

        view = self.build(value)

        self.assertEqual([{field: item[field] for field in
                           ("assignment_id", "result_id", "arm_id")} for item in view["rows"]],
                         value["assignments"])
        self.assertEqual([item["arm_id"] for item in view["arms"]], ["arm-a", "arm-c"])
        self.assertEqual([item["cost_state"] for item in view["rows"]],
                         ["known", "known", "unknown", "known"])

    def test_verifier_cannot_change_the_result(self) -> None:
        def spoil(record: Json) -> bool:
            for field in list(record):
                record[field] = "spoiled"
            return True

        value = self.full_input()
        before = copy.deepcopy(value)

        self.assertEqual(self.build(value, spoil), self.build(before))
        self.assertEqual(value, before)

    def test_failure_of_the_verifier_is_not_hidden(self) -> None:
        for field in ("expense_id", "measure_id", "sequence"):
            with self.subTest(field):
                def verify(record: Json, field: str = field) -> bool:
                    if field in record:
                        raise RuntimeError("verifier unavailable")
                    return True

                with self.assertRaises(RuntimeError):
                    self.build(self.full_input(), verify)

    def test_result_shares_no_record_with_the_input(self) -> None:
        value = reversal_input()
        value["expenses"].append(dict(value["expenses"][0], category="review"))
        view = self.build(value)
        before = copy.deepcopy(view)

        for item in value["expenses"]:
            item["costs"][0]["value"] = "99"
            item["allocations"]["value"].clear()

        self.assertEqual(view, before)


class RefusalTest(LedgerCase):
    def rich_input(self) -> Json:
        value = reversal_input(nonstarts=[nonstart("a2")],
                               measures=[measure("m-1", "a1", "tokens", "t", "5")])
        value["expenses"] = [value["expenses"][0], expense("x-7", None)]
        value["decisions"] = value["decisions"][:1]
        return value

    def test_input_that_is_no_record_is_refused(self) -> None:
        for value in ({}, None, [], "ledger", 1, [make_input()]):
            with self.subTest(repr(value)[:20]):
                self.assertRefused(value)

    def test_empty_or_repeated_assignments_are_refused(self) -> None:
        self.assertRefused(make_input(assignments=[]))
        for field in ("assignment_id", "result_id"):
            with self.subTest(field):
                value = make_input()
                value["assignments"][1][field] = value["assignments"][0][field]
                self.assertRefused(value)

    def test_missing_verifier_is_refused(self) -> None:
        for verify in (None, True, "verify"):
            with self.subTest(repr(verify)), self.assertRaises(ValueError):
                ledger.build_ledger(reversal_input(), verify)

    def test_each_missing_and_each_unknown_field_is_refused(self) -> None:
        value = self.rich_input()
        for path, child in paths(value):
            if path and isinstance(path[-1], str):
                with self.subTest("missing", path=path):
                    self.assertRefused(without(value, path))
            if isinstance(child, dict):
                with self.subTest("unknown", path=path):
                    self.assertRefused(replaced(value, (*path, "extra"), 1))

    def test_values_of_another_type_are_refused_everywhere(self) -> None:
        value = self.rich_input()
        self.build(value)
        for path, child in paths(value):
            for wrong in (0.5, {}, {1: 2}, ["x", ["y"]], None, True, float("nan")):
                if path and child != wrong:
                    with self.subTest(path, wrong=repr(wrong)):
                        self.assertRefused(replaced(value, path, wrong))

    def test_deeply_nested_value_is_refused(self) -> None:
        nested: Any = []
        for _ in range(5000):
            nested = [nested]
        for path in (("expenses", 0, "costs"), ("series_id",)):
            with self.subTest(path):
                value = self.rich_input()
                container_of(value, path)[path[-1]] = nested
                self.assertRefused(value)

    def test_unlisted_choice_or_malformed_value_is_refused(self) -> None:
        value = self.rich_input()
        for path, wrong in (
                (("schema_version",), 2), (("kind",), "economics_ledger"),
                (("cutoff",), "2030-01-10"), (("cutoff",), "2030-02-30T00:00:00Z"),
                (("series_id",), ""), (("series_id",), "a b"),
                (("assignments", 0, "arm_id"), ""), (("expenses", 0, "purpose"), "pilot"),
                (("expenses", 0, "source_digest"), "A" * 64),
                (("expenses", 0, "observed_at"), "yesterday"),
                (("expenses", 0, "costs"), [cost("1"), cost("2")]),
                (("decisions", 0, "kind"), "owner"), (("decisions", 0, "state"), "done"),
                (("decisions", 0, "sequence"), 0), (("decisions", 0, "sequence"), -1),
                (("measures", 0, "measure"), "money"),
                (("measures", 0, "quantity"), known("-1")),
                (("nonstarts", 0, "evidence_digest"), "digest")):
            with self.subTest(path, wrong=wrong):
                self.assertRefused(replaced(value, path, wrong))

    def test_noncanonical_amounts_and_shares_are_refused(self) -> None:
        value = self.rich_input()
        for amount in ("-1", "+1", "1.0", "01", ".5", "1e3", "NaN", "Infinity", " 1", "1/2", "", 1):
            with self.subTest(amount=amount):
                self.assertRefused(replaced(value, ("expenses", 0, "costs", 0, "value"), amount))
        path = ("expenses", 0, "allocations", "value", 0, "share")
        for share in ("0", "-1", "0/1", "1/0", "1.0", "one", "", 1):
            with self.subTest(share=share):
                self.assertRefused(replaced(value, path, share))
        self.assertRefused(replaced(value, ("expenses", 0, "allocations", "value"), [
            {"assignment_id": "a1", "share": "0.5"}, {"assignment_id": "a1", "share": "0.5"}]))

    def test_observation_has_exactly_one_null(self) -> None:
        value = self.rich_input()
        for path in (("expenses", 0, "allocations"), ("measures", 0, "quantity")):
            with self.subTest(path):
                self.assertRefused(replaced(value, (*path, "reason"), "also_unknown"))
                self.assertRefused(replaced(value, path, unknown(None)))  # type: ignore[arg-type]
        self.assertRefused(replaced(value, ("expenses", 0, "costs", 0, "value"), None))

    def test_refused_input_never_reaches_the_verifier(self) -> None:
        seen: list[Json] = []

        with self.assertRaises(ValueError):
            ledger.build_ledger(replaced(self.rich_input(), ("nonstarts", 0, "extra"), 1),
                                seen.append)

        self.assertEqual(seen, [])


def attempt(name: str) -> Json:
    return {"attempt_id": name, "result_id": "result-1", "parent_attempt_id": None}


def make_envelope(project: str = "project-1", **changes: Any) -> Json:
    """One priced response, one aggregate without its responses and one shared expense."""
    names = ("attempt-1", "attempt-2")
    response = {"provider": "provider-a", "provider_scope": "scope-1", "response_id": "resp-1"}
    return {"schema_version": 1, "kind": "delivery", "project_id": project, "task_id": "task-1",
            "generation": 1, "source_revision": "a" * 40, "delivery_revision": "b" * 40,
            "cutoff": CUTOFF, "observation_end": EARLY,
            "assignments": [{"result_id": "result-1", "required_obligation_ids": ["technical"]}],
            "expected_attempts": [attempt(name) for name in names],
            "observed_attempts": [{**attempt(name), "run_id": f"run-{name}", "role": "implementer",
                                   "phase": "execution", "status": known("completed"),
                                   "model": known("model-x")} for name in names],
            "responses": [{**response, "attempt_id": "attempt-1", "usage": {"tokens": known(100)},
                           "costs": [cost("2")]}],
            "subtotals": [{"subtotal_id": "sub-1", "attempt_id": "attempt-2", "costs": [cost("3")],
                           "coverage": known([{**response, "response_id": "resp-9"}])}],
            "shared_expenses": [{"expense_id": "shared-1", "costs": [cost("4")], "coverage": [
                {"attempt_id": name, "share": "1/2"} for name in names]}], **changes}


def report_of(envelope: Json, verify: Callable[[Json], bool] = accept) -> Json:
    return delivery.build_report(envelope, verify, verify)


def complete_envelope() -> Json:
    """Give every coverage flag its verified evidence and leave no gap."""
    value = make_envelope(subtotals=[], shared_expenses=[], lint_snapshot=known("stable"))
    value["expected_attempts"].pop()
    value["observed_attempts"].pop()
    value["assignments"][0]["contract"] = "contract-1"
    value["quality_revisions"] = [{
        "result_id": "result-1", "delivery_revision": "b" * 40, "contract": "contract-1",
        "obligation_id": "technical", "sequence": 1, "reviewer": "reviewer-1",
        "decision": "accepted", "authority": "authority-1", "evidence_digest": sha("review"),
        "observed_at": EARLY}]
    value["coverage_evidence"] = [{
        "subject": subject, "state": "complete", "reason": None, "authority": "authority-1",
        "evidence_digest": sha(subject), "observed_at": EARLY}
        for subject in ("inventory", "usage", "exposure", "follow_up")]
    return value


def random_envelope(source: random.Random) -> Json:
    """Build a valid delivery with random gaps, claims and decisions."""
    results = [f"result-{number}" for number in range(1, source.randint(2, 4))]
    names = [f"attempt-{number}" for number in range(1, source.randint(2, 6))]
    owner = {name: source.choice([*results, "result-9"]) for name in names}
    expected = [name for name in names if owner[name] != "result-9" and source.random() < 0.8]
    observed = [name for name in names if name not in expected or source.random() < 0.5]
    listed = sorted({*expected, *observed})
    value = make_envelope(
        assignments=[{"result_id": name, "required_obligation_ids": ["technical", "tests"],
                      "contract": "contract-1", "planned": planned()} for name in results],
        expected_attempts=[dict(attempt(name), result_id=owner[name]) for name in expected],
        observed_attempts=[{**attempt(name), "result_id": owner[name], "run_id": f"run-{name}",
                            "role": "implementer", "phase": "execution",
                            "status": source.choice((known("completed"), known("cancelled"),
                                                     unknown())),
                            "model": source.choice((known("model-x"), known("model-y"),
                                                    unknown()))} for name in observed],
        responses=[], subtotals=[], shared_expenses=[],
        observation_end=source.choice((EARLY, LATE)),
        lint_snapshot=source.choice((known("stable"), known("unstable"), unknown())),
        inapplicable_flags=source.choice(([], ["exposure"], ["follow_up"])))
    for number, name in enumerate(observed):
        response = dict(make_envelope()["responses"][0], response_id=f"resp-{number}",
                        attempt_id=name)
        if source.random() < 0.7:
            value["responses"].append(response)
        if source.random() < 0.2:
            value["responses"].append(dict(response, costs=[cost("7")]))
        if source.random() < 0.2:
            value["responses"].append(dict(response, response_id=f"resp-{number}-b", usage={}))
    if observed and source.random() < 0.5:
        value["shared_expenses"] = [{"expense_id": "shared-1", "costs": [cost("4")], "coverage": [
            {"attempt_id": source.choice(observed), "share": "1"}]}]
    if listed and source.random() < 0.3:
        value["waits"] = [{"wait_id": "wait-1", "attempt_id": source.choice(listed),
                           "clock": known("clock-1"), "start_ms": 0, "end_ms": 5}]
    value["quality_revisions"] = [
        dict(complete_envelope()["quality_revisions"][0], result_id=name, obligation_id=kind,
             sequence=sequence, decision=source.choice(("accepted", "rejected", "reopened")),
             evidence_digest=sha(f"{name} {kind} {sequence}"))
        for name in results for kind in ("technical", "tests") for sequence in (1, 2)
        if source.random() < 0.5]
    value["coverage_evidence"] = [
        {**complete_envelope()["coverage_evidence"][0], "subject": subject,
         **source.choice(({"state": "complete", "reason": None},
                          {"state": "unknown", "reason": "source_unavailable"})),
         "evidence_digest": sha(f"{subject} {name}"),
         **({"result_id": name} if name else {})}
        for subject in ("no_work", "no_work", "inventory", "usage", "exposure", "follow_up")
        for name in (*results, None) if (name or subject != "no_work") and source.random() < 0.6]
    return value


def place(record: Json) -> bytes:
    """Name what one evidence file proves in a record. A verifier gives one answer for it."""
    if record.get("subject") == "no_work":
        return canonical(record)
    return canonical([record["evidence_digest"], record.get("result_id"),
                      record.get("obligation_id"), record.get("subject")])


def random_verifier(source: random.Random, envelope: Json) -> Callable[[Json], bool]:
    """Decide at random, but once for each place of an evidence file."""
    likely = source.random()
    records = envelope["quality_revisions"] + envelope["coverage_evidence"]
    answers = {name: source.random() < likely for name in sorted(set(map(place, records)))}
    return lambda record: answers[place(record)]


def share_evidence(source: random.Random, envelope: Json) -> Json:
    """Let a few evidence files prove many records and add records for the same places."""
    value = copy.deepcopy(envelope)
    for field in ("quality_revisions", "coverage_evidence"):
        value[field] += copy.deepcopy(value[field])
        for record in value[field]:
            record["evidence_digest"] = sha(source.choice(("file-1", "file-2")))
            if "sequence" in record:
                record["sequence"] = source.randint(1, 3)
            else:
                record["state"], record["reason"] = source.choice((
                    ("complete", None), ("complete", None), ("unknown", "source_unavailable"),
                    ("incomplete", "source_unavailable")))
    return value


def unlisted_envelope() -> Json:
    """Add an attempt of an unlisted result that only a shared expense pays."""
    value = complete_envelope()
    value["observed_attempts"].append(dict(
        make_envelope()["observed_attempts"][1], result_id="result-9"))
    value["shared_expenses"] = [{"expense_id": "shared-1", "costs": [cost("4")],
                                 "coverage": [{"attempt_id": "attempt-2", "share": "1"}]}]
    return value


def doubtful_envelope(source: random.Random) -> Json:
    """Doubt several flags, each for the delivery and with one file for every assignment."""
    value = unlisted_envelope()
    if source.random() < 0.5:
        value["assignments"].append(dict(value["assignments"][0], result_id="result-2"))
    claims = value["coverage_evidence"]
    value["coverage_evidence"] = list(claims)
    for claim in claims:
        doubt = dict(claim, state=source.choice(("unknown", "incomplete")),
                     reason="source_unavailable", evidence_digest=sha(source.choice("ab")))
        if source.random() < 0.9:
            value["coverage_evidence"].append(doubt)
        if source.random() < 0.9:
            value["coverage_evidence"] += [dict(doubt, result_id=item["result_id"])
                                           for item in value["assignments"]]
    return value


def two_result_envelope() -> Json:
    """Give two assignments one attempt each and evidence for every flag."""
    value = detailed_envelope()
    value["assignments"].append(dict(copy.deepcopy(value["assignments"][0]),
                                     result_id="result-2"))
    value["quality_revisions"].append(dict(value["quality_revisions"][0], result_id="result-2",
                                           evidence_digest=sha("review-2")))
    for field in ("expected_attempts", "observed_attempts"):
        value[field][1]["result_id"] = "result-2"
    return value


def planned(**changes: str) -> Json:
    return {field: known(changes.get(field, f"{field}-x"))
            for field in ("arm", "phase", "class", "model")}


def detailed_envelope() -> Json:
    """Extend the complete delivery with a second attempt, a wait, a plan and a subtotal."""
    value = complete_envelope()
    second = make_envelope()["observed_attempts"][1]
    value["expected_attempts"].append(attempt("attempt-2"))
    value["observed_attempts"].append(second)
    first = value["responses"][0]
    value["responses"].append(dict(copy.deepcopy(first), response_id="resp-2",
                                   attempt_id="attempt-2", costs=[cost("3")]))
    value["subtotals"] = [{
        "subtotal_id": "sub-1", "attempt_id": "attempt-1", "costs": [cost("2")],
        "coverage": known([{field: first[field] for field in
                            ("provider", "provider_scope", "response_id")}])}]
    value["assignments"][0]["planned"] = planned()
    value["waits"] = [{"wait_id": "wait-1", "attempt_id": "attempt-1", "clock": known("clock-1"),
                       "start_ms": 0, "end_ms": 5}]
    return value


class DeliveryTest(LedgerCase):
    def forged(self, envelope: Json, other: Json) -> Json:
        """Report another envelope under the input digest of the first one."""
        report = report_of(other)
        report["input_digest"] = report_of(envelope)["input_digest"]
        self.assertIs(delivery.validate_report(report), report)
        return report

    def assertForgeryRefused(self, envelope: Json, other: Json, field: str) -> None:
        report = self.forged(envelope, other)
        self.assertNotEqual(report[field], report_of(envelope)[field])
        self.assertIs(ledger.delivery_expenses(envelope, report_of(envelope))["complete"],
                      report_of(envelope)["status"] == "complete")
        with self.assertRaises(ValueError):
            ledger.delivery_expenses(envelope, report)

    def test_report_without_a_gap_of_the_envelope_is_refused(self) -> None:
        clean = detailed_envelope()
        self.assertEqual(report_of(clean)["status"], "complete")
        for kind, path, changed in (
                ("lint_unstable", ("lint_snapshot",), known("unstable")),
                ("lint_unknown", ("lint_snapshot",), unknown()),
                ("observation_after_cutoff", ("observation_end",), LATE),
                ("attempt_status_unknown", ("observed_attempts", 0, "status"), unknown())):
            with self.subTest(kind):
                envelope = replaced(clean, path, changed)
                self.assertIn(kind, {item["name"] for item in self.expenses(envelope)["flags"]})

                self.assertForgeryRefused(envelope, clean, "gaps")
                self.assertForgeryRefused(clean, envelope, "gaps")

    def test_report_with_another_gap_of_the_envelope_is_refused(self) -> None:
        unstable = replaced(detailed_envelope(), ("lint_snapshot",), known("unstable"))
        self.assertForgeryRefused(unstable, without(unstable, ("lint_snapshot",)), "gaps")

        first, second = (replaced(detailed_envelope(), ("observed_attempts", number, "status"),
                                  unknown()) for number in (0, 1))
        self.assertForgeryRefused(first, second, "gaps")

    def test_changed_fact_that_no_verifier_decides_is_refused(self) -> None:
        clean = detailed_envelope()
        response = ("responses", 1)
        priceless = replaced(clean, (*response, "costs"), [
            cost("3"), cost(None, "rate_missing", ESTIMATE)])
        itemized = replaced(clean, (*response, "usage", "tokens"), known(0))
        aggregate = without(itemized, response)
        aggregate["subtotals"].append({
            "subtotal_id": "sub-2", "attempt_id": "attempt-2", "costs": [cost("3")],
            "coverage": known([{"provider": "provider-a", "provider_scope": "scope-1",
                                "response_id": "resp-9"}])})
        doubtful = without(clean, ("coverage_evidence", 2))
        self.assertEqual(clean["coverage_evidence"][2]["subject"], "exposure")
        for name, envelope, other, field in (
                ("planned group", clean, replaced(
                    clean, ("assignments", 0, "planned"), planned(phase="another")), "groups"),
                ("status of an attempt", replaced(
                    clean, ("observed_attempts", 0, "status"), known("cancelled")), clean,
                 "populations"),
                ("interrupted attempt", replaced(
                    clean, ("observed_attempts", 0, "status"), known("stopped")), clean,
                 "populations"),
                ("flag that does not apply", doubtful,
                 dict(doubtful, inapplicable_flags=["exposure"]), "coverage"),
                ("basis without an amount", priceless, replaced(
                    priceless, (*response, "costs", 1, "basis"), "another"), "prices"),
                ("cost without its response", aggregate, itemized, "coverage"),
                ("obligation", clean, replaced(replaced(
                    clean, ("assignments", 0, "required_obligation_ids"), ["another"]),
                    ("quality_revisions", 0, "obligation_id"), "another"), "decisions")):
            with self.subTest(name):
                self.assertForgeryRefused(envelope, other, field)

    def test_changed_part_of_a_report_is_refused(self) -> None:
        clean = detailed_envelope()
        for field, path, changed in (
                ("project_id", ("project_id",), "project-2"), ("task_id", ("task_id",), "task-2"),
                ("generation", ("generation",), 2), ("source_revision", ("source_revision",),
                                                     "c" * 40),
                ("cutoff", ("cutoff",), "2030-01-09T00:00:00Z"),
                ("totals", ("responses", 1, "costs", 0, "value"), "4"),
                ("attempts", ("expected_attempts",), clean["expected_attempts"][:1]),
                ("conflicts", ("observed_attempts", 1, "parent_attempt_id"), "attempt-1"),
                ("excluded_subtotal_ids", ("subtotals", 0, "subtotal_id"), "sub-2"),
                ("model_deviations", ("observed_attempts", 0, "model"), known("another")),
                ("resources", ("responses", 0, "usage", "tokens"), known(101)),
                ("wait_union_ms", ("waits", 0, "end_ms"), 6)):
            with self.subTest(field):
                self.assertForgeryRefused(clean, replaced(clean, path, changed), field)
        moved = replaced(clean, ("delivery_revision",), "d" * 40)
        moved["quality_revisions"][0]["delivery_revision"] = "d" * 40
        self.assertForgeryRefused(clean, moved, "delivery_revision")

    def test_report_of_any_verifier_is_accepted(self) -> None:
        source = random.Random(5)
        flagged = 0
        for case in range(150):
            envelope = random_envelope(source)
            decided, proven = ({canonical(item): source.random() < 0.6
                                for item in envelope[field]}
                               for field in ("quality_revisions", "coverage_evidence"))
            report = delivery.build_report(envelope, lambda item: decided[canonical(item)],
                                           lambda item: proven[canonical(item)])
            with self.subTest(case):
                found = ledger.delivery_expenses(envelope, report)

                self.assertIs(found["complete"], report["status"] == "complete")
                flagged += bool(report["populations"]["nonstart"]["ids"])
        self.assertGreater(flagged, 10)

    def assertReportRefused(self, envelope: Json, report: Json) -> None:
        with self.assertRaises(ValueError):
            ledger.delivery_expenses(envelope, report)

    def test_complete_report_without_its_evidence_is_refused(self) -> None:
        full = complete_envelope()
        late = copy.deepcopy(full)
        for record in late["quality_revisions"] + late["coverage_evidence"]:
            record["observed_at"] = LATE
        stated = copy.deepcopy(full)
        for record in stated["coverage_evidence"]:
            record.update(state="incomplete", reason="source_unavailable")
        for name, envelope in (
                ("no evidence", dict(full, quality_revisions=[], coverage_evidence=[])),
                ("no coverage evidence", dict(full, coverage_evidence=[])),
                ("no evidence of one flag", without(full, ("coverage_evidence", 1))),
                ("no decision", dict(full, quality_revisions=[])),
                ("all evidence after the cutoff", late), ("only incomplete claims", stated),
                ("rejection reported as accepted", replaced(
                    full, ("quality_revisions", 0, "decision"), "rejected"))):
            with self.subTest(name):
                report = self.forged(envelope, full)
                self.assertEqual(report["status"], "complete")

                self.assertReportRefused(envelope, report)

    def test_unattempted_assignment_is_no_nonstart_without_its_claim(self) -> None:
        envelope = complete_envelope()
        envelope["assignments"].append(dict(envelope["assignments"][0], result_id="result-2"))
        envelope["quality_revisions"].append(dict(
            envelope["quality_revisions"][0], result_id="result-2", decision="rejected"))
        proven = copy.deepcopy(envelope)
        proven["coverage_evidence"].append(dict(
            envelope["coverage_evidence"][0], subject="no_work", result_id="result-2"))
        report = self.forged(envelope, proven)
        self.assertEqual(report["populations"]["nonstart"]["ids"], ["result-2"])
        self.assertEqual(report["status"], "complete")
        self.assertIs(self.expenses(proven)["complete"], True)

        self.assertReportRefused(envelope, report)
        self.assertReportRefused(replaced(proven, ("coverage_evidence", 4), dict(
            proven["coverage_evidence"][4], state="unknown", reason="source_unavailable")), report)

    def test_one_file_has_one_answer_for_the_records_of_one_place(self) -> None:
        full = complete_envelope()
        revision, claim = full["quality_revisions"][0], full["coverage_evidence"][1]
        for name, field, added in (
                ("withdrawal", "quality_revisions",
                 dict(revision, sequence=2, decision="reopened")),
                ("open claim", "coverage_evidence",
                 dict(claim, state="unknown", reason="source_unavailable"))):
            with self.subTest(name):
                envelope = dict(full, **{field: [*full[field], added]})
                self.assertIs(self.expenses(envelope)["complete"], False)

                self.assertReportRefused(envelope, self.forged(envelope, full))

    def test_one_file_can_be_confirmed_for_some_of_its_places(self) -> None:
        full = complete_envelope()
        revision, claim = full["quality_revisions"][0], full["coverage_evidence"][1]
        own = dict(claim, result_id="result-1", state="unknown", reason="source_unavailable")
        two_obligations = replaced(full, ("assignments", 0, "required_obligation_ids"),
                                   ["technical", "tests"])
        two_obligations["quality_revisions"].append(dict(revision, obligation_id="tests"))
        one_file = copy.deepcopy(full)
        for record in one_file["coverage_evidence"]:
            record["evidence_digest"] = sha("one file")
        both = dict(full, coverage_evidence=[*full["coverage_evidence"], own])
        reverse = copy.deepcopy(both)
        reverse["coverage_evidence"][1], reverse["coverage_evidence"][4] = (
            dict(own, state="complete", reason=None),
            dict(claim, state="unknown", reason="source_unavailable"))
        for name, envelope, refused in (
                ("one of two obligations", two_obligations,
                 lambda record: record.get("obligation_id") == "tests"),
                ("one of several flags", one_file,
                 lambda record: record.get("subject") == "usage"),
                ("the delivery and not its assignment", both,
                 lambda record: record.get("subject") == "usage" and "result_id" in record),
                ("the assignment and not the delivery", reverse,
                 lambda record: record.get("subject") == "usage" and "result_id" not in record)):
            with self.subTest(name):
                report = report_of(envelope, lambda record: not refused(record))
                self.assertNotEqual(report, report_of(envelope))

                self.assertIs(ledger.delivery_expenses(envelope, report)["complete"],
                              report["status"] == "complete")

    def test_file_for_an_assignment_says_nothing_about_an_unlisted_one(self) -> None:
        envelope = unlisted_envelope()
        doubt = dict(envelope["coverage_evidence"][1], state="unknown",
                     reason="source_unavailable", evidence_digest=sha("doubt"))
        envelope["coverage_evidence"] += [doubt, dict(doubt, result_id="result-1")]
        report = report_of(envelope, lambda record: record != doubt)
        self.assertNotEqual(report, report_of(envelope))

        for honest in (report, report_of(envelope)):
            self.assertIs(ledger.delivery_expenses(envelope, honest)["complete"], False)

    def test_refused_doubt_about_usage_stands_beside_a_doubt_about_another_flag(self) -> None:
        for number, subject in ((0, "inventory"), (2, "exposure"), (3, "follow_up")):
            with self.subTest(subject):
                envelope = unlisted_envelope()
                claims = envelope["coverage_evidence"]
                self.assertEqual(claims[number]["subject"], subject)
                doubt, other = (dict(claims[index], state="unknown", reason="source_unavailable",
                                     evidence_digest=sha(f"doubt {index}"))
                                for index in (1, number))
                claims += [doubt, dict(doubt, result_id="result-1"), other]
                report = report_of(envelope, lambda record, refused=doubt: record != refused)
                self.assertNotEqual(report, report_of(envelope))

                self.assertIs(ledger.delivery_expenses(envelope, report)["complete"], False)

    def test_one_file_has_no_second_answer_for_a_doubt_about_usage(self) -> None:
        envelope = unlisted_envelope()
        doubt = dict(envelope["coverage_evidence"][1], state="unknown",
                     reason="source_unavailable")
        self.assertEqual(doubt["subject"], "usage")
        envelope["coverage_evidence"] += [doubt, dict(doubt, result_id="result-1")]
        self.assertIs(self.expenses(envelope)["complete"], False)

        self.assertReportRefused(envelope, report_of(envelope, lambda record: record != doubt))

    def test_report_of_any_verifier_of_any_evidence_is_accepted(self) -> None:
        source = random.Random(11)
        for case in range(150):
            envelope = (doubtful_envelope if case % 3 == 2 else random_envelope)(source)
            if case % 3 < 2 and source.random() < 0.3 and envelope["observed_attempts"]:
                source.choice(envelope["observed_attempts"])["result_id"] = source.choice(
                    [*(item["result_id"] for item in envelope["assignments"]), "result-9"])
            if case % 3 == 1:
                envelope = share_evidence(source, envelope)
            for _ in range(3):
                verify = random_verifier(source, envelope)
                report = delivery.build_report(envelope, verify,
                                               source.choice((verify, verify, None)))
                with self.subTest(case):
                    found = ledger.delivery_expenses(envelope, report)

                    self.assertIs(found["complete"], report["status"] == "complete")

    def test_difference_in_a_single_part_is_refused(self) -> None:
        clean = detailed_envelope()
        renamed = json.loads(canonical(clean).replace(b"attempt-2", b"attempt-3"))
        disputed, changed = (dict(clean, responses=[*clean["responses"], dict(
            clean["responses"][1], costs=[cost(value)])]) for value in ("8", "9"))
        other_model, third_model = (replaced(
            clean, ("observed_attempts", 0, "model"), known(name)) for name in ("other", "third"))
        first, second = (replaced(two_result_envelope(), ("responses", number, "usage"), {})
                         for number in (0, 1))
        for field, envelope, other in (
                ("attempts", clean, renamed), ("conflicts", disputed, changed),
                ("model_deviations", other_model, third_model), ("coverage", first, second)):
            with self.subTest(field):
                report, expected = self.forged(envelope, other), report_of(envelope)
                self.assertEqual([name for name in report if report[name] != expected[name]],
                                 [field])
                if field == "coverage":
                    self.assertEqual(report[field]["delivery"], expected[field]["delivery"])

                self.assertReportRefused(envelope, report)

    def test_set_shares_no_part_with_its_inputs(self) -> None:
        envelope = make_envelope()
        envelope["responses"].append(dict(envelope["responses"][0], costs=[cost("9")]))
        report = report_of(envelope)
        before = copy.deepcopy((envelope, report))
        found = ledger.delivery_expenses(envelope, report)

        for _, part in list(paths(found)):
            if isinstance(part, (dict, list)):
                part.clear()

        self.assertEqual((envelope, report), before)

    def expenses(self, envelope: Json) -> Json:
        return ledger.delivery_expenses(envelope, report_of(envelope))

    def ids(self, envelope: Json) -> dict[str, str]:
        return {item["kind"]: item["expense_id"] for item in self.expenses(envelope)["expenses"]}

    def booked(self, envelopes: list[Json], owners: dict[str, str]) -> Json:
        """Book the expenses of several deliveries with the assignment of their attempt."""
        return self.build(make_input([
            {"expense_id": item["expense_id"], "purpose": "recurring", "category": "execution",
             "costs": item["costs"], "source_digest": found["input_digest"], "observed_at": EARLY,
             "allocations": shares(**{owners[item["attempt_ids"][0]]: "1"})}
            for found in map(self.expenses, envelopes) for item in found["expenses"]
            if item["kind"] == "response"], accepted("a1")))

    def test_recorded_identifiers_of_each_kind_and_project(self) -> None:
        self.assertEqual(self.ids(make_envelope()), {
            "response": "x-e4aea7fb16087a2ff28a1b43fa533424",
            "aggregate": "x-7f4a865642a400e28bb27bce7e3c4da9",
            "shared_expense": "x-919cf2e30c00841f8de7a68931bfcdb6"})
        other = self.ids(make_envelope("project-2"))
        self.assertEqual(other["response"], "x-e4aea7fb16087a2ff28a1b43fa533424")
        self.assertEqual(other["shared_expense"], "x-d22db02d71b0f0d5370e0d4dc40b7261")
        self.assertNotEqual(other["aggregate"], "x-7f4a865642a400e28bb27bce7e3c4da9")

    def test_each_part_of_a_response_reference_changes_the_identifier(self) -> None:
        for field in ("provider", "provider_scope", "response_id"):
            with self.subTest(field):
                value = replaced(make_envelope(), ("responses", 0, field), "another")
                self.assertNotEqual(self.ids(value)["response"],
                                    self.ids(make_envelope())["response"])

    def test_attempt_role_and_amount_are_no_part_of_the_identifier(self) -> None:
        expected = self.ids(make_envelope())
        for path, changed in ((("responses", 0, "attempt_id"), "attempt-2"),
                              (("responses", 0, "costs", 0, "value"), "5"),
                              (("observed_attempts", 0, "role"), "reviewer"),
                              (("task_id",), "task-2")):
            with self.subTest(path):
                self.assertEqual(self.ids(replaced(make_envelope(), path, changed)), expected)

    def test_one_response_in_reports_of_two_projects_counts_once(self) -> None:
        envelopes = [make_envelope(), make_envelope("project-2")]

        view = self.booked(envelopes, {"attempt-1": "a1", "attempt-2": "a2"})

        self.assertEqual(arm(view, "a")["expense_ids"], ["x-e4aea7fb16087a2ff28a1b43fa533424"])
        self.assertCosts(in_basis(row(view, "a1")["costs"]), "2", "2")
        self.assertEqual(view["conflicts"], [])

    def test_changed_attempt_or_amount_of_one_response_is_a_conflict(self) -> None:
        for path, changed in ((("responses", 0, "attempt_id"), "attempt-2"),
                              (("responses", 0, "costs", 0, "value"), "5")):
            with self.subTest(path):
                second = replaced(make_envelope("project-2"), path, changed)

                view = self.booked([make_envelope(), second],
                                   {"attempt-1": "a1", "attempt-2": "a2"})

                self.assertEqual([item["id"] for item in view["conflicts"]],
                                 ["x-e4aea7fb16087a2ff28a1b43fa533424"])
                self.assertIsNone(price(view, "a")["known_amount"])

    def test_set_has_exactly_the_recorded_fields(self) -> None:
        envelope = make_envelope()
        report = report_of(envelope)
        before = copy.deepcopy((envelope, report))

        found = ledger.delivery_expenses(envelope, report)

        self.assertEqual({field: found[field] for field in
                          ("schema_version", "kind", "project_id", "task_id", "input_digest")},
                         {"schema_version": 1, "kind": "delivery_expense_set",
                          "project_id": "project-1", "task_id": "task-1",
                          "input_digest": report["input_digest"]})
        self.assertEqual(set(found), {"schema_version", "kind", "project_id", "task_id",
                                      "input_digest", "expenses", "flags", "complete"})
        shared = next(item for item in found["expenses"] if item["kind"] == "shared_expense")
        self.assertEqual(shared, {
            "expense_id": "x-919cf2e30c00841f8de7a68931bfcdb6", "kind": "shared_expense",
            "reference": {"expense_id": "shared-1"}, "attempt_ids": ["attempt-1", "attempt-2"],
            "costs": [cost("4")]})
        self.assertEqual([item["expense_id"] for item in found["expenses"]],
                         sorted(item["expense_id"] for item in found["expenses"]))
        self.assertEqual((envelope, report), before)

    def test_complete_delivery_has_no_flag(self) -> None:
        envelope = complete_envelope()
        report = report_of(envelope)
        self.assertEqual(report["status"], "complete")

        found = ledger.delivery_expenses(envelope, report)

        self.assertEqual((found["flags"], found["complete"]), ([], True))

    def test_flag_that_does_not_apply_is_no_gap(self) -> None:
        envelope = dict(complete_envelope(), inapplicable_flags=["exposure"])
        envelope["coverage_evidence"] = [item for item in envelope["coverage_evidence"]
                                         if item["subject"] != "exposure"]

        found = self.expenses(envelope)

        self.assertEqual((found["flags"], found["complete"]), ([], True))

    def test_each_incomplete_coverage_flag_is_reported(self) -> None:
        for number, item in enumerate(complete_envelope()["coverage_evidence"]):
            name = item["subject"]
            with self.subTest(name):
                found = self.expenses(without(complete_envelope(), ("coverage_evidence", number)))

                self.assertIn({"kind": "coverage", "name": name, "details": [f"{name}_unproven"]},
                              found["flags"])
                self.assertIn({"kind": "gap", "name": "coverage_unknown", "details": [name]},
                              found["flags"])
                self.assertIs(found["complete"], False)

    def test_gap_conflict_and_unpriced_attempt_are_reported(self) -> None:
        envelope = make_envelope(subtotals=[], shared_expenses=[])
        envelope["responses"].append(dict(envelope["responses"][0], costs=[cost("9")]))
        report = report_of(envelope)

        found = ledger.delivery_expenses(envelope, report)

        self.assertEqual(found["expenses"], [])
        flags = {kind: [(item["name"], item["details"]) for item in found["flags"]
                        if item["kind"] == kind]
                 for kind in ("coverage", "gap", "conflict", "unpriced_attempt")}
        self.assertEqual(sum(map(len, flags.values())), len(found["flags"]))
        self.assertEqual(flags["gap"], [(gap["kind"], gap["ids"]) for gap in report["gaps"]])
        self.assertEqual(flags["conflict"], [("response_identity",
                                              report["conflicts"][0]["claims"])])
        self.assertEqual({item["costs"][0]["value"] for item in flags["conflict"][0][1]},
                         {"2", "9"})
        self.assertEqual(flags["unpriced_attempt"], [("attempt-1", []), ("attempt-2", [])])
        self.assertIs(found["complete"], False)

    def test_order_of_the_envelope_changes_no_byte(self) -> None:
        source = random.Random(4)
        results = {canonical(self.expenses(shuffled(make_envelope(), source))) for _ in range(5)}

        self.assertEqual(len(results), 1)

    def test_report_of_another_envelope_is_refused(self) -> None:
        envelope = make_envelope()
        for path, changed in ((("project_id",), "project-2"), (("task_id",), "task-2"),
                              (("generation",), 2), (("cutoff",), LATE),
                              (("responses", 0, "costs", 0, "value"), "5"),
                              (("responses", 0, "attempt_id"), "attempt-2"),
                              (("observed_attempts", 0, "role"), "reviewer")):
            with self.subTest(path), self.assertRaises(ValueError):
                ledger.delivery_expenses(envelope, report_of(replaced(envelope, path, changed)))

    def test_consistent_report_with_a_changed_fact_is_refused(self) -> None:
        envelope = make_envelope()
        for path, changed in ((("resources", 0, "known_total"), 99),
                              (("excluded_subtotal_ids",), ["sub-9"]),
                              (("input_digest",), sha("other"))):
            with self.subTest(path):
                report = replaced(report_of(envelope), path, changed)
                self.assertIs(delivery.validate_report(report), report)

                with self.assertRaises(ValueError):
                    ledger.delivery_expenses(envelope, report)

    def test_malformed_envelope_or_report_is_refused(self) -> None:
        envelope = make_envelope()
        report = report_of(envelope)
        ledger.delivery_expenses(envelope, report)
        for name, record in (("envelope", envelope), ("report", report)):
            for path, child in paths(record):
                for wrong in (0.5, {1: 2}, ["x", ["y"]], None):
                    if child == wrong:
                        continue
                    changed = replaced(record, path, wrong) if path else wrong
                    pair = (changed, report) if name == "envelope" else (envelope, changed)
                    with self.subTest(name, path=path, wrong=repr(wrong)):
                        with self.assertRaises(ValueError):
                            ledger.delivery_expenses(*pair)


def delivery_row(envelope: Json | None = None, *names: str) -> Json:
    """Book a finished delivery for some assignments with equal shares."""
    envelope, names = envelope or make_envelope(), names or ("a1", "a2")
    found = ledger.delivery_expenses(envelope, report_of(envelope))
    return {"assignment_ids": list(names), "set": found, "expenses": [
        {"expense_id": item["expense_id"], "purpose": "recurring", "category": "execution",
         "allocations": shares(**{name: f"1/{len(names)}" if len(names) > 1 else "1"
                                  for name in names}),
         "observed_at": EARLY} for item in found["expenses"]]}


def disputed_envelope() -> Json:
    """Dispute expenses and attempts in every way that a delivery report can show."""
    value = make_envelope()
    priced, whole = value["responses"][0], value["subtotals"][0]
    shared = value["shared_expenses"][0]

    def response(name: str, amount: str) -> Json:
        return dict(priced, response_id=name, costs=[cost(amount)])

    def subtotal(name: str, amount: str, *covered: str, **changes: Any) -> Json:
        keys = [{**whole["coverage"]["value"][0], "response_id": item} for item in covered]
        return {**whole, "subtotal_id": name, "costs": [cost(amount)], "coverage": known(keys),
                **changes}

    value["observed_attempts"][1]["parent_attempt_id"] = "attempt-1"
    value["responses"] += [response("resp-twice", "1"), response("resp-twice", "2"),
                           response("resp-outside", "1"), response("resp-other", "1")]
    value["subtotals"] += [
        subtotal("sub-twice", "1", "resp-3"), subtotal("sub-twice", "2", "resp-3"),
        subtotal("sub-overlap", "1", "resp-4"), subtotal("sub-overlap-2", "1", "resp-4"),
        subtotal("sub-outside", "1", "resp-outside"),
        subtotal("sub-other", "9", "resp-other", attempt_id="attempt-1"),
        subtotal("sub-open", "1", coverage=unknown("not_itemized"))]
    value["shared_expenses"] += [
        dict(shared, expense_id="shared-twice"),
        dict(shared, expense_id="shared-twice", costs=[cost("5")]),
        dict(shared, expense_id="shared-part", coverage=[
            {"attempt_id": "attempt-1", "share": "1/2"}])]
    return value


def flags_of_every_kind() -> list[Json]:
    """Return one flag of every kind and with every conflict and every kind of claim."""
    flags = delivery_row(disputed_envelope())["set"]["flags"]
    chosen = {(flag["kind"], flag["name"] if flag["kind"] == "conflict" else ""): flag
              for flag in flags if flag["kind"] != "gap" or flag["details"]}
    chosen["unpriced_attempt", ""] = {
        "kind": "unpriced_attempt", "name": "attempt-3", "details": []}
    return list(chosen.values())


def strange_values() -> list[Any]:
    """Return values of every type that no field of a set accepts without a check."""
    deep: list[Any] = []
    for _ in range(5000):
        deep = [deep]
    return [None, True, -1, 1.5, 10 ** 5000, "", "\ud800", "x" * 10 ** 5, [], [None], [[]], [{}],
            {}, {1: 2, "a": 3}, {"a"}, object(), deep]


class DeliveryRowTest(LedgerCase):
    """The ledger takes the amounts of a delivery only from its finished set."""

    def setUp(self) -> None:
        super().setUp()
        for name in ("expenses_of_delivery", "is_delivery_expense"):
            if not hasattr(ledger, name):
                self.fail(f"scripts/economics_ledger.py has no {name}")

    def assertRowRefused(self, row: Any) -> None:
        with self.assertRaises(ValueError):
            ledger.expenses_of_delivery(row)

    def test_booked_expenses_have_the_costs_and_the_digest_of_the_set(self) -> None:
        row = delivery_row()

        found = ledger.expenses_of_delivery(row)

        costs = {item["expense_id"]: item["costs"] for item in row["set"]["expenses"]}
        self.assertEqual(len(found), 3)
        self.assertEqual(sorted(found, key=canonical), sorted((
            {**item, "costs": costs[item["expense_id"]],
             "source_digest": row["set"]["input_digest"]} for item in row["expenses"]),
            key=canonical))
        view = self.build(make_input(found, accepted("a1", "a2")))
        self.assertEqual(sorted(arm(view, "a")["expense_ids"]), sorted(costs))

    def test_booked_expenses_share_no_part_with_the_row(self) -> None:
        row = delivery_row()
        before = copy.deepcopy(row)
        for item in ledger.expenses_of_delivery(row):
            item["costs"][0]["value"] = "99"
            item["allocations"]["value"].clear()
        self.assertEqual(row, before)

    def test_identifier_of_a_delivery_expense_is_recognized(self) -> None:
        for item in delivery_row()["set"]["expenses"]:
            self.assertIs(ledger.is_delivery_expense(item["expense_id"]), True)
        for name in ("x-pilot", "x-" + "0" * 31, "x-" + "0" * 33, "x-" + "A" * 32,
                     "y-" + "0" * 32, "x-" + "0" * 32 + "\n", "max-" + "0" * 32):
            with self.subTest(name):
                self.assertIs(ledger.is_delivery_expense(name), False)

    def test_every_random_set_can_be_booked(self) -> None:
        source, complete = random.Random(11), set()
        for _ in range(60):
            row = delivery_row(random_envelope(source))
            complete.add(row["set"]["complete"])
            self.assertEqual(len(ledger.expenses_of_delivery(row)), len(row["expenses"]))
        self.assertIn(False, complete)
        self.assertTrue(ledger.expenses_of_delivery(delivery_row(complete_envelope(), "a1")))

    def test_row_that_is_no_finished_set_is_refused(self) -> None:
        envelope = make_envelope()
        envelope["responses"].append(dict(envelope["responses"][0], costs=[cost("9")]))
        row = delivery_row(envelope)
        flags = row["set"]["flags"]
        numbers = {flag["kind"]: number for number, flag in reversed(list(enumerate(flags)))}
        self.assertLessEqual({"coverage", "gap", "conflict"}, set(numbers))
        conflict = ("set", "flags", numbers["conflict"])
        cases: dict[str, tuple[tuple[Any, ...], Any]] = {
            "version": (("set", "schema_version"), 2), "kind": (("set", "kind"), "delivery"),
            "project": (("set", "project_id"), ""), "task": (("set", "task_id"), None),
            "digest": (("set", "input_digest"), "0"),
            "complete with flags": (("set", "complete"), True),
            "incomplete without flags": (("set", "flags"), []),
            "kind of an expense": (("set", "expenses", 0, "kind"), "invoice"),
            "field of the reference": (("set", "expenses", 0, "reference", "extra"), "1"),
            "value of the reference": (("set", "expenses", 0, "reference"), {}),
            "no attempt": (("set", "expenses", 0, "attempt_ids"), []),
            "attempt twice": (("set", "expenses", 0, "attempt_ids"), ["a", "a"]),
            "negative cost": (("set", "expenses", 0, "costs", 0, "value"), "-1"),
            "identifier": (("set", "expenses", 0, "expense_id"), "x-" + "0" * 32),
            "expense twice": (("set", "expenses"), [
                *row["set"]["expenses"], row["set"]["expenses"][0]]),
            "kind of a flag": (("set", "flags", 0, "kind"), "warning"),
            "name of a coverage flag": (("set", "flags", numbers["coverage"], "name"), "other"),
            "name of a gap": (("set", "flags", numbers["gap"], "name"), "usage"),
            "name of a conflict": ((*conflict, "name"), "lint_unknown"),
            "reason of a flag": (("set", "flags", numbers["coverage"], "details"), [{}]),
            "text of a flag": (("set", "flags", numbers["gap"], "details"), "text"),
            "claim": ((*conflict, "details"), [{"kind": "response"}]),
            "no claim": ((*conflict, "details"), []),
            "kind of a claim": ((*conflict, "details", 0, "kind"), "aggregate"),
            "reference of a claim": ((*conflict, "details", 0, "reference"), {}),
            "attempts of a claim": ((*conflict, "details", 0, "attempt_ids"), []),
            "attempt of a claim": ((*conflict, "details", 0, "attempt_ids"), ["a b"]),
            "cost of a claim": ((*conflict, "details", 0, "costs"), [{}]),
            "time": (("expenses", 0, "observed_at"), "yesterday"),
            "purpose": (("expenses", 0, "purpose"), "other"),
            "category": (("expenses", 0, "category"), "")}
        ledger.expenses_of_delivery(row)
        for name, (path, value) in cases.items():
            with self.subTest(name):
                self.assertRowRefused(replaced(row, path, value))
        plain = {"kind": "unpriced_attempt", "name": "attempt-1", "details": []}
        for flag in ({**plain, "name": "a b"}, {**plain, "details": ["attempt-1"]},
                     {**plain, "extra": 1}):
            with self.subTest(flag):
                self.assertRowRefused(replaced(row, ("set", "flags"), [flag]))
        ledger.expenses_of_delivery(replaced(row, ("set", "flags"), [plain]))

    def test_set_without_an_expense_still_needs_its_digest_and_an_assignment(self) -> None:
        row = delivery_row(make_envelope(responses=[], subtotals=[], shared_expenses=[]))
        self.assertEqual(ledger.expenses_of_delivery(row), [])
        self.assertRowRefused(replaced(row, ("set", "input_digest"), "0"))
        self.assertRowRefused(replaced(row, ("assignment_ids",), []))

    def test_conflict_of_an_attempt_with_or_without_a_parent_is_a_flag(self) -> None:
        envelope = make_envelope()
        envelope["observed_attempts"][1]["parent_attempt_id"] = "attempt-1"
        row = delivery_row(envelope)
        claims = next(flag["details"] for flag in row["set"]["flags"]
                      if (flag["kind"], flag["name"]) == ("conflict", "attempt_identity"))
        self.assertEqual({"parent_attempt_id" in claim["reference"] for claim in claims},
                         {True, False})
        self.assertEqual(len(ledger.expenses_of_delivery(row)), 3)

    def test_only_the_reference_of_an_attempt_can_name_a_parent(self) -> None:
        row = delivery_row()
        row["set"].update(flags=flags_of_every_kind(), complete=False)
        flags = row["set"]["flags"]
        kinds = set()
        for number, flag in enumerate(flags):
            for index, claim in enumerate(flag["details"] if flag["kind"] == "conflict" else ()):
                path = ("set", "flags", number, "details", index, "reference")
                named = {**claim["reference"], "parent_attempt_id": "attempt-1"}
                with self.subTest(claim["kind"]):
                    if claim["kind"] in ("expected_attempt", "observed_attempt"):
                        ledger.expenses_of_delivery(replaced(row, path, named))
                    else:
                        self.assertRowRefused(replaced(row, path, named))
                    for field in claim["reference"].keys() - {"parent_attempt_id"}:
                        self.assertRowRefused(without(row, (*path, field)))
                kinds.add(claim["kind"])
        self.assertEqual(kinds, set(delivery._CLAIM_REFERENCES))
        expense = ("set", "expenses", 0, "reference", "parent_attempt_id")
        self.assertRowRefused(replaced(row, expense, "attempt-1"))

    def test_deep_or_strange_value_raises_only_a_value_error(self) -> None:
        deep: list[Any] = []
        for _ in range(5000):
            deep = [deep]
        for value in (None, [], "row", deep, {"assignment_ids": deep}, {1: 2}):
            with self.subTest(type(value).__name__):
                self.assertRowRefused(value)
        row = delivery_row()
        for path, _ in list(paths(row)):
            for value in (deep, {"a"}, object(), 1.5, "\ud800"):
                if path:
                    with self.subTest(path, value=type(value).__name__):
                        # A copy of the deep value would end in the test and not in the ledger.
                        changed = copy.deepcopy(row)
                        container_of(changed, path)[path[-1]] = value
                        self.assertRowRefused(changed)

    def test_flags_of_every_kind_are_a_part_of_a_booked_set(self) -> None:
        flags = flags_of_every_kind()
        self.assertEqual({flag["kind"] for flag in flags}, set(ledger.FLAG_KINDS))
        conflicts = {flag["name"]: flag["details"] for flag in flags if flag["kind"] == "conflict"}
        self.assertEqual(set(conflicts), delivery._CONFLICT_KINDS)
        self.assertEqual({claim["kind"] for claims in conflicts.values() for claim in claims},
                         set(delivery._CLAIM_REFERENCES))
        row = delivery_row(disputed_envelope())
        self.assertEqual(len(ledger.expenses_of_delivery(row)), len(row["expenses"]))
        self.assertTrue(ledger.expenses_of_delivery(replaced(row, ("set", "flags"), flags)))

    def test_strange_value_in_any_part_of_a_flag_raises_only_a_value_error(self) -> None:
        row, strange, fitting = delivery_row(), strange_values(), set()
        row["set"].update(flags=flags_of_every_kind(), complete=False)
        ledger.expenses_of_delivery(row)
        for path, old in list(paths(row)):
            for value in strange if path else ():
                if value is old:
                    continue
                changed = copy.deepcopy(row)
                container_of(changed, path)[path[-1]] = value
                with self.subTest(path, value=type(value).__name__):
                    try:
                        ledger.expenses_of_delivery(changed)
                    except ValueError as error:
                        self.assertLess(len(str(error)), 200)
                    else:
                        fitting.add((path[-1], value == [], type(old).__name__))
        # Only an empty list of reasons, costs, flags or shares can stand for another value.
        self.assertLessEqual(fitting, {("details", True, "list"), ("costs", True, "list"),
                                       ("value", True, "list")})


if __name__ == "__main__":
    unittest.main()
