"""Derive the baseline profile tables from two sequential run directories.

Usage: python3 profile_tables.py <repo root> <run dir 3.12> <run dir 3.14> <output json>
Writes a JSON document with per-unit measurements for both interpreters, the validator's
per-result time_ms and group counts from the first run, the 20 slowest tests per unittest
unit per interpreter (the per-test durations recorded by the unit bootstrap) and the work-determining literals of those tests.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
RUNS = {"3.12.16": Path(sys.argv[2]), "3.14": Path(sys.argv[3])}
OUT = Path(sys.argv[4])
RESULT = re.compile(r"^\[(PASS|FAIL|SKIP)\] (.*?)(?:: .*)?$")
TIME = re.compile(r"^  time_ms=(\d+)$")


def load(run: Path) -> dict:
    return json.loads((run / "report.json").read_text(encoding="utf-8"))


def validator_times(run: Path) -> list[dict]:
    """Pair each result line of the validator's stdout with the time line that follows it."""
    lines = (run / "logs" / "contract-validator.out").read_text(encoding="utf-8", errors="replace").split("\n")
    results, seen, pending = [], {}, None
    for line in lines:
        match = RESULT.match(line)
        if match:
            pending = (match.group(1), match.group(2))
            continue
        timed = TIME.match(line)
        if timed and pending is not None:
            status, description = pending
            seen[description] = seen.get(description, 0) + 1
            results.append({"identity": f"{description}#{seen[description]}", "status": status,
                            "time_ms": int(timed.group(1))})
            pending = None
    return results


def method_node(tree: ast.Module, class_name: str, method: str) -> ast.FunctionDef | None:
    classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    queue = [class_name]
    while queue:
        node = classes.get(queue.pop(0))
        if node is None:
            continue
        for item in node.body:
            if isinstance(item, ast.FunctionDef) and item.name == method:
                return item
        queue.extend(base.id for base in node.bases if isinstance(base, ast.Name))
    return None


def literals(source: str, identity: str) -> list[dict]:
    """Numeric literals (other than 0 and 1) in the test method, the methods of its class it calls
    through self (one level) and the module constants they name."""
    tree = ast.parse((ROOT / source).read_text(encoding="utf-8"))
    class_name, _, method = identity.split("::", 1)[1].partition(".")
    node = method_node(tree, class_name, method.split(" ")[0])
    if node is None:
        return []
    constants = {}
    for item in tree.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
            try:
                value = ast.literal_eval(item.value)
            except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
                try:
                    value = eval(compile(ast.Expression(item.value), "<constant>", "eval"), {"__builtins__": {}})
                except Exception:
                    continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                constants[item.targets[0].id] = (item.lineno, value)
    found = []
    nodes = [node]
    for call in ast.walk(node):
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and isinstance(call.func.value, ast.Name) and call.func.value.id == "self"):
            helper = method_node(tree, class_name, call.func.attr)
            if helper is not None and helper not in nodes:
                nodes.append(helper)
    for child in (inner for each in nodes for inner in ast.walk(each)):
        if isinstance(child, ast.Constant) and isinstance(child.value, (int, float)) \
                and not isinstance(child.value, bool) and child.value not in (0, 1):
            found.append({"line": child.lineno, "name": None, "value": child.value})
        elif isinstance(child, ast.Name) and child.id in constants:
            line, value = constants[child.id]
            if value not in (0, 1):
                found.append({"line": line, "name": child.id, "value": value})
    unique = {(entry["line"], entry["name"], entry["value"]): entry for entry in found}
    return sorted(unique.values(), key=lambda entry: (entry["line"], str(entry["name"])))


result: dict = {"units": {}, "host": {}, "runs": {}, "slowest": {}, "validator": {}}
definition = json.loads((ROOT / "scripts/test-set.json").read_text(encoding="utf-8"))
sources = {unit["id"]: unit["source"] for unit in definition["units"]}
kinds = {unit["id"]: unit["kind"] for unit in definition["units"]}
for version, run in RUNS.items():
    report = load(run)
    result["runs"][version] = {key: report[key] for key in (
        "run_id", "mode", "selection", "jobs", "revision", "interpreter", "tools", "started_at", "ended_at",
        "wall_seconds", "boottime_seconds", "ceiling", "leaked_processes", "exit_code")}
    result["host"][version] = report["host"]
    for unit in report["units"]:
        result["units"].setdefault(unit["id"], {})[version] = {
            key: unit[key] for key in ("status", "duration_seconds", "user_seconds", "system_seconds",
                                       "peak_tree_rss_mib", "counts")}
    by_unit: dict[str, list] = {}
    for record in report["coverage"]:
        by_unit.setdefault(record["unit"], []).append(record)
    for unit_id, records in by_unit.items():
        if kinds.get(unit_id) != "unittest":
            continue
        slowest = sorted(records, key=lambda record: -(record.get("duration_seconds") or 0))[:20]
        result["slowest"].setdefault(unit_id, {})[version] = [
            {"identity": record["identity"], "outcome": record["outcome"],
             "duration_seconds": record.get("duration_seconds")} for record in slowest]
    if version == "3.12.16":
        result["validator"]["groups"] = report["validator_groups"]
        result["validator"]["results"] = validator_times(run)

scale: dict = {}
for unit_id, per_version in result["slowest"].items():
    identities = {entry["identity"] for entries in per_version.values() for entry in entries}
    for identity in sorted(identities):
        scale[identity] = literals(sources[unit_id], identity)
result["scale"] = scale
OUT.write_text(json.dumps(result, indent=1), encoding="utf-8")
print("units", len(result["units"]), "slowest units", len(result["slowest"]),
      "validator results", len(result["validator"].get("results", [])))
