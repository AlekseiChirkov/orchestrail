#!/usr/bin/env python3
"""Offline checks for the guarded operations of a retrospective review.

One synthetic project has a private event registry and a private journal. The economic
requests, delivery reports and coverage records come from the fixtures of their own suites.
No trial, model or command runs, and every time is given by the test. Only one test starts
a second process, which saves a record between two steps of the first one.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
import copy
from datetime import datetime, timedelta, timezone
import functools
import importlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import pickle
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
Json = dict[str, Any]


def load_module(name: str) -> Any:
    """Load a script by its file name, or return None while it does not exist."""
    path = SCRIPTS / f"{name}.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(SCRIPTS))
import economics_protocol  # noqa: E402
import golden_report  # noqa: E402
import retro_assessment as assessment  # noqa: E402
import retro_audit as audit  # noqa: E402
import retro_events  # noqa: E402
import retro_journal  # noqa: E402
import retro_summary  # noqa: E402
import retro_triage as triage  # noqa: E402
import retro_trials as trials  # noqa: E402
from usage_telemetry_contract import content_id  # noqa: E402

# These suites own the fixtures of requests, deliveries, coverage records and closures.
series: Any = load_module("check-economics-report")
closures: Any = load_module("check-retro-events")
review: Any = load_module("retro_review")

PROJECT = "project-1"
START = datetime(2030, 1, 11, tzinfo=timezone.utc)
EXPIRY = "2030-03-01T00:00:00Z"
DRAFT = b"The cheaper run left out nothing.\n"
MARK = "strange-value"
JUNK = (None, True, 0, -1, 1.5, "", MARK + "\ud800", [], [[MARK]], {MARK: {MARK: []}}, {7: MARK},
        (MARK,), {MARK})
# Parts that may be left out or be empty, and flags
OPTIONAL = ("observations", "notices", "rows", "expenses", "shared_expenses", "cause", "remedy",
            "across_projects", "without_critic", "duration_ms", "managed", "receipts", "reviewer",
            "used_inputs", "answer", "withdrawn", "confirmed_by", "draft_digest", "reason",
            "cohort_digest")
OPERATIONS = {
    "record_cohort", "scan", "intake", "route", "seal", "disclose", "propose", "rebut",
    "reserve_trial", "start_trial", "release_trial", "settle_trial", "reconcile_trial",
    "import_trials", "export_trials", "conclude", "summarize", "freeze_audit", "draw_audit",
    "record_audit", "audit_report", "reconcile", "status", "decision"}


# Builders

sha = series.sha
known = series.known
unknown = series.unknown


AUTHORITY = series.make_plan()["authority"]["digest"]  # The evidence of the own project


def later(minutes: int) -> str:
    return (START + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def worker(name: str) -> Json:
    return {"worker_id": name, "session_digest": sha(f"session of {name}")}


def money(amount: Any) -> Json:
    return {"amount": str(amount), "basis": "billed", "unit": "USD"}


def expense(name: str, amount: Any) -> Json:
    return {"expense_id": name, "source_digest": sha(f"source of {name}"), "costs": [
        {"basis": "billed", "unit": "USD", "value": str(amount), "reason": None}]}


def make_cohort(**changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_cohort", "cohort_id": "cohort-1", "revision": 1,
            "metric": "cost_per_result", "unit": "USD", "direction": "lower",
            "members": ["member-1", "member-2"], "reference": known("10"),
            "range": known(["9", "11"]), "noise": known("2"), "budget": money(100),
            "stop_rule": "Stop after two trials.", "frozen_at": "2030-01-01T00:00:00Z", **changes}


def observation(name: str = "finding-1", value: Any = "6", **changes: Any) -> Json:
    return {"finding_id": name, "nature": "saving", "metric": "cost_per_result",
            "value": known(value), "depends_on": [], "critical": "no", "broad": "no",
            "mechanism": "yes", "uncertainty": "no", "inputs": [sha("task input")],
            "evidence_digests": [sha("evidence")], **changes}


def make_seal(packet_digest: str, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "critic_seal", "packet_digest": packet_digest,
            "critic": worker("critic"), "exposure": [],
            "judgment": {"cost": "confirmed", "quality": "confirmed", "text": "Cheap, but why?"},
            "objection": "A warm cache explains the lower cost as well.", **changes}


def make_hypothesis(seal: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_hypothesis", "hypothesis_id": "hypothesis-1",
            "revision": 1, "seal_digest": content_id(seal),
            "mechanism": "The shorter instruction needs fewer tokens.", "factor": "effort",
            "forecast": "The cost falls by a third in both states.",
            "rejection_condition": "The cost with a cold cache does not fall.",
            "safeguards": ["review"], "rival": "A warm cache made the run cheap.",
            "tests": [{"test_id": "warm-cold", "cost": money(2), "predictions": {
                "author": {"warm": "lower", "cold": "lower"},
                "rival": {"warm": "lower", "cold": "unchanged"}}}],
            "cap": money(5), "remaining_trials": 10, "stop_rule": "Stop after the first pair.",
            "checks": {"cache": "possible", "model": "excluded", "workload": "excluded",
                       "omitted_duties": "excluded"},
            "evidence_digests": [sha("evidence")], **changes}


# A problem needs its symptom and its earliest cause instead of the checks of a win.
PROBLEM = {"checks": {"symptom": "reproduced", "earliest_cause": "suspected"}}


def make_budget(limit: Any = 100, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "trial_budget", "revision": 1, "limit": str(limit),
            "basis": "billed", "unit": "USD", "max_trials": 10, "accepted_debts": [], **changes}


def trial_name(plan: Json) -> str:
    """Name a trial by the written rule. The IDs of the working copies are no part of it."""
    variants = {role: {"settings": item["settings"], "input_digest": item["input_digest"]}
                for role, item in plan["variants"].items()}
    return content_id([plan["hypothesis_digest"], plan["cohort_digest"], content_id(variants),
                       content_id(plan["criterion"])])


def make_grant(plan: Json, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "trial_grant", "grant_id": "grant-1",
            "trial_id": trial_name(plan), "plan_digest": content_id(plan),
            "operator": "operator-1", "cap": plan["cap"], "safe_case": None,
            "expires_at": EXPIRY, **changes}


def accept(record: Json) -> bool:
    return True


@functools.cache
def _request(name: str) -> bytes:
    plan = series.make_plan("single_factor", 2)
    if name != "1":
        plan["series_id"] = f"series-{name}"
        plan["holdout"]["family"] = f"family-{name}"
    if name not in ("1", "own"):
        plan["project_id"] = f"project-{name}"
        plan["authority"]["digest"] = sha(f"authority {name}")
    return series.canonical(series.make_request(plan))


def make_request(name: str = "1") -> Json:
    """Return a complete economic series with good savings. Another name is a second project.

    Only `own` is a second series of the first project, under the same authority.
    """
    return json.loads(_request(name))


@functools.cache
def _report_digest(text: bytes) -> str:
    return content_id(series.view(json.loads(text)))


def report_digest(request: Json) -> str:
    return _report_digest(series.canonical(request))


# Synthetic project

def proof(task: str = "task-1", **changes: Any) -> Json:
    """Build the finish of a task that nobody else manages, or of a managed one."""
    options = {"delivery": "not_managed", "parent": None, "mode": "standalone", **changes}
    mode = options.pop("mode")
    return {**closures.closure_proof(*closures.FIRST, task=task, project=PROJECT, **options),
            "mode": mode}


def event_name(task: str = "task-1", generation: int = 1) -> str:
    return content_id({"project_id": PROJECT, "task_id": task, "generation": generation})


def coverage_record(variant: str = "complete", task: str = "task-1", **changes: Any) -> Json:
    row = {"assignment_id": f"coverage-{task}", "project_id": PROJECT, "task_id": task}
    return series.coverage_record(row, variant, **changes)


def checked_with(task: str = "task-1", **changes: Any) -> Json:
    """Check a coverage input with changed records and name the result after a task."""
    covers = series.covers
    found = covers.coverage.check_after(
        covers.proven_input(**changes), covers.MemoryReader(covers.READING_FILES),
        covers.engine.evaluate_condition)
    return covers.sealed({**found, "project_id": PROJECT, "task_id": task})


def unproven(task: str = "task-1", verdict: str | None = None) -> Json:
    """Return a record whose tests have no proof, or a proof with another verdict."""
    covers = series.covers
    tested = [] if verdict is None else [covers.evidence(covers.TESTED, verdict=verdict)]
    return checked_with(task, evidence=[*tested, covers.evidence(covers.IMPLEMENTED),
                                        covers.evidence(covers.VERDICT)])


@functools.cache
def _delivery(task: str) -> bytes:
    envelope = {**series.books.complete_envelope(), "task_id": task}
    return series.canonical([envelope, series.books.report_of(envelope)])


def make_sources(task: str = "task-1", **changes: Any) -> Json:
    """Return everything that is known about a finished task."""
    envelope, report = json.loads(_delivery(task))
    return {"envelope": envelope, "report": report, "coverage": coverage_record(task=task),
            "interrupted": None, **changes}


def make_policy(base: Path, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_policy", "policy_id": "policy-1", "revision": 1,
            "enabled": True, "project_id": PROJECT, "journal": str(base / "journal"),
            "registry": str(base / "registry"),
            "roles": {"author": worker("author"), "coordinator": worker("coordinator"),
                      "experimenter": worker("experimenter")},
            "trial_budget": make_budget(), "escalation": {"owner": "owner-1", "route": "desk-1"},
            "retention": {"confirmed": True, "evidence_digest": sha("retention")},
            "follow_up_days": 14, **changes}


def make_trial_plan(hypothesis: Json, cohort_digest: str | None, request: Json,
                    task: str = "task input", **changes: Any) -> Json:
    """Two variants that differ only in the effort, on separate copies of one task."""
    return {"schema_version": 1, "kind": "trial_plan",
            "hypothesis_digest": assessment.hypothesis_digest(hypothesis),
            "cohort_digest": cohort_digest, "variants": {
                role: {"settings": {"effort": effort, "model": "model-1"},
                       "input_digest": sha(task), "copy_id": f"copy-{role}"}
                for role, effort in (("control", "high"), ("candidate", "low"))},
            "isolation_digest": sha("isolation"), "factor": "effort",
            "criterion": {"rejection_condition": hypothesis["rejection_condition"],
                          "frozen_digest": economics_protocol.frozen_digest(request["plan"])},
            "cap": money(5), "stop_rule": hypothesis["stop_rule"],
            "tasks": ["task-a", "task-b"], **changes}


def make_experiment(plan: Json, request: Json, costs: list[Json],
                    **changes: Any) -> Json:
    return known({
        "schema_version": 1, "kind": "experiment_result", "trial_id": trial_name(plan),
        "operator": "operator-1",
        "settings": {name: item["settings"] for name, item in plan["variants"].items()},
        "commands": ["run control", "run candidate"], "sample": list(plan["tasks"]),
        "outcomes": [{"task_id": task, "variant": role, "value": "accepted", "reason": None}
                     for task in plan["tasks"] for role in plan["variants"]],
        "expenses": costs, "shared_expenses": [], "request": request,
        "reported_digest": report_digest(request), **changes})


def foreign_row(name: str, state: str = "settled", spent: Any = 0, **changes: Any) -> Json:
    """Build a register row of another project by hand."""
    is_holding = state in ("reserved", "started", "unresolved")
    return {"trial_id": sha(name), "plan_digest": sha("plan"), "state": state, "cap": money(5),
            "held": money(5 if is_holding else 0), "spent": money(spent),
            "expense_ids": [f"cost-{name}"] if spent else [], "shared_expenses": [],
            "outcome_digest": None if state in ("reserved", "started") else sha("outcome"),
            "origin": "register-a", **changes}


def make_notice(name: str = "notice-1", **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "review_notice", "notice_id": name,
            "project_id": PROJECT, "root_assignment": "root-1", "finding_id": "finding-1",
            "evidence_revision": 1, "evidence_digest": sha("evidence 1"), "critical": "no",
            "duty": None, "references": [f"reference-{name}"], **changes}


def make_audit_plan(**changes: Any) -> Json:
    return {"schema_version": 1, "kind": "audit_plan", "audit_id": "audit-1",
            "depths": [1, 2], "start": later(10), "end": later(1000), "seed": 7,
            "sample_size": 2, "budget": money(10), "frozen_at": later(0), **changes}


def nested_values(value: Any) -> Iterator[Any]:
    """Yield every dictionary and list inside a value, and the value itself."""
    if isinstance(value, (dict, list)):
        yield value
        for item in value.values() if isinstance(value, dict) else value:
            yield from nested_values(item)


def paths_of(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """Name every place below the first level, the upper ones first."""
    pending = [(path, value)]
    while pending:
        place, item = pending.pop(0)
        if len(place) > 1:
            yield place
        rows = item.items() if isinstance(item, dict) else enumerate(item) \
            if isinstance(item, list) else ()
        pending += [((*place, key), child) for key, child in rows]


def with_value(value: Any, path: tuple[Any, ...], new: Any) -> Any:
    changed = copy.deepcopy(value)
    item = changed
    for key in path[:-1]:
        item = item[key]
    item[path[-1]] = new
    return changed


# Test base

STAGES = ("empty", "cohort", "taken", "sealed", "disclosed", "proposed", "reserved", "started",
          "settled")
_folder: Any = None
_stages: dict[str, tuple[int, Json, dict[Path, bytes | None]]] = {}


def read_tree(folder: Path) -> dict[Path, bytes | None]:
    """Return the content of every file, and None for every directory."""
    return {path.relative_to(folder): None if path.is_dir() else path.read_bytes()
            for path in sorted([folder, *folder.rglob("*")])}


def write_tree(folder: Path, content: dict[Path, bytes | None]) -> None:
    """Replace a directory by a saved content."""
    shutil.rmtree(folder, ignore_errors=True)
    for name, data in content.items():
        if data is None:
            (folder / name).mkdir(mode=0o700)
        else:
            with open(folder / name, "wb", opener=functools.partial(os.open, mode=0o600)) as file:
                file.write(data)


def parse_once(parse: Callable[[bytes], Json]) -> Callable[[bytes], Json]:
    """Check the canonical form of equal record bytes only once in a run, to save its time."""
    accepted: set[bytes] = set()

    def parsed(data: bytes) -> Json:
        if data in accepted:
            return json.loads(data)
        record = parse(data)
        accepted.add(data)
        return record

    return parsed


def view_once(view: Callable[..., Json]) -> Callable[..., Json]:
    """Build the economic report of a request only once for equal answers of the verifier."""
    built: dict[str, tuple[list[tuple[Json, Any]], bytes]] = {}

    def viewed(request: Json, verify: Callable[[Json], Any]) -> Json:
        try:
            text = repr(request)  # Unlike JSON it keeps every type apart.
        except RecursionError:
            return view(request, verify)
        asked, report = built.get(text, ([], b""))
        if report and all(verify(copy.deepcopy(record)) is answer for record, answer in asked):
            return pickle.loads(report)
        answers = []

        def ask(record: Json) -> Any:
            answers.append((copy.deepcopy(record), verify(record)))
            return answers[-1][1]

        found = view(request, ask)
        built[text] = answers, pickle.dumps(found)
        return found

    return viewed


_parsing = mock.patch.object(retro_journal, "_parsed", parse_once(retro_journal._parsed))
_viewing = mock.patch.object(golden_report, "absolute_savings_view",
                             view_once(golden_report.absolute_savings_view))


def setUpModule() -> None:
    global _folder
    _folder = TemporaryDirectory()
    _parsing.start()
    _viewing.start()


def tearDownModule() -> None:
    _viewing.stop()
    _parsing.stop()
    _folder.cleanup()
    _stages.clear()


class ReviewCase(unittest.TestCase):
    """One project at one fixed path. Every stage is built once and copied for each test."""

    maxDiff = 4000

    def setUp(self) -> None:
        self.assertIsNotNone(review, "the review module does not exist")
        self.base = Path(_folder.name).resolve() / "live"
        self.policy = make_policy(self.base)
        self.verify: Callable[[Json], Any] = accept
        self.desk = review.Review(lambda: self.policy, verify=lambda record: self.verify(record))
        self.minute = 0
        self.kept: Json = {}
        self.seen_files: Any = None
        self.seen: list[Json] = []
        self.at_stage("empty")

    # Stages

    def at_stage(self, name: str) -> Json:
        """Bring the project to a stage and return what the earlier steps have used."""
        if name not in _stages:
            if name != "empty":
                self.at_stage(STAGES[STAGES.index(name) - 1])
            getattr(self, f"reach_{name}")()
            _stages[name] = (self.minute, copy.deepcopy(self.kept), read_tree(self.base))
        self.minute, kept, content = _stages[name]
        self.kept = copy.deepcopy(kept)
        write_tree(self.base, content)
        return self.kept

    def reach_empty(self) -> None:
        for name in (".", "registry", "journal"):
            (self.base / name).mkdir(mode=0o700)
        self.register(proof())
        self.register(proof("task-2", mode="managed", delivery="provisional", parent="open"))

    def reach_cohort(self) -> None:
        self.kept["cohort"] = make_cohort()
        self.done("record_cohort", cohort=self.kept["cohort"])

    def reach_taken(self) -> None:
        self.kept["intake"] = self.intake_parts()
        self.kept["packet_digest"] = self.done("intake", **self.kept["intake"])["packet_digest"]

    def reach_sealed(self) -> None:
        self.kept["seal"] = make_seal(self.kept["packet_digest"])
        self.done("seal", **self.key(), seal=self.kept["seal"])

    def reach_disclosed(self) -> None:
        self.done("disclose", **self.key(), draft=DRAFT)

    def reach_proposed(self) -> None:
        self.kept["hypothesis"] = make_hypothesis(self.kept["seal"])
        self.done("propose", **self.key("finding-1"), hypothesis=self.kept["hypothesis"])

    def reach_reserved(self) -> None:
        self.kept["trial"] = self.trial_parts()
        self.done("reserve_trial", **self.kept["trial"])

    def reach_started(self) -> None:
        self.done("start_trial", **self.start_parts(self.kept["trial"]))

    def reach_settled(self) -> None:
        self.kept["settlement"] = self.settlement_parts(self.kept["trial"])
        self.done("settle_trial", **self.kept["settlement"])

    # Parts of the operations

    def key(self, finding_id: str | None = None, task: str = "task-1", revision: int = 1) -> Json:
        parts = {"event_id": event_name(task), "input_revision": revision}
        return parts if finding_id is None else {**parts, "finding_id": finding_id}

    def intake_parts(self, *observations: Json, task: str = "task-1", **changes: Any) -> Json:
        return {**self.key(task=task), "observations": list(observations) or [observation()],
                "sources": make_sources(task), "cohort_digest": content_id(make_cohort()),
                "draft_digest": sha(DRAFT.decode()), **changes}

    def trial_parts(self, name: str = "1", hypothesis: Json | None = None,
                    task: str = "task input", **changes: Any) -> Json:
        plan = make_trial_plan(hypothesis or self.kept["hypothesis"], content_id(make_cohort()),
                               make_request(name), task)
        return {**self.key("finding-1"), "plan": plan, "grant": make_grant(plan), **changes}

    def start_parts(self, trial: Json) -> Json:
        return {"trial_id": trial_name(trial["plan"]), "grant": trial["grant"]}

    def settlement_parts(self, trial: Json, name: str = "1", amount: Any = 3,
                         request: Json | None = None, **changes: Any) -> Json:
        costs = [expense(f"trial-cost-{name}", amount)]
        given = make_request(name) if request is None else request
        return {"trial_id": trial_name(trial["plan"]), "outcome": "settled",
                "experiment": make_experiment(trial["plan"], given, costs, **changes),
                "expenses": costs, "shared_expenses": [], "evidence_digest": sha("settlement")}

    def run_trial(self, trial: Json, settlement: Json) -> None:
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))
        self.done("settle_trial", **settlement)

    # Calls

    def register(self, value: Json) -> str:
        registry = retro_events.Registry(self.base / "registry", project_id=PROJECT)
        answer = registry.register(value, "2030-01-10T00:00:00Z")
        self.assertIn(answer["status"], ("created", "extended", "superseded"), answer)
        return answer["event_id"]

    def edit_registry(self, **rows: Any) -> None:
        path = self.base / "registry/registry.json"
        path.write_bytes(series.canonical({**json.loads(path.read_bytes()), **rows}))

    def signal(self, name: str = "result-1") -> str:
        """Store a notice of the observer about a result and return its event ID."""
        key = {"project_id": PROJECT, "result_id": name, "attempt": "attempt-1",
               "revision": ["timeout", 1], "kind": "expired"}
        known_rows = self.registry()["triage"]
        self.edit_registry(triage=[*known_rows, {
            "key": key, "state": "interrupted-unconfirmed", "signal_digest": None,
            "observed_at": "2030-01-10T00:00:00Z"}])
        return content_id(key)

    def link(self, *tasks: str, result: str = "result-1") -> None:
        """Say that the finishes of these tasks delivered a result."""
        self.edit_registry(links=[
            {"project_id": PROJECT, "result_id": result, "task_id": event["task_id"],
             "finish_revision": event["versions"][-1]["finish_revision"]}
            for event in self.registry()["events"] if event["task_id"] in tasks])

    def next_input(self, *observations: Json, **changes: Any) -> Json:
        """Take the second input and let another critic judge it."""
        found = self.done("intake", **{**self.kept["intake"], "input_revision": 2, **changes,
                                       **({"observations": list(observations)}
                                          if observations else {})})
        seal = make_seal(found["packet_digest"], critic=worker("critic-2"))
        self.done("seal", **self.key(revision=2), seal=seal)
        self.done("disclose", **self.key(revision=2), draft=DRAFT)
        return seal

    def registry(self) -> Json:
        answer = retro_events.Registry(self.base / "registry", project_id=PROJECT).snapshot()
        self.assertEqual(answer["status"], "unchanged")
        return answer["registry"]

    def records(self, kind: str | None = None) -> list[Json]:
        files = tuple((path.name, path.read_bytes())
                      for path in sorted((self.base / "journal").rglob("*")) if path.is_file())
        if files != self.seen_files:  # Equal bytes need no second verification of the chain.
            answer = retro_journal.Journal(str(self.base / "journal")).records()
            self.assertEqual(answer["status"], "unchanged", answer)
            self.seen_files = files
            self.seen = [row["record"] for row in answer["records"]]
        return [row for row in self.seen if kind in (None, row["record_kind"])]

    def head(self) -> str | None:
        return retro_journal.Journal(str(self.base / "journal")).head()["head"]

    def do(self, operation: str, **parts: Any) -> Json:
        self.minute += 1
        answer = getattr(self.desk, operation)(**{"now": later(self.minute), **parts})
        self.assertEqual(set(answer), {"status", "reasons", "result", "escalations", "head"})
        self.assertEqual(answer["reasons"], sorted(set(answer["reasons"])))
        self.assertEqual(answer["status"] in ("done", "unchanged"), not answer["reasons"], answer)
        self.assertEqual(set(answer["head"]), {"value", "reason"})
        return answer

    def done(self, operation: str, **parts: Any) -> Any:
        answer = self.do(operation, **parts)
        self.assertEqual((answer["status"], answer["reasons"]), ("done", []))
        return answer["result"]

    def silent(self, operation: str, status: str, *reasons: str, **parts: Any) -> Json:
        """Require an answer that has written nothing."""
        before = self.records()
        answer = self.do(operation, **parts)
        self.assertEqual((answer["status"], answer["reasons"]), (status, sorted(reasons)))
        self.assertEqual(self.records(), before)
        return answer

    def refused(self, operation: str, *reasons: str, **parts: Any) -> Json:
        return self.silent(operation, "refused", *reasons, **parts)

    def unchanged(self, operation: str, **parts: Any) -> Any:
        return self.silent(operation, "unchanged", **parts)["result"]

    def rows(self) -> dict[str, Json]:
        return {row["trial_id"]: row for row in self.done("status")["trials"]}

    def warnings(self, answer: Json) -> list[tuple[str, str | None]]:
        return [(row["reason"], row["finding_id"]) for row in answer["escalations"]]

    def conclude(self, finding_id: str = "finding-1", **parts: Any) -> Json:
        return self.done("conclude", **{**self.key(finding_id), **parts})


class PolicyTests(ReviewCase):
    def test_no_policy_computes_nothing(self) -> None:
        self.policy = None
        for operation, parts in (("scan", {}), ("status", {}), ("record_cohort",
                                                                {"cohort": make_cohort()})):
            with self.subTest(operation):
                answer = self.refused(operation, "policy_missing", **parts)
                self.assertEqual((answer["result"], answer["head"]),
                                 (None, unknown("not_read")))

    def test_disabled_or_unconfirmed_policy_stops_work_but_keeps_records_readable(self) -> None:
        self.at_stage("taken")
        for reason, change in {
                "policy_disabled": {"enabled": False},
                "retention_unconfirmed": {"retention": {"confirmed": False,
                                                        "evidence_digest": None}}}.items():
            with self.subTest(reason):
                self.policy = make_policy(self.base, **change)
                self.refused("scan", reason)
                self.refused("intake", reason, **self.kept["intake"])
                self.assertEqual(self.done("status")["records"], 2)
                self.assertEqual(self.done("export_trials")["rows"], [])

    def test_unreadable_policy_is_inconclusive(self) -> None:
        def failing() -> Json:
            raise OSError("no such device")

        self.desk = review.Review(failing)
        self.silent("scan", "inconclusive", "policy_unavailable")

    def test_every_malformed_policy_is_refused(self) -> None:
        changes: list[Json] = [{"revision": True}, {"follow_up_days": 0}, {"journal": "journal"},
                               {"registry": "/a/../b"}, {"enabled": 1}, {"extra": 1},
                               {"escalation": {"owner": None, "route": None}},
                               {"trial_budget": make_budget(limit="-1")},
                               {"roles": {"author": None, "coordinator": worker("c"),
                                          "experimenter": None}},
                               {"retention": {"confirmed": True, "evidence_digest": None}}]
        for change in changes + [{name: value} for name in make_policy(self.base)
                                 for value in JUNK
                                 if not (name == "trial_budget" and value is None)
                                 and not (name == "enabled" and value is True)]:
            with self.subTest(repr(change)[:80]):
                self.policy = {**make_policy(self.base), **change}
                self.silent_policy("policy_invalid")
        for value in JUNK[1:]:
            self.policy = value
            self.silent_policy("policy_invalid")

    def silent_policy(self, reason: str) -> None:
        answer = self.do("status")
        self.assertEqual((answer["status"], answer["reasons"]), ("inconclusive", [reason]))

    def test_policy_changed_before_a_record_leaves_no_record(self) -> None:
        answers = iter([make_policy(self.base), make_policy(self.base, enabled=False)])
        self.desk = review.Review(lambda: next(answers))
        self.refused("record_cohort", "policy_disabled", cohort=make_cohort())

        answers = iter([make_policy(self.base), make_policy(self.base, revision=2)])
        self.silent("record_cohort", "inconclusive", "policy_changed", cohort=make_cohort())

    def test_policy_withdrawn_between_two_records_stops_the_second_one(self) -> None:
        for reason, change in {
                "policy_disabled": {"enabled": False},
                "retention_unconfirmed": {"retention": {"confirmed": False,
                                                        "evidence_digest": None}}}.items():
            with self.subTest(reason):
                self.at_stage("proposed")
                answers = iter([self.policy, self.policy, {**self.policy, **change}])
                self.desk = review.Review(lambda: next(answers))

                answer = self.do("reserve_trial", **self.trial_parts())

                self.assertEqual((answer["status"], answer["reasons"]), ("refused", [reason]))
                self.assertEqual(self.records()[-1]["record_kind"], "trial_budget")
                self.assertEqual(self.records("trial_reservation"), [])

    def test_warnings_survive_a_policy_that_is_switched_off_during_the_call(self) -> None:
        self.at_stage("cohort")
        answers = iter([self.policy, {**self.policy, "enabled": False}])
        self.desk = review.Review(lambda: next(answers))
        answer = self.do("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        self.assertEqual(answer["reasons"], ["policy_disabled"])
        self.assertEqual(self.warnings(answer),
                         [(answer["escalations"][0]["reason"],
                           "safeguard:tester:tests:write-tests")])

    def test_equal_call_under_another_policy_is_no_repeat(self) -> None:
        self.at_stage("cohort")
        self.policy = make_policy(self.base, revision=2)
        self.silent("record_cohort", "inconclusive", "policy_changed", cohort=make_cohort())


class ReaderTests(ReviewCase):
    def closures(self) -> list[Json]:
        return review.read_closures(self.policy["registry"], PROJECT)["value"]["closures"]

    def test_closures_name_their_state_and_never_a_token(self) -> None:
        registry = retro_events.Registry(self.base / "registry", project_id=PROJECT,
                                         token_source=lambda: "secret-token")
        registry.claim(event_name(), 1, "2030-01-10T00:00:00Z", 600)

        found = review.read_closures(self.policy["registry"], PROJECT)

        self.assertNotIn("secret-token", json.dumps(found))
        self.assertEqual({row["task_id"]: (row["state"], row["closure"], row["delivery"],
                                           row["parent"]) for row in self.closures()},
                         {"task-1": ("leased", "verified", "not_managed", "none"),
                          "task-2": ("pending", "verified", "provisional", "open")})

    def test_managed_finish_without_a_known_parent_has_an_unknown_one(self) -> None:
        self.register(proof("task-3", mode="managed", delivery="complete"))
        found = next(row for row in self.closures() if row["task_id"] == "task-3")
        self.assertEqual((found["parent"], found["delivery"]), ("unknown", "complete"))

    def test_task_name_that_is_no_identifier_is_unknown(self) -> None:
        event_id = self.register(proof("a free text"))
        found = next(row for row in self.closures() if row["event_id"] == event_id)
        self.assertIsNone(found["task_id"])

    def test_corrections_have_a_stable_name_for_any_text(self) -> None:
        texts = ("reopen it, please", "reopen-it")
        items = tuple({**closures.correction("reopened"), "correction_id": text}
                      for text in texts)
        self.register(proof("task-3", corrections=items))
        digest = next(row["proof_digest"] for row in self.closures()
                      if row["task_id"] == "task-3")

        found = review.read_corrections(self.policy["registry"], PROJECT, digest)["value"]

        self.assertEqual({row["correction_id"] for row in found},
                         {f"correction-{content_id(text)}" for text in texts})
        self.assertEqual({row["decision"] for row in found}, {"reopened"})
        self.assertEqual(review.read_corrections(self.policy["registry"], PROJECT, sha("other")),
                         unknown("registry_unavailable"))

    def test_absent_store_is_unknown_and_not_empty(self) -> None:
        for read in (review.read_closures, review.read_triage):
            self.assertEqual(read(str(self.base / "nothing"), PROJECT),
                             unknown("registry_unavailable"))

    def test_foreign_version_is_unknown(self) -> None:
        self.edit_registry(schema_version=2)
        found = review.read_closures(self.policy["registry"], PROJECT)
        self.assertIsNone(found["value"])
        self.assertIn(found["reason"], ("unsupported_version", "registry_damaged"))
        envelope, report, record = (make_sources()[name] for name in ("envelope", "report",
                                                                      "coverage"))
        self.assertEqual(review.read_report(envelope, {**report, "schema_version": 9}),
                         unknown("report_unavailable"))
        self.assertEqual(review.read_coverage({**record, "schema_version": 9}),
                         unknown("coverage_unavailable"))

    def test_missing_foreign_module_is_unknown(self) -> None:
        sources = make_sources()
        for module, read in {
                "retro_events": lambda: review.read_triage(self.policy["registry"], PROJECT),
                "obligation_coverage": lambda: review.read_coverage(sources["coverage"]),
                "economics_ledger": lambda: review.read_report(sources["envelope"],
                                                               sources["report"]),
                "usage_telemetry_outcomes": lambda: review.read_interrupted({})}.items():
            with self.subTest(module), mock.patch.dict(sys.modules, {module: None}):
                self.assertEqual(read(), unknown("module_unavailable"))

    def test_coverage_states_become_safeguards(self) -> None:
        name = "tester:tests:write-tests"
        for state, record in {
                "met": coverage_record(), "lost": unproven(), "unknown": unproven(
                    verdict="inconclusive")}.items():
            with self.subTest(state):
                found = review.read_coverage(record)["value"]
                states = {row["safeguard_id"]: row["state"] for row in found["safeguards"]}
                self.assertEqual(len(states), 4)
                self.assertEqual(states.pop(name), state)
                self.assertEqual(set(states.values()), {"met"})
                self.assertEqual({(row["mandatory"], row["evidence_digest"])
                                  for row in found["safeguards"]},
                                 {(True, record["record_digest"])})
        self.assertEqual({row["state"] for row in review.read_coverage(
            unproven(verdict="fail"))["value"]["safeguards"]}, {"met", "lost"})

    def test_check_before_the_work_proves_nothing(self) -> None:
        found = review.read_coverage(coverage_record("before"))["value"]
        self.assertEqual({row["state"] for row in found["safeguards"]}, {"unknown"})
        self.assertIn("coverage_not_finished", found["gaps"])

    def test_missing_receipt_loses_every_guarantee(self) -> None:
        found = review.read_coverage(checked_with(receipts=[]))["value"]
        self.assertEqual({row["state"] for row in found["safeguards"]}, {"lost"})

    def test_report_gives_the_expenses_of_the_delivery(self) -> None:
        sources = make_sources()
        found = review.read_report(sources["envelope"], sources["report"])["value"]
        self.assertEqual((found["project_id"], found["task_id"], found["gaps"],
                          found["report_digest"]),
                         (PROJECT, "task-1", [], content_id(sources["report"])))
        self.assertEqual([cost["value"] for row in found["expenses"] for cost in row["costs"]],
                         ["2"])

    def test_incomplete_report_names_its_gaps(self) -> None:
        envelope = series.books.make_envelope()
        found = review.read_report(envelope, series.books.report_of(envelope))["value"]
        self.assertIn("expenses_incomplete", found["gaps"])

    def test_report_of_another_envelope_is_unknown(self) -> None:
        envelope = make_sources()["envelope"]
        other = make_sources("task-2")["report"]
        self.assertEqual(review.read_report(envelope, other), unknown("report_unavailable"))


class RecomputationTests(ReviewCase):
    def verdict(self, request: Json, verify: Any = accept) -> str:
        found = review.recompute(request, verify)
        self.assertEqual(set(found), {"report_digest", "frozen_digest", "verdict", "reasons",
                                      "subject", "stated_losses", "broad"})
        return found["verdict"]

    def test_good_series_is_confirmed_and_named_by_its_own_report(self) -> None:
        request = make_request()
        found = review.recompute(request, accept)
        self.assertEqual((found["verdict"], found["broad"], found["stated_losses"]),
                         ("confirmed", True, []))
        self.assertEqual(found["report_digest"], report_digest(request))
        self.assertEqual(found["frozen_digest"],
                         economics_protocol.frozen_digest(request["plan"]))

    def test_only_true_of_a_verifier_counts(self) -> None:
        for verify in (None, lambda record: 1, lambda record: "yes", lambda record: False):
            self.assertEqual(self.verdict(make_request(), verify), "undecided")

    def test_dearer_candidate_is_rejected(self) -> None:
        plan = series.make_plan("single_factor", 2)
        request = series.make_request(plan, lambda row: 20 if row["arm_id"] == "arm-c" else 9)
        self.assertEqual(self.verdict(request), "rejected")

    def test_hard_loss_of_the_candidate_is_rejected_and_stated_without_a_verifier(self) -> None:
        request = series.with_harm(make_request(), {"arm-c": (1, 2)}, "safeguard-1")
        self.assertEqual(self.verdict(request), "rejected")
        found = review.recompute(request)
        self.assertEqual(found["verdict"], "undecided")
        self.assertTrue(found["stated_losses"])
        self.assertEqual({row["role"] for row in found["stated_losses"]}, {"candidate"})

    def test_critical_failure_of_the_candidate_is_rejected_although_it_is_cheaper(self) -> None:
        request = make_request()
        row = next(row for row in series.planned_rows(request) if row["arm_id"] == "arm-c")
        request["outcomes"]["critical_failures"] = [
            {"event_id": "failure-1", "assignment_id": row["assignment_id"]}]
        self.assertEqual(self.verdict(request), "rejected")

    def test_harm_of_the_control_is_no_loss_of_the_candidate(self) -> None:
        request = series.with_harm(make_request(), {"arm-a": (1, 2)}, "safeguard-1")
        self.assertEqual(review.recompute(request, accept)["stated_losses"], [])

    def test_delivery_of_only_some_assignments_is_not_enough_to_change_the_verdict(self) -> None:
        self.assertEqual(self.verdict(series.delivered(make_request())), "confirmed")
        request = make_request()
        request["ledger_input"]["expenses"] = request["ledger_input"]["expenses"][1:]
        self.assertEqual(self.verdict(request), "undecided")

    def test_work_before_the_frozen_plan_is_undecided(self) -> None:
        plan = series.make_plan("single_factor", 2)
        plan["frozen_at"] = "2030-01-04T00:00:00Z"
        self.assertEqual(self.verdict(series.make_request(plan)), "undecided")

    def test_malformed_request_is_refused(self) -> None:
        for value in (*JUNK, {**make_request(), "extra": 1}):
            with self.subTest(repr(value)[:40]), self.assertRaises(ValueError):
                review.recompute(value, accept)


class IntakeTests(ReviewCase):
    def test_history_and_value_select_the_depth(self) -> None:
        for cohort_digest, value, depth in ((None, "11", 2), (content_id(make_cohort()), "11", 1),
                                            (content_id(make_cohort()), "12", 2),
                                            (content_id(make_cohort()), "13", 3)):
            with self.subTest(value=value, depth=depth):
                self.at_stage("cohort")
                found = self.done("intake", **self.intake_parts(
                    observation(value=value, nature="problem"), cohort_digest=cohort_digest))
                self.assertEqual([row["depth"] for row in found["triage"]["findings"]]
                                 or [found["triage"]["depth"]], [depth])

    def test_cohort_has_to_be_saved_before_the_first_input(self) -> None:
        self.done("intake", **self.intake_parts(cohort_digest=None))
        self.done("record_cohort", cohort=make_cohort())
        self.refused("intake", "cohort_not_frozen", **{**self.intake_parts(),
                                                       "input_revision": 2})
        self.refused("intake", "cohort_not_frozen", **self.intake_parts(
            task="task-2", cohort_digest=sha("unknown cohort")))

    def test_cohort_of_the_future_is_refused(self) -> None:
        self.refused("record_cohort", "cohort_not_frozen",
                     cohort=make_cohort(frozen_at="2031-01-01T00:00:00Z"))

    def test_saved_records_equal_the_direct_results_of_the_parts(self) -> None:
        self.at_stage("cohort")
        self.done("intake", **self.intake_parts())
        body, cohort = self.records("review_input")[0]["body"], make_cohort()
        self.assertEqual(body["triage"], triage.triage(body["input"], cohort))
        self.assertEqual(body["packet"], assessment.facts_packet(body["input"], cohort))
        self.assertEqual((body["input_digest"], body["packet_digest"]),
                         (content_id(body["input"]), content_id(body["packet"])))
        self.assertEqual(self.records("review_cohort")[0]["body"]["cohort"], cohort)

    def test_input_is_derived_from_the_registry_and_the_sources(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts())["input"]
        self.assertEqual(found["subject"], {
            "kind": "closure", "event_id": event_name(), "version": 1, "task_id": "task-1",
            "closure": "verified", "delivery": "not_managed", "parent": "none",
            "evidence_digest": content_id(proof())})
        self.assertEqual(found["evidence"], {"state": "complete", "gaps": []})
        self.assertEqual(found["report_digest"], content_id(make_sources()["report"]))
        self.assertEqual((len(found["safeguards"]), len(found["expenses"])), (4, 1))
        self.assertEqual(found["policy_digest"], content_id(self.policy))

    def test_missing_sources_are_gaps(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(sources=make_sources(
            envelope=None, report=None, coverage=None)))["input"]
        self.assertEqual(found["evidence"], {"state": "incomplete",
                                             "gaps": ["coverage_missing", "report_missing"]})

    def test_open_parent_run_stays_provisional(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(task="task-2"))
        self.assertEqual((found["triage"]["provisional"], found["triage"]["positive_allowed"]),
                         (True, False))

    def test_order_of_the_observations_does_not_matter(self) -> None:
        self.at_stage("cohort")
        rows = [observation("finding-1"), observation("finding-2", value="13")]
        self.done("intake", **self.intake_parts(*rows))
        self.unchanged("intake", **self.intake_parts(*rows[::-1]))

    def test_unknown_parent_or_disputed_closure_permits_no_positive_answer(self) -> None:
        self.at_stage("cohort")
        self.register(proof("task-3", mode="managed", delivery="complete"))
        retro_events.Registry(self.base / "registry", project_id=PROJECT).register(
            proof(finish="finish-2"), "2030-01-10T00:00:00Z")
        for task, provisional in (("task-3", True), ("task-1", None)):
            found = self.done("intake", **self.intake_parts(task=task))["triage"]
            self.assertFalse(found["positive_allowed"])
            if provisional is not None:
                self.assertEqual(found["provisional"], provisional)

    def test_unknown_event_and_source_of_another_task_are_refused(self) -> None:
        self.at_stage("cohort")
        self.refused("intake", "subject_unknown",
                     **{**self.intake_parts(), "event_id": sha("nothing")})
        for name in ("coverage", "report"):
            other = make_sources("task-2")
            sources = make_sources(**{"coverage": other["coverage"]} if name == "coverage" else {
                "envelope": other["envelope"], "report": other["report"]})
            self.refused("intake", "source_differs", **self.intake_parts(sources=sources))

    def test_unreadable_source_is_inconclusive_and_never_a_good_result(self) -> None:
        self.at_stage("cohort")
        self.silent("intake", "inconclusive", "coverage_unavailable", **self.intake_parts(
            sources=make_sources(coverage={"kind": "coverage"})))
        self.silent("intake", "inconclusive", "report_unavailable", **self.intake_parts(
            sources=make_sources(report=None)))
        shutil.rmtree(self.base / "registry")
        self.silent("intake", "inconclusive", "registry_unavailable", **self.intake_parts())
        self.silent("scan", "inconclusive", "registry_unavailable")

    def test_lost_guarantee_is_escalated_at_once(self) -> None:
        self.at_stage("cohort")
        answer = self.do("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        self.assertEqual(answer["status"], "done")
        [row] = answer["escalations"]
        self.assertEqual((row["event_id"], row["finding_id"], row["route"]),
                         (event_name(), "safeguard:tester:tests:write-tests", "desk-1"))
        finding = next(item for item in answer["result"]["triage"]["findings"]
                       if item["finding_id"] == row["finding_id"])
        self.assertEqual((finding["depth"], row["reason"]), (5, finding["reason"]))

    def test_escalation_does_not_need_a_journal_a_cohort_or_a_route(self) -> None:
        self.at_stage("cohort")
        self.policy["escalation"]["route"] = None
        shutil.rmtree(self.base / "journal")
        answer = self.do("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        self.assertEqual((answer["status"], answer["reasons"]),
                         ("inconclusive", ["journal_unavailable"]))
        self.assertEqual(answer["head"], unknown("journal_unavailable"))
        self.assertEqual([row["route"] for row in answer["escalations"]], ["local_warning"])

    def test_critical_statement_is_escalated_although_another_source_fails(self) -> None:
        self.at_stage("cohort")
        answer = self.silent("intake", "inconclusive", "coverage_unavailable", **self.intake_parts(
            observation(critical="yes"), sources=make_sources(coverage={})))
        self.assertEqual([row["finding_id"] for row in answer["escalations"]], ["finding-1"])

    def test_missing_baseline_and_lost_guarantee_have_the_critical_depth(self) -> None:
        found = self.done("intake", **self.intake_parts(
            cohort_digest=None, sources=make_sources(coverage=unproven())))["triage"]
        self.assertEqual(found["depth"], 5)
        self.assertIn(2, [row["depth"] for row in found["findings"]])

    def test_equal_input_is_a_repeat_and_other_content_closes_the_key(self) -> None:
        self.at_stage("taken")
        self.assertEqual(self.unchanged("intake", **self.kept["intake"])["packet_digest"],
                         self.kept["packet_digest"])
        other = {**self.kept["intake"], "observations": [observation(value="7")]}
        self.assertEqual(self.do("intake", **other)["status"], "conflict")
        [record] = self.records("conflict")
        self.assertNotIn("observations", json.dumps(record))
        self.silent("intake", "refused", "key_conflicted", **other)
        self.refused("seal", "key_conflicted", **self.key(),
                     seal=make_seal(self.kept["packet_digest"]))

    def test_repeat_with_another_closure_or_source_is_inconclusive(self) -> None:
        self.at_stage("taken")
        self.silent("intake", "inconclusive", "inputs_changed", **{
            **self.kept["intake"], "sources": make_sources(coverage=unproven("task-1",
                                                                             "inconclusive"))})
        self.register(proof(closure="closure-1", finish="finish-1", corrections=(
            closures.correction("defect"),)))
        self.silent("intake", "inconclusive", "inputs_changed", **self.kept["intake"])

    def test_revisions_follow_each_other_and_name_their_predecessor(self) -> None:
        self.at_stage("taken")
        self.refused("intake", "stale_revision", **{**self.kept["intake"], "input_revision": 3})
        found = self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        first = self.records("review_input")[0]["body"]
        self.assertEqual(found["input"]["predecessor"], first["input_digest"])
        self.refused("seal", "stale_revision", **self.key(),
                     seal=make_seal(self.kept["packet_digest"]))

    def test_forecast_has_to_name_a_saved_decision(self) -> None:
        self.refused("intake", "forecast_unknown", **self.intake_parts(
            cohort_digest=None, forecast_link=sha("nothing")))

    def test_observation_may_not_take_the_name_of_a_guarantee(self) -> None:
        answer = self.do("intake", **self.intake_parts(observation("safeguard:review"),
                                                       cohort_digest=None))
        self.assertEqual((answer["status"], answer["reasons"]),
                         ("invalid", ["input_invalid", "reserved_finding_id"]))

    def test_provisional_signal_has_no_task_without_a_link(self) -> None:
        event_id = self.signal()
        found = self.done("intake", **{**self.intake_parts(cohort_digest=None, sources={
            "envelope": None, "report": None, "coverage": None, "interrupted": None}),
            "event_id": event_id})["input"]
        self.assertEqual((found["subject"]["kind"], found["subject"]["closure"],
                          found["subject"]["task_id"]), ("signal", "unverified", None))
        self.assertIn("task_unidentified", found["evidence"]["gaps"])


class ScanTests(ReviewCase):
    def test_repeated_scan_lists_the_same_and_writes_nothing(self) -> None:
        self.at_stage("taken")
        before = self.records()
        answers = [self.do("scan") for _ in range(3)]
        self.assertEqual([row["result"] for row in answers], [answers[0]["result"]] * 3)
        self.assertEqual(self.records(), before)
        self.assertEqual({row["task_id"]: row["undecided"]
                          for row in answers[0]["result"]["closures"]},
                         {"task-1": ["finding-1"], "task-2": []})

    def test_products_of_a_review_are_never_listed(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        self.done("summarize", scope_id="scope-1", inventory=["task-1"], managed=False,
                  acceptance={"state": "accepted", "evidence_digest": sha("acceptance")},
                  receipts=[])
        before, counts = self.records(), self.done("status")
        found = [self.done("scan") for _ in range(2)]
        self.assertEqual([[row["task_id"] for row in item["closures"] + item["signals"]]
                          for item in found], [["task-2"], ["task-2"]])
        self.assertEqual((self.records(), self.done("status")), (before, counts))

    def test_decided_closure_is_listed_again_only_with_a_new_version(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        self.assertEqual([row["task_id"] for row in self.done("scan")["closures"]], ["task-2"])
        self.assertEqual(self.done("status")["undecided"], [])
        self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        self.assertEqual([(row["task_id"], row["undecided"])
                          for row in self.done("scan")["closures"]],
                         [("task-1", ["finding-1"]), ("task-2", [])])

    def test_replaced_version_is_not_listed(self) -> None:
        self.register({**proof(), "facts": proof()["facts"] + [
            {"kind": "terminal_report", "digest": sha("more")}]})
        found = [row for row in self.done("scan")["closures"] if row["task_id"] == "task-1"]
        self.assertNotIn("superseded", [row["state"] for row in found])
        self.assertEqual([row["version"] for row in found], [2])

    def test_empty_registry_lists_nothing(self) -> None:
        shutil.rmtree(self.base / "registry")
        (self.base / "registry").mkdir(mode=0o700)
        found = self.done("scan")
        self.assertEqual((found["closures"], found["signals"]), ([], []))

    def test_version_that_waits_for_the_owner_is_unknown(self) -> None:
        answer = retro_events.Registry(self.base / "registry", project_id=PROJECT).register(
            proof(finish="finish-2"), "2030-01-10T00:00:00Z")
        self.assertEqual(answer["status"], "reconciliation_required", answer)
        found = {row["task_id"]: row["closure"] for row in self.done("scan")["closures"]}
        self.assertEqual(found, {"task-1": "unknown", "task-2": "verified"})

    def test_uncertain_clock_leaves_the_delivery_unknown(self) -> None:
        self.at_stage("cohort")
        self.edit_registry(clock="uncertain")
        self.assertEqual(self.done("scan")["clock"], "uncertain")
        found = self.done("intake", **self.intake_parts())["input"]
        self.assertEqual(found["subject"]["delivery"], "unknown")

    def test_signals_are_listed_until_they_are_decided(self) -> None:
        event_id = self.signal()
        self.assertEqual([row["event_id"] for row in self.done("scan")["signals"]], [event_id])


class CriticTests(ReviewCase):
    def test_draft_is_disclosed_only_after_the_seal(self) -> None:
        self.at_stage("taken")
        self.refused("disclose", "seal_missing", **self.key(), draft=DRAFT)
        self.at_stage("sealed")
        self.assertEqual(self.done("disclose", **self.key(), draft=DRAFT)["draft"],
                         DRAFT.decode())
        kinds = [row["record_kind"] for row in self.records()]
        self.assertLess(kinds.index("critic_seal"), kinds.index("review_disclosure"))
        self.assertEqual(self.unchanged("disclose", **self.key(), draft=DRAFT)["draft"],
                         DRAFT.decode())

    def test_changed_draft_is_never_disclosed(self) -> None:
        self.at_stage("sealed")
        answer = self.do("disclose", **self.key(), draft=DRAFT + b"x")
        self.assertEqual((answer["status"], answer["result"]), ("refused", None))
        self.assertEqual(self.records("review_disclosure"), [])

    def test_packet_hides_the_draft_and_the_statements_of_the_author(self) -> None:
        self.at_stage("taken")
        body = self.records("review_input")[0]["body"]
        self.assertNotIn(sha(DRAFT.decode()), json.dumps(body["packet"]))
        self.assertEqual(content_id(body["packet"]), self.kept["packet_digest"])

    def test_seal_of_the_author_or_of_another_packet_is_refused(self) -> None:
        self.at_stage("taken")
        for change in ({"critic": worker("author")}, {"critic": worker("coordinator")},
                       {"exposure": ["draft"]}):
            with self.subTest(change):
                answer = self.do("seal", **self.key(),
                                 seal=make_seal(self.kept["packet_digest"], **change))
                self.assertIn(answer["status"], ("refused", "invalid"))
        self.assertEqual(self.do("seal", **self.key(), seal=make_seal(sha("other")))["status"],
                         "refused")
        self.assertEqual(self.records("critic_seal"), [])

    def test_second_first_judgment_is_a_conflict(self) -> None:
        self.at_stage("sealed")
        self.unchanged("seal", **self.key(), seal=self.kept["seal"])
        answer = self.do("seal", **self.key(), seal={**self.kept["seal"], "objection": "None."})
        self.assertEqual((answer["status"], answer["reasons"]), ("conflict", ["seal_exists"]))
        self.assertEqual(len(self.records("critic_seal")), 1)

    def test_critic_who_saw_a_draft_gives_no_first_judgment_again(self) -> None:
        self.at_stage("disclosed")
        found = self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        seal = make_seal(found["packet_digest"])
        self.refused("seal", "critic_exposed", **self.key(revision=2), seal=seal)
        self.done("seal", **self.key(revision=2), seal={**seal, "critic": worker("critic-2")})

    def test_hypothesis_follows_seal_and_disclosure(self) -> None:
        self.at_stage("taken")
        seal = make_seal(self.kept["packet_digest"])
        parts = {**self.key("finding-1"), "hypothesis": make_hypothesis(seal)}
        self.refused("propose", "seal_missing", **parts)
        self.done("seal", **self.key(), seal=seal)
        self.refused("propose", "disclosure_missing", **parts)
        self.done("disclose", **self.key(), draft=DRAFT)
        found = self.done("propose", **parts)
        self.assertEqual(found["test"]["test_id"], "warm-cold")
        kinds = [row["record_kind"] for row in self.records()]
        self.assertLess(kinds.index("critic_seal"), kinds.index("review_hypothesis"))

    def test_hypothesis_revisions(self) -> None:
        self.at_stage("proposed")
        first = self.kept["hypothesis"]
        self.unchanged("propose", **self.key("finding-1"), hypothesis=first)
        self.refused("propose", "stale_revision", **self.key("finding-1"),
                     hypothesis={**first, "revision": 3})
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**first, "revision": 2, "forecast": "The cost halves."})
        self.refused("propose", "finding_unknown", **self.key("finding-9"), hypothesis=first)

    def test_rebuttal_leaves_the_seal_unchanged(self) -> None:
        self.at_stage("disclosed")
        rebuttal = {"schema_version": 1, "kind": "review_rebuttal",
                    "seal_digest": content_id(self.kept["seal"]),
                    "text": "The cache was cold.", "evidence_digests": [sha("cold run")]}
        self.done("rebut", **self.key(), rebuttal=rebuttal)
        self.unchanged("rebut", **self.key(), rebuttal=rebuttal)
        self.done("rebut", **self.key(), rebuttal={**rebuttal, "text": "It was cold twice."})
        [seal] = self.records("critic_seal")
        self.assertEqual(seal["body"]["seal_digest"], content_id(self.kept["seal"]))
        self.assertEqual(len(self.records("review_rebuttal")), 2)


class TrialTests(ReviewCase):
    def test_trial_needs_seal_hypothesis_and_grant_in_this_order(self) -> None:
        self.at_stage("disclosed")
        self.kept["hypothesis"] = make_hypothesis(self.kept["seal"])
        self.refused("reserve_trial", "hypothesis_missing", **self.trial_parts())
        self.at_stage("proposed")
        self.refused("reserve_trial", "grant_missing", **self.trial_parts(grant=None))
        self.done("reserve_trial", **self.trial_parts())

    def test_both_tails_of_the_distribution_can_be_tried(self) -> None:
        for value, nature in (("6", "saving"), ("13", "problem")):
            with self.subTest(value):
                self.at_stage("cohort")
                found = self.done("intake", **self.intake_parts(
                    observation(value=value, nature=nature)))
                self.assertEqual(found["triage"]["depth"], 3)
                seal = make_seal(found["packet_digest"])
                self.done("seal", **self.key(), seal=seal)
                self.done("disclose", **self.key(), draft=DRAFT)
                hypothesis = make_hypothesis(seal, **(
                    PROBLEM if nature == "problem" else {}))
                self.done("propose", **self.key("finding-1"), hypothesis=hypothesis)
                self.done("reserve_trial", **self.trial_parts(hypothesis=hypothesis))

    def test_plan_with_two_factors_or_a_shared_copy_is_refused(self) -> None:
        self.at_stage("proposed")
        for change in ("factor", "copy"):
            trial = self.trial_parts()
            candidate = trial["plan"]["variants"]["candidate"]
            if change == "factor":
                candidate["settings"]["model"] = "model-2"
            else:
                candidate["copy_id"] = "copy-control"
            trial["grant"] = make_grant(trial["plan"])
            with self.subTest(change):
                self.assertEqual(self.do("reserve_trial", **trial)["status"], "refused")
        self.assertEqual(self.records("trial_reservation"), [])

    def test_plan_that_departs_from_the_hypothesis_is_refused(self) -> None:
        self.at_stage("proposed")
        for change in ({"stop_rule": "Never stop."}, {"cap": money(6)}, {
                "criterion": {**self.trial_parts()["plan"]["criterion"],
                              "rejection_condition": "Other."}}):
            trial = self.trial_parts()
            trial["plan"] |= change
            trial["grant"] = make_grant(trial["plan"])
            with self.subTest(change):
                self.refused("reserve_trial", "plan_mismatch", **trial)

    def test_plan_with_another_cohort_is_refused(self) -> None:
        self.at_stage("proposed")
        trial = self.trial_parts()
        trial["plan"]["cohort_digest"] = sha("another cohort")
        trial["grant"] = make_grant(trial["plan"])
        self.refused("reserve_trial", "cohort_not_frozen", **trial)

    def test_decided_hypothesis_takes_no_further_trial(self) -> None:
        self.at_stage("proposed")
        self.conclude()
        self.refused("reserve_trial", "decision_exists", **self.trial_parts())

    def test_register_equals_the_direct_results_of_its_part(self) -> None:
        self.at_stage("proposed")
        trial = self.trial_parts()
        body = self.records("review_input")[0]["body"]
        signal = {"trial": body["triage"]["findings"][0]["trial"], "current": True,
                  "evidence_digest": body["input_digest"]}
        roles = {"critic": "critic", "coordinator": "coordinator", "author": "author"}
        expected = trials.admit_trial([], budget=make_budget(), plan=trial["plan"], signal=signal,
                                      grant=trial["grant"], roles=roles, now=later(50))["row"]
        self.assertEqual(self.done("reserve_trial", **trial)["row"], expected)
        self.assertEqual(self.rows(), {expected["trial_id"]: expected})

        expected = trials.start_trial([expected], budget=make_budget(), grant=trial["grant"],
                                      trial_id=expected["trial_id"], roles=roles,
                                      now=later(50))["row"]
        self.assertEqual(self.done("start_trial", **self.start_parts(trial))["row"], expected)

        settlement = self.settlement_parts(trial)
        given = {name: value for name, value in settlement.items() if name != "outcome"}
        expected = trials.settle_trial([expected], reason=None, **given)["row"]
        self.assertEqual(self.done("settle_trial", **settlement)["row"], expected)

    def test_equal_repeats_write_nothing(self) -> None:
        self.at_stage("reserved")
        self.unchanged("reserve_trial", **self.kept["trial"])
        self.at_stage("started")
        self.unchanged("start_trial", **self.start_parts(self.kept["trial"]))
        self.at_stage("settled")
        self.unchanged("settle_trial", **self.kept["settlement"])

    def test_expired_grant_neither_starts_nor_repeats(self) -> None:
        now = "2030-04-01T00:00:00Z"
        self.at_stage("reserved")
        self.silent("reserve_trial", "inconclusive", "grant_expired", now=now,
                    **self.kept["trial"])
        self.refused("start_trial", "grant_expired", now=now,
                     **self.start_parts(self.kept["trial"]))
        self.at_stage("started")
        self.silent("start_trial", "inconclusive", "grant_expired", now=now,
                    **self.start_parts(self.kept["trial"]))

    def test_vanished_signal_keeps_the_reservation_from_starting(self) -> None:
        self.at_stage("reserved")
        self.done("intake", **{**self.kept["intake"], "input_revision": 2, "observations": []})
        self.refused("start_trial", "signal_vanished", **self.start_parts(self.kept["trial"]))
        self.refused("reserve_trial", "signal_vanished", **self.kept["trial"])
        self.assertEqual([row["held"] for row in self.rows().values()], [money(5)])

    def test_changed_hypothesis_keeps_the_spent_amount_and_needs_its_own_plan(self) -> None:
        self.at_stage("settled")
        changed = {**self.kept["hypothesis"], "revision": 2, "forecast": "The cost halves."}
        self.done("propose", **self.key("finding-1"), hypothesis=changed)
        self.refused("reserve_trial", "hypothesis_missing", **self.kept["trial"])
        self.done("reserve_trial", **self.trial_parts(hypothesis=changed))
        self.assertEqual(sorted((row["state"], row["spent"]["amount"], row["held"]["amount"])
                                for row in self.rows().values()),
                         [("reserved", "0", "5"), ("settled", "3", "0")])

    def test_spent_limit_permits_no_further_reservation(self) -> None:
        self.at_stage("proposed")
        self.policy["trial_budget"] = make_budget(limit=5)
        self.done("reserve_trial", **self.trial_parts())
        answer = self.do("reserve_trial", **self.trial_parts("2", task="other task"))
        self.assertEqual(answer["status"], "refused")
        self.assertEqual(len(self.rows()), 1)

    def test_overrun_blocks_until_a_higher_revision_accepts_the_exact_debt(self) -> None:
        self.at_stage("started")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], amount=8))
        name = trial_name(self.kept["trial"]["plan"])
        [debt] = self.done("status")["debts"]
        self.assertEqual(debt, {"trial_id": name, "debt": money(3), "accepted": False})
        trial = self.trial_parts("2", task="other task", role="replication")
        first = self.do("reserve_trial", **trial)
        self.assertEqual(first["status"], "refused")

        def accepted(revision: int, amount: int = 3, evidence: str | None = sha("ruling")) -> Json:
            return make_budget(revision=revision, accepted_debts=[
                {"trial_id": name, "debt": money(amount), "evidence_digest": evidence}])

        policy = self.policy
        self.policy = {**policy, "trial_budget": accepted(1)}
        self.refused("reserve_trial", "budget_revision_conflict", **trial)
        for budget in (accepted(2, 2), accepted(2, evidence=None)):
            self.policy = {**policy, "trial_budget": budget}
            self.assertEqual(self.do("reserve_trial", **trial)["status"], "refused")
        self.policy = {**policy, "trial_budget": accepted(3)}
        self.done("reserve_trial", **trial)
        self.assertEqual(self.done("status")["debts"], [{**debt, "accepted": True}])
        kinds = [(row["record_kind"], row["body"].get("budget", {}).get("revision"))
                 for row in self.records()]
        self.assertEqual(kinds[-2:], [("trial_budget", 3), ("trial_reservation", None)])
        self.policy = {**policy, "trial_budget": accepted(2)}
        self.refused("reserve_trial", "stale_revision", **self.trial_parts("3", task="third"))

    def test_overrun_also_blocks_the_start_of_a_reserved_trial(self) -> None:
        self.at_stage("started")
        trial = self.trial_parts("2", task="other task", role="replication")
        self.done("reserve_trial", **trial)
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], amount=8))
        self.assertEqual(self.do("start_trial", **self.start_parts(trial))["status"], "refused")
        self.assertEqual(len(self.records("trial_start")), 1)

    def test_unresolved_trial_blocks_a_restart_until_it_is_settled(self) -> None:
        self.at_stage("started")
        start = self.start_parts(self.kept["trial"])
        self.done("settle_trial", trial_id=start["trial_id"], outcome="unresolved",
                  reason="timed_out", evidence_digest=sha("log"))
        self.assertEqual([row["held"] for row in self.rows().values()], [money(5)])
        self.refused("start_trial", "trial_unresolved", **start)
        lease = retro_events.Registry(self.base / "registry", project_id=PROJECT).claim(
            event_name(), 1, "2030-01-10T00:00:00Z", 600)
        self.assertEqual(lease["status"], "leased")
        self.refused("start_trial", "trial_unresolved", **start)
        self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        self.refused("start_trial", "trial_unresolved", **start)
        self.assertEqual(self.do("reserve_trial", **self.kept["trial"])["status"], "refused")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"]))
        answer = self.do("reserve_trial", **self.kept["trial"])
        self.assertIn("duplicate_trial", answer["reasons"])
        self.assertEqual(len(self.records("trial_reservation")), 1)

    def test_reserved_trial_is_released_only_with_a_proof(self) -> None:
        self.at_stage("reserved")
        name = trial_name(self.kept["trial"]["plan"])
        self.refused("release_trial", "proof_missing", trial_id=name, proof_digest=None,
                     reason="The start was interrupted.")
        parts = {"trial_id": name, "proof_digest": sha("proof"), "reason": "It never started."}
        self.assertEqual(self.done("release_trial", **parts)["row"]["held"], money(0))
        self.unchanged("release_trial", **parts)
        self.assertIn("duplicate_trial",
                      self.do("reserve_trial", **self.kept["trial"])["reasons"])
        self.at_stage("started")
        self.refused("release_trial", "trial_started", **parts)

    def test_expired_grant_does_not_prevent_a_settlement(self) -> None:
        self.at_stage("started")
        self.done("settle_trial", now="2030-04-01T00:00:00Z",
                  **self.settlement_parts(self.kept["trial"]))

    def test_trial_of_a_lost_guarantee_needs_a_safe_case(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        self.assertEqual(found["triage"]["depth"], 5)
        name = "safeguard:tester:tests:write-tests"
        seal = make_seal(found["packet_digest"])
        self.done("seal", **self.key(), seal=seal)
        self.done("disclose", **self.key(), draft=DRAFT)
        hypothesis = make_hypothesis(seal, **PROBLEM)
        self.done("propose", **self.key(name), hypothesis=hypothesis)
        self.kept["hypothesis"] = hypothesis
        trial = {**self.trial_parts(), "finding_id": name}
        self.refused("reserve_trial", "safe_case_missing", **trial)
        self.assertEqual(self.records("trial_reservation"), [])

    def test_unknown_trial_and_missing_budget_are_refused(self) -> None:
        self.at_stage("reserved")
        self.refused("start_trial", "reservation_missing", trial_id=sha("nothing"),
                     grant=self.kept["trial"]["grant"])
        self.policy["trial_budget"] = None
        self.refused("start_trial", "budget_missing", **self.start_parts(self.kept["trial"]))


class ImportTests(ReviewCase):
    def setUp(self) -> None:
        super().setUp()
        self.at_stage("proposed")

    def bring(self, *rows: Json, origin: str = "register-a") -> Json:
        return self.do("import_trials", rows=list(rows), origin=origin)

    def test_repeated_import_counts_once(self) -> None:
        row = foreign_row("a", spent=3)
        self.assertEqual(self.bring(row)["status"], "done")
        before = self.records()
        self.assertEqual(self.bring(row)["status"], "unchanged")
        self.assertEqual(self.records(), before)
        self.assertEqual([item["spent"] for item in self.rows().values()], [money(3)])

    def test_differing_copy_blocks_until_one_is_confirmed_and_stays_known(self) -> None:
        first, second = foreign_row("a", spent=3), foreign_row("a", spent=4)
        self.bring(first)
        answer = self.bring(second, origin="register-b")
        self.assertEqual(answer["result"]["conflicted"], [sha("a")])
        self.assertEqual(self.do("reserve_trial", **self.trial_parts())["status"], "refused")
        self.assertEqual(self.records("trial_reservation"), [])

        copies = answer["result"]["copies"]
        chosen = next(item["row_digest"] for item in copies
                      if trials.row_digest(second) == item["row_digest"])
        self.done("reconcile_trial", trial_id=sha("a"), row_digest=chosen,
                  evidence_digest=sha("ruling"))
        self.assertEqual(self.rows()[sha("a")]["spent"], money(4))
        self.assertEqual(self.bring(first, origin="register-a")["status"], "unchanged")
        self.assertEqual(self.rows()[sha("a")]["state"], "settled")
        again = self.bring(foreign_row("a", spent=2), origin="register-c")
        self.assertEqual(again["result"]["conflicted"], [sha("a")])
        self.assertEqual(self.do("reserve_trial", **self.trial_parts())["status"], "refused")

    def test_imported_reservation_is_never_started_here(self) -> None:
        trial = self.trial_parts()
        name = trial_name(trial["plan"])
        self.bring(foreign_row("a", "reserved", trial_id=name,
                               plan_digest=content_id(trial["plan"])))
        answer = self.refused("start_trial", "trial_not_local", **self.start_parts(trial))
        self.assertEqual((answer["reasons"], answer["result"], answer["escalations"]),
                         (["trial_not_local"], None, []))

    def test_confirmed_copy_of_another_register_is_not_started_here(self) -> None:
        trial = self.trial_parts()
        name = trial_name(trial["plan"])
        self.done("reserve_trial", **trial)
        other = foreign_row("a", "reserved", trial_id=name, cap=money(6), held=money(6),
                            plan_digest=content_id(trial["plan"]))
        self.assertEqual(self.bring(other)["result"]["conflicted"], [name])
        self.done("reconcile_trial", trial_id=name, row_digest=trials.row_digest(other),
                  evidence_digest=sha("ruling"))
        self.refused("start_trial", "trial_not_local", **self.start_parts(trial))

    def test_second_part_of_an_interrupted_import_adds_only_what_is_missing(self) -> None:
        first, second = foreign_row("a", spent=3), foreign_row("b", spent=2)
        self.bring(first)
        self.assertEqual(self.bring(first, second)["status"], "done")
        self.assertEqual([row["trial_id"] for row in self.records("trial_import")[1]["body"][
            "rows"]], [sha("b")])
        self.assertEqual(self.bring(second, first)["status"], "unchanged")

    def test_trial_settled_by_a_later_register_can_be_concluded_here(self) -> None:
        self.at_stage("started")
        self.policy["trial_budget"] = make_budget(revision=2, max_trials=0)
        exported = self.done("export_trials")
        self.assertTrue(exported["is_final"])
        self.assertEqual([row["state"] for row in exported["rows"]], ["started"])
        parts = self.settlement_parts(self.kept["trial"])
        settled = trials.settle_trial(exported["rows"], reason=None, **{
            name: value for name, value in parts.items() if name != "outcome"})["row"]

        self.assertEqual(self.bring(settled, origin="register-b")["status"], "done")
        self.assertEqual(self.rows()[settled["trial_id"]]["state"], "conflicted")
        self.done("reconcile_trial", trial_id=settled["trial_id"],
                  row_digest=trials.row_digest(settled), evidence_digest=sha("ruling"))
        self.assertEqual(self.rows()[settled["trial_id"]]["spent"], money(3))
        shutil.copytree(self.base, self.base.with_name("imported"))
        self.addCleanup(shutil.rmtree, self.base.with_name("imported"))
        self.assertEqual(self.conclude()["decision"]["status"], "missing_data")

        shutil.rmtree(self.base)
        shutil.copytree(self.base.with_name("imported"), self.base)
        self.done("settle_trial", **parts)
        self.unchanged("settle_trial", **parts)
        self.assertEqual(self.rows()[settled["trial_id"]]["spent"], money(3))
        decision = self.conclude()["decision"]
        self.assertEqual((decision["status"], decision["expense_ids"].count("trial-cost-1")),
                         ("conditional_success", 1))

    def test_own_origin_cannot_be_claimed(self) -> None:
        answer = self.bring(foreign_row("a"), origin="local")
        self.assertEqual((answer["status"], answer["reasons"]),
                         ("invalid", ["input_invalid", "origin_reserved"]))

    def test_export_is_final_only_without_room_for_a_trial(self) -> None:
        self.at_stage("settled")
        found = self.done("export_trials")
        self.assertFalse(found["is_final"])
        self.assertEqual(found["rows"], trials.export_rows(list(self.rows().values())))
        self.policy["trial_budget"] = make_budget(revision=2, max_trials=0)
        self.assertTrue(self.done("export_trials")["is_final"])


class ConclusionTests(ReviewCase):
    def test_ordinary_closure_gives_no_signal_after_the_critic(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(observation(value="11"),
                                                        draft_digest=None))
        self.assertEqual((found["triage"]["status"], found["triage"]["depth"]), ("no_signal", 1))
        self.refused("conclude", "seal_missing", **self.key("event"))
        self.done("seal", **self.key(), seal=make_seal(found["packet_digest"]))
        decision = self.conclude("event")["decision"]
        self.assertEqual((decision["depth"], decision["status"], decision["verification"],
                          decision["trial_ids"]), (1, "no_signal", "verified", []))

    def test_doubt_of_the_critic_stays_beside_the_conclusion(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(observation(value="11"),
                                                        draft_digest=None))
        seal = make_seal(found["packet_digest"], judgment={
            "cost": "confirmed", "quality": "doubtful", "text": "Why?"})
        self.done("seal", **self.key(), seal=seal)
        self.assertIn("critic_doubt", self.conclude("event")["decision"]["gaps"])

    def test_unavailable_critic_leaves_the_decision_unverified(self) -> None:
        self.at_stage("taken")
        self.refused("conclude", "seal_missing", **self.key("finding-1"))
        decision = self.conclude(without_critic=True)["decision"]
        self.assertEqual((decision["verification"], decision["seal_digest"]),
                         ("unverified", None))
        self.assertIn("critic_missing", decision["gaps"])

    def test_cheaper_result_without_a_mandatory_review_is_refuted(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        self.refused("disclose", "seal_missing", **self.key(), draft=DRAFT)
        self.done("seal", **self.key(), seal=make_seal(found["packet_digest"]))
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")

    def test_three_views_of_a_trial_are_separate_and_can_be_built_again(self) -> None:
        self.at_stage("settled")
        found = self.conclude()
        saved = self.records("trial_settlement")[0]["body"]["settlement"]["experiment"]["value"]
        recomputed = self.records("trial_recomputation")[0]["body"]["result"]
        self.assertEqual(self.records("critic_seal")[0]["body"]["seal"]["objection"],
                         found["decision"]["objection"])
        self.assertEqual(recomputed["recomputation_digest"],
                         content_id(series.view(saved["request"])))
        self.assertEqual(found["decision"]["recomputation_digest"],
                         recomputed["recomputation_digest"])
        assessment.validate_conclusion(found["conclusion"])
        self.assertEqual(found["conclusion"], assessment.conclude(found["conclusion"]["facts"]))
        self.assertEqual(found["decision"]["status"], "conditional_success")
        self.assertIn("trial-cost-1", found["decision"]["expense_ids"])
        self.unchanged("conclude", **self.key("finding-1"))

    def test_without_an_exact_verifier_nothing_is_confirmed(self) -> None:
        for verify in (lambda record: 1, lambda record: False):
            self.at_stage("settled")
            self.verify = verify
            decision = self.conclude()["decision"]
            self.assertEqual(decision["status"], "missing_data")
        self.at_stage("settled")
        self.desk = review.Review(lambda: self.policy)
        self.assertEqual(self.conclude()["decision"]["status"], "missing_data")

    def test_failing_verifier_is_inconclusive_and_still_warns(self) -> None:
        self.at_stage("started")
        request = series.with_harm(make_request(), {"arm-c": (1, 2)}, "safeguard-1")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], request=request))

        def failing(record: Json) -> bool:
            raise RuntimeError(MARK)

        self.verify = failing
        answer = self.silent("conclude", "inconclusive", "verifier_unavailable",
                             **self.key("finding-1"))
        self.assertEqual(self.warnings(answer), [("candidate_loss_stated", "finding-1")])
        self.assertNotIn(MARK, repr(answer))

    def test_stated_loss_warns_without_a_verifier_and_leaves_missing_data(self) -> None:
        self.at_stage("started")
        request = series.with_harm(make_request(), {"arm-c": (1, 2)}, "safeguard-1")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], request=request))
        self.desk = review.Review(lambda: self.policy)
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual(self.warnings(answer), [("candidate_loss_stated", "finding-1")])
        self.assertEqual(answer["result"]["decision"]["status"], "missing_data")

    def test_reported_digest_that_differs_is_a_conflict_of_the_recomputation(self) -> None:
        self.at_stage("started")
        self.done("settle_trial", **self.settlement_parts(
            self.kept["trial"], reported_digest=sha("a better report")))
        found = self.conclude()
        self.assertEqual(found["decision"]["status"], "missing_data")
        self.assertIn("recomputation_conflict", found["decision"]["gaps"]
                      + found["conclusion"]["reasons"])
        self.assertEqual(found["decision"]["recomputation_digest"],
                         report_digest(make_request()))

    def test_trial_without_a_result_leaves_missing_data(self) -> None:
        self.at_stage("started")
        self.done("settle_trial", **{
            **self.settlement_parts(self.kept["trial"]), "experiment": unknown("result_lost"),
            "reason": "result_lost"})
        self.assertEqual(self.conclude()["decision"]["status"], "missing_data")

    def test_general_claim_needs_a_fresh_task_and_an_authorized_second_project(self) -> None:
        self.at_stage("proposed")
        first = {**self.trial_parts(), "authorization_digest": AUTHORITY}
        self.run_trial(first, self.settlement_parts(first))

        def second(name: str = "2", **changes: Any) -> None:
            trial = self.trial_parts(name, **{"task": "fresh task", "role": "replication",
                                              "project_id": "project-2",
                                              "authorization_digest": sha("authority 2"),
                                              **changes})
            self.run_trial(trial, self.settlement_parts(trial, name))

        cases = {"supported_candidate": {}, "conditional_success": {"task": "task input"},
                 "replicated_practice": {"name": "own", "project_id": PROJECT,
                                         "authorization_digest": AUTHORITY}}
        shutil.copytree(self.base, self.base.with_name("claim"))
        self.addCleanup(shutil.rmtree, self.base.with_name("claim"))
        for status, changes in cases.items():
            with self.subTest(status):
                shutil.rmtree(self.base)
                shutil.copytree(self.base.with_name("claim"), self.base)
                second(**changes)
                decision = self.conclude(across_projects=True)["decision"]
                self.assertEqual(decision["status"], status, decision["gaps"])

    def test_task_of_an_earlier_hypothesis_is_no_fresh_task(self) -> None:
        self.at_stage("settled")
        changed = {**self.kept["hypothesis"], "revision": 2, "forecast": "The cost halves."}
        self.done("propose", **self.key("finding-1"), hypothesis=changed)
        for name, task, role in (("2", "second task", "original"),
                                 ("3", "task input", "replication")):
            trial = self.trial_parts(name, changed, task, role=role, project_id=f"project-{name}",
                                     authorization_digest=sha(f"authority {name}"))
            self.run_trial(trial, self.settlement_parts(trial, name))
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "conditional_success")
        self.assertLessEqual({"untouched_task_missing", "other_hypothesis_tried"},
                             set(decision["gaps"]))

    def replicate(self, request: Json | None = None, **changes: Any) -> Json:
        """Decide the first trial, repeat its hypothesis on another task and decide again."""
        self.at_stage("proposed")
        first = {**self.trial_parts(), "authorization_digest": AUTHORITY}
        self.run_trial(first, self.settlement_parts(first))
        self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.assertEqual(self.done("status")["undecided"],
                         [{"event_id": event_name(), "finding_ids": ["finding-1"]}])
        name = "2" if "project_id" in changes else "own"
        trial = self.trial_parts(name, **{"task": "fresh task", "role": "replication",
                                          "authorization_digest": AUTHORITY, **changes})
        if request is not None:
            trial["plan"]["criterion"]["frozen_digest"] = economics_protocol.frozen_digest(
                request["plan"])
            trial["grant"] = make_grant(trial["plan"])
        self.run_trial(trial, self.settlement_parts(trial, name, request=request))
        return self.conclude(across_projects="project_id" in changes)["decision"]

    def test_decided_success_stays_open_for_a_later_replication(self) -> None:
        second = {"project_id": "project-2", "authorization_digest": sha("authority 2")}
        for status, changes in (("replicated_practice", {}), ("supported_candidate", second)):
            with self.subTest(status):
                decision = self.replicate(**changes)
                first, _ = [row["body"] for row in self.records("review_decision")]
                self.assertEqual(decision["status"], status, decision["gaps"])
                self.assertEqual((decision["hypothesis_revision"], decision["predecessor"]),
                                 (2, first["decision_digest"]))
                self.assertEqual(len(decision["trial_ids"]), 2)
                self.assertEqual(len(self.records("trial_reservation")), 2)
                self.assertEqual(self.done("status")["undecided"], [])

    def test_rejected_replication_ends_the_earlier_positive_status(self) -> None:
        plan = make_request("own")["plan"]
        dearer = series.make_request(plan, lambda row: 20 if row["arm_id"] == "arm-c" else 9)
        decision = self.replicate(dearer)
        self.assertEqual(decision["status"], "refuted")
        self.assertIsNotNone(decision["predecessor"])
        found = self.done("summarize", scope_id="scope-1", inventory=["task-1"], managed=False,
                          acceptance={"state": "accepted", "evidence_digest": sha("acceptance")},
                          receipts=[])
        [row] = found["summary"]["observations"]
        self.assertEqual((row["status"], len(row["history"]), found["undecided"]),
                         ("refuted", 1, []))
        self.assertEqual(found["summary"]["conclusions"]["conditional_success"], 0)

    def test_summary_names_a_success_whose_replication_is_not_decided(self) -> None:
        self.at_stage("settled")
        self.conclude()
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        found = self.done("summarize", scope_id="scope-1", inventory=["task-1"], managed=False,
                          acceptance={"state": "accepted", "evidence_digest": sha("acceptance")},
                          receipts=[])
        self.assertEqual(found["undecided"],
                         [{"event_id": event_name(), "finding_ids": ["finding-1"]}])

    def test_changed_subject_stops_a_conclusion(self) -> None:
        self.at_stage("disclosed")
        self.register(proof(corrections=(closures.correction("reopened"),)))
        self.silent("conclude", "inconclusive", "inputs_changed", **self.key("finding-1"))

    def test_second_conclusion_with_other_statements_is_a_conflict(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        answer = self.do("conclude", **self.key("finding-1"), remedy=True)
        self.assertEqual((answer["status"], answer["reasons"]),
                         ("conflict", ["record_conflict"]))

    def test_interrupted_work_keeps_its_cost_and_stays_provisional(self) -> None:
        event_id = self.signal()
        interrupted = {
            "assignments": [{
                "schema_version": 1, "kind": "assignment", "result_id": "result-1",
                "release": "release-1", "root_result_id": "result-1", "parent_result_id": None,
                "depth": 0, "assignment_revision": 1, "start_status": "started"}],
            "signals": [{
                "schema_version": 1, "kind": "signal", "result_id": "result-1",
                "attempt_id": "attempt-1", "writer_epoch": 1, "sequence": 1, "phase": "coding",
                "outcome_code": "cancelled", "resource_ids": [], "expense_ids": ["cost-1"],
                "observed_at": "2030-01-05T00:00:00Z", "policy_revision": 1}],
            "inventory": None, "watermarks": [], "captures": [],
            "expenses": [{"expense_id": "cost-1", "costs": expense("cost-1", 4)["costs"]}]}
        read = review.read_interrupted(interrupted)
        self.assertEqual((read["value"]["spend"], read["value"]["accepted_count"]),
                         ([{"basis": "billed", "unit": "USD", "amount": "4"}], 0))
        found = self.done("intake", **{**self.intake_parts(
            observation(critical="yes"), cohort_digest=None, sources={
                "envelope": None, "report": None, "coverage": None, "interrupted": interrupted}),
            "event_id": event_id})
        self.assertEqual((found["triage"]["depth"], found["triage"]["provisional"]), (5, True))
        self.assertEqual([row["expense_id"] for row in found["input"]["expenses"]], ["cost-1"])


class SummaryTests(ReviewCase):
    def scope(self, *tasks: str, **changes: Any) -> Json:
        return {"scope_id": "scope-1", "inventory": list(tasks) or ["task-1"], "managed": False,
                "acceptance": {"state": "accepted", "evidence_digest": sha("acceptance")},
                "receipts": [], **changes}

    def test_summary_waits_for_the_last_task(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        answer = self.do("summarize", **self.scope("task-1", "task-3"))
        self.assertEqual((answer["status"], answer["reasons"]), ("refused", ["task_missing"]))
        self.assertEqual([row["task_id"] for row in answer["result"]["withheld"]], ["task-3"])
        self.assertEqual(self.records("review_summary"), [])

        found = self.done("summarize", **self.scope())["summary"]
        self.assertEqual(found, self.unchanged("summarize", **self.scope())["summary"])
        body = self.records("review_summary")[0]["body"]
        decisions = [row["body"]["decision"] for row in self.records("review_decision")]
        expenses = self.records("review_input")[0]["body"]["input"]["expenses"]
        self.assertEqual(retro_summary.summarize(body["scope"], decisions, expenses,
                                                 None)["summary"], found)

    def test_decision_without_a_known_task_is_named_beside_the_summary(self) -> None:
        event_id = self.signal()
        self.done("intake", **{**self.intake_parts(cohort_digest=None, draft_digest=None, sources={
            "envelope": None, "report": None, "coverage": None, "interrupted": None}),
            "event_id": event_id})
        self.conclude(event_id=event_id, without_critic=True)
        found = self.do("summarize", **self.scope())["result"]
        self.assertEqual(found["unassigned"], [event_id])

    def test_expense_of_a_repeated_input_counts_once(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        found = self.done("summarize", **self.scope())["summary"]
        text = json.dumps(found["totals"])
        self.assertIn('"2"', text)
        self.assertNotIn('"4"', text)

    def test_later_defect_adds_a_linked_revision(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        first = self.done("summarize", **self.scope())["summary"]
        self.register(proof(corrections=(closures.correction("reopened"),)))
        second = self.done("summarize", **self.scope())["summary"]
        self.assertEqual((second["revision"], second["predecessor"], second["reopened"]),
                         (2, content_id(first), ["task-1"]))
        revision = self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        self.done("seal", **self.key(revision=2), seal=make_seal(
            revision["packet_digest"], critic=worker("critic-2")))
        self.conclude(input_revision=2)
        third = self.done("summarize", **self.scope())["summary"]
        self.assertEqual((third["revision"], third["predecessor"]), (3, content_id(second)))
        self.assertNotIn("version_not_reviewed", [row["gap"] for row in third["gaps"]])

    def test_replaced_closure_version_stays_in_the_scope(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        first = self.done("summarize", **self.scope())["summary"]
        self.register(proof(corrections=(closures.correction("defect"),)))
        self.assertEqual([row["state"] for row in review.read_closures(
            self.policy["registry"], PROJECT)["value"]["closures"]
            if row["task_id"] == "task-1"], ["superseded", "pending"])
        second = self.done("summarize", **self.scope())["summary"]
        self.assertEqual((second["revision"], second["predecessor"]), (2, content_id(first)))
        scope = self.records("review_summary")[-1]["body"]["scope"]
        self.assertEqual([row["version"] for row in scope["closures"]], [1, 2])

    def test_late_evidence_replaces_a_provisional_decision(self) -> None:
        self.at_stage("cohort")
        retro_events.Registry(self.base / "registry", project_id=PROJECT).register(
            proof(finish="finish-2"), "2030-01-10T00:00:00Z")
        found = self.done("intake", **self.intake_parts())
        self.done("seal", **self.key(), seal=make_seal(found["packet_digest"]))
        self.done("disclose", **self.key(), draft=DRAFT)
        first = self.conclude()["decision"]
        self.assertEqual((first["subject"]["closure"], first["provisional"]), ("unknown", True))
        self.refused("summarize", "closure_unverified", **self.scope())

        self.register(proof(corrections=(closures.correction("defect"),)))
        found = self.done("intake", **{**self.intake_parts(), "input_revision": 2})
        self.done("seal", **self.key(revision=2), seal=make_seal(
            found["packet_digest"], critic=worker("critic-2")))
        self.done("disclose", **self.key(revision=2), draft=DRAFT)
        second = self.conclude(input_revision=2)["decision"]
        self.assertEqual((second["subject"]["closure"], second["provisional"]),
                         ("verified", False))
        [row] = self.done("summarize", **self.scope())["summary"]["observations"]
        self.assertEqual((row["input_revision"], row["provisional"]), (2, False))

    def test_second_summary_after_a_restart_reads_all_copies_from_the_journal(self) -> None:
        self.at_stage("settled")
        self.conclude()
        first = self.done("summarize", **self.scope())["summary"]
        self.desk = review.Review(lambda: self.policy, verify=accept)
        found = self.done("intake", **{**self.kept["intake"], "input_revision": 2,
                                       "observations": [observation(value="7")]})
        self.done("seal", **self.key(revision=2), seal=make_seal(
            found["packet_digest"], critic=worker("critic-2")))
        self.done("disclose", **self.key(revision=2), draft=DRAFT)
        self.conclude(input_revision=2)
        self.desk = review.Review(lambda: self.policy, verify=accept)
        second = self.done("summarize", **self.scope())["summary"]
        self.assertEqual((second["revision"], second["predecessor"]), (2, content_id(first)))
        self.assertEqual({row["unit"]: row["value"] for row in second["totals"]},
                         {"USD": "3", "unit-1": "2"})
        self.assertEqual(second["conflicts"], [])

    def test_shared_response_is_settled_after_its_payer_and_counted_once(self) -> None:
        self.at_stage("started")
        payer = trial_name(self.kept["trial"]["plan"])
        trial = self.trial_parts("2", task="other task", role="replication")
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))
        reference = {"expense_id": "trial-cost-1", "paid_by": payer}
        parts = self.settlement_parts(trial, "2", 1, shared_expenses=[reference])
        parts["shared_expenses"] = [reference]
        self.refused("settle_trial", "payer_unknown", **parts)
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"]))
        self.done("settle_trial", **parts)
        exported = {row["trial_id"]: row for row in self.done("export_trials")["rows"]}
        self.assertEqual(exported[parts["trial_id"]]["shared_expenses"], [reference])
        self.conclude()
        totals = self.done("summarize", **self.scope())["summary"]["totals"]
        self.assertEqual({row["unit"]: row["value"] for row in totals},
                         {"USD": "4", "unit-1": "2"})


class AuditTests(ReviewCase):
    def judged(self) -> Json:
        """Freeze a plan before two decisions and draw both of them."""
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        for task in ("task-1", "task-2"):
            found = self.done("intake", **self.intake_parts(
                observation(value="12", nature="problem"), task=task, draft_digest=None))
            self.done("seal", **self.key(task=task), seal=make_seal(found["packet_digest"]))
            self.conclude(**self.key(task=task))
        self.minute = 2000
        return self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))

    def answer(self, drawn: Json, case: int = 0, depth: int | None = 2) -> Json:
        packet = drawn["packets"][case]
        return {"schema_version": 1, "kind": "audit_reassessment", "case": packet["case"],
                "packet_digest": content_id(packet["packet"]), "reviewer": worker("auditor"),
                "depth": {"value": depth, "reason": None if depth else "not_judged"},
                "confirmation_digest": sha(f"confirmation {case}") if depth else None}

    def test_plan_has_to_be_frozen_before_the_period_and_its_judgments(self) -> None:
        self.at_stage("disclosed")
        self.refused("freeze_audit", "plan_too_late", now=later(11), plan=make_audit_plan())
        self.refused("draw_audit", "plan_missing", audit_id="audit-1")

    def test_judgment_at_the_start_of_the_period_makes_a_plan_too_late(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        moment = later(self.minute)
        self.refused("freeze_audit", "plan_too_late", now=moment,
                     plan=make_audit_plan(start=moment, frozen_at=moment))

    def test_draw_is_saved_once_and_equals_the_direct_draw(self) -> None:
        drawn = self.judged()
        again = self.unchanged("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.assertEqual((again["draw"], again["packets"]), (drawn["draw"], drawn["packets"]))
        direct = audit.draw(make_audit_plan(), self.judgments(), later(2001))["draw"]
        self.assertEqual(drawn["draw"], direct)
        self.assertEqual(len(drawn["draw"]["cases"]), 2)

    def test_report_without_answers_names_what_is_unknown(self) -> None:
        self.judged()
        report = self.done("audit_report", audit_id="audit-1")["report"]
        audit.validate_report(report)
        self.assertIn('"value": null', json.dumps(report))

    def test_packets_hide_the_first_judgment(self) -> None:
        for packet in self.judged()["packets"]:
            self.assertEqual(packet["reasons"], [])
            self.assertEqual(content_id(packet["facts"]), packet["packet"]["facts_digest"])
            self.assertNotIn("depth", packet["packet"])

    def test_report_counts_one_miss_in_two_and_no_second_charge(self) -> None:
        drawn = self.judged()
        self.refused("record_audit", "authority_missing", audit_id="audit-1",
                     answer=self.answer(drawn))
        cost = {**expense("audit-cost-1", 1), "case": 1}
        for case, depth in ((0, 2), (1, 3)):
            parts = {"audit_id": "audit-1", "answer": self.answer(drawn, case, depth),
                     "expenses": [cost] if case == 0 else [], "confirmed_by": "owner-1"}
            self.done("record_audit", **parts)
            self.unchanged("record_audit", **parts)
        report = self.done("audit_report", audit_id="audit-1")["report"]
        audit.validate_report(report)
        saved = [row["body"] for row in self.records("audit_answer")]
        self.assertEqual([row["expenses"] for row in saved], [[cost], []])
        direct = audit.audit_report(
            make_audit_plan(), self.judgments(), drawn["draw"], [row["answer"] for row in saved],
            [cost])["report"]
        self.assertEqual(report, direct)

    def judgments(self) -> list[Json]:
        return [{**{name: row["body"]["decision"][name] for name in (
            "event_id", "input_revision", "finding_id", "depth", "reason")}, "revision": 1,
            "reviewer": row["body"]["reviewer"], "facts_digest": row["body"]["facts_digest"],
            "recorded_at": row["recorded_at"]} for row in self.records("review_decision")]

    def test_answer_before_the_draw_is_refused(self) -> None:
        self.done("freeze_audit", plan=make_audit_plan())
        answer = {"schema_version": 1, "kind": "audit_reassessment", "case": 1,
                  "packet_digest": sha("packet"), "reviewer": worker("auditor"),
                  "depth": {"value": 2, "reason": None}, "confirmation_digest": None}
        self.refused("record_audit", "draw_missing", audit_id="audit-1", answer=answer)

    def test_auditor_never_confirms_the_own_answer(self) -> None:
        drawn = self.judged()
        self.policy["escalation"]["owner"] = "auditor"
        self.refused("record_audit", "authority_missing", audit_id="audit-1",
                     answer=self.answer(drawn), confirmed_by="auditor")

    def test_critical_answer_is_escalated_at_once(self) -> None:
        drawn = self.judged()
        answer = self.do("record_audit", audit_id="audit-1", answer=self.answer(drawn, depth=5),
                         confirmed_by="owner-1")
        self.assertEqual([row["reason"] for row in answer["escalations"]],
                         ["critical_audit_answer"])

    def test_withdrawn_answer_stays_paid(self) -> None:
        drawn = self.judged()
        cost = {**expense("audit-cost-1", 1), "case": 1}
        given = self.answer(drawn)
        self.done("record_audit", audit_id="audit-1", answer=given, expenses=[cost],
                  confirmed_by="owner-1")
        self.done("record_audit", audit_id="audit-1", withdrawn=content_id(given),
                  confirmed_by="owner-1")
        report = self.done("audit_report", audit_id="audit-1")["report"]
        direct = audit.audit_report(make_audit_plan(), self.judgments(), drawn["draw"], [],
                                    [cost])["report"]
        self.assertEqual(report, direct)


class RouteTests(ReviewCase):
    def test_equal_notices_give_one_job_and_the_critical_one_comes_first(self) -> None:
        notices = [make_notice(f"notice-{number}") for number in range(100)]
        critical = make_notice("notice-critical", critical="yes", finding_id="finding-2")
        answer = self.do("route", notices=[*notices, critical])
        self.assertEqual([(row["route"], row["finding_id"], row["count"])
                          for row in answer["result"]["routes"]],
                         [("escalation", "finding-2", 1), ("provisional_job", "finding-1", 100)])
        self.assertEqual(self.warnings(answer), [("critical_notice", "finding-2")])
        self.desk = review.Review(lambda: self.policy)
        again = self.unchanged("route", notices=notices)
        self.assertEqual([row for row in again["routes"]
                          if row["route"] == "provisional_job"], [])

    def test_two_required_reviews_stay_separate(self) -> None:
        duties = [make_notice(f"notice-{name}", duty={
            "kind": sorted(triage.DUTY_KINDS)[0], "duty_id": name}) for name in ("one", "two")]
        expected = triage.route_notices(duties, [])["routes"]
        self.assertEqual(self.done("route", notices=duties)["routes"], expected)
        self.assertEqual(len(expected), 2)
        self.desk = review.Review(lambda: self.policy)
        self.assertEqual(self.unchanged("route", notices=duties)["routes"], expected)

    def test_malformed_notice_does_not_hold_back_the_others(self) -> None:
        answer = self.do("route", notices=[
            {"kind": MARK}, make_notice(critical="yes"), make_notice("n", project_id="other")])
        self.assertEqual((answer["status"], self.warnings(answer)),
                         ("done", [("critical_notice", "finding-1")]))
        self.assertEqual(answer["result"]["refused"], [
            {"index": 0, "reason": "notice_invalid"}, {"index": 2, "reason": "project_differs"}])

    def test_changed_notice_under_a_known_name_is_refused(self) -> None:
        self.done("route", notices=[make_notice()])
        found = self.unchanged("route", notices=[make_notice(evidence_revision=2)])
        self.assertEqual(found["refused"], [{"index": 0, "reason": "notice_conflict"}])

    def test_critical_notice_is_escalated_without_a_journal(self) -> None:
        shutil.rmtree(self.base / "journal")
        answer = self.do("route", notices=[make_notice(critical="yes")])
        self.assertEqual((answer["status"], self.warnings(answer)),
                         ("inconclusive", [("critical_notice", "finding-1")]))


class RecordTests(ReviewCase):
    def test_table_names_every_operation_and_its_records(self) -> None:
        self.assertEqual(set(review.OPERATIONS), OPERATIONS)
        for name in OPERATIONS:
            self.assertTrue(callable(getattr(review.Review, name)))

    def test_whole_review_is_one_chain_of_the_named_kinds(self) -> None:
        self.at_stage("settled")
        self.conclude()
        kinds = [row["record_kind"] for row in self.records()]
        self.assertEqual(kinds, [
            "review_cohort", "review_input", "critic_seal", "review_disclosure",
            "review_hypothesis", "trial_budget", "trial_reservation", "trial_start",
            "trial_settlement", "trial_recomputation", "review_decision"])
        self.assertLessEqual(set(kinds), {kind for row in review.OPERATIONS.values()
                                          for kind in row})
        numbers = [row["sequence"] for row in self.records()]
        self.assertEqual(numbers, list(range(1, len(kinds) + 1)))
        self.assertEqual(self.done("status")["records"], len(kinds))
        self.assertNotIn('"token"', json.dumps(self.records()))
        policy = {"policy_id": "policy-1", "revision": 1, "digest": content_id(self.policy)}
        for row in self.records():
            self.assertEqual(row["body"]["policy"], policy)

    def test_expected_head(self) -> None:
        self.done("record_cohort", expected_head=None, cohort=make_cohort())
        head = self.head()
        self.assertEqual(self.do("status")["head"], {"value": head, "reason": None})
        self.unchanged("record_cohort", expected_head=None, cohort=make_cohort())
        for wrong in (None, sha("other head")):
            self.refused("intake", "stale_head", expected_head=wrong, **self.intake_parts())
        self.done("intake", expected_head=head, **self.intake_parts())

    def test_head_of_an_empty_journal_is_no_missing_head(self) -> None:
        self.assertEqual(self.do("status")["head"], unknown("journal_empty"))
        shutil.rmtree(self.base / "journal")
        self.assertEqual(self.do("status")["head"], unknown("journal_unavailable"))

    def test_interrupted_call_continues_with_the_same_head(self) -> None:
        self.at_stage("proposed")
        trial, head = self.trial_parts(), self.head()
        real, calls = retro_journal.Journal.append, []

        def failing(journal: Any, *arguments: Any, **options: Any) -> Json:
            calls.append(arguments)
            if len(calls) == 2:
                return {"status": "journal_unavailable"}
            return real(journal, *arguments, **options)

        with mock.patch.object(retro_journal.Journal, "append", failing):
            answer = self.do("reserve_trial", expected_head=head, **trial)
        self.assertEqual((answer["status"], answer["head"]),
                         ("inconclusive", unknown("journal_unavailable")))
        self.assertEqual(self.records()[-1]["record_kind"], "trial_budget")
        self.done("reserve_trial", expected_head=head, **trial)
        self.assertEqual(len(self.records("trial_budget")), 1)
        self.assertEqual(len(self.records("trial_reservation")), 1)

    def test_faster_writer_makes_the_guards_run_again(self) -> None:
        self.at_stage("cohort")
        real, other = retro_journal.Journal.append, []

        def slow(journal: Any, *arguments: Any, **options: Any) -> Json:
            if not other:
                other.append(True)
                with mock.patch.object(retro_journal.Journal, "append", real):
                    review.Review(lambda: self.policy).freeze_audit(
                        now=later(self.minute), plan=make_audit_plan())
            return real(journal, *arguments, **options)

        with mock.patch.object(retro_journal.Journal, "append", slow):
            self.done("intake", **self.intake_parts())
        self.assertEqual([row["record_kind"] for row in self.records()],
                         ["review_cohort", "audit_plan", "review_input"])

    def test_two_equal_calls_that_race_leave_one_record(self) -> None:
        self.at_stage("cohort")
        cases = {"intake": self.intake_parts(), "route": {"notices": [make_notice()]}}
        for operation, parts in cases.items():
            real, other = retro_journal.Journal.append, []

            def slow(journal: Any, *arguments: Any, **options: Any) -> Json:
                if not other:
                    with mock.patch.object(retro_journal.Journal, "append", real):
                        other.append(True)
                        other.append(getattr(review.Review(lambda: self.policy), operation)(
                            now=later(self.minute), **parts))
                return real(journal, *arguments, **options)

            before = len(self.records())
            with self.subTest(operation), \
                    mock.patch.object(retro_journal.Journal, "append", slow):
                answer = self.do(operation, **parts)
                self.assertEqual((other[1]["status"], answer["status"]), ("done", "unchanged"))
                self.assertEqual(len(self.records()), before + 1)

    def test_two_different_calls_that_race_leave_the_loser_as_a_conflict(self) -> None:
        self.at_stage("taken")
        real, other = retro_journal.Journal.append, []

        def slow(journal: Any, *arguments: Any, **options: Any) -> Json:
            if not other:
                other.append(True)
                with mock.patch.object(retro_journal.Journal, "append", real):
                    review.Review(lambda: self.policy).seal(
                        now=later(self.minute), **self.key(),
                        seal=make_seal(self.kept["packet_digest"]))
            return real(journal, *arguments, **options)

        with mock.patch.object(retro_journal.Journal, "append", slow):
            answer = self.do("seal", **self.key(), seal=make_seal(
                self.kept["packet_digest"], critic=worker("critic-2")))
        self.assertEqual((answer["status"], answer["reasons"]), ("conflict", ["seal_exists"]))
        self.assertEqual(len(self.records("critic_seal")), 1)

    def test_clock_before_the_journal_is_refused(self) -> None:
        self.at_stage("cohort")
        answer = self.do("freeze_audit", now=later(0), plan=make_audit_plan())
        self.assertEqual((answer["status"], answer["reasons"]), ("refused", ["clock_earlier"]))

    def test_owner_confirms_the_saved_record_of_a_closed_key(self) -> None:
        self.at_stage("taken")
        self.do("intake", **{**self.kept["intake"], "observations": [observation(value="7")]})
        [conflict] = self.done("status")["conflicts"]
        parts = {**conflict, "evidence_digest": sha("ruling")}
        for name in ("coordinator", "critic", "author"):
            self.refused("reconcile", "authority_missing", reconciled_by=name, **parts)
        self.refused("reconcile", "conflict_unknown", reconciled_by="owner-1",
                     **{**parts, "offered_digest": sha("other")})
        self.done("reconcile", reconciled_by="owner-1", **parts)
        self.unchanged("reconcile", reconciled_by="owner-1", **parts)
        self.assertEqual(self.done("status")["conflicts"], [])
        self.done("seal", **self.key(), seal=make_seal(self.kept["packet_digest"]))

    def test_log_store_is_never_used_as_a_journal(self) -> None:
        self.at_stage("taken")
        with mock.patch.dict("os.environ", {"ORCHESTRAIL_LOG_ROOT": str(self.base)}):
            answer = self.do("status")
        self.assertEqual((answer["status"], answer["reasons"]),
                         ("inconclusive", ["journal_unavailable"]))

    def test_damaged_journal_is_reported(self) -> None:
        self.at_stage("taken")
        for path in sorted((self.base / "journal").rglob("*")):
            if path.is_file() and path.stat().st_size > 100:
                path.write_bytes(path.read_bytes()[:-20] + b"x" * 20)
        answer = self.do("status")
        self.assertEqual(answer["status"], "inconclusive")
        self.assertIn("journal_damaged", answer["reasons"])
        self.assertEqual(answer["head"], unknown("journal_damaged"))


class InputTests(ReviewCase):
    def every_call(self) -> dict[str, tuple[str, Callable[[], Json]]]:
        """Return each operation with the stage before it and its valid parts."""
        return {
            "record_cohort": ("empty", lambda: {"cohort": make_cohort()}),
            "intake": ("cohort", self.intake_parts),
            "route": ("empty", lambda: {"notices": [make_notice()]}),
            "seal": ("taken", lambda: {**self.key(),
                                       "seal": make_seal(self.kept["packet_digest"])}),
            "disclose": ("sealed", lambda: {**self.key(), "draft": DRAFT}),
            "propose": ("disclosed", lambda: {
                **self.key("finding-1"), "hypothesis": make_hypothesis(self.kept["seal"])}),
            "rebut": ("disclosed", lambda: {**self.key(), "rebuttal": {
                "schema_version": 1, "kind": "review_rebuttal", "text": "No.",
                "seal_digest": content_id(self.kept["seal"]), "evidence_digests": [sha("x")]}}),
            "reserve_trial": ("proposed", self.trial_parts),
            "start_trial": ("reserved", lambda: self.start_parts(self.kept["trial"])),
            "release_trial": ("reserved", lambda: {
                "trial_id": trial_name(self.kept["trial"]["plan"]), "proof_digest": sha("proof"),
                "reason": "It never started."}),
            "settle_trial": ("started", lambda: self.settlement_parts(self.kept["trial"])),
            "import_trials": ("empty", lambda: {"rows": [foreign_row("a")],
                                                "origin": "register-a"}),
            "reconcile_trial": ("settled", lambda: {
                "trial_id": trial_name(self.kept["trial"]["plan"]), "row_digest": sha("x"),
                "evidence_digest": sha("ruling")}),
            "conclude": ("settled", lambda: {
                **self.key("finding-1"), "cause": "unknown", "remedy": False,
                "across_projects": False, "used_inputs": [sha("used")], "duration_ms": 5,
                "without_critic": False}),
            "summarize": ("disclosed", lambda: {
                "scope_id": "scope-1", "inventory": ["task-9"], "managed": False,
                "acceptance": {"state": "accepted", "evidence_digest": sha("acceptance")},
                "receipts": []}),
            "draw_audit": ("empty", lambda: {"audit_id": "audit-1", "reviewer": None}),
            "audit_report": ("empty", lambda: {"audit_id": "audit-1"}),
            "record_audit": ("empty", lambda: {
                "audit_id": "audit-1", "withdrawn": sha("x"), "answer": None, "expenses": [],
                "confirmed_by": "owner-1"}),
            "reconcile": ("empty", lambda: {
                "record_kind": "review_input", "key": "event-1", "offered_digest": sha("x"),
                "evidence_digest": sha("ruling"), "reconciled_by": "owner-1"}),
            "freeze_audit": ("empty", lambda: {"plan": make_audit_plan()}),
            "decision": ("settled", self.key)}

    def test_malformed_parts_are_answered_and_never_written_or_repeated(self) -> None:
        for operation, (stage, parts) in self.every_call().items():
            self.at_stage(stage)
            valid, before = parts(), self.records()
            for name, value in itertools.product(valid, JUNK):
                if (operation, name) == ("reserve_trial", "grant") and value is None:
                    continue
                if name == "cohort_digest" and value is None:
                    continue
                if name == "draft_digest" and value is None:
                    continue
                if name in OPTIONAL and (value is None or value == [] or value is True):
                    continue
                if name == "duration_ms" and value == 0:
                    continue
                if name == "notices" and isinstance(value, list):
                    continue  # Every malformed notice is refused for itself.
                with self.subTest(operation=operation, name=name, value=repr(value)[:30]):
                    answer = self.do(operation, **{**valid, name: value})
                    self.assertIn(answer["status"], ("invalid", "refused", "inconclusive"),
                                  answer)
                    self.assertNotIn(MARK, repr(answer))
                    self.assertEqual(self.records(), before)

    def test_malformed_values_inside_the_parts_never_raise_or_leak(self) -> None:
        for operation, (stage, parts) in self.every_call().items():
            self.at_stage(stage)
            valid, before = parts(), self.records()
            for path in itertools.islice(paths_of(valid), 60):
                for value in ([[MARK]], 7.5, MARK + "\ud800"):
                    with self.subTest(operation=operation, path=path, value=repr(value)):
                        answer = self.do(operation, **with_value(valid, path, value))
                        self.assertNotIn(MARK, repr(answer["reasons"]))
                        if answer["status"] in ("done", "conflict"):
                            self.at_stage(stage)
                        else:
                            self.assertEqual(self.records(), before)

    def test_malformed_time_and_head_are_invalid(self) -> None:
        for value in JUNK:
            with self.subTest(repr(value)[:30]):
                self.assertEqual(self.do("status", now=value)["status"], "invalid")
                if value is not None:
                    self.assertEqual(self.do("status", expected_head=value)["status"], "invalid")

    def test_parts_stay_unchanged_and_share_nothing_with_the_answer(self) -> None:
        for operation, (stage, parts) in self.every_call().items():
            with self.subTest(operation):
                self.at_stage(stage)
                given = parts()
                saved = copy.deepcopy(given)
                answer = self.do(operation, **given)
                self.assertEqual(given, saved)
                shared = {id(item) for item in nested_values(list(given.values()))}
                shared |= {id(item) for item in nested_values(self.policy)}
                self.assertTrue(shared.isdisjoint(id(item) for item in nested_values(answer)))

    def test_nothing_opens_a_connection(self) -> None:
        def refuse(*arguments: Any, **options: Any) -> None:
            raise AssertionError("a connection was opened")

        self.at_stage("settled")
        with mock.patch.object(socket, "socket", refuse), \
                mock.patch.object(socket, "create_connection", refuse):
            self.conclude()
            self.done("scan")

    def test_disabled_review_changes_no_input_and_no_cost(self) -> None:
        def folder_digest() -> list[tuple[str, str]]:
            return [(path.name, content_id(path.read_bytes().hex()))
                    for path in sorted((self.base / "registry").rglob("*"))
                    if path.is_file() and path.name != "lock"]

        before = folder_digest()
        self.policy["enabled"] = False
        self.refused("intake", "policy_disabled", **self.intake_parts(cohort_digest=None))
        self.policy["enabled"] = True
        self.done("intake", **self.intake_parts(cohort_digest=None))
        self.assertEqual(folder_digest(), before)

    def test_cost_of_the_review_counts_against_the_enabled_arm(self) -> None:
        def lower(review_cost: int) -> str:
            request = series.make_request(
                series.make_plan("single_factor", 2),
                lambda row: 9 - (0 if row["arm_id"] == "arm-a" else 4 - review_cost))
            return review.recompute(request, accept)["verdict"]

        self.assertEqual((lower(0), lower(8)), ("confirmed", "rejected"))



class RepeatTests(ReviewCase):
    """A repeated call answers only for the state that its first run has seen."""

    def test_repeat_with_a_head_before_a_foreign_record_is_stale(self) -> None:
        self.at_stage("cohort")
        self.done("route", notices=[make_notice()])
        self.refused("record_cohort", "stale_head", expected_head=None, cohort=make_cohort())
        self.unchanged("record_cohort", cohort=make_cohort())

    def test_repeated_reservation_or_start_with_a_changed_closure_is_inconclusive(self) -> None:
        for stage, operation in (("reserved", "reserve_trial"), ("started", "start_trial")):
            with self.subTest(operation):
                trial = self.at_stage(stage)["trial"]
                parts = trial if stage == "reserved" else self.start_parts(trial)
                self.register(proof(corrections=(closures.correction("defect"),)))
                self.silent(operation, "inconclusive", "inputs_changed", **parts)

    def test_repeated_reservation_with_another_role_is_inconclusive(self) -> None:
        trial = self.at_stage("reserved")["trial"]
        self.silent("reserve_trial", "inconclusive", "inputs_changed",
                    **{**trial, "role": "replication"})

    def test_debt_without_evidence_is_not_shown_as_accepted(self) -> None:
        self.at_stage("started")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], amount=8))
        self.policy["trial_budget"] = make_budget(revision=2, accepted_debts=[{
            "trial_id": trial_name(self.kept["trial"]["plan"]), "debt": money(3),
            "evidence_digest": None}])
        self.assertEqual([row["accepted"] for row in self.done("status")["debts"]], [False])


class VerdictTests(ReviewCase):
    def verdict(self, costs: Callable[[Json], Any], **changes: Any) -> Json:
        plan = series.make_plan("single_factor", 2)
        return review.recompute(series.make_request(plan, costs, **changes), accept)

    def test_saving_of_only_some_blocks_is_undecided(self) -> None:
        found = self.verdict(lambda row: 9 if row["arm_id"] == "arm-a"
                             else 4 if series.block_number(row) == 1 else 12)
        self.assertEqual(found["verdict"], "undecided")

    def test_saving_with_another_reason_against_it_is_undecided(self) -> None:
        found = self.verdict(lambda row: 9 if row["arm_id"] == "arm-a" else 5, investment="1000")
        self.assertEqual(found["verdict"], "undecided")
        self.assertFalse({"stage_not_confirmatory", "recomputation_absent"}.issuperset(
            found["reasons"]))


class LossTests(ReviewCase):
    """What a settled result says about a loss of the candidate is never lost again."""

    LOSS = [("candidate_loss_stated", "finding-1")]

    def harmed(self, name: str = "1", safeguard: str = "safeguard-1") -> Json:
        return series.with_harm(make_request(name), {"arm-c": (1, 2)}, safeguard)

    def changed(self, revision: int = 2) -> Json:
        """Return a later revision of the hypothesis with another forecast."""
        return {**self.kept["hypothesis"], "revision": revision, "forecast": "The cost halves."}

    def settle(self, request: Json | None = None, **changes: Any) -> Json:
        parts = self.settlement_parts(self.kept["trial"], request=request or self.harmed(),
                                      **changes)
        return self.do("settle_trial", **parts)

    def scope(self, **changes: Any) -> Json:
        return {"scope_id": "scope-1", "inventory": ["task-1"], "managed": False,
                "acceptance": {"state": "accepted", "evidence_digest": sha("acceptance")},
                "receipts": [], **changes}

    def test_loss_is_warned_at_the_settlement_whatever_has_happened_since(self) -> None:
        cases = {
            "nothing": lambda: None,
            "other hypothesis": lambda: self.done("propose", **self.key("finding-1"),
                                                  hypothesis=self.changed()),
            "later input": self.next_input, "decided": self.conclude,
            "unresolved": lambda: self.done(
                "settle_trial", trial_id=trial_name(self.kept["trial"]["plan"]),
                outcome="unresolved", reason="lost")}
        for name, happens in cases.items():
            with self.subTest(name):
                self.at_stage("started")
                happens()
                answer = self.settle()
                self.assertEqual((answer["status"], self.warnings(answer)), ("done", self.LOSS))
                [warning] = answer["escalations"]
                self.assertEqual((warning["event_id"], warning["detail"]["losses"]),
                                 (event_name(), answer["result"]["losses"]))

    def test_loss_of_an_incomplete_result_is_warned_twice_and_blocks_a_success(self) -> None:
        def outcomes(change: Callable[[list[Json]], None]) -> Json:
            self.at_stage("started")
            rows = self.settlement_parts(self.kept["trial"])["experiment"]["value"]["outcomes"]
            change(rows)
            return {"outcomes": rows}

        for name, changes in {
                "no command": {"commands": []}, "other operator": {"operator": "operator-9"},
                "other sample": {"sample": ["task-a"]}, "other report": {
                    "reported_digest": sha("a better report")},
                "unknown outcome": outcomes(lambda rows: rows[0].update(
                    value=None, reason="not_observed")),
                "missing outcome": outcomes(lambda rows: rows.clear())}.items():
            with self.subTest(name):
                self.at_stage("started")
                answer = self.settle(**changes)
                self.assertEqual((answer["status"], self.warnings(answer)), ("done", self.LOSS))
                answer = self.do("conclude", **self.key("finding-1"))
                self.assertEqual(self.warnings(answer), self.LOSS)
                decision = answer["result"]["decision"]
                self.assertEqual(decision["status"], "missing_data")
                self.assertIn("candidate_loss_stated", decision["gaps"])

    def test_loss_is_warned_although_the_settlement_is_refused(self) -> None:
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"], request=self.harmed())
        experiment = parts["experiment"]["value"]
        for status, changes in {
                "refused": {"evidence_digest": None},
                "invalid": {"experiment": known({**experiment, "extra": 1})}}.items():
            with self.subTest(status):
                before = self.records()
                answer = self.do("settle_trial", **{**parts, **changes})
                self.assertEqual((answer["status"], self.warnings(answer)), (status, self.LOSS))
                self.assertEqual(self.records(), before)
        shutil.rmtree(self.base / "journal")
        answer = self.do("settle_trial", **parts)
        self.assertEqual((answer["status"], self.warnings(answer)),
                         ("inconclusive", [("candidate_loss_stated", None)]))

    def test_readable_loss_of_a_broken_request_is_warned_and_the_rest_is_a_gap(self) -> None:
        def without_exposure() -> Json:
            return {name: value for name, value in self.harmed().items() if name != "exposure"}

        def with_failure() -> Json:
            request = make_request()
            row = next(row for row in series.planned_rows(request) if row["arm_id"] == "arm-c")
            request["outcomes"]["critical_failures"] = [
                {"event_id": "failure-1", "assignment_id": row["assignment_id"]}]
            return {**request, "extra": 1}

        control = series.with_harm(make_request(), {"arm-a": (1, 2)}, "safeguard-1")
        for name, request, warnings in (
                ("event", without_exposure(), self.LOSS),
                ("no ledger", {**self.harmed(), "ledger_input": None}, self.LOSS),
                ("failure", with_failure(), self.LOSS),
                ("control", {**control, "extra": 1}, []), ("nothing", {"plan": 1}, [])):
            with self.subTest(name):
                self.at_stage("started")
                parts = self.settlement_parts(self.kept["trial"])
                parts["experiment"]["value"]["request"] = request
                answer = self.do("settle_trial", **parts)
                self.assertEqual((answer["status"], self.warnings(answer)), ("done", warnings))
                self.assertEqual(answer["result"]["gaps"], ["losses_incomplete"])
                answer = self.do("conclude", **self.key("finding-1"))
                self.assertEqual(self.warnings(answer), warnings)
                self.assertIn("losses_incomplete", answer["result"]["decision"]["gaps"])

    def test_loss_of_a_replaced_result_stays_stated(self) -> None:
        self.at_stage("started")
        self.settle()
        self.conclude()
        name = trial_name(self.kept["trial"]["plan"])
        other = {**self.rows()[name], "outcome_digest": sha("another outcome")}
        self.do("import_trials", rows=[other], origin="register-b")
        self.done("reconcile_trial", trial_id=name, row_digest=trials.row_digest(other),
                  evidence_digest=sha("ruling"))
        answer = self.do("status")
        self.assertEqual(self.warnings(answer), self.LOSS)
        [row] = answer["result"]["undecided_results"]
        self.assertEqual(row["gaps"], ["losses_unread"])
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual(self.warnings(answer), self.LOSS)
        self.assertIn("candidate_loss_stated", answer["result"]["decision"]["gaps"])
        self.assertEqual(self.done("status")["undecided_results"], [])

    def test_loss_is_warned_although_the_economic_part_is_missing(self) -> None:
        self.at_stage("started")
        self.settle()
        with mock.patch.dict(sys.modules, {"economics_view": None}):
            answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual((answer["status"], answer["reasons"], self.warnings(answer)),
                         ("inconclusive", ["module_unavailable"], self.LOSS))

    def test_lost_result_is_never_no_loss(self) -> None:
        self.at_stage("started")
        found = self.done("settle_trial", **{
            **self.settlement_parts(self.kept["trial"]), "experiment": unknown("result_lost"),
            "reason": "result_lost"})
        self.assertEqual((found["losses"], found["gaps"]), ([], ["losses_unread"]))
        self.assertIn("losses_unread", self.conclude()["decision"]["gaps"])

    def test_every_harm_of_the_candidate_is_a_stated_loss(self) -> None:
        for change in ({"elapsed_ms": 100000}, {"unscheduled_help": 4},
                       {"confirmed_regressions": 3}):
            with self.subTest(change):
                self.at_stage("started")
                self.assertEqual(self.warnings(self.settle(self.with_rows(**change))), self.LOSS)
        self.at_stage("started")
        self.assertEqual(self.warnings(self.settle(self.harmed(safeguard="safeguard-2"))),
                         self.LOSS)

    @staticmethod
    def with_rows(**changes: Any) -> Json:
        request = make_request()
        for row in request["outcomes"]["rows"]:
            if row["arm_id"] == "arm-c":
                row |= {name: known(value) for name, value in changes.items()}
        return request

    def test_unknown_harm_is_a_gap(self) -> None:
        self.at_stage("started")
        request = series.with_harm(make_request(), {"arm-c": (1,)}, "safeguard-1",
                                   unknown("lost"))
        answer = self.settle(request)
        self.assertEqual((self.warnings(answer), answer["result"]["gaps"]),
                         ([], ["harm_unknown"]))
        self.at_stage("started")
        answer = self.settle(series.with_harm(make_request(), {"arm-a": (1,)}, "safeguard-1",
                                              unknown("lost")))
        self.assertEqual((self.warnings(answer), answer["result"]["gaps"]), ([], []))

    def test_trial_that_ends_after_the_decision_opens_its_finding_again(self) -> None:
        self.at_stage("started")
        self.assertEqual(self.conclude()["decision"]["status"], "unresolved_investigation")
        self.settle()
        event = {"event_id": event_name(), "finding_ids": ["finding-1"]}
        for operation, parts in (("status", {}), ("scan", {}), ("summarize", self.scope())):
            with self.subTest(operation):
                answer = self.do(operation, **parts)
                self.assertEqual((answer["status"], self.warnings(answer)), ("done", self.LOSS))
                [row] = answer["result"]["undecided_results"]
                self.assertEqual((row["finding_id"], row["trial_id"], row["gap"]), (
                    "finding-1", trial_name(self.kept["trial"]["plan"]), "result_not_decided"))
                self.assertTrue(row["losses"])
        self.assertEqual(self.done("status")["undecided"], [event])
        self.assertIn(("task-1", ["finding-1"]), [
            (row["task_id"], row["undecided"]) for row in self.done("scan")["closures"]])
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")
        found = self.done("status")
        self.assertEqual((found["undecided"], found["undecided_results"]), ([], []))

    def test_later_loss_never_leaves_a_success_in_the_summary(self) -> None:
        self.at_stage("started")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        trial = self.trial_parts("2", self.changed(), "second task")
        trial["authorization_digest"] = sha("authority 2")
        self.run_trial(trial, self.settlement_parts(trial, "2"))
        first = self.conclude()
        self.assertEqual(first["decision"]["status"], "conditional_success")
        self.assertLessEqual({"other_trial_open", "holdout_unknown"},
                             set(first["decision"]["gaps"]))
        self.assertNotIn("losses_unread", first["decision"]["gaps"])
        self.done("summarize", **self.scope())
        self.settle()
        answer = self.do("summarize", **self.scope(scope_id="scope-2"))
        self.assertEqual((answer["status"], answer["reasons"], self.warnings(answer)),
                         ("refused", ["candidate_loss_stated"], self.LOSS))
        self.assertEqual([row["task_id"] for row in answer["result"]["withheld"]], ["task-1"])

        self.done("propose", **self.key("finding-1"), hypothesis=self.changed(3))
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual(self.warnings(answer), self.LOSS)
        self.assertEqual(answer["result"]["decision"]["status"], "missing_data")
        [other] = answer["result"]["other_trials"]
        self.assertEqual((other["trial_id"], other["state"], bool(other["stated_losses"])),
                         (trial_name(self.kept["trial"]["plan"]), "settled", True))
        self.done("summarize", **self.scope(scope_id="scope-2"))

    def test_loss_under_another_hypothesis_or_input_is_named_and_warned_again(self) -> None:
        for name in ("hypothesis", "input"):
            with self.subTest(name):
                self.at_stage("started")
                self.settle()
                if name == "hypothesis":
                    self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
                    key = self.key("finding-1")
                else:
                    self.next_input()
                    key = self.key("finding-1", revision=2)
                answer = self.do("conclude", **key)
                self.assertEqual(self.warnings(answer), self.LOSS)
                [other] = answer["result"]["other_trials"]
                self.assertTrue(other["stated_losses"])
                decision = answer["result"]["decision"]
                self.assertIn("candidate_loss_stated", decision["gaps"])
                self.assertIn("trial-cost-1", decision["expense_ids"])
                self.assertEqual(self.done("status")["undecided_results"], [])

    def test_loss_of_another_candidate_is_named_but_blocks_no_success(self) -> None:
        self.at_stage("started")
        request = self.harmed()
        plan = copy.deepcopy(request["plan"])
        next(arm for arm in plan["arms"] if arm["arm_id"] == "arm-c")["release_digest"] = sha(
            "the first remedy")
        self.settle(series.with_harm(series.make_request(plan), {"arm-c": (1, 2)}, "safeguard-1"))
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        trial = self.trial_parts("2", self.changed(), "second task",
                                 authorization_digest=sha("authority 2"))
        self.run_trial(trial, self.settlement_parts(trial, "2"))
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual(self.warnings(answer), self.LOSS)
        decision = answer["result"]["decision"]
        self.assertEqual(decision["status"], "conditional_success", decision["gaps"])
        self.assertIn("candidate_loss_stated", decision["gaps"])

    def test_result_without_a_loss_holds_back_no_summary(self) -> None:
        self.at_stage("started")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        trial = self.trial_parts("own", self.changed(), "second task")
        self.run_trial(trial, self.settlement_parts(trial, "own"))
        self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"]))
        found = self.done("summarize", **self.scope())
        self.assertEqual([row["losses"] for row in found["undecided_results"]], [[]])
        self.assertEqual(self.do("conclude", **self.key("finding-1"))["reasons"],
                         ["inputs_changed"])

    def test_lost_result_of_another_hypothesis_changes_the_decision_and_is_a_gap(self) -> None:
        self.at_stage("started")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.conclude()
        self.done("settle_trial", **{
            **self.settlement_parts(self.kept["trial"]), "experiment": unknown("result_lost"),
            "reason": "result_lost"})
        self.assertEqual(self.do("conclude", **self.key("finding-1"))["reasons"],
                         ["inputs_changed"])
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed(3))
        self.assertIn("losses_unread", self.conclude()["decision"]["gaps"])

    def test_result_that_arrives_after_the_decision_opens_the_finding_again(self) -> None:
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"], request=self.harmed())
        settled = trials.settle_trial(self.done("export_trials")["rows"], reason=None, **{
            name: value for name, value in parts.items() if name != "outcome"})["row"]
        self.do("import_trials", rows=[settled], origin="register-b")
        self.done("reconcile_trial", trial_id=settled["trial_id"],
                  row_digest=trials.row_digest(settled), evidence_digest=sha("ruling"))
        self.assertIn("losses_unread", self.conclude()["decision"]["gaps"])
        self.assertEqual(self.done("status")["undecided"], [])
        self.assertEqual(self.warnings(self.do("settle_trial", **parts)), self.LOSS)
        self.assertEqual(len(self.done("status")["undecided"]), 1)

    def test_ended_trial_of_a_vanished_finding_stays_listed(self) -> None:
        self.at_stage("started")
        self.next_input(observation("finding-2"))
        self.conclude("finding-2", input_revision=2)
        self.assertEqual(self.done("status")["undecided"], [])
        self.settle()
        self.assertEqual(self.done("status")["undecided"],
                         [{"event_id": event_name(), "finding_ids": ["finding-1"]}])


class ClaimTests(LossTests):
    """A trial supports only the claim, the project and the plan that its evidence shows."""

    # The tests of the base class run once.
    locals().update({name: None for name in vars(LossTests) if name.startswith("test_")})

    def two_trials(self, **changes: Any) -> Json:
        """Run a replication in another project after the original and decide both."""
        second = self.trial_parts("2", **{
            "task": "fresh task", "role": "replication", "project_id": "project-2",
            "authorization_digest": sha("authority 2"), **changes})
        self.run_trial(second, self.settlement_parts(second, "2"))
        return self.conclude(across_projects=True)["decision"]

    def test_project_of_a_claim_comes_from_the_evidence(self) -> None:
        self.at_stage("proposed")
        first = self.trial_parts(authorization_digest=AUTHORITY)
        self.run_trial(first, self.settlement_parts(first))
        saved = read_tree(self.base)
        self.assertEqual(self.two_trials()["status"], "supported_candidate")
        for reason, changes in {
                "project_differs": {"project_id": "project-77"},
                "authorization_differs": {"authorization_digest": sha("z")},
                "authorization_missing": {"authorization_digest": None}}.items():
            with self.subTest(reason):
                write_tree(self.base, saved)
                decision = self.two_trials(**changes)
                self.assertEqual(decision["status"], "conditional_success")
                self.assertIn(reason, decision["gaps"])
                facts = self.records("review_decision")[-1]["body"]["conclusion"]["facts"]
                self.assertEqual({row["project_id"] for row in facts["trials"]},
                                 {PROJECT, "project-2"})

    def test_original_without_its_authorization_supports_no_general_claim(self) -> None:
        self.at_stage("settled")
        trial = self.trial_parts("2", task="fresh task", role="replication",
                                 project_id="project-2", authorization_digest=sha("authority 2"))
        self.run_trial(trial, self.settlement_parts(trial, "2"))
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "conditional_success")
        self.assertIn("authorization_missing", decision["gaps"])

    def test_foreign_request_without_authorization_is_no_result(self) -> None:
        self.at_stage("proposed")
        trial = self.trial_parts("2")
        self.run_trial(trial, self.settlement_parts(trial, "2"))
        found = self.conclude()
        [result] = [row["result"] for row in found["conclusion"]["facts"]["trials"]]
        self.assertEqual((result["complete"], result["verdict"], result["reasons"]),
                         (False, "undecided", ["authorization_missing"]))
        self.assertEqual(found["decision"]["status"], "missing_data")

    def test_holdout_of_another_hypothesis_is_used(self) -> None:
        def run(name: str, amount: str, hypothesis: Json, role: str = "replication") -> None:
            trial = self.trial_parts(name, hypothesis, f"task {amount}", role=role,
                                     project_id=f"project-{name}",
                                     authorization_digest=sha(f"authority {name}"))
            self.run_trial(trial, self.settlement_parts(trial, amount,
                                                        request=make_request(name)))

        self.at_stage("proposed")
        run("3", "31", self.kept["hypothesis"])
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        run("2", "2", self.changed(), "original")
        saved = read_tree(self.base)
        for name, expected in (("3", "conditional_success"), ("4", "replicated_practice")):
            with self.subTest(name):
                write_tree(self.base, saved)
                run(name, f"9{name}", self.changed())
                decision = self.conclude()["decision"]
                self.assertEqual(decision["status"], expected, decision["gaps"])
                self.assertEqual("holdout_used" in decision["gaps"], name == "3")

    def lose_the_first(self, request: Json | None = None) -> None:
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"])
        if request is None:
            parts |= {"experiment": unknown("result_lost"), "reason": "result_lost"}
        else:
            parts = self.settlement_parts(self.kept["trial"], request=request, commands=[])
        self.done("settle_trial", **parts)

    def test_lost_original_is_followed_by_a_new_one_and_keeps_its_cost(self) -> None:
        self.lose_the_first()
        trial = self.trial_parts(task="second task")
        self.run_trial(trial, self.settlement_parts(trial, "1b", request=make_request()))
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "conditional_success", decision["gaps"])
        self.assertEqual(len(decision["trial_ids"]), 2)
        self.assertLessEqual({"trial-cost-1", "trial-cost-1b"}, set(decision["expense_ids"]))
        self.assertLessEqual({"original_repeated", "losses_unread"}, set(decision["gaps"]))

    def test_last_lost_original_names_what_is_missing(self) -> None:
        self.lose_the_first()
        trial = self.trial_parts(task="second task")
        self.run_trial(trial, self.settlement_parts(trial, "1b", request=make_request(),
                                                    commands=[]))
        self.assertIn("commands_missing", self.conclude()["decision"]["gaps"])

    def test_replication_does_not_take_the_place_of_the_original(self) -> None:
        self.at_stage("proposed")
        self.done("reserve_trial", **self.trial_parts(task="second task", role="replication"))
        self.done("reserve_trial", **self.trial_parts())

    def test_loss_of_an_unnamed_candidate_blocks_the_success_of_the_next_original(self) -> None:
        request = self.harmed()
        del request["plan"]["arms"]
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"])
        parts["experiment"]["value"]["request"] = request
        self.assertEqual(self.warnings(self.do("settle_trial", **parts)), self.LOSS)
        trial = self.trial_parts(task="second task")
        self.run_trial(trial, self.settlement_parts(trial, "1b", request=make_request()))
        self.assertEqual(self.conclude()["decision"]["status"], "missing_data")

    def test_loss_of_an_incomplete_original_blocks_the_success_of_the_next_one(self) -> None:
        self.lose_the_first(self.harmed())
        trial = self.trial_parts(task="second task")
        self.run_trial(trial, self.settlement_parts(trial, "1b", request=make_request()))
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual(self.warnings(answer), self.LOSS)
        self.assertEqual(answer["result"]["decision"]["status"], "missing_data")

    def test_second_original_is_refused_while_the_first_can_count(self) -> None:
        for stage in ("reserved", "started", "settled"):
            with self.subTest(stage):
                self.at_stage(stage)
                self.refused("reserve_trial", "original_exists",
                             **self.trial_parts(task="second task"))
                self.assertEqual(len(self.records("trial_reservation")), 1)

    def two_originals(self, request: Json, is_settled: bool = True) -> Json:
        """Bring the first result only after a second original has begun, and decide."""
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"])
        settled = trials.settle_trial(self.done("export_trials")["rows"], reason=None, **{
            name: value for name, value in parts.items() if name != "outcome"})["row"]
        self.do("import_trials", rows=[settled], origin="register-b")
        self.done("reconcile_trial", trial_id=settled["trial_id"],
                  row_digest=trials.row_digest(settled), evidence_digest=sha("ruling"))
        trial = self.trial_parts(task="second task")
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))
        if is_settled:
            self.done("settle_trial", **self.settlement_parts(trial, "1b", request=request))
        self.done("settle_trial", **parts)
        return self.conclude()["decision"]

    def test_two_usable_originals_support_nothing_and_stay_decidable(self) -> None:
        decision = self.two_originals(make_request())
        self.assertEqual(decision["status"], "missing_data")
        self.assertIn("original_not_single", decision["gaps"])
        dearer = series.make_request(series.make_plan("single_factor", 2),
                                     lambda row: 20 if row["arm_id"] == "arm-c" else 9)
        self.assertEqual(self.two_originals(dearer)["status"], "refuted")
        decision = self.two_originals(dearer, is_settled=False)
        self.assertEqual(decision["status"], "unresolved_investigation")

    def test_trial_counts_only_for_the_cohort_and_the_question_of_its_reservation(self) -> None:
        other = make_cohort(revision=2, reference=known("100"), range=known(["99", "101"]))
        for name, seen, changes in (
                ("cohort", observation(), {"cohort_digest": content_id(other)}),
                ("nature", observation(nature="success"), {}),
                ("metric", observation(metric="other_metric"), {}),
                ("inputs", observation(inputs=[sha("another input")]), {})):
            with self.subTest(name):
                self.at_stage("empty")
                for cohort in (make_cohort(), other):
                    self.done("record_cohort", cohort=cohort)
                for stage in STAGES[2:]:
                    getattr(self, f"reach_{stage}")()
                seal = self.next_input(seen, **changes)
                self.done("propose", **self.key("finding-1", revision=2),
                          hypothesis=make_hypothesis(seal))
                found = self.conclude(input_revision=2)
                self.assertEqual(found["decision"]["status"], "missing_data")
                self.assertIn("trial_basis_changed", found["decision"]["gaps"])
                self.assertEqual(len(found["other_trials"]), 1)

    def test_new_value_of_the_same_question_keeps_the_trial(self) -> None:
        self.at_stage("settled")
        seal = self.next_input(observation(value="7"))
        self.done("propose", **self.key("finding-1", revision=2),
                  hypothesis=make_hypothesis(seal))
        self.assertEqual(self.conclude(input_revision=2)["decision"]["status"],
                         "conditional_success")

    def test_result_for_another_plan_than_the_one_in_the_register_confirms_nothing(self) -> None:
        self.at_stage("started")
        trial = self.kept["trial"]
        name = trial_name(trial["plan"])
        other = {**trial["plan"], "tasks": ["task-a", "task-b", "task-c"]}
        copied = {**self.rows()[name], "plan_digest": content_id(other)}
        self.do("import_trials", rows=[copied], origin="register-a")
        self.done("reconcile_trial", trial_id=name, row_digest=trials.row_digest(copied),
                  evidence_digest=sha("ruling"))
        found = self.done("settle_trial", **self.settlement_parts(trial))
        self.assertEqual(found["gaps"], ["plan_differs"])
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "missing_data")
        self.assertIn("plan_differs", decision["gaps"])

    def test_grant_of_the_start_names_the_operator(self) -> None:
        for started, status in (("operator-2", "conditional_success"),
                                ("operator-1", "missing_data")):
            with self.subTest(started):
                self.at_stage("reserved")
                trial = self.kept["trial"]
                self.done("start_trial", trial_id=trial_name(trial["plan"]),
                          grant={**trial["grant"], "operator": started})
                self.done("settle_trial", **self.settlement_parts(trial, operator="operator-2"))
                self.assertEqual(self.conclude()["decision"]["status"], status)

    def test_inputs_of_a_released_trial_are_not_used(self) -> None:
        self.at_stage("reserved")
        name = trial_name(self.kept["trial"]["plan"])
        self.done("release_trial", trial_id=name, proof_digest=sha("proof"), reason="Not run.")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        facts = self.conclude()["conclusion"]["facts"]
        self.assertEqual(facts["used_inputs"], [])


class DisputeTests(LossTests):
    """An open conflict of a trial opens every decision again that rests on this trial."""

    # The tests of the base class run once.
    locals().update({name: None for name in vars(LossTests) if name.startswith("test_")})

    def dispute(self, **changes: Any) -> tuple[Json, Json]:
        """Bring a differing copy of the first trial and return the own row and this copy."""
        mine = self.rows()[trial_name(self.kept["trial"]["plan"])]
        other = {**mine, **(changes or {"outcome_digest": sha("another outcome")})}
        self.assertEqual(self.do("import_trials", rows=[other], origin="register-b")["result"][
            "conflicted"], [mine["trial_id"]])
        return mine, other

    def rule(self, row: Json) -> None:
        self.done("reconcile_trial", trial_id=row["trial_id"], row_digest=trials.row_digest(row),
                  evidence_digest=sha("ruling"))

    def gaps(self) -> list[str]:
        """Return the gaps of the listed trials, which open their finding in every listing."""
        found = self.done("status")
        listed = found["undecided_results"]
        self.assertEqual(found["undecided"], [
            {"event_id": event_name(), "finding_ids": ["finding-1"]}] if listed else [])
        scanned = self.done("scan")
        self.assertEqual(scanned["undecided_results"], listed)
        self.assertEqual([row["undecided"] for row in scanned["closures"]
                          if row["task_id"] == "task-1"], [["finding-1"]] if listed else [])
        return [row["gap"] for row in listed]

    def decide(self, revision: int) -> str:
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": revision})
        return self.conclude()["decision"]["status"]

    def withheld(self, reason: str) -> None:
        answer = self.do("summarize", **self.scope(scope_id="scope-2"))
        self.assertEqual((answer["status"], answer["reasons"]), ("refused", [reason]))
        self.assertEqual([row["task_id"] for row in answer["result"]["withheld"]], ["task-1"])
        self.assertEqual([row["gap"] for row in answer["result"]["undecided_results"]], [reason])

    def test_disputed_success_is_not_counted_until_its_own_result_is_confirmed(self) -> None:
        self.at_stage("settled")
        self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
        first = self.done("summarize", **self.scope(scope_id="scope-2"))
        mine, _ = self.dispute()
        self.assertEqual(self.gaps(), ["trial_conflicted"])
        self.withheld("trial_conflicted")
        self.rule(mine)
        self.assertEqual(self.gaps(), [])
        self.assertEqual(self.do("summarize", **self.scope(scope_id="scope-2"))["result"], first)
        self.assertEqual(len(self.records("review_decision")), 1)

    def test_replaced_evidence_needs_a_new_decision(self) -> None:
        for name, changes, expected in (
                ("outcome", {"outcome_digest": sha("another outcome")}, "missing_data"),
                ("plan", {"plan_digest": sha("another plan")}, "missing_data"),
                ("open again", {"state": "started", "held": money(5), "outcome_digest": None,
                                "expense_ids": []}, "unresolved_investigation")):
            with self.subTest(name):
                self.at_stage("started")
                self.done("settle_trial", **self.settlement_parts(self.kept["trial"], amount=0))
                self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
                _, other = self.dispute(**changes)
                self.rule(other)
                self.assertEqual(self.gaps(), ["result_replaced"])
                self.withheld("result_replaced")
                self.assertEqual(self.decide(2), expected)
                self.assertEqual(self.gaps(), [])
                self.done("summarize", **self.scope(scope_id="scope-2"))

    def test_decision_during_a_conflict_is_followed_by_one_after_it(self) -> None:
        self.at_stage("settled")
        self.conclude()
        mine, _ = self.dispute()
        self.assertEqual(self.decide(2), "unresolved_investigation")
        self.assertEqual(self.gaps(), ["trial_conflicted"])
        self.rule(mine)
        self.assertEqual(self.gaps(), ["result_not_decided"])
        self.assertEqual(self.decide(3), "conditional_success")
        self.assertEqual(self.gaps(), [])

    def test_conflict_of_another_trial_that_the_decision_names_holds_it_back(self) -> None:
        for stage in ("settled", "started"):
            with self.subTest(stage):
                self.at_stage(stage)
                self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
                trial = self.trial_parts("own", self.changed(), "second task")
                self.run_trial(trial, self.settlement_parts(trial, "own"))
                self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
                mine, _ = self.dispute(cap=money(6), **(
                    {"held": money(6)} if stage == "started" else {}))
                self.assertEqual(self.gaps(), ["trial_conflicted"])
                self.withheld("trial_conflicted")
                self.rule(mine)
                self.assertEqual(self.gaps(), [])
                self.done("summarize", **self.scope(scope_id="scope-2"))

    def test_disputed_rejection_stays_a_rejection_with_its_loss(self) -> None:
        self.at_stage("started")
        self.settle()
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")
        mine, _ = self.dispute()
        self.assertEqual(self.gaps(), ["trial_conflicted"])
        for operation, parts in (("status", {}), ("scan", {}), ("summarize", self.scope())):
            with self.subTest(operation):
                answer = self.do(operation, **parts)
                self.assertEqual((answer["status"], self.warnings(answer)), ("done", self.LOSS))
                [row] = answer["result"]["undecided_results"]
                self.assertEqual((row["gap"], bool(row["losses"])), ("trial_conflicted", True))
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual((answer["result"]["decision"]["status"], self.warnings(answer)),
                         ("unresolved_investigation", self.LOSS))
        self.rule(mine)
        self.assertEqual(self.decide(3), "refuted")
        self.assertEqual(self.gaps(), [])

    def test_loss_of_an_undecided_result_stays_warned_during_a_conflict(self) -> None:
        for is_decided in (False, True):
            with self.subTest(is_decided):
                self.at_stage("started")
                if is_decided:
                    self.conclude()
                self.settle()
                self.dispute()
                answer = self.do("status")
                self.assertEqual(self.warnings(answer), self.LOSS)
                self.assertEqual(self.gaps(), [
                    "trial_conflicted" if is_decided else "result_not_decided"])

    def test_loss_of_a_result_that_an_open_copy_replaced_stays_warned(self) -> None:
        self.at_stage("started")
        self.settle(amount=0)
        _, other = self.dispute(state="started", held=money(5), outcome_digest=None,
                                expense_ids=[])
        self.rule(other)
        answer = self.do("status")
        self.assertEqual(self.warnings(answer), self.LOSS)
        self.assertEqual(self.gaps(), ["result_not_decided"])
        self.assertEqual(self.warnings(self.do("conclude", **self.key("finding-1"))), self.LOSS)
        self.assertEqual(self.gaps(), [])

    def test_conflict_of_a_later_trial_leaves_the_earlier_decision(self) -> None:
        settled = {"state": "settled", "held": money(0), "outcome_digest": sha("outcome")}
        for changes, gaps in (({"cap": money(6), "held": money(6)}, []),
                              (settled, ["result_not_decided"])):
            with self.subTest(gaps):
                self.at_stage("settled")
                self.rule(self.dispute()[0])
                self.conclude()
                self.done("propose", **self.key("finding-1"),
                          hypothesis={**self.kept["hypothesis"], "revision": 2})
                self.kept["trial"] = self.trial_parts("2", task="fresh task", role="replication")
                self.done("reserve_trial", **self.kept["trial"])
                self.dispute(**changes)
                found = self.done("summarize", **self.scope(scope_id="scope-2"))
                self.assertEqual([row["gap"] for row in found["undecided_results"]], gaps)


_RIVAL = """
import json, sys
sys.path.insert(0, sys.argv[1])
import retro_review
call = json.load(sys.stdin)
answer = getattr(retro_review.Review(lambda: call["policy"]), call["operation"])(
    now=call["now"], **call["parts"])
