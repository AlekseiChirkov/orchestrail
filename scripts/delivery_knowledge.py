"""Recorded changes of shared knowledge files, applied to given file contents.

A task records its changes instead of editing files that other tasks edit too. Rendering applies them
in order to any version of those files. The result depends only on the arguments: this module reads and
writes no file and uses no clock. A change that no longer fits is a conflict and leaves its file as it is.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
import json
import re
from typing import Protocol

from finalization_support import Refusal, digest, encoded, pairs_unique, reject_constant, require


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

HEADING = re.compile(r"(#{1,6})[ \t]+\S.*")
# Backticks behind the marker make it code in a line of text.
FENCE = re.compile(r"\s*(`{3,}(?!.*`)|~{3,})(.*)")
TABLE_RULE = re.compile(r"\|[ \t:|-]*-[ \t:|-]*")
CELL_BORDER = re.compile(r"(?<!\\)\|")
SPECIFICATION_NUMBER = re.compile(r"\[?([0-9]{3,})(?![\w-])")
# A line that begins another entry, and so ends the one above it.
ENTRY_START = re.compile(r"[-*+] |(?:\[[^\]]+\]|\S+) \| ")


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


class Mismatch(Exception):
    """A change does not fit the content of its file."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


# Markdown


class Document:
    """The lines of one file. Lines of code blocks are hidden, because their text is no structure."""

    def __init__(self, content: str) -> None:
        self.lines = re.findall(r"[^\n]*\n|[^\n]+", content)
        self.line_break = "\r\n" if self.lines and self.lines[0].endswith("\r\n") else "\n"
        self.visible: list[str | None] = []
        fence = ""
        for raw in self.lines:
            line = raw.rstrip("\r\n")
            marker = FENCE.fullmatch(line)
            self.visible.append(None if fence or marker else line)
            if not fence:
                fence = marker[1] if marker else ""
            elif marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        self.has_open_code = bool(fence)

    def text(self, start: int, stop: int) -> str:
        return trimmed("".join(self.lines[start:stop]))

    def is_blank(self, index: int) -> bool:
        return not self.lines[index].strip()

    def last_text(self, start: int, stop: int) -> int:
        """Return the end of a range without the blank lines at its end."""
        while stop > start and self.is_blank(stop - 1):
            stop -= 1
        return stop

    def section(self, heading: str) -> tuple[int, int] | None:
        """Return the range below a heading, up to the next one of the same or a higher level."""
        found = [index for index, line in enumerate(self.visible) if line == heading]
        if len(found) > 1:
            raise Mismatch("anchor-repeated", f"The heading occurs {len(found)} times: {heading}")
        if not found:
            return None
        start = found[0] + 1
        levels = range(1, heading_level(heading) + 1)
        return start, next((index for index in range(start, len(self.lines))
                            if heading_level(self.visible[index]) in levels), len(self.lines))

    def tables(self, start: int, stop: int) -> list[tuple[int, int]]:
        """Return the range of every table: its header, its rule and its rows."""
        def is_row(index: int) -> bool:
            return index < stop and (self.visible[index] or "").startswith("|")

        found = []
        while start < stop:
            end = start
            while is_row(end):
                end += 1
            if end - start > 1 and TABLE_RULE.fullmatch(self.visible[start + 1] or ""):
                found.append((start, end))
            start = end + 1
        return found

    def entry_end(self, start: int, stop: int) -> int:
        """Return the end of an entry: further lines, code and indented paragraphs belong to it."""
        index = start + 1
        while index < stop:
            line = self.visible[index]
            if line is not None and not line.strip():
                following = next((other for other in range(index, stop) if not self.is_blank(other)), stop)
                if following == stop or self.lines[following][0] not in " \t":
                    return index
                index = following
            elif line is not None and (heading_level(line) or ENTRY_START.match(line)):
                return index
            index += 1
        return stop

    def replaced(self, start: int, stop: int, text: str) -> str:
        """Return the content with other text in a range, which keeps its last line break or lack of one."""
        last = self.lines[stop - 1]
        ending = last[len(last.rstrip("\r\n")):]
        return "".join((*self.lines[:start], text.replace("\n", self.line_break), ending, *self.lines[stop:]))

    def inserted(self, index: int, text: str, *, apart: bool = True) -> str:
        """Return the content with new lines at an index, set apart by blank lines unless they are table rows."""
        above, below = "".join(self.lines[:index]), "".join(self.lines[index:])
        if above and not above.endswith("\n"):
            above += self.line_break
        if apart and index and not self.is_blank(index - 1):
            above += self.line_break
        if apart and below and not self.is_blank(index):
            below = self.line_break + below
        return above + text.replace("\n", self.line_break) + self.line_break + below


def heading_level(line: str | None) -> int:
    """Return the level of a heading, or 0 for every other line."""
    match = HEADING.fullmatch(line or "")
    return len(match[1]) if match else 0


def trimmed(text: str) -> str:
    """Return text with plain line breaks and without those around it."""
    return text.replace("\r\n", "\n").strip("\n")


def cell_ranges(row: str) -> list[tuple[int, int]]:
    borders = [match.start() for match in CELL_BORDER.finditer(row)]
    if row[borders[-1] + 1:].strip():
        borders.append(len(row))
    return [(start + 1, stop) for start, stop in zip(borders, borders[1:])]


def cells(row: str) -> list[str]:
    return [row[start:stop].strip() for start, stop in cell_ranges(row)]


