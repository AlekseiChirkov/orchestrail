#!/usr/bin/env python3
"""Offline checks for the proof of an accepted finalization from retained evidence."""
from __future__ import annotations

import ast
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
import copy
from dataclasses import asdict, replace
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from functools import partial
import hashlib
import importlib.util
import inspect
from itertools import combinations, count, product
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from typing import Any, NamedTuple
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from delivery_cleanup import MANIFEST, MANIFEST_LIMIT, described
from delivery_closure import accepted_finish, marker_is_complete
from delivery_controller import Checkpoints
from delivery_git import Pull, commit_tree
from delivery_knowledge import parse_deltas, parse_replacements, preview, render
from delivery_state import Blocked, Lease, load_filed_record, record_digest
from delivery_workspace import save_workspace
from finalization_archive import identity, journal_path
from finalization_record import build_record, record_path, write_record
from finalization_support import Refusal, digest, edit_current_state, encoded, normalized_state
import recovery_decision
import recovery_runtime

MODULE = SCRIPTS / "retro_closure.py"
READ_LIMIT = 8 * 1024 * 1024
JOURNAL_LIMIT = 4 * 1024 * 1024
TASK = "007-sample"
SPEC = ".ai/specs/007-sample.md"
ARCHIVED_SPEC = ".ai/specs/completed/007-sample.md"
ARCHIVED_TASK = f".ai/tasks/completed/{TASK}"
CREATED = "2026-06-01T10:00:00.250000+00:00"
LAST_OBSERVATION = "2026-06-01T12:00:00Z"
AFTER_FINISH = "2026-06-02T08:00:00Z"
STARTING_TIP = "c" * 40
PINNED_TIP = "d" * 40
ABSENT = object()  # a field that the written record does not have
EARLIER = {"testing_policy": ABSENT, "checkout": ABSENT}  # the record of a controller that wrote neither
EDGES = ("0001-01-01T00:00:00+10:00", "9999-12-31T23:59:59-10:00")  # in UTC no datetime can hold them
DRAFT_DIGEST, REVIEWED_DIGEST = "3" * 64, "7" * 64
ORIGINAL_STATE = f"""spec_path: {SPEC}
contract_version: 0.9.0

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Notes
Retained text.
"""
PROOF_FIELDS = {"schema_version", "kind", "project_id", "task_id", "mode", "spec_path", "task_path",
                "finish", "facts", "delivery", "parent_run", "corrections", "evidence"}
REASONS = {"finish_response_missing", "finish_not_complete", "dry_run_response", "journal_missing",
           "journal_changed", "journal_invalid", "journal_incomplete", "outcome_mismatch",
           "state_missing", "state_changed", "marker_incomplete", "record_invalid", "identity_mismatch",
           "receipt_missing", "correction_invalid", "evidence_unavailable"}
Json = dict[str, Any]


def load_module(path: Path) -> ModuleType | None:
    """Load a script by path, or None while its file does not exist."""
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a data class looks up its own module
    spec.loader.exec_module(module)
    return module


closure = load_module(MODULE)
helper: Any = load_module(SCRIPTS / "phase-finalize.py")


def as_bytes(document: Any) -> bytes:
    return (json.dumps(document, sort_keys=True) + "\n").encode()


def read_bytes(path: str | Path) -> bytes:
    """Read one bounded regular file as a private caller does, without following a link."""
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "rb") as stream:
        data = stream.read(READ_LIMIT + 1)
    if len(data) > READ_LIMIT:
        raise OSError("the file exceeds the read limit")
    return data


def attempt(number: int) -> Json:
    return {"attempt_id": f"attempt-{number}", "operation_id": "verification", "checkpoint": "applied",
            "repository": "/repository", "argv": ["check", str(number)], "exit_code": 0, "stdout": "",
            "stderr": "", "observed_at": "2026-06-01T11:00:00Z", "provenance": "recorded by the session",
            "source_tips": {}}


def pull(number: int) -> Json:
    return {"repository": "sample/project", "number": number, "branch": f"feat/part-{number}",
            "base": "main", "head": f"{number:040x}", "draft": False, "state": "merged",
            "merge_commit": f"{number + 100:040x}", "merged_at": "2026-06-01T09:00:00Z"}


