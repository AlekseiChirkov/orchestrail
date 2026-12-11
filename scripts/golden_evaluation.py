"""Publish blinded evidence and replay independent evaluations under the experiment lock."""

from __future__ import annotations

import os
import re
import shutil
import stat
import tempfile
from collections.abc import Callable, Iterator, Sequence, Set
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from itertools import chain, count
from pathlib import Path
from typing import TypeAlias, cast

import golden_runner as runner
from golden_capture import WORKSPACE_STAGES
from golden_cases import CONTEXT_DIRECTORY, CaseInputError, JsonValue, _DEFECT_SEVERITIES, canonical_json
from golden_manifest import (
    SOURCE, ManifestError, Schema, _Nullable, _choice, _fields, _integer, _nonempty, _timestamp, _version,
    configuration_hash,
)
from golden_semantics import _FENCE, derive_check_outcome

Document: TypeAlias = dict[str, JsonValue]
Outcome: TypeAlias = tuple[str, str | None]
Receipt: TypeAlias = tuple[str, Document]

_ACCEPTED = "independently-accepted"
_REJECTED = "rejected-by-criteria"
_INCOMPLETE = "technically-incomplete"
_AUTOMATED_OUTCOMES = {_ACCEPTED, _REJECTED, _INCOMPLETE, "cancelled", "stopped-by-policy"}
_RECEIPT_EVENTS = frozenset({"evaluation-recorded", "dispute-opened", "dispute-resolved", "exclusion-recorded"})
_EVIDENCE_STEPS = ("launch", "capture", "extract", "assert", "evaluate", "normalize")
_STEP_STATUSES = {"passed", "failed", "error", "skipped", "not-run"}
_CHECK_STATUSES = {"passed", "failed", "error", "skipped", "not-applicable"}
_HIDDEN_STATUSES = _CHECK_STATUSES | {"not-run"}
_ASSERTION_IDS = {f"SA-{number:02d}" for number in range(1, 16)}
_HIDDEN_CHECK_IDS = {"HC-1", "HC-2", "HC-3"}
_REVIEW_STATUSES = ("accepted", "rejected")
_RECORD_ACTION: dict[str, Schema] = {
    "evaluator": _nonempty, "kind": _choice("review", "late-defect", "dispute-resolution", "exclusion"),
    "status": _Nullable(_choice(*_REVIEW_STATUSES, "defect"), False),
    "defect_id": _Nullable(_nonempty, False), "severity": _Nullable(_choice(*sorted(_DEFECT_SEVERITIES)), False),
    "rule_id": _Nullable(_nonempty, False), "reason": _nonempty,
}
_RECORD_SCHEMA: dict[str, Schema] = {
    **_RECORD_ACTION, "schema_version": _version, "attempt_key": _nonempty,
    "revision": _integer(2), "recorded_at": _timestamp,
}


_QUEUE_FIELDS = ("attempt_key", "blinded_label", "task_id", "case", "workflow", "split")
_QUEUE_EVIDENCE = (Path("facts.json"), Path("assertions.json"), Path("hidden", "results.json"))
_REDACTED = "<redacted>"
_MARKDOWN_PIPE = re.compile(r"(?<!\\)\|")
_TABLE_DELIMITER = re.compile(r":?-+:?")
_SECTION_HEADING = re.compile(r" {0,3}#{1,2}(?:[ \t]|$)")
_MODEL_HEADING = re.compile(r" {0,3}##[ \t]+Model Selection(?:[ \t]+#+)?[ \t]*$")
_QUOTE_PREFIX = re.compile(r"(?: {0,3}>[ \t]?)*")
_TABLE_BOUNDARY = re.compile(
    r"(?: {4}|\t| {0,3}(?:#{1,6}(?:[ \t]|$)|(?:[-+*]|\d{1,9}[.)])(?:[ \t]|$)"
    r"|(?:\*[ \t]*){3,}$|(?:-[ \t]*){3,}$|(?:_[ \t]*){3,}$"
    r"|<!--|<\?|<![A-Z]|<!\[CDATA\["
    r"|</?(?:blockquote|details|div|hr|ol|p|pre|script|section|style|table|textarea|ul)(?=[ \t/>]|$)))",
    re.IGNORECASE,
)
_WorkspaceRedaction: TypeAlias = Callable[[list[str]], None]


