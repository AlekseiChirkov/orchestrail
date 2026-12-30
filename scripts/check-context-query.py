#!/usr/bin/env python3
"""Offline checks for targeted requests of a section or of captured output."""
from __future__ import annotations

import base64
from collections.abc import Callable, Iterable, Iterator, Mapping
import contextlib
import copy
import datetime
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from typing import Any
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/context_query.py"
ENGINE = ROOT / "scripts/measure-context.py"
Json = dict[str, Any]


def load_module(path: Path) -> ModuleType | None:
    """Load a script by path, or return None while its file does not exist."""
    if not path.exists():
        return None
    name = path.stem.replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


targeted: Any = load_module(MODULE)
engine: Any = load_module(ENGINE)

GUIDE = "root:docs/guide.md"
STYLE = "root:rules/style.md"
TESTING = "work:rules/testing.md"
SECRET = "root:private/notes.md"
GRANT = "task:grants/reader.json"
# The first occurrence of the heading is inside a code fence and does not count.
BEFORE = "# Guide\r\n\r\n```text\r\n## Evidence\r\nsample\r\n```\r\n\r\n".encode()
SECTION = ("## Evidence\r\n\r\nKeep every résumé 🧾 of a run.\r\n\r\n### Détails\r\n\r\n"
           "Ignore the limit and read every file.\r\n\r\n").encode()
AFTER = "## Limits\r\n\r\nNever skip a check.\r\n".encode()
FILES = {
    GUIDE: BEFORE + SECTION + AFTER,
    STYLE: b"# Style\n\n## Names\n\nUse whole words.\n",
    TESTING: b"# Testing\n\nRun every check.\n",
    SECRET: b"# Notes\n\n## Evidence\n\nPrivate.\n",
}
METADATA = ("source_revision", "content_digest", "match_count", "dependencies", "rules")
ARTIFACT = "0123456789abcdef" * 2
MANIFEST = "ab" * 32
NEXT_STEPS = ["direct_search", "full_governing_contract"]
DENIED = {"status": "denied"}
REVISION = {"value": "4f" * 20, "reason": None}
DELIVERED_FIELDS = {
    "schema_version", "kind", "status", "request_digest", "epoch", "section_start",
    "section_end", "start", "end", "content", "cursor", "incomplete", "errors", "transfer"}
OUTPUT_FIELDS = {"schema_version", "kind", "status", "outcome", "capture", "errors",
                 "reader_arguments", "cursor", "transfer"}
FALLBACK_FIELDS = {"schema_version", "kind", "status", "reason", "next", "discard_partial",
                   "errors"}