class Project:
    """One synthetic project: a finished checkout, a second checkout and the common directory."""

    def __init__(self, base: Path) -> None:
        self.base = base
        self.root, self.second, self.common = base / "first", base / "second", base / "common"
        self.original_task = self.root / ".ai/tasks/todo" / TASK
        self.task = self.root / ARCHIVED_TASK
        self.state = self.task / "state.md"
        self.journal = journal_path(self.root, identity(self.root, self.original_task))
        self.response = base / "responses/finish.json"
        self.document = self.new_journal()
        self.final_state = edit_current_state(ORIGINAL_STATE, spec=ARCHIVED_SPEC, phase="complete")

    def new_journal(self) -> Json:
        outcomes = {name: "complete" for name in ("validation", "integration", "checkout", "cleanup", "archival")}
        outcomes |= {name: "attested" for name in ("knowledge", "audit", "verification")}
        outcomes |= {"recovery": "verified", "spec_archival": "complete", "deployment": "unverified"}
        return {
            "schema_version": 1, "id": self.journal.parent.name, "project_root": str(self.root),
            "task_original": str(self.original_task), "task_current": str(self.task),
            "spec_original": str(self.root / SPEC), "spec_current": str(self.root / ARCHIVED_SPEC),
            "snapshot_path": str(self.journal.parent / "snapshot"),
            "manifest": {"task_files": {"state.md": digest(ORIGINAL_STATE.encode())}, "task_directories": [],
                         "spec_sha256": digest(b"# Sample\n")},
            "original_state_sha256": digest(normalized_state(ORIGINAL_STATE)),
            "authorization": {"invocation": "phase-finalize", "task_path": str(self.original_task), "cleanup": True},
            "created_at": CREATED, "complete": True, "repositories": [], "actions": [], "outcomes": outcomes,
            "knowledge_files": [], "archive_intent": {"move_spec": True, "current_links": [], "moving_links": []},
            "knowledge_changes": [{"path": ".ai/memory/state.md", "before_sha256": "1" * 64,
                                   "after_sha256": "2" * 64}],
            "command_attempts": [attempt(1), attempt(2)], "recovery_actions": [], "operations": {},
            "attestations": {"audit": {"observed_at": LAST_OBSERVATION, "provenance": "independent reviewer"}},
            "action_receipts": [self.action_receipt()], "action_history": [[self.action_receipt()]],
            "recovery": [{"repository": str(self.root), "closure_verified": True,
                          "verified_at": "2026-06-01T10:20:00.5+00:00"}],
            "remote_rebindings": [], "knowledge_rendered_at": "2026-06-01T10:30:00.5+00:00",
            "knowledge_change_provenance": {"observed_at": "2026-06-01T11:30:00Z", "provenance": "reviewer",
                                            "source_tips": {}},
        }

    @staticmethod
    def action_receipt() -> Json:
        return {"id": "local-delete-1", "kind": "local-delete", "repository": "/repository", "satisfied": True,
                "actual": None, "observed_at": "2026-06-01T10:40:00.5+00:00",
                "provenance": "fresh read-only Git postcondition"}

    def restore(self) -> None:
        """Write the finished checkout again after a test changed it."""
        shutil.rmtree(self.base)
        self.write(self.journal, encoded(self.document))
        for root in (self.root, self.second):
            self.write(root / ARCHIVED_TASK / "state.md", self.final_state)
        self.write(self.response, encoded(self.answer()))

    @staticmethod
    def write(path: Path, data: bytes) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def answer(self, command: str = "finish", status: str = "complete", **journal_changes: Any) -> Json:
        """Return what the real helper prints for the journal that is on disk."""
        journal = {**copy.deepcopy(self.document), **journal_changes}
        spec = Path(journal["spec_current"])
        current = {"repositories": journal["repositories"], "actions": journal["actions"]}
        return helper.response(command, status, self.root, Path(journal["task_current"]), spec, self.journal,
                               current, journal)

    def write_journal(self, **changes: Any) -> None:
        """Replace the journal and the response, so that both still name the same bytes."""
        self.write(self.journal, encoded({**self.document, **changes}))
        self.write(self.response, encoded(self.answer(**changes)))

    def write_response(self, **changes: Any) -> None:
        self.write(self.response, encoded({**self.answer(), **changes}))

    def candidate(self, **changes: Any) -> Json:
        return {"project_id": "sample-project", "task_id": "sample-task", "mode": "standalone",
                "response": str(self.response), "delivery_record": None, "journal": str(self.journal),
                "state": str(self.state), "archives": [], "parent_run": None, "corrections": [], **changes}

    def archive(self, stamp: str = "20260603T080000Z", *, worktree: Path | None = None,
                journal: bytes | None = None) -> Path:
        """Keep the evidence of the first checkout as the worktree cleanup does."""
        directory = self.common / "orchestrail-archive" / ("a" * 64) / stamp
        name = self.journal.relative_to(self.root).as_posix()
        kept = self.write(directory / name, self.journal.read_bytes() if journal is None else journal)
        manifest = {"schema_version": 1, "worktree": str(worktree or self.root), "files": [described(kept, name)]}
        self.write(directory / MANIFEST, (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode())
        return directory

    def relocated(self, *archives: Path, **changes: Any) -> Json:
        """Remove the first checkout and point to the archives and the second checkout."""
        shutil.rmtree(self.root)
        return self.candidate(state=str(self.second / ARCHIVED_TASK / "state.md"),
                              archives=[str(path) for path in archives], **changes)

    # Managed delivery

    def receipts(self, finish: Json | None = None, outcome: str = "published") -> list[Json]:
        """Return the receipts of a whole delivery. The finalization receipt is what the controller accepts."""
        accepted = accepted_finish(self.root, self.answer()) if finish is None else finish
        task = str(self.original_task)
        merges = [{**pull(number), "accepted_target": pull(number)["merge_commit"],
                   "observed_target": pull(number)["merge_commit"], "retarget": None} for number in (1, 2)]
        stack = [self.entry(1, "main", STARTING_TIP, []),
                 self.entry(2, "feat/part-1", pull(1)["head"], [[1, pull(1)["head"]]])]
        retarget = {name: value for name, value in {**stack[1]["pull"], "base": "main"}.items()
                    if name not in ("merge_commit", "merged_at")}
        merges[1]["retarget"] = retarget
        readiness = {"command": "pre-review", "status": "ready",
                     "resolution": {"task_path": task, "spec_path": str(self.root / SPEC)},
                     "repositories": [{"path": str(self.root), "base_branch": "main",
                                       "candidates": [self.ready_candidate(entry) for entry in stack]}]}
        draft = {"spec": SPEC, "original_digest": DRAFT_DIGEST}
        rows = [("draft", {**draft, "original_blob": None, "write": {"before": DRAFT_DIGEST, "after": REVIEWED_DIGEST}},
                 {**draft, "verdict": "READY FOR DEVELOPMENT", "reviewed_digest": REVIEWED_DIGEST,
                  "review_evidence": "independent review", "admitted_paths": []}),
                ("development", {"spec": SPEC, "reviewed_digest": REVIEWED_DIGEST, "base": "main",
                                 "draft_receipt": "independent review"},
                 {"task": task, "stack": stack, "readiness": readiness}),
                *(("integration", {"number": merge["number"], "head": merge["head"],
                                   "original_base": entry["pull"]["base"], "destination": "main",
                                   "target_tip": tip, "expected_tree": "b" * 40,
                                   **({} if merge["retarget"] is None else {"retarget": dict(retarget)})}, merge)
                  for merge, entry, tip in zip(merges, stack, (STARTING_TIP, merges[0]["merge_commit"]))),
                ("finalization", {"task": task, "target_tip": merges[1]["merge_commit"], "destination": "main"},
                 accepted),
                ("closure", *self.closure(outcome))]
        return [{"stage": stage, "intent": intent, "evidence": evidence} for stage, intent, evidence in rows]

    @staticmethod
    def entry(number: int, base: str, point: str, predecessors: list[Any]) -> Json:
        opened = {**pull(number), "base": base, "state": "open", "merge_commit": None, "merged_at": None}
        return {"pull": opened, "point": point, "target": "main", "predecessors": predecessors,
                "changes": [[f"part-{number}.txt", ["100644", "a" * 40]]]}

    @staticmethod
    def ready_candidate(entry: Json) -> Json:
        opened = entry["pull"]
        return {"pr": f"https://github.com/sample/project/pull/{opened['number']}", "branch": opened["branch"],
                "original_tip": opened["head"], "base_commit": entry["point"],
                "pr_receipt": {"state": "OPEN", "base_ref": opened["base"], "head_sha": opened["head"]}}

    @staticmethod
    def closure(outcome: str) -> tuple[Json, Json]:
        """Return the intent and the evidence of a closure."""
        if outcome != "published":
            return {"tip": PINNED_TIP, "delta": []}, {"outcome": outcome, "tip": PINNED_TIP}
        final = pull(3)
        publication = {"branch": final["branch"], "base": "main", "repository": "sample/project",
                       "parent": PINNED_TIP, "tree": "b" * 40}
        intent = {"tip": PINNED_TIP, "delta": [{"path": SPEC, "before": ["100644", "a" * 40], "after": None},
                                                {"path": ARCHIVED_SPEC, "before": None, "after": ["100644", "a" * 40]}],
                  "publication": publication, "head": final["head"],
                  "merge": {"number": 3, "head": final["head"], "tip": PINNED_TIP, "tree": "b" * 40}}
        return intent, {"outcome": outcome, **final, "live_tip": "e" * 40}

    def terminal(self, receipts: list[Json], **changes: Any) -> Json:
        evidence = {row["stage"]: row["evidence"] for row in receipts}
        merged = [row["evidence"] for row in receipts if row["stage"] == "integration"]
        last = evidence.get("closure", {})
        merged += [last] if last.get("outcome") == "published" else []
        return {"outcome": "complete", "stage": "complete", "target": "main", "repository": "sample/project",
                "spec_original": SPEC, "spec_current": ARCHIVED_SPEC, "task_original": str(self.original_task),
                "task_current": str(self.task), "starting_tip": STARTING_TIP,
                "integration_tip": f"{102:040x}",
                "pull_requests": [{"url": f"https://github.com/sample/project/pull/{row['number']}",
                                   "head": row["head"], "merge_commit": row["merge_commit"]} for row in merged],
                "finalization": "complete", "deployment": "unverified", "closure": last, "decisions": [],
                "recovered_errors": [], **changes}

    def record(self, receipts: list[Json], *, stage: str = "complete", spec: str = SPEC,
               name: str | None = None, **changes: Any) -> Path:
        """Write a delivery record under the file name that its identity gives."""
        who = {"origin": "sample/project", "repository_id": 7, "spec": spec, "base": "main"}
        document = {"schema_version": 1, "identity": who, "root": str(self.root), "starting_tip": STARTING_TIP,
                    "original_digest": DRAFT_DIGEST, "original_blob": None, "testing_policy": "off",
                    "stage": stage, "intent": None, "receipts": receipts, "pending_provider_effects": {},
                    "provider_retry_deadlines": {}, "checkout": ".", "spec_current": ARCHIVED_SPEC, **changes}
        document = {name: value for name, value in document.items() if value is not ABSENT}
        key = digest(json.dumps(who, sort_keys=True, separators=(",", ":")).encode())
        return self.write(self.common / "orchestrail-delivery" / (name or f"{key}.json"), as_bytes(document))

    def delivered(self, outcome: str = "published") -> Path:
        receipts = self.receipts(outcome=outcome)
        return self.record(receipts, terminal_report=self.terminal(receipts))

    def managed(self, record: Path, **changes: Any) -> Json:
        return self.candidate(mode="managed", response=None, delivery_record=str(record), **changes)

    def correction(self, **changes: Any) -> Json:
        return {"correction_id": "correction-1", "decision": "defect",
                "finish_revision": digest(self.journal.read_bytes()), "authority": "project owner",
                "evidence_digest": "4" * 64, "recorded_at": AFTER_FINISH, **changes}


class ClosureCase(unittest.TestCase):
    project: Project

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        # A link in the path of the temporary directory would be refused as an unsafe project path.
        base = Path(temporary.name).resolve() / "base"
        base.mkdir()
        cls.project = Project(base)

    def setUp(self) -> None:
        self.assertIsNotNone(closure, "scripts/retro_closure.py does not exist")
        self.project.restore()

    def verify(self, candidate: Json, reader: Callable[[Any], bytes] = read_bytes) -> Json:
        result = closure.verify_candidate(candidate, reader)
        self.assertEqual(result.keys(), {"status", "reasons", "proof"})
        self.assertEqual(result["reasons"], sorted(set(result["reasons"])))
        self.assertLessEqual(set(result["reasons"]), REASONS)
        return result

    def proof(self, candidate: Json) -> Json:
        result = self.verify(candidate)
        self.assertEqual((result["status"], result["reasons"]), ("verified", []))
        return result["proof"]

    def assert_unresolved(self, candidate: Json, reason: str,
                          reader: Callable[[Any], bytes] = read_bytes) -> None:
        self.assertEqual(self.verify(candidate, reader),
                         {"status": "unresolved", "reasons": [reason], "proof": None})

    def kinds(self, proof: Json) -> list[str]:
        return sorted(fact["kind"] for fact in proof["facts"])


class StandaloneFinishTests(ClosureCase):
    def test_accepted_response_gives_one_proof_with_the_journal_digest(self) -> None:
        proof = self.proof(self.project.candidate())
        self.assertEqual(proof["finish"]["revision"], hashlib.sha256(self.project.journal.read_bytes()).hexdigest())
        self.assertEqual(proof["finish"]["source_digest"], digest(self.project.response.read_bytes()))
        self.assertEqual(self.kinds(proof), ["closure", "command_attempt", "command_attempt"])
        self.assertEqual(proof["delivery"], {"status": "not_managed", "reason": None})

    def test_answer_that_the_helper_repeats_for_a_complete_journal_is_accepted(self) -> None:
        self.project.write(self.project.response, encoded({**self.project.answer(), "actions": []}))
        self.assertEqual(self.proof(self.project.candidate())["task_id"], "sample-task")

    def test_dry_run_of_a_completed_journal_is_no_finish(self) -> None:
        answer = self.project.answer(status="ready")
        self.assertIs(answer["complete"], True)
        self.project.write(self.project.response, encoded(answer))
        self.assert_unresolved(self.project.candidate(), "dry_run_response")

    def test_answers_that_accept_no_finish_are_refused(self) -> None:
        blocked = {"schema_version": 1, "command": "finish", "status": "blocked", "complete": False,
                   "failures": [{"check": "journal-locked", "reason": "Another writer holds the journal"}]}
        cases = {"inspection": self.project.answer("inspect", "ready"),
                 "archival": self.project.answer("archive", "archived"),
                 "blocked": blocked,
                 "complete is no boolean": {**self.project.answer(), "complete": 1},
                 "not complete": {**self.project.answer(), "complete": False}}
        for name, answer in cases.items():
            with self.subTest(name):
                self.project.write(self.project.response, encoded(answer))
                self.assert_unresolved(self.project.candidate(), "finish_not_complete")

    def test_tracked_finalization_record_alone_is_no_finish(self) -> None:
        record = build_record(TASK, "finish", digest(self.project.journal.read_bytes()), [], [],
                              recorded_at=LAST_OBSERVATION)
        path = self.project.write(record_path(self.project.root, TASK), encoded(record))
        self.assert_unresolved(self.project.candidate(response=str(path)), "finish_not_complete")
        self.assert_unresolved(self.project.candidate(response=None), "finish_response_missing")

    def test_archived_task_in_validation_is_no_finish(self) -> None:
        open_journal = {"complete": False}
        state = edit_current_state(ORIGINAL_STATE, spec=ARCHIVED_SPEC, phase="in-progress")
        self.project.write(self.project.state, state)
        self.project.write_journal(**open_journal)
        with self.subTest("the finish was never accepted"):
            self.assert_unresolved(self.project.candidate(), "finish_not_complete")
        with self.subTest("a response names the open journal"):
            self.project.write(self.project.response,
                               encoded({**self.project.answer(**open_journal), "complete": True}))
            self.assert_unresolved(self.project.candidate(), "journal_incomplete")
        with self.subTest("the validation phase is open behind a complete marker"):
            self.project.restore()
            text = self.project.final_state.decode().replace("- validation: complete", "- validation: in-progress")
            self.project.write(self.project.state, text.encode())
            self.assert_unresolved(self.project.candidate(), "state_changed")

    def test_marker_and_journal_without_a_response_stay_unresolved(self) -> None:
        self.assertTrue(marker_is_complete(self.project.state.read_text(encoding="utf-8")))
        self.assertIs(json.loads(self.project.journal.read_bytes())["complete"], True)
        self.assert_unresolved(self.project.candidate(response=None), "finish_response_missing")
        self.project.response.unlink()
        self.assert_unresolved(self.project.candidate(), "finish_response_missing")

    def test_unreadable_response_documents_are_refused(self) -> None:
        valid = self.project.answer()
        cases = {"empty": b"", "no JSON": b"{", "no object": b"[]\n", "no text": b"\xff\xfe",
                 "duplicate key": b'{"command": "finish", ' + as_bytes(valid)[1:],
                 "constant": as_bytes({**valid, "extra": float("nan")}),
                 "nesting": b'{"extra": ' + b"[" * 200_000 + b"]" * 200_000 + b"}",
                 "unknown version": encoded({**valid, "schema_version": 2}),
                 "missing version": encoded({key: valid[key] for key in valid if key != "schema_version"})}
        for name, data in cases.items():
            with self.subTest(name):
                self.project.write(self.project.response, data)
                self.assert_unresolved(self.project.candidate(), "record_invalid")

    def test_response_that_differs_from_the_journal_is_refused(self) -> None:
        manifest = {**self.project.document["manifest"], "spec_sha256": "5" * 64}
        resolution = self.project.answer()["resolution"]
        cases = [("outcome_mismatch", {"manifest": manifest}), ("outcome_mismatch", {"knowledge_changes": []}),
                 ("outcome_mismatch", {"outcomes": {**self.project.document["outcomes"], "deployment": "attested"}}),
                 ("journal_changed", {"revision": "6" * 64}), ("journal_changed", {"revision": "absent"}),
                 ("identity_mismatch", {"resolution": None})]
        cases += [("identity_mismatch", {"resolution": {**resolution, name: str(self.project.root / "other")}})
                  for name in ("task_path", "spec_path", "original_task_path")]
        for reason, changes in cases:
            with self.subTest(reason=reason, changed=list(changes)):
                self.project.write_response(**changes)
                self.assert_unresolved(self.project.candidate(), reason)


def copied_answer(project: Project, journal: Json) -> Json:
    """Return the fields of the helper's answer that are not fixed for one journal file."""
    current = {"repositories": [], "actions": []}
    return helper.response("finish", "complete", project.root, project.task, project.root / ARCHIVED_SPEC,
                           project.journal, current, copy.deepcopy(journal))


class CopiedFieldTests(ClosureCase):
    """The answer of a finish copies fields of its journal. A copy decides nothing, but it must agree."""

    def test_list_of_the_copied_fields_is_the_one_of_the_helper(self) -> None:
        """Give the helper another value of every name in its code, and see which of them reach the answer."""
        journal = {**self.project.document, "retroactive_bindings": []}
        values = {"outcomes": {"recovery": "other"}, "trust_limitations": ["other"], "complete": False,
                  "retroactive_bindings": [{"composite": "T-1", "decision": "bound", "subject_digest": "1" * 64}]}
        paths = {"task_original"}  # the answer names it as `resolution`, which has its own check
        names = set(re.findall(r"'(\w+)'", inspect.getsource(helper.response))) - paths
        first = copied_answer(self.project, journal)
        copied = {name for name in names if copied_answer(
            self.project, {**journal, name: values.get(name, ["other"])}).get(name) != first.get(name)}
        self.assertEqual(copied - {"id", "complete"}, set(closure.COPIED_FIELDS))
        self.assertEqual(len(closure.COPIED_FIELDS), len(copied) - 2)

    def test_every_copy_must_agree_with_the_journal(self) -> None:
        answer = self.project.answer()
        for name in closure.COPIED_FIELDS:
            others = [{**answer, name: ["other"]}, {**answer, name: None}]
            others += [{field: value for field, value in answer.items() if field != name}] if answer.get(name) else []
            for other in others:
                with self.subTest(name, value=other.get(name, "absent")):
                    if name == "recovery_actions" and name not in self.project.document:
                        continue
                    if name == "knowledge_rendered_at" and name not in other:
                        continue  # one version of the helper did not copy it
                    self.project.write(self.project.response, encoded(other))
                    self.assert_unresolved(self.project.candidate(), "outcome_mismatch")

    def test_values_that_the_helper_adds_to_its_answer_are_accepted(self) -> None:
        row = {"composite": "T-1", "decision": "bound", "subject_digest": "1" * 64, "provenance": "owner"}
        line = helper.PREDATES + "T-1"
        for name, fields in {"no limitation": {}, "another limitation": {"trust_limitations": ["own"]},
                             "the same limitation": {"trust_limitations": [line, "own"]},
                             "the same limitation at the end": {"trust_limitations": ["own", line]}}.items():
            with self.subTest(name):
                self.project.write_journal(retroactive_bindings=[row], **fields)
                self.proof(self.project.candidate())
                answer = self.project.answer(retroactive_bindings=[row], **fields)
                own = answer["trust_limitations"]
                for limits in ([], [*own, line], [*own, "foreign"], ["foreign", line]):
                    self.project.write(self.project.response, encoded({**answer, "trust_limitations": limits}))
                    self.assert_unresolved(self.project.candidate(), "outcome_mismatch")
        document = {name: value for name, value in self.project.document.items() if name != "recovery_actions"}
        self.project.write(self.project.journal, encoded(document))
        self.project.write(self.project.response, encoded(copied_answer(self.project, document)))
        self.proof(self.project.candidate())

    def test_answer_of_an_earlier_helper_can_omit_the_time_of_the_rendering(self) -> None:
        answer = self.project.answer()
        del answer["knowledge_rendered_at"]
        self.project.write(self.project.response, encoded(answer))
        self.proof(self.project.candidate())


class JournalAndStateTests(ClosureCase):
    def test_journal_that_changed_after_the_finish_is_refused(self) -> None:
        later = {**self.project.document, "command_attempts": [attempt(1), attempt(2), attempt(3)], "complete": False}
        for name, data in {"later attempt": encoded(later), "one byte": self.project.journal.read_bytes() + b"\n",
                           "empty": b""}.items():
            with self.subTest(name):
                self.project.write(self.project.journal, data)
                self.assert_unresolved(self.project.candidate(), "journal_changed")

    def test_invalid_journals_are_refused_although_the_response_names_their_bytes(self) -> None:
        document = self.project.document
        cases = {"empty": b"", "no JSON": b"{", "no object": b"[]\n",
                 "duplicate key": b'{"complete": true, ' + as_bytes(document)[1:],
                 "nesting": b"[" * 200_000,
                 "oversized": encoded(document) + b" " * JOURNAL_LIMIT,
                 "unknown version": encoded({**document, "schema_version": 2}),
                 "other identity": encoded({**document, "id": "7" * 64}),
                 "other project": encoded({**document, "project_root": str(self.project.second)}),
                 "path outside the project": encoded({**document, "spec_current": "/elsewhere/spec.md"}),
                 "no creation time": encoded({**document, "created_at": None}),
                 "other authorization": encoded({**document, "authorization": {}})}
        for name, data in cases.items():
            with self.subTest(name):
                self.project.write(self.project.journal, data)
                self.project.write_response(revision=digest(data))
                self.assert_unresolved(self.project.candidate(), "journal_invalid")

    def test_missing_or_incomplete_journal_is_refused(self) -> None:
        self.project.write_journal(complete=False)
        self.project.write_response(complete=True)
        self.assert_unresolved(self.project.candidate(), "journal_incomplete")
        self.project.journal.unlink()
        self.assert_unresolved(self.project.candidate(), "journal_missing")
        self.assert_unresolved(self.project.candidate(journal=None), "journal_missing")

    def test_copied_journal_outside_its_recorded_place_is_no_evidence(self) -> None:
        name = self.project.journal.relative_to(self.project.root)
        copied = self.project.write(self.project.second / name, self.project.journal.read_bytes())
        self.assert_unresolved(self.project.candidate(journal=str(copied)), "identity_mismatch")
        self.project.write_response(journal_path=str(copied))
        self.assert_unresolved(self.project.candidate(journal=str(copied)), "journal_invalid")

    def test_finish_of_another_task_is_refused(self) -> None:
        other = self.project.base / "other"
        self.addCleanup(shutil.rmtree, other, ignore_errors=True)
        with self.subTest("a state file of another task"):
            path = self.project.root / ".ai/tasks/completed/008-other/state.md"
            self.project.write(path, self.project.final_state)
            self.assert_unresolved(self.project.candidate(state=str(path)), "identity_mismatch")
        with self.subTest("a response of another project"):
            foreign = Project(other)
            other.mkdir()
            foreign.restore()
            self.assert_unresolved(self.project.candidate(response=str(foreign.response)), "identity_mismatch")

    def test_missing_state_is_reported(self) -> None:
        self.assert_unresolved(self.project.candidate(state=None), "state_missing")
        self.project.state.unlink()
        self.assert_unresolved(self.project.candidate(), "state_missing")

    def test_state_without_one_active_complete_marker_is_refused(self) -> None:
        final = self.project.final_state.decode()
        marker = "- finalization: complete\n"
        cases = {"no marker": final.replace(marker, ""),
                 "open marker": final.replace(marker, "- finalization: in-progress\n"),
                 "duplicate marker": final.replace(marker, marker * 2),
                 "two phase sections": final + "\n## Phases\n" + marker,
                 "marker in another section": final.replace(marker, "") + marker}
        for name, text in cases.items():
            with self.subTest(name):
                self.assertFalse(marker_is_complete(text))
                self.project.write(self.project.state, text.encode())
                self.assert_unresolved(self.project.candidate(), "marker_incomplete")

    def test_marker_inside_a_code_fence_is_no_marker(self) -> None:
        """The example text belongs to the original state, so only the fence shows that the task is open."""
        for fence in ("```", "~~~~"):
            with self.subTest(fence):
                example = f"- validation: complete\n{fence}\n- finalization: complete\n{fence}\n"
                original = ORIGINAL_STATE.replace("- validation: complete\n", example)
                self.assertTrue(marker_is_complete(original))
                self.project.write_journal(original_state_sha256=digest(normalized_state(original)))
                self.project.write(self.project.state, edit_current_state(original, spec=ARCHIVED_SPEC))
                self.assert_unresolved(self.project.candidate(), "marker_incomplete")

    def test_state_with_other_changes_is_refused(self) -> None:
        final = self.project.final_state
        for name, data in {"changed text": final.replace(b"Retained", b"Changed"), "no text": final + b"\xff",
                           "added line": final + b"More.\n"}.items():
            with self.subTest(name):
                self.project.write(self.project.state, data)
                self.assert_unresolved(self.project.candidate(), "state_changed")

    def test_unreadable_evidence_is_inconclusive(self) -> None:
        record = self.project.delivered()
        candidates = {self.project.response: self.project.candidate(), record: self.project.managed(record),
                      self.project.journal: self.project.candidate(), self.project.state: self.project.candidate()}
        for path, candidate in candidates.items():
            def refuse(asked: str | Path, refused: Path = path) -> bytes:
                if Path(asked) == refused:
                    raise PermissionError("no access")
                return read_bytes(asked)
            with self.subTest(path.name):
                self.assert_unresolved(candidate, "evidence_unavailable", refuse)

    def test_symbolic_link_is_not_followed(self) -> None:
        for path in (self.project.response, self.project.journal, self.project.state):
            with self.subTest(path.name):
                self.project.restore()
                real = path.rename(path.with_name("real"))
                path.symlink_to(real)
                self.assert_unresolved(self.project.candidate(), "evidence_unavailable")


class RelocationTests(ClosureCase):
    def test_worktrees_and_archive_give_the_same_completion(self) -> None:
        archive = self.project.archive()
        first = self.proof(self.project.candidate())
        second = self.proof(self.project.candidate(state=str(self.project.second / ARCHIVED_TASK / "state.md")))
        relocated = self.proof(self.project.relocated(archive))
        for other in (second, relocated):
            self.assertEqual({key: value for key, value in other.items() if key != "evidence"},
                             {key: value for key, value in first.items() if key != "evidence"})
        self.assertNotIn("archive_manifest", [item["role"] for item in first["evidence"]])

    def test_retained_finish_is_verified_after_the_worktree_is_gone(self) -> None:
        archive = self.project.archive()
        kept = archive / self.project.journal.relative_to(self.project.root)
        for journal in (str(self.project.journal), None):
            with self.subTest(journal=journal):
                self.project.restore()
                archive = self.project.archive()
                proof = self.proof(self.project.relocated(archive, journal=journal))
                evidence = {item["role"]: item for item in proof["evidence"]}
                self.assertEqual(evidence["journal"], {"role": "journal", "path": str(kept),
                                                       "digest": proof["finish"]["revision"]})
                self.assertEqual(evidence["archive_manifest"],
                                 {"role": "archive_manifest", "path": str(archive / MANIFEST),
                                  "digest": digest((archive / MANIFEST).read_bytes())})

    def test_managed_finish_is_verified_from_the_archive(self) -> None:
        record, archive = self.project.delivered(), self.project.archive()
        live = self.proof(self.project.managed(record))
        candidate = {**self.project.relocated(archive), "mode": "managed", "response": None,
                     "delivery_record": str(record)}
        relocated = self.proof(candidate)
        self.assertEqual((relocated["facts"], relocated["finish"]), (live["facts"], live["finish"]))

    def test_missing_or_changed_archive_file_leaves_its_reason(self) -> None:
        name = self.project.journal.relative_to(self.project.root)

        def unlisted(archive: Path) -> None:
            document = json.loads((archive / MANIFEST).read_bytes())
            self.project.write(archive / MANIFEST, as_bytes({**document, "files": []}))

        def change_journal(archive: Path) -> None:
            (archive / name).write_bytes((archive / name).read_bytes() + b"\n")

        def change_manifest(**changes: Any) -> Callable[[Path], None]:
            def change(archive: Path) -> None:
                document = json.loads((archive / MANIFEST).read_bytes())
                document["files"][0].update(changes)
                self.project.write(archive / MANIFEST, as_bytes(document))
            return change

        def versioned(archive: Path) -> None:
            document = json.loads((archive / MANIFEST).read_bytes())
            self.project.write(archive / MANIFEST, as_bytes({**document, "schema_version": 2}))

        def repeated(archive: Path) -> None:
            document = json.loads((archive / MANIFEST).read_bytes())
            self.project.write(archive / MANIFEST, as_bytes({**document, "files": document["files"] * 2}))

        cases: list[tuple[str, str, Callable[[Path], object]]] = [
            ("missing journal", "journal_missing", lambda archive: (archive / name).unlink()),
            ("unlisted journal", "journal_missing", unlisted),
            ("changed journal", "journal_changed", change_journal),
            ("other listed digest", "journal_changed", change_manifest(sha256="8" * 64)),
            ("other listed size", "journal_changed", change_manifest(size=1)),
            ("missing manifest", "evidence_unavailable", lambda archive: (archive / MANIFEST).unlink()),
            ("damaged manifest", "record_invalid", lambda archive: (archive / MANIFEST).write_bytes(b"{")),
            ("incomplete row", "record_invalid", change_manifest(sha256=None)),
            ("repeated row", "record_invalid", repeated),
            ("unknown version", "record_invalid", versioned)]
        for label, reason, change in cases:
            with self.subTest(label):
                self.project.restore()
                archive = self.project.archive()
                change(archive)
                self.assert_unresolved(self.project.relocated(archive), reason)

    def test_archive_of_another_worktree_is_no_evidence(self) -> None:
        archive = self.project.archive(worktree=self.project.second)
        self.assert_unresolved(self.project.relocated(archive), "identity_mismatch")

    def test_missing_archive_leaves_the_journal_missing(self) -> None:
        self.assert_unresolved(self.project.relocated(), "journal_missing")

    def test_equal_archives_of_one_worktree_give_one_proof_in_any_order(self) -> None:
        archives = [self.project.archive(), self.project.archive("20260604T080000Z")]
        candidate = self.project.relocated(*archives)
        proof = self.proof(candidate)
        self.assertEqual(proof, self.proof({**candidate, "archives": candidate["archives"][::-1]}))
        self.assertEqual(self.kinds(proof).count("closure"), 1)

    def test_contradicting_archives_of_one_worktree_are_not_ordered_by_guess(self) -> None:
        later = encoded({**self.project.document, "complete": False})
        stamps = ("20260604T080000Z", "20260602T080000Z")
        for stamp in stamps:
            with self.subTest(stamp):
                self.project.restore()
                archives = [self.project.archive(), self.project.archive(stamp, journal=later)]
                self.assert_unresolved(self.project.relocated(*archives), "journal_changed")

    def test_changed_live_journal_is_not_replaced_by_an_archive(self) -> None:
        archive = self.project.archive()
        self.project.write(self.project.journal, encoded({**self.project.document, "complete": False}))
        self.assert_unresolved(self.project.candidate(archives=[str(archive)]), "journal_changed")


class ReopenedFinishTests(ClosureCase):
    """A reopened task is finished again at the same place, so all its archives list one journal name."""

    TIMES = (CREATED, "2026-06-05T10:00:00.250000+00:00", "2026-06-08T10:00:00.250000+00:00")
    STAMPS = ("20260609T080000Z", "20260610T080000Z", "20260611T080000Z")

    def finish(self, created: str, stamp: str) -> tuple[Path, Path]:
        """Finish the task once more and return the saved response and the archive of its cleanup."""
        self.project.write_journal(created_at=created)
        response = self.project.write(self.project.base / f"responses/{stamp}.json", self.project.response.read_bytes())
        return response, self.project.archive(stamp)

    def assert_proven(self, candidate: Json, created: str, *archives: Path) -> None:
        """Require the proof of one finish from exactly these archives, whatever the order of the candidates is."""
        proof = self.proof(candidate)
        self.assertEqual(proof, self.proof({**candidate, "archives": candidate["archives"][::-1]}))
        name = self.project.journal.relative_to(self.project.root)
        expected = digest(encoded({**self.project.document, "created_at": created}))
        self.assertEqual((proof["finish"]["revision"], proof["finish"]["created_at"]),
                         (expected, created.replace("+00:00", "Z")))
        places = {role: [item["path"] for item in proof["evidence"] if item["role"] == role]
                  for role in ("journal", "archive_manifest")}
        self.assertIn(places["journal"], [[str(archive / name)] for archive in archives])
        self.assertEqual(places["archive_manifest"], sorted(str(archive / MANIFEST) for archive in archives))

    def test_each_finish_at_one_place_is_proven_from_its_own_archive(self) -> None:
        for stamps in (self.STAMPS, self.STAMPS[::-1]):
            self.project.restore()
            finishes = [self.finish(created, stamp) for created, stamp in zip(self.TIMES, stamps)]
            candidate = self.project.relocated(*(archive for _, archive in finishes))
            for number, (created, (response, archive)) in enumerate(zip(self.TIMES, finishes), 1):
                with self.subTest(finish=number, first_archive=stamps[0]):
                    self.assert_proven({**candidate, "response": str(response)}, created, archive)

    def test_receipt_of_each_finish_is_proven_from_its_own_archive(self) -> None:
        for number, created in enumerate(self.TIMES[:2], 1):
            for stamps in (self.STAMPS[:2], self.STAMPS[1::-1]):
                with self.subTest(finish=number, first_archive=stamps[0]):
                    self.project.restore()
                    archives = {time: self.finish(time, stamp)[1] for time, stamp in zip(self.TIMES, stamps)}
                    self.project.write_journal(created_at=created)
                    record = self.project.delivered()
                    candidate = {**self.project.relocated(*archives.values()), "mode": "managed", "response": None,
                                 "delivery_record": str(record)}
                    self.assert_proven(candidate, created, archives[created])

    def test_equal_archives_of_one_finish_are_one_proof_beside_another_finish(self) -> None:
        for number, (created, other) in enumerate((self.TIMES[:2], self.TIMES[1::-1]), 1):
            with self.subTest(finish=number):
                self.project.restore()
                _, foreign = self.finish(other, self.STAMPS[1])
                response, first = self.finish(created, self.STAMPS[0])
                archives = (first, self.project.archive(self.STAMPS[2]))
                candidate = self.project.relocated(foreign, *archives, response=str(response))
                self.assert_proven(candidate, created, *archives)

    def test_other_bytes_of_the_same_closure_leave_only_that_finish_unresolved(self) -> None:
        for stamps in (self.STAMPS, self.STAMPS[::-1]):
            with self.subTest(first_archive=stamps[0]):
                self.project.restore()
                first, _ = self.finish(self.TIMES[0], stamps[0])
                self.project.write_journal(created_at=self.TIMES[0], command_attempts=[attempt(1)])
                self.project.archive(stamps[1])
                second, right = self.finish(self.TIMES[1], stamps[2])
                archives = [right.with_name(stamp) for stamp in stamps]
                candidate = self.project.relocated(*archives, response=str(first))
                for order in (candidate["archives"], candidate["archives"][::-1]):
                    self.assert_unresolved({**candidate, "archives": order}, "journal_changed")
                self.assert_proven({**candidate, "response": str(second)}, self.TIMES[1], right)

    def test_unusable_archive_proves_nothing_and_hides_no_intact_one(self) -> None:
        """The unusable archive holds the right journal, so a verifier that is less strict would accept it."""
        name = self.project.journal.relative_to(self.project.root)

        def change(archive: Path, row: Json | None = None, **changes: Any) -> None:
            document = json.loads((archive / MANIFEST).read_bytes())
            document["files"][0].update(row or {})
            self.project.write(archive / MANIFEST, as_bytes({**document, **changes}))

        def link(path: Path) -> None:
            path.symlink_to(path.rename(path.with_name("moved")))

        damages: dict[str, Callable[[Path], object]] = {
            "missing manifest": lambda archive: (archive / MANIFEST).unlink(),
            "damaged manifest": lambda archive: (archive / MANIFEST).write_bytes(b"{"),
            "large manifest": lambda archive: (archive / MANIFEST).write_bytes(b" " * (READ_LIMIT + 1)),
            "linked manifest": lambda archive: link(archive / MANIFEST),
            "unknown version": lambda archive: change(archive, schema_version=2),
            "other worktree": lambda archive: change(archive, worktree=str(self.project.second)),
            "journal of another task": lambda archive: change(archive, {"path": f"{name.parent}-other/{name.name}"}),
            "other listed digest": lambda archive: change(archive, {"sha256": "8" * 64}),
            "other listed size": lambda archive: change(archive, {"size": 1}),
            "missing journal": lambda archive: (archive / name).unlink(),
            "changed journal": lambda archive: (archive / name).write_bytes(b"{}"),
            "linked journal": lambda archive: link(archive / name)}
        for label, damage in damages.items():
            for unusable, intact in (self.STAMPS[:2], self.STAMPS[1::-1]):
                with self.subTest(label, first_archive=min(unusable, intact), unusable=unusable):
                    self.project.restore()
                    _, other = self.finish(self.TIMES[1], self.STAMPS[2])
                    response, damaged = self.finish(self.TIMES[0], unusable)
                    right = self.project.archive(intact)
                    damage(damaged)
                    candidate = self.project.relocated(other, damaged, response=str(response))
                    refused = self.verify(candidate)
                    self.assertEqual((refused["status"], refused["proof"]), ("unresolved", None))
                    self.assertEqual(refused, self.verify({**candidate, "archives": candidate["archives"][::-1]}))
                    self.assert_proven({**candidate, "archives": [str(other), str(damaged), str(right)]},
                                       self.TIMES[0], right)


class ManagedDeliveryTests(ClosureCase):
    def delivery(self, record: Path, **changes: Any) -> str:
        """Return the delivery status and check that only an open or ended delivery has a reason."""
        proof = self.proof(self.project.managed(record, **changes))
        status, reason = proof["delivery"]["status"], proof["delivery"]["reason"]
        self.assertEqual(proof["delivery"].keys(), {"status", "reason"})
        if status == "complete":
            self.assertIsNone(reason)
        else:
            self.assertTrue(isinstance(reason, str) and reason)
        return status

    def test_saved_receipt_with_interrupted_publication_is_provisional(self) -> None:
        receipts = self.project.receipts()[:-1]
        intent = {"tip": "d" * 40, "delta": [{"path": SPEC, "before": None, "after": None}], "state": "published"}
        blocked = self.project.terminal(receipts, outcome="blocked", stage="closure", closure={"outcome": "pending"},
                                        blocker="publication was interrupted")
        for name, changes in {"no report": {}, "blocked report": {"terminal_report": blocked}}.items():
            with self.subTest(name):
                record = self.project.record(receipts, stage="closure", intent=intent, **changes)
                self.assertEqual(self.delivery(record), "provisional")
                proof = self.proof(self.project.managed(record))
                self.assertEqual(self.kinds(proof), ["closure", *["command_attempt"] * 2, *["stage_receipt"] * 5])
                self.assertEqual(proof["finish"]["source_digest"], digest(record.read_bytes()))

    def test_whole_delivery_is_complete_while_the_parent_run_is_open(self) -> None:
        observed = []
        for outcome in ("published", "verified-no-op"):
            record = self.project.delivered(outcome)
            load_filed_record(record)
            for parent in ({"status": "open", "reason": None}, {"status": "closed", "reason": None},
                           {"status": None, "reason": "not observed"}):
                with self.subTest(outcome=outcome, parent=parent["status"]):
                    proof = self.proof(self.project.managed(record, parent_run=parent))
                    self.assertEqual(proof["delivery"], {"status": "complete", "reason": None})
                    self.assertEqual(proof["parent_run"], parent)
                    self.assertEqual(self.kinds(proof), ["closure", *["command_attempt"] * 2,
                                                         *["stage_receipt"] * 6, "terminal_report"])
                    observed.append((outcome, json.dumps(proof["facts"])))
        self.assertEqual(len(set(observed)), 2, "the parent run is no fact")

    def test_unobserved_parent_run_has_a_reason(self) -> None:
        parent = self.proof(self.project.candidate())["parent_run"]
        self.assertIsNone(parent["status"])
        self.assertTrue(isinstance(parent["reason"], str) and parent["reason"])

    def test_delivery_without_one_receipt_is_provisional(self) -> None:
        receipts = self.project.receipts()
        for index, row in enumerate(receipts):
            if row["stage"] in {"draft", "finalization"}:
                continue
            with self.subTest(stage=row["stage"], index=index):
                rest = [other for other in receipts if other is not row]
                record = self.project.record(rest, terminal_report=self.project.terminal(receipts))
                self.assertEqual(self.delivery(record), "provisional")

    def test_missing_finalization_receipt_leaves_no_trusted_finish(self) -> None:
        receipts = [row for row in self.project.receipts() if row["stage"] != "finalization"]
        record = self.project.record(receipts, terminal_report=self.project.terminal(self.project.receipts()))
        self.assert_unresolved(self.project.managed(record), "receipt_missing")
        self.assert_unresolved(self.project.candidate(mode="managed", response=None), "receipt_missing")
        record.unlink()
        self.assert_unresolved(self.project.managed(record), "receipt_missing")

    def test_delivery_with_contradicting_completion_evidence_is_provisional(self) -> None:
        receipts = self.project.receipts()
        report = self.project.terminal(receipts)
        nothing_merged = [copy.deepcopy(row) for row in receipts if row["stage"] != "integration"]
        nothing_merged[1]["evidence"]["stack"] = []
        unknown_closure = [*receipts[:-1], {**receipts[-1], "evidence": {"outcome": "pending"}}]
        cases: dict[str, tuple[list[Json], str, Json | None]] = {
            "no report": (receipts, "complete", None),
            "blocked report": (receipts, "complete", {**report, "outcome": "blocked"}),
            "report of an earlier stage": (receipts, "complete", {**report, "stage": "closure"}),
            "report of another closure": (receipts, "complete", {**report, "closure": {"outcome": "verified-no-op"}}),
            "open stage": (receipts, "closure", report),
            "unknown closure": (unknown_closure, "complete", self.project.terminal(unknown_closure)),
            "nothing integrated": (nothing_merged, "complete", self.project.terminal(nothing_merged)),
            "two closures": ([*receipts, receipts[-1]], "complete", report)}
        for name, (rows, stage, terminal) in cases.items():
            with self.subTest(name):
                changes = {} if terminal is None else {"terminal_report": terminal}
                self.assertEqual(self.delivery(self.project.record(rows, stage=stage, **changes)), "provisional")

    def abandoned(self, receipts: list[Json], stage: str, **changes: Any) -> Path:
        record = json.loads(self.project.record(receipts, stage=stage, **changes).read_bytes())
        reason = "the owner ended the delivery"
        disposition = {"schema_version": 1, "identity": record["identity"], "record_digest": record_digest(record),
                       "reason": reason, "abandoned_at": "2026-06-02T09:00:00Z",
                       "confirmation": {"action": "abandon", "record_digest": record_digest(record), "reason": reason},
                       "evidence": {"references": [], "gaps": []}}
        return self.project.record(receipts, stage=stage, **changes, abandonment=disposition)

    def test_abandoned_delivery_is_never_complete(self) -> None:
        receipts = self.project.receipts()
        for rows, stage, changes in ((receipts[:-1], "closure", {}),
                                     (receipts, "complete", {"terminal_report": self.project.terminal(receipts)})):
            with self.subTest(stage):
                record = self.abandoned(rows, stage, **changes)
                load_filed_record(record)
                self.assertEqual(self.delivery(record), "abandoned")
                self.assertEqual(self.kinds(self.proof(self.project.managed(record))).count("abandonment"), 1)

    def test_facts_only_grow_with_the_delivery(self) -> None:
        receipts = self.project.receipts()
        records = [lambda: self.project.record(receipts[:-1], stage="closure"),
                   lambda: self.project.record(receipts, terminal_report=self.project.terminal(receipts))]
        earlier, later = ({(fact["kind"], fact["digest"]) for fact in
                           self.proof(self.project.managed(write()))["facts"]} for write in records)
        self.assertLess(earlier, later)

    def test_record_of_another_project_or_task_is_refused(self) -> None:
        receipts = self.project.receipts()
        other_task = str(self.project.original_task.with_name("008-other"))
        renamed = copy.deepcopy(receipts)
        for row in renamed:
            if "task" in row["intent"]:
                row["intent"]["task"] = other_task
        renamed[1]["evidence"]["task"] = other_task
        cases = {"specification": self.project.record(receipts, spec=".ai/specs/008-other.md"),
                 "task": lambda: self.project.record(renamed),
                 "checkout": lambda: self.project.record(receipts, root=str(self.project.second))}
        for name, record in cases.items():
            with self.subTest(name):
                path = record() if callable(record) else record
                self.assert_unresolved(self.project.managed(path), "identity_mismatch")

    def test_specification_can_be_archived_before_the_finish(self) -> None:
        """The controller accepts it at its own place and at its place in the archive, and nowhere else."""
        places = {"own": SPEC, "archive": ARCHIVED_SPEC, "another name": ".ai/specs/completed/008-other.md",
                  "another directory": ".ai/specs/closed/007-sample.md", "archive in the archive":
                  ".ai/specs/completed/completed/007-sample.md", "another archive": "docs/completed/007-sample.md"}
        accepted = {("own", "own"), ("own", "archive"), ("archive", "archive")}
        for original, current in product(places, places):
            with self.subTest(original=original, current=current):
                self.project.restore()
                fields = {"spec_original": str(self.project.root / places[original]),
                          "spec_current": str(self.project.root / places[current])}
                self.project.write_journal(**fields)
                receipts = self.project.receipts(accepted_finish(self.project.root, self.project.answer(**fields)))
                record = self.project.record(receipts, spec_current=places[current])
                result = self.verify(self.project.managed(record))
                verdict = ("verified", []) if (original, current) in accepted else ("unresolved", ["identity_mismatch"])
                self.assertEqual((result["status"], result["reasons"]), verdict)

    def test_controller_accepts_the_same_places_of_a_specification(self) -> None:
        """Ask the real lease which places it accepts for the specification of a finish."""
        for place in (SPEC, ARCHIVED_SPEC, ".ai/specs/completed/008-other.md", ".ai/specs/closed/007-sample.md"):
            with self.subTest(place):
                self.project.write(self.project.root / place, b"# Sample\n")
                record = {"stage": "finalization", "intent": {"task": "task"}, "receipts": []}
                lease = SimpleNamespace(read=lambda: record, write=lambda value: None,
                                        binding=SimpleNamespace(root=self.project.root, spec=SPEC))
                lease.merge_recovery = partial(Lease.merge_recovery, lease)
                accept = partial(Lease.accept, lease, "finalization", {"status": "complete"},
                                 current_spec=self.project.root / place)
                if place in (SPEC, ARCHIVED_SPEC):
                    accept()
                    self.assertEqual(record["spec_current"], place)
                else:
                    self.assertRaises(Blocked, accept)

    def test_invalid_delivery_records_are_refused(self) -> None:
        receipts = self.project.receipts()
        valid = self.project.record(receipts)
        data = valid.read_bytes()
        documents = {"empty": b"", "no JSON": b"{", "nesting": b"[" * 200_000,
                     "unknown version": as_bytes({**json.loads(data), "schema_version": 2}),
                     "unknown stage": as_bytes({**json.loads(data), "stage": "published"}),
                     "no receipt object": as_bytes({**json.loads(data), "receipts": ["finalization"]}),
                     "two finalizations": as_bytes({**json.loads(data), "receipts": [*receipts, receipts[4]]}),
                     "damaged abandonment": as_bytes({**json.loads(data), "abandonment": {}})}
        for name, content in documents.items():
            with self.subTest(name):
                self.project.write(valid, content)
                self.assert_unresolved(self.project.managed(valid), "record_invalid")
        with self.subTest("other file name"):
            record = self.project.record(receipts, name=f"{'9' * 64}.json")
            self.assert_unresolved(self.project.managed(record), "record_invalid")


class CorrectionTests(ClosureCase):
    def test_defect_adds_one_fact_to_the_old_closure(self) -> None:
        before = self.proof(self.project.candidate())
        correction = self.project.correction()
        after = self.proof(self.project.candidate(corrections=[correction]))
        self.assertEqual(after["corrections"], [correction])
        self.assertEqual(after["finish"], before["finish"])
        added = [fact for fact in after["facts"] if fact not in before["facts"]]
        self.assertEqual([fact["kind"] for fact in added], ["correction"])
        self.assertEqual([fact for fact in after["facts"] if fact not in added], before["facts"])

    def test_correction_facts_depend_on_their_content_and_not_on_their_order(self) -> None:
        defect = self.project.correction()
        reopened = self.project.correction(correction_id="correction-2", decision="reopened")
        proof = self.proof(self.project.candidate(corrections=[reopened, defect]))
        self.assertEqual(proof, self.proof(self.project.candidate(corrections=[defect, reopened])))
        self.assertEqual(self.kinds(proof).count("correction"), 2)
        self.assertEqual({item["decision"] for item in proof["corrections"]}, {"defect", "reopened"})

    def test_correction_without_complete_evidence_is_refused(self) -> None:
        invalid: list[Json] = [
            {"authority": ""}, {"authority": "  "}, {"authority": None}, {"evidence_digest": None},
            {"evidence_digest": "4" * 63}, {"evidence_digest": "G" * 64}, {"decision": "closed"},
            {"finish_revision": "5" * 64}, {"recorded_at": "2026-06-01T09:00:00Z"},
            {"recorded_at": CREATED}, {"recorded_at": LAST_OBSERVATION}, {"recorded_at": "2026-06-02T08:00:00"},
            {"recorded_at": "2026-06-02"}, {"recorded_at": None}]
        for decision in ("reopened", "defect"):
            for changes in invalid:
                with self.subTest(decision=decision, changes=changes):
                    correction = self.project.correction(**{"decision": decision, **changes})
                    self.assert_unresolved(self.project.candidate(corrections=[correction]), "correction_invalid")

    def test_two_corrections_with_one_identity_are_refused(self) -> None:
        corrections = [self.project.correction(), self.project.correction(decision="reopened")]
        self.assert_unresolved(self.project.candidate(corrections=corrections), "correction_invalid")


class CandidateTests(ClosureCase):
    def test_malformed_candidates_are_rejected_before_any_read(self) -> None:
        valid = self.project.candidate()
        correction = self.project.correction()
        cases: list[Any] = [None, [], {}, {**valid, "extra": 1}, {k: valid[k] for k in valid if k != "archives"}]
        changes: list[Json] = [
            {"project_id": ""}, {"project_id": " "}, {"task_id": None}, {"task_id": 7}, {"mode": "automatic"},
            {"mode": None}, {"response": "finish.json"}, {"response": 1}, {"response": ""},
            {"journal": "journal.json"}, {"state": "../state.md"}, {"state": "/project/../state.md"},
            {"archives": None}, {"archives": ["archive"]}, {"archives": "/archive"}, {"archives": [None]},
            {"delivery_record": "/record.json"}, {"mode": "managed", "delivery_record": "/record.json"},
            {"parent_run": "open"}, {"parent_run": {"status": "finished", "reason": None}},
            {"parent_run": {"status": None, "reason": None}}, {"parent_run": {"status": "open"}},
            {"corrections": None}, {"corrections": [None]}, {"corrections": [{}]},
            {"corrections": [{**correction, "extra": 1}]}, {"corrections": [{**correction, "correction_id": ""}]}]
        cases += [{**valid, **change} for change in changes]
        reader = mock.Mock(side_effect=AssertionError("a malformed candidate reads no evidence"))
        for candidate in cases:
            with self.subTest(candidate=candidate if not isinstance(candidate, dict) else
                              {k: v for k, v in candidate.items() if valid.get(k) != v or k not in valid}):
                with self.assertRaises(ValueError):
                    closure.verify_candidate(candidate, reader)
        reader.assert_not_called()


class ProofShapeTests(ClosureCase):
    def assert_shape(self, proof: Json, roles: list[str]) -> None:
        self.assertEqual(proof.keys(), PROOF_FIELDS)
        self.assertEqual((proof["schema_version"], proof["kind"]), (1, "closure_proof"))
        self.assertEqual(proof["finish"].keys(), {"closure_id", "created_at", "revision", "source_digest"})
        self.assertEqual(proof["finish"]["created_at"], "2026-06-01T10:00:00.250000Z")
        for value in (proof["finish"][name] for name in ("closure_id", "revision", "source_digest")):
            self.assertRegex(value, r"\A[0-9a-f]{64}\Z")
        pairs = [(fact["kind"], fact["digest"]) for fact in proof["facts"]]
        self.assertEqual(pairs, sorted(set(pairs)))
        self.assertTrue(all(fact.keys() == {"kind", "digest"} for fact in proof["facts"]))
        self.assertIn(("closure", proof["finish"]["closure_id"]), pairs)
        self.assertEqual(proof["parent_run"].keys(), {"status", "reason"})
        self.assertEqual([item["role"] for item in proof["evidence"]], roles)
        for item in proof["evidence"]:
            self.assertEqual(item.keys(), {"role", "digest", "path"})
            self.assertEqual(item["digest"], digest(Path(item["path"]).read_bytes()))
        self.assertEqual(json.loads(json.dumps(proof)), proof)

    def test_proof_has_the_exact_shape_in_every_mode(self) -> None:
        proof = self.proof(self.project.candidate())
        self.assertEqual({key: proof[key] for key in ("project_id", "task_id", "mode", "spec_path", "task_path")},
                         {"project_id": "sample-project", "task_id": "sample-task", "mode": "standalone",
                          "spec_path": ARCHIVED_SPEC, "task_path": ARCHIVED_TASK})
        self.assertEqual(proof["corrections"], [])
        self.assert_shape(proof, ["journal", "response", "state"])
        record = self.project.delivered()
        managed = self.proof(self.project.managed(record))
        self.assertEqual(managed["mode"], "managed")
        self.assert_shape(managed, ["delivery_record", "journal", "state"])
        relocated = self.proof(self.project.relocated(self.project.archive()))
        self.assert_shape(relocated, ["archive_manifest", "journal", "response", "state"])

    def test_closure_identity_follows_the_journal_and_not_its_progress(self) -> None:
        first = self.proof(self.project.candidate())
        self.project.write_journal(command_attempts=[attempt(1), attempt(2), attempt(3)])
        grown = self.proof(self.project.candidate())
        self.assertEqual(grown["finish"]["closure_id"], first["finish"]["closure_id"])
        self.assertNotEqual(grown["finish"]["revision"], first["finish"]["revision"])
        self.assertEqual([fact for fact in first["facts"] if fact not in grown["facts"]], [])
        self.project.write_journal(created_at="2026-06-01T10:30:00+00:00")
        self.assertNotEqual(self.proof(self.project.candidate())["finish"]["closure_id"],
                            first["finish"]["closure_id"])

    def test_verification_repeats_and_changes_nothing(self) -> None:
        record = self.project.delivered()
        candidate = self.project.managed(record, corrections=[self.project.correction()])
        given = copy.deepcopy(candidate)

        def files() -> dict[Path, bytes]:
            return {path: path.read_bytes() for path in sorted(self.project.base.rglob("*")) if path.is_file()}

        before = files()
        with mock.patch("subprocess.Popen", side_effect=AssertionError("no program is started")):
            self.assertEqual(self.proof(candidate), self.proof(candidate))
        self.assertEqual(candidate, given)
        self.assertEqual(files(), before)


class AcceptedFinishComparisonTests(ClosureCase):
    """The controller and the verifier read the same files and must agree about every one."""

    def changes(self) -> dict[str, tuple[bool, Callable[[], Json]]]:
        project = self.project

        def changed_answer(**changes: Any) -> Callable[[], Json]:
            return lambda: {**project.answer(), **changes}

        def after(action: Callable[[], object]) -> Callable[[], Json]:
            def build() -> Json:
                answer = project.answer()
                action()
                return answer
            return build

        def open_journal() -> Json:
            project.write_journal(complete=False)
            return {**project.answer(complete=False), "complete": True}

        def state_with(marker: str) -> Callable[[], object]:
            text = project.final_state.decode().replace("- finalization: complete", marker)
            return lambda: project.write(project.state, text.encode())

        def quoted_marker() -> Json:
            fence = "```\n- finalization: complete\n```\n"
            original = ORIGINAL_STATE.replace("\n## Notes", f"{fence}\n## Notes")
            project.write_journal(original_state_sha256=digest(normalized_state(original)))
            project.write(project.state, edit_current_state(original, spec=ARCHIVED_SPEC, phase="complete"))
            return json.loads(project.response.read_bytes())

        outcomes = {**project.document["outcomes"], "audit": "unverified"}
        return {
            "valid finish": (True, project.answer),
            "missing response": (False, dict),
            "dry run": (False, lambda: project.answer(status="ready")),
            "changed revision": (False, changed_answer(revision="6" * 64)),
            "changed journal": (False, after(lambda: project.write(project.journal,
                                                                    project.journal.read_bytes() + b"\n"))),
            "incomplete journal": (False, open_journal),
            "changed outcome": (False, changed_answer(outcomes=outcomes)),
            "changed manifest": (False, changed_answer(manifest={})),
            "changed task path": (False, changed_answer(
                resolution={**project.answer()["resolution"], "task_path": str(project.original_task)})),
            "incomplete marker": (False, after(state_with("- finalization: in-progress"))),
            "duplicate marker": (False, after(state_with("- finalization: complete\n- finalization: complete"))),
            "marker beside a quoted one": (False, quoted_marker),
        }

    def controller_accepts(self, answer: Json) -> bool:
        try:
            accepted_finish(self.project.root, answer)
        except (Blocked, Refusal):
            return False
        return True

    def test_both_verifiers_give_the_same_verdict(self) -> None:
        for name in self.changes():
            for mode in ("standalone", "managed"):
                with self.subTest(name, mode=mode):
                    self.project.restore()
                    receipt = accepted_finish(self.project.root, self.project.answer())
                    expected, build = self.changes()[name]
                    answer = build()
                    self.assertIs(self.controller_accepts(answer), expected)
                    if mode == "standalone":
                        self.project.write(self.project.response, encoded(answer))
                        candidate = self.project.candidate(**{} if answer else {"response": None})
                    else:
                        receipts = self.project.receipts({**receipt, **answer})
                        if not answer:
                            receipts = [row for row in receipts if row["stage"] != "finalization"]
                        candidate = self.project.managed(self.project.record(receipts))
                    self.assertEqual(self.verify(candidate)["status"], "verified" if expected else "unresolved")


class DamagedContentTests(ClosureCase):
    """Evidence that parses and agrees in its digests can still have content that no writer produces."""

    def test_journal_with_damaged_observations_is_refused(self) -> None:
        document = self.project.document
        without_state = {key: value for key, value in document.items() if key != "original_state_sha256"}
        # Too deep to encode again, although the parser accepts it.
        nesting = b'"extra": ' + b"[" * 2000 + b"]" * 2000 + b", "
        deep = encoded(document).replace(b'"attempt_id"', nesting + b'"attempt_id"')
        cases = {"attempt is no object": {**document, "command_attempts": [None]},
                 "attempt without a time": {**document, "command_attempts": [{"attempt_id": "attempt-1"}]},
                 "attempts are no list": {**document, "command_attempts": 1},
                 "attestation without an offset": {
                     **document, "attestations": {"audit": {"observed_at": "2026-06-01T12:00:00"}}},
                 "no state digest": without_state}
        for name, data in {"deep nesting": deep, **{name: encoded(row) for name, row in cases.items()}}.items():
            with self.subTest(name):
                self.project.write(self.project.journal, data)
                self.project.write_response(revision=digest(data))
                self.assert_unresolved(self.project.candidate(), "journal_invalid")

    def test_true_is_required_and_not_only_a_true_value(self) -> None:
        self.project.write_journal(complete=1)
        self.project.write_response(complete=True)
        self.assert_unresolved(self.project.candidate(), "journal_incomplete")
        self.project.restore()
        self.project.write_response(schema_version=True)
        self.assert_unresolved(self.project.candidate(), "record_invalid")

    def test_short_journal_path_has_no_project_root(self) -> None:
        for path in ("/journal.json", "/context/finalization/id/journal.json", "/", "journal.json", None):
            with self.subTest(path):
                self.project.write_response(journal_path=path)
                self.assert_unresolved(self.project.candidate(journal=None), "identity_mismatch")

    def test_each_receipt_must_name_the_task(self) -> None:
        other = str(self.project.original_task.with_name("008-other"))
        for index, part in ((1, "evidence"), (4, "intent")):
            with self.subTest(part):
                receipts = self.project.receipts()
                receipts[index][part]["task"] = other
                self.assert_unresolved(self.project.managed(self.project.record(receipts)), "identity_mismatch")

    def test_receipts_of_an_unknown_form_are_refused(self) -> None:
        receipts = self.project.receipts()
        final = {**receipts[4], "evidence": {**receipts[4]["evidence"], "schema_version": 2}}
        cases = {"unknown stage": [*receipts, {**receipts[0], "stage": "review"}],
                 "no stage": [*receipts, {"evidence": {}}],
                 "unknown version": [*receipts[:4], final, receipts[5]]}
        for name, rows in cases.items():
            with self.subTest(name):
                self.assert_unresolved(self.project.managed(self.project.record(rows)), "record_invalid")

    def test_receipt_of_an_earlier_delivery_needs_no_version(self) -> None:
        receipts = self.project.receipts()
        del receipts[4]["evidence"]["schema_version"]
        self.proof(self.project.managed(self.project.record(receipts)))

    def test_unproven_merge_or_foreign_report_is_never_complete(self) -> None:
        def with_evidence(index: int, **changes: Any) -> list[Json]:
            rows = self.project.receipts()
            rows[index]["evidence"].update(changes)
            return rows

        receipts = self.project.receipts()
        cases: dict[str, tuple[list[Json], Json, Json]] = {
            f"{name} of receipt {index}": (with_evidence(index, **changes), {}, {})
            for index in (3, 5) for name, changes in {"open state": {"state": "open"},
                                                      "missing commit": {"merge_commit": None},
                                                      "invalid commit": {"merge_commit": "main"}}.items()}
        cases["merged closure without its outcome"] = (with_evidence(5, outcome="pending"), {}, {})
        cases |= {f"report with another {name}": (receipts, {name: value}, {})
                  for name, value in {"target": "release", "repository": "other/project", "finalization": "pending",
                                      "spec_original": ".ai/specs/008-other.md", "integration_tip": "9" * 40}.items()}
        cases["open operation"] = (receipts, {}, {"intent": {"operation": "publication"}})
        for name, (rows, report, changes) in cases.items():
            with self.subTest(name):
                record = self.project.record(rows, terminal_report=self.project.terminal(rows, **report), **changes)
                self.assertEqual(self.proof(self.project.managed(record))["delivery"]["status"], "provisional")

    def test_state_with_other_line_endings_has_the_same_content(self) -> None:
        self.project.write(self.project.state, self.project.final_state.replace(b"\n", b"\r\n"))
        self.assertTrue(accepted_finish(self.project.root, self.project.answer()))
        self.proof(self.project.candidate())

    def test_recorded_time_with_an_offset_is_compared_as_an_instant(self) -> None:
        audit = {"observed_at": "2026-06-02T12:00:00+05:00", "provenance": "independent reviewer"}
        self.project.write_journal(attestations={"audit": audit})
        for recorded_at, reason in (("2026-06-02T07:00:00Z", "correction_invalid"), (AFTER_FINISH, None)):
            with self.subTest(recorded_at):
                candidate = self.project.candidate(corrections=[self.project.correction(recorded_at=recorded_at)])
                self.assertEqual(self.verify(candidate)["reasons"], [reason] if reason else [])


Place = tuple[Any, ...]


def passed_review(tree: str) -> Json:
    """Return the review that the controller accepts for a rebuilt closure."""
    return {"observed_at": "2026-06-01T08:30:00Z", "provenance": "independent closure reviewer",
            "subject": tree, "result": "pass"}


def changed(document: Any, place: Place, value: Any) -> Any:
    """Return a copy with one other value."""
    copied = copy.deepcopy(document)
    target = copied
    for name in place[:-1]:
        target = target[name]
    target[place[-1]] = value
    return copied


def renew_readiness(receipts: list[Json]) -> None:
    """Let the readiness name the changed stack, so that it does not reveal the change first."""
    development = receipts[1]["evidence"]
    development["readiness"]["repositories"][0]["candidates"] = [
        Project.ready_candidate(entry) for entry in development["stack"]]


class DeliveryConsistencyTests(ClosureCase):
    """A delivery record repeats its values. One that contradicts itself completes no delivery."""

    def written_report(self, receipts: list[Json], **record: Any) -> Json:
        """Return the report that the delivery controller writes from the receipts."""
        document = {"stage": "complete", "receipts": receipts, "spec_current": ARCHIVED_SPEC, **record}
        lease = SimpleNamespace(read=lambda: copy.deepcopy(document), write=lambda value: None)
        binding = SimpleNamespace(spec=SPEC, base="main", origin="sample/project", starting_tip=STARTING_TIP)
        controller = SimpleNamespace(
            lease=lease, binding=binding, leave_integration=lambda: None,
            stage_evidence=lambda stage: [row["evidence"] for row in receipts if row["stage"] == stage])
        return json.loads(json.dumps(Checkpoints.report(controller)))

    def cause(self, receipts: list[Json], report: Json | None = None, **record: Any) -> str | None:
        """Return why the delivery is provisional, or None when it is complete."""
        terminal = self.written_report(receipts, **record) if report is None else report
        path = self.project.record(receipts, terminal_report=terminal, **record)
        proof = self.proof(self.project.managed(path))
        status, reason = proof["delivery"]["status"], proof["delivery"]["reason"]
        self.assertEqual(status, "complete" if reason is None else "provisional")
        self.assertIs("terminal_report" in self.kinds(proof), reason is None)
        return reason

    def assert_provisional(self, reason: str, cases: list[tuple[Place, Any]],
                           start: list[Json] | None = None) -> None:
        """Change one value of the receipts at a time. The report repeats the changed receipts."""
        receipts = self.project.receipts() if start is None else start
        self.assertIsNone(self.cause(receipts))
        for place, value in cases:
            with self.subTest(place=place, value=value):
                self.assertEqual(self.cause(changed(receipts, place, value)), reason)

    def test_report_of_the_controller_completes_the_delivery(self) -> None:
        for outcome in ("published", "verified-no-op"):
            with self.subTest(outcome):
                receipts = self.project.receipts(outcome=outcome)
                self.assertEqual(self.written_report(receipts), self.project.terminal(receipts))
                self.assertIsNone(self.cause(receipts))
        decisions, errors = [{"id": "decision-1"}], [{"outcome": "transient-no-effect"}]
        self.assertIsNone(self.cause(self.project.receipts(), decisions=decisions, recovered_errors=errors))

    def test_merge_that_differs_from_its_stack_entry_is_provisional(self) -> None:
        values: Json = {"repository": "other/project", "branch": "feat/other", "base": "release", "head": "9" * 40,
                        "draft": True, "number": 9, "state": "closed", "accepted_target": "9" * 40,
                        "merge_commit": "9" * 40}
        cases = [((index, "evidence", name), value) for index in (2, 3) for name, value in values.items()]
        cases += [((2, "evidence", "merged_at"), value) for value in (None, "", "yesterday", "2026-06-01T09:00:00", 1)]
        cases += [((3, "intent", name), value) for name, value in
                  {"number": 9, "head": "9" * 40, "original_base": "main", "destination": "release"}.items()]
        cases += [((3, "evidence", "retarget", name), value) for name, value in
                  {"number": 9, "head": "9" * 40, "branch": "feat/other", "base": "release",
                   "repository": "other/project"}.items()]
        cases += [((3, "evidence", "retarget"), None)]
        self.assert_provisional("receipt_missing", cases)

    def test_merge_outside_the_delivery_needs_no_retarget(self) -> None:
        """A pull request that somebody else merged has a shorter intent and no retarget receipt."""
        receipts = self.project.receipts()
        receipts[3]["evidence"].update(retarget=None, external=True)
        receipts[3]["intent"] = {"number": 2, "head": pull(2)["head"], "destination": "main",
                                 "original_base": "feat/part-1", "target_tip": pull(1)["merge_commit"],
                                 "external": True}
        self.assert_provisional("receipt_missing", [((3, "evidence", "head"), "9" * 40),
                                                    ((3, "evidence", "external"), False)], receipts)

    def test_contradicting_development_stack_is_provisional(self) -> None:
        stack = (1, "evidence", "stack")
        cases = [((*stack, 1, "pull", name), value) for name, value in
                 {"repository": "other/project", "branch": "feat/other", "base": "main", "head": "9" * 40,
                  "draft": True, "number": 9, "state": "merged"}.items()]
        cases += [((*stack, 0, "point"), "9" * 40), ((*stack, 1, "target"), "release"),
                  ((*stack, 1, "predecessors"), []), ((*stack, 1, "predecessors"), [[1, "9" * 40]]),
                  (stack, []), (stack, None), ((*stack, 0), None), ((*stack, 0, "pull"), None)]
        self.assert_provisional("receipt_missing", cases)

    def test_equal_but_invalid_values_on_both_sides_are_provisional(self) -> None:
        for name, value in {"number": None, "head": None, "repository": "other/project", "branch": None}.items():
            with self.subTest(name):
                receipts = changed(self.project.receipts(), (1, "evidence", "stack", 0, "pull", name), value)
                receipts = changed(receipts, (2, "evidence", name), value)
                receipts[2]["intent"].update({name: value} if name in receipts[2]["intent"] else {})
                if name in ("number", "head"):
                    receipts[1]["evidence"]["stack"][1]["predecessors"][0][name == "head"] = value
                if name == "branch":
                    receipts[1]["evidence"]["stack"][1]["pull"]["base"] = value
                    receipts[3]["intent"]["original_base"] = value
                renew_readiness(receipts)
                self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_values_that_agree_but_were_never_written_are_provisional(self) -> None:
        """Repeat an impossible value at every place, so that only its own check can refuse it."""
        entry, merge = (1, "evidence", "stack", 1), (3, "evidence")
        cases: dict[str, tuple[str, list[Place], Any]] = {
            "number below one": ("receipt_missing", [(*entry, "pull", "number"), (*merge, "number"),
                                                     (*merge, "retarget", "number"), (3, "intent", "number"),
                                                     (3, "intent", "retarget", "number")], 0),
            "base beside the stack": ("receipt_missing", [(*entry, "pull", "base"), (3, "intent", "original_base")],
                                      "feat/other"),
            "target beside the base": ("receipt_missing", [(*entry, "target"), (*merge, "base"),
                                                           (*merge, "retarget", "base"),
                                                           (3, "intent", "retarget", "base"),
                                                           (3, "intent", "destination")], "release"),
            "no reviewed digest": ("receipt_missing", [(0, "evidence", "reviewed_digest"),
                                                       (0, "intent", "write", "after"),
                                                       (1, "intent", "reviewed_digest")], None)}
        for name, (reason, places, value) in cases.items():
            with self.subTest(name):
                receipts = self.project.receipts()
                for place in places:
                    receipts = changed(receipts, place, value)
                renew_readiness(receipts)
                self.assertEqual(self.cause(receipts), reason)
        with self.subTest("no tip of an unchanged closure"):
            receipts = changed(self.project.receipts(outcome="verified-no-op"), (5, "evidence", "tip"), None)
            self.assertEqual(self.cause(changed(receipts, (5, "intent", "tip"), None)), "closure_unconfirmed")
        with self.subTest("last entry without a merge"):
            receipts = changed(self.project.receipts(), (4, "intent", "target_tip"), pull(1)["merge_commit"])
            del receipts[3]
            self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_one_pull_request_is_not_merged_twice(self) -> None:
        receipts = self.project.receipts()
        entry = receipts[1]["evidence"]["stack"][1]
        entry["pull"]["number"] = receipts[3]["evidence"]["number"] = receipts[3]["intent"]["number"] = 1
        receipts[3]["evidence"]["retarget"]["number"] = receipts[3]["intent"]["retarget"]["number"] = 1
        renew_readiness(receipts)
        self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_contradicting_draft_and_development_receipts_are_provisional(self) -> None:
        self.assert_provisional("receipt_missing", [
            ((0, "intent", "spec"), ".ai/specs/008-other.md"), ((0, "evidence", "spec"), ".ai/specs/008-other.md"),
            ((0, "intent", "original_digest"), "9" * 64), ((0, "evidence", "original_digest"), "9" * 64),
            ((0, "intent", "original_blob"), "9" * 40), ((0, "evidence", "reviewed_digest"), "9" * 64),
            ((0, "evidence", "verdict"), "NEEDS WORK"), ((0, "evidence", "review_evidence"), "another review"),
            ((1, "intent", "spec"), ".ai/specs/008-other.md"), ((1, "intent", "base"), "release"),
            ((1, "intent", "reviewed_digest"), "9" * 64), ((1, "intent", "draft_receipt"), "another review"),
            ((0, "intent"), None), ((1, "intent"), None), ((2, "intent"), None)])

    def test_contradicting_closure_is_provisional(self) -> None:
        cases: list[tuple[Place, Any]] = [((5, "evidence", name), value) for name, value in {
            "repository": "other/project", "base": "release", "branch": "docs/other", "head": "9" * 40, "number": 9,
            "draft": True, "merged_at": None, "state": "open", "merge_commit": None}.items()]
        cases += [((5, "intent", "publication", name), value) for name, value in {
            "repository": "other/project", "base": "release", "branch": "docs/other"}.items()]
        cases += [((5, "intent", "head"), "9" * 40), ((5, "intent", "merge", "head"), "9" * 40),
                  ((5, "intent", "merge", "number"), 9), ((5, "intent", "delta"), []), ((5, "intent"), None)]
        self.assert_provisional("closure_unconfirmed", cases)
        self.assert_provisional("receipt_missing", [((4, "intent", "target_tip"), "9" * 40),
                                                    ((4, "intent", "destination"), "release")])
        self.assert_provisional("closure_unconfirmed",
                                [((5, "evidence", "tip"), "9" * 40), ((5, "intent", "tip"), "9" * 40),
                                 ((5, "intent", "delta"), [{"path": SPEC, "before": None, "after": None}])],
                                self.project.receipts(outcome="verified-no-op"))
        with self.subTest("the closure reuses a pull request of the stack"):
            receipts = self.project.receipts()
            receipts[5]["evidence"]["number"] = receipts[5]["intent"]["merge"]["number"] = 2
            self.assertEqual(self.cause(receipts), "closure_unconfirmed")

    def test_closure_must_be_the_last_recorded_attempt(self) -> None:
        final, receipts = pull(3), self.project.receipts()
        last = {"branch": final["branch"], "parent": PINNED_TIP, "tree": "b" * 40, "head": final["head"],
                "number": 3, "state": "published", "replacements": [], "review": passed_review("b" * 40),
                "superseded_at": None}
        earlier = {**last, "branch": "docs/earlier", "head": "8" * 40, "number": 4, "state": "superseded",
                   "review": None}
        self.assertIsNone(self.cause(receipts, closure_attempts=[earlier, last]))
        cases: list[Any] = [[last, earlier], [], None, [None], {"-1": last}]
        cases += [[{**last, **change}] for change in ({"branch": "docs/other"}, {"head": "9" * 40}, {"number": 9},
                                                      {"state": "superseded"})]
        for attempts in cases:
            with self.subTest(attempts=attempts):
                self.assertEqual(self.cause(receipts, closure_attempts=attempts), "closure_unconfirmed")

    def test_swapped_merges_are_provisional_although_the_finalization_names_the_last_one(self) -> None:
        receipts = self.project.receipts()
        receipts[2], receipts[3] = receipts[3], receipts[2]
        receipts[4]["intent"]["target_tip"] = receipts[3]["evidence"]["merge_commit"]
        self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_closure_values_that_agree_but_were_never_written_are_provisional(self) -> None:
        publication, merge = (5, "intent", "publication"), (5, "intent", "merge")
        cases: list[tuple[str, tuple[Any, ...], Any]] = [
            ("repository", publication, "other/project"), ("base", publication, "release"),
            ("branch", publication, None), ("number", merge, 0), ("number", merge, 1.5)]
        for name, place, value in cases:
            with self.subTest(name, value=value):
                receipts = changed(self.project.receipts(), (5, "evidence", name), value)
                self.assertEqual(self.cause(changed(receipts, (*place, name), value)), "closure_unconfirmed")

    def test_complete_receipts_in_an_open_stage_are_provisional(self) -> None:
        receipts = self.project.receipts()
        self.assertEqual(self.cause(receipts, self.written_report(receipts), stage="closure"), "stage_open")

    def test_unneeded_retarget_must_still_agree(self) -> None:
        self.assert_provisional("receipt_missing", [((2, "evidence", "retarget"), {})])

    def test_retarget_shows_an_open_pull_request(self) -> None:
        self.assert_provisional("receipt_missing", [((3, "evidence", "retarget", name), value) for name, value in
                                                    (("state", "closed"), ("state", None), ("draft", True))])

    def test_attempts_repeat_their_publication_and_end_before_the_next_one(self) -> None:
        """The controller publishes no closure while the pull request of an earlier one is open."""
        final, receipts = pull(3), self.project.receipts()
        last = {"branch": final["branch"], "parent": PINNED_TIP, "tree": "b" * 40, "head": final["head"],
                "number": 3, "state": "published", "replacements": [], "review": passed_review("b" * 40),
                "superseded_at": None}
        earlier = {**last, "branch": "docs/earlier", "head": "8" * 40, "number": 4, "state": "superseded",
                   "review": None, "superseded_at": "2026-06-01T08:40:00Z"}
        self.assertIsNone(self.cause(receipts, closure_attempts=[earlier, last]))
        for attempts in ([earlier, {**last, "parent": "9" * 40}],
                         [earlier, {**last, "tree": "9" * 40, "review": passed_review("9" * 40)}],
                         [{**earlier, "state": "published"}, last], [None, last]):
            with self.subTest(attempts=attempts):
                self.assertEqual(self.cause(receipts, closure_attempts=attempts), "closure_unconfirmed")

    def test_rebuilt_closure_needs_a_passed_review_of_its_tree(self) -> None:
        final, receipts = pull(3), self.project.receipts()
        first = {"branch": final["branch"], "parent": PINNED_TIP, "tree": "b" * 40, "head": final["head"],
                 "number": 3, "state": "published", "replacements": [], "review": None, "superseded_at": None}
        earlier = {**first, "branch": "docs/earlier", "head": "8" * 40, "number": 4, "state": "superseded"}
        passed = passed_review("b" * 40)
        self.assertIsNone(self.cause(receipts, closure_attempts=[first]), "a first closure needs no review")
        self.assertIsNone(self.cause(receipts, closure_attempts=[earlier, {**first, "review": passed}]))
        reviews = {"none": None, "another tree": passed_review("9" * 40), "failed": {**passed, "result": "fail"},
                   "no reviewer": {**passed, "provenance": ""}, "no time": {**passed, "observed_at": "yesterday"},
                   "additional field": {**passed, "extra": "text"}, "no object": "pass"}
        for name, review in reviews.items():
            with self.subTest(name):
                attempts = [earlier, {**first, "review": review}]
                self.assertEqual(self.cause(receipts, closure_attempts=attempts), "closure_unconfirmed")
        with self.subTest("no field"):
            unreviewed = {name: value for name, value in first.items() if name != "review"}
            self.assertEqual(self.cause(receipts, closure_attempts=[earlier, unreviewed]), "closure_unconfirmed")

    def test_number_does_not_repeat_a_truth_value(self) -> None:
        """JSON separates these types although Python compares 1 with true and 0 with false as equal."""
        self.assert_provisional("receipt_missing", [
            ((2, "evidence", "number"), True), ((2, "evidence", "number"), 1.0), ((2, "evidence", "draft"), 0),
            ((2, "intent", "number"), True), ((1, "evidence", "stack", 0, "pull", "draft"), 0),
            ((3, "evidence", "retarget", "draft"), 0)])
        self.assert_provisional("closure_unconfirmed", [((5, "evidence", "draft"), 0)])
        receipts = self.project.receipts()
        report = changed(self.written_report(receipts), ("closure", "draft"), 0)
        with self.subTest("report"):
            self.assertEqual(self.cause(receipts, report), "terminal_report_incomplete")
        with self.subTest("archive intent"):
            receipts = changed(receipts, (4, "evidence", "archive_intent", "move_spec"), 1)
            self.assert_unresolved(self.project.managed(self.project.record(receipts)), "outcome_mismatch")

    def test_report_that_differs_from_the_receipts_is_provisional(self) -> None:
        receipts = self.project.receipts()
        report = self.written_report(receipts)
        values: Json = {"pull_requests": [], "task_original": "/other/task", "task_current": "/other/task",
                        "starting_tip": "9" * 40, "integration_tip": "9" * 40, "spec_current": SPEC,
                        "deployment": "attested", "decisions": [{"id": "decision-1"}], "recovered_errors": [{}],
                        "blocker": "publication was interrupted"}
        cases: list[tuple[Place, Any]] = [((name,), value) for name, value in values.items()]
        cases += [(("pull_requests", index, name), "9" * 40) for index in (0, 2)
                  for name in ("url", "head", "merge_commit")]
        cases += [(("pull_requests",), report["pull_requests"][:2]),
                  (("pull_requests",), report["pull_requests"][::-1])]
        for place, value in cases:
            with self.subTest(place=place, value=value):
                self.assertEqual(self.cause(receipts, changed(report, place, value)), "terminal_report_incomplete")
        for name in report:
            with self.subTest(removed=name):
                rest = {key: value for key, value in report.items() if key != name}
                self.assertEqual(self.cause(receipts, rest), "terminal_report_incomplete")

    def test_report_that_lists_the_former_merge_is_provisional(self) -> None:
        receipts = self.project.receipts()
        report = self.written_report(receipts)
        moved = changed(receipts, (2, "evidence", "merge_commit"), "9" * 40)
        moved[2]["evidence"]["accepted_target"] = "9" * 40
        self.assertEqual(self.cause(moved, report), "terminal_report_incomplete")

    def test_record_that_differs_from_its_receipts_is_provisional(self) -> None:
        receipts = self.project.receipts()
        for name, value in {"starting_tip": "9" * 40, "spec_current": SPEC, "original_digest": "9" * 64,
                            "original_blob": "9" * 40}.items():
            with self.subTest(name):
                report = self.written_report(receipts, **{name: value})
                report["starting_tip"] = value if name == "starting_tip" else STARTING_TIP
                self.assertEqual(self.cause(receipts, report, **{name: value}), "receipt_missing")

    def test_stages_that_the_controller_never_records_are_provisional(self) -> None:
        """The controller accepts each stage once and in order, and only the integration more than once."""
        draft, development, first, second, final, closed = self.project.receipts()
        cases = {"no draft": [development, first, second, final, closed],
                 "repeated draft": [draft, draft, development, first, second, final, closed],
                 "repeated development": [draft, development, development, first, second, final, closed],
                 "closure before finalization": [draft, development, first, second, closed, final],
                 "finalization before a merge": [draft, development, first, final, second, closed],
                 "development before the draft": [development, draft, first, second, final, closed],
                 "swapped merges": [draft, development, second, first, final, closed],
                 "repeated merge": [draft, development, first, first, final, closed]}
        for name, receipts in cases.items():
            with self.subTest(name):
                self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_finalization_receipt_repeats_the_paths_of_the_journal(self) -> None:
        for name, value, reason in (("spec_original", "/other/spec.md", "identity_mismatch"),
                                    ("archive_intent", {}, "outcome_mismatch")):
            with self.subTest(name):
                receipts = changed(self.project.receipts(), (4, "evidence", name), value)
                self.assert_unresolved(self.project.managed(self.project.record(receipts)), reason)


class MalformedPartTests(ClosureCase):
    def test_answer_with_contradicting_completion_is_refused(self) -> None:
        self.project.write_response(status="incomplete", complete=True)
        self.assert_unresolved(self.project.candidate(), "finish_not_complete")

    def test_receipt_parts_of_another_type_are_refused(self) -> None:
        for place, reason in (((4, "intent"), "identity_mismatch"), ((0, "evidence"), "record_invalid")):
            for value in (None, "text", []):
                with self.subTest(place=place, value=value):
                    record = self.project.record(changed(self.project.receipts(), place, value))
                    self.assert_unresolved(self.project.managed(record), reason)

    def test_malformed_manifest_rows_are_refused(self) -> None:
        archive = self.project.archive()
        listed = json.loads((archive / MANIFEST).read_bytes())
        candidate = self.project.relocated(archive)
        row = listed["files"][0]
        for files in (None, 5, [None], [5], [{**row, "extra": 1}], [{**row, "path": 5}], [{**row, "path": []}],
                      [{**row, "size": float(row["size"])}], [{**row, "sha256": None}]):
            with self.subTest(files=files):
                self.project.write(archive / MANIFEST, encoded({**listed, "files": files}))
                self.assert_unresolved(candidate, "record_invalid")

    def test_malformed_names_and_reasons_of_a_candidate_are_refused(self) -> None:
        for change in ({"task_id": "one\ntwo"}, {"mode": "other", "response": None},
                       {"parent_run": {"status": "open", "reason": 5}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                closure.verify_candidate(self.project.candidate(**change), read_bytes)


class FinishTimeTests(ClosureCase):
    LATE = "2026-06-02T07:30:00+00:00"
    EARLIER = "2026-06-02T07:00:00Z"

    def reasons(self, recorded_at: str, **journal: Any) -> list[str]:
        self.project.write_journal(**journal)
        correction = self.project.correction(decision="reopened", recorded_at=recorded_at)
        return self.verify(self.project.candidate(corrections=[correction]))["reasons"]

    def test_correction_must_be_later_than_every_time_of_the_journal(self) -> None:
        late, receipt = self.LATE, {**self.project.action_receipt(), "observed_at": self.LATE}
        candidate = {"branch": "feat/part-1", "pr_receipt": {"state": "MERGED", "merged_at": late}}
        cases: Json = {
            "created_at": late, "command_attempts": [{**attempt(1), "observed_at": late}],
            "attestations": {"audit": {"observed_at": late}}, "action_receipts": [receipt],
            "action_history": [[receipt]], "recovery": [{"verified_at": late}],
            "operations": {"cleanup": {"checkpoint": "verified", "attempts": [], "observation": receipt}},
            "remote_rebindings": [{"from": "old/name", "to": "new/name", "verified_at": late}],
            "knowledge_rendered_at": late, "knowledge_change_provenance": {"observed_at": late},
            "knowledge_delta_replacements": [{"id": "change-1", "review": {"observed_at": late}}],
            "repositories": [{"path": "/repository", "candidates": [candidate]}],
            "adoption": {"observed_at": late}}
        for name, value in cases.items():
            with self.subTest(name):
                self.assertEqual(self.reasons(self.EARLIER, **{name: value}), ["correction_invalid"])
                self.assertEqual(self.reasons(AFTER_FINISH, **{name: value}), [])

    def test_unreadable_time_prevents_only_the_order_of_a_correction(self) -> None:
        for value in ("unknown", "2026-06-01T10:00:00", 5):
            with self.subTest(value):
                recovery = [{"verified_at": value}]
                self.assertEqual(self.reasons(AFTER_FINISH, recovery=recovery), ["correction_invalid"])
                self.proof(self.project.candidate())
        self.assertEqual(self.reasons(AFTER_FINISH, recovery=[{"verified_at": None}]), [])


class NumberAndPlaceTests(ClosureCase):
    def test_number_beyond_the_range_is_refused_with_a_reason(self) -> None:
        def overflowing(document: Json, place: Place) -> bytes:
            return encoded(changed(document, place, "overflow")).replace(b'"overflow"', b"1e999")

        for place in (("outcomes", "audit"), ("manifest", "spec_sha256"), ("command_attempts", 0, "exit_code")):
            with self.subTest(place=place):
                data = overflowing(self.project.document, place)
                self.project.write(self.project.journal, data)
                self.project.write_response(revision=digest(data))
                self.assert_unresolved(self.project.candidate(), "journal_invalid")
        self.project.restore()
        self.project.write(self.project.response, overflowing(self.project.answer(), ("failures",)))
        self.assert_unresolved(self.project.candidate(), "record_invalid")
        record = self.project.delivered()
        document = json.loads(record.read_bytes())
        self.project.write(record, overflowing(document, ("receipts", 0, "evidence", "extra")))
        self.assert_unresolved(self.project.managed(record), "record_invalid")
        archive = self.project.archive()
        listed = json.loads((archive / MANIFEST).read_bytes())
        self.project.write(archive / MANIFEST, overflowing(listed, ("files", 0, "size")))
        self.assert_unresolved(self.project.relocated(archive), "record_invalid")

    def test_live_journal_is_read_although_the_candidate_names_none(self) -> None:
        archive = self.project.archive()
        candidate = self.project.candidate(journal=None, archives=[str(archive)])
        journal = next(item for item in self.proof(candidate)["evidence"] if item["role"] == "journal")
        self.assertEqual(journal["path"], str(self.project.journal))
        self.project.write(self.project.journal, encoded({**self.project.document, "complete": False}))
        self.assert_unresolved(candidate, "journal_changed")

        def refuse(path: str | Path) -> bytes:
            if Path(path) == self.project.journal:
                raise PermissionError("no access")
            return read_bytes(path)
        self.assert_unresolved(candidate, "evidence_unavailable", refuse)

    def test_unreadable_manifest_is_inconclusive_after_the_worktree_is_gone(self) -> None:
        archive = self.project.archive()

        def refuse(path: str | Path) -> bytes:
            if Path(path) == archive / MANIFEST:
                raise PermissionError("no access")
            return read_bytes(path)
        self.assert_unresolved(self.project.relocated(archive, journal=None), "evidence_unavailable", refuse)

    def test_manifest_is_accepted_up_to_the_limit_of_its_writer(self) -> None:
        archive = self.project.archive()
        manifest = (archive / MANIFEST).read_bytes()
        candidate = self.project.relocated(archive)
        for size, expected in ((MANIFEST_LIMIT, "verified"), (MANIFEST_LIMIT + 1, "unresolved")):
            def padded(path: str | Path, length: int = size) -> bytes:
                return manifest.ljust(length) if Path(path) == archive / MANIFEST else read_bytes(path)
            with self.subTest(size):
                result = self.verify(candidate, padded)
                self.assertEqual((result["status"], result["reasons"]),
                                 (expected, [] if expected == "verified" else ["record_invalid"]))


class KnowledgeBaselineTests(ClosureCase):
    def verdicts(self, **journal: Any) -> tuple[bool, Json]:
        """Return the verdicts of the controller and the verifier. The tree of the commit is empty."""
        self.project.write_journal(knowledge_files=[{"path": ".ai/memory/state.md"}], **journal)
        with mock.patch("delivery_closure.commit_tree", return_value={}):
            try:
                accepted_finish(self.project.root, json.loads(self.project.response.read_bytes()))
                accepted = True
            except Blocked:
                accepted = False
        return accepted, self.verify(self.project.candidate())

    def test_index_must_name_the_integrated_tip(self) -> None:
        root = str(self.project.root)
        index = {root: {"head": PINNED_TIP, "entries_sha256": digest(b"[]")}}
        repository = {"path": root, "integration": {"tip": PINNED_TIP}}
        accepted, result = self.verdicts(knowledge_indexes=index, repositories=[repository])
        self.assertEqual((accepted, result["status"]), (True, "verified"))
        cases: dict[str, tuple[Any, Any]] = {
            "no index": ({}, [repository]),
            "index of another checkout": ({"/other": index[root]}, [repository]),
            "another head": ({root: {**index[root], "head": "9" * 40}}, [repository]),
            "no head": ({root: {}}, [repository]),
            "no repository": (index, []), "two repositories": (index, [repository, repository]),
            "another tip": (index, [{**repository, "integration": {"tip": "9" * 40}}]),
            "no tip on both sides": ({root: {"head": None}}, [{"path": root, "integration": {}}])}
        for name, (indexes, repositories) in cases.items():
            with self.subTest(name):
                accepted, result = self.verdicts(knowledge_indexes=indexes, repositories=repositories)
                self.assertFalse(accepted)
                self.assertEqual((result["status"], result["reasons"]), ("unresolved", ["journal_invalid"]))


class RepeatedValueTests(ClosureCase):
    """Values that a synthetic record repeats at places which one real delivery does not have together."""

    cause = DeliveryConsistencyTests.cause
    written_report = DeliveryConsistencyTests.written_report
    assert_provisional = DeliveryConsistencyTests.assert_provisional

    def rebuilt(self, **changes: Any) -> tuple[list[Json], Json]:
        """Return receipts and record fields of a closure that was planned twice."""
        receipts = self.project.receipts()
        intent = receipts[5]["intent"]
        first = Checkpoints.attempt({"branch": "docs/earlier", "parent": "e" * 40, "tree": "6" * 40}, [])
        first.update(head="8" * 40, number=4, state="superseded", superseded_at="2026-06-01T08:40:00Z")
        last = Checkpoints.attempt(intent["publication"], [])
        last.update(head=intent["head"], number=3, state="published", review=passed_review("b" * 40))
        plan = {"tip": "e" * 40, "delta": intent["delta"], "head": "8" * 40,
                "publication": {**intent["publication"], "branch": "docs/earlier", "parent": "e" * 40,
                                "tree": "6" * 40},
                "merge": {"number": 4, "head": "8" * 40, "tip": "e" * 40, "tree": "6" * 40}}
        return receipts, {"closure_attempts": [first, last], "superseded_plans": [plan], **changes}

    def outside(self) -> list[Json]:
        """Return receipts of pull requests that somebody merged before the delivery planned it."""
        return self.merged_outside(self.project.receipts(), 2, 3)

    @staticmethod
    def merged_outside(receipts: list[Json], *indexes: int) -> list[Json]:
        for index in indexes:
            row, tip = receipts[index], receipts[index - 1]["evidence"].get("accepted_target", STARTING_TIP)
            row["intent"] = {name: row["intent"][name] for name in ("number", "head", "destination", "original_base")}
            row["intent"].update(target_tip=tip, external=True)
            row["evidence"].update(retarget=None, external=True)
        return receipts

    def indexed(self) -> Json:
        """Return the fields of a journal that read the knowledge at the integrated tip."""
        root = str(self.project.root)
        return {"knowledge_indexes": {root: {"head": PINNED_TIP, "entries_sha256": "5" * 64}},
                "repositories": [{"path": root, "integration": {"tip": PINNED_TIP}}]}

    def finished(self, receipts: list[Json], **fields: Any) -> list[Json]:
        """Let the journal of the finish and its receipt hold the same other values."""
        self.project.write_journal(**fields)
        receipts[4]["evidence"].update(fields, revision=digest(self.project.journal.read_bytes()))
        return receipts

    def with_knowledge(self, receipts: list[Json], path: str, before: Any) -> list[Json]:
        """Let the finish change a shared file, and let the closure start from the given text of it."""
        fields = {"knowledge_files": [{"path": path, "before_sha256": "1" * 64}],
                  "knowledge_changes": [{"path": path, "before_sha256": "1" * 64, "after_sha256": "2" * 64}],
                  **self.indexed()}
        self.finished(receipts, **fields)[4]["evidence"].update(knowledge_baseline={path: ["100644", "c" * 40]})
        row = {"path": path, "before": before, "after": [before[0] if before else "100644", "e" * 40]}
        delta = [*receipts[5]["intent"]["delta"], row]
        return changed(receipts, (5, "intent", "delta"), sorted(delta, key=lambda one: one["path"]))

    def test_draft_without_a_write_keeps_its_original_digest(self) -> None:
        receipts = self.project.receipts()
        del receipts[0]["intent"]["write"]
        self.assertEqual(self.cause(receipts), "receipt_missing", "a revision needs its write")
        receipts[0]["evidence"]["reviewed_digest"] = receipts[1]["intent"]["reviewed_digest"] = DRAFT_DIGEST
        self.assertIsNone(self.cause(receipts))

    def test_shapes_of_a_merge_outside_the_delivery_stay_complete(self) -> None:
        """An owner can merge before any plan, after the plan, or after the delivery changed the base."""
        planned = self.project.receipts()
        planned[3]["evidence"]["external"] = True
        self.assertIsNone(self.cause(planned), "a retarget receipt moves to the merge receipt")
        self.assert_provisional("receipt_missing", [((3, "evidence", "retarget"), None),
                                                    ((3, "intent", "retarget", "base"), "release")], planned)
        without = copy.deepcopy(planned)
        del without[3]["intent"]["retarget"]
        without[3]["evidence"]["retarget"] = None
        self.assertIsNone(self.cause(without))

    def test_retarget_that_agrees_in_both_places_still_names_the_pull_request(self) -> None:
        for name, value in {"repository": "other/project", "number": 9, "branch": "feat/other", "head": "9" * 40,
                            "base": "release", "state": "closed", "draft": True}.items():
            with self.subTest(name):
                receipts = changed(self.project.receipts(), (3, "evidence", "retarget", name), value)
                self.assertEqual(self.cause(changed(receipts, (3, "intent", "retarget", name), value)),
                                 "receipt_missing")
        with self.subTest("a merge that needed no retarget"):
            receipts = changed(self.project.receipts(), (2, "evidence", "retarget"), {})
            self.assertEqual(self.cause(changed(receipts, (2, "intent", "retarget"), {})), "receipt_missing")

    def test_earlier_plan_repeats_its_merge(self) -> None:
        receipts = self.project.receipts()
        plan = {**receipts[3]["intent"], "target_tip": "9" * 40, "expected_tree": "9" * 40}
        early = {name: value for name, value in plan.items() if name != "retarget"}
        self.assertIsNone(self.cause(receipts, superseded_plans=[early, plan]))
        # The plan of a merge is no publication of a closure.
        self.assertIsNone(self.cause(self.project.receipts(outcome="verified-no-op"), superseded_plans=[early, plan]))
        for place, value in ((("number",), 1), (("number",), 9), (("head",), "9" * 40), (("original_base",), "main"),
                             (("destination",), "release"), (("retarget", "head"), "9" * 40)):
            with self.subTest(place=place, value=value):
                self.assertEqual(self.cause(receipts, superseded_plans=[changed(plan, place, value)]),
                                 "receipt_missing")

    def test_rebuilt_closure_repeats_its_plan(self) -> None:
        receipts, fields = self.rebuilt()
        self.assertIsNone(self.cause(receipts, **fields))
        cases = {"tip": ((5, "intent", "tip"), "9" * 40), "tree": ((5, "intent", "merge", "tree"), "9" * 40)}
        for name, (place, value) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.cause(changed(receipts, place, value), **fields), "closure_unconfirmed")
        with self.subTest("a base that moved without the closure paths gives another tree"):
            moved = changed(receipts, (5, "intent", "merge"), {**receipts[5]["intent"]["merge"], "tip": "9" * 40,
                                                               "tree": "9" * 40})
            self.assertIsNone(self.cause(moved, **fields))
        for place, value in ((("branch",), "feat/part-1"), (("branch",), "main"), (("branch",), "feat/part-3"),
                             (("number",), 3), (("number",), 1)):
            with self.subTest("earlier attempt", place=place, value=value):
                plan = fields["superseded_plans"][0]
                part = "publication" if place == ("branch",) else "merge"
                again = {"closure_attempts": changed(fields["closure_attempts"], (0, *place), value),
                         "superseded_plans": [changed(plan, (part, *place), value)]}
                self.assertEqual(self.cause(receipts, **again), "closure_unconfirmed")

    def test_first_closure_can_start_after_the_accepted_tip(self) -> None:
        receipts = changed(self.project.receipts(), (5, "intent", "tip"), "9" * 40)
        self.assertIsNone(self.cause(receipts))

    def test_earlier_closure_plan_repeats_its_attempt(self) -> None:
        receipts, fields = self.rebuilt()
        plan = fields["superseded_plans"][0]
        for place in (("head",), ("publication", "branch"), ("publication", "parent"), ("publication", "tree"),
                      ("publication", "base"), ("publication", "repository"), ("merge", "number"), ("merge", "head"),
                      ("merge", "tree")):
            with self.subTest(place=place):
                value = 9 if place[-1] == "number" else "9" * 40
                self.assertEqual(self.cause(receipts, **{**fields, "superseded_plans": [changed(plan, place, value)]}),
                                 "closure_unconfirmed")
        with self.subTest("plan without a commit"):
            planned = {name: plan[name] for name in ("tip", "delta", "publication")}
            self.assertIsNone(self.cause(receipts, **{**fields, "superseded_plans": [planned]}))

    def test_refused_request_repeats_its_pull_request(self) -> None:
        receipts = self.project.receipts()
        common = {"action": "merge", "repository": "sample/project", "target": "main", "tree": "b" * 40}
        requests = {"receipt_missing": {**common, "stage": "integration", "number": 2, "branch": "feat/part-2",
                                        "head": pull(2)["head"], "original_base": "feat/part-1",
                                        "target_tip": pull(1)["merge_commit"]},
                    "closure_unconfirmed": {**common, "stage": "closure", "target_tip": PINNED_TIP,
                                             "number": 3, "branch": "feat/part-3",
                                            "head": pull(3)["head"], "original_base": "main"}}
        for reason, operation in requests.items():
            row = {"operation": operation, "outcome": "transient-no-effect", "retry_not_before": None}
            self.assertIsNone(self.cause(receipts, recovered_errors=[row]))
            for name in ("stage", "number", "repository", "branch", "head", "original_base", "target"):
                with self.subTest(reason, name=name):
                    value = 9 if name == "number" else "other/name"
                    refused = [changed(row, ("operation", name), value)]
                    # An unknown stage belongs to no closure.
                    expected = "receipt_missing" if name == "stage" else reason
                    self.assertEqual(self.cause(receipts, recovered_errors=refused), expected)

    def test_merge_outside_the_delivery_starts_at_the_accepted_target(self) -> None:
        receipts = self.outside()
        self.assertIsNone(self.cause(receipts))
        self.assert_provisional("receipt_missing", [
            ((2, "intent", "target_tip"), "9" * 40), ((3, "intent", "target_tip"), "9" * 40),
            ((3, "intent", "target_tip"), STARTING_TIP), ((3, "intent", "external"), False),
            ((3, "intent", "external"), 1), ((3, "evidence", "external"), False), ((3, "evidence", "external"), None),
            ((2, "evidence", "external"), 1)], receipts)
        with self.subTest("only the receipt says so"):
            claimed = changed(self.project.receipts(), (3, "evidence", "external"), False)
            self.assertEqual(self.cause(claimed), "receipt_missing")
        with self.subTest("only the intent says so"):
            # This pull request needs no retarget, so only the missing field can refuse it.
            del receipts[2]["evidence"]["external"]
            self.assertEqual(self.cause(receipts), "receipt_missing")

    def known(self, outcome: str, rows: Json, *, moved: bool = False, baseline: Any = None,
              path: str = "AGENTS.md") -> list[Json]:
        """Return a delivery whose finish has these receipts of one knowledge file, and whose closure omits it."""
        def receipt(before: str, after: str) -> Json:
            return {"path": path, "before_sha256": before * 64, "after_sha256": after * 64}
        index = {str(self.project.root): {"head": PINNED_TIP, "entries_sha256": "5" * 64}}
        earlier = {str(self.project.root): {"head": ("9" if moved else "d") * 40, "entries_sha256": "6" * 64}}
        archive = {**self.project.document["archive_intent"], "current_links": [receipt(*row) for row in rows["links"]]}
        fields = {"knowledge_files": [{"path": path, "before_sha256": "1" * 64}],
                  "knowledge_changes": [receipt(*row) for row in rows["changes"]], "archive_intent": archive,
                  "knowledge_indexes": index, "knowledge_index_history": [earlier],
                  "repositories": [{"path": str(self.project.root), "integration": {"tip": PINNED_TIP}}]}
        self.project.restore()
        receipts = self.finished(self.project.receipts(outcome=outcome), **fields)
        receipts[4]["evidence"].update(knowledge_baseline={path: baseline})
        return receipts

    def test_closure_holds_every_knowledge_file_that_the_finish_changed(self) -> None:
        file = ["100644", "c" * 40]
        for outcome in ("published", "verified-no-op"):
            for changes, links, refused in ((["12"], [], True), ([], ["12"], True), (["12"], ["23"], True),
                                            (["11"], ["12"], True), (["11"], [], False), (["12"], ["21"], False),
                                            ([], [], False)):
                with self.subTest(outcome, changes=changes, links=links):
                    receipts = self.known(outcome, {"changes": changes, "links": links}, baseline=file)
                    self.assertEqual(self.cause(receipts), "closure_unconfirmed" if refused else None)
            one = {"changes": ["12"], "links": []}
            with self.subTest(outcome, file="not tracked"):
                self.assertIsNone(self.cause(self.known(outcome, one)))
            with self.subTest(outcome, file="committed by the owner before the finish"):
                self.assertIsNone(self.cause(self.known(outcome, one, moved=True, baseline=file)))
            with self.subTest(outcome, finish="of an earlier controller"):
                receipts = self.known(outcome, one, baseline=file)
                del receipts[4]["evidence"]["knowledge_baseline"]
                self.assertIsNone(self.cause(receipts, **EARLIER))
                self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_rebuilt_closure_holds_every_file_that_only_the_finish_may_change(self) -> None:
        """The controller refuses a base that changed such a file. A shared file can already have its text there."""
        _, fields = self.rebuilt()
        change, link, file = {"changes": ["12"], "links": []}, {"changes": [], "links": ["12"]}, ["100644", "c" * 40]
        cases: dict[str, tuple[Json, Json, bool]] = {
            "a file of the delivery alone": (change, {"baseline": file}, True),
            "a file without another text": ({"changes": ["11"], "links": []}, {"baseline": file}, False),
            "a file that is not tracked": (change, {}, False),
            "a file that the owner committed": (change, {"baseline": file, "moved": True}, False),
            "a file with a moved link": (link, {"baseline": file}, False),
            "a file with recorded changes": (change, {"baseline": file, "path": ".ai/memory/state.md"}, False),
            "a file with links": (change, {"baseline": file, "path": ".ai/README.md"}, False)}
        for name, (rows, options, refused) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.cause(self.known("published", rows, **options), **fields),
                                 "closure_unconfirmed" if refused else None)

    def test_draft_changes_only_its_own_specification(self) -> None:
        place = (0, "evidence", "admitted_paths")
        tracked = changed(self.project.receipts(), (0, "intent", "original_blob"), "a" * 40)
        for paths in ([], [SPEC]):
            self.assertIsNone(self.cause(changed(tracked, place, paths), original_blob="a" * 40))
        for paths in (["src/other.py"], [SPEC, "src/other.py"], [SPEC, SPEC], SPEC, None):
            with self.subTest(paths=paths):
                self.assertEqual(self.cause(changed(tracked, place, paths), original_blob="a" * 40), "receipt_missing")
        with self.subTest("an untracked specification is no tracked change"):
            self.assertEqual(self.cause(changed(self.project.receipts(), place, [SPEC])), "receipt_missing")

    def test_first_closure_repeats_the_replacements_of_the_finish(self) -> None:
        texts = [{"id": "done", "after": "text"}]
        attempts = [{**self.rebuilt()[1]["closure_attempts"][1], "review": None}]

        def finish(recorded: list[Json], receipts: list[Json]) -> list[Json]:
            self.finished(receipts, knowledge_delta_replacements=recorded)
            return receipts
        for recorded, repeated, accepted in ((texts, texts, True), ([], [], True), (texts, [], False),
                                             ([], texts, False), (texts, [{**texts[0], "after": "other"}], False)):
            with self.subTest(finish=recorded, attempt=repeated):
                self.project.restore()
                receipts = finish(recorded, self.project.receipts())
                cause = self.cause(receipts, closure_attempts=changed(attempts, (0, "replacements"), repeated))
                self.assertEqual(cause, None if accepted else "closure_unconfirmed")
        with self.subTest("the record of an earlier controller lists no attempts"):
            self.project.restore()
            self.assertIsNone(self.cause(finish(texts, self.project.receipts())))
        with self.subTest("a rebuilt closure can have other texts"):
            self.project.restore()
            receipts, fields = self.rebuilt()
            self.assertIsNone(self.cause(finish(texts, receipts), **fields))

    def test_first_closure_starts_from_the_knowledge_of_the_finish(self) -> None:
        for path, accepted_when_rebuilt in (("AGENTS.md", False), (".ai/memory/state.md", True)):
            for before, accepted in ((["100644", "c" * 40], True), (["100644", "d" * 40], False), (None, False),
                                     (["100755", "c" * 40], False)):
                with self.subTest(path=path, before=before):
                    self.project.restore()
                    receipts = self.with_knowledge(self.project.receipts(), path, before)
                    self.assertEqual(self.cause(receipts), None if accepted else "closure_unconfirmed")
            with self.subTest("a rebuilt closure starts from a later base", path=path):
                self.project.restore()
                receipts, fields = self.rebuilt()
                receipts = self.with_knowledge(receipts, path, ["100644", "d" * 40])
                self.assertEqual(self.cause(receipts, **fields),
                                 None if accepted_when_rebuilt else "closure_unconfirmed")

    def test_closure_changes_only_what_the_finish_names(self) -> None:
        delta = (5, "intent", "delta")
        gone, added = self.project.receipts()[5]["intent"]["delta"]
        foreign = {"path": "src/other.py", "before": ["100644", "a" * 40], "after": ["100644", "c" * 40]}
        for name, rows in {"foreign file": [gone, added, foreign], "half of a move": [gone],
                           "other half of a move": [added], "a move that leaves its source": [
                               {**gone, "after": ["100644", "a" * 40]}, added],
                           "a move onto a file": [gone, {**added, "before": ["100644", "a" * 40]}],
                           "a move with another text": [gone, {**added, "after": ["100644", "c" * 40]}],
                           "a move with another mode": [gone, {**added, "after": ["100755", "a" * 40]}],
                           "the same file twice": [gone, gone, added]}.items():
            with self.subTest(name):
                self.assertEqual(self.cause(changed(self.project.receipts(), delta, rows)), "closure_unconfirmed")

    def test_archived_task_files_change_only_as_the_finish_says(self) -> None:
        """The finish writes the state file and the links that move. Every other file keeps its text."""
        manifest = {**self.project.document["manifest"], "task_files": dict.fromkeys(
            ("state.md", "plan.md", "notes.md"), digest(ORIGINAL_STATE.encode()))}
        link = {"kind": "task", "name": "plan.md", "before_sha256": "1" * 64, "after_sha256": "2" * 64}
        fields = {"manifest": manifest,
                  "archive_intent": {**self.project.document["archive_intent"], "moving_links": [link]}}
        self.project.write_journal(**fields)
        receipts = self.project.receipts(accepted_finish(self.project.root, self.project.answer(**fields)))
        source = self.project.original_task.relative_to(self.project.root).as_posix()
        for name, text, accepted in (("state.md", "c", True), ("plan.md", "c", True), ("notes.md", "a", True),
                                     ("notes.md", "c", False), ("other.md", "a", False)):
            with self.subTest(name=name, text=text):
                rows = [{"path": f"{source}/{name}", "before": ["100644", "a" * 40], "after": None},
                        {"path": f"{ARCHIVED_TASK}/{name}", "before": None, "after": ["100644", text * 40]}]
                delta = sorted([*receipts[5]["intent"]["delta"], *rows], key=lambda one: one["path"])
                self.assertEqual(self.cause(changed(receipts, (5, "intent", "delta"), delta)),
                                 None if accepted else "closure_unconfirmed")

    def accepted_closure(self, files: Json, *, moved: bool = False, late: bool = False) -> list[Json]:
        """Return a delivery whose pull requests changed these files, and whose closure moves only the state file."""
        receipts = self.project.receipts()
        accepted = receipts[4]["intent"]["target_tip"]
        for number, entry in enumerate(receipts[1]["evidence"]["stack"], start=1):
            entry["changes"] += [[path, file] for part, path, file in files if part == number]
        if moved:
            receipts[3]["intent"]["target_tip"] = "7" * 40
        source = self.project.original_task.relative_to(self.project.root).as_posix()
        intent = receipts[5]["intent"]
        intent["delta"] = [{"path": f"{ARCHIVED_TASK}/state.md", "before": None, "after": ["100644", "c" * 40]},
                           {"path": f"{source}/state.md", "before": ["100644", "a" * 40], "after": None}]
        if not late:
            intent["tip"] = intent["publication"]["parent"] = intent["merge"]["tip"] = accepted
        return receipts

    def with_specification(self, receipts: list[Json], text: str, mode: str = "100644") -> list[Json]:
        file = [mode, text * 40]
        rows = [{"path": SPEC, "before": file, "after": None}, {"path": ARCHIVED_SPEC, "before": None, "after": file}]
        return changed(receipts, (5, "intent", "delta"), [*rows, *receipts[5]["intent"]["delta"]])

    def test_closure_moves_every_file_whose_object_the_receipts_prove(self) -> None:
        """A pull request names the files of the base until somebody else moves it."""
        file, other = ["100644", "a" * 40], ["100644", "c" * 40]
        needed, free, none = ("closure_unconfirmed", None, "closure_unconfirmed"), (None, None, None), (
            None, "closure_unconfirmed", "closure_unconfirmed")
        # The causes without the move of the specification, with the known object and with another one.
        for name, files, options, causes in (
                ("the first part names it", [(1, SPEC, file)], {}, needed),
                ("the last part names it", [(2, SPEC, file)], {}, needed),
                ("the last part names it again", [(1, SPEC, other), (2, SPEC, file)], {}, needed),
                ("a part removes it", [(1, SPEC, file), (2, SPEC, None)], {}, none),
                ("the base moved after the first part", [(1, SPEC, file)], {"moved": True}, free),
                ("the base moved before the last part", [(2, SPEC, file)], {"moved": True}, needed),
                ("the closure starts at a later base", [(2, SPEC, file)], {"late": True}, free)):
            with self.subTest(name):
                receipts = self.accepted_closure(files, **options)
                self.assertEqual((self.cause(receipts), self.cause(self.with_specification(receipts, "a")),
                                  self.cause(self.with_specification(receipts, "c"))), causes)

    def test_baseline_of_the_finish_agrees_with_the_pull_requests(self) -> None:
        """Otherwise a baseline without a file would excuse a closure that leaves it out."""
        file, other = ["100644", "a" * 40], ["100644", "c" * 40]
        for late in (False, True):
            for baseline, texts, agrees in ((file, "12", True), (file, "11", True), (None, "12", False),
                                            (None, "11", False), (other, "11", False)):
                with self.subTest(late=late, baseline=baseline, texts=texts):
                    self.project.restore()
                    receipts = self.accepted_closure([(2, "AGENTS.md", file)], late=late)
                    before, after = texts
                    self.finished(receipts, **self.indexed(), knowledge_files=[
                        {"path": "AGENTS.md", "before_sha256": "1" * 64}], knowledge_changes=[
                        {"path": "AGENTS.md", "before_sha256": before * 64, "after_sha256": after * 64}])
                    receipts[4]["evidence"]["knowledge_baseline"] = {"AGENTS.md": baseline}
                    if baseline is not None and texts == "12":
                        row = {"path": "AGENTS.md", "before": baseline, "after": ["100644", "e" * 40]}
                        receipts[5]["intent"]["delta"].append(row)
                    self.assertEqual(self.cause(receipts), None if agrees or late else "closure_unconfirmed")

    def test_unchanged_specification_keeps_its_original_object(self) -> None:
        receipts = self.accepted_closure([])
        for blob, text, mode, accepted in (("a", "a", "100644", True), ("a", "a", "100755", True),
                                           ("a", "c", "100644", False), ("a", None, "", False),
                                           (None, "a", "100644", False), (None, None, "", True)):
            with self.subTest(blob=blob, text=text, mode=mode):
                receipts[0]["intent"]["original_blob"] = blob and blob * 40
                closing = receipts if text is None else self.with_specification(receipts, text, mode)
                cause = self.cause(closing, original_blob=blob and blob * 40)
                self.assertEqual(cause, None if accepted else "closure_unconfirmed")

    def test_specification_that_stays_in_its_place_is_no_change(self) -> None:
        """A later phase can still need it, or the owner archived it before the finish."""
        file = ["100644", "a" * 40]
        for place in (SPEC, ARCHIVED_SPEC):
            self.project.restore()
            fields = dict.fromkeys(("spec_original", "spec_current"), str(self.project.root / place))
            receipts = self.accepted_closure([(2, place, file)])
            self.project.write_journal(**fields)
            receipts[4]["evidence"] = accepted_finish(self.project.root, self.project.answer(**fields))
            self.assertIsNone(self.cause(receipts, spec_current=place))
            for before, after in ((file, None), (None, file), (file, ["100644", "c" * 40])):
                with self.subTest(place=place, before=before, after=after):
                    row = {"path": place, "before": before, "after": after}
                    delta = [row, *receipts[5]["intent"]["delta"]]
                    self.assertEqual(self.cause(changed(receipts, (5, "intent", "delta"), delta), spec_current=place),
                                     "closure_unconfirmed")

    def test_original_specification_is_unknown_before_a_merge_outside_the_delivery(self) -> None:
        """No receipt shows the base before such a merge, so only a pull request proves the specification."""
        def planned(receipts: list[Json], index: int) -> list[Json]:
            # The owner merged the pull request by hand after the delivery planned the merge.
            receipts[index]["evidence"]["external"] = True
            return receipts
        free, needed = (None, None, None), ("closure_unconfirmed", None, "closure_unconfirmed")
        for name, change in {"the first": lambda rows: self.merged_outside(rows, 2),
                             "the last": lambda rows: self.merged_outside(rows, 3),
                             "both": lambda rows: self.merged_outside(rows, 2, 3),
                             "the first, planned": lambda rows: planned(rows, 2),
                             "the last, planned": lambda rows: planned(rows, 3)}.items():
            for blob in ("a" * 40, None):
                for files, causes in (([], free), ([(1, SPEC, ["100644", "a" * 40])], needed)):
                    with self.subTest(name, blob=blob, named=bool(files)):
                        receipts = change(self.accepted_closure(files))
                        receipts[0]["intent"]["original_blob"] = blob
                        self.assertEqual(tuple(self.cause(closing, original_blob=blob) for closing in (
                            receipts, self.with_specification(receipts, "a"),
                            self.with_specification(receipts, "c"))), causes)

    def test_rebuilt_closure_moves_what_the_first_one_moved(self) -> None:
        """The first closure decides which files the receipts prove, because its start is recorded."""
        _, fields = self.rebuilt()
        for start, cause in ((f"{102:040x}", "closure_unconfirmed"), ("e" * 40, None)):
            with self.subTest(start=start):
                receipts = self.accepted_closure([(2, SPEC, ["100644", "a" * 40])], late=True)
                attempts = changed(fields["closure_attempts"], (0, "parent"), start)
                self.assertEqual(self.cause(receipts, closure_attempts=attempts), cause)
                self.assertIsNone(self.cause(self.with_specification(receipts, "a"), closure_attempts=attempts))

    def test_file_that_git_does_not_track_is_no_change_of_a_closure(self) -> None:
        receipts = self.with_knowledge(self.project.receipts(), "AGENTS.md", ["100644", "c" * 40])
        self.assertIsNone(self.cause(receipts))
        receipts[4]["evidence"]["knowledge_baseline"] = {"AGENTS.md": None}
        self.assertEqual(self.cause(receipts), "closure_unconfirmed")

    def test_changed_file_is_a_file_of_git(self) -> None:
        delta = (5, "intent", "delta")
        for before in (["040000", "a" * 40], ["100644", "a" * 39], ["100644"], [], ["100644", "a" * 40, "x"]):
            with self.subTest(before=before):
                rows = [{"path": SPEC, "before": before, "after": None},
                        {"path": ARCHIVED_SPEC, "before": None, "after": before}]
                self.assertEqual(self.cause(changed(self.project.receipts(), delta, rows)), "closure_unconfirmed")
        with self.subTest("a file that keeps its text"):
            receipts = self.with_knowledge(self.project.receipts(), "AGENTS.md", ["100644", "c" * 40])
            row = next(one for one in receipts[5]["intent"]["delta"] if one["path"] == "AGENTS.md")
            row["after"] = row["before"]
            self.assertEqual(self.cause(receipts), "closure_unconfirmed")

    def test_closure_can_change_the_links_that_the_finish_moved(self) -> None:
        path, archive = "docs/guide.md", self.project.document["archive_intent"]
        links = [{"path": path, "before_sha256": "1" * 64, "after_sha256": "2" * 64}]
        spec = [{"kind": "spec", "name": "007-sample.md", "before_sha256": "1" * 64, "after_sha256": "2" * 64}]
        for rebuilt in (False, True):
            with self.subTest(rebuilt=rebuilt):
                self.project.restore()
                receipts, fields = self.rebuilt() if rebuilt else (self.project.receipts(), {})
                # The base can move a file with links before the closure is rebuilt.
                self.finished(receipts, **self.indexed(), knowledge_files=[{"path": path, "before_sha256": "1" * 64}],
                              archive_intent={**archive, "current_links": links, "moving_links": spec})
                receipts[4]["evidence"].update(knowledge_baseline={path: ["100644", ("d" if rebuilt else "c") * 40]})
                gone, added = receipts[5]["intent"]["delta"]
                delta = [gone, {**added, "after": ["100644", "c" * 40]},
                         {"path": path, "before": ["100644", "c" * 40], "after": ["100644", "e" * 40]}]
                self.assertIsNone(self.cause(changed(receipts, (5, "intent", "delta"), delta), **fields))

    def test_closure_adds_only_the_record_that_the_finish_names(self) -> None:
        path = f".ai/finalization-records/{self.project.task.name}.json"
        fields = {"finalization_record": {"path": path, "sha256": "7" * 64}, "untracked_files": [path]}
        for named in (True, False):
            with self.subTest(named=named):
                receipts = self.project.receipts()
                receipts[4]["evidence"].update(fields if named else {})
                row = {"path": path, "before": None, "after": ["100644", "e" * 40]}
                delta = sorted([*receipts[5]["intent"]["delta"], row], key=lambda one: one["path"])
                self.assertEqual(self.cause(changed(receipts, (5, "intent", "delta"), delta)),
                                 None if named else "closure_unconfirmed")

    def test_closure_adds_the_record_as_a_file(self) -> None:
        path = f".ai/finalization-records/{self.project.task.name}.json"
        for after, accepted in ((["100644", "e" * 40], True), (["100755", "e" * 40], False), (None, False),
                                ([], False)):
            with self.subTest(after=after):
                receipts = self.project.receipts()
                receipts[4]["evidence"].update(finalization_record={"path": path, "sha256": "7" * 64},
                                               untracked_files=[path])
                delta = [*receipts[5]["intent"]["delta"], {"path": path, "before": None, "after": after}]
                delta.sort(key=lambda one: one["path"])
                self.assertEqual(self.cause(changed(receipts, (5, "intent", "delta"), delta)),
                                 None if accepted else "closure_unconfirmed")

    def test_time_of_the_journal_or_a_correction_at_the_edge_gives_a_reason(self) -> None:
        document, seen = self.project.document, 0
        for place, value in leaves(document):
            if not str(place[-1]).endswith("_at") or value is None:
                continue
            seen += 1
            for time in EDGES:
                with self.subTest(place=place, time=time):
                    self.project.write_journal(**changed(document, place, time))
                    correction = self.project.correction(finish_revision=digest(self.project.journal.read_bytes()))
                    result = self.verify(self.project.candidate(corrections=[correction]))
                    self.assertEqual(result["status"], "unresolved")
                    self.assertIn(result["reasons"], (["journal_invalid"], ["correction_invalid"]))
        self.assertGreater(seen, 5)
        self.project.restore()
        for time in EDGES:
            with self.subTest("correction", time=time):
                correction = self.project.correction(recorded_at=time)
                self.assert_unresolved(self.project.candidate(corrections=[correction]), "correction_invalid")

    def test_finish_of_an_earlier_controller_names_no_knowledge_baseline(self) -> None:
        receipts = self.with_knowledge(self.project.receipts(), "AGENTS.md", ["100644", "d" * 40])
        del receipts[4]["evidence"]["knowledge_baseline"]
        self.assertIsNone(self.cause(receipts, **EARLIER))
        self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_delivery_that_merges_itself_needs_the_receipt_of_a_new_base(self) -> None:
        receipts = self.project.receipts()
        del receipts[3]["intent"]["retarget"]
        receipts[3]["evidence"]["retarget"] = None
        self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_rebuilt_closure_can_also_change_a_shared_file(self) -> None:
        """A rebuild renders all shared files on the later base, also those that the finish did not change."""
        named = {row["path"] for row in self.project.document["knowledge_changes"]}
        for path, shared in ((".ai/memory/progress.md", True), (".ai/README.md", True), ("AGENTS.md", False),
                             ("src/other.py", False)):
            self.assertNotIn(path, named)
            for rebuilt in (True, False):
                with self.subTest(path=path, rebuilt=rebuilt):
                    receipts, fields = self.rebuilt() if rebuilt else (self.project.receipts(), {})
                    row = {"path": path, "before": ["100644", "c" * 40], "after": ["100644", "e" * 40]}
                    delta = sorted([*receipts[5]["intent"]["delta"], row], key=lambda one: one["path"])
                    self.assertEqual(self.cause(changed(receipts, (5, "intent", "delta"), delta), **fields),
                                     None if shared and rebuilt else "closure_unconfirmed")

    def test_closure_keeps_the_mode_of_a_shared_file(self) -> None:
        receipts = self.with_knowledge(self.project.receipts(), "AGENTS.md", ["100644", "c" * 40])
        index = next(index for index, row in enumerate(receipts[5]["intent"]["delta"]) if row["path"] == "AGENTS.md")
        self.assert_provisional("closure_unconfirmed", [
            ((5, "intent", "delta", index, "after"), ["100755", "e" * 40]),
            ((5, "intent", "delta", index, "after"), None)], receipts)

    def test_closure_in_a_workspace_starts_at_the_accepted_tip(self) -> None:
        receipts = self.project.receipts()
        self.assertIsNone(self.cause(receipts, workspace="a" * 64))
        moved = changed(receipts, (5, "intent", "tip"), "9" * 40)
        self.assertEqual(self.cause(moved, workspace="a" * 64), "closure_unconfirmed")

    def test_published_attempt_is_neither_superseded_nor_refused(self) -> None:
        receipts, fields = self.rebuilt()
        attempts = {"first": fields["closure_attempts"][1:], "rebuilt": fields["closure_attempts"]}
        for name, rows in attempts.items():
            others = fields if name == "rebuilt" else {}
            for place, value, accepted in (
                    (("superseded_at",), "2026-06-01T08:40:00Z", False),
                    (("review",), {**passed_review("b" * 40), "result": "fail"}, False),
                    (("review",), passed_review("9" * 40), False), (("review",), passed_review("b" * 40), True)):
                with self.subTest(name, place=place, value=value):
                    again = {**others, "closure_attempts": changed(rows, (len(rows) - 1, *place), value)}
                    self.assertEqual(self.cause(receipts, **again), None if accepted else "closure_unconfirmed")

    def test_finish_names_one_record_of_its_task(self) -> None:
        path = f".ai/finalization-records/{self.project.task.name}.json"
        whole = {"finalization_record": {"path": path, "sha256": "7" * 64}, "untracked_files": [path]}

        def cause(fields: Json) -> str | None:
            receipts = self.project.receipts()
            for name in whole:
                receipts[4]["evidence"].pop(name, None)
            receipts[4]["evidence"].update(fields)
            return self.cause(receipts)
        self.assertIsNone(cause(whole))
        self.assertIsNone(cause({}), "a repeated answer names no file")
        other = ".ai/finalization-records/other.json"
        for name, fields in {"another task": changed(whole, ("finalization_record", "path"), other),
                             "another file": {**whole, "untracked_files": [other]},
                             "a second file": {**whole, "untracked_files": [path, other]},
                             "no file": {**whole, "untracked_files": []},
                             "only the record": {"finalization_record": whole["finalization_record"]},
                             "only the file": {"untracked_files": [path]}}.items():
            with self.subTest(name):
                self.assertEqual(cause(fields), "receipt_missing")

    def test_finish_repeats_the_name_of_its_journal(self) -> None:
        receipts = changed(self.project.receipts(), (4, "evidence", "id"), "9" * 64)
        self.assertEqual(self.cause(receipts), "receipt_missing")

    def test_receipts_have_the_order_of_the_stages(self) -> None:
        for index, stage in ((0, "closure"), (1, "draft"), (3, "draft"), (5, "draft")):
            with self.subTest(index=index, stage=stage):
                receipts = changed(self.project.receipts(), (index, "stage"), stage)
                # The report of the unchanged receipts, so that it does not reveal the change first.
                report = self.written_report(self.project.receipts())
                self.assertEqual(self.cause(receipts, report), "receipt_missing")

    def test_readiness_names_the_stack(self) -> None:
        ready = (1, "evidence", "readiness")
        listed = (*ready, "repositories", 0, "candidates")
        cases = [((*ready, "command"), "post-review"), ((*ready, "status"), "blocked"), (ready, {}), (listed, []),
                 ((*ready, "repositories"), []), ((*ready, "resolution", "task_path"), "/other"),
                 ((*ready, "resolution", "spec_path"), "/other"), ((*ready, "repositories", 0, "path"), "/other"),
                 ((*ready, "repositories", 0, "base_branch"), "release"),
                 ((*listed, 1, "branch"), "feat/other"), ((*listed, 1, "original_tip"), "9" * 40),
                 ((*listed, 1, "base_commit"), "9" * 40), ((*listed, 1, "pr_receipt", "state"), "MERGED"),
                 ((*listed, 1, "pr_receipt", "base_ref"), "main"), ((*listed, 1, "pr_receipt", "head_sha"), "9" * 40)]
        cases += [((*listed, 1, "pr"), f"https://github.com/{path}")
                  for path in ("sample/project/pull/1", "sample/project/pull/9", "other/project/pull/2")]
        receipts = self.project.receipts()
        cases += [(listed, receipts[1]["evidence"]["readiness"]["repositories"][0]["candidates"][::-1])]
        self.assert_provisional("receipt_missing", cases)

    def test_readiness_can_name_one_pull_request_for_several_parts(self) -> None:
        receipts = self.project.receipts()
        candidates = receipts[1]["evidence"]["readiness"]["repositories"][0]["candidates"]
        candidates.insert(1, copy.deepcopy(candidates[0]))
        candidates[0]["pr"] = candidates[0]["pr"].replace("sample", "Sample")
        self.assertIsNone(self.cause(receipts))

    def test_rules_of_the_stack_that_need_no_git(self) -> None:
        def everywhere(index: int, name: str, value: Any) -> list[Json]:
            """Change a value of one entry and all its copies."""
            receipts = self.project.receipts()
            places = [(1, "evidence", "stack", index, "pull", name), (index + 2, "evidence", name)]
            places += [(index + 2, part, "retarget", name) for part in ("intent", "evidence") if index]
            for place in places:
                receipts = changed(receipts, place, value)
            if name == "branch" and index == 0:
                receipts = changed(receipts, (1, "evidence", "stack", 1, "pull", "base"), value)
                receipts = changed(receipts, (3, "intent", "original_base"), value)
            renew_readiness(receipts)
            return receipts
        cases = {"two entries with one branch": everywhere(1, "branch", "feat/part-1"),
                 "branch equal to the target": everywhere(0, "branch", "main"),
                 "later branch equal to the target": everywhere(1, "branch", "main")}
        self.assertIsNone(self.cause(everywhere(1, "branch", "feat/renamed")))
        empty = changed(self.project.receipts(), (0, "evidence", "review_evidence"), " \n")
        cases["empty review evidence"] = changed(empty, (1, "intent", "draft_receipt"), " \n")
        cases["entry without changes"] = changed(self.project.receipts(), (1, "evidence", "stack", 1, "changes"), [])
        for name, receipts in cases.items():
            with self.subTest(name):
                self.assertEqual(self.cause(receipts), "receipt_missing")
        for index in (0, 1):
            with self.subTest("branch point without a commit", index=index):
                receipts = changed(self.project.receipts(), (1, "evidence", "stack", index, "point"), "start")
                renew_readiness(receipts)
                record = {} if index else {"starting_tip": "start"}
                report = {**self.written_report(receipts), **record}
                self.assertEqual(self.cause(receipts, report, **record), "receipt_missing")
        with self.subTest("review evidence of several lines"):
            lines = changed(self.project.receipts(), (0, "evidence", "review_evidence"), "first\nsecond")
            self.assertIsNone(self.cause(changed(lines, (1, "intent", "draft_receipt"), "first\nsecond")))

    def test_closure_uses_no_branch_of_the_delivery(self) -> None:
        for branch in ("feat/part-1", "feat/part-2", "main"):
            with self.subTest(branch):
                receipts = changed(self.project.receipts(), (5, "evidence", "branch"), branch)
                receipts = changed(receipts, (5, "intent", "publication", "branch"), branch)
                self.assertEqual(self.cause(receipts), "closure_unconfirmed")

    def test_review_precedes_the_recorded_merge(self) -> None:
        receipts, fields = self.rebuilt()

        def cause(reviewed: str, merged: str) -> str | None:
            attempts = changed(fields["closure_attempts"], (1, "review", "observed_at"), reviewed)
            return self.cause(changed(receipts, (5, "evidence", "merged_at"), merged),
                              **{**fields, "closure_attempts": attempts})
        self.assertIsNone(cause("2026-06-01T08:59:59+00:00", "2026-06-01T09:00:00Z"))
        self.assertIsNone(cause("2026-06-01T10:59:59+02:00", "2026-06-01T09:00:00Z"))
        self.assertEqual(cause("2026-06-01T09:00:01Z", "2026-06-01T09:00:00Z"), "closure_unconfirmed")
        self.assertEqual(cause("2026-06-01T08:00:00", "2026-06-01T09:00:00Z"), "closure_unconfirmed")
        with self.subTest("the current clock plays no part"):
            self.assertIsNone(cause("2999-01-01T00:00:00Z", "2999-01-02T00:00:00Z"))

    def test_state_is_the_file_that_the_delivery_accepted(self) -> None:
        receipts = self.project.receipts()
        record = self.project.record(receipts)
        self.project.write(self.project.state, self.project.final_state.replace(b"\n", b"\r\n"))
        self.proof(self.project.managed(record))
        moved = self.project.final_state.replace(ARCHIVED_SPEC.encode(), SPEC.encode())
        self.project.write(self.project.state, moved)
        self.proof(self.project.candidate())
        self.assert_unresolved(self.project.managed(record), "state_changed")
        self.project.write(self.project.state, self.project.final_state)
        for value in ("9" * 64, None):
            with self.subTest(value=value):
                wrong = changed(receipts, (4, "evidence", "final_state_sha256"), value)
                self.assert_unresolved(self.project.managed(self.project.record(wrong)), "state_changed")


class ClosureIdentityTests(ClosureCase):
    def test_closure_identity_covers_exactly_six_fields(self) -> None:
        document = json.loads(self.project.journal.read_bytes())
        names = ("id", "task_original", "spec_original", "created_at", "manifest", "snapshot_path")
        expected = hashlib.sha256(encoded({name: document[name] for name in names})).hexdigest()
        self.assertEqual(self.proof(self.project.candidate())["finish"]["closure_id"], expected)


# Deliveries that the real controller drives through a disposable repository

ONCE = "once"  # no other place of the evidence has the value
GIT = "git"  # only the objects of the repository show whether the value is right
JOURNAL = "journal"  # a copy from the journal, whose exact bytes the receipt names and the proof reads
REPORT = "report"  # only the report copies the value, and that copy is compared
HISTORY = "history"  # an earlier step repeats the value, but the present result does not depend on it


class Uncompared(NamedTuple):
    """Why a value can change in a complete record without a contradiction."""

    kind: str
    writer: str
    why: str
    # Places that hold the same value in one of the deliveries, although no writer guarantees it.
    equal: tuple[str, ...] = ()
    # The deliveries in which nothing compares the value. Empty means all of them.
    only: tuple[str, ...] = ()


# Every value that can change in a real complete record without a contradiction. All other values must be compared.
# A receipt starts with its stage, the last closure attempt is `current_attempt`, and `#` is a position in a list.
# The kinds `ONCE` and `GIT` are claims about the writers. A test searches each record for an equal value at another
# place, so such a claim fails by itself unless `equal` names the place and `why` says that nobody guarantees it.
#
# A field that a writer adds makes a test below fail until somebody classifies it:
# 1. If the present result depends on it and a writer repeats it, yield both places from the verifier and add a case
#    to `RepeatedValueTests`. The table stays as it is.
# 2. If not, read the function that writes the value and name both here. Name it in the limits of the verifier too
#    if a reader could trust it.
# 3. If no delivery writes the field, extend a drive so that one does. If that is too slow, name it in
#    `WRITTEN_ELSEWHERE` and cover it with a synthetic record.
PUBLISHED = ("retargeted", "advanced", "outside", "rebuilt")  # the deliveries that had something to archive
CONTROLLER, LEASE, HELPER = "delivery_controller.Checkpoints", "delivery_state.Lease", "phase-finalize"
CHANGES = "development.evidence.stack.#.changes.#.#.#"
PLANNED = ("superseded_plans.#.delta.#.before.#", "superseded_plans.#.delta.#.after.#")
# The target has one tip in all these places as long as nobody else moves it.
MERGED = ("integration.evidence.accepted_target", "integration.evidence.merge_commit")
INTEGRATED = (*MERGED, "finalization.intent.target_tip")
RESERVED = ("closure.intent.publication.parent", "current_attempt.parent")
INDEXED = ("finalization.evidence.knowledge_indexes.*.head", "finalization.evidence.repositories.#.integration.tip")
UNCOMPARED = {
    "checkout": Uncompared(ONCE, f"{LEASE}.__enter__", "the disk alone shows the Git directory of the checkout"),
    "workspace": Uncompared(ONCE, f"{LEASE}.__enter__", "a digest that depends on how the disk spells the directory",
                            only=("outside",)),
    "testing_policy": Uncompared(ONCE, f"{LEASE}.begin", "resolved from files of the project that no receipt holds"),
    "provider_retry_deadlines": Uncompared(ONCE, f"{LEASE}.provider_pending",
                                           "a wait for the next request, and a merge clears it"),
    "decisions.#.*": Uncompared(REPORT, f"{CONTROLLER}.record_decision", "", only=("retargeted", "advanced")),
    "draft.intent.write.before": Uncompared(
        ONCE, f"{CONTROLLER}.begin_draft_write",
        "it is the original digest only for the first write; a later one replaces the digest that it starts from",
        ("original_digest", "draft.*.original_digest")),
    "development.evidence.stack.#.changes.#.*": Uncompared(
        GIT, f"{CONTROLLER}.ready_stack", "a comparison of two commits; later changes of a file are other changes",
        ("identity.spec", "spec_current", "draft.*.spec", "draft.evidence.admitted_paths.#", "development.intent.spec",
         "closure.intent.delta.#.*", "superseded_plans.#.delta.#.*")),
    "development.evidence.stack.#.pull.merge_commit": Uncompared(
        ONCE, f"{CONTROLLER}.ready_stack", "the answer of the provider before the merge"),
    "development.evidence.stack.#.pull.merged_at": Uncompared(
        ONCE, f"{CONTROLLER}.ready_stack", "the answer of the provider before the merge"),
    "integration.intent.target_tip": Uncompared(
        GIT, f"{CONTROLLER}.begin_merge", "the live base, which others can move between two merges",
        (*MERGED, "integration.evidence.observed_target", "recovered_errors.#.operation.target_tip", "starting_tip",
         "development.evidence.stack.#.point",
         "development.evidence.readiness.repositories.#.candidates.#.base_commit"),
        ("retargeted", "advanced", "rebuilt", "unchanged")),
    "integration.intent.expected_tree": Uncompared(
        GIT, f"{CONTROLLER}.begin_merge", "the tree of a merge on that base; only a refused request copies it",
        ("recovered_errors.#.operation.tree",), ("retargeted", "advanced", "rebuilt", "unchanged")),
    "integration.evidence.observed_target": Uncompared(
        GIT, f"{CONTROLLER}.accept_merge", "the live base after the merge, which others can move first",
        (*INTEGRATED, *RESERVED, *INDEXED, "finalization.evidence.knowledge_index_history.#.*.head",
         "integration.intent.target_tip", "integration.intent.merged.merge_commit",
         "closure.intent.tip", "closure.intent.merge.tip", "earlier_attempts.parent", "superseded_plans.#.tip",
         "superseded_plans.#.merge.tip", "superseded_plans.#.publication.parent",
         "recovered_errors.#.operation.target_tip")),
    "integration.evidence.merged_at": Uncompared(
        ONCE, f"{CONTROLLER}.accept_merge", "only a merge that was confirmed for an older plan repeats its receipt",
        only=("retargeted", "outside", "rebuilt", "unchanged")),
    "finalization.evidence.finalization_record.sha256": Uncompared(
        GIT, f"{HELPER}.main", "the closure names the same file by its Git object, which is another digest",
        only=("outside", "rebuilt")),
    **{f"finalization.evidence.{name}": Uncompared(JOURNAL, f"{HELPER}.response", "", only=only) for name, only in {
        **dict.fromkeys(("failures", "recovery_actions*"), ())}.items()},
    # The later closure renders the shared files again, so these places of the finish describe the first one.
    "finalization.evidence.knowledge_baseline..ai/memory/state.md.#": Uncompared(
        HISTORY, "delivery_closure.accepted_finish", "the superseded plan starts from this file", only=("rebuilt",)),
    "finalization.evidence.knowledge_baseline.*.#": Uncompared(
        GIT, "delivery_closure.accepted_finish", "the text that the owner committed before the finish",
        only=("unchanged",)),
    "closure.intent.delta.#.after.#": Uncompared(
        GIT, "delivery_closure.closure_delta", "the object of a file that the finish names by another digest",
        (CHANGES, *PLANNED, "closure.intent.delta.#.before.#"), ("outside", "rebuilt")),
    "closure.intent.delta.#.before.#": Uncompared(
        GIT, "delivery_closure.FirstClosure.on", "the file on the later base; no other place describes that base",
        (CHANGES, *PLANNED, "closure.intent.delta.#.after.#", "finalization.evidence.knowledge_baseline.AGENTS.md.#"),
        ("rebuilt",)),
    "closure.intent.merge.tip": Uncompared(
        GIT, f"{CONTROLLER}.closure_merge", "the live base, which can move after the closure was committed",
        (*INTEGRATED, *RESERVED, *INDEXED, "integration.evidence.observed_target", "closure.intent.tip"),
        PUBLISHED),
    "closure.intent.merge.tree": Uncompared(
        GIT, f"{CONTROLLER}.closure_merge", "the tree of a merge on a base that moved", only=("advanced",)),
    "closure.evidence.live_tip": Uncompared(
        GIT, f"{CONTROLLER}.accept_closure", "the live base after the merge, which others can move first",
        ("closure.evidence.merge_commit", "closure.intent.merged.merge_commit"), PUBLISHED),
    "closure.evidence.merge_commit": Uncompared(
        GIT, f"{CONTROLLER}.accept_closure", "the live base can already be a later commit",
        ("closure.evidence.live_tip",), ("retargeted", "outside", "rebuilt")),
    "closure.evidence.merged_at": Uncompared(
        ONCE, f"{CONTROLLER}.accept_closure", "only a merge that was confirmed for an older plan repeats its receipt",
        only=("retargeted", "outside")),
    "current_attempt.replacements.#.*": Uncompared(
        ONCE, f"{CONTROLLER}.rebuild_closure",
        "the caller of a rebuild gives the texts; they equal earlier ones only as far as the caller repeats them",
        ("finalization.evidence.knowledge_*", "earlier_attempts.replacements.#.*", "closure.intent.delta.#.path",
         "superseded_plans.#.delta.#.path"), ("rebuilt",)),
    "current_attempt.review.observed_at": Uncompared(
        ONCE, f"{CONTROLLER}.accept_closure_review", "only its order before the merge is known", only=("rebuilt",)),
    "current_attempt.review.provenance": Uncompared(
        ONCE, f"{CONTROLLER}.accept_closure_review", "the authors of the changes are in a committed file",
        only=("rebuilt",)),
    # What follows decided an earlier step. The present result does not depend on it.
    "earlier_attempts.replacements.#.*": Uncompared(
        HISTORY, f"{CONTROLLER}.attempt", "for the first attempt the finish repeats it", only=("rebuilt",)),
    "earlier_attempts.review": Uncompared(ONCE, f"{CONTROLLER}.attempt", "a first closure has none",
                                          only=("rebuilt",)),
    "earlier_attempts.superseded_at": Uncompared(ONCE, f"{CONTROLLER}.accept_superseded_closure",
                                                 "the time of the call", only=("rebuilt",)),
    "superseded_plans.#.delta.#.*": Uncompared(
        HISTORY, f"{CONTROLLER}.plan_rebuild", "the finish repeats the files of the first closure", only=("rebuilt",)),
    "superseded_plans.#.tip": Uncompared(HISTORY, f"{CONTROLLER}.plan_rebuild", "its publication repeats the parent",
                                         only=("rebuilt",)),
    "superseded_plans.#.merge.tip": Uncompared(
        HISTORY, f"{CONTROLLER}.replace_plan", "for an unmoved base its publication repeats the parent",
        only=("advanced", "rebuilt")),
    "superseded_plans.#.target_tip": Uncompared(
        HISTORY, f"{CONTROLLER}.replace_plan", "a refused request for the plan repeats it", only=("advanced",)),
    "superseded_plans.#.expected_tree": Uncompared(
        HISTORY, f"{CONTROLLER}.replace_plan", "a refused request for the plan repeats it", only=("advanced",)),
    "recovered_errors.#.operation.action": Uncompared(
        ONCE, f"{LEASE}.provider_pending", "a retarget and a merge can both be refused", only=("retargeted",)),
    "recovered_errors.#.operation.target_tip": Uncompared(
        HISTORY, f"{CONTROLLER}.publication_intent", "the plan of that time repeats it", only=("retargeted",)),
    "recovered_errors.#.operation.tree": Uncompared(
        HISTORY, f"{CONTROLLER}.publication_intent", "the plan of that time repeats it", only=("retargeted",)),
    "recovered_errors.#.outcome": Uncompared(REPORT, f"{LEASE}.provider_pending", "", only=("retargeted",)),
    "recovered_errors.#.retry_not_before": Uncompared(REPORT, f"{LEASE}.provider_pending", "",
                                                      only=("retargeted",)),
    # A guarded attempt decides whether a request may be sent. The controller reads its identity, its operation and
    # its outcome again. The receipts alone show what the provider did, so nothing needs these values.
    **{f"recovery_operations.#.{name}*": Uncompared(kind, f"{CONTROLLER}.{writer}", why, only=("retargeted",))
       for name, (kind, writer, why) in {
        "expected_effect": (HISTORY, "prepare_attempt", "the digest of the operation, which the attempt holds too"),
        "pin.value.digest": (HISTORY, "prepare_attempt", "the snapshot repeats it as the measured runtime"),
        "snapshot.runtime": (HISTORY, "prepare_attempt", "the pin repeats the digest of the measured runtime"),
        "prepared_at": (ONCE, "prepare_attempt", "the time of the call"),
        "reason": (ONCE, "prepare_attempt", "always empty for a request of the controller"),
        "revision": (HISTORY, "settled_attempt", "the state shows too that the attempt was settled"),
        "evidence.digest": (HISTORY, "settled_attempt", "an applied attempt repeats it as its effect"),
        "evidence.reference": (HISTORY, "settled_attempt", "the target of the operation names the pull request too"),
        **dict.fromkeys(("evidence.source", "observed_effect.reason"),
                        (ONCE, "settled_attempt", "a fixed text of the writer")),
        **dict.fromkeys((
            "pin.value.release", "grant", "artifact", "obligations", "repair_budget", "review", "cost_reference",
            "measurements", "policy_generation", "snapshot.inputs", "snapshot.dependencies", "snapshot.requirements",
            "snapshot.policy", "snapshot.command", "snapshot.environment"),
            (ONCE, "prepare_attempt", "the caller of the request gives it, and only its attempts keep it"))}.items()}}


# Every row, field or value whose absence or empty value leaves a real record complete, beyond the places above.
# Here a kind says who else shows that a writer must have recorded it: nobody (`ONCE`), only Git, the report, the
# journal or a step that decides nothing.
MISSING = {
    "draft.evidence.admitted_paths": Uncompared(
        GIT, f"{CONTROLLER}.draft_ready", "the review can return the draft to its committed text"),
    "draft.evidence.admitted_paths.#": Uncompared(
        GIT, f"{CONTROLLER}.draft_ready", "the review can return the draft to its committed text"),
    "development.evidence.stack.#.changes.#": Uncompared(
        GIT, f"{CONTROLLER}.ready_stack", "one of several changed files", only=("outside", "rebuilt")),
    "integration.intent.external": Uncompared(
        ONCE, f"{CONTROLLER}.reconcile_external_integration", "an intent that the delivery began itself has no mark",
        only=("outside",)),
    "*.intent.merged": Uncompared(
        ONCE, f"{CONTROLLER}.replace_plan", "a merge that was confirmed for the present plan has none",
        only=("advanced",)),
    "finalization.evidence.knowledge_baseline.*": Uncompared(
        GIT, "delivery_closure.accepted_finish", "the text that the owner committed", only=("unchanged",)),
    # A row of the closure is named by its file, because one that may be missing would hide another.
    "closure.intent.delta..ai/finalization-records/*": Uncompared(
        GIT, "delivery_closure.add_record", "whether the base already holds the record", only=("outside", "rebuilt")),
    "closure.intent.delta..ai/memory/state.md": Uncompared(
        GIT, "delivery_closure.FirstClosure.on", "whether the later base already holds the same text",
        only=("rebuilt",)),
    "closure_attempts": Uncompared(ONCE, f"{CONTROLLER}.closure_attempts", "an earlier controller recorded none",
                                   only=("retargeted", "advanced", "outside")),
    "current_attempt.replacements": Uncompared(
        ONCE, f"{CONTROLLER}.rebuild_closure", "the caller of a rebuild can give none", only=("rebuilt",)),
    "current_attempt.replacements.#": Uncompared(
        ONCE, f"{CONTROLLER}.rebuild_closure", "the caller of a rebuild gives the texts", only=("rebuilt",)),
    "earlier_attempts.replacements": Uncompared(HISTORY, f"{CONTROLLER}.attempt", "for the first attempt the finish "
                                                "repeats it", only=("rebuilt",)),
    "earlier_attempts.replacements.#": Uncompared(HISTORY, f"{CONTROLLER}.attempt", "for the first attempt the finish "
                                                  "repeats it", only=("rebuilt",)),
    "superseded_plans": Uncompared(HISTORY, f"{CONTROLLER}.replace_plan", "an earlier attempt shows a closure plan",
                                   only=("advanced", "rebuilt")),
    "superseded_plans.#": Uncompared(HISTORY, f"{CONTROLLER}.replace_plan", "an earlier attempt shows a closure plan",
                                     only=("advanced", "rebuilt")),
    "superseded_plans.#.merge": Uncompared(HISTORY, f"{CONTROLLER}.replace_plan", "a plan without a commit has none",
                                           only=("advanced", "rebuilt")),
    "superseded_plans.#.delta": Uncompared(HISTORY, f"{CONTROLLER}.plan_rebuild", "the finish repeats the files",
                                           only=("rebuilt",)),
    "superseded_plans.#.delta.#": Uncompared(HISTORY, f"{CONTROLLER}.plan_rebuild", "the finish repeats the files",
                                             only=("rebuilt",)),
    "decisions": Uncompared(REPORT, f"{CONTROLLER}.record_decision", "", only=("retargeted", "advanced")),
    "decisions.#": Uncompared(REPORT, f"{CONTROLLER}.record_decision", "", only=("retargeted", "advanced")),
    "recovered_errors": Uncompared(REPORT, f"{LEASE}.provider_pending", "", only=("retargeted",)),
    "recovered_errors.#": Uncompared(REPORT, f"{LEASE}.provider_pending", "", only=("retargeted",)),
    "recovered_errors.#.operation": Uncompared(REPORT, f"{LEASE}.provider_pending", "", only=("retargeted",)),
    "recovery_operations": Uncompared(ONCE, f"{LEASE}.merge_recovery", "a delivery without guarded requests has none",
                                      only=("retargeted",)),
    "recovery_operations.#": Uncompared(HISTORY, f"{LEASE}.merge_recovery", "one request without a later attempt",
                                        only=("retargeted",))}


def names_in(table: dict[str, Uncompared], delivery: str) -> dict[str, Uncompared]:
    return {place: row for place, row in table.items() if not row.only or delivery in row.only}
# Fields of the record that the writers name but that no delivery has, and why that is enough.
WRITTEN_ELSEWHERE = {"abandonment": "an abandoned delivery is never complete, and synthetic records cover it"}


def written_fields(source: str) -> set[str]:
    """Return the top-level fields that a writer sets on a record: by name, as a default or in a new record."""
    found: set[Any] = set()
    for node in ast.walk(ast.parse(source)):
        target: Any = node
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store):
            keys = [node.slice]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.args:
            target, keys = node.func, node.args[:1] if node.func.attr == "setdefault" else []
            if node.func.attr == "write" and isinstance(node.args[0], ast.Dict):
                found |= {key.value for key in node.args[0].keys if isinstance(key, ast.Constant)}
        else:
            continue
        if isinstance(target.value, ast.Name) and target.value.id in ("record", "current", "updated"):
            found |= {key.value for key in keys if isinstance(key, ast.Constant)}
    return found


