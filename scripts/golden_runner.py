"""Plan authorized golden experiments and run each selected attempt once."""

from __future__ import annotations

import fcntl
import hashlib
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from threading import Lock
from types import FrameType
from typing import BinaryIO, Literal, cast
from uuid import uuid4

from golden_capture import (
    SourceError, WorkspaceEvaluation, capture_workspace, evaluate_workspace, evaluator_git_paths, initial_steps,
    verify_recorded_seed,
)
from golden_cases import (
    CASE_CATALOG_PATH, RETIRED_WORKFLOW_ENTRIES, _LOG_ENV_NAMES, _claim_builder_directory, _file_mode, _git_environment,
    CaseInputError, EnvironmentUnavailable, JsonValue, WorkspaceLocationError,
    canonical_json, copy_helper_home, create_seed_workspace, load_case, loads_json, seed_digest, tree_digest,
)
from golden_manifest import (
    _Nullable, _choice, _decimal, _fields, _integer, _matches, _nonempty, _open_file, _read_object,
    _resolved_instruction, _timestamp, ADAPTER_CATALOG_PATH, DECIMAL_PATTERN, DIGEST_PATTERN, EFFORT_VALUES,
    OVERLAY_PROTECTED_SOURCE, ROLE_NAMES, SOURCE, XDG_PREFIX,
    AuthorizationError, ManifestError, ManifestValidation,
    RunAuthorization, Schema, claude_declaration, configuration_hash, configured_artifact_root,
    current_case_digests, instructions_digest, source_revision, switch_overlay_files,
)
from golden_normalize import AttemptCandidate
from golden_probe import PROBE_PATH, ProbeReport, probe_isolation

LEDGER_NAME = "ledger.jsonl"
FAMILY_JOURNAL_DIRECTORY = "families"
LEDGER_EVENTS = frozenset({
    "reserved", "launched", "finished", "refused", "resumed", "evaluation-recorded",
    "dispute-opened", "dispute-resolved", "exclusion-recorded", "usage-attached",
})
LEDGER_FIELDS = {"seq", "ts", "event", "unit_id", "attempt_key", "details"}
ATTEMPT_KEY = re.compile(r"a-[0-9a-f]{16}")
CRITICAL_MISSED_DEFECT = "critical-missed-defect"
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")
_TOKEN_COUNTS = ("input", "cached_input", "cache_write", "output")
_USAGE_ATTACHMENT_FIELDS = {"category", "source", "source_sha256"}
_RECOVERABLE_LOCATIONS = {"workspace": "orchestrail-golden-", "log_root": "orchestrail-golden-log-"}
_LOCATION_FILE = "workspace-location.json"
_NANOSECONDS_PER_SECOND = 1_000_000_000
_ADAPTER_POLL_NS = 50_000_000


