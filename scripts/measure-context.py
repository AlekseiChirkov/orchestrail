#!/usr/bin/env python3
"""Read-only instruction declarations, graph measurements and strict comparisons."""

from __future__ import annotations

import argparse
import contextlib
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from types import ModuleType
from typing import TextIO, TypedDict


STEM = r"[a-z0-9]+(?:-[a-z0-9]+)*"
LOAD_PATH = re.compile(rf"(?:rules/(?:reference/)?|principles/){STEM}\.md")
FEATURE = r"[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+"
COMPARISON = re.compile(rf"({FEATURE}) (==|!=) ([a-z0-9-]+)")
CITATION = "`contract-loads → ## Runtime resolution`"
RUNTIME_PATH = "rules/contract-loads.md"
RUNTIME_LINES = (
    "Runtime resolution: load every mandatory entry before the Guard; after the Guard, evaluate each conditional entry and load it when its condition is true or unknown; apply the same to the declaration of every loaded rule.",
    "Unknown condition: load the target.",
    "Name resolution: rules/<stem>.md is rule-<stem>, rules/reference/<stem>.md is ref-<stem>, principles/<stem>.md is principle-<stem>.",
    'Missing or unreadable declaration: load in full every top-level rule and every principle, then report "loads: fallback-full — <reason>".',
    'Unavailable mandatory target: **stop**: "Required instruction <name> is unavailable. Deploy with scripts/sync.sh and re-run."',
    "Standalone or fresh worker: load the complete mandatory closure yourself; a parent's report or receipt is not loaded content.",
    "Child in the same session: reuse an already loaded source only while its content is in context and unchanged.",
    'Load report: after resolution, report "Loaded: <names>; conditions: <condition_id>=true|false|unknown".',
    "Sections: an entry with sections loads its whole skill; the named sections are the part this workflow must apply.",
)


class Finding(TypedDict):
    code: str
    path: str | None
    line: int | None
    detail: str


class LoadError(ValueError):
    def __init__(self, code: str, line: int | None, detail: str, path: str | None = None) -> None:
        super().__init__(detail)
        self.code = code
        self.line = line
        self.path = path

    def finding(self, path: str) -> Finding:
        return {"code": self.code, "path": self.path or path, "line": self.line, "detail": str(self)}


@dataclass(frozen=True)
class Section:
    heading: str
    start: int
    end: int


@dataclass(frozen=True)
class LoadEntry:
    path: str
    sections: tuple[str, ...] | None
    line: int
    condition_id: str | None = None
    condition: str | None = None
    on_unknown: str | None = None


@dataclass(frozen=True)
class LoadDeclaration:
    mandatory: tuple[LoadEntry, ...]
    conditional: tuple[LoadEntry, ...]
    line: int


def lines_of(text: str) -> list[str]:
    return [line.removesuffix("\r") for line in text.split("\n")]


def front_matter_end(lines: list[str]) -> int | None:
    if not lines or lines[0] != "---":
        return None
    return next((i for i in range(1, len(lines)) if lines[i] == "---"), None)


def body_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield one-based source lines outside front matter and Markdown fences."""
    lines = lines_of(text)
    end = front_matter_end(lines)
    fence = ""
    for index, line in enumerate(lines):
        if end is not None and index <= end:
            continue
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = ""
        elif marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
        else:
            yield index + 1, line


def heading_regions(text: str) -> list[Section]:
    headings = [(number, line.rstrip()) for number, line in body_lines(text)
                if re.match(r"^#{1,6} ", line)]
    regions = []
    for index, (number, heading) in enumerate(headings):
        level = len(heading.split(" ", 1)[0])
        end = next((other_number - 1 for other_number, other in headings[index + 1:]
                    if len(other.split(" ", 1)[0]) <= level), len(lines_of(text)))
        regions.append(Section(heading, number, end))
    return regions


def resolve_sections(text: str, selector: str) -> list[Section]:
    """Resolve exact heading paths within each preceding heading's extent."""
    regions = heading_regions(text)
    matches = [Section("", 0, len(lines_of(text)))]
    for heading in selector.split(" → "):
        matches = [region for parent in matches for region in regions
                   if region.heading == heading and parent.start < region.start <= parent.end]
    return matches


def read_text(root: Path, relative: str, *, sources: SourceInputs | None = None) -> str:
    if sources is not None:
        return sources.read(relative).text
    try:
        path = root / relative
        if not path.resolve().is_relative_to(root.resolve()):
            raise LoadError("symlink-escape", None, "Input resolves outside the source root.", relative)
        if not path.is_file():
            raise LoadError("target-missing", None, "Expected an existing regular file.", relative)
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise LoadError("invalid-utf8", None, "File must be valid UTF-8.", relative) from error
    except (OSError, RuntimeError) as error:
        raise LoadError("target-missing", None, "Cannot read the target file.", relative) from error
    if match := re.search(r"[\x1c-\x1f]", text):
        raise LoadError("control-character", text.count("\n", 0, match.start()) + 1,
                        "Forbidden text separator U+001C–U+001F.", relative)
    return text


def block_extent(lines: list[str], start: int, end: int) -> int:
    """Return the next column-zero line, leaving scalar metadata to its owner."""
    return next((i for i in range(start + 1, end) if lines[i] and not lines[i][0].isspace()), end)


def parse_scalar(key: str, value: str, number: int) -> str | list[str]:
    if key == "sections" or value.startswith('"'):
        try:
            decoded = json.loads(value)
        except ValueError as error:
            raise LoadError("yaml-subset-invalid", number, "Expected one complete JSON value.") from error
        if key == "sections" and isinstance(decoded, list) and all(isinstance(item, str) for item in decoded):
            return decoded
        if key == "condition" and isinstance(decoded, str):
            return decoded
        raise LoadError("yaml-subset-invalid", number, f"Invalid JSON scalar for {key}.")
    if key == "condition" or re.fullmatch(r"[A-Za-z0-9_./-]+", value) is None:
        raise LoadError("yaml-subset-invalid", number, f"Invalid plain scalar for {key}.")
    return value


def condition_terms(condition: str, line: int | None = None) -> list[tuple[str, str, str]]:
    terms = []
    for comparison in condition.split(" and "):
        match = COMPARISON.fullmatch(comparison)
        if match is None:
            raise LoadError("condition-invalid", line, "Use comparisons joined by single-space ' and '.")
        terms.append((match[1], match[2], match[3]))
    return terms


def make_entry(values: dict[str, str | list[str]], number: int, conditional: bool,
               *, errors: list[LoadError] | None = None) -> LoadEntry | None:
    def report(error: LoadError) -> None:
        if errors is None:
            raise error
        errors.append(error)

    required = {"path", "condition_id", "condition", "on_unknown"} if conditional else {"path"}
    missing = sorted(required - values.keys())
    if missing:
        report(LoadError("required-key-missing", number, "Missing entry fields: " + ", ".join(missing)))
    path = values.get("path")
    valid_path = isinstance(path, str) and LOAD_PATH.fullmatch(path) is not None
    if path is not None and not valid_path:
        report(LoadError("invalid-path", number, "Path must name a rule, reference or principle."))
    sections = values.get("sections")
    if sections == []:
        report(LoadError("sections-empty", number, "A sections selector cannot be empty."))
    condition_id, condition, on_unknown = (values.get(key) for key in ("condition_id", "condition", "on_unknown"))
    valid_condition = True
    if conditional:
        if condition_id is not None and (not isinstance(condition_id, str) or re.fullmatch(r"[a-z][a-z0-9_]*", condition_id) is None):
            report(LoadError("yaml-subset-invalid", number, "Invalid condition_id scalar."))
        if on_unknown is not None and on_unknown != "load":
            report(LoadError("on-unknown-invalid", number, "on_unknown must be load."))
        valid_condition = isinstance(condition, str)
        if condition is not None and not valid_condition:
            report(LoadError("condition-invalid", number, "Expected a condition string."))
        if valid_condition:
            try:
                condition_terms(condition, number)
            except LoadError as error:
                valid_condition = False
                report(error)
    if not valid_path or not valid_condition:
        return None
    return LoadEntry(path, tuple(sections) if isinstance(sections, list) else None, number,
                     condition_id if isinstance(condition_id, str) else None,
                     condition if isinstance(condition, str) else None,
                     on_unknown if isinstance(on_unknown, str) else None)


def parse_load_declaration(text: str, relative: str, *, require_citation: bool = True,
                           errors: list[LoadError] | None = None) -> LoadDeclaration | None:
    """Parse the closed load grammar; unrelated metadata remains opaque."""
    lines = lines_of(text)
    end = front_matter_end(lines)
    workflow = relative.startswith("workflows/")
    starts = [] if end is None else [i for i in range(1, end) if re.match(r"^loads:", lines[i])]
    if not starts:
        if workflow:
            raise LoadError("loads-missing", 1, "Workflow requires a load declaration.")
        return None
    start = starts[0]
    if relative.startswith("principles/"):
        raise LoadError("loads-not-allowed", start + 1, "Principles cannot declare loads.")
    if relative.startswith("rules/reference/"):
        raise LoadError("reference-loads-forbidden", start + 1, "References cannot declare loads.")
    if len(starts) > 1:
        raise LoadError("duplicate-key", starts[1] + 1, "Repeated loads field.")
    if lines[start] != "loads:":
        raise LoadError("yaml-subset-invalid", start + 1, "The loads key must have an empty value.")
    assert end is not None
    stop = block_extent(lines, start, end)
    top: dict[str, str] = {}
    groups: dict[str, list[LoadEntry]] = {"mandatory": [], "conditional": []}
    item_counts = {"mandatory": 0, "conditional": 0}
    group: str | None = None
    item: dict[str, str | list[str]] | None = None
    item_line = start + 1

    def report(error: LoadError) -> None:
        if errors is None:
            raise error
        errors.append(error)

    def finish_item() -> None:
        if item is not None and group is not None:
            entry = make_entry(item, item_line, group == "conditional", errors=errors)
            if entry is not None:
                groups[group].append(entry)

    for index in range(start + 1, stop):
        line, number = lines[index], index + 1
        if not line:
            continue
        match = re.fullmatch(r"(  |    - |      )([a-z_]+):(?: (.*))?", line)
        if "\t" in line or match is None:
            raise LoadError("yaml-subset-invalid", number, "Invalid indentation or field syntax.")
        indent, key, value = match.groups()
        value = value or ""
        if indent == "  ":
            finish_item()
            item = None
            if key not in {"schema_version", "mandatory", "conditional"}:
                raise LoadError("unknown-key", number, f"Unknown declaration field {key}.")
            if key in top:
                raise LoadError("duplicate-key", number, f"Repeated declaration field {key}.")
            top[key] = value
            group = None if key == "schema_version" else key
            if key == "schema_version":
                parse_scalar(key, value, number)
                if value != "1":
                    report(LoadError("schema-version-unsupported", number, "Only schema version 1 is supported."))
            elif value not in {"", "[]"}:
                raise LoadError("yaml-subset-invalid", number, "Expected a block list or [].")
            continue
        if group is None or top[group] == "[]":
            raise LoadError("yaml-subset-invalid", number, "Entry outside a block list.")
        if indent == "    - ":
            finish_item()
            item, item_line = {}, number
            item_counts[group] += 1
        if item is None:
            raise LoadError("yaml-subset-invalid", number, "Entry continuation has no list item.")
        allowed = {"path", "sections"} | ({"condition_id", "condition", "on_unknown"} if group == "conditional" else set())
        if key not in allowed:
            raise LoadError("unknown-key", number, f"Unknown entry field {key}.")
        if key in item:
            raise LoadError("duplicate-key", number, f"Repeated entry field {key}.")
        item[key] = parse_scalar(key, value, number)
    finish_item()
    if "schema_version" not in top:
        report(LoadError("schema-version-unsupported", start + 1, "Missing schema version 1."))
    if "mandatory" not in top:
        report(LoadError("required-key-missing", start + 1, "Missing mandatory list."))
    for name in groups:
        if top.get(name) == "" and not item_counts[name]:
            raise LoadError("yaml-subset-invalid", start + 1, f"Empty {name} must be written as [].")
    identifiers: set[str | None] = set()
    for entry in groups["conditional"]:
        if entry.condition_id is None:
            continue
        if entry.condition_id in identifiers:
            report(LoadError("condition-id-duplicate", entry.line, "Repeated condition_id."))
        identifiers.add(entry.condition_id)
    if workflow and require_citation and not any(CITATION in line for _, line in body_lines(text)):
        raise LoadError("loads-not-cited", end + 2, "Cite contract-loads → ## Runtime resolution.")
    return LoadDeclaration(tuple(groups["mandatory"]), tuple(groups["conditional"]), start + 1)


def top_level_rule_owner(root: Path, relative: str) -> Path | None:
    """Resolve ownership before a rule supplies authoritative contract anchors."""
    try:
        owner = (root / relative).resolve()
        resolved_root = root.resolve()
    except (OSError, RuntimeError) as error:
        raise LoadError("target-missing", None, "Cannot resolve the rule source.", relative) from error
    if not owner.is_relative_to(resolved_root):
        raise LoadError("symlink-escape", None, "Input resolves outside the source root.", relative)
    if owner.parent != resolved_root / "rules" or re.fullmatch(rf"{STEM}\.md", owner.name) is None:
        return None
    return owner


def runtime_rule_text(root: Path, code: str, *, sources: SourceInputs | None = None) -> str:
    if top_level_rule_owner(root, RUNTIME_PATH) is None:
        raise LoadError(code, None, "Runtime contract must resolve to a top-level rule.", RUNTIME_PATH)
    return read_text(root, RUNTIME_PATH, sources=sources)


