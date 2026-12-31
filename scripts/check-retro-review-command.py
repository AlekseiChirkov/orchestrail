#!/usr/bin/env python3
"""Offline checks for the command, the workflow and the guide of a retrospective review.

The synthetic project and its stages come from the suite of the operations. A call of the command
is compared with the same direct call on the same bytes. No trial, model or connection is
started, and every time is given by the test. Only a few tests start a process: for the closed
output, a missing module and the examples of the guide.
"""
from __future__ import annotations

import ast
from collections.abc import Callable, Iterable
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
COMMAND = SCRIPTS / "retro-review.py"
GUIDE = ROOT / "docs/RETROSPECTIVE-REVIEW.md"
WORKFLOW = ROOT / "workflows/retro-review.md"
Json = dict[str, Any]


def load_module(name: str, file_name: str) -> Any:
    """Load a script under its own module name, or return None while it does not exist."""
    path = SCRIPTS / file_name
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# This suite owns the synthetic project and the parts of every operation.
project: Any = load_module("check_retro_review", "check-retro-review.py")
review: Any = project.review
# `retro_review` is the name of the operations, so the command needs another one.
command: Any = load_module("retro_review_command", "retro-review.py")

import retro_assessment as assessment  # noqa: E402
import retro_events  # noqa: E402
import retro_journal  # noqa: E402
import retro_observer  # noqa: E402
import retro_summary as summary  # noqa: E402
import retro_triage as triage  # noqa: E402
import retro_trials as trials  # noqa: E402
from usage_telemetry_contract import canonical_bytes, content_id  # noqa: E402

sha = project.sha
FINISHED, UNFINISHED, INVALID, UNKNOWN_EFFECT, ESCALATED = 0, 1, 2, 3, 4
INPUT_LIMIT = 16 * 1024 * 1024
NOT_READ = {"value": None, "reason": "not_read"}


def setUpModule() -> None:
    project.setUpModule()


def tearDownModule() -> None:
    project.tearDownModule()


def flat(text: str) -> str:
    return " ".join(text.split())


class Answer:
    """What one run of the command has shown."""

    def __init__(self, code: int, output: bytes, note: str) -> None:
        self.code, self.output, self.note = code, output, note
        self.lines = [json.loads(line) for line in output.splitlines()]
        self.record = self.lines[-1] if self.lines else None

    def summary(self) -> tuple[int, str, list[str]]:
        if self.record is None:
            return self.code, "nothing printed", [self.note]
        return self.code, self.record["status"], self.record["reasons"]


class CommandCase(project.ReviewCase):
    """The project of the operations, driven through the command."""

    def setUp(self) -> None:
        self.assertIsNotNone(command, "the command does not exist")
        super().setUp()
        # The command has no verifier, so the direct calls of a comparison have none either.
        self.plain = review.Review(lambda: self.policy)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.private = Path(folder.name).resolve()
        self.policy_file = self.private / "policy.json"

    def write(self, name: str, content: Any) -> Path:
        path = self.private / name
        path.write_bytes(content if isinstance(content, bytes) else json.dumps(content).encode())
        path.chmod(0o600)
        return path

    def arguments(self, operation: str, parts: Json, head: Any = None) -> list[str]:
        found = [operation.replace("_", "-"), "--policy", str(self.policy_file)]
        if parts:
            if isinstance(parts.get("draft"), bytes):
                parts = {**parts, "draft": parts["draft"].decode()}
            found += ["--input", str(self.write("input.json", parts))]
        return found if head is None else [*found, "--expected-head", head]

    def start(self, arguments: list[str], now: str | None = None) -> Answer:
        output, note = io.BytesIO(), io.StringIO()
        if now is None:
            self.minute += 1
            now = project.later(self.minute)
        code = command.main(arguments, output, note, lambda: now)
        return Answer(code, output.getvalue(), note.getvalue())

    def run_command(self, operation: str, head: Any = None, now: str | None = None,
                    **parts: Any) -> Answer:
        self.write("policy.json", self.policy)
        return self.start(self.arguments(operation, parts, head), now)

    def compare(self, operation: str, **parts: Any) -> Answer:
        """Require that the command saves and answers the same bytes as the direct call."""
        before = project.read_tree(self.base)
        self.minute += 1
        now = project.later(self.minute)
        direct = getattr(self.plain, operation)(now=now, **copy.deepcopy(parts))
        saved = project.read_tree(self.base)
        project.write_tree(self.base, before)
        answer = self.run_command(operation, now=now, **parts)
        self.assertEqual(answer.output.splitlines()[-1], canonical_bytes(direct))
        self.assertEqual(project.read_tree(self.base), saved)
        self.assertEqual(answer.lines[:-1], direct["escalations"])
        self.assertEqual(answer.note.count("\n"), len(direct["escalations"]))
        return answer

    def silent_command(self, operation: str, **options: Any) -> Answer:
        """Run the command and require that no byte of the project has changed."""
        before = project.read_tree(self.base)
        answer = self.run_command(operation, **options)
        self.assertEqual(project.read_tree(self.base), before)
        return answer

    def two_registers(self) -> tuple[Json, Json]:
        """Copy the journal, and return the policies of the old review and the later register."""
        shutil.copytree(self.base / "journal", self.base / "later")
        return (project.make_policy(
            self.base, trial_budget=project.make_budget(revision=2, max_trials=0)),
            project.make_policy(self.base, journal=str(self.base / "later")))

    def critical(self, **changes: Any) -> Json:
        return self.intake_parts(project.observation(critical="yes"), **changes)


class OperationTests(CommandCase):
    def test_audit_report_shows_whether_a_lost_withdrawal_was_saved(self) -> None:
        """The same answer can be given again, so a repeat would withdraw that one as well."""
        real = retro_journal.Journal.append
        for is_saved in (True, False):
            with self.subTest(is_saved=is_saved):
                self.judged()
                given = {"audit_id": "audit-1", "confirmed_by": "owner-1", "answer":
                         self.audit_answer(self.done("draw_audit", audit_id="audit-1",
                                                     reviewer=project.worker("auditor")))}
                self.done("record_audit", **given)
                withdrawal = {"audit_id": "audit-1", "confirmed_by": "owner-1",
                              "withdrawn": content_id(given["answer"])}

                def lose(journal: Any, *arguments: Any, **options: Any) -> Json:
                    if is_saved:
                        real(journal, *arguments, **options)
                    return {"status": "journal_unavailable"}

                with mock.patch.object(retro_journal.Journal, "append", lose):
                    lost = self.run_command("record_audit", head=self.head(), **withdrawal)
                called = project.later(self.minute)
                self.assertEqual(lost.code, UNKNOWN_EFFECT)
                if is_saved:
                    self.done("record_audit", **given)
                report = self.run_command("audit_report", audit_id="audit-1").record
                self.assertEqual([(row["answer_digest"], row["recorded_at"] >= called)
                                  for row in report["result"]["withdrawn"]],
                                 [(withdrawal["withdrawn"], True)] if is_saved else [])
                again = self.run_command("record_audit", head=report["head"]["value"],
                                         **withdrawal)
                self.assertEqual(again.summary(), (FINISHED, "done", []))
                self.assertEqual(len(self.run_command("audit_report", audit_id="audit-1").record[
                    "result"]["withdrawn"]), 2 if is_saved else 1)

    def audit_answer(self, drawn: Json) -> Json:
        packet = drawn["packets"][0]
        return {"schema_version": 1, "kind": "audit_reassessment", "case": packet["case"],
                "packet_digest": content_id(packet["packet"]), "reviewer": project.worker("auditor"),
                "depth": {"value": 2, "reason": None}, "confirmation_digest": sha("confirmation")}

    def judged(self) -> None:
        """Freeze a plan and decide two findings within its period."""
        self.at_stage("cohort")
        self.done("freeze_audit", plan=project.make_audit_plan())
        self.minute = 20
        for task in ("task-1", "task-2"):
            self.done("intake", **self.intake_parts(
                project.observation(value="12", nature="problem"), task=task, draft_digest=None))
            self.conclude(**self.key(task=task), without_critic=True)
        self.minute = 2000

    def test_every_operation_is_the_direct_call(self) -> None:
        """Walk through all operations, each from the bytes that the ones before it have left."""
        seen = {}

        def step(operation: str, **parts: Any) -> Any:
            with self.subTest(operation):
                answer = self.compare(operation, **parts)
                self.assertEqual(answer.summary(), (FINISHED, "done", []))
            seen[operation] = answer.record["result"]
            return seen[operation]

        step("record_cohort", cohort=project.make_cohort())
        step("scan")
        step("route", notices=[project.make_notice()])
        packet = step("intake", **self.intake_parts())["packet_digest"]
        seal = project.make_seal(packet)
        step("seal", **self.key(), seal=seal)
        self.assertEqual(step("disclose", **self.key(), draft=project.DRAFT)["draft"],
                         project.DRAFT.decode())
        step("rebut", **self.key(), rebuttal={
            "schema_version": 1, "kind": "review_rebuttal", "text": "The cache was cold.",
            "seal_digest": content_id(seal), "evidence_digests": [sha("cold run")]})
        hypothesis = project.make_hypothesis(seal)
        step("propose", **self.key("finding-1"), hypothesis=hypothesis)
        spare = self.trial_parts(hypothesis=hypothesis, task="spare", role="replication")
        step("reserve_trial", **spare)
        step("release_trial", trial_id=project.trial_name(spare["plan"]),
             proof_digest=sha("proof"), reason="It never started.")
        trial = self.trial_parts(hypothesis=hypothesis)
        step("reserve_trial", **trial)
        step("start_trial", **self.start_parts(trial))
        step("settle_trial", **self.settlement_parts(trial))
        step("conclude", **self.key("finding-1"))
        step("status")
        self.assertTrue(step("decision", event_id=project.event_name())["decisions"][0][
            "is_present"])
        row = {**step("export_trials")["rows"][0], "cap": project.money(6)}
        copies = step("import_trials", rows=[row], origin="register-b")["copies"]
        step("reconcile_trial", trial_id=row["trial_id"], row_digest=copies[0]["row_digest"],
             evidence_digest=sha("ruling"))
        step("summarize", scope_id="scope-1", inventory=["task-1"], managed=False, receipts=[],
             acceptance={"state": "accepted", "evidence_digest": sha("acceptance")})
        self.judged()
        drawn = step("draw_audit", audit_id="audit-1", reviewer=project.worker("auditor"))
        step("record_audit", audit_id="audit-1", answer=self.audit_answer(drawn),
             confirmed_by="owner-1")
        step("audit_report", audit_id="audit-1")
        self.at_stage("empty")
        step("freeze_audit", plan=project.make_audit_plan())
        self.assertEqual(self.compare("freeze_audit", plan=project.make_audit_plan(seed=8)).code,
                         UNFINISHED)
        [conflict] = self.done("status")["conflicts"]
        step("reconcile", **conflict, evidence_digest=sha("ruling"), reconciled_by="owner-1")
        self.assertEqual(set(seen), set(review.OPERATIONS))

    def test_first_run_of_every_operation_that_can_write_saves_nothing(self) -> None:
        """The first run ends at the second question for the policy, right before a record.

        The second run saves. Before each of its records one more run only looks for escalations.
        """
        runs: list[str] = []
        saves: list[int] = []
        seen: dict[str, tuple[int, list[int]]] = {}
        real_run, real_append = self.run_command, retro_journal.Journal.append

        class Counted(review.Review):
            def __init__(self, *arguments: Any, **options: Any) -> None:
                runs.append("run")
                super().__init__(*arguments, **options)

        def append(journal: Any, *arguments: Any, **options: Any) -> Json:
            saves.append(len(runs))
            return real_append(journal, *arguments, **options)

        def run_command(operation: str, *arguments: Any, **options: Any) -> Answer:
            runs.clear()
            saves.clear()
            answer = real_run(operation, *arguments, **options)
            seen.setdefault(operation, (len(runs), list(saves)))
            return answer

        self.run_command = run_command
        with mock.patch.object(review, "Review", Counted), \
                mock.patch.object(retro_journal.Journal, "append", append):
            self.test_every_operation_is_the_direct_call()
        two = {"reserve_trial", "conclude"}  # These save two records here.
        self.assertEqual(seen, {
            name: (1, []) if not kinds else (4, [3, 4]) if name in two else (3, [3])
            for name, kinds in review.OPERATIONS.items()})

    def test_refusals_are_the_direct_ones_and_name_their_exit_code(self) -> None:
        self.at_stage("taken")
        for code, status, reason, operation, parts in (
                (UNFINISHED, "refused", "input_missing", "conclude",
                 self.key("finding-1", revision=2)),
                (UNFINISHED, "refused", "seal_missing", "disclose",
                 {**self.key(), "draft": project.DRAFT}),
                (UNFINISHED, "refused", "stale_revision", "intake",
                 {**self.kept["intake"], "input_revision": 3}),
                (UNFINISHED, "inconclusive", "coverage_unavailable", "intake",
                 {**self.kept["intake"], "input_revision": 2,
                  "sources": project.make_sources(coverage={"kind": "other"})}),
                (INVALID, "invalid", "input_invalid", "seal", {**self.key(), "seal": {}}),
                (INVALID, "invalid", "input_invalid", "conclude", self.key()),
                (INVALID, "invalid", "input_invalid", "status_with_a_part", {})):
            with self.subTest(reason=reason, operation=operation):
                if operation == "status_with_a_part":
                    operation, parts = "conclude", {**self.key("finding-1"), "remark": "x"}
                answer = self.compare(operation, **parts)
                self.assertEqual(answer.summary(), (code, status, [reason]))
                self.assertEqual(len(self.records()), 2)

    def test_other_content_of_a_saved_key_is_a_recorded_conflict(self) -> None:
        self.at_stage("sealed")
        other = {**self.kept["seal"], "objection": "The workload was smaller."}
        answer = self.compare("seal", **self.key(), seal=other)
        self.assertEqual(answer.summary(), (UNFINISHED, "conflict", ["seal_exists"]))
        self.assertEqual(len(self.records("conflict")), 1)

    def test_repeated_call_saves_nothing(self) -> None:
        self.at_stage("taken")
        answer = self.silent_command("intake", **self.kept["intake"])
        self.assertEqual(answer.summary(), (FINISHED, "unchanged", []))

    def test_settled_trial_stays_undecided_without_a_verifier(self) -> None:
        self.at_stage("started")
        parts = self.settlement_parts(self.kept["trial"])
        self.assertEqual(self.run_command("settle_trial", **parts).code, FINISHED)
        answer = self.run_command("conclude", **self.key("finding-1"))
        self.assertEqual(answer.code, FINISHED)
        self.assertEqual(answer.record["result"]["decision"]["status"], "missing_data")
        [saved] = self.records("trial_recomputation")
        self.assertEqual(saved["body"]["result"]["verdict"], "undecided")
        self.assertEqual(self.conclusion_with_a_verifier(), "conditional_success")

    def conclusion_with_a_verifier(self) -> str:
        """The same fixture is confirmed as soon as a caller has a verifier."""
        self.at_stage("settled")
        return self.conclude()["decision"]["status"]

    def test_stated_loss_is_only_a_warning(self) -> None:
        self.at_stage("started")
        harmed = project.series.with_harm(project.make_request(), {"arm-c": (1, 2)})
        parts = self.settlement_parts(self.kept["trial"], request=harmed)
        settled = self.run_command("settle_trial", **parts)
        concluded = self.run_command("conclude", **self.key("finding-1"))
        for answer in (settled, concluded):
            self.assertEqual((answer.code, answer.lines[0]["reason"]),
                             (ESCALATED, "candidate_loss_stated"))
        self.assertEqual(concluded.record["result"]["decision"]["status"], "missing_data")


