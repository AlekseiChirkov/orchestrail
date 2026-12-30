#!/usr/bin/env python3
"""Offline checks for noise, sample size, adoption threshold, precision and realized net.

Prices and draws are compared with the slow oracle of the statistics suite. Binomial limits
are compared with a count of every sequence of units, which shares no code with the module.
All amounts are synthetic.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
import copy
from fractions import Fraction
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import random
import sys
import tracemalloc
from types import ModuleType
from typing import Any
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/economics_planning.py"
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


# The statistics suite owns the table fixtures and the slow oracle.
bench: Any = load_module(ROOT / "scripts/check-economics-statistics.py")
statistics: Any = bench.statistics
planning: Any = load_module(MODULE)

ORDINARY = ((10, 9), (12, 14), (8, 8), (11, 10))
KINDS = ("lower_volume", "added_maintenance", "cache_mix", "rollback")
REALIZED_REASONS = ("no_entries", "entry_repeated", "forecast_refused", "reserve_refused",
                    "basis_mismatch", "amount_unknown", "evidence_missing", "effect_overlap",
                    "expense_missing")


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def absent(reason: str) -> Json:
    return {"value": None, "reason": reason}


def passed() -> Json:
    return {"passed": True, "reasons": []}


def failed(*reasons: str) -> Json:
    return {"passed": False, "reasons": list(reasons)}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def ordinary(*pairs: tuple[Any, Any], **options: Any) -> Json:
    return bench.paired(*(pairs or ORDINARY), **options)


def make_size(size_id: str, blocks: int | Mapping[str, int], contrast: str = "0",
              shadow: str = "0", safeguard: str = "0") -> Json:
    return {"size_id": size_id,
            "allocation": {"c1": blocks} if isinstance(blocks, int) else dict(blocks),
            "contrast_cost": contrast, "shadow_cost": shadow, "safeguard_cost": safeguard}


def make_statistics(*sizes: Json, **changes: Any) -> Json:
    """Build the statistics part of a frozen plan."""
    return {"seed": 7, "draws": 40, "simulations": 10, "target_power": "0.8",
            "calibration_digest": "c" * 64,
            "sizes": list(sizes or (make_size("2", 2), make_size("4", 4))), **changes}


def make_safeguard(safeguard_id: str = "safeguard-1", **changes: Any) -> Json:
    return {"safeguard_id": safeguard_id, "outcome": "harm", "hard": True, "claim": "absolute",
            "margin": "0.99", "confidence": "0.95", "unit": "matched_block", "follow_up_ms": 1000,
            "multiplicity": "bonferroni", "look": "single", "interval_method": "exact_binomial",
            "minimum_units": 1, **changes}


def slow_archive(frozen: Json, sources: Mapping[str, int]) -> Json:
    """Archive the draws of every size with hashes of the slow oracle."""
    def drawn(stream: str, allocation: Mapping[str, int], sizes: Mapping[str, int],
              count: int) -> list[Any]:
        return [[[bench.slow_index(frozen["seed"], stream, number, draw, position,
                                   sizes[stratum]) for position in range(allocation[stratum])]
                 for number, stratum in enumerate(sorted(allocation))]
                for draw in range(1, count + 1)]

    archive = {
        "algorithm": statistics.ALGORITHM, "seed": frozen["seed"], "draws": frozen["draws"],
        "simulations": frozen["simulations"],
        "strata": [{"stratum_id": stratum,
                    "block_ids": [f"b{number}" for number in range(1, sources[stratum] + 1)]}
                   for stratum in sorted(sources)],
        "sizes": [{"size_id": size["size_id"],
                   "sample": drawn(f"sample:{size['size_id']}", size["allocation"], sources,
                                   frozen["simulations"]),
                   "nested": drawn(f"nested:{size['size_id']}", size["allocation"],
                                   size["allocation"], frozen["draws"])}
                  for size in frozen["sizes"]]}
    return {**archive, "digest": digest(archive)}


def simulated_record(frozen: Json, *successes: int, blocks: int = 4) -> Json:
    """Build an archived simulation whose successes are given."""
    return {
        "effect": "3", "h": known("1"),
        "sizes": [{"size_id": size["size_id"], "allocation": dict(size["allocation"]),
                   "successes": known(count), "undefined_draws": 0}
                  for size, count in zip(frozen["sizes"], successes, strict=True)],
        "gate": passed(), "archive": slow_archive(frozen, {"c1": blocks})}


def sealed(record: Json) -> Json:
    """Give a changed simulation a matching digest again."""
    archive = {key: value for key, value in record["archive"].items() if key != "digest"}
    return {**record, "archive": {**archive, "digest": digest(archive)}}


def adverse(**changes: Any) -> list[Json]:
    values = {"lower_volume": 9, "added_maintenance": "0", "cache_mix": {"c1": "1"},
              "rollback": "0", **changes}
    return [{"kind": kind, "value": value} for kind, value in values.items()]


def harms(events: int, units: int, arm: str = "C", safeguard_id: str = "safeguard-1") -> list[Json]:
    """List one observation for each block, the first ones with an event."""
    return [{"safeguard_id": safeguard_id, "block_id": f"b{number}", "arm_id": arm,
             "events": known(int(number <= events))} for number in range(1, units + 1)]


def make_entry(entry_id: str, kind: str, amount: str | None, **changes: Any) -> Json:
    avoided = kind == "avoided_cost"
    return {"entry_id": entry_id, "kind": kind,
            "amount": absent("not_measured") if amount is None else known(amount),
            "basis": "billed", "unit": "USD",
            "effect_ids": [f"effect-{entry_id}"] if avoided else [],
            "expense_ids": [], "evidence_digest": "e" * 64, **changes}


def recorded_entries() -> list[Json]:
    return [make_entry("b1", "avoided_cost", "10/3", expense_ids=["x1", "x2"]),
            make_entry("b2", "avoided_cost", "5"),
            make_entry("x1", "recurring", "2"), make_entry("x2", "one_time", "3")]


# Values that no argument may turn into anything but a refusal or a valid result

def nested(depth: int = 3000) -> list[Any]:
    value: list[Any] = []
    for _ in range(depth):
        value = [value]
    return value


def strange_values() -> list[Any]:
    return [None, True, False, -1, 0, 1.5, float("nan"), 10 ** 5000, "", " ", "a b", "\ud800",
            "é", "9" * 5000, "1/0", "2/4", "-1", "1e3", [], [None], [[]], ["\ud800"], {},
            {1: 2, "a": 3}, {None: None}, {"value": None}, {"value": 1.5, "reason": None},
            {"value": "1", "reason": "both"}, nested(), {"a"}, (1, 2), b"a",
            (item for item in "ab"), object()]


def paths_of(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """Name every part of a value, with only the first two items of a list."""
    yield path
    if isinstance(value, dict):
        for key, item in value.items():
            yield from paths_of(item, (*path, key))
    elif isinstance(value, list):
        for number, item in enumerate(value[:2]):
            yield from paths_of(item, (*path, number))


def replaced(value: Any, path: tuple[Any, ...], new: Any) -> Any:
    if not path:
        return new
    result = copy.copy(value)
    result[path[0]] = replaced(value[path[0]], path[1:], new)
    return result


def containers(value: Any) -> set[int]:
    """Return the identity of every list and mapping in a value."""
    if not isinstance(value, (dict, list)):
        return set()
    items = value.values() if isinstance(value, dict) else value
    return {id(value)}.union(*(containers(item) for item in items))


# Slow calculations

def slow_tail(events: int, units: int, numerator: int, denominator: int) -> int:
    """Count weighted sequences with at most `events` events, adding one unit after another."""
    counts = [1]
    for _ in range(units):
        counts = [(counts[number] if number < len(counts) else 0) * (denominator - numerator)
                  + (counts[number - 1] if number else 0) * numerator
                  for number in range(len(counts) + 1)]
    return sum(counts[:events + 1])


def slow_limits(events: int, units: int, alpha: Fraction) -> tuple[Fraction, Fraction]:
    """Search both limits on the grid of 2^-40 and round them outward to 12 decimals."""
    grid, places = 2 ** 40, 10 ** 12

    def first(condition: Callable[[int], bool]) -> int:
        low, high = 0, grid
        while low < high:
            middle = (low + high) // 2
            low, high = (low, middle) if condition(middle) else (middle + 1, high)
        return low

    whole = grid ** units
    upper = grid if events == units else first(
        lambda step: slow_tail(events, units, step, grid) <= alpha * whole)
    lower = 0 if events == 0 else first(
        lambda step: whole - slow_tail(events - 1, units, step, grid) > alpha * whole) - 1
    return Fraction(lower * places // grid, places), Fraction(-(-upper * places // grid), places)


def slow_savings(table: Json, multiplicity: Mapping[str, int], first: str, second: str) -> Any:
    prices = {arm: bench.slow_price(table, arm, multiplicity) for arm in table["required_arms"]}
    undefined = [price for price in prices.values() if isinstance(price, str)]
    return undefined[0] if undefined else prices[first] - prices[second]


def slow_calibration(table: Json, seed: int, draws: int) -> tuple[list[Any], list[Any]]:
    """Return the gap of every pair and of every draw, with a text for an undefined one."""
    strata = bench.slow_strata(table)
    names = sorted(name for _, blocks in strata for name in blocks)

    def gap(multiplicity: Mapping[str, int]) -> Any:
        value = slow_savings(table, multiplicity, "A", "C")
        return value if isinstance(value, str) else abs(value)

    pairs = [gap({name: int(name == chosen) for name in names}) for chosen in names]
    indices = bench.slow_indices(seed, "noise", [len(blocks) for _, blocks in strata], draws)
    return pairs, [gap(bench.multiplicity_of(strata, draw)) for draw in indices]


def slow_successes(table: Json, frozen: Json, size: Json, effect: Fraction,
                   h: Fraction) -> tuple[int, int]:
    """Count successes and undefined draws with a complete interval for every simulation."""
    projected = copy.deepcopy(table)
    for block in projected["blocks"]:
        for row in block["rows"]:
            if row["arm_id"] == "C":
                row["cost"] = str(Fraction(row["cost"]) - effect * row["accepted"])
    strata, successes, undefined = bench.slow_strata(table), 0, 0

    def index(stream: str, stratum: int, draw: int, position: int, blocks: int) -> int:
        return bench.slow_index(frozen["seed"], f"{stream}:{size['size_id']}", stratum, draw,
                                position, blocks)

    for simulation in range(1, frozen["simulations"] + 1):
        savings = []
        for draw in range(1, frozen["draws"] + 1):
            counts = {name: 0 for _, names in strata for name in names}
            for number, (stratum, names) in enumerate(strata):
                taken = size["allocation"][stratum]
                sample = [names[index("sample", number, simulation, position, len(names))]
                          for position in range(taken)]
                for position in range(taken):
                    counts[sample[index("nested", number, draw, position, taken)]] += 1
            savings.append(slow_savings(projected, counts, "A", "C"))
        defined = [value for value in savings if not isinstance(value, str)]
        undefined += len(savings) - len(defined)
        if len(defined) == len(savings):
            successes += sorted(defined)[bench.slow_rank(25, frozen["draws"]) - 1] > h
    return successes, undefined


def direct_tail(events: int, units: int, margin: Fraction) -> Fraction:
    """Sum the probability of at most `events` events term by term."""
    return sum((math.comb(units, number) * margin ** number * (1 - margin) ** (units - number)
                for number in range(events + 1)), Fraction(0))


class PlanningCase(unittest.TestCase):
    maxDiff = 4000

    def setUp(self) -> None:
        if planning is None:
            self.fail("scripts/economics_planning.py does not exist")

    def calibrate(self, table: Json, **options: Any) -> Json:
        return planning.calibrate(
            table, **{"first": "A", "second": "C", "seed": 7, "draws": 40, **options})

    def simulate(self, table: Json, frozen: Json, **options: Any) -> Json:
        return planning.simulate_sizes(table, frozen, **{
            "first": "A", "second": "C", "effect": "3", "h": known("1"), "budget": "10",
            **options})

    def select(self, frozen: Json, simulated: Json, **options: Any) -> Json:
        return planning.select_size(frozen, simulated, **{
            "budget": "10", "minimum_blocks": {"c1": 1}, "safeguards": [make_safeguard()],
            **options})

    def threshold(self, **options: Any) -> Json:
        return planning.threshold(**{
            "noise": known("1"), "investment": known("12"), "reserve": "3",
            "forecast": known(10), "savings": known("2"), "lower": known("2"), **options})

    def stress(self, cases: list[Json], table: Json | None = None,
               calibration: Json | None = None, **options: Any) -> Json:
        return planning.stress(
            table or ordinary((10, 8), (10, 8)), calibration or ordinary((10, 9), (10, 9)),
            cases, **{"control": "A", "candidate": "C", "first": "A", "second": "C", "seed": 7,
                      "draws": 40, "investment": known("12"), "reserve": "3",
                      "forecast": known(10), **options})

    def precision(self, observations: list[Json], *safeguards: Json) -> Json:
        return planning.check_precision(list(safeguards) or [make_safeguard(margin="0.01")],
                                        observations, control="A", candidate="C")

    def realized(self, entries: Any) -> Json:
        return planning.realized_net(entries, basis="billed", unit="USD")

    def without_draws(self) -> Any:
        """Refuse every draw, so that a call that starts one fails with another error."""
        return mock.patch.object(planning.statistics, "draw_indices",
                                 side_effect=AssertionError("a draw was started"))


class CalibrationTests(PlanningCase):
    def test_recorded_pairs_have_their_summary_and_noise(self) -> None:
        result = self.calibrate(ordinary())

        self.assertEqual(result["gaps"], [
            {"block_id": f"b{number}", "value": gap, "reason": None}
            for number, gap in enumerate(("1", "2", "0", "1"), 1)])
        self.assertEqual([result[name] for name in ("lower_quartile", "median",
                                                    "upper_quartile")],
                         [known("0"), known("1"), known("1")])
        self.assertEqual((result["noise"], result["rank"]), (known("1.25"), 38))
        self.assertEqual(result["gate"], passed())

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        result = self.calibrate(ordinary())

        self.assertEqual(set(result), {
            "gaps", "median", "lower_quartile", "upper_quartile", "undefined_pairs", "noise",
            "rank", "undefined_draws", "independent_blocks", "undersized_strata", "gate",
            "archive"})
        self.assertEqual(
            (result["undefined_pairs"], result["undefined_draws"], result["independent_blocks"],
             result["undersized_strata"]), (0, 0, 4, []))

    def test_archive_replays_every_draw(self) -> None:
        archive = self.calibrate(ordinary())["archive"]

        self.assertEqual(archive.pop("digest"), digest(archive))
        self.assertEqual(archive, {
            "algorithm": statistics.ALGORITHM, "seed": 7, "stream": "noise", "draws": 40,
            "strata": [{"stratum_id": "c1", "block_ids": ["b1", "b2", "b3", "b4"]}],
            "indices": bench.slow_indices(7, "noise", [4], 40)})

    def test_noise_is_withheld_below_the_minimum(self) -> None:
        result = self.calibrate(ordinary(minimum={"c1": 5}))

        self.assertEqual(result["noise"], absent("stratum_undersized"))
        self.assertEqual(result["gate"], failed("stratum_undersized"))
        self.assertEqual(result["undersized_strata"],
                         [{"stratum_id": "c1", "blocks": 4, "minimum": 5}])
        self.assertEqual(result["median"], known("1"))
        self.assertEqual(self.calibrate(ordinary(minimum={"c1": 4}))["gate"], passed())

    def test_noise_is_withheld_without_a_minimum(self) -> None:
        result = self.calibrate(ordinary(minimum={}))

        self.assertEqual(result["noise"], absent("minimum_missing"))
        self.assertEqual(result["gate"], failed("minimum_missing"))
        self.assertEqual(result["median"], known("1"))

    def test_pair_without_a_price_is_counted_and_left_out_of_the_summary_only(self) -> None:
        result = self.calibrate(ordinary((10, 9), (50, 1), (8, 5), accepted=(1, 0, 1)))

        self.assertEqual(result["undefined_pairs"], 1)
        self.assertEqual(result["gaps"][1],
                         {"block_id": "b2", "value": None, "reason": "undefined_price"})
        self.assertEqual((result["lower_quartile"], result["median"], result["upper_quartile"]),
                         (known("1"), known("1"), known("3")))
        self.assertEqual(result["undefined_draws"], sum(
            draw == [[1, 1, 1]] for draw in result["archive"]["indices"]))

    def test_one_undefined_draw_withholds_the_noise_with_its_count(self) -> None:
        result = self.calibrate(ordinary((10, 9), (12, 14), accepted=(1, 0)))

        missing = sum(draw == [[1, 1]] for draw in bench.slow_indices(7, "noise", [2], 40))
        self.assertGreater(missing, 0)
        self.assertEqual(result["undefined_draws"], missing)
        self.assertEqual(result["noise"], absent("undefined_draw"))
        self.assertEqual(result["gate"], failed("undefined_draw"))

    def test_every_reason_is_in_the_gate_and_the_first_in_the_noise(self) -> None:
        result = self.calibrate(ordinary((1, 2), accepted=(0,), minimum={"c2": 1}))

        self.assertEqual(result["noise"], absent("undefined_draw"))
        self.assertEqual(result["gate"],
                         failed("minimum_missing", "stratum_undersized", "undefined_draw"))

    def test_table_without_pairs_has_no_summary_and_no_noise(self) -> None:
        result = self.calibrate(bench.make_table({}, minimum={"c1": 1}), draws=3)

        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["median"], absent("no_defined_pairs"))
        self.assertEqual(result["noise"], absent("undefined_draw"))
        self.assertFalse(result["gate"]["passed"])

    def test_only_an_ordinary_pair_is_calibrated(self) -> None:
        table = ordinary()
        for name, call in {
                "same arm": lambda: self.calibrate(table, second="A"),
                "unknown arm": lambda: self.calibrate(table, second="B"),
                "third required arm": lambda: self.calibrate(bench.tripled(
                    {"A": (1, 1, 1), "B": (1, 1, 1), "C": (1, 1, 1)}))}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                call()

    def test_small_tables_agree_with_the_slow_oracle(self) -> None:
        source, defined = random.Random(11), 0
        for number in range(25):
            with self.subTest(number):
                table = {**bench.random_table(source), "required_arms": ["A", "C"]}
                draws = source.choice((1, 19, 20, 21, 40))
                pairs, gaps = slow_calibration(table, number, draws)
                result = self.calibrate(table, seed=number, draws=draws)

                self.assertEqual([None if isinstance(pair, str) else pair for pair in pairs],
                                 [None if row["value"] is None else Fraction(row["value"])
                                  for row in result["gaps"]])
                known_pairs = sorted(pair for pair in pairs if not isinstance(pair, str))
                for name, share in (("lower_quartile", 250), ("median", 500),
                                    ("upper_quartile", 750)):
                    if known_pairs:
                        rank = bench.slow_rank(share, len(known_pairs))
                        self.assertEqual(Fraction(result[name]["value"]), known_pairs[rank - 1])
                undefined = sum(isinstance(gap, str) for gap in gaps)
                self.assertEqual(result["undefined_draws"], undefined)
                if undefined:
                    self.assertEqual(result["noise"], absent("undefined_draw"))
                else:
                    defined += 1
                    rank = bench.slow_rank(950, draws)
                    self.assertEqual(result["rank"], rank)
                    self.assertEqual(Fraction(result["noise"]["value"]), sorted(gaps)[rank - 1])
        self.assertGreater(defined, 10)


class SimulationTests(PlanningCase):
    def counts(self, result: Json) -> list[Any]:
        return [row["successes"]["value"] for row in result["sizes"]]

    def test_recorded_example_has_its_successes(self) -> None:
        frozen = make_statistics()

        self.assertEqual(self.counts(self.simulate(ordinary(), frozen)), [3, 8])
        self.assertEqual(self.counts(self.simulate(ordinary(), frozen, h=known("2"))), [3, 3])

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        frozen = make_statistics()
        result = self.simulate(ordinary(), frozen)

        self.assertEqual(result, {
            "effect": "3", "h": known("1"), "gate": passed(),
            "sizes": [{"size_id": size_id, "allocation": {"c1": int(size_id)},
                       "successes": known(count), "undefined_draws": 0}
                      for size_id, count in (("2", 3), ("4", 8))],
            "archive": slow_archive(frozen, {"c1": 4})})

    def test_lower_bound_equal_to_the_threshold_is_no_success(self) -> None:
        table = ordinary((10, 11), (10, 11))
        frozen = make_statistics(make_size("2", 2))

        for h, successes in (("1.999", 10), ("2", 0), ("2.001", 0)):
            with self.subTest(h):
                self.assertEqual(self.counts(self.simulate(table, frozen, h=known(h))),
                                 [successes])

    def test_lower_rank_is_exact_at_its_steps(self) -> None:
        table = ordinary(*[(10, 10 + number % 3) for number in range(8)])
        size = make_size("8", 8)
        for draws in (39, 40, 41, 80, 81):
            with self.subTest(draws):
                frozen = make_statistics(size, draws=draws, simulations=12)
                expected = slow_successes(table, frozen, size, Fraction(3), Fraction(3, 2))[0]
                result = self.simulate(table, frozen, h=known("1.5"))

                self.assertTrue(0 < expected < 12, expected)
                self.assertEqual(self.counts(result), [expected])

    def test_effect_must_lie_above_the_threshold(self) -> None:
        for effect in ("1", "0.5", "0"):
            with self.subTest(effect), self.without_draws():
                result = self.simulate(ordinary(), make_statistics(), effect=effect)

                self.assertEqual(result["gate"], failed("effect_not_above_threshold"))
                self.assertEqual(self.counts(result), [None, None])

    def test_unknown_threshold_allows_no_simulation(self) -> None:
        with self.without_draws():
            result = self.simulate(ordinary(), make_statistics(), h=absent("minimum_missing"))

        self.assertEqual(result["gate"], failed("threshold_missing"))
        self.assertEqual({row["successes"]["reason"] for row in result["sizes"]},
                         {"threshold_missing"})
        self.assertEqual(result["archive"]["sizes"], [])

    def test_negative_cost_in_any_block_invalidates_every_size(self) -> None:
        for number in range(4):
            pairs = [(10, 9)] * 4
            pairs[number] = (10, "2.99")
            with self.subTest(number), self.without_draws():
                result = self.simulate(ordinary(*pairs), make_statistics())

                self.assertEqual(result["gate"], failed("negative_synthetic_cost"))
                self.assertEqual([row["successes"] for row in result["sizes"]],
                                 [absent("negative_synthetic_cost")] * 2)
        self.assertEqual(self.simulate(ordinary((10, 3), (10, 9)), make_statistics())["gate"],
                         passed())

    def test_negative_cost_of_one_cell_is_not_balanced_by_another(self) -> None:
        table = bench.make_table(
            {f"b{number}": {"c1": {"A": (1, 1, 9), "C": (1, 1, 2)},
                            "c2": {"A": (1, 1, 9), "C": (1, 1, 90)}} for number in (1, 2)},
            weights={"c1": "0.5", "c2": "0.5"})
        with self.without_draws():
            result = self.simulate(table, make_statistics(make_size("2", {"c1+c2": 2})))

        self.assertEqual(result["gate"], failed("negative_synthetic_cost"))

    def test_effect_is_taken_from_each_accepted_result_of_the_second_arm(self) -> None:
        table = bench.make_table({"b1": {"c1": {"A": (3, 2, 20), "C": (3, 2, 20)}}})
        frozen = make_statistics(make_size("1", 1), draws=1, simulations=1)

        self.assertEqual(self.counts(self.simulate(table, frozen, h=known("2.999"))), [1])
        reversed_arms = self.simulate(table, frozen, h=known("2.999"), first="C", second="A")
        self.assertEqual(self.counts(reversed_arms), [1])

    def test_one_undefined_draw_invalidates_every_size(self) -> None:
        table = ordinary((10, 9), (10, 9), accepted=(1, 0))
        frozen = make_statistics(make_size("1", 1), make_size("2", 2))
        result = self.simulate(table, frozen)

        self.assertEqual(result["gate"], failed("undefined_draw"))
        self.assertEqual([row["successes"] for row in result["sizes"]],
                         [absent("undefined_draw")] * 2)
        self.assertEqual([row["undefined_draws"] for row in result["sizes"]],
                         [slow_successes(table, frozen, size, Fraction(3), Fraction(1))[1]
                          for size in frozen["sizes"]])
        self.assertEqual(result["archive"], slow_archive(frozen, {"c1": 2}))

    def test_undefined_draws_of_one_size_invalidate_the_other_size(self) -> None:
        table = ordinary(*[(10, 9)] * 12, accepted=(1,) * 11 + (0,))
        frozen = make_statistics(make_size("1", 1), make_size("40", 40), draws=5, simulations=20)
        counts = [slow_successes(table, frozen, size, Fraction(3), Fraction(1))[1]
                  for size in frozen["sizes"]]
        self.assertGreater(counts[0], 0)
        self.assertEqual(counts[1], 0)

        result = self.simulate(table, frozen)

        self.assertEqual([row["undefined_draws"] for row in result["sizes"]], counts)
        self.assertEqual([row["successes"] for row in result["sizes"]],
                         [absent("undefined_draw")] * 2)

    def test_only_affordable_sizes_are_drawn(self) -> None:
        for name, costs in {"contrast": ("10.01", "0", "0"), "shadow": ("8", "3", "0"),
                            "safeguard": ("5", "3", "2.01")}.items():
            with self.subTest(name):
                frozen = make_statistics(make_size("2", 2, "5", "3", "2"),
                                         make_size("4", 4, *costs))
                result = self.simulate(ordinary(), frozen)

                self.assertEqual(result["sizes"][1]["successes"], absent("budget_exceeded"))
                self.assertIsNone(result["sizes"][1]["undefined_draws"])
                self.assertEqual(self.counts(result), [3, None])
                self.assertEqual([size["size_id"] for size in result["archive"]["sizes"]], ["2"])
                self.assertEqual(result["gate"], passed())

    def test_costly_size_keeps_its_reason_beside_a_fault(self) -> None:
        frozen = make_statistics(make_size("2", 2), make_size("4", 4, "99"))
        result = self.simulate(ordinary((1, 1)), frozen)

        self.assertEqual([row["successes"]["reason"] for row in result["sizes"]],
                         ["negative_synthetic_cost", "budget_exceeded"])

    def test_no_affordable_size_gives_no_simulation(self) -> None:
        with self.without_draws():
            result = self.simulate(ordinary(), make_statistics(make_size("2", 2, "8", "3")))

        self.assertEqual(result["gate"], failed("budget_exceeded"))

    def test_baseline_with_other_strata_gives_no_simulation(self) -> None:
        mixed = bench.make_table(
            {"b1": {"c1": {"A": (1, 1, 9), "C": (1, 1, 9)}},
             "b2": {"c2": {"A": (1, 1, 9), "C": (1, 1, 9)}}},
            weights={"c1": "0.5", "c2": "0.5"})
        for name, table, allocation in (
                ("stratum without a block", ordinary(), {"c1": 1, "c2": 1}),
                ("stratum without an allocation", mixed, {"c1": 2}),
                ("empty baseline", bench.make_table({}, minimum={}), {"c1": 2})):
            with self.subTest(name), self.without_draws():
                result = self.simulate(table, make_statistics(make_size("2", allocation)))

                self.assertEqual(result["gate"], failed("strata_differ"))

    def test_every_reason_is_in_the_gate(self) -> None:
        frozen = make_statistics(make_size("2", {"c2": 2}))
        with self.without_draws():
            result = self.simulate(ordinary((1, 1)), frozen, h=known("3"))

        self.assertEqual(result["gate"], failed("effect_not_above_threshold",
                                                "negative_synthetic_cost", "strata_differ"))

    def test_only_the_draws_and_prices_of_the_statistics_module_are_used(self) -> None:
        streams: list[Any] = []
        original = statistics.draw_indices

        def record(seed: int, stream: str, *arguments: Any, **options: Any) -> Any:
            streams.append(stream)
            return original(seed, stream, *arguments, **options)

        with mock.patch.object(planning.statistics, "draw_indices", record), \
                mock.patch.object(planning.statistics, "draw_prices",
                                  wraps=statistics.draw_prices) as prices:
            self.calibrate(ordinary())
            self.simulate(ordinary(), make_statistics())

        self.assertEqual(streams, ["noise", "sample:2", "nested:2", "sample:4", "nested:4"])
        self.assertGreaterEqual(prices.call_count, 40 + 2 * 10 * 40)

    def test_small_tables_agree_with_the_slow_oracle(self) -> None:
        source, seen = random.Random(5), set()
        for number in range(25):
            with self.subTest(number):
                table = {**bench.random_table(source), "required_arms": ["A", "C"]}
                for block in table["blocks"]:
                    for row in block["rows"]:
                        row["cost"] = bench.exact_text(Fraction(row["cost"]) + 8)
                strata = [stratum for stratum, _ in bench.slow_strata(table)]
                sizes = [make_size(str(count), {stratum: count for stratum in strata})
                         for count in (1, 3)]
                frozen = make_statistics(*sizes, seed=number, draws=source.choice((3, 41)),
                                         simulations=4)
                effect, h = Fraction(2), Fraction(source.randint(0, 5), 3)
                expected = [slow_successes(table, frozen, size, effect, h) for size in sizes]
                result = self.simulate(table, frozen, effect="2",
                                       h=known(bench.exact_text(h)))

                self.assertEqual([row["undefined_draws"] for row in result["sizes"]],
                                 [undefined for _, undefined in expected])
                if any(undefined for _, undefined in expected):
                    self.assertEqual(self.counts(result), [None, None])
                else:
                    counts = [successes for successes, _ in expected]
                    self.assertEqual(self.counts(result), counts)
                    seen.update(counts)
        self.assertGreater(len(seen), 2)


class LimitTests(PlanningCase):
    def refused(self, call: Callable[[], Any]) -> None:
        with self.without_draws(), self.assertRaisesRegex(ValueError, r"\Awork_limit\Z"):
            call()

    def test_limits_have_their_frozen_values(self) -> None:
        self.assertEqual(planning.WORK_LIMIT, 200_000_000)
        self.assertEqual(planning.ARCHIVE_LIMIT, 1_000_000)

    def test_work_is_the_sum_over_the_affordable_sizes(self) -> None:
        frozen = make_statistics(make_size("2", 2), make_size("4", 4), make_size("9", 900, "99"))
        with mock.patch.object(planning, "WORK_LIMIT", 10 * 40 * 6):
            self.assertEqual(self.simulate(ordinary(), frozen)["gate"], passed())
        with mock.patch.object(planning, "WORK_LIMIT", 10 * 40 * 6 - 1):
            self.refused(lambda: self.simulate(ordinary(), frozen))

    def test_archive_is_limited_apart_from_the_work(self) -> None:
        with mock.patch.object(planning, "ARCHIVE_LIMIT", (10 + 40) * 6):
            self.assertEqual(self.simulate(ordinary(), make_statistics())["gate"], passed())
        with mock.patch.object(planning, "ARCHIVE_LIMIT", (10 + 40) * 6 - 1):
            self.refused(lambda: self.simulate(ordinary(), make_statistics()))

    def test_time_of_a_simulation_is_limited_by_its_draws_blocks_and_cells(self) -> None:
        self.assertEqual(planning.STEP_LIMIT, 2_500_000_000)
        wide = ordinary()
        wide["weights"] = {"c1": "1/2", "c2": "1/2"}
        for name, table, steps in (("one cell", ordinary(), 10 * 40 * (6 + 2 * 20) * (1 + 3)),
                                   ("two cells", wide, 10 * 40 * (6 + 2 * 20) * (2 + 3))):
            with self.subTest(name):
                with mock.patch.object(planning, "STEP_LIMIT", steps):
                    record = self.simulate(table, make_statistics())
                    # What was simulated within the limit can also be selected within it.
                    self.assertEqual(self.select(make_statistics(), record)["gate"]["passed"],
                                     record["gate"]["passed"])
                with mock.patch.object(planning, "STEP_LIMIT", steps - 1):
                    self.refused(lambda: self.simulate(table, make_statistics()))

    def test_few_blocks_do_not_hide_a_long_simulation(self) -> None:
        frozen = make_statistics(make_size("1", 1), draws=60_000, simulations=500)
        self.refused(lambda: self.simulate(ordinary(), frozen))

    def test_units_that_cannot_be_judged_are_never_required(self) -> None:
        comparative = make_safeguard("s2", margin="0.00017", claim="comparative")
        for name, safeguards in {
                "fine margin": [make_safeguard(margin="0.0001")],
                "comparison": [make_safeguard(margin="0.00015", claim="comparative")],
                "two claims": [make_safeguard(margin="0.00015"), make_safeguard("s2")],
                "comparison beside a claim": [make_safeguard(), comparative],
                "minimum": [make_safeguard(minimum_units=24_391)],
                "minimum beside a long margin": [make_safeguard(
                    margin="0.5" + "0" * 60 + "1", minimum_units=20_000)]}.items():
            with self.subTest(name):
                self.refused(lambda: planning.required_units(safeguards))
        result = planning.required_units([make_safeguard(minimum_units=24_390)])
        self.assertEqual(result["safeguards"][0]["units"], known(24_390))

    def few_comparisons(self) -> Any:
        """Stop a search that compares far more probabilities than a bisection needs."""
        real, calls = planning._unlikely, itertools.count(1)

        def counted(*arguments: Any) -> bool:
            if next(calls) > 200:
                raise AssertionError("too many comparisons")
            return real(*arguments)

        return mock.patch.object(planning, "_unlikely", counted)

    def test_margin_that_no_judgement_can_show_is_refused_at_once(self) -> None:
        # No limit is shown below 0.000000000001, whatever the count of units.
        for margin, confidence in (("0.0000000000001", "0.0000000000001"),
                                   ("0.0000000000009", "0.5"),
                                   ("0.000000000001", "0.0000001"), ("0.0001", "0.95")):
            for claim in ("absolute", "comparative"):
                safeguard = make_safeguard(margin=margin, confidence=confidence, claim=claim)
                with self.subTest(margin=margin, claim=claim), self.few_comparisons():
                    self.refused(lambda: planning.required_units([safeguard]))

    def test_very_fine_margin_has_its_smallest_count_after_few_comparisons(self) -> None:
        for margin, confidence in (("0.0000000000019", "0.00000001"),
                                   ("0.000000000001", "0.000000001"),
                                   ("0.0000000000025", "0.00000001"),
                                   ("0.2", "0.2"), ("0.5", "0.5")):
            with self.subTest(margin=margin, confidence=confidence):
                with self.few_comparisons():
                    row = planning.required_units([make_safeguard(
                        margin=margin, confidence=confidence)])["safeguards"][0]
                units, alpha = row["units"]["value"], row["alpha"]
                shown = [Fraction(planning.binomial_limits(0, count, alpha)["upper"])
                         for count in (units, units - 1) if count]
                self.assertEqual([limit <= Fraction(margin) for limit in shown],
                                 [True, False][:len(shown)])

    def test_search_ends_exactly_at_the_largest_count_that_can_be_judged(self) -> None:
        for most, answered in ((299, True), (300, True), (512, True), (298, False),
                               (256, False), (1, False), (0, False)):
            with self.subTest(most=most):
                with mock.patch.object(planning, "BINOMIAL_LIMIT", 100 * 41 * most):
                    if answered:
                        result = planning.required_units([make_safeguard(margin="0.01")])
                        self.assertEqual(result["safeguards"][0]["units"], known(299))
                    else:
                        self.refused(lambda: planning.required_units(
                            [make_safeguard(margin="0.01")]))

    def test_every_claim_must_be_judgeable_at_the_selected_size(self) -> None:
        frozen = make_statistics(make_size("20", 20))
        record, long = simulated_record(frozen, 9), "0.9" + "0" * 29 + "1"
        judged = 100 * 20 * Fraction(long).denominator.bit_length()
        # The claims are sorted by ID, so the long margin is once the first and once the last.
        for name in ("a", "z"):
            safeguards = [make_safeguard(), make_safeguard(name, margin=long)]
            with mock.patch.object(planning, "BINOMIAL_LIMIT", judged):
                self.assertEqual(self.select(frozen, record, safeguards=safeguards)["selected"],
                                 known("20"))
            with mock.patch.object(planning, "BINOMIAL_LIMIT", judged - 1):
                with self.assertRaisesRegex(ValueError, r"\Awork_limit\Z"):
                    self.select(frozen, record, safeguards=safeguards)

    def test_size_that_cannot_be_judged_is_never_selected(self) -> None:
        frozen = make_statistics(make_size("10", 10), make_size("20", 20))
        record, judged = simulated_record(frozen, 7, 9), 100 * 20 * 41

        with mock.patch.object(planning, "BINOMIAL_LIMIT", judged):
            self.assertEqual(self.select(frozen, record)["selected"], known("20"))
        with mock.patch.object(planning, "BINOMIAL_LIMIT", judged - 1):
            with self.assertRaisesRegex(ValueError, r"\Awork_limit\Z"):
                self.select(frozen, record)
            smaller = self.select(frozen, simulated_record(frozen, 9, 9))
            self.assertEqual(smaller["selected"], known("10"))

    def test_real_limit_refuses_one_unit_of_work_too_many(self) -> None:
        frozen = make_statistics(make_size("1", 1), draws=1000, simulations=200_001)

        self.refused(lambda: self.simulate(ordinary(), frozen))

    def test_very_large_requests_need_neither_time_nor_memory(self) -> None:
        huge = 2 ** 53 - 1
        good = make_statistics()
        record = simulated_record(good, 3, 8)
        calls = {
            "draws": lambda: self.simulate(ordinary(), make_statistics(draws=huge)),
            "one simulation": lambda: self.simulate(ordinary(), make_statistics(
                make_size("1", 1), draws=200_000_000, simulations=1)),
            "one draw": lambda: self.simulate(ordinary(), make_statistics(
                make_size("1", 1), draws=1, simulations=200_000_000)),
            "blocks": lambda: self.simulate(ordinary(), make_statistics(make_size("1", huge))),
            "calibration": lambda: self.calibrate(ordinary(), draws=huge),
            "empty calibration": lambda: self.calibrate(bench.make_table({}, minimum={}),
                                                        draws=huge),
            "stress": lambda: self.stress(adverse(), draws=huge),
            "selection": lambda: self.select({**good, "draws": huge}, record)}
        for name, call in calls.items():
            with self.subTest(name):
                tracemalloc.start()
                try:
                    self.refused(call)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 1_000_000)

    def test_very_large_binomial_requests_are_refused(self) -> None:
        huge = 2 ** 53 - 1
        for name, call in {
                "units": lambda: planning.binomial_limits(0, huge, "0.05"),
                "events": lambda: planning.binomial_limits(50_000, 100_000, "0.05"),
                "margin": lambda: planning.required_units(
                    [make_safeguard(margin="0." + "0" * 300 + "1")]),
                "long margin": lambda: planning.required_units(
                    [make_safeguard(margin="0.0001" + "3" * 400)])}.items():
            with self.subTest(name):
                self.refused(call)

    def test_usual_counts_of_units_are_within_the_limit(self) -> None:
        for events, units in ((0, 2000), (20, 500)):
            with self.subTest(units):
                self.assertEqual(planning.binomial_limits(events, units, "0.05")["gate"],
                                 passed())


class SelectionTests(PlanningCase):
    def sizes(self) -> tuple[Json, Json]:
        return make_size("10", 10, "4"), make_size("20", 20, "8")

    def test_target_selects_the_smallest_sufficient_size(self) -> None:
        for target, selected in (("0.8", "20"), ("0.7", "10"), ("0.71", "20")):
            with self.subTest(target):
                frozen = make_statistics(*self.sizes(), target_power=target)
                result = self.select(frozen, simulated_record(frozen, 7, 8))

                self.assertEqual(result["selected"], known(selected))
                self.assertIs(result["exploratory"], False)
                self.assertEqual(result["gate"], passed())

    def test_target_that_no_size_reaches_is_exploratory(self) -> None:
        for target in ("0.9", "0.81", "1"):
            with self.subTest(target):
                frozen = make_statistics(*self.sizes(), target_power=target)
                result = self.select(frozen, simulated_record(frozen, 7, 8))

                self.assertEqual(result["selected"], absent("no_qualifying_size"))
                self.assertIs(result["exploratory"], True)
                self.assertEqual([row["reasons"] for row in result["sizes"]],
                                 [["power_below_target"]] * 2)
                self.assertEqual(result["gate"], failed("power_below_target"))

    def test_target_of_one_is_met_only_by_every_simulation(self) -> None:
        frozen = make_statistics(*self.sizes(), target_power="1")

        self.assertEqual(self.select(frozen, simulated_record(frozen, 9, 10))["selected"],
                         known("20"))

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        frozen = make_statistics(*self.sizes())

        self.assertEqual(self.select(frozen, simulated_record(frozen, 7, 8)), {
            "selected": known("20"), "exploratory": False, "budget": "10", "target_power": "0.8",
            "sizes": [
                {"size_id": "10", "blocks": 10, "cost": "4", "power": known("0.7"),
                 "reasons": ["power_below_target"]},
                {"size_id": "20", "blocks": 20, "cost": "8", "power": known("0.8"),
                 "reasons": []}],
            "gate": passed()})

    def test_recorded_simulation_is_selected_directly(self) -> None:
        for target, h, selected in (("0.8", "1", known("4")),
                                    ("0.9", "1", absent("no_qualifying_size")),
                                    ("0.8", "2", absent("no_qualifying_size"))):
            with self.subTest(target=target, h=h):
                frozen = make_statistics(target_power=target)
                result = self.select(frozen, self.simulate(ordinary(), frozen, h=known(h)))

                self.assertEqual(result["selected"], selected)

    def test_sufficient_power_beyond_the_budget_is_exploratory(self) -> None:
        frozen = make_statistics(make_size("20", 20, "8", "3"))
        result = self.select(frozen, simulated_record(frozen, 10))

        self.assertEqual(result["selected"], absent("no_qualifying_size"))
        self.assertEqual(result["sizes"], [{"size_id": "20", "blocks": 20, "cost": "11",
                                            "power": known("1"),
                                            "reasons": ["budget_exceeded"]}])
        self.assertEqual(result["gate"], failed("budget_exceeded"))
        self.assertEqual(self.select(frozen, simulated_record(frozen, 10),
                                     budget="11")["selected"], known("20"))

    def test_size_that_was_too_costly_to_simulate_has_only_that_reason(self) -> None:
        frozen = make_statistics(make_size("4", 4, "8", "3"))
        result = self.select(frozen, self.simulate(ordinary(), frozen))

        self.assertEqual(result["sizes"][0]["reasons"], ["budget_exceeded"])
        self.assertEqual(result["sizes"][0]["power"], absent("budget_exceeded"))

    def test_safeguard_cost_is_part_of_the_budget(self) -> None:
        frozen = make_statistics(make_size("20", 20, "5", "3", "2.01"))

        self.assertEqual(self.select(frozen, simulated_record(frozen, 10))["gate"],
                         failed("budget_exceeded"))

    def test_block_minimum_must_be_met_and_known(self) -> None:
        frozen = make_statistics(*self.sizes())
        record = simulated_record(frozen, 9, 9)
        for name, minimum, selected, first in (
                ("equal", {"c1": 10}, known("10"), []),
                ("second size only", {"c1": 11}, known("20"), ["stratum_undersized"]),
                ("no size", {"c1": 21}, absent("no_qualifying_size"), ["stratum_undersized"]),
                ("missing", {}, absent("no_qualifying_size"), ["minimum_missing"]),
                ("other stratum", {"c1": 1, "c2": 1}, absent("no_qualifying_size"),
                 ["stratum_undersized"])):
            with self.subTest(name):
                result = self.select(frozen, record, minimum_blocks=minimum)

                self.assertEqual(result["selected"], selected)
                self.assertEqual(result["sizes"][0]["reasons"], first)

    def test_units_of_every_safeguard_must_be_met(self) -> None:
        frozen = make_statistics(*self.sizes())
        record = simulated_record(frozen, 9, 9)
        easy = make_safeguard("safeguard-1")
        for name, safeguard, selected in (
                ("equal minimum", make_safeguard("safeguard-2", minimum_units=10), known("10")),
                ("higher minimum", make_safeguard("safeguard-2", minimum_units=11), known("20")),
                ("too high minimum", make_safeguard("safeguard-2", minimum_units=21),
                 absent("no_qualifying_size")),
                # Two safeguards leave 0.025 for each: 0.8^17 is below it and 0.8^16 above.
                ("units without any event", make_safeguard("safeguard-2", margin="0.2"),
                 known("20")),
                ("too many units without any event", make_safeguard("safeguard-2", margin="0.01"),
                 absent("no_qualifying_size")),
                ("no harm allowed", make_safeguard("safeguard-2", margin="0"),
                 absent("no_qualifying_size"))):
            for safeguards in ([easy, safeguard], [safeguard, easy]):
                with self.subTest(name):
                    result = self.select(frozen, record, safeguards=safeguards)

                    self.assertEqual(result["selected"], selected)
                    self.assertEqual(result["sizes"][0]["reasons"],
                                     [] if selected == known("10") else ["safeguard_undersized"])

    def test_every_reason_of_a_size_is_reported(self) -> None:
        frozen = make_statistics(make_size("20", 20, "11"))
        result = self.select(frozen, simulated_record(frozen, 1), minimum_blocks={"c1": 21},
                             safeguards=[make_safeguard(minimum_units=21)])

        self.assertEqual(result["gate"], failed("budget_exceeded", "power_below_target",
                                                "safeguard_undersized", "stratum_undersized"))

    def test_invalid_simulation_selects_nothing(self) -> None:
        frozen = make_statistics(make_size("1", 1), make_size("2", 2))
        for name, simulated, reason in (
                ("draw", self.simulate(ordinary((10, 9), (10, 9), accepted=(1, 0)), frozen),
                 "undefined_draw"),
                ("cost", self.simulate(ordinary((1, 1)), frozen), "negative_synthetic_cost"),
                ("threshold", self.simulate(ordinary(), frozen, h=absent("undefined_draw")),
                 "threshold_missing")):
            with self.subTest(name):
                result = self.select(frozen, simulated)

                self.assertIs(result["exploratory"], True)
                self.assertEqual([row["reasons"] for row in result["sizes"]], [[reason]] * 2)

    def test_simulation_that_did_not_pass_selects_nothing(self) -> None:
        frozen = make_statistics(*self.sizes())
        record = {**simulated_record(frozen, 9, 9), "gate": failed("undefined_draw")}

        self.assertEqual(self.select(frozen, record)["gate"], failed("undefined_draw"))

    def test_dropped_or_replaced_draws_are_refused(self) -> None:
        frozen = make_statistics(*self.sizes())
        record = simulated_record(frozen, 9, 9)
        self.select(frozen, record)

        def changed(change: Callable[[Json], Any]) -> Json:
            result = copy.deepcopy(record)
            change(result)
            return sealed(result)

        first = ("archive", "sizes", 0)
        other = (record["archive"]["sizes"][0]["nested"][0][0][0] + 1) % 10
        for name, value in {
                "dropped draw": changed(lambda item: item["archive"]["sizes"][0]["nested"].pop()),
                "dropped simulation": changed(
                    lambda item: item["archive"]["sizes"][1]["sample"].pop()),
                "replaced index": sealed(replaced(record, (*first, "nested", 0, 0, 0), other)),
                "index outside of the blocks": sealed(
                    replaced(record, (*first, "sample", 0, 0, 0), 99)),
                "negative index": sealed(replaced(record, (*first, "sample", 0, 0, 0), -1)),
                "index as a flag": changed(lambda item: item["archive"]["sizes"][0].update(
                    sample=[[[bool(i) if i < 2 else i for i in stratum] for stratum in draw]
                            for draw in item["archive"]["sizes"][0]["sample"]])),
                "dropped size": changed(lambda item: item["archive"]["sizes"].pop()),
                "dropped block": changed(
                    lambda item: item["archive"]["strata"][0]["block_ids"].pop()),
                "other seed": changed(lambda item: item["archive"].update(seed=8)),
                "other algorithm": changed(lambda item: item["archive"].update(algorithm="x")),
                "other digest": replaced(record, ("archive", "digest"), "0" * 64),
                "fewer draws": simulated_record({**frozen, "draws": 20}, 9, 9),
                "fewer simulations": simulated_record({**frozen, "simulations": 9}, 9, 9),
                "undefined draws with a count": replaced(
                    record, ("sizes", 0, "undefined_draws"), 1),
                "more successes than simulations": replaced(
                    record, ("sizes", 0, "successes"), known(11)),
                "other allocation": replaced(record, ("sizes", 0, "allocation"), {"c1": 11}),
                "missing size": {**record, "sizes": record["sizes"][:1]},
                "unknown size in a passed simulation": replaced(
                    record, ("sizes", 0, "successes"), absent("undefined_draw")),
                "passed with a reason": {**record, "gate": {"passed": True, "reasons": ["x"]}},
                "failed without a reason": {**record, "gate": failed()}}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.select(frozen, value)

    def test_simulation_that_contradicts_itself_is_refused(self) -> None:
        frozen = make_statistics(*self.sizes())
        record = simulated_record(frozen, 9, 9)
        absent_rows = [{**row, "successes": absent("undefined_draw")} for row in record["sizes"]]
        undrawn = [{**row, "successes": absent("threshold_missing"), "undefined_draws": None}
                   for row in record["sizes"]]
        empty = sealed({**record, "archive": {**record["archive"], "sizes": []}})
        costly = [{**row, "successes": absent("budget_exceeded"), "undefined_draws": None}
                  for row in record["sizes"]]
        other_strata = sealed({**empty, "archive": {**empty["archive"], "strata": []}})
        for name, value in {
                "unknown threshold": {**record, "h": absent("minimum_missing")},
                "effect equal to the threshold": {**record, "effect": "1"},
                "effect below the threshold": {**record, "h": known("3.5")},
                "unknown threshold with counts": {**record, "h": absent("gone"),
                                                  "gate": failed("threshold_missing")},
                "low effect with counts": {**record, "effect": "1",
                                           "gate": failed("effect_not_above_threshold")},
                "known threshold as a fault": {**empty, "sizes": undrawn,
                                               "gate": failed("threshold_missing")},
                "sufficient effect as a fault": {**record,
                                                 "gate": failed("effect_not_above_threshold")},
                "equal strata as a fault": {**record, "gate": failed("strata_differ")},
                "other strata without the fault": {**other_strata, "sizes": costly,
                                                   "gate": failed("budget_exceeded")},
                "negative cost with counts": {**record,
                                              "gate": failed("negative_synthetic_cost")},
                "unknown fault": {**record, "gate": failed("weather")},
                "no undefined draw behind the reason": {**record, "sizes": absent_rows,
                                                        "gate": failed("undefined_draw")},
                "more undefined draws than draws": {
                    **record, "gate": failed("undefined_draw"),
                    "sizes": [{**row, "undefined_draws": 401} for row in absent_rows]},
                "count beside an undefined draw": {
                    **record, "gate": failed("undefined_draw"),
                    "sizes": [{**absent_rows[0], "undefined_draws": 1}, record["sizes"][1]]},
                "undefined draw behind another fault": {
                    **record, "gate": failed("negative_synthetic_cost"),
                    "sizes": [{**row, "successes": absent("negative_synthetic_cost"),
                               "undefined_draws": 1} for row in absent_rows]},
                "affordable size without a budget": {**record,
                                                     "gate": failed("budget_exceeded")},
                "costly sizes in a passed simulation": {**empty, "sizes": costly},
                "reason of a size that the gate lacks": {
                    **empty, "gate": failed("negative_synthetic_cost"),
                    "sizes": [{**undrawn[0], "successes": absent("strata_differ")},
                              {**undrawn[1], "successes": absent("negative_synthetic_cost")}]},
                "drawn size without a budget": {
                    **record, "sizes": [record["sizes"][0], {**costly[1], "undefined_draws": 0}]},
                "count with an unknown number of undefined draws": replaced(
                    record, ("sizes", 0, "undefined_draws"), None),
                "count without draws": {**empty, "sizes": [
                    {**row, "undefined_draws": None} for row in record["sizes"]]}}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.select(frozen, value)

    def test_costly_size_beside_an_affordable_one_of_its_cost_is_refused(self) -> None:
        for low, high, valid in (("2", "2", False), ("3", "2", True), ("2", "3", False)):
            frozen = make_statistics(make_size("1", 1, low), make_size("2", 2, high))
            whole = simulated_record(frozen, 9, 9)
            for name, fault in (("drawn", None), ("not drawn", "negative_synthetic_cost")):
                drawn = (dict(whole["sizes"][1]) if fault is None else
                         {**whole["sizes"][1], "successes": absent(fault),
                          "undefined_draws": None})
                archive = {**whole["archive"],
                           "sizes": [] if fault else whole["archive"]["sizes"][1:]}
                record = sealed({**whole, "archive": archive, "sizes": [
                    {**whole["sizes"][0], "successes": absent("budget_exceeded"),
                     "undefined_draws": None}, drawn],
                    "gate": failed(fault) if fault else passed()})
                with self.subTest(name=name, low=low, high=high):
                    if valid:
                        self.assertEqual(self.select(frozen, record)["exploratory"], bool(fault))
                    else:
                        with self.assertRaises(ValueError):
                            self.select(frozen, record)

    def test_every_costly_size_is_above_every_affordable_one(self) -> None:
        # The first letter of a size says whether it is costly or drawn.
        for costs, valid in (({"c1": "1", "c2": "5", "d1": "3"}, False),
                             ({"c1": "3", "d1": "1", "d2": "4"}, False),
                             ({"c1": "4", "c2": "5", "d1": "3"}, True),
                             ({"c1": "3", "d1": "1", "d2": "2"}, True)):
            frozen = make_statistics(*(make_size(name, number, cost) for number, (name, cost)
                                       in enumerate(costs.items(), 1)))
            whole = simulated_record(frozen, *[9] * len(costs))
            rows = [row if row["size_id"].startswith("d") else
                    {**row, "successes": absent("budget_exceeded"), "undefined_draws": None}
                    for row in whole["sizes"]]
            record = sealed({**whole, "sizes": rows, "archive": {
                **whole["archive"], "sizes": [size for size in whole["archive"]["sizes"]
                                              if size["size_id"].startswith("d")]}})
            with self.subTest(costs=costs):
                if valid:
                    self.assertEqual(self.select(frozen, record)["selected"], known("d1"))
                else:
                    with self.assertRaises(ValueError):
                        self.select(frozen, record)

    def test_every_simulated_fault_is_accepted_as_it_is(self) -> None:
        frozen = make_statistics(make_size("1", 1), make_size("2", 2, "5"))
        cases = {
            "all faults": (ordinary((1, 1)), {"h": absent("gone")}),
            "low effect and cost": (ordinary((1, 1)), {"h": known("3")}),
            "undefined": (ordinary((10, 9), (10, 9), accepted=(1, 0)), {}),
            "strata": (bench.make_table({}, minimum={}), {}), "none": (ordinary(), {})}
        for name, (table, options) in cases.items():
            for budget in ("10", "4", "0"):
                for sizes in (frozen, make_statistics(make_size("1", 1, "1"),
                                                      make_size("2", 2, "5"))):
                    with self.subTest(name=name, budget=budget):
                        record = self.simulate(table, sizes, budget=budget, **options)
                        result = self.select(sizes, record)
                        self.assertLessEqual(set(record["gate"]["reasons"]),
                                             set(result["gate"]["reasons"]))

    def test_flag_in_place_of_an_index_is_refused_under_the_right_digest(self) -> None:
        frozen = make_statistics(make_size("2", 2))
        record = simulated_record(frozen, 9)
        nested_draws = record["archive"]["sizes"][0]["nested"]
        nested_draws[0] = [[bool(index) for index in nested_draws[0][0]]]

        with self.assertRaises(ValueError):
            self.select(frozen, record)

    def test_costly_size_cannot_be_left_out(self) -> None:
        frozen = make_statistics(make_size("2", 2), make_size("4", 4, "99"))
        record = self.simulate(ordinary(), frozen)

        with self.assertRaises(ValueError):
            self.select(frozen, {**record, "sizes": record["sizes"][:1]})

    def test_size_without_a_simulation_is_not_selected_with_a_higher_budget(self) -> None:
        frozen = make_statistics(make_size("2", 2, "1"), make_size("4", 4, "5"))
        record = self.simulate(ordinary(), frozen, budget="1")
        result = self.select(frozen, record, budget="10")

        self.assertEqual(record["gate"], passed())
        self.assertEqual([row["reasons"] for row in result["sizes"]],
                         [["power_below_target"], ["budget_exceeded"]])
        self.assertIs(result["exploratory"], True)

    def test_sizes_need_equal_strata_and_an_ascii_name(self) -> None:
        for name, sizes in {
                "strata of a costly size": (
                    make_size("2", 2), make_size("4", {"c1": 2, "c2": 2}, "99")),
                "costly size with a name that no draw can have": (
                    make_size("2", 2), make_size("\u00e9", 4, "99"))}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.simulate(ordinary(), make_statistics(*sizes))

    def test_sizes_must_ascend_and_have_one_name(self) -> None:
        for name, sizes in {
                "descending": (make_size("4", 4), make_size("2", 2)),
                "equal": (make_size("4", 4), make_size("2", 4)),
                "repeated": (make_size("2", 2), make_size("2", 4))}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.simulate(ordinary(), make_statistics(*sizes))


class ThresholdTests(PlanningCase):
    def test_lower_bound_equal_to_the_noise_does_not_pass(self) -> None:
        values = {"noise": known("0.9"), "investment": known("14"), "reserve": "2",
                  "forecast": known(20), "savings": known("1")}
        result = self.threshold(**values, lower=known("0.9"))

        self.assertEqual(result, {
            "noise": known("0.9"), "investment": known("14"), "reserve": "2",
            "forecast": known(20), "h": known("0.9"), "net": known("2"),
            "break_even_volume": known(17), "gate": failed("savings_not_above_threshold")})
        self.assertEqual(self.threshold(**values, lower=known("0.9000000001"))["gate"], passed())
        self.assertEqual(self.threshold(**values, lower=known("0.8999999999"))["gate"],
                         failed("savings_not_above_threshold"))

    def test_investment_and_reserve_are_divided_by_the_volume(self) -> None:
        for volume, h, net, gate in ((10, "1.5", "5", passed()),
                                     (5, "3", "-5", failed("savings_not_above_threshold"))):
            with self.subTest(volume):
                result = self.threshold(forecast=known(volume))

                self.assertEqual((result["h"], result["net"], result["gate"]),
                                 (known(h), known(net), gate))

    def test_threshold_is_exact(self) -> None:
        result = self.threshold(noise=known("0"), investment=known("1"), reserve="0",
                                forecast=known(3), lower=known("0.3333333333333333333333"))

        self.assertEqual(result["h"], known("1/3"))
        self.assertEqual(result["gate"], failed("savings_not_above_threshold"))
        self.assertEqual(self.threshold(noise=known("0"), investment=known("1"), reserve="0",
                                        forecast=known(3), lower=known("1/3"))["net"], known("0"))

    def test_nothing_to_recover_leaves_the_noise(self) -> None:
        result = self.threshold(investment=known("0"), reserve="0", noise=known("0"),
                                lower=known("0"))
        self.assertEqual((result["h"], result["gate"], result["break_even_volume"]),
                         (known("0"), failed("savings_not_above_threshold"), known(1)))
        self.assertEqual(self.threshold(investment=known("0"), reserve="0")["h"], known("1"))

    def test_each_unknown_value_alone_prevents_a_pass(self) -> None:
        gone = absent("gone")
        for name, h, net in (("noise", gone, known("5")), ("investment", gone, gone),
                             ("forecast", gone, gone), ("lower", known("1.5"), gone)):
            with self.subTest(name):
                result = self.threshold(**{name: absent("gone")})

                self.assertEqual(result["gate"], failed("threshold_missing"))
                self.assertEqual((result["h"], result["net"]), (h, net))

    def test_unknown_savings_prevent_a_pass_beside_a_known_lower_bound(self) -> None:
        result = self.threshold(savings=absent("gone"))

        self.assertEqual(result["gate"], failed("threshold_missing"))
        self.assertEqual((result["h"], result["net"], result["break_even_volume"]),
                         (known("1.5"), known("5"), absent("gone")))

    def test_first_unknown_value_gives_the_reason(self) -> None:
        result = self.threshold(noise=absent("a"), investment=absent("b"), forecast=absent("c"),
                                lower=absent("d"), savings=absent("e"))

        self.assertEqual((result["h"], result["net"], result["break_even_volume"]),
                         (absent("a"), absent("b"), absent("b")))
        self.assertEqual(self.threshold(forecast=absent("c"), lower=absent("d"))["net"],
                         absent("c"))

    def test_break_even_volume_is_the_first_with_a_smaller_cost(self) -> None:
        for savings, volume in (("2", 8), ("3", 6), ("5", 4), ("7/3", 7), ("100", 1)):
            with self.subTest(savings):
                result = self.threshold(forecast=absent("forecast_missing"),
                                        savings=known(savings))

                self.assertEqual(result["break_even_volume"], known(volume))
                self.assertLess(Fraction(15, volume), Fraction(savings))
                if volume > 1:
                    self.assertGreaterEqual(Fraction(15, volume - 1), Fraction(savings))
                self.assertEqual(result["gate"], failed("threshold_missing"))

    def test_savings_below_one_have_a_break_even_volume(self) -> None:
        self.assertEqual(self.threshold(savings=known("0.5"))["break_even_volume"], known(31))

    def test_break_even_volume_needs_positive_savings(self) -> None:
        for savings, expected in ((known("0"), absent("savings_not_positive")),
                                  (known("-7/3"), absent("savings_not_positive")),
                                  (absent("no_accepted_results"), absent("no_accepted_results"))):
            with self.subTest(savings):
                self.assertEqual(self.threshold(forecast=absent("forecast_missing"),
                                                savings=savings)["break_even_volume"], expected)

    def test_negative_lower_bound_is_read(self) -> None:
        self.assertEqual(self.threshold(lower=known("-0.25"))["net"], known("-17.5"))
        self.assertEqual(self.threshold(lower=known("-1/3"))["net"], known("-55/3"))

    def test_invalid_values_are_refused(self) -> None:
        for name, values in {
                "noise": ("-1", 1, 1.5, "01", "2/4", "3/1", "1/0", "--1", "", "NaN", True),
                "investment": ("-1", 12, None), "savings": ("--1", "-0", "- 1", "-0/3", 1),
                "lower": (2, "-01", "-2/4", "+1"), "forecast": (0, -1, 1.0, "10", True)}.items():
            for value in values:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    self.threshold(**{name: known(value)})
        for reserve in ("-1", 3, None, known("3")):
            with self.subTest(reserve=reserve), self.assertRaises(ValueError):
                self.threshold(reserve=reserve)


class StressTests(PlanningCase):
    def case(self, result: Json, kind: str) -> Json:
        return next(case for case in result["cases"] if case["kind"] == kind)

    def mixed(self) -> Json:
        """Two cells whose savings are 1 and -5."""
        return bench.make_table(
            {f"b{number}": {"c1": {"A": (1, 1, 10), "C": (1, 1, 9)},
                            "c2": {"A": (1, 1, 20), "C": (1, 1, 25)}} for number in (1, 2)},
            weights={"c1": "9/10", "c2": "1/10"})

    def even(self, gap: Any = 0) -> Json:
        return bench.make_table(
            {f"b{number}": {cell: {"A": (1, 1, 10), "C": (1, 1, 10 - gap)}
                            for cell in ("c1", "c2")} for number in (1, 2)},
            weights={"c1": "9/10", "c2": "1/10"})

    def test_lower_volume_fails_and_keeps_the_booked_investment(self) -> None:
        result = self.stress(adverse(lower_volume=5))
        case = self.case(result, "lower_volume")

        self.assertEqual(result["base"]["threshold"]["h"], known("1.5"))
        self.assertEqual(result["base"]["threshold"]["gate"], passed())
        self.assertEqual(result["base"]["interval"]["value"]["lower"], "2")
        self.assertEqual((case["threshold"]["h"], case["threshold"]["forecast"]),
                         (known("3"), known(5)))
        self.assertEqual(case["threshold"]["gate"], failed("savings_not_above_threshold"))
        self.assertEqual(result["gate"], failed("sensitivity_failed"))
        self.assertEqual(result["investment"], known("12"))
        self.assertEqual(result["broad_claim"], "withheld")

    def test_harmless_cases_pass(self) -> None:
        result = self.stress(adverse())

        self.assertEqual(result["gate"], passed())
        self.assertEqual((result["broad_claim"], result["losing_cells"], result["sign_reversed"],
                          result["missing"]), ("allowed", [], False, []))

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        result = self.stress(adverse())
        part = {"savings", "interval", "noise", "threshold", "cells", "losing_cells",
                "undefined_draws", "undefined_noise_draws"}

        self.assertEqual(set(result), {"base", "cases", "missing", "investment", "losing_cells",
                                       "sign_reversed", "broad_claim", "gate", "archives"})
        self.assertEqual(set(result["base"]), part)
        self.assertEqual([case["kind"] for case in result["cases"]], list(KINDS))
        for case in result["cases"]:
            self.assertEqual(set(case), part | {"kind", "value", "sign_reversed"})

    def test_each_missing_scenario_prevents_a_pass(self) -> None:
        for kind in KINDS:
            with self.subTest(kind):
                result = self.stress([case for case in adverse() if case["kind"] != kind])

                self.assertEqual(result["missing"], [kind])
                self.assertEqual(result["gate"], failed("sensitivity_missing"))
                self.assertEqual(result["broad_claim"], "withheld")
        self.assertEqual(self.stress([])["missing"], list(KINDS))

    def test_failed_and_missing_scenarios_are_both_reported(self) -> None:
        self.assertEqual(self.stress(adverse(lower_volume=5)[:3])["gate"],
                         failed("sensitivity_failed", "sensitivity_missing"))

    def test_rollback_adds_to_the_investment_of_its_case_only(self) -> None:
        result = self.stress(adverse(rollback="5"))

        self.assertEqual(self.case(result, "rollback")["threshold"]["investment"], known("17"))
        self.assertEqual(self.case(result, "rollback")["threshold"]["h"], known("2"))
        self.assertEqual(result["gate"], failed("sensitivity_failed"))
        self.assertEqual(result["investment"], known("12"))
        for kind in KINDS[:3]:
            self.assertEqual(self.case(result, kind)["threshold"]["investment"], known("12"))
        self.assertEqual(self.stress(adverse(rollback="4.99"))["gate"], passed())

    def test_maintenance_is_added_to_every_candidate_assignment(self) -> None:
        table = bench.make_table({f"b{number}": {"c1": {"A": (4, 2, 40), "C": (4, 2, 32)}}
                                  for number in (1, 2)})
        result = self.stress(adverse(added_maintenance="0.5"), table)
        case = self.case(result, "added_maintenance")

        self.assertEqual(result["base"]["savings"], known("4"))
        self.assertEqual(case["savings"], known("3"))
        self.assertEqual(case["interval"]["value"]["lower"], "3")
        self.assertEqual(case["threshold"]["net"], known("15"))

    def test_cache_mix_changes_savings_and_noise(self) -> None:
        noisy = bench.make_table(
            {f"b{number}": {"c1": {"A": (1, 1, 10), "C": (1, 1, 10)},
                            "c2": {"A": (1, 1, 10), "C": (1, 1, 6)}} for number in (1, 2)},
            weights={"c1": "9/10", "c2": "1/10"})
        result = self.stress(adverse(cache_mix={"c1": "0.5", "c2": "0.5"}), self.mixed(), noisy)
        case = self.case(result, "cache_mix")

        self.assertEqual((result["base"]["savings"], result["base"]["noise"]),
                         (known("0.4"), known("0.4")))
        self.assertEqual((case["savings"], case["noise"]), (known("-2"), known("2")))
        self.assertEqual(self.case(result, "rollback")["noise"], known("0.4"))
        self.assertIs(case["sign_reversed"], True)
        self.assertIs(result["sign_reversed"], True)
        self.assertEqual(result["losing_cells"], ["c2"])
        self.assertEqual(result["broad_claim"], "withheld")

    def test_losing_cell_alone_withholds_the_broad_claim(self) -> None:
        result = self.stress(adverse(cache_mix={"c1": "0.89", "c2": "0.11"}), self.mixed(),
                             self.even(), investment=known("0"), reserve="0")

        self.assertEqual(result["gate"], passed())
        self.assertIs(result["sign_reversed"], False)
        self.assertEqual(result["base"]["losing_cells"], ["c2"])
        self.assertEqual(result["base"]["cells"], {"c1": known("1"), "c2": known("-5")})
        self.assertEqual((result["losing_cells"], result["broad_claim"]), (["c2"], "withheld"))

    def test_losing_cell_is_listed_without_any_scenario(self) -> None:
        result = self.stress([], self.mixed(), self.even())

        self.assertEqual((result["losing_cells"], result["cases"]), (["c2"], []))
        self.assertEqual(result["broad_claim"], "withheld")

    def test_cell_that_loses_in_one_case_only_is_listed(self) -> None:
        table = bench.make_table(
            {f"b{number}": {"c1": {"A": (1, 1, 20), "C": (1, 1, 10)},
                            "c2": {"A": (1, 1, 10), "C": (1, 1, 9)}} for number in (1, 2)},
            weights={"c1": "9/10", "c2": "1/10"})
        mix = {"c1": "0.8", "c2": "0.2"}
        result = self.stress(adverse(cache_mix=mix, added_maintenance="2"), table, self.even())

        self.assertEqual(result["gate"], passed())
        self.assertEqual(result["base"]["losing_cells"], [])
        self.assertEqual(self.case(result, "added_maintenance")["losing_cells"], ["c2"])
        self.assertEqual((result["losing_cells"], result["broad_claim"]), (["c2"], "withheld"))
        equal = self.stress(adverse(cache_mix=mix, added_maintenance="1"), table, self.even())
        self.assertEqual((equal["losing_cells"], equal["broad_claim"]), ([], "allowed"))

    def test_cell_without_known_savings_withholds_the_broad_claim(self) -> None:
        table = bench.make_table(
            {f"b{number}": {"c1": {"A": (1, 1, 20), "C": (1, 1, 10)},
                            "c2": {"A": (1, 0, 1), "C": (1, 0, 1)}} for number in (1, 2)},
            weights={"c1": "9/10", "c2": "1/10"})
        result = self.stress(adverse(cache_mix={"c1": "0.8", "c2": "0.2"}), table, self.even())

        self.assertEqual(result["gate"], passed())
        self.assertEqual(result["base"]["cells"]["c2"], absent("no_accepted_results"))
        self.assertEqual((result["losing_cells"], result["broad_claim"]), (["c2"], "withheld"))

    def test_reversed_sign_alone_withholds_the_broad_claim(self) -> None:
        table = ordinary((10, 8), (10, 8))
        result = self.stress(adverse(added_maintenance="2"), table,
                             ordinary((9, 9), (9, 9)), investment=known("0"), reserve="0")
        case = self.case(result, "added_maintenance")

        self.assertEqual((case["savings"], case["losing_cells"]), (known("0"), []))
        self.assertIs(case["sign_reversed"], True)
        self.assertIs(result["sign_reversed"], True)
        self.assertEqual(result["broad_claim"], "withheld")

    def test_unknown_value_makes_every_case_missing(self) -> None:
        for name, options in {
                "investment": {"investment": absent("expense_conflict")},
                "undefined draw": {"table": ordinary((10, 8), (10, 8), accepted=(1, 0))},
                "minimum of the trial": {"table": ordinary((10, 8), (10, 8), minimum={})},
                "minimum of the calibration": {
                    "calibration": ordinary((10, 9), (10, 9), minimum={"c1": 3})}}.items():
            with self.subTest(name):
                result = self.stress(adverse(), **options)

                self.assertEqual({tuple(case["threshold"]["gate"]["reasons"])
                                  for case in result["cases"]}, {("threshold_missing",)})
                self.assertEqual(result["gate"], failed("sensitivity_missing"))
                self.assertEqual(result["broad_claim"], "withheld")

    def test_forecast_is_needed_except_for_the_case_that_replaces_it(self) -> None:
        result = self.stress(adverse(), forecast=absent("forecast_missing"))

        self.assertEqual(self.case(result, "lower_volume")["threshold"]["gate"], passed())
        self.assertEqual(self.case(result, "rollback")["threshold"]["gate"],
                         failed("threshold_missing"))
        self.assertEqual(result["gate"], failed("sensitivity_missing"))

    def test_every_part_equals_the_direct_calls(self) -> None:
        source, compared = random.Random(3), 0
        for number in range(12):
            table = bench.random_table(source)
            calibration = {**bench.random_table(source), "required_arms": ["A", "C"]}
            cells = sorted(table["weights"])
            if sorted(calibration["weights"]) != cells:
                calibration = {**table, "required_arms": ["A", "C"]}
            calibration = {**calibration, "weights": dict(table["weights"])}
            parts = [source.randint(1, 5) for _ in cells]
            mix = {cell: bench.exact_text(Fraction(part, sum(parts)))
                   for cell, part in zip(cells, parts)}
            result = self.stress(adverse(cache_mix=mix, added_maintenance="7/3", rollback="1/7"),
                                 table, calibration, seed=number)
            maintained = copy.deepcopy(table)
            for block in maintained["blocks"]:
                for row in block["rows"]:
                    if row["arm_id"] == "C":
                        row["cost"] = bench.exact_text(
                            Fraction(row["cost"]) + Fraction(7, 3) * row["assigned"])
            inputs = {"base": (table, calibration, "12", 10),
                      "lower_volume": (table, calibration, "12", 9),
                      "added_maintenance": (maintained, calibration, "12", 10),
                      "cache_mix": ({**table, "weights": mix}, {**calibration, "weights": mix},
                                    "12", 10),
                      "rollback": (table, calibration, "85/7", 10)}
            for kind, (trial, pairs, investment, volume) in inputs.items():
                with self.subTest(number=number, kind=kind):
                    part = result["base"] if kind == "base" else self.case(result, kind)
                    estimate = statistics.estimate_savings(trial, control="A", candidate="C",
                                                           seed=number, draws=40)
                    noise = self.calibrate(pairs, seed=number)
                    interval = estimate["interval"]
                    lower = (known(interval["value"]["lower"]) if interval["value"]
                             else interval)
                    compared += interval["value"] is not None

                    self.assertEqual(part["savings"], estimate["savings"])
                    self.assertEqual(part["interval"], interval)
                    self.assertEqual(part["undefined_draws"], estimate["undefined_draws"])
                    self.assertEqual(part["noise"], noise["noise"])
                    self.assertEqual(part["undefined_noise_draws"], noise["undefined_draws"])
                    self.assertEqual(part["cells"], {cell: row["savings"] for cell, row
                                                     in estimate["cells"].items()})
                    self.assertEqual(part["threshold"], self.threshold(
                        noise=noise["noise"], investment=known(investment),
                        forecast=known(volume), savings=estimate["savings"], lower=lower))
                    self.assertEqual(result["archives"], {"interval": estimate["archive"],
                                                          "noise": noise["archive"]})
        self.assertGreater(compared, 20)

    def test_invalid_scenarios_are_refused(self) -> None:
        for name, cases in {
                "repeated": [*adverse(), adverse()[0]],
                "unknown": [*adverse(), {"kind": "weather", "value": "1"}],
                "other field": [{**adverse()[0], "note": "x"}],
                "volume that is not lower": adverse(lower_volume=10),
                "no volume": adverse(lower_volume=0),
                "negative maintenance": adverse(added_maintenance="-1"),
                "negative rollback": adverse(rollback="-1"),
                "mix without a cell": adverse(cache_mix={}),
                "mix with another cell": adverse(cache_mix={"c1": "0.5", "c2": "0.5"}),
                "mix below one": adverse(cache_mix={"c1": "0.9"})}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.stress(cases)

    def test_trial_and_calibration_need_the_same_weights(self) -> None:
        other = {**self.even(), "weights": {"c1": "0.5", "c2": "0.5"}}
        same = {**self.even(), "weights": {"c1": "0.9", "c2": "0.1"}}
        cases = adverse(cache_mix={"c1": "0.5", "c2": "0.5"})

        with self.assertRaises(ValueError):
            self.stress(cases, self.mixed(), other)
        self.stress(cases, self.mixed(), same)


class BinomialTests(PlanningCase):
    def limits(self, events: int, units: int, alpha: str = "0.05") -> tuple[Fraction, Fraction]:
        result = planning.binomial_limits(events, units, alpha)
        return Fraction(result["lower"]), Fraction(result["upper"])

    def test_recorded_limit_without_events(self) -> None:
        result = planning.binomial_limits(0, 20, "0.05")

        self.assertEqual(set(result), {"events", "units", "alpha", "lower", "upper",
                                       "lower_percent", "upper_percent", "gate"})
        self.assertEqual((result["lower"], result["upper_percent"], result["lower_percent"]),
                         ("0", "13.91", "0.00"))
        self.assertTrue(result["upper"].startswith("0.139108"), result["upper"])
        self.assertEqual(result["gate"], passed())

    def test_limits_equal_the_slow_calculation(self) -> None:
        for units in range(1, 8):
            for events in range(units + 1):
                for alpha in ("0.05", "1/40", "0.5", "0.999"):
                    with self.subTest(events=events, units=units, alpha=alpha):
                        self.assertEqual(self.limits(events, units, alpha),
                                         slow_limits(events, units, Fraction(alpha)))
        for events, units in ((3, 30), (15, 30), (29, 30)):
            with self.subTest(events=events, units=units):
                self.assertEqual(self.limits(events, units),
                                 slow_limits(events, units, Fraction(1, 20)))

    def test_limits_of_both_sides_mirror_each_other(self) -> None:
        for events, units in ((0, 5), (2, 9), (9, 9)):
            lower, upper = self.limits(events, units)
            other_lower, other_upper = self.limits(units - events, units)
            self.assertLessEqual(abs(lower - (1 - other_upper)), Fraction(1, 10 ** 12))
            self.assertLessEqual(abs(upper - (1 - other_lower)), Fraction(1, 10 ** 12))

    def test_event_in_every_unit_has_no_upper_limit_below_one(self) -> None:
        result = planning.binomial_limits(4, 4, "0.0625")

        self.assertEqual((result["lower"], result["upper"], result["upper_percent"]),
                         ("0.5", "1", "100.00"))

    def test_no_units_prove_nothing(self) -> None:
        result = planning.binomial_limits(0, 0, "0.05")

        self.assertEqual((result["lower"], result["upper"]), ("0", "1"))
        self.assertEqual(result["gate"], failed("units_missing"))

    def test_invalid_requests_are_refused(self) -> None:
        for arguments in ((1, 0, "0.05"), (3, 2, "0.05"), (-1, 2, "0.05"), (True, 2, "0.05"),
                          (0, 2.0, "0.05"), (0, 2, "0"), (0, 2, "1"), (0, 2, "1.5"),
                          (0, 2, 0.05), (0, 2, "-0.05"), ("0", 2, "0.05")):
            with self.subTest(arguments), self.assertRaises(ValueError):
                planning.binomial_limits(*arguments)

    def test_required_units_are_the_smallest_without_an_event(self) -> None:
        for margin, confidence, units in (("0.01", "0.95", 299), ("0.5", "0.5", 1),
                                          ("0.5", "0.75", 2), ("0.5", "0.76", 3),
                                          ("0.2", "0.95", 14), ("0.99", "0.01", 1)):
            with self.subTest(margin=margin, confidence=confidence):
                row = planning.required_units(
                    [make_safeguard(margin=margin, confidence=confidence)])["safeguards"][0]
                left, alpha = 1 - Fraction(margin), 1 - Fraction(confidence)

                self.assertEqual(row["zero_event_units"], known(units))
                self.assertLessEqual(left ** units, alpha)
                self.assertGreater(left ** (units - 1), alpha)

    def test_required_units_are_corrected_and_never_below_the_frozen_minimum(self) -> None:
        result = planning.required_units([
            make_safeguard("s3", margin="0.5", minimum_units=9),
            make_safeguard("s1", margin="0.5"),
            make_safeguard("s2", margin="0.5", claim="comparative")])

        # Three safeguards leave 1/60 for each and 1/120 for each limit of a comparison.
        self.assertEqual(result, {"gate": passed(), "safeguards": [
            {"safeguard_id": "s1", "alpha": "1/60", "zero_event_units": known(6),
             "minimum_units": 1, "units": known(6)},
            {"safeguard_id": "s2", "alpha": "1/120", "zero_event_units": known(7),
             "minimum_units": 1, "units": known(7)},
            {"safeguard_id": "s3", "alpha": "1/60", "zero_event_units": known(6),
             "minimum_units": 9, "units": known(9)}]})

    def test_no_count_of_units_proves_that_a_harm_never_happens(self) -> None:
        result = planning.required_units([make_safeguard(margin="0")])

        self.assertEqual(result["gate"], failed("margin_zero"))
        self.assertEqual((result["safeguards"][0]["zero_event_units"],
                          result["safeguards"][0]["units"]), (absent("margin_zero"),) * 2)


class PrecisionTests(PlanningCase):
    def reasons(self, observations: list[Json], *safeguards: Json) -> list[str]:
        return self.precision(observations, *safeguards)["gate"]["reasons"]

    def test_twenty_units_without_harm_fail_a_ceiling_of_one_percent(self) -> None:
        result = self.precision(harms(0, 20))

        self.assertEqual(result["gate"], failed("limit_above_margin"))
        row = result["safeguards"][0]
        limit = row.pop("limit")
        self.assertTrue(limit["value"].startswith("0.139108"))
        self.assertEqual(row, {
            "safeguard_id": "safeguard-1", "claim": "absolute", "margin": "0.01",
            "alpha": "0.05", "minimum_units": 1, "units": {"C": 20}, "events": {"C": known(0)},
            "limit_percent": known("13.91"), "gate": failed("limit_above_margin")})

    def test_absolute_ceiling_needs_299_units(self) -> None:
        self.assertEqual(self.precision(harms(0, 299))["gate"], passed())
        self.assertEqual(self.precision(harms(0, 298))["gate"], failed("limit_above_margin"))
        self.assertEqual(self.precision(harms(1, 299))["gate"], failed("limit_above_margin"))

    def test_absolute_limit_is_no_comparative_proof(self) -> None:
        result = self.precision(harms(0, 299) + harms(0, 299, "A"),
                                make_safeguard(margin="0.01", claim="comparative"))

        self.assertEqual(result["gate"], failed("limit_above_margin"))
        self.assertEqual(result["safeguards"][0]["limit_percent"], known("1.23"))
        self.assertEqual(result["safeguards"][0]["alpha"], "0.025")

    def test_comparison_uses_the_limits_of_both_arms(self) -> None:
        observations = harms(2, 30) + harms(20, 30, "A")
        result = self.precision(observations, make_safeguard(margin="0", claim="comparative"))
        upper = slow_limits(2, 30, Fraction(1, 40))[1]
        lower = slow_limits(20, 30, Fraction(1, 40))[0]

        self.assertEqual(Fraction(result["safeguards"][0]["limit"]["value"]), upper - lower)
        self.assertLess(upper, lower)
        self.assertEqual(result["gate"], passed())
        self.assertEqual(self.reasons(harms(20, 30) + harms(2, 30, "A"),
                                      make_safeguard(margin="0.5", claim="comparative")),
                         ["limit_above_margin"])

    def test_compared_limit_equal_to_the_margin_is_within_it(self) -> None:
        observations = harms(1, 30) + harms(1, 30, "A")
        upper, lower = (slow_limits(1, 30, Fraction(1, 40))[side] for side in (1, 0))

        for change, reasons in ((0, []), (Fraction(1, 10 ** 12), ["limit_above_margin"])):
            margin = statistics.amount_text(upper - lower - change)
            with self.subTest(margin):
                self.assertEqual(self.reasons(observations, make_safeguard(
                    margin=margin, claim="comparative")), reasons)

    def test_negative_compared_limit_has_a_negative_label(self) -> None:
        row = self.precision(harms(0, 30) + harms(30, 30, "A"),
                             make_safeguard(claim="comparative"))["safeguards"][0]
        upper, lower = (slow_limits(events, 30, Fraction(1, 40))[side]
                        for events, side in ((0, 1), (30, 0)))

        self.assertEqual(Fraction(row["limit"]["value"]), upper - lower)
        self.assertEqual(row["limit_percent"], known("-76.86"))

    def test_limit_equal_to_the_margin_is_within_it(self) -> None:
        def half(margin: str) -> Json:
            return make_safeguard(margin=margin, confidence="0.9375")

        self.assertEqual(self.precision(harms(0, 4), half("0.5"))["gate"], passed())
        self.assertEqual(self.reasons(harms(0, 4), half("0.4999999999999999")),
                         ["limit_above_margin"])

    def test_no_harm_is_allowed_by_a_margin_of_zero(self) -> None:
        for units in range(1, 13):
            for events in range(units + 1):
                with self.subTest(events=events, units=units):
                    self.assertEqual(self.reasons(harms(events, units),
                                                  make_safeguard(margin="0")),
                                     ["limit_above_margin"])

    def test_probability_itself_is_exact_for_certain_and_other_rates(self) -> None:
        # The gate also compares the shown limit, which would hide a wrong probability.
        for units in range(13):
            for events in range(units + 1):
                for harm in range(6):
                    with self.subTest(events=events, units=units, harm=harm):
                        part, total = planning._tail(events, units, harm, 5)

                        self.assertGreater(total, 0)
                        self.assertEqual(Fraction(part, total),
                                         direct_tail(events, units, Fraction(harm, 5)))

    def test_every_count_of_events_equals_the_direct_sum(self) -> None:
        margins = ("0", "0.000000000001", "0.05", "0.5", "0.7", "0.999999999999")
        for units in range(1, 31):
            for events in range(units + 1):
                # One call judges all margins, and each of them keeps an error of 0.05.
                result = self.precision(
                    [{**row, "safeguard_id": f"s{number}"} for row in harms(events, units)
                     for number in range(len(margins))],
                    *(make_safeguard(f"s{number}", margin=margin, confidence="0.7")
                      for number, margin in enumerate(margins)))
                for margin, row in zip(margins, result["safeguards"], strict=True):
                    with self.subTest(events=events, units=units, margin=margin):
                        within = direct_tail(events, units, Fraction(margin)) <= Fraction(1, 20)

                        self.assertEqual(row["alpha"], "0.05")
                        self.assertIs(row["gate"]["passed"], within)
                        self.assertIs(Fraction(row["limit"]["value"]) <= Fraction(margin), within)

    def test_comparison_holds_for_every_count_of_events(self) -> None:
        for units in (1, 2, 5, 9):
            limits = [slow_limits(events, units, Fraction(1, 40)) for events in range(units + 1)]
            for events in range(units + 1):
                for control in range(units + 1):
                    limit = limits[events][1] - limits[control][0]
                    for margin in ("0", "0.3", "0.999999999999"):
                        with self.subTest(events=events, control=control, units=units):
                            row = self.precision(
                                harms(events, units) + harms(control, units, "A"),
                                make_safeguard(margin=margin, claim="comparative"))
                            shown = row["safeguards"][0]["limit"]["value"]
                            self.assertEqual(Fraction(shown), limit)
                            self.assertIs(row["gate"]["passed"], limit <= Fraction(margin))

    def test_limit_that_is_shown_above_the_margin_never_passes(self) -> None:
        # The exact limit is 0.2, which is no step of the grid and is rounded up.
        row = self.precision(harms(0, 1), make_safeguard(margin="0.2", confidence="0.2"))
        self.assertGreater(Fraction(row["safeguards"][0]["limit"]["value"]), Fraction(1, 5))
        self.assertEqual(row["gate"], failed("limit_above_margin"))

    def test_required_units_without_an_event_are_always_proven(self) -> None:
        for margin in ("0.01", "0.013", "0.2", "0.5", "0.9"):
            for confidence in ("0.2", "0.36", "0.95", "0.999"):
                for claim in ("absolute", "comparative"):
                    safeguard = make_safeguard(margin=margin, confidence=confidence, claim=claim)
                    units = planning.required_units([safeguard])["safeguards"][0]["units"]["value"]
                    with self.subTest(margin=margin, confidence=confidence, claim=claim):
                        for count, within in ((units, True), (units - 1, False)):
                            if count:
                                result = self.precision(harms(0, count) + harms(0, count, "A"),
                                                        safeguard)
                                self.assertIs(result["gate"]["passed"], within)

    def test_several_safeguards_share_the_error(self) -> None:
        pair = [make_safeguard("s1", margin="0.01"), make_safeguard("s2", margin="0.9")]

        for units, gate in ((299, failed("limit_above_margin")),
                            (367, failed("limit_above_margin")), (368, passed())):
            with self.subTest(units):
                observations = (harms(0, units, safeguard_id="s1")
                                + harms(0, units, safeguard_id="s2"))
                result = self.precision(observations, *pair)
                self.assertEqual(result["gate"], gate)
                self.assertEqual([row["alpha"] for row in result["safeguards"]], ["0.025"] * 2)

    def test_one_failed_safeguard_is_not_hidden_by_another(self) -> None:
        pair = [make_safeguard("s1", margin="0.5"), make_safeguard("s2", margin="0.5")]
        observations = harms(0, 20, safeguard_id="s1") + harms(20, 20, safeguard_id="s2")

        for safeguards in (pair, pair[::-1]):
            result = self.precision(observations, *safeguards)
            self.assertEqual(result["gate"], failed("limit_above_margin"))
            self.assertEqual([(row["safeguard_id"], row["gate"]["passed"])
                              for row in result["safeguards"]], [("s1", True), ("s2", False)])

    def test_several_events_in_one_block_count_once(self) -> None:
        observations = [{**row, "events": known(3)} for row in harms(1, 1)] * 5 + harms(1, 20)
        row = self.precision(observations)["safeguards"][0]

        self.assertEqual((row["units"], row["events"]), ({"C": 20}, {"C": known(1)}))

    def test_repeated_sessions_of_one_block_add_no_unit(self) -> None:
        row = self.precision(harms(0, 1) * 400)["safeguards"][0]

        self.assertEqual(row["units"], {"C": 1})
        self.assertEqual(row["gate"], failed("limit_above_margin"))

    def test_fewer_units_than_the_frozen_minimum_prove_nothing(self) -> None:
        for minimum, gate in ((299, passed()), (300, failed("units_below_minimum"))):
            with self.subTest(minimum):
                self.assertEqual(self.precision(harms(0, 299), make_safeguard(
                    margin="0.01", minimum_units=minimum))["gate"], gate)

    def test_minimum_holds_for_each_compared_arm(self) -> None:
        comparative = make_safeguard(claim="comparative", minimum_units=4)

        for units, control_units in ((3, 5), (5, 3)):
            with self.subTest(units):
                self.assertEqual(
                    self.reasons(harms(0, units) + harms(0, control_units, "A"), comparative),
                    ["units_below_minimum", "units_differ"])

    def test_unknown_event_is_no_absence_of_harm(self) -> None:
        for changed in (0, 298):
            observations = harms(0, 299)
            observations[changed] = {**observations[changed], "events": absent("not_observed")}
            row = self.precision(observations)["safeguards"][0]

            self.assertEqual(row["gate"], failed("event_unknown"))
            self.assertEqual((row["limit"], row["events"]),
                             (absent("event_unknown"), {"C": absent("event_unknown")}))
        unknown = [{**row, "events": absent("not_observed")} for row in harms(0, 1)]
        self.assertEqual(self.reasons(harms(1, 299) + unknown), ["event_unknown"])

    def test_safeguard_without_units_is_not_proven(self) -> None:
        result = self.precision([])

        self.assertEqual(result["gate"], failed("units_missing"))
        self.assertEqual(result["safeguards"][0]["limit"], absent("units_missing"))
        comparative = make_safeguard(margin="0.5", claim="comparative")
        for arm in ("A", "C"):
            self.assertEqual(self.reasons(harms(0, 50, arm), comparative), ["units_missing"])
        self.assertEqual(self.reasons(harms(0, 50, "A")), ["units_missing"])

    def test_compared_arms_need_the_same_blocks(self) -> None:
        comparative = make_safeguard(margin="0.5", claim="comparative")

        self.assertEqual(self.reasons(harms(0, 30) + harms(0, 30, "A"), comparative), [])
        self.assertEqual(self.reasons(harms(0, 30) + harms(0, 31, "A"), comparative),
                         ["units_differ"])
        self.assertEqual(self.reasons(harms(0, 31) + harms(0, 30, "A"), comparative),
                         ["units_differ"])

    def test_every_reason_is_reported(self) -> None:
        self.assertEqual(self.reasons(
            harms(0, 2) + harms(0, 3, "A"),
            make_safeguard(margin="0.1", claim="comparative", minimum_units=4)),
            ["limit_above_margin", "units_below_minimum", "units_differ"])

    def test_harm_of_another_arm_does_not_enter_an_absolute_claim(self) -> None:
        row = self.precision(harms(0, 299) + harms(9, 9, "B") + harms(9, 9, "A"))["safeguards"][0]

        self.assertEqual((row["units"], row["gate"]), ({"C": 299}, passed()))

    def test_another_method_of_proof_is_refused(self) -> None:
        for field, value in (("multiplicity", "none"), ("multiplicity", "holm"),
                             ("look", "sequential"), ("interval_method", "bootstrap"),
                             ("interval_method", None), ("minimum_units", 0),
                             ("minimum_units", None), ("minimum_units", True),
                             ("claim", "relative"), ("margin", "1"), ("margin", "-0.1"),
                             ("confidence", "1"), ("confidence", "0"), ("hard", 1),
                             ("safeguard_id", ""), ("follow_up_ms", 0)):
            safeguard = make_safeguard(**{field: value})
            frozen = make_statistics(make_size("20", 20))
            for name, call in {
                    "units": lambda: planning.required_units([safeguard]),
                    "precision": lambda: self.precision(harms(0, 20), safeguard),
                    "selection": lambda: self.select(frozen, simulated_record(frozen, 9),
                                                     safeguards=[safeguard])}.items():
                with self.subTest(field=field, value=value, call=name), \
                        self.assertRaises(ValueError):
                    call()

    def test_missing_part_of_the_method_is_refused(self) -> None:
        for field in ("multiplicity", "look", "interval_method", "minimum_units"):
            safeguard = make_safeguard()
            del safeguard[field]
            with self.subTest(field), self.assertRaises(ValueError):
                planning.required_units([safeguard])

    def test_invalid_records_are_refused(self) -> None:
        row = harms(0, 1)[0]
        for name, call in {
                "no safeguard": lambda: planning.check_precision([], [], control="A",
                                                                 candidate="C"),
                "repeated safeguard": lambda: self.precision([], make_safeguard(),
                                                             make_safeguard()),
                "unknown safeguard": lambda: self.precision([{**row, "safeguard_id": "other"}]),
                "other field": lambda: self.precision([{**row, "note": "x"}]),
                "negative events": lambda: self.precision([{**row, "events": known(-1)}]),
                "flag as a count": lambda: self.precision([{**row, "events": known(True)}]),
                "one arm": lambda: planning.check_precision(
                    [make_safeguard()], [row], control="C", candidate="C")}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                call()


class RealizedNetTests(PlanningCase):
    def assert_withheld(self, result: Json, *reasons: str) -> None:
        self.assertEqual(result, {
            "basis": "billed", "unit": "USD", "credited": absent(reasons[0]),
            "charged": absent(reasons[0]), "net": absent(reasons[0]), "effect_ids": [],
            "expense_ids": [], "gate": failed(*reasons)})

    def test_recorded_example(self) -> None:
        self.assertEqual(self.realized(recorded_entries()), {
            "basis": "billed", "unit": "USD", "credited": known("25/3"), "charged": known("5"),
            "net": known("10/3"), "effect_ids": ["effect-b1", "effect-b2"],
            "expense_ids": ["x1", "x2"], "gate": passed()})

    def each_reason(self) -> dict[str, list[Json]]:
        entries = recorded_entries()
        return {
            "no_entries": [],
            "entry_repeated": [*entries, make_entry("x1", "recurring", "2")],
            "forecast_refused": [*entries, make_entry("f1", "forecast", "9")],
            "reserve_refused": [*entries, make_entry("r1", "unused_reserve", "9")],
            "basis_mismatch": [*entries, make_entry("x3", "recurring", "1", basis="list_price")],
            "amount_unknown": [*entries, make_entry("x3", "recurring", None)],
            "evidence_missing": [*entries, make_entry("x3", "recurring", "1",
                                                      evidence_digest=None)],
            "effect_overlap": [*entries, make_entry("b3", "avoided_cost", "1",
                                                    effect_ids=["effect-b1"])],
            "expense_missing": [*entries, make_entry("b3", "avoided_cost", "1",
                                                     expense_ids=["x9"])]}

    def test_each_reason_alone_withholds_every_amount(self) -> None:
        self.assertEqual(tuple(self.each_reason()), REALIZED_REASONS)
        for reason, entries in self.each_reason().items():
            for order in (entries, entries[::-1]):
                with self.subTest(reason):
                    self.assert_withheld(self.realized(order), reason)

    def test_two_reasons_give_the_first_in_the_amounts_and_both_in_the_gate(self) -> None:
        cases = list(self.each_reason().items())[1:]
        for number, (first, entries) in enumerate(cases):
            for second, others in cases[number + 1:]:
                extra = {**others[-1], "entry_id": f"other-{others[-1]['entry_id']}"}
                for order in ([*entries, extra], [extra, *entries]):
                    with self.subTest(first=first, second=second):
                        self.assert_withheld(self.realized(order), first, second)

    def test_another_unit_is_another_basis(self) -> None:
        self.assert_withheld(self.realized([make_entry("x1", "recurring", "1", unit="EUR")]),
                             "basis_mismatch")

    def test_unknown_amount_of_every_kind_withholds_the_net(self) -> None:
        for kind in ("avoided_cost", "recurring", "one_time", "unresolved"):
            with self.subTest(kind):
                self.assert_withheld(self.realized([*recorded_entries(),
                                                    make_entry("n1", kind, None)]),
                                     "amount_unknown")

    def test_missing_evidence_of_every_kind_withholds_the_net(self) -> None:
        for kind in ("avoided_cost", "recurring", "one_time", "unresolved"):
            with self.subTest(kind):
                self.assert_withheld(self.realized([*recorded_entries(), make_entry(
                    "n1", kind, "0", evidence_digest=None)]), "evidence_missing")

    def test_verified_zero_is_a_known_amount(self) -> None:
        result = self.realized([make_entry("b1", "avoided_cost", "0", expense_ids=["x1"]),
                                make_entry("x1", "recurring", "0")])

        self.assertEqual((result["credited"], result["charged"], result["net"]),
                         (known("0"),) * 3)
        self.assertEqual((result["effect_ids"], result["expense_ids"]), (["effect-b1"], ["x1"]))
        self.assertEqual(result["gate"], passed())

    def test_every_charge_counts_in_full(self) -> None:
        for kind in ("recurring", "one_time", "unresolved"):
            with self.subTest(kind):
                result = self.realized([make_entry("b1", "avoided_cost", "1"),
                                        make_entry("x1", kind, "3.5")])

                self.assertEqual((result["charged"], result["net"]), (known("3.5"),
                                                                      known("-2.5")))
                self.assertEqual(result["expense_ids"], ["x1"])

    def test_kind_without_an_entry_is_zero(self) -> None:
        self.assertEqual(self.realized([make_entry("x1", "one_time", "3")])["net"], known("-3"))
        self.assertEqual(self.realized([make_entry("b1", "avoided_cost", "3")])["charged"],
                         known("0"))

    def test_expense_that_is_only_a_benefit_is_missing(self) -> None:
        self.assert_withheld(self.realized([
            make_entry("b1", "avoided_cost", "1", expense_ids=["b2"]),
            make_entry("b2", "avoided_cost", "1")]), "expense_missing")

    def test_expense_named_by_two_benefits_is_charged_once(self) -> None:
        result = self.realized([make_entry("b1", "avoided_cost", "4", expense_ids=["x1"]),
                                make_entry("b2", "avoided_cost", "4", expense_ids=["x1"]),
                                make_entry("x1", "one_time", "3")])

        self.assertEqual(result["net"], known("5"))

    def test_malformed_entries_are_refused(self) -> None:
        good = make_entry("b1", "avoided_cost", "1")
        for name, entry in {
                "unknown kind": {**good, "kind": "saving"},
                "other field": {**good, "note": "x"},
                "benefit without an effect": {**good, "effect_ids": []},
                "repeated effect in one entry": {**good, "effect_ids": ["e1", "e1"]},
                "charge with an effect": make_entry("x1", "recurring", "1", effect_ids=["e1"]),
                "charge with an expense": make_entry("x1", "recurring", "1", expense_ids=["x2"]),
                "forecast with an effect": make_entry("f", "forecast", "1", effect_ids=["e1"]),
                "negative amount": make_entry("x1", "recurring", "-1"),
                "number": {**good, "amount": known(1)},
                "unreduced fraction": make_entry("x1", "recurring", "2/4"),
                "plain amount": {**good, "amount": "1"},
                "short digest": {**good, "evidence_digest": "e"}}.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.realized([entry])


class ContractTests(PlanningCase):
    def calls(self) -> dict[str, tuple[Callable[..., Any], Json]]:
        """Name one valid call of every function by its keyword arguments."""
        frozen = make_statistics(make_size("2", 2), draws=3, simulations=2)
        pair = {"first": "A", "second": "C"}
        return {
            "calibrate": (planning.calibrate, {"table": ordinary(), **pair, "seed": 7,
                                               "draws": 3}),
            "simulate_sizes": (planning.simulate_sizes, {
                "table": ordinary(), "frozen": frozen, **pair, "effect": "3", "h": known("1"),
                "budget": "10"}),
            "select_size": (planning.select_size, {
                "frozen": frozen, "simulated": simulated_record(frozen, 2), "budget": "10",
                "minimum_blocks": {"c1": 1}, "safeguards": [make_safeguard()]}),
            "threshold": (planning.threshold, {
                "noise": known("1"), "investment": known("12"), "reserve": "3",
                "forecast": known(10), "savings": known("2"), "lower": known("2")}),
            "stress": (planning.stress, {
                "table": ordinary((10, 8), (10, 8)), "calibration": ordinary((10, 9), (10, 9)),
                "adverse": adverse(), "control": "A", "candidate": "C", **pair, "seed": 7,
                "draws": 3, "investment": known("12"), "reserve": "3", "forecast": known(10)}),
            "binomial_limits": (planning.binomial_limits,
                                {"events": 0, "units": 3, "alpha": "0.05"}),
            "required_units": (planning.required_units, {"safeguards": [make_safeguard()]}),
            "check_precision": (planning.check_precision, {
                "safeguards": [make_safeguard(), make_safeguard("s2", claim="comparative")],
                "observations": harms(0, 3) + harms(0, 3, "A", "s2") + harms(0, 3, "C", "s2"),
                "control": "A", "candidate": "C"}),
            "realized_net": (planning.realized_net, {"entries": recorded_entries(),
                                                     "basis": "billed", "unit": "USD"})}

    def test_every_result_has_a_gate_and_is_canonical(self) -> None:
        for name, (function, arguments) in self.calls().items():
            with self.subTest(name):
                result = function(**arguments)

                self.assertEqual(set(result["gate"]), {"passed", "reasons"})
                self.assertIs(type(result["gate"]["passed"]), bool)
                self.assertEqual(result["gate"]["passed"], not result["gate"]["reasons"])
                self.assertEqual(json.loads(canonical(result)), result)
                self.assertFalse(any(isinstance(part, float) for part in bench.scalars(result)))

    def test_inputs_stay_unchanged_and_share_no_part_with_the_result(self) -> None:
        for name, (function, arguments) in self.calls().items():
            with self.subTest(name):
                before = copy.deepcopy(arguments)
                result = function(**arguments)

                self.assertEqual(arguments, before)
                self.assertEqual(containers(result) & containers(arguments), set())

    def test_equal_inputs_in_any_order_give_equal_bytes(self) -> None:
        source = random.Random(1)
        # The order of sizes and of recorded draws has a meaning.
        ordered = {"sizes", "archive"}

        def mix(value: Any, name: str = "") -> Any:
            if name in ordered:
                return value
            if isinstance(value, dict):
                items = [(key, mix(item, key)) for key, item in value.items()]
                source.shuffle(items)
                return dict(items)
            if isinstance(value, list):
                items = [mix(item) for item in value]
                source.shuffle(items)
                return items
            return value

        for name, (function, arguments) in self.calls().items():
            expected = json.dumps(function(**arguments), sort_keys=True)
            for number in range(5):
                with self.subTest(name=name, number=number):
                    self.assertEqual(json.dumps(function(**mix(arguments)), sort_keys=True),
                                     expected)

    def test_strange_values_raise_only_a_value_error(self) -> None:
        for name, (function, arguments) in self.calls().items():
            for path in paths_of(arguments):
                if not path:
                    continue
                for value in strange_values():
                    with self.subTest(name=name, path=path, value=type(value).__name__):
                        try:
                            result = function(**replaced(arguments, path, value))
                        except ValueError:
                            continue
                        canonical(result)

    def test_strange_containers_are_refused(self) -> None:
        for name, (function, arguments) in self.calls().items():
            for path in paths_of(arguments):
                part = arguments
                for key in path:
                    part = part[key]
                if not path or not isinstance(part, (dict, list)):
                    continue
                for value in (tuple(part), set(map(str, part)), iter(part), None, "a", 7):
                    with self.subTest(name=name, path=path, value=type(value).__name__), \
                            self.assertRaises(ValueError):
                        function(**replaced(arguments, path, value))

    def test_unknown_field_of_any_record_is_refused(self) -> None:
        # The keys of these mappings are IDs, and another ID is checked elsewhere.
        named = {"weights", "minimum_blocks", "allocation", "cache_mix", "value"}
        for name, (function, arguments) in self.calls().items():
            for path in paths_of(arguments):
                part: Any = arguments
                for key in path:
                    part = part[key]
                if not path or not isinstance(part, dict) or path[-1] in named:
                    continue
                with self.subTest(name=name, path=path), self.assertRaises(ValueError):
                    function(**replaced(arguments, path, {**part, "note": "x"}))


if __name__ == "__main__":
    unittest.main()
