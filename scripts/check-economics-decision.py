#!/usr/bin/env python3
"""Offline checks for safeguard rates, stop rules, replications, the channel and the verdict.

The plain reading of the recorded rules in this suite shares no code with the module. It
judges every generated combination of facts, and named checks hold each rule by itself.
All projects, digests, amounts and results are synthetic.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
import copy
from fractions import Fraction
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import random
import sys
from types import ModuleType
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/economics_decision.py"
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


decision: Any = load_module(MODULE)

CUTOFF = "2030-01-10T00:00:00Z"
AFTER = "2030-01-10T00:00:00.001Z"
FOLLOW_UP = "2030-01-09T00:00:00Z"

# The recorded vocabulary, written once more so that a changed name is visible
STAGES = ("calibration", "single_factor", "interaction", "joint", "confirmatory", "replication")
ROLES = ("control", "ordinary_repeat", "shadow", "candidate")
COMPONENT_STAGES = ("single_factor", "interaction", "joint")
RELEASE_STAGES = ("confirmatory", "replication")
FAILURE_CODES = {"hard_safeguard_loss", "critical_failure", "no_accepted_results"}
REPLICATION_CODES = {"replication_missing", "replication_incomplete", "replication_failed"}
# Gate: its code in the verdict
NAMED_GATES = {"controls": "controls_failed", "order": "order_unbalanced",
               "reading_modes": "reading_modes_invalid", "exposure": "exposure_mismatch",
               "admission": "contrast_not_admitted", "release": "release_not_exact",
               "holdout": "holdout_used", "interval": "interval_withheld",
               "sizing": "sizing_exploratory", "precision": "precision_unproven",
               "cost_basis": "cost_basis_unverified", "obligations": "obligations_unequal"}
# Gate: the code without the gate, then the other codes that it can report
REPORTING_GATES = {
    "threshold": ("threshold_missing", "savings_not_above_threshold"),
    "sensitivity": ("sensitivity_missing", "sensitivity_failed"),
    "safeguards": ("safeguard_unknown", "safeguard_worse", "autonomy_reduced",
                   "delay_limit_exceeded", "delay_limit_missing"),
    "recomputation": ("recomputation_absent", "recomputation_conflict")}
GATES = (*NAMED_GATES, *REPORTING_GATES)
INCONCLUSIVE_CODES = {"stage_not_confirmatory", "evidence_incomplete", *NAMED_GATES.values(),
                      *itertools.chain.from_iterable(REPORTING_GATES.values())}
CANDIDATE_WORSE = ("safeguard_worse", "autonomy_reduced", "delay_limit_exceeded")
NO_SAVING = ("savings_not_above_threshold", "sensitivity_failed")
OPEN_REASONS = ("not_started", "running", "stopped", "unavailable")
SUPPORTED = ("local_only", "eligible_for_owner_review")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def content_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_recorded") -> Json:
    return {"value": None, "reason": reason}


# Outcome rows

FLAGS = ("started", "first_accepted", "accepted")
MEASURED = (*FLAGS, "unscheduled_help", "required_approvals", "elapsed_ms", "rework",
            "confirmed_regressions", "seeded_defects", "detected_defects", "follow_up_end")
RATES = ("first_acceptance", "acceptance", "unassisted_completion", "required_approvals",
         "rework", "confirmed_regressions", "defect_detection", "mean_elapsed_ms")
COMPARED = ("first_acceptance", "acceptance", "unassisted_completion", "rework",
            "confirmed_regressions", "defect_detection", "mean_elapsed_ms")


def outcome(arm: str, number: int = 1, cell: str = "c1", **changes: Any) -> Json:
    """Build one finished assignment. A plain change becomes a known observation."""
    values = {"started": True, "first_accepted": True, "accepted": True, "unscheduled_help": 0,
              "required_approvals": 1, "elapsed_ms": 100, "rework": 1,
              "confirmed_regressions": 1, "seeded_defects": 2, "detected_defects": 1,
              "follow_up_end": FOLLOW_UP, **changes}
    return {"assignment_id": f"a-{arm}-{cell}-{number}", "arm_id": arm, "cell_id": cell,
            "block_id": f"b-{cell}-{number}",
            **{name: value if isinstance(value, dict) else known(value)
               for name, value in values.items()}}


def never_started(arm: str, number: int = 1, cell: str = "c1", **changes: Any) -> Json:
    return outcome(arm, number, cell, **{
        "started": False, "first_accepted": False, "accepted": False, "required_approvals": 0,
        "elapsed_ms": 0, "rework": 0, "confirmed_regressions": 0, "detected_defects": 0,
        **changes})


def compare(rows: Any, weights: Any = None, control: Any = "A", candidate: Any = "C",
            limit: Any = None) -> Json:
    return decision.compare_safeguards(
        rows, {"c1": "1"} if weights is None else weights, control=control, candidate=candidate,
        max_mean_delay_ms=known(10) if limit is None else limit)


def compare_change(**changes: Any) -> Json:
    """Compare two equal assignments of which the candidate has one or more changes."""
    return compare([outcome("A"), outcome("C", **changes)])


# Facts of a verdict

ARMS = {"calibration": {"A": "control", "R": "ordinary_repeat"},
        **{stage: {"A": "control", "C": "candidate"} for stage in COMPONENT_STAGES},
        **{stage: {"A": "control", "B": "shadow", "C": "candidate"} for stage in RELEASE_STAGES}}
ROLE_OF = {"A": "control", "B": "shadow", "C": "candidate", "R": "ordinary_repeat"}
CANDIDATE = sha("bundle")
COMPARISON = sha("comparison")


def gate(*reasons: str) -> Json:
    return {"passed": not reasons, "reasons": list(reasons)}


def failed_arm(arm: str, *reasons: str) -> Json:
    return {"arm_id": arm, "role": ROLE_OF[arm], "reasons": sorted(reasons)}


def hard_loss(arm: str, name: str = "s-1") -> Json:
    return {"arm_id": arm, "role": ROLE_OF[arm], "safeguard_id": name}


def critical(arm: str, name: str = "e-1") -> Json:
    return {"arm_id": arm, "role": ROLE_OF[arm], "event_id": name}


def finished(result: str, *reasons: str, complete: bool = True,
             arms: Iterable[Json] = ()) -> Json:
    return known({"outcome": result, "reasons": list(reasons), "evidence_complete": complete,
                  "failed_arms": list(arms)})


def fitting_stages(report: Json | None) -> tuple[str, ...]:
    """List the stages whose verdict can be this report, the preferred one first."""
    value = report["value"] if report else None
    if value and "stage_not_confirmatory" in value["reasons"]:
        return ("joint", "interaction", "single_factor", "calibration")
    return ("replication", "confirmatory")


# The facts of a trial that only its frozen plan states
NO_PLAN: Json = {"stage": None, "prior_uses": None, "cells": None, "holdout_family": None}


def replication(name: str = "r1", report: Json | None = None, **changes: Any) -> Json:
    """Build an independent managed replication, successful unless something is changed."""
    return {"replication_id": name, "verified": True, "project_id": f"project-{name}",
            "authority_digest": sha(f"authority {name}"), "managed": True,
            "candidate_digest": CANDIDATE, "stage": fitting_stages(report)[0], "prior_uses": [],
            "cells": ["c1", "c2"], "holdout_family": f"family-{name}",
            "earlier_families": ["family-old", f"family-before-{name}"],
            "comparison_digest": COMPARISON, "control_digest": sha(f"ordinary {name}"),
            "evidence_ids": [sha(f"proof {name}"), f"x-{sha(f'response {name}')[:32]}"],
            "report": finished("local_only", "replication_missing") if report is None else report,
            **changes}


def failing(name: str = "r1", **changes: Any) -> Json:
    return replication(name, finished("inconclusive", "safeguard_worse"), **changes)


def running(name: str = "r1", reason: str = "running", **changes: Any) -> Json:
    return replication(name, unknown(reason), **changes)


def make_subject(**changes: Any) -> Json:
    return {"project_id": "project-0", "authority_digest": sha("authority 0"),
            "candidate_digest": CANDIDATE, "cells": ["c1", "c2"], "holdout_family": "family-0",
            "earlier_families": ["family-old", "family-older"],
            "comparison_digest": COMPARISON, "control_digest": sha("ordinary 0"),
            "evidence_ids": [sha("proof 0"), sha("record 0")], **changes}


def make_facts(stage: str = "confirmatory", **changes: Any) -> Json:
    """Build facts in which every gate passed and the channel is qualified."""
    return {"stage": stage, "evidence": {"complete": True, "missing_ids": [], "extra_ids": []},
            "accepted": [{"arm_id": arm, "role": role, "count": 3}
                         for arm, role in ARMS[stage].items()],
            "gates": {name: gate() for name in GATES}, "hard_losses": [], "critical_failures": [],
            "losing_cells": [], "sign_reversed": False, "subject": make_subject(),
            "replications": [], "channel_qualified": True, **changes}


def with_gates(facts: Json, **gates: Json | None) -> Json:
    """Replace gates, or leave one out when it is None."""
    merged = {**facts["gates"], **gates}
    return {**facts, "gates": {name: value for name, value in merged.items()
                               if value is not None}}


def with_zero(facts: Json, *arms: str) -> Json:
    return {**facts, "accepted": [{**row, "count": 0} if row["arm_id"] in arms else row
                                  for row in facts["accepted"]]}


# The plain reading of the recorded tables

def plain_row(row: Json, subject: Json, used: list[Json]) -> tuple[str, list[str]]:
    """Judge one replication from the first line of the state table that applies."""
    foreign = [code for code, applies in (
        ("replication_unverified", not row["verified"]),
        ("candidate_differs", row["candidate_digest"] != subject["candidate_digest"])) if applies]
    if foreign:
        return "excluded", sorted(foreign)
    report = row["report"]["value"]
    if report is None:
        return "incomplete", [row["report"]["reason"]]
    against = [code for arm in report["failed_arms"] if arm["role"] == "candidate"
               for code in arm["reasons"]]
    if report["evidence_complete"] and "evidence_incomplete" not in report["reasons"]:
        against += [code for code in report["reasons"] if code in CANDIDATE_WORSE]
        if report["failed_arms"] == []:
            against += [code for code in report["reasons"] if code in NO_SAVING]
    if against:
        return "failed", sorted(against)
    if report["outcome"] not in SUPPORTED:
        return "incomplete", ["report_not_definite"]
    taken = [subject, *used]
    weak = []
    if set(subject["cells"]) - set(row["cells"] or []):
        weak.append("cells_unsupported")
    if row["comparison_digest"] != subject["comparison_digest"]:
        weak.append("comparison_differs")
    if [name for item in taken for name in item["evidence_ids"] if name in row["evidence_ids"]]:
        weak.append("evidence_shared")
    spent = [name for item in taken for name in (item["holdout_family"], *item["earlier_families"])]
    own = row["earlier_families"] or []
    if (row["prior_uses"] or row["holdout_family"] in [*spent, *own]
            or [item for item in used if item["holdout_family"] in own]):
        weak.append("holdout_used")
    if (row["project_id"] in [item["project_id"] for item in taken]
            or row["authority_digest"] in [item["authority_digest"] for item in taken]
            or not row["managed"]):
        weak.append("project_not_independent")
    if row["stage"] != "replication":
        weak.append("stage_not_replication")
    return ("excluded", weak) if weak else ("successful", [])


def plain_portability(rows: list[Json], subject: Json) -> Json:
    judged, used = [], []
    for row in sorted(rows, key=lambda item: item["replication_id"]):
        state, reasons = plain_row(row, subject, used)
        used += [row] if state == "successful" else []
        judged.append({"replication_id": row["replication_id"], "project_id": row["project_id"],
                       "managed": row["managed"], "control_digest": row["control_digest"],
                       "state": state, "reasons": reasons})
    states = [row["state"] for row in judged]
    state = ("failed" if "failed" in states else "incomplete" if plain_blockers(rows, subject)
             else "successful" if "successful" in states
             else "incomplete" if "incomplete" in states else "missing")
    return {"state": state, "rows": judged, "candidate_digest": subject["candidate_digest"]}


def plain_blockers(rows: list[Json], subject: Json) -> list[str]:
    """List the rows that claim a failure of this candidate, whatever proves the claim."""
    blocking = []
    for row in rows:
        report = row["report"]["value"]
        if report is None or row["candidate_digest"] != subject["candidate_digest"]:
            continue
        against = CANDIDATE_WORSE if report["failed_arms"] else (*CANDIDATE_WORSE, *NO_SAVING)
        if ("candidate" in [arm["role"] for arm in report["failed_arms"]]
                or [code for code in report["reasons"] if code in against]):
            blocking.append(row["replication_id"])
    return sorted(blocking)


def plain_verdict(facts: Json) -> Json:
    """Read the ordered policy step by step."""
    stage = facts["stage"]
    evidence = facts["evidence"]
    present = {row["role"] for row in facts["accepted"]}
    complete = (evidence == {"complete": True, "missing_ids": [], "extra_ids": []}
                and not set(ARMS[stage].values()) - present)
    blamed: dict[str, set[str]] = {}
    for row in facts["hard_losses"]:
        blamed.setdefault(row["arm_id"], set()).add("hard_safeguard_loss")
    for row in facts["critical_failures"]:
        blamed.setdefault(row["arm_id"], set()).add("critical_failure")
    for row in facts["accepted"]:
        if row["count"] == 0 and complete:
            blamed.setdefault(row["arm_id"], set()).add("no_accepted_results")
    adverse = set() if complete else {"evidence_incomplete"}
    if stage not in RELEASE_STAGES:
        adverse.add("stage_not_confirmatory")
    for name in GATES:
        if name not in facts["gates"]:
            adverse.add(NAMED_GATES[name] if name in NAMED_GATES else REPORTING_GATES[name][0])
        elif not facts["gates"][name]["passed"]:
            adverse.update([NAMED_GATES[name]] if name in NAMED_GATES
                           else facts["gates"][name]["reasons"])
    portability = plain_portability(facts["replications"], facts["subject"])
    blockers = plain_blockers(facts["replications"], facts["subject"])
    successes = [row for row in portability["rows"] if row["state"] == "successful"]
    if blamed:
        result = "failure"
        reasons = sorted(set.union(*blamed.values())) + sorted(adverse)
    elif adverse:
        result, reasons = "inconclusive", sorted(adverse)
    elif portability["state"] != "successful":
        result, reasons = "local_only", ["replication_" + portability["state"]]
    else:
        result, reasons = "eligible_for_owner_review", []
    component = "not_applicable"
    if stage in COMPONENT_STAGES:
        component = "supported" if reasons == ["stage_not_confirmatory"] else "doubtful"
    whole = result in SUPPORTED and not facts["losing_cells"] and not facts["sign_reversed"]
    return {
        "outcome": result, "reasons": reasons,
        "failed_arms": [failed_arm(arm, *codes) for arm, codes in sorted(blamed.items())],
        "adoption_scope": ("none" if result != "eligible_for_owner_review"
                           else "central" if len(successes) >= 2 else "project"),
        "component": component, "portability": portability,
        "export_allowed": (result in SUPPORTED and facts["channel_qualified"]
                           and not blockers),
        "export_blockers": blockers,
        "broad_claim": "allowed" if whole else "withheld"}


# Generated facts

REPLICATION_SETS: dict[str, Callable[[], list[Json]]] = {
    "missing": list,
    "incomplete": lambda: [running()],
    "failed": lambda: [failing()],
    "successful": lambda: [replication()],
    "two": lambda: [replication(), replication("r2")],
    "mixed": lambda: [failing(), replication("r2")],
    "excluded": lambda: [replication(verified=False)]}


def gate_conditions() -> Iterator[tuple[str, Json | None]]:
    """List every way in which one gate can prevent a supported result."""
    for name in NAMED_GATES:
        yield name, None
        yield name, gate("exact_reason")
        yield name, gate("exact_reason", "other_reason")
    for name, codes in REPORTING_GATES.items():
        yield name, None
        for size in range(1, len(codes) + 1):
            for chosen in itertools.combinations(codes, size):
                yield name, gate(*chosen)


def verdict_table() -> Iterator[Json]:
    """Combine stage, evidence, every unsafe arm, one gate, replications, channel and claim."""
    states = ("passed", "failed", "absent")
    for stage in STAGES:
        arms = (None, *ARMS[stage])
        for complete, zero, loss, event, state in itertools.product(
                (True, False), arms, arms, arms, states):
            base = with_zero(make_facts(stage), *([zero] if zero else []))
            base["evidence"]["missing_ids"] = [] if complete else ["a-1"]
            base["hard_losses"] = [hard_loss(loss)] if loss else []
            base["critical_failures"] = [critical(event)] if event else []
            if state != "passed":
                base = with_gates(base, interval=gate("undefined_draw") if state == "failed"
                                  else None)
            safe = not (zero or loss or event)
            for name, make_rows in REPLICATION_SETS.items():
                if not safe and name not in ("missing", "failed", "two"):
                    continue
                for qualified, losing in itertools.product((True, False), repeat=2):
                    yield {**base, "replications": make_rows(), "channel_qualified": qualified,
                           "losing_cells": ["c1"] if losing else []}


def gate_table() -> Iterator[Json]:
    """Combine each condition of a gate with each stage and replication state."""
    conditions = list(gate_conditions())
    for stage in STAGES:
        for name, value in conditions:
            for rows in ("missing", "failed", "two"):
                yield with_gates(make_facts(stage, replications=REPLICATION_SETS[rows]()),
                                 **{name: value})
    for (first, left), (second, right) in itertools.combinations(conditions, 2):
        if first != second:
            yield with_gates(make_facts(), **{first: left, second: right})


def report_table() -> Iterator[Json]:
    """List finished and unfinished reports of a replication in every closed form."""
    yield from map(unknown, OPEN_REASONS)
    yield finished("eligible_for_owner_review")
    yield from (finished("local_only", code) for code in sorted(REPLICATION_CODES))
    for complete, code in itertools.product((True, False), sorted(INCONCLUSIVE_CODES)):
        codes = {code} if complete else {code, "evidence_incomplete"}
        yield finished("inconclusive", *sorted(codes), complete=complete)
        yield finished("inconclusive", *sorted({*codes, "release_not_exact"}), complete=complete)
        yield finished("inconclusive", *sorted({*codes, "evidence_incomplete"}), complete=complete)
        for arms in (("A",), ("B",), ("C",), ("A", "C")):
            yield finished("failure", "critical_failure", *sorted(codes), complete=complete,
                           arms=[failed_arm(arm, "critical_failure") for arm in arms])


def random_facts(source: random.Random) -> Json:
    """Draw facts with several problems at once."""
    stage = source.choice((*STAGES, *RELEASE_STAGES))
    facts = make_facts(stage)
    arms = list(ARMS[stage])
    if source.random() < 0.3:
        facts = with_zero(facts, source.choice(arms))
    if source.random() < 0.2:
        facts["accepted"].pop(source.randrange(len(arms)))
    for field, make_row in (("hard_losses", hard_loss), ("critical_failures", critical)):
        if source.random() < 0.3:
            facts[field] = [make_row(source.choice(arms), f"n-{number}") for number in range(3)]
    if source.random() < 0.3:
        facts["evidence"] = {"complete": source.random() < 0.5,
                             "missing_ids": source.sample(["a-1", "a-2"], source.randrange(3)),
                             "extra_ids": source.sample(["a-8", "a-9"], source.randrange(3))}
    chosen = source.sample(list(gate_conditions()), source.choice((0, 0, 1, 4)))
    facts = with_gates(facts, **dict(chosen))
    reports = list(report_table())
    chosen_reports = [source.choice((None, None, source.choice(reports)))
                      for _ in range(source.randrange(5))]
    facts["replications"] = [
        replication(f"r{number}", report,
                    verified=source.random() < 0.9, managed=source.random() < 0.8,
                    candidate_digest=sha("tree") if source.random() < 0.1 else CANDIDATE,
                    project_id=f"project-{source.randrange(5)}",
                    authority_digest=sha(f"authority {source.randrange(5)}"),
                    stage=source.choice(fitting_stages(report)[:1] * 4 + fitting_stages(report)),
                    prior_uses=source.choice(([], [], [], ["use-1"])),
                    cells=source.choice((["c1", "c2"], ["c1", "c2", "c3"], ["c1"])),
                    holdout_family=f"family-{source.randrange(9)}",
                    earlier_families=source.sample([f"family-{number}" for number in range(9)],
                                                   source.randrange(3)),
                    evidence_ids=[sha(f"proof {number}") for number in source.sample(
                        range(12), source.randrange(3))],
                    comparison_digest=sha("other") if source.random() < 0.1 else COMPARISON)
        for number, report in enumerate(chosen_reports)]
    facts.update(channel_qualified=source.random() < 0.7, sign_reversed=source.random() < 0.2,
                 losing_cells=source.sample(["c1", "c2"], source.choice((0, 0, 2))))
    return facts


def shuffled(value: Any, source: random.Random) -> Any:
    """Return an equal record with every mapping and list in another order."""
    if isinstance(value, dict):
        items = [(key, shuffled(item, source)) for key, item in value.items()]
        source.shuffle(items)
        return dict(items)
    if isinstance(value, list):
        values = [shuffled(item, source) for item in value]
        source.shuffle(values)
        return values
    return value


def containers(value: Any) -> Iterator[int]:
    if isinstance(value, (dict, list)):
        yield id(value)
        for item in value.values() if isinstance(value, dict) else value:
            yield from containers(item)


def places(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    yield path
    if isinstance(value, (dict, list)):
        for key, item in value.items() if isinstance(value, dict) else enumerate(value):
            yield from places(item, (*path, key))


def replaced(value: Any, path: tuple[Any, ...], new: Any) -> Any:
    if not path:
        return new
    result = copy.deepcopy(value)
    target = result
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = new
    return result


def nested(depth: int = 3000) -> list[Any]:
    result: list[Any] = []
    for _ in range(depth):
        result = [result]
    return result


def odd_values() -> list[Any]:
    """Values that no valid record holds in most places, some of them hard to handle."""
    return [None, True, -1, 1.5, float("nan"), 10 ** 5000, "", " ", "a b", "\ud800", "9" * 5000,
            [], [None], [[]], ["\ud800"], {}, {1: 2, "a": 3}, {None: None}, {"value": None},
            nested(), {"a"}, (1, 2), b"a", (item for item in "ab"), object()]


class DecisionCase(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.assertIsNotNone(decision, "the script economics_decision.py does not exist")

    def assert_refused(self, call: Callable[..., Any], *values: Any, **named: Any) -> None:
        with self.assertRaises(ValueError):
            call(*values, **named)

    def assert_only_refuses(self, call: Callable[[Any], Any], valid: Any) -> None:
        """Replace every part by odd values. Each call returns a result or raises ValueError.

        A value that is valid in its new place may be accepted, but never an unordered,
        unreadable or endless one.
        """
        call(copy.deepcopy(valid))
        harmless = (type(None), bool, int, str, list, dict)
        for path in places(valid):
            for number, odd in enumerate(odd_values()):
                with self.subTest(path=path, odd=number):
                    try:
                        call(replaced(valid, path, odd))
                    except ValueError:
                        continue
                    self.assertIsInstance(odd, harmless, "a value of another type was accepted")

    def assert_closed(self, call: Callable[[Any], Any], valid: Any,
                      free: Iterable[tuple[Any, ...]] = ()) -> None:
        """Remove each field and add one to each record. Both are refused."""
        open_places = set(free)
        for path in places(valid):
            holder = valid
            for key in path:
                holder = holder[key]
            if not isinstance(holder, dict) or path in open_places:
                continue
            for changed in ({**holder, "extra": None}, *(
                    {name: item for name, item in holder.items() if name != left_out}
                    for left_out in holder)):
                with self.subTest(path=path, fields=sorted(changed)):
                    self.assert_refused(call, replaced(valid, path, changed))

    def assert_separate(self, result: Any, given: Any) -> None:
        self.assertFalse(set(containers(result)) & set(containers(given)),
                         "the result shares a part with its input")


class RateTest(DecisionCase):
    def rates(self, rows: list[Json], weights: Json | None = None, arm: str = "A") -> Json:
        measured = decision.measure_outcomes(rows, weights or {"c1": "1"})
        return next(item for item in measured["arms"] if item["arm_id"] == arm)["rates"]

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        result = decision.measure_outcomes([outcome("C"), outcome("A")], {"c1": "1"})
        self.assertEqual(set(result), {"arms", "follow_up_end"})
        self.assertEqual([arm["arm_id"] for arm in result["arms"]], ["A", "C"])
        for arm in result["arms"]:
            self.assertEqual(set(arm), {"arm_id", "assigned", "rates", "cells"})
            self.assertEqual(set(arm["rates"]), set(RATES))
            self.assertEqual([set(cell) for cell in arm["cells"]],
                             [{"cell_id", "assigned", "rates"}])
            self.assertEqual(arm["cells"][0]["rates"], arm["rates"])
        self.assertEqual(result["follow_up_end"], known(FOLLOW_UP))

    def test_each_rate_of_one_arm_by_hand(self) -> None:
        rows = [outcome("A", 1, elapsed_ms=300, rework=2, confirmed_regressions=0,
                        seeded_defects=3, detected_defects=3, required_approvals=5),
                outcome("A", 2, first_accepted=False, unscheduled_help=2, elapsed_ms=100,
                        rework=1, confirmed_regressions=1, seeded_defects=1, detected_defects=0,
                        required_approvals=0),
                outcome("A", 3, first_accepted=False, accepted=False, elapsed_ms=200, rework=0,
                        confirmed_regressions=0, seeded_defects=0, detected_defects=0,
                        required_approvals=2)]
        self.assertEqual(self.rates(rows), {
            "first_acceptance": known("1/3"), "acceptance": known("2/3"),
            "unassisted_completion": known("1/3"), "required_approvals": known("7/3"),
            "rework": known("1"), "confirmed_regressions": known("1/3"),
            "defect_detection": known("0.75"), "mean_elapsed_ms": known("200")})

    def test_never_started_assignment_counts_in_acceptance_and_not_in_elapsed_time(self) -> None:
        rates = self.rates([outcome("A", 1, elapsed_ms=300), never_started("A", 2)])
        self.assertEqual(rates["acceptance"], known("0.5"))
        self.assertEqual(rates["mean_elapsed_ms"], known("300"))

    def test_elapsed_time_of_an_assignment_without_a_start_is_not_needed(self) -> None:
        rates = self.rates([outcome("A", 1, elapsed_ms=300),
                            never_started("A", 2, elapsed_ms=unknown())])
        self.assertEqual(rates["mean_elapsed_ms"], known("300"))

    def test_required_approval_is_no_unscheduled_help(self) -> None:
        with_approval = self.rates([outcome("A", required_approvals=4)])
        self.assertEqual(with_approval["unassisted_completion"], known("1"))
        self.assertEqual(with_approval["required_approvals"], known("4"))
        helped = self.rates([outcome("A", required_approvals=0, unscheduled_help=1)])
        self.assertEqual(helped["unassisted_completion"], known("0"))
        self.assertEqual(helped["required_approvals"], known("0"))

    def test_rates_use_the_frozen_weights_and_not_the_number_of_tasks(self) -> None:
        rows = [outcome("A", number) for number in (1, 2, 3)]
        rows.append(outcome("A", 1, "c2", accepted=False, first_accepted=False))
        for weights, expected in (({"c1": "0.9", "c2": "0.1"}, "0.9"),
                                  ({"c1": "1/3", "c2": "2/3"}, "1/3")):
            self.assertEqual(self.rates(rows, weights)["acceptance"], known(expected))

    def test_denominator_of_a_rate_is_weighted_as_in_a_price(self) -> None:
        rows = [outcome("A", 1, elapsed_ms=100), outcome("A", 2, elapsed_ms=300),
                outcome("A", 1, "c2", elapsed_ms=100, seeded_defects=0, detected_defects=0),
                never_started("A", 2, "c2", seeded_defects=0)]
        measured = decision.measure_outcomes(rows, {"c1": "0.5", "c2": "0.5"})["arms"][0]
        self.assertEqual(measured["rates"]["mean_elapsed_ms"], known("500/3"))
        self.assertEqual(measured["rates"]["defect_detection"], known("0.5"))
        cells = {cell["cell_id"]: cell["rates"] for cell in measured["cells"]}
        self.assertEqual(cells["c1"]["mean_elapsed_ms"], known("200"))
        self.assertEqual(cells["c2"]["mean_elapsed_ms"], known("100"))
        self.assertEqual(cells["c2"]["defect_detection"], unknown("no_seeded_defects"))

    def test_rate_without_a_denominator_is_undefined_with_its_reason(self) -> None:
        rates = self.rates([never_started("A", seeded_defects=0)])
        self.assertEqual(rates["mean_elapsed_ms"], unknown("no_started_assignments"))
        self.assertEqual(rates["defect_detection"], unknown("no_seeded_defects"))
        self.assertEqual(rates["acceptance"], known("0"))
        for rate in self.rates([outcome("A")], {"c1": "0.5", "c2": "0.5"}).values():
            self.assertEqual(rate, unknown("cell_unassigned"))

    def test_unknown_value_is_never_zero_and_withholds_only_its_rates(self) -> None:
        affected = {"started": {"mean_elapsed_ms"}, "first_accepted": {"first_acceptance"},
                    "accepted": {"acceptance", "unassisted_completion"},
                    "unscheduled_help": {"unassisted_completion"},
                    "required_approvals": {"required_approvals"},
                    "elapsed_ms": {"mean_elapsed_ms"}, "rework": {"rework"},
                    "confirmed_regressions": {"confirmed_regressions"},
                    "seeded_defects": {"defect_detection"},
                    "detected_defects": {"defect_detection"}, "follow_up_end": set()}
        self.assertEqual(set(affected), set(MEASURED))
        for field, names in affected.items():
            with self.subTest(field):
                rates = self.rates([outcome("A", 1), outcome("A", 2, **{field: unknown()})])
                self.assertEqual({name for name, rate in rates.items() if rate["value"] is None},
                                 names)
                for name in names:
                    self.assertEqual(rates[name], unknown("measure_unknown"))

    def test_follow_up_ends_at_one_time_for_every_arm(self) -> None:
        for change, expected in ((AFTER, unknown("follow_up_differs")),
                                 (unknown(), unknown("follow_up_unknown")),
                                 ("2030-01-09T00:00:00.000Z", known(FOLLOW_UP))):
            for arm in ("A", "B"):
                rows = [outcome("A"), outcome("B"), outcome("C")]
                rows["AB".index(arm)] = outcome(arm, follow_up_end=change)
                self.assertEqual(decision.measure_outcomes(rows, {"c1": "1"})["follow_up_end"],
                                 expected)
        self.assertEqual(decision.measure_outcomes([], {"c1": "1"}),
                         {"arms": [], "follow_up_end": unknown("no_assignments")})

    def test_rates_equal_a_plain_calculation_for_random_rows(self) -> None:
        source = random.Random(5)
        weights = {"c1": "0.2", "c2": "1/3", "c3": "7/15"}
        parts = {"first_acceptance": ("first_accepted", None), "acceptance": ("accepted", None),
                 "rework": ("rework", None), "required_approvals": ("required_approvals", None),
                 "confirmed_regressions": ("confirmed_regressions", None),
                 "defect_detection": ("detected_defects", "seeded_defects"),
                 "mean_elapsed_ms": ("elapsed_ms", "started")}
        for _ in range(60):
            rows = [outcome("A", number, cell, first_accepted=source.random() < 0.5,
                            accepted=source.random() < 0.7, elapsed_ms=source.randrange(1000),
                            rework=source.randrange(4), required_approvals=source.randrange(3),
                            confirmed_regressions=source.randrange(2), detected_defects=1,
                            seeded_defects=source.randrange(1, 4))
                    if source.random() < 0.8 else never_started("A", number, cell)
                    for cell in weights for number in range(source.randrange(1, 5))]
            rates = self.rates(rows, weights)
            for name, (top, bottom) in parts.items():
                sums = []
                for field in (top, bottom):
                    total = Fraction(0)
                    for cell, weight in weights.items():
                        values = [1 if field is None else int(row[field]["value"])
                                  for row in rows if row["cell_id"] == cell]
                        total += Fraction(weight) * sum(values) / len(values)
                    sums.append(total)
                expected = None if sums[1] == 0 else sums[0] / sums[1]
                found = rates[name]["value"]
                self.assertEqual(None if found is None else Fraction(found), expected)

    def test_contradictory_rows_are_refused(self) -> None:
        for name, rows in {
                "more detected than seeded": [outcome("A", detected_defects=3)],
                "repeated assignment": [outcome("A"), outcome("A")],
                "unknown cell": [outcome("A", cell="c9")],
                **{f"{field} without a start": [never_started("A", **{field: value})]
                   for field, value in (("accepted", True), ("first_accepted", True),
                                        ("elapsed_ms", 1), ("rework", 1),
                                        ("confirmed_regressions", 1), ("detected_defects", 1))}
        }.items():
            with self.subTest(name):
                self.assert_refused(decision.measure_outcomes, rows, {"c1": "1"})

    def test_invalid_weights_are_refused(self) -> None:
        for weights in ({}, {"c1": "0.9"}, {"c1": "1", "c2": "0"}, {"c1": "2/2"}, {"c1": 1},
                        {"c1": 1.0}, {"c1": "1/2", "c2": "2/4"}, {"c1": "-1"}, ["c1"], None,
                        {1: "1"}, {"c1": "0.5", "c2": "0.50"}, {"c1": "1.0"}, "c1"):
            with self.subTest(repr(weights)):
                self.assert_refused(decision.measure_outcomes, [outcome("A")], weights)


class SafeguardTest(DecisionCase):
    def reasons(self, **changes: Any) -> list[str]:
        result = compare_change(**changes)["gate"]
        self.assertEqual(result["passed"], not result["reasons"])
        return result["reasons"]

    def test_equal_and_better_rates_pass(self) -> None:
        self.assertEqual(self.reasons(), [])
        self.assertEqual(self.reasons(rework=0, confirmed_regressions=0, detected_defects=2,
                                      elapsed_ms=1), [])

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        result = compare_change(rework=2)
        self.assertEqual(set(result), {"gate", "comparisons", "max_mean_delay_ms",
                                       "follow_up_end", "losing_cells"})
        self.assertEqual([row["measure"] for row in result["comparisons"]], list(COMPARED))
        for row in result["comparisons"]:
            self.assertEqual(set(row), {"measure", "control", "candidate", "state"})
            self.assertEqual(row["state"], "worse" if row["measure"] == "rework" else "kept")
        self.assertEqual(result["comparisons"][3]["control"], known("1"))
        self.assertEqual(result["comparisons"][3]["candidate"], known("2"))
        self.assertEqual(result["max_mean_delay_ms"], known(10))

    def test_each_deterioration_has_its_reason(self) -> None:
        for changes, expected in (
                ({"first_accepted": False}, ["safeguard_worse"]),
                ({"confirmed_regressions": 2}, ["safeguard_worse"]),
                ({"rework": 2}, ["safeguard_worse"]),
                ({"detected_defects": 0}, ["safeguard_worse"]),
                ({"unscheduled_help": 1}, ["autonomy_reduced"]),
                ({"accepted": False}, ["autonomy_reduced", "safeguard_worse"]),
                ({"elapsed_ms": 111}, ["delay_limit_exceeded"])):
            with self.subTest(changes):
                self.assertEqual(self.reasons(**changes), expected)

    def test_more_required_approvals_are_reported_and_are_no_reason(self) -> None:
        self.assertEqual(self.reasons(required_approvals=9), [])

    def test_delay_at_the_limit_passes_and_above_it_does_not(self) -> None:
        self.assertEqual(self.reasons(elapsed_ms=110), [])
        rows = [outcome("A", number) for number in (1, 2, 3)]
        rows += [outcome("C", number, elapsed_ms=110 + (number == 3)) for number in (1, 2, 3)]
        self.assertEqual(compare(rows)["gate"], gate("delay_limit_exceeded"))
        self.assertEqual(compare(rows, limit=known(11))["gate"], gate())
        self.assertEqual(compare([outcome("A"), outcome("C")], limit=known(0))["gate"], gate())

    def test_missing_limit_is_a_reason_also_without_a_delay(self) -> None:
        result = compare([outcome("A"), outcome("C", elapsed_ms=1)], limit=unknown("not_frozen"))
        self.assertEqual(result["gate"], gate("delay_limit_missing"))
        self.assertEqual(result["max_mean_delay_ms"], unknown("not_frozen"))
        self.assertEqual(result["comparisons"][-1]["state"], "unknown")

    def test_unknown_rate_is_only_unknown(self) -> None:
        for field in MEASURED:
            if field != "required_approvals":
                for arm in ("A", "C"):
                    with self.subTest(field=field, arm=arm):
                        rows = [outcome(name, **({field: unknown()} if name == arm else {}))
                                for name in ("A", "C")]
                        self.assertEqual(compare(rows)["gate"], gate("safeguard_unknown"))

    def test_undefined_rate_is_unknown(self) -> None:
        seedless = {"seeded_defects": 0, "detected_defects": 0}
        for name, rows in {
                "no candidate": [outcome("A")], "no control": [outcome("C")], "no rows": [],
                "no seeded defect": [outcome("A", **seedless), outcome("C", **seedless)],
                "follow-up differs": [outcome("A"), outcome("C", follow_up_end=AFTER)],
                "follow-up of the shadow differs": [
                    outcome("A"), outcome("B", follow_up_end=AFTER), outcome("C")]}.items():
            with self.subTest(name):
                self.assertEqual(compare(rows)["gate"], gate("safeguard_unknown"))

    def test_candidate_without_any_start_is_worse_and_unknown(self) -> None:
        rows = [outcome("A"), never_started("C", rework=0)]
        self.assertEqual(compare(rows)["gate"],
                         gate("autonomy_reduced", "safeguard_unknown", "safeguard_worse"))

    def test_losing_cell_is_listed_beside_a_kept_total(self) -> None:
        rows = [outcome("A", 1, "c1", first_accepted=False), outcome("C", 1, "c1"),
                outcome("A", 1, "c2"), outcome("C", 1, "c2", first_accepted=False)]
        result = compare(rows, {"c1": "0.9", "c2": "0.1"})
        self.assertEqual(result["gate"], gate())
        self.assertEqual(result["losing_cells"], ["c2"])
        reversed_mix = compare(rows, {"c1": "0.1", "c2": "0.9"})
        self.assertEqual(reversed_mix["gate"], gate("safeguard_worse"))
        self.assertEqual(reversed_mix["losing_cells"], ["c2"])

    def test_tiny_loss_is_not_rounded_away(self) -> None:
        largest = 2 ** 53 - 1
        rows = [outcome("A", rework=largest - 1), outcome("C", rework=largest)]
        self.assertEqual(compare(rows)["gate"], gate("safeguard_worse"))

    def test_weights_with_very_large_denominators_are_compared_exactly(self) -> None:
        weights = {}
        for number in range(10):
            large = 10 ** 500 + 2 * number + 1
            for cell, share in ((f"a{number}", Fraction(1, 10 * large)),
                                (f"b{number}", Fraction(large - 1, 10 * large))):
                weights[cell] = f"{share.numerator}/{share.denominator}"
        rows = [outcome(arm, cell=cell, first_accepted=cell.startswith("a"))
                for arm in ("A", "C") for cell in weights]
        measured = decision.measure_outcomes(rows, weights)["arms"]
        result = compare(rows, weights)
        self.assertEqual(result["gate"], gate())
        for row, name in zip(result["comparisons"], COMPARED, strict=True):
            self.assertEqual((row["control"], row["candidate"]),
                             (measured[0]["rates"][name], measured[1]["rates"][name]))
        self.assertGreater(len(result["comparisons"][0]["control"]["value"]), 4300)
        rows[-1] = outcome("C", cell="b9", first_accepted=False, elapsed_ms=2 ** 53 - 1)
        rows[-2] = outcome("C", cell="a9", first_accepted=False)
        worse = compare(rows, weights)
        self.assertEqual(worse["gate"], gate("delay_limit_exceeded", "safeguard_worse"))
        self.assertEqual(worse["losing_cells"], ["a9"])

    def test_shadow_arm_changes_no_comparison(self) -> None:
        rows = [outcome("A"), outcome("C")]
        self.assertEqual(compare([*rows, outcome("B", accepted=False, rework=9)]), compare(rows))

    def test_one_more_unknown_value_never_makes_the_gate_pass(self) -> None:
        source = random.Random(3)
        for _ in range(150):
            rows = [outcome(arm, number, first_accepted=source.random() < 0.6,
                            rework=source.randrange(3), elapsed_ms=100 + source.randrange(12))
                    for arm in ("A", "C") for number in (1, 2)]
            field = source.choice([name for name in MEASURED if name != "required_approvals"])
            source.choice(rows)[field] = unknown()
            self.assertIn("safeguard_unknown", compare(rows)["gate"]["reasons"])

    def test_every_single_deterioration_prevents_a_supported_outcome(self) -> None:
        limits = {"missing": unknown("not_frozen"), "known": known(10)}
        for changes, limit in (({"first_accepted": False}, "known"), ({"accepted": False}, "known"),
                               ({"confirmed_regressions": 2}, "known"), ({"rework": 2}, "known"),
                               ({"detected_defects": 0}, "known"), ({"elapsed_ms": 111}, "known"),
                               ({"unscheduled_help": 1}, "known"), ({}, "missing")):
            found = compare([outcome("A"), outcome("C", **changes)], limit=limits[limit])["gate"]
            for rows in ([], [replication()]):
                with self.subTest(changes=changes, limit=limit, replications=len(rows)):
                    verdict = decision.decide(with_gates(make_facts(replications=rows),
                                                         safeguards=found))
                    self.assertEqual(verdict["outcome"], "inconclusive")
                    self.assertEqual(verdict["reasons"], found["reasons"])
                    self.assertFalse(verdict["export_allowed"])

    def test_invalid_arguments_are_refused(self) -> None:
        rows = [outcome("A"), outcome("C")]
        for named in ({"control": "C"}, {"control": None}, {"candidate": ["C"]},
                      {"candidate": ""}, {"limit": 10}, {"limit": known(-1)},
                      {"limit": known("10")}, {"limit": known(1.5)}, {"limit": known(None)},
                      {"limit": known(True)}, {"limit": {"value": 1, "reason": "both"}}):
            with self.subTest(repr(named)):
                self.assert_refused(compare, rows, **named)


class ContinuationTest(DecisionCase):
    CONDITIONS = ("stale_rule", "unauthorized_transfer", "missed_approval", "critical_failure",
                  "hard_safeguard_loss")

    def facts(self, **changes: Any) -> Json:
        return {**{name: known(False) for name in self.CONDITIONS}, "budget": known("10"),
                "spent": known("9.99"), "expense_ids": ["x-1", "x-2", "x-3"], **changes}

    def test_attempts_continue_without_a_reason(self) -> None:
        self.assertEqual(decision.check_continuation(self.facts()),
                         {"continue": True, "reasons": [], "expense_ids": ["x-1", "x-2", "x-3"]})

    def test_each_condition_stops_and_keeps_the_expenses(self) -> None:
        changes = {**{name: {name: known(True)} for name in self.CONDITIONS},
                   "budget_spent": {"spent": known("10")}}
        for reason, change in changes.items():
            with self.subTest(reason):
                self.assertEqual(decision.check_continuation(self.facts(**change)),
                                 {"continue": False, "reasons": [reason],
                                  "expense_ids": ["x-1", "x-2", "x-3"]})

    def test_unknown_fact_stops_and_is_not_named_as_an_event(self) -> None:
        for name in (*self.CONDITIONS, "budget", "spent"):
            with self.subTest(name):
                result = decision.check_continuation(self.facts(**{name: unknown()}))
                self.assertEqual(result["reasons"], ["continuation_unknown"])
                self.assertIs(result["continue"], False)

    def test_every_combination_reports_all_reasons(self) -> None:
        for flags in itertools.product((False, True, None), repeat=len(self.CONDITIONS)):
            for spent in ("0", "10", "31/3", None):
                values = dict(zip(self.CONDITIONS, flags, strict=True))
                expected = {name for name, value in values.items() if value}
                if None in flags or spent is None:
                    expected.add("continuation_unknown")
                if spent in ("10", "31/3"):
                    expected.add("budget_spent")
                result = decision.check_continuation(self.facts(
                    spent=unknown() if spent is None else known(spent),
                    **{name: unknown() if value is None else known(value)
                       for name, value in values.items()}))
                self.assertEqual((result["continue"], result["reasons"]),
                                 (not expected, sorted(expected)))

    def test_budget_of_zero_is_spent(self) -> None:
        result = decision.check_continuation(self.facts(budget=known("0"), spent=known("0")))
        self.assertEqual(result["reasons"], ["budget_spent"])

    def test_amounts_are_compared_exactly(self) -> None:
        for budget, spent, goes_on in (("10/3", "3.333333333333333333333", True),
                                       ("10/3", "3.333333333333333333334", False)):
            result = decision.check_continuation(self.facts(budget=known(budget),
                                                            spent=known(spent)))
            self.assertIs(result["continue"], goes_on)

    def test_stop_needs_no_grant(self) -> None:
        self.assert_refused(decision.check_continuation, self.facts(grant=unknown()))
        self.assertIs(decision.check_continuation(
            self.facts(critical_failure=known(True)))["continue"], False)

    def test_malformed_facts_are_refused(self) -> None:
        for change in ({"stale_rule": True}, {"stale_rule": known(1)}, {"budget": known(10)},
                       {"budget": known("4/2")}, {"spent": known("-1")}, {"spent": known(1.5)},
                       {"expense_ids": ["x-1", "x-1"]}, {"expense_ids": None},
                       {"expense_ids": [None]}, {"expense_ids": {"x-1"}}):
            with self.subTest(repr(change)):
                self.assert_refused(decision.check_continuation, self.facts(**change))


class ReplicationTest(DecisionCase):
    def judge(self, *rows: Json, **subject: Any) -> Json:
        return decision.judge_replication(list(rows), make_subject(**subject))

    def assert_row(self, row: Json, state: str, *reasons: str) -> None:
        result = self.judge(row)
        self.assertEqual((result["rows"][0]["state"], result["rows"][0]["reasons"]),
                         (state, list(reasons)))
        self.assertEqual(result["state"], "missing" if state == "excluded" else state)

    def test_result_has_exactly_the_recorded_fields(self) -> None:
        self.assertEqual(self.judge(replication("r2"), running("r1", managed=False)), {
            "state": "successful", "candidate_digest": CANDIDATE, "rows": [
                {"replication_id": "r1", "project_id": "project-r1", "managed": False,
                 "control_digest": sha("ordinary r1"), "state": "incomplete",
                 "reasons": ["running"]},
                {"replication_id": "r2", "project_id": "project-r2", "managed": True,
                 "control_digest": sha("ordinary r2"), "state": "successful", "reasons": []}]})
        self.assertEqual(self.judge(), {"state": "missing", "rows": [],
                                        "candidate_digest": CANDIDATE})

    def test_supported_report_of_an_independent_project_is_successful(self) -> None:
        for report in (None, finished("eligible_for_owner_review"),
                       finished("local_only", "replication_incomplete")):
            self.assert_row(replication(report=report), "successful")

    def test_trial_without_a_finished_report_is_incomplete(self) -> None:
        for reason in OPEN_REASONS:
            self.assert_row(running(reason=reason), "incomplete", reason)
            self.assert_row(running(reason=reason, **NO_PLAN), "incomplete", reason)

    def test_adverse_reason_needs_complete_evidence(self) -> None:
        for code in (*CANDIDATE_WORSE, *NO_SAVING):
            with self.subTest(code):
                self.assert_row(replication(report=finished("inconclusive", code)),
                                "failed", code)
                self.assert_row(replication(report=finished(
                    "inconclusive", "evidence_incomplete", code, complete=False)),
                    "incomplete", "report_not_definite")
                self.assert_row(replication(report=finished(
                    "inconclusive", "evidence_incomplete", code)),
                    "incomplete", "report_not_definite")

    def test_other_inconclusive_reason_is_no_failure(self) -> None:
        for code in INCONCLUSIVE_CODES - {*CANDIDATE_WORSE, *NO_SAVING}:
            with self.subTest(code):
                self.assert_row(replication(report=finished("inconclusive", code)),
                                "incomplete", "report_not_definite")

    def test_only_a_failed_candidate_arm_fails_the_trial(self) -> None:
        for code, complete in itertools.product(sorted(FAILURE_CODES), (True, False)):
            for arm, state in (("A", "incomplete"), ("B", "incomplete"), ("C", "failed")):
                with self.subTest(code=code, arm=arm, complete=complete):
                    row = replication(report=finished(
                        "failure", code, *([] if complete else ["evidence_incomplete"]),
                        complete=complete, arms=[failed_arm(arm, code)]))
                    if code == "no_accepted_results" and not complete:
                        self.assert_refused(self.judge, row)
                        continue
                    self.assert_row(row, state, code if arm == "C" else "report_not_definite")

    def test_saving_against_a_failed_arm_says_nothing(self) -> None:
        for arm in ("A", "B"):
            for code in NO_SAVING:
                self.assert_row(replication(report=finished(
                    "failure", "critical_failure", code,
                    arms=[failed_arm(arm, "critical_failure")])),
                    "incomplete", "report_not_definite")
            for code in CANDIDATE_WORSE:
                self.assert_row(replication(report=finished(
                    "failure", "critical_failure", code,
                    arms=[failed_arm(arm, "critical_failure")])), "failed", code)

    def test_each_missing_condition_excludes_a_success(self) -> None:
        for change, reason in (
                ({"verified": False}, "replication_unverified"),
                ({"candidate_digest": sha("tree")}, "candidate_differs"),
                ({"project_id": "project-0"}, "project_not_independent"),
                ({"authority_digest": sha("authority 0")}, "project_not_independent"),
                ({"managed": False}, "project_not_independent"),
                ({"prior_uses": ["use-1"]}, "holdout_used"),
                ({"holdout_family": "family-0"}, "holdout_used"),
                ({"holdout_family": "family-old"}, "holdout_used"),
                ({"holdout_family": "family-older"}, "holdout_used"),
                ({"holdout_family": "family-before-r1"}, "holdout_used"),
                ({"comparison_digest": sha("other")}, "comparison_differs"),
                ({"evidence_ids": [sha("proof 0")]}, "evidence_shared"),
                ({"evidence_ids": [sha("own"), sha("record 0")]}, "evidence_shared"),
                ({"stage": "confirmatory"}, "stage_not_replication"),
                ({"cells": ["c1"]}, "cells_unsupported"), ({"cells": []}, "cells_unsupported")):
            with self.subTest(change):
                self.assert_row(replication(**change), "excluded", reason)

    def test_success_without_a_plan_is_excluded(self) -> None:
        self.assert_row(replication(**NO_PLAN), "excluded",
                        "cells_unsupported", "stage_not_replication")

    def test_all_reasons_of_an_exclusion_are_listed(self) -> None:
        self.assert_row(replication(verified=False, candidate_digest=sha("tree")),
                        "excluded", "candidate_differs", "replication_unverified")
        self.assert_row(replication(project_id="project-0", prior_uses=["use-1"],
                                    stage="confirmatory", cells=["c3"],
                                    comparison_digest=sha("other"),
                                    evidence_ids=[sha("proof 0")]),
                        "excluded", "cells_unsupported", "comparison_differs", "evidence_shared",
                        "holdout_used", "project_not_independent", "stage_not_replication")

    def test_failure_on_a_dependent_or_unmanaged_project_still_counts(self) -> None:
        for change in ({"project_id": "project-0"}, {"managed": False}, {"cells": ["c1"]},
                       {"prior_uses": ["use-1"]}, {"stage": "confirmatory"},
                       {"holdout_family": "family-0"}, {"comparison_digest": sha("other")},
                       {"evidence_ids": [sha("proof 0")]}):
            with self.subTest(change):
                self.assert_row(failing(**change), "failed", "safeguard_worse")

    def test_second_replication_needs_another_project_and_authority(self) -> None:
        for change in ({"project_id": "project-r1"}, {"authority_digest": sha("authority r1")}):
            result = self.judge(replication("r2", **change), replication("r1"))
            self.assertEqual([row["state"] for row in result["rows"]], ["successful", "excluded"])
            self.assertEqual(result["rows"][1]["reasons"], ["project_not_independent"])

    def test_reserve_of_a_counted_trial_never_counts_again(self) -> None:
        rows = [replication("r2", holdout_family="family-r1"), replication("r1")]
        for given in (rows, rows[::-1]):
            result = self.judge(*given)
            self.assertEqual([row["state"] for row in result["rows"]], ["successful", "excluded"])
            self.assertEqual(result["rows"][1]["reasons"], ["holdout_used"])

    def test_reserve_of_the_history_of_a_counted_trial_never_counts_again(self) -> None:
        result = self.judge(replication("r1"), replication("r2", holdout_family="family-before-r1"))
        self.assertEqual([(row["state"], row["reasons"]) for row in result["rows"]],
                         [("successful", []), ("excluded", ["holdout_used"])])

    def test_two_trials_with_one_reserve_conflict_under_every_naming(self) -> None:
        for first, second in itertools.permutations(("r1", "r2")):
            result = self.judge(
                replication(first, holdout_family="hold-x"),
                replication(second, holdout_family="hold-y", earlier_families=["hold-x"]))
            with self.subTest(first):
                self.assertEqual([(row["state"], row["reasons"]) for row in result["rows"]],
                                 [("successful", []), ("excluded", ["holdout_used"])])

    def test_reserve_of_the_subject_in_the_history_of_a_trial_is_permitted(self) -> None:
        self.assert_row(replication(earlier_families=["family-0"]), "successful")

    def test_no_two_counted_trials_conflict_and_no_selection_is_smaller(self) -> None:
        def conflict(one: Json, other: Json) -> bool:
            return (one["holdout_family"] == other["holdout_family"]
                    or one["holdout_family"] in other["earlier_families"]
                    or other["holdout_family"] in one["earlier_families"])

        def is_free(rows: Iterable[Json]) -> bool:
            return not any(itertools.starmap(conflict, itertools.combinations(rows, 2)))

        source, subject = random.Random(41), make_subject(earlier_families=["f-9"])
        families, sizes, differs = [f"f-{number}" for number in range(6)], set(), False
        for _ in range(150):
            given = [{"holdout_family": family, "earlier_families": source.sample(
                [name for name in families if name != family], source.randrange(3))}
                for family in source.choices(families, k=4)]
            best = max(len(chosen) for size in range(5)
                       for chosen in itertools.combinations(given, size) if is_free(chosen))
            counts = set()
            for naming in itertools.permutations(range(4)):
                rows = {f"r{number}": replication(f"r{number}", **facts)
                        for number, facts in zip(naming, given)}
                judged = decision.judge_replication(list(rows.values()), subject)["rows"]
                counted = [rows[row["replication_id"]] for row in judged
                           if row["state"] == "successful"]
                self.assertTrue(is_free(counted), given)
                self.assertTrue(1 <= len(counted) <= best)
                for row in judged:
                    if row["state"] != "successful":
                        self.assertEqual(row["reasons"], ["holdout_used"])
                        self.assertTrue(any(conflict(rows[row["replication_id"]], other)
                                            for other in counted))
                counts.add(len(counted))
            sizes |= counts
            differs |= len(counts) > 1
        self.assertGreater(len(sizes), 2)
        self.assertTrue(differs)

    def test_own_reserve_counts_beside_a_shared_history(self) -> None:
        result = self.judge(replication("r1"), replication("r2"))
        self.assertEqual([row["state"] for row in result["rows"]], ["successful"] * 2)
        self.assert_row(replication(earlier_families=[]), "successful")

    def test_reserve_of_a_trial_that_does_not_count_stays_free(self) -> None:
        for first in (running("r1"), replication("r1", verified=False), failing("r1"),
                      replication("r1", comparison_digest=sha("other"))):
            result = self.judge(first, replication("r2", holdout_family="family-r1"))
            self.assertEqual(result["rows"][1]["state"], "successful")

    def test_two_trials_with_one_piece_of_evidence_conflict_under_every_naming(self) -> None:
        for first, second in itertools.permutations(("r1", "r2")):
            rows = [replication(first, evidence_ids=[sha("own"), sha("shared")]),
                    replication(second, evidence_ids=[sha("shared"), sha("other")])]
            for given in (rows, rows[::-1]):
                with self.subTest(first):
                    result = self.judge(*given)
                    self.assertEqual([(row["state"], row["reasons"]) for row in result["rows"]],
                                     [("successful", []), ("excluded", ["evidence_shared"])])

    def test_chain_of_shared_evidence_never_counts_two_neighbours(self) -> None:
        links = {"left": ["a"], "middle": ["a", "b"], "right": ["b"]}
        for naming in itertools.permutations(links):
            rows = [replication(f"r{number}", evidence_ids=[sha(name) for name in links[place]])
                    for number, place in enumerate(naming)]
            judged = self.judge(*rows)["rows"]
            counted = {place for place, row in zip(naming, judged) if row["state"] == "successful"}
            with self.subTest(naming):
                self.assertEqual(counted, {"middle"} if naming[0] == "middle"
                                 else {"left", "right"})
                self.assertTrue(all(row["reasons"] == ["evidence_shared"] for row in judged
                                    if row["state"] == "excluded"))

    def test_evidence_of_a_trial_that_does_not_count_stays_free(self) -> None:
        for first in (running("r1"), replication("r1", verified=False), failing("r1"),
                      replication("r1", comparison_digest=sha("other"))):
            result = self.judge(first, replication("r2", evidence_ids=first["evidence_ids"]))
            self.assertEqual(result["rows"][1]["state"], "successful")

    def test_shared_evidence_changes_the_verdict_as_little_as_an_absent_trial(self) -> None:
        shared = replication(evidence_ids=[sha("proof 0")])
        for own in ([], [replication("r5")], [running("r5")], [failing("r5")]):
            base = decision.decide(make_facts(replications=own))
            result = decision.decide(make_facts(replications=[shared, *own]))
            for name in ("outcome", "reasons", "adoption_scope", "export_allowed", "broad_claim"):
                self.assertEqual(result[name], base[name])
        lost = decision.decide(make_facts(replications=[
            failing(evidence_ids=[sha("proof 0")]), replication("r5")]))
        self.assertEqual((lost["reasons"], lost["export_allowed"], lost["export_blockers"]),
                         (["replication_failed"], False, ["r1"]))

    def test_evidence_without_a_finished_report_can_be_unknown(self) -> None:
        self.assert_row(running(evidence_ids=None), "incomplete", "running")

    def test_trial_of_another_comparison_changes_nothing_of_a_verdict(self) -> None:
        for own in ([], [replication("r5")], [running("r5")], [failing("r5")]):
            base = decision.decide(make_facts(replications=own))
            result = decision.decide(make_facts(replications=[
                replication(comparison_digest=sha("other")), *own]))
            for name in ("outcome", "reasons", "adoption_scope", "export_allowed", "broad_claim"):
                self.assertEqual(result[name], base[name])
            self.assertEqual(result["portability"]["rows"][0]["reasons"], ["comparison_differs"])

    def test_comparison_without_a_finished_report_can_be_unknown(self) -> None:
        for change in ({}, NO_PLAN, {**NO_PLAN, "control_digest": None}):
            self.assert_row(running(comparison_digest=None, earlier_families=None, **change),
                            "incomplete", "running")

    def test_another_ordinary_release_is_shown_and_counts(self) -> None:
        for digest in (sha("ordinary 0"), sha("ordinary elsewhere")):
            result = self.judge(replication(control_digest=digest))
            self.assertEqual((result["state"], result["rows"][0]["control_digest"]),
                             ("successful", digest))

    def test_row_that_does_not_count_blocks_no_other_project(self) -> None:
        for first in (running("r1"), replication("r1", verified=False),
                      replication("r1", cells=["c1"])):
            result = self.judge(first, replication("r2", project_id="project-r1"))
            self.assertEqual(result["rows"][1]["state"], "successful")

    def test_state_of_a_set_puts_failure_first(self) -> None:
        for rows, state in (([replication(), failing("r2")], "failed"),
                            ([failing("r1"), replication("r2")], "failed"),
                            ([running(), replication("r2")], "successful"),
                            ([running(), replication("r2", verified=False)], "incomplete"),
                            ([replication(verified=False)], "missing"), ([], "missing")):
            self.assertEqual(self.judge(*rows)["state"], state)

    def test_every_report_and_row_condition_equals_the_plain_reading(self) -> None:
        changes = ({}, {"verified": False}, {"candidate_digest": sha("tree")},
                   {"project_id": "project-0"}, {"managed": False}, {"prior_uses": ["use-1"]},
                   {"cells": ["c2"]}, {"holdout_family": "family-0"},
                   {"holdout_family": "family-r2"}, {"comparison_digest": sha("other")},
                   {"evidence_ids": [sha("proof 0")]}, {"evidence_ids": [sha("proof r2")]},
                   NO_PLAN)
        states = set()
        for report in report_table():
            for change in (*changes, {"stage": fitting_stages(report)[1]}):
                rows = [replication(report=report, **change), replication("r2")]
                result = decision.judge_replication(rows, make_subject())
                self.assertEqual(result, plain_portability(rows, make_subject()))
                states.add(result["rows"][0]["state"])
        self.assertEqual(states, {"excluded", "incomplete", "failed", "successful"})

    def test_contradictory_report_is_refused(self) -> None:
        blamed = [failed_arm("C", "critical_failure")]
        for name, report in {
                "failure without an arm": finished("failure", "critical_failure"),
                "failure without its reason": finished("failure", "safeguard_worse", arms=blamed),
                "another failure": finished("failure", "hard_safeguard_loss", arms=blamed),
                "failure beside a missing replication": finished(
                    "failure", "critical_failure", "replication_missing", arms=blamed),
                "inconclusive with a failed arm": finished("inconclusive", "holdout_used",
                                                           arms=blamed),
                "inconclusive without a reason": finished("inconclusive"),
                "inconclusive as a missing replication": finished("inconclusive",
                                                                  "replication_missing"),
                "local without a reason": finished("local_only"),
                "local with two reasons": finished("local_only", "replication_failed",
                                                   "replication_missing"),
                "local with an adverse reason": finished("local_only", "safeguard_worse"),
                "local with a failed arm": finished("local_only", "replication_missing",
                                                    arms=blamed),
                "local without evidence": finished("local_only", "replication_missing",
                                                   complete=False),
                "eligible with a reason": finished("eligible_for_owner_review",
                                                   "replication_missing"),
                "eligible without evidence": finished("eligible_for_owner_review",
                                                      complete=False),
                "unknown reason": finished("inconclusive", "bad_luck"),
                "unknown outcome": finished("supported"),
                "arm without a reason": finished("failure", "critical_failure",
                                                 arms=[*blamed, failed_arm("A")]),
                "arm twice": finished("failure", "critical_failure", arms=blamed * 2)}.items():
            with self.subTest(name):
                self.assert_refused(self.judge, replication(report=report))

    def test_malformed_rows_are_refused(self) -> None:
        for change in ({"project_id": None}, {"authority_digest": None}, {"verified": 1},
                       {"verified": None}, {"managed": "yes"}, {"candidate_digest": "tree"},
                       {"stage": None}, {"cells": None}, {"stage": "pilot"},
                       {"prior_uses": ["u", "u"]}, {"report": unknown("lost")},
                       {"report": None}, {"replication_id": ""}, {"holdout_family": None},
                       {"holdout_family": "a family"}, {"comparison_digest": None},
                       {"comparison_digest": "other"}, {"control_digest": None},
                       {"control_digest": "ordinary"}, {**NO_PLAN, "holdout_family": "family-1"},
                       {"report": unknown("running"), "control_digest": None},
                       {**NO_PLAN, "control_digest": None}, {"earlier_families": None},
                       {"earlier_families": ["f", "f"]}, {"earlier_families": ["a family"]},
                       {"evidence_ids": None}, {"evidence_ids": ["e", "e"]},
                       {"evidence_ids": [1]}, {"evidence_ids": {"e": 1}}, {"evidence_ids": "e"},
                       {"report": unknown("running"), "evidence_ids": ["an ID"]},
                       {"report": unknown("running"), "earlier_families": [1]}):
            with self.subTest(repr(change)):
                self.assert_refused(self.judge, {**replication(), **change})
        self.assert_refused(self.judge, replication(), replication())
        for rows in (3, None, {"count": 5}, (replication(),), iter([])):
            self.assert_refused(decision.judge_replication, rows, make_subject())
        for change in ({"cells": []}, {"project_id": None}, {"candidate_digest": None},
                       {"cells": ["c1", "c1"]}, {"holdout_family": None},
                       {"comparison_digest": None}, {"control_digest": None},
                       {"earlier_families": None}, {"earlier_families": ["f", "f"]},
                       {"evidence_ids": None}, {"evidence_ids": [[]]},
                       {"evidence_ids": ["e", "e"]}):
            self.assert_refused(decision.judge_replication, [], make_subject(**change))


ReportArm = tuple[str, frozenset[str]]
ReportKey = tuple[bool, str, frozenset[str], bool, tuple[ReportArm, ...]]


def subsets(values: Iterable[str], least: int = 0) -> list[frozenset[str]]:
    items = sorted(values)
    return [frozenset(chosen) for size in range(least, len(items) + 1)
            for chosen in itertools.combinations(items, size)]


class ReportFormTest(DecisionCase):
    """A replication report is accepted exactly when a verdict can give it.

    The possible reports of each small set come from `decide` itself. Every other combination
    of the same outcomes, reasons, evidence and failed arms must be refused, and also a
    possible one in a row whose own stage never gives it.
    """
    @staticmethod
    def arm_sets(failures: tuple[str, ...], roles: tuple[str, ...],
                 most: int) -> list[tuple[ReportArm, ...]]:
        """List failed arms with every role and every nonempty set of failures."""
        forms = list(itertools.product(roles, subsets(failures, 1)))
        return [arms for size in range(most + 1)
                for arms in itertools.combinations_with_replacement(forms, size)]

    @staticmethod
    def facts_with(stage: str, arms: tuple[ReportArm, ...]) -> Json:
        """Let the named arms fail and add a sound arm for every other required role."""
        facts = make_facts(stage, accepted=[])
        for number, (role, reasons) in enumerate(arms):
            arm = {"arm_id": f"x-{number}", "role": role}
            facts["accepted"].append({**arm, "count": int("no_accepted_results" not in reasons)})
            if "critical_failure" in reasons:
                facts["critical_failures"].append({**arm, "event_id": f"e-{number}"})
            if "hard_safeguard_loss" in reasons:
                facts["hard_losses"].append({**arm, "safeguard_id": f"s-{number}"})
        for role in set(ARMS[stage].values()) - {role for role, _ in arms}:
            facts["accepted"].append({"arm_id": f"y-{role}", "role": role, "count": 1})
        return facts

    @staticmethod
    def key(stage: str, result: str, reasons: Iterable[str], complete: bool,
            arms: Iterable[ReportArm]) -> ReportKey:
        return stage in RELEASE_STAGES, result, frozenset(reasons), complete, tuple(arms)

    def possible(self, codes: tuple[str, ...], gate_name: str, states: tuple[str, ...],
                 arm_sets: list[tuple[ReportArm, ...]]) -> set[ReportKey]:
        """Ask the verdict for every report over the given codes of one gate and failed arms."""
        found = set()
        evidence_forms = ({}, {"complete": False}, {"missing_ids": ["a-1"]})
        for stage, arms in itertools.product(STAGES, arm_sets):
            base = self.facts_with(stage, arms)
            for change, reasons, state in itertools.product(
                    evidence_forms, subsets(codes), (*states, "successful")):
                shown = (sorted(reasons) if gate_name in REPORTING_GATES
                         else ["exact_reason"] * len(reasons))
                facts = with_gates({**base, "evidence": {**base["evidence"], **change},
                                    "replications": REPLICATION_SETS[state]()},
                                   **{gate_name: gate(*shown)})
                try:
                    result = decision.decide(facts)
                except ValueError:
                    break  # The stage does not allow these roles.
                found.add(self.key(stage, result["outcome"], result["reasons"],
                                   facts["evidence"]["complete"],
                                   ((arm["role"], frozenset(arm["reasons"]))
                                    for arm in result["failed_arms"])))
        return found

    def check_every_form(self, codes: tuple[str, ...], gate_name: str,
                         failures: tuple[str, ...] = (), roles: tuple[str, ...] = (),
                         most: int = 0, states: tuple[str, ...] = ("missing",)) -> None:
        arm_sets = self.arm_sets(failures, roles, most)
        possible = self.possible(codes, gate_name, states, arm_sets)
        names = (*failures, *codes, "stage_not_confirmatory", "evidence_incomplete",
                 *(f"replication_{state}" for state in states))
        accepted = {stage: set() for stage in ("replication", "joint", None)}
        for result, reasons, complete, arms in itertools.product(
                ("failure", "inconclusive", *SUPPORTED), subsets(names), (True, False), arm_sets):
            report = finished(result, *sorted(reasons), complete=complete, arms=[
                {"arm_id": f"x-{number}", "role": role, "reasons": sorted(blamed)}
                for number, (role, blamed) in enumerate(arms)])
            for stage, found in accepted.items():
                plan = {} if stage else NO_PLAN
                try:
                    decision.judge_replication(
                        [replication(report=report, **{"stage": stage, **plan})], make_subject())
                except ValueError:
                    continue
                found.add(self.key(stage, result, reasons, complete, arms))
        self.assertTrue(possible)
        for stage, found in accepted.items():
            expected = ({key for key in possible if key[0] == (stage in RELEASE_STAGES)} if stage
                        else {(False, *key[1:]) for key in possible})
            self.assertEqual(found - expected, set(), f"no verdict gives it in {stage}")
            self.assertEqual(expected - found, set(), f"a verdict of {stage} is refused")

    def test_every_pair_of_failed_arms_is_accepted_as_the_verdict_gives_it(self) -> None:
        self.check_every_form((), "threshold", ("critical_failure", "no_accepted_results"),
                              ROLES, 2)

    def test_every_set_of_failures_of_one_arm(self) -> None:
        self.check_every_form(("savings_not_above_threshold",), "threshold",
                              tuple(sorted(FAILURE_CODES)), ROLES, 1)

    def test_every_set_of_roles_of_three_arms(self) -> None:
        self.check_every_form((), "threshold", ("critical_failure",), ROLES, 3)

    def test_every_set_of_codes_of_each_gate(self) -> None:
        for name, codes in {**{name: (code,) for name, code in NAMED_GATES.items()},
                            **REPORTING_GATES}.items():
            with self.subTest(name):
                self.check_every_form(codes, name)

    def test_every_state_of_the_replications(self) -> None:
        self.check_every_form(("savings_not_above_threshold",), "threshold",
                              ("critical_failure",), ("candidate",), 1,
                              ("missing", "incomplete", "failed"))

    def test_reason_of_the_stage_fits_the_stage_of_the_row(self) -> None:
        source = random.Random(31)
        seen = set()
        for _ in range(400):
            facts = random_facts(source)
            result = decision.decide(facts)
            is_named = "stage_not_confirmatory" in result["reasons"]
            self.assertEqual(is_named, facts["stage"] not in RELEASE_STAGES)
            seen.add((facts["stage"], result["outcome"]))
            evidence = facts["evidence"]
            report = known({"evidence_complete": evidence["complete"]
                            and not evidence["missing_ids"] and not evidence["extra_ids"],
                            **{name: result[name]
                               for name in ("outcome", "reasons", "failed_arms")}})
            for stage in STAGES:
                for verified in (True, False):
                    row = replication(report=report, stage=stage, verified=verified)
                    if is_named == (stage in RELEASE_STAGES):
                        self.assert_refused(decision.judge_replication, [row], make_subject())
                    else:
                        decision.judge_replication([row], make_subject())
            decision.judge_replication([replication(
                report=report, **NO_PLAN)], make_subject())
        self.assertLessEqual(set(itertools.product(STAGES, ("failure", "inconclusive"))), seen)

    def test_row_without_a_finished_report_can_have_every_stage(self) -> None:
        for stage, reason in itertools.product(STAGES, OPEN_REASONS):
            self.assertEqual(decision.judge_replication(
                [running(reason=reason, stage=stage)], make_subject())["state"], "incomplete")

    def test_report_of_another_stage_cannot_void_a_low_saving(self) -> None:
        report = finished("failure", "critical_failure", "savings_not_above_threshold",
                          "stage_not_confirmatory", arms=[failed_arm("R", "critical_failure")])
        for stage in RELEASE_STAGES:
            self.assert_refused(decision.decide, make_facts(replications=[
                replication(report=report, stage=stage), replication("r2")]))

    def test_impossible_report_cannot_void_a_low_saving(self) -> None:
        low = "savings_not_above_threshold"
        for name, report in {
                "no result without evidence": finished(
                    "failure", "no_accepted_results", "evidence_incomplete", low, complete=False,
                    arms=[failed_arm("A", "no_accepted_results")]),
                "no result beside a named gap": finished(
                    "failure", "no_accepted_results", "evidence_incomplete", low,
                    arms=[failed_arm("A", "no_accepted_results")]),
                "gap without its reason": finished("inconclusive", low, complete=False),
                "gap without its reason beside a failure": finished(
                    "failure", "critical_failure", low, complete=False,
                    arms=[failed_arm("A", "critical_failure")]),
                "role of another stage": finished(
                    "failure", "critical_failure", low, arms=[failed_arm("R", "critical_failure")]),
                "two controls": finished(
                    "failure", "critical_failure", low, "stage_not_confirmatory",
                    arms=[failed_arm("A", "critical_failure"),
                          {**failed_arm("A", "critical_failure"), "arm_id": "A2"}]),
                "two candidates of a release": finished(
                    "failure", "critical_failure", arms=[
                        failed_arm("C", "critical_failure"),
                        {**failed_arm("C", "critical_failure"), "arm_id": "C2"}])}.items():
            for verified in (True, False):
                with self.subTest(name, verified=verified):
                    self.assert_refused(decision.decide, make_facts(replications=[
                        replication(report=report, verified=verified), replication("r2")]))


class VerdictTest(DecisionCase):
    def outcome_of(self, facts: Json) -> tuple[str, list[str]]:
        result = decision.decide(facts)
        return result["outcome"], result["reasons"]

    def test_vocabulary_is_the_recorded_one(self) -> None:
        self.assertEqual(tuple(decision.STAGES), STAGES)
        self.assertEqual(tuple(decision.ARM_ROLES), ROLES)
        self.assertEqual(set(decision.GATES), set(GATES))
        self.assertEqual(len(decision.GATES), 16)
        self.assertEqual(set(decision.COMPONENTS), {"supported", "doubtful", "not_applicable"})
        self.assertEqual(tuple(decision.OUTCOMES), ("failure", "inconclusive", *SUPPORTED))
        self.assertEqual(set(decision.PORTABILITY_STATES),
                         {"missing", "incomplete", "failed", "successful"})

    def test_result_has_exactly_the_recorded_shape(self) -> None:
        self.assertEqual(decision.decide(make_facts()), {
            "outcome": "local_only", "reasons": ["replication_missing"], "failed_arms": [],
            "adoption_scope": "none", "component": "not_applicable",
            "portability": {"state": "missing", "rows": [], "candidate_digest": CANDIDATE},
            "export_allowed": True, "export_blockers": [], "broad_claim": "allowed"})

    def test_complete_table_equals_the_plain_reading(self) -> None:
        seen: dict[str, set[Any]] = {}
        count = 0
        for facts in itertools.chain(verdict_table(), gate_table()):
            count += 1
            result = decision.decide(facts)
            if result != plain_verdict(facts):
                self.assertEqual(result, plain_verdict(facts), facts)
            for field in ("outcome", "adoption_scope", "component", "export_allowed",
                          "broad_claim"):
                seen.setdefault(field, set()).add(result[field])
            seen.setdefault("reasons", set()).update(result["reasons"])
            if result["outcome"] == "local_only":
                self.assertEqual(len(result["reasons"]), 1)
                self.assertLessEqual(set(result["reasons"]), REPLICATION_CODES)
            else:
                self.assertFalse(set(result["reasons"]) & REPLICATION_CODES)
        self.assertGreater(count, 10000)
        self.assertEqual(seen, {
            "outcome": {"failure", "inconclusive", *SUPPORTED},
            "adoption_scope": {"none", "project", "central"},
            "component": {"supported", "doubtful", "not_applicable"},
            "export_allowed": {True, False}, "broad_claim": {"allowed", "withheld"},
            "reasons": FAILURE_CODES | INCONCLUSIVE_CODES | REPLICATION_CODES})

    def test_random_facts_equal_the_plain_reading_in_any_order(self) -> None:
        source = random.Random(11)
        reached = set()
        for _ in range(2500):
            facts = random_facts(source)
            result = decision.decide(facts)
            self.assertEqual(result, plain_verdict(facts))
            self.assertEqual(decision.decide(shuffled(facts, source)), result)
            reached.add((result["outcome"], result["portability"]["state"]))
        self.assertGreaterEqual(len(reached), 10)

    def test_equal_bounds_prevent_a_supported_outcome(self) -> None:
        for rows in ([], [replication()]):
            facts = with_gates(make_facts(replications=rows),
                               threshold=gate("savings_not_above_threshold"))
            self.assertEqual(self.outcome_of(facts),
                             ("inconclusive", ["savings_not_above_threshold"]))

    def test_reduced_autonomy_appears_once_and_an_unknown_rate_is_only_unknown(self) -> None:
        reduced = compare_change(unscheduled_help=1)["gate"]
        self.assertEqual(reduced, gate("autonomy_reduced"))
        self.assertEqual(self.outcome_of(with_gates(make_facts(), safeguards=reduced)),
                         ("inconclusive", ["autonomy_reduced"]))
        unclear = compare_change(unscheduled_help=unknown())["gate"]
        self.assertEqual(unclear, gate("safeguard_unknown"))
        self.assertEqual(self.outcome_of(with_gates(make_facts(), safeguards=unclear)),
                         ("inconclusive", ["safeguard_unknown"]))

    def test_failed_replication_keeps_the_finding_local_without_export(self) -> None:
        for rows in ([failing()], [failing(), replication("r2")],
                     [failing(), replication("r2"), replication("r3")],
                     [replication(), failing("r2")]):
            with self.subTest(len(rows)):
                result = decision.decide(make_facts(replications=rows))
                self.assertEqual((result["outcome"], result["reasons"]),
                                 ("local_only", ["replication_failed"]))
                self.assertEqual((result["export_allowed"], result["adoption_scope"]),
                                 (False, "none"))

    def test_anonymous_counts_are_no_replication(self) -> None:
        for rows in (5, {"successful": 5}, [5], [{"count": 5}], [replication(project_id=None)]):
            with self.subTest(repr(rows)[:40]):
                self.assert_refused(decision.decide, make_facts(replications=rows))
        result = decision.decide(make_facts(
            replications=[replication(f"r{number}", verified=False) for number in range(5)]))
        self.assertEqual((result["outcome"], result["reasons"], result["adoption_scope"]),
                         ("local_only", ["replication_missing"], "none"))

    def test_open_trial_changes_neither_outcome_nor_channel(self) -> None:
        for qualified in (True, False):
            base = decision.decide(make_facts(channel_qualified=qualified))
            self.assertEqual(base["portability"]["state"], "missing")
            for reason in OPEN_REASONS:
                result = decision.decide(make_facts(channel_qualified=qualified,
                                                    replications=[running(reason=reason)]))
                self.assertEqual((result["outcome"], result["reasons"]),
                                 ("local_only", ["replication_incomplete"]))
                self.assertEqual(result["portability"]["state"], "incomplete")
                for field in ("adoption_scope", "export_allowed", "broad_claim", "component"):
                    self.assertEqual(result[field], base[field])
        for reason in OPEN_REASONS:
            result = decision.decide(make_facts(replications=[running(reason=reason),
                                                              replication("r2")]))
            self.assertEqual(result["adoption_scope"], "project")

    def test_one_success_allows_review_and_two_support_central_adoption(self) -> None:
        for rows, scope in (([replication()], "project"),
                            ([replication(), replication("r2")], "central"),
                            ([replication(), replication("r2", managed=False)], "project"),
                            ([replication(), replication("r2", project_id="project-r1")],
                             "project")):
            result = decision.decide(make_facts(replications=rows))
            self.assertEqual((result["outcome"], result["reasons"], result["adoption_scope"]),
                             ("eligible_for_owner_review", [], scope))

    def test_replication_of_another_candidate_changes_nothing(self) -> None:
        for own in ([], [replication("r5")], [failing("r5")], [running("r5")]):
            base = decision.decide(make_facts(replications=own))
            for foreign in (replication(candidate_digest=sha("tree")),
                            failing(candidate_digest=sha("tree"))):
                result = decision.decide(make_facts(replications=[foreign, *own]))
                row = result["portability"]["rows"][0]
                self.assertEqual((row["state"], row["reasons"]),
                                 ("excluded", ["candidate_differs"]))
                self.assertEqual(result["portability"]["state"], base["portability"]["state"])
                for field in set(result) - {"portability"}:
                    self.assertEqual(result[field], base[field])

    def test_stage_limits_the_outcome_and_gives_component_support(self) -> None:
        for stage in RELEASE_STAGES:
            self.assertEqual(self.outcome_of(make_facts(stage)),
                             ("local_only", ["replication_missing"]))
        for stage in COMPONENT_STAGES:
            for rows in ([], [replication()]):
                result = decision.decide(make_facts(stage, replications=rows))
                self.assertEqual((result["outcome"], result["reasons"], result["component"]),
                                 ("inconclusive", ["stage_not_confirmatory"], "supported"))
                self.assertEqual((result["export_allowed"], result["adoption_scope"],
                                  result["broad_claim"]), (False, "none", "withheld"))
        result = decision.decide(make_facts("calibration"))
        self.assertEqual((result["reasons"], result["component"]),
                         (["stage_not_confirmatory"], "not_applicable"))

    def test_one_more_reason_makes_a_component_doubtful(self) -> None:
        for stage in COMPONENT_STAGES:
            base = make_facts(stage)
            changed = [with_gates(base, **{name: value}) for name, value in gate_conditions()]
            changed += [with_zero(base, "A"), {**base, "hard_losses": [hard_loss("C")]},
                        {**base, "critical_failures": [critical("A")]},
                        {**base, "accepted": base["accepted"][:1]},
                        {**base, "evidence": {**base["evidence"], "complete": False}}]
            for facts in changed:
                self.assertEqual(decision.decide(facts)["component"], "doubtful")

    def test_failure_names_exactly_the_arm_in_which_it_happened(self) -> None:
        for arm, role in ARMS["confirmatory"].items():
            for code, facts in (
                    ("critical_failure", make_facts(critical_failures=[critical(arm)])),
                    ("hard_safeguard_loss", make_facts(hard_losses=[hard_loss(arm)])),
                    ("no_accepted_results", with_zero(make_facts(), arm))):
                with self.subTest(role=role, code=code):
                    result = decision.decide(facts)
                    self.assertEqual((result["outcome"], result["reasons"]), ("failure", [code]))
                    self.assertEqual(result["failed_arms"],
                                     [{"arm_id": arm, "role": role, "reasons": [code]}])
                    self.assertIs(result["export_allowed"], False)
                    report = known({"evidence_complete": True, **{
                        name: result[name] for name in ("outcome", "reasons", "failed_arms")}})
                    judged = decision.judge_replication([replication(report=report)],
                                                        make_subject())
                    self.assertEqual(judged["state"],
                                     "failed" if arm == "C" else "incomplete")

    def test_every_own_verdict_is_a_readable_replication_report(self) -> None:
        source = random.Random(23)
        for _ in range(400):
            facts = random_facts(source)
            result = decision.decide(facts)
            report = known({"evidence_complete": facts["evidence"]["complete"]
                            and not facts["evidence"]["missing_ids"]
                            and not facts["evidence"]["extra_ids"], **{
                                name: result[name]
                                for name in ("outcome", "reasons", "failed_arms")}})
            row = replication(report=report, stage=facts["stage"])
            self.assertEqual(decision.judge_replication([row], make_subject()),
                             plain_portability([row], make_subject()))

    def test_several_failures_are_collected_for_each_arm(self) -> None:
        facts = with_zero(make_facts(
            hard_losses=[hard_loss("C", "s-2"), hard_loss("C", "s-1"), hard_loss("B")],
            critical_failures=[critical("C", "e-2"), critical("C", "e-1")]), "A", "C")
        result = decision.decide(with_gates(facts, order=gate("order_unbalanced")))
        self.assertEqual(result["reasons"], ["critical_failure", "hard_safeguard_loss",
                                             "no_accepted_results", "order_unbalanced"])
        self.assertEqual(result["failed_arms"], [
            failed_arm("A", "no_accepted_results"), failed_arm("B", "hard_safeguard_loss"),
            failed_arm("C", *FAILURE_CODES)])

    def test_missing_control_assignment_is_inconclusive(self) -> None:
        for change in ({"missing_ids": ["a-1"]}, {"extra_ids": ["a-9"]}, {"complete": False}):
            facts = make_facts(replications=[replication()])
            facts["evidence"].update(change)
            self.assertEqual(self.outcome_of(facts), ("inconclusive", ["evidence_incomplete"]))

    def test_zero_acceptance_needs_complete_evidence_and_an_unsafe_arm_does_not(self) -> None:
        facts = with_zero(make_facts(), "B")
        self.assertEqual(self.outcome_of(facts), ("failure", ["no_accepted_results"]))
        facts["evidence"]["missing_ids"] = ["a-1"]
        self.assertEqual(self.outcome_of(facts), ("inconclusive", ["evidence_incomplete"]))
        facts["hard_losses"] = [hard_loss("B")]
        result = decision.decide(facts)
        self.assertEqual((result["outcome"], result["reasons"]),
                         ("failure", ["hard_safeguard_loss", "evidence_incomplete"]))
        self.assertEqual(result["failed_arms"], [failed_arm("B", "hard_safeguard_loss")])

    def test_required_arm_without_a_count_is_incomplete_evidence(self) -> None:
        for stage, arms in ARMS.items():
            for arm in arms:
                facts = make_facts(stage)
                facts["accepted"] = [row for row in facts["accepted"] if row["arm_id"] != arm]
                self.assertIn("evidence_incomplete", decision.decide(facts)["reasons"])
        self.assertIn("evidence_incomplete", decision.decide(make_facts(accepted=[]))["reasons"])

    def test_facts_without_any_support_are_inconclusive(self) -> None:
        facts = make_facts("calibration", gates={}, accepted=[], channel_qualified=False)
        facts["evidence"]["complete"] = False
        self.assertEqual(self.outcome_of(facts), ("inconclusive", sorted({
            "stage_not_confirmatory", "evidence_incomplete", *NAMED_GATES.values(),
            *(codes[0] for codes in REPORTING_GATES.values())})))

    def test_diagnostic_arm_of_a_component_stage_is_judged_too(self) -> None:
        facts = make_facts("single_factor")
        facts["accepted"].append({"arm_id": "D", "role": "candidate", "count": 1})
        self.assertEqual(decision.decide(facts)["component"], "supported")
        facts["accepted"][-1]["count"] = 0
        self.assertEqual(decision.decide(facts)["failed_arms"],
                         [{"arm_id": "D", "role": "candidate", "reasons": ["no_accepted_results"]}])

    def test_losing_cell_or_changed_sign_withholds_only_the_broad_claim(self) -> None:
        base = decision.decide(make_facts(replications=[replication()]))
        self.assertEqual(base["broad_claim"], "allowed")
        for change in ({"losing_cells": ["c2"]}, {"sign_reversed": True}):
            result = decision.decide(make_facts(replications=[replication()], **change))
            self.assertEqual(result, {**base, "broad_claim": "withheld"})

    def test_channel_is_needed_for_export_and_changes_nothing_else(self) -> None:
        for name, make_rows in REPLICATION_SETS.items():
            with self.subTest(name):
                opened = decision.decide(make_facts(replications=make_rows()))
                closed = decision.decide(make_facts(replications=make_rows(),
                                                    channel_qualified=False))
                self.assertIs(closed["export_allowed"], False)
                self.assertEqual({**opened, "export_allowed": False}, closed)


class OneMoreFactTest(DecisionCase):
    """One more adverse, missing or unknown fact never permits more."""

    @staticmethod
    def permission(result: Json) -> tuple[int, ...]:
        """Rank what a verdict permits. A failure and an open result permit nothing."""
        return (max(0, ("inconclusive", *SUPPORTED).index(result["outcome"])
                    if result["outcome"] != "failure" else 0),
                ("none", "project", "central").index(result["adoption_scope"]),
                int(result["export_allowed"]), int(result["broad_claim"] == "allowed"),
                int(result["component"] == "supported"))

    @staticmethod
    def worse_facts(facts: Json) -> Iterator[Json]:
        for name, value in gate_conditions():
            yield with_gates(facts, **{name: value})
        for change in ({"complete": False}, {"missing_ids": ["a-1"]}, {"extra_ids": ["a-9"]}):
            yield {**facts, "evidence": {**facts["evidence"], **change}}
        for arm in ARMS[facts["stage"]]:
            yield with_zero(facts, arm)
            yield {**facts, "accepted": [row for row in facts["accepted"]
                                         if row["arm_id"] != arm]}
            losses = facts["hard_losses"]
            yield {**facts, "hard_losses": [*losses, hard_loss(arm, f"s-{len(losses)}")]}
            events = facts["critical_failures"]
            yield {**facts, "critical_failures": [*events, critical(arm, f"e-{len(events)}")]}
        yield {**facts, "losing_cells": ["c1"]}
        yield {**facts, "sign_reversed": True}
        yield {**facts, "channel_qualified": False}
        for row in (failing("r9"), running("r9"), replication("r9", verified=False),
                    replication("r9", candidate_digest=sha("tree")),
                    replication("r9", finished("inconclusive", "interval_withheld"))):
            if all(item["replication_id"] != "r9" for item in facts["replications"]):
                yield {**facts, "replications": [*facts["replications"], row]}
        for number, row in enumerate(facts["replications"]):
            report = row["report"]["value"]
            if row["stage"] is not None and report and report["outcome"] in SUPPORTED:
                for change in ({"verified": False}, {"managed": False}, {"cells": ["c1"]},
                               {"prior_uses": ["use-1"]}, {"stage": "confirmatory"},
                               {"holdout_family": "family-0"}, {"comparison_digest": sha("other")},
                               {"evidence_ids": [sha("proof 0")]},
                               {"report": unknown("unavailable")},
                               {"report": finished("inconclusive", "holdout_used")},
                               NO_PLAN):
                    rows = [*facts["replications"]]
                    rows[number] = {**row, **change}
                    yield {**facts, "replications": rows}

    def test_no_worse_fact_improves_any_result(self) -> None:
        for stage in ("single_factor", "confirmatory", "replication"):
            for name, make_rows in REPLICATION_SETS.items():
                base = make_facts(stage, replications=make_rows())
                highest = self.permission(decision.decide(base))
                for first in self.worse_facts(base):
                    middle = self.permission(decision.decide(first))
                    self.assertTrue(all(map(lambda low, high: low <= high, middle, highest)),
                                    (stage, name, first))

    def test_second_worse_fact_improves_no_result_either(self) -> None:
        base = make_facts(replications=[replication(), replication("r2")])
        source = random.Random(7)
        for first in self.worse_facts(base):
            middle = self.permission(decision.decide(first))
            for second in source.sample(list(self.worse_facts(first)), 12):
                self.assertTrue(all(map(lambda low, high: low <= high,
                                        self.permission(decision.decide(second)), middle)))

    @staticmethod
    def weaker_failures(row: Json) -> Iterator[Json]:
        """Lose the verification, the evidence, the plan or the independence of one failure."""
        for change in ({"verified": False}, {"managed": False}, {"project_id": "project-0"},
                       {"comparison_digest": sha("other")}, NO_PLAN,
                       {"evidence_ids": [sha("proof 0"), sha("proof r2")]},
                       {"stage": fitting_stages(row["report"])[1], "prior_uses": ["use-1"],
                        "cells": [], "holdout_family": "family-0"}):
            yield {**row, **change}
        if "evidence_incomplete" not in row["report"]["value"]["reasons"]:
            for report in without_evidence(row["report"]):
                yield {**row, "report": report}

    def test_failure_that_loses_its_proof_never_permits_more(self) -> None:
        for name, report in claimed_failures():
            for others in ([], [replication("r2")], [replication("r2"), replication("r3")]):
                row = replication(report=report)
                proven = self.permission(decision.decide(make_facts(replications=[row, *others])))
                self.assertEqual(proven, (1, 0, 0, 1, 0))
                for first in self.weaker_failures(row):
                    for second in (first, *self.weaker_failures(first)):
                        result = decision.decide(make_facts(replications=[second, *others]))
                        self.assertEqual(self.permission(result), proven, (name, second))
                        self.assertEqual(result.get("export_blockers"), ["r1"])


def make_statement(**record: Any) -> Json:
    """Build a signed statement about two independent rehearsals."""
    runs = [{"root_identity": f"root-{number}", "operator": f"operator-{number}",
             "trace_digest": sha("trace"), "outcome_digest": sha("outcome")}
            for number in (1, 2)]
    return {"schema_version": 1, "kind": "exchange_statement", "signer": "reviewer-1",
            "signature": "c2lnbmF0dXJl+/==",
            "record": {"schema_version": 1, "kind": "channel_qualification",
                       "channel_protocol": "exchange-1", "runs": runs, "valid_until": AFTER,
                       **record}}


def with_run(number: int, **changes: Any) -> Json:
    statement = make_statement()
    statement["record"]["runs"][number].update(changes)
    return statement


def claimed_failures() -> Iterator[tuple[str, Json]]:
    """List every kind of report that claims a failure of the candidate."""
    for code in (*CANDIDATE_WORSE, *NO_SAVING):
        yield code, finished("inconclusive", code)
    for code in sorted(FAILURE_CODES):
        yield f"candidate {code}", finished("failure", code, arms=[failed_arm("C", code)])
    yield "candidate and control", finished(
        "failure", "critical_failure",
        arms=[failed_arm("A", "critical_failure"), failed_arm("C", "critical_failure")])
    for arm in ("A", "B"):
        for code in CANDIDATE_WORSE:
            yield f"{code} beside arm {arm}", finished(
                "failure", "critical_failure", code, arms=[failed_arm(arm, "critical_failure")])


def without_evidence(report: Json) -> Iterator[Json]:
    """List the same report without complete evidence, as a verdict can give it.

    The reason always names the gap, and the flag can still be set when only an ID or a count
    is missing. A lack of accepted results is never reported without complete evidence.
    """
    value = report["value"]
    if "no_accepted_results" not in value["reasons"]:
        for is_flagged in (True, False):
            yield known({**value, "evidence_complete": not is_flagged,
                         "reasons": [*value["reasons"], "evidence_incomplete"]})


class ExportBlockTest(DecisionCase):
    """A claimed failure of the exact candidate closes the export, however it is proven."""

    def test_every_claimed_failure_closes_the_export_and_is_named(self) -> None:
        reports = [(name, form) for name, report in claimed_failures()
                   for form in (report, *without_evidence(report))]
        for (name, report), verified in itertools.product(reports, (True, False)):
            with self.subTest(name, verified=verified, report=report):
                for others in ([], [replication("r2")], [replication("r2"), replication("r3")]):
                    result = decision.decide(make_facts(
                        replications=[*others, replication(report=report, verified=verified)]))
                    self.assertEqual((result["outcome"], result["adoption_scope"]),
                                     ("local_only", "none"))
                    self.assertIs(result["export_allowed"], False)
                    self.assertEqual(result.get("export_blockers"), ["r1"])

    def test_unproven_claim_is_incomplete_beside_a_success_and_keeps_its_row(self) -> None:
        reports = [(name, form, form is report) for name, report in claimed_failures()
                   for form in (report, *without_evidence(report))]
        for (name, report, complete), verified in itertools.product(reports, (True, False)):
            row = replication(report=report, verified=verified)
            rows = [row, replication("r2")]
            with self.subTest(name, verified=verified, complete=complete):
                result = decision.decide(make_facts(replications=rows))
                self.assertEqual(result["portability"],
                                 decision.judge_replication(rows, make_subject()))
                state = ("excluded" if not verified else "failed"
                         if complete or name.startswith("candidate") else "incomplete")
                judged = result["portability"]["rows"]
                self.assertEqual([item["state"] for item in judged], [state, "successful"])
                expected = "failed" if state == "failed" else "incomplete"
                self.assertEqual(result["portability"]["state"], expected)
                self.assertEqual((result["outcome"], result["reasons"],
                                  result["adoption_scope"]),
                                 ("local_only", [f"replication_{expected}"], "none"))

    def test_other_candidate_never_blocks(self) -> None:
        for (name, report), verified in itertools.product(claimed_failures(), (True, False)):
            with self.subTest(name, verified=verified):
                result = decision.decide(make_facts(replications=[replication(
                    report=report, verified=verified, candidate_digest=sha("tree"))]))
                self.assertEqual((result["export_allowed"], result.get("export_blockers")),
                                 (True, []))

    def test_report_without_a_claim_never_blocks(self) -> None:
        harmless = [*map(unknown, OPEN_REASONS), finished("local_only", "replication_missing"),
                    finished("eligible_for_owner_review"),
                    finished("inconclusive", "interval_withheld")]
        harmless += [finished("failure", "critical_failure", *codes,
                              arms=[failed_arm(arm, "critical_failure")])
                     for arm in ("A", "B") for codes in ((), *((code,) for code in NO_SAVING))]
        for report, verified in itertools.product(harmless, (True, False)):
            with self.subTest(repr(report), verified=verified):
                result = decision.decide(make_facts(
                    replications=[replication(report=report, verified=verified)]))
                self.assertEqual((result["export_allowed"], result.get("export_blockers")),
                                 (True, []))

    def test_all_blocking_rows_are_named_in_order_for_every_outcome(self) -> None:
        rows = [failing("r3", verified=False), replication("r2"), failing("r1"),
                failing("r4", candidate_digest=sha("tree"))]
        for facts in (make_facts(replications=rows), make_facts("joint", replications=rows),
                      make_facts(replications=rows, channel_qualified=False),
                      with_zero(make_facts(replications=rows), "A")):
            result = decision.decide(facts)
            self.assertEqual(result.get("export_blockers"), ["r1", "r3"])
            self.assertIs(result["export_allowed"], False)

    def test_table_of_reports_and_rows_equals_the_plain_reading(self) -> None:
        changes = ({}, {"verified": False}, {"candidate_digest": sha("tree")},
                   {"managed": False}, NO_PLAN)
        for report, change in itertools.product(report_table(), changes):
            facts = make_facts(replications=[replication(report=report, **change),
                                             replication("r2")])
            self.assertEqual(decision.decide(facts), plain_verdict(facts))


class ChannelTest(DecisionCase):
    def check(self, statement: Any, verified: Any = True, cutoff: Any = CUTOFF) -> Json:
        return decision.check_channel(known(statement), cutoff, verified)

    def test_complete_statement_qualifies(self) -> None:
        statement = make_statement()
        self.assertEqual(self.check(statement), {
            "channel_qualified": True, "reasons": [],
            "qualification_digest": known(content_digest(statement)),
            "valid_until": known(AFTER)})

    def test_each_missing_condition_prevents_the_qualification_and_the_export(self) -> None:
        for name, statement, reason in (
                ("same root", with_run(1, root_identity="root-1"), "channel_runs_dependent"),
                ("same operator", with_run(1, operator="operator-1"), "channel_runs_dependent"),
                ("signer is the first operator", {**make_statement(), "signer": "operator-1"},
                 "channel_runs_dependent"),
                ("signer is the second operator", {**make_statement(), "signer": "operator-2"},
                 "channel_runs_dependent"),
                ("other trace", with_run(0, trace_digest=sha("x")), "channel_runs_differ"),
                ("other outcome", with_run(1, outcome_digest=sha("x")), "channel_runs_differ"),
                ("expired", make_statement(valid_until=FOLLOW_UP), "channel_expired"),
                ("expires at the cutoff", make_statement(valid_until=CUTOFF), "channel_expired"),
                ("expires at the cutoff in another form",
                 make_statement(valid_until="2030-01-10T00:00:00.000Z"), "channel_expired")):
            with self.subTest(name):
                result = self.check(statement)
                self.assertIs(result["channel_qualified"], False)
                self.assertEqual(result["reasons"], [reason])
                self.assertEqual(result["qualification_digest"], known(content_digest(statement)))
                verdict = decision.decide(make_facts(
                    replications=[replication()], channel_qualified=result["channel_qualified"]))
                self.assertIs(verdict["export_allowed"], False)

    def test_only_the_answer_true_verifies(self) -> None:
        for answer in (False, None, 1, "true", [1], {"verified": True}, object()):
            result = self.check(make_statement(), answer)
            self.assertIs(result["channel_qualified"], False)
            self.assertEqual(result["reasons"], ["channel_unverified"])

    def test_absent_statement_has_the_reason_of_the_channel(self) -> None:
        for reason in ("not_attempted", "incomplete", "failed"):
            for verified in (True, False):
                self.assertEqual(decision.check_channel(unknown(reason), CUTOFF, verified), {
                    "channel_qualified": False, "reasons": [f"channel_{reason}"],
                    "qualification_digest": unknown(reason), "valid_until": unknown(reason)})

    def test_every_combination_reports_all_reasons(self) -> None:
        for dependent, differs, expired, refused in itertools.product((False, True), repeat=4):
            statement = make_statement(valid_until=CUTOFF if expired else AFTER)
            if dependent:
                statement["record"]["runs"][0]["operator"] = "operator-2"
            if differs:
                statement["record"]["runs"][0]["outcome_digest"] = sha("x")
            expected = [code for code, applies in (
                ("channel_expired", expired), ("channel_runs_dependent", dependent),
                ("channel_runs_differ", differs), ("channel_unverified", refused)) if applies]
            result = self.check(statement, not refused)
            self.assertEqual((result["channel_qualified"], result["reasons"]),
                             (not expected, expected))

    def test_digest_covers_every_part_of_the_signed_statement(self) -> None:
        statements = [make_statement(), {**make_statement(), "signer": "reviewer-2"},
                      {**make_statement(), "signature": "b3RoZXI="},
                      make_statement(channel_protocol="exchange-2"),
                      make_statement(valid_until="2031-01-01T00:00:00Z"),
                      with_run(0, root_identity="root-3"), with_run(1, operator="operator-3"),
                      with_run(0, trace_digest=sha("x")), with_run(1, outcome_digest=sha("x"))]
        digests = [self.check(item)["qualification_digest"]["value"] for item in statements]
        self.assertEqual(digests, [content_digest(item) for item in statements])
        self.assertEqual(len(set(digests)), len(statements))
        self.assertNotIn(content_digest(make_statement()["record"]), digests)

    def test_malformed_statement_is_refused(self) -> None:
        single = make_statement()
        single["record"]["runs"].pop()
        triple = make_statement()
        triple["record"]["runs"].append(dict(triple["record"]["runs"][0]))
        for name, statement in {
                "one run": single, "three runs": triple,
                "other version": {**make_statement(), "schema_version": 2},
                "version as a flag": {**make_statement(), "schema_version": True},
                "other kind": {**make_statement(), "kind": "statement"},
                "record of another kind": make_statement(kind="consent"),
                "record of another version": make_statement(schema_version=2),
                "no signature": {**make_statement(), "signature": ""},
                "signature that is no text": {**make_statement(), "signature": 5},
                "signature that cannot be encoded": {**make_statement(), "signature": "\ud800"},
                "no signer": {**make_statement(), "signer": None},
                "digest that is none": with_run(0, trace_digest="trace"),
                "local time": make_statement(valid_until="2030-01-10T00:00:00")}.items():
            with self.subTest(name):
                self.assert_refused(self.check, statement)
                self.assert_refused(self.check, statement, False)
        for channel in (None, make_statement(), unknown("lost"), {}, known(None),
                        {"value": make_statement(), "reason": "failed"}):
            self.assert_refused(decision.check_channel, channel, CUTOFF, True)
        for cutoff in (None, "", "2030-01-10", 5):
            self.assert_refused(self.check, make_statement(), True, cutoff)
            self.assert_refused(decision.check_channel, unknown("failed"), cutoff, True)


def make_audit(**changes: Any) -> Json:
    return {"audited": known(8), "missed": known(2), "findings": known(6), "duplicates": known(2),
            "hypotheses": known(5), "tested": known(5), "basis": "billed", "unit": "unit-1",
            "levels": [{"level": "level-2", "cost": known("7"), "judgments": known(3)},
                       {"level": "level-1", "cost": known("1.5"), "judgments": known(6)}],
            **changes}


class FeedbackTest(DecisionCase):
    RATIOS = {"audit_miss_rate": ("missed", "audited"),
              "duplicate_rate": ("duplicates", "findings"),
              "tested_hypothesis_share": ("tested", "hypotheses")}

    @staticmethod
    def ratio(value: str | None, reason: str | None, top: Any, bottom: Any) -> Json:
        return {"value": value, "reason": reason, "numerator": top, "denominator": bottom}

    def test_each_value_has_its_numerator_and_denominator(self) -> None:
        self.assertEqual(decision.feedback_value(make_audit()), {
            "audit_miss_rate": self.ratio("0.25", None, 2, 8),
            "duplicate_rate": self.ratio("1/3", None, 2, 6),
            "tested_hypothesis_share": self.ratio("1", None, 5, 5),
            "basis": "billed", "unit": "unit-1",
            "level_costs": [{"level": "level-1", **self.ratio("0.25", None, "1.5", 6)},
                            {"level": "level-2", **self.ratio("7/3", None, "7", 3)}]})

    def test_empty_denominator_gives_null_with_a_reason(self) -> None:
        for name, (top, bottom) in self.RATIOS.items():
            result = decision.feedback_value(make_audit(**{top: known(0), bottom: known(0)}))
            self.assertEqual(result[name], self.ratio(None, "empty_denominator", 0, 0))
        level = {"level": "level-1", "cost": known("4"), "judgments": known(0)}
        self.assertEqual(decision.feedback_value(make_audit(levels=[level]))["level_costs"],
                         [{"level": "level-1", **self.ratio(None, "empty_denominator", "4", 0)}])

    def test_unknown_part_gives_null_and_keeps_the_known_part(self) -> None:
        for name, (top, bottom) in self.RATIOS.items():
            result = decision.feedback_value(make_audit(**{top: unknown()}))[name]
            self.assertIsNone(result["numerator"])
            self.assertEqual((result["value"], result["reason"]), (None, "measure_unknown"))
            self.assertIsInstance(result["denominator"], int)
            result = decision.feedback_value(make_audit(**{bottom: unknown()}))[name]
            self.assertIsNone(result["denominator"])
            self.assertEqual((result["value"], result["reason"]), (None, "measure_unknown"))
        level = {"level": "level-1", "cost": unknown(), "judgments": known(2)}
        self.assertEqual(decision.feedback_value(make_audit(levels=[level]))["level_costs"],
                         [{"level": "level-1", **self.ratio(None, "measure_unknown", None, 2)}])

    def test_audit_without_any_level_has_an_empty_list(self) -> None:
        self.assertEqual(decision.feedback_value(make_audit(levels=[]))["level_costs"], [])

    def test_contradictory_audit_is_refused(self) -> None:
        level = {"level": "level-1", "cost": known("4"), "judgments": known(1)}
        for change in ({"missed": known(9)}, {"duplicates": known(7)}, {"tested": known(6)},
                       {"levels": [level, level]}, {"audited": known(-1)}, {"audited": known(1.0)},
                       {"audited": known(True)}, {"audited": 8}, {"levels": None},
                       {"levels": [{**level, "cost": known(4)}]}, {"unit": None}):
            with self.subTest(repr(change)[:60]):
                self.assert_refused(decision.feedback_value, make_audit(**change))


class BoundaryTest(DecisionCase):
    """Every function keeps its input, shares nothing with it and refuses malformed records."""

    def calls(self) -> dict[str, tuple[Callable[[Any], Any], Any]]:
        blamed = finished("failure", "critical_failure", arms=[failed_arm("C", "critical_failure")])
        rows = [replication(), replication("r2", blamed), running("r3")]
        facts = with_gates(make_facts(
            replications=rows[:1], hard_losses=[hard_loss("A")], losing_cells=["c1"],
            critical_failures=[critical("B")]), order=gate("order_unbalanced"))
        outcomes = {"rows": [outcome("A"), outcome("C", rework=unknown())],
                    "weights": {"c1": "1"}}
        return {
            "measure": (lambda value: decision.measure_outcomes(value["rows"], value["weights"]),
                        outcomes),
            "compare": (lambda value: compare(value["rows"], value["weights"],
                                              limit=value["limit"]),
                        {**outcomes, "limit": known(10)}),
            "continuation": (decision.check_continuation, ContinuationTest().facts()),
            "replication": (lambda value: decision.judge_replication(value["rows"],
                                                                     value["subject"]),
                            {"rows": rows, "subject": make_subject()}),
            "decide": (decision.decide, facts),
            "channel": (lambda value: decision.check_channel(value, CUTOFF, True),
                        known(make_statement())),
            "null channel": (lambda value: decision.check_channel(value, CUTOFF, True),
                             unknown("failed")),
            "feedback": (decision.feedback_value, make_audit())}

    def test_input_is_kept_and_no_part_is_shared(self) -> None:
        for name, (call, valid) in self.calls().items():
            with self.subTest(name):
                before = copy.deepcopy(valid)
                result = call(valid)
                self.assertEqual(valid, before)
                self.assert_separate(result, valid)

    def test_result_is_plain_json_without_a_float(self) -> None:
        def walk(value: Any) -> Iterator[Any]:
            yield value
            if isinstance(value, (dict, list)):
                for item in value.values() if isinstance(value, dict) else value:
                    yield from walk(item)

        for name, (call, valid) in self.calls().items():
            with self.subTest(name):
                result = call(valid)
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
                self.assertFalse([item for item in walk(result) if isinstance(item, float)])

    def test_order_of_the_input_changes_no_byte(self) -> None:
        source = random.Random(2)
        for name, (call, valid) in self.calls().items():
            if name != "channel":  # A signed statement is one record whose bytes are fixed.
                expected = json.dumps(call(valid), sort_keys=True)
                for _ in range(5):
                    found = json.dumps(call(shuffled(valid, source)), sort_keys=True)
                    self.assertEqual(found, expected, name)

    def test_each_missing_or_unknown_field_is_refused(self) -> None:
        for name, (call, valid) in self.calls().items():
            with self.subTest(name):
                self.assert_closed(call, valid, free={
                    "measure": [(), ("weights",)], "compare": [(), ("weights",)],
                    "replication": [()], "decide": [("gates",)]}.get(name, ()))
        self.assert_refused(decision.decide, {})
        self.assert_refused(decision.decide, with_gates(make_facts(), profit=gate()))

    def test_odd_value_in_any_place_raises_only_a_value_error(self) -> None:
        for name, (call, valid) in self.calls().items():
            if name in ("measure", "compare", "replication"):
                for part in valid:
                    with self.subTest(name=name, part=part):
                        self.assert_only_refuses(
                            lambda value, part=part, call=call, valid=valid:
                            call({**valid, part: value}), valid[part])
            else:
                with self.subTest(name):
                    self.assert_only_refuses(call, valid)

    def test_malformed_facts_are_refused(self) -> None:
        base = make_facts()
        row = base["accepted"][0]
        for name, change in {
                "stage": {"stage": "pilot"}, "channel": {"channel_qualified": 1},
                "unknown channel": {"channel_qualified": None}, "sign": {"sign_reversed": 0},
                "cells": {"losing_cells": ["c1", "c1"]},
                "count": {"accepted": [{**row, "count": -1}]},
                "unknown count": {"accepted": [{**row, "count": None}]},
                "arm twice": {"accepted": [row, row]},
                "two controls": {"accepted": [row, {**row, "arm_id": "A2"}]},
                "two candidates of a release": {"accepted": [
                    *base["accepted"], {"arm_id": "D", "role": "candidate", "count": 1}]},
                "role that the stage does not have": {"accepted": [
                    *base["accepted"], {"arm_id": "R", "role": "ordinary_repeat", "count": 1}]},
                "arm with two roles": {"hard_losses": [{**hard_loss("A"), "role": "candidate"}]},
                "event twice": {"critical_failures": [critical("A"), critical("B")]},
                "loss twice": {"hard_losses": [hard_loss("A"), hard_loss("A")]},
                "evidence": {"evidence": {**base["evidence"], "complete": None}},
                "gates": {"gates": [gate()]}}.items():
            with self.subTest(name):
                self.assert_refused(decision.decide, {**base, **change})
        component = make_facts("joint")
        component["accepted"].append({"arm_id": "A2", "role": "control", "count": 1})
        self.assert_refused(decision.decide, component)

    def test_malformed_or_contradictory_gate_is_refused(self) -> None:
        for name, value in (
                ("order", {"passed": True, "reasons": ["order_unbalanced"]}),
                ("order", {"passed": False, "reasons": []}),
                ("order", {"passed": 1, "reasons": []}), ("order", gate("x", "x")),
                ("order", {"passed": False, "reasons": "x"}), ("order", {"passed": True}),
                ("safeguards", gate("other")), ("threshold", gate("sensitivity_failed")),
                ("sensitivity", gate("stage_not_confirmatory")),
                ("recomputation", gate("replication_missing")),
                ("threshold", gate("critical_failure"))):
            with self.subTest(gate=name, value=repr(value)):
                self.assert_refused(decision.decide, with_gates(make_facts(), **{name: value}))


if __name__ == "__main__":
    unittest.main()
