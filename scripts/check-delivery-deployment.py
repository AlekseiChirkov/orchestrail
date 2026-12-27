#!/usr/bin/env python3
"""Exercise deployment with real session processes and disposable registered repositories."""

import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import unittest


SESSION_MODULES = (
    "delivery-session.py", "delivery_cleanup.py", "delivery_closure.py", "delivery_controller.py",
    "delivery_git.py", "delivery_knowledge.py", "delivery_numbers.py", "knowledge_markdown.py",
    "finalization_archive.py", "finalization_attempts.py", "finalization_evidence.py",
    "finalization_knowledge.py", "finalization_outputs.py", "testing_candidate.py",
    "testing_evidence.py", "testing_methods.py", "testing_policy.py",
)


class DeploymentGateCases(unittest.TestCase):
    def registered_checkout(self):
        (self.bin / "git").unlink()
        (self.bin / "git").symlink_to(shutil.which("git"))
        project = self.root / "service"
        project.mkdir()
        self.write(self.registry, f"{project}\n".encode())
        subprocess.run(["git", "init", "-q", str(project)], env=self.environment, check=True)
        return project

    def session_command(self, project):
        return [sys.executable, "-B", str(self.source / "scripts/delivery-session.py"),
                "--standalone", "--root", str(project)]

    def test_busy_session_blocks_force_before_installer_but_allows_stage(self):
        project = self.registered_checkout()
        self.source_repository()
        with subprocess.Popen(self.session_command(project), env=self.environment, text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as session:
            self.assertTrue(json.loads(session.stdout.readline())["ok"])
            for args in ((), ("--force",)):
                result = self.sync(*args)
                self.assertEqual(result.returncode, 4, result.stderr)
                self.assertIn(str(project), result.stderr)
                self.assertIn(str(session.pid), result.stderr)
                self.assertNotIn("installer", self.calls.read_text())
                self.assertFalse(list(self.home.iterdir()))
                self.assertFalse(self.validation_record.exists())
            result = self.sync("--stage", str(self.root / "stage"))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_gate_covers_umbrella_and_preserves_child_status(self):
        project = self.registered_checkout()
        missing = self.root / "missing"
        self.registry.write_text(f"{self.root}\n{missing}\n")
        command = self.session_command(project)
        result = subprocess.run([*command[:3], "--deployment-gate", "--", "bash", "-c",
                                 '"$@" || exit 23', "probe", *command],
                                input="", env=self.environment, text=True, capture_output=True)
        self.assertEqual(result.returncode, 23, result.stderr)
        self.assertIn(str(missing), result.stderr)
        self.assertEqual(json.loads(result.stdout)["code"], "legacy-session-active")
        self.assertEqual(subprocess.run(command, input="", text=True, env=self.environment,
                                        capture_output=True).returncode, 0)

    def test_active_linked_task_defers_changed_globals(self):
        project = self.registered_checkout()
        linked = self.root / "other checkout"
        subprocess.run(["git", "-C", str(project), "-c", "user.name=Example", "-c",
                        "user.email=test@example.invalid", "commit", "-qm", "Initial", "--allow-empty"],
                       env=self.environment, check=True)
        subprocess.run(["git", "-C", str(project), "worktree", "add", "-q", "--detach", str(linked)],
                       env=self.environment, check=True)
        task = linked / ".ai/tasks/todo/example"
        self.write(task / "state.md", b"## Phases\n- execution: in-progress\n")
        result = self.sync()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"active {project} {task}", result.stdout)


if __name__ == "__main__":
    suite = runpy.run_path(str(Path(__file__).with_name("check-deploy-skills.py")))
    cases = suite["DeploymentEntrypointTests"]
    unittest.main(defaultTest=[f"cases.{name}" for name in vars(DeploymentGateCases) if name.startswith("test_")])
