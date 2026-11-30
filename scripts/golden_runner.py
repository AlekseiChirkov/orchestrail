"""Check approved golden experiment inputs and produce a read-only unit plan."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from golden_cases import (
    _LOG_ENV_NAMES, EnvironmentUnavailable, JsonValue, WorkspaceLocationError, load_case, run_command,
)
from golden_manifest import (
    _open_file, _resolved_instruction, XDG_PREFIX, ManifestError, ManifestValidation, claude_declaration,
    configuration_hash, current_case_digests, instructions_digest, source_revision,
)


class PreflightError(Exception):
    """Pinned experiment input differs from the current environment."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


def _check_source_tree(source: Path) -> None:
    try:
        prefix = run_command(["git", "rev-parse", "--show-prefix"], cwd=source)
        if prefix.returncode or prefix.stdout != "\n":
            raise PreflightError("source-revision", "source_revision requires the root of a Git checkout")
        # Git status may otherwise refresh the index or invoke a configured filesystem monitor.
        status = run_command([
            "git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.quotePath=true",
            "-c", "core.filemode=true", "-c", "status.submoduleSummary=false", "status",
            "--porcelain=v1", "--untracked-files=no", "--ignore-submodules=none",
        ], cwd=source)
    except FileNotFoundError as error:
        raise EnvironmentUnavailable("Git is required to check the tracked source tree") from error
    except OSError as error:
        raise PreflightError("source-tree", f"cannot check the tracked source tree: {error}") from error
    if status.returncode:
        raise PreflightError("source-tree", f"cannot check the tracked source tree: {status.stderr.strip()}")
    if status.stdout:
        raise PreflightError("source-dirty", "the tracked source tree is dirty")


def _check_pins(
    validation: ManifestValidation, source: Path, declaration: dict[str, JsonValue],
) -> dict[str, JsonValue]:
    document = validation.document
    pins = cast(dict[str, JsonValue], document["sources"])
    revision = source_revision(source)
    if revision != pins["source_revision"]:
        raise PreflightError("source-revision", "sources.source_revision differs from the checkout HEAD")
    _check_source_tree(source)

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
    validation: ManifestValidation, declaration: dict[str, JsonValue], tasks: list[dict[str, JsonValue]],
    variants: list[dict[str, JsonValue]],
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
            argv = _adapter_arguments(declaration, variant, prompt, cap) if executable else None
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


def preflight_plan(
    validation: ManifestValidation, *, source: Path, manifest: Path, artifact_root: Path | None,
    case: str | None, workflow: str | None,
) -> dict[str, JsonValue]:
    """Check the authorized inputs, then return the preflight results and exact unit plan."""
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
    try:
        declaration = claude_declaration(validation, source)
        pins = _check_pins(validation, source, declaration)
    except ManifestError as error:
        raise PreflightError(error.reason, str(error)) from error
    _check_models(variants, declaration)

    data = cast(dict[str, JsonValue], document["data"])
    if artifact_root is None:
        configured = cast(str | None, data["artifact_root"])
        artifact_root = manifest.absolute().parent / configured if configured is not None else source / "output" / "golden"
    locations = _check_locations(source, artifact_root, list(validation.case_roots.values()), os.environ)
    dependencies = _check_dependencies(declaration, os.environ)
    return {
        "preflight": {**pins, **locations, **dependencies, "tracked_tree": "clean"},
        "plan": _plan(validation, declaration, tasks, variants),
    }