class PreflightError(Exception):
    """Pinned experiment input differs from the current environment."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class ExperimentBusy(Exception):
    """The experiment lock is held by another process."""


class LedgerWriteError(OSError):
    """The experiment ledger could not be durably written."""


def _experiment_destination(experiment: Path, source: Path) -> Path:
    expected = source.resolve() / "tests" / "expected"
    try:
        destination = experiment.resolve()
        protected = expected.resolve()
    except RuntimeError as error:
        raise CaseInputError("experiment-path", f"cannot resolve experiment directory {experiment}: {error}") from error
    if Path(os.path.abspath(experiment)).is_relative_to(expected) or destination.is_relative_to(protected):
        raise CaseInputError("experiment-path", "experiment artifacts cannot be written into the expected-result store")
    if experiment.is_symlink():
        raise CaseInputError("experiment-path", f"experiment directory cannot be a symbolic link: {experiment}")
    return destination


def _make_private_directories(directory: Path) -> None:
    missing = []
    while not directory.is_dir():
        missing.append(directory)
        directory = directory.parent
    for path in reversed(missing):
        try:
            path.mkdir(mode=0o700)
        except FileExistsError:
            if not path.is_dir():
                raise
        else:
            if stat.S_IMODE(path.stat(follow_symlinks=False).st_mode) != 0o700:
                path.chmod(0o700, follow_symlinks=False)
            parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)


def _regular_descriptor(path: Path | str, flags: int, *, directory: int | None = None) -> int:
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=directory)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"experiment file must be regular: {path}")
    except OSError:
        os.close(fd)
        raise
    return fd


def _publish_experiment_lock(directory: int) -> int:
    staged = f".experiment-lock.{uuid4().hex}"
    with ExitStack() as close_on_error:
        lock = _regular_descriptor(staged, os.O_RDWR | os.O_CREAT | os.O_EXCL, directory=directory)
        close_on_error.callback(os.close, lock)
        try:
            os.fchmod(lock, 0o600)
            os.fsync(lock)
            # Hold the inode lock through publication and removal of the staging link.
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.link(staged, ".lock", src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
        finally:
            os.unlink(staged, dir_fd=directory)
        close_on_error.pop_all()
        return lock


def _acquire_experiment_lock(descriptor: int, experiment: Path) -> None:
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        raise ExperimentBusy(f"experiment directory is busy: {experiment}") from error


def _experiment_lock(directory: int, experiment: Path) -> int:
    try:
        return _regular_descriptor(".lock", os.O_RDWR, directory=directory)
    except FileNotFoundError:
        # Serialize first publication before any candidate creates a staging entry.
        _acquire_experiment_lock(directory, experiment)
        try:
            try:
                return _regular_descriptor(".lock", os.O_RDWR, directory=directory)
            except FileNotFoundError:
                try:
                    return _publish_experiment_lock(directory)
                except FileExistsError:
                    return _regular_descriptor(".lock", os.O_RDWR, directory=directory)
        finally:
            fcntl.flock(directory, fcntl.LOCK_UN)


@contextmanager
def open_experiment(experiment: Path, *, create: bool = False, source: Path = SOURCE) -> Iterator[int]:
    """Hold an exclusive experiment lock and yield its open directory descriptor."""
    destination = _experiment_destination(experiment, source)
    reserved = create and destination.name == FAMILY_JOURNAL_DIRECTORY
    conflict = "new experiments cannot use the family journal directory"
    try:
        directory = os.open(destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except (FileNotFoundError, NotADirectoryError) as error:
        if reserved:
            raise CaseInputError("family-journal-conflict", conflict) from error
        if not isinstance(error, FileNotFoundError):
            raise
        if not create:
            raise CaseInputError("experiment-missing", f"experiment directory does not exist: {experiment}") from error
        _make_private_directories(destination)
        directory = os.open(destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if reserved and _family_experiment_layout(directory) != "initialized":
            raise CaseInputError("family-journal-conflict", conflict)
        lock = _experiment_lock(directory, experiment)
        try:
            _acquire_experiment_lock(lock, experiment)
            yield directory
        finally:
            os.close(lock)
    finally:
        os.close(directory)


def _utc_timestamp(value: datetime) -> str:
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _retention_date(started: date, days: int) -> str:
    # Gregorian leap years repeat every 400 years. Keep the date conversion within one cycle.
    cycles, day = divmod(started.toordinal() - 1 + days, 146097)
    within_cycle = date.fromordinal(day + 1)
    year = cycles * 400 + within_cycle.year
    year_text = f"{year:04d}" if year <= 9999 else f"+{year:06d}"
    return f"{year_text}-{within_cycle.month:02d}-{within_cycle.day:02d}"


def _ledger_descriptor(experiment: Path | int, flags: int) -> int:
    if isinstance(experiment, Path):
        return _regular_descriptor(experiment / LEDGER_NAME, flags)
    return _regular_descriptor(LEDGER_NAME, flags, directory=experiment)


def _valid_ledger_event(record: JsonValue, seq: int) -> bool:
    if not isinstance(record, dict) or record.keys() != LEDGER_FIELDS:
        return False
    timestamp, event = record["ts"], record["event"]
    return (
        type(record["seq"]) is int and record["seq"] == seq
        and isinstance(timestamp, str) and TIMESTAMP.fullmatch(timestamp) is not None
        and isinstance(event, str) and event in LEDGER_EVENTS
        and all(record[name] is None or isinstance(record[name], str) for name in ("unit_id", "attempt_key"))
        and isinstance(record["details"], dict)
    )


def _read_ledger(stream: BinaryIO) -> tuple[list[dict[str, JsonValue]], int, bool]:
    events = []
    valid_bytes = 0
    terminated = True
    for seq, line in enumerate(stream, 1):
        try:
            event = loads_json(line.decode("utf-8"))
        except (ValueError, RecursionError) as error:
            if not line.endswith(b"\n"):
                break
            raise CaseInputError("invalid-ledger", f"invalid ledger JSON at line {seq}: {error}") from error
        if not _valid_ledger_event(event, seq):
            raise CaseInputError("invalid-ledger", f"invalid ledger event at line {seq}")
        events.append(cast(dict[str, JsonValue], event))
        valid_bytes += len(line)
        terminated = line.endswith(b"\n")
    return events, valid_bytes, terminated


def read_ledger(experiment: Path | int) -> list[dict[str, JsonValue]]:
    """Read complete ledger events, ignoring an interrupted final JSON line."""
    with os.fdopen(_ledger_descriptor(experiment, os.O_RDONLY), "rb") as stream:
        return _read_ledger(stream)[0]


def append_ledger(
    experiment: Path | int, *, event: str, unit_id: str | None = None, attempt_key: str | None = None,
    details: dict[str, JsonValue],
) -> None:
    """Append and sync one event while the caller holds the experiment lock."""
    try:
        with os.fdopen(_ledger_descriptor(experiment, os.O_RDWR | os.O_APPEND), "r+b") as stream:
            if os.fstat(stream.fileno()).st_nlink != 1:
                raise OSError("experiment ledger must have a single hard link")
            events, valid_bytes, terminated = _read_ledger(stream)
            seq = len(events) + 1
            record: dict[str, JsonValue] = {
                "seq": seq, "ts": _utc_timestamp(datetime.now(timezone.utc)), "event": event,
                "unit_id": unit_id, "attempt_key": attempt_key, "details": details,
            }
            if not _valid_ledger_event(record, seq):
                raise CaseInputError("invalid-ledger", f"invalid ledger event at sequence {seq}")
            line = canonical_json(record) + b"\n"
            if stream.seek(0, os.SEEK_END) != valid_bytes:
                stream.truncate(valid_bytes)
            if not terminated:
                line = b"\n" + line
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as error:
        raise LedgerWriteError(str(error)) from error


def _experiment_file(directory: int, name: str) -> bytes | None:
    try:
        fd = _regular_descriptor(name, os.O_RDONLY, directory=directory)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        return stream.read()


def _publish_experiment_file(directory: int, name: str, contents: bytes, *, replace: bool = False) -> None:
    # An empty ledger needs no staging. A crash can safely leave the empty file.
    staged = f".{name}.{uuid4().hex}" if contents else name
    fd = _regular_descriptor(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, directory=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(staged, name, src_dir_fd=directory, dst_dir_fd=directory)
            staged = name
        elif staged != name:
            os.link(staged, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
    finally:
        if staged != name:
            os.unlink(staged, dir_fd=directory)


def _experiment_inputs(authorization: RunAuthorization) -> dict[str, bytes]:
    return {"manifest.json": authorization.manifest.original_bytes, "approval.json": authorization.approval_bytes}


def _verify_experiment_digests(
    record: dict[str, JsonValue], copies: dict[str, bytes], config: str,
) -> None:
    if (record.get("manifest_sha256") != hashlib.sha256(copies["manifest.json"]).hexdigest()
            or record.get("approval_sha256") != hashlib.sha256(copies["approval.json"]).hexdigest()
            or record.get("config_sha256") != config):
        raise CaseInputError("invalid-experiment", "stored experiment input digests do not match its input copies")


def _read_experiment_object(contents: bytes, name: str) -> dict[str, JsonValue]:
    try:
        record = loads_json(contents.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise CaseInputError("invalid-experiment", f"invalid experiment file {name}: {error}") from error
    if not isinstance(record, dict):
        raise CaseInputError("invalid-experiment", f"expected a JSON object in experiment file {name}")
    return record


def _check_retired_plan(plan: dict[str, JsonValue], retired_tasks: set[str]) -> None:
    units = plan.get("units")
    if not isinstance(units, list):
        return
    for unit in units:
        if not isinstance(unit, dict) or unit.get("argv") is None:
            continue
        task_id = unit.get("task_id")
        if isinstance(task_id, str) and task_id in retired_tasks:
            raise CaseInputError("retired-plan", f"stored plan has adapter arguments for retired task {task_id!r}")


def _experiment_is_initialized(directory: int, authorization: RunAuthorization, retired_tasks: set[str]) -> bool:
    inputs = _experiment_inputs(authorization)
    stored = {name: _experiment_file(directory, name) for name in inputs}
    for name, contents in stored.items():
        if contents is not None and contents != inputs[name]:
            raise AuthorizationError("experiment-input-mismatch", f"supplied {name} differs from the stored copy")
    metadata = _experiment_file(directory, "experiment.json")
    if metadata is None:
        if _experiment_file(directory, LEDGER_NAME):
            raise OSError("an uninitialized experiment directory contains ledger data")
        return False
    if any(contents is None for contents in stored.values()):
        raise OSError("an initialized experiment directory is missing a stored input")
    record = _read_experiment_object(metadata, "experiment.json")
    _verify_experiment_digests(record, inputs, configuration_hash(authorization.manifest.document))
    for name in ("plan.json", "blinding.json"):
        contents = _experiment_file(directory, name)
        if contents is None:
            raise OSError(f"an initialized experiment directory is missing {name}")
        value = _read_experiment_object(contents, name)
        if name == "plan.json" and retired_tasks:
            _check_retired_plan(value, retired_tasks)
    return True


def case_acceptance_contract(case: Path, approved_digest: JsonValue) -> str:
    """Read the hidden tree identity while bracketing it with approved case checks."""
    if tree_digest(case) != approved_digest:
        raise ValueError("case_digest differs from the approved case")
    contract = tree_digest(case / "hidden")
    if tree_digest(case) != approved_digest:
        raise ValueError("case_digest changed while reading the acceptance contract")
    return contract


def _approved_case_contract(case: Path, approved_digest: JsonValue, task_id: str) -> str:
    try:
        return case_acceptance_contract(case, approved_digest)
    except (OSError, ValueError, RuntimeError) as error:
        raise PreflightError("case-digest", f"cannot bind the acceptance contract for task {task_id!r}: {error}") from error


def _acceptance_contracts(validation: ManifestValidation) -> dict[str, JsonValue]:
    contracts: dict[str, JsonValue] = {}
    for task in cast(list[dict[str, JsonValue]], validation.document["tasks"]):
        task_id = cast(str, task["task_id"])
        contracts[task_id] = _approved_case_contract(validation.case_roots[task_id], task["case_digest"], task_id)
    return contracts


def _initialize_experiment(
    directory: int, authorization: RunAuthorization, plan: dict[str, JsonValue],
) -> None:
    inputs = _experiment_inputs(authorization)
    document = authorization.manifest.document
    config = cast(str, plan["config_sha256"])
    data = cast(dict[str, JsonValue], document["data"])
    retention_days = cast(int, data["retention_days"])
    started = datetime.now(timezone.utc)
    record: dict[str, JsonValue] = {
        "manifest_sha256": hashlib.sha256(inputs["manifest.json"]).hexdigest(),
        "approval_sha256": hashlib.sha256(inputs["approval.json"]).hexdigest(),
        "config_sha256": config, "started_at": _utc_timestamp(started),
        "retain_until": _retention_date(started.date(), retention_days),
        "acceptance_contracts": _acceptance_contracts(authorization.manifest),
    }
    labels = {
        cast(str, variant["variant_id"]): "V-" + _sha256(f"{config}:{variant['variant_id']}")[:8]
        for variant in cast(list[dict[str, JsonValue]], document["variants"])
    }
    files = {**inputs, "plan.json": canonical_json(plan), "blinding.json": canonical_json(labels), LEDGER_NAME: b""}
    for name, contents in files.items():
        stored = _experiment_file(directory, name)
        if stored is None:
            try:
                _publish_experiment_file(directory, name, contents)
            except OSError as error:
                if name == LEDGER_NAME:
                    raise LedgerWriteError(str(error)) from error
                raise
        elif stored != contents:
            raise OSError(f"cannot initialize experiment with conflicting data in {name}")
    os.fsync(directory)
    # Publish the metadata only after the other artifacts are durable.
    _publish_experiment_file(directory, "experiment.json", canonical_json(record))
    os.fsync(directory)


def _read_source_git(source: Path, *arguments: str) -> bytes:
    environment = _git_environment()
    environment.update(GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1")
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
             "-c", "protocol.allow=never", *arguments],
            cwd=source, env=environment, capture_output=True, check=False,
        )
    except FileNotFoundError as error:
        raise EnvironmentUnavailable("Git is required to check the tracked source tree") from error
    except OSError as error:
        raise PreflightError("source-tree", f"cannot check the tracked source tree: {error}") from error
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise PreflightError("source-tree", f"cannot check the tracked source tree: {detail}")
    return result.stdout


def _source_entries(data: bytes, *, index: bool = False) -> dict[bytes, tuple[bytes, bytes]]:
    entries = {}
    for record in data.split(b"\0"):
        if not record:
            continue
        metadata, field_separator, name = record.partition(b"\t")
        fields = metadata.split()
        if not field_separator or len(fields) != 3 or name in entries:
            raise PreflightError("source-tree", "Git did not return valid tracked source entries")
        mode, second, third = fields
        if index and third != b"0":
            raise PreflightError("source-dirty", "the tracked source tree is dirty: the index has unmerged entries")
        entries[name] = mode, second if index else third
    return entries


def _blob_header(size: int) -> bytes:
    return f"blob {size}\0".encode("ascii")


def _tracked_blob(source_fd: int, name: bytes, mode: bytes) -> bytes:
    parts = name.split(b"/")
    if any(part in {b"", b".", b"..", b".git"} for part in parts):
        raise ValueError("invalid tracked path")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        directory = source_fd
        for part in parts[:-1]:
            directory = os.open(part, directory_flags, dir_fd=directory)
            stack.callback(os.close, directory)
        leaf = parts[-1]
        if mode == b"120000":
            target = os.readlink(leaf, dir_fd=directory)
            return hashlib.sha1(_blob_header(len(target)) + target).hexdigest().encode("ascii")
        if mode not in (b"100644", b"100755"):
            raise ValueError(f"cannot verify tracked mode {mode.decode('ascii', errors='replace')}")

        metadata = os.stat(leaf, dir_fd=directory, follow_symlinks=False)
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("expected a regular file")
        descriptor = os.open(leaf, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or bool(before.st_mode & stat.S_IXUSR) != (mode == b"100755"):
                raise ValueError("tracked file mode changed")
            digest = hashlib.sha1(_blob_header(before.st_size))
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
            after = os.fstat(stream.fileno())
            if before.st_ctime_ns != after.st_ctime_ns:
                raise ValueError("tracked file changed during verification")
    return digest.hexdigest().encode("ascii")


def _check_source_tree(source: Path, revision: str) -> None:
    if _read_source_git(source, "rev-parse", "--show-prefix") != b"\n":
        raise PreflightError("source-revision", "source_revision requires the root of a Git checkout")
    tree = _source_entries(_read_source_git(source, "ls-tree", "-r", "-z", "--full-tree", revision))
    index = _source_entries(_read_source_git(source, "ls-files", "--stage", "-z"), index=True)
    if index != tree:
        raise PreflightError("source-dirty", "the tracked source tree is dirty: the index differs from the checkout HEAD")

    # Compare the physical bytes directly so local filters and index stat flags have no effect.
    try:
        root = os.open(source, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as error:
        raise PreflightError("source-tree", f"cannot read the tracked source tree: {error}") from error
    try:
        for name, (mode, object_id) in tree.items():
            try:
                actual = _tracked_blob(root, name, mode)
            except (OSError, ValueError) as error:
                raise PreflightError(
                    "source-dirty", f"the tracked source tree is dirty or unreadable at {os.fsdecode(name)!r}: {error}",
                ) from error
            if actual != object_id:
                raise PreflightError("source-dirty", f"the tracked source tree is dirty at {os.fsdecode(name)!r}")
    finally:
        os.close(root)


def _check_pins(
    validation: ManifestValidation, source: Path, declaration: dict[str, JsonValue],
) -> dict[str, JsonValue]:
    document = validation.document
    pins = cast(dict[str, JsonValue], document["sources"])
    revision = source_revision(source)
    if revision != pins["source_revision"]:
        raise PreflightError("source-revision", "sources.source_revision differs from the checkout HEAD")
    _check_source_tree(source, revision)

    digests = current_case_digests(validation)
    for task in cast(list[dict[str, JsonValue]], document["tasks"]):
        task_id = cast(str, task["task_id"])
        if task["case_digest"] != digests.get(task_id):
            raise PreflightError("case-digest", f"case_digest differs for task {task_id!r}")
    instruction_hash = instructions_digest(declaration)
    if instruction_hash != pins["instructions_digest"]:
        raise PreflightError("instructions-digest", "sources.instructions_digest differs from the current instructions")
    return {"source_revision": revision, "case_digests": digests, "instructions_digest": instruction_hash}


def _check_models(variants: list[dict[str, JsonValue]], declaration: dict[str, JsonValue]) -> None:
    aliases = cast(list[str], declaration["alias_names"])
    for variant in variants:
        roles = cast(dict[str, dict[str, JsonValue]], variant["roles"])
        for role, settings in roles.items():
            model = cast(str, settings["model"]).strip()
            if not model or model in aliases:
                raise PreflightError(
                    "model-alias", f"variant {variant['variant_id']!r} requires an exact model ID for {role}",
                )


def _temporary_parent(environment: Mapping[str, str]) -> Path:
    # Match the workspace allocator's Unix search order without creating a test file.
    configured = [environment[name] for name in ("TMPDIR", "TEMP", "TMP") if environment.get(name)]
    for candidate in (*configured, "/tmp", "/var/tmp", "/usr/tmp", "."):
        path = Path(os.path.abspath(candidate))
        if path.is_dir() and os.access(path, os.W_OK | os.X_OK):
            return path.resolve()
    raise WorkspaceLocationError("no usable system temporary directory for the workspace")


def _registered_roots(environment: Mapping[str, str]) -> list[Path]:
    registry = _resolved_instruction(f"{XDG_PREFIX}orchestrail/projects", environment)
    try:
        registry.lstat()
    except FileNotFoundError:
        return []
    with _open_file(registry) as stream:
        lines = stream.read().decode("utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    roots = []
    for line in lines:
        if not Path(line).is_absolute() or "\r" in line or "\0" in line:
            raise WorkspaceLocationError(f"{registry} must list one absolute project root per line")
        roots.append(Path(line).resolve())
    return roots


def _check_locations(
    source: Path, artifact_root: Path, case_paths: list[Path], environment: Mapping[str, str], *,
    additional_artifact_roots: tuple[Path, ...] = (), workspace_path: Path | None = None,
) -> dict[str, JsonValue]:
    try:
        temporary = _temporary_parent(environment) if workspace_path is None else workspace_path
        artifacts = artifact_root.resolve()
        reserved = [source.resolve(), artifacts, *(root.resolve() for root in additional_artifact_roots),
                    *_registered_roots(environment)]
        for case in case_paths:
            reserved.extend((case.parent.resolve(), case.resolve()))
    except WorkspaceLocationError:
        raise
    except (OSError, RuntimeError, ValueError) as error:
        raise WorkspaceLocationError(f"cannot verify workspace locations or read the project registry: {error}") from error
    for root in reserved:
        if temporary.is_relative_to(root) or (workspace_path is not None and root.is_relative_to(temporary)):
            raise WorkspaceLocationError(f"workspace temporary parent {temporary} lies inside {root}")
    return {"workspace_parent": str(temporary), "artifact_root": str(artifacts)}


def _find_executable(name: str, environment: Mapping[str, str]) -> str:
    executable = shutil.which(name, path=environment["PATH"])
    if executable is None:
        raise EnvironmentUnavailable(f"required executable {name!r} is unavailable on the child PATH")
    return os.path.abspath(executable)


def _probe(executable: str, arguments: list[str], environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [executable, *arguments], env=environment, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=15, check=False,
    )


def _check_dependencies(
    declaration: dict[str, JsonValue], environment: Mapping[str, str],
) -> tuple[dict[str, JsonValue], str, str]:
    child = {name: value for name, value in environment.items() if name in _LOG_ENV_NAMES or name.startswith("LC_")}
    child.setdefault("PATH", os.defpath)
    child.update(PYTHONDONTWRITEBYTECODE="1", PYTHONSAFEPATH="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")

    version_argv = cast(list[str], declaration["version_argv"])
    if version_argv != ["--version"]:
        raise PreflightError("adapter-version", "the Claude metadata probe requires version_argv to be ['--version']")
    adapter = _find_executable(cast(str, declaration["executable"]), child)
    expected = cast(str, declaration["verified_cli_version"])
    try:
        result = _probe(adapter, version_argv, child)
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        raise PreflightError("adapter-version", f"cannot read adapter CLI version: {error}") from error
    tokens = result.stdout.split(maxsplit=1)
    actual = tokens[0] if tokens else None
    if result.returncode or actual != expected:
        raise PreflightError("adapter-version", f"expected adapter CLI version {expected!r}, got {actual!r}")

    try:
        python = _find_executable("python3", child)
        result = _probe(python, ["-m", "pytest", "--version"], child)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise EnvironmentUnavailable(f"pytest is unavailable on the child PATH: {error}") from error
    if result.returncode:
        raise EnvironmentUnavailable("python3 -m pytest --version failed on the child PATH")
    return {"adapter_version": actual, "pytest": "available"}, adapter, python


def _adapter_arguments(
    declaration: dict[str, JsonValue], variant: dict[str, JsonValue], prompt: str, cap: str,
) -> list[str]:
    roles = cast(dict[str, dict[str, JsonValue]], variant["roles"])
    executor = cast(dict[str, str], roles["orchestrator"])
    switches = cast(dict[str, JsonValue], variant["switches"])
    arguments = cast(list[str], switches["prompt_args"])
    values = {
        "{prompt}": " ".join((prompt, *arguments)),
        "{model}": executor["model"], "{permission_mode}": cast(str, variant["permission_mode"]),
        "{effort}": None if executor["effort"] == "session-default" else executor["effort"],
        "{allowed_tools}": ",".join(cast(list[str], variant["allowed_tools"])) or None,
        "{disallowed_tools}": ",".join(cast(list[str], variant["disallowed_tools"])) or None,
        "{max_cost_usd_per_attempt}": cap,
    }
    template = cast(list[str], declaration["argv"])
    arguments: list[str] = []
    for index, token in enumerate(template):
        value = values.get(token, token)
        if value is None:
            if index == 0 or not template[index - 1].startswith("-"):
                raise PreflightError("adapter-argv", f"adapter placeholder {token} requires a preceding flag")
            arguments.pop()
        else:
            arguments.append(value)
    return arguments


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _attempt_key(config: str, unit_id: str, attempt_no: int) -> str:
    return "a-" + _sha256(f"{config}:{unit_id}:{attempt_no}")[:16]


def _task_workflows(
    validation: ManifestValidation, tasks: list[dict[str, JsonValue]],
) -> dict[str, dict[str, JsonValue]]:
    resolved = {}
    for task in tasks:
        task_id = cast(str, task["task_id"])
        case = load_case(validation.case_roots[task_id])
        workflows = cast(dict[str, dict[str, JsonValue]], case["workflows"])
        resolved[task_id] = workflows[cast(str, task["workflow"])]
    return resolved


def _retired_tasks(workflows: dict[str, dict[str, JsonValue]]) -> set[str]:
    return {task_id for task_id, workflow in workflows.items() if workflow["entry"] in RETIRED_WORKFLOW_ENTRIES}


def _plan(
    validation: ManifestValidation, tasks: list[dict[str, JsonValue]], variants: list[dict[str, JsonValue]],
    workflows: dict[str, dict[str, JsonValue]], retired_tasks: set[str],
) -> dict[str, JsonValue]:
    document = validation.document
    digest = configuration_hash(document)
    sources = cast(dict[str, JsonValue], document["sources"])
    order = cast(dict[str, JsonValue], document["order"])
    limits = cast(dict[str, JsonValue], document["limits"])
    cap = cast(str, limits["max_cost_usd_per_attempt"])
    repetitions = cast(int, order["repetitions"])
    units: list[dict[str, JsonValue]] = []
    for task in tasks:
        task_id = cast(str, task["task_id"])
        workflow = cast(str, task["workflow"])
        prompt = cast(str, workflows[task_id]["prompt"])
        for variant in variants:
            variant_id = variant["variant_id"]
            executable = variant["availability"] == "executable"
            argv = None
            if executable and task_id not in retired_tasks:
                adapter = cast(str, variant["adapter"])
                argv = _adapter_arguments(validation.adapters[adapter], variant, prompt, cap)
            for repetition in range(1, repetitions + 1):
                unit_id = f"{task_id}.{variant_id}.r{repetition}"
                units.append({
                    "unit_id": unit_id, "task_id": task_id, "variant_id": variant_id, "repetition": repetition,
                    "case": task["case"], "workflow": workflow, "split": task["split"],
                    "case_digest": task["case_digest"], "source_revision": sources["source_revision"],
                    "source": "live" if executable else "recorded", "argv": argv,
                    "attempt_no": 1, "attempt_key": _attempt_key(digest, unit_id, 1),
                })
    if order["method"] == "seeded-hash":
        seed = order["seed"]
        units.sort(key=lambda unit: _sha256(f"{seed}:{unit['task_id']}:{unit['variant_id']}:{unit['repetition']}"))
    return {"config_sha256": digest, "units": cast(list[JsonValue], units)}


def _check_run_inputs(
    validation: ManifestValidation, declaration: dict[str, JsonValue], variants: list[dict[str, JsonValue]],
    *, source: Path, artifact_root: Path, additional_artifact_roots: tuple[Path, ...] = (),
) -> dict[str, JsonValue]:
    try:
        pins = _check_pins(validation, source, declaration)
    except ManifestError as error:
        raise PreflightError(error.reason, str(error)) from error
    _check_models(variants, declaration)
    locations = _check_locations(source, artifact_root, list(validation.case_roots.values()), os.environ,
                                 additional_artifact_roots=additional_artifact_roots)
    return {**pins, **locations, "tracked_tree": "clean"}


@dataclass(frozen=True)
class OverlayFile:
    relative: bytes
    contents: bytes
    mode: int
    content_hash: bytes


@dataclass(frozen=True)
class ApprovedSwitches:
    environment: Mapping[str, str]
    overlay: tuple[OverlayFile, ...]


def _open_overlay_file(path: Path) -> BinaryIO:
    # Walk the already checked absolute path without following replacement symlinks.
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        directory = os.open(path.anchor, flags)
        stack.callback(os.close, directory)
        for part in path.parts[1:-1]:
            directory = os.open(part, flags, dir_fd=directory)
            stack.callback(os.close, directory)
        descriptor = _regular_descriptor(path.name, os.O_RDONLY, directory=directory)
    return os.fdopen(descriptor, "rb")


def _snapshot_overlay(
    path: Path, variant_id: str, expected_digest: str, cases: Iterable[Path], protected_roots: tuple[Path, ...],
) -> tuple[OverlayFile, ...]:
    tree = hashlib.sha256()
    overlay: list[OverlayFile] = []
    try:
        sources = switch_overlay_files(path, cases, f"variant {variant_id} overlay", protected_roots)
        for name in sorted(sources, key=os.fsencode):
            relative = os.fsencode(name)
            source = sources[name]
            with _open_overlay_file(source.path) as stream:
                opened = os.fstat(stream.fileno())
                if not source.matches(opened):
                    raise PreflightError(OVERLAY_PROTECTED_SOURCE,
                                         f"overlay source changed during verification: {source.path}")
                contents = stream.read()
                mode = _file_mode(bool(opened.st_mode & 0o111))
            content_hash = hashlib.sha256(contents).digest()
            tree.update(content_hash.hex().encode("ascii") + b"  " + relative + b"\n")
            overlay.append(OverlayFile(relative, contents, mode, content_hash))
    except ManifestError as error:
        if error.reason == OVERLAY_PROTECTED_SOURCE:
            raise PreflightError(error.reason, str(error)) from error
        raise
    except (OSError, ValueError, RuntimeError) as error:
        raise PreflightError("overlay-digest",
                             f"cannot verify the overlay_digest for variant {variant_id}: {error}") from error
    if tree.hexdigest() != expected_digest:
        raise PreflightError("overlay-digest", f"overlay_digest mismatch for variant {variant_id}")
    return tuple(overlay)


def _prepare_switches(
    manifest: Path, validation: ManifestValidation, variants: list[dict[str, JsonValue]], artifact_root: Path,
    *, additional_artifact_roots: tuple[Path, ...] = (),
) -> dict[str, ApprovedSwitches]:
    prepared: dict[str, ApprovedSwitches] = {}
    parent = manifest.absolute().parent
    protected_roots = (*validation.overlay_protected_roots, artifact_root, *additional_artifact_roots)
    for variant in variants:
        variant_id = cast(str, variant["variant_id"])
        switches = cast(dict[str, JsonValue], variant["switches"])
        path = cast(str | None, switches["overlay"])
        overlay = () if path is None else _snapshot_overlay(
            parent / path, variant_id, cast(str, switches["overlay_digest"]), validation.case_roots.values(),
            protected_roots,
        )
        prepared[variant_id] = ApprovedSwitches(cast(dict[str, str], switches["env"]), overlay)
    return prepared


@dataclass
class RunCancellation:
    is_requested: bool = False
    _capture_group: AdapterGroup | None = None

    def request(self, _signum: int, _frame: FrameType | None) -> None:
        self.is_requested = True
        if (group := self._capture_group) is not None:
            group.terminate()

    @contextmanager
    def track_capture_group(self, group: AdapterGroup) -> Iterator[None]:
        self._capture_group = group
        try:
            if self.is_requested:
                group.terminate()
            yield
        finally:
            self._capture_group = None


@contextmanager
def _handle_run_signals(cancellation: RunCancellation) -> Iterator[None]:
    with ExitStack() as restore:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous = signal.signal(signum, cancellation.request)
            restore.callback(signal.signal, signum, previous)
        yield


@dataclass(frozen=True)
class ReservedAttempt:
    unit: dict[str, JsonValue]
    timestamp: str
    launched_at: str | None = None


@dataclass(frozen=True)
class PreparedRun:
    validation: ManifestValidation
    source: Path
    experiment: Path
    directory: int | None
    plan: dict[str, JsonValue]
    preflight: dict[str, JsonValue]
    declaration: dict[str, JsonValue]
    declaration_digest: str
    executable: str
    test_python: str
    command_prefix: tuple[str, ...]
    isolation: dict[str, AttemptIsolation]
    switches: dict[str, ApprovedSwitches]
    approved_plan: dict[str, JsonValue] | None = None
    cancellation: RunCancellation = field(default_factory=RunCancellation)
    orphans: tuple[ReservedAttempt, ...] | None = None
    additional_artifact_roots: tuple[Path, ...] = ()


def _select_units(plan: dict[str, JsonValue], selected_tasks: set[str]) -> dict[str, JsonValue]:
    units = cast(list[dict[str, JsonValue]], plan["units"])
    return {**plan, "units": [unit for unit in units if unit["task_id"] in selected_tasks]}


def _verify_stored_plan(directory: int, plan: dict[str, JsonValue]) -> None:
    stored = _read_experiment_object(_required_experiment_file(directory, "plan.json"), "plan.json")
    try:
        stored_bytes = canonical_json(stored)
    except (UnicodeError, RecursionError) as error:
        raise CaseInputError("invalid-experiment", f"the stored plan cannot be canonicalized: {error}") from error
    if stored_bytes != canonical_json(plan):
        raise CaseInputError("invalid-experiment", "the stored plan does not match the approved configuration")


def _numbered_attempt(unit: dict[str, JsonValue], config: str, number: int) -> dict[str, JsonValue]:
    return {**unit, "attempt_no": number, "attempt_key": _attempt_key(config, cast(str, unit["unit_id"]), number)}


def _resume_selection(
    directory: int, document: dict[str, JsonValue], approved: dict[str, JsonValue],
    selected: dict[str, JsonValue], events: list[dict[str, JsonValue]], retry_incomplete: bool,
) -> tuple[dict[str, JsonValue], tuple[ReservedAttempt, ...]]:
    from golden_evaluation import read_reviewed_attempt

    config = cast(str, approved["config_sha256"])
    units = {cast(str, unit["unit_id"]): unit for unit in cast(list[dict[str, JsonValue]], approved["units"])}
    reservations: dict[str, ReservedAttempt] = {}
    latest: dict[str, str] = {}
    counts: Counter[str] = Counter()
    finished: dict[str, dict[str, JsonValue]] = {}
    refused: set[str] = set()
    for event in events:
        name = event["event"]
        if name not in ("reserved", "launched", "finished", "refused"):
            continue
        unit_id = event["unit_id"]
        if not isinstance(unit_id, str) or unit_id not in units:
            raise CaseInputError("invalid-ledger", f"{name} event does not identify an approved unit: {unit_id}")
        if name == "refused":
            refused.add(unit_id)
            continue
        key = event["attempt_key"]
        if not isinstance(key, str):
            raise CaseInputError("invalid-ledger", f"{name} event does not identify an attempt key")
        details = cast(dict[str, JsonValue], event["details"])
        if name == "reserved":
            unit = units[unit_id]
            if details.get("source") != unit["source"]:
                raise CaseInputError("invalid-ledger", f"reservation does not match an approved unit: {unit_id}")
            counts[unit_id] += 1
            attempt = _numbered_attempt(unit, config, counts[unit_id])
            if attempt["attempt_key"] != key:
                raise CaseInputError("invalid-ledger", f"invalid attempt key in reservation: {key}")
            reservations[key] = ReservedAttempt(attempt, cast(str, event["ts"]))
            latest[unit_id] = key
            refused.discard(unit_id)
        else:
            reservation = reservations.get(key)
            if reservation is None or reservation.unit["unit_id"] != unit_id or key in finished:
                raise CaseInputError("invalid-ledger", f"{name} event does not match an open reservation: {key}")
            if name == "launched":
                if reservation.launched_at is not None or reservation.unit["source"] != "live":
                    raise CaseInputError("invalid-ledger", f"invalid launched event for reservation: {key}")
                reservations[key] = replace(reservation, launched_at=cast(str, event["ts"]))
            else:
                finished[key] = event

    pending: list[JsonValue] = []
    for unit in cast(list[dict[str, JsonValue]], selected["units"]):
        unit_id = cast(str, unit["unit_id"])
        if unit_id in refused or unit["source"] != "live":
            continue
        key = latest.get(unit_id)
        if key is None:
            pending.append(unit)
        elif retry_incomplete:
            finish = finished.get(key)
            if finish is not None:
                details = cast(dict[str, JsonValue], finish["details"])
                if details.get("outcome") != "technically-incomplete":
                    continue
                record = _stored_attempt(directory, key, unit_id)
                if record is not None:
                    current = read_reviewed_attempt(directory, record, finish, document)
                    if current["outcome"] != "technically-incomplete":
                        continue
            pending.append(_numbered_attempt(unit, config, counts[unit_id] + 1))
    return {**selected, "units": pending}, tuple(attempt for key, attempt in reservations.items() if key not in finished)


def _pinned_declaration_digest(declaration: dict[str, JsonValue], source: Path, revision: str) -> str:
    path = ADAPTER_CATALOG_PATH / "claude.json"
    raw = _read_source_git(source, "show", f"{revision}:{path.as_posix()}")
    try:
        pinned = loads_json(raw.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise PreflightError("adapter-declaration", f"cannot read the pinned adapter declaration: {error}") from error
    if pinned != declaration:
        raise PreflightError("adapter-declaration", "the adapter declaration differs from the pinned source bytes")
    return hashlib.sha256(raw).hexdigest()


@contextmanager
def prepare_run(
    authorization: RunAuthorization, *, source: Path, manifest: Path, artifact_root: Path | None,
    case: str | None, workflow: str | None, write_experiment: bool, resume: Path | None = None,
    retry_incomplete: bool = False,
) -> Iterator[PreparedRun]:
    """Keep the authorized experiment locked while its selected plan is used."""
    validation = authorization.manifest
    document = validation.document
    tasks = cast(list[dict[str, JsonValue]], document["tasks"])
    matching = [task for task in tasks
                if (case is None or case == task["case"]) and (workflow is None or workflow == task["workflow"])]
    if not matching:
        raise ValueError("no manifest task matches the requested case and workflow")
    variants = [variant for variant in cast(list[dict[str, JsonValue]], document["variants"])
                if variant["availability"] in ("executable", "recorded")]
    workflows = _task_workflows(validation, tasks)
    retired = _retired_tasks(workflows)
    if any(variant["availability"] == "executable" for variant in variants):
        for task in matching:
            if task["task_id"] in retired:
                raise PreflightError("retired-workflow", f"case {task['case']}, workflow {task['workflow']} is retired for live runs")
    experiment_id = cast(str, document["experiment_id"])
    configured_root = configured_artifact_root(document, manifest.absolute().parent, source)
    selected_root = configured_root if artifact_root is None else artifact_root
    if resume is None:
        experiment = selected_root / experiment_id
        protected_root = selected_root
    else:
        experiment = resume
        protected_root = experiment
    context = (open_experiment(experiment, create=resume is None, source=source)
               if write_experiment else nullcontext(None))
    with context as directory, ExitStack() as workspaces:
        initialized = directory is not None and _experiment_is_initialized(directory, authorization, retired)
        if directory is not None:
            if resume is not None:
                if not initialized:
                    raise CaseInputError("experiment-missing", "the resume directory has no initialized experiment")
                stop = cast(dict[str, JsonValue], document["stop"])
                if stop["resume_allowed"] is not True:
                    raise AuthorizationError("resume-disabled", "the approved experiment does not allow resume")
            elif initialized and any(event["event"] == "launched" for event in read_ledger(directory)):
                raise CaseInputError("experiment-exists", "experiment-exists: the experiment has already launched an attempt")
        plan = _plan(validation, tasks, variants, workflows, retired)
        selected = _select_units(plan, {cast(str, task["task_id"]) for task in matching})
        orphans = None
        if directory is not None:
            if resume is not None:
                _verify_stored_plan(directory, plan)
                selected, orphans = _resume_selection(
                    directory, document, plan, selected, read_ledger(directory), retry_incomplete,
                )
                append_ledger(directory, event="resumed", details={})
            elif not initialized:
                _initialize_experiment(directory, authorization, plan)
        destination = experiment.resolve()
        additional_roots: tuple[Path, ...] = ()
        if resume is not None:
            additional_roots = (selected_root, configured_root)
            if destination.name == experiment_id:
                additional_roots += (destination.parent,)
            additional_roots = tuple(dict.fromkeys(additional_roots))
        try:
            declaration = claude_declaration(validation, source)
        except ManifestError as error:
            raise PreflightError(error.reason, str(error)) from error
        checked = _check_run_inputs(validation, declaration, variants, source=source, artifact_root=protected_root,
                                    additional_artifact_roots=additional_roots)
        digest = _pinned_declaration_digest(declaration, source, cast(str, checked["source_revision"]))
        switches = _prepare_switches(manifest, validation, variants, protected_root,
                                     additional_artifact_roots=additional_roots)
        if directory is not None and initialized and resume is None:
            _verify_stored_plan(directory, plan)
        prefix: tuple[str, ...] = ()
        isolation: dict[str, AttemptIsolation] = {}
        if directory is not None:
            prefix, isolation = _check_isolation(
                directory, validation, source, destination, selected, checked, declaration, switches, workspaces,
            )
        else:
            checked["isolation"] = {"hidden_material": "unprobed", "network": "unprobed"}
        dependencies, executable, test_python = _check_dependencies(declaration, os.environ)
        yield PreparedRun(validation, source, destination, directory, selected, {**checked, **dependencies},
                          declaration, digest, executable, test_python, prefix, isolation, switches,
                          approved_plan=plan, orphans=orphans, additional_artifact_roots=additional_roots)


@dataclass(frozen=True)
class AttemptLocations:
    workspace: Path
    helper_home: Path
    log_root: Path


@dataclass(frozen=True)
class AttemptWorkspace(AttemptLocations):
    case_root: Path
    seed_digest: str


@dataclass(frozen=True)
class AttemptIsolation:
    locations: AttemptLocations | None
    record: dict[str, JsonValue]
    resources: ExitStack


@dataclass(frozen=True)
class AdapterResult:
    exit_code: int | None
    model: str | None
    cost: str | None
    calls: int | None
    problem: str | None
    timed_out: bool = False


def _private_directory(path: Path, *, exist_ok: bool = False) -> None:
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        if not exist_ok:
            raise
        if not stat.S_ISDIR(path.lstat().st_mode):
            raise OSError(f"expected a real attempt directory: {path}")
    else:
        path.chmod(0o700, follow_symlinks=False)
        parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)


def _allocate_attempt_locations(parent: Path, cleanup: ExitStack) -> AttemptLocations:
    prefixes = (_RECOVERABLE_LOCATIONS["workspace"], "orchestrail-golden-home-", _RECOVERABLE_LOCATIONS["log_root"])
    locations = [Path(cleanup.enter_context(tempfile.TemporaryDirectory(prefix=prefix, dir=parent)))
                 for prefix in prefixes]
    for path in locations:
        path.chmod(0o700)
    return AttemptLocations(*locations)


def _location_identity(path: Path, *, private: bool = False) -> list[JsonValue] | None:
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    if not stat.S_ISDIR(info.st_mode):
        return None
    if private and (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700):
        return None
    return [info.st_dev, info.st_ino]


def _write_attempt_locations(output: Path, locations: AttemptLocations) -> None:
    parent = locations.workspace.parent
    record: dict[str, JsonValue] = {"parent": str(parent), "parent_identity": _location_identity(parent)}
    for name, path in (("workspace", locations.workspace), ("log_root", locations.log_root)):
        identity = _location_identity(path, private=True)
        if path.parent != parent or identity is None:
            raise OSError(f"unexpected change to a private attempt location: {path}")
        record[name] = {"name": path.name, "identity": identity}
    directory = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _publish_experiment_file(directory, _LOCATION_FILE, canonical_json(record))
        os.fsync(directory)
    finally:
        os.close(directory)


def _orphan_location_record(attempt: int) -> dict[str, JsonValue]:
    maximum_bytes = 16384
    try:
        descriptor = _regular_descriptor(_LOCATION_FILE, os.O_RDONLY, directory=attempt)
    except FileNotFoundError:
        return {}
    with os.fdopen(descriptor, "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if (metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600
                or metadata.st_nlink != 1 or metadata.st_size > maximum_bytes):
            raise OSError("orphan workspace location record is not a private attempt file")
        return _read_experiment_object(stream.read(maximum_bytes), _LOCATION_FILE)


def _owned_orphan_locations(run: PreparedRun, attempt: int) -> dict[str, tuple[Path, list[JsonValue]]]:
    record = _orphan_location_record(attempt)
    parent_name = record.get("parent")
    if not isinstance(parent_name, str):
        return {}
    parent = Path(parent_name)
    try:
        if not parent.is_absolute() or parent != parent.resolve(strict=True):
            return {}
        identity = _location_identity(parent)
    except (OSError, ValueError, RuntimeError):
        return {}
    if identity is None or identity != record.get("parent_identity"):
        return {}
    locations = {}
    for name, prefix in _RECOVERABLE_LOCATIONS.items():
        stored = record.get(name)
        basename = stored.get("name") if isinstance(stored, dict) else None
        if not isinstance(basename, str) or not re.fullmatch(re.escape(prefix) + r"[a-z0-9_]+", basename):
            continue
        path = parent / basename
        identity = _location_identity(path, private=True)
        if identity is None or identity != cast(dict[str, JsonValue], stored).get("identity"):
            continue
        try:
            _check_locations(run.source, run.experiment, list(run.validation.case_roots.values()), os.environ,
                             additional_artifact_roots=run.additional_artifact_roots,
                             workspace_path=path)
        except WorkspaceLocationError:
            continue
        locations[name] = (path, identity)
    return locations


def _new_attempt_workspace(
    locations: AttemptLocations, case_root: Path, source: Path, revision: str, *,
    staged_probe: bool, overlay: tuple[OverlayFile, ...],
) -> AttemptWorkspace:
    workspace, helper, log = locations.workspace, locations.helper_home, locations.log_root
    if staged_probe:
        staged_script = helper / PROBE_PATH
        if helper.is_symlink() or staged_script.parent.is_symlink():
            raise OSError(f"unexpected change to the staged helper directory: {helper}")
        staged_script.unlink()
        staged_script.parent.rmdir()
    _claim_builder_directory(log, precreated=True)
    create_seed_workspace(case_root, workspace, precreated=True)
    observed_seed = tree_digest(workspace)
    if observed_seed != seed_digest(case_root):
        raise SourceError("seed comparison", "the workspace seed digest differs from the case project")
    for file in overlay:
        destination = workspace / os.fsdecode(file.relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(file.contents)
        destination.chmod(file.mode)
    copy_helper_home(source, revision, helper, precreated=True)
    return AttemptWorkspace(workspace, helper, log, case_root, observed_seed)


def _launch_environment(
    declaration: dict[str, JsonValue], attempt: AttemptLocations, switches: Mapping[str, str],
) -> dict[str, str]:
    allowed = _LOG_ENV_NAMES | set(cast(list[str], declaration["env_passthrough"]))
    environment = {name: value for name, value in os.environ.items() if name in allowed or name.startswith("LC_")}
    environment.setdefault("PATH", os.defpath)
    environment.update(switches)
    environment.update(ORCHESTRAIL_HOME=str(attempt.helper_home), ORCHESTRAIL_LOG_ROOT=str(attempt.log_root))
    return environment


def _store_isolation(directory: int, mechanism: JsonValue, attempts: dict[str, JsonValue]) -> None:
    contents = _experiment_file(directory, "experiment.json")
    assert contents is not None
    metadata = _read_experiment_object(contents, "experiment.json")
    previous = metadata.get("isolation")
    if isinstance(previous, dict) and isinstance(prior_attempts := previous.get("attempts"), dict):
        attempts = {**prior_attempts, **attempts}
    metadata["isolation"] = {"mechanism": mechanism, "attempts": attempts}
    updated = canonical_json(metadata)
    if updated != contents:
        _publish_experiment_file(directory, "experiment.json", updated, replace=True)
        os.fsync(directory)


def _isolation_targets(validation: ManifestValidation, case: Path, experiment: Path) -> list[str]:
    roots = [path.parent for path in validation.case_roots.values()]
    paths = [case / "hidden", case / "reference", *roots, experiment.parent, experiment / "blinding.json"]
    return list(dict.fromkeys(str(path.resolve()) for path in paths))


def _isolation_decision(report: ProbeReport, accepted: dict[str, JsonValue]) -> dict[str, JsonValue]:
    passed = {"hidden_material": report.hidden_material, "network": report.network}
    record: dict[str, JsonValue] = {}
    failed = []
    for dimension, verified in passed.items():
        if verified:
            record[dimension] = "enforced"
        else:
            record[dimension] = "weakened" if accepted.get(dimension) is True else "unverified"
            failed.append(dimension.replace("_", " "))
    if not failed:
        record["reason"] = None
    else:
        reason = f"Isolation unverified for {', '.join(failed)}."
        approval = accepted.get("reason")
        if "weakened" in record.values() and isinstance(approval, str) and approval.strip():
            reason += f" Owner approval: {approval.strip()}"
        record["reason"] = reason
    return record


def _probe_attempt_workspace(
    prefix: tuple[str, ...], case_root: Path, validation: ManifestValidation, source: Path, experiment: Path,
    preflight: dict[str, JsonValue], declaration: dict[str, JsonValue], network_target: str | None,
    switches: Mapping[str, str], resources: ExitStack,
) -> tuple[AttemptLocations | None, ProbeReport]:
    try:
        locations = _allocate_attempt_locations(Path(cast(str, preflight["workspace_parent"])), resources)
        revision = cast(str, preflight["source_revision"])
        contents = _read_source_git(source, "show", f"{revision}:{PROBE_PATH.as_posix()}")
        target_script = locations.helper_home / PROBE_PATH
        target_script.parent.mkdir(mode=0o700)
        target_script.parent.chmod(0o700)
        target_script.write_bytes(contents)
        target_script.chmod(0o600)
    except (OSError, ValueError, EnvironmentUnavailable, PreflightError):
        resources.close()
        return None, ProbeReport({}, {}, {}, "probe-workspace-unavailable", network_target, None)
    child = _launch_environment(declaration, locations, switches)
    try:
        python = _find_executable("python3", child)
    except EnvironmentUnavailable:
        report = ProbeReport({}, {}, {}, "probe-python-unavailable", network_target, None)
    else:
        targets = _isolation_targets(validation, case_root, experiment)
        report = probe_isolation(prefix, python, locations.workspace, locations.helper_home, child,
                                 targets, network_target)
    return locations, report


def _check_isolation(
    directory: int, validation: ManifestValidation, source: Path, experiment: Path, plan: dict[str, JsonValue],
    preflight: dict[str, JsonValue], declaration: dict[str, JsonValue],
    switches: dict[str, ApprovedSwitches], workspaces: ExitStack,
) -> tuple[tuple[str, ...], dict[str, AttemptIsolation]]:
    environment = cast(dict[str, JsonValue], validation.document["environment"])
    isolation = cast(dict[str, JsonValue], environment["isolation"])
    accepted = cast(dict[str, JsonValue], environment["accepted_weaker_isolation"] or {})
    mechanism = isolation["mechanism"]
    prefix = tuple(cast(list[str], isolation["prefix"])) if mechanism == "command-prefix" else ()
    target = cast(str | None, isolation["network_probe_target"])
    reserved = {event["attempt_key"] for event in read_ledger(directory) if event["event"] == "reserved"}
    selected = cast(list[dict[str, JsonValue]], plan["units"])
    results: dict[str, AttemptIsolation] = {}
    evidence: dict[str, JsonValue] = {}
    # Verify every workspace location before any adapter command. Keep the
    # locations empty except for the pinned probe until reservation succeeds.
    for unit in selected:
        key = cast(str, unit["attempt_key"])
        if unit["source"] != "live" or key in reserved:
            continue
        resources = workspaces.enter_context(ExitStack())
        if prefix:
            case_root = validation.case_roots[cast(str, unit["task_id"])]
            switch_env = switches[cast(str, unit["variant_id"])].environment
            locations, report = _probe_attempt_workspace(
                prefix, case_root, validation, source, experiment, preflight, declaration, target, switch_env, resources,
            )
        else:
            locations = None
            report = ProbeReport({}, {}, {}, "no-isolation-mechanism", target, None)
        decision = _isolation_decision(report, accepted)
        evidence[key] = {
            "reads": report.reads, "control_connections": report.controls, "prefix_connections": report.connections,
            "network_probe_target": report.target, "loopback": report.loopback, "error": report.error,
            "result": decision,
        }
        if "unverified" in decision.values():
            _store_isolation(directory, mechanism, evidence)
            raise PreflightError("isolation-unverified", cast(str, decision["reason"]))
        results[key] = AttemptIsolation(locations, decision, resources)
    if evidence:
        _store_isolation(directory, mechanism, evidence)
    return prefix, results


def _signal_adapter_group(process: subprocess.Popen[bytes], signum: signal.Signals) -> None:
    try:
        # Confirm the leader can still be waited on before using its PID as a group ID.
        _adapter_exit_code(process)
        os.killpg(process.pid, signum)
    except (ChildProcessError, ProcessLookupError):
        pass


class AdapterGroup:
    def __init__(self, process: subprocess.Popen[bytes], grace_seconds: int) -> None:
        self.process = process
        self.grace_seconds = grace_seconds
        self._termination_started = Lock()

    def terminate(self) -> None:
        # Claim termination once, including when another signal interrupts the grace period.
        if not self._termination_started.acquire(blocking=False):
            return
        _signal_adapter_group(self.process, signal.SIGTERM)
        deadline = time.monotonic_ns() + self.grace_seconds * _NANOSECONDS_PER_SECOND
        while (remaining := deadline - time.monotonic_ns()) > 0:
            time.sleep(min(remaining, _NANOSECONDS_PER_SECOND) / _NANOSECONDS_PER_SECOND)
        _signal_adapter_group(self.process, signal.SIGKILL)


def _adapter_exit_code(process: subprocess.Popen[bytes], *, block: bool = False) -> int | None:
    # The waitable leader pins this process group ID throughout capture.
    flags = os.WEXITED | os.WNOWAIT
    if not block:
        flags |= os.WNOHANG
    status = os.waitid(os.P_PID, process.pid, flags)
    if status is None:
        return None
    return status.si_status if status.si_code == os.CLD_EXITED else -status.si_status


def _wait_for_adapter(
    group: AdapterGroup, run: PreparedRun, deadline: int,
) -> tuple[int, bool]:
    while not run.cancellation.is_requested and (remaining := deadline - time.monotonic_ns()) > 0:
        exit_code = _adapter_exit_code(group.process)
        if exit_code is not None:
            if not run.cancellation.is_requested and time.monotonic_ns() < deadline:
                return exit_code, False
            break
        time.sleep(min(remaining, _ADAPTER_POLL_NS) / _NANOSECONDS_PER_SECOND)
    timed_out = not run.cancellation.is_requested
    group.terminate()
    exit_code = _adapter_exit_code(group.process, block=True)
    assert exit_code is not None
    return exit_code, timed_out


def _observe_adapter(
    run: PreparedRun, unit: dict[str, JsonValue], group: AdapterGroup, deadline: int,
) -> tuple[int, bool]:
    try:
        _attempt_event(cast(int, run.directory), unit, "launched", {"source": "live"})
        return _wait_for_adapter(group, run, deadline)
    except (OSError, ValueError):
        _signal_adapter_group(group.process, signal.SIGKILL)
        raise


@contextmanager
def _adapter_process(
    run: PreparedRun, unit: dict[str, JsonValue], attempt: AttemptWorkspace, evidence: Path,
    switches: Mapping[str, str], *, deadline: int,
) -> Iterator[AdapterResult]:
    argv = cast(list[str], unit["argv"])
    environment = _launch_environment(run.declaration, attempt, switches)
    stdout_path = evidence / "stdout.txt"
    stderr_path = evidence / "stderr.txt"
    exit_code = None
    with ExitStack() as lifecycle:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            for stream in (stdout, stderr):
                os.fchmod(stream.fileno(), 0o600)
            timed_out = time.monotonic_ns() >= deadline
            if not timed_out and not run.cancellation.is_requested:
                try:
                    process = subprocess.Popen([*run.command_prefix, run.executable, *argv], cwd=attempt.workspace,
                                               env=environment, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                               start_new_session=True)
                except (OSError, ValueError) as error:
                    print(f"cannot start the adapter: {error}", file=sys.stderr)
                else:
                    lifecycle.enter_context(process)
                    limits = cast(dict[str, JsonValue], run.validation.document["limits"])
                    group = AdapterGroup(process, cast(int, limits["termination_grace_seconds"]))
                    exit_code, timed_out = _observe_adapter(run, unit, group, deadline)
                    lifecycle.enter_context(run.cancellation.track_capture_group(group))
        invocation: dict[str, JsonValue] = {"argv": argv, "exit_code": exit_code, "env_names": sorted(environment)}
        (evidence / "invocation.json").write_bytes(canonical_json(invocation))
        result, encoded = _adapter_result(exit_code, stdout_path, run.declaration)
        (evidence / "result.json").write_bytes(encoded if encoded is not None else canonical_json(None))
        yield replace(result, timed_out=timed_out)


def _nonnegative_decimal(value: JsonValue) -> bool:
    return isinstance(value, str) and re.fullmatch(DECIMAL_PATTERN, value) is not None


def _adapter_result(
    exit_code: int | None, stdout: Path, declaration: dict[str, JsonValue],
) -> tuple[AdapterResult, bytes | None]:
    if exit_code is None:
        return AdapterResult(None, None, None, None, "launch-failed"), None
    try:
        # A parsed result must also be publishable as canonical UTF-8 evidence.
        result = loads_json(stdout.read_text(encoding="utf-8"))
        if not isinstance(result, dict):
            raise ValueError("expected a JSON object")
        encoded = canonical_json(result)
    except (ValueError, RecursionError):
        return AdapterResult(exit_code, None, None, None, "adapter-result-unavailable"), None
    return _adapter_result_fields(result, exit_code, declaration), encoded


def _adapter_result_fields(
    result: dict[str, JsonValue], exit_code: int | None, declaration: dict[str, JsonValue],
) -> AdapterResult:
    mapping = cast(dict[str, str | None], declaration["result"])
    values = {name: result.get(field) if field is not None else None
              for name, field in mapping.items() if name != "format"}
    model, cost, calls = (values[name] for name in ("model", "cost_usd", "calls"))
    model_valid = model is None or (isinstance(model, str) and bool(model.strip()))
    cost_valid = cost is None or _nonnegative_decimal(cost)
    calls_valid = calls is None or (type(calls) is int and calls >= 0)
    problem = None if model_valid and cost_valid and calls_valid else "adapter-result-invalid"
    return AdapterResult(exit_code, cast(str | None, model) if model_valid else None,
                         cast(str | None, cost) if cost_valid else None,
                         cast(int | None, calls) if calls_valid else None, problem)


def _attempt_event(directory: int, unit: dict[str, JsonValue], event: str, details: dict[str, JsonValue]) -> None:
    append_ledger(directory, event=event, unit_id=cast(str, unit["unit_id"]),
                  attempt_key=None if event == "refused" else cast(str, unit["attempt_key"]), details=details)


def _attempt_record(
    document: dict[str, JsonValue], unit: dict[str, JsonValue], config: str,
) -> dict[str, JsonValue]:
    identifiers = ("attempt_key", "unit_id", "task_id", "case", "workflow", "variant_id", "repetition", "attempt_no", "split")
    variant = next(item for item in cast(list[dict[str, JsonValue]], document["variants"])
                   if item["variant_id"] == unit["variant_id"])
    requested = cast(dict[str, JsonValue], variant["roles"])["orchestrator"]
    label = _sha256(f"{config}:{unit['variant_id']}")[:8]
    return {
        **{key: unit[key] for key in identifiers},
        "experiment_id": document["experiment_id"], "blinded_label": f"V-{label}", "seed_context": "unverified",
        "requested": requested, "steps": initial_steps(),
        "assertions": {}, "hidden": {}, "workflow_claimed_success": None, "missed_defects": [],
        "golden": {"status": "not-run", "expected_sha256": None, "projection_sha256": None},
    }


def _new_attempt_record(
    run: PreparedRun, unit: dict[str, JsonValue], started_at: datetime, isolation: dict[str, JsonValue],
) -> dict[str, JsonValue]:
    return {
        **_attempt_record(run.validation.document, unit, cast(str, run.plan["config_sha256"])),
        "execution_source": "live", "actual": {"model": None},
        "adapter": {"name": run.declaration["adapter"], "cli_version": run.preflight["adapter_version"],
                    "declaration_sha256": run.declaration_digest},
        "isolation": isolation, "started_at": _utc_timestamp(started_at),
    }


def _attempt_usage(result: AdapterResult) -> dict[str, JsonValue]:
    return {
        "cost_usd": result.cost, "cost_source": "absent" if result.cost is None else "adapter-reported",
        "coverage": "unknown" if result.cost is None and result.calls is None else "incomplete",
        "calls": result.calls, "tokens": dict.fromkeys(_TOKEN_COUNTS),
    }


def _attempt_outcome(
    record: dict[str, JsonValue], result: AdapterResult, *, cancelled: bool,
) -> tuple[str, JsonValue]:
    if cancelled:
        return "cancelled", None
    if result.timed_out:
        return "stopped-by-policy", "timeout"
    requested = cast(dict[str, JsonValue], record["requested"])
    if result.model is not None and result.model != requested["model"]:
        return "stopped-by-policy", "model-mismatch"
    if result.problem is not None:
        return "technically-incomplete", result.problem
    return _evaluated_outcome(record)


def _evaluated_outcome(record: dict[str, JsonValue]) -> tuple[str, str | None]:
    from golden_evaluation import attempt_outcome

    return attempt_outcome(record, (cast(str, record["outcome"]), None))


def _validate_attempt_usage(usage: JsonValue) -> None:
    fields = {"cost_usd", "cost_source", "coverage", "calls", "tokens"}
    if isinstance(usage, dict) and usage.get("cost_source") == "attached" and usage.keys() & _USAGE_ATTACHMENT_FIELDS:
        fields |= _USAGE_ATTACHMENT_FIELDS
    if not isinstance(usage, dict) or usage.keys() != fields:
        raise ValueError("attempt usage must record cost_usd, cost_source, coverage, calls, and tokens")
    cost, cost_source = usage["cost_usd"], usage["cost_source"]
    if cost_source == "absent" and cost is not None:
        raise ValueError("cost_source absent requires null cost_usd")
    if cost_source not in ("absent", "adapter-reported", "attached"):
        raise ValueError("invalid attempt cost_source")
    if cost_source != "absent" and not _nonnegative_decimal(cost):
        raise ValueError("recorded cost_usd must be a nonnegative decimal string")
    if usage.get("coverage") not in ("unknown", "incomplete", "complete"):
        raise ValueError("invalid attempt usage coverage")
    tokens = usage.get("tokens")
    if not isinstance(tokens, dict) or tokens.keys() != set(_TOKEN_COUNTS):
        raise ValueError("attempt usage must record all token counts")
    if any(value is not None and (type(value) is not int or value < 0) for value in (usage.get("calls"), *tokens.values())):
        raise ValueError("attempt usage counts must be nonnegative integers or null")


def write_attempt_record(attempt: Path, record: dict[str, JsonValue], *, replace_existing: bool = False) -> None:
    """Validate usage fields and durably publish one complete attempt record."""
    _validate_attempt_usage(record.get("usage"))
    directory = os.open(attempt, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _publish_experiment_file(directory, "attempt.json", canonical_json(record), replace=replace_existing)
        os.fsync(directory)
    finally:
        os.close(directory)


def _capture_attempt(
    run: PreparedRun, attempt: AttemptWorkspace, output: Path, record: dict[str, JsonValue], *,
    update: bool, overlay: tuple[OverlayFile, ...],
) -> None:
    candidate = AttemptCandidate(run.experiment.parent, f"attempt:{record['experiment_id']}/{record['attempt_key']}",
                                 cast(str, run.preflight["source_revision"]))
    _, evaluated = evaluate_workspace(WorkspaceEvaluation(
        source=run.source, case_root=attempt.case_root, workflow=cast(str, record["workflow"]),
        workspace=attempt.workspace, run_log=attempt.log_root, out=output, update=update,
        live_seed_digest=attempt.seed_digest, attempt_candidate=candidate, test_python=run.test_python,
        hidden_command_prefix=run.command_prefix,
        hidden_temporary_parent=Path(cast(str, run.preflight["workspace_parent"])) if run.command_prefix else None,
        overlay={file.relative: file.content_hash for file in overlay},
    ))
    _apply_workspace_evaluation(record, evaluated)


def _apply_workspace_evaluation(record: dict[str, JsonValue], evaluated: dict[str, JsonValue]) -> None:
    for name in ("steps", "golden", "assertions", "hidden", "workflow_claimed_success", "missed_defects", "outcome"):
        if name in evaluated:
            record[name] = evaluated[name]


def _attempt_code(record: dict[str, JsonValue]) -> int:
    outcome = record["outcome"]
    if outcome == "stopped-by-policy":
        return 6
    if outcome == "cancelled":
        return 7
    comparison = cast(dict[str, JsonValue], record["golden"])["status"]
    if outcome == "technically-incomplete" or comparison == "error":
        return 8
    if outcome == "rejected-by-criteria" or comparison == "failed":
        return 1
    return 0


def _finish_attempt(
    output: Path, record: dict[str, JsonValue], result: AdapterResult, start: int, *, cancelled: bool,
) -> None:
    steps = cast(dict[str, JsonValue], record["steps"])
    outcome, reason = _attempt_outcome(record, result, cancelled=cancelled)
    if not cancelled and not result.timed_out:
        steps["launch"] = {"status": "passed" if result.problem is None else "error", "reason": result.problem}
    elif result.exit_code is not None:
        steps["launch"] = {"status": "passed", "reason": None}
    record.update(outcome=outcome, outcome_reason=reason, actual={"model": result.model}, usage=_attempt_usage(result),
                  exit_code=result.exit_code, ended_at=_utc_timestamp(datetime.now(timezone.utc)),
                  elapsed_ms=(time.monotonic_ns() - start) // 1_000_000)
    try:
        write_attempt_record(output, record)
    except ValueError as error:
        raise OSError(f"invalid attempt record: {error}") from error


def _publish_finished_attempt(
    directory: int, output: Path, unit: dict[str, JsonValue], record: dict[str, JsonValue],
    manifest: dict[str, JsonValue],
) -> None:
    from golden_evaluation import publish_review_entry

    publish_review_entry(directory, output, record, manifest)
    _attempt_event(directory, unit, "finished", {"outcome": record["outcome"], "reason": record["outcome_reason"]})


def _new_attempt_output(directory: int, experiment: Path, key: str, *, exist_ok: bool = False) -> Path:
    if not os.path.samestat(os.fstat(directory), experiment.lstat()):
        raise OSError("the locked experiment directory was replaced")
    attempts = experiment / "attempts"
    _private_directory(attempts, exist_ok=True)
    output = attempts / key
    _private_directory(output, exist_ok=exist_ok)
    return output


@dataclass(frozen=True)
class FinishedAttempt:
    code: int
    launched: bool
    halt_reason: str | None
    cost: Fraction | None = None


def _variant_halt_reason(record: dict[str, JsonValue]) -> str | None:
    defects = record.get("missed_defects", [])
    if not isinstance(defects, list) or any(not isinstance(defect, dict) for defect in defects):
        raise CaseInputError("invalid-attempt", "an attempt must record missed defects as a list of objects")
    if any(defect.get("severity") == "critical" for defect in cast(list[dict[str, JsonValue]], defects)):
        return CRITICAL_MISSED_DEFECT
    if record.get("outcome_reason") == "model-mismatch":
        return "model-mismatch"
    if record.get("outcome_reason") == "orphaned":
        actual, requested = record.get("actual"), record.get("requested")
        if isinstance(actual, dict) and isinstance(requested, dict):
            model = actual.get("model")
            if isinstance(model, str) and model != requested.get("model"):
                return "model-mismatch"
    return None


def _execute_attempt(run: PreparedRun, unit: dict[str, JsonValue], *, update: bool) -> FinishedAttempt:
    assert run.directory is not None
    _attempt_event(run.directory, unit, "reserved", {"source": "live"})
    started = time.monotonic_ns()
    limits = cast(dict[str, JsonValue], run.validation.document["limits"])
    deadline = started + cast(int, limits["max_wall_seconds_per_attempt"]) * _NANOSECONDS_PER_SECOND
    key = cast(str, unit["attempt_key"])
    prepared = run.isolation[key]
    switches = run.switches[cast(str, unit["variant_id"])]
    record = _new_attempt_record(run, unit, datetime.now(timezone.utc), prepared.record)
    output = _new_attempt_output(run.directory, run.experiment, key)
    capture = output / "capture"
    _private_directory(capture)
    _private_directory(capture / "adapter")
    with prepared.resources as cleanup:
        try:
            locations = prepared.locations or _allocate_attempt_locations(
                Path(cast(str, run.preflight["workspace_parent"])), cleanup,
            )
            _write_attempt_locations(output, locations)
            case_root = run.validation.case_roots[cast(str, unit["task_id"])]
            revision = cast(str, run.preflight["source_revision"])
            attempt = _new_attempt_workspace(
                locations, case_root, run.source, revision, staged_probe=prepared.locations is not None,
                overlay=switches.overlay,
            )
        except (OSError, ValueError, EnvironmentUnavailable) as error:
            print(f"cannot prepare the attempt workspace: {error}", file=sys.stderr)
            if isinstance(error, SourceError):
                steps = cast(dict[str, JsonValue], record["steps"])
                steps["capture"] = {"status": "error", "source": error.source, "reason": error.reason}
            result = AdapterResult(None, None, None, None, "workspace-setup-failed")
        else:
            record["seed_context"] = "verified"
            with _adapter_process(
                run, unit, attempt, output / "capture" / "adapter", switches.environment, deadline=deadline,
            ) as result:
                _capture_attempt(run, attempt, output, record, update=update, overlay=switches.overlay)
        _finish_attempt(output, record, result, started, cancelled=run.cancellation.is_requested)
        _publish_finished_attempt(run.directory, output, unit, record, run.validation.document)
    return FinishedAttempt(_attempt_code(record), result.exit_code is not None,
                           _variant_halt_reason(record), _known_cost(record["usage"]))


@dataclass
class LaunchHistory:
    reservations: set[str] = field(default_factory=set)
    unit_attempts: Counter[str] = field(default_factory=Counter)
    known_spend: Fraction = Fraction()
    unknown_costs: int = 0
    halted: dict[str, str] = field(default_factory=dict)
    critical_refusals: set[str] = field(default_factory=set)
    refused_units: set[str] = field(default_factory=set)

    def reserve(self, key: str, unit_id: str, cost: Fraction | None) -> None:
        self.reservations.add(key)
        self.unit_attempts[unit_id] += 1
        if cost is None:
            self.unknown_costs += 1
        else:
            self.known_spend += cost


def _stored_attempt(directory: int, key: str, unit_id: str) -> dict[str, JsonValue] | None:
    try:
        with _open_attempt(directory, key) as attempt:
            contents = _experiment_file(attempt, "attempt.json")
    except CaseInputError as error:
        if error.reason != "attempt-missing":
            raise
        return None
    if contents is None:
        return None
    record = _read_experiment_object(contents, "attempt.json")
    if record.get("attempt_key") != key or record.get("unit_id") != unit_id:
        raise CaseInputError("invalid-attempt", f"attempt identity does not match its reservation: {key}")
    return record


def _known_cost(usage: JsonValue) -> Fraction | None:
    value = usage.get("cost_usd") if isinstance(usage, dict) else None
    if value is None:
        return None
    if not _nonnegative_decimal(value):
        raise CaseInputError("invalid-attempt", "an attempt cost must be a nonnegative decimal string")
    return Fraction(Decimal(cast(str, value)))


def _launch_history(
    directory: int, events: list[dict[str, JsonValue]], document: dict[str, JsonValue],
) -> LaunchHistory:
    from golden_evaluation import read_reviewed_attempt

    history = LaunchHistory(critical_refusals={
        cast(str, event["unit_id"]) for event in events if event["event"] == "refused"
        and cast(dict[str, JsonValue], event["details"]).get("reason") == CRITICAL_MISSED_DEFECT
    }, refused_units={cast(str, event["unit_id"]) for event in events if event["event"] == "refused"})
    attachments = {event["attempt_key"]: event["details"] for event in events if event["event"] == "usage-attached"}
    finished = {event["attempt_key"]: event for event in events if event["event"] == "finished"}
    for event in events:
        if event["event"] != "reserved":
            continue
        key, unit_id = event["attempt_key"], event["unit_id"]
        if not isinstance(key, str) or not ATTEMPT_KEY.fullmatch(key) or not isinstance(unit_id, str):
            raise CaseInputError("invalid-ledger", "a reservation must name a valid attempt key and unit")
        if key in history.reservations:
            raise CaseInputError("invalid-ledger", f"an attempt key was reserved more than once: {key}")
        record = _stored_attempt(directory, key, unit_id)
        cost = _known_cost(record.get("usage")) if record is not None else None
        attached = _known_cost(attachments.get(key))
        # The attachment receipt is synced before publication. An interrupted update
        # can raise the bound immediately; a lower value takes effect once published.
        if attached is not None and (cost is None or attached > cost):
            cost = attached
        history.reserve(key, unit_id, cost)
        finish = finished.get(key)
        if record is not None and finish is not None:
            current = read_reviewed_attempt(directory, record, finish, document)
            # A later exclusion cannot erase model mismatch or orphan evidence.
            automated = cast(dict[str, JsonValue], finish["details"])
            reason = _variant_halt_reason({**current, "outcome_reason": automated.get("reason")})
            if reason is not None:
                variant_id = record.get("variant_id")
                if not isinstance(variant_id, str):
                    raise CaseInputError("invalid-attempt", f"attempt does not identify its variant: {key}")
                history.halted.setdefault(variant_id, reason)
    return history


def _run_timestamp(value: JsonValue) -> datetime:
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
        raise CaseInputError("invalid-experiment", "expected a UTC run timestamp with milliseconds")
    try:
        return datetime.fromisoformat(value)
    except ValueError as error:
        raise CaseInputError("invalid-experiment", "invalid UTC run timestamp") from error


def _elapsed_microseconds(start: datetime, end: datetime) -> int:
    return max(0, (end - start) // timedelta(microseconds=1))


def _orphan_isolation(directory: int, key: str) -> dict[str, JsonValue]:
    metadata = _read_experiment_object(_required_experiment_file(directory, "experiment.json"), "experiment.json")
    isolation = metadata.get("isolation")
    attempts = isolation.get("attempts") if isinstance(isolation, dict) else None
    prior = attempts.get(key) if isinstance(attempts, dict) else None
    result = prior.get("result") if isinstance(prior, dict) else None
    if isinstance(result, dict):
        return result
    return {"hidden_material": "weakened", "network": "weakened", "reason": "prior-isolation-unavailable"}


def _orphan_adapter_result(attempt: int, declaration: dict[str, JsonValue]) -> AdapterResult:
    unavailable = AdapterResult(None, None, None, None, None)
    with ExitStack() as close:
        try:
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            capture = os.open("capture", flags, dir_fd=attempt)
            close.callback(os.close, capture)
            adapter = os.open("adapter", flags, dir_fd=capture)
            close.callback(os.close, adapter)
            invocation = _read_experiment_object(_required_experiment_file(adapter, "invocation.json"), "invocation.json")
            result = _read_experiment_object(_required_experiment_file(adapter, "result.json"), "result.json")
        except (OSError, CaseInputError):
            return unavailable
    code = invocation.get("exit_code")
    return _adapter_result_fields(result, code, declaration) if type(code) is int else unavailable


def _orphan_record(run: PreparedRun, reservation: ReservedAttempt, attempt: int) -> dict[str, JsonValue]:
    assert run.directory is not None
    unit = reservation.unit
    started = _run_timestamp(reservation.timestamp)
    if unit["source"] == "recorded":
        record = {**_attempt_record(run.validation.document, unit, cast(str, run.plan["config_sha256"])),
                  "execution_source": "recorded", "actual": {"model": None},
                  "adapter": {"name": "recorded", "cli_version": None, "declaration_sha256": None},
                  "isolation": {"hidden_material": "weakened", "network": "weakened",
                                "reason": "recorded-isolation-unverified"}, "started_at": reservation.timestamp}
    else:
        record = _new_attempt_record(run, unit, started, _orphan_isolation(run.directory, cast(str, unit["attempt_key"])))
    elapsed = 0
    adapter_result = AdapterResult(None, None, None, None, None)
    if reservation.launched_at is not None:
        adapter_result = _orphan_adapter_result(attempt, run.declaration)
        steps = cast(dict[str, JsonValue], record["steps"])
        steps["launch"] = {"status": "passed", "reason": None}
        # The last durable timestamp bounds the observed interval before the interruption.
        elapsed = _elapsed_microseconds(started, _run_timestamp(reservation.launched_at)) // 1000
    record.update(ended_at=_utc_timestamp(datetime.now(timezone.utc)), elapsed_ms=elapsed,
                  actual={"model": adapter_result.model}, exit_code=adapter_result.exit_code,
                  usage=_attempt_usage(adapter_result))
    return record


def _saved_orphan_capture(capture: Path) -> bool:
    if _location_identity(capture) is None or _location_identity(capture / "workspace") is None:
        return False
    directory = os.open(capture, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        contents = _experiment_file(directory, "capture.json")
        return contents is not None and _read_experiment_object(contents, "capture.json").get("errors") == []
    except (OSError, CaseInputError):
        return False
    finally:
        os.close(directory)


def _publish_orphan_capture(staged: Path, destination: Path) -> None:
    _private_directory(destination, exist_ok=True)
    for path in sorted(staged.iterdir(), key=lambda item: item.name == "capture.json"):
        target = destination / path.name
        if target.exists() or target.is_symlink():
            # Retain partial output from the interrupted capture.
            prior = destination / ".interrupted"
            _private_directory(prior, exist_ok=True)
            target.rename(prior / f"{path.name}.{uuid4().hex}")
        path.rename(target)
    directory = os.open(destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _capture_orphan_workspace(
    run: PreparedRun, reservation: ReservedAttempt, output: Path, record: dict[str, JsonValue],
    owned: dict[str, tuple[Path, list[JsonValue]]],
) -> None:
    capture = output / "capture"
    steps = cast(dict[str, JsonValue], record["steps"])
    if _saved_orphan_capture(capture):
        steps["capture"] = {"status": "passed", "reason": None}
        if reservation.launched_at is not None:
            record["seed_context"] = "verified"
        return
    workspace = owned.get("workspace")
    if workspace is None or _location_identity(workspace[0], private=True) != workspace[1]:
        return
    log = owned.get("log_root")
    run_log = log[0] if log is not None and _location_identity(log[0], private=True) == log[1] else None
    case = run.validation.case_roots[cast(str, record["task_id"])]
    test_command = cast(list[str], load_case(case)["test_command"])
    with tempfile.TemporaryDirectory(prefix=".orphan-capture-", dir=output) as directory:
        staged = Path(directory) / "capture"
        try:
            capture_workspace(staged, workspace[0], run_log, case, test_command, pytest_available=True,
                              test_python=run.test_python)
        except SourceError as error:
            steps["capture"] = {"status": "error", "source": error.source, "reason": error.reason}
        else:
            steps["capture"] = {"status": "passed", "reason": None}
            if reservation.launched_at is not None:
                record["seed_context"] = "verified"
        if staged.is_dir():
            _publish_orphan_capture(staged, capture)


def _recover_orphan(run: PreparedRun, reservation: ReservedAttempt) -> None:
    assert run.directory is not None
    unit = reservation.unit
    key, unit_id = cast(str, unit["attempt_key"]), cast(str, unit["unit_id"])
    output = _new_attempt_output(run.directory, run.experiment, key, exist_ok=True)
    previous = _stored_attempt(run.directory, key, unit_id)
    with _open_attempt(run.directory, key) as descriptor:
        owned = _owned_orphan_locations(run, descriptor) if unit["source"] == "live" else {}
        if previous is None:
            record = _orphan_record(run, reservation, descriptor)
        else:
            steps = previous.get("steps")
            if not isinstance(steps, dict):
                raise CaseInputError("invalid-attempt", f"attempt steps must be an object: {key}")
            record = {**previous, "steps": {**steps}}
    _capture_orphan_workspace(run, reservation, output, record, owned)
    record.update(outcome="technically-incomplete", outcome_reason="orphaned")
    if record != previous:
        write_attempt_record(output, record, replace_existing=previous is not None)
    _publish_finished_attempt(run.directory, output, unit, record, run.validation.document)


def _run_intervals(directory: int, events: list[dict[str, JsonValue]]) -> tuple[int, datetime]:
    """Return the elapsed microseconds in prior runs and the current run's start."""
    record = _read_experiment_object(_required_experiment_file(directory, "experiment.json"), "experiment.json")
    started = last_activity = _run_timestamp(record.get("started_at"))
    recorded = {event["attempt_key"] for event in events if event["event"] == "reserved"
                and cast(dict[str, JsonValue], event["details"]).get("source") == "recorded"}
    elapsed = 0
    for event in events:
        if event["event"] == "resumed":
            # The last live event marks the prior interval's end. Import and usage
            # events can arrive while no live run is active.
            elapsed += _elapsed_microseconds(started, last_activity)
            started = last_activity = _run_timestamp(event["ts"])
        elif event["event"] in ("reserved", "launched", "finished", "refused") and event["attempt_key"] not in recorded:
            last_activity = max(last_activity, _run_timestamp(event["ts"]))
    return elapsed, started


