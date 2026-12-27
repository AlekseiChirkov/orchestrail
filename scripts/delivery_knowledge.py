"""Recorded changes of shared knowledge files, applied to given file contents.

A task records its changes instead of editing files that other tasks edit too. Rendering applies them
in order to any version of those files. The result depends only on the arguments: this module reads and
writes no file and uses no clock. A change that no longer fits is a conflict and leaves its file as it is.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
import json
import re
from typing import Protocol

from finalization_support import Refusal, digest, encoded, pairs_unique, reject_constant, require
from knowledge_markdown import UNCLEAR, Document, Mismatch, cell_ranges, cells, heading_level, heading_parts
from knowledge_markdown import bare, begins_entry, is_row, may_show, number_runs, shown, trimmed, unclear


STATE, PROGRESS, DECISIONS = ".ai/memory/state.md", ".ai/memory/progress.md", ".ai/adr/index.md"
SPECIFICATIONS = ".ai/specs/README.md"
INSERT, UPSERT, REMOVE, REPLACE = "insert-entry", "upsert-entry", "remove-entry", "replace-section"
OPERATIONS = {
    STATE: {UPSERT, REMOVE}, PROGRESS: {INSERT}, DECISIONS: {INSERT, UPSERT},
    SPECIFICATIONS: {INSERT, REPLACE, UPSERT}, ".ai/memory/architecture.md": {INSERT, REPLACE, UPSERT},
    ".ai/project_state.md": {INSERT, REPLACE, UPSERT},
}
END = "end"
STATUSES = {"Provisional", "Accepted", "Superseded", "Deprecated"}
SIZE_LIMIT = 4 * 1024 * 1024
CHANGE_FIELDS = {"id", "path", "operation", "anchor", "before", "after"}
REVIEW_FIELDS = {"observed_at", "provenance", "subject", "result"}
INVALID_DELTA, INVALID_REPLACEMENT = "knowledge-delta-invalid", "knowledge-replacement-invalid"

SPECIFICATION_NUMBER = re.compile(r"[\[*_`~]*([0-9]{3,})(?![\w-])")
ANY_NUMBER = re.compile(r"(?<![\w-])[0-9]{3,}(?![\w-])")
# The known forms of a decision number. Every other cell with the same digits is unclear.
DECISION_NUMBER = re.compile(
    r"(?:[*_`~]*\[)?[*_`~]*(?:ADR-)?([0-9]+)(?:[*_`~]*\](?:\([^()\s<>]*\))?)?[*_`~]*")


@dataclass(frozen=True)
class Change:
    """One change of one shared file. Only an anchor of an entry has a key."""

    id: str
    path: str
    operation: str
    anchor: str
    key: str | None
    before: str | None
    after: str | None


@dataclass(frozen=True)
class Delta(Change):
    """A change that a task recorded."""

    source_step: str


@dataclass(frozen=True)
class Replacement(Change):
    """A reviewed change that takes the place of the delta with its identity."""

    observed_at: str
    provenance: str
    subject: str
    result: str


@dataclass(frozen=True)
class Conflict:
    """A change that was not applied. The reason is a fixed name and the detail is for people."""

    id: str
    path: str
    reason: str
    detail: str


@dataclass(frozen=True)
class Rendering:
    """All given files after the changes that fit, and the conflicts in the order of the deltas."""

    files: dict[str, bytes]
    conflicts: tuple[Conflict, ...]


class LinkRelocation(Protocol):
    """The move of an archived task, which rewrites the links of given files."""

    def relocate(self, files: Mapping[str, bytes]) -> dict[str, bytes]: ...


def row_key(path: str, row: str) -> str | None:
    """Return the key of a table row: its first cell, or the number of its decision or specification."""
    first = next(iter(cells(row)), None)
    if path == DECISIONS:
        return decision_number(first or "")
    if path != SPECIFICATIONS:
        return first
    for cell in cells(row):
        if match := SPECIFICATION_NUMBER.match(cell):
            return match[1]
        if may_show_number(cell):
            return None  # The number of a later cell can belong to another specification.
    return None


def may_show_number(cell: str) -> bool:
    text, certain = shown(cell)
    if certain:
        return ANY_NUMBER.search(bare(text)) is not None
    return any(len(number) > 2 for number in number_runs(cell))


def decision_number(text: str) -> str | None:
    match = DECISION_NUMBER.fullmatch(text)
    return match[1] if match else None


# Recorded input


def is_text(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        value.encode()
    except UnicodeEncodeError:
        return False
    return True


def is_line(value: object) -> bool:
    return is_text(value) and value == value.strip() and len(value.splitlines()) == 1


def checked_change(value: object, further: set[str], check: str) -> tuple[Change, dict]:
    """Return a change and its recorded fields, or refuse it under the given check."""
    require(isinstance(value, dict) and set(value) == CHANGE_FIELDS | further, check,
            f"A change needs exactly the fields {', '.join(sorted(CHANGE_FIELDS | further))}")
    identity, path, operation, anchor = value["id"], value["path"], value["operation"], value["anchor"]
    require(is_line(identity), check, f"A change needs an id of one line: {identity!r}")
    require(isinstance(path, str) and path in OPERATIONS, check, f"{identity}: not a shared knowledge file: {path!r}")
    require(isinstance(operation, str) and operation in OPERATIONS[path], check,
            f"{identity}: {path} does not accept the operation {operation!r}")
    key = None
    if operation in {UPSERT, REMOVE}:
        require(isinstance(anchor, dict) and set(anchor) == {"section", "key"} and is_line(anchor["key"]), check,
                f"{identity}: the anchor of an entry needs a section and a key")
        anchor, key = anchor["section"], anchor["key"]
    ends_file = operation == INSERT and anchor == END
    parts = None if ends_file or not is_line(anchor) else heading_parts(anchor)
    require(ends_file or parts and parts[1], check, f"{identity}: not a heading: {anchor!r}")
    require(ends_file or operation != INSERT or path != DECISIONS, check,
            f"{identity}: a decision goes to the end of its table")
    for name in ("before", "after"):
        require(value[name] is None or is_text(value[name]), check, f"{identity}: {name} is no text")
    before, after = (None if value[name] is None else trimmed(value[name]) for name in ("before", "after"))
    change = Change(identity, path, operation, anchor, key, before, after)
    check_texts(change, check)
    return change, value


def check_texts(change: Change, check: str) -> None:
    """Refuse old and new text that does not fit the operation."""
    creates = change.operation == INSERT or change.operation == UPSERT and change.path != DECISIONS
    require(change.before is None if change.operation == INSERT else change.before is not None or creates, check,
            f"{change.id}: before does not fit {change.operation}")
    require((change.after is None) == (change.operation == REMOVE), check,
            f"{change.id}: after does not fit {change.operation}")
    if change.after is None:
        return
    document = Document(change.after)
    require(not document.problem, check, f"{change.id}: the new text is unclear at {document.problem}")
    if change.operation == REPLACE:
        levels = range(1, heading_level(change.anchor) + 1)
        require(not any(heading_level(line) in levels for line in document.visible), check,
                f"{change.id}: the new text begins another section")
    else:
        require(change.after[:1] not in (" ", "\t"), check, f"{change.id}: the new text begins with an indented line")
        require(change.after.strip() and is_entry(change, document), check,
                f"{change.id}: the new text is not one entry with the key of its anchor")


def is_entry(change: Change, document: Document) -> bool:
    """Tell whether new text has the form of an entry of its file."""
    first, single = document.visible[0] or "", is_row(change.after or "")
    if change.path == DECISIONS:
        return change.after in STATUSES if change.operation == UPSERT else single and bool(row_key(DECISIONS, first))
    if change.operation == INSERT:
        return True
    if change.path == STATE:
        length = len(document.lines)
        return begins_entry(first, change.key or "") and document.entry_end(0, length) == length
    return single and row_key(change.path, first) == change.key


def checked_delta(value: object) -> Delta:
    change, fields = checked_change(value, {"source_step"}, INVALID_DELTA)
    require(is_line(fields["source_step"]), INVALID_DELTA,
            f"{change.id}: source_step needs one line")
    return Delta(**vars(change), source_step=fields["source_step"])


def recorded_entries(data: bytes) -> list:
    """Return the entries of a delta file whose form is not checked yet."""
    require(len(data) <= SIZE_LIMIT, "invalid-json", "The knowledge deltas exceed 4 MiB")
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=pairs_unique, parse_constant=reject_constant)
    except (ValueError, RecursionError) as error:
        raise Refusal("invalid-json", f"Cannot read the knowledge deltas: {error}") from error
    require(isinstance(document, dict), "invalid-json", "Expected a JSON object")
    require(set(document) == {"schema_version", "entries"} and type(document["schema_version"]) is int
            and document["schema_version"] == 1 and isinstance(document["entries"], list), INVALID_DELTA,
            "Knowledge deltas need schema_version 1 and a list of entries")
    return document["entries"]


def parse_deltas(data: bytes) -> tuple[Delta, ...]:
    """Return the changes that the file of a task records, in their order."""
    deltas = tuple(checked_delta(entry) for entry in recorded_entries(data))
    require(len({delta.id for delta in deltas}) == len(deltas), INVALID_DELTA, "An id occurs twice")
    return deltas


def record_delta(data: bytes | None, entry: dict[str, object]) -> bytes:
    """Return the content of the delta file with one more change. A known id keeps its place in the order."""
    added = checked_delta(entry)
    known = parse_deltas(data) if data is not None else ()
    entries = recorded_entries(data) if data is not None else []
    position = next((index for index, delta in enumerate(known) if delta.id == added.id), len(known))
    entries[position:position + 1] = [entry]
    result = encoded({"schema_version": 1, "entries": entries})
    parse_deltas(result)
    return result


def checked_replacement(value: object, paths: Mapping[str, str]) -> Replacement:
    change, fields = checked_change(value, {"review"}, INVALID_REPLACEMENT)
    require(paths.get(change.id) == change.path, INVALID_REPLACEMENT,
            f"{change.id}: no recorded change of {change.path} has this id")
    review = fields["review"]
    require(isinstance(review, dict) and set(review) == REVIEW_FIELDS
            and all(is_text(item) and item.strip() for item in review.values())
            and re.fullmatch(r"[0-9a-f]{64}", review["subject"]), INVALID_REPLACEMENT,
            f"{change.id}: a review needs observed_at, provenance, the SHA-256 of the file and a result")
    try:
        zone = datetime.fromisoformat(review["observed_at"].replace("Z", "+00:00")).tzinfo
    except ValueError:
        zone = None
    require(zone, INVALID_REPLACEMENT, f"{change.id}: observed_at needs a time with a zone")
    return Replacement(**vars(change), **review)


def parse_replacements(value: object, deltas: Sequence[Delta]) -> tuple[Replacement, ...]:
    """Return the replacements of recorded changes from a decoded JSON list."""
    require(isinstance(value, list), INVALID_REPLACEMENT, "Replacements need a list")
    paths = {delta.id: delta.path for delta in deltas}
    replacements = tuple(checked_replacement(item, paths) for item in value)
    require(len({item.id for item in replacements}) == len(replacements), INVALID_REPLACEMENT,
            "A change has two replacements")
    return replacements


# Application


def applied(document: Document, change: Change) -> Document:
    """Return the file after one change, or raise Mismatch."""
    if document.problem:
        raise Mismatch(UNCLEAR, document.problem)
    result = Document(changed(document, change))
    # Lines that were apart can touch now, such as a text and the underline of a heading.
    if result.problem:
        raise Mismatch(UNCLEAR, f"The change would make the file unclear; in its result, {result.problem}")
    return result


def changed(document: Document, change: Change) -> str:
    text = change.after or ""
    if change.operation == INSERT and change.path == DECISIONS:
        return with_decision(document, text)
    if change.operation == INSERT and change.anchor == END:
        return document.inserted(len(document.lines), text)
    section = document.section(change.anchor)
    if section is None:
        if change.operation == UPSERT and change.before is None and change.path == STATE:
            return document.inserted(len(document.lines), f"{change.anchor}\n\n{text}")
        raise Mismatch("anchor-missing", f"The heading is absent: {change.anchor}")
    if change.operation == INSERT:
        return document.inserted(section[0], text)
    if change.operation == REPLACE:
        return with_section(document, section, change)
    return with_entry(document, section, change)


def with_decision(document: Document, row: str) -> str:
    tables = document.tables(0, len(document.lines))
    if len(tables) != 1:
        raise Mismatch("anchor-repeated" if tables else "anchor-missing", f"The file has {len(tables)} tables")
    stop = tables[0][1]
    number = row_key(DECISIONS, row) or ""
    if keyed_rows(document, tables, DECISIONS, number):
        raise Mismatch("anchor-repeated", f"The table already has the number {number}")
    return document.inserted(stop, row, apart=False)


def with_section(document: Document, section: tuple[int, int], change: Change) -> str:
    stop = document.last_text(*section)
    start = next((index for index in range(section[0], stop) if not document.is_blank(index)), stop)
    require_before(document.text(start, stop), change)
    if start == stop:
        return document.inserted(section[0], change.after) if change.after else "".join(document.lines)
    if not change.after:
        return "".join(document.lines[:start] + document.lines[stop:])
    return document.replaced(start, stop, change.after)


def with_entry(document: Document, section: tuple[int, int], change: Change) -> str:
    start, stop = section
    key = change.key or ""
    tables = [] if change.path == STATE else document.tables(start, stop)
    found = document.entries(start, stop, key) if change.path == STATE \
        else keyed_rows(document, tables, change.path, key)
    if len(found) > 1:
        raise Mismatch("anchor-repeated", f"{change.anchor} has {len(found)} entries with the key {key}")
    if found and change.path == DECISIONS:
        header = next(header for header, end in tables if header < found[0][0] < end)
        return with_status(document, header, found[0][0], change)
    if found:
        require_before(document.text(*found[0]), change)
        return without_entry(document, *found[0]) if change.after is None \
            else document.replaced(*found[0], change.after)
    if change.before is not None:
        raise Mismatch("anchor-missing", f"{change.anchor} has no entry with the key {key}")
    if change.path == STATE:
        return document.inserted(document.last_text(start, stop), change.after or "")
    if not tables:
        raise Mismatch("anchor-missing", f"{change.anchor} has no table")
    return document.inserted(tables[-1][1], change.after or "", apart=False)


def keyed_rows(document: Document, tables: list[tuple[int, int]], path: str, key: str) -> list[tuple[int, int]]:
    """Return the range of every row with a key. A first cell that only shows the same text is unclear."""
    wanted, found = decision_number(key) if path == DECISIONS else key, []
    for index in (index for header, end in tables for index in range(header + 2, end)):
        current = row_key(path, document.visible[index] or "")
        if current is not None and current == wanted:
            found.append((index, index + 1))
        elif may_have_key(path, cells(document.visible[index] or ""), current, wanted or key):
            raise unclear(index, f"another spelling of the entry {key}, or a row that may show it")
    return found


def may_have_key(path: str, row: list[str], current: str | None, key: str) -> bool:
    """Tell whether a row may show another key than the one that was read from it."""
    if path == DECISIONS:
        return key in number_runs("".join(row[:1]))
    if path != SPECIFICATIONS:
        return may_show("".join(row[:1]), key)
    # The cells behind the one with the number name other specifications.
    known = next((index for index, cell in enumerate(row) if SPECIFICATION_NUMBER.match(cell)), len(row))
    return any(key in number_runs(cell) for cell in row[:known + 1])


def with_status(document: Document, header: int, index: int, change: Change) -> str:
    names, row = cells(document.visible[header] or ""), document.visible[index] or ""
    ranges = cell_ranges(row)
    column = names.index("Status") if names.count("Status") == 1 else len(ranges)
    if column >= len(ranges):
        raise Mismatch("anchor-missing", f"{change.key} has no cell in one Status column")
    start, stop = ranges[column]
    current = row[start:stop].strip()
    require_before(current, change)
    start += len(row[start:stop]) - len(row[start:stop].lstrip())
    return document.replaced(index, index + 1, row[:start] + (change.after or "") + row[start + len(current):])


def without_entry(document: Document, start: int, stop: int) -> str:
    """Return the content without an entry and without the second of two blank lines around it."""
    if start and document.is_blank(start - 1):
        if stop == len(document.lines):
            start -= 1
        elif document.is_blank(stop):
            stop += 1
    return "".join(document.lines[:start] + document.lines[stop:])


def require_before(current: str, change: Change) -> None:
    if current != change.before:
        raise Mismatch("before-differs", f"The current text differs from the recorded one: {current[:200]!r}")


# Rendering


def preview(files: Mapping[str, bytes], deltas: Sequence[Delta], replacements: Sequence[Change]) -> Rendering:
    """Render without a check of the reviews, to show a reviewer the files that the replacements produce."""
    chosen = {item.id: item for item in replacements}
    documents: dict[str, Document] = {}
    for path, content in files.items():
        if path not in OPERATIONS:
            continue
        try:
            documents[path] = Document(content.decode("utf-8"))
        except UnicodeDecodeError as error:
            raise Refusal("input-unreadable", f"{path} is not UTF-8: {error}") from error
    conflicts = []
    for delta in deltas:
        try:
            if delta.path not in documents:
                raise Mismatch("file-missing", f"The file is absent: {delta.path}")
            documents[delta.path] = applied(documents[delta.path], chosen.get(delta.id, delta))
        except Mismatch as mismatch:
            conflicts.append(Conflict(delta.id, delta.path, mismatch.reason, mismatch.detail))
    return Rendering({path: "".join(documents[path].lines).encode() if path in documents else content
                      for path, content in files.items()},
                     tuple(conflicts))


def unresolvable(files: Mapping[str, bytes], deltas: Sequence[Delta]) -> tuple[Conflict, ...]:
    """Return the conflicts that no permitted replacement can resolve while the files stay as they are."""
    result, changes = preview(files, deltas, ()), {delta.id: delta for delta in deltas}

    def fits(trial: Change) -> bool:
        # A trial does not know the old text, which a reviewer can see.
        return all(conflict.id != trial.id or conflict.reason == "before-differs"
                   for conflict in preview(files, deltas, (trial,)).conflicts)

    return tuple(conflict for conflict in result.conflicts
                 if not any(map(fits, trials(changes[conflict.id], result.files.get(conflict.path, b"").decode()))))


def trials(delta: Delta, content: str) -> Iterator[Change]:
    """Return changes that can record the same as a delta, one of each form that its file permits.

    Every file but the decision index also takes new text in a new place. There, a new row needs a row,
    and a status needs the row of its decision.
    """
    lines = content.splitlines()
    unused = "1" * (max(map(len, lines), default=0) + 1)  # No line shows a name that is longer than itself.
    if delta.path == STATE:
        yield Change(delta.id, delta.path, UPSERT, f"## {unused}", unused, None, unused)
    elif delta.path != DECISIONS:
        yield Change(delta.id, delta.path, INSERT, END, None, None, unused)
    else:
        number = unused if delta.operation == INSERT else decision_number(delta.key or "")
        if number:
            yield Change(delta.id, delta.path, INSERT, END, None, None, f"| {number} |")
        if delta.operation == UPSERT:
            yield from (replace(delta, anchor=line) for line in lines if heading_level(line))


def refused_replacements(candidate: Rendering, deltas: Sequence[Delta],
                         replacements: Sequence[Replacement]) -> dict[str, Conflict]:
    """Return a conflict for each replacement of every file that has an unfit one or one without approval."""
    authors = {delta.id: delta.source_step for delta in deltas}
    unfit = {conflict.id: conflict for conflict in candidate.conflicts}
    found = {}
    for item in replacements:
        if item.id in unfit:
            found[item.id] = unfit[item.id]
        elif item.result != "pass":
            found[item.id] = Conflict(item.id, item.path, "review-failed", f"The review has the result {item.result!r}")
        elif item.provenance.strip().casefold() == authors[item.id].casefold():
            found[item.id] = Conflict(item.id, item.path, "review-not-independent",
                                      "The review comes from the step that recorded the change")
        elif item.subject != digest(candidate.files[item.path]):
            found[item.id] = Conflict(item.id, item.path, "review-stale",
                                      "The review covers another content of the file")
    # Each review covers the whole file, so the other replacements of that file lose their subject.
    paths = {conflict.path for conflict in found.values()}
    return {item.id: found.get(item.id) or Conflict(item.id, item.path, "review-stale",
                                                    "Another replacement of the file is refused")
            for item in replacements if item.path in paths}


def render(files: Mapping[str, bytes], deltas: Sequence[Delta], replacements: Sequence[Replacement] = (), *,
           relocation: LinkRelocation | None = None) -> Rendering:
    """Apply the changes in order, then relocate links. A review covers a file before that relocation.

    Reviews are decided once, on the files with all replacements. A file with a refused one is rendered
    again without its replacements and without the changes that they replace.
    """
    result = preview(files, deltas, replacements)
    refused = refused_replacements(result, deltas, replacements)
    if refused:
        remaining = preview(files, [delta for delta in deltas if delta.id not in refused], replacements)
        found = refused | {conflict.id: conflict for conflict in remaining.conflicts}
        result = Rendering(remaining.files, tuple(found[delta.id] for delta in deltas if delta.id in found))
    return result if relocation is None else Rendering(relocation.relocate(result.files), result.conflicts)
