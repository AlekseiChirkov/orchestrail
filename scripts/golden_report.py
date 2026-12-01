"""Report observed experiment outcomes and exact usage metrics."""

from __future__ import annotations

import hashlib
import html
import os
import re
import shutil
import stat
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from math import ceil, floor, lcm
from pathlib import Path
from typing import TypeAlias, cast
from uuid import uuid4

import golden_runner as runner
from golden_cases import CASE_CATALOG_PATH, CaseInputError, JsonValue, canonical_json
from golden_evaluation import (
    EvaluationPolicy, _finish_evidence, _read_revisions, _replay, _validate_attempt, _validate_policy_evidence,
)
from golden_manifest import DIGEST_PATTERN, SOURCE
from usage_telemetry_outcomes import DEFAULT_MAX_COST_LENGTH, _ratio_text, summarize_outcomes

Document: TypeAlias = dict[str, JsonValue]
ACCEPTED = "independently-accepted"
CENSORED = frozenset({"cancelled", "technically-incomplete", "excluded"})
TOKENS = ("input", "cached_input", "cache_write", "output")
SEVERITIES = ("critical", "important", "optional")
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


@dataclass(frozen=True)
class Observation:
    record: Document
    reviews: list[Document]
    fix_tasks: int | None
    dispute_open: bool

    @property
    def usage(self) -> Document:
        return cast(Document, self.record["usage"])


@dataclass
class Unit:
    plan: Document
    reservations: set[str] = field(default_factory=set)
    attempts_started: set[str] = field(default_factory=set)
    launched: bool = False
    refused: bool = False
    finished: list[Observation] = field(default_factory=list)
    unfinished: list[Observation] = field(default_factory=list)

    @property
    def observed(self) -> list[Observation]:
        return [*self.finished, *self.unfinished]

    @property
    def outcome(self) -> str | None:
        if self.finished:
            return cast(str, self.finished[-1].record["outcome"])
        if self.refused and not self.launched:
            return "stopped-by-policy"
        return None


@dataclass(frozen=True)
class ReportInput:
    manifest: Document
    metadata: Document
    blinding: Document
    contracts: Document
    units: list[Unit]


def _document(directory: int, name: str) -> Document:
    return runner._read_experiment_object(runner._required_experiment_file(directory, name), name)


def _legacy_contract(task: Document, source: Path) -> str:
    configured = task.get("cases_root")
    if configured is None:
        root = source / CASE_CATALOG_PATH
    elif isinstance(configured, str) and Path(configured).is_absolute():
        root = Path(configured)
    else:
        raise ValueError("no stored contract for the original relative case root")
    case = task.get("case")
    if not isinstance(case, str) or Path(case).name != case or case in ("", ".", ".."):
        raise ValueError("invalid stored case name")
    return runner.case_acceptance_contract(root / case, task["case_digest"])


def _contracts(manifest: Document, metadata: Document, source: Path) -> Document:
    tasks = cast(list[Document], manifest["tasks"])
    stored = metadata.get("acceptance_contracts")
    if "acceptance_contracts" in metadata:
        if not isinstance(stored, dict) or stored.keys() != {task["task_id"] for task in tasks} or any(
            not isinstance(digest, str) or not re.fullmatch(DIGEST_PATTERN, digest) for digest in stored.values()
        ):
            raise CaseInputError("invalid-experiment", "invalid stored acceptance contracts")
        return stored
    contracts: Document = {}
    for task in tasks:
        task_id = cast(str, task["task_id"])
        try:
            contracts[task_id] = _legacy_contract(task, source)
        except (OSError, ValueError, RuntimeError) as error:
            raise CaseInputError(
                "acceptance-contract-unavailable", f"cannot verify the acceptance contract for task {task_id!r}: {error}",
            ) from error
    return contracts


def _fix_tasks(directory: int, key: str) -> int | None:
    with runner._open_attempt(directory, key) as attempt:
        details = runner._experiment_file(attempt, "facts.json")
    if details is None:
        return None
    value = runner._read_experiment_object(details, "facts.json").get("fix_tasks")
    return value if type(value) is int and value >= 0 else None


