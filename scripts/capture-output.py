#!/usr/bin/env python3
"""Run one check once, keep its full output locally and print a bounded preview.

The run subcommand captures; read prints exact stored bytes and verify checks an
output reference, both only after the whole stored stream matches its manifest.
Started by scripts/capture-output.sh, which checks for Python 3.11 or newer.
Standard library only; no network. The only subprocesses are the launched child
and three read-only Git lookups. The module-level functions store_write,
publish, store_sync, parse, deliver_preview and append_read_record are
replaceable seams for fault drivers.
"""

from __future__ import annotations

from datetime import datetime, timezone
import errno
import fcntl
import hashlib
import json
import os
import re
import secrets
import selectors
import signal
import stat
import subprocess
import sys
import time
from typing import Any, Callable, Mapping, NamedTuple, Sequence


DEFAULT_LIMIT = 8192
CHUNK = 64 * 1024
STREAMS = ("stderr", "stdout")
PARSERS = ("pytest@1", "unittest@1", "orchestrail-validator@1", "locations@1")
PURPOSES = ("test", "lint", "build", "validate", "search", "other")
STATUSES = ("complete", "partial", "failed", "not_started")
POST_LAUNCH_CODES = ("capture-partial", "publish-failed", "internal-error", "store-sync-failed",
                     "preview-io-error")
STORE_NAME = "orchestrail-output"
TOOL = "capture-output@1"
ID_ATTEMPTS = 16
WIDE_NUMBER = "9" * 20
DETAIL_LIMIT = 200
LIMIT_RE = re.compile(r"[0-9]{1,12}")
TIMEOUT_RE = re.compile(r"[1-9][0-9]{0,8}")
INTERRUPTING = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
WAIT_POLL_SECONDS = 0.05
MAX_WAIT_SECONDS = 3600.0  # select() rejects very large timeouts; longer deadlines are re-checked per slice
GIT_WORD_RE = re.compile(r"(^|[^A-Za-z0-9_.-])(git|gh)([^A-Za-z0-9_.-]|$)")
LOG_STEP_WORD_RE = re.compile(r"(^|[^A-Za-z0-9_.-])log-step(-hook)?\.sh([^A-Za-z0-9_.-]|$)")
GIT_STRIPPED = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
NEW_FILE_FLAGS = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


