"""Report observed experiment outcomes and exact usage metrics."""

from __future__ import annotations

import fcntl
import hashlib
import html
import os
import re
import shutil
import stat
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor, lcm
from pathlib import Path
from typing import Any, BinaryIO, TypeAlias, cast
from uuid import uuid4

import golden_runner as runner
from golden_cases import CASE_CATALOG_PATH, CaseInputError, JsonValue, canonical_json, loads_json
from golden_evaluation import (
    EvaluationPolicy, _AUTOMATED_OUTCOMES, _RECEIPT_EVENTS, _automated_outcome, _finish_evidence,
    _read_revisions, _receipt_count, _replay, _validate_attempt,
)
from golden_manifest import (
    DIGEST_PATTERN, EFFORT_VALUES, SOURCE, VARIANT_ID_PATTERN, ManifestError, Schema,
    _Nullable, _choice, _decimal, _fields, _integer, _matches, _nonempty, _text, _timestamp as _record_timestamp,
)
from usage_telemetry_outcomes import DEFAULT_MAX_COST_LENGTH, _ratio_text, summarize_outcomes

Document: TypeAlias = dict[str, JsonValue]
ACCEPTED = "independently-accepted"
CENSORED = frozenset({"cancelled", "technically-incomplete", "excluded"})
TOKENS = ("input", "cached_input", "cache_write", "output")
SEVERITIES = ("critical", "important", "optional")
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

