"""Offline tests. Only disposable repositories acquire fixture commits."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

SOURCE = Path(__file__).resolve().parents[2]
ENTRY = SOURCE / "scripts/release-check.sh"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOURCE / "scripts"))


class Repository(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args], cwd=self.root, text=True,
                                       env=dict(PATH=os.environ["PATH"], HOME=str(self.base),
                                                GIT_CONFIG_NOSYSTEM="1")).strip()

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)

    def commit(self, *paths):
        self.git("add", "--", *paths)
        self.git("-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "test: add fixture")
        return self.git("rev-parse", "HEAD")


def snapshot(root):
    result = {}
    for path in root.rglob("*"):
        if ".git" in path.relative_to(root).parts:
            continue
        stat = path.lstat()
        value = (os.readlink(path) if path.is_symlink() else
                 hashlib.sha256(path.read_bytes()).digest() if path.is_file() else None)
        result[path] = (stat.st_mode, stat.st_size, stat.st_mtime_ns, value)
    return result


class Snapshot(Repository):
    def test_reflog_identity_is_local(self):
        from release_check import git
        self.assertEqual(git(self.root, "config", "user.email"), "offline@example.invalid")
        self.assertEqual(git(self.root, "config", "user.name"), "Offline verification")
        self.assertEqual(self.git("config", "--local", "--name-only", "--list").count("user."), 0)

    def test_nested_git_has_an_offline_fallback_even_in_a_clean_environment(self):
        from release_check import environment
        from unittest.mock import patch
        env = environment(self.base)
        with patch.dict(os.environ, {"PATH": env["PATH"]}, clear=True):
            self.assertIn("<offline@example.invalid>", self.git("-c", "user.name=Fixture", "var", "GIT_COMMITTER_IDENT"))
            self.assertIn("<fixture@example.invalid>", self.git(
                "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "var", "GIT_COMMITTER_IDENT"))

    def test_main_resolution(self):
        from contextlib import chdir
        from release_check import transfer, checkout

        self.git("checkout", "-qb", "candidate")
        self.put("version", "base")
        base = self.commit("version")
        self.put("version", "candidate")
        candidate = self.commit("version")
        remote, local = "refs/remotes/origin/main", "refs/heads/main"
        for name, expected in (("absent", {}), ("remote", {remote: base, local: base}),
                               ("both", {remote: base, local: candidate})):
            with self.subTest(name=name):
                if name == "remote":
                    self.git("update-ref", remote, base)
                if name == "both":
                    self.git("branch", "main", candidate)
                before = self.git("for-each-ref")
                with chdir(self.root):
                    pack, refs = transfer(self.base, candidate)
                copy = self.base / name
                checkout(copy, candidate, pack, refs)
                actual = self.git("-C", str(copy), "for-each-ref", "--format=%(refname) %(objectname)")
                self.assertEqual(dict(line.split() for line in actual.splitlines()), expected)
                self.assertEqual(self.git("-C", str(copy), "rev-parse", "HEAD"), candidate)
                self.assertEqual(self.git("for-each-ref"), before)


class Release(Repository):
    def setUp(self):
        super().setUp()
        self.assertTrue(ENTRY.exists(), "Missing offline release checker")
        self.log = self.base / "calls"
        self.pattern = self.base / "local"
        self.pattern.write_text("synthetic-forbidden-value")
        self.bin = self.base / "bin"
        self.bin.mkdir()
        for name in ("gh", "claude", "codex", "curl", "wget", "filter"):
            path = self.bin / name
            path.write_text(f'#!/bin/sh\ntouch "{self.base}/unexpected"\nexit 1\n')
            path.chmod(0o755)
        self.env = dict(HOME=str(self.base), PATH=f"{self.bin}:{os.environ['PATH']}",
                        GIT_DIR="invalid", GIT_INDEX_FILE="invalid", GIT_CONFIG_COUNT="invalid",
                        GH_TOKEN="excluded", OPENAI_API_KEY="excluded", ANTHROPIC_API_KEY="excluded")
        self.put("scripts/validate-contracts.sh", f"""
if [ "$1" = --hygiene-only ]; then
    shift
    exec bash "{SOURCE}/scripts/validate-contracts.sh" --hygiene-only --root "$PWD" "$@"
fi
test "$PYTHONDONTWRITEBYTECODE:$GIT_OPTIONAL_LOCKS" = 1:0
""")
        self.put("scripts/check-spec-draft.sh", "exit 0\n")
        self.stub = f"""import os, pathlib, sys, time
assert os.environ["PYTHONDONTWRITEBYTECODE"] == "1" and os.environ["GIT_OPTIONAL_LOCKS"] == "0"
assert not set(os.environ) & set("GH_TOKEN OPENAI_API_KEY ANTHROPIC_API_KEY GIT_DIR GIT_INDEX_FILE GIT_CONFIG_COUNT".split())
assert not pathlib.Path(".git/objects/info/alternates").exists()
with open({str(self.log)!r}, "a") as stream:
    print(os.environ["HOME"], file=stream)
