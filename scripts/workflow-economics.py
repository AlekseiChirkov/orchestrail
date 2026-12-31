#!/usr/bin/env python3
"""Print the register, the sample size or the savings report of one frozen economic plan.

`plan` validates a plan and prints its register. `size` finds the sample size before any
evaluation. `evaluate` joins the plan with all its records to one savings report and can save
it as a private revision that is linked to its predecessor. The command runs no trial. Without
`--reports` it writes nothing.

Every operation needs an authority document and a statement that work may continue. Both are
read again directly before any result is saved or returned. The digests prove equal bytes and
never who wrote them, so a result grants nothing.

The report asks whether the evidence outside of the request is genuine. This command can check
only the authority of the plan. It answers every other question with no. So a report from this
command never supports an adoption: its outcome is `inconclusive` or `failure`.

Exit codes: 0 for a finished record with any outcome, 2 for refused input, 3 for a failure
whose effect is unknown. Errors are fixed codes and never contain a value from the input.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import errno
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any, BinaryIO, NoReturn, TextIO, cast

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

IS_COMPLETE = True
try:
    from atomic_filesystem import install_publication_file, open_publication_file
    import economics_decision as decision
    import economics_planning as planning
    import economics_protocol as protocol
    import economics_view as view
    from golden_cases import canonical_json, loads_json
    import golden_report
    import usage_telemetry_contract as contract
    import usage_telemetry_sources as sources
except ImportError:
    IS_COMPLETE = False

Json = dict[str, Any]
Clock = Callable[[], datetime]

EXIT_CODES = {
    **dict.fromkeys(("arguments_rejected", "input_unavailable", "input_rejected", "work_limit",
                     "authority_rejected", "authority_expired", "continuation_rejected",
                     "work_stopped", "reports_rejected", "predecessor_missing",
                     "predecessor_rejected", "plan_changed", "replication_removed",
                     "replication_finding_lost", "revision_conflict"), 2),
    **dict.fromkeys(("module_unavailable", "publication_failed", "output_failed",
                     "unexpected_failure"), 3)}
OPERATIONS = ("plan", "size", "evaluate")
INPUT_LIMIT = 32 * 1024 * 1024
DOCUMENT_LIMIT = 64 * 1024
REVISION_LIMIT = 64 * 1024 * 1024

# The authority and the plan name each other, so the document names the plan with this digest.
_NO_DIGEST = "0" * 64
_AUTHORITY_FIELDS = {"schema_version", "kind", "authority_id", "plan_digest", "operations",
                     "budget", "expires_at"}
_STOP_FACTS = ("stale_rule", "unauthorized_transfer", "missed_approval", "critical_failure",
               "hard_safeguard_loss")
_CONTINUATION_FIELDS = {"schema_version", "kind", "plan_digest", *_STOP_FACTS, "spent",
                        "expense_ids"}
_SIZING_FIELDS = {"schema_version", "kind", "plan", "calibration", "investment"}
_REVISION_FIELDS = {"schema_version", "kind", "revision", "predecessor_sha256", "report"}


class Stop(Exception):
    """End the command with one of the fixed codes."""

    def __init__(self, reason: str, stops: tuple[str, ...] = ()) -> None:
        super().__init__(reason)
        self.reason = reason
        self.stops = stops


@contextmanager
def _rejecting(reason: str) -> Iterator[None]:
    """Turn every validation error into one code that shows no detail."""
    try:
        yield
    except (ValueError, RecursionError) as error:
        raise Stop("work_limit" if str(error) == "work_limit" else reason) from None


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("invalid input")


# Arguments

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise Stop("arguments_rejected")


class _Path(argparse.Action):
    """Accept a usable path exactly once."""

    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace,
                 values: Any, option_string: str | None = None) -> None:
        try:
            _require(getattr(namespace, self.dest) is None and values.isprintable())
            sources._path_parts(values)
        except ValueError:
            parser.error("unusable path")
        setattr(namespace, self.dest, values)


def _parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = _Parser(add_help=False, allow_abbrev=False)
    operations = parser.add_subparsers(dest="operation", required=True)
    for name in OPERATIONS:
        operation = operations.add_parser(name, add_help=False, allow_abbrev=False)
        for option in ("--input", "--authority", "--continuation"):
            operation.add_argument(option, action=_Path, required=True)
        if name == "evaluate":
            operation.add_argument("--reports", action=_Path)
    return parser.parse_args(arguments)


# Private files

def _read_descriptor(descriptor: int, limit: int) -> bytes:
    """Read a private regular file with one name completely, or raise ValueError."""
    info = os.fstat(descriptor)
    _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
             and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1)
    with os.fdopen(os.dup(descriptor), "rb") as stream:
        data = stream.read(limit + 1)
    _require(len(data) <= limit)
    return data


def _read_document(path: str, limit: int, reason: str) -> Any:
    """Read one input. No part of its path may be a link."""
    with _rejecting(reason):
        try:
            descriptor = sources._open_regular(path)
        except OSError:
            raise Stop("input_unavailable") from None
        try:
            data = _read_descriptor(descriptor, limit)
        except OSError:
            raise Stop("input_unavailable") from None
        finally:
            os.close(descriptor)
        return loads_json(data.decode("utf-8"))


# Permission

def bound_plan_digest(plan: Json) -> str:
    """Return the plan digest that an authority document names."""
    unbound = {**plan, "authority": {**plan["authority"], "digest": _NO_DIGEST}}
    return cast(str, protocol.plan_digest(unbound))


def _check_authority(document: Any, plan: Json, operation: str, now: datetime) -> None:
    with _rejecting("authority_rejected"):
        contract._fields(document, _AUTHORITY_FIELDS)
        contract._version(document["schema_version"])
        contract._choice(document["kind"], frozenset({"economics_authority"}))
        frozen = plan["authority"]
        _require(contract.content_id(document) == frozen["digest"]
                 and all(document[name] == frozen[name]
                         for name in ("authority_id", "operations", "budget", "expires_at"))
                 and document["plan_digest"] == bound_plan_digest(plan)
                 and operation in frozen["operations"])
    moment = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    if contract._instant(moment) >= contract._instant(plan["authority"]["expires_at"]):
        raise Stop("authority_expired")


def _stops(document: Any, plan: Json) -> set[str]:
    """Return every reason against further work. The budget comes from the plan alone."""
    with _rejecting("continuation_rejected"):
        contract._fields(document, _CONTINUATION_FIELDS)
        contract._version(document["schema_version"])
        contract._choice(document["kind"], frozenset({"economics_continuation"}))
        _require(document["plan_digest"] == protocol.plan_digest(plan))
        facts = {name: document[name] for name in (*_STOP_FACTS, "spent", "expense_ids")}
        budget = {"value": view._budget(plan), "reason": None}
        return set(decision.check_continuation({**facts, "budget": budget})["reasons"])


def _permit(arguments: argparse.Namespace, plan: Json, clock: Clock,
            recorded: frozenset[str] = frozenset()) -> None:
    """Read both documents and end the command unless this operation is permitted now.

    A stop that the record itself reports is its result and no further work.
    """
    authority = _read_document(arguments.authority, DOCUMENT_LIMIT, "authority_rejected")
    _check_authority(authority, plan, arguments.operation, clock())
    statement = _read_document(arguments.continuation, DOCUMENT_LIMIT, "continuation_rejected")
    if stops := _stops(statement, plan) - recorded:
        raise Stop("work_stopped", tuple(sorted(stops)))


# Operations

def _load_plan(plan: Any) -> Json:
    with _rejecting("input_rejected"):
        checked: Json = protocol.validate_plan(plan)
        view._check_size(checked)
    return checked


def _read_request(arguments: argparse.Namespace) -> tuple[Json, Json]:
    """Return the input of an operation and its valid plan."""
    request = _read_document(arguments.input, INPUT_LIMIT, "input_rejected")
    if arguments.operation == "plan":
        return request, _load_plan(request)
    fields, kind = {"size": (_SIZING_FIELDS, "economics_sizing_request"),
                    "evaluate": (view._REQUEST_FIELDS, "economics_request")}[arguments.operation]
    with _rejecting("input_rejected"):
        view._check_kind(request, fields, kind)
    return request, _load_plan(request["plan"])


def _calculate(operation: str, request: Json, plan: Json) -> Json:
    with _rejecting("input_rejected"):
        if operation == "plan":
            return cast(Json, protocol.build_register(plan))
        if operation == "size":
            return _sizing(plan, request["calibration"], request["investment"])
        return _report(request)


def _operate(arguments: argparse.Namespace, clock: Clock, stderr: TextIO) -> bytes:
    """Run any operation. This is the only way to a result, and it checks permission twice."""
    request, plan = _read_request(arguments)
    is_report = arguments.operation == "evaluate"
    _permit(arguments, plan, clock, frozenset(decision.FAILURE_REASONS if is_report else ()))
    path = getattr(arguments, "reports", None)
    with nullcontext() if path is None else _open_reports(path) as directory:
        record = _calculate(arguments.operation, request, plan)
        answer = canonical_json(record)

        def permit() -> None:
            _permit(arguments, plan, clock, frozenset(record["reasons"] if is_report else ()))

        if directory is None:
            permit()
            return answer

        def permit_save() -> None:
            permit()
            _check_reports(directory, path)

        name, digest, is_new = _save(directory, record, permit_save)
    _note(stderr, f"{'saved' if is_new else 'existing'} {name} {digest}")
    return answer


def _sizing(plan: Json, table: Any, investment: Any) -> Json:
    """Size a trial from ordinary pairs and the planned investment, without any result."""
    _require(table is not None)
    view._check_calibration(table, plan)
    view._check_limits(plan, table)
    frozen, economics, contrast = plan["statistics"], plan["economics"], plan["contrast"]
    pair = dict(zip(("first", "second"), sorted(table["required_arms"])))
    calibration = planning.calibrate(table, **pair, seed=frozen["seed"], draws=frozen["draws"])
    unseen = {"value": None, "reason": "not_evaluated"}
    threshold = planning.threshold(
        noise=calibration["noise"], investment=investment, reserve=economics["risk_reserve"],
        forecast=economics["acceptance_forecast"], savings=unseen, lower=unseen)
    budget = view._budget(plan)
    simulated = planning.simulate_sizes(table, frozen, **pair, effect=contrast["effect"],
                                        h=threshold["h"], budget=budget)
    selection = planning.select_size(frozen, simulated, budget=budget,
                                     minimum_blocks=plan["minimum_blocks"],
                                     safeguards=plan["safeguards"])
    return {"schema_version": 1, "kind": "economics_sizing",
            **{name: plan[name] for name in ("series_id", "project_id", "revision")},
            "plan_digest": protocol.plan_digest(plan), "basis": contrast["basis"],
            "unit": contrast["unit"], "investment": threshold["investment"], "h": threshold["h"],
            "calibration": calibration, "simulated": simulated, "selection": selection}


def _report(request: Json) -> Json:
    """Build the report. Nothing here can prove any evidence except the checked authority."""
    authority = request["plan"]["authority"]
    return cast(Json, golden_report.absolute_savings_view(
        request, lambda record: record == authority))


# Revisions

def _check_reports(directory: int, path: str) -> None:
    """Require a private directory that is still at its place."""
    with _rejecting("reports_rejected"):
        info = os.fstat(directory)
        _require(info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700
                 and os.path.realpath(path) == os.path.abspath(path))
        try:
            place = os.stat(path)
        except OSError:
            raise Stop("reports_rejected") from None
        _require((place.st_dev, place.st_ino) == (info.st_dev, info.st_ino))


@contextmanager
def _open_reports(path: str) -> Iterator[int]:
    try:
        directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        raise Stop("reports_rejected") from None
    try:
        _check_reports(directory, path)
        yield directory
    finally:
        os.close(directory)


def _file_name(report: Json, revision: int) -> str:
    """Name a revision without showing its project or series."""
    key = contract.content_id({name: report[name] for name in ("project_id", "series_id")})
    return f"{key}.r{revision}.json"


def _read_saved(directory: int, name: str) -> bytes | None:
    """Return a saved file, None if nothing has this name, or raise ValueError."""
    try:
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                             dir_fd=directory)
    except FileNotFoundError:
        return None
    except OSError as error:
        info = os.stat(name, dir_fd=directory, follow_symlinks=False)
        _require(stat.S_ISREG(info.st_mode) and error.errno != errno.EACCES)
        raise
    try:
        return _read_descriptor(descriptor, REVISION_LIMIT)
    finally:
        os.close(descriptor)


def _load_revision(data: bytes, report: Json, revision: int) -> Json:
    """Return a saved revision of the same series after a complete check."""
    document = loads_json(data.decode("utf-8"))
    contract._fields(document, _REVISION_FIELDS)
    contract._version(document["schema_version"])
    contract._choice(document["kind"], frozenset({"economics_revision"}))
    saved = golden_report.validate_savings_view(document["report"])
    _require(data == _encoded(document) and document["revision"] == saved["revision"] == revision
             and all(saved[name] == report[name] for name in ("project_id", "series_id")))
    return cast(Json, document)


def _encoded(document: Json) -> bytes:
    return canonical_json(document) + b"\n"


def _predecessor(directory: int, report: Json) -> str | None:
    """Follow the links to the first revision and return the digest of the last one.

    All of them need the frozen plan of the new report. Its replications are compared with those
    of the last one.
    """
    first: str | None = None
    expected: str | None = None
    for revision in range(report["revision"] - 1, 0, -1):
        with _rejecting("predecessor_rejected"):
            data = _read_saved(directory, _file_name(report, revision))
            if data is None:
                raise Stop("predecessor_missing")
            digest = hashlib.sha256(data).hexdigest()
            _require(first is None or digest == expected)
            document = _load_revision(data, report, revision)
            expected = document["predecessor_sha256"]
            _require((expected is None) is (revision == 1))
        if not _has_same_plan(document["report"], report):
            raise Stop("plan_changed")
        if first is None:
            first = digest
            _require_kept(document["report"], report)
    return first


def _has_same_plan(older: Json, newer: Json) -> bool:
    """Tell whether two revisions have one frozen content and one frozen time."""
    return (older["frozen_digest"] == newer["frozen_digest"]
            and contract._instant(older["frozen_at"]) == contract._instant(newer["frozen_at"]))


def _require_kept(older: Json, newer: Json) -> None:
    """Refuse a report that hides a replication or a finding of its predecessor."""
    rows = {row["replication_id"]: row for row in newer["facts"]["replications"]}
    earlier = older["facts"]["replications"]
    if any(row["replication_id"] not in rows for row in earlier):
        raise Stop("replication_removed")
    if any(_has_lost(row, rows[row["replication_id"]]) for row in earlier):
        raise Stop("replication_finding_lost")


def _has_lost(older: Json, newer: Json) -> bool:
    """Tell whether a trial names another candidate or no longer states what it found."""
    before, after = older["report"]["value"], newer["report"]["value"]
    if any(older[name] != newer[name] for name in ("project_id", "candidate_digest")):
        return True
    if before is None or after is None:
        return before is not None
    return not _findings(before) <= _findings(after)


def _findings(report: Json) -> set[tuple[str, ...]]:
    """Return every adverse statement of a trial and what it means for the candidate.

    A failure belongs to the name and the role of its arm. A finished trial keeps both.
    """
    adverse = {*decision.FAILURE_REASONS, *decision._CANDIDATE_WORSE, *decision._NO_SAVING}
    return {*(("series", reason) for reason in adverse & set(report["reasons"])),
            *((arm["arm_id"], arm["role"], reason) for arm in report["failed_arms"]
              for reason in arm["reasons"]),
            *([("failed",)] if decision._reasons_against_candidate(report) else []),
            *([("claimed",)] if decision._arm_failures(report)
              | decision._adverse_reasons(report) else [])}


def _check_latest(directory: int, report: Json) -> None:
    """Refuse a new file while a later revision exists, because an older one was removed."""
    key = _file_name(report, 0).split(".")[0]
    pattern = re.compile(rf"{key}\.r([1-9][0-9]*)\.json")
    numbers = [int(match[1]) for match in map(pattern.fullmatch, os.listdir(directory)) if match]
    if any(number > report["revision"] for number in numbers):
        raise Stop("revision_conflict")


def _is_saved(directory: int, name: str, data: bytes) -> bool:
    """Tell whether exactly these bytes are saved. Anything else with the name is a conflict."""
    with _rejecting("revision_conflict"):
        saved = _read_saved(directory, name)
        _require(saved is None or saved == data)
    return saved is not None


def _install(directory: int, name: str, data: bytes) -> None:
    descriptor = open_publication_file(directory, "revision")
    try:
        os.fchmod(descriptor, 0o600)
        remaining = memoryview(data)
        while remaining:
            remaining = remaining[os.write(descriptor, remaining):]
        os.fsync(descriptor)
        install_publication_file(descriptor, directory, name)
    finally:
        os.close(descriptor)


def _save(directory: int, report: Json, permit: Callable[[], None]) -> tuple[str, str, bool]:
    """Save a report once under the lock of its directory, or find the equal saved one."""
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)  # Closing the directory releases it.
        data = _encoded({"schema_version": 1, "kind": "economics_revision",
                         "revision": report["revision"],
                         "predecessor_sha256": _predecessor(directory, report), "report": report})
        if len(data) > REVISION_LIMIT:
            raise Stop("work_limit")
        name = _file_name(report, report["revision"])
        is_new = not _is_saved(directory, name, data)
        if is_new:
            _check_latest(directory, report)
        permit()
        if is_new:
            try:
                _install(directory, name, data)
            except FileExistsError:
                pass  # A writer without the lock was faster. The check below decides.
            if not _is_saved(directory, name, data):
                raise OSError(errno.EIO, "the revision is not at its place")
        # An earlier writer may have stopped before its directory entry was durable.
        os.fsync(directory)
    except OSError:
        raise Stop("publication_failed") from None
    return name, hashlib.sha256(data).hexdigest(), is_new


# Command line

def _write(stream: BinaryIO, data: bytes) -> None:
    remaining = memoryview(data + b"\n")
    while remaining:
        written = stream.write(remaining)
        if not written:
            raise OSError("output failed")
        remaining = remaining[written:]
    stream.flush()


def _note(stderr: TextIO, text: str) -> None:
    try:
        stderr.write(f"workflow economics: {text}\n")
        stderr.flush()
    except Exception:
        pass  # The exit code still tells the caller what happened.


def _run(arguments: list[str], clock: Clock, stderr: TextIO) -> bytes:
    if not IS_COMPLETE:
        raise Stop("module_unavailable")
    return _operate(_parse_arguments(arguments), clock, stderr)


def main(arguments: list[str], stdout: BinaryIO, stderr: TextIO, clock: Clock) -> int:
    """Run one operation, print one record and return the exit code."""
    reason = None
    try:
        answer = _run(arguments, clock, stderr)
    except Stop as stop:
        reason = stop.reason
        if EXIT_CODES[reason] == 2:
            answer = canonical_json({"schema_version": 1, "kind": "economics_refusal",
                                     "reason": reason, "stops": list(stop.stops)})
    except Exception:  # Nobody can tell what happened, and the text could be private.
        reason = "unexpected_failure"
    if reason is None or EXIT_CODES[reason] == 2:
        try:
            _write(stdout, answer)
        except Exception:
            reason = "output_failed"
    if reason is None:
        return 0
    _note(stderr, reason)
    return EXIT_CODES[reason]


def _main() -> int:
    if None in (sys.stdin, sys.stdout, sys.stderr):
        return 3  # A file opened later would take the place of the closed stream.
    # Without a buffer nothing is left to fail while the interpreter shuts down.
    with open(sys.stdout.fileno(), "wb", buffering=0, closefd=False) as stdout:
        return main(sys.argv[1:], stdout, sys.stderr, lambda: datetime.now(timezone.utc))


if __name__ == "__main__":
    try:
        sys.exit(_main())
    except KeyboardInterrupt:
        # A traceback could show private paths of the operation that was interrupted.
        raise SystemExit(130) from None