STATE_FILE, GUIDE, ENTRY = ".ai/memory/state.md", "AGENTS.md", "- sample | done"
DELTAS = {"schema_version": 1, "entries": [{
    "id": "done", "path": STATE_FILE, "operation": "upsert-entry", "before": None, "after": ENTRY,
    "anchor": {"section": "## Done", "key": "sample"}, "source_step": "discovery-finalize"}]}


def replacement(subject: str) -> Json:
    """Return a reviewed text for the recorded change. The review covers the digest of the resulting file."""
    change, = DELTAS["entries"]
    return {**{name: value for name, value in change.items() if name != "source_step"},
            "after": f"{ENTRY} and checked",
            "review": {"observed_at": "2026-06-01T10:00:00Z", "provenance": "independent reviewer",
                       "subject": subject, "result": "pass"}}


def copied_work(work: Any, root: Path) -> Any:
    """Return the same prepared project at another place, which is faster than another project."""
    shutil.copytree(work.root, root, symlinks=True)
    result = type(work)()
    result.root, result.spec, result.start = root, work.spec, work.start
    result.task = root / work.task.relative_to(work.root)
    result.binding = replace(work.binding, root=root, common_dir=root / work.binding.common_dir.relative_to(work.root))
    return result


def share_knowledge(handoffs: ModuleType, work: Any, *, tracked: bool) -> None:
    """Start from a base with shared files. The first pull request can record the changes of its task."""
    work.write(STATE_FILE, "# State\n\n## Done\n\n- earlier | done\n")
    work.write(GUIDE, "Guidance.\n")
    work.start = commit(work, "Share knowledge", STATE_FILE, GUIDE)
    work.binding = handoffs.bind(work.root, work.spec, "dev", work.ORIGIN_URL, work.start, repository_id=17)
    run = work.git

    def git(*arguments: str) -> str:
        if arguments == ("add", "--", work.spec):
            deltas = work.task / "knowledge-deltas.json"
            deltas.write_text(json.dumps(DELTAS))
            arguments += (str(deltas),) if tracked else ()
        return run(*arguments)
    work.git = git