@dataclass(frozen=True)
class ObservationReader:
    directory: int
    manifest: Document
    policy: EvaluationPolicy
    attachments: dict[str, Document]

    def observation(self, record: Document, reviews: list[Document], dispute_open: bool = False) -> Observation:
        key = cast(str, record["attempt_key"])
        runner._validate_attempt_usage(record["usage"])
        if key in self.attachments:
            record = runner._attached_record(record, self.attachments[key])
        return Observation(record, reviews, _fix_tasks(self.directory, key), dispute_open)

    def read(self, event: Document) -> Observation:
        key, unit = cast(str, event["attempt_key"]), cast(str, event["unit_id"])
        record = runner._stored_attempt(self.directory, key, unit)
        if record is None:
            raise CaseInputError("attempt-missing", f"experiment does not contain finished attempt {key}")
        reviews = _read_revisions(self.directory, key)
        dispute_open = False
        if reviews:
            _validate_attempt(record, key, unit, self.manifest, has_revisions=True)
            history = _replay(record, event, reviews, self.policy)
            record = history.materialize(record)
            dispute_open = history.dispute_open
        else:
            _validate_policy_evidence(record, key, unit, has_revisions=False)
            outcome, reason = _finish_evidence(event)
            record.update(outcome=outcome, outcome_reason=reason)
        return self.observation(record, reviews, dispute_open)

    def read_unfinished(self, key: str, unit: str) -> Observation | None:
        record = runner._stored_attempt(self.directory, key, unit)
        if record is None or record.get("ended_at") is None:
            return None
        return self.observation(record, [])


def _planned_units(directory: int, config: JsonValue) -> dict[str, Unit]:
    plan = _document(directory, "plan.json")
    entries = plan.get("units")
    if plan.get("config_sha256") != config or not isinstance(entries, list):
        raise CaseInputError("invalid-experiment", "the stored plan does not identify the experiment")
    units: dict[str, Unit] = {}
    for entry in entries:
        unit_id = entry.get("unit_id") if isinstance(entry, dict) else None
        if not isinstance(unit_id, str) or unit_id in units:
            raise CaseInputError("invalid-experiment", "the stored plan must identify each unit once")
        units[unit_id] = Unit(cast(Document, entry))
    return units


def _observe(units: dict[str, Unit], ledger: list[Document], reader: ObservationReader) -> None:
    finished: set[str] = set()
    reserved: set[str] = set()
    for event in ledger:
        kind = event["event"]
        if kind not in ("reserved", "launched", "finished", "refused"):
            continue
        unit_id, key = cast(str, event["unit_id"]), cast(str, event["attempt_key"])
        if unit_id not in units:
            raise CaseInputError("invalid-ledger", f"ledger refers to an unplanned unit: {unit_id}")
        unit = units[unit_id]
        if kind == "refused":
            unit.refused = True
        elif not isinstance(key, str) or not runner.ATTEMPT_KEY.fullmatch(key):
            raise CaseInputError("invalid-ledger", "an attempt event must identify a valid attempt key")
        elif kind == "reserved" and key not in reserved:
            unit.reservations.add(key)
            reserved.add(key)
            if cast(Document, event["details"]).get("source") == "recorded":
                unit.attempts_started.add(key)
        elif kind == "launched" and key in unit.reservations:
            unit.launched = True
            unit.attempts_started.add(key)
        elif kind == "finished" and key in unit.reservations and key not in finished:
            unit.finished.append(reader.read(event))
            unit.attempts_started.add(key)
            finished.add(key)
        else:
            raise CaseInputError("invalid-ledger", f"{kind} event does not identify one matching reservation: {key}")
    for unit_id, unit in units.items():
        for key in sorted(unit.reservations - finished):
            if observation := reader.read_unfinished(key, unit_id):
                unit.unfinished.append(observation)
                unit.attempts_started.add(key)