@dataclass(frozen=True)
class LaunchLimits:
    attempt_count: int
    unit_attempt_count: int
    available_microseconds: int
    cost_cap: Fraction
    maximum_cost: Fraction
    unverified_cap_accepted: bool
    unknown_costs_counted_at_cap: bool

    @classmethod
    def approved(cls, document: dict[str, JsonValue]) -> LaunchLimits:
        limits = cast(dict[str, JsonValue], document["limits"])
        attempt_seconds = cast(int, limits["max_wall_seconds_per_attempt"])
        total_seconds = cast(int, limits["max_total_wall_seconds"])
        return cls(
            attempt_count=cast(int, limits["max_attempts"]),
            unit_attempt_count=cast(int, limits["max_attempts_per_unit"]),
            available_microseconds=(total_seconds - attempt_seconds) * 1_000_000,
            cost_cap=Fraction(Decimal(cast(str, limits["max_cost_usd_per_attempt"]))),
            maximum_cost=Fraction(Decimal(cast(str, limits["max_cost_usd"]))),
            unverified_cap_accepted=limits["accept_unverified_cost_cap"] is True,
            unknown_costs_counted_at_cap=limits["unknown_cost_policy"] == "count-at-cap",
        )

    def refusal(
        self, history: LaunchHistory, unit_id: str, elapsed_microseconds: int, cap_enforcement: JsonValue,
    ) -> str | None:
        if len(history.reservations) >= self.attempt_count:
            return "attempt-limit"
        if history.unit_attempts[unit_id] >= self.unit_attempt_count:
            return "unit-attempt-limit"
        if elapsed_microseconds > self.available_microseconds:
            return "total-wall-limit"
        if cap_enforcement == "absent" or (cap_enforcement == "unverified" and not self.unverified_cap_accepted):
            return "cap-unenforceable"
        if history.unknown_costs and not self.unknown_costs_counted_at_cap:
            return "spend-unknown"
        if history.known_spend + (history.unknown_costs + 1) * self.cost_cap > self.maximum_cost:
            return "spend-limit"
        return None


