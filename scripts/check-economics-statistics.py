#!/usr/bin/env python3
"""Offline checks for weighted prices, absolute savings and the resampling of blocks.

The slow oracle of this suite shares no code with the module. It follows the written
formulas literally with fractions, hashes its own draw indices and keeps every draw.
All amounts are synthetic.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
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
MODULE = ROOT / "scripts/economics_statistics.py"
Json = dict[str, Any]
Cells = Mapping[str, Mapping[str, tuple[int, int, Any]]]
Price = Fraction | str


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


statistics: Any = load_module(MODULE)


def make_table(blocks: Mapping[str, Cells], *, weights: Mapping[str, str] | None = None,
               arms: Iterable[str] = ("A", "C"), required: Iterable[str] | None = None,
               minimum: Mapping[str, int] | None = None) -> Json:
    """Build a table from (assigned, accepted, cost) by block, cell and arm."""
    rows = [{"block_id": block_id, "stratum_id": "+".join(sorted(cells)),
             "rows": [{"arm_id": arm, "cell_id": cell, "assigned": assigned,
                       "accepted": accepted, "cost": str(cost)}
                      for cell, by_arm in cells.items()
                      for arm, (assigned, accepted, cost) in by_arm.items()]}
            for block_id, cells in blocks.items()]
    return {"schema_version": 1, "kind": "economics_table", "arms": list(arms),
            "required_arms": list(arms if required is None else required),
            "weights": dict(weights or {"c1": "1"}),
            "minimum_blocks": ({row["stratum_id"]: 1 for row in rows} if minimum is None
                               else dict(minimum)),
            "blocks": rows}


def paired(*pairs: tuple[Any, Any], accepted: Iterable[int] | None = None,
           **options: Any) -> Json:
    """Build blocks b1, b2, ... with one task in one cell for the arms A and C."""
    results = [1] * len(pairs) if accepted is None else list(accepted)
    return make_table({f"b{number}": {"c1": {"A": (1, result, first), "C": (1, result, second)}}
                       for number, ((first, second), result)
                       in enumerate(zip(pairs, results, strict=True), 1)}, **options)


def tripled(*rows: Mapping[str, tuple[int, int, Any]], **options: Any) -> Json:
    return make_table({f"b{number}": {"c1": row} for number, row in enumerate(rows, 1)},
                      arms=("A", "B", "C"), **options)


RECORDED = ((10, 6), (20, 18), (8, 7))


def shuffled(table: Json, source: random.Random) -> Json:
    """Return the same table with every list and mapping in another order."""
    def mix(values: Iterable[Any]) -> list[Any]:
        values = list(values)
        source.shuffle(values)
        return values

    result = {**table, "arms": mix(table["arms"]), "required_arms": mix(table["required_arms"]),
              "weights": dict(mix(table["weights"].items())),
              "minimum_blocks": dict(mix(table["minimum_blocks"].items())),
              "blocks": mix(dict(mix({**block, "rows": mix(block["rows"])}.items()))
                            for block in table["blocks"])}
    return dict(mix(result.items()))


def exact_text(value: Fraction) -> str:
    whole = value.denominator == 1
    return str(value.numerator) if whole else f"{value.numerator}/{value.denominator}"


def with_costs(table: Json, change: Callable[[Fraction], Fraction], repeat: int = 1) -> Json:
    """Change every cost and multiply every count."""
    result = copy.deepcopy(table)
    for block in result["blocks"]:
        for row in block["rows"]:
            row["cost"] = exact_text(change(Fraction(row["cost"])))
            row["assigned"] *= repeat
            row["accepted"] *= repeat
    return result


# The slow oracle.

def slow_price(table: Json, arm: str, multiplicity: Mapping[str, int],
               cells: Iterable[str] | None = None) -> Price:
    """Apply the written price formula to one arm, cell by cell."""
    numerator = denominator = Fraction(0)
    for cell in table["weights"] if cells is None else cells:
        weight = Fraction(table["weights"][cell]) if cells is None else Fraction(1)
        assigned = accepted = 0
        cost = Fraction(0)
        for block in table["blocks"]:
            for row in block["rows"]:
                if (row["arm_id"], row["cell_id"]) == (arm, cell):
                    times = multiplicity[block["block_id"]]
                    assigned += times * row["assigned"]
                    accepted += times * row["accepted"]
                    cost += times * Fraction(row["cost"])
        if assigned == 0:
            return "cell_unassigned"
        numerator += weight * cost / assigned
        denominator += weight * Fraction(accepted, assigned)
    return "no_accepted_results" if denominator == 0 else numerator / denominator


def slow_difference(first: Price, second: Price) -> Price:
    if isinstance(first, str):
        return first
    return second if isinstance(second, str) else first - second


def slow_strata(table: Json) -> list[tuple[str, list[str]]]:
    names: dict[str, list[str]] = {}
    for block in table["blocks"]:
        names.setdefault(block["stratum_id"], []).append(block["block_id"])
    return [(stratum, sorted(names[stratum])) for stratum in sorted(names)]


def slow_index(seed: int, stream: str, stratum: int, draw: int, position: int, size: int) -> int:
    text = ":".join(map(str, (seed, stream, stratum, draw, position)))
    return int(hashlib.sha256(text.encode("ascii")).hexdigest()[:16], 16) % size


def slow_indices(seed: int, stream: str, sizes: list[int], draws: int) -> list[Any]:
    return [[[slow_index(seed, stream, stratum, draw, position, size)
              for position in range(size)] for stratum, size in enumerate(sizes)]
            for draw in range(1, draws + 1)]


def multiplicity_of(strata: list[tuple[str, list[str]]], draw: Any) -> dict[str, int]:
    counts = {name: 0 for _, names in strata for name in names}
    for (_, names), positions in zip(strata, draw, strict=True):
        for position in positions:
            counts[names[position]] += 1
    return counts


def slow_draws(table: Json, control: str, candidate: str, seed: int, draws: int) -> list[Price]:
    """Return the savings of every draw, or the reason of the first undefined required arm."""
    strata = slow_strata(table)
    result: list[Price] = []
    for draw in slow_indices(seed, "interval", [len(names) for _, names in strata], draws):
        counts = multiplicity_of(strata, draw)
        prices = {arm: slow_price(table, arm, counts) for arm in table["required_arms"]}
        reasons = [price for price in prices.values() if isinstance(price, str)]
        result.append(reasons[0] if reasons
                      else slow_difference(prices[control], prices[candidate]))
    return result


def slow_rank(per_mille: int, draws: int) -> int:
    return next(rank for rank in range(1, draws + 1) if 1000 * rank >= per_mille * draws)


def random_table(source: random.Random) -> Json:
    """Return a table with several strata, unequal counts, fractions and missing rows."""
    parts = [source.randint(1, 5) for _ in range(source.randint(1, 3))]
    names = [f"cell-{number}" for number in source.sample(range(2, 13), len(parts))]
    weights = {name: exact_text(Fraction(part, sum(parts))) for name, part in zip(names, parts)}
    scarce = source.random() < 0.3
    blocks: dict[str, Cells] = {}
    for number in source.sample(range(1, 30), source.randint(2, 7)):
        cells: dict[str, dict[str, tuple[int, int, Any]]] = {}
        chosen = names if source.random() < 0.6 else source.sample(
            names, source.randint(1, len(names)))
        for cell in chosen:
            cells[cell] = {}
            for arm in ("A", "B", "C"):
                if scarce and arm != "A" and source.random() < 0.3:
                    continue
                assigned = source.randint(1, 4)
                accepted = source.randint(0 if scarce else 1, assigned)
                cost = Fraction(source.randint(0, 400), source.choice((1, 2, 3, 7, 10)))
                cells[cell][arm] = (assigned, accepted, exact_text(cost))
        blocks[f"block-{number}"] = cells
    return make_table(blocks, weights=weights, arms=("A", "B", "C"))


def scalars(value: Any) -> Iterator[Any]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from scalars(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from scalars(item)
    else:
        yield value


class StatisticsCase(unittest.TestCase):
    def setUp(self) -> None:
        if statistics is None:
            self.fail("scripts/economics_statistics.py does not exist")

    def estimate(self, table: Json, **options: Any) -> Json:
        return statistics.estimate_savings(
            table, **{"control": "A", "candidate": "C", "seed": 7, "draws": 8, **options})

    def price(self, table: Json, arm: str, **multiplicities: int) -> Json:
        return statistics.arm_price(table, arm, multiplicities or None)

    def assert_value(self, observation: Json, value: str) -> None:
        self.assertEqual(observation, {"value": value, "reason": None})

    def assert_absent(self, observation: Json, reason: str) -> None:
        self.assertEqual(observation, {"value": None, "reason": reason})

    def assert_equals_slow(self, observation: Json, expected: Price) -> None:
        if isinstance(expected, str):
            self.assert_absent(observation, expected)
        else:
            self.assertIsNone(observation["reason"])
            self.assertEqual(Fraction(observation["value"]), expected)


class AmountTests(StatisticsCase):
    def test_amounts_have_one_exact_text(self) -> None:
        for value, text in ((Fraction(-1, 4), "-0.25"), (Fraction(-7, 3), "-7/3"),
                            (Fraction(0), "0"), (0, "0"), (Fraction(1, 4), "0.25"),
                            (Fraction(10, 3), "10/3"), (Fraction(-5), "-5"), (-5, "-5"),
                            (Fraction(120), "120"), (Fraction(-1, 1000), "-0.001"),
                            (Fraction(6, 4), "1.5"), (Fraction(1, 7), "1/7")):
            with self.subTest(text):
                self.assertEqual(statistics.amount_text(value), text)

    def test_very_long_amounts_keep_every_digit(self) -> None:
        ones = (10 ** 5000 - 1) // 9

        self.assertEqual(statistics.amount_text(-ones), "-" + "1" * 5000)
        self.assertEqual(statistics.amount_text(Fraction(-ones, 10 ** 5000)), "-0." + "1" * 5000)

    def test_inexact_amounts_are_refused(self) -> None:
        for value in (0.25, "1", None, True):
            with self.subTest(repr(value)), self.assertRaises(ValueError):
                statistics.amount_text(value)


class DrawTests(StatisticsCase):
    def test_recorded_draws_of_one_stratum(self) -> None:
        self.assertEqual(statistics.draw_indices(7, "interval", {"c1": 3}, 8),
                         [[[1, 1, 1]], [[1, 0, 0]], [[1, 0, 2]], [[0, 1, 1]],
                          [[0, 2, 0]], [[1, 1, 0]], [[2, 0, 2]], [[0, 2, 0]]])

    def test_recorded_draws_of_several_strata(self) -> None:
        self.assertEqual(statistics.draw_indices(7, "interval", {"c1": 2, "c2": 3}, 2),
                         [[[0, 0], [2, 0, 2]], [[0, 0], [2, 0, 0]]])
        self.assertEqual(
            statistics.draw_indices(7, "interval", {"c1": 2, "c1+c2": 3, "c2": 5}, 3),
            [[[0, 0], [2, 0, 2], [0, 4, 1, 4, 2]], [[0, 0], [2, 0, 0], [2, 1, 4, 1, 4]],
             [[1, 1], [2, 0, 0], [4, 4, 0, 1, 4]]])

    def test_every_purpose_has_its_own_draws(self) -> None:
        for stream, expected in (("noise", [[[2, 0, 1, 2]], [[1, 1, 1, 1]], [[0, 1, 2, 1]]]),
                                 ("sample:4", [[[0, 0, 2, 0]], [[1, 2, 0, 0]], [[3, 0, 2, 3]]])):
            with self.subTest(stream):
                self.assertEqual(statistics.draw_indices(7, stream, {"c1": 4}, 3), expected)

    def test_fewer_blocks_are_drawn_from_the_whole_source(self) -> None:
        self.assertEqual(statistics.draw_indices(7, "sample:2", {"c1": 4}, 3, {"c1": 2}),
                         [[[2, 1]], [[1, 2]], [[0, 1]]])

    def test_strata_are_numbered_in_ascending_order_of_their_ids(self) -> None:
        self.assertEqual(statistics.draw_indices(7, "interval", {"c2": 3, "c1": 2}, 5),
                         statistics.draw_indices(7, "interval", {"c1": 2, "c2": 3}, 5))

    def test_more_draws_keep_the_earlier_ones(self) -> None:
        self.assertEqual(statistics.draw_indices(3, "interval", {"c1": 6}, 50)[:20],
                         statistics.draw_indices(3, "interval", {"c1": 6}, 20))

    def test_draws_equal_the_slow_hashes(self) -> None:
        for seed, sizes in ((0, [1]), (12, [7, 1, 13]), (10 ** 30, [250])):
            with self.subTest(seed=seed):
                sources = {f"s{number}": size for number, size in enumerate(sizes)}
                self.assertEqual(statistics.draw_indices(seed, "interval", sources, 9),
                                 slow_indices(seed, "interval", sizes, 9))

    def test_every_block_is_drawn_about_equally_often(self) -> None:
        drawn = Counter(index for draw in statistics.draw_indices(1, "interval", {"c1": 5}, 1000)
                        for index in draw[0])

        self.assertEqual(sorted(drawn), [0, 1, 2, 3, 4])
        # Five standard deviations of a fair count of 5000 are about 141.
        self.assertTrue(all(abs(count - 1000) <= 141 for count in drawn.values()), msg=drawn)

    def test_draws_without_a_stratum_are_empty(self) -> None:
        self.assertEqual(statistics.draw_indices(7, "interval", {}, 2), [[], []])

    def test_invalid_requests_are_refused(self) -> None:
        good = {"seed": 7, "stream": "interval", "sources": {"c1": 3}, "draws": 8, "taken": None}
        statistics.draw_indices(*good.values())
        for name, value in (("seed", -1), ("seed", "7"), ("seed", True), ("seed", 7.0),
                            ("stream", "other"), ("stream", ""), ("stream", "sample:"),
                            ("stream", "nested:é"), ("stream", None), ("stream", "interval\n"),
                            ("sources", {"c1": 0}), ("sources", {"c1": True}),
                            ("draws", 0), ("draws", 8.0), ("draws", True),
                            ("taken", {"c2": 3}), ("taken", {"c1": 0}), ("taken", {})):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                statistics.draw_indices(*{**good, name: value}.values())

    def test_strata_must_be_a_mapping_with_nonempty_text_ids(self) -> None:
        for sources, taken in ((["c1"], None), (None, None), ({1: 2, "c1": 2}, None),
                               ({1: 3}, None), ({"": 2}, None),
                               ({"c1": 2}, ["c1"]), ({"c1": 2}, 5), ({}, [])):
            with self.subTest(sources=sources, taken=taken), self.assertRaises(ValueError):
                statistics.draw_indices(7, "interval", sources, 1, taken)

    def test_invalid_sources_are_refused_beside_a_valid_number_of_drawn_blocks(self) -> None:
        for sources in ({"c1": 0}, {"c1": -3}, {"c1": 2.0}, {"c1": None}, ["c1"]):
            with self.subTest(sources=sources), self.assertRaises(ValueError):
                statistics.draw_indices(7, "sample:2", sources, 1, {"c1": 2})


class PriceTests(StatisticsCase):
    def test_price_is_a_ratio_of_sums_and_no_average_of_ratios(self) -> None:
        table = make_table({"b1": {"c1": {"A": (4, 1, 10), "C": (4, 4, 10)}},
                            "b2": {"c1": {"A": (4, 4, 20), "C": (4, 1, 20)}}})

        # Average prices of the blocks would be 7.5 and 11.25.
        self.assert_value(self.price(table, "A"), "6")
        self.assert_value(self.price(table, "C"), "6")

    def test_unequal_acceptance_in_equal_shares_gives_one_price(self) -> None:
        table = make_table({"b1": {"simple": {"A": (2, 2, 8), "C": (2, 2, 8)},
                                   "hard": {"A": (2, 1, 16), "C": (2, 1, 16)}}},
                           weights={"simple": "0.5", "hard": "0.5"})

        # The average of the two cell prices 4 and 16 would be 10.
        self.assert_value(self.price(table, "A"), "8")

    def test_unequal_assigned_counts_keep_the_frozen_weights(self) -> None:
        table = make_table({"b1": {"c1": {"A": (2, 2, 8), "C": (1, 1, 4)},
                                   "c2": {"A": (1, 1, 8), "C": (3, 3, 24)}}},
                           weights={"c1": "1/2", "c2": "0.5"})

        # Pooled counts would give 16/3 and 7.
        self.assert_value(self.price(table, "A"), "6")
        self.assert_value(self.price(table, "C"), "6")

    def test_fraction_weights_are_exact(self) -> None:
        table = make_table({"b1": {"c1": {"A": (1, 1, 3), "C": (1, 1, 3)},
                                   "c2": {"A": (1, 1, 10), "C": (1, 1, 10)}}},
                           weights={"c1": "1/3", "c2": "2/3"})

        self.assert_value(self.price(table, "A"), "23/3")

    def test_one_multiplicity_applies_to_every_cell_and_arm_of_a_block(self) -> None:
        costs = {"b1": {"c1": {"A": 10, "B": 12, "C": 6}, "c2": {"A": 30, "B": 32, "C": 24}},
                 "b2": {"c1": {"A": 100, "B": 200, "C": 300},
                        "c2": {"A": 400, "B": 500, "C": 600}}}
        table = make_table({block: {cell: {arm: (1, 1, cost) for arm, cost in row.items()}
                                    for cell, row in cells.items()}
                            for block, cells in costs.items()},
                           weights={"c1": "0.5", "c2": "0.5"}, arms=("A", "B", "C"))
        expected = {(2, 0): ("20", "22", "15"),
                    (2, 1): ("290/3", "394/3", "160"),
                    (1, 1): ("135", "186", "232.5"),
                    (0, 3): ("250", "350", "450")}
        for (first, second), prices in expected.items():
            for arm, price in zip("ABC", prices):
                with self.subTest(first=first, second=second, arm=arm):
                    self.assert_value(self.price(table, arm, b1=first, b2=second), price)

    def test_arm_without_an_assignment_in_a_cell_is_undefined(self) -> None:
        both = {"c1": {"A": (1, 1, 5), "C": (1, 1, 4)}, "c2": {"A": (1, 1, 5), "C": (1, 1, 4)}}
        partly = {"c1": both["c1"], "c2": {"A": (1, 1, 5)}}
        table = make_table({"b1": both, "b2": partly}, weights={"c1": "0.5", "c2": "0.5"})

        self.assert_value(self.price(table, "C"), "4")
        self.assert_absent(self.price(table, "C", b1=0, b2=2), "cell_unassigned")
        self.assert_value(self.price(table, "A", b1=0, b2=2), "5")

    def test_row_with_zero_assignments_equals_an_absent_row(self) -> None:
        present = make_table({"b1": {"c1": {"A": (1, 1, 5), "C": (0, 0, 0)}}})
        absent = make_table({"b1": {"c1": {"A": (1, 1, 5)}}})

        self.assert_absent(self.price(present, "C"), "cell_unassigned")
        self.assert_absent(self.price(absent, "C"), "cell_unassigned")

    def test_cell_without_acceptance_contributes_its_cost(self) -> None:
        table = make_table({"b1": {"c1": {"A": (1, 1, 4), "C": (1, 0, 4)},
                                   "c2": {"A": (1, 0, 8), "C": (1, 0, 8)}}},
                           weights={"c1": "0.5", "c2": "0.5"})

        self.assert_value(self.price(table, "A"), "12")
        self.assert_absent(self.price(table, "C"), "no_accepted_results")

    def test_zero_cost_is_a_price(self) -> None:
        self.assert_value(self.price(paired((0, 1)), "A"), "0")

    def test_table_without_blocks_has_no_price(self) -> None:
        self.assert_absent(self.price(paired(), "A"), "cell_unassigned")

    def test_block_drawn_never_leaves_no_price(self) -> None:
        self.assert_absent(self.price(paired((4, 3)), "A", b1=0), "cell_unassigned")

    def test_invalid_multiplicities_and_arms_are_refused(self) -> None:
        table = paired((4, 3), (5, 4))
        for counts in ({"b1": 1}, {"b1": 1, "b2": 1, "b3": 0}, {"b1": 1, "b2": -1},
                       {"b1": 1, "b2": 1.0}, {"b1": 1, "b2": True}, {}):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                statistics.arm_price(table, "A", counts)
        for arm in ("B", "", None):
            with self.subTest(arm=arm), self.assertRaises(ValueError):
                statistics.arm_price(table, arm)


class SavingsTests(StatisticsCase):
    def test_recorded_example_has_its_estimate_and_interval(self) -> None:
        result = self.estimate(paired(*RECORDED))

        self.assert_value(result["prices"]["A"], "38/3")
        self.assert_value(result["prices"]["C"], "31/3")
        self.assert_value(result["savings"], "7/3")
        self.assertEqual(result["interval"], {"reason": None, "value": {
            "lower": "2", "upper": "10/3", "level": "0.95", "draws": 8,
            "lower_rank": 1, "upper_rank": 8}})
        self.assertEqual((result["undefined_draws"], result["independent_blocks"],
                          result["undersized_strata"]), (0, 3, []))

    def test_block_drawn_twice_counts_twice_in_both_sums(self) -> None:
        table = paired(*RECORDED)

        self.assert_value(self.price(table, "A", b1=2, b2=1, b3=0), "40/3")
        self.assert_value(self.price(table, "C", b1=2, b2=1, b3=0), "10")

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        result = self.estimate(paired(*RECORDED))

        self.assertEqual((result["schema_version"], result["kind"]), (1, "savings_estimate"))
        self.assertEqual(set(result) - {"schema_version", "kind"},
                         {"prices", "savings", "interval", "undefined_draws",
                          "independent_blocks", "undersized_strata", "diagnostics", "cells",
                          "leave_one_out", "archive"})

    def test_both_models_of_a_contrast_stay_in_one_block(self) -> None:
        table = make_table({f"b{number}": {"c1": {"model-x": (1, 1, cost),
                                                  "model-y": (1, 1, cost - 1)}}
                            for number, cost in enumerate((1000, 10, 100), 1)},
                           arms=("model-x", "model-y"))

        result = self.estimate(table, control="model-x", candidate="model-y", draws=40)

        # Separate draws of the two models would mix costs of different size.
        self.assertEqual((result["interval"]["value"]["lower"],
                          result["interval"]["value"]["upper"]), ("1", "1"))

    def test_costly_block_stays_in_the_primary_result(self) -> None:
        result = self.estimate(paired((8, 7), (12, 9), (4, 6), accepted=(1, 1, 0)))

        self.assert_value(result["savings"], "1")
        self.assertEqual(result["leave_one_out"],
                         {"block_id": "b2", "savings": {"value": "-1", "reason": None}})

    def test_equal_costs_leave_out_the_first_block_id(self) -> None:
        cells = {"c1": {"A": (1, 1, 5), "C": (1, 1, 4)}}
        table = make_table({"b9": cells, "b2": cells, "b10": cells})

        self.assertEqual(self.estimate(table)["leave_one_out"]["block_id"], "b10")

    def test_largest_block_is_found_by_the_combined_cost_of_the_required_arms(self) -> None:
        table = tripled({"A": (1, 1, 9), "B": (1, 1, 1), "C": (1, 1, 2)},
                        {"A": (1, 1, 6), "B": (1, 1, 2), "C": (1, 1, 6)},
                        {"A": (1, 1, 1), "B": (1, 1, 50), "C": (1, 1, 1)}, required=("A", "C"))

        self.assertEqual(self.estimate(table)["leave_one_out"]["block_id"], "b2")
        table["required_arms"] = ["A", "B", "C"]
        self.assertEqual(self.estimate(table)["leave_one_out"]["block_id"], "b3")

    def test_single_block_leaves_no_estimate_without_it(self) -> None:
        result = self.estimate(paired((5, 3)))

        self.assert_value(result["savings"], "2")
        self.assertEqual(result["leave_one_out"], {
            "block_id": "b1", "savings": {"value": None, "reason": "cell_unassigned"}})

    def test_shadow_is_a_diagnostic_and_never_the_primary_result(self) -> None:
        table = tripled({"A": (1, 1, 100), "B": (1, 1, 104), "C": (1, 1, 101)})

        result = self.estimate(table, shadow="B")

        self.assert_value(result["savings"], "-1")
        self.assertEqual(result["diagnostics"], {
            "shadow_overhead": {"value": "4", "reason": None},
            "difference_to_shadow": {"value": "3", "reason": None}})

    def test_missing_shadow_arm_gives_no_diagnostic_value(self) -> None:
        for observation in self.estimate(paired((5, 3)))["diagnostics"].values():
            self.assert_absent(observation, "shadow_missing")

    def test_savings_of_every_cell_are_reported_beside_the_weighted_result(self) -> None:
        cells = {"simple": {"A": (1, 1, 10), "C": (1, 1, 9)},
                 "hard": {"A": (1, 1, 20), "C": (1, 1, 25)}}
        for weights, savings in (({"simple": "9/10", "hard": "1/10"}, "0.4"),
                                 ({"simple": "0.9", "hard": "0.1"}, "0.4"),
                                 ({"simple": "0.5", "hard": "0.5"}, "-2")):
            with self.subTest(weights=weights):
                result = self.estimate(make_table({"b1": cells}, weights=weights))

                self.assert_value(result["savings"], savings)
                self.assertEqual(result["cells"], {
                    "simple": {"prices": {"A": {"value": "10", "reason": None},
                                          "C": {"value": "9", "reason": None}},
                               "savings": {"value": "1", "reason": None}},
                    "hard": {"prices": {"A": {"value": "20", "reason": None},
                                        "C": {"value": "25", "reason": None}},
                             "savings": {"value": "-5", "reason": None}}})

    def test_cell_without_acceptance_stays_with_a_reason(self) -> None:
        table = make_table({"b1": {"c1": {"A": (1, 1, 4), "C": (1, 1, 3)},
                                   "c2": {"A": (1, 1, 4), "C": (1, 0, 3)}}},
                           weights={"c1": "0.5", "c2": "0.5"})

        result = self.estimate(table)

        self.assert_value(result["savings"], "-2")
        self.assert_absent(result["cells"]["c2"]["savings"], "no_accepted_results")

    def test_undefined_price_leaves_no_savings(self) -> None:
        table = tripled({"A": (1, 0, 4), "B": (1, 1, 4), "C": (1, 1, 3)})

        result = self.estimate(table, shadow="B")

        self.assert_absent(result["savings"], "no_accepted_results")
        self.assert_absent(result["diagnostics"]["shadow_overhead"], "no_accepted_results")
        self.assert_value(result["diagnostics"]["difference_to_shadow"], "1")

    def test_candidate_without_an_assignment_keeps_its_own_reason(self) -> None:
        result = self.estimate(make_table({"b1": {"c1": {"A": (1, 1, 4)}}}))

        self.assert_absent(result["savings"], "cell_unassigned")
        self.assert_absent(result["cells"]["c1"]["savings"], "cell_unassigned")

    def test_first_price_gives_the_reason_when_both_are_undefined(self) -> None:
        table = make_table({"b1": {"c1": {"A": (1, 0, 4)}}})

        for control, candidate, reason in (("A", "C", "no_accepted_results"),
                                           ("C", "A", "cell_unassigned")):
            with self.subTest(control=control):
                result = self.estimate(table, control=control, candidate=candidate)

                self.assert_absent(result["savings"], reason)
                self.assert_absent(result["cells"]["c1"]["savings"], reason)

    def test_roles_must_name_different_arms_of_the_table(self) -> None:
        table = tripled({"A": (1, 1, 5), "B": (1, 1, 5), "C": (1, 1, 5)}, required=("A", "C"))
        self.estimate(table, shadow="B")
        for roles in ({"control": "X"}, {"candidate": "X"}, {"candidate": "B"},
                      {"control": "B"}, {"candidate": "A"}, {"shadow": "X"}, {"shadow": "A"},
                      {"shadow": "C"}, {"shadow": ""}):
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                self.estimate(table, **roles)


class IntervalTests(StatisticsCase):
    def test_draw_without_acceptance_in_any_required_arm_withholds_the_interval(self) -> None:
        full = {arm: (1, 1, 5) for arm in "ABC"}
        # Seed 7 draws only the second of two blocks in some of the first forty draws.
        indices = slow_indices(7, "interval", [2], 40)
        expected = sum(draw == [[1, 1]] for draw in indices)
        self.assertGreater(expected, 0)
        for arm in "ABC":
            with self.subTest(arm=arm):
                table = tripled(full, {**full, arm: (1, 0, 5)})

                result = self.estimate(table, shadow="B", draws=40)

                self.assertTrue(all(price["reason"] is None
                                    for price in result["prices"].values()))
                self.assertIsNone(result["savings"]["reason"])
                self.assert_absent(result["interval"], "undefined_draw")
                self.assertEqual(result["undefined_draws"], expected)
                self.assertEqual(result["archive"]["indices"], indices)

    def test_draw_without_an_assignment_in_a_cell_withholds_the_interval(self) -> None:
        full = {"c1": {"A": (1, 1, 5), "C": (1, 1, 4)}, "c2": {"A": (1, 1, 5), "C": (1, 1, 4)}}
        table = make_table({"b1": full, "b2": {**full, "c2": {"A": (1, 1, 5)}}},
                           weights={"c1": "0.5", "c2": "0.5"})

        result = self.estimate(table, draws=40)

        self.assert_value(result["savings"], "1")
        self.assert_absent(result["interval"], "undefined_draw")
        self.assertEqual(result["undefined_draws"], sum(
            draw == [[1, 1]] for draw in slow_indices(7, "interval", [2], 40)))

    def test_required_shadow_without_any_row_makes_every_draw_undefined(self) -> None:
        table = tripled({"A": (1, 1, 5), "C": (1, 1, 4)}, {"A": (1, 1, 5), "C": (1, 1, 4)})

        result = self.estimate(table, shadow="B")

        self.assert_value(result["savings"], "1")
        self.assert_absent(result["prices"]["B"], "cell_unassigned")
        self.assert_absent(result["diagnostics"]["shadow_overhead"], "cell_unassigned")
        self.assert_absent(result["interval"], "undefined_draw")
        self.assertEqual(result["undefined_draws"], 8)

    def test_arm_that_is_not_required_never_withholds_the_interval(self) -> None:
        table = tripled({"A": (1, 1, 5), "B": (1, 0, 5), "C": (1, 1, 4)}, required=("A", "C"))

        result = self.estimate(table, shadow="B")

        self.assertIsNone(result["interval"]["reason"])
        self.assertEqual(result["undefined_draws"], 0)
        self.assert_absent(result["prices"]["B"], "no_accepted_results")

    def test_stratum_below_its_minimum_withholds_the_interval(self) -> None:
        for minimum, withheld in ((3, False), (4, True)):
            with self.subTest(minimum=minimum):
                result = self.estimate(paired(*RECORDED, minimum={"c1": minimum}))

                self.assert_value(result["savings"], "7/3")
                self.assertEqual(result["interval"]["reason"],
                                 "stratum_undersized" if withheld else None)
                self.assertEqual(result["interval"]["value"] is None, withheld)
                self.assertEqual(result["undersized_strata"], [
                    {"stratum_id": "c1", "blocks": 3, "minimum": 4}] if withheld else [])

    def test_planned_stratum_without_any_block_is_undersized(self) -> None:
        table = make_table({"b1": {"c1": {"A": (1, 1, 5), "C": (1, 1, 4)},
                                   "c2": {"A": (1, 1, 5), "C": (1, 1, 4)}}},
                           weights={"c1": "0.5", "c2": "0.5"},
                           minimum={"c2": 2, "c1+c2": 1, "c1": 1})

        result = self.estimate(table)

        self.assert_absent(result["interval"], "stratum_undersized")
        self.assertEqual(result["undersized_strata"],
                         [{"stratum_id": "c1", "blocks": 0, "minimum": 1},
                          {"stratum_id": "c2", "blocks": 0, "minimum": 2}])

    def test_missing_minimum_withholds_the_interval(self) -> None:
        result = self.estimate(paired(*RECORDED, minimum={}))

        self.assert_absent(result["interval"], "minimum_missing")
        self.assertEqual(result["undefined_draws"], 0)

    def test_first_recorded_reason_wins(self) -> None:
        cells = {"c1": {"A": (1, 1, 5), "C": (1, 1, 4)}}
        other = {"c1": cells["c1"], "c2": {"A": (1, 1, 5), "C": (1, 1, 4)}}
        failed = {**other, "c1": {"A": (1, 0, 5), "C": (1, 0, 4)},
                  "c2": {"A": (1, 0, 5), "C": (1, 0, 4)}}
        weights = {"c1": "0.5", "c2": "0.5"}
        for blocks, minimum, reason in (
                ({"b1": other, "b2": failed}, {"c1": 1}, "undefined_draw"),
                ({"b1": other, "b2": other}, {"c1": 1}, "stratum_undersized"),
                ({"b1": other, "b2": other}, {}, "minimum_missing")):
            with self.subTest(reason):
                result = self.estimate(make_table(blocks, weights=weights, minimum=minimum),
                                       draws=40)

                self.assert_absent(result["interval"], reason)

    def test_team_block_with_twenty_sessions_is_one_independent_block(self) -> None:
        table = make_table({"team-1": {"c1": {"A": (20, 20, 200), "C": (20, 20, 180)}}},
                           minimum={"c1": 2})

        result = self.estimate(table)

        self.assert_value(result["savings"], "1")
        self.assertEqual(result["independent_blocks"], 1)
        self.assert_absent(result["interval"], "stratum_undersized")
        self.assertEqual(result["undersized_strata"],
                         [{"stratum_id": "c1", "blocks": 1, "minimum": 2}])
        self.assertEqual(result["archive"]["indices"], [[[0]]] * 8)

    def test_sessions_of_a_team_block_move_as_a_whole(self) -> None:
        table = make_table({"team-1": {"c1": {"A": (20, 20, 200), "C": (20, 20, 180)}},
                            "team-2": {"c1": {"A": (20, 20, 400), "C": (20, 20, 300)}}},
                           minimum={"c1": 2})

        result = self.estimate(table, draws=40)

        # Whole blocks can only give savings of 1, 3 or 5.
        self.assert_value(result["savings"], "3")
        self.assertEqual((result["interval"]["value"]["lower"],
                          result["interval"]["value"]["upper"]), ("1", "5"))

    def test_bounds_have_the_nearest_ranks(self) -> None:
        table = paired(*((1000 + 7 ** number, 1000) for number in range(9)))
        for draws, ranks in ((1, (1, 1)), (8, (1, 8)), (39, (1, 39)), (40, (1, 39)),
                             (41, (2, 40)), (80, (2, 78)), (81, (3, 79)), (200, (5, 195))):
            with self.subTest(draws=draws):
                value = self.estimate(table, draws=draws)["interval"]["value"]
                ordered = sorted(slow_draws(table, "A", "C", 7, draws))

                self.assertEqual((value["lower_rank"], value["upper_rank"]), ranks)
                self.assertEqual((Fraction(value["lower"]), Fraction(value["upper"])),
                                 (ordered[ranks[0] - 1], ordered[ranks[1] - 1]))

    def test_single_draw_gives_both_bounds(self) -> None:
        value = self.estimate(paired(*RECORDED), draws=1)["interval"]["value"]

        self.assertEqual((value["lower"], value["upper"]), ("2", "2"))

    def test_equal_blocks_give_an_interval_without_width(self) -> None:
        value = self.estimate(paired((5, 7), (5, 7), (5, 7)))["interval"]["value"]

        self.assertEqual((value["lower"], value["upper"]), ("-2", "-2"))

    def test_difference_far_below_float_precision_stays_visible(self) -> None:
        tiny = "0." + "0" * 59 + "1"
        table = paired((f"1{tiny[1:]}", 0), ("1", 0))

        result = self.estimate(table, draws=40)

        self.assert_value(result["savings"], "1." + "0" * 60 + "5")
        self.assertEqual((result["interval"]["value"]["lower"],
                          result["interval"]["value"]["upper"]), ("1", f"1{tiny[1:]}"))

    def test_very_long_costs_are_exact(self) -> None:
        long = "7" * 512

        result = self.estimate(paired((long, 1)))

        self.assert_value(result["savings"], "7" * 511 + "6")

    def test_table_without_blocks_has_no_result(self) -> None:
        result = self.estimate(paired(minimum={"c1": 1}))

        self.assert_absent(result["savings"], "cell_unassigned")
        self.assert_absent(result["interval"], "undefined_draw")
        self.assertEqual((result["undefined_draws"], result["independent_blocks"]), (8, 0))
        self.assertEqual(result["leave_one_out"], {
            "block_id": None, "savings": {"value": None, "reason": "cell_unassigned"}})

    def test_draws_of_ordinary_pairs_give_the_recorded_noise(self) -> None:
        table = paired((10, 9), (12, 14), (8, 8), (11, 10))
        gaps = []
        for draw in statistics.draw_indices(7, "noise", {"c1": 4}, 40):
            counts = multiplicity_of([("c1", ["b1", "b2", "b3", "b4"])], draw)
            first, second = (Fraction(statistics.arm_price(table, arm, counts)["value"])
                             for arm in "AC")
            gaps.append(abs(first - second))

        self.assertEqual(sorted(gaps)[37], Fraction(5, 4))


class ArchiveTests(StatisticsCase):
    def test_archive_lists_every_id_and_index_with_a_digest(self) -> None:
        table = make_table({"b9": {"c2": {"A": (1, 1, 5), "C": (1, 1, 4)}},
                            "b3": {"c1": {"A": (1, 1, 5), "C": (1, 1, 4)}},
                            "b10": {"c2": {"A": (1, 1, 6), "C": (1, 1, 4)}},
                            "b1": {"c1": {"A": (1, 1, 8), "C": (1, 1, 4)}},
                            "b2": {"c2": {"A": (1, 1, 7), "C": (1, 1, 4)}}},
                           weights={"c1": "0.5", "c2": "0.5"})

        archive = self.estimate(table, draws=2)["archive"]

        digest = archive.pop("digest")
        self.assertEqual(archive, {
            "algorithm": "sha256-first-8-bytes-big-endian-modulo", "seed": 7,
            "stream": "interval", "draws": 2,
            "strata": [{"stratum_id": "c1", "block_ids": ["b1", "b3"]},
                       {"stratum_id": "c2", "block_ids": ["b10", "b2", "b9"]}],
            "indices": [[[0, 0], [2, 0, 2]], [[0, 0], [2, 0, 0]]]})
        self.assertEqual(digest, hashlib.sha256(json.dumps(
            archive, sort_keys=True, separators=(",", ":")).encode()).hexdigest())

    def test_replay_from_the_archive_gives_the_recorded_savings(self) -> None:
        table = paired(*RECORDED)
        archive = self.estimate(table)["archive"]
        strata = [(row["stratum_id"], row["block_ids"]) for row in archive["strata"]]
        savings = []
        for draw in archive["indices"]:
            counts = multiplicity_of(strata, draw)
            first, second = (Fraction(self.price(table, arm, **counts)["value"]) for arm in "AC")
            savings.append(str(first - second))

        self.assertEqual(savings, ["2", "10/3", "7/3", "8/3", "3", "8/3", "2", "3"])

    def test_compact_table_has_ordered_integer_rows_of_the_required_arms(self) -> None:
        table = make_table(
            {"b2": {"c2": {"A": (1, 1, "1.5"), "B": (1, 1, 9), "C": (2, 1, "1/3")},
                    "c1": {"A": (3, 2, 4), "C": (1, 0, 0)}},
             "b1": {"c1": {"A": (1, 1, 2), "B": (1, 1, 9), "C": (1, 1, 1)}},
             "b10": {"c1": {"C": (1, 1, 5)}}},
            weights={"c2": "1/3", "c1": "2/3"}, arms=("C", "B", "A"), required=("C", "A"))

        # A row holds assigned, accepted and scaled cost for A in c1 and c2, then for C.
        self.assertEqual(statistics.compact(table), {
            "arms": ["A", "C"], "cells": ["c1", "c2"], "weights": [2, 1], "weight_scale": 3,
            "cost_scale": 6, "strata": [
                {"stratum_id": "c1", "block_ids": ["b1", "b10"],
                 "rows": [[1, 1, 12, 0, 0, 0, 1, 1, 6, 0, 0, 0],
                          [0, 0, 0, 0, 0, 0, 1, 1, 30, 0, 0, 0]]},
                {"stratum_id": "c1+c2", "block_ids": ["b2"],
                 "rows": [[3, 2, 24, 1, 1, 9, 1, 0, 0, 2, 1, 2]]}]})

    def test_prices_of_one_draw_come_from_the_compact_rows(self) -> None:
        compacted = statistics.compact(paired(*RECORDED))

        prices = [Fraction(*pair) for pair in statistics.draw_prices(compacted, [[0, 0, 1]])]

        self.assertEqual(prices, [Fraction(40, 3), Fraction(10)])

    def test_undefined_draw_has_no_prices(self) -> None:
        compacted = statistics.compact(paired((5, 4), (5, 4), accepted=(1, 0)))

        self.assertIsNone(statistics.draw_prices(compacted, [[1, 1]]))
        self.assertIsNotNone(statistics.draw_prices(compacted, [[0, 1]]))

    def test_draw_with_another_number_of_strata_is_refused(self) -> None:
        compacted = statistics.compact(paired((5, 4)))
        for draw in ([], [[0], [0]]):
            with self.subTest(draw=draw), self.assertRaises(ValueError):
                statistics.draw_prices(compacted, draw)


class OracleTests(StatisticsCase):
    DRAWS = 25

    def tables(self) -> Iterator[tuple[int, Json]]:
        for number in range(60):
            yield number, random_table(random.Random(number))

    def test_random_tables_contain_defined_and_undefined_draws(self) -> None:
        kinds: Counter[str] = Counter()
        for number, table in self.tables():
            with self.subTest(table=number):
                undefined = self.estimate(table, seed=number, draws=self.DRAWS)["undefined_draws"]
                kinds[{0: "none", self.DRAWS: "all"}.get(undefined, "some")] += 1

        self.assertTrue(kinds["none"] >= 10 and kinds["some"] >= 5 and kinds["all"], msg=kinds)

    def test_estimate_equals_the_slow_calculation(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                result = self.estimate(table, seed=number, draws=self.DRAWS, shadow="B")

                ones = {block["block_id"]: 1 for block in table["blocks"]}
                prices = {arm: slow_price(table, arm, ones) for arm in "ABC"}
                self.assertEqual(set(result["prices"]), set("ABC"))
                for arm, price in prices.items():
                    self.assert_equals_slow(result["prices"][arm], price)
                self.assert_equals_slow(result["savings"],
                                        slow_difference(prices["A"], prices["C"]))
                self.assert_equals_slow(result["diagnostics"]["shadow_overhead"],
                                        slow_difference(prices["B"], prices["A"]))
                self.assert_equals_slow(result["diagnostics"]["difference_to_shadow"],
                                        slow_difference(prices["B"], prices["C"]))
                self.assertEqual(set(result["cells"]), set(table["weights"]))
                for cell, row in result["cells"].items():
                    parts = {arm: slow_price(table, arm, ones, [cell]) for arm in "ABC"}
                    for arm, price in parts.items():
                        self.assert_equals_slow(row["prices"][arm], price)
                    self.assert_equals_slow(row["savings"], slow_difference(parts["A"], parts["C"]))

    def test_interval_equals_the_slow_calculation(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                result = self.estimate(table, seed=number, draws=self.DRAWS)

                savings = slow_draws(table, "A", "C", number, self.DRAWS)
                defined = sorted(value for value in savings if not isinstance(value, str))
                self.assertEqual(result["undefined_draws"], self.DRAWS - len(defined))
                if len(defined) < self.DRAWS:
                    self.assert_absent(result["interval"], "undefined_draw")
                    continue
                value = result["interval"]["value"]
                for name, share in (("lower", 25), ("upper", 975)):
                    rank = slow_rank(share, self.DRAWS)
                    self.assertEqual(value[f"{name}_rank"], rank)
                    self.assertEqual(Fraction(value[name]), defined[rank - 1])

    def test_omitted_block_equals_the_slow_calculation(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                result = self.estimate(table, seed=number, draws=1)["leave_one_out"]

                costs = {block["block_id"]: sum(Fraction(row["cost"]) for row in block["rows"])
                         for block in table["blocks"]}
                largest = min(name for name, cost in costs.items() if cost == max(costs.values()))
                counts = {name: int(name != largest) for name in costs}
                self.assertEqual(result["block_id"], largest)
                self.assert_equals_slow(result["savings"], slow_difference(
                    slow_price(table, "A", counts), slow_price(table, "C", counts)))

    def test_prices_at_any_multiplicity_equal_the_slow_calculation(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                source = random.Random(1000 + number)
                for _ in range(4):
                    counts = {block["block_id"]: source.randint(0, 3) for block in table["blocks"]}
                    for arm in "ABC":
                        self.assert_equals_slow(statistics.arm_price(table, arm, counts),
                                                slow_price(table, arm, counts))

    def test_compact_draws_equal_the_slow_calculation(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                compacted = statistics.compact(table)
                strata = slow_strata(table)
                sizes = [len(names) for _, names in strata]
                for draw in slow_indices(number, "interval", sizes, 8):
                    counts = multiplicity_of(strata, draw)
                    expected = [slow_price(table, arm, counts) for arm in "ABC"]
                    prices = statistics.draw_prices(compacted, draw)
                    if any(isinstance(price, str) for price in expected):
                        self.assertIsNone(prices)
                    else:
                        self.assertEqual([Fraction(*pair) for pair in prices], expected)

    def test_any_order_of_the_input_gives_equal_bytes(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                mixed = shuffled(table, random.Random(2000 + number))
                for call in (statistics.compact,
                             lambda value: self.estimate(value, seed=number, draws=9, shadow="B"),
                             lambda value: statistics.arm_price(value, "B")):
                    self.assertEqual(json.dumps(call(table), sort_keys=True),
                                     json.dumps(call(mixed), sort_keys=True))

    def test_unit_of_the_costs_scales_every_amount(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                for scale in (Fraction(1, 7), Fraction(1000)):
                    first = self.estimate(table, seed=number, draws=9)
                    second = self.estimate(with_costs(table, lambda cost: cost * scale),
                                           seed=number, draws=9)
                    self.assertEqual(second["archive"], first["archive"])
                    pairs = [(first["savings"], second["savings"])]
                    if first["interval"]["value"] is not None:
                        pairs += [({"value": first["interval"]["value"][name], "reason": None},
                                   {"value": second["interval"]["value"][name], "reason": None})
                                  for name in ("lower", "upper")]
                    for before, after in pairs:
                        self.assertEqual(after["reason"], before["reason"])
                        if before["value"] is not None:
                            self.assertEqual(Fraction(after["value"]),
                                             Fraction(before["value"]) * scale)

    def test_equal_growth_of_counts_and_costs_changes_no_amount(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                grown = with_costs(table, lambda cost: cost * 3, repeat=3)

                first, second = (self.estimate(value, seed=number, draws=9)
                                 for value in (table, grown))
                self.assertEqual(second, first)

    def test_results_are_plain_records_without_floats(self) -> None:
        for number, table in self.tables():
            with self.subTest(table=number):
                kept = copy.deepcopy(table)
                for result in (self.estimate(table, seed=number, draws=9, shadow="B"),
                               statistics.compact(table)):
                    self.assertEqual(json.loads(json.dumps(result)), result)
                    self.assertFalse([item for item in scalars(result) if isinstance(item, float)])
                self.assertEqual(table, kept)


class TableTests(StatisticsCase):
    def table(self) -> Json:
        return make_table({"b1": {"c1": {"A": (2, 1, "2.5"), "C": (2, 2, "7/3")},
                                  "c2": {"A": (1, 1, 0), "C": (1, 1, 4)}},
                           "b2": {"c2": {"A": (1, 1, 5), "C": (1, 1, 4)}}},
                          weights={"c1": "9/10", "c2": "0.1"})

    def refused(self, name: str, change: Callable[[Json], Any]) -> None:
        table = self.table()
        change(table)
        with self.subTest(name), self.assertRaises(ValueError):
            statistics.validate_table(table)

    def test_valid_table_is_returned_unchanged(self) -> None:
        table = self.table()

        self.assertIs(statistics.validate_table(table), table)
        self.assertEqual(table, self.table())

    def test_unknown_or_missing_fields_are_refused(self) -> None:
        self.refused("extra", lambda table: table.update(basis="bill"))
        self.refused("extra block", lambda table: table["blocks"][0].update(unit="task"))
        self.refused("extra row", lambda table: table["blocks"][0]["rows"][0].update(note=""))
        for name in self.table():
            self.refused(name, lambda table, name=name: table.pop(name))
        for name in ("block_id", "stratum_id", "rows"):
            self.refused(name, lambda table, name=name: table["blocks"][0].pop(name))
        for name in ("arm_id", "cell_id", "assigned", "accepted", "cost"):
            self.refused(name, lambda table, name=name: table["blocks"][0]["rows"][0].pop(name))
        for value in (None, [], "table"):
            with self.subTest(repr(value)), self.assertRaises(ValueError):
                statistics.validate_table(value)

    def test_invalid_header_is_refused(self) -> None:
        for name, values in (("schema_version", (2, "1", True, 1.0)), ("kind", ("table", None)),
                             ("arms", ([], ["A"], ["A", "C", "C"], ["A", "C", ""],
                                       ["A", "C", 3], "AC", ["A", "C", []])),
                             ("required_arms", ([], ["A", "X"], ["A", "A", "C"], "AC", None)),
                             ("minimum_blocks", (None, [], {"c2": 0}, {"c2": True},
                                                 {"c2": "2"}, {"c2": None}, {"c2": 1.0}, {"": 1})),
                             ("blocks", (None, {}, [None]))):
            for value in values:
                self.refused(f"{name}={value!r}", lambda table: table.update({name: value}))

    def test_weights_are_positive_canonical_and_sum_to_one(self) -> None:
        for first, second in (("0.9", "0.2"), ("0.9", "0.09"), ("1", "0"), ("1.1", "-0.1"),
                              ("18/20", "0.1"), ("0.90", "0.1"), (0.9, 0.1), (None, "0.1"),
                              ("9/10", "1/0"), ("9/10 ", "0.1"), ("+0.9", "0.1"), ("9e-1", "0.1")):
            self.refused(f"{first!r} and {second!r}",
                         lambda table: table.update(weights={"c1": first, "c2": second}))
        self.refused("none", lambda table: table.update(weights={}, blocks=[]))
        self.refused("list", lambda table: table.update(weights=["c1", "c2"]))

    def test_weights_that_miss_one_by_a_tiny_amount_are_refused(self) -> None:
        self.refused("tiny", lambda table: table.update(
            weights={"c1": "0.9", "c2": "0.1" + "0" * 40 + "1"}))

    def test_cell_id_with_the_separator_of_a_stratum_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            statistics.validate_table(make_table(
                {"b1": {"c1+c2": {"A": (1, 1, 5), "C": (1, 1, 4)}}}, weights={"c1+c2": "1"}))

    def test_block_has_one_stratum_that_equals_its_cells(self) -> None:
        for value in ("c1", "c2+c1", "c1+c2+c3", "", None, "c1+c1+c2"):
            self.refused(repr(value), lambda table: table["blocks"][0].update(stratum_id=value))
        self.refused("no rows", lambda table: table["blocks"][0].update(rows=[], stratum_id=""))

    def test_repeated_blocks_and_rows_are_refused(self) -> None:
        self.refused("block", lambda table: table["blocks"][1].update(block_id="b1"))
        self.refused("row", lambda table: table["blocks"][0]["rows"].append(
            dict(table["blocks"][0]["rows"][0])))
        for value in ("", None, 3, []):
            self.refused(repr(value), lambda table: table["blocks"][1].update(block_id=value))

    def test_invalid_rows_are_refused(self) -> None:
        for name, values in (("arm_id", ("X", None, [])), ("cell_id", ("c3", None, [])),
                             ("assigned", (-1, 2.0, "2", True, None, 0)),
                             ("accepted", (-1, 1.0, "1", True, None, 3)),
                             ("cost", (-1, 1, 1.5, "-1", "1.0", "01", "", "4/2", "3/1", "1/0",
                                       "02/3", "1e3", "NaN", None, "7" * 513))):
            for value in values:
                self.refused(f"{name}={str(value)[:20]!r}",
                             lambda table: table["blocks"][0]["rows"][0].update({name: value}))

    def test_cost_without_an_assignment_is_refused(self) -> None:
        self.refused("cost", lambda table: table["blocks"][0]["rows"][0].update(
            assigned=0, accepted=0))

    def test_every_function_checks_the_table_first(self) -> None:
        table = {**self.table(), "kind": "other"}
        for name, call in (("compact", lambda: statistics.compact(table)),
                           ("price", lambda: statistics.arm_price(table, "A")),
                           ("estimate", lambda: self.estimate(table))):
            with self.subTest(name), self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
