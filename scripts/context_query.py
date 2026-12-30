"""Decide one bounded request for an exact section or a range of captured output.

The module opens no file. The caller supplies a source that answers from present bytes. The
grant and every resolved path are verified before a file is read and again before anything is
returned. A denied request gets the status alone, so it cannot show what exists.

A continuation is stateless. Its cursor binds the caller, the request, the epoch and the whole
file, and each page is checked against live sources. The checksum of a cursor finds damage and
is not a signature. A grant document proves equal bytes and never who wrote them.

The digest of the grant reference already fixes the caller and the role, because a grant names
one of each and a request must match it. The cursor scope repeats both on purpose. A cursor
then stays bound to its caller even if a later form of the grant names several.

Whatever stays uncertain leads to a direct search and the full governing contract.
"""
from __future__ import annotations

import base64
from collections.abc import Callable, Iterable
import hashlib
from pathlib import Path
import re
import sys
from typing import Any, NamedTuple, Protocol

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import usage_telemetry_contract as contract

Json = dict[str, Any]
Observe = Callable[[], tuple[str, str]]
Access = dict[str, str]  # Each requested path with its real path, as one check allowed them

SCHEMA_VERSION = 1
LIMIT_MAXIMUM = 65536
MODES = ("direct", "indexed")
ROOTS = ("root", "work", "task")
STREAMS = ("stdout", "stderr")
CONTENT = "content"
METADATA = ("source_revision", "content_digest", "match_count", "dependencies", "rules")
NEXT_STEPS = ("direct_search", "full_governing_contract")

_REQUEST_FIELDS = {"schema_version", "kind", "project_id", "task_id", "record_id", "revision",
                   "caller", "role", "attempt_id", "epoch", "grant", "source", "query", "limit",
                   "fields", "dependencies", "rules", "cursor"}
_GRANT_FIELDS = {"schema_version", "kind", "grant_id", "revision", "caller", "role", "paths",
                 "outputs", "fields"}
_CURSOR_FIELDS = {"v", "scope", "epoch", "request", "file", "start", "end", "next"}
# The grant already fixes caller and role. The module text tells why both are repeated.
_SCOPE_PARTS = ("caller", "role", "attempt_id", "grant")
_REQUEST_PARTS = ("project_id", "task_id", "source", "query", "limit", "fields", "dependencies",
                  "rules")

_CONTROL = r"\x00-\x1f\x7f"
_FULL_PATH = re.compile(rf"(?:{'|'.join(ROOTS)}):[^{_CONTROL}]*")
_RELATIVE_PATH = re.compile(rf"[^{_CONTROL}]*")
_HEADING = re.compile(rf"#{{1,6}} [^{_CONTROL}]+")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_ARTIFACT = re.compile(r"[0-9a-f]{32}")
_CURSOR = re.compile(r"([A-Za-z0-9_-]+)\.([0-9a-f]{64})")
# The line that the capture helper prints for a published artifact
_OUTPUT = re.compile(
    r"OUTPUT (?P<artifact>[0-9a-f]{32}) \| sha256:(?P<digest>[0-9a-f]{64}) \| "
    r"(?P<outcome>exit:[0-9]{1,3}|signal:[A-Z0-9+]+|interrupted:[A-Z0-9+]+|timeout:[0-9]{1,9}s"
    r"|launch-error:[A-Z0-9]+) \| capture:(?P<capture>complete|partial|not_started)")
_SEPARATOR = " → "


class QuerySource(Protocol):
    """Answer from present bytes on every call. Paths carry their base, as in `root:a.md`."""

    def grant(self, reference: Json) -> bytes | None:
        """Return the bytes of the grant document, or null."""

    def resolve(self, path: str) -> str | None:
        """Return the path after following links, or null when it cannot be verified.

        The answer never tells whether the file exists.
        """

    def read(self, path: str) -> tuple[str, bytes | None]:
        """Return the status found, missing or unavailable, and the bytes of a found file."""

    def sections(self, content: bytes, heading: str) -> list[tuple[int, int]]:
        """Return every zero-based half-open byte range that a heading path matches."""

    def source_revision(self) -> Json:
        """Return an observation. It is metadata and never decides anything."""