EXPERIMENT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
TASK_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")
VARIANT_ID = re.compile(VARIANT_ID_PATTERN)
HOLDOUT_EVENT = "holdout-revealed"
ISOLATION_DIMENSIONS = ("hidden_material", "network")
ISOLATION_VALUES = ("enforced", "weakened", "unverified")
_DIGEST = _matches(DIGEST_PATTERN, "a lowercase hexadecimal SHA-256 digest")
_ATTEMPT_FIELDS: dict[str, Schema] = {
    "task_id": _nonempty, "case": _nonempty, "workflow": _nonempty, "variant_id": _nonempty,
    "blinded_label": _matches(r"V-[0-9a-f]{8}", "a blinded variant label"),
    "repetition": _integer(1), "split": _choice("tuning", "holdout"),
    "execution_source": _choice("live", "recorded"), "seed_context": _choice("verified", "unverified"),
    "requested": {"model": _nonempty, "effort": _choice(*EFFORT_VALUES, "session-default")},
    "actual": {"model": _Nullable(_nonempty, False)},
    "adapter": {"name": _nonempty, "cli_version": _Nullable(_nonempty, False),
                "declaration_sha256": _Nullable(_DIGEST, False)},
    "isolation": {**dict.fromkeys(ISOLATION_DIMENSIONS, _choice("enforced", "weakened")),
                  "reason": _Nullable(_text, False)},
    "started_at": _record_timestamp,
    "elapsed_ms": _integer(0), "exit_code": _Nullable(_integer(), False),
    "outcome": _choice(*sorted(_AUTOMATED_OUTCOMES | {"excluded"})),
    "outcome_reason": _Nullable(_text, False),
    "golden": {"status": _choice("passed", "failed", "error", "not-run"),
               "expected_sha256": _Nullable(_DIGEST, False), "projection_sha256": _Nullable(_DIGEST, False)},
}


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
    blinding: Document
    policy: EvaluationPolicy
    attachments: dict[str, Document]
    receipts: dict[str, list[Document]]

    def validate(self, record: Document, plan: Document, *, has_revisions: bool, orphaned: bool) -> None:
        key, unit = cast(str, record["attempt_key"]), cast(str, plan["unit_id"])
        _validate_attempt(record, key, unit, self.manifest, has_revisions=has_revisions)
        check = {name: record[name] for name in _ATTEMPT_FIELDS if name in record}
        try:
            _fields(check, _ATTEMPT_FIELDS, "$", set())
            usage = cast(Document, record["usage"])
            if usage["cost_source"] == "attached" and "category" in usage:
                receipt = {name: usage[name] for name in runner._ATTACHED_USAGE}
                _fields(receipt, runner._ATTACHED_USAGE, "$.usage", set())
        except ManifestError as error:
            raise CaseInputError("invalid-attempt", str(error)) from error
        identity = ("task_id", "case", "workflow", "variant_id", "repetition", "split")
        if (any(record[field] != plan[field] for field in identity)
                or record["execution_source"] != plan["source"]
                or record["blinded_label"] != self.blinding[cast(str, plan["variant_id"])]):
            raise CaseInputError("invalid-attempt", f"attempt fields do not match the planned unit: {key}")
        if record["outcome"] == "excluded" and not has_revisions:
            raise CaseInputError("invalid-attempt", f"excluded attempt has no evaluation revision: {key}")
        if record["execution_source"] == "recorded" and not orphaned:
            interval = _timestamp(record["ended_at"]) - _timestamp(record["started_at"])
            elapsed = interval // timedelta(milliseconds=1)
            if elapsed < 0 or record["elapsed_ms"] != elapsed:
                raise CaseInputError("invalid-attempt", f"recorded elapsed_ms must match the UTC timestamps: {key}")

    def observation(self, record: Document, reviews: list[Document], dispute_open: bool = False) -> Observation:
        key = cast(str, record["attempt_key"])
        if key in self.attachments:
            record = runner._attached_record(record, self.attachments[key])
        return Observation(record, reviews, _fix_tasks(self.directory, key), dispute_open)

    def read(self, event: Document, plan: Document) -> Observation:
        key, unit = cast(str, event["attempt_key"]), cast(str, event["unit_id"])
        record = runner._stored_attempt(self.directory, key, unit)
        if record is None:
            raise CaseInputError("attempt-missing", f"experiment does not contain finished attempt {key}")
        reviews = _read_revisions(self.directory, key)
        finished = _finish_evidence(event)
        self.validate(record, plan, has_revisions=bool(reviews),
                      orphaned=finished == ("technically-incomplete", "orphaned"))
        if finished[0] == ACCEPTED and _automated_outcome(record, finished)[0] != ACCEPTED:
            raise CaseInputError("invalid-ledger", f"accepted finish contradicts attempt evidence: {key}")
        if reviews:
            history = _replay(record, event, reviews, self.policy)
            if record["outcome"] == "excluded" and not history.excluded:
                raise CaseInputError("invalid-attempt", f"excluded attempt has no exclusion revision: {key}")
            _receipt_count(self.receipts.pop(key, []), key, unit, history.receipts)
            return self.observation(history.materialize(record), reviews, history.dispute_open)

        _receipt_count(self.receipts.pop(key, []), key, unit, [])
        if (record["outcome"], record["outcome_reason"]) != finished:
            raise CaseInputError("invalid-attempt", f"stored attempt outcome differs from its finish receipt: {key}")
        return self.observation(record, [])

    def read_unfinished(self, key: str, plan: Document) -> Observation | None:
        record = runner._stored_attempt(self.directory, key, cast(str, plan["unit_id"]))
        if record is None:
            return None
        orphaned = (record.get("outcome"), record.get("outcome_reason")) == ("technically-incomplete", "orphaned")
        self.validate(record, plan, has_revisions=False, orphaned=orphaned)
        return self.observation(record, [])


def _planned_units(directory: int, config: str, manifest: Document, variants: set[str]) -> dict[str, Unit]:
    plan = _document(directory, "plan.json")
    entries = plan.get("units")
    if plan.get("config_sha256") != config or not isinstance(entries, list):
        raise CaseInputError("invalid-experiment", "the stored plan does not identify the experiment")
    tasks = {cast(str, task["task_id"]): task for task in cast(list[Document], manifest["tasks"])}
    units: dict[str, Unit] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise CaseInputError("invalid-experiment", "the stored plan must contain unit objects")
        unit_id, task_id, variant_id, repetition = (entry.get(field) for field in
                                                    ("unit_id", "task_id", "variant_id", "repetition"))
        if (not isinstance(task_id, str) or task_id not in tasks
                or not isinstance(variant_id, str) or variant_id not in variants
                or type(repetition) is not int or repetition < 1
                or unit_id != f"{task_id}.{variant_id}.r{repetition}" or unit_id in units):
            raise CaseInputError("invalid-experiment", "the stored plan must identify each manifest unit once")
        unit_id = cast(str, unit_id)
        task = tasks[task_id]
        if (any(entry.get(field) != task[field] for field in ("case", "workflow", "split", "case_digest"))
                or entry.get("source") not in ("live", "recorded")
                or entry.get("attempt_key") != runner._attempt_key(config, unit_id, 1)):
            raise CaseInputError("invalid-experiment", f"invalid planned fields for unit {unit_id}")
        units[unit_id] = Unit(entry)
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
            source = cast(Document, event["details"]).get("source")
            if source != unit.plan["source"]:
                raise CaseInputError("invalid-ledger", f"reservation source differs from the plan: {key}")
            unit.reservations.add(key)
            reserved.add(key)
            if source == "recorded":
                unit.attempts_started.add(key)
        elif kind == "launched" and key in unit.reservations:
            unit.launched = True
            unit.attempts_started.add(key)
        elif kind == "finished" and key in unit.reservations and key not in finished:
            unit.finished.append(reader.read(event, unit.plan))
            unit.attempts_started.add(key)
            finished.add(key)
        else:
            raise CaseInputError("invalid-ledger", f"{kind} event does not identify one matching reservation: {key}")
    for unit in units.values():
        for key in sorted(unit.reservations - finished):
            if observation := reader.read_unfinished(key, unit.plan):
                unit.unfinished.append(observation)
                unit.attempts_started.add(key)