def commit(work: Any, message: str, *paths: str) -> str:
    """Commit files on the current branch as the new tip of the base."""
    work.git("add", "--", *paths)
    work.git("commit", "-qm", message)
    return work.advance()


def index_of(work: Any, head: str) -> Json:
    entries = repr(sorted((path, *found) for path, found in commit_tree(work.root, head).items())).encode()
    return {str(work.root): {"head": head, "entries_sha256": digest(entries)}}


def finished_knowledge(work: Any, document: Json, stack: list[Json], *, committed: bool) -> Json:
    """Write the shared files as Finalization renders them, and return what its journal records about them.

    An owner can commit the files before the finish. The journal then follows the base, but it keeps the
    digests of the original files.
    """
    archived = Path(document["task_current"])
    source = work.task / "knowledge-deltas.json"
    data = source.read_bytes()
    (archived / source.name).write_bytes(data)
    shutil.rmtree(work.task)
    files = {STATE_FILE: (work.root / STATE_FILE).read_bytes()}
    deltas = parse_deltas(data)
    shown = preview(files, deltas, parse_replacements([replacement("0" * 64)], deltas)).files[STATE_FILE]
    replacements = [replacement(digest(shown))]
    after = render(files, deltas, parse_replacements(replacements, deltas)).files
    after[GUIDE] = b"Guidance after the delivery.\n"
    files[GUIDE] = (work.root / GUIDE).read_bytes()
    for name, content in after.items():
        (work.root / name).write_bytes(content)
    head = work.git("rev-parse", "HEAD")
    history = [index_of(work, head)] if committed else []
    head = commit(work, "Record the delivery", *after) if committed else head
    return {"manifest": {**document["manifest"], "task_files": {source.name: digest(data)}},
            "repositories": [{"path": str(work.root), "integration": {"branch": "dev", "tip": head}, "candidates": [
                {"pr": f"{work.ORIGIN_URL}/pull/{opened['number']}", "branch": opened["branch"],
                 "original_tip": opened["head"],
                 "recovery_command": ["git", "branch", opened["branch"], opened["head"]]}
                for opened in stack]}],
            "knowledge_files": [{"path": name, "before_sha256": digest(files[name])} for name in sorted(files)],
            "knowledge_indexes": index_of(work, head), "knowledge_index_history": history,
            "knowledge_changes": [{"path": name, "before_sha256": digest(files[name]),
                                   "after_sha256": digest(after[name])} for name in sorted(files)],
            "knowledge_delta_replacements": replacements}