class PolicyTests(CommandCase):
    def test_without_an_enabled_policy_nothing_is_written(self) -> None:
        self.at_stage("cohort")
        parts = self.critical()
        for changes, reason in (
                ({"enabled": False}, "policy_disabled"),
                ({"retention": {"confirmed": False, "evidence_digest": None}},
                 "retention_unconfirmed")):
            with self.subTest(reason):
                self.policy = project.make_policy(self.base, **changes)
                answer = self.silent_command("intake", **parts)
                self.assertEqual(answer.summary(), (UNFINISHED, "refused", [reason]))
                self.assertEqual(self.silent_command("status").code, FINISHED)

    def test_absent_policy_is_a_refusal_and_an_unusable_one_is_invalid(self) -> None:
        self.at_stage("cohort")
        arguments = self.arguments("record_cohort", {"cohort": project.make_cohort(revision=2)})
        before = project.read_tree(self.base)
        self.assertEqual(self.start(arguments).summary(), (UNFINISHED, "refused", ["policy_missing"]))

        def link(path: Path) -> None:
            path.symlink_to(self.write("target.json", self.policy))

        text = json.dumps(self.policy).encode()
        for name, make, reason in (
                ("not private", lambda path: (path.write_bytes(text), path.chmod(0o640)),
                 "policy_unavailable"),
                ("link", link, "policy_unavailable"),
                ("directory", lambda path: path.mkdir(), "policy_unavailable"),
                ("no JSON", lambda path: self.write(path.name, b"{"), "policy_invalid"),
                ("repeated key", lambda path: self.write(
                    path.name, text[:-1] + b', "enabled": true}'), "policy_invalid"),
                ("other record", lambda path: self.write(path.name, {"enabled": True}),
                 "policy_invalid")):
            with self.subTest(name):
                make(self.policy_file)
                answer = self.start(arguments)
                self.assertEqual(answer.summary(), (INVALID, "inconclusive", [reason]))
                self.assertEqual(project.read_tree(self.base), before)
                shutil.rmtree(self.policy_file) if name == "directory" \
                    else self.policy_file.unlink()

    def test_policy_that_changes_before_the_record_saves_nothing(self) -> None:
        self.at_stage("cohort")
        for changes, code, reason in (({"enabled": False}, UNFINISHED, "policy_disabled"),
                                      ({"revision": 2}, UNFINISHED, "policy_changed"),
                                      ({"enabled": "no"}, INVALID, "policy_invalid")):
            with self.subTest(reason):
                self.policy = project.make_policy(self.base)
                other = {**self.policy, **changes}
                before, real = project.read_tree(self.base), review.Call.commit

                def late(call: Any, *steps: Any) -> None:
                    if not list(self.private.glob("policy.seen")):
                        self.write("policy.seen", b"")  # The first run ends before its record.
                    else:
                        self.write("policy.json", other)
                    real(call, *steps)

                with mock.patch.object(review.Call, "commit", late):
                    answer = self.run_command("intake", **self.intake_parts())
                (self.private / "policy.seen").unlink()
                self.assertEqual((answer.code, answer.record["reasons"]), (code, [reason]))
                self.assertEqual(project.read_tree(self.base), before)

    def test_policy_removed_before_the_second_run_is_a_known_refusal(self) -> None:
        self.at_stage("cohort")
        with EscalationTests.rival(self, self.policy_file.unlink):
            answer = self.silent_command("intake", **self.intake_parts())
        self.assertEqual(answer.summary(), (UNFINISHED, "refused", ["policy_missing"]))
        self.assertEqual(answer.record["head"], NOT_READ)

    def test_policy_withdrawn_between_two_records_leaves_an_unknown_effect(self) -> None:
        self.at_stage("proposed")
        real, off = retro_journal.Journal.append, project.make_policy(self.base, enabled=False)

        def append(journal: Any, *arguments: Any, **options: Any) -> Json:
            answer = real(journal, *arguments, **options)
            self.write("policy.json", off)
            return answer

        with mock.patch.object(retro_journal.Journal, "append", append):
            answer = self.run_command("reserve_trial", **self.trial_parts())
        self.assertEqual(answer.summary(), (UNKNOWN_EFFECT, "refused", ["policy_disabled"]))
        self.assertEqual((len(self.records("trial_budget")), self.records("trial_reservation")),
                         (1, []))
        self.assertEqual(answer.record["head"]["value"], self.head())
        self.assertEqual(self.run_command("reserve_trial", **self.trial_parts()).code, FINISHED)


class EscalationTests(CommandCase):
    def escalation(self, answer: Answer, reason: str = "critical_risk") -> None:
        """Require one escalation as the first line and on the error stream."""
        self.assertEqual(answer.lines[0]["reason"], reason)
        self.assertEqual(answer.lines[0], answer.record["escalations"][0])
        self.assertIn(reason, answer.note)
        self.assertLess(len(answer.note), 200)

    def test_escalation_is_shown_before_anything_is_saved(self) -> None:
        self.at_stage("cohort")
        output, note, shown = io.BytesIO(), io.StringIO(), []
        real = retro_journal.Journal.append

        def append(journal: Any, *arguments: Any, **options: Any) -> Json:
            shown.append((output.getvalue(), note.getvalue()))
            return real(journal, *arguments, **options)

        self.write("policy.json", self.policy)
        arguments = self.arguments("intake", self.critical())
        with mock.patch.object(retro_journal.Journal, "append", append):
            code = command.main(arguments, output, note, lambda: project.later(100))
        self.assertEqual(code, ESCALATED)
        [(printed, warned)] = shown
        [line] = printed.splitlines()
        self.assertEqual(json.loads(line)["reason"], "critical_risk")
        self.assertIn("critical_risk", warned)
        self.assertEqual(note.getvalue(), warned)
        self.assertEqual(len(output.getvalue().splitlines()), 2)

    def test_unwritable_journal_keeps_the_warning_and_opens_no_connection(self) -> None:
        def refuse(*arguments: Any, **options: Any) -> None:
            raise AssertionError("a connection was opened")

        self.at_stage("cohort")
        journal, moved = self.base / "journal", self.base / "elsewhere"

        def full(*arguments: Any, **options: Any) -> None:
            raise OSError("no space left")

        def cases() -> Any:
            journal.rename(moved)
            yield "absent", mock.patch.object(socket, "socket", refuse)
            journal.symlink_to(moved)
            yield "link", mock.patch.object(socket, "socket", refuse)
            journal.unlink()
            moved.rename(journal)
            yield "full", mock.patch.object(retro_journal, "open_publication_file", full)

        for name, patch in cases():
            with self.subTest(name), patch, \
                    mock.patch.object(socket, "socket", refuse), \
                    mock.patch.object(socket, "create_connection", refuse):
                answer = self.silent_command("intake", **self.critical())
                self.assertEqual((answer.code, answer.record["status"]),
                                 (UNKNOWN_EFFECT, "inconclusive"))
                self.assertIn("journal_unavailable", answer.record["reasons"])
                self.assertEqual(answer.record["head"],
                                 {"value": None, "reason": "journal_unavailable"})
                self.escalation(answer)

    def test_escalation_that_appears_before_the_record_is_shown_too(self) -> None:
        self.at_stage("started")
        harmed = project.series.with_harm(project.make_request(), {"arm-c": (1, 2)})
        parts = self.settlement_parts(self.kept["trial"], request=harmed)
        real, settled = review.Call.commit, []

        def late(call: Any, *steps: Any) -> None:
            if not settled:  # Another caller settles the trial after the first run.
                settled.append(True)
                self.done("settle_trial", now=project.later(self.minute), **parts)
            real(call, *steps)

        with mock.patch.object(review.Call, "commit", late):
            answer = self.run_command("conclude", **self.key("finding-1"))
        self.assertEqual((answer.code, len(answer.lines)), (ESCALATED, 2))
        self.escalation(answer, "candidate_loss_stated")

    def test_refusal_after_a_record_of_another_caller_is_an_unknown_effect(self) -> None:
        self.at_stage("cohort")
        real, noticed = review.Call.commit, []

        def late(call: Any, *steps: Any) -> None:
            if not noticed:
                noticed.append(True)
                self.done("route", now=project.later(self.minute), notices=[project.make_notice()])
            real(call, *steps)

        with mock.patch.object(review.Call, "commit", late):
            answer = self.run_command("intake", head=self.head(), **self.intake_parts())
        self.assertEqual(answer.summary(), (UNKNOWN_EFFECT, "refused", ["stale_head"]))
        self.assertEqual(self.records("review_input"), [])

    def rival(self, act: Callable[[], Any]) -> Any:
        """Let another caller act after the first run and before the run that saves."""
        real, acted = review.Call.commit, []

        def commit(call: Any, *steps: Any) -> None:
            if not acted:
                acted.append(True)
                act()
            real(call, *steps)

        return mock.patch.object(review.Call, "commit", commit)

    def watched(self, output: io.BytesIO, saved: list[tuple[str, list[str]]],
                before: Callable[[str], None] = lambda kind: None) -> Any:
        """Keep the kind of each saved record with the lines that were printed before it."""
        real = retro_journal.Journal.append

        def append(journal: Any, kind: str, *arguments: Any, **options: Any) -> Json:
            shown = [json.loads(line).get("reason") for line in output.getvalue().splitlines()]
            before(kind)
            answer = real(journal, kind, *arguments, **options)
            if answer["status"] == "appended":
                saved.append((kind, shown))
            return answer

        return mock.patch.object(retro_journal.Journal, "append", append)

    def harmful(self) -> Json:
        """Return the settlement of the started trial with a loss of the candidate."""
        self.at_stage("started")
        self.write("policy.json", self.policy)
        return self.settlement_parts(self.kept["trial"], request=project.series.with_harm(
            project.make_request(), {"arm-c": (1, 2)}))

    def test_loss_that_a_rival_brings_is_printed_before_the_record(self) -> None:
        loss = "candidate_loss_stated"
        for moment in ("between the runs", "right before the record"):
            with self.subTest(moment):
                parts, output, saved, settled = self.harmful(), io.BytesIO(), [], []

                def settle(*arguments: Any) -> None:
                    if not settled:
                        settled.append(True)
                        self.done("settle_trial", now=project.later(100), **parts)

                arguments = self.arguments("conclude", self.key("finding-1"))
                hooks = (self.rival(settle), self.watched(output, saved)) \
                    if moment == "between the runs" else (self.watched(output, saved, settle),)
                for hook in hooks:
                    hook.start()
                try:
                    code = command.main(arguments, output, io.StringIO(),
                                        lambda: project.later(100))
                finally:
                    for hook in reversed(hooks):
                        hook.stop()
                self.assertEqual(code, ESCALATED)
                own = [(kind, shown) for kind, shown in saved if kind != "trial_settlement"]
                self.assertEqual(own, [("trial_recomputation", [loss]),
                                       ("review_decision", [loss])])
                self.assertEqual(len(output.getvalue().splitlines()), 2)

    def test_no_record_follows_a_late_loss_that_cannot_be_printed(self) -> None:
        parts, note = self.harmful(), io.StringIO()
        arguments = self.arguments("conclude", self.key("finding-1"))
        with self.rival(lambda: self.done("settle_trial", now=project.later(100), **parts)):
            code = command.main(arguments, OutputTests.broken(self, 0), note,
                                lambda: project.later(100))
        self.assertEqual((code, self.records("trial_recomputation"),
                          self.records("review_decision")), (UNKNOWN_EFFECT, [], []))
        self.assertIn("candidate_loss_stated", note.getvalue())
        self.assertIn("output_failed", note.getvalue())

    def test_new_route_is_printed_before_the_record(self) -> None:
        other = project.make_policy(
            self.base, revision=2, escalation={"owner": "owner-2", "route": "desk-9"})
        for allowed, code, count in ((9, ESCALATED, 1), (1, UNKNOWN_EFFECT, 0)):
            with self.subTest(allowed=allowed):
                self.at_stage("cohort")
                self.write("policy.json", self.policy)
                arguments, note = self.arguments("intake", self.critical()), io.StringIO()
                with self.rival(lambda: self.write("policy.json", other)):
                    self.assertEqual(command.main(arguments, OutputTests.broken(self, allowed),
                                                  note, lambda: project.later(100)), code)
                self.assertEqual(len(self.records("review_input")), count)
                self.assertEqual(note.getvalue().count("critical_risk"), 2)

    def test_second_record_waits_for_an_escalation_too(self) -> None:
        """The first record stays, and the second one is not saved under another policy."""
        for allowed, lines in ((9, 3), (1, 1)):
            with self.subTest(allowed=allowed):
                self.done_harm()
                other = copy.deepcopy(self.policy)
                other["revision"], other["escalation"]["route"] = 2, "desk-9"
                arguments, note = self.arguments("conclude", self.key("finding-1")), io.StringIO()
                real, written = retro_journal.Journal.append, []

                def append(journal: Any, *given: Any, **options: Any) -> Json:
                    answer = real(journal, *given, **options)
                    self.write("policy.json", other)
                    return answer

                class Output(type(OutputTests.broken(self, allowed))):
                    def write(self, data: Any) -> int:
                        size = super().write(data)
                        written.append(bytes(data))
                        return size

                with mock.patch.object(retro_journal.Journal, "append", append):
                    code = command.main(arguments, Output(), note, lambda: project.later(200))
                self.assertEqual((code, len(self.records("trial_recomputation")),
                                  self.records("review_decision")), (UNKNOWN_EFFECT, 1, []))
                self.assertEqual((len(written), note.getvalue().count("candidate_loss_stated")),
                                 (lines, 2))

    def done_harm(self) -> None:
        self.done("settle_trial", **self.harmful())

    def at_question(self, number: int, act: Callable[[], Any]) -> Any:
        """Act when the command reads the policy file for the given time.

        The first run reads it once. The run that saves reads it at its start and then before each
        record, so the third reading comes before the first record and the fourth before the second.
        The look for escalations uses the policy of the reading before it.
        """
        real, asked = command._read_policy, []

        def read(path: str) -> Any:
            asked.append(path)
            if len(asked) == number:
                act()
            return real(path)

        return mock.patch.object(command, "_read_policy", read)

    def failing(self, source: Any, name: str) -> tuple[Callable[[str], None], Any]:
        """Return a switch and a patch. After the switch the next reading gives this status."""
        real, waiting = getattr(source, name), []

        def read(*arguments: Any, **options: Any) -> Any:
            return {"status": waiting.pop()} if waiting else real(*arguments, **options)

        return waiting.append, mock.patch.object(source, name, read)

    def test_no_record_follows_a_look_that_ended_early(self) -> None:
        """The first or the second record of a call waits, whatever ends the look before it."""
        policy_file, key = self.policy_file, self.key("finding-1")

        def now() -> str:
            return project.later(self.minute)

        def changed(**changes: Any) -> Callable[[], Any]:
            return lambda: self.write("policy.json", {**self.policy, **changes})

        def refuse_file() -> None:
            policy_file.unlink()
            policy_file.symlink_to(self.private / "input.json")

        def decide(status: str, **changes: Any) -> None:
            answer = self.plain.conclude(now=now(), **key, **changes)
            self.assertEqual(answer["status"], status)

        def decide_twice() -> None:
            decide("done", cause="reproduced")
            decide("conflict")

        lose_journal, journal = self.failing(retro_journal.Journal, "records")
        lose_registry, registry = self.failing(retro_events.Registry, "snapshot")
        for status, reason, first, second, act in (
                ("inconclusive", "journal_unavailable", 3, 3,
                 lambda: lose_journal("journal_unavailable")),
                ("inconclusive", "journal_damaged", 3, 3,
                 lambda: lose_journal("journal_damaged")),
                ("inconclusive", "registry_damaged", 1, 3,
                 lambda: lose_registry("registry_damaged")),
                ("refused", "policy_missing", 1, 3, policy_file.unlink),
                ("refused", "policy_disabled", 1, 3, changed(enabled=False)),
                ("inconclusive", "policy_invalid", 2, 3, changed(kind="other")),
                ("inconclusive", "policy_unavailable", 2, 3, refuse_file),
                ("inconclusive", "policy_changed", 1, 3, changed(revision=2)),
                ("refused", "stale_head", 3, 3, lambda: self.done(
                    "route", now=now(), notices=[project.make_notice()])),
                ("refused", "key_conflicted", 3, 3, decide_twice),
                ("unchanged", None, 0, 0, lambda: decide("done"))):
            for number, code in ((3, first), (4, second)):
                with self.subTest(reason=reason, number=number):
                    self.at_stage("settled")
                    self.policy = project.make_policy(self.base)
                    policy_file.unlink(missing_ok=True)
                    head, output, saved = self.head(), io.BytesIO(), []
                    self.write("policy.json", self.policy)
                    with journal, registry, self.at_question(number, act), \
                            self.watched(output, saved):
                        answer = self.start(self.arguments("conclude", key, head))
                    self.assertEqual(answer.summary(),
                                     (code, status, [] if reason is None else [reason]))
                    if reason not in (None, "key_conflicted"):  # Nobody else has decided.
                        self.assertEqual((len(self.records("trial_recomputation")),
                                          self.records("review_decision")), (number - 3, []))
                    if reason not in ("journal_unavailable", "journal_damaged"):
                        self.assertEqual(answer.record["head"],
                                         {"value": self.head(), "reason": None})

    def test_late_loss_is_not_skipped_by_a_look_that_ended_early(self) -> None:
        loss = "candidate_loss_stated"
        scope = {"scope_id": "scope-1", "inventory": ["task-1"], "managed": False, "receipts": [],
                 "acceptance": {"state": "accepted", "evidence_digest": sha("acceptance")}}
        for operation, parts, kind, source, name, reason, code in (
                ("conclude", self.key("finding-1"), "review_decision", retro_journal.Journal,
                 "records", "journal_unavailable", UNKNOWN_EFFECT),
                ("summarize", scope, "review_summary", retro_events.Registry, "snapshot",
                 "registry_damaged", UNKNOWN_EFFECT)):
            with self.subTest(operation):
                late = self.harmful()
                if operation == "summarize":
                    self.done("conclude", **self.key("finding-1"))
                lose, source_patch = self.failing(source, name)

                def act() -> None:
                    self.done("settle_trial", now=project.later(100), **late)
                    lose(reason)

                with source_patch, self.at_question(3, act):
                    answer = self.start(self.arguments(operation, parts), project.later(100))
                self.assertEqual(answer.summary(), (code, "inconclusive", [reason]))
                self.assertEqual(self.records(kind)[1 if operation == "conclude" else 0:], [])
                again = self.run_command(operation, now=project.later(101), **parts)
                self.assertEqual((again.code, again.record["status"]), (ESCALATED, "done"))
                self.escalation(again, loss)

    def test_loss_that_only_the_run_that_saves_has_read_is_printed(self) -> None:
        """The loss comes after the first run, and the look cannot read the journal."""
        late = self.harmful()
        lose, journal = self.failing(retro_journal.Journal, "records")
        arguments = self.arguments("conclude", self.key("finding-1"))
        with journal, self.at_question(3, lambda: lose("journal_unavailable")), \
                self.at_question(2, lambda: self.done(
                    "settle_trial", now=project.later(100), **late)):
            answer = self.start(arguments, project.later(100))
        self.assertEqual(answer.summary(), (UNKNOWN_EFFECT, "inconclusive", ["journal_unavailable"]))
        self.assertEqual([line["reason"] for line in answer.lines[:-1]], ["candidate_loss_stated"])
        self.assertEqual(self.records("review_decision"), [])

    def test_equal_call_of_another_caller_ends_as_unchanged(self) -> None:
        for moment in ("before the look", "right before the record"):
            with self.subTest(moment):
                self.at_stage("cohort")
                self.write("policy.json", self.policy)
                parts, saved = self.intake_parts(), []

                def act(*arguments: Any) -> None:
                    if not saved:
                        saved.append(True)
                        self.done("intake", now=project.later(self.minute), **parts)

                patch = self.at_question(3, act) if moment == "before the look" \
                    else self.watched(io.BytesIO(), [], act)
                with patch:
                    answer = self.start(self.arguments("intake", parts, self.head()))
                self.assertEqual(answer.summary(), (FINISHED, "unchanged", []))
                self.assertEqual(answer.record["result"], self.plain.intake(
                    now=project.later(self.minute), **parts)["result"])
                self.assertEqual(len(self.records("review_input")), 1)

    def test_conflict_that_another_caller_has_saved_stays_the_answer(self) -> None:
        self.at_stage("empty")
        self.write("policy.json", self.policy)
        cohort, now = project.make_cohort(), project.later(self.minute)

        def act() -> None:
            self.done("record_cohort", now=now, cohort=project.make_cohort(stop_rule="Stop."))
            self.assertEqual(self.do("record_cohort", now=now, cohort=cohort)["status"], "conflict")

        with self.at_question(3, act):
            answer = self.start(self.arguments("record_cohort", {"cohort": cohort}))
        self.assertEqual(answer.summary(), (UNFINISHED, "conflict", ["record_conflict"]))
        self.assertEqual((len(self.records("review_cohort")), len(self.records("conflict"))),
                         (1, 1))

    def test_policy_that_disappears_after_a_record_was_permitted_is_an_unknown_effect(self) -> None:
        """The operation reads again after another record, and then finds no policy."""
        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        routed = []

        def act(kind: str) -> None:
            if not routed:
                routed.append(True)
                self.done("route", now=project.later(self.minute), notices=[project.make_notice()])
                self.policy_file.unlink()

        with self.watched(io.BytesIO(), [], act):
            answer = self.start(self.arguments("intake", self.intake_parts()))
        self.assertEqual(answer.summary(), (UNKNOWN_EFFECT, "refused", ["policy_missing"]))
        self.assertEqual(self.records("review_input"), [])

    def test_look_and_record_use_one_reading_of_the_policy(self) -> None:
        other = project.make_policy(
            self.base, revision=2, escalation={"owner": "owner-2", "route": "desk-9"})
        plain = self.policy
        for given, summary, routes in (
                ((plain, plain, plain, other), (ESCALATED, "done", []), ["desk-1"]),
                ((plain, plain, other, plain), (UNFINISHED, "inconclusive", ["policy_changed"]),
                 ["desk-1", "desk-9"])):
            with self.subTest(summary=summary):
                self.at_stage("cohort")
                arguments, left = self.arguments("intake", self.critical()), list(given)
                with mock.patch.object(command, "_read_policy", lambda path: left.pop(0)):
                    answer = self.start(arguments)
                self.assertEqual((answer.summary(), len(left)), (summary, 1))
                self.assertEqual([line["route"] for line in answer.lines[:-1]], routes)
                self.assertEqual(len(self.records("review_input")), summary[0] == ESCALATED)

    def test_escalation_of_the_run_that_saves_is_a_line_too(self) -> None:
        """The registry fails only for this run, which then names another reason."""
        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        failed = []
        with self.at_question(2, lambda: failed.append(True)), mock.patch.object(
                retro_events.Registry, "snapshot", self.fail_after(failed)):
            answer = self.start(self.arguments("intake", self.critical()))
        self.assertEqual((answer.code, answer.record["status"]), (UNFINISHED, "inconclusive"))
        self.assertEqual([line["reason"] for line in answer.lines[:-1]],
                         ["critical_risk", "critical_before_closure"])
        self.assertEqual(answer.lines[1:-1], answer.record["escalations"])
        self.assertEqual(self.records("review_input"), [])

    def fail_after(self, failed: list[bool]) -> Callable[[Any], Json]:
        real = retro_events.Registry.snapshot
        return lambda registry: {"status": "registry_damaged"} if failed else real(registry)

    def test_line_that_was_not_printed_does_not_count_as_shown(self) -> None:
        output, note = io.BytesIO(), io.StringIO()
        warnings = command._Warnings(output, note)
        row = {"reason": "critical_risk"}
        with mock.patch.object(warnings, "stdout", OutputTests.broken(self, 0)), \
                self.assertRaises(command.OutputFailed):
            warnings.show([row])
        warnings.show([row])
        warnings.show([row])
        self.assertEqual(output.getvalue(), canonical_bytes(row) + b"\n")

    def test_reading_operation_names_a_lost_journal_as_a_gap(self) -> None:
        """It cannot have written, so its effect is known."""
        self.at_stage("cohort")
        (self.base / "journal").rename(self.base / "elsewhere")
        for operation in ("status", "scan", "export_trials"):
            with self.subTest(operation):
                answer = self.silent_command(operation)
                self.assertEqual((answer.code, answer.record["reasons"]),
                                 (UNFINISHED, ["journal_unavailable"]))

    def test_exit_code_of_every_pair_with_an_escalation(self) -> None:
        """Only a finished operation ends with the code of an escalation."""
        self.at_stage("cohort")
        done = self.run_command("intake", **self.critical())
        again = self.silent_command("intake", **self.critical())
        self.assertEqual([done.summary(), again.summary()],
                         [(ESCALATED, "done", []), (ESCALATED, "unchanged", [])])
        refused = self.silent_command("intake", **self.critical(input_revision=3))
        self.assertEqual(refused.summary(), (UNFINISHED, "refused", ["stale_revision"]))
        malformed = self.silent_command("intake", **self.critical(draft_digest="x"))
        self.assertEqual(malformed.summary(), (INVALID, "invalid", ["input_invalid"]))
        stale = self.silent_command("intake", head=sha("other"), **self.critical(input_revision=2))
        self.assertEqual(stale.summary(), (UNFINISHED, "refused", ["stale_head"]))
        conflict = self.run_command("intake", **self.intake_parts(
            project.observation(value="7", critical="yes")))
        self.assertEqual(conflict.summary(), (UNFINISHED, "conflict", ["record_conflict"]))
        for answer in (done, again, refused, malformed, stale, conflict):
            self.escalation(answer)

    def test_every_escalation_has_its_own_line_and_none_is_repeated(self) -> None:
        self.at_stage("empty")
        answer = self.run_command("route", notices=[
            project.make_notice(name, critical="yes", finding_id=name) for name in ("a", "b")])
        self.assertEqual((answer.code, len(answer.lines), answer.note.count("\n")),
                         (ESCALATED, 3, 2))
        self.assertEqual(answer.lines[:2], answer.record["escalations"])

    def test_disabled_review_still_shows_a_loss_without_a_decision(self) -> None:
        self.at_stage("started")
        harmed = project.series.with_harm(project.make_request(), {"arm-c": (1, 2)})
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], request=harmed))
        self.policy["enabled"] = False
        answer = self.silent_command("status")
        self.assertEqual(answer.code, ESCALATED)
        self.escalation(answer, "candidate_loss_stated")

    def test_escalation_of_a_part_beside_a_reserved_name_is_kept(self) -> None:
        self.at_stage("cohort")
        for name, value in (("now", project.later(5)), ("expected_head", project.later(5)),
                            ("expected_head", self.head()), ("self", project.later(5))):
            with self.subTest(name, value=value):
                before = project.read_tree(self.base)
                self.write("policy.json", self.policy)
                self.write("input.json", {**self.critical(), name: value})
                arguments = ["intake", "--policy", str(self.policy_file),
                             "--input", str(self.private / "input.json")]
                answer = self.start(arguments)
                self.assertEqual(answer.summary(), (INVALID, "invalid", ["input_invalid"]))
                self.assertEqual(project.read_tree(self.base), before)
                self.escalation(answer)


