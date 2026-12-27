#!/usr/bin/env python3
"""Apply recorded changes of shared knowledge files to given file contents, without any other input."""

from __future__ import annotations

import base64
from collections.abc import Iterable
import hashlib
import importlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any
import unicodedata
import unittest

from finalization_support import Refusal


STATE, PROGRESS = ".ai/memory/state.md", ".ai/memory/progress.md"
DECISIONS, SPECS = ".ai/adr/index.md", ".ai/specs/README.md"
ARCHITECTURE, INVENTORY = ".ai/memory/architecture.md", ".ai/project_state.md"
INSERT, UPSERT, REMOVE, REPLACE = "insert-entry", "upsert-entry", "remove-entry", "replace-section"
ALLOWED = {
    STATE: {UPSERT, REMOVE}, PROGRESS: {INSERT}, DECISIONS: {INSERT, UPSERT}, SPECS: {INSERT, REPLACE, UPSERT},
    ARCHITECTURE: {INSERT, REPLACE, UPSERT}, INVENTORY: {INSERT, REPLACE, UPSERT},
}
SIZE_LIMIT = 4 * 1024 * 1024

SEARCH = ("task-061-search | phase: execution | status: in-progress | note: two parts left\n"
          "  waiting for the index")
EXPORT = "task-0610-search-export | phase: discovery | status: complete | note: plan ready"
LOGIN = "- [task-060-login] | completed | note: Sign-in works."
LINKED = "- [Faster check](../adr/0009-check.md) | completed: 2026-12-25 | note: Fixtures are reused."
STATE_TEXT = f"""# state.md — current state

## Purpose
Entries such as task-061-search are kept here.

## Active Tasks

{SEARCH}
{EXPORT}

## Done

{LOGIN}
{LINKED}

## Deferred
"""

OLD_NEWS = "- **2026-12-20 — Login delivered.** All checks passed."
NEWS = "- **2026-12-26 — Search delivered.** All checks passed."
PROGRESS_TEXT = f"""# progress.md — log

## Log

{OLD_NEWS}

- **2026-12-19 — Started.**
"""

FIRST_ROW = "| 0006 | Keep \\| in titles | Accepted | 2026-12-01 | [0006-pipes.md](0006-pipes.md) |"
LAST_ROW = "| 00061 | Search index  | Provisional | 2026-12-02 | [00061-index.md](00061-index.md) |"
NEW_ROW = "| 0062 | Exports | Provisional | 2026-12-26 | [0062-exports.md](0062-exports.md) |"
DECISIONS_TEXT = f"""# index.md

## Records
| Number | Title | Status | Date | Link |
|--------|-------|--------|------|------|
{FIRST_ROW}
{LAST_ROW}

Numbers are never reused.
"""

LOGIN_SPEC = "| Done | [060 — login](completed/060-login.md) | — | Delivered |"
SEARCH_SPEC = "| 15 | [061 — search](061-search.md) | 060, 062 | Planned |"
SPECS_TEXT = f"""# Specifications

## Current status

Login is delivered.

### Limits

None.

## Order

| Order | Spec | Prerequisites | Review |
|---|---|---|---|
{LOGIN_SPEC}
{SEARCH_SPEC}

Finished work stays listed.

## Renumbering

| Previous number | Current number |
|---|---|
| 60 | 061 |
"""

ENGINE = "| `scripts/search.py` | Finds entries |"
COMPONENTS_TEXT = f"""# Components

## Scripts
| Script | Role |
|---|---|
{ENGINE}
| `scripts/search.py --all` | Finds every entry |

## Flow
One step.
"""


def delta(identity: str, path: str, operation: str, anchor: object, before: object = None,
          after: object = None, **changes: object) -> dict[str, object]:
    return {"id": identity, "path": path, "operation": operation, "anchor": anchor, "before": before,
            "after": after, "source_step": "validation-finalize", **changes}


def entry(section: str, key: str) -> dict[str, str]:
    """Return the anchor of one entry."""
    return {"section": section, "key": key}


def news(identity: str = "news", anchor: str = "## Log", after: str = NEWS) -> dict[str, object]:
    return delta(identity, PROGRESS, INSERT, anchor, after=after)


def done(identity: str, task: str) -> dict[str, object]:
    return delta(identity, STATE, UPSERT, entry("## Done", task), after=f"- [{task}] | completed | note: Works.")


# Builds on the entry that done(..., "T-1") adds.
FASTER = delta("second", STATE, UPSERT, entry("## Done", "T-1"), "- [T-1] | completed | note: Works.",
               "- [T-1] | completed | note: Fast.")


def status(key: str = "00061", before: object = "Provisional", after: object = "Accepted") -> dict[str, object]:
    return delta("status", DECISIONS, UPSERT, entry("## Records", key), before, after)


def recorded(*entries: object, **fields: object) -> bytes:
    """Return the content of a delta file."""
    return json.dumps({"schema_version": 1, "entries": list(entries), **fields}).encode()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replacement(original: dict[str, object], subject: str = "0" * 64, *, review: dict[str, object] | None = None,
                **changes: object) -> dict[str, object]:
    """Return a reviewed replacement of a delta, with its fields changed as given."""
    fields = {name: value for name, value in original.items() if name != "source_step"}
    return {**fields, **changes,
            "review": {"observed_at": "2026-12-26T10:00:00+00:00", "provenance": "independent reviewer of the closure",
                       "subject": subject, "result": "pass", **(review or {})}}


class KnowledgeCase(unittest.TestCase):
    """Access to the module under test through its public functions."""

    maxDiff = None

    def module(self) -> Any:
        self.assertIsNotNone(importlib.util.find_spec("delivery_knowledge"), "the knowledge module is missing")
        return importlib.import_module("delivery_knowledge")

    def assert_refused(self, check: str, function: Any, *arguments: object) -> None:
        with self.assertRaises(Refusal) as refused:
            function(*arguments)
        self.assertEqual(refused.exception.check, check, refused.exception.reason)

    def render(self, files: dict[str, bytes], entries: Iterable[object],
               replacements: Iterable[object] = (), **options: object) -> Any:
        module = self.module()
        deltas = module.parse_deltas(recorded(*entries))
        return module.render(files, deltas, module.parse_replacements(list(replacements), deltas), **options)

    def text(self, path: str, content: str, *entries: object) -> str:
        """Render one file without a conflict."""
        result = self.render({path: content.encode()}, entries)
        self.assertEqual(result.conflicts, ())
        return result.files[path].decode()

    def assert_conflict(self, reason: str, path: str, content: str, change: dict[str, object]) -> None:
        """Expect one named conflict and the file as it was."""
        result = self.render({path: content.encode()}, [change])
        self.assertEqual([(item.id, item.path, item.reason) for item in result.conflicts],
                         [(change["id"], path, reason)])
        self.assertTrue(result.conflicts[0].detail)
        self.assertEqual(result.files[path].decode(), content)


class DeltaFileTests(KnowledgeCase):
    """The file in which a task records its changes."""

    def refuse(self, data: bytes, check: str = "knowledge-delta-invalid") -> None:
        self.assert_refused(check, self.module().parse_deltas, data)

    def test_recorded_entries_keep_their_order(self) -> None:
        deltas = self.module().parse_deltas(recorded(news("second"), done("first", "task-061-search")))

        self.assertEqual([(item.id, item.path, item.operation, item.source_step) for item in deltas],
                         [("second", PROGRESS, INSERT, "validation-finalize"),
                          ("first", STATE, UPSERT, "validation-finalize")])

    def test_a_file_without_entries_changes_nothing(self) -> None:
        files = {STATE: STATE_TEXT.encode(), PROGRESS: b""}

        result = self.render(files, [])

        self.assertEqual((result.files, result.conflicts), (files, ()))

    def test_content_that_is_not_one_plain_json_object_is_refused(self) -> None:
        valid = recorded(news()).decode()
        for name, data in {
            "empty": b"", "cut off": valid[:-1].encode(), "two objects": (valid + valid).encode(), "list": b"[]",
            "duplicate top key": valid.replace('"entries"', '"schema_version": 1, "entries"').encode(),
            "duplicate entry key": valid.replace('"id": "news"', '"id": "old", "id": "news"').encode(),
            "not a number": valid.replace('"before": null', '"before": NaN').encode(),
            "not UTF-8": valid.encode().replace(b"Search", b"S\xffarch"), "UTF-16": valid.encode("utf-16"),
            "byte order mark": b"\xef\xbb\xbf" + valid.encode(), "deeply nested": b"[" * 200_000,
        }.items():
            with self.subTest(name):
                self.refuse(data, "invalid-json")

    def test_a_file_is_read_up_to_the_size_limit(self) -> None:
        data = recorded(news())

        self.assertEqual(len(self.module().parse_deltas(data.ljust(SIZE_LIMIT))), 1)
        self.refuse(data.ljust(SIZE_LIMIT + 1), "invalid-json")

    def test_unknown_missing_and_mistyped_fields_are_refused(self) -> None:
        for name, data in {
            "other version": recorded(schema_version=2), "version as truth value": recorded(schema_version=True),
            "extra top field": recorded(note="x"), "no entries": b'{"schema_version": 1}',
            "entries as object": recorded(entries={}), "entry as text": recorded("news"),
            "extra field": recorded({**news(), "note": "x"}),
        }.items():
            with self.subTest(name):
                self.refuse(data)
        for field in news():
            with self.subTest(missing=field):
                self.refuse(recorded({name: value for name, value in news().items() if name != field}))
        for field in ("id", "path", "operation", "anchor", "after", "source_step"):
            for value in (None, "", " ", 1, ["x"]):
                with self.subTest(field=field, value=value):
                    self.refuse(recorded({**news(), field: value}))
        for field in ("id", "source_step"):
            with self.subTest(field=field, value="two lines"):
                self.refuse(recorded({**news(), field: "a\nb"}))

    def test_text_that_has_no_utf_8_form_is_refused(self) -> None:
        self.refuse(recorded(news(after="- \ud800")))

    def test_names_that_have_no_utf_8_form_are_refused(self) -> None:
        change = done("a", "T-1")
        for name, value in {"section": change | {"anchor": entry("## \ud800", "T-1")},
                            "key": delta("a", STATE, REMOVE, entry("## Done", "\ud800"), "- open"),
                            "id": change | {"id": "\ud800"}, "step": change | {"source_step": "\ud800"}}.items():
            with self.subTest(name):
                self.refuse(recorded(value))

    def test_a_repeated_identity_is_refused(self) -> None:
        self.refuse(recorded(news("same"), done("same", "task-061-search")))

    def test_each_file_accepts_only_its_operations(self) -> None:
        examples = {
            STATE: {UPSERT: done("x", "task-061-search"),
                    REMOVE: delta("x", STATE, REMOVE, entry("## Done", "a"), "a | b")},
            DECISIONS: {INSERT: delta("x", DECISIONS, INSERT, "end", after=NEW_ROW), UPSERT: status()},
        }
        generic = {
            INSERT: ("## Log", None, "- new"), UPSERT: (entry("## Log", "061"), None, "| 061 | new |"),
            REMOVE: (entry("## Log", "061"), "| 061 | old |", None), REPLACE: ("## Log", "old", "new"),
        }
        for path, allowed in ALLOWED.items():
            for operation, (anchor, before, after) in generic.items():
                change = examples.get(path, {}).get(operation) or delta("x", path, operation, anchor, before, after)
                with self.subTest(path=path, operation=operation):
                    if operation in allowed:
                        self.assertEqual(len(self.module().parse_deltas(recorded(change))), 1)
                    else:
                        self.refuse(recorded(change))
        self.refuse(recorded(news() | {"operation": "append"}))

    def test_only_the_exact_path_of_a_shared_file_is_accepted(self) -> None:
        for path in ("./" + PROGRESS, "/" + PROGRESS, PROGRESS + "/", ".ai//memory/progress.md",
                     ".ai/memory/../memory/progress.md", ".ai\\memory\\progress.md", ".ai/memory/Progress.md",
                     "progress.md", ".ai/principles/domain.md", ".ai/README.md", PROGRESS + "\n"):
            with self.subTest(path):
                self.refuse(recorded(news() | {"path": path}))

    def test_an_anchor_has_the_form_that_its_operation_needs(self) -> None:
        insert, upsert = news(), done("done", "task-061-search")
        section = delta("text", SPECS, REPLACE, "## Order", "old", "new")
        for change in (insert, section):
            for anchor in ("Log", "##Log", "####### Log", " ## Log", "## Log\n", "## Log\n## More",
                           entry("## Log", "a")):
                with self.subTest(operation=change["operation"], anchor=anchor):
                    self.refuse(recorded(change | {"anchor": anchor}))
        for anchor in ("end", "## Done", {"section": "## Done"}, {"key": "a"}, entry("Done", "a"), entry("end", "a"),
                       entry("## Done", ""), entry("## Done", "a\nb"), entry("## Done", " a"),
                       {**entry("## Done", "a"), "level": 2}):
            with self.subTest(operation=UPSERT, anchor=anchor):
                self.refuse(recorded(upsert | {"anchor": anchor}))
        with self.subTest("a section named end"):
            self.refuse(recorded(section | {"anchor": "end"}))
        with self.subTest("a decision row below a heading"):
            self.refuse(recorded(delta("row", DECISIONS, INSERT, "## Records", after=NEW_ROW)))

    def test_before_and_after_fit_the_operation(self) -> None:
        removal = delta("old", STATE, REMOVE, entry("## Done", "task-060-login"), LOGIN)
        section = delta("text", SPECS, REPLACE, "## Order", "old", "new")
        for name, change in {
            "insertion that replaces": news() | {"before": OLD_NEWS}, "removal of nothing": removal | {"before": None},
            "removal with new text": removal | {"after": LOGIN}, "section without old text": section | {"before": None},
            "section without new text": section | {"after": None},
            "entry without new text": done("a", "b") | {"after": None},
            "new decision row as status": status(before=None),
        }.items():
            with self.subTest(name):
                self.refuse(recorded(change))

    def test_new_text_is_one_entry_with_the_key_of_its_anchor(self) -> None:
        good = done("done", "task-061-search")
        row = delta("row", ARCHITECTURE, UPSERT, entry("## Scripts", "`a.py`"), after="| `a.py` | Reads |")
        for name, change in {
            "other key": good | {"after": LOGIN}, "longer key": good | {"after": EXPORT},
            "two entries": good | {"after": f"{good['after']}\n{LOGIN}"},
            "heading behind the entry": good | {"after": f"{good['after']}\n\n## More"},
            "row with another key": row | {"after": "| `b.py` | Reads |"},
            "text as a row": row | {"after": "`a.py` reads"},
            "two rows": row | {"after": "| `a.py` | Reads |\n| `b.py` | Reads |"},
            "decision as text": delta("row", DECISIONS, INSERT, "end", after="0062 Exports"),
            "two decisions": delta("row", DECISIONS, INSERT, "end", after=f"{NEW_ROW}\n{FIRST_ROW}"),
        }.items():
            with self.subTest(name):
                self.refuse(recorded(change))

    def test_a_decision_status_is_one_known_word(self) -> None:
        for value in ("Provisional", "Accepted", "Superseded", "Deprecated"):
            with self.subTest(value):
                self.assertEqual(len(self.module().parse_deltas(recorded(status(after=value)))), 1)
        for value in ("accepted", "Accepted | 2026-12-26", "Accepted\nAccepted", "Done", NEW_ROW):
            with self.subTest(value):
                self.refuse(recorded(status(after=value)))

    def test_new_text_cannot_change_the_structure_around_it(self) -> None:
        section = delta("text", SPECS, REPLACE, "## Order", "old", "new")
        for name, change in {
            "open code block in an insertion": news(after="- example\n```\n"),
            "open code block in a section": section | {"after": "~~~~\ncode\n~~~"},
            "a further section": section | {"after": "text\n\n## Next\n"},
            "a higher section": section | {"after": "# Next"},
        }.items():
            with self.subTest(name):
                self.refuse(recorded(change))
        allowed = section | {"after": "### Part\n\n```\n## example\n```"}
        self.assertEqual(len(self.module().parse_deltas(recorded(allowed))), 1)