@dataclass(frozen=True)
class _MarkdownLine:
    quote: str
    body: str
    end: str
    visible: bool

    @property
    def depth(self) -> int:
        return self.quote.count(">")

    def is_table_content(self) -> bool:
        return self.visible and bool(self.body.strip()) and _TABLE_BOUNDARY.match(self.body) is None


def _markdown_content(lines: list[str]) -> Iterator[_MarkdownLine]:
    fence = ""
    fence_depth = 0
    for line in lines:
        quote = _QUOTE_PREFIX.match(line)[0]
        depth = quote.count(">")
        body = line[len(quote):].rstrip("\r\n")
        end = line[len(quote) + len(body):]
        if depth < fence_depth:
            fence = ""
        marker = _FENCE.match(body)
        if marker and (not fence or depth == fence_depth):
            symbol = marker[1]
            info = body[marker.end():]
            if fence:
                if symbol.startswith(fence) and not info.strip():
                    fence = ""
                yield _MarkdownLine(quote, body, end, False)
                continue
            if symbol[0] != "`" or "`" not in info:
                fence, fence_depth = symbol, depth
        yield _MarkdownLine(quote, body, end, not fence)


def _table_cells(line: str) -> tuple[list[str], slice]:
    fragments = _MARKDOWN_PIPE.split(line)
    start = int(len(fragments) > 1 and not fragments[0].strip())
    end = len(fragments) - int(len(fragments) > 1 and not fragments[-1].strip())
    return fragments, slice(start, end)


def _table_model_columns(header: str, divider: str) -> tuple[int, ...]:
    header_fragments, header_cells = _table_cells(header)
    divider_fragments, divider_cells = _table_cells(divider)
    names, delimiters = header_fragments[header_cells], divider_fragments[divider_cells]
    if (len(header_fragments) == 1 or len(names) != len(delimiters)
            or not all(_TABLE_DELIMITER.fullmatch(cell.strip()) for cell in delimiters)):
        return ()
    return tuple(index for index, cell in enumerate(names) if cell.strip().startswith("Model"))


def _redact_table_row(line: _MarkdownLine, columns: tuple[int, ...]) -> str:
    fragments, cells = _table_cells(line.body)
    for column in columns:
        cell = cells.start + column
        if cell >= cells.stop:
            continue
        text = fragments[cell]
        prefix = text[:len(text) - len(text.lstrip())]
        suffix = text[len(text.rstrip()):] if text.strip() else ""
        fragments[cell] = prefix + _REDACTED + suffix
    return line.quote + "|".join(fragments) + line.end


def _redact_plan(lines: list[str]) -> None:
    markdown = list(_markdown_content(lines))
    index = 0
    while index + 1 < len(lines):
        header, divider = markdown[index:index + 2]
        if not header.is_table_content() or not divider.visible or header.depth != divider.depth:
            index += 1
            continue
        columns = _table_model_columns(header.body, divider.body)
        if not columns:
            index += 1
            continue
        index += 2
        while index < len(lines):
            line = markdown[index]
            if line.depth != header.depth or not line.is_table_content():
                break
            lines[index] = _redact_table_row(line, columns)
            index += 1


def _redact_task_state(lines: list[str]) -> None:
    in_model_section = False
    for index, line in enumerate(_markdown_content(lines)):
        if line.visible and not line.quote and _SECTION_HEADING.match(line.body):
            in_model_section = _MODEL_HEADING.fullmatch(line.body) is not None
        elif in_model_section:
            lines[index] = _REDACTED + line.end


def _write_queue_file(destination: Path, contents: bytes, *, executable: bool = False) -> None:
    with destination.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o700 if executable else 0o600)
        stream.write(contents)
        stream.flush()
        os.fsync(stream.fileno())


def _workspace_redaction(relative: Path) -> _WorkspaceRedaction | None:
    if relative.name == "plan.md":
        return _redact_plan
    if (relative.name == "state.md" and len(relative.parts) == 5
            and relative.parts[:2] == (CONTEXT_DIRECTORY, "tasks")
            and relative.parts[2] in {"todo", "completed"}):
        return _redact_task_state
    return None


