#!/usr/bin/env python3
"""Exercise merges of parallel deliveries between real session processes in disposable repositories."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Event, Thread
from time import monotonic, sleep
from typing import Any
import unittest
from unittest import mock

from delivery_controller import Checkpoints
from delivery_git import Pull
from delivery_locks import SessionLocks
from delivery_state import RECORD_LIMIT, Binding, Blocked, Lease, bind, record_digest
from testing_evidence import parse_native


SCRIPTS = Path(__file__).resolve().parent
LOCKS_SPEC = importlib.util.spec_from_file_location("lock_fixture", SCRIPTS / "check-delivery-locks.py")
assert LOCKS_SPEC is not None and LOCKS_SPEC.loader is not None
LOCKS = importlib.util.module_from_spec(LOCKS_SPEC)
LOCKS_SPEC.loader.exec_module(LOCKS)
# These scenarios keep several sessions open, so a loaded host needs more time than the lock tests.
LOCKS.LIMIT = 120

THIRD = ".ai/specs/third.md"
WAIT_LIMIT = 1200
MERGED_AT = "2026-12-26T00:00:00Z"
# Runs the session with a clock that the test moves forward, so no test waits for a limit.
CLOCKED = """
import runpy, sys, time
from pathlib import Path
real, offset = time.monotonic, Path(sys.argv[1])
time.monotonic = lambda: real() + float(offset.read_text())
sys.argv = sys.argv[2:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
"""
Files = dict[str, str | None]


@dataclass
class Delivery:
    """A delivery whose stack is accepted and ready to merge."""

    binding: Binding
    pulls: list[Pull]

    @property
    def spec(self) -> str:
        return self.binding.spec


class Session:
    """The caller of one open session process."""

    def __init__(self, process: subprocess.Popen[str], offset: Path) -> None:
        self.process = process
        self.offset = offset

    def pass_time(self, seconds: float) -> None:
        self.offset.write_text(str(float(self.offset.read_text()) + seconds))

    def send(self, action: str, **request: Any) -> dict[str, Any]:
        self.process.stdin.write(json.dumps({"action": action, **request}) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())

    def ask(self, action: str, **request: Any) -> Any:
        reply = self.send(action, **request)
        if not reply["ok"]:
            raise AssertionError(f"{action} was refused: {reply}")
        return reply["result"]

    def kill(self) -> None:
        self.process.kill()
        self.process.wait(timeout=LOCKS.LIMIT)


class IntegrationFixture(LOCKS.LockFixture):
    """Deliveries in linked worktrees and a provider that the test plays with Git objects."""

    def setUp(self) -> None:
        super().setUp()
        self.git(self.main, "config", "maintenance.auto", "false")
        self.git(self.main, "update-ref", "refs/remotes/origin/release", self.tip)
        self.sessions = 0

    # The base branch

    def live(self, base: str = "dev") -> str:
        return self.git(self.main, "rev-parse", f"refs/remotes/origin/{base}")

    def publish(self, commit: str, base: str = "dev") -> str:
        self.git(self.main, "update-ref", f"refs/remotes/origin/{base}", commit)
        return commit

    def commit(self, files: Files, parents: Iterable[str], tree: str) -> str:
        """Commit a tree with changed files and leave every checkout alone."""
        environment = {**os.environ, "GIT_INDEX_FILE": str(self.main / ".git/fixture-index")}

        def run(*arguments: str, data: str | None = None) -> str:
            return subprocess.run(["git", "-C", str(self.main), *arguments], input=data, env=environment, text=True,
                                  capture_output=True, check=True).stdout.strip()

        run("read-tree", tree)
        for path, content in files.items():
            if content is None:
                run("update-index", "--force-remove", "--", path)
            else:
                blob = run("hash-object", "-w", "--stdin", data=content)
                run("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
        links = [argument for parent in parents for argument in ("-p", parent)]
        return run("commit-tree", *links, "-m", "Change the base", run("write-tree"))

    def advance(self, files: Files, base: str = "dev") -> str:
        """Let somebody else change the base branch."""
        live = self.live(base)
        return self.publish(self.commit(files, [live], live), base)

    def merged_tree(self, target: str, head: str) -> str:
        return self.git(self.main, "merge-tree", "--write-tree", target, head)

    def land(self, pull: Pull, *, onto: str | None = None, extra: Files | None = None, base: str = "dev") -> Pull:
        """Merge a pull request on the provider and return what the provider then reports."""
        target = onto or self.live(base)
        merge = self.commit(extra or {}, [target, pull.head], self.merged_tree(target, pull.head))
        self.publish(merge, base)
        return replace(pull, base=base, state="merged", merge_commit=merge, merged_at=MERGED_AT)

    # Deliveries

    def ready(self, root: Path, spec: str, *parts: Files, numbers: Iterable[int], base: str = "dev",
              branches: Iterable[str] = (), without_policy: bool = False) -> Delivery:
        """Develop one pull request per part and accept the stack, each on top of the previous one."""
        tip, name = self.live(base), Path(spec).stem
        self.git(root, "switch", "-q", "--detach", tip)
        self.git(root, "switch", "-q", "-C", f"fixture-{name}-{base}")
        (root / spec).parent.mkdir(parents=True, exist_ok=True)
        if not (root / spec).exists():
            (root / spec).write_text("# Example\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Pass.\n")
        origin = self.git(root, "remote", "get-url", "origin")
        binding = bind(root, spec, base, origin, tip, repository_id=self.REPOSITORY)
        task = root / ".ai/tasks/todo" / f"task-{name}"
        task.mkdir(parents=True)
        (task / "state.md").write_text(f"spec_path: {spec}\n")
        names = [*branches] or [f"feature/{name}-{index}" for index, _ in enumerate(parts, 1)]
        with Lease(binding) as lease:
            if without_policy:
                record = lease.read()
                del record["testing_policy"]
                lease.write(record)
            lease.begin("draft", {"spec": spec})
            lease.accept("draft", {"reviewed_digest": binding.original_digest})
            lease.begin("development", {"spec": spec, "reviewed_digest": binding.original_digest})
            pulls, candidates, point, parent = [], [], tip, base
            for number, files, branch in zip(numbers, parts, names, strict=True):
                head = self.commit(files, [point], point)
                self.git(root, "branch", "-f", branch, head)
                pulls.append(Pull(binding.origin, number, parent, branch, head, "open", False))
                candidates.append({
                    "pr": f"https://github.com/{binding.origin}/pull/{number}", "branch": branch,
                    "original_tip": head, "base_commit": point,
                    "pr_receipt": {"state": "OPEN", "base_ref": parent, "head_sha": head}})
                point, parent = head, branch
            Checkpoints(binding, lease).ready_stack(task, {
                "command": "pre-review", "status": "ready",
                "resolution": {"task_path": str(task), "spec_path": str(root / spec)},
                "repositories": [{"path": str(root), "base_branch": base, "candidates": candidates}]}, pulls)
        return Delivery(binding, pulls)

    REPOSITORY = 12

    def integrated(self, delivery: Delivery, count: int = 1) -> None:
        """Merge the first pull requests and accept them, without the actions under test."""
        with Lease(delivery.binding) as lease:
            for index, pull in enumerate(delivery.pulls[:count], 1):
                target = self.live(delivery.binding.base)
                receipt = self.land(pull, base=delivery.binding.base)
                lease.begin("integration", {"number": pull.number, "head": pull.head, "original_base": pull.base,
                                            "destination": delivery.binding.base, "target_tip": target,
                                            "expected_tree": self.merged_tree(target, pull.head)})
                lease.accept("integration", {**asdict(receipt), "accepted_target": receipt.merge_commit},
                             advance=index == len(delivery.pulls))

    def record_file(self, delivery: Delivery) -> Path:
        return delivery.binding.common_dir / "orchestrail-delivery" / f"{delivery.binding.key}.json"

    def record(self, delivery: Delivery) -> dict[str, Any]:
        return json.loads(self.record_file(delivery).read_bytes())

    # Sessions

    def session(self, delivery: Delivery, *extra: str) -> Session:
        """Open a session of a delivery that ends with the test."""
        binding = delivery.binding
        self.sessions += 1
        offset = self.base / f"clock-{self.sessions}"
        offset.write_text("0")
        script = self.base / "clocked-session.py"
        script.write_text(CLOCKED)
        process = self.enterContext(self.open_session(
            [str(offset), str(LOCKS.SESSION), "--root", str(binding.root), "--spec", binding.spec,
             "--base", binding.base, "--origin", self.git(binding.root, "remote", "get-url", "origin"),
             "--target-tip", self.live(binding.base), "--repository-id", str(binding.repository_id),
             *(extra or ("--resume",))], script=script))
        return Session(process, offset)

    def policy(self, delivery: Delivery, tip: str) -> dict[str, Any]:
        return {"repository": delivery.binding.origin, "repository_id": delivery.binding.repository_id,
                "target": delivery.binding.base, "target_tip": tip, "allow_merge_commit": True,
                "linear_history": False, "strict_up_to_date": False, "auto_delete_heads": False}

    def request(self, session: Session, delivery: Delivery, pull: Pull, tip: str | None = None) -> dict[str, Any]:
        """Ask for the next provider request of a pull request."""
        tip = tip or self.live(delivery.binding.base)
        return session.send("begin-publication", pull=asdict(pull), target_tip=tip, policy=self.policy(delivery, tip))

    def plan(self, session: Session, delivery: Delivery, pull: Pull) -> dict[str, Any]:
        """Plan the merge on the live base, or plan it again when the base moved."""
        live = self.live(delivery.binding.base)
        intent = session.ask("status")["intent"]
        if intent is not None and intent["target_tip"] == live:
            return {"ok": True}
        return session.send("begin-merge" if intent is None else "replan-merge", target_tip=live,
                            verified_tree=self.merged_tree(live, pull.head))

    def acquired(self, session: Session) -> bool:
        return session.ask("acquire-integration")["acquired"]

    def take(self, session: Session) -> None:
        self.assertTrue(self.acquired(session), "the integration lock is free and was not acquired")

    def try_merge(self, session: Session, delivery: Delivery, pull: Pull) -> dict[str, Any]:
        """Go from the lock to the merge request and return the first refusal or the request."""
        reply = session.send("acquire-integration")
        if not reply["ok"]:
            return reply
        self.assertTrue(reply["result"]["acquired"], reply)
        reply = self.plan(session, delivery, pull)
        return self.request(session, delivery, pull) if reply["ok"] else reply

    def requested(self, session: Session, delivery: Delivery, pull: Pull) -> dict[str, Any]:
        reply = self.try_merge(session, delivery, pull)
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(reply["result"]["action"], "merge")
        return reply["result"]

    def settle(self, session: Session, delivery: Delivery, receipt: Pull) -> dict[str, Any]:
        return session.send("reconcile-publication", pull=asdict(receipt),
                            target_tip=self.live(delivery.binding.base))

    def merge(self, session: Session, delivery: Delivery, pull: Pull) -> str:
        """Merge a pull request through the session and return the merge commit."""
        self.requested(session, delivery, pull)
        receipt = self.land(pull, base=delivery.binding.base)
        reply = self.settle(session, delivery, receipt)
        self.assertTrue(reply["ok"], reply)
        accepted = self.record(delivery)["receipts"][-1]
        self.assertEqual((accepted["stage"], accepted["evidence"]["merge_commit"]),
                         ("integration", receipt.merge_commit))
        return receipt.merge_commit

    def refused(self, reply: dict[str, Any], *parts: str, code: str | None = None) -> None:
        self.assertFalse(reply["ok"], reply)
        if code is not None:
            self.assertEqual(reply.get("code"), code, reply)
        for part in parts:
            self.assertIn(part, reply["error"])

    def assert_lock_free(self, session: Session) -> None:
        """Another session of the same base gets the lock, and gives it back."""
        self.assertTrue(self.acquired(session), "the integration lock is still held")
        self.assertEqual(session.ask("release-integration"), {"released": True})

    def pair(self) -> tuple[Delivery, Delivery]:
        """Two deliveries with one pull request each and disjoint changes."""
        return (self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1]),
                self.ready(self.linked, LOCKS.OTHER, {"second.txt": "second\n"}, numbers=[2]))


class IntegrationLockTests(IntegrationFixture):
    """Who may send a merge request, and when the lock is free again."""

    def test_a_merge_request_without_the_lock_is_refused_and_stores_nothing(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        pull, = delivery.pulls
        session = self.session(delivery)
        self.assertTrue(self.plan(session, delivery, pull)["ok"])
        before = self.record_file(delivery).read_bytes()
        self.refused(self.request(session, delivery, pull), code="integration-lock-required")
        self.assertEqual(self.record_file(delivery).read_bytes(), before)
        self.requested(session, delivery, pull)
        self.assertEqual(len(self.record(delivery)["pending_provider_effects"]), 1)

    def test_a_released_lock_allows_no_further_merge_request(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        pull, = delivery.pulls
        session = self.session(delivery)
        self.take(session)
        self.assertTrue(self.plan(session, delivery, pull)["ok"])
        self.assertEqual(session.ask("release-integration"), {"released": True})
        self.refused(self.request(session, delivery, pull), code="integration-lock-required")
        self.assertEqual(self.record(delivery)["pending_provider_effects"], {})

    def test_a_retarget_needs_no_lock(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, {"next.txt": "next\n"}, numbers=[1, 2])
        self.integrated(delivery)
        session = self.session(delivery)
        self.assertTrue(self.plan(session, delivery, delivery.pulls[1])["ok"])
        reply = self.request(session, delivery, delivery.pulls[1])
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(reply["result"]["action"], "retarget")

    def test_two_processes_merge_one_after_the_other_and_the_second_plans_on_the_new_tip(self) -> None:
        deliveries = self.pair()
        sessions = [self.session(delivery) for delivery in deliveries]
        for session, delivery in zip(sessions, deliveries, strict=True):
            self.assertTrue(self.plan(session, delivery, delivery.pulls[0])["ok"])
        start, waited, rows, errors = Barrier(2), Event(), [], []

        def deliver(session: Session, delivery: Delivery) -> None:
            pull, = delivery.pulls
            try:
                start.wait(timeout=LOCKS.LIMIT)
                while not (reply := session.ask("acquire-integration"))["acquired"]:
                    waited.set()
                    session.pass_time(reply["wait_seconds"])
                    sleep(0.05)
                reply = self.plan(session, delivery, pull)
                if not reply["ok"]:
                    raise AssertionError(reply)
                began = monotonic()
                reply = self.request(session, delivery, pull)
                if not reply["ok"]:
                    raise AssertionError(reply)
                # The provider answers after the other process tried to get the lock.
                if not waited.wait(timeout=LOCKS.LIMIT / 3):
                    raise AssertionError("the other process did not have to wait for the lock")
                receipt = self.land(pull)
                rows.append((began, monotonic(), reply["result"]["intent"]["target_tip"], receipt.merge_commit))
                session.ask("reconcile-publication", pull=asdict(receipt), target_tip=receipt.merge_commit)
                session.ask("release-integration")
            except Exception as error:  # A thread cannot fail the test itself.
                errors.append(error)

        threads = [Thread(target=deliver, args=pair) for pair in zip(sessions, deliveries, strict=True)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2 * LOCKS.LIMIT)
        self.assertEqual(errors, [])
        first, second = sorted(rows)
        self.assertLess(first[1], second[0], "the merge requests overlap in time")
        self.assertEqual((first[2], second[2]), (self.tip, first[3]))
        self.assertEqual(self.git(self.main, "rev-list", "--first-parent", f"{self.tip}..{self.live()}").split(),
                         [second[3], first[3]])

    def test_a_confirmed_merge_frees_the_lock(self) -> None:
        first, second = self.pair()
        holder, other = self.session(first), self.session(second)
        self.requested(holder, first, first.pulls[0])
        self.assertFalse(self.acquired(other))
        reply = self.settle(holder, first, self.land(first.pulls[0]))
        self.assertTrue(reply["ok"], reply)
        self.assert_lock_free(other)

    def test_waiting_for_checks_leaves_the_lock_to_others(self) -> None:
        first, second = self.pair()
        waiting, other = self.session(first), self.session(second)
        self.assertTrue(self.plan(waiting, first, first.pulls[0])["ok"])
        self.take(waiting)
        self.assertFalse(self.acquired(other))
        waiting.ask("schedule-poll", retry_after=30)
        self.assert_lock_free(other)
        self.assertFalse(waiting.ask("poll-pending")["ready"])

    def test_a_run_that_stops_leaves_the_lock_to_others(self) -> None:
        first, second = self.pair()
        stopping, other = self.session(first), self.session(second)
        self.take(stopping)
        self.assertFalse(self.acquired(other))
        self.assertEqual(stopping.ask("report", blocker="a required check failed")["outcome"], "blocked")
        self.assert_lock_free(other)

    def test_a_pending_merge_keeps_the_lock_until_its_result_is_known(self) -> None:
        first, second = self.pair()
        holder, other = self.session(first), self.session(second)
        intent = self.requested(holder, first, first.pulls[0])["intent"]
        before = self.record_file(first).read_bytes()
        self.refused(holder.send("release-integration"), "pending")
        holder.ask("schedule-poll")
        holder.ask("report", blocker="the result of the merge is unknown")
        self.assertFalse(self.acquired(other))
        self.assertEqual(self.record(first)["pending_provider_effects"], json.loads(before)["pending_provider_effects"])
        holder.ask("confirm-unapplied", intent=intent, pull=asdict(first.pulls[0]), target_tip=self.live(),
                   provider_outcome="transient-no-effect")
        self.assertEqual(holder.ask("release-integration"), {"released": True})
        self.assert_lock_free(other)

    def test_a_repeated_acquire_or_release_has_the_same_result(self) -> None:
        first, second = self.pair()
        holder, other = self.session(first), self.session(second)
        self.assertEqual([holder.ask("acquire-integration") for _ in range(2)], [{"acquired": True}] * 2)
        self.assertFalse(self.acquired(other))
        # The caller repeats a release whose reply was lost; one release ends both acquisitions.
        self.assertEqual(holder.ask("release-integration"), {"released": True})
        self.assert_lock_free(other)
        self.assertEqual(holder.ask("release-integration"), {"released": True})
        self.assert_lock_free(other)

    def test_a_wait_ends_at_the_limit_with_the_fields_of_the_holder(self) -> None:
        first, second = self.pair()
        holder, waiting = self.session(first), self.session(second)
        self.take(holder)
        record, path = self.record_file(second).read_bytes(), self.integration_lock("dev")
        described = path.read_bytes()
        reply = waiting.ask("acquire-integration")
        self.assertEqual(set(reply), {"acquired", "holder", "wait_seconds", "remaining_seconds"})
        self.assertIs(reply["acquired"], False)
        self.assertGreaterEqual(reply["wait_seconds"], 5)
        self.assertGreater(reply["remaining_seconds"], WAIT_LIMIT - LOCKS.LIMIT)
        self.assertLessEqual(reply["remaining_seconds"], WAIT_LIMIT)
        waiting.pass_time(WAIT_LIMIT - 100)
        reply = waiting.ask("acquire-integration")
        self.assertIs(reply["acquired"], False)
        self.assertGreater(reply["remaining_seconds"], 0)
        self.assertLessEqual(reply["remaining_seconds"], 100)
        waiting.pass_time(101)
        reply = waiting.send("acquire-integration")
        self.refused(reply, code="integration-lock-timeout")
        self.assert_holder(reply, "integration", holder.process.pid, first.spec, self.main)
        self.assertEqual((self.record_file(second).read_bytes(), path.read_bytes()), (record, described))
        self.assertIsNone(holder.process.poll())
        self.requested(holder, first, first.pulls[0])

    def test_a_new_wait_has_the_whole_limit(self) -> None:
        first, second = self.pair()
        holder, waiting = self.session(first), self.session(second)
        self.take(holder)
        self.assertFalse(self.acquired(waiting))
        waiting.pass_time(WAIT_LIMIT - 100)
        self.assertFalse(self.acquired(waiting))
        holder.ask("release-integration")
        self.assert_lock_free(waiting)
        self.take(holder)
        waiting.pass_time(200)
        reply = waiting.ask("acquire-integration")
        self.assertIs(reply["acquired"], False)
        self.assertGreater(reply["remaining_seconds"], WAIT_LIMIT - LOCKS.LIMIT)

    def test_a_delivery_that_is_not_ready_to_merge_cannot_take_the_lock(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        record = self.record(delivery)
        record.update(stage="development", receipts=record["receipts"][:1])
        self.record_file(delivery).write_text(json.dumps(record))
        self.refused(self.session(delivery).send("acquire-integration"), "development")

    def test_a_lock_that_is_free_after_the_limit_is_acquired(self) -> None:
        first, second = self.pair()
        holder, waiting = self.session(first), self.session(second)
        self.take(holder)
        self.assertFalse(self.acquired(waiting))
        waiting.pass_time(WAIT_LIMIT + 1)
        for _ in range(2):  # The limit stays reached while the lock is held.
            self.refused(waiting.send("acquire-integration"), code="integration-lock-timeout")
        holder.ask("release-integration")
        self.merge(waiting, second, second.pulls[0])

    def test_the_wait_for_the_lock_does_not_use_up_the_time_for_checks(self) -> None:
        first, second = self.pair()
        holder, waiting = self.session(first), self.session(second)
        self.assertTrue(self.plan(waiting, second, second.pulls[0])["ok"])
        waiting.ask("schedule-poll")
        waiting.pass_time(60)
        self.assertTrue(waiting.ask("poll-pending")["ready"])
        self.take(holder)
        self.assertFalse(self.acquired(waiting))
        waiting.pass_time(WAIT_LIMIT - 100)
        holder.ask("release-integration")
        self.requested(waiting, second, second.pulls[0])

    def test_a_wait_for_the_lock_extends_the_time_for_checks_only_by_their_common_part(self) -> None:
        first, second = self.pair()
        lost = self.session(first)
        self.requested(lost, first, first.pulls[0])
        lost.kill()
        waiting, holder = self.session(first), self.session(second)
        self.take(holder)
        self.assertFalse(self.acquired(waiting))
        waiting.pass_time(800)
        waiting.ask("schedule-poll")
        waiting.pass_time(300)
        holder.ask("release-integration")
        self.take(waiting)
        # The polls began 300 seconds before the lock was free, so 900 seconds remain from here.
        waiting.pass_time(700)
        self.assertTrue(waiting.ask("poll-pending")["ready"])
        waiting.pass_time(210)
        self.refused(waiting.send("poll-pending"), "budget exhausted")

    def test_a_pending_merge_has_a_limited_time_for_its_result_while_the_lock_is_held(self) -> None:
        first, second = self.pair()
        holder, other = self.session(first), self.session(second)
        self.requested(holder, first, first.pulls[0])
        holder.ask("schedule-poll")
        holder.pass_time(700)
        self.assertTrue(holder.ask("poll-pending")["ready"])
        # A repeated acquire or poll request gives no further time.
        self.take(holder)
        holder.ask("schedule-poll")
        holder.pass_time(210)
        self.refused(holder.send("poll-pending"), "budget exhausted")
        self.assertFalse(self.acquired(other))

    def test_a_session_that_ends_frees_the_lock_and_its_pending_merge_still_protects_the_base(self) -> None:
        first, second = self.pair()
        pull, = first.pulls
        other = self.session(second)
        for label, last in (("the end of its input", ""), ("an exception", "x" * (RECORD_LIMIT + 2))):
            with self.subTest(ends_with=label):
                ending = self.session(first)
                intent = self.requested(ending, first, pull)["intent"]
                self.assertFalse(self.acquired(other))
                ending.process.stdin.write(last)
                ending.process.stdin.close()
                self.assertEqual(ending.process.wait(timeout=LOCKS.LIMIT), 1 if last else 0)
                self.refused(self.try_merge(other, second, second.pulls[0]), first.spec)
                self.assertEqual(self.record(second)["pending_provider_effects"], {})
                other.ask("release-integration")
                resumed = self.session(first)
                resumed.ask("confirm-unapplied", intent=intent, pull=asdict(pull), target_tip=self.live(),
                            provider_outcome="transient-no-effect")
                resumed.kill()

    def test_merges_into_different_bases_do_not_wait_for_each_other(self) -> None:
        first = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        second = self.ready(self.linked, LOCKS.OTHER, {"second.txt": "second\n"}, numbers=[2], base="release")
        holder, other = self.session(first), self.session(second)
        self.requested(holder, first, first.pulls[0])
        self.merge(other, second, second.pulls[0])

    def integration_lock(self, base: str) -> Path:
        return self.lock_file("integration", f"example/delivery\n{base}")

    def test_the_lock_file_is_private_and_the_listing_names_its_holder(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        session = self.session(delivery)
        self.take(session)
        path = self.integration_lock("dev")
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        description = json.loads(path.read_text())
        self.assertEqual((description["type"], description["pid"], description["spec"], description["worktree"]),
                         ("integration", session.process.pid, LOCKS.SPEC, str(self.main)))

        def listed() -> list[dict[str, Any]]:
            _, replies = self.run_session(["--locks", "--root", str(self.main)])
            return [row["holder"] for row in replies[0]["locks"] if row["type"] == "integration"]

        self.assertEqual(listed(), [description])
        session.ask("release-integration")
        self.assertEqual(listed(), [])
        self.assertTrue(path.exists(), "a lock file is never deleted")

    def test_one_session_never_holds_the_allocation_and_the_integration_lock(self) -> None:
        with SessionLocks([(self.main, self.common)], spec=LOCKS.SPEC) as locks:
            self.assertTrue(hasattr(locks, "acquire_integration"), "the session locks have no integration lock")
            with locks.allocation():
                with self.assertRaisesRegex(Blocked, "allocation"):
                    locks.acquire_integration("example/delivery", "dev")
            locks.acquire_integration("example/delivery", "dev")
            with self.assertRaisesRegex(Blocked, "integration"):
                with locks.allocation():
                    self.fail("the allocation lock was granted beside the integration lock")
            locks.release_integration()
            with locks.allocation():
                pass

    def test_session_locks_that_end_free_the_integration_lock_too(self) -> None:
        for spec in (LOCKS.SPEC, LOCKS.OTHER):
            with SessionLocks([(self.main, self.common)], spec=spec) as locks:
                locks.acquire_integration("example/delivery", "dev")
        with self.assertRaisesRegex(Blocked, "session locks"):
            locks.acquire_integration("example/delivery", "dev")

    def test_an_allocation_of_another_process_does_not_delay_a_merge(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        session = self.session(delivery)
        descriptor = os.open(self.locks / "allocation.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            self.merge(session, delivery, delivery.pulls[0])
        finally:
            os.close(descriptor)


class InterruptedMergeTests(IntegrationFixture):
    """What a killed merge leaves behind for its own delivery and for others."""

    def test_a_run_killed_before_its_request_blocks_nobody_and_continues_on_the_new_tip(self) -> None:
        first, second = self.pair()
        killed, other = self.session(first), self.session(second)
        self.take(killed)
        self.assertTrue(self.plan(killed, first, first.pulls[0])["ok"])
        killed.kill()
        record = self.record(first)
        self.assertEqual((record["intent"]["target_tip"], record["pending_provider_effects"]), (self.tip, {}))
        merge = self.merge(other, second, second.pulls[0])
        resumed = self.session(first)
        self.merge(resumed, first, first.pulls[0])
        self.assertEqual(self.record(first)["receipts"][-1]["intent"]["target_tip"], merge)

    def test_a_run_killed_with_an_unsent_request_blocks_its_base_until_the_result_is_known(self) -> None:
        first, second = self.pair()
        third = self.ready(self.spare, THIRD, {"third.txt": "third\n"}, numbers=[3], base="release")
        pull, = first.pulls
        killed = self.session(first)
        intent = self.requested(killed, first, pull)["intent"]
        killed.kill()
        self.assertEqual(list(self.record(first)["pending_provider_effects"].values()), [intent])

        blocked = self.session(second)
        self.refused(self.try_merge(blocked, second, second.pulls[0]), first.spec)
        self.assertEqual(self.record(second)["pending_provider_effects"], {})
        blocked.kill()
        self.merge(self.session(third), third, third.pulls[0])

        resumed = self.session(first)
        resumed.ask("confirm-unapplied", intent=intent, pull=asdict(pull), target_tip=self.live(),
                    provider_outcome="transient-no-effect")
        self.merge(resumed, first, pull)
        self.merge(self.session(second), second, second.pulls[0])

    def test_a_run_killed_after_its_merge_blocks_its_base_until_it_is_reconciled(self) -> None:
        first, second = self.pair()
        killed = self.session(first)
        self.requested(killed, first, first.pulls[0])
        receipt = self.land(first.pulls[0])
        killed.kill()

        blocked = self.session(second)
        self.refused(self.try_merge(blocked, second, second.pulls[0]), first.spec)
        self.assertEqual(self.record(second)["pending_provider_effects"], {})
        blocked.kill()

        reply = self.settle(self.session(first), first, receipt)
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(self.record(first)["stage"], "finalization")
        self.merge(self.session(second), second, second.pulls[0])
        self.assertEqual(self.record(second)["receipts"][-1]["intent"]["target_tip"], receipt.merge_commit)

    def test_an_earlier_record_with_a_pending_merge_blocks_its_base_and_settles(self) -> None:
        first, second = self.pair()
        third = self.ready(self.spare, THIRD, {"third.txt": "third\n"}, numbers=[3], base="release")
        pull, = first.pulls
        # The fields and the pending effect that the version before the integration lock stored.
        with Lease(first.binding) as lease:
            controller = Checkpoints(first.binding, lease)
            plan = controller.next_merge(self.tip)
            controller.begin_merge(plan, plan.tree)
            lease.provider_pending(controller.publication_intent("integration", plan, "merge"), True)
        record = self.record(first)
        del record["checkout"]
        self.record_file(first).write_text(json.dumps(record, sort_keys=True) + "\n")

        blocked = self.session(second)
        self.refused(self.try_merge(blocked, second, second.pulls[0]), first.spec)
        blocked.kill()
        self.merge(self.session(third), third, third.pulls[0])

        resumed = self.session(first)
        self.assertEqual(self.record(first), record)
        receipt = self.land(pull)
        reply = self.settle(resumed, first, receipt)
        self.assertTrue(reply["ok"], reply)
        accepted = self.record(first)
        self.assertEqual((accepted["receipts"][:-1], accepted["receipts"][-1]["intent"]),
                         (record["receipts"], record["intent"]))
        self.merge(self.session(second), second, second.pulls[0])


class MovedBaseTests(IntegrationFixture):
    """Plans on a base that moved, and merges that landed on another tip than planned."""

    def planned(self, *parts: Files) -> tuple[Delivery, Session]:
        """A delivery with a plan on the starting tip, whose session holds the lock."""
        delivery = self.ready(self.main, LOCKS.SPEC, *parts, numbers=range(1, len(parts) + 1))
        session = self.session(delivery)
        self.take(session)
        self.assertTrue(self.plan(session, delivery, delivery.pulls[0])["ok"])
        return delivery, session

    def planned_again(self) -> tuple[Delivery, Session, str]:
        """A delivery with a second plan, on a tip that advanced from the starting tip."""
        delivery, session = self.planned({"first.txt": "first\n"})
        tip = self.advance({"elsewhere.txt": "planned\n"})
        self.assertEqual(self.plan(session, delivery, delivery.pulls[0]).get("error"), None)
        self.assertEqual(self.record(delivery)["intent"]["target_tip"], tip)
        return delivery, session, tip

    def replan(self, session: Session, pull: Pull, tip: str, tree: str | None = None) -> dict[str, Any]:
        return session.send("replan-merge", target_tip=tip, verified_tree=tree or self.merged_tree(tip, pull.head))

    def assert_unchanged_refusal(self, delivery: Delivery, session: Session, tip: str, *parts: str,
                                 tree: str | None = None) -> None:
        """A failed plan names its cause, changes no record and leads to no merge request."""
        pull = delivery.pulls[0]
        before = self.record_file(delivery).read_bytes()
        self.refused(self.replan(session, pull, tip, tree), *parts)
        self.assertEqual(self.record_file(delivery).read_bytes(), before)
        self.refused(self.request(session, delivery, pull))
        self.assertEqual(self.record(delivery)["pending_provider_effects"], {})

    def test_a_new_plan_binds_the_new_tip_and_keeps_the_earlier_plan_and_the_retarget(self) -> None:
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, {"next.txt": "next\n"}, numbers=[1, 2])
        self.integrated(delivery)
        pull = delivery.pulls[1]
        session = self.session(delivery)
        self.assertTrue(self.plan(session, delivery, pull)["ok"])
        self.assertTrue(self.request(session, delivery, pull)["ok"])
        retargeted = replace(pull, base="dev")
        self.assertTrue(self.settle(session, delivery, retargeted)["ok"])
        earlier = self.record(delivery)["intent"]

        tips = [self.advance({"elsewhere.txt": "one\n"})]
        self.take(session)
        replies = [session.ask("replan-merge", target_tip=tips[0], verified_tree=self.merged_tree(tips[0], pull.head))]
        middle = self.record(delivery)["intent"]
        self.assertEqual(middle, {**earlier, "target_tip": tips[0],
                                  "expected_tree": self.merged_tree(tips[0], pull.head)})
        tips.append(self.advance({"elsewhere.txt": "two\n"}))
        for _ in range(2):  # The second request repeats a plan whose reply was lost.
            replies.append(session.ask("replan-merge", target_tip=tips[1],
                                       verified_tree=self.merged_tree(tips[1], pull.head)))
        self.assertEqual([reply["target_tip"] for reply in replies], [tips[0], tips[1], tips[1]])
        self.assertEqual(self.record(delivery)["superseded_plans"], [earlier, middle])
        self.merge(session, delivery, retargeted)
        self.assertEqual(self.record(delivery)["receipts"][-1]["evidence"]["retarget"], earlier["retarget"])

    def test_a_new_plan_keeps_the_waits_that_the_provider_demanded(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        pull, = delivery.pulls
        session.ask("schedule-poll", retry_after=30)
        self.advance({"elsewhere.txt": "one\n"})
        self.refused(self.try_merge(session, delivery, pull), "fresh poll")
        session.pass_time(31)
        self.assertTrue(session.ask("poll-pending")["ready"])
        intent = self.requested(session, delivery, pull)["intent"]
        session.ask("confirm-unapplied", intent=intent, pull=asdict(pull), target_tip=self.live(),
                    provider_outcome="transient-no-effect", retry_after=600)
        self.advance({"elsewhere.txt": "two\n"})
        self.refused(self.try_merge(session, delivery, pull), "retry delay")
        session.kill()
        self.refused(self.try_merge(self.session(delivery), delivery, pull), "retry delay")

    def test_the_time_before_a_new_plan_does_not_use_up_the_time_for_checks(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        pull, = delivery.pulls
        session.ask("schedule-poll")
        self.advance({"elsewhere.txt": "other\n"})
        # The caller checks the merged tree on its own before it asks for the new plan.
        session.pass_time(1000)
        self.refused(self.try_merge(session, delivery, pull), "fresh poll")
        self.assertTrue(session.ask("poll-pending")["ready"])
        self.requested(session, delivery, pull)

    def test_a_repeated_plan_for_one_tip_gives_no_further_time_for_checks(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        pull, = delivery.pulls
        session.ask("schedule-poll")
        tip = self.advance({"elsewhere.txt": "other\n"})
        for seconds in (0, 400, 300, 210):
            session.pass_time(seconds)
            self.assertTrue(self.replan(session, pull, tip)["ok"])
        for action in ("schedule-poll", "poll-pending"):
            self.refused(session.send(action), "budget exhausted")
        self.refused(self.try_merge(session, delivery, pull), "budget exhausted")
        self.assertEqual(self.record(delivery)["pending_provider_effects"], {})

    def test_a_new_plan_gives_no_further_merge_attempts(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        pull, = delivery.pulls
        for number in range(3):
            self.advance({"elsewhere.txt": f"{number}\n"})
            intent = self.requested(session, delivery, pull)["intent"]
            session.ask("confirm-unapplied", intent=intent, pull=asdict(pull), target_tip=self.live(),
                        provider_outcome="transient-no-effect")
        self.advance({"elsewhere.txt": "last\n"})
        self.refused(self.try_merge(session, delivery, pull), "attempt limit")

    def test_an_advance_over_reviewed_paths_sends_no_request_and_names_the_paths(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n", "docs/guide.txt": "ours\n"},
                                         {"next.txt": "next\n"})
        started = self.live()
        for label, changed in (("the same file", ["first.txt", "docs/guide.txt"]), ("a later part", ["next.txt"]),
                               ("a file instead of a directory", ["docs"])):
            with self.subTest(advance=label):
                self.publish(started)
                tip = self.advance({**dict.fromkeys(changed, "theirs\n"), "elsewhere.txt": "other\n"})
                self.assert_unchanged_refusal(delivery, session, tip, *changed, tree="a" * 40)
                self.assertNotIn("elsewhere.txt", self.replan(session, delivery.pulls[0], tip, "a" * 40)["error"])

    def test_a_base_that_diverged_stops_the_plan_with_both_tips(self) -> None:
        delivery, session, planned = self.planned_again()
        # Both tips descend from the starting tip, so only the comparison with the plan shows the change.
        sibling = self.commit({"elsewhere.txt": "other\n"}, [self.tip], self.tip)
        for label, tip in {"a base that was rewound": self.tip, "another line of commits": sibling,
                           "a history without a common commit": self.commit({}, [], self.tip)}.items():
            with self.subTest(base=label):
                self.publish(tip)
                self.assert_unchanged_refusal(delivery, session, tip, planned, tip, tree="a" * 40)

    def test_a_plan_with_another_tree_or_beside_a_pending_request_is_refused(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        tip, planned = self.advance({"elsewhere.txt": "other\n"}), self.merged_tree(self.tip, delivery.pulls[0].head)
        self.assert_unchanged_refusal(delivery, session, tip, tree=planned)
        self.requested(session, delivery, delivery.pulls[0])
        later = self.advance({"elsewhere.txt": "later\n"})
        before = self.record_file(delivery).read_bytes()
        self.refused(self.replan(session, delivery.pulls[0], later), "pending")
        self.assertEqual(self.record_file(delivery).read_bytes(), before)

    def test_a_base_that_moved_between_plan_and_request_needs_a_new_plan(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        pull, = delivery.pulls
        moved = self.advance({"elsewhere.txt": "other\n"})
        for label, tip in (("the planned tip", self.tip), ("the live tip", moved)):
            with self.subTest(requested=label):
                self.refused(self.request(session, delivery, pull, tip))
                self.assertEqual(self.record(delivery)["pending_provider_effects"], {})
        self.merge(session, delivery, pull)
        self.assertEqual(self.record(delivery)["receipts"][-1]["intent"]["target_tip"], moved)

    def test_a_merge_on_an_advanced_parent_settles_only_with_the_recomputed_tree(self) -> None:
        delivery, session, planned = self.planned_again()
        pull, = delivery.pulls
        plans = [*self.record(delivery)["superseded_plans"], self.record(delivery)["intent"]]
        self.requested(session, delivery, pull)
        pending = self.record_file(delivery).read_bytes()
        moved = self.advance({"elsewhere.txt": "other\n"})
        foreign = self.commit({"elsewhere.txt": "other\n"}, [self.tip], self.tip)
        overlapping = self.commit({"first.txt": "theirs\n"}, [planned], planned)
        reviewed = self.git(self.main, "rev-parse", f"{pull.head}:first.txt")

        def merged(parent: str, files: Files) -> Pull:
            merge = self.commit({"first.txt": "first\n", **files}, [parent, pull.head], parent)
            self.assertEqual(self.git(self.main, "rev-parse", f"{merge}:first.txt"), reviewed)
            return replace(pull, state="merged", merge_commit=merge, merged_at=MERGED_AT)

        for label, receipt in {"another tree": merged(moved, {"extra.txt": "unreviewed\n"}),
                               "a parent beside the planned tip": merged(foreign, {}),
                               "an advance over a reviewed path": merged(overlapping, {})}.items():
            with self.subTest(merge=label):
                self.publish(receipt.merge_commit)
                self.refused(self.settle(session, delivery, receipt))
                self.assertEqual(self.record_file(delivery).read_bytes(), pending)
        self.publish(moved)
        receipt = self.land(pull)
        self.advance({"elsewhere.txt": "later\n"})
        reply = self.settle(session, delivery, receipt)
        self.assertTrue(reply["ok"], reply)
        self.assert_settled(delivery, plans, moved, receipt)

    def assert_settled(self, delivery: Delivery, plans: list[dict[str, Any]], parent: str, receipt: Pull) -> None:
        """The accepted intent names the actual parent and tree, and the earlier plans are kept."""
        record = self.record(delivery)
        accepted = record["receipts"][-1]
        self.assertEqual((record["stage"], record["intent"], record["pending_provider_effects"]),
                         ("finalization", None, {}))
        self.assertEqual((accepted["intent"]["target_tip"], accepted["intent"]["expected_tree"]),
                         (parent, self.git(self.main, "rev-parse", f"{receipt.merge_commit}^{{tree}}")))
        self.assertEqual(accepted["evidence"]["merge_commit"], receipt.merge_commit)
        self.assertEqual(record["superseded_plans"], plans)

    def test_recovery_settles_a_merge_on_an_advanced_parent(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        planned = self.record(delivery)["intent"]
        self.requested(session, delivery, delivery.pulls[0])
        session.kill()
        moved = self.advance({"elsewhere.txt": "other\n"})
        receipt = self.land(delivery.pulls[0])
        key = delivery.binding.key
        recovery = self.session(delivery, "--recover", key)
        report = recovery.ask("recover", observed=asdict(receipt), live_tip=self.live(), authorization={
            "action": "recover", "record": key, "record_digest": record_digest(self.record(delivery))})
        self.assertEqual(report["status"], "resolved", report)
        self.assert_settled(delivery, [planned], moved, receipt)

    def test_a_run_lost_while_it_settles_a_merge_on_an_advanced_parent_continues(self) -> None:
        delivery, session = self.planned({"first.txt": "first\n"})
        planned = self.record(delivery)["intent"]
        self.requested(session, delivery, delivery.pulls[0])
        session.kill()
        moved = self.advance({"elsewhere.txt": "other\n"})
        receipt = self.land(delivery.pulls[0])
        with Lease(delivery.binding) as lease, mock.patch.object(Lease, "accept", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Checkpoints(delivery.binding, lease).reconcile_publication(receipt, self.live())
        interrupted = self.record_file(delivery).read_bytes()
        key = delivery.binding.key
        for label in ("a recovery session", "a resumed session"):
            with self.subTest(continues_in=label):
                self.record_file(delivery).write_bytes(interrupted)
                if label == "a resumed session":
                    session = self.session(delivery)
                    self.refused(self.settle(session, delivery, replace(receipt, merged_at="2026-12-27T00:00:00Z")))
                    self.assertEqual(self.record_file(delivery).read_bytes(), interrupted)
                    reply = self.settle(session, delivery, receipt)
                    self.assertTrue(reply["ok"], reply)
                else:
                    session = self.session(delivery, "--recover", key)
                    report = session.ask("recover", observed=asdict(receipt), live_tip=self.live(), authorization={
                        "action": "recover", "record": key, "record_digest": record_digest(self.record(delivery))})
                    self.assertEqual(report["status"], "resolved", report)
                    session.kill()
                self.assert_settled(delivery, [planned], moved, receipt)

    def test_a_number_that_the_base_gained_stops_before_the_merge_request(self) -> None:
        ours, theirs = ".ai/adr/0007-ours.md", ".ai/adr/0007-theirs.md"
        delivery = self.ready(self.main, LOCKS.SPEC, {ours: "# Ours\n"}, numbers=[1])
        session = self.session(delivery)
        self.assertTrue(self.plan(session, delivery, delivery.pulls[0])["ok"])
        self.advance({theirs: "# Theirs\n"})
        self.refused(self.try_merge(session, delivery, delivery.pulls[0]), ours, theirs, code="number-collision")
        self.assertEqual(self.record(delivery)["pending_provider_effects"], {})

    def test_a_squashed_first_part_names_the_restack_as_the_next_step(self) -> None:
        draft, title = ".ai/adr/0007-draft.md", ".ai/adr/0007-title.md"
        delivery = self.ready(self.main, LOCKS.SPEC, {draft: "# Ours\n"}, {draft: None, title: "# Ours\n"},
                              numbers=[1, 2])
        first, _ = delivery.pulls
        squash = self.publish(self.commit({draft: "# Ours\n"}, [self.tip], self.tip))
        with Lease(delivery.binding) as lease:
            Checkpoints(delivery.binding, lease).reconcile_external_integration(
                [replace(first, state="merged", merge_commit=squash, merged_at=MERGED_AT)], squash)
        self.assertEqual(len([row for row in self.record(delivery)["receipts"] if row["stage"] == "integration"]), 1)
        reply = self.session(delivery).send("next-merge", target_tip=squash)
        self.refused(reply, "/restack")
        self.assertNotIn("reserve a new number", reply["error"])

    def test_a_pull_request_with_several_merge_bases_gets_no_plan(self) -> None:
        left, right = (self.commit({name: "shared\n"}, [self.tip], self.tip) for name in ("left.txt", "right.txt"))
        delivery = self.ready(self.main, LOCKS.SPEC, {"first.txt": "first\n"}, numbers=[1])
        # The stack was reviewed with both commits, and the base merged them in the other order.
        both = self.merged_tree(left, right)
        head = self.commit({"first.txt": "first\n"}, [left, right], both)
        record = self.record(delivery)
        development = next(row["evidence"] for row in record["receipts"] if row["stage"] == "development")
        entry, = development["stack"]
        entry["pull"]["head"] = head
        entry["changes"] += [[name, self.git(self.main, "ls-tree", head, name).split()[0:3:2]]
                             for name in ("left.txt", "right.txt")]
        self.record_file(delivery).write_text(json.dumps(record))
        live = self.publish(self.commit({}, [right, left], both))
        self.assertEqual(set(self.git(self.main, "merge-base", "--all", head, live).split()), {left, right})
        self.refused(self.session(delivery).send("next-merge", target_tip=live), "merge base")


class PublicationOverlapTests(IntegrationFixture):
    """Requests that name the pull request or branch of another delivery."""

    def stacked(self, root: Path, spec: str, name: str, number: int, branches: Iterable[str]) -> Delivery:
        """A delivery whose first part is merged and whose second part waits for its retarget."""
        delivery = self.ready(root, spec, {f"{name}-1.txt": "one\n"}, {f"{name}-2.txt": "two\n"},
                              numbers=[number, number + 1], branches=branches)
        self.integrated(delivery)
        return delivery

    def closing(self, root: Path, spec: str, number: int) -> Delivery:
        """A delivery that is integrated and has an accepted closure change."""
        delivery = self.ready(root, spec, {f"part-{number}.txt": "one\n"}, numbers=[number])
        self.integrated(delivery)
        live, path = self.live(), f"closed-{number}.txt"
        blob = self.git(self.main, "hash-object", "-w", str(root / spec))
        with Lease(delivery.binding) as lease:
            lease.begin("finalization", {"operation": "finalization"})
            lease.accept("finalization", {"verified": "finalization"})
            lease.begin("closure", {"tip": live, "delta": [
                {"path": path, "before": None, "after": ["100644", blob]}]})
        return delivery

    def slow_records(self) -> None:
        """Add finished deliveries that take long to read, so that two checks run at the same time."""
        filler = json.dumps([0] * 1_300_000)
        for number in range(12):
            identity = {"origin": "example/delivery", "repository_id": 12, "spec": f".ai/specs/old-{number}.md",
                        "base": "dev"}
            key = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            head = json.dumps({"schema_version": 1, "identity": identity, "root": str(self.base / "old"),
                               "stage": "complete", "intent": None, "receipts": []})
            (self.records / f"{key}.json").write_text(f'{head[:-1]}, "filler": {filler}}}')

    def test_two_simultaneous_requests_for_one_branch_store_one_effect(self) -> None:
        deliveries = (self.stacked(self.main, LOCKS.SPEC, "one", 1, ["feature/one", "feature/shared"]),
                      self.stacked(self.linked, LOCKS.OTHER, "two", 11, ["feature/two", "feature/shared"]))
        sessions = [self.session(delivery) for delivery in deliveries]
        for session, delivery in zip(sessions, deliveries, strict=True):
            self.assertTrue(self.plan(session, delivery, delivery.pulls[1])["ok"])
        self.slow_records()
        start, replies = Barrier(2), [None, None]

        def publish(index: int) -> None:
            start.wait(timeout=LOCKS.LIMIT)
            replies[index] = self.request(sessions[index], deliveries[index], deliveries[index].pulls[1])

        threads = [Thread(target=publish, args=(index,)) for index in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2 * LOCKS.LIMIT)
        self.assertEqual(sorted(reply["ok"] for reply in replies), [False, True], replies)
        effects = [len(self.record(delivery)["pending_provider_effects"]) for delivery in deliveries]
        self.assertEqual(effects, [int(reply["ok"]) for reply in replies])

    def test_two_simultaneous_reservations_of_one_closure_branch_store_one(self) -> None:
        deliveries = (self.closing(self.main, LOCKS.SPEC, 1), self.closing(self.linked, LOCKS.OTHER, 2))
        sessions, live = [self.session(delivery) for delivery in deliveries], self.live()
        self.slow_records()
        start, replies = Barrier(2), [None, None]

        def reserve(index: int) -> None:
            start.wait(timeout=LOCKS.LIMIT)
            replies[index] = sessions[index].send("reserve-closure-branch", branch="docs/closure", target_tip=live)

        threads = [Thread(target=reserve, args=(index,)) for index in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2 * LOCKS.LIMIT)
        self.assertEqual(sorted(reply["ok"] for reply in replies), [False, True], replies)
        reserved = ["publication" in self.record(delivery)["intent"] for delivery in deliveries]
        self.assertEqual(reserved, [reply["ok"] for reply in replies])
        loser = reserved.index(False)
        self.refused(sessions[loser].send("reserve-closure-branch", branch="docs/closure", target_tip=live),
                     deliveries[1 - loser].spec)
        sessions[loser].ask("reserve-closure-branch", branch="docs/closure-2", target_tip=live)

    def test_a_busy_publication_check_refuses_without_a_change_and_ends_with_its_holder(self) -> None:
        merging = self.ready(self.linked, LOCKS.OTHER, {"other.txt": "other\n"}, numbers=[2])
        closing = self.closing(self.main, LOCKS.SPEC, 1)
        merger, closer = self.session(merging), self.session(closing)
        self.take(merger)
        self.assertTrue(self.plan(merger, merging, merging.pulls[0])["ok"])
        self.locks.mkdir(mode=0o700, exist_ok=True)
        script = ("import fcntl, os, sys, time\n"
                  "held = os.open(sys.argv[1], os.O_CREAT | os.O_RDWR, 0o600)\n"
                  "fcntl.flock(held, fcntl.LOCK_EX)\nprint('held', flush=True)\ntime.sleep(600)\n")
        path = str(self.lock_file("ledger", "provider-effects"))
        with subprocess.Popen([sys.executable, "-c", script, path], stdout=subprocess.PIPE, text=True) as holder:
            try:
                self.assertEqual(holder.stdout.readline(), "held\n")
                for label, delivery, attempt in (
                        ("a merge request", merging, lambda: self.request(merger, merging, merging.pulls[0])),
                        ("a closure branch", closing, lambda: closer.send(
                            "reserve-closure-branch", branch="docs/closure", target_tip=self.live()))):
                    with self.subTest(attempt=label):
                        before, began = self.record_file(delivery).read_bytes(), monotonic()
                        self.refused(attempt(), code="ledger-busy")
                        self.assertLess(monotonic() - began, LOCKS.LIMIT / 4)
                        self.assertEqual(self.record_file(delivery).read_bytes(), before)
            finally:
                holder.kill()
        closer.ask("reserve-closure-branch", branch="docs/closure", target_tip=self.live())
        self.assertTrue(self.request(merger, merging, merging.pulls[0])["ok"])

    def test_a_pending_retarget_refuses_only_the_same_pull_request_or_branch(self) -> None:
        retargeting = self.stacked(self.main, LOCKS.SPEC, "one", 1, ["feature/one", "feature/late"])
        session = self.session(retargeting)
        self.assertTrue(self.plan(session, retargeting, retargeting.pulls[1])["ok"])
        self.assertEqual(self.request(session, retargeting, retargeting.pulls[1])["result"]["action"], "retarget")

        root = self.worktree("closing")
        closing = self.closing(root, ".ai/specs/closing.md", 21)
        self.git(self.main, "update-ref", "-d", "refs/heads/feature/late")
        before = self.record_file(closing).read_bytes()
        self.refused(self.session(closing).send("reserve-closure-branch", branch="feature/late",
                                                target_tip=self.live()), retargeting.spec)
        self.assertEqual(self.record_file(closing).read_bytes(), before)

        same = self.ready(self.linked, LOCKS.OTHER, {"same.txt": "same\n"}, numbers=[2])
        refused = self.session(same)
        self.refused(self.try_merge(refused, same, same.pulls[0]), retargeting.spec)
        self.assertEqual(self.record(same)["pending_provider_effects"], {})
        refused.kill()
        other = self.ready(self.spare, THIRD, {"other.txt": "other\n"}, numbers=[31])
        self.merge(self.session(other), other, other.pulls[0])

    def test_a_closure_merge_needs_the_lock(self) -> None:
        delivery = self.closing(self.main, LOCKS.SPEC, 1)
        session, live, branch = self.session(delivery), self.live(), "docs/closure"
        session.ask("reserve-closure-branch", branch=branch, target_tip=live)
        change, = self.record(delivery)["intent"]["delta"]
        content = subprocess.check_output(["git", "-C", str(self.main), "cat-file", "blob", change["after"][1]],
                                          text=True)
        head = self.commit({change["path"]: content}, [live], live)
        self.git(self.main, "update-ref", f"refs/heads/{branch}", head)
        session.ask("accept-closure-commit", branch=branch, head=head)
        pull = Pull("example/delivery", 2, "dev", branch, head, "open", False)
        session.ask("plan-closure", pull=asdict(pull), target_tip=live)
        self.refused(self.request(session, delivery, pull), code="integration-lock-required")
        self.assertEqual(self.record(delivery)["pending_provider_effects"], {})
        self.take(session)
        self.assertTrue(self.request(session, delivery, pull)["ok"])
        reply = self.settle(session, delivery, self.land(pull))
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(self.record(delivery)["stage"], "complete")

    def closure(self) -> tuple[Delivery, Session, Pull]:
        """A delivery whose closure pull request is planned on the live base."""
        delivery = self.closing(self.main, LOCKS.SPEC, 1)
        session, live, branch = self.session(delivery), self.live(), "docs/closure"
        session.ask("reserve-closure-branch", branch=branch, target_tip=live)
        head = self.commit({"closed-1.txt": (self.main / LOCKS.SPEC).read_text()}, [live], live)
        self.git(self.main, "update-ref", f"refs/heads/{branch}", head)
        session.ask("accept-closure-commit", branch=branch, head=head)
        pull = Pull("example/delivery", 2, "dev", branch, head, "open", False)
        session.ask("plan-closure", pull=asdict(pull), target_tip=live)
        return delivery, session, pull

    def assert_closed(self, delivery: Delivery, earlier: dict[str, Any], parent: str, receipt: Pull) -> None:
        record = self.record(delivery)
        accepted = record["receipts"][-1]
        self.assertEqual((record["stage"], record["intent"], record["pending_provider_effects"]),
                         ("complete", None, {}))
        self.assertEqual((accepted["evidence"]["merge_commit"], accepted["intent"]["merge"]["tip"]),
                         (receipt.merge_commit, parent))
        self.assertEqual(record["superseded_plans"], [earlier])

    def test_a_closure_merge_is_planned_again_unless_the_base_changed_its_paths(self) -> None:
        delivery, session, pull = self.closure()
        planned, before = self.live(), self.record_file(delivery).read_bytes()
        self.take(session)
        changed = self.advance({"closed-1.txt": "theirs\n"})
        self.refused(session.send("replan-merge", target_tip=changed, verified_tree="a" * 40), "closed-1.txt")
        self.refused(self.request(session, delivery, pull))
        self.assertEqual(self.record_file(delivery).read_bytes(), before)
        self.publish(planned)
        moved = self.advance({"elsewhere.txt": "other\n"})
        self.refused(session.send("replan-merge", target_tip=moved, verified_tree="a" * 40))
        self.assertEqual(self.record_file(delivery).read_bytes(), before)
        for _ in range(2):
            plan = session.ask("replan-merge", target_tip=moved, verified_tree=self.merged_tree(moved, pull.head))
            self.assertEqual(plan["target_tip"], moved)
        self.assertTrue(self.request(session, delivery, pull)["ok"])
        receipt = self.land(pull)
        self.assertTrue(self.settle(session, delivery, receipt)["ok"])
        self.assert_closed(delivery, json.loads(before)["intent"], moved, receipt)

    def test_a_closure_merge_on_an_advanced_parent_settles_only_for_other_paths(self) -> None:
        delivery, session, pull = self.closure()
        earlier, planned = self.record(delivery)["intent"], self.live()
        self.take(session)
        self.assertTrue(self.request(session, delivery, pull)["ok"])
        pending = self.record_file(delivery).read_bytes()
        changed = self.advance({"closed-1.txt": "theirs\n"})
        head = self.git(self.main, "rev-parse", f"{pull.head}:closed-1.txt")
        content = self.git(self.main, "cat-file", "blob", head) + "\n"
        merge = self.publish(self.commit({"closed-1.txt": content}, [changed, pull.head], changed))
        self.refused(self.settle(session, delivery, replace(pull, state="merged", merge_commit=merge,
                                                            merged_at=MERGED_AT)))
        self.assertEqual(self.record_file(delivery).read_bytes(), pending)
        self.publish(planned)
        moved = self.advance({"elsewhere.txt": "other\n"})
        receipt = self.land(pull)
        reply = self.settle(session, delivery, receipt)
        self.assertTrue(reply["ok"], reply)
        self.assert_closed(delivery, earlier, moved, receipt)


TESTING = runpy.run_path(str(SCRIPTS / "check-testing-candidate.py"))
FAILED = TESTING["fixture"]["report"]([(TESTING["CASE"], TESTING["fixture"]["FAIL"])])


def native_report(*cases: tuple[str, str, str], **counts: int) -> str:
    """Build the report that pytest writes for cases with a class name, a name and a result element."""
    rows = "".join(f'<testcase classname="{owner}" name="{name}" time="0.0">{result}</testcase>'
                   for owner, name, result in cases)
    totals = {"errors": rows.count("<error"), "failures": rows.count("<failure"),
              "skipped": rows.count("<skipped"), "tests": len(cases), **counts}
    fields = " ".join(f'{name}="{value}"' for name, value in totals.items())
    return f'<testsuites name="pytest tests"><testsuite name="pytest" {fields}>{rows}</testsuite></testsuites>'


OWNER, NAME = TESTING["CASE"].split("::")
RAISED = (OWNER, NAME, """<failure message="TypeError: title() takes 0 positional arguments">def test_title():
&gt;       title(1)
E       TypeError: title() takes 0 positional arguments

test_view.py:2: TypeError</failure>""")
SETUP = (OWNER, NAME, """<error message="failed on setup with &quot;RuntimeError: no title&quot;">def title():
&gt;       raise RuntimeError("no title")
E       RuntimeError: no title

test_view.py:4: RuntimeError</error>""")
SKIPPED = (OWNER, "test_other", '<skipped type="pytest.skip" message="not here">test_view.py:7: not here</skipped>')
COLLECTION = ("", OWNER, """<error message="collection failure">test_view.py:1: in &lt;module&gt;
    from view import title
E   ImportError: cannot import name 'title' from 'view'</error>""")
# Complete unsuccessful runs that are no plain assertion failure, with the exit code of pytest.
UNSUCCESSFUL = {
    "another exception": (native_report(RAISED), 1),
    "an error in a fixture": (native_report(SETUP), 1),
    "a failure beside a skipped case": (native_report(RAISED, SKIPPED), 1),
    "a collection error": (native_report(COLLECTION), 2),
}


# Reports that pytest wrote for small test files, one for each way in which a run can end.
RECORDED = {run["name"]: (run["native"], run["exit_code"]) for run in
            json.loads((SCRIPTS.parent / "tests/fixtures/native-reports.json").read_text())["runs"]}
# Runs without a failure, runs that did not finish, and runs that wrote no report.
NOT_FAILED = {
    "pass", "skip", "xfail", "xpass not strict", "xfail covers teardown error", "xfail covers setup and teardown",
    "collection skip", "subtests pass", "subtests skip, body skips", "properties of a pass", "empty parameters",
    "no cases", "missing file", "conftest error", "wrong option", "internal error", "interrupted",
    "interrupted without a failure", "pytest.exit",
}
# Failed runs that report one case several times, or count more results than they show.
REPEATED = {
    "repeated failure", "repeated exception", "repeated setup error", "repeated pass then failure",
    "repeated failure then pass", "repeated error then failure",
    "repeated failure with teardown error then setup error", "same dotted name", "subtests pass and body fails",
}


class CandidateTests(IntegrationFixture):
    """Merges of a delivery whose testing policy requires a check of the merged tree."""

    REPOSITORY = 17

    def setUp(self) -> None:
        self.develop()
        self.pull, = self.delivery.pulls

    def develop(self, **shape: Any) -> None:
        """Accept a delivery with reviewed testing evidence, as a stack if the shape asks for one."""
        source = self.source = TESTING["CandidateTests"]()
        self.addCleanup(source.doCleanups)
        source.prepare(**shape)
        source.freeze()
        # Real sessions continue the delivery that the fixture developed in this process.
        source.controller.lease.__exit__()
        self.main = source.repo.root
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.tip, self.sessions, self.checkouts = source.tip, 0, 0
        self.delivery = Delivery(source.controller.binding, source.pulls)

    def other(self) -> Delivery:
        """A delivery beside it that has no testing policy of its own."""
        return self.ready(self.worktree("other"), LOCKS.OTHER, {"second.txt": "second\n"}, numbers=[2],
                          without_policy=True)

    def candidate(self, tip: str) -> dict[str, Any]:
        """Check out the merge of the pull request into a tip and return the inputs of its check."""
        self.checkouts += 1
        root = self.base / f"candidate-{self.checkouts}"
        self.git(self.main, "worktree", "add", "-q", "--detach", str(root), tip)
        self.git(root, "merge", "--no-ff", "--no-commit", self.pull.head)
        return {"target_tip": tip, "leaf": "title", "guarantee": "display",
                **self.source.evidence.inputs, "root": str(root)}

    def begin(self, session: Session, tip: str) -> dict[str, Any]:
        inputs = self.candidate(tip)
        return {**inputs, "invocation": session.ask("testing-candidate", op="begin", **inputs)["invocation"]}

    def finish(self, session: Session, run: dict[str, Any], native: str, code: int, **changes: Any) -> dict[str, Any]:
        return session.send("testing-candidate", op="finish",
                            **{**run, "native": native, "exit_code": code, "complete": True, **changes})

    def passes(self, session: Session, tip: str) -> None:
        self.approve(session, self.begin(session, tip))

    def approve(self, session: Session, run: dict[str, Any]) -> None:
        """Finish an open check successfully and let the reviewer accept it."""
        reply = self.finish(session, run, TESTING["PASS"], 0)
        self.assertTrue(reply["ok"], reply)
        session.ask("testing-candidate", op="review", target_tip=run["target_tip"], leaf="title", guarantee="display",
                    digest=reply["result"]["digest"], impact="unaffected", **self.source.review)

    def merged_elsewhere(self) -> tuple[str, Pull]:
        """Merge on a tip that advanced after the request, and kill the session before the result."""
        session = self.session(self.delivery)
        self.passes(session, self.tip)
        self.requested(session, self.delivery, self.pull)
        parent = self.advance({"elsewhere.txt": "other\n"})
        receipt = self.land(self.pull)
        session.kill()
        return parent, receipt

    def assert_awaiting(self, receipt: Pull) -> None:
        record = self.record(self.delivery)
        self.assertEqual((record["stage"], record["pending_provider_effects"]), ("integration", {}))
        self.assertEqual((record["intent"]["state"], record["intent"]["merged"]["merge_commit"]),
                         ("awaiting-candidate", receipt.merge_commit))
        self.assertEqual([row for row in record["receipts"] if row["stage"] == "integration"], [])

    def test_a_merge_on_another_tip_is_accepted_only_after_the_check_of_its_tree(self) -> None:
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        self.assert_awaiting(receipt)
        other = self.other()
        merge = self.merge(self.session(other), other, other.pulls[0])
        # The policy that the delivery accepted governs the check, not the one of a newer base.
        self.advance({".ai/context/runbook.md": "## Testing method policy\ntesting-methods: off\n"})
        session.kill()

        resumed = self.session(self.delivery)
        self.assert_awaiting(receipt)
        self.settle(resumed, self.delivery, receipt)
        self.assert_awaiting(receipt)
        for tip in (merge, self.live()):
            self.refused(resumed.send("testing-candidate", op="status", target_tip=tip))
        self.passes(resumed, parent)
        reply = self.settle(resumed, self.delivery, receipt)
        self.assertTrue(reply["ok"], reply)
        record = self.record(self.delivery)
        accepted = record["receipts"][-1]
        self.assertEqual((record["stage"], record["intent"]), ("finalization", None))
        self.assertEqual((accepted["intent"]["target_tip"], accepted["intent"]["expected_tree"]),
                         (parent, self.git(self.main, "rev-parse", f"{receipt.merge_commit}^{{tree}}")))
        self.assertRegex(accepted["evidence"]["candidate_digest"], "^[0-9a-f]{64}$")

    def test_a_failed_check_of_a_merged_tree_stops_only_its_delivery(self) -> None:
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        incomplete = self.finish(session, self.begin(session, parent), TESTING["PASS"], 0, complete=False)
        self.refused(incomplete)
        self.assertNotEqual(incomplete.get("code"), "merged-candidate-failed")
        run = self.begin(session, parent)
        self.refused(self.finish(session, run, FAILED, 1), receipt.merge_commit, "title/display",
                     code="merged-candidate-failed")
        self.assert_awaiting(receipt)
        self.settle(session, self.delivery, receipt)
        self.assert_awaiting(receipt)
        other = self.other()
        self.merge(self.session(other), other, other.pulls[0])
        # The owner can have the check repeated on the same tree.
        self.passes(session, parent)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        self.assertEqual(self.record(self.delivery)["stage"], "finalization")

    def test_every_complete_unsuccessful_check_of_a_merged_tree_names_its_merge(self) -> None:
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        for label, (native, code) in UNSUCCESSFUL.items():
            with self.subTest(run=label):
                run = self.begin(session, parent)
                reply = self.finish(session, run, native, code)
                self.refused(reply, receipt.merge_commit, "title/display", code="merged-candidate-failed")
                self.settle(session, self.delivery, receipt)
                self.assert_awaiting(receipt)
        self.passes(session, parent)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        self.assertEqual(self.record(self.delivery)["stage"], "finalization")

    def test_a_failure_with_a_further_error_at_teardown_fails_the_merged_tree(self) -> None:
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        # The runner then writes the same case twice, first with the failure and then with the error.
        reply = self.finish(session, self.begin(session, parent), native_report(RAISED, SETUP), 1)
        self.refused(reply, receipt.merge_commit, "title/display", code="merged-candidate-failed")
        for code in (3, 4, 5):  # The runner itself failed, or it found no case to run.
            with self.subTest(exit_code=code):
                self.assert_ordinary_refusal(session, parent, native_report(RAISED), code)
        self.assert_awaiting(receipt)

    def test_a_merge_that_landed_elsewhere_gets_no_further_time_for_checks(self) -> None:
        session = self.session(self.delivery)
        self.passes(session, self.tip)
        self.assertTrue(self.plan(session, self.delivery, self.pull)["ok"])
        session.ask("schedule-poll")
        session.pass_time(20)
        self.assertTrue(session.ask("poll-pending")["ready"])
        self.requested(session, self.delivery, self.pull)
        session.pass_time(1000)
        self.advance({"elsewhere.txt": "other\n"})
        receipt = self.land(self.pull)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        self.assert_awaiting(receipt)
        self.refused(session.send("poll-pending"), "budget exhausted")

    def awaiting_check(self) -> tuple[Session, Pull, dict[str, Any]]:
        """Return a session whose merge waits for its check, the merge and the inputs of the check."""
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        return session, receipt, self.candidate(parent)

    def observe(self, session: Session, inputs: dict[str, Any], native: Any, code: Any,
                **changes: Any) -> dict[str, Any]:
        """Report one more run in the same checkout."""
        run = {**inputs, "invocation": session.ask("testing-candidate", op="begin", **inputs)["invocation"]}
        return self.finish(session, run, native, code, **changes)

    def assert_recorded_runs_fail(self, names: set[str]) -> None:
        session, receipt, inputs = self.awaiting_check()
        for name in sorted(names):
            with self.subTest(run=name):
                self.refused(self.observe(session, inputs, *RECORDED[name]), receipt.merge_commit, "title/display",
                             code="merged-candidate-failed")
        self.settle(session, self.delivery, receipt)
        self.assert_awaiting(receipt)

    def test_every_failed_run_that_the_runner_can_report_names_the_merge(self) -> None:
        self.assert_recorded_runs_fail(RECORDED.keys() - NOT_FAILED - REPEATED)

    def test_a_failed_run_with_repeated_or_hidden_results_names_the_merge(self) -> None:
        self.assert_recorded_runs_fail(REPEATED)

    def test_a_recorded_run_that_did_not_fail_is_refused_as_before(self) -> None:
        session, receipt, inputs = self.awaiting_check()

        def ordinary(native: Any, code: Any, **changes: Any) -> None:
            reply = self.observe(session, inputs, native, code, **changes)
            self.refused(reply)
            self.assertNotEqual(reply.get("code"), "merged-candidate-failed", reply)

        for name in sorted(NOT_FAILED):
            with self.subTest(run=name):
                ordinary(*RECORDED[name])
        for name in ("setup and teardown error", "skip and teardown error", "subtests two fail", "captured output"):
            native, code = RECORDED[name]
            for label, changed in {"cut": native[:-30], "errors": re.sub('errors="', 'errors="1', native),
                                   "failures": re.sub('failures="', 'failures="1', native),
                                   "skipped": re.sub('skipped="', 'skipped="1', native)}.items():
                with self.subTest(run=name, changed=label):
                    ordinary(changed, code)
            with self.subTest(run=name, changed="exit code"):
                ordinary(native, 0)
            with self.subTest(run=name, changed="incomplete"):
                ordinary(native, code, complete=False)
        (Path(inputs["root"]) / "labels").unlink()
        with self.subTest(changed="tree"):
            self.refused(session.send("testing-candidate", op="begin", **inputs))
        self.settle(session, self.delivery, receipt)
        self.assert_awaiting(receipt)

    def test_only_recorded_runs_without_any_other_result_are_read_as_successful(self) -> None:
        accepted = set()
        for name, (native, code) in RECORDED.items():
            try:
                results = parse_native(native, code)
            except Blocked:
                continue
            if not any(results.values()):
                accepted.add(name)
        self.assertEqual(accepted, {"pass", "xpass not strict"})

    def assert_ordinary_refusal(self, session: Session, tip: str, native: Any, code: Any, **changes: Any) -> None:
        reply = self.finish(session, self.begin(session, tip), native, code, **changes)
        self.refused(reply)
        self.assertNotEqual(reply.get("code"), "merged-candidate-failed", reply)

    def test_a_report_that_proves_no_failure_of_the_merged_tree_is_refused_as_before(self) -> None:
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        raised, collection = native_report(RAISED), native_report(COLLECTION)
        reports = {
            "no XML": ("Traceback: no report", 1), "a cut report": (raised[:-20], 1),
            "a document type": ("<!DOCTYPE testsuites>" + raised, 1), "no text": (None, 1),
            "another count of failures": (native_report(RAISED, failures=0), 1),
            "another count of errors": (native_report(COLLECTION, errors=0), 2),
            "a failure with a successful exit": (raised, 0), "an error with a successful exit": (collection, 0),
            "a success with a failed exit": (TESTING["PASS"], 1), "no exit code": (raised, None),
            "an exit code that is no number": (raised, True), "a killed runner": (raised, -9),
            "only skipped cases": (native_report(SKIPPED), 0), "no cases": (native_report(), 5),
        }
        for label, (native, code) in reports.items():
            with self.subTest(report=label):
                self.assert_ordinary_refusal(session, parent, native, code)
        for label, (native, code) in {"an assertion": (FAILED, 1), **UNSUCCESSFUL}.items():
            for complete in (False, None, 1):
                with self.subTest(run=label, complete=complete):
                    self.assert_ordinary_refusal(session, parent, native, code, complete=complete)
            with self.subTest(run=label, tree="changed"):
                run = self.begin(session, parent)
                (Path(run["root"]) / "labels").write_text("changed")
                reply = self.finish(session, run, native, code)
                self.refused(reply)
                self.assertNotEqual(reply.get("code"), "merged-candidate-failed", reply)
        self.settle(session, self.delivery, receipt)
        self.assert_awaiting(receipt)

    def test_an_unsuccessful_check_before_the_merge_is_refused_as_before(self) -> None:
        session = self.session(self.delivery)
        for label, (native, code) in {"an assertion": (FAILED, 1), **UNSUCCESSFUL}.items():
            with self.subTest(run=label):
                self.assert_ordinary_refusal(session, self.tip, native, code)
                self.refused(self.plan(session, self.delivery, self.pull), "title/display")
                self.assertIsNone(self.record(self.delivery)["intent"])

    def test_other_readers_of_a_report_still_accept_only_assertion_failures(self) -> None:
        self.assertEqual([*parse_native(FAILED, 1)], [TESTING["CASE"]])
        for label, (native, code) in UNSUCCESSFUL.items():
            with self.subTest(run=label), self.assertRaises(Blocked):
                parse_native(native, code)

    def test_a_run_cannot_take_the_lock_during_its_own_candidate_check(self) -> None:
        other, session = self.session(self.other()), self.session(self.delivery)
        for label, complete in (("a success", True), ("a refusal", False)):
            with self.subTest(ends_with=label):
                run = self.begin(session, self.tip)
                before = self.record_file(self.delivery).read_bytes()
                self.refused(session.send("acquire-integration"), "title/display")
                self.assertEqual(self.record_file(self.delivery).read_bytes(), before)
                self.assert_lock_free(other)
                self.assertEqual(self.finish(session, run, TESTING["PASS"], 0, complete=complete)["ok"], complete)
                self.assert_lock_free(session)

    def test_a_run_cannot_take_the_lock_while_it_checks_its_merged_tree(self) -> None:
        parent, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        run = self.begin(session, parent)
        self.refused(session.send("acquire-integration"), "title/display")
        self.refused(self.finish(session, run, FAILED, 1), code="merged-candidate-failed")
        self.assert_lock_free(session)

    def test_a_check_that_cannot_be_finished_after_the_base_changed_does_not_block_the_lock(self) -> None:
        session = self.session(self.delivery)
        start = self.advance({"elsewhere.txt": "start\n"})
        for label, move in {"advanced": lambda: self.advance({"elsewhere.txt": "other\n"}),
                            "was rewound": lambda: self.publish(self.tip)}.items():
            with self.subTest(base=label):
                self.publish(start)
                run = self.begin(session, start)
                self.refused(session.send("acquire-integration"), "title/display")
                move()
                self.refused(self.finish(session, run, TESTING["PASS"], 0))
                self.assert_lock_free(session)

    def test_a_candidate_check_that_is_over_does_not_block_the_lock(self) -> None:
        lost = self.session(self.delivery)
        self.begin(lost, self.tip)
        lost.kill()
        session = self.session(self.delivery)
        with self.subTest(check="left open by a lost session"):
            self.assert_lock_free(session)
        with self.subTest(check="replaced by a repeated one"):
            self.begin(session, self.tip)
            self.approve(session, self.begin(session, self.tip))
            self.assert_lock_free(session)
        with self.subTest(check="dropped with a renewed inventory"):
            self.begin(session, self.tip)
            session.ask("testing-candidate", op="renew", target_tip=self.tip,
                        **{**self.source.inventory, "reason": "reviewed the inventory again"})
            self.assert_lock_free(session)
        with self.subTest(check="invalidated by a moved base"):
            self.begin(session, self.tip)
            self.advance({"elsewhere.txt": "other\n"})
            self.assert_lock_free(session)

    def test_a_candidate_check_leaves_the_lock_to_others(self) -> None:
        session, other = self.session(self.delivery), self.session(self.other())
        self.take(session)
        self.assertFalse(self.acquired(other))
        self.begin(session, self.tip)
        self.assert_lock_free(other)

    def test_the_third_check_that_a_moving_base_invalidates_stops_the_run(self) -> None:
        observer = self.session(self.other())
        session = self.session(self.delivery)
        self.passes(session, self.tip)
        self.assertTrue(self.plan(session, self.delivery, self.pull)["ok"])
        for number in range(1, 4):
            tip = self.advance({"elsewhere.txt": f"{number}\n"})
            self.take(session)
            # A repeated plan for one tip is no further check.
            replies = [self.plan(session, self.delivery, self.pull) for _ in range(1 if number == 3 else 2)]
            for reply in replies:
                self.refused(reply)
                self.assertEqual(reply.get("code") == "base-moving", number == 3, reply)
            if number < 3:
                session.ask("release-integration")
                self.begin(session, tip)
        self.assert_lock_free(observer)
        self.assertEqual(self.record(self.delivery)["pending_provider_effects"], {})
        session.kill()

        resumed = self.session(self.delivery)
        self.passes(resumed, self.live())
        self.merge(resumed, self.delivery, self.pull)

    def assert_third_move_stops(self, session: Session, observer: Session) -> None:
        """Move the base during three checks, with the live tip as the first one that is checked."""
        self.begin(session, self.live())
        for number in range(1, 4):
            tip = self.advance({"elsewhere.txt": f"{self.live()}\n"})
            self.take(session)
            for _ in range(1 if number == 3 else 2):
                reply = self.plan(session, self.delivery, self.pull)
                self.refused(reply)
                self.assertEqual(reply.get("code") == "base-moving", number == 3, reply)
            if number < 3:
                session.ask("release-integration")
                self.begin(session, tip)
        self.assert_lock_free(observer)
        self.assertEqual(self.record(self.delivery)["pending_provider_effects"], {})

    def test_the_third_check_that_a_moving_base_invalidates_stops_a_run_without_a_plan(self) -> None:
        observer, session = self.session(self.other()), self.session(self.delivery)
        self.assert_third_move_stops(session, observer)
        self.assertIsNone(self.record(self.delivery)["intent"])
        session.kill()

        resumed = self.session(self.delivery)
        self.passes(resumed, self.live())
        self.merge(resumed, self.delivery, self.pull)

    def test_invalidated_checks_before_and_after_the_first_plan_count_together(self) -> None:
        session = self.session(self.delivery)
        self.passes(session, self.tip)
        tip = self.advance({"elsewhere.txt": "1\n"})
        self.assertNotEqual(self.plan(session, self.delivery, self.pull).get("code"), "base-moving")
        self.passes(session, tip)
        self.assertTrue(self.plan(session, self.delivery, self.pull)["ok"])
        tip = self.advance({"elsewhere.txt": "2\n"})
        self.assertNotEqual(self.plan(session, self.delivery, self.pull).get("code"), "base-moving")
        self.begin(session, tip)
        self.advance({"elsewhere.txt": "3\n"})
        self.refused(self.plan(session, self.delivery, self.pull), code="base-moving")

    def test_a_later_pull_request_of_a_stack_counts_moved_bases_anew(self) -> None:
        self.develop(stack=True)
        self.pull = self.delivery.pulls[0]
        observer, session = self.session(self.other()), self.session(self.delivery)
        for number in (1, 2):
            self.begin(session, self.live())
            self.advance({"elsewhere.txt": f"{number}\n"})
            self.assertNotEqual(self.plan(session, self.delivery, self.pull).get("code"), "base-moving")
        self.passes(session, self.live())
        self.merge(session, self.delivery, self.pull)
        self.pull = self.delivery.pulls[1]
        self.assert_third_move_stops(session, observer)

    def test_only_checks_that_a_moved_base_invalidated_are_counted(self) -> None:
        session = self.session(self.delivery)

        def plan(tree: str | None = None) -> None:
            live = self.live()
            reply = session.send("begin-merge", target_tip=live,
                                 verified_tree=tree or self.merged_tree(live, self.pull.head))
            self.refused(reply)
            self.assertNotEqual(reply.get("code"), "base-moving", reply)

        for number in range(4):  # No check was started for any of these tips.
            plan()
            self.advance({"elsewhere.txt": f"{number}\n"})
        for _ in range(4):  # Repeated checks and plans on one tip.
            self.begin(session, self.live())
            plan()
        for number in (5, 6):
            self.advance({"elsewhere.txt": f"{number}\n"})
            plan()
            self.begin(session, self.live())
        # Two bases moved during a check; the check of the live tip is still open.
        plan()
        self.advance({"elsewhere.txt": "7\n"})
        plan("a" * 40)

    def test_a_candidate_check_does_not_use_up_the_time_for_checks_of_the_new_plan(self) -> None:
        session = self.session(self.delivery)
        self.passes(session, self.tip)
        self.assertTrue(self.plan(session, self.delivery, self.pull)["ok"])
        session.ask("schedule-poll")
        session.pass_time(20)
        self.assertTrue(session.ask("poll-pending")["ready"])
        tip = self.advance({"elsewhere.txt": "other\n"})
        self.take(session)
        self.refused(self.plan(session, self.delivery, self.pull), "title/display")
        run = self.begin(session, tip)
        session.pass_time(1000)
        self.approve(session, run)
        self.requested(session, self.delivery, self.pull)

    def test_a_resumed_run_counts_moved_bases_anew(self) -> None:
        session = self.session(self.delivery)
        self.passes(session, self.tip)
        self.assertTrue(self.plan(session, self.delivery, self.pull)["ok"])
        for number in (1, 2):
            tip = self.advance({"elsewhere.txt": f"{number}\n"})
            self.refused(self.plan(session, self.delivery, self.pull))
            self.begin(session, tip)
        session.kill()
        resumed = self.session(self.delivery)
        self.begin(resumed, self.live())
        self.advance({"elsewhere.txt": "3\n"})
        reply = self.plan(resumed, self.delivery, self.pull)
        self.refused(reply, "title/display")
        self.assertNotEqual(reply.get("code"), "base-moving")
        self.passes(resumed, self.live())
        self.merge(resumed, self.delivery, self.pull)

    def test_a_delivery_that_waits_for_the_check_of_its_merge_can_be_abandoned(self) -> None:
        _, receipt = self.merged_elsewhere()
        session = self.session(self.delivery)
        self.assertTrue(self.settle(session, self.delivery, receipt)["ok"])
        self.assert_awaiting(receipt)
        session.kill()
        waiting, key = self.record(self.delivery), self.delivery.binding.key
        proof = {"record_digest": record_digest(waiting)}
        recovery = self.session(self.delivery, "--recover", key)
        report = recovery.ask("recover", observed=asdict(receipt), live_tip=self.live(),
                              authorization={"action": "recover", "record": key, **proof})
        self.assertEqual(report["status"], "blocked", report)
        self.assertIn("title/display", report["reason"])
        self.assertIn(receipt.merge_commit, " ".join(report["unmet_evidence"]))
        self.assertEqual(self.record(self.delivery), waiting)
        reason = "the merged tree fails its check and a new run delivers the fix"
        report = recovery.ask("abandon", confirmation={"action": "abandon", "reason": reason, **proof},
                              authorization={"action": "abandon", "record": key, "reason": reason, **proof})
        self.assertEqual(report["status"], "abandoned", report)
        abandoned = self.record(self.delivery)
        self.assertEqual({name: value for name, value in abandoned.items() if name != "abandonment"}, waiting)
        recovery.kill()
        other = self.other()
        self.merge(self.session(other), other, other.pulls[0])


if __name__ == "__main__":
    unittest.main()