class RecordingTests(KnowledgeCase):
    """Adding one change to the file of a task."""

    def identities(self, data: bytes) -> list[str]:
        return [item.id for item in self.module().parse_deltas(data)]

    def test_the_first_change_creates_the_content(self) -> None:
        data = self.module().record_delta(None, news())

        self.assertEqual(json.loads(data), {"schema_version": 1, "entries": [news()]})

    def test_a_new_identity_goes_last_and_a_known_one_replaces_its_entry_in_place(self) -> None:
        module = self.module()
        data = module.record_delta(recorded(news("a"), news("b")), done("c", "task-061-search"))
        self.assertEqual(self.identities(data), ["a", "b", "c"])

        data = module.record_delta(data, news("a", "end", OLD_NEWS))

        self.assertEqual(json.loads(data)["entries"],
                         [news("a", "end", OLD_NEWS), news("b"), done("c", "task-061-search")])

    def test_recording_the_same_change_twice_gives_the_same_bytes(self) -> None:
        once = self.module().record_delta(recorded(news("a")), done("b", "task-061-search"))

        self.assertEqual(self.module().record_delta(once, done("b", "task-061-search")), once)

    def test_an_invalid_change_or_a_damaged_file_is_refused(self) -> None:
        record = self.module().record_delta

        self.assert_refused("knowledge-delta-invalid", record, None, news() | {"path": "README.md"})
        self.assert_refused("invalid-json", record, b"{", news())


class InsertionTests(KnowledgeCase):
    """New text at an anchor, with every earlier byte kept."""

    def test_an_entry_below_the_heading_precedes_the_earlier_ones(self) -> None:
        self.assertEqual(self.text(PROGRESS, PROGRESS_TEXT, news()),
                         PROGRESS_TEXT.replace(OLD_NEWS, f"{NEWS}\n\n{OLD_NEWS}"))

    def test_an_entry_at_the_end_follows_the_earlier_ones(self) -> None:
        self.assertEqual(self.text(PROGRESS, PROGRESS_TEXT, news(anchor="end")), f"{PROGRESS_TEXT}\n{NEWS}\n")

    def test_line_breaks_around_new_text_do_not_change_the_result(self) -> None:
        for anchor in ("## Log", "end"):
            with self.subTest(anchor):
                self.assertEqual(self.text(PROGRESS, PROGRESS_TEXT, news(anchor=anchor, after=f"\n{NEWS}\n\n")),
                                 self.text(PROGRESS, PROGRESS_TEXT, news(anchor=anchor)))

    def test_a_heading_directly_above_text_or_at_the_end_gets_blank_lines(self) -> None:
        self.assertEqual(self.text(PROGRESS, f"## Log\n{OLD_NEWS}\n", news()), f"## Log\n\n{NEWS}\n\n{OLD_NEWS}\n")
        self.assertEqual(self.text(PROGRESS, "## Log\n", news()), f"## Log\n\n{NEWS}\n")

    def test_a_missing_final_line_break_is_completed_only_for_text_behind_it(self) -> None:
        self.assertEqual(self.text(PROGRESS, "## Log", news(anchor="end")), f"## Log\n\n{NEWS}\n")
        self.assertEqual(self.text(PROGRESS, "## Log", news()), f"## Log\n\n{NEWS}\n")
        self.assertEqual(self.text(PROGRESS, f"## Log\n\n{OLD_NEWS}", news()), f"## Log\n\n{NEWS}\n\n{OLD_NEWS}")

    def test_an_empty_file_accepts_text_at_its_end(self) -> None:
        self.assertEqual(self.text(PROGRESS, "", news(anchor="end")), f"{NEWS}\n")

    def test_new_text_takes_the_line_breaks_of_the_file(self) -> None:
        for anchor in ("## Log", "end"):
            change = news(anchor=anchor, after=f"{NEWS}\n  See the plan.")
            with self.subTest(anchor):
                self.assertEqual(self.text(PROGRESS, PROGRESS_TEXT.replace("\n", "\r\n"), change),
                                 self.text(PROGRESS, PROGRESS_TEXT, change).replace("\n", "\r\n"))

    def test_a_heading_in_a_code_block_is_no_anchor(self) -> None:
        example = "````\n```\n## Log\n```\n````\n\n"

        self.assertEqual(self.text(PROGRESS, example + PROGRESS_TEXT, news()),
                         example + self.text(PROGRESS, PROGRESS_TEXT, news()))
        self.assert_conflict("anchor-missing", PROGRESS, example, news())

    def test_a_decision_row_goes_to_the_end_of_the_table(self) -> None:
        row = delta("row", DECISIONS, INSERT, "end", after=NEW_ROW)

        self.assertEqual(self.text(DECISIONS, DECISIONS_TEXT, row),
                         DECISIONS_TEXT.replace(LAST_ROW, f"{LAST_ROW}\n{NEW_ROW}"))

    def test_a_decision_table_can_be_empty_or_end_without_a_line_break(self) -> None:
        row = delta("row", DECISIONS, INSERT, "end", after=NEW_ROW)
        header = DECISIONS_TEXT.partition(FIRST_ROW)[0]

        self.assertEqual(self.text(DECISIONS, header, row), f"{header}{NEW_ROW}\n")
        self.assertEqual(self.text(DECISIONS, header + LAST_ROW, row), f"{header}{LAST_ROW}\n{NEW_ROW}\n")

    def test_every_earlier_row_stays_as_it_was(self) -> None:
        files = {PROGRESS: PROGRESS_TEXT.encode(), DECISIONS: DECISIONS_TEXT.encode()}
        changes = [news("top"), news("bottom", "end"), delta("row", DECISIONS, INSERT, "end", after=NEW_ROW)]

        result = self.render(files, changes)

        self.assertEqual(result.conflicts, ())
        for path, content in files.items():
            remaining = iter(result.files[path].splitlines(keepends=True))
            with self.subTest(path):
                self.assertTrue(all(line in remaining for line in content.splitlines(keepends=True)))
                self.assertGreater(len(result.files[path]), len(content))

    def test_text_can_be_inserted_below_a_heading_of_a_description(self) -> None:
        change = delta("note", ARCHITECTURE, INSERT, "## Flow", after="Search runs first.")

        self.assertEqual(self.text(ARCHITECTURE, COMPONENTS_TEXT, change),
                         COMPONENTS_TEXT.replace("## Flow\n", "## Flow\n\nSearch runs first.\n\n"))