def finish_delivery(work: Any, controller: Checkpoints, *, shared: bool, committed: bool = False) -> None:
    """Accept a finish whose journal and answer have the fields that the real helper gives them."""
    accept, stack = controller.accept_finalization, [asdict(entry.pull) for entry in controller.frozen_stack()]

    def complete(result: Json) -> None:
        path = Path(result["journal_path"])
        state = (Path(result["resolution"]["task_path"]) / "state.md").read_text()
        document = {**json.loads(path.read_bytes()), "created_at": CREATED, "command_attempts": [attempt(1)],
                    "original_state_sha256": digest(normalized_state(state)),
                    "outcomes": {"deployment": "unverified", "recovery": "verified"}}
        document.update(finished_knowledge(work, document, stack, committed=committed) if shared else {})
        path.write_bytes(encoded(document))
        answer = helper.response("finish", "complete", work.root, Path(document["task_current"]),
                                 Path(document["spec_current"]), path,
                                 {"repositories": document["repositories"], "actions": document["actions"]}, document)
        # A repeated answer names no record. The controller asks again after an interrupted acceptance.
        if shared and not committed:
            record = build_record(work.task.name, "finish", answer["revision"], [], [])
            written = write_record(work.root, record)
            name = str(written.path.relative_to(work.root))
            # `main` of the helper adds these two fields to the answer.
            answer.update(finalization_record={"path": name, "sha256": written.sha256}, untracked_files=[name])
        accept(answer)
    with mock.patch.object(controller, "accept_finalization", complete):
        work.completed_finalization(controller, move_spec=not committed)