class ArgumentTests(CommandCase):
    def test_invalid_arguments_are_refused_before_a_file_is_opened(self) -> None:
        self.write("policy.json", self.policy)
        valid = self.arguments("conclude", self.key("finding-1"))
        policy, given = valid[1:3], valid[3:5]
        cases = {
            "nothing": [], "no operation": policy, "unknown operation": ["publish", *policy],
            "name of the module": ["record_cohort", *policy, *given],
            "shortened operation": ["conclud", *policy, *given],
            "missing policy": ["conclude", *given], "missing input": ["conclude", *policy],
            "input without parts": ["status", *policy, *given],
            "missing value": [*valid, "--expected-head"], "unknown option": [*valid, "--force"],
            "shortened option": ["conclude", "--pol", policy[1], *given],
            "extra word": [*valid, "again"], "empty policy": ["status", "--policy", ""],
            "null in a path": ["status", "--policy", "a\0b"],
            "repeated policy": [*valid, *policy], "repeated input": [*valid, *given],
            "repeated head": [*valid, "--expected-head", "empty", "--expected-head", "empty"]}
        cases |= {f"head {head!r}": [*valid, "--expected-head", head]
                  for head in ("", "null", "None", "a" * 63, "A" * 64, "a" * 64 + "\n")}
        opened = AssertionError("a file was opened")
        for name, arguments in cases.items():
            with self.subTest(name), mock.patch.object(os, "open", side_effect=opened):
                answer = self.start(arguments)
                self.assertEqual(answer.code, INVALID)
                self.assertEqual(answer.lines, [{
                    "status": "invalid", "reasons": ["arguments_invalid"], "result": None,
                    "escalations": [], "head": NOT_READ}])

    def test_expected_head_is_compared(self) -> None:
        parts = {"cohort": project.make_cohort()}
        stale = self.silent_command("record_cohort", head=sha("other"), **parts)
        self.assertEqual(stale.summary(), (UNFINISHED, "refused", ["stale_head"]))
        first = self.run_command("record_cohort", head="empty", **parts)
        self.assertEqual((first.code, first.record["head"]),
                         (FINISHED, {"value": self.head(), "reason": None}))
        # An equal repeat follows only its own record.
        self.assertEqual(self.silent_command("record_cohort", head="empty", **parts).code, FINISHED)
        other = {"cohort": project.make_cohort(revision=2)}
        for head, code in (("empty", UNFINISHED), (self.head(), FINISHED)):
            self.assertEqual(self.run_command("record_cohort", head=head, **other).code, code)

    def test_operations_that_do_not_compare_the_head(self) -> None:
        self.at_stage("settled")
        self.done("freeze_audit", now=project.later(9), plan=project.make_audit_plan())
        self.conclude()
        row = project.foreign_row("a", spent=1)
        self.done("import_trials", rows=[row], origin="register-a")
        self.done("route", notices=[project.make_notice()])
        for operation, parts in (
                ("scan", {}), ("status", {}), ("export_trials", {}),
                ("audit_report", {"audit_id": "audit-1"}),
                ("decision", {"event_id": project.event_name()}),
                ("route", {"notices": [project.make_notice()]}),
                ("import_trials", {"rows": [row], "origin": "register-a"})):
            with self.subTest(operation):
                self.assertEqual(self.silent_command(operation, head=sha("other"), **parts).code,
                                 FINISHED)
        for operation, parts in (
                ("route", {"notices": [project.make_notice("notice-2")]}),
                ("import_trials", {"rows": [project.foreign_row("b")], "origin": "register-a"})):
            with self.subTest(operation, is_new=True):
                answer = self.silent_command(operation, head=sha("other"), **parts)
                self.assertEqual(answer.record["reasons"], ["stale_head"])