def _refuse_launch(directory: int, unit: dict[str, JsonValue], reason: str, history: LaunchHistory) -> None:
    _attempt_event(directory, unit, "refused", {"outcome": "stopped-by-policy", "reason": reason})
    if reason == CRITICAL_MISSED_DEFECT:
        history.critical_refusals.add(cast(str, unit["unit_id"]))


def _refuse_excluded_critical_units(
    run: PreparedRun, units: list[dict[str, JsonValue]], history: LaunchHistory,
) -> bool:
    assert run.directory is not None
    refused = False
    for unit in units:
        if run.cancellation.is_requested:
            break
        unit_id, variant_id = cast(str, unit["unit_id"]), cast(str, unit["variant_id"])
        if (history.halted.get(variant_id) != CRITICAL_MISSED_DEFECT or history.unit_attempts[unit_id]
                or unit_id in history.critical_refusals
                or (run.orphans is not None and unit_id in history.refused_units)):
            continue
        _refuse_launch(run.directory, unit, CRITICAL_MISSED_DEFECT, history)
        refused = True
    return refused


def execute_run(run: PreparedRun, *, update: bool) -> tuple[int, bool]:
    """Execute the locked plan in order and aggregate the outcomes of this invocation."""
    cancellation = RunCancellation()
    with _handle_run_signals(cancellation):
        highest, launched = _execute_schedule(replace(run, cancellation=cancellation), update=update)
    return max(highest, 7) if cancellation.is_requested else highest, launched


