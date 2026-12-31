"""Check one frozen economic plan and derive its register, its gates and a single repeat.

The transform is pure. It opens no file and uses no clock or network. A digest proves
equal bytes and never who wrote them, so no result grants an authority.

Every check returns a record with `gate`, which is `{passed, reasons}`, and with the
details behind it. Only the admission of a contrast returns three named gates instead.
A malformed input raises `ValueError`. A valid input that does not meet a condition gives
a gate that is not passed.

Limits, because the record cannot show it or no rule decides with it:

- An earlier trial, an earlier repeat or an ordinary practice that the caller leaves out
  is not discovered. The history names no tasks of an earlier trial, so tasks that this
  plan uses again are not discovered either.
- The arms of teams and projects are frozen in the plan. Nothing here proves that they
  were assigned at random.
- A replication is admitted without an earlier confirmatory trial of the same release.
- A release digest is compared only for equality. What it names stays unknown.
- The name of a setting is an opaque ID. The part before its first `:` shows that it
  varies a field of the cell key, so another spelling such as `cache-policy` is not
  recognised.
- A repeat request that is older than the plan is not refused here. The view withholds support
  for it.
- `frozen_at` is taken as stated. Nothing here can know when a plan was really frozen.
  `frozen_digest` shows whether two plans differ in more than their revision and authority.
- `limits.max_attempts` is recorded and not enforced.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable
from fractions import Fraction
import hashlib
import itertools
from pathlib import Path
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
Verifier = Callable[[Json], bool]
Reasons = dict[str, bool]

STAGES = ("calibration", "single_factor", "interaction", "joint", "confirmatory", "replication")
ARM_ROLES = ("control", "ordinary_repeat", "shadow", "candidate")
COMPONENTS = ("supported", "doubtful", "not_applicable")
READING_MODES = ("full", "preset_sections", "targeted", "ordinary")
CACHE_STATES = ("cold", "repeated")
EXPOSURE_GROUPS = (*CACHE_STATES, "unknown", "mode_violation")
CONTROL_CLASSES = ("interface", "documentation", "repair", "multi_task_closure")
UNITS = ("task", "team", "project")
CLAIMS = ("absolute", "comparative")
CAUSES = ("external", "internal", "unknown")
ADVERSE_KINDS = ("lower_volume", "added_maintenance", "cache_mix", "rollback")
ORDER_METHOD = "seeded_permutations"
REPEAT_OPERATION = "repeat"
STRATUM_SEPARATOR = "+"

_FIRST_STAGES = ("calibration", "single_factor")
_COMPONENT_STAGES = ("single_factor", "interaction", "joint")
_RELEASE_STAGES = ("confirmatory", "replication")
_CONTROL_LIKE = ("ordinary_repeat", "shadow")

_PLAN_FIELDS = {"schema_version", "kind", "series_id", "project_id", "revision", "frozen_at",
                "stage", "environment", "arms", "contrast", "cells", "minimum_blocks", "blocks",
                "repetitions", "order", "controls", "statistics", "economics", "safeguards",
                "limits", "follow_up", "holdout", "authority"}
_ARM_FIELDS = {"arm_id", "role", "release_digest", "model", "effort", "permissions",
               "reading_mode", "mandatory_inputs_digest", "factors"}
_CONTRAST_FIELDS = {"control", "candidate", "required_arms", "basis", "unit",
                    "treatment_factors", "effect", "forecast", "falsifier", "main_role", "look"}
_CELL_KEY = ("task_class", "cache", "source_family", "difficulty", "model", "load_band")
_CONTROL_FIELDS = {"control_id", "class", "fault_digest", "alternative_digest",
                   "fault_detected", "alternative_accepted"}
_SAFEGUARD_FIELDS = {"safeguard_id", "outcome", "hard", "claim", "margin", "confidence", "unit",
                     "follow_up_ms", "multiplicity", "look", "interval_method", "minimum_units"}
# The only supported method of proof for a safeguard
_SAFEGUARD_METHOD = {"multiplicity": "bonferroni", "look": "single",
                     "interval_method": "exact_binomial"}
_HISTORY_FIELDS = {"series_id", "stage", "treatment_factors", "candidate_digest",
                   "holdout_family", "report_digest", "component"}
_REPEAT_FIELDS = {"schema_version", "kind", "plan_digest", "block_id", "cause",
                  "evidence_digest", "cost", "spent", "requested_at"}
_ASSIGNMENT_KEY = ("series_id", "project_id", "task_id", "input_digest", "arm_id", "repetition")
_ROW_FIELDS = {"assignment_id", "result_id", *_ASSIGNMENT_KEY, "block_id", "unit_id", "cell_id",
               "stratum_id", "position", "repeat_of"}

# Only these fields of an arm can be a treatment factor. No other field name is a setting.
_PLAIN_FACTORS = ("model", "effort", "reading_mode")
# Lists of the plan whose order has no meaning
_PLAN_SETS = (("arms",), ("arms", "permissions"), ("contrast", "required_arms"), ("cells",),
              ("blocks",), ("blocks", "units"), ("blocks", "units", "tasks"), ("controls",),
              ("economics", "adverse"), ("safeguards",), ("authority", "operations"),
              ("environment", "snapshots"), ("holdout", "prior_uses"))
# A correction may change only these fields. All others are frozen for the whole series.
_REVISED_FIELDS = ("revision", "authority")


def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _count(value: Any, minimum: int = 1) -> None:
    _refuse(contract.validate_counter(value) < minimum, "invalid count")


def _items(value: Any) -> list[Any]:
    _refuse(not delivery._records(value), "empty list")
    return value


def _identifiers(value: Any, what: str) -> None:
    for item in delivery._records(value):
        contract._identifier(item)
    delivery._unique(value, f"repeated {what}")


def _text(value: Any) -> None:
    _refuse(not isinstance(value, str) or not value.strip(), "invalid text")
    value.encode("utf-8")  # A lone surrogate raises a `ValueError`.


def _amount(value: Any) -> Fraction:
    return outcomes._comparison_amount(contract.validate_decimal(value))


def _weight(value: Any) -> Fraction:
    """Read a positive decimal or reduced fraction."""
    if isinstance(value, str) and "/" in value:
        weight = outcomes._comparison_amount(value)
        _refuse(value != str(weight), "a weight is not reduced")
    else:
        weight = _amount(value)
    _refuse(weight <= 0, "invalid weight")
    return weight


def _check_mix(weights: list[Any]) -> None:
    _refuse(sum(map(_weight, weights)) != 1, "weights do not sum to one")


def _observation(value: Any, check: Callable[[Any], Any]) -> None:
    if delivery._is_known_observation(value):
        check(value["value"])


def _boolean(value: Any) -> None:
    _refuse(type(value) is not bool, "invalid flag")


def _choice(value: Any, choices: Any) -> None:
    contract._choice(value, frozenset(choices))


def _reasons(check: Reasons) -> list[str]:
    return [reason for reason, applies in check.items() if applies]


def _gate(*checks: Reasons) -> Json:
    """Report every reason of equal checks once, in the order in which a check lists it."""
    reasons = [reason for reason in checks[0] if any(check[reason] for check in checks)]
    return {"passed": not reasons, "reasons": reasons}


# Plan

def _check_environment(environment: Any) -> None:
    contract._fields(environment, {"source_digest", "installed_digest", "harness",
                                   "harness_version", "snapshots"})
    contract._hash(environment["source_digest"])
    contract._hash(environment["installed_digest"])
    contract._identifier(environment["harness"])
    contract._identifier(environment["harness_version"])
    _identifiers(environment["snapshots"], "snapshot")


def _check_arm(arm: Any) -> None:
    contract._fields(arm, _ARM_FIELDS)
    for name in ("arm_id", "model", "effort"):
        contract._identifier(arm[name])
    _choice(arm["role"], ARM_ROLES)
    _choice(arm["reading_mode"], READING_MODES)
    contract._hash(arm["release_digest"])
    contract._hash(arm["mandatory_inputs_digest"])
    _identifiers(arm["permissions"], "permission")
    _refuse(not isinstance(arm["factors"], dict), "invalid factors")
    for name, value in arm["factors"].items():
        contract._identifier(name)
        contract._identifier(value)


def _check_contrast(contrast: Any) -> None:
    contract._fields(contrast, _CONTRAST_FIELDS)
    for name in ("control", "candidate", "basis", "unit", "main_role"):
        contract._identifier(contrast[name])
    _identifiers(contrast["required_arms"], "repeated arm")
    _amount(contrast["effect"])
    _text(contrast["forecast"])
    _text(contrast["falsifier"])
    _refuse(contrast["look"] != "single", "invalid look")
    _factor_list(contrast["treatment_factors"])


def _factor_list(names: Any) -> None:
    _identifiers(names, "factor")
    _refuse(names != sorted(names), "factors are not sorted")


def _check_stage_factors(stage: str, names: list[str]) -> None:
    count = len(names)
    valid = {"calibration": count == 0, "single_factor": count == 1, "interaction": count >= 2,
             "joint": count >= 2, "confirmatory": count >= 1, "replication": count >= 1}
    _refuse(not valid[stage], "number of factors does not fit the stage")


def _check_stage_roles(stage: str, arms: list[Json], contrast: Json) -> None:
    roles = Counter(arm["role"] for arm in arms)
    by_id = {arm["arm_id"]: arm for arm in arms}
    _refuse(set(contrast["required_arms"]) != set(by_id), "an arm is not required or not defined")
    _refuse(contrast["control"] not in by_id or contrast["candidate"] not in by_id,
            "unknown contrast arm")
    _refuse(roles["control"] != 1 or by_id[contrast["control"]]["role"] != "control",
            "the contrast needs exactly one control")
    compared = "ordinary_repeat" if stage == "calibration" else "candidate"
    _refuse(by_id[contrast["candidate"]]["role"] != compared, "invalid role of the candidate")
    if stage == "calibration":
        _refuse(roles != {"control": 1, "ordinary_repeat": 1}, "invalid arms of a calibration")
    if stage in _RELEASE_STAGES:
        _refuse(roles != {"control": 1, "shadow": 1, "candidate": 1}, "invalid arms of a release")


def _is_cell_field(name: str) -> bool:
    """Tell whether a setting, also that of one role, would vary a field of the cell key.

    The model is the exception: its cell field is null while a model is a factor.
    """
    field = name.partition(":")[0]
    return field in _CELL_KEY and field != "model"


def _check_factor_names(arms: list[Json], contrast: Json) -> None:
    """Give every setting exactly one name, and every listed name a value in all arms."""
    refused = {f"{name}:{role}" for name in ("model", "effort")
               for role in (contrast["main_role"], "")} | _ARM_FIELDS
    named = set(contrast["treatment_factors"]) - set(_PLAIN_FACTORS)
    _refuse(any(arm["factors"].keys() & refused or named - arm["factors"].keys()
                or any(map(_is_cell_field, arm["factors"])) for arm in arms),
            "factor_name_invalid")


def _settings(arm: Json) -> Json:
    return {**{name: arm[name] for name in _PLAIN_FACTORS}, **arm["factors"]}


def _differences(first: Json, second: Json) -> set[str]:
    left, right = _settings(first), _settings(second)
    return {name for name in left.keys() | right.keys() if left.get(name) != right.get(name)}


def _check_factors(arms: list[Json], contrast: Json) -> None:
    _check_factor_names(arms, contrast)
    by_id = {arm["arm_id"]: arm for arm in arms}
    control = by_id[contrast["control"]]
    names = set(contrast["treatment_factors"])
    changed = _differences(control, by_id[contrast["candidate"]])
    altered = any(_differences(control, arm) for arm in arms if arm["role"] in _CONTROL_LIKE)
    _refuse(altered or not changed <= names, "factor_undeclared")
    _refuse(not names <= changed, "factor_unchanged")
    _refuse(any(set(arm["permissions"]) != set(control["permissions"]) for arm in arms),
            "permissions_differ")


def _is_model(name: str) -> bool:
    return name == "model" or name.startswith("model:")


def _check_cells(cells: Any, arms: list[Json], factors: list[str]) -> None:
    varied = any(_is_model(name) for name in factors)
    for cell in _items(cells):
        contract._fields(cell, {"cell_id", "weight", *_CELL_KEY})
        contract._identifier(cell["cell_id"])
        _refuse(STRATUM_SEPARATOR in cell["cell_id"], "invalid cell identifier")
        _choice(cell["cache"], CACHE_STATES)
        for name in ("task_class", "source_family", "difficulty", "load_band"):
            contract._identifier(cell[name])
        if varied:
            _refuse(cell["model"] is not None, "a treatment factor is part of a cell key")
        else:
            _refuse(any(arm["model"] != cell["model"] for arm in arms),
                    "a cell names another model than its arms")
    delivery._unique((cell["cell_id"] for cell in cells), "repeated cell")
    delivery._unique((tuple(cell[name] for name in _CELL_KEY) for cell in cells),
                     "repeated cell key")
    _check_mix([cell["weight"] for cell in cells])


def _tasks(block: Json) -> list[Json]:
    return [task for unit in block["units"] for task in unit["tasks"]]


def _stratum(block: Json) -> str:
    return STRATUM_SEPARATOR.join(sorted({task["cell_id"] for task in _tasks(block)}))


def _check_unit(unit: Any, cells: set[str]) -> None:
    contract._fields(unit, {"unit_id", "arm", "tasks"})
    contract._identifier(unit["unit_id"])
    for task in _items(unit["tasks"]):
        contract._fields(task, {"task_id", "input_digest", "cell_id"})
        contract._identifier(task["task_id"])
        contract._hash(task["input_digest"])
        _choice(task["cell_id"], cells)


def _check_block(block: Any, cells: set[str], required: set[str]) -> None:
    contract._fields(block, {"block_id", "unit", "isolation_evidence", "units"})
    contract._identifier(block["block_id"])
    _choice(block["unit"], UNITS)
    for unit in _items(block["units"]):
        _check_unit(unit, cells)
    shared = block["unit"] == "task"
    if shared or block["isolation_evidence"] is not None:
        contract._hash(block["isolation_evidence"])
    if shared:
        _refuse(any(unit["arm"] is not None for unit in block["units"]),
                "a task unit receives every arm")
        delivery._unique((task["task_id"] for task in _tasks(block)), "repeated task")
        return
    for unit in block["units"]:
        _choice(unit["arm"], required)
    covered = {(unit["arm"], task["cell_id"]) for unit in block["units"]
               for task in unit["tasks"]}
    _refuse(covered != set(itertools.product(required, {cell for _, cell in covered})),
            "a block lacks an arm or a cell of an arm")
    delivery._unique(((unit["arm"], task["task_id"]) for unit in block["units"]
                      for task in unit["tasks"]), "repeated assignment")
    identities = {(task["task_id"], task["input_digest"], task["cell_id"])
                  for task in _tasks(block)}
    delivery._unique((identity[0] for identity in identities),
                     "a matched task has two inputs or cells")


def _check_blocks(plan: Json) -> None:
    cells = {cell["cell_id"] for cell in plan["cells"]}
    required = set(plan["contrast"]["required_arms"])
    for block in _items(plan["blocks"]):
        _check_block(block, cells, required)
    blocks = plan["blocks"]
    delivery._unique((block["block_id"] for block in blocks), "repeated block")
    delivery._unique((unit["unit_id"] for block in blocks for unit in block["units"]),
                     "repeated unit")
    delivery._unique((task_id for block in blocks
                      for task_id in {task["task_id"] for task in _tasks(block)}), "repeated task")


def _check_minimum(minimum: Any, strata: set[str]) -> None:
    # A stratum without a minimum is valid here and withholds the interval later.
    _refuse(not isinstance(minimum, dict) or not minimum.keys() <= strata, "unknown stratum")
    for value in minimum.values():
        _count(value)


def _check_controls(controls: Any) -> None:
    for control in delivery._records(controls):
        contract._fields(control, _CONTROL_FIELDS)
        contract._identifier(control["control_id"])
        _choice(control["class"], CONTROL_CLASSES)
        contract._hash(control["fault_digest"])
        contract._hash(control["alternative_digest"])
        _refuse(control["fault_digest"] == control["alternative_digest"],
                "a fault cannot be a correct alternative")
        _observation(control["fault_detected"], _boolean)
        _observation(control["alternative_accepted"], _boolean)
    delivery._unique((control["control_id"] for control in controls), "repeated control")


def _check_size(size: Any, strata: set[str]) -> None:
    costs = ("contrast_cost", "shadow_cost", "safeguard_cost")
    contract._fields(size, {"size_id", "allocation", *costs})
    contract._identifier(size["size_id"])
    _refuse(not isinstance(size["allocation"], dict) or size["allocation"].keys() != strata,
            "an allocation needs every stratum")
    for value in size["allocation"].values():
        _count(value)
    for name in costs:
        _amount(size[name])


def _check_statistics(statistics: Any, stage: str, strata: set[str]) -> None:
    contract._fields(statistics, {"seed", "draws", "simulations", "target_power",
                                  "calibration_digest", "sizes"})
    _count(statistics["seed"], 0)
    _count(statistics["draws"])
    _count(statistics["simulations"])
    _refuse(not 0 < _amount(statistics["target_power"]) <= 1, "invalid target power")
    if stage != "calibration" or statistics["calibration_digest"] is not None:
        contract._hash(statistics["calibration_digest"])
    for size in _items(statistics["sizes"]):
        _check_size(size, strata)
    totals = [sum(size["allocation"].values()) for size in statistics["sizes"]]
    delivery._unique((size["size_id"] for size in statistics["sizes"]), "repeated size")
    _refuse(any(later <= earlier for earlier, later in zip(totals, totals[1:])),
            "sizes do not ascend")


def _check_economics(economics: Any, cells: set[str]) -> None:
    contract._fields(economics, {"risk_reserve", "acceptance_forecast", "horizon", "adverse"})
    _amount(economics["risk_reserve"])
    _observation(economics["acceptance_forecast"], _count)
    _text(economics["horizon"])
    for scenario in _items(economics["adverse"]):
        contract._fields(scenario, {"kind", "value"})
        _choice(scenario["kind"], ADVERSE_KINDS)
    adverse = {scenario["kind"]: scenario["value"] for scenario in economics["adverse"]}
    _refuse(len(economics["adverse"]) != len(ADVERSE_KINDS) or len(adverse) != len(ADVERSE_KINDS),
            "one adverse scenario of each kind is needed")
    _count(adverse["lower_volume"])
    forecast = economics["acceptance_forecast"]["value"]
    _refuse(forecast is not None and adverse["lower_volume"] >= forecast,
            "the lower volume is not lower")
    _amount(adverse["added_maintenance"])
    _amount(adverse["rollback"])
    mix = adverse["cache_mix"]
    _refuse(not isinstance(mix, dict) or mix.keys() != cells, "a mix needs every cell")
    _check_mix(list(mix.values()))


def _check_safeguards(safeguards: Any) -> None:
    for safeguard in _items(safeguards):
        contract._fields(safeguard, _SAFEGUARD_FIELDS)
        for name in ("safeguard_id", "outcome", "unit"):
            contract._identifier(safeguard[name])
        _boolean(safeguard["hard"])
        _choice(safeguard["claim"], CLAIMS)
        _refuse(_amount(safeguard["margin"]) >= 1, "a margin allows every harm")
        _refuse(not 0 < _amount(safeguard["confidence"]) < 1, "invalid confidence")
        _refuse(any(safeguard[name] != value for name, value in _SAFEGUARD_METHOD.items()),
                "unsupported method of a safeguard")
        _count(safeguard["follow_up_ms"])
        _count(safeguard["minimum_units"])
    delivery._unique((safeguard["safeguard_id"] for safeguard in safeguards), "repeated safeguard")


def _check_limits(plan: Json) -> None:
    limits, holdout, authority = plan["limits"], plan["holdout"], plan["authority"]
    contract._fields(limits, {"budget", "max_attempts", "max_mean_delay_ms"})
    _amount(limits["budget"])
    _count(limits["max_attempts"])
    _observation(limits["max_mean_delay_ms"], lambda value: _count(value, 0))
    contract._fields(plan["follow_up"], {"duration_ms"})
    _count(plan["follow_up"]["duration_ms"])
    contract._fields(holdout, {"family", "custodian", "prior_uses"})
    contract._identifier(holdout["family"])
    contract._identifier(holdout["custodian"])
    _identifiers(holdout["prior_uses"], "use")
    contract._fields(authority, {"authority_id", "digest", "operations", "budget", "expires_at"})
    contract._identifier(authority["authority_id"])
    contract._hash(authority["digest"])
    _identifiers(authority["operations"], "operation")
    _amount(authority["budget"])
    contract._timestamp(authority["expires_at"])


def _check_head(plan: Any) -> None:
    contract._fields(plan, _PLAN_FIELDS)
    contract._version(plan["schema_version"])
    _refuse(plan["kind"] != "economics_plan", "invalid kind")
    contract._identifier(plan["series_id"])
    contract._identifier(plan["project_id"])
    _count(plan["revision"])
    _count(plan["repetitions"])
    contract._timestamp(plan["frozen_at"])
    _choice(plan["stage"], STAGES)
    _refuse(plan["order"] != ORDER_METHOD, "unsupported order")


def validate_plan(plan: Any) -> Json:
    """Return a valid plan unchanged or raise `ValueError`.

    Authority, expiry, use of the holdout and admission are gates and are not checked here.
    """
    _check_head(plan)
    _check_environment(plan["environment"])
    for arm in _items(plan["arms"]):
        _check_arm(arm)
    delivery._unique((arm["arm_id"] for arm in plan["arms"]), "repeated arm")
    _check_contrast(plan["contrast"])
    factors = plan["contrast"]["treatment_factors"]
    _check_stage_roles(plan["stage"], plan["arms"], plan["contrast"])
    _check_factors(plan["arms"], plan["contrast"])
    _check_stage_factors(plan["stage"], factors)
    _check_cells(plan["cells"], plan["arms"], factors)
    _check_blocks(plan)
    strata = {_stratum(block) for block in plan["blocks"]}
    _check_minimum(plan["minimum_blocks"], strata)
    _check_controls(plan["controls"])
    _check_statistics(plan["statistics"], plan["stage"], strata)
    _check_economics(plan["economics"], {cell["cell_id"] for cell in plan["cells"]})
    _check_safeguards(plan["safeguards"])
    _check_limits(plan)
    return plan


def plan_digest(plan: Any) -> str:
    """Return the digest of a valid plan for any order of its unordered lists."""
    return contract.content_id(validate_plan(plan), set_paths=_PLAN_SETS)


def frozen_digest(plan: Any) -> str:
    """Return the digest of what every revision of a series must keep.

    That is the valid plan without its revision and authority, for any order of its unordered
    lists and any notation of the same frozen time.
    """
    content = {name: value for name, value in validate_plan(plan).items()
               if name not in _REVISED_FIELDS}
    whole, fraction = contract._instant(plan["frozen_at"])
    content["frozen_at"] = f"{whole}.{fraction}Z" if fraction else f"{whole}Z"
    return contract.content_id(content, set_paths=[
        path for path in _PLAN_SETS if path[0] not in _REVISED_FIELDS])


# Register and order

def _blocks_by_stratum(plan: Json) -> dict[str, list[str]]:
    """List the blocks of every stratum in their seeded rank."""
    seed = plan["statistics"]["seed"]

    def rank(block_id: str) -> tuple[str, str]:
        text = f"{seed}:order:{block_id}"
        return hashlib.sha256(text.encode("utf-8")).hexdigest(), block_id

    strata: dict[str, list[str]] = defaultdict(list)
    for block in plan["blocks"]:
        strata[_stratum(block)].append(block["block_id"])
    return {stratum: sorted(strata[stratum], key=rank) for stratum in sorted(strata)}


def _permutations(plan: Json) -> list[tuple[str, ...]]:
    return list(itertools.permutations(sorted(plan["contrast"]["required_arms"])))


def _arm_orders(plan: Json) -> dict[str, tuple[str, ...]]:
    orders = _permutations(plan)
    return {block_id: orders[number % len(orders)]
            for blocks in _blocks_by_stratum(plan).values()
            for number, block_id in enumerate(blocks)}


def _identity(prefix: str, purpose: str, key: Json) -> str:
    data = purpose.encode("ascii") + b":" + contract.canonical_bytes(key)
    return prefix + hashlib.sha256(data).hexdigest()[:32]


def _row(plan: Json, block: Json, unit: Json, task: Json, arms: tuple[str, ...], arm_id: str,
         repetition: int) -> Json:
    key = {"series_id": plan["series_id"], "project_id": plan["project_id"],
           "task_id": task["task_id"], "input_digest": task["input_digest"],
           "arm_id": arm_id, "repetition": repetition}
    return {"assignment_id": _identity("a-", "assignment", key),
            "result_id": _identity("r-", "result", key), **key,
            "block_id": block["block_id"], "unit_id": unit["unit_id"],
            "cell_id": task["cell_id"], "stratum_id": _stratum(block),
            "position": arms.index(arm_id), "repeat_of": None}


def _rows(plan: Json) -> list[Json]:
    orders = _arm_orders(plan)
    rows = [_row(plan, block, unit, task, orders[block["block_id"]], arm_id, repetition)
            for block in plan["blocks"]
            for unit in block["units"]
            for task in unit["tasks"]
            for arm_id in ([unit["arm"]] if unit["arm"] is not None
                           else orders[block["block_id"]])
            for repetition in range(1, plan["repetitions"] + 1)]
    return sorted(rows, key=lambda row: (row["stratum_id"], row["block_id"], row["repetition"],
                                         row["position"], row["unit_id"], row["task_id"]))


def build_register(plan: Any) -> Json:
    """Return one row for each assignment of the plan, before any attempt exists."""
    digest = plan_digest(plan)
    return {"schema_version": 1, "kind": "economics_register", "series_id": plan["series_id"],
            "project_id": plan["project_id"], "plan_digest": digest, "rows": _rows(plan)}


def check_order(plan: Any) -> Json:
    """Require every permutation of the arms in every stratum and report each use.

    Blocks take the permutations in turn, so two uses never differ by more than one.
    """
    validate_plan(plan)
    orders = _permutations(plan)
    uses = []
    for stratum, blocks in _blocks_by_stratum(plan).items():
        counts = Counter(number % len(orders) for number in range(len(blocks)))
        uses += [{"stratum_id": stratum, "arm_ids": list(order), "count": counts[number]}
                 for number, order in enumerate(orders)]
    return {"gate": _gate({"order_unbalanced": any(use["count"] == 0 for use in uses)}),
            "uses": uses}


# Gates over the frozen plan

def _control_checks(control: Json | None) -> Reasons:
    seen = [] if control is None else [control[name]["value"] for name in
                                       ("fault_detected", "alternative_accepted")]
    return {"control_missing": control is None, "fault_missed": seen[:1] == [False],
            "alternative_rejected": seen[1:] == [False], "control_unknown": None in seen}


def check_controls(plan: Any) -> Json:
    """Require a working control for every class of fault.

    A class without a control has one row with the control ID null.
    """
    validate_plan(plan)
    controls = sorted(plan["controls"], key=lambda control: control["control_id"])
    listed = [(name, control) for name in CONTROL_CLASSES
              for control in [item for item in controls if item["class"] == name] or [None]]
    checks = [_control_checks(control) for _, control in listed]
    rows = [{"class": name, "control_id": control and control["control_id"],
             "reasons": _reasons(check)} for (name, control), check in zip(listed, checks)]
    return {"gate": _gate(*checks), "controls": rows}


def check_reading_modes(plan: Any) -> Json:
    """Require equal mandatory inputs and the ordinary reading practice as control.

    The gate says nothing about any other setting of the control arm.
    """
    validate_plan(plan)
    modes = {arm["arm_id"]: arm["reading_mode"]
             for arm in sorted(plan["arms"], key=lambda arm: arm["arm_id"])}
    ordinary = "ordinary" if "ordinary" in modes.values() else "full"
    gate = _gate({
        "mandatory_inputs_differ":
            len({arm["mandatory_inputs_digest"] for arm in plan["arms"]}) != 1,
        "ordinary_control_missing": modes[plan["contrast"]["control"]] != ordinary})
    return {"gate": gate, "modes": modes}


# Actual exposure

_EXPOSURE_CHECKS: dict[str, Callable[[Any], None]] = {
    "cache": lambda value: _choice(value, CACHE_STATES),
    "reading_mode": lambda value: _choice(value, READING_MODES),
    "position": lambda value: _count(value, 0)}


def _repeat_rows(plan: Json, block_id: str) -> list[Json]:
    rows = []
    for row in _rows(plan):
        if row["block_id"] == block_id:
            key = {name: row[name] for name in _ASSIGNMENT_KEY}
            key["repetition"] += plan["repetitions"]
            rows.append({**row, **key, "assignment_id": _identity("a-", "assignment", key),
                         "result_id": _identity("r-", "result", key),
                         "repeat_of": row["assignment_id"]})
    return rows


def _checked_repeats(plan: Json, repeats: Any) -> list[Json]:
    """Accept only complete repeats, exactly as this plan derives them."""
    listed = delivery._records(list(repeats) if isinstance(repeats, tuple) else repeats)
    for row in listed:
        contract._fields(row, _ROW_FIELDS)
        _refuse(any(value is not None and type(value) not in (str, int)
                    for value in row.values()), "invalid repeat")
        contract._identifier(row["block_id"])
    expected = [row for block_id in sorted({row["block_id"] for row in listed})
                for row in _repeat_rows(plan, block_id)]
    given, derived = (sorted(contract.canonical_bytes(row) for row in rows)
                      for rows in (listed, expected))
    _refuse(given != derived, "invalid repeat")
    return expected


def _checked_exposure(observations: Any, known: set[str]) -> dict[str, Json]:
    for row in delivery._records(observations):
        contract._fields(row, {"assignment_id", *_EXPOSURE_CHECKS})
        _choice(row["assignment_id"], known)
        for name, check in _EXPOSURE_CHECKS.items():
            _observation(row[name], check)
    delivery._unique((row["assignment_id"] for row in observations), "repeated assignment")
    return {row["assignment_id"]: row for row in observations}


def _exposure_checks(seen: Json | None, assigned: Json) -> Reasons:
    values = {name: seen[name]["value"] if seen else None for name in _EXPOSURE_CHECKS}
    differs = {name: value not in (None, assigned[name]) for name, value in values.items()}
    return {"exposure_missing": seen is None,
            "exposure_unknown": seen is not None and None in values.values(),
            "cache_differs": differs["cache"], "mode_violation": differs["reading_mode"],
            "order_differs": differs["position"]}


def _exposure_row(row: Json, seen: Json | None, check: Reasons) -> Json:
    absent = {"value": None, "reason": "exposure_missing"}
    actual = {name: dict(seen[name] if seen else absent) for name in _EXPOSURE_CHECKS}
    group = actual["cache"]["value"]
    if check["mode_violation"]:
        group = "mode_violation"
    elif group is None or actual["reading_mode"]["value"] is None:
        group = "unknown"
    return {"assignment_id": row["assignment_id"], "arm_id": row["arm_id"], "group": group,
            **actual, "reasons": _reasons(check)}


def classify_exposure(plan: Any, observations: Any, repeats: Any = ()) -> Json:
    """Group every assignment by its actual exposure and keep the assigned arm.

    The groups are disjoint and together hold every assignment and every planned repeat.
    """
    validate_plan(plan)
    rows = _rows(plan) + _checked_repeats(plan, repeats)
    seen = _checked_exposure(observations, {row["assignment_id"] for row in rows})
    modes = {arm["arm_id"]: arm["reading_mode"] for arm in plan["arms"]}
    caches = {cell["cell_id"]: cell["cache"] for cell in plan["cells"]}
    checks = [_exposure_checks(seen.get(row["assignment_id"]),
                               {"cache": caches[row["cell_id"]],
                                "reading_mode": modes[row["arm_id"]],
                                "position": row["position"]}) for row in rows]
    classified = [_exposure_row(row, seen.get(row["assignment_id"]), check)
                  for row, check in zip(rows, checks)]
    groups = {name: [row["assignment_id"] for row in classified if row["group"] == name]
              for name in EXPOSURE_GROUPS}
    return {"gate": _gate(*checks), "groups": groups, "rows": classified}


# Admission of a contrast

def _checked_history(plan: Json, history: Any) -> list[Json]:
    for row in delivery._records(history):
        contract._fields(row, _HISTORY_FIELDS)
        contract._identifier(row["series_id"])
        contract._identifier(row["holdout_family"])
        contract._hash(row["candidate_digest"])
        contract._hash(row["report_digest"])
        _choice(row["stage"], STAGES)
        _choice(row["component"], COMPONENTS)
        _factor_list(row["treatment_factors"])
        _check_stage_factors(row["stage"], row["treatment_factors"])
        _refuse((row["component"] == "not_applicable") == (row["stage"] in _COMPONENT_STAGES),
                "component does not fit the stage")
        _refuse(row["series_id"] == plan["series_id"], "a series cannot be its own evidence")
    delivery._unique((row["report_digest"] for row in history), "repeated report")
    return history


def _is_verified(record: Json, verify: Verifier) -> bool:
    return verify(dict(record)) is True


def _admission(plan: Json, history: list[Json], verify: Verifier) -> Reasons:
    later = plan["stage"] not in _FIRST_STAGES
    factors = plan["contrast"]["treatment_factors"] if later else []
    trials = [[row for row in history
               if row["stage"] == "single_factor" and row["treatment_factors"] == [factor]]
              for factor in factors]
    supported = [[row for row in rows if row["component"] == "supported"] for rows in trials]
    return {"single_factor_missing": not all(trials),
            "history_unverified": any(rows and not any(_is_verified(row, verify) for row in rows)
                                      for rows in supported),
            "contributor_doubtful": any(row["component"] == "doubtful"
                                        and set(row["treatment_factors"]) <= set(factors)
                                        for row in history)}


def admit_contrast(plan: Any, history: Any, verify: Verifier) -> Json:
    """Return the gates of admission, exact release and holdout for the stage of the plan.

    A favorable earlier trial counts only when `verify` accepts it. An adverse one and every
    earlier use of the holdout always count.
    """
    validate_plan(plan)
    rows = _checked_history(plan, history)
    contrast = plan["contrast"]
    digest = next(arm["release_digest"] for arm in plan["arms"]
                  if arm["arm_id"] == contrast["candidate"])
    reused = [row for row in rows if row["holdout_family"] == plan["holdout"]["family"]]
    tuned = (plan["stage"] in _RELEASE_STAGES
             and any(row["candidate_digest"] != digest for row in reused))
    used = bool(reused or plan["holdout"]["prior_uses"])
    return {"admission": _gate(_admission(plan, rows, verify)),
            "release": _gate({"release_not_exact": tuned}),
            "holdout": _gate({"holdout_used": used})}


# Repeat of a disrupted block

def _check_request(plan: Json, request: Any) -> None:
    contract._fields(request, _REPEAT_FIELDS)
    contract._version(request["schema_version"])
    _refuse(request["kind"] != "economics_repeat_request", "invalid kind")
    contract._hash(request["plan_digest"])
    _choice(request["block_id"], [block["block_id"] for block in plan["blocks"]])
    _choice(request["cause"], CAUSES)
    contract._hash(request["evidence_digest"])
    _observation(request["cost"], _amount)
    _observation(request["spent"], _amount)
    contract._timestamp(request["requested_at"])


def _budget_checks(plan: Json, request: Json) -> Reasons:
    amounts = [request["cost"]["value"], request["spent"]["value"]]
    budget = min(_amount(plan["limits"]["budget"]), _amount(plan["authority"]["budget"]))
    unknown = None in amounts
    return {"amount_unknown": unknown,
            "budget_exceeded": not unknown and sum(map(_amount, amounts)) > budget}


def plan_repeat(plan: Any, request: Any, verify: Verifier, repeats: Any = ()) -> Json:
    """Return new linked assignments for one externally disrupted block, or the refusal.

    `repeats` holds the rows of all earlier repeats of this series.
    """
    digest = plan_digest(plan)
    _check_request(plan, request)
    earlier = {row["block_id"] for row in _checked_repeats(plan, repeats)}
    authority = plan["authority"]
    expired = (contract._instant(request["requested_at"])
               >= contract._instant(authority["expires_at"]))
    gate = _gate({"plan_differs": request["plan_digest"] != digest,
                  "cause_not_external": request["cause"] != "external",
                  "request_unverified": not _is_verified(request, verify),
                  "repeat_used": request["block_id"] in earlier,
                  "operation_not_authorized": REPEAT_OPERATION not in authority["operations"],
                  "authority_unverified": not _is_verified(authority, verify),
                  "authority_expired": expired, **_budget_checks(plan, request)})
    return {"gate": gate, "block_id": request["block_id"],
            "rows": _repeat_rows(plan, request["block_id"]) if gate["passed"] else []}
