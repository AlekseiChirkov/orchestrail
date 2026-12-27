"""Offline acceptance checks for the Codex runtime qualification CLI."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS = Path(__file__).resolve().parent
MARKER = "a1" * 16
COMMITMENT = hashlib.sha256(MARKER.encode()).hexdigest()


class RuntimeQualification(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.store = self.root / "orchestrail/runtime-qualifications"
        self.challenges = self.store / "challenges"
        self.env = dict(os.environ, XDG_STATE_HOME=str(self.root), CODEX_VERSION="0.123.4",
                        ORCHESTRAIL_RUNTIME_REQUALIFICATION="on",
                        PATH=f"{self.root}:{os.environ['PATH']}")
        self.declaration = self.root / "declaration"
        self.profile = (SCRIPTS.parent / "harness/codex/capabilities.md").read_text()
        self.declaration.write_text(self.profile)
        self.assertTrue((SCRIPTS / "runtime-qualification.py").is_file())

    def call(self, action, *args, code=0, reason=None, marker=""):
        if action in ("status", "begin"):
            args = ("--declaration", str(self.declaration), *args)
        result = subprocess.run([sys.executable, "-I", str(SCRIPTS / "runtime-qualification.py"),
                                 action, *args], env=self.env, cwd=self.root, input=marker,
                                text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, code, result)
        data = json.loads(result.stdout)
        self.assertEqual(data["reasons"], [reason] if reason else [])
        return data

    def begin(self):
        data = self.call("begin")
        self.assertEqual(data["outcome"], "started")
        self.assertRegex(data["challenge"], "^[a-f0-9]{32}$")
        return data["challenge"]

    def committed(self):
        key = self.begin()
        self.assertEqual(self.call("commit", "--challenge", key, "--commitment", COMMITMENT)["outcome"],
                         "committed")
        return key

    def qualify(self):
        key = self.committed()
        result = self.call("complete", "--challenge", key, marker=MARKER)
        self.assertEqual(result["source"], "probed")
        self.assertFalse((self.challenges / key).exists())
        return Path(result["record"])

    def executable(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o700)

    def test_declared_matching(self):
        self.executable("codex", "echo codex-cli 99.9.9")
        i = self.call("status")["identity"]
        self.assertEqual(i["client_version"], self.env["CODEX_VERSION"])
        line = "surface with codex-cli {client_version} on {os_name} {os_version} {arch}".format(**i)
        for runtime, outcome in [(line, "qualified"), (line + ", Git " + i["git_version"], "qualified"),
                                 (line + ", Git other", "probe-required"), ("broken", "probe-required")]:
            self.declaration.write_text(re.sub("^runtime: .*$", "runtime: " + runtime,
                                               self.profile, flags=re.M))
            result = self.call("status")
            self.assertEqual(result["outcome"], outcome)
            if outcome == "qualified":
                self.assertEqual(result["source"], "declared")
        self.assertFalse(self.store.exists())

    def test_unknown_runtime_and_opt_out(self):
        self.qualify()
        self.env["ORCHESTRAIL_RUNTIME_REQUALIFICATION"] = "off"
        for action in ("status", "begin"):
            self.call(action, code=3, reason="requalification-disabled")
        del self.env["ORCHESTRAIL_RUNTIME_REQUALIFICATION"]
        self.env["CODEX_VERSION"] = ""
        self.call("status", code=3, reason="runtime-identity-unavailable")
        del self.env["CODEX_VERSION"]
        self.call("status", code=3, reason="runtime-identity-unavailable")

    def test_ineligible(self):
        for change in ["state: no", "state: unknown", ""]:
            self.declaration.write_text(self.profile.replace("state: yes", change, 1))
            for action in ("status", "begin"):
                self.assertEqual(self.call(action, code=1, reason="record-not-eligible")["capability"],
                                 "sub-agents")
        self.assertFalse(self.store.exists())

    def test_private_atomic_record_reused_across_invocations(self):
        path = self.qualify()
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        data = json.loads(path.read_text())
        self.assertEqual(set(data), {"schema_version", "probe_version", "verified_at", "capabilities",
                                     "identity", "declared_digest"})
        self.assertEqual(set(data["identity"]), {"harness", "client_version", "os_name", "os_version",
                                                 "arch", "git_version"})
        identity = json.dumps(data["identity"], sort_keys=True, separators=(",", ":"))
        self.assertEqual(path, self.store / (hashlib.sha256(identity.encode()).hexdigest() + ".json"))
        self.assertNotIn(MARKER, path.read_text())
        self.assertNotIn(str(self.root), path.read_text())
        self.assertEqual(self.call("status")["source"], "stored")
        self.env["CODEX_VERSION"] = "0.222"
        self.assertNotEqual(self.qualify(), path)
        self.env["CODEX_VERSION"] = "0.123.4"
        self.assertEqual(self.call("status")["source"], "stored")
        self.declaration.write_text(self.profile.replace("Limitations:", "Limitations: modified", 1))
        self.assertEqual(self.call("status")["outcome"], "probe-required")

    def test_untrusted_record(self):
        path = self.qualify()
        data = json.loads(path.read_text())
        for content in ["{", *[json.dumps(dict(data, **update)) for update in (
                {"identity": {}}, {"probe_version": 2}, {"declared_digest": "wrong"},
                {"capabilities": {}}, {"user": "unknown"}, {"schema_version": True},
                {"verified_at": "invalid"})]]:
            path.write_text(content)
            self.assertEqual(self.call("status")["outcome"], "probe-required")
        other = self.root / "other"
        path.rename(other)
        other.write_text(json.dumps(data))
        path.symlink_to(other)
        self.assertEqual(self.call("status")["outcome"], "probe-required")

    def test_option_like_reply_is_rejected_and_challenge_removed(self):
        key = self.begin()
        result = self.call("commit", "--challenge", key, "--commitment=--bad",
                           code=1, reason="commitment-invalid")
        self.assertEqual(result["capability"], "sub-agents")
        self.assertFalse((self.challenges / key).exists())
        self.assertFalse(list(self.store.glob("*.json")))

    def test_bad_turns(self):
        self.call("commit", "--challenge", self.begin(), "--commitment", MARKER,
                  code=1, reason="commitment-invalid")
        self.call("complete", "--challenge", self.begin(), marker=MARKER,
                  code=1, reason="commitment-missing")
        self.call("complete", "--challenge", self.committed(), marker="b" * 32,
                  code=1, reason="marker-mismatch")
        self.assertFalse(list(self.challenges.iterdir()))
        self.assertFalse(list(self.store.glob("*.json")))

    def test_abort(self):
        for key, reason, capability in [(self.begin(), "worker-dispatch-failed", "sub-agents"),
                                        (self.begin(), "worker-no-response", "sub-agents"),
                                        (self.committed(), "worker-no-response", "agent-messaging")]:
            result = self.call("abort", "--challenge", key, "--reason", reason, code=1, reason=reason)
            self.assertEqual(result["capability"], capability)
            self.assertEqual(result["outcome"], "aborted")
            self.assertFalse((self.challenges / key).exists())
        self.assertFalse(list(self.store.glob("*.json")))

    def test_git_failure_stays_inside_challenge(self):
        git = shutil.which("git")
        self.executable("git", f'case " $* " in *" commit "*) exit 1 ;; esac\nexec "{git}" "$@"')
        self.env["GIT_DIR"] = str(self.root / "outside")
        self.assertEqual(self.call("begin", code=1, reason="git-probe-failed")["capability"], "git")
        self.assertFalse((self.root / "outside").exists())
        self.assertFalse(list(self.challenges.iterdir()))

    def test_store_unavailable(self):
        self.store.parent.mkdir()
        self.store.touch()
        self.call("begin", code=3, reason="store-unavailable")
        self.assertFalse(self.challenges.exists())

    def test_publish_failure_discards_challenge(self):
        key = self.committed()
        identity = self.call("status")["identity"]
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
        path = self.store / (hashlib.sha256(encoded).hexdigest() + ".json")
        path.mkdir()
        result = self.call("complete", "--challenge", key, marker=MARKER, code=3,
                           reason="store-unavailable")
        self.assertEqual(result["capability"], "sub-agents")
        self.assertFalse((self.challenges / key).exists())
        self.assertTrue(path.is_dir())

    def test_interleaved_challenges_and_replay(self):
        first, second = self.committed(), self.committed()
        for key in (second, first):
            self.call("complete", "--challenge", key, marker=MARKER)
            self.assertEqual(self.call("status")["source"], "stored")
        self.call("complete", "--challenge", second, marker=MARKER, code=1,
                  reason="challenge-unknown")
        self.assertEqual(len(list(self.store.glob("*.json"))), 1)

    def test_no_git_protocols_and_no_inherited_repository(self):
        git = shutil.which("git")
        self.executable("git", f'''test "$GIT_ALLOW_PROTOCOL" = "" || exit 1
test -z "$GIT_DIR" || exit 1
exec "{git}" "$@"''')
        self.env.update(GIT_ALLOW_PROTOCOL="https", GIT_DIR=str(self.root / "outside"))
        self.qualify()
        self.assertFalse((self.root / "outside").exists())

    def test_project_state_root_rejected_before_writes(self):
        (self.root / ".git").touch()
        self.call("begin", code=3, reason="store-unavailable")
        self.assertFalse(self.store.exists())

    def test_stale_challenge_cleanup(self):
        old = self.challenges / self.begin()
        fresh = self.challenges / self.begin()
        past = time.time() - 86401
        os.utime(old, (past, past))
        self.begin()
        self.assertFalse(old.exists())
        self.assertTrue(fresh.exists())


if __name__ == "__main__":
    unittest.main()