class EntryTests(KnowledgeCase):
    """Entries that are found by their key inside one section."""

    def test_an_entry_is_replaced_together_with_its_continuation_lines(self) -> None:
        new = "task-061-search | phase: validation | status: complete | note: done"
        change = delta("a", STATE, UPSERT, entry("## Active Tasks", "task-061-search"), SEARCH, new)

        self.assertEqual(self.text(STATE, STATE_TEXT, change), STATE_TEXT.replace(SEARCH, new))

    def test_an_entry_is_found_with_and_without_a_list_marker(self) -> None:
        for old in ("task-07 | open", "[task-07] | open", "- task-07 | open", "- [task-07] | open", "* task-07 | open",
                    "- [task-07](../tasks/todo/task-07/state.md) | open", "- task-07"):
            content = f"## Done\n\n{old}\n"
            change = delta("a", STATE, UPSERT, entry("## Done", "task-07"), old, "- [task-07] | completed")
            with self.subTest(old):
                self.assertEqual(self.text(STATE, content, change), "## Done\n\n- [task-07] | completed\n")

    def test_a_key_does_not_match_a_longer_key_or_another_place_in_a_line(self) -> None:
        others = ("- [T-10] | open", "- T-1-search | open", "- T-1.2 | open", "- T-1_b | open", "- xT-1 | open",
                  "- [Plan](../T-1/state.md) | open", "- see T-1 | open")
        content = "## Done\n\n" + "\n".join((*others, "- [T-1] | open")) + "\n"
        change = delta("a", STATE, UPSERT, entry("## Done", "T-1"), "- [T-1] | open", "- [T-1] | completed")

        self.assertEqual(self.text(STATE, content, change), content.replace("- [T-1] | open", "- [T-1] | completed"))
        self.assert_conflict("anchor-missing", STATE, "## Done\n\n" + "\n".join(others) + "\n", change)

    def test_the_paragraphs_of_a_list_entry_belong_to_it(self) -> None:
        old = "- [T-1] | open\n  first\n\n  second"
        change = delta("a", STATE, REMOVE, entry("## Done", "T-1"), old)

        self.assertEqual(self.text(STATE, f"## Done\n\n{old}\n- [T-2] | open\n", change), "## Done\n\n- [T-2] | open\n")
        self.assert_conflict("before-differs", STATE, f"## Done\n\n{old}\n", change | {"before": "- [T-1] | open"})

    def test_an_absent_entry_goes_to_the_end_of_its_section(self) -> None:
        change = done("a", "task-061-search")

        self.assertEqual(self.text(STATE, STATE_TEXT, change),
                         STATE_TEXT.replace(LINKED, f"{LINKED}\n\n{change['after']}"))

    def test_an_absent_entry_goes_into_an_empty_section(self) -> None:
        change = done("a", "task-061-search")

        for content, expected in (("## Done", f"## Done\n\n{change['after']}\n"),
                                  ("## Done\n\n## Deferred\n", f"## Done\n\n{change['after']}\n\n## Deferred\n"),
                                  ("## Done\n## Deferred\n", f"## Done\n\n{change['after']}\n\n## Deferred\n")):
            with self.subTest(content):
                self.assertEqual(self.text(STATE, content, change), expected)

    def test_an_absent_section_is_created_once(self) -> None:
        content = STATE_TEXT.partition("## Done")[0]
        first, second = done("a", "task-061-search"), done("b", "task-062-exports")
        created = f"{content}## Done\n\n{first['after']}\n"

        self.assertEqual(self.text(STATE, content, first), created)
        self.assertEqual(self.text(STATE, content, first, second), f"{created}\n{second['after']}\n")

    def test_two_runs_that_both_lack_a_section_create_it_once(self) -> None:
        content = STATE_TEXT.partition("## Done")[0]
        first, second = done("same", "task-061-search"), done("same", "task-062-exports")

        after_both = self.text(STATE, self.text(STATE, content, first), second)

        self.assertEqual(after_both, self.text(STATE, content, first, second | {"id": "other"}))
        self.assertEqual(after_both.count("## Done"), 1)

    def test_a_section_that_appears_only_in_a_code_block_is_created(self) -> None:
        content = "# State\n\n```\n## Done\n```\n"

        self.assertEqual(self.text(STATE, content, done("a", "T-1")),
                         f"{content}\n## Done\n\n- [T-1] | completed | note: Works.\n")

    def test_an_entry_in_a_code_block_is_no_entry(self) -> None:
        content = "## Done\n\n```\n- [T-1] | example\n```\n"

        self.assertEqual(self.text(STATE, content, done("a", "T-1")),
                         f"{content}\n- [T-1] | completed | note: Works.\n")

    def test_a_removed_entry_leaves_the_other_ones(self) -> None:
        def removal(key: str, before: str, section: str = "## Done") -> dict[str, object]:
            return delta("old", STATE, REMOVE, entry(section, key), before)

        self.assertEqual(self.text(STATE, STATE_TEXT, removal("task-060-login", LOGIN)),
                         STATE_TEXT.replace(LOGIN + "\n", ""))
        self.assertEqual(self.text(STATE, STATE_TEXT, removal("task-061-search", SEARCH, "## Active Tasks")),
                         STATE_TEXT.replace(SEARCH + "\n", ""))
        self.assertEqual(self.text(STATE, "## Done\n\n- a | 1\n\n- b | 2\n\n- c | 3\n", removal("b", "- b | 2")),
                         "## Done\n\n- a | 1\n\n- c | 3\n")
        self.assertEqual(self.text(STATE, "## Done\n\na | 1\n\n## Deferred\n", removal("a", "a | 1")),
                         "## Done\n\n## Deferred\n")

    def test_a_removed_last_entry_leaves_no_blank_line_at_the_end(self) -> None:
        change = delta("old", STATE, REMOVE, entry("## Done", "T-1"), "- [T-1] | open")

        self.assertEqual(self.text(STATE, "## Done\n\n- [T-1] | open\n", change), "## Done\n")

    def test_a_task_moves_from_active_to_done(self) -> None:
        removal = delta("active", STATE, REMOVE, entry("## Active Tasks", "task-061-search"), SEARCH)
        added = done("done", "task-061-search")

        self.assertEqual(self.text(STATE, STATE_TEXT, removal, added),
                         STATE_TEXT.replace(SEARCH + "\n", "").replace(LINKED, f"{LINKED}\n\n{added['after']}"))

    def test_only_the_status_cell_of_a_decision_changes(self) -> None:
        self.assertEqual(self.text(DECISIONS, DECISIONS_TEXT, status()),
                         DECISIONS_TEXT.replace(LAST_ROW, LAST_ROW.replace("Provisional", "Accepted")))
        self.assertEqual(self.text(DECISIONS, DECISIONS_TEXT, status("0006", "Accepted", "Superseded")),
                         DECISIONS_TEXT.replace("| Accepted |", "| Superseded |"))

    def test_a_status_with_a_remark_can_be_replaced(self) -> None:
        for old in ("Superseded by ADR-0057 for Git task numbers", "Accepted; integration pending", "Kept \\| split"):
            content = DECISIONS_TEXT.replace("| Provisional |", f"|  {old} |")
            with self.subTest(old):
                self.assertEqual(self.text(DECISIONS, content, status(before=old)),
                                 content.replace(f"|  {old} |", "|  Accepted |"))

    def test_an_entry_that_begins_with_a_link_is_found_by_its_title(self) -> None:
        new = LINKED.replace("are reused", "are shared")
        change = delta("a", STATE, UPSERT, entry("## Done", "Faster check"), LINKED, new)

        self.assertEqual(self.text(STATE, STATE_TEXT, change), STATE_TEXT.replace(LINKED, new))

    def test_a_code_block_inside_an_entry_belongs_to_it(self) -> None:
        for block in ("  ```\n  ## Example\n\n  ```", "\n  ```\n  - [T-2] | example\n  ```"):
            old = f"- [T-1] | open\n{block}"
            change = delta("a", STATE, REMOVE, entry("## Done", "T-1"), old)
            with self.subTest(block):
                self.assertEqual(self.text(STATE, f"## Done\n\n{old}\n- [T-2] | open\n", change),
                                 "## Done\n\n- [T-2] | open\n")
                self.assert_conflict("before-differs", STATE, f"## Done\n\n{old}\n",
                                     change | {"before": "- [T-1] | open"})

    def test_code_in_one_line_opens_no_code_block(self) -> None:
        content = "``` code ``` in a line\n\n" + STATE_TEXT

        self.assertEqual(self.text(STATE, content, done("a", "T-1")),
                         content.replace(LINKED, f"{LINKED}\n\n{done('a', 'T-1')['after']}"))

    def test_a_specification_row_is_found_by_its_own_number(self) -> None:
        new = SEARCH_SPEC.replace("Planned", "Delivered")
        change = delta("a", SPECS, UPSERT, entry("## Order", "061"), SEARCH_SPEC, new)

        self.assertEqual(self.text(SPECS, SPECS_TEXT, change), SPECS_TEXT.replace(SEARCH_SPEC, new))

    def test_a_number_among_the_prerequisites_is_no_key(self) -> None:
        row = "| 16 | [062 — exports](062-exports.md) | 061 | Planned |"
        change = delta("a", SPECS, UPSERT, entry("## Order", "062"), after=row)

        self.assertEqual(self.text(SPECS, SPECS_TEXT, change), SPECS_TEXT.replace(SEARCH_SPEC, f"{SEARCH_SPEC}\n{row}"))

    def test_a_component_row_is_found_by_its_first_cell(self) -> None:
        new = "| `scripts/search.py` | Finds and sorts entries |"
        for path in (ARCHITECTURE, INVENTORY):
            change = delta("a", path, UPSERT, entry("## Scripts", "`scripts/search.py`"), ENGINE, new)
            with self.subTest(path):
                self.assertEqual(self.text(path, COMPONENTS_TEXT, change), COMPONENTS_TEXT.replace(ENGINE, new))

    def test_the_header_of_a_table_is_no_entry(self) -> None:
        change = delta("a", ARCHITECTURE, UPSERT, entry("## Scripts", "Script"), after="| Script | Prints text |")
        last = "| `scripts/search.py --all` | Finds every entry |"

        self.assertEqual(self.text(ARCHITECTURE, COMPONENTS_TEXT, change),
                         COMPONENTS_TEXT.replace(last, f"{last}\n{change['after']}"))

    def test_entries_in_a_file_with_other_line_breaks_are_changed(self) -> None:
        new = "task-061-search | phase: validation | status: complete\n  done"
        change = delta("a", STATE, UPSERT, entry("## Active Tasks", "task-061-search"), SEARCH, new)
        changes = (change, done("b", "task-062-exports"))

        self.assertEqual(self.text(STATE, STATE_TEXT.replace("\n", "\r\n"), *changes),
                         self.text(STATE, STATE_TEXT, *changes).replace("\n", "\r\n"))


class SectionTests(KnowledgeCase):
    """Replacing the text below a heading."""

    OLD = "Login is delivered.\n\n### Limits\n\nNone."

    def test_the_text_up_to_the_next_heading_of_that_level_is_replaced(self) -> None:
        new = "Search is delivered.\n\n### Scope\n\nAll files."
        change = delta("a", SPECS, REPLACE, "## Current status", self.OLD, new)

        self.assertEqual(self.text(SPECS, SPECS_TEXT, change), SPECS_TEXT.replace(self.OLD, new))

    def test_the_last_section_ends_with_the_file(self) -> None:
        change = delta("a", ARCHITECTURE, REPLACE, "## Flow", "One step.", "Two steps.")
        for end in ("", "\n"):
            with self.subTest(end):
                self.assertEqual(self.text(ARCHITECTURE, f"## Flow\nOne step.{end}", change),
                                 f"## Flow\nTwo steps.{end}")

    def test_a_heading_in_a_code_block_does_not_end_the_section(self) -> None:
        old = "```\n## Example\n```\nText."
        change = delta("a", ARCHITECTURE, REPLACE, "## Flow", old, "New.")

        self.assertEqual(self.text(ARCHITECTURE, f"## Flow\n{old}\n\n## Next\n", change), "## Flow\nNew.\n\n## Next\n")


class ConflictTests(KnowledgeCase):
    """Changes that no longer fit the file."""

    def test_a_missing_anchor_is_a_conflict(self) -> None:
        for path, content, change in (
            (PROGRESS, PROGRESS_TEXT, news(anchor="## History")),
            (PROGRESS, PROGRESS_TEXT, news(anchor="### Log")),
            (SPECS, SPECS_TEXT, delta("a", SPECS, REPLACE, "## Absent", "old", "new")),
            (STATE, STATE_TEXT, delta("a", STATE, REMOVE, entry("## Absent", "task-060-login"), LOGIN)),
            (STATE, STATE_TEXT, delta("a", STATE, REMOVE, entry("## Active Tasks", "task-060-login"), LOGIN)),
            (STATE, STATE_TEXT, done("a", "task-062-exports") | {"before": "- [task-062-exports] | open"}),
            (STATE, STATE_TEXT, done("a", "T-1") | {"anchor": entry("## Absent", "T-1"), "before": "- [T-1] | open"}),
            (DECISIONS, DECISIONS_TEXT, status("0061")),
            (DECISIONS, "# index.md\n", delta("a", DECISIONS, INSERT, "end", after=NEW_ROW)),
        ):
            with self.subTest(path=path, anchor=change["anchor"]):
                self.assert_conflict("anchor-missing", path, content, change)

    def test_a_row_needs_an_existing_table_in_its_section(self) -> None:
        row, spec = "| `a.py` | Reads |", "| 16 | [062 — exports](062-exports.md) | 061 | Planned |"
        for path, content, change in (
            (ARCHITECTURE, COMPONENTS_TEXT, delta("a", ARCHITECTURE, UPSERT, entry("## Absent", "`a.py`"), after=row)),
            (INVENTORY, COMPONENTS_TEXT, delta("a", INVENTORY, UPSERT, entry("## Flow", "`a.py`"), after=row)),
            (SPECS, SPECS_TEXT, delta("a", SPECS, UPSERT, entry("## Absent", "062"), after=spec)),
            (SPECS, f"## Order\n\n{LOGIN_SPEC}\n{SEARCH_SPEC}\n",
             delta("a", SPECS, UPSERT, entry("## Order", "062"), after=spec)),
        ):
            with self.subTest(path=path, anchor=change["anchor"]):
                self.assert_conflict("anchor-missing", path, content, change)

    def test_a_repeated_heading_is_a_conflict(self) -> None:
        for path, content, change in (
            (PROGRESS, PROGRESS_TEXT + "\n## Log\n", news()),
            (STATE, STATE_TEXT + "\n## Done\n", delta("a", STATE, REMOVE, entry("## Done", "task-060-login"), LOGIN)),
            (SPECS, SPECS_TEXT + "\n## Order\n", delta("a", SPECS, REPLACE, "## Order", "old", "new")),
            (DECISIONS, DECISIONS_TEXT + "\n| Number |\n|---|\n", delta("a", DECISIONS, INSERT, "end", after=NEW_ROW)),
        ):
            with self.subTest(path):
                self.assert_conflict("anchor-repeated", path, content, change)

    def test_a_key_that_occurs_twice_in_its_section_is_a_conflict(self) -> None:
        phases = "| Done (2) | [061 — names](061-search.md) | — | Part |"
        login = entry("## Done", "task-060-login")
        for path, content, change in (
            (STATE, STATE_TEXT.replace(LINKED, LOGIN), delta("a", STATE, REMOVE, login, LOGIN)),
            (STATE, STATE_TEXT.replace(LINKED, LOGIN), done("a", "task-060-login")),
            (DECISIONS, DECISIONS_TEXT.replace(FIRST_ROW, LAST_ROW), status()),
            (SPECS, SPECS_TEXT.replace(LOGIN_SPEC, phases),
             delta("a", SPECS, UPSERT, entry("## Order", "061"), SEARCH_SPEC, SEARCH_SPEC + " ")),
        ):
            with self.subTest(path=path, operation=change["operation"]):
                self.assert_conflict("anchor-repeated", path, content, change)

    def test_a_decision_number_is_not_inserted_twice(self) -> None:
        self.assert_conflict("anchor-repeated", DECISIONS, DECISIONS_TEXT.replace(LAST_ROW, NEW_ROW),
                             delta("a", DECISIONS, INSERT, "end", after=NEW_ROW))

    def test_other_original_text_is_a_conflict(self) -> None:
        active = entry("## Active Tasks", "task-061-search")
        for path, content, change in (
            (STATE, STATE_TEXT, delta("a", STATE, REMOVE, active, SEARCH.splitlines()[0])),
            (STATE, STATE_TEXT.replace("two", "no"), delta("a", STATE, UPSERT, active, SEARCH, SEARCH + ".")),
            (STATE, STATE_TEXT, delta("a", STATE, UPSERT, active, None, SEARCH)),
            (DECISIONS, DECISIONS_TEXT, status(before="Accepted")),
            (SPECS, SPECS_TEXT, delta("a", SPECS, REPLACE, "## Current status", "Login is delivered.", "new")),
        ):
            with self.subTest(path=path, before=change["before"]):
                self.assert_conflict("before-differs", path, content, change)

    def test_a_change_of_an_absent_file_is_a_conflict(self) -> None:
        change = delta("a", INVENTORY, INSERT, "end", after="Text.")

        result = self.render({STATE: STATE_TEXT.encode()}, [change, done("b", "T-1")])

        self.assertEqual([(item.id, item.path, item.reason) for item in result.conflicts],
                         [("a", INVENTORY, "file-missing")])
        self.assertEqual(set(result.files), {STATE})
        self.assertIn(b"- [T-1] | completed", result.files[STATE])

    def test_a_shared_file_that_is_not_utf_8_is_refused(self) -> None:
        with self.assertRaises(Refusal) as refused:
            self.render({PROGRESS: b"## Log\n\xff\n"}, [news()])
        self.assertEqual(refused.exception.check, "input-unreadable")

    def test_unrelated_changes_apply_beside_a_conflict(self) -> None:
        result = self.render({STATE: STATE_TEXT.encode(), PROGRESS: PROGRESS_TEXT.encode()},
                             [done("before", "T-1"), done("conflict", "task-060-login"), done("behind", "T-2"), news()])

        self.assertEqual([item.id for item in result.conflicts], ["conflict"])
        self.assertEqual(result.files[STATE].decode(),
                         self.text(STATE, STATE_TEXT, done("before", "T-1"), done("behind", "T-2")))
        self.assertEqual(result.files[PROGRESS].decode(), self.text(PROGRESS, PROGRESS_TEXT, news()))

    def test_changes_that_build_on_each_other_apply_in_their_order(self) -> None:
        first, second = done("first", "T-1"), FASTER
        third = delta("third", STATE, REMOVE, entry("## Done", "T-1"), second["after"])

        self.assertEqual(self.text(STATE, STATE_TEXT, first, second),
                         self.text(STATE, STATE_TEXT, first).replace("Works.", "Fast."))
        self.assertEqual(self.text(STATE, STATE_TEXT, first, second, third), STATE_TEXT)
        reversed_order = self.render({STATE: STATE_TEXT.encode()}, [second, first])
        self.assertEqual([item.id for item in reversed_order.conflicts], ["second"])

    def test_a_change_that_needs_a_conflicting_one_is_a_conflict_too(self) -> None:
        base = STATE_TEXT.replace(LOGIN, "- [T-1] | completed | note: Taken.")
        first, second = done("first", "T-1"), FASTER

        result = self.render({STATE: base.encode()}, [first, second])

        self.assertEqual([(item.id, item.reason) for item in result.conflicts],
                         [("first", "before-differs"), ("second", "before-differs")])
        self.assertEqual(result.files[STATE].decode(), base)


