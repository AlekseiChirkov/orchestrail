#!/usr/bin/env python3
"""Closures of parallel deliveries on a moving base, with real sessions, worktrees and a simulated host.

The real helper finalizes each specification once. Every test starts from a copy of that result.
"""

from __future__ import annotations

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

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from delivery_controller import Checkpoints
from delivery_git import Pull, freeze
from delivery_knowledge import OPERATIONS
from delivery_locks import held_locks
from delivery_state import Binding, Lease, file_digest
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
        if self.git(self.worktree, "branch", "--show-current") != step["branch"]:
            self.run_command("git", "switch", "-q", step["branch"])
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
        self.assertEqual("write", session.ask("closure-step")["step"])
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