def _report_id(value: JsonValue, pattern: re.Pattern[str], field: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise CaseInputError("invalid-experiment", f"invalid report {field}")
    return value


def _read_blinding(directory: int, manifest: Document, config: str) -> Document:
    expected: Document = {}
    for variant in cast(list[Document], manifest["variants"]):
        ident = _report_id(variant["variant_id"], VARIANT_ID, "variant identifier")
        if variant["strategy"] not in ("A", "B", "C", "D", "E", "F") or variant["availability"] not in (
            "executable", "recorded", "manual", "unavailable",
        ):
            raise CaseInputError("invalid-experiment", f"invalid report variant: {ident}")
        expected[ident] = "V-" + hashlib.sha256(f"{config}:{ident}".encode()).hexdigest()[:8]
    if _document(directory, "blinding.json") != expected:
        raise CaseInputError("invalid-experiment", "stored blinding labels do not match the experiment")
    return expected


def _read_receipts(ledger: list[Document]) -> tuple[dict[str, Document], dict[str, list[Document]]]:
    reservations: dict[str, str | None] = {}
    attachments: dict[str, Document] = {}
    evaluations: dict[str, list[Document]] = defaultdict(list)
    for row in ledger:
        kind, key, unit = row["event"], row["attempt_key"], row["unit_id"]
        if kind == "reserved" and isinstance(key, str):
            reservations[key] = cast(str | None, unit)
        if kind != "usage-attached" and kind not in _RECEIPT_EVENTS:
            continue
        if not isinstance(key, str) or key not in reservations or reservations[key] != unit:
            raise CaseInputError("invalid-ledger", "evidence receipt does not identify a reserved attempt")
        if kind == "usage-attached":
            details = cast(Document, row["details"])
            try:
                _fields(details, runner._ATTACHED_USAGE, "$", set())
            except ManifestError as error:
                raise CaseInputError("invalid-ledger", str(error)) from error
            attachments[key] = details
        else:
            evaluations[key].append(row)
    return attachments, evaluations


def _read_input(directory: int, source: Path) -> ReportInput:
    manifest = runner._stored_experiment_manifest(directory)
    _report_id(manifest["experiment_id"], EXPERIMENT_ID, "experiment identifier")
    for task in cast(list[Document], manifest["tasks"]):
        _report_id(task["task_id"], TASK_ID, "task identifier")
        if task.get("split") not in ("tuning", "holdout"):
            raise CaseInputError("invalid-experiment", "invalid report task split")
    metadata = _document(directory, "experiment.json")
    config = cast(str, metadata["config_sha256"])
    start = _timestamp(metadata.get("started_at"))
    retention = cast(Document, manifest["data"]).get("retention_days")
    if type(retention) is not int or retention < 1 or metadata.get("retain_until") != runner._retention_date(
        start.astimezone(timezone.utc).date(), retention,
    ):
        raise CaseInputError("invalid-experiment", "retain_until must be the experiment start date plus retention_days")
    blinding = _read_blinding(directory, manifest, config)
    contracts = _contracts(manifest, metadata, source)
    units = _planned_units(directory, config, manifest, set(blinding))
    ledger = runner.read_ledger(directory)
    attachments, receipts = _read_receipts(ledger)
    reader = ObservationReader(directory, manifest, blinding, EvaluationPolicy.from_manifest(manifest),
                               attachments, receipts)
    _observe(units, ledger, reader)
    if receipts:
        raise CaseInputError("invalid-ledger", "evaluation receipt does not identify a finished attempt")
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


def _task_order(manifest: Document) -> list[str]:
    return [cast(str, task["task_id"]) for task in cast(list[Document], manifest["tasks"])]


def _task_means(units: list[Unit], report: ReportInput, analysis: Document) -> list[Fraction]:
    denominators: Counter[str] = Counter()
    accepted: Counter[str] = Counter()
    for unit in units:
        task_id = cast(str, unit.plan["task_id"])
        if _in_denominator(unit.outcome, analysis):
            denominators[task_id] += 1
            accepted[task_id] += unit.outcome == ACCEPTED
    return [Fraction(accepted[task], denominators[task]) for task in _task_order(report.manifest) if denominators[task]]


def _sample_indices(count: int, seed: int, draw: int) -> Iterator[int]:
    for index in range(count):
        digest = hashlib.sha256(f"{seed}:{draw}:{index}".encode()).digest()
        yield int.from_bytes(digest[:8], "big") % count


def _interval_indices(alpha: Fraction, draws: int) -> tuple[int, int]:
    return floor(alpha * draws / 2), ceil((1 - alpha / 2) * draws) - 1


def _resampled_totals(means: list[Fraction], seed: int, draws: int) -> tuple[list[int], int]:
    count = len(means)
    # All task means share a fixed denominator. Draw with integer addition and sort once.
    scale = lcm(*(mean.denominator for mean in means))
    numerators = [mean.numerator * (scale // mean.denominator) for mean in means]
    values = [sum(numerators[index] for index in _sample_indices(count, seed, draw))
              for draw in range(1, draws + 1)]
    return sorted(values), count * scale


def _analysis_fraction(value: JsonValue, path: str, *, allow_zero: bool = False) -> Fraction:
    try:
        _decimal(fraction=True, allow_zero=allow_zero)(value, path)
    except ManifestError as error:
        raise ValueError(f"{error.path}: {error.message}") from error
    return Fraction(Decimal(cast(str, value)))


def _adjusted_alpha(manifest: Document, analysis: Document) -> Fraction:
    alpha = 1 - _analysis_fraction(analysis["confidence"], "$.analysis.confidence")
    if analysis["multiplicity"] == "bonferroni":
        candidates = sum(variant["availability"] in ("executable", "recorded")
                         and variant["variant_id"] != manifest["baseline_variant"]
                         for variant in cast(list[Document], manifest["variants"]))
        alpha /= max(1, candidates)
    return alpha


def _acceptance_interval(units: list[Unit], report: ReportInput, analysis: Document | None) -> Document | None:
    if analysis is None or not (means := _task_means(units, report, analysis)):
        return None
    alpha = _adjusted_alpha(report.manifest, analysis)
    draws = cast(int, analysis["resamples"])
    samples, denominator = _resampled_totals(means, cast(int, analysis["seed"]), draws)
    first, last = _interval_indices(alpha, draws)
    return {"lower": _ratio_text(samples[first], denominator),
            "upper": _ratio_text(samples[last], denominator),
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


def _isolation_result(value: JsonValue) -> Document:
    if not isinstance(value, dict):
        return {}
    return {name: value[name] for name in ISOLATION_DIMENSIONS if value.get(name) in ISOLATION_VALUES}


def _isolation(report: ReportInput, visible: list[Unit]) -> Document:
    stored = report.metadata.get("isolation")
    metadata: Document = stored if isinstance(stored, dict) else {}
    attempts = metadata.get("attempts")
    probes: Document = attempts if isinstance(attempts, dict) else {}
    keys = {cast(str, unit.plan["attempt_key"]) for unit in visible}
    keys.update(key for unit in visible for key in unit.reservations)
    results = {cast(str, attempt.record["attempt_key"]): _isolation_result(attempt.record["isolation"])
               for unit in visible for attempt in unit.finished}
    for key in keys:
        if isinstance(probe := probes.get(key), dict):
            if result := _isolation_result(probe.get("result")):
                results.setdefault(key, result)
    # Only policy decisions are public. Probe targets, paths and owner reasons are private evidence.
    output = _isolation_result(metadata)
    if metadata.get("mechanism") in ("none", "command-prefix"):
        output["mechanism"] = metadata["mechanism"]
    output["attempts"] = {key: {"result": result} for key, result in results.items() if result}
    return output


@dataclass(frozen=True)
class TaskEvidence:
    acceptance: Fraction | None
    accepted: int
    cost: Fraction
    issues: frozenset[str]


PairedTask: TypeAlias = tuple[TaskEvidence, TaskEvidence]


@dataclass(frozen=True)
class PromotionPlan:
    decision_split: str
    alpha: Fraction
    seed: int
    draws: int
    delta: Fraction
    r_max: Fraction


@dataclass(frozen=True)
class ComparisonInput:
    plan: PromotionPlan | None
    sealed: bool
    units: dict[str, list[Unit]]
    decision_tasks: dict[str, dict[str, TaskEvidence]]
    task_order: list[str]


@dataclass(frozen=True)
class Interval:
    estimate: Fraction
    lower: Fraction
    upper: Fraction

    def document(self) -> Document:
        return {name: _signed_number(value) for name, value in (
            ("estimate", self.estimate), ("lower", self.lower), ("upper", self.upper),
        )}


def _signed_number(value: Fraction) -> str:
    sign = "-" if value < 0 else ""
    return sign + _ratio_text(abs(value), 1)


def _hard_constraints(units: list[Unit]) -> dict[str, bool]:
    attempts = [attempt.record for unit in units for attempt in unit.observed]
    return {
        "no_critical_missed_defects": not any(
            defect["severity"] == "critical" for record in attempts
            for defect in cast(list[Document], record["missed_defects"])
        ),
        "test_first": all(cast(Document, record["assertions"]).get("SA-05") != "failed" for record in attempts),
    }


def _task_evidence(units: list[Unit], analysis: Document) -> TaskEvidence:
    accepted = sum(unit.outcome == ACCEPTED for unit in units)
    denominator = sum(_in_denominator(unit.outcome, analysis) for unit in units)
    cost = Fraction()
    issues: set[str] = set()
    for unit in units:
        observations = unit.observed
        if len(unit.attempts_started) != len(observations):
            issues.update(("incomplete-cost-coverage", "unknown-actual-model"))
        for attempt in observations:
            amount = attempt.usage["cost_usd"]
            if isinstance(amount, str):
                cost += Fraction(Decimal(amount))
            if amount is None or attempt.usage["coverage"] != "complete":
                issues.add("incomplete-cost-coverage")
            if cast(Document, attempt.record["actual"]).get("model") is None:
                issues.add("unknown-actual-model")
            if attempt.dispute_open:
                issues.add("open-dispute")
    acceptance = Fraction(accepted, denominator) if denominator else None
    return TaskEvidence(acceptance, accepted, cost, frozenset(issues))


def _decision_tasks(
    units: dict[str, list[Unit]], analysis: Document, contamination: set[str],
) -> dict[str, dict[str, TaskEvidence]]:
    decision_split = analysis["decision_split"]
    evidence = {}
    for variant, entries in units.items():
        by_task: dict[str, list[Unit]] = defaultdict(list)
        for unit in entries:
            task = cast(str, unit.plan["task_id"])
            if unit.plan["split"] == decision_split and task not in contamination:
                by_task[task].append(unit)
        evidence[variant] = {task: _task_evidence(group, analysis) for task, group in by_task.items()}
    return evidence


def _paired_cost_ratio(tasks: list[PairedTask]) -> Fraction | None:
    baseline_accepted = sum(baseline.accepted for baseline, _ in tasks)
    candidate_accepted = sum(candidate.accepted for _, candidate in tasks)
    baseline_cost = sum((baseline.cost for baseline, _ in tasks), Fraction())
    if not baseline_accepted or not candidate_accepted or not baseline_cost:
        return None
    candidate_cost = sum((candidate.cost for _, candidate in tasks), Fraction())
    return (candidate_cost / candidate_accepted) / (baseline_cost / baseline_accepted)


def _sample_interval(estimate: Fraction | None, samples: list[Fraction], alpha: Fraction) -> Interval | None:
    if estimate is None:
        return None
    samples.sort()
    first, last = _interval_indices(alpha, len(samples))
    return Interval(estimate, samples[first], samples[last])


def _paired_intervals(
    tasks: list[PairedTask], plan: PromotionPlan, *, cost_complete: bool,
) -> tuple[Interval | None, Interval | None]:
    if not tasks:
        return None, None
    count = len(tasks)
    differences = [candidate.acceptance - baseline.acceptance for baseline, candidate in tasks
                   if baseline.acceptance is not None and candidate.acceptance is not None]
    quality = sum(differences, Fraction()) / count if len(differences) == count else None
    ratio = _paired_cost_ratio(tasks) if cost_complete else None
    quality_samples: list[Fraction] = []
    ratio_samples: list[Fraction] = []
    for draw in range(1, plan.draws + 1):
        if quality is None and ratio is None:
            break
        indices = list(_sample_indices(count, plan.seed, draw))
        if quality is not None:
            quality_samples.append(sum((differences[index] for index in indices), Fraction()) / count)
        if ratio is not None:
            sample_ratio = _paired_cost_ratio([tasks[index] for index in indices])
            if sample_ratio is None:
                ratio = None
            else:
                ratio_samples.append(sample_ratio)
    return _sample_interval(quality, quality_samples, plan.alpha), _sample_interval(ratio, ratio_samples, plan.alpha)


def _comparison_intervals(
    evidence: ComparisonInput, baseline: str, candidate: str,
) -> tuple[Interval | None, Interval | None, set[str]]:
    if evidence.plan is None:
        return None, None, {"no-analysis"}
    if evidence.sealed:
        return None, None, {"holdout-sealed"}
    baseline_tasks = evidence.decision_tasks.get(baseline, {})
    candidate_tasks = evidence.decision_tasks.get(candidate, {})
    tasks = [(baseline_tasks[task], candidate_tasks[task]) for task in evidence.task_order
             if task in baseline_tasks and task in candidate_tasks]
    issues = {issue for arm in (baseline_tasks, candidate_tasks)
              for task in arm.values() for issue in task.issues}
    if len(tasks) < 2:
        issues.add("insufficient-paired-tasks")
    complete_cost = "incomplete-cost-coverage" not in issues
    quality, ratio = _paired_intervals(tasks, evidence.plan, cost_complete=complete_cost)
    if tasks and quality is None:
        issues.add("acceptance-denominator-zero")
    if tasks and ratio is None and complete_cost:
        issues.add("undefined-cost-ratio")
    return quality, ratio, issues


def _comparison_row(evidence: ComparisonInput, baseline: str, candidate: str) -> Document:
    hard = _hard_constraints(evidence.units.get(candidate, []))
    quality, ratio, insufficient = _comparison_intervals(evidence, baseline, candidate)
    plan = evidence.plan
    reasons: list[JsonValue] = []
    if not all(hard.values()):
        verdict = "do-not-promote"
        if not hard["no_critical_missed_defects"]:
            reasons.append("critical-missed-defect")
        if not hard["test_first"]:
            reasons.append("test-first-failed")
    elif insufficient:
        verdict = "insufficient-data"
        reasons.extend(sorted(insufficient))
    else:
        assert plan is not None and quality is not None and ratio is not None
        if quality.lower <= -plan.delta:
            reasons.append("quality-bound-not-met")
        if ratio.upper >= plan.r_max:
            reasons.append("cost-bound-not-met")
        verdict = "do-not-promote" if reasons else "promote"
    return {
        "candidate": candidate, "baseline": baseline, "decision_split": plan.decision_split if plan else None,
        "quality_diff": quality.document() if quality else None, "cost_ratio": ratio.document() if ratio else None,
        "confidence_adjusted": _ratio_text(1 - plan.alpha, 1) if plan else None,
        "hard_constraints": dict(hard), "verdict": verdict, "reasons": reasons,
    }


def _promotion_comparisons(report: ReportInput, *, revealed: bool, contamination: set[str]) -> list[JsonValue]:
    baseline = cast(str | None, report.manifest["baseline_variant"])
    if baseline is None:
        return []
    candidates = [cast(str, variant["variant_id"]) for variant in cast(list[Document], report.manifest["variants"])
                  if variant["variant_id"] != baseline]
    analysis = cast(Document | None, report.manifest["analysis"])
    units: dict[str, list[Unit]] = defaultdict(list)
    for unit in report.units:
        units[cast(str, unit.plan["variant_id"])].append(unit)
    plan = None
    sealed = False
    decision_tasks = {}
    if analysis is not None:
        if analysis["multiplicity"] == "holdout":
            candidates = [cast(str, analysis["selected_candidate"])]
        split = cast(str, analysis["decision_split"])
        quality = cast(Document, report.manifest["quality"])
        delta = _analysis_fraction(quality["delta"], "$.quality.delta", allow_zero=True)
        cost_limit = _analysis_fraction(analysis["r_max"], "$.analysis.r_max")
        plan = PromotionPlan(split, _adjusted_alpha(report.manifest, analysis), cast(int, analysis["seed"]),
                             cast(int, analysis["resamples"]), delta, cost_limit)
        sealed = split == "holdout" and not revealed
        if not sealed:
            decision_tasks = _decision_tasks(units, analysis, contamination)
    evidence = ComparisonInput(plan, sealed, units, decision_tasks, _task_order(report.manifest))
    return [_comparison_row(evidence, baseline, candidate) for candidate in candidates]


def _report(report: ReportInput, *, revealed: bool, contamination: set[str]) -> Document:
    tuning: dict[str, list[Unit]] = defaultdict(list)
    holdout: dict[str, list[Unit]] = defaultdict(list)
    measured = set()
    for unit in report.units:
        variant = cast(str, unit.plan["variant_id"])
        if unit.finished:
            measured.add(variant)
        if unit.plan["split"] == "tuning":
            tuning[variant].append(unit)
        elif revealed and unit.plan["task_id"] not in contamination:
            holdout[variant].append(unit)
    variants = []
    for variant in cast(list[Document], report.manifest["variants"]):
        ident = cast(str, variant["variant_id"])
        variants.append({
            **{field: variant[field] for field in ("variant_id", "strategy", "availability")},
            "measured": ident in measured,
            "splits": {"tuning": _metrics(tuning[ident], report),
                       "holdout": _metrics(holdout[ident], report) if revealed else "sealed"},
        })
    visible = [unit for split in (tuning, holdout) for units in split.values() for unit in units]
    attempts = [attempt for unit in visible for attempt in unit.finished]
    diagnostics: list[JsonValue] = ["not-observed"]
    if report.manifest["analysis"] is None:
        diagnostics.append("no-analysis")
    return {
        "schema_version": 1, "kind": "observed", "experiment_id": report.manifest["experiment_id"],
        "config_sha256": report.metadata["config_sha256"], "retain_until": report.metadata["retain_until"],
        "cost_basis": "api-equivalent-usd", "holdout_revealed": revealed,
        "blinding": {cast(str, label): variant for variant, label in report.blinding.items()},
        "isolation": _isolation(report, visible), "weaker_designs": _weaker_designs(report.manifest),
        "variants": variants, "contamination": sorted(contamination),
        "comparisons": _promotion_comparisons(report, revealed=revealed, contamination=contamination),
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


@contextmanager
def _family_journal(
    experiment: int, family: str, *, reveal: bool,
) -> Iterator[tuple[BinaryIO | None, int | None]]:
    """Lock one family journal for a consistent discovery and reveal snapshot."""
    with ExitStack() as stack:
        root = os.open("..", DIRECTORY_FLAGS, dir_fd=experiment)
        stack.callback(os.close, root)
        if reveal:
            try:
                os.mkdir(runner.FAMILY_JOURNAL_DIRECTORY, mode=0o700, dir_fd=root)
            except FileExistsError:
                pass
            else:
                os.chmod(runner.FAMILY_JOURNAL_DIRECTORY, 0o700, dir_fd=root, follow_symlinks=False)
                os.fsync(root)
        try:
            families = os.open(runner.FAMILY_JOURNAL_DIRECTORY, DIRECTORY_FLAGS, dir_fd=root)
            stack.callback(os.close, families)
            if stat.S_IMODE(os.fstat(families).st_mode) != 0o700:
                raise OSError("the family journal directory must be private")
            name = f"{family}.jsonl"
            layout = runner._family_experiment_layout(families) if name == runner.LEDGER_NAME else "no-experiment"
            if layout == "initialized" and not reveal:
                descriptor = None
            elif layout != "no-experiment":
                raise CaseInputError("family-journal-conflict",
                                     "the family journal path overlaps an experiment ledger")
            elif reveal:
                flags = os.O_RDWR | os.O_APPEND
                try:
                    descriptor = runner._regular_descriptor(name, flags | os.O_CREAT | os.O_EXCL, directory=families)
                except FileExistsError:
                    descriptor = runner._regular_descriptor(name, flags, directory=families)
                else:
                    try:
                        os.fchmod(descriptor, 0o600)
                    except OSError:
                        os.close(descriptor)
                        raise
            else:
                descriptor = runner._regular_descriptor(name, os.O_RDONLY, directory=families)
        except FileNotFoundError:
            if reveal:
                raise
            descriptor = None
        if descriptor is None:
            yield None, None
            return
        stream = stack.enter_context(os.fdopen(descriptor, "a+b" if reveal else "rb"))
        fcntl.flock(descriptor, fcntl.LOCK_EX if reveal else fcntl.LOCK_SH)
        metadata = os.fstat(descriptor)
        if metadata.st_nlink != 1 or stat.S_IMODE(metadata.st_mode) != 0o600:
            raise OSError("the family journal must be a private, singly linked file")
        yield stream, families


def _holdout_event(config: str, task_ids: list[str]) -> Document:
    return {"schema_version": 1, "event": HOLDOUT_EVENT, "config_sha256": config, "holdout_task_ids": task_ids}


def _other_reveals(journal: BinaryIO | None, config: str) -> set[str]:
    task_ids: set[str] = set()
    if journal is None:
        return task_ids
    journal.seek(0)
    for number, line in enumerate(journal, 1):
        try:
            event = loads_json(line.decode("utf-8"))
            if not isinstance(event, dict):
                raise ValueError("expected a reveal object")
            digest, ids = event.get("config_sha256"), event.get("holdout_task_ids")
            if (not isinstance(digest, str) or not re.fullmatch(DIGEST_PATTERN, digest) or not isinstance(ids, list)
                    or any(not isinstance(task, str) or not TASK_ID.fullmatch(task) for task in ids)
                    or ids != sorted(set(ids)) or line != canonical_json(_holdout_event(digest, ids)) + b"\n"):
                raise ValueError("expected a canonical holdout reveal event")
        except (ValueError, RecursionError) as error:
            raise CaseInputError("invalid-family-journal", f"invalid holdout reveal event at line {number}") from error
        if digest != config:
            task_ids.update(ids)
    return task_ids


def write_report(experiment: Path, *, reveal_holdout: bool = False, source: Path = SOURCE) -> Document:
    """Write a private report from a consistent snapshot of the stored experiment."""
    with runner.open_experiment(experiment, source=source) as directory:
        observed = _read_input(directory, source)
        family = _report_id(observed.manifest["experiment_family"], EXPERIMENT_ID, "experiment family")
        config = cast(str, observed.metadata["config_sha256"])
        tasks = {cast(str, task["task_id"]): task["split"] for task in cast(list[Document], observed.manifest["tasks"])}
        with _family_journal(directory, family, reveal=reveal_holdout) as (journal, families):
            contamination = _other_reveals(journal, config).intersection(tasks)
            report = _report(observed, revealed=reveal_holdout, contamination=contamination)
            generated = datetime.now(timezone.utc)
            report["generated_at"] = runner._utc_timestamp(generated)
            if reveal_holdout:
                assert journal is not None and families is not None
                holdouts = sorted(task for task, split in tasks.items() if split == "holdout")
                # Make the disclosure durable before any report can expose holdout results.
                journal.write(canonical_json(_holdout_event(config, holdouts)) + b"\n")
                journal.flush()
                os.fsync(journal.fileno())
                os.fsync(families)
            name = _publish_report(directory, report, generated)
    output = experiment.absolute() / "reports" / name
    return {"schema_version": 1, "experiment_id": report["experiment_id"],
            "report_json": str(output / "report.json"), "report_md": str(output / "report.md")}


def absolute_savings_view(request: Any, verify: Callable[[dict[str, Any]], Any]) -> dict[str, Any]:
    """Return the checked `economics_report` of one series of absolute savings.

    No other function needs `economics_view`, so it is loaded only here and below.
    """
    from economics_view import build_report

    return validate_savings_view(build_report(request, verify))


def validate_savings_view(report: Any) -> dict[str, Any]:
    """Return a finished `economics_report` unchanged or raise `ValueError`."""
    from economics_view import validate_report

    return validate_report(report)