class Refusal(Exception):
    """A pre-launch check failed; nothing was started and nothing is left behind."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


class PublishFailed(Exception):
    """Writing or renaming the staged artifact failed before the publication point."""


class Entry(NamedTuple):
    """A directory entry addressed relative to an open directory descriptor."""

    dir_fd: int
    name: str


# ------------------------------------------------------------------ seams


def store_write(fd: int, data: bytes) -> int:
    """Write one chunk to a stored stream; return the number of bytes accepted."""
    return os.write(fd, data)


def publish(staging: Entry, final: Entry) -> None:
    """Rename the staging directory to its final name (the publication point)."""
    os.rename(staging.name, final.name, src_dir_fd=staging.dir_fd, dst_dir_fd=final.dir_fd)


def store_sync(directory: int) -> None:
    """Make the publication rename durable."""
    os.fsync(directory)


def parse(manifest_streams: Mapping[str, Mapping[str, Any]], limit: int, parser: str) -> dict[str, Any]:
    """Select a parser and collect its records and summary counts from the stored text streams.

    manifest_streams maps each stream name to its record plus an open descriptor `fd`.
    `records` keeps only the first records a preview of this limit can show or point to;
    `record_count` is the total.
    """
    collector = Collector(keep=limit // 24 + 2)
    long_lines = 0
    for name in STREAMS:
        stream = manifest_streams[name]
        if stream["binary"] or not stream["stored_bytes"]:
            continue
        long_lines += scan_lines(stream["fd"], stream["stored_bytes"], limit,
                                 lambda start, end, text, name=name: collector.visit(name, start, end, text))
    chosen = collector.select(parser)
    counts = collector.counts(chosen)
    return {"parser": chosen, "records": collector.kept[chosen] if chosen else [],
            "record_count": collector.total[chosen] if chosen else 0, **counts, "long_lines": long_lines}


def deliver_preview(data: bytes) -> None:
    """Write the whole preview to standard output."""
    write_all(1, data)


def append_read_record(fd: int, data: bytes) -> int:
    """Append one read-log record in a single write."""
    return os.write(fd, data)


# ------------------------------------------------------------------ small helpers


_reported: set[str] = set()


def write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view):]


def capped_detail(detail: str) -> str:
    """The longest prefix of detail whose UTF-8 encoding fits DETAIL_LIMIT bytes, never splitting a character."""
    data = detail.encode("utf-8", "replace")
    if len(data) <= DETAIL_LIMIT:
        return detail
    return data[:DETAIL_LIMIT].decode("utf-8", "ignore")


def diagnose(code: str, detail: str, started: bool | None = None) -> None:
    """One stderr line per code; never carries argument or output bytes."""
    if code in _reported:
        return
    _reported.add(code)
    phase = "" if started is None else f"started={'yes' if started else 'no'}: "
    line = f"capture-output: {code}: {phase}{capped_detail(detail)}"
    try:
        write_all(2, (line + "\n").encode("utf-8", "replace"))
    except OSError:
        pass


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def utc_now() -> str:
    moment = datetime.now(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def errno_name(number: int | None) -> str:
    if number is None:
        return "EIO"
    return errno.errorcode.get(number, f"E{number}")


def signal_name(number: int) -> str:
    try:
        return signal.Signals(number).name
    except ValueError:
        return f"SIG{number}"


def pread_all(fd: int, offset: int, length: int) -> bytes:
    parts, done = [], 0
    while done < length:
        piece = os.pread(fd, min(CHUNK, length - done), offset + done)
        if not piece:
            break
        parts.append(piece)
        done += len(piece)
    return b"".join(parts)


# ------------------------------------------------------------------ rendering units


def unit_at(data: bytes, index: int) -> tuple[int, bytes]:
    """Width and rendering of the unit at index: one valid UTF-8 scalar or one byte."""
    lead = data[index]
    if lead < 0x80:
        width = 1
    elif 0xC2 <= lead <= 0xDF:
        width = 2
    elif 0xE0 <= lead <= 0xEF:
        width = 3
    elif 0xF0 <= lead <= 0xF4:
        width = 4
    else:
        width = 0
    if width and index + width <= len(data):
        chunk = data[index:index + width]
        try:
            point = ord(chunk.decode("utf-8"))
        except UnicodeDecodeError:
            point = -1
        if point >= 0:
            if point in (0x09, 0x0A):
                return width, chunk
            if point <= 0x1F or 0x7F <= point <= 0x9F:
                return width, b"\\x%02x" % point
            return width, chunk
    return 1, b"\\x%02x" % lead


def render(data: bytes) -> bytes:
    parts, index = [], 0
    while index < len(data):
        width, rendered = unit_at(data, index)
        parts.append(rendered)
        index += width
    return b"".join(parts)


class Source:
    """A stored stream read through its open descriptor with bounded reads."""

    def __init__(self, fd: int, size: int, binary: bool) -> None:
        self.fd = fd
        self.size = size
        self.binary = binary
        self._whole: bytes | None = None

    def read(self, offset: int, length: int) -> bytes:
        return pread_all(self.fd, offset, max(0, min(length, self.size - offset)))

    def whole_rendering(self) -> bytes:
        if self._whole is None:
            self._whole = render(self.read(0, self.size))
        return self._whole

    def head(self, budget: int) -> tuple[int, bytes]:
        """Longest unit-aligned prefix whose rendering fits budget; rendering is never shorter than its bytes."""
        window = self.read(0, min(self.size, max(budget, 0) + 3))
        index, total, parts = 0, 0, []
        while index < len(window) and index < self.size:
            width, rendered = unit_at(window, index)
            if total + len(rendered) > budget:
                break
            total += len(rendered)
            parts.append(rendered)
            index += width
        return index, b"".join(parts)

    def boundary_at_or_before(self, offset: int) -> int:
        """A non-continuation byte always starts a unit; three continuation bytes before offset make offset a boundary."""
        start = max(0, offset - 3)
        window = self.read(start, offset - start + 1)
        for position in range(offset, offset - 4, -1):
            if position <= 0:
                return 0
            if not 0x80 <= window[position - start] <= 0xBF:
                return position
        return offset

    def tail(self, after: int, budget: int) -> tuple[int, bytes]:
        """Longest unit-aligned suffix starting at or after `after` whose rendering fits budget."""
        lowest = max(after, self.size - max(budget, 0))
        if lowest >= self.size:
            return self.size, b""
        origin = self.boundary_at_or_before(lowest)
        window = self.read(origin, self.size - origin)
        units, index = [], 0
        while index < len(window):
            width, rendered = unit_at(window, index)
            units.append((origin + index, rendered))
            index += width
        start, total, parts = self.size, 0, []
        for position, rendered in reversed(units):
            if position < lowest or total + len(rendered) > budget:
                break
            total += len(rendered)
            parts.append(rendered)
            start = position
        return start, b"".join(reversed(parts))


def block(header: str, rendered: bytes) -> bytes:
    return header.encode("ascii") + b"\n" + rendered + (b"" if rendered.endswith(b"\n") else b"\n")


def whole_block(name: str, source: Source, cap: int) -> bytes | None:
    """The whole block when it can fit cap; renderings are never shorter than the stored bytes."""
    header = f"--- {name} [0,{source.size}) ---"
    if len(header) + 1 + source.size > cap:
        return None
    content = block(header, source.whole_rendering())
    return content if len(content) <= cap else None


def diagnostics_block(allowance: int, sources: Mapping[str, Source], parser: str | None,
                      records: Sequence[Record]) -> tuple[bytes, int]:
    """The records block within allowance and the number of records it shows.

    Empty when the heading and the first record line do not both fit; otherwise records
    are added in order until the first one that does not fit.
    """
    if not records:
        return b"", 0
    content = f"--- diagnostics {parser} ---\n".encode("ascii")
    shown = 0
    for record in records:
        prefix = f"{record.stream}[{record.start},{record.end}) ".encode("ascii")
        room = allowance - len(content) - len(prefix) - 1
        if record.end - record.start > room:  # a rendering is never shorter than its bytes
            break
        rendered = render(sources[record.stream].read(record.start, record.end - record.start))
        if len(rendered) > room:
            break
        content += prefix + rendered + b"\n"
        shown += 1
    return (content, shown) if shown else (b"", 0)


def layout_sources(budget: int, sources: Mapping[str, Source], parser: str | None = None,
                   records: Sequence[Record] = (), record_count: int = 0
                   ) -> tuple[str, bytes, list[dict[str, Any]], int]:
    """Choose the whole or excerpts layout for a body budget; return it with the number of records shown.

    The whole layout counts every record as shown and renders none; the excerpts layout
    renders the fitting prefix of records before the stream excerpts.
    """
    order = [name for name in STREAMS if name in sources and sources[name].size]
    markers = {name: f"--- {name} binary, not shown ---\n".encode("ascii")
               for name in order if sources[name].binary}
    wholes = {name: whole_block(name, sources[name], budget) for name in order if name not in markers}
    if all(content is not None for content in wholes.values()):
        body = [markers[name] if name in markers else wholes[name] for name in order]
        if sum(len(part) for part in body if part is not None) <= budget:
            ranges = [{"stream": name, "kind": "whole", "start": 0, "end": sources[name].size}
                      for name in order if name not in markers]
            return "whole", b"".join(part for part in body if part is not None), ranges, record_count
    remaining = budget - sum(len(marker) for marker in markers.values())
    records_block, shown = diagnostics_block(remaining // 2, sources, parser, records)
    remaining -= len(records_block)
    pending = [name for name in order if name not in markers]
    parts: list[bytes] = [records_block]
    ranges: list[dict[str, Any]] = []
    for name in order:
        if name in markers:
            parts.append(markers[name])
            continue
        share = remaining // len(pending)
        pending.remove(name)
        source = sources[name]
        size = source.size
        emitted = b""
        whole = whole_block(name, source, share)
        if whole is not None:
            emitted = whole
            ranges.append({"stream": name, "kind": "whole", "start": 0, "end": size})
        else:
            wide = "9" * len(str(size))
            content = (share - len(f"--- {name} head [0,{wide}) of {size} ---\n")
                       - len(f"--- {name} tail [{wide},{size}) of {size} ---\n") - 2)
            if content > 0:
                head_end, head = source.head(content // 2)
                tail_start, tail = source.tail(head_end, content - len(head))
                if head_end > 0:
                    emitted += block(f"--- {name} head [0,{head_end}) of {size} ---", head)
                    ranges.append({"stream": name, "kind": "head", "start": 0, "end": head_end})
                if tail_start < size:
                    emitted += block(f"--- {name} tail [{tail_start},{size}) of {size} ---", tail)
                    ranges.append({"stream": name, "kind": "tail", "start": tail_start, "end": size})
        parts.append(emitted)
        remaining -= len(emitted)
    return "excerpts", b"".join(parts), ranges, shown


def layout_body(budget: int, stream_paths: Mapping[str, str | os.PathLike[str]],
                records: tuple[str, Sequence[Record]] | None = None) -> tuple[str, bytes, list[dict[str, Any]]]:
    """Layout, body and ranges of stored stream files for a body budget.

    records, when given, is the parser id and its records in parser order; the excerpts
    layout renders the fitting prefix of them before the stream excerpts.
    """
    parser, found = records if records is not None else (None, ())
    descriptors: list[int] = []
    try:
        sources = {}
        for name, path in stream_paths.items():
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            descriptors.append(fd)
            size = os.fstat(fd).st_size
            binary = any(b"\0" in pread_all(fd, offset, min(CHUNK, size - offset))
                         for offset in range(0, size, CHUNK))
            sources[name] = Source(fd, size, binary)
        layout, body, ranges, _ = layout_sources(budget, sources, parser, found, len(found))
        return layout, body, ranges
    finally:
        for fd in descriptors:
            os.close(fd)


# ------------------------------------------------------------------ diagnostic parsers


class Record(NamedTuple):
    """One recognized line: its stream and byte range without the terminating LF."""

    stream: str
    start: int
    end: int


COUNT_FIELDS = ("failed", "errors", "passed", "skipped")
COUNT_DIGITS = 20
RECORD_PATTERNS = {
    "pytest@1": re.compile(r"^(FAILED|ERROR) (\S+)"),
    "unittest@1": re.compile(r"^(FAIL|ERROR): (\S+)"),
    "orchestrail-validator@1": re.compile(r"^\[FAIL\] "),
    "locations@1": re.compile(r"^[^\s:][^:]*:[0-9]+(?::[0-9]+)?: \S"),
}
PYTEST_SUMMARY_RE = re.compile(r"^=+ (?P<body>.+?) in [0-9]+(?:\.[0-9]+)?s(?: \([0-9:.]+\))? =+$")
PYTEST_ITEM_RE = re.compile(r"^(?P<n>[0-9]+) (?P<word>[a-z]+)$")
PYTEST_WORDS = {"failed": "failed", "error": "errors", "errors": "errors", "passed": "passed", "skipped": "skipped"}
UNITTEST_RAN_RE = re.compile(r"^Ran (?P<ran>[0-9]+) tests? in [0-9]+(?:\.[0-9]+)?s$")
UNITTEST_RESULT_RE = re.compile(r"^(OK|FAILED)(?: \((?P<items>[^)]*)\))?$")
UNITTEST_ITEM_RE = re.compile(
    r"^(?P<key>failures|errors|skipped|expected failures|unexpected successes)=(?P<n>[0-9]+)$")
UNITTEST_KEYS = ("failures", "errors", "skipped", "expected failures", "unexpected successes")
VALIDATOR_HEADING_RE = re.compile(r"^=== Contract Validation ===$")
VALIDATOR_COUNT_RES = {"passed": re.compile(r"^  Passed: ([0-9]+)$"), "failed": re.compile(r"^  Failed: ([0-9]+)$"),
                       "skipped": re.compile(r"^  Skipped: ([0-9]+)$")}
SUMMARY_PARSERS = ("pytest@1", "unittest@1", "orchestrail-validator@1")


def scan_lines(fd: int, size: int, limit: int, visit: Callable[[int, int, str], None]) -> int:
    """Call visit(start, end, text) for each line of at most limit raw bytes; return the number of longer lines.

    Lines are split at LF and the final line may lack one; end excludes the LF. A line is
    decoded for matching after removing one trailing CR. Memory stays bounded by the chunk
    size and the limit, whatever the stream size.
    """
    long_lines, offset, start = 0, 0, 0
    pending = bytearray()
    overflow = False

    def finish(end: int) -> None:
        nonlocal long_lines
        if overflow:
            long_lines += 1
            return
        raw = bytes(pending)
        visit(start, end, raw.removesuffix(b"\r").decode("utf-8", "replace"))

    while offset < size:
        chunk = os.pread(fd, min(CHUNK, size - offset), offset)
        if not chunk:
            break
        position = 0
        while True:
            newline = chunk.find(b"\n", position)
            piece_end = len(chunk) if newline < 0 else newline
            if not overflow:
                pending += chunk[position:piece_end]
                if len(pending) > limit:
                    overflow = True
                    pending.clear()
            if newline < 0:
                break
            finish(offset + newline)
            start = offset + newline + 1
            pending.clear()
            overflow = False
            position = newline + 1
        offset += len(chunk)
    if start < offset:
        finish(offset)
    return long_lines


def count_value(digits: str) -> int | None:
    return int(digits) if len(digits) <= COUNT_DIGITS else None


def tally(pairs: list[tuple[str, str]], fields: tuple[str, ...]) -> dict[str, int | None]:
    """Counts per field: absent is 0, more than 20 digits or a duplicated field is unknown."""
    values: dict[str, int | None] = {name: 0 for name in fields}
    seen: dict[str, int] = {}
    for name, digits in pairs:
        seen[name] = seen.get(name, 0) + 1
        values[name] = None if seen[name] > 1 else count_value(digits)
    return values


class Collector:
    """One pass over the eligible lines in parser order, gathering every parser's evidence."""

    def __init__(self, keep: int) -> None:
        self.keep = keep
        self.kept: dict[str, list[Record]] = {name: [] for name in PARSERS}
        self.total: dict[str, int] = {name: 0 for name in PARSERS}
        self.pytest: dict[str, int | None] | None = None
        self.ran: tuple[str, str] | None = None
        self.result: str | None = None
        self.validator: tuple[str, dict[str, str | None]] | None = None

    def visit(self, stream: str, start: int, end: int, text: str) -> None:
        for name, pattern in RECORD_PATTERNS.items():
            if pattern.match(text):
                self.total[name] += 1
                if len(self.kept[name]) < self.keep:
                    self.kept[name].append(Record(stream, start, end))
        summary = PYTEST_SUMMARY_RE.match(text)
        if summary:
            pairs = []
            for item in summary["body"].split(", "):
                found = PYTEST_ITEM_RE.match(item)
                if found and found["word"] in PYTEST_WORDS:
                    pairs.append((PYTEST_WORDS[found["word"]], found["n"]))
            self.pytest = tally(pairs, COUNT_FIELDS)
        ran = UNITTEST_RAN_RE.match(text)
        if ran:
            self.ran, self.result = (stream, ran["ran"]), None
        elif self.ran is not None and self.result is None and self.ran[0] == stream:
            result = UNITTEST_RESULT_RE.match(text)
            if result:
                self.result = result["items"] or ""
        if VALIDATOR_HEADING_RE.match(text):
            self.validator = (stream, {})
        elif self.validator is not None and self.validator[0] == stream:
            for name, pattern in VALIDATOR_COUNT_RES.items():
                found = pattern.match(text)
                if found:  # a repeated count line makes that count unknown
                    self.validator[1][name] = None if name in self.validator[1] else found[1]

    def occurs(self, parser: str) -> bool:
        return {"pytest@1": self.pytest is not None, "unittest@1": self.ran is not None,
                "orchestrail-validator@1": self.validator is not None}[parser]

    def select(self, parser: str) -> str | None:
        if parser == "none":
            return None
        if parser != "auto":
            return parser
        for name in SUMMARY_PARSERS:
            if self.occurs(name):
                return name
        return "locations@1" if self.total["locations@1"] else None

    def counts(self, parser: str | None) -> dict[str, int | None]:
        unknown: dict[str, int | None] = {name: None for name in COUNT_FIELDS}
        if parser == "pytest@1" and self.pytest is not None:
            return dict(self.pytest)
        if parser == "unittest@1" and self.ran is not None and self.result is not None:
            items = []
            for item in self.result.split(", ") if self.result else []:
                found = UNITTEST_ITEM_RE.match(item)
                if found:
                    items.append((found["key"], found["n"]))
            values = tally(items, UNITTEST_KEYS)
            ran = count_value(self.ran[1])
            passed = None
            if ran is not None and all(value is not None for value in values.values()):
                remainder = ran - sum(value for value in values.values() if value is not None)
                passed = remainder if remainder >= 0 else None
            return {"failed": values["failures"], "errors": values["errors"], "passed": passed,
                    "skipped": values["skipped"]}
        if parser == "orchestrail-validator@1" and self.validator is not None:
            found = self.validator[1]
            known = {name: None if (digits := found.get(name)) is None else count_value(digits)
                     for name in ("failed", "passed", "skipped")}
            return {"failed": known["failed"], "errors": None, "passed": known["passed"],
                    "skipped": known["skipped"]}
        return unknown