def _read_input(directory: int, source: Path) -> ReportInput:
    manifest = runner._stored_experiment_manifest(directory)
    metadata = _document(directory, "experiment.json")
    blinding = _document(directory, "blinding.json")
    contracts = _contracts(manifest, metadata, source)
    units = _planned_units(directory, metadata["config_sha256"])
    ledger = runner.read_ledger(directory)
    attachments = {cast(str, row["attempt_key"]): cast(Document, row["details"])
                   for row in ledger if row["event"] == "usage-attached"}
    _observe(units, ledger, ObservationReader(directory, manifest, EvaluationPolicy.from_manifest(manifest), attachments))
    return ReportInput(manifest, metadata, blinding, contracts, list(units.values()))


def _opportunity(unit: Unit, report: ReportInput) -> Document:
    task_id = cast(str, unit.plan["task_id"])
    return {
        "task_revision": f"{task_id}:{unit.plan['case_digest']}",
        "input_revision": report.metadata["config_sha256"],
        "acceptance_contract": report.contracts[task_id],
        "strategy": unit.plan["variant_id"],
        "repetition": unit.plan["repetition"],
    }


def _timestamp(value: JsonValue) -> datetime:
    if not isinstance(value, str):
        raise CaseInputError("invalid-experiment", "observed times must be timestamps")
    instant = datetime.fromisoformat(value)
    if instant.utcoffset() is None:
        raise CaseInputError("invalid-experiment", "observed timestamps must include a time zone")
    return instant


def _acceptance_label(last: Observation, opportunity: Document) -> Document:
    outcome = last.record["outcome"]
    status = "accepted" if outcome == ACCEPTED else "defect" if last.record["outcome_reason"] == "late-defect" else "rejected"
    times = [last.record["ended_at"], *(review["recorded_at"] for review in last.reviews)]
    return {
        "opportunity": opportunity, "acceptance_contract": opportunity["acceptance_contract"],
        "revision": 1 + len(last.reviews), "status": status, "observed_at": max(times, key=_timestamp),
    }


def _cost_attempt(item: Observation, opportunity: Document) -> Document:
    usage = item.usage
    category = "experimental_evaluation" if (
        usage["cost_source"] == "attached" and usage.get("category") == "experimental_evaluation"
    ) else "workload"
    return {
        "attempt_id": item.record["attempt_key"], "opportunity": opportunity, "observed_at": item.record["ended_at"],
        "category": category, "cost": usage["cost_usd"], "complete": usage["coverage"] == "complete",
    }


def _mark_unknown_cost(cost: Document, attempts: list[Document], has_unobserved: bool) -> None:
    unknown = {attempt["category"] for attempt in attempts if attempt["cost"] is None}
    if has_unobserved:
        unknown.add("workload")
        cost.update(coverage="incomplete", combined_coverage="incomplete")
        if cost["accepted_count"]:
            cost["ratio_quality"] = "descriptive_incomplete"
    diagnostics = cast(list[JsonValue], cost["diagnostics"])
    for category, field in (("workload", "observed_workload_cost"),
                            ("experimental_evaluation", "experimental_evaluation_cost")):
        if category in unknown:
            diagnostics.append(f"unknown-{category.replace('_', '-')}-cost")
            if cost[field] == "0":
                cost[field] = None
    if "workload" in unknown and cost["cost_per_accepted"] == "0":
        cost["cost_per_accepted"] = None
    if unknown and cost["combined_cost"] == "0":
        cost["combined_cost"] = None


def _cost(units: list[Unit], report: ReportInput, *, has_unobserved: bool) -> Document:
    opportunities = []
    attempts = []
    labels = []
    for unit in units:
        opportunity = _opportunity(unit, report)
        opportunities.append(opportunity)
        attempts.extend(_cost_attempt(item, opportunity) for item in unit.observed)
        if unit.finished:
            labels.append(_acceptance_label(unit.finished[-1], opportunity))
    times = [row["observed_at"] for row in (*attempts, *labels)] or [report.metadata["started_at"]]
    verified = {canonical_json(label) for label in labels}
    longest_cost = max((len(cost) for row in attempts if isinstance(cost := row["cost"], str)), default=0)
    result = summarize_outcomes(
        attempts, labels, as_of=max(times, key=_timestamp), opportunities=opportunities,
        verify_acceptance=lambda label: canonical_json(label) in verified, include_experimental=True,
        max_cost_length=max(DEFAULT_MAX_COST_LENGTH, longest_cost),
    )
    _mark_unknown_cost(result, attempts, has_unobserved)
    return result


