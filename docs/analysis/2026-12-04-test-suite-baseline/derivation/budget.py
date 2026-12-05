"""Predict the parallel makespan of the test set from measured contended unit times.

Model (stated in the baseline record):
- The sequential profile gives each unit's solo wall time per interpreter. A full parallel run
  of CPython 3.12.16 gives each unit's contended wall time on the same host; their ratio is
  the unit's contention slowdown. A unit's contended time under an interpreter is its solo
  time under that interpreter multiplied by that slowdown, and it runs for exactly that long:
  no further processor sharing is applied, because the slowdown already contains it.
- A sharded unit's shards take the contended durations measured for each shard, scaled for
  CPython 3.14 by the ratio of the unit's solo times.
- The validator runs its prefix, then its acceptance groups on its slots, then its tail. Each
  group's contended time is its solo time multiplied by its own measured slowdown; the
  prefix and the tail are scaled the same way. Groups start in the declared start order
  (the first groups, then the others in registration order) on the first free validator slot.
- jobs = 8. A unit takes min(slots, jobs) slots; an exclusive unit starts only when nothing
  runs and blocks every other start while it runs. When a slot is free the admissible waiting
  item with the largest expected_seconds starts (ties in test-set order); shards are separate
  items with the unit's slots. A unit starts only while the running units' memory_mib plus
  its own stays within 80 % of MemAvailable, unless nothing runs.
- A non-exclusive capture helper suite runs beside other units; its contended time is its solo
  time multiplied by the slowest of its runs beside one CPU-bound process per usable CPU,
  divided by its solo time under the interpreter of those runs. An exclusive one runs alone
  with its measured slowdown.
- The scenarios add the levers one at a time to the measured run. Every scenario is also
  computed with all contended times 10 % longer, as a sensitivity, and with 2700 MiB available.
Usage: python3 budget.py <sequential report 3.12.16> <sequential report 3.14>
       <sequential validator stdout 3.12.16> <parallel report 3.12.16>
       <parallel validator stdout 3.12.16> <budget-plan.json> <out.json>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SOLO = {"3.12.16": json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")),
        "3.14": json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))}
SOLO_VALIDATOR_LOG = Path(sys.argv[3]).read_text(encoding="utf-8", errors="replace")
CONTENDED = json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))
CONTENDED_VALIDATOR_LOG = Path(sys.argv[5]).read_text(encoding="utf-8", errors="replace")
PLAN = json.loads(Path(sys.argv[6]).read_text(encoding="utf-8"))
JOBS = 8
VERSIONS = ("3.12.16", "3.14")


def units_of(report: dict) -> dict[str, dict]:
    return {unit["id"]: unit for unit in report["units"]}


def group_times(report: dict) -> dict[str, float]:
    return {group["name"]: group["time_ms"] / 1000 for group in report["validator_groups"]}


def prefix_and_tail(log: str, groups: set[str]) -> tuple[float, float]:
    """Return the validator's time before its first and after its last acceptance group."""
    results, pending = [], None
    for line in log.split("\n"):
        match = re.match(r"^\[(PASS|FAIL|SKIP)\] (.*?)(?:: .*)?$", line)
        if match:
            pending = match.group(2)
            continue
        timed = re.match(r"^  time_ms=(\d+)$", line)
        if timed and pending is not None:
            results.append((pending, int(timed.group(1)) / 1000))
            pending = None
    first = min(index for index, (name, _) in enumerate(results) if name in groups)
    last = max(index for index, (name, _) in enumerate(results) if name in groups)
    inline = sum(seconds for name, seconds in results[first:last + 1] if name not in groups)
    return sum(seconds for _, seconds in results[:first]) + inline, sum(seconds for _, seconds in results[last + 1:])


SOLO_UNITS = {version: units_of(SOLO[version]) for version in VERSIONS}
CONTENDED_UNITS = units_of(CONTENDED)
GROUP_NAMES = [group["name"] for group in CONTENDED["validator_groups"]]
SOLO_GROUPS = {version: group_times(SOLO[version]) for version in VERSIONS}
CONTENDED_GROUPS = group_times(CONTENDED)
SOLO_PREFIX, SOLO_TAIL = prefix_and_tail(SOLO_VALIDATOR_LOG, set(GROUP_NAMES))
CONTENDED_PREFIX, CONTENDED_TAIL = prefix_and_tail(CONTENDED_VALIDATOR_LOG, set(GROUP_NAMES))


def slowdowns() -> dict[str, float]:
    """Return each unit's contended-to-solo wall ratio under CPython 3.12.16."""
    return {unit: round(CONTENDED_UNITS[unit]["duration_seconds"] / SOLO_UNITS["3.12.16"][unit]["duration_seconds"], 3)
            for unit in PLAN["units"]}


def validator_phases(version: str, start_order: list[str]) -> tuple[float, list[tuple[str, float]], float]:
    """Return the contended prefix, groups in start order and tail of the validator."""
    solo = SOLO_UNITS[version]["contract-validator"]["duration_seconds"]
    groups = SOLO_GROUPS[version]
    if version == "3.12.16":
        prefix, tail = SOLO_PREFIX, SOLO_TAIL
    else:
        # Only the CPython 3.12.16 validator log is kept: split the 3.14 time outside the
        # groups in the same proportion.
        outside = max(solo - sum(groups.values()), 0.0)
        share = SOLO_PREFIX / (SOLO_PREFIX + SOLO_TAIL)
        prefix, tail = outside * share, outside * (1 - share)
    contended = [(name, groups[name] * CONTENDED_GROUPS[name] / SOLO_GROUPS["3.12.16"][name])
                 for name in start_order]
    return prefix * CONTENDED_PREFIX / SOLO_PREFIX, contended, tail * CONTENDED_TAIL / SOLO_TAIL