class ReplacementTests(KnowledgeCase):
    """Reviewed changes that take the place of a conflicting one."""

    ORIGINAL = news(anchor="## History")

    def approve(self, files: dict[str, bytes], entries: list[dict[str, object]],
                proposed: list[dict[str, object]]) -> list[dict[str, object]]:
        """Return the replacements with reviews of the files that they produce."""
        module = self.module()
        deltas = module.parse_deltas(recorded(*entries))
        preview = module.preview(files, deltas, module.parse_replacements(proposed, deltas))
        return [item | {"review": item["review"] | {"subject": sha256(preview.files[item["path"]])}}
                for item in proposed]

    def test_a_replacement_can_use_another_anchor(self) -> None:
        subject = sha256(self.text(PROGRESS, PROGRESS_TEXT, news()).encode())

        result = self.render({PROGRESS: PROGRESS_TEXT.encode()}, [self.ORIGINAL],
                             [replacement(self.ORIGINAL, subject, anchor="## Log")])

        self.assertEqual((result.conflicts, sha256(result.files[PROGRESS])), ((), subject))

    def test_a_replacement_can_use_another_operation_and_other_text(self) -> None:
        original = delta("status", SPECS, REPLACE, "## Absent", "Old.", "New.")
        fields = {"operation": INSERT, "anchor": "## Order", "before": None, "after": "Newer."}
        subject = sha256(self.text(SPECS, SPECS_TEXT, original | fields).encode())
        changed = replacement(original, subject, **fields)

        result = self.render({SPECS: SPECS_TEXT.encode()}, [original], [changed])

        self.assertEqual((result.conflicts, sha256(result.files[SPECS])), ((), subject))

    def test_a_replacement_takes_the_place_of_its_change_in_the_order(self) -> None:
        base = STATE_TEXT.replace(LOGIN, "- [T-1] | open")
        first, second = done("first", "T-1"), FASTER
        files = {STATE: base.encode()}

        result = self.render(files, [first, second],
                             self.approve(files, [first, second], [replacement(first, before="- [T-1] | open")]))

        self.assertEqual(result.conflicts, ())
        self.assertEqual(result.files[STATE].decode(), base.replace("- [T-1] | open", str(second["after"])))

    def test_a_replacement_whose_original_text_changed_again_is_a_conflict(self) -> None:
        change = delta("a", STATE, REMOVE, entry("## Done", "task-060-login"), "- [task-060-login] | open")
        files = {STATE: STATE_TEXT.encode()}
        approved = self.approve(files, [change], [replacement(change, before=LOGIN)])
        self.assertEqual(self.render(files, [change], approved).conflicts, ())
        moved = {STATE: STATE_TEXT.replace("Sign-in works.", "Sign-in is fast.").encode()}

        result = self.render(moved, [change], approved)

        self.assertEqual([(item.id, item.reason) for item in result.conflicts], [("a", "before-differs")])
        self.assertEqual(result.files, moved)

    def test_a_review_of_another_file_content_is_refused(self) -> None:
        files = {PROGRESS: PROGRESS_TEXT.encode()}
        approved = self.approve(files, [self.ORIGINAL], [replacement(self.ORIGINAL, anchor="## Log")])
        moved = {PROGRESS: PROGRESS_TEXT.encode() + b"\n- Another entry.\n"}

        result = self.render(moved, [self.ORIGINAL], approved)

        self.assertEqual([(item.id, item.reason) for item in result.conflicts], [("news", "review-stale")])
        self.assertEqual(result.files, moved)

    def test_a_failed_review_or_one_by_the_author_is_refused(self) -> None:
        files = {PROGRESS: PROGRESS_TEXT.encode()}
        approved, = self.approve(files, [self.ORIGINAL], [replacement(self.ORIGINAL, anchor="## Log")])
        for reason, review in (("review-failed", {"result": "fail"}), ("review-failed", {"result": "PASS"}),
                               ("review-not-independent", {"provenance": "validation-finalize"}),
                               ("review-not-independent", {"provenance": " Validation-Finalize "})):
            with self.subTest(review):
                result = self.render(files, [self.ORIGINAL], [approved | {"review": approved["review"] | review}])
                self.assertEqual([(item.id, item.reason) for item in result.conflicts], [("news", reason)])
                self.assertEqual(result.files, files)

    def test_replacements_of_one_file_are_applied_together_or_not_at_all(self) -> None:
        other = news("other", "## Older", "- **2026-12-25 — Other.**")
        entries = [self.ORIGINAL, other, done("done", "T-1")]
        files = {PROGRESS: PROGRESS_TEXT.encode(), STATE: STATE_TEXT.encode()}
        proposed = [replacement(self.ORIGINAL, anchor="## Log"), replacement(other, anchor="end")]
        approved = self.approve(files, entries, proposed)
        self.assertEqual(self.render(files, entries, approved).conflicts, ())
        approved[1] = approved[1] | {"review": approved[1]["review"] | {"result": "fail"}}

        result = self.render(files, entries, approved)

        self.assertEqual([(item.id, item.reason) for item in result.conflicts],
                         [("news", "review-stale"), ("other", "review-failed")])
        self.assertEqual(result.files, {**files, STATE: self.text(STATE, STATE_TEXT, entries[2]).encode()})

    def test_a_preview_shows_the_file_to_review_and_its_conflicts(self) -> None:
        module = self.module()
        deltas = module.parse_deltas(recorded(self.ORIGINAL))

        for anchor, conflicts in (("## Log", []), ("## Absent", [("news", "anchor-missing")])):
            proposed = module.parse_replacements([replacement(self.ORIGINAL, anchor=anchor)], deltas)
            result = module.preview({PROGRESS: PROGRESS_TEXT.encode()}, deltas, proposed)
            with self.subTest(anchor):
                self.assertEqual([(item.id, item.reason) for item in result.conflicts], conflicts)
                self.assertEqual(result.files[PROGRESS].decode(),
                                 PROGRESS_TEXT if conflicts else self.text(PROGRESS, PROGRESS_TEXT, news()))

    def test_a_replacement_names_one_recorded_change_and_its_path(self) -> None:
        module = self.module()
        deltas = module.parse_deltas(recorded(self.ORIGINAL))
        valid = replacement(self.ORIGINAL, anchor="## Log")
        self.assertEqual(len(module.parse_replacements([valid], deltas)), 1)
        review = valid["review"]
        for name, value in {
            "unknown change": [valid | {"id": "other"}], "two for one change": [valid, valid],
            "other path": [valid | {"path": SPECS}], "operation of another file": [valid | {"operation": REPLACE}],
            "not a list": valid, "extra field": [valid | {"source_step": "x"}],
            "no review": [{name: item for name, item in valid.items() if name != "review"}],
            "empty review": [valid | {"review": None}],
            "extra review field": [valid | {"review": review | {"note": "x"}}],
            "short subject": [valid | {"review": review | {"subject": "abc"}}],
            "time without a zone": [valid | {"review": review | {"observed_at": "2026-12-26T10:00:00"}}],
            "no time": [valid | {"review": review | {"observed_at": "today"}}],
            "blank provenance": [valid | {"review": review | {"provenance": " "}}],
        }.items():
            with self.subTest(name):
                self.assert_refused("knowledge-replacement-invalid", module.parse_replacements, value, deltas)


class ResolvableConflictTests(KnowledgeCase):
    """Which conflicts leave a permitted replacement, for a file that cannot change any more."""

    TABLE = DECISIONS_TEXT.partition("## Records\n")[2].partition("\n\n")[0] + "\n"
    ADDED = delta("added", DECISIONS, INSERT, "end", after=NEW_ROW)

    def unresolvable(self, files: dict[str, bytes], *entries: dict[str, object]) -> list[tuple[str, str]]:
        module = self.module()
        return [(conflict.id, conflict.detail)
                for conflict in module.unresolvable(files, module.parse_deltas(recorded(*entries)))]

    def assert_named(self, identity: str, detail: str, path: str, content: str, *entries: dict[str, object]) -> None:
        found = self.unresolvable({path: content.encode()}, *entries)
        self.assertEqual([identity], [name for name, _ in found])
        self.assertIn(detail, found[0][1])

    def assert_resolvable(self, reason: str, path: str, content: str, change: dict[str, object],
                          **fields: object) -> None:
        """Show the conflict, a replacement that applies, and that the conflict is therefore not reported."""
        module, files = self.module(), {path: content.encode()}
        deltas = module.parse_deltas(recorded(change))
        self.assertEqual([reason], [conflict.reason for conflict in module.preview(files, deltas, ()).conflicts])
        chosen = module.parse_replacements([replacement({**change, **fields})], deltas)
        self.assertEqual((), module.preview(files, deltas, chosen).conflicts)
        self.assertEqual([], self.unresolvable(files, change))

    def test_an_index_that_takes_no_row_is_named(self) -> None:
        rows = f"{FIRST_ROW}\n{LAST_ROW}\n"
        for content, detail in (
                (DECISIONS_TEXT.replace(rows, f"{FIRST_ROW}\n\n{LAST_ROW}\n"), "line 8: a row outside a table"),
                (DECISIONS_TEXT.replace(rows, f"{rows}Text.\n"), "line 8: text directly below a table"),
                (DECISIONS_TEXT.replace("## Records\n", "## Records\nText.\n"), "line 4: text directly above a table"),
                ("# index.md\n", "0 tables"),
                (f"{DECISIONS_TEXT}\n## Old\n{self.TABLE}", "2 tables"),
                (DECISIONS_TEXT.replace("# index.md\n", "index.md\n===\n"), "line 2")):
            with self.subTest(detail=detail):
                self.assert_named("added", detail, DECISIONS, content, self.ADDED)

    def test_an_absent_file_is_named(self) -> None:
        self.assertEqual([("news", f"The file is absent: {PROGRESS}")], self.unresolvable({}, news()))

    def test_a_status_that_no_row_can_take_is_named(self) -> None:
        for content, detail, change in (
                (DECISIONS_TEXT.replace("| Status |", "| State |"), "no cell in one Status column", status()),
                (self.TABLE, "The heading is absent", status()),
                (DECISIONS_TEXT.replace(LAST_ROW, f"{LAST_ROW}\n{LAST_ROW}"), "2 entries", status()),
                (DECISIONS_TEXT.replace(LAST_ROW, f"\n{LAST_ROW}"), "a row outside a table", status()),
                (f"{DECISIONS_TEXT}\n## Old\n{self.TABLE}", "no entry with the key 0099", status("0099"))):
            with self.subTest(detail=detail):
                self.assert_named("status", detail, DECISIONS, content, {**change, "id": "status",
                                                                         "anchor": {**change["anchor"], "section": "## Records"}})

    def test_a_conflict_in_a_usable_index_has_a_replacement(self) -> None:
        used = DECISIONS_TEXT.replace(LAST_ROW, f"{LAST_ROW}\n| 0062 | Other | Accepted | 2026-12-03 | other.md |")
        unknown = DECISIONS_TEXT.replace(LAST_ROW, f"{LAST_ROW}\n| <b>0062</b> | Other | Accepted | 2026-12-03 | o.md |")
        free = NEW_ROW.replace("| 0062 |", "| 0063 |")
        self.assert_resolvable("anchor-repeated", DECISIONS, used, self.ADDED, after=free)
        self.assert_resolvable("structure-unclear", DECISIONS, unknown, self.ADDED, after=free)

        change = {**status(), "id": "status", "anchor": entry("## Records", "00061")}
        self.assert_resolvable("before-differs", DECISIONS, DECISIONS_TEXT.replace("Provisional", "Deprecated"), change,
                               before="Deprecated")
        # Two tables take no new row, but each status can still change.
        two = DECISIONS_TEXT.replace("Provisional", "Deprecated") + "\n## Old\n| Number | Status |\n|---|---|\n"
        self.assert_resolvable("before-differs", DECISIONS, two, change, before="Deprecated")
        self.assert_resolvable("anchor-missing", DECISIONS, DECISIONS_TEXT.replace("## Records", "## Decisions"), change,
                               anchor=entry("## Decisions", "00061"))
        self.assert_resolvable("anchor-repeated", DECISIONS, f"{DECISIONS_TEXT}\n## Records\n", change,
                               anchor=entry("# index.md", "00061"))
        absent = {**status("0062"), "id": "status", "anchor": entry("## Records", "0062")}
        self.assert_resolvable("anchor-missing", DECISIONS, DECISIONS_TEXT, absent, operation=INSERT, anchor="end",
                               before=None, after=NEW_ROW.replace("Provisional", "Accepted"))

    def test_short_numbers_and_names_in_a_file_do_not_hide_a_replacement(self) -> None:
        rows = "\n".join(f"| {'1' * size} | Other | Accepted | 2026-12-03 | other.md |" for size in range(1, 9))
        used = DECISIONS_TEXT.replace(LAST_ROW, f"{LAST_ROW}\n{rows}\n{NEW_ROW}")
        self.assertEqual([], self.unresolvable({DECISIONS: used.encode()}, self.ADDED))
        content = STATE_TEXT + "".join(f"\n## {'1' * size}\n\n## {'1' * size}\n" for size in range(1, 9))
        removed = delta("removed", STATE, REMOVE, entry("## Done", "T-1"), "T-1 | old")
        self.assertEqual([], self.unresolvable({STATE: content.encode()}, removed))

    def test_a_conflict_in_another_clear_file_has_a_replacement(self) -> None:
        ends = {"operation": INSERT, "anchor": "end", "before": None}
        for reason, content in (
                ("anchor-missing", PROGRESS_TEXT.replace("## Log", "## History")),
                ("anchor-repeated", f"{PROGRESS_TEXT}\n## Log\n"),
                ("structure-unclear", PROGRESS_TEXT.replace("## Log", "## <b>Log</b>")),
                ("structure-unclear", PROGRESS_TEXT.replace(OLD_NEWS, f"  {OLD_NEWS}"))):
            with self.subTest(path=PROGRESS, content=content):
                self.assert_resolvable(reason, PROGRESS, content, news(), **ends)

        change = delta("listed", SPECS, UPSERT, entry("## Order", "061"), SEARCH_SPEC, SEARCH_SPEC)
        for reason, content in (
                ("before-differs", SPECS_TEXT.replace("Planned", "Ready")),
                ("anchor-missing", SPECS_TEXT.replace(SEARCH_SPEC + "\n", "")),
                ("anchor-missing", SPECS_TEXT.replace("## Order", "## Sequence")),
                ("anchor-repeated", SPECS_TEXT.replace(SEARCH_SPEC, f"{SEARCH_SPEC}\n{SEARCH_SPEC}")),
                ("anchor-repeated", f"{SPECS_TEXT}\n## Order\n"),
                ("structure-unclear", SPECS_TEXT.replace(SEARCH_SPEC, f"\n{SEARCH_SPEC}"))):
            with self.subTest(path=SPECS, content=content):
                self.assert_resolvable(reason, SPECS, content, change, **ends, after="- 061 — search: planned.")
        section = delta("flow", ARCHITECTURE, REPLACE, "## Flow", "One step.", "Two steps.")
        self.assert_resolvable("before-differs", ARCHITECTURE, COMPONENTS_TEXT.replace("One", "Any"), section,
                               before="Any step.")
        self.assert_resolvable("anchor-missing", ARCHITECTURE, COMPONENTS_TEXT.replace("## Flow", "## Steps"), section,
                               **ends)

    def test_a_conflict_in_a_clear_state_has_a_replacement(self) -> None:
        change = delta("done", STATE, UPSERT, entry("## Done", "task-060-login"), LOGIN, LOGIN)
        elsewhere = {"anchor": entry("## Delivered", "task-060-login"), "before": None}
        for reason, content in (
                ("before-differs", STATE_TEXT.replace("Sign-in", "Login")),
                ("anchor-missing", STATE_TEXT.replace(LOGIN + "\n", "")),
                ("anchor-missing", STATE_TEXT.replace("## Done", "## Closed")),
                ("anchor-repeated", STATE_TEXT.replace(LOGIN, f"{LOGIN}\n{LOGIN}")),
                ("anchor-repeated", f"{STATE_TEXT}\n## Done\n"),
                ("structure-unclear", STATE_TEXT.replace(LOGIN, f"- <b>task-060-login</b>\n{LOGIN}")),
                ("structure-unclear", STATE_TEXT.replace("## Done", "## <b>Done</b>"))):
            with self.subTest(content=content):
                self.assert_resolvable(reason, STATE, content, change, **elsewhere)
        removed = delta("removed", STATE, REMOVE, entry("## Active Tasks", "task-061-search"), SEARCH)
        self.assert_resolvable("anchor-missing", STATE, STATE_TEXT.replace(SEARCH + "\n", ""), removed,
                               operation=UPSERT, anchor=entry("## Done", "task-060-login"), before=LOGIN, after=LOGIN)

    def test_changes_that_build_on_each_other_are_judged_together(self) -> None:
        accepted = {**status("0062"), "id": "accepted", "anchor": entry("## Records", "0062")}
        files = {DECISIONS: DECISIONS_TEXT.encode()}
        self.assertEqual([], self.unresolvable(files, self.ADDED, accepted))
        # In this order only the status fails, and a row that has the status already can take both places.
        self.assertEqual([], self.unresolvable(files, accepted, self.ADDED))
        two = f"{DECISIONS_TEXT}\n## Old\n{self.TABLE}".encode()
        self.assertEqual(["added", "accepted"],
                         [name for name, _ in self.unresolvable({DECISIONS: two, PROGRESS: PROGRESS_TEXT.encode()},
                                                                self.ADDED, news(), accepted)])


