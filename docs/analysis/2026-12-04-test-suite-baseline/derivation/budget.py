"""Predict the parallel makespan of the test set from two sequential profile runs.

Model (stated in the baseline record):
- jobs = usable CPUs (8); a unit takes min(slots, jobs) slots; an exclusive unit starts only
  when nothing runs and blocks every other start while it runs.
- When a slot is free the admissible waiting item with the largest expected_seconds starts;
  shards are separate items with the unit's slots.
- A unit starts only while the running units' memory_mib plus its own stays within 80 % of
  MemAvailable, unless nothing runs; memory_mib is the larger interpreter's peak rounded up
  to 64 MiB plus 50 %.
- Processor sharing: each running stream has a CPU intensity (user + system) / wall measured
  sequentially; all streams progress at rate min(1, cores / total intensity).
- A shard's work is the unit's per-process overhead (wall minus the sum of its recorded test
  durations) plus the durations of the tests its identity digest selects.
- The validator runs its prefix, then its acceptance groups as streams on its slots in
  validator order (each group starts on the first free validator slot), then its tail.
Usage: python3 budget.py <profile.json> <run dir 3.12> <run dir 3.14> <plan.json> <out.json>
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

PROFILE = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
RUNS = {"3.12.16": Path(sys.argv[2]), "3.14": Path(sys.argv[3])}
PLAN = json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))
JOBS = 8
MEMORY = {unit: math.ceil(max(PROFILE["units"][unit][v]["peak_tree_rss_mib"] for v in ("3.12.16", "3.14")) / 64) * 64 * 3 // 2
          for unit in PROFILE["units"]}


def shard_of(identity: str, shards: int) -> int:
    return int(hashlib.sha256(identity.encode("utf-8")).hexdigest()[:8], 16) % shards


def validator_phases(version: str) -> tuple[float, list[float], float]:
    report = json.loads((RUNS[version] / "report.json").read_text(encoding="utf-8"))
    groups = [group["name"] for group in report["validator_groups"]]
    lines = (RUNS[version] / "logs" / "contract-validator.out").read_text(encoding="utf-8", errors="replace")
    import re
    results, pending = [], None
    for line in lines.split("\n"):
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
    prefix = sum(seconds for _, seconds in results[:first])
    region = [seconds for name, seconds in results[first:last + 1] if name in groups]
    inline = sum(seconds for name, seconds in results[first:last + 1] if name not in groups)
    tail = sum(seconds for _, seconds in results[last + 1:])
    return prefix + inline, region, tail


def items_for(version: str) -> list[dict]:
    report = json.loads((RUNS[version] / "report.json").read_text(encoding="utf-8"))
    coverage: dict[str, list] = {}
    for record in report["coverage"]:
        coverage.setdefault(record["unit"], []).append(record)
    items = []
    for order, unit in enumerate(report["units"]):
        plan = PLAN[unit["id"]]
        memory = MEMORY[unit["id"]]
        wall = unit["duration_seconds"]
        intensity = max((unit["user_seconds"] + unit["system_seconds"]) / wall, 0.05) if wall else 1.0
        expected = math.ceil(max(PROFILE["units"][unit["id"]][v]["duration_seconds"] for v in RUNS))
        if plan["kind"] == "validator":
            prefix, region, tail = validator_phases(version)
            items.append({"id": unit["id"], "order": order, "slots": min(plan["slots"], JOBS), "expected": expected,
                          "exclusive": plan["exclusive"], "validator": (prefix, region, tail), "intensity": 1.0, "memory": memory})
            continue
        shards = plan["shards"]
        if shards == 1:
            items.append({"id": unit["id"], "order": order, "slots": 1, "expected": expected,
                          "exclusive": plan["exclusive"], "work": wall, "intensity": intensity, "memory": memory})
            continue
        records = coverage.get(unit["id"], [])
        tests = sum(record.get("duration_seconds") or 0 for record in records)
        overhead = max(wall - tests, 0.0)
        for index in range(shards):
            work = overhead + sum(record.get("duration_seconds") or 0 for record in records
                                  if shard_of(record["identity"], shards) == index)
            items.append({"id": f"{unit['id']}.{index}", "order": order + index / 100, "slots": 1,
                          "expected": expected, "exclusive": plan["exclusive"], "work": work,
                          "intensity": intensity, "memory": memory})
    return items


def simulate(items: list[dict], cores: float, mem_available: float = 6144, dt: float = 0.05) -> tuple[float, dict]:
    waiting = sorted(items, key=lambda item: (-item["expected"], item["order"]))
    running: list[dict] = []
    finished: dict[str, tuple[float, float]] = {}
    now = 0.0
    while waiting or running:
        used = sum(item["slots"] for item in running)
        exclusive_running = any(item["exclusive"] for item in running)
        held = sum(item["memory"] for item in running)
        for item in list(waiting):
            if running and held + item["memory"] > 0.8 * mem_available:
                continue
            if exclusive_running:
                break
            if item["exclusive"] and running:
                continue
            if used + item["slots"] > JOBS:
                continue
            waiting.remove(item)
            item = dict(item, start=now)
            if "validator" in item:
                prefix, region, tail = item["validator"]
                item["phase"] = "prefix"
                item["left"] = prefix
                item["groups"] = list(region)
                item["streams"] = []
                item["tail"] = tail
            else:
                item["left"] = item["work"]
            running.append(item)
            used += item["slots"]
            held += item["memory"]
            if item["exclusive"]:
                exclusive_running = True
                break
        demand = 0.0
        for item in running:
            if "validator" in item:
                demand += len(item["streams"]) if item["phase"] == "region" else 1.0
            else:
                demand += item["intensity"]
        rate = min(1.0, cores / demand) if demand else 1.0
        now += dt
        for item in list(running):
            if "validator" in item:
                if item["phase"] == "region":
                    while item["groups"] and len(item["streams"]) < item["slots"]:
                        item["streams"].append(item["groups"].pop(0))
                    item["streams"] = [left - dt * rate for left in item["streams"]]
                    item["streams"] = [left for left in item["streams"] if left > 0]
                    if not item["streams"] and not item["groups"]:
                        item["phase"], item["left"] = "tail", item["tail"]
                else:
                    item["left"] -= dt * rate
                    if item["left"] <= 0:
                        if item["phase"] == "prefix":
                            item["phase"] = "region"
                            while item["groups"] and len(item["streams"]) < item["slots"]:
                                item["streams"].append(item["groups"].pop(0))
                        else:
                            running.remove(item)
                            finished[item["id"]] = (item["start"], now)
            else:
                item["left"] -= dt * rate
                if item["left"] <= 0:
                    running.remove(item)
                    finished[item["id"]] = (item["start"], now)
    return now, finished


result = {}
for version in RUNS:
    items = items_for(version)
    per = {}
    for cores, mem in ((5.0, 6144), (4.0, 6144), (5.0, 2700)):
        makespan, finished = simulate([dict(item) for item in items], cores, mem)
        per[f"{cores:g} cores, {mem} MiB"] = {"makespan": round(makespan, 1),
                           "items": {key: [round(start, 1), round(end, 1)] for key, (start, end) in finished.items()}}
    prefix, region, tail = validator_phases(version)
    result[version] = {"predictions": per,
                       "validator": {"prefix": round(prefix, 1), "groups": len(region), "region_sum": round(sum(region), 1),
                                     "largest_group": round(max(region), 1), "tail": round(tail, 1)},
                       "memory_mib": MEMORY,
                       "items": [{key: value for key, value in item.items() if key not in ("validator",)}
                                 for item in items]}
Path(sys.argv[5]).write_text(json.dumps(result, indent=1), encoding="utf-8")
for version, data in result.items():
    print(version, {cores: value["makespan"] for cores, value in data["predictions"].items()}, data["validator"])