# ------------------------------------------------------------------ preview text


def count_text(value: int | None) -> str:
    return "unknown" if value is None else str(value)


def header_text(artifact_id: str, label: str, status: str,
                stream_lines: Mapping[str, tuple[Any, Any, Any, bool]],
                diagnostics: Mapping[str, Any], shown: str, next_record: str, truncated: bool) -> bytes:
    lines = [f"capture: v1 {artifact_id}", f"command: {label}", f"capture-status: {status}"]
    for name in STREAMS:
        observed, stored, line_total, binary = stream_lines[name]
        lines.append(f"{name}: bytes={observed} stored={stored} lines={line_total} "
                     f"binary={'yes' if binary else 'no'}")
    lines.append(
        f"diagnostics: parser={diagnostics['parser'] or 'none'} records={diagnostics['records']} "
        f"shown={shown} failed={count_text(diagnostics['failed'])} "
        f"errors={count_text(diagnostics['errors'])} passed={count_text(diagnostics['passed'])} "
        f"skipped={count_text(diagnostics['skipped'])} next={next_record}")
    lines.append(f"truncated: {'yes' if truncated else 'no'}")
    return "".join(line + "\n" for line in lines).encode("utf-8")


def trailer_text(artifact_id: str, digest: str, label: str, status: str) -> bytes:
    return (f"retrieve: bash '<absolute helper path>' read --artifact {artifact_id} "
            f"--manifest-sha256 {digest} --stream <stdout|stderr> --offset <byte> --length <bytes>\n"
            f"OUTPUT {artifact_id} | sha256:{digest} | {label} | capture:{status}\n").encode("ascii")


def unpublished_trailer(code: str) -> bytes:
    return f"retrieve: none — {code}\nOUTPUT none — {code}\n".encode("utf-8")


def longest_label() -> str:
    labels = ["exit:255", "timeout:999999999s"]
    labels += [f"signal:{item.name}" for item in signal.Signals]
    labels += [f"interrupted:{item}" for item in ("SIGINT", "SIGTERM", "SIGHUP")]
    labels += [f"launch-error:{name}" for name in errno.errorcode.values()]
    integer_width = len(str(2 ** 31 - 1))
    labels += [f"signal:SIG{'9' * integer_width}", f"launch-error:E{'9' * integer_width}"]
    return max(labels, key=len)


def minimum_limit() -> int:
    """Size of the widest preview skeleton with an empty body and both binary markers."""
    label = longest_label()
    status = max(STATUSES, key=len)
    wide = {name: (WIDE_NUMBER, WIDE_NUMBER, WIDE_NUMBER, True) for name in STREAMS}
    diagnostics = {"parser": max(PARSERS, key=len), "records": WIDE_NUMBER, "failed": WIDE_NUMBER,
                   "errors": WIDE_NUMBER, "passed": WIDE_NUMBER, "skipped": WIDE_NUMBER}
    markers = sum(len(f"--- {name} binary, not shown ---\n") for name in STREAMS)
    published = (len(header_text("f" * 32, label, status, wide, diagnostics, WIDE_NUMBER,
                                 "stderr:" + WIDE_NUMBER, True))
                 + markers + len(trailer_text("f" * 32, "f" * 64, label, "not_started")))
    header = header_text("unpublished", label, status, wide, diagnostics, WIDE_NUMBER,
                         "stderr:" + WIDE_NUMBER, True)
    unpublished = len(header) + markers + len(unpublished_trailer(max(POST_LAUNCH_CODES, key=len)))
    return max(published, unpublished)


# ------------------------------------------------------------------ store


def git_environment() -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key not in GIT_STRIPPED}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    return env


def git_read(cwd: str, *args: str) -> str | None:
    try:
        result = subprocess.run(["git", "-C", cwd, *args], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                env=git_environment(), check=False)
    except OSError:
        return None
    if result.returncode != 0:
        return None
    text = os.fsdecode(result.stdout)
    return text[:-1] if text.endswith("\n") else text


def open_store(common_dir: str) -> int:
    """Open or create the store with no link following and require a private real directory."""
    try:
        common = os.open(common_dir, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as error:
        raise Refusal("store-unavailable", "the Git common directory cannot be opened") from error
    try:
        try:
            os.mkdir(STORE_NAME, 0o700, dir_fd=common)
        except FileExistsError:
            pass
        except OSError as error:
            raise Refusal("store-unavailable", "the output store cannot be created") from error
        try:
            store = os.open(STORE_NAME, DIRECTORY_FLAGS, dir_fd=common)
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.ENOTDIR):
                raise Refusal("store-unsafe", "the output store is not a real directory") from error
            raise Refusal("store-unavailable", "the output store cannot be opened") from error
    finally:
        os.close(common)
    info = os.fstat(store)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        os.close(store)
        raise Refusal("store-unsafe", "the output store must be a private directory owned by this user")
    return store


def remove_staging(store: int, name: str, files: list[str]) -> None:
    """Remove only the staging directory this invocation created and its files."""
    try:
        directory = os.open(name, DIRECTORY_FLAGS, dir_fd=store)
    except OSError:
        return
    try:
        for entry in files:
            try:
                os.unlink(entry, dir_fd=directory)
            except OSError:
                pass
    finally:
        os.close(directory)
    try:
        os.rmdir(name, dir_fd=store)
    except OSError:
        pass


def create_file(directory: int, name: str) -> int:
    fd = os.open(name, NEW_FILE_FLAGS, 0o600, dir_fd=directory)
    try:
        os.fchmod(fd, 0o600)
    except OSError:
        os.close(fd)
        raise
    return fd