def _observed_sum(values: Sequence[int | None], attempts: int) -> int | None:
    known = [value for value in values if value is not None]
    return sum(known) if known and len(known) == attempts else None


def _usage(attempts: list[Observation], reserved: int) -> Document:
    calls = [cast(int | None, attempt.usage["calls"]) for attempt in attempts]
    rows = [cast(dict[str, int | None], attempt.usage["tokens"]) for attempt in attempts]
    return {
        "calls": {"sum": _observed_sum(calls, reserved), "known_attempts": sum(call is not None for call in calls)},
        "tokens": {**{name: _observed_sum([row[name] for row in rows], reserved) for name in TOKENS},
                   "known_attempts": sum(all(row[name] is not None for name in TOKENS) for row in rows)},
    }


def _elapsed(attempts: list[Observation]) -> Document:
    elapsed = sorted(cast(int, attempt.record["elapsed_ms"]) for attempt in attempts)
    count = len(elapsed)
    median = p90 = None
    if count:
        median = _ratio_text(elapsed[(count - 1) // 2] + elapsed[count // 2], 2)
        p90 = str(elapsed[(9 * count + 9) // 10 - 1])
    return {"sum": sum(elapsed), "median": median, "p90": p90, "n": count, "small_sample": count < 5}


def _in_denominator(outcome: str | None, analysis: Document | None) -> bool:
    if analysis is None or analysis["denominator"] == "planned":
        return True
    return outcome is not None and outcome not in CENSORED


def _task_means(units: list[Unit], report: ReportInput, analysis: Document) -> list[Fraction]:
    denominators: Counter[str] = Counter()
    accepted: Counter[str] = Counter()
    for unit in units:
        task_id = cast(str, unit.plan["task_id"])
        if _in_denominator(unit.outcome, analysis):
            denominators[task_id] += 1
            accepted[task_id] += unit.outcome == ACCEPTED
    task_order = [cast(str, task["task_id"]) for task in cast(list[Document], report.manifest["tasks"])]
    return [Fraction(accepted[task_id], denominators[task_id]) for task_id in task_order if denominators[task_id]]


def _resampled_totals(means: list[Fraction], seed: int, draws: int) -> tuple[list[int], int]:
    count = len(means)
    # All task means share a fixed denominator. Draw with integer addition and sort once.
    scale = lcm(*(mean.denominator for mean in means))
    numerators = [mean.numerator * (scale // mean.denominator) for mean in means]
    values = []
    for draw in range(1, draws + 1):
        total = 0
        for index in range(count):
            digest = hashlib.sha256(f"{seed}:{draw}:{index}".encode()).digest()
            total += numerators[int.from_bytes(digest[:8], "big") % count]
        values.append(total)
    return sorted(values), count * scale


def _acceptance_interval(units: list[Unit], report: ReportInput, analysis: Document | None) -> Document | None:
    if analysis is None or not (means := _task_means(units, report, analysis)):
        return None
    confidence = Fraction(cast(str, analysis["confidence"]))
    alpha = 1 - confidence
    if analysis["multiplicity"] == "bonferroni":
        candidates = sum(variant["availability"] in ("executable", "recorded")
                         and variant["variant_id"] != report.manifest["baseline_variant"]
                         for variant in cast(list[Document], report.manifest["variants"]))
        alpha /= max(1, candidates)
    draws = cast(int, analysis["resamples"])
    samples, denominator = _resampled_totals(means, cast(int, analysis["seed"]), draws)
    return {"lower": _ratio_text(samples[floor(alpha * draws / 2)], denominator),
            "upper": _ratio_text(samples[ceil((1 - alpha / 2) * draws) - 1], denominator),
            "confidence": _ratio_text(1 - alpha, 1)}


def _metrics(units: list[Unit], report: ReportInput) -> Document:
    analysis = cast(Document | None, report.manifest["analysis"])
    counts = [len(unit.attempts_started) for unit in units]
    started = sum(count > 0 for count in counts)
    reserved = sum(len(unit.reservations) for unit in units)
    attempts = [attempt for unit in units for attempt in unit.observed]
    finished = [attempt for unit in units for attempt in unit.finished]
    outcomes = Counter(unit.outcome for unit in units)
    censored = [unit.plan["unit_id"] for unit in units if unit.outcome in CENSORED]
    first = [attempt for attempt in finished if attempt.record["attempt_no"] == 1]
    missed = Counter(defect["severity"] for attempt in finished
                     for defect in cast(list[Document], attempt.record["missed_defects"]))
    return {
        "planned": len(units), "started": started, "completed": sum(bool(unit.finished) for unit in units),
        "pending": outcomes[None], "unit_outcomes": {key: value for key, value in outcomes.items() if key is not None},
        "accepted": {"count": outcomes[ACCEPTED],
                     "denominator": sum(_in_denominator(unit.outcome, analysis) for unit in units)},
        "censored": {"count": len(censored), "units": censored},
        "first_attempt_success": {"count": sum(attempt.record["outcome"] == ACCEPTED for attempt in first),
                                  "denominator": sum(unit.plan["attempt_key"] in unit.attempts_started for unit in units)},
        "missed_defects": {severity: missed[severity] for severity in SEVERITIES},
        **_usage(attempts, reserved),
        "attempts_per_unit": {"max": max(counts, default=0),
                              "mean": _ratio_text(sum(counts), started) if started else None},
        "fix_tasks": {"sum": _observed_sum([attempt.fix_tasks for attempt in attempts], reserved)},
        "elapsed_ms": _elapsed(attempts), "worker_time_ms": None,
        "cost": _cost(units, report, has_unobserved=reserved != len(attempts)),
        "acceptance_interval": _acceptance_interval(units, report, analysis),
    }


def _weaker_designs(manifest: Document) -> list[JsonValue]:
    environment = cast(Document, manifest["environment"])
    isolation = cast(Document | None, environment["accepted_weaker_isolation"]) or {}
    limits = cast(Document, manifest["limits"])
    names: list[JsonValue] = [name for name in ("hidden_material", "network") if isolation.get(name) is True]
    if limits["accept_unverified_cost_cap"] is True:
        names.append("accept_unverified_cost_cap")
    return names


def _isolation(report: ReportInput, tuning: list[Unit]) -> Document:
    metadata = cast(Document, report.metadata.get("isolation", {}))
    probe = cast(Document, metadata.get("attempts", {}))
    keys = {cast(str, unit.plan["attempt_key"]) for unit in tuning}
    keys.update(key for unit in tuning for key in unit.reservations)
    observed = {cast(str, attempt.record["attempt_key"]): {"result": attempt.record["isolation"]}
                for unit in tuning for attempt in unit.finished}
    attempts = {**observed, **{key: value for key, value in probe.items() if key in keys}}
    return {**metadata, "attempts": attempts}


def _report(report: ReportInput) -> Document:
    tuning: dict[str, list[Unit]] = defaultdict(list)
    measured = set()
    for unit in report.units:
        variant = cast(str, unit.plan["variant_id"])
        if unit.finished:
            measured.add(variant)
        if unit.plan["split"] == "tuning":
            tuning[variant].append(unit)
    variants = [{**{field: variant[field] for field in ("variant_id", "strategy", "availability")},
                 "measured": variant["variant_id"] in measured,
                 "splits": {"tuning": _metrics(tuning[cast(str, variant["variant_id"])], report), "holdout": "sealed"}}
                for variant in cast(list[Document], report.manifest["variants"])]
    tuning_units = [unit for units in tuning.values() for unit in units]
    attempts = [attempt for unit in tuning_units for attempt in unit.finished]
    diagnostics: list[JsonValue] = ["not-observed"]
    if report.manifest["analysis"] is None:
        diagnostics.append("no-analysis")
    return {
        "schema_version": 1, "kind": "observed", "experiment_id": report.manifest["experiment_id"],
        "config_sha256": report.metadata["config_sha256"], "retain_until": report.metadata["retain_until"],
        "cost_basis": "api-equivalent-usd", "holdout_revealed": False,
        "blinding": {cast(str, label): variant for variant, label in report.blinding.items()},
        "isolation": _isolation(report, tuning_units), "weaker_designs": _weaker_designs(report.manifest),
        "variants": variants, "comparisons": [], "contamination": [],
        "disputes_open": sorted(cast(str, attempt.record["attempt_key"]) for attempt in attempts if attempt.dispute_open),
        "exclusions": [{"attempt_key": attempt.record["attempt_key"], "rule_id": review["rule_id"]}
                       for attempt in attempts for review in attempt.reviews if review["kind"] == "exclusion"],
        "diagnostics": diagnostics,
    }


def _markdown_cell(value: str) -> str:
    escaped = html.escape(value, quote=False).replace("|", "&#124;").replace("`", "&#96;").replace("\n", "&#10;")
    return f"<code>{escaped}</code>"


def _table_rows(value: Document, prefix: str = "") -> Iterator[str]:
    for key, item in sorted(value.items()):
        label = f"{prefix}.{key}" if prefix else key
        if isinstance(item, dict) and item:
            yield from _table_rows(item, label)
        else:
            yield f"| {_markdown_cell(label)} | {_markdown_cell(canonical_json(item).decode('utf-8'))} |"


def _markdown(report: Document) -> bytes:
    rows = ["# Observed experiment report", "", "| Field | Value |", "| --- | --- |"]
    rows.extend(_table_rows({key: value for key, value in report.items() if key != "variants"}))
    for variant in cast(list[Document], report["variants"]):
        rows.extend(("", f"## Variant {variant['variant_id']}", "", "| Field | Value |", "| --- | --- |"))
        rows.extend(_table_rows({key: value for key, value in variant.items() if key != "splits"}))
        for name, metrics in cast(Document, variant["splits"]).items():
            rows.extend(("", f"### {name.title()}", "", "| Metric | Value |", "| --- | --- |"))
            rows.extend(_table_rows(metrics if isinstance(metrics, dict) else {"status": metrics}))
    return ("\n".join(rows) + "\n").encode("utf-8")


@contextmanager
def _reports_directory(directory: int) -> Iterator[int]:
    try:
        os.mkdir("reports", mode=0o700, dir_fd=directory)
    except FileExistsError:
        pass
    else:
        os.chmod("reports", 0o700, dir_fd=directory, follow_symlinks=False)
        os.fsync(directory)
    reports = os.open("reports", DIRECTORY_FLAGS, dir_fd=directory)
    try:
        if stat.S_IMODE(os.fstat(reports).st_mode) != 0o700:
            raise OSError("the reports directory must be private")
        yield reports
    finally:
        os.close(reports)


def _available_name(directory: int, generated: datetime) -> str:
    while True:
        name = generated.strftime("%Y%m%dT%H%M%SZ")
        try:
            os.stat(name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return name
        generated += timedelta(seconds=1)


def _publish_report(directory: int, report: Document, generated: datetime) -> str:
    with _reports_directory(directory) as reports:
        name = _available_name(reports, generated)
        staged = f".report.{uuid4().hex}"
        os.mkdir(staged, mode=0o700, dir_fd=reports)
        try:
            os.chmod(staged, 0o700, dir_fd=reports, follow_symlinks=False)
            output = os.open(staged, DIRECTORY_FLAGS, dir_fd=reports)
            try:
                runner._publish_experiment_file(output, "report.json", canonical_json(report))
                runner._publish_experiment_file(output, "report.md", _markdown(report))
                os.fsync(output)
            finally:
                os.close(output)
            os.rename(staged, name, src_dir_fd=reports, dst_dir_fd=reports)
        finally:
            shutil.rmtree(staged, dir_fd=reports, ignore_errors=True)
        os.fsync(reports)
    return name


def write_report(experiment: Path, *, source: Path = SOURCE) -> Document:
    """Write a private report from a consistent snapshot of the stored experiment."""
    with runner.open_experiment(experiment, source=source) as directory:
        report = _report(_read_input(directory, source))
        generated = datetime.now(timezone.utc)
        report["generated_at"] = runner._utc_timestamp(generated)
        name = _publish_report(directory, report, generated)
    output = experiment.absolute() / "reports" / name
    return {"schema_version": 1, "experiment_id": report["experiment_id"],
            "report_json": str(output / "report.json"), "report_md": str(output / "report.md")}
