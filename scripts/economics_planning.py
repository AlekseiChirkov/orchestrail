"""Plan one economic trial: noise, sample size, adoption threshold, precision, realized net.

The transform is pure. It opens no file and uses no clock, network or random generator.
Every amount, rate and bound is an exact fraction, and no rounded value decides anything
except a limit that is rounded away from the claim. All draws and prices come from
`economics_statistics`. A malformed input raises `ValueError`. An unknown value stays
unknown, gives a reason and never passes a gate. A result grants nothing.

Limits, because a request can be larger than one call should answer:

- A request above a limit raises `ValueError("work_limit")` before any draw. Only the search
  for a count of units first compares some probabilities, at most about 30 for one claim.
- `WORK_LIMIT` bounds simulations x draws x blocks over all affordable sizes. `STEP_LIMIT`
  bounds the time: simulations x draws x (blocks + 20) x (cells + 3), because a draw of few
  blocks costs almost as much as one of many and every cell adds to it. One step took at most
  about 0.05 microseconds for 1 to 400 blocks and 1 to 40 cells, so a simulation at the limit
  takes at most about two minutes on the measured machine. Two requests near the limit ran
  105 and 85 seconds.
- `ARCHIVE_LIMIT` bounds the indices of one archive: draws, for a sizing plus simulations,
  times blocks. With one block for each draw a request at this limit takes about 450 MiB for
  a calibration or simulation, 650 MiB for a selection and 900 MiB and 40 seconds for the
  adverse cases. With twenty blocks the adverse cases take about 120 MiB and 9 seconds.
- `BINOMIAL_LIMIT` bounds the length and count of the exact integers of a harm limit. It
  allows 24,390 units without an event and about 2,100 when half of them have one, and one
  limit takes up to about two seconds. `required_units` and `select_size` raise `work_limit`
  instead of naming a count of units that cannot be judged without an event. A judgement
  with many events can still raise: 20,000 units allow at most 21 events.
- A shown harm limit is rounded up to twelve decimal places. An absolute claim needs the exact
  comparison and also a shown limit within the margin, so no margin below 0.000000000001 is
  ever proven, and a limit equal to the margin can fail when it is rounded.
- The number of cells is limited only for the time of a simulation. The time and memory of
  every other function grow with it, so the caller must bound the width of its tables.

Limits of the proof, because the input cannot show it:

- `select_size` derives the archived indices again. It has no table, so it cannot check the
  count of successes. It compares `effect`, `h`, counts and reasons with each other.
- Only the form of `calibration_digest` and the range of `target_power` are checked. The
  caller must bind both to the frozen plan, because a changed value is not discovered.
- With very few draws the lower bound can lie above the point estimate, so the threshold can
  pass with an estimate at or below zero. The plan must freeze enough draws.
- Precision counts matched blocks, whatever the `unit` of a safeguard says. A block that the
  caller leaves out is not discovered.
- Neither a basis nor a unit is known outside of `realized_net`. The caller must pass
  amounts of one basis and unit.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
import copy
from fractions import Fraction
import math
from pathlib import Path
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import economics_statistics as statistics
import retro_delivery as delivery
import usage_telemetry_contract as contract

Json = dict[str, Any]
# An exact value, or the reason why there is none
Number = Fraction | str
# A safeguard with its margin and the error that one of its limits may use
Claim = tuple[Json, Fraction, Fraction]

WORK_LIMIT = 200_000_000
STEP_LIMIT = 2_500_000_000
ARCHIVE_LIMIT = 1_000_000
BINOMIAL_LIMIT = 100_000_000
ADVERSE_KINDS = (_VOLUME, _MAINTENANCE, _MIX, _ROLLBACK) = (
    "lower_volume", "added_maintenance", "cache_mix", "rollback")

_LOWER, _TAIL = Fraction(1, 40), Fraction(19, 20)
_GRID_BITS, _PLACES = 40, 10 ** 12

_BUDGET = "budget_exceeded"
_UNDEFINED = "undefined_draw"
_LOW_EFFECT, _OTHER_STRATA, _NEGATIVE = (
    "effect_not_above_threshold", "strata_differ", "negative_synthetic_cost")
_NO_THRESHOLD, _LOW_SAVINGS = "threshold_missing", "savings_not_above_threshold"
# Faults that prevent every draw, in the order in which one of them stands in the rows
_EARLY_FAULTS = (_NO_THRESHOLD, _LOW_EFFECT, _OTHER_STRATA, _NEGATIVE)
_NO_CASE, _FAILED_CASE = "sensitivity_missing", "sensitivity_failed"
_NO_UNITS, _UNKNOWN_EVENT, _NO_MARGIN = "units_missing", "event_unknown", "margin_zero"

_FROZEN_FIELDS = {"seed", "draws", "simulations", "target_power", "calibration_digest", "sizes"}
_COSTS = ("contrast_cost", "shadow_cost", "safeguard_cost")
_ARCHIVE_FIELDS = {"algorithm", "seed", "draws", "simulations", "strata", "sizes", "digest"}
_SAFEGUARD_FIELDS = {"safeguard_id", "outcome", "hard", "claim", "margin", "confidence", "unit",
                     "follow_up_ms", "multiplicity", "look", "interval_method", "minimum_units"}
# The only supported method of proof for a safeguard
_METHOD = {"multiplicity": "bonferroni", "look": "single", "interval_method": "exact_binomial"}
_CLAIMS = (_ABSOLUTE, _COMPARATIVE) = ("absolute", "comparative")
_ENTRY_FIELDS = {"entry_id", "kind", "amount", "basis", "unit", "effect_ids", "expense_ids",
                 "evidence_digest"}
_AVOIDED, _FORECAST, _RESERVE = "avoided_cost", "forecast", "unused_reserve"
_CHARGES = ("recurring", "one_time", "unresolved")


# Values

_amount = statistics._amount
_text = statistics.amount_text
_observed = statistics._observed


def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _bound(work: int, limit: int) -> None:
    _refuse(work > limit, "work_limit")


def _count(value: Any, least: int = 1) -> int:
    _refuse(contract.validate_counter(value) < least, "invalid count")
    return value


def _signed(value: Any) -> Fraction:
    """Read an exact amount that may be negative."""
    if isinstance(value, str) and value.startswith("-"):
        amount = _amount(value[1:])
        _refuse(not amount, "a zero has no sign")
        return -amount
    return _amount(value)


def _read(observation: Any, read: Callable[[Any], Fraction | int] = _amount) -> Number:
    """Return the exact value of an observation, or the reason why there is none."""
    if delivery._is_known_observation(observation):
        return Fraction(read(observation["value"]))
    return observation["reason"]


def _identifiers(values: Any) -> list[str]:
    for value in delivery._records(values):
        contract._identifier(value)
    delivery._unique(values, "repeated ID")
    return values


def _known(value: Any) -> Json:
    return {"value": value, "reason": None}


def _withheld(reason: str) -> Json:
    return {"value": None, "reason": reason}


def _counted(value: Number) -> Json:
    """Write a whole number, or the reason why there is none."""
    return _withheld(value) if isinstance(value, str) else _known(int(value))


def _gate(reasons: Iterable[str]) -> Json:
    found = sorted(set(reasons))
    return {"passed": not found, "reasons": found}


def _unknown(*values: Number) -> str | None:
    """Return the reason of the first unknown value."""
    return next((value for value in values if isinstance(value, str)), None)


def _rank(share: Fraction, count: int) -> int:
    return math.ceil(share * count)


def _nearest(counts: Mapping[Fraction, int], share: Fraction) -> Fraction:
    """Return the nearest rank of counted values."""
    left = _rank(share, sum(counts.values()))
    for value in sorted(counts):
        left -= counts[value]
        if left <= 0:
            return value
    raise ValueError("no value")


def _percent(value: Fraction) -> str:
    """Label a share as percent, rounded half to even to two decimals."""
    hundredths = round(value * 10_000)
    sign = "-" if hundredths < 0 else ""
    return f"{sign}{abs(hundredths) // 100}.{abs(hundredths) % 100:02d}"


# Noise

def _check_draws(seed: Any, draws: Any) -> None:
    _refuse(type(seed) is not int or seed < 0, "invalid seed")
    _count(draws)


def _check_pair(table: Any, first: Any, second: Any) -> None:
    """Check a table of two ordinary arms."""
    statistics.validate_table(table)
    for minimum in table["minimum_blocks"].values():
        _count(minimum)
    _refuse(not isinstance(first, str) or not isinstance(second, str) or first == second
            or set(table["required_arms"]) != {first, second},
            "the two ordinary arms must be the required arms")


def _source_blocks(compacted: Json) -> dict[str, int]:
    return {stratum["stratum_id"]: len(stratum["rows"]) for stratum in compacted["strata"]}


def _gap(prices: list[list[int]] | None) -> Fraction | None:
    """Return the absolute difference of the two prices of a draw."""
    if prices is None:
        return None
    first, second = prices
    return abs(Fraction(*first) - Fraction(*second))


def _pair_gaps(compacted: Json) -> dict[str, Fraction | None]:
    """Return the gap of every block alone, in the order of the block IDs."""
    strata, gaps = compacted["strata"], {}
    for number, stratum in enumerate(strata):
        for position, block_id in enumerate(stratum["block_ids"]):
            draw = [[position] if other == number else [] for other in range(len(strata))]
            gaps[block_id] = _gap(statistics.draw_prices(compacted, draw))
    return dict(sorted(gaps.items()))


def calibrate(table: Json, *, first: str, second: str, seed: int, draws: int) -> Json:
    """Return the gaps of ordinary pairs and the noise of their resampled difference."""
    _check_pair(table, first, second)
    _check_draws(seed, draws)
    _bound(draws * max(1, len(table["blocks"])), ARCHIVE_LIMIT)
    compacted = statistics.compact(table)
    gaps = _pair_gaps(compacted)
    pairs = Counter(gap for gap in gaps.values() if gap is not None)

    def quantile(share: Fraction) -> Json:
        return _observed(_nearest(pairs, share) if pairs else "no_defined_pairs")

    blocks = _source_blocks(compacted)
    indices = statistics.draw_indices(seed, "noise", blocks, draws)
    drawn = Counter(_gap(statistics.draw_prices(compacted, draw)) for draw in indices)
    undefined = drawn.pop(None, 0)
    undersized = statistics._undersized(table, blocks)
    reasons = [reason for reason, applies in (
        (_UNDEFINED, undefined > 0), ("stratum_undersized", bool(undersized)),
        ("minimum_missing", not set(blocks) <= set(table["minimum_blocks"]))) if applies]
    return {"gaps": [{"block_id": block_id,
                      **_observed("undefined_price" if gap is None else gap)}
                     for block_id, gap in gaps.items()],
            "median": quantile(Fraction(1, 2)), "lower_quartile": quantile(Fraction(1, 4)),
            "upper_quartile": quantile(Fraction(3, 4)),
            "undefined_pairs": len(gaps) - sum(pairs.values()),
            "noise": _observed(reasons[0] if reasons else _nearest(drawn, _TAIL)),
            "rank": _rank(_TAIL, draws), "undefined_draws": undefined,
            "independent_blocks": len(gaps), "undersized_strata": undersized,
            "gate": _gate(reasons),
            "archive": statistics._archive(seed, "noise", draws, compacted, indices)}


# Sample size

def _check_size(size: Any, strata: set[str] | None) -> set[str]:
    """Check one size and return its strata, which are equal for every size."""
    contract._fields(size, {"size_id", "allocation", *_COSTS})
    contract._identifier(size["size_id"])
    _refuse(not size["size_id"].isascii(), "a size ID must be ASCII to name its draws")
    allocation = size["allocation"]
    _refuse(not isinstance(allocation, dict) or not allocation, "invalid allocation")
    _refuse(not all(isinstance(name, str) and name for name in allocation), "invalid stratum ID")
    _refuse(strata is not None and set(allocation) != strata, "the strata of the sizes differ")
    for blocks in allocation.values():
        _count(blocks)
    for name in _COSTS:
        _amount(size[name])
    return set(allocation)


def _blocks(size: Json) -> int:
    return sum(size["allocation"].values())


def _cost(size: Json) -> Fraction:
    return sum((_amount(size[name]) for name in _COSTS), Fraction(0))


def _check_frozen(frozen: Any) -> None:
    """Check the statistics part of a plan."""
    contract._fields(frozen, _FROZEN_FIELDS)
    _check_draws(frozen["seed"], frozen["draws"])
    _count(frozen["simulations"])
    _refuse(not 0 < _amount(frozen["target_power"]) <= 1, "invalid target power")
    if frozen["calibration_digest"] is not None:
        contract._hash(frozen["calibration_digest"])
    sizes, strata = delivery._records(frozen["sizes"]), None
    _refuse(not sizes, "no size")
    for size in sizes:
        strata = _check_size(size, strata)
    delivery._unique((size["size_id"] for size in sizes), "repeated size")
    totals = [_blocks(size) for size in sizes]
    _refuse(any(later <= earlier for earlier, later in zip(totals, totals[1:])),
            "sizes do not ascend")


def _bound_sizing(frozen: Json, sizes: list[Json], cells: int = 1) -> None:
    """Refuse a sizing that is too large. An archive does not name its cells, so it has one."""
    blocks = sum(map(_blocks, sizes))
    _bound(frozen["simulations"] * frozen["draws"] * blocks, WORK_LIMIT)
    _bound(frozen["simulations"] * frozen["draws"] * (blocks + 20 * len(sizes)) * (cells + 3),
           STEP_LIMIT)
    _bound((frozen["simulations"] + frozen["draws"]) * blocks, ARCHIVE_LIMIT)


def _projected(table: Json, arm: str, effect: Fraction) -> Json | None:
    """Subtract the effect of every accepted result of one arm, or return None below zero."""
    def lowered(row: Json) -> Json:
        cost = _amount(row["cost"]) - effect * row["accepted"]
        return {**row, "cost": _text(cost)}

    blocks = [{**block, "rows": [lowered(row) if row["arm_id"] == arm else row
                                 for row in block["rows"]]} for block in table["blocks"]]
    if any(row["cost"].startswith("-") for block in blocks for row in block["rows"]):
        return None
    return {**table, "blocks": blocks}


def _size_draws(frozen: Json, size: Json, sources: Mapping[str, int]) -> Json:
    """Draw every sample of a size and the one nested matrix that its samples share."""
    seed, name = frozen["seed"], size["size_id"]
    return {"size_id": name,
            "sample": statistics.draw_indices(seed, f"sample:{name}", sources,
                                              frozen["simulations"], size["allocation"]),
            "nested": statistics.draw_indices(seed, f"nested:{name}", size["allocation"],
                                              frozen["draws"])}


def _successes(compacted: Json, drawn: Json, first: int, second: int,
               h: Fraction) -> tuple[int, int]:
    """Count simulations with a lower bound strictly above H, and undefined nested draws."""
    enough = _rank(_LOWER, len(drawn["nested"]))
    successes = undefined = 0
    for sample in drawn["sample"]:
        low = 0
        for nested in drawn["nested"]:
            prices = statistics.draw_prices(compacted, [
                [chosen[position] for position in positions]
                for chosen, positions in zip(sample, nested, strict=True)])
            if prices is None:
                undefined += 1
                continue
            (cost, accepted), (other_cost, other_accepted) = prices[first], prices[second]
            savings = cost * other_accepted - other_cost * accepted
            low += savings * h.denominator <= h.numerator * accepted * other_accepted
        successes += low < enough
    return successes, undefined


def _early_faults(effect: Fraction, h: Number, same_strata: bool, negative: bool) -> list[str]:
    """Return the faults that allow no draw, in their order."""
    unknown = isinstance(h, str)
    applies = (unknown, not unknown and effect <= h, not same_strata, negative)
    return [reason for reason, found in zip(_EARLY_FAULTS, applies) if found]


def _sizing_archive(frozen: Json, strata: list[Json], sizes: list[Json]) -> Json:
    archive = {"algorithm": statistics.ALGORITHM, "seed": frozen["seed"],
               "draws": frozen["draws"], "simulations": frozen["simulations"],
               "strata": strata, "sizes": sizes}
    return {**archive, "digest": contract.content_id(archive)}


def simulate_sizes(table: Json, frozen: Json, *, first: str, second: str, effect: str, h: Json,
                   budget: str) -> Json:
    """Simulate the trial at every affordable size with the effect in the second arm.

    The ordinary pairs stand for control and candidate. A fault of the sizing leaves every
    size without a count of successes.
    """
    _check_pair(table, first, second)
    _check_frozen(frozen)
    size_effect, threshold_value, limit = _amount(effect), _read(h), _amount(budget)
    affordable = [size for size in frozen["sizes"] if _cost(size) <= limit]
    _bound_sizing(frozen, affordable, len(table["weights"]))
    compacted = statistics.compact(table)
    sources = _source_blocks(compacted)
    projected = _projected(table, second, size_effect)
    faults = _early_faults(size_effect, threshold_value,
                           set(sources) == set(frozen["sizes"][0]["allocation"]),
                           negative=projected is None)
    drawn: list[Json] = []
    counts: dict[str, tuple[int, int]] = {}
    if not faults:
        trial = statistics.compact(projected)
        arms = trial["arms"].index(first), trial["arms"].index(second)
        for size in affordable:
            drawn.append(_size_draws(frozen, size, sources))
            counts[size["size_id"]] = _successes(trial, drawn[-1], *arms, threshold_value)
        if any(undefined for _, undefined in counts.values()):
            faults.append(_UNDEFINED)

    def row(size: Json) -> Json:
        successes, undefined = counts.get(size["size_id"], (None, None))
        reason = _BUDGET if size not in affordable else faults[0] if faults else None
        return {"size_id": size["size_id"], "allocation": dict(size["allocation"]),
                "successes": _withheld(reason) if reason else _known(successes),
                "undefined_draws": undefined}

    strata = [{"stratum_id": stratum["stratum_id"], "block_ids": stratum["block_ids"]}
              for stratum in compacted["strata"]]
    return {"effect": _text(size_effect), "h": _observed(threshold_value),
            "sizes": [row(size) for size in frozen["sizes"]],
            "gate": _gate(faults if affordable else [*faults, _BUDGET]),
            "archive": _sizing_archive(frozen, strata, drawn)}


def _check_archive(frozen: Json, archive: Any, drawn: list[Json]) -> None:
    """Refuse an archive that differs in any index from the draws of the frozen seed."""
    contract._fields(archive, _ARCHIVE_FIELDS)
    sources = {}
    for stratum in delivery._records(archive["strata"]):
        contract._fields(stratum, {"stratum_id", "block_ids"})
        for name in (stratum["stratum_id"], *delivery._records(stratum["block_ids"])):
            _refuse(not isinstance(name, str) or not name, "invalid ID in the archive")
        _refuse(stratum["block_ids"] != sorted(set(stratum["block_ids"])), "unordered blocks")
        sources[stratum["stratum_id"]] = len(stratum["block_ids"])
    _refuse([stratum["stratum_id"] for stratum in archive["strata"]] != sorted(sources),
            "unordered strata")
    expected = _sizing_archive(frozen, archive["strata"],
                               [_size_draws(frozen, size, sources) for size in drawn])
    # A flag equals the number 1, so equal values are compared by their digest as well.
    _refuse(archive != expected or expected["digest"] != contract.content_id(
        {name: value for name, value in archive.items() if name != "digest"}),
        "the archive differs from the draws of the frozen seed")


def _check_row(size: Json, row: Any, gate: Json, most: int, simulations: int) -> bool:
    """Check the simulated row of one size and say whether it was drawn."""
    contract._fields(row, {"size_id", "allocation", "successes", "undefined_draws"})
    _refuse(not isinstance(row["allocation"], dict), "invalid allocation")
    for blocks in row["allocation"].values():
        _count(blocks)
    _refuse((row["size_id"], row["allocation"]) != (size["size_id"], size["allocation"]),
            "the simulated sizes differ")
    undefined = row["undefined_draws"]
    _refuse(undefined is not None and _count(undefined, 0) > most, "more draws than drawn")
    successes = _read(row["successes"], lambda value: _count(value, 0))
    if not isinstance(successes, str):
        _refuse(successes > simulations or undefined != 0,
                "a count contradicts the simulations")
        return True
    fault = next((reason for reason in (*_EARLY_FAULTS, _UNDEFINED)
                  if reason in gate["reasons"]), None)
    _refuse(successes not in (_BUDGET, fault), "the reason of a size is not that of the gate")
    _refuse((undefined is None) is (successes == _UNDEFINED), "a reason contradicts the draws")
    return undefined is not None


def _check_simulated(frozen: Json, simulated: Any) -> None:
    """Refuse a simulation that `simulate_sizes` could not return for the frozen sizes.

    Three impossible records stay allowed: the reason `undefined_draw` beside complete counts,
    beside an earlier fault, or without any affordable size. A negative synthetic cost is taken
    as stated, because it shows only in the table. The gate of all of them did not pass, so
    they can only withhold a size.
    """
    contract._fields(simulated, {"effect", "h", "sizes", "gate", "archive"})
    effect, h = _amount(simulated["effect"]), _read(simulated["h"])
    gate, rows = simulated["gate"], delivery._records(simulated["sizes"])
    contract._fields(gate, {"passed", "reasons"})
    reasons = set(_identifiers(gate["reasons"]))
    _refuse(type(gate["passed"]) is not bool or gate["passed"] == bool(reasons),
            "a gate contradicts its reasons")
    _refuse(not reasons <= {*_EARLY_FAULTS, _UNDEFINED, _BUDGET}, "unknown fault")
    _refuse(len(rows) != len(frozen["sizes"]), "the simulated sizes differ")
    most = frozen["simulations"] * frozen["draws"]
    drawn = [size for size, row in zip(frozen["sizes"], rows)
             if _check_row(size, row, gate, most, frozen["simulations"])]
    _bound_sizing(frozen, drawn)
    _check_archive(frozen, simulated["archive"], drawn)
    strata = {stratum["stratum_id"] for stratum in simulated["archive"]["strata"]}
    # A negative cost shows only in the table, so its reason is taken as stated.
    early = _early_faults(effect, h, strata == set(frozen["sizes"][0]["allocation"]),
                          negative=_NEGATIVE in reasons)
    _refuse(set(early) != reasons & set(_EARLY_FAULTS), "the faults contradict the values")
    _refuse(bool(early and drawn), "a fault allows no draw")
    counted = any(row["successes"]["reason"] is None for row in rows)
    undefined = any(row["undefined_draws"] for row in rows)
    _refuse(undefined and counted, "an undefined draw allows no count")
    _refuse(not undefined and any(row["successes"]["reason"] == _UNDEFINED for row in rows),
            "no draw is undefined")
    _refuse((_BUDGET in reasons) is not all(row["successes"]["reason"] == _BUDGET
                                            for row in rows), "the budget contradicts the sizes")
    costs: dict[bool, list[Fraction]] = {True: [], False: []}
    for size, row in zip(frozen["sizes"], rows):
        costs[row["successes"]["reason"] == _BUDGET].append(_cost(size))
    _refuse(all(costs.values()) and min(costs[True]) <= max(costs[False]),
            "a size is too costly beside one of at least its cost")


def select_size(frozen: Json, simulated: Json, *, budget: str, minimum_blocks: Json,
                safeguards: list[Json]) -> Json:
    """Select the smallest size that meets power, budget, minima and safeguards."""
    _check_frozen(frozen)
    limit, target = _amount(budget), _amount(frozen["target_power"])
    _refuse(not isinstance(minimum_blocks, dict), "invalid minimum")
    for stratum, minimum in minimum_blocks.items():
        _refuse(not isinstance(stratum, str) or not stratum, "invalid stratum ID")
        _count(minimum)
    claims = _claims(safeguards)
    units = [_needed_units(claim)[1] for claim in claims]
    _check_simulated(frozen, simulated)

    def judge(size: Json, successes: Number) -> Json:
        allocation = size["allocation"]
        power = successes if isinstance(successes, str) else successes / frozen["simulations"]
        reasons = {*simulated["gate"]["reasons"], *(reason for reason, applies in (
            (power, isinstance(power, str)),
            ("power_below_target", not isinstance(power, str) and power < target),
            (_BUDGET, _cost(size) > limit),
            ("minimum_missing", not set(allocation) <= set(minimum_blocks)),
            ("stratum_undersized", any(allocation.get(stratum, 0) < minimum
                                       for stratum, minimum in minimum_blocks.items())),
            ("safeguard_undersized", any(isinstance(needed, str) or _blocks(size) < needed
                                         for needed in units))) if applies)}
        return {"size_id": size["size_id"], "blocks": _blocks(size), "cost": _text(_cost(size)),
                "power": _observed(power), "reasons": sorted(reasons)}

    rows = [judge(size, _read(row["successes"], lambda value: _count(value, 0)))
            for size, row in zip(frozen["sizes"], simulated["sizes"])]
    selected = next((row["size_id"] for row in rows if not row["reasons"]), None)
    exploratory = selected is None
    if not exploratory:
        _bound_judgement(claims, next(row["blocks"] for row in rows if not row["reasons"]))
    return {"selected": _withheld("no_qualifying_size") if exploratory else _known(selected),
            "exploratory": exploratory, "budget": _text(limit), "target_power": _text(target),
            "sizes": rows, "gate": _gate(reason for row in rows for reason in row["reasons"]
                                         if exploratory)}


# Adoption threshold

def _threshold(noise: Number, investment: Number, reserve: Fraction, forecast: Number,
               savings: Number, lower: Number) -> Json:
    h: Number = _unknown(noise, investment, forecast) or max(
        noise, (investment + reserve) / forecast)
    net: Number = _unknown(investment, forecast, lower) or (
        lower * forecast - investment - reserve)
    volume: Number | None = _unknown(investment, savings)
    if volume is None:
        volume = (Fraction((investment + reserve) // savings + 1) if savings > 0
                  else "savings_not_positive")
    if _unknown(h, net, savings) is not None:
        reasons = [_NO_THRESHOLD]
    else:
        reasons = [] if lower > h and net > 0 else [_LOW_SAVINGS]
    return {"noise": _observed(noise), "investment": _observed(investment),
            "reserve": _text(reserve), "forecast": _counted(forecast), "h": _observed(h),
            "net": _observed(net), "break_even_volume": _counted(volume),
            "gate": _gate(reasons)}


def threshold(*, noise: Json, investment: Json, reserve: str, forecast: Json, savings: Json,
              lower: Json) -> Json:
    """Return H, the conservative net and the break-even volume of the horizon.

    The gate needs a lower bound strictly above H and a positive conservative net.
    """
    return _threshold(_read(noise), _read(investment), _amount(reserve),
                      _read(forecast, _count), _read(savings, _signed), _read(lower, _signed))


# Adverse cases

def _read_adverse(adverse: Any, volume: Number, cells: set[str]) -> dict[str, Any]:
    """Return the value of every given scenario in the fixed order of the kinds."""
    values: dict[str, Any] = {}
    for scenario in delivery._records(adverse):
        contract._fields(scenario, {"kind", "value"})
        kind, value = scenario["kind"], scenario["value"]
        contract._choice(kind, frozenset(ADVERSE_KINDS))
        _refuse(kind in values, "repeated scenario")
        if kind == _VOLUME:
            _count(value)
            _refuse(not isinstance(volume, str) and value >= volume,
                    "the lower volume is not lower")
        elif kind == _MIX:
            _refuse(not isinstance(value, dict) or set(value) != cells, "a mix needs every cell")
        else:
            _amount(value)
        values[kind] = value
    return {kind: values[kind] for kind in ADVERSE_KINDS if kind in values}


def _maintained(table: Json, arm: str, cost: Fraction) -> Json:
    """Add a cost to every assignment of one arm."""
    return {**table, "blocks": [{**block, "rows": [
        {**row, "cost": _text(_amount(row["cost"]) + cost * row["assigned"])}
        if row["arm_id"] == arm else row for row in block["rows"]]}
        for block in table["blocks"]]}


def _part(estimate: Json, noise: Json, investment: Number, reserve: Fraction,
          volume: Number) -> Json:
    """Join estimate, noise and threshold of one case without sharing a part."""
    interval, savings = copy.deepcopy(estimate["interval"]), _read(estimate["savings"], _signed)
    lower = _signed(interval["value"]["lower"]) if interval["value"] else interval["reason"]
    cells = {cell: _read(row["savings"], _signed) for cell, row in estimate["cells"].items()}
    return {"savings": _observed(savings), "interval": interval, "noise": dict(noise["noise"]),
            "threshold": _threshold(_read(noise["noise"]), investment, reserve, volume, savings,
                                    lower),
            "cells": {cell: _observed(value) for cell, value in cells.items()},
            "losing_cells": [cell for cell, value in cells.items()
                             if isinstance(value, str) or value < 0],
            "undefined_draws": estimate["undefined_draws"],
            "undefined_noise_draws": noise["undefined_draws"]}


def _sign(part: Json) -> int | None:
    savings = _read(part["savings"], _signed)
    return None if isinstance(savings, str) else (savings > 0) - (savings < 0)


def stress(table: Json, calibration: Json, adverse: list[Json], *, control: str, candidate: str,
           first: str, second: str, seed: int, draws: int, investment: Json, reserve: str,
           forecast: Json) -> Json:
    """Repeat estimate, noise, H and net for every adverse case with the same indices.

    `losing_cells` has every cell without a known saving of at least zero, because an
    unknown saving allows no broad claim either.
    """
    statistics.validate_table(table)
    _check_pair(calibration, first, second)
    _check_draws(seed, draws)
    _bound(draws * max(1, len(table["blocks"]), len(calibration["blocks"])), ARCHIVE_LIMIT)
    weights, other = ({cell: _amount(weight) for cell, weight in part["weights"].items()}
                      for part in (table, calibration))
    _refuse(weights != other, "trial and calibration need the same weights")
    booked, held, volume = _read(investment), _amount(reserve), _read(forecast, _count)
    values = _read_adverse(adverse, volume, set(weights))

    archives: Json = {}

    # Equal seeds and blocks give equal archives, so only the first one of each is kept.
    def estimated(trial: Json) -> Json:
        result = statistics.estimate_savings(trial, control=control, candidate=candidate,
                                             seed=seed, draws=draws)
        archives.setdefault("interval", result.pop("archive"))
        return result

    def noise_of(pairs: Json) -> Json:
        result = calibrate(pairs, first=first, second=second, seed=seed, draws=draws)
        archives.setdefault("noise", result.pop("archive"))
        return result

    estimate, noise = estimated(table), noise_of(calibration)
    base = _part(estimate, noise, booked, held, volume)

    def case(kind: str, value: Any) -> Json:
        if kind == _VOLUME:
            part = _part(estimate, noise, booked, held, Fraction(value))
        elif kind == _ROLLBACK:
            raised = booked if isinstance(booked, str) else booked + _amount(value)
            part = _part(estimate, noise, raised, held, volume)
        elif kind == _MAINTENANCE:
            part = _part(estimated(_maintained(table, candidate, _amount(value))), noise, booked,
                         held, volume)
        else:
            value = dict(value)
            part = _part(estimated({**table, "weights": value}),
                         noise_of({**calibration, "weights": value}), booked, held, volume)
        signs = _sign(base), _sign(part)
        return {"kind": kind, "value": value, **part,
                "sign_reversed": None not in signs and signs[0] != signs[1]}

    cases = [case(kind, value) for kind, value in values.items()]
    missing = [kind for kind in ADVERSE_KINDS if kind not in values]
    found = {reason for part in cases for reason in part["threshold"]["gate"]["reasons"]}
    gate = _gate(reason for reason, applies in (
        (_NO_CASE, bool(missing) or _NO_THRESHOLD in found),
        (_FAILED_CASE, _LOW_SAVINGS in found)) if applies)
    losing = sorted({cell for part in (base, *cases) for cell in part["losing_cells"]})
    reversed_sign = any(part["sign_reversed"] for part in cases)
    broad = gate["passed"] and not losing and not reversed_sign
    return {"base": base, "cases": cases, "missing": missing, "investment": _observed(booked),
            "losing_cells": losing, "sign_reversed": reversed_sign,
            "broad_claim": "allowed" if broad else "withheld", "gate": gate,
            "archives": archives}


# Precision

def _bound_binomial(events: int, units: int, denominator: int) -> None:
    """Refuse a tail whose exact integers are too long, before any power is formed."""
    _bound((100 + min(events, units - events)) * units * denominator.bit_length(),
           BINOMIAL_LIMIT)


def _tail(events: int, units: int, harm: int, whole: int) -> tuple[int, int]:
    """Return P(X <= events) for the harm rate harm/whole as an exact ratio.

    A rate of zero or one is certain and is answered first, so no ratio has a zero below it.
    The terms are nested by the ratio of neighbours, so every step multiplies one long
    integer by short ones. The shorter side of the distribution is summed.
    """
    if events >= units or harm == 0:
        return 1, 1
    if harm == whole:
        return 0, 1
    if 2 * events > units:
        part, total = _tail(units - events - 1, units, whole - harm, whole)
        return total - part, total
    safe = whole - harm
    value = scale = 1
    for number in range(events, 0, -1):
        scale *= number * safe
        value = scale + (units - number + 1) * harm * value
    # The factor safe^events of the scale is a part of whole^units.
    return value * safe ** units, scale * whole ** units


def _unlikely(events: int, units: int, harm: int, whole: int, alpha: Fraction) -> bool:
    """Say whether at most `events` events have a probability of at most alpha."""
    part, total = _tail(events, units, harm, whole)
    _refuse(not 0 <= part <= total or not total, "invalid probability")
    return part * alpha.denominator <= alpha.numerator * total


def _upper_step(events: int, units: int, alpha: Fraction) -> int:
    """Return the upper limit as the first step of the grid that is unlikely enough.

    Each halving doubles the grid, so the early steps have short integers.
    """
    if events == units:
        return 1 << _GRID_BITS
    low, high = 0, 1
    for bits in range(1, _GRID_BITS + 1):
        middle = low + high
        low, high = ((2 * low, middle) if _unlikely(events, units, middle, 1 << bits, alpha)
                     else (middle, 2 * high))
    return high


def _limits(events: int, units: int, alpha: Fraction) -> tuple[Fraction, Fraction]:
    """Return both one-sided limits, each rounded outward to the decimal places."""
    grid = 1 << _GRID_BITS
    _bound_binomial(events, units, grid)
    upper = _upper_step(events, units, alpha)
    lower = grid - _upper_step(units - events, units, alpha)
    return (Fraction(lower * _PLACES // grid, _PLACES),
            Fraction(-(-upper * _PLACES // grid), _PLACES))


def binomial_limits(events: int, units: int, alpha: str) -> Json:
    """Return the exact one-sided limits of a harm rate, each with the error alpha."""
    _refuse(_count(events, 0) > _count(units, 0), "more events than units")
    error = _amount(alpha)
    _refuse(not 0 < error < 1, "invalid error")
    lower, upper = _limits(events, units, error)
    return {"events": events, "units": units, "alpha": _text(error), "lower": _text(lower),
            "upper": _text(upper), "lower_percent": _percent(lower),
            "upper_percent": _percent(upper), "gate": _gate([] if units else [_NO_UNITS])}


def _claims(safeguards: Any) -> list[Claim]:
    """Check all safeguards and share the error between them and the limits of a comparison."""
    _refuse(not delivery._records(safeguards), "no safeguard")
    for safeguard in safeguards:
        contract._fields(safeguard, _SAFEGUARD_FIELDS)
        for name in ("safeguard_id", "outcome", "unit"):
            contract._identifier(safeguard[name])
        _refuse(type(safeguard["hard"]) is not bool, "invalid flag")
        contract._choice(safeguard["claim"], frozenset(_CLAIMS))
        _refuse(any(safeguard[name] != value for name, value in _METHOD.items()),
                "unsupported method of a safeguard")
        _refuse(_amount(safeguard["margin"]) >= 1, "a margin allows every harm")
        _refuse(not 0 < _amount(safeguard["confidence"]) < 1, "invalid confidence")
        _count(safeguard["follow_up_ms"])
        _count(safeguard["minimum_units"])
    delivery._unique((safeguard["safeguard_id"] for safeguard in safeguards),
                     "repeated safeguard")

    def error(safeguard: Json) -> Fraction:
        limits = 2 if safeguard["claim"] == _COMPARATIVE else 1
        return (1 - _amount(safeguard["confidence"])) / (len(safeguards) * limits)

    return [(safeguard, _amount(safeguard["margin"]), error(safeguard))
            for safeguard in sorted(safeguards, key=lambda item: item["safeguard_id"])]


def _judgeable_units(margin: Fraction) -> int:
    """Return the largest count of units without an event that `_bound_binomial` allows."""
    longest = max((1 << _GRID_BITS).bit_length(), margin.denominator.bit_length())
    return BINOMIAL_LIMIT // (100 * longest)


def _zero_event_units(margin: Fraction, alpha: Fraction) -> Number:
    """Return the smallest count of units without an event whose shown limit is in the margin.

    The shown limit is the first unlikely step of the grid, rounded up to the decimal places.
    It is within the margin exactly when the last step that is shown within it is unlikely.
    That step is never above the margin, so the margin itself is then unlikely too.
    """
    if not margin:
        return _NO_MARGIN
    grid, most = 1 << _GRID_BITS, _judgeable_units(margin)
    step = (margin.numerator * _PLACES // margin.denominator) * grid // _PLACES
    low, high = 0, 1
    while high <= most and not _unlikely(0, high, step, grid, alpha):
        low, high = high, 2 * high
    if high > most:
        # The next power of two cannot be judged, and only the largest count is left to ask.
        _refuse(not _unlikely(0, most, step, grid, alpha), "work_limit")
        high = most
    while high - low > 1:
        middle = (low + high) // 2
        low, high = ((low, middle) if _unlikely(0, middle, step, grid, alpha)
                     else (middle, high))
    return Fraction(high)


def _bound_judgement(claims: list[Claim], units: int) -> None:
    """Refuse a count of units that no judgement can answer even without an event."""
    for _, margin, _ in claims:
        _bound(units, _judgeable_units(margin))


def _needed_units(claim: Claim) -> tuple[Number, Number]:
    """Return the units without an event and the units that a safeguard needs at least."""
    safeguard, margin, alpha = claim
    count = _zero_event_units(margin, alpha)
    if isinstance(count, str):
        return count, count
    needed = max(count, Fraction(safeguard["minimum_units"]))
    _bound_judgement([claim], int(needed))
    return count, needed


def required_units(safeguards: list[Json]) -> Json:
    """Return the independent units that every safeguard needs at least."""
    rows = []
    for claim in _claims(safeguards):
        safeguard, _, alpha = claim
        count, needed = _needed_units(claim)
        rows.append({"safeguard_id": safeguard["safeguard_id"], "alpha": _text(alpha),
                     "zero_event_units": _counted(count),
                     "minimum_units": safeguard["minimum_units"], "units": _counted(needed)})
    return {"safeguards": rows, "gate": _gate(row["units"]["reason"] for row in rows
                                              if row["units"]["reason"])}


Units = dict[str, list[int | None]]


def _units_by_arm(observations: Any, names: set[str]) -> dict[tuple[str, str], Units]:
    """Collect the observed events of every block, with None for an unknown count."""
    result: dict[tuple[str, str], Units] = {}
    for row in delivery._records(observations):
        contract._fields(row, {"safeguard_id", "block_id", "arm_id", "events"})
        for name in ("safeguard_id", "block_id", "arm_id"):
            contract._identifier(row[name])
        _refuse(row["safeguard_id"] not in names, "unknown safeguard")
        events = _read(row["events"], lambda value: _count(value, 0))
        units = result.setdefault((row["safeguard_id"], row["arm_id"]), {})
        units.setdefault(row["block_id"], []).append(
            None if isinstance(events, str) else int(events))
    return result


def _harmed(units: Units) -> Number:
    """Count the blocks with an event. Several events in one block count once."""
    if any(None in events for events in units.values()):
        return _UNKNOWN_EVENT
    return Fraction(sum(any(events) for events in units.values()))


def _judge_claim(claim: Claim, arms: dict[str, Units], control: str, candidate: str) -> Json:
    """Compare the adverse limit of one safeguard with its margin.

    An absolute claim needs the exact comparison and a shown limit within the margin.
    """
    safeguard, margin, alpha = claim
    harmed = {arm: _harmed(units) for arm, units in arms.items()}
    limit: Number | None = None if all(arms.values()) else _NO_UNITS
    limit = limit or _unknown(*harmed.values())
    within = True
    if limit is None:
        events, units = int(harmed[candidate]), len(arms[candidate])
        limit = _limits(events, units, alpha)[1]
        if control in arms:
            limit -= _limits(int(harmed[control]), len(arms[control]), alpha)[0]
        else:
            _bound_binomial(events, units, margin.denominator)
            within = _unlikely(events, units, margin.numerator, margin.denominator, alpha)
        within = within and limit <= margin
    reasons = [_NO_UNITS] if limit == _NO_UNITS else [reason for reason, applies in (
        (_UNKNOWN_EVENT, limit == _UNKNOWN_EVENT), ("limit_above_margin", not within),
        ("units_below_minimum", min(map(len, arms.values())) < safeguard["minimum_units"]),
        ("units_differ", len({frozenset(units) for units in arms.values()}) > 1)) if applies]
    return {"safeguard_id": safeguard["safeguard_id"], "claim": safeguard["claim"],
            "margin": _text(margin), "alpha": _text(alpha),
            "minimum_units": safeguard["minimum_units"],
            "units": {arm: len(units) for arm, units in arms.items()},
            "events": {arm: _counted(count) for arm, count in harmed.items()},
            "limit": _observed(limit),
            "limit_percent": (_withheld(limit) if isinstance(limit, str)
                              else _known(_percent(limit))),
            "gate": _gate(reasons)}


def check_precision(safeguards: list[Json], observations: list[Json], *, control: str,
                    candidate: str) -> Json:
    """Check whether the observed blocks prove every safeguard within its margin.

    An absolute claim uses the candidate alone. A comparison uses the upper limit of the
    candidate less the lower limit of the control. Rows of another arm are not used.
    """
    claims = _claims(safeguards)
    contract._identifier(control)
    contract._identifier(candidate)
    _refuse(control == candidate, "control and candidate must differ")
    found = _units_by_arm(observations, {claim[0]["safeguard_id"] for claim in claims})
    rows = []
    for claim in claims:
        compared = claim[0]["claim"] == _COMPARATIVE
        arms = {arm: found.get((claim[0]["safeguard_id"], arm), {})
                for arm in (sorted((control, candidate)) if compared else [candidate])}
        rows.append(_judge_claim(claim, arms, control, candidate))
    return {"safeguards": rows,
            "gate": _gate(reason for row in rows for reason in row["gate"]["reasons"])}


# Realized net

def _read_entry(entry: Any) -> Number:
    """Check one entry and return its amount."""
    contract._fields(entry, _ENTRY_FIELDS)
    for name in ("entry_id", "basis", "unit"):
        contract._identifier(entry[name])
    contract._choice(entry["kind"], frozenset((_AVOIDED, *_CHARGES, _FORECAST, _RESERVE)))
    effects, expenses = _identifiers(entry["effect_ids"]), _identifiers(entry["expense_ids"])
    if entry["kind"] == _AVOIDED:
        _refuse(not effects, "an avoided cost needs an effect")
    else:
        _refuse(bool(effects or expenses), "only an avoided cost has effects and expenses")
    if entry["evidence_digest"] is not None:
        contract._hash(entry["evidence_digest"])
    return _read(entry["amount"])


def realized_net(entries: list[Json], *, basis: str, unit: str) -> Json:
    """Return the avoided costs less all charges, or no amount when one reason applies."""
    contract._identifier(basis)
    contract._identifier(unit)
    amounts = [_read_entry(entry) for entry in delivery._records(entries)]
    kinds = {entry["kind"] for entry in entries}
    effects = [effect for entry in entries for effect in entry["effect_ids"]]
    charges = {entry["entry_id"] for entry in entries if entry["kind"] in _CHARGES}
    named = {expense for entry in entries for expense in entry["expense_ids"]}
    # The recorded order. The first reason stands in the amounts.
    reasons = [reason for reason, applies in (
        ("no_entries", not entries),
        ("entry_repeated", len({entry["entry_id"] for entry in entries}) < len(entries)),
        ("forecast_refused", _FORECAST in kinds), ("reserve_refused", _RESERVE in kinds),
        ("basis_mismatch", any((entry["basis"], entry["unit"]) != (basis, unit)
                               for entry in entries)),
        ("amount_unknown", _unknown(*amounts) is not None),
        ("evidence_missing", any(entry["evidence_digest"] is None for entry in entries)),
        ("effect_overlap", len(set(effects)) < len(effects)),
        ("expense_missing", not named <= charges)) if applies]
    result = {"basis": basis, "unit": unit}
    gate = {"passed": not reasons, "reasons": reasons}
    if reasons:
        return {**result, **{name: _withheld(reasons[0]) for name in ("credited", "charged",
                                                                      "net")},
                "effect_ids": [], "expense_ids": [], "gate": gate}
    credited, charged = (sum((amount for entry, amount in zip(entries, amounts)
                              if (entry["kind"] == _AVOIDED) is avoided), Fraction(0))
                         for avoided in (True, False))
    return {**result, "credited": _observed(credited), "charged": _observed(charged),
            "net": _observed(credited - charged), "effect_ids": sorted(effects),
            "expense_ids": sorted(charges), "gate": gate}