print(answer["status"])
"""


class RivalTests(ReviewCase):
    """Whoever saves a record between two steps of a call, its guards have read every one."""

    def meanwhile(self, operation: str, parts: Json, *others: tuple[str, Json],
                  is_repeated: bool = False, is_process: bool = False,
                  at: int = 300) -> Json:
        """Run other calls after this one has read the journal and before its first record.

        With `is_repeated` a rival also saves the first record of this call after them.
        """
        def rival(name: str, given: Json) -> str:
            if not is_process:
                return getattr(review.Review(lambda: self.policy), name)(
                    now=later(at), **given)["status"]
            return subprocess.run(
                [sys.executable, "-I", "-B", "-c", _RIVAL, str(SCRIPTS)], check=True, text=True,
                timeout=60, stdout=subprocess.PIPE, input=json.dumps({
                    "policy": self.policy, "operation": name, "now": later(at),
                    "parts": given})).stdout.strip()

        real, begun = retro_journal.Journal.append, []

        def slow(journal: Any, kind: str, key: str, revision: int, body: Json, now: str,
                 head: str | None) -> Json:
            if not begun:
                begun.append(True)
                with mock.patch.object(retro_journal.Journal, "append", real):
                    for name, given in others:
                        self.assertIn(rival(name, given), ("done", "conflict"))
                    if is_repeated:
                        real(journal, kind, key, revision, body, later(at), self.head())
            return real(journal, kind, key, revision, body, now, head)

        with mock.patch.object(retro_journal.Journal, "append", slow):
            return self.do(operation, now=later(at + 100), **parts)

    def refuses(self, answer: Json, *reasons: str) -> None:
        self.assertEqual((answer["status"], answer["reasons"]), ("refused", sorted(reasons)))

    def another(self) -> Json:
        return self.trial_parts(task="another task", role="replication")

    def release(self) -> tuple[str, Json]:
        return "release_trial", {"trial_id": trial_name(self.kept["trial"]["plan"]),
                                 "proof_digest": sha("proof"), "reason": "It never started."}

    def closing(self) -> tuple[str, Json]:
        return "seal", {**self.key(), "seal": {**self.kept["seal"], "objection": "None."}}

    def test_two_reservations_never_exceed_the_budget(self) -> None:
        self.at_stage("proposed")
        self.policy["trial_budget"] = make_budget(5)
        self.refuses(self.meanwhile("reserve_trial", self.another(),
                                    ("reserve_trial", self.trial_parts())), "budget_exhausted")
        self.assertEqual(len(self.records("trial_reservation")), 1)

    def test_two_reservations_never_give_two_originals(self) -> None:
        self.at_stage("proposed")
        self.refuses(self.meanwhile("reserve_trial", self.trial_parts(task="another task"),
                                    ("reserve_trial", self.trial_parts())), "original_exists")
        self.assertEqual(len(self.records("trial_reservation")), 1)

    def test_nothing_starts_after_its_release_or_in_a_closed_event(self) -> None:
        """The equal record of the rival comes before, after or between its other records."""
        self.at_stage("reserved")
        reservation = ("reserve_trial", self.another())
        for name, others, is_repeated, reason in (
                ("released after", [reservation, self.release()], False, "trial_closed"),
                ("released before", [self.release(), reservation], False, "trial_closed"),
                ("released, equal one last", [self.release()], True, "trial_closed"),
                ("closed after", [reservation, self.closing()], False, "key_conflicted"),
                ("closed, equal one last", [self.closing()], True, "key_conflicted")):
            with self.subTest(name):
                self.at_stage("reserved")
                self.policy = make_policy(self.base, trial_budget=make_budget(50, revision=2))
                self.refuses(self.meanwhile("start_trial", self.start_parts(self.kept["trial"]),
                                            *others, is_repeated=is_repeated), reason)
                self.assertEqual(self.records("trial_start"), [])

    def test_conclusion_reads_what_a_rival_has_saved(self) -> None:
        self.at_stage("settled")
        self.refuses(self.meanwhile("conclude", self.key("finding-1"), self.closing(),
                                    is_repeated=True), "key_conflicted")
        self.assertEqual(self.records("review_decision"), [])

    def test_equal_rival_with_the_same_expected_head_is_a_repeat(self) -> None:
        for others, status, reasons in (((), "unchanged", []),
                                        ((("route", {"notices": [make_notice()]}),),
                                         "refused", ["stale_head"])):
            with self.subTest(status):
                self.at_stage("proposed")
                trial = self.trial_parts()
                answer = self.meanwhile("reserve_trial", {**trial, "expected_head": self.head()},
                                        ("reserve_trial", trial), *others)
                self.assertEqual((answer["status"], answer["reasons"]), (status, reasons))
                self.assertEqual(len(self.records("trial_reservation")), 1)

    def test_another_process_never_makes_a_call_exceed_the_budget(self) -> None:
        self.at_stage("proposed")
        self.policy["trial_budget"] = make_budget(5)
        self.refuses(self.meanwhile("reserve_trial", self.another(),
                                    ("reserve_trial", self.trial_parts()), is_process=True),
                     "budget_exhausted")
        self.assertEqual(len(self.records("trial_reservation")), 1)


class ReopenedTests(DisputeTests):
    """A decision holds while its trials are unchanged, and every open finding can be decided."""

    # The tests of the base class run once.
    locals().update({name: None for name in dir(DisputeTests) if name.startswith("test_")})

    def vanish(self, **changes: Any) -> None:
        """Take a later input with an ordinary value, which does not name the finding."""
        self.next_input(observation(value="10"), **changes)
        self.conclude("event", input_revision=2)

    def counted(self) -> tuple[list[str], list[tuple[str, str]]]:
        """Return the counted findings of a summary and the findings that it only names."""
        found = self.done("summarize", **self.scope(scope_id="scope-2"))["summary"]
        return [row["finding_id"] for row in found["observations"]], [
            (row["gap"], row["reference"]) for row in found["gaps"]
            if row["gap"] == "finding_not_repeated"]

    def test_vanished_finding_is_decided_with_its_last_input(self) -> None:
        self.at_stage("started")
        self.vanish()
        self.refused("conclude", "stale_revision", **self.key("finding-1"))
        self.settle()
        self.assertEqual(self.gaps(), ["result_not_decided"])
        self.refused("conclude", "finding_unknown", **self.key("finding-1", revision=2))
        head, answer = self.head(), self.do("conclude", **self.key("finding-1"))
        self.assertEqual((answer["result"]["decision"]["status"], self.warnings(answer)),
                         ("refuted", self.LOSS))
        self.assertEqual(self.gaps(), [])
        self.unchanged("conclude", expected_head=head, **self.key("finding-1"))
        self.assertEqual(self.counted(), (["event"], [("finding_not_repeated", "finding-1")]))

    def test_decided_finding_that_vanished_takes_its_last_hypothesis_again(self) -> None:
        self.at_stage("settled")
        self.conclude()
        self.vanish()
        self.policy["trial_budget"] = make_budget(3, revision=2)
        again = {**self.kept["hypothesis"], "revision": 2}
        self.refused("propose", "stale_revision", **self.key("finding-1"), hypothesis=again)
        _, other = self.dispute()
        self.rule(other)
        self.withheld("result_replaced")
        self.refused("reserve_trial", "signal_vanished", **self.trial_parts(task="another task"))
        self.done("propose", **self.key("finding-1"), hypothesis=again)
        self.unchanged("propose", **self.key("finding-1"), hypothesis=again)
        self.assertEqual(self.conclude()["decision"]["status"], "missing_data")
        self.unchanged("propose", **self.key("finding-1"), hypothesis=again)
        self.unchanged("conclude", **self.key("finding-1"))
        self.refused("propose", "stale_revision", **self.key("finding-1"),
                     hypothesis={**again, "revision": 3})
        self.assertEqual(self.gaps(), [])
        self.assertEqual(self.counted(), (["event"], [("finding_not_repeated", "finding-1")]))

    def test_named_finding_is_decided_with_the_latest_input_only(self) -> None:
        self.at_stage("started")
        self.conclude()
        self.next_input()
        self.silent("conclude", "inconclusive", "inputs_changed", **self.key("finding-1"))
        self.at_stage("started")
        self.next_input()
        self.conclude(input_revision=2)
        self.settle()
        self.assertEqual(self.gaps(), ["result_not_decided"])
        self.refused("conclude", "stale_revision", **self.key("finding-1"))
        self.refused("propose", "stale_revision", **self.key("finding-1"),
                     hypothesis={**self.kept["hypothesis"], "revision": 2})

    def repeated(self, revision: int = 2, **changes: Any) -> Json:
        return {**self.kept["hypothesis"], "revision": revision, **changes}

    def spend_budget(self) -> None:
        """Lower the limit to what the first trial has spent."""
        self.policy["trial_budget"] = make_budget(3, revision=2)

    def test_success_of_an_earlier_input_waits_for_the_latest_one(self) -> None:
        for name, value, counted in (
                ("named", "6", (["finding-1"], [])),
                ("vanished", "10", (["event"], [("finding_not_repeated", "finding-1")]))):
            with self.subTest(name):
                self.at_stage("settled")
                self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
                self.assertEqual(self.counted(), (["finding-1"], []))
                self.next_input(observation(value=value))
                answer = self.do("summarize", **self.scope(scope_id="scope-2"))
                self.assertEqual((answer["status"], answer["reasons"]),
                                 ("refused", ["input_not_decided"]))
                self.assertEqual(answer["result"]["withheld"], [{
                    "reason": "input_not_decided", "task_id": "task-1",
                    "references": [event_name()]}])
                self.assertEqual(answer["result"]["undecided"], [
                    {"event_id": event_name(), "finding_ids": counted[0]}])
                self.conclude(counted[0][0], input_revision=2)
                self.assertEqual(self.counted(), counted)

    def test_no_failure_stands_in_for_the_latest_input(self) -> None:
        self.at_stage("started")
        self.settle()
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")
        self.next_input()
        self.refused("summarize", "input_not_decided", **self.scope(scope_id="scope-2"))
        self.conclude(input_revision=2)
        self.assertEqual(self.counted(), (["finding-1"], []))
        self.at_stage("settled")
        self.conclude()
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.assertEqual(self.conclude()["decision"]["status"], "missing_data")
        self.next_input()
        self.refused("summarize", "input_not_decided", **self.scope(scope_id="scope-2"))
        self.conclude(input_revision=2)
        self.assertEqual(self.counted(), (["finding-1"], []))

    def test_opened_finding_takes_its_last_hypothesis_again_without_a_budget(self) -> None:
        for name, vanishes in (("named", False), ("vanished", True)):
            for budget in ("spent", "missing"):
                with self.subTest(name, budget=budget):
                    self.at_stage("started")
                    self.conclude()
                    if vanishes:
                        self.vanish()
                    self.settle()
                    self.spend_budget()
                    if budget == "missing":
                        self.policy["trial_budget"] = None
                    self.done("propose", **self.key("finding-1"), hypothesis=self.repeated())
                    self.assertEqual(self.conclude()["decision"]["status"], "refuted")
                    self.assertEqual(self.gaps(), [])
                    self.refused("propose", "stale_revision" if vanishes else {
                        "spent": "no_distinguishing_test", "missing": "budget_missing"}[budget],
                        **self.key("finding-1"), hypothesis=self.repeated(3))

    def test_other_hypothesis_of_an_opened_finding_needs_a_budget_or_is_refused(self) -> None:
        changes: tuple[Json, ...] = (
            {"forecast": "The cost halves."}, {"cap": money(4)}, {"remaining_trials": 1},
            {"evidence_digests": [sha("later evidence")]}, {"hypothesis_id": "hypothesis-2"})
        for vanishes, reason in ((False, "no_distinguishing_test"),
                                 (True, "hypothesis_not_repeated")):
            self.at_stage("started")
            self.conclude()
            if vanishes:
                self.vanish()
            self.settle()
            self.spend_budget()
            for change in changes:
                with self.subTest(reason, change=change):
                    self.refused("propose", reason, **self.key("finding-1"),
                                 hypothesis=self.repeated(**change))
            if vanishes:
                self.policy["trial_budget"] = make_budget(50, revision=3)
                self.refused("propose", reason, **self.key("finding-1"),
                             hypothesis=self.changed())

    def test_repeated_hypothesis_is_the_last_one_of_the_finding(self) -> None:
        self.at_stage("started")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.conclude()
        self.settle()
        self.spend_budget()
        self.refused("propose", "no_distinguishing_test", **self.key("finding-1"),
                     hypothesis=self.repeated(3))
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed(3))
        self.conclude()
        self.assertEqual(self.gaps(), [])

    def test_later_hypothesis_of_another_finding_or_event_changes_nothing(self) -> None:
        self.at_stage("cohort")
        self.kept["intake"] = self.intake_parts(observation("finding-0"), observation())
        self.kept["packet_digest"] = self.done("intake", **self.kept["intake"])["packet_digest"]
        for stage in ("sealed", "disclosed", "proposed", "reserved", "started"):
            getattr(self, f"reach_{stage}")()
        self.conclude()
        self.settle()
        self.done("propose", **self.key("finding-0"), hypothesis=self.changed(1))
        self.take_second_event()
        self.spend_budget()
        self.done("propose", **self.key("finding-1"), hypothesis=self.repeated())

    def test_hypothesis_of_an_earlier_input_is_repeated_with_the_seal_of_the_later(self) -> None:
        for vanishes in (False, True):
            with self.subTest(vanishes=vanishes):
                self.at_stage("started")
                seal = self.next_input(observation(value="7"))
                self.conclude(input_revision=2)
                if vanishes:
                    self.done("intake", **{**self.kept["intake"], "input_revision": 3,
                                           "observations": [observation(value="10")]})
                    self.conclude("event", input_revision=3, without_critic=True)
                self.settle()
                self.spend_budget()
                key = self.key("finding-1", revision=2)
                self.refused("propose", "hypothesis_not_repeated" if vanishes
                             else "no_distinguishing_test", **key, hypothesis=make_hypothesis(
                                 seal, forecast="The cost halves."))
                self.refused("propose", "seal_differs", **key, hypothesis=self.repeated(1))
                self.done("propose", **key, hypothesis=make_hypothesis(seal))
                self.assertEqual(self.conclude(input_revision=2)["decision"]["status"],
                                 "refuted")
                self.assertEqual(self.gaps(), [])

    def test_opened_finding_of_another_nature_takes_its_last_hypothesis_again(self) -> None:
        for vanishes in (False, True):
            for name, request in (("good", make_request()), ("harmful", self.harmed())):
                with self.subTest(name, vanishes=vanishes):
                    self.at_stage("started")
                    seal = self.next_input(observation(nature="problem"))
                    self.conclude(input_revision=2)
                    if vanishes:
                        self.done("intake", **{**self.kept["intake"], "input_revision": 3,
                                               "observations": [observation(value="10")]})
                        self.conclude("event", input_revision=3, without_critic=True)
                    self.settle(request)
                    self.spend_budget()
                    key = self.key("finding-1", revision=2)
                    other = make_hypothesis(seal, checks={
                        **self.kept["hypothesis"]["checks"], **PROBLEM["checks"]})
                    self.refused("propose", "hypothesis_not_repeated" if vanishes
                                 else "no_distinguishing_test", **key, hypothesis=other)
                    found = self.done("propose", **key, hypothesis=make_hypothesis(seal))
                    self.assertEqual(found["open_checks"], ["cache"])
                    decision = self.conclude(input_revision=2)["decision"]
                    self.assertEqual(decision["status"], "missing_data")
                    self.assertIn("trial_basis_changed", decision["gaps"])
                    self.assertEqual("candidate_loss_stated" in decision["gaps"],
                                     name == "harmful")
                    self.assertEqual(self.gaps(), [])
        self.dispute()
        self.done("propose", **key, hypothesis=make_hypothesis(seal, revision=2))
        self.conclude(input_revision=2)

    def test_repeated_hypothesis_without_the_checks_of_the_new_nature_gets_no_trial(self) -> None:
        self.at_stage("started")
        waiting = self.trial_parts(task="another task", role="replication")
        self.done("reserve_trial", **waiting)
        seal = self.next_input(observation(nature="problem"))
        self.refused("start_trial", "signal_vanished", **self.start_parts(waiting))
        self.settle(make_request())
        key = self.key("finding-1", revision=2)
        self.done("propose", **key, hypothesis=make_hypothesis(seal))
        self.refused("start_trial", "signal_vanished", **self.start_parts(waiting))
        for role in ("original", "replication"):
            trial = {**self.trial_parts(hypothesis=make_hypothesis(seal), task="third task",
                                        role=role), **key}
            self.refused("reserve_trial", "check_missing", **trial)
        unknown_cause = {"symptom": "reproduced", "earliest_cause": "unknown"}
        self.refused("propose", "check_unknown", **key, hypothesis=make_hypothesis(
            seal, revision=2, checks=unknown_cause))
        self.done("propose", **key, hypothesis=make_hypothesis(seal, revision=2, **PROBLEM))
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))

    def test_reserved_replication_starts_after_the_repeated_hypothesis(self) -> None:
        self.at_stage("started")
        waiting = self.trial_parts(task="another task", role="replication")
        self.done("reserve_trial", **waiting)
        self.conclude()
        self.settle(make_request())
        self.policy["trial_budget"] = make_budget(8, revision=2)
        self.refused("start_trial", "decision_exists", **self.start_parts(waiting))
        self.done("propose", **self.key("finding-1"), hypothesis=self.repeated())
        self.refused("reserve_trial", "budget_exhausted", **self.trial_parts(
            task="third task", role="replication"))
        start = self.start_parts(waiting)
        self.assertEqual(self.do("start_trial", **{**start, "grant": {
            **start["grant"], "expires_at": later(1)}})["status"], "refused")
        self.done("start_trial", **start)

    def test_result_of_an_earlier_hypothesis_is_named_but_not_judged(self) -> None:
        self.at_stage("started")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.conclude()
        self.settle()
        self.spend_budget()
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed(3))
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "missing_data")
        self.assertLessEqual({"candidate_loss_stated", "other_hypothesis_tried",
                              "trial_missing"}, set(decision["gaps"]))

    def test_summary_waits_for_a_finding_beside_a_decided_one(self) -> None:
        self.at_stage("settled")
        self.conclude()
        self.done("summarize", **self.scope(scope_id="scope-2"))
        self.next_input(observation("finding-0"), observation())
        self.conclude("finding-0", input_revision=2)
        answer = self.refused("summarize", "input_not_decided", **self.scope(scope_id="scope-2"))
        self.assertEqual(answer["result"]["undecided"], [
            {"event_id": event_name(), "finding_ids": ["finding-1"]}])
        self.conclude(input_revision=2)
        self.assertEqual(self.counted(), (["finding-0", "finding-1"], []))

    def test_repeated_hypothesis_gives_no_right_to_a_trial(self) -> None:
        self.at_stage("started")
        waiting = self.trial_parts(task="another task", role="replication")
        self.done("reserve_trial", **waiting)
        self.conclude()
        self.settle(amount=9)
        self.policy["trial_budget"] = make_budget(9, revision=2)
        self.done("propose", **self.key("finding-1"), hypothesis=self.repeated())
        self.refused("reserve_trial", "budget_debt", "budget_exhausted", **self.trial_parts(
            task="third task", role="replication"))
        self.refused("start_trial", "budget_debt", "budget_exhausted",
                     **self.start_parts(waiting))

    def test_only_the_reopened_finding_of_an_event_is_followed(self) -> None:
        self.at_stage("cohort")
        two = [observation("finding-0"), observation()]
        self.kept["intake"] = self.intake_parts(*two)
        self.kept["packet_digest"] = self.done("intake", **self.kept["intake"])["packet_digest"]
        for stage in ("sealed", "disclosed", "proposed", "reserved"):
            getattr(self, f"reach_{stage}")()
        self.done("propose", **self.key("finding-0"), hypothesis=self.kept["hypothesis"])
        other = self.intake_parts(task="task-2")
        self.done("intake", **other)
        self.done("intake", **{**other, "input_revision": 2,
                               "observations": [observation(value="10")]})
        self.conclude("finding-0")
        self.reach_started()
        self.vanish()
        self.settle()
        again = {"hypothesis": self.kept["hypothesis"]}
        self.refused("propose", "stale_revision", **self.key("finding-0"), **again)
        self.unchanged("propose", **self.key("finding-1"), **again)
        self.refused("conclude", "stale_revision", without_critic=True,
                     **self.key("finding-1", task="task-2"))
        self.assertEqual(self.do("seal", **self.key(), seal={
            **self.kept["seal"], "objection": "None."})["status"], "conflict")
        self.refused("propose", "key_conflicted", **self.key("finding-1"),
                     hypothesis={**self.kept["hypothesis"], "revision": 2})
        [conflict] = self.done("status")["conflicts"]
        self.done("reconcile", **conflict, evidence_digest=sha("ruling"),
                  reconciled_by="owner-1")
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")

    def test_confirmed_decision_of_a_vanished_finding_needs_no_other_one(self) -> None:
        self.at_stage("started")
        self.vanish()
        self.settle()
        self.conclude()
        mine, _ = self.dispute()
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.rule(mine)
        self.assertEqual(self.gaps(), [])
        self.refused("conclude", "stale_revision", **self.key("finding-1"))

    def test_settled_copy_that_was_refused_opens_nothing(self) -> None:
        self.at_stage("started")
        mine, _ = self.dispute(state="settled", held=money(0), outcome_digest=sha("outcome"))
        self.rule(mine)
        self.assertEqual(self.done("status")["undecided_results"], [])

    def test_only_the_last_input_that_names_a_vanished_finding_is_taken(self) -> None:
        self.at_stage("started")
        self.next_input()
        self.conclude(input_revision=2)
        self.done("intake", **{**self.kept["intake"], "input_revision": 3,
                               "observations": [observation(value="10")]})
        self.settle()
        self.refused("conclude", "stale_revision", **self.key("finding-1"))
        key = self.key("finding-1", revision=2)
        seal = self.records("critic_seal")[-1]["body"]["seal"]
        self.done("propose", **key, hypothesis=make_hypothesis(seal))
        self.assertEqual(self.conclude(input_revision=2)["decision"]["status"], "refuted")

    def test_vanished_finding_without_a_critic_can_still_get_one(self) -> None:
        self.at_stage("started")
        found = self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        self.conclude(input_revision=2, without_critic=True)
        self.done("intake", **{**self.kept["intake"], "input_revision": 3,
                               "observations": [observation(value="10")]})
        seal, key = make_seal(found["packet_digest"], critic=worker("critic-2")), self.key(
            revision=2)
        self.refused("seal", "stale_revision", **key, seal=seal)
        self.settle()
        self.done("seal", **key, seal=seal)
        self.done("disclose", **key, draft=DRAFT)
        self.done("propose", **key, finding_id="finding-1", hypothesis=make_hypothesis(seal))
        self.assertEqual(self.conclude(input_revision=2)["decision"]["status"], "refuted")

    def test_vanished_safeguard_finding_can_be_decided(self) -> None:
        name = "safeguard:tester:tests:write-tests"
        self.at_stage("cohort")
        self.kept["intake"] = self.intake_parts(sources=make_sources(coverage=unproven()))
        self.kept["packet_digest"] = self.done("intake", **self.kept["intake"])["packet_digest"]
        self.reach_sealed()
        self.reach_disclosed()
        problem = make_hypothesis(self.kept["seal"], **PROBLEM)
        self.done("propose", **self.key(name), hypothesis=problem)
        trial = {**self.trial_parts(hypothesis=problem), "finding_id": name}
        trial["grant"] = make_grant(trial["plan"], safe_case=sha("safe case"))
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))
        self.vanish(sources=make_sources())
        self.done("settle_trial", **self.settlement_parts(trial, request=self.harmed()))
        self.assertIn(name, self.done("status")["undecided"][0]["finding_ids"])
        self.assertEqual(self.conclude(name, cause="reproduced")["decision"]["status"],
                         "refuted")
        self.assertEqual(self.done("status")["undecided"], [])
        self.assertIn(("finding_not_repeated", name), self.counted()[1])

    def test_decision_about_an_older_closure_hides_no_review_of_the_newer_one(self) -> None:
        self.at_stage("started")
        self.register(proof(corrections=(closures.correction("defect"),)))
        self.vanish()
        listed = [row["task_id"] for row in self.done("scan")["closures"]]
        self.assertNotIn("task-1", listed)
        self.settle()
        self.conclude()
        self.assertEqual([row["task_id"] for row in self.done("scan")["closures"]], listed)

    def test_vanished_finding_waits_for_a_current_input(self) -> None:
        self.at_stage("started")
        self.vanish()
        self.settle()
        self.register(proof(corrections=(closures.correction("defect"),)))
        self.silent("conclude", "inconclusive", "inputs_changed", **self.key("finding-1"))

    def test_every_change_of_a_seen_trial_opens_the_finding_again(self) -> None:
        def mark() -> None:
            self.done("settle_trial", trial_id=self.kept_name(), outcome="unresolved",
                      reason="lost")

        def reopen() -> None:
            started = self.rows()[self.kept_name()]
            self.done("reconcile_trial", trial_id=self.kept_name(), evidence_digest=sha("ruling"),
                      row_digest=trials.row_digest({
                          **started, "state": "started", "outcome_digest": None}))

        def copy_started() -> None:
            _, other = self.dispute(state="started", plan_digest=sha("another plan"))
            self.rule(other)

        cases = {
            "released": ("reserved", lambda: None, self.release, "missing_data"),
            "unresolved": ("started", lambda: None, mark, "unresolved_investigation"),
            "never started": ("reserved", lambda: None, mark, "unresolved_investigation"),
            "other plan": ("reserved", lambda: None, copy_started, "unresolved_investigation"),
            "ruled": ("started", lambda: self.dispute(
                state="unresolved", outcome_digest=sha("unknown")), reopen,
                "unresolved_investigation")}
        for name, (stage, before, change, status) in cases.items():
            with self.subTest(name):
                self.at_stage(stage)
                before()
                self.conclude()
                change()
                self.assertEqual(self.gaps(), ["trial_changed"])
                self.done("summarize", **self.scope(scope_id="scope-2"))
                self.assertEqual(self.decide(2), status)
                self.assertEqual(self.gaps(), [])

    def kept_name(self) -> str:
        return trial_name(self.kept["trial"]["plan"])

    def release(self) -> None:
        self.done("release_trial", trial_id=self.kept_name(), proof_digest=sha("proof"),
                  reason="It never started.")

    def test_start_of_a_seen_reservation_opens_nothing(self) -> None:
        self.at_stage("reserved")
        self.conclude()
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.done("start_trial", **self.start_parts(self.kept["trial"]))
        self.assertEqual(self.done("status")["undecided_results"], [])
        self.conclude()
        self.assertEqual(self.gaps(), [])

    def test_later_trial_without_a_result_opens_nothing(self) -> None:
        self.at_stage("proposed")
        self.conclude()
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.kept["trial"] = self.trial_parts(hypothesis=self.changed())
        self.done("reserve_trial", **self.kept["trial"])
        for change in (lambda: self.done("start_trial", **self.start_parts(self.kept["trial"])),
                       lambda: self.done("settle_trial", trial_id=self.kept_name(),
                                         outcome="unresolved", reason="lost")):
            change()
            self.assertEqual(self.done("status")["undecided_results"], [])

    def test_equal_row_of_another_origin_changes_nothing(self) -> None:
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"], amount=0)
        started = self.rows()[self.kept_name()]
        settled = trials.settle_trial([started], reason=None, **{
            name: value for name, value in parts.items() if name != "outcome"})["row"]
        self.do("import_trials", rows=[settled], origin="register-b")
        self.rule(started)
        self.done("settle_trial", **parts)
        self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")
        before = self.rows()[self.kept_name()]
        self.dispute()
        self.rule(settled)
        self.assertNotEqual(self.rows()[self.kept_name()]["origin"], before["origin"])
        self.assertEqual(self.gaps(), [])

    def test_unread_losses_of_a_settled_copy_are_a_gap_at_once(self) -> None:
        self.at_stage("settled")
        self.conclude()
        for amount, name in ((3, "another outcome"), (4, "a dearer outcome")):
            self.dispute(spent=money(amount), outcome_digest=sha(name))
            [row] = self.done("status")["undecided_results"]
            self.assertEqual((row["gap"], row["gaps"], row["state"]),
                             ("trial_conflicted", ["losses_unread"], "conflicted"))

    def test_loss_of_an_earlier_settlement_stays_beside_a_later_one(self) -> None:
        self.at_stage("started")
        started = self.rows()[self.kept_name()]
        parts = self.settlement_parts(self.kept["trial"])
        good = trials.settle_trial([started], reason=None, **{
            name: value for name, value in parts.items() if name != "outcome"})["row"]
        self.settle()
        self.do("import_trials", rows=[good], origin="register-b")
        self.rule(good)
        self.done("settle_trial", **parts)
        self.assertEqual(len(self.records("trial_settlement")), 2)
        answer = self.do("conclude", **self.key("finding-1"))
        self.assertEqual((answer["result"]["decision"]["status"], self.warnings(answer)),
                         ("missing_data", self.LOSS))

    def test_replaced_hypothesis_starts_no_trial_after_the_next_was_decided(self) -> None:
        self.at_stage("reserved")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.conclude()
        self.refused("start_trial", "decision_exists", **self.start_parts(self.kept["trial"]))
        self.release()

    def test_unknown_holdout_of_any_other_trial_blocks_a_wider_claim(self) -> None:
        def run(name: str, task: str, hypothesis: Json, role: str, **changes: Any) -> None:
            trial = self.trial_parts(name, hypothesis, task, role=role,
                                     authorization_digest=AUTHORITY)
            self.run_trial(trial, self.settlement_parts(
                trial, task.replace(" ", "-"), request=make_request(name), **changes))

        self.at_stage("started")
        self.assertNotIn("holdout_unknown", self.conclude()["decision"]["gaps"])
        for name, stage, status in (
                ("none", "proposed", "replicated_practice"),
                ("released", "reserved", "replicated_practice"),
                ("settled", "started", "replicated_practice"),
                ("disputed", "started", "conditional_success"),
                ("lost", "started", "conditional_success"),
                ("open", "started", "conditional_success"),
                ("released replication", "proposed", "replicated_practice"),
                ("lost replication", "proposed", "conditional_success")):
            with self.subTest(name):
                self.at_stage(stage)
                if name == "released":
                    self.release()
                if name in ("settled", "disputed"):
                    self.settle(make_request("3"))
                if name == "lost":
                    self.done("settle_trial", **{
                        **self.settlement_parts(self.kept["trial"]),
                        "experiment": unknown("result_lost"), "reason": "result_lost"})
                self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
                run("1", "second task", self.changed(), "original")
                run("own", "third task", self.changed(), "replication")
                if name == "disputed":
                    self.dispute(spent=money(1), outcome_digest=sha("another outcome"))
                trial = self.trial_parts("own", self.changed(), "fourth task",
                                         role="replication", authorization_digest=AUTHORITY)
                if name == "lost replication":
                    self.run_trial(trial, {
                        **self.settlement_parts(trial, "lost"),
                        "experiment": unknown("result_lost"), "reason": "result_lost"})
                if name == "released replication":
                    self.done("reserve_trial", **trial)
                    self.kept["trial"] = trial
                    self.release()
                decision = self.conclude()["decision"]
                self.assertEqual(decision["status"], status, decision["gaps"])
                self.assertEqual("holdout_unknown" in decision["gaps"],
                                 status == "conditional_success")

    def test_released_original_leaves_no_trace_beside_the_next_one(self) -> None:
        self.at_stage("reserved")
        self.release()
        trial = self.trial_parts(task="second task")
        self.run_trial(trial, self.settlement_parts(trial))
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "conditional_success", decision["gaps"])
        self.assertNotIn("original_repeated", decision["gaps"])

    def test_holdout_of_the_own_history_of_the_evidence_is_used(self) -> None:
        self.at_stage("proposed")
        first, second = self.trial_parts(authorization_digest=AUTHORITY), self.trial_parts(
            "own", task="fresh task", role="replication", authorization_digest=AUTHORITY)
        request = make_request()
        request["history"] = [series.earlier_trial(holdout_family="family-own")]
        self.run_trial(first, self.settlement_parts(first, request=request))
        self.run_trial(second, self.settlement_parts(second, "own"))
        decision = self.conclude()["decision"]
        self.assertEqual(decision["status"], "conditional_success", decision["gaps"])
        self.assertIn("holdout_used", decision["gaps"])

    def test_wrong_authorization_of_a_foreign_result_is_none(self) -> None:
        for request in (make_request("2"), series.with_harm(
                make_request("2"), {"arm-c": (1, 2)}, "safeguard-1")):
            self.at_stage("proposed")
            trial = self.trial_parts("2", project_id="project-2",
                                     authorization_digest=sha("any authority"))
            self.run_trial(trial, self.settlement_parts(trial, "2", request=request))
            answer = self.do("conclude", **self.key("finding-1"))
            self.assertEqual(answer["result"]["decision"]["status"], "missing_data")
            self.assertIn("authorization_differs", answer["result"]["decision"]["gaps"])
            self.assertEqual(bool(self.warnings(answer)), request != make_request("2"))
            self.assertEqual("candidate_loss_stated" in answer["result"]["decision"]["gaps"],
                             request != make_request("2"))

    def take_second_event(self) -> Json:
        """Bring the event of another task to a started trial of a finding with the same name."""
        packet = self.done("intake", **self.intake_parts(task="task-2", draft_digest=None))[
            "packet_digest"]
        seal = make_seal(packet)
        self.done("seal", **self.key(task="task-2"), seal=seal)
        key = self.key("finding-1", task="task-2")
        hypothesis = make_hypothesis(seal, forecast="The cost falls in this event too.")
        self.done("propose", **key, hypothesis=hypothesis)
        trial = {**self.trial_parts(hypothesis=hypothesis, task="second event"), **key}
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))
        return trial

    def test_summary_lists_only_the_events_of_its_scope(self) -> None:
        self.at_stage("settled")
        self.conclude()
        trial = self.take_second_event()
        self.done("settle_trial", **self.settlement_parts(
            trial, "second", request=make_request()))
        found = self.done("summarize", **self.scope(scope_id="scope-2"))
        self.assertEqual((found["undecided"], found["undecided_results"]), ([], []))
        self.assertEqual([row["event_id"] for row in self.done("status")["undecided_results"]],
                         [event_name("task-2")])
        self.conclude(**self.key("finding-1", task="task-2"))
        self.next_input()
        self.assertEqual(self.do("summarize", **self.scope(scope_id="scope-2"))["reasons"],
                         ["input_not_decided"])
        answer = self.do("summarize", **self.scope(scope_id="scope-3", inventory=["task-2"]))
        self.assertNotIn("input_not_decided", answer["reasons"])

    def test_open_finding_of_another_event_opens_nothing_here(self) -> None:
        self.at_stage("settled")
        self.conclude()
        self.vanish()
        trial = self.take_second_event()
        self.done("settle_trial", **self.settlement_parts(
            trial, "second", request=make_request()))
        self.assertEqual([row["event_id"] for row in self.done("status")["undecided"]],
                         [event_name("task-2")])
        self.refused("propose", "stale_revision", **self.key("finding-1"),
                     hypothesis=self.repeated())
        self.conclude(**self.key("finding-1", task="task-2"))
        self.refused("propose", "stale_revision", **self.key("finding-1"),
                     hypothesis=self.kept["hypothesis"])
        self.at_stage("settled")
        self.conclude()
        trial = self.take_second_event()
        self.done("settle_trial", **self.settlement_parts(
            trial, "second", request=make_request()))
        self.policy["trial_budget"] = make_budget(6, revision=2)
        self.refused("propose", "no_distinguishing_test", **self.key("finding-1"),
                     hypothesis=self.repeated())

    def test_decision_of_an_earlier_input_stops_no_trial_of_the_later_one(self) -> None:
        self.at_stage("proposed")
        self.done("propose", **self.key("finding-1"), hypothesis=self.changed())
        self.conclude()
        hypothesis = make_hypothesis(self.next_input(observation(value="6")))
        key = self.key("finding-1", revision=2)
        self.done("propose", **key, hypothesis=hypothesis)
        trial = {**self.trial_parts(hypothesis=hypothesis), **key}
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))

    def test_ruling_ends_only_the_conflict_of_its_own_key(self) -> None:
        self.at_stage("taken")
        packet = self.done("intake", **self.intake_parts(task="task-2"))["packet_digest"]
        self.done("seal", **self.key(), seal=make_seal(self.kept["packet_digest"]))
        self.done("seal", **self.key(task="task-2"), seal=make_seal(packet))
        offer = make_seal(packet, objection="Another one.")
        for task in ("task-1", "task-2"):
            self.assertEqual(self.do("seal", **self.key(task=task), seal=offer)["status"],
                             "conflict")
        first, second = self.done("status")["conflicts"]
        self.assertEqual(first["offered_digest"], second["offered_digest"])
        self.done("reconcile", **second, evidence_digest=sha("ruling"), reconciled_by="owner-1")
        self.assertEqual(self.done("status")["conflicts"], [first])

    def test_critic_who_got_another_role_blocks_new_steps_until_a_way_out(self) -> None:
        """Later roles can name the critic of a seal. An opened finding then has two ways out."""
        for role, is_restored in itertools.product(("author", "coordinator", "experimenter"),
                                                   (True, False)):
            with self.subTest(role, is_restored=is_restored):
                self.at_stage("proposed")
                roles = make_policy(self.base)["roles"]
                changed = {**roles, role: self.kept["seal"]["critic"]}
                self.policy["roles"] = changed
                self.refused("reserve_trial", "critic_not_independent", **self.trial_parts())

                self.policy["roles"] = roles
                self.at_stage("started")
                self.conclude()
                self.settle()
                self.policy["roles"] = changed
                again, key = self.repeated(), self.key("finding-1")
                self.refused("propose", "critic_not_independent", **key, hypothesis=again)
                waiting = [{"event_id": event_name(), "finding_ids": ["finding-1"]}]
                self.assertEqual(self.done("status")["undecided"], waiting)

                if is_restored:
                    self.policy["roles"] = roles
                else:
                    seal = self.next_input()
                    key["input_revision"], again = 2, self.repeated(1, seal_digest=content_id(seal))
                self.done("propose", **key, hypothesis=again)
                self.done("conclude", **key)
                self.assertEqual(self.done("status")["undecided"], [])
        self.assertIn("critic_not_independent", review.__doc__)


class ClosedKeyTests(ReviewCase):
    """A closed key stays closed until its own conflict is reconciled."""

    def test_copy_is_confirmed_again_after_a_new_conflict(self) -> None:
        first = foreign_row("a", spent=2)
        ruling = {"trial_id": sha("a"), "row_digest": trials.row_digest(first),
                  "evidence_digest": sha("ruling")}
        self.do("import_trials", rows=[first], origin="register-a")
        for name in ("second", "third"):
            other = foreign_row("a", spent=1, outcome_digest=sha(name))
            self.do("import_trials", rows=[other], origin="register-a")
            self.assertEqual(self.rows()[sha("a")]["state"], "conflicted")
            self.done("reconcile_trial", **ruling)
            self.assertEqual(self.rows()[sha("a")]["state"], "settled")
            self.unchanged("reconcile_trial", **ruling)

    def test_trial_is_marked_again_after_its_row_has_changed(self) -> None:
        self.at_stage("started")
        name = trial_name(self.kept["trial"]["plan"])
        parts = {"trial_id": name, "outcome": "unresolved", "reason": "lost"}
        other = {**self.rows()[name], "cap": money(6), "held": money(6)}
        self.done("settle_trial", **parts)
        self.do("import_trials", rows=[other], origin="register-a")
        self.done("reconcile_trial", trial_id=name, row_digest=trials.row_digest(other),
                  evidence_digest=sha("ruling"))
        self.done("settle_trial", **parts)
        self.assertEqual(self.rows()[name]["state"], "unresolved")

    def test_every_conflict_has_its_own_ruling(self) -> None:
        self.at_stage("settled")
        key = self.key("finding-1")
        for revision in (1, 2):
            if revision == 2:
                self.done("propose", **key, hypothesis={**self.kept["hypothesis"],
                                                        "revision": 2})
            self.conclude()
            self.assertEqual(self.do("conclude", **key, cause="reproduced")["status"], "conflict")
            [conflict] = self.done("status")["conflicts"]
            ruling = {**conflict, "evidence_digest": sha("ruling"), "reconciled_by": "owner-1"}
            self.done("reconcile", **ruling)
            self.unchanged("reconcile", **ruling)
            self.assertEqual(self.done("status")["conflicts"], [])
        self.assertEqual(len(self.records("reconciliation")), 2)
        self.done("propose", **key, hypothesis={**self.kept["hypothesis"], "revision": 3})
        self.conclude()
        self.do("conclude", **key, cause="reproduced")
        ruling["evidence_digest"] = sha("another ruling")
        self.done("reconcile", **ruling)
        self.unchanged("reconcile", **ruling)
        self.refused("reconcile", "conflict_unknown", **{**ruling, "evidence_digest": sha("x")})

    def test_closed_event_takes_no_further_offer(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        offer = {**self.key("finding-1"), "cause": "reproduced"}
        self.assertEqual(self.do("conclude", **offer)["status"], "conflict")
        self.refused("conclude", "key_conflicted", **{**offer, "cause": "suspected"})

    def test_equal_call_with_several_records_and_the_same_head_is_a_repeat(self) -> None:
        for stage, operation in (("proposed", "reserve_trial"), ("settled", "conclude")):
            with self.subTest(operation):
                self.at_stage(stage)
                parts = self.trial_parts() if stage == "proposed" else self.key("finding-1")
                head = self.head()
                self.done(operation, expected_head=head, **parts)
                self.unchanged(operation, expected_head=head, **parts)
                self.done("route", notices=[make_notice()])
                self.refused(operation, "stale_head", expected_head=head, **parts)

    def test_summary_names_every_event_with_an_open_conflict(self) -> None:
        for name in ("event", "cohort"):
            with self.subTest(name):
                self.at_stage("disclosed")
                self.conclude()
                if name == "event":
                    self.do("conclude", **self.key("finding-1"), cause="reproduced")
                else:
                    self.close_the_cohort()
                answer = self.silent(
                    "summarize", "refused", "key_conflicted", scope_id="scope-1",
                    inventory=["task-1"], managed=False, receipts=[],
                    acceptance={"state": "accepted", "evidence_digest": sha("acceptance")})
                self.assertEqual(answer["result"]["withheld"], [{
                    "reason": "key_conflicted", "task_id": "task-1",
                    "references": [event_name()]}])

    def close_the_cohort(self) -> None:
        answer = self.do("record_cohort", cohort=make_cohort(stop_rule="Never."))
        self.assertEqual(answer["status"], "conflict")

    def test_disputed_cohort_stops_new_work_and_a_success_but_no_settlement(self) -> None:
        for stage, operation in (("cohort", "intake"), ("proposed", "reserve_trial"),
                                 ("reserved", "start_trial"), ("settled", "conclude"),
                                 ("cohort", "record_cohort")):
            with self.subTest(operation):
                self.at_stage(stage)
                parts = {
                    "intake": self.intake_parts, "conclude": lambda: self.key("finding-1"),
                    "reserve_trial": self.trial_parts,
                    "start_trial": lambda: self.start_parts(self.kept["trial"]),
                    "record_cohort": lambda: {"cohort": make_cohort()}}[operation]()
                self.close_the_cohort()
                self.refused(operation, "key_conflicted", **parts)
        self.at_stage("started")
        self.close_the_cohort()
        self.done("settle_trial", **self.settlement_parts(
            self.kept["trial"], request=series.with_harm(
                make_request(), {"arm-c": (1, 2)}, "safeguard-1")))
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")
        self.at_stage("reserved")
        self.close_the_cohort()
        self.done("release_trial", trial_id=trial_name(self.kept["trial"]["plan"]),
                  proof_digest=sha("proof"), reason="It never started.")

    def test_disputed_event_stops_reservation_start_and_conclusion(self) -> None:
        for stage, operation in (("proposed", "reserve_trial"), ("reserved", "start_trial"),
                                 ("settled", "conclude")):
            with self.subTest(operation):
                self.at_stage(stage)
                parts = {"conclude": lambda: self.key("finding-1"),
                         "reserve_trial": self.trial_parts,
                         "start_trial": lambda: self.start_parts(self.kept["trial"])}[operation]()
                other = {**self.kept["seal"], "objection": "None."}
                self.assertEqual(self.do("seal", **self.key(), seal=other)["status"], "conflict")
                self.refused(operation, "key_conflicted", **parts)

    def test_disputed_audit_plan_stops_the_audit(self) -> None:
        self.done("freeze_audit", plan=make_audit_plan())
        self.assertEqual(self.do("freeze_audit", plan=make_audit_plan(seed=8))["status"],
                         "conflict")
        self.refused("draw_audit", "key_conflicted", now=later(2000), audit_id="audit-1")
        self.refused("freeze_audit", "key_conflicted", plan=make_audit_plan())

    def test_only_the_latest_input_is_decided(self) -> None:
        self.at_stage("disclosed")
        self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        self.refused("conclude", "stale_revision", **self.key("finding-1"))

    def test_plan_with_the_factor_of_another_hypothesis_is_refused(self) -> None:
        self.at_stage("proposed")
        trial = self.trial_parts()
        trial["plan"]["factor"] = "model"
        for role, name in (("control", "model-1"), ("candidate", "model-2")):
            trial["plan"]["variants"][role]["settings"] = {"effort": "low", "model": name}
        trial["grant"] = make_grant(trial["plan"])
        self.refused("reserve_trial", "plan_mismatch", **trial)


class GuardTests(ReviewCase):
    def test_start_needs_the_safe_case_as_well(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        name = "safeguard:tester:tests:write-tests"
        seal = make_seal(found["packet_digest"])
        self.done("seal", **self.key(), seal=seal)
        self.done("disclose", **self.key(), draft=DRAFT)
        self.kept["hypothesis"] = make_hypothesis(seal, **PROBLEM)
        self.done("propose", **self.key(name), hypothesis=self.kept["hypothesis"])
        trial = {**self.trial_parts(), "finding_id": name}
        grant = trial["grant"]
        trial["grant"] = {**grant, "safe_case": sha("safe case")}
        self.done("reserve_trial", **trial)
        self.refused("start_trial", "safe_case_missing", trial_id=grant["trial_id"], grant=grant)
        self.done("start_trial", **self.start_parts(trial))

    def test_critic_who_saw_a_draft_judges_no_other_task_with_the_same_draft(self) -> None:
        self.at_stage("disclosed")
        for digest, status in ((sha(DRAFT.decode()), "refused"), (sha("other draft"), "done")):
            found = self.do("intake", **self.intake_parts(task="task-2", draft_digest=digest))
            if found["status"] == "conflict":
                self.at_stage("disclosed")
                found = self.do("intake", **self.intake_parts(task="task-2", draft_digest=digest))
            answer = self.do("seal", **self.key(task="task-2"),
                             seal=make_seal(found["result"]["packet_digest"]))
            self.assertEqual(answer["status"], status, answer)

    def test_critic_who_saw_an_earlier_draft_seals_no_later_input_of_the_event(self) -> None:
        self.at_stage("disclosed")
        found = self.done("intake", **{**self.kept["intake"], "input_revision": 2,
                                       "draft_digest": sha("a later draft")})
        self.refused("seal", "critic_exposed", **self.key(revision=2),
                     seal=make_seal(found["packet_digest"]))

    def test_trial_starts_only_while_its_hypothesis_is_undecided(self) -> None:
        self.at_stage("reserved")
        self.conclude()
        start = self.start_parts(self.kept["trial"])
        self.refused("start_trial", "decision_exists", **start)
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.done("start_trial", **start)
        self.conclude()
        self.unchanged("start_trial", **start)

    def test_missing_and_unknown_arguments_are_invalid(self) -> None:
        for operation in OPERATIONS:
            with self.subTest(operation):
                answer = self.do(operation, strange=1)
                self.assertEqual((answer["status"], answer["reasons"]),
                                 ("invalid", ["input_invalid"]))
        for operation in ("seal", "settle_trial", "intake", "summarize"):
            self.assertEqual(self.do(operation)["status"], "invalid")
        lost = make_sources(coverage=unproven())
        answer = self.do("intake", **self.intake_parts(sources=lost), strange=1)
        self.assertEqual((answer["status"], len(answer["escalations"])), ("invalid", 1))
        answer = self.do("intake", **self.intake_parts(sources=lost), now="soon")
        self.assertEqual((answer["status"], len(answer["escalations"])), ("invalid", 1))
        self.assertEqual(self.desk.status()["status"], "invalid")

    def test_policy_reader_that_fails_in_any_way_is_inconclusive(self) -> None:
        def failing() -> Json:
            raise KeyError(MARK)

        self.desk = review.Review(failing)
        self.assertNotIn(MARK, repr(self.silent("scan", "inconclusive", "policy_unavailable")))

    def test_parallel_writers_of_different_keys_all_succeed(self) -> None:
        cohorts = [make_cohort(cohort_id=f"cohort-{number}") for number in range(6)]
        with ThreadPoolExecutor(6) as pool:
            answers = list(pool.map(lambda cohort: self.desk.record_cohort(
                now=later(1), cohort=cohort), cohorts))
        self.assertEqual([row["status"] for row in answers], ["done"] * 6)
        self.assertEqual(len(self.records("review_cohort")), 6)

    def test_writer_that_always_loses_is_asked_to_repeat(self) -> None:
        def losing(journal: Any, *arguments: Any, **options: Any) -> Json:
            return {"status": "stale_head", "head": None}

        with mock.patch.object(retro_journal.Journal, "append", losing):
            self.refused("record_cohort", "repeat_call", cohort=make_cohort())


class SourceTests(ReviewCase):
    INTERRUPTED = {"signals": [], "inventory": None, "watermarks": [], "captures": [],
                   "expenses": [{"expense_id": "cost-9",
                                 "costs": expense("cost-9", 400)["costs"]}]}

    def interrupted(self, *names: str) -> Json:
        return {**self.INTERRUPTED, "assignments": [{
            "schema_version": 1, "kind": "assignment", "result_id": name, "release": "release-1",
            "root_result_id": name, "parent_result_id": None, "depth": 0,
            "assignment_revision": 1, "start_status": "started"} for name in names]}

    def test_interrupted_work_of_another_result_is_refused(self) -> None:
        event_id = self.signal()
        parts = {"event_id": event_id, "input_revision": 1, "observations": [observation()]}
        empty = {"envelope": None, "report": None, "coverage": None}
        for names in (("other",), ("result-1", "other")):
            self.refused("intake", "source_differs", **parts, sources={
                **empty, "interrupted": self.interrupted(*names)})
        found = self.done("intake", **parts, sources={
            **empty, "interrupted": self.interrupted("result-1")})
        self.assertEqual([row["expense_id"] for row in found["input"]["expenses"]], ["cost-9"])

    def test_interrupted_work_without_a_known_result_books_nothing(self) -> None:
        for names, links, status in ((("result-1",), (), "done"), ((), ("task-1",), "done"),
                                     (("other",), ("task-1",), "refused")):
            with self.subTest(names=names, links=links):
                self.at_stage("cohort")
                self.link(*links)
                answer = self.do("intake", **self.intake_parts(
                    sources=make_sources(interrupted=self.interrupted(*names))))
                self.assertEqual(answer["status"], status)
                if status == "refused":
                    self.assertEqual(answer["reasons"], ["source_differs"])
                    continue
                found = answer["result"]["input"]
                self.assertNotIn("cost-9", [row["expense_id"] for row in found["expenses"]])
                self.assertIn("result_unidentified", found["evidence"]["gaps"])
        self.at_stage("cohort")
        self.link("task-1")
        found = self.done("intake", **self.intake_parts(
            sources=make_sources(interrupted=self.interrupted("result-1"))))["input"]
        self.assertIn("cost-9", [row["expense_id"] for row in found["expenses"]])

    def test_results_of_other_or_unnamed_tasks_are_unknown(self) -> None:
        parts = {"input_revision": 1, "observations": [observation()], "sources": {
            "envelope": None, "report": None, "coverage": None,
            "interrupted": self.interrupted("result-1")}}
        self.register(proof("task 9"))
        for task, linked in (("task-1", "task-2"), ("task 9", "task 9")):
            with self.subTest(task):
                self.link(linked)
                found = self.done("intake", event_id=event_name(task), **parts)["input"]
                self.assertIn("result_unidentified", found["evidence"]["gaps"])
                self.assertEqual(found["expenses"], [])

    def test_notice_with_two_linked_tasks_names_none(self) -> None:
        event_id = self.signal()
        for tasks, expected in ((("task-1",), "task-1"), (("task-1", "task-2"), None)):
            self.at_stage("empty")
            event_id = self.signal()
            self.link(*tasks)
            found = self.done("intake", event_id=event_id, input_revision=1, observations=[],
                              sources={"envelope": None, "report": None, "coverage": None,
                                       "interrupted": None})
            self.assertEqual(found["input"]["subject"]["task_id"], expected)

    def test_source_of_another_project_is_refused(self) -> None:
        self.at_stage("cohort")
        covers = series.covers
        foreign = covers.sealed({**coverage_record(), "project_id": "project-9"})
        self.refused("intake", "source_differs", **self.intake_parts(
            sources=make_sources(coverage=foreign)))

    def test_readable_loss_is_warned_beside_every_malformed_part(self) -> None:
        self.at_stage("cohort")
        name = "safeguard:tester:tests:write-tests"
        lost = make_sources(coverage=unproven())
        for changes in ({"draft_digest": "bad"}, {"cohort_digest": "bad"}, {"event_id": [MARK]},
                        {"observations": [observation(), {"x": 1}]}, {"observations": MARK + " "},
                        {"forecast_link": "bad"}, {"input_revision": 0},
                        {"observations": [observation(depends_on=["nothing"])]},
                        {"sources": {"coverage": lost["coverage"], "other": 1}}):
            with self.subTest(repr(changes)[:60]):
                answer = self.silent("intake", "invalid", "input_invalid",
                                     **{**self.intake_parts(sources=lost), **changes})
                # Without its event nobody knows whether the closure was verified.
                reason = "critical_before_closure" if "event_id" in changes else "critical_risk"
                self.assertEqual(self.warnings(answer), [(reason, name)])
                self.assertNotIn(MARK, repr(answer))
        answer = self.do("intake", **self.intake_parts(
            observation("finding-7", critical="yes"), {"x": 1}))
        self.assertEqual((answer["status"], self.warnings(answer)),
                         ("invalid", [("critical_risk", "finding-7")]))
        answer = self.do("intake", **self.intake_parts(
            observation("finding-8", depends_on=[name.removeprefix("safeguard:")]), {"x": 1},
            sources=lost))
        self.assertEqual(self.warnings(answer), [("critical_risk", "finding-8"),
                                                 ("critical_risk", name)])

    def coverage(self, **lists: Any) -> list[tuple[str, str]]:
        """Read a finished coverage record with other rows. Its own check has its own suite."""
        module = importlib.import_module("obligation_coverage")
        with mock.patch.object(module, "validate_coverage"):
            found = review.read_coverage({**coverage_record(), **lists})["value"]
        return [(row["safeguard_id"], row["state"]) for row in found["safeguards"]]

    def test_every_undecided_state_of_an_obligation_is_unknown(self) -> None:
        row = coverage_record()["expected"][0]
        name = "implementer:implementation:keep-evidence"
        self.assertEqual(self.coverage(expected=[row]), [(name, "met")])
        for state in ("inconclusive", "stale", "conflicting", "pending"):
            for place in ("technical", "procedural", "reading"):
                with self.subTest(state=state, place=place):
                    self.assertEqual(self.coverage(expected=[{**row, place: state}]),
                                     [(name, "unknown")])
        self.assertEqual(self.coverage(expected=[{**row, "condition_result": "unknown",
                                                  "technical": "failed"}]), [(name, "unknown")])
        self.assertEqual(self.coverage(expected=[], conflicting=[row]), [(name, "unknown")])
        self.assertEqual(self.coverage(expected=[row], conflicting=[row]), [(name, "unknown")])

    def test_two_obligations_never_share_a_name(self) -> None:
        row = coverage_record()["expected"][0]
        first = {**row, "role": "r", "phase": "tests", "obligation_id": "tests:x",
                 "reading": "missing"}
        second = {**row, "role": "r:tests", "phase": "tests", "obligation_id": "x"}
        third = {**row, "role": "r", "phase": "tests:tests", "obligation_id": "x"}
        found = self.coverage(expected=[first, second, third])
        self.assertEqual(sorted(state for _, state in found), ["lost", "met", "met"])
        self.assertEqual(len(dict(found)), 3)
        self.assertEqual(self.coverage(expected=[{**first, "reading": "current"}, first]),
                         self.coverage(expected=[first]))

    def test_report_names_its_own_gaps_and_those_of_the_ledger(self) -> None:
        delivery_report = importlib.import_module("retro_delivery")
        ledger = importlib.import_module("economics_ledger")
        sources = make_sources()
        report = {**sources["report"], "gaps": [{"kind": "gap_of_the_report"}]}
        found = {**ledger.delivery_expenses(sources["envelope"], sources["report"]),
                 "flags": [{"kind": "gap_of_the_ledger"}]}
        with mock.patch.object(delivery_report, "validate_report"), \
                mock.patch.object(ledger, "delivery_expenses", return_value=found):
            gaps = review.read_report(sources["envelope"], report)["value"]["gaps"]
        self.assertLessEqual({"gap_of_the_report", "gap_of_the_ledger"}, set(gaps))


class ListingTests(ReviewCase):
    def test_provisional_decision_is_listed_again_when_its_reason_is_gone(self) -> None:
        for name in ("clock", "reconciliation"):
            with self.subTest(name):
                self.at_stage("cohort")
                if name == "clock":
                    self.edit_registry(clock="uncertain")
                else:
                    retro_events.Registry(self.base / "registry", project_id=PROJECT).register(
                        proof(finish="finish-2"), "2030-01-10T00:00:00Z")
                self.reach_taken()
                self.conclude(without_critic=True)
                self.assertNotIn("task-1", self.listed())
                self.edit_registry(**{"clock": "ok"} if name == "clock"
                                   else {"reconciliation": []})
                self.assertEqual(self.listed().get("task-1"), ["finding-1"])
                self.done("intake", **{**self.kept["intake"], "input_revision": 2})
                self.conclude(input_revision=2, without_critic=True)
                self.assertNotIn("task-1", self.listed())

    def test_provisional_decision_of_an_earlier_input_stays_history(self) -> None:
        self.at_stage("cohort")
        self.edit_registry(clock="uncertain")
        self.reach_taken()
        self.conclude(without_critic=True)
        self.edit_registry(clock="ok")
        self.done("intake", **{**self.kept["intake"], "input_revision": 2,
                               "observations": [observation("finding-2")]})
        self.conclude("finding-2", input_revision=2, without_critic=True)
        self.assertNotIn("task-1", self.listed())

    def listed(self) -> dict[str, list[str]]:
        return {row["task_id"]: row["undecided"] for row in self.done("scan")["closures"]}

    def test_decided_closure_with_a_new_version_is_listed(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        self.register(proof(corrections=(closures.correction("defect"),)))
        self.assertEqual(self.listed(), {"task-1": [], "task-2": []})

    def test_event_finding_exists_only_for_an_ordinary_input(self) -> None:
        self.at_stage("disclosed")
        self.refused("conclude", "finding_unknown", **self.key("event"))

    def test_correction_of_another_finish_stays_out_of_the_scope(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        self.register(proof(corrections=(
            closures.correction("defect"), closures.correction("reopened", finish="other"))))
        self.next_input()
        self.conclude(input_revision=2)
        self.done("summarize", scope_id="scope-1", inventory=["task-1"], managed=False,
                  acceptance={"state": "accepted", "evidence_digest": sha("acceptance")},
                  receipts=[])
        rows = self.records("review_summary")[0]["body"]["scope"]["closures"]
        self.assertEqual([[item["decision"] for item in row["corrections"]] for row in rows],
                         [[], ["defect"]])

    def test_decided_notice_about_a_task_belongs_to_its_summary(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        event_id = self.signal()
        self.link("task-1")
        self.done("intake", event_id=event_id, input_revision=1, observations=[observation()],
                  sources={"envelope": None, "report": None, "coverage": None,
                           "interrupted": None})
        self.conclude(event_id=event_id, without_critic=True)
        found = self.done("summarize", scope_id="scope-1", inventory=["task-1"], managed=False,
                          acceptance={"state": "accepted", "evidence_digest": sha("acceptance")},
                          receipts=[])["summary"]
        self.assertEqual({row["event_id"] for row in found["observations"]},
                         {event_name(), event_id})


class SecondAnswerTests(AuditTests):
    """An answer can be withdrawn and given again, but never by the judge of its case."""

    # The tests of the base class run once.
    locals().update({name: None for name in vars(AuditTests) if name.startswith("test_")})

    def report(self) -> Json:
        return self.do("audit_report", audit_id="audit-1")

    def test_answer_after_a_withdrawal_counts_again_and_is_paid_once(self) -> None:
        drawn = self.judged()
        cost = {**expense("audit-cost-1", 1), "case": 1}
        given = {"audit_id": "audit-1", "answer": self.answer(drawn, 0, 5), "expenses": [cost],
                 "confirmed_by": "owner-1"}
        withdrawal = {"audit_id": "audit-1", "withdrawn": content_id(given["answer"]),
                      "confirmed_by": "owner-1"}
        for _ in range(2):
            self.done("record_audit", **given)
            self.unchanged("record_audit", **given)
            answer = self.report()
            self.assertEqual((answer["result"]["report"]["missed_critical"],
                              len(answer["escalations"])), (1, 1))
            self.done("record_audit", **withdrawal)
            self.unchanged("record_audit", **withdrawal)
            self.assertEqual(self.report()["result"]["report"]["audited"], 0)
        found = self.report()["result"]
        self.assertEqual(found["report"]["expense_ids"], ["audit-cost-1"])
        self.assertEqual([(row["case"], row["depth"], row["confirmed_by"])
                          for row in found["withdrawn"]], [(1, 5, "owner-1")] * 2)
        self.assertNotIn("expense_conflict",
                         [cost["reason"] for cost in found["report"]["cost_by_depth"]])

    def test_judge_neither_confirms_nor_withdraws_an_answer_about_the_own_judgment(self) -> None:
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        for task in ("task-1", "task-2"):
            self.done("intake", **self.intake_parts(
                observation(value="12", nature="problem"), task=task, draft_digest=None))
            self.conclude(**self.key(task=task), without_critic=True)
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        given = self.answer(drawn, 0, 5)
        self.refused("record_audit", "authority_missing", audit_id="audit-1", answer=given,
                     confirmed_by="coordinator")
        self.done("record_audit", audit_id="audit-1", answer=given, confirmed_by="owner-1")
        withdrawal = {"audit_id": "audit-1", "withdrawn": content_id(given)}
        self.refused("record_audit", "authority_missing", confirmed_by="coordinator", **withdrawal)
        self.assertEqual(self.report()["result"]["withdrawn"], [])
        self.done("record_audit", confirmed_by="owner-1", **withdrawal)


class LaterFactTests(DisputeTests, RivalTests):
    """No step rests on something that a later record of the journal already contradicts."""

    # The tests of the base classes run once.
    locals().update({name: None for name in {*dir(DisputeTests), *dir(RivalTests)}
                     if name.startswith("test_")})

    ORDINARY = {"value": "10"}
    NO_SOURCES = {"envelope": None, "report": None, "coverage": None, "interrupted": None}

    def take(self, *observations: Json, revision: int = 1, **changes: Any) -> str:
        """Take an input without a draft and return the digest of its packet."""
        parts = {**self.intake_parts(*observations, draft_digest=None), **changes,
                 "input_revision": revision}
        answer = self.do("intake", **parts)
        self.assertEqual(answer["status"], "done", answer["reasons"])
        return answer["result"]["packet_digest"]

    def judge(self, packet: str, finding_id: str = "event", revision: int = 1,
              **parts: Any) -> str:
        """Seal an input, decide one of its findings and return the status."""
        self.done("seal", **self.key(revision=revision),
                  seal=make_seal(packet, critic=worker(f"critic-{revision}")))
        return self.conclude(finding_id, input_revision=revision, **parts)["decision"]["status"]

    def waits(self, reason: str, *events: str, task: str = "task-1", **changes: Any) -> Json:
        """Require a refused summary that names exactly these events."""
        answer = self.silent("summarize", "refused", reason, **self.scope(**changes))
        self.assertEqual(answer["result"]["withheld"], [
            {"reason": reason, "task_id": task, "references": [event]} for event in events])
        return answer["result"]

    def summary(self, **changes: Any) -> Json:
        return self.done("summarize", **self.scope(**changes))["summary"]

    # Latest input

    def test_every_earlier_decision_waits_for_the_latest_input(self) -> None:
        problem = {"nature": "problem"}
        for status, first, name, statement in (
                ("no_signal", self.ORDINARY, "event", {}),
                ("missing_data", {}, "finding-1", {}),
                ("local_problem", problem, "finding-1", {"cause": "reproduced"})):
            with self.subTest(status):
                self.at_stage("cohort")
                packet = self.take(observation(**first))
                self.assertEqual(self.judge(packet, name, **statement), status)
                before = self.summary()
                packet = self.take(observation(**{**first, "critical": "yes"}), revision=2)
                found = self.waits("input_not_decided", event_name())
                self.assertEqual(found["undecided"], [
                    {"event_id": event_name(), "finding_ids": ["finding-1"]}])
                self.judge(packet, "finding-1", 2)
                after = self.summary()
                self.assertEqual((after["revision"], after["predecessor"]),
                                 (2, content_id(before)))
                self.assertEqual([row["finding_id"] for row in after["observations"]],
                                 ["finding-1"])

    def test_every_finding_of_the_latest_input_needs_a_decision(self) -> None:
        self.at_stage("cohort")
        name = "safeguard:tester:tests:write-tests"
        packet = self.take(observation(value="12"), sources=make_sources(coverage=unproven()))
        self.judge(packet, "finding-1")
        self.waits("input_not_decided", event_name())
        self.conclude(name)
        self.assertEqual({row["finding_id"] for row in self.summary()["observations"]},
                         {name, "finding-1"})

    def test_conclusion_without_a_critic_ends_the_wait_for_a_decision(self) -> None:
        self.at_stage("cohort")
        self.judge(self.take(observation(**self.ORDINARY)))
        self.take(observation(critical="yes"), revision=2)
        self.waits("input_not_decided", event_name())
        self.conclude(input_revision=2, without_critic=True)
        self.waits("review_missing", event_name())
        self.judge(self.take(observation(critical="yes"), revision=3), "finding-1", 3)
        self.summary()

    def test_undecided_input_of_a_replaced_closure_has_a_way_on(self) -> None:
        self.at_stage("cohort")
        self.judge(self.take(observation(**self.ORDINARY)))
        self.take(observation(critical="yes"), revision=2)
        self.register(proof(corrections=(closures.correction("defect"),)))
        self.silent("conclude", "inconclusive", "inputs_changed", without_critic=True,
                    **self.key("finding-1", revision=2))
        self.refused("summarize", "input_not_decided", "review_missing", **self.scope())
        self.judge(self.take(observation(critical="yes"), revision=3), "finding-1", 3)
        self.summary()

    def test_replication_that_waits_is_no_undecided_input(self) -> None:
        self.at_stage("proposed")
        self.conclude()
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.assertTrue(self.done("summarize", **self.scope())["undecided"])

    def test_undecided_notice_of_a_task_holds_back_only_its_scope(self) -> None:
        self.at_stage("cohort")
        self.register(proof("task-3"))
        for task in ("task-1", "task-3"):
            packet = self.take(observation(**self.ORDINARY), sources=make_sources(task),
                               event_id=event_name(task))
            self.done("seal", **self.key(task=task), seal=make_seal(packet))
            self.conclude("event", **self.key(task=task))
        notice = self.signal()
        self.link("task-1")
        self.take(observation(critical="yes"), event_id=notice, cohort_digest=None,
                  sources=self.NO_SOURCES)
        found = self.waits("input_not_decided", notice)
        self.assertEqual([row["event_id"] for row in found["undecided"]], [notice])
        self.summary(scope_id="scope-3", inventory=["task-3"])
        self.conclude(event_id=notice, without_critic=True)
        self.assertIn(notice, [row["event_id"] for row in self.summary()["observations"]])

    def test_notice_that_loses_its_task_still_holds_back_its_first_one(self) -> None:
        self.at_stage("settled")
        self.conclude()
        notice = self.signal()
        self.link("task-1")
        self.take_notice(notice)
        self.link()
        self.take_notice(notice, 2, is_decided=False)
        self.waits("input_not_decided", notice)
        self.conclude(event_id=notice, input_revision=2, without_critic=True)
        self.summary()

    # Notices that are linked late

    def interrupted(self) -> Json:
        """Return stopped work of `result-1` that has cost 4."""
        found = SourceTests().interrupted("result-1")
        return {**self.NO_SOURCES, "interrupted": {**found, "expenses": [
            {"expense_id": "cost-1", "costs": expense("cost-1", 4)["costs"]}]}}

    def take_notice(self, notice: str, revision: int = 1, *, is_decided: bool = True) -> None:
        self.take(observation(), event_id=notice, revision=revision, cohort_digest=None,
                  sources=self.interrupted())
        if is_decided:
            self.conclude(event_id=notice, input_revision=revision, without_critic=True)

    def notices(self) -> list[tuple[str, list[str]]]:
        return [(row["event_id"], row["undecided"]) for row in self.done("scan")["signals"]]

    def amounts(self, **changes: Any) -> dict[str, str]:
        return {row["unit"]: row["value"] for row in self.summary(**changes)["totals"]}

    def test_cost_of_interrupted_work_reaches_the_summary_of_its_task(self) -> None:
        for is_decided in (True, False):
            with self.subTest(is_decided=is_decided):
                self.at_stage("cohort")
                notice = self.signal()
                self.take_notice(notice, is_decided=is_decided)
                self.judge(self.take(observation(**self.ORDINARY)))
                self.assertEqual(self.amounts(), {"unit-1": "2"})
                self.assertEqual(self.notices(),
                                 [] if is_decided else [(notice, ["finding-1"])])
                self.link("task-1")
                self.assertEqual(self.notices(), [(notice, ["finding-1"])])
                self.waits("review_missing", notice)
                self.take_notice(notice, 2, is_decided=False)
                self.assertEqual(self.notices(), [(notice, ["finding-1"])])
                self.waits("input_not_decided", notice)
                self.conclude(event_id=notice, input_revision=2, without_critic=True)
                self.assertEqual(self.notices(), [])
                self.assertEqual(self.amounts(), {"USD": "4", "unit-1": "2"})

    def test_notice_holds_back_only_the_task_that_it_is_linked_to(self) -> None:
        self.at_stage("cohort")
        notice = self.signal()
        self.take_notice(notice)
        self.judge(self.take(observation(**self.ORDINARY)))
        for number, tasks in enumerate(((), ("task-2",), ("task-1", "task-2")), 1):
            with self.subTest(tasks=tasks):
                self.link(*tasks)
                found = self.done("summarize", **self.scope(scope_id=f"scope-{number}"))
                self.assertEqual(found["unassigned"], [notice])
                self.assertEqual(self.notices(), [(notice, ["finding-1"])]
                                 if tasks == ("task-2",) else [])

    def test_event_without_a_single_task_is_named_beside_every_summary(self) -> None:
        both = ("task-1", "task-2")
        for first, then, is_decided in (
                ((), (), False), ((), both, False), (both, both, False), (both, (), True),
                (("task-2",), both, False), (("task-2",), (), False)):
            with self.subTest(first=first, then=then, is_decided=is_decided):
                self.at_stage("cohort")
                self.judge(self.take(observation(**self.ORDINARY)))
                notice = self.signal()
                self.link(*first)
                self.take(observation(critical="yes"), event_id=notice, cohort_digest=None,
                          sources=self.interrupted())
                if is_decided:
                    self.conclude(event_id=notice, without_critic=True)
                self.link(*then)
                self.assertEqual(self.done("summarize", **self.scope())["unassigned"], [notice])

    def test_event_with_a_task_is_not_unassigned(self) -> None:
        self.at_stage("cohort")
        self.judge(self.take(observation(**self.ORDINARY)))
        notice = self.signal()
        self.link("task-2")
        self.take_notice(notice, is_decided=False)
        self.assertEqual(self.done("summarize", **self.scope())["unassigned"], [])
        self.conclude(event_id=notice, without_critic=True)
        self.link("task-1", "task-2")
        self.assertEqual(self.done("summarize", **self.scope(scope_id="scope-2"))[
            "unassigned"], [])

    def test_summary_without_a_readable_registry_is_inconclusive(self) -> None:
        self.at_stage("cohort")
        self.judge(self.take(observation(**self.ORDINARY)))
        path = self.base / "registry/registry.json"
        path.write_text("{")
        self.silent("summarize", "inconclusive", "registry_damaged", **self.scope())
        with mock.patch.object(retro_events.Registry, "snapshot", side_effect=OSError):
            self.silent("summarize", "inconclusive", "registry_unavailable", **self.scope())

    def test_notice_without_a_review_is_new_work_and_holds_back_nothing(self) -> None:
        self.at_stage("cohort")
        self.judge(self.take(observation(**self.ORDINARY)))
        notice = self.signal()
        self.link("task-1")
        self.assertEqual(self.notices(), [(notice, [])])
        self.summary()

    def test_notice_that_was_counted_for_a_task_is_not_asked_for_another_one(self) -> None:
        """Two names in the reviews of one event are a conflict that no later review can end."""
        self.at_stage("cohort")
        notice = self.signal()
        self.link("task-1")
        self.take_notice(notice)
        self.link("task-2")
        self.judge(self.take(observation(**self.ORDINARY)))
        self.assertEqual(self.notices(), [])
        self.assertEqual(self.amounts(), {"USD": "4", "unit-1": "2"})

    def test_undecided_notice_that_moves_to_another_task_has_a_way_on(self) -> None:
        self.at_stage("cohort")
        notice = self.signal()
        self.link("task-2")
        self.take_notice(notice, is_decided=False)
        self.judge(self.take(observation(**self.ORDINARY)))
        self.link("task-1")
        self.waits("review_missing", notice)
        answer = self.do("summarize", **self.scope(scope_id="scope-2", inventory=["task-2"]))
        self.assertNotIn(notice, json.dumps(answer["result"]["withheld"]))
        self.take_notice(notice, 2)
        self.assertEqual(self.amounts(), {"USD": "4", "unit-1": "2"})

    # Decided inputs

    def test_seal_after_a_decision_without_a_critic_needs_a_further_input(self) -> None:
        for name, value in (("event", "10"), ("finding-1", "6")):
            with self.subTest(name):
                self.at_stage("cohort")
                packet = self.take(observation(value=value))
                first = self.conclude(name, without_critic=True)
                self.refused("seal", "decision_exists", **self.key(), seal=make_seal(packet))
                self.assertEqual(self.done("status")["conflicts"], [])
                again = self.unchanged("conclude", without_critic=True, **self.key(name))
                self.assertEqual(again, first)
                packet = self.take(observation(value=value), revision=2)
                self.judge(packet, name, 2)
                self.assertEqual(self.conflicts(), 0)
                self.assertEqual(self.records("review_decision")[-1]["body"]["decision"][
                    "verification"], "verified")
                self.summary()

    def conflicts(self) -> int:
        return len(self.records("conflict"))

    def test_seal_of_a_partly_decided_input_is_refused_as_well(self) -> None:
        self.at_stage("cohort")
        packet = self.take(observation("finding-0"), observation())
        self.conclude("finding-0", without_critic=True)
        self.refused("seal", "decision_exists", **self.key(), seal=make_seal(packet))
        self.conclude("finding-1", without_critic=True)

    def test_seal_of_a_vanished_finding_leaves_no_conflict_behind(self) -> None:
        self.at_stage("started")
        packet = self.done("intake", **{**self.kept["intake"], "input_revision": 2})[
            "packet_digest"]
        self.conclude(input_revision=2, without_critic=True)
        self.done("intake", **{**self.kept["intake"], "input_revision": 3,
                               "observations": [observation(value="10")]})
        self.settle()
        seal, key = make_seal(packet, critic=worker("critic-2")), self.key(revision=2)
        self.done("seal", **key, seal=seal)
        for flag in (False, True):
            self.refused("conclude", "decision_exists", **key, finding_id="finding-1",
                         without_critic=flag)
        self.done("disclose", **key, draft=DRAFT)
        self.done("propose", **key, finding_id="finding-1", hypothesis=make_hypothesis(seal))
        self.assertEqual(self.conclude(input_revision=2)["decision"]["status"], "refuted")

    def test_opened_finding_without_a_critic_goes_on_with_a_further_input(self) -> None:
        self.at_stage("started")
        packet = self.done("intake", **{**self.kept["intake"], "input_revision": 2})[
            "packet_digest"]
        self.conclude(input_revision=2, without_critic=True)
        self.settle()
        self.refused("seal", "decision_exists", **self.key(revision=2),
                     seal=make_seal(packet, critic=worker("critic-2")))
        self.assertEqual(self.gaps(), ["result_not_decided"])
        packet = self.done("intake", **{**self.kept["intake"], "input_revision": 3})[
            "packet_digest"]
        seal, key = make_seal(packet, critic=worker("critic-2")), self.key(revision=3)
        self.done("seal", **key, seal=seal)
        self.done("disclose", **key, draft=DRAFT)
        self.done("propose", **key, finding_id="finding-1", hypothesis=make_hypothesis(seal))
        self.assertEqual(self.conclude(input_revision=3)["decision"]["status"], "refuted")
        self.assertEqual(self.gaps(), [])
        self.summary()

    def test_repeated_conclusion_with_another_duration_is_unchanged(self) -> None:
        for first, second in ((5, 6), (None, 6), (5, None)):
            with self.subTest(first=first, second=second):
                self.at_stage("disclosed")
                saved = self.conclude(duration_ms=first)
                again = self.unchanged("conclude", duration_ms=second, **self.key("finding-1"))
                self.assertEqual(again, saved)
        for wrong in (True, -1, "5"):
            self.silent("conclude", "invalid", "input_invalid", duration_ms=wrong,
                        **self.key("finding-1"))
        answer = self.do("conclude", **self.key("finding-1"), remedy=True, duration_ms=7)
        self.assertEqual((answer["status"], self.conflicts()), ("conflict", 1))

    def test_flag_without_a_critic_changes_nothing_beside_a_seal(self) -> None:
        for first in (False, True):
            with self.subTest(first=first):
                self.at_stage("disclosed")
                saved = self.conclude(without_critic=first)
                for flag in (first, not first):
                    self.assertEqual(self.unchanged("conclude", **self.key("finding-1"),
                                                    without_critic=flag), saved)
                answer = self.do("conclude", **self.key("finding-1"), remedy=True,
                                 without_critic=not first)
                self.assertEqual((answer["status"], self.conflicts()), ("conflict", 1))

    def test_decision_without_a_critic_is_not_repeated_as_a_sealed_one(self) -> None:
        self.at_stage("taken")
        saved = self.conclude(without_critic=True)
        self.refused("conclude", "decision_exists", **self.key("finding-1"))
        self.assertEqual(self.unchanged("conclude", **self.key("finding-1"),
                                        without_critic=True), saved)
        self.assertEqual(self.done("status")["conflicts"], [])

    # Limits of a cohort and of a hypothesis

    def with_limits(self, budget: Json | None = None, remaining: int = 10,
                    *observations: Json) -> None:
        """Reach a hypothesis whose cohort and own limit are given."""
        self.at_stage("empty")
        cohort = make_cohort(budget=budget or money(100))
        self.done("record_cohort", cohort=cohort)
        self.kept["cohort"] = cohort
        self.kept["intake"] = self.intake_parts(*observations,
                                                cohort_digest=content_id(cohort))
        self.kept["packet_digest"] = self.done("intake", **self.kept["intake"])["packet_digest"]
        self.reach_sealed()
        self.reach_disclosed()
        self.kept["hypothesis"] = make_hypothesis(self.kept["seal"], remaining_trials=remaining)
        self.done("propose", **self.key("finding-1"), hypothesis=self.kept["hypothesis"])

    def limited(self, number: int, cap: Any = 5, **changes: Any) -> Json:
        """Return a trial of the limited cohort. The first one is the original."""
        plan = make_trial_plan(self.kept["hypothesis"], content_id(self.kept["cohort"]),
                               make_request(), f"task {number}", cap=money(cap))
        return {**self.key("finding-1"), "plan": plan, "grant": make_grant(plan),
                "role": "replication" if number else "original", **changes}

    def test_held_and_spent_amounts_of_a_cohort_stay_within_its_budget(self) -> None:
        self.with_limits(money(9))
        first = self.limited(0)
        self.done("reserve_trial", **first)
        self.unchanged("reserve_trial", **first)
        self.refused("reserve_trial", "cohort_budget_exhausted", **self.limited(1))
        self.done("reserve_trial", **self.limited(1, 4))
        self.refused("reserve_trial", "cohort_budget_exhausted", **self.limited(2, 1))
        self.done("start_trial", **self.start_parts(first))
        self.done("settle_trial", **self.settlement_parts(first))
        self.refused("reserve_trial", "cohort_budget_exhausted", **self.limited(2, 3))
        self.done("reserve_trial", **self.limited(2, 2))

    def test_released_trial_gives_its_hold_back_to_the_cohort(self) -> None:
        self.with_limits(money(5), remaining=1)
        first = self.limited(0)
        self.done("reserve_trial", **first)
        self.refused("reserve_trial", "cohort_budget_exhausted", "hypothesis_trials_exhausted",
                     **self.limited(1))
        self.done("release_trial", trial_id=trial_name(first["plan"]), proof_digest=sha("proof"),
                  reason="It never started.")
        self.done("reserve_trial", **self.limited(1))

    def test_start_needs_the_budget_of_its_cohort_after_an_overrun(self) -> None:
        self.with_limits(money(10))
        first, second, third = self.limited(0), self.limited(1), self.limited(2, 1)
        self.done("reserve_trial", **first)
        self.done("reserve_trial", **second)
        self.done("start_trial", **self.start_parts(first))
        self.unchanged("start_trial", **self.start_parts(first))
        self.done("settle_trial", **self.settlement_parts(first, amount=9))
        [debt] = self.done("status")["debts"]
        self.policy["trial_budget"] = make_budget(100, revision=2, accepted_debts=[
            {"trial_id": debt["trial_id"], "debt": debt["debt"],
             "evidence_digest": sha("ruling")}])
        self.refused("start_trial", "cohort_budget_exhausted", **self.start_parts(second))
        self.done("release_trial", trial_id=trial_name(second["plan"]),
                  proof_digest=sha("proof"), reason="It never started.")
        self.done("reserve_trial", **third)
        self.done("start_trial", **self.start_parts(third))

    def test_later_input_can_take_another_cohort_that_was_frozen_before_the_event(self) -> None:
        """The budget belongs to the cohort, also if two of them have the same content."""
        self.with_limits(money(5))
        self.at_stage("empty")
        cohorts = [make_cohort(cohort_id=f"cohort-{number}", budget=money(5))
                   for number in (1, 2, 3)]
        for cohort in cohorts[:2]:
            self.done("record_cohort", cohort=cohort)
        for revision, cohort in enumerate(cohorts[:2], 1):
            self.kept["cohort"] = cohort
            packet = self.take(revision=revision, cohort_digest=content_id(cohort))
            seal = make_seal(packet, critic=worker(f"critic-{revision}"))
            key = self.key("finding-1", revision=revision)
            self.done("seal", **self.key(revision=revision), seal=seal)
            self.kept["hypothesis"] = make_hypothesis(seal)
            self.done("propose", **key, hypothesis=self.kept["hypothesis"])
            self.done("reserve_trial", **{**self.limited(revision), **key})
            self.refused("reserve_trial", "cohort_budget_exhausted",
                         **{**self.limited(revision + 2, 1), **key})
        self.done("record_cohort", cohort=cohorts[2])
        self.refused("intake", "cohort_not_frozen", **{
            **self.intake_parts(draft_digest=None, cohort_digest=content_id(cohorts[2])),
            "input_revision": 3})

    def test_budget_of_a_cohort_that_cannot_be_compared_refuses(self) -> None:
        for change in ({"unit": "EUR"}, {"basis": "list-price"}):
            with self.subTest(change):
                self.with_limits({**money(100), **change})
                self.refused("reserve_trial", "basis_mismatch", **self.limited(0))
                self.conclude()

    def test_trials_of_every_event_count_for_their_own_cohort(self) -> None:
        other = make_cohort(cohort_id="cohort-2", budget=money(5))
        for name, budget, second, reasons in (
                ("too much", 9, None, ["cohort_budget_exhausted"]), ("enough", 10, None, []),
                ("another cohort", 5, other, [])):
            with self.subTest(name):
                self.with_limits(money(budget), remaining=1)
                self.done("reserve_trial", **self.limited(0))
                self.register(proof("task-3"))
                if second is not None:
                    self.kept["cohort"] = second
                    self.done("record_cohort", cohort=second)
                key = self.key(task="task-3")
                packet = self.done("intake", **self.intake_parts(
                    task="task-3", cohort_digest=content_id(self.kept["cohort"])))
                seal = make_seal(packet["packet_digest"], critic=worker("critic-2"))
                self.done("seal", **key, seal=seal)
                self.done("disclose", **key, draft=DRAFT)
                self.kept["hypothesis"] = make_hypothesis(seal, remaining_trials=1)
                self.done("propose", **key, finding_id="finding-1",
                          hypothesis=self.kept["hypothesis"])
                answer = self.do("reserve_trial", **{**self.limited(1), **key})
                self.assertEqual(answer["reasons"], reasons)

    def test_trials_of_another_finding_use_none_of_this_one(self) -> None:
        self.with_limits(None, 1, observation("finding-0"), observation())
        other = {"finding_id": "finding-0"}
        self.done("propose", **self.key("finding-0"), hypothesis=self.kept["hypothesis"])
        self.done("reserve_trial", **self.limited(0, **other))
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(1, **other))
        self.done("reserve_trial", **self.limited(1))

    def test_hypothesis_without_a_remaining_trial_needs_a_changed_one(self) -> None:
        self.with_limits(remaining=0)
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(0))
        for revision, remaining in ((2, 0), (3, 1), (4, 10)):
            self.propose_again(revision, remaining)
            self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(0))
        self.propose_again(5, 1, forecast="The cost halves.")
        self.done("reserve_trial", **self.limited(0))
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(1))

    def test_no_order_of_statements_permits_more_than_the_smallest_open_one(self) -> None:
        for numbers, permitted in (
                ((1, 1, 2, 1, 1, 2, 1, 2), (1, 0, 0, 0, 0, 0, 0, 0)),
                ((3, 1, 3), (3, 0, 0)), ((3, 9, 3), (3, 0, 0))):
            with self.subTest(numbers=numbers):
                self.with_limits(remaining=numbers[0])
                number, found = 0, []
                for revision, remaining in enumerate(numbers, 1):
                    if revision > 1:
                        self.propose_again(revision, remaining)
                    before = number
                    while self.do("reserve_trial", **self.limited(number))["status"] == "done":
                        number += 1
                    found.append(number - before)
                self.assertEqual(tuple(found), permitted)

    def test_lower_statement_counts_from_its_own_record(self) -> None:
        self.with_limits(remaining=4)
        self.done("reserve_trial", **self.limited(0))
        self.propose_again(2, 1)
        self.propose_again(3, 8)
        self.done("reserve_trial", **self.limited(1))
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(2))

    def propose_again(self, revision: int, remaining: int, **changes: Any) -> None:
        self.kept["hypothesis"] = {**self.kept["hypothesis"], "revision": revision,
                                   "remaining_trials": remaining, **changes}
        self.done("propose", **self.key("finding-1"), hypothesis=self.kept["hypothesis"])

    def test_repeated_statement_renews_no_trial(self) -> None:
        """Neither an equal number nor another one gives back a trial that was used."""
        self.with_limits(remaining=2)
        self.done("reserve_trial", **self.limited(0))
        self.propose_again(2, 2, evidence_digests=[sha("later evidence")])
        self.done("reserve_trial", **self.limited(1))
        old = self.kept["hypothesis"]["forecast"]
        self.propose_again(3, 2, forecast="The cost halves.")
        self.done("reserve_trial", **self.limited(2))
        self.propose_again(4, 2, forecast=old)
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(3))
        self.propose_again(5, 1)
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(3))

    def test_accepted_trial_needs_no_limit_but_counts_for_the_next_one(self) -> None:
        self.with_limits(money(1), remaining=0)
        trial = self.limited(0)
        roles = {name: name for name in ("critic", "coordinator", "author")}
        row = trials.admit_trial(
            [], budget=make_budget(), plan=trial["plan"], grant=trial["grant"], roles=roles,
            signal={"trial": "eligible", "current": True, "evidence_digest": sha("signal")},
            now=later(50))["row"]
        self.done("import_trials", rows=[row], origin="register-b")
        self.done("reserve_trial", **trial)
        self.unchanged("reserve_trial", **trial)
        self.propose_again(2, 1, forecast="The cost halves.")
        self.refused("reserve_trial", "cohort_budget_exhausted", **self.limited(1, 1))
        self.with_limits(remaining=1)
        self.done("import_trials", rows=[row], origin="register-b")
        self.done("reserve_trial", **self.limited(0))
        self.refused("reserve_trial", "hypothesis_trials_exhausted", **self.limited(1))

    def test_opened_finding_takes_its_hypothesis_again_although_both_limits_are_used(self
                                                                                     ) -> None:
        self.with_limits(money(5), remaining=1)
        trial = self.limited(0)
        self.done("reserve_trial", **trial)
        self.done("start_trial", **self.start_parts(trial))
        self.conclude()
        self.kept["trial"] = trial
        self.settle()
        self.propose_again(2, 1)
        self.assertEqual(self.conclude()["decision"]["status"], "refuted")
        self.assertEqual(self.gaps(), [])

    # Rivals

    def test_rival_between_reading_and_saving_never_passes_a_guard(self) -> None:
        ordinary = observation(**self.ORDINARY)

        def seal() -> Json:
            packet = self.take(ordinary)
            return self.meanwhile("seal", {**self.key(), "seal": make_seal(packet)}, (
                "conclude", {**self.key("event"), "without_critic": True}))

        def summarize() -> Json:
            self.judge(self.take(ordinary))
            critical = self.intake_parts(observation(critical="yes"), draft_digest=None)
            return self.meanwhile("summarize", self.scope(),
                                  ("intake", {**critical, "input_revision": 2}))

        def reserve(budget: Any, remaining: int) -> Json:
            self.with_limits(money(budget), remaining)
            return self.meanwhile("reserve_trial", self.limited(1),
                                  ("reserve_trial", self.limited(0)))

        for name, run, reason, kind, count in (
                ("seal", seal, "decision_exists", "critic_seal", 0),
                ("summary", summarize, "input_not_decided", "review_summary", 0),
                ("cohort", lambda: reserve(9, 10), "cohort_budget_exhausted",
                 "trial_reservation", 1),
                ("hypothesis", lambda: reserve(100, 1), "hypothesis_trials_exhausted",
                 "trial_reservation", 1)):
            with self.subTest(name):
                self.at_stage("cohort")
                self.refuses(run(), reason)
                self.assertEqual(len(self.records(kind)), count)

    def test_rival_conclusion_with_another_duration_is_a_repeat(self) -> None:
        self.at_stage("disclosed")
        answer = self.meanwhile("conclude", {**self.key("finding-1"), "duration_ms": 5}, (
            "conclude", {**self.key("finding-1"), "duration_ms": 6}))
        self.assertEqual((answer["status"], self.conflicts()), ("unchanged", 0))
        self.assertEqual(answer["result"]["decision"]["duration_ms"], known(6))


class AuditMissTests(AuditTests, LaterFactTests):
    """An audit has the independence of a seal, and what it has found reaches every reader."""

    # The tests of the base classes run once.
    locals().update({name: None for name in {*dir(AuditTests), *dir(LaterFactTests)}
                     if name.startswith("test_")})

    ROLES = ("author", "coordinator", "experimenter")

    def audited(self, depth: int = 5, **changes: Any) -> Json:
        """Decide an ordinary event, audit it with this depth and return the drawn packets."""
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        self.judge(self.take(observation(**self.ORDINARY)))
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.given = {**self.answer(drawn, 0, depth), **changes}
        self.confirm_answer(self.given)
        return drawn

    def confirm_answer(self, answer: Json) -> None:
        self.done("record_audit", audit_id="audit-1", answer=answer, confirmed_by=(
            None if answer["confirmation_digest"] is None else "owner-1"))

    def withdraw(self, answer: Json) -> None:
        self.done("record_audit", audit_id="audit-1", withdrawn=content_id(answer),
                  confirmed_by="owner-1")

    def misses(self) -> list[int]:
        """Return the depths of the listed misses, which open their event in every listing."""
        found, scanned = self.done("status"), self.done("scan")
        listed = found.get("audit_misses")
        self.assertIsNotNone(listed, "the status names no audit")
        self.assertEqual(scanned["audit_misses"], listed)
        names = [["event"]] if listed else []
        self.assertEqual([row["finding_ids"] for row in found["undecided"]
                          if row["event_id"] == event_name()], names)
        self.assertEqual([row["undecided"] for row in scanned["closures"]
                          if row["task_id"] == "task-1"], names)
        return [row["depth"] for row in listed]

    # Independence

    def test_nobody_with_a_role_gets_a_packet_or_gives_an_answer(self) -> None:
        drawn = self.judged()
        for role in self.ROLES:
            same_session = {**worker("somebody"), "session_digest": worker(role)["session_digest"]}
            same_name = {**worker("somebody"), "worker_id": role}
            for reviewer in (worker(role), same_session, same_name):
                with self.subTest(reviewer=reviewer):
                    self.refused("draw_audit", "critic_not_independent", audit_id="audit-1",
                                 reviewer=reviewer)
                    for depth in (2, 5, None):
                        answer = self.refused(
                            "record_audit", "critic_not_independent", audit_id="audit-1",
                            answer={**self.answer(drawn, 0, depth), "reviewer": reviewer},
                            confirmed_by=depth and "owner-1")
                        self.assertEqual(len(answer["escalations"]), int(depth == 5))
        self.policy["roles"]["experimenter"] = None
        self.done("record_audit", audit_id="audit-1", confirmed_by="owner-1",
                  answer={**self.answer(drawn), "reviewer": worker("experimenter")})

    def test_draw_is_not_saved_for_a_reviewer_with_a_role(self) -> None:
        self.judged()
        self.audited_twice = make_audit_plan(audit_id="audit-2", start=later(2010),
                                             end=later(2020), frozen_at=later(2005))
        self.minute = 2005
        self.done("freeze_audit", plan=self.audited_twice)
        self.refused("draw_audit", "critic_not_independent", audit_id="audit-2",
                     now=later(2030), reviewer=worker("author"))
        self.done("draw_audit", audit_id="audit-2", now=later(2030))

    def test_answer_of_a_worker_who_has_a_role_is_shown_and_not_counted(self) -> None:
        drawn = self.judged()
        given = self.answer(drawn, 0, 3)
        parts = {"audit_id": "audit-1", "answer": given, "confirmed_by": "owner-1",
                 "expenses": [{**expense("audit-cost-1", 1), "case": 1}]}
        self.done("record_audit", **parts)
        found = self.done("audit_report", audit_id="audit-1")
        self.assertEqual((found["report"]["audited"], found.get("not_counted")), (1, []))
        for role in self.ROLES:
            with self.subTest(role):
                self.policy["roles"] = {**make_policy(self.base)["roles"],
                                        role: worker("auditor")}
                found = self.done("audit_report", audit_id="audit-1")
                report = found["report"]
                audit.validate_report(report)
                self.assertEqual((report["audited"], report["missed"], report["unresolved"]),
                                 (0, 0, 2))
                self.assertEqual(report["expense_ids"], ["audit-cost-1"])
                self.assertEqual(found["not_counted"], [{
                    "case": 1, "depth": 3, "answer_digest": content_id(given),
                    "reason": "critic_not_independent"}])
        self.policy["roles"] = make_policy(self.base)["roles"]
        self.unchanged("record_audit", **parts)

    # Confirmed misses

    def test_confirmed_miss_opens_its_event_until_a_later_input_is_decided(self) -> None:
        for depth in (3, 5):
            with self.subTest(depth=depth):
                self.audited(depth)
                judged = self.records("review_decision")
                self.assertEqual(self.misses(), [depth])
                [row] = self.done("status")["audit_misses"]
                self.assertEqual(row, {
                    "audit_id": "audit-1", "case": 1, "answer_digest": content_id(self.given),
                    **self.key("event"), "judged_depth": 1, "depth": depth})
                self.waits("audit_miss_confirmed", event_name())

                packet = self.take(observation(critical="yes"), revision=2)
                found = self.done("status")
                self.assertEqual(len(found["audit_misses"]), 1)
                self.assertEqual(found["undecided"], [
                    {"event_id": event_name(), "finding_ids": ["finding-1", "event"]}])
                answer = self.refused("summarize", "audit_miss_confirmed", "input_not_decided",
                                      **self.scope())
                self.assertEqual(len(answer["result"]["withheld"]), 2)
                self.judge(packet, "finding-1", 2)
                self.assertEqual(self.misses(), [])
                self.summary()
                self.assertEqual(self.records("review_decision")[:1], judged)
                report = self.done("audit_report", audit_id="audit-1")["report"]
                self.assertEqual((report["audited"], report["missed"]), (1, 1))

    def test_answer_that_shows_no_confirmed_miss_opens_nothing(self) -> None:
        for name, depth, changes in (
                ("equal", 1, {}), ("unknown", None, {}),
                ("not confirmed", 5, {"confirmation_digest": None})):
            with self.subTest(name):
                self.audited(depth, **changes)
                self.assertEqual(self.misses(), [])
                self.summary()

    def test_withdrawn_miss_has_no_effect_until_it_is_given_again(self) -> None:
        drawn = self.audited()
        second = {**self.answer(drawn, 0, 4), "reviewer": worker("auditor-2")}
        self.confirm_answer(second)
        self.assertEqual(self.misses(), [5, 4])
        self.withdraw(self.given)
        self.assertEqual(self.misses(), [4])
        self.withdraw(second)
        self.assertEqual(self.misses(), [])
        self.summary()
        self.confirm_answer(self.given)
        self.assertEqual(self.misses(), [5])
        self.waits("audit_miss_confirmed", event_name())

    def test_saved_summary_stays_and_the_next_one_waits(self) -> None:
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        self.judge(self.take(observation(**self.ORDINARY)))
        first = self.summary()
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.confirm_answer(self.answer(drawn, 0, 5))
        self.waits("audit_miss_confirmed", event_name())
        self.assertEqual(self.records("review_summary")[0]["body"]["summary"], first)

    def reviewed_twice(self, depth: int, name: str = "event", **changes: Any) -> Json:
        """Decide a second input before an audit of the first one is confirmed."""
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        self.judge(self.take(observation(**self.ORDINARY)))
        self.minute = 1500
        self.judge(self.take(observation(**{**self.ORDINARY, **changes}), revision=2), name, 2)
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.confirm_answer(self.answer(drawn, 0, depth))
        return self.answer(drawn, 0, depth)

    def test_miss_opens_its_event_although_a_later_input_was_decided_before(self) -> None:
        self.reviewed_twice(5)
        self.assertEqual(self.misses(), [5])
        self.waits("audit_miss_confirmed", event_name())
        self.judge(self.take(observation(**self.ORDINARY), revision=3), "event", 3)
        self.assertEqual(self.misses(), [])
        self.summary()

    def test_later_input_that_was_deep_enough_before_closes_a_miss(self) -> None:
        for depth, is_open in ((4, False), (5, False)):
            with self.subTest(depth=depth):
                self.reviewed_twice(depth, "finding-1", critical="yes")
                self.assertEqual(bool(self.done("status")["audit_misses"]), is_open)
                self.summary()
        self.reviewed_twice(5, "finding-1", value="12")
        judged = self.records("review_decision")[-1]["body"]["decision"]["depth"]
        self.assertLess(judged, 5)
        self.assertEqual(len(self.done("status")["audit_misses"]), 1)
        self.reviewed_twice(judged, "finding-1", value="12")
        self.assertEqual(self.done("status")["audit_misses"], [])

    def test_miss_that_is_given_again_needs_a_decision_after_it(self) -> None:
        self.audited()
        self.withdraw(self.given)
        self.judge(self.take(observation(**self.ORDINARY), revision=2), "event", 2)
        self.assertEqual(self.misses(), [])
        self.confirm_answer(self.given)
        self.assertEqual(self.misses(), [5])
        self.judge(self.take(observation(**self.ORDINARY), revision=3), "event", 3)
        self.assertEqual(self.misses(), [])

    def test_later_hypothesis_of_the_same_input_leaves_the_miss_open(self) -> None:
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        packet = self.take(observation(value="12"))
        self.judge(packet, "finding-1")
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.confirm_answer(self.answer(drawn, 0, 5))
        seal = self.records("critic_seal")[-1]["body"]["seal"]
        self.done("propose", **self.key("finding-1"), hypothesis=make_hypothesis(seal))
        self.conclude()
        self.waits("audit_miss_confirmed", event_name())
        self.assertEqual(self.done("status")["undecided"], [
            {"event_id": event_name(), "finding_ids": ["finding-1"]}])

    def test_miss_stays_open_when_its_auditor_gets_a_role(self) -> None:
        self.audited()
        self.policy["roles"]["author"] = worker("auditor")
        self.assertEqual(self.misses(), [5])
        self.waits("audit_miss_confirmed", event_name())

    def test_later_input_of_another_event_closes_no_miss(self) -> None:
        self.audited()
        self.register(proof("task-3"))
        for revision in (1, 2):
            self.take(observation(critical="yes"), sources=make_sources("task-3"),
                      event_id=event_name("task-3"), revision=revision)
            self.conclude(event_id=event_name("task-3"), input_revision=revision,
                          without_critic=True)
        self.assertEqual([row["depth"] for row in self.done("status")["audit_misses"]], [5])

    def test_miss_of_another_task_holds_back_nothing(self) -> None:
        self.audited()
        self.register(proof("task-3"))
        packet = self.take(observation(**self.ORDINARY), sources=make_sources("task-3"),
                           event_id=event_name("task-3"))
        self.done("seal", **self.key(task="task-3"), seal=make_seal(packet))
        self.conclude("event", **self.key(task="task-3"))
        self.summary(scope_id="scope-3", inventory=["task-3"])
        self.waits("audit_miss_confirmed", event_name(), inventory=["task-1", "task-3"])

    def test_miss_of_a_notice_is_listed_and_waits_only_with_its_task(self) -> None:
        self.at_stage("cohort")
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        notice = self.signal()
        self.take_notice(notice)
        self.minute = 1200
        self.judge(self.take(observation(**self.ORDINARY)))
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.confirm_answer(self.answer(drawn, 0, 5))
        self.assertEqual(self.notices(), [(notice, ["finding-1"])])
        self.assertEqual(self.done("summarize", **self.scope())["unassigned"], [notice])
        self.link("task-1")
        self.refused("summarize", "audit_miss_confirmed", "review_missing", **self.scope())
        self.take_notice(notice, 2)
        self.assertEqual(self.notices(), [])
        self.assertEqual(self.amounts(), {"USD": "4", "unit-1": "2"})

    def test_miss_is_readable_under_a_disabled_policy(self) -> None:
        self.audited()
        self.policy["enabled"] = False
        self.assertEqual(len(self.done("status").get("audit_misses", [])), 1)

    def test_miss_that_a_rival_confirms_holds_back_the_summary(self) -> None:
        drawn = self.audited(1)
        miss = {**self.answer(drawn, 0, 5), "reviewer": worker("auditor-2")}
        self.refuses(self.meanwhile("summarize", self.scope(), (
            "record_audit", {"audit_id": "audit-1", "answer": miss, "confirmed_by": "owner-1"}),
            at=3000), "audit_miss_confirmed")
        self.assertEqual(self.records("review_summary"), [])


class EventTaskTests(AuditMissTests):
    """An event keeps the first task that a decision has named, wherever its result is linked."""

    # The tests of the base classes run once.
    locals().update({name: None for name in dir(AuditMissTests) if name.startswith("test_")})

    LINKS = ((), ("task-1",), ("task-3",), ("task-1", "task-3"))

    def two_tasks(self) -> str:
        """Review the closures of two tasks and return the notice of an open result."""
        self.at_stage("cohort")
        self.register(proof("task-3"))
        for task in ("task-1", "task-3"):
            packet = self.take(observation(**self.ORDINARY), sources=make_sources(task),
                               event_id=event_name(task))
            self.done("seal", **self.key(task=task), seal=make_seal(packet))
            self.conclude("event", **self.key(task=task))
        return self.signal()

    def named(self, notice: str) -> list[str | None]:
        """Return the task of every decision about a notice."""
        return [row["body"]["decision"]["subject"]["task_id"]
                for row in self.records("review_decision")
                if row["body"]["decision"]["event_id"] == notice]

    def moved(self, notice: str) -> list[tuple[str, list[str]]]:
        rows = self.done("scan").get("moved_tasks")
        self.assertIsNotNone(rows, "the scan names no event with another task")
        self.assertTrue(all(row["event_id"] == notice for row in rows))
        return [(row["task_id"], row["registry_tasks"]) for row in rows]

    def finish(self, notice: str) -> None:
        """Take and decide a listed notice again, and require a summary of every scope."""
        revision = len([row for row in self.records("review_input") if row["key"] == notice])
        while notice in dict(self.notices()):
            revision += 1
            self.assertLess(revision, 9, "the review of the notice does not end")
            self.take_notice(notice, revision)
        names = set(self.named(notice)) - {None}
        self.assertLessEqual(len(names), 1)
        for number, inventory in enumerate((["task-1"], ["task-3"], ["task-1", "task-3"]), 1):
            answer = self.do("summarize", **self.scope(
                scope_id=f"scope-{number}", inventory=inventory))
            self.assertIn(answer["status"], ("done", "unchanged"), answer["reasons"])
            found = answer["result"]
            costs = {row["unit"]: row["value"] for row in found["summary"]["totals"]}
            self.assertEqual(costs.get("USD"), "4" if names.intersection(inventory) else None)
            self.assertEqual(found["unassigned"], [] if names else [notice])

    def test_every_change_of_a_link_ends_in_the_summaries_of_both_tasks(self) -> None:
        notice = self.two_tasks()
        begun = read_tree(self.base)
        for first in self.LINKS:
            for is_decided in (True, False):
                for then in self.LINKS:
                    with self.subTest(first=first, is_decided=is_decided, then=then):
                        write_tree(self.base, begun)
                        self.link(*first)
                        self.take_notice(notice, is_decided=is_decided)
                        self.link(*then)
                        self.finish(notice)

    def test_later_input_keeps_the_first_task_through_every_move(self) -> None:
        notice = self.two_tasks()
        self.link("task-1")
        self.take_notice(notice)
        self.assertEqual(self.moved(notice), [])
        for revision, tasks in enumerate((("task-3",), ("task-1", "task-3"), (), ("task-1",),
                                          ("task-3",)), 2):
            with self.subTest(tasks=tasks):
                self.link(*tasks)
                row = {"event_id": notice, "task_id": "task-1", "registry_tasks": list(tasks)}
                rows = [] if tasks == ("task-1",) else [row]
                parts = {**self.intake_parts(draft_digest=None), "event_id": notice,
                         "input_revision": revision, "cohort_digest": None,
                         "sources": self.interrupted()}
                answer = self.done("intake", **parts)
                self.assertEqual(answer["input"]["subject"]["task_id"], "task-1")
                self.assertEqual(answer["moved_tasks"], rows)
                self.assertEqual(self.unchanged("intake", **parts), answer)
                self.assertEqual(self.moved(notice), [
                    ("task-1", list(tasks))] if rows else [])
                self.conclude(event_id=notice, input_revision=revision, without_critic=True)
                self.finish(notice)
        self.assertEqual(set(self.named(notice)), {"task-1"})

    def test_summary_names_a_moved_event_of_either_task(self) -> None:
        notice = self.two_tasks()
        self.link("task-1")
        self.take_notice(notice)
        self.link("task-3")
        self.register(proof("task-4"))
        for number, (tasks, is_named) in enumerate((
                (["task-1"], True), (["task-3"], True), (["task-1", "task-3"], True)), 1):
            found = self.done("summarize", **self.scope(
                scope_id=f"scope-{number}", inventory=tasks))
            self.assertEqual(found.get("moved_tasks"), [
                {"event_id": notice, "task_id": "task-1", "registry_tasks": ["task-3"]}])
        answer = self.do("summarize", **self.scope(scope_id="scope-4", inventory=["task-4"]))
        self.assertEqual(answer["result"]["moved_tasks"], [])

    def test_input_names_only_its_own_move_and_only_tasks_with_a_name(self) -> None:
        self.at_stage("cohort")
        self.register(proof("task 5"))
        self.register(proof("task-3"))
        first, second = self.signal(), self.signal("result-2")
        self.link("task-1")
        links = self.registry()["links"]
        self.edit_registry(links=[*links, {**links[0], "result_id": "result-2"}])
        for notice in (first, second):
            self.take(observation(), event_id=notice, cohort_digest=None,
                      sources=self.NO_SOURCES)
            self.conclude(event_id=notice, without_critic=True)
        self.link("task-3", "task 5")
        links = self.registry()["links"]
        self.edit_registry(links=[*links, *({**row, "result_id": "result-2"} for row in links)])
        rows = {notice: {"event_id": notice, "task_id": "task-1", "registry_tasks": ["task-3"]}
                for notice in (first, second)}
        self.assertCountEqual(self.done("scan")["moved_tasks"], rows.values())
        parts = {**self.intake_parts(draft_digest=None, sources=self.NO_SOURCES),
                 "event_id": second, "input_revision": 2, "cohort_digest": None}
        self.assertEqual(self.done("intake", **parts)["moved_tasks"], [rows[second]])

    def test_decided_input_stays_current_when_its_link_moves(self) -> None:
        """A second finding of the same input is decided for the task of the first one."""
        notice = self.two_tasks()
        self.link("task-1")
        self.take(observation("finding-0"), observation(), event_id=notice, cohort_digest=None,
                  sources=self.interrupted())
        self.conclude("finding-0", event_id=notice, without_critic=True)
        self.link("task-3")
        self.conclude("finding-1", event_id=notice, without_critic=True)
        self.assertEqual(self.named(notice), ["task-1", "task-1"])
        self.finish(notice)

    def test_miss_of_a_moved_event_is_closed_by_a_further_input(self) -> None:
        self.at_stage("empty")
        self.register(proof("task-3"))
        self.done("record_cohort", cohort=make_cohort())
        self.done("freeze_audit", plan=make_audit_plan())
        self.minute = 20
        notice = self.signal()
        self.link("task-1")
        self.take_notice(notice)
        self.minute = 2000
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=worker("auditor"))
        self.confirm_answer(self.answer(drawn, 0, 5))
        for task in ("task-1", "task-3"):
            packet = self.take(observation(**self.ORDINARY), sources=make_sources(task),
                               event_id=event_name(task))
            self.done("seal", **self.key(task=task), seal=make_seal(packet))
            self.conclude("event", **self.key(task=task))
        self.link("task-3")
        self.waits("audit_miss_confirmed", notice)
        self.finish(notice)
        self.assertEqual(self.done("status")["audit_misses"], [])

    def test_no_trial_runs_for_an_event_whose_task_can_change(self) -> None:
        """Only a finished task permits a trial, and the task of a finish never changes."""
        notice = self.two_tasks()
        self.link("task-1")
        key = {**self.key(), "event_id": notice}
        for revision, critical in ((1, "no"), (2, "yes")):
            key["input_revision"] = revision
            packet = self.take(observation(critical=critical), event_id=notice,
                               revision=revision, sources=self.NO_SOURCES)
            seal = make_seal(packet, critic=worker(f"critic-{revision}"))
            self.done("seal", **key, seal=seal)
            hypothesis = make_hypothesis(seal)
            self.done("propose", **key, finding_id="finding-1", hypothesis=hypothesis)
            trial = {**self.trial_parts(hypothesis=hypothesis), **key, "finding_id": "finding-1"}
            trial["grant"] = make_grant(trial["plan"], safe_case=sha("safe case"))
            self.refused("reserve_trial", "not_eligible", **trial)

    def old_journal(self, *, is_decided: bool) -> str:
        """Take a second input for another task, as a journal could hold it before this rule."""
        notice = self.two_tasks()
        with mock.patch.object(review.records.Records, "kept_tasks", lambda self: {},
                               create=True):
            self.link("task-1")
            self.take_notice(notice)
            self.link("task-3")
            self.take_notice(notice, 2, is_decided=is_decided)
        return notice

    def test_older_input_for_another_task_has_a_way_on(self) -> None:
        notice = self.old_journal(is_decided=False)
        self.silent("conclude", "inconclusive", "inputs_changed", **{
            **self.key("finding-1"), "event_id": notice, "input_revision": 2},
            without_critic=True)
        self.waits("input_not_decided", notice)
        self.summary(scope_id="scope-9", inventory=["task-3"])
        self.finish(notice)
        self.assertEqual(self.named(notice), ["task-1", "task-1"])

    def test_older_journal_with_two_names_stays_in_conflict_and_is_listed(self) -> None:
        notice = self.old_journal(is_decided=True)
        self.assertEqual(self.moved(notice), [("task-1", ["task-3"])])
        for inventory, reason in ((["task-1"], "task_unlisted"), (["task-3"], "task_unlisted"),
                                  (["task-1", "task-3"], "conflict_open")):
            self.refused("summarize", reason, **self.scope(inventory=inventory))
        self.take_notice(notice, 3)
        self.assertEqual(self.named(notice), ["task-1", "task-3", "task-1"])
        self.register(proof("task-4"))
        packet = self.take(observation(**self.ORDINARY), sources=make_sources("task-4"),
                           event_id=event_name("task-4"))
        self.done("seal", **self.key(task="task-4"), seal=make_seal(packet))
        self.conclude("event", **self.key(task="task-4"))
        self.summary(scope_id="scope-4", inventory=["task-4"])


class TakeoverTests(DisputeTests, RivalTests):
    """A trial that another register has reserved is judged here if it was accepted in time."""

    # The tests of the base classes run once.
    locals().update({name: None for name in {*dir(DisputeTests), *dir(RivalTests)}
                     if name.startswith("test_")})

    def hand_over(self, stage: str = "proposed", **changes: Any) -> Json:
        """Give the register away and import a trial that the other one has reserved since."""
        self.at_stage(stage)
        self.policy = make_policy(self.base, trial_budget=make_budget(revision=2, max_trials=0))
        self.assertTrue(self.done("export_trials")["is_final"])
        return self.take_reserved(self.trial_parts(**changes))

    def reserved_elsewhere(self, trial: Json) -> Json:
        roles = {name: name for name in ("critic", "coordinator", "author")}
        return trials.admit_trial(
            [], budget=make_budget(), plan=trial["plan"], grant=trial["grant"], roles=roles,
            signal={"trial": "eligible", "current": True, "evidence_digest": sha("signal")},
            now=later(50))["row"]

    def take_reserved(self, trial: Json, **changes: Any) -> Json:
        self.kept["trial"] = trial
        row = {**self.reserved_elsewhere(trial), **changes}
        self.done("import_trials", rows=[row], origin="register-b")
        return row

    def run_elsewhere(self, row: Json, settlement: Json) -> tuple[Json, Json]:
        """Return the started and the settled row of the other register."""
        started = {**row, "state": "started"}
        return started, trials.settle_trial([started], reason=None, **{
            name: value for name, value in settlement.items() if name != "outcome"})["row"]

    def confirm(self, row: Json) -> None:
        """Import a later copy of a trial and confirm it."""
        answer = self.done("import_trials", rows=[row], origin="register-b")
        self.assertEqual(answer["conflicted"], [row["trial_id"]])
        self.rule(row)

    def test_accepted_trial_is_judged_like_an_own_one(self) -> None:
        self.at_stage("settled")
        own = self.conclude()
        for is_start_shown in (False, True):
            with self.subTest(is_start_shown=is_start_shown):
                row = self.hand_over()
                trial = self.kept["trial"]
                self.done("reserve_trial", **trial)
                parts = self.settlement_parts(trial)
                started, settled = self.run_elsewhere(row, parts)
                for copied in (started, settled) if is_start_shown else (settled,):
                    self.confirm(copied)
                    self.refused("start_trial", "trial_not_local", **self.start_parts(trial))
                self.done("settle_trial", **parts)
                self.unchanged("settle_trial", **parts)
                found = self.conclude()
                self.assertEqual(found["decision"]["status"], "conditional_success")
                self.assertEqual(found["conclusion"], own["conclusion"])
                self.assertEqual({**found["decision"], "follow_up_by": None},
                                 {**own["decision"], "follow_up_by": None})

    def test_accepted_replication_in_another_project_supports_a_general_claim(self) -> None:
        self.at_stage("proposed")
        first = self.trial_parts(authorization_digest=AUTHORITY)
        self.run_trial(first, self.settlement_parts(first))
        self.policy["trial_budget"] = make_budget(revision=2, max_trials=0)
        second = self.trial_parts("2", task="fresh task", role="replication",
                                  project_id="project-2", authorization_digest=sha("authority 2"))
        row = self.take_reserved(second)
        self.done("reserve_trial", **second)
        parts = self.settlement_parts(second, "2")
        self.confirm(self.run_elsewhere(row, parts)[1])
        self.done("settle_trial", **parts)
        self.assertEqual(self.conclude(across_projects=True)["decision"]["status"],
                         "supported_candidate")

    def test_only_a_reserved_row_of_the_same_plan_and_cap_is_accepted(self) -> None:
        ended = {"held": money(0), "outcome_digest": sha("outcome")}
        for name, changes, reason in (
                ("started", {"state": "started"}, "trial_started"),
                ("unresolved", {"state": "unresolved", "outcome_digest": sha("lost")},
                 "trial_unresolved"),
                ("settled", {"state": "settled", **ended}, "trial_closed"),
                ("released", {"state": "released", **ended}, "trial_closed"),
                ("conflicted", {"state": "conflicted"}, "trial_conflict"),
                ("other plan", {"plan_digest": sha("another plan")}, "plan_mismatch"),
                ("other hold", {"cap": money(4), "held": money(4)}, "plan_mismatch")):
            with self.subTest(name):
                self.at_stage("proposed")
                self.take_reserved(self.trial_parts(), **changes)
                self.refused("reserve_trial", reason, **self.kept["trial"])
        self.hand_over()
        self.done("reserve_trial", **self.kept["trial"])

    def test_every_guard_of_an_own_reservation_refuses_alone(self) -> None:
        def closed_cohort() -> None:
            self.do("record_cohort", cohort=make_cohort(stop_rule="Never."))

        def closed_event() -> None:
            name, parts = self.closing()
            self.do(name, **parts)

        def no_budget() -> None:
            self.policy["trial_budget"] = None

        def disabled() -> None:
            self.policy["enabled"] = False

        def nothing() -> None:
            pass

        grant = self.at_stage("reserved")["trial"]["grant"]
        for name, change, reason, parts in (
                ("closure changed", lambda: self.register(
                    proof(corrections=(closures.correction("defect"),))), "signal_vanished", {}),
                ("finding vanished", lambda: self.next_input(observation(value="10")),
                 "signal_vanished", {}),
                ("earlier input", self.next_input, "signal_vanished", {}),
                ("other hypothesis", lambda: self.done(
                    "propose", **self.key("finding-1"), hypothesis=self.changed()),
                 "hypothesis_missing", {}),
                ("decided", self.conclude, "decision_exists", {}),
                ("closed event", closed_event, "key_conflicted", {}),
                ("closed cohort", closed_cohort, "key_conflicted", {}),
                ("no budget", no_budget, "budget_missing", {}),
                ("disabled", disabled, "policy_disabled", {}),
                ("no grant", nothing, "grant_missing", {"grant": None}),
                ("other grant", nothing, "grant_mismatch", {"grant": {**grant, "cap": money(4)}}),
                ("late", nothing, "grant_expired", {"grant": {**grant, "expires_at": later(1)}}),
                ("not separate", nothing, "operator_not_separate",
                 {"grant": {**grant, "operator": "critic"}})):
            with self.subTest(name):
                self.hand_over()
                change()
                self.refused("reserve_trial", reason, **{**self.kept["trial"], **parts})
        self.hand_over()
        self.done("reserve_trial", **self.kept["trial"])

    def test_plan_and_question_are_checked_as_for_an_own_trial(self) -> None:
        self.hand_over()
        trial = self.trial_parts(task="shared copies", role="replication")
        row = self.reserved_elsewhere(trial)
        trial["plan"]["isolation_digest"] = None
        trial["grant"] = make_grant(trial["plan"])
        self.done("import_trials", origin="register-b",
                  rows=[{**row, "plan_digest": content_id(trial["plan"])}])
        self.refused("reserve_trial", "copies_not_isolated", **trial)

        self.hand_over("reserved", task="second task")
        self.refused("reserve_trial", "original_exists", **self.kept["trial"])
        self.done("reserve_trial", **{**self.kept["trial"], "role": "replication"})

        self.at_stage("settled")
        hypothesis = make_hypothesis(self.next_input(observation(nature="problem")))
        key = self.key("finding-1", revision=2)
        self.done("propose", **key, hypothesis=hypothesis)
        trial = {**self.trial_parts(hypothesis=hypothesis, task="third task",
                                    role="replication"), **key}
        self.take_reserved(trial)
        self.refused("reserve_trial", "check_missing", **trial)

    def test_lost_guarantee_needs_a_safe_case_here_as_well(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(
            sources=make_sources(coverage=unproven())))
        name, seal = "safeguard:tester:tests:write-tests", make_seal(found["packet_digest"])
        self.done("seal", **self.key(), seal=seal)
        self.done("disclose", **self.key(), draft=DRAFT)
        hypothesis = make_hypothesis(seal, **PROBLEM)
        self.done("propose", **self.key(name), hypothesis=hypothesis)
        trial = {**self.trial_parts(hypothesis=hypothesis), "finding_id": name}
        self.take_reserved(trial)
        self.refused("reserve_trial", "safe_case_missing", **trial)
        self.done("reserve_trial", **{**trial, "grant": {
            **trial["grant"], "safe_case": sha("safe case")}})

    def test_accepted_reservation_uses_nothing_of_the_budget(self) -> None:
        self.at_stage("started")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], amount=8))
        self.policy["trial_budget"] = make_budget(1, revision=2, max_trials=0)
        self.take_reserved(self.trial_parts(task="second task", role="replication"))
        before, exported = self.records(), self.done("export_trials")
        shown = self.done("status")
        answer = self.done("reserve_trial", **self.kept["trial"])
        name = trial_name(self.kept["trial"]["plan"])
        self.assertEqual(answer, {"row": self.rows()[name], "debt": None})
        [added] = self.records()[len(before):]
        self.assertEqual((added["record_kind"], added["key"], "rows" in added["body"]),
                         ("trial_reservation", name, False))
        self.assertEqual(self.done("export_trials"), exported)
        self.assertEqual(self.done("status"), {**shown, "records": shown["records"] + 1})
        self.refused("start_trial", "trial_not_local", **self.start_parts(self.kept["trial"]))
        self.refused("reserve_trial", "budget_debt", "budget_exhausted", "trials_exhausted",
                     **self.trial_parts(task="own task", role="replication"))

    def test_equal_repeat_is_unchanged_and_other_content_is_a_conflict(self) -> None:
        grant = self.at_stage("reserved")["trial"]["grant"]
        for name, change in {"role": {"role": "replication"}, "task": {"project_id": "project-2"},
                             "grant": {"grant": {**grant, "grant_id": "grant-2"}}}.items():
            with self.subTest(name):
                self.hand_over()
                trial, head = self.kept["trial"], self.head()
                self.done("reserve_trial", expected_head=head, **trial)
                self.unchanged("reserve_trial", expected_head=head, **trial)
                answer = self.do("reserve_trial", **{**trial, **change})
                self.assertEqual((answer["status"], answer["reasons"]),
                                 ("conflict", ["record_conflict"]))
                self.refused("reserve_trial", "key_conflicted", **trial)
                self.refused("conclude", "key_conflicted", **self.key("finding-1"))
                [conflict] = self.done("status")["conflicts"]
                self.assertEqual((conflict["record_kind"], conflict["key"]),
                                 ("trial_reservation", event_name()))
                self.done("reconcile", **conflict, evidence_digest=sha("ruling"),
                          reconciled_by="owner-1")
                self.unchanged("reserve_trial", **trial)
                self.assertEqual(len(self.records("trial_reservation")), 1)
        self.policy["revision"] = 2
        self.silent("reserve_trial", "inconclusive", "policy_changed", **trial)

    def test_accepted_trial_belongs_to_one_finding(self) -> None:
        self.at_stage("cohort")
        found = self.done("intake", **self.intake_parts(observation(), observation("finding-2")))
        seal = make_seal(found["packet_digest"])
        self.done("seal", **self.key(), seal=seal)
        self.done("disclose", **self.key(), draft=DRAFT)
        for name in ("finding-1", "finding-2"):
            self.done("propose", **self.key(name), hypothesis=make_hypothesis(seal))
        trial = self.trial_parts(hypothesis=make_hypothesis(seal))
        self.take_reserved(trial)
        self.done("reserve_trial", **trial)
        answer = self.do("reserve_trial", **{**trial, "finding_id": "finding-2"})
        self.assertEqual((answer["status"], answer["reasons"]), ("conflict", ["record_conflict"]))

    def test_equal_repeat_is_inconclusive_when_authority_or_inputs_have_changed(self) -> None:
        now = "2030-04-01T00:00:00Z"
        row = self.hand_over()
        trial = self.kept["trial"]
        self.done("reserve_trial", **trial)
        saved = read_tree(self.base)
        self.silent("reserve_trial", "inconclusive", "grant_expired", now=now, **trial)
        self.register(proof(corrections=(closures.correction("defect"),)))
        self.silent("reserve_trial", "inconclusive", "inputs_changed", **trial)

        write_tree(self.base, saved)
        self.policy["roles"]["author"] = worker("operator-1")
        self.silent("reserve_trial", "inconclusive", "policy_changed", **trial)
        self.policy = make_policy(self.base, trial_budget=self.policy["trial_budget"])
        self.refused("reserve_trial", "operator_not_separate", **{
            **trial, "grant": {**trial["grant"], "operator": "critic"}})
        self.confirm({**row, "plan_digest": sha("another plan")})
        self.refused("reserve_trial", "grant_expired", "plan_mismatch", now=now, **trial)
        self.confirm({**row, "state": "started"})
        self.refused("reserve_trial", "grant_expired", "trial_started", now=now, **trial)

    def test_saved_grant_names_the_only_operator_of_an_accepted_trial(self) -> None:
        for operator, status in (("operator-1", "conditional_success"),
                                 ("operator-2", "missing_data")):
            with self.subTest(operator):
                row = self.hand_over()
                trial = self.kept["trial"]
                self.done("reserve_trial", **trial)
                parts = self.settlement_parts(trial, operator=operator)
                self.confirm(self.run_elsewhere(row, parts)[1])
                self.done("settle_trial", **parts)
                decision = self.conclude()["decision"]
                self.assertEqual((decision["status"], "grant_mismatch" in decision["gaps"]),
                                 (status, operator == "operator-2"))

    def test_rival_that_changes_the_row_makes_the_call_refuse(self) -> None:
        row = self.hand_over()
        started = {**row, "state": "started"}
        copied = "import_trials", {"rows": [started], "origin": "register-b"}
        ruled = "reconcile_trial", {
            "trial_id": row["trial_id"], "row_digest": trials.row_digest(started),
            "evidence_digest": sha("ruling")}
        for others, reason in (([copied], "trial_conflict"), ([copied, ruled], "trial_started"),
                               ([self.release()], "trial_closed"),
                               ([self.closing()], "key_conflicted")):
            with self.subTest(reason):
                self.hand_over()
                self.refuses(self.meanwhile("reserve_trial", self.kept["trial"], *others), reason)
                self.assertEqual(self.records("trial_reservation"), [])
        self.hand_over()
        equal = "reserve_trial", self.kept["trial"]
        self.assertEqual(self.meanwhile(*equal, equal)["status"], "unchanged")
        self.assertEqual(len(self.records("trial_reservation")), 1)

    def test_later_copies_follow_the_rules_of_every_trial(self) -> None:
        row = self.hand_over()
        trial = self.kept["trial"]
        self.done("reserve_trial", **trial)
        saved = read_tree(self.base)
        started = {**row, "state": "started"}
        self.done("import_trials", rows=[started], origin="register-b")
        self.refused("reserve_trial", "trial_conflict", **trial)
        self.refused("reconcile_trial", "trial_started", trial_id=row["trial_id"],
                     row_digest=trials.row_digest(row), evidence_digest=sha("ruling"))
        self.rule(started)
        self.refused("reserve_trial", "trial_started", **trial)

        write_tree(self.base, saved)
        self.confirm(trials.release_trial([row], trial_id=row["trial_id"], reason="Not needed.",
                                          proof_digest=sha("proof"))["row"])
        self.refused("reserve_trial", "trial_closed", **trial)
        self.take_reserved(self.trial_parts(task="second task"))
        self.done("reserve_trial", **self.kept["trial"])
        self.assertEqual(self.conclude()["decision"]["status"], "unresolved_investigation")

    def test_seal_and_hypothesis_are_older_than_the_accepted_reservation(self) -> None:
        self.at_stage("disclosed")
        self.kept["hypothesis"] = make_hypothesis(self.kept["seal"])
        trial = self.trial_parts()
        self.take_reserved(trial)
        self.refused("reserve_trial", "hypothesis_missing", **trial)
        self.done("propose", **self.key("finding-1"), hypothesis=self.kept["hypothesis"])
        self.done("reserve_trial", **trial)
        order = [row["record_kind"] for row in self.records()]
        self.assertLess(order.index("critic_seal"), order.index("review_hypothesis"))
        self.assertLess(order.index("review_hypothesis"), order.index("trial_reservation"))
        self.assertIn("is a statement of the other register", " ".join(review.__doc__.split()))


class VerdictTableTests(ReviewCase):
    """Every row of the table of verdicts on a request that the economic view accepts."""

    def judged(self, request: Json) -> tuple[Json, Json]:
        return review.recompute(request, accept), series.view(request)

    @staticmethod
    def priced(control: Any, *candidate: Any, **changes: Any) -> Json:
        return series.make_request(
            series.make_plan("single_factor", 2), lambda row: control if row["arm_id"] == "arm-a"
            else candidate[(series.block_number(row) - 1) % len(candidate)], **changes)

    def test_interval_that_does_not_rise_above_zero_is_rejected(self) -> None:
        for request, verdict, broad in (
                (self.priced(9, 9), "rejected", False), (self.priced(9, 10), "rejected", False),
                (self.priced(9, 9, 12), "rejected", False),
                (self.priced(9, 9, 5), "undecided", True), (self.priced(9, 5), "confirmed", True)):
            found, report = self.judged(request)
            interval = report["estimate"]["interval"]["value"]
            with self.subTest((interval["lower"], interval["upper"])):
                self.assertEqual((found["verdict"], found["broad"]), (verdict, broad))

    def test_failed_arm_leaves_the_interval_without_a_word(self) -> None:
        request = series.make_request(
            series.make_plan(), lambda row: 20 if row["arm_id"] == "arm-c" else 9,
            stopped=lambda row: row["arm_id"] == "arm-b")
        found, report = self.judged(request)
        self.assertEqual([row["arm_id"] for row in report["failed_arms"]], ["arm-b"])
        self.assertEqual(found["verdict"], "undecided")

    def test_each_harm_of_the_candidate_alone_rejects_a_saving(self) -> None:
        for reason, change in {"delay_limit_exceeded": {"elapsed_ms": 100000},
                               "autonomy_reduced": {"unscheduled_help": 4},
                               "safeguard_worse": {"confirmed_regressions": 3}}.items():
            with self.subTest(reason):
                found, report = self.judged(LossTests.with_rows(**change))
                self.assertEqual(report["facts"]["gates"]["safeguards"]["reasons"], [reason])
                self.assertEqual((found["verdict"], found["stated_losses"]), ("rejected", [
                    {"arm_id": "arm-c", "role": "candidate", "reason": reason}]))
        found, _ = self.judged(series.with_harm(make_request(), {"arm-c": (1, 2)}))
        self.assertEqual((found["verdict"], found["stated_losses"]), ("rejected", [
            {"arm_id": "arm-c", "role": "candidate", "safeguard_id": "safeguard-2"}]))

    def test_outcomes_that_support_a_saving(self) -> None:
        request, _ = series.winning()
        eligible = series.confirmed({**series.make_request(),
                                     "replications": [series.replication()]})
        for outcome, given in {"local_only": request, "eligible_for_owner_review": eligible,
                               "inconclusive": make_request()}.items():
            with self.subTest(outcome):
                found, report = self.judged(given)
                self.assertEqual((report["outcome"], found["verdict"]), (outcome, "confirmed"))

    def test_open_harm_obligations_and_sensitivity_leave_a_saving_undecided(self) -> None:
        missing = make_request()
        missing["coverage"]["comparisons"] = []
        for name, request in {
                "obligations": missing, "sensitivity": self.priced(9, 5, investment="30"),
                "unknown harm": series.with_harm(make_request(), {"arm-c": (1,)}, "safeguard-2",
                                                 unknown("lost")),
                "equal harm": series.with_harm(make_request(),
                                               {"arm-a": (1, 2), "arm-c": (1, 2)})}.items():
            with self.subTest(name):
                self.assertEqual(self.judged(request)[0]["verdict"], "undecided")

    def test_every_row_holds_for_itself(self) -> None:
        """Change one fact of a good report, although the view would then also name a reason."""
        view = importlib.import_module("golden_report")
        request = make_request()
        good = series.view(request)
        gates, interval = ("facts", "gates"), ("estimate", "interval", "value")
        narrow = {"lower": "-2", "upper": "0"}
        for name, changes, verdict, broad in (
                ("nothing", {}, "confirmed", True),
                ("lower bound", {(*interval, "lower"): "0"}, "undecided", True),
                ("upper bound", {interval: {**good["estimate"]["interval"]["value"], **narrow}},
                 "rejected", True),
                ("failed arm", {interval: {**good["estimate"]["interval"]["value"], **narrow},
                                ("failed_arms",): [{"arm_id": "arm-b"}]}, "undecided", True),
                ("unknown harm", {("diagnostics", "unknown_harm"): [{"arm_id": "arm-a"}]},
                 "undecided", True),
                ("safeguards", {(*gates, "safeguards", "passed"): False}, "undecided", True),
                ("obligations", {(*gates, "obligations", "passed"): False}, "undecided", True),
                ("sign", {("facts", "sign_reversed"): True}, "confirmed", False),
                ("cells", {("facts", "losing_cells"): ["simple"]}, "confirmed", False)):
            with self.subTest(name):
                report = copy.deepcopy(good)
                for path, value in changes.items():
                    report = with_value(report, path, value)
                with mock.patch.object(view, "absolute_savings_view", return_value=report):
                    found = review.recompute(request, accept)
                self.assertEqual((found["verdict"], found["broad"]), (verdict, broad))


class DecisionReaderTests(EventTaskTests):
    """A program that never opens the journal reads a decision and whether it still holds."""

    # The tests of the base classes run once.
    locals().update({name: None for name in dir(EventTaskTests) if name.startswith("test_")})

    def read(self, **parts: Any) -> Json:
        """Read the decisions of the first event without a record, twice with equal bytes."""
        parts = {"event_id": event_name(), **parts}
        self.assertTrue(hasattr(self.desk, "decision"), "no operation returns a decision")
        before = read_tree(self.base)
        found = self.done("decision", **parts)
        self.assertEqual(series.canonical(self.done("decision", **parts)),
                         series.canonical(found))
        self.assertEqual(read_tree(self.base), before)
        return found

    def holds(self, **parts: Any) -> tuple[bool | None, list[str]]:
        """Return whether the only decision that is found is the present one, and why not."""
        [row] = self.read(**parts)["decisions"]
        return row["is_present"], row["reasons"]

    def decided(self) -> None:
        self.at_stage("settled")
        self.conclude()

    def test_event_alone_gives_its_saved_decision(self) -> None:
        self.decided()
        digest = self.head()
        [saved] = self.records("review_decision")
        found = self.read()
        self.assertEqual(found, {
            "event_id": event_name(), "task_id": "task-1", "undecided": [],
            "undecided_results": [], "audit_misses": [], "moved_tasks": [], "decisions": [{
                "finding_id": "finding-1", "input_revision": 1, "hypothesis_revision": 1,
                "is_present": True, "reasons": [], "record_digest": digest,
                "recorded_at": saved["recorded_at"], "record": saved["body"]}]})
        self.assertEqual(content_id(found["decisions"][0]["record"]["decision"]),
                         saved["body"]["decision_digest"])

    def test_every_single_cause_has_its_own_reason(self) -> None:
        def newer_input() -> None:
            self.done("intake", **{**self.kept["intake"], "input_revision": 2})

        def changed_policy() -> None:
            self.policy = make_policy(self.base, revision=2)

        causes: dict[str, Callable[[], Any]] = {
            "input_replaced": newer_input,
            "hypothesis_replaced": lambda: self.done(
                "propose", **self.key("finding-1"),
                hypothesis={**self.kept["hypothesis"], "revision": 2}),
            "finding_reopened": self.dispute,
            "subject_changed": lambda: self.register(
                proof(corrections=(closures.correction("reopened"),))),
            "policy_changed": changed_policy,
            "key_conflicted": lambda: self.do(
                "intake", **{**self.kept["intake"], "observations": [observation(value="5")]})}
        for reason, cause in causes.items():
            with self.subTest(reason):
                self.policy = make_policy(self.base)
                self.decided()
                self.assertEqual(self.holds(), (True, []))
                cause()
                self.assertEqual(self.holds(), (False, [reason]))
        self.policy = make_policy(self.base)
        self.audited()
        self.assertEqual(self.holds(), (False, ["audit_miss_confirmed"]))
        self.assertEqual([row["depth"] for row in self.read()["audit_misses"]], [5])
        self.withdraw(self.given)
        self.assertEqual(self.holds(), (True, []))

    def test_all_causes_are_named_together(self) -> None:
        self.decided()
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.done("intake", **{**self.kept["intake"], "input_revision": 2})
        self.dispute()
        self.register(proof(corrections=(closures.correction("reopened"),)))
        self.policy = make_policy(self.base, revision=2)
        self.assertEqual(self.holds(), (False, [
            "finding_reopened", "hypothesis_replaced", "input_replaced", "policy_changed",
            "subject_changed"]))

    def test_first_hypothesis_after_a_decision_replaces_it(self) -> None:
        self.at_stage("disclosed")
        self.conclude()
        self.assertIsNone(self.read()["decisions"][0]["hypothesis_revision"])
        self.done("propose", **self.key("finding-1"),
                  hypothesis=make_hypothesis(self.kept["seal"]))
        self.assertEqual(self.holds(), (False, ["hypothesis_replaced"]))

    def test_unreadable_registry_never_gives_a_present_decision(self) -> None:
        self.decided()
        path = self.base / "registry/registry.json"
        path.write_text("{")
        self.assertEqual(self.holds(), (None, ["registry_damaged"]))
        self.assertIsNone(self.read()["moved_tasks"])
        self.policy = make_policy(self.base, revision=2)
        self.assertEqual(self.holds(), (False, ["policy_changed", "registry_damaged"]))

    def test_event_that_the_registry_has_lost_is_never_present(self) -> None:
        self.decided()
        self.edit_registry(events=[])
        self.assertEqual(self.holds(), (False, ["subject_changed", "subject_unknown"]))

    def test_every_finding_of_the_event_has_its_last_decision(self) -> None:
        self.at_stage("cohort")
        problems = [observation(name, nature="problem") for name in ("finding-1", "finding-2")]
        packet = self.take(*reversed(problems))
        self.judge(packet, "finding-2")
        self.assertEqual(self.read()["undecided"], ["finding-1"])
        self.conclude("finding-1")
        self.assertEqual([(row["finding_id"], row["is_present"])
                          for row in self.read()["decisions"]],
                         [("finding-1", True), ("finding-2", True)])
        self.judge(self.take(problems[1], revision=2), "finding-2", 2)
        found = self.read()
        self.assertEqual([(row["finding_id"], row["input_revision"], row["reasons"])
                          for row in found["decisions"]],
                         [("finding-1", 1, ["input_replaced"]), ("finding-2", 2, [])])
        self.assertEqual([row["finding_id"] for row in self.read(input_revision=1)["decisions"]],
                         ["finding-1", "finding-2"])
        self.assertEqual(self.holds(finding_id="finding-2"), (True, []))
        self.assertEqual(self.holds(finding_id="finding-2", input_revision=1),
                         (False, ["input_replaced"]))

    def test_each_part_of_the_key_selects(self) -> None:
        self.decided()
        self.decide(2)
        for revision, reasons in ((1, ["hypothesis_replaced"]), (2, []), (None, [])):
            with self.subTest(revision=revision):
                [row] = self.read(finding_id="finding-1", input_revision=1,
                                  hypothesis_revision=revision)["decisions"]
                self.assertEqual((row["hypothesis_revision"], row["reasons"]),
                                 (revision or 2, reasons))
                self.assertEqual(row["record"]["decision"]["hypothesis_revision"], revision or 2)
        for parts in ({"finding_id": "finding-2"}, {"input_revision": 2},
                      {"hypothesis_revision": 3}):
            with self.subTest(parts):
                self.refused("decision", "input_missing" if "input_revision" in parts
                             else "decision_missing", event_id=event_name(), **parts)

    def test_ordinary_event_is_read_by_its_own_finding(self) -> None:
        self.at_stage("cohort")
        self.judge(self.take(observation(**self.ORDINARY)))
        [row] = self.read()["decisions"]
        self.assertEqual((row["finding_id"], row["is_present"]), ("event", True))
        self.assertEqual(self.holds(finding_id="event"), (True, []))

    def test_event_without_an_input_or_a_decision_is_refused(self) -> None:
        self.at_stage("cohort")
        self.refused("decision", "input_missing", event_id=event_name())
        self.refused("decision", "input_missing", event_id="event-9")
        self.take(observation())
        self.refused("decision", "decision_missing", event_id=event_name())

    def test_malformed_parts_are_invalid(self) -> None:
        self.decided()
        for name, values in (("event_id", JUNK), ("finding_id", JUNK[1:]),
                             ("input_revision", JUNK[1:]), ("hypothesis_revision", JUNK[1:])):
            for value in values:
                with self.subTest(name=name, value=repr(value)[:30]):
                    answer = self.silent("decision", "invalid", "input_invalid",
                                         **{"event_id": event_name(), name: value})
                    self.assertNotIn(MARK, repr(answer))

    def test_disabled_policy_still_shows_the_decision(self) -> None:
        self.decided()
        for change in ({"enabled": False},
                       {"retention": {"confirmed": False, "evidence_digest": None}}):
            with self.subTest(change):
                self.policy = make_policy(self.base, **change)
                self.assertEqual(self.holds(), (False, ["policy_changed"]))
                answer = self.do("decision", event_id=event_name(), expected_head=sha("other"))
                self.assertEqual(answer["status"], "done")
        self.policy = None
        self.refused("decision", "policy_missing", event_id=event_name())

    def test_damaged_journal_gives_no_decision(self) -> None:
        self.decided()
        path = max((self.base / "journal").rglob("*"), key=lambda item: item.stat().st_size)
        path.write_bytes(path.read_bytes()[:-20] + b"x" * 20)
        answer = self.do("decision", event_id=event_name())
        self.assertEqual((answer["status"], answer["result"]), ("inconclusive", None))
        self.assertIn("journal_damaged", answer["reasons"])

    def test_late_loss_is_warned_and_opens_the_decision(self) -> None:
        self.at_stage("started")
        self.conclude()
        self.settle()
        answer = self.do("decision", event_id=event_name())
        self.assertEqual(self.warnings(answer), self.LOSS)
        [row] = answer["result"]["undecided_results"]
        self.assertEqual((row["gap"], row["losses"] != []), ("result_not_decided", True))
        self.assertEqual(self.holds(), (False, ["finding_reopened"]))

    def test_only_rows_of_the_event_are_shown(self) -> None:
        self.at_stage("started")
        self.conclude()
        self.settle()
        packet = self.take(observation(**self.ORDINARY), sources=make_sources("task-2"),
                           event_id=event_name("task-2"))
        self.done("seal", **self.key(task="task-2"), seal=make_seal(packet))
        self.conclude("event", **self.key(task="task-2"))
        found = self.read(event_id=event_name("task-2"))
        self.assertEqual((found["task_id"], found["undecided"], found["undecided_results"]),
                         ("task-2", [], []))
        self.assertEqual(found["decisions"][0]["is_present"], True)
        self.audited()
        self.policy = make_policy(self.base)
        self.done("intake", **self.intake_parts(
            observation(**self.ORDINARY), task="task-2", draft_digest=None))
        self.conclude("event", **self.key(task="task-2"), without_critic=True)
        found = self.read(event_id=event_name("task-2"))
        self.assertEqual((found["audit_misses"], found["decisions"][0]["reasons"]), ([], []))

    def test_trial_of_a_later_register_is_part_of_the_decision(self) -> None:
        self.at_stage("proposed")
        trial = self.trial_parts()
        roles = {name: name for name in ("critic", "coordinator", "author")}
        row = trials.admit_trial(
            [], budget=make_budget(), plan=trial["plan"], grant=trial["grant"], roles=roles,
            signal={"trial": "eligible", "current": True, "evidence_digest": sha("signal")},
            now=later(50))["row"]
        self.done("import_trials", rows=[row], origin="register-b")
        self.done("reserve_trial", **trial)
        self.conclude()
        self.assertEqual(self.holds(), (True, []))
        self.assertEqual(self.read()["decisions"][0]["record"]["decision"]["trial_ids"],
                         [row["trial_id"]])
        self.done("import_trials", rows=[{**row, "state": "started"}], origin="register-b")
        self.assertEqual(self.holds(), (False, ["finding_reopened"]))

    def test_only_a_conflict_of_the_event_or_its_cohort_weakens_the_decision(self) -> None:
        self.decided()
        for name in ("cohort-2", make_cohort()["cohort_id"]):
            cohort = make_cohort(cohort_id=name)
            self.do("record_cohort", cohort=cohort)
            changed = {**cohort, "stop_rule": "Stop after the next trial."}
            self.assertEqual(self.do("record_cohort", cohort=changed)["status"], "conflict")
            with self.subTest(name):
                self.assertEqual(self.holds(), (True, []) if name == "cohort-2"
                                 else (False, ["key_conflicted"]))

    def test_opened_finding_leaves_the_other_decisions_of_the_event(self) -> None:
        self.at_stage("cohort")
        self.kept["intake"] = self.intake_parts(observation(), observation("finding-2"))
        self.kept["packet_digest"] = self.done("intake", **self.kept["intake"])["packet_digest"]
        for stage in ("sealed", "disclosed", "proposed", "reserved", "started"):
            getattr(self, f"reach_{stage}")()
        self.conclude()
        self.conclude("finding-2")
        self.reach_settled()
        self.assertEqual([(row["finding_id"], row["is_present"], row["reasons"])
                          for row in self.read()["decisions"]],
                         [("finding-1", False, ["finding_reopened"]), ("finding-2", True, [])])

    def test_moved_event_shows_the_task_that_it_keeps(self) -> None:
        notice = self.two_tasks()
        self.link("task-1")
        self.take_notice(notice)
        self.link("task-3")
        found = self.read(event_id=notice)
        self.assertEqual(found["task_id"], "task-1")
        self.assertEqual(found["moved_tasks"], [
            {"event_id": notice, "task_id": "task-1", "registry_tasks": ["task-3"]}])
        self.assertEqual(found["decisions"][0]["is_present"], True)

    def test_notice_that_is_linked_after_its_decision_is_a_changed_subject(self) -> None:
        notice = self.two_tasks()
        self.take_notice(notice)
        self.assertIsNone(self.read(event_id=notice)["task_id"])
        self.link("task-1")
        self.assertEqual(self.holds(event_id=notice), (False, ["subject_changed"]))
        # The event keeps no task yet, whatever the registry links now.
        self.assertIsNone(self.read(event_id=notice)["task_id"])

    def test_event_of_two_tasks_keeps_the_first_one_that_was_decided(self) -> None:
        notice = self.two_tasks()
        self.link("task-1")
        self.take_notice(notice)
        self.link("task-3")
        self.assertEqual(self.read(event_id=notice)["task_id"], "task-1")
        self.link("task-1", "task-3")
        self.assertEqual(self.read(event_id=notice)["task_id"], "task-1")

    def test_decision_of_a_vanished_finding_is_replaced_and_leaves_nothing_open(self) -> None:
        self.at_stage("started")
        self.conclude()
        self.next_input(observation("finding-2"))
        self.conclude("finding-2", input_revision=2)
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"]))
        found = self.read()
        self.assertEqual([row["finding_id"] for row in found["undecided_results"]], ["finding-1"])
        self.done("propose", **self.key("finding-1"),
                  hypothesis={**self.kept["hypothesis"], "revision": 2})
        self.conclude()
        found = self.read()
        self.assertEqual(self.holds(finding_id="finding-1"), (False, ["input_replaced"]))
        self.assertEqual((found["undecided"], found["undecided_results"]), ([], []))

    def test_second_finish_is_an_event_of_its_own(self) -> None:
        self.at_stage("cohort")
        reopened = (closures.correction("reopened"),)
        self.register(proof(corrections=reopened))
        self.take(observation())
        self.conclude(without_critic=True)
        second = event_name(generation=2)
        self.assertEqual(self.register(proof(
            closure="closure-2", finish="finish-2", created=1000)), second)
        self.assertEqual(self.holds(), (True, []))
        self.assertIn(second, [row["event_id"] for row in self.done("scan")["closures"]])
        self.refused("decision", "input_missing", event_id=second)

    def test_new_budget_makes_no_decision_present_but_a_summary_still_counts_it(self) -> None:
        self.decided()
        self.policy = make_policy(self.base, revision=2,
                                  trial_budget=make_budget(120, revision=2))
        self.assertEqual(self.holds(), (False, ["policy_changed"]))
        found = self.done("summarize", **self.scope())["summary"]
        self.assertEqual([row["finding_id"] for row in found["observations"]], ["finding-1"])

    def test_notice_that_was_never_taken_is_shown_by_the_scan_only(self) -> None:
        notice = self.two_tasks()
        self.link("task-1")
        found = self.done("summarize", **self.scope())
        self.assertEqual((found["unassigned"], found["undecided"]), ([], []))
        self.assertNotIn(notice, json.dumps(found))
        self.assertIn(notice, [row["event_id"] for row in self.done("scan")["signals"]])

    def test_change_of_an_answer_changes_no_later_answer(self) -> None:
        self.decided()
        first = self.read()
        first["decisions"][0]["record"]["decision"]["status"] = "changed"
        self.assertNotEqual(self.read(), first)

    # Rows of the status

    def test_status_shows_what_limits_a_decision(self) -> None:
        old = {"event_id", "input_revision", "finding_id", "hypothesis_revision", "status",
               "verification", "decision_digest"}
        self.decided()
        self.done("intake", **self.intake_parts(
            task="task-2", sources=make_sources("task-2", coverage=None), draft_digest=None))
        self.conclude(event_id=event_name("task-2"), without_critic=True)
        rows = self.done("status")["decisions"]
        self.assertEqual(len(rows), 2)
        for row, saved in zip(rows, self.records("review_decision")):
            decision = saved["body"]["decision"]
            self.assertEqual(row, {
                **{name: decision[name] for name in old - {"decision_digest"}},
                "decision_digest": content_id(decision),
                "task_id": decision["subject"]["task_id"],
                "version": decision["subject"]["version"],
                **{name: decision[name] for name in ("provisional", "positive_allowed", "gaps")}})
        self.assertEqual([(row["task_id"], row["version"], row["provisional"],
                           row["positive_allowed"]) for row in rows],
                         [("task-1", 1, False, True), ("task-2", 1, True, False)])
        self.assertIn("coverage_missing", rows[1]["gaps"])


class WayOnTests(LossTests):
    """What the guide names as the way on after a refusal really goes on."""

    locals().update({name: None for name in dir(LossTests) if name.startswith("test_")})

    def test_equal_trial_never_comes_back_and_a_changed_hypothesis_or_input_goes_on(self) -> None:
        self.at_stage("proposed")
        trial = self.trial_parts()
        self.done("reserve_trial", **trial)
        self.done("release_trial", trial_id=trial_name(trial["plan"]), proof_digest=sha("proof"),
                  reason="It never started.")
        self.refused("reserve_trial", "duplicate_trial", **trial)
        other = self.trial_parts(task="another task input")
        self.done("reserve_trial", **other)
        self.done("release_trial", trial_id=trial_name(other["plan"]), proof_digest=sha("proof"),
                  reason="It never started.")
        changed = {**self.kept["hypothesis"], "revision": 2, "mechanism": "The cache is warm."}
        self.done("propose", **self.key("finding-1"), hypothesis=changed)
        self.done("reserve_trial", **self.trial_parts(hypothesis=changed))

    def test_record_from_the_future_blocks_every_write_until_its_time(self) -> None:
        self.at_stage("started")
        self.done("freeze_audit", now=later(100), plan=make_audit_plan(
            start=later(200), frozen_at=later(100)))
        settlement = self.settlement_parts(self.kept["trial"], request=self.harmed())
        answer = self.refused("settle_trial", "clock_earlier", now=later(60), **settlement)
        self.assertEqual({row["reason"] for row in answer["escalations"]},
                         {"candidate_loss_stated"})
        self.refused("conclude", "clock_earlier", now=later(61), **self.key("finding-1"))
        self.assertEqual(self.do("status", now=later(62))["status"], "done")
        self.assertEqual(self.do("settle_trial", now=later(100), **settlement)["status"], "done")

    def test_decision_without_a_critic_is_followed_by_one_with_a_critic(self) -> None:
        self.at_stage("taken")
        self.conclude(without_critic=True)
        self.refused("seal", "decision_exists", **self.key(),
                     seal=make_seal(self.kept["packet_digest"]))
        self.next_input()
        decision = self.conclude(input_revision=2)["decision"]
        self.assertEqual(decision["verification"], "verified")


if __name__ == "__main__":
    unittest.main()