def create_staging(store: int) -> tuple[str, int, dict[str, int]]:
    """Exclusively create .tmp-<id> with empty stdout and stderr files."""
    for _ in range(ID_ATTEMPTS):
        artifact_id = secrets.token_hex(16)
        name = f".tmp-{artifact_id}"
        if exists_at(store, artifact_id):
            continue
        try:
            os.mkdir(name, 0o700, dir_fd=store)
        except FileExistsError:
            continue
        except OSError as error:
            raise Refusal("store-unavailable", "the staging directory cannot be created") from error
        staging: int | None = None
        files: dict[str, int] = {}
        try:
            staging = os.open(name, DIRECTORY_FLAGS, dir_fd=store)
            os.fchmod(staging, 0o700)
            for stream in STREAMS:
                files[stream] = create_file(staging, stream)
            return artifact_id, staging, files
        except OSError as error:  # the directory is this invocation's own, so both stream names are safe to remove
            close_files(files)
            if staging is not None:
                os.close(staging)
            remove_staging(store, name, list(STREAMS))
            raise Refusal("store-unavailable", "the staging files cannot be created") from error
    raise Refusal("store-unavailable", "no unused artifact identifier was found")


def exists_at(directory: int, name: str) -> bool:
    try:
        os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return True


def write_new_file(directory: int, name: str, data: bytes) -> None:
    fd = create_file(directory, name)
    try:
        write_all(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)


# ------------------------------------------------------------------ capture


class StreamState:
    """Counts, digest and flags of one stream as it is drained and stored."""

    def __init__(self, fd: int) -> None:
        self.fd = fd
        self.observed = 0
        self.stored = 0
        self.digest = hashlib.sha256()
        self.newlines = 0
        self.last = b""
        self.binary = False
        self.drained = False
        self.write_error: str | None = None

    def consume(self, data: bytes) -> None:
        self.observed += len(data)
        offset = 0
        while self.write_error is None and offset < len(data):
            try:
                written = store_write(self.fd, data[offset:])
            except OSError as error:
                self.write_error = errno_name(error.errno)
                return
            if not isinstance(written, int) or written <= 0:
                self.write_error = "EIO"
                return
            segment = data[offset:offset + written]
            self.digest.update(segment)
            self.newlines += segment.count(b"\n")
            self.binary = self.binary or b"\0" in segment
            self.last = segment[-1:]
            self.stored += written
            offset += written

    @property
    def lines(self) -> int:
        return self.newlines + (1 if self.stored and self.last != b"\n" else 0)

    def record(self) -> dict[str, Any]:
        return {"observed_bytes": self.observed, "stored_bytes": self.stored,
                "sha256": self.digest.hexdigest(), "lines": self.lines, "binary": self.binary,
                "drained": self.drained, "write_error": self.write_error}


class Interrupts:
    """Forward the first SIGINT, SIGTERM or SIGHUP to the child's process group; a second one asks for a kill."""

    def __init__(self) -> None:
        self.first: int | None = None
        self.kill_requested = False
        self.process: subprocess.Popen[bytes] | None = None
        self.wake_read, self.wake_write = os.pipe()
        os.set_blocking(self.wake_read, False)
        os.set_blocking(self.wake_write, False)
        self._previous: dict[int, Any] = {}

    def install(self) -> None:
        for number in INTERRUPTING:
            self._previous[number] = signal.signal(number, self._handle)

    def restore(self) -> None:
        for number, handler in self._previous.items():
            signal.signal(number, handler)
        self._previous.clear()
        os.close(self.wake_read)
        os.close(self.wake_write)

    def attach(self, process: subprocess.Popen[bytes]) -> None:
        """Start forwarding to the new child, including a signal that arrived during the launch."""
        self.process = process
        if self.first is not None:
            self.forward(self.first)

    def forward(self, number: int) -> None:
        """Signal only the process group this run created, and only while its leader is unreaped."""
        process = self.process
        if process is not None and process.returncode is None:
            try:
                os.killpg(process.pid, number)
            except OSError:
                pass

    def clear_wake(self) -> None:
        try:
            while os.read(self.wake_read, 64):
                pass
        except OSError:
            pass

    def reachable(self) -> bool:
        """Whether a forward can still reach the child: it is not launched yet, or launched and unreaped."""
        return self.process is None or self.process.returncode is None

    def _handle(self, number: int, _frame: object) -> None:
        if self.first is None:
            # A signal after the child was reaped reaches nobody, so it changes no recorded outcome.
            if self.reachable():
                self.first = number
                self.forward(number)
        else:
            self.kill_requested = True
        try:
            os.write(self.wake_write, b"\0")
        except OSError:
            pass


class Supervision(NamedTuple):
    """What happened while the child ran: a timeout and the first unexpected error, if any."""

    timed_out: bool
    error: Exception | None


def accept_chunk(state: StreamState, data: bytes, discarding: bool) -> Exception | None:
    """Store one chunk; after an unexpected error only count it so the child never blocks."""
    if discarding:
        state.observed += len(data)
        return None
    try:
        state.consume(data)
    except Exception as error:  # an OSError from store_write is handled inside consume
        return error
    return None


def force_finish(process: subprocess.Popen[bytes], pipes: Mapping[int, str], open_fds: set[int],
                 states: Mapping[str, StreamState], discarding: bool) -> Exception | None:
    """Kill the process group, reap the child, then read at most one chunk per open pipe without blocking."""
    if process.returncode is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
    process.wait()
    error = None
    for fd in sorted(open_fds):
        os.set_blocking(fd, False)
        try:
            data = os.read(fd, CHUNK)
        except OSError:
            continue
        if not data:
            states[pipes[fd]].drained = True
            continue
        error = error or accept_chunk(states[pipes[fd]], data, discarding or error is not None)
    open_fds.clear()
    return error


def supervise(process: subprocess.Popen[bytes], states: Mapping[str, StreamState], interrupts: Interrupts,
              deadline: float | None) -> Supervision:
    """Drain both pipes, wait for the child, and enforce the timeout and interrupting signals throughout."""
    assert process.stdout is not None and process.stderr is not None
    pipes = {process.stdout.fileno(): "stdout", process.stderr.fileno(): "stderr"}
    open_fds = set(pipes)
    timed_out = False
    error: Exception | None = None
    with selectors.DefaultSelector() as selector:
        for fd, name in pipes.items():
            selector.register(fd, selectors.EVENT_READ, name)
        selector.register(interrupts.wake_read, selectors.EVENT_READ, None)
        while True:
            now = time.monotonic()
            expired = deadline is not None and now >= deadline
            # The child is polled only after both pipes closed, so its group id stays reserved while signalled.
            if interrupts.kill_requested or (expired and (open_fds or process.poll() is None)):
                timed_out = expired and not interrupts.kill_requested
                error = force_finish(process, pipes, open_fds, states, error is not None) or error
                break
            if not open_fds and process.poll() is not None:
                break
            if open_fds:
                wait = None if deadline is None else max(0.0, min(MAX_WAIT_SECONDS, deadline - now))
            else:
                wait = WAIT_POLL_SECONDS if deadline is None else max(0.0, min(WAIT_POLL_SECONDS, deadline - now))
            for key, _ in selector.select(wait):
                if key.data is None:
                    interrupts.clear_wake()
                    continue
                data = os.read(key.fd, CHUNK)
                if not data:
                    selector.unregister(key.fd)
                    open_fds.discard(key.fd)
                    states[key.data].drained = True
                    continue
                error = error or accept_chunk(states[key.data], data, error is not None)
    process.stdout.close()
    process.stderr.close()
    process.wait()
    return Supervision(timed_out, error)


def command_status(started: bool, returncode: int | None, launch_error: str | None,
                   interrupted_by: int | None = None, timeout: int | None = None) -> dict[str, Any]:
    """The first matching outcome: launch error, interruption, timeout, then the child's own end."""
    status: dict[str, Any] = {"started": started, "kind": "exit", "exit_code": None, "signal": None,
                              "signal_name": None, "launch_error": None, "interrupted_by": None}
    if launch_error is not None:
        status.update(kind="launch-error", launch_error=launch_error, label=f"launch-error:{launch_error}")
        return status
    if returncode is not None and returncode < 0:
        name = signal_name(-returncode)
        status.update(kind="signal", signal=-returncode, signal_name=name, label=f"signal:{name}")
    else:
        status.update(exit_code=returncode, label=f"exit:{returncode}")
    if interrupted_by is not None:
        name = signal_name(interrupted_by)
        status.update(kind="interrupted", interrupted_by=name, label=f"interrupted:{name}")
    elif timeout is not None:
        status.update(kind="timeout", label=f"timeout:{timeout}s")
    return status


def exit_code_for(command: Mapping[str, Any], capture: str) -> int:
    kind = command["kind"]
    if kind == "launch-error":
        return 127 if command["launch_error"] == "ENOENT" else 126
    if kind == "interrupted":
        return 128 + int(signal.Signals[command["interrupted_by"]])
    if kind == "timeout":
        return 124
    if kind == "signal":
        return 128 + command["signal"]
    if command["exit_code"] > 0:
        return command["exit_code"]
    return 0 if capture == "complete" else 125


# ------------------------------------------------------------------ run