def status_vocabulary(root: Path, namespace: str, *, sources: SourceInputs | None = None) -> set[str]:
    candidates = []
    owners: set[Path] = set()
    paths = (root / name for name in sources.paths if is_rule(name)) if sources else (root / "rules").glob("*.md")
    for path in sorted(paths):
        relative = path.relative_to(root).as_posix()
        owner = top_level_rule_owner(root, relative)
        if owner is None or owner in owners:
            continue
        owners.add(owner)
        text = read_text(root, relative, sources=sources)
        regions = resolve_sections(text, "## Canonical Status Formats")
        if regions:
            candidates.append((text, regions))
    if len(candidates) != 1 or len(candidates[0][1]) != 1:
        raise LoadError("vocabulary-anchor-invalid", None, "Expected one canonical status section.", RUNTIME_PATH)
    text, regions = candidates[0]
    section = regions[0]
    values = []
    pattern = re.compile(r"^Status values for (.+?): (`[a-z0-9-]+`(?: \| `[a-z0-9-]+`)*)(?:$|\.| —)")
    for number, line in body_lines(text):
        match = pattern.match(line)
        if section.start < number <= section.end and match and match[1].replace("`", "") == namespace:
            values.append(set(re.findall(r"`([a-z0-9-]+)`", match[2])))
    if len(values) != 1:
        raise LoadError("vocabulary-anchor-invalid", section.start, f"Expected one vocabulary for {namespace}.", RUNTIME_PATH)
    return values[0]


def condition_registry(root: Path, *, sources: SourceInputs | None = None,
                       errors: dict[str | None, list[LoadError]] | None = None) -> dict[str, set[str]]:
    def report(feature: str | None, error: LoadError) -> None:
        if errors is None:
            raise error
        errors.setdefault(feature, []).append(error)

    try:
        text = runtime_rule_text(root, "feature-registry-invalid", sources=sources)
    except LoadError as error:
        if error.code == "target-missing":
            error = LoadError("feature-registry-invalid", None, "Condition registry is unavailable.", RUNTIME_PATH)
        report(None, error)
        return {}
    sections = resolve_sections(text, "## Condition features")
    if len(sections) != 1:
        report(None, LoadError("feature-registry-invalid", None, "Expected one Condition features section.", RUNTIME_PATH))
        return {}
    section = sections[0]
    registry: dict[str, set[str]] = {}
    seen: set[str] = set()
    for number, line in body_lines(text):
        if not (section.start < number <= section.end and line.startswith("Condition feature ")):
            continue
        match = re.fullmatch(rf"Condition feature ({FEATURE}): (.+)", line)
        if not match:
            named = re.match(rf"Condition feature ({FEATURE})(?:\s|:|$)", line)
            report(named[1] if named else None, LoadError("feature-registry-invalid", number,
                                                        "Malformed feature anchor.", RUNTIME_PATH))
            continue
        if match[1] in seen:
            registry.pop(match[1], None)
            report(match[1], LoadError("feature-registry-invalid", number, "Repeated feature anchor.", RUNTIME_PATH))
            continue
        seen.add(match[1])
        values: set[str] = set()
        valid = True
        for item in match[2].split(" | "):
            try:
                if re.fullmatch(r"`[a-z0-9-]+`", item):
                    values.add(item[1:-1])
                elif item.startswith("status values for "):
                    values.update(status_vocabulary(root, item.removeprefix("status values for ").replace("`", ""), sources=sources))
                else:
                    raise LoadError("feature-registry-invalid", number, "Invalid registry value item.", RUNTIME_PATH)
            except LoadError as error:
                valid = False
                report(match[1], error)
        if valid:
            registry[match[1]] = values
    required = {"task.flow", "leaf.type", "leaf.atomic-tests", "leaf.atomic-execution", "invocation.mode",
                "run.orchestrator", "flag.characterize"}
    for name in sorted(required - seen):
        if errors is None or name not in errors:
            report(name, LoadError("feature-registry-invalid", section.start, f"Missing feature anchor: {name}.", RUNTIME_PATH))
    return registry


def validate_conditions(declaration: LoadDeclaration, root: Path, *, registry: Mapping[str, set[str]] | None = None) -> None:
    if not declaration.conditional:
        return
    if registry is None:
        registry = condition_registry(root)
    for entry in declaration.conditional:
        assert entry.condition is not None
        for feature, _, value in condition_terms(entry.condition, entry.line):
            if feature not in registry:
                raise LoadError("condition-feature-unknown", entry.line, f"Unknown feature {feature}.")
            if value not in registry[feature]:
                raise LoadError("condition-value-unknown", entry.line, f"Unknown value {value} for {feature}.")


def evaluate_condition(condition: str, features: Mapping[str, str]) -> bool | None:
    """Evaluate validated comparisons with conservative three-valued conjunction."""
    outcomes = [None if feature not in features else (features[feature] == value) == (operator == "==")
                for feature, operator, value in condition_terms(condition)]
    return False if False in outcomes else None if None in outcomes else True


def validate_load_declaration(root: Path, relative: str) -> list[Finding]:
    try:
        declaration = parse_load_declaration(read_text(root, relative), relative)
        if declaration is None:
            return []
        validate_conditions(declaration, root)
        for entry in (*declaration.mandatory, *declaration.conditional):
            path = root / entry.path
            try:
                resolved = path.resolve().relative_to(root.resolve()).as_posix()
            except (OSError, RuntimeError, ValueError) as error:
                raise LoadError("symlink-escape", entry.line, "Target resolves outside the load namespace.") from error
            if LOAD_PATH.fullmatch(resolved) is None:
                raise LoadError("symlink-escape", entry.line, "Target resolves outside the load namespace.")
            if not path.is_file():
                raise LoadError("target-missing", entry.line, f"Target {entry.path} is unavailable.")
            if entry.sections:
                target = read_text(root, entry.path)
                for selector in entry.sections:
                    regions = resolve_sections(target, selector)
                    if len(regions) != 1:
                        raise LoadError("section-ambiguous" if regions else "section-missing", entry.line,
                                        f"Expected one target section: {selector}.")
    except LoadError as error:
        return [error.finding(relative)]
    return []


def validate_runtime_contract(root: Path, *, sources: SourceInputs | None = None) -> list[Finding]:
    try:
        text = runtime_rule_text(root, "loads-contract-anchor-invalid", sources=sources)
        lines = lines_of(text)
        end = front_matter_end(lines)
        regions = resolve_sections(text, "## Runtime resolution")
        if end is None or lines[1:end].count("load: always") != 1 or len(regions) != 1:
            raise LoadError("loads-contract-anchor-invalid", None, "Expected an always-loaded runtime section.")
        section = regions[0]
        visible = {line for number, line in body_lines(text) if section.start < number <= section.end}
        if not set(RUNTIME_LINES).issubset(visible):
            raise LoadError("loads-contract-anchor-invalid", section.start, "Runtime contract lines must match verbatim.")
    except LoadError as error:
        if error.code == "target-missing":
            error = LoadError("loads-contract-anchor-invalid", None, "Runtime contract is unavailable.")
        return [error.finding(RUNTIME_PATH)]
    return []


def is_rule(path: str) -> bool:
    return path.startswith("rules/") and path.count("/") == 1 and path.endswith(".md")


def finding(code: str, path: str | None, detail: str, line: int | None = None) -> Finding:
    return {"code": code, "path": path, "line": line, "detail": detail}


def sorted_findings(items: list[Finding]) -> list[Finding]:
    unique = {(row["path"], row["line"], row["code"], row["detail"]): row for row in items}
    return sorted(unique.values(), key=lambda row: (row["path"] or "", -1 if row["line"] is None else row["line"],
                                                    row["code"], row["detail"]))


@dataclass(frozen=True)
class SourceFile:
    raw: bytes
    text: str
    sha256: str

    @property
    def words(self) -> int:
        return len(self.text.split())