def _execute_schedule(run: PreparedRun, *, update: bool) -> tuple[int, bool]:
    assert run.directory is not None
    units = [unit for unit in cast(list[dict[str, JsonValue]], run.plan["units"]) if unit["source"] == "live"]
    if not units and run.orphans is None:
        return 0, False
    highest = 0
    for orphan in run.orphans or ():
        if run.cancellation.is_requested:
            break
        _recover_orphan(run, orphan)
        highest = 8
    events = read_ledger(run.directory)
    history = _launch_history(run.directory, events, run.validation.document)
    past_elapsed, started = _run_intervals(run.directory, events)
    limits = LaunchLimits.approved(run.validation.document)
    selected_ids = {unit["unit_id"] for unit in units}
    approved = run.approved_plan if run.approved_plan is not None else run.plan
    excluded = [unit for unit in cast(list[dict[str, JsonValue]], approved["units"])
                if unit["source"] == "live" and unit["unit_id"] not in selected_ids and unit["argv"] is not None]
    if _refuse_excluded_critical_units(run, excluded, history):
        highest = max(highest, 6)
    launched = False
    for unit in units:
        if run.cancellation.is_requested:
            break
        key = cast(str, unit["attempt_key"])
        unit_id, variant_id = cast(str, unit["unit_id"]), cast(str, unit["variant_id"])
        if key in history.reservations or unit_id in history.critical_refusals:
            continue
        elapsed = past_elapsed + _elapsed_microseconds(started, datetime.now(timezone.utc))
        reason = history.halted.get(variant_id) or limits.refusal(
            history, unit_id, elapsed, run.declaration["per_attempt_cost_cap"],
        )
        if run.cancellation.is_requested:
            break
        if reason is not None:
            _refuse_launch(run.directory, unit, reason, history)
            highest = max(highest, 6)
            continue
        finished = _execute_attempt(run, unit, update=update)
        highest = max(highest, finished.code)
        launched |= finished.launched
        if run.cancellation.is_requested:
            break
        history.reserve(key, unit_id, finished.cost)
        if finished.halt_reason is not None:
            history.halted[variant_id] = finished.halt_reason
            if (finished.halt_reason == CRITICAL_MISSED_DEFECT
                    and _refuse_excluded_critical_units(run, excluded, history)):
                highest = max(highest, 6)
    return highest, launched