class _Denied(Exception):
    """Access is refused or uncertain."""


class _Invalid(Exception):
    """The request cannot be served in this form."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class _Fallback(Exception):
    """The evidence is incomplete, so the caller has to search directly."""

    def __init__(self, reason: str, matches: int | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.matches = matches


class _Section(NamedTuple):
    """A whole file with the byte range of the one section that the request names."""

    content: bytes
    start: int
    end: int


# Input validation

def _require(holds: bool) -> None:
    if not holds:
        raise ValueError("unsupported value")


def _fields(value: Any, expected: set[str]) -> None:
    _require(isinstance(value, dict) and value.keys() == expected)


def _match(value: Any, pattern: re.Pattern[str]) -> None:
    _require(isinstance(value, str) and pattern.fullmatch(value) is not None)


def _text(value: Any) -> None:
    _require(isinstance(value, str) and bool(value.strip())
             and re.search(rf"[{_CONTROL}]", value) is None)


def _whole(value: Any, minimum: int, maximum: int | None = None) -> None:
    _require(type(value) is int and value >= minimum and (maximum is None or value <= maximum))


def _choice(value: Any, choices: Iterable[str]) -> None:
    _require(isinstance(value, str) and value in choices)


def _unique(values: Any, validate: Callable[[Any], None]) -> None:
    _require(isinstance(values, list))
    for value in values:
        validate(value)
    identities = [contract.canonical_bytes(value) for value in values]
    _require(len(set(identities)) == len(identities))


def _heading(value: Any) -> None:
    _require(isinstance(value, str))
    for part in value.split(_SEPARATOR):
        _match(part, _HEADING)


def _reference(value: Any) -> None:
    _fields(value, {"path", "heading", "digest"})
    _match(value["path"], _FULL_PATH)
    if value["heading"] is not None:
        _heading(value["heading"])
    _match(value["digest"], _DIGEST)


def _references(value: Any) -> None:
    """Check an observation of pinned references."""
    _fields(value, {"value", "reason"})
    _require((value["value"] is None) != (value["reason"] is None))
    if value["value"] is None:
        _text(value["reason"])
    else:
        _require(isinstance(value["value"], list))
        for reference in value["value"]:
            _reference(reference)
        places = {(row["path"], row["heading"]) for row in value["value"]}
        _require(len(places) == len(value["value"]))


def _version(value: Any, kind: str) -> None:
    _require(isinstance(value, dict) and value.get("kind") == kind
             and type(value.get("schema_version")) is int)
    if value["schema_version"] != SCHEMA_VERSION:
        raise _Invalid("unsupported_version")


def _validate_source(source: Any, limit: int) -> None:
    _require(isinstance(source, dict))
    if source.get("kind") == "output":
        _fields(source, {"kind", "reference", "stream", "offset", "length"})
        _match(source["reference"], _OUTPUT)
        _choice(source["stream"], STREAMS)
        _whole(source["offset"], 0, contract.MAX_COUNTER)
        _whole(source["length"], 1, limit)
        return
    _fields(source, {"kind", "root", "path", "heading"})
    _require(source["kind"] == "section")
    _choice(source["root"], ROOTS)
    _match(source["path"], _RELATIVE_PATH)
    _heading(source["heading"])


def _validate_request(request: Any) -> None:
    _version(request, "context_query")
    _fields(request, _REQUEST_FIELDS)
    for field in ("project_id", "task_id", "record_id", "caller", "role", "attempt_id"):
        _text(request[field])
    _whole(request["revision"], 1)
    _whole(request["epoch"], 1)
    _whole(request["limit"], 1, LIMIT_MAXIMUM)
    _fields(request["grant"], {"path", "digest"})
    _match(request["grant"]["path"], _FULL_PATH)
    _match(request["grant"]["digest"], _DIGEST)
    _validate_source(request["source"], request["limit"])
    _fields(request["query"], {"mode"})
    _choice(request["query"]["mode"], MODES)
    # A captured range has no metadata of a file, and an omitted field must not go unnoticed.
    offered = () if _is_output(request) else METADATA
    _unique(request["fields"], lambda field: _choice(field, (CONTENT, *offered)))
    _require(CONTENT in request["fields"])
    _references(request["dependencies"])
    _references(request["rules"])
    _require(request["cursor"] is None or isinstance(request["cursor"], str))
    contract.canonical_bytes(request)  # Refuses text that has no UTF-8 form


def _parse_request(request: Any) -> Json | None:
    """Return the decoded cursor of a valid request."""
    try:
        _validate_request(request)
    except ValueError as error:
        raise _Invalid("malformed_input") from error
    if request["cursor"] is None:
        return None
    try:
        return _decode_cursor(request["cursor"])
    except (ValueError, RecursionError) as error:
        raise _Invalid("cursor_malformed") from error


# Cursor

def _decode_cursor(text: str) -> Json:
    match = _CURSOR.fullmatch(text)
    if match is None:
        raise ValueError("unsupported cursor form")
    raw = base64.urlsafe_b64decode(match[1] + "=" * (-len(match[1]) % 4))
    cursor = contract.parse_json(raw)
    _fields(cursor, _CURSOR_FIELDS)
    _require(type(cursor["v"]) is int and cursor["v"] == 1)
    for field in ("scope", "request", "file"):
        _match(cursor[field], _DIGEST)
    _whole(cursor["epoch"], 1)
    for field in ("start", "end", "next"):
        _whole(cursor[field], 0)
    _require(_encode_cursor(cursor) == text)
    return cursor


def _encode_cursor(cursor: Json) -> str:
    raw = contract.canonical_bytes(cursor)
    payload = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    return f"{payload}.{_sha256(raw)}"


def _part_digest(request: Json, parts: tuple[str, ...]) -> str:
    return contract.content_id({part: request[part] for part in parts})


def _compare_cursor(request: Json, cursor: Json) -> None:
    if cursor["epoch"] != request["epoch"]:
        raise _Fallback("epoch_changed")
    if cursor["request"] != _part_digest(request, _REQUEST_PARTS):
        raise _Invalid("cursor_mismatch")


# Access

def _is_output(request: Json) -> bool:
    return request["source"]["kind"] == "output"


def _output(request: Json) -> re.Match[str]:
    match = _OUTPUT.fullmatch(request["source"]["reference"])
    assert match is not None
    return match


def _target(request: Json) -> str:
    return f"{request['source']['root']}:{request['source']['path']}"


def _is_safe(path: str) -> bool:
    return not {"", ".", ".."} & set(path.partition(":")[2].split("/"))


def _parse_grant(raw: bytes) -> Json:
    grant = contract.parse_json(raw)
    _version(grant, "context_grant")
    _fields(grant, _GRANT_FIELDS)
    for field in ("grant_id", "caller", "role"):
        _text(grant[field])
    _whole(grant["revision"], 1)
    _unique(grant["paths"], lambda path: _match(path, _FULL_PATH))
    _require(all(map(_is_safe, grant["paths"])))
    _unique(grant["outputs"], lambda artifact: _match(artifact, _ARTIFACT))
    _unique(grant["fields"], lambda field: _choice(field, (CONTENT, *METADATA)))
    return grant


def _read_grant(request: Json, source: QuerySource) -> Json:
    reference = request["grant"]
    raw = source.grant(dict(reference)) if _is_safe(reference["path"]) else None
    if raw is None or _sha256(raw) != reference["digest"]:
        raise _Denied
    try:
        return _parse_grant(raw)
    except (ValueError, RecursionError, _Invalid) as error:
        raise _Denied from error


def _requested_paths(request: Json) -> list[str]:
    paths = [] if _is_output(request) else [_target(request)]
    for field in ("rules", "dependencies"):
        paths += [reference["path"] for reference in request[field]["value"] or []]
    return list(dict.fromkeys(paths))


def _authorize(request: Json, source: QuerySource) -> Access:
    """Verify the grant and every path. Any doubt denies the whole request."""
    grant = _read_grant(request, source)
    if (any(grant[field] != request[field] for field in ("caller", "role"))
            or not set(request["fields"]) <= set(grant["fields"])
            or _is_output(request) and _output(request)["artifact"] not in grant["outputs"]):
        raise _Denied
    resolved = {}
    for path in _requested_paths(request):
        real = source.resolve(path) if _is_safe(path) else None
        if real is None or real not in grant["paths"]:
            raise _Denied
        resolved[path] = real
    return resolved


def _confirm(request: Json, source: QuerySource, access: Access) -> None:
    if _authorize(request, source) != access:
        raise _Denied


# Sources

class _Files:
    """Read each file once in one pass."""

    def __init__(self, source: QuerySource, access: Access) -> None:
        self.source = source
        self.access = access
        self.answers: dict[str, tuple[str, bytes | None]] = {}

    def read(self, path: str) -> tuple[str, bytes | None]:
        real = self.access[path]
        if real not in self.answers:
            self.answers[real] = self.source.read(real)
        return self.answers[real]

    def digest(self, reference: Json) -> str | None:
        """Return the present digest of a pinned file or section, or null when unknown."""
        status, content = self.read(reference["path"])
        if status != "found" or content is None:
            return None
        if reference["heading"] is None:
            return _sha256(content)
        if not _is_text(content):
            return None
        ranges = self.source.sections(content, reference["heading"])
        return _sha256(content[slice(*ranges[0])]) if len(ranges) == 1 else None


def _is_text(content: bytes) -> bool:
    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return b"\0" not in content


def _check_references(files: _Files, observation: Json, name: str) -> None:
    if observation["value"] is None:
        raise _Fallback(f"{name}_unknown")
    for reference in observation["value"]:
        digest = files.digest(reference)
        if digest is None:
            raise _Fallback(f"{name}_unknown")
        if digest != reference["digest"]:
            raise _Fallback(f"{name}_changed")


def _examine(request: Json, source: QuerySource, access: Access,
             expected: str | None) -> _Section | None:
    """Check all sources in the fixed order and return the section, or null for output."""
    if request["query"]["mode"] == "indexed":
        raise _Fallback("index_unverified")
    files = _Files(source, access)
    content = None
    if not _is_output(request):
        content = _read_target(files, _target(request), expected)
    elif _output(request)["capture"] != "complete":
        raise _Fallback("capture_incomplete")
    _check_references(files, request["rules"], "rules")
    _check_references(files, request["dependencies"], "dependency")
    if content is None:
        return None
    if not _is_text(content):
        raise _Invalid("source_not_utf8")
    ranges = source.sections(content, request["source"]["heading"])
    if len(ranges) != 1:
        raise _Fallback("heading_ambiguous" if ranges else "heading_missing", len(ranges))
    return _Section(content, *ranges[0])


def _read_target(files: _Files, path: str, expected: str | None) -> bytes:
    status, content = files.read(path)
    if status != "found" or content is None:
        raise _Fallback("source_missing" if status == "missing" else "source_unavailable")
    if expected is not None and _sha256(content) != expected:
        raise _Fallback("source_changed")
    return content


# Pages

def _splits(content: bytes, offset: int) -> bool:
    """Tell whether an offset lies inside a character or a CRLF pair."""
    return content[offset] & 0xC0 == 0x80 or content[offset - 1:offset + 1] == b"\r\n"


def _page_start(section: _Section, cursor: Json | None) -> int:
    if cursor is None:
        return section.start
    following = cursor["next"]
    if ((cursor["start"], cursor["end"]) != (section.start, section.end)
            or not section.start < following < section.end
            or _splits(section.content, following)):
        raise _Invalid("cursor_mismatch")
    return following


def _page_end(section: _Section, start: int, limit: int) -> int:
    end = min(start + limit, section.end)
    while start < end < section.end and _splits(section.content, end):
        end -= 1
    if end <= start:
        raise _Invalid("limit_too_small")
    return end


# Results

def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _result(status: str, **values: Any) -> Json:
    return {"schema_version": SCHEMA_VERSION, "kind": "context_query_result", "status": status,
            **values}


def _output_values(request: Json) -> Json:
    """Keep the outcome of a command visible whatever happens to its output."""
    if not _is_output(request):
        return {"errors": []}
    outcome = _output(request)["outcome"]
    return {"outcome": outcome, "errors": [] if outcome == "exit:0" else ["command_failed"]}


def _fallback_result(request: Json, refusal: _Fallback) -> Json:
    values = _output_values(request)
    if refusal.matches is not None and "match_count" in request["fields"]:
        values["match_count"] = refusal.matches
    return _result("fallback", reason=refusal.reason, next=list(NEXT_STEPS),
                   discard_partial=request["cursor"] is not None, **values)


def _output_result(request: Json) -> Json:
    source, output = request["source"], _output(request)
    arguments = ["read", "--artifact", output["artifact"], "--manifest-sha256", output["digest"],
                 "--stream", source["stream"], "--offset", str(source["offset"]),
                 "--length", str(source["length"])]
    return _result("complete", capture=output["capture"], reader_arguments=arguments,
                   cursor=None, transfer=None, **_output_values(request))


def _metadata(request: Json, source: QuerySource, section: _Section) -> Json:
    known: dict[str, Callable[[], Any]] = {
        "source_revision": source.source_revision,
        "content_digest": lambda: _sha256(section.content),
        "match_count": lambda: 1,
        "dependencies": lambda: request["dependencies"],
        "rules": lambda: request["rules"],
    }
    return {field: known[field]() for field in METADATA if field in request["fields"]}


def _page_result(request: Json, section: _Section, path: str, start: int, end: int,
                 metadata: Json, observe: Observe) -> Json:
    request_digest = _part_digest(request, _REQUEST_PARTS)
    content, cursor = section.content[start:end], None
    if end < section.end:
        cursor = _encode_cursor({
            "v": 1, "scope": _part_digest(request, _SCOPE_PARTS), "epoch": request["epoch"],
            "request": request_digest, "file": _sha256(section.content),
            "start": section.start, "end": section.end, "next": end})
    transfer_id, observed_at = observe()
    transfer = {"transfer_id": transfer_id, "role": request["role"],
                "attempt_id": request["attempt_id"], "epoch": request["epoch"], "path": path,
                "start": start, "end": end, "digest": _sha256(content),
                "observed_at": observed_at}
    return _result("complete" if cursor is None else "page", request_digest=request_digest,
                   epoch=request["epoch"], section_start=section.start, section_end=section.end,
                   start=start, end=end, content=content.decode("utf-8"), cursor=cursor,
                   incomplete=cursor is not None, errors=[], transfer=transfer, **metadata)


def _answer(request: Json, source: QuerySource, observe: Observe) -> Json:
    cursor = _parse_request(request)
    access = _authorize(request, source)
    if cursor is not None and cursor["scope"] != _part_digest(request, _SCOPE_PARTS):
        raise _Denied
    start = end = 0
    try:
        if cursor is not None:
            _compare_cursor(request, cursor)
        section = _examine(request, source, access, cursor["file"] if cursor else None)
        if section is not None:
            start = _page_start(section, cursor)
            end = _page_end(section, start, request["limit"])
    except (_Fallback, _Invalid):
        _confirm(request, source, access)  # The reason alone already tells about the source
        raise
    _confirm(request, source, access)
    expected = None if section is None else _sha256(section.content)
    if _examine(request, source, access, expected) != section:
        raise _Fallback("source_changed")
    if section is None:
        return _output_result(request)
    return _page_result(request, section, access[_target(request)], start, end,
                        _metadata(request, source, section), observe)


def query(request: Any, source: QuerySource, observe: Observe) -> Json:
    """Return one record with the status complete, page, fallback, invalid or denied.

    `observe` returns a new transfer ID and the UTC time. It is called only when bytes of a
    section are returned.
    """
    try:
        return _answer(request, source, observe)
    except _Denied:
        return {"status": "denied"}
    except _Invalid as refusal:
        return _result("invalid", reason=refusal.reason)
    except _Fallback as refusal:
        return _fallback_result(request, refusal)
