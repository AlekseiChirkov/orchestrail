#!/usr/bin/env python3
"""Exercise testing policy admission against real delivery leases and Git refs."""

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

from delivery_controller import Checkpoints
from delivery_state import Blocked, Lease, bind, resume


HERE = Path(__file__).resolve().parent
fixture = runpy.run_path(str(HERE / "check-delivery-handoffs.py"))
dispatch = runpy.run_path(str(HERE / "delivery-session.py"))["dispatch"]
RUNBOOK = ".ai/context/runbook.md"
ORIGIN = "https://github.com/example/repo"
HEADER = "## Testing method policy\n"
ON = HEADER + "testing-methods: v1\ncalibration: yes\n"
OFF = HEADER + "testing-methods: off\n"


class PolicyTests(unittest.TestCase):
    def publish(self, text):
        self.repo.write(RUNBOOK, text)
        self.repo.git("add", "--", RUNBOOK)
        self.repo.git("commit", "-qm", "Change project settings")
        tip = self.repo.git("rev-parse", "HEAD")
        self.repo.git("update-ref", "refs/remotes/origin/dev", tip)
        return tip

    @contextmanager
    def delivery(self, text, *, legacy=False):
        repo = self.repo = fixture["HandoffTests"]()
        repo.setUp()
        try:
            tip = self.publish(text) if text else repo.start
            binding = bind(repo.root, repo.spec, "dev", ORIGIN, tip, repository_id=17)
            with Lease(binding) as lease:
                if legacy:
                    record = lease.read()
                    record.pop("testing_policy", None)
                    lease.write(record)
                controller = Checkpoints(binding, lease)
                controller.begin_draft()
                draft = repo.root / repo.spec
                revised = draft.read_bytes() + b"\nReviewed.\n"
                self.digest = hashlib.sha256(revised).hexdigest()
                controller.begin_draft_write(self.digest)
                draft.write_bytes(revised)
                controller.draft_ready({
                    "spec": repo.spec, "verdict": "READY FOR DEVELOPMENT",
                    "original_digest": binding.original_digest,
                    "reviewed_digest": self.digest, "review_evidence": "Independent review",
                })
                controller.begin_development()
                yield controller
        finally:
            repo.doCleanups()

    def child(self, controller):
        return dispatch(controller, {"action": "testing-policy"})

    def test_binding(self):
        with self.delivery(ON) as controller:
            policy = controller.lease.read().get("testing_policy")
            self.assertIsInstance(policy, dict)
            self.assertEqual(policy["base_commit"], controller.binding.starting_tip)
            self.assertEqual(policy["repository_id"], 17)
            self.assertEqual(policy["base"], "dev")
            self.assertEqual(policy["runbook"], RUNBOOK)
            self.assertEqual(policy["reviewed_digest"], self.digest)
            self.assertEqual(policy["version"], "v1")
            self.assertEqual(policy["calibration"], "yes")
            source = (HERE.parent / "docs/testing-methods-v1.md").read_bytes()
            self.assertEqual(policy["source_digest"], hashlib.sha256(source).hexdigest())
            self.assertRegex(policy["digest"], r"^[0-9a-f]{64}$")
            self.assertEqual(self.child(controller), policy)

    def test_invalid(self):
        for text in (HEADER, ON + ON, ON + "calibration: yes\n", ON.replace("v1", "v2"),
                     ON.replace("yes", "true"), OFF + "unknown: no\n", HEADER + "testing-methods: v1\n"):
            with self.subTest(text=text), self.assertRaisesRegex(Blocked, "testing"):
                with self.delivery(text):
                    self.fail("invalid testing declaration admitted")

    def test_disabled(self):
        for text, legacy in (("", False), (OFF, False), (ON, True)):
            with self.subTest(text=text, legacy=legacy), self.delivery(text, legacy=legacy) as controller:
                if not text:
                    self.repo.write(RUNBOOK, ON)
                elif text != ON:
                    self.publish(ON)
                try:
                    self.assertIsNone(self.child(controller))
                except Blocked as error:
                    self.fail(str(error))
                self.assertNotIn("testing_methods", controller.lease.read())

    def test_examples_do_not_enroll(self):
        for fence in ("```", "~~~~"):
            text = f"{fence}markdown\n{ON}## Commands\n{fence}\n"
            with self.subTest(fence=fence), self.delivery(text) as controller:
                self.assertIsNone(self.child(controller))

    def test_hidden_declarations(self):
        hidden = f"<!--\n{ON}## Commands\n-->\n"
        with self.delivery(hidden) as controller:
            self.assertIsNone(self.child(controller))

    def test_markdown_boundaries(self):
        for text in (f"<!--\n```\n-->\n{ON}", f"~~~\n<!--\n~~~\n{ON}## Commands\n<!--\n{OFF}## More\n-->\n"):
            with self.subTest(text=text):
                try:
                    with self.delivery(text) as controller:
                        self.assertIsNotNone(self.child(controller))
                except Blocked as error:
                    self.fail(str(error))

    def test_comments_cannot_hide_invalid_declarations(self):
        for text in (
            ON.replace("v1", "v1<!-- -->junk"),
            ON.replace("yes", "yes<!-- hidden\n-->junk"),
            ON + "<!-- -->testing-<!-- -->methods: off\n",
            ON.replace(HEADER, "## Testing method policy<!-- -->extra\n"),
            ON + "<!-- hidden\n-->calibration: no\n",
        ):
            with self.subTest(text=text), self.assertRaisesRegex(Blocked, "testing"):
                with self.delivery(text):
                    self.fail("malformed testing declaration admitted")

    def test_bom(self):
        with self.subTest(version="v1"), self.delivery("\ufeff" + ON) as controller:
            self.assertIsNotNone(self.child(controller))
        with self.subTest(version="v8"), self.assertRaisesRegex(Blocked, "testing"):
            with self.delivery("\ufeff" + ON.replace("v1", "v8")):
                self.fail("unsupported testing policy admitted")

    def test_owner_reconciliation(self):
        with self.delivery(ON) as controller:
            binding = controller.binding
            record = controller.lease.read()
            old = record["testing_policy"]
            record["testing_methods"] = {"checkout": "original"}
            record["testing_evidence"] = {"red": "retained"}
            record["testing_candidate"] = {"prefix": "accepted"}
            controller.lease.write(record)
            tip = self.publish(ON.replace("yes", "no"))
            controller.lease.__exit__()
            command = [sys.executable, "-B", str(HERE / "delivery-session.py"),
                       "--root", str(binding.root), "--spec", binding.spec, "--origin", ORIGIN,
                       "--repository-id", "17", "--target-tip", tip, "--base", "dev",
                       "--resume", "--reconcile-testing-policy"]
            for stale in (True, False):
                with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True) as session:
                    first = session.stdout.readline()
                    if not first:
                        self.fail(session.stderr.read())
                    proposal = json.loads(first)["proposal"]
                    self.assertEqual(proposal["old_digest"], old["digest"])
                    self.assertNotEqual(proposal["new_digest"], old["digest"])
                    if stale:
                        proposal["new_digest"] = old["digest"]
                    response, _ = session.communicate(json.dumps({
                        "authorization": proposal, "approval_reference": "owner-review-807",
                    }) + "\n", timeout=15)
                    self.assertEqual(json.loads(response)["ok"], not stale)
                with Lease(binding) as lease:
                    updated = lease.read()
                    if stale:
                        self.assertEqual(updated, record)
                        continue
                    current = self.child(Checkpoints(binding, lease))
                    self.assertEqual(current["digest"], proposal["new_digest"])
                    self.assertEqual(current["generation"], 1)
                    history, = updated["testing_history"]
                    self.assertEqual(history["approval_reference"], "owner-review-807")
                    self.assertEqual(history["testing_policy"], old)
                    for key in ("testing_methods", "testing_evidence", "testing_candidate"):
                        self.assertNotIn(key, updated)
                        self.assertEqual(history[key], record[key])

    def test_drift(self):
        with self.delivery(ON) as controller:
            original = controller.lease.read()
            self.repo.git("switch", "-qc", "topic")
            for text in (OFF, "# Removed\n", ON.replace("yes", "no"), ON + ON):
                tip = self.publish(text)
                self.repo.write(RUNBOOK, ON)
                with self.assertRaisesRegex(Blocked, "testing"):
                    resume(self.repo.root, self.repo.spec, "dev", ORIGIN, tip, repository_id=17)
                with self.assertRaisesRegex(Blocked, "testing"):
                    self.child(controller)
                self.assertEqual(controller.lease.read(), original)
            tip = self.publish("# Unrelated edit\n" + ON)
            self.assertEqual(resume(self.repo.root, self.repo.spec, "dev", ORIGIN, tip,
                                    repository_id=17), controller.binding)
            self.assertEqual(self.child(controller), original["testing_policy"])


if __name__ == "__main__":
    unittest.main()