def commit_closure(work: Any, controller: Checkpoints, tip: str) -> Pull:
    """Commit the first closure and return its pull request."""
    changes = controller.begin_closure(tip)
    controller.reserve_closure_branch("docs/closure", tip)
    work.git("switch", "-qc", "docs/closure")
    work.git("add", "--", *(change.path for change in changes))
    work.git("commit", "-qm", "Archive the specification")
    head = work.git("rev-parse", "HEAD")
    controller.accept_closure_commit("docs/closure", head)
    return Pull("example/repo", 9, "dev", "docs/closure", head, "open", False)


def rebuild_closure(work: Any, controller: Checkpoints, first: Pull) -> tuple[Pull, str]:
    """Move the base over a shared file of the published closure and commit the reviewed next closure."""
    work.git("checkout", "-q", "dev")
    work.write(STATE_FILE, (work.root / STATE_FILE).read_text().replace("- earlier", "- other | done\n- earlier"))
    tip = commit(work, "Record another delivery", STATE_FILE)
    # The review of the first text covers another file, so the conflict shows the file for the next review.
    shown, = controller.rebuild_closure(tip)["previews"]
    planned = controller.rebuild_closure(tip, [replacement(shown["sha256"])])
    controller.accept_closure_review({"observed_at": "2026-12-04T23:00:00Z", "provenance": "closure reviewer",
                                      "subject": planned["tree"], "result": "pass"})
    head = work.git("commit-tree", planned["tree"], "-p", tip, "-m", "Archive the specification again")
    work.git("branch", planned["branch"], head)
    controller.accept_closure_commit(planned["branch"], head)
    final = replace(first, number=10, branch=planned["branch"], head=head)
    controller.plan_closure(final, tip)
    controller.accept_superseded_closure(replace(first, state="closed"))
    return final, tip


