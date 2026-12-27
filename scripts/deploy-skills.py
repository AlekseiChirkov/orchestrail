#!/usr/bin/env python3
"""Deploy harness skills and instructions with ownership records and crash recovery."""

import argparse
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Literal


_NAME_STEM = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_PATH_SEGMENTS = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*")
_NAME_MAP_PATH = re.compile(r"(?:rules|workflows|templates|harness|docs)(?:/[A-Za-z0-9_.-]+)+")
_SKILL_SOURCE_PREFIXES = {
    "workflows": "", "rules": "rule-", "principles": "principle-", "rules/reference": "ref-",
}
_SHA256 = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"[0-9a-f]{40}")
_ACTIVE_PHASE_LINE = re.compile(r"- (discovery|execution|validation): in-progress[ \t]*")
_REQUIRED_ADAPTER_KEYS = frozenset({"skills_dir", "always_on_path"})
_PROJECT_LINK_KEY = "project_skills_link_dir"
_ADAPTER_KEYS = _REQUIRED_ADAPTER_KEYS | {_PROJECT_LINK_KEY}
_MANIFEST_KEYS = frozenset({
    "schema_version", "harness", "install_id", "skills_dir", "skills_dir_resolved",
    "always_on_path", "source_revision", "objects",
})
_OBJECT_KEYS = frozenset({"kind", "name", "path", "sha256"})
_JOURNAL_KEYS = frozenset({"schema_version", "entries"})
_JOURNAL_ENTRY_KEYS = frozenset({"path", "old_sha256", "new_sha256"})
_TEMPORARY_SUFFIX = ".orchestrail-tmp"
_JOURNAL_NAME = "journal.json"
_LOCK_NAME = "deploy.lock"
_REGISTRY_PATH = Path("orchestrail/projects")
_LEGACY_PROJECT_DIRS = frozenset({".windsurf", ".devin"})
_RETIRED_SKILL_NAMES = frozenset(Path(__file__).with_name("retired-workflows.txt").read_text(encoding="utf-8").splitlines())
_DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_NO_NATIVE_HOOK = '{"reason":"no-native-adapter","status":"unavailable"}'
_NAVIGATION_DECLARATION = b"codegraph-helper: {{selected-source}}"
_NAVIGATION_FILES = (
    "scripts/codegraph-navigation.py", "scripts/codegraph_cache.py", "scripts/codegraph_provider.py",
    "scripts/codegraph_release.py", "scripts/codegraph_scope.py", "scripts/atomic_filesystem.py",
    "scripts/delivery_locks.py", "scripts/delivery_state.py", "scripts/delivery_workspace.py",
    "scripts/finalization_support.py", "rules/contract-codegraph-navigation.md",
)
_OWNERSHIP_RESOLUTION = (
    "changed since the last deployment; save your changes elsewhere, then delete the "
    "file or restore its deployed bytes, and rerun"
)


class _DeploymentError(Exception):
    exit_status: int = 1

    def __init__(self, code: str, detail: str, *, path: Path | None = None) -> None:
        self.code = code
        location = f" {path}" if path is not None else ""
        super().__init__(f"ERROR {code}{location}: {detail}")


@dataclass(frozen=True)
class _Adapter:
    directory: Path
    skills_dir: Path
    skills_dir_resolved: Path
    always_on_path: Path
    always_on_resolved: Path
    project_skills_link_dir: Path | None

    @property
    def name(self) -> str:
        return self.directory.name

    @property
    def install_id(self) -> str:
        identity = f"{self.name}\n{self.skills_dir_resolved}"
        return _digest(identity.encode("utf-8", errors="surrogateescape"))


@dataclass(frozen=True)
class _Manifest:
    contents: bytes
    objects: dict[Path, str]


@dataclass(frozen=True)
class _Action:
    kind: Literal["create", "replace", "adopt", "remove"]
    path: Path
    old_sha256: str | None
    new_sha256: str | None
    new_contents: bytes | None


@dataclass(frozen=True)
class _JournalEntry:
    old_sha256: str | None
    new_sha256: str | None

    def owns(self, sha256: str) -> bool:
        return sha256 in (self.old_sha256, self.new_sha256)


@dataclass(frozen=True)
class _Journal:
    entries: dict[Path, _JournalEntry]
    sha256: str | None


@dataclass(frozen=True)
class _DeploymentPaths:
    manifest_dir: Path
    lock: Path
    reserved: tuple[Path, ...]
    legacy: set[Path]
    registry: Path
    registry_addresses: set[Path]


@dataclass(frozen=True)
class _Plan:
    actions: tuple[_Action, ...]
    manifests: dict[Path, bytes]
    notices: tuple[str, ...]
    previous_manifests: dict[Path, str | None]
    adapters: list[_Adapter]
    journal: _Journal
    leftovers: tuple[Path, ...]
    obsolete_retired_names: frozenset[str]


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _mode(path: Path, error_code: str) -> int | None:
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None
    except OSError as error:
        raise _DeploymentError(error_code, f"cannot inspect {path}: {error.strerror}") from error


def _read_optional_file(path: Path, error_code: str) -> bytes | None:
    mode = _mode(path, error_code)
    if mode is None:
        return None
    if not stat.S_ISREG(mode):
        raise _DeploymentError(error_code, f"{path} must be a regular file")
    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(path, flags), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise _DeploymentError(error_code, f"{path} must be a regular file")
            return stream.read()
    except OSError as error:
        raise _DeploymentError(error_code, f"cannot read {path}: {error.strerror}") from error


def _read_source_file(path: Path, error_code: str) -> bytes:
    data = _read_optional_file(path, error_code)
    if data is None:
        raise _DeploymentError(error_code, f"missing file {path}")
    return data


@contextmanager
def _managed_directory(path: Path, *, create: bool = False) -> Iterator[int]:
    """Walk an absolute path without following links and anchor operations to the open directory."""
    descriptor = os.open(path.anchor, _DIRECTORY_FLAGS)
    try:
        for part in path.parts[1:]:
            try:
                child = os.open(part, _DIRECTORY_FLAGS, dir_fd=descriptor)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, dir_fd=descriptor)
                except FileExistsError:
                    pass
                os.fsync(descriptor)
                child = os.open(part, _DIRECTORY_FLAGS, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        yield descriptor
    finally:
        os.close(descriptor)


def _read_at(directory: int, name: str) -> tuple[bytes | None, os.stat_result | None]:
    try:
        info = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode):
            raise OSError(errno.EINVAL, "expected a regular file", name)
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(name, flags, dir_fd=directory), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode):
                raise OSError(errno.EINVAL, "expected a regular file", name)
            return stream.read(), opened
    except FileNotFoundError:
        return None, None


def _check_entry_spelling(directory: int, path: Path, *, required: bool = False) -> None:
    names = os.listdir(directory)
    if path.name in names:
        return
    for name in sorted(names):
        if name.casefold() == path.name.casefold():
            raise _DeploymentError(
                "ownership-conflict", f"found a case-distinct entry at {path.with_name(name)}", path=path,
            )
    if not required:
        try:
            os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return
    raise _DeploymentError("ownership-conflict", "no entry has the recorded spelling", path=path)


def _is_retired_skill(path: Path) -> bool:
    return path.name == "SKILL.md" and path.parent.name in _RETIRED_SKILL_NAMES


def _read_managed_file(path: Path, error_code: str, *, exact_skill_path: bool = False) -> bytes | None:
    try:
        with ExitStack() as stack:
            if exact_skill_path:
                root = stack.enter_context(_managed_directory(path.parent.parent))
                _check_entry_spelling(root, path.parent)
            directory = stack.enter_context(_managed_directory(path.parent))
            if exact_skill_path:
                _check_entry_spelling(directory, path)
            contents, _ = _read_at(directory, path.name)
            return contents
    except FileNotFoundError:
        return None
    except OSError as error:
        raise _DeploymentError(error_code, f"cannot read {path}: {error.strerror}") from error


