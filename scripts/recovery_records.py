"""Save the intent of worker dispatches and checks before anything starts, and guard each check.

The private journal lies in the Git common directory, so all worktrees of a repository share it and
no check reads it as an input. Each project and task has its own part of `orchestrail-recovery`:

    <task digest>/lock                              writers of this task, held briefly
    <task digest>/review-<digest>.lock              one running check of a review
    <task digest>/<operation key>/00000001.json     one revision, never replaced
    <task digest>/<operation key>/answer.json       what the helper printed for this attempt
    <task digest>/quarantine/<digest>.json          bytes that lost against a saved revision

`prepare_operation` saves a worker dispatch, and `settle_operation` its proven outcome. The caller
starts the worker only if `submission_allowed` is true in the returned decision; a repeated call
finds the saved intent and permits no second start. `run_check` runs or reuses one check through the
verification helper. `list_operations` returns the latest revision of every operation.

An invalid argument raises ValueError before the journal is touched. Every other refusal raises
JournalRefused with a code of REFUSALS, and no process was started. The only exception is a refusal
after a check has ended: its attempt stays open, and the next call settles it from the saved answer.

Limits:

- A digest shows equal bytes and never who wrote them. Whoever can write the journal can forge it.
- The helper has no call that only tells whether it would reuse a receipt. The digest of the inputs
  and the state of a receipt are read with functions of the helper, the last time directly before
  its call. If a receipt or an input that the helper reads changes after that look, the helper
  starts the check although reuse was decided. That start is counted and reported. Beyond the launch
  limit the result is a blocker, and its receipt never counts as evidence.
- The helper does not read the other inputs, which are the policy, the requirements, the declared
  files, the tools and the pinned runtime. It reuses the receipt although one of them changes after
  that look. All inputs are measured again after a run and after a reuse, and a change gives stale
  evidence. A later change is found only by the next call.
- The caller supplies the reference of the review. Another reference has its own launches.
- An input that the helper cannot determine, such as a link out of the work tree, makes the evidence
  of every run stale. Each call then starts a fresh run until the launch limit stops the review.
- A check that ignores the request to stop can outlive the time limit, because only the helper knows
  its process. Its review stays stopped, but a check of another review can start beside it.
- A file that changes during a check and is restored before its end is not seen.
- The helper loads its engine from the directory of its entry file. A change of the engine is seen
  only if the pin names that file or directory as well.
- Only the direct mode of the helper is supported. `run_check` refuses while the helper would
  capture the output, because the helper then checks a receipt with a process without time limit.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
import errno
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
from typing import IO, Any

import atomic_filesystem
import delivery_locks
from recovery_decision import (IDENTITY_FIELDS, MAXIMUM_LAUNCHES, OPEN_STATES, SCHEMA_VERSION,
                               SETTLED_STATES, _choice, _evidence, _fields, _identity, _list,
                               _observation, _operation, _positive, _require, _text, _time, _unique,
                               decide, operation_key, prepare, transition, validate_record)
from recovery_runtime import (_canonical_digest, _content, _known, _line, _unknown,
                              _validate_loaded, _validate_pin, measure, probe_version)

Json = dict[str, Any]
Clock = Callable[[], str]

STORE = "orchestrail-recovery"
HELPER = Path(__file__).resolve().parent / "scoped-verification.py"
CHECKS = ("test", "lint", "typecheck")
MAXIMUM_RECORD_BYTES = 1024 * 1024
MAXIMUM_SECONDS = 24 * 60 * 60
CHECK_SECONDS = 60 * 60
LOCK_SECONDS = 1.0
STOP_SECONDS = 5
GIT_SECONDS = 30

REFUSALS = {
    "busy": "another process holds the lock of this task or review",
    "capture-mode": "the helper would capture the output, and only its direct mode is supported",
    "children-handled": "the caller handles ended children itself, so an exit code could be lost",
    "clock-behind": "the clock is not after the last saved step",
    "helper-not-pinned": "the pin does not name the helper that would be used",
    "helper-unavailable": "a needed function of the helper is missing or gives no usable answer",
    "not-a-repository": "the work directory is not in a readable Git repository",
    "not-saved": "the journal cannot save the step",
    "operation-missing": "the operation has no saved intent",
    "revision-conflict": "another revision or other bytes are already saved",
    "store-damaged": "the journal has entries that cannot be accepted",
    "store-unsafe": "a directory or lock of the journal is not private",
}

# Refusals of the helper that prove, together with `started: false`, that no check began. The helper
# gives other codes, such as `state-unreadable`, also for errors after the check, and then it denies
# the start without knowing it.
NOT_STARTED = {
    "runtime-unavailable": "the entry file gives it before it has an engine to start a check",
    "disabled": "the switch is judged before the arguments are read",
    "usage": "only the arguments give it, and they are read before the run",
    "not-a-repository": "the repository is opened before the check, and a later error of this kind "
                        "carries the recorded fact of the start",
    "path-invalid": "the task is resolved before the check, and each later error of this kind "
                    "carries the recorded fact of the start",
    "check-undefined": "the command is looked up only once, before the check",
    "store-unwritable": "it always carries the recorded fact of the start",
}

_NAME = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"[0-9]{8}\.json")
_QUARANTINED = re.compile(r"[0-9a-f]{64}\.json")
_REVIEW_LOCK = re.compile(r"review-[0-9a-f]{64}\.lock")
_STAGING = re.compile(r"\.record-[0-9a-f]{32}\.tmp")
_ATTEMPT_NUMBER = re.compile(r"(?:.*\.)?([0-9]+)")
_RECEIPT = re.compile(r"sha256:([0-9a-f]{64})")
_ANSWER = "answer.json"
_EPOCH = "1970-01-01T00:00:00Z"
# The source of the evidence tells whether the receipt may count for the saved snapshot.
_CURRENT_SOURCE = "scoped-verification"
_STALE_SOURCE = "scoped-verification without current evidence"

_COPIED_FIELDS = ("policy_generation", "artifact", "obligations", "repair_budget", "review",
                  "cost_reference", "reason", "measurements")
_COMMON_FIELDS = _COPIED_FIELDS + ("identity", "pin", "loaded", "grant", "purpose",
                                   "remaining_reservation", "new_risk")
_WORKER_FIELDS = _COMMON_FIELDS + ("operation", "expected_effect", "snapshot")
_PATH_LISTS = ("dependencies", "tools", "policy", "requirements")
_CHECK_FIELDS = _COMMON_FIELDS + ("task", "ai_dir", "check") + _PATH_LISTS
_WORKER_SNAPSHOT = ("inputs", "dependencies", "requirements", "policy", "command", "environment")
_SHARED_INPUTS = ("dependencies", "requirements", "policy", "environment", "runtime")


class JournalRefused(Exception):
    """The journal cannot be used or changed as asked, for one reason of REFUSALS.

    With damaged entries `problems` names each of them with its reason, and `operations` has the
    readable records. `quarantined` is the path of bytes that lost against a saved revision.
    """

    def __init__(self, code: str, *, problems: list[Json] | None = None,
                 operations: list[Json] | None = None, quarantined: str | None = None) -> None:
        super().__init__(f"{code}: {REFUSALS[code]}")
        self.code = code
        self.problems = problems or []
        self.operations = operations or []
        self.quarantined = quarantined


class _Damaged(Exception):
    """An entry of the journal that cannot be accepted, with the reason."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n").encode()