class InputTests(CommandCase):
    def test_unsafe_input_files_are_refused(self) -> None:
        self.at_stage("empty")
        self.write("policy.json", self.policy)
        text = json.dumps({"cohort": project.make_cohort()}).encode()
        path, arguments = self.private / "input.json", None

        def link(kind: Callable[..., None]) -> None:
            kind(self.write("target.json", text), path)

        for name, make in (
                ("absent", lambda: None),
                ("not private", lambda: (path.write_bytes(text), path.chmod(0o604))),
                ("link", lambda: link(os.symlink)),
                ("pipe", lambda: os.mkfifo(path, 0o600)),
                ("oversized", lambda: self.write(path.name, text.ljust(INPUT_LIMIT + 1)))):
            with self.subTest(name):
                make()
                arguments = ["record-cohort", "--policy", str(self.policy_file),
                             "--input", str(path)]
                answer = self.start(arguments)
                self.assertEqual(answer.summary(), (INVALID, "invalid", ["input_unavailable"]))
                self.assertEqual((answer.record["head"], self.records()), (NOT_READ, []))
                path.unlink(missing_ok=True)
        self.write(path.name, text.ljust(INPUT_LIMIT))
        self.assertEqual(self.start(arguments).code, FINISHED)

    def test_input_that_is_not_one_strict_object_is_refused(self) -> None:
        self.at_stage("sealed")
        self.write("policy.json", self.policy)
        path = self.private / "input.json"
        key = json.dumps(self.key())[:-1]
        for text in ("", "[]", "null", "7", "{", "{} {}", '{"cohort": 1, "cohort": 1}',
                     '{"cohort": {"a": 1, "a": 2}}', '{"cohort": 1.5}', '{"cohort": NaN}',
                     "[" * 100_000, "\xff", f'{key}, "draft": "\\ud800"}}'):
            with self.subTest(text[:40]):
                self.write(path.name, text.encode("latin-1"))
                answer = self.start(["disclose", "--policy", str(self.policy_file),
                                     "--input", str(path)])
                self.assertEqual(answer.summary(), (INVALID, "invalid", ["input_invalid"]))
                self.assertEqual(len(self.records()), 3)

    def test_file_in_a_log_store_is_not_read(self) -> None:
        self.at_stage("empty")
        self.write("policy.json", self.policy)
        store = self.private / "store"
        (store / "runs").mkdir(parents=True)
        path = store / "runs/input.json"
        path.write_text(json.dumps({"cohort": project.make_cohort()}))
        path.chmod(0o600)
        with mock.patch.dict(os.environ, {"ORCHESTRAIL_LOG_ROOT": str(store)}):
            answer = self.start(["record-cohort", "--policy", str(self.policy_file),
                                 "--input", str(path)])
        self.assertEqual(answer.summary(), (INVALID, "invalid", ["input_unavailable"]))

    def test_draft_is_its_exact_text(self) -> None:
        self.at_stage("sealed")
        for draft in (project.DRAFT[:-1], project.DRAFT + b" ", 7, ["x"]):
            with self.subTest(draft):
                self.assertNotEqual(self.silent_command(
                    "disclose", **self.key(), draft=draft).code, FINISHED)


class OutputTests(CommandCase):
    def broken(self, allowed: int) -> io.RawIOBase:
        """Return an output that fails after a number of writes."""
        class Broken(io.RawIOBase):
            written = 0

            def write(self, data: Any) -> int:
                if self.written >= allowed:
                    raise BrokenPipeError("closed")
                self.written += 1
                return len(data)

        return Broken()

    def test_nothing_is_saved_if_the_escalation_cannot_be_printed(self) -> None:
        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        arguments, note = self.arguments("intake", self.critical()), io.StringIO()
        code = command.main(arguments, self.broken(0), note, lambda: project.later(100))
        self.assertEqual((code, self.records("review_input")), (UNKNOWN_EFFECT, []))
        self.assertIn("critical_risk", note.getvalue())
        self.assertIn("output_failed", note.getvalue())

    def test_lost_answer_is_an_unknown_effect_and_can_be_repeated(self) -> None:
        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        head, note = self.head(), io.StringIO()
        arguments = self.arguments("intake", self.critical(), head)
        code = command.main(arguments, self.broken(1), note, lambda: project.later(100))
        self.assertEqual((code, len(self.records("review_input"))), (UNKNOWN_EFFECT, 1))
        self.assertIn("output_failed", note.getvalue())
        self.assertEqual(self.start(arguments, project.later(101)).summary(),
                         (ESCALATED, "unchanged", []))

    def test_output_that_takes_a_few_bytes_at_a_time_is_completed(self) -> None:
        class Slow(io.RawIOBase):
            taken = b""

            def write(self, data: Any) -> int:
                self.taken += bytes(data[:7])
                return min(len(data), 7)

        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        output = Slow()
        code = command.main(self.arguments("status", {}), output, io.StringIO(),
                            lambda: project.later(100))
        self.assertEqual((code, json.loads(output.taken)["status"]), (FINISHED, "done"))

    def test_output_that_takes_nothing_has_failed(self) -> None:
        class Full(io.RawIOBase):
            def write(self, data: Any) -> int:
                return 0

        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        note = io.StringIO()
        code = command.main(self.arguments("status", {}), Full(), note,
                            lambda: project.later(100))
        self.assertEqual((code, note.getvalue()),
                         (UNKNOWN_EFFECT, "retro-review: output_failed\n"))

    def test_closed_error_stream_changes_no_result(self) -> None:
        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        output, note = io.BytesIO(), io.StringIO()
        note.close()
        code = command.main(self.arguments("intake", self.critical()), output, note,
                            lambda: project.later(100))
        self.assertEqual((code, len(output.getvalue().splitlines())), (ESCALATED, 2))

    def test_unexpected_failure_shows_no_text(self) -> None:
        self.at_stage("cohort")
        for error in (RuntimeError, OSError):
            with self.subTest(error.__name__), \
                    mock.patch.object(review.Call, "commit", side_effect=error("private text")):
                answer = self.run_command("intake", **self.intake_parts())
                self.assertEqual((answer.code, answer.output), (UNKNOWN_EFFECT, b""))
                self.assertIn("unexpected_failure", answer.note)
                self.assertNotIn("private", answer.note)

    def test_all_runs_of_a_call_have_one_time(self) -> None:
        self.at_stage("cohort")
        self.write("policy.json", self.policy)
        times = iter([project.later(100)])
        code = command.main(self.arguments("intake", self.critical()), io.BytesIO(),
                            io.StringIO(), lambda: next(times))
        self.assertEqual((code, self.records("review_input")[0]["recorded_at"]),
                         (ESCALATED, project.later(100)))

    def test_interrupt_shows_no_private_text(self) -> None:
        self.write("policy.json", self.policy)
        script = ("import runpy, sys\n"
                  "sys.path.insert(0, sys.argv.pop(1))\n"
                  "def stop(*arguments, **options): raise KeyboardInterrupt('private text')\n"
                  "{}\n"
                  "sys.argv = sys.argv[1:]\n"
                  "runpy.run_path(sys.argv[0], run_name='__main__')\n")
        for moment, line in (
                ("operation", "import retro_review; retro_review.Review.status = stop"),
                ("import", "def find(name, *rest): return stop() if name == 'retro_observer' "
                           "else None\nsys.meta_path.insert(0, type('F', (), {'find_spec': find}))"
                 )):
            with self.subTest(moment):
                done = subprocess.run(
                    [sys.executable, "-I", "-B", "-c", script.replace("{}", line),
                     str(SCRIPTS), str(COMMAND), "status", "--policy", str(self.policy_file)],
                    capture_output=True, timeout=60)
                self.assertEqual((done.returncode, done.stdout, done.stderr), (130, b"", b""))

    def test_program_with_a_closed_output_or_a_missing_module(self) -> None:
        self.at_stage("taken")
        self.write("policy.json", self.policy)
        arguments = [sys.executable, "-I", "-B", str(COMMAND), "status",
                     "--policy", str(self.policy_file)]
        done = subprocess.run(arguments, capture_output=True, timeout=60)
        self.assertEqual((done.returncode, done.stderr), (FINISHED, b""))
        self.assertEqual(json.loads(done.stdout)["result"]["records"], 2)
        closed = subprocess.run(["bash", "-c", '"$@" >&-', "bash", *arguments],
                                capture_output=True, timeout=60)
        self.assertEqual(closed.returncode, UNKNOWN_EFFECT)
        for stream in ("<&-", "2>&-"):
            with self.subTest(stream):
                closed = subprocess.run(["bash", "-c", f'"$@" {stream}', "bash", *arguments],
                                        capture_output=True, timeout=60)
                self.assertEqual((closed.returncode, closed.stdout), (UNKNOWN_EFFECT, b""))
        alone = shutil.copy(COMMAND, self.private / "alone.py")
        done = subprocess.run([sys.executable, "-I", "-B", alone, *arguments[4:]],
                              capture_output=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout), (UNKNOWN_EFFECT, b""))
        self.assertIn(b"module_unavailable", done.stderr)
        self.assertNotIn(b"Traceback", done.stderr)


class OperatingTests(CommandCase):
    """What the guide says about the operation holds for the command."""

    def test_lost_journal_answer_is_repeated_with_the_known_head(self) -> None:
        self.at_stage("cohort")
        head, real = self.head(), retro_journal.Journal.append

        def lose(journal: Any, *arguments: Any, **options: Any) -> Json:
            real(journal, *arguments, **options)
            return {"status": "journal_unavailable"}

        with mock.patch.object(retro_journal.Journal, "append", lose):
            lost = self.run_command("intake", head=head, **self.intake_parts())
        self.assertEqual(lost.summary(), (UNKNOWN_EFFECT, "inconclusive", ["journal_unavailable"]))
        again = self.run_command("intake", head=head, **self.intake_parts())
        self.assertEqual(again.summary(), (FINISHED, "unchanged", []))
        self.assertEqual(len(self.records("review_input")), 1)

    def test_way_on_after_an_unknown_effect_and_records_of_others(self) -> None:
        real = retro_journal.Journal.append
        for was_saved, last in ((True, "unchanged"), (False, "done")):
            with self.subTest(was_saved=was_saved):
                self.at_stage("cohort")
                head = self.head()

                def lose(journal: Any, *arguments: Any, **options: Any) -> Json:
                    if was_saved:
                        real(journal, *arguments, **options)
                    return {"status": "journal_unavailable"}

                with mock.patch.object(retro_journal.Journal, "append", lose):
                    self.assertEqual(self.run_command(
                        "intake", head=head, **self.intake_parts()).code, UNKNOWN_EFFECT)
                self.done("route", notices=[project.make_notice()])
                self.assertEqual(
                    self.run_command("intake", head=head, **self.intake_parts()).summary(),
                    (UNFINISHED, "refused", ["stale_head"]))
                head = self.run_command("status").record["head"]["value"]
                self.assertEqual(
                    self.run_command("intake", head=head, **self.intake_parts()).summary(),
                    (FINISHED, last, []))
                self.assertEqual(len(self.records("review_input")), 1)

    def test_damaged_journal(self) -> None:
        self.at_stage("cohort")
        [record] = (self.base / "journal").glob("*.json")
        record.write_bytes(record.read_bytes()[:-9])
        answer = self.silent_command("intake", **self.intake_parts())
        self.assertEqual((answer.code, answer.record["reasons"][0]),
                         (UNKNOWN_EFFECT, "journal_damaged"))
        self.assertEqual(self.silent_command("status").code, UNFINISHED)

    def test_record_has_a_limit_of_size(self) -> None:
        self.at_stage("taken")
        seal = project.make_seal(self.kept["packet_digest"])
        seal["objection"] = "x" * (1024 * 1024)
        self.assertEqual(self.silent_command("seal", **self.key(), seal=seal).summary(),
                         (INVALID, "invalid", ["input_invalid"]))

    def test_conflict_after_a_saved_recomputation(self) -> None:
        self.at_stage("settled")
        real, rivals = retro_journal.Journal.append, []

        def append(journal: Any, kind: str, *arguments: Any, **options: Any) -> Json:
            answer = real(journal, kind, *arguments, **options)
            if kind == "trial_recomputation" and not rivals:
                rivals.append(self.plain.conclude(
                    now=project.later(self.minute), **self.key("finding-1"), remedy=True))
            return answer

        with mock.patch.object(retro_journal.Journal, "append", append):
            answer = self.run_command("conclude", **self.key("finding-1"))
        self.assertEqual(answer.summary(), (UNFINISHED, "conflict", ["record_conflict"]))
        self.assertEqual(len(self.records("trial_recomputation")), 1)

    def test_known_head_finds_a_replaced_directory_and_an_empty_one_does_not(self) -> None:
        self.at_stage("cohort")
        head, parts = self.head(), self.intake_parts(cohort_digest=None)
        shutil.rmtree(self.base / "journal")
        (self.base / "journal").mkdir(mode=0o700)
        self.assertEqual(self.silent_command("intake", head=head, **parts).summary(),
                         (UNFINISHED, "refused", ["stale_head"]))
        self.assertEqual(self.run_command("intake", head="empty", **parts).code, FINISHED)

    def test_register_is_handed_over_in_order(self) -> None:
        self.at_stage("reserved")
        early = self.run_command("export_trials").record["result"]
        self.assertFalse(early["is_final"])
        self.policy["trial_budget"] = project.make_budget(revision=2, max_trials=0)
        last = self.run_command("export_trials").record["result"]
        self.assertTrue(last["is_final"])
        self.assertEqual([row["state"] for row in last["rows"]], ["reserved"])
        start = self.start_parts(self.kept["trial"])
        self.assertEqual(self.silent_command("start_trial", **start).code, UNFINISHED)
        other = self.trial_parts(task="another", role="replication")
        self.assertEqual(self.silent_command("reserve_trial", **other).code, UNFINISHED)

        self.at_stage("proposed")
        self.policy = project.make_policy(self.base)
        self.assertEqual(self.run_command("import_trials", rows=last["rows"],
                                          origin="register-a").code, FINISHED)
        self.assertEqual(self.silent_command("start_trial", **start).summary(),
                         (UNFINISHED, "refused", ["trial_not_local"]))

    def test_takeover_leaves_one_register_that_changes_a_trial(self) -> None:
        self.at_stage("reserved")
        self.run_command("start_trial", **self.start_parts(self.kept["trial"]))
        settlement = self.settlement_parts(self.kept["trial"])
        self.policy["trial_budget"] = project.make_budget(revision=2, max_trials=0)
        started = self.run_command("export_trials").record["result"]["rows"]
        self.assertEqual(self.run_command("settle_trial", **settlement).code, FINISHED)
        settled = self.run_command("export_trials").record["result"]["rows"]
        self.assertEqual(self.run_command("conclude", **self.key("finding-1")).code, FINISHED)
        for rows, conflicts in ((None, 0), (settled, 1)):
            with self.subTest(conflicts=conflicts):
                self.policy = project.make_policy(self.base)
                self.at_stage("proposed")
                self.run_command("import_trials", rows=started, origin="register-a")
                if rows is None:
                    self.assertEqual(self.run_command("settle_trial", **settlement).code, FINISHED)
                else:
                    found = self.run_command("import_trials", rows=rows, origin="register-a")
                    self.assertEqual(len(found.record["result"]["conflicted"]), conflicts)

    def test_trial_of_the_later_register_is_accepted_and_judged_in_the_old_review(self) -> None:
        """Two journals of one project stand for the old review and the later register."""
        self.at_stage("proposed")
        old, later = self.two_registers()

        def run(policy: Json, operation: str, **parts: Any) -> Answer:
            self.policy = policy
            return self.run_command(operation, **parts)

        def finished(policy: Json, operation: str, **parts: Any) -> Any:
            answer = run(policy, operation, **parts)
            self.assertEqual(answer.summary(), (FINISHED, "done", []))
            return answer.record["result"]

        def taken(state: str) -> Json:
            [row] = finished(later, "export_trials")["rows"]
            self.assertEqual(row["state"], state)
            return finished(old, "import_trials", rows=[row], origin="register-b")

        self.assertTrue(finished(old, "export_trials")["is_final"])
        trial = self.trial_parts()
        name, start = project.trial_name(trial["plan"]), self.start_parts(trial)
        finished(later, "reserve_trial", **trial)
        taken("reserved")
        finished(old, "reserve_trial", **trial)
        self.assertEqual([row["record_kind"] for row in self.records()][-2:],
                         ["trial_import", "trial_reservation"])

        accepted = project.read_tree(self.base)
        other = run(old, "reserve_trial", **{**trial, "role": "replication"})
        self.assertEqual(other.summary(), (UNFINISHED, "conflict", ["record_conflict"]))
        self.assertEqual(run(old, "conclude", **self.key("finding-1")).summary(),
                         (UNFINISHED, "refused", ["key_conflicted"]))
        project.write_tree(self.base, accepted)

        self.assertEqual(run(old, "start_trial", **start).summary(),
                         (UNFINISHED, "refused", ["trial_not_local"]))
        finished(later, "start_trial", **start)
        settlement = self.settlement_parts(trial)
        finished(later, "settle_trial", **settlement)
        found = taken("settled")
        self.assertEqual(found["conflicted"], [name])
        [copied] = [item for item in found["copies"] if item["row"]["state"] == "settled"]
        ruled = finished(old, "reconcile_trial", trial_id=name, row_digest=copied["row_digest"],
                         evidence_digest=sha("ruling"))
        self.assertEqual(finished(old, "settle_trial", **settlement)["row"], ruled["row"])

        settled = project.read_tree(self.base)
        decision = finished(old, "conclude", **self.key("finding-1"))["decision"]
        self.assertEqual((decision["status"], decision["trial_ids"]), ("missing_data", [name]))
        self.assertNotIn("trial_missing", decision["gaps"])
        project.write_tree(self.base, settled)
        self.assertEqual(self.conclude()["decision"]["status"], "conditional_success")

    def test_late_repeat_of_a_withdrawal_needs_the_expected_head(self) -> None:
        OperationTests.judged(self)
        drawn = self.done("draw_audit", audit_id="audit-1", reviewer=project.worker("auditor"))
        given = {"audit_id": "audit-1", "answer": OperationTests.audit_answer(self, drawn),
                 "confirmed_by": "owner-1"}
        withdrawal = {"audit_id": "audit-1", "withdrawn": content_id(given["answer"]),
                      "confirmed_by": "owner-1"}
        self.assertEqual(self.run_command("record_audit", **given).code, FINISHED)
        head = self.head()
        self.assertEqual(self.run_command("record_audit", head=head, **withdrawal).code, FINISHED)
        self.assertEqual(self.run_command("record_audit", **given).code, FINISHED)
        self.assertEqual(self.silent_command("record_audit", head=head, **withdrawal).summary(),
                         (UNFINISHED, "refused", ["stale_head"]))
        self.assertEqual(self.run_command("record_audit", **withdrawal).summary(),
                         (FINISHED, "done", []))
        report = self.run_command("audit_report", audit_id="audit-1").record["result"]
        self.assertEqual(len(report["withdrawn"]), 2)

    def test_manual_review_after_the_rollback_agrees_and_keeps_every_byte(self) -> None:
        self.at_stage("disclosed")
        self.assertEqual(self.run_command("conclude", **self.key("finding-1")).code, FINISHED)
        self.policy["enabled"] = False
        shown = self.silent_command("status")
        [decision] = shown.record["result"]["decisions"]
        before = project.read_tree(self.base)

        # The saved bytes are enough for the tables, without the command and its operations.
        saved = [json.loads(path.read_bytes()) for path in sorted(
            (self.base / "journal").glob("*.json"))]
        bodies = {row["record_kind"]: row["body"] for row in saved}
        body, final = bodies["review_input"], bodies["review_decision"]
        by_hand = triage.triage(body["input"], bodies["review_cohort"]["cohort"])
        [finding] = by_hand["findings"]
        self.assertEqual(by_hand, body["triage"])
        self.assertEqual((finding["depth"], finding["reason"]),
                         tuple(final["decision"][name] for name in ("depth", "reason")))
        conclusion = assessment.conclude({
            "schema_version": 1, "kind": "conclusion_facts", "depth": finding["depth"],
            "nature": "saving", "cause": "unknown", "closure": "verified", "evidence": "complete",
            "remedy": False, "provisional": False, "positive_allowed": True,
            "across_projects": False, "safeguards": body["input"]["safeguards"],
            "seal": assessment.check_seal(bodies["critic_seal"]["seal"],
                                          packet_digest=body["packet_digest"],
                                          roles=self.policy["roles"]),
            "used_inputs": [], "trials": []})
        self.assertEqual((conclusion["status"], conclusion["verification"]),
                         (decision["status"], decision["verification"]))
        self.assertEqual(self.silent_command("conclude", **self.key("finding-1")).code, UNFINISHED)
        self.assertEqual(project.read_tree(self.base), before)


