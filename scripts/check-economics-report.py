#!/usr/bin/env python3
"""Offline checks for the absolute savings view, its private command and the guide.

A request is built from a plan and a price for every assignment. The expected table is
summed here from the same prices, so the view cannot hide an error of its projection. The
results of the parts are compared with direct calls. All names, digests, amounts and results
are synthetic.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
import builtins
import contextlib
import copy
from datetime import datetime, timedelta, timezone
import errno
import fcntl
from fractions import Fraction
import functools
import hashlib
import importlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import random
import re
import shutil
from signal import SIGKILL
import socket
import stat
import subprocess
import sys
import tempfile
from types import ModuleType
from typing import Any, NamedTuple, cast
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
Json = dict[str, Any]


def load_module(name: str) -> ModuleType:
    """Load a script by its file name."""
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(SCRIPTS))
# These suites own the fixtures of a plan, of a record, of a delivery and of malformed values.
plans: Any = load_module("check-economics-protocol")
covers: Any = load_module("check-obligation-coverage")
books: Any = load_module("check-economics-ledger")
shapes: Any = load_module("check-economics-planning")
golden: Any = importlib.import_module("golden_report")
protocol: Any = importlib.import_module("economics_protocol")
ledger: Any = importlib.import_module("economics_ledger")
statistics: Any = importlib.import_module("economics_statistics")
planning: Any = importlib.import_module("economics_planning")
decision: Any = importlib.import_module("economics_decision")
coverage: Any = importlib.import_module("obligation_coverage")

CUTOFF = "2030-01-10T00:00:00Z"
AFTER = "2030-01-10T00:00:00.001Z"
EARLY = "2030-01-05T00:00:00Z"
DAY_MS = 86_400_000
FOLLOW_UP = "2030-01-09T00:00:00Z"
REVIEWER = plans.REVIEWER
CONTROL, SHADOW, CANDIDATE = ARMS = ("arm-a", "arm-b", "arm-c")
PART_NAMES = ("economics_view", "economics_protocol", "economics_ledger", "economics_statistics",
              "economics_planning", "economics_decision", "obligation_coverage")
REPORT_FIELDS = (
    "schema_version", "kind", "series_id", "project_id", "revision", "stage", "plan_digest",
    "frozen_at", "frozen_digest", "register_digest", "input_digest", "cutoff", "basis", "unit",
    "comparison", "comparison_digest", "populations", "exposure_groups", "ledger", "deliveries",
    "estimate", "planning", "safeguards", "diagnostics", "feedback", "realized", "channel", "facts",
    "outcome", "reasons", "failed_arms", "adoption_scope", "component", "portability",
    "export_allowed", "export_blockers", "broad_claim", "denominators", "exclusions")
VERDICT_FIELDS = REPORT_FIELDS[REPORT_FIELDS.index("outcome"):REPORT_FIELDS.index("denominators")]
SUPPORTED = ("local_only", "eligible_for_owner_review")
# Prices of six blocks. Every saving is near 4 and the recorded pairs are close together.
WINNING = {CONTROL: (10, 11, 10, 9, 10, 10), SHADOW: (11, 11, 10, 10, 11, 10),
           CANDIDATE: (6, 7, 6, 5, 6, 6)}
ORDINARY = ((10, 9), (10, 11), (8, 8), (11, 10), (10, 10), (9, 10))

sha, known, unknown = plans.sha, plans.known, plans.unknown
canonical = plans.canonical


def content_digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sorted_rows(rows: Iterable[Any]) -> list[Any]:
    return sorted(rows, key=canonical)


# Plan and calibration

def calibration_table(pairs: Iterable[tuple[Any, Any]] = ORDINARY, cell: str = "simple",
                      minimum: int = 2) -> Json:
    """Build a table of ordinary pairs with one task in one cell."""
    return {"schema_version": 1, "kind": "economics_table", "arms": ["pair-1", "pair-2"],
            "required_arms": ["pair-1", "pair-2"], "weights": {cell: "1"},
            "minimum_blocks": {cell: minimum},
            "blocks": [{"block_id": f"pair-block-{number}", "stratum_id": cell, "rows": [
                {"arm_id": arm, "cell_id": cell, "assigned": 1, "accepted": 1, "cost": str(cost)}
                for arm, cost in zip(("pair-1", "pair-2"), pair)]}
                for number, pair in enumerate(pairs, 1)]}


def calibration_digest(table: Json) -> str:
    """Name a table without the order of its lists."""
    blocks = [{**block, "rows": sorted_rows(block["rows"])} for block in table["blocks"]]
    return content_digest({**table, "arms": sorted(table["arms"]), "blocks": sorted_rows(blocks),
                           "required_arms": sorted(table["required_arms"])})


def make_plan(stage: str = "confirmatory", blocks: int = 6, calibration: Json | None = None,
              **changes: Any) -> Json:
    """Freeze a plan with one cell whose first size is its own count of blocks."""
    plan = plans.make_plan(stage, [plans.task_block(number) for number in range(1, blocks + 1)])
    plan["cells"] = [plans.make_cell("simple", "1")]
    plan["economics"]["adverse"] = [
        {"kind": "lower_volume", "value": 5}, {"kind": "added_maintenance", "value": "1"},
        {"kind": "cache_mix", "value": {"simple": "1"}}, {"kind": "rollback", "value": "4"}]
    for number, size in enumerate(plan["statistics"]["sizes"], 1):
        size["allocation"] = {"simple": blocks * number}
    plan["statistics"]["calibration_digest"] = calibration_digest(
        calibration_table() if calibration is None else calibration)
    for safeguard in plan["safeguards"]:
        safeguard.update(margin="0.99", minimum_units=min(blocks, 6))
    return {**plan, **changes}


def mixed_plan(simple: str = "9/10", complex_: str = "0.1") -> tuple[Json, Json]:
    """Freeze a plan whose blocks have one simple and one complex task, with its calibration."""
    blocks = [plans.task_block(number, "simple", "complex") for number in range(1, 7)]
    stratum = "complex+simple"
    table = calibration_table()
    table.update(weights={"simple": simple, "complex": complex_}, minimum_blocks={stratum: 2})
    for block in table["blocks"]:
        block.update(stratum_id=stratum, rows=[
            {**row, "cell_id": cell} for cell in ("simple", "complex") for row in block["rows"]])
    plan = make_plan(calibration=table)
    plan["cells"] = [plans.make_cell("simple", simple), plans.make_cell("complex", complex_)]
    plan["economics"]["adverse"][2]["value"] = {"simple": "1/2", "complex": "0.5"}
    plans.set_blocks(plan, blocks)
    for number, size in enumerate(plan["statistics"]["sizes"], 1):
        size["allocation"] = {stratum: 6 * number}
    return plan, table


# Coverage records of accepted results

FROZEN = "2030-01-01T00:00:00Z"
BEFORE = "2029-12-31T23:59:59.999Z"
# The work and its check come after the frozen plan. The list of obligations may be older.
BASELINE = {**covers.review(*covers.WORK), "work_started_at": "2030-01-02T00:00:00Z"}


@functools.cache
def checked_record(variant: str) -> Json:
    """Check one coverage input of the coverage suite."""
    changes: Json = {
        "complete": {}, "waived": {"waivers": [covers.waiver()]},
        "gaps": {"evidence": [covers.evidence(item) for item in (covers.TESTED,
                                                                 covers.IMPLEMENTED)]},
        "no revision": {"delivered_revision": unknown("not_recorded"), "evidence": []},
        "before": {}}[variant]
    value = covers.proven_input(review=BASELINE, **changes)
    check = coverage.check_before if variant == "before" else coverage.check_after
    return check(value, covers.MemoryReader(covers.READING_FILES),
                 covers.engine.evaluate_condition)


@functools.cache
def record_bytes(row_id: str, project: str, task: str, variant: str) -> bytes:
    return canonical(covers.sealed({**checked_record(variant), "record_id": row_id,
                                    "project_id": project, "task_id": task, "cutoff": EARLY}))


def coverage_record(row: Json, variant: str = "complete", **changes: Any) -> Json:
    """Return the finished coverage record of one result."""
    record = json.loads(record_bytes(row["assignment_id"], row["project_id"], row["task_id"],
                                     variant))
    return covers.sealed({**record, **changes}) if changes else record


def comparison_of(control: Json, candidate: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "coverage_comparison",
            "baseline": copy.deepcopy(BASELINE),
            "arms": {"control": control, "candidate": candidate}, "treatment_differences": [],
            "resources": {"control": {}, "candidate": {}}, **changes}


# Request

Costs = Callable[[Json], Any]


def block_number(row: Json) -> int:
    return int(row["block_id"].split("-")[1])


def costs_by_block(costs: Mapping[str, tuple[Any, ...]]) -> Costs:
    return lambda row: costs[row["arm_id"]][block_number(row) - 1]


def expense(name: str, amount: str | None, assignment: str | None, **changes: Any) -> Json:
    return {"expense_id": name, "purpose": "recurring", "category": "execution",
            "costs": [{"basis": "basis-1", "unit": "unit-1", "value": amount,
                       "reason": None if amount is not None else "price_unverified"}],
            "allocations": unknown("allocation_unknown") if assignment is None
            else known([{"assignment_id": assignment, "share": "1"}]),
            "source_digest": sha(f"source {name}"), "observed_at": EARLY, **changes}


def decision_row(row: Json, kind: str, evidence: str) -> Json:
    return {"result_id": row["result_id"], "kind": kind, "state": "accepted", "sequence": 1,
            "evidence_digest": evidence, "observed_at": EARLY}


def outcome_row(row: Json, accepted: bool = True) -> Json:
    values = {"started": True, "first_accepted": accepted, "accepted": accepted,
              "unscheduled_help": 0, "required_approvals": 1, "elapsed_ms": 100, "rework": 0,
              "confirmed_regressions": 0, "seeded_defects": 2, "detected_defects": 2,
              "follow_up_end": FOLLOW_UP}
    return {**{name: row[name] for name in ("assignment_id", "arm_id", "cell_id", "block_id")},
            **{name: known(value) for name, value in values.items()}}


def make_audit() -> Json:
    return {**{name: known(value) for name, value in (
        ("audited", 20), ("missed", 3), ("findings", 8), ("duplicates", 2), ("hypotheses", 5),
        ("tested", 4))}, "basis": "basis-1", "unit": "unit-1",
        "levels": [{"level": "level-2", "cost": known("9"), "judgments": known(6)},
                   {"level": "level-1", "cost": known("5"), "judgments": known(10)}]}


def make_entry(name: str, kind: str, amount: str | None, **changes: Any) -> Json:
    avoided = kind == "avoided_cost"
    return {"entry_id": name, "kind": kind,
            "amount": unknown("not_measured") if amount is None else known(amount),
            "basis": "basis-1", "unit": "unit-1",
            "effect_ids": [f"effect-{name}"] if avoided else [], "expense_ids": [],
            "evidence_digest": sha(f"entry {name}"), **changes}


def recorded_entries() -> list[Json]:
    return [make_entry("benefit-1", "avoided_cost", "10/3", expense_ids=["charge-1"]),
            make_entry("benefit-2", "avoided_cost", "5"),
            make_entry("charge-1", "recurring", "2"), make_entry("charge-2", "one_time", "3")]


def statement(**changes: Any) -> Json:
    """Build a signed statement about two independent rehearsals of the channel."""
    record = {"schema_version": 1, "kind": "channel_qualification",
              "channel_protocol": "channel-1",
              "runs": [{"root_identity": f"root-{number}", "operator": f"operator-{number}",
                        "trace_digest": sha("trace"), "outcome_digest": sha("outcome")}
                       for number in (1, 2)], "valid_until": "2030-06-01T00:00:00Z"}
    signer = changes.pop("signer", "signer-1")
    return {"schema_version": 1, "kind": "exchange_statement", "record": {**record, **changes},
            "signer": signer, "signature": "signature-1"}


def earlier_trial(**changes: Any) -> Json:
    """Describe the supported single trial of the only factor."""
    return {"series_id": "series-0", "stage": "single_factor", "treatment_factors": [REVIEWER],
            "candidate_digest": sha("release prototype"), "holdout_family": "family-old",
            "report_digest": sha("earlier report"), "component": "supported", **changes}


def repeat_request(plan: Json, block: str = "block-1", **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "economics_repeat_request",
            "plan_digest": protocol.plan_digest(plan), "block_id": block, "cause": "external",
            "evidence_digest": sha("disruption"), "cost": known("20"), "spent": known("10"),
            "requested_at": "2030-01-03T00:00:00Z", **changes}


def pairs_of(rows: list[Json], control: str, candidate: str) -> list[tuple[Json, Json]]:
    def key(row: Json) -> tuple[Any, ...]:
        return row["task_id"], row["input_digest"], row["repetition"]

    others = {key(row): row for row in rows if row["arm_id"] == candidate}
    return [(row, others[key(row)]) for row in rows
            if row["arm_id"] == control and key(row) in others]


def make_request(plan: Json | None = None, costs: Costs | None = None, *,
                 stopped: Callable[[Json], bool] = lambda row: False, investment: str = "4",
                 calibration: Json | None = None, repeats: Iterable[Json] = ()) -> Json:
    """Build the complete request of a series. A stopped assignment has costs and no result."""
    plan = make_plan() if plan is None else plan
    costs = costs or costs_by_block(WINNING)
    repeats = list(repeats)
    register = protocol.build_register(plan)
    rows = list(register["rows"])
    for item in repeats:
        rows += protocol.plan_repeat(plan, item, lambda record: True)["rows"]
    contrast, done = plan["contrast"], [row for row in rows if not stopped(row)]
    records = {row["assignment_id"]: coverage_record(row) for row in done}
    pairs = [(one, other) for one, other in pairs_of(rows, contrast["control"],
                                                     contrast["candidate"])
             if one in done and other in done]
    frozen = plan["statistics"]["calibration_digest"]
    return {
        "schema_version": 1, "kind": "economics_request", "plan": plan,
        "register_digest": content_digest(register),
        "calibration": None if frozen is None
        else calibration_table() if calibration is None else calibration,
        "ledger_input": {
            "schema_version": 1, "kind": "economics_ledger_input", "series_id": plan["series_id"],
            "cutoff": CUTOFF, "basis": "basis-1", "unit": "unit-1",
            "assignments": [{name: row[name] for name in ("assignment_id", "result_id", "arm_id")}
                            for row in rows],
            "expenses": [expense(f"x-{row['assignment_id']}", str(costs(row)),
                                 row["assignment_id"]) for row in rows]
            + [expense("x-pilot", investment, rows[0]["assignment_id"], purpose="one_time")],
            "nonstarts": [], "measures": [],
            "decisions": [item for row in done for item in (
                decision_row(row, "technical", sha(f"test {row['result_id']}")),
                decision_row(row, "procedural", records[row["assignment_id"]]["record_digest"]))]},
        "exposure": [{"assignment_id": row["assignment_id"], "cache": known("cold"),
                      "reading_mode": known("full"), "position": known(row["position"])}
                     for row in rows],
        "outcomes": {
            "rows": [outcome_row(row, row in done) for row in rows],
            "deliveries": [{"assignment_id": row["assignment_id"],
                            "delivered_revision": known(covers.DELIVERED)} for row in done],
            "events": [{"safeguard_id": item["safeguard_id"], "assignment_id": row["assignment_id"],
                        "events": known(0)} for item in plan["safeguards"] for row in rows],
            "critical_failures": []},
        "coverage": {"records": [{"assignment_id": name, "record": record}
                                 for name, record in records.items()],
                     "comparisons": [{
                         "control_id": one["assignment_id"], "candidate_id": other["assignment_id"],
                         "comparison": comparison_of(records[one["assignment_id"]],
                                                     records[other["assignment_id"]])}
                         for one, other in pairs]},
        "history": [earlier_trial()] if plan["stage"] in ("confirmatory", "replication") else [],
        "replications": [], "channel": known(statement()), "audit": make_audit(),
        "realized": recorded_entries(), "recomputation": unknown("not_supplied"),
        "repeats": repeats, "delivery_sets": []}


def accept(record: Json) -> bool:
    return True


def refusing(*refused: Json) -> Callable[[Json], bool]:
    """Verify everything except these records."""
    return lambda record: record not in refused


# Independent expectation

def planned_rows(request: Json) -> list[Json]:
    rows = list(protocol.build_register(request["plan"])["rows"])
    for item in request["repeats"]:
        rows += protocol.plan_repeat(request["plan"], item, accept)["rows"]
    return rows


def table_of(request: Json) -> Json:
    """Sum the price of every assignment by block, arm and cell from the request alone."""
    plan = request["plan"]
    prices: dict[str, Fraction] = {}
    for item in request["ledger_input"]["expenses"]:
        if item["purpose"] == "recurring":
            for share in item["allocations"]["value"]:
                name = share["assignment_id"]
                prices[name] = prices.get(name, Fraction(0)) + (
                    Fraction(item["costs"][0]["value"]) * Fraction(share["share"]))
    results = {item["result_id"] for item in request["ledger_input"]["decisions"]}
    blocks: dict[str, Json] = {}
    for row in planned_rows(request):
        block = blocks.setdefault(row["block_id"], {
            "block_id": row["block_id"], "stratum_id": row["stratum_id"], "rows": {}})
        entry = block["rows"].setdefault((row["arm_id"], row["cell_id"]), [0, 0, Fraction(0)])
        entry[0] += 1
        entry[1] += row["result_id"] in results
        entry[2] += prices[row["assignment_id"]]
    arms = sorted(arm["arm_id"] for arm in plan["arms"])
    return {"schema_version": 1, "kind": "economics_table", "arms": arms, "required_arms": arms,
            "weights": {cell["cell_id"]: cell["weight"] for cell in plan["cells"]},
            "minimum_blocks": plan["minimum_blocks"],
            "blocks": [{**block, "rows": [
                {"arm_id": arm, "cell_id": cell, "assigned": entry[0], "accepted": entry[1],
                 "cost": statistics.amount_text(entry[2])}
                for (arm, cell), entry in sorted(block["rows"].items())]}
                for _, block in sorted(blocks.items())]}


def observations_of(request: Json) -> list[Json]:
    rows = {row["assignment_id"]: row for row in planned_rows(request)}
    return [{"safeguard_id": item["safeguard_id"], "events": item["events"],
             "arm_id": rows[item["assignment_id"]]["arm_id"],
             "block_id": rows[item["assignment_id"]]["block_id"]}
            for item in request["outcomes"]["events"]]


def direct(request: Json) -> Json:
    """Call the parts on the expected table without the view."""
    plan, table = request["plan"], table_of(request)
    frozen, economics, contrast = plan["statistics"], plan["economics"], plan["contrast"]
    draws = {"seed": frozen["seed"], "draws": frozen["draws"]}
    arms = {"control": contrast["control"], "candidate": contrast["candidate"]}
    shadow = next((arm["arm_id"] for arm in plan["arms"] if arm["role"] == "shadow"), None)
    ordinary = table if request["calibration"] is None else request["calibration"]
    pair = dict(zip(("first", "second"), sorted(ordinary["required_arms"])))
    estimate = statistics.estimate_savings(table, shadow=shadow, **arms, **draws)
    calibration = planning.calibrate(ordinary, **pair, **draws)
    booked = {"investment": known(sum_of_investment(request)), "reserve": economics["risk_reserve"],
              "forecast": economics["acceptance_forecast"]}
    interval = estimate["interval"]
    lower = known(interval["value"]["lower"]) if interval["value"] else interval
    threshold = planning.threshold(noise=calibration["noise"], savings=estimate["savings"],
                                   lower=lower, **booked)
    budget = min(plan["limits"]["budget"], plan["authority"]["budget"], key=Fraction)
    simulated = planning.simulate_sizes(ordinary, frozen, **pair, effect=contrast["effect"],
                                        h=threshold["h"], budget=budget)
    return {
        "estimate": estimate, "calibration": calibration, "threshold": threshold,
        "sensitivity": planning.stress(table, ordinary, economics["adverse"], **arms, **pair,
                                       **draws, **booked),
        "simulated": simulated,
        "selection": planning.select_size(frozen, simulated, budget=budget,
                                          minimum_blocks=plan["minimum_blocks"],
                                          safeguards=plan["safeguards"]),
        "precision": planning.check_precision(plan["safeguards"], observations_of(request),
                                              **arms)}


def sum_of_investment(request: Json) -> str:
    return statistics.amount_text(sum((
        Fraction(item["costs"][0]["value"]) for item in request["ledger_input"]["expenses"]
        if item["purpose"] == "one_time"), Fraction(0)))


def recomputed(request: Json, digest: str) -> Json:
    """Let an independent analyst repeat the results for one input."""
    parts = direct(request)
    interval = parts["estimate"]["interval"]
    bounds = {name: known(interval["value"][name]) if interval["value"] else interval
              for name in ("lower", "upper")}
    return {"schema_version": 1, "kind": "economics_recomputation", "input_digest": digest,
            "analyst": "analyst-1", "prices": parts["estimate"]["prices"],
            "savings": parts["estimate"]["savings"], **bounds,
            **{name: parts["threshold"][name] for name in ("noise", "h", "net")}}


def view(request: Json, verify: Callable[[Json], Any] = accept) -> Json:
    return golden.absolute_savings_view(request, verify)


def input_digest(request: Json) -> str:
    """Name an input without a whole report. The view compares the name with its own."""
    return importlib.import_module("economics_view")._input_digest(request)


def confirmed(request: Json) -> Json:
    """Add the recomputation that fits the input of a request."""
    return {**request, "recomputation": known(recomputed(request, input_digest(request)))}


@functools.cache
def _stored(kind: str) -> bytes:
    request = confirmed(make_request(make_plan(kind)))
    return canonical({"request": request, "report": view(request)})


def winning(stage: str = "confirmatory") -> tuple[Json, Json]:
    """Return a fresh copy of a series with good savings and complete evidence, and its report."""
    stored = json.loads(_stored(stage))
    return stored["request"], stored["report"]


def changed(record: Json, *path: Any, value: Any) -> Json:
    """Return a copy of a record with one other value."""
    return plans.replaced(record, path, value)


# Deliveries

Edit = Callable[[Json], Any]


def without_follow_up(envelope: Json) -> None:
    envelope["coverage_evidence"] = [item for item in envelope["coverage_evidence"]
                                     if item["subject"] != "follow_up"]


def without_lint(envelope: Json) -> None:
    del envelope["lint_snapshot"]


def with_disputed_response(envelope: Json) -> None:
    first = {**envelope["responses"][0], "response_id": "resp-disputed"}
    cost = {**first["costs"][0], "value": "1"}
    envelope["responses"] += [first, {**first, "costs": [cost]}]


def with_unpriced_attempt(envelope: Json) -> None:
    for name in ("expected_attempts", "observed_attempts"):
        envelope[name].append({**envelope[name][0], "attempt_id": "attempt-2"})


def delivery_set(row: Json, amount: str, edit: Edit = lambda envelope: None) -> Json:
    """Return the expenses of the delivery of one result as the ledger part reports them."""
    envelope = books.complete_envelope()
    envelope.update(project_id=row["project_id"], task_id=row["task_id"])
    envelope["responses"][0].update(response_id=f"resp-{row['assignment_id']}", costs=[
        {"basis": "basis-1", "unit": "unit-1", "value": amount, "reason": None}])
    edit(envelope)
    return cast(Json, ledger.delivery_expenses(envelope, books.report_of(envelope)))


def set_row(found: Json, names: list[str], **changes: Any) -> Json:
    """Book every expense of a set with equal shares for some assignments."""
    share = "1" if len(names) == 1 else f"1/{len(names)}"
    return {"assignment_ids": names, "set": found, "expenses": [
        {"expense_id": item["expense_id"], "purpose": "recurring", "category": "execution",
         "allocations": known([{"assignment_id": name, "share": share} for name in names]),
         "observed_at": EARLY, **changes} for item in found["expenses"]]}


def delivered(request: Json, edits: Mapping[str, Edit] | None = None,
              only: Iterable[str] | None = None) -> Json:
    """Give the cost of every assignment through its delivery, with a fitting recomputation."""
    rows = {row["assignment_id"]: row for row in planned_rows(request)}
    chosen = rows.keys() if only is None else set(only)
    result, edits = copy.deepcopy(request), edits or {}
    kept = []
    for item in result["ledger_input"]["expenses"]:
        name = item["expense_id"].removeprefix("x-")
        if name in chosen:
            found = delivery_set(rows[name], item["costs"][0]["value"],
                                 edits.get(name, lambda envelope: None))
            result["delivery_sets"].append(set_row(found, [name]))
        else:
            kept.append(item)
    result["ledger_input"]["expenses"] = kept
    record = recomputed(request, input_digest(result))
    return {**result, "recomputation": known(record)}


def without_evidence(report: Json) -> Json:
    """Take the names of the evidence from the facts of the series."""
    return plans.without(report, ("facts", "subject", "evidence_ids"))


def with_fitting_evidence(report: Json) -> Json:
    """List the global identifiers that the changed records of a report show."""
    finished = report["ledger"]
    proofs = {digest for row in finished["rows"] for settled in row["decisions"].values()
              if settled["state"] == "accepted" for digest in settled["evidence"]}
    paid = {name for part in (*finished["rows"], finished["investment"])
            for name in part["expense_ids"] if re.fullmatch(r"x-[0-9a-f]{32}", name)}
    sets = {found["input_digest"] for found in report["deliveries"]["sets"]}
    return cast(Json, changed(report, "facts", "subject", "evidence_ids",
                              value=sorted(proofs | paid | sets)))


def set_of(request: Json, name: str) -> Json:
    return next(row for row in request["delivery_sets"] if name in row["assignment_ids"])


def no_missing() -> Json:
    return {"expense_ids": [], "assignment_ids": []}


# Replications

def replication_plan(name: str = "2") -> Json:
    plan = make_plan("replication", series_id=f"series-{name}", project_id=f"project-{name}")
    plan["holdout"]["family"] = f"family-{name}"
    plan["authority"]["digest"] = sha(f"authority {name}")
    return plan


@functools.cache
def _replicated(name: str, critical: str | None) -> bytes:
    request = make_request(replication_plan(name))
    if critical is not None:
        row = next(row for row in planned_rows(request) if row["arm_id"] == critical)
        request["outcomes"]["critical_failures"] = [
            {"event_id": "event-1", "assignment_id": row["assignment_id"]}]
    return canonical({"plan": request["plan"], "report": view(confirmed(request))})


def replication(name: str = "2", critical: str | None = None, reason: str | None = None,
                **changes: Any) -> Json:
    """Register a trial of the same candidate in another project."""
    trial = json.loads(_replicated(name, critical))
    subject = trial["report"]["facts"]["subject"]
    return {"schema_version": 1, "kind": "economics_replication",
            "replication_id": f"replication-{name}", "project_id": subject["project_id"],
            "candidate_digest": subject["candidate_digest"], "managed": True,
            "authority_digest": subject["authority_digest"],
            "registered_at": "2030-01-01T00:00:00Z", "plan": known(trial["plan"]),
            "report": known(trial["report"]) if reason is None else unknown(reason), **changes}


# Existing report

def golden_attempt(variant: str, task: str, cost: str | None, outcome: str) -> Any:
    record = {
        "attempt_key": f"{variant}-{task}-1", "attempt_no": 1, "outcome": outcome,
        "outcome_reason": None if outcome == golden.ACCEPTED else "golden-failed",
        "ended_at": "2030-01-02T00:00:00.000Z", "elapsed_ms": 1000,
        "missed_defects": [] if outcome == golden.ACCEPTED
        else [{"severity": "important"}], "assertions": {"SA-05": "passed"},
        "actual": {"model": "model-x"},
        "isolation": {"hidden_material": "enforced", "network": "enforced", "reason": None},
        "usage": {"cost_usd": cost, "coverage": "complete", "cost_source": "adapter", "calls": 2,
                  "tokens": {"input": 5, "cached_input": 1, "cache_write": 0, "output": 3}}}
    return golden.Observation(record, [], 0, False)


def golden_input(dearest: str | None = "3") -> Any:
    """Build an observed experiment of two variants and four tasks."""
    costs = {"base": ("2", "4", "3", "5"), "new": ("1", "2", dearest, "2")}
    units = []
    for variant, values in costs.items():
        for number, cost in enumerate(values, 1):
            task = f"task-{number}"
            failed = variant == "base" and number == 4
            attempt = golden_attempt(variant, task, cost,
                                     "golden-failed" if failed else golden.ACCEPTED)
            key = attempt.record["attempt_key"]
            units.append(golden.Unit(
                {"unit_id": f"{variant}-{task}", "attempt_key": key, "task_id": task,
                 "variant_id": variant, "repetition": 1, "split": "tuning",
                 "case_digest": sha(task)}, {key}, {key}, True, False, [attempt]))
    manifest = {
        "experiment_id": "experiment-1", "baseline_variant": "base",
        "tasks": [{"task_id": f"task-{number}", "split": "tuning"} for number in range(1, 5)],
        "variants": [{"variant_id": name, "strategy": f"strategy-{name}",
                      "availability": "executable"} for name in costs],
        "environment": {"accepted_weaker_isolation": None},
        "limits": {"accept_unverified_cost_cap": False}, "quality": {"delta": "0.2"},
        "analysis": {"multiplicity": "bonferroni", "decision_split": "tuning", "seed": 7,
                     "resamples": 40, "confidence": "0.95", "r_max": "0.9",
                     "denominator": "planned", "selected_candidate": None}}
    metadata = {"config_sha256": sha("config"), "retain_until": "2030-03-01T00:00:00.000Z",
                "started_at": "2030-01-01T00:00:00.000Z"}
    contracts = {f"task-{number}": f"contract-{number}" for number in range(1, 5)}
    return golden.ReportInput(manifest, metadata, {"base": "V-00000001", "new": "V-00000002"},
                              contracts, units)


def golden_report(dearest: str | None = "3") -> Json:
    return golden._report(golden_input(dearest), revealed=False, contamination=set())


# Recorded from the module before it had a view.
PINNED_ROW: Json = {
    "candidate": "new", "baseline": "base", "decision_split": "tuning",
    "quality_diff": {"estimate": "0.25", "lower": "0", "upper": "0.5"},
    "cost_ratio": {"estimate": "3/7", "lower": "2/9", "upper": "11/13"},
    "confidence_adjusted": "0.95",
    "hard_constraints": {"no_critical_missed_defects": True, "test_first": True},
    "verdict": "promote", "reasons": []}
PINNED_OPEN_ROW: Json = {**PINNED_ROW, "cost_ratio": None, "verdict": "insufficient-data",
                         "reasons": ["incomplete-cost-coverage"]}
PINNED_FIELDS = [
    "schema_version", "kind", "experiment_id", "config_sha256", "retain_until", "cost_basis",
    "holdout_revealed", "blinding", "isolation", "weaker_designs", "variants", "contamination",
    "comparisons", "disputes_open", "exclusions", "diagnostics"]
PINNED_REPORT = "6ce5f286f1791ca99acf85a185475ddbdc86088c09d0a0149c327ffc9b807f2d"


class ExistingReportTest(unittest.TestCase):
    """Outputs that were recorded before the view existed."""

    def test_comparison_row_and_intervals_are_as_recorded(self) -> None:
        self.assertEqual(golden_report()["comparisons"], [PINNED_ROW])

    def test_comparison_without_a_known_cost_is_as_recorded(self) -> None:
        self.assertEqual(golden_report(None)["comparisons"], [PINNED_OPEN_ROW])

    def test_fields_and_bytes_of_the_report_are_as_recorded(self) -> None:
        report = golden_report()

        self.assertEqual(list(report), PINNED_FIELDS)
        self.assertEqual(content_digest(report), PINNED_REPORT)

    def test_module_and_its_reports_need_no_part_of_the_view(self) -> None:
        # The process refuses to import any part, as if the files did not exist.
        program = f"""
import importlib.util, sys
sys.path.insert(0, {str(SCRIPTS)!r})
for name in {PART_NAMES!r}:
    sys.modules[name] = None
import golden_report
source = open({str(Path(__file__).resolve())!r}, encoding="utf-8").read()
start = source.index("def golden_attempt(")
fixture = source[start:source.index("class ExistingReportTest(")]
import hashlib, json
values = {{"golden": golden_report, "Any": object, "Json": dict,
          "sha": lambda text: hashlib.sha256(text.encode()).hexdigest()}}
exec("from __future__ import annotations\\n" + fixture, values)
report = values["golden_report"]()
print(hashlib.sha256(json.dumps(report, ensure_ascii=False, sort_keys=True,
                                separators=(",", ":")).encode()).hexdigest())
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", program], capture_output=True,
                                text=True, timeout=60, check=False)

        self.assertEqual((result.stdout.strip(), result.stderr), (PINNED_REPORT, ""))


class VocabularyTest(unittest.TestCase):
    """Names that two parts write literally must be equal to those of their owner."""

    def test_copies_of_the_plan_vocabulary_are_equal(self) -> None:
        self.assertEqual(decision.STAGES, protocol.STAGES)
        self.assertEqual(decision.ARM_ROLES, protocol.ARM_ROLES)
        self.assertEqual(decision._COMPONENT_STAGES, protocol._COMPONENT_STAGES)
        self.assertEqual(decision._RELEASE_STAGES, protocol._RELEASE_STAGES)
        self.assertEqual(planning.ADVERSE_KINDS, protocol.ADVERSE_KINDS)
        self.assertEqual(planning._CLAIMS, protocol.CLAIMS)
        self.assertEqual(planning._SAFEGUARD_FIELDS, protocol._SAFEGUARD_FIELDS)
        self.assertEqual(planning._METHOD, protocol._SAFEGUARD_METHOD)

    def test_copies_of_the_verdict_and_ledger_vocabulary_are_equal(self) -> None:
        self.assertEqual(protocol.COMPONENTS, decision.COMPONENTS)
        self.assertEqual(set(planning._CHARGES), set(ledger.PURPOSES))
        self.assertEqual(decision._LOCAL_REASONS.keys(),
                         set(decision.PORTABILITY_STATES) - {"successful"})

    def test_stratum_of_the_register_is_that_of_the_table(self) -> None:
        plan, _ = mixed_plan()

        table = table_of(make_request(plan, lambda row: 5, calibration=mixed_plan()[1]))

        self.assertIs(statistics.validate_table(table), table)
        self.assertEqual({block["stratum_id"] for block in table["blocks"]}, {"complex+simple"})


# View

class ViewCase(unittest.TestCase):
    def setUp(self) -> None:
        for name in ("absolute_savings_view", "validate_savings_view"):
            if not hasattr(golden, name):
                self.fail(f"scripts/golden_report.py has no {name}")

    def assertRefused(self, request: Any, message: str = "") -> None:
        with self.assertRaisesRegex(ValueError, message):
            view(request)

    def assertWithheld(self, report: Json, *reasons: str) -> None:
        """Require exactly these reasons and nothing that a consumer could use as support."""
        self.assertEqual((report["outcome"], report["reasons"]), ("inconclusive", sorted(reasons)))
        self.assertEqual((report["adoption_scope"], report["export_allowed"],
                          report["broad_claim"]), ("none", False, "withheld"))

    def assertGate(self, report: Json, name: str, *reasons: str) -> None:
        self.assertEqual(report["facts"]["gates"][name],
                         {"passed": not reasons, "reasons": list(reasons)})


def row_of(request: Json, arm: str, block: int = 1, repeated: bool = False) -> Json:
    return next(row for row in planned_rows(request) if row["arm_id"] == arm
                and block_number(row) == block and (row["repeat_of"] is not None) is repeated)


def drop_result(request: Json, *rows: Json) -> Json:
    """Take every claim of acceptance from some results. Their costs stay."""
    names = {row["assignment_id"] for row in rows}
    results = {row["result_id"] for row in rows}
    request = copy.deepcopy(request)
    value, outcomes, covered = (request[name] for name in ("ledger_input", "outcomes", "coverage"))
    value["decisions"] = [item for item in value["decisions"] if item["result_id"] not in results]
    outcomes["rows"] = [{**item, "first_accepted": known(False), "accepted": known(False)}
                        if item["assignment_id"] in names else item for item in outcomes["rows"]]
    outcomes["deliveries"] = [item for item in outcomes["deliveries"]
                              if item["assignment_id"] not in names]
    covered["records"] = [item for item in covered["records"]
                          if item["assignment_id"] not in names]
    covered["comparisons"] = [item for item in covered["comparisons"]
                              if not names & {item["control_id"], item["candidate_id"]}]
    return request


class SupportedSeriesTest(ViewCase):
    def test_complete_series_with_one_factor_is_supported_locally(self) -> None:
        _, report = winning()

        self.assertEqual((report["outcome"], report["reasons"]),
                         ("local_only", ["replication_missing"]))
        self.assertEqual((report["broad_claim"], report["export_allowed"], report["component"],
                          report["portability"]["state"], report["exclusions"]),
                         ("allowed", True, "not_applicable", "missing", []))
        self.assertEqual({name for name, gate in report["facts"]["gates"].items()
                          if gate != {"passed": True, "reasons": []}}, set())

    def test_same_series_with_a_single_factor_stage_stays_inconclusive(self) -> None:
        _, report = winning("single_factor")

        self.assertWithheld(report, "stage_not_confirmatory")
        self.assertEqual(report["component"], "supported")
        self.assertEqual(report["estimate"]["savings"], winning()[1]["estimate"]["savings"])

    def test_calibration_trial_reports_its_own_noise(self) -> None:
        plan = make_plan("calibration")
        plan["statistics"]["calibration_digest"] = None
        request = make_request(plan, costs_by_block({
            CONTROL: tuple(pair[0] for pair in ORDINARY),
            SHADOW: tuple(pair[1] for pair in ORDINARY)}))

        report = view(request)

        expected = direct(request)
        self.assertEqual(report["planning"]["calibration"], expected["calibration"])
        self.assertEqual(report["planning"]["calibration"]["median"], known("1"))
        self.assertIn("stage_not_confirmatory", report["reasons"])
        self.assertRefused({**request, "calibration": calibration_table()})

    def test_every_stage_has_all_gates(self) -> None:
        for stage in protocol.STAGES:
            with self.subTest(stage):
                request = make_request(make_plan(stage), lambda row: 9)

                report = view(request)

                self.assertEqual(set(report["facts"]["gates"]), set(decision.GATES))
                self.assertEqual(len(report["facts"]["gates"]), 16)
                self.assertNotIn(report["outcome"], SUPPORTED)


class ShapeTest(ViewCase):
    def test_report_has_exactly_the_recorded_fields(self) -> None:
        request, report = winning()

        self.assertEqual(set(report), set(REPORT_FIELDS))
        self.assertEqual((report["schema_version"], report["kind"]), (1, "economics_report"))
        for name in ("series_id", "project_id", "revision", "stage"):
            self.assertEqual(report[name], request["plan"][name])
        self.assertEqual((report["cutoff"], report["basis"], report["unit"]),
                         (CUTOFF, "basis-1", "unit-1"))
        self.assertEqual(report["plan_digest"], protocol.plan_digest(request["plan"]))
        self.assertEqual(report["frozen_at"], request["plan"]["frozen_at"])
        self.assertEqual(report["frozen_digest"], protocol.frozen_digest(request["plan"]))
        self.assertEqual(report["register_digest"], request["register_digest"])
        self.assertEqual(set(report["planning"]),
                         {"calibration", "sizing", "threshold", "sensitivity", "precision"})
        self.assertEqual(set(report["channel"]), {"reasons", "qualification_digest", "valid_until"})

    def test_recorded_places_hold_the_values_of_a_consumer(self) -> None:
        request, report = winning()
        expected = direct(request)

        self.assertEqual(report["estimate"]["interval"]["value"]["lower"],
                         expected["estimate"]["interval"]["value"]["lower"])
        self.assertEqual(report["planning"]["threshold"]["net"], expected["threshold"]["net"])
        self.assertIs(report["facts"]["evidence"]["complete"], True)
        self.assertIs(report["facts"]["channel_qualified"], True)

    def test_subject_names_cells_by_their_joint_key(self) -> None:
        request, report = winning()
        cell = request["plan"]["cells"][0]
        key = {name: cell[name] for name in ("task_class", "cache", "source_family", "difficulty",
                                             "model", "load_band")}
        control = plans.arm_of(request["plan"], CONTROL)

        self.assertEqual(report["facts"]["subject"], {
            "project_id": "project-1", "authority_digest": sha("authority"),
            "candidate_digest": sha("release candidate"), "cells": [content_digest(key)],
            "holdout_family": "family-new", "earlier_families": ["family-old"],
            "control_digest": control["release_digest"],
            "comparison_digest": report["comparison_digest"],
            "evidence_ids": sorted({row["evidence_digest"]
                                    for row in request["ledger_input"]["decisions"]})})

    def test_tasks_of_the_archived_blocks_come_from_the_register(self) -> None:
        request, report = winning()

        self.assertEqual(report["populations"]["blocks"], [
            {"block_id": f"block-{number}", "task_ids": [f"task-{number}-simple"]}
            for number in range(1, 7)])
        archived = report["estimate"]["archive"]["strata"][0]["block_ids"]
        self.assertEqual(archived, [row["block_id"] for row in report["populations"]["blocks"]])


class PartsTest(ViewCase):
    """Every reported part equals a direct call."""

    def series(self) -> Iterator[tuple[str, Json, Json]]:
        yield ("winning", *winning())
        plan, table = mixed_plan()
        mixed = make_request(plan, lambda row: {
            "simple": {CONTROL: 10, SHADOW: 10, CANDIDATE: 9},
            "complex": {CONTROL: 20, SHADOW: 20, CANDIDATE: 25}}[row["cell_id"]][row["arm_id"]],
            calibration=table)
        yield "mixed", mixed, view(mixed)
        third = make_request(costs=lambda row: Fraction(row["position"] + 7, 2),
                             stopped=lambda row: block_number(row) == 3)
        for item in third["ledger_input"]["expenses"]:
            value = Fraction(item["costs"][0]["value"])
            item["costs"][0]["value"] = statistics.amount_text(value)
        yield "stopped block", third, view(third)

    def test_estimate_equals_a_direct_call_on_the_projected_table(self) -> None:
        for name, request, report in self.series():
            with self.subTest(name):
                self.assertEqual(report["estimate"], direct(request)["estimate"])

    def test_planning_equals_direct_calls(self) -> None:
        for name, request, report in self.series():
            with self.subTest(name):
                expected, found = direct(request), report["planning"]
                for part in ("calibration", "threshold", "sensitivity", "precision"):
                    self.assertEqual(found[part], expected[part], part)
                self.assertEqual(found["sizing"]["simulated"], expected["simulated"])
                self.assertEqual(found["sizing"]["selection"], expected["selection"])

    def test_verdict_equals_a_direct_call_with_the_recorded_facts(self) -> None:
        for name, _, report in self.series():
            with self.subTest(name):
                self.assertEqual({field: report[field] for field in VERDICT_FIELDS},
                                 decision.decide(report["facts"]))

    def test_table_costs_equal_the_totals_of_the_ledger(self) -> None:
        for name, request, report in self.series():
            with self.subTest(name):
                table, arms = table_of(request), report["ledger"]["arms"]
                self.assertEqual(report["ledger"],
                                 ledger.build_ledger(request["ledger_input"], accept))
                self.assertEqual([{**block, "rows": [
                    {**row, "cost": row["cost"]["value"]} for row in block["rows"]]}
                    for block in report["denominators"]["blocks"]], table["blocks"])
                for arm in arms:
                    costs = [Fraction(row["cost"]) for block in table["blocks"]
                             for row in block["rows"] if row["arm_id"] == arm["arm_id"]]
                    self.assertEqual(Fraction(arm["prices"][0]["total"]), sum(costs))

    def test_price_with_assigned_shares_equals_the_simple_price(self) -> None:
        plan, table = mixed_plan("1/2", "0.5")
        request = make_request(plan, lambda row: 7 if row["cell_id"] == "simple" else 9,
                               stopped=lambda row: row["cell_id"] == "complex"
                               and block_number(row) < 4, calibration=table)

        report = view(request)

        for arm in report["ledger"]["arms"]:
            self.assertEqual(report["estimate"]["prices"][arm["arm_id"]]["value"],
                             arm["prices"][0]["price"])

    def test_safeguards_equal_direct_calls(self) -> None:
        request, report = winning()
        rows = request["outcomes"]["rows"]

        self.assertEqual(report["safeguards"]["comparison"], decision.compare_safeguards(
            rows, {"simple": "1"}, control=CONTROL, candidate=CANDIDATE,
            max_mean_delay_ms=known(500)))
        self.assertEqual(report["safeguards"]["outcomes"],
                         decision.measure_outcomes(rows, {"simple": "1"}))

    def test_changed_result_of_every_part_reaches_the_verdict(self) -> None:
        # A part that the view did not use would leave the series supported.
        bad = {"passed": False, "reasons": ["other"]}
        request, _ = winning()
        for module, name, code in (
                (protocol, "check_controls", "controls_failed"),
                (protocol, "check_order", "order_unbalanced"),
                (protocol, "check_reading_modes", "reading_modes_invalid"),
                (protocol, "classify_exposure", "exposure_mismatch"),
                (planning, "select_size", "sizing_exploratory"),
                (planning, "check_precision", "precision_unproven")):
            original = getattr(module, name)

            def adverse(*args: Any, original: Any = original, **options: Any) -> Json:
                return {**original(*args, **options), "gate": bad}

            with self.subTest(name), mock.patch.object(module, name, adverse), \
                    mock.patch.object(golden, "validate_savings_view", lambda report: report):
                self.assertEqual(view(request)["reasons"], [code])


class RequestTest(ViewCase):
    def test_changed_row_or_digest_of_the_register_is_refused(self) -> None:
        request = make_request()
        register = protocol.build_register(request["plan"])
        register["rows"][4]["position"] += 1
        self.assertRefused({**request, "register_digest": content_digest(register)}, "register")
        self.assertRefused({**request, "register_digest": sha("other")}, "register")
        self.assertRefused({**request, "register_digest": None})

    def test_register_of_another_plan_is_refused(self) -> None:
        request = make_request()
        for path, value in ((("arms", 0, "release_digest"), sha("other control")),
                            (("arms", 2, "release_digest"), sha("other candidate")),
                            (("series_id",), "series-9"), (("revision",), 2),
                            (("statistics", "target_power"), "0.7")):
            with self.subTest(path):
                self.assertRefused({**request, "plan": changed(request["plan"], *path,
                                                               value=value)}, "register")

    def test_calibration_that_the_plan_does_not_bind_is_refused(self) -> None:
        request = make_request()
        for name, table in {
                "other cost": calibration_table((*ORDINARY[:5], (9, 9))),
                "fewer pairs": calibration_table(ORDINARY[:5]),
                "other minimum": calibration_table(minimum=1), "absent": None, "list": []}.items():
            with self.subTest(name):
                self.assertRefused({**request, "calibration": table})

    def test_calibration_with_another_mix_is_refused(self) -> None:
        table = calibration_table(cell="other")

        request = make_request(make_plan(calibration=table), calibration=table)
        for verify in (accept, lambda record: False):
            with self.assertRaises(ValueError):
                view(request, verify)

    def test_calibration_of_more_than_two_arms_is_refused(self) -> None:
        table = calibration_table()
        table["arms"].append("pair-3")
        table["required_arms"].append("pair-3")
        for block in table["blocks"]:
            block["rows"].append({**block["rows"][0], "arm_id": "pair-3"})
        request = make_request(make_plan(calibration=table), calibration=table)
        verify = mock.Mock(return_value=True)

        with self.assertRaises(ValueError):
            view(request, verify)
        verify.assert_not_called()

    def test_unknown_field_version_or_kind_is_refused(self) -> None:
        request = make_request()
        self.assertRefused({**request, "extra": 1})
        for name in request:
            with self.subTest(name):
                self.assertRefused({key: value for key, value in request.items() if key != name})
        for name, value in (("schema_version", 2), ("schema_version", True),
                            ("schema_version", "1"), ("kind", "economics_plan"), ("kind", None)):
            with self.subTest(name, value=value):
                self.assertRefused({**request, name: value})

    def test_ledger_of_another_series_or_basis_is_refused(self) -> None:
        request = make_request()
        for name, value in (("series_id", "series-9"), ("basis", "basis-2"), ("unit", "unit-2")):
            with self.subTest(name):
                self.assertRefused(changed(request, "ledger_input", name, value=value))

    def test_record_that_contradicts_the_register_is_refused(self) -> None:
        request = make_request()
        for path, value in (
                (("ledger_input", "assignments", 0, "arm_id"), "arm-x"),
                (("ledger_input", "assignments", 0, "result_id"), "result-x"),
                (("outcomes", "rows", 0, "arm_id"), "arm-x"),
                (("outcomes", "rows", 0, "block_id"), "block-x"),
                (("outcomes", "rows", 0, "cell_id"), "complex")):
            with self.subTest(path):
                self.assertRefused(changed(request, *path, value=value))

    def test_repeated_row_of_every_list_is_refused(self) -> None:
        request = delivered(make_request())
        request["replications"] = [replication()]
        for path in (("exposure",), ("history",), ("replications",), ("outcomes", "rows"),
                     ("outcomes", "deliveries"), ("outcomes", "events"), ("coverage", "records"),
                     ("coverage", "comparisons"), ("ledger_input", "assignments"),
                     ("delivery_sets",)):
            with self.subTest(path):
                rows = functools.reduce(lambda value, name: value[name], path, request)
                self.assertRefused(changed(request, *path, value=[*rows, rows[0]]))

    def test_malformed_value_raises_only_value_errors(self) -> None:
        # A value that a part accepts gives a valid report. No other error may leave the view.
        # The suites of the parts own the values inside a plan and inside a finished record.
        closed = {"plan", "record", "comparison"}
        request = {**make_request(make_plan(blocks=1)),
                   "replications": [replication(reason="running")]}
        strange = [None, True, -1, 1.5, "", "\ud800", [], [None], {}, {1: 2, "a": 3},
                   shapes.nested(), {"a"}, object()]
        paths = {tuple(0 if type(step) is int else step for step in path): path
                 for path in shapes.paths_of(request)
                 if path and path[0] != "plan" and not closed & set(path[:-1])}
        chosen = random.Random(5)
        for path in paths.values():
            for value in chosen.sample(strange, 1 if len(path) > 2 else 2):
                try:
                    view(shapes.replaced(request, path, value))
                except ValueError:
                    continue
                except Exception as error:  # noqa: BLE001 - every other type is the finding
                    self.fail(f"{path} = {type(value).__name__} raises {type(error).__name__}")

    def test_malformed_request_or_verifier_is_refused(self) -> None:
        for value in (None, [], "request", 1, {}, {1: 2}, shapes.nested()):
            with self.subTest(type(value).__name__):
                self.assertRefused(value)
        for verify in (None, True, "verify"):
            with self.subTest(verify=verify), self.assertRaises(ValueError):
                view(make_request(), verify)

    def test_refused_request_never_reaches_the_verifier(self) -> None:
        plan = make_plan()
        request = make_request(plan, repeats=[repeat_request(plan)])
        request["replications"] = [replication()]
        refused = {
            ("ledger_input", "series_id"): "series-9", ("ledger_input", "basis"): "basis-2",
            ("register_digest",): sha("other"), ("calibration",): None,
            ("outcomes", "rows"): None,
            ("exposure",): [{}], ("exposure", 0, "cache"): known("warm"),
            ("coverage", "comparisons", 0, "comparison"): {},
            ("repeats", 0, "cause"): "weather", ("history", 0, "stage"): "unknown",
            ("replications", 0, "project_id"): "project-9", ("channel", "reason"): "failed",
            ("audit", "missed"): known(-1), ("realized", 0, "kind"): "gift",
            ("recomputation",): known({}), ("delivery_sets",): [{}]}
        asked: list[Json] = []

        for path, value in refused.items():
            with self.subTest(path), self.assertRaises(ValueError):
                view(changed(request, *path, value=value),
                     lambda record: asked.append(record) or True)

        self.assertEqual(asked, [])

    def test_request_above_a_limit_gives_no_result(self) -> None:
        fine = make_plan()
        for safeguard in fine["safeguards"]:
            safeguard["margin"] = "0.0001"
        many = make_plan()
        many["statistics"]["draws"] = 10 ** 9
        wide = make_plan()
        wide["cells"] = [plans.make_cell("simple" if number == 0 else f"cell-{number}", "1/101")
                         for number in range(101)]
        wide["economics"]["adverse"][2]["value"] = {
            cell["cell_id"]: "1/101" for cell in wide["cells"]}
        for name, plan in {"margin": fine, "draws": many, "cells": wide}.items():
            with self.subTest(name):
                self.assertRefused(make_request(plan), "^work_limit$")

    def test_limits_of_the_planning_are_checked_before_the_verifier(self) -> None:
        def unasked(record: Json) -> bool:
            raise AssertionError("the verifier was asked")

        huge = make_plan()
        huge["statistics"]["sizes"][0]["allocation"] = {"simple": 10 ** 7}
        for number, size in enumerate(huge["statistics"]["sizes"]):
            size["allocation"] = {"simple": 10 ** 7 + number}
        narrow = make_plan()
        narrow["safeguards"][0]["margin"] = "0.00000001"
        for name, plan in (("sizing", huge), ("safeguard", narrow)):
            with self.subTest(name), self.assertRaisesRegex(ValueError, "work_limit"):
                view(make_request(plan), unasked)
        # A size above the budget is never simulated.
        dear = make_plan()
        dear["statistics"]["sizes"][-1].update(allocation={"simple": 10 ** 7},
                                               contrast_cost="1000000000")
        self.assertIn("budget_exceeded", view(make_request(dear))["planning"]["sizing"][
            "selection"]["sizes"][-1]["reasons"])
        pairs = calibration_table(ORDINARY * 30)
        plan = make_plan(calibration=pairs)
        plan["statistics"]["draws"] = 10_000
        with self.assertRaisesRegex(ValueError, "work_limit"):
            view(make_request(plan, calibration=pairs), unasked)

    def test_too_many_diagnostic_arms_are_refused_before_their_orders_are_listed(self) -> None:
        plan = make_plan("single_factor")
        extra = [{**copy.deepcopy(plan["arms"][-1]), "arm_id": f"arm-x{number}"}
                 for number in range(9)]
        plan["arms"] += extra
        plan["contrast"]["required_arms"] += [arm["arm_id"] for arm in extra]
        request = {**make_request(make_plan("single_factor")), "plan": plan}

        self.assertRefused(request, "^work_limit$")


class EvidenceTest(ViewCase):
    def test_each_failing_control_class_prevents_promotion_beside_good_savings(self) -> None:
        failed = {"fault_detected": known(False)}
        others = ({"alternative_accepted": known(False)}, {"fault_detected": unknown("timeout")},
                  {"alternative_accepted": unknown("timeout")}, None)
        cases = [*((number, failed) for number in range(len(plans.CLASSES))),
                 *((0, change) for change in others)]
        for number, change in cases:
            with self.subTest(plans.CLASSES[number], change=change):
                plan = make_plan()
                if change is None:
                    del plan["controls"][number]
                else:
                    plan["controls"][number].update(change)

                report = view(make_request(plan))

                self.assertWithheld(report, "controls_failed", "recomputation_absent")
                self.assertGreater(Fraction(report["estimate"]["interval"]["value"]["lower"]),
                                   Fraction(report["planning"]["threshold"]["h"]["value"]))

    def test_exposures_have_own_groups_and_stay_in_the_primary_population(self) -> None:
        request = make_request()
        cases = {"repeated": {"cache": known("repeated")}, "unknown": {"cache": unknown("timeout")},
                 "mode_violation": {"reading_mode": known("targeted")}}
        changed_ids = {}
        for number, (group, change) in enumerate(cases.items()):
            request["exposure"][number].update(change)
            changed_ids[group] = [request["exposure"][number]["assignment_id"]]

        report = view(request)

        groups = report["exposure_groups"]
        self.assertEqual({name: groups[name]["assignment_ids"] for name in cases}, changed_ids)
        self.assertEqual(len(groups["cold"]["assignment_ids"]), 15)
        everyone = sorted(row["assignment_id"] for row in planned_rows(request))
        self.assertEqual(report["populations"]["primary"]["assignment_ids"], everyone)
        for index, arm in enumerate(report["populations"]["primary"]["arms"]):
            parts = [groups[name]["arms"][index] for name in groups]
            self.assertEqual({part["arm_id"] for part in parts}, {arm["arm_id"]})
            self.assertEqual(sum(part["assigned"] for part in parts), arm["assigned"])
            self.assertEqual(sum(part["accepted"] for part in parts), arm["accepted"])
            self.assertEqual(sum(Fraction(part["cost"]["value"]) for part in parts),
                             Fraction(arm["cost"]["value"]))
            self.assertEqual(Fraction(arm["cost"]["value"]), sum(WINNING[arm["arm_id"]]))
        self.assertEqual(report["estimate"], winning()[1]["estimate"])
        self.assertIn("exposure_mismatch", report["reasons"])

    def test_missing_identifier_of_the_control_makes_the_evidence_incomplete(self) -> None:
        whole, _ = winning()
        lost = row_of(whole, CONTROL)["assignment_id"]
        for name, path in {"ledger": ("ledger_input", "assignments"),
                           "outcome": ("outcomes", "rows")}.items():
            with self.subTest(name):
                request = make_request()
                rows = request[path[0]][path[1]]
                rows[:] = [item for item in rows if item["assignment_id"] != lost]

                report = view(request)

                self.assertEqual(report["outcome"], "inconclusive")
                self.assertIn("evidence_incomplete", report["reasons"])
                self.assertEqual(report["facts"]["evidence"]["missing_ids"], [lost])
                self.assertIn(lost, report["populations"]["primary"]["assignment_ids"])
                self.assertEqual(report["failed_arms"], [])

    def test_missing_outcome_is_an_unknown_safeguard_and_not_a_smaller_base(self) -> None:
        request = make_request()
        request["outcomes"]["rows"].pop()

        report = view(request)

        self.assertIn("safeguard_unknown", report["reasons"])
        self.assertEqual([arm["assigned"] for arm in report["safeguards"]["outcomes"]["arms"]],
                         [6, 6, 6])

    def test_missing_exposure_is_a_mismatch(self) -> None:
        request = make_request()
        lost = request["exposure"].pop()["assignment_id"]

        report = view(request)

        self.assertGate(report, "exposure", "exposure_missing")
        self.assertIn(lost, report["exposure_groups"]["unknown"]["assignment_ids"])

    def test_unregistered_identifier_is_listed_and_makes_the_evidence_incomplete(self) -> None:
        base = make_request()
        first = base["ledger_input"]["assignments"][0]
        stranger = {"assignment_id": "a-stranger"}
        cases = {
            "ledger": (("ledger_input", "assignments"),
                       {**first, **stranger, "result_id": "r-stranger"}),
            "outcome": (("outcomes", "rows"), {**base["outcomes"]["rows"][0], **stranger}),
            "event": (("outcomes", "events"), {**base["outcomes"]["events"][0], **stranger}),
            "delivery": (("outcomes", "deliveries"),
                         {**base["outcomes"]["deliveries"][0], **stranger}),
            "failure": (("outcomes", "critical_failures"), {**stranger, "event_id": "event-1"}),
            "record": (("coverage", "records"), {**base["coverage"]["records"][0], **stranger}),
            "exposure": (("exposure",), {**base["exposure"][0], **stranger})}
        for name, (path, item) in cases.items():
            with self.subTest(name):
                rows = functools.reduce(lambda value, key: value[key], path, base)

                report = view(changed(base, *path, value=[*rows, item]))

                self.assertIn("evidence_incomplete", report["reasons"])
                self.assertEqual(report["facts"]["evidence"]["extra_ids"], ["a-stranger"])
                self.assertEqual(report["exclusions"], [
                    {"kind": "assignment", "id": "a-stranger", "reasons": ["not_registered"]}])
                self.assertEqual(len(report["populations"]["primary"]["assignment_ids"]), 18)

    def test_comparison_of_unregistered_results_is_extra_evidence(self) -> None:
        request = make_request()
        item = request["coverage"]["comparisons"][0]
        request["coverage"]["comparisons"].append({**item, "candidate_id": "a-stranger"})

        report = view(request)

        self.assertEqual(report["facts"]["evidence"]["extra_ids"], ["a-stranger"])
        self.assertIn("evidence_incomplete", report["reasons"])

    def test_incomplete_ledger_makes_the_evidence_incomplete(self) -> None:
        request = make_request()
        request["ledger_input"]["decisions"][0]["observed_at"] = AFTER

        report = view(request)

        self.assertIn("evidence_incomplete", report["reasons"])
        self.assertIn("ledger_incomplete", report["diagnostics"]["evidence_flags"])

    def test_outcome_that_differs_from_the_ledger_makes_the_evidence_incomplete(self) -> None:
        request, _ = winning()
        row = next(item for item in request["outcomes"]["rows"] if item["arm_id"] == CONTROL)
        row.update(accepted=known(False), first_accepted=known(False))

        report = view(confirmed(request))

        self.assertWithheld(report, "evidence_incomplete")
        self.assertEqual(report["diagnostics"]["evidence_flags"], ["outcome_differs"])

    def test_follow_up_must_have_its_length_before_the_cutoff(self) -> None:
        # The last record of the work was observed on the fifth day.
        for end, complete in (("2030-01-05T00:00:01Z", True), ("2030-01-05T00:00:00.999Z", False),
                              ("2030-01-01T00:00:01Z", False), (CUTOFF, True), (AFTER, False)):
            with self.subTest(end):
                request, _ = winning()
                for row in request["outcomes"]["rows"]:
                    row["follow_up_end"] = known(end)

                report = view(request)

                self.assertIs(report["facts"]["evidence"]["complete"], complete)
                self.assertEqual("follow_up_incomplete" in report["diagnostics"]["evidence_flags"],
                                 not complete)

    def test_every_follow_up_length_and_every_end_of_work_counts(self) -> None:
        request = make_request()
        rows = {arm: row_of(request, arm)["result_id"] for arm in ARMS}
        # The follow-up ends four days after the last record of the work.
        for path in (("follow_up", "duration_ms"), ("safeguards", 0, "follow_up_ms"),
                     ("safeguards", 1, "follow_up_ms")):
            for length, complete in ((4 * DAY_MS, True), (4 * DAY_MS + 1, False)):
                with self.subTest(path, length=length):
                    report = view(make_request(changed(make_plan(), *path, value=length)))

                    self.assertEqual(report["diagnostics"]["evidence_flags"],
                                     [] if complete else ["follow_up_incomplete"])
        for arm, result in rows.items():
            for observed, complete in (("2030-01-08T23:59:59Z", True),
                                       ("2030-01-08T23:59:59.0001Z", False)):
                with self.subTest(arm, observed=observed):
                    value = copy.deepcopy(request)
                    for item in value["ledger_input"]["decisions"]:
                        if item["result_id"] == result:
                            item["observed_at"] = observed

                    self.assertEqual(view(value)["diagnostics"]["evidence_flags"],
                                     [] if complete else ["follow_up_incomplete"])

    def test_follow_up_never_starts_before_the_frozen_plan(self) -> None:
        # Costs, decisions and coverage records take this time.
        with mock.patch.dict(globals(), EARLY="2029-12-01T00:00:00Z"):
            record_bytes.cache_clear()
            request = make_request()
        record_bytes.cache_clear()
        # Work before the frozen plan has a flag of its own.
        for end, flags in (("2030-01-01T00:00:01Z", ["work_before_plan"]),
                           ("2030-01-01T00:00:00.999Z",
                            ["follow_up_incomplete", "work_before_plan"])):
            with self.subTest(end):
                for row in request["outcomes"]["rows"]:
                    row["follow_up_end"] = known(end)

                self.assertEqual(view(request)["diagnostics"]["evidence_flags"], flags)

    def test_late_expense_or_measure_also_ends_the_work(self) -> None:
        request = make_request()
        name = row_of(request, SHADOW)["assignment_id"]
        late = copy.deepcopy(request)
        next(item for item in late["ledger_input"]["expenses"]
             if item["expense_id"] == f"x-{name}")["observed_at"] = FOLLOW_UP
        measured = copy.deepcopy(request)
        measured["ledger_input"]["measures"] = [
            {"measure_id": f"m-{row['assignment_id']}", "assignment_id": row["assignment_id"],
             "measure": "wait_time", "unit": "ms", "quantity": known("5"),
             "source_digest": sha("measure"),
             "observed_at": FOLLOW_UP if row["assignment_id"] == name else EARLY}
            for row in planned_rows(request)]
        for value in (late, measured):
            self.assertEqual(view(value)["diagnostics"]["evidence_flags"],
                             ["follow_up_incomplete"])

    def test_late_coverage_record_also_ends_the_work(self) -> None:
        for cutoff, flags in (("2030-01-08T23:59:59Z", []),
                              ("2030-01-08T23:59:59.0001Z", ["follow_up_incomplete"])):
            with self.subTest(cutoff):
                request = make_request()
                row = row_of(request, SHADOW)
                record = coverage_record(row, cutoff=cutoff)
                for item in request["coverage"]["records"]:
                    if item["assignment_id"] == row["assignment_id"]:
                        item["record"] = record
                for item in request["ledger_input"]["decisions"]:
                    if (item["result_id"], item["kind"]) == (row["result_id"], "procedural"):
                        item["evidence_digest"] = record["record_digest"]

                self.assertEqual(view(request)["diagnostics"]["evidence_flags"], flags)

    def test_work_without_a_known_time_has_no_follow_up(self) -> None:
        request = drop_result(make_request(), row_of(make_request(), SHADOW))
        name = f"x-{row_of(request, SHADOW)['assignment_id']}"
        request["ledger_input"]["expenses"] = [
            item for item in request["ledger_input"]["expenses"] if item["expense_id"] != name]

        self.assertEqual(view(request)["diagnostics"]["evidence_flags"],
                         ["follow_up_incomplete", "ledger_incomplete"])

    def test_unknown_outcomes_of_the_shadow_have_a_named_reason(self) -> None:
        request, _ = winning()
        for row in request["outcomes"]["rows"]:
            if row["arm_id"] == SHADOW:
                row.update({name: unknown("timeout") for name in row
                            if name not in ("assignment_id", "arm_id", "cell_id", "block_id",
                                            "follow_up_end")})

        report = view(confirmed(request))

        self.assertWithheld(report, "evidence_incomplete")
        self.assertEqual(report["diagnostics"]["evidence_flags"], ["outcome_unknown"])

    def test_unverified_expense_has_no_cost_and_withholds_every_result(self) -> None:
        request = make_request()
        doubted = request["ledger_input"]["expenses"][0]

        report = view(request, refusing(doubted))

        self.assertGate(report, "cost_basis", "expense_unverified")
        self.assertGate(report, "interval", "expense_unverified")
        self.assertEqual(report["estimate"]["interval"], unknown("expense_unverified"))
        self.assertEqual(report["planning"]["threshold"]["net"]["value"], None)
        for code in ("cost_basis_unverified", "interval_withheld", "threshold_missing",
                     "sensitivity_missing", "evidence_incomplete"):
            self.assertIn(code, report["reasons"])
        self.assertEqual(report["denominators"]["accepted"], 18)

    def test_expense_without_shares_withholds_the_price_although_every_row_is_known(self) -> None:
        for purpose, kept in (("recurring", False), ("one_time", True)):
            with self.subTest(purpose):
                request = make_request()
                request["ledger_input"]["expenses"].append(
                    expense("x-shared", "3", None, purpose=purpose))

                report = view(request)

                self.assertEqual({row["cost_state"] for row in report["ledger"]["rows"]}, {"known"})
                self.assertGate(report, "cost_basis", "expense_unallocated")
                self.assertIs(report["estimate"]["savings"]["value"] is not None, kept)
                # Without its investment the trial has no H, and without its costs no net.
                found = report["planning"]["threshold"]
                self.assertIs(found["h"]["value"] is not None, not kept)
                self.assertIsNone(found["net"]["value"])
                self.assertIn("threshold_missing", report["reasons"])
                costs = {arm["cost"]["value"] is not None
                         for arm in report["populations"]["primary"]["arms"]}
                self.assertEqual(costs, {kept})

    def test_unknown_amount_without_shares_names_both_reasons(self) -> None:
        request = make_request()
        request["ledger_input"]["expenses"].append(expense("x-shared", None, None))

        self.assertGate(view(request), "cost_basis", "expense_unallocated", "price_unverified")

    def test_missing_results_are_no_reason_for_an_unknown_cost(self) -> None:
        request = make_request(stopped=lambda row: row["arm_id"] == CONTROL)
        name = f"x-{row_of(request, CONTROL)['assignment_id']}"
        item = next(item for item in request["ledger_input"]["expenses"]
                    if item["expense_id"] == name)
        item["costs"][0].update(value=None, reason="price_unverified")

        report = view(request)

        self.assertEqual(report["ledger"]["arms"][0]["prices"][0]["reasons"],
                         ["no_accepted_results", "price_unverified"])
        self.assertGate(report, "interval", "price_unverified")

    def test_second_basis_is_shown_and_never_added(self) -> None:
        request, expected = winning()
        for item in request["ledger_input"]["expenses"]:
            item["costs"].append({"basis": "basis-2", "unit": "unit-1", "value": None,
                                  "reason": "price_unverified"})

        report = view(confirmed(request))

        self.assertEqual((report["outcome"], report["estimate"]),
                         ("local_only", expected["estimate"]))
        self.assertEqual([row["basis"] for row in report["ledger"]["arms"][0]["prices"]],
                         ["basis-1", "basis-2"])

    def test_unknown_outcome_of_a_timeout_withholds_the_safeguard(self) -> None:
        request, _ = winning()
        request["outcomes"]["rows"][0]["elapsed_ms"] = unknown("timeout")

        report = view(confirmed(request))

        self.assertWithheld(report, "safeguard_unknown")

    def test_worse_safeguard_prevents_promotion_and_names_its_cell(self) -> None:
        request, _ = winning()
        row = next(item for item in request["outcomes"]["rows"] if item["arm_id"] == CANDIDATE)
        row["rework"] = known(1)

        report = view(confirmed(request))

        self.assertWithheld(report, "safeguard_worse")
        self.assertEqual(report["facts"]["losing_cells"], ["simple"])


class StatisticsTest(ViewCase):
    def small(self, blocks: int, costs: Mapping[str, tuple[Any, ...]], **options: Any) -> Json:
        return make_request(make_plan(blocks=blocks), costs_by_block(costs), **options)

    def test_recorded_series_has_its_recorded_interval(self) -> None:
        request = self.small(3, {CONTROL: (10, 20, 8), SHADOW: (10, 20, 8),
                                 CANDIDATE: (6, 18, 7)})

        estimate = view(request)["estimate"]

        self.assertEqual(estimate["savings"], known("7/3"))
        self.assertEqual(estimate["interval"], known({
            "lower": "2", "upper": "10/3", "level": "0.95", "draws": 8, "lower_rank": 1,
            "upper_rank": 8}))

    def test_undefined_draw_of_any_required_arm_withholds_the_interval(self) -> None:
        for arm in ARMS:
            with self.subTest(arm):
                request = make_request(stopped=lambda row, arm=arm: row["arm_id"] == arm
                                       and block_number(row) > 1)

                report = view(request)

                self.assertGate(report, "interval", "undefined_draw")
                self.assertEqual(report["estimate"]["interval"], unknown("undefined_draw"))
                self.assertGreater(report["estimate"]["undefined_draws"], 0)
                self.assertEqual(len(report["estimate"]["archive"]["indices"]), 8)
                self.assertEqual(report["outcome"], "inconclusive")
                self.assertIn("interval_withheld", report["reasons"])

    def test_undersized_stratum_or_missing_minimum_withholds_the_interval(self) -> None:
        for minimum, reason in (({"simple": 7}, "stratum_undersized"), ({}, "minimum_missing")):
            with self.subTest(reason):
                plan = make_plan(minimum_blocks=minimum)

                report = view(make_request(plan))

                self.assertGate(report, "interval", reason)
                self.assertEqual(report["outcome"], "inconclusive")
                self.assertIsNotNone(report["estimate"]["savings"]["value"])

    def test_shadow_arm_never_rescues_a_loss_against_ordinary_work(self) -> None:
        for blocks in (1, 6):
            with self.subTest(blocks):
                request = self.small(blocks, {CONTROL: (100,) * 6, SHADOW: (104,) * 6,
                                              CANDIDATE: (101,) * 6})

                report = view(request)

                self.assertEqual(report["estimate"]["savings"], known("-1"))
                self.assertEqual(report["estimate"]["diagnostics"], {
                    "shadow_overhead": known("4"), "difference_to_shadow": known("3")})
                self.assertEqual(report["outcome"], "inconclusive")
                if blocks == 6:
                    self.assertGate(report, "threshold", "savings_not_above_threshold")

    def test_outlier_stays_in_the_primary_result_beside_all_diagnostics(self) -> None:
        costs = {**WINNING, CONTROL: (10, 11, 10, 9, 10, 70)}
        request = make_request(costs=costs_by_block(costs))

        report = view(request)

        self.assertEqual(report["estimate"]["savings"], known("14"))
        self.assertEqual(report["estimate"]["leave_one_out"],
                         {"block_id": "block-6", "savings": known("4")})
        feedback = report["feedback"]
        self.assertEqual(feedback, decision.feedback_value(request["audit"]))
        self.assertEqual([feedback[name]["value"] for name in (
            "audit_miss_rate", "duplicate_rate", "tested_hypothesis_share")],
            ["0.15", "0.25", "0.8"])
        self.assertEqual([row["value"] for row in feedback["level_costs"]], ["0.5", "1.5"])
        self.assertEqual(report["realized"]["net"], known("10/3"))

    def test_changed_mix_reverses_the_saving_and_withholds_the_broad_claim(self) -> None:
        def cost(row: Json) -> int:
            table = {"simple": (10, 10, 9), "complex": (20, 20, 25)}
            return table[row["cell_id"]][ARMS.index(row["arm_id"])]

        plan, table = mixed_plan()
        report = view(make_request(plan, cost, calibration=table))
        even_plan, even_table = mixed_plan("1/2", "0.5")
        even = view(make_request(even_plan, cost, calibration=even_table))

        self.assertEqual(report["estimate"]["savings"], known("0.4"))
        self.assertEqual(even["estimate"]["savings"], known("-2"))
        mix = next(case for case in report["planning"]["sensitivity"]["cases"]
                   if case["kind"] == "cache_mix")
        self.assertEqual((mix["savings"], mix["sign_reversed"]), (known("-2"), True))
        self.assertEqual(report["estimate"]["cells"]["complex"]["savings"], known("-5"))
        for found in (report, even):
            self.assertEqual(found["facts"]["losing_cells"], ["complex"])
            self.assertEqual(found["broad_claim"], "withheld")
        self.assertIs(report["facts"]["sign_reversed"], True)

    def test_losing_cell_withholds_only_the_broad_claim_of_a_supported_series(self) -> None:
        plan, table = mixed_plan()
        plan["economics"]["adverse"][2]["value"] = {"simple": "9/10", "complex": "0.1"}
        request = confirmed(make_request(
            plan, lambda row: 10 if row["arm_id"] != CANDIDATE
            else 5 if row["cell_id"] == "simple" else 11, calibration=table))

        report = view(request)

        self.assertEqual((report["outcome"], report["broad_claim"]), ("local_only", "withheld"))
        self.assertEqual(report["facts"]["losing_cells"], ["complex"])

    def test_saving_that_equals_the_threshold_is_not_enough(self) -> None:
        request = make_request(costs=lambda row: 10 if row["arm_id"] != CANDIDATE else 6,
                               investment="78")

        report = view(request)

        self.assertEqual(report["planning"]["threshold"]["h"], known("4"))
        self.assertEqual(report["estimate"]["interval"]["value"]["lower"], "4")
        self.assertGate(report, "threshold", "savings_not_above_threshold")
        self.assertEqual(report["planning"]["threshold"]["net"], known("0"))

    def test_missing_forecast_withholds_the_threshold(self) -> None:
        plan = make_plan()
        plan["economics"]["acceptance_forecast"] = unknown("not_forecast")

        report = view(make_request(plan))

        self.assertGate(report, "threshold", "threshold_missing")
        self.assertGate(report, "sensitivity", "sensitivity_missing")
        self.assertIsNotNone(report["planning"]["threshold"]["break_even_volume"]["value"])

    def test_adverse_case_alone_prevents_promotion(self) -> None:
        plan = make_plan()
        plan["economics"]["adverse"][3]["value"] = "90"

        report = view(confirmed(make_request(plan)))

        self.assertWithheld(report, "sensitivity_failed")

    def test_trial_with_fewer_blocks_than_its_size_is_exploratory(self) -> None:
        plan = make_plan()
        for number, size in enumerate(plan["statistics"]["sizes"]):
            size["allocation"] = {"simple": 7 + number}

        report = view(confirmed(make_request(plan)))

        self.assertWithheld(report, "sizing_exploratory")
        self.assertGate(report, "sizing", "blocks_below_size")
        self.assertEqual(report["planning"]["sizing"]["selection"]["gate"]["passed"], True)

    def test_smaller_budget_of_plan_and_authority_limits_the_size(self) -> None:
        for path in (("limits", "budget"), ("authority", "budget")):
            with self.subTest(path):
                report = view(confirmed(make_request(changed(make_plan(), *path, value="10"))))

                self.assertWithheld(report, "sizing_exploratory")

    def test_unproven_precision_prevents_promotion(self) -> None:
        plan = make_plan()
        plan["safeguards"][1]["margin"] = "0.3"
        request = make_request(plan)

        report = view(confirmed(request))

        self.assertGate(report, "precision", "limit_above_margin")
        self.assertIn("precision_unproven", report["reasons"])

    def test_missing_or_unknown_harm_count_leaves_a_safeguard_unproven(self) -> None:
        for name in ("missing", "unknown"):
            with self.subTest(name):
                request, _ = winning()
                events = request["outcomes"]["events"]
                harmed = row_of(request, CANDIDATE)["assignment_id"]
                index = next(number for number, item in enumerate(events)
                             if item["assignment_id"] == harmed)
                if name == "missing":
                    del events[index]
                else:
                    events[index]["events"] = unknown("timeout")

                report = view(confirmed_events(request))

                self.assertWithheld(report, "evidence_incomplete", "precision_unproven")
                self.assertGate(report, "precision", "event_unknown")


class UnknownHarmTest(ViewCase):
    """An unknown count of harm is neither harm nor its absence."""

    def with_counts(self, request: Json, counts: Mapping[tuple[str, str], Json | None]) -> Json:
        """Replace counts by safeguard and assignment. None removes the record."""
        request = copy.deepcopy(request)
        kept = []
        for item in request["outcomes"]["events"]:
            count = counts.get((item["safeguard_id"], item["assignment_id"]), item["events"])
            kept += [] if count is None else [{**item, "events": count}]
        request["outcomes"]["events"] = kept
        return request

    def assertUnknown(self, report: Json, safeguard: str, arm: str) -> None:
        self.assertEqual((report["outcome"], report["export_allowed"]), ("inconclusive", False))
        self.assertIn("evidence_incomplete", report["reasons"])
        self.assertEqual(report["diagnostics"]["evidence_flags"], ["harm_unknown"])
        self.assertEqual(report["diagnostics"]["unknown_harm"],
                         [{"safeguard_id": safeguard, "arm_id": arm}])

    def test_unknown_count_of_any_arm_withholds_support(self) -> None:
        for claim in ("absolute", "comparative"):
            plan = make_plan()
            for safeguard in plan["safeguards"]:
                safeguard["claim"] = claim
            request = confirmed(make_request(plan))
            self.assertEqual(view(request)["diagnostics"]["unknown_harm"], [])
            for safeguard, arm, count in itertools.product(
                    ("safeguard-1", "safeguard-2"), ARMS, (unknown("timeout"), None)):
                with self.subTest(claim, safeguard=safeguard, arm=arm, count=count):
                    name = row_of(request, arm)["assignment_id"]

                    report = view(confirmed_events(
                        self.with_counts(request, {(safeguard, name): count})))

                    self.assertUnknown(report, safeguard, arm)

    def test_block_with_one_known_and_one_unknown_count_is_unknown(self) -> None:
        plan, table = mixed_plan()
        request = make_request(plan, lambda row: 6 if row["arm_id"] == CANDIDATE else 10,
                               calibration=table)
        for arm in ARMS:
            with self.subTest(arm):
                name = row_of(request, arm)["assignment_id"]

                report = view(self.with_counts(
                    request, {("safeguard-1", name): unknown("timeout")}))

                self.assertUnknown(report, "safeguard-1", arm)

    def test_confirmed_harm_beside_an_unknown_count_is_a_failure(self) -> None:
        plan, table = mixed_plan()
        request = make_request(plan, calibration=table)
        for arm in ARMS:
            first, second = [row["assignment_id"] for row in planned_rows(request)
                             if row["arm_id"] == arm and block_number(row) == 1]
            for count in (unknown("timeout"), None):
                with self.subTest(arm, count=count):
                    report = view(self.with_counts(request, {
                        ("safeguard-1", first): known(1), ("safeguard-1", second): count}))

                    self.assertEqual(report["outcome"], "failure")
                    self.assertEqual([row["arm_id"] for row in report["failed_arms"]], [arm])
                    self.assertEqual(report["diagnostics"]["evidence_flags"], ["harm_unknown"])


def with_harm(request: Json, harmed: Mapping[str, Iterable[int]], safeguard: str = "safeguard-2",
              count: Json | None = None) -> Json:
    """Report harm of every task of an arm in these blocks. The second safeguard is soft."""
    request = copy.deepcopy(request)
    places = {(arm, block) for arm, blocks in harmed.items() for block in blocks}
    names = {row["assignment_id"] for row in planned_rows(request)
             if (row["arm_id"], block_number(row)) in places}
    for item in request["outcomes"]["events"]:
        if item["safeguard_id"] == safeguard and item["assignment_id"] in names:
            item["events"] = known(1) if count is None else count
    return request


def claiming(claim: str, *, hard: bool = False, plan: Json | None = None) -> Json:
    """Return a complete series whose second safeguard makes this claim."""
    plan = make_plan() if plan is None else plan
    plan["safeguards"][1].update(claim=claim, hard=hard)
    return confirmed(make_request(plan))


def resealed(report: Json, *path: Any, value: Any) -> Json:
    """Change a term of the comparison, every digest of it and the verdict."""
    report = changed(report, *path, value=value)
    digest = content_digest(report["comparison"])
    report = changed(report, "comparison_digest", value=digest)
    report = changed(report, "facts", "subject", "comparison_digest", value=digest)
    return {**report, **decision.decide(report["facts"])}


class MoreHarmTest(ViewCase):
    """More harm of the candidate than of ordinary work withholds support."""

    CLAIMS = ("absolute", "comparative")

    def shown(self, report: Json, safeguard: str = "safeguard-2") -> Json:
        """Return the state of a safeguard and the harmed and open blocks of every arm."""
        row = next(row for row in report["safeguards"]["harm"]["safeguards"]
                   if row["safeguard_id"] == safeguard)
        return {"state": row["state"], **{arm["arm_id"]: (arm["harmed"], arm["unknown"])
                                          for arm in row["arms"]}}

    def test_more_harmed_blocks_of_the_candidate_withhold_support(self) -> None:
        for claim in self.CLAIMS:
            request = claiming(claim)
            for harmed in ({CANDIDATE: [1]}, {CONTROL: [1], CANDIDATE: [1, 2]},
                           {CONTROL: [1, 2], CANDIDATE: [4, 5, 6]},
                           {SHADOW: [1, 2, 3], CANDIDATE: [1]}):
                with self.subTest(claim, harmed=harmed):
                    report = view(confirmed_events(with_harm(request, harmed)))

                    self.assertWithheld(report, "safeguard_worse")
                    self.assertEqual(report["failed_arms"], [])
                    self.assertIs(golden.validate_savings_view(report), report)

    def test_equal_or_less_harm_of_the_candidate_keeps_support(self) -> None:
        for claim in self.CLAIMS:
            request = claiming(claim)
            for harmed in ({}, {CONTROL: [1], CANDIDATE: [6]}, {CONTROL: [1, 2], CANDIDATE: [3]},
                           {CONTROL: [4]}, {SHADOW: [1, 2, 3, 4, 5, 6]}):
                with self.subTest(claim, harmed=harmed):
                    report = view(confirmed_events(with_harm(request, harmed)))

                    self.assertEqual((report["outcome"], report["reasons"]),
                                     ("local_only", ["replication_missing"]))
                    self.assertEqual(report["broad_claim"], "allowed")
                    self.assertIs(golden.validate_savings_view(report), report)

    def test_blocks_count_and_not_their_events_or_tasks(self) -> None:
        many = with_harm(claiming("absolute"), {CANDIDATE: [1]}, count=known(9))
        self.assertEqual(view(confirmed_events(with_harm(many, {CONTROL: [2]})))["outcome"],
                         "local_only")
        for unit in ("team", "project"):
            request = claiming("absolute", plan=unit_plan(unit, "mixed"))
            names = Counter((row["arm_id"], block_number(row)) for row in planned_rows(request))
            single = next(block for block in range(1, 7) if names[CONTROL, block] == 1)
            several = next(block for block in range(1, 7) if names[CANDIDATE, block] > 1)
            for blocks, state in ([several], "kept"), ([several, single], "worse"):
                with self.subTest(unit, blocks=blocks):
                    report = view(confirmed_events(with_harm(
                        request, {CONTROL: [single], CANDIDATE: blocks})))

                    self.assertEqual(self.shown(report), {
                        "state": state, CONTROL: (1, 0), SHADOW: (0, 0),
                        CANDIDATE: (len(blocks), 0)})
                    self.assertEqual("safeguard_worse" in report["reasons"], state == "worse")

    def test_one_worse_safeguard_is_not_balanced_by_another_one(self) -> None:
        plan = make_plan()
        for safeguard in plan["safeguards"]:
            safeguard["hard"] = False
        request = confirmed(make_request(plan))
        for better, worse in (("safeguard-1", "safeguard-2"), ("safeguard-2", "safeguard-1")):
            with self.subTest(worse):
                value = with_harm(request, {CONTROL: [1, 2, 3]}, better)

                report = view(confirmed_events(with_harm(value, {CANDIDATE: [1]}, worse)))

                self.assertWithheld(report, "safeguard_worse")
                self.assertEqual([self.shown(report, name)["state"] for name in (better, worse)],
                                 ["kept", "worse"])

    def test_loss_under_a_hard_safeguard_stays_a_failure(self) -> None:
        for claim, harmed, failed, reasons in (
                ("absolute", {CANDIDATE: [1]}, [CANDIDATE], ["safeguard_worse"]),
                ("absolute", {CONTROL: [1], CANDIDATE: [2]}, [CONTROL, CANDIDATE], []),
                ("absolute", {SHADOW: [1]}, [SHADOW], []),
                ("comparative", {CONTROL: [1], CANDIDATE: [2, 3]}, [CANDIDATE],
                 ["safeguard_worse"])):
            with self.subTest(claim, harmed=harmed):
                report = view(confirmed_events(with_harm(claiming(claim, hard=True), harmed)))

                self.assertEqual((report["outcome"], report["reasons"]),
                                 ("failure", ["hard_safeguard_loss", *reasons]))
                self.assertEqual([arm["arm_id"] for arm in report["failed_arms"]], failed)
                self.assertIs(golden.validate_savings_view(report), report)

    def test_unknown_count_is_read_against_every_statement(self) -> None:
        for harmed, unclear, state in (
                ({}, {CANDIDATE: [1]}, "unknown"),
                ({}, {CONTROL: [1]}, "kept"),
                ({CONTROL: [1]}, {CANDIDATE: [2]}, "kept"),
                ({CONTROL: [1], CANDIDATE: [1]}, {CANDIDATE: [2]}, "unknown"),
                ({CANDIDATE: [1]}, {CONTROL: [2]}, "unknown"),
                ({CANDIDATE: [1, 2]}, {CONTROL: [2]}, "worse"),
                ({CANDIDATE: [1]}, {SHADOW: [1, 2]}, "worse")):
            for claim in self.CLAIMS:
                with self.subTest(claim, harmed=harmed, unclear=unclear):
                    request = with_harm(claiming(claim), harmed)

                    report = view(confirmed_events(with_harm(
                        request, unclear, count=unknown("timeout"))))

                    self.assertEqual(self.shown(report), {"state": state, **{
                        arm: (len(harmed.get(arm, [])), len(unclear.get(arm, [])))
                        for arm in ARMS}})
                    self.assertEqual(report["outcome"], "inconclusive")
                    self.assertIn("evidence_incomplete", report["reasons"])
                    self.assertEqual("safeguard_worse" in report["reasons"], state == "worse")
                    self.assertIs(golden.validate_savings_view(report), report)

    def test_known_harm_counts_beside_an_unknown_count_of_its_block(self) -> None:
        plan, table = mixed_plan()
        request = with_harm(make_request(plan, calibration=table), {CANDIDATE: [1]})
        name = row_of(request, CANDIDATE)["assignment_id"]
        next(item for item in request["outcomes"]["events"] if (
            item["safeguard_id"], item["assignment_id"]) == ("safeguard-2", name))[
                "events"] = unknown("timeout")

        report = view(request)

        self.assertEqual(self.shown(report), {
            "state": "worse", CONTROL: (0, 0), SHADOW: (0, 0), CANDIDATE: (1, 0)})
        self.assertIn("safeguard_worse", report["reasons"])

    def test_report_shows_the_harm_of_every_arm_in_one_order(self) -> None:
        request = with_harm(claiming("absolute"), {CONTROL: [1], SHADOW: [2, 3], CANDIDATE: [4]})
        mixed = copy.deepcopy(request)
        mixed["outcomes"]["events"].reverse()
        mixed["plan"]["safeguards"].reverse()

        report, other = view(confirmed_events(request)), view(confirmed_events(mixed))

        def arms(*harmed: int) -> list[Json]:
            counts = [{"blocks": 6, "harmed": count, "unknown": 0} for count in harmed]
            return [{"arm_id": arm, **count, "cells": [{"cell_id": "simple", **count}]}
                    for arm, count in zip(ARMS, counts)]

        self.assertEqual(report["safeguards"]["harm"], {
            "gate": {"passed": True, "reasons": []}, "losing_cells": [], "safeguards": [
                {"safeguard_id": "safeguard-1", "state": "kept", "arms": arms(0, 0, 0)},
                {"safeguard_id": "safeguard-2", "state": "kept", "arms": arms(1, 2, 1)}]})
        self.assertEqual(canonical(report["safeguards"]), canonical(other["safeguards"]))

    def test_component_with_more_harm_is_doubtful(self) -> None:
        request = confirmed(make_request(make_plan("single_factor")))
        self.assertEqual(view(request)["component"], "supported")

        report = view(confirmed_events(with_harm(request, {CANDIDATE: [1]})))

        self.assertEqual(report["component"], "doubtful")
        self.assertEqual(report["reasons"], ["safeguard_worse", "stage_not_confirmatory"])

    def test_replication_with_more_harm_speaks_against_the_candidate(self) -> None:
        request, _ = winning()
        for name, others in (("alone", []), ("beside a success", [replication("3")])):
            with self.subTest(name):
                request["replications"] = [trial("harm"), *others]

                report = view(confirmed_events(request))

                self.assertEqual((report["outcome"], report["reasons"]),
                                 ("local_only", ["replication_failed"]))
                self.assertEqual((report["export_allowed"], report["export_blockers"]),
                                 (False, ["replication-2"]))
                row = report["portability"]["rows"][0]
                self.assertEqual((row["state"], row["reasons"]), ("failed", ["safeguard_worse"]))


class ShownHarmTest(ViewCase):
    """The check of a finished report derives the comparison of the harm again."""

    PLACE = ("safeguards", "harm")

    def assertContradicts(self, report: Json, cases: Mapping[str, tuple[str, Json]]) -> None:
        for name, (message, changes) in cases.items():
            with self.subTest(name):
                value = report
                for path, new in changes.items():
                    value = changed(value, *path, value=new)
                with self.assertRaisesRegex(ValueError, f"^{message}$"):
                    golden.validate_savings_view({**value, **decision.decide(value["facts"])})

    def test_report_without_its_reason_is_refused(self) -> None:
        passed = {"passed": True, "reasons": []}
        gate, rows = (*self.PLACE, "gate"), (*self.PLACE, "safeguards")
        fact, state = ("facts", "gates", "safeguards"), (*rows, 1, "state")
        for claim in ("absolute", "comparative"):
            report = view(confirmed_events(with_harm(claiming(claim), {CANDIDATE: [1]})))
            self.assertIs(golden.validate_savings_view(report), report)
            self.assertContradicts(report, {
                f"{claim} fact": ("a gate contradicts the values", {fact: passed}),
                f"{claim} gate": ("a harm contradicts its state", {fact: passed, gate: passed}),
                f"{claim} state": ("a harm contradicts its state", {
                    fact: passed, gate: passed, state: "kept"}),
                f"{claim} count": ("a harm count contradicts its limit", {
                    fact: passed, gate: passed, state: "kept",
                    (*rows, 1, "arms", 2, "harmed"): 0}),
                f"{claim} arm": ("the harm has other arms", {
                    fact: passed, gate: passed, state: "kept",
                    (*rows, 1, "arms"): report["safeguards"]["harm"]["safeguards"][1]["arms"][:2]}),
                f"{claim} safeguard": ("the harm has other safeguards", {
                    fact: passed, gate: passed,
                    rows: report["safeguards"]["harm"]["safeguards"][:1]})})
        with self.assertRaises(ValueError):
            golden.validate_savings_view(plans.without(report, self.PLACE))

    def test_count_must_fit_the_blocks_and_the_flag(self) -> None:
        _, report = winning()
        arms = (*self.PLACE, "safeguards", 1, "arms")
        self.assertContradicts(report, {
            "blocks": ("the harm has other blocks", {(*arms, 1, "blocks"): 7}),
            "harmed": ("the harm has other blocks", {(*arms, 1, "harmed"): 7}),
            "both": ("the harm has other blocks", {
                (*arms, 1, "harmed"): 4, (*arms, 1, "unknown"): 3}),
            "unknown": ("a harm count contradicts its flag", {(*arms, 1, "unknown"): 1}),
            "loss of the shadow": ("a loss without its harm", {("facts", "hard_losses"): [
                {"arm_id": SHADOW, "role": "shadow", "safeguard_id": "safeguard-1"}]})})
        for field, value in (("blocks", 0), ("harmed", -1), ("unknown", -1), ("harmed", False)):
            with self.subTest(field, value=value), self.assertRaises(ValueError):
                golden.validate_savings_view(changed(report, *arms, 1, field, value=value))

    LOSSES, FAILED = ("facts", "hard_losses"), {"absolute": ARMS, "comparative": ARMS[1:]}

    def test_harm_beyond_a_hard_safeguard_needs_its_loss(self) -> None:
        for claim, failed in self.FAILED.items():
            report = view(confirmed_events(with_harm(claiming(claim, hard=True), {
                CONTROL: [1], SHADOW: [2, 3], CANDIDATE: [4, 5]})))
            losses = report["facts"]["hard_losses"]
            self.assertEqual(tuple(row["arm_id"] for row in losses), failed)
            self.assertIs(golden.validate_savings_view(report), report)
            self.assertContradicts(report, {f"{claim} {row['arm_id']}": (
                "a harm without its loss",
                {self.LOSSES: [item for item in losses if item != row]}) for row in losses})
            self.assertContradicts(report, {f"{claim} without all": (
                "a harm without its loss", {self.LOSSES: []})})

    def test_harm_under_a_soft_safeguard_is_no_loss(self) -> None:
        for claim in self.FAILED:
            report = view(confirmed_events(with_harm(claiming(claim), {
                SHADOW: [2, 3], CANDIDATE: [4, 5]})))
            self.assertEqual(report["facts"]["hard_losses"], [])
            self.assertContradicts(report, {f"{claim} {arm}": ("a loss without its harm", {
                self.LOSSES: [{"arm_id": arm, "role": role, "safeguard_id": "safeguard-2"}]})
                for arm, role in ((SHADOW, "shadow"), (CANDIDATE, "candidate"))})

    def test_open_count_is_no_loss_of_a_finished_report(self) -> None:
        for claim, harmed, unclear in (("absolute", {}, {SHADOW: [1]}),
                                       ("comparative", {CANDIDATE: [1]}, {CONTROL: [2]})):
            value = with_harm(claiming(claim, hard=True), harmed)
            report = view(confirmed_events(with_harm(value, unclear, count=unknown("timeout"))))
            self.assertEqual(report["facts"]["hard_losses"], [])
            self.assertIs(golden.validate_savings_view(report), report)

    def test_changed_kind_of_a_safeguard_needs_other_losses_and_another_digest(self) -> None:
        reports = {hard: view(confirmed_events(with_harm(
            claiming("absolute", hard=hard), {CANDIDATE: [1]}))) for hard in (True, False)}
        path = "comparison", "safeguards", 1, "hard"
        for hard, message in ((True, "a loss without its harm"),
                              (False, "a harm without its loss")):
            with self.subTest(hard=hard), self.assertRaisesRegex(ValueError, f"^{message}$"):
                golden.validate_savings_view(resealed(reports[hard], *path, value=not hard))
        # Without the plan nobody sees this change, but it is another comparison.
        hidden = resealed(changed(reports[True], *self.LOSSES, value=[]), *path, value=False)
        self.assertIs(golden.validate_savings_view(hidden), hidden)
        self.assertEqual(hidden["comparison_digest"], reports[False]["comparison_digest"])
        self.assertNotEqual(hidden["comparison_digest"], reports[True]["comparison_digest"])

    def test_loss_under_a_comparison_needs_more_harm_than_the_control(self) -> None:
        report = view(confirmed_events(with_harm(claiming("comparative", hard=True), {
            CONTROL: [1], SHADOW: [2], CANDIDATE: [3]})))
        self.assertEqual(report["failed_arms"], [])
        self.assertContradicts(report, {arm: ("a loss without its harm", {
            ("facts", "hard_losses"): [{"arm_id": arm, "role": role,
                                        "safeguard_id": "safeguard-2"}]})
            for arm, role in ((SHADOW, "shadow"), (CANDIDATE, "candidate"))})


def unit_plan(unit: str, tasks: str) -> Json:
    """Build a series of teams or projects whose arms have the same tasks, other ones or both."""
    blocks = [plans.team_block(number) for number in range(1, 7)]
    for number, block in enumerate(blocks, 1):
        block["unit"] = unit
        if tasks == "other" or (tasks == "mixed" and number % 2):
            for item in block["units"]:
                item["tasks"] = [plans.make_task(f"task-{number}-{item['arm']}-{index}")
                                 for index in range(1 + number % 3)]
    return plans.set_blocks(make_plan(), blocks)


class UnitTest(ViewCase):
    """In blocks of teams or projects each arm has own units, with the same tasks or other ones."""

    PAIRS = {"same": 6, "mixed": 3, "other": 0}

    def series(self) -> Iterator[tuple[str, Json, Json]]:
        prices = {CONTROL: "10", SHADOW: "10", CANDIDATE: "3"}
        for unit in ("team", "project"):
            for tasks in self.PAIRS:
                request = confirmed(make_request(unit_plan(unit, tasks),
                                                 lambda row: prices[row["arm_id"]]))
                yield f"{unit} {tasks}", request, view(request)

    def test_series_of_every_unit_has_a_valid_report(self) -> None:
        for name, request, report in self.series():
            with self.subTest(name):
                pairs = report["safeguards"]["obligations"]["pairs"]
                missing = [] if pairs else ["comparison_missing"]

                self.assertEqual(len(pairs), self.PAIRS[name.split()[1]])
                self.assertEqual({(pair["control_id"], pair["candidate_id"]) for pair in pairs}, {
                    (one["assignment_id"], other["assignment_id"])
                    for one, other in pairs_of(planned_rows(request), CONTROL, CANDIDATE)})
                self.assertGate(report, "obligations", *missing)
                self.assertEqual(report["diagnostics"]["evidence_flags"], [])
                self.assertEqual([gate for gate, value in report["facts"]["gates"].items()
                                  if not value["passed"]], ["obligations"] if missing else [])
                self.assertEqual(report["outcome"], "inconclusive" if missing else "local_only")
                self.assertIs(golden.validate_savings_view(report), report)

    def test_pair_that_the_plan_gives_cannot_be_left_out_or_added(self) -> None:
        place = ("safeguards", "obligations", "pairs")
        for name, _, report in self.series():
            pairs, entries = report["safeguards"]["obligations"]["pairs"], report["ledger"]["rows"]
            single = [next(row["assignment_id"] for row in entries if row["arm_id"] == arm)
                      for arm in (CONTROL, CANDIDATE)]
            stranger = {"control_id": single[0], "candidate_id": single[1], "state": "equal",
                        "reasons": []}
            for value in (pairs[1:] if pairs else [stranger], [*pairs, stranger], pairs[::-1]):
                if value == pairs:
                    continue
                with self.subTest(name, pairs=len(value)):
                    with self.assertRaisesRegex(ValueError, "^a pair is missing or unknown$"):
                        golden.validate_savings_view(changed(report, *place, value=value))

    def test_report_binds_every_assignment_to_its_task(self) -> None:
        for name, request, report in self.series():
            with self.subTest(name):
                fields = ("assignment_id", "task_id", "input_digest", "repetition")
                self.assertEqual(report["populations"]["tasks"], sorted(
                    ({field: row[field] for field in fields} for row in planned_rows(request)),
                    key=lambda row: row["assignment_id"]))
                for field, value in (("task_id", "task-other"), ("input_digest", sha("other")),
                                     ("repetition", 2)):
                    with self.assertRaisesRegex(ValueError, "^an assignment has another task$"):
                        golden.validate_savings_view(
                            changed(report, "populations", "tasks", 0, field, value=value))


# Every time in a request that shows when a trial was observed. None may be before the plan.
OBSERVED_TIMES = {
    "ledger_input.expenses.*.observed_at", "ledger_input.measures.*.observed_at",
    "ledger_input.decisions.*.observed_at", "ledger_input.nonstarts.*.observed_at",
    "outcomes.rows.*.follow_up_end.value", "coverage.records.*.record.cutoff",
    "coverage.comparisons.*.comparison.arms.candidate.cutoff",
    "coverage.comparisons.*.comparison.arms.control.cutoff",
    "coverage.comparisons.*.comparison.baseline.work_started_at", "repeats.*.requested_at",
    "delivery_sets.*.expenses.*.observed_at"}
# Every other time, which says nothing about the work of an assignment
OTHER_TIMES = {
    "plan.frozen_at", "plan.authority.expires_at", "ledger_input.cutoff",
    "coverage.comparisons.*.comparison.baseline.sealed_at", "channel.value.record.valid_until",
    "replications.*.registered_at"}


def times_of(value: Any, path: tuple[str, ...] = ()) -> Iterator[str]:
    """Name the place of every time in a record."""
    if isinstance(value, dict):
        for name, item in value.items():
            yield from times_of(item, (*path, name))
    elif isinstance(value, list):
        for item in value:
            yield from times_of(item, (*path, "*"))
    elif isinstance(value, str) and re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T", value):
        yield ".".join(path)


def recovered(request: Json, arm: str, **changes: Any) -> Json:
    """Give one result of an arm another coverage record and its decision."""
    request = copy.deepcopy(request)
    row = row_of(request, arm)
    record = coverage_record(row, **changes)
    for item in request["coverage"]["records"]:
        if item["assignment_id"] == row["assignment_id"]:
            item["record"] = record
    for item in request["ledger_input"]["decisions"]:
        if (item["result_id"], item["kind"]) == (row["result_id"], "procedural"):
            item["evidence_digest"] = record["record_digest"]
    return request


class LatePlanTest(ViewCase):
    """A plan that was frozen after its first observations supports nothing."""

    FLAG = "work_before_plan"

    def flags(self, request: Json) -> list[str]:
        return cast(list[str], view(request)["diagnostics"]["evidence_flags"])

    def moved(self, name: str, observed: str) -> Json:
        """Return a complete series in which one kind of record has this time."""
        request = make_request()
        value, row = request["ledger_input"], row_of(request, CANDIDATE)
        assignment, result = row["assignment_id"], row["result_id"]
        if name == "cost":
            next(item for item in value["expenses"]
                 if item["expense_id"] == f"x-{assignment}")["observed_at"] = observed
        elif name == "cost of a delivery":
            request = delivered(request)
            set_of(request, assignment)["expenses"][0]["observed_at"] = observed
            return confirmed_events(request)
        elif name == "cost of zero":
            value["expenses"].append(expense("x-zero", "0", assignment, observed_at=observed))
        elif name == "cost of two assignments":
            shares = [{"assignment_id": item, "share": "0.5"}
                      for item in (assignment, row_of(request, CONTROL)["assignment_id"])]
            value["expenses"].append(expense("x-two", "0", None, allocations=known(shares),
                                             observed_at=observed))
        elif name == "measure":
            value["measures"] = [
                {"measure_id": f"m-{item['assignment_id']}", "measure": "wait_time", "unit": "ms",
                 "assignment_id": item["assignment_id"], "quantity": known("5"),
                 "source_digest": sha("measure"),
                 "observed_at": observed if item == row else EARLY}
                for item in planned_rows(request)]
        elif name in ("technical", "procedural"):
            next(item for item in value["decisions"] if (item["result_id"], item["kind"])
                 == (result, name))["observed_at"] = observed
        elif name == "replaced rejection":
            for item in value["decisions"]:
                item["sequence"] = 2
            value["decisions"].append({**decision_row(row, "technical", sha("first test")),
                                       "state": "rejected", "observed_at": observed})
        elif name == "coverage record":
            request = recovered(request, SHADOW, cutoff=observed)
        elif name == "start of the work":
            item = request["coverage"]["comparisons"][0]
            baseline = {**item["comparison"]["baseline"], "work_started_at": observed}
            used = coverage._sha256(coverage._normalized(baseline))
            for arm in (CONTROL, CANDIDATE):
                request = recovered(request, arm, review_digest=used)
            records = {row["assignment_id"]: row["record"]
                       for row in request["coverage"]["records"]}
            request["coverage"]["comparisons"][0]["comparison"] = comparison_of(
                records[item["control_id"]], records[item["candidate_id"]], baseline=baseline)
        elif name == "repeat":
            plan = request["plan"]
            request = make_request(plan, repeats=[repeat_request(plan, requested_at=observed)])
        elif name == "refused repeat":
            request["repeats"] = [repeat_request(request["plan"], cause="internal",
                                                 requested_at=observed)]
        return confirmed(request)

    def test_record_of_every_kind_before_the_plan_withholds_support(self) -> None:
        for name in ("cost", "cost of a delivery", "cost of zero", "cost of two assignments",
                     "measure", "technical", "procedural", "replaced rejection", "coverage record",
                     "start of the work",
                     "repeat"):
            for observed in (FROZEN, "2030-01-01T00:00:00.000Z"):
                with self.subTest(name, observed=observed):
                    report = view(self.moved(name, observed))
                    self.assertEqual((report["outcome"], report["diagnostics"]["evidence_flags"]),
                                     ("local_only", []))
            with self.subTest(name, observed=BEFORE):
                report = view(self.moved(name, BEFORE))
                self.assertWithheld(report, "evidence_incomplete")
                self.assertEqual(report["diagnostics"]["evidence_flags"], [self.FLAG])
                self.assertIs(golden.validate_savings_view(report), report)

    def test_refused_repeat_or_nonstart_before_the_plan_has_the_flag_too(self) -> None:
        for observed, flags in ((FROZEN, []), (BEFORE, [self.FLAG])):
            with self.subTest(observed):
                self.assertEqual(self.flags(self.moved("refused repeat", observed)),
                                 ["repeat_refused", *flags])
                request, _ = NonstartTest().request()
                request["ledger_input"]["nonstarts"][0]["observed_at"] = observed
                self.assertEqual(self.flags(request), flags)

    def test_outcome_whose_follow_up_ends_before_the_plan_has_the_flag(self) -> None:
        for end, flags in ((FROZEN, []), (BEFORE, [self.FLAG])):
            with self.subTest(end):
                request = make_request()
                for row in request["outcomes"]["rows"]:
                    row["follow_up_end"] = known(end)
                self.assertEqual(self.flags(request), ["follow_up_incomplete", *flags])
                # One row is enough, although the arms then have no common end.
                for row in request["outcomes"]["rows"][1:]:
                    row["follow_up_end"] = known(FOLLOW_UP)
                self.assertEqual(self.flags(request), ["follow_up_incomplete", *flags])

    def test_every_time_of_a_request_is_classified(self) -> None:
        # A new time fails here until somebody decides whether it shows an observation.
        plan = make_plan()
        request = self.moved("measure", EARLY)
        request = delivered(request, only=[row_of(request, SHADOW)["assignment_id"]])
        request["repeats"] = [repeat_request(plan)]
        request["replications"] = [replication()]
        request["ledger_input"]["nonstarts"] = [{
            "assignment_id": row_of(request, SHADOW)["assignment_id"],
            "evidence_digest": sha("nonstart"), "observed_at": EARLY}]
        view(request)
        # The plan and the report of a replication have their own frozen time and flag.
        places = {place for place in times_of(request)
                  if not re.match(r"replications\.\*\.(plan|report)\.", place)}

        self.assertFalse(OBSERVED_TIMES & OTHER_TIMES)
        self.assertEqual(places, OBSERVED_TIMES | OTHER_TIMES)

    def test_costs_of_the_whole_trial_may_be_older_than_its_plan(self) -> None:
        request = make_request()
        rows = planned_rows(request)
        pilot = next(item for item in request["ledger_input"]["expenses"]
                     if item["purpose"] == "one_time")
        pilot["observed_at"] = BEFORE
        self.assertEqual(view(confirmed(request))["outcome"], "local_only")
        # A recurring cost of the trial names every assignment. Its amount changes no price here.
        share = known([{"assignment_id": row["assignment_id"], "share": f"1/{len(rows)}"}
                       for row in rows])
        whole = expense("x-meter", "0", None, allocations=share, observed_at=BEFORE)
        request["ledger_input"]["expenses"].append(whole)
        self.assertEqual(view(confirmed(request))["outcome"], "local_only")

        fewer = [{"assignment_id": row["assignment_id"], "share": f"1/{len(rows) - 1}"}
                 for row in rows[1:]]
        whole["allocations"] = known(fewer)
        self.assertWithheld(view(confirmed(request)), "evidence_incomplete")

    def test_old_expense_with_an_open_purpose_is_no_cost_of_the_whole_trial(self) -> None:
        request = make_request()
        opened = expense("x-open", "0", row_of(request, SHADOW)["assignment_id"],
                         purpose="unresolved")
        request["ledger_input"]["expenses"].append(opened)
        for observed, flags in ((FROZEN, []), (BEFORE, [self.FLAG])):
            with self.subTest(observed):
                opened["observed_at"] = observed
                self.assertEqual(self.flags(request), ["ledger_incomplete", *flags])

    def test_whole_trial_needs_no_share_of_a_later_repeat(self) -> None:
        plan = make_plan()
        request = make_request(plan, repeats=[repeat_request(plan)])
        rows = protocol.build_register(plan)["rows"]
        request["ledger_input"]["expenses"].append(expense(
            "x-meter", "0", None, observed_at=BEFORE, allocations=known(
                [{"assignment_id": row["assignment_id"], "share": f"1/{len(rows)}"}
                 for row in rows])))
        self.assertEqual(self.flags(request), [])

    def test_record_without_a_time_is_never_read_as_early_or_as_late_enough(self) -> None:
        request = make_request()
        row = row_of(request, SHADOW)
        self.assertEqual(self.flags(request), [])
        request = drop_result(request, row)
        request["ledger_input"]["expenses"] = [
            item for item in request["ledger_input"]["expenses"]
            if item["expense_id"] != f"x-{row['assignment_id']}"]
        request["outcomes"]["deliveries"].append(
            {"assignment_id": row["assignment_id"], "delivered_revision": known("commit-1")})
        self.assertEqual(self.flags(request), ["follow_up_incomplete", "ledger_incomplete"])

    def test_later_plan_with_a_raised_limit_supports_nothing(self) -> None:
        def report(limit: int, **changes: Any) -> Json:
            plan = make_plan(**changes)
            plan["limits"]["max_mean_delay_ms"] = known(limit)
            request = make_request(plan)
            for row in request["outcomes"]["rows"]:
                if row["arm_id"] == CANDIDATE:
                    row["elapsed_ms"] = known(9000)
            return view(confirmed(request))

        self.assertWithheld(report(50), "delay_limit_exceeded")
        self.assertWithheld(report(10_000, revision=2, frozen_at="2030-01-08T00:00:00Z"),
                            "evidence_incomplete")

    def test_later_plan_with_a_softer_safeguard_supports_nothing(self) -> None:
        def report(hard: bool, **changes: Any) -> Json:
            request = claiming("absolute", hard=hard, plan=make_plan(**changes))
            return view(confirmed_events(with_harm(request, {CONTROL: [1], SHADOW: [1],
                                                             CANDIDATE: [1]})))

        self.assertEqual(report(True)["outcome"], "failure")
        self.assertWithheld(report(False, revision=2, frozen_at="2030-01-08T00:00:00Z"),
                            "evidence_incomplete")

    def test_failure_stays_beside_the_flag(self) -> None:
        request = with_harm(self.moved("cost", BEFORE), {CANDIDATE: [1]}, "safeguard-1")
        report = view(confirmed_events(request))
        self.assertEqual((report["outcome"], report["diagnostics"]["evidence_flags"]),
                         ("failure", [self.FLAG]))

    def test_later_revision_with_only_late_evidence_keeps_its_outcome(self) -> None:
        first = winning()[1]
        request = make_request(make_plan(revision=2))
        request["ledger_input"]["expenses"].append(expense(
            "x-invoice", "0", row_of(request, CONTROL)["assignment_id"],
            observed_at="2030-01-06T00:00:00Z"))
        second = view(confirmed(request))

        self.assertNotEqual(second["plan_digest"], first["plan_digest"])
        for name in ("frozen_at", "frozen_digest", "outcome", "reasons", "export_allowed"):
            self.assertEqual(second[name], first[name])
        self.assertEqual(second["outcome"], "local_only")

    def test_digest_of_the_input_shows_a_record_that_moves_before_the_plan(self) -> None:
        digests = [input_digest(self.moved("cost", observed))
                   for observed in (EARLY, FROZEN, "2030-01-01T00:00:00.0Z", BEFORE)]
        self.assertEqual(len(set(digests[:3])), 1)
        self.assertNotEqual(digests[3], digests[0])


class ShownPlanTest(ViewCase):
    """The check of a finished report compares the frozen time with all that it shows."""

    MISSING = "work before the plan without its flag"

    def judged(self, report: Json, **changes: Any) -> Json:
        """Change the report and give it the verdict and the flags that fit together."""
        report = copy.deepcopy({**report, **changes})
        flags = report["diagnostics"]["evidence_flags"]
        report["facts"]["evidence"]["complete"] = not flags
        return {**report, **decision.decide(report["facts"])}

    def flagged(self, report: Json, *flags: str) -> Json:
        return self.judged(changed(report, "diagnostics", "evidence_flags", value=sorted(flags)))

    def assertContradicts(self, report: Json, message: str) -> None:
        with self.assertRaisesRegex(ValueError, f"^{message}$"):
            golden.validate_savings_view(report)

    def test_follow_up_needs_its_length_after_the_frozen_time(self) -> None:
        plans_ = [make_plan(), changed(make_plan(), "safeguards", 1, "follow_up_ms", value=2000)]
        for plan, last, late in zip(plans_, ("2030-01-08T23:59:59Z", "2030-01-08T23:59:58.000Z"),
                                    ("2030-01-08T23:59:59.001Z", "2030-01-08T23:59:58.001Z")):
            report = view(confirmed(make_request(plan)))
            self.assertEqual(report["outcome"], "local_only")
            fitting = self.judged(report, frozen_at=last)
            self.assertIs(golden.validate_savings_view(fitting), fitting)
            self.assertContradicts(self.judged(report, frozen_at=late),
                                   "a follow-up without its length")
            flagged = self.flagged({**report, "frozen_at": late}, "follow_up_incomplete")
            self.assertIs(golden.validate_savings_view(flagged), flagged)

    def test_follow_up_that_ends_before_the_plan_needs_the_flag(self) -> None:
        report = winning()[1]
        for moment, is_late in ((FOLLOW_UP, False), ("2030-01-09T00:00:00.000Z", False),
                                ("2030-01-09T00:00:00.001Z", True)):
            with self.subTest(moment):
                value = self.flagged({**report, "frozen_at": moment}, "follow_up_incomplete")
                if is_late:
                    self.assertContradicts(value, self.MISSING)
                    value = self.flagged(value, "follow_up_incomplete", "work_before_plan")
                self.assertIs(golden.validate_savings_view(value), value)

    def test_plan_after_the_cutoff_with_a_decision_or_nonstart_needs_the_flag(self) -> None:
        request = make_request()
        for row in request["outcomes"]["rows"]:
            row["follow_up_end"] = unknown("lost")
        decided = view(request)
        silent = make_request(stopped=lambda row: True)
        silent["outcomes"]["rows"] = copy.deepcopy(request["outcomes"]["rows"])
        for row in silent["outcomes"]["rows"]:
            row.update(first_accepted=known(False), accepted=known(False))
        rejected, idle = copy.deepcopy(silent), copy.deepcopy(silent)
        # The first block carries the investment, so its assignment cannot be idle.
        row = row_of(request, CANDIDATE, 2)
        rejected["ledger_input"]["decisions"] = [
            {**decision_row(row, "technical", sha("test")), "state": "rejected"}]
        idle["ledger_input"]["expenses"] = [
            item for item in idle["ledger_input"]["expenses"]
            if item["expense_id"] != f"x-{row['assignment_id']}"]
        idle["ledger_input"]["nonstarts"] = [{
            "assignment_id": row["assignment_id"], "evidence_digest": sha("nonstart"),
            "observed_at": EARLY}]
        for item in idle["outcomes"]["rows"]:
            if item["assignment_id"] == row["assignment_id"]:
                item.update({name: known(0) for name in ("elapsed_ms", "required_approvals",
                                                         "detected_defects")}, started=known(False))
        for name, report, is_seen in (
                ("accepted", decided, True), ("rejected", view(rejected), True),
                ("nonstart", view(idle), True), ("no record in time", view(silent), False)):
            with self.subTest(name):
                self.assertNotIn("work_before_plan", report["diagnostics"]["evidence_flags"])
                self.assertIs(golden.validate_savings_view(report), report)
                equal = {**report, "frozen_at": "2030-01-10T00:00:00.000Z"}
                self.assertIs(golden.validate_savings_view(equal), equal)
                late = {**report, "frozen_at": AFTER}
                if is_seen:
                    self.assertContradicts(late, self.MISSING)
                    late = self.flagged(late, "work_before_plan",
                                        *report["diagnostics"]["evidence_flags"])
                self.assertIs(golden.validate_savings_view(late), late)

    def test_flag_makes_the_evidence_incomplete(self) -> None:
        report = changed(winning()[1], "diagnostics", "evidence_flags", value=["work_before_plan"])
        self.assertContradicts(report, "the evidence contradicts its flags")

    def test_malformed_time_or_digest_is_refused(self) -> None:
        report = winning()[1]
        for name, value in (("frozen_at", "2030-01-01"), ("frozen_at", None), ("frozen_at", 1),
                            ("frozen_at", "2030-01-01T00:00:00X"), ("frozen_digest", "x"),
                            ("frozen_digest", None),
                            ("frozen_digest", report["frozen_digest"].upper())):
            with self.subTest(name, value=value), self.assertRaises(ValueError):
                golden.validate_savings_view({**report, name: value})
        for name in ("frozen_at", "frozen_digest"):
            with self.subTest(name), self.assertRaises(ValueError):
                golden.validate_savings_view(plans.without(report, (name,)))

    def test_replication_must_report_the_frozen_content_of_its_plan(self) -> None:
        item = replication()
        for name, value in (("frozen_at", "2030-01-01T00:00:01Z"), ("frozen_digest", sha("x"))):
            with self.subTest(name):
                report = {**item["report"]["value"], name: value}
                golden.validate_savings_view(report)
                request = {**winning()[0], "replications": [{**item, "report": known(report)}]}
                self.assertRefused(request, "a replication contradicts its plan")


# Every kind of record in a request, by its place. The first group can name an assignment.
NAMING_KINDS = {
    "ledger_input.assignments", "ledger_input.expenses", "ledger_input.measures",
    "ledger_input.decisions", "ledger_input.nonstarts", "outcomes.rows", "outcomes.deliveries",
    "outcomes.events", "outcomes.critical_failures", "exposure", "coverage.records",
    "coverage.comparisons", "delivery_sets"}
OTHER_KINDS = {
    "schema_version", "kind", "plan", "register_digest", "calibration", "history", "replications",
    "channel", "audit", "realized", "recomputation", "repeats",
    *(f"ledger_input.{name}" for name in ("schema_version", "kind", "series_id", "cutoff", "basis",
                                          "unit"))}


def kinds_of(request: Json) -> Json:
    """Return every kind of record of a request with its value."""
    parts = ("ledger_input", "outcomes", "coverage")
    return {**{name: value for name, value in request.items() if name not in parts},
            **{f"{part}.{name}": value for part in parts for name, value in request[part].items()}}


def texts_of(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set().union(*map(texts_of, value.values()))
    if isinstance(value, list):
        return set().union(*map(texts_of, value))
    return {value} if isinstance(value, str) else set()


class NonstartTest(ViewCase):
    """A verified nonstart costs nothing, so no other record may show its work."""

    def request(self) -> tuple[Json, str]:
        """Build a supported series in which one assignment of the candidate never started."""
        prices = {CONTROL: "10", SHADOW: "10", CANDIDATE: "6"}
        request = make_request(make_plan(blocks=12), lambda row: prices[row["arm_id"]])
        idle, other = (row_of(request, arm, 4) for arm in (CANDIDATE, CONTROL))
        request, name = drop_result(request, idle, other), idle["assignment_id"]
        value = request["ledger_input"]
        value["expenses"] = [item for item in value["expenses"]
                             if item["expense_id"] != f"x-{name}"]
        value["nonstarts"] = [{"assignment_id": name, "evidence_digest": sha("nonstart"),
                               "observed_at": EARLY}]
        self.outcome(request, name).update(
            {field: known(0) for field in ("elapsed_ms", "required_approvals",
                                           "detected_defects")}, started=known(False))
        return request, name

    def outcome(self, request: Json, name: str) -> Json:
        return next(item for item in request["outcomes"]["rows"] if item["assignment_id"] == name)

    def flags(self, request: Json) -> list[str]:
        report = view(request)
        self.assertEqual("evidence_incomplete" in report["reasons"],
                         report["diagnostics"]["evidence_flags"] != [])
        return report["diagnostics"]["evidence_flags"]

    def test_consistent_nonstart_has_a_verified_zero_and_complete_evidence(self) -> None:
        request, name = self.request()

        report = view(request)

        self.assertEqual(report["diagnostics"]["evidence_flags"], [])
        self.assertEqual([row["cost_state"] for row in report["ledger"]["rows"]
                          if row["assignment_id"] == name], ["verified_zero"])

    def test_any_sign_of_work_contradicts_a_nonstart(self) -> None:
        for name, change in {
                "started": {"started": known(True)},
                "time": {"started": unknown("lost"), "elapsed_ms": known(5)},
                "rework": {"started": unknown("lost"), "rework": known(1)},
                "regression": {"started": unknown("lost"), "confirmed_regressions": known(1)},
                "detected defect": {"started": unknown("lost"), "detected_defects": known(1)},
                "approval": {"required_approvals": known(1)},
                "help": {"unscheduled_help": known(1)}}.items():
            with self.subTest(name):
                request, idle = self.request()
                self.outcome(request, idle).update(change)

                self.assertEqual(self.flags(request), ["outcome_differs"])

    def test_delivery_harm_or_failure_contradicts_a_nonstart(self) -> None:
        request, idle = self.request()
        delivered, harmed, failed = (copy.deepcopy(request) for _ in range(3))
        delivered["outcomes"]["deliveries"].append(
            {"assignment_id": idle, "delivered_revision": known(covers.DELIVERED)})
        for item in harmed["outcomes"]["events"]:
            if (item["safeguard_id"], item["assignment_id"]) == ("safeguard-2", idle):
                item["events"] = known(1)
        failed["outcomes"]["critical_failures"] = [{"event_id": "event-1", "assignment_id": idle}]
        for value in (delivered, harmed, failed):
            self.assertEqual(self.flags(value), ["outcome_differs"])

    def test_every_kind_of_record_is_classified(self) -> None:
        # A new kind of record fails here until somebody decides whether it shows work.
        module = importlib.import_module("economics_view")
        self.assertEqual(set(module._WORK_SIGNS) | set(module._NO_WORK), NAMING_KINDS)
        self.assertFalse(set(module._WORK_SIGNS) & set(module._NO_WORK))
        self.assertTrue(all(module._NO_WORK.values()))
        plan = make_plan()
        request = make_request(plan, repeats=[repeat_request(plan)])
        name = row_of(request, SHADOW)["assignment_id"]
        request["ledger_input"]["nonstarts"] = [
            {"assignment_id": name, "evidence_digest": sha("nonstart"), "observed_at": EARLY}]
        request["ledger_input"]["measures"] = [self.measure(name, known("5"))]
        request["outcomes"]["critical_failures"] = [{"event_id": "event-1", "assignment_id": name}]
        request["replications"] = [replication()]
        request = delivered(request, only=[name])
        view(request)
        rows = planned_rows(request)
        used = {row[field] for row in rows for field in ("assignment_id", "result_id")}

        kinds = kinds_of(request)

        self.assertEqual(set(kinds), NAMING_KINDS | OTHER_KINDS)
        self.assertEqual([kind for kind, value in kinds.items() if value in ([], {}, None)], [])
        self.assertEqual({kind for kind, value in kinds.items() if texts_of(value) & used},
                         NAMING_KINDS)

    def measure(self, name: str, quantity: Json) -> Json:
        return {"measure_id": f"m-{name}", "assignment_id": name, "measure": "tokens",
                "unit": "token", "quantity": quantity, "source_digest": sha("measure"),
                "observed_at": EARLY}

    def with_records(self, *records: tuple[str, Json]) -> Json:
        """Add records to the nonstart, each to the list of its kind."""
        request, _ = self.request()
        for kind, record in records:
            part, _, name = kind.partition(".")
            request[part][name].append(record)
        return request

    def test_record_of_every_kind_that_shows_work_contradicts_a_nonstart(self) -> None:
        request, idle = self.request()
        row = row_of(request, CANDIDATE, 4)
        shown = {
            "ledger_input.expenses": [expense(f"x-{idle}", "6", idle)],
            "ledger_input.measures": [self.measure(idle, known("5"))],
            "ledger_input.decisions": [
                {**decision_row(row, "technical", sha("test")), "state": state}
                for state in ("accepted", "reopened")],
            "outcomes.deliveries": [{"assignment_id": idle, "delivered_revision": value}
                                    for value in (known(covers.DELIVERED), unknown("lost"))],
            "outcomes.critical_failures": [{"event_id": "event-1", "assignment_id": idle}],
            "coverage.records": [
                {"assignment_id": idle, "record": coverage_record(row, variant)}
                for variant in ("complete", "waived", "gaps", "no revision", "before")]}
        # The two other kinds have a row for every assignment. Other tests change these rows.
        signs = importlib.import_module("economics_view")._WORK_SIGNS
        self.assertEqual({*shown, "outcomes.rows", "outcomes.events"}, set(signs))
        for kind, records in shown.items():
            for number, record in enumerate(records):
                with self.subTest(kind, number=number):
                    report = view(self.with_records((kind, record)))

                    self.assertIn("outcome_differs", report["diagnostics"]["evidence_flags"])
                    self.assertNotIn(report["outcome"], SUPPORTED)

    def test_record_that_shows_no_work_leaves_a_nonstart(self) -> None:
        request, idle = self.request()
        row = row_of(request, CANDIDATE, 4)
        before = coverage_record(row, "before", delivered_revision=unknown("not_delivered"))
        self.assertEqual(before["check"], "before")
        for name, record in {
                "rejected": ("ledger_input.decisions", {
                    **decision_row(row, "technical", sha("test")), "state": "rejected"}),
                "check before the work": ("coverage.records",
                                          {"assignment_id": idle, "record": before})}.items():
            with self.subTest(name):
                self.assertEqual(self.flags(self.with_records(record)), [])
        self.outcome(request, idle)["seeded_defects"] = known(3)
        self.assertEqual(self.flags(request), [])

    def test_coverage_record_of_a_nonstart_never_leaves_support(self) -> None:
        prices = {CONTROL: "10", SHADOW: "10", CANDIDATE: "6"}
        request = make_request(make_plan(blocks=12), lambda row: prices[row["arm_id"]])
        idle, other = (row_of(request, arm, 4) for arm in (CANDIDATE, CONTROL))
        request, name = drop_result(request, idle, other), idle["assignment_id"]
        value = request["ledger_input"]
        value["expenses"] = [item for item in value["expenses"]
                             if item["expense_id"] != f"x-{name}"]
        value["nonstarts"] = [{"assignment_id": name, "evidence_digest": sha("nonstart"),
                               "observed_at": EARLY}]
        self.outcome(request, name).update(
            {field: known(0) for field in ("elapsed_ms", "required_approvals", "detected_defects",
                                           "seeded_defects")}, started=known(False))
        # The recorded sums know no nonstart, so the first report gives the confirmed values.
        first = view(request)
        interval, threshold = first["estimate"]["interval"], first["planning"]["threshold"]
        record = {"schema_version": 1, "kind": "economics_recomputation", "analyst": "analyst-1",
                  "prices": first["estimate"]["prices"], "savings": first["estimate"]["savings"],
                  **{field: known(interval["value"][field]) for field in ("lower", "upper")},
                  **{field: threshold[field] for field in ("noise", "h", "net")}}

        def outcome(request: Json) -> str:
            return cast(str, view({**request, "recomputation": known(
                {**record, "input_digest": input_digest(request)})})["outcome"])

        self.assertEqual(outcome(request), "local_only")
        request["coverage"]["records"].append(
            {"assignment_id": name, "record": coverage_record(idle)})
        self.assertEqual(outcome(request), "inconclusive")

    def test_costs_without_a_start_are_a_contradiction(self) -> None:
        request, idle = self.request()
        request["ledger_input"]["nonstarts"] = []
        request["ledger_input"]["expenses"].append(expense(f"x-{idle}", "6", idle))
        self.assertEqual(self.flags(request), ["outcome_differs"])

        # An expense of zero is no sign of work, but a measure or a decision is one.
        value = request["ledger_input"]
        value["expenses"][-1]["costs"][0]["value"] = "0"
        self.assertEqual(self.flags(request), [])
        measured, reopened = copy.deepcopy(request), copy.deepcopy(request)
        measured["ledger_input"]["measures"] = [
            {"measure_id": f"m-{row['assignment_id']}", "assignment_id": row["assignment_id"],
             "measure": "tokens", "unit": "token", "quantity": known("5"),
             "source_digest": sha("measure"), "observed_at": EARLY} for row in value["assignments"]]
        result = next(row["result_id"] for row in value["assignments"]
                      if row["assignment_id"] == idle)
        reopened["ledger_input"]["decisions"].append(
            {**decision_row({"result_id": result}, "technical", sha("test")), "state": "reopened"})
        for changed_request in (measured, reopened):
            self.assertEqual(self.flags(changed_request), ["outcome_differs"])


class StatementTest(ViewCase):
    """The records of a request without an own signature are verified by group."""

    def contents(self, request: Json) -> Json:
        """Return the content of every group with its rows in canonical order."""
        outcomes, audit = request["outcomes"], request["audit"]
        rows = {"outcomes": outcomes["rows"], "deliveries": outcomes["deliveries"],
                "events": outcomes["events"], "critical_failures": outcomes["critical_failures"],
                "exposure": request["exposure"], "controls": request["plan"]["controls"],
                "comparisons": request["coverage"]["comparisons"],
                "delivery_sets": [
                    {"assignment_ids": sorted(row["assignment_ids"]), "set": row["set"],
                     "expenses": sorted_rows(row["expenses"])}
                    for row in request["delivery_sets"]]}
        return {**{group: sorted_rows(items) for group, items in rows.items()},
                "audit": {**audit, "levels": sorted_rows(audit["levels"])}}

    def statement(self, request: Json, group: str) -> Json:
        return {"schema_version": 1, "kind": "economics_statement",
                "plan_digest": protocol.plan_digest(request["plan"]), "group": group,
                "content": self.contents(request)[group]}

    def test_every_group_and_the_authority_are_asked_once(self) -> None:
        request, _ = winning()
        asked: list[Json] = []

        view(request, lambda record: asked.append(record) or True)

        self.assertEqual(request["outcomes"]["critical_failures"], [])
        for group in self.contents(request):
            with self.subTest(group):
                self.assertEqual(asked.count(self.statement(request, group)), 1)
        self.assertEqual(len([item for item in asked
                              if item.get("kind") == "economics_statement"]), 9)
        self.assertEqual(asked.count(request["plan"]["authority"]), 1)

    def test_authority_is_asked_once_also_beside_repeats(self) -> None:
        plan = make_plan()
        request = make_request(plan, repeats=[repeat_request(plan)])
        request["repeats"].append(repeat_request(plan, "block-2", cause="internal"))
        asked: list[Json] = []

        view(request, lambda record: asked.append(record) or True)

        self.assertEqual(asked.count(plan["authority"]), 1)
        self.assertEqual([asked.count(item) for item in request["repeats"]], [1, 1])

    def test_order_of_the_records_changes_no_statement(self) -> None:
        def statements(request: Json) -> list[Json]:
            asked: list[Json] = []
            view(request, lambda record: asked.append(record) or True)
            return [item for item in asked if item.get("kind") == "economics_statement"]

        request, _ = winning()
        turned = copy.deepcopy(request)
        for rows in (*turned["outcomes"].values(), turned["exposure"], turned["plan"]["controls"],
                     turned["coverage"]["comparisons"], turned["audit"]["levels"]):
            rows.reverse()
        self.assertEqual(input_digest(turned), input_digest(request))

        self.assertEqual(statements(turned), statements(request))

    def test_refused_group_withholds_support_and_keeps_its_values(self) -> None:
        request, expected = winning()
        records = {group: self.statement(request, group) for group in self.contents(request)}
        for group, record in {**records, "authority": request["plan"]["authority"]}.items():
            with self.subTest(group):
                report = view(request, refusing(record))

                self.assertWithheld(report, "evidence_incomplete")
                self.assertEqual(report["diagnostics"]["evidence_flags"], [f"{group}_unverified"])
                for part in ("estimate", "safeguards", "planning", "feedback", "ledger"):
                    self.assertEqual(report[part], expected[part])

    def test_only_the_answer_true_verifies_a_group(self) -> None:
        request, _ = winning()
        for answer in (False, None, 1, "yes"):
            with self.subTest(answer=answer):
                report = view(request, lambda record, answer=answer: (
                    answer if record.get("kind") == "economics_statement" else True))

                self.assertEqual(len(report["diagnostics"]["evidence_flags"]), 9)
                self.assertWithheld(report, "evidence_incomplete")

    def test_refusal_never_takes_an_adverse_fact_away(self) -> None:
        for group, reason in (("events", "hard_safeguard_loss"),
                              ("critical_failures", "critical_failure")):
            with self.subTest(group):
                request, _ = winning()
                name = row_of(request, CANDIDATE)["assignment_id"]
                if group == "events":
                    for item in request["outcomes"]["events"]:
                        if (item["safeguard_id"], item["assignment_id"]) == ("safeguard-1", name):
                            item["events"] = known(1)
                else:
                    request["outcomes"]["critical_failures"] = [
                        {"event_id": "event-1", "assignment_id": name}]

                report = view(request, refusing(self.statement(request, group)))

                self.assertEqual(report["outcome"], "failure")
                self.assertEqual(report["failed_arms"], [
                    {"arm_id": CANDIDATE, "role": "candidate", "reasons": [reason]}])

    def test_refused_controls_or_exposure_never_hide_a_failed_check(self) -> None:
        plan = make_plan()
        plan["controls"][0]["fault_detected"] = known(False)
        request = confirmed(make_request(plan))

        report = view(request, refusing(self.statement(request, "controls")))

        self.assertWithheld(report, "controls_failed", "evidence_incomplete")


def confirmed_events(request: Json) -> Json:
    """Confirm a request whose harm counts are not complete. They are no recomputed value."""
    record = {**request["recomputation"]["value"], "input_digest": input_digest(request)}
    return {**request, "recomputation": known(record)}


def two_strata() -> Json:
    """Return a series whose last block has only a simple task, so it has a stratum of its own."""
    plan, table = mixed_plan()
    plans.set_blocks(plan, [
        *(plans.task_block(number, "simple", "complex") for number in range(1, 6)),
        plans.task_block(6, "simple")])
    return make_request(plan, lambda row: 9, calibration=table)


class DeliverySetTest(ViewCase):
    """A gap of a delivery report stays with every assignment that the delivery names."""

    EDITS: dict[str, tuple[Edit, list[tuple[str, str]]]] = {
        "coverage": (without_follow_up, [("coverage", "follow_up"), ("gap", "coverage_unknown")]),
        "gap": (without_lint, [("gap", "lint_unknown")]),
        "conflict": (with_disputed_response, [
            ("conflict", "response_identity"), ("coverage", "attribution"), ("coverage", "usage"),
            ("gap", "coverage_incomplete"), ("gap", "expense_conflict")]),
        "unpriced attempt": (with_unpriced_attempt, [
            ("coverage", "attribution"), ("gap", "coverage_incomplete"),
            ("gap", "coverage_unknown"), ("gap", "price_missing"),
            ("unpriced_attempt", "attempt-2")])}

    def flags(self, report: Json) -> list[str]:
        return cast(list[str], report["diagnostics"]["evidence_flags"])

    def test_complete_deliveries_give_the_same_values_as_plain_expenses(self) -> None:
        request, expected = winning()

        report = view(delivered(request))

        for name in REPORT_FIELDS:
            if name not in ("ledger", "deliveries", "input_digest"):
                self.assertEqual(without_evidence(report)[name], without_evidence(expected)[name],
                                 name)
        for name in ("rows", "arms"):
            for found, plain in zip(report["ledger"][name], expected["ledger"][name]):
                self.assertEqual({**found, "expense_ids": []}, {**plain, "expense_ids": []})
        self.assertEqual(report["ledger"]["investment"], expected["ledger"]["investment"])
        self.assertIs(report["ledger"]["complete"], True)
        self.assertEqual(report["outcome"], "local_only")

    def test_complete_deliveries_are_listed_by_their_digest(self) -> None:
        request = delivered(winning()[0])

        found = view(request)["deliveries"]

        self.assertEqual(found["sets"], sorted((
            {"input_digest": row["set"]["input_digest"], "task_id": row["set"]["task_id"],
             "assignment_ids": row["assignment_ids"],
             "expense_ids": [item["expense_id"] for item in row["set"]["expenses"]],
             "complete": True, "flags": []} for row in request["delivery_sets"]),
            key=lambda row: row["input_digest"]))
        self.assertEqual(found["missing"], no_missing())
        self.assertEqual(found["strata"], [
            {"arm_id": arm, "stratum_id": "simple", "assigned": 6, "delivered": 6,
             "incomplete": 0, "flags": []} for arm in ARMS])

    def test_series_without_any_set_stays_possible_and_shows_it(self) -> None:
        report = winning()[1]

        self.assertEqual(report["outcome"], "local_only")
        self.assertEqual(report["deliveries"], {"sets": [], "missing": no_missing(), "strata": [
            {"arm_id": arm, "stratum_id": "simple", "assigned": 6, "delivered": 0,
             "incomplete": 0, "flags": []} for arm in ARMS]})

    def test_each_kind_of_flag_withholds_support_in_its_arm_only(self) -> None:
        request, expected = winning()
        for arm in (CONTROL, SHADOW, CANDIDATE):
            name = row_of(request, arm)["assignment_id"]
            for kind, (edit, flags) in self.EDITS.items():
                with self.subTest(kind, arm=arm):
                    report = view(delivered(request, {name: edit}))

                    self.assertWithheld(report, "evidence_incomplete")
                    self.assertEqual(self.flags(report), ["delivery_incomplete"])
                    self.assertEqual(report["estimate"], expected["estimate"])
                    shown = [{"kind": first, "name": second} for first, second in flags]
                    self.assertEqual([row["flags"] for row in report["deliveries"]["sets"]
                                      if not row["complete"]], [shown])
                    self.assertEqual(report["deliveries"]["strata"], [
                        {"arm_id": other, "stratum_id": "simple", "assigned": 6, "delivered": 6,
                         "incomplete": int(other == arm), "flags": [
                             {**flag, "assignments": 1} for flag in shown if other == arm]}
                        for other in ARMS])

    def test_flags_are_counted_in_every_stratum(self) -> None:
        request = two_strata()
        cells = {(row["arm_id"], row["block_id"], row["cell_id"]): row["assignment_id"]
                 for row in planned_rows(request)}
        names = [cells[CANDIDATE, "block-1", "simple"], cells[CANDIDATE, "block-1", "complex"],
                 cells[CONTROL, "block-6", "simple"]]

        report = view(delivered(request, dict.fromkeys(names, without_lint)))

        flag = {"kind": "gap", "name": "lint_unknown"}
        counts = {(CANDIDATE, "complex+simple"): 2, (CONTROL, "simple"): 1}
        self.assertEqual(report["deliveries"]["strata"], [
            {"arm_id": arm, "stratum_id": stratum, "assigned": size, "delivered": size,
             "incomplete": counts.get((arm, stratum), 0),
             "flags": [{**flag, "assignments": counts[arm, stratum]}]
             if (arm, stratum) in counts else []}
            for arm in ARMS for stratum, size in (("complex+simple", 10), ("simple", 1))])
        self.assertEqual(self.flags(report), ["delivery_incomplete"])

    def test_two_conflicts_of_one_kind_are_one_flag(self) -> None:
        def twice(envelope: Json) -> None:
            with_disputed_response(envelope)
            envelope["responses"] += [{**item, "response_id": "resp-other"}
                                      for item in envelope["responses"][-2:]]

        request, _ = winning()
        name = row_of(request, SHADOW)["assignment_id"]
        given = delivered(request, {name: twice})
        kinds = [flag["kind"] for flag in set_of(given, name)["set"]["flags"]]
        self.assertEqual(kinds.count("conflict"), 2)

        found = view(given)["deliveries"]

        flags = next(row["flags"] for row in found["sets"] if not row["complete"])
        self.assertEqual([flag["kind"] for flag in flags].count("conflict"), 1)
        self.assertEqual({flag["assignments"] for row in found["strata"]
                          for flag in row["flags"]}, {1})

    def test_confirmed_failure_stays_beside_an_incomplete_delivery(self) -> None:
        request, _ = winning()
        name = row_of(request, CANDIDATE)["assignment_id"]
        given = with_harm(delivered(request, {name: without_lint}), {CANDIDATE: [1]},
                          "safeguard-1")

        report = view(confirmed_events(given))

        self.assertEqual((report["outcome"], report["failed_arms"]), ("failure", [
            {"arm_id": CANDIDATE, "role": "candidate", "reasons": ["hard_safeguard_loss"]}]))
        self.assertEqual(self.flags(report), ["delivery_incomplete"])

    def test_delivery_of_an_unregistered_assignment_is_extra_evidence(self) -> None:
        request, _ = winning()
        row = {**row_of(request, SHADOW), "assignment_id": "a-stranger"}
        for edit, flags in ((lambda envelope: None, []), (without_lint, ["delivery_incomplete"])):
            with self.subTest(flags):
                given = delivered(request)
                found = set_row(delivery_set(row, "0", edit), ["a-stranger"])
                found["expenses"][0]["allocations"] = unknown("not_recorded")
                given["delivery_sets"].append(found)

                report = view(given)

                self.assertEqual(report["facts"]["evidence"]["extra_ids"], ["a-stranger"])
                self.assertIn({"kind": "assignment", "id": "a-stranger",
                               "reasons": ["not_registered"]}, report["exclusions"])
                self.assertEqual(self.flags(report), [*flags, "ledger_incomplete"])
                self.assertIn("evidence_incomplete", report["reasons"])
                self.assertIn([], [item["assignment_ids"] for item in
                                   report["deliveries"]["sets"]])

    def repeated(self, edit: Edit = lambda envelope: None) -> tuple[Json, list[str]]:
        """Give one delivery for an assignment and its repeat, with half of the cost for each."""
        plan = make_plan()
        request = make_request(plan, repeats=[repeat_request(plan)])
        rows = [row_of(request, CANDIDATE, 1, repeated) for repeated in (False, True)]
        names = [row["assignment_id"] for row in rows]
        given = delivered(request)
        given["delivery_sets"] = [row for row in given["delivery_sets"]
                                  if not set(names) & set(row["assignment_ids"])]
        given["delivery_sets"].append(set_row(delivery_set(rows[0], "12", edit), names))
        return confirmed_events(given), names

    def test_one_delivery_of_a_repeated_block_names_both_assignments(self) -> None:
        given, names = self.repeated()
        report = view(given)
        self.assertEqual((report["outcome"], self.flags(report)), ("local_only", []))
        self.assertIn(sorted(names), [row["assignment_ids"]
                                      for row in report["deliveries"]["sets"]])

        report = view(self.repeated(without_lint)[0])
        self.assertWithheld(report, "evidence_incomplete")
        self.assertEqual([(row["delivered"], row["incomplete"], [
            flag["assignments"] for flag in row["flags"]])
            for row in report["deliveries"]["strata"]], [(7, 0, []), (7, 0, []), (7, 2, [2])])

    def test_every_assignment_with_work_needs_a_set_beside_the_first_one(self) -> None:
        request, _ = winning()
        names = sorted(row["assignment_id"] for row in planned_rows(request))
        for given in (names[:1], names[1:]):
            with self.subTest(len(given)):
                report = view(delivered(request, only=given))

                self.assertWithheld(report, "evidence_incomplete")
                self.assertEqual(self.flags(report), ["delivery_missing"])
                self.assertEqual(report["deliveries"]["missing"], {
                    "expense_ids": [], "assignment_ids": sorted({*names} - {*given})})

    def test_verified_nonstart_needs_no_set_and_a_refused_one_does(self) -> None:
        request, idle = NonstartTest().request()
        working = [row["assignment_id"] for row in planned_rows(request)
                   if row["assignment_id"] != idle]
        plain = view(request)
        given = {**delivered({**request, "ledger_input": {**request["ledger_input"], "expenses": [
            *request["ledger_input"]["expenses"], expense(f"x-{idle}", "0", idle)]}},
            only=working), "recomputation": request["recomputation"]}
        given["ledger_input"]["expenses"] = [
            item for item in given["ledger_input"]["expenses"]
            if item["expense_id"] != f"x-{idle}"]

        report = view(given)

        self.assertEqual(self.flags(report), [])
        self.assertEqual(report["deliveries"]["missing"], no_missing())
        self.assertEqual(report["reasons"], plain["reasons"])
        refused = view(given, refusing(given["ledger_input"]["nonstarts"][0]))
        self.assertIn("delivery_missing", self.flags(refused))
        self.assertEqual(refused["deliveries"]["missing"]["assignment_ids"], [idle])

    def test_expense_of_a_delivery_without_its_set_withholds_support(self) -> None:
        request, _ = winning()
        row = row_of(request, CANDIDATE)
        found = delivery_set(row, "6", without_lint)
        name = found["expenses"][0]["expense_id"]
        item = next(item for item in request["ledger_input"]["expenses"]
                    if item["expense_id"] == f"x-{row['assignment_id']}")
        for change, place in (({}, "rows"), ({"purpose": "one_time"}, "investment"),
                              ({"purpose": "unresolved"}, "unresolved"),
                              ({"allocations": unknown("lost")}, "unallocated")):
            with self.subTest(place):
                given = copy.deepcopy(request)
                given["ledger_input"]["expenses"].append({
                    **item, "expense_id": name, "costs": [{**item["costs"][0], "value": "0"}],
                    **change})

                report = view(confirmed_events(given))

                self.assertIn("evidence_incomplete", report["reasons"])
                self.assertNotIn(report["outcome"], SUPPORTED)
                self.assertIn("delivery_missing", self.flags(report))
                self.assertEqual(report["deliveries"]["missing"],
                                 {"expense_ids": [name], "assignment_ids": []})

    def test_disputed_or_unlisted_expense_of_a_delivery_is_not_lost(self) -> None:
        request, _ = winning()
        row = row_of(request, CANDIDATE)
        name = delivery_set(row, "6")["expenses"][0]["expense_id"]
        first = expense(name, "1", row["assignment_id"])
        cases = {"disputed": [first, expense(name, "2", row["assignment_id"])],
                 "unlisted": [expense(name, "1", "a-stranger")]}
        for case, items in cases.items():
            with self.subTest(case):
                given = copy.deepcopy(request)
                given["ledger_input"]["expenses"] += items
                self.assertEqual(view(given)["deliveries"]["missing"]["expense_ids"], [name])

    def test_contradictory_set_is_refused_before_the_verifier(self) -> None:
        request = delivered(winning()[0])
        request["delivery_sets"].sort(key=lambda row: row["assignment_ids"])
        first, second = request["delivery_sets"][:2]
        name, other = first["assignment_ids"][0], second["assignment_ids"][0]
        item = first["set"]["expenses"][0]
        flag = {"kind": "gap", "name": "lint_unknown", "details": []}
        lone = expense("x-copy", "1", name)
        others = [row for row in planned_rows(request)
                  if row["task_id"] != first["set"]["task_id"]]

        def edited(*path: Any, value: Any) -> list[Json]:
            return [changed(first, *path, value=value), *request["delivery_sets"][1:]]

        cases: dict[str, Any] = {
            "no list": {}, "same delivery twice": [*request["delivery_sets"], first],
            "same delivery with other flags": [*request["delivery_sets"], {
                **first, "set": {**first["set"], "complete": False, "flags": [flag]}}],
            "gap in a complete set": edited("set", "flags", value=[flag]),
            "incomplete without a gap": edited("set", "complete", value=False),
            "no boolean": edited("set", "complete", value=1),
            "other project": edited("set", "project_id", value="project-9"),
            "other task": edited("set", "task_id", value="task-9"),
            "assignment of another task": edited("assignment_ids", value=[
                name, others[0]["assignment_id"]]),
            "no assignment": edited("assignment_ids", value=[]),
            "repeated assignment": edited("assignment_ids", value=[name, name]),
            "share outside the delivery": edited(
                "expenses", 0, "allocations", value=known([{"assignment_id": other,
                                                            "share": "1"}])),
            "expense without a booking": edited("expenses", value=[]),
            "booking twice": edited("expenses", value=first["expenses"] * 2),
            "booking of another expense": edited("expenses", 0, "expense_id", value="x-other"),
            "amount in the booking": edited("expenses", 0, value={
                **first["expenses"][0], "costs": item["costs"]}),
            "other identifier": [{**first, "set": {**first["set"], "expenses": [
                {**item, "expense_id": "x-" + "0" * 32}]}, "expenses": [
                    {**first["expenses"][0], "expense_id": "x-" + "0" * 32}]},
                *request["delivery_sets"][1:]]}
        requests = {name: {**request, "delivery_sets": value} for name, value in cases.items()}
        for case, change in (("second copy", {"expense_id": item["expense_id"]}),
                             ("copy under another name",
                              {"source_digest": first["set"]["input_digest"]})):
            requests[case] = changed(request, "ledger_input", "expenses", value=[
                *request["ledger_input"]["expenses"], {**lone, **change}])
        verify = mock.Mock(return_value=True)
        for case, value in requests.items():
            with self.subTest(case), self.assertRaises(ValueError):
                view(value, verify)
        verify.assert_not_called()

    def test_delivery_of_another_task_is_refused_for_a_repeat_too(self) -> None:
        given, names = self.repeated()
        repeat = max(names, key=lambda name: name not in {
            row["assignment_id"] for row in protocol.build_register(given["plan"])["rows"]})
        found = next(row for row in given["delivery_sets"] if names[0] in row["assignment_ids"])
        other = next(row for row in planned_rows(given) if row["block_id"] == "block-2")
        found["assignment_ids"] = [repeat]
        found["set"]["task_id"] = other["task_id"]
        found["expenses"][0]["allocations"] = known([{"assignment_id": repeat, "share": "1"}])
        verify = mock.Mock(return_value=True)

        with self.assertRaisesRegex(ValueError, "^a delivery describes another task$"):
            view(given, verify)
        verify.assert_not_called()

    def test_malformed_set_raises_only_value_errors_before_the_verifier(self) -> None:
        request, _ = winning()
        name = row_of(request, SHADOW)["assignment_id"]
        request = delivered(request, {name: with_disputed_response}, [name])
        row = request["delivery_sets"][0]
        strange = [None, True, -1, 1.5, 10 ** 5000, "", "\ud800", [], [None], {}, {1: 2, "a": 3},
                   [[]], [{}], shapes.nested(), {"a"}, object()]
        verify = mock.Mock(return_value=True)
        for path in shapes.paths_of(row):
            if path:
                for value in strange:
                    with self.subTest(path, value=type(value).__name__):
                        try:
                            importlib.import_module("economics_view")._check_request(
                                {**request, "delivery_sets": [shapes.replaced(row, path, value)]},
                                verify)
                        except ValueError:
                            continue
                        # Only an empty list of details or a text of any content fits.
                        self.assertTrue(value in ([], False, None) or "details" in path)
        verify.assert_not_called()

    def test_strange_part_of_a_flag_raises_only_value_errors_before_the_verifier(self) -> None:
        request = delivered(winning()[0])
        found = request["delivery_sets"][0]["set"]
        found.update(flags=books.flags_of_every_kind(), complete=False)
        part = importlib.import_module("economics_view")
        part._check_delivery_sets(request)
        verify, strange = mock.Mock(return_value=True), books.strange_values()
        for path, old in list(books.paths(found["flags"])):
            for value in strange if path else ():
                if value is old or value == [] and path[-1] in ("details", "costs"):
                    continue
                holder = books.container_of(found["flags"], path)
                with self.subTest(path, value=type(value).__name__):
                    holder[path[-1]] = value
                    try:
                        with self.assertRaises(ValueError):
                            part._check_delivery_sets(request)
                    finally:
                        holder[path[-1]] = old
        claim = next(flag for flag in found["flags"] if flag["kind"] == "conflict")["details"][0]
        for value in (None, True, 5, 1.5, object()):
            with self.subTest("view", value=type(value).__name__):
                claim["reference"] = value
                with self.assertRaises(ValueError):
                    view(request, verify)
        verify.assert_not_called()

    def test_refused_or_unknown_cost_of_a_delivery_is_no_zero(self) -> None:
        def unpriced(envelope: Json) -> None:
            envelope["responses"][0]["costs"][0].update(value=None, reason="price_unverified")

        request, _ = winning()
        name = row_of(request, CANDIDATE)["assignment_id"]
        report = view(delivered(request, {name: unpriced}))
        self.assertGate(report, "cost_basis", "price_unverified")
        self.assertIn("delivery_incomplete", self.flags(report))

        given = delivered(request)
        item = set_of(given, name)
        asked: list[Json] = []

        def verify(record: Json) -> bool:
            asked.append(record)
            return record.get("source_digest") != item["set"]["input_digest"]

        self.assertGate(view(given, verify), "cost_basis", "expense_unverified")
        self.assertIn({**item["expenses"][0], "costs": item["set"]["expenses"][0]["costs"],
                       "source_digest": item["set"]["input_digest"]}, asked)

    def test_refused_statement_about_the_sets_withholds_support(self) -> None:
        request = delivered(winning()[0])

        def verify(record: Json) -> bool:
            return not (record.get("kind") == "economics_statement"
                        and record["group"] == "delivery_sets")

        report = view(request, verify)

        self.assertWithheld(report, "evidence_incomplete")
        self.assertEqual(self.flags(report), ["delivery_sets_unverified"])

    def test_statement_and_report_do_not_depend_on_an_order(self) -> None:
        def twice(envelope: Json) -> None:
            with_disputed_response(envelope)
            first = envelope["responses"][0]
            envelope["responses"].append({**first, "response_id": "resp-2", "costs": [
                {**first["costs"][0], "value": "0"}]})

        request, names = self.repeated(twice)
        self.assertEqual(len(set_of(request, names[0])["expenses"]), 2)
        turned = copy.deepcopy(request)
        turned["delivery_sets"].reverse()
        for row in turned["delivery_sets"]:
            row["assignment_ids"].reverse()
            row["expenses"].reverse()
        asked: list[list[Json]] = [[], []]

        reports = [view(value, lambda record, seen=seen: seen.append(record) or True)
                   for value, seen in zip((request, turned), asked)]

        self.assertEqual(canonical(reports[0]), canonical(reports[1]))
        found = [[item for item in seen if item.get("group") == "delivery_sets"]
                 for seen in asked]
        self.assertEqual(len(found[0]), 1)
        self.assertEqual(found[0], found[1])
        for seed in range(3):
            mixed = PurityTest().shuffled(request, random.Random(seed))
            self.assertEqual(canonical(view(mixed)), canonical(reports[0]))

    def test_digest_of_the_input_covers_the_sets_and_not_their_times(self) -> None:
        request, _ = winning()
        name = row_of(request, CANDIDATE)["assignment_id"]
        given = delivered(request)
        moved, late = copy.deepcopy(given), copy.deepcopy(given)
        set_of(moved, name)["expenses"][0]["observed_at"] = "2030-01-06T07:08:09Z"
        set_of(late, name)["expenses"][0]["observed_at"] = AFTER
        gap = delivered(request, {name: without_lint})

        self.assertEqual(input_digest(moved), input_digest(given))
        self.assertEqual(len({input_digest(value) for value in (request, given, late, gap)}), 4)

    def test_view_shares_no_part_with_a_set(self) -> None:
        request, _ = winning()
        given = delivered(request, {row_of(request, SHADOW)["assignment_id"]: without_lint})
        before = canonical(given)

        def greedy(record: Json) -> bool:
            for value in record.values():
                if isinstance(value, (dict, list)):
                    value.clear()
            return True

        report = view(given, greedy)

        self.assertEqual(canonical(given), before)
        self.assertEqual(shapes.containers(report) & shapes.containers(given), set())


class SharedProofTest(ViewCase):
    """One proof for two results proves neither of them."""

    def shared(self, request: Json, first: Json, second: Json, kind: str) -> Json:
        """Let the second result name the proof of the first one."""
        request = copy.deepcopy(request)
        covered, decisions = request["coverage"], request["ledger_input"]["decisions"]
        if kind == "procedural":
            records = {item["assignment_id"]: item for item in covered["records"]}
            record = records[first["assignment_id"]]["record"]
            records[second["assignment_id"]]["record"] = copy.deepcopy(record)
            for item in covered["comparisons"]:
                for arm in ("control", "candidate"):
                    if item[f"{arm}_id"] == second["assignment_id"]:
                        item["comparison"]["arms"][arm] = copy.deepcopy(record)
        proof = next(item["evidence_digest"] for item in decisions
                     if (item["result_id"], item["kind"]) == (first["result_id"], kind))
        for item in decisions:
            if (item["result_id"], item["kind"]) == (second["result_id"], kind):
                item["evidence_digest"] = proof
        return confirmed_events(request)

    def refused(self, request: Json, *rows: Json) -> Json:
        """Return the report of a verifier that accepts none of these results."""
        results = {row["result_id"] for row in rows}
        return view(request, lambda record: not (
            record.get("result_id") in results and record["state"] == "accepted"))

    def pairs(self) -> Iterator[tuple[str, Json, Json, Json]]:
        request, _ = winning()
        yield "arms", request, row_of(request, CONTROL), row_of(request, CANDIDATE)
        yield "shadow", request, row_of(request, SHADOW), row_of(request, CONTROL)
        plan = make_plan()
        plan["repetitions"] = 2
        twice = make_request(plan)
        for arm in (CONTROL, CANDIDATE):
            first, second = (row for row in planned_rows(twice)
                             if (row["arm_id"], block_number(row)) == (arm, 1))
            yield f"repetitions of {arm}", confirmed(twice), first, second
        plan = make_plan()
        repeated = make_request(plan, repeats=[repeat_request(plan)])
        yield "repeat", confirmed(repeated), row_of(repeated, CANDIDATE), row_of(
            repeated, CANDIDATE, repeated=True)

    def test_shared_proof_only_takes_the_acceptance_of_both_away(self) -> None:
        for name, request, first, second in self.pairs():
            self.assertEqual(view(request)["outcome"], "local_only")
            expected = self.refused(request, first, second)
            for kind in ("technical", "procedural"):
                with self.subTest(name, kind=kind):
                    report = view(self.shared(request, first, second, kind))

                    names = sorted(row["assignment_id"] for row in (first, second))
                    self.assertEqual([row["assignment_id"] for row in report["ledger"]["rows"]
                                      if not row["accepted"]], names)
                    self.assertEqual(report["exclusions"], [
                        {"kind": "proof", "id": item, "reasons": ["proof_shared"]}
                        for item in names])
                    self.assertEqual(report["diagnostics"]["evidence_flags"], sorted([
                        *expected["diagnostics"]["evidence_flags"], "proof_shared"]))
                    # Nothing differs from the same results without any verified proof.
                    for part in ("estimate", "planning", "safeguards", "failed_arms", "outcome",
                                 "component", "adoption_scope", "export_allowed", "broad_claim"):
                        self.assertEqual(report[part], expected[part], part)
                    for part in ("hard_losses", "critical_failures", "accepted", "losing_cells",
                                 "sign_reversed", "evidence"):
                        self.assertEqual(report["facts"][part], expected["facts"][part], part)
                    self.assertIn("evidence_incomplete", report["reasons"])
                    self.assertEqual(report["outcome"], "inconclusive")
                    self.assertIs(report["export_allowed"], False)

    def test_technical_proof_of_any_other_result_is_shared_too(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CONTROL), row_of(request, CANDIDATE, 4)
        record = next(item["record"]["record_digest"] for item in request["coverage"]["records"]
                      if item["assignment_id"] == first["assignment_id"])
        for proof in (sha(f"test {first['result_id']}"), record):
            with self.subTest(proof):
                given = copy.deepcopy(request)
                for item in given["ledger_input"]["decisions"]:
                    if (item["result_id"], item["kind"]) == (second["result_id"], "technical"):
                        item["evidence_digest"] = proof
                report = view(given)
                self.assertEqual({row["id"] for row in report["exclusions"]},
                                 {first["assignment_id"], second["assignment_id"]})
                self.assertIn("proof_shared", report["diagnostics"]["evidence_flags"])

    def test_record_that_another_result_only_names_is_shared_too(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CONTROL), row_of(request, SHADOW)
        given = self.shared(request, first, second, "procedural")
        given["ledger_input"]["decisions"] = [
            item for item in given["ledger_input"]["decisions"]
            if item["result_id"] != second["result_id"]]

        report = view(confirmed_events(given))

        self.assertEqual({row["id"] for row in report["exclusions"]},
                         {first["assignment_id"], second["assignment_id"]})
        self.assertEqual(report["denominators"]["accepted"], 16)

    def test_replaced_acceptance_still_uses_its_proof(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CONTROL), row_of(request, CONTROL, 2)
        old = decision_row(second, "technical", sha(f"test {first['result_id']}"))
        for item in request["ledger_input"]["decisions"]:
            if (item["result_id"], item["kind"]) == (second["result_id"], "technical"):
                item["sequence"] = 2
        request["ledger_input"]["decisions"].append(old)

        report = view(confirmed_events(request))

        self.assertEqual(report["denominators"]["accepted"], 16)
        self.assertIn("proof_shared", report["diagnostics"]["evidence_flags"])

    def test_one_proof_for_both_kinds_of_one_result_is_no_shared_proof(self) -> None:
        request, expected = winning()
        for item in request["ledger_input"]["decisions"]:
            if item["kind"] == "technical":
                item["evidence_digest"] = next(
                    other["evidence_digest"] for other in request["ledger_input"]["decisions"]
                    if (other["result_id"], other["kind"]) == (item["result_id"], "procedural"))

        report = view(confirmed_events(request))

        self.assertEqual((report["outcome"], report["exclusions"]), (expected["outcome"], []))

    def test_rejection_with_the_same_evidence_stays_and_shares_no_proof(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CANDIDATE), row_of(request, CANDIDATE, 2)
        proof = sha(f"test {first['result_id']}")
        for state in ("rejected", "reopened"):
            with self.subTest(state):
                given = copy.deepcopy(request)
                given["ledger_input"]["decisions"].append({
                    **decision_row(second, "technical", proof), "state": state, "sequence": 2})
                report = view(given)

                self.assertNotIn("proof_shared", report["diagnostics"]["evidence_flags"])
                accepted = {row["assignment_id"]: row["accepted"]
                            for row in report["ledger"]["rows"]}
                self.assertEqual((accepted[first["assignment_id"]],
                                  accepted[second["assignment_id"]]), (True, False))

        shared = self.shared(request, first, second, "technical")
        shared["ledger_input"]["decisions"].append({
            **decision_row(first, "technical", sha("defect")), "state": "reopened",
            "sequence": 2})
        row = next(row for row in view(shared)["ledger"]["rows"]
                   if row["assignment_id"] == first["assignment_id"])
        self.assertEqual(row["decisions"]["technical"]["state"], "reopened")

    def test_confirmed_failure_stays_beside_a_shared_proof(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CONTROL), row_of(request, CANDIDATE)
        given = with_harm(self.shared(request, first, second, "procedural"), {CANDIDATE: [1]},
                          "safeguard-1")
        self.assertEqual(view(confirmed_events(given))["outcome"], "failure")

    def test_missing_results_of_an_arm_are_no_failure_through_a_shared_proof(self) -> None:
        request, _ = winning()
        for arm in (CONTROL, CANDIDATE):
            with self.subTest(arm):
                given = copy.deepcopy(request)
                results = {row["result_id"] for row in planned_rows(request)
                           if row["arm_id"] == arm}
                for item in given["ledger_input"]["decisions"]:
                    if item["result_id"] in results and item["kind"] == "technical":
                        item["evidence_digest"] = sha("one test")
                report = view(given)
                self.assertEqual((report["outcome"], report["failed_arms"]), ("inconclusive", []))
                self.assertEqual(report["estimate"]["savings"]["value"], None)

    def test_replication_with_a_shared_proof_supports_nothing(self) -> None:
        plan = replication_plan()
        request = confirmed(make_request(plan))
        first, second = row_of(request, CONTROL), row_of(request, CONTROL, 2)
        trial = view(self.shared(request, first, second, "technical"))
        own, _ = winning()
        item = {**replication(), "plan": known(plan), "report": known(trial)}

        report = view(confirmed_events({**own, "replications": [item]}))

        self.assertEqual(report["outcome"], "local_only")
        self.assertEqual([row["state"] for row in report["portability"]["rows"]],
                         ["incomplete"])


class OpenHarmReplicationTest(ViewCase):
    """An unknown count of harm makes a replication incomplete and closes no export."""

    def test_trial_with_an_unknown_count_is_incomplete_beside_a_successful_one(self) -> None:
        own, _ = winning()
        plan = replication_plan("3")
        for harmed in ({}, {CANDIDATE: [1]}):
            with self.subTest(harmed):
                request = with_harm(make_request(plan), harmed)
                name = row_of(request, CONTROL, 2)["assignment_id"]
                for item in request["outcomes"]["events"]:
                    if (item["safeguard_id"], item["assignment_id"]) == ("safeguard-2", name):
                        item["events"] = unknown("timeout")
                trial = {**replication("3"), "plan": known(plan),
                         "report": known(view(confirmed_events(confirmed(request))))}

                report = view(confirmed_events({**own, "replications": [replication(), trial]}))

                self.assertEqual([row["state"] for row in report["portability"]["rows"]],
                                 ["successful", "incomplete"])
                self.assertEqual((report["export_allowed"], report["export_blockers"]),
                                 (True, []))


class RealizedChargeTest(ViewCase):
    """A charge with the ID of a ledger expense says the same as the ledger."""

    MESSAGE = "^a realized charge contradicts the ledger$"

    def request(self, **changes: Any) -> Json:
        request, _ = winning()
        entry = {**make_entry("x-pilot", "one_time", "4"), **changes}
        return {**request, "realized": [
            make_entry("benefit-1", "avoided_cost", "50", expense_ids=["x-pilot"]), entry]}

    def test_equal_charge_counts(self) -> None:
        self.assertEqual(view(self.request())["realized"]["net"], known("46"))

    def test_other_amount_purpose_or_basis_is_refused_with_a_fixed_text(self) -> None:
        verify = mock.Mock(return_value=True)
        for changes in ({"amount": known("1")}, {"amount": known("0")}, {"kind": "recurring"},
                        {"kind": "unresolved"}, {"basis": "basis-2"}, {"unit": "unit-2"}):
            with self.subTest(changes), self.assertRaisesRegex(ValueError, self.MESSAGE):
                view(self.request(**changes), verify)
        verify.assert_not_called()

    def test_known_charge_for_an_unknown_or_disputed_expense_is_refused(self) -> None:
        request = self.request()
        pilot = next(item for item in request["ledger_input"]["expenses"]
                     if item["expense_id"] == "x-pilot")
        others = [item for item in request["ledger_input"]["expenses"] if item is not pilot]
        price = {**pilot["costs"][0], "value": None, "reason": "price_unverified"}
        for name, items in {
                "unknown": [{**pilot, "costs": [price]}], "absent": [{**pilot, "costs": []}],
                "disputed": [pilot, {**pilot, "costs": [{**pilot["costs"][0],
                                                          "value": "5"}]}]}.items():
            with self.subTest(name):
                self.assertRefused(changed(request, "ledger_input", "expenses",
                                           value=[*others, *items]), self.MESSAGE)

    def test_unknown_charge_only_withholds_the_net(self) -> None:
        report = view(self.request(amount=unknown("not_measured")))
        self.assertEqual(report["realized"]["net"], unknown("amount_unknown"))

    def test_avoided_cost_or_charge_with_another_name_is_not_compared(self) -> None:
        request, _ = winning()
        entries = [make_entry("x-pilot", "avoided_cost", "50"),
                   make_entry("later-cost", "recurring", "1")]
        self.assertEqual(view({**request, "realized": entries})["realized"]["net"], known("49"))

    def test_charge_is_compared_with_the_expense_of_a_delivery(self) -> None:
        request = delivered(winning()[0])
        item = request["delivery_sets"][0]["set"]["expenses"][0]
        amount = item["costs"][0]["value"]
        for value in (amount, "77"):
            entry = make_entry(item["expense_id"], "recurring", value)
            given = {**request, "realized": [entry]}
            with self.subTest(value):
                if value == amount:
                    self.assertEqual(view(given)["realized"]["charged"], known(amount))
                else:
                    self.assertRefused(given, self.MESSAGE)


class ReleaseTest(ViewCase):
    def test_tuning_sample_of_another_release_gives_no_eligibility(self) -> None:
        request, _ = winning()
        request["history"].append(earlier_trial(
            series_id="series-t", holdout_family="family-new", report_digest=sha("tuning")))

        report = view(confirmed(request))

        self.assertWithheld(report, "release_not_exact", "holdout_used")
        self.assertGate(report, "release", "release_not_exact")
        fresh = view(winning()[0])
        self.assertGate(fresh, "release")
        self.assertEqual(fresh["outcome"], "local_only")

    def test_factor_without_a_verified_single_trial_is_not_admitted(self) -> None:
        request, _ = winning()
        for name, verify, history in (
                ("missing", accept, []), ("unverified", refusing(earlier_trial()), None),
                ("doubtful", accept, [earlier_trial(component="doubtful")])):
            with self.subTest(name):
                value = request if history is None else confirmed({**request, "history": history})

                report = view(value, verify)

                self.assertWithheld(report, "contrast_not_admitted")

    def test_unbalanced_order_prevents_promotion(self) -> None:
        costs = {arm: values[:5] for arm, values in WINNING.items()}

        report = view(confirmed(make_request(make_plan(blocks=5), costs_by_block(costs))))

        self.assertWithheld(report, "order_unbalanced")

    def test_other_mandatory_inputs_of_an_arm_prevent_promotion(self) -> None:
        plan = make_plan()
        plan["arms"][1]["mandatory_inputs_digest"] = sha("other")

        report = view(confirmed(make_request(plan)))

        self.assertWithheld(report, "reading_modes_invalid")


class RepeatTest(ViewCase):
    def test_repeated_triple_keeps_the_original_costs_in_its_block(self) -> None:
        plan = make_plan()
        request = confirmed(make_request(
            plan, repeats=[repeat_request(plan)],
            stopped=lambda row: block_number(row) == 1 and row["repeat_of"] is None))

        report = view(request)

        self.assertEqual(report["estimate"], direct(request)["estimate"])
        self.assertEqual(report["estimate"]["independent_blocks"], 6)
        block = report["denominators"]["blocks"][0]
        self.assertEqual([(row["arm_id"], row["assigned"], row["accepted"], row["cost"]["value"])
                          for row in block["rows"]],
                         [(CONTROL, 2, 1, "20"), (SHADOW, 2, 1, "22"), (CANDIDATE, 2, 1, "12")])
        originals = {row_of(request, arm)["assignment_id"] for arm in ARMS}
        self.assertEqual({row["repeat_of"] for row in report["populations"]["repeats"]}, originals)
        self.assertEqual(len(report["populations"]["primary"]["assignment_ids"]), 21)
        self.assertEqual((report["outcome"], report["facts"]["evidence"]["complete"]),
                         ("local_only", True))

    def test_refused_repeat_gives_no_rows_and_no_support(self) -> None:
        plan = make_plan()
        for name, change, reason in (
                ("internal", {"cause": "internal"}, "cause_not_external"),
                ("budget", {"cost": known("41")}, "budget_exceeded"),
                ("other plan", {"plan_digest": sha("other")}, "plan_differs"),
                ("expired", {"requested_at": "2030-02-01T00:00:00Z"}, "authority_expired")):
            with self.subTest(name):
                request = make_request(plan, repeats=[repeat_request(plan)])
                request["repeats"] = [repeat_request(plan, **change)]

                report = view(request)

                self.assertIn({"kind": "repeat", "id": "block-1", "reasons": [reason]},
                              report["exclusions"])
                self.assertEqual(len(report["facts"]["evidence"]["extra_ids"]), 3)
                self.assertEqual(report["outcome"], "inconclusive")
                self.assertIn("evidence_incomplete", report["reasons"])

    def test_unverified_request_or_authority_permits_no_repeat(self) -> None:
        plan = make_plan()
        request = make_request(plan, repeats=[repeat_request(plan)])
        for record, reason in ((repeat_request(plan), "request_unverified"),
                               (plan["authority"], "authority_unverified")):
            with self.subTest(reason):
                report = view(request, refusing(record))

                self.assertIn({"kind": "repeat", "id": "block-1", "reasons": [reason]},
                              report["exclusions"])
                self.assertNotIn(report["outcome"], SUPPORTED)

    def test_refused_repeat_without_any_record_still_withholds_support(self) -> None:
        request, _ = winning()
        request["repeats"] = [repeat_request(request["plan"], cause="internal")]

        report = view(confirmed_events(request))

        self.assertWithheld(report, "evidence_incomplete")
        self.assertEqual(report["diagnostics"]["evidence_flags"], ["repeat_refused"])

    def test_block_is_repeated_only_once_and_the_first_request_counts(self) -> None:
        plan = make_plan()
        # The later request is also too late, so an evaluation in another order shows less.
        first, second = repeat_request(plan), repeat_request(
            plan, requested_at="2030-02-01T00:00:00Z")
        request = make_request(plan, repeats=[first])
        reports = [view({**request, "repeats": repeats})
                   for repeats in ([first, second], [second, first])]

        self.assertEqual(reports[0], reports[1])
        self.assertEqual(reports[0]["exclusions"],
                         [{"kind": "repeat", "id": "block-1",
                           "reasons": ["authority_expired", "repeat_used"]}])
        self.assertEqual(len(reports[0]["populations"]["primary"]["assignment_ids"]), 21)
        self.assertRefused({**request, "repeats": [first, first]})

    def test_permitted_repeat_without_records_is_missing_evidence(self) -> None:
        plan = make_plan()
        request = {**make_request(plan), "repeats": [repeat_request(plan)]}

        report = view(request)

        self.assertEqual(len(report["facts"]["evidence"]["missing_ids"]), 3)
        self.assertGate(report, "cost_basis", "cost_unobserved")
        self.assertEqual(report["outcome"], "inconclusive")


class FailureTest(ViewCase):
    def without_results(self, arm: str) -> Json:
        return make_request(stopped=lambda row: row["arm_id"] == arm)

    def test_arm_without_accepted_results_fails_the_complete_series(self) -> None:
        for arm, role in zip(ARMS, ("control", "shadow", "candidate")):
            with self.subTest(arm):
                report = view(self.without_results(arm))

                self.assertEqual(report["outcome"], "failure")
                self.assertEqual(report["failed_arms"], [
                    {"arm_id": arm, "role": role, "reasons": ["no_accepted_results"]}])
                self.assertGate(report, "cost_basis")
                self.assertIs(report["export_allowed"], False)

    def test_same_series_without_one_control_identifier_is_only_inconclusive(self) -> None:
        request = self.without_results(SHADOW)
        request["ledger_input"]["assignments"].pop(0)

        report = view(request)

        self.assertEqual((report["outcome"], report["failed_arms"]), ("inconclusive", []))

    def test_critical_failure_blames_only_its_own_arm(self) -> None:
        for arm, role in zip(ARMS, ("control", "shadow", "candidate")):
            with self.subTest(arm):
                request, _ = winning()
                request["outcomes"]["critical_failures"] = [
                    {"event_id": "event-1",
                     "assignment_id": row_of(request, arm)["assignment_id"]}]

                report = view(confirmed_events(request))

                self.assertEqual((report["outcome"], report["reasons"]),
                                 ("failure", ["critical_failure"]))
                self.assertEqual(report["failed_arms"], [
                    {"arm_id": arm, "role": role, "reasons": ["critical_failure"]}])
                self.assertIs(golden.validate_savings_view(report), report)

    def test_harm_under_a_hard_absolute_safeguard_fails_its_arm(self) -> None:
        # The first safeguard is hard and the second one is not.
        for safeguard, failed in (("safeguard-1", True), ("safeguard-2", False)):
            for arm in ARMS:
                with self.subTest(safeguard, arm=arm):
                    request = make_request()
                    name = row_of(request, arm)["assignment_id"]
                    for item in request["outcomes"]["events"]:
                        if (item["safeguard_id"], item["assignment_id"]) == (safeguard, name):
                            item["events"] = known(2)

                    report = view(request)

                    self.assertEqual([row["arm_id"] for row in report["failed_arms"]],
                                     [arm] if failed else [])

    def test_hard_comparative_safeguard_fails_only_the_arm_with_more_harm(self) -> None:
        plan = make_plan()
        plan["safeguards"][0]["claim"] = "comparative"
        request = make_request(plan)
        for harmed, failed in ({CONTROL: 1}, []), ({CONTROL: 1, CANDIDATE: 1}, []), (
                {CONTROL: 1, CANDIDATE: 2}, [CANDIDATE]), ({SHADOW: 1}, [SHADOW]):
            with self.subTest(harmed):
                value = copy.deepcopy(request)
                names = {row_of(value, arm, block)["assignment_id"]
                         for arm, count in harmed.items() for block in range(1, count + 1)}
                for item in value["outcomes"]["events"]:
                    if item["safeguard_id"] == "safeguard-1" and item["assignment_id"] in names:
                        item["events"] = known(1)

                report = view(value)

                self.assertEqual([row["arm_id"] for row in report["failed_arms"]], failed)

    def test_unknown_harm_of_the_control_blames_no_other_arm(self) -> None:
        plan = make_plan()
        plan["safeguards"][0]["claim"] = "comparative"
        request = make_request(plan)
        counts = {row_of(request, CONTROL)["assignment_id"]: unknown("timeout"),
                  row_of(request, CANDIDATE)["assignment_id"]: known(1)}
        for item in request["outcomes"]["events"]:
            if item["safeguard_id"] == "safeguard-1":
                item["events"] = counts.get(item["assignment_id"], item["events"])

        self.assertEqual(view(request)["failed_arms"], [])


class CoverageTest(ViewCase):
    def pair(self, request: Json) -> tuple[Json, Json]:
        return row_of(request, CONTROL), row_of(request, CANDIDATE)

    def with_record(self, request: Json, row: Json, record: Json) -> Json:
        """Replace the record of one result, its decision and its place in the comparison."""
        request = copy.deepcopy(request)
        name = row["assignment_id"]
        for item in request["coverage"]["records"]:
            if item["assignment_id"] == name:
                item["record"] = record
        for item in request["ledger_input"]["decisions"]:
            if (item["result_id"], item["kind"]) == (row["result_id"], "procedural"):
                item["evidence_digest"] = record["record_digest"]
        for item in request["coverage"]["comparisons"]:
            for arm in ("control", "candidate"):
                if item[f"{arm}_id"] == name:
                    item["comparison"]["arms"][arm] = record
        return request

    def test_equal_pairs_pass_and_are_listed(self) -> None:
        request, report = winning()

        found = report["safeguards"]["obligations"]
        self.assertEqual(found["gate"], {"passed": True, "reasons": []})
        self.assertEqual(found["pairs"], sorted([
            {"control_id": one["assignment_id"], "candidate_id": other["assignment_id"],
             "state": "equal", "reasons": []}
            for one, other in pairs_of(planned_rows(request), CONTROL, CANDIDATE)],
            key=lambda row: row["control_id"]))

    def test_missing_unknown_or_denied_pair_prevents_promotion(self) -> None:
        for name, code, reasons in (
                ("missing", "comparison_missing", []),
                ("unknown", "obligations_unknown", [{"reason": "baseline_missing", "arm": None}]),
                ("denied", "obligations_denied",
                 [{"reason": "exclusion_differs", "arm": "candidate"}])):
            with self.subTest(name):
                request, _ = winning()
                control, candidate = self.pair(request)
                comparisons = request["coverage"]["comparisons"]
                index = next(number for number, item in enumerate(comparisons)
                             if item["control_id"] == control["assignment_id"])
                if name == "missing":
                    del comparisons[index]
                elif name == "unknown":
                    comparisons[index]["comparison"]["baseline"] = None
                else:
                    request = self.with_record(request, candidate,
                                               coverage_record(candidate, "waived"))

                report = view(confirmed_events(request))

                self.assertWithheld(report, "obligations_unequal")
                self.assertGate(report, "obligations", code)
                pair = next(row for row in report["safeguards"]["obligations"]["pairs"]
                            if row["control_id"] == control["assignment_id"])
                self.assertEqual((pair["state"], pair["reasons"]), (name, reasons))

    def test_pair_without_two_accepted_results_is_not_compared(self) -> None:
        for arm in (CONTROL, CANDIDATE):
            with self.subTest(arm):
                request = make_request(stopped=lambda row, arm=arm: row["arm_id"] == arm
                                       and block_number(row) == 1)

                report = view(request)

                self.assertGate(report, "obligations")
                self.assertEqual([row["state"] for row in
                                  report["safeguards"]["obligations"]["pairs"]].count(
                                      "not_compared"), 1)

    def test_series_without_any_compared_pair_does_not_pass(self) -> None:
        report = view(make_request(stopped=lambda row: row["arm_id"] == CANDIDATE))

        self.assertGate(report, "obligations", "comparison_missing")

    def test_unusable_comparison_is_refused(self) -> None:
        request = make_request()
        control, candidate = self.pair(request)
        item = next(row for row in request["coverage"]["comparisons"]
                    if row["control_id"] == control["assignment_id"])
        others = [row for row in request["coverage"]["comparisons"] if row is not item]
        shadow = row_of(request, SHADOW)
        cases = {
            "finished result": {**item, "comparison": coverage.compare_arms(item["comparison"])},
            "other digest": {**item, "comparison": comparison_of(
                coverage_record(control), coverage_record(candidate, revision=2))},
            "record of another task": {**item, "comparison": comparison_of(
                coverage_record(control), coverage_record(row_of(request, CANDIDATE, 2)))},
            "swapped arms": {**item, "control_id": item["candidate_id"],
                             "candidate_id": item["control_id"]},
            "shadow arm": {**item, "candidate_id": shadow["assignment_id"],
                           "comparison": comparison_of(coverage_record(control),
                                                       coverage_record(shadow))},
            "other block": {**item, "candidate_id": row_of(request, CANDIDATE, 2)["assignment_id"],
                            "comparison": comparison_of(coverage_record(control), coverage_record(
                                row_of(request, CANDIDATE, 2)))},
            "unknown field": {**item, "extra": 1}}
        for name, value in cases.items():
            with self.subTest(name):
                self.assertRefused(changed(request, "coverage", "comparisons",
                                           value=[*others, value]))

    def test_record_that_proves_no_acceptance_takes_the_result_away(self) -> None:
        request = make_request()
        row = row_of(request, SHADOW)
        cases = {
            "coverage_incomplete": coverage_record(row, "gaps"),
            "coverage_after_cutoff": coverage_record(row, cutoff=AFTER),
            "revision_differs": coverage_record(row, delivered_revision=known("commit-2"))}
        for reason, record in cases.items():
            with self.subTest(reason):
                report = view(self.with_record(request, row, record))

                self.assertEqual(report["exclusions"], [
                    {"kind": "coverage", "id": row["assignment_id"], "reasons": [reason]}])
                entry = next(item for item in report["ledger"]["rows"]
                             if item["assignment_id"] == row["assignment_id"])
                self.assertIs(entry["accepted"], False)
                self.assertEqual(entry["decisions"]["procedural"]["reason"], "decision_unverified")
                self.assertIn("evidence_incomplete", report["reasons"])

    def test_record_before_the_action_proves_nothing(self) -> None:
        request = make_request()
        row = row_of(request, SHADOW)

        report = view(self.with_record(request, row, coverage_record(row, "before")))

        self.assertIn("check_not_after", report["exclusions"][0]["reasons"])
        self.assertIn("evidence_incomplete", report["reasons"])

    def test_acceptance_needs_the_named_record_and_a_known_revision(self) -> None:
        base = make_request()
        row = row_of(base, SHADOW)
        name = row["assignment_id"]

        def edit(kind: str) -> Json:
            request = copy.deepcopy(base)
            if kind == "no record":
                request["coverage"]["records"] = [item for item in request["coverage"]["records"]
                                                  if item["assignment_id"] != name]
            elif kind == "input digest":
                for item in request["ledger_input"]["decisions"]:
                    if (item["result_id"], item["kind"]) == (row["result_id"], "procedural"):
                        item["evidence_digest"] = coverage_record(row)["input_digest"]
            else:
                for item in request["outcomes"]["deliveries"]:
                    if item["assignment_id"] == name:
                        item["delivered_revision"] = unknown("not_recorded")
            return request

        for kind in ("no record", "input digest", "unknown revision"):
            with self.subTest(kind):
                report = view(edit(kind))

                self.assertEqual(report["denominators"]["accepted"], 17)
                self.assertNotIn(report["outcome"], SUPPORTED)

    def test_one_unknown_revision_beside_a_known_one_proves_nothing(self) -> None:
        request = make_request()
        row = row_of(request, SHADOW)
        delivered = copy.deepcopy(request)
        for item in delivered["outcomes"]["deliveries"]:
            if item["assignment_id"] == row["assignment_id"]:
                item["delivered_revision"] = unknown("not_recorded")
        covered = self.with_record(request, row, coverage_record(row, "no revision"))
        for value, reasons in ((delivered, ["revision_unknown"]),
                               (covered, ["coverage_incomplete", "revision_unknown"])):
            with self.subTest(reasons):
                report = view(value)

                self.assertEqual(report["exclusions"], [
                    {"kind": "coverage", "id": row["assignment_id"], "reasons": reasons}])
                self.assertIn("evidence_incomplete", report["reasons"])

    def test_coverage_record_with_exactly_the_cutoff_counts(self) -> None:
        request = make_request()
        row, _ = self.pair(request)
        for cutoff, expected in ((CUTOFF, []), (AFTER, ["coverage_after_cutoff"])):
            with self.subTest(cutoff):
                report = view(self.with_record(request, row, coverage_record(row, cutoff=cutoff)))

                self.assertEqual([item["reasons"] for item in report["exclusions"]],
                                 [expected] if expected else [])

    def test_changed_record_or_record_of_another_task_is_refused(self) -> None:
        request = make_request()
        row = row_of(request, SHADOW)
        other = row_of(request, SHADOW, 2)
        for name, record in {
                "changed": {**coverage_record(row), "revision": 2},
                "task": coverage_record({**other, "assignment_id": row["assignment_id"]}),
                "project": coverage_record({**row, "project_id": "project-9"}),
                "input": covers.proven_input()}.items():
            with self.subTest(name):
                records = [{**item, "record": record}
                           if item["assignment_id"] == row["assignment_id"] else item
                           for item in request["coverage"]["records"]]
                self.assertRefused(changed(request, "coverage", "records", value=records))


class RealizedTest(ViewCase):
    def test_realized_net_equals_a_direct_call(self) -> None:
        request, report = winning()

        self.assertEqual(report["realized"], planning.realized_net(
            request["realized"], basis="basis-1", unit="unit-1"))
        self.assertEqual(report["realized"]["net"], known("10/3"))

    def test_unproven_or_absent_entries_change_only_the_realized_net(self) -> None:
        request, expected = winning()
        doubted = request["realized"][2]
        for name, value, verify, reason in (
                ("unverified", request, refusing(doubted), "evidence_missing"),
                ("without evidence", changed(request, "realized", 2, "evidence_digest", value=None),
                 accept, "evidence_missing"),
                ("absent", {**request, "realized": []}, accept, "no_entries"),
                ("other basis", changed(request, "realized", 0, "basis", value="basis-2"), accept,
                 "basis_mismatch")):
            with self.subTest(name):
                report = view(value if value is request else confirmed(value), verify)

                self.assertEqual(report["realized"]["gate"]["reasons"], [reason])
                self.assertEqual(report["realized"]["net"], unknown(reason))
                for field in VERDICT_FIELDS:
                    self.assertEqual(report[field], expected[field])

    def test_verifier_is_not_asked_about_an_entry_without_evidence(self) -> None:
        request = changed(make_request(), "realized", 2, "evidence_digest", value=None)
        asked: list[Json] = []

        view(request, lambda record: asked.append(record) or True)

        self.assertIn(request["realized"][0], asked)
        self.assertNotIn(request["realized"][2], asked)


class RecomputationTest(ViewCase):
    def test_absent_record_is_inconclusive(self) -> None:
        self.assertWithheld(view(make_request()), "recomputation_absent")

    def test_every_different_value_is_a_conflict(self) -> None:
        request, _ = winning()
        cases = [*(((name,), known("99")) for name in ("savings", "lower", "upper", "noise", "h",
                                                       "net")),
                 (("net",), unknown("not_defined")), (("prices", SHADOW), known("99")),
                 (("prices", "arm-x"), known("99"))]
        for path, value in cases:
            with self.subTest(path, value=value):
                report = view(changed(request, "recomputation", "value", *path, value=value))

                self.assertWithheld(report, "recomputation_conflict")
                self.assertEqual(report["diagnostics"]["recomputation"]["differences"], [path[0]])

    def test_record_for_another_input_is_a_conflict(self) -> None:
        request, _ = winning()
        request["audit"]["missed"] = known(4)

        report = view(request)

        self.assertWithheld(report, "recomputation_conflict")
        self.assertEqual(report["diagnostics"]["recomputation"]["differences"], ["input_digest"])

    def test_unverified_record_counts_as_absent_and_still_shows_a_conflict(self) -> None:
        request, _ = winning()
        record = request["recomputation"]["value"]
        self.assertWithheld(view(request, refusing(record)), "recomputation_absent")
        other = changed(record, "net", value=known("99"))

        report = view({**request, "recomputation": known(other)}, refusing(other))

        self.assertWithheld(report, "recomputation_absent", "recomputation_conflict")

    def test_malformed_record_is_refused(self) -> None:
        request, _ = winning()
        for path, value in (("schema_version", 2), ("kind", "other"), ("analyst", ""),
                            ("prices", []), ("net", "1"), ("net", known("01")),
                            ("input_digest", None), ("extra", 1)):
            with self.subTest(path):
                record = {**request["recomputation"]["value"], path: value}
                self.assertRefused({**request, "recomputation": known(record)})


class ReplicationTest(ViewCase):
    def report_with(self, *items: Json, verify: Callable[[Json], Any] = accept) -> Json:
        request, _ = winning()
        request["replications"] = list(items)
        return view(confirmed_events(request), verify)

    def test_success_in_an_independent_project_makes_a_series_eligible(self) -> None:
        one = self.report_with(replication())
        two = self.report_with(replication("3"), replication("2"))

        self.assertEqual((one["outcome"], one["reasons"], one["adoption_scope"]),
                         ("eligible_for_owner_review", [], "project"))
        self.assertEqual((two["outcome"], two["adoption_scope"]),
                         ("eligible_for_owner_review", "central"))

    def test_failed_running_and_absent_trials_have_own_states(self) -> None:
        for name, items, state, allowed in (
                ("failed", [replication(critical=CANDIDATE)], "failed", False),
                ("running", [replication(reason="running")], "incomplete", True),
                ("without a plan", [replication(reason="not_started",
                                                plan=unknown("not_started"))], "incomplete", True),
                ("only the control failed", [replication(critical=CONTROL)], "incomplete", True),
                ("absent", [], "missing", True)):
            with self.subTest(name):
                report = self.report_with(*items)

                self.assertEqual((report["portability"]["state"], report["export_allowed"]),
                                 (state, allowed))
                self.assertEqual((report["outcome"], report["reasons"]),
                                 ("local_only", [f"replication_{state}"]))
                self.assertEqual(report["export_blockers"],
                                 ["replication-2"] if name == "failed" else [])
                self.assertIs(report["facts"]["channel_qualified"], True)

    def test_unverified_failure_stays_listed_and_blocks_the_export(self) -> None:
        failed = replication(critical=CANDIDATE)

        report = self.report_with(failed, replication("3"), verify=refusing(failed))

        self.assertEqual([row["state"] for row in report["portability"]["rows"]],
                         ["excluded", "successful"])
        self.assertEqual((report["export_allowed"], report["export_blockers"], report["outcome"]),
                         (False, ["replication-2"], "local_only"))

    def test_unverified_success_does_not_count(self) -> None:
        item = replication()

        report = self.report_with(item, verify=refusing(item))

        self.assertEqual((report["outcome"], report["portability"]["rows"][0]["reasons"]),
                         ("local_only", ["replication_unverified"]))

    def test_facts_hold_the_plain_row_of_a_trial(self) -> None:
        item = replication()

        row = self.report_with(item)["facts"]["replications"][0]

        trial = item["report"]["value"]
        self.assertEqual(row, {
            "replication_id": "replication-2", "verified": True, "project_id": "project-2",
            "authority_digest": sha("authority 2"), "managed": True,
            "candidate_digest": sha("release candidate"), "stage": "replication",
            "prior_uses": [], "cells": trial["facts"]["subject"]["cells"],
            "holdout_family": "family-2", "earlier_families": ["family-old"],
            "comparison_digest": trial["comparison_digest"],
            "control_digest": trial["facts"]["subject"]["control_digest"],
            "evidence_ids": trial["facts"]["subject"]["evidence_ids"],
            "report": known({"outcome": "local_only", "reasons": ["replication_missing"],
                             "evidence_complete": True, "failed_arms": []})})

    def test_equal_cell_identifier_of_other_work_supports_nothing(self) -> None:
        request = make_request(replication_plan())
        request["plan"]["cells"][0]["difficulty"] = "band-2"
        request["register_digest"] = content_digest(protocol.build_register(request["plan"]))
        trial = view(confirmed(request))

        report = self.report_with(replication(plan=known(request["plan"]), report=known(trial)))

        self.assertEqual((report["outcome"], report["portability"]["rows"][0]["reasons"]),
                         ("local_only", ["cells_unsupported"]))

    def test_trial_that_contradicts_its_plan_or_report_is_refused(self) -> None:
        request = make_request()
        trial = replication()
        cases = {
            "project": {"project_id": "project-9"}, "candidate": {"candidate_digest": sha("x")},
            "authority": {"authority_digest": sha("x")},
            "plan of another trial": {"plan": replication("3")["plan"]},
            "report of another trial": {"report": replication("3")["report"]},
            "other plan of the same project": {"plan": known(changed(
                trial["plan"]["value"], "revision", value=2))},
            "report without its plan and other project": {
                "plan": unknown("unavailable"), "project_id": "project-9"},
            "plan without a report and other project": {
                "report": unknown("running"), "project_id": "project-9"},
            "changed number": {"report": known(changed(
                trial["report"]["value"], "estimate", "savings", "value", value="99"))},
            "registered after its cutoff": {"registered_at": AFTER},
            "changed report": {"report": known({**trial["report"]["value"],
                                                "outcome": "eligible_for_owner_review"})},
            "reason": {"report": unknown("lost")}, "managed": {"managed": 1},
            "version": {"schema_version": 2}, "kind": {"kind": "replication"},
            "time": {"registered_at": "yesterday"}, "extra": {"extra": 1}}
        for name, change in cases.items():
            with self.subTest(name):
                self.assertRefused({**request, "replications": [{**trial, **change}]})


# What decides support. A trial counts as a replication only with the same values.
SAFEGUARD_TERMS = ("safeguard_id", "outcome", "hard", "claim", "margin", "confidence", "unit",
                   "follow_up_ms", "multiplicity", "look", "interval_method", "minimum_units")
COMPARISON_TERMS = ("basis", "unit", "look", "safeguards", "max_mean_delay_ms", "follow_up_ms",
                    "draws", "simulations", "target_power")


def trial_of(plan: Json, edit: Callable[[Json], Any] = lambda request: None) -> Json:
    """Register the finished trial of a plan. The edit changes its records first."""
    names = {arm["arm_id"]: name for name, role in zip(ARMS, ("control", "shadow", "candidate"))
             for arm in plan["arms"] if arm["role"] == role}
    costs = costs_by_block({name: WINNING[own] for name, own in names.items()})
    text = canonical(make_request(plan, costs)).decode()
    for name in ("basis", "unit"):
        text = text.replace(f'"{name}-1"', f'"{plan["contrast"][name]}"')
    request = json.loads(text)
    edit(request)
    report = view(confirmed(request))
    subject = report["facts"]["subject"]
    return replication(plan=known(plan), report=known(report), project_id=subject["project_id"],
                       authority_digest=subject["authority_digest"])


def edited_plan(*path: Any, value: Any) -> Json:
    return changed(replication_plan(), *path, value=value)


def other_comparisons() -> Iterator[tuple[str, Json]]:
    """Freeze every replication that differs from the subject in exactly one term."""
    yield "basis", edited_plan("contrast", "basis", value="tokens")
    yield "unit", edited_plan("contrast", "unit", value="tok")
    for name, value in (("claim", "comparative"), ("margin", "0.98"), ("hard", True),
                        ("confidence", "0.9"), ("minimum_units", 5), ("outcome", "harm-9"),
                        ("unit", "session"), ("follow_up_ms", 999), ("safeguard_id", "other")):
        yield f"{name} of a safeguard", edited_plan("safeguards", 1, name, value=value)
    safeguards = replication_plan()["safeguards"]
    yield "fewer safeguards", edited_plan("safeguards", value=safeguards[:1])
    yield "more safeguards", edited_plan("safeguards", value=[
        *safeguards, {**safeguards[1], "safeguard_id": "safeguard-3"}])
    yield "delay limit", edited_plan("limits", "max_mean_delay_ms", value=known(999_999))
    yield "follow-up", edited_plan("follow_up", "duration_ms", value=1001)
    for name, value in (("draws", 9), ("simulations", 11), ("target_power", "0.7")):
        yield name, edited_plan("statistics", name, value=value)


def free_plan() -> Json:
    """Freeze the same comparison with everything else that another project may choose."""
    plan = make_plan("replication", 6, series_id="series-2", project_id="project-2", revision=4,
                     frozen_at="2030-01-01T06:00:00Z")
    text = canonical(plan).decode()
    for old, new in ((CONTROL, "ordinary-x"), (SHADOW, "shadow-x"), (CANDIDATE, "changed-x")):
        text = text.replace(f'"{old}"', f'"{new}"')
    plan = json.loads(re.sub(r'"task-(\d)-simple"', r'"work-\1"', text))
    plans.arm_of(plan, "ordinary-x")["release_digest"] = sha("ordinary release elsewhere")
    plan["contrast"].update(effect="2.9", forecast="Less.", falsifier="More.")
    plan["statistics"]["seed"] = 11
    plan["statistics"]["sizes"][0].update(size_id="own-size", contrast_cost="7")
    plan["economics"].update(risk_reserve="1", acceptance_forecast=known(30), horizon="One year")
    plan["minimum_blocks"] = {"simple": 3}
    plan["limits"].update(budget="90", max_attempts=2)
    plan["holdout"].update(family="family-2", custodian="custodian-2")
    plan["authority"].update(authority_id="authority-2", digest=sha("authority 2"), budget="45")
    plan["safeguards"].reverse()
    return plan


class ComparisonTest(ViewCase):
    """A replication repeats the comparison that was frozen, and nothing else counts."""

    def report_with(self, *items: Json, **changes: Any) -> Json:
        request, _ = winning()
        return view(confirmed_events({**request, "replications": list(items), **changes}))

    def assertExcluded(self, item: Json, *reasons: str, **changes: Any) -> None:
        """Require the same verdict as without the trial."""
        report, alone = self.report_with(item, **changes), self.report_with(**changes)
        self.assertEqual((report["portability"]["state"], report["portability"]["rows"][0]["state"],
                          report["portability"]["rows"][0]["reasons"]),
                         ("missing", "excluded", list(reasons)))
        for name in ("outcome", "reasons", "adoption_scope", "export_allowed"):
            self.assertEqual(report[name], alone[name])
        self.assertEqual(report["outcome"], "local_only")

    def test_report_shows_the_frozen_comparison_and_its_digest(self) -> None:
        request, report = winning()
        plan = request["plan"]
        self.assertEqual(report["comparison"], {
            "basis": "basis-1", "unit": "unit-1", "look": "single",
            "safeguards": [{name: item[name] for name in SAFEGUARD_TERMS}
                           for item in plan["safeguards"]],
            "max_mean_delay_ms": known(500), "follow_up_ms": 1000, "draws": 8, "simulations": 10,
            "target_power": "0.8"})
        self.assertEqual(set(report["comparison"]), set(COMPARISON_TERMS))
        self.assertEqual(report["comparison_digest"], content_digest(report["comparison"]))

    def test_each_single_difference_excludes_a_supported_trial(self) -> None:
        digests = set()
        for name, plan in other_comparisons():
            with self.subTest(name):
                item = trial_of(plan)
                self.assertEqual(item["report"]["value"]["outcome"], "local_only")
                self.assertExcluded(item, "comparison_differs")
                digests.add(item["report"]["value"]["comparison_digest"])
        self.assertEqual(len(digests), len(list(other_comparisons())))

    def test_trial_with_own_free_choices_counts(self) -> None:
        item = trial_of(free_plan())
        self.assertEqual(item["report"]["value"]["outcome"], "local_only")

        report = self.report_with(item)

        self.assertEqual((report["outcome"], report["portability"]["rows"]), (
            "eligible_for_owner_review", [{
                "replication_id": "replication-2", "project_id": "project-2", "managed": True,
                "control_digest": sha("ordinary release elsewhere"), "state": "successful",
                "reasons": []}]))
        self.assertNotEqual(report["facts"]["subject"]["control_digest"],
                            sha("ordinary release elsewhere"))

    def test_reserve_of_the_subject_or_of_a_counted_trial_never_counts_again(self) -> None:
        self.assertExcluded(trial_of(edited_plan("holdout", "family", value="family-new")),
                            "holdout_used")
        plan = changed(replication_plan("3"), "holdout", "family", value="family-2")
        again = {**trial_of(plan), "replication_id": "replication-3"}
        for items in ((replication(), again), (again, replication())):
            report = self.report_with(*items)
            self.assertEqual([(row["state"], row["reasons"])
                              for row in report["portability"]["rows"]],
                             [("successful", []), ("excluded", ["holdout_used"])])
            self.assertEqual(report["adoption_scope"], "project")

    def test_reserve_of_an_earlier_trial_of_the_subject_never_counts(self) -> None:
        self.assertExcluded(trial_of(edited_plan("holdout", "family", value="family-tuned")),
                            "holdout_used", history=[
            earlier_trial(), earlier_trial(series_id="series-t", stage="calibration",
                                           treatment_factors=[], component="not_applicable",
                                           holdout_family="family-tuned",
                                           report_digest=sha("tuning"))])

    def test_families_of_the_history_are_sorted_and_named_once(self) -> None:
        request, _ = winning()
        request["history"] = [earlier_trial(series_id=f"series-{name}", report_digest=sha(name),
                                            holdout_family=f"family-{name}")
                              for name in ("z", "a")]
        request["history"].append({**request["history"][0], "report_digest": sha("again")})
        report = view(confirmed_events(request))
        self.assertEqual(report["facts"]["subject"]["earlier_families"], ["family-a", "family-z"])

    def test_used_reserve_of_a_report_contradicts_its_passed_gate(self) -> None:
        report = winning()[1]
        for value in (["family-new"], ["family-new", "family-old"]):
            facts = changed(report["facts"], "subject", "earlier_families", value=value)
            with self.subTest(value), self.assertRaisesRegex(ValueError, "holdout"):
                golden.validate_savings_view({**report, "facts": facts, **decision.decide(facts)})
        request, _ = winning()
        request["history"].append(earlier_trial(series_id="series-t", holdout_family="family-new",
                                                report_digest=sha("tuning")))
        used = view(request)
        self.assertGate(used, "holdout", "holdout_used")
        self.assertIs(golden.validate_savings_view(used), used)

    def test_adverse_trial_of_another_comparison_still_counts(self) -> None:
        def worse(request: Json) -> None:
            for row in request["outcomes"]["rows"]:
                if row["arm_id"] == CANDIDATE:
                    row["rework"] = known(3)

        item = trial_of(edited_plan("limits", "max_mean_delay_ms", value=known(999_999)), worse)
        report = self.report_with(item)
        self.assertEqual((report["portability"]["rows"][0]["state"],
                          report["portability"]["rows"][0]["reasons"]),
                         ("failed", ["safeguard_worse"]))
        self.assertEqual((report["outcome"], report["reasons"], report["export_allowed"],
                          report["export_blockers"]),
                         ("local_only", ["replication_failed"], False, ["replication-2"]))

    def test_trial_worse_only_by_a_soft_safeguard_counts_under_every_exclusion(self) -> None:
        def harmful(request: Json) -> None:
            request.update(with_harm(request, {CANDIDATE: [1]}))

        for name, plan in {
                "same comparison": replication_plan(),
                "other delay limit": edited_plan("limits", "max_mean_delay_ms", value=known(501)),
                "other safeguard": edited_plan("safeguards", 1, "margin", value="0.98"),
                "reserve of the subject": edited_plan("holdout", "family", value="family-new"),
                "reserve of the history": edited_plan("holdout", "family", value="family-tuned"),
                }.items():
            history = [earlier_trial(), earlier_trial(
                series_id="series-t", holdout_family="family-tuned", report_digest=sha("tuning"))]
            for others in ([], [replication("3")]):
                with self.subTest(name, others=len(others)):
                    item = trial_of(plan, harmful)
                    self.assertEqual(item["report"]["value"]["reasons"], ["safeguard_worse"])
                    self.assertEqual(item["report"]["value"]["failed_arms"], [])
                    report = self.report_with(item, *others, history=history)
                    row = report["portability"]["rows"][0]
                    self.assertEqual((row["state"], row["reasons"]),
                                     ("failed", ["safeguard_worse"]))
                    self.assertEqual((report["outcome"], report["reasons"],
                                      report["export_allowed"], report["export_blockers"]),
                                     ("local_only", ["replication_failed"], False,
                                      ["replication-2"]))

    def test_order_of_the_safeguards_gives_one_comparison(self) -> None:
        plan = make_plan()
        plan["safeguards"].reverse()
        report, expected = view(confirmed(make_request(plan))), winning()[1]
        for name in ("comparison", "comparison_digest"):
            self.assertEqual(report[name], expected[name])

    def test_another_spelling_of_an_equal_amount_is_refused(self) -> None:
        for path, value in ((("safeguards", 0, "margin"), "0.990"),
                            (("safeguards", 0, "confidence"), "19/20"),
                            (("statistics", "target_power"), "0.80"),
                            (("statistics", "draws"), 8.0)):
            with self.subTest(path):
                request, _ = winning()
                self.assertRefused(changed(request, "plan", *path, value=value))

    def test_trial_without_a_report_has_no_known_comparison(self) -> None:
        for change, control in (({}, winning()[1]["facts"]["subject"]["control_digest"]),
                                ({"plan": unknown("running")}, None)):
            report = self.report_with(replication(reason="running", **change))
            row = report["facts"]["replications"][0]
            self.assertEqual((row["comparison_digest"], row["control_digest"],
                              row["earlier_families"]), (None, control, None))
            self.assertEqual(report["portability"]["rows"][0]["reasons"], ["running"])

    def test_report_without_its_plan_names_its_comparison_and_control(self) -> None:
        report = self.report_with(replication(plan=unknown("unavailable")))
        row, subject = report["facts"]["replications"][0], report["facts"]["subject"]
        self.assertEqual((row["comparison_digest"], row["control_digest"], row["holdout_family"]),
                         (subject["comparison_digest"], subject["control_digest"], None))
        self.assertEqual(report["portability"]["rows"][0]["reasons"],
                         ["cells_unsupported", "stage_not_replication"])

    def test_finished_report_with_other_terms_is_refused(self) -> None:
        report = winning()[1]
        golden.validate_savings_view(resealed(report, "comparison", "look", value="single"))
        safeguards = report["comparison"]["safeguards"]
        for path, value in (
                (("basis",), "tokens"), (("unit",), "tok"), (("look",), "repeated"),
                (("draws",), 9), (("simulations",), 11), (("target_power",), "0.7"),
                (("target_power",), "0.80"), (("max_mean_delay_ms",), known(501)),
                (("max_mean_delay_ms",), unknown("not_set")), (("follow_up_ms",), 0),
                (("safeguards",), safeguards[:1]), (("safeguards",), safeguards[::-1]),
                (("safeguards",), []), (("safeguards", 0, "safeguard_id"), "safeguard-0"),
                (("safeguards", 0, "claim"), "comparative"),
                (("safeguards", 0, "margin"), "0.98"), (("safeguards", 0, "margin"), "0.990"),
                (("safeguards", 0, "confidence"), "0.9"),
                (("safeguards", 0, "minimum_units"), 5), (("safeguards", 0, "hard"), 1),
                (("safeguards", 0, "look"), "repeated"),
                (("safeguards", 0, "follow_up_ms"), True)):
            with self.subTest(path, value=value), self.assertRaises(ValueError):
                golden.validate_savings_view(resealed(report, "comparison", *path, value=value))

    def test_digest_that_does_not_name_the_shown_comparison_is_refused(self) -> None:
        report = winning()[1]
        for paths in ((("comparison_digest",),), (("facts", "subject", "comparison_digest"),),
                      (("comparison_digest",), ("facts", "subject", "comparison_digest"))):
            other = report
            for path in paths:
                other = changed(other, *path, value=sha("other"))
            with self.subTest(paths), self.assertRaises(ValueError):
                golden.validate_savings_view({**other, **decision.decide(other["facts"])})

    def test_report_that_contradicts_the_frozen_terms_of_its_plan_is_refused(self) -> None:
        item = replication()
        report = resealed(item["report"]["value"], "comparison", "safeguards", 1, "hard",
                          value=True)
        subject = item["report"]["value"]
        forged = {"terms": report}
        for name, value in (("holdout_family", "family-9"), ("control_digest", sha("other")),
                            ("cells", [sha("other cell")])):
            forged[name] = changed(subject, "facts", "subject", name, value=value)
        for name, value in forged.items():
            with self.subTest(name):
                golden.validate_savings_view(value)
                request, _ = winning()
                request["replications"] = [{**item, "report": known(value)}]
                self.assertRefused(request, "a replication contradicts its plan")

    def test_series_without_a_known_cost_still_shows_its_comparison(self) -> None:
        plan, expected = make_plan("calibration"), winning()[1]
        plan["statistics"]["calibration_digest"] = None
        request = make_request(plan, lambda row: 9)
        report = view(request, refusing(request["ledger_input"]["expenses"][0]))
        self.assertIsNone(report["planning"]["sizing"]["simulated"])
        self.assertEqual(report["comparison_digest"], expected["comparison_digest"])
        self.assertIs(golden.validate_savings_view(report), report)


class ChannelTest(ViewCase):
    def test_channel_equals_a_direct_call(self) -> None:
        request, report = winning()

        expected = decision.check_channel(request["channel"], CUTOFF, True)
        self.assertEqual(report["facts"]["channel_qualified"], expected.pop("channel_qualified"))
        self.assertEqual(report["channel"], expected)
        self.assertEqual(report["channel"]["qualification_digest"],
                         known(content_digest(statement())))

    def test_other_signer_or_validity_changes_both_digests(self) -> None:
        _, report = winning()
        digests = {(report["channel"]["qualification_digest"]["value"], report["input_digest"])}
        for change in ({"signer": "signer-2"}, {"valid_until": "2030-07-01T00:00:00Z"},
                       {"channel_protocol": "channel-2"}):
            request = {**make_request(), "channel": known(statement(**change))}
            found = view(request)
            digests.add((found["channel"]["qualification_digest"]["value"], found["input_digest"]))

        self.assertEqual([len({pair[index] for pair in digests}) for index in (0, 1)], [4, 4])

    def test_unqualified_channel_closes_only_the_export(self) -> None:
        request, _ = winning()
        for name, channel, verify, reason in (
                ("absent", unknown("not_attempted"), accept, "channel_not_attempted"),
                ("unverified", known(statement()), refusing(statement()), "channel_unverified"),
                ("expired", known(statement(valid_until=CUTOFF)), accept, "channel_expired")):
            with self.subTest(name):
                report = view(confirmed_events({**request, "channel": channel}), verify)

                self.assertEqual((report["outcome"], report["export_allowed"]),
                                 ("local_only", False))
                self.assertEqual(report["channel"]["reasons"], [reason])


class PurityTest(ViewCase):
    def shuffled(self, request: Json, source: random.Random) -> Json:
        """Change the order of every list without a meaning of order."""
        def mix(value: Any, name: str = "") -> Any:
            if isinstance(value, dict):
                keys = list(value)
                source.shuffle(keys)
                # A finished record and a signed statement are opaque and keep their bytes.
                return {key: value[key] if key in ("record", "comparison", "channel", "report")
                        else mix(value[key], key) for key in keys}
            if isinstance(value, list):
                items = [mix(item) for item in value]
                if name not in plans.ORDERED:
                    source.shuffle(items)
                return items
            return value

        return mix(request)

    def test_order_of_the_input_changes_no_byte(self) -> None:
        plan = make_plan()
        plan["controls"][0]["fault_detected"] = known(False)
        request = make_request(plan, repeats=[repeat_request(plan)])
        request["repeats"].append(repeat_request(plan, requested_at="2030-01-04T00:00:00Z"))
        request["replications"] = [replication(), replication("3", reason="running")]
        request["exposure"].pop()
        request["outcomes"]["rows"].pop()
        expected = canonical(view(request))

        for seed in range(4):
            with self.subTest(seed):
                mixed = self.shuffled(request, random.Random(seed))
                self.assertEqual(canonical(view(mixed)), expected)
        self.assertEqual(canonical(view(request)), expected)

    def test_observation_time_is_no_part_of_the_result(self) -> None:
        request = make_request()
        disputed = copy.deepcopy(request["ledger_input"]["expenses"][0])
        disputed["costs"][0]["value"] = "77"
        request["ledger_input"]["expenses"].append(disputed)
        moved = copy.deepcopy(request)
        for name in ("expenses", "decisions"):
            for item in moved["ledger_input"][name]:
                item["observed_at"] = "2030-01-06T07:08:09Z"

        first, second = view(request), view(moved)

        self.assertEqual(canonical(first), canonical(second))
        self.assertEqual(len(first["ledger"]["conflicts"][0]["claims"]), 2)
        self.assertNotIn(b"observed_at", canonical(first))

    def test_record_that_moves_behind_the_cutoff_is_another_input(self) -> None:
        request = make_request()
        late = copy.deepcopy(request)
        late["ledger_input"]["decisions"][0]["observed_at"] = AFTER

        self.assertNotEqual(view(request)["input_digest"], view(late)["input_digest"])

    def test_digest_keeps_of_a_time_only_what_decides(self) -> None:
        request = make_request()
        digests = {}
        for name, observed in (("early", EARLY), ("in time", "2030-01-08T23:59:59Z"),
                               ("no follow-up", FOLLOW_UP), ("cutoff", CUTOFF), ("late", AFTER)):
            value = copy.deepcopy(request)
            value["ledger_input"]["decisions"][0]["observed_at"] = observed
            digests[name] = input_digest(value)

        self.assertEqual(digests["early"], digests["in time"])
        self.assertEqual(digests["no follow-up"], digests["cutoff"])
        self.assertEqual(len(set(digests.values())), 3)

    def test_every_part_of_the_request_except_the_recomputation_changes_the_digest(self) -> None:
        request, report = winning()
        changes: dict[str, Json] = {
            "exposure": changed(request, "exposure", 0, "cache", value=known("repeated")),
            "outcomes": changed(request, "outcomes", "rows", 0, "rework", value=known(1)),
            "ledger_input": changed(request, "ledger_input", "expenses", 0, "category",
                                    value="other"),
            "history": {**request, "history": []}, "realized": {**request, "realized": []},
            "replications": {**request, "replications": [replication()]},
            "coverage": changed(request, "coverage", "comparisons", 0, "comparison", "baseline",
                                value=None),
            "audit": changed(request, "audit", "missed", value=known(0)),
            "repeats": {**request, "repeats": [repeat_request(request["plan"],
                                                              cause="internal")]}}
        records = request["coverage"]["records"]
        number, unused = next((number, item) for number, item in enumerate(records)
                              if item["assignment_id"] == row_of(request, SHADOW)["assignment_id"])
        changes["record"] = changed(request, "coverage", "records", number, "record",
                                    value=covers.sealed({**unused["record"], "revision": 2}))
        digests = {name: view(value)["input_digest"] for name, value in changes.items()}

        self.assertEqual(len({*digests.values(), report["input_digest"]}), len(changes) + 1)
        without = {**request, "recomputation": unknown("not_supplied")}
        self.assertEqual(view(without)["input_digest"], report["input_digest"])

    def test_view_changes_no_input_and_shares_no_part_with_it(self) -> None:
        request, _ = winning()
        request["replications"] = [replication()]
        before = canonical(request)

        def greedy(record: Json) -> bool:
            for value in record.values():
                if isinstance(value, (dict, list)):
                    value.clear()
            record.clear()
            return True

        report = view(request, greedy)

        self.assertEqual(canonical(request), before)
        self.assertEqual(shapes.containers(report) & shapes.containers(request), set())
        self.assertEqual(canonical(view(request)), canonical(report))

    def test_only_the_answer_true_verifies(self) -> None:
        request, _ = winning()
        for answer in (1, "yes", None, [1]):
            with self.subTest(answer=answer):
                report = view(request, lambda record, answer=answer: answer)

                self.assertEqual(report["outcome"], "inconclusive")
                self.assertEqual(report["denominators"]["accepted"], 0)
                self.assertIn("channel_unverified", report["channel"]["reasons"])

    def test_exception_of_the_verifier_ends_the_call(self) -> None:
        def broken(record: Json) -> bool:
            raise OSError("unavailable")

        with self.assertRaises(OSError):
            view(make_request(), broken)

    def test_view_opens_no_file_and_uses_no_clock_or_network(self) -> None:
        request, expected = winning()
        denied = mock.Mock(side_effect=AssertionError("not allowed"))

        with mock.patch.object(builtins, "open", denied), \
                mock.patch.object(socket, "socket", denied), \
                mock.patch("time.time", denied), mock.patch("os.open", denied):
            report = view(request)

        self.assertEqual(report, expected)

    def test_enabled_view_changes_no_input_file_and_no_existing_report(self) -> None:
        request, _ = winning()
        with tempfile.TemporaryDirectory() as directory:
            files = {name: Path(directory, f"{name}.json") for name in request}
            for name, path in files.items():
                path.write_bytes(canonical(request[name]))

            def digests() -> dict[str, str]:
                return {name: hashlib.sha256(path.read_bytes()).hexdigest()
                        for name, path in files.items()}

            before, disabled = digests(), golden_report()
            loaded = {name: json.loads(path.read_bytes()) for name, path in files.items()}
            report = view(loaded)

            self.assertEqual((digests(), golden_report()), (before, disabled))
            self.assertEqual(content_digest(disabled), PINNED_REPORT)
            self.assertEqual(report["outcome"], "local_only")


def troubled_request() -> Json:
    """Build a series of two cells with known costs and one trouble of almost every kind."""
    plan, table = mixed_plan()
    prices = {CONTROL: 10, SHADOW: 11, CANDIDATE: 6}
    stopped, idle = (row["assignment_id"] for row in protocol.build_register(plan)["rows"]
                     if (row["arm_id"], row["block_id"]) == (CANDIDATE, "block-4"))
    request = make_request(plan, lambda row: prices[row["arm_id"]], calibration=table,
                           stopped=lambda row: row["assignment_id"] in (stopped, idle))
    value, outcomes, exposure = (request[name] for name in ("ledger_input", "outcomes",
                                                            "exposure"))
    names = {arm: row_of(request, arm)["assignment_id"] for arm in ARMS}
    value["expenses"] = [item for item in value["expenses"] if item["expense_id"] != f"x-{idle}"]
    value["nonstarts"] = [{"assignment_id": idle, "evidence_digest": sha("nonstart"),
                           "observed_at": EARLY}]
    value["expenses"][0]["costs"].append(
        {"basis": "billed", "unit": "unit-1", "value": "3", "reason": None})
    value["expenses"].append(expense("x-setup", "2", None, purpose="one_time", allocations=known(
        [{"assignment_id": name, "share": "0.5"} for name in (names[CONTROL], names[CANDIDATE])])))
    value["measures"] = [
        {"measure_id": f"m-{name}", "assignment_id": name, "measure": "tokens", "unit": "token",
         "quantity": known("5"), "source_digest": sha("measure"), "observed_at": EARLY}
        for name in names.values()]
    outcomes["critical_failures"] = [{"event_id": "event-1", "assignment_id": names[SHADOW]}]
    for item in outcomes["events"]:
        if item["assignment_id"] == names[CANDIDATE]:
            item["events"] = known(1)
        elif (item["safeguard_id"], item["assignment_id"]) == ("safeguard-2", names[CONTROL]):
            item["events"] = unknown("timeout")
    rows = {item["assignment_id"]: item for item in outcomes["rows"]}
    rows[idle].update({name: known(0) for name in ("elapsed_ms", "required_approvals",
                                                   "detected_defects")}, started=known(False))
    rows[names[SHADOW]]["rework"] = unknown("timeout")
    outcomes["rows"].remove(rows[names[CONTROL]])
    for number, change in enumerate(({"cache": known("repeated")}, {"cache": unknown("lost")},
                                     {"reading_mode": known("ordinary")}, {"position": known(7)})):
        exposure[number].update(change)
    exposure[4]["assignment_id"] = "a-stranger"
    request["repeats"] = [repeat_request(plan, cause="internal")]
    return {**request, "channel": unknown("failed"), "realized": []}


def other_values(value: Any) -> list[Any]:
    """Return values of the same kind that differ from one leaf, or a list without its end."""
    if isinstance(value, list):
        return [value[:-1]] if value else []
    if isinstance(value, dict):
        return []
    if value is None or type(value) is bool:
        return ["other"] if value is None else [not value]
    if type(value) is int:
        return [value + 1, max(value - 1, 0)] if value else [1]
    if re.fullmatch("[0-9a-f]{64}", value):
        return [sha(value)]
    if re.fullmatch(r"-?[0-9.]+(/[0-9]+)?", value):
        return [item for item in ("0", "1", "1000") if item != value]
    if re.match(r"[0-9]{4}-", value):
        return ["2030-01-08T00:00:00Z"]
    return [f"{value}-other", SHADOW if value != SHADOW else CONTROL]


# Fields of a finished report that may change unnoticed. No other part shows what they say.
OPEN_FIELDS = (
    "channel.qualification_digest.value", "denominators.minimum_blocks.simple",
    "diagnostics.controls.controls.*.control_id", "diagnostics.exposure.*.position.value",
    "facts.replications.*.authority_digest", "facts.replications.*.earlier_families.*",
    "facts.replications.*.earlier_families[]", "facts.replications.*.evidence_ids.*",
    "facts.replications.*.evidence_ids[]", "facts.replications.*.holdout_family",
    "facts.subject.authority_digest", "facts.subject.control_digest",
    "facts.subject.earlier_families.*", "facts.subject.earlier_families[]",
    "facts.subject.holdout_family", "feedback.basis", "frozen_at", "frozen_digest",
    "feedback.level_costs.*.level", "feedback.level_costs[]", "feedback.unit", "input_digest",
    "plan_digest", "planning.calibration.gaps.*.value",
    "planning.sensitivity.cases.*.interval.value.upper", "planning.sizing.selection.budget",
    "planning.sizing.selection.sizes.*.cost",
    "planning.sizing.simulated.effect", "realized.effect_ids.*", "realized.effect_ids[]",
    "realized.expense_ids.*", "realized.expense_ids[]", "register_digest", "revision")

OPEN_TROUBLED_FIELDS = (
    "denominators.minimum_blocks.complex+simple", "diagnostics.exposure.*.cache.reason",
    "exclusions.*.reasons.*", "exclusions.*.reasons[]",
    "facts.critical_failures.*.event_id", "facts.evidence.missing_ids[]",
    "facts.subject.cells.*", "ledger.arms.*.one_time_expense_ids[]",
    "ledger.investment.costs.*.reasons.*", "ledger.investment.pilot_spend.*.reasons.*",
    *(f"safeguards.outcomes.arms.*.cells.*.rates.{name}.value" for name in (
        "confirmed_regressions", "defect_detection", "first_acceptance", "mean_elapsed_ms",
        "required_approvals", "rework", "unassisted_completion")))


# No field of the deliveries may change alone. The evidence of the series names each digest.
OPEN_DELIVERY_FIELDS: tuple[str, ...] = ()


class FinishedReportTest(ViewCase):
    def check(self, report: Any) -> Any:
        return golden.validate_savings_view(report)

    def assertInvalid(self, report: Any) -> None:
        with self.assertRaises(ValueError):
            self.check(report)

    def reports(self) -> Iterator[tuple[str, Json]]:
        for stage in ("confirmatory", "single_factor"):
            yield stage, winning(stage)[1]
        plan = make_plan()
        yield "repeat", view(make_request(plan, repeats=[repeat_request(plan)]))
        yield "refused repeat", view({**make_request(plan), "repeats": [
            repeat_request(plan, cause="internal")]})
        yield "no result", view(make_request(stopped=lambda row: True))
        base = make_request()
        yield "unknown costs", view(base, refusing(base["ledger_input"]["expenses"][0]))
        yield "nothing verified", view(base, lambda record: False)
        base["ledger_input"].update(expenses=[], decisions=[])
        for name, edits in (("complete deliveries", {}), ("incomplete delivery", {
                row_of(base, CANDIDATE)["assignment_id"]: with_disputed_response})):
            yield name, view(delivered(make_request(), edits))
        base.update(exposure=[], realized=[], history=[], channel=unknown("failed"),
                    outcomes={"rows": [], "deliveries": [], "events": [], "critical_failures": []},
                    coverage={"records": [], "comparisons": []})
        yield "no records", view(base)
        for critical in ARMS:
            yield f"replication {critical}", json.loads(_replicated("2", critical))["report"]

    def test_every_built_report_is_returned_unchanged(self) -> None:
        for name, report in self.reports():
            with self.subTest(name):
                before = canonical(report)

                self.assertIs(self.check(report), report)
                self.assertEqual(canonical(report), before)

    def test_value_that_is_no_report_is_refused(self) -> None:
        for value in (None, [], "report", 1, {}, {1: 2}, make_request(), shapes.nested()):
            with self.subTest(type(value).__name__):
                self.assertInvalid(value)

    def is_accepted(self, report: Any) -> bool:
        try:
            self.check(report)
        except ValueError:
            return False
        return True

    def test_unknown_missing_or_malformed_field_is_refused_everywhere(self) -> None:
        # These objects have IDs as keys, so another key is checked by its value.
        by_id = ("prices", "cells", "modes", "allocation", "units", "events", "archives", "value")
        report = json.loads(canonical(winning()[1]))
        # Equal ends of two paths have the same rule, so one of them is enough.
        paths = {tuple("*" if type(step) is int else step for step in path)[-2:]: path
                 for path in shapes.paths_of(report)}
        self.assertGreater(len(paths), 200)
        accepted = []
        strange = itertools.cycle([1.5, {"a"}, shapes.nested()])
        for path in paths.values():
            value = functools.reduce(lambda item, step: item[step], path, report)
            others = ["\ud800" if isinstance(value, str) else next(strange)]
            if isinstance(value, dict):
                named = bool(path) and path[-1] in by_id and "reason" not in value
                others.append({**value, "extra": 1.5 if named else 1})
                others += [{key: item for key, item in value.items() if key != name}
                           for name in list(value)[:1] if path[-1:] != ("archives",)]
            accepted += [(path, number) for number, other in enumerate(others)
                         if self.is_accepted(shapes.replaced(report, path, other))]
        self.assertEqual(accepted, [])

    def test_other_version_or_kind_is_refused(self) -> None:
        _, report = winning()
        for name, value in (("schema_version", 2), ("schema_version", True), ("kind", "observed")):
            with self.subTest(name, value=value):
                self.assertInvalid({**report, name: value})

    def test_changed_result_is_refused(self) -> None:
        _, report = winning()
        cases = {
            ("outcome",): "eligible_for_owner_review", ("reasons",): [],
            ("failed_arms",): [{"arm_id": CONTROL, "role": "control",
                                "reasons": ["critical_failure"]}],
            ("adoption_scope",): "project", ("component",): "supported",
            ("portability", "state"): "successful", ("export_allowed",): False,
            ("export_blockers",): ["replication-2"], ("broad_claim",): "withheld",
            ("stage",): "replication", ("project_id",): "project-9", ("series_id",): "series-9",
            ("basis",): "basis-9", ("unit",): "unit-9", ("cutoff",): EARLY}
        for path, value in cases.items():
            with self.subTest(path):
                self.assertInvalid(changed(report, *path, value=value))

    def test_changed_number_is_refused(self) -> None:
        _, report = winning()
        cases = {
            ("estimate", "interval", "value", "lower"): "3.9",
            ("estimate", "savings", "value"): "5", ("estimate", "prices", CONTROL, "value"): "11",
            ("estimate", "cells", "simple", "savings", "value"): "5",
            ("planning", "threshold", "h", "value"): "0.4",
            ("planning", "threshold", "net", "value"): "1000",
            ("planning", "threshold", "noise", "value"): "0.01",
            ("planning", "threshold", "break_even_volume", "value"): 1,
            ("planning", "threshold", "investment", "value"): "0",
            ("planning", "calibration", "noise", "value"): "0.01",
            ("planning", "sensitivity", "cases", 0, "threshold", "h", "value"): "0.1",
            ("planning", "sensitivity", "base", "savings", "value"): "9",
            ("realized", "net", "value"): "4", ("realized", "charged", "value"): "1",
            ("denominators", "accepted"): 17, ("denominators", "independent_blocks"): 7,
            ("denominators", "blocks", 0, "rows", 0, "cost", "value"): "1",
            ("populations", "primary", "arms", 0, "cost", "value"): "1",
            ("populations", "primary", "arms", 0, "assigned"): 7,
            ("ledger", "arms", 0, "accepted"): 5,
            ("facts", "accepted", 0, "count"): 5}
        for path, value in cases.items():
            with self.subTest(path):
                self.assertInvalid(changed(report, *path, value=value))

    def test_lower_bound_above_the_upper_one_is_refused(self) -> None:
        _, report = winning()
        upper = Fraction(report["estimate"]["interval"]["value"]["upper"])
        self.assertInvalid(changed(report, "estimate", "interval", "value", "lower",
                                   value=statistics.amount_text(upper + 1)))

    def test_changed_fact_is_refused_also_with_its_own_verdict(self) -> None:
        # The verdict fits the changed facts, but the facts no longer fit the other parts.
        request = make_request(costs=lambda row: 10)
        report = view(request)
        self.assertIn("savings_not_above_threshold", report["reasons"])
        passed = {"passed": True, "reasons": []}
        failed = {name: gate for name, gate in report["facts"]["gates"].items()
                  if not gate["passed"]}
        self.assertLessEqual({"threshold", "sensitivity", "recomputation"}, set(failed))
        for name in failed:
            with self.subTest(name):
                facts = changed(report["facts"], "gates", name, value=passed)
                self.assertInvalid({**report, "facts": facts, **decision.decide(facts)})
        for name, facts in {
                "missing gate": plans.without(report["facts"], ("gates", "order")),
                "channel": {**report["facts"], "channel_qualified": False},
                "losing cells": {**report["facts"], "losing_cells": []},
                "sign": {**report["facts"],
                         "sign_reversed": not report["facts"]["sign_reversed"]},
                "evidence": changed(report["facts"], "evidence", "complete",
                                    value=False)}.items():
            with self.subTest(name):
                self.assertInvalid({**report, "facts": facts, **decision.decide(facts)})

    def assertTampered(self, report: Json, changes: Mapping[tuple[Any, ...], Any]) -> None:
        """Require that one relation refuses values that fit each other everywhere else."""
        for path, value in changes.items():
            report = changed(report, *path, value=value)
        self.assertInvalid({**report, **decision.decide(report["facts"])})

    def test_each_relation_between_two_parts_is_checked(self) -> None:
        _, report = winning()
        sensitivity = ("planning", "sensitivity")
        cases = report["planning"]["sensitivity"]["cases"]
        interval = {**report["estimate"]["interval"]["value"], "upper": "0"}
        exposure = report["diagnostics"]["exposure"][0]
        tampered: Json = {
            "basis of the realized net": {("realized", "basis"): "basis-9"},
            "incomplete ledger": {("ledger", "complete"): False},
            "undefined draw": {("estimate", "undefined_draws"): 1},
            "bounds": {("estimate", "interval", "value"): interval,
                       (*sensitivity, "base", "interval", "value"): interval},
            "exposure": {("diagnostics", "exposure", 0): {
                **exposure, "reasons": ["exposure_missing"]}},
            "difference": {("diagnostics", "recomputation", "differences"): ["net"]},
            "adverse case": {(*sensitivity, "cases"): cases[:-1]},
            "losing cells": {(*sensitivity, "losing_cells"): ["simple"],
                             (*sensitivity, "broad_claim"): "withheld",
                             ("facts", "losing_cells"): ["simple"]},
            "broad claim": {(*sensitivity, "broad_claim"): "withheld"}}
        for name, changes in tampered.items():
            with self.subTest(name):
                self.assertTampered(report, changes)

    def test_ledger_without_a_total_of_the_basis_is_refused(self) -> None:
        _, report = winning()
        places = [("investment", "costs"), ("investment", "pilot_spend"),
                  *(("arms", number, name) for number in range(3)
                    for name in ("prices", "full_prices"))]
        for place in places:
            for path, value in (((), []), ((0, "basis"), "basis-9"), ((0, "unit"), "unit-9"),
                                ((0, "total"), None), ((0, "reasons"), ["price_unverified"])):
                with self.subTest(place, path=path):
                    self.assertInvalid(changed(report, "ledger", *place, *path, value=value))

    def test_relations_hold_also_without_known_costs(self) -> None:
        request = make_request()
        report = view(request, refusing(request["ledger_input"]["expenses"][0]))
        for name, changes in {
                "control": {("populations", "control"): SHADOW},
                "noise": {("planning", "calibration"): None}}.items():
            with self.subTest(name):
                self.assertTampered(report, changes)

    def test_changed_archive_is_refused(self) -> None:
        _, report = winning()
        for path in (("estimate", "archive"), ("planning", "calibration", "archive"),
                     ("planning", "sensitivity", "archives", "noise")):
            with self.subTest(path):
                index = functools.reduce(lambda item, step: item[step], path, report)[
                    "indices"][0][0][0]
                self.assertInvalid(changed(report, *path, "indices", 0, 0, 0,
                                           value=(index + 1) % 6))

    def test_gate_that_contradicts_its_own_rows_is_refused(self) -> None:
        passed = {"passed": True, "reasons": []}

        def edited(name: str, edit: Callable[[Json], Any], *places: tuple[Any, ...]) -> None:
            request = make_request()
            edit(request)
            request["register_digest"] = content_digest(protocol.build_register(request["plan"]))
            report = view(request)
            self.check(report)
            self.assertFalse(report["facts"]["gates"][name]["passed"])
            with self.subTest(name):
                self.assertTampered(report, {("facts", "gates", name): passed,
                                             **dict.fromkeys(places, passed)})

        def unknown_harm(request: Json) -> None:
            name = row_of(request, CANDIDATE)["assignment_id"]
            for item in request["outcomes"]["events"]:
                if (item["safeguard_id"], item["assignment_id"]) == ("safeguard-2", name):
                    item["events"] = unknown("timeout")

        def worse(request: Json) -> None:
            next(item for item in request["outcomes"]["rows"]
                 if item["arm_id"] == CANDIDATE)["rework"] = known(3)

        def small(request: Json) -> None:
            for number, size in enumerate(request["plan"]["statistics"]["sizes"]):
                size["allocation"] = {"simple": 7 + number}

        def missed(request: Json) -> None:
            request["plan"]["controls"][0]["fault_detected"] = known(False)

        def cached(request: Json) -> None:
            request["exposure"][0]["cache"] = known("repeated")

        edited("precision", unknown_harm, ("planning", "precision", "gate"),
               ("planning", "precision", "safeguards", 1, "gate"))
        edited("safeguards", worse, ("safeguards", "comparison", "gate"))
        edited("sizing", small, ("planning", "sizing", "gate"))
        edited("controls", missed, ("diagnostics", "controls", "gate"))
        edited("exposure", cached)

    def test_unknown_harm_and_its_flag_belong_together(self) -> None:
        request = make_request()
        for item in request["outcomes"]["events"]:
            if (item["safeguard_id"], item["assignment_id"]) == (
                    "safeguard-1", row_of(request, SHADOW)["assignment_id"]):
                item["events"] = unknown("timeout")
        report = view(request)
        self.check(report)
        complete = {("facts", "evidence", "complete"): True}
        for name, changes in {
                "without a flag": {("diagnostics", "evidence_flags"): [], **complete},
                "without a row": {("diagnostics", "unknown_harm"): []},
                "other arm": {("diagnostics", "unknown_harm", 0, "arm_id"): "arm-x"},
                "known arm": {("diagnostics", "unknown_harm", 0, "arm_id"): CANDIDATE}}.items():
            with self.subTest(name):
                self.assertTampered(report, changes)

    def unnoticed(self, report: Json) -> set[str]:
        """Change a leaf of every place in turn and name the places where a change is accepted."""
        self.check(report)
        accepted, seen = set(), set()
        for path in shapes.paths_of(report):
            name = ".".join("*" if type(step) is int else step for step in path)
            value = functools.reduce(lambda item, step: item[step], path, report)
            # Every adverse case and the harm of every safeguard have rules of their own.
            is_own = "cases" in path or path[:2] == ("safeguards", "harm")
            place = name, type(value), path[3:4] if is_own else ()
            if "indices" in path or place in seen:
                continue
            seen.add(place)
            for other in other_values(value):
                if self.is_accepted(shapes.replaced(report, path, other)):
                    accepted.add(name + ("[]" if isinstance(value, list) else ""))
        return accepted

    def test_every_changed_leaf_is_refused_or_named_as_open(self) -> None:
        request, _ = winning()
        request["replications"] = [replication()]
        report = view(confirmed_events(request))
        self.assertEqual(report["outcome"], "eligible_for_owner_review")

        self.assertEqual(sorted(self.unnoticed(report)), sorted(OPEN_FIELDS))

    def assertContradicts(self, report: Json, cases: Mapping[str, Json]) -> None:
        """Require the named relation to refuse each set of changes."""
        for message, changes in cases.items():
            with self.subTest(message):
                value = report
                for path, new in changes.items():
                    value = changed(value, *path, value=new)
                with self.assertRaisesRegex(ValueError, f"^{message}$"):
                    self.check({**value, **decision.decide(value["facts"])})

    def test_contradiction_between_two_rows_or_sums_is_refused(self) -> None:
        _, report = winning()
        rows, arms = report["ledger"]["rows"], report["ledger"]["arms"]
        first, comparison = rows[0]["assignment_id"], report["safeguards"]["comparison"]
        pair = report["safeguards"]["obligations"]["pairs"][0]
        rejected = {**rows[0]["decisions"]["technical"], "state": "rejected"}
        level = report["feedback"]["level_costs"][0]
        rates = "safeguards", "outcomes", "arms", 0, "cells", 0, "rates"
        self.assertEqual(comparison["follow_up_end"], known(FOLLOW_UP))
        self.assertContradicts(report, {
            "a repeated arm": {("facts", "accepted"): report["facts"]["accepted"][::-1]},
            "the compared arms have other roles": {("populations", "control"): SHADOW},
            "a follow-up without its end": {
                ("safeguards", part, "follow_up_end"): known(AFTER)
                for part in ("outcomes", "comparison")},
            "an accepted result without its proof": {("exclusions",): [
                {"kind": "coverage", "id": first, "reasons": ["revision_unknown"]}]},
            "a loss without its harm": {("facts", "hard_losses"): [
                {"arm_id": CANDIDATE, "role": "candidate", "safeguard_id": "safeguard-1"}]},
            "an acceptance contradicts its decisions": {
                ("ledger", "rows", 0, "decisions", "technical"): rejected},
            "a cost state contradicts its costs": {
                ("ledger", "rows", 0, "cost_state"): "verified_zero"},
            "a known cost without an expense": {("ledger", "rows", 0, "expense_ids"): []},
            "a repeated assignment": {("ledger", "rows"): rows[::-1]},
            "a complete ledger with open items": {("ledger", "gaps"): [
                {"kind": "amount_unknown", "ids": ["x-1"]}]},
            "an expense with two purposes": {
                ("ledger", "arms", 0, "one_time_expense_ids"): arms[0]["expense_ids"]},
            "the investment contradicts the prices": {
                ("ledger", "investment", "costs", 0, name): "5"
                for name in ("known_amount", "total")},
            "the spend contradicts the costs": {
                ("ledger", "investment", "pilot_spend", 0, name): "999"
                for name in ("known_amount", "total")},
            "an exclusion with another reason": {("exclusions",): [
                {"kind": "assignment", "id": "a-stranger", "reasons": ["not_known"]}]},
            "a rate has another reason": {(*rates, "rework"): unknown("no_seeded_defects")},
            "a rate without its cells": {
                (*rates, "defect_detection"): unknown("no_seeded_defects")},
            "the blocks differ from an arm": {
                ("denominators", "blocks", 0, "rows", 0, "accepted"): 0},
            "the costs of an arm differ": {
                ("denominators", "blocks", 0, "rows", 0, "cost", "value"): "1"},
            "the tasks differ": {
                ("populations", "tasks"): report["populations"]["tasks"][::-1]},
            "the blocks have other tasks": {
                ("populations", "blocks", 0, "task_ids"): ["task-other"]},
            "a pair has other arms": {("safeguards", "obligations", "pairs", 0): {
                **pair, "control_id": pair["candidate_id"], "candidate_id": pair["control_id"]}},
            "a pair contradicts the accepted results": {
                ("safeguards", "obligations", "pairs", 0, "state"): "not_compared"},
            "a gate contradicts the pairs": {("safeguards", "obligations", "gate"): {
                "passed": False, "reasons": ["comparison_missing"]}},
            "an exposure contradicts its reasons": {
                ("diagnostics", "exposure", 0, "reasons"): ["exposure_unknown"]},
            "a gate contradicts the reading modes": {
                ("diagnostics", "reading_modes", "modes", SHADOW): "ordinary"},
            "a part is larger than its whole": {("feedback", "audit_miss_rate"): {
                **known("2"), "numerator": 40, "denominator": 20}},
            "a repeated level": {("feedback", "level_costs"): [level, level]},
            "a net has no amount": {("realized", "credited"): unknown("not_measured")}})
        troubled = view(troubled_request())
        self.assertContradicts(troubled, {
            "a measure is missing": {("ledger", "rows", 0, "measures"): []},
            "a withheld net has IDs": {("realized", "effect_ids"): ["effect-1"]}})
        # Only a stage with free roles lets the verdict accept a loss of another arm.
        self.assertContradicts(winning("single_factor")[1], {
            "a loss of an unknown arm": {("facts", "critical_failures"): [
                {"arm_id": "arm-x", "role": "candidate", "event_id": "event-1"}]}})

    def test_contradiction_between_the_results_is_refused(self) -> None:
        def resealed(archive: Json, **changes: Any) -> Json:
            value = {**archive, **changes}
            del value["digest"]
            return {**value, "digest": content_digest(value)}

        _, report = winning()
        shown, interval = report["planning"], report["estimate"]["archive"]
        adverse, cases = ("planning", "sensitivity"), shown["sensitivity"]["cases"]
        noise, drawn = (shown["calibration"]["archive"],
                        shown["sizing"]["simulated"]["archive"])
        other = [{**interval["strata"][0], "stratum_id": "other"}]

        def both(name: str, archive: Json) -> Json:
            place = ("estimate",) if name == "interval" else ("planning", "calibration")
            return {(*place, "archive"): archive, (*adverse, "archives", name): archive}

        failed = {"passed": False, "reasons": ["sensitivity_failed"]}
        selection = ("planning", "sizing", "selection", "sizes")
        self.assertEqual([case["kind"] for case in cases], list(planning.ADVERSE_KINDS))
        self.assertContradicts(report, {
            "an estimate without its draws": {
                ("estimate", "archive"): None, (*adverse, "archives"): {}},
            "the lower bound is above the upper one": {
                ("estimate", "interval", "value", "upper"): "0"},
            "the adverse cases have other draws": {(*adverse, "archives"): {}},
            "an archive has other draws": both("noise", resealed(noise, seed=noise["seed"] + 1)),
            "an archive of another use": both("interval", resealed(interval, stream="noise")),
            "an archive has other blocks": both("interval", resealed(interval, strata=other)),
            "the sizing has other blocks": {("planning", "sizing", "simulated", "archive"):
                                            resealed(drawn, strata=other)},
            "the noise contradicts its gate": {("planning", "calibration", "gate"): {
                "passed": False, "reasons": ["stratum_undersized"]}},
            "known costs without a calibration": {("planning", "calibration"): None},
            "the sizes differ": {selection: shown["sizing"]["selection"]["sizes"][:-1]},
            "a noise in spite of an undefined draw": {
                (*adverse, "cases", 2, "undefined_noise_draws"): 1},
            "the adverse cases contradict their gate": {(*adverse, "gate"): failed},
            "the losing cells differ": {(*adverse, "losing_cells"): ["simple"]},
            "an adverse case changes more than its value": {
                (*adverse, "cases", 0, "interval", "value", "upper"): "1000"},
            "a reversal contradicts the savings": {(*adverse, "cases", 0, "sign_reversed"): True}})
        request = make_request()
        unpriced = view(request, refusing(request["ledger_input"]["expenses"][0]))
        self.assertContradicts(unpriced, {
            "an estimate in spite of an unknown cost": {("estimate", "independent_blocks"): 99},
            "adverse cases without a table": {(*adverse, "cases"): cases}})
        plan = make_plan("calibration")
        plan["statistics"]["calibration_digest"] = None
        request = make_request(plan, lambda row: 9)
        undrawn = view(request, refusing(request["ledger_input"]["expenses"][0]))
        self.assertContradicts(undrawn, {
            "a sizing without its draws": {
                ("planning", "sizing", "selection"): shown["sizing"]["selection"]},
            "a sizing in spite of an unknown cost": {
                ("planning", "sizing", "gate"): {"passed": True, "reasons": []}}})

    def test_every_changed_leaf_of_a_troubled_report_is_refused_or_named_as_open(self) -> None:
        accepted = self.unnoticed(view(troubled_request()))

        self.assertEqual(sorted(accepted - set(OPEN_FIELDS)), sorted(OPEN_TROUBLED_FIELDS))

    def delivered_report(self) -> Json:
        """Report deliveries of which one has a gap and one result has none."""
        request, _ = winning()
        rows = sorted(row["assignment_id"] for row in planned_rows(request))
        return view(delivered(request, {rows[0]: with_disputed_response}, rows[:-1]))

    def test_report_that_hides_a_gap_of_a_delivery_is_refused(self) -> None:
        report = self.delivered_report()
        found, flags = report["deliveries"], report["diagnostics"]["evidence_flags"]
        self.assertEqual(flags, ["delivery_incomplete", "delivery_missing"])
        sets, strata = found["sets"], found["strata"]
        index = next(number for number, row in enumerate(sets) if not row["complete"])
        place = next(number for number, row in enumerate(strata) if row["incomplete"])
        root, gap = ("deliveries", "sets", index), sets[index]["flags"]
        names = report["ledger"]["rows"][-1]["assignment_id"]
        flagged = ("diagnostics", "evidence_flags")
        differs = "the deliveries contradict their sets"
        for name, message, changes in (
                ("no flags in the set", "a delivery contradicts its flags", {
                    (*root, "flags"): []}),
                ("complete set", "a flag contradicts the records", {(*root, "complete"): True}),
                ("complete set without its evidence flag", "a delivery contradicts its flags", {
                    (*root, "complete"): True, flagged: ["delivery_missing"]}),
                ("clean set", "a flag contradicts the records", {
                    (*root, "flags"): [], (*root, "complete"): True}),
                ("one flag less", differs, {(*root, "flags"): gap[1:]}),
                ("flags in another order", "a delivery contradicts its flags", {
                    (*root, "flags"): gap[::-1]}),
                ("no evidence flag", "a flag contradicts the records", {
                    flagged: ["delivery_missing"]}),
                ("no missing flag", "a flag contradicts the records", {
                    flagged: ["delivery_incomplete"]}),
                ("clean stratum", differs, {
                    ("deliveries", "strata", place): {**strata[place], "incomplete": 0,
                                                      "flags": []}}),
                ("no stratum", differs, {("deliveries", "strata"): strata[1:]}),
                ("no missing assignment", "a flag contradicts the records", {
                    ("deliveries", "missing", "assignment_ids"): []}),
                ("other missing assignment", differs, {
                    ("deliveries", "missing", "assignment_ids"): [
                        report["ledger"]["rows"][0]["assignment_id"]]}),
                ("set removed", differs, {
                    ("deliveries", "sets"): [row for row in sets if row is not sets[index]],
                    flagged: ["delivery_missing"]}),
                ("set removed beside its flag", "a flag contradicts the records", {
                    ("deliveries", "sets"): [row for row in sets if row is not sets[index]]}),
                ("set twice", "a repeated delivery", {("deliveries", "sets"): [sets[0], *sets]}),
                ("other order", "a repeated delivery", {("deliveries", "sets"): sets[::-1]}),
                ("other task", "a delivery has another assignment", {
                    (*root, "task_id"): "task-9"}),
                ("unknown assignment", "a delivery has another assignment", {
                    (*root, "assignment_ids"): ["a-stranger"]}),
                ("assignment without its cost", "a delivery has another assignment", {
                    (*root, "assignment_ids"): [names]}),
                ("no expense", differs, {(*root, "expense_ids"): []}),
                ("expense outside the ledger", "a delivery has another expense", {
                    (*root, "expense_ids"): [*sets[index]["expense_ids"], "x-" + "f" * 32]}),
                ("expense of another kind", "a delivery has another expense", {
                    (*root, "expense_ids"): [*sets[index]["expense_ids"], "x-pilot"]})):
            with self.subTest(name):
                value = report
                for path, new in changes.items():
                    value = changed(value, *path, value=new)
                with self.assertRaisesRegex(ValueError, f"^{message}$"):
                    self.check(value)

    def test_expense_of_another_assignment_of_the_task_is_refused(self) -> None:
        request = delivered(winning()[0])
        report = view(request)
        sets = report["deliveries"]["sets"]
        first, second = [number for number, row in enumerate(sets)
                         if row["task_id"] == sets[0]["task_id"]][:2]
        value = changed(report, "deliveries", "sets", first, "assignment_ids",
                        value=sets[second]["assignment_ids"])
        value = changed(value, "deliveries", "sets", second, "assignment_ids",
                        value=sets[first]["assignment_ids"])
        with self.assertRaisesRegex(ValueError, "^a delivery has another assignment$"):
            self.check(value)

    def test_flag_that_no_delivery_has_is_refused(self) -> None:
        request, _ = winning()
        name = row_of(request, SHADOW)["assignment_id"]
        text = canonical(view(delivered(request, {name: without_lint})))
        self.assertEqual(text.count(b'"lint_unknown"'), 2)
        self.check(json.loads(text.replace(b'"lint_unknown"', b'"lint_unstable"')))
        self.assertInvalid(json.loads(text.replace(b'"lint_unknown"', b'"lint_other"')))

    def test_one_time_cost_of_a_delivery_belongs_to_an_arm_of_it(self) -> None:
        request, _ = winning()
        given = delivered(request)
        row, other = (set_of(given, row_of(request, arm)["assignment_id"])
                      for arm in (SHADOW, CONTROL))
        envelope_row = row_of(request, SHADOW)

        def setup(envelope: Json) -> None:
            envelope["responses"].append({**envelope["responses"][0], "response_id": "setup"})

        found = delivery_set(envelope_row, "0", setup)
        row.update(set_row(found, row["assignment_ids"]))
        name = next(item["expense_id"] for item in found["expenses"]
                    if item["reference"]["response_id"] == "setup")
        next(item for item in row["expenses"] if item["expense_id"] == name)[
            "purpose"] = "one_time"
        report = view(given)
        sets = report["deliveries"]["sets"]
        first, second = (next(number for number, item in enumerate(sets) if item["input_digest"]
                              == value["set"]["input_digest"]) for value in (row, other))
        self.assertIn(name, sets[first]["expense_ids"])
        moved = changed(report, "deliveries", "sets", first, "expense_ids", value=[
            item for item in sets[first]["expense_ids"] if item != name])
        moved = changed(moved, "deliveries", "sets", second, "expense_ids", value=sorted([
            *sets[second]["expense_ids"], name]))
        with self.assertRaisesRegex(ValueError, "^a delivery has another assignment$"):
            self.check(moved)

    def test_report_that_hides_a_shared_proof_is_refused(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CONTROL), row_of(request, CANDIDATE)
        report = view(SharedProofTest().shared(request, first, second, "technical"))
        clean = winning()[1]
        rows = clean["ledger"]["rows"]
        proof = ("decisions", "technical", "evidence")
        flags = [name for name in report["diagnostics"]["evidence_flags"]
                 if name != "proof_shared"]
        for name, value, message, changes in (
                ("no flag", report, "a flag contradicts the records", {
                    ("diagnostics", "evidence_flags"): flags}),
                ("no exclusion", report, "a flag contradicts the records", {("exclusions",): []}),
                ("one exclusion", report, "a shared proof of one result", {
                    ("exclusions",): report["exclusions"][:1]}),
                ("other reason", report, "an exclusion with another reason", {
                    ("exclusions", 0, "reasons"): ["revision_unknown"]}),
                ("as coverage", report, "an exclusion with another reason", {
                    ("exclusions", 0, "kind"): "coverage"}),
                ("accepted", clean, "an accepted result without its proof", {
                    ("exclusions",): [{"kind": "proof", "id": row["assignment_id"],
                                       "reasons": ["proof_shared"]} for row in rows[:2]],
                    ("diagnostics", "evidence_flags"): ["proof_shared"],
                    ("facts", "evidence", "complete"): False}),
                ("same proof", clean, "one proof for two results", {
                    ("ledger", "rows", 1, *proof): rows[0]["decisions"]["technical"][
                        "evidence"]}),
                ("proof of the other kind", clean, "one proof for two results", {
                    ("ledger", "rows", 1, *proof): rows[0]["decisions"]["procedural"][
                        "evidence"]})):
            with self.subTest(name):
                for path, new in changes.items():
                    value = changed(value, *path, value=new)
                with self.assertRaisesRegex(ValueError, f"^{message}$"):
                    self.check({**value, **decision.decide(value["facts"])})

    def test_hidden_shared_proof_looks_like_refused_decisions(self) -> None:
        request, _ = winning()
        first, second = row_of(request, CONTROL), row_of(request, CANDIDATE)
        results = {first["result_id"], second["result_id"]}
        shared = SharedProofTest().shared(request, first, second, "technical")
        rejected = copy.deepcopy(shared)
        for item in rejected["ledger_input"]["decisions"]:
            if (item["result_id"], item["kind"]) == (second["result_id"], "technical"):
                item["state"] = "rejected"
        report, honest = view(shared), view(
            rejected, lambda record: (
                record.get("result_id") not in results or "state" not in record))

        self.assertIn("proof_shared", report["diagnostics"]["evidence_flags"])
        self.assertNotIn("proof_shared", honest["diagnostics"]["evidence_flags"])
        hidden = changed(report, "exclusions", value=[])
        hidden = changed(hidden, "diagnostics", "evidence_flags", value=[
            name for name in report["diagnostics"]["evidence_flags"] if name != "proof_shared"])
        for path in (("input_digest",), ("diagnostics", "recomputation")):
            hidden = changed(hidden, *path, value=functools.reduce(
                lambda value, name: value[name], path, honest))
        # Both requests give the same report, so a check that refuses one refuses the other.
        self.assertEqual(hidden, honest)
        self.check(honest)
        self.assertEqual((honest["outcome"], honest["export_allowed"]), ("inconclusive", False))
        bare = changed(changed(hidden, "diagnostics", "evidence_flags", value=[]),
                       "facts", "evidence", "complete", value=True)
        with self.assertRaisesRegex(ValueError, "^a flag contradicts the records$"):
            self.check({**bare, **decision.decide(bare["facts"])})

    def verdict_without(self, report: Json, *flags: str) -> Json:
        """Remove evidence flags and derive the verdict of the changed report again."""
        kept = [name for name in report["diagnostics"]["evidence_flags"] if name not in flags]
        report = changed(report, "diagnostics", "evidence_flags", value=kept)
        report = changed(report, "facts", "evidence", "complete", value=not kept)
        return {**report, **decision.decide(report["facts"])}

    def recomputed_view(self, request: Json) -> Json:
        """Return the report of a request whose recomputation agrees with it."""
        report = view(confirmed_events(request))
        savings, threshold = report["estimate"], report["planning"]["threshold"]
        bounds = savings["interval"]["value"]
        record = {**request["recomputation"]["value"], "input_digest": report["input_digest"],
                  "savings": savings["savings"], "prices": savings["prices"],
                  "lower": known(bounds["lower"]), "upper": known(bounds["upper"]),
                  **{name: threshold[name] for name in ("noise", "h", "net")}}
        return view({**confirmed_events(request), "recomputation": known(record)})

    def test_hidden_shared_proof_of_replaced_acceptances_can_show_a_saving(self) -> None:
        request, _ = winning()
        for state in ("rejected", "reopened"):
            with self.subTest(state):
                reports = []
                rows = row_of(request, CONTROL), row_of(request, CONTROL, 2)
                for is_shared in (True, False):
                    given = SharedProofTest().shared(
                        request, *rows, "technical") if is_shared else copy.deepcopy(request)
                    names = {row["assignment_id"] for row in rows}
                    for row in given["outcomes"]["rows"]:
                        if row["assignment_id"] in names:
                            row["accepted"] = known(False)
                    given["ledger_input"]["decisions"] += [
                        {**decision_row(row, kind, sha(f"defect {kind} {row['result_id']}")),
                         "state": state, "sequence": 2}
                        for row in rows for kind in ("technical", "procedural")]
                    reports.append(self.recomputed_view(given))
                shared, honest = reports

                self.assertEqual(shared["diagnostics"]["evidence_flags"], ["proof_shared"])
                self.assertEqual((shared["outcome"], shared["broad_claim"]),
                                 ("inconclusive", "withheld"))
                hidden = self.verdict_without(changed(shared, "exclusions", value=[]),
                                              "proof_shared")
                # Results with a proof each give this report too, so no check can refuse it.
                self.assertEqual({**hidden, "input_digest": honest["input_digest"]}, honest)
                self.check(hidden)
                self.assertEqual((hidden["outcome"], hidden["broad_claim"]),
                                 ("local_only", "allowed"))

    def test_removed_delivery_set_is_seen_only_by_the_names_of_its_expenses(self) -> None:
        def without_expenses(envelope: Json) -> None:
            envelope["responses"] = []

        request, _ = winning()
        row = row_of(request, CANDIDATE)
        name = row["assignment_id"]
        empty = {**request, "delivery_sets": [
            set_row(delivery_set(row, "1", without_expenses), [name])]}
        names = ("delivery_incomplete", "delivery_missing")

        def removed(report: Json) -> Json:
            report = changed(report, "deliveries", "sets", value=[])
            report = changed(report, "deliveries", "missing", value=no_missing())
            report = changed(report, "deliveries", "strata", value=[
                {**item, "delivered": 0, "incomplete": 0, "flags": []}
                for item in report["deliveries"]["strata"]])
            return self.verdict_without(with_fitting_evidence(report), *names)

        with_gap = view(delivered(request, {name: without_lint}))
        for report in (with_gap, self.recomputed_view(empty)):
            self.assertEqual(report["outcome"], "inconclusive")
        with self.assertRaisesRegex(ValueError, "^the deliveries contradict their sets$"):
            self.check(removed(with_gap))
        renamed = with_fitting_evidence(json.loads(re.sub(
            r'"x-([0-9a-f]{32})"', r'"y-\1"', json.dumps(removed(with_gap)))))
        for report in (renamed, removed(self.recomputed_view(empty))):
            self.check(report)
            self.assertEqual(report["outcome"], "local_only")

    def test_every_changed_leaf_of_the_deliveries_is_refused_or_named_as_open(self) -> None:
        report = self.delivered_report()
        self.check(report)
        accepted = set()
        for path in shapes.paths_of(report["deliveries"]):
            value = functools.reduce(lambda item, step: item[step], path, report["deliveries"])
            for other in other_values(value):
                if self.is_accepted(shapes.replaced(report, ("deliveries", *path), other)):
                    accepted.add(".".join(["deliveries", *("*" if type(step) is int else step
                                                           for step in path)]))
        self.assertEqual(sorted(accepted), sorted(OPEN_DELIVERY_FIELDS))

    def test_noise_names_the_first_of_two_faults_and_the_report_stays_valid(self) -> None:
        plan = make_plan("calibration", blocks=2)
        plan["statistics"]["calibration_digest"] = None
        plan["minimum_blocks"] = {}
        idle = row_of(make_request(plan), CONTROL)["assignment_id"]

        report = view(make_request(plan, lambda row: 9,
                                   stopped=lambda row: row["assignment_id"] == idle))

        shown = report["planning"]["calibration"]
        self.assertEqual(shown["gate"]["reasons"], ["minimum_missing", "undefined_draw"])
        self.assertEqual(shown["noise"], unknown("undefined_draw"))

    def test_exposure_groups_hold_every_assignment_once(self) -> None:
        _, report = winning()
        cold = report["exposure_groups"]["cold"]["assignment_ids"]
        self.assertInvalid(changed(report, "exposure_groups", "cold", "assignment_ids",
                                   value=cold[1:]))
        self.assertInvalid(changed(report, "exposure_groups", "repeated", "assignment_ids",
                                   value=cold[:1]))


class BlockTaskTest(ViewCase):
    """The tasks that a finished report lists for each block."""

    def report(self, costs: Costs) -> Json:
        plan, table = mixed_plan()
        return view(make_request(plan, costs, calibration=table))

    def swapped(self, report: Json, *moves: tuple[int, int, int]) -> Json:
        """Move tasks to other blocks. A move names the block, the place and the new block."""
        blocks = copy.deepcopy(report["populations"]["blocks"])
        taken = [(blocks[source]["task_ids"][place], target) for source, place, target in moves]
        for task, target in taken:
            next(block for block in blocks if task in block["task_ids"])["task_ids"].remove(task)
            blocks[target]["task_ids"] = sorted([*blocks[target]["task_ids"], task])
        return changed(report, "populations", "blocks", value=blocks)

    def assertOtherTasks(self, report: Json) -> None:
        with self.assertRaisesRegex(ValueError, "^a block has other tasks$"):
            golden.validate_savings_view(report)

    def test_block_with_another_count_of_assignments_is_refused(self) -> None:
        report = self.report(lambda row: 9)
        golden.validate_savings_view(report)

        self.assertOtherTasks(self.swapped(report, (0, 0, 1)))

    def test_block_with_tasks_of_other_costs_or_results_is_refused(self) -> None:
        def costs(row: Json) -> int:
            return 9 + block_number(row)

        self.assertOtherTasks(self.swapped(self.report(costs), (0, 0, 1), (1, 0, 0)))
        plan, table = mixed_plan()
        report = view(make_request(plan, lambda row: 9, calibration=table, stopped=lambda row: (
            row["block_id"] == "block-1")))
        self.assertOtherTasks(self.swapped(report, (0, 0, 1), (1, 0, 0)))

    def test_repeated_block_and_teams_with_own_tasks_keep_a_valid_report(self) -> None:
        plan = make_plan()
        for name, request in (("repeat", make_request(plan, repeats=[repeat_request(plan)])),
                              ("teams", make_request(unit_plan("team", "other")))):
            for kind, verify in (("known", accept),
                                 ("unknown", refusing(request["ledger_input"]["expenses"][0]))):
                with self.subTest(name, costs=kind):
                    report = view(request, verify)
                    self.assertIs(golden.validate_savings_view(report), report)
                    self.assertOtherTasks(self.swapped(report, (0, 0, 1)))


# Command

COMMAND = SCRIPTS / "workflow-economics.py"
GUIDE = ROOT / "docs/WORKFLOW-ECONOMICS.md"
NOW = datetime(2030, 1, 15, tzinfo=timezone.utc)
STOP_FACTS = ("stale_rule", "unauthorized_transfer", "missed_approval", "critical_failure",
              "hard_safeguard_loss")
GROUPS = ("audit", "comparisons", "controls", "critical_failures", "deliveries", "events",
          "exposure", "outcomes")


def finished_trial(name: str, request: Json) -> Json:
    """Register the finished trial of a request whose recomputation is there."""
    return replication(name, plan=known(request["plan"]),
                       report=known(view(confirmed_events(request))))


def renamed_response(name: str) -> Edit:
    return lambda envelope: envelope["responses"][0].update(response_id=name)


class SharedEvidenceTest(ViewCase):
    """A trial that uses evidence of the series or of a counted trial is no replication."""

    def own(self, name: str) -> Json:
        """Build the request of a trial with a delivery for every assignment."""
        return delivered(confirmed(make_request(replication_plan(name))))

    def judged(self, *items: Json, own: Json | None = None) -> tuple[Json, list[Any]]:
        """Return the report of the series beside these trials and the judgement of each one."""
        request = {**(own or delivered(winning()[0])), "replications": list(items)}
        report = view(confirmed_events(request))
        self.assertIs(golden.validate_savings_view(report), report)
        return report, [(row["state"], row["reasons"]) for row in report["portability"]["rows"]]

    def with_proof(self, request: Json, digest: str, number: int = 0) -> Json:
        """Let one result name this technical proof."""
        request = copy.deepcopy(request)
        rows = [row for row in request["ledger_input"]["decisions"] if row["kind"] == "technical"]
        rows[number]["evidence_digest"] = digest
        return request

    def evidence(self, request: Json) -> list[str]:
        """List the global identifiers of a request without the view."""
        proofs = {row["evidence_digest"] for row in request["ledger_input"]["decisions"]}
        sets = [row["set"] for row in request["delivery_sets"]]
        return sorted({*proofs, *(found["input_digest"] for found in sets),
                       *(item["expense_id"] for found in sets for item in found["expenses"])})

    def test_report_lists_exactly_its_global_identifiers(self) -> None:
        plan = make_plan()
        repeated = make_request(plan, repeats=[repeat_request(plan)])
        for name, request, count in (("without deliveries", winning()[0], 36),
                                     ("with deliveries", delivered(winning()[0]), 72),
                                     ("repeat", repeated, 42)):
            with self.subTest(name):
                found = view(request)["facts"]["subject"]["evidence_ids"]
                self.assertEqual(found, self.evidence(request))
                self.assertEqual(len(found), count)

    def test_rejected_or_replaced_proof_is_no_evidence_of_the_result(self) -> None:
        request, _ = winning()
        row = row_of(request, CONTROL)
        before = view(request)["facts"]["subject"]["evidence_ids"]
        request["ledger_input"]["decisions"] += [
            {**decision_row(row, kind, sha(f"defect {kind}")), "state": "rejected", "sequence": 2}
            for kind in ("technical", "procedural")]
        found = view(request)["facts"]["subject"]["evidence_ids"]
        self.assertEqual(len(set(before) - set(found)), 2)
        self.assertLess(set(found), set(before))

    def shared_trials(self) -> Iterator[tuple[str, Json]]:
        """Build one trial for each kind of evidence that it shares with the series."""
        series = delivered(winning()[0])
        other, first = self.own("2"), series["delivery_sets"][0]
        proof, record = (row["evidence_digest"] for row in series["ledger_input"]["decisions"][:2])
        yield "technical proof", self.with_proof(other, proof)
        yield "coverage record", self.with_proof(other, record)
        yield "proof that is a delivery report", self.with_proof(
            other, first["set"]["input_digest"])
        report = copy.deepcopy(other)
        report["delivery_sets"][0]["set"]["input_digest"] = first["set"]["input_digest"]
        yield "delivery report", report
        base = confirmed(make_request(replication_plan("2")))
        name, payer = row_of(base, SHADOW)["assignment_id"], first["assignment_ids"][0]
        yield "paid response", delivered(base, {name: renamed_response(f"resp-{payer}")})

    def test_each_kind_of_evidence_of_the_series_excludes_a_trial(self) -> None:
        kinds = []
        for name, request in self.shared_trials():
            with self.subTest(name):
                item = finished_trial("2", request)
                self.assertEqual(item["report"]["value"]["outcome"], "local_only")

                report, rows = self.judged(item)

                self.assertEqual(rows, [("excluded", ["evidence_shared"])])
                self.assertEqual((report["outcome"], report["reasons"], report["adoption_scope"]),
                                 ("local_only", ["replication_missing"], "none"))
                self.assertEqual((report["export_allowed"], report["export_blockers"]),
                                 (True, []))
                kinds.append(name)
        self.assertEqual(len(kinds), 5)

    def test_paid_response_of_an_investment_is_evidence_too(self) -> None:
        def invested(request: Json) -> Json:
            """Pay the pilot of a trial with one provider response of the same name."""
            request = copy.deepcopy(request)
            row = row_of(request, CONTROL)
            found = delivery_set(row, "4", renamed_response("resp-pilot"))
            request["ledger_input"]["expenses"] = [
                item for item in request["ledger_input"]["expenses"]
                if item["expense_id"] != "x-pilot"]
            request["delivery_sets"].append(
                set_row(found, [row["assignment_id"]], purpose="one_time"))
            return request

        item = finished_trial("2", invested(self.own("2")))
        self.assertEqual(item["report"]["value"]["outcome"], "local_only")
        own = invested(delivered(winning()[0]))
        self.assertEqual(self.judged(item, own=own)[1], [("excluded", ["evidence_shared"])])
        self.assertEqual(self.judged(item)[1], [("successful", [])])

    def test_two_trials_that_share_one_piece_count_once_under_every_naming(self) -> None:
        shared = sha("one test of two trials")
        for names in (("2", "3"), ("3", "2")):
            items = [finished_trial(name, self.with_proof(self.own(name), shared, number))
                     for number, name in enumerate(names)]
            for given in (items, items[::-1]):
                with self.subTest(names):
                    report, rows = self.judged(*given)
                    self.assertEqual(rows, [("successful", []), ("excluded", ["evidence_shared"])])
                    self.assertEqual(report["adoption_scope"], "project")

    def test_trial_that_is_given_twice_counts_once(self) -> None:
        item = finished_trial("2", self.own("2"))
        _, rows = self.judged(item, {**item, "replication_id": "replication-3"})
        self.assertEqual(rows, [("successful", []), ("excluded", [
            "evidence_shared", "holdout_used", "project_not_independent"])])

    def test_equal_local_names_keep_the_central_scope(self) -> None:
        def with_local_names(request: Json) -> Json:
            """Give every trial the same names of measures and expenses."""
            request = copy.deepcopy(request)
            rows = planned_rows(request)
            request["ledger_input"]["measures"] = [
                {"measure_id": f"m-{number}", "assignment_id": row["assignment_id"],
                 "measure": "tokens", "unit": "token", "quantity": known("5"),
                 "source_digest": sha("one log"), "observed_at": EARLY}
                for number, row in enumerate(rows)]
            for item in request["ledger_input"]["expenses"]:
                number = [row["assignment_id"] for row in rows].index(
                    item["allocations"]["value"][0]["assignment_id"])
                item.update(expense_id=f"{item['purpose']}-{number}", source_digest=sha("one bill"))
            return request

        plain = [with_local_names(confirmed(make_request(plan))) for plan in (
            make_plan(), replication_plan("2"), replication_plan("3"))]
        # Every delivery has the same local names of its result, attempt and run.
        booked = [delivered(winning()[0]), self.own("2"), self.own("3")]
        for own, *others in (plain, booked):
            with self.subTest(deliveries=len(own["delivery_sets"])):
                report, rows = self.judged(
                    *(finished_trial(name, request) for name, request in zip("23", others)),
                    own=own)
                self.assertEqual(rows, [("successful", [])] * 2)
                self.assertEqual((report["outcome"], report["adoption_scope"],
                                  report["export_allowed"]),
                                 ("eligible_for_owner_review", "central", True))

    def test_bill_that_two_trials_share_is_not_compared(self) -> None:
        def with_bill(envelope: Json) -> None:
            """Pay a part of the delivery with a bill of the same name in every trial."""
            response, attempt = envelope["responses"][0], envelope["observed_attempts"][0]
            cost = response["costs"][0]
            envelope["shared_expenses"] = [{
                "expense_id": "one-bill", "costs": [{**cost, "value": "1"}],
                "coverage": [{"attempt_id": attempt["attempt_id"], "share": "1"}]}]
            cost["value"] = str(int(cost["value"]) - 1)

        trials = []
        for name in "23":
            base = confirmed(make_request(replication_plan(name)))
            row = row_of(base, CONTROL)["assignment_id"]
            request = delivered(base, {row: with_bill})
            self.assertEqual(set_of(request, row)["set"]["flags"], [])
            self.assertEqual({item["kind"] for item in set_of(request, row)["set"]["expenses"]},
                             {"response", "shared_expense"})
            trials.append(finished_trial(name, request))
        report, rows = self.judged(*trials)
        self.assertEqual((rows, report["adoption_scope"]), ([("successful", [])] * 2, "central"))

    def test_response_under_another_provider_scope_is_not_seen_as_shared(self) -> None:
        def scoped(scope: str) -> Edit:
            return lambda envelope: envelope["responses"][0].update(
                response_id="resp-one", provider_scope=scope)

        for scopes, state in ((("scope-1", "scope-1"), "excluded"),
                              (("scope-1", "scope-2"), "successful")):
            trials = []
            for name, scope in zip("23", scopes):
                base = confirmed(make_request(replication_plan(name)))
                row = row_of(base, CONTROL)["assignment_id"]
                trials.append(finished_trial(name, delivered(base, {row: scoped(scope)})))
            with self.subTest(scopes):
                self.assertEqual([row[0] for row in self.judged(*trials)[1]],
                                 ["successful", state])

    def test_failure_of_a_trial_with_shared_evidence_still_counts(self) -> None:
        proof = winning()[0]["ledger_input"]["decisions"][0]["evidence_digest"]
        request = with_harm(self.with_proof(self.own("2"), proof), {CANDIDATE: [1]})
        for others in ([], [replication("3")]):
            report, rows = self.judged(finished_trial("2", request), *others)
            self.assertEqual(rows[0], ("failed", ["safeguard_worse"]))
            self.assertEqual((report["outcome"], report["reasons"], report["export_allowed"],
                              report["export_blockers"]),
                             ("local_only", ["replication_failed"], False, ["replication-2"]))

    def test_repeat_of_a_block_is_no_shared_evidence(self) -> None:
        plan = make_plan(blocks=12)
        prices = {CONTROL: "10", SHADOW: "10", CANDIDATE: "6"}
        own = confirmed(make_request(plan, lambda row: prices[row["arm_id"]],
                                     repeats=[repeat_request(plan)]))
        report, rows = self.judged(finished_trial("2", self.own("2")), own=own)
        self.assertEqual((rows, report["outcome"]),
                         ([("successful", [])], "eligible_for_owner_review"))

    def test_row_of_a_trial_takes_its_evidence_from_its_report_only(self) -> None:
        item = finished_trial("2", self.own("2"))
        expected = item["report"]["value"]["facts"]["subject"]["evidence_ids"]
        for change, evidence in (({}, expected), ({"plan": unknown("unavailable")}, expected),
                                 ({"report": unknown("running")}, None)):
            report, _ = self.judged({**item, **change})
            self.assertEqual(report["facts"]["replications"][0]["evidence_ids"], evidence)

    def test_trial_whose_report_does_not_show_its_evidence_is_refused(self) -> None:
        request, item = winning()[0], replication()
        place = ("report", "value", "facts", "subject", "evidence_ids")
        for value in (plans.without(item, place), changed(item, *place, value=[]),
                      changed(item, *place, value=None)):
            self.assertRefused({**request, "replications": [value]})

    def test_finished_report_must_list_the_evidence_of_its_records(self) -> None:
        report, _ = self.judged(finished_trial("2", self.own("2")))
        place = ("facts", "subject", "evidence_ids")
        found = report["facts"]["subject"]["evidence_ids"]
        for value in (found[1:], found[::-1], [*found, "x-" + "f" * 32], []):
            facts = changed(report["facts"], *place[1:], value=value)
            with self.assertRaisesRegex(ValueError, "^the evidence differs from the records$"):
                golden.validate_savings_view({**report, "facts": facts, **decision.decide(facts)})
        for value in (["expense-1"], ["x-pilot"], ["f" * 63]):
            facts = changed(report["facts"], "replications", 0, "evidence_ids", value=value)
            with self.assertRaisesRegex(ValueError, "^a trial names local evidence$"):
                golden.validate_savings_view({**report, "facts": facts, **decision.decide(facts)})


def harmed_in(request: Json, harmed: Mapping[tuple[str, str], Iterable[int]],
              safeguard: str = "safeguard-2", count: Json | None = None) -> Json:
    """Report harm of the tasks of an arm in one cell of these blocks."""
    request = copy.deepcopy(request)
    names = {row["assignment_id"] for row in planned_rows(request)
             if block_number(row) in harmed.get((row["arm_id"], row["cell_id"]), ())}
    for item in request["outcomes"]["events"]:
        if item["safeguard_id"] == safeguard and item["assignment_id"] in names:
            item["events"] = known(1) if count is None else count
    return request


def empty_cell_series() -> Iterator[tuple[str, str, Json]]:
    """Build a series of every unit and form of strata in which one cell has no task."""
    for unit, empty in itertools.product(("task", "team", "project"), ("simple", "complex")):
        used = "complex" if empty == "simple" else "simple"
        plan, table = mixed_plan()
        blocks = [plans.task_block(number, used) if unit == "task" else plans.team_block(number)
                  for number in range(1, 7)]
        for number, block in enumerate(blocks, 1):
            for item in block["units"] if unit != "task" else ():
                item["tasks"] = [plans.make_task(f"task-{number}-{index}", used)
                                 for index in range(2)]
            block["unit"] = unit
        plans.set_blocks(plan, blocks)
        yield f"{unit} without {empty}", empty, make_request(plan, cell_costs, calibration=table)
    # The other two cells share four blocks, and one of them has two more.
    plan, table = mixed_plan("4/5")
    plan["cells"].append(plans.make_cell("rare", "0.1"))
    stratum = "complex+rare+simple"
    table.update(weights={**table["weights"], "rare": "0.1"}, minimum_blocks={stratum: 2})
    for block in table["blocks"]:
        block["stratum_id"] = stratum
        block["rows"] += [{**row, "cell_id": "rare"} for row in block["rows"]
                          if row["cell_id"] == "simple"]
    plan["statistics"]["calibration_digest"] = calibration_digest(table)
    plan["economics"]["adverse"][2]["value"] = {"simple": "1/2", "complex": "1/4", "rare": "1/4"}
    plans.set_blocks(plan, [*(plans.task_block(number, "simple", "complex")
                              for number in range(1, 5)),
                            *(plans.task_block(number, "simple") for number in range(5, 7))])
    yield "two strata without a third cell", "rare", make_request(
        plan, cell_costs, calibration=table)


class EmptyCellTest(ViewCase):
    """A plan can hold a cell without any task. Its rates are undefined and support nothing."""

    REASON = "cell_unassigned"

    def rates(self, report: Json) -> Iterator[tuple[tuple[Any, ...], Json]]:
        """Return the rates of every arm and of each of its cells with their places."""
        place = ("safeguards", "outcomes", "arms")
        for number, arm in enumerate(report["safeguards"]["outcomes"]["arms"]):
            yield (*place, number, "rates"), arm["rates"]
            for index, cell in enumerate(arm["cells"]):
                yield (*place, number, "cells", index, "rates"), cell["rates"]

    def test_series_gets_a_finished_report_that_supports_nothing(self) -> None:
        count = 0
        for name, empty, request in empty_cell_series():
            for given in (request, delivered(request)):
                with self.subTest(name, sets=bool(given["delivery_sets"])):
                    report = view(given)
                    self.assertIs(golden.validate_savings_view(report), report)
                    self.assertEqual((report["outcome"], report["broad_claim"],
                                      report["export_allowed"], report["adoption_scope"]),
                                     ("inconclusive", "withheld", False, "none"))
                    self.assertIn("safeguard_unknown", report["reasons"])
                    self.assertIn(empty, report["facts"]["losing_cells"])
                    self.assertEqual(report["estimate"]["savings"], unknown(self.REASON))
                    arms = report["safeguards"]["outcomes"]["arms"]
                    self.assertEqual([arm["arm_id"] for arm in arms], list(ARMS))
                    for arm in arms:
                        self.assertEqual({rate["reason"] for rate in arm["rates"].values()},
                                         {self.REASON})
                        for cell in arm["cells"]:
                            self.assertEqual(cell["assigned"] == 0, cell["cell_id"] == empty)
                            self.assertEqual({rate["reason"] == self.REASON
                                              for rate in cell["rates"].values()},
                                             {cell["cell_id"] == empty})
                    count += 1
        self.assertEqual(count, 14)

    def test_proven_failure_of_every_arm_keeps_its_report(self) -> None:
        for name, _, request in empty_cell_series():
            for arm, role in zip(ARMS, ("control", "shadow", "candidate")):
                with self.subTest(name, arm=arm):
                    given = copy.deepcopy(request)
                    given["outcomes"]["critical_failures"].append({
                        "event_id": "event-1",
                        "assignment_id": row_of(given, arm)["assignment_id"]})
                    report = view(given)
                    self.assertEqual(report["outcome"], "failure")
                    self.assertEqual(report["failed_arms"], [
                        {"arm_id": arm, "role": role, "reasons": ["critical_failure"]}])

    def test_unknown_measure_beside_an_empty_cell_keeps_the_first_reason(self) -> None:
        _, _, request = next(empty_cell_series())
        for number, row in enumerate(request["outcomes"]["rows"]):
            row["rework"] = unknown("timeout") if number % 2 else row["rework"]
        report = view(request)
        arms = report["safeguards"]["outcomes"]["arms"]
        self.assertEqual({arm["rates"]["rework"]["reason"] for arm in arms}, {self.REASON})
        self.assertIn("measure_unknown", {cell["rates"]["rework"]["reason"]
                                          for arm in arms for cell in arm["cells"]})
        request["outcomes"]["rows"] = []
        self.assertIn("evidence_incomplete", view(request)["reasons"])

    def test_reason_belongs_to_exactly_the_cells_without_a_task(self) -> None:
        _, _, request = next(empty_cell_series())
        empty = view(request)
        full = view(harmed_in(HarmByCellTest().series(), {}))
        for report in (empty, full):
            for place, rates in self.rates(report):
                for name, rate in rates.items():
                    is_empty = rate["reason"] == self.REASON
                    others = [unknown(reason) for reason in (
                        "measure_unknown", "no_started_assignments", "no_seeded_defects",
                        self.REASON)] + [known("1"), known("0")]
                    for other in others:
                        if other == rate or (other["reason"] != self.REASON and not is_empty):
                            continue
                        with self.subTest(place=place, name=name, other=other):
                            with self.assertRaises(ValueError):
                                golden.validate_savings_view(
                                    changed(report, *place, name, value=other))

    def test_reason_of_an_empty_cell_is_refused_as_a_whole_and_with_its_arm(self) -> None:
        """Change a rate in a cell with tasks together with that of its arm."""
        report = view(harmed_in(HarmByCellTest().series(), {}))
        place = ("safeguards", "outcomes", "arms", 1)
        for path in ((*place, "rates", "rework"), (*place, "cells", 0, "rates", "rework")):
            report = changed(report, *path, value=unknown(self.REASON))
        with self.assertRaisesRegex(ValueError, "^a rate has another reason$"):
            golden.validate_savings_view(report)

    def test_empty_cell_with_another_reason_is_refused_with_its_arm(self) -> None:
        _, _, request = next(empty_cell_series())
        base = view(request)
        place = ("safeguards", "outcomes", "arms", 2)
        for name, reason in (("rework", "measure_unknown"), ("mean_elapsed_ms", "measure_unknown"),
                             ("mean_elapsed_ms", "no_started_assignments"),
                             ("defect_detection", "no_seeded_defects")):
            report = base
            cells = base["safeguards"]["outcomes"]["arms"][2]["cells"]
            number = next(index for index, cell in enumerate(cells) if not cell["assigned"])
            for path in ((*place, "rates", name), (*place, "cells", number, "rates", name)):
                report = changed(report, *path, value=unknown(reason))
            with self.subTest(name, reason=reason):
                with self.assertRaisesRegex(ValueError, "^a rate has another reason$"):
                    golden.validate_savings_view(report)

    def test_odd_leaf_of_such_a_report_raises_only_a_value_error(self) -> None:
        *_, (_, _, request) = empty_cell_series()
        report = view(request)
        refused = 0
        for path in shapes.paths_of(report["safeguards"]):
            for other in (None, 0, 1, "0", [], {}, unknown(self.REASON), known("0")):
                value = shapes.replaced(report, ("safeguards", *path), other)
                try:
                    golden.validate_savings_view(value)
                except ValueError:
                    refused += 1
        self.assertGreater(refused, 500)


def cell_costs(row: Json) -> int:
    return 6 if row["arm_id"] == CANDIDATE else 10


class HarmByCellTest(ViewCase):
    """More harm of the candidate in one cell withholds the broad claim and nothing else."""

    SIMPLE, COMPLEX = "simple", "complex"

    def series(self, claim: str = "absolute", hard: bool = False) -> Json:
        plan, table = mixed_plan()
        plan["safeguards"][1].update(claim=claim, hard=hard)
        return confirmed(make_request(plan, cell_costs, calibration=table))

    def judged(self, request: Json) -> Json:
        report = view(confirmed_events(request))
        self.assertIs(golden.validate_savings_view(report), report)
        return report

    def assertLosing(self, report: Json, *cells: str) -> None:
        """Require a supported series whose broad claim depends on these cells only."""
        self.assertEqual(report["facts"]["losing_cells"], sorted(cells))
        self.assertEqual(report["safeguards"]["harm"]["losing_cells"], sorted(cells))
        self.assertEqual((report["outcome"], report["reasons"], report["export_allowed"]),
                         ("local_only", ["replication_missing"], True))
        self.assertEqual(report["broad_claim"], "withheld" if cells else "allowed")

    def test_harm_of_the_control_in_another_cell_hides_nothing(self) -> None:
        for claim in ("absolute", "comparative"):
            request = self.series(claim)
            for harmed, losing in (
                    ({}, ()),
                    ({(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [1]},
                     (self.COMPLEX,)),
                    ({(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [2]},
                     (self.COMPLEX,)),
                    ({(CANDIDATE, self.SIMPLE): [1, 2], (CONTROL, self.COMPLEX): [3, 4, 5]},
                     (self.SIMPLE,)),
                    ({(CANDIDATE, self.SIMPLE): [1], (CONTROL, self.SIMPLE): [6]}, ()),
                    ({(CONTROL, self.SIMPLE): [1], (CONTROL, self.COMPLEX): [2]}, ()),
                    ({(SHADOW, self.COMPLEX): [1, 2]}, ()),
                    # One harmed block of the candidate counts in both of its cells.
                    ({(CANDIDATE, self.SIMPLE): [1], (CANDIDATE, self.COMPLEX): [1],
                      (CONTROL, self.SIMPLE): [2]}, (self.COMPLEX,)),
                    ({(CANDIDATE, self.SIMPLE): [1], (CANDIDATE, self.COMPLEX): [1],
                      (CONTROL, self.SIMPLE): [2], (CONTROL, self.COMPLEX): [3]}, ())):
                with self.subTest(claim, harmed=harmed):
                    self.assertLosing(self.judged(harmed_in(request, harmed)), *losing)

    def test_each_safeguard_is_compared_alone(self) -> None:
        plan, table = mixed_plan()
        for safeguard in plan["safeguards"]:
            safeguard["hard"] = False
        request = confirmed(make_request(plan, cell_costs, calibration=table))
        request = harmed_in(request, {(CONTROL, self.COMPLEX): [1, 2]}, "safeguard-1")
        request = harmed_in(request, {(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [1]})
        self.assertLosing(self.judged(request), self.COMPLEX)

    def test_unknown_count_is_no_proof_of_a_worse_or_of_a_kept_cell(self) -> None:
        base = {(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [1, 2]}
        for unclear, losing in (
                ({(CONTROL, self.COMPLEX): [2]}, []),
                ({(CONTROL, self.COMPLEX): [1, 2, 3, 4, 5, 6]}, []),
                ({(CANDIDATE, self.SIMPLE): [1, 2, 3, 4]}, [self.COMPLEX]),
                ({(CANDIDATE, self.COMPLEX): [2]}, [self.COMPLEX]),
                ({(SHADOW, self.COMPLEX): [2]}, [self.COMPLEX])):
            with self.subTest(unclear):
                report = self.judged(harmed_in(harmed_in(self.series(), base), unclear,
                                               count=unknown("timeout")))
                self.assertEqual(report["facts"]["losing_cells"], losing)
                self.assertEqual(report["diagnostics"]["evidence_flags"], ["harm_unknown"])
                self.assertEqual((report["outcome"], report["broad_claim"]),
                                 ("inconclusive", "withheld"))

    def test_report_shows_the_blocks_of_every_cell(self) -> None:
        request = harmed_in(self.series(), {
            (CANDIDATE, self.COMPLEX): [1, 2], (CANDIDATE, self.SIMPLE): [2],
            (CONTROL, self.SIMPLE): [1, 3]})
        request = harmed_in(request, {(CANDIDATE, self.SIMPLE): [1, 4]}, count=unknown("timeout"))

        rows = self.judged(request)["safeguards"]["harm"]["safeguards"][1]["arms"]

        self.assertEqual(rows[2], {
            "arm_id": CANDIDATE, "blocks": 6, "harmed": 2, "unknown": 1, "cells": [
                {"cell_id": self.COMPLEX, "blocks": 6, "harmed": 2, "unknown": 0},
                {"cell_id": self.SIMPLE, "blocks": 6, "harmed": 1, "unknown": 2}]})
        self.assertEqual([cell["harmed"] for cell in rows[0]["cells"]], [0, 2])

    def test_share_of_a_cell_counts_its_own_blocks_in_every_stratum(self) -> None:
        plan, table = mixed_plan()
        blocks = [*(plans.task_block(number, "simple", "complex") for number in range(1, 5)),
                  *(plans.task_block(number, "simple") for number in range(5, 9))]
        plans.set_blocks(plan, blocks)
        request = confirmed(make_request(plan, cell_costs, calibration=table))
        report = self.judged(harmed_in(request, {
            (CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [7]}))
        self.assertEqual(report["facts"]["losing_cells"], [self.COMPLEX])
        arms = report["safeguards"]["harm"]["safeguards"][1]["arms"]
        self.assertEqual([(cell["cell_id"], cell["blocks"]) for cell in arms[2]["cells"]],
                         [(self.COMPLEX, 4), (self.SIMPLE, 8)])

    def test_team_block_counts_once_in_every_cell_of_a_harmed_assignment(self) -> None:
        for unit in ("team", "project"):
            plan, table = mixed_plan()
            blocks = [plans.team_block(number) for number in range(1, 7)]
            for number, block in enumerate(blocks, 1):
                block["unit"] = unit
                for item in block["units"]:
                    item["tasks"] = [plans.make_task(f"task-{number}-{cell}-{index}", cell)
                                     for cell in (self.SIMPLE, self.COMPLEX) for index in range(2)]
            plans.set_blocks(plan, blocks)
            plan["repetitions"] = 2
            request = confirmed(make_request(plan, cell_costs, calibration=table))
            for harmed, losing in (
                    ({(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [1]},
                     (self.COMPLEX,)),
                    ({(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.COMPLEX): [2]}, ())):
                with self.subTest(unit, losing=losing):
                    report = self.judged(harmed_in(request, harmed))
                    self.assertLosing(report, *losing)
                    cells = report["safeguards"]["harm"]["safeguards"][1]["arms"][2]["cells"]
                    self.assertEqual([(cell["blocks"], cell["harmed"]) for cell in cells],
                                     [(6, 1), (6, 0)])

    def test_harm_of_a_repeat_belongs_to_the_block_and_cell_of_the_original(self) -> None:
        plan, table = mixed_plan()
        request = confirmed(make_request(plan, cell_costs, calibration=table,
                                         repeats=[repeat_request(plan)]))
        # The rows of the original and of the repeat are both in block 1.
        report = self.judged(harmed_in(request, {(CANDIDATE, self.COMPLEX): [1],
                                                 (CONTROL, self.SIMPLE): [2]}))
        self.assertLosing(report, self.COMPLEX)
        cell = report["safeguards"]["harm"]["safeguards"][1]["arms"][2]["cells"][0]
        self.assertEqual((cell["blocks"], cell["harmed"]), (6, 1))

    def plain_losing(self, request: Json) -> set[str]:
        """Compare the shares of each cell with only sets of blocks."""
        events = {(item["safeguard_id"], item["assignment_id"]): item["events"]["value"]
                  for item in request["outcomes"]["events"]}
        rows, losing = planned_rows(request), set()
        for safeguard in ("safeguard-1", "safeguard-2"):
            for cell in (self.SIMPLE, self.COMPLEX):
                certain, possible, total = {}, {}, {}
                for arm in (CONTROL, CANDIDATE):
                    own = [(block_number(row), events[safeguard, row["assignment_id"]])
                           for row in rows if (row["arm_id"], row["cell_id"]) == (arm, cell)]
                    certain[arm] = len({block for block, count in own if count})
                    possible[arm] = len({block for block, count in own if count != 0})
                    total[arm] = len({block for block, _ in own})
                if certain[CANDIDATE] * total[CONTROL] > possible[CONTROL] * total[CANDIDATE]:
                    losing.add(cell)
        return losing

    def test_random_harm_gives_the_plain_losing_cells_and_a_valid_report(self) -> None:
        source, seen = random.Random(12), set()
        plan, table = mixed_plan()
        plans.set_blocks(plan, [
            *(plans.task_block(number, "simple", "complex") for number in range(1, 5)),
            *(plans.task_block(number, "simple") for number in range(5, 9))])
        base = confirmed(make_request(plan, cell_costs, calibration=table))
        for number in range(30):
            request = copy.deepcopy(base)
            for item in request["outcomes"]["events"]:
                item["events"] = source.choice(
                    [known(0)] * 12 + [known(1)] * 3 + [unknown("timeout")] * (number % 3))
            with self.subTest(number):
                report = self.judged(request)
                losing = self.plain_losing(request)
                self.assertEqual(report["safeguards"]["harm"]["losing_cells"], sorted(losing))
                seen.add(tuple(sorted(losing)))
        self.assertGreaterEqual(len(seen), 3)

    def test_plan_with_a_cell_without_any_task_compares_the_harm_of_the_others(self) -> None:
        plan, table = mixed_plan()
        plans.set_blocks(plan, [plans.task_block(number, self.SIMPLE) for number in range(1, 7)])
        report = view(harmed_in(make_request(plan, cell_costs, calibration=table),
                                {(CANDIDATE, self.SIMPLE): [1]}))
        harm = report["safeguards"]["harm"]
        self.assertEqual(harm["losing_cells"], [self.SIMPLE])
        self.assertEqual(harm["safeguards"][1]["arms"][2]["cells"][0],
                         {"cell_id": self.COMPLEX, "blocks": 0, "harmed": 0, "unknown": 0})

    def test_unknown_block_of_an_arm_needs_an_unknown_block_in_a_cell(self) -> None:
        request = harmed_in(self.series(), {
            (SHADOW, self.SIMPLE): [1], (SHADOW, self.COMPLEX): [1]})
        report = self.judged(harmed_in(request, {(SHADOW, self.SIMPLE): [2]},
                                       count=unknown("timeout")))
        place = ("safeguards", "harm", "safeguards", 1, "arms", 1, "cells", 1, "unknown")
        with self.assertRaisesRegex(ValueError, "^the cells contradict the harm of an arm$"):
            golden.validate_savings_view(changed(report, *place, value=0))

    def test_loss_under_a_hard_safeguard_depends_on_no_cell(self) -> None:
        harmed = {(CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [1]}
        report = self.judged(harmed_in(self.series("comparative", hard=True), harmed))
        self.assertLosing(report, self.COMPLEX)
        report = self.judged(harmed_in(self.series("absolute", hard=True), harmed))
        self.assertEqual((report["outcome"], [arm["arm_id"] for arm in report["failed_arms"]]),
                         ("failure", [CONTROL, CANDIDATE]))

    def test_finished_report_must_name_the_losing_cell(self) -> None:
        report = self.judged(harmed_in(self.series(), {
            (CANDIDATE, self.COMPLEX): [1], (CONTROL, self.SIMPLE): [1]}))
        place, rows = ("safeguards", "harm"), report["safeguards"]["harm"]["safeguards"]
        cells = (*place, "safeguards", 1, "arms", 2, "cells")
        fact, losing = ("facts", "losing_cells"), (*place, "losing_cells")
        shown = rows[1]["arms"][2]["cells"]
        for message, changes in (
                ("the facts name other losing cells", {fact: []}),
                ("a harm contradicts its state", {fact: [], losing: []}),
                ("the harm has other cells", {cells: shown[:1]}),
                ("the harm has other cells", {cells: shown[::-1]}),
                ("the harm has other blocks", {(*cells, 0, "blocks"): 5}),
                ("the harm has other blocks", {(*cells, 0, "unknown"): 6}),
                ("the cells contradict the harm of an arm", {
                    fact: [], losing: [], (*cells, 0, "harmed"): 0}),
                ("the cells contradict the harm of an arm", {(*cells, 0, "harmed"): 2}),
                ("the cells contradict the harm of an arm", {
                    (*place, "safeguards", 1, "arms", 1, "harmed"): 1}),
                ("a harm count contradicts its flag", {(*cells, 0, "unknown"): 1})):
            with self.subTest(message, changes=len(changes)):
                value = report
                for path, new in changes.items():
                    value = changed(value, *path, value=new)
                with self.assertRaisesRegex(ValueError, f"^{message}$"):
                    golden.validate_savings_view({**value, **decision.decide(value["facts"])})

    def test_harm_of_disjoint_cells_adds_up_to_that_of_the_arm(self) -> None:
        plan, table = mixed_plan()
        plans.set_blocks(plan, [plans.task_block(number, cell) for number, cell in enumerate(
            ("simple", "simple", "simple", "complex", "complex", "complex"), 1)])
        request = confirmed(make_request(plan, cell_costs, calibration=table))
        report = self.judged(harmed_in(request, {
            (SHADOW, self.COMPLEX): [4, 5], (SHADOW, self.SIMPLE): [1]}))
        place = ("safeguards", "harm", "safeguards", 1, "arms", 1, "harmed")
        self.assertEqual(report["safeguards"]["harm"]["safeguards"][1]["arms"][1]["harmed"], 3)
        with self.assertRaisesRegex(ValueError, "^the cells contradict the harm of an arm$"):
            golden.validate_savings_view(changed(report, *place, value=2))


class AbsentFlagTest(ViewCase):
    """A finished report proves that its parts agree and never that a flag is absent.

    Each case is one report that the check accepts. Other reports of a kind can be refused.
    """

    def without(self, report: Json, changes: Mapping[tuple[Any, ...], Any]) -> Json:
        """Remove every flag and these traces, and derive the verdict again."""
        for path, new in {**changes, ("diagnostics", "evidence_flags"): [],
                          ("facts", "evidence", "complete"): True}.items():
            report = changed(report, *path, value=new)
        return {**report, **decision.decide(report["facts"])}

    def assertHidden(self, report: Json, flags: list[str],
                     changes: Mapping[tuple[Any, ...], Any] | None = None) -> None:
        self.assertEqual((report["outcome"], report["export_allowed"]), ("inconclusive", False))
        self.assertEqual(report["diagnostics"]["evidence_flags"], flags)
        hidden = self.without(report, changes or {})
        self.assertIs(golden.validate_savings_view(hidden), hidden)
        self.assertEqual((hidden["outcome"], hidden["export_allowed"]), ("local_only", True))

    def test_refused_statement_or_authority_can_be_hidden(self) -> None:
        request, _ = winning()
        for group in (*GROUPS, "delivery_sets"):
            with self.subTest(group):
                self.assertHidden(view(request, lambda record, group=group: (
                    record.get("group") != group)), [f"{group}_unverified"])
        self.assertHidden(view(request, refusing(request["plan"]["authority"])),
                          ["authority_unverified"])

    def test_time_of_the_work_can_be_hidden(self) -> None:
        request, _ = winning()
        for observed, flag in ((BEFORE, "work_before_plan"),
                               (FOLLOW_UP, "follow_up_incomplete")):
            with self.subTest(flag):
                value = copy.deepcopy(request)
                value["ledger_input"]["expenses"][0]["observed_at"] = observed
                self.assertHidden(view(confirmed_events(value)), [flag])

    def test_unknown_harm_of_an_arm_without_a_limit_can_be_hidden(self) -> None:
        for arm in (CONTROL, SHADOW):
            with self.subTest(arm):
                report = view(confirmed_events(with_harm(
                    claiming("absolute"), {arm: [1]}, count=unknown("timeout"))))
                place = ("safeguards", "harm", "safeguards", 1, "arms", ARMS.index(arm))
                self.assertHidden(report, ["harm_unknown"], {
                    ("diagnostics", "unknown_harm"): [], (*place, "unknown"): 0,
                    (*place, "cells", 0, "unknown"): 0})

    def test_harm_of_the_control_or_its_cells_can_be_invented(self) -> None:
        report = view(confirmed_events(with_harm(claiming("absolute"), {CANDIDATE: [1]})))
        self.assertWithheld(report, "safeguard_worse")
        passed, harm = {"passed": True, "reasons": []}, ("safeguards", "harm")
        place = (*harm, "safeguards", 1, "arms", 0)
        hidden = self.without(report, {
            (*harm, "gate"): passed, ("facts", "gates", "safeguards"): passed,
            (*harm, "safeguards", 1, "state"): "kept", (*harm, "losing_cells"): [],
            ("facts", "losing_cells"): [], (*place, "harmed"): 1,
            (*place, "cells", 0, "harmed"): 1})
        self.assertIs(golden.validate_savings_view(hidden), hidden)
        self.assertEqual((hidden["outcome"], hidden["broad_claim"]), ("local_only", "allowed"))

        plan, table = mixed_plan()
        report = view(confirmed_events(harmed_in(
            confirmed(make_request(plan, cell_costs, calibration=table)),
            {(CANDIDATE, "complex"): [1], (CONTROL, "simple"): [1]})))
        self.assertEqual(report["broad_claim"], "withheld")
        hidden = self.without(report, {
            (*harm, "losing_cells"): [], ("facts", "losing_cells"): [],
            (*place, "cells", 0, "harmed"): 1})
        self.assertIs(golden.validate_savings_view(hidden), hidden)
        self.assertEqual(hidden["broad_claim"], "allowed")

    def test_refused_repeat_and_missing_or_extra_identifier_can_be_hidden(self) -> None:
        request, _ = winning()
        report = view(confirmed_events({**request, "repeats": [
            repeat_request(request["plan"], cause="internal")]}))
        self.assertHidden(report, ["repeat_refused"], {("exclusions",): []})
        missing, extra = copy.deepcopy(request), copy.deepcopy(request)
        missing["ledger_input"]["assignments"].pop()
        self.assertHidden(view(confirmed_events(missing)), [], {
            ("facts", "evidence", "missing_ids"): []})
        extra["outcomes"]["deliveries"].append(
            {"assignment_id": "a-stranger", "delivered_revision": known("other")})
        self.assertHidden(view(confirmed_events(extra)), [], {
            ("facts", "evidence", "extra_ids"): [], ("exclusions",): []})

    def test_gap_of_the_ledger_can_be_hidden(self) -> None:
        request, _ = winning()
        request["ledger_input"]["decisions"].append({
            **request["ledger_input"]["decisions"][0], "result_id": "r-stranger"})
        self.assertHidden(view(confirmed_events(request)), ["ledger_incomplete"], {
            ("ledger", "gaps"): [], ("ledger", "complete"): True})

    def test_work_of_a_nonstart_can_be_hidden(self) -> None:
        request, name = NonstartTest().request()
        NonstartTest().outcome(request, name)["seeded_defects"] = known(0)
        request["outcomes"]["deliveries"].append(
            {"assignment_id": name, "delivered_revision": known(covers.DELIVERED)})
        self.assertHidden(FinishedReportTest().recomputed_view(confirmed_shell(request)),
                          ["outcome_differs"])

    def test_gap_and_set_of_a_delivery_can_be_hidden(self) -> None:
        request, _ = winning()
        name = row_of(request, CANDIDATE)["assignment_id"]
        report = view(delivered(request, {name: without_lint}))
        sets = [{**found, "complete": True, "flags": []} for found in report["deliveries"]["sets"]]
        strata = [{**row, "incomplete": 0, "flags": []} for row in report["deliveries"]["strata"]]
        self.assertHidden(report, ["delivery_incomplete"], {
            ("deliveries", "sets"): sets, ("deliveries", "strata"): strata})

        unbooked = delivered(request)
        booked = [item for row in unbooked["delivery_sets"]
                  for item in ledger.expenses_of_delivery(row)]
        unbooked["ledger_input"]["expenses"] += [
            {**item, "source_digest": sha(item["expense_id"])} for item in booked]
        report = view(confirmed_events({**unbooked, "delivery_sets": []}))
        text = re.sub(r'"x-([0-9a-f]{32})"', r'"y-\1"', json.dumps(report))
        renamed_ids = json.loads(text)
        proofs = [item for item in renamed_ids["facts"]["subject"]["evidence_ids"]
                  if not item.startswith("y-")]
        self.assertHidden(renamed_ids, ["delivery_missing"], {
            ("deliveries", "missing"): no_missing(),
            ("facts", "subject", "evidence_ids"): proofs})

    def test_shared_evidence_of_a_trial_can_be_hidden(self) -> None:
        proof = winning()[0]["ledger_input"]["decisions"][0]["evidence_digest"]
        shared = SharedEvidenceTest()
        item = finished_trial("2", shared.with_proof(shared.own("2"), proof))
        report = view(confirmed_events({**winning()[0], "replications": [item]}))
        self.assertEqual(report["outcome"], "local_only")
        kept = [name for name in report["facts"]["replications"][0]["evidence_ids"]
                if name != proof]
        hidden = self.without(report, {("facts", "replications", 0, "evidence_ids"): kept})
        self.assertIs(golden.validate_savings_view(hidden), hidden)
        self.assertEqual(hidden["outcome"], "eligible_for_owner_review")

    def test_digest_that_changes_in_every_place_is_taken_as_stated(self) -> None:
        report = view(delivered(winning()[0]))
        row = report["ledger"]["rows"][0]["decisions"]
        for digest in (row["technical"]["evidence"][0], row["procedural"]["evidence"][0],
                       report["deliveries"]["sets"][0]["input_digest"]):
            places = [path for path in shapes.paths_of(report) if digest == functools.reduce(
                lambda item, step: item[step], path, report)]
            self.assertTrue(places)
            for path in places:
                with self.assertRaises(ValueError):
                    golden.validate_savings_view(changed(report, *path, value="0" * 64))
            other = json.loads(json.dumps(report).replace(digest, "0" * 64))
            for part, key in ((other["facts"]["subject"]["evidence_ids"], None),
                              (other["deliveries"]["sets"], lambda row: row["input_digest"])):
                part.sort(key=key)
            self.assertIs(golden.validate_savings_view(other), other)

    def test_module_names_the_limit_and_calls_its_values_examples(self) -> None:
        text = " ".join((importlib.import_module("economics_view").__doc__ or "").split())
        self.assertIn(GENERAL_LIMIT, text)
        self.assertRegex(text, r"[Ee]xamples of")


# The one sentence about finished reports that module and guide share
GENERAL_LIMIT = ("A finished report proves that its parts agree, and never that a flag is absent. "
                 "Only the view that is computed from the records shows every flag.")


def confirmed_shell(request: Json) -> Json:
    """Give a request a recomputation that `recomputed_view` can fill."""
    return {**request, "recomputation": known(recomputed(winning()[0], sha("open")))}


@functools.cache
def command_module() -> Any:
    return load_module("workflow-economics")


def authorize(plan: Json, **changes: Any) -> Json:
    """Bind a plan and a new authority document to each other and return the document."""
    plan["authority"].update({"operations": ["evaluate", "plan", "repeat", "size"],
                              "expires_at": "2100-01-01T00:00:00Z", **changes})
    plan["authority"]["digest"] = "0" * 64
    document = {"schema_version": 1, "kind": "economics_authority",
                "plan_digest": protocol.plan_digest(plan),
                **{name: copy.deepcopy(plan["authority"][name])
                   for name in ("authority_id", "operations", "budget", "expires_at")}}
    plan["authority"]["digest"] = content_digest(document)
    return document


def may_continue(plan: Json, **changes: Any) -> Json:
    """State that no reason stops the work on a plan."""
    return {"schema_version": 1, "kind": "economics_continuation",
            "plan_digest": protocol.plan_digest(plan),
            **{name: known(False) for name in STOP_FACTS}, "spent": known("10"),
            "expense_ids": ["x-pilot"], **changes}


class Answer(NamedTuple):
    code: int
    output: bytes
    note: str

    def reason(self) -> str:
        """Return the code of a refusal after a check of its complete record."""
        record = json.loads(self.output)
        assert self.output == canonical(record) + b"\n"
        assert set(record) == {"schema_version", "kind", "reason", "stops"}
        assert (record["schema_version"], record["kind"]) == (1, "economics_refusal")
        assert self.note == f"workflow economics: {record['reason']}\n"
        return cast(str, record["reason"])


class CommandCase(ViewCase):
    """Private files of one series in a new directory."""

    def setUp(self) -> None:
        super().setUp()
        if not COMMAND.is_file():
            self.fail("scripts/workflow-economics.py does not exist")
        self.command = command_module()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        self.reports = self.base / "reports"
        self.reports.mkdir(mode=0o700)

    def write(self, name: str, value: Any) -> Path:
        path = self.base / name
        path.write_bytes(value if isinstance(value, bytes) else canonical(value))
        path.chmod(0o600)
        return path

    def prepare(self, operation: str, value: Json, authority: Json | None = None,
                statement: Json | None = None) -> list[str]:
        """Write all inputs of a call and return its arguments."""
        plan = value if operation == "plan" else value["plan"]
        # Without an own document the plan gets a new one, so the input is written last.
        authority = authorize(plan) if authority is None else authority
        if "register_digest" in value:
            value["register_digest"] = content_digest(protocol.build_register(plan))
        statement = may_continue(plan) if statement is None else statement
        files = {"input": value, "authority": authority, "continuation": statement}
        return [operation, *(f"--{name}={self.write(f'{name}.json', content)}"
                             for name, content in files.items())]

    def call(self, arguments: list[str], clock: Callable[[], datetime] = lambda: NOW) -> Answer:
        output, note = io.BytesIO(), io.StringIO()
        code = self.command.main(arguments, output, note, clock)
        return Answer(code, output.getvalue(), note.getvalue())

    def request(self, revision: int = 1, **changes: Any) -> Json:
        """Return the request of a small revision whose plan has its own authority."""
        plan = make_plan(blocks=2, revision=revision)
        authorize(plan)
        return {**make_request(plan), **changes}

    def evaluate(self, request: Json, **options: Any) -> Answer:
        """Evaluate a request and save its revision."""
        clock = options.pop("clock", lambda: NOW)
        return self.call([*self.prepare("evaluate", request, **options),
                          f"--reports={self.reports}"], clock)

    def assertRefusedWith(self, answer: Answer, reason: str) -> None:
        self.assertEqual((answer.code, answer.reason()), (2, reason))

    def assertFailedWith(self, answer: Answer, reason: str) -> None:
        self.assertEqual(answer, Answer(3, b"", f"workflow economics: {reason}\n"))

    def saved(self) -> dict[str, bytes]:
        """Return every entry of the directory of reports, which holds only files."""
        return {path.name: path.read_bytes() for path in self.reports.iterdir()}

    def name_of(self, revision: int = 1) -> str:
        key = content_digest({"project_id": "project-1", "series_id": "series-1"})
        return f"{key}.r{revision}.json"

    def revision(self, number: int = 1) -> Json:
        """Return a saved revision after a check of its form."""
        data = (self.reports / self.name_of(number)).read_bytes()
        document = json.loads(data)
        self.assertEqual(data, canonical(document) + b"\n")
        self.assertEqual(set(document), {"schema_version", "kind", "revision",
                                         "predecessor_sha256", "report"})
        self.assertEqual((document["kind"], document["revision"], document["report"]["revision"]),
                         ("economics_revision", number, number))
        golden.validate_savings_view(document["report"])
        return cast(Json, document)

    @contextlib.contextmanager
    def after_report(self, action: Callable[[], object]) -> Iterator[None]:
        """Run an action between the evaluation and the save."""
        build = golden.absolute_savings_view

        def built(*arguments: Any) -> Any:
            report = build(*arguments)
            action()
            return report

        with mock.patch.object(golden, "absolute_savings_view", built):
            yield


def sizing_request(plan: Json | None = None, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "economics_sizing_request",
            "plan": make_plan() if plan is None else plan, "calibration": calibration_table(),
            "investment": known("4"), **changes}


def only_authority(request: Json) -> Callable[[Json], bool]:
    return lambda record: record == request["plan"]["authority"]


class OperationTest(CommandCase):
    def test_plan_prints_the_register_of_a_direct_call(self) -> None:
        for plan in (make_plan(), make_plan("single_factor"), unit_plan("team", "other")):
            with self.subTest(plan["stage"], unit=plan["blocks"][0]["unit"]):
                answer = self.call(self.prepare("plan", plan))

                self.assertEqual(answer, Answer(
                    0, canonical(protocol.build_register(plan)) + b"\n", ""))

    def test_size_equals_direct_calls_before_any_evaluation(self) -> None:
        # With 100 the threshold is above the effect of 3, so no size is simulated.
        for investment in (known("4"), known("100"), unknown("not_priced")):
            with self.subTest(investment=investment):
                request = sizing_request(investment=investment)
                plan = request["plan"]

                answer = self.call(self.prepare("size", request))

                self.assertEqual((answer.code, answer.note), (0, ""))
                frozen, table = plan["statistics"], request["calibration"]
                pair = {"first": "pair-1", "second": "pair-2"}
                calibration = planning.calibrate(table, **pair, seed=7, draws=8)
                # The reserve of 2 and 20 expected results are part of the plan.
                h = investment if investment["value"] is None else known(statistics.amount_text(
                    max(Fraction(calibration["noise"]["value"]),
                        Fraction(int(investment["value"]) + 2, 20))))
                simulated = planning.simulate_sizes(table, frozen, **pair, effect="3", h=h,
                                                    budget="50")
                selection = planning.select_size(
                    frozen, simulated, budget="50", minimum_blocks=plan["minimum_blocks"],
                    safeguards=plan["safeguards"])
                self.assertEqual(answer.output, canonical({
                    "schema_version": 1, "kind": "economics_sizing", "series_id": "series-1",
                    "project_id": "project-1", "revision": 1,
                    "plan_digest": protocol.plan_digest(plan), "basis": "basis-1",
                    "unit": "unit-1", "investment": investment, "h": h,
                    "calibration": calibration, "simulated": simulated,
                    "selection": selection}) + b"\n")
                self.assertEqual(selection["exploratory"], investment != known("4"))

    def test_evaluate_prints_the_bytes_of_the_direct_view_call(self) -> None:
        plan = make_plan()
        authorize(plan)
        for name, request in (("complete", self.request()), ("repeat", make_request(
                plan, repeats=[repeat_request(plan)]))):
            with self.subTest(name):
                arguments = self.prepare("evaluate", request)
                before = {path.name: path.read_bytes() for path in self.base.glob("*.json")}

                answer = self.call(arguments)

                self.assertEqual(answer, Answer(
                    0, canonical(view(request, only_authority(request))) + b"\n", ""))
                # Without a directory for reports the command writes nothing.
                self.assertEqual({path.name: path.read_bytes()
                                  for path in self.base.glob("*.json")}, before)
                self.assertEqual(self.saved(), {})

    def test_command_confirms_nothing_except_the_checked_authority(self) -> None:
        plan = make_plan()
        authorize(plan)
        request = confirmed({**make_request(plan), "replications": [replication()]})
        self.assertEqual(view(request)["outcome"], "eligible_for_owner_review")

        report = json.loads(self.evaluate(request).output)

        self.assertEqual((report["outcome"], report["adoption_scope"], report["export_allowed"]),
                         ("inconclusive", "none", False))
        flags = report["diagnostics"]["evidence_flags"]
        self.assertLessEqual({f"{name}_unverified" for name in GROUPS}, set(flags))
        self.assertNotIn("authority_unverified", flags)
        self.assertEqual([row["verified"] for row in report["facts"]["replications"]], [False])
        self.assertFalse(report["facts"]["channel_qualified"])
        self.assertEqual({row["cost_state"] for row in report["ledger"]["rows"]}, {"unknown"})

    def test_failure_that_the_records_show_is_a_finished_record(self) -> None:
        failed = self.request()
        row = row_of(failed, CANDIDATE)
        failed["outcomes"]["critical_failures"] = [
            {"event_id": "event-1", "assignment_id": row["assignment_id"]}]
        stopped = may_continue(failed["plan"], critical_failure=known(True))
        with self.subTest("another reason stops the same evaluation"):
            answer = self.evaluate(failed, statement={**stopped, "stale_rule": known(True)})
            self.assertRefusedWith(answer, "work_stopped")
            self.assertEqual(json.loads(answer.output)["stops"], ["stale_rule"])
            self.assertEqual(self.saved(), {})

        self.assertEqual(self.evaluate(failed, statement=stopped).code, 0)

        self.assertEqual(self.revision()["report"]["outcome"], "failure")

    def test_every_operation_leaves_all_inputs_unchanged(self) -> None:
        request = self.request()
        calls = []
        for operation, value in (("plan", copy.deepcopy(request["plan"])),
                                 ("size", sizing_request()), ("evaluate", request)):
            arguments = self.prepare(operation, value)
            for index, name in enumerate(("input", "authority", "continuation"), 1):
                path = self.base / f"{operation}-{name}.json"
                (self.base / f"{name}.json").rename(path)
                arguments[index] = f"--{name}={path}"
            calls.append(arguments)
        calls[-1].append(f"--reports={self.reports}")

        def digests() -> dict[str, str]:
            files = [*SCRIPTS.rglob("*"), *(ROOT / "docs").rglob("*"), *self.base.glob("*.json")]
            return {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in files if path.is_file() and "__pycache__" not in path.parts}

        before = digests()
        for arguments in calls:
            done = subprocess.run([sys.executable, "-I", "-B", str(COMMAND), *arguments],
                                  capture_output=True, timeout=60, check=False)
            self.assertEqual(done.returncode, 0, msg=done.stderr)
        self.assertEqual(digests(), before)
        self.assertEqual(list(self.saved()), [self.name_of()])


class EmptyCellCommandTest(CommandCase):
    def test_series_with_a_cell_without_any_task_is_saved_with_its_failure(self) -> None:
        for number, (name, _, request) in enumerate(empty_cell_series()):
            with self.subTest(name):
                self.reports = self.base / f"reports-{number}"
                self.reports.mkdir(mode=0o700)
                request["outcomes"]["critical_failures"].append({
                    "event_id": "event-1",
                    "assignment_id": row_of(request, CANDIDATE)["assignment_id"]})
                answer = self.evaluate(request)
                self.assertEqual(answer.code, 0, answer.note)
                report = self.revision()["report"]
                self.assertEqual((report["outcome"], report["failed_arms"][0]["arm_id"]),
                                 ("failure", CANDIDATE))


class RefusedInputTest(CommandCase):
    def test_invalid_argument_is_refused_before_a_file_is_read(self) -> None:
        valid = self.prepare("evaluate", self.request())
        operation, *options = valid
        given = options[0].split("=", 1)[1]
        cases = {
            "nothing": [], "no operation": options, "another operation": ["run", *options],
            "a missing option": valid[:-1], "a repeated option": [*valid, options[0]],
            "an abbreviation": [operation, f"--in={given}", *options[1:]],
            "an unknown option": [*valid, "--force"], "a value without option": [*valid, given],
            "reports of another operation": ["plan", *options, f"--reports={self.reports}"],
            "no value": [*valid, "--reports"], "a repeated directory": [
                *valid, f"--reports={self.reports}", f"--reports={self.reports}"],
            **{f"path {value!r}": [*valid, f"--reports={value}"]
               for value in ("", "/", "a\0b", "a\nb", "../reports", "a/./b", "\udcff")}}
        for name, arguments in cases.items():
            with (self.subTest(name),
                  mock.patch.object(os, "open", side_effect=AssertionError("a file was opened"))):
                self.assertRefusedWith(self.call(arguments), "arguments_rejected")

    def unusable(self, path: Path) -> Iterator[tuple[str, str, bool]]:
        """Put one unusable thing after another at a path and name its place.

        The last value tells whether the place cannot be opened at all.
        """
        data = path.read_bytes()
        path.unlink()
        yield "missing", str(path), True
        path.mkdir()
        yield "directory", str(path), False
        path.rmdir()
        os.mkfifo(path, 0o600)
        yield "pipe", str(path), False
        path.unlink()
        self.write("other.json", data)
        path.symlink_to("other.json")
        yield "link", str(path), True
        path.unlink()
        path.symlink_to(path.name)
        yield "loop", str(path), True
        path.unlink()
        os.link(self.base / "other.json", path)
        yield "second name", str(path), False
        path.unlink()
        path.write_bytes(data)
        path.chmod(0o640)
        yield "readable by a group", str(path), False
        path.chmod(0o000)
        yield "no permission", str(path), True
        path.chmod(0o600)
        (self.base / "linked").symlink_to(self.base, target_is_directory=True)
        yield "linked parent", str(self.base / "linked" / path.name), True
        (self.base / "linked").unlink()
        yield "file as a parent", str(path / "input.json"), True
        yield "long name", str(self.base / ("n" * 5000)), True
        closed = self.base / "closed"
        closed.mkdir(mode=0o000)
        yield "closed parent", str(closed / path.name), True
        closed.rmdir()

    def test_only_private_regular_files_without_links_are_read(self) -> None:
        rejected = {"input": "input_rejected", "authority": "authority_rejected",
                    "continuation": "continuation_rejected"}
        for index, (name, reason) in enumerate(rejected.items(), 1):
            arguments = self.prepare("plan", make_plan())
            for case, place, is_unavailable in self.unusable(self.base / f"{name}.json"):
                with self.subTest(name, case=case):
                    changed_call = [*arguments]
                    changed_call[index] = f"--{name}={place}"
                    self.assertRefusedWith(self.call(changed_call),
                                           "input_unavailable" if is_unavailable else reason)
            self.assertEqual(self.call(arguments).code, 0)
        with self.subTest("another owner"), mock.patch.object(
                os, "geteuid", return_value=os.geteuid() + 1):
            self.assertRefusedWith(self.call(arguments), "input_rejected")

    def test_content_that_is_no_exact_json_object_is_refused(self) -> None:
        rejected = {"input": "input_rejected", "authority": "authority_rejected",
                    "continuation": "continuation_rejected"}
        for operation, value in (("plan", make_plan()), ("size", sizing_request()),
                                 ("evaluate", self.request())):
            arguments = self.prepare(operation, value)
            for name, reason in rejected.items():
                path = self.base / f"{name}.json"
                data = path.read_bytes()
                kind = re.escape(json.loads(data)["kind"].encode())
                version = b'"schema_version":1'
                cases = {
                    "empty": b"", "text": b"text", "null": b"null", "list": b"[]",
                    "number": b"1", "string": b'"kind"', "no field": b"{}",
                    "a repeated key": data[:-1] + b',"kind":' + b'"x"}',
                    "another kind": re.sub(b'"kind":"' + kind, b'"kind":"other', data),
                    "a list as kind": re.sub(b'"kind":"' + kind + b'"', b'"kind":[]', data),
                    "nonfinite": data[:-1] + b',"extra":NaN}',
                    "a fraction": data.replace(version, b'"schema_version":1.0'),
                    "a flag": data.replace(version, b'"schema_version":true'),
                    "another version": data.replace(version, b'"schema_version":2'),
                    "an unknown field": data[:-1] + b',"extra":1}',
                    "more bytes": data + b"{}", "no UTF-8": data[:-1] + b',"\xff":1}',
                    "half a character": data[:-1] + b',"\\ud800":1}',
                    "deep": b"[" * 100_000 + b"]" * 100_000}
                for case, content in cases.items():
                    with self.subTest(operation, name=name, case=case):
                        self.assertNotEqual(content, data)
                        path.write_bytes(content)
                        self.assertRefusedWith(self.call(arguments), reason)
                path.write_bytes(data)
            self.assertEqual(self.call(arguments).code, 0)

    def test_input_above_its_size_is_refused(self) -> None:
        arguments = self.prepare("plan", make_plan())
        for name, limit, reason in (
                ("input", self.command.INPUT_LIMIT, "input_rejected"),
                ("authority", self.command.DOCUMENT_LIMIT, "authority_rejected"),
                ("continuation", self.command.DOCUMENT_LIMIT, "continuation_rejected")):
            path = self.base / f"{name}.json"
            data = path.read_bytes()
            with self.subTest(name):
                if limit < 1_000_000:  # Trailing space is valid JSON, so only the size differs.
                    path.write_bytes(data.ljust(limit))
                    self.assertEqual(self.call(arguments).code, 0)
                    path.write_bytes(data.ljust(limit + 1))
                else:
                    os.truncate(path, limit + 1)
                self.assertRefusedWith(self.call(arguments), reason)
            path.write_bytes(data)

    def test_malformed_value_of_every_field_has_a_stable_answer(self) -> None:
        for operation, value in (("plan", make_plan()), ("size", sizing_request()),
                                 ("evaluate", self.request())):
            arguments = self.prepare(operation, value)
            for name in ("input", "authority", "continuation"):
                path = self.base / f"{name}.json"
                data = path.read_bytes()
                record = json.loads(data)
                for field in record:
                    for other in (None, [], "secret value", [{"secret value": []}]):
                        if other == record[field]:
                            continue
                        with self.subTest(operation, name=name, field=field, other=other):
                            path.write_bytes(canonical({**record, field: other}))
                            answer = self.call(arguments)
                            if other == [] and answer.code == 0:
                                continue  # Some lists may be empty.
                            self.assertEqual(answer.code, 2)
                            self.assertIn(answer.reason(), self.command.EXIT_CODES)
                            self.assertNotIn(b"secret", answer.output)
                path.write_bytes(data)

    def test_request_above_a_work_limit_has_its_own_code(self) -> None:
        for operation in ("size", "evaluate"):
            plan = make_plan()
            plan["statistics"]["draws"] = 9_000_000
            authorize(plan)
            value = sizing_request(plan) if operation == "size" else make_request(plan)
            with self.subTest(operation):
                self.assertRefusedWith(self.call(self.prepare(operation, value)), "work_limit")
        plan = make_plan()
        plan["statistics"]["simulations"] = 9_000_000
        with self.subTest("before the first estimate"), mock.patch.object(
                planning, "calibrate", side_effect=AssertionError("an estimate was made")):
            self.assertRefusedWith(self.call(self.prepare("size", sizing_request(plan))),
                                   "work_limit")
        with self.subTest("plan"), mock.patch.object(
                importlib.import_module("economics_view"), "MAX_ARMS", 2):
            self.assertRefusedWith(self.call(self.prepare("plan", make_plan())), "work_limit")

    def test_sizing_needs_the_table_that_the_plan_binds(self) -> None:
        other = calibration_table([(1, 2), (3, 4), (5, 6)])
        for table in (None, other):
            with self.subTest(is_absent=table is None):
                self.assertRefusedWith(self.call(self.prepare("size", sizing_request(
                    calibration=table))), "input_rejected")
        plan = make_plan("calibration")
        plan["statistics"]["calibration_digest"] = None
        self.assertRefusedWith(self.call(self.prepare("size", sizing_request(
            plan, calibration=None))), "input_rejected")


class AuthorityTest(CommandCase):
    def values(self) -> Iterator[tuple[str, Json, Json]]:
        yield "plan", (plan := make_plan()), plan
        yield "size", (sizing := sizing_request()), sizing["plan"]
        yield "evaluate", (request := self.request()), request["plan"]

    def test_authority_of_another_plan_or_scope_is_refused(self) -> None:
        def rebound(plan: Json, **changes: Any) -> Json:
            """Change a document and let the plan name its new digest."""
            document = {**authorize(plan), **changes}
            plan["authority"]["digest"] = content_digest(document)
            return document

        def unnamed(plan: Json) -> Json:
            """Return a document whose digest the plan does not name."""
            document = authorize(plan)
            plan["authority"]["digest"] = sha("other")
            return document

        other = authorize(make_plan(series_id="series-9"))["plan_digest"]
        cases: dict[str, Callable[[Json], Json]] = {
            "of another plan": lambda plan: authorize(copy.deepcopy(plan), authority_id="other"),
            "that names another plan": lambda plan: rebound(plan, plan_digest=other),
            "that names the final plan": lambda plan: rebound(
                plan, plan_digest=protocol.plan_digest(plan)),
            "with another ID": lambda plan: rebound(plan, authority_id="authority-9"),
            "with a larger budget": lambda plan: rebound(plan, budget="51"),
            "that expires later": lambda plan: rebound(plan, expires_at="2101-01-01T00:00:00Z"),
            "with other operations": lambda plan: rebound(plan, operations=[
                "evaluate", "plan", "size"]),
            "with one more field": lambda plan: rebound(plan, note="x"),
            "of another kind": lambda plan: rebound(plan, kind="economics_permission"),
            "whose digest differs": unnamed}
        for name, make in cases.items():
            for operation, value, plan in self.values():
                with self.subTest(operation, authority=name):
                    authority = make(plan)
                    self.assertRefusedWith(self.call(self.prepare(
                        operation, value, authority=authority)), "authority_rejected")

    def test_operation_that_the_authority_does_not_name_is_refused(self) -> None:
        for operation, value, plan in self.values():
            others = sorted({"plan", "size", "evaluate", "repeat"} - {operation})
            with self.subTest(operation):
                authority = authorize(plan, operations=others)
                self.assertRefusedWith(self.call(self.prepare(
                    operation, value, authority=authority)), "authority_rejected")
                authority = authorize(plan, operations=[operation])
                self.assertEqual(self.call(self.prepare(
                    operation, value, authority=authority)).code, 0)

    def test_authority_ends_exactly_at_its_expiry(self) -> None:
        end = datetime(2030, 1, 20, tzinfo=timezone.utc)
        elsewhere = timezone(timedelta(hours=5))
        for operation, value, plan in self.values():
            authority = authorize(plan, expires_at="2030-01-20T00:00:00.000Z")
            arguments = self.prepare(operation, value, authority=authority)
            for moment in (end, end + timedelta(days=9), end.astimezone(elsewhere)):
                with self.subTest(operation, moment=moment):
                    self.assertRefusedWith(self.call(arguments, lambda: moment),
                                           "authority_expired")
            last = (end - timedelta(microseconds=1)).astimezone(elsewhere)
            with self.subTest(operation, moment=last):
                self.assertEqual(self.call(arguments, lambda: last).code, 0)

    def test_every_stop_reason_ends_every_operation(self) -> None:
        cases: dict[str, tuple[Json, str]] = {
            **{name: ({name: known(True)}, name) for name in STOP_FACTS},
            **{f"unknown {name}": ({name: unknown("not_checked")}, "continuation_unknown")
               for name in (*STOP_FACTS, "spent")},
            "spent": ({"spent": known("50")}, "budget_spent"),
            "overspent": ({"spent": known("50.01")}, "budget_spent")}
        for operation, value, plan in self.values():
            for name, (changes, reason) in cases.items():
                with self.subTest(operation, stop=name):
                    authority = authorize(plan)
                    answer = self.call(self.prepare(operation, value, authority=authority,
                                                    statement=may_continue(plan, **changes)))
                    self.assertRefusedWith(answer, "work_stopped")
                    self.assertEqual(json.loads(answer.output)["stops"], [reason])

    def test_shown_failure_is_saved_despite_a_stated_stop_but_never_without_authority(self) -> None:
        request = self.request()
        row = row_of(request, CANDIDATE)
        request["outcomes"]["critical_failures"] = [
            {"event_id": "event-1", "assignment_id": row["assignment_id"]}]
        plan = request["plan"]
        stopped = may_continue(plan, critical_failure=known(True))
        document = self.base / "authority.json"
        moments = [NOW]
        end = datetime(2100, 1, 1, tzinfo=timezone.utc)
        cases: dict[str, tuple[Json, Callable[[], object], str]] = {
            "expired": ({"clock": lambda: end}, lambda: None, "authority_expired"),
            "foreign": ({"authority": authorize(copy.deepcopy(plan), budget="49")}, lambda: None,
                        "authority_rejected"),
            "expired before the save": ({"clock": lambda: moments[-1]},
                                        lambda: moments.append(end), "authority_expired"),
            "revoked before the save": ({}, document.unlink, "input_unavailable"),
            "replaced before the save": ({}, lambda: self.write("authority.json", authorize(
                copy.deepcopy(plan), budget="49")), "authority_rejected")}
        for name, (options, action, reason) in cases.items():
            with self.subTest(name), self.after_report(action):
                self.assertRefusedWith(self.evaluate(request, statement=stopped, **options),
                                       reason)
                self.assertEqual(self.saved(), {})

        self.assertEqual(self.evaluate(request, statement=stopped).code, 0)
        self.assertEqual(self.revision()["report"]["outcome"], "failure")

    def test_smaller_budget_of_plan_and_authority_counts(self) -> None:
        plan = make_plan()
        plan["limits"]["budget"] = "40"
        authority = authorize(plan)
        for spent, code in (("39.99", 0), ("40", 2)):
            with self.subTest(spent):
                self.assertEqual(self.call(self.prepare(
                    "plan", plan, authority=authority,
                    statement=may_continue(plan, spent=known(spent)))).code, code)

    def test_statement_about_another_plan_or_with_an_unclear_value_is_refused(self) -> None:
        plan = make_plan()
        authority = authorize(plan)
        for name, changes in {
                "another plan": {"plan_digest": sha("other")},
                **{f"value {value!r}": {"stale_rule": value} for value in (
                    False, "false", known("false"), known(0), {"value": None, "reason": None},
                    {"value": False, "reason": "x"})},
                "a number as amount": {"spent": known(10)}, "a sign": {"spent": known("-1")},
                "a repeated expense": {"expense_ids": ["x-1", "x-1"]},
                "a budget of its own": {"budget": known("1000")}}.items():
            with self.subTest(name):
                self.assertRefusedWith(self.call(self.prepare(
                    "plan", plan, authority=authority, statement=may_continue(plan, **changes))),
                    "continuation_rejected")

    def test_refused_work_leaves_every_saved_revision_unchanged(self) -> None:
        for number in (1, 2):
            self.assertEqual(self.evaluate(self.request(number)).code, 0)
        before = self.saved()
        self.assertEqual(self.revision()["report"]["ledger"]["investment"]["expense_ids"],
                         ["x-pilot"])
        for number in (2, 3):  # A retry of a saved revision and a new one
            request = self.request(number)
            plan = request["plan"]
            foreign = authorize(copy.deepcopy(plan), budget="49")
            for name, reason, options in (
                    ("expired", "authority_expired",
                     {"clock": lambda: datetime(2100, 1, 1, tzinfo=timezone.utc)}),
                    ("foreign", "authority_rejected", {"authority": foreign}),
                    ("spent", "work_stopped", {"statement": may_continue(
                        plan, spent=known("50"))}),
                    ("stopped", "work_stopped", {"statement": may_continue(
                        plan, missed_approval=known(True))})):
                with self.subTest(name, revision=number):
                    self.assertRefusedWith(self.evaluate(request, **options), reason)
                    self.assertEqual(self.saved(), before)

    def test_permission_is_checked_again_directly_before_a_result(self) -> None:
        def replace(name: str, **changes: Any) -> None:
            path = self.base / f"{name}.json"
            self.write(f"{name}.json", {**json.loads(path.read_bytes()), **changes})

        moments = [NOW]
        actions: dict[str, tuple[Callable[[], object], str]] = {
            "revoked": (lambda: (self.base / "authority.json").unlink(), "input_unavailable"),
            "replaced": (lambda: replace("authority", budget="51"), "authority_rejected"),
            "expired": (lambda: moments.append(datetime(2100, 1, 1, tzinfo=timezone.utc)),
                        "authority_expired"),
            "stopped": (lambda: replace("continuation", stale_rule=known(True)), "work_stopped"),
            "failed": (lambda: replace("continuation", critical_failure=known(True)),
                       "work_stopped")}
        for is_saved in (False, True):
            if is_saved:
                self.assertEqual(self.evaluate(self.request()).code, 0)
            before = self.saved()
            for name, (action, reason) in actions.items():
                for options in ([], [f"--reports={self.reports}"]):
                    with self.subTest(name, is_saved=is_saved, options=options):
                        moments[:] = [NOW]
                        arguments = [*self.prepare("evaluate", self.request()), *options]
                        with self.after_report(action):
                            answer = self.call(arguments, lambda: moments[-1])
                        self.assertRefusedWith(answer, reason)
                        self.assertEqual(self.saved(), before)

    def test_no_calculation_starts_without_permission(self) -> None:
        calculations = {"plan": (protocol, "build_register"), "size": (planning, "calibrate"),
                        "evaluate": (golden, "absolute_savings_view")}
        for operation, value, plan in self.values():
            arguments = self.prepare(operation, value)
            stopped = "critical_failure" if operation != "evaluate" else "stale_rule"
            with (self.subTest(operation), mock.patch.object(
                    *calculations[operation], side_effect=AssertionError("work has started"))):
                self.assertRefusedWith(self.call(
                    arguments, lambda: datetime(2100, 1, 1, tzinfo=timezone.utc)),
                    "authority_expired")
                self.write("continuation.json", may_continue(plan, **{stopped: known(True)}))
                self.assertRefusedWith(self.call(arguments), "work_stopped")

    def test_every_operation_checks_both_documents_again_before_its_result(self) -> None:
        end = datetime(2100, 1, 1, tzinfo=timezone.utc)
        moments = [NOW]

        def stop(**changes: Any) -> None:
            path = self.base / "continuation.json"
            self.write(path.name, {**json.loads(path.read_bytes()), **changes})

        actions: dict[str, tuple[Callable[[], object], str]] = {
            "expired": (lambda: moments.append(end), "authority_expired"),
            "revoked": (lambda: (self.base / "authority.json").unlink(), "input_unavailable"),
            "replaced": (lambda: self.write("authority.json", authorize(make_plan(), budget="49")),
                         "authority_rejected"),
            "withdrawn": (lambda: (self.base / "continuation.json").unlink(), "input_unavailable"),
            "stopped": (lambda: stop(missed_approval=known(True)), "work_stopped"),
            "failed": (lambda: stop(critical_failure=known(True)), "work_stopped"),
            "spent": (lambda: stop(spent=known("50")), "work_stopped")}
        calculations = {"plan": (protocol, "build_register"), "size": (planning, "select_size"),
                        "evaluate": (golden, "absolute_savings_view")}
        self.assertEqual(set(calculations), set(self.command.OPERATIONS))
        for operation, value, plan in self.values():
            module, name = calculations[operation]
            for case, (action, reason) in actions.items():
                with self.subTest(operation, meanwhile=case):
                    moments[:] = [NOW]
                    arguments = self.prepare(operation, value)
                    calculate = getattr(module, name)

                    def calculated(*given: Any, **options: Any) -> Any:
                        result = calculate(*given, **options)
                        action()
                        return result

                    with mock.patch.object(module, name, calculated):
                        answer = self.call(arguments, lambda: moments[-1])
                    self.assertRefusedWith(answer, reason)


class RevisionTest(CommandCase):
    def test_revisions_are_private_files_linked_to_their_predecessors(self) -> None:
        for number in (1, 2, 3):
            request = self.request(number)
            old = self.saved()
            with self.subTest(number):
                answer = self.evaluate(request)

                report = view(request, only_authority(request))
                self.assertEqual((answer.code, answer.output), (0, canonical(report) + b"\n"))
                name = self.name_of(number)
                data = (self.reports / name).read_bytes()
                self.assertEqual(answer.note, "workflow economics: saved "
                                 f"{name} {hashlib.sha256(data).hexdigest()}\n")
                document = self.revision(number)
                self.assertEqual(document["report"], report)
                last = old.get(self.name_of(number - 1))
                self.assertEqual(document["predecessor_sha256"],
                                 None if last is None else hashlib.sha256(last).hexdigest())
                self.assertEqual(self.saved(), {**old, name: data})
                self.assertEqual((self.reports / name).stat().st_mode & 0o7777, 0o600)

    def test_series_of_one_name_in_two_projects_have_own_files(self) -> None:
        for project in ("project-1", "project-2"):
            plan = make_plan(project_id=project)
            authorize(plan)
            self.assertEqual(self.evaluate(make_request(plan)).code, 0)
        self.assertEqual(len(self.saved()), 2)

    def test_equal_retry_returns_the_saved_revision(self) -> None:
        for number in (1, 2):
            first = self.evaluate(self.request(number))
        path = self.reports / self.name_of(2)
        before, info = self.saved(), path.stat()
        for number, name in ((2, "last"), (1, "first")):
            with self.subTest(name):
                again = self.evaluate(self.request(number))

                self.assertEqual(again.code, 0)
                self.assertRegex(again.note, r"\Aworkflow economics: existing \S+ [0-9a-f]{64}\n\Z")
                self.assertEqual(self.saved(), before)
        self.assertEqual(self.evaluate(self.request(2)).output, first.output)
        self.assertEqual((path.stat().st_ino, path.stat().st_mtime_ns),
                         (info.st_ino, info.st_mtime_ns))

    def test_different_bytes_of_one_revision_are_a_conflict(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        before = self.saved()

        answer = self.evaluate(self.request(channel=unknown("failed")))

        self.assertRefusedWith(answer, "revision_conflict")
        self.assertEqual(self.saved(), before)

    def test_revision_without_its_predecessor_is_refused(self) -> None:
        self.assertRefusedWith(self.evaluate(self.request(2)), "predecessor_missing")
        self.assertRefusedWith(self.evaluate(self.request(9_000_000)), "predecessor_missing")
        self.assertEqual(self.saved(), {})
        for number in (1, 2):
            self.assertEqual(self.evaluate(self.request(number)).code, 0)
        (self.reports / self.name_of(1)).unlink()
        before = self.saved()
        self.assertRefusedWith(self.evaluate(self.request(3)), "predecessor_missing")
        self.assertEqual(self.saved(), before)

    def test_removed_revision_is_not_replaced_while_a_later_one_exists(self) -> None:
        for number in (1, 2, 3):
            self.assertEqual(self.evaluate(self.request(number)).code, 0)
        for number, options in ((3, {}), (2, {"channel": unknown("failed")}), (1, {}),
                                (1, {"channel": unknown("failed")})):
            path = self.reports / self.name_of(number)
            data = path.read_bytes()
            path.unlink()
            before = self.saved()
            with self.subTest(number, options=options):
                answer = self.evaluate(self.request(number, **options))
                if number == 3:
                    self.assertEqual(answer.code, 0)
                else:
                    self.assertRefusedWith(answer, "revision_conflict")
                    self.assertEqual(self.saved(), before)
            path.write_bytes(data)
            path.chmod(0o600)

    def test_new_revision_has_a_size_limit(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        path = self.reports / self.name_of()
        size = path.stat().st_size
        path.unlink()
        with mock.patch.object(self.command, "REVISION_LIMIT", size - 1):
            self.assertRefusedWith(self.evaluate(self.request()), "work_limit")
            self.assertEqual(self.saved(), {})
        with mock.patch.object(self.command, "REVISION_LIMIT", size):
            self.assertEqual(self.evaluate(self.request()).code, 0)

    def test_changed_or_foreign_predecessor_is_refused(self) -> None:
        for number in (1, 2):
            self.assertEqual(self.evaluate(self.request(number)).code, 0)
        plan = make_plan(series_id="series-9")
        authorize(plan)
        self.assertEqual(self.evaluate(make_request(plan)).code, 0)
        foreign = next(data for name, data in self.saved().items()
                       if name not in (self.name_of(1), self.name_of(2)))
        good = self.saved()
        first, last = (self.reports / self.name_of(number) for number in (1, 2))

        def edited(path: Path, **changes: Any) -> Callable[[], object]:
            document = {**json.loads(good[path.name]), **changes}
            return lambda: path.write_bytes(canonical(document) + b"\n")

        def linked() -> None:
            last.rename(self.base / "moved.json")
            last.symlink_to(self.base / "moved.json")

        report = json.loads(good[last.name])["report"]
        cases: dict[str, Callable[[], object]] = {
            "another first revision": edited(first, report={**json.loads(good[first.name])[
                "report"], "input_digest": sha("other")}),
            "no link": edited(last, predecessor_sha256=None),
            "a link of the first revision": edited(first, predecessor_sha256=sha("x")),
            "another link": edited(last, predecessor_sha256=sha("x")),
            "another number": edited(last, revision=1),
            "another number of its report": edited(last, report={**report, "revision": 7}),
            "another kind": edited(last, kind="economics_report"),
            "one more field": edited(last, note="x"),
            "a report that contradicts itself": edited(last, report={
                **report, "outcome": "local_only"}),
            "another series": lambda: last.write_bytes(foreign),
            "other spelling": lambda: last.write_bytes(good[last.name] + b"\n"),
            "no JSON": lambda: last.write_bytes(b"{"), "nothing": lambda: last.write_bytes(b""),
            "readable by others": lambda: last.chmod(0o644),
            "unreadable": lambda: last.chmod(0o000), "a link to a file": linked}
        request = self.request(3)
        for name, change in cases.items():
            with self.subTest(name):
                change()
                self.assertRefusedWith(self.evaluate(request), "predecessor_rejected")
                self.assertFalse((self.reports / self.name_of(3)).exists())
            for path in (first, last):
                path.unlink()
                path.write_bytes(good[path.name])
                path.chmod(0o600)
        self.assertEqual(self.evaluate(request).code, 0)

    def test_single_predecessor_must_be_the_first_revision_of_this_series(self) -> None:
        plan = make_plan(series_id="series-9")
        authorize(plan)
        self.assertEqual(self.evaluate(make_request(plan)).code, 0)
        foreign = next(self.reports.iterdir())
        path = self.reports / self.name_of()
        foreign.rename(path)
        self.assertRefusedWith(self.evaluate(self.request(2)), "predecessor_rejected")
        path.unlink()
        self.assertEqual(self.evaluate(self.request()).code, 0)
        path.write_bytes(canonical({**self.revision(), "predecessor_sha256": sha("x")}) + b"\n")
        self.assertRefusedWith(self.evaluate(self.request(2)), "predecessor_rejected")

    def test_retry_also_needs_an_unchanged_history(self) -> None:
        for number in (1, 2):
            self.assertEqual(self.evaluate(self.request(number)).code, 0)
        (self.reports / self.name_of(1)).unlink()

        self.assertRefusedWith(self.evaluate(self.request(2)), "predecessor_missing")


@functools.cache
def _trial_report(name: str, kind: str) -> bytes:
    """Report on one trial whose records show a finding of this kind."""
    request = make_request(replication_plan(name))
    verify: Callable[[Json], bool] = accept
    if kind.startswith("saving"):
        for item in request["ledger_input"]["expenses"]:
            item["costs"][0]["value"] = "4" if item["purpose"] == "one_time" else "9"
    if kind == "saving unknown":
        verify = refusing(request["ledger_input"]["expenses"][0])
    if kind.startswith("worse"):
        for row in request["outcomes"]["rows"]:
            if row["arm_id"] == CANDIDATE:
                row["rework"] = known(3)
    if kind == "worse unknown":
        for row in request["outcomes"]["rows"]:
            if row["arm_id"] == CANDIDATE:
                row["rework"] = unknown("timeout")
    if kind.startswith("harm"):
        request = with_harm(request, {CANDIDATE: [1]},
                            count=unknown("timeout") if kind == "harm unknown" else known(1))
    if kind.endswith("incomplete"):
        def verify(record: Json) -> bool:
            return record.get("group") != "audit"
    for arm in (CONTROL, CANDIDATE):
        if kind.endswith(arm):
            row = next(row for row in planned_rows(request) if row["arm_id"] == arm)
            request["outcomes"]["critical_failures"] = [
                {"event_id": "event-1", "assignment_id": row["assignment_id"]}]
    return canonical(view(confirmed(request), verify))


@functools.cache
def _renamed_report(names: tuple[str, str, str], failed: str | None) -> bytes:
    """Report on one trial whose control, shadow and candidate have these names."""
    text = canonical(replication_plan()).decode()
    for number, name in enumerate((CONTROL, SHADOW, CANDIDATE)):
        text = text.replace(f'"{name}"', f'"new-{number}"')
    for number, name in enumerate(names):
        text = text.replace(f'"new-{number}"', f'"{name}"')
    plan = json.loads(text)
    plan["arms"].sort(key=lambda arm: arm["arm_id"])
    plan["contrast"]["required_arms"].sort()
    request = make_request(plan, lambda row: 9)
    if failed is not None:
        row = next(row for row in planned_rows(request) if row["arm_id"] == failed)
        request["outcomes"]["critical_failures"] = [
            {"event_id": "event-1", "assignment_id": row["assignment_id"]}]
    # More rework of the candidate is a second finding, which stays in every trial.
    for row in request["outcomes"]["rows"]:
        if row["arm_id"] == names[2]:
            row["rework"] = known(3)
    return canonical(view(confirmed(request)))


def renamed(names: tuple[str, str, str], failed: str | None) -> Json:
    return replication(report=known(json.loads(_renamed_report(names, failed))),
                       plan=unknown("unavailable"))


def trial(kind: str, name: str = "2") -> Json:
    return replication(name, report=known(json.loads(_trial_report(name, kind))))


class KeptFindingTest(CommandCase):
    """What a new revision says about the replications of its predecessor."""

    def reasons(self, item: Json) -> set[str]:
        return set(item["report"]["value"]["reasons"])

    def assertSecond(self, older: list[Json], newer: list[Json], reason: str | None) -> None:
        """Save a first revision, try a second one and compare the answer."""
        for path in self.reports.iterdir():
            path.unlink()
        self.assertEqual(self.evaluate(self.request(replications=older)).code, 0)
        before = self.saved()

        answer = self.evaluate(self.request(2, replications=newer))

        if reason is None:
            self.assertEqual(answer.code, 0, msg=answer.note)
            return
        self.assertRefusedWith(answer, reason)
        self.assertEqual(self.saved(), before)

    def test_replication_of_the_predecessor_cannot_be_left_out(self) -> None:
        failed, passed = trial(CANDIDATE), trial("good", "3")
        running = replication("4", reason="running")
        for name, older, newer in (
                ("a failed one", [failed, passed], [passed]),
                ("a successful one", [failed, passed], [failed]),
                ("an unfinished one", [running], []),
                ("one under another ID", [failed], [{**failed, "replication_id": "other"}])):
            with self.subTest(name):
                self.assertSecond(older, newer, "replication_removed")

    def test_finished_report_cannot_become_null(self) -> None:
        for kind in ("good", CANDIDATE):
            with self.subTest(kind):
                self.assertSecond([trial(kind)], [replication("2", reason="unavailable")],
                                  "replication_finding_lost")

    def test_adverse_finding_cannot_disappear_or_become_unknown(self) -> None:
        low = "savings_not_above_threshold"
        self.assertLessEqual({"safeguard_worse"}, self.reasons(trial("worse")))
        self.assertLessEqual({"safeguard_unknown"}, self.reasons(trial("worse unknown")))
        self.assertNotIn("safeguard_worse", self.reasons(trial("worse unknown")))
        self.assertLessEqual({"safeguard_worse", "evidence_incomplete"},
                             self.reasons(trial("worse incomplete")))
        self.assertIn(low, self.reasons(trial("saving low")))
        self.assertIn("threshold_missing", self.reasons(trial("saving unknown")))
        self.assertIn(low, self.reasons(trial(f"saving {CONTROL}")))
        for before, after in (
                ("worse", "good"), ("worse", "worse unknown"), ("saving low", "good"),
                ("harm", "good"), ("harm", "harm unknown"), ("harm", "harm incomplete"),
                ("saving low", "saving unknown"), (CANDIDATE, "good"), (CONTROL, "good"),
                (CONTROL, CANDIDATE), (f"worse {CANDIDATE}", "worse"),
                (f"worse {CANDIDATE}", CANDIDATE),
                # The reason stays, but it does not speak against the candidate any more.
                ("worse", "worse incomplete"), ("saving low", f"saving {CONTROL}"),
                ("saving incomplete", f"saving {CONTROL}"), (f"saving {CONTROL}", CONTROL)):
            with self.subTest(before, after=after):
                self.assertSecond([trial(before)], [trial(after)], "replication_finding_lost")

    def test_finding_stays_with_the_name_and_the_role_of_its_arm(self) -> None:
        names = (CONTROL, SHADOW, CANDIDATE)
        swapped, other = (CANDIDATE, SHADOW, CONTROL), ("arm-x", "arm-y", "arm-z")
        lost = "replication_finding_lost"
        first = renamed(names, CANDIDATE)
        for name, older, newer, reason in (
                ("the failed arm is the control now", first, renamed(swapped, CANDIDATE), lost),
                ("another arm failed", first, renamed(names, SHADOW), lost),
                ("the control failed", renamed(names, CONTROL), renamed(swapped, CONTROL), lost),
                ("no arm failed", first, renamed(other, None), lost),
                ("only the names changed", first, renamed(other, "arm-z"), lost),
                ("the names were swapped", first, renamed(swapped, CONTROL), lost),
                ("the renamed control failed", renamed(names, CONTROL),
                 renamed(other, "arm-x"), lost),
                ("nothing changed", first, renamed(names, CANDIDATE), None),
                ("arms without a finding have other names", renamed(names, None),
                 renamed(other, None), None)):
            with self.subTest(name):
                self.assertIn("safeguard_worse", self.reasons(newer))
                self.assertEqual(older["candidate_digest"], newer["candidate_digest"])
                self.assertSecond([older], [newer], reason)

    def test_failure_cannot_move_between_two_candidates(self) -> None:
        def report(*arms: str) -> Json:
            return {"value": {"outcome": "failure", "evidence_complete": True,
                              "reasons": ["critical_failure", "stage_not_confirmatory"],
                              "failed_arms": [{"arm_id": arm, "role": "candidate",
                                               "reasons": ["critical_failure"]} for arm in arms]},
                    "reason": None}

        def has_lost(older: Json, newer: Json) -> bool:
            row = {"project_id": "project-2", "candidate_digest": sha("candidate")}
            return cast(bool, self.command._has_lost({**row, "report": older},
                                                     {**row, "report": newer}))

        both = report("arm-b", "arm-c")
        self.assertTrue(has_lost(report("arm-b"), report("arm-c")))
        self.assertTrue(has_lost(both, report("arm-c")))
        self.assertTrue(has_lost(both, report("arm-x", "arm-y")))
        self.assertFalse(has_lost(both, report("arm-c", "arm-b")))
        self.assertFalse(has_lost(report("arm-b"), both))

    def test_trial_cannot_move_to_another_candidate_or_project(self) -> None:
        running = replication("2", reason="running", plan=unknown("unavailable"))
        for field, value in (("candidate_digest", sha("other")), ("project_id", "project-9")):
            with self.subTest(field):
                self.assertSecond([running], [{**running, field: value}],
                                  "replication_finding_lost")

    def test_new_and_worse_findings_are_accepted_in_any_order(self) -> None:
        good, failed = trial("good"), trial(CANDIDATE, "3")
        running = replication("2", reason="running")
        for name, older, newer in (
                ("equal in another order", [good, failed], [failed, good]),
                ("one more trial", [good], [failed, good]),
                ("a finished trial", [running], [good]), ("a stopped trial", [running], [
                    replication("2", reason="stopped")]),
                ("a new finding", [good], [trial("worse")]),
                ("a new finding of harm", [good], [trial("harm")]),
                ("a second finding", [trial("worse")], [trial(f"worse {CANDIDATE}")]),
                ("a proven finding", [trial("worse incomplete")], [trial("worse")])):
            with self.subTest(name):
                self.assertSecond(older, newer, None)

    def test_only_the_direct_predecessor_is_compared_with_the_new_report(self) -> None:
        self.assertEqual(self.evaluate(self.request(replications=[])).code, 0)
        failed = trial(CANDIDATE)
        self.assertEqual(self.evaluate(self.request(2, replications=[failed])).code, 0)
        self.assertRefusedWith(self.evaluate(self.request(3)), "replication_removed")
        self.assertEqual(self.evaluate(self.request(3, replications=[failed])).code, 0)


class KeptPlanTest(CommandCase):
    """Every revision of a series keeps the plan that was frozen first."""

    def second(self, revision: int = 2, *path: Any, value: Any = None, **changes: Any) -> Json:
        """Return the request of a later revision whose plan has one other value."""
        plan = make_plan(blocks=2, revision=revision)
        if path:
            plan = changed(plan, *path, value=value)
        authorize(plan, **changes)
        return make_request(plan)

    def test_other_frozen_content_or_time_is_refused(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        before = self.saved()
        for path, value in (
                (("limits", "max_mean_delay_ms"), known(10_000)), (("limits", "budget"), "99"),
                (("limits", "max_attempts"), 4), (("safeguards", 1, "margin"), "0.98"),
                (("safeguards", 0, "hard"), False), (("contrast", "forecast"), "Other"),
                (("economics", "acceptance_forecast"), known(30)),
                (("holdout", "family"), "family-3"), (("statistics", "seed"), 8),
                (("frozen_at",), "2030-01-01T00:00:00.001Z"),
                (("frozen_at",), "2029-12-31T00:00:00Z")):
            with self.subTest(path, value=value):
                answer = self.evaluate(self.second(2, *path, value=value))
                self.assertRefusedWith(answer, "plan_changed")
                self.assertEqual(self.saved(), before)
        self.assertEqual(self.evaluate(self.second()).code, 0)

    def test_other_notation_order_or_authority_is_the_same_plan(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        for number, options in enumerate((
                {"path": ("frozen_at",), "value": "2030-01-01T00:00:00.000Z"},
                {"path": ("safeguards",), "value": make_plan(blocks=2)["safeguards"][::-1]},
                {"budget": "45", "expires_at": "2099-01-01T00:00:00Z"}), 2):
            path = options.pop("path", ())
            with self.subTest(number):
                answer = self.evaluate(self.second(number, *path, **options))
                self.assertEqual(answer.code, 0, msg=answer.note)

    def test_later_evidence_makes_the_next_revision(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        request = self.second()
        request["ledger_input"]["expenses"].append(expense(
            "x-invoice", "1", row_of(request, CONTROL)["assignment_id"],
            observed_at="2030-01-06T00:00:00Z"))
        self.assertEqual(self.evaluate(request).code, 0)
        first, second = (self.revision(number)["report"] for number in (1, 2))
        for name in ("frozen_at", "frozen_digest", "outcome"):
            self.assertEqual(first[name], second[name])

    def test_every_earlier_revision_is_compared(self) -> None:
        for number in (1, 2):
            self.assertEqual(self.evaluate(self.request(number)).code, 0)
        paths = [self.reports / self.name_of(number) for number in (1, 2)]
        good = [path.read_bytes() for path in paths]
        for field, value in (("frozen_digest", sha("x")), ("frozen_at", "2030-01-01T00:00:01Z")):
            for number in (0, 1):
                with self.subTest(field, number=number + 1):
                    documents = [json.loads(data) for data in good]
                    documents[number]["report"][field] = value
                    first = canonical(documents[0]) + b"\n"
                    documents[1]["predecessor_sha256"] = hashlib.sha256(first).hexdigest()
                    paths[0].write_bytes(first)
                    paths[1].write_bytes(canonical(documents[1]) + b"\n")
                    before = self.saved()
                    self.assertRefusedWith(self.evaluate(self.request(3)), "plan_changed")
                    self.assertEqual(self.saved(), before)
        for path, data in zip(paths, good):
            path.write_bytes(data)
        self.assertEqual(self.evaluate(self.request(3)).code, 0)


class StorageTest(CommandCase):
    def test_directory_that_is_not_private_or_not_real_is_refused(self) -> None:
        arguments = self.prepare("evaluate", self.request())
        shared, plain, closed = (self.base / name for name in ("shared", "plain", "closed"))
        shared.mkdir(mode=0o700)
        shared.chmod(0o750)
        plain.write_bytes(b"")
        closed.mkdir(mode=0o700)
        (closed / "inner").mkdir(mode=0o700)
        closed.chmod(0o000)
        self.addCleanup(closed.chmod, 0o700)
        (self.base / "link").symlink_to(self.reports, target_is_directory=True)
        (self.base / "parent").symlink_to(self.base, target_is_directory=True)
        (self.base / "loop").symlink_to("loop")
        for place in (shared, plain, closed, closed / "inner", plain / "reports", *(
                self.base / name for name in ("link", "loop", "parent/reports", "absent",
                                              "n" * 5000))):
            with self.subTest(place.name[:20], parent=place.parent.name):
                self.assertRefusedWith(self.call([*arguments, f"--reports={place}"]),
                                       "reports_rejected")
        self.assertEqual((self.saved(), list(shared.iterdir())), ({}, []))
        with self.subTest("another owner"), mock.patch.object(
                os, "geteuid", return_value=os.geteuid() + 1):
            self.assertEqual(self.call([*arguments, f"--reports={self.reports}"]).code, 2)

    def test_other_spelling_of_one_directory_finds_the_same_revision(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        before = self.saved()
        other = self.base / "REPORTS"
        places = [f"{self.reports}/", f"{self.base}//reports",
                  *([str(other)] if other.exists() else [])]
        for place in places:
            with self.subTest(place.rsplit("/", 2)[-2:]):
                answer = self.call([*self.prepare("evaluate", self.request()),
                                    f"--reports={place}"])
                self.assertEqual(answer.code, 0)
                self.assertIn(" existing ", answer.note)
                self.assertEqual(self.saved(), before)

    def test_unrelated_entries_of_the_directory_are_ignored(self) -> None:
        (self.reports / "loop").symlink_to("loop")
        (self.reports / "closed").mkdir(mode=0o000)
        (self.reports / f"{self.name_of(2)}.tmp").write_bytes(b"x")
        self.assertEqual(self.evaluate(self.request()).code, 0)
        self.revision()

    def test_directory_that_moves_during_the_evaluation_is_refused(self) -> None:
        moved = self.base / "moved"

        def replace() -> None:
            self.reports.rename(moved)
            self.reports.mkdir(mode=0o700)

        for name, action in (("replaced", replace), ("opened", lambda: self.reports.chmod(0o755))):
            with self.subTest(name), self.after_report(action):
                self.assertRefusedWith(self.evaluate(self.request()), "reports_rejected")
                self.assertEqual((self.saved(), list(moved.iterdir())), ({}, []))

    def test_name_of_a_revision_that_is_no_saved_file_is_a_conflict(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        path, elsewhere = self.reports / self.name_of(), self.base / "elsewhere.json"
        data = path.read_bytes()
        path.unlink()
        makers: dict[str, Callable[[], object]] = {
            "a dangling link": lambda: path.symlink_to(elsewhere),
            "a loop": lambda: path.symlink_to(path.name),
            "a link to equal bytes": lambda: (self.write("equal.json", data),
                                              path.symlink_to(self.base / "equal.json")),
            "a second name of equal bytes": lambda: os.link(self.base / "equal.json", path),
            "a directory": path.mkdir, "a pipe": lambda: os.mkfifo(path, 0o600),
            "equal bytes that others can read": lambda: (path.write_bytes(data), path.chmod(0o644)),
            "equal bytes that nobody can read": lambda: (path.write_bytes(data), path.chmod(0)),
            "a part of the bytes": lambda: (path.write_bytes(data[:-9]), path.chmod(0o600)),
            "an empty file": lambda: (path.write_bytes(b""), path.chmod(0o600))}
        for name, make in makers.items():
            with self.subTest(name):
                make()
                self.assertRefusedWith(self.evaluate(self.request()), "revision_conflict")
                self.assertFalse(elsewhere.exists())
                self.assertTrue(os.path.lexists(path))
            path.rmdir() if path.is_dir() and not path.is_symlink() else path.unlink()

    def test_socket_with_the_name_of_a_revision_is_a_conflict(self) -> None:
        # The complete name is too long for the address of a socket.
        with socket.socket(socket.AF_UNIX) as server:
            server.bind(str(self.base / "s"))
            (self.base / "s").rename(self.reports / self.name_of())
            self.assertRefusedWith(self.evaluate(self.request()), "revision_conflict")
            self.assertRefusedWith(self.evaluate(self.request(2)), "predecessor_rejected")

    def test_link_that_appears_during_the_save_never_counts_as_saved(self) -> None:
        path, elsewhere = self.reports / self.name_of(), self.base / "elsewhere.json"
        install = self.command.install_publication_file

        def late(*arguments: Any) -> None:
            path.symlink_to(elsewhere)
            install(*arguments)

        with mock.patch.object(self.command, "install_publication_file", late):
            answer = self.evaluate(self.request())

        self.assertIn(answer.code, (2, 3))
        self.assertTrue(path.is_symlink())

    def test_revision_is_compared_and_installed_under_the_lock_of_the_directory(self) -> None:
        seen = []

        def is_locked() -> bool:
            other = os.open(self.reports, os.O_RDONLY)
            try:
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            finally:
                os.close(other)
            return False

        def watched(module: Any, name: str) -> Any:
            original = getattr(module, name)

            def call(*arguments: Any) -> Any:
                seen.append((name, is_locked()))
                return original(*arguments)
            return mock.patch.object(module, name, call)

        self.assertEqual(self.evaluate(self.request()).code, 0)
        with (watched(golden, "validate_savings_view"),
              watched(self.command, "install_publication_file")):
            self.assertEqual(self.evaluate(self.request(2)).code, 0)

        # The report itself is checked before the lock, its predecessor behind it.
        self.assertEqual(seen, [("validate_savings_view", False), ("validate_savings_view", True),
                                ("install_publication_file", True)])
        self.assertFalse(is_locked())

    def start(self, arguments: list[str], program: str | None = None) -> Any:
        script = [str(COMMAND)] if program is None else ["-c", program, str(COMMAND)]
        return subprocess.Popen([sys.executable, "-I", "-B", *script, *arguments],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def finish(self, process: Any) -> Answer:
        output, note = process.communicate(timeout=60)
        return Answer(process.returncode, output, note.decode())

    def test_two_writers_leave_one_valid_revision(self) -> None:
        calls = []
        for name, changes in (("one", {}), ("other", {"channel": unknown("failed")})):
            arguments = self.prepare("evaluate", self.request(**changes))
            for index, part in enumerate(("input", "authority", "continuation"), 1):
                path = self.base / f"{name}-{part}.json"
                (self.base / f"{part}.json").rename(path)
                arguments[index] = f"--{part}={path}"
            calls.append([*arguments, f"--reports={self.reports}"])
        for name, pair, codes in (("different", calls, [0, 2]), ("equal", calls[:1] * 2, [0, 0])):
            with self.subTest(name):
                # Both processes wait for this lock, so they meet at the save.
                gate = os.open(self.reports, os.O_RDONLY)
                try:
                    fcntl.flock(gate, fcntl.LOCK_EX)
                    processes = [self.start(arguments) for arguments in pair]
                finally:
                    os.close(gate)
                answers = [self.finish(process) for process in processes]

                self.assertEqual(sorted(answer.code for answer in answers), codes)
                self.assertEqual(list(self.saved()), [self.name_of()])
                winner = next(answer for answer in answers if answer.code == 0)
                self.assertEqual(canonical(self.revision()["report"]) + b"\n", winner.output)
                for answer in answers:
                    if answer.code:
                        self.assertRefusedWith(answer, "revision_conflict")
                    else:
                        self.assertEqual(answer.output, winner.output)
                self.assertEqual(sum(" saved " in answer.note for answer in answers), 1)
            (self.reports / self.name_of()).unlink()

    def test_killed_writer_leaves_no_revision_or_a_complete_one(self) -> None:
        program = """
import importlib.util, os, signal, sys
spec = importlib.util.spec_from_file_location("command", sys.argv.pop(1))
command = importlib.util.module_from_spec(spec)
spec.loader.exec_module(command)
install = command.install_publication_file
def killed(*arguments):
    {step}
    os.kill(os.getpid(), signal.SIGKILL)
command.install_publication_file = killed
command._main()
"""
        arguments = [*self.prepare("evaluate", self.request()), f"--reports={self.reports}"]
        for step, count, note in (("pass", 0, " saved "), ("install(*arguments)", 1, " existing ")):
            with self.subTest(step):
                answer = self.finish(self.start(arguments, program.format(step=step)))

                self.assertEqual((answer.code, answer.output), (-SIGKILL, b""))
                self.assertEqual(len(self.saved()), count)
                if count:
                    self.revision()
                again = self.call(arguments)
                self.assertEqual(again.code, 0)
                self.assertIn(note, again.note)
                self.revision()
            (self.reports / self.name_of()).unlink()

    def test_faster_writer_without_the_lock_decides(self) -> None:
        self.assertEqual(self.evaluate(self.request()).code, 0)
        path = self.reports / self.name_of()
        data = path.read_bytes()
        for content, code in ((data, 0), (data + b" ", 2)):
            path.unlink()

            def late(*arguments: Any, content: bytes = content) -> None:
                path.write_bytes(content)
                path.chmod(0o600)
                raise FileExistsError(errno.EEXIST, "secret path")

            with self.subTest(code), mock.patch.object(
                    self.command, "install_publication_file", late):
                answer = self.evaluate(self.request())
                self.assertEqual(answer.code, code)
                if code:
                    self.assertRefusedWith(answer, "revision_conflict")
                self.assertEqual(self.saved(), {path.name: content})

    def test_saved_file_is_private_whatever_the_process_masks(self) -> None:
        old = os.umask(0o277)
        try:
            self.assertEqual(self.evaluate(self.request()).code, 0)
        finally:
            os.umask(old)
        self.assertEqual((self.reports / self.name_of()).stat().st_mode & 0o7777, 0o600)

    def test_failed_save_leaves_no_file_and_an_unknown_effect(self) -> None:
        full = OSError(errno.ENOSPC, "secret path")
        for name in ("open_publication_file", "install_publication_file"):
            with self.subTest(name), mock.patch.object(self.command, name, side_effect=full):
                self.assertFailedWith(self.evaluate(self.request()), "publication_failed")
                self.assertEqual(self.saved(), {})
        self.assertEqual(self.evaluate(self.request()).code, 0)

    def test_file_that_may_not_be_durable_is_settled_by_a_retry(self) -> None:
        synced: list[Any] = []
        is_broken = [True]
        sync, install = os.fsync, self.command.install_publication_file

        def installed(*arguments: Any) -> None:
            synced.append("installed")
            install(*arguments)

        def fsync(descriptor: int) -> None:
            is_directory = stat.S_ISDIR(os.fstat(descriptor).st_mode)
            synced.append(is_directory)
            if is_directory and is_broken[0]:
                raise OSError(errno.EIO, "secret path")
            sync(descriptor)

        with (mock.patch.object(os, "fsync", fsync), mock.patch.object(
                self.command, "install_publication_file", installed)):
            self.assertFailedWith(self.evaluate(self.request()), "publication_failed")
            self.revision()
            # First the bytes of the file, then its name, then the entry of the directory
            self.assertEqual((synced[:2], synced[-1]), ([False, "installed"], True))
            is_broken[0] = False
            synced.clear()
            answer = self.evaluate(self.request())
        self.assertEqual(answer.code, 0)
        self.assertIn(" existing ", answer.note)
        self.assertEqual(synced, [True])

    def test_lost_answer_is_settled_by_a_retry(self) -> None:
        class Broken(io.BytesIO):
            def write(self, data: Any) -> int:
                raise BrokenPipeError("secret path")

        arguments = [*self.prepare("evaluate", self.request()), f"--reports={self.reports}"]
        note = io.StringIO()

        self.assertEqual(self.command.main(arguments, Broken(), note, lambda: NOW), 3)

        self.assertEqual(note.getvalue().splitlines()[-1], "workflow economics: output_failed")
        before = self.saved()
        self.revision()
        answer = self.call(arguments)
        self.assertEqual((answer.code, self.saved()), (0, before))
        self.assertEqual(answer.output, canonical(self.revision()["report"]) + b"\n")

    def test_answer_is_written_completely_in_small_steps(self) -> None:
        class Slow(io.BytesIO):
            def write(self, data: Any) -> int:
                return super().write(bytes(data[:1000]))

        plan, output = make_plan(), Slow()
        arguments = self.prepare("plan", plan)

        self.assertEqual(self.command.main(arguments, output, io.StringIO(), lambda: NOW), 0)

        self.assertEqual(output.getvalue(), canonical(protocol.build_register(plan)) + b"\n")


class FailureTextTest(CommandCase):
    def test_unavailable_module_is_no_answer_about_the_input(self) -> None:
        arguments = [*self.prepare("evaluate", self.request()), f"--reports={self.reports}"]
        scripts = self.base / "scripts"
        scripts.mkdir()
        for path in SCRIPTS.glob("*.py"):
            if not path.name.startswith("check"):
                shutil.copy(path, scripts)
        for name in ("economics_view.py", "atomic_filesystem.py"):
            (scripts / name).rename(self.base / name)
            with self.subTest(name):
                done = subprocess.run(
                    [sys.executable, "-I", "-B", str(scripts / COMMAND.name), *arguments],
                    capture_output=True, timeout=60, check=False)
                self.assertFailedWith(Answer(done.returncode, done.stdout, done.stderr.decode()),
                                      "module_unavailable")
                self.assertEqual(self.saved(), {})
            (self.base / name).rename(scripts / name)

    def test_unexpected_failure_shows_no_detail(self) -> None:
        with mock.patch.object(golden, "absolute_savings_view", side_effect=RuntimeError("secret")):
            self.assertFailedWith(self.evaluate(self.request()), "unexpected_failure")

    def test_closed_output_and_interruption_show_no_trace(self) -> None:
        arguments = self.prepare("plan", make_plan())
        closed = subprocess.run(
            ["/bin/sh", "-c", 'exec "$@" >&-', "sh", sys.executable, "-I", "-B", str(COMMAND),
             *arguments], capture_output=True, timeout=60, check=False)
        self.assertEqual((closed.returncode, closed.stdout, closed.stderr), (3, b"", b""))


# Guidance and registration

class GuideTest(CommandCase):
    def setUp(self) -> None:
        super().setUp()
        if not GUIDE.is_file():
            self.fail("docs/WORKFLOW-ECONOMICS.md does not exist")
        self.text = GUIDE.read_text(encoding="utf-8")

    def test_every_example_works_as_a_reader_would_run_it(self) -> None:
        files = re.findall(r"^Save this as `([a-z-]+\.json)`:\n\n```json\n(.*?)^```$", self.text,
                           re.DOTALL | re.MULTILINE)
        commands = re.findall(r"^```bash\n(.*?)^```$", self.text, re.DOTALL | re.MULTILINE)
        self.assertEqual(self.text.count("```json"), len(files))
        self.assertEqual(self.text.count("```"), 2 * (len(files) + len(commands)))
        for operation in ("plan", "size", "evaluate"):
            self.assertRegex("".join(commands), rf"workflow-economics\.py\"? {operation} ")
        work = self.base / "work"
        work.mkdir(mode=0o700)
        python = self.base / "bin"
        python.mkdir()
        (python / "python3").symlink_to(sys.executable)
        for name, content in files:
            (work / name).write_text(content, encoding="utf-8")
            (work / name).chmod(0o600)

        done = subprocess.run(
            ["bash", "-c", "set -eu\n" + "\n".join(commands)], cwd=work, capture_output=True,
            timeout=60, check=False, text=True, env={
                "PATH": f"{python}:{os.defpath}", "ORCHESTRAIL_HOME": str(ROOT)})

        self.assertEqual(done.returncode, 0, msg=done.stderr)
        revisions = [json.loads(path.read_bytes()) for path in work.rglob("*.r1.json")]
        self.assertEqual([item["kind"] for item in revisions], ["economics_revision"])
        golden.validate_savings_view(revisions[0]["report"])
        self.assertEqual(done.stderr.count("workflow economics: saved "), 1)
        kinds = set(re.findall(r'"kind":"(economics_(?:register|sizing|report|refusal))"',
                               "".join(path.read_text(encoding="utf-8")
                                       for path in work.glob("*.json")) + done.stdout))
        self.assertEqual(kinds, {"economics_register", "economics_sizing", "economics_report"})

    def test_guide_names_every_code_outcome_and_stop(self) -> None:
        for name in (*self.command.EXIT_CODES, *decision.OUTCOMES, *STOP_FACTS, "budget_spent",
                     "continuation_unknown"):
            with self.subTest(name):
                self.assertIn(f"`{name}`", self.text)

    def test_guide_has_its_recorded_parts(self) -> None:
        for heading in ("Inputs", "Example", "Formulas", "Outcomes", "Limits", "Approvals",
                        "Rollback"):
            with self.subTest(heading):
                self.assertRegex(self.text, rf"(?m)^## {heading}$")
        # A coverage record that ends with the study leaves no time for the follow-up.
        self.assertRegex(self.text, r"coverage\s+record[^.]*cutoff[^.]*end\s+of\s+the\s+study"
                                    r"[^.]*`follow_up_incomplete`")

    def test_guide_names_what_a_repeat_cannot_settle(self) -> None:
        text = " ".join(self.text.split())
        for words in ("extended access list", "every time", "exit code 130",
                      "while the modules load", "from a missing saving to missing accepted results",
                      "removed revision",
                      "keeps the names and roles of its arms"):
            with self.subTest(words):
                self.assertIn(words, text)

    def test_guide_names_what_a_later_plan_cannot_do(self) -> None:
        text = " ".join(self.text.split())
        for words in ("`work_before_plan`", "`frozen_digest`", "`frozen_at`",
                      "without `revision` and `authority`", "may be older than the plan",
                      "cannot know when a plan was really frozen",
                      "`limits.max_attempts` is recorded and not enforced"):
            with self.subTest(words):
                self.assertIn(words, text)

    def test_guide_names_what_the_records_of_a_delivery_cannot_show(self) -> None:
        text = " ".join(self.text.split())
        for words in ("`delivery_sets`", "`delivery_incomplete`", "`delivery_missing`",
                      "`proof_shared`", "Without any set all expenses are taken as stated",
                      "gaps of their deliveries included", "under another ID and source",
                      "recorded rejection", "becomes `inconclusive`",
                      "a realized charge contradicts the ledger",
                      "Evidence inside it that is older than the frozen plan is not seen"):
            with self.subTest(words):
                self.assertIn(words, text)
        self.assertRegex(text, r"harmed blocks[^.]*unknown count[^.]*as stated")
        self.assertRegex(text, r"cannot see that `proof_shared` was removed[^.]*\. If later "
                               r"decisions replaced every acceptance[^.]*can even show a saving")
        self.assertRegex(text, r"cannot see that a delivery set was removed[^.]*no expense[^.]*"
                               r"other IDs[^.]*\. That report can show a saving")
        self.assertIn("Only the view that is computed from the records decides", text)
        self.assertIn("A rejection that names the same digest does not count as a use", text)

    def test_guide_lists_the_bound_and_the_free_choices_of_a_replication(self) -> None:
        part = self.text.split("\n## Replications\n")[-1].split("\n## ")[0]
        self.assertIn("**Bound.**", part)
        bound, _, free = part.partition("**Free.**")
        for name in ("contrast.basis", "contrast.unit", "contrast.look", "safeguards",
                     "limits.max_mean_delay_ms", "follow_up.duration_ms", "statistics.draws",
                     "statistics.simulations", "statistics.target_power", *SAFEGUARD_TERMS):
            with self.subTest(name):
                self.assertIn(f"`{name}`", bound)
        for name in ("project_id", "blocks", "minimum_blocks", "arm_id", "statistics.seed",
                     "statistics.sizes", "contrast.effect", "economics", "limits.budget",
                     "frozen_at", "release_digest", "cells", "contrast.treatment_factors"):
            with self.subTest(name):
                self.assertIn(f"`{name}`", free)
        self.assertIn("`comparison_differs`", part)
        self.assertRegex(part, r"earlier trial in the `history`[^.]*`holdout_used`")
        text = " ".join(part.split())
        for words in ("lowest `replication_id` counts", "independent of each other",
                      "another naming can change how many count",
                      "family of this series in its own history"):
            with self.subTest(words):
                self.assertIn(words, text)
        self.assertRegex(text, r"Of two[^.]*otherwise successful[^.]*conflict with no other[^.]*"
                               r"lowest `replication_id` counts")
        self.assertRegex(text, r"unknown count of harm[^.]*incomplete[^.]*"
                               r"does not close the export")
        self.assertRegex(text, r"Compare [^.]*forecast[^.]*reserve[^.]*adverse cases[^.]*before")

    def test_guide_names_what_evidence_two_trials_may_not_share(self) -> None:
        part = self.text.split("\n## Replications\n")[-1].split("\n## ")[0]
        text = " ".join(part.split())
        for words in ("`evidence_shared`", "`evidence_ids`", "provider response"):
            with self.subTest(words):
                self.assertIn(words, text)
        self.assertRegex(text, r"local names[^.]*are not compared")
        self.assertRegex(text, r"share a project, an authority, a family or a piece of evidence")
        limits = " ".join(self.text.split("\n## Limits\n")[-1].split("\n## ")[0].split())
        self.assertRegex(limits, r"response[^.]*aggregate[^.]*not (seen|recognized)")
        module = " ".join((importlib.import_module("economics_view").__doc__ or "").split())
        rule = " ".join((importlib.import_module("economics_decision").__doc__ or "").split())
        for shown in (text, module, rule):
            self.assertRegex(shown, r"proofs, coverage records, delivery reports and provider "
                                    r"responses")
            self.assertRegex(shown, r"bill[^.]*is not compared")
        for shown in (limits, module):
            self.assertRegex(shown, r"`provider_scope`")
            self.assertRegex(shown, r"proof file must name its project")

    def test_guide_describes_harm_by_cell(self) -> None:
        text = " ".join(self.text.split())
        self.assertRegex(text, r"in each cell[^.]*`losing_cells`[^.]*broad claim")
        self.assertRegex(text, r"block[^.]*several cells[^.]*cell of the assignment")
        self.assertRegex(text, r"cell without any task[^.]*`cell_unassigned`")
        module = " ".join((importlib.import_module("economics_view").__doc__ or "").split())
        self.assertIn("The comparison of harm is also made in each cell", module)

    def test_guide_says_that_a_finished_report_proves_no_absent_flag(self) -> None:
        text = " ".join(self.text.split())
        self.assertIn(GENERAL_LIMIT, text)
        self.assertRegex(text, r"are examples and no complete list")

    def test_guide_is_linked_from_the_manuals(self) -> None:
        for path, target in (("docs/README.md", "(WORKFLOW-ECONOMICS.md)"),
                             ("docs/GOLDEN-RUNS.md", "(WORKFLOW-ECONOMICS.md)"),
                             ("scripts/README.md", "(../docs/WORKFLOW-ECONOMICS.md)")):
            with self.subTest(path):
                self.assertIn(target, (ROOT / path).read_text(encoding="utf-8"))
        index = (ROOT / "scripts/README.md").read_text(encoding="utf-8")
        for name in ("workflow-economics", *PART_NAMES[:-1], *SUITES):
            with self.subTest(name):
                self.assertRegex(index, rf"(?m)^\| `{name}\.py` \| ")


SUITES = tuple(f"check-economics-{name}" for name in (
    "protocol", "ledger", "statistics", "planning", "decision", "report"))
# The measured time of each suite, rounded up
SECONDS = (2, 4, 2, 5, 11, 60)


class RegistrationTest(unittest.TestCase):
    def test_every_suite_is_registered_once_as_an_isolated_unit(self) -> None:
        units = json.loads((SCRIPTS / "test-set.json").read_text(encoding="utf-8"))["units"]
        names = [unit["source"] for unit in units]
        first = names.index("scripts/check-retro-observer.py") + 1
        for number, (suite, seconds) in enumerate(zip(SUITES, SECONDS, strict=True), first):
            source = f"scripts/{suite}.py"
            with self.subTest(suite):
                self.assertEqual(names.count(source), 1)
                unit = units[number]
                self.assertEqual((unit["id"], unit["kind"], unit["argv"], unit["requires"]),
                                 (suite.removeprefix("check-"), "unittest",
                                  ["{python}", "-I", source], []))
                self.assertEqual((unit["memory_mib"], unit["expected_seconds"], unit["shards"],
                                  unit["exclusive"], unit["provisional"]),
                                 (96, seconds, 1, False, True))


if __name__ == "__main__":
    unittest.main()