def _parsed(data: bytes) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> Json:
        result = dict(items)
        _require(len(result) == len(items), "repeated key")
        return result

    try:
        return json.loads(data.decode(), object_pairs_hook=pairs)
    except (ValueError, RecursionError):
        raise _Damaged("unreadable") from None


# Files

def _path_text(value: Any) -> str:
    """Return a path as text, or raise ValueError."""
    try:
        path = os.fspath(value)
    except TypeError:
        raise ValueError("expected a path") from None
    _require(isinstance(path, str) and path != "" and "\0" not in path, "expected a path as text")
    os.fsencode(path)
    return path


def _repository(work: Any) -> tuple[Path, Path]:
    """Return the work directory and the Git common directory as physical paths."""
    root = os.path.realpath(_path_text(work))
    environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    try:
        found = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=root,
            env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=GIT_SECONDS)
    except (OSError, subprocess.TimeoutExpired):
        raise JournalRefused("not-a-repository") from None
    common = os.fsdecode(found.stdout.rstrip(b"\n"))
    if found.returncode != 0 or not os.path.isabs(common):
        raise JournalRefused("not-a-repository")
    return Path(root), Path(os.path.realpath(common))


def _open_directory(path: Path) -> int:
    return os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


def _make_directory(path: Path) -> None:
    try:
        path.mkdir(mode=0o700)
        parent = _open_directory(path.parent)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
    except FileExistsError:
        pass
    except OSError:
        raise JournalRefused("not-saved") from None


def _is_private_directory(path: Path) -> bool:
    """Return whether a directory of the journal exists, and refuse one that is not private."""
    try:
        delivery_locks.check_directory(path, "journal directory")
    except FileNotFoundError:
        return False
    except (OSError, delivery_locks.Blocked):
        raise JournalRefused("store-unsafe") from None
    return True


@contextlib.contextmanager
def _opened(path: Path) -> Iterator[IO[bytes]]:
    """Open a private file of the journal that has no second name."""
    try:
        descriptor = delivery_locks.open_private(path, os.O_RDONLY, "journal file")
    except (OSError, delivery_locks.Blocked):
        raise _Damaged("not-private") from None
    with os.fdopen(descriptor, "rb") as stream:
        if os.fstat(descriptor).st_nlink != 1:
            raise _Damaged("not-private")
        yield stream


def _read(path: Path) -> bytes:
    """Read a private file of the journal within the size limit."""
    with _opened(path) as stream:
        data = stream.read(MAXIMUM_RECORD_BYTES + 1)
    if len(data) > MAXIMUM_RECORD_BYTES:
        raise _Damaged("too-large")
    return data


def _is_empty(path: Path) -> bool:
    with _opened(path) as stream:
        return os.fstat(stream.fileno()).st_size == 0


