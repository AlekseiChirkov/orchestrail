"""Evaluate hypothetical strategy costs from exact decimal inputs."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from itertools import product
from pathlib import Path
from typing import TypeAlias

from golden_cases import JsonValue, read_json
from golden_manifest import DECIMAL_PATTERN
from usage_telemetry_outcomes import _ratio_text

_DECIMAL = re.compile(DECIMAL_PATTERN)
_COST_FIELDS = ("planning", "execution", "tools", "verification", "repair", "escalation")
_MAX_RANGES = 16


@dataclass(frozen=True)
class Range:
    low: Fraction
    high: Fraction


@dataclass(frozen=True)
class Reference:
    parameter: str
    complement: bool

    def resolve(self, values: dict[str, Fraction]) -> Fraction:
        value = values[self.parameter]
        return 1 - value if self.complement else value


Expression: TypeAlias = Fraction | Reference
Parameter: TypeAlias = Fraction | Range


@dataclass(frozen=True)
class Branch:
    probability: Expression
    costs: tuple[Expression, ...]
    acceptance: Expression


@dataclass(frozen=True)
class Strategy:
    identifier: str
    branches: list[Branch]

    def totals(
        self, values: dict[str, Fraction], *, validate_probabilities: bool = True,
    ) -> tuple[Fraction, Fraction]:
        probability_sum = expected_cost = expected_acceptance = Fraction()
        for branch in self.branches:
            probability = _resolve(branch.probability, values)
            if validate_probabilities and not 0 <= probability <= 1:
                raise ValueError(f"strategy {self.identifier!r}: probability outside [0, 1]")
            probability_sum += probability
            cost = sum((_resolve(item, values) for item in branch.costs), Fraction())
            expected_cost += probability * cost
            expected_acceptance += probability * _resolve(branch.acceptance, values)
        if validate_probabilities and probability_sum != 1:
            raise ValueError(f"strategy {self.identifier!r}: probabilities do not sum to 1")
        return expected_cost, expected_acceptance


def _object(value: JsonValue, location: str, *fields: str) -> dict[str, JsonValue]:
    if not isinstance(value, dict):
        raise ValueError(f"{location}: expected an object")
    if fields and value.keys() != set(fields):
        missing = sorted(set(fields) - value.keys())
        extra = sorted(value.keys() - set(fields))
        raise ValueError(f"{location}: missing fields {missing!r}, unexpected fields {extra!r}")
    return value


def _array(value: JsonValue, location: str) -> list[JsonValue]:
    if not isinstance(value, list):
        raise ValueError(f"{location}: expected an array")
    return value


def _text(value: JsonValue, location: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{location}: expected text")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError(f"{location}: expected valid UTF-8 text") from error
    return value


def _decimal(value: JsonValue, location: str) -> Fraction:
    if not isinstance(value, str) or not _DECIMAL.fullmatch(value):
        raise ValueError(f"{location}: expected a nonnegative decimal string")
    return Fraction(Decimal(value))


def _parameters(value: JsonValue) -> dict[str, Parameter]:
    parameters: dict[str, Parameter] = {}
    range_count = 0
    for name, raw in _object(value, "parameters").items():
        location = f"parameter {name!r}"
        _text(name, location)
        if isinstance(raw, dict):
            _object(raw, location, "low", "high")
            low = _decimal(raw["low"], f"{location}.low")
            high = _decimal(raw["high"], f"{location}.high")
            if low > high:
                raise ValueError(f"{location}: low exceeds high")
            parameters[name] = Range(low, high)
            range_count += 1
        else:
            parameters[name] = _decimal(raw, location)
    if range_count > _MAX_RANGES:
        raise ValueError(f"parameters: at most {_MAX_RANGES} ranges are allowed")
    return parameters


def _expression(
    value: JsonValue, location: str, parameters: dict[str, Parameter], roles: dict[str, bool],
    *, probability: bool = False,
) -> Expression:
    if not isinstance(value, dict):
        return _decimal(value, location)
    if value.keys() == {"param"}:
        key = "param"
    elif probability and value.keys() == {"complement"}:
        key = "complement"
    else:
        raise ValueError(f"{location}: invalid parameter reference")
    name = _text(value[key], location)
    if name not in parameters:
        raise ValueError(f"{location}: unknown parameter {name!r}")
    if roles.setdefault(name, probability) != probability:
        raise ValueError(f"{location}: parameter {name!r} is used for both probabilities and costs or acceptances")
    return Reference(name, key == "complement")


def _strategies(value: JsonValue, parameters: dict[str, Parameter]) -> list[Strategy]:
    roles: dict[str, bool] = {}
    strategies = []
    for index, raw in enumerate(_array(value, "strategies")):
        location = f"strategies[{index}]"
        strategy = _object(raw, location, "id", "branches")
        identifier = _text(strategy["id"], f"{location}.id")
        branches = []
        for branch_index, raw_branch in enumerate(_array(strategy["branches"], f"strategy {identifier!r}.branches")):
            location = f"strategy {identifier!r}.branches[{branch_index}]"
            branch = _object(raw_branch, location, "id", "probability", "costs", "acceptance")
            _text(branch["id"], f"{location}.id")
            costs = _object(branch["costs"], f"{location}.costs", *_COST_FIELDS)
            branches.append(Branch(
                _expression(branch["probability"], f"{location}.probability", parameters, roles, probability=True),
                tuple(_expression(costs[key], f"{location}.costs.{key}", parameters, roles) for key in _COST_FIELDS),
                _expression(branch["acceptance"], f"{location}.acceptance", parameters, roles),
            ))
        strategies.append(Strategy(identifier, branches))
    return strategies


def _resolve(value: Expression, parameters: dict[str, Fraction]) -> Fraction:
    return value.resolve(parameters) if isinstance(value, Reference) else value


def _number(value: Fraction) -> str:
    sign = "-" if value < 0 else ""
    return sign + _ratio_text(abs(value), 1)


def _corners(
    point: dict[str, Fraction], ranges: dict[str, Range],
) -> Iterator[dict[str, Fraction]]:
    varying = {name: (span.low, span.high) for name, span in ranges.items() if span.low != span.high}
    endpoints = product(*varying.values())
    next(endpoints)  # The point already evaluates the first corner.
    for corner in endpoints:
        yield point | dict(zip(varying, corner, strict=True))


def _strategy_result(strategy: Strategy, point: dict[str, Fraction], ranges: dict[str, Range]) -> JsonValue:
    cost, acceptance = strategy.totals(point)
    ratio = cost / acceptance if acceptance else None
    range_result: dict[str, JsonValue] | None = None
    if ranges:
        low_cost = high_cost = cost
        ratio_bounds = (ratio, ratio) if ratio is not None else None
        for corner in _corners(point, ranges):
            corner_cost, corner_acceptance = strategy.totals(corner)
            low_cost = min(low_cost, corner_cost)
            high_cost = max(high_cost, corner_cost)
            if ratio_bounds is not None:
                if corner_acceptance:
                    corner_ratio = corner_cost / corner_acceptance
                    ratio_bounds = (min(ratio_bounds[0], corner_ratio), max(ratio_bounds[1], corner_ratio))
                else:
                    ratio_bounds = None
        range_result = {
            "expected_cost": [_number(low_cost), _number(high_cost)],
            "expected_cost_per_accepted": [_number(bound) for bound in ratio_bounds] if ratio_bounds else None,
        }
    return {
        "id": strategy.identifier, "expected_cost": _number(cost), "expected_acceptance": _number(acceptance),
        "expected_cost_per_accepted": _number(ratio) if ratio is not None else None, "range": range_result,
    }


def _strategy_named(strategies: list[Strategy], value: JsonValue, field: str) -> Strategy:
    identifier = _text(value, field)
    matches = [strategy for strategy in strategies if strategy.identifier == identifier]
    if len(matches) != 1:
        raise ValueError(f"{field}: expected one strategy with id {identifier!r}")
    return matches[0]


def _break_even(
    value: JsonValue, strategies: list[Strategy], point: dict[str, Fraction], ranges: dict[str, Range],
) -> JsonValue:
    if value is None:
        return None
    comparison = _object(value, "break_even", "left", "right", "parameter")
    left = _strategy_named(strategies, comparison["left"], "break_even.left")
    right = _strategy_named(strategies, comparison["right"], "break_even.right")
    parameter = _text(comparison["parameter"], "break_even.parameter")
    if parameter not in point:
        raise ValueError(f"break_even.parameter: unknown parameter {parameter!r}")

    domain = ranges.get(parameter, Range(Fraction(), Fraction(1)))
    at_low = point | {parameter: domain.low}
    at_high = point | {parameter: domain.high}
    left_low_cost, left_low_acceptance = left.totals(at_low)
    right_low_cost, right_low_acceptance = right.totals(at_low)
    left_high_cost, left_high_acceptance = left.totals(at_high)
    right_high_cost, right_high_acceptance = right.totals(at_high)
    result: dict[str, JsonValue] = {"parameter": parameter, "value": None}
    if left_low_acceptance != right_low_acceptance or left_high_acceptance != right_high_acceptance:
        return result | {"status": "not-applicable"}

    difference = left_low_cost - right_low_cost
    if domain.low == domain.high:
        # Recover the affine slope without treating an algebraic probe as part of the domain.
        probe = point | {parameter: domain.low + 1}
        left_cost, _ = left.totals(probe, validate_probabilities=False)
        right_cost, _ = right.totals(probe, validate_probabilities=False)
        slope = left_cost - right_cost - difference
    else:
        slope = (left_high_cost - right_high_cost - difference) / (domain.high - domain.low)
    if slope == 0:
        return result | {"status": "identical" if difference == 0 else "none"}
    crossing = domain.low - difference / slope
    return result | {
        "value": _number(crossing), "status": "found" if domain.low <= crossing <= domain.high else "outside-domain",
    }


def calculate(path: Path) -> dict[str, JsonValue]:
    """Read a scenario and return its exact hypothetical results."""
    try:
        raw = read_json(path)
    except RecursionError as error:
        raise ValueError(f"{path}: JSON is nested too deeply") from error
    scenario = _object(raw, "scenario", "schema_version", "kind", "unit", "parameters", "strategies", "break_even")
    if type(scenario["schema_version"]) is not int or scenario["schema_version"] != 1:
        raise ValueError("schema_version: expected version 1")
    if scenario["kind"] != "hypothetical":
        raise ValueError("kind: expected hypothetical")
    _text(scenario["unit"], "unit")
    parameters = _parameters(scenario["parameters"])
    strategies = _strategies(scenario["strategies"], parameters)
    ranges = {name: span for name, span in parameters.items() if isinstance(span, Range)}
    point = {name: value.low if isinstance(value, Range) else value for name, value in parameters.items()}
    break_even = _break_even(scenario["break_even"], strategies, point, ranges)
    return {
        "schema_version": 1, "kind": "hypothetical",
        "strategies": [_strategy_result(strategy, point, ranges) for strategy in strategies],
        "break_even": break_even, "diagnostics": [],
    }