def start_order(first: list[str]) -> list[str]:
    return [name for name in first if name in GROUP_NAMES] + [name for name in GROUP_NAMES if name not in first]


def items_for(version: str, plan: dict, factor: float) -> list[dict]:
    ratio = slowdowns()
    items = []
    for order, (unit, spec) in enumerate(plan["units"].items()):
        base = {"order": order, "slots": min(spec["slots"], JOBS), "expected": spec["expected_seconds"],
                "exclusive": spec["exclusive"], "memory": spec["memory_mib"]}
        if spec["kind"] == "validator":
            prefix, groups, tail = validator_phases(version, start_order(plan["validator_first_groups"]))
            items.append(dict(base, id=unit, validator=(prefix * factor, [(name, seconds * factor) for name, seconds in groups],
                                                        tail * factor)))
            continue
        if spec["shards"] > 1:
            scale = (SOLO_UNITS[version][unit]["duration_seconds"]
                     / SOLO_UNITS["3.12.16"][unit]["duration_seconds"])
            for shard in CONTENDED_UNITS[unit]["shards"]:
                items.append(dict(base, id=f"{unit}.{shard['index']}", order=order + shard["index"] / 100,
                                  work=shard["duration_seconds"] * scale * factor))
            continue
        slowdown = ratio[unit]
        if unit == "capture-output" and not spec["exclusive"]:
            loaded = PLAN["capture_output_loaded"]
            slowdown = max(loaded["wall_seconds"]) / SOLO_UNITS[loaded["interpreter"]][unit]["duration_seconds"]
        items.append(dict(base, id=unit, work=SOLO_UNITS[version][unit]["duration_seconds"] * slowdown * factor))
    return items


def simulate(items: list[dict], mem_available: float, dt: float = 0.05) -> tuple[float, dict]:
    waiting = sorted(items, key=lambda item: (-item["expected"], item["order"]))
    running: list[dict] = []
    finished: dict[str, tuple[float, float]] = {}
    now = 0.0
    while waiting or running:
        used = sum(item["slots"] for item in running)
        exclusive_running = any(item["exclusive"] for item in running)
        held = sum(item["memory"] for item in running)
        for item in list(waiting):
            if exclusive_running:
                break
            if running and held + item["memory"] > 0.8 * mem_available:
                continue
            if item["exclusive"] and running:
                continue
            if used + item["slots"] > JOBS:
                continue
            waiting.remove(item)
            item = dict(item, start=now)
            if "validator" in item:
                prefix, groups, tail = item["validator"]
                item.update(phase="prefix", left=prefix, groups=[seconds for _, seconds in groups], streams=[],
                            tail=tail)
            else:
                item["left"] = item["work"]
            running.append(item)
            used += item["slots"]
            held += item["memory"]
            if item["exclusive"]:
                exclusive_running = True
        now += dt
        for item in list(running):
            if "validator" in item and item["phase"] == "region":
                while item["groups"] and len(item["streams"]) < item["slots"]:
                    item["streams"].append(item["groups"].pop(0))
                item["streams"] = [left - dt for left in item["streams"] if left - dt > 0]
                if not item["streams"] and not item["groups"]:
                    item["phase"], item["left"] = "tail", item["tail"]
                continue
            item["left"] -= dt
            if item["left"] > 0:
                continue
            if "validator" in item and item["phase"] == "prefix":
                item["phase"] = "region"
                while item["groups"] and len(item["streams"]) < item["slots"]:
                    item["streams"].append(item["groups"].pop(0))
                continue
            running.remove(item)
            finished[item["id"]] = (item["start"], now)
    return now, finished


def scenario_plan(name: str) -> dict:
    """Return the plan of a named scenario: the run as measured, then each lever on top."""
    plan = json.loads(json.dumps(PLAN))
    if name in ("as measured", "start-first groups"):
        plan["units"]["capture-output"]["exclusive"] = True
    if name == "as measured":
        plan["validator_first_groups"] = []
    if name in ("as measured", "start-first groups", "start-first groups, capture helper shared"):
        for unit, spec in plan["units"].items():
            spec["expected_seconds"] = PLAN["measured_expected_seconds"][unit]
    return plan


SCENARIOS = ("as measured", "start-first groups", "start-first groups, capture helper shared",
             "start-first groups, capture helper shared, recalibrated expected_seconds")
result = {"slowdowns": slowdowns(),
          "validator": {"solo_prefix": round(SOLO_PREFIX, 1), "solo_tail": round(SOLO_TAIL, 1),
                        "contended_prefix": round(CONTENDED_PREFIX, 1), "contended_tail": round(CONTENDED_TAIL, 1),
                        "group_slowdowns": {name: round(CONTENDED_GROUPS[name] / SOLO_GROUPS["3.12.16"][name], 3)
                                            for name in GROUP_NAMES}},
          "measured_makespan_3.12.16": CONTENDED["wall_seconds"],
          "predictions": {}}
for version in VERSIONS:
    per = {}
    for name in SCENARIOS:
        for factor, label in ((1.0, "measured slowdowns"), (1.1, "slowdowns +10 %")):
            for mem in (6144, 2700):
                makespan, finished = simulate(items_for(version, scenario_plan(name), factor), mem)
                per[f"{name}; {label}; {mem} MiB"] = {
                    "makespan": round(makespan, 1),
                    "items": {key: [round(start, 1), round(end, 1)] for key, (start, end) in finished.items()}}
    result["predictions"][version] = per
Path(sys.argv[7]).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
for version, per in result["predictions"].items():
    for key, value in per.items():
        if key.endswith("6144 MiB"):
            print(version, key, value["makespan"])