class ShapeTests(CommandCase):
    """The command accepts every shape of the guide.

    The project of this suite has complete evidence, which a trial needs. So only the digests
    that belong to its own records are replaced.
    """

    def setUp(self) -> None:
        super().setUp()
        found = dict(re.findall(r"^Save this as `([a-z-]+)\.json`[^\n]*\n\n```json\n(.*?)^```$",
                                GUIDE.read_text(encoding="utf-8"), re.DOTALL | re.MULTILINE))
        self.assertLessEqual(set(SHAPES), set(found))
        self.shapes = {name: json.loads(found[name]) for name in SHAPES}

    def accepted(self, operation: str, parts: Json, code: int = FINISHED) -> Json:
        answer = self.run_command(operation, **parts)
        self.assertEqual(answer.summary(), (code, "done", []), operation)
        return answer.record["result"]

    def reserve(self) -> str:
        """Propose and reserve with the shapes of the guide, and return the trial ID."""
        self.at_stage("disclosed")
        proposed = self.shapes["hypothesis"]
        proposed["hypothesis"]["seal_digest"] = content_id(self.kept["seal"])
        digest = self.accepted("propose", proposed)["hypothesis_digest"]
        trial = self.shapes["trial"]
        self.assertEqual(trial["plan"]["hypothesis_digest"], digest)
        [cohort] = self.records("review_cohort")
        trial["plan"]["cohort_digest"] = cohort["body"]["cohort_digest"]
        name = project.trial_name(trial["plan"])
        trial["grant"].update(trial_id=name, plan_digest=content_id(trial["plan"]))
        self.accepted("reserve_trial", trial)
        for shape in ("settle", "nothing-ran", "release"):
            self.shapes[shape]["trial_id"] = name
        self.shapes["settle"]["experiment"]["value"]["trial_id"] = name
        return name

    def start_reserved(self, name: str) -> None:
        self.accepted("start_trial", {"trial_id": name, "grant": self.shapes["trial"]["grant"]})

    def test_trial_with_a_result(self) -> None:
        self.start_reserved(self.reserve())
        self.assertEqual(self.accepted("settle_trial", self.shapes["settle"])["gaps"],
                         ["losses_incomplete"])
        rebuttal = self.shapes["rebuttal"]
        rebuttal["rebuttal"]["seal_digest"] = content_id(self.kept["seal"])
        self.accepted("rebut", rebuttal)
        decision = self.accepted("conclude", self.key("finding-1"))["decision"]
        self.assertEqual(decision["status"], "missing_data")
        self.accepted("summarize", self.shapes["scope"])

    def test_trial_that_did_not_run(self) -> None:
        self.reserve()
        row = self.accepted("release_trial", self.shapes["release"])["row"]
        self.assertEqual((row["state"], row["held"]["amount"]), ("released", "0"))
        name = self.reserve()
        self.start_reserved(name)
        self.accepted("settle_trial", {"trial_id": name, "outcome": "unresolved",
                                       "reason": "Nobody knows.", "evidence_digest": None})
        row = self.accepted("settle_trial", self.shapes["nothing-ran"])["row"]
        self.assertEqual((row["state"], row["held"]["amount"], row["spent"]["amount"]),
                         ("settled", "0", "0"))

    def test_notice_audit_and_answer(self) -> None:
        self.at_stage("empty")
        self.assertEqual(self.accepted("route", self.shapes["notices"])["refused"], [])
        self.accepted("freeze_audit", self.shapes["audit"])
        OperationTests.judged(self)
        packet = self.done("draw_audit", audit_id="audit-1",
                           reviewer=self.shapes["answer"]["answer"]["reviewer"])["packets"][0]
        given = self.shapes["answer"]
        given["answer"]["packet_digest"] = content_id(packet["packet"])
        self.assertEqual(given["answer"]["case"], packet["case"])
        given["expenses"] = [{**self.shapes["settle"]["expenses"][0], "case": packet["case"]}]
        self.accepted("record_audit", given)
        self.accepted("record_audit", {"audit_id": "audit-1", "confirmed_by": "owner-1",
                                       "withdrawn": content_id(given["answer"])})

    def test_unfinished_work_as_a_source(self) -> None:
        self.at_stage("cohort")
        text = section(GUIDE.read_text(encoding="utf-8"), "### Input, seal and rebuttal")
        lists = {name: [] for name in review.records._INTERRUPTED}
        for name in lists:
            self.assertIn(f"`{name}`", text)
        self.accepted("intake", self.intake_parts(sources={
            "envelope": None, "report": None, "coverage": None,
            "interrupted": {**lists, "inventory": None}}))


class ValueTests(CommandCase):
    """The values that the guide allows. Each statement has accepted and refused ones."""

    def setUp(self) -> None:
        super().setUp()
        self.shapes = flat(section(GUIDE.read_text(encoding="utf-8"), "## Shapes of the inputs"))

    def stated(self, *texts: str) -> None:
        for text in texts:
            with self.subTest(text):
                self.assertIn(text, self.shapes)

    def judge(self, stage: str, operation: str, parts: Json, accepted: bool,
              refusal: tuple[int, str] = (INVALID, "input_invalid")) -> None:
        """Run an operation at a stage and compare its first reason."""
        self.at_stage(stage)
        answer = self.run_command(operation, **copy.deepcopy(parts))
        found = (answer.code, (answer.record["reasons"] or [None])[0])
        self.assertEqual(found, (FINISHED, None) if accepted else refusal)

    def cohorts(self, name: str, good: tuple[Any, ...], bad: tuple[Any, ...]) -> None:
        for value in (*good, *bad):
            with self.subTest(name, value=str(value)[:20]):
                changes = {"budget": {**project.money(5), "amount": value}} \
                    if name == "amount" else {name: value}
                self.judge("empty", "record_cohort", {"cohort": project.make_cohort(**changes)},
                           value in good)

    def observations(self, name: str, good: tuple[Any, ...], bad: tuple[Any, ...]) -> None:
        for value in (*good, *bad):
            with self.subTest(name, value=str(value)[:30]):
                self.judge("cohort", "intake", self.intake_parts(
                    project.observation(**{name: value})), value in good)

    def hypotheses(self, changes: Json, refusal: str | None) -> None:
        with self.subTest(changes=str(changes)[:60]):
            self.at_stage("disclosed")
            hypothesis = project.make_hypothesis(self.kept["seal"], **changes)
            self.judge("disclosed", "propose", {**self.key("finding-1"), "hypothesis": hypothesis},
                       refusal is None, (INVALID if refusal == "input_invalid" else UNFINISHED,
                                         refusal or ""))

    def test_values_that_every_part_shares(self) -> None:
        self.stated('`"5.0"`, `"5.50"`, `"05"` and `".5"` are refused',
                    "1 to 256 characters without a space, a slash, a backslash or a control character",
                    "64 characters", "in lower case", "No other time zone", "whole numbers, not text",
                    "Only `inputs` of an observation can repeat one", "are texts too")
        self.cohorts("amount", ("5", "5.5", "0.5"),
                     ("5.0", "5.50", "05", "5.", ".5", "+5", "-5", "1e1", 5))
        self.cohorts("metric", ("kosten_€", "a" * 256, "a.b:c"),
                     ("cost per result", "a/b", "a\\b", "a\tb", "a" * 257, ""))
        self.cohorts("frozen_at", ("2030-01-01T00:00:00Z",),
                     ("2030-01-01T00:00:00+00:00", "2030-01-01", "2030-01-01 00:00:00Z"))
        self.cohorts("revision", (1, 2), (0, "3"))
        self.cohorts("stop_rule", ("Stop.",), ("", "  ", 5))
        self.cohorts("members", (["a", "b"],), (["a", "a"], []))
        self.observations("inputs", ([sha("a"), sha("a")], []), ([sha("a").upper()], ["a"]))
        self.observations("evidence_digests", ([sha("a"), sha("b")],), ([sha("a"), sha("a")],))
        for reason, accepted in (("not_run", True), ("not run", False), (None, False)):
            self.judge("cohort", "intake", self.intake_parts({
                **project.observation(), "value": {"value": None, "reason": reason}}), accepted)

    def test_values_of_a_cohort_and_an_observation(self) -> None:
        self.stated("The lower amount comes first", "no end is further from it than `noise`",
                    "`role:phase:obligation_id`", "`obligation-` and the `content_id`",
                    "not `event`", "`safeguard:`", "`decision_digest`")
        self.cohorts("range", (project.known(["9", "11"]), project.known(["10", "12"])),
                     (project.known(["11", "9"]), project.known(["11", "12"]),
                      project.known(["9", "13"]), project.known(["9"])))
        coverage = project.make_sources()["coverage"]
        row = coverage["expected"][0]
        parts = [row[name] for name in ("role", "phase", "obligation_id")]
        names = [item["safeguard_id"] for item in
                 review.read_coverage(coverage)["value"]["safeguards"]]
        self.assertIn(":".join(parts), names)
        self.observations("depends_on", ([":".join(parts)], []),
                          ([parts[2]], ["safeguard:" + ":".join(parts)]))
        self.assertEqual(review.records._safeguard_id({**row, "obligation_id": "a:b"}),
                         f"obligation-{content_id([*parts[:2], 'a:b'])}")
        self.observations("finding_id", ("finding-2",), ("event", "safeguard:x"))

    def test_forecast_link_names_a_saved_decision(self) -> None:
        self.at_stage("settled")
        digest = self.run_command("conclude", **self.key("finding-1")).record["result"][
            "decision_digest"]
        parts = self.intake_parts(task="task-2", draft_digest=None)
        unknown = self.silent_command("intake", **{**parts, "forecast_link": sha("other")})
        self.assertEqual(unknown.summary(), (UNFINISHED, "refused", ["forecast_unknown"]))
        self.assertEqual(self.run_command("intake", **{**parts, "forecast_link": digest}).summary(),
                         (FINISHED, "done", []))

    def test_values_of_a_hypothesis(self) -> None:
        self.stated("both `warm` and `cold`", "starts at 1 again", "At least one name")

        def test(**predictions: tuple[str, str]) -> Json:
            return {"tests": [{"test_id": "test-1", "cost": project.money(2), "predictions": {
                role: {name: pair[index] for name, pair in predictions.items()}
                for index, role in enumerate(("author", "rival"))}}]}

        apart, same, none = ("lower", "unchanged"), ("lower", "lower"), "no_distinguishing_test"
        excluded = {**project.make_hypothesis({})["checks"], "cache": "excluded"}
        self.hypotheses(test(warm=same, cold=apart), None)
        self.hypotheses(test(cold=apart), none)
        self.hypotheses(test(warm=same, cold=same, load=apart), none)
        self.hypotheses({**test(load=apart), "checks": excluded}, None)
        self.hypotheses(test(warm=same, cold=("lower", "none")), "input_invalid")
        self.hypotheses({"safeguards": []}, "input_invalid")
        self.hypotheses({"cap": project.money(1)}, none)
        self.hypotheses({"revision": 2}, "stale_revision")
        self.at_stage("proposed")
        seal, before = self.next_input(), project.read_tree(self.base)
        for revision, summary in ((2, (UNFINISHED, "refused", ["stale_revision"])),
                                  (1, (FINISHED, "done", []))):
            project.write_tree(self.base, before)
            self.assertEqual(self.run_command(
                "propose", **self.key("finding-1", revision=2),
                hypothesis=project.make_hypothesis(seal, revision=revision)).summary(), summary)

    def test_values_of_a_trial(self) -> None:
        self.stated("`authority.digest`", "`authorization_missing`", "`authorization_differs`",
                    "`project_differs`", "`trial_id`, `plan_digest` and `cap` of the plan")
        trial = self.at_stage("proposed") and self.trial_parts()
        plan, grant = trial["plan"], trial["grant"]
        for changes, refusal in (
                ({}, None), ({"grant": {**grant, "cap": project.money(4)}}, "grant_mismatch"),
                ({"grant": {**grant, "expires_at": project.later(1)}}, "grant_expired"),
                ({"grant": {**grant, "operator": "critic"}}, "operator_not_separate"),
                ({"role": "second"}, "input_invalid"),
                ({"plan": {**plan, "variants": {**plan["variants"], "control": {
                    **plan["variants"]["control"], "settings": {"effort": 3}}}}}, "input_invalid")):
            with self.subTest(refusal=refusal):
                self.judge("proposed", "reserve_trial", {**trial, **changes}, refusal is None,
                           (INVALID if refusal == "input_invalid" else UNFINISHED, refusal or ""))
        frozen = project.make_request()["plan"]
        for stated, gaps in (
                ({}, {"authorization_missing"}),
                ({"authorization_digest": sha("other")}, {"authorization_differs"}),
                ({"authorization_digest": frozen["authority"]["digest"],
                  "project_id": "project-9"}, {"project_differs"}),
                ({"authorization_digest": frozen["authority"]["digest"],
                  "project_id": frozen["project_id"]}, set())):
            with self.subTest(gaps=gaps):
                self.at_stage("proposed")
                self.run_trial({**trial, **stated}, self.settlement_parts(trial))
                decision = self.run_command("conclude", **self.key("finding-1")).record["result"][
                    "decision"]
                self.assertEqual({gap for gap in decision["gaps"] if gap.startswith(
                    ("authorization_", "project_"))}, gaps)

    def test_accepted_debt_names_the_trial_the_amount_and_evidence(self) -> None:
        self.stated("`trial_id`, `debt` and `evidence_digest`", "exactly the `debt` of `status`",
                    "With null as its digest")
        [example] = re.findall(r'"accepted_debts": (\[.*?\])\n```', section(
            GUIDE.read_text(encoding="utf-8"), "### Accepted debt"), re.DOTALL)
        [entry] = json.loads(example)
        self.at_stage("started")
        self.done("settle_trial", **self.settlement_parts(self.kept["trial"], amount=7))
        [row] = self.run_command("status").record["result"]["debts"]
        self.assertEqual((row["debt"], row["accepted"]), (entry["debt"], False))
        entry["trial_id"] = row["trial_id"]
        for changes, accepted in (({}, True), ({"debt": project.money(3)}, False),
                                  ({"evidence_digest": None}, False)):
            with self.subTest(changes=changes):
                self.policy["trial_budget"] = project.make_budget(
                    revision=2, accepted_debts=[{**entry, **changes}])
                [row] = self.run_command("status").record["result"]["debts"]
                self.assertIs(row["accepted"], accepted)
        for wrong in ({"debt": "2"}, {"reason": "approved"}):
            self.policy["trial_budget"]["accepted_debts"] = [{**entry, **wrong}]
            self.assertEqual(self.run_command("status").summary(),
                             (INVALID, "inconclusive", ["policy_invalid"]))

    def test_values_of_a_decision_and_a_summary(self) -> None:
        self.stated("A whole number or null", "`accepted` and `terminal` need an evidence digest")
        for changes, accepted in (({"duration_ms": 5}, True), ({"duration_ms": None}, True),
                                  ({"duration_ms": -1}, False), ({"duration_ms": "5"}, False),
                                  ({"used_inputs": [sha("a")]}, True),
                                  ({"used_inputs": ["a"]}, False), ({"remedy": "no"}, False)):
            with self.subTest(changes=changes):
                self.judge("settled", "conclude", {**self.key("finding-1"), **changes}, accepted)
        for state, digest, reason in (("accepted", sha("a"), None), ("accepted", None, "input_invalid"),
                                      ("open", None, "acceptance_missing"), ("no", None, "input_invalid")):
            with self.subTest(state=state, digest=digest):
                self.at_stage("settled")
                self.run_command("conclude", **self.key("finding-1"))
                answer = self.run_command(
                    "summarize", scope_id="scope-1", inventory=["task-1"], managed=False,
                    receipts=[], acceptance={"state": state, "evidence_digest": digest})
                self.assertEqual(answer.record["reasons"], [] if reason is None else [reason])

    def test_values_of_an_audit_and_a_settlement(self) -> None:
        self.stated("only ASCII characters", "from 1 to 5", "at least 1", "is free text",
                    "Only the owner")
        for changes, accepted in (
                ({}, True), ({"seed": 0}, True), ({"seed": -1}, False), ({"sample_size": 0}, False),
                ({"audit_id": "prüfung"}, False), ({"depths": [1, 2, 3]}, False),
                ({"end": project.later(10)}, False)):
            with self.subTest(changes=changes):
                self.judge("cohort", "freeze_audit", {"plan": project.make_audit_plan(**changes)},
                           accepted)
        for depth, accepted in (({"value": 5, "reason": None}, True), ({"value": 6, "reason": None}, False),
                                ({"value": None, "reason": "not_judged"}, True)):
            with self.subTest(depth=depth):
                OperationTests.judged(self)
                drawn = self.done("draw_audit", audit_id="audit-1",
                                  reviewer=project.worker("auditor"))
                answer = self.run_command("record_audit", audit_id="audit-1", confirmed_by="owner-1",
                                          answer={**OperationTests.audit_answer(self, drawn),
                                                  "depth": depth})
                self.assertEqual(answer.record["status"], "done" if accepted else "invalid")
        self.at_stage("started")
        trial = project.trial_name(self.kept["trial"]["plan"])
        for reason, accepted in (("Nobody knows.", True), (" ", False)):
            self.judge("started", "settle_trial", {
                "trial_id": trial, "outcome": "unresolved", "reason": reason,
                "evidence_digest": None}, accepted)
        for reason, accepted in (("stopped", True), ("Nobody knows.", False)):
            self.judge("started", "settle_trial", {
                "trial_id": trial, "outcome": "settled", "reason": reason, "expenses": [],
                "shared_expenses": [], "evidence_digest": sha("a"),
                "experiment": {"value": None, "reason": reason}}, accepted)
        self.at_stage("sealed")
        self.run_command("seal", **self.key(), seal={**self.kept["seal"], "objection": "Other."})
        [conflict] = self.run_command("status").record["result"]["conflicts"]
        for name, summary in (("coordinator", (UNFINISHED, "refused", ["authority_missing"])),
                              ("owner-1", (FINISHED, "done", []))):
            self.assertEqual(self.run_command(
                "reconcile", **conflict, evidence_digest=sha("ruling"),
                reconciled_by=name).summary(), summary)