class SourceInputs:
    """Bound every traversal to the root and snapshot physical file bytes once."""

    def __init__(self, root: Path, *, baseline: bool = False) -> None:
        self.root = root
        self.paths: list[str] = []
        self.names: list[str] = []
        self.aliases: dict[str, str] = {}
        self.harnesses: list[str] = []
        self.files: dict[str, SourceFile] = {}
        self.errors: dict[str, LoadError] = {}
        self.raw: dict[Path, bytes] = {}
        self.digests: dict[str, str] = {}
        self.file_states: dict[Path, tuple[int, ...]] = {}
        self.directory_states: dict[str, list[tuple[str, bool]]] = {}
        self.scan_findings: list[Finding] = []
        self.engine_location = Path(__file__).absolute()
        self.engine_owner = self.engine_location.resolve()
        self.engine_digest = hashlib.sha256(self.extra(self.engine_location)).hexdigest()
        self.provenance = source_revision(root, inputs=self)
        self.scan(baseline=baseline)

    def identity(self, relative: str) -> str:
        return self.aliases.get(relative, relative)

    @staticmethod
    def file_state(info: os.stat_result) -> tuple[int, ...]:
        return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns

    def resolve(self, relative: str) -> Path:
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise LoadError("invalid-path", None, "Input path must stay within the root.", relative)
        try:
            path = (self.root / relative).resolve()
        except (OSError, RuntimeError) as error:
            raise LoadError("symlink-escape", None, "Cannot resolve input safely.", relative) from error
        if not path.is_relative_to(self.root):
            raise LoadError("symlink-escape", None, "Input resolves outside the source root.", relative)
        return path

    def open(self, path: Path, *, directory: bool = False) -> int:
        """Open the resolved path without following a subsequently replaced symlink."""
        return open_beneath(self.root, path, directory=directory)

    def entries(self, relative: str) -> list[tuple[str, bool]]:
        path = self.resolve(relative)
        try:
            descriptor = self.open(path, directory=True)
        except FileNotFoundError:
            return []
        try:
            with os.scandir(descriptor) as entries:
                result = sorted((entry.name, entry.is_dir(follow_symlinks=False)) for entry in entries)
                self.directory_states.setdefault(relative, result)
                return result
        finally:
            os.close(descriptor)

    def scan(self, *, baseline: bool = False) -> None:
        candidates: set[str] = set()

        def collect(relative: str, recursive: bool = False, ancestors: frozenset[Path] = frozenset()) -> None:
            try:
                owner = self.resolve(relative)
                if owner in ancestors:
                    raise LoadError("symlink-escape", None, "Directory link forms a loop.", relative)
                for name, directory in self.entries(relative):
                    if not directory and not name.endswith(".md"):
                        continue
                    child = f"{relative}/{name}"
                    try:
                        if (self.root / child).is_symlink():
                            # An invalid entry must not abort its siblings' inventory.
                            target = self.resolve(child)
                            directory = target.is_dir()
                    except LoadError as error:
                        if name.endswith(".md"):
                            candidates.add(child)
                            self.errors[child] = error
                        else:
                            self.scan_findings.append(error.finding(child))
                        continue
                    if directory:
                        if recursive:
                            collect(child, True, ancestors | {owner})
                    elif name.endswith(".md"):
                        candidates.add(child)
            except LoadError as error:
                self.scan_findings.append(error.finding(relative))

        for directory in ("rules", "workflows", "principles"):
            collect(directory)
        collect("rules/reference", True)
        for name, directory in self.entries("harness"):
            if name.startswith(".") and not baseline:
                continue
            relative = f"harness/{name}"
            try:
                target = self.resolve(relative)
                if not directory and not target.is_dir():
                    continue
                names = {item for item, _ in self.entries(relative)}
                # Baseline obligations include session files even without a registered adapter.
                if baseline and "always-on.md" in names:
                    candidates.add(f"{relative}/always-on.md")
                if name.startswith(".") or not {"deploy.env", "capabilities.md"} & names:
                    continue
                self.harnesses.append(name)
                if "always-on.md" not in names:
                    self.scan_findings.append(finding("harness-always-on-missing", relative + "/always-on.md",
                                                      "Harness requires an always-on source."))
                for filename in ("always-on.md", "capabilities.md"):
                    if filename in names or filename == "capabilities.md":
                        candidates.add(f"{relative}/{filename}")
            except LoadError as error:
                self.scan_findings.append(error.finding(relative))
        self.names = sorted(candidates)
        for relative in self.names:
            try:
                self.read(relative)
            except LoadError:
                pass
        self.paths = sorted({self.identity(path) for path in self.names})

    def read(self, relative: str) -> SourceFile:
        if relative in self.errors:
            raise self.errors[relative]
        if relative in self.files:
            return self.files[relative]
        try:
            path = self.resolve(relative)
            if LOAD_PATH.fullmatch(relative) and LOAD_PATH.fullmatch(path.relative_to(self.root).as_posix()) is None:
                raise LoadError("symlink-escape", None, "Input resolves outside the instruction namespace.", relative)
            if path not in self.raw:
                try:
                    descriptor = self.open(path)
                except FileNotFoundError as error:
                    raise LoadError("target-missing", None, "Expected an existing regular file.", relative) from error
                try:
                    before = os.fstat(descriptor)
                    if not stat.S_ISREG(before.st_mode):
                        raise LoadError("target-missing", None, "Expected a regular instruction file.", relative)
                    with os.fdopen(descriptor, "rb", closefd=False) as stream:
                        self.raw[path] = stream.read()
                    after = os.fstat(descriptor)
                    if self.file_state(before) != self.file_state(after):
                        raise OSError("Instruction source changed while being read.")
                    self.file_states[path] = self.file_state(after)
                finally:
                    os.close(descriptor)
            raw = self.raw[path]
            digest = hashlib.sha256(raw).hexdigest()
            canonical = path.relative_to(self.root).as_posix()
            self.aliases[relative] = canonical
            self.digests[canonical] = digest
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as error:
                raise LoadError("invalid-utf8", None, "File must be valid UTF-8.", relative) from error
            if match := re.search(r"[\x1c-\x1f]", text):
                raise LoadError("control-character", text.count("\n", 0, match.start()) + 1,
                                "Forbidden text separator U+001C–U+001F.", relative)
            source = SourceFile(raw, text, digest)
            self.files[relative] = source
            self.files[canonical] = source
            return source
        except LoadError as error:
            self.errors[relative] = error
            self.errors[self.identity(relative)] = error
            raise

    def extra(self, path: Path) -> bytes:
        """Snapshot an explicitly supplied manifest or the executing engine."""
        owner = path.resolve()
        if owner not in self.raw:
            descriptor = os.open(owner, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
            try:
                before = os.fstat(descriptor)
                if not stat.S_ISREG(before.st_mode):
                    raise OSError("Expected a regular input file.")
                with os.fdopen(descriptor, "rb", closefd=False) as stream:
                    self.raw[owner] = stream.read()
                after = os.fstat(descriptor)
                if self.file_state(before) != self.file_state(after):
                    raise OSError("Input changed while being read.")
                self.file_states[owner] = self.file_state(after)
            finally:
                os.close(descriptor)
        raw = self.raw[owner]
        label = owner.relative_to(self.root).as_posix() if owner.is_relative_to(self.root) else owner.as_posix()
        self.digests[label] = hashlib.sha256(raw).hexdigest()
        return raw

    def verify_stable(self) -> None:
        """Refuse mixed observations without rereading instruction bytes or retrying."""
        if self.engine_location.resolve() != self.engine_owner:
            raise OSError("Executing engine identity changed during measurement.")
        for path, expected in self.file_states.items():
            if self.file_state(path.stat()) != expected:
                raise OSError("Input changed during measurement: " + str(path))
        for path, owner in self.aliases.items():
            if self.resolve(path) != self.root / owner:
                raise OSError("Instruction link changed during measurement: " + path)
        for path, expected in list(self.directory_states.items()):
            if self.entries(path) != expected:
                raise OSError("Instruction inventory changed during measurement: " + path)

    def digest(self) -> str:
        contents = "".join(f"{path}\t{digest}\n" for path, digest in sorted(self.digests.items()))
        return hashlib.sha256(contents.encode("utf-8")).hexdigest()


Region = tuple[int, int]


def merge_regions(regions: list[Region]) -> list[Region]:
    merged: list[Region] = []
    for start, end in sorted(regions):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def regions_cover(cover: list[Region], requested: list[Region]) -> bool:
    return all(any(left <= start and end <= right for left, right in cover) for start, end in requested)


@dataclass(frozen=True)
class Edge:
    entry: LoadEntry
    regions: tuple[Region, ...]


class InstructionGraph:
    """Share parsed edges and region coverage across checks and measurement consumers."""

    def __init__(self, sources: SourceInputs) -> None:
        self.sources = sources
        self.root = sources.root
        self.edges: dict[str, list[Edge]] = {}
        self.declarations: dict[str, LoadDeclaration] = {}
        self.issues: dict[str, list[Finding]] = {}
        self.modes: dict[str, str | None] = {}
        self.registry_errors: dict[str | None, list[LoadError]] = {}
        self.registry = condition_registry(self.root, sources=sources, errors=self.registry_errors)
        self.parse()
        self.cycles, self.cycle_findings = self.find_cycles()

    def add(self, owner: str, item: Finding) -> None:
        self.issues.setdefault(owner, []).append(item)

    def parse(self) -> None:
        for relative in self.sources.paths:
            if relative in self.sources.errors:
                self.add(relative, self.sources.errors[relative].finding(relative))
                continue
            source = self.sources.files[relative]
            if is_rule(relative):
                lines = lines_of(source.text)
                end = front_matter_end(lines)
                modes = [] if end is None else [line[5:].strip() for line in lines[1:end] if line.startswith("load:")]
                if len(modes) == 1 and modes[0].startswith('"'):
                    try:
                        modes[0] = json.loads(modes[0])
                    except ValueError:
                        pass
                mode = modes[0] if len(modes) == 1 and modes[0] in ("always", "on-demand") else None
                self.modes[relative] = mode
                if mode is None:
                    self.add(relative, finding("rule-load-mode-invalid", relative,
                                              "Rule requires load: always or load: on-demand."))
            if relative.startswith("harness/"):
                continue
            try:
                semantic_errors: list[LoadError] = []
                declaration = parse_load_declaration(source.text, relative, require_citation=False, errors=semantic_errors)
                for error in semantic_errors:
                    self.add(relative, error.finding(relative))
                if declaration is None:
                    continue
                declaration = replace(declaration,
                    mandatory=tuple(replace(entry, path=self.sources.identity(entry.path)) for entry in declaration.mandatory),
                    conditional=tuple(replace(entry, path=self.sources.identity(entry.path)) for entry in declaration.conditional))
                self.declarations[relative] = declaration
                for entry in declaration.conditional:
                    for feature, _, value in condition_terms(entry.condition, entry.line):
                        errors = self.registry_errors.get(None, []) + self.registry_errors.get(feature, [])
                        if errors:
                            for error in errors:
                                self.add(relative, error.finding(relative))
                        elif feature not in self.registry:
                            self.add(relative, finding("condition-feature-unknown", relative, f"Unknown feature {feature}.", entry.line))
                        elif value not in self.registry[feature]:
                            self.add(relative, finding("condition-value-unknown", relative,
                                                       f"Unknown value {value} for {feature}.", entry.line))
                if not (is_rule(relative) or relative.startswith("workflows/")):
                    continue
                self.edges[relative] = []
                for entry in (*declaration.mandatory, *declaration.conditional):
                    regions: list[Region] = []
                    try:
                        target = self.sources.read(entry.path)
                        if entry.sections is None:
                            regions = [(1, len(lines_of(target.text)))]
                        else:
                            for selector in entry.sections:
                                matches = resolve_sections(target.text, selector)
                                if len(matches) != 1:
                                    self.add(relative, finding("section-ambiguous" if matches else "section-missing", relative,
                                                              f"Expected one target section: {selector}.", entry.line))
                                else:
                                    regions.append((matches[0].start, matches[0].end))
                    except LoadError as error:
                        if error.code == "target-missing" and entry.path not in self.sources.paths:
                            error = LoadError(error.code, entry.line, f"Target {entry.path} is unavailable.")
                        self.add(relative, error.finding(relative))
                    self.edges[relative].append(Edge(entry, tuple(merge_regions(regions))))
            except LoadError as error:
                self.add(relative, error.finding(relative))

    def find_cycles(self) -> tuple[list[list[str]], list[Finding]]:
        states: dict[str, int] = {}
        cycles: list[list[str]] = []
        found: set[tuple[str, ...]] = set()
        issues: list[Finding] = []
        for origin in sorted(self.sources.paths):
            if states.get(origin):
                continue
            stack = [origin]
            positions = {origin: 0}
            frames = [iter(self.edges.get(origin, []))]
            states[origin] = 1
            while frames:
                edge = next(frames[-1], None)
                if edge is None:
                    states[stack[-1]] = 2
                    positions.pop(stack.pop())
                    frames.pop()
                    continue
                target = edge.entry.path
                if states.get(target) == 1:
                    cycle = stack[positions[target]:] + [target]
                    if tuple(cycle) not in found:
                        found.add(tuple(cycle))
                        cycles.append(cycle)
                        issues.append(finding("cycle", stack[-1], " → ".join(cycle), edge.entry.line))
                elif not states.get(target):
                    states[target] = 1
                    positions[target] = len(stack)
                    stack.append(target)
                    frames.append(iter(self.edges.get(target, [])))
        return cycles, issues

    def allowed(self, edge: Edge, mode: str, features: Mapping[str, str], condition: str | None = None) -> bool:
        if edge.entry.condition is None:
            return True
        if mode == "upper":
            return True
        if mode == "selected":
            return evaluate_condition(edge.entry.condition, features) is not False
        return condition is not None and edge.entry.condition == condition

    def reach(self, origins: set[str], mode: str, features: Mapping[str, str] | None = None,
              condition: str | None = None) -> set[str]:
        origins = {self.sources.identity(path) for path in origins}
        seen = set(origins)
        pending = list(sorted(origins, reverse=True))
        while pending:
            path = pending.pop()
            for edge in self.edges.get(path, []):
                if edge.entry.path not in seen and self.allowed(edge, mode, features or {}, condition):
                    seen.add(edge.entry.path)
                    pending.append(edge.entry.path)
        return seen

    def coverage(self, origins: set[str], *, condition: str | None = None) -> dict[str, list[Region]]:
        origins = {self.sources.identity(path) for path in origins}
        reached = self.reach(origins, "mandatory", condition=condition)
        regions = {path: [(1, len(lines_of(self.sources.files[path].text)))]
                   for path in origins if path in self.sources.files}
        for path in sorted(reached):
            for edge in self.edges.get(path, []):
                if self.allowed(edge, "mandatory", {}, condition):
                    regions.setdefault(edge.entry.path, []).extend(edge.regions)
        return {path: merge_regions(items) for path, items in regions.items()}

    def always_origins(self, harness: str) -> set[str]:
        return {path for path, mode in self.modes.items() if mode == "always"} | {
            f"harness/{harness}/always-on.md"}

    def always(self, harness: str) -> set[str]:
        return self.reach(self.always_origins(harness), "mandatory")

    def resolve_span(self, span: str) -> list[str]:
        name = span.split(" → ", 1)[0]
        candidates: list[str] = []
        if name.startswith("rules/"):
            candidates = [name] if LOAD_PATH.fullmatch(name) else []
        elif name.startswith("rule-"):
            candidates = [f"rules/{name[5:]}.md"]
        elif name.startswith("ref-"):
            candidates = [f"rules/reference/{name[4:]}.md"]
        elif name.startswith("principle-"):
            candidates = [f"principles/{name[10:]}.md"]
        elif re.fullmatch(STEM, name):
            candidates = [f"rules/{name}.md", f"principles/{name}.md"]
        return list(dict.fromkeys(self.sources.identity(path) for path in candidates
                                  if path in self.sources.names or path in self.sources.paths))

    def commands(self, relative: str) -> list[tuple[int, list[str]]]:
        source = self.sources.files.get(relative)
        if source is None:
            return []
        result = []
        for number, line in body_lines(source.text):
            spans = re.findall(r"`([^`]+)`", line)
            prose = re.sub(r"`[^`]*`", "", line)
            if not re.search(r"\b(load|loads|loaded|loading|read|reads|reading)\b", prose, re.IGNORECASE):
                continue
            for span in spans:
                targets = self.resolve_span(span)
                if targets:
                    result.append((number, targets))
        return result

    def graph_findings(self, upper: set[str], harnesses: list[str]) -> list[Finding]:
        check_only = {"loads-not-cited", "reference-loads-forbidden"}
        items = [row for path, rows in self.issues.items() if path in upper or is_rule(path) and (
            self.modes.get(path) is None) for row in rows if row["code"] not in check_only]
        items.extend(row for row in self.sources.scan_findings if not row["path"] or
                     not row["path"].startswith("harness/") or row["path"].split("/")[1] in harnesses)
        for cycle, row in zip(self.cycles, self.cycle_findings):
            if cycle[0] in upper:
                items.append(row)
        return sorted_findings(items)


REPORT_PATH = "rules/contract-reports.md"
REPORT_FIELDS = {
    "RED": "Boundary | Task | Outcome | Mode | Test level | Acceptance criteria | Tests | Command | Expected | Observed | Test commit | Findings | Blockers | Decisions needed | Evidence | Next",
    "GREEN": "Boundary | Task | Outcome | Changes | Frozen tests | Acceptance criteria | Checks | Uncovered criteria | Findings | Blockers | Decisions needed | Evidence | Next",
    "Check": "Boundary | Task | Outcome | Scope | Inputs | Acceptance criteria | Checks | Verified obligations | Unverified obligations | Findings | Verdict | Blockers | Decisions needed | Evidence | Next",
    "Completion": "Boundary | Task | Outcome | Last verified revision | Completed obligations | Remaining limitations | Branch | Pull request | Findings | Blockers | Decisions needed | Evidence | Next",
}
REPORT_SHARED = (
    "Report values: none | unknown — <reason> | not applicable — <reason>",
    "Never elide in a report: deltas, branch instructions, errors, acceptance evidence.",
    "Delta block: a fenced code block with info string delta, complete and unabridged; reject one that is unterminated, has a line that is only ... or …, or contains [truncated] or [omitted].",
    "Evidence reference: EVIDENCE <path> | <scope> | sha256:<64 lowercase hex> | format:<name>@<version>",
    "Evidence formats: text@1",
    "Unverified evidence: a reference that fails verification is unavailable evidence, never a pass; reload the original or re-run the check.",
    'Verify with: bash "$ORCHESTRAIL_HOME/scripts/measure-context.sh" evidence verify "<reference line>" --work <WORK_DIR> --task <task directory>',
    "Unavailable verifier: if the command cannot run or exits with any status other than 0, the evidence is unavailable.",
)
BOUNDARIES = {
    "atomic-execution-tests": "RED", "atomic-execution-implement": "GREEN",
    "atomic-validation-check": "Check", "atomic-validation-close": "Completion",
}


def report_findings(graph: InstructionGraph) -> list[Finding]:
    items: list[Finding] = []
    source = graph.sources.files.get(REPORT_PATH)
    if source is None:
        if REPORT_PATH not in graph.sources.errors:
            items.append(finding("report-form-anchor-invalid", REPORT_PATH, "Canonical report forms are unavailable."))
    source_text = source.text if source else ""
    anchors = {f"## {boundary} report": (f"Report fields — {boundary}: {fields}",)
               for boundary, fields in REPORT_FIELDS.items()}
    anchors["## Consuming reports"] = REPORT_SHARED
    for heading, lines in anchors.items() if source else ():
        regions = resolve_sections(source_text, heading)
        present = {line for number, line in body_lines(source_text)
                   if len(regions) == 1 and regions[0].start < number <= regions[0].end}
        for line in lines:
            if line not in present:
                items.append(finding("report-form-anchor-invalid", REPORT_PATH,
                                     f"Required verbatim anchor under {heading}: {line}",
                                     regions[0].start if len(regions) == 1 else None))
    for identifier, boundary in BOUNDARIES.items():
        path = f"workflows/{identifier}.md"
        if path not in graph.sources.files:
            if path not in graph.sources.errors:
                items.append(finding("report-form-missing", path, "Required boundary workflow is unavailable."))
            continue
        needed = [f"## {boundary} report", "## Consuming reports"]
        uncovered = []
        cover = graph.coverage({path}).get(graph.sources.identity(REPORT_PATH), [])
        for heading in needed:
            regions = resolve_sections(source_text, heading)
            if len(regions) == 1 and not regions_cover(cover, [(regions[0].start, regions[0].end)]):
                uncovered.append(heading)
        if uncovered:
            items.append(finding("report-form-missing", path,
                                 "Mandatory coverage required for " + ", ".join(sorted(set(uncovered)))))
    for identifier, boundary in {**BOUNDARIES, "spec-run": "Consuming"}.items():
        path = f"workflows/{identifier}.md"
        workflow = graph.sources.files.get(path)
        if workflow is None:
            continue
        heading = "## Consuming reports" if boundary == "Consuming" else f"## {boundary} report"
        citation = f"`contract-reports → {heading}`"
        if not any(citation in line for _, line in body_lines(workflow.text)):
            items.append(finding("report-form-not-cited", path, "Cite " + citation + "."))
    return items


def source_findings(graph: InstructionGraph) -> list[Finding]:
    sources = graph.sources
    items = [row for rows in graph.issues.values() for row in rows]
    items.extend(sources.scan_findings)
    items.extend(finding("reference-name-invalid", path, "Reference must have a lowercase stem and no nested directory.")
                 for path in sources.names if path.startswith("rules/reference/")
                 and re.fullmatch(rf"rules/reference/{STEM}\.md", path) is None)
    items.extend(graph.cycle_findings)
    for errors in graph.registry_errors.values():
        items.extend(error.finding(RUNTIME_PATH) for error in errors)
    if RUNTIME_PATH not in sources.errors:
        items.extend(validate_runtime_contract(graph.root, sources=sources))
    items.extend(report_findings(graph))
    always = {harness: graph.always(harness) for harness in sources.harnesses}
    common = set.intersection(*always.values()) if always else set()
    upper: set[str] = set().union(*(graph.reach(graph.always_origins(harness), "upper") for harness in sources.harnesses))
    cited: set[str] = set()
    for path, declaration in graph.declarations.items():
        if is_rule(path) or path.startswith("workflows/"):
            cited.update(entry.path for entry in (*declaration.mandatory, *declaration.conditional))
    for path in sources.paths:
        source = sources.files.get(path)
        if source is None:
            continue
        reference = path.startswith("rules/reference/")
        workflow = path.startswith("workflows/")
        rule = is_rule(path)
        if workflow:
            upper.update(graph.reach({path}, "upper"))
            if Path(path).stem.startswith("ref-"):
                items.append(finding("ref-skill-collision", path, "Workflow names cannot start with ref-."))
            if not any(CITATION in line for _, line in body_lines(source.text)):
                items.append(finding("loads-not-cited", path, "Cite " + CITATION + "."))
        if workflow or rule:
            for _, line in body_lines(source.text):
                for span in re.findall(r"`([^`]+)`", line):
                    cited.update(graph.resolve_span(span))
        if rule and source.words > 700:
            items.append(finding("rule-size-exceeded", path, f"Rule has {source.words} words; limit is 700."))
        if reference and re.fullmatch(rf"rules/reference/{STEM}\.md", path) is None:
            continue
        commands = graph.commands(path)
        if reference:
            if "**stop**" in source.text:
                items.append(finding("reference-stop-marker", path, "References cannot contain stop markers."))
            has_loads = re.search(r"(?m)^loads:", source.text) is not None
            if has_loads:
                # The declaration parser may already have emitted this finding.
                if not any(row["code"] == "reference-loads-forbidden" for row in graph.issues.get(path, [])):
                    items.append(finding("reference-loads-forbidden", path, "References cannot declare loads."))
            lines = lines_of(source.text)
            end = front_matter_end(lines)
            metadata = [] if end is None else lines[1:end]
            if end is not None and has_loads:
                excluded = {index for start in range(1, end) if lines[start].startswith("loads:")
                            for index in range(start, block_extent(lines, start, end))}
                metadata = [line for index, line in enumerate(lines[1:end], 1) if index not in excluded]
            valid = len(metadata) == 1 and re.fullmatch(r"description: \S.*", metadata[0]) is not None
            if not valid:
                items.append(finding("reference-front-matter-invalid", path, "Reference front matter contains only description."))
            if commands:
                items.append(finding("reference-load-command", path, "References cannot contain instruction load commands.", commands[0][0]))
                items.extend(finding("instruction-source-ambiguous", path,
                                     "Name resolves to both a rule and a principle.", number)
                             for number, targets in commands if len(targets) > 1)
        elif workflow or rule or path.endswith("/always-on.md"):
            declaration = graph.declarations.get(path)
            declared = set() if declaration is None else {entry.path for entry in (*declaration.mandatory, *declaration.conditional)}
            for number, targets in commands:
                if len(targets) > 1:
                    items.append(finding("instruction-source-ambiguous", path,
                                         "Name resolves to both a rule and a principle.", number))
                elif path.endswith("/always-on.md"):
                    if targets[0] not in always.get(path.split("/")[1], set()):
                        items.append(finding("always-on-load-unreachable", path,
                                             "Target is outside this harness's always-on set: " + targets[0], number))
                elif targets[0] not in declared and targets[0] not in common:
                    items.append(finding("textual-load-undeclared", path,
                                         "Declare instruction target " + targets[0] + ".", number))
    for path in sources.paths:
        if re.fullmatch(rf"rules/reference/{STEM}\.md", path) and path not in cited:
            items.append(finding("reference-orphan", path, "No top-level rule or workflow cites this reference."))
        if graph.modes.get(path) == "on-demand" and path not in upper:
            items.append(finding("rule-unreachable", path, "Rule is outside every workflow upper bound and always-on set."))
    for harness, reached in always.items():
        path = f"harness/{harness}/always-on.md"
        named = {target for _, targets in graph.commands(path) for target in targets if len(targets) == 1}
        if path in sources.files:
            for rule, mode in graph.modes.items():
                if mode == "always" and rule not in named:
                    items.append(finding("always-on-rule-not-named", rule, f"Harness {harness} does not name this always-on rule."))
        words = sum(sources.files[name].words for name in reached if name in sources.files)
        if words > 6000:
            items.append(finding("always-on-size-exceeded", path, f"Harness {harness} has {words} always-on words; limit is 6000."))
    return sorted_findings(items)


# Keep Git reads aligned with the isolation contract in audit-instructions.py.
# The empty tree of each object format, keyed by the value of extensions.objectFormat.
EMPTY_TREES = {"sha1": "4b825dc642cb6eb9a060e54bf8d69288fbee4904",
               "sha256": "6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321"}
# Every setting below is one that a git too old to know it ignores instead of rejecting,
# so an older git still answers; only the guarantee the setting adds is lost. The
# attribute source (GIT_ATTR_SOURCE) is added per repository, because its empty tree
# depends on the object format.
GIT_READ_ENVIRONMENT = {"LC_ALL": "C", "GIT_OPTIONAL_LOCKS": "0", "GIT_PAGER": "cat",
                        "PAGER": "cat", "GIT_NO_LAZY_FETCH": "1", "GIT_ATTR_NOSYSTEM": "1"}
# Configuration that would otherwise let git start a program the repository names, read
# attributes that select a filter driver, or need an object a partial clone lacks.
GIT_INERT_CONFIGURATION = ("-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
                           "-c", "core.attributesFile=/dev/null",
                           "-c", "status.renames=false")
# Settings that make a filter driver run nothing, applied to each driver that the
# repository's info/attributes file names, because git reads that file in any case.
BLANK_FILTER_SETTINGS = (("clean", ""), ("process", ""), ("required", "false"))
# git separates attribute tokens by space, tab, CR and LF only.
FILTER_ATTRIBUTE_RE = re.compile(r"(?<![^ \t\r\n])filter=([^ \t\r\n\x00]+)")
# git ignores an attributes line of 2048 bytes or more and an attributes file of 100 MiB
# or more; a line of exactly 2048 bytes is still read here, which only blanks more.
ATTRIBUTE_LINE_LIMIT = 2048
ATTRIBUTE_FILE_LIMIT = 100 * 1024 * 1024
# Bounds on the blanked names that keep the environment of every git read small.
BLANKED_NAME_LIMIT = 1000
BLANKED_BYTES_LIMIT = 64 * 1024
# Bound on the `.git` file, `commondir`, HEAD and the repository configuration read here.
GIT_METADATA_LIMIT = 1024 * 1024
# The start of a detached HEAD as git accepts it: the hexadecimal digits of the shortest
# object name.
HEAD_OBJECT_RE = re.compile(r"[0-9a-fA-F]{40}")
CONFIG_SECTION_RE = re.compile(r'\[\s*([A-Za-z0-9.-]+)\s*("(?:[^"\\]|\\.)*")?\s*\]')
CONFIG_ENTRY_RE = re.compile(r"([A-Za-z][A-Za-z0-9-]*)\s*(?:=\s*(.*))?")


def read_git_metadata(path: Path, limit: int, inputs: SourceInputs | None = None) -> bytes | None:
    """A regular file of fewer than limit bytes, links followed as git follows them; None
    when it is absent, not a regular file, too large or unreadable. Anything that is not a
    regular file before it is opened, such as a device node or a first-in first-out entry,
    is never opened, and the opened file is checked again."""
    try:
        owner = path.resolve()
        current = os.stat(owner)
        if not stat.S_ISREG(current.st_mode) or current.st_size >= limit:
            return None
        if inputs is not None and owner in inputs.raw:
            if inputs.file_states[owner] != inputs.file_state(current):
                raise RuntimeError("Git provenance input changed during measurement.")
            return inputs.raw[owner]
        descriptor = os.open(owner, os.O_RDONLY | os.O_NONBLOCK)
    except (OSError, ValueError):
        return None
    with os.fdopen(descriptor, "rb") as handle:
        try:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size >= limit:
                return None
            data = handle.read(limit)
            after = os.fstat(handle.fileno())
            if SourceInputs.file_state(info) != SourceInputs.file_state(after):
                raise RuntimeError("Git provenance input changed while being read.")
            if inputs is not None:
                inputs.raw[owner] = data
                inputs.file_states[owner] = inputs.file_state(after)
                label = owner.relative_to(inputs.root).as_posix() if owner.is_relative_to(inputs.root) else owner.as_posix()
                inputs.digests[label] = hashlib.sha256(data).hexdigest()
            return data
        except OSError:
            return None



def metadata_text(data: bytes) -> str:
    """The text git takes from a one-line metadata file: up to a NUL, without trailing CR
    and LF characters; other trailing white space belongs to the text."""
    return data.split(b"\0", 1)[0].decode("utf-8", "surrogateescape").rstrip("\r\n")



def git_common_directory(root: Path, inputs: SourceInputs | None = None) -> Path | None:
    """The repository directory that holds info/ and the configuration for the root's
    `.git` directory or file; None when there is none or it cannot be read."""
    dot_git = root / ".git"
    try:
        is_directory = stat.S_ISDIR(os.stat(dot_git).st_mode)
    except (OSError, ValueError):
        return None
    if is_directory:
        git_directory = dot_git
    else:
        data = read_git_metadata(dot_git, GIT_METADATA_LIMIT, inputs)
        if data is None or not data.startswith(b"gitdir: "):
            return None
        target = metadata_text(data[len(b"gitdir: "):])
        if not target:
            return None
        git_directory = root / target
    common = read_git_metadata(git_directory / "commondir", GIT_METADATA_LIMIT, inputs)
    target = metadata_text(common) if common is not None else ""
    return git_directory / target if target else git_directory



def head_names_a_commit(git_directory: Path, inputs: SourceInputs | None = None) -> bool:
    """Whether HEAD is a regular file, links followed, that names a ref below refs/ or an
    object name, as git requires of a repository."""
    data = read_git_metadata(git_directory / "HEAD", GIT_METADATA_LIMIT, inputs)
    if data is None:
        return False
    text = metadata_text(data)
    if text.startswith("ref:"):
        return text[len("ref:"):].lstrip().startswith("refs/")
    return HEAD_OBJECT_RE.match(text) is not None



def root_holds_repository(root: Path, inputs: SourceInputs | None = None) -> bool:
    """Whether git takes the root's own `.git` entry as its repository: a `.git` file, which
    git reads or rejects without looking further, or a `.git` directory with a HEAD that
    git accepts and a common directory holding `objects` and `refs` directories. For any
    other root git would look for a repository above it."""
    dot_git = root / ".git"
    try:
        mode = os.stat(dot_git).st_mode
    except (OSError, ValueError):
        return False
    if stat.S_ISREG(mode):
        return True
    if not stat.S_ISDIR(mode) or not head_names_a_commit(dot_git, inputs):
        return False
    common = git_common_directory(root, inputs)
    return common is not None and all(is_directory(common / name)
                                      for name in ("objects", "refs"))



def is_directory(path: Path) -> bool:
    """Whether path is a directory, links followed."""
    try:
        return stat.S_ISDIR(os.stat(path).st_mode)
    except (OSError, ValueError):
        return False



def config_value(text: str) -> str:
    """A configuration value without its quotes and its trailing comment."""
    kept: list[str] = []
    quoted = False
    for character in text:
        if character == '"':
            quoted = not quoted
        elif character in "#;" and not quoted:
            break
        else:
            kept.append(character)
    return "".join(kept).strip()



def object_format(common: Path, inputs: SourceInputs | None = None) -> str | None:
    """The repository's extensions.objectFormat, `sha1` when it is unset or there is no
    configuration file; None when the configuration cannot be read or names a format
    without a known empty tree."""
    config = common / "config"
    if not os.path.lexists(config):
        return "sha1"
    data = read_git_metadata(config, GIT_METADATA_LIMIT, inputs)
    if data is None:
        return None
    value = "sha1"
    section: str | None = None
    for raw in data.decode("utf-8", "surrogateescape").splitlines():
        line = raw.strip()
        header = CONFIG_SECTION_RE.match(line)
        if header is not None:
            section = header.group(1).lower() if header.group(2) is None else None
            line = line[header.end():].strip()
        if section != "extensions" or not line or line[0] in "#;":
            continue
        entry = CONFIG_ENTRY_RE.fullmatch(line)
        if entry is not None and entry.group(1).lower() == "objectformat":
            value = config_value(entry.group(2) or "")
    return value if value in EMPTY_TREES else None



def information_attribute_filters(common: Path, inputs: SourceInputs | None = None) -> list[str]:
    """The filter driver names that the repository's info/attributes file sets, macros
    included, each line read up to its first NUL as git reads it, within git's own line
    and file limits, and kept within the blanking bounds in name order; empty when the
    file is absent or cannot be read."""
    data = read_git_metadata(common / "info" / "attributes", ATTRIBUTE_FILE_LIMIT, inputs)
    if data is None:
        return []
    names: set[str] = set()
    for raw in data.split(b"\n"):
        line = raw.split(b"\0", 1)[0]
        if len(line.rstrip(b"\r")) <= ATTRIBUTE_LINE_LIMIT:
            text = line.decode("utf-8", "surrogateescape")
            names.update(found.group(1) for found in FILTER_ATTRIBUTE_RE.finditer(text))
    kept: list[str] = []
    used = 0
    for name in sorted(names):
        size = len(os.fsencode(name))
        if len(kept) == BLANKED_NAME_LIMIT or used + size > BLANKED_BYTES_LIMIT:
            break
        kept.append(name)
        used += size
    return kept



def blank_filter_environment(names: Sequence[str]) -> dict[str, str]:
    """Command-line scope configuration, by environment so that no name is parsed, that
    gives each named filter driver no clean or process program and makes it optional."""
    pairs = [(f"filter.{name}.{key}", value) for name in names
             for key, value in BLANK_FILTER_SETTINGS]
    if not pairs:
        return {}
    environment = {"GIT_CONFIG_COUNT": str(len(pairs))}
    for index, (key, value) in enumerate(pairs):
        environment[f"GIT_CONFIG_KEY_{index}"] = key
        environment[f"GIT_CONFIG_VALUE_{index}"] = value
    return environment



def git_environment(root: Path, inputs: SourceInputs | None = None) -> dict[str, str]:
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("GIT_")}
    environment.update(GIT_READ_ENVIRONMENT)
    common = git_common_directory(root, inputs)
    if common is not None:
        found_format = object_format(common, inputs)
        if found_format is not None:
            environment["GIT_ATTR_SOURCE"] = EMPTY_TREES[found_format]
        environment.update(blank_filter_environment(information_attribute_filters(common, inputs)))
    return environment



