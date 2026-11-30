"""Open golden experiments, maintain their ledger, and preflight unit plans."""

from __future__ import annotations

import fcntl
import hashlib
import os
import re
import shutil
import stat
import subprocess
from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager, nullcontext
from datetime import date, datetime, timezone
from pathlib import Path
from typing import BinaryIO, cast
from uuid import uuid4

from golden_cases import (
    _LOG_ENV_NAMES, _git_environment, CaseInputError, EnvironmentUnavailable, JsonValue, WorkspaceLocationError,
    canonical_json, load_case, loads_json,
)
from golden_manifest import (
    _open_file, _resolved_instruction, SOURCE, XDG_PREFIX, AuthorizationError, ManifestError, ManifestValidation,
    RunAuthorization, claude_declaration, configuration_hash, current_case_digests, instructions_digest, source_revision,
)

LEDGER_NAME = "ledger.jsonl"
LEDGER_EVENTS = frozenset({
    "reserved", "launched", "finished", "refused", "resumed", "evaluation-recorded",
    "dispute-opened", "dispute-resolved", "exclusion-recorded", "usage-attached",
})
LEDGER_FIELDS = {"seq", "ts", "event", "unit_id", "attempt_key", "details"}
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")


class PreflightError(Exception):
    """Pinned experiment input differs from the current environment."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class ExperimentBusy(Exception):
    """The experiment lock is held by another process."""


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
    try:
        directory = os.open(destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError as error:
        if not create:
            raise CaseInputError("experiment-missing", f"experiment directory does not exist: {experiment}") from error
        _make_private_directories(destination)
        directory = os.open(destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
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


def _experiment_file(directory: int, name: str) -> bytes | None:
    try:
        fd = _regular_descriptor(name, os.O_RDONLY, directory=directory)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        return stream.read()


def _publish_experiment_file(directory: int, name: str, contents: bytes) -> None:
    # An empty ledger needs no staging. A crash can safely leave the empty file.
    staged = f".{name}.{uuid4().hex}" if contents else name
    fd = _regular_descriptor(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, directory=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        if staged != name:
            os.link(staged, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
    finally:
        if staged != name:
            os.unlink(staged, dir_fd=directory)


def _experiment_inputs(authorization: RunAuthorization) -> dict[str, bytes]:
    return {"manifest.json": authorization.manifest.original_bytes, "approval.json": authorization.approval_bytes}


def _read_experiment_object(contents: bytes, name: str) -> dict[str, JsonValue]:
    try:
        record = loads_json(contents.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise CaseInputError("invalid-experiment", f"invalid experiment file {name}: {error}") from error
    if not isinstance(record, dict):
        raise CaseInputError("invalid-experiment", f"expected a JSON object in experiment file {name}")
    return record


def _experiment_is_initialized(directory: int, authorization: RunAuthorization) -> bool:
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
    config = configuration_hash(authorization.manifest.document)
    if (
        record.get("manifest_sha256") != hashlib.sha256(inputs["manifest.json"]).hexdigest()
        or record.get("approval_sha256") != hashlib.sha256(inputs["approval.json"]).hexdigest()
        or record.get("config_sha256") != config
    ):
        raise CaseInputError("invalid-experiment", "stored experiment input digests do not match its input copies")
    for name in ("plan.json", "blinding.json"):
        contents = _experiment_file(directory, name)
        if contents is None:
            raise OSError(f"an initialized experiment directory is missing {name}")
        _read_experiment_object(contents, name)
    if any(record["event"] == "launched" for record in read_ledger(directory)):
        raise CaseInputError("experiment-exists", "experiment-exists: the experiment has already launched an attempt")
    return True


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
    }
    labels = {
        cast(str, variant["variant_id"]): "V-" + _sha256(f"{config}:{variant['variant_id']}")[:8]
        for variant in cast(list[dict[str, JsonValue]], document["variants"])
    }
    files = {**inputs, "plan.json": canonical_json(plan), "blinding.json": canonical_json(labels), LEDGER_NAME: b""}
    for name, contents in files.items():
        stored = _experiment_file(directory, name)
        if stored is None:
            _publish_experiment_file(directory, name, contents)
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
    source: Path, artifact_root: Path, case_paths: list[Path], environment: Mapping[str, str],
) -> dict[str, JsonValue]:
    try:
        temporary = _temporary_parent(environment)
        artifacts = artifact_root.resolve()
        reserved = [source.resolve(), artifacts, *_registered_roots(environment)]
        for case in case_paths:
            reserved.extend((case.parent.resolve(), case.resolve()))
    except WorkspaceLocationError:
        raise
    except (OSError, RuntimeError, ValueError) as error:
        raise WorkspaceLocationError(f"cannot verify workspace locations or read the project registry: {error}") from error
    for root in reserved:
        if temporary.is_relative_to(root):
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


def _check_dependencies(declaration: dict[str, JsonValue], environment: Mapping[str, str]) -> dict[str, JsonValue]:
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
    return {"adapter_version": actual, "pytest": "available"}


def _adapter_arguments(
    declaration: dict[str, JsonValue], variant: dict[str, JsonValue], prompt: str, cap: str,
) -> list[str]:
    roles = cast(dict[str, dict[str, JsonValue]], variant["roles"])
    executor = cast(dict[str, str], roles["orchestrator"])
    values = {
        "{prompt}": prompt, "{model}": executor["model"], "{permission_mode}": cast(str, variant["permission_mode"]),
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


def _plan(
    validation: ManifestValidation, tasks: list[dict[str, JsonValue]], variants: list[dict[str, JsonValue]],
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
        case = load_case(validation.case_roots[task_id])
        workflow = cast(str, task["workflow"])
        workflows = cast(dict[str, dict[str, JsonValue]], case["workflows"])
        prompt = cast(str, workflows[workflow]["prompt"])
        for variant in variants:
            variant_id = variant["variant_id"]
            executable = variant["availability"] == "executable"
            argv = None
            if executable:
                adapter = cast(str, variant["adapter"])
                argv = _adapter_arguments(validation.adapters[adapter], variant, prompt, cap)
            for repetition in range(1, repetitions + 1):
                unit_id = f"{task_id}.{variant_id}.r{repetition}"
                units.append({
                    "unit_id": unit_id, "task_id": task_id, "variant_id": variant_id, "repetition": repetition,
                    "case": task["case"], "workflow": workflow, "split": task["split"],
                    "case_digest": task["case_digest"], "source_revision": sources["source_revision"],
                    "source": "live" if executable else "recorded", "argv": argv,
                    "attempt_no": 1, "attempt_key": "a-" + _sha256(f"{digest}:{unit_id}:1")[:16],
                })
    if order["method"] == "seeded-hash":
        seed = order["seed"]
        units.sort(key=lambda unit: _sha256(f"{seed}:{unit['task_id']}:{unit['variant_id']}:{unit['repetition']}"))
    return {"config_sha256": digest, "units": cast(list[JsonValue], units)}


def _check_run_inputs(
    validation: ManifestValidation, declaration: dict[str, JsonValue], variants: list[dict[str, JsonValue]],
    *, source: Path, artifact_root: Path,
) -> dict[str, JsonValue]:
    try:
        pins = _check_pins(validation, source, declaration)
    except ManifestError as error:
        raise PreflightError(error.reason, str(error)) from error
    _check_models(variants, declaration)
    locations = _check_locations(source, artifact_root, list(validation.case_roots.values()), os.environ)
    return {**pins, **locations, "tracked_tree": "clean"}


def prepare_run(
    authorization: RunAuthorization, *, source: Path, manifest: Path, artifact_root: Path | None,
    case: str | None, workflow: str | None, write_experiment: bool,
) -> dict[str, JsonValue]:
    """Prepare the authorized experiment and check its inputs without launching an attempt."""
    validation = authorization.manifest
    document = validation.document
    manifest_tasks = cast(list[dict[str, JsonValue]], document["tasks"])
    tasks = [
        task for task in manifest_tasks
        if (case is None or case == task["case"]) and (workflow is None or workflow == task["workflow"])
    ]
    if not tasks and (case is not None or workflow is not None):
        raise ValueError("no manifest task matches the requested case and workflow")
    variants = [
        variant for variant in cast(list[dict[str, JsonValue]], document["variants"])
        if variant["availability"] in ("executable", "recorded")
    ]
    if artifact_root is None:
        data = cast(dict[str, JsonValue], document["data"])
        configured = cast(str | None, data["artifact_root"])
        artifact_root = manifest.absolute().parent / configured if configured is not None else source / "output" / "golden"
    experiment = artifact_root / cast(str, document["experiment_id"])
    context = open_experiment(experiment, create=True, source=source) if write_experiment else nullcontext(None)
    with context as directory:
        plan = None
        if directory is not None and not _experiment_is_initialized(directory, authorization):
            plan = _plan(validation, tasks, variants)
            _initialize_experiment(directory, authorization, plan)
        try:
            declaration = claude_declaration(validation, source)
        except ManifestError as error:
            raise PreflightError(error.reason, str(error)) from error
        checked = _check_run_inputs(validation, declaration, variants, source=source, artifact_root=artifact_root)
        dependencies = _check_dependencies(declaration, os.environ)
        return {
            "preflight": {**checked, **dependencies},
            "plan": _plan(validation, tasks, variants) if plan is None else plan,
        }