class ReviewCoverageTests(KnowledgeCase):
    """No replacement is written unless its own review passed for exactly the resulting file."""

    LOG = "# Log\n\n## Log\n\n- old\n"

    def assert_nothing_replaced(self, files: dict[str, bytes], entries: list[dict[str, object]],
                                approved: list[dict[str, object]], reasons: list[str]) -> None:
        result = self.render(files, entries, approved)
        self.assertEqual([(item.id, item.reason) for item in result.conflicts],
                         [(item["id"], reason) for item, reason in zip(entries, reasons, strict=True)])
        self.assertEqual(result.files, files)

    def reviewed(self, files: dict[str, bytes], entries: list[dict[str, object]], proposed: list[dict[str, object]],
                 results: Iterable[str]) -> list[dict[str, object]]:
        """Return the replacements with these results of reviews that saw the preview."""
        module = self.module()
        deltas = module.parse_deltas(recorded(*entries))
        preview = module.preview(files, deltas, module.parse_replacements(proposed, deltas))
        return [item | {"review": item["review"] | {"subject": sha256(preview.files[item["path"]]), "result": result}}
                for item, result in zip(proposed, results, strict=True)]

    def test_a_replacement_that_fits_only_without_a_refused_one_is_not_written(self) -> None:
        files = {PROGRESS: self.LOG.encode()}
        entries = [news("a", "## Gone", "- A"), news("b", "## Gone", "- B")]
        # The first one adds a second heading, so the other one finds no single anchor beside it.
        proposed = [replacement(entries[0], anchor="end", after="## Log\n\n- A"),
                    replacement(entries[1], anchor="## Log")]
        for results in (("fail", "fail"), ("fail", "pass")):
            with self.subTest(results):
                self.assert_nothing_replaced(files, entries, self.reviewed(files, entries, proposed, results),
                                             ["review-failed", "anchor-repeated"])

    def test_a_fitting_replacement_is_not_written_beside_an_unfit_one(self) -> None:
        files = {PROGRESS: self.LOG.encode()}
        entries = [news("a", "## Gone", "- A"), news("b", "## Gone", "- B")]
        proposed = [replacement(entries[0], anchor="## Log"), replacement(entries[1], anchor="## Absent")]

        self.assert_nothing_replaced(files, entries, self.reviewed(files, entries, proposed, ("pass", "pass")),
                                     ["review-stale", "anchor-missing"])

    def test_a_review_of_the_file_without_a_refused_replacement_does_not_count(self) -> None:
        files = {PROGRESS: self.LOG.encode()}
        entries = [news("a", "## Gone", "- A"), news("b", "## Gone", "- B")]
        proposed = [replacement(item, anchor="## Log") for item in entries]
        approved = self.reviewed(files, entries, proposed, ("fail", "pass"))
        alone = self.text(PROGRESS, self.LOG, news("b", after="- B"))
        approved[1] = replacement(entries[1], sha256(alone.encode()), anchor="## Log")

        self.assert_nothing_replaced(files, entries, approved, ["review-failed", "review-stale"])

    def test_every_mix_of_replacements_is_written_completely_or_not_at_all(self) -> None:
        """One file has two replacements and a change that needs the first one, the other file has one replacement."""
        reviews: dict[str, dict[str, object]] = {
            "passed": {}, "failed": {"result": "fail"}, "stale": {"subject": "0" * 64},
            "own": {"provenance": "validation-finalize"},
        }
        first_forms = {"fits": "- [T-0] | open", "unfit": "- [T-0] | other"}
        second_forms = {"independent": ("T-2", None), "needs the first": ("T-1", "- [T-1] | first"),
                        "excludes the first": ("T-1", None), "unfit": ("T-9", "- [T-9] | absent")}
        for first, second, one, two, other_passes in itertools.product(
                first_forms, second_forms, reviews, reviews, (True, False)):
            with self.subTest(first=first, second=second, reviews=(one, two), other=other_passes):
                self.check_mix(first_forms[first], second_forms[second], (reviews[one], reviews[two]),
                               {} if other_passes else {"result": "fail"})

    def check_mix(self, first_before: str, second: tuple[str, str | None], reviews: tuple[dict[str, object], ...],
                  other_review: dict[str, object]) -> None:
        module, section, (key, before) = self.module(), "## Done", second
        files = {STATE: b"## Done\n\n- [T-0] | open\n", PROGRESS: self.LOG.encode()}
        one = delta("one", STATE, REMOVE, entry(section, "T-0"), "- [T-0] | gone")
        two = delta("two", STATE, REMOVE, entry(section, "T-0"), "- [T-0] | lost")
        needs = delta("needs", STATE, UPSERT, entry(section, "T-1"), "- [T-1] | first", "- [T-1] | needs")
        log, plain = news("log", "## Gone", "- replaced"), news("plain", "## Log", "- plain")
        entries = [one, plain, two, needs, log]
        moved = {"operation": UPSERT, "anchor": entry(section, "T-1"), "before": None, "after": "- [T-1] | first"}
        # The first replacement adds T-1 and, when it is unfit, expects another text of T-0.
        if first_before != "- [T-0] | open":
            moved = {"operation": REMOVE, "anchor": entry(section, "T-0"), "before": first_before, "after": None}
        proposed = [replacement(one, **moved),
                    replacement(two, operation=UPSERT, anchor=entry(section, key), before=before,
                                after=f"- [{key}] | second"),
                    replacement(log, anchor="## Log")]
        deltas = module.parse_deltas(recorded(*entries))
        preview = module.preview(files, deltas, module.parse_replacements(proposed, deltas))
        approved = [item | {"review": item["review"] | {"subject": sha256(preview.files[item["path"]])} | review}
                    for item, review in zip(proposed, (*reviews, other_review), strict=True)]
        unfit = {item.id for item in preview.conflicts}

        result = self.render(files, entries, approved)

        found = [item.id for item in result.conflicts]
        self.assertEqual(found, [item["id"] for item in entries if item["id"] in found], "each conflict once, in order")
        for path, replaced, accepted in ((STATE, {"one", "two"}, not any(reviews)),
                                         (PROGRESS, {"log"}, not other_review)):
            reported = {item.id for item in result.conflicts if item.path == path}
            if accepted and not replaced & unfit:
                self.assertEqual(result.files[path], preview.files[path])
                self.assertEqual(reported, {item.id for item in preview.conflicts if item.path == path})
            else:
                without = self.render({path: files[path]}, [item for item in entries
                                                            if item["path"] == path and item["id"] not in replaced])
                self.assertEqual(result.files[path], without.files[path])
                self.assertEqual(reported, replaced | {item.id for item in without.conflicts})