def source_revision(root: Path, *, inputs: SourceInputs | None = None) -> tuple[str | None, bool | None]:
    if not root_holds_repository(root, inputs):
        return None, None
    environment = git_environment(root, inputs)
    prefix = ["git", "--no-pager", *GIT_INERT_CONFIGURATION, "-C", str(root)]
    try:
        revision = subprocess.run([*prefix, "rev-parse", "--verify", "HEAD"], cwd=root, env=environment,
                                  stdin=subprocess.DEVNULL,
                                  capture_output=True, text=True, check=False)
        if revision.returncode:
            return None, None
        status = subprocess.run([*prefix, "status", "--porcelain", "--untracked-files=all", "--",
                                 "rules", "workflows", "principles", "harness"], cwd=root, env=environment,
                                stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, check=False)
        return revision.stdout.strip(), bool(status.stdout) if not status.returncode else None
    except OSError:
        return None, None


def check_record(graph: InstructionGraph) -> dict:
    findings = source_findings(graph)
    revision, dirty = source_revision(graph.root, inputs=graph.sources)
    if (revision, dirty) != graph.sources.provenance:
        raise OSError("Source provenance changed during measurement.")
    graph.sources.verify_stable()
    return {
        "schema_version": 1, "counter_version": 1, "source_revision": revision,
        "inputs_digest": graph.sources.digest(), "passed": not findings, "findings": findings,
        "rules": [{"path": path, "load": mode, "words": graph.sources.files[path].words}
                  for path, mode in sorted(graph.modes.items())],
        "harnesses": [{"harness": harness, "always_on_words": sum(graph.sources.files[path].words
                       for path in graph.always(harness) if path in graph.sources.files)}
                      for harness in graph.sources.harnesses],
    }