"""
        names = ["scripts/" + name + ".py" for name in (
            "gen-docs", "check-install", "check-public-readiness", "check-gen-docs",
            "lint-instructions", "check-lint-instructions", "check-deploy-skills")]
        for name in names:
            self.put(name, self.stub)
        self.golden = "tests/golden-runs.py"
        self.put(self.golden, self.stub)
        self.head = self.commit(*names, self.golden, "scripts/check-spec-draft.sh", "scripts/validate-contracts.sh")
        self.git("config", "core.fsmonitor", str(self.bin / "filter"))
        self.git("config", "core.hooksPath", str(self.bin))

    def check(self, *args, code=1, **env):
        before = snapshot(self.root), self.git("for-each-ref")
        result = subprocess.run(["bash", str(ENTRY), *args], cwd=self.root, env=self.env | env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertEqual(before, (snapshot(self.root), self.git("for-each-ref")))
        self.assertFalse((self.base / "unexpected").exists())
        self.assertNotIn(str(self.base), result.stdout + result.stderr)
        self.assertNotIn("synthetic-forbidden-value", result.stdout + result.stderr)
        if code in (0, 1):
            self.assertEqual(result.stdout.count("| RC-"), 16)
            for number in (9, 11, 12, 13):
                self.assertIn(f"| RC-{number:02} | not-verified | manual item; record in the candidate report |", result.stdout)
            for number in (10, 14, 15, 16):
                self.assertIn(f"| RC-{number} | owner-decision-pending | owner item |", result.stdout)
        return result.stdout

    def test_private_patterns(self):
        for args in ((), ("--denylist", self.base), ("--denylist", self.base / "missing")):
            self.assertIn("RC-08 | not-verified", self.check(*args))
        fallback = self.base / ".config/orchestrail/hygiene-patterns.txt"
        fallback.parent.mkdir(parents=True)
        shutil.copy(self.pattern, fallback)
        self.check(code=0)
        self.assertIn("RC-08 | not-verified", self.check(ORCHESTRAIL_HYGIENE_DENYLIST=""))
        self.check("--denylist", self.pattern, code=0, ORCHESTRAIL_HYGIENE_DENYLIST="")
        self.pattern.write_text("")
        self.assertIn("RC-08 | fail", self.check("--denylist", self.pattern))

    def test_authorized_tag_target(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from records import HOLDER, MEASURE, REPORT, apache_body, measurement, report
        import release_records
        self.put("VERSION", "1.0.0\n")
        self.put("LICENSE", apache_body() + "\n" + HOLDER + "\n")
        candidate = self.commit("VERSION", "LICENSE")
        before = self.check("--denylist", self.pattern, code=0)
        self.assertIn(f"RC-01 | pass | {candidate}", before)
        self.assertIn("RC-08 | pass", before)
        self.put(REPORT, report(candidate).replace("synthetic result", "synthetic-forbidden-value", 1))
        self.put(MEASURE, measurement(candidate))
        target = self.commit(REPORT, MEASURE)
        release_records.verify(self.root)
        after = self.check("--denylist", self.pattern)
        self.assertIn(f"RC-01 | pass | {target}", after)
        self.assertIn("RC-08 | fail", after)
        self.assertEqual(self.git("tag", "--list"), "")

    def test_submodule_status(self):
        self.git("init", "-q", "-b", "main", "child")
        self.put("child/data", "clean")
        self.git("-C", "child", "add", "data")
        self.git("-C", "child", "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "test: add nested file")
        self.put(".gitmodules", '[submodule "child"]\n    path = child\n    url = ./child\n')
        self.commit(".gitmodules", "child")
        self.assertIn("RC-01 | pass", self.check())
        self.put("child/data", "dirty")
        self.assertIn("RC-01 | fail", self.check())
        self.git("-C", "child", "config", "filter.example.clean", str(self.bin / "filter"))
        self.put("child/.gitattributes", "data filter=example")
        self.assertIn("RC-01 | fail", self.check())

    def test_continue_after_failure(self):
        self.put("scripts/gen-docs.py", "raise SystemExit(1)")
        self.assertIn("RC-03 | pass", self.check("--denylist", self.pattern))
        self.commit("scripts/gen-docs.py")
        self.assertIn("RC-03 | fail", self.check("--denylist", self.pattern))
        self.put(self.golden, "raise SystemExit(3)")
        self.commit(self.golden)
        self.assertIn("RC-07 | not-verified", self.check())
        (self.root / self.golden).unlink()
        self.commit(self.golden)
        self.assertIn("RC-07 | not-verified", self.check())
        (self.root / ".git/index").write_bytes(b"bad index")
        self.assertIn("RC-01 | fail", self.check())

    def test_cli(self):
        for args in (("--unknown",), ("--denylist", ""), ("--denylist",), ("--denylist", "a", "--denylist", "b")):
            self.check(*args, code=2)
        proc = subprocess.run(["/bin/bash", str(ENTRY)], cwd=self.root, env={"PATH": str(self.bin)})
        self.assertEqual(proc.returncode, 3)
        self.assertFalse(self.log.exists())

    def test_concurrent_check_interruption_and_change(self):
        flag = self.base / "hold"
        flag.touch()
        self.put("scripts/gen-docs.py", self.stub + f"""
for n in range(500):
    if not pathlib.Path({str(flag)!r}).exists(): break
    time.sleep(.02)
""")
        self.commit("scripts/gen-docs.py")
        command = ["bash", str(ENTRY), "--denylist", str(self.pattern)]
        with subprocess.Popen(command, cwd=self.root, env=self.env, stdout=-1) as a, \
             subprocess.Popen(command, cwd=self.root, env=self.env, stdout=-1) as b:
            for _ in range(500):
                if self.log.exists() and len(self.log.read_text().splitlines()) == 2:
                    break
                time.sleep(.02)
            homes = set(self.log.read_text().splitlines())
            self.assertEqual(len(homes), 2)
            a.terminate()
            self.put("new", "concurrent")
            self.commit("new")
            flag.unlink()
            self.assertNotEqual(a.wait(timeout=15), 0)
            self.assertIn(b"RC-01 | fail", b.communicate(timeout=15)[0])
        self.check("--denylist", self.pattern, code=0)
        self.assertNotIn(self.log.read_text().splitlines()[-1], homes)


if __name__ == "__main__":
    unittest.main()