@dataclass(frozen=True)
class RecordedImport:
    manifest: Path
    unit_id: str
    workspace: Path
    metadata: Path
    run_log: Path | None
    artifact_root: Path | None


def _recorded_models(value: JsonValue, path: str) -> None:
    if not isinstance(value, dict) or value.keys() != set(ROLE_NAMES):
        raise ManifestError(path, "expected one exact model ID per role", reason="model-mismatch")
    for role, model in value.items():
        if not isinstance(model, str) or not model.strip():
            raise ManifestError(f"{path}.{role}", "expected a non-empty model ID", reason="model-mismatch")


_TOKENS = _Nullable(dict.fromkeys(_TOKEN_COUNTS, _Nullable(_integer(0), False)), False)
_RECORDED_METADATA: dict[str, Schema] = {
    "models_by_role": _recorded_models,
    "effort_by_role": dict.fromkeys(ROLE_NAMES, _choice(*EFFORT_VALUES, "session-default")),
    "harness": _nonempty,
    "cost_usd": _Nullable(_decimal(), False),
    "calls": _Nullable(_integer(0), False),
    "tokens": _TOKENS,
    "started_at": _timestamp,
    "ended_at": _timestamp,
}
_ATTACHED_USAGE: dict[str, Schema] = {
    "category": _choice("workload", "experimental_evaluation"),
    "cost_usd": _decimal(),
    "coverage": _choice("complete", "incomplete"),
    "tokens": _TOKENS,
    "source": _nonempty,
    "source_sha256": _matches(DIGEST_PATTERN, "a lowercase hexadecimal SHA-256 digest"),
}