def measurement_result(graph: InstructionGraph, workflow: str, harness: str,
                       features: Mapping[str, str], complete: bool) -> dict:
    sources = graph.sources
    workflow = sources.identity(workflow)
    always = graph.always(harness)
    origins = graph.always_origins(harness) | {workflow}
    sets = {"always_on": always, "mandatory": graph.reach(origins, "mandatory"),
            "selected": graph.reach(origins, "selected", features), "upper_bound": graph.reach(origins, "upper")}
    sets["conditional"] = sets["upper_bound"] - sets["mandatory"]
    result: dict = {"harness": harness}
    for name, paths in sets.items():
        result[name + "_words"] = sum(sources.files[path].words for path in paths if path in sources.files) if complete else None
        result[name + "_bytes"] = sum(len(sources.files[path].raw) for path in paths if path in sources.files) if complete else None
    reasons: dict[str, list[dict]] = {path: [] for path in sets["upper_bound"]}
    for path in sorted(always):
        reasons[path].append({"kind": "always-on", "from": None, "condition_id": None, "backing_lines": []})
    reasons[workflow].append({"kind": "mandatory", "from": None, "condition_id": None, "backing_lines": []})
    coverage = graph.coverage(origins)
    for path in sorted(sets["upper_bound"]):
        commands = graph.commands(path)
        for edge in graph.edges.get(path, []):
            entry = edge.entry
            if entry.condition is None:
                kind = "mandatory"
            else:
                if edge.regions and regions_cover(coverage.get(entry.path, []), list(edge.regions)):
                    continue
                value = evaluate_condition(entry.condition, features)
                kind = "conditional-unknown" if value is None else "conditional-true" if value else "conditional-false"
            cause = {"kind": kind, "from": path, "condition_id": entry.condition_id,
                     "backing_lines": sorted({number for number, targets in commands if targets == [entry.path]})}
            if cause not in reasons[entry.path]:
                reasons[entry.path].append(cause)
    result["files"] = [{"path": path, "sha256": sources.files[path].sha256, "bytes": len(sources.files[path].raw),
                        "words": sources.files[path].words, "reasons": reasons[path]}
                       for path in sorted(sets["upper_bound"]) if path in sources.files]
    return result


def measure_record(graph: InstructionGraph, workflow: str, harnesses: list[str], features: dict[str, str],
                   manifest: Path | None = None) -> dict:
    path = f"workflows/{workflow}.md"
    upper = graph.reach({path}, "upper") | set().union(*(
        graph.reach(graph.always_origins(harness) | {path}, "upper") for harness in harnesses))
    findings = graph.graph_findings(upper, harnesses)
    revision, dirty = source_revision(graph.root, inputs=graph.sources)
    if (revision, dirty) != graph.sources.provenance:
        raise OSError("Source provenance changed during measurement.")
    manifest_digest = manifest_revision = None
    if manifest is not None:
        raw = graph.sources.extra(manifest)
        manifest_digest = hashlib.sha256(raw).hexdigest()
        try:
            document = json.loads(raw)
        except (ValueError, UnicodeError):
            document = None
        if isinstance(document, dict):
            manifest_revision = document.get("source_revision")
            if manifest_revision is None and isinstance(document.get("source"), dict):
                manifest_revision = document["source"].get("commit")
            if not isinstance(manifest_revision, str):
                manifest_revision = None
    engine_digest = graph.sources.engine_digest
    graph.sources.verify_stable()
    return {
        "schema_version": 1, "counter_version": 1, "engine_sha256": engine_digest, "workflow_id": workflow,
        "source_revision": revision, "source_dirty": dirty, "deployed_manifest_digest": manifest_digest,
        "deployed_manifest_revision": manifest_revision, "inputs_digest": graph.sources.digest(),
        "features": dict(sorted(features.items())), "complete": not findings, "findings": findings,
        "cycles": [cycle for cycle in graph.cycles if cycle[0] in upper],
        "results": [measurement_result(graph, path, harness, features, not findings) for harness in harnesses],
    }


COUNT_KEYS = {f"{kind}_{unit}" for kind in ("always_on", "mandatory", "selected", "conditional", "upper_bound")
              for unit in ("words", "bytes")}
MEASUREMENT_KEYS = {"schema_version", "counter_version", "engine_sha256", "workflow_id", "source_revision",
                    "source_dirty", "deployed_manifest_digest", "deployed_manifest_revision", "inputs_digest",
                    "features", "complete", "findings", "cycles", "results"}


def strict_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def invalid_constant(value: str) -> None:
    raise ValueError("Invalid JSON constant: " + value)


def read_record(path: Path) -> dict:
    descriptor = os.open(path.resolve(), os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError("Expected a regular record file.")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read()
    finally:
        os.close(descriptor)
    try:
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object, parse_constant=invalid_constant)
    except UnicodeError as error:
        raise ValueError("Record must be UTF-8 JSON.") from error
    if not isinstance(record, dict) or type(record.get("schema_version")) is not int or record["schema_version"] != 1:
        raise ValueError("Expected a schema_version 1 measurement record.")
    validate_record(record)
    return record


def validate_record(record: dict) -> None:
    """Reject malformed record shapes before evaluating comparability conditions."""
    def require(valid: bool) -> None:
        if not valid:
            raise ValueError("Invalid measurement record shape.")

    def nullable_string(value: object) -> bool:
        return value is None or isinstance(value, str)

    require(set(record) == MEASUREMENT_KEYS)
    require(type(record["counter_version"]) is int)
    require(type(record["complete"]) is bool)
    require(record["source_dirty"] is None or type(record["source_dirty"]) is bool)
    for key in ("engine_sha256", "inputs_digest", "workflow_id"):
        require(isinstance(record[key], str))
    for key in ("engine_sha256", "inputs_digest"):
        require(re.fullmatch(r"[0-9a-f]{64}", record[key]) is not None)
    for key in ("source_revision", "deployed_manifest_digest", "deployed_manifest_revision"):
        require(nullable_string(record[key]))
    require(record["deployed_manifest_digest"] is None or
            re.fullmatch(r"[0-9a-f]{64}", record["deployed_manifest_digest"]) is not None)
    require(isinstance(record["features"], dict) and all(isinstance(key, str) and isinstance(value, str)
            for key, value in record["features"].items()))
    require(isinstance(record["findings"], list))
    for row in record["findings"]:
        require(isinstance(row, dict) and set(row) == {"code", "path", "line", "detail"})
        require(isinstance(row["code"], str) and isinstance(row["detail"], str) and nullable_string(row["path"]))
        require(row["line"] is None or type(row["line"]) is int)
    require(isinstance(record["cycles"], list) and all(isinstance(cycle, list) and
            all(isinstance(path, str) for path in cycle) for cycle in record["cycles"]))
    require(isinstance(record["results"], list))
    seen = set()
    for result in record["results"]:
        require(isinstance(result, dict) and set(result) == COUNT_KEYS | {"harness", "files"})
        require(isinstance(result["harness"], str) and result["harness"] not in seen)
        seen.add(result["harness"])
        for key in COUNT_KEYS:
            require(result[key] is None or type(result[key]) is int and result[key] >= 0)
        require(isinstance(result["files"], list))
        for file in result["files"]:
            require(isinstance(file, dict) and set(file) == {"path", "sha256", "bytes", "words", "reasons"})
            require(isinstance(file["path"], str) and isinstance(file["sha256"], str))
            require(re.fullmatch(r"[0-9a-f]{64}", file["sha256"]) is not None)
            require(type(file["words"]) is int and file["words"] >= 0 and type(file["bytes"]) is int and file["bytes"] >= 0
                    and isinstance(file["reasons"], list))
            for reason in file["reasons"]:
                require(isinstance(reason, dict) and set(reason) == {"kind", "from", "condition_id", "backing_lines"})
                require(reason["kind"] in ("always-on", "mandatory", "conditional-true", "conditional-false", "conditional-unknown"))
                require(nullable_string(reason["from"]) and nullable_string(reason["condition_id"]))
                require(isinstance(reason["backing_lines"], list) and
                        all(type(number) is int and number > 0 for number in reason["backing_lines"]))


def compare_records(before: dict, after: dict) -> dict:
    left = {row["harness"]: row for row in before["results"]}
    right = {row["harness"]: row for row in after["results"]}
    global_reasons = []
    for key, reason in (("engine_sha256", "engine-mismatch"), ("counter_version", "counter-mismatch"),
                        ("workflow_id", "workflow-mismatch")):
        if before[key] != after[key]:
            global_reasons.append(reason)
    if not before["complete"] or not after["complete"]:
        global_reasons.append("incomplete-record")
    revisions = before["source_revision"] is not None and after["source_revision"] is not None
    manifests = before["deployed_manifest_digest"] is not None and after["deployed_manifest_digest"] is not None
    if not revisions:
        global_reasons.append("revision-missing")
    elif before["source_dirty"] is not False or after["source_dirty"] is not False:
        global_reasons.append("dirty-source")
    if not manifests:
        global_reasons.append("manifest-missing")
    elif revisions and any(record["deployed_manifest_revision"] != record["source_revision"] for record in (before, after)):
        global_reasons.append("manifest-revision-mismatch")
    results = []
    for harness in sorted(left.keys() | right.keys()):
        previous, current = left.get(harness), right.get(harness)
        old = previous["mandatory_words"] if previous else None
        new = current["mandatory_words"] if current else None
        reasons = list(global_reasons)
        if previous is None or current is None:
            reasons.append("harness-missing")
        if type(old) is int and old <= 0:
            reasons.append("baseline-zero")
        if previous and any(reason["kind"] == "mandatory" and reason["from"] is not None and (
                reason["from"].startswith("workflows/") or is_rule(reason["from"])) and not reason["backing_lines"]
                for file in previous["files"] for reason in file["reasons"]):
            reasons.append("baseline-edge-unbacked")
        ratio = f"{new}/{old}" if type(old) is int and old > 0 and type(new) is int else None
        # Complete records emitted by this engine always have integer counts.
        if not reasons and ratio is None:
            raise ValueError("Complete comparable records require integer counts.")
        target = "unknown" if reasons else 2 * new <= old
        results.append({"harness": harness, "before_mandatory_words": old, "after_mandatory_words": new,
                        "ratio": ratio, "target_met": target, "reasons": sorted(reasons)})
    targets = [row["target_met"] for row in results]
    target = "unknown" if "unknown" in targets else all(targets)
    return {"schema_version": 1, "workflow_id": before["workflow_id"],
            "before": {key: before[key] for key in ("source_revision", "inputs_digest")},
            "after": {key: after[key] for key in ("source_revision", "inputs_digest")},
            "target_met": target, "results": results}