def retained(work: Any) -> Json:
    """Return the record of a delivery and the files that prove it."""
    record = json.loads(work.record_path().read_bytes())
    finish, = (row["evidence"] for row in record["receipts"] if row["stage"] == "finalization")
    paths = (str(work.record_path()), finish["journal_path"], f"{finish['resolution']['task_path']}/state.md")
    return {"record": record, "paths": paths, "files": {path: Path(path).read_bytes() for path in paths}}


def land(work: Any, controller: Checkpoints, opened: Pull, tip: str, *, advance: bool) -> str:
    """Request a merge, let the host do it, and return the new tip."""
    work.begin_publication(controller, opened, tip)
    if advance:
        work.git("checkout", "-q", "dev")
        name = f"elsewhere-{opened.number}"
        work.write(name, "A change of somebody else.\n")
        work.git("add", "--", name)
        work.git("commit", "-qm", "Change something else")
    merged = work.integrate(opened)
    # Each merge has its own time, so that equal times of two places are no accident of the fixture.
    observed = replace(work.observation(opened, merged), merged_at=f"2026-12-05T01:{opened.number:02}:00Z")
    controller.reconcile_publication(observed, merged)
    return merged


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def guard_requests(work: Any, controller: Checkpoints) -> None:
    """Give every request of the controller a recovery part, as a caller does that guards its requests."""
    kinds = ("helper", "rules", "profile", "tool", "harness")
    runtime = work.root / ".git/runtime"
    runtime.mkdir()
    for kind in kinds[1:]:
        (runtime / kind).write_text(kind)
    pin = recovery_runtime.create_pin(
        [{"component_id": kind, "kind": kind, "location": str(runtime / kind if index else MODULE.with_name(
            "delivery_controller.py"))} for index, kind in enumerate(kinds)],
        release="release-1", now="2026-01-05T00:00:00Z", probe=lambda component: known("version 1"))
    # Every step has its own later time, and all of them are before the present, which a later session uses.
    seconds, numbers = count(datetime(2026, 1, 5, 2, tzinfo=timezone.utc).timestamp()), count(1)
    controller.wall_clock = lambda: next(seconds)
    begin = controller.begin_publication

    def guarded(opened: Pull, tip: str, policy: Json) -> Json:
        number = next(numbers)
        names = ("inputs", "dependencies", "requirements", "policy", "command", "environment")
        return begin(opened, tip, policy, {
            "schema_version": 1, "kind": "recovery_part", "project_id": "sample", "task_id": TASK,
            "policy_generation": known(3), "pin": pin, "purpose": "ordinary", "remaining_reservation": known("10.5"),
            "grant": {"schema_version": 1, "kind": "recovery_grant", "grant_id": f"submit-{number}",
                      "operation": "submit", "project_id": "sample",
                      "target": f"{opened.repository}#{opened.number}:dev", "policy_generation": 3,
                      "issued_at": "2026-01-05T01:59:00Z", "expires_at": "2026-01-05T09:00:00Z", "revoked": False,
                      "authority": {"reference": "approvals/1", "digest": digest(b"approval")}},
            "snapshot": {**{name: known(digest(name.encode())) for name in names},
                         "runtime": {"value": None, "reason": "measured by the controller"}},
            "artifact": known({"reference": "artifacts/1", "digest": digest(b"artifact")}),
            "obligations": [{"obligation_id": "review-change", "role": "reviewer"}],
            "repair_budget": known({"local": {"used": 1, "limit": 2}, "escalated": {"used": 0, "limit": 0}}),
            "review": known("reviews/1"),
            "cost_reference": known({"reference": "costs/1", "amount": "0.25", "unit": "USD", "basis": "reserved"}),
            "measurements": {"coverage": known("complete"), "duration": known(12),
                             "expense_references": ["expenses/1"]}})
    controller.begin_publication = guarded


def drive_merges(work: Any, *, retargeted: bool) -> Json:
    """Deliver through the real controller and return the retained files.

    One delivery merges a stack of two pull requests, so the second one gets a new base, and it guards all its
    requests against a second effect. In the other one the base advances before each merge lands, so that the
    controller binds the confirmed merge again.
    """
    with Lease(work.binding) as lease:
        controller = Checkpoints(work.binding, lease)
        if retargeted:
            guard_requests(work, controller)
        accept_stack = controller.ready_stack

        def ready_stack(*arguments: Any) -> Any:
            controller.record_decision({
                "id": "location", "scope": "delegated", "checkpoint": "discovery:batch", "receipt": "draft",
                "options": ["repository", "outside"], "answer": "repository", "authority": "scope",
                "rationale": "The product stays in the repository."})
            return accept_stack(*arguments)
        with mock.patch.object(controller, "ready_stack", ready_stack):
            stack = work.develop(controller, 2 if retargeted else 1)
        tip = work.start
        for number, opened in enumerate(stack):
            controller.begin_merge(controller.next_merge(tip), work.git("rev-parse", f"{opened.head}^{{tree}}"))
            if number:
                work.begin_publication(controller, opened, tip)
                opened = replace(opened, base="dev")
                controller.reconcile_publication(opened, tip)
                refused = work.begin_publication(controller, opened, tip)
                controller.confirm_unapplied(refused["intent"], opened, tip, "transient-no-effect")
            tip = land(work, controller, opened, tip, advance=not retargeted)
        finish_delivery(work, controller, shared=False)
        final = commit_closure(work, controller, tip)
        controller.plan_closure(final, tip)
        land(work, controller, final, tip, advance=not retargeted)
        controller.report()
    return retained(work)


def drive_guarded(work: Any, *, refused: bool) -> Json:
    """Guard one merge request that the provider refused or never answered. The owner then merges by hand."""
    with Lease(work.binding) as lease:
        controller = Checkpoints(work.binding, lease)
        guard_requests(work, controller)
        opened, = work.develop(controller, 1)
        controller.begin_merge(controller.next_merge(work.start), work.git("rev-parse", f"{opened.head}^{{tree}}"))
        sent = work.begin_publication(controller, opened, work.start)
        if refused:
            controller.confirm_unapplied(sent["intent"], opened, work.start, "transient-no-effect")
    return merged_by_the_owner(work, opened,
                               lambda controller, _: finish_delivery(work, controller, shared=False))


def drive_outside(work: Any) -> Json:
    """Finish a delivery in its worktree after the owner merged both pull requests by hand."""
    save_workspace(work.binding.common_dir, {
        "schema_version": 1, "spec": work.spec, "base": "dev", "base_tip": work.start, "state": "ready",
        "path": str(work.root), "home_branch": "dev", "created_by_run": True, "created_at": "2026-06-01T07:00:00Z",
        "removed_at": None, "setup": None})
    stack = work.develop_and_close(2)
    merged = [work.observation(opened, work.integrate(opened)) for opened in stack]
    recovery, lease = work.recovery_lease()
    with lease:
        controller = Checkpoints(recovery.binding, lease)
        tip = merged[-1].merge_commit
        controller.reconcile_external_integration(merged, tip)
        finish_delivery(work, controller, shared=True)
        final = commit_closure(work, controller, tip)
        controller.plan_closure(final, tip)
        land(work, controller, final, tip, advance=False)
        controller.report()
    return retained(work)


def drive_rebuilt(work: Any) -> Json:
    """Publish a closure, let the base change one of its files, and merge the closure that replaces it."""
    with Lease(work.binding) as lease:
        controller = Checkpoints(work.binding, lease)
        opened, = work.develop(controller, 1)
        controller.begin_merge(controller.next_merge(work.start), work.git("rev-parse", f"{opened.head}^{{tree}}"))
        tip = land(work, controller, opened, work.start, advance=False)
        finish_delivery(work, controller, shared=True)
        first = commit_closure(work, controller, tip)
        controller.plan_closure(first, tip)
        final, tip = rebuild_closure(work, controller, first)
        land(work, controller, final, tip, advance=False)
        controller.report()
    return retained(work)


def drive_unchanged(work: Any) -> Json:
    """Finish after the owner committed the shared files, so that no file is left for a closure."""
    with Lease(work.binding) as lease:
        controller = Checkpoints(work.binding, lease)
        opened, = work.develop(controller, 1)
        controller.begin_merge(controller.next_merge(work.start), work.git("rev-parse", f"{opened.head}^{{tree}}"))
        land(work, controller, opened, work.start, advance=False)
        finish_delivery(work, controller, shared=True, committed=True)
        controller.begin_closure(work.git("rev-parse", "HEAD"))
        controller.report()
    return retained(work)


def merged_by_the_owner(work: Any, opened: Pull, close: Callable[[Checkpoints, str], None],
                        **options: Any) -> Json:
    """Accept a merge that the owner made by hand, and let the caller finish and close the delivery."""
    merged = work.integrate(opened)
    tip = options.pop("later")() if "later" in options else merged
    recovery, lease = work.recovery_lease()
    with lease:
        controller = Checkpoints(recovery.binding, lease)
        report = controller.reconcile_external_integration([work.observation(opened, merged)], tip, **options)
        assert report["status"] == "integrated", report
        close(controller, tip)
        final = commit_closure(work, controller, tip)
        controller.plan_closure(final, tip)
        land(work, controller, final, tip, advance=False)
        controller.report()
    return retained(work)


def drive_edited(_: ModuleType, work: Any) -> Json:
    """Deliver a product file, while the owner edits the specification on the base before the merge."""
    reviewed = work.binding.original_digest
    with Lease(work.binding) as lease:
        controller = Checkpoints(work.binding, lease)
        controller.begin_draft()
        controller.draft_ready({"spec": work.spec, "verdict": "READY FOR DEVELOPMENT", "original_digest": reviewed,
                                "reviewed_digest": reviewed, "review_evidence": "independent critique"})
        controller.begin_development()
        work.write(".ai/tasks/todo/task-change/state.md", f"spec_path: {work.spec}\n")
        work.git("checkout", "-qb", "feature/example")
        work.write("product", "delivered\n")
        work.git("add", "--", "product")
        work.git("commit", "-qm", "Deliver the product")
        opened = Pull("example/repo", 1, "dev", "feature/example", work.git("rev-parse", "HEAD"), "open", False)
        candidate = {"pr": f"{work.ORIGIN_URL}/pull/1", "branch": opened.branch, "original_tip": opened.head,
                     "base_commit": work.start,
                     "pr_receipt": {"state": "OPEN", "base_ref": "dev", "head_sha": opened.head}}
        controller.ready_stack(work.task, {
            "command": "pre-review", "status": "ready",
            "resolution": {"task_path": str(work.task), "spec_path": str(work.root / work.spec)},
            "repositories": [{"path": str(work.root), "base_branch": "dev", "candidates": [candidate]}]}, [opened])
    work.git("checkout", "-q", "dev")
    work.write(work.spec, (work.root / work.spec).read_text() + "\nA note of the owner.\n")
    commit(work, "Clarify the specification", work.spec)
    return merged_by_the_owner(work, opened,
                               lambda controller, _: finish_delivery(work, controller, shared=False))


def finish_with_the_helper(handoffs: ModuleType, work: Any, controller: Checkpoints, spec: str) -> None:
    """Run every step of the real helper in the repository of a delivery with one pull request."""
    run = handoffs.FIXTURE.FinalizationChecks()
    entry, = controller.frozen_stack()
    merge, = controller.stage_evidence("integration")
    run.root = run.repo = work.root
    run.task, run.spec, run.evidence = work.task, work.root / spec, work.root / ".git/evidence.json"
    run.base, run.tip = work.start, entry.pull.head
    work.git("config", "orchestrail.fixture", "true")
    remote = work.root / ".git/isolated-origin.git"
    work.git("clone", "--bare", "-q", str(work.root), str(remote))
    work.git("config", f"url.{remote.as_uri()}.insteadOf", f"{work.ORIGIN_URL}.git")
    work.git("push", "-q", "origin", f":{entry.pull.branch}")
    work.write(".ai/tasks/todo/task-change/plan.md",
               "## Subtasks\n| ID | Name | Status |\n|---|---|---|\n| T-01 | Deliver | reviewed |\n")
    run.write_state()
    state = work.task / "state.md"
    intro = state.read_text().split("T-01 | ", 1)[0].replace(".ai/specs/delivery.md", spec)
    state.write_text(
        intro.replace("base_branch: main", "base_branch: dev") +
        "T-01 | Deliver | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n"
        f"  branch: {entry.pull.branch}\n  base_branch: dev\n  base_commit: {entry.point}\n"
        f"  commits: {entry.pull.head}\n  pr: {work.ORIGIN_URL}/pull/1\n  blocker: none\n"
        "  notes: controlled tests passed\n" + handoffs.FIXTURE.SUPPORT)
    run.put_evidence = partial(run.put_evidence, pull_requests=[{
        "url": f"{work.ORIGIN_URL}/pull/1", "repository": str(work.root), "state": "MERGED",
        "head_ref": entry.pull.branch, "head_sha": entry.pull.head, "base_ref": "dev",
        "merge_commit": merge["merge_commit"], "merged_at": merge["merged_at"]}])
    run.put_evidence()
    controller.begin_finalization()
    archived = run.checkpoint("archive", run.attested(run.clean_actions(run.prepare())))
    controller.accept_finalization(run.checkpoint("finish", archived))


def drive_archived(handoffs: ModuleType, work: Any) -> Json:
    """Run the controller and the helper after the owner merged the work and archived its specification."""
    def archive() -> str:
        (work.root / ".ai/specs/completed").mkdir()
        work.git("mv", work.spec, work.ARCHIVE)
        work.write("product", "delivered\n")
        return commit(work, "Archive the delivered specification", "product")
    opened, = work.develop_and_close()
    return merged_by_the_owner(
        work, opened, lambda controller, _: finish_with_the_helper(handoffs, work, controller, work.ARCHIVE),
        later=archive, spec_current=work.ARCHIVE)


def drive_answers() -> dict[str, Json]:
    """Finish in the worktree of a specification, and ask the helper again there and on the branch of a closure."""
    fixtures: Any = load_module(SCRIPTS / "check-finalization-worktree.py")
    fixtures.setUpModule()
    run = fixtures.CompleteRun()
    run.setUp()
    rendered = run.succeed("rendered", run.checkpoint("render", run.execute(run.prepare())))
    run.attest(run.changed())
    archived = run.succeed("archived", run.checkpoint("archive", run.checkpoint("knowledge", rendered)))
    answers = {}
    for name in ("first", "repeated", "closure"):
        if name == "closure":
            run.git(run.worktree, "switch", "-qc", "docs/closure")
        answer = archived = run.succeed("complete", run.checkpoint("finish", archived))
        paths = (answer["journal_path"], f"{answer['resolution']['task_path']}/state.md")
        answers[name] = {"answer": answer, "files": {path: Path(path).read_bytes() for path in paths}}
    return answers


# Deliveries in which the owner changed the specification. The tables of values do not cover them.
OWNER_DELIVERIES = {"edited": drive_edited, "archived": drive_archived}
# Deliveries with a guarded request that did not lead to the merge. The tables of values do not cover them.
GUARDED_DELIVERIES: dict[str, Callable[[Any], Json]] = {
    "refused": lambda work: drive_guarded(work, refused=True),
    "unanswered": lambda work: drive_guarded(work, refused=False)}
DELIVERIES: dict[str, Callable[[Any], Json]] = {
    "retargeted": lambda work: drive_merges(work, retargeted=True),
    "advanced": lambda work: drive_merges(work, retargeted=False),
    "outside": drive_outside, "rebuilt": drive_rebuilt, "unchanged": drive_unchanged}


# The files that a closure of the controller holds although the receipts do not prove that it must.
RECORD_FILE = ".ai/finalization-records/task-change.json"
FREE: dict[str, set[str]] = {
    "retargeted": set(), "advanced": set(), "unchanged": set(), "outside": {RECORD_FILE},
    # The later base can already hold the text of a shared file.
    "rebuilt": {RECORD_FILE, STATE_FILE}}


def leaves(value: Any, place: Place = ()) -> list[tuple[Place, Any]]:
    """Return every value without parts, and its place."""
    if not isinstance(value, (dict, list)) or not value:
        return [(place, value)]
    parts = value.items() if isinstance(value, dict) else enumerate(value)
    return [leaf for name, part in parts for leaf in leaves(part, (*place, name))]


def parts(value: Any, place: Place = ()) -> Iterator[tuple[Place, Any]]:
    """Name every row and every field, also those that have parts themselves."""
    for name, part in value.items() if isinstance(value, dict) else enumerate(value):
        yield (*place, name), part
        if isinstance(part, (dict, list)):
            yield from parts(part, (*place, name))


def without(value: Any, place: Place) -> Any:
    result = copy.deepcopy(value)
    holder = result
    for name in place[:-1]:
        holder = holder[name]
    del holder[place[-1]]
    return result


def empty_value(value: Any) -> Any:
    return type(value)() if isinstance(value, (dict, list, str)) else None


def other_value(value: Any) -> Any:
    """Return a value of the same kind, so that no check of the form refuses it."""
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + 7
    if isinstance(value, str):
        if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value):
            return ("9" if value[0] != "9" else "8") + value[1:]
        return value.replace("2026-", "2025-") if value.startswith("2026-") else f"{value}x"
    return "x" if value is None else [*value, "x"] if isinstance(value, list) else {"x": 1}


def named_place(record: Json, place: Place) -> str:
    """Name a place without its position. A receipt is named by its stage, and the last closure attempt is current."""
    names = ["#" if isinstance(name, int) else str(name) for name in place]
    if place[0] == "receipts" and len(place) > 1:
        names[:2] = [record["receipts"][place[1]]["stage"]]
    if place[0] == "closure_attempts" and len(place) > 1:
        names[:2] = ["current_attempt" if place[1] == len(record["closure_attempts"]) - 1 else "earlier_attempts"]
    if place[0] == "recovery_operations" and len(place) > 1:
        names[1] = "#"
    return ".".join(names)


def is_named(place: str, patterns: Iterable[str]) -> bool:
    return any(fnmatchcase(place, pattern) for pattern in patterns)


def is_distinctive(value: Any) -> bool:
    """Tell whether an equal value elsewhere is no accident: a digest, a time or a path."""
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}|\d{4}-\d\d-.*Z|\S+/\S+", value))