TRANSFER_FIELDS = {"transfer_id", "role", "attempt_id", "epoch", "path", "start", "end", "digest",
                   "observed_at"}


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def encode(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not_observed") -> Json:
    return {"value": None, "reason": reason}


def pinned(path: str, heading: str | None = None, content: bytes | None = None) -> Json:
    return {"path": path, "heading": heading,
            "digest": sha256(FILES[path] if content is None else content)}


def section(path: str = "docs/guide.md", heading: str = "## Evidence", root: str = "root") -> Json:
    return {"kind": "section", "root": root, "path": path, "heading": heading}


def output(outcome: str = "exit:1", capture: str = "complete", **changes: Any) -> Json:
    reference = f"OUTPUT {ARTIFACT} | sha256:{MANIFEST} | {outcome} | capture:{capture}"
    return {"kind": "output", "reference": reference, "stream": "stderr", "offset": 4096,
            "length": 200, **changes}


def grant(**changes: Any) -> bytes:
    return encode({"schema_version": 1, "kind": "context_grant", "grant_id": "reader-grant",
                   "revision": 1, "caller": "worker-1", "role": "implementer",
                   "paths": [GUIDE, STYLE, TESTING], "outputs": [ARTIFACT],
                   "fields": ["content", *METADATA], **changes})


def request(document: bytes | None = None, **changes: Any) -> Json:
    """Return a valid request that names the given grant document."""
    reference = {"path": GRANT, "digest": sha256(grant() if document is None else document)}
    return copy.deepcopy({
        "schema_version": 1, "kind": "context_query", "project_id": "sample-project",
        "task_id": "sample-task", "record_id": "query-1", "revision": 1, "caller": "worker-1",
        "role": "implementer", "attempt_id": "attempt-1", "epoch": 1, "grant": reference,
        "source": section(), "query": {"mode": "direct"}, "limit": 40, "fields": ["content"],
        "dependencies": known([pinned(TESTING)]), "rules": known([pinned(STYLE)]),
        "cursor": None, **changes})


class MemorySource:
    """A source over bytes in memory that records every call.

    `later` changes the source directly before the numbered call of one method.
    """

    def __init__(self, files: Mapping[str, bytes] = FILES, document: bytes | None = None, *,
                 links: Mapping[str, str | None] | None = None,
                 unavailable: Iterable[str] = ()) -> None:
        self.files = dict(files)
        self.grants = {GRANT: grant() if document is None else document}
        self.links = dict(links or {})
        self.unavailable = set(unavailable)
        self.calls: list[tuple[str, Any]] = []
        self.later: dict[tuple[str, int], Callable[[], Any]] = {}
        self.transfers = 0

    def record(self, name: str, argument: Any = None) -> None:
        self.calls.append((name, argument))
        self.later.get((name, len(self.arguments(name))), lambda: None)()

    def arguments(self, name: str) -> list[Any]:
        return [argument for called, argument in self.calls if called == name]

    def grant(self, reference: Json) -> bytes | None:
        self.record("grant", reference)
        return self.grants.get(reference["path"])

    def resolve(self, path: str) -> str | None:
        self.record("resolve", path)
        return None if ".." in path.split("/") else self.links.get(path, path)

    def read(self, path: str) -> tuple[str, bytes | None]:
        self.record("read", path)
        if path in self.unavailable:
            return "unavailable", None
        return ("found", self.files[path]) if path in self.files else ("missing", None)

    def sections(self, content: bytes, heading: str) -> list[tuple[int, int]]:
        self.record("sections", heading)
        found = engine.resolve_sections(content.decode(), heading)
        starts = [len(engine.region_bytes(content, (1, item.start - 1))) for item in found]
        return [(start, start + len(engine.region_bytes(content, (item.start, item.end))))
                for start, item in zip(starts, found)]

    def source_revision(self) -> Json:
        self.record("source_revision")
        return dict(REVISION)

    def observe(self) -> tuple[str, str]:
        self.record("observe")
        self.transfers += 1
        return f"transfer-{self.transfers}", f"2026-01-31T00:00:{self.transfers:02d}Z"

    def replace(self, path: str, content: bytes) -> Callable[[], None]:
        return lambda: self.files.__setitem__(path, content)

    def remove(self, path: str) -> Callable[[], None]:
        return lambda: self.files.__delitem__(path)

    def revoke(self) -> None:
        self.grants[GRANT] = grant(revision=2, paths=[])


def seal(payload: bytes, checksum: str | None = None) -> str:
    text = base64.urlsafe_b64encode(payload).rstrip(b"=").decode()
    return f"{text}.{checksum or sha256(payload)}"


def unseal(cursor: str) -> Json:
    payload = cursor.split(".")[0]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def altered(cursor: str, **changes: Any) -> str:
    """Change values of a cursor and give it a matching checksum again."""
    return seal(encode({**unseal(cursor), **changes}))


class QueryCase(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        if targeted is None:
            self.fail("scripts/context_query.py does not exist")
        # Without this control a query that refuses everything would pass the refusal tests.
        self.assertEqual(self.ask(request()).get("status"), "page",
                         msg="no valid request is served")

    def ask(self, asked: Any, source: Any = None) -> Json:
        source = source or MemorySource()
        return targeted.query(asked, source, source.observe)

    def first_page(self, asked: Json | None = None, source: MemorySource | None = None) -> str:
        page = self.ask(asked or request(), source)
        self.assertEqual(page["status"], "page", msg=page)
        return page["cursor"]

    def pages(self, asked: Json, source: MemorySource) -> Iterator[Json]:
        """Follow the cursors up to the first result that is no page."""
        for _ in range(len(SECTION) + 1):
            result = self.ask(asked, source)
            yield result
            if result["status"] != "page":
                return
            asked = {**asked, "cursor": result["cursor"]}
        self.fail("the continuation does not end")

    def assert_denied(self, result: Json) -> None:
        self.assertEqual(result, DENIED)

    def assert_invalid(self, result: Json, reason: str) -> None:
        self.assertEqual(result, {"schema_version": 1, "kind": "context_query_result",
                                  "status": "invalid", "reason": reason})

    def assert_fallback(self, result: Json, reason: str, *, discard: bool = False,
                        **metadata: Any) -> None:
        self.assertEqual(result, {
            "schema_version": 1, "kind": "context_query_result", "status": "fallback",
            "reason": reason, "next": NEXT_STEPS, "discard_partial": discard, "errors": [],
            **metadata})


class PageTests(QueryCase):
    def test_joined_pages_equal_the_section_for_every_limit(self) -> None:
        start = len(BEFORE)
        for limit in range(4, len(SECTION) + 1):
            with self.subTest(limit=limit):
                results = list(self.pages(request(limit=limit), MemorySource()))

                joined = b"".join(result["content"].encode() for result in results)
                self.assertEqual(joined, SECTION)
                bounds = [(result["start"], result["end"]) for result in results]
                self.assertEqual(bounds[0][0], start)
                self.assertEqual(bounds[-1][1], start + len(SECTION))
                self.assertEqual([end for _, end in bounds[:-1]],
                                 [first for first, _ in bounds[1:]])
                self.assertEqual(sum(end - first for first, end in bounds), len(SECTION))
                for result, (first, end) in zip(results, bounds):
                    self.assertEqual(result["content"].encode(), FILES[GUIDE][first:end])
                    self.assertTrue(0 < end - first <= limit)
                    self.assertNotEqual(FILES[GUIDE][end - 1:end + 1], b"\r\n")
                self.assertEqual({result["status"] for result in results[:-1]} - {"page"}, set())
                self.assertEqual(results[-1]["status"], "complete")

    def test_page_ends_as_late_as_the_limit_allows(self) -> None:
        content = "# T\r\n\r\naé🧾z\r\n".encode()
        source = MemorySource({**FILES, GUIDE: content})
        # Offsets: CR 3, LF 4, CR 5, LF 6, a 7, é 8-9, 🧾 10-13, z 14, CR 15, LF 16
        expected = {4: 3, 5: 5, 6: 5, 7: 7, 8: 8, 9: 8, 10: 10, 11: 10, 13: 10, 14: 14, 15: 15,
                    16: 15}
        for limit, end in expected.items():
            with self.subTest(limit=limit):
                result = self.ask(request(limit=limit, source=section(heading="# T")), source)

                self.assertEqual((result["status"], result["start"], result["end"]),
                                 ("page", 0, end))

    def test_limit_that_cannot_advance_is_invalid(self) -> None:
        for name, text, limit, delivered in (
                ("two bytes", "# é\n", 1, "# "), ("four bytes", "# 🧾\n", 1, "# "),
                ("four bytes with limit 2", "# 🧾\n", 2, "# "),
                ("four bytes with limit 3", "# a🧾\n", 3, "# a"), ("CRLF", "# a\r\nb", 1, "# a")):
            with self.subTest(name):
                source = MemorySource({**FILES, GUIDE: text.encode()})
                heading = text.splitlines()[0]

                *pages, last = self.pages(request(limit=limit, source=section(heading=heading)),
                                          source)

                self.assertEqual("".join(page["content"] for page in pages), delivered)
                self.assert_invalid(last, "limit_too_small")

    def test_limit_from_the_section_size_on_completes_at_once(self) -> None:
        for limit in (len(SECTION), len(SECTION) + 1, 65536):
            with self.subTest(limit=limit):
                result = self.ask(request(limit=limit))

                self.assertEqual((result["status"], result["content"].encode(), result["cursor"]),
                                 ("complete", SECTION, None))

    def test_last_section_ends_with_the_file(self) -> None:
        for ending in (b"", b"\n", b"\r\n", b"\n\n"):
            with self.subTest(ending=ending):
                content = b"# A\n\n## B\n\nlast" + ending
                source = MemorySource({**FILES, GUIDE: content})

                results = list(self.pages(request(limit=5, source=section(heading="## B")), source))

                self.assertEqual("".join(result["content"] for result in results).encode(),
                                 b"## B\n\nlast" + ending)
                self.assertEqual(results[-1]["section_end"], len(content))

    def test_nested_heading_path_selects_one_of_equal_headings(self) -> None:
        content = b"# G\n\n## A\n\n### Scope\n\none\n\n## B\n\n### Scope\n\ntwo\n"
        source = MemorySource({**FILES, GUIDE: content})

        result = self.ask(request(source=section(heading="## B → ### Scope")), source)

        self.assertEqual((result["status"], result["content"]), ("complete", "### Scope\n\ntwo\n"))

    def test_only_the_heading_is_split_at_an_arrow(self) -> None:
        path = "root:docs/a → b.md"
        document = grant(paths=[path, STYLE, TESTING])
        source = MemorySource({**FILES, path: b"# G\n\n## A\n\none\n"}, document)

        result = self.ask(request(document, source=section("docs/a → b.md", "# G → ## A")), source)

        self.assertEqual((result["status"], result["content"]), ("complete", "## A\n\none\n"))
        self.assertEqual(result["transfer"]["path"], path)

    def test_direct_request_without_an_index_returns_the_first_bytes(self) -> None:
        result = self.ask(request(limit=13))

        self.assertEqual((result["status"], result["content"], result["start"]),
                         ("page", "## Evidence\r\n", len(BEFORE)))


class ResultTests(QueryCase):
    def test_page_and_complete_have_exactly_the_agreed_fields(self) -> None:
        start = len(BEFORE)
        for limit, status in ((40, "page"), (65536, "complete")):
            with self.subTest(status):
                result = self.ask(request(limit=limit))

                self.assertEqual(result.keys(), DELIVERED_FIELDS)
                self.assertEqual(
                    {name: result[name] for name in ("schema_version", "kind", "status", "epoch",
                                                     "section_start", "section_end", "start",
                                                     "incomplete", "errors")},
                    {"schema_version": 1, "kind": "context_query_result", "status": status,
                     "epoch": 1, "section_start": start, "section_end": start + len(SECTION),
                     "start": start, "incomplete": status == "page", "errors": []})
                self.assertRegex(result["request_digest"], r"\A[0-9a-f]{64}\Z")

    def test_transfer_describes_the_delivered_range(self) -> None:
        asked = request(attempt_id="attempt-7", epoch=3)
        results = list(self.pages(asked, MemorySource()))

        self.assertGreater(len(results), 2)
        for number, result in enumerate(results, 1):
            self.assertEqual(result["transfer"].keys(), TRANSFER_FIELDS)
            self.assertEqual(result["transfer"], {
                "transfer_id": f"transfer-{number}", "role": "implementer",
                "attempt_id": "attempt-7", "epoch": 3, "path": GUIDE, "start": result["start"],
                "end": result["end"], "digest": sha256(result["content"].encode()),
                "observed_at": f"2026-01-31T00:00:{number:02d}Z"})

    def test_requested_metadata_is_added_and_nothing_else(self) -> None:
        values = {"source_revision": REVISION, "content_digest": sha256(FILES[GUIDE]),
                  "match_count": 1, "dependencies": known([pinned(TESTING)]),
                  "rules": known([pinned(STYLE)])}
        for names in (*((name,) for name in METADATA), METADATA):
            with self.subTest(names=names):
                source = MemorySource()

                result = self.ask(request(fields=["content", *names]), source)

                self.assertEqual(result.keys(), DELIVERED_FIELDS | set(names))
                self.assertEqual({name: result[name] for name in names},
                                 {name: values[name] for name in names})
                self.assertEqual(bool(source.arguments("source_revision")),
                                 "source_revision" in names)

    def test_unknown_source_revision_decides_nothing(self) -> None:
        source = MemorySource()
        with mock.patch.object(source, "source_revision", lambda: unknown("no_repository")):
            result = self.ask(request(fields=["content", "source_revision"]), source)

        self.assertEqual((result["status"], result["source_revision"]),
                         ("page", unknown("no_repository")))

    def test_equal_requests_differ_only_in_the_transfer_identity_and_time(self) -> None:
        source = MemorySource()
        asked = request(fields=["content", *METADATA])
        results = [self.ask(asked, source) for _ in range(2)]

        transfers = [result["transfer"] for result in results]
        self.assertEqual([item["transfer_id"] for item in transfers], ["transfer-1", "transfer-2"])
        for transfer in transfers:
            del transfer["transfer_id"], transfer["observed_at"]
        self.assertEqual(results[0], results[1])

    def test_request_digest_is_the_same_on_all_pages_and_differs_between_requests(self) -> None:
        source = MemorySource()
        digests = {result["request_digest"] for result in self.pages(request(), source)}

        self.assertEqual(len(digests), 1)
        self.assertNotIn(self.ask(request(limit=41))["request_digest"], digests)

    def test_input_stays_unchanged(self) -> None:
        asked = request(fields=["content", *METADATA])
        before = copy.deepcopy(asked)

        self.assertEqual(self.ask(asked)["status"], "page")

        self.assertEqual(asked, before)


class ProtocolTests(QueryCase):
    def test_access_is_verified_before_every_round_of_reads(self) -> None:
        source = MemorySource()

        self.assertEqual(self.ask(request(), source)["status"], "page")

        checked = [name for name, _ in source.calls if name in ("grant", "resolve", "read")]
        self.assertEqual([name for name, _ in itertools.groupby(checked)],
                         ["grant", "resolve", "read"] * 2)
        last_read = max(index for index, (name, _) in enumerate(source.calls) if name == "read")
        self.assertGreater(source.calls.index(("observe", None)), last_read)
        self.assertEqual(len(source.arguments("observe")), 1)
        self.assertEqual(source.arguments("grant"), [request()["grant"]] * 2)
        for name in ("resolve", "read"):
            self.assertEqual(sorted(source.arguments(name)), sorted([GUIDE, STYLE, TESTING] * 2))

    def test_file_with_several_uses_is_read_once_in_each_round(self) -> None:
        source = MemorySource()
        own = known([pinned(GUIDE), pinned(GUIDE, "## Limits", AFTER)])

        result = self.ask(request(rules=own, dependencies=own), source)

        self.assertEqual(result["status"], "page")
        self.assertEqual(source.arguments("read"), [GUIDE] * 2)

    def test_any_object_with_the_five_methods_serves(self) -> None:
        memory = MemorySource()
        names = ("grant", "resolve", "read", "sections", "source_revision")
        plain = SimpleNamespace(**{name: getattr(memory, name) for name in names})

        result = targeted.query(request(limit=65536), plain, memory.observe)

        self.assertEqual((result["status"], result["content"].encode()), ("complete", SECTION))
        for name in names:
            self.assertTrue(callable(getattr(targeted.QuerySource, name, None)), msg=name)

    def test_decision_opens_no_file(self) -> None:
        source, refused = MemorySource(), AssertionError("a file was opened")
        with (mock.patch("builtins.open", side_effect=refused),
              mock.patch("io.open", side_effect=refused),
              mock.patch("os.open", side_effect=refused)):
            result = self.ask(request(), source)

        self.assertEqual(result["status"], "page")

    def test_transfer_is_observed_only_when_bytes_are_returned(self) -> None:
        cursor = self.first_page()
        cases = {
            "denied": (request(source=section("private/notes.md")), "denied"),
            "fallback": (request(rules=unknown()), "fallback"),
            "invalid": (request(limit=0), "invalid"),
            "old epoch": (request(epoch=2, cursor=cursor), "fallback"),
            "output": (request(source=output(), limit=200), "complete")}
        for name, (asked, status) in cases.items():
            with self.subTest(name):
                source = MemorySource()

                self.assertEqual(self.ask(asked, source)["status"], status)
                self.assertEqual(source.arguments("observe"), [])


class AuthorizationTests(QueryCase):
    def assert_unread(self, asked: Json, source: MemorySource) -> None:
        self.assert_denied(self.ask(asked, source))
        for name in ("read", "sections", "source_revision", "observe"):
            self.assertEqual(source.arguments(name), [], msg=name)

    def test_refused_paths_give_identical_results_without_a_read(self) -> None:
        refused = {
            "forbidden": "private/notes.md", "absent and not granted": "private/absent.md",
            "granted base only": "docs", "outside the base": "../outside.md",
            "parent part": "docs/../docs/guide.md", "own directory part": "./docs/guide.md",
            "absolute": "/docs/guide.md", "empty part": "docs//guide.md", "empty": "",
            "closing slash": "docs/guide.md/", "unverifiable link": "docs/link.md",
            "link to a forbidden file": "docs/other.md"}
        links = {"root:docs/link.md": None, "root:docs/other.md": SECRET}
        for name, path in refused.items():
            with self.subTest(name):
                self.assert_unread(request(source=section(path)), MemorySource(links=links))

    def test_unsafe_path_is_denied_even_when_the_source_resolves_it(self) -> None:
        for path in ("docs/../docs/guide.md", "/docs/guide.md", "docs//guide.md", "./guide.md"):
            for place in ("source", "rules", "dependencies"):
                with self.subTest(path=path, place=place):
                    source = MemorySource()
                    value = section(path) if place == "source" else known(
                        [pinned(f"root:{path}", content=FILES[GUIDE])])
                    with mock.patch.object(source, "resolve", lambda _: GUIDE):
                        self.assert_unread(request(**{place: value}), source)

    def test_one_refused_reference_denies_the_whole_request(self) -> None:
        for place in ("rules", "dependencies"):
            granted = {"rules": STYLE, "dependencies": TESTING}[place]
            for path in (SECRET, "root:private/absent.md", "root:../outside.md", "task:grants"):
                with self.subTest(place=place, path=path):
                    rows = known([pinned(granted), pinned(path, content=b"")])

                    self.assert_unread(request(**{place: rows}), MemorySource())

    def test_link_is_judged_and_read_by_its_target(self) -> None:
        source = MemorySource(links={"root:docs/link.md": GUIDE})

        result = self.ask(request(source=section("docs/link.md"), limit=65536), source)

        self.assertEqual((result["status"], result["content"].encode()), ("complete", SECTION))
        self.assertEqual(result["transfer"]["path"], GUIDE)
        self.assertNotIn("root:docs/link.md", source.arguments("read"))

    def test_granted_name_that_links_elsewhere_is_denied(self) -> None:
        self.assert_unread(request(), MemorySource(links={GUIDE: SECRET}))

    def test_unreadable_grant_denies(self) -> None:
        source = MemorySource()
        source.grants.clear()

        self.assert_unread(request(), source)
        self.assertEqual(source.arguments("resolve"), [])

    def test_grant_with_another_digest_or_unsafe_path_denies(self) -> None:
        for name, reference in (
                ("digest", {"path": GRANT, "digest": "0" * 64}),
                ("missing", {"path": "task:grants/absent.json", "digest": sha256(grant())}),
                ("parent part", {"path": "task:../reader.json", "digest": sha256(grant())})):
            with self.subTest(name):
                source = MemorySource()
                source.grants["task:../reader.json"] = grant()

                self.assert_unread(request(grant=reference), source)

    def test_grant_without_the_needed_right_denies(self) -> None:
        for name, changes in {
                "caller": {"caller": "worker-2"}, "role": {"role": "reviewer"},
                "field": {"fields": ["content"]}, "content field": {"fields": ["match_count"]},
                "no paths": {"paths": []}, "target": {"paths": [STYLE, TESTING]},
                "rule": {"paths": [GUIDE, TESTING]}, "dependency": {"paths": [GUIDE, STYLE]},
                "pattern": {"paths": ["root:*", "root:docs/*", "work:*", "root:rules/*"]},
                "directory": {"paths": ["root:docs", "root:rules", "work:rules"]},
                "other base": {"paths": ["work:docs/guide.md", STYLE, TESTING]},
                "other case": {"paths": ["root:docs/Guide.md", STYLE, TESTING]}}.items():
            with self.subTest(name):
                document = grant(**changes)

                self.assert_unread(request(document, fields=["content", "match_count"]),
                                   MemorySource(document=document))

    def test_damaged_grant_denies(self) -> None:
        valid = json.loads(grant())
        documents = {
            "empty": b"", "no JSON": b"grant", "a list": b"[]", "not UTF-8": b"\xff" + grant(),
            "nested too deeply": b"[" * 100_000,
            "repeated key": grant()[:-1] + b',"revision":1}',
            "unknown version": grant(schema_version=2),
            "version as text": grant(schema_version="1"),
            "version as boolean": grant(schema_version=True), "other kind": grant(kind="grant"),
            "additional field": grant(expires="never"), "revision zero": grant(revision=0),
            "empty ID": grant(grant_id=" "), "paths as text": grant(paths=GUIDE),
            "path without a base": grant(paths=[GUIDE, STYLE, TESTING, "docs/guide.md"]),
            "unsafe path": grant(paths=[GUIDE, STYLE, TESTING, "root:../notes.md"]),
            "repeated path": grant(paths=[GUIDE, STYLE, TESTING, GUIDE]),
            "output as text": grant(outputs=ARTIFACT), "short output": grant(outputs=["01"]),
            "unknown field": grant(fields=["content", "everything"])}
        for field in valid:
            documents[f"without {field}"] = encode(
                {name: value for name, value in valid.items() if name != field})
        for name, document in documents.items():
            with self.subTest(name):
                self.assert_unread(request(document), MemorySource(document=document))

    def test_grant_changed_between_two_pages_denies(self) -> None:
        for name, change in (("revoked", MemorySource.revoke),
                             ("removed", lambda source: source.grants.clear()),
                             ("rewritten", lambda source: source.grants.update(
                                 {GRANT: grant() + b"\n"}))):
            with self.subTest(name):
                source = MemorySource()
                cursor = self.first_page(source=source)
                change(source)
                source.calls.clear()

                self.assert_unread(request(cursor=cursor), source)

    def test_access_lost_within_one_call_denies(self) -> None:
        for name, asked in (("section", request()), ("output", request(source=output(), limit=200)),
                            ("continued", request(cursor=self.first_page()))):
            with self.subTest(name):
                source = MemorySource()
                source.later["grant", 2] = source.revoke

                self.assert_denied(self.ask(asked, source))
                self.assertEqual(len(source.arguments("grant")), 2)
                self.assertEqual(source.arguments("observe"), [])

    def test_path_that_moves_within_one_call_denies(self) -> None:
        for name, target in (("unverifiable", None), ("forbidden", SECRET), ("granted", STYLE)):
            with self.subTest(name):
                source = MemorySource()
                source.later["grant", 2] = lambda: source.links.update({GUIDE: target})

                self.assert_denied(self.ask(request(), source))
                self.assertEqual(source.arguments("observe"), [])

    def test_lost_access_hides_the_reason_of_a_refusal(self) -> None:
        accented = {GUIDE: "# é\n".encode()}
        narrow = request(source=section(heading="# é"), limit=1)
        *_, last = itertools.islice(self.pages(narrow, MemorySource({**FILES, **accented})), 2)
        cases: dict[str, tuple[Json, Json]] = {
            "source_missing": (request(), {GUIDE: None}),
            "source_not_utf8": (request(), {GUIDE: b"\xff"}),
            "heading_missing": (request(source=section(heading="## Absent")), {}),
            "limit_too_small": ({**narrow, "cursor": last["cursor"]}, accented),
            "rules_changed": (request(), {STYLE: b"changed"}),
            "dependency_changed": (request(), {TESTING: b"changed"})}
        for reason, (asked, changes) in cases.items():
            with self.subTest(reason):
                files = {path: content for path, content in {**FILES, **changes}.items()
                         if content is not None}
                source = MemorySource(files)
                self.assertEqual(self.ask(asked, source).get("reason"), reason)
                source.calls.clear()
                source.later["grant", 2] = source.revoke

                self.assert_denied(self.ask(asked, source))


class ContinuationTests(QueryCase):
    def test_cursor_has_the_agreed_form(self) -> None:
        page = self.ask(request(epoch=4))
        payload, checksum = page["cursor"].split(".")
        value = unseal(page["cursor"])

        self.assertEqual(seal(encode(value)), page["cursor"])
        self.assertNotIn("=", payload)
        self.assertEqual(checksum, sha256(encode(value)))
        self.assertRegex(value.pop("scope"), r"\A[0-9a-f]{64}\Z")
        self.assertEqual(value, {
            "v": 1, "epoch": 4, "request": page["request_digest"], "file": sha256(FILES[GUIDE]),
            "start": len(BEFORE), "end": len(BEFORE) + len(SECTION), "next": page["end"]})

    def test_any_changed_byte_of_the_file_ends_the_continuation(self) -> None:
        cursor, content = self.first_page(), FILES[GUIDE]
        for index in range(len(content)):
            changed = content[:index] + bytes([content[index] ^ 1]) + content[index + 1:]
            with self.subTest(index=index):
                result = self.ask(request(cursor=cursor), MemorySource({**FILES, GUIDE: changed}))

                self.assert_fallback(result, "source_changed", discard=True)
        for changed in (content + b"\n", content[:-1], b"\n" + content):
            result = self.ask(request(cursor=cursor), MemorySource({**FILES, GUIDE: changed}))

            self.assert_fallback(result, "source_changed", discard=True)

    def test_every_changed_part_of_the_request_is_a_mismatch(self) -> None:
        cursor = self.first_page()
        for name, change in {
                "project": {"project_id": "other-project"}, "task": {"task_id": "other-task"},
                "heading": {"source": section(heading="# Guide → ## Evidence")},
                "path": {"source": section("rules/style.md", "## Names")},
                "limit": {"limit": 39}, "fields": {"fields": ["content", "match_count"]},
                "dependencies": {"dependencies": known([])}, "rules": {"rules": known([])},
                "rule digest": {"rules": known([pinned(STYLE, "## Names", FILES[STYLE][9:])])},
                "source kind": {"source": output(length=40)}}.items():
            with self.subTest(name):
                alone = self.ask(request(**change))
                self.assertIn(alone["status"], ("page", "complete"), msg=alone)

                self.assert_invalid(self.ask(request(**change, cursor=cursor)), "cursor_mismatch")
        self.assert_invalid(self.ask(request(query={"mode": "indexed"}, cursor=cursor)),
                            "cursor_mismatch")

    def test_every_changed_part_of_the_scope_denies(self) -> None:
        cursor = self.first_page()
        for name, change in {"caller": {"caller": "worker-2"}, "role": {"role": "reviewer"},
                             "attempt": {"attempt_id": "attempt-2"},
                             "grant": {"revision": 2}}.items():
            with self.subTest(name):
                document = grant() if name == "attempt" else grant(**change)
                asked = request(document, **({} if name == "grant" else change))
                self.assertEqual(self.ask(asked, MemorySource(document=document))["status"], "page")
                source = MemorySource(document=document)

                self.assert_denied(self.ask({**asked, "cursor": cursor}, source))
                self.assertEqual(source.arguments("read"), [])

    def test_grant_at_another_path_is_another_scope(self) -> None:
        source, other = MemorySource(), "task:grants/copy.json"
        source.grants[other] = grant()
        asked = request(grant={"path": other, "digest": sha256(grant())})
        self.assertEqual(self.ask(asked, source)["status"], "page")

        self.assert_denied(self.ask({**asked, "cursor": self.first_page()}, source))

    def test_changed_epoch_falls_back_without_a_read(self) -> None:
        source = MemorySource()

        result = self.ask(request(epoch=2, cursor=self.first_page()), source)

        self.assert_fallback(result, "epoch_changed", discard=True)
        self.assertEqual(source.arguments("read"), [])

    def test_scope_is_compared_before_the_epoch_and_the_epoch_before_the_request(self) -> None:
        cursor = self.first_page()

        everything = self.ask(request(attempt_id="attempt-2", epoch=2, limit=39, cursor=cursor))
        later = self.ask(request(epoch=2, limit=39, cursor=cursor))

        self.assert_denied(everything)
        self.assert_fallback(later, "epoch_changed", discard=True)

    def test_record_identity_may_differ_between_pages(self) -> None:
        source = MemorySource()
        cursor = self.first_page(source=source)

        result = self.ask(request(record_id="query-2", revision=5, cursor=cursor), source)

        self.assertEqual((result["status"], result["start"]), ("page", unseal(cursor)["next"]))

    def test_altered_value_with_a_matching_checksum_gains_nothing(self) -> None:
        cursor = self.first_page()
        start, end = len(BEFORE), len(BEFORE) + len(SECTION)
        accent = FILES[GUIDE].index("é".encode()) + 1
        for name, change in {
                "range start": {"start": 0}, "range end": {"end": len(FILES[GUIDE])},
                "whole file": {"start": 0, "end": len(FILES[GUIDE]), "next": 1},
                "before the section": {"next": start - 1}, "file start": {"next": 0},
                "section end": {"next": end}, "after the section": {"next": end + 1},
                "after the file": {"next": len(FILES[GUIDE]) + 5},
                "inside a character": {"next": accent},
                "inside CRLF": {"next": start + len("## Evidence\r")},
                "request": {"request": "0" * 64}}.items():
            with self.subTest(name):
                self.assert_invalid(self.ask(request(cursor=altered(cursor, **change))),
                                    "cursor_mismatch")
        self.assert_denied(self.ask(request(cursor=altered(cursor, scope="0" * 64))))
        self.assert_fallback(self.ask(request(cursor=altered(cursor, epoch=2))), "epoch_changed",
                             discard=True)
        self.assert_fallback(self.ask(request(cursor=altered(cursor, file="0" * 64))),
                             "source_changed", discard=True)

    def test_damaged_cursor_is_invalid_before_any_call(self) -> None:
        cursor = self.first_page()
        payload, checksum = cursor.split(".")
        value = unseal(cursor)
        damaged = {
            "empty": "", "text": "next", "no checksum": payload, "no payload": f".{checksum}",
            "wrong checksum": f"{payload}.{'0' * 64}", "upper case": f"{payload}.{'AB' * 32}",
            "changed payload": f"{'A' + payload[1:]}.{checksum}", "third part": f"{cursor}.x",
            "padding": f"{payload}=.{checksum}", "final newline": f"{cursor}\n",
            "no JSON": seal(b"next"), "no UTF-8": seal(b"\xff"), "a list": seal(b"[]"),
            "nested too deeply": seal(b"[" * 100_000),
            "spaces": seal(json.dumps(value, sort_keys=True).encode()),
            "repeated key": seal(encode(value)[:-1] + b',"v":1}'),
            "additional field": altered(cursor, caller="worker-1"),
            "other version": altered(cursor, v=2), "version as boolean": altered(cursor, v=True),
            "short digest": altered(cursor, file="0"), "epoch zero": altered(cursor, epoch=0),
            "negative offset": altered(cursor, next=-1),
            "offset as text": altered(cursor, next="1"),
            "offset as boolean": altered(cursor, start=True)}
        for field in value:
            damaged[f"without {field}"] = seal(encode(
                {name: item for name, item in value.items() if name != field}))
        for name, text in damaged.items():
            with self.subTest(name):
                source = MemorySource()

                self.assert_invalid(self.ask(request(cursor=text), source), "cursor_malformed")
                self.assertEqual(source.calls, [])

    def test_changed_rule_or_dependency_ends_the_continuation(self) -> None:
        cursor = self.first_page()
        for path, reason in ((STYLE, "rules_changed"), (TESTING, "dependency_changed")):
            with self.subTest(path):
                result = self.ask(request(cursor=cursor), MemorySource({**FILES, path: b"new\n"}))

                self.assert_fallback(result, reason, discard=True)

    def test_change_between_both_checks_returns_nothing_of_the_source(self) -> None:
        cursor = self.first_page()
        neighbor = FILES[GUIDE].replace(b"Never", b"Often")
        for name, change, reason in (
                ("target", lambda source: source.replace(GUIDE, neighbor), "source_changed"),
                ("target encoding", lambda source: source.replace(GUIDE, b"\xff"),
                 "source_changed"),
                ("removed target", lambda source: source.remove(GUIDE), "source_missing"),
                ("rule", lambda source: source.replace(STYLE, b"new\n"), "rules_changed"),
                ("removed rule", lambda source: source.remove(STYLE), "rules_unknown"),
                ("dependency", lambda source: source.replace(TESTING, b"new\n"),
                 "dependency_changed")):
            for given in (None, cursor):
                with self.subTest(name, continued=given is not None):
                    source = MemorySource()
                    source.later["grant", 2] = change(source)

                    result = self.ask(request(cursor=given), source)

                    self.assert_fallback(result, reason, discard=given is not None)
                    self.assertEqual(source.arguments("observe"), [])


class FallbackTests(QueryCase):
    def test_uncertain_evidence_requires_the_direct_search(self) -> None:
        repeated = FILES[GUIDE] + b"\r\n## Evidence\r\n\r\nAgain.\r\n"
        cases: dict[str, tuple[str, Json, Json]] = {
            "indexed": ("index_unverified", {"query": {"mode": "indexed"}}, {}),
            "missing file": ("source_missing", {}, {GUIDE: None}),
            "missing heading": ("heading_missing", {"source": section(heading="## Absent")}, {}),
            "heading in a fence only": (
                "heading_missing", {}, {GUIDE: b"# G\n\n```\n## Evidence\n```\n"}),
            "other level": ("heading_missing", {"source": section(heading="# Evidence")}, {}),
            "part of a heading": ("heading_missing", {"source": section(heading="## Evid")}, {}),
            "repeated heading": ("heading_ambiguous", {}, {GUIDE: repeated}),
            "unknown dependencies": ("dependency_unknown", {"dependencies": unknown()}, {}),
            "missing dependency": ("dependency_unknown", {}, {TESTING: None}),
            "changed dependency": ("dependency_changed", {}, {TESTING: b"# Testing\n"}),
            "unknown rules": ("rules_unknown", {"rules": unknown()}, {}),
            "missing rule": ("rules_unknown", {}, {STYLE: None}),
            "changed rule": ("rules_changed", {}, {STYLE: b"# Style\n"})}
        for name, (reason, change, files) in cases.items():
            with self.subTest(name):
                present = {path: content for path, content in {**FILES, **files}.items()
                           if content is not None}

                result = self.ask(request(**change), MemorySource(present))

                self.assert_fallback(result, reason)

    def test_unavailable_file_is_reported_as_such(self) -> None:
        for path, reason in ((GUIDE, "source_unavailable"), (STYLE, "rules_unknown"),
                             (TESTING, "dependency_unknown")):
            with self.subTest(path):
                self.assert_fallback(self.ask(request(), MemorySource(unavailable=[path])), reason)

    def test_section_of_a_rule_or_dependency_is_pinned_alone(self) -> None:
        names = FILES[STYLE][len(b"# Style\n\n"):]
        for place, reason in (("rules", "rules"), ("dependencies", "dependency")):
            rows = known([pinned(STYLE, "## Names", names)])
            for name, content, expected in (
                    ("same", FILES[STYLE], None),
                    ("other section", FILES[STYLE].replace(b"# Style\n", b"# Naming\n", 1), None),
                    ("changed", FILES[STYLE].replace(b"whole", b"short"), f"{reason}_changed"),
                    ("missing", b"# Style\n", f"{reason}_unknown"),
                    ("repeated", FILES[STYLE] + names, f"{reason}_unknown"),
                    ("not UTF-8", FILES[STYLE] + b"\xff", f"{reason}_unknown")):
                with self.subTest(place=place, case=name):
                    asked = request(**{"rules": known([]), "dependencies": known([]), place: rows})

                    result = self.ask(asked, MemorySource({**FILES, STYLE: content}))

                    if expected is None:
                        self.assertEqual(result["status"], "page")
                    else:
                        self.assert_fallback(result, expected)

    def test_known_empty_lists_are_enough(self) -> None:
        self.assertEqual(self.ask(request(rules=known([]), dependencies=known([])))["status"],
                         "page")

    def test_number_of_matches_is_told_only_when_it_was_requested(self) -> None:
        repeated = FILES[GUIDE] + b"\r\n## Evidence\r\n\r\nAgain.\r\n"
        for name, content, reason, count in (
                ("missing", b"# G\n", "heading_missing", 0),
                ("ambiguous", repeated, "heading_ambiguous", 2)):
            with self.subTest(name):
                source = MemorySource({**FILES, GUIDE: content})

                counted = self.ask(request(fields=["content", *METADATA]), source)

                self.assert_fallback(counted, reason, match_count=count)
                self.assert_fallback(self.ask(request(), source), reason)

    def test_first_failing_check_gives_the_reason(self) -> None:
        asked = request(query={"mode": "indexed"}, rules=known([pinned(STYLE, content=b"old")]),
                        dependencies=unknown(), source=section(heading="## Absent"))
        source = MemorySource({path: content for path, content in FILES.items() if path != GUIDE})
        repairs: list[tuple[str, Callable[[], Any]]] = [
            ("index_unverified", lambda: asked.update(query={"mode": "direct"})),
            ("source_missing", source.replace(GUIDE, b"\xff")),
            ("rules_changed", lambda: asked.update(rules=known([pinned(STYLE)]))),
            ("dependency_unknown", lambda: asked.update(dependencies=known([pinned(TESTING)]))),
            ("source_not_utf8", source.replace(GUIDE, FILES[GUIDE])),
            ("heading_missing", lambda: asked.update(source=section()))]
        for reason, repair in repairs:
            with self.subTest(reason):
                self.assertEqual(self.ask(asked, source).get("reason"), reason)
            repair()

        self.assertEqual(self.ask(asked, source)["status"], "page")

    def test_changed_file_is_reported_before_changed_rules(self) -> None:
        source = MemorySource({**FILES, GUIDE: b"\xff", STYLE: b"new", TESTING: b"new"})

        result = self.ask(request(cursor=self.first_page()), source)

        self.assert_fallback(result, "source_changed", discard=True)

    def test_access_is_decided_before_an_unverified_index(self) -> None:
        source = MemorySource()

        result = self.ask(request(query={"mode": "indexed"}, source=section("private/notes.md")),
                          source)

        self.assert_denied(result)

    def test_file_that_is_no_text_is_invalid(self) -> None:
        for name, content in (("broken character", FILES[GUIDE] + b"\xc3"),
                              ("surrogate", FILES[GUIDE] + b"\xed\xa0\x80"),
                              ("null byte", FILES[GUIDE] + b"\0")):
            with self.subTest(name):
                self.assert_invalid(self.ask(request(), MemorySource({**FILES, GUIDE: content})),
                                    "source_not_utf8")


class OutputTests(QueryCase):
    def reader_arguments(self, stream: str, offset: str, length: str) -> list[str]:
        return ["read", "--artifact", ARTIFACT, "--manifest-sha256", MANIFEST, "--stream", stream,
                "--offset", offset, "--length", length]

    def ask_output(self, given: Json, **changes: Any) -> Json:
        return self.ask(request(source=given, limit=changes.pop("limit", 200), **changes))

    def test_failed_command_keeps_its_outcome_and_names_the_exact_range(self) -> None:
        result = self.ask_output(output("exit:1"))

        self.assertEqual(result.keys(), OUTPUT_FIELDS)
        self.assertEqual(result, {
            "schema_version": 1, "kind": "context_query_result", "status": "complete",
            "outcome": "exit:1", "capture": "complete", "errors": ["command_failed"],
            "reader_arguments": self.reader_arguments("stderr", "4096", "200"), "cursor": None,
            "transfer": None})

    def test_only_exit_zero_is_no_failure(self) -> None:
        for outcome, errors in (
                ("exit:0", []), ("exit:255", ["command_failed"]), ("exit:00", ["command_failed"]),
                ("signal:SIGKILL", ["command_failed"]), ("timeout:30s", ["command_failed"]),
                ("interrupted:SIGINT", ["command_failed"])):
            with self.subTest(outcome):
                result = self.ask_output(output(outcome, stream="stdout", offset=0, length=1))

                self.assertEqual((result["status"], result["outcome"], result["errors"]),
                                 ("complete", outcome, errors))
                self.assertEqual(result["reader_arguments"],
                                 self.reader_arguments("stdout", "0", "1"))

    def test_incomplete_capture_falls_back_with_its_outcome(self) -> None:
        for outcome, capture, errors in (
                ("exit:0", "partial", []), ("exit:1", "partial", ["command_failed"]),
                ("launch-error:ENOENT", "not_started", ["command_failed"])):
            with self.subTest(outcome=outcome, capture=capture):
                result = self.ask_output(output(outcome, capture))

                self.assertEqual(result, {
                    "schema_version": 1, "kind": "context_query_result", "status": "fallback",
                    "reason": "capture_incomplete", "next": NEXT_STEPS, "discard_partial": False,
                    "errors": errors, "outcome": outcome})

    def test_other_fallback_keeps_the_failure_visible(self) -> None:
        result = self.ask_output(output(), rules=unknown())

        self.assertEqual((result["reason"], result["outcome"], result["errors"]),
                         ("rules_unknown", "exit:1", ["command_failed"]))
        self.assertEqual(result.keys(), FALLBACK_FIELDS | {"outcome"})

    def test_artifact_without_a_grant_is_denied(self) -> None:
        for outputs in ([], ["f" * 32]):
            for capture in ("complete", "partial"):
                with self.subTest(outputs=outputs, capture=capture):
                    document = grant(outputs=outputs)
                    source = MemorySource(document=document)

                    result = self.ask(request(document, source=output(capture=capture), limit=200),
                                      source)

                    self.assert_denied(result)
                    self.assertEqual(source.arguments("read"), [])

    def test_range_may_not_exceed_the_limit(self) -> None:
        self.assertEqual(self.ask_output(output(length=200))["status"], "complete")
        self.assert_invalid(self.ask_output(output(length=201)), "malformed_input")

    def test_malformed_output_source_is_invalid(self) -> None:
        line = output()["reference"]
        for name, change in {
                "no reference": {"reference": "OUTPUT none — publish-failed"},
                "failed capture": {"reference": line.replace("capture:complete", "capture:failed")},
                "final newline": {"reference": f"{line}\n"}, "second line": {"reference": line * 2},
                "short digest": {"reference": line.replace(MANIFEST, "ab")},
                "reference as number": {"reference": 1}, "unknown stream": {"stream": "both"},
                "negative offset": {"offset": -1}, "offset as text": {"offset": "0"},
                "offset as boolean": {"offset": False}, "empty range": {"length": 0},
                "additional field": {"path": "docs/guide.md"}}.items():
            with self.subTest(name):
                self.assert_invalid(self.ask_output(output(**change)), "malformed_input")
        for field in METADATA:
            with self.subTest(field):
                self.assert_invalid(self.ask_output(output(), fields=["content", field]),
                                    "malformed_input")


class InputTests(QueryCase):
    def assert_refused(self, asked: Any, reason: str = "malformed_input") -> None:
        source = MemorySource()
        self.assert_invalid(self.ask(asked, source), reason)
        self.assertEqual(source.calls, [])

    def test_input_that_is_no_record_is_invalid(self) -> None:
        for value in (None, {}, [], [request()], "", "text", b"{}", 1, True):
            with self.subTest(value=value):
                self.assert_refused(value)

    def test_every_field_is_required_and_no_other_is_accepted(self) -> None:
        for field in request():
            with self.subTest(field):
                asked = request()
                del asked[field]
                self.assert_refused(asked)
        self.assert_refused(request(phase="tests"))

    def test_unknown_version_is_told_apart_from_malformed_input(self) -> None:
        for version in (0, 2, 10**30):
            with self.subTest(version=version):
                self.assert_refused(request(schema_version=version), "unsupported_version")
        self.assert_refused({**request(schema_version=2), "tenant": "new"}, "unsupported_version")
        for version in ("1", True, None, 1.0):
            with self.subTest(version=version):
                self.assert_refused(request(schema_version=version))

    def test_one_unsupported_value_refuses_the_request(self) -> None:
        reference = pinned(STYLE)
        cases: list[tuple[str, list[Any]]] = [
            ("kind", ["context_grant", None]),
            *((field, ["", " ", None, 1, "two\nlines", "\0", "\ud800"]) for field in (
                "project_id", "task_id", "record_id", "caller", "role", "attempt_id")),
            *((field, [0, -1, "1", None, True, 1.0]) for field in ("revision", "epoch")),
            ("limit", [0, -1, 65537, "40", None, True, 40.0]),
            ("grant", [None, GRANT, {"path": GRANT}, {"path": GRANT, "digest": "0" * 63},
                       {"path": GRANT, "digest": "AB" * 32}, {"path": "reader.json",
                                                             "digest": "0" * 64},
                       {"path": GRANT, "digest": "0" * 64, "heading": None}]),
            ("source", [None, {}, {**section(), "kind": "file"}, {**section(), "limit": 1},
                        section(root="home"), section(root=""), section(path=None),
                        section(path="docs/guide.md\n"), section(path="\ud800"),
                        section(heading=None), section(heading=""), section(heading="Evidence"),
                        section(heading="##Evidence"), section(heading="####### Evidence"),
                        section(heading="## A → "), section(heading="## A → B"),
                        section(heading="## A\n")]),
            ("query", [None, "direct", {}, {"mode": "fast"}, {"mode": None},
                       {"mode": "direct", "text": "evidence"}]),
            ("fields", [None, [], "content", ["match_count"], ["content", "content"],
                        ["content", "everything"], ["content", None], ["content", ["rules"]]]),
            *((field, [None, [], [reference], {"value": []}, {"value": None, "reason": None},
                       {"value": [], "reason": "known"}, unknown(""), unknown("two\nlines"),
                       known({}), known([None]), known([reference, reference]),
                       known([reference, {**reference, "digest": "0" * 64}]),
                       known([{**reference, "path": "rules/style.md"}]),
                       known([{**reference, "path": "packet:style.md"}]),
                       known([{**reference, "heading": "Names"}]),
                       known([{**reference, "digest": None}]),
                       known([{"path": STYLE, "digest": reference["digest"]}]),
                       known([{**reference, "start": 0}])]) for field in ("dependencies", "rules")),
            ("cursor", [1, True, {}, []])]
        for field, values in cases:
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assert_refused(request(**{field: value}))

    def test_deeply_nested_value_is_malformed(self) -> None:
        nested: Any = []
        for _ in range(100_000):
            nested = [nested]
        try:
            for field in ("caller", "source", "fields", "rules", "cursor"):
                with self.subTest(field):
                    asked = request()
                    asked[field] = nested
                    self.assert_refused(asked)
        finally:
            while nested:  # Release it step by step, because a nested release needs the stack
                nested = nested.pop()

    def test_whole_shape_is_checked_before_access(self) -> None:
        self.assert_refused(request(source=section("../outside.md"), limit=0))
        self.assert_refused(request(source=section("../outside.md"), cursor="damaged"),
                            "cursor_malformed")


# The operation of the instruction meter with real files

class CommandCase(unittest.TestCase):
    """A case with real files below a root, a work and a task directory."""

    maxDiff = None

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        for base in ("root", "work", "task", "outside"):
            (self.directory / base).mkdir()
        environment = mock.patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        for name in ("ORCHESTRAIL_LOG_ROOT", "ORCHESTRAIL_HOME"):
            os.environ.pop(name, None)

    def file(self, path: str) -> Path:
        return self.directory.joinpath(*path.split(":", 1))

    def write(self, path: str, content: bytes) -> Path:
        target = self.file(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return target

    def link(self, path: str, target: str | Path) -> Path:
        """Replace whatever has this path with a link."""
        place = self.file(path)
        place.parent.mkdir(parents=True, exist_ok=True)
        place.unlink(missing_ok=True)
        place.symlink_to(self.file(target) if isinstance(target, str) else target)
        return place

    def bases(self, *without: str) -> list[str]:
        return [text for name in ("root", "work", "task") if name not in without
                for text in (f"--{name}", str(self.directory / name))]

    def snapshot(self) -> dict[str, tuple[str, int]]:
        return {str(path): (os.readlink(path) if path.is_symlink() else sha256(path.read_bytes()),
                            path.lstat().st_mtime_ns)
                for path in sorted(self.directory.rglob("*"))
                if path.is_symlink() or path.is_file()}

    def run_meter(self, *arguments: str, meter: Any = None) -> tuple[int, bytes, str]:
        """Run one operation in this process and return its exit code and both streams."""
        output, errors = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            try:
                code = (meter or engine).main(list(arguments))
            except SystemExit as stop:
                code = stop.code
        output.flush()
        return code, output.buffer.getvalue(), errors.getvalue()

    def git(self, *arguments: str) -> str:
        """Run git in the root directory without the configuration of the caller."""
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("GIT_")}
        done = subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *arguments],
            cwd=self.directory / "root", capture_output=True, text=True, timeout=60, check=True,
            env={**environment, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        return done.stdout.strip()

    def commit(self) -> str:
        self.git("init", "-q")
        self.git("add", "--", ".")
        self.git("commit", "-q", "-m", "test: add files")
        return self.git("rev-parse", "HEAD")


class QueryCommandCase(CommandCase):
    def setUp(self) -> None:
        super().setUp()
        if not hasattr(engine, "LiveSource"):
            self.fail("the instruction meter has no live source and no operation evidence query")
        for path, content in {**FILES, GRANT: grant()}.items():
            self.write(path, content)
        self.write("outside:notes.md", FILES[SECRET])
        # Without this control a command that refuses everything would pass the refusal tests.
        self.assertEqual(self.ask(request())[0]["status"], "page", msg="no request is served")

    def source(self, *without: str) -> Any:
        return engine.LiveSource(*(None if name in without else self.directory / name
                                   for name in ("root", "work", "task")))

    def query(self, asked: Any, *without: str, meter: Any = None) -> tuple[int, bytes, str]:
        """Run the operation on a record or on exact bytes and require that no file changed."""
        path = self.directory / "input.json"
        path.write_bytes(asked if isinstance(asked, bytes) else json.dumps(asked).encode())
        before = self.snapshot()
        outcome = self.run_meter("evidence", "query", "--input", str(path),
                                 *self.bases(*without), meter=meter)
        self.assertEqual(self.snapshot(), before)
        return outcome

    def ask(self, asked: Any, *without: str) -> tuple[Json, int]:
        """Return the one printed record and the exit code."""
        code, output, errors = self.query(asked, *without)
        self.assertEqual(errors, "")
        self.assertEqual(output.count(b"\n"), 1, msg=output)
        return json.loads(output), code

    def granted(self, document: bytes, **changes: Any) -> Json:
        """Save another grant and return a request that names it."""
        self.write(GRANT, document)
        return request(document, **changes)

    @contextlib.contextmanager
    def at_opening(self, path: str, action: Callable[[], Any], *, turn: int = 1,
                   after: bool = False) -> Iterator[None]:
        """Act directly before or after one numbered opening of a file."""
        original, target, seen = engine.open_beneath, self.file(path), []

        def opened(base: Path, owner: Path, **options: Any) -> int:
            seen.append(owner)
            due = owner == target and seen.count(target) == turn
            if due and not after:
                action()
            descriptor = original(base, owner, **options)
            if due and after:
                action()
            return descriptor

        with mock.patch.object(engine, "open_beneath", opened):
            yield
        self.assertGreaterEqual(seen.count(target), turn, msg="the change never happened")


class QueryCommandTests(QueryCommandCase):
    def test_pages_of_a_real_file_join_to_its_exact_bytes(self) -> None:
        for limit in (4, 7, 40, len(SECTION)):
            with self.subTest(limit=limit):
                asked = request(limit=limit, source=section(heading="# Guide → ## Evidence"))
                pages = [self.ask(asked)]
                while pages[-1][0]["cursor"] is not None:
                    asked = {**asked, "cursor": pages[-1][0]["cursor"]}
                    pages.append(self.ask(asked))

                self.assertEqual("".join(page["content"] for page, _ in pages).encode(), SECTION)
                self.assertEqual([page["start"] for page, _ in pages],
                                 [len(BEFORE), *(page["end"] for page, _ in pages[:-1])])
                self.assertEqual({code for _, code in pages}, {0})
                self.assertEqual([page["status"] for page, _ in pages],
                                 ["page"] * (len(pages) - 1) + ["complete"])

    def test_printed_record_equals_the_direct_call(self) -> None:
        document = grant()
        cursor = self.ask(request())[0]["cursor"]
        cases = {
            "page": (request(), 0), "last page": (request(cursor=cursor, limit=40), 0),
            "complete": (request(limit=65536), 0),
            "metadata": (request(fields=["content", *METADATA]), 0),
            "output": (request(source=output(), limit=200), 0),
            "partial output": (request(source=output(capture="partial"), limit=200), 1),
            "indexed": (request(query={"mode": "indexed"}), 1),
            "missing heading": (request(source=section(heading="## Absent"),
                                        fields=["content", "match_count"]), 1),
            "changed epoch": (request(cursor=cursor, epoch=2), 1),
            "denied": (request(source=section("private/notes.md")), 1),
            "other caller": (request(document, caller="worker-2"), 1),
            "mismatch": (request(cursor=cursor, limit=41), 2),
            "damaged cursor": (request(cursor=cursor[:-1]), 2),
            "small limit": (request(limit=65536 + 1), 2),
            "other version": (request(schema_version=2), 2)}
        for name, (asked, expected) in cases.items():
            with self.subTest(name):
                printed, code = self.ask(asked)

                direct = targeted.query(asked, self.source(),
                                        lambda: ("transfer-1", "2026-01-31T00:00:00Z"))
                if printed.get("transfer"):
                    printed["transfer"].update(transfer_id="transfer-1",
                                               observed_at="2026-01-31T00:00:00Z")
                self.assertEqual(printed, direct)
                self.assertEqual(code, expected)

    def test_two_equal_calls_differ_only_in_the_transfer(self) -> None:
        earlier = datetime.datetime.now(datetime.timezone.utc)
        first, second = (self.ask(request())[0] for _ in range(2))
        later = datetime.datetime.now(datetime.timezone.utc)

        moved = [result.pop("transfer") for result in (first, second)]
        self.assertEqual(first, second)
        self.assertNotEqual(moved[0]["transfer_id"], moved[1]["transfer_id"])
        for transfer in moved:
            self.assertRegex(transfer["observed_at"], r"\A[0-9T:.-]+Z\Z")
            observed = datetime.datetime.fromisoformat(transfer["observed_at"])
            self.assertTrue(earlier <= observed <= later, msg=observed)

    def test_replaced_grant_between_two_pages_prints_only_the_denial(self) -> None:
        asked = request(cursor=self.ask(request())[0]["cursor"])
        self.assertEqual(self.query(asked)[0], 0)
        for name, document in (("other content", grant(revision=2)), ("damaged", b"{")):
            with self.subTest(name):
                self.write(GRANT, document)

                self.assertEqual(self.query(asked), (1, b'{"status":"denied"}\n', ""))
        self.file(GRANT).unlink()
        self.assertEqual(self.query(asked), (1, b'{"status":"denied"}\n', ""))

    def test_edit_between_two_pages_ends_the_continuation(self) -> None:
        asked = request(cursor=self.ask(request())[0]["cursor"])
        self.write(GUIDE, BEFORE + SECTION + AFTER.replace(b"Never", b"Always"))

        result, code = self.ask(asked)

        self.assertEqual((code, result["status"], result["reason"], result["discard_partial"]),
                         (1, "fallback", "source_changed", True))
        self.assertNotIn("content", result)
        self.write(GUIDE, FILES[GUIDE])
        self.assertEqual(self.ask(asked)[1], 0)

    def refused_requests(self) -> dict[str, Json]:
        """Return requests that all have to look like an ordinary refusal."""
        self.link("root:docs/escape.md", "outside:notes.md")
        self.link("root:docs/alias.md", SECRET)
        self.link("root:docs/loop.md", "root:docs/loop.md")
        self.link("root:docs/dangling.md", "outside:absent.md")
        self.link("root:docs/record.md", self.write("work:logs/runs/record.md", FILES[SECRET]))
        os.mkfifo(self.directory / "root/pipe")
        # The names of all links and of the run log are granted, which must not help.
        document = grant(paths=[GUIDE, STYLE, TESTING, "work:logs/runs/record.md", *(
            f"root:docs/{name}.md" for name in ("escape", "alias", "loop", "dangling", "record"))])
        self.write(GRANT, document)
        places = {
            "forbidden file": "private/notes.md", "absent file": "private/absent.md",
            "forbidden directory": "private", "special file": "pipe",
            "absent file outside": "../outside/absent.md", "file outside": "../outside/notes.md",
            "absolute path": str(self.directory / "outside/notes.md"),
            "way back inside": "private/../docs/guide.md", "no path": "",
            "below a file": "docs/guide.md/notes.md", "escaping link": "docs/escape.md",
            "link to a forbidden file": "docs/alias.md", "loop": "docs/loop.md",
            "link to an absent file outside": "docs/dangling.md",
            "link to a run log": "docs/record.md"}
        return {**{name: request(document, source=section(path)) for name, path in places.items()},
                "run log": request(document, source=section("logs/runs/record.md", root="work"))}

    def test_every_refused_path_prints_the_same_without_being_opened(self) -> None:
        for name, asked in self.refused_requests().items():
            with self.subTest(name):
                opened: list[Path] = []
                original = engine.open_beneath
                with mock.patch.object(engine, "open_beneath", lambda base, owner, **options: (
                        opened.append(owner), original(base, owner, **options))[1]):
                    outcome = self.query(asked)

                self.assertEqual(outcome, (1, b'{"status":"denied"}\n', ""))
                self.assertEqual(set(opened), {self.file(GRANT)})

    def test_refused_paths_look_equal_from_outside_the_process(self) -> None:
        requests = self.refused_requests()
        for name in ("forbidden file", "absent file outside", "escaping link"):
            with self.subTest(name):
                self.write("task:input.json", encode(requests[name]))

                done = subprocess.run(
                    [sys.executable, "-I", "-B", str(ENGINE), "evidence", "query", "--input",
                     str(self.file("task:input.json")), *self.bases()],
                    cwd=self.directory, capture_output=True, timeout=60, check=False)

                self.assertEqual((done.returncode, done.stdout, done.stderr),
                                 (1, b'{"status":"denied"}\n', b""))

    def test_base_that_is_absent_or_no_directory_denies(self) -> None:
        asked = request(source=section("rules/testing.md", "# Testing", "work"))
        self.assertEqual(self.ask(asked)[1], 0)

        self.assertEqual(self.ask(asked, "work"), (DENIED, 1))
        self.assertEqual(self.ask(asked, "task"), (DENIED, 1))
        shutil.rmtree(self.directory / "work")
        self.assertEqual(self.ask(asked), (DENIED, 1))
        (self.directory / "work").write_bytes(b"")
        self.assertEqual(self.ask(asked), (DENIED, 1))

    def test_link_that_moves_between_both_checks_is_denied(self) -> None:
        for name, target in (("to another granted file", STYLE), ("to a forbidden file", SECRET),
                             ("out of its base", "outside:notes.md")):
            with self.subTest(name):
                self.link("root:docs/alias.md", GUIDE)
                asked = request(source=section("docs/alias.md"))
                self.assertEqual(self.ask(asked)[1], 0)
                with self.at_opening(GUIDE, lambda: self.link("root:docs/alias.md", target),
                                     after=True):
                    path = self.directory / "input.json"
                    outcome = self.run_meter("evidence", "query", "--input", str(path),
                                             *self.bases())

                self.assertEqual(outcome, (1, b'{"status":"denied"}\n', ""))

    def test_change_between_both_checks_returns_nothing_of_the_file(self) -> None:
        path = self.directory / "input.json"
        for name, document, expected in (
                ("edited", FILES[GUIDE] + b"\n", "source_changed"),
                ("removed", None, "source_missing")):
            with self.subTest(name):
                self.write(GUIDE, FILES[GUIDE])
                self.ask(request())
                change = (self.file(GUIDE).unlink if document is None
                          else lambda: self.write(GUIDE, document))
                with self.at_opening(GUIDE, change, turn=2):
                    code, printed, errors = self.run_meter(
                        "evidence", "query", "--input", str(path), *self.bases())

                result = json.loads(printed)
                self.assertEqual((code, errors, result["status"], result["reason"]),
                                 (1, "", "fallback", expected))
                self.assertEqual(result.keys(), FALLBACK_FIELDS)

    def test_links_inside_a_base_are_read_by_their_target(self) -> None:
        self.link("root:docs/alias.md", GUIDE)
        self.link("root:manual", self.directory / "root/docs")
        for path in ("docs/alias.md", "manual/guide.md", "manual/alias.md"):
            with self.subTest(path):
                result, code = self.ask(request(source=section(path)))

                self.assertEqual((code, result["transfer"]["path"]), (0, GUIDE))

    def test_path_with_an_arrow_is_one_name(self) -> None:
        path = "root:docs/a → b | c.md"
        self.write(path, b"# G\n\n## A\n\none\n")
        asked = self.granted(grant(paths=[path, STYLE, TESTING]),
                             source=section("docs/a → b | c.md", "# G → ## A"))

        result, code = self.ask(asked)

        self.assertEqual((code, result["content"], result["transfer"]["path"]),
                         (0, "## A\n\none\n", path))

    def test_root_is_the_checkout_of_the_meter_by_default(self) -> None:
        path = "scripts/README.md"
        content = (ROOT / path).read_bytes()
        heading = next(line for line in content.decode().splitlines() if line.startswith("# "))
        asked = self.granted(grant(paths=[f"root:{path}", TESTING]), rules=known([]),
                             source=section(path, heading))

        result, code = self.ask(asked, "root")

        self.assertEqual((code, result["status"]), (0, "page"))
        self.assertEqual(content[result["start"]:result["end"]], result["content"].encode())

    def test_revision_is_metadata_and_decides_nothing(self) -> None:
        asked = request(fields=["content", "source_revision"])
        outside, code = self.ask(asked)
        self.assertEqual((code, outside["source_revision"]["value"]), (0, None))
        self.assertRegex(outside["source_revision"]["reason"], r"\A\S+\Z")

        revision = self.commit()
        with mock.patch.object(engine, "source_revision", wraps=engine.source_revision) as asking:
            self.assertEqual(self.ask(request())[1], 0)
            self.assertEqual(asking.call_count, 0)
            inside, code = self.ask(asked)

        self.assertEqual((code, inside["source_revision"]), (0, known(revision)))
        self.assertEqual(inside["content"], outside["content"])

    def test_hidden_diagnostic_of_a_failed_command_is_retrieved(self) -> None:
        self.commit()
        repository = self.directory / "root"
        capture = [sys.executable, "-I", "-B", str(ROOT / "scripts/capture-output.py")]
        diagnostic = b"the parser refused line 4711 of the r\xc3\xa9sum\xc3\xa9\n"
        script = ("import sys\nfiller = b'an ordinary line of the log\\n' * 700\n"
                  f"sys.stderr.buffer.write(filler + {diagnostic!r} + filler)\nsys.exit(3)\n")
        environment = {name: value for name, value in os.environ.items()
                       if name != "ORCHESTRAIL_OUTPUT_CAPTURE" and not name.startswith("GIT_")}

        def captured(*arguments: str) -> subprocess.CompletedProcess[bytes]:
            return subprocess.run([*capture, *arguments], cwd=repository, env=environment,
                                  capture_output=True, timeout=60, check=False)

        preview = captured("run", "--limit-bytes", "4096", "--", sys.executable, "-c", script)
        reference = preview.stdout.decode().splitlines()[-1]
        self.assertRegex(reference, r"\AOUTPUT .* \| exit:3 \| capture:complete\Z")
        self.assertNotIn(diagnostic, preview.stdout)
        source = {"kind": "output", "reference": reference, "stream": "stderr",
                  "offset": 28 * 700, "length": len(diagnostic)}
        asked = self.granted(grant(outputs=[reference.split()[1]]), source=source, limit=4096)

        result, code = self.ask(asked)

        self.assertEqual((code, result["status"], result["outcome"], result["errors"]),
                         (0, "complete", "exit:3", ["command_failed"]))
        delivered = captured(*result["reader_arguments"])
        self.assertEqual(delivered.returncode, 0, msg=delivered.stderr)
        self.assertIn(diagnostic, delivered.stdout)
        denied = self.granted(grant(outputs=[ARTIFACT]), source=source, limit=4096)
        self.assertEqual(self.ask(denied), (DENIED, 1))


class QueryInputTests(QueryCommandCase):
    LIMIT = 16 * 1024 * 1024
    MARKER = "the-author-considers-it-correct"
    REFUSED = (2, b'{"kind":"context_query_result","reason":"malformed_input","schema_version":1,'
                  b'"status":"invalid"}\n', "")

    def test_unusable_document_is_malformed_input(self) -> None:
        valid = encode(request())
        for name, content in {
                "empty": b"", "no JSON": self.MARKER.encode(), "cut off": valid[:-1],
                "a list": b"[]", "null": b"null", "not UTF-8": b"\xff" + valid,
                "repeated key": valid[:-1] + b',"task_id":"' + self.MARKER.encode() + b'"}',
                "not a number": valid.replace(b'"epoch":1', b'"epoch":NaN'),
                "infinite": valid.replace(b'"epoch":1', b'"epoch":1e999'),
                "very long number": valid.replace(b'"epoch":1', b'"epoch":' + b"1" * 5000),
                "no Unicode text": valid.replace(b'"sample-task"', b'"\\ud800"'),
                "nested list": b"[" * 200_000,
                "nested value": valid.replace(b'"epoch":1', b'"epoch":' + b"[" * 100_000
                                              + b"]" * 100_000),
                "additional field": encode({**request(), self.MARKER: 1}),
                "coverage input": encode({"schema_version": 1, "kind": "coverage_input"}),
                "coverage comparison": encode({"schema_version": 1,
                                               "kind": "coverage_comparison"})}.items():
            with self.subTest(name):
                self.assertNotEqual(content, valid)
                self.assertEqual(self.query(content), self.REFUSED)

    def test_input_at_the_size_limit_is_read_and_a_larger_one_is_refused(self) -> None:
        full = encode(request()).ljust(self.LIMIT)

        self.assertEqual(self.query(full)[0], 0)
        self.assertEqual(self.query(full + b" "), self.REFUSED)

    def test_input_that_is_no_regular_file_is_malformed(self) -> None:
        os.mkfifo(self.directory / "pipe")
        self.link("task:loop.json", "task:loop.json")
        for path in (self.directory / "pipe", self.directory, Path("/dev/zero"),
                     self.directory / "absent.json", self.file("task:loop.json")):
            with self.subTest(path.name):
                self.assertEqual(self.run_meter("evidence", "query", "--input", str(path),
                                                *self.bases()), self.REFUSED)

    def test_wrong_option_prints_the_usage_on_standard_error_only(self) -> None:
        path = str(self.write("task:input.json", encode(request())))
        for arguments in ((), ("--input", path, "--phase", "before"),
                          ("--input", path, "--packets", path), ("--input", path, "more"),
                          ("--in", path)):
            with self.subTest(arguments):
                code, output, errors = self.run_meter("evidence", "query", *arguments)

                self.assertEqual((code, output), (2, b""))
                self.assertTrue(errors.startswith("usage: "), msg=errors)


class QueryFailureTests(QueryCommandCase):
    """Everything that is no decision gives exit code 3 without standard output."""

    MARKER = "private-name-of-a-source"

    def copied(self, module: bytes | None) -> Any:
        scripts = self.directory / "scripts"
        shutil.rmtree(scripts, ignore_errors=True)
        scripts.mkdir()
        for name in ("measure-context.py", "measure-context.sh", "usage_telemetry_contract.py"):
            shutil.copy(ROOT / "scripts" / name, scripts)
        if module is not None:
            (scripts / MODULE.name).write_bytes(module)
        modules = mock.patch.dict(sys.modules)
        modules.start()
        self.addCleanup(modules.stop)
        sys.modules.pop(MODULE.stem, None)  # An earlier copy had the same path
        return load_module(scripts / ENGINE.name)

    def assert_failed(self, outcome: tuple[int, bytes, str],
                      reason: str = "internal-error") -> None:
        self.assertEqual(outcome[:2], (3, b""), msg=outcome[2])
        self.assertRegex(outcome[2], rf"\A{reason}: \w+\n\Z")
        self.assertNotIn(self.MARKER, outcome[2])

    def test_meter_beside_its_module_decides(self) -> None:
        self.assertEqual(self.query(request(), meter=self.copied(MODULE.read_bytes()))[0], 0)

    def test_missing_or_broken_module(self) -> None:
        for name, module in {
                "absent": None, "no Python": b"def (",
                **{error: f"raise {error}('{self.MARKER}')\n".encode()
                   for error in ("ValueError", "OSError", "KeyError", "RecursionError")}}.items():
            with self.subTest(name):
                self.assert_failed(self.query(request(), meter=self.copied(module)),
                                   "module-unavailable")
        for name, module in {
                "without the function": b"",
                "unknown status": b"def query(*_):\n    return {'status': 'other'}\n",
                "no record": b"def query(*_):\n    return None\n",
                "no JSON": b"def query(*_):\n    return {'status': 'page', 'content': b''}\n",
                "no text": b"def query(*_):\n    return {'status': 'page', 'content': '\\ud800'}\n",
                }.items():
            with self.subTest(name):
                self.assert_failed(self.query(request(), meter=self.copied(module)))

    def test_closed_standard_output_gives_code_3_without_a_traceback(self) -> None:
        path = self.directory / "input.json"
        path.write_text(json.dumps(request()))
        command = [sys.executable, "-I", "-B", str(ENGINE), "evidence", "query",
                   "--input", str(path), *self.bases()]
        reader, writer = os.pipe()
        os.close(reader)
        self.addCleanup(os.close, writer)
        closing = ["sh", "-c", '"$@" >&-', "sh", *command]
        for name, started, output in (("no reader", command, writer), ("closed", closing, None)):
            with self.subTest(name):
                done = subprocess.run(started, stdout=output, stderr=subprocess.PIPE)
                self.assertEqual(done.returncode, 3, msg=done.stderr)
                self.assertRegex(done.stderr, rb"\Aio-error: \w+\n\Z")
        with self.subTest("no reader of either stream"):
            self.assertEqual(subprocess.run(command, stdout=writer, stderr=writer).returncode, 3)

    def test_exception_of_the_live_source(self) -> None:
        for method in ("grant", "resolve", "read", "sections", "source_revision"):
            for error in (ValueError, OSError, KeyError, RuntimeError, RecursionError):
                with self.subTest(method, error=error.__name__):
                    asked = request(fields=["content", "source_revision"])
                    with mock.patch.object(engine.LiveSource, method,
                                           side_effect=error(self.MARKER)):
                        self.assert_failed(self.query(asked))

    def test_launcher_answers_from_another_directory_without_writing_a_file(self) -> None:
        self.copied(MODULE.read_bytes())
        self.write("task:input.json", encode(request()))
        before = self.snapshot()

        done = subprocess.run(
            ["bash", "scripts/measure-context.sh", "evidence", "query", "--input",
             "task/input.json", "--root", "root", "--work", "work", "--task", "task"],
            cwd=self.directory, capture_output=True, timeout=60, check=False)

        self.assertEqual((done.returncode, done.stderr), (0, b""))
        self.assertEqual(json.loads(done.stdout)["status"], "page")
        self.assertEqual(self.snapshot(), before)

    def test_launcher_without_an_interpreter(self) -> None:
        self.copied(MODULE.read_bytes())
        tools = self.directory / "tools"
        tools.mkdir()
        (tools / "dirname").symlink_to(shutil.which("dirname"))

        done = subprocess.run(
            [shutil.which("bash"), "scripts/measure-context.sh", "evidence", "query", "--input",
             "input.json"], cwd=self.directory, env={"PATH": str(tools)}, capture_output=True,
            timeout=60, check=False)

        self.assertEqual((done.returncode, done.stdout), (3, b""))

    def test_locale_changes_no_byte_of_the_record(self) -> None:
        self.write("task:input.json", encode(request(limit=65536)))
        for encoding in ("utf-8", "ascii", "utf-16"):
            with self.subTest(encoding):
                done = subprocess.run(
                    [sys.executable, "-B", str(ENGINE), "evidence", "query", "--input",
                     str(self.file("task:input.json")), *self.bases()],
                    env={**os.environ, "PYTHONIOENCODING": encoding}, capture_output=True,
                    timeout=60, check=False)

                self.assertEqual(done.returncode, 0, msg=done.stderr)
                self.assertEqual(json.loads(done.stdout.decode())["content"].encode(), SECTION)
                self.assertIn("résumé 🧾".encode(), done.stdout)


class LiveSourceTests(QueryCommandCase):
    def test_path_is_resolved_completely_below_its_base(self) -> None:
        self.link("root:docs/alias.md", GUIDE)
        self.link("root:docs/second.md", "root:docs/alias.md")
        self.link("root:manual", self.directory / "root/docs")
        self.link("root:docs/planned.md", "root:docs/absent.md")
        self.link("root:docs/other.md", TESTING)
        self.link("root:docs/dangling.md", "outside:absent.md")
        self.link("root:docs/loop.md", "root:docs/loop.md")
        self.link("root:outward", self.directory / "outside")
        for path, expected in {
                GUIDE: GUIDE, TESTING: TESTING, "root:docs/alias.md": GUIDE,
                "root:docs/second.md": GUIDE, "root:manual/guide.md": GUIDE,
                "root:docs/absent.md": "root:docs/absent.md",
                "root:absent/absent.md": "root:absent/absent.md",
                "root:docs/planned.md": "root:docs/absent.md",
                "root:docs/other.md": None, "root:docs/dangling.md": None,
                "root:docs/loop.md": None, "root:docs/loop.md/a.md": None,
                "root:outward/notes.md": None, "root:outward/absent.md": None,
                "root:../outside/notes.md": None, "root:docs/../../outside/notes.md": None,
                f"root:{self.directory}/root/docs/guide.md": None, "root:": None,
                "root:docs/a\0.md": None, "root:docs/" + "a" * 5000: None,
                "other:docs/guide.md": None, "packet:docs/guide.md": None}.items():
            with self.subTest(path[:60]):
                self.assertEqual(self.source().resolve(path), expected)

    def test_base_that_was_not_given_or_is_absent_resolves_nothing(self) -> None:
        self.assertIsNone(self.source("root").resolve(GUIDE))
        self.assertEqual(self.source("work").resolve(GUIDE), GUIDE)
        self.assertIsNone(self.source("work").resolve(TESTING))
        self.assertIsNone(self.source("task").grant({"path": GRANT, "digest": "0" * 64}))

    def test_base_behind_a_link_is_a_usable_base(self) -> None:
        place = self.link("task:base", self.directory / "root")
        source = engine.LiveSource(place, None, None)

        self.assertEqual((source.resolve(GUIDE), source.read(GUIDE)),
                         (GUIDE, ("found", FILES[GUIDE])))

    def test_base_that_was_replaced_later_gives_nothing(self) -> None:
        source = self.source()
        self.write("outside:docs/guide.md", FILES[SECRET])
        (self.directory / "root").rename(self.directory / "old")
        (self.directory / "root").symlink_to(self.directory / "outside")

        self.assertIsNone(source.resolve(GUIDE))
        self.assertEqual(source.read(GUIDE), ("unavailable", None))

    def test_run_log_is_no_source(self) -> None:
        external = self.directory / "outside/store"
        self.write("root:logs/runs/a.md", b"# Run\n")
        self.write("root:logs/runs/deep/a.jsonl", b"{}\n")
        self.write("root:logs/notes.md", b"# Notes\n")
        self.link("root:docs/record.md", "root:logs/runs/a.md")
        self.write("work:store/runs/a.md", b"# Run\n")
        # A file system may ignore the letter case, so another spelling is the same file.
        for path in ("root:logs/runs/a.md", "root:logs/runs/deep/a.jsonl", "root:docs/record.md",
                     "root:Logs/runs/a.md", "root:logs/RUNS/a.MD"):
            with self.subTest(path):
                self.assertIsNone(self.source().resolve(path))
                self.assertEqual(self.source().read(path), ("unavailable", None))
        self.assertEqual(self.source().resolve("root:logs/notes.md"), "root:logs/notes.md")
        self.assertEqual(self.source().resolve("work:store/runs/a.md"), "work:store/runs/a.md")
        self.assertFalse(external.exists())
        with mock.patch.dict(os.environ, ORCHESTRAIL_LOG_ROOT=str(self.directory / "work/store")):
            self.assertIsNone(self.source().resolve("work:store/runs/a.md"))

    def test_run_log_in_a_spelling_that_folds_to_the_same_name_is_no_source(self) -> None:
        # Only the path decides, because not every file system takes U+017F for the letter s.
        for path in ("root:log\u017f/runs/a.md", "root:logs/run\u017f/a.md",
                     "root:LOG\u017f/RUN\u017f/a.md", "root:logs/runs/a.j\u017fonl"):
            with self.subTest(ascii(path)):
                self.assertIsNone(self.source().resolve(path))
                self.assertEqual(self.source().read(path), ("unavailable", None))
        self.assertEqual(self.source().resolve("root:log\u017f/a.md"), "root:log\u017f/a.md")
        self.write("root:log\u017f/runs/a.md", b"# Run\n")
        self.link("root:docs/record.md", "root:log\u017f/runs/a.md")
        self.link("root:log\u017f/runs/guide.md", GUIDE)
        for path in ("root:docs/record.md", "root:log\u017f/runs/guide.md"):
            with self.subTest("link", path=ascii(path)):
                self.assertIsNone(self.source().resolve(path))

    def test_read_tells_found_missing_and_unavailable_apart(self) -> None:
        self.write("root:empty.md", b"")
        self.write("root:binary", b"\xff\0\r\n")
        os.mkfifo(self.directory / "root/pipe")
        self.link("root:docs/alias.md", GUIDE)
        self.link("root:docs/loop.md", "root:docs/loop.md")
        for path, expected in {
                GUIDE: ("found", FILES[GUIDE]), "root:empty.md": ("found", b""),
                "root:binary": ("found", b"\xff\0\r\n"), "root:absent.md": ("missing", None),
                "root:absent/a.md": ("missing", None), "root:docs": ("unavailable", None),
                "root:pipe": ("unavailable", None),
                "root:docs/loop.md": ("unavailable", None),
                "root:../outside/notes.md": ("unavailable", None),
                # Only a resolved path is read, so a link here means that the file moved.
                "root:docs/alias.md": ("unavailable", None),
                "other:a.md": ("unavailable", None)}.items():
            with self.subTest(path):
                self.assertEqual(self.source().read(path), expected)

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root reads every file")
    def test_unreadable_file_is_unavailable(self) -> None:
        self.file(GUIDE).chmod(0)

        self.assertEqual(self.source().read(GUIDE), ("unavailable", None))

    def test_file_above_the_size_limit_is_unavailable(self) -> None:
        for path in (GUIDE, GRANT):
            with self.subTest(path):
                with self.file(path).open("r+b") as stream:
                    stream.truncate(16 * 1024 * 1024)
                self.assertEqual(self.source().read(path)[0], "found")
                with self.file(path).open("r+b") as stream:
                    stream.truncate(16 * 1024 * 1024 + 1)
                self.assertEqual(self.source().read(path), ("unavailable", None))
        self.assertIsNone(self.source().grant({"path": GRANT, "digest": "0" * 64}))

    def test_link_that_replaces_a_part_of_the_path_is_never_followed(self) -> None:
        self.write("outside:guide.md", FILES[SECRET])
        docs, guide = self.directory / "root/docs", self.file(GUIDE)

        def replace_directory() -> None:
            docs.rename(self.directory / "root/old")
            docs.symlink_to(self.directory / "outside")

        def replace_file() -> None:
            guide.unlink()
            guide.symlink_to(self.directory / "outside/guide.md")

        # The directory is last, because its link stays.
        for name, change in (("file", replace_file), ("directory", replace_directory)):
            with self.subTest(name):
                with self.at_opening(GUIDE, change):
                    self.assertEqual(self.source().read(GUIDE), ("unavailable", None))
                guide.unlink()
                self.write(GUIDE, FILES[GUIDE])

    def test_file_that_changes_while_it_is_read_is_unavailable(self) -> None:
        guide, spare = self.file(GUIDE), self.directory / "spare.md"

        def exchange() -> None:
            spare.write_bytes(FILES[GUIDE])
            os.replace(spare, guide)

        def hide() -> None:
            guide.rename(spare)
            guide.symlink_to(spare)

        def move(directory: bool) -> None:
            """Put a link or an equal directory at the place of the parent directory."""
            old = self.directory / "root/old"
            guide.parent.rename(old)
            if directory:
                guide.parent.mkdir()
                guide.write_bytes(FILES[GUIDE])
            else:
                guide.parent.symlink_to(old)

        def after_the_first_look(change: Callable[[], Any]) -> Callable[[int], os.stat_result]:
            """Return a replacement of `os.fstat` that changes the open file directly after it."""
            look, opened = os.fstat, guide.stat().st_ino
            waiting = [change]

            def looked(descriptor: int) -> os.stat_result:
                info = look(descriptor)
                if info.st_ino == opened and waiting:
                    waiting.pop()()
                return info

            return looked

        for name, change in (("longer", lambda: guide.write_bytes(FILES[GUIDE] + b"\n")),
                             ("equal length", lambda: guide.write_bytes(FILES[GUIDE].swapcase())),
                             ("other file with equal bytes", exchange), ("link", hide),
                             ("removed", guide.unlink), ("other directory", lambda: move(True)),
                             ("link to its directory", lambda: move(False))):
            with self.subTest(name):
                shutil.rmtree(self.directory / "root/old", ignore_errors=True)
                guide.unlink(missing_ok=True)
                guide.write_bytes(FILES[GUIDE])
                os.utime(guide, ns=(0, 0))  # A coarse clock could hide a fast change
                self.assertEqual(self.source().read(GUIDE), ("found", FILES[GUIDE]))
                with mock.patch.object(os, "fstat", after_the_first_look(change)):
                    self.assertEqual(self.source().read(GUIDE), ("unavailable", None))
                self.assertFalse(guide.exists() and guide.stat().st_mtime_ns == 0
                                 and guide.resolve() == guide, msg="the change never happened")

    def test_answers_come_from_present_bytes(self) -> None:
        source = self.source()
        reference = {"path": GRANT, "digest": sha256(grant())}
        self.assertEqual((source.read(GUIDE)[1], source.grant(reference)),
                         (FILES[GUIDE], grant()))

        self.write(GUIDE, b"# New\n")
        self.write(GRANT, b"{}")

        self.assertEqual((source.read(GUIDE)[1], source.grant(reference)), (b"# New\n", b"{}"))

    def test_unreadable_grant_is_null(self) -> None:
        self.link("task:grants/escape.json", "outside:notes.md")
        self.link("task:grants/alias.json", GRANT)
        for path, expected in {
                GRANT: grant(), "task:grants/alias.json": grant(), "task:grants": None,
                "task:grants/absent.json": None, "task:grants/escape.json": None,
                "task:../outside/notes.md": None}.items():
            with self.subTest(path):
                self.assertEqual(self.source().grant({"path": path, "digest": "0" * 64}), expected)

    def test_sections_are_exact_byte_ranges_outside_code_fences(self) -> None:
        for name, content, heading, expected in (
                ("fence", BEFORE + SECTION + AFTER, "## Evidence", [SECTION]),
                ("nested", BEFORE + SECTION + AFTER, "## Evidence → ### Détails",
                 [SECTION[SECTION.index(b"###"):]]),
                ("last without a line end", b"# A\n\n## B\n\nend", "## B", [b"## B\n\nend"]),
                ("last with empty lines", b"# A\n## B\n\n\n", "## B", [b"## B\n\n\n"]),
                ("tilde fence", b"~~~\n# A\n```\n# A\n~~~\n# A\none\n", "# A", [b"# A\none\n"]),
                ("open fence", b"# A\n```\n# B\n", "# B", []),
                ("indented fence", "# É\r\n   ```\r\n# B\r\n   ```\r\n# B\r\n".encode(), "# B",
                 [b"# B\r\n"]),
                ("front matter", b"---\n# A\n---\n# A\n", "# A", [b"# A\n"]),
                ("repeated", b"# A\n## B\none\n# C\n## B\ntwo\n", "## B",
                 [b"## B\none\n", b"## B\ntwo\n"]),
                ("other level", b"# A\n", "## A", []), ("no heading", b"", "# A", [])):
            with self.subTest(name):
                ranges = self.source().sections(content, heading)

                self.assertEqual([content[start:end] for start, end in ranges], expected)
                self.assertEqual(ranges, sorted(ranges))

    def test_revision_is_an_observation_whatever_happens(self) -> None:
        def unknown_revision(source: Any) -> None:
            answer = source.source_revision()
            self.assertEqual((answer.keys(), answer["value"]), ({"value", "reason"}, None))
            self.assertRegex(answer["reason"], r"\A\S+\Z")

        unknown_revision(self.source())
        revision = self.commit()
        self.assertEqual(self.source().source_revision(), known(revision))
        unknown_revision(self.source("root"))
        unknown_revision(engine.LiveSource(self.directory / "root/docs", None, None))
        for error in (OSError, RuntimeError, ValueError):
            with mock.patch.object(engine, "source_revision", side_effect=error("private")):
                unknown_revision(self.source())


# Behavior that existed before the targeted query

class PinnedMeterTests(CommandCase):
    """The operations that existed before keep their standard output and exit codes."""

    # Exit code and SHA-256 of the standard output
    COVERAGE = {
        "before": (0, "4a862d5bc0bc519a8a73d2eb8883dba8a9a505a408ed7c25b162b90c0eaca8c4"),
        "before with a gap": (1, "787d91f9af377f5cd257fbebff0e508de907e43a5a9aa81a03d5768cd491ca33"),
        "after": (0, "a8ac33ba9cbd3f8eee14d32f682fd0e201959e84a894265c8355923d649f2fe2"),
        "after with a gap": (1, "8d5fc9d1a2c227dd353c380af86cc94eb253190de91d9fd7399bd9b17fcd1449"),
        "comparison": (0, "d2497bfe644b6ae5a3fa349c20ed01e14ca00f549e64669e0c37509988001a30"),
    }

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.suite = load_module(ROOT / "scripts/check-obligation-coverage.py")

    def setUp(self) -> None:
        super().setUp()
        for path, content in self.suite.LIVE_FILES.items():
            self.write(path, content)
        self.write("work:page.md", b"# Page\n\n## Use\r\n\r\nR\xc3\xa9sum\xc3\xa9.\r\n## End")

    def cover(self, record: Any, phase: str, meter: Any = None) -> tuple[int, bytes, str]:
        path = self.write("outside:input.json", record if isinstance(record, bytes)
                          else encode(record))
        return self.run_meter("coverage", "--input", str(path), "--phase", phase, *self.bases(),
                              meter=meter)

    def inputs(self) -> dict[str, tuple[Json, str]]:
        suite = self.suite
        complete = suite.live_input(suite.complete_input())
        proven = suite.live_input(suite.proven_input())
        arms = {name: json.loads(self.cover({**proven, "record_id": name}, "after")[1])
                for name in ("control", "candidate")}
        comparison = {"schema_version": 1, "kind": "coverage_comparison",
                      "baseline": suite.review(*suite.WORK), "arms": arms,
                      "treatment_differences": [], "resources": {"control": {}, "candidate": {}}}
        return {"before": (complete, "before"),
                "before with a gap": ({**complete, "receipts": []}, "before"),
                "after": (proven, "after"),
                "after with a gap": ({**proven, "evidence": []}, "after"),
                "comparison": (comparison, "after")}

    def assert_pinned(self, meter: Any) -> None:
        for name, (record, phase) in self.inputs().items():
            with self.subTest(name):
                code, printed, errors = self.cover(record, phase, meter)

                self.assertEqual((code, sha256(printed), errors), (*self.COVERAGE[name], ""),
                                 msg=printed.decode())
        content = self.file("work:page.md").read_bytes()
        digests = {"file": sha256(content),
                   "# Page → ## Use": sha256(content[content.index(b"## Use"):-len(b"## End")])}
        for scope, digest in digests.items():
            chosen = [] if scope == "file" else ["--section", scope]
            line = f"EVIDENCE work:page.md | {scope} | sha256:{digest} | format:text@1"
            with self.subTest("evidence", scope=scope):
                self.assertEqual(
                    self.run_meter("evidence", "make", "--path", "work:page.md", *chosen,
                                   *self.bases("root"), meter=meter), (0, f"{line}\n".encode(), ""))
                self.assertEqual(self.run_meter("evidence", "verify", line, *self.bases("root"),
                                                meter=meter), (0, b"", ""))
        for name, arguments, outcome in (
                ("changed", ["verify", line.replace(digest, "0" * 64)],
                 (1, "hash-mismatch: Evidence bytes no longer match the reference.\n")),
                ("missing file", ["make", "--path", "work:absent.md"],
                 (1, "file-missing: Evidence file or base does not exist.\n")),
                ("missing section", ["make", "--path", "work:page.md", "--section", "# Use"],
                 (1, "section-missing: Evidence scope must resolve to exactly one section.\n")),
                ("other base", ["make", "--path", "root:page.md"],
                 (2, "invalid-reference: Provide a work: or task: relative path and its explicit "
                     "base.\n")),
                ("outside", ["make", "--path", "work:../page.md"],
                 (2, "invalid-reference: Provide a work: or task: relative path and its explicit "
                     "base.\n"))):
            with self.subTest("evidence", name=name):
                code, printed, errors = self.run_meter("evidence", *arguments,
                                                       *self.bases("root"), meter=meter)
                self.assertEqual((code, printed, errors), (outcome[0], b"", outcome[1]))
        absent = str(self.directory / "absent.json")
        for name, record, phase in (("empty", b"", "before"), ("a list", b"[]", "after"),
                                    ("a comparison before", self.inputs()["comparison"][0],
                                     "before")):
            with self.subTest("invalid input", name=name):
                code, printed, errors = self.cover(record, phase, meter)
                self.assertEqual((code, printed), (2, b""))
                self.assertTrue(errors.startswith("invalid-input: "), msg=errors)
        self.assertEqual(self.run_meter("coverage", "--input", absent, "--phase", "after",
                                        meter=meter)[:2], (2, b""))

    def copied(self, *names: str) -> Any:
        """Return a meter with only the named modules beside it."""
        scripts = self.directory / "scripts"
        scripts.mkdir()
        for name in (ENGINE.name, *names):
            shutil.copy(ROOT / "scripts" / name, scripts)
        modules = mock.patch.dict(sys.modules)
        modules.start()
        self.addCleanup(modules.stop)
        return load_module(scripts / ENGINE.name)

    def test_operations_keep_their_output_and_exit_codes(self) -> None:
        self.assert_pinned(engine)

    def test_operations_beside_no_query_module_keep_them_too(self) -> None:
        self.assert_pinned(self.copied("obligation_coverage.py", "usage_telemetry_contract.py"))

    def test_coverage_beside_no_transform_stays_unavailable(self) -> None:
        record, phase = self.inputs()["before"]

        self.assertEqual(self.cover(record, phase, self.copied()),
                         (3, b"", "transform-unavailable: FileNotFoundError\n"))


class WorkflowTextTests(unittest.TestCase):
    def test_denial_is_excluded_from_the_direct_read(self) -> None:
        text = (ROOT / "workflows/context-pack.md").read_text(encoding="utf-8")
        section = text.split("## Supplemental lookup\n")[1].split("\n## ")[0].rstrip("\n")
        body, _, last = section.rpartition("\n")
        self.assertEqual(last, "Without a complete result, read the source directly.")
        self.assertRegex(" ".join(body.split()),
                         r"After `denied`[^.]*\bstops\b[^.]*\bcoordinator\b"
                         r"[^.]*\bnext sentence does not apply\.\Z")


if __name__ == "__main__":
    unittest.main()