class ObserverTests(CommandCase):
    """The ways on that the workflow names for an event that the observer has leased."""

    def setUp(self) -> None:
        super().setUp()
        checkout = self.private / "checkout"
        checkout.mkdir()
        self.at_stage("reserved")
        self.event = {"event": project.event_name()}
        self.trial = project.trial_name(self.kept["trial"]["plan"])
        self.write("observer.json", {
            "schema_version": 1, "kind": "observer_policy", "policy_id": "observer-1",
            "revision": 1, "enabled": True, "project_id": project.PROJECT,
            "registry": str(self.base / "registry"), "checkouts": [str(checkout)], "tasks": [],
            "closures": [], "roster": None, "hints": False,
            "retention": {"confirmed": True, "reference": "rule-1"}, "interval_seconds": 3600,
            "lease_seconds": 600, "deadline_seconds": 3600})
        self.minute = 50
        self.claim()
        self.assertEqual(self.observe("start-effect", **self.held, effect=self.trial)[:2],
                         (0, "saved"))

    def observe(self, name: str, **options: Any) -> tuple[int, str, Json]:
        self.minute += 1
        output = io.StringIO()
        arguments = [name, "--policy", str(self.private / "observer.json")]
        for option, value in options.items():
            arguments += ["--" + option.replace("_", "-"), str(value)]
        code = retro_observer.main(arguments, output,
                                   clock=lambda: project.later(self.minute))
        answer = json.loads(output.getvalue())
        return code, answer["status"], answer

    def claim(self) -> None:
        code, status, answer = self.observe("claim", **self.event, version=1)
        self.assertEqual((code, status), (0, "leased"))
        self.held = {**self.event, "version": 1, "token": answer["token"]}

    def expire(self) -> Json:
        """Let the lease end and run a pass."""
        self.minute += 20
        return self.observe("reconcile")[2]

    def settle_effect(self) -> tuple[int, str]:
        return self.observe("settle-effect", **self.event, effect=self.trial,
                            evidence_digest=sha("proof"))[:2]

    def test_refused_start_is_released_and_its_effect_settled(self) -> None:
        self.policy["trial_budget"] = project.make_budget(revision=2, max_trials=0)
        self.assertEqual(self.silent_command(
            "start_trial", **self.start_parts(self.kept["trial"])).code, UNFINISHED)
        self.assertEqual(self.expire()["held"], [self.event["event"]])
        self.assertEqual(self.run_command(
            "release_trial", trial_id=self.trial, proof_digest=sha("proof"),
            reason="The start was refused.").code, FINISHED)
        self.assertEqual(self.settle_effect(), (0, "settled"))
        [row] = self.expire()["recovered"]
        self.assertEqual((row["event_id"], row["state"]), (self.event["event"], "pending"))
        self.claim()
        self.assertEqual(self.observe("start-effect", **self.held, effect=self.trial)[:2],
                         (1, "unchanged"))
        self.assertEqual(self.run_command("status").code, FINISHED)

    def test_effect_of_a_foreign_trial_lies_between_acceptance_and_start(self) -> None:
        self.at_stage("proposed")
        self.claim()
        old, later = self.two_registers()

        def run(policy: Json, operation: str, code: int = FINISHED, **parts: Any) -> Json:
            self.policy = policy
            answer = self.run_command(operation, **parts)
            self.assertEqual(answer.code, code, answer.record)
            return answer.record["result"]

        def taken() -> Json:
            return run(old, "import_trials", origin="register-b",
                       rows=run(later, "export_trials")["rows"])

        trial, release = self.trial_parts(), {
            "trial_id": self.trial, "proof_digest": sha("proof"), "reason": "Not accepted."}
        run(later, "reserve_trial", **trial)
        taken()
        waiting, minute = project.read_tree(self.base), self.minute
        run(old, "reserve_trial", UNFINISHED, **{**trial, "grant": None})
        run(later, "release_trial", **release)
        self.assertEqual(self.settle_effect(), (1, "not_pending"))
        self.assertEqual([row["state"] for row in self.expire()["recovered"]], ["pending"])

        project.write_tree(self.base, waiting)
        self.minute = minute
        run(old, "reserve_trial", **trial)
        self.assertEqual(self.observe("start-effect", **self.held, effect=self.trial)[:2],
                         (0, "saved"))
        run(later, "start_trial", **self.start_parts(trial))
        self.assertEqual(self.expire()["held"], [self.event["event"]])
        run(later, "settle_trial", **self.settlement_parts(trial))
        [copied] = [row for row in taken()["copies"] if row["row"]["state"] == "settled"]
        run(old, "reconcile_trial", trial_id=self.trial, row_digest=copied["row_digest"],
            evidence_digest=sha("ruling"))
        run(old, "settle_trial", **self.settlement_parts(trial))
        self.assertEqual(self.settle_effect(), (0, "settled"))
        self.assertEqual([row["state"] for row in self.expire()["recovered"]], ["pending"])

    def test_lost_answer_of_a_start(self) -> None:
        start = self.start_parts(self.kept["trial"])
        self.assertEqual(self.run_command("start_trial", **start).summary(),
                         (FINISHED, "done", []))
        self.assertEqual(self.silent_command("start_trial", **start).summary(),
                         (FINISHED, "unchanged", []))
        self.assertEqual(self.silent_command(
            "release_trial", trial_id=self.trial, proof_digest=sha("proof"),
            reason="Nothing ran.").summary(), (UNFINISHED, "refused", ["trial_started"]))
        self.assertEqual(self.run_command(
            "settle_trial", trial_id=self.trial, outcome="settled", reason="nothing_ran",
            evidence_digest=sha("proof"), expenses=[], shared_expenses=[],
            experiment={"value": None, "reason": "nothing_ran"}).code, FINISHED)
        self.assertEqual(self.settle_effect(), (0, "settled"))

    def test_expired_lease(self) -> None:
        self.minute += 20
        self.assertEqual(self.observe("start-effect", **self.held, effect="other")[:2],
                         (1, "stale_token"))
        self.assertEqual(self.observe("settle-effect", **self.event, effect="other",
                                      evidence_digest=sha("proof"))[:2], (1, "not_pending"))
        self.assertEqual(self.settle_effect(), (0, "settled"))
        self.assertEqual(self.observe("claim", **self.event, version=1)[:2], (1, "not_pending"))
        self.expire()
        self.claim()
        result = self.write("result.json", {"decision": "missing_data"})
        self.assertEqual(self.observe("save-result", **self.held, result=result)[0], 0)
        [row] = self.expire()["recovered"]
        self.assertEqual(row["state"], "done")


    def test_unresolved_trial_holds_the_event_until_somebody_knows_the_outcome(self) -> None:
        self.leave_unresolved()
        # The lists of open findings are empty, so the workflow also looks at the trials.
        result = self.run_command("status").record["result"]
        self.assertEqual((result["undecided"], result["undecided_results"]), ([], []))
        self.assertEqual([row["state"] for row in result["trials"]], ["unresolved"])
        self.assertEqual(self.expire()["held"], [self.event["event"]])
        self.assertEqual(self.run_command(
            "settle_trial", trial_id=self.trial, outcome="settled", reason="nothing_ran",
            evidence_digest=sha("proof"), expenses=[], shared_expenses=[],
            experiment={"value": None, "reason": "nothing_ran"}).code, FINISHED)
        self.assertEqual(self.settle_effect(), (0, "settled"))
        self.expire()
        self.claim()
        result = self.write("result.json", {"decision": "missing_data"})
        code, _, saved = self.observe("save-result", **self.held, result=result)
        self.assertEqual(code, 0)
        self.assertEqual(self.observe("acknowledge", **self.held,
                                      result_digest=saved["result_digest"])[:2],
                         (0, "acknowledged"))

    def test_observer_accepts_a_result_beside_an_open_effect(self) -> None:
        """So only the order of the workflow keeps the event open."""
        self.leave_unresolved()
        result = self.write("result.json", {"decision": "unresolved_investigation"})
        self.assertEqual(self.observe("save-result", **self.held, result=result)[0], 0)
        [event] = [row for row in self.registry()["events"]
                   if row["event_id"] == self.event["event"]]
        self.assertIsNone(event["effects"][0]["settled_at"])

    def leave_unresolved(self) -> None:
        self.assertEqual(self.run_command(
            "start_trial", **self.start_parts(self.kept["trial"])).code, FINISHED)
        self.assertEqual(self.run_command(
            "settle_trial", trial_id=self.trial, outcome="unresolved", reason="Nobody knows.",
            evidence_digest=None).code, FINISHED)
        decided = self.run_command("conclude", **self.key("finding-1"))
        self.assertEqual(decided.record["result"]["decision"]["status"],
                         "unresolved_investigation")


# Texts

SHAPES = ("rebuttal", "hypothesis", "trial", "settle", "nothing-ran", "release", "notices",
          "scope", "audit", "answer")
PLANNING = (r"\b(T-\d+|(AC|REQ|ADR)-?\d+|\d{3}-[a-z]+-[a-z-]+)\b"
            r"|(?i:\b(task|spec|specification) \d+)")


def section(text: str, heading: str) -> str:
    """Return the body of a section with its subsections."""
    level = heading.split(" ")[0]
    found = re.search(rf"(?ms)^{re.escape(heading)}\n(.*?)(?=^#{{1,{len(level)}}} |\Z)", text)
    return found[1] if found else ""


class TextCase(unittest.TestCase):
    path: Path

    def setUp(self) -> None:
        self.assertTrue(self.path.is_file(), f"{self.path.name} does not exist")
        self.text = self.path.read_text(encoding="utf-8")

    def assert_named(self, text: str, *names: str) -> None:
        text = flat(text)
        for name in names:
            with self.subTest(name):
                self.assertIn(name, text)

    def assert_links(self) -> None:
        self.assertNotRegex(self.text, PLANNING)
        for target in re.findall(r"\]\(([^)#]+)[^)]*\)", self.text):
            with self.subTest(target):
                self.assertTrue((self.path.parent / target).exists())