def _read_evidence_document(path: Path, schema: dict[str, Schema], reason: str) -> dict[str, JsonValue]:
    try:
        document = _read_object(path)
        _fields(document, schema, "$", set())
    except FileNotFoundError as error:
        raise CaseInputError(reason, f"input document does not exist: {path}") from error
    except ManifestError as error:
        raise CaseInputError("model-mismatch" if error.reason == "model-mismatch" else reason, str(error)) from error
    return document


def _recorded_plan(
    validation: ManifestValidation, tasks: list[dict[str, JsonValue]], workflows: dict[str, dict[str, JsonValue]],
    retired_tasks: set[str], unit_id: str,
) -> tuple[dict[str, JsonValue], dict[str, JsonValue], dict[str, JsonValue]]:
    document = validation.document
    variants = [variant for variant in cast(list[dict[str, JsonValue]], document["variants"])
                if variant["availability"] in ("executable", "recorded")]
    plan = _plan(validation, tasks, variants, workflows, retired_tasks)
    units = cast(list[dict[str, JsonValue]], plan["units"])
    unit = next((entry for entry in units if entry["unit_id"] == unit_id), None)
    if unit is None or unit["source"] != "recorded":
        raise CaseInputError("non-recorded-unit", f"unit {unit_id!r} must belong to a recorded variant")
    variant = next(variant for variant in variants if variant["variant_id"] == unit["variant_id"])
    return plan, unit, variant