def parse_run_options(arguments: list[str]) -> tuple[dict[str, str], list[str]]:
    options: dict[str, str] = {}
    choices = {"--limit-bytes": None, "--purpose": PURPOSES, "--parser": ("auto", "none", *PARSERS),
               "--timeout-seconds": None}
    index = 0
    while index < len(arguments) and arguments[index] != "--":
        option = arguments[index]
        if option not in choices or option in options or index + 1 >= len(arguments):
            raise Refusal("usage", "options are --limit-bytes, --purpose, --parser and --timeout-seconds, "
                                   "each at most once, before --")
        value = arguments[index + 1]
        allowed = choices[option]
        if allowed is not None and value not in allowed:
            raise Refusal("usage", f"{option} takes one of its documented values")
        options[option] = value
        index += 2
    if index >= len(arguments):
        raise Refusal("usage", "run requires -- followed by the program to start")
    argv = arguments[index + 1:]
    if not argv or not argv[0]:
        raise Refusal("usage", "run requires a non-empty program word after --")
    return options, argv


def prelaunch(arguments: list[str]) -> dict[str, Any]:
    options, argv = parse_run_options(arguments)
    raw_timeout = options.get("--timeout-seconds")
    if raw_timeout is not None and not TIMEOUT_RE.fullmatch(raw_timeout):
        raise Refusal("usage", "--timeout-seconds takes a decimal integer from 1 to 999999999")
    if os.environ.get("ORCHESTRAIL_OUTPUT_CAPTURE", "") not in ("", "on"):
        raise Refusal("disabled", "ORCHESTRAIL_OUTPUT_CAPTURE disables capture; run the command directly")
    if any(GIT_WORD_RE.search(word) for word in argv):
        raise Refusal("git-command-refused", "Git and gh commands keep their native path")
    if any(LOG_STEP_WORD_RE.search(word) for word in argv):
        raise Refusal("log-step-refused", "run-log helpers keep their native path")
    if os.name != "posix":
        raise Refusal("platform-unsupported", "capture requires a POSIX platform")
    raw_limit = options.get("--limit-bytes", str(DEFAULT_LIMIT))
    if not LIMIT_RE.fullmatch(raw_limit):
        raise Refusal("usage", "--limit-bytes takes a decimal integer of 1 to 12 digits")
    limit = int(raw_limit)
    if limit < minimum_limit():
        raise Refusal("limit-too-small", "--limit-bytes is below the minimum printed by limits")
    cwd = os.path.realpath(os.getcwd())
    common = git_read(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not common:
        raise Refusal("not-a-git-repository", "the working directory is not inside a Git repository")
    toplevel = git_read(cwd, "rev-parse", "--show-toplevel")
    head = git_read(cwd, "rev-parse", "--verify", "-q", "HEAD")
    return {"argv": argv, "limit": limit, "purpose": options.get("--purpose", "other"),
            "parser": options.get("--parser", "auto"), "cwd": cwd,
            "timeout": None if raw_timeout is None else int(raw_timeout),
            "git_common_dir": os.path.realpath(common),
            "worktree": os.path.realpath(toplevel) if toplevel else None, "head": head or None}


UNPUBLISHED_DETAILS = {
    "publish-failed": "the artifact could not be published; nothing was kept",
    "internal-error": "an unexpected error stopped the capture after launch; nothing was kept",
}


def settle(process: subprocess.Popen[bytes] | None, states: Mapping[str, StreamState], interrupts: Interrupts,
           deadline: float | None) -> tuple[int | None, bool]:
    """Fallback after an error escaped the drain loop: read and discard both pipes until end of file, then wait.

    Uses plain nonblocking reads polled at WAIT_POLL_SECONDS, never a selector, so it works when the
    selector itself failed. The pipes stay open, so a still-writing child is never ended by a broken
    pipe. The timeout and a second interrupting signal are still enforced by killing the process group.
    Returns the child's return code and whether the timeout fired.
    """
    if process is None:
        return None, False
    pipes: dict[int, str] = {}
    for name, pipe in (("stdout", process.stdout), ("stderr", process.stderr)):
        if pipe is not None and not pipe.closed:
            pipes[pipe.fileno()] = name
    open_fds = set(pipes)
    for fd in open_fds:
        os.set_blocking(fd, False)
    timed_out = False
    while True:
        now = time.monotonic()
        expired = deadline is not None and now >= deadline
        if interrupts.kill_requested or (expired and (open_fds or process.poll() is None)):
            timed_out = expired and not interrupts.kill_requested
            force_finish(process, pipes, open_fds, states, True)
            break
        if not open_fds and process.poll() is not None:
            break
        interrupts.clear_wake()
        progressed = False
        for fd in sorted(open_fds):
            try:
                data = os.read(fd, CHUNK)
            except BlockingIOError:
                continue
            except OSError:
                # A read error is not end of file: stop reading the pipe but leave it undrained.
                open_fds.discard(fd)
                continue
            if not data:
                open_fds.discard(fd)
                states[pipes[fd]].drained = True
                continue
            accept_chunk(states[pipes[fd]], data, True)
            progressed = True
        if not progressed:
            time.sleep(WAIT_POLL_SECONDS if deadline is None
                       else max(0.0, min(WAIT_POLL_SECONDS, deadline - time.monotonic())))
    for pipe in (process.stdout, process.stderr):
        try:
            if pipe is not None:
                pipe.close()
        except OSError:
            pass
    return process.wait(), timed_out


def launch_and_supervise(settings: Mapping[str, Any], states: Mapping[str, StreamState], caller_umask: int,
                         clock: float) -> tuple[dict[str, Any], str | None]:
    """Start the child once and follow it to its end; return its outcome and any failure code."""
    interrupts = Interrupts()
    interrupts.install()
    process: subprocess.Popen[bytes] | None = None
    launch_error: str | None = None
    returncode: int | None = None
    timed_out = False
    failure: str | None = None
    deadline = None if settings["timeout"] is None else clock + settings["timeout"]
    try:
        try:
            process = subprocess.Popen(settings["argv"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, process_group=0, shell=False,
                                       umask=caller_umask)
        except OSError as error:
            launch_error = errno_name(error.errno)
        else:
            interrupts.attach(process)
            supervision = supervise(process, states, interrupts, deadline)
            timed_out = supervision.timed_out
            if supervision.error is not None:
                failure = "internal-error"
            returncode = process.returncode
    except Exception:
        failure = "internal-error"
        returncode, timed_out = settle(process, states, interrupts, deadline)
    finally:
        interrupts.restore()
    interrupted_by = interrupts.first if launch_error is None else None
    command = command_status(launch_error is None, returncode, launch_error, interrupted_by,
                             settings["timeout"] if timed_out else None)
    return command, failure


def capture_status_of(command: Mapping[str, Any], records: Mapping[str, Mapping[str, Any]]) -> str:
    if command["kind"] == "launch-error":
        return "not_started"
    if all(record["drained"] and record["write_error"] is None
           and record["stored_bytes"] == record["observed_bytes"] for record in records.values()):
        return "complete"
    return "partial"


def stream_lines_of(records: Mapping[str, Mapping[str, Any]]) -> dict[str, tuple[Any, Any, Any, bool]]:
    return {name: (records[name]["observed_bytes"], records[name]["stored_bytes"],
                   records[name]["lines"], records[name]["binary"]) for name in STREAMS}


def publish_artifact(settings: Mapping[str, Any], store: int, artifact_id: str, staging: int,
                     files: dict[str, int], command: Mapping[str, Any], records: Mapping[str, Mapping[str, Any]],
                     diagnostics: dict[str, Any], started_at: str, clock: float) -> tuple[bytes, str]:
    """Parse, lay out, write and publish the artifact; return its preview and capture status.

    Any OSError while syncing, writing or renaming the staged files raises PublishFailed.
    """
    status = capture_status_of(command, records)
    found = parse({name: {**records[name], "fd": files[name]} for name in STREAMS},
                  settings["limit"], settings["parser"])
    diagnostics.update(parser=found["parser"], records=found["record_count"], failed=found["failed"],
                       errors=found["errors"], passed=found["passed"], skipped=found["skipped"],
                       long_lines=found["long_lines"])
    stream_lines = stream_lines_of(records)
    label = command["label"]
    budget_header = header_text(artifact_id, label, status, stream_lines, diagnostics, WIDE_NUMBER,
                                "stderr:" + WIDE_NUMBER, True)
    budget = settings["limit"] - len(budget_header) - len(trailer_text(artifact_id, "0" * 64, label, status))
    sources = {name: Source(files[name], records[name]["stored_bytes"], records[name]["binary"])
               for name in STREAMS}
    layout, body, ranges, shown = layout_sources(budget, sources, found["parser"], found["records"],
                                                 found["record_count"])
    truncated = layout == "excerpts" or any(records[name]["binary"] and records[name]["stored_bytes"]
                                            for name in STREAMS)
    next_record = None
    if shown < found["record_count"]:
        first_unshown = found["records"][shown]
        next_record = {"stream": first_unshown.stream, "start": first_unshown.start}
    next_text = "none" if next_record is None else f"{next_record['stream']}:{next_record['start']}"
    manifest = {
        "schema_version": 1, "tool": TOOL, "artifact_id": artifact_id, "purpose": settings["purpose"],
        "argv": settings["argv"], "argv_sha256": hashlib.sha256(canonical(settings["argv"])).hexdigest(),
        "cwd": settings["cwd"], "worktree": settings["worktree"],
        "git_common_dir": settings["git_common_dir"], "head": settings["head"],
        "started_at": started_at, "ended_at": utc_now(),
        "duration_ms": max(0, int((time.monotonic() - clock) * 1000)), "timeout_seconds": settings["timeout"],
        "command_status": command, "capture_status": status, "streams": records,
        "diagnostics": diagnostics,
        "preview": {"limit_bytes": settings["limit"], "layout": layout, "truncated": truncated,
                    "records_shown": shown, "next_record": next_record, "ranges": ranges},
    }
    manifest_bytes = canonical(manifest) + b"\n"
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    preview = (header_text(artifact_id, label, status, stream_lines, diagnostics, str(shown), next_text, truncated)
               + body + trailer_text(artifact_id, digest, label, status))
    try:
        for fd in files.values():
            os.fsync(fd)
        write_new_file(staging, "manifest.json", manifest_bytes)
        write_new_file(staging, "preview.txt", preview)
        close_files(files)
        os.fsync(staging)
        if exists_at(store, artifact_id):
            raise FileExistsError(errno.EEXIST, "artifact name already in use")
        publish(Entry(store, f".tmp-{artifact_id}"), Entry(store, artifact_id))
    except OSError as error:
        raise PublishFailed("the staged artifact could not be published") from error
    return preview, status


def close_files(files: dict[str, int]) -> None:
    descriptors = list(files.values())
    files.clear()
    for fd in descriptors:
        try:
            os.close(fd)
        except OSError:
            pass


def deliver(preview: bytes, exit_code: int) -> int:
    """Print the preview; a delivery failure keeps a nonzero exit and turns zero into 125."""
    try:
        deliver_preview(preview)
    except Exception:
        diagnose("preview-io-error", "the preview could not be written to standard output", True)
        return exit_code or 125
    return exit_code


def report_unpublished(store: int, artifact_id: str, files: dict[str, int], command: Mapping[str, Any],
                       records: Mapping[str, Mapping[str, Any]], diagnostics: Mapping[str, Any], code: str) -> int:
    """Remove this run's staging, then print the unpublished preview with capture status failed.

    The stream and diagnostics lines report what was observed, but an unpublished preview never
    points into stored bytes: no stored bytes remain, so it renders no records (shown=0) and its
    next pointer is always none, whatever the parser found.
    """
    close_files(files)
    remove_staging(store, f".tmp-{artifact_id}", ["stdout", "stderr", "manifest.json", "preview.txt"])
    diagnose(code, UNPUBLISHED_DETAILS[code], True)
    truncated = any(records[name]["observed_bytes"] for name in STREAMS)
    preview = (header_text("unpublished", command["label"], "failed", stream_lines_of(records), diagnostics,
                           "0", "none", truncated)
               + unpublished_trailer(code))
    return deliver(preview, exit_code_for(command, "failed"))


def capture(settings: dict[str, Any], store: int, artifact_id: str, staging: int,
            files: dict[str, int], caller_umask: int) -> int:
    states = {name: StreamState(files[name]) for name in STREAMS}
    started_at = utc_now()
    clock = time.monotonic()
    command, failure = launch_and_supervise(settings, states, caller_umask, clock)
    records = {name: state.record() for name, state in states.items()}
    diagnostics: dict[str, Any] = {
        "parser": None, "selection": "auto" if settings["parser"] == "auto" else "explicit", "records": 0,
        "failed": None, "errors": None, "passed": None, "skipped": None, "long_lines": 0}
    if failure is None:
        try:
            preview, status = publish_artifact(settings, store, artifact_id, staging, files, command, records,
                                               diagnostics, started_at, clock)
        except PublishFailed:
            failure = "publish-failed"
        except Exception:
            failure = "internal-error"
    if failure is not None:
        return report_unpublished(store, artifact_id, files, command, records, diagnostics, failure)
    try:
        store_sync(store)
    except OSError:
        diagnose("store-sync-failed", "the store directory could not be synced after publication", True)
    if status == "partial":
        diagnose("capture-partial", "some output was not stored; the preview reports what was kept", True)
    return deliver(preview, exit_code_for(command, status))


def run(arguments: list[str]) -> int:
    try:
        settings = prelaunch(arguments)
    except Refusal as refusal:
        diagnose(refusal.code, refusal.detail, False)
        return 125
    caller_umask = os.umask(0o077)
    try:
        try:
            store = open_store(settings["git_common_dir"])
        except Refusal as refusal:
            diagnose(refusal.code, refusal.detail, False)
            return 125
        try:
            try:
                artifact_id, staging, files = create_staging(store)
            except Refusal as refusal:
                diagnose(refusal.code, refusal.detail, False)
                return 125
            try:
                return capture(settings, store, artifact_id, staging, files, caller_umask)
            finally:
                for fd in files.values():
                    os.close(fd)
                os.close(staging)
        finally:
            os.close(store)
    finally:
        os.umask(caller_umask)


# ------------------------------------------------------------------ retrieval and verification


ARTIFACT_ID_RE = re.compile(r"[0-9a-f]{32}")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
HEAD_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
BYTE_COUNT_RE = re.compile(r"[0-9]{1,20}")
TIME_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z")
LABEL_PATTERN = (r"exit:[0-9]{1,3}|signal:[A-Z0-9+]+|interrupted:[A-Z0-9+]+|timeout:[0-9]{1,9}s"
                 r"|launch-error:[A-Z0-9]+")
LABEL_RE = re.compile(LABEL_PATTERN)
REFERENCE_RE = re.compile(r"OUTPUT ([0-9a-f]{32}) \| sha256:([0-9a-f]{64}) \| (" + LABEL_PATTERN
                          + r") \| capture:(complete|partial|not_started)")
READ_LOG = "reads.jsonl"
UNNAMED_UNSUPPORTED = (errno.EOPNOTSUPP, errno.EISDIR, errno.EINVAL)
MANIFEST_LIMIT = 16 * 1024 * 1024
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
LOG_FLAGS = os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK
UNSAFE_ENTRY_ERRNOS = (errno.ENOENT, errno.ELOOP, errno.ENOTDIR, errno.ENXIO, errno.EISDIR, errno.EACCES)
MANIFEST_KEYS = ("schema_version", "tool", "artifact_id", "purpose", "argv", "argv_sha256", "cwd", "worktree",
                 "git_common_dir", "head", "started_at", "ended_at", "duration_ms", "timeout_seconds",
                 "command_status", "capture_status", "streams", "diagnostics", "preview")
COMMAND_KEYS = ("started", "kind", "exit_code", "signal", "signal_name", "launch_error", "interrupted_by", "label")
COMMAND_KINDS = ("exit", "signal", "timeout", "interrupted", "launch-error")
STREAM_KEYS = ("observed_bytes", "stored_bytes", "sha256", "lines", "binary", "drained", "write_error")
DIAGNOSTIC_KEYS = ("parser", "selection", "records", "failed", "errors", "passed", "skipped", "long_lines")
PREVIEW_KEYS = ("limit_bytes", "layout", "truncated", "records_shown", "next_record", "ranges")
READER_EXITS = {"artifact-missing": 1, "artifact-corrupt": 1, "artifact-changed": 1, "reference-mismatch": 1,
                "usage": 2, "range-invalid": 2, "reference-malformed": 2, "not-a-git-repository": 2,
                "io-error": 3, "platform-unsupported": 3}
READ_USAGE = ("read takes --artifact ID, --stream stdout or stderr, and --full or --offset B with --length N, "
              "plus optional --manifest-sha256 HEX and --work DIR, each at most once")
VERIFY_USAGE = "verify takes one --reference value and an optional --work DIR"


class ReaderError(Exception):
    """A read or verify failure with its diagnostic code; the exit status follows from the code."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.exit_code = READER_EXITS[code]


def parse_reader_options(arguments: list[str], valued: tuple[str, ...], flags: tuple[str, ...],
                         detail: str) -> dict[str, Any]:
    """Options in any order, each at most once; anything else is usage."""
    options: dict[str, Any] = {}
    index = 0
    while index < len(arguments):
        option = arguments[index]
        if option in flags and option not in options:
            options[option] = True
            index += 1
            continue
        if option not in valued or option in options or index + 1 >= len(arguments):
            raise ReaderError("usage", detail)
        options[option] = arguments[index + 1]
        index += 2
    return options


def read_request(arguments: list[str]) -> dict[str, Any]:
    options = parse_reader_options(
        arguments, ("--artifact", "--stream", "--offset", "--length", "--manifest-sha256", "--work"), ("--full",),
        READ_USAGE)
    full = "--full" in options
    ranged = "--offset" in options and "--length" in options
    if ("--artifact" not in options or options.get("--stream") not in STREAMS or full == ranged
            or ("--offset" in options) != ("--length" in options)):
        raise ReaderError("usage", READ_USAGE)
    offset = length = None
    if ranged:
        if not (BYTE_COUNT_RE.fullmatch(options["--offset"]) and BYTE_COUNT_RE.fullmatch(options["--length"])):
            raise ReaderError("usage", "--offset and --length take decimal integers of 1 to 20 digits")
        offset, length = int(options["--offset"]), int(options["--length"])
        if length < 1:
            raise ReaderError("usage", "--length must be at least 1")
    digest = options.get("--manifest-sha256")
    if digest is not None and not DIGEST_RE.fullmatch(digest):
        raise ReaderError("usage", "--manifest-sha256 takes 64 lowercase hexadecimal characters")
    if not ARTIFACT_ID_RE.fullmatch(options["--artifact"]):
        raise ReaderError("usage", "an artifact identifier is 32 lowercase hexadecimal characters")
    return {"artifact": options["--artifact"], "stream": options["--stream"], "offset": offset, "length": length,
            "digest": digest, "work": options.get("--work")}


def open_reader_store(work: str | None) -> int:
    """Select the store of the repository at work (default the current directory); never create it."""
    if work is None:
        try:
            work = os.getcwd()
        except OSError as error:
            raise ReaderError("io-error", "the working directory cannot be resolved") from error
    common_dir = git_read(work, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not common_dir:
        raise ReaderError("not-a-git-repository", "the selected directory is not inside a Git repository")
    try:
        common = os.open(common_dir, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as error:
        raise ReaderError("io-error", "the Git common directory cannot be opened") from error
    try:
        store = os.open(STORE_NAME, DIRECTORY_FLAGS, dir_fd=common)
    except FileNotFoundError as error:
        raise ReaderError("artifact-missing", "no output artifact is stored in this repository") from error
    except OSError as error:
        raise ReaderError("io-error", "the output store is not a private real directory") from error
    finally:
        os.close(common)
    info = os.fstat(store)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        os.close(store)
        raise ReaderError("io-error", "the output store must be a private directory owned by this user")
    return store


def open_artifact(store: int, artifact_id: str) -> int:
    """Open a published artifact directory; anything but a private real directory is missing."""
    try:
        directory = os.open(artifact_id, DIRECTORY_FLAGS, dir_fd=store)
    except OSError as error:
        if error.errno in UNSAFE_ENTRY_ERRNOS:
            raise ReaderError("artifact-missing", "the artifact is not in the store") from error
        raise ReaderError("io-error", "the artifact directory cannot be opened") from error
    info = os.fstat(directory)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        os.close(directory)
        raise ReaderError("artifact-missing", "the artifact is not a private directory owned by this user")
    return directory


def open_artifact_file(directory: int, name: str) -> int:
    """Open a manifest or stream without following links or blocking; require a private single-link file."""
    try:
        fd = os.open(name, FILE_FLAGS, dir_fd=directory)
    except OSError as error:
        if error.errno in UNSAFE_ENTRY_ERRNOS:
            raise ReaderError("artifact-corrupt", "an artifact file is missing or unsafe") from error
        raise ReaderError("io-error", "an artifact file cannot be opened") from error
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
        os.close(fd)
        raise ReaderError("artifact-corrupt", "an artifact file is not a private regular file with one link")
    return fd


def _unique_pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in items]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate key")
    return dict(items)


def _reject_constant(name: str) -> Any:
    raise ValueError(f"non-finite number {name}")


def decode_manifest(raw: bytes) -> dict[str, Any] | None:
    """The manifest object when raw is exactly its canonical encoding plus LF, otherwise None."""
    try:
        value = json.loads(raw.decode("ascii"), object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)
        if not isinstance(value, dict) or canonical(value) + b"\n" != raw:
            return None
    except (UnicodeDecodeError, ValueError, TypeError, RecursionError):
        return None
    return value


def _count(value: Any, minimum: int = 0) -> bool:
    return type(value) is int and value >= minimum


def _optional_count(value: Any) -> bool:
    return value is None or _count(value)


def _text(value: Any, pattern: re.Pattern[str] | None = None) -> bool:
    return isinstance(value, str) and (pattern is None or pattern.fullmatch(value) is not None)


def _absolute(value: Any) -> bool:
    return isinstance(value, str) and os.path.isabs(value)


def _exact(value: Any, keys: tuple[str, ...]) -> bool:
    return isinstance(value, dict) and set(value) == set(keys)


def _one_of(value: Any, allowed: tuple[Any, ...]) -> bool:
    return isinstance(value, str) and value in allowed


def valid_command(command: Any) -> bool:
    return (_exact(command, COMMAND_KEYS) and type(command["started"]) is bool
            and _one_of(command["kind"], COMMAND_KINDS)
            and (command["exit_code"] is None or (_count(command["exit_code"]) and command["exit_code"] <= 255))
            and (command["signal"] is None or _count(command["signal"], 1))
            and all(command[key] is None or _text(command[key])
                    for key in ("signal_name", "launch_error", "interrupted_by"))
            and _text(command["label"], LABEL_RE))


def valid_stream(record: Any) -> bool:
    return (_exact(record, STREAM_KEYS) and _count(record["observed_bytes"]) and _count(record["stored_bytes"])
            and _text(record["sha256"], DIGEST_RE) and _count(record["lines"])
            and type(record["binary"]) is bool and type(record["drained"]) is bool
            and (record["write_error"] is None or _text(record["write_error"])))


def valid_diagnostics(diagnostics: Any) -> bool:
    return (_exact(diagnostics, DIAGNOSTIC_KEYS)
            and (diagnostics["parser"] is None or _one_of(diagnostics["parser"], PARSERS))
            and _one_of(diagnostics["selection"], ("auto", "explicit")) and _count(diagnostics["records"])
            and all(_optional_count(diagnostics[key]) for key in COUNT_FIELDS)
            and _count(diagnostics["long_lines"]))


def valid_range(item: Any) -> bool:
    return (_exact(item, ("stream", "kind", "start", "end")) and _one_of(item["stream"], STREAMS)
            and _one_of(item["kind"], ("whole", "head", "tail")) and _count(item["start"]) and _count(item["end"]))


def valid_preview(preview: Any) -> bool:
    if not (_exact(preview, PREVIEW_KEYS) and _count(preview["limit_bytes"], 1)
            and _one_of(preview["layout"], ("whole", "excerpts")) and type(preview["truncated"]) is bool
            and _count(preview["records_shown"]) and isinstance(preview["ranges"], list)
            and all(valid_range(item) for item in preview["ranges"])):
        return False
    pointer = preview["next_record"]
    return pointer is None or (_exact(pointer, ("stream", "start")) and _one_of(pointer["stream"], STREAMS)
                               and _count(pointer["start"]))


def valid_manifest(manifest: dict[str, Any], artifact_id: str) -> bool:
    """Manifest schema version 1: exact keys at every level, exact types and literal values."""
    if not _exact(manifest, MANIFEST_KEYS):
        return False
    argv = manifest["argv"]
    streams = manifest["streams"]
    return (type(manifest["schema_version"]) is int and manifest["schema_version"] == 1
            and manifest["tool"] == TOOL and manifest["artifact_id"] == artifact_id
            and _one_of(manifest["purpose"], PURPOSES)
            and isinstance(argv, list) and len(argv) >= 1 and all(isinstance(word, str) for word in argv)
            and _text(manifest["argv_sha256"], DIGEST_RE) and _absolute(manifest["cwd"])
            and (manifest["worktree"] is None or _absolute(manifest["worktree"]))
            and _absolute(manifest["git_common_dir"])
            and (manifest["head"] is None or _text(manifest["head"], HEAD_RE))
            and _text(manifest["started_at"], TIME_RE) and _text(manifest["ended_at"], TIME_RE)
            and _count(manifest["duration_ms"])
            and (manifest["timeout_seconds"] is None or _count(manifest["timeout_seconds"], 1))
            and valid_command(manifest["command_status"])
            and _one_of(manifest["capture_status"], ("complete", "partial", "not_started"))
            and _exact(streams, STREAMS) and all(valid_stream(streams[name]) for name in STREAMS)
            and valid_diagnostics(manifest["diagnostics"]) and valid_preview(manifest["preview"]))


def load_manifest(directory: int, artifact_id: str) -> tuple[dict[str, Any], str]:
    """The strictly valid manifest of an open artifact and the digest of its exact bytes."""
    fd = open_artifact_file(directory, "manifest.json")
    try:
        if os.fstat(fd).st_size > MANIFEST_LIMIT:
            raise ReaderError("artifact-corrupt", "the manifest is larger than any valid manifest")
        parts, size = [], 0
        while size <= MANIFEST_LIMIT:
            piece = os.read(fd, CHUNK)
            if not piece:
                break
            parts.append(piece)
            size += len(piece)
    except OSError as error:
        raise ReaderError("io-error", "the manifest cannot be read") from error
    finally:
        os.close(fd)
    raw = b"".join(parts)
    manifest = None if len(raw) > MANIFEST_LIMIT else decode_manifest(raw)
    if manifest is None or not valid_manifest(manifest, artifact_id):
        raise ReaderError("artifact-corrupt", "the manifest does not match manifest schema version 1")
    return manifest, hashlib.sha256(raw).hexdigest()


def check_stream(directory: int, name: str, record: Mapping[str, Any], response: int | None = None,
                 start: int = 0, end: int = 0) -> None:
    """Hash the whole stored stream in one pass, copying bytes [start, end) to response; compare the manifest."""
    fd = open_artifact_file(directory, name)
    expected = record["stored_bytes"]
    digest = hashlib.sha256()
    position = 0
    try:
        if os.fstat(fd).st_size != expected:
            raise ReaderError("artifact-changed", "a stored stream differs from its manifest")
        while position <= expected:
            chunk = os.read(fd, CHUNK)
            if not chunk:
                break
            digest.update(chunk)
            if response is not None:
                low, high = max(start, position), min(end, position + len(chunk))
                if low < high:
                    try:
                        write_all(response, chunk[low - position:high - position])
                    except OSError as error:  # the store is short of space or failing, not the stored stream
                        raise ReaderError("io-error", "the requested bytes cannot be written to the private "
                                                      "response file") from error
            position += len(chunk)
    except OSError as error:
        raise ReaderError("io-error", "a stored stream cannot be read") from error
    finally:
        os.close(fd)
    if position != expected or digest.hexdigest() != record["sha256"]:
        raise ReaderError("artifact-changed", "a stored stream differs from its manifest")


def create_response(store: int) -> int:
    """A private unnamed temporary file under the store that holds the requested bytes.

    Where the platform and file system support it, the file is opened with O_TMPFILE and never has a
    name, so a reader killed at any point leaves nothing in the store; O_EXCL keeps it from ever being
    linked into the store afterwards. When the unnamed open is refused
    as unsupported (UNNAMED_UNSUPPORTED), the file is created under a random name and unlinked at once;
    a reader killed between those two steps leaves that private file behind. Any other failure is an
    I/O error, as it would be for the named file.
    """
    unnamed = getattr(os, "O_TMPFILE", 0)
    if unnamed:
        try:
            return os.open(".", unnamed | os.O_RDWR | os.O_EXCL, 0o600, dir_fd=store)
        except OSError as error:
            if error.errno not in UNNAMED_UNSUPPORTED:
                raise ReaderError("io-error", "the response file cannot be created in the store") from error
    for _ in range(ID_ATTEMPTS):
        name = f".read-{secrets.token_hex(16)}"
        try:
            fd = os.open(name, NEW_FILE_FLAGS, 0o600, dir_fd=store)
        except FileExistsError:
            continue
        except OSError as error:
            raise ReaderError("io-error", "the response file cannot be created in the store") from error
        try:
            os.unlink(name, dir_fd=store)
        except OSError as error:
            os.close(fd)
            raise ReaderError("io-error", "the response file cannot be made private") from error
        return fd
    raise ReaderError("io-error", "no unused response name was found")


def emit_response(response: int) -> None:
    try:
        os.lseek(response, 0, os.SEEK_SET)
        while chunk := os.read(response, CHUNK):
            write_all(1, chunk)
    except OSError as error:
        raise ReaderError("io-error", "the requested bytes could not be written to standard output") from error


def open_read_log(directory: int) -> int | None:
    """Open or create reads.jsonl; None when the entry is not a private single-link regular file."""
    try:
        fd = os.open(READ_LOG, LOG_FLAGS | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    except FileExistsError:
        fd = os.open(READ_LOG, LOG_FLAGS, dir_fd=directory)
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
        os.close(fd)
        return None
    return fd


def complete_length(fd: int) -> int:
    """The length of the log up to and including its last LF; zero when it holds no complete record."""
    end = os.fstat(fd).st_size
    while end > 0:
        start = max(0, end - CHUNK)
        block = os.pread(fd, end - start, start)
        if len(block) != end - start:
            raise OSError(errno.EIO, "the read log changed while it was locked")
        found = block.rfind(b"\n")
        if found >= 0:
            return start + found + 1
        end = start
    return 0


def record_read(directory: int, record: Mapping[str, Any]) -> bool:
    """Append one read-log record under an exclusive lock after removing an incomplete tail; True on success."""
    data = canonical(record) + b"\n"
    try:
        fd = open_read_log(directory)
    except OSError:
        return False
    if fd is None:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            keep = complete_length(fd)
            if keep != os.fstat(fd).st_size:
                os.ftruncate(fd, keep)
            try:
                written = append_read_record(fd, data)
            except OSError:
                written = -1
            if written != len(data):
                try:
                    os.ftruncate(fd, keep)
                except OSError:
                    pass
                return False
            return True
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        return False
    finally:
        os.close(fd)


def retrieve(request: Mapping[str, Any]) -> int:
    store = open_reader_store(request["work"])
    try:
        directory = open_artifact(store, request["artifact"])
        try:
            manifest, digest = load_manifest(directory, request["artifact"])
            if request["digest"] is not None and request["digest"] != digest:
                raise ReaderError("reference-mismatch", "the manifest digest differs from the requested one")
            record = manifest["streams"][request["stream"]]
            full = request["offset"] is None
            offset, length = (0, record["stored_bytes"]) if full else (request["offset"], request["length"])
            if offset + length > record["stored_bytes"]:
                raise ReaderError("range-invalid", "the range ends after the end of the stored stream")
            response = create_response(store)
            try:
                check_stream(directory, request["stream"], record, response, offset, offset + length)
                emit_response(response)
            finally:
                os.close(response)
            logged = record_read(directory, {
                "at": utc_now(), "bytes": length, "length": None if full else length,
                "mode": "full" if full else "range", "offset": None if full else offset, "schema_version": 1,
                "stream": request["stream"]})
            if not logged:
                diagnose("read-log-failed", "the bytes were printed but the read log could not be appended")
            return 0
        finally:
            os.close(directory)
    finally:
        os.close(store)


def read(arguments: list[str]) -> int:
    previous = os.umask(0o077)
    try:
        request = read_request(arguments)
        if os.name != "posix":
            raise ReaderError("platform-unsupported", "retrieval requires a POSIX platform")
        return retrieve(request)
    except ReaderError as error:
        diagnose(error.code, error.detail)
        return error.exit_code
    except OSError:
        diagnose("io-error", "an unexpected I/O error stopped the read")
        return 3
    finally:
        os.umask(previous)


def check_reference(match: re.Match[str], work: str | None) -> dict[str, Any]:
    """Compare a well-formed reference with its artifact and check both stored streams."""
    artifact_id, digest, label, status = match.groups()
    store = open_reader_store(work)
    try:
        directory = open_artifact(store, artifact_id)
        try:
            manifest, actual = load_manifest(directory, artifact_id)
            if (digest, label, status) != (actual, manifest["command_status"]["label"], manifest["capture_status"]):
                raise ReaderError("reference-mismatch", "the reference differs from the stored artifact")
            for name in STREAMS:
                check_stream(directory, name, manifest["streams"][name])
        finally:
            os.close(directory)
    finally:
        os.close(store)
    return {"artifact_id": artifact_id, "capture_status": status, "command": "verify", "error": None,
            "label": label, "manifest_sha256": digest, "schema_version": 1, "status": "ok"}


def verify(arguments: list[str]) -> int:
    try:
        options = parse_reader_options(arguments, ("--reference", "--work"), (), VERIFY_USAGE)
        if "--reference" not in options:
            raise ReaderError("usage", VERIFY_USAGE)
    except ReaderError as error:
        diagnose(error.code, error.detail)
        return error.exit_code
    match = REFERENCE_RE.fullmatch(options["--reference"])
    try:
        if os.name != "posix":
            raise ReaderError("platform-unsupported", "verification requires a POSIX platform")
        if match is None:
            raise ReaderError("reference-malformed", "the reference does not match the OUTPUT line grammar")
        result, exit_code = check_reference(match, options.get("--work")), 0
    except (ReaderError, OSError) as failure:
        error = failure if isinstance(failure, ReaderError) else ReaderError(
            "io-error", "an unexpected I/O error stopped the verification")
        diagnose(error.code, error.detail)
        result = {"artifact_id": match.group(1) if match else None, "capture_status": None, "command": "verify",
                  "error": error.code, "label": None, "manifest_sha256": None, "schema_version": 1,
                  "status": "error"}
        exit_code = error.exit_code
    try:
        write_all(1, canonical(result) + b"\n")
    except OSError:
        diagnose("io-error", "the verification result could not be written to standard output")
        return 3
    return exit_code


# ------------------------------------------------------------------ limits and entry point


def limits(arguments: list[str]) -> int:
    if arguments:
        diagnose("usage", "limits takes no arguments")
        return 2
    if os.name != "posix":
        diagnose("platform-unsupported", "capture requires a POSIX platform")
        return 3
    result = {"command": "limits", "default_limit_bytes": DEFAULT_LIMIT,
              "minimum_limit_bytes": minimum_limit(), "parsers": list(PARSERS),
              "purposes": list(PURPOSES), "schema_version": 1}
    write_all(1, canonical(result) + b"\n")
    return 0


SUBCOMMANDS = {"run": run, "read": read, "verify": verify, "limits": limits}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in SUBCOMMANDS:
        diagnose("usage", "subcommands are run, read, verify and limits")
        return 2
    return SUBCOMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