class RealDeliveryTests(unittest.TestCase):
    """The controller writes these records, so a field that it adds later appears here by itself."""

    deliveries: dict[str, Json]
    owner_deliveries: dict[str, Json]
    guarded_deliveries: dict[str, Json]
    answers: dict[str, Json]

    @classmethod
    def setUpClass(cls) -> None:
        handoffs = load_module(SCRIPTS / "check-delivery-handoffs.py")
        assert handoffs is not None
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        first = handoffs.ExternalIntegrationTests()
        cls.addClassCleanup(first.doCleanups)
        first.setUp()
        names = (*DELIVERIES, *OWNER_DELIVERIES, *GUARDED_DELIVERIES)
        works = [copied_work(first, Path(temporary.name).resolve() / name) for name in names]
        for name, work in zip(names, works):
            cls.addClassCleanup(work.doCleanups)
            if name in ("outside", "rebuilt", "unchanged"):
                share_knowledge(handoffs, work, tracked=name != "unchanged")
        # All guarded deliveries pin the same runtime, whose version nobody has to ask for.
        probe = mock.patch.object(recovery_runtime, "probe_version", lambda component: known("version 1"))
        with probe, ThreadPoolExecutor(len(works) + 1) as pool:
            answers = pool.submit(drive_answers)
            owned = pool.map(lambda drive, work: drive(handoffs, work), OWNER_DELIVERIES.values(),
                             works[len(DELIVERIES):])
            driven = pool.map(lambda drive, work: drive(work), DELIVERIES.values(), works)
            guarded = pool.map(lambda drive, work: drive(work), GUARDED_DELIVERIES.values(),
                               works[len(DELIVERIES) + len(OWNER_DELIVERIES):])
            cls.guarded_deliveries = dict(zip(GUARDED_DELIVERIES, guarded))
            cls.deliveries = dict(zip(DELIVERIES, driven))
            cls.owner_deliveries = dict(zip(OWNER_DELIVERIES, owned))
            cls.answers = answers.result()

    def outcome(self, delivery: Json, record: Json) -> str:
        """Return `complete` for a changed record, or the reason that refuses it."""
        path, _, state = delivery["paths"]
        files = {**delivery["files"], path: as_bytes(record)}

        def read(asked: str | Path) -> bytes:
            if str(asked) not in files:
                raise FileNotFoundError(asked)
            return files[str(asked)]
        candidate = {"project_id": "sample", "task_id": "sample", "mode": "managed", "response": None,
                     "delivery_record": path, "journal": None, "state": state, "archives": [], "parent_run": None,
                     "corrections": []}
        result = closure.verify_candidate(candidate, read)
        return result["reasons"][0] if result["proof"] is None else result["proof"]["delivery"]["reason"] or "complete"

    def verdict(self, given: Json, answer: Json) -> str:
        """Return `verified` for an answer beside the files of its journal, or the reason that refuses it."""
        files = {**given["files"], "/answer.json": encoded(answer)}
        candidate = {"project_id": "sample", "task_id": "sample", "mode": "standalone", "response": "/answer.json",
                     "delivery_record": None, "journal": None, "state": list(given["files"])[1], "archives": [],
                     "parent_run": None, "corrections": []}
        result = closure.verify_candidate(candidate, lambda path: files[str(path)])
        return result["reasons"][0] if result["reasons"] else result["status"]

    def test_answer_of_every_path_of_the_helper_is_accepted(self) -> None:
        """A finish that is repeated on the branch of a closure names no actions, and copies all other fields."""
        different = {"first": set(), "repeated": set(), "closure": {"actions"}}
        for name, given in self.answers.items():
            answer, journal = given["answer"], json.loads(next(iter(given["files"].values())))
            with self.subTest(name):
                self.assertTrue(journal["actions"])
                self.assertEqual({field for field in closure.COPIED_FIELDS if answer.get(field) != journal.get(field)},
                                 different[name])
                self.assertEqual(self.verdict(given, answer), "verified")
        tree = ast.parse((SCRIPTS / "phase-finalize.py").read_text(encoding="utf-8"))
        callers = {function.name for function in tree.body if isinstance(function, ast.FunctionDef)
                   and any(isinstance(node, ast.Call) and getattr(node.func, "id", None) == "response"
                           for node in ast.walk(function))}
        self.assertEqual(callers, {"execute", "recorded_answer"}, "another path of the helper gives an answer")

    def test_answer_without_its_actions_has_exactly_the_repeated_form(self) -> None:
        first, closing = self.answers["first"], self.answers["closure"]
        actions = first["answer"]["actions"]
        added = {name: first["answer"][name] for name in ("hook_receipts", "finalization_record", "untracked_files")}
        for name, given, changes in (
                ("a first answer", first, {"actions": []}),
                *((f"{name} of a first answer", closing, {name: value}) for name, value in added.items()),
                *((f"actions {value!r:.20}", closing, {"actions": value})
                  for value in (actions[:1], actions[1:], [{}], None, {}, "", False)),
                ("another field", closing, {"repositories": []}), ("no plan", closing, {"plan_digest": "1" * 64})):
            with self.subTest(name):
                self.assertEqual(self.verdict(given, {**given["answer"], **changes}), "outcome_mismatch")
        with self.subTest("an earlier helper added none of the other fields"):
            earlier = {name: value for name, value in first["answer"].items() if name not in added}
            self.assertEqual(self.verdict(first, earlier), "verified")
        with self.subTest("no field"):
            self.assertEqual(self.verdict(closing, without(closing["answer"], ("actions",))), "outcome_mismatch")

    def test_deliveries_with_a_changed_specification_are_complete(self) -> None:
        expected = {"edited": {".ai/specs/change.md", ".ai/specs/completed/change.md"}, "archived": {RECORD_FILE}}
        for name, delivery in self.owner_deliveries.items():
            record, journal = delivery["record"], self.journal_of(delivery)
            with self.subTest(name):
                self.assertEqual(self.outcome(delivery, record), "complete")
                delta = {row["path"]: row for row in record["receipts"][-1]["intent"]["delta"]}
                self.assertEqual(delta.keys(), expected[name])
                rows = closure._closure_rows(record, journal, delta)
                self.assertEqual({rows[path].need for path in delta}, {"may"})
        archived = self.journal_of(self.owner_deliveries["archived"])
        self.assertEqual(archived["spec_original"], archived["spec_current"])
        self.assertTrue(archived["actions"])

    def renewed(self, record: Json) -> Json:
        """Let the report repeat the changed record, so that it does not reveal the change first."""
        try:
            who = record["identity"]
            binding = SimpleNamespace(spec=who["spec"], base=who["base"], origin=who["origin"],
                                      starting_tip=record["starting_tip"])
            controller = SimpleNamespace(
                lease=SimpleNamespace(read=lambda: dict(record), write=lambda value: None), binding=binding,
                leave_integration=lambda: None,
                stage_evidence=lambda stage: [row["evidence"] for row in record["receipts"] if row["stage"] == stage])
            return {**record, "terminal_report": Checkpoints.report(controller)}
        except (Blocked, KeyError, TypeError, AttributeError):
            return record

    def outcome_of_change(self, delivery: Json, place: Place, record: Json) -> str:
        """Verify a changed record once, with a report that repeats the change unless the report itself changed."""
        return self.outcome(delivery, record if place[0] == "terminal_report" else self.renewed(record))

    def accepted(self, delivery: Json, suffix: str = "") -> set[str]:
        """Change every value once and return the places whose change leaves the delivery complete."""
        record, found = delivery["record"], set()
        for place, value in leaves(record):
            name = named_place(record, place)
            if name in found or not str(place[-1]).endswith(suffix):
                continue
            if self.outcome_of_change(delivery, place, changed(record, place, other_value(value))) == "complete":
                found.add(name)
        return found

    def accepted_without(self, delivery: Json) -> set[str]:
        """Remove every row and field once, empty each of them once, and return the places that nothing misses."""
        record, found = delivery["record"], set()
        for place, value in parts(record):
            name = named_place(record, place)
            if name == "closure.intent.delta.#":
                name = f"closure.intent.delta.{value['path']}"
            if place[0] == "terminal_report" or name in found:
                continue
            for other in (without(record, place), changed(record, place, empty_value(value))):
                if other != record and self.outcome_of_change(delivery, place, other) == "complete":
                    found.add(name)
                    break
        return found

    def test_records_of_the_controller_are_complete(self) -> None:
        for name, delivery in self.deliveries.items():
            with self.subTest(name):
                self.assertEqual(self.outcome(delivery, delivery["record"]), "complete")
        merges = {name: [row["intent"] for row in delivery["record"]["receipts"] if row["stage"] == "integration"]
                  for name, delivery in self.deliveries.items()}
        self.assertIn("retarget", merges["retargeted"][1])
        self.assertIn("merged", merges["advanced"][0])
        self.assertIn("merged", self.deliveries["advanced"]["record"]["receipts"][-1]["intent"])
        self.assertEqual([row["external"] for row in merges["outside"]], [True, True])
        guarded = self.deliveries["retargeted"]["record"]["recovery_operations"]
        for key, row in guarded.items():
            recovery_decision.validate_record(row)
            self.assertEqual(recovery_decision.operation_key(row["identity"]), key)
        attempts = sorted(guarded.values(), key=lambda row: row["prepared_at"])
        self.assertEqual([(row["operation"]["external_reference"]["value"].split(":")[0], row["state"])
                          for row in attempts], [("merge", "applied"), ("retarget", "applied"),
                                                 ("merge", "verified-unapplied"), ("merge", "applied"),
                                                 ("merge", "applied")])
        outside, rebuilt = (self.deliveries[name]["record"] for name in ("outside", "rebuilt"))
        self.assertIn("workspace", outside)
        self.assertEqual([len(record["closure_attempts"]) for record in (outside, rebuilt)], [1, 2])
        unchanged = self.deliveries["unchanged"]["record"]["receipts"]
        self.assertEqual(unchanged[-1]["evidence"]["outcome"], "verified-no-op")
        self.assertTrue(unchanged[-2]["evidence"]["knowledge_index_history"])
        for record in (outside, rebuilt):
            finish = record["receipts"][-2]["evidence"]
            for name in ("knowledge_baseline", "knowledge_delta_replacements", "finalization_record"):
                self.assertTrue(finish[name], name)

    def attempts_of(self, record: Json) -> list[tuple[str, Json]]:
        """Return the guarded attempts of a record with their keys, the first one first."""
        return sorted(copy.deepcopy(record["recovery_operations"]).items(), key=lambda item: item[1]["prepared_at"])

    def outcome_with(self, delivery: Json, attempts: Any) -> str:
        return self.outcome(delivery, self.renewed({**delivery["record"], "recovery_operations": attempts}))

    def test_open_attempt_leaves_the_delivery_open(self) -> None:
        delivery = self.deliveries["retargeted"]
        attempts = self.attempts_of(delivery["record"])
        for number, (key, row) in enumerate(attempts):
            if row["state"] != "applied":
                continue  # A later attempt follows this one, so an open one breaks the series.
            for state, revision in (("prepared", 1), ("uncertain", 2)):
                with self.subTest(number=number, state=state):
                    waiting = {**row, "state": state, "revision": revision, "evidence": None,
                               "updated_at": row["prepared_at"],
                               "observed_effect": {"value": None, "reason": "not_observed"}}
                    recovery_decision.validate_record(waiting)
                    self.assertEqual(self.outcome_with(delivery, {**dict(attempts), key: waiting}), "stage_open")

    def test_damaged_attempts_leave_the_delivery_unproven(self) -> None:
        delivery = self.deliveries["retargeted"]
        attempts = self.attempts_of(delivery["record"])
        rows, (key, row) = dict(attempts), attempts[-1]
        first, second = attempts[2], attempts[3]
        self.assertEqual((first[1]["state"], second[1]["lineage"]), ("verified-unapplied", first[0]))

        def foreign(**changes: str) -> Json:
            other = {**row, "identity": {**row["identity"], **changes}}
            recovery_decision.validate_record(other)
            kept = {name: value for name, value in rows.items() if name != key}
            return {**kept, recovery_decision.operation_key(other["identity"]): other}
        cases: dict[str, Any] = {
            "another delivery": foreign(assignment_id="9" * 64), "another role": foreign(role="checker"),
            "another key": {("9" * 64 if name == key else name): value for name, value in rows.items()},
            "missing earlier attempt": {name: value for name, value in rows.items() if name != first[0]},
            "later attempt without proof": {**rows, first[0]: {
                **first[1], "state": "applied",
                "observed_effect": {"value": first[1]["evidence"]["digest"], "reason": None}}},
            "applied without evidence": {**rows, key: {**row, "evidence": None}},
            "no attempt": {**rows, key: None}, "unknown field": {**rows, key: {**row, "added": 1}},
            "text": "rows", "list": [row], "empty list": [], "nothing": None, "number": 0}
        for name, value in cases.items():
            with self.subTest(name):
                self.assertEqual(self.outcome_with(delivery, value), "receipt_missing")

    def test_delivery_without_attempts_needs_no_recovery_module(self) -> None:
        absent = mock.Mock(side_effect=Blocked("a guarded provider request needs the recovery modules"))
        guarded, ordinary = self.deliveries["retargeted"], self.deliveries["advanced"]
        self.assertNotIn("recovery_operations", ordinary["record"])
        with mock.patch("delivery_controller.recovery_modules", absent):
            self.assertEqual(self.outcome(ordinary, ordinary["record"]), "complete")
            self.assertEqual(self.outcome_with(ordinary, {}), "complete")
            absent.assert_not_called()
            self.assertEqual(self.outcome(guarded, guarded["record"]), "receipt_missing")
            absent.assert_called()

    def test_merge_of_the_owner_after_a_guarded_request_is_complete(self) -> None:
        """The controller settles a request without an answer, and it leaves a refused one as it is."""
        for name, state in (("refused", "verified-unapplied"), ("unanswered", "applied")):
            with self.subTest(name):
                delivery = self.guarded_deliveries[name]
                record = delivery["record"]
                self.assertEqual([row["state"] for _, row in self.attempts_of(record)], [state])
                merge, = (row for row in record["receipts"] if row["stage"] == "integration")
                self.assertIs(merge["evidence"]["external"], True)
                self.assertEqual(self.outcome(delivery, record), "complete")

    def journal_of(self, delivery: Json) -> Json:
        return json.loads(delivery["files"][delivery["paths"][1]])

    def without_rows(self, record: Json, paths: Iterable[str]) -> Json:
        kept = [row for row in record["receipts"][-1]["intent"]["delta"] if row["path"] not in paths]
        return changed(record, ("receipts", len(record["receipts"]) - 1, "intent", "delta"), kept)

    def test_derived_files_are_the_files_of_the_controller(self) -> None:
        """Every needed file is in the closure, every file in it is derived, and only the named ones are free."""
        for name, delivery in self.deliveries.items():
            record = delivery["record"]
            delta = {row["path"]: row for row in record["receipts"][-1]["intent"]["delta"]}
            rows = closure._closure_rows(record, self.journal_of(delivery), delta)
            needed = {path for path, row in rows.items() if row.need == "must"}
            with self.subTest(name):
                self.assertEqual(delta.keys() - needed, FREE[name])
                self.assertLessEqual(needed, delta.keys())
                self.assertLessEqual(delta.keys(), rows.keys())
                for path in needed:
                    self.assertEqual(rows[path].before, delta[path]["before"])

    def test_closure_without_any_set_of_its_files_is_refused(self) -> None:
        """Remove every set of files, so also both halves of a move, all files of one reason and all files."""
        for name in PUBLISHED:
            delivery = self.deliveries[name]
            record = delivery["record"]
            paths = [row["path"] for row in record["receipts"][-1]["intent"]["delta"]]
            for size in range(1, len(paths) + 1):
                for removed in combinations(paths, size):
                    outcome = self.outcome(delivery, self.renewed(self.without_rows(record, removed)))
                    with self.subTest(name, removed=removed):
                        self.assertEqual(outcome == "complete", set(removed) <= FREE[name])

    def test_published_closure_is_not_a_closure_without_changes(self) -> None:
        for name in PUBLISHED:
            record = self.deliveries[name]["record"]
            tip = record["receipts"][-1]["intent"]["tip"]
            nothing = {"stage": "closure", "intent": {"tip": tip, "delta": []},
                       "evidence": {"outcome": "verified-no-op", "tip": tip}}
            for dropped in ((), ("closure_attempts",), ("closure_attempts", "superseded_plans")):
                with self.subTest(name, dropped=dropped):
                    other = {field: value for field, value in record.items() if field not in dropped}
                    other = self.renewed({**other, "receipts": [*record["receipts"][:-1], nothing]})
                    self.assertEqual(self.outcome(self.deliveries[name], other), "closure_unconfirmed")

    def test_closure_without_changes_has_no_publication(self) -> None:
        delivery, rebuilt = self.deliveries["unchanged"], self.deliveries["rebuilt"]["record"]
        for field in ("closure_attempts", "superseded_plans"):
            with self.subTest(field):
                record = {**delivery["record"], field: rebuilt[field][:1]}
                self.assertEqual(self.outcome(delivery, self.renewed(record)), "closure_unconfirmed")

    def test_changed_copy_of_the_journal_never_excuses_a_missing_file(self) -> None:
        for name, delivery in self.deliveries.items():
            record = delivery["record"]
            finish, needed = len(record["receipts"]) - 2, [
                row["path"] for row in record["receipts"][-1]["intent"]["delta"] if row["path"] not in FREE[name]]
            for field in (*closure.COPIED_FIELDS, "archive_intent", "spec_original"):
                if field == "recovery_actions":
                    continue  # the helper computes it when the journal has none
                value = record["receipts"][finish]["evidence"].get(field)
                for other in (other_value(value), empty_value(value) if value else ["x"], [{"x": 1}]):
                    copies = changed(record, ("receipts", finish, "evidence", field), other)
                    for removed in ([], needed[:1]):
                        with self.subTest(name, field=field, value=other, removed=removed):
                            outcome = self.outcome(delivery, self.renewed(self.without_rows(copies, removed)))
                            self.assertIn(outcome, ("outcome_mismatch", "identity_mismatch"))

    def test_record_has_the_fields_of_its_version(self) -> None:
        """A field that a later version introduced proves the fields that this version already wrote."""
        attempt_fields = ("branch", "parent", "tree", "head", "number", "state", "replacements", "review",
                          "superseded_at")
        for name, delivery in self.deliveries.items():
            record = delivery["record"]
            evidence = ("receipts", len(record["receipts"]) - 2, "evidence")
            places: list[Place] = [("pending_provider_effects",), ("provider_retry_deadlines",), ("testing_policy",),
                                   (*evidence, "schema_version"), (*evidence, "knowledge_baseline")]
            places += [("closure_attempts", number, field) for field in attempt_fields
                       for number in range(len(record.get("closure_attempts", [])))]
            places += [("checkout",)] if "workspace" in record else []
            for place in places:
                with self.subTest(name, place=place):
                    self.assertNotEqual(self.outcome(delivery, self.renewed(without(record, place))), "complete")

    def test_each_later_field_proves_the_knowledge_baseline(self) -> None:
        """A record of the first version has none of these fields, and it stays accepted."""
        delivery = self.deliveries["outside"]
        later = ("workspace", "checkout", "testing_policy", "closure_attempts")
        finish = ("knowledge_delta_replacements", "finalization_record", "untracked_files")
        full = delivery["record"]
        number, journal = len(full["receipts"]) - 2, self.journal_of(delivery)
        del journal["knowledge_delta_replacements"]
        files = {**delivery["files"], delivery["paths"][1]: encoded(journal)}
        first = {name: value for name, value in full.items() if name not in later}
        evidence = {name: value for name, value in full["receipts"][number]["evidence"].items()
                    if name not in (*finish, "knowledge_baseline")}
        evidence["revision"] = digest(encoded(journal))
        first = changed(first, ("receipts", number, "evidence"), evidence)
        record_file = {row["path"] for row in full["receipts"][-1]["intent"]["delta"]
                       if row["path"].startswith(".ai/finalization-records/")}
        first = self.without_rows(first, record_file)
        older = {**delivery, "files": files}
        self.assertEqual(self.outcome(older, self.renewed(first)), "complete")
        attempts = changed(full["closure_attempts"], (0, "replacements"), [])
        for fields, reason in (({"testing_policy": "off"}, "receipt_missing"),
                               ({"testing_policy": "off", "checkout": "."}, "receipt_missing"),
                               ({"closure_attempts": attempts}, "receipt_missing")):
            with self.subTest(fields=list(fields)):
                self.assertEqual(self.outcome(older, self.renewed({**first, **fields})), reason)
        with self.subTest("a finish that names its record"):
            names = {name: full["receipts"][number]["evidence"][name] for name in finish[1:]}
            other = changed(first, ("receipts", number, "evidence"), {**evidence, **names})
            self.assertEqual(self.outcome(older, self.renewed(other)), "receipt_missing")
        with self.subTest("a finish that repeats its texts"):
            told = {**evidence, "revision": full["receipts"][number]["evidence"]["revision"],
                    finish[0]: full["receipts"][number]["evidence"][finish[0]]}
            other = changed(first, ("receipts", number, "evidence"), told)
            self.assertEqual(self.outcome(delivery, self.renewed(other)), "receipt_missing")

    def test_every_value_is_compared_or_named(self) -> None:
        for name, delivery in self.deliveries.items():
            places, patterns = self.accepted(delivery), names_in(UNCOMPARED, name)
            with self.subTest(name, check="a value that nothing compares and no pattern names"):
                self.assertEqual(sorted(place for place in places if not is_named(place, patterns)), [])
            with self.subTest(name, check="a pattern that no value needs"):
                self.assertEqual([one for one in patterns if not any(is_named(place, [one]) for place in places)], [])

    def test_missing_or_empty_value_is_refused_or_named(self) -> None:
        for name, delivery in self.deliveries.items():
            found, named = self.accepted_without(delivery), names_in(MISSING, name)
            values = names_in(UNCOMPARED, name)
            with self.subTest(name, check="a missing or empty place that no table names"):
                self.assertEqual(sorted(place for place in found if not is_named(place, [*named, *values])), [])
            with self.subTest(name, check="a name that no place needs"):
                self.assertEqual([one for one in named if not any(is_named(place, [one]) for place in found)], [])

    def test_time_at_the_edge_of_the_calendar_gives_a_reason(self) -> None:
        for name, delivery in self.deliveries.items():
            record, seen = delivery["record"], 0
            for place, value in leaves(record):
                if place[0] == "terminal_report" or not str(place[-1]).endswith("_at") or value is None:
                    continue
                seen += 1
                for time in EDGES:
                    with self.subTest(name, place=named_place(record, place), time=time):
                        other = self.renewed(changed(record, place, time))
                        if self.outcome(delivery, other) == "complete":
                            self.assertTrue(is_named(named_place(record, place), names_in(UNCOMPARED, name)))
            self.assertGreater(seen, 0)

    def test_value_that_only_one_place_records_has_no_equal(self) -> None:
        """Compare the claims of the table with the records, because a wrong claim hides a missing comparison."""
        unused = {(pattern, one) for pattern, row in UNCOMPARED.items() for one in row.equal}
        for name, delivery in self.deliveries.items():
            record = delivery["record"]
            values = [(named_place(record, place), value) for place, value in leaves(record)
                      if place[0] != "terminal_report" and is_distinctive(value)]
            for pattern, row in names_in(UNCOMPARED, name).items():
                if row.kind not in (ONCE, GIT):
                    continue
                own = {value for place, value in values if is_named(place, [pattern])}
                equal = {place for place, value in values if value in own and not is_named(place, [pattern])}
                unused -= {(pattern, one) for one in row.equal if any(is_named(place, [one]) for place in equal)}
                with self.subTest(name, pattern=pattern):
                    self.assertEqual(sorted(place for place in equal if not is_named(place, row.equal)), [])
        self.assertEqual(sorted(unused), [], "a named place that is equal in no delivery")

    def test_table_names_existing_writers_and_its_reasons(self) -> None:
        modules = {"phase-finalize": load_module(SCRIPTS / "phase-finalize.py")}
        for pattern, row in [*UNCOMPARED.items(), *MISSING.items()]:
            with self.subTest(pattern):
                name, _, function = row.writer.partition(".")
                writer = modules.get(name) or sys.modules[name]
                for part in function.split("."):
                    writer = getattr(writer, part)
                self.assertTrue(inspect.isfunction(writer))
                self.assertIn(row.kind, (ONCE, GIT, JOURNAL, REPORT, HISTORY))
                self.assertEqual(bool(row.why), row.kind not in (JOURNAL, REPORT))
                self.assertLessEqual(set(row.only), set(DELIVERIES))

    def test_every_field_that_a_writer_names_is_in_a_delivery(self) -> None:
        """Some fields are written only in a recovery, where a simple delivery would never show them."""
        written = set().union(*(written_fields((SCRIPTS / name).read_text(encoding="utf-8"))
                                for name in ("delivery_controller.py", "delivery_state.py")))
        seen = set().union(*(delivery["record"] for delivery in self.deliveries.values()))
        self.assertLessEqual({"decisions", "superseded_plans", "closure_attempts", "recovered_errors"}, written)
        self.assertEqual(written - seen, set(WRITTEN_ELSEWHERE), "see the steps above the table")
        for line in ('record["added_later"] = []', 'record.setdefault("added_later", []).append(1)',
                     'self.lease.write({**record, "added_later": []})'):
            with self.subTest(line):
                self.assertEqual(written_fields(line), {"added_later"})

    def test_unknown_field_of_a_writer_is_reported(self) -> None:
        delivery = self.deliveries["retargeted"]
        for place in ((1, "evidence"), (3, "intent"), (5, "intent", "publication")):
            with self.subTest(place=place):
                record = changed(delivery["record"], ("receipts", *place, "added_later"), "value")
                self.assertEqual(self.outcome(delivery, record), "complete")
                found = self.accepted({**delivery, "record": record}, "added_later")
                self.assertEqual([is_named(one, names_in(UNCOMPARED, "retargeted")) for one in found], [False])

    def test_fixture_has_the_shapes_of_the_controller(self) -> None:
        def shape(record: Json) -> set[str]:
            return {named_place(record, place) for place, _ in leaves(record) if place[0] == "receipts"}
        # The synthetic receipts have the shape of a delivery that merges its own pull requests.
        real = set().union(*(shape(self.deliveries[name]["record"]) for name in ("retargeted", "advanced")))
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        project = Project(Path(temporary.name).resolve() / "base")
        project.base.mkdir()
        project.restore()
        synthetic = shape({"receipts": json.loads(json.dumps(project.receipts()))})
        # The accepted answer comes from the real helper in the fixture, and the lists of paths can be empty.
        ignored = ("finalization.evidence*", "draft.evidence.admitted_paths*", "*.delta.#.*")
        difference = {name for name in real ^ synthetic if not is_named(name, ignored)}
        merged = {f"{stage}.intent.merged.{name}" for stage in ("integration", "closure") for name in pull(1)}
        self.assertEqual(difference, merged)


if __name__ == "__main__":
    unittest.main()