class StructureTests(KnowledgeCase):
    """Headings, entries and rows are found as Markdown shows them; an unclear file is left alone."""

    DONE = "## Done\n\n- [T-0] | open\n"
    CHANGE = done("a", "T-1")
    ADDED = f"{DONE}\n- [T-1] | completed | note: Works.\n"
    # Complete blocks that only show a heading and an entry.
    SAMPLES = {
        "list": "- ```\n  ## Done\n  - [T-1] | sample\n  ```\n",
        "numbered list": "1. ```bash\n   ## Done\n   ```\n",
        "list in a list": "- - ~~~\n    ## Done\n    ~~~\n",
        "indented fence": "  ```\n  ## Done\n  - [T-1] | sample\n   ```\n",
        "longer end": "```\n## Done\n`````\n",
        "other and shorter marks inside": "````\n~~~\n```\n## Done\n````\n",
        "end mark with text": "```\n``` text\n## Done\n```\n",
        "fence shown in indented code": "text\n\n    ```\n",
        "quoted fence": "> ```\n> ## Done\n> ```\n",
        "comment": "<!--\n## Done\n- [T-1] | sample\n-->\n",
        "comment in one line": "<!-- ## Done -->\n",
    }

    def test_a_complete_block_hides_only_its_own_lines(self) -> None:
        for name, sample in self.SAMPLES.items():
            with self.subTest(name, place="above"):
                self.assertEqual(self.text(STATE, f"{sample}\n{self.DONE}", self.CHANGE), f"{sample}\n{self.ADDED}")
            with self.subTest(name, place="only"):
                self.assertEqual(self.text(STATE, sample, self.CHANGE),
                                 f"{sample}\n## Done\n\n{self.CHANGE['after']}\n")

    def test_two_complete_blocks_do_not_change_the_result(self) -> None:
        for (first, above), (second, below) in itertools.product(self.SAMPLES.items(), repeat=2):
            with self.subTest(above=first, below=second):
                self.assertEqual(self.text(STATE, f"{above}\n{self.DONE}\n## Next\n\n{below}", self.CHANGE),
                                 f"{above}\n{self.ADDED}\n## Next\n\n{below}")

    def test_an_insertion_does_not_land_in_a_code_example(self) -> None:
        content = "- ```\n  a\n  ```\n\n## Log\n\n- old\n\n```\n## Log\n\n```\n"

        self.assertEqual(self.text(PROGRESS, content, news()), content.replace("- old", f"{NEWS}\n\n- old"))

    def test_a_heading_is_found_in_each_spelling_that_shows_the_same(self) -> None:
        for heading in ("## Done ", "## Done\t", "## Done ##", "## Done #####  ", "##   Done", "##\tDone"):
            with self.subTest(heading):
                self.assertEqual(self.text(STATE, self.DONE.replace("## Done", heading), self.CHANGE),
                                 self.ADDED.replace("## Done", heading))
        with self.subTest("anchor with closing marks"):
            self.assertEqual(self.text(STATE, self.DONE, self.CHANGE | {"anchor": entry("## Done ##", "T-1")}),
                             self.ADDED)
        with self.subTest("two spellings"):
            self.assert_conflict("anchor-repeated", STATE, f"{self.DONE}\n## Done ##\n", self.CHANGE)

    def test_a_file_with_an_unclear_structure_is_left_alone(self) -> None:
        for name, text in {
            "code without an end": "```\nx\n\n", "tilde code without an end": "~~~\nx\n```\n\n",
            "end mark in indented code": "```\nx\n    ```\n\n", "comment without an end": "<!-- note\n\n",
            "raw block without an end": "<pre>\n\n", "heading below a tag": "<div>\n## Done\n\n",
            "text left of an indented code mark": "  ```\n## Done\n  ```\n\n",
            "code below a tag": "<details>\n```\n</details>\n\n",
            "underlined heading": "Done\n----\n\n", "underlined title": "State\n===\n\n",
            "indented heading": " ## Done\n\n", "carriage return": "text\r## Done\n\n",
            "heading without a space": "##Done\n\n", "byte order mark": "\ufeff## Done\n\n",
            "code on a number that may continue a text": "text\n2. ```\n   x\n   ```\n\n",
        }.items():
            for place, content in (("above", f"{text}{self.DONE}"), ("only", text)):
                with self.subTest(name, place=place):
                    self.assert_conflict("structure-unclear", STATE, content, self.CHANGE)
        for change in (news(), news(anchor="end")):
            with self.subTest("insertion", anchor=change["anchor"]):
                self.assert_conflict("structure-unclear", PROGRESS, f"{PROGRESS_TEXT}\n```\ncode\n", change)

    def test_an_unclear_file_does_not_stop_the_changes_of_another_one(self) -> None:
        files = {STATE: f"```\n{self.DONE}".encode(), PROGRESS: PROGRESS_TEXT.encode()}

        result = self.render(files, [self.CHANGE, news()])

        self.assertEqual([(item.id, item.reason) for item in result.conflicts], [("a", "structure-unclear")])
        self.assertEqual(result.files, {**files, PROGRESS: self.text(PROGRESS, PROGRESS_TEXT, news()).encode()})

    def test_an_entry_in_another_spelling_is_a_conflict(self) -> None:
        for line in ("- **T-1** | open", "- **[T-1]** | open", "- [ ] T-1 | open", "- [x] [T-1] | open",
                     "- `T-1` | open", "> - [T-1] | open", "1. [T-1] | open", "  - [T-1] | open"):
            with self.subTest(line):
                self.assert_conflict("structure-unclear", STATE, f"## Done\n\n{line}\n", self.CHANGE)

    def test_a_longer_link_title_is_another_entry(self) -> None:
        for longer in ("- [Search run](a.md) | open", "- **[Search run](a.md)** | open", "- [ ] [Search run] | open"):
            content, old = f"## Done\n\n- [Search](b.md) | open\n{longer}\n", "- [Search](b.md) | open"
            change = delta("a", STATE, UPSERT, entry("## Done", "Search"), old, "- [Search](b.md) | done")
            with self.subTest(longer):
                self.assertEqual(self.text(STATE, content, change), content.replace(old, "- [Search](b.md) | done"))

    def test_a_key_in_another_unicode_form_is_a_conflict(self) -> None:
        for form, other in (("NFC", "NFD"), ("NFD", "NFC")):
            shown, key = (unicodedata.normalize(name, "caf\u00e9") for name in (form, other))
            with self.subTest(form):
                self.assert_conflict("structure-unclear", STATE, f"## Done\n\n- [{shown}] | open\n", done("a", key))

    def test_a_table_with_unclear_limits_is_left_alone(self) -> None:
        table = "| Script | Role |\n|---|---|\n| `b.py` | Writes |\n"
        part = delta("a", ARCHITECTURE, UPSERT, entry("## Scripts", "`a.py`"), after="| `a.py` | Reads |")
        decision = delta("a", DECISIONS, INSERT, "end", after=NEW_ROW)
        for name, content in {
            "text below": f"{table}more\n", "text above": f"Scripts:\n{table}", "list above": f"- x\n{table}",
            "separate row": f"{table}\n| `a.py` | Reads |\n", "indented row": f"{table}  | `a.py` | Reads |\n",
        }.items():
            for path, change in ((ARCHITECTURE, part), (DECISIONS, decision)):
                with self.subTest(name, path=path):
                    self.assert_conflict("structure-unclear", path, f"## Scripts\n\n{content}", change)
        for cell in ("a.py", "[`a.py`](a.py)", "**`a.py`**"):
            with self.subTest("another spelling", cell=cell):
                self.assert_conflict("structure-unclear", ARCHITECTURE,
                                     f"## Scripts\n\n{table}| {cell} | Reads |\n", part)

    def test_indented_text_does_not_change_its_entry(self) -> None:
        with self.subTest("indented text below"):
            self.assert_conflict("structure-unclear", PROGRESS, "## Log\n\n    code\n", news())
        for text in ("  more", "    - a", "\tcode"):
            with self.subTest(text):
                self.assert_refused("knowledge-delta-invalid", self.module().parse_deltas, recorded(news(after=text)))

    def test_the_conflict_names_the_line_and_the_construct_to_correct(self) -> None:
        table = "## Scripts\n\n| Script | Role |\n|---|---|\n| `b.py` | Writes |\n"
        part = delta("a", ARCHITECTURE, UPSERT, entry("## Scripts", "`a.py`"), after="| `a.py` | Reads |")
        for path, change, content, line, construct in (
            (STATE, self.CHANGE, "# State\n\n```\nx\n\n## Done\n", 3, "code block"),
            (STATE, self.CHANGE, f"{self.DONE}\n<!-- note\n", 5, "comment"),
            (STATE, self.CHANGE, "text\n\nDone\n----\n", 4, "underlined heading"),
            (STATE, self.CHANGE, "---\nstatus: open\n---\n", 3, "front matter"),
            (STATE, self.CHANGE, f"{self.DONE}\n ## More\n", 5, "indented heading"),
            (STATE, self.CHANGE, "<div>\n## Done\n", 2, "HTML tag"),
            (STATE, self.CHANGE, f"{self.DONE}a\rb\n", 4, "carriage return"),
            (STATE, self.CHANGE, "\ufeff# State\n", 1, "byte order mark"),
            (STATE, self.CHANGE, "text\n\n##Done\n", 3, "another spelling of the heading ## Done"),
            (STATE, self.CHANGE, f"{self.DONE}- **T-1** | open\n", 4, "another spelling of the entry T-1"),
            (ARCHITECTURE, part, f"{table}more\n", 6, "below a table"),
            (ARCHITECTURE, part, f"{table}\n| x | y |\n", 7, "row outside a table"),
            (PROGRESS, news(), "## Log\n\n    code\n", 3, "indented text"),
        ):
            with self.subTest(construct):
                conflicts = self.render({path: content.encode()}, [change]).conflicts
                self.assertEqual([item.reason for item in conflicts], ["structure-unclear"])
                self.assertRegex(conflicts[0].detail, rf"^line {line}: .*{construct}")

    def test_a_change_after_which_the_file_is_unclear_is_a_conflict(self) -> None:
        with_mark = "## Done\n\n- [T-1] | open\n-\n- [T-2] | open\n"
        below_text = "## Done\n\ntext\n- [T-1] | open\n-\n"
        before = "- [T-1] | open"
        for name, content, change in (
            ("new text above an underline", with_mark, done("a", "T-1") | {"before": before, "after": "T-1 | done"}),
            ("earlier text above an underline", below_text,
             delta("a", STATE, REMOVE, entry("## Done", "T-1"), before)),
            ("tag above the next entry", with_mark,
             done("a", "T-1") | {"before": before, "after": "- [T-1] | done\n<div>"}),
        ):
            with self.subTest(name):
                self.assert_conflict("structure-unclear", STATE, content, change)

    def test_every_complete_raw_block_is_hidden(self) -> None:
        for start, end in (("<pre>", "</pre>"), ("<SCRIPT>", "</script>"), ("<style a='b'>", "</style>"),
                           ("<textarea>", "</textarea>"), ("<?x", "?>"), ("<!DOCTYPE", ">"), ("<![CDATA[", "]]>")):
            block = f"{start}\n\n## Done\n- [T-1] | sample\n{end}\n"
            with self.subTest(start):
                self.assertEqual(self.text(STATE, f"{block}\n{self.DONE}", self.CHANGE), f"{block}\n{self.ADDED}")

    def test_marks_that_only_style_a_heading_do_not_hide_it(self) -> None:
        for heading in ("## **Done**", "## `Done`", "## [Done](done.md)", "## \\Done", "## Done\u00a0"):
            with self.subTest(heading):
                self.assert_conflict("structure-unclear", STATE, self.DONE.replace("## Done", heading), self.CHANGE)

    def test_a_code_block_behind_a_marker_and_a_tab_is_unclear(self) -> None:
        for prefix in ("-\t", "1.\t", "- *\t", "-\t- "):
            with self.subTest(prefix):
                self.assert_conflict("structure-unclear", STATE, f"{prefix}```\n    x\n    ```\n\n{self.DONE}",
                                     self.CHANGE)

    def test_common_lines_do_not_make_a_file_unclear(self) -> None:
        for name, text in {
            "blank line below a tag": "<details>\n<summary>More</summary>\n\n",
            "tag in a text": "a <b> text\n<https://a.b>\n",
            "divider below a divider": "***\n---\n", "divider below a quote": "> text\n---\n",
            "divider below a list": "- text\n---\n", "divider below a heading": "# State\n---\n",
        }.items():
            with self.subTest(name):
                self.assertEqual(self.text(STATE, text + self.DONE, self.CHANGE), text + self.ADDED)

    def test_an_entry_keeps_its_nested_entries_and_no_block_below_it(self) -> None:
        nested = f"{self.DONE}  - [T-1] | part of it\n"
        removal = delta("a", STATE, REMOVE, entry("## Done", "T-0"), "- [T-0] | open")

        self.assertEqual(self.text(STATE, nested, self.CHANGE), f"{nested}\n{self.CHANGE['after']}\n")
        for block in ("<!-- note -->\n", "```\ncode\n```\n"):
            with self.subTest(block):
                self.assertEqual(self.text(STATE, self.DONE + block, removal), f"## Done\n\n{block}")

    def test_a_rule_with_another_number_of_cells_begins_no_table(self) -> None:
        self.assert_conflict("anchor-missing", DECISIONS, "| Number | Title |\n|---|\n",
                             delta("a", DECISIONS, INSERT, "end", after=NEW_ROW))

    def test_the_key_of_a_decision_can_have_brackets_and_a_link(self) -> None:
        content = DECISIONS_TEXT.replace(LAST_ROW, NEW_ROW)
        for key in ("[0062]", "[0062](0062-exports.md)", "ADR-0062"):
            with self.subTest(key):
                self.assertEqual(self.text(DECISIONS, content, status(key)),
                                 content.replace("| Provisional |", "| Accepted |"))

    def test_a_decision_number_is_compared_without_brackets_and_link(self) -> None:
        plain = NEW_ROW
        for shown in ("[0062](0062-exports.md)", "[0062]", "**0062**"):
            linked = NEW_ROW.replace("| 0062 |", f"| {shown} |")
            for old, new in ((plain, linked), (linked, plain)):
                with self.subTest(old=old, new=new):
                    self.assert_conflict("anchor-repeated", DECISIONS, DECISIONS_TEXT.replace(LAST_ROW, old),
                                         delta("a", DECISIONS, INSERT, "end", after=new))
            with self.subTest("status", shown=shown):
                content = DECISIONS_TEXT.replace(LAST_ROW, linked)
                self.assertEqual(self.text(DECISIONS, content, status("0062")),
                                 content.replace("| Provisional |", "| Accepted |"))

    def test_another_line_separator_in_one_line_is_refused(self) -> None:
        row = delta("row", DECISIONS, INSERT, "end", after=NEW_ROW)
        part = delta("part", ARCHITECTURE, UPSERT, entry("## Scripts", "`a.py`"), after="| `a.py` | Reads |")
        parse = self.module().parse_deltas
        for mark in ("\r", "\v", "\f", "\x1c", "\x85", "\u2028", "\u2029"):
            for name, change in {
                "decision row": row | {"after": NEW_ROW.replace("Exports", f"a{mark}b")},
                "component row": part | {"after": f"| `a.py` | Reads{mark}| `b.py` | x |"},
                "identity": news(f"a{mark}b"), "anchor": news(anchor=f"## Log{mark}x"),
                "key": done("a", f"T{mark}1"), "source step": news() | {"source_step": f"a{mark}b"},
            }.items():
                with self.subTest(name, mark=ascii(mark)):
                    self.assert_refused("knowledge-delta-invalid", parse, recorded(change))
        with self.subTest("carriage return in a longer text"):
            self.assert_refused("knowledge-delta-invalid", parse, recorded(news(after="- a\r## Log")))

    def test_new_text_is_read_like_a_file(self) -> None:
        for text in ("- ```\n  ## Log\n  ```", "- step\n\n  ```\n  code\n  ```", "- a\n\n<!--\n## Log\n-->",
                     "1. ~~~\n   code\n   ~~~"):
            with self.subTest("accepted", text=text):
                try:
                    result = self.text(PROGRESS, PROGRESS_TEXT, news(after=text))
                except Refusal as error:
                    self.fail(error.reason)
                self.assertEqual(result, PROGRESS_TEXT.replace(OLD_NEWS, f"{text}\n\n{OLD_NEWS}"))
        parse = self.module().parse_deltas
        for text in ("<!-- hidden", "- a\n\n<pre>", "- a\n\n```\ncode\n    ```", "Log\n---", " ## Log",
                     "<div>\n## Log"):
            with self.subTest("refused", text=text):
                self.assert_refused("knowledge-delta-invalid", parse, recorded(news(after=text)))

    def test_long_lines_are_read_in_linear_time(self) -> None:
        for name, line in {"code mark": "`" * 150_000 + " `", "table rule": "| a |\n|" + "-" * 50_000 + "x"}.items():
            started = time.process_time()
            result = self.render({STATE: f"{line}\n\n{self.DONE}".encode(),
                                  ARCHITECTURE: f"## Scripts\n{line}\n".encode()},
                                 [self.CHANGE, delta("b", ARCHITECTURE, UPSERT, entry("## Scripts", "`a.py`"),
                                                     after="| `a.py` | Reads |")])
            with self.subTest(name):
                self.assertEqual(result.files[STATE].decode(), f"{line}\n\n{self.ADDED}")
                self.assertLess(time.process_time() - started, 1.5)