class WorkflowTests(TextCase):
    path = WORKFLOW

    def test_front_matter_is_that_of_a_utility(self) -> None:
        metadata = self.text.split("---\n")[1]
        self.assertIn('\nphase: utility\nstep: "-"\n', metadata)
        self.assertIn('\ncalled_by:\n  - "user"\n', metadata)
        self.assertNotIn("run-log", metadata)
        self.assertEqual(len(re.findall(r"(?m)^Invocation: `/retro-review ", self.text)), 1)

    def test_steps_keep_their_order(self) -> None:
        steps = "\n".join(section(self.text, heading) for heading in re.findall(
            r"(?m)^## Step \d.*$", self.text))
        places = [steps.find(f"`{name}`") for name in (
            "scan", "claim", "record-cohort", "intake", "seal", "disclose", "propose",
            "reserve-trial", "start-effect", "start-trial", "settle-trial", "settle-effect",
            "conclude", "save-result", "acknowledge", "summarize")]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))

    def test_every_named_command_exists(self) -> None:
        self.assertIsNotNone(command, "the command does not exist")
        known = {name.replace("_", "-") for name in review.OPERATIONS} | set(
            retro_observer._OPTIONS)
        named = re.findall(r"[Rr]un (?:only )?`([a-z-]+)`", self.text)
        self.assertGreaterEqual(len(named), 12)
        self.assertEqual(set(named) - known, set())

    def test_every_stop_has_a_message(self) -> None:
        self.assertTrue(section(self.text, "## Guard"))
        self.assertGreaterEqual(self.text.count("**stop**"), 6)
        self.assertEqual(self.text.count("**stop**"),
                         len(re.findall(r'\*\*stop\*\*: "[A-Z][^"\n]+\."$', self.text, re.M)))

    def test_every_claimed_event_has_a_way_on(self) -> None:
        early = section(self.text, "## End early with a claimed event")
        self.assert_named(early, "`stale_token`", "`reconcile`", "`claim`", "`recovered`", "`held`",
                          "Do not save a result", "never permits a second start",
                          "take a new input with the next revision")
        trial = section(self.text, "## Step 4 — Test one hypothesis")
        self.assert_named(trial, "`release-trial` with proof that nothing began", "`nothing_ran`",
                          "`unresolved`", "works after the lease", "`not_pending`")
        guard = section(self.text, "## Guard")
        self.assert_named(guard, "A stop after `claim`", "`$SOURCE_ROOT/docs/FINALIZATION-EVENTS.md#start`",
                          "If the repeat gives `stale_head`", "`unchanged` means", "`done` that")
        self.assert_named(self.text, "It cannot be renewed")

    def test_result_is_saved_only_for_a_finished_review(self) -> None:
        step = flat(section(self.text, "## Step 5 — Conclude and hand over"))
        places = [step.find(text) for text in (
            "`reserved`, `started`, `unresolved` or `conflicted`", "an effect of this event",
            'Save no result and go through "End early with a claimed event"', "no such gap is open",
            "`save-result`", "`acknowledge`", "also beside an open effect")]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))

    def test_every_trial_is_left_to_the_later_register(self) -> None:
        self.assert_named(
            section(self.text, "## Step 4 — Test one hypothesis"),
            "If another register has taken over, the end of this step replaces items 3 to 5.",
            "`$SOURCE_ROOT/docs/RETROSPECTIVE-REVIEW.md#handing-over-the-register`",
            "every trial, also one that was reserved here before the handover",
            "Never run `start-trial` or `release-trial` here",
            "`settle-trial` only for the equal settlement",
            "Go on only after `reserve-trial` has answered `done` or `unchanged`. After any other "
            "answer run no `start-effect`.",
            "run `start-effect` next, before that register starts the trial. Only its exit code 0 "
            "permits the start.",
            "In every other case that register must not start the trial and has to release it.",
            "Item 6 applies after the trial has ended there.")
        self.assert_named(
            section(self.text, "## End early with a claimed event"),
            "If another register has taken over, leave every trial to it, also one that was "
            "reserved here before",
            "Release nothing here, and settle nothing except for the equal settlement",
            "Settle the effect only after the trial has ended.")

    def test_limits_of_the_workflow_are_stated(self) -> None:
        self.assert_named(
            self.text, "never opens the run log", "stays unverified", "no verifier of economic evidence",
            "stays undecided", "starts no trial", "Only `packet` of `intake`, before the seal",
            "A separate person or session with a grant", "`contract-phases → ## Capabilities`",
            "Never review a report, summary, draft or decision of this review.")
        for name in ("retro.md", "log-step", "logs/", "ORCHESTRAIL_LOG_ROOT"):
            self.assertNotIn(name, self.text)
        self.assert_links()

    def test_every_document_is_found_from_an_installed_copy(self) -> None:
        self.assertNotIn("](", self.text)
        found = re.findall(r"`\$SOURCE_ROOT/(docs/[A-Z-]+\.md)(?:#([a-z0-9-]+))?`", self.text)
        self.assertGreaterEqual(len(found), 5)
        self.assertEqual(self.text.count("docs/"), len(found))
        for name, anchor in found:
            with self.subTest(name, anchor=anchor):
                headings = re.findall(r"(?m)^#+ (.*)$", (ROOT / name).read_text(encoding="utf-8"))
                self.assertIn(anchor, {"", *(re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(
                    " ", "-") for heading in headings)})

    def test_every_dead_end_has_its_way_on(self) -> None:
        self.assert_named(section(self.text, "## Guard"),
                          "`$SOURCE_ROOT/docs/RETROSPECTIVE-REVIEW.md#reason-codes`",
                          "`clock_earlier`")
        self.assert_named(section(self.text, "## Roles"), "`decision_exists`",
                          "take the next input revision")
        self.assert_named(section(self.text, "## Step 4 — Test one hypothesis"),
                          "`duplicate_trial`", "a changed hypothesis",
                          "`cohort_budget_exhausted`", "`hypothesis_trials_exhausted`")
        self.assert_named(section(self.text, "## Step 5 — Conclude and hand over"),
                          "`trial_ids`", "`decision`", "`is_present`", "`audit_misses`",
                          "Before `summarize` run `scan`")
        self.assert_named(section(self.text, "## End early with a claimed event"),
                          "`reconcile-trial`")

    def test_workflow_is_listed_for_its_readers(self) -> None:
        usage = (ROOT / "docs/USAGE.md").read_text(encoding="utf-8")
        self.assertIn("/retro-review", section(usage, "## 7. Slash Commands Reference"))
        self.assertIn("/retro-review", section(usage, "## 9. File Roles Quick Reference"))
        self.assertEqual([number for number, line in enumerate(usage.splitlines(), 1)
                          if line.startswith("git clone ")], [289])
        pipeline = (ROOT / "docs/PIPELINE.md").read_text(encoding="utf-8")
        self.assertIn("`/retro-review`", next(line for line in pipeline.splitlines()
                                              if line.startswith("| Knowledge utilities |")))
        self.assertIn("| `/retro-review` |", (ROOT / "docs/reference/commands.md").read_text(
            encoding="utf-8"))


class GuideTests(TextCase):
    path = GUIDE
    # Examples that no block runs. They fit the records of the first example as they are printed.
    LATER = (("rebut", "rebuttal"), ("propose", "hypothesis"), ("route", "notices"),
             ("freeze-audit", "audit"))

    def examples(self) -> list[tuple[str, str]]:
        """Return the name and the text of every file that the guide lets a reader save."""
        return re.findall(r"^Save this as `([a-z-]+)\.json`[^`]*(?:`[^`]+`[^`]*)*?\n\n"
                          r"```json\n(.*?)^```$", self.text, re.DOTALL | re.MULTILINE)

    def test_every_printed_digest_is_the_one_of_its_content(self) -> None:
        files = {name: json.loads(text) for name, text in self.examples()}
        self.assertEqual(self.text.count("```json"), len(files))
        plan, grant = files["trial"]["plan"], files["trial"]["grant"]
        wanted = {
            "event_id": {project.event_name("task-1")},
            "cohort_digest": {content_id(files["cohort"]["cohort"])},
            "draft_digest": {sha(files["draft"]["draft"])},
            "seal_digest": {content_id(files["seal"]["seal"])},
            "plan_digest": {content_id(plan), files["rows"]["rows"][0]["plan_digest"]},
            "trial_id": {project.trial_name(plan), files["rows"]["rows"][0]["trial_id"]}}
        # The run of the examples compares these two with the answers of the command.
        run = {"packet_digest", "hypothesis_digest"}
        # They name evidence, inputs or sessions of the reader, so no example has their content.
        own = {"session_digest", "evidence_digest", "evidence_digests", "inputs", "input_digest",
               "isolation_digest", "frozen_digest", "source_digest", "outcome_digest",
               "proof_digest", "reported_digest", "confirmation_digest"}
        found: dict[str, set[str]] = {}
        for name, value in re.findall(r'"([a-z_]+)": \[?"([0-9a-f]{64})"', self.text):
            found.setdefault(name, set()).add(value)
        # No digest stands without a name, as a second entry of a list would.
        self.assertEqual(len(re.findall(r'"[0-9a-f]{64}"', self.text)),
                         len(re.findall(r'"[a-z_]+": \[?"[0-9a-f]{64}"', self.text)))
        self.assertEqual(set(found) - run - own, set(wanted))
        for name, values in wanted.items():
            with self.subTest(name):
                self.assertEqual(found[name], values)
        self.assertEqual(grant["trial_id"], project.trial_name(plan))
        self.assertEqual({files[name]["trial_id"] for name in ("settle", "nothing-ran", "release")},
                         {grant["trial_id"]})

    def test_every_example_works_as_a_reader_would_run_it(self) -> None:
        files = [(f"{name}.json", text) for name, text in self.examples()]
        blocks = re.findall(r"^```bash\n(.*?)^```$", self.text, re.DOTALL | re.MULTILINE)
        self.assertEqual(self.text.count("```json"), len(files))
        self.assertEqual({name for name, _ in files}, {
            "cohort.json", "intake.json", "seal.json", "draft.json", "conclude.json", "event.json",
            "rows.json",
            *(f"{name}.json" for name in SHAPES)})
        with TemporaryDirectory() as folder:
            work, programs = Path(folder).resolve() / "work", Path(folder).resolve() / "bin"
            work.mkdir(mode=0o700)
            programs.mkdir()
            (programs / "python3").symlink_to(sys.executable)
            for name, content in files:
                (work / name).write_text(content, encoding="utf-8")
            done = subprocess.run(
                ["bash", "-c", "set -eu\n" + "\n".join([*blocks, *(
                    f"step {operation} {name}.json" for operation, name in self.LATER)])],
                cwd=work, capture_output=True,
                timeout=120, text=True, env={"PATH": f"{programs}:{os.defpath}",
                                             "ORCHESTRAIL_HOME": str(ROOT)})
        self.assertEqual((done.returncode, done.stderr), (0, ""), done.stdout)
        lines = [json.loads(line) for line in done.stdout.splitlines()]
        answers, digests, later = lines[:10], lines[10], lines[11:]
        self.assertEqual([(row["status"], row["reasons"]) for row in later],
                         [("done", [])] * len(self.LATER))
        self.assertEqual(json.loads(dict(files)["trial.json"])["plan"]["hypothesis_digest"],
                         later[1]["result"]["hypothesis_digest"])
        grant = json.loads(dict(files)["trial.json"])["grant"]
        self.assertEqual(digests, {name: grant[name] for name in ("plan_digest", "trial_id")})
        self.assertEqual([(row["status"], row["reasons"]) for row in answers], [("done", [])] * 10)
        [event] = answers[1]["result"]["closures"]
        self.assertEqual(event["event_id"], json.loads(dict(files)["intake.json"])["event_id"])
        self.assertEqual(answers[6]["result"]["decision"]["status"], "missing_data")
        self.assertEqual(answers[6]["result"]["conclusion"]["reasons"],
                         ["evidence_incomplete", "positive_not_allowed", "trial_missing"])
        [read] = answers[7]["result"]["decisions"]
        self.assertEqual((read["is_present"], read["reasons"]), (True, []))
        self.assertEqual(read["record"]["decision"], answers[6]["result"]["decision"])
        self.assertTrue(answers[9]["result"]["is_final"])

    def test_the_reasons_of_the_first_example_are_the_ones_of_the_guide(self) -> None:
        example = section(self.text, "## Example")
        named = re.search(r"The decision is `missing_data` for three reasons.*", example, re.S)
        self.assertEqual(re.findall(r"`([a-z_]+)`", named[0] if named else "")[1:4], [
            "evidence_incomplete", "positive_not_allowed", "trial_missing"])

    def test_shapes_come_after_the_operating_sections(self) -> None:
        found = re.findall(r"(?m)^## (.*)$", self.text)
        self.assertLess(found.index("Example"), found.index("Depth"))
        self.assertGreater(found.index("Shapes of the inputs"),
                           found.index("Journal and expected head"))
        self.assert_named(section(self.text, "## Shapes of the inputs"),
                          "gives only `input_invalid`", "does not name the field",
                          "`confirmed`, `doubtful`, `unknown`", "The coordinator chooses both")
        self.assert_named(section(self.text, "## Command"), "at most 1 MiB",
                          "An absent policy file is `policy_missing`",
                          "`conclude` can save a recomputation", "(#shapes-of-the-inputs)")

    def test_table_of_the_operations_is_complete(self) -> None:
        table = section(self.text, "## Command")
        rows = {}
        for line in re.findall(r"(?m)^\| `[a-z-]+` \|.*\|$", table):
            [[name], *cells] = [re.findall(r"`([^`]+)`", cell) for cell in line.split("|")[1:-1]]
            rows[name] = cells
        self.assertEqual(list(rows), [name.replace("_", "-") for name in review.OPERATIONS])
        for name, (needed, optional, kinds) in rows.items():
            operation = review._OPERATIONS[name.replace("-", "_")]
            with self.subTest(name):
                self.assertEqual(set(needed), operation.required)
                self.assertEqual(set(needed) | set(optional), operation.parts)
                self.assertEqual(tuple(kinds), operation.kinds)

    def test_exit_codes_and_policy_fields_are_complete(self) -> None:
        codes = re.findall(r"(?m)^\| ([0-9]) \|", section(self.text, "## Command"))
        self.assertEqual(codes, ["0", "1", "2", "3", "4"])
        fields = section(self.text, "## Policy")
        self.assert_named(fields, *(f"`{name}`" for name in review.records._POLICY_FIELDS))

    def test_depth_table_is_the_one_of_the_code(self) -> None:
        depth = section(self.text, "## Depth")
        rows = re.findall(r"(?m)^\| (D\d) \|.*\| (\d) \| (?:`([a-z_]+)`|the first gap) \|$", depth)
        self.assertEqual({name: (int(number), reason or None) for name, number, reason in rows},
                         triage.ROWS)
        self.assertEqual(re.findall(r"(?m)^\| (\d) \| `([a-z_]+)`", depth),
                         [(str(number), action) for number, action in triage.ACTIONS.items()])
        places = [depth.find(f"`{gap}`") for gap in triage.GAPS]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))

    def test_operating_points_are_stated(self) -> None:
        takeover = flat(section(self.text, "### Handing over the register"))
        places = [takeover.find(text) for text in (
            "Exactly one register may start trials", "Set `max_trials` to 0",
            "Make the last `export-trials`", "`import-trials`")]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))
        self.assert_named(section(self.text, "## Findings that open again"),
                          "the last input that names it", "as the next revision", "`conclude`",
                          "`finding_not_repeated`", "`hypothesis_not_repeated`")
        self.assert_named(section(self.text, "## Audit of low depths"),
                          "repeat a withdrawal with its expected head", "withdraws it again")
        self.assert_named(section(self.text, "## Journal and expected head"),
                          "`scan`, `status`, `decision`, `export-trials` and `audit-report` do not "
                          "check the head",
                          "`route` and `import-trials` do not check it if they have nothing new",
                          "Repeat the same call with the last known head", "Never pass `empty`",
                          "`journal_unavailable`", "The registry is no part of the journal")
        self.assert_named(section(self.text, "## Trials and budget"),
                          "The command has no verifier of economic evidence", "`missing_data`")
        self.assert_named(section(self.text, "## Roles"), "`critic_not_independent`",
                          "until the roles are restored", "a new input with another critic")

    def test_reader_of_a_decision_is_described(self) -> None:
        part = section(self.text, "## Read a decision")
        suite = project.DecisionReaderTests()
        suite.setUp()
        suite.decided()
        answer = suite.read()
        self.assertEqual(set(re.findall(r"(?m)^\| `([a-z_]+)`", part)),
                         {*answer, *answer["decisions"][0]})
        self.assert_named(part, "`verified`", "`provisional`", "`critic_doubt`",
                          "is never the answer true", "disabled policy", "writes nothing",
                          "`task_id`, `version`, `provisional`, `positive_allowed` and `gaps`",
                          "`input_replaced`", "neither `undecided` nor `undecided_results` names",
                          "is an event of its own", "a new budget revision",
                          "nothing in the evidence has changed", "a new summary still counts")
        self.assert_named(review.__doc__, "a new budget revision",
                          "a new summary still counts", "nothing in the evidence has changed")

    def test_ways_on_and_limits_are_stated(self) -> None:
        self.assert_named(section(self.text, "## Trials and budget"),
                          "`duplicate_trial`", "a changed hypothesis", "`remaining_trials`",
                          "can only lower", "the budget of the cohort", "holds or has spent",
                          "each register needs the accepted debt in its own budget")
        self.assert_named(section(self.text, "## Roles"), "`decision_exists`",
                          "next input revision", "auditor")
        self.assert_named(section(self.text, "## Audit of low depths"),
                          "`audit_miss_confirmed`", "`not_counted`", "`policy_changed`")
        self.assert_named(section(self.text, "### Clock"), "`clock_earlier`", "Repeat the call",
                          "far ahead", "settlement of a started trial", "still printed",
                          "never edit the journal", "Correct the clock")
        self.assert_named(section(self.text, "### Tasks and totals of a summary"),
                          "`unassigned`", "`moved_tasks`",
                          "`accepted`", "says nothing about the conclusions",
                          "keeps the first task", "was taken with `intake`",
                          "was never taken", "`scan` lists it", "Before `summarize`")
        self.assertNotIn("A refused step has saved nothing", self.text)
        self.assert_named(section(self.text, "## Reason codes"), "can have saved a first record",
                          "Compare the `head`")
        self.assert_named(section(self.text, "## Limits of a local record"), "`depends_on`",
                          "is judged without it", "decisions of one event for two tasks",
                          "another cohort", "wrong unit")
        self.assert_named(section(self.text, "### Input, seal and rebuttal"),
                          "arm label", "states no unit", "`gap`")
        self.assert_named(section(self.text, "## Shapes of the inputs"), "fraction of a second")

    def test_look_before_a_record_is_stated(self) -> None:
        self.assert_named(section(self.text, "## Command"), "policy, journal and registry",
                          "only if this look also got as far as a record",
                          "the answer of the look is the answer of the call",
                          "An earlier record of the same call stays")
        self.assertNotIn("The look before a record covers", self.text)

    def test_withdrawal_after_code_3_is_an_exception(self) -> None:
        after = flat(section(self.text, "### After exit code 3"))
        self.assertLess(after.find("withdrawal of an audit answer"), after.find("1. Repeat"))
        self.assert_named(after, "Run `audit-report` first", "`answer_digest`", "`recorded_at`",
                          "Do not repeat it", "with the head of this `audit-report`")

    def test_way_of_an_accepted_trial_is_stated(self) -> None:
        takeover = section(self.text, "### Handing over the register")
        steps = [flat(step) for step in re.findall(r"(?ms)^\d\. (.*?)(?=^\d\. |^$)", takeover)]
        self.assertEqual(len(steps), 11)
        for step, names in zip(steps[3:], (
                ("seal", "`propose`"), ("final grant",), ("later register", "do not start"),
                ("`import-trials`", "`reserve-trial`", "same plan and grant", "no hold",
                 "`trial_reservation`", "`max_trials` 0"),
                ("Start the trial in the later register", "`trial_not_local`"),
                ("settled row", "`reconcile-trial`"), ("`settle-trial`", "experiment"),
                ("`conclude`",))):
            self.assert_named(step, *names)
        self.assert_named(
            takeover, "can no longer accept the trial", "statement of the later register",
            "Only the later register watches the start", "with `grant_mismatch`",
            "closes the event until the owner rules", "every own reservation and every start",
            "The old review never releases such a trial",
            "A renewed grant with the same operator does no harm")
        self.assert_named(section(self.text, "## Trials and budget"),
                          "`limit`, `max_trials` and an open debt do not refuse it")

    def test_approvals_limits_and_rollback_are_stated(self) -> None:
        self.assert_named(section(self.text, "## Required approvals"), "live critic session",
                          "every trial", "model call", "real delivery, coverage or event records",
                          "escalation route", "deployment", "publication")
        self.assert_named(section(self.text, "## Limits of a local record"),
                          "never who wrote them", "names of workers are statements",
                          "sends nothing")
        self.assert_named(section(self.text, "## Rollback"), "Set `enabled` to false",
                          "Keep the journal directory", "Review by hand")

    def test_guide_is_linked_and_names_no_planning_identifier(self) -> None:
        self.assert_links()
        for path, target in (("docs/README.md", "(RETROSPECTIVE-REVIEW.md)"),
                             ("docs/PIPELINE.md", "(RETROSPECTIVE-REVIEW.md)"),
                             ("scripts/README.md", "(../docs/RETROSPECTIVE-REVIEW.md)")):
            with self.subTest(path):
                self.assertTrue(target in (ROOT / path).read_text(encoding="utf-8"), target)

    def test_every_script_of_the_review_is_in_the_script_table(self) -> None:
        text = (SCRIPTS / "README.md").read_text(encoding="utf-8")
        parts = ("triage", "assessment", "trials", "audit", "summary", "journal", "review")
        names = [*(f"retro_{part}.py" for part in (*parts, "review_records", "review_results")),
                 "retro-review.py", *(f"check-retro-{part}.py" for part in (
                     *parts, "review-command"))]
        self.assertEqual([name for name in names if f"| `{name}` |" not in text], [])


