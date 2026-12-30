"""Weighted prices, absolute savings and a seeded bootstrap of whole matched blocks.

The transform is pure. It opens no file and uses no clock, network or random generator.
Every amount is an exact fraction. Nothing is rounded, and no draw is replaced or left out:
one undefined draw withholds the interval and is counted.

A table does not say which basis or unit its costs have, and roles are given by the caller.
A digest proves equal bytes and never who wrote them.

Nested simulation uses `compact`, `draw_indices` and `draw_prices`. `draw_prices` returns the
numerator and the denominator of the price of every required arm in one draw, in ascending
order of the arm IDs, or None if one of them is undefined. It runs once for each draw and does
not check index ranges or index types: an index at or above the number of blocks raises
IndexError, a negative one silently counts from the end, and one that is no integer raises
TypeError or counts as 0 or 1 if it is a boolean. Pass only indices that `draw_indices`
returned, or such indices looked up in each other.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
import hashlib
import math
from pathlib import Path
import re
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
Draw = Sequence[Sequence[int]]
Ratio = tuple[int, int]

ALGORITHM = "sha256-first-8-bytes-big-endian-modulo"
LEVEL = "0.95"
_LOWER, _UPPER = Fraction(1, 40), Fraction(39, 40)
_STREAM = re.compile(r"(?:interval|noise|(?:sample|nested):[!-~]+)\Z")
_TABLE_FIELDS = {"schema_version", "kind", "arms", "required_arms", "weights",
                 "minimum_blocks", "blocks"}
_BLOCK_FIELDS = {"block_id", "stratum_id", "rows"}
_ROW_FIELDS = {"arm_id", "cell_id", "assigned", "accepted", "cost"}


def amount_text(value: Fraction | int) -> str:
    """Write an exact amount as a finite decimal, else as a reduced fraction."""
    if isinstance(value, bool) or not isinstance(value, (Fraction, int)):
        raise ValueError("an amount must be an exact fraction or integer")
    text = outcomes._ratio_text(abs(value), 1)
    return f"-{text}" if value < 0 else text


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _amount(value: Any) -> Fraction:
    """Read a canonical nonnegative decimal or a reduced fraction."""
    if isinstance(value, str) and "/" in value:
        amount = outcomes._comparison_amount(value)
        _require(amount.denominator > 1 and value == f"{amount.numerator}/{amount.denominator}",
                 "a fraction must be reduced")
        return amount
    return outcomes._comparison_amount(contract.validate_decimal(value))


def _fields(value: Any, names: set[str]) -> None:
    _require(isinstance(value, dict) and set(value) == names, "invalid fields")


def _count(value: Any, least: int = 0) -> None:
    _require(type(value) is int and value >= least, "invalid count")


def _identifiers(values: Any) -> None:
    _require(isinstance(values, list) and bool(values), "a list of IDs is empty or missing")
    _require(all(isinstance(value, str) and value for value in values), "invalid ID")
    _require(len(set(values)) == len(values), "an ID is repeated")


def _check_row(row: Any, arms: Iterable[str], cells: Iterable[str]) -> None:
    _fields(row, _ROW_FIELDS)
    _require(isinstance(row["arm_id"], str) and row["arm_id"] in arms, "unknown arm")
    _require(isinstance(row["cell_id"], str) and row["cell_id"] in cells, "unknown cell")
    _count(row["assigned"])
    _count(row["accepted"])
    _require(row["accepted"] <= row["assigned"], "more results accepted than assigned")
    cost = _amount(row["cost"])
    _require(row["assigned"] > 0 or not cost, "a cost needs an assignment")


def _check_block(block: Any, arms: Iterable[str], cells: Iterable[str]) -> None:
    _fields(block, _BLOCK_FIELDS)
    _require(isinstance(block["rows"], list) and bool(block["rows"]), "a block has no rows")
    for row in block["rows"]:
        _check_row(row, arms, cells)
    keys = {(row["arm_id"], row["cell_id"]) for row in block["rows"]}
    _require(len(keys) == len(block["rows"]), "a row is repeated")
    _require(block["stratum_id"] == "+".join(sorted({cell for _, cell in keys})),
             "the stratum differs from the cells of the block")


def validate_table(table: Any) -> Json:
    """Return a valid table unchanged, else raise ValueError."""
    _fields(table, _TABLE_FIELDS)
    _require(type(table["schema_version"]) is int and table["schema_version"] == 1
             and table["kind"] == "economics_table", "unsupported table")
    _identifiers(table["arms"])
    _identifiers(table["required_arms"])
    _require(set(table["required_arms"]) <= set(table["arms"]), "unknown required arm")
    weights, minimum = table["weights"], table["minimum_blocks"]
    _require(isinstance(weights, dict) and isinstance(minimum, dict), "invalid mapping")
    _identifiers(list(weights))
    _require(not any("+" in cell for cell in weights), "a cell ID must not contain a plus sign")
    amounts = [_amount(weight) for weight in weights.values()]
    _require(all(amounts) and sum(amounts) == 1, "weights must be positive and sum to one")
    _require(all(isinstance(key, str) and key for key in minimum), "invalid stratum ID")
    for value in minimum.values():
        _count(value, 1)
    _require(isinstance(table["blocks"], list), "invalid blocks")
    for block in table["blocks"]:
        _check_block(block, table["arms"], weights)
    if table["blocks"]:
        _identifiers([block["block_id"] for block in table["blocks"]])
    return table


def _check_strata(blocks: Any) -> None:
    _require(isinstance(blocks, Mapping), "the strata must be a mapping")
    _require(all(isinstance(stratum, str) and stratum for stratum in blocks), "invalid stratum ID")
    for value in blocks.values():
        _count(value, 1)


def _index(message: str, size: int) -> int:
    return int.from_bytes(hashlib.sha256(message.encode("ascii")).digest()[:8], "big") % size


def draw_indices(seed: int, stream: str, sources: Mapping[str, int], draws: int,
                 taken: Mapping[str, int] | None = None) -> list[list[list[int]]]:
    """Return the source positions by draw, stratum in ascending ID order and position.

    `sources` has the number of source blocks of each stratum. Each draw takes the same
    number of blocks, or the number in `taken`.
    """
    _count(seed)
    _count(draws, 1)
    _require(isinstance(stream, str) and _STREAM.match(stream) is not None, "unknown stream")
    taken = sources if taken is None else taken
    for blocks in (sources, taken):
        _check_strata(blocks)
    _require(set(taken) == set(sources), "the strata differ")
    return [[[_index(f"{seed}:{stream}:{number}:{draw}:{position}", sources[stratum])
              for position in range(taken[stratum])]
             for number, stratum in enumerate(sorted(sources))]
            for draw in range(1, draws + 1)]


def _strata(table: Json) -> dict[str, list[Json]]:
    strata: dict[str, list[Json]] = {}
    for block in sorted(table["blocks"], key=lambda item: item["block_id"]):
        strata.setdefault(block["stratum_id"], []).append(block)
    return dict(sorted(strata.items()))


def _scaled(table: Json, arms: list[str], weights: Mapping[str, Fraction]) -> Json:
    """Scale costs and weights to integers once, and order every ID."""
    cells = sorted(weights)
    costs = [_amount(row["cost"]) for block in table["blocks"] for row in block["rows"]]
    cost_scale = math.lcm(1, *(cost.denominator for cost in costs))
    weight_scale = math.lcm(*(weight.denominator for weight in weights.values()))

    def flat(block: Json) -> list[int]:
        rows = {(row["arm_id"], row["cell_id"]): row for row in block["rows"]}
        values: list[int] = []
        for arm in arms:
            for cell in cells:
                row = rows.get((arm, cell))
                values += (0, 0, 0) if row is None else (
                    row["assigned"], row["accepted"], int(_amount(row["cost"]) * cost_scale))
        return values

    return {"arms": arms, "cells": cells,
            "weights": [int(weights[cell] * weight_scale) for cell in cells],
            "weight_scale": weight_scale, "cost_scale": cost_scale,
            "strata": [{"stratum_id": stratum, "block_ids": [b["block_id"] for b in blocks],
                        "rows": [flat(block) for block in blocks]}
                       for stratum, blocks in _strata(table).items()]}


def _weights(table: Json) -> dict[str, Fraction]:
    return {cell: _amount(weight) for cell, weight in table["weights"].items()}


def compact(table: Json) -> Json:
    """Return the ordered integer rows of the required arms.

    A row has `assigned`, `accepted` and the scaled cost for each arm and in it each cell.
    """
    validate_table(table)
    return _scaled(table, sorted(table["required_arms"]), _weights(table))


def _price(sums: Sequence[int], start: int, scaled: Json) -> Ratio | str:
    """Return numerator and denominator of one arm, or the reason why there are none."""
    weights = scaled["weights"]
    part = sums[start:start + 3 * len(weights)]
    assigned = part[0::3]
    if not all(assigned):
        return "cell_unassigned"
    whole = math.prod(assigned)
    factors = [weight * (whole // count) for weight, count in zip(weights, assigned)]
    accepted = sum(map(int.__mul__, factors, part[1::3]))
    if not accepted:
        return "no_accepted_results"
    return sum(map(int.__mul__, factors, part[2::3])), accepted * scaled["cost_scale"]


def _prices(rows: Iterable[Sequence[int]], scaled: Json) -> list[Ratio | str]:
    width = 3 * len(scaled["cells"])
    sums = [sum(column) for column in zip(*rows)] or [0] * (width * len(scaled["arms"]))
    return [_price(sums, start, scaled) for start in range(0, len(sums), width)]


def draw_prices(compacted: Json, draw: Draw) -> list[list[int]] | None:
    """Return numerator and denominator of every price in one draw, or None if undefined.

    The ranges and types of the indices are not checked.
    """
    prices = _prices((stratum["rows"][index] for stratum, positions
                      in zip(compacted["strata"], draw, strict=True)
                      for index in positions), compacted)
    if any(isinstance(price, str) for price in prices):
        return None
    return [list(price) for price in prices]


def _exact(price: Ratio | str) -> Fraction | str:
    return price if isinstance(price, str) else Fraction(*price)


def _observed(amount: Fraction | str) -> Json:
    """Return an observation of an exact amount, or of the reason why there is none."""
    if isinstance(amount, str):
        return {"value": None, "reason": amount}
    return {"value": amount_text(amount), "reason": None}


def arm_price(table: Json, arm_id: str, multiplicities: Mapping[str, int] | None = None) -> Json:
    """Return the price of one accepted result for the given multiplicity of every block."""
    validate_table(table)
    _require(isinstance(arm_id, str) and arm_id in table["arms"], "unknown arm")
    scaled = _scaled(table, [arm_id], _weights(table))
    names = [name for stratum in scaled["strata"] for name in stratum["block_ids"]]
    rows = [row for stratum in scaled["strata"] for row in stratum["rows"]]
    counts = dict.fromkeys(names, 1) if multiplicities is None else multiplicities
    _require(isinstance(counts, Mapping) and set(counts) == set(names), "the blocks differ")
    for count in counts.values():
        _count(count)
    weighted = [[counts[name] * value for value in row] for name, row in zip(names, rows)]
    return _observed(_exact(_prices(weighted, scaled)[0]))


def _estimates(table: Json, weights: Mapping[str, Fraction]) -> dict[str, Fraction | str]:
    arms = sorted(table["arms"])
    scaled = _scaled(table, arms, weights)
    rows = [row for stratum in scaled["strata"] for row in stratum["rows"]]
    return dict(zip(arms, map(_exact, _prices(rows, scaled))))


def _difference(first: Fraction | str, second: Fraction | str) -> Json:
    if isinstance(first, str):
        return _observed(first)
    return _observed(second if isinstance(second, str) else first - second)


def _cells(table: Json, control: str, candidate: str) -> Json:
    result = {}
    for cell in sorted(table["weights"]):
        part = {**table, "blocks": [
            {**block, "rows": [row for row in block["rows"] if row["cell_id"] == cell]}
            for block in table["blocks"]]}
        prices = _estimates(part, {cell: Fraction(1)})
        result[cell] = {"prices": {arm: _observed(price) for arm, price in prices.items()},
                        "savings": _difference(prices[control], prices[candidate])}
    return result


def _leave_one_out(table: Json, control: str, candidate: str) -> Json:
    def rank(block: Json) -> tuple[Fraction, str]:
        return -sum((_amount(row["cost"]) for row in block["rows"]
                     if row["arm_id"] in table["required_arms"]), Fraction(0)), block["block_id"]

    left = min(table["blocks"], key=rank, default=None)
    rest = {**table, "blocks": [block for block in table["blocks"] if block is not left]}
    prices = _estimates(rest, _weights(table))
    return {"block_id": None if left is None else left["block_id"],
            "savings": _difference(prices[control], prices[candidate])}


def _undersized(table: Json, blocks: Mapping[str, int]) -> list[Json]:
    return [{"stratum_id": stratum, "blocks": blocks.get(stratum, 0), "minimum": minimum}
            for stratum, minimum in sorted(table["minimum_blocks"].items())
            if blocks.get(stratum, 0) < minimum]


def _interval(savings: list[Fraction], draws: int, undersized: list[Json],
              has_minima: bool) -> Json:
    if len(savings) < draws:
        return {"value": None, "reason": "undefined_draw"}
    if undersized:
        return {"value": None, "reason": "stratum_undersized"}
    if not has_minima:
        return {"value": None, "reason": "minimum_missing"}
    ordered = sorted(savings)
    lower, upper = math.ceil(_LOWER * draws), math.ceil(_UPPER * draws)
    return {"value": {"lower": amount_text(ordered[lower - 1]),
                      "upper": amount_text(ordered[upper - 1]), "level": LEVEL,
                      "draws": draws, "lower_rank": lower, "upper_rank": upper}, "reason": None}


def _archive(seed: int, stream: str, draws: int, scaled: Json, indices: list[Any]) -> Json:
    archive = {"algorithm": ALGORITHM, "seed": seed, "stream": stream, "draws": draws,
               "strata": [{"stratum_id": stratum["stratum_id"],
                           "block_ids": stratum["block_ids"]} for stratum in scaled["strata"]],
               "indices": indices}
    return {**archive, "digest": contract.content_id(archive)}


def estimate_savings(table: Json, *, control: str, candidate: str, seed: int, draws: int,
                     shadow: str | None = None) -> Json:
    """Estimate the price of the control less the price of the candidate with its interval."""
    scaled = compact(table)
    required = scaled["arms"]
    _require(control in required and candidate in required and control != candidate,
             "control and candidate must be two required arms")
    _require(shadow is None or shadow in table["arms"] and shadow not in (control, candidate),
             "invalid shadow arm")
    blocks = {stratum["stratum_id"]: len(stratum["rows"]) for stratum in scaled["strata"]}
    indices = draw_indices(seed, "interval", blocks, draws)
    first, second = required.index(control), required.index(candidate)
    savings = [Fraction(*prices[first]) - Fraction(*prices[second])
               for prices in (draw_prices(scaled, draw) for draw in indices) if prices is not None]
    prices = _estimates(table, _weights(table))
    absent = _observed("shadow_missing")
    undersized = _undersized(table, blocks)
    return {
        "schema_version": 1, "kind": "savings_estimate",
        "prices": {arm: _observed(price) for arm, price in prices.items()},
        "savings": _difference(prices[control], prices[candidate]),
        "interval": _interval(savings, draws, undersized,
                              has_minima=set(blocks) <= set(table["minimum_blocks"])),
        "undefined_draws": draws - len(savings),
        "independent_blocks": sum(blocks.values()),
        "undersized_strata": undersized,
        "diagnostics": {
            "shadow_overhead": _difference(prices[shadow], prices[control]) if shadow else absent,
            "difference_to_shadow":
                _difference(prices[shadow], prices[candidate]) if shadow else dict(absent)},
        "cells": _cells(table, control, candidate),
        "leave_one_out": _leave_one_out(table, control, candidate),
        "archive": _archive(seed, "interval", draws, scaled, indices)}