def _copy_workspace_file(
    source: Path, destination: Path, mode: int, redactions: Set[_WorkspaceRedaction],
) -> None:
    descriptor = runner._regular_descriptor(source, os.O_RDONLY)
    with os.fdopen(descriptor, "rb") as stream:
        if redactions:
            lines = stream.read().decode("utf-8", errors="surrogateescape").splitlines(keepends=True)
            for redact in (_redact_plan, _redact_task_state):
                if redact in redactions:
                    redact(lines)
            contents = "".join(lines).encode("utf-8", errors="surrogateescape")
            _write_queue_file(destination, contents, executable=bool(mode & 0o111))
        else:
            with destination.open("xb") as copy:
                os.fchmod(copy.fileno(), 0o700 if mode & 0o111 else 0o600)
                shutil.copyfileobj(stream, copy)
                copy.flush()
                os.fsync(copy.fileno())


def _workspace_link_target(source: Path, relative: Path) -> Path | None:
    try:
        target = (source / relative).resolve(strict=True).relative_to(source)
    except (OSError, RuntimeError, ValueError):
        return None
    if ".git" in target.parts or not (source / target).is_file():
        return None
    return target


def _prepare_workspace_copy(source: Path, destination: Path) -> tuple[dict[Path, int], dict[Path, Path]]:
    def walk_error(error: OSError) -> None:
        raise error

    files: dict[Path, int] = {}
    links: dict[Path, Path] = {}
    runner._private_directory(destination)
    for directory, folders, names in os.walk(source, onerror=walk_error, followlinks=False):
        current = Path(directory)
        relative = current.relative_to(source)
        folders[:] = [name for name in folders if name != ".git" and not (current / name).is_symlink()]
        for name in folders:
            runner._private_directory(destination / relative / name)
        for name in names:
            if name == ".git":
                continue
            path = relative / name
            mode = (source / path).lstat().st_mode
            if stat.S_ISREG(mode):
                files[path] = mode
            elif stat.S_ISLNK(mode) and (target := _workspace_link_target(source, path)) is not None:
                links[path] = target
    return files, links


def _copy_review_workspace(source: Path, destination: Path) -> None:
    source = source.resolve(strict=True)
    files, links = _prepare_workspace_copy(source, destination)
    redactions: dict[Path, set[_WorkspaceRedaction]] = {}
    # A prescribed path can name a file whose real name has no redaction rule.
    for path in chain(files, links):
        redact = _workspace_redaction(path)
        if redact is not None:
            redactions.setdefault(links.get(path, path), set()).add(redact)
    for path, mode in files.items():
        rules = redactions.get(path) or frozenset()
        _copy_workspace_file(source / path, destination / path, mode, rules)
    for path, target in links.items():
        link = destination / path
        link.symlink_to(os.path.relpath(destination / target, link.parent))


def _blinding_pattern(manifest: Document, attempt: Document) -> re.Pattern[str]:
    variants = cast(list[Document], manifest["variants"])
    models = {
        cast(str, role["model"])
        for variant in variants for role in cast(dict[str, Document], variant["roles"]).values()
        if isinstance(role["model"], str)
    }
    actual = cast(Document, attempt["actual"])["model"]
    if isinstance(actual, str) and actual:
        models.add(actual)
    variant_ids = {cast(str, variant["variant_id"]) for variant in variants}
    identifiers = {cast(str, attempt["unit_id"]), *models, *variant_ids}
    parts = "|".join(map(re.escape, sorted(identifiers, key=lambda token: (-len(token), token))))
    return re.compile(rf"(?<![A-Za-z0-9])(?:{parts})(?![A-Za-z0-9])")


def _blinded_evidence(value: JsonValue, identifiers: re.Pattern[str]) -> JsonValue:
    if isinstance(value, str):
        return identifiers.sub(_REDACTED, value)
    if isinstance(value, list):
        return [_blinded_evidence(item, identifiers) for item in value]
    if not isinstance(value, dict):
        return value
    result: Document = {}
    for key, item in value.items():
        name = identifiers.sub(_REDACTED, key)
        if name != key and (name in value or name in result):
            name = next(candidate for index in count(2) if (candidate := f"{name} [{index}]") not in value
                        and candidate not in result)
        result[name] = _blinded_evidence(item, identifiers)
    return result