def _publish(directory: Path, name: str, data: bytes) -> bool:
    """Save a complete durable file, or return False when the name is taken."""
    parent = _open_directory(directory)
    try:
        with os.fdopen(atomic_filesystem.open_publication_file(parent, "record"), "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            try:
                atomic_filesystem.install_publication_file(stream.fileno(), parent, name)
            except OSError as error:
                if error.errno != errno.EEXIST:
                    raise
                return False
        os.fsync(parent)
        return True
    finally:
        os.close(parent)


@contextlib.contextmanager
def _locked(path: Path, seconds: float) -> Iterator[int]:
    """Hold a lock file, or refuse when it stays busy longer than the limit."""
    try:
        descriptor = delivery_locks.open_private(path, os.O_CREAT | os.O_RDWR, "journal lock")
    except (OSError, delivery_locks.Blocked):
        raise JournalRefused("store-unsafe") from None
    try:
        try:
            delivery_locks._acquire(descriptor, fcntl.LOCK_EX, seconds)
        except BlockingIOError:
            raise JournalRefused("busy") from None
        yield descriptor
    finally:
        os.close(descriptor)


# Saved records

def _is_leftover(path: Path) -> bool:
    """Tell whether an entry is the empty file that a publication creates and removes at once.

    An interruption can leave it, and a reader can still see its name when it is gone.
    """
    if not _STAGING.fullmatch(path.name):
        return False
    try:
        return _is_empty(path)
    except _Damaged:
        if os.path.lexists(path):
            raise
        return True


def _checked_record(data: bytes, directory: Path, earlier: list[Json]) -> Json:
    """Return the next revision of an operation if its bytes and its step are valid."""
    record = _parsed(data)
    try:
        validate_record(record)
        if earlier:
            last = earlier[-1]
            holds = record == transition(last, last["revision"], record["state"],
                                         record["evidence"], record["updated_at"])
        else:
            holds = (record["revision"], record["state"]) == (1, "prepared")
    except ValueError as error:
        raise _Damaged("unsupported-version" if str(error) == "unsupported-version"
                       else "invalid-record") from None
    if not holds or data != _encoded(record) or operation_key(record["identity"]) != directory.name:
        raise _Damaged("invalid-record")
    return record


def _revisions(directory: Path) -> list[Json]:
    """Return all revisions of one operation, or none if its intent was not saved when listed."""
    names, answered = [], False
    for name in sorted(os.listdir(directory)):
        if _REVISION.fullmatch(name):
            names.append(name)
        elif name == _ANSWER:
            answered = not _is_empty(directory / name)
        elif not _is_leftover(directory / name):
            raise _Damaged("foreign-entry")
    records: list[Json] = []
    for number, name in enumerate(names, 1):
        if name != f"{number:08}.json":
            raise _Damaged("invalid-record")
        records.append(_checked_record(_read(directory / name), directory, records))
    if answered and not records and not os.path.lexists(directory / "00000001.json"):
        raise _Damaged("revision-missing")
    return records


def _check_other_entry(path: Path) -> None:
    """Accept the locks and the quarantine, which the journal itself writes beside operations."""
    if path.name == "quarantine":
        _is_private_directory(path)
        for name in os.listdir(path):
            if _QUARANTINED.fullmatch(name):
                _read(path / name)
            elif not _is_leftover(path / name):
                raise _Damaged("foreign-entry")
    elif not ((path.name == "lock" or _REVIEW_LOCK.fullmatch(path.name)) and _is_empty(path)):
        raise _Damaged("foreign-entry")


def _problem(name: str, reason: str) -> Json:
    return {"entry": os.fsencode(name).decode("ascii", "backslashreplace"), "reason": reason}


def _load(store: Path) -> list[Json]:
    """Return the latest record of each operation in the order of preparation."""
    records: list[Json] = []
    problems = []
    for name in sorted(os.listdir(store)):
        try:
            if _NAME.fullmatch(name):
                _is_private_directory(store / name)
                records += _revisions(store / name)[-1:]
            else:
                _check_other_entry(store / name)
        except _Damaged as error:
            problems.append(_problem(name, str(error)))
        except (OSError, JournalRefused):
            problems.append(_problem(name, "not-private"))
    records.sort(key=lambda record: (*_time(record["prepared_at"]),
                                     operation_key(record["identity"])))
    if problems:
        raise JournalRefused("store-damaged", problems=problems, operations=records)
    return records


def _task_store(common: Path, project_id: str, task_id: str) -> Path | None:
    """Return the part of a task, or None before its first use."""
    root = common / STORE
    if not _is_private_directory(root):
        return None
    foreign = [name for name in sorted(os.listdir(root)) if not _NAME.fullmatch(name)]
    if foreign:
        raise JournalRefused("store-damaged",
                             problems=[_problem(name, "foreign-entry") for name in foreign])
    store = root / _canonical_digest({"project_id": project_id, "task_id": task_id})
    return store if _is_private_directory(store) else None


def _create_task_store(common: Path, identity: Json) -> Path:
    names = identity["project_id"], identity["task_id"]
    store = _task_store(common, *names)
    if store is None:
        root = common / STORE
        _make_directory(root)
        _is_private_directory(root)
        _make_directory(root / _canonical_digest({"project_id": names[0], "task_id": names[1]}))
        store = _task_store(common, *names)
    if store is None:
        raise JournalRefused("not-saved")
    return store


def _save(store: Path, record: Json) -> None:
    """Save the revision after the last one, or refuse and leave every saved one as it is.

    The caller holds the lock of the task.
    """
    data = _encoded(record)
    directory = store / operation_key(record["identity"])
    name = f"{record['revision']:08}.json"
    _make_directory(directory)
    _is_private_directory(directory)
    try:
        if len(_revisions(directory)) != record["revision"] - 1:
            raise JournalRefused("revision-conflict")
        if not _publish(directory, name, data) and _read(directory / name) != data:
            raise JournalRefused("revision-conflict", quarantined=_quarantine(store, data))
    except _Damaged as error:
        raise JournalRefused("store-damaged",
                             problems=[_problem(directory.name, str(error))]) from None
    except OSError:
        raise JournalRefused("not-saved") from None


def _quarantine(store: Path, data: bytes) -> str:
    directory = store / "quarantine"
    _make_directory(directory)
    _is_private_directory(directory)
    path = directory / f"{hashlib.sha256(data).hexdigest()}.json"
    _publish(directory, path.name, data)
    return str(path)


def _next_time(records: list[Json], clock: Clock) -> str:
    """Return the present time, which has to follow every saved one, because it gives the order."""
    now = clock()
    present = _time(now)
    if any(_time(record["updated_at"]) >= present for record in records):
        raise JournalRefused("clock-behind")
    return now


# Facts for the decision and the record

def _decision_request(request: Json, operation: Json, snapshot: Json, now: str,
                      **facts: Any) -> Json:
    """Return the request for the decision. A fact that is not given is absent, unknown or zero."""
    return {"schema_version": SCHEMA_VERSION, "kind": "recovery_request",
            "project_id": request["identity"]["project_id"], "operation": operation,
            "snapshot": snapshot, "policy_generation": request["policy_generation"],
            "grants": {"submit": request["grant"], "read_back": None},
            "purpose": request["purpose"], "new_risk": request["new_risk"], "now": now,
            "remaining_reservation": request["remaining_reservation"],
            "record": None, "runtime": None, "receipt": None, "used_grant_ids": [], **facts,
            "counters": {"launches": 0, "input_changes": 0, "attempts": 0,
                         **facts.get("counters", {})}}


def _prepared(request: Json, identity: Json, operation: Json, snapshot: Json, now: str, *,
              effect: Json, runtime: Json | None = None, before: Json | None = None) -> Json:
    """Return the first revision of a new attempt."""
    grant = request["grant"]
    return prepare({
        **{name: request[name] for name in _COPIED_FIELDS}, "identity": identity,
        "operation": operation, "snapshot": snapshot, "prepared_at": now, "expected_effect": effect,
        "lineage": None if before is None else operation_key(before["identity"]),
        "grant": None if grant is None else {
            name: grant[name] for name in ("grant_id", "expires_at", "authority")},
        "pin": _unknown("pin_missing") if runtime is None else _known(
            {"digest": runtime["pin_digest"], "release": runtime["release"]})})


def _validate_facts(request: Json, identity: Json, operation: Json, effect: Json,
                    snapshot: Json) -> None:
    """Let the shared validators judge every supplied fact before the journal is touched."""
    if request["pin"] is not None:
        _validate_pin(request["pin"])
    _validate_loaded(request["loaded"])
    decide(_decision_request(request, operation, snapshot, _EPOCH))
    record = _prepared(request, identity, operation, snapshot, _EPOCH, effect=effect)
    _require(2 * len(_encoded(record)) <= MAXIMUM_RECORD_BYTES, "the request is too large")


def _validate_options(probe: Any, clock: Any, *seconds: Any) -> None:
    _require(callable(probe) and callable(clock), "expected a probe and a clock function")
    for value in seconds:
        _require(type(value) in (int, float) and 0 <= value <= MAXIMUM_SECONDS,
                 f"expected a number of seconds up to {MAXIMUM_SECONDS}")


def _runtime_value(runtime: Json) -> Json:
    return (_known(runtime["pin_digest"]) if runtime["state"] == "unchanged"
            else _unknown(f"runtime_{runtime['state']}"))


def _used_grants(records: list[Json]) -> list[str]:
    return [record["grant"]["grant_id"] for record in records if record["grant"] is not None]


def _is_open(record: Json) -> bool:
    return record["state"] in OPEN_STATES


# Worker operations

def list_operations(work: Any, *, project_id: Any, task_id: Any) -> list[Json]:
    """Return the latest revision of every operation of a task, in the order of preparation.

    Nothing is written.
    """
    for name in (project_id, task_id):
        _line(name)
    store = _task_store(_repository(work)[1], project_id, task_id)
    return [] if store is None else _load(store)


def _worker_attempts(records: list[Json], identity: Json) -> list[Json]:
    """Return the attempts of one dispatch, with an open one at the end."""
    names = [name for name in IDENTITY_FIELDS if name != "attempt_id"]
    return sorted((record for record in records if record["operation"]["type"] == "worker"
                   and all(record["identity"][name] == identity[name] for name in names)),
                  key=_is_open)


def _require_next_number(identity: Json, attempts: list[Json]) -> None:
    """Refuse a new attempt whose number would leave a gap, because a gap means a lost attempt."""
    match = _ATTEMPT_NUMBER.fullmatch(identity["attempt_id"])
    if match is None or any(record["identity"] == identity for record in attempts):
        return
    _require(int(match[1]) <= len(attempts) + 1, "the number of the attempt leaves a gap")


def _validate_worker(request: Any) -> None:
    _fields(request, _WORKER_FIELDS)
    _identity(request["identity"])
    _operation(request["operation"])
    _require(request["operation"]["type"] == "worker", "only a worker is prepared here")
    _fields(request["snapshot"], _WORKER_SNAPSHOT)
    _validate_facts(request, request["identity"], request["operation"], request["expected_effect"],
                    {**request["snapshot"], "runtime": _unknown("unmeasured")})


def prepare_operation(work: Any, request: Any, *, probe: Any = probe_version, clock: Any = utc_now,
                      lock_seconds: Any = LOCK_SECONDS) -> Json:
    """Save the intent of a worker dispatch if the decision permits it, and return both."""
    _validate_options(probe, clock, lock_seconds)
    _validate_worker(request)
    identity, operation = request["identity"], request["operation"]
    common = _repository(work)[1]
    existing = _task_store(common, identity["project_id"], identity["task_id"])
    # Attempts are never removed, so a number that fits now still fits under the lock.
    _require_next_number(identity, [] if existing is None
                         else _worker_attempts(_load(existing), identity))
    store = _create_task_store(common, identity)
    with _locked(store / "lock", lock_seconds):
        records = _load(store)
        attempts = _worker_attempts(records, identity)
        latest = attempts[-1] if attempts else None
        runtime = measure(request["pin"], probe, request["loaded"])
        snapshot = {**request["snapshot"], "runtime": _runtime_value(runtime)}
        now = _next_time(records, clock)
        decision = decide(_decision_request(
            request, operation, snapshot, now, record=latest, runtime=runtime,
            used_grant_ids=_used_grants(records), counters={"attempts": len(attempts)}))
        if decision["submission_allowed"]:
            latest = _prepared(request, identity, operation, snapshot, now, runtime=runtime,
                               effect=request["expected_effect"], before=latest)
            _save(store, latest)
    return {"schema_version": SCHEMA_VERSION, "kind": "recovery_preparation", "decision": decision,
            "record": latest, "independent_review": "required"}


def _validate_settlement(state: Any, evidence: Any) -> None:
    _choice(state, ("uncertain", *SETTLED_STATES))
    _require((evidence is None) == (state == "uncertain"),
             "exactly a settled operation has evidence")
    if evidence is not None:
        _evidence(evidence)
        _encoded(evidence)


def settle_operation(work: Any, identity: Any, expected_revision: Any, state: Any, evidence: Any, *,
                     clock: Any = utc_now, lock_seconds: Any = LOCK_SECONDS) -> Json:
    """Save the next state of a worker operation, or return the saved one for an equal repeat."""
    _validate_options(probe_version, clock, lock_seconds)
    key = operation_key(identity)
    _positive(expected_revision)
    _validate_settlement(state, evidence)
    store = _task_store(_repository(work)[1], identity["project_id"], identity["task_id"])
    if store is None:
        raise JournalRefused("operation-missing")
    with _locked(store / "lock", lock_seconds):
        saved = {operation_key(record["identity"]): record for record in _load(store)}.get(key)
        if saved is None:
            raise JournalRefused("operation-missing")
        _require(saved["operation"]["type"] == "worker", "only a worker is settled here")
        is_next = expected_revision == saved["revision"]
        now = _next_time([saved], clock) if is_next else clock()
        try:
            record = transition(saved, expected_revision, state, evidence, now)
        except ValueError as error:
            if str(error) != "revision-conflict":
                raise
            raise JournalRefused("revision-conflict") from None
        if record != saved:
            _save(store, record)
        return record


# Inputs of a check

@dataclass
class _Inputs:
    """The present snapshot of a check, and what the helper needs to judge a receipt for it."""

    snapshot: Json
    engine: Any = None
    repository: Any = None
    task: Path | None = None
    is_declared: bool = False


def _load_engine(helper: Path) -> Any:
    """Load the engine of the helper through its entry file, without writing compiled files."""
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("_orchestrail_guarded_helper", helper)
        module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(module)  # type: ignore[union-attr]
        return module.load_engine()
    finally:
        sys.dont_write_bytecode = previous


@contextlib.contextmanager
def _usable_helper() -> Iterator[None]:
    """Refuse when a function of the helper is missing or behaves in another way than expected."""
    try:
        yield
    except JournalRefused:
        raise
    except Exception:
        raise JournalRefused("helper-unavailable") from None


def _file_rows(base: Path, paths: list[str]) -> Json:
    """Return the digest of declared files, or why one of them cannot be determined."""
    rows = []
    for path in sorted(paths):
        resolved, digest = _content(os.path.join(base, path))
        if digest["value"] is None:
            return _unknown(f"declared_file_{digest['reason']}")
        rows.append([path, resolved["value"], digest["value"]])
    return _known(_canonical_digest(rows))


def _tool_rows(base: Path, names: list[str]) -> Json:
    paths = [name if "/" in name else shutil.which(name) for name in names]
    if None in paths:
        return _unknown("tool_missing")
    return _file_rows(base, [path for path in paths if path is not None])


def _named_rows(base: Path, paths: list[str]) -> Json:
    """Return the digest of files of which at least one has to be named."""
    return _file_rows(base, paths) if paths else _unknown("not_declared")


def _joined(*parts: Json) -> Json:
    unknown = [part for part in parts if part["value"] is None]
    return dict(unknown[0]) if unknown else _known(
        _canonical_digest([part["value"] for part in parts]))


def _below(work: Path, path: str) -> Path:
    return Path(os.path.realpath(work / path))


def _helper_inputs(found: _Inputs, work: Path, ai_directory: Path, check: str) -> Json:
    """Return the values that the helper derives for its own run, in the way it derives them."""
    engine = found.engine
    if (engine.capture_helper() is not None
            and os.environ.get("ORCHESTRAIL_OUTPUT_CAPTURE", "") in ("", "on")):
        raise JournalRefused("capture-mode")
    found.repository = engine.Repository(work)
    data = engine.read_source(ai_directory / "context/runbook.md", optional=True)
    section = engine.Markdown(data).section(((2, "Commands"),)) if data is not None else None
    fields = {name: engine.first_field(section.body, name) if section else None
              for name in (check, "reusable")}
    value = fields[check] or "("
    found.is_declared = check in [name.strip() for name in (fields["reusable"] or "").split(",")]
    command, inputs, reasons = engine.check_inputs(
        found.repository, found.task, check, value, engine.shell_candidate(found.repository.work))
    if reasons:
        return dict.fromkeys(("inputs", "tree", "command", "environment"),
                             _unknown("inputs_unknown"))
    match = _RECEIPT.fullmatch(inputs["inputs_digest"])
    _require(match is not None and _RECEIPT.fullmatch(inputs["tree_digest"]) is not None, "digest")
    is_defined = not value.startswith(("<", "("))
    return {"tree": _known(inputs["tree_digest"]),
            "inputs": _known(match[1]) if is_defined else _unknown("check_undefined"),
            "command": _known(_canonical_digest([check, command])) if is_defined
            else _unknown("check_undefined"),
            "environment": _known(_canonical_digest(
                [inputs["environment_digest"], inputs["platform"], inputs["worktree_id"],
                 command["argv0_path"], command["argv0_sha256"]]))}


def _input_changes(records: list[Json], snapshot: Json, generation: Json) -> int:
    """Count the changes of the inputs that all checks of a review share.

    An unknown value is no change. It disables reuse, and the next known value is compared with the
    last known one.
    """
    last: Json = {}
    changes = 0
    states = [(record["snapshot"], record["policy_generation"]) for record in records]
    for values, policy in [*states, (snapshot, generation)]:
        facts = {**{name: values[name] for name in _SHARED_INPUTS}, "policy_generation": policy}
        known = {name: fact["value"] for name, fact in facts.items() if fact["value"] is not None}
        changes += any(last.get(name, value) != value for name, value in known.items())
        last.update(known)
    return changes


# Receipts and answers

def _receipt_reference(inputs: str, name: str = "") -> str:
    return f"orchestrail-verification/receipts/{inputs}{name}"


def _look_up(found: _Inputs, inputs: str) -> Json | None:
    """Return the receipt that the helper would reuse for these inputs, or why it refuses."""
    with _usable_helper():
        try:
            receipt, _, refused = found.engine.reuse_receipt(
                found.repository, found.task, {"inputs_digest": f"sha256:{inputs}"},
                found.is_declared, True)
        except FileNotFoundError:
            return None  # Without a run for these inputs the helper has no directory for them.
        if receipt is not None:
            match = _RECEIPT.fullmatch(receipt["receipt_id"])
            _require(match is not None, "digest")
            return {"reference": _receipt_reference(inputs, f"/{match[1]}.json"),
                    "digest": match[1], "state": "usable"}
        _list(refused, _text)
    if "no-receipt" in refused:
        return None
    state = ("damaged" if any(reason.startswith("receipt-damaged") for reason in refused)
             else "conflicting" if "conflicting-receipts" in refused else "refused")
    return {"reference": _receipt_reference(inputs), "digest": _canonical_digest(sorted(refused)),
            "state": state}


def _receipt(found: _Inputs, launch: Json | None) -> Json | None:
    """Return the receipt of the last launch with its state, or one that no launch explains."""
    if launch is None:
        inputs = found.snapshot["inputs"]["value"]
        return None if inputs is None else _look_up(found, inputs)
    evidence, inputs = launch["evidence"], launch["snapshot"]["inputs"]["value"]
    own = {"reference": evidence["reference"], "digest": evidence["digest"]}
    if evidence["source"] != _CURRENT_SOURCE or inputs is None or found.repository is None:
        return {**own, "state": "refused"}
    seen = _look_up(found, inputs)
    if seen is None:
        return None
    is_other = seen["state"] == "usable" and seen["digest"] != own["digest"]
    return {**own, "state": "refused" if is_other else seen["state"]}


@dataclass(frozen=True)
class _Outcome:
    """What is proven about one attempt."""

    state: str
    action: str
    blocker: str | None = None
    receipt: Json | None = None
    status: Json | None = None
    refused: list[str] = field(default_factory=list)
    is_current: bool = True


_UNREAD = _Outcome("uncertain", "unknown")
_NO_ATTEMPT = _Outcome("", "none")


def _judge_report(answer: Json, record: Json) -> _Outcome:
    """Read the answer about a receipt, which is there also after a failed start."""
    status, folder = answer["command_status"], os.path.basename(
        os.path.dirname(answer["receipt_path"]))
    match = _RECEIPT.fullmatch(answer["receipt_id"])
    _list(answer["reuse_refused"], _line)
    _require(answer["check"] == record["operation"]["target"] and match is not None
             and _NAME.fullmatch(folder) is not None and isinstance(status, dict)
             and answer["action"] in ("reused", "executed"), "answer")
    receipt = {"reference": _receipt_reference(folder, f"/{match[1]}.json"), "digest": match[1]}
    outcome = _Outcome("uncertain", "executed", None, receipt, status, answer["reuse_refused"])
    if answer["action"] == "reused":
        return replace(outcome, state="verified-unapplied", action="reused")
    if status.get("kind") == "start-error":
        return replace(outcome, state="verified-unapplied", action="not-started",
                       blocker="start-error", receipt=None)
    if answer["evidence"] == "usable" and status.get("kind") == "exit":
        return replace(outcome, state="applied",
                       is_current=folder == record["snapshot"]["inputs"]["value"])
    return outcome


def _judge_answer(data: bytes, record: Json, code: int | None) -> _Outcome:
    """Read the answer of the helper. Whatever it does not prove stays uncertain."""
    try:
        answer = _parsed(data)
        _require(isinstance(answer, dict) and answer["subcommand"] == "run"
                 and type(answer["ok"]) is bool, "answer")
        if code is not None and (code == 0) != answer["ok"]:
            return _UNREAD
        if answer["ok"]:
            return _judge_report(answer, record)
        _line(answer["error"])
        if answer["started"] is False and answer["error"] in NOT_STARTED:
            return _Outcome("verified-unapplied", "not-started", answer["error"])
        return _UNREAD
    except (_Damaged, KeyError, TypeError, ValueError):
        return _UNREAD


# Processes

def _stop(process: subprocess.Popen[bytes]) -> None:
    """Ask the helper to stop its check, then stop the group of the helper."""
    process.terminate()
    try:
        process.wait(STOP_SECONDS)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(OSError):
            os.killpg(process.pid, signal.SIGKILL)
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(STOP_SECONDS)


def _wait(process: subprocess.Popen[bytes], limit: float) -> int | None:
    """Return the exit code of the helper, or None when it had to be stopped."""
    try:
        return process.wait(limit)
    except subprocess.TimeoutExpired:
        return None
    finally:
        if process.returncode is None:
            _stop(process)


# Checks

def _validate_check(request: Any) -> None:
    _fields(request, _CHECK_FIELDS)
    _fields(request["identity"], [name for name in IDENTITY_FIELDS
                                  if name not in ("attempt_id", "operation_id")])
    _require(isinstance(request["check"], str) and request["check"] in CHECKS,
             f"expected one of {CHECKS}")
    _observation(request["review"], _line)
    _require(request["review"]["value"] is not None, "a check needs the reference of its review")
    _line(request["task"])
    if request["ai_dir"] is not None:
        _line(request["ai_dir"])
    for name in _PATH_LISTS:
        _unique(_list(request[name], _line))
    snapshot = {name: _unknown("unmeasured") for name in (*_WORKER_SNAPSHOT, "runtime")}
    _validate_facts(request, _check_identity(request, 1),
                    _check_operation(request, request["check"], snapshot),
                    _unknown("not_known_before_the_run"), snapshot)


def _check_identity(request: Json, ordinal: int) -> Json:
    operation_id = _canonical_digest({"check": request["check"],
                                      "review": request["review"]["value"]})
    return {**request["identity"], "operation_id": operation_id,
            "attempt_id": f"{operation_id}.{ordinal}"}


def _check_operation(request: Json, check: str, snapshot: Json) -> Json:
    payload = {"check": check, "review": request["review"]["value"], "snapshot": snapshot}
    return {"type": "check", "target": check, "payload_digest": _canonical_digest(payload),
            "external_reference": _unknown("not_external")}


@dataclass
class _Guard:
    """One guarded call for a check. The caller holds the lock of its review."""

    request: Json
    work: Path
    store: Path
    helper: Path
    probe: Any
    clock: Clock
    limit: float
    lock_seconds: float
    review_lock: int
    runtime: Json | None = None
    engine: Any = None

    def run(self) -> Json:
        self.settle_answered()
        records = _load(self.store)
        in_review = self.of_review(records)
        opened = [record for record in in_review if _is_open(record)]
        if opened:  # A check that may have run stops every check of its review.
            return self.result(self.decide_open(opened[-1], None, records), opened[-1],
                               _NO_ATTEMPT)
        check = self.request["check"]
        found = self.measured(check)
        own = [record for record in in_review if record["operation"]["target"] == check]
        launch = self.last_launch(records)
        receipt = _receipt(found, launch)
        before = launch or (own[-1] if own else None)
        counters = {"launches": self.launches(records, check), "attempts": len(own),
                    "input_changes": _input_changes(in_review, found.snapshot,
                                                    self.request["policy_generation"])}
        with self.task_locked():
            # Another review may have used the grant during the measurement.
            records = _load(self.store)
            now = _next_time(records, self.clock)
            decision = self.decide(check, found.snapshot, now, records, before, receipt, counters)
            if decision["decision"] == "stop":
                return self.result(decision, before, _NO_ATTEMPT)
            record = _prepared(
                self.request, _check_identity(self.request, len(own) + 1),
                _check_operation(self.request, check, found.snapshot), found.snapshot, now,
                effect=_unknown("not_known_before_the_run"), runtime=self.runtime, before=before)
            answer = self.save_intent(record)
        try:
            return self.carry_out(decision, record, answer,
                                  receipt if decision["decision"] == "reuse" else None)
        finally:
            os.close(answer)

    # Saved attempts

    def of_review(self, records: list[Json]) -> list[Json]:
        return [record for record in records if record["operation"]["type"] == "check"
                and record["review"]["value"] == self.request["review"]["value"]]

    def launches(self, records: list[Json], check: str) -> int:
        """Count what started or may have started for one check of this review."""
        return sum(record["operation"]["target"] == check
                   and record["state"] != "verified-unapplied"
                   for record in self.of_review(records))

    def last_launch(self, records: list[Json]) -> Json | None:
        """Return the last finished launch of the check, also one for another review."""
        launches = [record for record in records if record["state"] == "applied"
                    and record["operation"]["type"] == "check"
                    and record["operation"]["target"] == self.request["check"]]
        return launches[-1] if launches else None

    def settle_answered(self) -> None:
        """Settle an attempt whose helper has answered after the caller was interrupted.

        An uncertain attempt was already judged with the exit code of the helper and stays so.
        """
        for record in self.of_review(_load(self.store)):
            if record["state"] == "prepared":
                data = self.answer(record)
                if data:
                    self.settle(record, _judge_answer(data, record, None), data)

    def answer(self, record: Json) -> bytes:
        """Return what the helper printed. An answer that is too large is as good as none."""
        try:
            return _read(self.store / operation_key(record["identity"]) / _ANSWER)
        except _Damaged:
            return b""

    # Facts

    def measured(self, check: str) -> _Inputs:
        """Take the snapshot of a check. A runtime that is not the pinned one is not even loaded."""
        request, ai_directory = self.request, self.ai_directory()
        self.runtime = measure(request["pin"], self.probe, request["loaded"])
        runtime = _runtime_value(self.runtime)
        found = _Inputs({}, task=_below(self.work, request["task"]))
        helped = dict.fromkeys(("inputs", "tree", "command", "environment"), runtime)
        if runtime["value"] is not None:
            self.require_pinned_helper()
            with _usable_helper():
                self.engine = self.engine or _load_engine(self.helper)
                found.engine = self.engine
                helped = _helper_inputs(found, self.work, ai_directory, check)
        found.snapshot = {
            "inputs": helped["inputs"], "command": helped["command"],
            "environment": helped["environment"], "runtime": runtime,
            # The checks of a review share these values, so a change is seen for all of them.
            "dependencies": _joined(helped["tree"],
                                    _file_rows(ai_directory, ["context/runbook.md"]),
                                    _file_rows(self.work, request["dependencies"]),
                                    _tool_rows(self.work, request["tools"])),
            "policy": _named_rows(self.work, request["policy"]),
            "requirements": _named_rows(self.work, request["requirements"])}
        return found

    def require_pinned_helper(self) -> None:
        names = {str(self.helper), os.path.realpath(self.helper)}
        if not any(row["kind"] == "helper" and row["location"] in names
                   for row in self.request["pin"]["components"]):
            raise JournalRefused("helper-not-pinned")

    def ai_directory(self) -> Path:
        return _below(self.work, self.request["ai_dir"] or ".ai")

    # Decisions

    def decide(self, check: str, snapshot: Json, now: str, records: list[Json],
               record: Json | None, receipt: Json | None, counters: Json) -> Json:
        return decide(_decision_request(
            self.request, _check_operation(self.request, check, snapshot), snapshot, now,
            record=record, runtime=self.runtime, receipt=receipt, counters=counters,
            used_grant_ids=_used_grants(records)))

    def decide_open(self, record: Json, receipt: Json | None, records: list[Json]) -> Json:
        """Judge the attempt that may have started. Its own facts are enough for that."""
        check = record["operation"]["target"]
        return self.decide(check, record["snapshot"], record["updated_at"], records, record,
                           receipt, {"launches": self.launches(records, check), "attempts": 1})

    # Run

    def task_locked(self) -> contextlib.AbstractContextManager[int]:
        return _locked(self.store / "lock", self.lock_seconds)

    def save_intent(self, record: Json) -> int:
        """Save the intent and return the open file for the answer of the helper.

        The file comes first, so that a failure leaves no intent.
        """
        directory = self.store / operation_key(record["identity"])
        _make_directory(directory)
        _is_private_directory(directory)
        try:
            answer = delivery_locks.open_private(
                directory / _ANSWER, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, "answer")
        except (OSError, delivery_locks.Blocked):
            raise JournalRefused("not-saved") from None
        try:
            _save(self.store, record)
        except BaseException:
            os.close(answer)
            raise
        return answer

    def carry_out(self, decision: Json, record: Json, answer: int, reused: Json | None) -> Json:
        """Call the helper as decided, and save what its answer proves."""
        if reused is not None and not self.is_reusable(record, reused):
            outcome, data = _Outcome("verified-unapplied", "not-started", "receipt-exchanged"), b""
        else:
            outcome, data = self.call(record, answer, reused is not None)
        if outcome.action == "reused" and (reused is None or outcome.receipt is None
                                           or outcome.receipt["digest"] != reused["digest"]):
            outcome = replace(outcome, receipt=None, blocker="receipt-exchanged")
        record, outcome = self.settle(record, outcome, data)
        records = _load(self.store)
        receipt = None if outcome.receipt is None else {**outcome.receipt, "state": "refused"}
        if _is_open(record):
            decision = self.decide_open(record, receipt, records)
        elif self.is_excess(record, outcome):
            decision = self.decide(
                self.request["check"], record["snapshot"], record["updated_at"], records, record,
                receipt, {"launches": self.launches(records, self.request["check"])})
        return self.result(decision, record, outcome)

    def is_reusable(self, record: Json, reused: Json) -> bool:
        """Look at inputs and receipt once more, because the helper would start the check itself."""
        try:
            found = self.measured(self.request["check"])
            inputs = record["snapshot"]["inputs"]["value"]
            return found.snapshot == record["snapshot"] and _look_up(found, inputs) == reused
        except (JournalRefused, ValueError):  # Also a probe that gives no valid answer any more.
            return False

    def call(self, record: Json, answer: int, is_reuse: bool) -> tuple[_Outcome, bytes]:
        """Run the helper to its end within the limit.

        The helper keeps the review lock. While it outlives this process no other check starts.
        """
        command = [sys.executable, "-I", str(self.helper), "run", "--task",
                   str(_below(self.work, self.request["task"])), "--work", str(self.work),
                   "--check", self.request["check"]]
        if self.request["ai_dir"] is not None:
            command += ["--ai-dir", str(self.ai_directory())]
        if is_reuse:
            command.append("--reuse")
        try:
            process = subprocess.Popen(
                command, cwd=self.work, stdin=subprocess.DEVNULL, stdout=answer,
                stderr=subprocess.DEVNULL, start_new_session=True, pass_fds=(self.review_lock,))
        except OSError:
            return _Outcome("verified-unapplied", "not-started", "not-started"), b""
        code = _wait(process, self.limit)
        data = self.answer(record)
        return _judge_answer(data, record, code), data

    # Settlement

    def is_excess(self, record: Json, outcome: _Outcome) -> bool:
        """Tell whether the helper started a check although two launches were already used."""
        return outcome.state == "applied" and self.launches(
            [other for other in _load(self.store) if other["identity"] != record["identity"]],
            record["operation"]["target"]) >= MAXIMUM_LAUNCHES

    def is_current(self, record: Json) -> bool:
        try:
            return self.measured(record["operation"]["target"]).snapshot == record["snapshot"]
        except (JournalRefused, ValueError):
            return False

    def settle(self, record: Json, outcome: _Outcome, data: bytes) -> tuple[Json, _Outcome]:
        """Save what is proven, and return it with the outcome as it counts from now on."""
        has_result = outcome.state == "applied" or outcome.action == "reused"
        if has_result and (self.is_excess(record, outcome) or not self.is_current(record)):
            outcome = replace(outcome, is_current=False)
        now = _next_time([record], self.clock)
        evidence = (None if outcome.state == "uncertain"
                    else self.evidence(record, outcome, data, now))
        settled = transition(record, record["revision"], outcome.state, evidence, now)
        with self.task_locked():
            _save(self.store, settled)
        return settled, outcome

    def evidence(self, record: Json, outcome: _Outcome, data: bytes, now: str) -> Json:
        """Name the receipt of a finished check, or the answer that proves that none started."""
        operation = record["operation"]
        proof = outcome.receipt if outcome.state == "applied" else {
            "reference": "/".join((STORE, self.store.name, operation_key(record["identity"]),
                                   _ANSWER)),
            "digest": hashlib.sha256(data).hexdigest()}
        return {**(proof or {}), "authoritative": True, "observed_at": now,
                "source": _CURRENT_SOURCE if outcome.is_current else _STALE_SOURCE,
                **{name: operation[name] for name in ("target", "payload_digest",
                                                      "external_reference")}}

    def result(self, decision: Json, record: Json | None, outcome: _Outcome) -> Json:
        is_open = record is not None and _is_open(record)
        evidence = None
        if outcome.receipt is not None and not is_open:
            evidence = "current" if outcome.is_current else "stale"
        return {"schema_version": SCHEMA_VERSION, "kind": "recovery_check", "decision": decision,
                "action": outcome.action, "receipt": outcome.receipt,
                "evidence": evidence, "command_status": outcome.status,
                "reuse_refused": outcome.refused,
                "blocker": decision["reason"] if decision["decision"] == "stop"
                else outcome.blocker,
                "record": record, "independent_review": "required",
                "open_operation": decision["operation_key"] if is_open else None}


def run_check(work: Any, request: Any, *, helper: Any = HELPER, probe: Any = probe_version,
              clock: Any = utc_now, limit: Any = CHECK_SECONDS,
              lock_seconds: Any = LOCK_SECONDS) -> Json:
    """Reuse or run one check of a review as decided, and return the outcome.

    The intent is saved first. An attempt without a provable end stops all checks of its review.
    """
    _validate_options(probe, clock, limit, lock_seconds)
    helper = Path(_path_text(helper))
    _require(helper.is_absolute(), "expected an absolute path of the helper")
    _validate_check(request)
    if signal.getsignal(signal.SIGCHLD) is not signal.SIG_DFL:
        raise JournalRefused("children-handled")
    root, common = _repository(work)
    store = _create_task_store(common, request["identity"])
    name = f"review-{_canonical_digest(request['review']['value'])}.lock"
    with _locked(store / name, lock_seconds) as lock:
        return _Guard(request, root, store, helper, probe, clock, limit, lock_seconds, lock).run()