def _require_directory(path: Path, error_code: str = "unsafe-target") -> None:
    mode = _mode(path, error_code)
    if mode is not None and not stat.S_ISDIR(mode):
        raise _DeploymentError(error_code, f"{path} must be a directory")


def _require_parent_tree(path: Path, error_code: str = "unsafe-target") -> None:
    # Check the first existing component that could obstruct an otherwise absent target.
    for directory in reversed(path.parents):
        _require_directory(directory, error_code)
    _require_directory(path, error_code)


def _valid_relative_path(value: str) -> bool:
    return bool(_PATH_SEGMENTS.fullmatch(value)) and not {".", ".."}.intersection(value.split("/"))


def _read_adapter(directory: Path, home: Path, resolved_home: Path) -> _Adapter:
    path = directory / "deploy.env"
    data = _read_source_file(path, "deploy-env-invalid")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        line = data.count(b"\n", 0, error.start) + 1
        raise _DeploymentError("deploy-env-invalid", f"{path}:{line}: expected UTF-8") from error

    entries: dict[str, Path] = {}
    for number, line in enumerate(text.split("\n"), 1):
        if "\r" in line or "\x00" in line:
            raise _DeploymentError("deploy-env-invalid", f"{path}:{number}: invalid character")
        if not line or line.startswith("#"):
            continue
        key, equals, value = line.partition("=")
        required = key in _REQUIRED_ADAPTER_KEYS
        relative = value.removeprefix("$HOME/") if required else value
        if (not equals or key not in _ADAPTER_KEYS or key in entries
                or (required and not value.startswith("$HOME/")) or not _valid_relative_path(relative)):
            raise _DeploymentError("deploy-env-invalid", f"{path}:{number}: invalid adapter assignment")
        entries[key] = home / relative if required else Path(relative)

    missing = _REQUIRED_ADAPTER_KEYS - entries.keys()
    if missing:
        raise _DeploymentError("deploy-env-invalid", f"{path}: missing {', '.join(sorted(missing))}")
    skills_dir = entries["skills_dir"]
    always_on_path = entries["always_on_path"]
    return _Adapter(directory, skills_dir, Path(os.path.realpath(skills_dir)),
                    always_on_path, resolved_home / always_on_path.relative_to(home),
                    entries.get(_PROJECT_LINK_KEY))


def _load_adapters(source: Path, home: Path) -> list[_Adapter]:
    harness_dir = source / "harness"
    try:
        directories = sorted(harness_dir.iterdir())
    except OSError as error:
        raise _DeploymentError(
            "adapter-incomplete", f"cannot read {harness_dir}: {error.strerror}",
        ) from error

    resolved_home = Path(os.path.realpath(home))
    adapters = []
    for directory in directories:
        if not _NAME_STEM.fullmatch(directory.name):
            continue
        mode = _mode(directory, "adapter-incomplete")
        if mode is None or not stat.S_ISDIR(mode):
            continue
        files = {name: _mode(directory / name, "adapter-incomplete")
                 for name in ("deploy.env", "capabilities.md", "always-on.md")}
        if files["deploy.env"] is None and files["capabilities.md"] is None:
            continue
        for name, mode in files.items():
            if mode is None or not stat.S_ISREG(mode):
                raise _DeploymentError("adapter-incomplete", f"{directory / name} must be a regular file")
        adapters.append(_read_adapter(directory, home, resolved_home))
    return adapters


def _overlap(first: Path, second: Path) -> bool:
    return first.is_relative_to(second) or second.is_relative_to(first)


def _temporary_name(name: str) -> str:
    return f".{name}{_TEMPORARY_SUFFIX}"


def _temporary_path(target: Path) -> Path:
    return target.with_name(_temporary_name(target.name))


def _is_temporary_name(name: str) -> bool:
    return (name.startswith(".") and name.endswith(_TEMPORARY_SUFFIX)
            and len(name) > len(_TEMPORARY_SUFFIX) + 1)


def _path_addresses(path: Path) -> set[Path]:
    return {
        Path(os.path.abspath(path)),
        Path(os.path.realpath(path.parent)) / path.name,
        Path(os.path.realpath(path)),
    }


def _registry_addresses(registry: Path) -> set[Path]:
    registration_lock = registry.with_name(registry.name + ".lock")
    return _path_addresses(registry) | _path_addresses(registration_lock)


def _state_paths(home: Path, config: Path) -> _DeploymentPaths:
    legacy_paths = _path_addresses(home / ".codeium")
    registry = config / _REGISTRY_PATH
    registry_addresses = _registry_addresses(registry)
    manifest_subdirectory = Path("orchestrail/deploy")
    manifest_dir = Path(os.path.realpath(config)) / manifest_subdirectory
    declared_manifest_dir = Path(os.path.abspath(config)) / manifest_subdirectory
    lock = manifest_dir.parent / _LOCK_NAME
    state_paths = (manifest_dir, declared_manifest_dir, lock, declared_manifest_dir.parent / _LOCK_NAME)
    if any(_overlap(path, legacy) for path in state_paths for legacy in legacy_paths):
        raise _DeploymentError("adapter-conflict", f"deployment state overlaps legacy paths: {manifest_dir}")
    if any(_overlap(path, address) for path in state_paths for address in registry_addresses):
        raise _DeploymentError("adapter-conflict", f"deployment state overlaps registry paths at {registry.parent}")
    _require_parent_tree(manifest_dir, "manifest-invalid")
    return _DeploymentPaths(
        manifest_dir, lock, (*state_paths, *registry_addresses), legacy_paths, registry, registry_addresses,
    )


def _validate_targets(adapters: list[_Adapter], state: _DeploymentPaths) -> None:
    if any(f"{adapter.name}.json" == _JOURNAL_NAME for adapter in adapters):
        journal = state.manifest_dir / _JOURNAL_NAME
        raise _DeploymentError("adapter-conflict", f"a manifest would occupy {journal}")

    roots: list[Path] = []
    # Use physical paths for overlap checks while retaining the adapter's expanded path in the manifest.
    always_on_files: list[Path] = []
    always_on_addresses = {
        path
        for adapter in adapters
        for path in (
            Path(os.path.abspath(adapter.always_on_path)), adapter.always_on_resolved,
            Path(os.path.realpath(adapter.always_on_resolved.parent)) / adapter.always_on_resolved.name,
        )
    }
    always_on_temporaries = {_temporary_path(path) for path in always_on_addresses}
    reserved_addresses = always_on_addresses | set(state.reserved) | state.legacy
    if any(_overlap(temporary, reserved) for temporary in always_on_temporaries
           for reserved in reserved_addresses):
        raise _DeploymentError("adapter-conflict", "an always-on temporary overlaps a reserved deployment path")
    for adapter in adapters:
        skills = adapter.skills_dir_resolved
        skill_paths = (
            Path(os.path.abspath(adapter.skills_dir)), skills,
            Path(os.path.realpath(adapter.skills_dir.parent)) / adapter.skills_dir.name,
        )
        if any(_overlap(root, temporary) for root in skill_paths for temporary in always_on_temporaries):
            raise _DeploymentError(
                "adapter-conflict", f"skill root for {adapter.name} overlaps an always-on temporary path",
            )
        always_on = adapter.always_on_resolved
        resolved_always_on = Path(os.path.realpath(always_on.parent)) / always_on.name
        locations = (
            Path(os.path.abspath(adapter.skills_dir)), skills,
            Path(os.path.abspath(adapter.always_on_path)), always_on, resolved_always_on,
        )
        if any(_overlap(path, legacy) for path in locations for legacy in state.legacy):
            raise _DeploymentError(
                "adapter-conflict", f"deployment paths overlap legacy paths for {adapter.name}",
            )
        if any(_overlap(path, reserved) for path in locations for reserved in state.reserved):
            raise _DeploymentError(
                "adapter-conflict", f"deployment paths overlap state files for {adapter.name}",
            )
        if _is_temporary_name(always_on.name):
            raise _DeploymentError("adapter-conflict", f"reserved temporary filename: {always_on}")
        if (any(_overlap(skills, root) or _overlap(always_on, root) for root in roots)
                or _overlap(skills, always_on)
                or any(_overlap(skills, path) or _overlap(always_on, path) for path in always_on_files)):
            raise _DeploymentError("adapter-conflict", f"conflicting deployment paths for {adapter.name}")
        _require_parent_tree(skills)
        _require_parent_tree(always_on.parent)
        roots.append(skills)
        always_on_files.append(always_on)


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def _valid_absolute_path(value: object) -> bool:
    return isinstance(value, str) and "\x00" not in value and os.path.isabs(value)