class EvidenceError(ValueError):
    """An unavailable scope or a malformed reference has an explicit CLI outcome."""

    def __init__(self, code: str, detail: str, status: int) -> None:
        super().__init__(detail)
        self.code = code
        self.status = status


def relative_path(value: object) -> bool:
    return (isinstance(value, str) and bool(value) and not value.startswith("/")
            and ".." not in value.split("/") and not any(char in value for char in "\x00\r\n"))


def heading_selector(value: object) -> bool:
    return isinstance(value, str) and all(re.fullmatch(r"#{1,6} [^\r\n]+", part)
                                          for part in value.split(" → "))


def region_bytes(raw: bytes, region: Region) -> bytes:
    """Slice one-based inclusive LF lines, retaining CR and the exact final newline."""
    offsets = [0]
    for line in raw.split(b"\n"):
        offsets.append(min(len(raw), offsets[-1] + len(line) + 1))
    start, end = region
    return raw[offsets[start - 1]:offsets[end]] if end >= start else b""


def open_beneath(root: Path, path: Path, *, directory: bool = False) -> int:
    """Open a resolved path component by component without following replacement links."""
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    parts = path.relative_to(root).parts
    try:
        for index, part in enumerate(parts):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            if index < len(parts) - 1 or directory:
                flags |= os.O_DIRECTORY
            child = os.open(part, flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def read_regular_bytes(path: Path) -> bytes:
    """Read an explicit JSON input without blocking on special files."""
    descriptor = os.open(path.resolve(), os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise OSError("Expected a regular input file.")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read()
        if SourceInputs.file_state(before) != SourceInputs.file_state(os.fstat(descriptor)):
            raise OSError("Input changed while being read.")
        return raw
    finally:
        os.close(descriptor)


def run_log_path(path: Path, relative: str) -> bool:
    """Recognize run-store files, including aliases and a configured external store."""
    roots = [Path(__file__).resolve().parents[1] / "logs"]
    if location := os.environ.get("ORCHESTRAIL_LOG_ROOT"):
        roots.append(Path(location).resolve())
    elif location := os.environ.get("ORCHESTRAIL_HOME"):
        roots.append(Path(location).resolve() / "logs")
    for candidate in (Path(relative), path):
        parts = candidate.parts
        if candidate.suffix in {".jsonl", ".md"} and any(parts[index:index + 2] == ("logs", "runs")
                                                for index in range(len(parts) - 1)):
            return True
    return path.suffix in {".jsonl", ".md"} and any(path.is_relative_to(root / "runs") for root in roots)


def evidence_scope(path_text: str, scope: str, work: Path | None, task: Path | None) -> bytes:
    base_name, separator, relative = path_text.partition(":")
    bases = {"work": work, "task": task}
    if (not separator or base_name not in bases or bases[base_name] is None
            or not relative_path(relative) or "|" in relative):
        raise EvidenceError("invalid-reference", "Provide a work: or task: relative path and its explicit base.", 2)
    if scope != "file" and (not heading_selector(scope) or " | " in scope):
        raise EvidenceError("invalid-reference", "Scope must be file or an exact referenceable heading path.", 2)
    root = bases[base_name].resolve()
    try:
        path = (root / relative).resolve()
    except (OSError, RuntimeError) as error:
        raise EvidenceError("invalid-path", "Evidence path cannot be resolved safely.", 2) from error
    if not path.is_relative_to(root):
        raise EvidenceError("invalid-path", "Evidence path resolves outside its base.", 2)
    if run_log_path(path, relative):
        raise EvidenceError("invalid-reference", "Run-log files cannot be evidence references.", 2)
    try:
        descriptor = open_beneath(root, path)
    except FileNotFoundError as error:
        raise EvidenceError("file-missing", "Evidence file or base does not exist.", 1) from error
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise OSError("Evidence must be a regular file.")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read()
        if SourceInputs.file_state(before) != SourceInputs.file_state(os.fstat(descriptor)):
            raise OSError("Evidence changed while being read.")
        if (root / relative).resolve() != path or SourceInputs.file_state(path.stat()) != SourceInputs.file_state(before):
            raise OSError("Evidence identity changed while being read.")
    finally:
        os.close(descriptor)
    try:
        text = raw.decode("utf-8")
    except UnicodeError as error:
        raise EvidenceError("invalid-utf8", "Evidence must be strict UTF-8 text.", 1) from error
    if "\x00" in text:
        raise EvidenceError("invalid-text", "Evidence text cannot contain NUL bytes.", 1)
    if scope == "file":
        return raw
    matches = resolve_sections(text, scope)
    if len(matches) != 1:
        raise EvidenceError("section-ambiguous" if matches else "section-missing",
                            "Evidence scope must resolve to exactly one section.", 1)
    return region_bytes(raw, (matches[0].start, matches[0].end))


def evidence_command(args: argparse.Namespace) -> None:
    if args.evidence_command == "make":
        path_text, scope, digest = args.path, args.section or "file", None
        if args.section is not None and (not heading_selector(args.section) or " | " in args.section):
            raise EvidenceError("invalid-reference", "The section option must contain a referenceable heading path.", 2)
    else:
        match = re.fullmatch(r"EVIDENCE ([^\r\n]+) \| ([^\r\n]+) \| sha256:([0-9a-f]{64}) \| format:text@1", args.reference)
        if match is None:
            raise EvidenceError("invalid-reference", "Expected one text@1 evidence reference with a lowercase SHA-256.", 2)
        path_text, scope, digest = match.groups()
    raw = evidence_scope(path_text, scope, args.work, args.task)
    actual = hashlib.sha256(raw).hexdigest()
    if digest is not None and actual != digest:
        raise EvidenceError("hash-mismatch", "Evidence bytes no longer match the reference.", 1)
    if digest is None:
        print(f"EVIDENCE {path_text} | {scope} | sha256:{actual} | format:text@1")


OBLIGATION_KINDS = {"prohibition", "stop", "mandatory-action", "vocabulary"}
EXPLANATORY_KINDS = {"rationale", "example", "history"}
OBLIGATION_FIELDS = {"id", "kind", "statement", "source", "disposition", "destination", "consumers",
                     "load_condition", "verification", "reason", "narrowing"}


def baseline_path(path: str) -> bool:
    parts = path.split("/")
    return ((len(parts) == 2 and parts[0] in {"rules", "workflows", "principles"} and path.endswith(".md"))
            or len(parts) == 3 and parts[0] == "harness" and parts[2] == "always-on.md")


def source_load(source: SourceFile) -> str | None:
    lines = lines_of(source.text)
    end = front_matter_end(lines)
    values = [] if end is None else [line[5:].strip() for line in lines[1:end] if line.startswith("load:")]
    if len(values) != 1:
        return None
    try:
        value = json.loads(values[0]) if values[0].startswith('"') else values[0]
    except ValueError:
        return None
    return value if isinstance(value, str) else None


def obligation_sections(source: SourceFile) -> list[Section]:
    sections = [section for section in heading_regions(source.text) if section.heading.startswith("## ")]
    lines = lines_of(source.text)
    front = front_matter_end(lines)
    start = 1 if front is None else front + 2
    end = sections[0].start - 1 if sections else len(lines)
    return [Section("(preamble)", start, end), *sections]


def read_obligation_map(path: Path) -> dict:
    try:
        record = json.loads(read_regular_bytes(path).decode("utf-8"),
                            object_pairs_hook=strict_object, parse_constant=invalid_constant)
    except UnicodeError as error:
        raise ValueError("Map must be UTF-8 JSON.") from error
    if not isinstance(record, dict) or type(record.get("schema_version")) is not int or record["schema_version"] != 1:
        raise ValueError("Expected a schema_version 1 obligation map.")
    return record


def map_location(value: object, *, source: bool = False) -> bool:
    if not isinstance(value, dict) or not relative_path(value.get("path")) or set(value) - {"path", "section"}:
        return False
    if source:
        return baseline_path(value["path"]) and (value.get("section") == "(preamble)" or
               isinstance(value.get("section"), str) and re.fullmatch(r"## [^\r\n]+", value["section"]) is not None)
    return "section" not in value or heading_selector(value["section"])


def row_errors(row: object, seen: set[str], baseline: SourceInputs, graph: InstructionGraph) -> list[str]:
    """Aggregate field defects into one diagnostic for each row, without short circuiting siblings."""
    if not isinstance(row, dict):
        return ["row must be an object"]
    errors = []
    required = OBLIGATION_FIELDS - {"narrowing", "destination"}
    if missing := required - set(row):
        errors.append("missing fields " + ", ".join(sorted(missing)))
    if extra := set(row) - OBLIGATION_FIELDS:
        errors.append("unknown fields " + ", ".join(sorted(extra)))
    identifier = row.get("id")
    if not isinstance(identifier, str) or not re.fullmatch(r"OBL-[0-9]{3,}", identifier):
        errors.append("id must be OBL- followed by at least three digits")
    elif identifier in seen:
        errors.append("id is duplicated")
    else:
        seen.add(identifier)
    kind = row.get("kind")
    if not isinstance(kind, str) or kind not in OBLIGATION_KINDS | EXPLANATORY_KINDS:
        errors.append("unknown kind")
    for name in ("statement", "verification"):
        if not isinstance(row.get(name), str) or not row[name].strip():
            errors.append(name + " must be non-empty text")
    source = row.get("source")
    if not map_location(source, source=True):
        errors.append("source must identify a baseline section")
    else:
        try:
            text = baseline.read(source["path"])
            matches = [section for section in obligation_sections(text) if section.heading == source["section"]]
            if len(matches) != 1:
                errors.append("source section must exist unambiguously")
        except LoadError:
            errors.append("source file must exist and be readable in the baseline")
    disposition = row.get("disposition")
    if not isinstance(disposition, str) or disposition not in {"rewritten", "moved", "deduplicated", "removed"}:
        errors.append("unknown disposition")
    destination = row.get("destination")
    if (disposition != "removed" or destination is not None) and not map_location(destination):
        errors.append("destination must identify a delivered file and optional heading")
    if disposition == "rewritten" and map_location(source, source=True) and map_location(destination):
        expected_section = None if source["section"] == "(preamble)" else source["section"]
        if destination["path"] != source["path"] or destination.get("section") != expected_section:
            errors.append("rewritten must keep the source path and section")
    consumers = row.get("consumers")
    if not isinstance(consumers, list) or any(not isinstance(item, str) or re.fullmatch(STEM, item) is None
                                             or f"workflows/{item}.md" not in graph.sources.names for item in consumers):
        errors.append("consumers must be existing workflow ids")
    condition = row.get("load_condition")
    if not isinstance(condition, str):
        errors.append("load_condition must be text")
    else:
        if condition not in {"always", "mandatory", "on-demand"}:
            try:
                terms = condition_terms(condition, 0)
                if any(feature not in graph.registry or value not in graph.registry[feature] for feature, _, value in terms):
                    errors.append("condition must use registered features and values")
            except LoadError:
                errors.append("condition must follow the condition grammar")
        if condition == "on-demand" and (not isinstance(kind, str) or kind not in EXPLANATORY_KINDS):
            errors.append("on-demand is allowed only for explanatory kinds")
        if condition not in {"always", "on-demand"} and consumers == []:
            errors.append("this load condition requires at least one consumer")
    reason = row.get("reason")
    if isinstance(disposition, str) and disposition in {"removed", "deduplicated"}:
        if not isinstance(reason, str) or not reason.strip():
            errors.append("removed and deduplicated rows require a reason")
    elif reason is not None:
        errors.append("reason must be null for this disposition")
    narrowing = row.get("narrowing")
    if narrowing is not None and (not isinstance(narrowing, str) or not narrowing.strip()):
        errors.append("narrowing must be null or non-empty text")
    return errors


class ObligationReach:
    """Preserve section coverage and conditions separately from whole-file counting."""

    def __init__(self, graph: InstructionGraph) -> None:
        self.graph = graph
        self.mandatory: dict[tuple[str, str | None], dict[str, list[Region]]] = {}
        self.conditional: dict[tuple[str, str, str], list[dict[str, list[Region]]]] = {}
        self.upper: set[str] = set()

    def coverage(self, harness: str, consumer: str | None) -> dict[str, list[Region]]:
        key = (harness, consumer)
        if key not in self.mandatory:
            origins = self.graph.always_origins(harness)
            if consumer is not None:
                origins.add(f"workflows/{consumer}.md")
            self.upper.update(self.graph.reach(origins, "upper"))
            self.mandatory[key] = self.graph.coverage(origins)
        return self.mandatory[key]

    def branches(self, harness: str, consumer: str, condition: str) -> list[dict[str, list[Region]]]:
        key = (harness, consumer, condition)
        if key not in self.conditional:
            origins = self.graph.always_origins(harness) | {f"workflows/{consumer}.md"}
            result = []
            for owner in sorted(self.graph.reach(origins, "upper")):
                for edge in self.graph.edges.get(owner, []):
                    if edge.entry.condition != condition:
                        continue
                    # A conditional entry seeds only its declared regions, not its whole target.
                    coverage: dict[str, list[Region]] = {edge.entry.path: list(edge.regions)}
                    # Other conditional edges remain separate candidates, even with identical text.
                    reached = self.graph.reach({edge.entry.path}, "mandatory")
                    for path in sorted(reached):
                        for child in self.graph.edges.get(path, []):
                            if self.graph.allowed(child, "mandatory", {}):
                                coverage.setdefault(child.entry.path, []).extend(child.regions)
                    result.append({path: merge_regions(regions) for path, regions in coverage.items()})
            self.conditional[key] = result
        return self.conditional[key]

    def include(self, row: dict) -> None:
        for harness in self.graph.sources.harnesses:
            consumers = [None] if row["load_condition"] == "always" else sorted(set(row["consumers"]))
            for consumer in consumers:
                self.coverage(harness, consumer)
        if not self.graph.sources.harnesses:
            origins = {f"workflows/{consumer}.md" for consumer in row["consumers"]}
            origins.update(path for path, mode in self.graph.modes.items() if mode == "always")
            self.upper.update(self.graph.reach(origins, "upper"))

    def missing(self, row: dict, path: str, region: Region) -> list[str]:
        missing = []
        for harness in self.graph.sources.harnesses:
            condition = row["load_condition"]
            consumers = [None] if condition == "always" else sorted(set(row["consumers"]))
            for consumer in consumers:
                mandatory = self.coverage(harness, consumer)
                covered = regions_cover(mandatory.get(path, []), [region])
                if not covered and condition not in {"always", "mandatory"}:
                    covered = any(regions_cover(branch.get(path, []), [region])
                                  for branch in self.branches(harness, consumer, condition))
                if not covered:
                    missing.append(harness + ("/" + consumer if consumer is not None else "/always"))
        return missing


def obligations_record(graph: InstructionGraph, baseline: SourceInputs, record: dict) -> dict:
    findings: list[Finding] = []
    changed: list[tuple[str, Section]] = []
    for relative in baseline.names:
        if not baseline_path(relative):
            continue
        try:
            source = baseline.read(relative)
        except LoadError as error:
            findings.append(error.finding(relative))
            continue
        # A removed or replaced name loses obligations even if its old owner survives.
        # SourceInputs still shares the physical snapshot across these lexical names.
        path = relative
        try:
            delivered = graph.sources.read(path)
        except LoadError as error:
            delivered = None
            if error.code != "target-missing":
                findings.append(error.finding(path))
        load_changed = is_rule(path) and delivered is not None and source_load(source) != source_load(delivered)
        after_sections = obligation_sections(delivered) if delivered is not None else []
        for section in obligation_sections(source):
            matching = [item for item in after_sections if item.heading == section.heading]
            if (load_changed or len(matching) != 1 or region_bytes(source.raw, (section.start, section.end)) !=
                    region_bytes(delivered.raw, (matching[0].start, matching[0].end))):
                changed.append((path, section))
    for item in baseline.scan_findings:
        # Missing baseline directories or escaped source inventories prevent proving coverage.
        if item["code"] == "symlink-escape":
            findings.append(item)
    if set(record) - {"schema_version", "baseline_revision", "rows"}:
        findings.append(finding("map-invalid", None, "Map contains unknown fields."))
    revision = record.get("baseline_revision")
    if not isinstance(revision, str) or re.fullmatch(r"[0-9a-f]{40}", revision) is None:
        findings.append(finding("map-invalid", None, "baseline_revision must be 40 lowercase hexadecimal digits."))
    elif baseline.provenance[0] is not None and revision != baseline.provenance[0]:
        findings.append(finding("map-invalid", None, "baseline_revision does not identify the supplied baseline."))
    rows = record.get("rows")
    if not isinstance(rows, list):
        findings.append(finding("map-invalid", None, "rows must be an array."))
        rows = []
    seen: set[str] = set()
    mapped: set[tuple[str, str]] = set()
    reach = ObligationReach(graph)
    for index, row in enumerate(rows):
        source = row.get("source") if isinstance(row, dict) else None
        path = source["path"] if map_location(source, source=True) else None
        if path is not None:
            mapped.add((path, source["section"]))
        errors = row_errors(row, seen, baseline, graph)
        if errors:
            findings.append(finding("map-invalid", path, f"Row {index + 1}: " + "; ".join(errors)))
            continue
        identifier = row["id"]
        source_path = source["path"]
        global_source = (source_path.startswith("harness/") and source_path.endswith("/always-on.md") or
                         is_rule(source_path) and source_load(baseline.read(source_path)) == "always")
        obligation = row["kind"] in OBLIGATION_KINDS
        if obligation:
            reach.include(row)
        if obligation and global_source and row["load_condition"] != "always" and row.get("narrowing") is None:
            findings.append(finding("obligation-scope-narrowed", path, identifier + ": narrowing a session obligation requires a reason."))
        if row["disposition"] == "removed":
            if obligation:
                findings.append(finding("obligation-removed", path, identifier + ": obligations cannot be removed."))
            continue
        destination = row["destination"]
        dest_path = destination["path"]
        reference_destination = dest_path.startswith("rules/reference/")
        if obligation and reference_destination:
            findings.append(finding("obligation-in-reference", dest_path, identifier + ": obligations cannot be placed in references."))
        try:
            target = graph.sources.read(dest_path)
            canonical = graph.sources.identity(dest_path)
            if "section" in destination:
                matches = resolve_sections(target.text, destination["section"])
                if len(matches) != 1:
                    raise LoadError("target-missing", None, "Destination heading must exist unambiguously.")
                region = (matches[0].start, matches[0].end)
            else:
                region = (1, len(lines_of(target.text)))
        except LoadError as error:
            findings.append(finding("obligation-destination-missing", dest_path, identifier + ": " + str(error)))
            if error.code != "target-missing":
                findings.append(error.finding(dest_path))
            continue
        if obligation:
            if canonical.startswith("rules/reference/") and not reference_destination:
                findings.append(finding("obligation-in-reference", dest_path, identifier + ": obligations cannot be placed in references."))
            if missing := reach.missing(row, canonical, region):
                findings.append(finding("obligation-unreachable", dest_path,
                                        identifier + ": destination is not covered for " + ", ".join(missing) + "."))
    for path, section in changed:
        if (path, section.heading) not in mapped:
            findings.append(finding("obligation-section-unmapped", path,
                                    "Changed baseline section has no map row: " + section.heading + ".", section.start))
    findings.extend(graph.graph_findings(reach.upper, graph.sources.harnesses))
    baseline.verify_stable()
    graph.sources.verify_stable()
    findings = sorted_findings(findings)
    return {"schema_version": 1, "passed": not findings, "rows_checked": len(rows),
            "changed_sections": len(changed), "findings": findings}


COVERAGE_INPUT_LIMIT = 16 * 1024 * 1024


def load_conditions(graph: InstructionGraph, origins: set[str]) -> dict[str, set[frozenset[str]]]:
    """Return the smallest sets of conditions that load each source when all of a set hold.

    The empty set stands for a source that is always loaded.
    """
    found: dict[str, set[frozenset[str]]] = {path: {frozenset()} for path in origins}
    pending = sorted(origins)
    while pending:
        owner = pending.pop()
        for edge in graph.edges.get(owner, []):
            condition = edge.entry.condition
            own = frozenset() if condition is None else frozenset({condition})
            known = found.get(edge.entry.path, set())
            candidates = known | {conditions | own for conditions in found[owner]}
            smallest = {item for item in candidates if not any(other < item for other in candidates)}
            if smallest != known:
                found[edge.entry.path] = smallest
                pending.append(edge.entry.path)
    return found


def join_ways(ways: list[str]) -> str:
    """Return the condition text of a source that is loaded when any of these ways holds."""
    ways = sorted(ways)
    return ways[0] if len(ways) == 1 else " or ".join(f"({way})" for way in ways)


def split_ways(text: str) -> list[str]:
    """Return the ways of a condition text. Refuse any text that join_ways does not write."""
    ways = text[1:-1].split(") or (") if text.startswith("(") else [text]
    try:
        for way in ways:
            condition_terms(way)
    except LoadError as error:
        raise ValueError(f"Unusable condition: {text}: {error}") from error
    if join_ways(ways) != text:
        raise ValueError(f"Unusable condition: {text}: Expected sorted ways such as (first) or (second).")
    return ways


def evaluate_ways(ways: list[str], features: Mapping[str, str]) -> bool | None:
    results = {evaluate_condition(way, features) for way in ways}
    return True if True in results else None if None in results else False


class LiveReader:
    """Read the sources of a coverage check below their bases, each file once."""

    def __init__(self, root: Path, work: Path | None = None, task: Path | None = None) -> None:
        self.graph = InstructionGraph(SourceInputs(instruction_root(root)))
        self.bases = {"root": self.graph.root}
        for name, base in (("work", work), ("task", task)):
            if base is None:
                continue
            if not base.is_dir():
                raise ValueError(f"The {name} base must be an existing directory.")
            self.bases[name] = base.resolve()
        self.contents: dict[str, bytes | str] = {}
        self.states: dict[str, tuple[Path, tuple[int, ...]] | None] = {}

    def split(self, path: str) -> tuple[Path, str]:
        name, _, relative = path.partition(":")
        if name not in self.bases:
            raise ValueError(f"The path {path} needs the option --{name}.")
        return self.bases[name], relative

    def state(self, path: str) -> tuple[Path, tuple[int, ...]] | None:
        """Return the file that a path leads to now and its state, or null without a file."""
        base, relative = self.split(path)
        try:
            owner = (base / relative).resolve()
            return owner, SourceInputs.file_state(owner.stat())
        except (OSError, RuntimeError):
            return None

    def content(self, path: str) -> bytes | str:
        """Return the bytes of a file, or the status that says why there are none."""
        if path not in self.contents:
            self.states[path] = self.state(path)
            self.contents[path] = self.read(path)
        return self.contents[path]

    def read(self, path: str) -> bytes | str:
        base, relative = self.split(path)
        try:
            raw = evidence_scope("work:" + relative, "file", base, None)
        except EvidenceError as error:
            return "missing" if error.code == "file-missing" else "unavailable"
        except (OSError, RuntimeError):
            return "unavailable"
        # A source that also declares loads must have the bytes that the graph was built from.
        state = self.states[path]
        if state is None or self.graph.sources.raw.get(state[0], raw) != raw:
            return "unavailable"
        return raw

    def section(self, path: str, heading: str | None) -> dict:
        content = self.content(path)
        status = content if isinstance(content, str) else "found"
        start = 0
        if heading is not None and isinstance(content, bytes):
            matches = resolve_sections(content.decode("utf-8"), heading)
            if len(matches) == 1:
                start = len(region_bytes(content, (1, matches[0].start - 1)))
                content = region_bytes(content, (matches[0].start, matches[0].end))
            else:
                status = "repeated" if matches else "missing"
        if status != "found":
            return {"status": status, "digest": None, "start": None, "end": None}
        return {"status": status, "digest": hashlib.sha256(content).hexdigest(),
                "start": start, "end": start + len(content)}

    def range_digest(self, path: str, start: int, end: int) -> str | None:
        content = self.content(path)
        if isinstance(content, str) or not 0 <= start <= end <= len(content):
            return None
        return hashlib.sha256(content[start:end]).hexdigest()

    def loads(self, workflow: str, harness: str, features: Mapping[str, str]) -> list[dict]:
        """Return the workflow itself, the sources of its harness and everything they load."""
        graph, relative = self.graph, f"workflows/{workflow}.md"
        if re.fullmatch(STEM, workflow) is None or relative not in graph.sources.names:
            raise ValueError("Unknown workflow: " + workflow)
        if harness not in graph.sources.harnesses:
            raise ValueError("Unknown harness: " + harness)
        self.refuse_unregistered(features.items())
        origins = {graph.sources.identity(path) for path in graph.always_origins(harness) | {relative}}
        found = load_conditions(graph, origins)
        rows = {path: self.load_row(path, found[path], features) for path in sorted(found)}
        for issue in graph.graph_findings(set(found), [harness]):
            target = next((edge.entry.path for edge in graph.edges.get(issue["path"], [])
                           if edge.entry.line == issue["line"]), issue["path"])
            # Only the row of a missing file that the role must read shows the problem.
            if (issue["code"] != "target-missing" or target not in rows
                    or rows[target]["result"] is False):
                raise ValueError(f"Unusable load declaration: {issue['path']} loads {target}: "
                                 f"{issue['code']}: {issue['detail']}")
        return list(rows.values())

    @staticmethod
    def load_row(path: str, alternatives: set[frozenset[str]], features: Mapping[str, str]) -> dict:
        ways = [" and ".join(sorted(conditions)) for conditions in alternatives]
        if ways == [""]:
            return {"path": "root:" + path, "condition": None, "result": True}
        return {"path": "root:" + path, "condition": join_ways(ways), "result": evaluate_ways(ways, features)}

    def refuse_unregistered(self, pairs: Iterable[tuple[str, str]]) -> None:
        for name, value in pairs:
            if value not in self.graph.registry.get(name, set()):
                raise ValueError(f"Unknown feature or value: {name}={value}")

    def evaluate(self, condition: str, features: Mapping[str, str]) -> bool | None:
        """Evaluate the condition of a listed obligation, which may be the text of a load."""
        ways = split_ways(condition)
        self.refuse_unregistered((name, value) for way in ways for name, _, value in condition_terms(way))
        return evaluate_ways(ways, features)

    def identities(self, path: str) -> list[object]:
        """Return what identifies a file and each directory above it, whatever its name is."""
        base, relative = self.split(path)
        try:
            owner = (base / relative).resolve()
        except (OSError, RuntimeError):
            owner = base / relative
        found: list[object] = []
        for place in (owner, *owner.parents):
            try:
                info = place.stat()
                found.append((info.st_dev, info.st_ino))
            except OSError:
                found.append(str(place))
        return found

    def refuse_second_names(self, names: set[str]) -> None:
        """Raise ValueError when two names lead to one file or one of them into the other."""
        chains = {name: self.identities(name) for name in sorted(names)}
        owners: dict[object, str] = {}
        for name, chain in chains.items():
            if owners.setdefault(chain[0], name) != name:
                raise ValueError(f"Two names for one file: {owners[chain[0]]} and {name}")
        for name, chain in chains.items():
            for owner in (owners[place] for place in chain[1:] if place in owners):
                if not name.startswith(owner + "/"):
                    raise ValueError(f"Two names for one directory: {name} is inside {owner}")

    def withdraw_changed(self) -> bool:
        """Make each file that changed since it was read unavailable and return whether any did."""
        changed = [path for path, state in self.states.items() if self.state(path) != state]
        for path in changed:
            self.contents[path] = "unavailable"
            del self.states[path]
        return bool(changed)


def adjacent_module(name: str) -> ModuleType:
    """Load a module next to this file. No other operation needs it or pays for its import."""
    import importlib.util

    path = Path(__file__).resolve().with_name(f"{name}.py")
    loaded = sys.modules.get(path.stem)
    if loaded is not None and getattr(loaded, "__file__", None) == str(path):
        return loaded
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


def coverage_transform() -> ModuleType:
    return adjacent_module("obligation_coverage")


def read_coverage_input(path: Path) -> object:
    try:
        if path.stat().st_size > COVERAGE_INPUT_LIMIT:
            raise ValueError("Input is larger than 16 MiB.")
        raw = read_regular_bytes(path)
    except (OSError, RuntimeError) as error:
        raise ValueError(f"Cannot read the input: {error}") from error
    return json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object, parse_constant=invalid_constant)


def named_paths(record: dict) -> set[str]:
    """Return the path in every field of a valid coverage input that names one."""
    lists = [record[name]["obligations"] for name in ("author", "review") if record[name] is not None]
    places = [*record["transfers"], *record["changes"], *(item["source"] for item in record["receipts"]),
              *(item["authority"] for item in (record["action"], *record["waivers"], *record["evidence"])
                if item["authority"] is not None),
              *(source for item in record["evidence"] for source in item["inputs"]),
              *(party["contract"] for item in record["interfaces"] for party in item["parties"]),
              *(source for scope in record["scopes"]
                for source in (*scope["pin"]["sources"], *scope["effective"]["revoked"])),
              *(source for items in lists for item in items for source in (item["source"], *item["depends_on"]))]
    return {place["path"] for place in places}.union(*(scope["authorized_paths"] for scope in record["scopes"]))


def coverage_record(transform: ModuleType, record: dict, args: argparse.Namespace) -> dict:
    """Return the checked record of one input and its live sources."""
    transform.validate_input(record)
    reader = LiveReader(args.root, args.work, args.task)
    features = {name: item["value"] for name, item in record["features"].items() if item["value"] is not None}
    names = named_paths(record) | {row["path"] for scope in record["scopes"]
                                   for row in reader.loads(scope["workflow"], scope["harness"], features)}
    reader.refuse_second_names(names)
    check = transform.check_before if args.phase == "before" else transform.check_after
    result = check(record, reader, reader.evaluate)
    while reader.withdraw_changed():
        result = check(record, reader, reader.evaluate)
    if result["decision"] == "complete":
        reader.refuse_second_names(names)
        reader.graph.sources.verify_stable()
    try:
        transform.validate_coverage(result)
    except ValueError as error:
        raise EvidenceError("result-invalid", f"The result contradicts itself: {error}", 3) from error
    return result


def coverage_command(args: argparse.Namespace) -> int:
    """Print one coverage record or comparison result and return the exit code of its decision."""
    record = read_coverage_input(args.input)
    try:
        transform = coverage_transform()
    except Exception as error:
        raise EvidenceError("transform-unavailable", type(error).__name__, 3) from error
    try:
        if isinstance(record, dict) and record.get("kind") == "coverage_comparison":
            if args.phase != "after":
                raise ValueError("A comparison needs the phase after.")
            result = transform.compare_arms(record)
            passed = result["equivalence"] == "equal"
        else:
            result = coverage_record(transform, record, args)
            passed = result["decision"] == "complete"
    except (ValueError, OSError, RuntimeError):
        raise
    except Exception as error:
        raise EvidenceError("internal-error", type(error).__name__, 3) from error
    render(result, "json")
    return 0 if passed else 1


def real_path(path: Path) -> Path | None:
    """Follow every link of a path, or return null when it cannot be followed.

    A missing file keeps its path, so the answer does not tell whether the file exists.
    """
    try:
        try:
            return Path(os.path.realpath(path, strict=True))
        except FileNotFoundError:
            return Path(os.path.realpath(path))
    except (OSError, ValueError):
        return None


class LiveSource:
    """Answer a targeted query from the present files below the given bases.

    Nothing is kept between two calls. A path is resolved again when its file is opened, and the
    file is opened without following a link that replaced a part of the path in the meantime. A
    file above the size limit is unavailable, so that no request loads it into memory.
    """

    def __init__(self, root: Path | None, work: Path | None, task: Path | None) -> None:
        given = {"root": root, "work": work, "task": task}
        found = {name: real_path(base) for name, base in given.items() if base is not None}
        self.bases = {name: base for name, base in found.items()
                      if base is not None and base.is_dir()}

    def locate(self, path: str) -> tuple[Path, Path] | None:
        """Return the base and the real file of a path that stays below its base."""
        name, _, relative = path.partition(":")
        base = self.bases.get(name)
        if base is None or not relative_path(relative):
            return None
        owner = real_path(base / relative)
        if owner is None or not owner.is_relative_to(base):
            return None
        # A file system may fold names, so that another letter case or U+017F for the letter s
        # leads to the same run log.
        folded = run_log_path(Path(str(owner).casefold()), relative.casefold())
        if folded or run_log_path(owner, relative):
            return None
        return base, owner

    def resolve(self, path: str) -> str | None:
        place = self.locate(path)
        if place is None:
            return None
        base, owner = place
        return f"{path.partition(':')[0]}:{owner.relative_to(base).as_posix()}"

    def read(self, path: str) -> tuple[str, bytes | None]:
        """Read a path that `resolve` returned. A link in it means that the path moved."""
        place = self.locate(path)
        if place is None or place[1] != place[0] / path.partition(":")[2]:
            return "unavailable", None
        base, owner = place
        try:
            descriptor = open_beneath(base, owner)
        except FileNotFoundError:
            return "missing", None
        except OSError:
            return "unavailable", None
        try:
            content = self.stable_content(descriptor, owner)
        except OSError:
            content = None
        finally:
            os.close(descriptor)
        return ("unavailable", None) if content is None else ("found", content)

    @staticmethod
    def stable_content(descriptor: int, owner: Path) -> bytes | None:
        """Return the bytes of a regular file that did not change or move while it was read."""
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_size > COVERAGE_INPUT_LIMIT:
            return None
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            content = stream.read()
        # The path must still lead to the open file, so its state also shows a change of the file.
        unchanged = SourceInputs.file_state(before) == SourceInputs.file_state(owner.stat())
        return content if unchanged and real_path(owner) == owner else None

    def grant(self, reference: Mapping[str, str]) -> bytes | None:
        path = self.resolve(reference["path"])
        return None if path is None else self.read(path)[1]

    def sections(self, content: bytes, heading: str) -> list[tuple[int, int]]:
        offsets = [0]
        for line in content.split(b"\n"):
            offsets.append(min(len(content), offsets[-1] + len(line) + 1))
        return [(offsets[section.start - 1], offsets[section.end])
                for section in resolve_sections(content.decode("utf-8"), heading)]

    def source_revision(self) -> dict[str, str | None]:
        """Name the commit of the root. It is metadata, so any failure only leaves it unknown."""
        root = self.bases.get("root")
        try:
            revision = None if root is None else source_revision(root)[0]
        except (OSError, RuntimeError, ValueError):
            revision = None
        return {"value": revision, "reason": None if revision else "revision_unavailable"}


def new_transfer() -> tuple[str, str]:
    """Return a new identity and the present time for one delivery of bytes."""
    from datetime import datetime, timezone
    import secrets

    return secrets.token_hex(16), datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


QUERY_EXIT_CODES = {"complete": 0, "page": 0, "fallback": 1, "denied": 1, "invalid": 2}


# What a closed or full stream raises. It is None if it was closed before the start.
UNUSABLE_OUTPUT = (AttributeError, OSError, ValueError)


def discard_output(stream: TextIO | None) -> None:
    """Drop what a stream still holds. Python flushes it at exit and would change the exit code."""
    with contextlib.suppress(*UNUSABLE_OUTPUT):
        descriptor = stream.fileno()
        os.dup2(os.open(os.devnull, os.O_WRONLY), descriptor)


def write_query_record(printed: bytes) -> bool:
    """Write bytes, so that the locale changes no character, and return whether all were taken."""
    try:
        sys.stdout.buffer.write(printed)
        sys.stdout.buffer.flush()
        return True
    except UNUSABLE_OUTPUT as error:
        failure = type(error).__name__
        discard_output(sys.stdout)
    try:
        print(f"io-error: {failure}", file=sys.stderr)
    except UNUSABLE_OUTPUT:
        discard_output(sys.stderr)
    return False


def query_command(args: argparse.Namespace) -> int:
    """Print the record of one targeted query and return the exit code of its status.

    Only the type of an unexpected error is printed, because its text can name a source.
    """
    try:
        request = read_coverage_input(args.input)
    except (ValueError, RecursionError):
        request = None  # The module refuses it like every other malformed input
    try:
        targeted = adjacent_module("context_query")
    except Exception as error:
        raise EvidenceError("module-unavailable", type(error).__name__, 3) from error
    try:
        result = targeted.query(request, LiveSource(args.root, args.work, args.task), new_transfer)
        code = QUERY_EXIT_CODES[result["status"]]
        line = json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        printed = f"{line}\n".encode()
    except Exception as error:
        raise EvidenceError("internal-error", type(error).__name__, 3) from error
    return code if write_query_record(printed) else 3


def instruction_root(path: Path) -> Path:
    root = path.resolve()
    if not all((root / name).resolve().is_relative_to(root) and (root / name).is_dir()
               for name in ("rules", "workflows", "harness")):
        raise ValueError("Root must contain in-root rules/, workflows/ and harness/ directories.")
    return root


def argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "measure", "compare", "obligations"):
        command = subcommands.add_parser(name, allow_abbrev=False)
        command.add_argument("--format", choices=("text", "json"), default="text")
        if name in ("check", "measure", "obligations"):
            command.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
        if name == "measure":
            command.add_argument("--workflow", required=True)
            command.add_argument("--harness", action="append", default=[])
            command.add_argument("--feature", action="append", default=[])
            command.add_argument("--deployed-manifest", type=Path)
        if name == "compare":
            command.add_argument("--before", type=Path, required=True)
            command.add_argument("--after", type=Path, required=True)
        if name == "obligations":
            command.add_argument("--map", type=Path, required=True)
            command.add_argument("--baseline", type=Path, required=True)
    evidence = subcommands.add_parser("evidence", allow_abbrev=False)
    operations = evidence.add_subparsers(dest="evidence_command", required=True)
    for name in ("make", "verify"):
        operation = operations.add_parser(name, allow_abbrev=False)
        operation.add_argument("--work", type=Path)
        operation.add_argument("--task", type=Path)
        if name == "make":
            operation.add_argument("--path", required=True)
            operation.add_argument("--section")
        else:
            operation.add_argument("reference")
    query = operations.add_parser("query", allow_abbrev=False)
    query.add_argument("--input", type=Path, required=True)
    query.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    query.add_argument("--work", type=Path)
    query.add_argument("--task", type=Path)
    coverage = subcommands.add_parser("coverage", allow_abbrev=False)
    coverage.add_argument("--input", type=Path, required=True)
    coverage.add_argument("--phase", choices=("before", "after"), required=True)
    coverage.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    coverage.add_argument("--work", type=Path)
    coverage.add_argument("--task", type=Path)
    return parser


