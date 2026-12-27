#!/usr/bin/env python3
"""Closures of parallel deliveries on a moving base, with real sessions, worktrees and a simulated host.

The real helper finalizes each specification once. Every test starts from a copy of that result.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, replace
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from types import ModuleType
from typing import Any
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import delivery_closure
from delivery_controller import Checkpoints
from delivery_git import Pull, freeze
from delivery_knowledge import OPERATIONS
from delivery_locks import held_locks
from delivery_state import Binding, Blocked, Lease, file_digest
from delivery_workspace import save_workspace


def module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    sys.modules[name] = loaded
    spec.loader.exec_module(loaded)
    return loaded


WORK = module("closure_worktree_fixture", SCRIPTS / "check-finalization-worktree.py")
setUpModule = WORK.setUpModule
STATE, PROGRESS, DECISIONS, SPECS = WORK.STATE, WORK.PROGRESS, WORK.DECISIONS, WORK.SPECS
GUIDE = ".ai/README.md"
ORIGIN, ORIGIN_URL, REPOSITORY = "example/delivery", "https://github.com/example/delivery.git", 12
MERGED_AT = "2026-12-26T00:00:00Z"
LIMIT = 60
# The hook decisions that stop no command.
UNASKED = ("allow", "not_applicable")
REVIEWER = "independent closure reviewer"
FIELDS = {"branch", "parent", "tree", "head", "number", "state", "replacements", "review", "superseded_at"}


class Specification:
    """The names of one specification in every place that they appear."""

    def __init__(self, number: str, name: str, decision: str) -> None:
        self.stem = f"{number}-{name}"
        self.name, self.number, self.decision = name, number, decision
        self.spec = f".ai/specs/{self.stem}.md"
        self.task = f".ai/tasks/todo/task-{self.stem}"
        self.archived_spec = f".ai/specs/completed/{self.stem}.md"
        self.archived_task = f".ai/tasks/completed/task-{self.stem}"
        self.record = f".ai/finalization-records/task-{self.stem}.json"
        self.home, self.closure = f"spec/{self.stem}", f"docs/close-{self.stem}"
        self.done = f"task-{self.stem} | completed: 2026-12-26"
        self.log = f"- **2026-12-26 — Delivery {number}.** Done."
        self.row = f"| {decision} | {name} | Accepted | 2026-12-26 | {decision}-{name}.md |"
        self.listed = f"| {number} | [{name}](completed/{self.stem}.md) |"

    def deltas(self) -> list[dict[str, Any]]:
        section = {"section": "## Done", "key": f"task-{self.stem}"}
        active = {"section": "## Active", "key": self.number}
        return [WORK.delta("done", STATE, "upsert-entry", section, self.done),
                WORK.delta("log", PROGRESS, "insert-entry", "## Log", self.log),
                WORK.delta("decision", DECISIONS, "insert-entry", "end", self.row),
                WORK.delta("listed", SPECS, "upsert-entry", active,
                           self.listed.replace("completed/", ""))]


FIRST, SECOND = Specification("044", "alpha", "0002"), Specification("045", "beta", "0003")


class ClosureFixture(WORK.HelperFixture):
    """The finished Finalization of a specification, which waits in its worktree for the closure."""

    stage = "finished"
    specifications = (FIRST,)

    # Construction

    def setUp(self) -> None:
        super().setUp()
        self.select(FIRST)
        self.git(self.project, "remote", "set-url", "origin", ORIGIN_URL)

    def select(self, chosen: Specification) -> None:
        """Let the inherited helpers work for one of the specifications."""
        self.chosen = chosen
        self.worktree = self.project / ".worktrees" / chosen.stem
        self.task = self.worktree / chosen.task

    def build(self) -> None:
        self.write(self.work, {"home/.keep": "", "config/orchestrail/projects": f"{self.project}\n"})
        self.author.mkdir(parents=True)
        self.git(self.author, "init", "-q", "--template=", "-b", "main")
        self.identify(self.author)
        self.commit(self.author, "chore: establish baseline", WORK.FILES)
        self.git(self.work, "clone", "-q", "--template=", "--bare", str(self.author), str(self.origin))
        self.git(self.author, "remote", "add", "origin", str(self.origin))
        self.git(self.work, "clone", "-q", "--template=", str(self.origin), str(self.project))
        self.identify(self.project)
        self.write(self.common, {"info/exclude": "/.worktrees/\n"})
        delivered = [self.develop(chosen) for chosen in self.specifications]
        pinned = self.git(self.project, "rev-parse", "origin/main")
        for chosen, delivery in zip(self.specifications, delivered, strict=True):
            self.select(chosen)
            self.delivery = replace(delivery, integration=pinned)
            finished = self.finalize()
            self.accept(chosen, delivery, finished)
        # The bare repository refuses what the host must never receive.
        for key in ("receive.denyNonFastForwards", "receive.denyDeletes"):
            self.git(self.origin, "config", key, "true")

    def develop(self, chosen: Specification) -> Any:
        """Merge the branch of one specification, whose stack records changes of shared files as deltas."""
        self.select(chosen)
        base = self.git(self.project, "rev-parse", "origin/main")
        self.git(self.project, "worktree", "add", "-q", "--no-track", "-b", chosen.home, str(self.worktree), base)
        save_workspace(self.common, {
            "schema_version": 1, "spec": chosen.spec, "base": "main", "base_tip": base, "state": "ready",
            "path": str(self.worktree), "home_branch": chosen.home, "created_by_run": True,
            "created_at": "2026-12-26T00:00:00Z", "removed_at": None, "setup": None})
        branch = f"feat/{chosen.name}"
        self.git(self.worktree, "switch", "-q", "--no-track", "-c", branch, base)
        first = self.commit(self.worktree, "feat: deliver product", {
            f"product-{chosen.name}": f"{branch}\n",
            chosen.spec: "# Delivery\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Preserve product scope.\n",
            f"{chosen.task}/plan.md": ("## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n"
                                       "| T-01 | Deliver | — | reviewed |\n"),
            f"{chosen.task}/T-01-deliver/description.md": "## Goal\nDeliver product.\n",
            f"{chosen.task}/knowledge-deltas.json": json.dumps({"schema_version": 1, "entries": chosen.deltas()})})
        state = self.state(branch, base, first)
        state = state.replace(WORK.SPEC, chosen.spec).replace("target_files: product", f"target_files: product-{chosen.name}")
        last = self.commit(self.worktree, "docs: record delivery", {f"{chosen.task}/state.md": state})
        self.git(self.worktree, "push", "-q", "origin", branch)
        self.git(self.author, "pull", "-q", "--ff-only", "origin", "main")
        self.git(self.author, "fetch", "-q", "origin", branch)
        self.git(self.author, "merge", "-q", "--no-ff", "-m", f"merge: integrate {branch}", "FETCH_HEAD")
        self.git(self.author, "push", "-q", "origin", "main")
        self.git(self.project, "fetch", "-q", "origin")
        return WORK.Delivery(branch, base, (first, last), self.git(self.project, "rev-parse", "origin/main"))

    def finalize(self) -> dict[str, Any]:
        recorded = self.execute(self.prepare())
        rendered = self.succeed("rendered", self.checkpoint("render", recorded))
        self.attest(self.changed())
        accepted = self.succeed("recorded", self.checkpoint("knowledge", rendered))
        archived = self.succeed("archived", self.checkpoint("archive", accepted))
        return self.succeed("complete", self.checkpoint("finish", archived))

    def accept(self, chosen: Specification, delivery: Any, finished: dict[str, Any]) -> None:
        """Write the record of the delivery up to its closure, as its earlier sessions would have done."""
        self.git(self.project, "remote", "set-url", "origin", ORIGIN_URL)
        root = self.worktree
        original = self.git(root, "show", f"{delivery.commits[0]}:{chosen.spec}") + "\n"
        binding = Binding(root, self.common, ORIGIN, chosen.spec, "main", delivery.base, WORK.digest(original), None,
                          REPOSITORY)
        number = 1 if chosen is FIRST else 2
        pull = Pull(ORIGIN, number, "main", delivery.branch, delivery.tip, "open", False)
        target, _ = self.git(root, "rev-parse", f"{delivery.integration}^1", f"{delivery.integration}^2").split()
        with Lease(binding) as lease:
            lease.begin("draft", {"spec": chosen.spec})
            lease.accept("draft", {"reviewed_digest": binding.original_digest})
            lease.begin("development", {"spec": chosen.spec, "reviewed_digest": binding.original_digest})
            lease.accept("development", {"task": str(self.task), "readiness": {}, "stack": [
                asdict(entry) for entry in freeze(root, ORIGIN, "main", [(pull, delivery.base)])]})
            lease.begin("integration", {"number": number, "head": pull.head, "original_base": "main",
                                        "destination": "main", "target_tip": target, "expected_tree":
                                        self.git(root, "rev-parse", f"{delivery.integration}^{{tree}}")})
            merged = replace(pull, state="merged", merge_commit=delivery.integration, merged_at=MERGED_AT)
            lease.accept("integration", {**asdict(merged), "accepted_target": delivery.integration})
            controller = Checkpoints(binding, lease)
            controller.begin_finalization()
            controller.accept_finalization(finished)
        self.git(self.project, "remote", "set-url", "origin", str(self.origin))

    def move_base(self, files: dict[str, str | None]) -> str:
        """Let somebody else change the base branch, and fetch it. Return the new tip."""
        self.git(self.author, "pull", "-q", "--ff-only", "origin", "main")
        for path in [path for path, content in files.items() if content is None]:
            self.git(self.author, "rm", "-q", "--", path)
        self.write(self.author, {path: content for path, content in files.items() if content is not None})
        self.git(self.author, "add", "--", ".")
        self.git(self.author, "commit", "-q", "-m", "chore: change the base")
        self.git(self.author, "push", "-q", "origin", "main")
        return self.fetch()

    def fetch(self) -> str:
        self.git(self.project, "fetch", "-q", str(self.origin), "main:refs/remotes/origin/main")
        return self.live()

    def live(self) -> str:
        return self.git(self.project, "rev-parse", "refs/remotes/origin/main")

    def live_text(self, path: str) -> str:
        return self.git(self.project, "show", f"{self.live()}:{path}") + "\n"

    def other_run(self) -> str:
        """Let another run close its specification. It also links to the active specification of this one."""
        progress = self.live_text(PROGRESS).replace("## Log\n\n", f"## Log\n\n{SECOND.log}\n\n")
        decisions = self.live_text(DECISIONS).replace("\n\nSuperseded", f"\n{SECOND.row}\n\nSuperseded")
        guide = (f"# Guide\n\n- [Plan](tasks/todo/task-{FIRST.stem}/plan.md)\n- [Alpha](specs/{FIRST.stem}.md)\n"
                 f"- [Beta](specs/completed/{SECOND.stem}.md)\n")
        return self.move_base(
            {STATE: self.live_text(STATE) + f"\n{SECOND.done}\n", PROGRESS: progress, DECISIONS: decisions,
             SPECS: self.live_text(SPECS) + f"{SECOND.listed}\n", GUIDE: guide,
             SECOND.archived_spec: "# Beta\n", f"{SECOND.archived_task}/plan.md": "# Plan\n"})

    # The simulated host

    def hosted(self) -> dict[int, Pull]:
        path = self.work / "host.json"
        rows = json.loads(path.read_text()) if path.exists() else []
        return {row["number"]: Pull(**row) for row in rows}

    def host(self, pull: Pull) -> Pull:
        pulls = {**self.hosted(), pull.number: pull}
        (self.work / "host.json").write_text(json.dumps([asdict(row) for row in pulls.values()]))
        return pull

    def opened(self, branch: str) -> Pull:
        """Return the open pull request of a pushed branch, or open one."""
        for pull in self.hosted().values():
            if pull.branch == branch:
                return pull
        head = self.git(self.origin, "rev-parse", f"refs/heads/{branch}")
        return self.host(Pull(ORIGIN, 10 + len(self.hosted()), "main", branch, head, "open", False))

    def land(self, number: int) -> Pull:
        """Merge an open pull request into the live base, as the host does."""
        pull = self.hosted()[number]
        self.assertEqual("open", pull.state)
        target = self.git(self.origin, "rev-parse", "refs/heads/main")
        tree = self.git(self.origin, "merge-tree", "--write-tree", target, pull.head)
        merge = self.git(self.origin, "-c", "user.name=Host", "-c", "user.email=host@example.invalid",
                         "commit-tree", tree, "-p", target, "-p", pull.head, "-m", f"Merge pull request #{number}")
        self.git(self.origin, "update-ref", "refs/heads/main", merge, target)
        self.fetch()
        return self.host(replace(pull, state="merged", merge_commit=merge, merged_at=MERGED_AT))

    # Sessions and records

    def session(self) -> Session:
        """Open a session that continues the delivery of the selected specification."""
        process = subprocess.Popen(
            [sys.executable, "-B", str(SCRIPTS / "delivery-session.py"), "--root", str(self.worktree), "--spec",
             self.chosen.spec, "--base", "main", "--origin", ORIGIN_URL, "--target-tip", self.live(),
             "--repository-id", str(REPOSITORY), "--resume"],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.environment())
        session = Session(process)
        self.addCleanup(session.kill)
        opened = session.answer()
        self.assertTrue(opened["ok"], opened)
        return session

    def record_file(self) -> Path:
        for path in (self.common / "orchestrail-delivery").glob("*.json"):
            if json.loads(path.read_bytes())["identity"]["spec"] == self.chosen.spec:
                return path
        raise AssertionError(f"no delivery record of {self.chosen.spec}")

    def record(self) -> dict[str, Any]:
        return json.loads(self.record_file().read_bytes())

    def attempts(self) -> list[dict[str, Any]]:
        return self.record()["closure_attempts"]

    def refused(self, session: Session, action: str, *parts: str, code: str | None = None, **request: Any) -> None:
        """Expect a refusal that names all parts and leaves the record as it was."""
        before = self.record_file().read_bytes()
        reply = session.send(action, **request)
        self.assertFalse(reply["ok"], reply)
        self.assertEqual(code, reply.get("code"), reply)
        for part in parts:
            self.assertIn(part, reply["error"])
        self.assertEqual(before, self.record_file().read_bytes())

    # The caller of a session, which does the Git and host operations of a closure

    def run_command(self, *command: str) -> None:
        """Run a Git command of the closure in the worktree. The hook has to allow it without a question."""
        self.assertIn(self.decision(shlex.join(command)), UNASKED, command)
        actual = [str(self.origin) if word == "origin" else word for word in command[1:]]
        self.git(self.worktree, *actual)

    def commit_first(self, session: Session) -> dict[str, Any]:
        """Commit the first closure on the pinned tip, with actions that exist without any rebuild."""
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        paths = [row["path"] for row in session.ask("begin-closure", target_tip=pinned)]
        branch = self.chosen.closure
        session.ask("reserve-closure-branch", branch=branch, target_tip=pinned)
        self.run_command("git", "switch", "-q", "-c", branch)
        self.run_command("git", "add", "--", *paths)
        session.ask("verify-staged-closure")
        self.run_command("git", "commit", "-q", "-m", "docs: archive the delivery")
        step = {"branch": branch}
        self.do_record(session, step)
        return step

    def do_rebuild(self, session: Session, step: dict[str, Any]) -> None:
        planned = session.ask("rebuild-closure", target_tip=self.live())
        self.assertEqual("planned", planned["status"], planned)

    def do_create(self, session: Session, step: dict[str, Any]) -> None:
        self.run_command("git", "switch", "-q", "--no-track", "-c", step["branch"], step["parent"])

    def do_clear(self, session: Session, step: dict[str, Any]) -> None:
        self.run_command("git", "restore", "--source=HEAD", "--staged", "--worktree", "--", *step["paths"])

    def do_write(self, session: Session, step: dict[str, Any]) -> None:
        self.assertEqual(step["branch"], self.git(self.worktree, "branch", "--show-current"))
        self.run_command("git", "restore", f"--source={step['tree']}", "--staged", "--worktree", "--", *step["paths"])
        session.ask("verify-staged-closure")

    def review(self, subject: str, **fields: str) -> dict[str, str]:
        return {"observed_at": WORK.moment(), "provenance": REVIEWER, "subject": subject, "result": "pass", **fields}

    def do_review(self, session: Session, step: dict[str, Any]) -> None:
        session.ask("accept-closure-review", review=self.review(step["tree"]))

    def do_commit(self, session: Session, step: dict[str, Any]) -> None:
        self.run_command("git", "commit", "-q", "-m", "docs: archive the delivery on the moved base")

    def do_record(self, session: Session, step: dict[str, Any]) -> None:
        head = self.git(self.worktree, "rev-parse", f"refs/heads/{step['branch']}")
        session.ask("accept-closure-commit", branch=step["branch"], head=head)

    def do_publish(self, session: Session, step: dict[str, Any], *, answered: bool = True) -> None:
        self.run_command("git", "push", "-q", "origin", step["branch"])
        pull = self.opened(step["branch"])
        if answered:
            session.ask("plan-closure", pull=asdict(pull), target_tip=self.live())

    def do_close(self, session: Session, step: dict[str, Any], *, answered: bool = True) -> None:
        self.assertIn(self.decision(f"gh pr close {step['number']}"), UNASKED)
        pull = self.host(replace(self.hosted()[step["number"]], state="closed"))
        if answered:
            session.ask("accept-superseded-closure", pull=asdict(pull))

    def request(self, session: Session, pull: Pull) -> dict[str, Any]:
        tip = self.live()
        policy = {"repository": ORIGIN, "repository_id": REPOSITORY, "target": "main", "target_tip": tip,
                  "allow_merge_commit": True, "linear_history": False, "strict_up_to_date": False,
                  "auto_delete_heads": False}
        return session.send("begin-publication", pull=asdict(pull), target_tip=tip, policy=policy)

    def do_merge(self, session: Session, step: dict[str, Any] | None = None) -> None:
        self.assertTrue(session.ask("acquire-integration")["acquired"])
        planned, live = self.record()["intent"]["merge"], self.live()
        if planned["tip"] != live:
            tree = self.git(self.project, "merge-tree", "--write-tree", live, planned["head"])
            session.ask("replan-merge", target_tip=live, verified_tree=tree)
        reply = self.request(session, self.hosted()[planned["number"]])
        self.assertTrue(reply["ok"], reply)
        merged = self.land(planned["number"])
        session.ask("reconcile-publication", pull=asdict(merged), target_tip=self.live())

    def follow(self, session: Session, *, before: str | None = None, after: str | None = None) -> dict[str, Any]:
        """Do the steps that the session names: up to one of them, through one of them, or to the end."""
        step: dict[str, Any] = {}
        while self.record()["stage"] == "closure":
            step = session.ask("closure-step")
            if step["step"] == before:
                break
            getattr(self, f"do_{step['step']}")(session, step)
            if step["step"] == after:
                break
        return step

    # The same caller, which knows no Git command itself and runs only what a step names

    def named(self, session: Session, expected: str) -> dict[str, Any]:
        step = session.ask("closure-step")
        self.assertEqual(expected, step["step"], step)
        return step

    def run_named(self, session: Session, step: dict[str, Any]) -> None:
        """Run the command of a step, and tell the session what the host answered."""
        command = step.get("command")
        self.assertIsInstance(command, list, f"the step {step['step']} names no command")
        if command[0] == "git":
            self.run_command(*command)
        else:
            self.assertIn(self.decision(shlex.join(command)), UNASKED, command)
            self.assertEqual(["gh", "pr", "close", str(step["number"])], command[:4])
            pull = self.host(replace(self.hosted()[step["number"]], state="closed"))
            session.ask("accept-superseded-closure", pull=asdict(pull))
        if step["step"] == "publish":
            session.ask("plan-closure", pull=asdict(self.opened(step["branch"])), target_tip=self.live())

    def drive(self, session: Session, *, before: str | None = None) -> list[str]:
        """Complete the closure with the named commands. No step may be named twice in a row."""
        done: list[str] = []
        while self.record()["stage"] == "closure":
            step = session.ask("closure-step")
            self.assertNotEqual(done[-1:], [step["step"]], step)
            if step["step"] == before:
                break
            if step["step"] in ("review", "record", "rebuild", "merge"):
                self.assertIsNone(step.get("command"), step)
                getattr(self, f"do_{step['step']}")(session, step)
            else:
                self.run_named(session, step)
            done.append(step["step"])
        return done

    def settle(self, session: Session, step: str) -> None:
        """Follow the refusals until a step is named, with exactly the commands that they show in backticks."""
        for number in range(1, 5):
            reply = session.send("closure-step")
            if reply["ok"]:
                self.assertEqual(step, reply["result"]["step"], reply)
                return
            commands = re.findall(r"`(git [^`]+)`", reply["error"])
            self.assertTrue(commands, f"the refusal names no command: {reply['error']}")
            for command in commands:
                self.run_command(*shlex.split(command.replace("<new name>", f"kept-{number}")))
        self.fail(f"the refusals do not end: {reply['error']}")

    def assert_reachable(self, commit: str) -> None:
        self.assertTrue(self.git(self.project, "for-each-ref", "--contains", commit), f"no ref keeps {commit}")

    def hook(self, *lines: str) -> Path:
        """Install a hook that takes part in the next commit."""
        self.write(self.common, {"hooks/pre-commit": "\n".join(("#!/bin/sh", "set -e", *lines, ""))})
        path = self.common / "hooks/pre-commit"
        path.chmod(0o755)
        return path

    def assert_unlocked(self) -> None:
        self.assertNotIn("integration", [row["type"] for row in held_locks(self.common)])

    def assert_locked(self) -> None:
        self.assertIn("integration", [row["type"] for row in held_locks(self.common)])

    def stage_only(self, path: str, text: str) -> None:
        """Put a text into the index and leave the file as it is."""
        file = self.worktree / path
        kept = file.read_bytes()
        file.write_text(text)
        self.git(self.worktree, "add", "--", path)
        file.write_bytes(kept)

    # Results

    def texts(self, commit: str, path: str) -> list[str]:
        """The lines with text of a file in a commit or tree."""
        return [line for line in self.git(self.project, "show", f"{commit}:{path}").splitlines() if line.strip()]

    def entries(self, commit: str) -> dict[str, str]:
        rows = self.git(self.project, "ls-tree", "-r", commit).splitlines()
        return {path: fields for fields, path in (row.split("\t", 1) for row in rows)}

    def assert_archived(self, commit: str, chosen: Specification) -> None:
        """The base holds the archived files of a delivery, and none of them at its earlier place."""
        entries = self.entries(commit)
        names = {path.removeprefix(f"{chosen.archived_task}/") for path in entries
                 if path.startswith(f"{chosen.archived_task}/")}
        self.assertEqual({"T-01-deliver/description.md", "knowledge-deltas.json", "plan.md", "state.md"}, names)
        self.assertLessEqual({chosen.archived_spec, chosen.record}, entries.keys())
        self.assertFalse([path for path in entries if path == chosen.spec or path.startswith(f"{chosen.task}/")])
        self.assertIn("- finalization: complete", self.texts(commit, f"{chosen.archived_task}/state.md"))

    def assert_links_resolve(self, commit: str) -> None:
        entries = self.entries(commit)
        directories = {parent.as_posix() for path in entries for parent in Path(path).parents}
        links = [os.path.normpath(Path(path).parent / target) for path in (STATE, SPECS, GUIDE) if path in entries
                 for target in re.findall(r"\]\(([^)]+)\)", "\n".join(self.texts(commit, path)))]
        self.assertTrue(links)
        self.assertLessEqual(set(links), entries.keys() | directories)

    def assert_entries(self, commit: str) -> None:
        """Both deliveries have all their entries: the second one closed first and stands below in the log."""
        waiting = WORK.OTHER_ENTRY
        self.assertEqual(["# State", "## Active Tasks", waiting, "## Done", "task-first | completed: 2026-12-01",
                          SECOND.done, FIRST.done], self.texts(commit, STATE))
        self.assertEqual(["# Progress", "## Log", FIRST.log, SECOND.log, "- **2026-12-01 — First delivery.** Done."],
                         self.texts(commit, PROGRESS))
        self.assertEqual(["| 0001 | First | Accepted | 2026-12-01 | 0001-first.md |", SECOND.row, FIRST.row,
                          "Superseded records stay listed."], self.texts(commit, DECISIONS)[3:])
        self.assertEqual(["| 001 | first.md |", SECOND.listed, FIRST.listed], self.texts(commit, SPECS)[4:])

    def assert_attempts(self, *expected: tuple[str, int | None]) -> list[dict[str, Any]]:
        """Compare state and pull request of all attempts; the last one is the closure that was merged."""
        record = self.record()
        attempts, receipt = record["closure_attempts"], record["receipts"][-1]
        self.assertEqual("complete", record["stage"])
        self.assertEqual(list(expected), [(row["state"], row["number"]) for row in attempts])
        self.assertEqual(len({row["branch"] for row in attempts}), len(attempts))
        for row in attempts:
            self.assertEqual(FIELDS, set(row))
            self.assertEqual(row["state"] == "superseded", row["superseded_at"] is not None)
            if row["head"] is not None:
                shown = self.git(self.project, "log", "-1", "--format=%P %T", row["head"])
                self.assertEqual(f"{row['parent']} {row['tree']}", shown)
        merged = attempts[-1]
        self.assertEqual((merged["branch"], merged["head"], merged["number"]),
                         tuple(receipt["evidence"][name] for name in ("branch", "head", "number")))
        return attempts


class Session:
    """The caller of one open session process."""

    def __init__(self, process: subprocess.Popen[str]) -> None:
        self.process = process

    def answer(self) -> dict[str, Any]:
        line = self.process.stdout.readline()
        return json.loads(line) if line else {"ok": False, "error": self.process.stderr.read()}

    def send(self, action: str, **request: Any) -> dict[str, Any]:
        self.process.stdin.write(json.dumps({"action": action, **request}) + "\n")
        self.process.stdin.flush()
        return self.answer()

    def ask(self, action: str, **request: Any) -> Any:
        reply = self.send(action, **request)
        if not reply["ok"]:
            raise AssertionError(f"{action} was refused: {reply}")
        return reply["result"]

    def kill(self) -> None:
        self.process.kill()
        self.process.communicate(timeout=LIMIT)


class FirstClosure(ClosureFixture):
    """The closure that is committed on the pinned tip, before the base moves over its paths."""

    def published(self) -> Session:
        """Open the pull request of the first closure and plan its merge."""
        session = self.session()
        self.do_publish(session, self.commit_first(session))
        return session

    def test_a_base_change_outside_the_closure_publishes_the_first_commit(self) -> None:
        session = self.session()
        step = self.commit_first(session)
        self.move_base({"elsewhere": "changed\n"})
        self.refused(session, "rebuild-closure", "closure paths", target_tip=self.live())
        self.assertEqual("publish", self.follow(session, before="publish")["step"])
        self.do_publish(session, step)
        self.follow(session)
        attempt, = self.assert_attempts(("published", 10))
        self.assertEqual((FIRST.closure, None), (attempt["branch"], attempt["review"]))
        self.assert_archived(self.live(), FIRST)

    def test_the_first_closure_is_committed_on_the_pinned_tip_before_a_rebuild(self) -> None:
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        session.ask("begin-closure", target_tip=pinned)
        moved = self.move_base({"elsewhere": "changed\n"})
        self.refused(session, "reserve-closure-branch", "pinned", branch=FIRST.closure, target_tip=moved)
        self.refused(session, "rebuild-closure", "first closure", target_tip=moved)
        session.ask("reserve-closure-branch", branch=FIRST.closure, target_tip=pinned)
        self.refused(session, "rebuild-closure", "first closure", target_tip=self.other_run())
        attempt, = self.attempts()
        self.assertEqual((FIRST.closure, pinned, "planned", None),
                         tuple(attempt[name] for name in ("branch", "parent", "state", "head")))

    def test_a_pending_merge_refuses_a_rebuild(self) -> None:
        session = self.published()
        session.ask("acquire-integration")
        self.assertTrue(self.request(session, self.hosted()[10])["ok"])
        self.refused(session, "rebuild-closure", "pending provider effect", target_tip=self.other_run())

    def test_a_closure_of_an_earlier_version_is_finished(self) -> None:
        self.published().kill()
        record = self.record()
        record.pop("closure_attempts", None)
        self.record_file().write_text(json.dumps(record))
        self.move_base({"elsewhere": "changed\n"})
        self.do_merge(self.session())
        self.assertEqual("complete", self.record()["stage"])
        self.assert_archived(self.live(), FIRST)

    def test_the_text_of_the_first_closure_is_not_replaced(self) -> None:
        """Its knowledge was attested before Finalization finished."""
        session = self.session()
        self.commit_first(session)
        self.refused(session, "rebuild-closure", "closure paths", target_tip=self.live(), replacements=[])

    def test_a_direct_edit_of_a_shared_file_stops_a_rebuild(self) -> None:
        """An edit that no recorded change contains would be lost on another base."""
        path = self.worktree / PROGRESS
        path.write_text(path.read_text() + "\n- A note without a recorded change.\n")
        record = self.record()
        for row in record["receipts"][-1]["evidence"]["knowledge_changes"]:
            if row["path"] == PROGRESS:
                row["after_sha256"] = file_digest(path)
        self.record_file().write_text(json.dumps(record))
        session = self.session()
        self.commit_first(session)
        self.refused(session, "rebuild-closure", PROGRESS, target_tip=self.other_run())

    def test_finalization_answers_after_its_closure_is_committed(self) -> None:
        journal, = (self.worktree / ".ai/context/finalization").glob("*/journal.json")
        before = journal.read_bytes()
        session = self.session()
        home = self.git(self.worktree, "rev-parse", FIRST.home)

        def assert_answers() -> None:
            self.git(self.project, "remote", "set-url", "origin", str(self.origin))
            self.evidence_file()
            inspected = self.succeed("ready", self.call("inspect"))
            self.assertEqual("complete", inspected["outcomes"]["archival"])
            finished = self.succeed("complete", self.checkpoint("finish", inspected))
            self.assertTrue(finished["complete"])
            self.assertEqual(before, journal.read_bytes())
            self.git(self.project, "remote", "set-url", "origin", ORIGIN_URL)

        self.commit_first(session)
        assert_answers()
        self.other_run()
        self.follow(session, after="record")
        assert_answers()
        self.assertEqual(home, self.git(self.worktree, "rev-parse", FIRST.home))


    def test_the_steps_of_the_first_closure_are_named(self) -> None:
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        paths = [row["path"] for row in session.ask("begin-closure", target_tip=pinned)]
        session.ask("reserve-closure-branch", branch=FIRST.closure, target_tip=pinned)

        def step() -> str:
            answer = session.ask("closure-step")
            self.assertEqual((FIRST.closure, pinned, paths, None),
                             tuple(answer[name] for name in ("branch", "parent", "paths", "number")))
            return answer["step"]

        self.assertEqual("create", step())
        self.run_command("git", "switch", "-q", "-c", FIRST.closure)
        self.assertEqual("write", step())
        self.run_command("git", "add", "--", *paths)
        self.assertEqual("commit", step())
        self.run_command("git", "commit", "-q", "-m", "docs: archive the delivery")
        self.assertEqual("record", step())
        self.do_record(session, {"branch": FIRST.closure})
        self.assertEqual("publish", step())

    def test_only_reading_finalization_commands_answer_on_the_closure_branch(self) -> None:
        self.commit_first(self.session())
        self.git(self.project, "remote", "set-url", "origin", str(self.origin))
        self.evidence_file()
        inspected = self.succeed("ready", self.call("inspect"))
        self.assertEqual([], inspected["actions"])
        self.assert_guarded()
        journal, = (self.worktree / ".ai/context/finalization").glob("*/journal.json")
        before = journal.read_bytes()
        for command in ("prepare", "record", "render", "knowledge", "archive"):
            with self.subTest(command=command):
                self.blocked(self.checkpoint(command, inspected), "checkout-unowned")
        for revision in ("HEAD", f"{inspected['repositories'][0]['integration']['tip']}^"):
            with self.subTest(checkout=revision):
                self.git(self.worktree, "switch", "-q", "--detach", revision)
                self.assertEqual("blocked", self.call("inspect")["status"])
        self.git(self.worktree, "switch", "-q", FIRST.closure)
        document = json.loads(before)
        document["complete"] = False
        journal.write_text(json.dumps(document))
        self.blocked(self.call("inspect"), "checkout-unowned")


class OvertakenFixture(ClosureFixture):
    """An open closure pull request, after another run closed its specification on the base."""

    stage = "overtaken"

    def build(self) -> None:
        saved = WORK.ROOT / "finished"
        if saved.exists():
            shutil.copytree(saved, self.work, symlinks=True)
            self.delivery = WORK.SAVED["finished"]
        else:
            super().build()
            shutil.copytree(self.work, saved, symlinks=True)
            WORK.SAVED["finished"] = self.delivery
        self.git(self.project, "remote", "set-url", "origin", ORIGIN_URL)
        self.select(FIRST)
        session = self.session()
        self.do_publish(session, self.commit_first(session))
        session.kill()
        self.other_run()

    def setUp(self) -> None:
        super().setUp()
        self.first = self.git(self.project, "rev-parse", FIRST.closure)
        journal, = (self.worktree / ".ai/context/finalization").glob("*/journal.json")
        self.journal, self.finished = journal, journal.read_bytes()

    def assert_closed(self) -> None:
        """The result of one rebuild, whatever interrupted it."""
        merged, first = self.live(), self.first
        self.assert_entries(merged)
        self.assert_archived(merged, FIRST)
        self.assert_links_resolve(merged)
        expected, actual = self.entries(first), self.entries(merged)
        for path in expected:
            if path.startswith((FIRST.archived_task, FIRST.archived_spec, FIRST.record)):
                self.assertEqual(expected[path], actual[path], path)
        self.assertEqual(self.finished, self.journal.read_bytes())
        self.assertEqual([(10, "closed"), (11, "merged")], [(row.number, row.state) for row in self.hosted().values()])
        attempts = self.assert_attempts(("superseded", 10), ("published", 11))
        self.assertEqual((FIRST.closure, first), (attempts[0]["branch"], attempts[0]["head"]))
        for attempt in attempts:
            self.assertEqual(attempt["head"], self.git(self.origin, "rev-parse", f"refs/heads/{attempt['branch']}"))


class OvertakenClosure(OvertakenFixture):
    """The rebuild of an overtaken closure and its interruptions."""

    def interrupted(self, step: str, *, answered: bool = True) -> None:
        """Kill the session after a step, or when it cannot learn its result, and continue in a new one."""
        session = self.session()
        if answered:
            self.follow(session, after=step)
        else:
            getattr(self, f"do_{step}")(session, self.follow(session, before=step), answered=False)
        session.kill()
        self.follow(self.session())
        self.assert_closed()

    def test_a_rebuilt_closure_holds_the_entries_and_files_of_both_runs(self) -> None:
        parent, earlier = self.live(), self.record()["intent"]
        self.follow(self.session())
        self.assert_closed()
        attempt, record = self.attempts()[-1], self.record()
        self.assertEqual((parent, "pass", REVIEWER, attempt["tree"]),
                         (attempt["parent"], *(attempt["review"][name] for name in ("result", "provenance", "subject"))))
        self.assertIn(earlier, record["superseded_plans"])

    def test_a_closure_killed_after_its_plan_is_completed(self) -> None:
        self.interrupted("rebuild")

    def test_a_closure_killed_after_its_branch_was_created_is_completed(self) -> None:
        self.interrupted("create")

    def test_a_closure_killed_after_its_files_were_written_is_completed(self) -> None:
        self.interrupted("write")

    def test_a_closure_killed_after_its_review_is_completed(self) -> None:
        self.interrupted("review")

    def test_a_closure_killed_before_its_commit_is_recorded_is_completed(self) -> None:
        self.interrupted("commit")

    def test_a_closure_killed_after_its_commit_is_completed(self) -> None:
        self.interrupted("record")

    def test_a_closure_killed_before_its_pull_request_is_recorded_is_completed(self) -> None:
        self.interrupted("publish", answered=False)

    def test_a_closure_killed_after_its_publication_is_completed(self) -> None:
        self.interrupted("publish")

    def test_a_closure_killed_before_the_earlier_pull_request_is_recorded_as_closed_is_completed(self) -> None:
        self.interrupted("close", answered=False)

    def test_a_closure_killed_after_the_earlier_pull_request_was_closed_is_completed(self) -> None:
        self.interrupted("close")

    def test_the_fourth_rebuild_of_one_invocation_stops_and_a_resumed_run_continues(self) -> None:
        session = self.session()
        for round_ in range(1, 4):
            self.assertEqual("merge", self.follow(session, before="merge")["step"])
            self.move_base({PROGRESS: self.live_text(PROGRESS) + f"\n- **Round {round_}.** Done.\n"})
        self.assertEqual("rebuild", self.follow(session, before="rebuild")["step"])
        session.ask("acquire-integration")
        self.refused(session, "rebuild-closure", code="base-moving", target_tip=self.live())
        self.assertNotIn("integration", [row["type"] for row in held_locks(self.common)])
        session.kill()
        self.follow(self.session())
        self.assert_attempts(("superseded", 10), ("superseded", 11), ("superseded", 12), ("superseded", 13),
                             ("published", 14))
        self.assertEqual([FIRST.log, SECOND.log], self.texts(self.live(), PROGRESS)[2:4])
        self.assertEqual([f"- **Round {round_}.** Done." for round_ in range(1, 4)],
                         self.texts(self.live(), PROGRESS)[-3:])

    def test_a_repeated_plan_for_one_tip_is_the_same_attempt(self) -> None:
        session, live = self.session(), self.live()
        planned = session.ask("rebuild-closure", target_tip=live)
        before = self.record_file().read_bytes()
        for _ in range(4):
            self.assertEqual(planned, session.ask("rebuild-closure", target_tip=live))
        self.assertEqual(before, self.record_file().read_bytes())

    def test_a_changed_file_of_the_specification_stops_the_rebuild(self) -> None:
        session, target = self.session(), self.live()
        cases = {"the specification": {FIRST.spec: self.live_text(FIRST.spec) + "\nAnother requirement.\n"},
                 "a removed file of the task": {f"{FIRST.task}/plan.md": None},
                 "a used archive path": {f"{FIRST.archived_task}/plan.md": "# Another plan\n"}}
        for label, files in cases.items():
            with self.subTest(change=label):
                moved = self.move_base(files)
                self.refused(session, "rebuild-closure", *files, target_tip=moved)
                self.assertEqual("rebuild", session.ask("closure-step")["step"])
                self.git(self.author, "revert", "--no-edit", "HEAD")
                self.git(self.author, "push", "-q", "origin", "main")
                self.fetch()
        self.refused(session, "rebuild-closure", target_tip=target)
        self.assertEqual("planned", session.ask("rebuild-closure", target_tip=self.live())["status"])

    def replacement(self, subject: str = "0" * 64, **review: str) -> dict[str, Any]:
        change = {key: value for key, value in FIRST.deltas()[2].items() if key != "source_step"}
        return {**change, "after": FIRST.row.replace("0002", "0005"), "review": self.review(subject, **review)}

    def test_a_conflict_on_the_live_base_needs_a_reviewed_replacement(self) -> None:
        taken = "| 0002 | Taken | Accepted | 2026-12-26 | 0002-taken.md |"
        self.move_base({DECISIONS: self.live_text(DECISIONS).replace(SECOND.row, f"{SECOND.row}\n{taken}")})
        session, live = self.session(), self.live()
        before = self.record_file().read_bytes()

        def answer(*replacements: dict[str, Any]) -> dict[str, Any]:
            given = {"replacements": list(replacements)} if replacements else {}
            return session.ask("rebuild-closure", target_tip=live, **given)

        for given, reason in (((), "anchor-repeated"), ((self.replacement(),), "review-stale")):
            result = answer(*given)
            self.assertEqual("conflicts", result["status"])
            self.assertEqual([("decision", DECISIONS, reason)],
                             [(row["id"], row["path"], row["reason"]) for row in result["conflicts"]])
        shown = {row["path"]: row for row in result["previews"]}[DECISIONS]
        self.assertIn(FIRST.row.replace("0002", "0005"), shown["text"])
        subject = WORK.digest(shown["text"])
        self.assertEqual(subject, shown["sha256"])
        for review in ({"provenance": "execution-finalize"}, {"observed_at": WORK.moment(3600)}):
            self.refused(session, "rebuild-closure", "decision", code="knowledge-replacement-invalid",
                         target_tip=live, replacements=[self.replacement(subject, **review)])
        self.assertEqual(before, self.record_file().read_bytes())

        replacement = self.replacement(subject)
        planned = answer(replacement)
        self.assertEqual("planned", planned["status"])
        self.assertEqual([replacement], self.attempts()[-1]["replacements"])
        rows = [SECOND.row, taken, replacement["after"]]
        self.assertEqual(rows, self.texts(planned["tree"], DECISIONS)[4:7])
        # The stored replacement still counts while its file stays as it was reviewed.
        self.move_base({PROGRESS: self.live_text(PROGRESS) + "\n- **Later.** Done.\n"})
        planned = session.ask("rebuild-closure", target_tip=self.live())
        self.assertEqual("planned", planned["status"])
        self.assertEqual(rows, self.texts(planned["tree"], DECISIONS)[4:7])

    def test_recorded_changes_come_from_the_first_closure_commit(self) -> None:
        path = self.worktree / FIRST.archived_task / "knowledge-deltas.json"
        path.write_text(path.read_text().replace("Delivery 044", "Another delivery"))
        planned = self.session().ask("rebuild-closure", target_tip=self.live())
        self.assertEqual([FIRST.log, SECOND.log], self.texts(planned["tree"], PROGRESS)[2:4])
        self.assertEqual(self.entries(self.first)[f"{FIRST.archived_task}/knowledge-deltas.json"],
                         self.entries(planned["tree"])[f"{FIRST.archived_task}/knowledge-deltas.json"])

    def test_an_index_that_differs_from_the_expected_tree_is_not_committed(self) -> None:
        session = self.session()
        step = self.follow(session, before="review")
        path = self.worktree / PROGRESS
        path.write_text(path.read_text() + "\n- An unreviewed line.\n")
        self.git(self.worktree, "add", "--", PROGRESS)
        self.refused(session, "verify-staged-closure", PROGRESS)
        self.refused(session, "closure-step", PROGRESS)
        self.do_review(session, step)
        self.do_commit(session, step)
        head = self.git(self.worktree, "rev-parse", "HEAD")
        self.refused(session, "accept-closure-commit", "tree", branch=step["branch"], head=head)
        self.refused(session, "closure-step", step["branch"], head)

    def test_only_an_independent_review_of_the_expected_tree_counts(self) -> None:
        session = self.session()
        step = self.follow(session, before="review")
        tree, other = step["tree"], self.attempts()[0]["tree"]
        reviews = {"another tree": self.review(other), "an author": self.review(tree, provenance="execution-finalize"),
                   "the future": self.review(tree, observed_at=WORK.moment(3600)),
                   "a failure": self.review(tree, result="fail")}
        for label, review in reviews.items():
            with self.subTest(review=label):
                self.refused(session, "accept-closure-review", "review", review=review)
        self.do_commit(session, step)
        head = self.git(self.worktree, "rev-parse", "HEAD")
        self.refused(session, "accept-closure-commit", "review", branch=step["branch"], head=head)
        self.assertEqual("review", session.ask("closure-step")["step"])
        self.follow(session)
        self.assert_closed()

    def test_the_merge_waits_until_the_earlier_pull_request_is_closed(self) -> None:
        session = self.session()
        step = self.follow(session, before="close")
        self.assertEqual(10, step["number"])
        session.ask("acquire-integration")
        before, earlier = self.record_file().read_bytes(), self.hosted()[10]
        reply = self.request(session, self.hosted()[11])
        self.assertFalse(reply["ok"], reply)
        self.assertIn("#10", reply["error"])
        self.assertEqual(before, self.record_file().read_bytes())
        for pull in (earlier, replace(earlier, state="merged", merge_commit=self.live(), merged_at=MERGED_AT),
                     replace(self.hosted()[11], state="closed"), replace(earlier, state="closed", head=self.live())):
            self.refused(session, "accept-superseded-closure", "#10", pull=asdict(pull))
        self.follow(session)
        self.assert_closed()

    def test_a_closure_without_recorded_attempts_can_be_rebuilt(self) -> None:
        record = self.record()
        record.pop("closure_attempts", None)
        self.record_file().write_text(json.dumps(record))
        self.follow(self.session())
        self.assert_closed()


class ChangedClosure(OvertakenFixture):
    """An overtaken closure that is disturbed again before its pull request is merged."""

    def advance(self, text: str = "Another round") -> str:
        """Let the base change a file of the closure again."""
        return self.move_base({PROGRESS: self.live_text(PROGRESS) + f"\n- **{text}.** Done.\n"})

    def assert_replaced(self, session: Session, head: str | None) -> None:
        """The second closure was replaced before it had a pull request, and the third one is merged."""
        self.follow(session)
        attempts = self.assert_attempts(("superseded", 10), ("superseded", None), ("published", 11))
        self.assertEqual(head, attempts[1]["head"])
        self.assertNotEqual(attempts[1]["review"], attempts[2]["review"])
        self.assertEqual(attempts[2]["tree"], attempts[2]["review"]["subject"])
        self.assertEqual("- **Another round.** Done.", self.texts(self.live(), PROGRESS)[-1])
        self.assert_archived(self.live(), FIRST)

    def replaced_after(self, step: str) -> None:
        session = self.session()
        self.follow(session, after=step)
        self.advance()
        self.assertEqual("rebuild", session.ask("closure-step")["step"])
        self.assert_replaced(session, None)

    def test_a_closure_without_files_is_replaced_when_the_base_moves_again(self) -> None:
        self.replaced_after("create")

    def test_a_reviewed_closure_is_replaced_when_the_base_moves_again(self) -> None:
        self.replaced_after("review")

    def test_the_commit_of_a_replaced_closure_is_recorded(self) -> None:
        """The later cleanup accepts an unmerged branch only by the recorded head of its closure."""
        session = self.session()
        step = self.follow(session, after="commit")
        head = self.git(self.worktree, "rev-parse", f"refs/heads/{step['branch']}")
        self.advance()
        self.assert_replaced(session, head)

    def test_the_files_of_an_older_planned_closure_are_cleared(self) -> None:
        session = self.session()
        self.follow(session, after="write")
        for text in ("First round", "Another round"):
            self.advance(text)
            session.ask("rebuild-closure", target_tip=self.live())
        self.follow(session)
        self.assert_attempts(("superseded", 10), ("superseded", None), ("superseded", None), ("published", 11))
        self.assertEqual("", self.git(self.worktree, "status", "--porcelain"))

    def test_a_foreign_change_is_not_cleared(self) -> None:
        session = self.session()
        self.follow(session, after="write")
        self.advance()
        session.ask("rebuild-closure", target_tip=self.live())
        path = self.worktree / PROGRESS
        rendered = path.read_text()
        path.write_text(rendered + "\n- A note of a person.\n")
        self.refused(session, "closure-step", PROGRESS)
        path.write_text(rendered)
        self.assertEqual("clear", session.ask("closure-step")["step"])

    def test_a_pushed_closure_is_recorded_before_it_is_replaced(self) -> None:
        """Its pull request may exist although the answer was lost, and nobody would close it."""
        session = self.session()
        step = self.follow(session, before="publish")
        self.do_publish(session, step, answered=False)
        self.git(self.project, "fetch", "-q", str(self.origin), "+refs/heads/*:refs/remotes/origin/*")
        self.advance()
        self.refused(session, "rebuild-closure", step["branch"], target_tip=self.live())
        self.assertEqual("publish", session.ask("closure-step")["step"])
        reply = session.send("plan-closure", pull=asdict(self.hosted()[11]), target_tip=self.live())
        self.assertFalse(reply["ok"], reply)
        self.assertEqual(("published", 11), tuple(self.attempts()[-1][name] for name in ("state", "number")))
        self.follow(session)
        self.assert_attempts(("superseded", 10), ("superseded", 11), ("published", 12))
        self.assertEqual(["closed", "closed", "merged"], [row.state for row in self.hosted().values()])

    def merged_before(self, step: str) -> tuple[Session, Pull]:
        """Let somebody merge the first pull request with both sides of its conflicts, and expect a stop."""
        session = self.session()
        self.follow(session, before=step)
        self.git(self.author, "pull", "-q", "--ff-only", "origin", "main")
        self.git(self.author, "fetch", "-q", str(self.project), FIRST.closure)
        self.git(self.author, "merge", "-q", "--no-ff", "-X", "ours", "-m", "Merge pull request #10", "FETCH_HEAD")
        self.git(self.author, "push", "-q", "origin", "main")
        merged = self.host(replace(self.hosted()[10], state="merged", merge_commit=self.fetch(), merged_at=MERGED_AT))
        self.refused(session, "closure-step", "#10", self.first)
        self.refused(session, "rebuild-closure", "#10", target_tip=self.live())
        return session, merged

    def test_a_pushed_commit_is_recorded_before_it_is_replaced(self) -> None:
        session = self.session()
        step = self.follow(session, after="commit")
        self.run_command("git", "push", "-q", "origin", step["branch"])
        self.git(self.project, "fetch", "-q", str(self.origin), "+refs/heads/*:refs/remotes/origin/*")
        self.advance()
        self.assertEqual("record", session.ask("closure-step")["step"])
        self.follow(session, after="record")
        self.assertEqual("publish", session.ask("closure-step")["step"])

    def test_a_merged_earlier_closure_is_not_rebuilt(self) -> None:
        self.merged_before("rebuild")

    def test_a_merged_earlier_closure_is_not_recorded_as_closed_or_merged_twice(self) -> None:
        session, merged = self.merged_before("close")
        self.refused(session, "accept-superseded-closure", "#10", "merged", pull=asdict(merged))
        session.ask("acquire-integration")
        self.assertFalse(self.request(session, self.hosted()[11])["ok"])
        self.assertEqual("open", self.hosted()[11].state)

    def test_a_used_branch_of_a_planned_closure_stops_the_run(self) -> None:
        session = self.session()
        step = self.follow(session, before="create")
        self.git(self.project, "branch", "--no-track", step["branch"], self.first)
        self.refused(session, "closure-step", step["branch"], self.first)

    def test_a_used_branch_name_is_skipped(self) -> None:
        self.git(self.project, "branch", "--no-track", f"{FIRST.closure}-2", self.first)
        self.git(self.project, "update-ref", f"refs/remotes/origin/{FIRST.closure}-3", self.first)
        planned = self.session().ask("rebuild-closure", target_tip=self.live())
        self.assertEqual(f"{FIRST.closure}-4", planned["branch"])

    def test_a_rebuild_frees_the_integration_lock_for_its_review(self) -> None:
        session = self.session()
        session.ask("acquire-integration")
        self.assertIn("integration", [row["type"] for row in held_locks(self.common)])
        session.ask("rebuild-closure", target_tip=self.live())
        self.assertNotIn("integration", [row["type"] for row in held_locks(self.common)])

    def test_refused_and_repeated_rebuilds_are_not_counted(self) -> None:
        session = self.session()
        for _ in range(4):
            self.refused(session, "rebuild-closure", target_tip=self.first)
        for number in range(1, 4):
            session.ask("rebuild-closure", target_tip=self.live())
            session.ask("rebuild-closure", target_tip=self.live())
            self.advance(f"Round {number}")
        self.refused(session, "rebuild-closure", code="base-moving", target_tip=self.live())
        self.assertEqual(4, len(self.attempts()))

    def test_an_invalid_replacement_keeps_the_session_open(self) -> None:
        session = self.session()
        self.refused(session, "rebuild-closure", code="knowledge-replacement-invalid", target_tip=self.live(),
                     replacements=[{"id": "decision"}])
        self.assertEqual("rebuild", session.ask("closure-step")["step"])

    def test_a_resume_needs_no_file_of_an_unwritten_closure(self) -> None:
        session = self.session()
        self.follow(session, after="create")
        session.kill()
        (self.worktree / FIRST.spec).unlink()
        self.follow(self.session())
        self.assert_closed()

    def test_a_delivery_without_a_managed_worktree_is_rebuilt(self) -> None:
        record = self.record()
        record.pop("workspace", None)
        self.record_file().write_text(json.dumps(record))
        self.follow(self.session())
        self.assert_closed()


class RejectedClosure(OvertakenFixture):
    """A rebuilt closure without a conflict whose meaning the independent reviewer rejects."""

    def other_log(self, text: str, subject: str = "0" * 64) -> dict[str, Any]:
        """Replace the entry of the log, which has no conflict on any base of these tests."""
        change = {key: value for key, value in FIRST.deltas()[1].items() if key != "source_step"}
        return {**change, "after": f"- **2026-12-26 — {text}.** Done.", "review": self.review(subject)}

    def reviewed_log(self, session: Session, text: str) -> dict[str, Any]:
        """Get the file that the reviewer has to see, which stores nothing, and bind the review to it."""
        before = self.record_file().read_bytes()
        answer = session.ask("rebuild-closure", target_tip=self.live(), replacements=[self.other_log(text)])
        self.assertEqual(("conflicts", [("log", "review-stale")]),
                         (answer["status"], [(row["id"], row["reason"]) for row in answer["conflicts"]]))
        shown = {row["path"]: row for row in answer["previews"]}[PROGRESS]
        self.assertIn(f"- **2026-12-26 — {text}.** Done.", shown["text"])
        self.assertEqual(WORK.digest(shown["text"]), shown["sha256"])
        self.assertEqual(before, self.record_file().read_bytes())
        return self.other_log(text, shown["sha256"])

    def plan_other(self, session: Session, text: str) -> dict[str, Any]:
        replacement = self.reviewed_log(session, text)
        planned = session.ask("rebuild-closure", target_tip=self.live(), replacements=[replacement])
        self.assertEqual("planned", planned["status"], planned)
        self.assertEqual([replacement], self.attempts()[-1]["replacements"])
        return planned

    def test_a_rejected_closure_is_planned_with_another_text_on_the_same_base(self) -> None:
        session, live = self.session(), self.live()
        rejected = self.follow(session, before="review")
        planned = self.plan_other(session, "Corrected delivery")
        self.assertNotEqual(rejected["branch"], planned["branch"])
        self.assertEqual((live, "superseded", None), tuple(
            self.attempts()[1][name] for name in ("parent", "state", "review")))
        before = self.record_file().read_bytes()
        for request in ({}, {"replacements": self.attempts()[-1]["replacements"]}):
            self.assertEqual(planned, session.ask("rebuild-closure", target_tip=live, **request))
        self.assertEqual(before, self.record_file().read_bytes())
        step = session.ask("closure-step")
        self.assertEqual("clear", step["step"])
        self.assertIn(PROGRESS, step["paths"])
        session.kill()
        self.follow(self.session())
        self.assert_attempts(("superseded", 10), ("superseded", None), ("published", 11))
        self.assertEqual(["- **2026-12-26 — Corrected delivery.** Done.", SECOND.log],
                         self.texts(self.live(), PROGRESS)[2:4])
        self.assert_archived(self.live(), FIRST)
        self.assertEqual("", self.git(self.worktree, "status", "--porcelain"))

    def test_the_unrecorded_commit_of_a_rejected_closure_is_kept(self) -> None:
        session = self.session()
        self.do_commit(session, self.follow(session, before="review"))
        head = self.git(self.worktree, "rev-parse", "HEAD")
        self.plan_other(session, "Corrected delivery")
        self.assertEqual(("superseded", head), tuple(self.attempts()[1][name] for name in ("state", "head")))
        self.assertEqual("create", session.ask("closure-step")["step"])

    def test_an_accepted_closure_is_planned_again_only_on_a_changed_base(self) -> None:
        session, other = self.session(), [self.other_log("Corrected delivery")]
        for step in ("review", "record", "publish"):
            self.follow(session, after=step)
            with self.subTest(after=step):
                self.refused(session, "rebuild-closure", "closure paths", target_tip=self.live(), replacements=other)

    def test_a_rejected_closure_is_planned_after_a_base_change_outside_the_closure(self) -> None:
        session = self.session()
        self.follow(session, before="review")
        moved = self.move_base({"elsewhere": "changed\n"})
        self.refused(session, "rebuild-closure", "closure paths", target_tip=moved)
        self.assertEqual(moved, self.plan_other(session, "Corrected delivery")["parent"])

    def test_another_text_neither_counts_as_a_moved_base_nor_hides_one(self) -> None:
        session = self.session()
        for number in range(1, 4):
            # The change of the base makes the earlier review stale, so each plan needs a new one.
            self.plan_other(session, f"Text on base {number}")
            self.plan_other(session, f"Text {number}")
            if number < 3:
                self.move_base({PROGRESS: self.live_text(PROGRESS) + f"\n- **Round {number}.** Done.\n"})
        self.plan_other(session, "Text 4")
        self.assertEqual(8, len(self.attempts()))
        self.move_base({PROGRESS: self.live_text(PROGRESS) + "\n- **Round 3.** Done.\n"})
        for request in ({}, {"replacements": [self.other_log("Text 5")]}):
            self.refused(session, "rebuild-closure", code="base-moving", target_tip=self.live(), **request)


class LockedRebuild(OvertakenFixture):
    """The integration lock is free whenever the next action is a review or a decision of a person."""

    def locked(self) -> Session:
        session = self.session()
        self.assertTrue(session.ask("acquire-integration")["acquired"])
        self.assert_locked()
        return session

    def test_conflicts_free_the_integration_lock(self) -> None:
        taken = "| 0002 | Taken | Accepted | 2026-12-26 | 0002-taken.md |"
        self.move_base({DECISIONS: self.live_text(DECISIONS).replace(SECOND.row, f"{SECOND.row}\n{taken}")})
        session = self.locked()
        self.assertEqual("conflicts", session.ask("rebuild-closure", target_tip=self.live())["status"])
        self.assert_unlocked()

    def test_a_repeated_plan_frees_the_integration_lock(self) -> None:
        session = self.session()
        planned = session.ask("rebuild-closure", target_tip=self.live())
        session.ask("acquire-integration")
        self.assertEqual(planned, session.ask("rebuild-closure", target_tip=self.live()))
        self.assert_unlocked()

    def test_a_refused_rebuild_frees_the_integration_lock(self) -> None:
        session = self.locked()
        self.refused(session, "rebuild-closure", "fetched tip", target_tip=self.first)
        self.assert_unlocked()
        session.ask("acquire-integration")
        self.refused(session, "rebuild-closure", code="knowledge-replacement-invalid", target_tip=self.live(),
                     replacements=[{"id": "decision"}])
        self.assert_unlocked()

    def test_a_pending_merge_keeps_the_integration_lock(self) -> None:
        session = self.session()
        self.follow(session, before="merge")
        session.ask("acquire-integration")
        self.assertTrue(self.request(session, self.hosted()[11])["ok"])
        self.refused(session, "rebuild-closure", "pending", target_tip=self.live())
        self.assertEqual("reconcile", session.ask("closure-step")["step"])
        self.assert_locked()

    def test_a_step_for_a_reviewer_frees_the_integration_lock(self) -> None:
        session = self.session()
        self.follow(session, before="review")
        session.ask("acquire-integration")
        self.named(session, "review")
        self.assert_unlocked()

    def test_a_step_that_needs_a_person_frees_the_integration_lock(self) -> None:
        session = self.session()
        step = self.follow(session, before="create")
        self.git(self.project, "branch", "--no-track", step["branch"], self.first)
        session.ask("acquire-integration")
        self.refused(session, "closure-step", step["branch"])
        self.assert_unlocked()

    def test_the_merge_step_keeps_the_integration_lock(self) -> None:
        session = self.session()
        self.follow(session, before="merge")
        session.ask("acquire-integration")
        self.named(session, "merge")
        self.assert_locked()


class RebuiltSteps(OvertakenFixture):
    """The steps of a rebuilt closure that were done in part, twice, elsewhere or beside foreign changes."""

    def created(self) -> tuple[Session, dict[str, Any]]:
        session = self.session()
        return session, self.follow(session, after="create")

    def written(self) -> tuple[Session, dict[str, Any]]:
        session = self.session()
        self.follow(session, before="review")
        return session, session.ask("closure-step")

    def replanned(self) -> Session:
        """Leave the files of an uncommitted closure behind and plan the next one."""
        session, _ = self.written()
        self.move_base({PROGRESS: self.live_text(PROGRESS) + "\n- **Another round.** Done.\n"})
        session.ask("rebuild-closure", target_tip=self.live())
        return session

    def note(self, path: str = PROGRESS) -> str:
        return (self.worktree / path).read_text() + "\n- A note of a person.\n"

    def assert_kept(self, session: Session, path: str, *parts: str) -> None:
        """A step refuses to go on, names the path, and leaves worktree and index as they were."""
        file = self.worktree / path
        before = (file.read_bytes(), file.stat().st_mode, self.git(self.worktree, "ls-files", "--stage"))
        self.refused(session, "closure-step", path, *parts)
        self.assertEqual(before, (file.read_bytes(), file.stat().st_mode,
                                  self.git(self.worktree, "ls-files", "--stage")))

    def assert_foreign(self, session: Session, step: str) -> None:
        """Every kind of a foreign change of a shared file is refused, and the step returns without it."""
        file = self.worktree / PROGRESS
        text, mode, index = file.read_bytes(), file.stat().st_mode, self.git(self.worktree, "write-tree")
        changes = {"worktree": lambda: file.write_text(self.note()),
                   "index": lambda: self.stage_only(PROGRESS, self.note()),
                   "mode": lambda: file.chmod(0o755)}
        for place, change in changes.items():
            with self.subTest(place=place):
                change()
                self.assert_kept(session, PROGRESS)
            file.write_bytes(text)
            file.chmod(mode)
            self.git(self.worktree, "read-tree", index)
        self.named(session, step)

    def test_the_named_commands_complete_a_rebuilt_closure(self) -> None:
        self.assertEqual(["rebuild", "create", "write", "review", "commit", "record", "publish", "close", "merge"],
                         self.drive(self.session()))
        self.assert_closed()

    def test_a_partly_undone_write_names_only_the_open_paths(self) -> None:
        session, _ = self.written()
        undone = sorted([PROGRESS, FIRST.spec, FIRST.archived_spec])
        self.git(self.worktree, "restore", "--source=HEAD", "--staged", "--worktree", "--", *undone)
        step = self.named(session, "write")
        self.assertEqual(undone, sorted(step["paths"]))
        self.run_named(session, step)
        self.named(session, "review")

    def test_a_single_changed_file_is_written_again(self) -> None:
        session, _ = self.written()
        self.git(self.worktree, "restore", "--source=HEAD", "--staged", "--worktree", "--", PROGRESS)
        step = self.named(session, "write")
        self.assertEqual([PROGRESS], step["paths"])
        self.run_named(session, step)
        self.named(session, "review")

    def test_a_write_that_ended_before_the_index_is_completed(self) -> None:
        session, step = self.created()
        paths = self.named(session, "write")["paths"]
        self.git(self.worktree, "restore", f"--source={step['tree']}", "--worktree", "--", *paths)
        self.run_named(session, self.named(session, "write"))
        self.named(session, "review")

    def test_a_foreign_staged_file_is_named(self) -> None:
        session = self.session()
        for step in ("create", "write", "review", "commit"):
            self.follow(session, before=step)
            with self.subTest(step=step):
                self.write(self.worktree, {"note": "A note of a person.\n"})
                self.git(self.worktree, "add", "--", "note")
                self.assert_kept(session, "note")
            self.git(self.worktree, "rm", "-q", "-f", "--", "note")

    def test_a_changed_file_outside_the_closure_is_named(self) -> None:
        session, _ = self.created()
        path = f"product-{FIRST.name}"
        (self.worktree / path).write_text(self.note(path))
        self.assert_kept(session, path)

    def test_an_untracked_file_outside_the_closure_stops_nothing(self) -> None:
        session, _ = self.created()
        self.write(self.worktree, {"note": "A note of a person.\n"})
        self.named(session, "write")

    def test_another_branch_is_left_before_the_files_are_written(self) -> None:
        for other in ((FIRST.home,), ("--detach", "HEAD")):
            with self.subTest(checkout=other):
                session, step = self.created() if other[0] == FIRST.home else (session, step)
                self.git(self.worktree, "switch", "-q", *other)
                self.run_named(session, self.named(session, "switch"))
                self.assertEqual(step["branch"], self.git(self.worktree, "branch", "--show-current"))
                self.named(session, "write")

    def test_written_files_stay_when_their_branch_is_checked_out_again(self) -> None:
        session, _ = self.written()
        self.git(self.worktree, "switch", "-q", "--detach", "HEAD")
        self.run_named(session, self.named(session, "switch"))
        self.named(session, "review")

    def test_a_foreign_change_on_another_branch_is_named(self) -> None:
        session, _ = self.created()
        self.git(self.worktree, "switch", "-q", FIRST.home)
        (self.worktree / PROGRESS).write_text(self.note())
        self.assert_kept(session, PROGRESS)

    def test_a_recorded_commit_is_published_from_another_branch(self) -> None:
        session = self.session()
        self.follow(session, before="publish")
        self.git(self.worktree, "switch", "-q", FIRST.home)
        self.write(self.worktree, {"note": "A note of a person.\n"})
        self.git(self.worktree, "add", "--", "note")
        self.named(session, "publish")

    def test_a_foreign_change_before_the_write_is_kept(self) -> None:
        self.assert_foreign(self.created()[0], "write")

    def test_a_foreign_change_after_the_write_is_kept(self) -> None:
        self.assert_foreign(self.written()[0], "review")

    def test_a_foreign_change_before_the_checkout_is_cleared_is_kept(self) -> None:
        self.assert_foreign(self.replanned(), "clear")

    def test_a_foreign_file_at_a_created_path_is_kept(self) -> None:
        session, step = self.created()
        self.write(self.worktree, {FIRST.archived_spec: "# A note of a person\n"})
        self.assert_kept(session, FIRST.archived_spec)
        expected = self.git(self.project, "show", f"{step['tree']}:{FIRST.archived_spec}") + "\n"
        self.write(self.worktree, {FIRST.archived_spec: expected})
        self.run_named(session, self.named(session, "write"))
        self.named(session, "review")

    def test_a_file_that_returned_to_a_removed_path_is_named(self) -> None:
        session, _ = self.written()
        self.write(self.worktree, {FIRST.spec: "# A note of a person\n"})
        self.assert_kept(session, FIRST.spec)

    def test_an_unchanged_file_that_returned_to_a_removed_path_is_named(self) -> None:
        """No command of a step can process it, because neither index nor tree know its path."""
        session, _ = self.written()
        self.write(self.worktree, {FIRST.spec: self.git(self.worktree, "show", f"HEAD:{FIRST.spec}") + "\n"})
        self.assert_kept(session, FIRST.spec)

    def test_a_directory_at_a_created_path_is_named(self) -> None:
        session, _ = self.created()
        self.write(self.worktree, {f"{FIRST.archived_spec}/note": "A note of a person.\n"})
        self.refused(session, "closure-step", FIRST.archived_spec)
        self.assertTrue((self.worktree / FIRST.archived_spec / "note").exists())

    def obstacles(self) -> list[tuple[str, Path]]:
        """Return directories that the closure creates, each with what a person puts in its place."""
        outside = self.work / "outside"
        self.write(outside, {"plan.md": "A plan of a person.\n"})
        return [(path, target) for path in (FIRST.archived_task, f"{FIRST.archived_task}/T-01-deliver")
                for target in (outside / "plan.md", outside)]

    def block(self, path: str, target: Path) -> None:
        """Put a copy of a file, or a link to a directory, in the place of a directory."""
        blocked = self.worktree / path
        blocked.parent.mkdir(parents=True, exist_ok=True)
        if target.is_dir():
            blocked.symlink_to(target)
        else:
            shutil.copyfile(target, blocked)

    def assert_way_kept(self, session: Session, path: str, target: Path) -> None:
        """The step refuses to go on. The file or the link and all that it leads to stay as they were."""
        blocked, plan = self.worktree / path, self.work / "outside/plan.md"
        self.refused(session, "closure-step", path)
        self.assertEqual(target.is_dir(), blocked.is_symlink())
        if target.is_dir():
            self.assertEqual(str(target), os.readlink(blocked))
        else:
            self.assertEqual("A plan of a person.\n", blocked.read_text())
        self.assertEqual([plan], list(plan.parent.iterdir()))
        self.assertEqual("A plan of a person.\n", plan.read_text())

    def test_a_file_or_link_in_place_of_a_directory_is_kept_by_the_write(self) -> None:
        session, _ = self.created()
        for path, target in self.obstacles():
            with self.subTest(path=path, target=target.name):
                self.block(path, target)
                self.assert_way_kept(session, path, target)
            (self.worktree / path).unlink()
        self.named(session, "write")

    def test_a_file_or_link_in_place_of_a_directory_is_kept_by_the_new_branch(self) -> None:
        """The step that creates the branch may refuse too, but it must not touch what is in the way."""
        for path, target in self.obstacles():
            with self.subTest(path=path, target=target.name):
                session = self.session()
                branch = self.follow(session, before="create")["branch"]
                self.git(self.worktree, "switch", "-q", FIRST.home)
                self.block(path, target)
                reply = session.send("closure-step")
                if reply["ok"]:
                    self.assertEqual("create", reply["result"]["step"])
                    self.run_named(session, reply["result"])
                self.assert_way_kept(session, path, target)
            session.kill()
            (self.worktree / path).unlink()
            if self.git(self.worktree, "branch", "--list", branch):
                self.git(self.worktree, "switch", "-q", FIRST.closure)
                self.git(self.worktree, "branch", "-D", branch)

    def test_files_that_only_the_index_still_holds_are_cleared(self) -> None:
        session = self.replanned()
        self.git(self.worktree, "restore", "--source=HEAD", "--worktree", "--", PROGRESS)
        step = self.named(session, "clear")
        self.assertIn(PROGRESS, step["paths"])
        self.run_named(session, step)
        self.run_named(session, self.named(session, "create"))
        self.named(session, "write")

    def test_the_files_of_the_last_closure_are_cleared_by_the_named_command(self) -> None:
        self.assertEqual(["clear", "create", "write", "review", "commit", "record", "publish", "close", "merge"],
                         self.drive(self.replanned()))
        self.assertEqual("", self.git(self.worktree, "status", "--porcelain"))

    def ignore(self, *patterns: str) -> None:
        self.write(self.common, {"info/exclude": "\n".join(("/.worktrees/", *patterns, ""))})

    def assert_private_kept(self, session: Session, step: str, path: str) -> None:
        """The command of a step fails instead of replacing an ignored file. It works when the file is gone."""
        private = self.worktree / path
        named = self.named(session, step)
        command = named["command"]
        self.assertIn(self.decision(shlex.join(command)), UNASKED, command)
        result = subprocess.run(command, cwd=self.worktree, env=self.environment(), text=True, capture_output=True)
        self.assertTrue(private.is_file(), f"{command} removed the ignored file")
        self.assertEqual("private\n", private.read_text(), f"{command} replaced the ignored file")
        self.assertNotEqual(0, result.returncode, command)
        private.unlink()
        if private.parent != self.worktree:
            private.parent.rmdir()
        self.run_named(session, self.named(session, step))
        self.named(session, "write")

    def create_beside(self, private: str, tracked: str) -> None:
        """Let the base track a path that is in the way of an ignored file, and create the branch on it."""
        self.move_base({tracked: "shared\n"})
        self.ignore(private.split("/")[0])
        session = self.session()
        self.follow(session, before="create")
        self.write(self.worktree, {private: "private\n"})
        self.assert_private_kept(session, "create", private)

    def test_an_ignored_file_is_kept_when_the_branch_is_created(self) -> None:
        self.create_beside("local.json", "local.json")

    def test_an_ignored_file_is_kept_in_place_of_a_new_directory(self) -> None:
        self.create_beside("local", "local/config")

    def test_an_ignored_directory_is_kept_in_place_of_a_new_file(self) -> None:
        self.create_beside("cache/entry", "cache")

    def test_an_ignored_file_is_kept_when_the_base_drops_its_rule(self) -> None:
        rules = self.live_text(".gitignore")
        self.move_base({".gitignore": rules + "local.json\n"})
        session, _ = self.created()
        self.write(self.worktree, {"local.json": "private\n"})
        self.move_base({".gitignore": rules, "local.json": "shared\n",
                        PROGRESS: self.live_text(PROGRESS) + "\n- **Another round.** Done.\n"})
        session.ask("rebuild-closure", target_tip=self.live())
        self.assert_private_kept(session, "create", "local.json")

    def test_an_ignored_file_is_kept_when_the_branch_is_checked_out(self) -> None:
        self.move_base({"local.json": "shared\n"})
        session, _ = self.created()
        self.ignore("local.json")
        self.git(self.worktree, "switch", "-q", FIRST.home)
        self.write(self.worktree, {"local.json": "private\n"})
        self.assert_private_kept(session, "switch", "local.json")

    def test_an_ignored_file_at_a_closure_path_is_kept(self) -> None:
        self.ignore(".ai/specs/completed/", ".ai/tasks/completed/")
        session, _ = self.created()
        for path, named in ((FIRST.archived_spec, FIRST.archived_spec), (FIRST.archived_task, FIRST.archived_task),
                            (f"{FIRST.archived_spec}/entry", FIRST.archived_spec)):
            with self.subTest(path=path):
                self.write(self.worktree, {path: "private\n"})
                self.refused(session, "closure-step", named)
                self.assertEqual("private\n", (self.worktree / path).read_text())
            (self.worktree / path).unlink()
            if path != named:
                (self.worktree / named).rmdir()
        self.run_named(session, self.named(session, "write"))
        self.named(session, "review")

    def test_an_ignored_file_is_kept_before_the_checkout_is_cleared(self) -> None:
        session = self.replanned()
        self.ignore(FIRST.spec)
        self.write(self.worktree, {FIRST.spec: "private\n"})
        self.assert_kept(session, FIRST.spec)

    def test_the_commit_that_a_hook_changed_is_kept_by_its_new_name(self) -> None:
        session = self.session()
        self.follow(session, before="commit")
        hook = self.hook(f"echo 'A line of a hook.' >> {PROGRESS}", f"git add {PROGRESS}")
        self.run_named(session, self.named(session, "commit"))
        hook.unlink()
        changed = self.git(self.worktree, "rev-parse", "HEAD")
        self.settle(session, "create")
        self.drive(session)
        self.assert_closed()
        self.assert_reachable(changed)
        self.assertEqual("A line of a hook.", self.texts(changed, PROGRESS)[-1])

    def commit_detached(self) -> str:
        """Commit a file of a person where no branch is checked out, so that only the checkout keeps the commit."""
        self.git(self.worktree, "switch", "-q", "--detach")
        self.write(self.worktree, {"note": "A note of a person.\n"})
        self.git(self.worktree, "add", "--", "note")
        self.git(self.worktree, "commit", "-q", "-m", "chore: a note")
        commit = self.git(self.worktree, "rev-parse", "HEAD")
        self.assertEqual("", self.git(self.project, "for-each-ref", "--contains", commit))
        return commit

    def assert_commit_named(self, session: Session, step: str) -> None:
        """The step is named only after the commit got a name. The closure then goes on to its merge."""
        commit = self.commit_detached()
        self.refused(session, "closure-step", f"`git branch <new name> {commit}`")
        self.assertEqual(commit, self.git(self.worktree, "rev-parse", "HEAD"))
        self.settle(session, step)
        self.run_named(session, self.named(session, step))
        self.assert_reachable(commit)
        self.assertEqual(["A note of a person."], self.texts(commit, "note"))
        self.drive(session)
        self.assert_closed()

    def test_a_detached_commit_gets_a_name_before_the_branch_is_created(self) -> None:
        session = self.session()
        self.follow(session, before="create")
        self.assert_commit_named(session, "create")

    def test_a_detached_commit_gets_a_name_before_the_branch_is_checked_out(self) -> None:
        self.assert_commit_named(self.created()[0], "switch")

    def assert_reachable_accepted(self, session: Session, step: str) -> None:
        commit = self.commit_detached()
        later = self.git(self.worktree, "commit-tree", f"{commit}^{{tree}}", "-p", commit, "-m", "chore: later")
        for ref, tip in (("refs/heads/person", commit), ("refs/tags/person", commit),
                         ("refs/remotes/origin/person", commit), ("refs/heads/person", later)):
            with self.subTest(ref=ref, ancestor=tip != commit):
                self.git(self.project, "update-ref", ref, tip)
                self.named(session, step)
                self.git(self.project, "update-ref", "-d", ref)

    def test_a_temporary_ref_does_not_keep_a_detached_commit(self) -> None:
        session, _ = self.created()
        commit = self.commit_detached()
        self.git(self.project, "update-ref", "refs/stash", commit)
        self.refused(session, "closure-step", f"`git branch <new name> {commit}`")

    def test_a_detached_commit_with_a_ref_does_not_stop_the_new_branch(self) -> None:
        session = self.session()
        self.follow(session, before="create")
        self.assert_reachable_accepted(session, "create")

    def test_a_detached_commit_with_a_ref_does_not_stop_the_checkout_of_the_branch(self) -> None:
        self.assert_reachable_accepted(self.created()[0], "switch")

    def test_a_file_outside_the_closure_gets_the_text_of_its_own_branch_back(self) -> None:
        self.move_base({"product": "changed\n"})
        session, _ = self.created()
        self.git(self.worktree, "switch", "-q", FIRST.home)
        earlier = (self.worktree / "product").read_text()
        (self.worktree / "product").unlink()
        self.settle(session, "switch")
        self.assertEqual(earlier, (self.worktree / "product").read_text())

    def test_a_returned_file_has_to_be_moved_away(self) -> None:
        """Git does not know the path any more, so no command of Git can process it."""
        session, _ = self.written()
        self.write(self.worktree, {FIRST.spec: "# A note of a person\n"})
        reply = session.send("closure-step")
        self.assertIn(f"move {FIRST.spec} away", reply["error"])
        self.assertNotIn("`", reply["error"])

    def test_a_shared_file_keeps_its_mode_on_the_base(self) -> None:
        self.git(self.author, "pull", "-q", "--ff-only", "origin", "main")
        (self.author / PROGRESS).chmod(0o755)
        self.move_base({"elsewhere": "changed\n"})
        self.follow(self.session(), before="review")
        base, rebuilt = self.entries(self.live()), self.entries(self.attempts()[-1]["tree"])
        self.assertEqual("100755", rebuilt[PROGRESS].split()[0])
        for path in (STATE, PROGRESS, DECISIONS, SPECS, GUIDE):
            self.assertNotEqual(base[path], rebuilt[path], path)
            self.assertEqual(base[path].split()[0], rebuilt[path].split()[0], path)


class LostClosure(OvertakenFixture):
    """Closures whose branch or pull request somebody else changed. Each refusal names the cause and a way out."""

    def assert_branch_restored(self, step: str) -> None:
        """A recorded closure needs its branch at the recorded commit, also before its merge."""
        session = self.session()
        branch = self.follow(session, before=step)["branch"]
        head = self.attempts()[-1]["head"]
        self.git(self.worktree, "commit", "-q", "--allow-empty", "-m", "chore: another commit")
        moved = self.git(self.worktree, "rev-parse", "HEAD")
        self.refused(session, "closure-step", branch, head, moved, "git branch -m")
        self.git(self.worktree, "branch", "-m", branch, "kept")
        self.refused(session, "closure-step", branch, head, f"git branch {branch} {head}")
        self.run_command("git", "branch", branch, head)
        self.named(session, step)
        self.follow(session)
        self.assert_closed()

    def test_a_branch_that_moved_after_its_commit_was_recorded_is_named(self) -> None:
        self.assert_branch_restored("publish")

    def test_a_branch_that_moved_after_its_publication_is_named(self) -> None:
        self.assert_branch_restored("close")

    def test_a_changed_head_of_the_earlier_pull_request_is_named(self) -> None:
        session = self.session()
        self.follow(session, before="close")
        changed = replace(self.hosted()[10], state="closed", head=self.live())
        self.refused(session, "accept-superseded-closure", "#10", "head", self.first, self.live(),
                     pull=asdict(changed))

    def test_a_closure_that_somebody_squashed_into_the_base_is_named(self) -> None:
        session = self.session()
        self.git(self.author, "pull", "-q", "--ff-only", "origin", "main")
        self.git(self.author, "fetch", "-q", str(self.project), FIRST.closure)
        self.git(self.author, "merge", "-q", "--squash", "-X", "ours", "FETCH_HEAD")
        self.git(self.author, "commit", "-q", "-m", "docs: archive the delivery (#10)")
        self.git(self.author, "push", "-q", "origin", "main")
        self.fetch()
        cause = ("archived files", "already on the base", "equal contents", "abandon")
        self.refused(session, "closure-step", *cause)
        self.refused(session, "rebuild-closure", *cause, target_tip=self.live())

    def test_a_wrong_commit_on_a_planned_branch_is_moved_away(self) -> None:
        session = self.session()
        branch = self.follow(session, after="create")["branch"]
        self.write(self.worktree, {"note": "A note of a person.\n"})
        self.git(self.worktree, "add", "--", "note")
        self.git(self.worktree, "commit", "-q", "-m", "chore: a note")
        wrong = self.git(self.worktree, "rev-parse", "HEAD")
        self.refused(session, "closure-step", branch, wrong, f"git branch -m {branch}")
        self.run_command("git", "branch", "-m", branch, "kept")
        self.named(session, "create")
        self.follow(session)
        self.assert_closed()
        self.assertEqual(wrong, self.git(self.worktree, "rev-parse", "kept"))


class FirstSteps(ClosureFixture):
    """The steps of the first closure, whose files the finished Finalization already left in the checkout."""

    def reserved(self) -> tuple[Session, list[str]]:
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        paths = [row["path"] for row in session.ask("begin-closure", target_tip=pinned)]
        session.ask("reserve-closure-branch", branch=FIRST.closure, target_tip=pinned)
        return session, paths

    def created(self) -> tuple[Session, list[str]]:
        session, paths = self.reserved()
        self.git(self.worktree, "switch", "-q", "-c", FIRST.closure)
        return session, paths

    def test_the_named_commands_complete_the_first_closure(self) -> None:
        session, _ = self.reserved()
        self.assertEqual(["create", "write", "commit", "record", "publish", "merge"], self.drive(session))
        self.assert_attempts(("published", 10))
        self.assert_archived(self.live(), FIRST)

    def test_a_partly_staged_closure_names_only_the_open_paths(self) -> None:
        session, paths = self.created()
        staged = [PROGRESS, FIRST.spec, FIRST.archived_spec]
        self.git(self.worktree, "add", "--", *staged)
        step = self.named(session, "write")
        self.assertEqual([path for path in paths if path not in staged], step["paths"])
        self.run_named(session, step)
        self.named(session, "commit")

    def test_a_foreign_staged_file_is_named(self) -> None:
        session, paths = self.created()
        self.write(self.worktree, {"note": "A note of a person.\n"})
        self.git(self.worktree, "add", "--", "note")
        self.refused(session, "closure-step", "note")
        self.git(self.worktree, "add", "--", *paths)
        self.refused(session, "closure-step", "note")

    def test_another_branch_is_left_before_the_files_are_staged(self) -> None:
        session, _ = self.created()
        self.git(self.worktree, "switch", "-q", FIRST.home)
        self.run_named(session, self.named(session, "switch"))
        self.assertEqual(FIRST.closure, self.git(self.worktree, "branch", "--show-current"))
        self.named(session, "write")

    def test_a_changed_file_is_named_before_the_branch_is_created(self) -> None:
        session, _ = self.reserved()
        file = self.worktree / PROGRESS
        file.write_text(file.read_text() + "\nA note of a person.\n")
        self.refused(session, "closure-step", PROGRESS)

    def test_a_file_that_differs_from_the_finished_finalization_is_named(self) -> None:
        session, _ = self.created()
        plan = f"{FIRST.archived_task}/plan.md"
        for path in (plan, PROGRESS):
            file = self.worktree / path
            finished = file.read_text()
            changes = {"another text": lambda: file.write_text(finished + "\nA note of a person.\n"),
                       "another mode": lambda: file.chmod(0o755), "a removed file": file.unlink,
                       "another staged text": lambda: self.stage_only(path, "A note of a person.\n")}
            for label, change in changes.items():
                with self.subTest(path=path, change=label):
                    change()
                    self.refused(session, "closure-step", path)
                file.write_text(finished)
                file.chmod(0o644)
                self.git(self.worktree, "read-tree", "HEAD")
        self.named(session, "write")

    def unexpected(self, session: Session, *messages: str) -> list[str]:
        """Commit the closure files where the checkout is, and let more commits follow."""
        self.run_named(session, self.named(session, "write"))
        for message in messages:
            self.git(self.worktree, "commit", "-q", "--allow-empty", "-m", message)
        return self.git(self.worktree, "rev-list", f"HEAD~{len(messages)}..HEAD").splitlines()

    def commit_elsewhere(self, paths: list[str]) -> str:
        """Commit the closure files where the checkout is, although no step names it."""
        self.git(self.worktree, "add", "--", *paths)
        self.git(self.worktree, "commit", "-q", "-m", "chore: commit too early")
        return self.git(self.worktree, "rev-parse", "HEAD")

    def assert_completed(self, session: Session, step: str, *unexpected: str) -> None:
        """Follow the refusals and the steps to the merged closure, which holds exactly the text of Finalization."""
        self.settle(session, step)
        self.drive(session)
        self.assert_attempts(("published", 10))
        merged = self.live()
        self.assert_archived(merged, FIRST)
        self.assertEqual([FIRST.log, "- **2026-12-01 — First delivery.** Done."], self.texts(merged, PROGRESS)[2:])
        for commit in unexpected:
            self.assert_reachable(commit)

    def test_a_commit_with_a_file_that_a_hook_changed_is_kept(self) -> None:
        session, _ = self.created()
        self.run_named(session, self.named(session, "write"))
        hook = self.hook(f"echo 'A line of a hook.' >> {PROGRESS}", f"git add {PROGRESS}")
        self.run_named(session, self.named(session, "commit"))
        hook.unlink()
        changed = self.git(self.worktree, "rev-parse", "HEAD")
        self.refused(session, "closure-step", changed)
        self.assert_completed(session, "commit", changed)
        self.assertEqual("A line of a hook.", self.texts(changed, PROGRESS)[-1])

    def test_a_commit_with_a_file_that_a_hook_added_is_kept(self) -> None:
        session, _ = self.created()
        self.run_named(session, self.named(session, "write"))
        hook = self.hook("echo 'A line of a hook.' > report", "git add report")
        self.run_named(session, self.named(session, "commit"))
        hook.unlink()
        changed = self.git(self.worktree, "rev-parse", "HEAD")
        self.assert_completed(session, "commit", changed)
        self.assertEqual(["A line of a hook."], self.texts(changed, "report"))
        self.assertEqual("A line of a hook.\n", (self.worktree / "report").read_text())
        self.assertNotIn("report", self.entries(self.live()))

    def test_a_commit_on_the_home_branch_is_kept(self) -> None:
        session, paths = self.reserved()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        early = self.commit_elsewhere(paths)
        self.refused(session, "closure-step", early, pinned)
        self.assert_completed(session, "create", early)
        self.assertEqual(pinned, self.git(self.worktree, "rev-parse", FIRST.home))

    def commit_on_another_branch(self, step: str) -> None:
        session, paths = self.reserved()
        if step == "switch":
            self.git(self.worktree, "branch", FIRST.closure)
        self.git(self.worktree, "switch", "-q", "-c", "other")
        early = self.commit_elsewhere(paths)
        self.assert_completed(session, step, early)
        self.assertEqual(early, self.git(self.worktree, "rev-parse", "other"))

    def test_a_commit_on_another_branch_stays_there(self) -> None:
        self.commit_on_another_branch("create")

    def test_a_commit_beside_the_created_branch_stays_there(self) -> None:
        self.commit_on_another_branch("switch")

    def test_a_commit_on_a_detached_checkout_is_kept(self) -> None:
        session, paths = self.reserved()
        self.git(self.worktree, "switch", "-q", "--detach")
        self.assert_completed(session, "create", self.commit_elsewhere(paths))

    def test_two_unexpected_commits_are_kept(self) -> None:
        session, _ = self.created()
        self.assert_completed(session, "commit", *self.unexpected(session, "chore: one", "chore: two"))

    def test_a_merge_commit_is_kept(self) -> None:
        session, _ = self.created()
        self.move_base({"elsewhere": "changed\n", "product": "changed\n"})
        self.unexpected(session, "chore: one")
        self.git(self.worktree, "merge", "-q", "--no-ff", "-m", "chore: merge the base", "origin/main")
        self.assert_completed(session, "commit", self.git(self.worktree, "rev-parse", "HEAD"))

    def test_an_unexpected_commit_is_kept_after_its_branch_was_left(self) -> None:
        """The archived files are then neither in the checkout nor on an expected branch."""
        session, _ = self.created()
        early = self.unexpected(session, "chore: one", "chore: two")[0]
        self.git(self.worktree, "switch", "-q", FIRST.home)
        self.assert_completed(session, "create", early)

    def test_a_renamed_branch_leads_back_too(self) -> None:
        session, _ = self.created()
        early = self.unexpected(session, "chore: one", "chore: two")[0]
        self.git(self.worktree, "branch", "-m", FIRST.closure, "renamed")
        self.assert_completed(session, "create", early)
        self.assertEqual(early, self.git(self.worktree, "rev-parse", "renamed"))

    def test_files_that_left_the_checkout_are_restored(self) -> None:
        """An earlier version named the step that creates the branch also after a commit on the home branch."""
        session, paths = self.reserved()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        early = self.commit_elsewhere(paths)
        self.git(self.worktree, "switch", "-q", "--no-track", "-c", FIRST.closure, pinned)
        self.assert_completed(session, "commit", early)

    def keep_text(self, text: str) -> None:
        """Commit a text on a branch of somebody else, which is fetched."""
        self.git(self.author, "switch", "-q", "-c", "notes")
        self.commit(self.author, "chore: keep a text", {"kept": text})
        self.git(self.project, "fetch", "-q", str(self.author), "notes:refs/remotes/origin/notes")

    def state_of(self, path: str) -> tuple[bytes | None, int | None, str]:
        file = self.worktree / path
        present = file.is_file()
        return (file.read_bytes() if present else None, file.stat().st_mode if present else None,
                self.git(self.worktree, "ls-files", "--stage", "--", path))

    def assert_unsaved(self, session: Session, path: str) -> list[str]:
        """The refusal says that no commit holds the text. Its commands do not touch the path."""
        before = self.state_of(path)
        reply = session.send("closure-step")
        self.assertFalse(reply["ok"], reply)
        self.assertIn(path, reply["error"])
        self.assertIn("no commit", reply["error"])
        commands = [shlex.split(command) for command in re.findall(r"`(git [^`]+)`", reply["error"])]
        self.assertFalse([command for command in commands if path in command])
        for command in commands:
            self.run_command(*command)
        self.assertEqual(before, self.state_of(path))
        return [path for command in commands for path in command[command.index("--") + 1:]]

    def test_the_text_of_finalization_is_restored_by_the_named_command(self) -> None:
        """Nobody staged the files yet, so no commit and no index holds their text. The commands lose no text."""
        session, _ = self.reserved()
        file, plan = self.worktree / PROGRESS, self.worktree / FIRST.archived_task / "plan.md"
        finished, listed = file.read_text(), plan.read_text()
        note = finished + "\nA note of a person.\n"
        self.keep_text(note)
        changes = {"a missing file": plan.unlink, "another mode": lambda: file.chmod(0o755),
                   "a kept text": lambda: file.write_text(note),
                   "a kept staged text": lambda: self.stage_only(PROGRESS, note),
                   "the text of the base": lambda: file.write_text(self.git(
                       self.worktree, "show", f"HEAD:{PROGRESS}") + "\n")}
        for label, change in changes.items():
            with self.subTest(change=label):
                change()
                self.settle(session, "create")
                self.assertEqual((finished, listed), (file.read_text(), plan.read_text()))
                self.assertEqual(0, file.stat().st_mode & 0o100)

    def test_a_text_that_no_commit_keeps_is_not_restored(self) -> None:
        session, _ = self.reserved()
        file, product = self.worktree / PROGRESS, f"product-{FIRST.name}"
        finished, delivered = file.read_text(), (self.worktree / product).read_text()
        note = finished + "\nA note of a person.\n"

        def stored() -> None:
            file.write_text(note)
            self.git(self.worktree, "hash-object", "-w", "--", PROGRESS)

        def staged_twice() -> None:
            self.write(self.worktree, {"note": "A staged note.\n"})
            self.git(self.worktree, "add", "--", "note")
            self.write(self.worktree, {"note": "Another note.\n"})

        changes = {"another text": (PROGRESS, lambda: file.write_text(note)),
                   "another staged text": (PROGRESS, lambda: self.stage_only(PROGRESS, note)),
                   "an object without a ref": (PROGRESS, stored),
                   "a returned file": (FIRST.spec, lambda: self.write(self.worktree, {FIRST.spec: note})),
                   "a file outside the closure": (product, lambda: self.write(self.worktree, {product: note})),
                   "an added file with another staged text": ("note", staged_twice)}
        for label, (path, change) in changes.items():
            with self.subTest(change=label):
                change()
                self.assertEqual([], self.assert_unsaved(session, path))
            self.git(self.worktree, "read-tree", "HEAD")
            self.write(self.worktree, {PROGRESS: finished, product: delivered})
            for extra in (FIRST.spec, "note"):
                (self.worktree / extra).unlink(missing_ok=True)
        self.named(session, "create")

    def test_a_refusal_restores_only_files_without_a_text_to_lose(self) -> None:
        session, _ = self.reserved()
        file, plan = self.worktree / PROGRESS, f"{FIRST.archived_task}/plan.md"
        listed = (self.worktree / plan).read_text()
        file.write_text(file.read_text() + "\nA note of a person.\n")
        (self.worktree / plan).unlink()
        self.assertEqual([plan], self.assert_unsaved(session, PROGRESS))
        self.assertEqual(listed, (self.worktree / plan).read_text())
        self.assertEqual([], self.assert_unsaved(session, PROGRESS))

    def begun_without_objects(self) -> tuple[Session, dict[str, str], list[str]]:
        """Resume a closure whose files are no Git objects, as after an earlier version or a cleanup of Git."""
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        rows = session.ask("begin-closure", target_tip=pinned)
        session.kill()
        listed = self.git(self.project, "rev-list", "--objects", "--all").splitlines()
        reachable = {line.split()[0] for line in listed}
        lost = {row["path"]: row["after"][1] for row in rows if row["after"] and row["after"][1] not in reachable}
        for blob in set(lost.values()):
            (self.common / "objects" / blob[:2] / blob[2:]).unlink()
        self.assertLessEqual({PROGRESS, STATE}, lost.keys())
        return self.session(), {"branch": FIRST.closure, "target_tip": pinned}, sorted(lost)

    def test_a_closure_without_stored_files_is_reserved_while_the_files_are_intact(self) -> None:
        session, request, _ = self.begun_without_objects()
        session.ask("reserve-closure-branch", **request)
        self.assertEqual("tree", self.git(self.project, "cat-file", "-t", self.attempts()[0]["tree"]))
        file = self.worktree / PROGRESS
        finished = file.read_text()
        file.unlink()
        self.settle(session, "create")
        self.assertEqual(finished, file.read_text())
        self.assert_completed(session, "create")

    def refused_without_object(self, change: Callable[[Path], object]) -> None:
        """Only the file that is not as Finalization left it is named. Nothing is reserved until it is right again."""
        session, request, lost = self.begun_without_objects()
        file, refs = self.worktree / PROGRESS, self.git(self.project, "for-each-ref")
        finished = file.read_text()
        change(file)
        self.refused(session, "reserve-closure-branch", PROGRESS, **request)
        error = session.send("reserve-closure-branch", **request)["error"]
        self.assertEqual([PROGRESS], [path for path in lost if path in error], error)
        self.assertEqual(refs, self.git(self.project, "for-each-ref"))
        self.assertEqual([], self.attempts() if "closure_attempts" in self.record() else [])
        self.assertNotIn("publication", self.record()["intent"])
        file.unlink(missing_ok=True)
        file.write_text(finished)
        session.ask("reserve-closure-branch", **request)
        self.named(session, "create")

    def interrupt_storage(self, change: Callable[[Path], object]) -> None:
        """Change the file between its successful comparison and the actual Git write."""
        path = self.worktree / "note"
        path.write_text("Original text.\n")
        identity = delivery_closure.worktree_identity(self.worktree, path.name)
        delta = (delivery_closure.Change(path.name, None, identity),)
        store = delivery_closure.store_file

        def interrupt(root: Path, name: str) -> str:
            change(root / name)
            return store(root, name)

        with patch.object(delivery_closure, "store_file", interrupt):
            with self.assertRaisesRegex(Blocked, path.name):
                delivery_closure.store_first_tree(self.worktree, "HEAD", delta)

    def test_a_file_changed_during_storage_is_not_reserved(self) -> None:
        self.interrupt_storage(lambda path: path.write_text("Replacement.\n"))

    def test_a_file_lost_during_storage_is_named(self) -> None:
        self.interrupt_storage(Path.unlink)

    def test_a_changed_file_without_an_object_is_not_reserved(self) -> None:
        self.refused_without_object(lambda file: file.write_text("A note of a person.\n"))

    def test_a_missing_file_without_an_object_is_not_reserved(self) -> None:
        self.refused_without_object(Path.unlink)

    def test_a_file_with_another_mode_and_without_an_object_is_not_reserved(self) -> None:
        self.refused_without_object(lambda file: file.chmod(0o755))

    def test_a_link_to_the_same_text_without_an_object_is_not_reserved(self) -> None:
        def link(file: Path) -> None:
            file.rename(self.work / "moved")
            file.symlink_to(self.work / "moved")

        self.refused_without_object(link)

    def test_a_closure_without_stored_files_names_the_cause(self) -> None:
        """An earlier version began or reserved the first closure without its files as Git objects."""
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        rows = session.ask("begin-closure", target_tip=pinned)
        kept = next(row["after"][1] for row in rows if row["path"] == PROGRESS)
        lost = self.common / "objects" / kept[:2] / kept[2:]
        lost.unlink(missing_ok=True)
        request = {"branch": FIRST.closure, "target_tip": pinned}
        file = self.worktree / PROGRESS
        finished = file.read_text()
        file.write_text(finished + "\nA note of a person.\n")
        self.refused(session, "reserve-closure-branch", "Git object", PROGRESS, **request)
        file.unlink()
        self.refused(session, "reserve-closure-branch", "Git object", PROGRESS, **request)
        file.write_text(finished)
        session.ask("reserve-closure-branch", **request)
        tree = self.attempts()[0]["tree"]
        (self.common / "objects" / tree[:2] / tree[2:]).unlink(missing_ok=True)
        (self.worktree / FIRST.archived_spec).unlink()
        self.refused(session, "closure-step", FIRST.archived_spec, tree, "Git object")

    def test_a_delivery_without_a_managed_worktree_starts_from_its_older_tip(self) -> None:
        """Its first closure may start at a later tip, while the checkout is still at the accepted one."""
        record = self.record()
        record.pop("workspace", None)
        self.record_file().write_text(json.dumps(record))
        session = self.session()
        session.ask("begin-closure", target_tip=self.git(self.worktree, "rev-parse", "HEAD"))
        later = self.move_base({"elsewhere": "changed\n"})
        session.ask("reserve-closure-branch", branch=FIRST.closure, target_tip=later)
        self.assert_completed(session, "create")
        self.assertEqual(later, self.attempts()[0]["parent"])

    def test_an_older_accepted_tip_needs_no_way_back(self) -> None:
        record = self.record()
        record.pop("workspace", None)
        self.record_file().write_text(json.dumps(record))
        session = self.session()
        session.ask("begin-closure", target_tip=self.git(self.worktree, "rev-parse", "HEAD"))
        later = self.move_base({"elsewhere": "changed\n"})
        session.ask("reserve-closure-branch", branch=FIRST.closure, target_tip=later)
        self.named(session, "create")


class TwoSpecifications(ClosureFixture):
    """Two deliveries that wait for their closure on one pinned tip."""

    stage = "both"
    specifications = (FIRST, SECOND)

    def finish(self, chosen: Specification) -> None:
        self.select(chosen)
        session = self.session()
        self.commit_first(session)
        self.follow(session)
        session.kill()

    def test_two_specifications_close_with_the_entries_of_both(self) -> None:
        self.finish(SECOND)
        self.assert_attempts(("published", 10))
        self.finish(FIRST)
        self.assert_entries(self.live())
        self.assert_attempts(("superseded", None), ("published", 11))
        for chosen in (FIRST, SECOND):
            self.select(chosen)
            self.assert_archived(self.live(), chosen)
            stack = self.record()["receipts"][1]["evidence"]["stack"]
            changed = {path for entry in stack for path, _ in entry["changes"]}
            self.assertTrue(changed)
            self.assertFalse(changed & set(OPERATIONS))
        self.assert_links_resolve(self.live())

    def test_the_branch_of_a_planned_rebuild_is_refused_to_another_delivery(self) -> None:
        holder = self.session()
        self.commit_first(holder)
        planned = holder.ask("rebuild-closure", target_tip=self.other_run())
        self.assertEqual("", self.git(self.project, "for-each-ref", f"refs/heads/{planned['branch']}"))
        self.select(SECOND)
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        session.ask("begin-closure", target_tip=pinned)
        for branch in (planned["branch"], FIRST.closure):
            self.refused(session, "reserve-closure-branch", branch=branch, target_tip=pinned)
        session.ask("reserve-closure-branch", branch=SECOND.closure, target_tip=pinned)

    def test_the_branch_of_a_replaced_plan_stays_reserved(self) -> None:
        """No ref and no current intent names it, but the record still does."""
        holder = self.session()
        self.commit_first(holder)
        planned = holder.ask("rebuild-closure", target_tip=self.other_run())
        later = holder.ask("rebuild-closure", target_tip=self.move_base({PROGRESS: self.live_text(PROGRESS) + "\nMore.\n"}))
        self.assertNotEqual(planned["branch"], later["branch"])
        self.select(SECOND)
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        session.ask("begin-closure", target_tip=pinned)
        self.refused(session, "reserve-closure-branch", branch=planned["branch"], target_tip=pinned)

    def test_a_rebuild_skips_a_branch_that_another_delivery_reserved(self) -> None:
        holder = self.session()
        self.commit_first(holder)
        self.select(SECOND)
        session = self.session()
        pinned = self.git(self.worktree, "rev-parse", "HEAD")
        session.ask("begin-closure", target_tip=pinned)
        session.ask("reserve-closure-branch", branch=f"{FIRST.closure}-2", target_tip=pinned)
        planned = holder.ask("rebuild-closure", target_tip=self.other_run())
        self.assertEqual(f"{FIRST.closure}-3", planned["branch"])


if __name__ == "__main__":
    unittest.main()