class AbsenceTests(KnowledgeCase):
    """Text is created only where no visible line can show it already, whatever its form is."""

    DONE, CHANGE, ADDED = StructureTests.DONE, StructureTests.CHANGE, StructureTests.ADDED
    # Each form shows the text T, except for marks, links and HTML that a reader does not see.
    FORMS = ("T <!-- x -->", "<!-- x --> T", "<b>T</b>", '<a id="t"></a>T', "[T][d]", '[T](x "a (b)")', "[T](<a b>)",
             "![](a.png) T", "**<i>T</i>**", "T&nbsp;", "T\u200b")

    def assert_unclear(self, path: str, content: str, change: dict[str, object], line: int) -> None:
        self.assert_conflict("structure-unclear", path, content, change)
        conflict, = self.render({path: content.encode()}, [change]).conflicts
        self.assertIn(f"line {line}: ", conflict.detail)

    def test_a_raw_block_hides_later_lines_only_from_the_first_column(self) -> None:
        for start, end in (("<!--", "-->"), ("<pre>", "</pre>"), ("<?x", "?>"), ("<![CDATA[", "]]>"),
                           ("<!DOCTYPE", ">"), ("<script>", "</script>")):
            live = "\n\n## Done\n\n- [T-1] | first\n\n"
            for name, content, line in (
                ("in an item", f"- a\n\n  {start}{live}  {end}\n", 3),
                ("below an item", f"- a\n  {start}{live}{end}\n", 2),
                ("on the line of an item", f"- {start}{live}{end}\n", 1),
                ("behind spaces", f"   {start}{live}{end}\n", 1),
                ("behind a tab", f"1.\t{start}{live}{end}\n", 1),
            ):
                with self.subTest(name, start=start):
                    self.assert_unclear(STATE, content, self.CHANGE, line)

    def test_text_behind_the_end_of_a_raw_block_is_unclear(self) -> None:
        for text, line in (("<!-- a --> [T-1] | open", 5), ("<!--\na\n--> [T-1] | open", 7), ("<pre></pre> [T-1]", 5)):
            with self.subTest(text):
                self.assert_unclear(STATE, f"{self.DONE}\n{text}\n", self.CHANGE, line)

    def test_a_line_that_may_belong_to_a_paragraph_can_be_underlined(self) -> None:
        for above in ("Plan for\n2027. Later work", "Plan for\n2) work", "text\n*", "text\n+\n2. work", "a\n  b",
                      "> a\nb", "# State\ntext"):
            for line in ("---", "===", "-"):
                content = f"{self.DONE}\n{above}\n{line}\n\nbody\n"
                with self.subTest(above=above, line=line):
                    self.assert_unclear(STATE, content, self.CHANGE, content.splitlines().index("body") - 1)

    def test_a_heading_in_a_list_or_a_quote_is_unclear(self) -> None:
        for content, line in (
            ("- ## Done\n  - [T-1] | open\n", 1), ("> ## Done\n> - [T-1] | open\n", 1), ("1. - ## Done\n", 1),
            ("- a\n\n    ## Done\n", 3), ("- Done\n  ---\n", 2), ("1. a\n\n   Done\n   ===\n", 4),
            ("> Done\n> ---\n", 1), (" > Done\n> ---\n", 1),
            (">\n\t> Done\n> ---\n", 2),
            ("- > Done\n  > ---\n", 2), ("> > ## Done\n", 1), ("<h2>Done</h2>\n", 1), ("a <h2 id='d'>Done</h2>\n", 1),
        ):
            with self.subTest(content):
                self.assert_unclear(STATE, content, self.CHANGE, line)

    def test_a_split_html_heading_is_unclear_at_its_opening_line(self) -> None:
        self.assert_unclear(STATE, "text <H2\n id='d'>Done</H2>\n\n" + self.DONE, self.CHANGE, 1)

    def test_a_target_with_a_disguised_closing_parenthesis_is_unclear(self) -> None:
        for closing in (r"\)", "&#41;", "&#x29;", "&rpar;", "%29", "）"):
            with self.subTest(closing):
                target = f"a{closing}b.md"
                self.assert_unclear(STATE, f"## [Done]({target})\n\n- old\n", self.CHANGE, 1)
                self.assert_unclear(STATE, f"## Done\n\n- [T-1 run]({target}) | open\n", self.CHANGE, 3)

    def test_a_code_mark_in_an_unclear_place_is_unclear(self) -> None:
        for name, content, line in (
            ("below another mark", "1) - a\n    ~~~\n   b\n\n   ~~~\n     ## Done\n   ~~~\n", 5),
            ("below a tag in an item", "- <details>\n  ```\n  - [T-1] | open\n  ```\n", 2),
            ("on a number in the text of an item", "- a\n  2. ~~~\n     x\n  - [T-1] | open\n  ~~~\n", 2),
            ("at an end that counts only in a list", "- a\n\n  ```\n\n    ```\n  - [T-1] | open\n\n  ```\n", 5),
            ("in one of two quotes", "1. a\n   > ```\n> ## Done\n> ```\n", 2),
        ):
            with self.subTest(name):
                self.assert_unclear(STATE, content, self.CHANGE, line)

    def test_a_table_without_a_border_at_the_left_is_unclear(self) -> None:
        content = f"{DECISIONS_TEXT}\nNumber | Status\n--- | ---\n0062 | Accepted\n"
        line = content.splitlines().index("--- | ---") + 1

        self.assert_unclear(DECISIONS, content, delta("a", DECISIONS, INSERT, "end", after=NEW_ROW), line)

    def test_the_detail_tells_when_a_line_belongs_to_the_result(self) -> None:
        content = "## Done\n\n- [T-1] | open\n-\n"
        change = self.CHANGE | {"before": "- [T-1] | open", "after": "T-1 | done"}

        conflict, = self.render({STATE: content.encode()}, [change]).conflicts

        self.assertRegex(conflict.detail, "in (its|the) result, line 4: an underlined heading")

    def test_a_heading_that_may_show_the_anchor_is_unclear(self) -> None:
        shown = [form.replace("T", "Done") for form in self.FORMS]
        for text in (*shown, "&#68;one", "D<b>one</b>", "Do<!-- x -->ne", "D**one**", "Done [^1]"):
            with self.subTest(text):
                self.assert_unclear(STATE, f"# State\n\n## {text}\n\n- [T-1] | open\n", self.CHANGE, 3)

    def test_an_entry_that_may_show_the_key_is_not_added_again(self) -> None:
        for form in self.FORMS:
            for key in ("T-1", "[T-1]", "T\u20111"):
                for mark in ("- ", "", "2. "):
                    content = f"{self.DONE}\n{mark}{form.replace('T', key)} | open\n"
                    with self.subTest(content):
                        result = self.render({STATE: content.encode()}, [self.CHANGE])
                        self.assertEqual(result.files[STATE].decode(), content)
                        self.assertEqual(len(result.conflicts), 1)

    def test_an_indented_entry_that_is_no_part_of_another_one_is_unclear(self) -> None:
        for above in ("- [T-0] | open\n\n -", "- [T-0] | open\ntext\n\n  -", "- [T-0] | open\n\n<!-- x -->\n\n  -",
                      "-\n  -", "-\n ", "- ---\n  -", "T-0 | open\n  -", "- a | b\n  --- | ---\n ", "3) a\n  -",
                      "- [d]: a.md\n ", "text\n2. a\n\n   -"):
            content = f"## Done\n\n{above} [T-1] | open\n"
            with self.subTest(above):
                self.assert_unclear(STATE, content, self.CHANGE, len(content.splitlines()))

    def test_a_decision_number_in_an_unknown_form_is_unclear(self) -> None:
        insert = delta("a", DECISIONS, INSERT, "end", after=NEW_ROW)
        shown = [form.replace("T", "0062") for form in self.FORMS]
        for cell in (*shown, "\\[0062\\]", "ADR 0062", "#0062", "ADR\u20110062", "0062 (draft)", "0061, 0062",
                     "&#48;062", "00<b>62</b>"):
            content = DECISIONS_TEXT.replace(LAST_ROW, NEW_ROW.replace("| 0062 |", f"| {cell} |", 1))
            for change in (insert, status("0062")):
                with self.subTest(cell=cell, operation=change["operation"]):
                    self.assert_unclear(DECISIONS, content, change, 7)

    def test_a_row_that_may_show_the_key_is_not_added_again(self) -> None:
        part = delta("a", ARCHITECTURE, UPSERT, entry("## Scripts", "`a.py`"), after="| `a.py` | Reads |")
        spec = delta("a", SPECS, UPSERT, entry("## Order", "062"),
                     after="| 16 | [062 — exports](062.md) | 061 | Planned |")
        for form in self.FORMS:
            for path, content, change in (
                (ARCHITECTURE, COMPONENTS_TEXT.replace("`scripts/search.py`", form.replace("T", "`a.py`")), part),
                (SPECS, SPECS_TEXT.replace("[061 — search](061-search.md) | 060, 062",
                                           form.replace("T", "062") + " | 060"), spec),
            ):
                with self.subTest(form, path=path):
                    result = self.render({path: content.encode()}, [change])
                    self.assertEqual(result.files[path].decode(), content)
                    self.assertEqual(len(result.conflicts), 1)

    def test_a_specification_that_names_another_one_is_not_taken_for_it(self) -> None:
        for number in ("\\0610", "&#48;610", "<b>0610</b>", "\\0610 and more", "#0610", "No. 0610"):
            row = f"| 16 | {number} | [062](062.md) | Planned |"
            change = delta("a", SPECS, UPSERT, entry("## Order", "062"), row, "| 16 | [062](062.md) | — | Planned |")
            content = SPECS_TEXT.replace(SEARCH_SPEC, row)
            with self.subTest(number):
                self.assert_unclear(SPECS, content, change, content.splitlines().index(row) + 1)

    def test_the_number_of_a_specification_can_follow_a_date_or_an_order(self) -> None:
        for first in ("2026-12-26", "<b>15</b>", "100a"):
            old, new = (f"| {first} | [062](062.md) | 061 | {state} |" for state in ("Planned", "Delivered"))
            change = delta("a", SPECS, UPSERT, entry("## Order", "062"), old, new)
            content = SPECS_TEXT.replace(SEARCH_SPEC, old)
            with self.subTest(first):
                self.assertEqual(self.text(SPECS, content, change), content.replace(old, new))

    def test_an_anchor_or_key_in_an_unknown_form_is_compared_too(self) -> None:
        for heading, key, name, line in (("## <b>Done</b>", "T-1", "T-1", 1), ("## Done", "<b>T-1</b>", "[T-1]", 3),
                                         ("## Done", "<b>T-1</b>", "T-1", 3)):
            change = delta("a", STATE, UPSERT, entry(heading, key), after=f"- {key} | done")
            with self.subTest(heading=heading, key=key, name=name):
                self.assert_unclear(STATE, f"## Done\n\n- {name} | open\n", change, line)

    def test_other_characters_that_look_the_same_are_unclear(self) -> None:
        self.assert_unclear(STATE, "## \uff24one\n\n- [T-1] | open\n", self.CHANGE, 1)
        self.assert_unclear(STATE, "## Done\n\n- [T-\uff11] | open\n", self.CHANGE, 3)
        for cell in ("0062[1]", "\uff10062"):
            content = DECISIONS_TEXT.replace(LAST_ROW, NEW_ROW.replace("| 0062 |", f"| {cell} |", 1))
            with self.subTest(cell):
                self.assert_unclear(DECISIONS, content, delta("a", DECISIONS, INSERT, "end", after=NEW_ROW), 7)

    def test_many_quotes_inside_each_other_are_unclear(self) -> None:
        self.assert_unclear(STATE, ">" * 5000 + " text\n", self.CHANGE, 1)

    def test_a_form_that_ends_a_block_or_an_item_clears_what_was_open(self) -> None:
        for name, content in {
            "a divider below code below text": "text\n```\ncode\n```\n---\n\n## Done\n",
            "code in an item below one with a tag": "- <b>a</b>\n\ntext\n\n- b\n  ```\n  c\n  ```\n\n## Done\n",
            "code in a quote of the section": "## Done\n\n> ```\n> T-1 | sample\n> ```\n",
        }.items():
            with self.subTest(name):
                self.assertEqual(self.text(STATE, content, self.CHANGE), f"{content}\n{self.CHANGE['after']}\n")

    def test_a_long_first_cell_is_read_in_linear_time(self) -> None:
        for name, cell in {"marks": "_" * 20_000, "marks behind a number": "0061" + "_" * 20_000 + "x"}.items():
            content = DECISIONS_TEXT.replace(LAST_ROW, f"| {cell} | Old |")
            started = time.process_time()
            result = self.text(DECISIONS, content, delta("a", DECISIONS, INSERT, "end", after=NEW_ROW))
            with self.subTest(name):
                self.assertIn(f"\n{NEW_ROW}\n", result)
                self.assertLess(time.process_time() - started, 1.5)

    def test_ordinary_text_beside_the_anchor_is_no_conflict(self) -> None:
        for name, content in {
            "other headings": "# Done\n\n### Done\n\n## Done in 2026\n\n## Not Done\n\n## `Done` and *more*\n\n"
                              + self.DONE,
            "tasks in notes": f"{self.DONE}- [T-2] | depends on T-1\n- [T-3](t-1.md) | see [T-1](t-1.md), <b>T-1</b>\n",
            "other keys": f"{self.DONE}- [T-10] | open\n- [T-1.2] | open\n- **T-11** | open\n- T-2 after T-1\n",
            "nested text": f"{self.DONE}  waits for\n  T-1 and T-2\n\n  - T-1 is part of it\n",
            "a comment in an entry": f"{self.DONE}  <!-- note on T-1 -->\n  more\n",
            "a divider below a list": f"1. a\n---\n\n7. b\n***\n\n- c\n---\n\n{self.DONE}",
            "a quote in a quote": f"> > text\n> > more\n\n{self.DONE}",
            "a quote with code": f"> text\n>\n> ```\n> ## Done\n> ```\n\n{self.DONE}",
        }.items():
            with self.subTest(name):
                self.assertEqual(self.text(STATE, content, self.CHANGE), f"{content}\n{self.CHANGE['after']}\n")
        with self.subTest("numbers in other cells"):
            content = DECISIONS_TEXT.replace("Search index ", "Replaces 0062 and [0062](x.md)")
            self.assertIn(f"\n{NEW_ROW}\n", self.text(DECISIONS, content,
                                                      delta("a", DECISIONS, INSERT, "end", after=NEW_ROW)))

    def test_the_shared_files_of_this_repository_accept_ordinary_changes(self) -> None:
        root = Path(__file__).resolve().parent.parent
        for base, name in itertools.product((root, root / "templates"), ALLOWED):
            if not (base / name).is_file():
                continue
            content = (base / name).read_bytes().decode()
            headings = sorted({line for line in content.splitlines() if line.startswith("## ") and "`" not in line})
            if name == DECISIONS:
                changes = [delta("a", name, INSERT, "end", after=NEW_ROW.replace("0062", "9999"))]
            elif name == STATE:
                changes = [delta("a", name, UPSERT, entry(heading, "T-1"), after="- [T-1] | open")
                           for heading in headings]
            else:
                changes = [delta("a", name, INSERT, heading, after="- new") for heading in headings]
            self.assertTrue(changes, f"{base / name} has no heading for a change")
            for change in changes:
                with self.subTest(base=base.name, path=name, anchor=change["anchor"]):
                    self.text(name, content, change)

    def test_generated_files_are_read_as_a_markdown_parser_reads_them(self) -> None:
        """The stored lines of headings and the numbers of visible sections and entries come from a parser."""
        fixture = Path(__file__).resolve().parent.parent / "tests/fixtures/knowledge-markdown/structures.json"
        for document in json.loads(fixture.read_text(encoding="utf-8"))["documents"]:
            content = document["text"]
            with self.subTest(content):
                result = self.render({STATE: content.encode()}, [self.CHANGE])
                self.assertEqual(not result.conflicts, document["written"], result.conflicts)
                self.assertEqual(result.files[STATE].decode(),
                                 self.expected(document) if document["written"] else content)

    def expected(self, document: dict[str, Any]) -> str:
        """Return a file with the new entry at the end of its one section, or in a new one."""
        self.assertEqual((document["sections"], document["entries"]), (int(document["done"] is not None), 0))
        lines, new = document["text"].removesuffix("\n").split("\n"), str(self.CHANGE["after"])
        if document["done"] is None:
            return "\n".join([*lines, *([""] if lines[-1].strip() else []), "## Done", "", new, ""])
        stop = next((line for line, level in document["headings"] if line > document["done"] and level <= 2),
                    len(lines))
        while not lines[stop - 1].strip():
            stop -= 1
        below = lines[stop:]
        ending = "\n" if not below or document["text"].endswith("\n") else ""
        return "\n".join([*lines[:stop], "", new, *([""] if below and below[0].strip() else []), *below]) + ending