def render(record: dict, format_name: str) -> None:
    if format_name == "json":
        print(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return
    if "passed" in record:
        print("Instruction check: " + ("passed" if record["passed"] else "failed"))
    elif "target_met" in record:
        print(f"Comparison {record['workflow_id']}: target_met={record['target_met']}")
        for row in record["results"]:
            print(f"  {row['harness']}: ratio={row['ratio']}; target_met={row['target_met']}; reasons={','.join(row['reasons'])}")
    else:
        print(f"Measurement {record['workflow_id']}: complete={record['complete']}")
        for row in record["results"]:
            print(f"  {row['harness']}: mandatory={row['mandatory_words']}; selected={row['selected_words']}; upper={row['upper_bound_words']} words")
    for row in record.get("findings", []):
        print(f"  {row['path'] or '(root)'}:{row['line'] or '-'}: {row['code']}: {row['detail']}")


def main(argv: list[str] | None = None) -> int:
    args = argument_parser().parse_args(argv)
    try:
        if args.command == "evidence" and args.evidence_command == "query":
            return query_command(args)
        if args.command == "evidence":
            evidence_command(args)
            return 0
        if args.command == "coverage":
            return coverage_command(args)
        if args.command == "compare":
            record = compare_records(read_record(args.before), read_record(args.after))
            passed = record["target_met"] is True
        else:
            root = instruction_root(args.root)
            print(f"root: {root}", file=sys.stderr)
            graph = InstructionGraph(SourceInputs(root))
            if args.command == "check":
                record = check_record(graph)
                passed = record["passed"]
            elif args.command == "obligations":
                record = obligations_record(graph, SourceInputs(instruction_root(args.baseline), baseline=True), read_obligation_map(args.map))
                passed = record["passed"]
            else:
                if re.fullmatch(STEM, args.workflow) is None or f"workflows/{args.workflow}.md" not in graph.sources.names:
                    raise ValueError("Unknown workflow: " + args.workflow)
                harnesses = sorted(set(args.harness or graph.sources.harnesses))
                if any(harness not in graph.sources.harnesses for harness in harnesses):
                    raise ValueError("Unknown harness.")
                features: dict[str, str] = {}
                for assignment in args.feature:
                    name, separator, value = assignment.partition("=")
                    if not separator or name in features or name not in graph.registry or value not in graph.registry[name]:
                        raise ValueError("Invalid or repeated feature assignment: " + assignment)
                    features[name] = value
                record = measure_record(graph, args.workflow, harnesses, features, args.deployed_manifest)
                passed = record["complete"]
        render(record, args.format)
        return 0 if passed else 1
    except EvidenceError as error:
        print(f"{error.code}: {error}", file=sys.stderr)
        return error.status
    except (ValueError, RecursionError) as error:
        print(f"invalid-input: {error}", file=sys.stderr)
        return 2
    except (OSError, RuntimeError) as error:
        print(f"io-error: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