def _valid_skill_name(value: object) -> bool:
    return (isinstance(value, str) and bool(value) and value not in {".", ".."}
            and not any(character in value for character in "/\x00\r\n"))


def _load_leftover_names(source: Path) -> set[str]:
    path = source / "docs/name-map.json"
    contents = _read_optional_file(path, "name-map-invalid")
    if contents is None:
        return set()
    try:
        data = json.loads(contents.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except (ValueError, RecursionError) as error:
        raise _DeploymentError("name-map-invalid", f"{path}: invalid JSON ({error})") from error
    if (not isinstance(data, dict) or data.keys() != {"schema_version", "rows"}
            or type(data["schema_version"]) is not int or data["schema_version"] != 1
            or not isinstance(data["rows"], list)):
        raise _DeploymentError("name-map-invalid", f"{path}: invalid name map fields")

    names: set[str] = set()
    old_names: set[str] = set()
    targets: set[str] = set()
    previous: tuple[str, str] | None = None
    for index, row in enumerate(data["rows"], 1):
        if not isinstance(row, dict) or row.keys() != {"kind", "old", "new"}:
            raise _DeploymentError("name-map-invalid", f"{path}: invalid fields in row {index}")
        kind, old, new = row["kind"], row["old"], row["new"]
        if (kind not in ("rule", "workflow", "file") or not isinstance(new, list)
                or not new or (kind != "rule" and len(new) != 1)):
            raise _DeploymentError("name-map-invalid", f"{path}: invalid kind or target count in row {index}")
        pattern = _NAME_MAP_PATH if kind == "file" else _NAME_STEM
        if any(not isinstance(value, str) or not pattern.fullmatch(value)
               or {".", ".."}.intersection(value.split("/")) for value in (old, *new)):
            raise _DeploymentError("name-map-invalid", f"{path}: invalid name or path in row {index}")
        identity = (kind, old)
        if previous is not None and previous >= identity:
            raise _DeploymentError("name-map-invalid", f"{path}: repeated or unsorted row {index}")
        if len(set(new)) != len(new) or targets.intersection(new):
            raise _DeploymentError("name-map-invalid", f"{path}: repeated target in row {index}")
        previous = identity
        old_names.add(old)
        targets.update(new)

        if kind != "file":
            names.add(_SKILL_SOURCE_PREFIXES[f"{kind}s"] + old)
            continue
        directory, _, filename = old.partition("/")
        # Only files that deployed as top-level Markdown skill sources have former installed names.
        if directory in _SKILL_SOURCE_PREFIXES and "/" not in filename and filename.endswith(".md"):
            names.add(_SKILL_SOURCE_PREFIXES[directory] + Path(filename).stem)

    if old_names.intersection(targets):
        raise _DeploymentError("name-map-invalid", f"{path}: a target is also an old name")
    return names


def _read_manifest(path: Path, adapter: _Adapter) -> _Manifest | None:
    contents = _read_managed_file(path, "manifest-invalid")
    if contents is None:
        return None
    try:
        data = json.loads(contents.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except (ValueError, RecursionError) as error:
        raise _DeploymentError("manifest-invalid", f"{path}: invalid JSON ({error})") from error

    if (not isinstance(data, dict) or data.keys() != _MANIFEST_KEYS
            or type(data["schema_version"]) is not int or data["schema_version"] != 1
            or data["harness"] != adapter.name
            or not isinstance(data["install_id"], str) or not _SHA256.fullmatch(data["install_id"])
            or not all(_valid_absolute_path(data[key]) for key in (
                "skills_dir", "skills_dir_resolved", "always_on_path"))
            or not isinstance(data["objects"], list)):
        raise _DeploymentError("manifest-invalid", f"{path}: invalid manifest fields")
    revision = data["source_revision"]
    if revision is not None and (not isinstance(revision, str) or not _REVISION.fullmatch(revision)):
        raise _DeploymentError("manifest-invalid", f"{path}: invalid source revision")
    if (data["skills_dir_resolved"] != str(adapter.skills_dir_resolved)
            or data["install_id"] != adapter.install_id):
        raise _DeploymentError("target-moved", f"{path}: installation target differs from the manifest")
    if data["always_on_path"] != str(adapter.always_on_path):
        raise _DeploymentError("manifest-invalid", f"{path}: always-on path differs from the adapter")

    objects: dict[Path, str] = {}
    names: set[str | None] = set()
    previous = ""
    for item in data["objects"]:
        if (not isinstance(item, dict) or item.keys() != _OBJECT_KEYS
                or not _valid_absolute_path(item["path"])
                or not isinstance(item["sha256"], str) or not _SHA256.fullmatch(item["sha256"])):
            raise _DeploymentError("manifest-invalid", f"{path}: invalid object fields")
        name = item["name"]
        if item["kind"] == "always-on" and name is None:
            expected = adapter.always_on_path
        elif item["kind"] == "skill" and _valid_skill_name(name):
            root = adapter.skills_dir_resolved
            if not Path(os.path.abspath(item["path"])).is_relative_to(root):
                raise _DeploymentError("unsafe-target", f"{item['path']} is outside {root}")
            expected = root / name / "SKILL.md"
        else:
            raise _DeploymentError("manifest-invalid", f"{path}: invalid object identity")
        identity = name.casefold() if name is not None else None
        if item["path"] != str(expected) or item["path"] <= previous or identity in names:
            raise _DeploymentError("manifest-invalid", f"{path}: invalid, repeated or unsorted object path")
        previous = item["path"]
        names.add(identity)
        objects[expected] = item["sha256"]
    return _Manifest(contents, objects)


def _skill_paths(source: Path) -> dict[str, Path]:
    skills: dict[str, Path] = {}
    names: set[str] = set()
    for directory, prefix in _SKILL_SOURCE_PREFIXES.items():
        source_dir = source / directory
        if directory == "rules/reference" and _mode(source_dir, "unsafe-target") is None:
            continue
        try:
            paths = sorted(source_dir.iterdir())
        except OSError as error:
            raise _DeploymentError(
                "unsafe-target", f"cannot read skill sources in {source_dir}: {error.strerror}",
            ) from error
        for path in paths:
            if not path.name.endswith(".md"):
                continue
            mode = _mode(path, "unsafe-target")
            if mode is not None and stat.S_ISDIR(mode):
                continue
            name = prefix + path.stem
            if not _valid_skill_name(name) or name.casefold() in names:
                raise _DeploymentError(
                    "name-collision", f"invalid or repeated installed name {name!r} at {path}",
                )
            names.add(name.casefold())
            skills[name] = path
    return skills


def _load_skill_sources(source: Path) -> dict[str, bytes]:
    return {name: _read_source_file(path, "unsafe-target") for name, path in _skill_paths(source).items()}


def deployment_set(source: Path, force: bool, *, uninstall: bool = False, stage: bool = False) -> dict:
    """Shared read-only adapter discovery for the CLI and the installer."""
    home, config = _deployment_home()
    state = _state_paths(home, config)
    adapters = _load_adapters(source, home)
    _validate_targets(adapters, state)
    paths = {} if uninstall else _skill_paths(source)
    skills = [{"name": name, "source": str(path.relative_to(source))}
              for name, path in sorted(paths.items())]
    leftovers = [] if uninstall else sorted((_load_leftover_names(source) | _RETIRED_SKILL_NAMES) - paths.keys())
    active = {} if force or stage else _active_tasks(_read_project_registry(state.registry))
    return {
        "schema_version": 1,
        "active": [{"root": str(root), "task": str(task)} for root, task in sorted(active.items())],
        "harnesses": [{
            "name": a.name, "skills_dir": str(a.skills_dir), "skills_dir_resolved": str(a.skills_dir_resolved),
            "always_on_path": str(a.always_on_path), "always_on_resolved": str(a.always_on_resolved),
            "has_hooks": (a.directory / "hooks.json").is_file(), "skills": skills,
            "leftover_candidates": [str(a.skills_dir_resolved / n) for n in leftovers
                                    if (a.skills_dir_resolved / n).is_dir()],
        } for a in adapters],
    }


def project_pass(source: Path, force: bool) -> None:
    home, config = _deployment_home()
    state = _state_paths(home, config)
    adapters = _load_adapters(source, home)
    _validate_targets(adapters, state)
    with _deployment_lock(state.lock):
        projects = _read_project_registry(state.registry)
        _refresh_projects(source, projects, adapters, state,
                          skip_active=set() if force else set(_active_tasks(projects)))


def _bound_adapter_body(adapter: _Adapter) -> bytes:
    body = _read_source_file(adapter.directory / "always-on.md", "adapter-incomplete")
    declarations = [line for line in body.splitlines() if line.startswith(b"codegraph-helper:")]
    if not declarations and b"rule-contract-codegraph-navigation" not in body:
        return body
    if declarations != [_NAVIGATION_DECLARATION]:
        raise _DeploymentError("adapter-incomplete", f"{adapter.name}: expected one CodeGraph helper declaration")
    source = adapter.directory.parent.parent
    for relative in _NAVIGATION_FILES:
        path = source / relative
        if not _read_managed_file(path, "adapter-incomplete"):
            raise _DeploymentError("adapter-incomplete", f"missing or empty navigation source: {path}")
    helper = source / "scripts/codegraph-navigation.py"
    try:
        str(helper).encode("utf-8")
    except UnicodeEncodeError as error:
        raise _DeploymentError("adapter-incomplete", "navigation helper path requires UTF-8") from error
    address = b"codegraph-helper: " + json.dumps(str(helper)).encode("ascii")
    return body.replace(_NAVIGATION_DECLARATION, address)


def _assemble_always_on(adapter: _Adapter, hook_result: str) -> bytes:
    body = _bound_adapter_body(adapter)
    result = hook_result if (adapter.directory / "hooks.json").is_file() else _NO_NATIVE_HOOK
    return (body
            + b"\n## Current hook installation\n\ninstallation-result: " + result.encode() + b"\n")


def _adapter_target(adapter: _Adapter, path: Path) -> Path | None:
    if path == adapter.always_on_path:
        return adapter.always_on_resolved
    if (path.name == "SKILL.md" and path.parent.parent == adapter.skills_dir_resolved
            and _valid_skill_name(path.parent.name)):
        return path
    return None


def _valid_journal_digest(value: object) -> bool:
    return value is None or (isinstance(value, str) and _SHA256.fullmatch(value) is not None)


def _read_journal(path: Path, adapters: list[_Adapter]) -> _Journal:
    contents = _read_managed_file(path, "journal-invalid")
    if contents is None:
        return _Journal({}, None)
    try:
        data = json.loads(contents.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except (ValueError, RecursionError) as error:
        raise _DeploymentError("journal-invalid", f"{path}: invalid JSON ({error})") from error
    if (not isinstance(data, dict) or data.keys() != _JOURNAL_KEYS
            or type(data["schema_version"]) is not int or data["schema_version"] != 1
            or not isinstance(data["entries"], list)):
        raise _DeploymentError("journal-invalid", f"{path}: invalid journal fields")

    entries: dict[Path, _JournalEntry] = {}
    targets: dict[Path, Path] = {}
    previous = ""
    for item in data["entries"]:
        if (not isinstance(item, dict) or item.keys() != _JOURNAL_ENTRY_KEYS
                or not _valid_absolute_path(item["path"])
                or not _valid_journal_digest(item["old_sha256"])
                or not _valid_journal_digest(item["new_sha256"])
                or item["old_sha256"] == item["new_sha256"]):
            raise _DeploymentError("journal-invalid", f"{path}: invalid journal entry")
        name = item["path"]
        try:
            os.fsencode(name)
        except UnicodeEncodeError as error:
            raise _DeploymentError("journal-invalid", f"{path}: entry path cannot be encoded") from error
        managed = Path(name)
        if str(managed) != name or name <= previous:
            raise _DeploymentError("journal-invalid", f"{path}: invalid, repeated or unsorted entry path")
        for adapter in adapters:
            target = _adapter_target(adapter, managed)
            if target is not None:
                break
        else:
            raise _DeploymentError("journal-invalid", f"{path}: entry outside managed targets: {name}")
        previous = name
        entries[managed] = _JournalEntry(item["old_sha256"], item["new_sha256"])
        targets[managed] = target

    for managed, target in targets.items():
        entry = entries[managed]
        current = _read_managed_file(
            target, "journal-mismatch", exact_skill_path=entry.new_sha256 is None and _is_retired_skill(target),
        )
        digest = None if current is None else _digest(current)
        _check_recovery_digest(managed, digest, entry)
    return _Journal(entries, _digest(contents))


def _read_target_digest(path: Path, adapter: _Adapter, *, retiring: bool = False) -> str | None:
    target = _adapter_target(adapter, path)
    if target is None:
        raise _DeploymentError("unsafe-target", f"{path} is outside the targets for {adapter.name}")
    data = _read_managed_file(target, "unsafe-target", exact_skill_path=retiring and _is_retired_skill(target))
    return None if data is None else _digest(data)


def _check_recovery_digest(path: Path, digest: str | None, entry: _JournalEntry) -> None:
    if digest not in (entry.old_sha256, entry.new_sha256):
        raise _DeploymentError("journal-mismatch", f"{path} differs from both recorded digests")


def _retired_directory_leftovers(directory: Path) -> list[Path]:
    files = []
    report_directory = True
    try:
        with _managed_directory(directory) as descriptor, os.scandir(descriptor) as entries:
            for entry in sorted(entries, key=lambda entry: entry.name):
                if entry.name.casefold() != "skill.md":
                    continue
                try:
                    mode = entry.stat(follow_symlinks=False).st_mode
                except FileNotFoundError:
                    continue
                files.append(directory / entry.name)
                report_directory = report_directory and stat.S_ISREG(mode)
    except FileNotFoundError:
        return []
    except OSError as error:
        raise _DeploymentError("unsafe-target", f"cannot inspect {directory}: {error.strerror}") from error
    if report_directory:
        files.append(directory)
    return files


def _plan_harness(
    adapter: _Adapter, skills: dict[str, bytes], hook_result: str, manifest: _Manifest | None,
    journal: dict[Path, _JournalEntry], *, source_revision: str | None, leftover_names: list[str],
) -> tuple[list[_Action], bytes, list[str], list[Path]]:
    desired: dict[Path, tuple[str | None, bytes]] = {
        adapter.skills_dir_resolved / name / "SKILL.md": (name, data) for name, data in skills.items()
    }
    desired[adapter.always_on_path] = (None, _assemble_always_on(adapter, hook_result))
    owned = manifest.objects if manifest is not None else {}
    actions = []
    objects = []
    notices = []
    for path in sorted(desired, key=str):
        name, payload = desired[path]
        old_digest = _read_target_digest(path, adapter)
        new_digest = _digest(payload)
        entry = journal.get(path)
        if entry is not None:
            _check_recovery_digest(path, old_digest, entry)
        recovery_owned = old_digest is not None and entry is not None and entry.owns(old_digest)
        objects.append({"kind": "always-on" if name is None else "skill", "name": name,
                        "path": str(path), "sha256": new_digest})
        if old_digest is None:
            actions.append(_Action("create", path, None, new_digest, payload))
        elif path in owned and owned[path] != old_digest and not recovery_owned:
            raise _DeploymentError("ownership-conflict", _OWNERSHIP_RESOLUTION, path=path)
        elif old_digest == new_digest:
            continue
        elif path in owned or recovery_owned:
            actions.append(_Action("replace", path, old_digest, new_digest, payload))
        elif manifest is None:
            actions.append(_Action("adopt", path, old_digest, new_digest, payload))
        else:
            raise _DeploymentError("ownership-conflict", _OWNERSHIP_RESOLUTION, path=path)

    obsolete = (owned.keys() | journal.keys()) - desired.keys()
    owned_obsolete: set[Path] = set()
    for path in sorted(obsolete, key=str):
        digest = _read_target_digest(path, adapter, retiring=True)
        entry = journal.get(path)
        if entry is not None:
            _check_recovery_digest(path, digest, entry)
        if digest is None:
            continue
        if digest != owned.get(path) and (entry is None or not entry.owns(digest)):
            notices.append(f"release-modified {path}")
            continue
        owned_obsolete.add(path.parent)
        if manifest is None:
            continue
        actions.append(_Action("remove", path, digest, None, None))
        try:
            if any(entry != path for entry in path.parent.iterdir()):
                notices.append(f"keep-nonempty {path.parent}")
        except OSError as error:
            raise _DeploymentError(
                "unsafe-target", f"cannot read {path.parent}: {error.strerror}",
            ) from error

    leftovers = []
    for name in leftover_names:
        directory = adapter.skills_dir_resolved / name
        if directory in owned_obsolete:
            continue
        mode = _mode(directory, "unsafe-target")
        if mode is None:
            continue
        if name in _RETIRED_SKILL_NAMES:
            # Path lookup can also find a differently cased skill on some filesystems.
            if directory not in directory.parent.iterdir():
                continue
            if stat.S_ISDIR(mode):
                leftovers.extend(_retired_directory_leftovers(directory))
                continue
            leftovers.append(directory)
        elif stat.S_ISDIR(mode):
            leftovers.append(directory)

    data = {
        "schema_version": 1, "harness": adapter.name, "install_id": adapter.install_id,
        "skills_dir": str(adapter.skills_dir), "skills_dir_resolved": str(adapter.skills_dir_resolved),
        "always_on_path": str(adapter.always_on_path), "source_revision": source_revision,
        "objects": objects,
    }
    return actions, (json.dumps(data, indent=2, sort_keys=True) + "\n").encode(), notices, leftovers


def _config_directory(home: Path) -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")


def _deployment_home() -> tuple[Path, Path]:
    home_value = os.environ.get("HOME", "")
    if not _valid_absolute_path(home_value):
        raise _DeploymentError("home-invalid", "HOME must be a non-empty absolute path")
    home = Path(home_value)
    return home, _config_directory(home)


def _stage_target(source: Path, target: Path) -> Path:
    home, config = _deployment_home()
    state = Path(os.environ.get("XDG_STATE_HOME") or home / ".local/state")
    live_paths = (source, home / ".codeium", home / ".config", config, state)
    reserved = set().union(*(_path_addresses(path) for path in live_paths))
    for adapter in _load_adapters(source, home):
        for path in (adapter.skills_dir, adapter.always_on_path):
            # Retain the boundary around each provider's top-level live directory.
            reserved.update(_path_addresses(home / path.relative_to(home).parts[0]))
            reserved.update(_path_addresses(path))

    target = target.absolute()
    physical = Path(os.path.realpath(target))
    live_home = Path(os.path.realpath(home))
    if (target != physical or target == live_home or target in live_home.parents
            or any(_overlap(target, path) for path in reserved)
            or any(character in str(target) for character in "\r\n")
            or (target.exists() and (not target.is_dir() or any(target.iterdir())))):
        raise _DeploymentError(
            "staging-target-invalid", "staging needs an empty isolated directory outside source and live provider paths",
        )
    return target


def _print_targets(source: Path) -> None:
    home, _ = _deployment_home()
    for adapter in _load_adapters(source, home):
        print(f"  {adapter.name} skills: {adapter.skills_dir}")
        print(f"  {adapter.name} always-on: {adapter.always_on_path}")


def _source_revision(source: Path) -> str | None:
    environment = os.environ.copy()
    # A caller's Git repository overrides must not redirect the selected source query.
    for name in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_NAMESPACE"):
        environment.pop(name, None)
    command = ["git", "-C", str(source), "rev-parse"]
    try:
        work_tree = subprocess.check_output(
            [*command, "--is-inside-work-tree"],
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment, timeout=5,
        )
        if work_tree.removesuffix(b"\n") != b"true":
            return None
        head = subprocess.check_output(
            [*command, "--verify", "HEAD"],
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    revision = head.removesuffix(b"\n").decode("ascii", errors="replace")
    return revision if _REVISION.fullmatch(revision) else None


def _build_plan(
    source: Path, hook_result: str, home: Path, state: _DeploymentPaths, *, recover: bool,
) -> _Plan:
    adapters = _load_adapters(source, home)
    _validate_targets(adapters, state)
    manifest_dir = state.manifest_dir
    journal = _read_journal(manifest_dir / _JOURNAL_NAME, adapters) if recover else _Journal({}, None)
    skills = _load_skill_sources(source)
    obsolete_retired_names = _RETIRED_SKILL_NAMES.difference(skills)
    leftover_names = sorted((_load_leftover_names(source) - skills.keys()) | obsolete_retired_names)
    source_revision = _source_revision(source)

    actions: list[_Action] = []
    notices: list[str] = []
    leftovers: list[Path] = []
    manifests: dict[Path, bytes] = {}
    previous_manifests: dict[Path, str | None] = {}
    for adapter in adapters:
        path = manifest_dir / f"{adapter.name}.json"
        manifest = _read_manifest(path, adapter)
        adapter_journal = {key: entry for key, entry in journal.entries.items()
                           if _adapter_target(adapter, key) is not None}
        changes, updated, messages, leftover_paths = _plan_harness(
            adapter, skills, hook_result, manifest, adapter_journal, source_revision=source_revision,
            leftover_names=leftover_names,
        )
        actions.extend(changes)
        notices.extend(messages)
        leftovers.extend(leftover_paths)
        if manifest is None or manifest.contents != updated:
            manifests[path] = updated
            previous_manifests[path] = None if manifest is None else _digest(manifest.contents)
    return _Plan(tuple(actions), manifests, tuple(notices), previous_manifests, adapters, journal,
                 tuple(leftovers), obsolete_retired_names)


def _plan_deployment(source: Path, hook_result: str) -> _Plan:
    """Read harness inputs without opening a transaction or applying recovery evidence."""
    home, config = _deployment_home()
    return _build_plan(source, hook_result, home, _state_paths(home, config), recover=False)


@contextmanager
def _deployment_lock(path: Path) -> Iterator[None]:
    with _managed_directory(path.parent, create=True) as directory:
        flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
        descriptor = os.open(path.name, flags, mode=0o600, dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise _DeploymentError("unsafe-target", f"{path} must be a regular lock file")
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise _DeploymentError("deploy-locked", f"another deploy holds {path}") from error
            yield
        finally:
            os.close(descriptor)


def _matches_at(directory: int, path: Path, expected: str | None) -> os.stat_result | None:
    contents, opened = _read_at(directory, path.name)
    current = None if contents is None else _digest(contents)
    if current != expected:
        raise OSError(errno.EBUSY, "target changed after validation", str(path))
    return opened


def _check_directory_identity(path: Path, descriptor: int) -> None:
    with _managed_directory(path) as current:
        if not os.path.samestat(os.fstat(descriptor), os.fstat(current)):
            raise OSError(errno.EBUSY, "directory changed after validation", str(path))


def _replace_file(path: Path, payload: bytes, expected: str | None) -> None:
    with _managed_directory(path.parent, create=True) as directory:
        _matches_at(directory, path, expected)
        temporary = _temporary_name(path.name)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        descriptor = os.open(temporary, flags, mode=0o666, dir_fd=directory)
        temporary_info: os.stat_result | None = None
        replaced = False
        try:
            with os.fdopen(descriptor, "wb") as stream:
                temporary_info = os.fstat(stream.fileno())
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            _check_directory_identity(path.parent, directory)
            _matches_at(directory, path, expected)
            if not os.path.samestat(
                temporary_info, os.stat(temporary, dir_fd=directory, follow_symlinks=False),
            ):
                raise OSError(errno.EBUSY, "temporary file changed", str(path))
            # Keep both names anchored to the opened directory during replacement.
            previous_directory = os.open(".", _DIRECTORY_FLAGS)
            try:
                os.fchdir(directory)
                os.replace(temporary, path.name)
                replaced = True
            finally:
                try:
                    os.fchdir(previous_directory)
                finally:
                    os.close(previous_directory)
            os.fsync(directory)
        finally:
            if not replaced and temporary_info is not None:
                try:
                    current = os.stat(temporary, dir_fd=directory, follow_symlinks=False)
                    if os.path.samestat(temporary_info, current):
                        os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass


def _check_directory_entry_identity(path: Path, parent: int, directory: int) -> None:
    opened = os.fstat(directory)
    current = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
    if not os.path.samestat(opened, current):
        raise OSError(errno.EBUSY, "directory changed after validation", str(path))


def _check_verified_file(path: Path, directory: int, verified: os.stat_result | None) -> None:
    try:
        current = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError as error:
        raise OSError(errno.EBUSY, "target changed after validation", str(path)) from error
    if (verified is None or not os.path.samestat(verified, current)
            or verified.st_mode != current.st_mode or verified.st_size != current.st_size
            or verified.st_mtime_ns != current.st_mtime_ns or verified.st_ctime_ns != current.st_ctime_ns):
        raise OSError(errno.EBUSY, "target changed after validation", str(path))


def _unlink_file(path: Path, directory: int, expected: str | None, *, retired_root: int | None = None) -> None:
    _check_directory_identity(path.parent, directory)
    verified = _matches_at(directory, path, expected)
    if retired_root is not None:
        _check_entry_spelling(retired_root, path.parent, required=True)
        _check_entry_spelling(directory, path, required=True)
        _check_directory_identity(path.parent.parent, retired_root)
        _check_directory_entry_identity(path.parent, retired_root, directory)
        _check_verified_file(path, directory, verified)
    os.unlink(path.name, dir_fd=directory)
    os.fsync(directory)


def _remove_skill(path: Path, expected: str | None) -> bool:
    parent = path.parent
    with _managed_directory(parent.parent) as root, ExitStack() as stack:
        retiring = _is_retired_skill(path)
        if retiring:
            _check_entry_spelling(root, parent, required=True)
        directory = stack.enter_context(_managed_directory(parent))
        if retiring:
            _check_entry_spelling(directory, path, required=True)
        _unlink_file(path, directory, expected, retired_root=root if retiring else None)
        if retiring:
            _check_entry_spelling(root, parent, required=True)
            _check_directory_identity(parent.parent, root)
        _check_directory_entry_identity(parent, root, directory)
        try:
            os.rmdir(parent.name, dir_fd=root)
        except OSError as error:
            if error.errno in {errno.ENOTEMPTY, errno.EEXIST}:
                return False
            raise
        os.fsync(root)
    return True


def _clean_temporaries(directory: int, names: list[str]) -> None:
    for name in names:
        try:
            if _is_temporary_name(name) and stat.S_ISREG(
                os.stat(name, dir_fd=directory, follow_symlinks=False).st_mode,
            ):
                os.unlink(name, dir_fd=directory)
        except FileNotFoundError:
            continue


def _clean_target_temporaries(
    path: Path, *, visit_children: bool = False, preserve: set[str] | None = None,
    retired_names: frozenset[str] = frozenset(),
) -> None:
    try:
        with _managed_directory(path) as directory:
            names = [
                name for name in os.listdir(directory)
                if (preserve is None or name not in preserve) and name.casefold() not in retired_names
            ]
            if visit_children:
                for name in names:
                    try:
                        child = os.open(name, _DIRECTORY_FLAGS, dir_fd=directory)
                    except OSError as error:
                        if error.errno in {errno.ENOENT, errno.ENOTDIR, errno.ELOOP}:
                            continue
                        raise
                    try:
                        _clean_temporaries(child, os.listdir(child))
                    finally:
                        os.close(child)
            _clean_temporaries(directory, names)
    except FileNotFoundError:
        return


def _clean_deployment_temporaries(plan: _Plan, state: _DeploymentPaths) -> None:
    for adapter in plan.adapters:
        root = adapter.skills_dir_resolved
        preserve = {path.name for path in plan.leftovers if path.parent == root}
        # A case-only rename during deployment can make the retired directory
        # appear under a different spelling before the removal recheck runs.
        _clean_target_temporaries(
            root, visit_children=True, preserve=preserve, retired_names=plan.obsolete_retired_names,
        )
    for directory in {adapter.always_on_resolved.parent for adapter in plan.adapters}:
        preserve = {path.name for path in state.registry_addresses if path.parent == directory}
        _clean_target_temporaries(directory, preserve=preserve)
    # An interrupted journal or manifest replacement can leave these exact state temporaries.
    try:
        with _managed_directory(state.manifest_dir) as directory:
            names = [_temporary_name(_JOURNAL_NAME)]
            names.extend(_temporary_name(f"{adapter.name}.json") for adapter in plan.adapters)
            _clean_temporaries(directory, names)
    except FileNotFoundError:
        return


def _journal_payload(plan: _Plan) -> bytes:
    # Applied targets still need their previous entry until the manifests record the new digests.
    entries = plan.journal.entries | {
        action.path: _JournalEntry(action.old_sha256, action.new_sha256) for action in plan.actions
    }
    record = {"schema_version": 1, "entries": [
        {"path": str(path), "old_sha256": entry.old_sha256, "new_sha256": entry.new_sha256}
        for path, entry in sorted(entries.items(), key=lambda pair: str(pair[0]))
    ]}
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()


def _validate_pending_temporaries(targets: list[Path]) -> None:
    for target in targets:
        path = _temporary_path(target)
        try:
            with _managed_directory(path.parent) as directory:
                info = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            continue
        except OSError as error:
            raise _DeploymentError("unsafe-target", f"cannot inspect {path}: {error.strerror}") from error
        if not stat.S_ISREG(info.st_mode):
            raise _DeploymentError("unsafe-target", f"{path} must be absent or a regular temporary file")


def _apply_plan(
    plan: _Plan, state: _DeploymentPaths, *, always_on_targets: dict[Path, Path], write_journal: bool,
) -> None:
    manifest_dir = state.manifest_dir
    journal_path = manifest_dir / _JOURNAL_NAME
    journal_digest = plan.journal.sha256
    _clean_deployment_temporaries(plan, state)
    if write_journal:
        journal_bytes = _journal_payload(plan)
        _replace_file(journal_path, journal_bytes, journal_digest)
        journal_digest = _digest(journal_bytes)

    kept = []
    for action in plan.actions:
        target = always_on_targets.get(action.path, action.path)
        if action.new_contents is None:
            if not _remove_skill(target, action.old_sha256):
                kept.append(f"keep-nonempty {target.parent}")
        else:
            _replace_file(target, action.new_contents, action.old_sha256)

    for path, payload in plan.manifests.items():
        _replace_file(path, payload, plan.previous_manifests[path])
    if journal_digest is not None:
        with _managed_directory(manifest_dir) as directory:
            _unlink_file(journal_path, directory, journal_digest)

    for action in plan.actions:
        print(f"{action.kind} {action.path}")
    for notice in kept:
        print(notice)
    for notice in plan.notices:
        if not notice.startswith("keep-nonempty "):
            print(notice)
    _report_leftovers(plan.leftovers)


def _report_leftovers(paths: tuple[Path, ...]) -> None:
    for path in paths:
        print(f"leftover {path} (not removed; review, then remove it manually)")


def _read_project_registry(registry: Path) -> tuple[Path, ...] | None:
    """Read the registration format shared with the Git rails hook."""
    try:
        try:
            descriptor = os.open(registry, os.O_RDONLY | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise _DeploymentError("registry-invalid", f"{registry} must be a regular file")
            lines = stream.read().decode("utf-8").split("\n")
    except (OSError, UnicodeDecodeError) as error:
        raise _DeploymentError("registry-invalid", f"cannot read {registry}: {error}") from error

    if lines[-1] == "":
        lines.pop()
    roots: dict[str, Path] = {}
    for number, line in enumerate(lines, 1):
        if (not _valid_absolute_path(line) or "\r" in line or os.path.realpath(line) != line):
            raise _DeploymentError("registry-invalid", f"{registry}:{number}: expected a canonical absolute path")
        roots.setdefault(line, Path(line))
    return tuple(roots.values())


def _list_projects() -> None:
    home = os.environ.get("HOME")
    if not home and not os.environ.get("XDG_CONFIG_HOME"):
        return
    source = Path(__file__).resolve().parents[1]
    projects = _read_project_registry(_config_directory(Path(home or "")) / _REGISTRY_PATH)
    for project in projects or ():
        if project != source and project.is_dir():
            sys.stdout.buffer.write(os.fsencode(project) + b"\0")


def _project_repositories(project: Path) -> Iterator[Path]:
    """A registered checkout owns its gate. An umbrella contributes its immediate checkouts."""
    if not project.is_dir():
        return
    if os.path.lexists(project / ".git"):
        yield project
        return
    for child in sorted(project.iterdir()):
        if child.is_dir() and not child.is_symlink() and os.path.lexists(child / ".git"):
            yield child


def _list_repositories() -> None:
    _, config = _deployment_home()
    for project in _read_project_registry(config / _REGISTRY_PATH) or ():
        if not project.is_dir():
            print(f"missing registered project: {project}", file=sys.stderr)
            continue
        for checkout in _project_repositories(project):
            print(json.dumps([str(project), str(checkout)]))


def _task_state_is_active(path: Path) -> bool:
    """Read only regular task states, treating unreadable contents as active."""
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            return False
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True

    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(path, flags), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return False
            text = stream.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return True

    in_phases = False
    for line in text.split("\n"):
        if line.startswith("## "):
            in_phases = line == "## Phases"
        elif in_phases and _ACTIVE_PHASE_LINE.fullmatch(line):
            return True
    return False


def _active_project_task(project: Path) -> Path | None:
    if not project.is_dir():
        return None
    roots = {project: None}
    for checkout in _project_repositories(project):
        marker = checkout / ".git"
        if marker.is_dir() and not (marker / "HEAD").exists():
            continue
        result = subprocess.run(
            ["git", "-C", str(checkout), "worktree", "list", "--porcelain", "-z"],
            env={key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
            capture_output=True,
        )
        if result.returncode or not result.stdout.startswith(b"worktree "):
            raise _DeploymentError("worktree-list-failed", f"cannot list worktrees for {checkout}")
        for row in result.stdout.split(b"\0"):
            if row.startswith(b"worktree "):
                roots[Path(os.fsdecode(row.removeprefix(b"worktree ")))] = None
    for root in roots:
        for task in sorted((root / ".ai/tasks/todo").glob("*")):
            if _task_state_is_active(task / "state.md"):
                return task
    return None


def _active_tasks(projects: tuple[Path, ...] | None) -> dict[Path, Path]:
    active = {}
    for project in projects or ():
        task = _active_project_task(project)
        if task is not None:
            active[project] = task
    return active


def _report_deferral(active: dict[Path, Path], leftovers: tuple[Path, ...]) -> None:
    print("deferred: active consumers")
    for project, task in active.items():
        print(f"active {project} {task}")
    _report_leftovers(leftovers)


def _add_project_links(
    adapter: _Adapter, destination: Path, directory: int, registry_addresses: set[Path],
) -> int:
    try:
        entries = os.scandir(adapter.skills_dir)
    except FileNotFoundError:
        return 0
    linked = 0
    with entries:
        for entry in entries:
            if entry.name in _RETIRED_SKILL_NAMES or destination / entry.name in registry_addresses:
                continue
            try:
                if not entry.is_dir():
                    continue
            except OSError as error:
                if error.errno == errno.ELOOP:
                    continue
                raise
            _check_directory_identity(destination, directory)
            try:
                os.symlink(f"{entry.path}/", entry.name, dir_fd=directory)
            except FileExistsError:
                continue
            linked += 1
    return linked


def _project_link_is_broken(name: str, directory: int) -> bool:
    try:
        os.stat(name, dir_fd=directory)
    except OSError as error:
        if error.errno in {errno.ENOENT, errno.ENOTDIR, errno.ELOOP}:
            return True
        raise
    return False


def _reconcile_project_links(
    adapter: _Adapter, destination: Path, directory: int, registry_addresses: set[Path], *, refresh: bool,
) -> int:
    global_roots = (adapter.skills_dir, adapter.skills_dir_resolved)
    prefixes = tuple(f"{root}/" for root in global_roots)
    unlinked = 0
    with os.scandir(directory) as entries:
        for entry in entries:
            retired = entry.name in _RETIRED_SKILL_NAMES
            link = destination / entry.name
            if (not refresh and not retired) or link in registry_addresses or not entry.is_symlink():
                continue
            try:
                original = entry.stat(follow_symlinks=False)
                target = os.readlink(entry.name, dir_fd=directory)
                if retired:
                    # Generated links may carry a trailing slash. Keep every other
                    # difference in the stored target, including relative paths.
                    exact_targets = tuple(str(root / entry.name) for root in global_roots)
                    remove = target.rstrip("/") in exact_targets
                else:
                    remove = target.startswith(prefixes) and _project_link_is_broken(entry.name, directory)
                if remove:
                    _check_directory_identity(destination, directory)
                    current = os.stat(entry.name, dir_fd=directory, follow_symlinks=False)
                    if os.path.samestat(original, current):
                        os.unlink(entry.name, dir_fd=directory)
                        unlinked += 1
                        continue
                    if retired:
                        if not stat.S_ISLNK(current.st_mode):
                            continue
                        target = os.readlink(entry.name, dir_fd=directory)
                if retired:
                    print(f"leftover {link} -> {target!r} (not removed; review, then remove it manually)")
            except FileNotFoundError:
                continue
    return unlinked


def _is_legacy_project_path(path: Path, legacy: set[Path]) -> bool:
    return bool(_LEGACY_PROJECT_DIRS.intersection(path.parts)) or any(
        path.is_relative_to(address) for address in legacy
    )


def _project_links(
    project: Path, adapter: _Adapter, legacy: set[Path], registry_addresses: set[Path], *, refresh: bool,
) -> tuple[int, int]:
    relative = adapter.project_skills_link_dir
    if relative is None:
        return 0, 0
    destination = project / relative
    if (_is_legacy_project_path(destination, legacy)
            or any(destination.is_relative_to(address) for address in registry_addresses)):
        return 0, 0
    with ExitStack() as stack:
        try:
            directory = stack.enter_context(_managed_directory(destination, create=not refresh))
        except OSError as error:
            if refresh and error.errno in {errno.ENOENT, errno.ENOTDIR, errno.ELOOP}:
                return 0, 0
            raise
        unlinked = _reconcile_project_links(adapter, destination, directory, registry_addresses, refresh=refresh)
        return _add_project_links(adapter, destination, directory, registry_addresses), unlinked


def _link_project(source: Path, project: Path) -> None:
    home, config = _deployment_home()
    adapters = _load_adapters(source, home)
    legacy = _path_addresses(home / ".codeium")
    registry_addresses = _registry_addresses(config / _REGISTRY_PATH)
    with _managed_directory(project):
        for adapter in adapters:
            _project_links(project, adapter, legacy, registry_addresses, refresh=False)


def _has_tracked_knowledge(project: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "-C", str(project), "ls-files", "--", ".ai"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5,
        )
    except FileNotFoundError:
        return False
    except subprocess.TimeoutExpired as error:
        raise OSError(errno.ETIMEDOUT, "cannot check tracked project knowledge", project) from error
    return bool(result.stdout)


def _has_knowledge_ignore(contents: bytes) -> bool:
    return bool({b".ai", b".ai/"}.intersection(contents.split(b"\n")))


def _is_registry_file(info: os.stat_result, registry: Path) -> bool:
    try:
        return os.path.samestat(info, registry.stat())
    except FileNotFoundError:
        return False


def _ignore_untracked_knowledge(project: Path, state: _DeploymentPaths) -> None:
    name = ".gitignore"
    if (_is_legacy_project_path(project, state.legacy) or project / name in state.registry_addresses
            or not (project / ".git").is_dir()
            or _has_tracked_knowledge(project)):
        return
    with _managed_directory(project) as directory:
        flags = os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK
        try:
            previous = os.stat(name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            previous = None
            flags |= os.O_CREAT | os.O_EXCL
        # A linked ignore file may share its bytes with another project's file.
        if previous is not None and (not stat.S_ISREG(previous.st_mode) or previous.st_nlink != 1):
            return
        try:
            descriptor = os.open(name, flags, mode=0o666, dir_fd=directory)
        except PermissionError:
            current, _ = _read_at(directory, name)
            if _has_knowledge_ignore(current or b""):
                return
            raise
        with os.fdopen(descriptor, "r+b") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or (previous is not None and not os.path.samestat(previous, info))):
                return
            contents = stream.read()
            if not _has_knowledge_ignore(contents) and not _is_registry_file(info, state.registry):
                _check_directory_identity(project, directory)
                separator = b"\n" if contents and not contents.endswith(b"\n") else b""
                stream.write(separator + b".ai/\n")


def _refresh_projects(
    source: Path, projects: tuple[Path, ...] | None, adapters: list[_Adapter], state: _DeploymentPaths,
    *, skip_active: set[Path],
) -> None:
    if projects is None:
        print("registry absent: no projects registered; run scripts/setup-new-project.sh in each project")
        return
    for project in projects:
        if not project.is_dir():
            print(f"project missing {project}")
        elif project == source:
            print(f"project skipped (source checkout) {project}")
        elif project in skip_active:
            print(f"project skipped (active task) {project}")
        else:
            linked = unlinked = 0
            for adapter in adapters:
                added, removed = _project_links(project, adapter, state.legacy, state.registry_addresses, refresh=True)
                linked += added
                unlinked += removed
            _ignore_untracked_knowledge(project, state)
            print(f"project updated {project} (linked {linked}, unlinked {unlinked})")


def _deploy(source: Path, hook_result: str, *, force: bool) -> int:
    home, config = _deployment_home()
    state = _state_paths(home, config)
    # Check reserved-path collisions before creating the lock. Plan only while holding it.
    lock_mode = _mode(state.lock, "unsafe-target")
    if lock_mode is None:
        _validate_targets(_load_adapters(source, home), state)
        # Malformed registry or name-map input must leave the first-run lock absent.
        _read_project_registry(state.registry)
        _load_leftover_names(source)
    elif not stat.S_ISREG(lock_mode):
        raise _DeploymentError("unsafe-target", f"{state.lock} must be a regular lock file")
    with _deployment_lock(state.lock):
        locked_state = _state_paths(home, config)
        if locked_state.lock != state.lock:
            raise _DeploymentError("unsafe-target", f"deployment configuration moved: {config}")
        projects = _read_project_registry(locked_state.registry)
        plan = _build_plan(source, hook_result, home, locked_state, recover=True)
        always_on_targets = {adapter.always_on_path: adapter.always_on_resolved for adapter in plan.adapters}
        write_journal = bool(plan.actions or (plan.manifests and plan.journal.sha256 is None))
        replacements = [
            always_on_targets.get(action.path, action.path) for action in plan.actions
            if action.new_contents is not None
        ]
        replacements.extend(plan.manifests)
        if write_journal:
            replacements.append(locked_state.manifest_dir / _JOURNAL_NAME)
        _validate_pending_temporaries(replacements)

        active = _active_tasks(projects)
        if plan.actions and active and not force:
            _report_deferral(active, plan.leftovers)
            return 3

        _apply_plan(plan, locked_state, always_on_targets=always_on_targets, write_journal=write_journal)
        _refresh_projects(
            source, projects, plan.adapters, locked_state, skip_active=set() if force else set(active),
        )
        if force:
            for project in active:
                print(f"forced {project}")
        print("note: task starts during deployment are not detected; run sync when no pipeline run is starting")
        return 0


def _deployed_hook_result(adapters: list[_Adapter]) -> str:
    """Return the installation result in the deployed instructions, or the usual one."""
    for adapter in adapters:
        if (adapter.directory / "hooks.json").is_file():
            contents = _read_optional_file(adapter.always_on_resolved, "unsafe-target") or b""
            _, found, result = contents.rpartition(b"\ninstallation-result: ")
            if found:
                return result.removesuffix(b"\n").decode("utf-8", errors="replace")
    return '{"status":"installed"}'


def _check_consumers(source: Path) -> int:
    """Predict without writes whether deployment would defer; deployment decides again."""
    try:
        home, config = _deployment_home()
        state = _state_paths(home, config)
        if (state.manifest_dir.parent / "install-journal.json").exists():
            # Recovery has priority over deferral of the new request.
            return 0
        active = _active_tasks(_read_project_registry(state.registry))
        if not active:
            return 0
        hook_result = _deployed_hook_result(_load_adapters(source, home))
        plan = _build_plan(source, hook_result, home, state, recover=True)
    except (_DeploymentError, OSError):
        # The complete run reports this error after its checks.
        return 0
    if not plan.actions:
        return 0
    _report_deferral(active, plan.leftovers)
    return 3


def main() -> int:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("deployment-set", "project-pass"):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("--from", dest="source", type=Path, required=True)
        command.add_argument("--force", action="store_true")
    commands.add_parser("list-projects", allow_abbrev=False)
    commands.add_parser("list-repositories", allow_abbrev=False)
    link = commands.add_parser("link-project", allow_abbrev=False)
    link.add_argument("--from", dest="source", type=Path, required=True)
    link.add_argument("--project", type=Path, required=True)
    stage_target = commands.add_parser("stage-target", allow_abbrev=False)
    stage_target.add_argument("--from", dest="source", type=Path, required=True)
    stage_target.add_argument("--stage", dest="target", type=Path, required=True)
    targets = commands.add_parser("targets", allow_abbrev=False)
    targets.add_argument("--from", dest="source", type=Path, required=True)
    check = commands.add_parser("check-source", allow_abbrev=False)
    check.add_argument("--from", dest="source", type=Path, required=True)
    consumers = commands.add_parser("check-consumers", allow_abbrev=False)
    consumers.add_argument("--from", dest="source", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "deployment-set":
            print(json.dumps(deployment_set(args.source.resolve(), args.force), sort_keys=True))
        elif args.command == "project-pass":
            project_pass(args.source.resolve(), args.force)
        elif args.command == "check-consumers":
            return _check_consumers(Path(os.path.realpath(args.source)))
        elif args.command == "list-projects":
            _list_projects()
        elif args.command == "list-repositories":
            _list_repositories()
        elif args.command == "link-project":
            _link_project(Path(os.path.realpath(args.source)), Path(os.path.abspath(args.project)))
        elif args.command == "stage-target":
            print(_stage_target(Path(os.path.realpath(args.source)), args.target))
        elif args.command == "check-source":
            home, _ = _deployment_home()
            for adapter in _load_adapters(Path(os.path.realpath(args.source)), home):
                _bound_adapter_body(adapter)
        else:
            _print_targets(Path(os.path.realpath(args.source)))
    except _DeploymentError as error:
        print(error, file=sys.stderr)
        return error.exit_status
    except OSError as error:
        print(f"ERROR io-error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