def _review_directory_exists(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(mode):
        raise OSError(f"expected a real review directory: {path}")
    return True


def _render_review_entry(destination: Path, attempt: Path, identities: re.Pattern[str]) -> None:
    capture = attempt / "capture"
    if _review_directory_exists(capture) and _review_directory_exists(capture / "workspace"):
        _copy_review_workspace(capture / "workspace", destination / "workspace")
    # Choose the published summaries explicitly so command output stays in capture.
    for relative in _QUEUE_EVIDENCE:
        parent = attempt / relative.parent
        if not _review_directory_exists(parent):
            continue
        descriptor = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            contents = runner._experiment_file(descriptor, relative.name)
        finally:
            os.close(descriptor)
        if contents is not None:
            value = runner._read_experiment_object(contents, relative.as_posix())
            target = destination / relative
            if target.parent != destination:
                runner._private_directory(target.parent, exist_ok=True)
            _write_queue_file(target, canonical_json(_blinded_evidence(value, identities)))


def _sync_review_directory(directory: Path) -> None:
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def publish_review_entry(directory: int, attempt: Path, record: Document, manifest: Document) -> None:
    """Publish the evaluator's private review copy before the finished event."""
    experiment = attempt.parent.parent
    if not os.path.samestat(os.fstat(directory), experiment.lstat()):
        raise OSError("the locked experiment directory was replaced")
    root = experiment / "evaluation-queue"
    runner._private_directory(root, exist_ok=True)
    entry = root / cast(str, record["attempt_key"])
    queue = canonical_json({field: record[field] for field in _QUEUE_FIELDS})
    if _review_directory_exists(entry):
        # A completed publication can precede an interrupted finished-event append.
        descriptor = os.open(entry, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            if runner._experiment_file(descriptor, "queue.json") != queue:
                raise OSError(f"existing review entry has different metadata: {entry.name}")
        finally:
            os.close(descriptor)
        _sync_review_directory(root)
        return

    with tempfile.TemporaryDirectory(prefix=".review-", dir=experiment) as temporary:
        stage = Path(temporary)
        stage.chmod(0o700)
        pending = stage / entry.name
        runner._private_directory(pending)
        _render_review_entry(pending, attempt, _blinding_pattern(manifest, record))
        _write_queue_file(pending / "queue.json", queue)
        for path, _, _ in os.walk(pending, topdown=False, followlinks=False):
            _sync_review_directory(Path(path))
        # The experiment lock serializes every publisher for this destination.
        pending.rename(entry)
        _sync_review_directory(root)


def _automated_outcome(attempt: Document, finished: Outcome) -> Outcome:
    outcome, reason = finished
    if outcome in {"cancelled", "stopped-by-policy"} or (outcome == _INCOMPLETE and reason is not None):
        return finished
    steps = cast(dict[str, Document], attempt["steps"])
    assertions = cast(Document, attempt["assertions"])
    hidden = cast(Document, attempt["hidden"])
    checks = derive_check_outcome(cast(Document, steps), assertions, hidden)
    if _INCOMPLETE in (outcome, checks) or steps["launch"]["status"] == "error":
        error_reason = next((steps[name].get("reason") for name in _EVIDENCE_STEPS
                             if steps[name]["status"] == "error"), None)
        return _INCOMPLETE, cast(str | None, error_reason)
    if checks == _REJECTED:
        return _REJECTED, reason
    return finished


def _inside_window(ended_at: datetime, record: Document, days: int | None) -> bool:
    elapsed = datetime.fromisoformat(cast(str, record["recorded_at"])) - ended_at
    return days is not None and 0 <= elapsed // timedelta(milliseconds=1) <= days * 86_400_000


@dataclass
class EvaluationHistory:
    automated: Outcome
    receipts: list[Receipt] = field(default_factory=list)
    late_defects: list[Document] = field(default_factory=list)
    excluded: bool = False
    dispute_open: bool = False
    resolution: JsonValue = None
    latest_review: JsonValue = None

    def apply(
        self, record: Document, *, ended_at: datetime | None, rules: Set[str], days: int | None,
    ) -> None:
        kind, status = record["kind"], record["status"]
        details = {name: record[name] for name in ("revision", "kind", "status")}
        if kind == "exclusion":
            self.excluded |= record["rule_id"] in rules
            self.receipts.append(("exclusion-recorded", {**details, "rule_id": record["rule_id"]}))
        elif kind == "dispute-resolution":
            self.dispute_open = False
            self.resolution = status
            self.receipts.append(("dispute-resolved", details))
        elif kind == "late-defect":
            assert ended_at is not None
            defect = {"defect_id": record["defect_id"], "severity": record["severity"], "source": "late"}
            details.update(defect)
            if _inside_window(ended_at, record, days):
                if defect not in self.late_defects:
                    self.late_defects.append(defect)
            else:
                details["reason"] = "outside-window"
            self.receipts.append(("evaluation-recorded", details))
        else:
            self.latest_review = status
            self.receipts.append(("evaluation-recorded", details))
            contradicts_automation = (status == "accepted") != (self.automated[0] == _ACCEPTED)
            if contradicts_automation and not self.dispute_open:
                self.dispute_open = True
                self.receipts.append(("dispute-opened", details))

    def outcome(self) -> Outcome:
        if self.excluded:
            return "excluded", None
        if self.automated[0] in {"cancelled", "stopped-by-policy", _INCOMPLETE}:
            return self.automated
        if self.late_defects:
            return _REJECTED, "late-defect"
        if self.resolution is not None:
            return (_ACCEPTED if self.resolution == "accepted" else _REJECTED), None
        if self.dispute_open:
            return _REJECTED, "dispute-open"
        if self.automated[0] == _REJECTED or self.latest_review == "rejected":
            return _REJECTED, self.automated[1]
        return _ACCEPTED, None

    def materialize(self, attempt: Document) -> Document:
        outcome, reason = self.outcome()
        missed = [defect for defect in cast(list[Document], attempt["missed_defects"]) if defect["source"] != "late"]
        if attempt.get("workflow_claimed_success") is True:
            missed.extend(self.late_defects)
        return {**attempt, "outcome": outcome, "outcome_reason": reason, "missed_defects": cast(list[JsonValue], missed)}


def attempt_outcome(
    attempt: Document, automated: Outcome, records: Sequence[Document] = (), *,
    exclusion_rules: Set[str] = frozenset(), followup_window_days: int | None = None,
) -> Outcome:
    """Apply the ordered outcome rules to automated evidence and chronological evaluation records."""
    history = EvaluationHistory(_automated_outcome(attempt, automated))
    for record in records:
        ended_at = datetime.fromisoformat(cast(str, attempt["ended_at"])) if record["kind"] == "late-defect" else None
        history.apply(record, ended_at=ended_at, rules=exclusion_rules, days=followup_window_days)
    return history.outcome()


@dataclass(frozen=True)
class EvaluationPolicy:
    resolver: str | None
    rules: frozenset[str]
    followup_days: int | None

    @classmethod
    def from_manifest(cls, document: Document) -> EvaluationPolicy:
        evaluation = document.get("evaluation")
        rules = document.get("exclusion_rules")
        quality = document.get("quality")
        if not isinstance(evaluation, dict) or not isinstance(rules, list):
            raise CaseInputError("invalid-experiment", "stored manifest has no evaluation and exclusion policy")
        resolver = evaluation.get("dispute_resolver")
        if resolver is not None and not isinstance(resolver, str):
            raise CaseInputError("invalid-experiment", "stored dispute resolver must be a name or null")
        rule_ids = set()
        for rule in rules:
            if not isinstance(rule, dict) or not isinstance(rule.get("rule_id"), str):
                raise CaseInputError("invalid-experiment", "stored exclusion rule has no rule ID")
            rule_ids.add(cast(str, rule["rule_id"]))
        days = None
        if quality is not None:
            days = quality.get("followup_window_days") if isinstance(quality, dict) else None
            if type(days) is not int or days < 0:
                raise CaseInputError("invalid-experiment", "stored follow-up window must be a nonnegative day count")
        return cls(resolver, frozenset(rule_ids), days)


def _validate_record(record: Document, schema: dict[str, Schema]) -> None:
    try:
        _fields(record, schema, "$", set())
        canonical_json(record)
    except (ManifestError, UnicodeError) as error:
        raise CaseInputError("invalid-evaluation", str(error)) from error
    kind, status = record["kind"], record["status"]
    defect_id, severity, rule_id = (record[field_name] for field_name in ("defect_id", "severity", "rule_id"))
    if kind == "late-defect":
        valid = status == "defect" and defect_id is not None and severity is not None and rule_id is None
    elif kind == "exclusion":
        valid = status is None and rule_id is not None and defect_id is None and severity is None
    else:
        valid = status in _REVIEW_STATUSES and defect_id is None and severity is None and rule_id is None
    if not valid:
        raise CaseInputError("invalid-evaluation", f"status and evidence fields do not match {kind}")


def _authorize_record(record: Document, history: EvaluationHistory, policy: EvaluationPolicy) -> None:
    if record["kind"] == "exclusion" and record["rule_id"] not in policy.rules:
        raise CaseInputError("unknown-exclusion-rule", "the exclusion rule is absent from the stored manifest")
    if record["kind"] == "dispute-resolution":
        if record["evaluator"] != policy.resolver:
            raise CaseInputError("dispute-resolver-required", "only the manifest's dispute resolver can resolve disputes")
        if not history.dispute_open:
            raise CaseInputError("dispute-not-open", "the attempt has no open dispute")


@contextmanager
def _evaluation_directory(directory: int, key: str, *, create: bool = False) -> Iterator[int | None]:
    with ExitStack() as stack:
        for name in ("evaluations", key):
            if create:
                try:
                    os.mkdir(name, mode=0o700, dir_fd=directory)
                except FileExistsError:
                    pass
                else:
                    os.chmod(name, 0o700, dir_fd=directory, follow_symlinks=False)
            try:
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            except FileNotFoundError:
                if create:
                    raise
                yield None
                return
            stack.callback(os.close, child)
            if create:
                os.fsync(directory)
            directory = child
        yield directory


def _read_revisions(directory: int, key: str) -> list[Document]:
    with _evaluation_directory(directory, key) as evidence:
        if evidence is None:
            return []
        names = {name for name in os.listdir(evidence) if not name.startswith(".")}
        expected = [f"{revision}.json" for revision in range(2, len(names) + 2)]
        if names != set(expected):
            raise CaseInputError("invalid-evaluation", f"evaluation revisions for {key} must be contiguous from 2")
        records = []
        for revision, name in enumerate(expected, 2):
            raw = runner._required_experiment_file(evidence, name)
            record = runner._read_experiment_object(raw, name)
            _validate_record(record, _RECORD_SCHEMA)
            if record["attempt_key"] != key or record["revision"] != revision:
                raise CaseInputError("invalid-evaluation", f"evaluation identity does not match {key}/{name}")
            records.append(record)
    return records


def _finish_evidence(event: Document) -> Outcome:
    details = cast(Document, event["details"])
    outcome, reason = details.get("outcome"), details.get("reason")
    if not isinstance(outcome, str) or outcome not in _AUTOMATED_OUTCOMES or (
        reason is not None and not isinstance(reason, str)
    ):
        raise CaseInputError("invalid-ledger", "the finished attempt has invalid automated outcome evidence")
    return outcome, reason


def _valid_step(step: JsonValue) -> bool:
    if not isinstance(step, dict) or step.keys() not in ({"status", "reason"}, {"status", "reason", "source"}):
        return False
    status, reason = step["status"], step["reason"]
    return (
        isinstance(status, str) and status in _STEP_STATUSES
        and (reason is None or isinstance(reason, str))
        and ("source" not in step or isinstance(step["source"], str))
    )


def _valid_checks(checks: JsonValue, identifiers: set[str], statuses: set[str]) -> bool:
    return (
        isinstance(checks, dict) and checks.keys() <= identifiers
        and all(isinstance(value, str) and value in statuses for value in checks.values())
    )


def _valid_defect(defect: JsonValue) -> bool:
    if not isinstance(defect, dict) or defect.keys() != {"defect_id", "severity", "source"}:
        return False
    defect_id, severity = defect["defect_id"], defect["severity"]
    return (
        isinstance(defect_id, str) and bool(defect_id.strip())
        and isinstance(severity, str) and severity in _DEFECT_SEVERITIES
        and defect["source"] in ("hidden", "late")
    )


def _validate_policy_evidence(record: Document, key: str, unit: str, *, has_revisions: bool) -> None:
    # The ledger's unit identity is authoritative for launch policy.
    parts = unit.split(".")
    if len(parts) != 3 or record.get("variant_id") != parts[1]:
        raise CaseInputError("invalid-attempt", f"attempt variant does not match its unit: {key}")
    if not _valid_checks(record.get("assertions", {}), _ASSERTION_IDS, _CHECK_STATUSES):
        raise CaseInputError("invalid-attempt", f"attempt has invalid assertion evidence: {key}")
    hidden = record.get("hidden", {})
    if not _valid_checks(hidden, _HIDDEN_CHECK_IDS, _HIDDEN_STATUSES):
        raise CaseInputError("invalid-attempt", f"attempt has invalid hidden check evidence: {key}")

    claimed = record.get("workflow_claimed_success")
    if claimed is not None and type(claimed) is not bool:
        raise CaseInputError("invalid-attempt", f"attempt workflow claim must be boolean or null: {key}")
    defects = record.get("missed_defects", [])
    if not isinstance(defects, list) or not all(_valid_defect(defect) for defect in defects):
        raise CaseInputError("invalid-attempt", f"attempt has invalid missed defect evidence: {key}")
    if defects and claimed is not True:
        raise CaseInputError("invalid-attempt", f"missed defects require workflow-claimed success: {key}")
    sources = {defect["source"] for defect in cast(list[dict[str, str]], defects)}
    if "hidden" in sources and cast(Document, hidden).get("HC-3") != "failed":
        raise CaseInputError("invalid-attempt", f"hidden missed defects require a failed defect summary: {key}")
    if "late" in sources and not has_revisions:
        raise CaseInputError("invalid-attempt", f"late missed defects require evaluation revisions: {key}")


def _validate_attempt(record: Document, key: str, unit: str, document: Document, *, has_revisions: bool) -> None:
    attempt_no = record.get("attempt_no")
    if (record.get("attempt_key") != key or record.get("unit_id") != unit
            or record.get("experiment_id") != document.get("experiment_id")
            or type(attempt_no) is not int or attempt_no < 1
            or key != runner._attempt_key(configuration_hash(document), unit, attempt_no)):
        raise CaseInputError("invalid-attempt", f"attempt identity does not match its experiment and reservation: {key}")
    try:
        _timestamp(record.get("ended_at"), "$.ended_at")
        canonical_json(record)
        runner._validate_attempt_usage(record.get("usage"))
    except ValueError as error:
        raise CaseInputError("invalid-attempt", str(error)) from error

    steps = record.get("steps")
    if (not isinstance(steps, dict) or steps.keys() != set(WORKSPACE_STAGES)
            or not all(_valid_step(step) for step in steps.values())):
        raise CaseInputError("invalid-attempt", f"attempt has invalid step evidence: {key}")
    if not {"assertions", "hidden", "workflow_claimed_success", "missed_defects"} <= record.keys():
        raise CaseInputError("invalid-attempt", f"attempt is missing quality evidence: {key}")
    _validate_policy_evidence(record, key, unit, has_revisions=has_revisions)


def _replay(record: Document, finish: Document, revisions: Sequence[Document], policy: EvaluationPolicy) -> EvaluationHistory:
    history = EvaluationHistory(_automated_outcome(record, _finish_evidence(finish)))
    ended_at = datetime.fromisoformat(cast(str, record["ended_at"]))
    for revision in revisions:
        _authorize_record(revision, history, policy)
        history.apply(revision, ended_at=ended_at, rules=policy.rules, days=policy.followup_days)
    return history


def read_reviewed_attempt(directory: int, record: Document, finish: Document, document: Document) -> Document:
    """Read the effective attempt even if its evaluation revision outlived an interrupted update."""
    key, unit = cast(str, finish["attempt_key"]), cast(str, finish["unit_id"])
    if not isinstance(key, str) or not runner.ATTEMPT_KEY.fullmatch(key) or not isinstance(unit, str):
        raise CaseInputError("invalid-ledger", "the finished attempt must identify its attempt and unit")
    revisions = _read_revisions(directory, key)
    if not revisions:
        _validate_policy_evidence(record, key, unit, has_revisions=False)
        outcome, reason = _finish_evidence(finish)
        return {**record, "outcome": outcome, "outcome_reason": reason}
    _validate_attempt(record, key, unit, document, has_revisions=True)
    return _replay(record, finish, revisions, EvaluationPolicy.from_manifest(document)).materialize(record)


def _attempt_finish(events: Sequence[Document], key: str) -> Document:
    reserved, finished = [], []
    for event in events:
        if event["attempt_key"] != key:
            continue
        if event["event"] == "reserved":
            reserved.append(event)
        elif event["event"] == "finished":
            finished.append(event)
    if not reserved:
        raise CaseInputError("attempt-missing", f"experiment does not contain attempt {key}")
    if not finished:
        raise CaseInputError("attempt-unfinished", f"cannot evaluate an unfinished attempt: {key}")
    if (len(reserved) != 1 or len(finished) != 1 or not isinstance(finished[0]["unit_id"], str)
            or reserved[0]["unit_id"] != finished[0]["unit_id"]
            or cast(int, reserved[0]["seq"]) >= cast(int, finished[0]["seq"])):
        raise CaseInputError("invalid-ledger", f"finished attempt does not match a single reservation: {key}")
    return finished[0]


def read_unit_outcome(experiment: Path, unit_id: str, *, source: Path = SOURCE) -> Outcome:
    """Derive the unit outcome from its latest finish, initial refusal, or absence of either."""
    with runner.open_experiment(experiment, source=source) as directory:
        document = runner._stored_experiment_manifest(directory)
        events = [event for event in runner.read_ledger(directory) if event["unit_id"] == unit_id]
        finish = next((event for event in reversed(events) if event["event"] == "finished"), None)
        if finish is not None:
            key = finish["attempt_key"]
            if not isinstance(key, str) or not runner.ATTEMPT_KEY.fullmatch(key):
                raise CaseInputError("invalid-ledger", "the finished attempt must have a valid attempt key")
            record = runner._stored_attempt(directory, key, unit_id)
            if record is None:
                raise CaseInputError("attempt-missing", f"experiment does not contain finished attempt {key}")
            current = read_reviewed_attempt(directory, record, finish, document)
            return cast(str, current["outcome"]), cast(str | None, current.get("outcome_reason"))
        if not any(event["event"] == "launched" for event in events):
            refusal = next((event for event in reversed(events) if event["event"] == "refused"), None)
            if refusal is not None:
                return "stopped-by-policy", cast(str | None, cast(Document, refusal["details"]).get("reason"))
    return "pending", None


def _receipt_count(events: Sequence[Document], key: str, unit: str, receipts: list[Receipt]) -> int:
    observed = [(event["event"], event["unit_id"], event["details"]) for event in events
                if event["attempt_key"] == key and event["event"] in _RECEIPT_EVENTS]
    if observed != [(name, unit, details) for name, details in receipts[:len(observed)]]:
        raise CaseInputError("invalid-ledger", f"evaluation receipts do not match the immutable revisions for {key}")
    return len(observed)


def record_evaluation(experiment: Path, key: str, action: Document, *, source: Path = SOURCE) -> Document:
    """Append one immutable evaluation or complete publication of an interrupted identical action."""
    if not runner.ATTEMPT_KEY.fullmatch(key):
        raise CaseInputError("invalid-attempt-key", "--attempt must be an attempt key from the experiment")
    _validate_record(action, _RECORD_ACTION)
    with runner.open_experiment(experiment, source=source) as directory:
        document = runner._stored_experiment_manifest_for_update(directory)
        policy = EvaluationPolicy.from_manifest(document)
        events = runner.read_ledger(directory)
        finish = _attempt_finish(events, key)
        unit = cast(str, finish["unit_id"])
        with runner._open_attempt(directory, key) as attempt_dir:
            record = runner._read_experiment_object(runner._required_experiment_file(attempt_dir, "attempt.json"),
                                                    "attempt.json")
            revisions = _read_revisions(directory, key)
            _validate_attempt(record, key, unit, document, has_revisions=bool(revisions))
            history = _replay(record, finish, revisions, policy)
            receipt_count = _receipt_count(events, key, unit, history.receipts)
            current = history.materialize(record)
            interrupted = receipt_count < len(history.receipts) or current != record
            retry = interrupted and bool(revisions) and all(revisions[-1][name] == value
                                                            for name, value in action.items())
            if retry:
                revision = revisions[-1]
            else:
                _authorize_record(action, history, policy)
                revision = {**action, "schema_version": 1, "attempt_key": key, "revision": len(revisions) + 2,
                            "recorded_at": runner._utc_timestamp(datetime.now(timezone.utc))}
                history.apply(revision, ended_at=datetime.fromisoformat(cast(str, record["ended_at"])),
                              rules=policy.rules, days=policy.followup_days)
                current = history.materialize(record)

            with _evaluation_directory(directory, key, create=True) as evaluation_dir:
                assert evaluation_dir is not None
                if not retry:
                    runner._publish_experiment_file(
                        evaluation_dir, f"{revision['revision']}.json", canonical_json(revision),
                    )
                os.fsync(evaluation_dir)
            if current != record:
                runner._publish_experiment_file(attempt_dir, "attempt.json", canonical_json(current), replace=True)
            # Receipts mark the projection complete only after both documents are durable.
            os.fsync(attempt_dir)
            for name, details in history.receipts[receipt_count:]:
                runner.append_ledger(directory, event=name, unit_id=unit, attempt_key=key, details=details)
    return {"schema_version": 1, "attempt_key": key, "unit_id": unit, "revision": revision["revision"],
            "outcome": current["outcome"], "outcome_reason": current["outcome_reason"]}
