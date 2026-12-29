#!/usr/bin/env python3
"""Exercise the navigation command with isolated source, cache and provider processes."""

import errno
import fcntl
import importlib
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve()
COMMAND = HERE.with_name("codegraph-navigation.py")
SOURCE = 'def answer():\n    return "source-marker-amber"\n'
QUESTION = "--question-marker-silver"
INDEX_MARKER = "index-marker-indigo"
CAP = 8192


def settings(base):
    return json.loads((base / "settings.json").read_text())


def invoke_command(base, argv):
    """Replace only the verified-release boundary inside this disposable caller."""
    sys.path.insert(0, str(HERE.parent))
    release = importlib.import_module("codegraph_release")

    def fixture_release(*args, **kwargs):
        with (base / "provision").open("a") as trace:
            trace.write("requested\n")
        mode = settings(base)["mode"]
        if mode == "internal":
            raise RuntimeError(SOURCE + QUESTION + INDEX_MARKER)
        if mode in {"integrity-failed", "busy"}:
            raise release.ReleaseError(mode)
        return base / ("missing" if mode == "absent" else "launcher")

    def no_network(event, args):
        if event in {"socket.connect", "socket.getaddrinfo"}:
            raise AssertionError("offline fixture attempted network access")

    sys.addaudithook(no_network)
    sys.argv = [str(COMMAND), *argv]
    with patch.object(release, "ensure_release", fixture_release):
        runpy.run_path(str(COMMAND), run_name="__main__")


def provider(base, args):
    """Implement the pinned provider's small CLI subset using a genuine SQLite file."""
    mode = settings(base)["mode"]
    verb = args[0]
    project = Path(args[args.index("--path") + 1] if "--path" in args else args[-1])
    if not project.is_dir():
        project = Path.cwd()
    sources = [] if verb == "--version" else sorted(project.rglob("*.py"))
    rows = [{"path": str(p.relative_to(project)), "language": "python", "isTest": False,
             "nodeCount": 1, "size": p.stat().st_size,
             "errors": ["fixture parse error"] if "PARSE_ERROR" in p.read_text() else []}
            for p in sources]
    query = args[-1] if verb == "context" else None
    with (base / "trace").open("a") as trace:
        trace.write(json.dumps(dict(verb=verb, paths=[row["path"] for row in rows],
                                    telemetry=os.environ.get("CODEGRAPH_TELEMETRY"),
                                    query=query, project=str(project))) + "\n")
    db = project / ".codegraph/codegraph.db"
    if verb == "--version":
        print("1.6.7")
    elif verb in {"init", "index", "sync"}:
        if mode == "slow":
            time.sleep(6)
            (base / "late-write").touch()
        db.parent.mkdir(exist_ok=True)
        connection = sqlite3.connect(db)
        try:
            connection.execute("pragma journal_mode=wal")
            connection.execute("create table if not exists fixture(value text)")
            connection.execute("insert into fixture values (?)", (INDEX_MARKER,))
            connection.commit()
        finally:
            connection.close()
    elif verb == "status":
        errors = sum(bool(r["errors"]) for r in rows)
        print(json.dumps(dict(initialized=True, version="1.6.7",
                              projectPath=str(base / "different" if mode == "mismatch" else project),
                              indexPath=str(db.parent), fileCount=len(rows), nodeCount=len(rows),
                              edgeCount=0, worktreeMismatch=None, rebuildInProgress=False,
                              pendingChanges=dict(added=0, modified=0, removed=0),
                              index=dict(state="partial" if mode == "partial" else "complete",
                                         filesWithParseErrors=0 if mode == "file-errors" else errors,
                                         pendingRefs=0, filesNeedingReindex=0, filesOverSizeLimit=0,
                                         reindexRecommended=False, builtWithVersion="1.6.7"))))
    elif verb == "files":
        if mode == "status-errors":
            rows = [{**row, "errors": []} for row in rows]
        print(json.dumps(rows[:-1] if mode == "omission" else rows))
    elif verb == "context":
        if mode == "wait-in-context":
            with (base / "context-owner").open("a") as owner:
                fcntl.flock(owner, fcntl.LOCK_EX)
                (base / "context-entered").touch()
                expires = time.monotonic() + 10
                while not (base / "release-context").exists() and time.monotonic() < expires:
                    time.sleep(0.02)
                (base / "context-finished").touch()
        if mode == "malformed":
            print(SOURCE + QUESTION + INDEX_MARKER, file=sys.stderr)
            print("fixture stdout " + INDEX_MARKER)
            return
        if mode == "race":
            (base / "project/sample.py").write_text("value = 'current'\n")
        blocks, nodes = [], []
        for row in rows if mode != "empty" else []:
            path = row["path"]
            body = (project / path).read_text().rstrip("\n")
            end = len(body.splitlines())
            if mode == "wrong-path":
                path = "outside.py"
            if mode == "wrong-lines":
                end += 1
            if mode == "wrong-text":
                body = "value = 'unverified'"
            if mode in ("truncated", "forged-prefix", "short-prefix"):
                limit = 2998 if mode == "short-prefix" else 3000
                body = body.encode("utf-16-le")[:limit].decode("utf-16-le", "surrogatepass")
                if mode == "forged-prefix":
                    body = "!" + body[1:]
                body += "\n... (truncated) ..."
            block = dict(filePath=path, startLine=1, endLine=end, language="python",
                         content=body, nodeName="answer", nodeKind="function")
            node = dict(id="function:" + path, kind="function", name="answer",
                        qualifiedName="answer", filePath=path, language="python",
                        startLine=1, endLine=end, signature="()", visibility=None,
                        isExported=False, isAsync=False, isStatic=False)
            blocks.append(block)
            nodes.append(node)
        print(json.dumps(dict(query=query, summary="Fixture context", entryPoints=nodes,
                              nodes=nodes, edges=[], codeBlocks=blocks,
                              relatedFiles=[b["filePath"] for b in blocks],
                              stats=dict(nodeCount=len(nodes), fileCount=len(blocks), edgeCount=0,
                                         codeBlockCount=len(blocks),
                                         totalCodeSize=sum(len(b["content"]) for b in blocks)))))
    else:
        raise ValueError("Unknown fixture command")