def _check_recorded_models(
    metadata: dict[str, JsonValue], variant: dict[str, JsonValue], declaration: dict[str, JsonValue],
) -> None:
    aliases = cast(list[str], declaration["alias_names"])
    roles = cast(dict[str, dict[str, JsonValue]], variant["roles"])
    models = cast(dict[str, str], metadata["models_by_role"])
    for role, model in models.items():
        if model.strip() in aliases or model != roles[role]["model"]:
            raise CaseInputError("model-mismatch", f"models_by_role.{role} must match the variant's exact model ID")


def _recorded_location(experiment: Path, evaluation: WorkspaceEvaluation, case_roots: Iterable[Path]) -> Path:
    source = evaluation.source
    destination = _experiment_destination(experiment, source)
    evidence = [evaluation.workspace] + ([] if evaluation.run_log is None else [evaluation.run_log])
    protected = [*evidence, *case_roots, source / CASE_CATALOG_PATH, *evaluator_git_paths(source)]
    try:
        for path in protected:
            root = path.resolve()
            if destination.is_relative_to(root) or root.is_relative_to(destination):
                raise WorkspaceLocationError(f"experiment output {destination} overlaps an input directory: {root}")
    except RuntimeError as error:
        raise WorkspaceLocationError(f"cannot resolve input paths for {destination}: {error}") from error
    return destination


def _next_recorded_attempt(
    directory: int, unit: dict[str, JsonValue], document: dict[str, JsonValue],
) -> tuple[dict[str, JsonValue] | None, str | None]:
    reservations = [entry for entry in read_ledger(directory) if entry["event"] == "reserved"]
    limits = cast(dict[str, int], document["limits"])
    unit_id = cast(str, unit["unit_id"])
    count = sum(entry["unit_id"] == unit_id for entry in reservations)
    if len(reservations) >= limits["max_attempts"]:
        return None, "attempt-limit"
    if count >= limits["max_attempts_per_unit"]:
        return None, "unit-attempt-limit"
    return _numbered_attempt(unit, configuration_hash(document), count + 1), None


def _recorded_attempt_record(
    document: dict[str, JsonValue], unit: dict[str, JsonValue], metadata: dict[str, JsonValue],
) -> dict[str, JsonValue]:
    start = datetime.fromisoformat(cast(str, metadata["started_at"]))
    end = datetime.fromisoformat(cast(str, metadata["ended_at"]))
    if end < start:
        raise CaseInputError("invalid-recorded-metadata", "$.ended_at cannot be earlier than $.started_at")
    models = cast(dict[str, JsonValue], metadata["models_by_role"])
    tokens = metadata["tokens"] if metadata["tokens"] is not None else dict.fromkeys(_TOKEN_COUNTS)
    usage = _attempt_usage(AdapterResult(None, None, cast(str | None, metadata["cost_usd"]),
                                         cast(int | None, metadata["calls"]), None))
    usage["tokens"] = tokens
    if any(value is not None for value in cast(dict[str, JsonValue], tokens).values()):
        usage["coverage"] = "incomplete"
    return {
        **_attempt_record(document, unit, configuration_hash(document)),
        "execution_source": "recorded", "actual": {"model": models["orchestrator"]},
        "adapter": {"name": metadata["harness"], "cli_version": None, "declaration_sha256": None},
        "isolation": {"hidden_material": "weakened", "network": "weakened", "reason": "recorded-isolation-unverified"},
        "started_at": metadata["started_at"], "ended_at": metadata["ended_at"],
        "elapsed_ms": (end - start) // timedelta(milliseconds=1), "exit_code": None, "usage": usage,
    }


def import_recorded(
    request: RecordedImport, authorization: RunAuthorization, *, source: Path = SOURCE,
) -> tuple[int, dict[str, JsonValue]]:
    """Capture independently produced evidence in the locked experiment plan."""
    validation = authorization.manifest
    document = validation.document
    tasks = cast(list[dict[str, JsonValue]], document["tasks"])
    workflows = _task_workflows(validation, tasks)
    retired = _retired_tasks(workflows)
    plan, unit, variant = _recorded_plan(validation, tasks, workflows, retired, request.unit_id)
    metadata = _read_evidence_document(request.metadata, _RECORDED_METADATA, "invalid-recorded-metadata")
    _check_recorded_models(metadata, variant, claude_declaration(validation, source))
    record = _recorded_attempt_record(document, unit, metadata)
    artifacts = request.artifact_root
    if artifacts is None:
        artifacts = configured_artifact_root(document, request.manifest.absolute().parent, source)
    task_id = cast(str, unit["task_id"])
    case_root = validation.case_roots[task_id]
    evaluation = WorkspaceEvaluation(source, case_root, cast(str, unit["workflow"]), request.workspace,
                                     request.run_log, out=None, recorded=True)
    experiment = artifacts / cast(str, document["experiment_id"])
    destination = _recorded_location(experiment, evaluation, validation.case_roots.values())
    try:
        verify_recorded_seed(request.workspace, case_root)
    except SourceError as error:
        raise CaseInputError("incomparable", str(error)) from error
    prepared = _prepare_switches(request.manifest, validation, [variant], artifacts)
    overlay = prepared[cast(str, unit["variant_id"])].overlay
    with open_experiment(experiment, create=True, source=source) as directory:
        if not _experiment_is_initialized(directory, authorization, retired):
            _initialize_experiment(directory, authorization, plan)
        else:
            _verify_stored_plan(directory, plan)
            _approved_case_contract(case_root, unit["case_digest"], task_id)
        attempt, refusal = _next_recorded_attempt(directory, unit, document)
        if attempt is None:
            return 6, {"schema_version": 1, "unit_id": request.unit_id, "reason": refusal}
        key = cast(str, attempt["attempt_key"])
        record.update(attempt_key=key, attempt_no=attempt["attempt_no"])
        _attempt_event(directory, attempt, "reserved", {"source": "recorded"})
        output = _new_attempt_output(directory, destination, key)
        candidate = AttemptCandidate(artifacts, f"attempt:{record['experiment_id']}/{key}", cast(str, unit["source_revision"]))
        return _evaluate_recorded_attempt(directory, attempt, record, document, metadata, replace(
            evaluation, out=output, attempt_candidate=candidate,
            overlay={file.relative: file.content_hash for file in overlay},
        ))


def _evaluate_recorded_attempt(
    directory: int, unit: dict[str, JsonValue], record: dict[str, JsonValue],
    manifest: dict[str, JsonValue], metadata: dict[str, JsonValue], evaluation: WorkspaceEvaluation,
) -> tuple[int, dict[str, JsonValue]]:
    output = evaluation.out
    assert output is not None
    code, evaluated = evaluate_workspace(evaluation)
    _apply_workspace_evaluation(record, evaluated)
    record["outcome"], record["outcome_reason"] = _evaluated_outcome(record)
    capture = output / "capture"
    if capture.is_dir():
        fd = os.open(capture, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            _publish_experiment_file(fd, "recorded-metadata.json", canonical_json(metadata))
            os.fsync(fd)
        finally:
            os.close(fd)
    write_attempt_record(output, record)
    _publish_finished_attempt(directory, output, unit, record, manifest)
    return code, {"schema_version": 1, "experiment_id": record["experiment_id"], "attempt_key": record["attempt_key"],
                  "unit_id": record["unit_id"], "outcome": record["outcome"], "out": str(output)}


def _required_experiment_file(directory: int, name: str) -> bytes:
    contents = _experiment_file(directory, name)
    if contents is None:
        raise CaseInputError("invalid-experiment", f"experiment is missing {name}")
    return contents


def _stored_experiment_manifest(directory: int) -> dict[str, JsonValue]:
    manifest = _required_experiment_file(directory, "manifest.json")
    approval = _required_experiment_file(directory, "approval.json")
    document = _read_experiment_object(manifest, "manifest.json")
    metadata = _read_experiment_object(_required_experiment_file(directory, "experiment.json"), "experiment.json")
    copies = {"manifest.json": manifest, "approval.json": approval}
    _verify_experiment_digests(metadata, copies, configuration_hash(document))
    return document


def _stored_experiment_manifest_for_update(directory: int) -> dict[str, JsonValue]:
    document = _stored_experiment_manifest(directory)
    tasks = document.get("tasks")
    if not isinstance(tasks, list):
        return document
    # Approved workflow keys name their entry or use it as a prefix. Archived catalogs may be gone.
    retired: set[str] = set()
    for task in tasks:
        if not isinstance(task, dict):
            continue
        task_id, workflow = task.get("task_id"), task.get("workflow")
        if (isinstance(task_id, str) and isinstance(workflow, str) and re.fullmatch(r"[a-z0-9-]+", workflow)
                and any(workflow == entry or workflow.startswith(f"{entry}-") for entry in RETIRED_WORKFLOW_ENTRIES)):
            retired.add(task_id)
    if retired:
        plan = _read_experiment_object(_required_experiment_file(directory, "plan.json"), "plan.json")
        _check_retired_plan(plan, retired)
    return document


def _family_experiment_layout(directory: int) -> Literal["no-experiment", "partial", "initialized"]:
    """Identify an experiment occupying the family directory using its bound inputs."""
    required = {"manifest.json", "approval.json", "experiment.json", "plan.json", "blinding.json"}
    entries = set(os.listdir(directory))
    # A family named ledger uses the same filename, so the file alone proves nothing.
    if not entries.intersection(required | {".lock"}):
        return "no-experiment"
    if not required <= entries or stat.S_IMODE(os.fstat(directory).st_mode) != 0o700:
        return "partial"
    try:
        manifest = _stored_experiment_manifest(directory)
        config = configuration_hash(manifest)
        approval = _read_experiment_object(_required_experiment_file(directory, "approval.json"), "approval.json")
        plan = _read_experiment_object(_required_experiment_file(directory, "plan.json"), "plan.json")
        blinding = _read_experiment_object(_required_experiment_file(directory, "blinding.json"), "blinding.json")
        variants = manifest.get("variants")
        if (approval.get("experiment_id") != manifest.get("experiment_id")
                or approval.get("config_sha256") != config or plan.get("config_sha256") != config
                or not isinstance(plan.get("units"), list) or not isinstance(variants, list)
                or any(not isinstance(variant, dict) or not isinstance(variant.get("variant_id"), str)
                       for variant in variants)):
            return "partial"
        identifiers = [cast(str, variant["variant_id"]) for variant in cast(list[dict[str, JsonValue]], variants)]
        expected_labels = {identifier: "V-" + _sha256(f"{config}:{identifier}")[:8] for identifier in identifiers}
        if blinding != expected_labels:
            return "partial"
        descriptor = _ledger_descriptor(directory, os.O_RDONLY)
        try:
            metadata = os.fstat(descriptor)
            if stat.S_IMODE(metadata.st_mode) != 0o600 or metadata.st_nlink != 1:
                return "partial"
        finally:
            os.close(descriptor)
    except (OSError, ValueError, RecursionError):
        return "partial"
    return "initialized"


@contextmanager
def _open_attempt(directory: int, key: str) -> Iterator[int]:
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        try:
            attempts = os.open("attempts", flags, dir_fd=directory)
            stack.callback(os.close, attempts)
            descriptor = os.open(key, flags, dir_fd=attempts)
            stack.callback(os.close, descriptor)
        except (FileNotFoundError, NotADirectoryError) as error:
            raise CaseInputError("attempt-missing", f"experiment does not contain attempt {key}") from error
        yield descriptor


def _attached_record(
    attempt: dict[str, JsonValue], usage: dict[str, JsonValue],
) -> dict[str, JsonValue]:
    original = attempt.get("usage")
    _validate_attempt_usage(original)
    previous = cast(dict[str, JsonValue], original)
    updated = {**usage, "cost_source": "attached", "calls": previous["calls"],
               "tokens": usage["tokens"] if usage["tokens"] is not None else dict.fromkeys(_TOKEN_COUNTS)}
    _validate_attempt_usage(updated)
    return {**attempt, "usage": updated}


def attach_usage(experiment: Path, key: str, path: Path, *, source: Path = SOURCE) -> dict[str, JsonValue]:
    """Journal an attachment and publish its usage on the selected attempt."""
    if not ATTEMPT_KEY.fullmatch(key):
        raise CaseInputError("invalid-attempt-key", "--attempt must be an attempt key from the experiment plan")
    with open_experiment(experiment, source=source) as directory, _open_attempt(directory, key) as attempt:
        document = _stored_experiment_manifest_for_update(directory)
        record = _read_experiment_object(_required_experiment_file(attempt, "attempt.json"), "attempt.json")
        unit_id = record.get("unit_id")
        if not isinstance(unit_id, str) or record.get("attempt_key") != key or record.get("experiment_id") != document.get("experiment_id"):
            raise CaseInputError("invalid-attempt", f"attempt identity does not match its directory or experiment: {key}")
        usage = _read_evidence_document(path, _ATTACHED_USAGE, "invalid-usage")
        updated = _attached_record(record, usage)
        events = read_ledger(directory)
        latest = next((entry["details"] for entry in reversed(events)
                       if entry["event"] == "usage-attached" and entry["attempt_key"] == key), None)
        # The receipt is durable first, so replaying a failed record update cannot append it twice.
        if latest != usage:
            append_ledger(directory, event="usage-attached", unit_id=unit_id, attempt_key=key, details=usage)
        elif updated != record:
            # A failed ledger sync can leave a complete receipt visible to this retry.
            with os.fdopen(_ledger_descriptor(directory, os.O_RDWR), "r+b") as ledger:
                os.fsync(ledger.fileno())
        if updated != record:
            _publish_experiment_file(attempt, "attempt.json", canonical_json(updated), replace=True)
        os.fsync(attempt)
    return {"schema_version": 1, "attempt_key": key, "cost_source": "attached"}