# Renders from standard input, fails on any file, process or network access, and prints a digest.
ISOLATED = """
import base64, hashlib, json, sys
sys.path.insert(0, sys.argv[1])
import delivery_knowledge
document = json.load(sys.stdin)
files = {path: base64.b64decode(value) for path, value in document["files"].items()}
data = json.dumps(document["deltas"]).encode()
def stop(event, arguments):
    if event.split(".")[0] in {"open", "os", "shutil", "socket", "subprocess", "tempfile"}:
        raise RuntimeError(event)
sys.addaudithook(stop)
result = delivery_knowledge.render(files, delivery_knowledge.parse_deltas(data))
print(hashlib.sha256(repr((list(result.files.items()), result.conflicts)).encode()).hexdigest())
"""


class PurityTests(KnowledgeCase):
    """The result depends only on the given contents and changes."""

    FILES = {STATE: STATE_TEXT.encode(), PROGRESS: PROGRESS_TEXT.encode(), DECISIONS: DECISIONS_TEXT.encode(),
             SPECS: SPECS_TEXT.encode(), ARCHITECTURE: COMPONENTS_TEXT.encode()}
    CHANGES = [news("top"), news("bottom", "end"), done("done", "T-1"), status(), news("conflict", "## Absent"),
               delta("row", DECISIONS, INSERT, "end", after=NEW_ROW)]

    def test_repeated_rendering_gives_identical_bytes_and_keeps_its_input(self) -> None:
        files = dict(self.FILES)

        first, second = self.render(files, self.CHANGES), self.render(files, self.CHANGES)

        self.assertEqual((first.files, first.conflicts), (second.files, second.conflicts))
        self.assertEqual([item.id for item in first.conflicts], ["conflict"])
        self.assertEqual(files, self.FILES)
        self.assertIsNot(first.files, files)
        self.assertEqual(first.files[ARCHITECTURE], self.FILES[ARCHITECTURE])

    def test_rendering_uses_no_file_and_no_property_of_its_process(self) -> None:
        self.module()
        request = json.dumps({"files": {path: base64.b64encode(data).decode() for path, data in self.FILES.items()},
                              "deltas": {"schema_version": 1, "entries": self.CHANGES}})
        results = set()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            for directory, settings in ((first, {"LC_ALL": "C", "TZ": "UTC", "PYTHONHASHSEED": "1"}),
                                        (second, {"LC_ALL": "en_US.UTF-8", "TZ": "Asia/Tokyo", "PYTHONHASHSEED": "2"})):
                run = subprocess.run([sys.executable, "-B", "-c", ISOLATED, str(Path(__file__).resolve().parent)],
                                     cwd=directory, env={"PATH": os.defpath, **settings}, input=request, text=True,
                                     capture_output=True, timeout=60)
                self.assertEqual(run.returncode, 0, run.stderr)
                results.add(run.stdout)
                self.assertEqual(os.listdir(directory), [])
        self.assertEqual(len(results), 1)


class RelocationTests(KnowledgeCase):
    """Links to an archived task and its specification in the rendered files."""

    TASK, SPEC = ".ai/tasks/todo/task-061-search", ".ai/specs/061-search.md"
    ARCHIVED_TASK, ARCHIVED_SPEC = ".ai/tasks/completed/task-061-search", ".ai/specs/completed/061-search.md"
    LEDGER = ".ai/tasks/completed/task-002-names/state.md"
    LINKS = """# Current

[State](../tasks/todo/task-061-search/state.md#notes) and [directory](<../tasks/todo/task-061-search/> "Task")
[Specification](../specs/061-search.md?plain=1), [other](../specs/062-exports.md), [gone](../absent.md)
`[code](../tasks/todo/task-061-search/state.md)`

[reference]: ../tasks/todo/task-061-search/plan.md

```
[example](../tasks/todo/task-061-search/state.md)
```

## Historical

[Earlier](../tasks/todo/task-061-search/state.md)
"""

    def contents(self) -> dict[str, bytes]:
        from finalization_archive import IDENTITY_LEDGER_HEADING
        ledger = (f"# Names\n\n{IDENTITY_LEDGER_HEADING}\n\n| File | Lines | Count |\n|---|---|---|\n"
                  f"| `{self.SPEC}` | 3, 5 | `T-01` × 2 |\n\n### Next\n`{self.SPEC}`\n")
        return {STATE: self.LINKS.encode(), ARCHITECTURE: self.LINKS.replace("\n", "\r\n").encode(),
                SPECS: b"| 15 | [061](061-search.md) |\n", PROGRESS: self.LINKS.encode(), self.LEDGER: ledger.encode()}

    def relocation(self, *, move_spec: bool = True, existing: Iterable[str] | None = None) -> Any:
        archive = importlib.import_module("finalization_archive")
        self.assertTrue(hasattr(archive, "Relocation"), "links of given contents cannot be relocated")
        if existing is None:
            existing = (f"{self.TASK}/state.md", f"{self.TASK}/plan.md", self.SPEC)
        return archive.Relocation(self.TASK, self.ARCHIVED_TASK, self.SPEC,
                                  self.ARCHIVED_SPEC if move_spec else self.SPEC, frozenset(existing))

    def archived(self, contents: dict[str, bytes], *, move_spec: bool) -> dict[str, bytes]:
        """Return the contents after the plans that Finalization makes for files on disk."""
        from finalization_archive import pointer_plans
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            moved = {name: b"" for name in (f"{self.TASK}/state.md", f"{self.TASK}/plan.md", self.SPEC)}
            for relative, data in {**contents, **moved}.items():
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                (root / relative).write_bytes(data)
            journal = {"task_original": str(root / self.TASK), "spec_original": str(root / self.SPEC),
                       "snapshot_path": str(root / "snapshot")}
            plans = pointer_plans(root, journal, root / self.ARCHIVED_TASK, root / self.ARCHIVED_SPEC, move_spec)
        return contents | {plan["path"]: plan["after_text"].encode() for plan in plans}

    def test_links_become_the_same_as_in_the_archive_step(self) -> None:
        contents = self.contents()
        for move_spec in (True, False):
            with self.subTest(move_spec=move_spec):
                expected = self.archived(contents, move_spec=move_spec)
                changed = {path for path in contents if expected[path] != contents[path]}
                self.assertEqual(changed, {STATE, ARCHITECTURE} | ({SPECS, self.LEDGER} if move_spec else set()))

                result = self.render(contents, [], relocation=self.relocation(move_spec=move_spec))

                self.assertEqual((result.files, result.conflicts), (expected, ()))

    def test_links_in_new_entries_are_relocated_after_the_changes(self) -> None:
        contents = {STATE: STATE_TEXT.encode()}
        change = done("done", "T-1") | {"after": "- [T-1](../tasks/todo/task-061-search/state.md) | completed"}

        result = self.render(contents, [change], relocation=self.relocation())

        self.assertEqual(result.files[STATE].decode(),
                         self.text(STATE, STATE_TEXT, change).replace("tasks/todo", "tasks/completed"))

    def test_a_review_binds_the_file_before_its_links_are_relocated(self) -> None:
        text = "- [Search](../tasks/todo/task-061-search/state.md)"
        original = delta("a", ARCHITECTURE, INSERT, "## Absent", after=text)
        reviewed = self.text(ARCHITECTURE, COMPONENTS_TEXT, original | {"anchor": "## Flow"})

        approved = replacement(original, sha256(reviewed.encode()), anchor="## Flow")

        result = self.render({ARCHITECTURE: COMPONENTS_TEXT.encode()}, [original], [approved],
                             relocation=self.relocation())

        self.assertEqual(result.conflicts, ())
        self.assertEqual(result.files[ARCHITECTURE].decode(), reviewed.replace("tasks/todo", "tasks/completed"))

    def test_a_link_to_an_absent_file_of_the_task_is_refused(self) -> None:
        relocation = self.relocation(existing=[f"{self.TASK}/plan.md", self.SPEC])

        with self.assertRaises(Refusal) as refused:
            self.render(self.contents(), [], relocation=relocation)

        self.assertEqual(refused.exception.check, "archive-link-broken")

    def test_two_identity_ledgers_are_refused_as_in_the_archive_step(self) -> None:
        contents = self.contents()
        contents[".ai/tasks/completed/task-003-other/state.md"] = contents[self.LEDGER]
        with self.assertRaises(Refusal) as refused:
            self.archived(contents, move_spec=True)
        self.assertEqual(refused.exception.check, "identity-ledger-invalid")

        with self.assertRaises(Refusal) as refused:
            self.render(contents, [], relocation=self.relocation())

        self.assertEqual(refused.exception.check, "identity-ledger-invalid")
        self.assertEqual(self.render(contents, [], relocation=self.relocation(move_spec=False)).files,
                         self.archived(contents, move_spec=False))

    def test_a_link_file_that_is_not_utf_8_is_refused(self) -> None:
        with self.assertRaises(Refusal) as refused:
            self.render({".ai/README.md": b"\xff"}, [], relocation=self.relocation())

        self.assertEqual(refused.exception.check, "input-unreadable")

    def test_files_that_are_already_archived_count_as_existing(self) -> None:
        contents = self.contents()
        existing = [f"{self.ARCHIVED_TASK}/state.md", f"{self.ARCHIVED_TASK}/plan.md", self.ARCHIVED_SPEC]

        self.assertEqual(self.render(contents, [], relocation=self.relocation(existing=existing)).files,
                         self.archived(contents, move_spec=True))


if __name__ == "__main__":
    unittest.main()