CODE = re.compile(r"[a-z]+(?:_[a-z0-9]+)+")
WORD = re.compile(r"[a-z]+(?:[_-][a-z0-9]+)*")
PARTS = ("review", "review_records", "review_results", "triage", "assessment", "trials", "audit",
         "summary", "journal")
# Every other literal of these modules that looks like a code. A new literal that is neither here
# nor in the guide fails, so nobody can add a code without its meaning and its way on.
NO_CODES = {
    # Fields of a record or an answer that no line reads by this name
    "accepted_count", "audit_misses", "closure_id", "cost_status", "critical_failures",
    "earliest_cause", "finding_ids", "follow_up_by", "hard_losses", "is_final", "is_present",
    "judged_depth", "ledger_input", "missing_attempt_ids", "moved_tasks", "not_counted",
    "observed_at", "omitted_duties", "outcome_digests", "release_digest", "result_ids",
    "saved_digest", "trial_ids",
    # Kinds of records that are no record of the journal
    "audit_packet", "audit_reassessment", "audit_report", "conclusion_facts", "experiment_result",
    "facts_packet", "journal_record", "review_conclusion", "review_notice", "review_policy",
    "review_scope", "review_triage", "trial_grant", "trial_plan",
    # Values that are no reason: positions, trials, routes and outcomes of an economic report
    "eligible_for_owner_review", "in_range", "local_only", "local_warning", "not_applicable",
    "not_managed", "provisional_job", "required_duty", "safe_only", "within_noise",
    # What the caller states about an experiment without a result
    "nothing_ran", "result_lost",
    # Malformed values that the operations calculate themselves, so nobody can see them
    "cohort_mismatch", "inventory_mismatch"}


def syntax(name: str) -> ast.Module:
    return ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))


def called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(
        node.func, "id", "")


def texts(nodes: Iterable[ast.AST]) -> list[ast.Constant]:
    return [node for node in nodes if isinstance(node, ast.Constant)
            and isinstance(node.value, str)]


def template(node: ast.JoinedStr) -> str:
    return "".join(part.value if isinstance(part, ast.Constant) else "{}" for part in node.values)


def own_codes(*trees: ast.Module) -> set[str]:
    """Return every literal of the modules that looks like a code and is no field that they read.

    The message of a malformed value never reaches the caller, except for the few codes that the
    operations name. A single word looks like no code, so it is found by its place only.
    """
    nodes = [node for tree in trees for node in ast.walk(tree)]
    calls = [node for node in nodes if isinstance(node, ast.Call)]
    fields = {node.slice.value for node in nodes if isinstance(node, ast.Subscript)
              and isinstance(node.ctx, ast.Load) and isinstance(node.slice, ast.Constant)}
    hidden = {id(text) for call in calls if called(call) == "_refuse" for text in texts(call.args)}
    found = {text.value for text in texts(nodes)
             if CODE.fullmatch(text.value) and id(text) not in hidden}
    placed = [key for call in calls if called(call) == "_applying" for part in call.args
              if isinstance(part, ast.Dict) for key in part.keys if key is not None]
    placed += [part for call in calls for part in (
        call.args if called(call) in ("refuse", "inconclusive", "unknown", "warn", "add", "_Damaged")
        else call.args[1:] if called(call) == "Stop" else [])]
    placed += [side for part in placed if isinstance(part, ast.IfExp)
               for side in (part.body, part.orelse)]
    return (found - fields) | {text.value for text in texts(placed) if WORD.fullmatch(text.value)}


def built_codes(tree: ast.Module) -> set[str]:
    """Return the templates of all codes that a module puts together."""
    return {name for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)
            if re.fullmatch(r"(?=.*[a-z])(?=.*_)[a-z_{}]+", name := template(node))}


def coverage_codes() -> set[str]:
    """Return the reasons of all gaps that a check of the obligations can record."""
    import obligation_coverage as coverage
    tree = syntax("obligation_coverage.py")
    functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    giving = [node for node in functions if node.name in (
        "resolve", "_authority_reason", "_reservation_reason", "_open_reason") or any(
        isinstance(part, ast.Call) and called(part) == "_gap" for part in ast.walk(node))]
    places = [part for node in giving for item in ast.walk(node) for part in (
        [item.value] if isinstance(item, ast.Return) and item.value
        else item.args[:1] if isinstance(item, ast.Call) and called(item) == "_gap" else [])]
    parts = [part for place in places for part in (
        place.elts if isinstance(place, ast.Tuple) else (place.body, place.orelse)
        if isinstance(place, ast.IfExp) else (place,))]
    parts = [part for part in parts for part in ((part.body, part.orelse) if isinstance(
        part, ast.IfExp) else (part,))]
    names = {getattr(coverage, part.id, None) for part in parts if isinstance(part, ast.Name)}
    return {name for name in {*names, *(text.value for text in texts(parts)),
                              *coverage._SECTION_REASONS.values()}
            if isinstance(name, str)} | {
        f"review_{state}" for state in coverage._LIST_STATES if state != "independent"}


def passed_codes() -> dict[str, set[str]]:
    """Return the codes that the readers take over from each module of another part."""
    import economics_ledger
    import economics_view  # noqa: F401
    import economics_decision
    import retro_delivery
    import usage_telemetry_outcomes
    return {
        "retro_events": {text.value for node in ast.walk(syntax("retro_events.py"))
                         if isinstance(node, ast.FunctionDef) and node.name in (
                             "snapshot", "_load", "_check_references", "_load_proof",
                             "_read_named", "_read") for call in ast.walk(node)
                         if isinstance(call, ast.Call) and called(call) == "_Refusal"
                         for text in texts(call.args[:1])},
        "retro_delivery": {*retro_delivery._INPUT_GAPS, *retro_delivery._REPORT_GAPS},
        "economics_ledger": set(economics_ledger.FLAG_KINDS),
        "usage_telemetry_outcomes": set(usage_telemetry_outcomes.GAP_STATES),
        "obligation_coverage": coverage_codes(),
        "golden_report": set(economics_decision.VERDICT_REASONS)}


def every_code() -> set[str]:
    """Return every reason that an operation or the command can give, from the source."""
    trees = [syntax(f"retro_{part}.py") for part in PARTS]
    built = {"{}_missing": {"report_missing", "coverage_missing"},
             "trial_{}": {f"trial_{state}" for state in assessment.OPEN_STATES}}
    kinds = {kind for kinds in review.OPERATIONS.values() for kind in kinds}
    shell = {text.value for node in ast.walk(syntax("retro-review.py"))
             if isinstance(node, ast.Call) and called(node) in ("Stop", "_note")
             for text in texts(node.args)}
    found = own_codes(*trees) - NO_CODES - kinds - {
        *summary.STATUSES, *triage.ACTIONS.values()}
    return found.union(shell, *passed_codes().values(), *(
        built[name] for tree in trees for name in built_codes(tree)))


class ReasonTests(TextCase):
    """The guide explains every reason code that somebody can see, and no other one."""

    path = GUIDE
    HEADING = "## Reason codes"

    def rows(self) -> list[tuple[list[str], str, str]]:
        """Return the codes, the meaning and the way on of every row."""
        found = []
        for line in re.findall(r"(?m)^\| `[a-z0-9_-]+`.*\|$", section(self.text, self.HEADING)):
            names, meaning, way = [cell.strip() for cell in line.split("|")[1:-1]]
            self.assertRegex(names, r"\A`[a-z0-9_-]+`(, `[a-z0-9_-]+`)*\Z")
            found.append((re.findall(r"`([a-z0-9_-]+)`", names), meaning, way))
        return found

    def test_every_code_has_exactly_one_row(self) -> None:
        listed = [name for names, *_ in self.rows() for name in names]
        self.assertEqual(sorted(name for name in set(listed) if listed.count(name) > 1), [])
        self.assertEqual(sorted(every_code() - set(listed)), [], "without a row")
        self.assertEqual(sorted(set(listed) - every_code()), [], "nothing gives them")

    def test_every_row_has_a_meaning_and_a_way_on(self) -> None:
        rows = self.rows()
        self.assertGreater(len(rows), 100)
        for names, meaning, way in rows:
            with self.subTest(names[0]):
                self.assertGreater(len(meaning.split()), 2)
                self.assertRegex(way, r"[A-Za-z]{2,}")

    def test_every_module_that_passes_codes_on_is_known(self) -> None:
        """A reader imports the module of another part inside its function."""
        found = {alias.name for part in ("review_records", "review_results")
                 for node in ast.walk(syntax(f"retro_{part}.py"))
                 if isinstance(node, ast.FunctionDef)
                 for item in ast.walk(node) if isinstance(item, ast.Import)
                 for alias in item.names}
        # The delivery report is imported at the top, and the view only prepares the report.
        self.assertEqual(found - {"economics_view"}, passed_codes().keys() - {"retro_delivery"})

    def test_new_code_is_found_wherever_it_stands(self) -> None:
        for text in ('refuse(True, "new_code")', 'NEW = "new_code"', 'checks["new_code"] = True',
                     'found = _applying({"new_code": True})', 'x = {"a": "new_code"}',
                     'gaps.add("new_code")', 'raise Stop("refused", "new_code")',
                     'names = [("new_code", 1)]'):
            with self.subTest(text):
                self.assertEqual(own_codes(ast.parse(text)), {"new_code"})
        self.assertEqual(own_codes(ast.parse('_applying({"new": True})\nrefuse(x, "late")')),
                         {"new", "late"})
        for text in ('gaps.add("late")', 'gaps.add("too-late")', 'inconclusive(x, "late")',
                     'inconclusive(x, "too-late")', 'refuse(x, "too-late")',
                     'gaps.add("late" if x else "too-late")', 'found.add("late")'):
            with self.subTest(text):
                codes = own_codes(ast.parse(text))
                self.assertTrue(codes and codes <= {"late", "too-late"}, codes)
                self.assertEqual(len(codes), text.count("late"))
        self.assertEqual(own_codes(ast.parse('gaps.add("a.field")\nrefuse(x == "word")')), set())
        self.assertEqual(own_codes(ast.parse('_refuse(x, "new_code")\nrow["new_field"]')), set())
        self.assertEqual(built_codes(ast.parse('f"{x}_late"\nf"{x} late"')), {"{}_late"})


del TextCase, CommandCase  # The loader would run the bases once more.

if __name__ == "__main__":
    unittest.main()
