#!/usr/bin/env python3
"""Offline checks for targeted requests of a section or of captured output."""
from __future__ import annotations

import base64
from collections.abc import Callable, Iterable, Iterator, Mapping
import copy
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys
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


if __name__ == "__main__":
    unittest.main()