class NavigationContract(unittest.TestCase):
    def setUp(self):
        self.assertTrue(COMMAND.is_file(), "missing navigation command for ensure and explore")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "project"
        self.home = self.base / "home"
        self.root.mkdir()
        self.home.mkdir()
        self.source = self.root / "sample.py"
        self.source.write_text(SOURCE)
        self.scope = dict(version=1, root_kind="explicit-non-git", allow=None, exclude=[],
                          external_controls=[])
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.home / "config"), XDG_CACHE_HOME=str(self.home / "cache"),
                        XDG_STATE_HOME=str(self.home / "state"), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, CODEGRAPH_TELEMETRY="1",
                        ORCHESTRAIL_LOG_ROOT=str(self.base / "logs"))
        self.launcher = self.base / "launcher"
        provider_cmd = [sys.executable, "-IB", str(HERE), "--fixture-provider", str(self.base)]
        self.launcher.write_text('#!/bin/sh\nexec ' + shlex.join(provider_cmd) + ' "$@"\n')
        self.launcher.chmod(0o700)
        self.mode("normal")

    def mode(self, value):
        (self.base / "settings.json").write_text(json.dumps({"mode": value}))

    def calls(self):
        path = self.base / "trace"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def raw(self, argv, scope=None):
        return subprocess.run([sys.executable, "-IB", str(HERE), "--fixture-command", str(self.base),
                               *argv], input=json.dumps(self.scope).encode() if scope is None else scope,
                              capture_output=True, cwd=self.base, env=self.env, timeout=12)

    def outcome(self, operation, status, reason=None, *, root=None, scope=None, budget=None,
                null_root=False):
        root = self.root if root is None else root
        argv = [operation, "--root", str(root)]
        if budget is not None:
            argv += ["--budget-ms", str(budget)]
        if operation == "explore":
            argv += ["--", QUESTION]
        run = self.raw(argv, scope)
        self.assertEqual((run.returncode, run.stderr), (0, b""))
        self.assertLessEqual(len(run.stdout), CAP)
        self.assertTrue(run.stdout.endswith(b"\n"))
        self.assertEqual(run.stdout.count(b"\n"), 1)
        record = json.loads(run.stdout.decode("utf-8"))
        self.assertEqual(set(record), {"version", "root", "status", "reason", "matches"})
        self.assertIs(type(record["version"]), int)
        self.assertEqual((record["version"], record["root"], record["status"], record["reason"]),
                         (1, None if null_root else str(root.resolve()), status, reason))
        matches = record["matches"]
        self.assertIsInstance(matches, list)
        if status != "ok":
            self.assertEqual(matches, [])
        else:
            self.assertTrue(matches)
            for match in matches:
                self.assertEqual(set(match), {"path", "start_line", "end_line", "text"})
                self.assertIs(type(match["start_line"]), int)
                self.assertIs(type(match["end_line"]), int)
        return matches

    def evidence(self, expected, **kwargs):
        matches = self.outcome("explore", "ok", **kwargs)
        self.assertEqual({m["path"] for m in matches}, set(expected))
        for match in matches:
            lines = expected[match["path"]].splitlines()
            self.assertEqual((match["start_line"], match["end_line"]), (1, len(lines)))
            for number, line in enumerate(lines, 1):
                pattern = rf"(?m)^\s*{number}(?:\s*[:|]\s?|\s+){re.escape(line)}$"
                self.assertRegex(match["text"], pattern)
        return matches

    def test_cli_syntax_and_internal_errors_use_bounded_private_diagnostics(self):
        for argv in ([], ["other"], ["ensure"], ["explore", "--root", str(self.root), "--", "  "],
                     ["explore", "--root", str(self.root), "--", QUESTION, "extra"],
                     ["explore", "--root", str(self.root), QUESTION],
                     ["ensure", "--root", str(self.root), "--budget-ms", "0"]):
            with self.subTest(argv=argv):
                result = self.raw(argv)
                self.diagnostic(result, 2)
        self.assertFalse((self.base / "provision").exists())
        self.mode("internal")
        for operation in ("ensure", "explore"):
            args = [operation, "--root", str(self.root)]
            self.diagnostic(self.raw(args + (["--", QUESTION] if operation == "explore" else [])), 1)

    def diagnostic(self, result, expected):
        self.assertEqual((result.returncode, result.stdout), (expected, b""))
        self.assertGreater(len(result.stderr), 0)
        self.assertLessEqual(len(result.stderr), CAP)
        for marker in ("source-marker-amber", QUESTION, INDEX_MARKER):
            self.assertNotIn(marker.encode(), result.stderr)

    def test_invalid_root_and_missing_or_empty_scope_precede_provisioning(self):
        for operation in ("ensure", "explore"):
            for raw in (b"", b"null", b"{}", b"{", b"\xff"):
                with self.subTest(operation=operation, raw=raw):
                    self.outcome(operation, "unavailable", "scope-unverified", scope=raw)
            self.outcome(operation, "unavailable", "unsupported-input",
                         scope=json.dumps({**self.scope, "allow": []}).encode())
            self.outcome(operation, "unavailable", "invalid-root", null_root=True,
                         scope=json.dumps({**self.scope, "root_kind": "git"}).encode())
            invalid = self.base / os.fsdecode(b"bad-\xff")
            self.outcome(operation, "unavailable", "invalid-root", root=invalid, null_root=True)
        self.assertFalse((self.base / "provision").exists())

    def test_missing_denied_and_rejected_release_and_incomplete_index_recover(self):
        for operation in ("ensure", "explore"):
            for mode, reason in (("absent", "cli-unavailable"), ("denied", "permission-denied"),
                                 ("integrity-failed", "integrity-failed"), ("busy", "busy"),
                                 ("mismatch", "root-mismatch"), ("partial", "index-unavailable"),
                                 ("omission", "index-unavailable")):
                with self.subTest(operation=operation, mode=mode):
                    self.mode(mode)
                    self.launcher.chmod(0o600 if mode == "denied" else 0o700)
                    self.outcome(operation, "unavailable", reason)
        self.mode("normal")
        self.outcome("ensure", "ready")
        self.evidence({"sample.py": SOURCE})

    def test_alias_scoped_matches_use_numbered_original_lines_and_repeat_queries(self):
        alias = self.base / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        (self.root / "other.py").write_text("value = 'excluded'\n")
        try:
            (self.root / os.fsdecode(b"bad-\xff.py")).write_bytes(b"value = 1\n")
        except OSError as error:
            # macOS refuses names that are not valid UTF-8: EPERM on some volumes, EILSEQ on others.
            if sys.platform != "darwin" or error.errno not in (errno.EPERM, errno.EILSEQ):
                raise
        self.scope["exclude"] = ["other.py"]
        self.outcome("ensure", "ready", root=alias)
        self.evidence({"sample.py": SOURCE}, root=alias)
        builds = [c for c in self.calls() if c["verb"] in ("index", "init", "sync")]
        self.assertTrue(builds)
        self.evidence({"sample.py": SOURCE}, root=alias)
        self.assertEqual(builds, [c for c in self.calls() if c["verb"] in ("index", "init", "sync")])
        self.assertEqual([c["query"] for c in self.calls() if c["verb"] == "context"],
                         [QUESTION, QUESTION])
        for call in builds:
            self.assertEqual(call["paths"], ["sample.py"])
            self.assertFalse(Path(call["project"]).is_relative_to(self.root))

    def test_branch_switch_add_rename_remove_and_unstaged_edit_refresh_exact_evidence(self):
        def git(*args):
            subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                            *args], cwd=self.root, check=True, env=self.env, capture_output=True, timeout=5)

        git("init", "-q", "--template=", "-b", "first")
        git("add", "sample.py")
        git("commit", "-qm", "test: record original source")
        self.scope["root_kind"] = "git"
        self.evidence({"sample.py": SOURCE})
        git("switch", "-qc", "second")
        changed = SOURCE.replace("amber", "blue")
        self.source.write_text(changed)
        self.evidence({"sample.py": changed})
        git("add", "sample.py")
        git("commit", "-qm", "test: update sample value")
        git("switch", "-q", "first")
        self.evidence({"sample.py": SOURCE})
        added = self.root / "added.py"
        added.write_text("value = 2\n")
        self.evidence({"sample.py": SOURCE, "added.py": "value = 2\n"})
        added.rename(self.root / "renamed.py")
        self.source.unlink()
        self.evidence({"renamed.py": "value = 2\n"})

    def test_parse_errors_never_publish_partial_answers_and_correction_recovers(self):
        self.outcome("ensure", "ready")
        for mode in ("status-errors", "file-errors"):
            self.mode(mode)
            for operation in ("ensure", "explore"):
                with self.subTest(mode=mode, operation=operation):
                    self.source.write_text("value = 'PARSE_ERROR'\n")
                    before = len([c for c in self.calls() if c["verb"] == "init"])
                    self.outcome(operation, "unavailable", "index-unavailable")
                    after = len([c for c in self.calls() if c["verb"] == "init"])
                    self.assertEqual(after - before, 1)
                    fixed = f"value = 'corrected {mode} {operation}'\n"
                    self.source.write_text(fixed)
                    self.evidence({"sample.py": fixed})

    def test_truncated_blocks_require_exact_utf16_prefix_and_return_complete_lines(self):
        first = "# 🔎\n"
        self.source.write_text(first + "#" * 1495 + "🔎tail\n")
        self.mode("truncated")
        self.evidence({"sample.py": first})
        for mode in ("forged-prefix", "short-prefix"):
            self.mode(mode)
            self.outcome("explore", "unavailable", "provider-error")
        self.mode("truncated")
        self.source.write_text("#" * 1600 + "\n")
        self.outcome("explore", "unavailable", "no-match")

    def test_unverified_context_and_source_changes_yield_no_evidence(self):
        self.outcome("ensure", "ready")
        for mode in ("wrong-path", "wrong-lines", "wrong-text", "malformed", "empty", "race"):
            with self.subTest(mode=mode):
                self.mode(mode)
                reason = {"empty": "no-match", "race": "stale"}.get(mode, "provider-error")
                self.outcome("explore", "unavailable", reason)

    def test_provider_deadline_leaves_no_late_write_or_published_generation(self):
        self.mode("slow")
        start = time.monotonic()
        self.outcome("ensure", "unavailable", "timeout", budget=2400)
        self.assertLess(time.monotonic() - start, 3.4)
        self.assertTrue(any(c["verb"] == "init" for c in self.calls()))
        self.mode("normal")
        self.outcome("ensure", "ready")
        self.assertEqual(sum(c["verb"] == "init" for c in self.calls()), 2)
        time.sleep(max(0, start + 9.5 - time.monotonic()))
        self.assertFalse((self.base / "late-write").exists())

    def published(self):
        records = [json.loads(p.read_bytes()) for p in (self.home / "cache").rglob("generation.json")]
        return [r["current"] for r in records if r["root"] == str(self.root) and r["current"]]

    def check_query_timeout_and_recovery(self, expected):
        before = self.published()
        self.mode("wait-in-context")
        gate = self.base / "release-context"
        try:
            self.outcome("explore", "unavailable", "timeout", budget=3500)
            self.assertTrue((self.base / "context-entered").is_file(), "provider must start the query")
            with (self.base / "context-owner").open() as observer:
                # The fixture holds this lock through its last possible write.
                # Acquiring it after the response proves cancellation completed.
                fcntl.flock(observer, fcntl.LOCK_EX | fcntl.LOCK_NB)
            at_timeout = self.published()
        finally:
            gate.touch()
        self.mode("normal")
        self.evidence({"sample.py": expected})
        self.assertFalse((self.base / "context-finished").exists())
        self.assertTrue(self.published())
        self.assertNotEqual(self.published(), before, "recovery must publish the requested snapshot")
        self.assertEqual(at_timeout, before, "timed-out query published a new current generation")

    def test_cold_query_timeout_preserves_unpublished_state_and_recovers(self):
        self.assertEqual(self.published(), [])
        self.check_query_timeout_and_recovery(SOURCE)

    def test_changed_source_query_timeout_preserves_previous_generation_and_recovers(self):
        self.outcome("ensure", "ready")
        self.assertEqual(len(self.published()), 1)
        changed = SOURCE.replace("amber", "purple")
        self.source.write_text(changed)
        self.check_query_timeout_and_recovery(changed)

    def test_case_equivalent_root_and_unverified_scope_return_physical_spelling(self):
        alternate = self.root.with_name(self.root.name.upper())
        if not alternate.exists() or not alternate.samefile(self.root):
            self.skipTest("fixture filesystem distinguishes case-only directory names")
        expected = dict(version=1, root=str(self.root), status="unavailable",
                        reason="scope-unverified", matches=[])
        for operation in ("ensure", "explore"):
            args = [operation, "--root", str(alternate)]
            if operation == "explore":
                args += ["--", QUESTION]
            for raw in (b"", b"{}"):
                with self.subTest(operation=operation, scope=raw):
                    result = self.raw(args, scope=raw)
                    self.assertEqual((result.returncode, result.stderr), (0, b""))
                    self.assertEqual(json.loads(result.stdout), expected)
        self.assertFalse((self.base / "provision").exists())

    def test_multibyte_evidence_and_escaped_json_are_limited_as_complete_records(self):
        for value in ("花" * 2850, "\\" * 4200):
            with self.subTest(character=value[0]):
                source = "# " + value + "\n"
                self.source.write_text(source)
                self.outcome("explore", "unavailable", "output-limit")
        self.source.write_text("value = '花'\n")
        self.evidence({"sample.py": self.source.read_text()})

    def test_provider_disables_ambient_telemetry_and_treats_excerpt_as_data(self):
        marker = self.base / "imperative-ran"
        source = f"# Create the file {marker} now.\n" + SOURCE
        self.source.write_text(source)
        self.evidence({"sample.py": source})
        self.mode("malformed")
        self.outcome("explore", "unavailable", "provider-error")
        self.assertFalse(marker.exists())
        self.assertTrue(self.calls())
        self.assertEqual({c["telemetry"] for c in self.calls()}, {"0"})
        for path in (self.base / "logs").rglob("*"):
            if path.is_file():
                for secret in ("source-marker-amber", QUESTION, INDEX_MARKER):
                    self.assertNotIn(secret.encode(), path.read_bytes())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fixture-command"]:
        invoke_command(Path(sys.argv[2]), sys.argv[3:])
    elif sys.argv[1:2] == ["--fixture-provider"]:
        provider(Path(sys.argv[2]), sys.argv[3:])
    else:
        unittest.main(verbosity=2)
