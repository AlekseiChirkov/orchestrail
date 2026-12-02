#!/usr/bin/env python3
"""Shared, read-only validation of instruction load declarations and runtime anchors."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import TypedDict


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


def read_text(root: Path, relative: str) -> str:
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


def make_entry(values: dict[str, str | list[str]], number: int, conditional: bool) -> LoadEntry:
    required = {"path", "condition_id", "condition", "on_unknown"} if conditional else {"path"}
    missing = sorted(required - values.keys())
    if missing:
        raise LoadError("required-key-missing", number, "Missing entry fields: " + ", ".join(missing))
    path = values["path"]
    if not isinstance(path, str) or LOAD_PATH.fullmatch(path) is None:
        raise LoadError("invalid-path", number, "Path must name a rule, reference or principle.")
    sections = values.get("sections")
    if sections == []:
        raise LoadError("sections-empty", number, "A sections selector cannot be empty.")
    condition_id, condition, on_unknown = (values.get(key) for key in ("condition_id", "condition", "on_unknown"))
    if conditional:
        if not isinstance(condition_id, str) or re.fullmatch(r"[a-z][a-z0-9_]*", condition_id) is None:
            raise LoadError("yaml-subset-invalid", number, "Invalid condition_id scalar.")
        if on_unknown != "load":
            raise LoadError("on-unknown-invalid", number, "on_unknown must be load.")
        if not isinstance(condition, str):
            raise LoadError("condition-invalid", number, "Expected a condition string.")
        condition_terms(condition, number)
    return LoadEntry(path, tuple(sections) if isinstance(sections, list) else None, number,
                     condition_id if isinstance(condition_id, str) else None,
                     condition if isinstance(condition, str) else None,
                     on_unknown if isinstance(on_unknown, str) else None)


def parse_load_declaration(text: str, relative: str, *, require_citation: bool = True) -> LoadDeclaration | None:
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
    group: str | None = None
    item: dict[str, str | list[str]] | None = None
    item_line = start + 1

    def finish_item() -> None:
        if item is not None and group is not None:
            groups[group].append(make_entry(item, item_line, group == "conditional"))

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
                    raise LoadError("schema-version-unsupported", number, "Only schema version 1 is supported.")
            elif value not in {"", "[]"}:
                raise LoadError("yaml-subset-invalid", number, "Expected a block list or [].")
            continue
        if group is None or top[group] == "[]":
            raise LoadError("yaml-subset-invalid", number, "Entry outside a block list.")
        if indent == "    - ":
            finish_item()
            item, item_line = {}, number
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
        raise LoadError("schema-version-unsupported", start + 1, "Missing schema version 1.")
    if "mandatory" not in top:
        raise LoadError("required-key-missing", start + 1, "Missing mandatory list.")
    for name in groups:
        if top.get(name) == "" and not groups[name]:
            raise LoadError("yaml-subset-invalid", start + 1, f"Empty {name} must be written as [].")
    identifiers: set[str | None] = set()
    for entry in groups["conditional"]:
        if entry.condition_id in identifiers:
            raise LoadError("condition-id-duplicate", entry.line, "Repeated condition_id.")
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


def runtime_rule_text(root: Path, code: str) -> str:
    if top_level_rule_owner(root, RUNTIME_PATH) is None:
        raise LoadError(code, None, "Runtime contract must resolve to a top-level rule.", RUNTIME_PATH)
    return read_text(root, RUNTIME_PATH)


def status_vocabulary(root: Path, namespace: str) -> set[str]:
    candidates = []
    owners: set[Path] = set()
    for path in sorted((root / "rules").glob("*.md")):
        relative = path.relative_to(root).as_posix()
        owner = top_level_rule_owner(root, relative)
        if owner is None or owner in owners:
            continue
        owners.add(owner)
        text = read_text(root, relative)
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


def condition_registry(root: Path) -> dict[str, set[str]]:
    try:
        text = runtime_rule_text(root, "feature-registry-invalid")
    except LoadError as error:
        if error.code == "target-missing":
            raise LoadError("feature-registry-invalid", None, "Condition registry is unavailable.", RUNTIME_PATH) from error
        raise
    sections = resolve_sections(text, "## Condition features")
    if len(sections) != 1:
        raise LoadError("feature-registry-invalid", None, "Expected one Condition features section.", RUNTIME_PATH)
    section = sections[0]
    registry: dict[str, set[str]] = {}
    for number, line in body_lines(text):
        if not (section.start < number <= section.end and line.startswith("Condition feature ")):
            continue
        match = re.fullmatch(rf"Condition feature ({FEATURE}): (.+)", line)
        if not match or match[1] in registry:
            raise LoadError("feature-registry-invalid", number, "Malformed or repeated feature anchor.", RUNTIME_PATH)
        values: set[str] = set()
        for item in match[2].split(" | "):
            if re.fullmatch(r"`[a-z0-9-]+`", item):
                values.add(item[1:-1])
            elif item.startswith("status values for "):
                values.update(status_vocabulary(root, item.removeprefix("status values for ").replace("`", "")))
            else:
                raise LoadError("feature-registry-invalid", number, "Invalid registry value item.", RUNTIME_PATH)
        registry[match[1]] = values
    required = {"task.flow", "leaf.type", "leaf.atomic-tests", "leaf.atomic-execution", "invocation.mode",
                "run.orchestrator", "flag.characterize"}
    if not required.issubset(registry):
        raise LoadError("feature-registry-invalid", section.start, "Missing required feature anchors.", RUNTIME_PATH)
    return registry


def validate_conditions(declaration: LoadDeclaration, root: Path) -> None:
    if not declaration.conditional:
        return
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


def validate_runtime_contract(root: Path) -> list[Finding]:
    try:
        text = runtime_rule_text(root, "loads-contract-anchor-invalid")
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