def row_key(path: str, row: str) -> str | None:
    """Return the key of a table row: its first cell, or the number of its specification."""
    if path != SPECIFICATIONS:
        return next(iter(cells(row)), None)
    return next((match[1] for cell in cells(row) if (match := SPECIFICATION_NUMBER.match(cell))), None)


def begins_entry(line: str, key: str) -> bool:
    """Tell whether a line begins the entry of a key, with or without a list marker or brackets."""
    name = re.escape(key)
    return re.match(rf"(?:[-*+] )?(?:\[{name}\]|{name}(?![\w./-]))", line) is not None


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
    require(ends_file or is_line(anchor) and heading_level(anchor), check, f"{identity}: not a heading: {anchor!r}")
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
    require(not document.has_open_code, check, f"{change.id}: a code block of the new text has no end")
    if change.operation == REPLACE:
        levels = range(1, heading_level(change.anchor) + 1)
        require(not any(heading_level(line) in levels for line in document.visible), check,
                f"{change.id}: the new text begins another section")
    else:
        require(change.after.strip() and is_entry(change, document), check,
                f"{change.id}: the new text is not one entry with the key of its anchor")


def is_entry(change: Change, document: Document) -> bool:
    """Tell whether new text has the form of an entry of its file."""
    first, is_row = document.visible[0] or "", False
    if len(document.lines) == 1 and first.startswith("|"):
        is_row = CELL_BORDER.search(first.rstrip(), 1) is not None and first.rstrip().endswith("|")
    if change.path == DECISIONS:
        return change.after in STATUSES if change.operation == UPSERT else is_row and bool(row_key(DECISIONS, first))
    if change.operation == INSERT:
        return True
    if change.path == STATE:
        length = len(document.lines)
        return begins_entry(first, change.key or "") and document.entry_end(0, length) == length
    return is_row and row_key(change.path, first) == change.key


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


def applied(content: str, change: Change) -> str:
    """Return the content of a file after one change, or raise Mismatch."""
    document = Document(content)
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
    start, stop = tables[0]
    number = row_key(DECISIONS, row)
    if any(row_key(DECISIONS, document.visible[index] or "") == number for index in range(start + 2, stop)):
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
    key, tables = change.key or "", document.tables(start, stop)
    if change.path == STATE:
        found = [(index, document.entry_end(index, stop)) for index in range(start, stop)
                 if begins_entry(document.visible[index] or "", key)]
    else:
        found = [(index, index + 1) for header, end in tables for index in range(header + 2, end)
                 if row_key(change.path, document.visible[index] or "") == key]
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


def preview(files: Mapping[str, bytes], deltas: Sequence[Delta], replacements: Sequence[Replacement]) -> Rendering:
    """Render without a check of the reviews, to show a reviewer the files that the replacements produce."""
    chosen = {item.id: item for item in replacements}
    texts: dict[str, str] = {}
    for path, content in files.items():
        if path not in OPERATIONS:
            continue
        try:
            texts[path] = content.decode("utf-8")
        except UnicodeDecodeError as error:
            raise Refusal("input-unreadable", f"{path} is not UTF-8: {error}") from error
    conflicts = []
    for delta in deltas:
        try:
            if delta.path not in texts:
                raise Mismatch("file-missing", f"The file is absent: {delta.path}")
            texts[delta.path] = applied(texts[delta.path], chosen.get(delta.id, delta))
        except Mismatch as mismatch:
            conflicts.append(Conflict(delta.id, delta.path, mismatch.reason, mismatch.detail))
    return Rendering({path: texts[path].encode() if path in texts else content for path, content in files.items()},
                     tuple(conflicts))


def review_conflicts(candidate: Rendering, deltas: Sequence[Delta],
                     replacements: Sequence[Replacement]) -> dict[str, Conflict]:
    """Return a conflict for each replacement whose review does not approve the rendered file."""
    authors = {delta.id: delta.source_step for delta in deltas}
    unfit = {conflict.id for conflict in candidate.conflicts}
    reasons = {}
    for item in replacements:
        if item.id in unfit:
            continue
        if item.result != "pass":
            reasons[item.id] = "review-failed", f"The review has the result {item.result!r}"
        elif item.provenance.strip().casefold() == authors[item.id].casefold():
            reasons[item.id] = "review-not-independent", "The review comes from the step that recorded the change"
        elif item.subject != digest(candidate.files[item.path]):
            reasons[item.id] = "review-stale", "The review covers another content of the file"
    # Each review covers the whole file, so one that fails leaves the other ones without their subject.
    refused = {item.path for item in replacements if item.id in reasons}
    for item in replacements:
        if item.path in refused and item.id not in unfit:
            reasons.setdefault(item.id, ("review-stale", "Another replacement of the file is refused"))
    return {item.id: Conflict(item.id, item.path, *reasons[item.id]) for item in replacements if item.id in reasons}


def render(files: Mapping[str, bytes], deltas: Sequence[Delta], replacements: Sequence[Replacement] = (), *,
           relocation: LinkRelocation | None = None) -> Rendering:
    """Apply the changes in order, then relocate links. A review covers a file before that relocation."""
    result = preview(files, deltas, replacements)
    refused = review_conflicts(result, deltas, replacements)
    if refused:
        remaining = preview(files, [delta for delta in deltas if delta.id not in refused], replacements)
        found = refused | {conflict.id: conflict for conflict in remaining.conflicts}
        result = Rendering(remaining.files, tuple(found[delta.id] for delta in deltas if delta.id in found))
    return result if relocation is None else Rendering(relocation.relocate(result.files), result.conflicts)
